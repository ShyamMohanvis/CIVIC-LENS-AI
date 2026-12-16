"""Freeze out-of-source screening rows before running the trial. No training or prompt selection."""
from photos24 import *
import zipfile,collections,numpy as np
def rows(p):
 return list(csv.DictReader(open(p,encoding='utf-8-sig')))
def content(r):
 p,*m=r['path'].split('::')
 if m:
  with zipfile.ZipFile(p) as z:
   assert z.getinfo(m[0]).file_size<40000000
   raw=z.read(m[0])
 else:raw=Path(p).read_bytes()
 assert hashlib.sha256(raw).hexdigest()==r['sha256']
 return raw
def dh(raw):
 im=ImageOps.exif_transpose(Image.open(io.BytesIO(raw))).convert('L').resize((9,8))
 a=np.asarray(im);return int.from_bytes(np.packbits(a[:,1:]>a[:,:-1]).tobytes(),'big')
def freeze():
 doc={r['obs_id']:r for r in rows('../../Multi913/release/03_REPRODUCIBILITY/documentary_benchmark/documentary_manifest_repaired.csv')}
 old=set()
 for f in ['extended24','accept24']:
  for row in json.load(open(f+'.json')):
   old.update(a['sha256'] for a in row['inputs'])
 old.update(r['sha256'] for r in data+rows('../classifier_v3/review.csv')+json.load(open('streetlight-results.json'))['browser'])
 prior=json.load(open('screen17.json'))
 old.update(x['sha256'] for x in prior)
 events=json.load(open('../product_qa/events.json'))
 old.update(hashlib.sha256(Path(r['path']).read_bytes()).hexdigest() for r in events if Path(r['path']).is_file())
 old.update(r['sha256'] for r in json.load(open('streetlight-results.json'))['browser'])
 refs=[dh((root.parent/'classifier_v6'/r['path']).read_bytes()) for r in data]
 for f in ['extended24','accept24']:
  refs.extend(dh(Path(a['path']).read_bytes()) for r in json.load(open(f+'.json')) for a in r['inputs'])
 refs.extend(dh(content(x)) for x in prior)
 count=collections.Counter();groups={x['group'] for x in prior}|{x['group'] for x in events};out=[]
 candidates=rows('../classifier_v2/normalized.csv')
 for r in sorted(candidates,key=lambda x:hashlib.sha256(('pendingReview'+x['sha256']).encode()).digest()):
  if r['split']!='test' or r['sha256'] in old or r['source'] not in ['IRDID','RDD2022','QR4Change','Wikimedia']:continue
  k=mapping.get(r['proposed_label'])
  group=r['group'];bucket=k;limit=6
  if r['source']=='Wikimedia':
   d=doc[r['id']]
   group=d['repaired_incident_group']
   if not k:
    bucket=d['audit_subgroup']
    if bucket not in ['verified_negative_neg_streetlight_intact','verified_negative_neg_puddle_wet_road','verified_negative_neg_fountain','verified_negative_neg_intact_pipes','verified_negative_neg_drainage']:continue
    limit=2
  elif not k:continue
  elif r['source']=='RDD2022':group=r['id'].split('_')[0]+str(int(r['id'].split('_')[-1])//100)
  elif r['source']=='IRDID':
   if k=='pothole':continue
   group=r['id']
  if count[bucket]>=limit or group in groups:continue
  raw=content(r);h=dh(raw)
  distance=min((h^y).bit_count() for y in refs)
  if distance<=8:continue
  refs.append(h);old.add(r['sha256']);groups.add(group);count[bucket]+=1
  out.append(dict(id=r['id'],source=r['source'],expected=k,group=group,nearest=distance,sha256=r['sha256'],path=r['path'],license=r['license'],url=r['url'],notes=r['notes'],stratum=bucket))
 p=Path('pending17.json')
 with p.open('x') as f:json.dump(out,f,indent=2)
 print(count,len(out),hashlib.sha256(p.read_bytes()).hexdigest())
if __name__=='__main__':freeze()
