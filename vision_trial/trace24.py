from worker import *
from photos24 import payload
cfg,models=load()
out={}
for r in json.load(open('accept24.json')):
 t={};obj=predict(payload(r),cfg,models,t)
 out[r['id']]=dict(trace=t,response=obj)
 print(r['id'],obj.get('error_code'),t.get('clip'),t.get('mobile'),flush=True)
Path('holdout-trace.json').write_text(json.dumps(out,indent=2))
