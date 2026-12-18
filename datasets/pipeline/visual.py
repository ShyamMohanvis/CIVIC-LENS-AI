from prepare import *
from PIL import ImageDraw
def sheet(a,tag):
 save(tag+'.json',a)
 for i in range(0,len(a),100):
  sheet=Image.new('RGB',(1000,900),'white')
  for j,r in enumerate(a[i:i+100]):
   im=Image.open(r['path']);im.draft('RGB',(100,75));im.thumbnail((99,73));x=j%10*100;y=j//10*90
   sheet.paste(im,(x,y));ImageDraw.Draw(sheet).text((x,y+74),str(i+j),fill='black')
  sheet.save(tag+str(i//100)+'.jpg',quality=90)
if __name__=='__main__':
 a=rows('dataset_manifest.csv')
 sheet([r for r in a if r['source']=='QR4Change' and r['annotation_status']=='AI-provisional'],'clean')
 sheet([r for r in a if r['source']=='Footpaths' and r['split']=='hold'],'damage')
 sheet([r for r in a if r['source']=='Rahman' and r['split']=='hold']+[r for r in a if r['source']=='QR4Change' and r['annotation_status']=='publisher' and r['split']=='hold'],'verify')
