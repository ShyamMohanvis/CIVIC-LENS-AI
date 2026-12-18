import numpy as np,json,csv,sys
from pathlib import Path
labels=list(json.load(open('prompts.json')))
def measure(rows,settings):
 mat=np.zeros((7,8),int)
 for r,o in rows:
  s=o['scores'];p=7
  if s is not None:
   i=int(np.argmax(s))
   if i==6:p=6
   elif s[i]>=settings['floor'] and s[i]-sorted(s)[-2]>=settings['margin']:p=i
  mat[labels.index(r['label']),p]+=1
 n=int(mat.sum());tp=mat.diagonal();rec=tp/np.maximum(1,mat.sum(1));prec=tp/np.maximum(1,mat.sum(0)[:7]);f=2*tp/np.maximum(1,mat.sum(0)[:7]+mat.sum(1))
 accepted=int(mat[:,:6].sum())
 return dict(n=n,accuracy=float(tp.sum()/n),macroF1=float(f.mean()),macroF1_civic=float(f[:6].mean()),min_civic_F1=float(f[:6].min()),garbage_recall=float(rec[1]),unknown_false_acceptance=float(mat[6,:6].sum()/mat[6].sum()),coverage=accepted/n,abstention=float(mat[:,7].sum()/n),accepted_accuracy=float(tp[:6].sum()/accepted) if accepted else None,per_class={k:dict(n=int(mat[j].sum()),precision=float(prec[j]),recall=float(rec[j]),f1=float(f[j])) for j,k in enumerate(labels)},matrix=mat.tolist())
data=list(csv.DictReader(open('evaluation.csv',encoding='utf8')))
for m in sys.argv[1:]:
 res=json.load(open(m+'.results'));rr=list(zip(data,res['outputs'],strict=True))
 assert all(r['id']==o['id'] for r,o in rr)
 cal=[p for p in rr if p[0]['split']=='calibration'];ev=[p for p in rr if p[0]['split']=='diagnostic']
 grid=[]
 for f in [.15,.17,.19,.21,.23,.25,.27]:
  for margin in [0,.005,.01,.015,.02,.03,.04,.06,.08]:
   cfg=dict(floor=f,margin=margin);q=measure(cal,cfg)
   grid.append(((q['unknown_false_acceptance']<=.05,q['macroF1'],q['accuracy'],q['coverage']),cfg))
 cfg=max(grid,key=lambda x:x[0])[1]
 Path(m+'.config.json').write_text(json.dumps(cfg))
 result=dict(settings=cfg,resources=res['resources'],cal_default=measure(cal,dict(margin=.015,floor=.19)),cal_selected=measure(cal,cfg),diagnostic=measure(ev,cfg))
 Path(m+'.metrics.json').write_text(json.dumps(result,indent=2))
 with open(m+'.matrix.csv','w',newline='') as file:
  w=csv.writer(file);w.writerow(['actual']+labels+['abstain'])
  for k,row in zip(labels,result['diagnostic']['matrix']):w.writerow([k]+row)
 print(m,cfg,result['cal_default']['macroF1'],result['cal_selected']['macroF1'],{k:v for k,v in result['diagnostic'].items() if k not in ['matrix','per_class']})
