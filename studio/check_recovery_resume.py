"""Resume the interrupted real-fixture relink acceptance, preserving its receipt."""
import sys, json, time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from service import Studio
from store import digest

root=Path(__file__).resolve().parents[1]
s=Studio();checks={}
source=root/'.projects/m3-camera-fixtures'
project=root/'.projects/m3-acceptance-1796102880241066600/project'
receipt=root/'.projects'/('m3-recovery-resume-'+str(time.time_ns())+'.json')
def action(name,**args):
    s.submit(name,args)
    while s.status['busy']:time.sleep(.2)
    if s.status.get('error'):raise RuntimeError(s.status['error'])
    return s.snapshot()
try:
    action('open',directory=str(project))
    pending=s.project.get('relink_pending');moved=Path(pending['new_root'])
    before={p.name:digest(p) for p in moved.iterdir() if p.is_file()}
    state=action('recover')
    checks['interrupted_relink_resumed']=all(str(moved/name) in {p['path'] for p in state['photos']} for name in before)
    checks['real_quality_retained']=any(p['path']==str(moved/'Nikon.NEF') and p['data']['quality_score'] for p in state['photos'])
    for name in before:
        a=moved/name;b=source/name
        assert a.resolve().is_relative_to(root/'.projects') and b.resolve().is_relative_to(root/'.projects') and not b.exists()
        a.rename(b)
    state=action('relink',old_root=str(moved),new_root=str(source))
    checks['relink_back']=all(str(source/name) in {p['path'] for p in state['photos']} for name in before)
    action('export',directory=str(root/'.projects/m3-recovered-delivery'))
    checks['original_hashes_unchanged']=all(digest(source/name)==sha for name,sha in before.items())
    checks['journal_cleared']=s.project.get('relink_pending') is None
    assert all(checks.values())
finally:
    s.close();receipt.write_text(json.dumps(checks,indent=2));print(receipt);print(json.dumps(checks,indent=2))
