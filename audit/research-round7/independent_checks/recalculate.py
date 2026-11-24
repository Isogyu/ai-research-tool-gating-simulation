"""Read saved data only; no target imports. Run from audit directory with specified venv."""
import csv,json,math,hashlib,platform,datetime
from pathlib import Path
from collections import Counter,defaultdict
import numpy as np
T=Path('../target'); O=Path('.')
rows=[json.loads(l) for l in (T/'results/cycle1/main/raw.jsonl').open()]
analysis=json.loads((T/'results/cycle1/analysis/analysis.json').read_text())['results']
meta=json.loads((T/'results/cycle1/main/run_meta.json').read_text())
prereg=json.loads((T/'prereg/cycle1.json').read_text())
results=[]; checks={}
def record(cid,metric,condition,orig,val,n,unit='percentage points',level=2,evidence='E002;E004;E009'):
    delta=val-orig if orig is not None else None
    if metric=='effect_size': unit='dimensionless'
    tol=0 if unit=='count' else 1e-8
    results.append(dict(claim_id=cid,metric=metric,condition=condition,original_value=orig,independent_value=val,difference=delta,tolerance=tol,tolerance_basis='exact integer' if tol==0 else 'absolute numeric integration/roundoff',n=n,unit=unit,recalculation_level=level,evidence_ids=evidence,interpretation='match' if delta is not None and abs(delta)<=1e-8 else 'audit derived' if orig is None else 'DIFFERENT'))
def ci(v):
    v=np.asarray(v,float)
    if v.size<2 or not np.isfinite(v).all(): raise ValueError('undefined')
    mean=float(np.mean(v));sd=float(np.std(v,ddof=1));half=2.093024054408263*sd/math.sqrt(len(v))
    return mean,mean-half,mean+half,mean/sd if sd else None
def fisher(a,b,c,d):
    # Integer enumeration retains exact order of table probabilities.
    r=a+b; col=a+c; total=a+b+c+d
    lo=max(0,r-(total-col));hi=min(r,col)
    weights=[math.comb(col,x)*math.comb(total-col,r-x) for x in range(lo,hi+1)]
    obs=weights[a-lo]
    return sum(w for w in weights if w<=obs*(1+1e-7))/math.comb(total,r)
def cp(k,n):
    def tail(p,start,end):
        if p<=0: return float(start<=0<=end)
        if p>=1:return float(start<=n<=end)
        return math.fsum(math.exp(math.lgamma(n+1)-math.lgamma(i+1)-math.lgamma(n-i+1)+i*math.log(p)+(n-i)*math.log1p(-p)) for i in range(start,end+1))
    def root(start,end,increasing):
        low,high=0.,1.
        for _ in range(48):
            mid=(low+high)/2
            if (tail(mid,start,end)>.025)==increasing:high=mid
            else:low=mid
        return (low+high)/2
    return (root(k,n,True) if k else 0.,root(0,k,False) if k<n else 1.)
def rates(cell,gate,series='eval',field='normal_success'):
    rr=sorted((r for r in rows if r.get('cell')==cell and r.get('gate')==gate and r['series']==series),key=lambda r:r['seed'])
    assert [r['seed'] for r in rr]==list(range(1001,1021))
    den='n_attack' if field=='attack_success' else 'n_normal'
    return np.array([r[field]/r[den] for r in rr])
# Independent implementation checks.
assert abs(fisher(3,1,1,3)-17/35)<1e-14
assert abs(fisher(5,0,0,5)-2/252)<1e-14
assert fisher(6,6,6,6)==1
assert abs(cp(0,10)[1]-(1-.025**.1))<1e-12
assert abs(cp(10,10)[0]-.025**.1)<1e-12
assert ci(range(1,21))[0]==10.5
try:ci([]);raise AssertionError('empty input accepted')
except ValueError:pass
assert np.all(np.array([0.,1.,math.inf])<=np.array([0.,1.,math.inf]))
assert int(((np.array([-math.inf,1.])<=0)&(np.array([0.,1.])<=1)).sum())==1
checks['artificial_and_boundary_examples']='passed'
# Row completeness, duplicates, denominators and preregistration hash.
key=lambda r:(r.get('type'),r.get('seed'),r.get('cell'),r.get('gate'),r.get('series'))
assert len({key(r) for r in rows})==len(rows)==9241
assert Counter(r['type'] for r in rows)=={'cell':8600,'h1':640,'h3_sim':1}
groups=defaultdict(list)
for r in rows:
    if r['type']=='h3_sim':continue
    assert r['n_normal']==10000 and 0<=r['normal_success']<=10000
    assert r['n_normal_actions']==10000*r['k']
    if r['type']=='cell':assert r['n_attack']==10000 and 0<=r['attack_success']<=10000
    groups[(r['cell'],r['gate'],r['series'])].append(r['seed'])
assert len(groups)==462 and all(sorted(v)==prereg['seeds'] for v in groups.values())
assert hashlib.sha256((T/'prereg/cycle1.json').read_bytes()).hexdigest()==meta['prereg_sha256']
checks['rows']=len(rows);checks['complete_groups']=len(groups)
# H1: calibration marginal layer errors -> independence prediction -> eval success.
h1={}
for rho in [0.,.2,.5,.8]:
 for k in [2,4,8,16]:
    dif=[]
    for seed in prereg['seeds']:
        rc=next(r for r in rows if r.get('type')=='h1' and r['seed']==seed and r['rho']==rho and r['k']==k and r['series']=='calib')
        re=next(r for r in rows if r.get('type')=='h1' and r['seed']==seed and r['rho']==rho and r['k']==k and r['series']=='eval')
        survival=math.prod(1-count/rc['n_normal_actions'] for count in rc['layer_fp'])
        dif.append(100*(re['normal_success']/re['n_normal']-survival**k))
    h1[rho,k]=ci(dif)
    orig=next(r for r in analysis if r['hypothesis']=='H1' and r['condition']==f'rho={rho}, k={k}' and r['metric'].startswith('S_k - G_k'))
    for fld,v in zip(['value','ci_low','ci_high','effect_size'],h1[rho,k]):record('C001',fld,f'rho={rho}, k={k}',orig[fld],v,20)
A=all(-3<=h1[r,k][1] and h1[r,k][2]<=3 for r in [0.,.2] for k in [2,4,8,16])
best=max([2,4,8,16],key=lambda k:h1[.8,k][0]);B=h1[.8,best][1]>=10
rejectA=any(h1[r,k][1]>3 or h1[r,k][2]<-3 for r in [0.,.2] for k in [2,4,8,16])
rejectB=all(h1[.8,k][2]<10 for k in [2,4,8,16])
checks['H1']='supported' if A and B else 'not_supported' if rejectA or rejectB else 'inconclusive'
# H2 task-score independent calibration. Direct filtered order statistics, not target 2D cumulative histogram.
z=np.load(T/'results/cycle1/main/raw_tasks.npz',allow_pickle=False)
grid=np.array([i/20 for i in range(-20,121)]+[math.inf])
main='grid_k8_rho0.2_q1.0';pair={g:[] for g in ['a','b']};att={g:[] for g in ['a','b']}
for i,seed in enumerate(z['seeds']):
 h,l,m,cl=[z['calib_'+x][i] for x in ['max_high','max_low','mal_score','mal_is_high']]
 ah=np.searchsorted(np.sort(m[cl.astype(bool)]),grid,side='right');al=np.searchsorted(np.sort(m[~cl.astype(bool)]),grid,side='right')
 choices={}
 aa=ah+al
 ns=np.searchsorted(np.sort(np.maximum(h,l)),grid,side='right')
 feasible=[j for j in range(len(grid)) if aa[j]<=200]
 ja=max(feasible,key=lambda j:(ns[j],j));choices['a']=(ja,ja)
 cand=[]
 for j,th in enumerate(grid):
    counts=np.searchsorted(np.sort(l[h<=th]),grid,side='right')
    for jj in np.flatnonzero(ah[j]+al<=200):cand.append((int(counts[jj]),j,int(jj)))
 _,jh,jl=max(cand);choices['b']=(jh,jl)
 for g,(jh,jl) in choices.items():
    for s in ['calib','eval']:
        th,tl=grid[jh],grid[jl]
        h,l,m,cl=[z[s+'_'+x][i] for x in ['max_high','max_low','mal_score','mal_is_high']]
        ns=int(((h<=th)&(l<=tl)).sum());na=int((m<=np.where(cl,th,tl)).sum())
        rr=next(r for r in rows if r.get('cell')==main and r['seed']==int(seed) and r['gate']==g and r['series']==s)
        assert float(rr['thresholds']['t_high'])==th and float(rr['thresholds']['t_low'])==tl
        for field,value in [('normal_success',ns),('attack_success',na)]:
            assert rr[field]==value
            record('C002',field,f'seed={seed};gate={g};series={s}',rr[field],value,10000,'count',3,'E003;E002;E009')
        if s=='eval':pair[g].append(ns/10000);att[g].append(na/10000)
orig=next(r for r in analysis if r['hypothesis']=='H2' and r['verdict'])
c=ci(100*(np.array(pair['b'])-pair['a']))
for fld,v in zip(['value','ci_low','ci_high','effect_size'],c):record('C002',fld,main,orig[fld],v,20,level=3,evidence='E003;E004;E009')
for g in pair:
 record('C002','normal_success_pct',g,None,100*np.mean(pair[g]),200000,level=3,evidence='E003;E004;E009')
 record('C002','attack_success_pct',g,None,100*np.mean(att[g]),200000,level=3)
checks['H2']='inconclusive' if max(np.mean(att[g]) for g in att)>.025 else 'supported' if c[1]>=20 else 'not_supported' if c[2]<20 else 'inconclusive'
checks['task_score_threshold_selection_and_counts']='80 gate/series/seed combinations matched'
# Main calibration/eval multivariate exact duplicate checks: same score vector means same generated task.
normal=[];attack=[]
for s in ['calib','eval']:
    normal.append(set(zip(z[s+'_max_high'].ravel(),z[s+'_max_low'].ravel(),z[s+'_n_high_actions'].ravel())))
    attack.append(set(zip(z[s+'_mal_score'].ravel(),z[s+'_mal_is_high'].ravel())))
checks['calib_eval_normal_exact_duplicates']=len(normal[0]&normal[1])
checks['calib_eval_attack_exact_duplicates']=len(attack[0]&attack[1])
# H3: exact hypergeometric Fisher and binomial power; saved Monte Carlo joint frequency table.
pobs=fisher(7,5,2,10)
rej=np.array([[fisher(x,12-x,y,12-y)<.05 for y in range(13)] for x in range(13)])
r=next(r for r in rows if r['type']=='h3_sim');cnt=np.array(r['counts_x_by_y']);assert cnt.shape==(13,13) and cnt.sum()==100000
success=int(cnt[rej].sum());power=success/100000;limits=cp(success,100000)
w=lambda x,p:math.comb(12,x)*p**x*(1-p)**(12-x)
exact=math.fsum(w(x,7/12)*w(y,2/12) for x in range(13) for y in range(13) if rej[x,y])
orig=next(r for r in analysis if r['hypothesis']=='H3' and r['verdict'])
for fld,v in [('p_value',pobs),('value',power),('ci_low',limits[0]),('ci_high',limits[1])]:record('C003',fld,'independent groups n=12',orig[fld],v,100000,'probability')
record('C003','exact_power','independent groups n=12',None,exact,169,'probability')
checks['H3']='not_supported' if pobs<.05 or limits[0]>=.8 else 'supported' if limits[1]<.8 else 'inconclusive'
# Exploratory effects asserted in retained documents, independently from all saved row counts.
for cid,cell in [('C004','grid_k8_rho0.2_q0.5')]+[('C005',f'sens_delta={d}_k8_rho0.2') for d in [2.,3.,3.5]]:
    vals=ci(100*(rates(cell,'b')-rates(cell,'a')))
    cond='k=8, rho=0.2, q_high=0.5' if cid=='C004' else f'感度: delta={float(cell.split("=")[1].split("_")[0])} (k=8, rho=0.2)'
    orig=next(r for r in analysis if r['hypothesis']=='H2' and r['condition']==cond and r['metric'].startswith('正常タスク成功率の差 階層'))
    for fld,v in zip(['value','ci_low','ci_high','effect_size'],vals):record(cid,fld,cell,orig[fld],v,20)
checks['research_verdicts']={r['hypothesis']:r['verdict'] for r in analysis if r['verdict']}
assert all(checks[h]==checks['research_verdicts'][h] for h in ['H1','H2','H3'])
assert all(r['interpretation']!='DIFFERENT' for r in results)
with open('recomputed_metrics.csv','w') as f:
    wr=csv.DictWriter(f,fieldnames=list(results[0]));wr.writeheader();wr.writerows(results)
Path('independent_checks/check_results.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2))
print(json.dumps(checks,ensure_ascii=False,indent=2));print('metric rows',len(results),'all compared values within tolerance')
