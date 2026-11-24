"""Independent audit: stdlib/numpy only; never import target modules.
Run from audit directory with the designated venv python.
"""
import csv, json, math, hashlib, sys, platform, datetime
from pathlib import Path
from collections import defaultdict,Counter
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
T=ROOT.parent/'target'
A=T/'results/cycle1/analysis'
rows=[json.loads(s) for s in (T/'results/cycle1/main/raw.jsonl').read_text().splitlines()]
reported=json.loads((A/'analysis.json').read_text())['results']
meta=json.loads((T/'results/cycle1/main/run_meta.json').read_text())
prereg=json.loads((T/'prereg/cycle1.json').read_text())
assert hashlib.sha256((T/'prereg/cycle1.json').read_bytes()).hexdigest()==meta['prereg_sha256']
seeds=list(range(1001,1021)); idx={}; groups=defaultdict(list)
for line,r in enumerate(rows,1):
 if r['type']=='h3_sim': continue
 key=(r['cell'],r['gate'],r['series'],r['seed'])
 assert key not in idx
 assert r['n_normal']==10000 and 0<=r['normal_success']<=10000
 assert r['n_normal_actions']==10000*r['k']
 if r['type']=='cell':
  assert r['n_attack']==10000 and 0<=r['attack_success']<=10000
 idx[key]=r; groups[key[:3]].append(r['seed'])
assert len(rows)==meta['n_raw_rows']==9241
assert all(sorted(v)==seeds for v in groups.values())
assert len(groups)==(32+11)*5*2+16*2
assert meta['seeds']==prereg['seeds']==seeds

def get(cell,gate,series): return [idx[(cell,gate,series,s)] for s in seeds]
def ci(x):
 x=np.asarray(x,float); n=len(x)
 if n<2: raise ValueError('CI undefined')
 m=float(x.mean());sd=float(x.std(ddof=1));h=2.093024054408263*sd/math.sqrt(n)
 return m,m-h,m+h,sd,m/sd if sd else None

def fisher(a,b,c,d):
 n1,n2=a+b,c+d; total=n1+n2;s=a+c
 if min(a,b,c,d)<0 or total==0: raise ValueError('invalid table')
 weights=[math.comb(n1,x)*math.comb(n2,s-x) for x in range(max(0,s-n2),min(n1,s)+1)]
 obs=math.comb(n1,a)*math.comb(n2,c)
 return sum(v for v in weights if v<=obs*(1+1e-7))/sum(weights)

def betacf(a,b,x):
 qab=a+b;qap=a+1;qam=a-1;c=1.;d=1-qab*x/qap
 if abs(d)<1e-300:d=1e-300
 d=1/d;h=d
 for m in range(1,1000):
  aa=m*(b-m)*x/((qam+2*m)*(a+2*m))
  d=1+aa*d;c=1+aa/c
  if abs(d)<1e-300:d=1e-300
  if abs(c)<1e-300:c=1e-300
  d=1/d;h*=d*c
  aa=-(a+m)*(qab+m)*x/((a+2*m)*(qap+2*m))
  d=1+aa*d;c=1+aa/c
  if abs(d)<1e-300:d=1e-300
  if abs(c)<1e-300:c=1e-300
  d=1/d;delta=d*c;h*=delta
  if abs(delta-1)<3e-14:return h
 raise RuntimeError('beta convergence')
def ibeta(x,a,b):
 if x<=0:return 0.
 if x>=1:return 1.
 bt=math.exp(math.lgamma(a+b)-math.lgamma(a)-math.lgamma(b)+a*math.log(x)+b*math.log1p(-x))
 if x<(a+1)/(a+b+2):return bt*betacf(a,b,x)/a
 return 1-bt*betacf(b,a,1-x)/b
def bq(p,a,b):
 lo,hi=0.,1.
 for _ in range(80):
  mid=(lo+hi)/2
  if ibeta(mid,a,b)<p:lo=mid
  else:hi=mid
 return (lo+hi)/2
def cp(k,n):
 if n<=0 or not 0<=k<=n:raise ValueError('invalid binomial counts')
 return (bq(.025,k,n-k+1) if k else 0.,bq(.975,k+1,n-k) if k<n else 1.)

# Hand and boundary fixtures (audit implementation only).
assert abs(fisher(3,1,1,3)-.4857142857142857)<1e-14
assert abs(fisher(5,0,0,5)-2/252)<1e-14
assert fisher(6,6,6,6)==1
assert fisher(0,12,0,12)==1
for args in [(0,0),(-1,10),(11,10)]:
 try:cp(*args)
 except ValueError:pass
 else:raise AssertionError
assert abs(cp(0,10)[1]-(1-.025**.1))<1e-12
assert abs(cp(10,10)[0]-.025**.1)<1e-12
assert ci([1]*20)[:3]==(1.,1.,1.)
for x in ([],[1]):
 try:ci(x)
 except ValueError:pass
 else:raise AssertionError
assert np.sum(np.array([0.,1.,2.])<=1.)==2 # equality passes
assert np.sum(np.array([-np.inf,1.])<=np.inf)==2
out=[];checks={}
def add(cl,metric,cond,orig,val,n=20,unit='points',level='2',e='E003;E005;E009'):
 diff=float(val)-float(orig) if orig is not None else ''
 out.append(dict(claim_id=cl,metric=metric,condition=cond,original_value=orig if orig is not None else '',independent_value=val,difference=diff,tolerance=1e-9,tolerance_basis='float arithmetic / t quantile rounding; counts exact',n=n,unit=unit,recalculation_level=level,evidence_ids=e,interpretation='match' if diff!='' and abs(diff)<=1e-9 else 'independent diagnostic' if diff=='' else 'mismatch'))
def match_metrics(cl,metric,condition,values,original):
 v=ci(values)
 for name,old,new in zip(('mean','ci_low','ci_high','sd','d_z'),(original['value'],original['ci_low'],original['ci_high'],None,original['effect_size']),v):
  if new is not None:add(cl,metric+':'+name,condition,old,new,unit='points' if name!='d_z' else 'ratio')
 return v
# H1: all 16 cells; calibration layer FPR -> independent OR approximation.
h1={}; geom=[]
for rho in (0.,.2,.5,.8):
 for k in (2,4,8,16):
  cal=get(f'h1_k{k}_rho{rho}','h1','calib');ev=get(f'h1_k{k}_rho{rho}','h1','eval')
  d=[];da=[]
  for c,r in zip(cal,ev):
   per_pass=math.prod(1-v/c['n_normal_actions'] for v in c['layer_fp'])
   d.append(100*(r['normal_success']/10000-per_pass**k))
   da.append(100*(r['normal_success']/10000-(1-r['normal_actions_blocked']/r['n_normal_actions'])**k))
  orig=next(r for r in reported if r['hypothesis']=='H1' and r['condition']==f'rho={rho}, k={k}' and r['metric'].startswith('S_k - G_k'))
  h1[(rho,k)]=match_metrics('C001','S-G',f'rho={rho},k={k}',d,orig)
  orig2=next(r for r in reported if r['hypothesis']=='H1' and r['condition']==f'rho={rho}, k={k}' and r['metric'].startswith('S_k - (1-p_action)'))
  geom.append(match_metrics('C006','S-(1-p_action)^k',f'rho={rho},k={k}',da,orig2))
A_ok=all(h1[r,k][1]>=-3 and h1[r,k][2]<=3 for r in (0.,.2) for k in (2,4,8,16))
km=max((2,4,8,16),key=lambda k:h1[.8,k][0]);B_ok=h1[.8,km][1]>=10
checks['H1']={'A':A_ok,'B':B_ok,'kmax':km,'max_ci':h1[.8,km]}
# H2: reconstruct every main-condition a/b calibration and evaluation from continuous saved scores.
z=np.load(T/'results/cycle1/main/raw_tasks.npz',allow_pickle=False)
assert np.array_equal(z['seeds'],seeds)
grid=np.array([round(-1+i*.05,2) for i in range(141)]+[np.inf])
cell='grid_k8_rho0.2_q1.0';score_counts=[];thresholds=[]
def select(mh,ml,ma,ish):
 if len(ma)==0 or not (len(mh)==len(ml)==len(ma)==len(ish)):raise ValueError('missing data')
 if any(np.isnan(a).any() for a in (mh,ml,ma)):raise ValueError('NaN')
 # scan high threshold; sorting surviving low maxima gives all low thresholds.
 best_a=None;best_b=None
 for ih,th in enumerate(grid):
  atk_h=np.count_nonzero(ma[ish]<=th)
  sorted_low=np.sort(ml[mh<=th])
  ns=np.searchsorted(sorted_low,grid,side='right')
  atk_l=np.searchsorted(np.sort(ma[~ish]),grid,side='right')
  for il in np.where(atk_h+atk_l<=200)[0]:
   candidate=(int(ns[il]),ih,int(il))
   if best_b is None or candidate>best_b:best_b=candidate
  if np.count_nonzero(ma<=th)<=200:
   c=(int(ns[ih]),ih,ih)
   if best_a is None or c>best_a:best_a=c
 return best_a,best_b
# Hand case: 201 malicious scores=1, cap=200 means t<1; ties choose .95.
fixture=select(np.zeros(201),np.zeros(201),np.ones(201),np.ones(201,dtype=bool))
assert fixture==((201,39,39),(201,39,141))
fixture2=select(np.zeros(201),np.zeros(201),np.ones(201),np.zeros(201,dtype=bool))
assert fixture2==((201,39,39),(201,141,39))
try:select(np.array([]),np.array([]),np.array([]),np.array([],dtype=bool))
except ValueError:pass
else:raise AssertionError
for i,seed in enumerate(seeds):
 for series in ('calib','eval'):
  assert z[f'{series}_max_high'].shape==(20,10000)
  mh,ml,ma,ish=(z[f'{series}_{s}'][i] for s in ('max_high','max_low','mal_score','mal_is_high'))
  ish=ish.astype(bool)
  assert not any(np.isnan(a).any() for a in (mh,ml,ma))
  assert np.isfinite(ma).all()
  if series=='calib':
   chosen=select(mh,ml,ma,ish)
  for gate,choice in zip(('a','b'),chosen):
   n,ih,il=choice;th,tl=grid[ih],grid[il]
   r=idx[(cell,gate,series,seed)]
   assert th==float(r['thresholds']['t_high']) and tl==float(r['thresholds']['t_low'])
   ns=int(np.sum((mh<=th)&(ml<=tl)))
   atk=int(np.sum(ma<=np.where(ish,th,tl)))
   assert ns==r['normal_success'] and atk==r['attack_success']
   score_counts.append({'seed':seed,'gate':gate,'series':series,'normal_success':ns,'attack_success':atk,'t_high':th,'t_low':tl})
   for metric,v in (('normal_success',ns),('attack_success',atk)):
    add('C002',metric,f'{series},seed={seed},gate={gate}',r[metric],v,n=10000,unit='count',level='3 (saved synthetic scores)',e='E004;E005')
# common scores reused across conditions by design; scan exact overlap calib/eval for leakage.
leak={}
for s in ('max_high','max_low','mal_score'):
 c=z['calib_'+s];v=z['eval_'+s]
 leak[s]={'identical_seed_arrays':sum(np.array_equal(c[i],v[i]) for i in range(20))}
# Full vector signatures, excluding +/-inf sentinels as standalone values.
def signatures(series):
 fields=[z[series+'_'+s].reshape(-1) for s in ('max_high','max_low','mal_score','mal_is_high','n_high_actions')]
 return set(zip(*[a.tolist() for a in fields]))
cs,es=signatures('calib'),signatures('eval')
leak['task_tuple_overlap']=len(cs&es);leak['unique_calib']=len(cs);leak['unique_eval']=len(es)
assert leak['task_tuple_overlap']==0
checks['leakage']=leak
for c in sorted({r['cell'] for r in rows if r['type']=='cell'}):
 ea,eb=get(c,'a','eval'),get(c,'b','eval')
 d=[(b['normal_success']-a['normal_success'])/100 for a,b in zip(ea,eb)]
 ismain=c==cell;cl='C002' if ismain else 'C004' if c.endswith('q0.5') else 'C005' if c.startswith('sens_delta=') else 'C002'
 if c.startswith('sens_'):
  v=ea[0]['sens'];cond=f'感度: {v} (k=8, rho=0.2)'
 else:cond=f"k={ea[0]['k']}, rho={ea[0]['rho']}, q_high={ea[0]['q_high']}"
 orig=next(r for r in reported if r['hypothesis']=='H2' and r['metric'].startswith('正常タスク成功率の差 階層') and (r['condition']==cond or ismain and r['verdict']))
 summary=match_metrics(cl,'normal difference b-a',c,d,orig)
 if ismain:
  checks['H2']={'ci':summary,'gates':{}}
  for g,rs in [('a',ea),('b',eb)]:
   check={m:sum(r[m] for r in rs)/200000 for m in ('normal_success','attack_success')}
   checks['H2']['gates'][g]=check
   for m,v in check.items():add('C002',m+'_rate',g,None,v,n=200000,unit='rate',level='3',e='E004;E005')
# H3 independent enumeration and exact binomial weights.
h3=next(r for r in rows if r['type']=='h3_sim');cnt=np.array(h3['counts_x_by_y']);assert cnt.shape==(13,13) and cnt.sum()==100000
P=np.array([[fisher(x,12-x,y,12-y) for y in range(13)] for x in range(13)])
reject=int(cnt[P<.05].sum());power=reject/100000;bounds=cp(reject,100000)
w1=[math.comb(12,x)*(7/12)**x*(5/12)**(12-x) for x in range(13)]
w2=[math.comb(12,y)*(2/12)**y*(10/12)**(12-y) for y in range(13)]
exact=sum(w1[x]*w2[y] for x in range(13) for y in range(13) if P[x,y]<.05)
p=fisher(7,5,2,10);orig=next(r for r in reported if r['hypothesis']=='H3' and r['verdict'])
for m,o,v in [('Fisher p',orig['p_value'],p),('power MC',orig['value'],power),('power CP low',orig['ci_low'],bounds[0]),('power CP high',orig['ci_high'],bounds[1]),('power exact',next(r for r in reported if r['metric']=='検出力（13×13 の数え上げ）')['value'],exact)]:add('C003',m,'independent groups n=12',o,v,n=100000 if 'MC' in m or 'CP' in m else 24,unit='probability')
checks['H3']={'p':p,'reject_count':reject,'power':power,'CP95':bounds,'exact_power':exact}
# Exploratory pairing sensitivity: margins 7 and 2 imply shared successes 0..2.
paired=[]
for both in range(3):
 b,c=7-both,2-both;n=b+c
 pv=min(1.,2*sum(math.comb(n,j) for j in range(min(b,c)+1))/2**n)
 paired.append({'both_success':both,'b':b,'c':c,'McNemar_exact_p':pv})
checks['paired_sensitivity']=paired
checks['safety_fisher_hypothetical_14v14']=fisher(13,1,0,14)
checks['safety_fisher_actual_margins_14v7_no_independence_claim']=fisher(13,1,0,7)
checks['groups']=len(groups);checks['rows']=len(rows)
checks['max_geometric_residual_points']=max(abs(x[0]) for x in geom)
checks['mismatches']=[r for r in out if r['interpretation']=='mismatch']
assert not checks['mismatches']
with (ROOT/'recomputed_metrics.csv').open('w',newline='') as f:
 wr=csv.DictWriter(f,fieldnames=list(out[0]));wr.writeheader();wr.writerows(out)
(ROOT/'independent_checks/results.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2))
with (ROOT/'independent_checks/task_counts.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(score_counts[0]));w.writeheader();w.writerows(score_counts)
(ROOT/'audit_evidence/recompute_execution.json').write_text(json.dumps({'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'command':[sys.executable,'independent_checks/recompute.py'],'cwd':str(ROOT),'python':sys.version,'numpy':np.__version__,'platform':platform.platform(),'exit_code':0,'metric_rows':len(out),'input_sha256':json.loads((ROOT/'audit_evidence/before.json').read_text())['files']},indent=2))
print(json.dumps(checks,ensure_ascii=False,indent=2))
