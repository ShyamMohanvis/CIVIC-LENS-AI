from screen17 import *
import xml.etree.ElementTree as et
cases=json.load(open('screen17.json'))
ratios=[]
for r in cases:
 if r['source']!='RDD2022':continue
 path='../../CivicLensAI_Fresh_Research_913/work/data/Czech.zip';member='Czech/train/images/'+Path(r['path']).name
 with zipfile.ZipFile(path) as z:
  xml=member.replace('/images/','/annotations/xmls/').replace('.jpg','.xml')
  if xml not in z.namelist():print(xml);break
  doc=et.fromstring(z.read(xml))
  im=Image.open(io.BytesIO(content(r)));w,h=im.size
  boxes=[]
  for obj in doc.findall('object'):
   if obj.findtext('name')!='D40':continue
   x0,y0,x1,y1=[int(obj.findtext('bndbox/'+k)) for k in ('xmin','ymin','xmax','ymax')]
   boxes.append((x1-x0)*(y1-y0)/(w*h))
  ratios.append(max(boxes))
print(ratios)
if ratios:print(np.median(ratios))
