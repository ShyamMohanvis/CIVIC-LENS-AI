from supervised_model import *
from mvp_train import C,net,O,D
import csv
def prepare():
 a=[r for r in csv.DictReader(open(D/'priority_review.csv',encoding='utf-8-sig')) if r['category']in ('electricity','water')]
 assert len(a)==34
 # Review order is frozen here only to curate training references.
 selected=[0,5,6,7,8,9,10,12,13,16,18,19,20,21,22,24,25,27,29,31,33]
 ids=json.loads((O/'split.json').read_text())
 pool=[r for r in csv.DictReader(open(D/'dataset_manifest.csv',encoding='utf-8-sig')) if ids.get(r['sha256'])=='train' and r['category']=='background']
 refs=[a[i] for i in selected]
 assert len({r['event_id']for r in refs})==len(refs)
 (O/'provisional.json').write_text(json.dumps([dict(sha=r['sha256'],source=r['source_url'],hint=r['category'],use='provisional' if i in selected else 'hold: alternate view or unclear cause') for i,r in enumerate(a)],indent=1))
 banks={}
 for name in ('clip','mobile'):
  with np.load(D/'features'/(name+'.npz'))as z:d=dict(zip(z['keys'],z['vec']))
  for k,source in [('water',refs),('electricity',refs),('background',pool)]:
   v=np.stack([d[r['sha256']]for r in source if r['category']==k]).mean(0)
   banks[name+k]=v/np.linalg.norm(v)
 np.savez(O/'refs.npz',**banks)
 cfg=json.loads((O/'benchmark.json').read_text());cfg['refs']=sha(O/'refs.npz')
 (O/'bundle.json').write_text(json.dumps(cfg,indent=2))
class Advisor:
 def __init__(self):
  cfg=json.loads((O/'bundle.json').read_text());p=O/(cfg['pick']+'.pt')
  if sha(p)!=cfg['sha'] or sha(O/'refs.npz')!=cfg['refs']:raise ValueError('model integrity')
  state=torch.load(p,map_location='cpu',weights_only=True)
  assert state['classes']==C
  self.model=net(cfg['pick']);self.model.load_state_dict(state['net']);self.model.eval()
  self.head=nn.Linear(len(state['mean']),5);self.head.load_state_dict(state['head'])
  self.s=state
  with np.load(O/'refs.npz')as bank:self.bank=dict(bank)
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
if __name__=='__main__':prepare();Advisor()

