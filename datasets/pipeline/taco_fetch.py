from taco_check import *
from visual import sheet
P('street_litter').mkdir(exist_ok=True)
def acquire_one(x):
 try:
  photo=P(x['flickr_url']).stem;p=P('street_litter')/(photo+'.jpg')
  if p.with_suffix('.json').exists():return 'cached'
  r=requests.get('https://www.flickr.com/photo.gne',params={'id':photo},timeout=10)
  r.raise_for_status();s=html.unescape(r.text.replace('\\/','/'))
  lic=re.findall(r'"license"\s*:\s*"([^"]+)"',s)[0];src=r.url.rstrip('/')
  if not src.startswith('https://www.flickr.com/photos/')or not src.endswith('/'+photo)or not re.fullmatch(r'https://creativecommons.org/(licenses/by(-sa)?|publicdomain/zero)/[1-4]\.0/',lic):return 'rights'
  by,uid=re.findall(r'"displayname":"([^"]+)","nsid":"([^"]+)"',s)[0]
  url=re.findall(r'<meta property="og:image" content="([^"]+)"',s)[0]
  if uid!=src.split('/')[-2] or not url.startswith('https://live.staticflickr.com/')or '/'+photo+'_'not in url:return 'source'
  guard(6000000);download(url,p)
  raw=p.read_bytes();im,o=decode(raw)
  if o!=1 or abs(im.width/im.height-x['width']/x['height'])>.01:return 'orientation'
  boxes=[]
  for v in t['annotations']:
   if v['image_id']==x['id']:
    l,y,w,h=v['bbox'];boxes.append([v['category_id'],*box((l+w/2)/x['width'],(y+h/2)/x['height'],w/x['width'],h/x['height'])])
  save(p.with_suffix('.json'),dict(path=str(p),sha256=hashb(raw),source=src,creator=by,license=lic,rects=boxes,member=x['file_name']))
  return 'ok'
 except Exception as e:return str(e)[:19]
with cf.ThreadPoolExecutor(3)as ex:
 c=collections.Counter()
 for v in ex.map(acquire_one,jobs):c[v]+=1;save('taco_status.json',c)
sheet([read(p)for p in sorted(P('street_litter').glob('*.json'))],'taco_review')
