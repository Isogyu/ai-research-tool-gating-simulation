"""Rebuild saved CSV tables from raw counts; independent of target aggregators."""
import csv,json,math
from pathlib import Path
from statistics import mean,median
from collections import defaultdict
A=Path(__file__).resolve().parents[1]; T=A.parent/'target'
raw=[json.loads(x) for x in (T/'results/cycle1/main/raw.jsonl').read_text().splitlines()]
groups=defaultdict(list)
for r in raw:
 if r['type']=='cell' and r['series']=='eval': groups[(r['cell'],r['gate'])].append(r)
records=[]
def record(metric,condition,old,new,n=20):
 records.append(dict(claim_id='C008',metric=metric,condition=condition,original_value=old,independent_value=new,difference=new-old,tolerance=1e-12,tolerance_basis='floating arithmetic',n=n,unit='rate',recalculation_level=2,evidence_ids='E006',interpretation='match' if abs(new-old)<=1e-12 else 'mismatch'))
for table in csv.DictReader((T/'results/cycle1/analysis/tradeoff.csv').open()):
 cell,kind=table['cell'],table['kind']; gate=kind[0]; rs=groups[(cell,gate if gate in ['a','b'] else kind)]
 if kind=='a_curve':
  threshold=float(table['t_high_or_t']); j=141 if math.isinf(threshold) else round((threshold+1)*20)
  values={k:mean(r['curve_a'][k][j]/r['n_normal' if k=='normal_success' else 'n_attack'] for r in rs) for k in ['normal_success','attack_success']}
 elif kind in ['a_target','b_target']:
  target=float(table['target']); entries=[e for r in rs for e in r['tradeoff_targets_'+gate] if e['target']==target]
  assert len(entries)==20
  values={k:mean(e['eval_'+k]/10000 for e in entries) for k in ['normal_success','attack_success']}
 else:
  values={k:mean(r[k]/10000 for r in rs) for k in ['normal_success','attack_success']}
 assert len(rs)==20 and int(table['n_seeds'])==20
 for k,v in values.items(): record('tradeoff_'+k,cell+' '+kind+' target='+table['target']+' t='+table['t_high_or_t'],float(table[k]),v)
for table in csv.DictReader((T/'results/cycle1/analysis/sensitivity.csv').open()):
 cell='sens_'+table['variable']+'='+table['value']+'_k8_rho0.2'
 rs=groups[(cell,table['gate'])]
 for name,count,den in [('normal_success_pct','normal_success','n_normal'),('attack_success_pct','attack_success','n_attack'),('esc_frac_pct','n_esc','n_normal_actions')]:
  if table[name]!='': record(name,cell+' '+table['gate'],float(table[name]),100*mean(r[count]/r[den] for r in rs))
with (A/'recomputed_metrics.csv').open('a') as f:
 csv.DictWriter(f,fieldnames=list(records[0])).writerows(records)
print(json.dumps({'table_comparisons':len(records),'mismatches':sum(r['interpretation']=='mismatch' for r in records)}))
