import sys,time,hashlib,json,pathlib,os,gc,psutil
from pathlib import Path
proc=psutil.Process()
baseline=proc.memory_info().rss
start=time.perf_counter()
sys.path[:0]=['lib','lib/ml-mobileclip-main','../classifier_v2']
from kit import read_ref,decode,rows,write,digest
import numpy as np,torch
torch.set_num_threads(4)
prompts=json.loads(Path('prompts.json').read_text())
labels=list(prompts)
def choose(scores,margin=.015,floor=.19):
 idx=int(np.argmax(scores))
 if idx==6:return 'unknown'
 if scores[idx]<floor or scores[idx]-sorted(scores)[-2]<margin:return 'abstain'
 return labels[idx]
class Engine:
 @torch.inference_mode()
 def __init__(self,name):
  self.name=name
  expected={'mobile':'809b408eff74f8058843e86a1f92967097d42ba782450e85b8f4867b7f0ca0b7','clip':'40d365715913c9da98579312b702a82c18be219cc2a73407c4526f58eba950af'}[name]
  with open(name+'.pt','rb') as f:
   if hashlib.file_digest(f,'sha256').hexdigest()!=expected:raise ValueError('bad checkpoint')
  if name=='mobile':
   import mobileclip
   m,_,self.pre=mobileclip.create_model_and_transforms('mobileclip_s0',pretrained='mobile.pt')
   tok=mobileclip.get_tokenizer('mobileclip_s0')
  else:
   import open_clip
   m=open_clip.load_openai_model('clip.pt',device='cpu',precision='fp32')
   self.pre=open_clip.image_transform(224,is_train=False)
   tok=open_clip.get_tokenizer('ViT-B-32')
  m.eval()
  cache=Path(name+'-'+digest(json.dumps(prompts,ensure_ascii=True).encode()+expected.encode())[:16]+'.npy')
  if not cache.exists():
   text=['a photograph of '+t for v in prompts.values() for t in v]
   np.save(cache,torch.nn.functional.normalize(m.encode_text(tok(text)).float()).numpy())
  self.text=torch.from_numpy(np.load(cache,allow_pickle=False))
  self.net=m.image_encoder if name=='mobile' else m.visual
  del m;gc.collect()
 @torch.inference_mode()
 def scores(self,raw):
  im=decode(raw)
  gray=np.asarray(im.convert('L').resize((96,96)),dtype=float)
  if min(im.size)<80 or gray.std()<7 or gray.mean()<9 or gray.mean()>247:raise ValueError('quality')
  v=self.net(self.pre(im).unsqueeze(0))
  if isinstance(v,dict):v=v['logits']
  sims=(torch.nn.functional.normalize(v.float())@self.text.T)[0].numpy()
  if not np.isfinite(sims).all():raise ValueError('invalid')
  return [float(.6*max(a)+.4*np.mean(sorted(a)[-2:])) for a in np.split(sims,np.cumsum([len(v) for v in prompts.values()])[:-1])]
 def predict(self,raw,settings):
  try:
   label=choose(self.scores(raw),**settings)
   if label in labels[:6]:return dict(category=label,confidence=None,review_required=True)
  except Exception:pass
  return dict(category=None,confidence=None,review_required=True)
def load(name):
 try:return Engine(name)
 except Exception:return None
if __name__=='__main__':
 name=sys.argv[1];m=Engine(name)
 data=rows('evaluation.csv');out=[];warm=[];cpu=[]
 for i,r in enumerate(data):
  b=read_ref(r['path']);assert digest(b)==r['sha256']
  t=time.perf_counter();c=time.process_time()
  try:s=m.scores(b);error=''
  except ValueError as e:s=None;error=str(e)
  dt=time.perf_counter()-t
  if i==0:cold=time.perf_counter()-start
  else:warm.append(dt);cpu.append(time.process_time()-c)
  out.append(dict(id=r['id'],scores=s,error=error,ms=dt*1000))
  print(i,r['id'],round(dt,3),flush=True)
 info=proc.memory_info()
 report=dict(cold_s=cold,p50_ms=np.percentile(warm,50)*1000,p95_ms=np.percentile(warm,95)*1000,cpu_percent_machine=sum(cpu)/sum(warm)/psutil.cpu_count()*100,peak_MB=info.peak_wset/1e6,steady_MB=info.rss/1e6,additional_MB=(info.rss-baseline)/1e6,checkpoint_MB=Path(name+'.pt').stat().st_size/1e6)
 Path(name+'.results').write_text(json.dumps(dict(resources=report,outputs=out),indent=2))
 print(report)

