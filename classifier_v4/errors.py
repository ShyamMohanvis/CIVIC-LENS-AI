from inference import *
from pathlib import Path
import csv
rr=[r for r in csv.DictReader(open('split.csv',encoding='utf8')) if r['split']=='val']
m=Diagnostic()
assert m.session
out=[]
for r in rr:
 b=Path(r['path']).read_bytes();pred=m.predict(b)
 assert pred['confidence'] is None and pred['review_required']
 out.append(dict(id=r['id'],source=r['source'],title=r['title'],actual=r['label'],suggestion=pred['category'] or 'manual',false_accept=r['label']=='unknown' and bool(pred['category'])))
with open('errors.csv','w',newline='',encoding='utf8') as f:
 w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
print([(r['id'],r['actual'],r['suggestion']) for r in out if r['actual']!=r['suggestion'] and not (r['actual']=='unknown' and r['suggestion']=='manual')])
