"""Build review sheets from local assets. No model scores used for sampling."""
import csv
from roadset import read, data, content, dh, mapping, boxes
from pathlib import Path
from PIL import Image, ImageOps, ImageDraw
from collections import Counter
import io, re, json, zipfile, hashlib, random
D=Path('supervised')
def rows(p):
 with open(p,encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def archive():
 for r in data:
  yield dict(r,path=str(Path('../classifier_v6')/r['path']))
 pool=read('pool')
 fresh=rows('last.csv')
 for r in read('streetlight-results')['browser']:
  n=r.get('index')
  path='original.jpg' if n is None else pool[n][0] if r['kind']=='archive' else fresh[n]['path']
  yield dict(r,path=path)
def decode(raw):
 return ImageOps.exif_transpose(Image.open(io.BytesIO(raw))).convert('RGB')
def build(initial=None):
 first=initial is None
 norm=rows('../classifier_v2/normalized.csv')
 doc={r['obs_id']:r for r in rows('../../Multi913/release/03_REPRODUCIBILITY/documentary_benchmark/documentary_manifest_repaired.csv')}
 lookup={r['sha256']:r for r in norm}
 rdd={r['image_sha256']:r for r in rows('../classifier_v2/manifests/rdd_manifest.csv')}
 used=list(archive())
 if first:used.extend(rows("../classifier_v3/review.csv"))
 for f in ('extended24','accept24'):
  used.extend(a for r in read(f) for a in r['inputs'])
 for f in ('pending17','screen17','publisher_cases','fresh_road'):
  used.extend(lookup.get(r['sha256'],r) for r in read(f))
 source=['../classifier_v3/additional','../classifier_v4/new','../classifier_v5/new','../classifier_v6/new','../product_qa/provenance','last','new24']
 extra=[]
 for f in source:
  for r in rows(f+'.csv'):
   r=dict(r,path=str(Path(f).parent/r['path']))
   if r.get('pool')=='test_pool':used.append(r)
   elif r.get('rights_check','matched')=='matched' and 'creativecommons.org' in r['license']:extra.append(r)
 reserved={r['sha256']:r for r in used}
 excluded={doc[r['id']]['repaired_incident_group'] for r in used if r.get('id') in doc}
 refs=[]
 for h,r in reserved.items():
  if h in lookup and lookup[h]['dhash']:refs.append(int(lookup[h]['dhash'],16))
  else:refs.append(dh(content(r)))
 for r in norm:
  if r['split']=='test':
   reserved[r['sha256']]=r
   if r['dhash']:refs.append(int(r['dhash'],16))
   if r['id'] in doc:excluded.add(doc[r['id']]['repaired_incident_group'])
 print('protected',len(reserved),len(refs),flush=True)
 rng=random.Random(913)
 rng.shuffle(norm);rng.shuffle(extra)
 pool=[] if first else initial;events={r['event'] for r in pool};counter=Counter()
 refs.extend(int(r['dh'],16) for r in pool)
 reserved.update({r['sha256']:r for r in pool})
 def add(r,bucket,event,author,title):
  if r['sha256'] in reserved or event in events:return
  if r.get('dhash') and any((int(r['dhash'],16)^x).bit_count()<=8 for x in refs):return
  raw=content(r);h=dh(raw)
  if any((h^x).bit_count()<=8 for x in refs):return
  refs.append(h);events.add(event);counter[bucket]+=1
  x=dict(sha256=r['sha256'],path=r['path'],source=r['source'],url=r['url'],license=r['license'],event=event,author=author,title=title,dh=hex(h),bucket=bucket,id=r.get('id',''))
  if bucket=='rdd':
   with zipfile.ZipFile('../../CivicLensAI_Fresh_Research_913/work/data/India.zip') as z:x['boxes']=boxes(z,rdd[r['sha256']])
  pool.append(x)
 for r in norm:
  if r['source']!='Wikimedia' or r['split']=='test':continue
  d=doc[r['id']];event=d['repaired_incident_group']
  if event in excluded or d['repaired_split']=='test':continue
  b=mapping.get(r['proposed_label']) or d['audit_subgroup']
  if (counter[b]<12 if first else b in ('water','electricity')):add(r,b,event,d['photographer'],d['title'])
 for r in extra:
  if re.search('lamp|light|pole|pipe|water|leak|burst|main break|hydrant|wall|stair|step|collaps|broken|damage|manhole|crumbl|fallen|down|destroy|sinkhole|sign|cover|drain|puddle|ruin|pavement|sidewalk' if first else 'streetlight down|lamp|pole|pipe|leak|burst|main break|hydrant|stair|step|manhole|pothole',r['title'],re.I):
   add(r,'flickr','flickr:'+r['source'].split('/')[-2 if first else -1],r['creator'],r['title'])
 for r in norm:
  if r['status'] not in (('pending',) if first else ('pending','near-review')) or r['split']=='test':continue
  b=mapping.get(r['proposed_label'])
  if r['source']=='RDD2022' and b and r['id'].startswith('rdd:India'):
   if first:
    if counter['rdd']<26:add(r,'rdd','India:'+str(int(r['id'].split('_')[-1])//130),'',r['id'])
    continue
   if counter['rdd']>=24:continue
   with zipfile.ZipFile('../../CivicLensAI_Fresh_Research_913/work/data/India.zip') as z:
    if max((c-a)*(d-b) for a,b,c,d in boxes(z,rdd[r['sha256']]))<6500:continue
   add(r,'rdd','India:'+str(int(r['id'].split('_')[-1])//130),'',r['id'])
  elif r['source'] in ('IRDID','QR4Change') and b and (first or b in ('open_manhole','pothole')) and counter[b]<{'pothole':24,'garbage':36,'infrastructure':26,'open_manhole':52}[b]:
   add(r,b,r['source']+':'+Path(r['member']).stem,'',r['member'])
 print(counter,len(pool),flush=True)
 if first:return pool
 payload=json.dumps(pool,indent=1).replace('\n','\r\n').encode()
 if hashlib.sha256(payload).hexdigest()!='48573e63fc0023aab583ead408b69935faecce263a54419691a7def624e24672':
  raise ValueError('review order changed, do not reuse prior indices')
 (D/'pool.json').write_bytes(payload)
 for start in range(0,len(pool),72):
  sheet=Image.new('RGB',(1120,9*122),'white');draw=ImageDraw.Draw(sheet)
  for i,r in enumerate(pool[start:start+72]):
   im=decode(content(r))
   if r.get('boxes'):
    a,b,c,d=max(r['boxes'],key=lambda z:(z[2]-z[0])*(z[3]-z[1]))
    side=max(112,2*max(c-a,d-b))
    im=im.crop((max(0,(a+c-side)//2),max(0,(b+d-side)//2),min(im.width,(a+c+side)//2),min(im.height,(b+d+side)//2)))
   im.thumbnail((139,106))
   x=i%8*140;y=i//8*122
   sheet.paste(im,(x,y));draw.text((x,y+105),str(i+start),fill='black')
  sheet.save(D/f'sheet{start//72}.jpg',quality=92)
if __name__=='__main__':build(build())
