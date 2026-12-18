"""Local diagnostic console. One encoder per process, JSON lines on stdout."""
from engine import *
def classify(engine,raw,cfg):
 if engine is None:return dict(category=None,confidence=None,review_required=True)
 return engine.predict(raw,cfg)
if __name__=='__main__':
 name=sys.argv[1]
 try:
  if name not in ('clip','mobile'):raise ValueError()
  cfg=json.loads(Path(name+'.config.json').read_text())
  m=load(name)
 except Exception:m=None;cfg={}
 for path in sys.argv[2:]:
  try:
   with open(path,'rb') as f:raw=f.read(40*1024**2+1)
   if len(raw)>40*1024**2:raise ValueError()
   result=classify(m,raw,cfg)
  except Exception:result=classify(None,b'',{})
  print(json.dumps(result),flush=True)
