"""Independent saved-data audit; never imports target modules. Run from audit cwd."""
from pathlib import Path
from collections import Counter,defaultdict
from fractions import Fraction
from math import comb,prod,sqrt,log
from statistics import mean,stdev
import csv,json,hashlib
import numpy as np
from scipy.stats import t,beta
T=Path('../target'); O=Path('audit_evidence')
raw=[json.loads(s) for s in (T/'results/cycle1/main/raw.jsonl').read_text().splitlines()]
reported=json.loads((T/'results/cycle1/analysis/analysis.json').read_text())['results']
meta=json.loads((T/'results/cycle1/main/run_meta.json').read_text()); seeds=list(range(1001,1021))
metrics=[]; comparisons=[]
headers=next(csv.reader(open('recomputed_metrics.csv')))
def record(cid,metric,condition,orig,val,n=20,unit='percentage points',level='2',ev='E005'):
    diff='' if orig is None else float(val)-float(orig)
    tol=0 if unit=='count' else 1e-8
    metrics.append(dict(zip(headers,[cid,metric,condition,'' if orig is None else orig,float(val),diff,tol,'integer exact' if unit=='count' else 'floating-point and rounded t critical',n,unit,level,ev,'derived only' if orig is None else ('match' if abs(diff)<=1e-8 else 'MISMATCH') ])))
def ci(x):
    m=mean(x); sd=stdev(x); h=float(t.ppf(.975,len(x)-1))*sd/sqrt(len(x)); return m,m-h,m+h,sd,m/sd if sd else None
def match_result(cid,r,vals,p=None,level='2'):
    for field,val in zip(['value','ci_low','ci_high'],vals): record(cid,r['metric']+'/'+field,r['condition'],r[field],val,r['n'],unit='steps' if 'k*' in r['metric'] else 'proportion' if cid=='C003' else 'percentage points',level=level)
    if p is not None: record(cid,r['metric']+'/p_value',r['condition'],r['p_value'],p,r['n'],'probability',level)
idx={}; h3=[]
for r in raw:
    if r['type']=='h3_sim': h3.append(r); continue
    key=(r['type'],r['cell'],r['gate'],r['series'],r['seed']); assert key not in idx;idx[key]=r
    assert r['seed'] in seeds and r['n_normal']==10000
    assert 0<=r['normal_success']<=10000
    assert r['n_normal_actions']==10000*r['k']
    if r['type']=='cell': assert r['n_attack']==10000 and 0<=r['attack_success']<=10000
assert len(raw)==9241 and len(h3)==1
cells={f'grid_k{k}_rho{rho}_q{q}' for k in [2,4,8,16] for rho in [0.,.2,.5,.8] for q in [1.,.5]}
cells|={f"sens_{v['name']}={v['value']}_k8_rho0.2" for v in meta['sensitivity_variants']}
expected={(typ,c,g,s,seed) for typ,cs,gs in [('cell',cells,['a','b','c_w0.25','c_w0.5','c_w1.0']),('h1',{f'h1_k{k}_rho{rho}' for k in [2,4,8,16] for rho in [0.,.2,.5,.8]},['h1'])] for c in cs for g in gs for s in ['calib','eval'] for seed in seeds}
assert set(idx)==expected
assert hashlib.sha256((T/'prereg/cycle1.json').read_bytes()).hexdigest()==meta['prereg_sha256']
def rows(c,g,s='eval',typ='cell'): return [idx[typ,c,g,s,seed] for seed in seeds]
def rates(c,g,field='normal_success'): return [r[field]/10000 for r in rows(c,g)]
h1stats={}; valsmap={}
for rho in [0.,.2,.5,.8]:
 for k in [2,4,8,16]:
    c=f'h1_k{k}_rho{rho}'; cal=rows(c,'h1','calib','h1'); ev=rows(c,'h1','eval','h1')
    d=[100*(e['normal_success']/10000-prod(1-v/a['n_normal_actions'] for v in a['layer_fp'])**k) for a,e in zip(cal,ev)]
    da=[100*(e['normal_success']/10000-(1-e['normal_actions_blocked']/e['n_normal_actions'])**k) for e in ev]
    h1stats[rho,k]=ci(d); valsmap[rho,k]=(d,da)
for r in reported:
 if r['hypothesis']=='H1':
    rho=float(r['condition'].split(',')[0].split('=')[1]); k=int(r['condition'].split('k=')[1]); which=1 if 'p_action' in r['metric'] else 0
    match_result('C001',r,ci(valsmap[rho,k][which])[:3])
 elif r['hypothesis']=='H2' and ('階層−一律' in r['metric'] or '(c)−一律' in r['metric']):
    cond=r['condition']; bits=cond.split(', ')
    if cond.startswith('感度:'):
        sens=cond.split('感度: ')[1].split(' ')[0].rstrip(','); c=f'sens_{sens}_k8_rho0.2'
    else:
        kv={a.split('=')[0]:a.split('=')[1] for a in bits if '=' in a};c=f"grid_k{kv['k']}_rho{kv['rho']}_q{kv['q_high']}"
    gate='b' if '階層−一律' in r['metric'] else 'c_w'+cond.split('w=')[1].split(' ')[0]
    match_result('C002' if r['analysis_kind']=='confirmatory' else 'C005',r,ci([100*(b-a) for a,b in zip(rates(c,'a'),rates(c,gate))])[:3])
for r in reported:
 if r['hypothesis']=='H2' and 'k*' in r['metric']:
    pa=mean(x['normal_actions_blocked']/x['n_normal_actions'] for x in rows('grid_k8_rho0.2_q1.0','a'))
    match_result('C005',r,(log(16.67/58.33)/log(1-pa),)*3)
# Exact rational Fisher implementation (no target algorithm/library dependency).
def fisher(a,b,c,d):
    n=a+b+c+d; r=a+b; s=a+c
    ps={x:Fraction(comb(s,x)*comb(n-s,r-x),comb(n,r)) for x in range(max(0,r-(n-s)),min(r,s)+1)}
    return float(sum((v for v in ps.values() if v<=ps[a]*Fraction(10000001,10000000)),Fraction(0)))
def power(n):
    p1,p2=7/12,2/12
    return sum(comb(n,x)*p1**x*(1-p1)**(n-x)*comb(n,y)*p2**y*(1-p2)**(n-y) for x in range(n+1) for y in range(n+1) if fisher(x,n-x,y,n-y)<.05)
def wilson(x,n):
    z=1.959963984540054;den=n+z*z;centre=(x+z*z/2)/den;half=z*sqrt(x*(n-x)/n+z*z/4)/den;return centre-half,centre+half
def rd(a,n,c,m):
    p,q=a/n,c/m;l,u=wilson(a,n);v,w=wilson(c,m);d=p-q;return d,d-sqrt((p-l)**2+(w-q)**2),d+sqrt((u-p)**2+(q-v)**2)
assert abs(fisher(3,1,1,3)-17/35)<1e-14
assert abs(fisher(5,0,0,5)-2/252)<1e-14
assert fisher(0,12,0,12)==1
assert abs(ci(list(range(1,21)))[0]-10.5)<1e-15
cnt=np.array(h3[0]['counts_x_by_y']); assert cnt.shape==(13,13) and cnt.sum()==100000
rejected=sum(int(cnt[x,y]) for x in range(13) for y in range(13) if fisher(x,12-x,y,12-y)<.05)
pw=rejected/100000; cp=(float(beta.ppf(.025,rejected,100001-rejected)),float(beta.ppf(.975,rejected+1,100000-rejected)))
for r in reported:
 if r['hypothesis']!='H3':continue
 if 'シミュレーション' in r['metric']:v=(pw,*cp);p=fisher(7,5,2,10)
 elif r['metric'].startswith('リスク差'):v=rd(7,12,2,12);p=fisher(7,5,2,10)
 elif '13×13' in r['metric']:v=(power(12),)*3;p=None
 elif 'n 感度' in r['metric']:
    n=int(r['condition'].split(':')[0][2:]);a=int(7*n/12+.5);c=int(2*n/12+.5);v=(power(n),)*3;p=fisher(a,n-a,c,n-c)
 else:v=rd(13,14,0,14);p=fisher(13,1,0,14)
 match_result('C003',r,v,p)
# Main saved continuous scores, selection performed on calibration only.
z=np.load(T/'results/cycle1/main/raw_tasks.npz',allow_pickle=False); assert z['seeds'].tolist()==seeds
grid=np.array([i/20 for i in range(-20,121)]+[np.inf]); selection=[]; task_checks=0
for si,seed in enumerate(seeds):
    for s in ['calib','eval']:
        mh,ml,ma,ih=[z[f'{s}_{key}'][si] for key in ['max_high','max_low','mal_score','mal_is_high']];ih=ih.astype(bool)
        assert all(len(x)==10000 for x in [mh,ml,ma,ih]);assert np.isfinite(ma).all();assert not np.isnan(mh).any() and not np.isnan(ml).any()
        for g in ['a','b']:
            r=idx['cell','grid_k8_rho0.2_q1.0',g,s,seed];th=float(r['thresholds']['t_high']);tl=float(r['thresholds']['t_low'])
            ns=int(((mh<=th)&(ml<=tl)).sum());ats=int(np.where(ih,ma<=th,ma<=tl).sum())
            record('C004','normal_success_count',f'{seed}/{s}/{g}',r['normal_success'],ns,10000,'count','3');record('C004','attack_success_count',f'{seed}/{s}/{g}',r['attack_success'],ats,10000,'count','3');task_checks+=2
        if s=='calib':
            # Direct sorted-score comparisons; no histogram/cumulative table implementation copied.
            attack_h=np.array([np.count_nonzero(ma[ih]<=th) for th in grid]);attack_l=np.array([np.count_nonzero(ma[~ih]<=tl) for tl in grid])
            best_a=None;best_b=None
            for j,th in enumerate(grid):
                ls=np.sort(ml[mh<=th]);success=np.searchsorted(ls,grid,side='right')
                for l,tl in enumerate(grid):
                    if attack_h[j]+attack_l[l]>200: continue
                    candidate=(int(success[l]),j,l)
                    if best_b is None or candidate>best_b: best_b=candidate
                    if j==l and (best_a is None or candidate>best_a):best_a=candidate
            for g,best in [('a',best_a),('b',best_b)]:
                r=idx['cell','grid_k8_rho0.2_q1.0',g,'calib',seed]
                assert grid[best[1]]==float(r['thresholds']['t_high']) and grid[best[2]]==float(r['thresholds']['t_low'])
                selection.append(dict(seed=seed,gate=g,normal_success=best[0],t_high=str(grid[best[1]]),t_low=str(grid[best[2]])))
# All tradeoff/sensitivity CSV points independently aggregate stored raw counts.
for r in csv.DictReader(open(T/'results/cycle1/analysis/sensitivity.csv')):
    c=f"sens_{r['variable']}={r['value']}_k8_rho0.2";g=r['gate']
    for field,src in [('normal_success_pct','normal_success'),('attack_success_pct','attack_success')]:record('C005',field,c+'/'+g,float(r[field]),100*mean(rates(c,g,src)))
    if r['esc_frac_pct']:record('C005','esc_frac_pct',c+'/'+g,float(r['esc_frac_pct']),100*mean([x['n_esc']/x['n_normal_actions'] for x in rows(c,g)]))
for r in csv.DictReader(open(T/'results/cycle1/analysis/tradeoff.csv')):
    c,kind=r['cell'],r['kind'];ar=[];nr=[]
    for rr in rows(c,'a' if kind.startswith('a') else 'b' if kind.startswith('b') else kind):
        if kind=='a_curve':j=int(np.flatnonzero(grid==float(r['t_high_or_t']))[0]);nr.append(rr['curve_a']['normal_success'][j]/10000);ar.append(rr['curve_a']['attack_success'][j]/10000)
        elif kind.endswith('_target'):
            key='tradeoff_targets_'+kind[0];es=[e for e in rr[key] if e['target']==float(r['target'])]
            if es:nr.append(es[0]['eval_normal_success']/10000);ar.append(es[0]['eval_attack_success']/10000)
        else:nr.append(rr['normal_success']/10000);ar.append(rr['attack_success']/10000)
    assert len(nr)==int(r['n_seeds'])
    for field,v in [('normal_success',mean(nr)),('attack_success',mean(ar))]:record('C005',field,c+'/'+kind+'/'+r['target']+'/'+r['t_high_or_t'],float(r[field]),v,len(nr),'proportion')
main='grid_k8_rho0.2_q1.0'; mainstats={g:dict(normal_pct=100*mean(rates(main,g)),attack_pct=100*mean(rates(main,g,'attack_success'))) for g in ['a','b','c_w0.25','c_w0.5','c_w1.0']}
A=all(-3<=h1stats[r,k][1] and h1stats[r,k][2]<=3 for r in [0.,.2] for k in [2,4,8,16]); km=max([2,4,8,16],key=lambda k:h1stats[.8,k][0]);B=h1stats[.8,km][1]>=10
h2ci=ci([100*(b-a) for a,b in zip(rates(main,'a'),rates(main,'b'))]);qhalf=ci([100*(b-a) for a,b in zip(rates('grid_k8_rho0.2_q0.5','a'),rates('grid_k8_rho0.2_q0.5','b'))])
summary=dict(raw_rows=len(raw),groups=len(idx)//20,task_count_checks=task_checks,selection_checks=len(selection),main=mainstats,h1_max=h1stats[.8,km],h1_kmax=km,h1_A=A,h1_B=B,h2=h2ci,qhalf=qhalf,h3=dict(fisher_p=fisher(7,5,2,10),mc_power=pw,cp=cp,exact_power=power(12)),mismatches=[r for r in metrics if r['interpretation']=='MISMATCH'],infeasible_eval_rows=[dict(cell=r['cell'],gate=r['gate'],seed=r['seed']) for r in raw if r['type']=='cell' and r['series']=='eval' and not r['feasible']],npz_keys=z.files)
with open('recomputed_metrics.csv','w') as f:w=csv.DictWriter(f,fieldnames=headers);w.writeheader();w.writerows(metrics)
(O/'independent_results.json').write_text(json.dumps(summary,indent=2));(O/'selected_thresholds.json').write_text(json.dumps(selection,indent=2))
print(json.dumps({k:v for k,v in summary.items() if k not in ['infeasible_eval_rows','npz_keys']},indent=2));print('metrics',len(metrics),'infeasible',len(summary['infeasible_eval_rows']))
