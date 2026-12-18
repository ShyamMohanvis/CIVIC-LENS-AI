from make_supervised import archive,content,read
from supervised_model import LABELS,metrics
from worker import load,predict
import time,numpy as np,json,torch
from pathlib import Path
cfg,models=load()
assert 'advisor' in cfg
a=list(archive());old=read('audit_final');assert len(a)==len(old)==207
records=[]
for i,(r,o) in enumerate(zip(a,old)):
 raw=content(r);trace={};t=time.perf_counter();res=predict(raw,cfg,models,trace=trace)
 records.append(dict(id=o['id'],truth=(o['expected'] or 'background')if i<169 else None,guess=res['suggested_category']or 'background',changed=o['now']!=res['suggested_category'],ms=1000*(time.perf_counter()-t),aux=trace.get('advisor')))
 if i%40==0:print(i,flush=True)
s=metrics([LABELS.index(r['truth'])for r in records[:169]],[LABELS.index(r['guess'])for r in records[:169]])
m=np.array(s['confusion']);s.update(recall=dict(zip(LABELS,(m.diagonal()/m.sum(1)).tolist())),ms=np.percentile([x['ms']for x in records],[50,95]).tolist(),peakMB=torch.cuda.max_memory_allocated()/1e6,changed=sum(x['changed']for x in records),total=len(records))
Path('mvp5/replay.json').write_text(json.dumps(dict(summary=s,rows=records),indent=2));print(s)
