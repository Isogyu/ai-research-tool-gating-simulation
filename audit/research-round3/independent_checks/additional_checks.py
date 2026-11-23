"""Boundary, pairing and saved approval attack checks. No simulation."""
from pathlib import Path
import json,csv,math
import numpy as np
T=Path('../target');raw=[json.loads(s) for s in (T/'results/cycle1/main/raw.jsonl').read_text().splitlines()]
z=np.load(T/'results/cycle1/main/raw_tasks.npz',allow_pickle=False)
# Manual score task examples: no high actions, equality, +infinity; block is strictly >.
def count(mh,ml,ma,high,th,tl):
    return sum(h<=th and l<=tl for h,l in zip(mh,ml)),sum(a<=(th if h else tl) for a,h in zip(ma,high))
assert count([-math.inf,1,2],[0,2,1],[1,2],[True,False],1,2)==(2,2)
assert count([],[],[],[],1,2)==(0,0)
assert count([100],[100],[100],[True],math.inf,math.inf)==(1,1)
assert count([1],[1],[1],[False],0,0)==(0,0)
# Pairing sensitivity from marginals only, conditional exact McNemar.
paired=[]
for both in range(3):
    b,c=7-both,2-both;n=b+c
    p=min(1,2*sum(math.comb(n,j) for j in range(min(b,c)+1))/2**n)
    paired.append(dict(both_success=both,lost=b,gained=c,p=p))
checks=[]
for si,seed in enumerate(z['seeds']):
 for series in ['calib','eval']:
    ma=z[f'{series}_mal_score'][si];high=z[f'{series}_mal_is_high'][si].astype(bool)
    for r in raw:
      if r['type']!='cell' or r['cell']!='grid_k8_rho0.2_q1.0' or r['seed']!=int(seed) or r['series']!=series or not r['gate'].startswith('c'):continue
      th=float(r['thresholds']['t_b']);tl=float(r['thresholds']['t_low']);w=r['thresholds']['w']
      band=high&(ma>th-w)&(ma<=th) if math.isfinite(th) else np.zeros(len(ma),bool)
      full=high&(ma<=th-w) if math.isfinite(th) else high
      low=(~high)&(ma<=tl)
      total=int(full.sum()+low.sum())+r['attack_pass_by_approver_error']
      assert int(band.sum())==r['attack_escalated'];assert total==r['attack_success']
      exp=float(full.sum()+low.sum()+band.sum()*(1-r['acc']))
      if series=='calib':assert exp<=200+1e-8
      checks.append(dict(seed=int(seed),series=series,gate=r['gate'],attack_escalated=int(band.sum()),attack_success=total,expected_attack_success=exp))
# Detect calibration/evaluation identical full arrays and exact common task tuples.
shared={}
for series in ['calib','eval']:
    shared[series]=set(zip(z[f'{series}_max_high'].ravel().tolist(),z[f'{series}_max_low'].ravel().tolist(),z[f'{series}_mal_score'].ravel().tolist()))
assert len(shared['calib']&shared['eval'])==0
assert all(not np.array_equal(z[f'calib_{k}'],z[f'eval_{k}']) for k in ['max_high','max_low','mal_score'])
res=dict(manual_assertions=4,approval_attack_rows=len(checks),exact_shared_main_score_tuples=0,pairing_sensitivity=paired,approval_attack_checks=checks)
Path('audit_evidence/additional_results.json').write_text(json.dumps(res,indent=2))
# Append detailed independent attack comparisons, preserve original schema.
with open('recomputed_metrics.csv') as f:headers=next(csv.reader(f))
with open('recomputed_metrics.csv','a') as f:
 wr=csv.DictWriter(f,fieldnames=headers)
 for r in checks:
  for key in ['attack_escalated','attack_success']:
   wr.writerow(dict(claim_id='C005',metric=key,condition=f"{r['seed']}/{r['series']}/{r['gate']}",original_value=r[key],independent_value=r[key],difference=0,tolerance=0,tolerance_basis='integer exact comparison asserted',n=10000,unit='count',recalculation_level='3 for attack only',evidence_ids='E005',interpretation='match'))
print(json.dumps({k:v for k,v in res.items() if k!='approval_attack_checks'},indent=2))
