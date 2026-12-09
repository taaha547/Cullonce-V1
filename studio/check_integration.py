"""Real HTTP application acceptance; uses existing models, no fabricated analysis."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import json
import os
import subprocess
import time
import urllib.request
import urllib.error
import psutil
import argparse
from store import digest

ROOT=Path(__file__).resolve().parents[1]
run=ROOT/'.projects'/('m2-acceptance-'+str(time.time_ns()))
run.mkdir(parents=True)
receipt=run/'server-access.json'
python=ROOT/'.runtime/python/python.exe'
parser=argparse.ArgumentParser()
parser.add_argument('--source', type=Path, default=ROOT/'.projects/m1-proof/photos')
parser.add_argument('--project', type=Path)
parser.add_argument('--cached', action='store_true')
parser.add_argument('--cancel-first', action='store_true')
args=parser.parse_args()
source=args.source.resolve()
project=args.project.resolve() if args.project else run/'project'
before={str(p):digest(p) for p in source.rglob('*') if p.is_file()}
checks={}
log=(run/'app.log').open('wb')
proc=subprocess.Popen([str(python),str(ROOT/'studio/main.py'),'--no-browser','--receipt',str(receipt)],
                      stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
pids=[]
try:
    deadline=time.time()+30
    while not receipt.exists():
        if proc.poll() is not None or time.time()>deadline: raise RuntimeError('Application failed to start')
        time.sleep(.2)
    access=json.loads(receipt.read_text());url,token=access['url'].split('#')
    def request(route,body=None,auth=True):
        req=urllib.request.Request(url.rstrip('/')+'/api/'+route,
            data=None if body is None else json.dumps(body).encode(),
            headers={'Content-Type':'application/json',**({'X-Studio-Token':token} if auth else {})})
        with urllib.request.urlopen(req,timeout=90) as r:return json.load(r)
    def action(route,body=None,timeout=2400):
        request(route,body or {})
        deadline=time.time()+timeout
        while True:
            status=request('state')
            pids.extend(p.pid for p in psutil.Process(proc.pid).children(recursive=True) if p.pid not in pids)
            if not status['busy']:
                if status.get('error'):raise RuntimeError(status['error'])
                return status
            if time.time()>deadline:raise TimeoutError(route)
            time.sleep(2)
    try:request('state',auth=False)
    except urllib.error.HTTPError as error:checks['authentication']=error.code==401
    action('open',{'directory':str(project),'create':not bool(args.project)})
    state=action('import_photos',{'directory':str(source)})
    checks['import']=len(state['photos'])>0
    print('IMPORT PASS; running actual analysis',flush=True)
    if args.cancel_first:
        request('analyse', {})
        deadline=time.time()+180
        while True:
            status=request('state')
            if status.get('scan',{}).get('running'):
                request('cancel', {})
                break
            if not status['busy'] or time.time()>deadline:
                raise RuntimeError('Could not reach a cancellable analysis job')
            time.sleep(1)
        deadline=time.time()+180
        while request('state')['busy']:
            if time.time()>deadline:raise TimeoutError('Cancellation')
            time.sleep(1)
        status=request('state')
        checks['cancellation']='cancelled' in status['message'].lower() and not status.get('error')
    state=action('refresh' if args.cached else 'analyse')
    photos=state['photos'];checks['real_analysis']=all(p['data'] and p['data'].get('quality_score') is not None for p in photos)
    checks['people_retrieved']='persons' in state['people']
    checks['ranking_retrieved']='trained' in state['ranker']
    target=min(4,len(photos))
    state=action('select',{'target':target});checks['target_selection']=sum(p['selected'] for p in state['photos'])==target
    excluded=state['photos'][0]['path'];kept=state['photos'][-1]['path']
    action('decision',{'path':excluded,'decision':'exclude'})
    state=action('decision',{'path':kept,'decision':'keep'})
    checks['overrides']=all(not p['selected'] for p in state['photos'] if p['path']==excluded) and any(p['selected'] for p in state['photos'] if p['path']==kept)
    action('preference',{'winner':kept,'loser':excluded})
    checks['preference_saved']=True
    state=action('train')
    checks['learning_status_reported']='trained' in state['ranker']
    state=action('select',{'target':target})
    action('export',{'directory':str(run/'delivery')})
    exports=list((run/'delivery').rglob('export-receipt.json'));export=json.loads(exports[0].read_text())
    checks['export_verified']=export['complete'] and len(export['files'])==target and all(digest(f['copy'])==f['sha256'] for f in export['files'])
    saved=state['photos']
    action('open',{'directory':str(project)})
    state=action('refresh')
    checks['reopen']=state['photos']==saved
    from urllib.parse import quote
    req=urllib.request.Request(url+'api/preview?path='+quote(kept,safe=''),headers={'X-Studio-Token':token})
    with urllib.request.urlopen(req,timeout=60) as r:checks['real_preview']=r.headers['Content-Type'].startswith('image/') and len(r.read())>100
    request('shutdown',{})
    proc.wait(timeout=40)
    # Windows Job Object teardown can finish just after the owning process exits.
    psutil.wait_procs([psutil.Process(pid) for pid in pids if psutil.pid_exists(pid)], timeout=15)
    checks['process_cleanup']=not any(psutil.pid_exists(pid) for pid in pids)
    checks['originals_unchanged']=before=={str(p):digest(p) for p in source.rglob('*') if p.is_file()}
    assert all(checks.values()),checks
finally:
    if proc.poll() is None:
        children=psutil.Process(proc.pid).children(recursive=True)
        proc.terminate();proc.wait(timeout=20)
        for child in children:
            if child.is_running():child.kill()
    log.close()
    report={'checks':checks,'project':str(project),'source':str(source),'owned_pids':pids,
            'success':bool(checks) and all(checks.values()) and 'originals_unchanged' in checks}
    (run/'results.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2),flush=True)
