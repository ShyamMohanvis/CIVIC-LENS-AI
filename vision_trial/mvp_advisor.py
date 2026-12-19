from supervised_model import *
from mvp_train import C,net,O
class Advisor:
 def __init__(self,local=False):
  cfg=json.loads((O/'bundle.json').read_text());p=O/(cfg['pick']+'.pt')
  if sha(p)!=cfg['sha'] or sha(O/'refs.npz')!=cfg['refs']:raise ValueError('model integrity')
  state=torch.load(p,map_location='cpu',weights_only=True)
  assert state['classes']==C
  self.model=net(cfg['pick']);self.model.load_state_dict(state['net']);self.model.eval()
  self.head=nn.Linear(len(state['mean']),5);self.head.load_state_dict(state['head'])
  self.s=state
  with np.load(O/'refs.npz')as bank:self.bank={k:bank[k] for k in bank.files if not local or k.startswith("clip")}
 @torch.inference_mode()
 def combine(self,im,features,first,second,result,trace):
  s=self.s
  f=self.model(transform(letterbox(im))[None])
  prob=(self.head((f-s['mean'])/s['sd'])/s['temp']).softmax(1)[0]
  if not torch.isfinite(prob).all():raise ValueError('invalid confidence')
  k=C[int(prob.argmax())];conf=float(prob.max())
  votes=[]
  for name in ('clip','mobile'):
   scores={t:float(features[name][0]@self.bank[name+t])for t in ['water','electricity','background']}
   votes.append(max(scores,key=scores.get))
  current=result['suggested_category']
  if trace is not None:trace['advisor']=dict(cnn=k,p=conf,votes=votes)
  result['model_id']='mvp5-mobile-dual-clip'
  if current:
   # Defer conflicting evidence on marginal semantic matches.
   if current in C and k!=current and conf>.98 and first.argmax()!=second.argmax():
    return dict(result,suggested_category=None,error_code='disagreement')
   return result
  if result.get('error_code')!='uncertain':return result
  from vision import keys
  t=keys[int(first.argmax())]
  if second.argmax()!=first.argmax() or not t:return result
  if (t in ('water','electricity') and votes==[t,t] and (k=='background' or conf<.75)) or (t==k and conf>.95):
   result.pop('error_code',None);result['suggested_category']=t
  return result
