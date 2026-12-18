import sys
sys.path.insert(0,'../classifier_v2')
from kit import *
from PIL import ImageDraw
a=rows('new.csv');start=int(sys.argv[1])
canvas=Image.new('RGB',(960,780));d=ImageDraw.Draw(canvas)
for i,r in enumerate(a[start:start+48]):
 im=Image.open(r['path']);im.draft('RGB',(120,114));im.thumbnail((119,113));x=i%8*120;y=i//8*130;canvas.paste(ImageOps.exif_transpose(im),(x,y));d.text((x,y+113),str(start+i),fill='white')
canvas.save(f'quick{start}.jpg')
