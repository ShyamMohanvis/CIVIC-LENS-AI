"""Local test worker. One request in flight, no images or paths in output."""
from calibrate import decide
import specialist,regional
from vision import *

def load(local=False):
 cfg=json.loads((root/'trial.json').read_text())
 if cfg['approved'] is not False or cfg['policy']!='confirm_uncertain_top_only':
  raise ValueError('unexpected policy')
 models={}
 for name in (('clip',) if local else ('clip','mobile')):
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
 path=root/'context.npy'
 if digest(path)!=cfg['probes']['context']:raise ValueError('fixture checksum')
 cfg['fixture']=np.load(path,allow_pickle=False)
 for key in ('contrast','contrast_mobile','housing_clip','housing_mobile','flow_clip','flow_mobile','outdoor_clip','outdoor_mobile','context24_clip','context24_mobile','detail_clip','detail_mobile'):
  if local and key.endswith('_mobile'):continue
  path=root/(key+'.npy')
  if digest(path)!=cfg['probes'][key]:raise ValueError('specialist checksum')
  cfg[key]=np.load(path,allow_pickle=False)
 if not local:cfg['paired']={'clip':cfg['contrast'],'mobile':cfg['contrast_mobile']}
 if (root/'mvp5/bundle.json').exists():
  from mvp_advisor import Advisor
  cfg['advisor']=Advisor(local=local)
 return cfg,models

def fixture_check(im,model,vectors,trace):
 # Retain both arm tips. Also require confirmation in a native-aspect detail.
 full=ImageOps.pad(im,(336,336),color=im.resize((1,1)).getpixel((0,0)))
 ends=[ImageOps.fit(im,(336,336),centering=(z,z)) for z in (0,1)]
 z=model.encode([full,*ends])@vectors.T
 if not np.isfinite(z).all():return False
 damage=z[:,:5].max(1)
 intact=z[:,5:10].max(1)
 context=z[:,10:13].max(1)
 distractor=z[:,13:24].max(1)
 if trace is not None:
  trace['full_left_right']=[dict(damage=float(d),intact=float(i),lamp=float(l),other=float(o))
   for d,i,l,o in zip(damage,intact,context,distractor)]
 evidence=(damage>=.30)&(damage-intact>=.015)&(context>=.27)&(context-distractor>=.02)
 return bool(evidence[0] and np.any(evidence[1:] & (damage[1:]-intact[1:]>=.02)))

def predict(raw,cfg,models,trace=None,shadow=None):
 result=dict(status='ok',model_id='clip-b32-mobileclip-s0-test',checkpoint_sha256=digest(root/'trial.json'),
  suggested_category=None,raw_score=None,review_required=True,experimental=True)
 try:im=prep(raw)
 except ValueError:return dict(result,error_code='image_quality')
 # Reject extreme loss of detail independently of semantic scores.
 gray=np.asarray(im.convert('L').resize((256,256)),dtype=float)
 lap=4*gray[1:-1,1:-1]-gray[2:,1:-1]-gray[:-2,1:-1]-gray[1:-1,2:]-gray[1:-1,:-2]
 if lap.std()<2:return dict(result,error_code='image_quality')
 if 'mobile' not in models:
  from local_advisor import suggest
  result['model_id']='clip-b32-mobilenet-local'
  result['suggested_category']=suggest(im,models['clip'],cfg)
  if not result['suggested_category']:result['error_code']='uncertain'
  return result
 if shadow is not None:result["shadow"]=shadow(im)
 features={}
 def run(name):
  m=models[name];c=cfg[name]
  x=m.encode([im])
  features[name]=x
  s=scores(x,m.text,c['expanded'],c['alpha'])
  if name=='clip':s=supplement(s,x,cfg['vectors'])
  if not np.isfinite(s).all():raise ValueError('invalid scores')
  pred,gaps=decide(s,c)
  adjusted=s[0]-np.array(c['offset'])
  if trace is not None:
   trace[name]=dict(scores=adjusted.tolist(),gap=float(gaps[0]),decision=int(pred[0]))
  return int(pred[0]),int(adjusted.argmax()),adjusted
 a,top,first=run('clip')
 target=int(first[:6].argmax())

 b,_,second=run('mobile')
 def contextual(a=a):
  decision=regional.check(im,models,features,cfg,first,second,a,b,target,trace)
  if trace is not None:trace['regional_verdict']=decision
  if isinstance(decision,str):return dict(result,error_code='unknown')
  if decision is not None:return dict(result,suggested_category=keys[decision])
  def unresolved(reason):
   if first[target]>=cfg['clip']['floor'] and (b>=6 or b==target or (target==2 and b==5)):
    if specialist.resolve(im,features,cfg,models,target,trace,b):
     return dict(result,suggested_category=keys[target])
   if reason=='uncertain' and top==2 and b==7 and int(second.argmax())==2 and first[2]>=cfg['clip']['floor'] and second[2]>=cfg['mobile']['floor'] and fixture_check(im,models['clip'],cfg['fixture'],trace):
    return dict(result,error_code='uncertain',margin_only=True)
   return dict(result,error_code=reason)
  if a in (6,7) and b in (6,7,target) and (a==7 or b==target):
   if regional.corroborate(im,models,cfg,target,first,second,trace):
    return dict(result,suggested_category=keys[target])
  if a==6:return unresolved('unknown')
  if top==2:
   if b!=2 and specialist.utility(features,cfg):return dict(result,error_code='uncertain')
   # Distinguish traffic signals and fallen trees from street lighting.
   probes=cfg['fixture']
   center=features['clip'][0]@probes.T
   signal=center[18:24].max()-center[:13].max()
   if trace is not None:trace['signal_margin']=float(signal)
   if signal>=.015:return dict(result,error_code='uncertain')
   if a==7 and b==7 and first[2]>=cfg['clip']['floor'] and center[24:28].max()>=.30:
    full=ImageOps.pad(im,(336,336),color=im.resize((1,1)).getpixel((0,0)))
    pair=np.stack([center,models['clip'].encode([full])[0]@probes.T])
    storm=pair[:,24:28].max(1)
    margin=storm-np.maximum(pair[:,28:].max(1),pair[:,5:24].max(1))
    if trace is not None:trace['storm_margin']=margin.tolist()
    if np.all((storm>=.30)&(margin>=.02)):
     return dict(result,suggested_category=keys[2])
  if a==7:
   if b!=top:
    # Only resolve a margin abstention with streetlight ranked first.
    # Never overrule another civic prediction or a confident rejection.
    if (top==2 and b>=6 and first[2]>=cfg['clip']['floor']
        and second[2]>=cfg['mobile']['floor']
        and second.max()-second[2]<cfg['mobile']['margin']
        and fixture_check(im,models['clip'],cfg['fixture'],trace)):
     return dict(result,suggested_category=keys[2])
    return unresolved('uncertain')
   a=b
  if b<6 and b!=a:return dict(result,error_code='disagreement')
  return dict(result,suggested_category=keys[a])
 

 response=contextual()
 advisor=cfg.get('advisor')
 if advisor is None:return response
 # Only an unresolved margin may be rescued, never a safety veto.
 eligible=response.pop('margin_only',False) or (response.get('error_code')=='uncertain' and a==7 and b==7 and top!=2 and first[top]>=cfg['clip']['floor'] and second[top]>=cfg['mobile']['floor'])
 if response['suggested_category'] is None and not eligible:return response
 return advisor.combine(im,features,first,second,response,trace)

if __name__=='__main__':
 cfg,models=load(local=os.getenv('CIVIC_LOCAL_MODE','run')!='research')
 shadow=None
 if 'advisor' not in cfg and (root/'supervised_lock.json').is_file():
  try:
   from supervised_shadow import optional
   shadow=optional(models['clip'])
  except Exception:
   pass
 print(json.dumps({'ready':True,'devices':{n:m.device for n,m in models.items()}}),flush=True)
 for line in sys.stdin:
  try:
   raw=Path(json.loads(line)).read_bytes()
   response=predict(raw,cfg,models,shadow=shadow)
  except Exception:
   response=dict(status='unavailable',raw_score=None,review_required=True,suggested_category=None)
  print(json.dumps(response,allow_nan=False),flush=True)

