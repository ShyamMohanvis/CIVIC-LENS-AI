import sys,xml.etree.ElementTree as ET
sys.path.insert(0,'../classifier_v2')
from kit import *
from PIL import ImageDraw
a=rows('../classifier_v2/normalized.csv')
z=zipfile.ZipFile(next(r['path'].split('::')[0] for r in a if r['member']=='India/train/images/India_000005.jpg'))
c=[]
for r in a:
 if r['status']!='pending' or not r['member'].startswith('India/train/images/') or r['split']=='test':continue
 t=ET.fromstring(z.read(r['member'].replace('images','annotations/xmls').replace('.jpg','.xml')))
 for x in t.findall('object'):
  if x.findtext('name') not in ['D40','D20']:continue
  b=x.find('bndbox');l,v,h,w=[int(float(b.findtext(k))) for k in ['xmin','ymin','xmax','ymax']]
  c.append(((h-l)*(w-v),r,x.findtext('name')))
a=[];canvas=Image.new('RGB',(960,792));d=ImageDraw.Draw(canvas)
for category in ['D40','D20']:
 for score,r,k in sorted(c,key=lambda a:-a[0]):
  if k!=category or r in a:continue
  i=len(a);a.append(r);im=decode(read_ref(r['path']));im.thumbnail((159,116));x=i%6*160;y=i//6*132;canvas.paste(im,(x,y));d.text((x,y+116),str(i),fill='white')
  if len(a)%18==0:break
write('roads.csv',a);canvas.save('roads.jpg')
