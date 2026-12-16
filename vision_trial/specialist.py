"""Category-specific, paired positive and distractor evidence for the local trial."""
import numpy as np
from PIL import ImageOps

def paired(x,text):
 # Average the two strongest descriptions of each concept to reduce single-prompt noise.
 z=x@text.T
 if not np.isfinite(z).all():raise ValueError('invalid prompt scores')
 return np.stack([np.sort(a,axis=1)[:,-2:].mean(1) for a in np.split(z,[3,6,9,13,17,22,25,29,33],axis=1)],axis=1)

def lens(x,text):
 z=x@text.T
 return np.sort(z[:,:4],axis=1)[:,-2:].mean(1),np.sort(z[:,4:],axis=1)[:,-2:].mean(1)

def utility(features,cfg):
 # Require two independent prompt comparisons from each encoder.
 for name in ('clip','mobile'):
  s=paired(features[name],cfg['paired'][name])[0]
  u,l=lens(features[name],cfg['outdoor_'+name][8:])
  if (s[3]-s[2]<cfg[name]['margin'] or u[0]-l[0]<cfg[name]['margin']
      or u[0]<cfg[name]['floor']):return False
 return True

def resolve(im,features,cfg,models,target,trace,secondary):
 # Only the leading civic candidate can be confirmed. Never search for a replacement.
 k={2:2,3:4,4:6,5:8}.get(target)
 if k is None:return False
 c=paired(features['clip'],cfg['paired']['clip'])[0]
 m=paired(features['mobile'],cfg['paired']['mobile'])[0]
 if trace is not None:trace['paired']=[c.tolist(),m.tolist()]
 if target==2:
  # Check an open lens against a sealed housing. Both the native and padded frame
  # must agree, and MobileCLIP must recognize the fixture without a strong veto.
  a,b=lens(features['clip'],cfg['housing_clip'])
  u,v=lens(features['mobile'],cfg['housing_mobile'])
  if (a[0]-b[0]>=cfg['clip']['margin'] and u[0]>=cfg['mobile']['floor']
      and v[0]-u[0]<cfg['mobile']['margin'] and c[0]>c[1]):
   full=ImageOps.pad(im,(336,336),color=im.resize((1,1)).getpixel((0,0)))
   d,e=lens(models['clip'].encode([full]),cfg['housing_clip'])
   if d[0]-e[0]>=cfg['clip']['margin'] and d[0]>=cfg['clip']['floor']:return True
  # A generic lamp or pole is insufficient. Only refine infrastructure
  # to a fallen light pole if the two specialist comparisons agree.
  if secondary!=5:return False
 if target==4:
  # A displaced lid next to a hole is different from a closed cover in damaged pavement.
  if c[k]-c[k+1]<cfg['clip']['margin'] or m[k]-m[k+1]<.04:return False
 if target==3:
  # Confirm active outflow independently of object identity.
  for name in ('clip','mobile'):
   pos,neg=lens(features[name],cfg['flow_'+name])
   if pos[0]<cfg[name]['floor'] or pos[0]-neg[0]<cfg[name]['margin']:return False
 if c[k]<max(.26,cfg['clip']['floor']) or m[k]<cfg['mobile']['floor'] or c[k]<=c[k+1] or m[k]<=m[k+1]:
  if target!=2 or c[k]-c[k+1]<cfg['clip']['margin'] or m[k]-m[k+1]<cfg['mobile']['margin']:return False
 w,h=im.size
 regions=[im.crop((int(w*x),int(h*y),int(w*(x+.66)),int(h*(y+.66)))) for x,y in ((0,0),(.34,0),(0,.34),(.34,.34),(.17,.17))]
 votes=[]
 for name in ('clip','mobile'):
  x=models[name].encode(regions)
  z=paired(x,cfg['paired'][name])
  if target==3:z[:,k],z[:,k+1]=lens(x,cfg['flow_'+name])
  votes.append((z[:,k]-z[:,k+1]>=cfg[name]['margin']) & (z[:,k]>=cfg[name]['floor']))
  if trace is not None:trace[name+'_regions']=z[:,k:k+2].tolist()
 return bool(np.any(votes[0]&votes[1]))
