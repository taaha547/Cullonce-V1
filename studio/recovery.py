"""Hash-proven recovery via the upstream offline relink CLI; never move photos."""
import json
from pathlib import Path
import time
from urllib.parse import urlencode
from urllib.error import HTTPError
from adapter import ROOT
from store import digest


def finish_catalog(project, mapping, old_root, new_root):
    replacements={m['old']:m['new'] for m in mapping}
    replacements.update({c['old']:c['new'] for m in mapping for c in m.get('companions',[])})
    def rewrite(value):
        if isinstance(value,str):return replacements.get(value,value)
        if isinstance(value,list):return [rewrite(v) for v in value]
        if isinstance(value,dict):return {replacements.get(k,k):rewrite(v) for k,v in value.items()}
        return value
    with project.connect() as db:
        for old,new in replacements.items():
            db.execute('UPDATE photos SET path=? WHERE path=?',(new,old))
            db.execute('UPDATE decisions SET path=? WHERE path=?',(new,old))
        for row in db.execute('SELECT key,value FROM settings').fetchall():
            if row['key']=='relink_pending':continue
            value=rewrite(json.loads(row['value']))
            if row['key']=='sources':value=[new_root if p==old_root else p for p in value]
            db.execute('UPDATE settings SET value=? WHERE key=?',(json.dumps(value),row['key']))
        for row in db.execute('SELECT id,before_state,after_state FROM history').fetchall():
            db.execute('UPDATE history SET before_state=?,after_state=? WHERE id=?',
                       (json.dumps(rewrite(json.loads(row['before_state']))),json.dumps(rewrite(json.loads(row['after_state']))),row['id']))
        for row in db.execute('SELECT path,data FROM photos WHERE data IS NOT NULL').fetchall():
            db.execute('UPDATE photos SET data=? WHERE path=?',(json.dumps(rewrite(json.loads(row['data']))),row['path']))
        db.execute("INSERT OR REPLACE INTO settings VALUES('relink_pending','null')")


def relink(studio, old_root, new_root):
    project=studio.project
    old_root=str(Path(old_root).resolve());new_root=str(Path(new_root).resolve())
    if old_root not in project.get('sources',[]):raise ValueError('Choose a registered source folder.')
    if not Path(new_root).is_dir():raise ValueError('Replacement folder does not exist.')
    if old_root==new_root:raise ValueError('Choose the moved folder at its new location.')
    mapping=[]
    for row in project.rows():
        old=Path(row['path'])
        if not old.is_relative_to(old_root):continue
        new=Path(new_root)/old.relative_to(old_root)
        if old.exists():raise ValueError('The original still exists. Relinking is only for missing/moved files.')
        if not old.parent.is_dir():raise ValueError('The engine requires the old parent folder to remain readable. Restore/mount that folder before relinking; no folders or originals have been altered.')
        if not new.is_file() or digest(new)!=row['sha']:raise ValueError(f'Replacement does not match original bytes: {new}')
        mapping.append({'old':str(old),'new':str(new)})
    if not mapping:raise ValueError('No missing photographs found in this source.')
    project.backup()
    project.set('relink_pending',{'mapping':mapping,'old_root':old_root,'new_root':new_root})
    return resume(studio)


def resume(studio):
    project=studio.project;pending=project.get('relink_pending')
    if not pending:return 'No interrupted relink to recover.'
    mapping=pending['mapping'];known={r['path']:r for r in project.rows()}
    for item in mapping:
        row=known.get(item['old']) or known.get(item['new'])
        if not row or digest(item['new'])!=row['sha']:raise ValueError('Relink recovery stopped: replacement bytes changed.')
    host=studio.engine();remaining=[]
    for item in mapping:
        if not known[item['old']]['data']:continue
        try:host.request('/api/photo?'+urlencode({'path':item['new']}))
        except HTTPError as error:
            if error.code!=404:raise
            remaining.append(item)
    moved={m['old']:m['new'] for m in mapping}
    for item in remaining:
        companions=[]
        for raw in project.get('pairs',{}).get(item['old'],[]):
            if raw in moved and not known[raw]['data']:companions.append({'old':raw,'new':moved[raw],'kind':'raw'})
        for sidecar in project.get('sidecars',{}).get(item['old'],[]):
            old=sidecar['path'];new=str(Path(pending['new_root'])/Path(old).relative_to(pending['old_root']))
            if Path(old).exists() or digest(new)!=sidecar['sha']:raise ValueError('Sidecar recovery requires matching moved original bytes.')
            kind='sidecar_full' if old==item['old']+'.xmp' else 'sidecar_facet' if old==item['old']+'.facet.xmp' else 'sidecar_basename'
            companions.append({'old':old,'new':new,'kind':kind})
        if companions:item['companions']=companions
    host.stop();studio.host=None
    home=project.path/'engine';config=json.loads((home/'config.json').read_text(encoding='utf-8'))
    roots=[]
    for name in (pending['old_root'],pending['new_root']):
        ancestor=Path(name)
        while not ancestor.is_dir():ancestor=ancestor.parent
        roots.append(str(ancestor))
    # Only the bounded maintenance command sees these ancestor roots; normal scans never do.
    config['viewer']['scan_directories']=roots
    folder=project.path/'recovery';folder.mkdir(exist_ok=True)
    config_path=folder/f'config-{time.time_ns()}.json';config_path.write_text(json.dumps(config),encoding='utf-8')
    try:
        for offset in range(0,len(remaining),100):
            batch=remaining[offset:offset+100]
            path=folder/f'mapping-{time.time_ns()}.json';plan=path.with_suffix('.plan.json')
            path.write_text(json.dumps(batch),encoding='utf-8')
            base=('--relink-photos','--db',str(home/'facet.db'),'--config',str(config_path))
            host.run_cli(*base,'--mapping',str(path),'--plan-out',str(plan),script=ROOT/'m1/relink_cli.py',timeout=900)
            result=json.loads(plan.read_text(encoding='utf-8'))
            host.run_cli(*base,'--apply-plan',str(plan),'--ack-plan',result['plan_id'],
                         '--acknowledge-unverified-identity',script=ROOT/'m1/relink_cli.py',timeout=900)
            project.event('relink_engine_batch',batch)
        finish_catalog(project,mapping,pending['old_root'],pending['new_root'])
    finally:host.stop()
    studio.refresh()
    return f'Recovered {len(mapping)} photographs and their saved decisions without AI reanalysis.'
