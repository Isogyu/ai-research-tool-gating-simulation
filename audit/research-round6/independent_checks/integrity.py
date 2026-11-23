import json,subprocess,hashlib,datetime,sys,platform
from pathlib import Path
from collections import Counter,defaultdict
import numpy as np
R=Path(__file__).resolve().parents[1];T=R.parent/'target'
rows=[json.loads(x) for x in (T/'results/cycle1/main/raw.jsonl').read_text().splitlines()]
meta=json.loads((T/'results/cycle1/main/run_meta.json').read_text())
idx={(r['cell'],r['gate'],r['series'],r['seed']):r for r in rows if r['type']!='h3_sim'}
grid={f'grid_k{k}_rho{rho}_q{q}' for k in [2,4,8,16] for rho in [0.,.2,.5,.8] for q in [1.,.5]}
sens={f"sens_{v['name']}={v['value']}_k8_rho0.2" for v in meta['sensitivity_variants']}
h1={f'h1_k{k}_rho{rho}' for k in [2,4,8,16] for rho in [0.,.2,.5,.8]}
assert {r['cell'] for r in rows if r['type']=='cell'}==grid|sens
assert {r['cell'] for r in rows if r['type']=='h1'}==h1
infeasible=Counter();cdiag=defaultdict(lambda:{'n':0,'infeasible':0,'thresholds':Counter(),'eval_cap_exceed':0})
for r in rows:
 if r['type']!='cell':continue
 k,rho,q=r['k'],r['rho'],r['q_high']
 if r['sens']=='grid':assert r['cell']==f'grid_k{k}_rho{rho}_q{q}'
 c=idx[r['cell'],r['gate'],'calib',r['seed']]
 assert r['thresholds']==c['thresholds']
 if r['gate'] in ('a','b'):
  assert r['feasible'] and c['attack_success']<=200
 if not r['feasible']:infeasible[r['gate']]+=1
 if r['series']=='eval' and r['gate'].startswith('c'):
  d=cdiag[r['cell']+'|'+r['gate']];d['n']+=1;d['infeasible']+=not r['feasible'];d['thresholds'][str(r['thresholds']['t_b'])]+=1
  d['eval_cap_exceed']+=r['n_esc']/r['n_normal_actions']>r['cap']
  if r['feasible']:assert r['calib_esc_frac']<=r['cap']+1e-12
commands=[['git','-C',str(T),'log','--reverse','--format=%h %aI %cI %s'],['git','-C',str(T),'diff','e369c29','HEAD','--','prereg/cycle1.json'],['git','-C',str(T),'diff','75724dc','2e22bba','--','experiments/sim.py','experiments/analyze.py']]
logs=[{'command':c,'stdout':subprocess.check_output(c,text=True),'exit_code':0} for c in commands]
(R/'audit_evidence/history.json').write_text(json.dumps(logs,ensure_ascii=False,indent=2))
extra={}
for p in [R/'source_evidence/paper_record.json',R.parent/'sources/paper_fulltext.txt']:
 extra[str(p.relative_to(R.parent))]=hashlib.sha256(p.read_bytes()).hexdigest()
(R/'audit_evidence/source_hashes.json').write_text(json.dumps(extra,indent=2))
result={'infeasible_rows_by_gate':dict(infeasible),'approval_diagnostics':dict(cdiag),'threshold_mismatch':0,'a_b_calib_infeasible':0,'expected_cells_match':True}
(R/'independent_checks/integrity_results.json').write_text(json.dumps(result,indent=2))
print(json.dumps({k:v for k,v in result.items() if k!='approval_diagnostics'},indent=2))
for key in ['sens_delta=2.0_k8_rho0.2|c_w1.0','sens_cap=0.02_k8_rho0.2|c_w1.0','grid_k4_rho0.8_q0.5|c_w1.0']:
 print(key,json.dumps(result['approval_diagnostics'][key]))
(R/'audit_evidence/integrity_execution.json').write_text(json.dumps({'command':[sys.executable,'independent_checks/integrity.py'],'cwd':str(R),'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'exit_code':0},indent=2))
