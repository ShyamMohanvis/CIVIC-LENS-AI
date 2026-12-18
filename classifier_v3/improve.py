import engine as e
import sys
name=sys.argv.pop()
from metrics import measure
from engine import Path,json,rows
extra={'unknown':['an intact decorative glass lamp and metal lantern','ordinary household plumbing pipes inside a building','an undamaged circular cast iron manhole cover lying flush with the sidewalk','a metal drain grate with slots','a closed sewer cover with a pattern of raised letters'],'broken_streetlight':['a leaning street light pole tilting dangerously sideways'],'damaged_infrastructure':['a brick building with a collapsed exterior wall and exposed interior'],'pothole':['a crumbling hole in an asphalt lane surrounded by orange traffic cones'],'water_leakage':['a broken underground pipe flooding the public sidewalk with flowing water']}
for k,v in extra.items():e.prompts[k]+=v
Path('experimental.json').write_text(json.dumps(e.prompts,indent=2))
m=e.Engine(name)
rr=[]
for r in rows('evaluation.csv'):
 if r['split']!='calibration':continue
 rr.append((r,dict(scores=m.scores(e.read_ref(r['path'])))))
res=[]
for f in [.15,.17,.19,.21,.23,.25,.27]:
 for margin in [0,.005,.01,.015,.02,.03,.04,.06,.08]:
  cfg=dict(floor=f,margin=margin);q=measure(rr,cfg)
  res.append(((q['unknown_false_acceptance']<=.05,q['macroF1'],q['accuracy'],q['coverage']),cfg,q))
score,cfg,q=max(res,key=lambda v:v[0])
print(name,score,cfg)
Path(name+'.validation.json').write_text(json.dumps(dict(config=cfg,calibration=q),indent=2))
