from pathlib import Path
import json,hashlib
def read(n):return json.loads(Path(n+'.json').read_text())
dev=read('repaired17');audit=read('audit_final');baseline=read('audit3')
assert len(dev)==60 and all(x['api'] and x['browser'] and x['ui_consistent'] for x in dev)
assert [r['id'] for r in dev[9:]]==[r['id'] for r in read('extended24')]
assert len(audit)==len(baseline)==207
changes=[]
for x,y in zip(baseline,audit):
 assert x['id']==y['id'] and x['expected']==y['expected']
 if x['now']!=y['now']:
  changes.append([x['id'],x['now'],y['now']])
  assert y['now']==y['expected']
cols=['pothole','garbage','electricity','water','open_manhole','infrastructure',None]
def score(rows):
 cm=[[0]*7 for _ in cols]
 for r in rows:cm[cols.index(r['expected'])][cols.index(r['observed'])]+=1
 f=[];hits=0
 for i,n in enumerate(cols):
  tp=cm[i][i];total=sum(cm[i]);pred=sum(x[i] for x in cm)
  f.append(dict(category=n or 'background',correct=tp,n=total,predicted=pred,f1=2*tp/(total+pred)))
  hits+=tp
 return dict(n=len(rows),correct=hits,accuracy=hits/len(rows),macro_six=sum(x['f1'] for x in f[:6])/6,macro_seven=sum(x['f1'] for x in f)/7,background_false_accept=1-f[-1]['correct']/f[-1]['n'],classes=f,confusion=cm)
s=read('predictions17')
assert len(s)==80 and [x['id'] for x in s]==[x['id'] for x in read('screen17')]
cfg=hashlib.sha256(Path('trial.json').read_bytes()).hexdigest()
assert all(r['config']==cfg for r in s)
assert all(r['response']['checkpoint_sha256']==cfg for r in dev if r['case'] not in [20,23])
for k,h in read('trial')['probes'].items():assert hashlib.sha256(Path(k+'.npy').read_bytes()).hexdigest()==h
summary=dict(development=51,additional=9,replays=len(audit),changes=changes,cross_dataset=score(s),archive=score([dict(expected=r['expected'],observed=r['now']) for r in audit if r['split']!='lamp']),release=False)
Path('metrics17.json').write_text(json.dumps(summary,indent=2))
print(changes)
for key in ['cross_dataset','archive']:
 d=summary[key]
 print(key,d['correct'],d['n'],d['macro_six'],d['macro_seven'],d['background_false_accept'])
 print([(x['category'],x['correct'],x['n'],round(x['f1'],3)) for x in d['classes']])
