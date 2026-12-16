from hybrid_detector import Hybrid
from detector_bench import *
import api
from vision import repo,data
from roadset import fresh
def archive():
 for r in data():
  raw=(repo/'classifier_v6'/r['path']).read_bytes()
  assert hashlib.sha256(raw).hexdigest()==r['sha256']
  yield r['id'],raw
 pool=read('pool')
 photos=list(csv.DictReader(open('last.csv',encoding='utf8')))
 for r in read('streetlight-results')['browser']:
  n=r.get('index')
  p='original.jpg' if n is None else pool[n][0] if r['kind']=='archive' else photos[n]['path']
  raw=Path(p).read_bytes()
  assert hashlib.sha256(raw).hexdigest()==r['sha256']
  yield r['kind']+str(n),raw
def development():
 for r in read('accept24')+read('extended24'):
  if r['case'] in [20,23]:continue
  yield str(r['case'])+'-'+r['id'],payload(r)
if __name__=='__main__':
 import csv
 model=Hybrid()
 for dataset in sys.argv[1:]:
  inputs={'screen':source,'archive':archive,'development':development,'road':fresh}[dataset]
  out=[];start=time.perf_counter()
  for n,raw in inputs():
   t=time.perf_counter();row=model.predict(raw)
   out.append(dict(id=n,ms=(time.perf_counter()-t)*1000,**row))
   if row['base']!=row['result'] or row['reason']=='error':print(n,row['result'],row['reason'],flush=True)
   if len(out)%25==0:print(dataset,len(out),flush=True)
  stats=dict(duration=time.perf_counter()-start,peak_cuda=torch.cuda.max_memory_allocated(),peak_reserved=torch.cuda.max_memory_reserved(),rss=psutil.Process().memory_info().rss)
  Path('hybrid_'+dataset+'.json').write_text(json.dumps(dict(stats=stats,rows=out)))
  print(dataset,stats,flush=True)
