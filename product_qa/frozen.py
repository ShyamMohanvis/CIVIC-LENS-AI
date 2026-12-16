import os,sys,json,csv,time,hashlib,gc
from pathlib import Path
root=Path(__file__).resolve().parent
os.chdir(root.parent/'classifier_v3')
sys.path.insert(0,str(Path.cwd()))
from engine import Engine,labels,choose,torch,psutil
rows=list(csv.DictReader(open(root/'balanced.csv',encoding='utf8')))
dev=[r for r in rows if r['pool']=='train_pool']
assert len(dev)==len(set(r['provisional'] for r in dev))==7
output={}
from sklearn.metrics import f1_score
for name in ['mobile','clip']:
 t=time.perf_counter()
 model=Engine(name)
 load=time.perf_counter()-t
 timings=[];pred=[];actual=[]
 for r in dev:
  raw=(root/r['path']).read_bytes()
  assert hashlib.sha256(raw).hexdigest()==r['sha256']
  t=time.perf_counter()
  try:guess=choose(model.scores(raw))
  except ValueError as e:
   if str(e)!='quality':raise
   guess='abstain'
  timings.append((time.perf_counter()-t)*1000)
  pred.append(guess);actual.append(r['provisional'])
 output[name]=dict(checkpoint_bytes=Path(name+'.pt').stat().st_size,load_s=load,process_MB=psutil.Process().memory_info().rss/1e6,ms=timings,actual=actual,predictions=pred,correct=sum(a==b for a,b in zip(pred,actual)),macro=f1_score(actual,pred,labels=labels,average='macro',zero_division=0))
 print(name,output[name],flush=True)
 (root/'frozen.json').write_text(json.dumps(output,indent=2))
 del model;gc.collect()
