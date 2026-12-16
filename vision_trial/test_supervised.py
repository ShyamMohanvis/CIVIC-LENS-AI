"""Verify the actual locked shadow checkpoint, safeguards and regression evidence."""
import json, statistics, sys, unittest
from types import SimpleNamespace
from collections import Counter
from make_supervised import content,read
import supervised_review as review
from supervised_model import OUT,ROOT,metrics,LABELS,sha
from supervised_shadow import Shadow,unavailable
from vision import prep,torch
import train_supervised as train

class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg=read('supervised_lock')
        cls.data=read('supervised_expanded')
        cls.device=SimpleNamespace(device='cuda')
        cls.frozen=read('supervised/'+cls.cfg['round']+'/'+cls.cfg['model'])
    def test_weights(self):
        for name in ('initial','expanded'):
            c=read('supervised/'+name+'/comparison')
            for run in c['runs']:
                self.assertEqual(sha(OUT/name/(run['model']+'.pt')),run['checkpoint'])
        for overrides in ({'approved':True},{'checkpoint':'0'*64},{'floor':.3},{'temp':0},{'model':'../'},{'implementation':'corrupt'}):
            with self.assertRaises(ValueError):Shadow(self.device,dict(self.cfg,**overrides))
        self.assertIsNone(unavailable(None)['decision'])
    def test_runtime_reproduces_selection(self):
        from vision import Vision
        enc=Vision('clip') if self.cfg['model'].startswith('clip') else self.device
        engine=Shadow(enc)
        keys={r['sha256']:r for r in self.frozen['predictions']}
        self.assertEqual(len(keys),24)
        for row in self.data:
            if row['split']!='select':continue
            im=prep(content(row))
            actual=engine.run(im)
            self.assertTrue(actual['review_required'])
            self.assertNotIn('suggested_category',actual)
            self.assertEqual(actual['decision'] or 'background',keys[row['sha256']]['decision'])
        self.assertEqual(engine(None),unavailable(None))
    def test_integrity(self):
        self.assertGreater(train.audit(self.data),8)
        self.assertEqual(self.data[:128],read('supervised_data'))
        self.assertTrue(all(r['split']=='train' for r in self.data[128:]))
        for data in [self.data[:128],self.data]:
            train.by_class=[[i for i,r in enumerate(data) if r['label']==lab and r['split']=='train'] for lab in LABELS]
            for i in range(10):
                epoch=train.balanced()
                self.assertTrue(all(data[j]['split']=='train' for j in epoch))
                self.assertEqual(Counter(data[j]['label'] for j in epoch),{k:24 for k in LABELS})
    def test_blind_review(self):
        pool=review.source()
        self.assertEqual(len(pool),40)
        with self.assertRaises(ValueError):review.answers(dict(reviewer='a',answers={}),pool)
        with self.assertRaises(ValueError):review.unique([('key',''),('key','')])
        with self.assertRaises(ValueError):review.answers(dict(reviewer='',answers={}),pool)
    def test_isolation(self):
        rows=read('supervised_regression')
        self.assertEqual(len(rows),60)
        self.assertTrue({*range(1,25)}<={r['case'] for r in rows})
        for r in rows:
            self.assertTrue(r['api'] and r['browser'])
            shadow=r['response'].get('shadow')
            if r['case'] in (20,21,23):
                self.assertIsNone(shadow)
            else:
                self.assertEqual(shadow['model'],self.cfg['model'])
                self.assertTrue(shadow['review_required'])
            if r['case']==24:self.assertEqual(r['saved'],201)
        replay=read('supervised/replay')
        self.assertEqual(replay['lock'],sha(ROOT/'supervised_lock.json'))
        self.assertEqual((replay['total'],replay['changed'],replay['shadow_inferences']),(207,0,207))
        self.assertFalse(self.cfg['approved'])
if __name__=='__main__':unittest.main(verbosity=2)
