"""Project workflow over the existing isolated engine, without ML imports."""
import json
from pathlib import Path
import shutil
import threading
import time
import os
import hashlib
from datetime import datetime, timedelta
from urllib.parse import urlencode
from urllib.error import HTTPError

from adapter import FacetHost, ROOT
from store import Project, choose, digest
from selection import optimize, categorize


class Studio:
    def __init__(self, recent_file=None):
        self.recent_file = recent_file
        self.project = None
        self.host = None
        self.status = {'busy': False, 'message': 'Create or open a project.'}
        self.lock = threading.Lock()
        self.cancelled = threading.Event()
        self.worker = None
        self.project_lock = None
        self.revision = 0

    def submit(self, action, arguments):
        with self.lock:
            if self.status['busy']:
                raise ValueError('Wait for the current task, or cancel analysis first.')
            self.status = {'busy': True, 'job_state':'processing', 'action': action, 'message': action.capitalize(), 'error': None}
            self.revision += 1
            self.cancelled.clear()
            self.worker = threading.Thread(target=self._work, args=(action, arguments), daemon=True)
            self.worker.start()

    def _work(self, action, args):
        start=time.perf_counter();finished=threading.Event();peak=[0]
        def monitor():
            import psutil
            root=psutil.Process()
            while not finished.is_set():
                total=0
                for process in [root,*root.children(recursive=True)]:
                    try:total+=process.memory_info().rss
                    except (psutil.NoSuchProcess,psutil.AccessDenied):pass
                peak[0]=max(peak[0],total);finished.wait(.5)
        watcher=threading.Thread(target=monitor,daemon=True);watcher.start()
        try:
            result = getattr(self, action)(**args)
            self.status.update(message=result or 'Done. Changes saved automatically.')
        except InterruptedError as error:
            if self.cancelled.is_set():
                self.status.update(message=str(error))
            else:
                self.status.update(error=str(error), message='Task interrupted. Try again.')
        except Exception as error:
            self.status.update(error=str(error), message='Task stopped. See the error below.')
        finally:
            finished.set();watcher.join(timeout=2)
            self.status['metrics']={'wall_seconds':round(time.perf_counter()-start,2),'peak_process_tree_rss_bytes':peak[0]}
            try:
                if self.project:self.project.event('task',{'action':action,'error':self.status.get('error'),**self.status['metrics']})
            except Exception as error:
                self.status['error']=self.status.get('error') or f'Could not save the task receipt: {error}'
            finally:
                self.status['job_state'] = ('failed' if self.status.get('error') else 'cancelled' if self.cancelled.is_set() else 'completed')
                self.status['busy'] = False
                self.revision += 1

    def open(self, directory, create=False):
        project = Project(directory, create)
        if self.project and self.project.path == project.path:
            return 'Project already open.'
        import msvcrt
        handle = (project.path / '.studio.lock').open('a+b')
        if handle.seek(0, 2) == 0:
            handle.write(b'0')
            handle.flush()
        handle.seek(0)
        try:
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            handle.close()
            raise ValueError('This project is already open in another application window.')
        if self.host:
            self.host.stop()
            self.host = None
        if self.project_lock:
            self.project_lock.close()
        self.project_lock = handle
        self.project = project
        self.project.backup()
        if self.recent_file:
            self.recent_file.parent.mkdir(parents=True, exist_ok=True)
            temporary = self.recent_file.with_suffix(f'.{os.getpid()}.tmp')
            temporary.write_text(str(project.path), encoding='utf-8')
            temporary.replace(self.recent_file)
        return 'Project opened.'

    def open_workspace(self, directory, create=False):
        self.open(directory, create)
        self.revision += 1
        if self.project.get('sources') and self.project.get('analysis_updated'):
            return self.refresh()
        return 'Project opened.'

    def add_photos(self, directory):
        source = Path(directory).resolve()
        if not directory or not source.is_dir():
            raise ValueError('Choose an available photo folder and try again.')
        if (source/'project.sqlite').exists():
            self.open(source)
            return self.refresh() if self.project.get('sources') else 'Project opened.'
        if not self.project:
            # Validate the selection before creating a project on the first import.
            from store import PHOTO_EXTENSIONS
            if not any(p.is_file() and p.suffix.lower() in PHOTO_EXTENSIONS for p in source.rglob('*')):
                raise ValueError('No supported photographs found. Choose another folder.')
            home = Path(__file__).resolve().parents[1]/'.projects'
            self.open(home/(source.name+'-'+str(time.time_ns())), create=True)
        self.import_photos(directory)
        self.revision += 1
        if self.cancelled.is_set():
            return 'Import stopped. Completed work is saved.'
        raw_companions={path for paths in self.project.get('pairs',{}).values() for path in paths}
        if all(row['data'] or row['path'] in raw_companions for row in self.project.rows()):
            self.refresh()
            return 'Saved photos are ready.'
        result = self.analyse()
        if not self.cancelled.is_set():
            self.pair_files()
        return result

    def import_photos(self, directory):
        previous = len(self.project.rows())
        count = self.project.import_folder(directory, self.cancelled.is_set)
        if self.host and len(self.project.rows()) != previous:
            self.host.stop()
            self.host = None
        if len(self.project.rows()) != previous:
            with self.project.connect() as db:
                db.execute("UPDATE decisions SET selected=0,reason='Analyse the imported photographs and regenerate your gallery'")
                db.execute('UPDATE history SET undone=2')
        return f'{count} photographs found. Originals remain in their folders. Choose Analyse next.'

    def engine(self):
        if not self.project or not self.project.get('sources'):
            raise ValueError('Import a photo folder first.')
        if self.host and self.host.proc and self.host.proc.poll() is not None:
            self.host.stop()
            self.host = None
        if not self.host:
            self.status['message'] = 'Starting the private analysis engine…'
            home = self.project.path / 'engine'
            gpu_verified=(ROOT/'.runtime/gpu/verified-local.txt').is_file()
            if os.environ.get('STUDIO_ENGINE_DEVICE', 'cuda' if gpu_verified else 'cpu') == 'cuda':
                interpreter=ROOT/'.runtime/gpu/python.exe'
                if not interpreter.is_file():
                    raise ValueError('The private GPU runtime is unavailable.')
                host=FacetHost(home,self.project.get('sources')[0],offline=True,python_executable=interpreter)
                host.env['FACET_DEVICE']='cuda'
            else:
                host = FacetHost(home, self.project.get('sources')[0], offline=True)
            config_path = home / 'config.json'
            config = json.loads(config_path.read_text())
            config['viewer']['scan_directories'] = self.project.get('sources')
            config_path.write_text(json.dumps(config, indent=2))
            try:
                host.start(cancelled=self.cancelled.is_set)
            except BaseException:
                host.stop()
                raise
            self.host = host
        return self.host

    def analyse(self):
        self.project.check_originals()
        host = self.engine()
        if self.cancelled.is_set():
            return 'Cancelled before analysis. You can resume with Analyse.'
        job = host.request('/api/scan/start', {'directories': self.project.get('sources')})
        self.project.event('scan_started', job)
        last_event=None
        last_change=time.monotonic()
        cancel_sent=False
        while True:
            status = host.request('/api/scan/status?lines=8')
            self.status['scan'] = status
            event=status.get('progress') or {}
            if event!=last_event:
                last_event=event
                last_change=time.monotonic()
            self.status['message']=('Cancelling… saving completed work.' if self.cancelled.is_set()
                else 'No progress update for five minutes. You can cancel and resume.' if time.monotonic()-last_change>300
                else 'Analysing photographs…')
            if not status.get('running'):
                break
            if self.cancelled.is_set() and not cancel_sent:
                cancel_sent=True
                try:
                    host.request('/api/scan/cancel', {'job_id': status['job_id'], 'confirm': True})
                except HTTPError as error:
                    if error.code != 409 or host.request('/api/scan/status?lines=1').get('running'):
                        raise
            time.sleep(2)
        self.project.event('scan_finished', status)
        # Keep the engine's stage timings locally even after its server exits.
        try:
            diagnostic = host.request('/api/scan/status?lines=500')
        except OSError as error:
            diagnostic = {'error': str(error)}
        self.project.event('scan_diagnostics', diagnostic)
        if not self.cancelled.is_set():
            if status.get('exit_code') not in (0, None):
                raise RuntimeError('Analysis failed. See engine/server.log and the scan output.')
            self.status['message'] = 'Organising detected people…'
            host.run_cli('--cluster-faces-incremental', timeout=900)
        if self.cancelled.is_set():
            return 'Analysis stopped. Completed results are saved. Choose your folder again to resume.'
        self.refresh()
        self.project.check_originals()
        missing=[r['path'] for r in self.project.rows() if not r['data']]
        if missing and not self.cancelled.is_set():
            return f'Analysis saved, but {len(missing)} files have no independent result. Find RAW/JPEG pairs; retry or explicitly exclude unreadable files. No originals were changed.'
        return ('Analysis cancelled; saved results retained. Choose Analyse to resume.'
                if self.cancelled.is_set() else 'Analysis saved. Choose how many photos to keep.')

    def refresh(self):
        host = self.engine()
        ranker = host.request('/api/ranker/status')
        page, photos = 1, []
        while True:
            query = dict(page=page, per_page=100, hide_bursts='false', hide_duplicates='false',
                         hide_rejected='false', hide_blinks='false', hide_brackets='false', hide_panoramas='false',
                         sort='learned_score' if ranker.get('trained') else 'aggregate')
            response = host.request('/api/photos?' + urlencode(query))
            photos.extend(response['photos'])
            if not response.get('has_more'):
                break
            if not response['photos']:
                raise ValueError('Engine pagination stopped unexpectedly.')
            page += 1
        if len(photos) != response['total']:
            raise ValueError('Engine returned an incomplete photo list.')
        scenes=[];scene_page=1
        while True:
            scene_result=host.request(f'/api/scenes?page={scene_page}&per_page=100')
            scenes.extend(scene_result['scenes'])
            if scene_page>=scene_result['total_pages']:break
            scene_page+=1
        scene_members={}
        for scene in scenes:
            scene['coverage_key']='scene:'+hashlib.sha256('\0'.join(sorted(p['path'] for p in scene['photos'])).encode()).hexdigest()[:16]
            for photo in scene['photos']:scene_members.setdefault(photo['path'],[]).append(scene['coverage_key'])
        for photo in photos:photo['_scene_ids']=scene_members.get(photo['path'],[])
        self.project.set('scenes',scenes)
        with self.project.connect() as db:
            for photo in photos:
                db.execute('UPDATE photos SET data=? WHERE path=?', (json.dumps(photo), str(Path(photo['path']).resolve())))
        self.project.set('people', host.request('/api/persons'))
        self.project.set('ranker', ranker)
        plan = host.request('/api/culling/plan', {'group_by': 'all', 'strictness': 100})
        self.project.set('plan', plan)
        hints={}
        for offset in range(0,len(photos),500):
            hints.update(host.request('/api/photos/keeper_hints',{'paths':[p['path'] for p in photos[offset:offset+500]]}))
        self.project.set('keeper_hints',hints)
        self.project.set('analysis_updated', time.time())
        return f'{len(photos)} photos ready.'

    def select(self, target, requirements=None):
        target = int(target)
        rows = self.project.rows()
        plan = self.project.get('plan')
        if plan is None:
            raise ValueError('Analyse photographs first.')
        requirements = requirements if requirements is not None else json.loads(self.project.current()['requirements'])
        selected,reasons,receipt=optimize(rows,plan,target,requirements,self.project.get('pairs',{}))
        for row in rows:
            row.update(selected=int(row['path'] in selected),reason=reasons.get(row['path'], 'Your exclusion' if row['decision']=='exclude' else 'Alternative outside this gallery'))
        with self.project.edit() as db:
            self.project.write_decisions(db,rows)
            db.execute('UPDATE collections SET target=?,requirements=? WHERE id=?', (target,json.dumps(requirements),self.project.active()))
        self.project.set('last_optimization',receipt)
        self.project.event('selection', {'target': target, 'paths': sorted(selected)})
        return f'{len(selected)} recommended photographs. Review alternatives or export when ready.'

    def decision(self, path, decision):
        if decision not in ('keep', 'exclude', 'auto'):
            raise ValueError('Unknown decision.')
        rows=self.project.rows(); row=next((r for r in rows if r['path']==path),None)
        if not row: raise ValueError('Unknown photograph.')
        row['decision']=decision;row['reviewed']=int(decision!='auto')
        target = self.project.get('target')
        error=None
        if target:
            try:
                selected,reasons,_=optimize(rows,self.project.get('plan'),target,json.loads(self.project.current()['requirements']),self.project.get('pairs',{}))
                for r in rows:r.update(selected=int(r['path'] in selected),reason=reasons.get(r['path'],'Alternative outside this gallery'))
            except ValueError as exc:
                error=exc
                for r in rows:r.update(selected=0,reason='Resolve the conflicting requirements and regenerate')
        with self.project.edit() as db:self.project.write_decisions(db,rows)
        if error:raise error
        return 'Decision saved; confirmed choices are protected.'

    def collection(self, name=None, collection_id=None, clone=False):
        if collection_id is not None:
            if int(collection_id) not in {c['id'] for c in self.project.collections()}:raise ValueError('Unknown collection.')
            self.project.set('active_collection',int(collection_id))
            return 'Collection opened.'
        if not name or not name.strip():raise ValueError('Enter a collection name.')
        with self.project.connect() as db:
            current=self.project.current()
            cursor=db.execute('INSERT INTO collections(name,target,requirements) VALUES(?,?,?)',
                             (name.strip(),current['target'] if clone else None,current['requirements'] if clone else '{}'))
            cid=cursor.lastrowid
            if clone:db.execute('INSERT INTO decisions SELECT ?,path,decision,selected,reason,reviewed FROM decisions WHERE collection_id=?',(cid,self.project.active()))
            db.execute("INSERT OR REPLACE INTO settings VALUES('active_collection',?)",(json.dumps(cid),))
        return 'Collection created. It shares analysis, but has independent choices.'

    def rename_collection(self,name):
        if not name.strip():raise ValueError('Enter a name.')
        with self.project.edit() as db:db.execute('UPDATE collections SET name=? WHERE id=?',(name.strip(),self.project.active()))
        return 'Collection renamed.'

    def history(self, redo=False):
        self.project.undo(redo)
        return 'Redone.' if redo else 'Undone.'

    def review(self,path,action='retain',replacement=None):
        if action in ('keep','exclude'):return self.decision(path,action)
        rows=self.project.rows();by_path={r['path']:r for r in rows}
        if path not in by_path:raise ValueError('Unknown photograph.')
        if action=='retain':
            by_path[path].update(reviewed=1,decision='keep' if by_path[path]['selected'] else 'exclude')
        elif action=='replace':
            if replacement not in by_path or replacement==path:raise ValueError('Choose a different replacement.')
            by_path[path].update(decision='exclude',reviewed=1)
            by_path[replacement].update(decision='keep',reviewed=1)
            selected,reasons,_=optimize(rows,self.project.get('plan'),self.project.get('target'),json.loads(self.project.current()['requirements']),self.project.get('pairs',{}))
            for r in rows:r.update(selected=int(r['path'] in selected),reason=reasons.get(r['path'],'Alternative outside this gallery'))
        else:raise ValueError('Unknown review action.')
        with self.project.edit() as db:self.project.write_decisions(db,rows)
        return 'Review resolved and remembered in this collection.'

    def preference(self, winner, loser):
        known = {r['path'] for r in self.project.rows()}
        if winner == loser or winner not in known or loser not in known:
            raise ValueError('Choose two different imported photographs.')
        result = self.engine().request('/api/comparison/submit',
                     {'photo_a': winner, 'photo_b': loser, 'winner': 'a'})
        self.project.event('preference', result)
        return 'Preference recorded by the analysis engine. Learning requires sufficient comparisons.'

    def train(self):
        self.engine().run_cli('--train-ranker', timeout=900)
        self.refresh()
        return 'Learning attempt completed. See ranking status; insufficient examples may leave ranking untrained.'

    def pair_files(self):
        rows=self.project.rows();known={r['path']:r for r in rows};pairs={};sidecars={};ambiguous=[]
        identities={}
        for row in rows:
            try:
                stamp=os.stat(row['path']);identities[(stamp.st_dev,stamp.st_ino)]=row['path']
            except OSError:pass
        host=self.engine()
        for row in rows:
            if not row['data']:continue
            path=Path(row['path'])
            inventory=host.request('/api/photo/related_files?'+urlencode({'path':str(path)}))
            if inventory['inventory_state']!='checked':
                ambiguous.append(str(path));continue
            # The pinned Windows API can emit both .nef and .NEF for one file.
            # Deduplicate by verified filesystem identity, never merely by filename similarity.
            raw_files={}
            for entry in inventory['files']:
                if entry['kind']=='raw' and entry['state']=='available':
                    candidate=path.with_name(entry['name']).resolve();stamp=candidate.stat();identity=(stamp.st_dev,stamp.st_ino)
                    raw_files[identity]=identities.get(identity,str(candidate))
            raw=list(raw_files.values())
            if path.suffix.lower() in ('.jpg','.jpeg') and len(raw)==1 and raw[0] in known:
                pairs[str(path)]=raw
            elif len(raw)>1:ambiguous.append(str(path))
            files=[]
            for entry in inventory['files']:
                if entry['kind'].startswith('xmp') and entry['state']=='available':
                    if entry['kind']=='xmp_basename' and inventory.get('basename_sidecar_unverified'):
                        ambiguous.append(str(path)+' (ambiguous sidecar)');continue
                    item=path.with_name(entry['name']).resolve()
                    files.append({'path':str(item),'sha':digest(item)})
            if files:sidecars[str(path)]=files
        if pairs==self.project.get('pairs',{}) and sidecars==self.project.get('sidecars',{}) and ambiguous==self.project.get('pairing_ambiguities',[]):
            return 'File associations checked.'
        self.project.set('pairs',pairs);self.project.set('sidecars',sidecars);self.project.set('pairing_ambiguities',ambiguous)
        with self.project.connect() as db:
            db.execute("UPDATE decisions SET selected=0,reason='File associations changed; regenerate the gallery'")
            db.execute('UPDATE history SET undone=2')
        return f'{len(pairs)} RAW/JPEG pairs found by the analysis engine; {len(ambiguous)} associations need manual checking. Regenerate your gallery.'

    def camera_offset(self,camera,seconds):
        seconds=int(seconds)
        if abs(seconds)>86400*365:raise ValueError('Clock correction exceeds one year.')
        offsets=self.project.get('camera_offsets',{});pending=self.project.get('clock_pending')
        if pending and (pending['camera']!=camera or pending['seconds']!=seconds):
            raise ValueError('Finish the pending camera correction before starting another.')
        self.refresh()
        def parse(value):
            try:return datetime.strptime(value,'%Y:%m:%d %H:%M:%S')
            except ValueError:return datetime.fromisoformat(value)
        if not pending:
            delta=seconds-offsets.get(camera,0)
            if not delta:return 'Camera correction is already applied.'
            changes=[]
            for row in self.project.rows():
                data=json.loads(row['data']) if row['data'] else {}
                if (data.get('camera_model') or 'Unknown camera')!=camera or not data.get('date_taken'):continue
                try:date=parse(data['date_taken'])
                except ValueError:continue
                changes.append({'path':row['path'],'old':date.isoformat(),'new':(date+timedelta(seconds=delta)).isoformat()})
            if not changes:raise ValueError('This camera has no usable capture times.')
            pending={'camera':camera,'seconds':seconds,'delta':delta,'changes':changes}
            self.project.set('clock_pending',pending)
        current={r['path']:json.loads(r['data']) for r in self.project.rows() if r['data']};paths=[]
        for change in pending['changes']:
            value=parse(current[change['path']]['date_taken']).isoformat()
            if value==change['old']:paths.append(change['path'])
            elif value!=change['new']:raise ValueError('Capture times changed outside the pending correction; no further changes applied.')
        host=self.engine()
        for start in range(0,len(paths),500):
            body={'photo_paths':paths[start:start+500],'offset_seconds':pending['delta']}
            preview=host.request('/api/photos/capture_date/preview',body)
            host.request('/api/photos/capture_date/apply',{**body,'preview_token':preview['preview_token']})
        host.run_cli('--recompute-burst',timeout=900)
        offsets[str(camera)]=seconds
        self.project.set('camera_offsets',offsets)
        self.project.set('clock_pending',None);self.refresh();self.project.check_originals()
        return 'Capture times and burst groups updated in the catalogue without AI reanalysis. Original files are unchanged.'

    def relink(self,old_root,new_root):
        from recovery import relink
        return relink(self,old_root,new_root)

    def recover(self):
        from recovery import resume
        return resume(self)

    def restore_project(self, backup, destination):
        import sqlite3
        if not str(destination).strip():raise ValueError('Enter a new recovery project folder.')
        source=Path(backup).resolve();target=Path(destination).resolve()
        if not source.is_file() or not source.is_relative_to(self.project.path/'backups'):
            raise ValueError('Choose a backup belonging to this project.')
        if target.exists() and any(target.iterdir()):raise ValueError('Restore into a new empty folder; existing work is never overwritten.')
        if self.host:self.host.stop();self.host=None
        origin=self.project.path
        def copy_database(source_path,target_path):
            src=sqlite3.connect(source_path.as_uri()+'?mode=ro',uri=True)
            try:
                if src.execute('PRAGMA quick_check').fetchone()[0]!='ok':raise ValueError('Backup database failed integrity verification.')
                dst=sqlite3.connect(target_path)
                try:src.backup(dst)
                finally:dst.close()
            finally:src.close()
        target.mkdir(parents=True,exist_ok=True)
        copy_database(source,target/'project.sqlite')
        engine=origin/'engine'
        if (engine/'facet.db').exists():
            (target/'engine').mkdir()
            copy_database(engine/'facet.db',target/'engine/facet.db')
            for name in ('config.json','adapter-credential.txt','.facet_secret'):
                if (engine/name).is_file():shutil.copy2(engine/name,target/'engine'/name)
            if (engine/'.facet_cache').is_dir():shutil.copytree(engine/'.facet_cache',target/'engine/.facet_cache')
        self.open(target)
        return 'Project decisions restored into a separate project. Current engine analysis was reused; the source project and originals are unchanged.'

    def export(self, directory, include_companions=True):
        if not str(directory).strip():
            raise ValueError('Enter an export destination.')
        rows = [r for r in self.project.rows() if r['selected']]
        if not rows:
            raise ValueError('Generate a selection first.')
        base = Path(directory).expanduser().resolve()
        for root in self.project.get('sources', []):
            source = Path(root)
            if base == source or source in base.parents:
                raise ValueError('Choose an export destination outside your source folders.')
        self.project.check_originals()
        base.mkdir(parents=True, exist_ok=True)
        required_paths = {r['path'] for r in rows}
        if include_companions:
            pairs = self.project.get('pairs', {})
            sidecars = self.project.get('sidecars', {})
            for row in rows:
                required_paths.update(pairs.get(row['path'], []))
                required_paths.update(s['path'] for s in sidecars.get(row['path'], []))
        required_bytes = sum(Path(p).stat().st_size for p in required_paths)
        if shutil.disk_usage(base).free < required_bytes:
            raise ValueError('There is not enough space for these photos. Choose another export folder.')
        destination = base / ('Gallery-' + time.strftime('%Y%m%d-%H%M%S') + '-' + str(time.time_ns())[-6:])
        destination.mkdir()  # Exclusive new folder: never overwrite any existing photograph.
        receipt = {'complete': False, 'files': [], 'destination': str(destination),'collection':self.project.current(),
                   'camera_offsets':self.project.get('camera_offsets',{})}
        receipt_path=destination/'export-receipt.json'
        def save_receipt():
            temporary=destination/'export-receipt.tmp'
            temporary.write_text(json.dumps(receipt,indent=2),encoding='utf-8')
            temporary.replace(receipt_path)
        save_receipt()
        try:
            all_rows={r['path']:r for r in self.project.rows()}
            for index, row in enumerate(rows, 1):
                files=[row]
                if include_companions:
                    files.extend(all_rows[p] for p in self.project.get('pairs',{}).get(row['path'],[]))
                    files.extend(self.project.get('sidecars',{}).get(row['path'],[]))
                for file in files:
                    source=Path(file['path']);target=destination/f'{index:05d}-{source.name}'
                    if digest(source)!=file['sha']:raise ValueError(f'Changed source or sidecar: {source}')
                    receipt['incomplete_file']=str(target)
                    save_receipt()
                    with source.open('rb') as inp,target.open('xb') as out:
                        while block:=inp.read(1024*1024):
                            if self.cancelled.is_set():raise ValueError('Export cancelled; the incomplete receipt identifies the partial delivery.')
                            out.write(block)
                    if digest(target)!=file['sha'] or digest(source)!=file['sha']:raise ValueError(f'Copy integrity failed: {source}')
                    receipt['files'].append({'source':str(source),'copy':str(target),'sha256':file['sha']})
                    receipt.pop('incomplete_file',None)
                    save_receipt()
                data=json.loads(row['data']) if row['data'] else {}
                metadata={'original':row['path'],'analysis':data,'decision':row['decision'],
                          'collection':self.project.current()['name'],'camera_clock_offset_seconds':self.project.get('camera_offsets',{}).get(data.get('camera_model') or 'Unknown camera',0)}
                (destination/f'{index:05d}-{Path(row["path"]).name}.studio.json').write_text(json.dumps(metadata,indent=2),encoding='utf-8')
                from metadata_export import write_xmp
                write_xmp(destination/f'{index:05d}-{Path(row["path"]).name}.studio.xmp',data,self.project.current()['name'])
            receipt['complete'] = True
        except Exception as error:
            receipt['error']=str(error)
            raise
        finally:
            save_receipt()
            self.project.event('export', receipt)
        return f'Exported and verified {len(rows)} photographs to {destination}'

    def snapshot(self, since=None):
        result = dict(self.status)
        result['revision']=self.revision
        if since is not None and since==self.revision:
            result['unchanged']=True
            return result
        if not self.project and self.recent_file and self.recent_file.is_file():
            recent = Path(self.recent_file.read_text(encoding='utf-8'))
            if (recent / 'project.sqlite').is_file():
                result['recent_project'] = str(recent)
        if self.project:
            rows = self.project.rows()
            categorize(rows,self.project.get('plan',{}),self.project.get('keeper_hints',{}))
            pairs=self.project.get('pairs',{});offsets=self.project.get('camera_offsets',{})
            paired_by={p:primary for primary,members in pairs.items() for p in members}
            memberships = {}
            for index, group in enumerate(self.project.get('plan', {}).get('groups', [])):
                for photo in group['photos']:
                    memberships.setdefault(photo['path'], []).append(index)
            for row in rows:
                row['data'] = json.loads(row['data']) if row['data'] else None
                row['groups'] = memberships.get(row['path'], [])
                row['missing']=not Path(row['path']).is_file()
                row['paired_with']=paired_by.get(row['path'])
                row['corrected_time']=None
                if row['data'] and row['data'].get('date_taken'):
                    try:
                        try:value=datetime.strptime(row['data']['date_taken'],'%Y:%m:%d %H:%M:%S')
                        except ValueError:value=datetime.fromisoformat(row['data']['date_taken'])
                        row['corrected_time']=value.isoformat()
                    except ValueError:pass
                row.pop('sha')
            result.update(project=str(self.project.path), photos=rows, target=self.project.get('target'),
                          engine_ready=bool(self.host and self.host.proc and self.host.proc.poll() is None),
                          people=self.project.get('people', {}), ranker=self.project.get('ranker', {}),
                          collections=self.project.collections(),active_collection=self.project.active(),
                          requirements=json.loads(self.project.current()['requirements']),
                          optimization=self.project.get('last_optimization'),pairs=self.project.get('pairs',{}),
                          sources=self.project.get('sources',[]),scenes=self.project.get('scenes',[]),
                          pairing_ambiguities=self.project.get('pairing_ambiguities',[]),camera_offsets=offsets,
                          recovery_pending=bool(self.project.get('relink_pending')),clock_pending=self.project.get('clock_pending'),
                          backups=[str(p) for p in sorted((self.project.path/'backups').glob('*.sqlite'),reverse=True)[:20]])
        return result

    def close(self):
        self.cancelled.set()
        if self.host:
            self.host.stop()
            self.host = None
        if self.worker and self.worker.is_alive() and self.worker is not threading.current_thread():
            self.worker.join(timeout=15)
        if self.project_lock:
            self.project_lock.close()
            self.project_lock = None
