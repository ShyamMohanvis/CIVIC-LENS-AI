"""Replay the live upload path. Local demo files come from labelled development checks."""
from make_supervised import *
from api import upload
import time
folder=Path('hack/demo-photos');folder.mkdir(parents=True,exist_ok=True)
sources=[]
for case in (1,4,8,11,14,16):
 row=next(x for x in read('extended24') if x['case']==case)
 src=row['inputs'][0]
 assert src['license'].startswith('https://creativecommons.org/')
 pic=decode(content(src));pic.thumbnail((1200,1200))
 filename=row['expect']+'.jpg'
 pic.save(folder/filename,quality=94,exif=b'')
 sources.append([filename,src['source'],src['creator'],src['license'],'Development demo, resized and EXIF removed'])
with (folder/'credits.csv').open('w',encoding='utf8',newline='') as f:
 csv.writer(f).writerows(sources)
def send(raw):
 for _ in range(2):
  status,ms,r=upload(raw)
  if status!=429:break
  time.sleep(62)
 assert status==200 and r.get('review_required') and r.get('experimental')
 return r.get('suggested_category') or 'background'
live=[]
for f,*_ in sources:
 observed=send((folder/f).read_bytes())
 live.append((f,observed))
 print(f,observed,flush=True)
results=[]
for r in read('supervised_data'):
 if r['split']!='select':continue
 im=decode(content(r));im.thumbnail((1200,1200))
 b=io.BytesIO();im.save(b,'JPEG',quality=92)
 results.append([r['sha256'],r['label'],send(b.getvalue())])
new=[]
for i in (4,5,6,7):
 r=read('hack/rights')[i]
 if not r['verified']:continue
 r['path']=str(Path('hack')/r['path'])
 im=decode(content(r));im.thumbnail((1200,1200))
 b=io.BytesIO();im.save(b,'JPEG',quality=92)
 new.append([r['sha256'],r['title'],send(b.getvalue())])
Path('hack/live.json').write_text(json.dumps(dict(samples=live,development=results,new_unscored=new),indent=2))
print('selection',sum(a==b for _,a,b in results),len(results))
