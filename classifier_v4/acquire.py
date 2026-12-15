import requests,json,sys,concurrent.futures,urllib.parse
sys.path.insert(0,'../classifier_v2')
from kit import *
from balance import dhash
from PIL import ImageDraw
P=pathlib.Path;P('photos').mkdir(exist_ok=True)
old={r['sha256'] for r in rows('../classifier_v2/normalized.csv')}
def fetch(x):
 try:
  if x['license'] not in ['by','cc0'] or not x['creator'] or not x['url'].startswith('https://'):return
  if shutil.disk_usage('.').free<11500000000:raise RuntimeError('reserve')
  with requests.get(x['url'],stream=True,timeout=9) as r:
   r.raise_for_status();b=r.raw.read(15000001)
  if len(b)>15000000 or digest(b) in old:return
  im=decode(b);h=digest(b);p=P('photos')/h;p.write_bytes(b)
  return dict(path=str(p),sha256=h,title=x['title'],source=x['foreign_landing_url'],creator=x['creator'],license=x['license_url'],url=x['url'],dhash=format(dhash(im),'016x'))
 except Exception:return
out=[]
old.update(r['sha256'] for r in rows('../classifier_v3/additional.csv'))
for i,term in enumerate(['illegal dumping garbage','garbage pile street','potholes asphalt','open sewer manhole','broken streetlamp','burst water main street','collapsed brick wall','street garbage dump','water main break spray','damaged lamp post','uncovered sewer','road pothole','damaged sidewalk','trash pile','pothole asphalt','fallen street lamp','pavement collapsed','broken pipe water street'],1):
 f=P('commons%d.json'%i)
 if not f.exists():
  try:
   r=requests.get('https://api.openverse.org/v1/images/',params=dict(q=term,license='by,cc0'),timeout=18);r.raise_for_status();f.write_bytes(r.content)
  except Exception as e:print(i,str(e)[:65],flush=True);continue
 with concurrent.futures.ThreadPoolExecutor(5) as e:
  for x in e.map(fetch,json.loads(f.read_bytes())['results']):
   if x and x['sha256'] not in old:out.append(x);old.add(x['sha256'])
 if out:write('new.csv',out)
 print(i,len(out),flush=True)
for start in range(0,len(out),48):
 canvas=Image.new('RGB',(960,780));d=ImageDraw.Draw(canvas)
 for i,r in enumerate(out[start:start+48]):
  im=decode(read_ref(r['path']));im.thumbnail((119,113));x=i%8*120;y=i//8*130;canvas.paste(im,(x,y));d.text((x,y+113),str(start+i),fill='white')
 canvas.save(f'new{start}.jpg')
