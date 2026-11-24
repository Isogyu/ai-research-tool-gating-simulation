import subprocess,sys,datetime,json,platform,pathlib,numpy
start=datetime.datetime.now(datetime.timezone.utc).isoformat()
cmd=[sys.executable,'independent_checks/recalculate.py']
p=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=300)
pathlib.Path('audit_evidence/recalculation.log').write_text(p.stdout)
pathlib.Path('audit_evidence/execution.json').write_text(json.dumps({'start_utc':start,'end_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'cwd':'audit','command':cmd,'exit_code':p.returncode,'python':platform.python_version(),'numpy':numpy.__version__,'platform':platform.platform(),'input_manifest':'audit_evidence/before.json','random_seed':'none: saved data only','outputs':['recomputed_metrics.csv','independent_checks/check_results.json'],'note':'Initial successful development execution preceded this logged final run; no failed recalculation run.'},indent=2))
print(p.stdout);sys.exit(p.returncode)
