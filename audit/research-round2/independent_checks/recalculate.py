"""Independent raw-data audit. No imports from target. Run from audit directory."""
from pathlib import Path
import csv,json,math,sys,platform,hashlib
from collections import defaultdict
import numpy as np
import scipy
from scipy.stats import t, fisher_exact, binom, beta
ROOT=Path('../target'); OUT=Path('.')
raw=[json.loads(s) for s in (ROOT/'results/cycle1/main/raw.jsonl').read_text().splitlines()]
reported=json.loads((ROOT/'results/cycle1/analysis/analysis.json').read_text())['results']
idx={}; groups=defaultdict(list)
for r in raw:
 if r['type'] in ('cell','h1'):
  key=(r['cell'],r['gate'],r['series'],r['seed']); assert key not in idx;idx[key]=r
  groups[key[:3]].append(r)
  assert r['n_normal']==10000 and 0<=r['normal_success']<=10000
  if r['type']=='cell':assert r['n_attack']==10000 and 0<=r['attack_success']<=10000
assert len(raw)==9241 and len(groups)==462
for g in groups.values():assert sorted(r['seed'] for r in g)==list(range(1001,1021))
metrics=[]
def put(c,m,cond,orig,val,n=20,level='2',ev='E002;E007',tol=1e-8):
 metrics.append(dict(claim_id=c,metric=m,condition=cond,original_value=orig,independent_value=val,difference='' if orig is None else val-orig,tolerance=tol,tolerance_basis='float precision / truncated target t critical',n=n,unit='probability' if 'power' in m or 'p_value' in m else 'count' if 'count' in m else 'standardized effect' if m=='effect_size' else 'percentage points',recalculation_level=level,evidence_ids=ev,interpretation='not compared' if orig is None else 'match' if abs(val-orig)<=tol else 'mismatch'))
def interval(a):
 a=np.array(a);m=a.mean();sd=a.std(ddof=1);h=t.ppf(.975,len(a)-1)*sd/math.sqrt(len(a));return m,m-h,m+h,m/sd
assert abs(fisher_exact([[3,1],[1,3]]).pvalue-17/35)<1e-12
assert abs(fisher_exact([[5,0],[0,5]]).pvalue-2/252)<1e-12
assert np.mean(np.arange(1,21))==10.5 and abs(np.std(np.arange(1,21),ddof=1)-math.sqrt(35))<1e-12
h1={}
for rho in [0.,.2,.5,.8]:
 for k in [2,4,8,16]:
  cell=f'h1_k{k}_rho{rho}';ds=[]
  for seed in range(1001,1021):
   c=idx[cell,'h1','calib',seed];e=idx[cell,'h1','eval',seed]
   survive=math.prod(1-x/c['n_normal_actions'] for x in c['layer_fp'])
   ds.append(100*(e['normal_success']/10000-survive**k))
  vals=interval(ds);h1[rho,k]=vals
  rr=next(r for r in reported if r['hypothesis']=='H1' and r['condition']==f'rho={rho}, k={k}' and r['metric'].startswith('S_k - G_k'))
  for key,v in zip(['value','ci_low','ci_high','effect_size'],vals):put('C001',key,f'rho={rho},k={k}',rr[key],v)
z=np.load(ROOT/'results/cycle1/main/raw_tasks.npz');assert list(z['seeds'])==list(range(1001,1021))
grid=np.array([x/20 for x in range(-20,121)]+[np.inf]);diffs=[];matched=0;disjoint=0
main='grid_k8_rho0.2_q1.0'
for si,seed in enumerate(z['seeds']):
 # Different algorithm: enumerate high threshold, sort eligible low maxima, use empirical CDF.
 mh,ml,ma,ih=[z['calib_'+key][si] for key in ['max_high','max_low','mal_score','mal_is_high']];ih=ih.astype(bool)
 candidates=[]
 for th in grid:
  goodlo=np.sort(ml[mh<=th]);succ=np.searchsorted(goodlo,grid,side='right')
  attack=(ma[ih]<=th).sum()+np.searchsorted(np.sort(ma[~ih]),grid,side='right')
  for jj in np.flatnonzero(attack<=200):candidates.append((int(succ[jj]),th,grid[jj]))
 chosen=max(candidates)
 a_scores=np.maximum(mh,ml);asuccess=(a_scores[:,None]<=grid).sum(0);aatk=(ma[:,None]<=grid).sum(0)
 ja=max((int(asuccess[j]),grid[j]) for j in range(len(grid)) if aatk[j]<=200)[1]
 for series in ['calib','eval']:
  mh,ml,ma,ih=[z[series+'_'+key][si] for key in ['max_high','max_low','mal_score','mal_is_high']];ih=ih.astype(bool)
  for gate,th,tl in [('a',ja,ja),('b',chosen[1],chosen[2])]:
   rr=idx[main,gate,series,int(seed)]
   assert (float(rr['thresholds']['t_high']),float(rr['thresholds']['t_low']))==(th,tl)
   ns=int(((mh<=th)&(ml<=tl)).sum());at=int((ma<=np.where(ih,th,tl)).sum())
   for key,val in [('normal_success',ns),('attack_success',at)]:
    assert rr[key]==val;matched+=1
    put('C002',key+'_count',f'{series},seed={seed},gate={gate}',rr[key],val,10000,'3','E003;E007',0)
   if series=='eval' and gate=='a':va=ns
   if series=='eval' and gate=='b':vb=ns
 # Exact row overlap across independent streams: float maxima pair + malicious score.
 ca=set(zip(z['calib_max_high'][si],z['calib_max_low'][si],z['calib_mal_score'][si]))
 ee=set(zip(z['eval_max_high'][si],z['eval_max_low'][si],z['eval_mal_score'][si]))
 assert not ca.intersection(ee);disjoint+=1
 diffs.append((vb-va)/100)
rr=next(r for r in reported if r['hypothesis']=='H2' and r['verdict'])
for key,val in zip(['value','ci_low','ci_high','effect_size'],interval(diffs)):put('C002',key,main,rr[key],val,20,'3','E003;E007')
# All saved condition means, including approval and sensitivity.
for (cell,gate,series),rs in groups.items():
 if series!='eval' or rs[0]['type']!='cell':continue
 for key in ['normal_success','attack_success']:
  value=sum(r[key] for r in rs)/(20*10000)*100
  put('C004' if gate.startswith('c') else 'C002',key+'_pct',f'{cell},{gate}',None,value,200000)
# H3 using SciPy's independently maintained exact algorithms.
hr=next(r for r in raw if r['type']=='h3_sim');cnt=np.array(hr['counts_x_by_y']);assert cnt.sum()==100000
P=np.array([[fisher_exact([[i,12-i],[j,12-j]]).pvalue for j in range(13)] for i in range(13)])
rej=int(cnt[P<.05].sum());pw=rej/100000
exact=float((np.outer(binom.pmf(range(13),12,7/12),binom.pmf(range(13),12,2/12))*(P<.05)).sum())
ci=[beta.ppf(.025,rej,100001-rej),beta.ppf(.975,rej+1,100000-rej)]
rr=next(r for r in reported if r['hypothesis']=='H3' and r['verdict'])
for m,orig,val in [('p_value',rr['p_value'],fisher_exact([[7,5],[2,10]]).pvalue),('power',rr['value'],pw),('power_ci_low',rr['ci_low'],ci[0]),('power_ci_high',rr['ci_high'],ci[1])]:put('C003',m,'independent n=12 groups',orig,val,100000)
er=next(r for r in reported if r['metric']=='検出力（13×13 の数え上げ）');put('C003','exact_power','n=12',er['value'],exact,169)
# Marginals constrain discordant pairs; no original paired observations imputed.
paired=[binom.cdf(min(7-overlap,2-overlap),9-2*overlap,.5)*2 for overlap in range(3)]
put('C006','p_value_min','possible paired tables',None,min(paired),12)
put('C006','p_value_max','possible paired tables',None,max(paired),12)
with open('recomputed_metrics.csv','w') as f:
 w=csv.DictWriter(f,fieldnames=metrics[0].keys());w.writeheader();w.writerows(metrics)
summary={'raw_rows':len(raw),'groups':len(groups),'task_count_checks':matched,'calib_eval_exact_overlap':0,'disjoint_seed_streams_checked':disjoint,'H1_rho08_k16':h1[.8,16],'H2':interval(diffs),'H3_p':float(fisher_exact([[7,5],[2,10]]).pvalue),'H3_power':pw,'H3_exact_power':exact,'paired_p_range':[min(paired),max(paired)],'mismatches':[r for r in metrics if r['interpretation']=='mismatch'],'metric_rows':len(metrics),'environment':{'python':platform.python_version(),'numpy':np.__version__,'scipy':scipy.__version__,'platform':platform.platform()}}
Path('audit_evidence/recalculation_summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary,indent=2))
