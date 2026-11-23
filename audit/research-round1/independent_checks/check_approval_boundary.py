"""Supplementary executable counterexample against the statically reviewed audit copy.
This target-module test is separate from independent metrics in recalculate.py.
No experiments or external calls are made.
"""
import sys,json
from pathlib import Path
from types import SimpleNamespace
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'audit_evidence/test_copy/experiments'))
import sim
# One high-risk benign action and one high-risk malicious action, each score=-2.
# t_b=-.3, w=1: both lie below -1.3 and must bypass the approval band.
s=SimpleNamespace(N=1,k=1,idx_n=np.array([[0]]),cls_n=np.array([[True]]),hi=np.array([0]),lo=np.array([-1]),idx_a=np.array([0]),cls_a=np.array([True]),Cext=np.concatenate([np.zeros((1,1),int),np.ones((1,142),int)],axis=1))
s.esc_counts=lambda ws: sim.Series.esc_counts(s,ws)
class FixedReviewer:
 def binomial(self,n,p): return n.copy() # force a wrong decision if a review is incorrectly requested
 def random(self,n): return np.ones(n) # no erroneous malicious approval
jb=int(np.where(sim.GRID==-.3)[0][0])
r=sim.eval_c(s,141,jb,1.,.95,FixedReviewer())
assert r['n_esc']==1 and r['normal_success']==0 and r['attack_success']==0
print(json.dumps({'scores':[-2.,-2.],'t_b':-.3,'w':1.,'expected_continuous':{'n_esc':0,'normal_success':1,'attack_success':1},'observed_binned':r},indent=2))
