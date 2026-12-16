"""Recompute all 207 responses and compare with the frozen UI baseline."""
import json,time
from make_supervised import archive,content,read
from supervised_model import OUT,ROOT,LABELS,metrics,sha
from supervised_shadow import Shadow
from worker import load,predict
import numpy as np

def replay():
    cfg,models=load()
    engine=Shadow(models['clip'])
    baseline=read('audit_final')
    photos=list(archive())
    assert len(photos)==len(baseline)==207
    records=[]
    for i,(old,r) in enumerate(zip(baseline,photos)):
        if i<169:assert r['id']==old['id']
        else:assert old['id']==r['kind']+str(r.get('index'))
        raw=content(r)
        start=time.perf_counter()
        result=predict(raw,cfg,models,shadow=engine)
        shadow=result.get('shadow',{})
        if not shadow:assert result.get('error_code')=='image_quality'
        if shadow.get('error'):raise RuntimeError('failed inference')
        records.append(dict(id=old['id'],sha256=r['sha256'],split=old['split'],
             label=old['expected'] or 'background' if i<169 else None,
             original=old['now'],visible=result['suggested_category'],reason=result.get('error_code'),
             unchanged=old['now']==result['suggested_category'] and old['reason']==result.get('error_code'),
             shadow=shadow,ms=round((time.perf_counter()-start)*1000,2)))
        if i%25==24:print('replayed',i+1,flush=True)
    score=lambda arr:metrics([LABELS.index(r['label']) for r in records[:169]],[LABELS.index(a or 'background') for a in arr])
    out=dict(lock=sha(ROOT/'supervised_lock.json'),total=len(records),unique=len(set(r['sha256'] for r in records)),
             changed=sum(not r['unchanged'] for r in records),shadow_inferences=sum(bool(r['shadow']) for r in records),
             pipeline_ms=np.percentile([r['ms'] for r in records],[50,95]).tolist(),
             visible=score(r['visible'] for r in records[:169]),
             shadow=score(r['shadow'].get('decision') for r in records[:169]),cases=records)
    (OUT/'replay.json').write_text(json.dumps(out,indent=1))
    print(out['changed'],out['shadow'])
    assert out['changed']==0
if __name__=='__main__':replay()
