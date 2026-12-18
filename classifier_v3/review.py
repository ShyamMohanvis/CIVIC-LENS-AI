import sys,random
sys.path.insert(0,'../classifier_v2')
from kit import *
from PIL import ImageDraw
a=rows('../classifier_v2/normalized.csv')
random.Random(913).shuffle(a)
out=[];groups=set()
for j,label in enumerate(LABELS):
 c=0
 for r in a:
  if r['split']=='test' or r['status']!='pending' or r['source']!=['RDD2022','QR4Change','Wikimedia','Wikimedia','IRDID','cracks','Wikimedia'][j] or r['proposed_label']!=(label if j!=6 else ''):continue
  if r['source']=='Wikimedia':
   if r['group'] in groups:continue
   groups.add(r['group'])
  if j==5 and not pathlib.Path(r['path']).stem.startswith(('India','Czech','Japan')):continue
  out.append(r);c+=1
  if c==24:break
print(len(out),Counter(r['proposed_label'] for r in out))
write('review.csv',out)
for start in range(0,len(out),48):
 canvas=Image.new('RGB',(960,780));d=ImageDraw.Draw(canvas)
 for i,r in enumerate(out[start:start+48]):
  im=decode(read_ref(r['path']));im.thumbnail((119,113));x=i%8*120;y=i//8*130;canvas.paste(im,(x,y));d.text((x,y+113),str(start+i),fill='white')
 canvas.save(f'panel{start}.jpg')
