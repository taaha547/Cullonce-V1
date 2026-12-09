"""Actual app cancellation/retry and byte-preserving real-photo delivery."""
import json,time,subprocess,urllib.request,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from store import digest
root=Path(__file__).resolve().parents[1]
run=root/'.projects'/('m5-delivery-'+str(time.time_ns()));run.mkdir()
receipt=run/'access.json';checks={};timings={}
proc=subprocess.Popen([str(root/'.runtime/python/python.exe'),str(root/'studio/main.py'),'--no-browser','--receipt',str(receipt)],creationflags=subprocess.CREATE_NO_WINDOW)
try:
    end=time.time()+30
    while not receipt.exists():
        if time.time()>end:raise TimeoutError('launch')
        time.sleep(.1)
    url,token=json.loads(receipt.read_text())['url'].split('#')
    def request(route,body=None):
        req=urllib.request.Request(url+'api/'+route,data=None if body is None else json.dumps(body).encode(),headers={'X-Studio-Token':token,'Content-Type':'application/json'})
        start=time.perf_counter()
        with urllib.request.urlopen(req,timeout=60) as response:result=json.load(response)
        timings.setdefault(route,[]).append(time.perf_counter()-start);return result
    def wait():
        end=time.time()+120
        while True:
            s=request('state')
            if not s['busy']:return s
            if time.time()>end:raise TimeoutError('task')
            time.sleep(.05)
    request('open',{'directory':str(root/'.projects/m3-acceptance-1796102880241066600/project')});state=wait()
    before={p['path']:digest(p['path']) for p in state['photos']}
    request('export',{'directory':str(run/'cancelled')});request('cancel',{});state=wait()
    receipts=list((run/'cancelled').rglob('export-receipt.json'))
    checks['cancellation_visible']='cancelled' in (state.get('error') or '').lower()
    checks['partial_receipt']=bool(receipts) and all(not json.loads(p.read_text())['complete'] for p in receipts)
    request('export',{'directory':str(run/'retry')});state=wait()
    if state.get('error'):raise RuntimeError(state['error'])
    delivery=json.loads(next((run/'retry').rglob('export-receipt.json')).read_text())
    checks['retry_complete']=delivery['complete']
    checks['copies_match']=all(digest(f['copy'])==before[f['source']]==f['sha256'] for f in delivery['files'])
    checks['originals_unchanged']=all(digest(path)==sha for path,sha in before.items())
    request('shutdown',{});proc.wait(timeout=25)
    checks['shutdown']=proc.returncode==0
    assert all(checks.values()),checks
finally:
    if proc.poll() is None:proc.kill();proc.wait()
    summary={'checks':checks,'http_max_seconds':{k:round(max(v),4) for k,v in timings.items()},'scope':'16 genuine imported files; not a large-shoot benchmark'}
    (run/'results.json').write_text(json.dumps(summary,indent=2));print(run);print(json.dumps(summary,indent=2))
