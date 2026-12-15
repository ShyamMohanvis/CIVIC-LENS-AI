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
if __name__=='__main__':
 data=np.load('mobile.npz')
 assert list(data['ids'])==[r['sha256'] for r in ds]
 assert len(set(data['ids']))==len(ds)
 assert len(set(r['group'] for r in ds))==sum(len(set(ds[i]['group'] for i in g)) for g in (tr,cal,val,[i for i,r in enumerate(ds) if r["split"]=="challenge"]))
 a=data['features'];x=a[:,0];assert np.max(np.triu(x@x.T,1))<=.91
 log=[];best=None
 for C in [3,10,30,100]:
  head=LogisticRegression(C=C,class_weight='balanced',max_iter=500).fit(a[tr].reshape(2*len(tr),-1),np.repeat(y[tr],2))
  for t in [.4,.45,.5,.55,.6,.7]:
   q=stats(y[cal],head.predict_proba(x[cal]),t)
   key=(q['false_accept']<=.05,q['macro'],q['min_civic'],q['coverage'])
   log.append(dict(C=C,t=t,macro=q['macro'],minimum=q['min_civic'],coverage=q['coverage'],false_accept=q['false_accept']))
   if best is None or key>best[0]:best=(key,head,C,t)
 _,head,C,t=best
 joblib.dump(dict(head=head,name='mobile_linear',C=C,threshold=t,labels=LABELS),'mobile.joblib')
 write('calibration.csv',log)
 prior=joblib.load('../classifier_v4/mobile.joblib')
 for name,m,threshold in [('prior',prior['head'],prior['threshold']),('current',head,t)]:
  q=stats(y[val],m.predict_proba(x[val]),threshold)
  Path(name+'.json').write_text(json.dumps(q,indent=2))
  print(name,C,threshold,q['macro'],q['accuracy'],q['false_accept'])
 write('counts.csv',[dict(label=l,**{p:sum(r['label']==l and r['split']==p for r in ds) for p in ['train','cal','val']}) for l in LABELS])
