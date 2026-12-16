from roadset import *
from hybrid_detector import Hybrid
def reserve():
 prior=read('pending17')+read('screen17')
 old={r['sha256'] for r in prior+rows('../classifier_v3/review.csv')+data}
 refs=[dh(content(r)) for r in prior]
 refs.extend(dh((root.parent/'classifier_v6'/r['path']).read_bytes()) for r in data)
 for r in read('extended24')+read('accept24'):
  for i in r['inputs']:refs.append(dh(Path(i['path']).read_bytes()))
 labels={'open_manholes':'open_manhole','potholes':'pothole','waterlogged_roads':'not_leakage','yes':'garbage'}
 counts=collections.Counter();out=[]
 for r in sorted(rows('../classifier_v2/normalized.csv'),key=lambda x:hashlib.sha256(('publisher'+x['sha256']).encode()).digest()):
  if r['source'] not in ['IRDID','QR4Change'] or r['split'] not in ['val','test'] or r['sha256'] in old:continue
  group=r['member'].split('/')[-2]
  if group not in labels or counts[group]>=10:continue
  if group!='waterlogged_roads' and not r['proposed_label']:continue
  h=dh(content(r))
  if min((h^v).bit_count() for v in refs)<=8:continue
  refs.append(h);old.add(r['sha256']);counts[group]+=1
  out.append(dict(id=r['id'],path=r['path'],sha256=r['sha256'],source=r['source'],expected=labels[group],split=r['split']))
 print(counts,flush=True)
 with open('publisher_cases.json','x') as f:json.dump(out,f,indent=2)
if __name__=='__main__':
 if not Path('publisher_cases.json').exists():reserve()
 m=Hybrid();out=[]
 for r in read('publisher_cases'):
  a=m.predict(content(r))
  assert a['reason']!='error'
  out.append(dict(id=r['id'],expected=r['expected'],**a))
 Path('publisher_diagnostic.json').write_text(json.dumps(out,indent=2))
 print(collections.Counter((x['expected'],x['result']) for x in out))
