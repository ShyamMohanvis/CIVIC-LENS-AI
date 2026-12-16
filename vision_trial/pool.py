from PIL import Image,ImageDraw
import csv,json
from pathlib import Path
R=lambda f:list(csv.DictReader(open('../'+f+'.csv',encoding='utf8')))
rows=R('classifier_v6/split')
a=[('original.jpg','user')]+[('../classifier_v6/'+r['path'],r['id']) for r in rows if 'light' in r['label'] or 'lamp' in r['title'].lower()]
for f in ['classifier_v3/new','product_qa/provenance']:
 for r in R(f):
  if r['sha256'] in [z['sha256'] for z in rows] or r.get('pool')=='test_pool':continue
  if any(k in r['title'].lower() for k in ['lamp','streetlight','street light','farola','pole','traffic','cable','lantern','lighting','power line']):
   a.append(('../'+f.split('/')[0]+'/'+r['path'],r.get('id',str(len(a)))))
out=Image.new('RGB',(800,120*((len(a)+5)//6)))
for i,(p,n) in enumerate(a):
 im=Image.open(p);im.thumbnail((130,95));x=i%6*133;y=i//6*120;out.paste(im,(x,y));ImageDraw.Draw(out).text((x,y+95),str(i)+' '+n)
out.save('sheet.jpg')
Path('pool.json').write_text(json.dumps(a))
