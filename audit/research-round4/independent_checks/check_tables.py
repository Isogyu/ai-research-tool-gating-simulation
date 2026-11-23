from pathlib import Path
from collections import defaultdict
import json,csv,math
import numpy as np
ROOT=Path(__file__).resolve().parents[1]; T=ROOT.parent/'target'
rows=[json.loads(x) for x in (T/'results/cycle1/main/raw.jsonl').read_text().splitlines()];groups=defaultdict(list)
for r in rows:
 if r['type']=='cell' and r['series']=='eval': groups[r['cell'],r['gate']].append(r)
grid=[i/20 for i in range(-20,121)]+[math.inf]
ncheck=0
for row in csv.DictReader((T/'results/cycle1/analysis/tradeoff.csv').open()):
 cell,kind=row['cell'],row['kind']; rs=groups[cell,kind if kind.startswith('c_') else kind[0]]
 if kind=='a_curve':
  j=grid.index(float(row['t_high_or_t'])); ns=[r['curve_a']['normal_success'][j] for r in rs]; ats=[r['curve_a']['attack_success'][j] for r in rs]
 elif kind.endswith('_target'):
  target=float(row['target']); es=[p for r in rs for p in r['tradeoff_targets_'+kind[0]] if p['target']==target]
  ns=[e['eval_normal_success'] for e in es]; ats=[e['eval_attack_success'] for e in es]
 else: ns=[r['normal_success'] for r in rs]; ats=[r['attack_success'] for r in rs]
 assert len(ns)==int(row['n_seeds'])==20
 assert abs(sum(ns)/len(ns)/10000-float(row['normal_success']))<1e-12
 assert abs(sum(ats)/len(ats)/10000-float(row['attack_success']))<1e-12
 ncheck+=1
sens=0
for row in csv.DictReader((T/'results/cycle1/analysis/sensitivity.csv').open()):
 rs=groups[f"sens_{row['variable']}={row['value']}_k8_rho0.2",row['gate']]
 for col,field,denom in [('normal_success_pct','normal_success','n_normal'),('attack_success_pct','attack_success','n_attack'),('esc_frac_pct','n_esc','n_normal_actions')]:
  if row[col]: assert abs(sum(r[field]/r[denom]*100 for r in rs)/20-float(row[col]))<1e-10
 sens+=1
# Pooled cross-split duplicates across all 20 seeds, beyond per-seed comparisons.
z=np.load(T/'results/cycle1/main/raw_tasks.npz',allow_pickle=False)
normal={s:set(zip(z[f'{s}_max_high'].ravel(),z[f'{s}_max_low'].ravel())) for s in ['calib','eval']}
mal={s:set(z[f'{s}_mal_score'].ravel()) for s in ['calib','eval']}
result={'tradeoff_csv_rows':ncheck,'sensitivity_csv_rows':sens,'pooled_normal_max_pair_cross_split_overlap':len(normal['calib']&normal['eval']),'pooled_mal_score_cross_split_overlap':len(mal['calib']&mal['eval']), 'note':'Exact stored score comparisons only; no full action score overlap or near-duplicate text test possible/meaningful for these continuous synthetic data.'}
(ROOT/'audit_evidence/table_checks.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
