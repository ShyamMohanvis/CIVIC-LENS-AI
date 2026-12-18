from get_community import *
from visual import sheet
def run(k):
 u=Partial(k,**read(k+'_source.json'));z=zipfile.ZipFile(u)
 yaml=u.member(z.getinfo('data.yaml')).decode()
 assert "['manhole', 'open-manhole']" in yaml and 'CC BY 4.0' in yaml or "['井盖关闭', '井盖打开']" in yaml and read('audit_cubeai.json')['licenseName'].startswith('CC0')
 def batch(folder,jobs):
  a=[i for i in z.infolist()if i.filename.startswith('train/'+folder+'/')and i.filename.split('/')[-1].split('.')[0] in jobs]
  a.sort(key=lambda i:i.header_offset)
  groups=[]
  for i in a:
   if not groups or i.header_offset-groups[-1][-1].header_offset-groups[-1][-1].compress_size>30000:groups.append([])
   groups[-1].append(i)
  def get(g):
   lo=g[0].header_offset;hi=min(u.N,g[-1].header_offset+g[-1].compress_size+512)
   b=span(u,lo,hi)
   return [(i.filename,unpack(b,i,lo))for i in g]
  with cf.ThreadPoolExecutor(3)as ex:return dict(itertools.chain.from_iterable(ex.map(get,groups)))
 labels=batch('labels',{P(i).name.split('.')[0]for i in z.namelist()})
 jobs={}
 for name,b in labels.items():
  try:boxes=yolo(b.decode(),{0:None,1:'open_manhole'})
  except Exception:continue
  if boxes and len(boxes)==len(b.decode().strip().splitlines()):jobs[P(name).stem]=boxes
 print(k,len(jobs),flush=True);photos=batch('images',{s.split('.')[0]for s in jobs})
 out=[];P(k).mkdir(exist_ok=True)
 for name,b in photos.items():
  if P(name).stem not in jobs:continue
  try:im,o=decode(b)
  except Exception:continue
  if o!=1:continue
  h=hashb(b);p=P(k)/(h+'.jpg');p.write_bytes(b)
  out.append(dict(path=str(p),sha256=h,member=name,boxes=jobs[P(name).stem],dataset=k))
 sheet(out,k+'positive');print(k,len(out))
for k in ('deeppratap','cubeai'):run(k)
