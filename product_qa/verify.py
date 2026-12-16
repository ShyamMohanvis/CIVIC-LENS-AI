from pathlib import Path
import json,csv,collections
p=Path(__file__).resolve().parent
read=lambda name:json.loads((p/name).read_text(encoding='utf8'))
logs={k:(p/f'{k}.log').read_text(encoding='utf8').splitlines() for k in ['api','qa','upload','final-suite']}
assert logs['final-suite']==["[('api', 0), ('qa', 0), ('upload', 0)]"]
assert logs['qa'].count('width 375')==4 and not any('render error' in x for x in logs['qa'])
assert 'retry matched' in logs['upload'] and 'submit responses 2 201' in logs['upload']
assert len([x for x in logs['api'] if x.startswith('PASS')])==5
assert len(set(x for x in logs['upload'] if x.startswith('manual ')))==7
assert 'PASS browser reload retry and owner isolation' in logs['upload']
for s in ['rotation 200 replay 401','citizen approve 403','staff password alone token False wrong MFA 401']:assert s in logs['qa']
for port in range(5091,5095):
 assert 'ERR_ERL_' not in (p/f'{port}.log').read_text(encoding='utf8')
logs['build']=[s for s in (p/'build.log').read_text(encoding='utf8').splitlines() if 'index-' in s or 'built in' in s]
manifest=list(csv.DictReader(open(p/'balanced.csv',encoding='utf8')))
for pool in ['train_pool','test_pool']:
 counts=collections.Counter(r['provisional'] for r in manifest if r['pool']==pool)
 assert len(counts)==7 and set(counts.values())=={1}
assert len({r['group'] for r in manifest})==14 and len({r['sha256'] for r in manifest})==14
assert {r['sha256'] for r in read('licenses.json') if r['matched']}=={r['sha256'] for r in manifest}
logs['pools']=[dict(id=r['id'],group=r['group'],pool=r['pool'],provisional=r['provisional']) for r in manifest]
for split in ['dev','audit']:
 for version in ['original','revised']:
  pairs=read(f'{version}-{split}.json')
  tp=sum(r['truth'] and r['review'] for r in pairs)
  fp=sum(not r['truth'] and r['review'] for r in pairs)
  positives=sum(r['truth'] for r in pairs)
  distances=[r['meters'] for r in pairs if not r['truth']]
  logs[version+'-'+split]=dict(tp=tp,fp=fp,fn=positives-tp,tn=len(pairs)-positives-fp,precision=tp/(tp+fp) if tp+fp else None,recall=tp/positives,closest_negative_m=min(distances,default=None),verbatim_same_caption=sum(r['truth'] and r['captionEqual'] for r in pairs))
  print(version,split,logs[version+'-'+split])
(p/'verification.json').write_text(json.dumps(logs,indent=2))
