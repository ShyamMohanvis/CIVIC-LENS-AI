from calibrate import *
rows=data()
y=np.array([labels.index(r['label']) for r in rows])
report=json.load(open('metrics.json'))
def values(name):
 c=report[name]['config']
 x=np.load(name+'.npz')['x'];text=np.load(name+'_text.npy')
 s=scores(x,text,c['expanded'],c['alpha'])
 if name=='clip':s=supplement(s,x,{2:np.load('lamp.npy'),6:np.load('neg.npy')})
 return decide(s,c)[0],(s-np.array(c['offset'])).argmax(1)
a,aa=values('clip');b,bb=values('mobile')
for policy,q in [('primary',a),('agreement_backoff',np.where((a==7)&(b==aa),b,a)),('reject_conflicts',np.where((a<6)&(b<6)&(a!=b),7,np.where((a==7)&(b==aa),b,a)))]:
 print(policy)
 for k in ['train','cal','val','challenge']:
  mask=np.array([r['split']==k for r in rows])
  st=stats(y[mask],q[mask]);print(k,st['correct'],st['fa'],st['right'],st['accepted'],round(st['macro'],3))

out={k:report[k]['config'] for k in ['clip','mobile']}
out['policy']='confirm_uncertain_top_only'
out['approved']=False
out['probes']={k:digest(Path(k+'.npy')) for k in ['lamp','neg','context','contrast','contrast_mobile','housing_clip','housing_mobile','flow_clip','flow_mobile','outdoor_clip','outdoor_mobile','context24_clip','context24_mobile','detail_clip','detail_mobile']}
Path('trial.json').write_text(json.dumps(out,indent=2))
result={}
for k in ['train','cal','val','challenge']:
 mask=np.array([r['split']==k for r in rows])
 result[k]=stats(y[mask],q[mask])
result['decisions']=[dict(id=r['id'],prediction=(labels+['abstain'])[i],truth=r['label'],split=r['split']) for r,i in zip(rows,q)]
Path('combined.json').write_text(json.dumps(result,indent=2))
