import pathlib,shutil,subprocess,os,sys,json,datetime,platform
import numpy,pytest
base=pathlib.Path('independent_checks/test_copy');base.mkdir(exist_ok=True)
for folder in ['experiments','tests','prereg']:
    shutil.copytree(pathlib.Path('../target')/folder,base/folder,dirs_exist_ok=True)
env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PYTEST_DISABLE_PLUGIN_AUTOLOAD='1')
command=[sys.executable,'-m','pytest','tests','-q','-p','no:cacheprovider','--basetemp',str((pathlib.Path('independent_checks/test_tmp')).resolve())]
start=datetime.datetime.now(datetime.timezone.utc).isoformat()
p=subprocess.run(command,cwd=base,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=300)
pathlib.Path('audit_evidence/tests.log').write_text(p.stdout)
pathlib.Path('audit_evidence/tests_execution.json').write_text(json.dumps({'start_utc':start,'end_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'command':command,'cwd':str(base),'exit_code':p.returncode,'python':platform.python_version(),'numpy':numpy.__version__,'pytest':pytest.__version__,'scope':'existing tests including local pilot end-to-end on isolated copy'},indent=2))
print(p.stdout);sys.exit(p.returncode)
