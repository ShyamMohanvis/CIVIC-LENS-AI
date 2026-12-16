import os,sys,json,hashlib,time,gc,io,zipfile,statistics
from pathlib import Path
import numpy as np
from PIL import Image,ImageOps
import torch,psutil
from torchvision.ops import nms
from screen17 import content
from photos24 import payload
torch.set_num_threads(4)
folder=Path('detectors')
queries=['pothole','road crack','broken sidewalk','damaged wall','street lamp','utility pole','manhole','manhole cover','garbage','water leak','road sign']
weights={'pothole':folder/'pothole.onnx','road':Path('../../CivicLensAI_Research_Excellence_V5/evidence/round2/detector/detector_best.pt'),'nano':Path('../../yolo11n.pt'),'small':Path('../../yolov8s.pt'),'world':folder/'yolov8s-worldv2.pt','owl':folder/'owl/model.safetensors'}
def read(n):return json.loads(Path(n+'.json').read_text())
def digest(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def source():
 for r in read('screen17'):yield r['id'],content(r)
 for r in read('accept24')+read('extended24'):
  if r['case'] in [7,8,9,10,14,15,16,17,18]:yield r['id'],payload(r)
def load(name):
 expected=read('detector_results')[name]['performance']['weight_sha']
 if digest(weights[name])!=expected:raise ValueError('unverified detector')
 if name=='owl':
  for path,info in read('detector_hashes').items():
   if '/owl/' in path and digest(Path(path))!=info['sha256']:raise ValueError('OWL file mismatch')
 if name=='pothole':
  from local_road import load_road
  return load_road(weights[name])
 if name=='owl':
  from transformers import OwlViTForObjectDetection,OwlViTProcessor
  proc=OwlViTProcessor.from_pretrained(str(folder/'owl'),local_files_only=True)
  net=OwlViTForObjectDetection.from_pretrained(str(folder/'owl'),local_files_only=True).eval().to('cuda')
  def detect(im):
   inputs=proc(text=[queries],images=im,return_tensors='pt').to('cuda')
   out=net(**inputs)
   scores,labels=out.logits[0].sigmoid().max(-1)
   x,y,w,h=out.pred_boxes[0].unbind(-1)
   boxes=torch.stack((x-w/2,y-h/2,x+w/2,y+h/2),1).clamp(0,1)*x.new_tensor([im.width,im.height]*2)
   keep=nms(boxes,scores,.5)[:30]
   return [[queries[int(labels[i])],float(scores[i]),*boxes[i].tolist()] for i in keep.tolist() if scores[i]>=.01]
  return detect
 from ultralytics import YOLO,YOLOWorld
 model=(YOLOWorld if name=='world' else YOLO)(str(weights[name]))
 if name=='world':
  import open_clip
  path=Path('../classifier_v3/clip.pt')
  assert digest(path)==read('trial')['clip']['checkpoint']
  text=open_clip.load_openai_model(str(path),device='cpu',precision='fp32').eval()
  with torch.no_grad():
   tokens=open_clip.get_tokenizer('ViT-B-32')(queries)
   model.model.txt_feats=torch.nn.functional.normalize(text.encode_text(tokens).float()).unsqueeze(0)
  model.model.model[-1].nc=len(queries);model.model.names=dict(enumerate(queries))
  del text
 if name=='road':assert list(model.names.values())==['D00','D10','D20','D40']
 def detect(im):
  r=model.predict(im,device=0,imgsz=640,conf=.01,iou=.5,max_det=30,verbose=False,save=False)[0]
  return [[r.names[int(k)],p,x,y,u,v] for x,y,u,v,p,k in r.boxes.data.cpu().tolist()]
 return detect
def bench(name):
 gc.collect();torch.cuda.empty_cache();torch.cuda.reset_peak_memory_stats()
 t=time.perf_counter()
 f=load(name)
 im=Image.new('RGB',(640,480))
 for _ in range(2):f(im)
 torch.cuda.synchronize()
 setup=time.perf_counter()-t
 out={};times=[];rss=0
 with torch.inference_mode():
  for n,raw in source():
   im=ImageOps.exif_transpose(Image.open(io.BytesIO(raw))).convert('RGB')
   t=time.perf_counter();boxes=f(im);torch.cuda.synchronize()
   times.append((time.perf_counter()-t)*1000)
   rss=max(rss,psutil.Process().memory_info().rss)
   out[n]=dict(size=im.size,boxes=boxes,ms=times[-1])
 summary=dict(model=name,weight_sha=digest(weights[name]),weight_bytes=weights[name].stat().st_size,setup_s=setup,n=len(out),peak_allocated=torch.cuda.max_memory_allocated(),peak_reserved=torch.cuda.max_memory_reserved(),max_sampled_rss=rss,median_ms=statistics.median(times),p95_ms=float(np.percentile(times,95)))
 print(summary,flush=True)
 Path('boxes_'+name+'.json').write_text(json.dumps(dict(summary=summary,results=out)))
if __name__=='__main__':
 for n in sys.argv[1:]:
  try:bench(n)
  except Exception:
   import traceback;traceback.print_exc()
