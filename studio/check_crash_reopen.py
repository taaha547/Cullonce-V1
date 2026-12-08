"""Real application crash/reopen and owned process cleanup, using saved analysis."""
import json,sys,time,subprocess,urllib.request
from pathlib import Path
import psutil
root=Path(__file__).resolve().parents[1]
run=root/'.projects'/('m3-crash-'+str(time.time_ns()));run.mkdir()
project=root/'.projects/m3-acceptance-1796102880241066600/project'
checks={};proc=None
def start(index):
    global proc,url,token
    receipt=run/f'access-{index}.json'
    proc=subprocess.Popen([str(root/'.runtime/python/python.exe'),str(root/'studio/main.py'),'--no-browser','--receipt',str(receipt)],creationflags=subprocess.CREATE_NO_WINDOW)
    end=time.time()+30
    while not receipt.exists():
        if time.time()>end:raise TimeoutError('launch')
        time.sleep(.1)
    url,token=json.loads(receipt.read_text())['url'].split('#')
def request(route,body=None):
    req=urllib.request.Request(url+'api/'+route,data=json.dumps(body).encode() if body is not None else None,headers={'X-Studio-Token':token,'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=60) as response:return json.load(response)
def action(name,body):
    request(name,body);end=time.time()+180
    while True:
        state=request('state')
        if not state['busy']:
            if state.get('error'):raise RuntimeError(state['error'])
            return state
        if time.time()>end:raise TimeoutError(name)
        time.sleep(.2)
def durable(state):
    return {k:state[k] for k in ('photos','collections','active_collection','requirements','target','pairs')}
try:
    start(1);action('open',{'directory':str(project)})
    before=action('refresh',{})
    children=psutil.Process(proc.pid).children(recursive=True)
    proc.kill();proc.wait(timeout=15)
    _,alive=psutil.wait_procs(children,timeout=15)
    checks['crashed_host_children_stopped']=not alive
    start(2);after=action('open',{'directory':str(project)})
    checks['durable_collections_and_decisions']=durable(before)==durable(after)
    request('shutdown',{});proc.wait(timeout=20)
    checks['normal_shutdown']=proc.returncode==0
    assert all(checks.values()),checks
finally:
    if proc and proc.poll() is None:proc.kill();proc.wait()
    (run/'results.json').write_text(json.dumps(checks,indent=2));print(run);print(checks)
