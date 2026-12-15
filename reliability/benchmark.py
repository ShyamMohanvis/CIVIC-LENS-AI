import os,sys,time,json,csv,hashlib,random
from pathlib import Path
out=Path(__file__).resolve().parent
os.chdir(out.parent/'classifier_v3')
sys.path.insert(0,str(Path.cwd()))
from engine import Engine,torch,decode,np
from sklearn.svm import SVC
from sklearn.metrics import f1_score,confusion_matrix
root=out.parent/'classifier_v6'
rows=list(csv.DictReader(open(root/'split.csv',encoding='utf8')))
labels=json.loads((root/'onnx.json').read_text())['labels']
y=np.array([labels.index(r['label']) for r in rows])
mask=lambda k:np.array([r['split']==k for r in rows])
tr=mask('train')
assert len(set(r['sha256'] for r in rows))==len(rows)
assert len(set(r['group'] for r in rows))==sum(len(set(r['group'] for r in rows if r['split']==k)) for k in ['train','cal','val','challenge'])
rng=random.Random(913)
balanced=sum([rng.sample(list(np.where(y==i)[0]),5) for i in range(7)],[])
rng.shuffle(balanced)
with (out/'blind.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['photo','label','uncertain','reviewer'])
 for i in balanced:
  r=rows[i];b=(root/r['path']).read_bytes()
  assert hashlib.sha256(b).hexdigest()==r['sha256']
  name=r['sha256'][:16]+'.jpg'
  im=decode(b).convert('RGB');im.thumbnail((1280,1280));im.save(out/name,quality=93,exif=b'')
  w.writerow([name,'','',''])
data=np.load(root/'mobile.npz')
assert list(data['ids'])==[r['sha256'] for r in rows]
features={'MobileNetV3':data['features'][:,0]}
cache=out/'s0.npz'
if not cache.exists():
 m=Engine('mobile');device='cpu'
 net=m.net.eval().to(device)
 vectors=[];t=time.perf_counter()
 with torch.inference_mode():
  for i in range(0,len(rows),4):
   batch=[]
   for r in rows[i:i+4]:
    b=(root/r['path']).read_bytes();assert hashlib.sha256(b).hexdigest()==r['sha256']
    batch.append(m.pre(decode(b)))
   v=net(torch.stack(batch).to(device))
   if isinstance(v,dict):v=v['logits']
   if isinstance(v,tuple):v=v[0]
   vectors.extend(torch.nn.functional.normalize(v.float()).cpu().numpy())
 np.savez(cache,x=vectors,ids=data['ids']);print(device,time.perf_counter()-t,flush=True)
s0=np.load(cache);assert np.array_equal(s0['ids'],data['ids'])
features['MobileCLIP-S0']=s0['x']
def metric(p,k):
 a=y[mask(k)];b=p[mask(k)];matrix=confusion_matrix(a,b,labels=range(7))
 return dict(n=len(a),accuracy=float(np.mean(a==b)),macro=float(f1_score(a,b,average='macro')) if len(set(a))==7 else None,f1=f1_score(a,b,labels=range(7),average=None,zero_division=0).tolist(),false_accept=float(np.mean(b[a==6]!=6)),matrix=matrix.tolist())
models={}
for name,x in features.items():
 means=np.stack([x[tr & (y==i)].mean(0) for i in range(7)])
 models[name+' centroid']=(x@(means/np.linalg.norm(means,axis=1,keepdims=True)).T).argmax(1)
 models[name+' SVM']=SVC(kernel='linear',C=3,class_weight='balanced').fit(x[tr],y[tr]).predict(x)
def key(k):
 m=metric(models[k],'cal')
 return (m['false_accept']<=.05,m['macro'],min(m['f1']))
chosen=max(models,key=key)
result={'labels':labels,'chosen_on_calibration':chosen,'approved':False}
for k,p in models.items():
 result[k]={s:metric(p,s) for s in ['cal','val','challenge']}
 print(k,[(s,m['accuracy'],m['macro'],m['false_accept']) for s,m in result[k].items()])
(out/'benchmark.json').write_text(json.dumps(result,indent=2))

