from kit import *
from PIL import ImageDraw
import random
rr=[r for r in rows('recovered.csv') if r['path']];z=zipfile.ZipFile('irdid.zip')
canvas=Image.new('RGB',(720,600));d=ImageDraw.Draw(canvas);ex=[]
for j,l in enumerate(LABELS[:-1]):
 a=[r['path'] for r in rr if r['proposed_label']==l and r['split']=='train']
 if not a:
  train={pathlib.Path(k).stem for k in z.read(next(n for n in z.namelist() if n.endswith('train.txt'))).decode().splitlines()}
  a=['irdid.zip::'+n for n in z.namelist() if ('/open_manholes/' if j==4 else '/broken_edges/') in n and pathlib.Path(n).stem in train]
 for i,p in enumerate(random.Random(12).sample(a,min(6,len(a)))):
  im=decode(read_ref(p));im.thumbnail((118,82));canvas.paste(im,(120*i,100*j));d.text((120*i,100*j+82),str(len(ex)),fill='white');ex.append(p)
canvas.save('sample.jpg');json.dump(ex,open('examples.json','w'))
