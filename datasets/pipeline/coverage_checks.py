from prepare import *
from loader import CivicImages
from export import reviews
from tempfile import TemporaryDirectory
ds=CivicImages(regional=True)
try:ds.sampler()
except RuntimeError:print('Incomplete seven-class training blocked')
else:raise AssertionError('Expected incomplete coverage')
counts=collections.Counter()
for i,x in enumerate(ds.items):
 if not x.get('object_regions'):continue
 im,k=ds[i]
 assert C[k]==x['category'] and min(im.size)>0
 counts[x['source']]+=1
print('regional load',counts)
q=read('ranked.json')
assert len(q)==len({x['sha256']for x in q})==read('quality_audit.json')['held']
assert set(x['sha256'] for x in q).isdisjoint(x['sha256']for x in ds.items)
assert set(x['sha256']for x in rows('development/fewshot_support.csv'))<=set(x['sha256']for x in q)
for r in rows('development/fewshot_support.csv'):assert r['split']=='development_only'
print('Review queue and development isolation passed')
print(collections.Counter(r['source']for r in rows('recovery1598.csv')if r['outcome']=='train'))
for s in ['structure_selected','taco_selected','hatch_selected','broken_selected']:
 for r in read(s+'.json'):assert hashb(P(r['path']).read_bytes())==r['sha256']
print('Source digests passed')
