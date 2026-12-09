"""Application-owned state. Never opens the engine's database."""
import hashlib
import json
from pathlib import Path
import sqlite3
import time
from contextlib import contextmanager


def digest(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


PHOTO_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.gif', '.tif', '.tiff', '.webp', '.heic', '.heif',
                      '.cr2', '.cr3', '.nef', '.arw', '.dng', '.raf', '.orf', '.rw2','.srw','.pef'}

class Project:
    def __init__(self, directory, create=False):
        if not str(directory).strip():
            raise ValueError('Enter a project folder.')
        self.path = Path(directory).expanduser().resolve()
        if create:
            if self.path.exists() and any(self.path.iterdir()):
                raise ValueError('Choose an empty folder for a new project, or use Open project.')
            self.path.mkdir(parents=True, exist_ok=True)
        if not create and not (self.path / 'project.sqlite').is_file():
            raise ValueError('Choose a project folder created by this application.')
        with self.connect() as db:
            db.executescript('''
                CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS photos(path TEXT PRIMARY KEY, sha TEXT NOT NULL,
                    data TEXT, decision TEXT NOT NULL DEFAULT 'auto', selected INTEGER NOT NULL DEFAULT 0,
                    reason TEXT NOT NULL DEFAULT 'Awaiting analysis');
                CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY, at REAL, kind TEXT, data TEXT);
                CREATE TABLE IF NOT EXISTS collections(id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE,
                    target INTEGER, requirements TEXT NOT NULL DEFAULT '{}');
                CREATE TABLE IF NOT EXISTS decisions(collection_id INTEGER, path TEXT,
                    decision TEXT NOT NULL DEFAULT 'auto', selected INTEGER NOT NULL DEFAULT 0,
                    reason TEXT NOT NULL DEFAULT 'Awaiting selection', reviewed INTEGER NOT NULL DEFAULT 0,
                    PRIMARY KEY(collection_id,path));
                CREATE TABLE IF NOT EXISTS history(id INTEGER PRIMARY KEY, collection_id INTEGER,
                    before_state TEXT, after_state TEXT, undone INTEGER NOT NULL DEFAULT 0);
            ''')
            if not db.execute('SELECT 1 FROM collections').fetchone():
                db.execute("INSERT INTO collections(id,name) VALUES(1,'Full gallery')")
                db.execute('INSERT INTO decisions(collection_id,path,decision,selected,reason) SELECT 1,path,decision,selected,reason FROM photos')
                old = db.execute("SELECT value FROM settings WHERE key='target'").fetchone()
                if old: db.execute('UPDATE collections SET target=? WHERE id=1', (json.loads(old[0]),))
                db.execute("INSERT OR REPLACE INTO settings VALUES('active_collection','1')")
            if db.execute('PRAGMA quick_check').fetchone()[0] != 'ok':
                raise ValueError('Project integrity check failed. Restore a project backup.')

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path / 'project.sqlite', timeout=30)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    def get(self, key, default=None):
        with self.connect() as db:
            if key == 'target':
                row = db.execute('SELECT target FROM collections WHERE id=?', (self.active(),)).fetchone()
                return row[0] if row and row[0] is not None else default
            row = db.execute('SELECT value FROM settings WHERE key=?', (key,)).fetchone()
        return json.loads(row[0]) if row else default

    def set(self, key, value):
        with self.connect() as db:
            db.execute('INSERT OR REPLACE INTO settings VALUES (?,?)', (key, json.dumps(value)))

    def event(self, kind, data):
        with self.connect() as db:
            db.execute('INSERT INTO events(at,kind,data) VALUES (?,?,?)', (time.time(), kind, json.dumps(data)))

    def rows(self):
        with self.connect() as db:
            return [dict(r) for r in db.execute('''SELECT p.path,p.sha,p.data,
                COALESCE(d.decision,'auto') AS decision,COALESCE(d.selected,0) AS selected,
                COALESCE(d.reason,'Awaiting selection') AS reason,COALESCE(d.reviewed,0) AS reviewed
                FROM photos p LEFT JOIN decisions d ON d.path=p.path AND d.collection_id=? ORDER BY p.path''', (self.active(),))]

    def active(self):
        return self.get('active_collection', 1)

    def collections(self):
        with self.connect() as db:
            return [dict(r) for r in db.execute('SELECT * FROM collections ORDER BY id')]

    def current(self):
        return next(c for c in self.collections() if c['id'] == self.active())

    def state(self, db):
        return {'collection': dict(db.execute('SELECT * FROM collections WHERE id=?', (self.active(),)).fetchone()),
                'decisions': [dict(r) for r in db.execute('SELECT * FROM decisions WHERE collection_id=? ORDER BY path', (self.active(),))]}

    @contextmanager
    def edit(self):
        with self.connect() as db:
            before = self.state(db)
            yield db
            after = self.state(db)
            if before != after:
                # Superseded redo entries remain preserved as history, but are not replayable.
                db.execute('UPDATE history SET undone=2 WHERE collection_id=? AND undone=1', (self.active(),))
                db.execute('INSERT INTO history(collection_id,before_state,after_state) VALUES(?,?,?)',
                           (self.active(), json.dumps(before), json.dumps(after)))

    def undo(self, redo=False):
        with self.connect() as db:
            row = db.execute('SELECT * FROM history WHERE collection_id=? AND undone=? ORDER BY id '+('ASC' if redo else 'DESC')+' LIMIT 1',
                             (self.active(), int(redo))).fetchone()
            if not row: raise ValueError('Nothing to redo.' if redo else 'Nothing to undo.')
            state = json.loads(row['after_state' if redo else 'before_state'])
            c = state['collection']
            db.execute('UPDATE collections SET name=?,target=?,requirements=? WHERE id=?', (c['name'],c['target'],c['requirements'],c['id']))
            db.execute('DELETE FROM decisions WHERE collection_id=?', (self.active(),))
            db.executemany('INSERT INTO decisions VALUES(:collection_id,:path,:decision,:selected,:reason,:reviewed)', state['decisions'])
            db.execute('UPDATE history SET undone=? WHERE id=?', (0 if redo else 1,row['id']))

    def write_decisions(self, db, rows):
        db.executemany('INSERT OR REPLACE INTO decisions VALUES(?,?,?,?,?,?)',
            [(self.active(),r['path'],r['decision'],r['selected'],r['reason'],r.get('reviewed',0)) for r in rows])

    def backup(self):
        folder = self.path / 'backups'; folder.mkdir(exist_ok=True)
        destination = folder / f'project-{time.time_ns()}.sqlite'
        with self.connect() as source:
            target = sqlite3.connect(destination)
            try: source.backup(target)
            finally: target.close()
        return str(destination)

    def import_folder(self, folder, cancelled=None):
        if not str(folder).strip():
            raise ValueError('Enter a photo folder.')
        source = Path(folder).expanduser().resolve()
        if not source.is_dir():
            raise ValueError('Photo folder does not exist.')
        if source == self.path or source in self.path.parents or self.path in source.parents:
            raise ValueError('Keep the project folder separate from the source photo folder.')
        files = sorted(p.resolve() for p in source.rglob('*') if p.is_file() and p.suffix.lower() in PHOTO_EXTENSIONS)
        if not files:
            raise ValueError('No supported photographs found.')
        # Hash outside the transaction. A failed import commits nothing.
        records = []
        for path in files:
            if cancelled and cancelled():
                raise InterruptedError('Import stopped. Choose a photo folder to continue.')
            records.append((str(path), digest(path)))
        with self.connect() as db:
            for path, sha in records:
                existing = db.execute('SELECT sha FROM photos WHERE path=?', (path,)).fetchone()
                if existing and existing[0] != sha:
                    raise ValueError(f'Original changed since import: {path}. Resolve it before continuing.')
                db.execute('INSERT OR IGNORE INTO photos(path,sha) VALUES (?,?)', (path, sha))
            roots = self.get('sources', [])
            if str(source) not in roots:
                roots.append(str(source))
            db.execute('INSERT OR REPLACE INTO settings VALUES (?,?)', ('sources', json.dumps(roots)))
        return len(files)

    def contains(self, path):
        with self.connect() as db:
            return db.execute('SELECT 1 FROM photos WHERE path=?',(path,)).fetchone() is not None

    def check_originals(self):
        for row in self.rows():
            if not Path(row['path']).is_file() or digest(row['path']) != row['sha']:
                raise ValueError(f"Missing or changed original: {row['path']}")


def choose(rows, plan, target):
    """Use engine ordering/proposals; prefer distinct engine groups before repeats."""
    if plan.get('truncated') or plan.get('oversize_groups'):
        raise ValueError('Engine group plan is incomplete. Selection stopped; no photographs were silently omitted.')
    available = [r for r in rows if r['data'] and r['decision'] != 'exclude']
    locked = [r for r in available if r['decision'] == 'keep']
    if target < len(locked) or target > len(available) or target < 1:
        raise ValueError(f'Choose a size from {max(1, len(locked))} to {len(available)}; manual decisions are protected.')
    proposed, memberships = set(), {}
    for index, group in enumerate(plan.get('groups', [])):
        proposed.update(group['plan']['keep_paths'])
        for photo in group['photos']:
            memberships.setdefault(photo['path'], set()).add(index)
    selected = {r['path'] for r in locked}
    covered = set().union(*(memberships.get(p, set()) for p in selected)) if selected else set()
    reasons = {p: 'You chose to keep this photograph' for p in selected}
    while len(selected) < target:
        candidates = [r for r in available if r['path'] not in selected]
        def priority(row):
            data = json.loads(row['data'])
            groups = memberships.get(row['path'], set())
            score = data.get('learned_score')
            if score is None:
                score = data.get('aggregate')
            return (not bool(groups & covered), row['path'] in proposed,
                    score if score is not None else -1e9, row['path'])
        winner = max(candidates, key=priority)
        path = winner['path']
        reasons[path] = ('Preferred in its group by the analysis' if path in proposed
                         else 'Available ranking and variety within your gallery size')
        selected.add(path)
        covered.update(memberships.get(path, set()))
    return selected, reasons
