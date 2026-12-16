import os,sys,json,time,hashlib,io,csv
from pathlib import Path
root=Path(__file__).resolve().parent
repo=root.parent
v3=repo/'classifier_v3'
sys.path[:0]=[str(v3/'lib'),str(v3/'lib/ml-mobileclip-main'),str(repo/'classifier_v2')]
import torch,numpy as np
from PIL import Image,ImageOps
torch.set_num_threads(4)
weights={'clip':'40d365715913c9da98579312b702a82c18be219cc2a73407c4526f58eba950af','mobile':'809b408eff74f8058843e86a1f92967097d42ba782450e85b8f4867b7f0ca0b7'}
base=json.loads((v3/'prompts.json').read_text())
labels=list(base)
keys=['pothole','garbage','electricity','water','open_manhole','infrastructure',None]
extra=[
 ['a pothole filled with muddy water on a tarmac road','missing asphalt leaving a deep rough edged pit'],
 ['a pile of refuse bags and discarded furniture on a sidewalk','illegal dumping by the side of a road'],
 ['a street lighting pole knocked over in a traffic accident','a street lamp with a cracked glass globe or damaged luminaire','a bent metal lamp post on the roadside'],
 ['water gushing out of a damaged fire hydrant','water leaking from a pipe joint into the street','a geyser in the street from a ruptured water line'],
 ['an open utility access hole in a sidewalk with a metal ladder','a square manhole missing its lid','a sewer opening with the lid lying beside it'],
 ['a cracked or uneven public footpath with raised paving slabs','a broken flight of outdoor concrete stairs','a collapsed pedestrian bridge or damaged public structure'],
 ['a normally upright lamp post in daylight','an undamaged fire hydrant','a dry pipe or faucet','a normal street with no visible damage','a manhole sealed by an iron lid','a person posing for the camera','a natural water landscape','a household object or a screenshot']]
def digest(path):
 with open(path,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def prep(raw):
 with Image.open(io.BytesIO(raw)) as im:
  if im.width*im.height>35000000 or min(im.size)<80 or max(im.size)/min(im.size)>6:raise ValueError('size')
  pic=ImageOps.exif_transpose(im).convert('RGB')
 g=np.asarray(pic.convert('L').resize((96,96)),dtype=float)
 if g.std()<7 or not 9<g.mean()<247:raise ValueError('quality')
 return pic
class Vision:
 def __init__(self,name,build=False,device=None):
  self.name=name
  path=v3/(name+'.pt')
  if digest(path)!=weights[name]:raise ValueError('checkpoint')
  self.device=device or ('cuda' if name=='clip' and torch.cuda.is_available() else 'cpu')
  if name=='clip':
   import open_clip
   m=open_clip.load_openai_model(str(path),device='cpu',precision='fp32')
   self.pre=open_clip.image_transform(224,is_train=False)
   tok=open_clip.get_tokenizer('ViT-B-32')
   self.net=m.visual
  else:
   import mobileclip
   m,_,self.pre=mobileclip.create_model_and_transforms('mobileclip_s0',pretrained=str(path))
   tok=mobileclip.get_tokenizer('mobileclip_s0')
   self.net=m.image_encoder
  m.eval()
  with torch.inference_mode():
   if build:
    phrases=[t for i,k in enumerate(labels) for t in base[k]+extra[i]]
    tokens=tok(['a photograph of '+s for s in phrases])
    self.text=torch.cat([torch.nn.functional.normalize(m.encode_text(t).float()) for t in tokens.split(8)]).numpy()
    np.save(root/(name+'_text.npy'),self.text)
   else:self.text=np.load(root/(name+'_text.npy'),allow_pickle=False)
  del m
  self.net.eval().to(self.device)
 @torch.inference_mode()
 def encode(self,images):
  v=self.net(torch.stack([self.pre(i) for i in images]).to(self.device))
  if isinstance(v,dict):v=v['logits']
  return torch.nn.functional.normalize(v.float()).cpu().numpy()
def scores(x,text,expanded,alpha):
 s=x@text.T
 out=[];i=0
 for j,k in enumerate(labels):
  size=len(base[k]);n=size+len(extra[j])
  z=np.sort(s[:,i:i+(n if expanded else size)],axis=1)
  out.append(alpha*z[:,-1]+(1-alpha)*z[:,-2:].mean(1))
  i+=n
 return np.stack(out,axis=1)
def data():
 return list(csv.DictReader(open(repo/'classifier_v6/split.csv',encoding='utf8')))
if __name__=='__main__':
 name=sys.argv[1];t=time.perf_counter()
 model=Vision(name,True)
 print(name,model.device,'load',time.perf_counter()-t,flush=True)
 rows=data();x=[];good=[]
 t=time.perf_counter()
 for i in range(0,len(rows),4):
  batch=[]
  for r in rows[i:i+4]:
   path=repo/'classifier_v6'/r['path'];assert digest(path)==r['sha256']
   try:im=prep(path.read_bytes());good.append(True)
   except ValueError:im=Image.new('RGB',(256,256));good.append(False)
   batch.append(im)
  x.extend(model.encode(batch))
 np.savez(root/(name+'.npz'),x=x,good=good,ids=[r['sha256'] for r in rows])
 print('encoded',len(x),time.perf_counter()-t,'rejected',good.count(False),flush=True)

def supplement(s,x,probes):
 for k,v in probes.items():
  sim=np.sort(x@v.T,axis=1)
  s[:,k]=np.maximum(s[:,k],.6*sim[:,-1]+.4*sim[:,-2:].mean(1))
 return s
