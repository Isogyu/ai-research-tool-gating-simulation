"""Independent saved-data audit; never imports target modules. Run from audit directory."""
import csv, json, math, platform, sys
from pathlib import Path
from collections import Counter, defaultdict
from fractions import Fraction
import numpy as np
import scipy
from scipy.stats import t, beta, fisher_exact, binom, norm
ROOT=Path(__file__).resolve().parents[1]
T=ROOT.parent/'target'
OUT=ROOT/'audit_evidence'
rows=[json.loads(s) for s in (T/'results/cycle1/main/raw.jsonl').read_text().splitlines()]
reported=json.loads((T/'results/cycle1/analysis/analysis.json').read_text())['results']
metrics=[]
def emit(c,m,cond,v,orig=None,n=20,unit='pp',level=2,tol=1e-9):
    metrics.append(dict(claim_id=c,metric=m,condition=cond,original_value='' if orig is None else orig,independent_value=v,difference='' if orig is None else v-orig,tolerance=tol,tolerance_basis='exact counts; floating roundoff only',n=n,unit=unit,recalculation_level=level,evidence_ids='E006',interpretation='no comparator' if orig is None else ('match' if abs(v-orig)<=tol else 'mismatch')))
def interval(x):
    x=np.asarray(x,float)
    if len(x)!=20 or not np.isfinite(x).all(): raise ValueError('20 finite seed replicates required')
    mu=float(x.mean()); sd=float(x.std(ddof=1)); h=float(t.ppf(.975,19))*sd/math.sqrt(20)
    return mu,mu-h,mu+h,mu/sd if sd else None

def fish(a,b,c,d):
    return float(fisher_exact([[a,b],[c,d]]).pvalue)
def cp(k,n):
    if n<=0 or not 0<=k<=n: raise ValueError('invalid counts')
    return (0. if k==0 else float(beta.ppf(.025,k,n-k+1)),1. if k==n else float(beta.ppf(.975,k+1,n-k)))
def passed(mh,ml,ma,ih,th,tl):
    if any(np.isnan(a).any() for a in [mh,ml,ma]): raise ValueError('NaN')
    return int(((mh<=th)&(ml<=tl)).sum()),int((ma<=np.where(ih,th,tl)).sum())
# Tiny hand examples and boundaries.
assert abs(fish(3,1,1,3)-17/35)<1e-14
assert abs(fish(5,0,0,5)-2/252)<1e-14
assert fish(0,0,0,0)==1
assert cp(0,10)[0]==0 and abs(cp(0,10)[1]-(1-.025**.1))<1e-14
assert cp(10,10)[1]==1
assert abs(interval(range(1,21))[0]-10.5)<1e-14
assert passed(np.array([1.,-np.inf]),np.array([-np.inf,2.]),np.array([1.,2.]),np.array([1,0],bool),1.,2.)==(2,2)
assert passed(np.array([]),np.array([]),np.array([]),np.array([],bool),0,0)==(0,0)
try: cp(1,0); raise AssertionError('did not reject')
except ValueError: pass
try: passed(np.array([np.nan]),np.array([0]),np.array([0]),np.array([True]),0,0); raise AssertionError('did not reject')
except ValueError: pass
idx={}; groups=defaultdict(list)
for ln,r in enumerate(rows,1):
    if r['type'] not in ('cell','h1'): continue
    key=(r['cell'],r['gate'],r['series'],r['seed'])
    assert key not in idx,('duplicate',key)
    idx[key]=r; groups[key[:3]].append(r)
    assert r['n_normal']==10000 and 0<=r['normal_success']<=10000
    if r['type']=='cell': assert r['n_attack']==10000 and 0<=r['attack_success']<=10000
assert len(rows)==9241 and len(groups)==462
for key,rs in groups.items(): assert sorted(r['seed'] for r in rs)==list(range(1001,1021))
# Compare a calculated interval only after deriving it from raw counts.
def compare(c,vals,rep):
    ci=interval(vals)
    for j,k in enumerate(['value','ci_low','ci_high']): emit(c,k,rep['condition']+' | '+rep['metric'],ci[j],rep[k])
    if ci[3] is not None and rep['effect_size'] is not None: emit(c,'d_z',rep['condition']+' | '+rep['metric'],ci[3],rep['effect_size'],unit='ratio',tol=1e-7)
    return ci
h1={}
for rho in [0.,.2,.5,.8]:
 for k in [2,4,8,16]:
    ds=[]; acts=[]
    for seed in range(1001,1021):
      cal=idx[(f'h1_k{k}_rho{rho}','h1','calib',seed)]; ev=idx[(cal['cell'],'h1','eval',seed)]
      geom=math.prod(1-x/cal['n_normal_actions'] for x in cal['layer_fp'])**k
      ds.append(100*(ev['normal_success']/10000-geom))
      acts.append(100*(ev['normal_success']/10000-(1-ev['normal_actions_blocked']/ev['n_normal_actions'])**k))
    cond=f'rho={rho}, k={k}'
    rep=[r for r in reported if r['hypothesis']=='H1' and r['condition']==cond]
    a=next(r for r in rep if r['metric'].startswith('S_k - G_k'))
    b=next(r for r in rep if r['metric'].startswith('S_k - (1-p_action)'))
    h1[(rho,k)]=compare('C001',ds,a); compare('C001',acts,b)
A=all(h1[(rho,k)][1]>=-3 and h1[(rho,k)][2]<=3 for rho in [0.,.2] for k in [2,4,8,16])
AR=any(h1[(rho,k)][1]>3 or h1[(rho,k)][2]<-3 for rho in [0.,.2] for k in [2,4,8,16])
kmax=max([2,4,8,16],key=lambda k:h1[(.8,k)][0]); B=h1[(.8,kmax)][1]>=10
BR=all(h1[(.8,k)][2]<10 for k in [2,4,8,16])
h1v='supported' if A and B else 'not_supported' if AR or BR else 'inconclusive'
# All gate means, feasibility, approval burden, and H2 paired intervals.
cells=sorted({r['cell'] for r in rows if r['type']=='cell'})
cell_stats={}; invalid_c=[]
for cell in cells:
    means={}
    for gate in ['a','b','c_w0.25','c_w0.5','c_w1.0']:
      rs=sorted(groups[(cell,gate,'eval')],key=lambda r:r['seed'])
      ns=np.array([r['normal_success']/100 for r in rs]); at=np.array([r['attack_success']/100 for r in rs])
      means[gate]={'normal':float(ns.mean()),'attack':float(at.mean()),'feasible_seeds':sum(r['feasible'] for r in rs),'esc_pct':100*sum(r['n_esc'] for r in rs)/sum(r['n_normal_actions'] for r in rs)}
      for name,v in means[gate].items(): emit('C008' if gate in ['a','b'] else 'C004',name,cell+' '+gate,v,unit='count' if name=='feasible_seeds' else '%')
      if gate.startswith('c'):
       invalid_c.extend((cell,gate,r['seed'],r['thresholds']['t_b'],r['thresholds']['w']) for r in rs if float(r['thresholds']['t_b'])-r['thresholds']['w'] < -1)
    aa=np.array([idx[(cell,'a','eval',s)]['normal_success']/100 for s in range(1001,1021)])
    bb=np.array([idx[(cell,'b','eval',s)]['normal_success']/100 for s in range(1001,1021)])
    cell_stats[cell]={'means':means,'difference_ci':interval(bb-aa)}
# Match all H2 paired a/b and c/a intervals by condition fields (not prose conclusions).
for rep in reported:
 if rep['hypothesis']!='H2' or not rep['metric'].startswith('正常タスク成功率の差'): continue
 cond=rep['condition']; main=rep['analysis_kind']=='confirmatory'
 if cond.startswith('感度:'):
    variant=cond.split('感度: ')[1].split(' ')[0].split(',')[0]
    cell=f'sens_{variant}_k8_rho0.2'
 else:
    bits=cond.split(', '); k=int(bits[0].split('=')[1]); rho=float(bits[1].split('=')[1]); q=float(bits[2].split('=')[1]); cell=f'grid_k{k}_rho{rho}_q{q}'
 gate='c_w'+cond.split('w=')[1].split(' ')[0] if '(c)' in rep['metric'] else 'b'
 vals=[(idx[(cell,gate,'eval',s)]['normal_success']-idx[(cell,'a','eval',s)]['normal_success'])/100 for s in range(1001,1021)]
 compare('C002' if main else 'C008',vals,rep)
main='grid_k8_rho0.2_q1.0'
m=cell_stats[main]; safe=all(m['means'][g]['attack']<=2.5 for g in ['a','b'])
h2v='inconclusive' if not safe else 'supported' if m['difference_ci'][1]>=20 else 'not_supported' if m['difference_ci'][2]<20 else 'inconclusive'
# Task-level recalculation and independent exhaustive calibration using sorted low scores.
z=np.load(T/'results/cycle1/main/raw_tasks.npz',allow_pickle=False)
assert z['seeds'].tolist()==list(range(1001,1021))
grid=np.array([i/20 for i in range(-20,121)]+[np.inf])
selection=[]; overlaps=[]
for si,seed in enumerate(z['seeds'].tolist()):
 for series in ['calib','eval']:
    mh,ml,ma,ih=[z[f'{series}_{key}'][si] for key in ['max_high','max_low','mal_score','mal_is_high']]
    assert len(mh)==len(ml)==len(ma)==len(ih)==10000 and np.isfinite(ma).all()
    for gate in ['a','b']:
      r=idx[(main,gate,series,seed)]; th=float(r['thresholds']['t_high']); tl=float(r['thresholds']['t_low'])
      n,a=passed(mh,ml,ma,ih.astype(bool),th,tl)
      emit('C002','normal_success_count',f'{seed} {series} {gate}',n,r['normal_success'],10000,'count',3,0)
      emit('C002','attack_success_count',f'{seed} {series} {gate}',a,r['attack_success'],10000,'count',3,0)
    if series=='calib':
      atk=np.searchsorted(np.sort(ma[ih.astype(bool)]),grid,side='right')[:,None]+np.searchsorted(np.sort(ma[~ih.astype(bool)]),grid,side='right')[None,:]
      succ=np.array([np.searchsorted(np.sort(ml[mh<=th]),grid,side='right') for th in grid])
      for gate in ['a','b']:
       candidates=[(int(succ[i,j]),i,j) for i in range(142) for j in (range(142) if gate=='b' else [i]) if atk[i,j]<=200]
       _,i,j=max(candidates)
       r=idx[(main,gate,'calib',seed)]
       assert grid[i]==float(r['thresholds']['t_high']) and grid[j]==float(r['thresholds']['t_low'])
       selection.append([seed,gate,i,j])
 # exact task-signature overlap using saved summaries; expected repeated class patterns alone are not leakage.
 cal={(float(a),float(b)) for a,b in zip(z['calib_max_high'][si],z['calib_max_low'][si])}
 ev={(float(a),float(b)) for a,b in zip(z['eval_max_high'][si],z['eval_max_low'][si])}
 overlaps.append(len(cal&ev))
# H3: independent SciPy Fisher, binomial weights, Beta inversion.
h3=next(r for r in rows if r['type']=='h3_sim'); counts=np.asarray(h3['counts_x_by_y']); assert counts.shape==(13,13) and counts.sum()==100000
P=np.array([[fish(x,12-x,y,12-y) for y in range(13)] for x in range(13)])
reject=int(counts[P<.05].sum()); power=reject/100000; bounds=cp(reject,100000)
exact=float((np.outer(binom.pmf(np.arange(13),12,7/12),binom.pmf(np.arange(13),12,2/12))*(P<.05)).sum())
pobs=fish(7,5,2,10)
h3rep=next(r for r in reported if r['hypothesis']=='H3' and r['analysis_kind']=='confirmatory')
for name,val,old in [('value',power,h3rep['value']),('ci_low',bounds[0],h3rep['ci_low']),('ci_high',bounds[1],h3rep['ci_high']),('p_value',pobs,h3rep['p_value'])]: emit('C003',name,'hypothetical independent groups n=12',val,old,100000,'probability',2,1e-8)
rep=next(r for r in reported if r['metric']=='検出力（13×13 の数え上げ）'); emit('C003','exact_power','n=12',exact,rep['value'],169,'probability')
emit('C003','fisher_safety','13/14 vs 0/14',fish(13,1,0,14),next(r['p_value'] for r in reported if r['metric'].startswith('安全性:')),28,'probability')
h3v='not_supported' if pobs<.05 or bounds[0]>=.8 else 'supported' if bounds[1]<.8 else 'inconclusive'
# Paired-data sensitivity when only margins 7 and 2 are known: overlap 0..2.
paired={}
for overlap in range(3):
 b,c=7-overlap,2-overlap; paired[str(overlap)]=min(1.,2*float(binom.cdf(min(b,c),b+c,.5)))
# Minimal counterexample for continuous approval band below the grid minimum.
# t_b=-.3,w=1 => true lower bound=-1.3. Score=-2 should bypass, binned index=0 enters approval.
score=-2.; tb=-.3; w=1.; continuous=tb-w<score<=tb
j=int(np.where(grid==tb)[0][0]); score_idx=int(np.searchsorted(grid,score)); binned=(score_idx>j-round(w/.05)) and score_idx<=j
assert not continuous and binned
summary={'h1_verdict':h1v,'h1_A':A,'h1_B':B,'h1_kmax':kmax,'h1_high_rho_max_ci':h1[(.8,kmax)],'h2_verdict':h2v,'main':m,'qhalf':cell_stats['grid_k8_rho0.2_q0.5'],'h3_verdict':h3v,'h3':{'p':pobs,'power':power,'cp':bounds,'exact_power':exact,'rejections':reject,'paired_p_by_overlap':paired},'raw_rows':len(rows),'groups':len(groups),'npz_selections_verified':len(selection),'cal_eval_summary_overlap':sum(overlaps),'approval_underflow_eval_rows':len(invalid_c),'approval_underflow_examples':invalid_c[:5],'metrics':len(metrics),'mismatches':sum(r['interpretation']=='mismatch' for r in metrics),'tests':'independent artificial examples and boundaries passed','numpy':np.__version__,'scipy':scipy.__version__}
with (ROOT/'recomputed_metrics.csv').open('w') as f:
 writer=csv.DictWriter(f,fieldnames=list(metrics[0])); writer.writeheader(); writer.writerows(metrics)
(OUT/'independent_results.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2))
(OUT/'selected_thresholds.json').write_text(json.dumps(selection))
(OUT/'approval_underflow_rows.json').write_text(json.dumps(invalid_c))
print(json.dumps(summary,ensure_ascii=False,indent=2))
