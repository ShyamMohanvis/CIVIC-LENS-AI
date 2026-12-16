import hashlib
import numpy as np
from pathlib import Path
from PIL import Image
SHA='a8553eb1dd0113fa8d7c8985e21f3a50f8ee641e2fa2a4efc93b14c93932fc5b'
def load_road(path):
 import onnxruntime as ort
 if hashlib.sha256(Path(path).read_bytes()).hexdigest()!=SHA:raise ValueError('detector checksum')
 opts=ort.SessionOptions();opts.intra_op_num_threads=3;opts.inter_op_num_threads=1
 model=ort.InferenceSession(str(path),sess_options=opts,providers=['CPUExecutionProvider'])
 assert model.get_inputs()[0].shape==[1,3,640,640]
 def detect(im):
  scale=640/max(im.size)
  w,h=[round(a*scale) for a in im.size];x=(640-w)//2;y=(640-h)//2
  canvas=Image.new('RGB',(640,640),(114,)*3)
  canvas.paste(im.resize((w,h),Image.Resampling.BILINEAR),(x,y))
  array=np.asarray(canvas,dtype=np.float32).transpose(2,0,1)[None]/255
  raw=model.run([model.get_outputs()[0].name],{model.get_inputs()[0].name:array})[0][0,:5].T
  if not np.isfinite(raw).all():raise ValueError('invalid detector output')
  raw=raw[raw[:,4]>=.01]
  a,b,c,d,p=raw.T
  boxes=(np.stack([a-c/2,b-d/2,a+c/2,b+d/2],axis=1)-[x,y,x,y])/scale
  boxes=np.clip(boxes,0,[*im.size,*im.size])
  area=np.prod(boxes[:,2:]-boxes[:,:2],axis=1)
  ids=np.argsort(-p);out=[]
  while len(ids) and len(out)<30:
   i=ids[0];ids=ids[1:]
   if area[i]<=1:continue
   out.append(['pothole',float(p[i]),*boxes[i].tolist()])
   overlap=np.maximum(0,np.minimum(boxes[i,2:],boxes[ids,2:])-np.maximum(boxes[i,:2],boxes[ids,:2])).prod(1)
   ids=ids[overlap/(area[i]+area[ids]-overlap)<=.5]
  return out
 return detect
