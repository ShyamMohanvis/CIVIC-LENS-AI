from prepare import *
from export import valid,TARGET
import unittest,unittest.mock as mock
from tempfile import TemporaryDirectory
import acquire
def resp(status,b,headers):
 r=mock.MagicMock();r.__enter__.return_value=r;r.status_code=status;r.headers=headers;r.iter_content.return_value=[b]
 return r
class Test(unittest.TestCase):
 def test_resume(self):
  with TemporaryDirectory(dir=D) as d, mock.patch('acquire.session') as s:
   p=P(d)/'file';get=s.return_value.get
   get.return_value=resp(200,b'abc',{'Content-Length':'6'})
   with self.assertRaises(ValueError):download('https://invalid.example',p)
   self.assertFalse(p.exists())
   get.return_value=resp(206,b'def',{'Content-Length':'3','Content-Range':'bytes 3-5/6'})
   download('https://invalid.example',p)
   self.assertEqual(p.read_bytes(),b'abcdef')
   self.assertEqual(get.call_args.kwargs['headers']['Range'],'bytes=3-')
 def test_reserve(self):
  with mock.patch('acquire.shutil.disk_usage') as use:
   use.return_value.free=10*1024**3
   with self.assertRaises(RuntimeError):guard(1)
 def test_corrupt(self):
  with self.assertRaises(OSError):decode(b'not a photo')
 def test_annotations(self):
  mapping={x['id']:'pothole' for x in read('notes.json')['categories'] if x['name']=='Pothole'}
  self.assertEqual(len(yolo(P('0125c08e.txt').read_text(),mapping)),2)
  with self.assertRaises(KeyError):yolo('13 .5 .5 .3 .2',mapping)
  with self.assertRaises(ValueError):box(.99,.5,.5,.2)
  with self.assertRaises(ValueError):box(.2,.5,float('nan'),.2)
  t=read('taco.json');self.assertEqual(coco(t,{x['id']:None for x in t['categories']}),{})
  m=json.loads(zipfile.ZipFile('train_json.zip').read('instances_train2014.json'))
  self.assertEqual(coco(m,{1:None}),{})
  for x in read('stage.json'):
   if x['boxes']:
    self.assertEqual(x['source'],'RDD2022');self.assertEqual(x['orientation'],1)
    for k,*b in x['boxes']:self.assertEqual(k,0);box(*b)
 def test_leak(self):
  r=next(x for x in read('screened.json') if x['split']=='train')
  other=dict(r,sha256='0'*64,perceptual_hash=format(int(r['perceptual_hash'],16)^((1<<64)-1),'016x'),annotation_status='human-verified',split='test')
  for x in ([r,r],[r,other],[dict(r,license='')],[dict(r,split='val')],[r,dict(other,perceptual_hash=r['perceptual_hash'])]):
   with self.assertRaises(ValueError):valid(x,set(),set())
 def test_reserved(self):
  reserved_ids,_,groups=reserved();orig=read(V/'pending17.json')
  self.assertEqual(len(orig),40)
  self.assertTrue(all(x['sha256'] in reserved_ids for x in orig))
  self.assertEqual(len(read(V/'hack/replay.json')['cases']),207)
  self.assertEqual(len(read(V/'screen17.json')),80)
  a=[json.loads(x) for x in P('dataset_manifest.jsonl').read_text(encoding='utf8').splitlines()]
  valid(a,reserved_ids,groups)
  with self.assertRaises(ValueError):valid([dict(a[0],sha256=orig[0]['sha256'])],reserved_ids,groups)
 def test_export(self):
  a=rows('dataset_manifest.csv');r=read('quality_audit.json')
  self.assertEqual(len(a),len(rows('licensing_manifest.csv')))
  self.assertEqual(len(a),r['accepted']+r['held'])
  self.assertEqual(len(list(P('classification').rglob('*.jpg'))),r['accepted'])
  self.assertEqual(len(list(P('yolo/images').rglob('*.jpg'))),r['yolo_images'])
  self.assertEqual(len(list(P('yolo/labels').rglob('*.txt'))),r['yolo_images'])
  for x in a:
   if x['split']!='hold':
    p=P('classification')/x['split']/x['category']/(x['sha256']+'.jpg')
    self.assertTrue(os.path.samefile(p,x['path']))
 def test_coverage(self):
  dist=read('category_distribution.json')
  self.assertEqual(set(dist),set(C));self.assertEqual(sum(TARGET.values()),3000)
  self.assertEqual(read('quality_audit.json')['met'],all(x['shortfall']==0 for x in dist.values()))
 def test_full_manifest(self):
  a=rows('dataset_manifest.csv')
  self.assertEqual(len(a),len({r['sha256'] for r in a}))
  self.assertEqual(len(a),len({r['export_sha256'] for r in a}))
  for x in a:
   self.assertTrue(x['license'] and x['attribution'] and x['event_id'] and len(x['perceptual_hash'])==16)
   self.assertTrue(x['source_url'].startswith('https://'))
   self.assertEqual(hashb(P(x['path']).read_bytes()),x['export_sha256'])
   if x['annotation_status']=='AI-provisional':self.assertEqual(x['split'],'hold')
 def test_coco_boxes(self):
  a=dict(images=[dict(id=1,width=20,height=30)],annotations=[dict(image_id=1,category_id=2,bbox=[5,0,10,30])])
  self.assertEqual(coco(a,{2:'water'})[1],[[3,.5,.5,.5,1.]])
  a['annotations'][0]['bbox'][0]=18
  with self.assertRaises(ValueError):coco(a,{2:'water'})
 def test_protected_dhash(self):
  _,hashes,_=reserved()
  for x in rows('dataset_manifest.csv'):
   h=int(x['perceptual_hash'],16)
   self.assertFalse(any((h^v).bit_count()<=8 for v in hashes))
 def test_held_out_review(self):
  from export import reviews
  x=read('screened.json')[0];h=x['sha256']
  with mock.patch('export.P.exists',return_value=True),mock.patch('export.read',return_value={h:dict(category='water',reviewer='A',event='Q',evidence='fixture')}):
   with self.assertRaises(ValueError):reviews([dict(x,split='train')],[])
   self.assertEqual(reviews([dict(x,split='hold')],[])[0]['split'],'train')
 def test_real_photo_orientation(self):
  b=io.BytesIO()
  from PIL import Image
  im=Image.new('RGB',(90,120));ex=Image.Exif();ex[274]=6
  im.save(b,'JPEG',exif=ex)
  fixed,o=decode(b.getvalue())
  self.assertEqual((fixed.size,o),((120,90),6))
 def test_data_counts(self):
  z=read('quality_audit.json')
  self.assertEqual(z['accepted_unique_photo_hashes'],z['accepted'])
  self.assertEqual(z['accepted']+z['held']+z['rejected'],z['staged'])
  self.assertEqual(z['publisher_accepted']+z['held_publisher'],z['status']['publisher'])
  self.assertGreater(z['free_bytes'],10*1024**3)
 def test_embedding_exclusions(self):
  refs=sorted(set(x['sha256'] for x in read(V/'hack/replay.json')['cases']+read(V/'screen17.json')))
  accepted=[x['sha256'] for x in rows('dataset_manifest.csv') if x['split']!='hold']
  products=[]
  for model in ('clip','mobile'):
   with np.load(P('features')/(model+'.npz')) as cache:lookup=dict(zip(cache['keys'],cache['vec']))
   vectors=np.stack([lookup[h] for h in refs+accepted])
   products.append(vectors[len(refs):]@vectors.T)
  c,m=products
  duplicate=((c>.951)&(m>.937))|(c>.986)|(m>.989)
  duplicate[np.arange(len(accepted)),np.arange(len(accepted))+len(refs)]=False
  self.assertFalse(duplicate.any())
 def test_negative_provenance(self):
  m={x['image_sha256']:x for x in rows(M/'rdd_manifest.csv') if x['split']=='train' and x['group_id']=='India'}
  with zipfile.ZipFile(A/'CivicLensAI_Fresh_Research_913/work/data/India.zip') as z:
   for r in rows('dataset_manifest.csv'):
    if r['source']!='RDD-negative':continue
    item=m[r['sha256']]
    b=z.read(item['annotation_member'])
    self.assertEqual(hashb(b),item['annotation_sha256'])
    self.assertFalse(ET.fromstring(b).findall('object'))
    if r['annotation_status']=='publisher-negative+visual':
     self.assertEqual(r['category'],'background')
     self.assertIn(r['split'],('train','hold'))
 def test_litter_scope(self):
  info=read('quality_audit.json')['auxiliary_litter'];root=P(info['root'])
  d=read('coco_train_val_test_distribution_file.json')
  allowed=set(d['train'])-set(d['val'])-set(d['test'])
  held={r['sha256'] for r in rows('dataset_manifest.csv') if r['split']=='hold' and r['source']=='UAVVaste'}
  aux=rows(root/'manifest.csv')
  self.assertEqual(held,{x['sha256'] for x in aux})
  for x in aux:
   self.assertIn(x['member'],allowed)
   b=(root/'labels/train'/(x['sha256']+'.txt')).read_text()
   self.assertEqual([[0,*coords]for k,*coords in yolo(b,{0:'garbage'})],json.loads(x['boxes']))
 def test_cache_ledger(self):
  r=read('quality_audit.json')
  self.assertGreaterEqual(r['all_cached_files'],r['distinct_cached_originals'])
  self.assertEqual(r['per_category_gap'],sum(k['shortfall'] for k in read('category_distribution.json').values()))
if __name__=='__main__':unittest.main(verbosity=2)
