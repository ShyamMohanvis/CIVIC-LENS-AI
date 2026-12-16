from vision import *
def decide(s,cfg):
 s=s-np.array(cfg['offset'])
 pred=s.argmax(1)
 gaps=np.sort(s,axis=1)[:,-1]-np.sort(s,axis=1)[:,-2]
 rejected=(s.max(1)<cfg['floor'])|(gaps<cfg['margin'])
 pred[(pred!=6)&rejected]=7
 return pred,gaps
def stats(y,p):
 cm=np.bincount(8*y+p,minlength=56).reshape(7,8)
 f=2*np.diag(cm)/(cm.sum(1)+cm.sum(0)[:7]).clip(1)
 accepted=p<6
 return dict(n=len(y),correct=int((p==y).sum()),accuracy=float((p==y).mean()),macro=float(f.mean()),f1=f.tolist(),fa=int(accepted[y==6].sum()),neg=int((y==6).sum()),accepted=int(accepted.sum()),right=int((accepted & (p==y)).sum()),rejected=int((p==7).sum()),matrix=cm.tolist())
if __name__=='__main__':
 rows=data()
 y=np.array([labels.index(r['label']) for r in rows])
 ix={k:np.where([r['split']==k for r in rows])[0] for k in ['train','cal','val','challenge']}
 train,cal=ix['train'],ix['cal']
 report={};candidates=[]
 for name in ['clip','mobile']:
  z=np.load(root/(name+'.npz'))
  assert list(z['ids'])==[r['sha256'] for r in rows]
  path=root/(name+'_text.npy')
  text=np.load(path)
  best=None
  for expanded in [True,False]:
   for alpha in [.0,.6]:
    s=scores(z['x'],text,expanded,alpha)
    # Compare class offsets using background-only development scores.
    avg=s[train[y[train]==6]].mean(0)
    for factor in [0,.5,1]:
     offset=(avg-avg.mean())*factor
     for floor in [.19,.22,.24,.26]:
      for margin in [.008,.012,.015,.02,.03,.04,.05,.06]:
       cfg=dict(model=name,expanded=expanded,alpha=alpha,offset=offset.tolist(),floor=floor,margin=margin)
       pred,gaps=decide(s,cfg);pred[~z['good']]=7
       a=stats(y[train],pred[train]);b=stats(y[cal],pred[cal])
       rank=(b['fa']==0,a['fa']<=3,min(a['macro'],b['macro']),a['macro']+b['macro'],b['right'],a['right'])
       if best is None or rank>best[0]:best=(rank,cfg,pred,gaps)
       if not expanded and alpha==.6 and not factor and floor==.19 and margin==.015:
        report[name+'_baseline']={k:stats(y[i],pred[i]) for k,i in ix.items()}
  rank,cfg,pred,gaps=best
  cfg.update(text_sha=digest(path),checkpoint=weights[name],approved=False)
  candidates.append((rank,name,cfg))
  report[name]={k:stats(y[i],pred[i]) for k,i in ix.items()}
  report[name]['config']=cfg
  report[name]['decisions']=[dict(id=r['id'],split=r['split'],actual=labels[a],prediction=(labels+['abstain'])[b],gap=float(g)) for r,a,b,g in zip(rows,y,pred,gaps)]
 chosen=max(candidates,key=lambda t:t[0])[2]
 (root/'config.json').write_text(json.dumps(chosen,indent=2))
 (root/'metrics.json').write_text(json.dumps(report,indent=2))
 for name,d in report.items():
  print(name,[(k,d[k]['correct'],round(d[k]['macro'],3),d[k]['fa'],d[k]['accepted']) for k in ix])
 print(chosen)
