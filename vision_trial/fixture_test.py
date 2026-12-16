from worker import *
torch.set_num_threads(4)
cfg,models=load()
import api
records=[]
def check(path,n):
 raw=path.read_bytes()
 im=prep(raw)
 g=np.asarray(im.convert('L').resize((96,96)))
 t=dict(size=im.size,mean=float(g.mean()),std=float(g.std()))
 result=predict(raw,cfg,models,t)
 row=dict(id=n,sha256=hashlib.sha256(raw).hexdigest(),suggestion=result['suggested_category'],reason=result.get('error_code'),trace=t)
 records.append(row)
 return row
for p,n in json.loads(Path('pool.json').read_text()):
 r=check(Path(p),n)
 print(n,r['suggestion'],r['reason'],flush=True)
for i,r in enumerate(csv.DictReader(open('last.csv',encoding='utf8'))):
 if i in [0,1,2,14,43]:
  row=check(Path(r['path']),'f'+str(i))
  print(i,row['suggestion'],row['trace'],flush=True)
for row,old in zip(data(),api.pred):
 if row['split'] not in ('challenge','val'):continue
 r=check(repo/'classifier_v6'/row['path'],row['id'])
 assert api.mapping.get(old['prediction'])==r['suggestion'],row['id']
Path('fixture-trace.json').write_text(json.dumps(records,indent=2))
