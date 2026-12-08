"""Small deterministic tests of application constraints, not fabricated engine evidence."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import json
import tempfile
import unittest
from store import Project, choose
from service import Studio


class WorkflowTests(unittest.TestCase):
    def test_project_lock_and_empty_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            first=Studio();second=Studio()
            first.open(Path(tmp)/'project',True)
            try:
                with self.assertRaises(ValueError): second.open(Path(tmp)/'project')
                with self.assertRaises(ValueError): first.export('')
                with self.assertRaises(ValueError): Project('',True)
                with self.assertRaises(ValueError): first.open(Path(tmp)/'project',True)
            finally:
                first.close();second.close()

    def test_constraints_and_ungrouped(self):
        rows = [{'path':p, 'decision':'auto', 'data':json.dumps({'aggregate':score})}
                for p,score in [('a',90),('b',89),('c',70)]]
        plan = {'groups':[{'photos':[{'path':'a'},{'path':'b'}], 'plan':{'keep_paths':['a']}}]}
        self.assertEqual(choose(rows,plan,2)[0], {'a','c'})
        rows[1]['decision']='keep'
        self.assertEqual(choose(rows,plan,1)[0], {'b'})
        rows[0]['decision']='keep'
        with self.assertRaises(ValueError): choose(rows,plan,1)
        with self.assertRaises(ValueError): choose(rows,dict(plan,truncated=True),2)
        rows[2]['decision']='exclude'
        with self.assertRaises(ValueError): choose(rows,plan,3)

    def test_conflicting_override_blocks_export_and_new_import_invalidates(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source=root/'source';source.mkdir()
            for name in ('a.jpg','b.jpg'): (source/name).write_bytes(name.encode())
            studio=Studio();studio.open(root/'project',True)
            try:
                studio.import_photos(source)
                with studio.project.connect() as db:
                    db.execute('UPDATE photos SET data=?',(json.dumps({'aggregate':80}),))
                studio.project.set('plan',{'groups':[]});studio.select(1)
                rows=studio.project.rows();studio.decision(rows[0]['path'],'keep')
                with self.assertRaises(ValueError): studio.decision(rows[1]['path'],'keep')
                self.assertFalse(any(r['selected'] for r in studio.project.rows()))
                with self.assertRaises(ValueError): studio.export(root/'delivery')
                studio.select(2)
                (source/'c.jpg').write_bytes(b'new source')
                studio.import_photos(source)
                self.assertFalse(any(r['selected'] for r in studio.project.rows()))
                with self.assertRaises(ValueError): studio.select(2)
            finally: studio.close()

    def test_persistence_export_and_changed_original(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); source=root/'source';source.mkdir()
            (source/'photo.jpg').write_bytes(b'original bytes, not inference evidence')
            studio=Studio();studio.open(root/'project',True);studio.import_photos(source)
            path=studio.project.rows()[0]['path']
            with studio.project.connect() as db:
                db.execute('UPDATE photos SET data=?',(json.dumps({'aggregate':80}),))
            studio.project.set('plan', {'groups':[]})
            studio.select(1);studio.decision(path,'keep');studio.open(root/'project')
            self.assertEqual(studio.project.rows()[0]['decision'],'keep')
            studio.export(root/'delivery')
            copies=list((root/'delivery').rglob('*.jpg'))
            self.assertEqual(len(copies),1);self.assertEqual(copies[0].read_bytes(),(source/'photo.jpg').read_bytes())
            with self.assertRaises(ValueError): studio.export(source)
            (source/'photo.jpg').write_bytes(b'changed outside app')
            with self.assertRaises(ValueError): studio.export(root/'delivery')
            studio.close()


if __name__=='__main__': unittest.main()
