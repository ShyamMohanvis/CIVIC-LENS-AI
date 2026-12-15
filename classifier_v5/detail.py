from PIL import Image,ImageDraw,ImageOps
import csv,sys
a=list(csv.DictReader(open('new.csv',encoding='utf8')))
ids=list(map(int,sys.argv[1:]))
canvas=Image.new('RGB',(840,224*((len(ids)+2)//3)));d=ImageDraw.Draw(canvas)
for j,i in enumerate(ids):
 r=a[i];im=ImageOps.exif_transpose(Image.open(r['path']));im.thumbnail((279,201));x=j%3*280;y=j//3*224;canvas.paste(im,(x,y));d.text((x,y+202),str(i)+' '+r['title'][:32],fill='white')
canvas.save('quickdetail.jpg')
