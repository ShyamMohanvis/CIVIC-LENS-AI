import csv,json,sys,hashlib
from pathlib import Path
sys.path.insert(0,'../classifier_v2')
from kit import LABELS,rows,write,digest
sources=rows('rights.csv')+rows('fresh-rights.csv')
assert len(sources)==len(set(r['id'] for r in sources))==427
queue={r['id']:r for r in rows('queue.csv')}
assert queue.keys()=={r['id'] for r in sources}
data=rows('split.csv');byid={r['id']:r for r in data}
for r in data:assert r['sha256']==digest(Path(r['path']).read_bytes())
a=[]
for name,ids in [('covered manhole','n53 n54 n55 n57 n58 n59 n61 n67 x54 x193'),('drain grates','n69 n70 x55'),('circular road shadows',''),('road patches',''),('ordinary cracks',''),('clean bins',''),('construction materials','x29'),('intact streetlight','x117'),('switched-off lamps',''),('rain and puddles','x197'),('wet road','x200'),('decorative fountains','n190'),('intact infrastructure','x65 x74 x188 n163'),('indoor scenes','x72 x114 n167'),('unrelated scenes','n7 n50 n109 n165 n171 n189 x6 x48 x76 x96 x126 x135 x157')]:
 for k in ids.split() or ['']:
  r=byid.get(k,{})
  a.append(dict(type=name,id=k,split=r.get('split','pending' if k else 'missing'),source=queue[k]['source'] if k else '',release_verified='no'))
write('hard-negatives.csv',a)
write('counts.csv',[dict(label=l,target=t,**{p:sum(r['label']==l and r['split']==p for r in data) for p in ['train','cal','val','exclude']},blind=0) for l,t in zip(LABELS,[100,100,50,50,100,100,300])])
for name in ['mobile_linear10','clip_hier10']:
 q=json.load(open('metrics.json'))[name]['validation']
 write(name+'.csv',[dict(actual=l,**dict(zip(LABELS+['abstain'],r))) for l,r in zip(LABELS,q['matrix'])])
for f,r in json.load(open('../classifier_v2/MODEL_REGISTRY.json')).items():
 assert digest((Path('../classifier_v2')/f).read_bytes())==r['sha256']
print('source receipts, selected hashes, historical weights verified')
print('bytes acquired',sum(p.stat().st_size for p in Path('photos').iterdir()))
