from calibrate import *
import open_clip
assert digest(v3/'clip.pt')==weights['clip']
model=open_clip.load_openai_model(str(v3/'clip.pt'),device='cpu',precision='fp32').eval()
phrases=['a horizontal streetlight knocked down along the curb of a residential street','a streetlight with a missing lamp on one arm and loose electrical wires','a broken decorative street lamp with a dangling cable','a fallen metal lamp pole stretched along the sidewalk in front of parked cars','a smashed outdoor lamp with the bulb and glass missing']
with torch.inference_mode():
 vectors=torch.nn.functional.normalize(model.encode_text(open_clip.get_tokenizer('ViT-B-32')(['a photograph of '+s for s in phrases])).float()).numpy()
np.save('lamp.npy',vectors)
rows=data()
y=np.array([labels.index(r['label']) for r in rows])
config=json.loads(Path('trial.json').read_text())
def scores_for(name):
 c=config[name]
 return scores(np.load(name+'.npz')['x'],np.load(name+'_text.npy'),c['expanded'],c['alpha'])
s=scores_for('clip')
b=decide(scores_for('mobile'),config['mobile'])[0]
def combined(s):
 p=decide(s,config['clip'])[0]
 return np.where((p<6)&(b<6)&(p!=b),7,np.where((p==7)&(b==s.argmax(1)),b,p))
base_pred=combined(s)
sim=np.sort(np.load('clip.npz')['x']@vectors.T,axis=1)
lamp=.6*sim[:,-1]+.4*sim[:,-2:].mean(1)
trial=s.copy();trial[:,2]=np.maximum(trial[:,2],lamp)
pred=combined(trial)
for subset in ['train','cal','val','challenge']:
 ix=np.array([r['split']==subset for r in rows])
 print(subset,stats(y[ix],pred[ix])['macro'],[(rows[i]['id'],int(y[i]),int(base_pred[i]),int(pred[i])) for i in np.where(ix & (pred!=base_pred))[0]])
Path('lamp.json').write_text(json.dumps(phrases))
