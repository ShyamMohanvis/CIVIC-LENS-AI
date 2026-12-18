import unittest,tempfile,pathlib,sys,json,random
from PIL import Image
from balance import PROFILES, select, screen, Tree, verify_receipt
from import_candidates import run
from kit import LABELS,write,digest
class TestBalance(unittest.TestCase):
    def fixture(self,n):
        return [dict(id=f'{s}-{c}-{i}',split=s,label=c,group=f'{s}-{c}-{i}',source=str(i%2)) for s in ('train','val','test') for c in LABELS for i in range(n)]
    def test_real_quota_math(self):
        self.assertEqual(sum(PROFILES['full'].values())*7,10500)
        self.assertEqual(sum(PROFILES['balanced'].values())*7,5250)
    def test_full_first(self):
        out,r=select(self.fixture(1050))
        self.assertEqual(r['profile'],'full');self.assertEqual(len(out),10500)
    def test_fallback(self):
        out,r=select(self.fixture(525))
        self.assertEqual(r['profile'],'balanced');self.assertEqual(len(out),5250)
    def test_missing_class_blocks(self):
        out,r=select([x for x in self.fixture(525) if x['label']!='water_leakage'])
        self.assertEqual(out,[]);self.assertIsNone(r['profile'])
    def test_explicit_full_does_not_fallback(self):
        out,r=select(self.fixture(525),requested='full')
        self.assertEqual(out,[])
    def test_group_cap(self):
        rr=self.fixture(525)
        for x in rr:
            if x['label']=='broken_streetlight':x['group']=x['split']+'same'
        out,r=select(rr);self.assertEqual(out,[])
    def test_tree_distance(self):
        t=Tree();t.add(0,'a');t.add(3,'b');t.add(255,'c')
        self.assertEqual(set(t.search(1,1)),{'a','b'})
    def test_duplicate_cross_split_quarantine(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/'a.png';Image.new('RGB',(64,64),'red').save(p)
            rr=[dict(id=str(i),split=s,label='pothole',path=str(p)) for i,s in enumerate(['train','test'])]
            out,conflicts,ids=screen(rr);self.assertFalse(out);self.assertEqual(len(ids),2)
    def test_folder_import_never_approves(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/'garbage';p.mkdir();Image.new('RGB',(64,64)).save(p/'a.png')
            rr,err=run(d,'folder',{'garbage':'garbage_accumulation'},'s','review','train','')
            self.assertEqual(len(rr),1);self.assertEqual(rr[0]['approved'],'no');self.assertEqual(rr[0]['group'],'')
    def test_coco_multi_issue_not_autolabelled(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d);Image.new('RGB',(64,64)).save(p/'a.png')
            j=p/'a.json';j.write_text(json.dumps({'categories':[{'id':1,'name':'a'},{'id':2,'name':'b'}],'images':[{'id':1,'file_name':'a.png'}],'annotations':[{'image_id':1,'category_id':1},{'image_id':1,'category_id':2}]}))
            rr,_=run(d,'coco',{'a':'pothole','b':'water_leakage'},'s','review','train','',j)
            self.assertEqual(rr[0]['label'],'');self.assertEqual(rr[0]['approved'],'no')
    def test_receipt_changed(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d);m=p/'m.csv';m.write_text('x');r=p/'r.json';r.write_text(json.dumps({'profile':'balanced','status':'ready_for_training','manifest_sha256':'bad'}))
            with self.assertRaisesRegex(ValueError,'changed'):verify_receipt(m,r)
if __name__=='__main__':unittest.main()
