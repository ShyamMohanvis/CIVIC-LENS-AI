import requests,json,sys,concurrent.futures,urllib.parse
sys.path.insert(0,'../../classifier_v2')
from kit import *
from balance import dhash
from PIL import ImageDraw
P=pathlib.Path;P('photos').mkdir(exist_ok=True)
old={r['sha256'] for r in rows('../../classifier_v2/normalized.csv')}
def fetch(x):
 try:
  if not x['foreign_landing_url'].startswith('https://www.flickr.com/photos/') or not urllib.parse.urlsplit(x['url']).hostname.endswith('.staticflickr.com') or x['license'] not in ['by','cc0'] or not x['creator'] or not x['url'].startswith('https://'):return
  if shutil.disk_usage('.').free<11500000000:raise RuntimeError('reserve')
  with requests.get(x['url'],stream=True,allow_redirects=False,timeout=7) as r:
   r.raise_for_status();b=r.raw.read(15000001)
  if len(b)>15000000 or digest(b) in old:return
  im=decode(b);h=digest(b);p=P('photos')/h;p.write_bytes(b)
  return dict(path=str(p),sha256=h,title=x['title'],source=x['foreign_landing_url'],creator=x['creator'],license=x['license_url'],url=x['url'],dhash=format(dhash(im),'016x'))
 except Exception:return
out=[]
old.update(r['sha256'] for r in rows('../../classifier_v3/additional.csv'))
old.update(r['sha256'] for r in rows('../../classifier_v4/new.csv'))
old.update(r['sha256'] for r in rows('../../classifier_v5/new.csv'))
old.update(r['sha256'] for r in rows('../../classifier_v6/new.csv'))
old.update(r['sha256'] for r in rows('../../product_qa/provenance.csv'))
terms=['fallen street lamp','damaged streetlighting','broken lamp post','streetlight down storm','uncovered manhole','open manhole road','broken sewer cover','missing manhole lid','burst water pipe','leaking fire hydrant','water pipe rupture','leaking water main street','collapsed pavement','broken public staircase','collapsed brick wall','damaged pedestrian bridge','street lamp intact','closed manhole','road repair patch','empty wheelie bin','electricity poles','wet pavement','water puddle street','damaged streetlights storm','fallen streetlight pole','hydrant spraying water','water main rupture','tampa de bueiro','regard sans couvercle','public stairs broken','utility vault open','leaking pipeline street']
for i,term in enumerate(terms,1):
 f=P('commons%d.json'%i)
 if not f.exists():
  try:
   r=requests.get('https://api.openverse.org/v1/images/',params=dict(q=term,license='by,cc0'),timeout=9);r.raise_for_status();f.write_bytes(r.content)
  except Exception as e:print(i,str(e)[:65],flush=True);continue
 with concurrent.futures.ThreadPoolExecutor(5) as e:
  for x in e.map(fetch,json.loads(f.read_bytes())['results']):
   if x and x['sha256'] not in old:out.append(x);old.add(x['sha256'])
 if out:write('new.csv',out)
 print(i,term,len(out),flush=True)
P('done').touch()
