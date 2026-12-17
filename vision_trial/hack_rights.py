import concurrent.futures as cf,requests,html,re
from make_supervised import *
def check(r):
 try:
  res=requests.get(r['source'],timeout=8);res.raise_for_status()
  s=html.unescape(res.text.replace('\\/','/'))
  link=re.findall(r'"license"\s*:\s*"([^"]+)"',s)
  r['verified']=bool(link and link[0].rstrip('/')==r['license'].rstrip('/') and r['creator'] in s and r['url'].split('/')[-1].split('_')[0] in s)
 except Exception:r['verified']=False
 return r
with cf.ThreadPoolExecutor(4) as e:
 a=list(e.map(check,rows('hack/new.csv')))
Path('hack/rights.json').write_text(json.dumps(a))
print(sum(x['verified'] for x in a))
