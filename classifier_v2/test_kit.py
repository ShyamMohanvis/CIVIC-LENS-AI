import unittest,tempfile,pathlib,sys,io,zipfile,argparse,json
from PIL import Image
import numpy as np
from kit import ROOT,LABELS,digest,read_ref,decode,write,validate,recover,rows
from inference import Classifier,preprocess
class TestKit(unittest.TestCase):
    def image(self,i=0):
        im=Image.new('RGB',(64,48),(i,20,40));b=io.BytesIO();im.save(b,format='PNG');return b.getvalue()
    def test_recover_zip_and_hash(self):
        with tempfile.TemporaryDirectory() as td:
            p=pathlib.Path(td);b=self.image()
            with zipfile.ZipFile(p/'data.zip','w') as z:z.writestr('dataset/abc.png',b)
            rr=[dict(id='a',source='S',member='abc.png',sha256=digest(b),path='',approved='no')]
            write(p/'input.csv',rr)
            recover(argparse.Namespace(manifest=str(p/'input.csv'),roots=[str(p/'data.zip')],output=str(p/'out.csv')))
            self.assertEqual(read_ref(rows(p/'out.csv')[0]['path']),b)
    def test_recover_wrong_bytes(self):
        with tempfile.TemporaryDirectory() as td:
            p=pathlib.Path(td);(p/'abc.png').write_bytes(self.image())
            write(p/'in.csv',[dict(id='a',source='S',member='abc.png',sha256='f'*64,path='',approved='no')])
            recover(argparse.Namespace(manifest=str(p/'in.csv'),roots=[str(p)],output=str(p/'out.csv')))
            self.assertEqual(rows(p/'out.csv')[0]['path'],'')
    def test_no_approval(self):
        with self.assertRaises(ValueError):validate(ROOT/'manifests/candidates.csv',1)
    def fixture(self,p):
        rr=[]
        for s in ('train','val','test'):
            for c in LABELS:
                i=len(rr);b=self.image(i);f=p/f'{i}.png';f.write_bytes(b)
                rr.append(dict(id=str(i),source='synthetic-test-only',group=str(i),license='test fixture',path=str(f),sha256=digest(b),label=c,split=s,approved='yes'))
        return rr
    def test_valid_reviewed_fixture(self):
        with tempfile.TemporaryDirectory() as td:
            p=pathlib.Path(td);write(p/'m.csv',self.fixture(p))
            self.assertEqual(len(validate(p/'m.csv',1)),21)
    def test_group_leakage(self):
        with tempfile.TemporaryDirectory() as td:
            p=pathlib.Path(td);rr=self.fixture(p);rr[-1]['group']=rr[0]['group'];write(p/'m.csv',rr)
            with self.assertRaisesRegex(ValueError,'group leakage'):validate(p/'m.csv',1)
    def test_exact_duplicate(self):
        with tempfile.TemporaryDirectory() as td:
            p=pathlib.Path(td);rr=self.fixture(p);rr[-1]['path']=rr[0]['path'];rr[-1]['sha256']=rr[0]['sha256'];write(p/'m.csv',rr)
            with self.assertRaisesRegex(ValueError,'duplicate image'):validate(p/'m.csv',1)
    def test_missing_model(self):
        with tempfile.TemporaryDirectory() as td:
            self.assertEqual(Classifier(td).predict(self.image())['status'],'manual_required')
    def test_preprocessing(self):
        x=preprocess(self.image());self.assertEqual(x.shape,(1,3,224,224));self.assertTrue(np.isfinite(x).all())
        with self.assertRaises(Exception):preprocess(b'bad')
    def test_model_init_and_gradient(self):
        import torch
        from train import build,transform
        torch.set_num_threads(2);m=build().eval()
        x=transform()(decode(self.image())).unsqueeze(0)
        self.assertTrue(np.allclose(x.numpy(),preprocess(self.image()),atol=1e-6))
        y=m(x);self.assertEqual(tuple(y.shape),(1,7));y.sum().backward()
        self.assertIsNotNone(m.classifier[-1].weight.grad)
    def test_historical_holdout_is_locked(self):
        with tempfile.TemporaryDirectory() as td:
            p=pathlib.Path(td);rr=self.fixture(p);rr[0]["sha256"]=next(r["sha256"] for r in rows(ROOT/"manifests/candidates.csv") if r["split"]=="test");write(p/"m.csv",rr)
            with self.assertRaisesRegex(ValueError,"historical holdout"):validate(p/"m.csv",1)
    def test_registry(self):
        reg=json.loads((ROOT/'MODEL_REGISTRY.json').read_text())
        for n,r in reg.items():self.assertEqual(digest((ROOT/n).read_bytes()),r['sha256'])
if __name__=='__main__':unittest.main(verbosity=2)
