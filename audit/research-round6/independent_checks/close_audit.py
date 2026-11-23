from pathlib import Path
import json,hashlib,subprocess,datetime,csv,sys
R=Path(__file__).resolve().parents[1];T=R.parent/'target'
b=json.loads((R/'audit_evidence/before.json').read_text())
files={str(p.relative_to(T)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(T.rglob('*')) if p.is_file() and '.git' not in p.parts}
head=subprocess.check_output(['git','-C',str(T),'rev-parse','HEAD'],text=True).strip()
status=subprocess.check_output(['git','-C',str(T),'status','--porcelain'],text=True)
res={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'files_compared':len(files),'changed':[p for p in files.keys()&b['files'].keys() if files[p]!=b['files'][p]],'added':sorted(files.keys()-b['files'].keys()),'deleted':sorted(b['files'].keys()-files.keys()),'commit_before':b['commit'],'commit_after':head,'status_before':b['status'],'status_after':status}
res['unchanged']=not any(res[k] for k in ['changed','added','deleted']) and head==b['commit'] and status==b['status']
assert res['unchanged']
(R/'audit_evidence/preservation.json').write_text(json.dumps(res,indent=2))
def read(p):
 with (R/p).open() as f:return list(csv.DictReader(f))
cl,ev,iss,metrics=map(read,['claims.csv','evidence.csv','issues.csv','recomputed_metrics.csv'])
assert len(cl)==6 and len(metrics)==544
ids={r['evidence_id'] for r in ev};cids={r['claim_id'] for r in cl}
for r in cl:
 assert r['status'] in ['Verified','Supported','Inconclusive','Contradicted','Not Tested']
 assert set(r['evidence_ids'].split(';'))<=ids
for r in iss:
 assert r['severity'] in ['Critical','Major','Minor','Improvement']
 assert set(r['evidence_ids'].split(';'))<=ids
 if r['claim_ids']:assert set(r['claim_ids'].split(';'))<=cids
for r in metrics:
 assert r['claim_id'] in cids and set(r['evidence_ids'].split(';'))<=ids
 if r['original_value']: assert abs(float(r['difference']))<=float(r['tolerance'])
for r in ev:
 p=Path(r['source_uri']);p=p if p.is_absolute() else R/p
 assert p.is_file()
 assert hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256'],r['evidence_id']
assert json.loads((R/'audit_evidence/tests_execution.json').read_text())['exit_code']==0
assert json.loads((R/'audit_evidence/recompute_execution.json').read_text())['exit_code']==0
assert (R/'executive_summary.md').stat().st_size>0
res2={'utc':res['utc'],'claims':len(cl),'evidence':len(ev),'issues':len(iss),'metrics':len(metrics),'reference_checks':'pass','evidence_hash_checks':'pass','primary_verdicts':'all assigned','preservation':'pass','audit_status':'completed'}
(R/'audit_evidence/deliverable_validation.json').write_text(json.dumps(res2,indent=2))
print(json.dumps(res2,indent=2))
