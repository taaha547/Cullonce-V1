"""Real import-to-export functional acceptance. No mocked inference or preferences."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import json,subprocess,time,urllib.request,psutil
import argparse
from store import digest

ROOT=Path(__file__).resolve().parents[1]
run=ROOT/'.projects'/('m3-acceptance-'+str(time.time_ns()));run.mkdir()
parser=argparse.ArgumentParser();parser.add_argument('--project',type=Path);args=parser.parse_args()
source=ROOT/'.projects/m3-fixtures';project=args.project.resolve() if args.project else run/'project'
before={str(p):digest(p) for p in source.iterdir() if p.is_file()}
receipt=run/'access.json';log=(run/'application.log').open('wb');checks={};metrics={};owned={}
proc=subprocess.Popen([str(ROOT/'.runtime/python/python.exe'),str(ROOT/'studio/main.py'),'--no-browser','--receipt',str(receipt)],
 stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
try:
 deadline=time.time()+45
 while not receipt.exists():
  if proc.poll() is not None or time.time()>deadline:raise RuntimeError('Application did not start')
  time.sleep(.2)
 url,token=json.loads(receipt.read_text())['url'].split('#')
 def request(route,body=None):
  req=urllib.request.Request(url+'api/'+route,data=None if body is None else json.dumps(body).encode(),headers={'X-Studio-Token':token,'Content-Type':'application/json'})
  with urllib.request.urlopen(req,timeout=90) as response:return json.load(response)
 def action(name,body=None):
  request(name,body or {});deadline=time.time()+3600
  while True:
   state=request('state')
   for p in psutil.Process(proc.pid).children(recursive=True):
    try:owned[p.pid]=p.create_time()
    except psutil.NoSuchProcess:pass
   if not state['busy']:
    if state.get('error'):raise RuntimeError(state['error'])
    if state.get('metrics'):metrics[name]=state['metrics']
    return state
   if time.time()>deadline:raise TimeoutError(name)
   time.sleep(1)
 action('open',{'directory':str(project),'create':not bool(args.project)});action('import_photos',{'directory':str(source)})
 print('Loading saved genuine analysis.' if args.project else 'Imported 14 real files. Beginning fresh engine analysis.',flush=True)
 state=action('refresh' if args.project else 'analyse');checks['genuine_analysis']=sum(bool(p['data']) for p in state['photos'])>=13
 checks['people_and_semantics']=bool(state['people']['persons']) and any(p['data'] and p['data'].get('category') for p in state['photos'])
 state=action('pair_files');checks['raw_jpeg_pair']=any('iss030e122639' in p for p in state['pairs'])
 state=action('select',{'target':4});checks['gallery_size']=sum(p['selected'] for p in state['photos'])==4
 state=action('select',{'target':3});checks['resize_without_analysis']=sum(p['selected'] for p in state['photos'])==3
 people=[str(p['id']) for p in state['people']['persons'][:2]]
 category=next(p['data']['category'] for p in state['photos'] if p['data'] and p['data'].get('category'))
 requirements={'people':{p:1 for p in people},'scenes':{category:1}}
 state=action('select',{'target':4,'requirements':requirements})
 selected=[p for p in state['photos'] if p['selected']]
 checks['overlap_coverage']=all(any(any(str(person['id'])==i for person in p['data'].get('persons',[])) for p in selected) for i in people) and any(p['data']['category']==category for p in selected)
 review=next((p for p in state['photos'] if p['category']=='review'),None)
 if review:
  state=action('review',{'path':review['path'],'action':'retain'})
  checks['guided_review']=next(p for p in state['photos'] if p['path']==review['path'])['category']!='review'
 else:raise AssertionError('Fixture did not exercise a consequential review item')
 choice=next(p for p in state['photos'] if not p['selected'] and not p.get('paired_with'))
 state=action('decision',{'path':choice['path'],'decision':'exclude'})
 checks['manual_override']=next(p for p in state['photos'] if p['path']==choice['path'])['decision']=='exclude'
 state=action('history');checks['undo']=next(p for p in state['photos'] if p['path']==choice['path'])['decision']=='auto'
 state=action('history',{'redo':True});checks['redo']=next(p for p in state['photos'] if p['path']==choice['path'])['decision']=='exclude'
 first=state['active_collection'];first_selection={p['path'] for p in state['photos'] if p['selected']}
 action('collection',{'name':'Highlights '+str(time.time_ns())});state=action('select',{'target':2,'requirements':{'people':{p:1 for p in people}}})
 second=state['active_collection'];checks['independent_collections']=next(p for p in state['photos'] if p['path']==choice['path'])['decision']=='auto'
 action('collection',{'collection_id':first});state=action('open',{'directory':str(project)})
 checks['reopen_all_state']=len(state['collections'])==2 and {p['path'] for p in state['photos'] if p['selected']}==first_selection and state['requirements']==requirements
 action('refresh');state=action('export',{'directory':str(run/'delivery')})
 exports=list((run/'delivery').rglob('export-receipt.json'));delivery=json.loads(exports[0].read_text())
 checks['verified_correct_export']=delivery['complete'] and first_selection.issubset({f['source'] for f in delivery['files']}) and all(digest(f['copy'])==f['sha256'] for f in delivery['files'])
 checks['metadata_export']=len(list(exports[0].parent.glob('*.studio.json')))==4
 checks['originals_unchanged']=before=={str(p):digest(p) for p in source.iterdir() if p.is_file()}
 request('shutdown',{});proc.wait(timeout=40)
 psutil.wait_procs([psutil.Process(pid) for pid in owned if psutil.pid_exists(pid)],timeout=15)
 checks['owned_processes_stopped']=not any(psutil.pid_exists(pid) and psutil.Process(pid).create_time()==created for pid,created in owned.items())
 assert all(checks.values()),checks
finally:
 if proc.poll() is None:
  proc.terminate();proc.wait(timeout=20)
 log.close()
 report={'checks':checks,'metrics':metrics,'project':str(project),'source':str(source),
         'success':bool(checks) and all(checks.values()) and 'owned_processes_stopped' in checks}
 (run/'results.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2),flush=True)
