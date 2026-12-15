import sys,json,torch,joblib,numpy as np
from pathlib import Path
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix,precision_recall_fscore_support
from sklearn.utils.class_weight import compute_sample_weight
from torch import nn
from scipy.stats import binomtest
sys.path.insert(0,'../classifier_v2')
from kit import LABELS,rows,write
torch.set_num_threads(2)
ds=rows('development.csv')
groups={}
excluded='n11 n40 n171 x9 x41 x54 x65 x86 x92 x135 x197 x161 x166'.split()
for part,ids in [('val','n34 n72 x11 x25 x86 x150 x159 n2 x42 n134 n53 n57 n69 n40 n109 x9 x29 x65 x95 x117 x193'),('cal','n117 x19 x92 x153 x53 n103 x112 n54 n58 n61 n163 n165 n189 x6 x48 x72 x114 x135 x188')]:
 for r in ds:
  if r['id'] not in excluded and r['id'] in ids.split(): assert groups.setdefault(r['group'],part)==part
for r in ds:r['split']='exclude' if r['id'] in excluded else groups.get(r['group'],'train')
write('split.csv',ds)
tr,cal,val=[np.array([i for i,r in enumerate(ds) if r['split']==k]) for k in ('train','cal','val')]
y=np.array([LABELS.index(r['label']) for r in ds])
for ix in (tr,cal,val):print(len(ix),np.bincount(y[ix],minlength=7))
def stats(y,p,t):
 pred=p.argmax(1);pred[(pred!=6)&(p.max(1)<t)]=7
 pr,re,f,s=precision_recall_fscore_support(y,pred,labels=range(7),zero_division=0)
 a=pred<6;right=pred==y;fa=a[y==6]
 def ci(k,n):return list(binomtest(int(k),int(n)).proportion_ci())
 return dict(n=len(y),accuracy=right.mean(),accuracy_CI=ci(right.sum(),len(y)),macro=float(f.mean()),min_civic=float(min(f[:6])),garbage=re[1],false_accept=fa.mean(),false_CI=ci(fa.sum(),len(fa)),coverage=a.mean(),abstain=(pred==7).mean(),accepted_accuracy=right[a].mean() if a.any() else None,per_class={k:[int(s[j]),pr[j],re[j],f[j]] for j,k in enumerate(LABELS)},matrix=confusion_matrix(y,pred,labels=range(8))[:7].tolist())
def predict(obj,x):
 if isinstance(obj,tuple):
  gate,civic=obj;p=gate.predict_proba(x)[:,1:];return np.hstack([civic.predict_proba(x)*(1-p),p])
 if isinstance(obj,nn.Module):return obj(torch.tensor(x)).detach().softmax(-1).numpy()
 return obj.predict_proba(x)
def fit(x,y,kind,c):
 def lr(x,y):return LogisticRegression(C=c,max_iter=500,class_weight='balanced').fit(x,y)
 if kind=='hier':return lr(x,y==6),lr(x[y!=6],y[y!=6])
 if kind=='linear':return lr(x,y)
 torch.manual_seed(913);m=nn.Sequential(nn.Linear(x.shape[1],32),nn.ReLU(),nn.Dropout(.3),nn.Linear(32,7))
 opt=torch.optim.AdamW(m.parameters(),lr=.005,weight_decay=.01)
 w=torch.tensor(compute_sample_weight('balanced',y),dtype=torch.float)
 for epoch in range(40):
  opt.zero_grad();loss=(nn.functional.cross_entropy(m(torch.tensor(x)),torch.tensor(y,dtype=torch.long),reduction='none')*w).mean()
  loss.backward();opt.step()
 return m.eval()
def run():
 report={};summary=[]
 for model in ['mobile','clip']:
  data=np.load(model+'.npz');assert list(data['ids'])==[r['sha256'] for r in ds]
  feat=data['features'];v=feat[:,0]
  for i,j in zip(*np.where(np.triu(v@v.T,1)>.91)):
   assert 'exclude' in (ds[i]['split'],ds[j]['split']) or ds[i]['split']==ds[j]['split']
  best=(-1,)
  for kind,c in [('linear',1),('linear',10),('mlp',1),('hier',1),('hier',10)]:
   m=fit(feat[tr].reshape(len(tr)*2,-1),np.repeat(y[tr],2),kind,c)
   prob=predict(m,v[cal]);grid=[]
   for t in [0,.18,.2,.25,.3,.4,.5,.6,.7,.8,.9]:
    a=stats(y[cal],prob,t)
    grid.append(((a['false_accept']<=.05,a['macro'],a['accuracy']),t))
   _,t=max(grid,key=lambda g:g[0])
   q=stats(y[val],predict(m,v[val]),t);name=model+'_'+kind+str(c)
   report[name]=dict(threshold=t,calibration=stats(y[cal],prob,t),validation=q)
   summary.append(dict(model=name,threshold=t,**{k:v for k,v in q.items() if not isinstance(v,(list,dict))}))
   if q['macro']>best[0]:best=(q['macro'],name,m,t)
  print('best',best[:2]);joblib.dump(dict(head=best[2],name=best[1],threshold=best[3],labels=LABELS),model+'.joblib')
 Path('metrics.json').write_text(json.dumps(report,indent=2));write('comparison.csv',summary)
if __name__=='__main__':run()
