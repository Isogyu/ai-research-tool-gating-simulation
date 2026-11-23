"""Independent saved-data audit. No target modules are imported. Run from audit cwd."""
import csv, json, math, hashlib
from fractions import Fraction
from pathlib import Path
from statistics import NormalDist
from collections import Counter, defaultdict
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
T=ROOT.parent/'target'
OUT=ROOT/'independent_checks'
raw=[json.loads(s) for s in (T/'results/cycle1/main/raw.jsonl').read_text().splitlines()]
analysis=json.loads((T/'results/cycle1/analysis/analysis.json').read_text())['results']
pr=json.loads((T/'prereg/cycle1.json').read_text())
meta=json.loads((T/'results/cycle1/main/run_meta.json').read_text())
seeds=pr['seeds']; grid=np.array([round(-1+i/20,2) for i in range(141)]+[math.inf])
idx={}; groups=defaultdict(list)
for r in raw:
 if r['type'] in ('cell','h1'):
  key=(r['cell'],r['gate'],r['series'],r['seed'])
  assert key not in idx
  idx[key]=r; groups[key[:3]].append(r)
  assert r['n_normal']==10000 and r['n_normal_actions']==10000*r['k']
  assert 0<=r['normal_success']<=10000
  if r['type']=='cell': assert r['n_attack']==10000 and 0<=r['attack_success']<=10000
assert len(raw)==9241 and len(idx)==9240 and len(groups)==462
assert all(sorted(r['seed'] for r in rs)==seeds for rs in groups.values())
assert meta['prereg_sha256']==hashlib.sha256((T/'prereg/cycle1.json').read_bytes()).hexdigest()
assert set(r['cell'] for r in raw if r['type']=='cell')==({f'grid_k{k}_rho{rho}_q{q}' for k in [2,4,8,16] for rho in [0.0,0.2,0.5,0.8] for q in [1.0,0.5]}|{f"sens_{v['name']}={v['value']}_k8_rho0.2" for v in meta['sensitivity_variants']})

# t quantile by numeric integration of its density, rather than target constant.
def tcdf(x,df=19):
 nodes=np.linspace(0,x,4097)
 f=math.exp(math.lgamma((df+1)/2)-math.lgamma(df/2))/math.sqrt(df*math.pi)*(1+nodes**2/df)**(-(df+1)/2)
 return .5+x/(4096*3)*(f[0]+f[-1]+4*f[1:-1:2].sum()+2*f[2:-1:2].sum())
l,h=0.,4.
for _ in range(48):
 m=(l+h)/2
 if tcdf(m)<.975:l=m
 else:h=m
tcrit=(l+h)/2

def stats(x):
 x=np.asarray(x,float)
 if len(x)!=20 or not np.isfinite(x).all(): raise ValueError('invalid seed vector')
 m=float(x.mean()); sd=float(x.std(ddof=1)); d=tcrit*sd/math.sqrt(20)
 return {'value':m,'ci_low':m-d,'ci_high':m+d,'effect_size':m/sd if sd else None}

def fisher(a,b,c,d):
 # Rational combinatorial enumeration using row-total formulation.
 n=a+b+c+d; r=a+b; col=a+c
 probs=[Fraction(math.comb(r,x)*math.comb(n-r,col-x),math.comb(n,col)) for x in range(max(0,col-(n-r)),min(r,col)+1)]
 observed=Fraction(math.comb(r,a)*math.comb(n-r,c),math.comb(n,col))
 return float(sum((p for p in probs if p<=observed*Fraction(10000001,10000000)),Fraction()))

def power(n,p1,p2):
 return sum(math.comb(n,x)*p1**x*(1-p1)**(n-x)*math.comb(n,y)*p2**y*(1-p2)**(n-y) for x in range(n+1) for y in range(n+1) if fisher(x,n-x,y,n-y)<.05)

def cp(k,n):
 # Invert binomial upper and lower tails, log-summed independently.
 i=np.arange(n+1); logcomb=np.array([math.lgamma(n+1)-math.lgamma(int(j)+1)-math.lgamma(n-int(j)+1) for j in i])
 def tail(p,lower):
  terms=logcomb+i*math.log(p)+(n-i)*math.log1p(-p)
  return float(np.exp(terms[:k+1] if lower else terms[k:]).sum())
 bounds=[]
 for lower in [False,True]:
  if not lower and k==0:bounds.append(0.);continue
  if lower and k==n:bounds.append(1.);continue
  a,b=1e-15,1-1e-15
  for _ in range(55):
   p=(a+b)/2
   if (tail(p,lower)>.025)==lower:a=p
   else:b=p
  bounds.append((a+b)/2)
 return bounds

def tv(x):return math.inf if x=='inf' else float(x)
def count(mh,ml,ma,hi,th,tl):
 return int(((mh<=th)&(ml<=tl)).sum()),int(np.where(hi,ma<=th,ma<=tl).sum())
# Independent implementation checks, including degenerate and threshold boundaries.
assert abs(fisher(3,1,1,3)-17/35)<1e-14
assert fisher(0,0,0,0)==1 and fisher(5,0,0,5)==2/252
assert power(2,1.,0.)==0.0 and power(5,1.,0.)==1.0
assert count(np.array([1.,-math.inf]),np.array([0.,2.]),np.array([1.,2.]),np.array([1,0]),1.,math.inf)==(2,2)
assert cp(0,10)[0]==0 and abs(cp(0,10)[1]-(1-.025**.1))<1e-10
assert abs(cp(10,10)[0]-.025**.1)<1e-10
try:stats([]);raise AssertionError('empty accepted')
except ValueError:pass
assert stats([1.]*20)['value']==1 and stats([1.]*20)['effect_size'] is None

metrics=[]; comparisons=[]
def put(cid,metric,condition,original,value,n=20,unit='points',level=2,evidence='E004;E006;E008',tol=1e-9):
 diff=value-original
 metrics.append(dict(claim_id=cid,metric=metric,condition=condition,original_value=original,independent_value=value,difference=diff,tolerance=tol,tolerance_basis='floating point / independent numerical integration',n=n,unit=unit,recalculation_level=level,evidence_ids=evidence,interpretation='match' if abs(diff)<=tol else 'mismatch'))
 if abs(diff)>tol:comparisons.append(metrics[-1])
def compare_stat(cid,a,s,level=2):
 for key in ['value','ci_low','ci_high','effect_size']:
  if a[key] is not None and s[key] is not None:put(cid,a['metric']+' / '+key,a['condition'],a[key],s[key],level=level,unit='dimensionless' if key=='effect_size' else 'points',tol=1e-7 if 'ci_' in key else 1e-9)
def get(cell,g,series='eval'):return [idx[cell,g,series,s] for s in seeds]
def rates(cell,g,field='normal_success'):
 return np.array([r[field]/(r['n_attack'] if field=='attack_success' else r['n_normal']) for r in get(cell,g)])
h1={}; sanity={}
for rho in [0.,.2,.5,.8]:
 for k in [2,4,8,16]:
  cell=f'h1_k{k}_rho{rho}'
  c=get(cell,'h1','calib'); e=get(cell,'h1')
  vals=[100*(b['normal_success']/10000-math.prod(1-x/a['n_normal_actions'] for x in a['layer_fp'])**k) for a,b in zip(c,e)]
  act=[100*(b['normal_success']/10000-(1-b['normal_actions_blocked']/b['n_normal_actions'])**k) for b in e]
  h1[rho,k]=stats(vals);sanity[rho,k]=stats(act)
for a in analysis:
 cond=a['condition'];metric=a['metric']
 if a['hypothesis']=='H1':
  if 'max_k' in metric:s=h1[.8,16]
  else:
   rho,k=cond.split(', '); key=(float(rho.split('=')[1]),int(k.split('=')[1]));s=(sanity if '(1-p_action)' in metric else h1)[key]
  compare_stat('C006' if '(1-p_action)' in metric else 'C001',a,s)
 elif a['hypothesis']=='H2' and metric.startswith('正常タスク成功率の差'):
  if cond.startswith('感度: '):
   name=cond[4:].split(' (')[0].split(', w=')[0]
   cell=f'sens_{name}_k8_rho0.2'
  else:
   bits=cond.split(', '); k=int(bits[0].split('=')[1]);rho=float(bits[1].split('=')[1]);q=float(bits[2].split('=')[1]);cell=f'grid_k{k}_rho{rho}_q{q}'
  gate='c_w'+cond.split('w=')[1].split(' ')[0] if '(c)' in metric else 'b'
  cid='C005' if cell.startswith('sens_delta') else 'C004' if cell=='grid_k8_rho0.2_q0.5' else 'C002'
  compare_stat(cid,a,stats(100*(rates(cell,gate)-rates(cell,'a'))))

# Main task-level data: all seeds, calibration and evaluation; full grid calibration.
z=np.load(T/'results/cycle1/main/raw_tasks.npz',allow_pickle=False)
assert z['seeds'].tolist()==seeds
npz_checks=[]; overlaps=[];main='grid_k8_rho0.2_q1.0'
for si,seed in enumerate(seeds):
 signatures={}
 for series in ['calib','eval']:
  mh,ml,ma,hi=[z[f'{series}_{key}'][si] for key in ['max_high','max_low','mal_score','mal_is_high']]
  hi=hi.astype(bool)
  assert len(mh)==len(ml)==len(ma)==len(hi)==10000 and not any(np.isnan(a).any() for a in [mh,ml,ma])
  signatures[series]=set(zip(mh.tolist(),ml.tolist(),ma.tolist()))
  # direct sorted-score counts, rather than target's binning/cumulative histogram.
  H=mh[:,None]<=grid;L=ml[:,None]<=grid
  normal=H.astype(np.int64).T@L.astype(np.int64)
  atk=(np.sort(ma[hi]).searchsorted(grid,side='right')[:,None]+np.sort(ma[~hi]).searchsorted(grid,side='right')[None,:])
  for gate in ['a','b']:
   r=idx[main,gate,series,seed];th,tl=map(tv,[r['thresholds']['t_high'],r['thresholds']['t_low']])
   ns,ats=count(mh,ml,ma,hi,th,tl)
   for field,v in [('normal_success',ns),('attack_success',ats)]:put('C002',field,f'{seed}/{series}/{gate}',r[field],v,n=10000,unit='count',level=3,evidence='E005;E008',tol=0)
   if series=='calib':
    candidates=[]
    for j in range(142):
     for lidx in ([j] if gate=='a' else range(142)):
      if atk[j,lidx]<=200:candidates.append((int(normal[j,lidx]),j,lidx))
    if not candidates:raise AssertionError('no feasible candidate')
    _,besth,bestl=max(candidates)
    assert th==grid[besth] and tl==grid[bestl]
   npz_checks.append({'seed':seed,'series':series,'gate':gate,'normal_success':ns,'attack_success':ats,'threshold_verified':series=='calib'})
 overlaps.append(len(signatures['calib']&signatures['eval']))
assert sum(overlaps)==0
(OUT/'task_checks.json').write_text(json.dumps({'checks':npz_checks,'exact_calib_eval_score_tuple_overlap':overlaps},indent=2))

# H3: reject region from exact rational tables; CP uncertainty of saved MC only.
h3=next(r for r in raw if r['type']=='h3_sim');cnt=np.array(h3['counts_x_by_y'])
assert cnt.shape==(13,13) and cnt.sum()==100000 and (cnt>=0).all()
rej=sum(int(cnt[x,y]) for x in range(13) for y in range(13) if fisher(x,12-x,y,12-y)<.05)
pobs=fisher(7,5,2,10);pw=rej/100000; bounds=cp(rej,100000);pex=power(12,7/12,2/12)
a=next(a for a in analysis if a['hypothesis']=='H3' and a['verdict'])
for key,v in [('p_value',pobs),('value',pw),('ci_low',bounds[0]),('ci_high',bounds[1])]:put('C003','H3 '+key,'n=12 independent groups',a[key],v,n=100000 if key!='p_value' else 24,unit='probability',tol=1e-7)
a=next(a for a in analysis if a['metric']=='検出力（13×13 の数え上げ）')
put('C003','exact_power','n=12 independent groups',a['value'],pex,unit='probability')
for a in analysis:
 if a['hypothesis']=='H3' and a['condition'].startswith('n=') and a['metric'].startswith('p 値と厳密'):
  n=int(a['condition'].split(':')[0][2:]);x=int(math.floor(7*n/12+.5));y=int(math.floor(2*n/12+.5))
  put('C003','sensitivity Fisher p',f'n={n}',a['p_value'],fisher(x,n-x,y,n-y),unit='probability')
  put('C003','sensitivity exact_power',f'n={n}',a['value'],power(n,7/12,2/12),unit='probability')

# All recorded tradeoff curves and target summaries (saved counts only).
trade=json.loads((T/'results/cycle1/analysis/tradeoff.json').read_text())
for cell,d in trade.items():
 ea=get(cell,'a')
 for field in ['normal_success','attack_success']:
  actual=np.array([r['curve_a'][field] for r in ea]).mean(axis=0)/10000
  for j,v in enumerate(actual):put('C002','tradeoff a '+field,cell+f'/j={j}',d['a_curve'][field][j],float(v),unit='rate')
 for gate in ['a','b']:
  allentries=defaultdict(list)
  for r in get(cell,gate):
   for e in r['tradeoff_targets_'+gate]:allentries[e['target']].append(e)
  for e in d[gate+'_targets']:
   entries=allentries[e['target']];assert len(entries)==20
   for field in ['normal_success','attack_success']:
    value=np.mean([q['eval_'+field] for q in entries])/10000
    put('C002',f'tradeoff {gate} target {field}',cell+f"/target={e['target']}",e[field],float(value),unit='rate')

A=all(-3<=h1[r,k]['ci_low'] and h1[r,k]['ci_high']<=3 for r in [0.,.2] for k in [2,4,8,16]);best=max([2,4,8,16],key=lambda k:h1[.8,k]['value']);B=h1[.8,best]['ci_low']>=10
h2=stats(100*(rates(main,'b')-rates(main,'a')))
security={g:float(rates(main,g,'attack_success').mean()) for g in ['a','b']}
summary={'row_count':len(raw),'group_count':len(groups),'tcrit':tcrit,'H1':{'A':A,'B':B,'max_k':best,'rho0.2_k16':h1[.2,16],'rho0.8_k16':h1[.8,16]},'H2':h2,'attack_rates':security,'normal_rates':{g:float(rates(main,g).mean()) for g in ['a','b']},'q0.5_effect':stats(100*(rates('grid_k8_rho0.2_q0.5','b')-rates('grid_k8_rho0.2_q0.5','a'))),'delta_effects':{str(v):stats(100*(rates(f'sens_delta={v}_k8_rho0.2','b')-rates(f'sens_delta={v}_k8_rho0.2','a'))) for v in [2.0,3.0,3.5]},'H3':{'p':pobs,'rejections':rej,'MC_power':pw,'CP95':bounds,'exact_power':pex},'verdicts':{'H1':'supported' if A and B else 'inconclusive','H2':'supported' if h2['ci_low']>=20 and max(security.values())<=.025 else 'inconclusive','H3':'supported' if pobs>=.05 and bounds[1]<.8 else 'inconclusive'},'metric_rows':len(metrics),'mismatches':comparisons,'npz_checks':len(npz_checks),'feasibility_flags':dict(Counter((r['gate']+':'+str(r['feasible'])) for r in raw if r['type']=='cell' and r['series']=='eval'))}
with (ROOT/'recomputed_metrics.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(metrics[0]));w.writeheader();w.writerows(metrics)
(OUT/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2))
print(json.dumps(summary,ensure_ascii=False,indent=2))
