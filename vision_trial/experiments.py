from calibrate import *
import open_clip
assert digest(v3/'clip.pt')==weights['clip']
model=open_clip.load_openai_model(str(v3/'clip.pt'),device='cpu',precision='fp32').eval()
phrases=['a normal street light against a clear sky, with both globes intact','a working lamp on an outdoor light pole at night','a bridge crossing a river or highway seen from the side','a closed utility access cover in the pavement','a painted line, road marking, or white arrow on asphalt','a road or railway tunnel seen from the entrance','a repaired flat patch of asphalt on a road','an ordinary building or intact brick wall','a wet street after rain','an empty clean urban street scene']
with torch.inference_mode():
 neg=torch.nn.functional.normalize(model.encode_text(open_clip.get_tokenizer('ViT-B-32')(['a photograph of '+s for s in phrases])).float()).numpy()
np.save('neg.npy',neg);Path('neg.json').write_text(json.dumps(phrases))
cfg=json.loads(Path('trial.json').read_text());rows=data();y=np.array([labels.index(r['label']) for r in rows])
def model_scores(name):
 c=cfg[name]
 return scores(np.load(name+'.npz')['x'],np.load(name+'_text.npy'),c['expanded'],c['alpha'])
s=model_scores('clip');b=decide(model_scores('mobile'),cfg['mobile'])[0]
def combined(s):
 p=decide(s,cfg['clip'])[0]
 return np.where((p<6)&(b<6)&(p!=b),7,np.where((p==7)&(b==s.argmax(1)),b,p))
def similarity(file):
 q=np.sort(np.load('clip.npz')['x']@np.load(file).T,axis=1)
 return .6*q[:,-1]+.4*q[:,-2:].mean(1)
lamp=similarity('lamp.npy');neg=similarity('neg.npy')
out={}
for use_lamp in [False,True]:
 for use_neg in [False,True]:
  z=s.copy()
  if use_lamp:z[:,2]=np.maximum(z[:,2],lamp)
  if use_neg:z[:,6]=np.maximum(z[:,6],neg)
  pred=combined(z);report={}
  for k in ['train','cal','val','challenge']:
   mask=np.array([r['split']==k for r in rows]);report[k]=stats(y[mask],pred[mask])
  print(use_lamp,use_neg,[(k,a['correct'],a['fa'],a['accepted'],round(a['macro'],4)) for k,a in report.items()])
  out[str((use_lamp,use_neg))]=report
Path('ablation.json').write_text(json.dumps(out,indent=2))
