"""Offline, never registered as the live worker. Input is image bytes only."""
import torch,numpy as np
import worker
from detector_bench import load,weights,digest
from tiled import tiles
from vision import keys,scores,supplement,prep
from calibrate import decide
from regional import concepts
from roadset import iou
OWL_SHA='4dbe0399f0b7d7c8dddf1535a98769cc30743bebc877aea681998c8d984ce52b'
# Objects are region proposals only. Crack subtype, sign, pole, closed cover
# and a generic street lamp are never sufficient to establish an incident.
TARGET={'pothole':0,'garbage':1,'street lamp':2,'water leak':3,'manhole':4,
        'broken sidewalk':5,'damaged wall':5}
def regions(im,boxes):
 candidates=[]
 for label,p,*box in sorted(boxes,key=lambda x:-x[1]):
  if label not in TARGET or p<.03:continue
  x,y,u,v=box;side=max(u-x,v-y)
  if min(u-x,v-y)<9 or side<18:continue
  if any(iou(box,b)>.45 for _,b,_ in candidates):continue
  # Reject conflicting local context instead of converting a pole, a closed lid
  # or a sign into a new complaint.
  if any(o[0] in ('utility pole','manhole cover','road sign') and o[1]>=p and iou(box,o[2:])>.25 for o in boxes):continue
  candidates.append((TARGET[label],box,p))
  if len(candidates)==3:break
 for k,box,p in candidates:
  x,y,u,v=box;cx=(x+u)/2;cy=(y+v)/2
  views=[]
  for scale in (1.45,2.4):
   r=max(48,max(u-x,v-y)*scale/2)
   views.append(im.crop((max(0,int(cx-r)),max(0,int(cy-r)),min(im.width,int(cx+r)),min(im.height,int(cy+r)))))
  yield k,box,p,views
class Hybrid:
 def __init__(self):
  self.cfg,self.models=worker.load()
  if digest(weights['owl'])!=OWL_SHA:raise ValueError('OWL checksum')
  self.detect=tiles(load('owl'))
 def verify(self,im,boxes):
  proposals=list(regions(im,boxes))
  if not proposals:return [],[]
  crops=[crop for _,_,_,views in proposals for crop in views]
  votes=[];evidence=[]
  for name,m in self.models.items():
   c=self.cfg[name];x=m.encode(crops)
   s=scores(x,m.text,c['expanded'],c['alpha'])
   if name=='clip':s=supplement(s,x,self.cfg['vectors'])
   pred,_=decide(s,c)
   ctx,detail=concepts(x,self.cfg,name)
   votes.append((pred,ctx,detail))
  accepted=set()
  for i,(k,box,p,_) in enumerate(proposals):
   idx=slice(i*2,i*2+2)
   ok=True
   for pred,ctx,detail in votes:
    a=pred[idx]
    if not np.all(a==k):ok=False
    if k==0 and (np.max(ctx[idx,2])>=np.max(ctx[idx,3]) or not np.any(detail[idx,2]>detail[idx,4])):ok=False
    if k==2 and not np.any(detail[idx,0]>detail[idx,1]):ok=False
    if k==4 and not np.any(ctx[idx,5]>ctx[idx,4]):ok=False
    if k in (1,3,5):
     j={1:9,3:11,5:13}[k]
     if not np.any(ctx[idx,j]>ctx[idx,j+1]):ok=False
   evidence.append(dict(target=keys[k],box=box,score=p,votes=[a[idx].tolist() for a,_,_ in votes],accepted=ok))
   if ok:accepted.add(keys[k])
  return sorted(accepted),evidence
 @torch.inference_mode()
 def predict(self,raw,boxes=None):
  trace={}
  try:
   base=worker.predict(raw,self.cfg,self.models,trace)
   original=base['suggested_category']
   if original or base.get('error_code')=='image_quality' or isinstance(trace.get('regional_verdict'),str):
    return dict(base=original,result=original,reason=base.get('error_code'),regions=[])
   im=prep(raw)
   if boxes is None:boxes=self.detect(im)
   found,regions=self.verify(im,boxes)
   return dict(base=original,result=found[0] if len(found)==1 else None,reason='regional' if len(found)==1 else 'manual',regions=regions)
  except Exception as exc:
   return dict(base=None,result=None,reason='error',error=type(exc).__name__,regions=[])
