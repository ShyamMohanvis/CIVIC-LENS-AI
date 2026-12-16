"""Local test worker. One request in flight, no images or paths in output."""
from calibrate import decide
from vision import *

def load():
 cfg=json.loads((root/'trial.json').read_text())
 if cfg['approved'] is not False or cfg['policy']!='confirm_uncertain_top_only':
  raise ValueError('unexpected policy')
 models={}
 for name in ('clip','mobile'):
  c=cfg[name]
  if c['checkpoint']!=weights[name] or digest(root/(name+'_text.npy'))!=c['text_sha']:
   raise ValueError('trial manifest mismatch')
  try:
   model=Vision(name,device='cuda' if torch.cuda.is_available() else 'cpu')
   model.encode([Image.new('RGB',(256,256))])
  except RuntimeError:
   model=Vision(name,device='cpu')
  models[name]=model
 cfg['vectors']={}
 for k,i in [('lamp',2),('neg',6)]:
  path=root/(k+'.npy')
  if digest(path)!=cfg['probes'][k]:raise ValueError('prompt checksum')
  cfg['vectors'][i]=np.load(path,allow_pickle=False)
 return cfg,models

def predict(raw,cfg,models):
 result=dict(status='ok',model_id='clip-b32-mobileclip-s0-test',checkpoint_sha256=digest(root/'trial.json'),
  suggested_category=None,raw_score=None,review_required=True,experimental=True)
 try:im=prep(raw)
 except ValueError:return dict(result,error_code='image_quality')
 def run(name):
  m=models[name];c=cfg[name]
  x=m.encode([im])
  s=scores(x,m.text,c['expanded'],c['alpha'])
  if name=='clip':s=supplement(s,x,cfg['vectors'])
  if not np.isfinite(s).all():raise ValueError('invalid scores')
  pred,gaps=decide(s,c)
  return int(pred[0]),int((s-np.array(c['offset'])).argmax())
 a,top=run('clip')
 if a==6:return dict(result,error_code='unknown')
 b,_=run('mobile')
 if a==7:
  if b!=top:return dict(result,error_code='uncertain')
  a=b
 if b<6 and b!=a:return dict(result,error_code='disagreement')
 return dict(result,suggested_category=keys[a])

if __name__=='__main__':
 cfg,models=load()
 print(json.dumps({'ready':True,'devices':{n:m.device for n,m in models.items()}}),flush=True)
 for line in sys.stdin:
  try:
   raw=Path(json.loads(line)).read_bytes()
   response=predict(raw,cfg,models)
  except Exception:
   response=dict(status='unavailable',raw_score=None,review_required=True,suggested_category=None)
  print(json.dumps(response,allow_nan=False),flush=True)
