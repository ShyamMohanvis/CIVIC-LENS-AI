from worker import *
from photos24 import payload
import api
cfg,models=load()
out=[]
def run(n,raw,before,truth,split):
 t={};r=predict(raw,cfg,models,t)
 entry=dict(id=n,was=before,now=r['suggested_category'],expected=truth,reason=r.get('error_code'),split=split)
 if before!=entry['now']: print(entry,flush=True)
 out.append(entry)
for row,expected in zip(data(),api.pred):
 raw=(repo/'classifier_v6'/row['path']).read_bytes()
 assert hashlib.sha256(raw).hexdigest()==row['sha256']
 run(row['id'],raw,api.mapping.get(expected['prediction']),api.mapping[row['label']],row['split'])
pool=json.load(open('pool.json'))
fresh=list(csv.DictReader(open('last.csv',encoding='utf8')))
for row in json.load(open('streetlight-results.json'))['browser']:
 n=row.get('index')
 path='original.jpg' if n is None else pool[n][0] if row['kind']=='archive' else fresh[n]['path']
 raw=Path(path).read_bytes()
 assert hashlib.sha256(raw).hexdigest()==row['sha256']
 prior=row['response']['suggested_category']
 run(row['kind']+str(n),raw,prior,'unverified' if row['kind']=='archive' else prior,'lamp')
Path(sys.argv[1]+'.json').write_text(json.dumps(out,indent=2))
print('count',len(out))
