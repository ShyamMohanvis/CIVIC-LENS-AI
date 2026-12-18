from pathlib import Path
import json,csv
D=Path('D:/Model/CivicLensDataset')
from PIL import Image,ImageDraw
a=list(csv.DictReader(open(D/'dataset_manifest.csv',encoding='utf-8-sig')))
split=json.load(open('mvp5/split.json'));b=[]
for k in ['pothole','garbage','open_manhole','infrastructure','background']:
 b.extend([r for r in a if r['category']==k and split.get(r['sha256'])=='dev' and r['source']!='SDNET2018'][:5])
c=list(csv.DictReader(open(D/'priority_review.csv',encoding='utf-8-sig')))
b+=[r for r in c if r['category']=='background'][:5]
b+=[r for r in c if r['category']in ['electricity','water'] and r['sha256'] not in {x['sha']for x in json.load(open('mvp5/provisional.json'))if x['use']=='provisional'}]
out=Image.new('RGB',(750,((len(b)+4)//5)*120),'white')
for i,r in enumerate(b):
 im=Image.open(D/r['path']);im.thumbnail((148,97));x=i%5*150;y=i//5*120;out.paste(im,(x,y));ImageDraw.Draw(out).text((x,y+98),str(i)+r['category'],fill='black')
out.save('mvp5/diagnostic.jpg');Path('mvp5/diags.json').write_text(json.dumps(b))
