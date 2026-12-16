"""Diagnostic only. Crop at publisher boxes to isolate recognition from localization."""
from roadset import *
from worker import load
from hybrid_detector import Hybrid
from vision import prep
truth={r['id']:r['boxes'] for r in read('fresh_road')}
model=Hybrid.__new__(Hybrid)
model.cfg,model.models=load()
out=[]
for name,raw in fresh():
 for box in truth[name]:
  found,ev=model.verify(prep(raw),[['pothole',1.,*box]])
  out.append(dict(id=name,geometry=box,found=found,evidence=ev))
print('confirmed',sum(bool(x['found']) for x in out),'tested',sum(bool(x['evidence']) for x in out),'total',len(out))
Path('oracle_diagnostic.json').write_text(json.dumps(out,indent=2))
