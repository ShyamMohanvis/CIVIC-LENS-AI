from inference import Diagnostic,preprocess
import csv,json,hashlib
from pathlib import Path
ds=list(csv.DictReader(open('split.csv',encoding='utf8')))
def group(split):return {r['group'] for r in ds if r['split']==split}
assert not group('challenge') & (group('train') | group('cal') | group('val'))
assert len(ds)==len(set(r['sha256'] for r in ds))
m=Diagnostic()
assert m.session and not m.cfg['approved']
labels=m.cfg['labels']
report={}
for split in ['val','challenge']:
 matrix=[[0]*8 for _ in labels]
 errors=[]
 for r in ds:
  if r['split']!=split:continue
  raw=Path(r['path']).read_bytes()
  assert hashlib.sha256(raw).hexdigest()==r['sha256']
  p=m.session.run(None,{'image':preprocess(raw)})[0][0]
  k=int(p.argmax())
  if k<6 and p[k]<m.cfg['threshold']:k=7
  assert m.predict(raw)['category']==(labels[k] if k<6 else None)
  y=labels.index(r['label'])
  matrix[y][k]+=1
  if k!=y:errors.append([r['id'],labels[y],(labels+['abstain'])[k]])
 f=[]
 for i,row in enumerate(matrix):
  f.append(2*row[i]/(sum(row)+sum(r[i] for r in matrix)) if sum(row) else None)
 a=sum(row[i] for i,row in enumerate(matrix))/sum(map(sum,matrix))
 report[split]=dict(matrix=matrix,accuracy=a,f1=f,macro=sum(f)/7 if None not in f else None,errors=errors)
 print(split,a,f,errors)
assert matrix and report['val']['matrix']==m.cfg['validation']['matrix']
Path('replay.json').write_text(json.dumps(report,indent=2))
