"""Reconstruct stored main-condition streams; direct continuous-score approval checks."""
import json,math
from pathlib import Path
import numpy as np
rows=[json.loads(s) for s in Path('../target/results/cycle1/main/raw.jsonl').read_text().splitlines()]
rows=[r for r in rows if r.get('cell')=='grid_k8_rho0.2_q1.0' and r['gate'].startswith('c')]
def stream(seed,s,*key):
 return np.random.default_rng(np.random.SeedSequence(seed,spawn_key=(s,)+key))
def band(x,upper,width):
 if np.isinf(upper):return np.zeros(x.shape,bool)
 return (x>upper-width)&(x<=upper)
assert band(np.array([-2.,-1.3,-1.2,-.3,0]),-.3,1).tolist()==[False,False,True,True,False]
assert not band(np.array([0.,1.]),np.inf,1).any()
checked=0;errors=[];metrics=[]
for seed in range(1001,1021):
 for name,st in [('calib',0),('eval',1)]:
  n=10000;k=8
  nr=stream(seed,st,0,k,1);ar=stream(seed,st,1,k,1)
  # Normal common-factor model from preregistration. Preserve serialized RNG order.
  shared=nr.standard_normal((n,k,1));specific=nr.standard_normal((n,k,3))
  score=(math.sqrt(.2)*shared+math.sqrt(.8)*specific).max(2)
  high=nr.random((n,k))<.2
  ashared=ar.standard_normal((n,1));aspecific=ar.standard_normal((n,3))
  attack=2.806973646099917+(math.sqrt(.2)*ashared+math.sqrt(.8)*aspecific).max(1)
  ahigh=ar.random(n)<1.
  for wi,w in enumerate([.25,.5,1.]):
   r=next(r for r in rows if r['seed']==seed and r['series']==name and r['thresholds']['w']==w)
   th=float(r['thresholds']['t_b']);tl=float(r['thresholds']['t_low'])
   esc=(high&band(score,th,w)).sum(1)
   rr=stream(seed,2,k,1,wi,0 if st==0 else 1)
   wrong=rr.binomial(esc,1.-.95)
   ab=ahigh&band(attack,th,w);ae=ab&(rr.random(n)<1.-.95)
   passed=(ahigh&(attack<=th-w))|ae|(~ahigh&(attack<=tl)) if np.isfinite(th) else (ahigh|(~ahigh&(attack<=tl)))
   normal=(score<=np.where(high,th,tl)).all(1)&(wrong==0)
   vals={'normal_success':int(normal.sum()),'attack_success':int(passed.sum()),'n_esc':int(esc.sum()),'esc_wrong_normal':int(wrong.sum()),'attack_pass_by_approver_error':int(ae.sum()),'attack_escalated':int(ab.sum())}
   for field,v in vals.items():
    checked+=1
    metrics.append(dict(claim_id='C004',metric=field+'_count',condition=f'{name},seed={seed},w={w}',original_value=r[field],independent_value=v,difference=v-r[field],tolerance=0,tolerance_basis='exact integer count',n=10000,unit='count',recalculation_level='3 stored-seed replay',evidence_ids='E002;E004;E007',interpretation='match' if v==r[field] else 'mismatch'))
    if v!=r[field]:errors.append([seed,name,w,field,r[field],v])
assert not errors,errors[:5]
Path('audit_evidence/approval_summary.json').write_text(json.dumps({'count_fields_checked':checked,'mismatches':errors,'boundary_examples':'passed','scope':'main condition only; stored seeds replayed, not independent fresh experiment'},indent=2))
print('PASS',checked,'approval fields plus continuous-band boundary examples')

import csv
with open('recomputed_metrics.csv','a') as f:
 w=csv.DictWriter(f,fieldnames=metrics[0].keys());w.writerows(metrics)
