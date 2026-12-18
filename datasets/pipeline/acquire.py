import requests,shutil,json,hashlib,os,html,re,time,concurrent.futures as cf
from pathlib import Path as P
from urllib.parse import urlparse
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
D=P(__file__).resolve().parent
V=P('D:/civic lens ai/CivicLensAI/vision_trial')
def guard(n=0):
 if D.drive.upper()!='D:' or shutil.disk_usage(D).free<11_100_000_000+n:raise RuntimeError('reserve')
def save(path,data):
 p=P(path);tmp=p.with_suffix(p.suffix+'.tmp');tmp.write_text(json.dumps(data,ensure_ascii=False,indent=1),encoding='utf8');tmp.replace(p)
def session():
 s=requests.Session();s.mount('https://',HTTPAdapter(max_retries=Retry(total=2,backoff_factor=.4,status_forcelist=[500,502,503,504])));return s
def download(url,path):
 guard(16000000)
 part=path.with_suffix('.part')
 start=part.stat().st_size if part.exists() else 0
 with session().get(url,stream=True,timeout=12,headers={'Range':f'bytes={start}-'} if start else {},allow_redirects=False) as r:
  if r.status_code==416:part.unlink(missing_ok=True)
  if r.status_code not in (200,206):raise ValueError(r.status_code)
  if r.status_code==200:start=0
  elif not r.headers['Content-Range'].startswith(f'bytes {start}-'):raise ValueError('bad range')
  size=int(r.headers.get('Content-Length',0))+start
  if size>15000000:raise ValueError('size')
  guard(size)
  with part.open('ab' if start else 'wb') as f:
   for b in r.iter_content(65536):
    if f.tell()+len(b)>15000000:raise ValueError('size')
    f.write(b)
  if size>start and part.stat().st_size!=size:raise ValueError('short')
  if r.status_code==206 and int(r.headers['Content-Range'].split('/')[-1])!=part.stat().st_size:raise ValueError('partial')
  part.replace(path)
def fetch(x):
 try:
  url=x['url'];src=x['foreign_landing_url'];lic=x['license_url']
  if not src.startswith('https://www.flickr.com/photos/') or not url.startswith('https://') or not urlparse(url).hostname.endswith('.staticflickr.com') or x['license'] not in ('by','cc0','by-sa') or not lic.startswith('https://creativecommons.org/') or not x['creator']:return 'ineligible'
  path=D/'downloads'/hashlib.sha256(src.encode()).hexdigest()
  if path.with_suffix('.json').exists():return 'cached'
  page=session().get(src,timeout=10);page.raise_for_status()
  s=html.unescape(page.text.replace('\\/','/'))
  links=re.findall(r'"license"\s*:\s*"([^"]+)"',s)
  if not links or links[0].rstrip('/')!=lic.rstrip('/') or x['creator'] not in s or url.split('/')[-1].split('_')[0] not in s:return 'rights hold'
  for attempt in range(2):
   try:download(url,path);break
   except requests.RequestException:
    if attempt:raise
  save(path.with_suffix('.json'),dict(path=str(path),source=src,creator=x['creator'],license=lic,title=x['title'],size=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
  return 'saved'
 except Exception as e:return str(e)[:45]
terms='knocked down lamppost|broken lamppost|fallen lamp post|damaged lamppost|street light accident|damaged street lamp|broken street lamp|broken streetlight|farola caída|lampadaire cassé|broken lantern street|bent streetlight|knocked down streetlight|damaged light pole|open sewer hole|open manholes|uncovered drain|missing manhole cover|manhole without cover|open sewer cover|open utility hole|bueiro aberto|boca de registro abierta|manhole repair|open inspection chamber|water gushing street|ruptured water main|burst main road|broken water main|broken fire hydrant|leaking hydrant|water pipe leak road|fuite eau rue|rohrbruch wasser|broken water pipe street|hydrant leak|pipe burst road|damaged steps|broken sidewalk|collapsed retaining wall|collapsed road|crumbling stairs|broken bridge|collapsed footpath|fallen wall|cracked footpath|damaged public stairs|damaged guardrail|streetlight daytime|lamp posts street|covered manhole|manhole covers road|normal road street|trash bins empty|puddle on asphalt|public fountain water|empty sidewalk|sewer grate|road resurfacing|power line poles|outdoor stairs|undamaged bridge'.split('|')
def main():
 from collections import Counter
 guard()
 for folder in ['downloads','queries']:P(folder).mkdir(exist_ok=True)
 seen=set();stats=Counter()
 for term in terms:
  p=P('queries')/(term+'.json')
  try:
   if not p.exists():
    r=session().get('https://api.openverse.org/v1/images/',params=dict(q=term,license='by,cc0'),timeout=12);r.raise_for_status();save(p,r.json()['results'])
   jobs=[]
   for x in json.loads(p.read_bytes()):
    k=x.get('foreign_landing_url')
    if k not in seen:seen.add(k);jobs.append(x)
   with cf.ThreadPoolExecutor(4) as ex:stats.update(ex.map(fetch,jobs))
  except Exception as e:stats[str(e)[:28]]+=1
  save('progress.json',stats);print(term,stats['saved'],flush=True)
if __name__=='__main__':main()

