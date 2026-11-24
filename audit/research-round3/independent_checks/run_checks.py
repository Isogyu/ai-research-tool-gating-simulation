"""Run the two saved-data checks with explicit UTC execution records."""
import datetime,json,subprocess,sys
from pathlib import Path
records=[]
for name,log in [('recalculate.py','recalculation.log'),('additional_checks.py','additional_checks.log')]:
    start=datetime.datetime.now(datetime.timezone.utc).isoformat()
    cmd=[sys.executable,'independent_checks/'+name]
    with open('audit_evidence/'+log,'w') as f:r=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT)
    records.append(dict(command='python3 independent_checks/'+name,started_utc=start,finished_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),cwd='audit workspace',exit_code=r.returncode,stdout_stderr='audit_evidence/'+log))
    Path('audit_evidence/independent_execution.json').write_text(json.dumps(records,indent=2))
    if r.returncode:sys.exit(r.returncode)
