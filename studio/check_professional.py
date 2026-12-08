"""Real RAW/camera, catalog clock, backup and relink checks on owned test fixtures."""
import sys,json,time,threading
from pathlib import Path
from datetime import datetime
sys.path.insert(0,str(Path(__file__).resolve().parent))
from service import Studio
from store import digest

ROOT=Path(__file__).resolve().parents[1]
project=Path(sys.argv[1]).resolve()
run=ROOT/'.projects'/('m3-professional-'+str(time.time_ns()));run.mkdir()
source=ROOT/'.projects/m3-camera-fixtures';moved=run/'moved-cameras'
before={p.name:digest(p) for p in source.iterdir() if p.is_file()}
studio=Studio();checks={};metrics={}
def action(name,**args):
    studio.submit(name,args)
    deadline=time.time()+2400
    while studio.status['busy']:
        if time.time()>deadline:raise TimeoutError(name)
        time.sleep(.5)
    if studio.status.get('error'):raise RuntimeError(studio.status['error'])
    metrics[name]=studio.status.get('metrics')
    return studio.snapshot()
def camera_rows():
    return {p['path']:p['data'] for p in studio.snapshot()['photos'] if p['data'] and p['path'].startswith(str(source))}
try:
    action('open',directory=str(project))
    action('import_photos',directory=str(source))
    print('Analysing two genuine camera RAW photographs; existing results are reused.',flush=True)
    state=action('refresh' if '--cached' in sys.argv else 'analyse');original=camera_rows()
    cameras={p['data'].get('camera_model') for p in state['photos'] if p['data'] and p['data'].get('camera_model')}
    checks['multiple_real_camera_models']=len(cameras)>=2
    # This upstream decoder test fixture is corrupt; preserve it and explicitly exclude it.
    unreadable=str(source/'Canon.CR2')
    checks['unreadable_not_fabricated']=not next(p for p in state['photos'] if p['path']==unreadable)['data']
    action('decision',path=unreadable,decision='exclude')
    camera=next(d['camera_model'] for p,d in original.items() if 'Nikon' in p)
    state=action('camera_offset',camera=camera,seconds=60)
    corrected=camera_rows()
    def date(value):
        try:return datetime.strptime(value,'%Y:%m:%d %H:%M:%S')
        except ValueError:return datetime.fromisoformat(value)
    checks['catalog_clock_correction']=all((date(corrected[p]['date_taken'])-date(d['date_taken'])).total_seconds()==(60 if d['camera_model']==camera else 0) for p,d in original.items())
    checks['quality_reused_after_clock']=all(corrected[p]['aggregate']==d['aggregate'] and corrected[p]['quality_score']==d['quality_score'] for p,d in original.items())
    action('camera_offset',camera=camera,seconds=0)
    checks['clock_reversal']=all(date(camera_rows()[p]['date_taken'])==date(d['date_taken']) for p,d in original.items())
    action('select',target=4)
    backup=studio.project.backup();snapshot=studio.project.rows()
    action('select',target=5)
    action('restore_project',backup=backup,destination=str(run/'restored'))
    checks['restore_saved_decisions']=studio.project.rows()==snapshot
    action('open',directory=str(project))
    checks['source_project_preserved']=sum(r['selected'] for r in studio.project.rows())==5
    # Simulate an external move only for these explicitly owned test files.
    moved.mkdir()
    for p in source.iterdir():
        if not p.is_file() or p.name not in before:continue
        assert p.resolve().is_relative_to(ROOT/'.projects') and moved.resolve().is_relative_to(ROOT/'.projects')
        p.rename(moved/p.name)
    state=action('relink',old_root=str(source),new_root=str(moved))
    checks['relink_real_catalog']=all(any(p['path']==str(moved/name) for p in state['photos']) for name in before)
    checks['relink_retains_quality']=all(next(p for p in state['photos'] if p['path']==str(moved/Path(old).name))['data']['aggregate']==d['aggregate'] for old,d in original.items())
    for p in moved.iterdir():
        if p.is_file() and p.name in before:p.rename(source/p.name)
    state=action('relink',old_root=str(moved),new_root=str(source))
    checks['relink_back']=all(str(source/name) in {p['path'] for p in state['photos']} for name in before)
    action('export',directory=str(run/'delivery'))
    checks['metadata_sidecars']=bool(list((run/'delivery').rglob('*.studio.xmp')))
    checks['original_bytes_unchanged']=before=={p.name:digest(p) for p in source.iterdir() if p.is_file() and p.name in before}
    assert all(checks.values()),checks
finally:
    studio.close()
    result={'checks':checks,'metrics':metrics,'project':str(project),'run':str(run),
            'success':bool(checks) and all(checks.values()) and 'original_bytes_unchanged' in checks}
    (run/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2),flush=True)
