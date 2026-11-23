import subprocess,sys,json,datetime,os
from pathlib import Path
p=Path(__file__).resolve().parents[1]
cmd=[sys.executable,'-B','-m','pytest','tests','-q','-p','no:cacheprovider','--basetemp',str(p/'independent_checks/pytest_tmp')]
e=os.environ.copy();e['PYTHONDONTWRITEBYTECODE']='1'
r=subprocess.run(cmd,cwd=p/'independent_checks/test_copy',env=e,text=True,capture_output=True)
(p/'audit_evidence/tests.log').write_text(r.stdout+r.stderr)
(p/'audit_evidence/tests_execution.json').write_text(json.dumps({'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'command':cmd,'cwd':str(p/'independent_checks/test_copy'),'exit_code':r.returncode},indent=2))
print(r.stdout,r.stderr,'exit=',r.returncode)
