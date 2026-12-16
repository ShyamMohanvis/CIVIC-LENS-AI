from screen17 import *
from xml.etree import ElementTree as ET
archive=Path('../../CivicLensAI_Fresh_Research_913/work/data/Czech.zip')
def read(n):return json.loads(Path(n+'.json').read_text())
def records():
 return {'rdd:'+r['image_id']:r for r in rows('../classifier_v2/manifests/rdd_manifest.csv') if r['image_id'].startswith('Czech_')}
def boxes(z,r):
 raw=z.read(r['annotation_member'])
 assert hashlib.sha256(raw).hexdigest()==r['annotation_sha256']
 tree=ET.fromstring(raw)
 out=[]
 for item in tree.findall('object'):
  if item.findtext('name')=='D40':
   out.append([int(float(item.findtext('bndbox/'+k))) for k in ('xmin','ymin','xmax','ymax')])
 assert len(out)==int(r['d40_boxes'])
 return out
def sample():
 old=read('screen17')+read('pending17')
 refs=[dh(content(x)) for x in old]
 used={x['sha256'] for x in old}|{r['sha256'] for r in rows('../classifier_v3/review.csv')}
 seq=[int(r['id'].split('_')[-1]) for r in old if r['id'].startswith('rdd:Czech')]
 out=[];counts=[0,0]
 with zipfile.ZipFile(archive) as z:
  for n,r in sorted(records().items(),key=lambda e:hashlib.sha256(('roadtest:'+e[0]).encode()).digest()):
   idx=int(n.split('_')[-1]);k=int(int(r['d40_boxes'])>0)
   if counts[k]>=25 or r['image_sha256'] in used or min(abs(idx-i) for i in seq)<12:continue
   raw=z.read(r['image_member'])
   assert hashlib.sha256(raw).hexdigest()==r['image_sha256']
   h=dh(raw)
   if min((h^x).bit_count() for x in refs)<=8:continue
   seq.append(idx);refs.append(h);counts[k]+=1
   out.append(dict(id=n,sha256=r['image_sha256'],boxes=boxes(z,r)))
   if min(counts)==25:break
 print(counts)
 with open('fresh_road.json','x') as f:json.dump(out,f,indent=2)
def fresh():
 rec=records()
 with zipfile.ZipFile(archive) as z:
  for r in read('fresh_road'):
   raw=z.read(rec[r['id']]['image_member'])
   assert hashlib.sha256(raw).hexdigest()==r['sha256']
   yield r['id'],raw
def iou(a,b):
 x,y,u,v=a;l,t,r,s=b
 inter=max(0,min(u,r)-max(x,l))*max(0,min(v,s)-max(y,t))
 return inter/max(1,(u-x)*(v-y)+(r-l)*(s-t)-inter)
def measure(results,truth):
 hits=proposals=matched=n=agnostic=0
 for name,gt in truth.items():
  preds=results[name]['boxes']
  if not gt:continue
  n+=len(gt)
  cand=[q[2:] for q in preds if q[0] in ['D40','pothole']]
  for box in gt:
   best=max([iou(box,p) for p in cand]+[0])
   hits+=int(best>=.5);proposals+=int(best>=.25)
   agnostic+=int(any(iou(box,q[2:])>=.5 for q in preds))
  matched+=bool(cand)
 return dict(gt=n,hits50=hits,hits25=proposals,anyclass50=agnostic,frames_with_proposal=matched)
if __name__=='__main__':
 sample()
