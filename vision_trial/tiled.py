from detector_bench import *
from local_road import load_road
from roadset import iou
def tiles(f):
 def detect(im):
  w,h=im.size
  hits=f(im)
  # Two overlapping views of the near field retain road detail lost to resizing.
  for left in (0,.44):
   x=int(w*left);y=int(h*.44)
   area=im.crop((x,y,min(w,x+round(w*.56)),h))
   for label,p,a,b,c,d in f(area):
    if label in ['pothole','road crack','broken sidewalk','manhole','manhole cover']:
     hits.append([label,p,x+a,y+b,x+c,y+d])
  out=[]
  for q in sorted(hits,key=lambda x:-x[1]):
   if not any(q[0]==old[0] and iou(q[2:],old[2:])>.5 for old in out):out.append(q)
  return out[:30]
 return detect
if __name__=='__main__':
 import detector_bench as db
 db.load=lambda name:tiles(load(name[:-5]))
 for model in sys.argv[1:]:
  weights[model+'_tile']=weights[model]
  bench(model+'_tile')
