from pathlib import Path
import json,csv,numpy as np
from scipy.stats import binomtest
from sklearn.metrics import precision_recall_fscore_support,confusion_matrix
from inference import Diagnostic,preprocess
m=Diagnostic();cfg=m.cfg
labels=cfg['labels']
rows=list(csv.DictReader(open('split.csv',encoding='utf8')))
def score(part):
 a=[r for r in rows if r['split']==part]
 return a,np.array([labels.index(r['label']) for r in a]),np.vstack([m.session.run(None,{'image':preprocess(Path(r['path']).read_bytes())})[0] for r in a])
a,y,v=score('cal')
# Retain V4's minimum. Only tighten the classes that produced background errors.
thresholds=[.4]*7
for p in v[y==6]:
 j=p.argmax()
 if j<6:thresholds[j]=max(thresholds[j],float(p[j])+.001)
def evaluate(a,y,v):
 p=v.argmax(1)
 p[(p!=6)&(v.max(1)<np.array(thresholds)[p])]=7
 pr,re,f,n=precision_recall_fscore_support(y,p,labels=range(7),zero_division=0)
 good=y==p;fa=(p[y==6]<6);accepted=p<6
 def ci(x):return list(binomtest(int(x.sum()),len(x)).proportion_ci())
 return dict(n=len(p),accuracy=good.mean(),accuracy_CI=ci(good),macro=f.mean(),min_civic=float(min(f[:6])),garbage=re[1],false_accept=fa.mean(),false_CI=ci(fa),coverage=accepted.mean(),abstain=(p==7).mean(),accepted_accuracy=good[accepted].mean() if accepted.any() else None,per_class={k:[int(n[i]),pr[i],re[i],f[i]] for i,k in enumerate(labels)},matrix=confusion_matrix(y,p,labels=range(8))[:7].tolist(),errors=[[r['id'],labels[t],(labels+['abstain'])[j]] for r,t,j in zip(a,y,p) if t!=j])
c=evaluate(a,y,v)
v=evaluate(*score('val'))
Path('category-calibration.json').write_text(json.dumps(dict(thresholds=thresholds,calibration=c,validation=v),indent=2))
print(thresholds,c['macro'],v['accuracy'],v['macro'],v['false_accept'],v['errors'])
cfg['thresholds']=thresholds
cfg.setdefault('global_validation',cfg.get('validation'))
cfg['validation']=v
Path('onnx.json').write_text(json.dumps(cfg,indent=2))
