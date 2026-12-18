from pathlib import Path
import json,collections,hashlib,statistics,shutil
O=Path('mvp5')
def read(name):return json.loads((O/name).read_text())
suite=read('live60.json');assert len(suite)==60 and all(x['api'] and x['browser']for x in suite)
r=read('replay.json');assert len(r['rows'])==207
q=read('browser.json');assert len(q)==49
report=dict(benchmark=read('benchmark.json'),split=collections.Counter(read('split.json').values()),worker=r['summary'],tests=len(suite),api_median_ms=statistics.median(x['ms']for x in suite),support=collections.Counter(x['hint'] for x in read('provisional.json')if x['use']=='provisional'),free=shutil.disk_usage(O).free)
for label in ['development','unverified','demo']:
 s=[x for x in q if x['cohort']==label]
 report[label]={k:dict(collections.Counter(x['suggestion'] for x in s if x['hint']==k))for k in sorted({x['hint']for x in s})}
report['notes']='Internal image splits share publisher groups. The 169 labeled historical entries are development diagnostics. Unverified means provisional cases and alternate views, never independent acceptance. The demo photos were previously used. A null suggestion counts as background on replay.'
for k in ['api','qa','upload']:
 shutil.copyfile('../product_qa/'+k+'.log',O/(k+'.verified.log'))
assert "('upload', 0)" in (O/'safeqa.log').read_text()
assert 'requires human inspector' in (O/'operator_safe.log').read_text()
(O/'results.json').write_text(json.dumps(report,indent=2))
print(report['split'],report['support'],report['development'],report['unverified'],report['demo'])
