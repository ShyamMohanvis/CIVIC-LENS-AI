import requests,concurrent.futures as cf,csv,re,html,hashlib,json,io,shutil,time
from pathlib import Path
from PIL import Image,ImageOps,ImageDraw
S='https://commons.wikimedia.org/w/api.php'
H={'User-Agent':'CivicLensResearch/1.0 (noncommercial image review)'}
cats=['Open manholes','Manholes without covers','Uncovered manholes','Potholes','Water leaks','Water main breaks','Damaged street lights','Broken street lights','Illegal dumping','Damaged sidewalks','Broken stairs','Leaking fire hydrants','Potholes in roads','Damaged lamp posts','Open sewers','Damaged bridges']
def get(c):
 try:
  path=Path('cat'+str(cats.index(c))+'.json')
  if not path.exists():
   res=requests.get(S,params=dict(action='query',generator='categorymembers',gcmtitle='Category:'+c,gcmtype='file',gcmlimit=40,prop='imageinfo',iiprop='url|extmetadata|sha1|size',iiurlwidth=800,format='json'),headers=H,timeout=14)
   res.raise_for_status();obj=res.json();path.write_bytes(res.content)
  return list(json.loads(path.read_bytes()).get('query',{}).get('pages',{}).values())
 except Exception as e:print(c,str(e)[:60],flush=True);return []
def clean(s):return html.unescape(re.sub('<[^>]+>','',s)).strip()
def photo(item):
 c,x=item
 try:
  f=x['imageinfo'][0];meta=f['extmetadata'];v=lambda k:clean(meta.get(k,{}).get('value',''))
  lic=v('LicenseShortName');link=v('LicenseUrl')
  if not re.fullmatch('CC (BY|BY-SA) [1234]\\.0|CC0',lic) or not v('Artist') or not link or not x['title'].lower().endswith(('.jpg','.jpeg','.png')):return
  if f['size']>12500000 or not f['url'].startswith('https://upload.wikimedia.org/') or shutil.disk_usage('.').free<11500000000:return
  path=Path('photos')/f['sha1']
  if not path.exists():
   r=requests.get(f['url'],headers=H,timeout=13);r.raise_for_status();raw=r.content
   if hashlib.sha1(raw).hexdigest()!=f['sha1']:return
   path.write_bytes(raw)
  b=path.read_bytes();im=Image.open(io.BytesIO(b));im.thumbnail((128,110));im.load()
  return dict(path=str(path),source=f['descriptionurl'],title=x['title'],creator=v('Artist'),license=lic,license_url=link,sha256=hashlib.sha256(b).hexdigest(),category=c,date=v('DateTimeOriginal'),description=v('ImageDescription')[:450])
 except Exception:return
rows=[];seen=set()
with cf.ThreadPoolExecutor(4) as pool:
 for i,items in enumerate(pool.map(get,cats)):
  batch=[x for x in items if x['pageid'] not in seen];seen.update(x['pageid'] for x in batch)
  print(cats[i],len(batch),flush=True)
  for row in pool.map(photo,[(cats[i],x) for x in batch[:25]]):
   if row:rows.append(row)
  if rows:
   with open('wiki.csv','w',newline='',encoding='utf8') as f:
    w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
  print('total',len(rows),flush=True)
for j in range(0,len(rows),48):
 canvas=Image.new('RGB',(960,780));d=ImageDraw.Draw(canvas)
 for i,r in enumerate(rows[j:j+48]):
  im=ImageOps.exif_transpose(Image.open(r['path']));im.thumbnail((119,113));x=i%8*120;y=i//8*130;canvas.paste(im,(x,y));d.text((x,y+113),str(j+i),fill='white')
 canvas.save('wiki%d.jpg'%j)
