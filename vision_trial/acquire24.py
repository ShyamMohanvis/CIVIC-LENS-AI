import time
import requests,json,sys,concurrent.futures,urllib.parse
sys.path.insert(0,'../classifier_v2')
from kit import *
from balance import dhash
from PIL import ImageDraw
P=pathlib.Path;P('photos').mkdir(exist_ok=True)
old={r['sha256'] for r in rows('../classifier_v2/normalized.csv')}
def fetch(x):
 try:
  if not x['foreign_landing_url'].startswith('https://www.flickr.com/photos/') or not urllib.parse.urlsplit(x['url']).hostname.endswith('.staticflickr.com') or x['license'] not in ['by','cc0'] or not x['creator'] or not x['url'].startswith('https://'):return
  if shutil.disk_usage('.').free<11400000000:raise RuntimeError('reserve')
  with requests.get(x['url'],stream=True,allow_redirects=False,timeout=7) as r:
   r.raise_for_status();b=r.raw.read(3000001)
  if len(b)>3000000 or digest(b) in old:return
  im=decode(b);h=digest(b);p=P('photos')/h;p.write_bytes(b)
  return dict(path=str(p),sha256=h,title=x['title'],source=x['foreign_landing_url'],creator=x['creator'],license=x['license_url'],url=x['url'],dhash=format(dhash(im),'016x'))
 except Exception:return
out=[]
old.update(r['sha256'] for r in rows('../classifier_v3/additional.csv'))
old.update(r['sha256'] for r in rows('../classifier_v4/new.csv'))
old.update(r['sha256'] for r in rows('../classifier_v5/new.csv'))
old.update(r['sha256'] for r in rows('../classifier_v6/new.csv'))
old.update(r['sha256'] for r in rows('../product_qa/new.csv'))
old.update(r['sha256'] for r in rows('../product_qa/more.csv'))
old.update(r['sha256'] for r in rows('../product_qa/last.csv'))
old.update(r['sha256'] for r in rows('last.csv'))
terms=['broken steps','damaged stairs','collapsed wall','asphalt patch','empty trash can','leaking pipe','street puddle','damaged streetlamp','broken street light','broken staircase','streetlight hanging','trash overflowing','street lamp damage','utility pole','lamp dangling','concrete stairs cracked','empty bin','patch asphalt road']
for i,term in enumerate(terms,1):
 f=P('search%d.json'%i)
 if not f.exists():
  try:
   time.sleep(1.5)
   r=requests.get('https://api.openverse.org/v1/images/',params=dict(q=term,license='by,cc0'),timeout=9);r.raise_for_status();f.write_bytes(r.content)
  except Exception as e:print(i,str(e)[:65],flush=True);continue
 with concurrent.futures.ThreadPoolExecutor(5) as e:
  for x in e.map(fetch,json.loads(f.read_bytes())['results'][:12]):
   if x and x['sha256'] not in old:out.append(x);old.add(x['sha256'])
 if out:write('new24.csv',out)
 print(i,term,len(out),flush=True)
P('new24-done').touch()
for start in range(0,len(out),48):
 canvas=Image.new('RGB',(960,780));d=ImageDraw.Draw(canvas)
 for i,r in enumerate(out[start:start+48]):
  im=decode(read_ref(r['path']));im.thumbnail((119,113));x=i%8*120;y=i//8*130;canvas.paste(im,(x,y));d.text((x,y+113),str(start+i),fill='white')
 canvas.save(f'new24{start}.jpg')
