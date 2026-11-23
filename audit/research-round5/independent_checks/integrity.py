"""Leak checks on saved synthetic main task scores, not on target modules."""
import json
from pathlib import Path
from collections import Counter
import numpy as np
base=Path(__file__).resolve().parents[1]
z=np.load(base.parent/'target/results/cycle1/main/raw_tasks.npz',allow_pickle=False)
normal={};attack={};within={}
for series in ['calib','eval']:
 a=list(zip(z[series+'_max_high'].ravel().tolist(),z[series+'_max_low'].ravel().tolist()))
 b=z[series+'_mal_score'].ravel().tolist()
 normal[series]=set(a);attack[series]=set(b)
 within[series]={'normal_count':len(a),'normal_unique':len(normal[series]),'attack_count':len(b),'attack_unique':len(attack[series])}
result={'normal_score_pair_overlap_calib_eval':len(normal['calib']&normal['eval']),'attack_score_overlap_calib_eval':len(attack['calib']&attack['eval']),'within':within,'scope':'All saved 20 seeds. Other cells/H1 have aggregate counts only; sample-level overlap there is Not Tested. Common random numbers across parameter variants are intentional.'}
(base/'independent_checks/integrity.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
