"""Application-logic tests; real-engine evidence lives in separate acceptance runs."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import tempfile,json,unittest
from service import Studio
from selection import optimize,categorize


class CollectionsTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        source=self.root/'photos';source.mkdir()
        for i in range(4):(source/f'{i}.jpg').write_bytes(str(i).encode())
        self.s=Studio();self.s.open(self.root/'project',True);self.s.import_photos(source)
        with self.s.project.connect() as db:
            for i,row in enumerate(self.s.project.rows()):
                db.execute('UPDATE photos SET data=? WHERE path=?',
                    (json.dumps({'aggregate':8-i*.1,'quality_score':8,'persons':[{'id':1}] if i<2 else [{'id':2}],
                                 'category':'portrait' if i%2==0 else 'landscape'}),row['path']))
        self.s.project.set('plan',{'groups':[]})

    def tearDown(self):self.s.close();self.tmp.cleanup()

    def test_overlap_and_conflict(self):
        self.s.select(2,{'people':{'1':1,'2':1},'scenes':{'portrait':1,'landscape':1}})
        selected=[json.loads(r['data']) for r in self.s.project.rows() if r['selected']]
        self.assertEqual({d['persons'][0]['id'] for d in selected},{1,2})
        self.assertEqual({d['category'] for d in selected},{'portrait','landscape'})
        before=self.s.project.rows()
        with self.assertRaises(ValueError):self.s.select(1,{'people':{'1':1,'2':1}})
        self.assertEqual(before,self.s.project.rows())

    def test_unreadable_requires_explicit_exclusion(self):
        rows=self.s.project.rows();rows[0]['data']=None
        with self.assertRaises(ValueError):optimize(rows,{'groups':[]},2,{})
        rows[0]['decision']='exclude'
        chosen,_,_=optimize(rows,{'groups':[]},2,{})
        self.assertEqual(len(chosen),2)
        self.assertNotIn(rows[0]['path'],chosen)
        rows[0]['decision']='keep'
        with self.assertRaises(ValueError):optimize(rows,{'groups':[]},2,{})

    def test_independence_undo_reopen(self):
        self.s.select(2);path=self.s.project.rows()[0]['path'];self.s.decision(path,'keep')
        self.s.collection(name='Album',clone=True);second=self.s.project.active()
        self.s.decision(path,'exclude');self.assertEqual(self.s.project.rows()[0]['decision'],'exclude')
        self.s.history();self.assertEqual(self.s.project.rows()[0]['decision'],'keep')
        self.s.history(redo=True);self.assertEqual(self.s.project.rows()[0]['decision'],'exclude')
        self.s.collection(collection_id=1);self.assertEqual(self.s.project.rows()[0]['decision'],'keep')
        self.s.open(self.root/'project');self.assertEqual(len(self.s.project.collections()),2)
        self.s.collection(collection_id=second);self.assertEqual(self.s.project.rows()[0]['decision'],'exclude')

    def test_review_retention(self):
        rows=self.s.project.rows();a,b=rows[:2]
        self.s.project.set('plan',{'groups':[{'photos':[{'path':a['path']},{'path':b['path']}],'plan':{'keep_paths':[a['path']]}}]})
        self.s.select(1);review=[r for r in self.s.snapshot()['photos'] if r['category']=='review']
        self.assertEqual(len(review),1)
        self.s.review(review[0]['path']);self.s.select(2)
        self.assertFalse(any(r['category']=='review' for r in self.s.snapshot()['photos'] if r['path']==review[0]['path']))
        self.assertEqual(next(r for r in self.s.project.rows() if r['path']==review[0]['path'])['decision'],'keep')

    def test_engine_clean_label_is_not_unsuitable(self):
        rows=self.s.project.rows()
        for row in rows:
            d=json.loads(row['data']);d['junk_kind']='not_junk';row['data']=json.dumps(d)
        self.assertTrue(all(r['category']=='other' for r in categorize(rows,{'groups':[]},{})))

    def test_separate_backup_restore(self):
        self.s.select(2);backup=self.s.project.backup();self.s.select(1)
        original=self.s.project.path
        self.s.restore_project(backup,self.root/'restored')
        self.assertEqual(sum(r['selected'] for r in self.s.project.rows()),2)
        self.s.open(original)
        self.assertEqual(sum(r['selected'] for r in self.s.project.rows()),1)

    def test_pair_counts_once_and_exports_both(self):
        rows=self.s.project.rows();primary,companion=rows[0]['path'],rows[1]['path']
        self.s.project.set('pairs',{primary:[companion]})
        self.s.decision(primary,'keep');self.s.select(1)
        self.assertEqual(sum(r['selected'] for r in self.s.project.rows()),1)
        self.s.export(self.root/'delivery')
        receipt=json.loads(next((self.root/'delivery').rglob('export-receipt.json')).read_text())
        self.assertEqual({f['source'] for f in receipt['files']},{primary,companion})
        from xml.etree import ElementTree
        sidecar=next((self.root/'delivery').rglob('*.studio.xmp'))
        self.assertIsNotNone(ElementTree.parse(sidecar).getroot())


if __name__=='__main__':unittest.main()
