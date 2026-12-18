from acquire import *
import csv,io,zipfile,collections,math,sys
from PIL import Image,ImageOps
import numpy as np
from xml.etree import ElementTree as ET
M=V.parent/'classifier_v2/manifests'
A=V.parent.parent
C=['pothole','garbage','electricity','water','open_manhole','infrastructure','background']
def rows(path):
 with open(path,encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def read(p):return json.loads(P(p).read_bytes())
def hashb(b):return hashlib.sha256(b).hexdigest()
def decode(b):
 with Image.open(io.BytesIO(b)) as im:
  if min(im.size)<80 or im.width*im.height>36000000 or getattr(im,'n_frames',1)!=1:raise ValueError('size or animated')
  orientation=im.getexif().get(274,1)
  return ImageOps.exif_transpose(im).convert('RGB'),orientation
def dh(im):
 a=np.asarray(im.convert('L').resize((9,8)))
 return np.packbits(a[:,1:]>a[:,:-1]).tobytes().hex()
def box(x,y,w,h):
 if not all(math.isfinite(v) and 0<=v<=1 for v in (x,y,w,h)) or min(w,h)<=0 or x-w/2< -1e-6 or y-h/2< -1e-6 or x+w/2>1.000001 or y+h/2>1.000001:raise ValueError('invalid box')
 return [x,y,w,h]
def yolo(text,mapping):
 out=[]
 for line in text.splitlines():
  if not line.strip():continue
  k,*b=line.split();k=mapping[int(k)]
  if k is not None:out.append([C.index(k),*box(*map(float,b))])
 return out
def coco(obj,mapping):
 sizes={i['id']:(i['width'],i['height']) for i in obj['images']};out=collections.defaultdict(list)
 for a in obj['annotations']:
  w,h=sizes[a['image_id']];x,y,b,c=a['bbox'];k=mapping[a['category_id']]
  if k is not None:out[a['image_id']].append([C.index(k),*box((x+b/2)/w,(y+c/2)/h,b/w,c/h)])
 return out
def voc(raw,size):
 root=ET.fromstring(raw);w,h=size
 if (int(root.findtext('size/width')),int(root.findtext('size/height')))!=size:raise ValueError('annotation dimensions')
 out=[]
 for o in root.findall('object'):
  if o.findtext('name')!='D40':continue
  x,y,a,b=[float(o.findtext('bndbox/'+k)) for k in ['xmin','ymin','xmax','ymax']]
  out.append([0,*box((x+a)/(2*w),(y+b)/(2*h),(a-x)/w,(b-y)/h)])
 if not out:raise ValueError('no D40')
 return out
def reserved():
 norm=rows(M.parent/'normalized.csv')
 reserved=[r for r in norm if r['split'] in ('test','val')]
 for f in ['screen17','pending17','publisher_cases','fresh_road','hack/photos']:
  reserved.extend(read(V/(f+'.json')))
 reserved+=read(V/'hack/replay.json')['cases']
 for f in ['extended24','accept24']:
  reserved.extend(z for r in read(V/(f+'.json')) for z in r['inputs'])
 reserved.extend(r for r in read(V/'supervised_expanded.json') if r['split']!='train')
 reserved.extend(r for r in rows(M/'manhole_manifest.csv') if r['split']!='train')
 for f in ['classifier_v3/review.csv','product_qa/provenance.csv']:
  reserved.extend(r for r in rows(V.parent/f) if r.get('split') in ('val','test') or r.get('pool')=='test_pool')

 for r in read(V.parent/'product_qa/events.json'):
  if P(r['path']).is_file():reserved.append(dict(sha256=hashb(P(r['path']).read_bytes()),group=r['group']))
 ids={r['sha256'] for r in reserved}
 hashes={int(r['dhash'],16) for r in norm if r['sha256'] in ids and r['dhash']}
 groups={r.get('group') or r.get('event') for r in reserved}
 for r in rows(M/'manhole_manifest.csv'):
  if r['split']!='train':hashes.add(int(r['dhash']))
 for r in rows(V.parent/'classifier_v6/split.csv'):
  hashes.add(int(r['dhash'],16))
 for f in ['extended24','accept24']:
  for row in read(V/(f+'.json')):
   for r in row['inputs']:hashes.add(int(dh(decode((V/r['path']).read_bytes())[0]),16))
 for r in rows(A/'Multi913/release/03_REPRODUCIBILITY/documentary_benchmark/documentary_manifest_repaired.csv'):
  if r['sha256'] in ids:groups.add(r['repaired_incident_group'])
 for f in ['../classifier_v6/split.csv','../classifier_v3/additional.csv','../classifier_v4/new.csv','../classifier_v5/new.csv','../classifier_v6/new.csv','../product_qa/provenance.csv','last.csv','new24.csv','hack/new.csv']:
  for r in rows(V/f):
   if r['sha256'] in ids and '/photos/' in r.get('source',''):groups.add('flickr:'+r['source'].rstrip('/').split('/')[-2])
 return ids,hashes,groups
def origin(source,lic,who,k,group,sha,tag,method):
 return dict(source_url=source,license=lic,attribution=who,category=k,event_id=group,sha256=sha,source=tag,annotation_status=method,perceptual_hash='',split='hold',boxes=[])
def sources():
 root=A/'CivicLensAI_Fresh_Research_913/work'
 with zipfile.ZipFile(root/'data/India.zip') as z:
  for r in rows(M/'rdd_manifest.csv'):
   if r['group_id']!='India' or r['split']!='train' or r['class_label']!='D40_present':continue
   x=origin(r['source'],'CC BY 4.0','Deeksha Arya et al. RDD2022','pothole','India-drive',r['image_sha256'],'RDD2022','publisher')
   x['member']=r['annotation_member']
   xml=z.read(r['annotation_member'])
   assert hashb(xml)==r['annotation_sha256']
   yield x,lambda:z.read(r['image_member']),xml
  previous={r['image_id'] for r in rows(M/'rdd_manifest.csv')}
  for member in z.namelist():
   if not member.startswith('India/train/annotations/xmls/') or not member.endswith('.xml') or P(member).stem in previous:continue
   xml=z.read(member)
   if b'D40' not in xml:continue
   photo='India/train/images/'+P(member).stem+'.jpg'
   if photo not in z.NameToInfo:continue
   raw=z.read(photo)
   x=origin('https://doi.org/10.6084/m9.figshare.21431547.v1','CC BY 4.0','Deeksha Arya et al. RDD2022','pothole','India-drive',hashb(raw),'RDD2022','publisher')
   x['member']=member
   yield x,lambda:raw,xml
  for r in read('road_negative.json'):
   member=r['annotation_member'];b=z.read(member)
   if r['split']!='train' or hashb(b)!=r['annotation_sha256'] or ET.fromstring(b).findall('object'):raise ValueError('road negative annotation')
   x=origin(r['source'],'CC BY 4.0','Deeksha Arya et al. RDD2022','background','India-drive',r['image_sha256'],'RDD-negative','publisher-negative+visual')
   x['member']=member
   yield x,lambda:z.read(r['image_member']),None
 with zipfile.ZipFile(root/'closure/qr4change_garbage.zip') as z:
  for r in rows(M/'qr4change_manifest.csv'):
   if r['split']!='train':continue
   pos=r['label']=='1'
   x=origin(r['source'],'CC BY 4.0','Yash Maske et al. QR4Change','garbage' if pos else '', 'QR4Change-unresolved',r['image_sha256'],'QR4Change','publisher' if pos else 'AI-provisional')
   x['member']=r['member']
   yield x,lambda:z.read(r['member']),None
 doc=rows(A/'Multi913/release/03_REPRODUCIBILITY/documentary_benchmark/documentary_manifest_repaired.csv')
 for r in doc:
  if r['repaired_split']!='dev' or not r['photographer'] or not r['license'].startswith(('CC BY','CC0','Public domain')) or not r['url']:continue
  k={'confirmed_visible_physical_damage':'electricity','confirmed_visible_active_water_escape':'water'}.get(r['audit_subgroup'],'')
  if not k and not r['audit_subgroup'].startswith('verified_negative'):continue
  x=origin(r['url'],r['license'],r['photographer'],k,r['repaired_incident_group'],r['sha256'],'Commons','AI-provisional')
  yield x,lambda:P(r['local_path']).read_bytes(),None
 for r in read('7zzcmv2wz7.meta')['files']:
  h=r['content_details']['sha256_hash'];p=P('chambers')/h
  if not p.is_file() or not r['filename'].startswith(('Uncovered_','Good_')):continue
  pos=r['filename'].startswith('Uncovered_')
  x=origin('https://doi.org/10.17632/7zzcmv2wz7.1','CC BY 4.0','Md Mijanur Rahman et al.','open_manhole' if pos else '','Bangladesh-unresolved',h,'Rahman','publisher' if pos else 'AI-provisional')
  yield x,p.read_bytes,None
 for r in read(V/'supervised_expanded.json'):
  if r['split']=='train' and r['source'].startswith('https://www.flickr.com/') and r['license'].startswith('https://creativecommons.org/'):
   x=origin(r['source'],r['license'],r['author'],r['label'],r['event'],r['sha256'],'Flickr','AI-provisional')
   yield x,(V/r['path']).read_bytes,None
 for p in sorted(P('downloads').glob('*.json')):
  r=read(p)
  x=origin(r['source'],r['license'],r['creator'],'','flickr:'+r['source'].split('/')[-2],r['sha256'],'Openverse','AI-provisional')
  yield x,P(r['path']).read_bytes,None
 for r in read('sd_verified.json'):
  p=P(r['path']);k='infrastructure' if r['kind']=='Cracked' else 'background'
  x=origin('https://digitalcommons.usu.edu/all_datasets/48/','CC BY 4.0','Maguire, Dorafshan and Thomas, SDNET2018',k,'SDNET2018:'+r['event'],r['sha256'],'SDNET2018','publisher')
  x.update(member=str(p),scope='concrete texture patch only, one per parent frame')
  yield x,p.read_bytes,None
 for p in sorted(P('objects').glob('*.json')):
  r=read(p)
  x=origin(r['OriginalLandingURL'],r['License'],r['Author'],'','flickr:'+r['OriginalLandingURL'].split('/')[-2],r['sha256'],'OpenImages','AI-provisional')
  x.update(object_id=r['ImageID'],image_label=r['cls'])
  yield x,P(r['path']).read_bytes,None
 for meta in sorted(P('footpaths').glob('*.json')):
  r=read(meta);p=P(r['path'])
  x=origin('https://doi.org/10.5281/zenodo.17154852','CC BY 4.0','Priti Chakurkar','infrastructure','India-footpaths-unresolved',r['original_sha'],'Footpaths','publisher')
  x.update(severity=r['severity'],derivative=r['sha256'],member=r['member'])
  yield x,p.read_bytes,None
 # Detection-only annotations, never infer complaint severity from counts.
 splits=read('coco_train_val_test_distribution_file.json')
 allowed=set(splits['train'])-set(splits['val'])-set(splits['test'])
 for f in sorted(P('litter').glob('*.json')):
  r=read(f)
  if r['file_name'] not in allowed:raise ValueError('publisher holdout')
  x=origin('https://doi.org/10.5281/zenodo.8214061','CC BY 4.0','Marek Kraft et al. UAVVaste','uncertain','UAVVaste:train',r['sha256'],'UAVVaste','publisher')
  x.update(derivative=r['derivative'],member=r['file_name'],litter_boxes=r['boxes'])
  yield x,P(r['path']).read_bytes,None
 for r in read('broken_selected.json'):
  x=origin('https://doi.org/10.17632/7zzcmv2wz7.1','CC BY 4.0','Md Mijanur Rahman et al.','open_manhole','Bangladesh-unresolved',r['sha256'],'Rahman','publisher')
  x.update(member=r['member'],scope='broken cover with visible opening, visually screened')
  yield x,P(r['path']).read_bytes,None
 for r in read('hatch_selected.json'):
  x=origin('https://universe.roboflow.com/school-kvcpg/manholes-16igm/dataset/1','CC BY 4.0','school-kvcpg Manholes v1, via deeppratap/manhole-detection','open_manhole','manholes-v1',r['sha256'],'Hatch','publisher')
  x.update(member=r['member'],object_regions=r['boxes'])
  yield x,P(r['path']).read_bytes,None
 for r in read('structure_selected.json'):
  x=origin('https://doi.org/10.17632/9t3y6hhddk.1','CC BY 4.0','Rakesh Raushan et al.','infrastructure','concrete-unresolved',r['sha256'],'Structure','publisher')
  x.update(member=r['member'],xml=r['xml'],xml_digest=r['sha_xml'],object_regions=[[5,*box(*v[1:])]for v in r['rects'] if v[0]=='damage'],scope='concrete structural damage detail')
  yield x,P(r['path']).read_bytes,None
 for r in read('taco_selected.json'):
  x=origin(r['source'],r['license'],r['creator'],'garbage','flickr:'+r['source'].split('/')[-2],r['sha256'],'TACO','publisher')
  x.update(member=r['member'],scope='visible accumulation visually checked against TACO litter objects',litter_coco=r['rects'])
  yield x,P(r['path']).read_bytes,None
def stage():
 guard();ids,hashes,groups=reserved();conflicts=read('conflicts.json');print('protected',len(ids),flush=True)
 P('images').mkdir(exist_ok=True)
 cache={r['sha256']:r for r in read('stage.json')} if P('stage.json').exists() else {}
 seen=set();ok=[];reject=[]
 for x,get,xml in sources():
  h=x['sha256'];p=P('images')/(h+'.jpg')
  try:
   if h in conflicts:raise ValueError('inconsistent publisher labels')
   if h in ids or x['event_id'] in groups:raise ValueError('reserved')
   if h in seen:raise ValueError('duplicate')
   if h in cache and p.is_file() and hashb(p.read_bytes())==cache[h]['export_sha256']:
    x={**cache[h],**{k:x[k] for k in ('member','object_id','image_label') if k in x}}
    if any((int(x['perceptual_hash'],16)^j).bit_count()<=8 for j in hashes):raise ValueError('near protected')
    seen.add(h);ok.append(x);continue
   raw=get()
   if hashb(raw)!=x.get('derivative',h):raise ValueError('checksum')
   im,o=decode(raw);x['perceptual_hash']=dh(im);x['orientation']=o
   if any((int(x['perceptual_hash'],16)^j).bit_count()<=8 for j in hashes):raise ValueError('near protected')
   if xml:
    if o!=1:raise ValueError('orientation')
    x['boxes']=voc(xml,im.size)
   if not p.exists() or (h in cache and hashb(p.read_bytes())!=cache[h]['export_sha256']):
    guard();im.thumbnail((1280,1280),Image.Resampling.LANCZOS)
    tmp=p.with_suffix('.tmp');im.save(tmp,format='JPEG',quality=94,exif=b'');tmp.replace(p)
   x.update(path=str(p),export_sha256=hashb(p.read_bytes()))
   seen.add(h);ok.append(x)
  except (ValueError,FileNotFoundError,OSError,ET.ParseError) as e:reject.append(dict(x,reason=str(e),annotation_status='rejected'))
  if (len(ok)+len(reject))%300==0:print(len(ok),len(reject),flush=True)
 save('stage.json',ok);save('reject.json',reject);print(collections.Counter(x['source'] for x in ok),collections.Counter(x['reason'] for x in reject))
if __name__=='__main__':stage()
