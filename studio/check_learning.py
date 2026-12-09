"""Integrated real engine learning with declared test preferences, not human taste.

Uses genuine saved analysis in a separate project. Controlled reversed-score
comparisons exercise learning; no scores, embeddings or training gates are faked.
"""
import json,time,sys,subprocess,urllib.request,shutil,itertools
from pathlib import Path
root=Path(__file__).resolve().parents[1]
run=root/'.projects'/('m3-learning-'+str(time.time_ns()));run.mkdir()
project=run/'project'
shutil.copytree(root/'.projects/m2-acceptance-1796055054962104500/project',project)
receipt=run/'access.json';checks={};metrics={};result={}
proc=subprocess.Popen([str(root/'.runtime/python/python.exe'),str(root/'studio/main.py'),'--no-browser','--receipt',str(receipt)],creationflags=subprocess.CREATE_NO_WINDOW)
try:
    deadline=time.time()+30
    while not receipt.exists():
        if time.time()>deadline:raise TimeoutError('launch')
        time.sleep(.1)
    url,token=json.loads(receipt.read_text())['url'].split('#')
    def request(route,body=None):
        req=urllib.request.Request(url+'api/'+route,data=None if body is None else json.dumps(body).encode(),headers={'X-Studio-Token':token,'Content-Type':'application/json'})
        with urllib.request.urlopen(req,timeout=90) as response:return json.load(response)
    def action(action_name,**body):
        request(action_name,body);deadline=time.time()+1000
        while True:
            state=request('state')
            if not state['busy']:
                if state.get('error'):raise RuntimeError(state['error'])
                metrics[action_name]=state.get('metrics');return state
            if time.time()>deadline:raise TimeoutError(action_name)
            time.sleep(.2)
    action('open',directory=str(project));state=action('refresh')
    action('collection',name='Controlled learning test')
    photos=sorted([p for p in state['photos'] if p['data']],key=lambda p:p['data']['aggregate'])
    baseline={}
    for count in range(1,len(photos)):
        baseline[count]=[p['path'] for p in action('select',target=count,requirements={})['photos'] if p['selected']]
    comparisons=[]
    for a,b in itertools.combinations(photos,2):
        action('preference',winner=a['path'],loser=b['path'])
        comparisons.append({'winner':a['path'],'loser':b['path']})
    print(f'Submitted {len(comparisons)} declared test comparisons; running unchanged ranker.',flush=True)
    state=action('train');result['ranker']=state['ranker']
    checks['actual_training']=state['ranker']['trained'] and not state['ranker']['gated']
    checks['actual_scores']=all(p['data'].get('learned_score') is not None for p in state['photos'] if p['data'])
    changes=[]
    for count in baseline:
        selected=[p['path'] for p in action('select',target=count,requirements={})['photos'] if p['selected']]
        if set(selected)!=set(baseline[count]):changes.append(count)
    checks['learning_changes_selection']=bool(changes)
    checks['quality_preserved']=all(next(p for p in state['photos'] if p['path']==old['path'])['data']['quality_score']==old['data']['quality_score'] for old in photos)
    result.update(comparisons= comparisons, changed_gallery_sizes=changes, input_policy='Controlled reverse-aggregate preferences for integration only; not photographer judgement')
    request('shutdown',{});proc.wait(timeout=25)
    checks['clean_exit']=proc.returncode==0
    assert all(checks.values()),checks
finally:
    if proc.poll() is None:proc.kill();proc.wait()
    result.update(checks=checks,metrics=metrics,project=str(project))
    (run/'results.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(run);print(json.dumps({'checks':checks,'ranker':result.get('ranker'),'metrics':metrics},indent=2))
