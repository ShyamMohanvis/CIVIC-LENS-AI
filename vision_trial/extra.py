from PIL import Image,ImageDraw
from pathlib import Path
import csv,json
pool=json.loads(Path('pool.json').read_text())[:27]
used={Path(p).name for p,n in pool}
used.update(r['sha256'] for r in csv.DictReader(open('../classifier_v6/split.csv',encoding='utf8')))
out=Image.new('RGB',(750,450))
for v in [4,5,6]:
 for r in csv.DictReader(open(f'../classifier_v{v}/new.csv',encoding='utf8')):
  if r['sha256'] in used or not any(k in r['title'].lower() for k in ['street light','lamp','streetlight','lantern','pole']):continue
  p=Path(f'../classifier_v{v}')/r['path']
  if not p.exists():continue
  i=len(pool)-27;im=Image.open(p);im.thumbnail((145,125));x=i%5*150;y=i//5*150;out.paste(im,(x,y));ImageDraw.Draw(out).text((x,y+125),str(len(pool))+' '+r['title'][:17])
  pool.append((str(p),str(len(pool))));used.add(r['sha256'])
out.save('extra.jpg')
Path('pool.json').write_text(json.dumps(pool))
