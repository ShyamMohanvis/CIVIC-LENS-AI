from rank import *
from export import table
a=[json.loads(x) for x in P('dataset_manifest.jsonl').read_text().splitlines()]
byid={x['sha256']:x for x in a}
out=P('development');out.mkdir(exist_ok=True)
for status,name in [('publisher','publisher'),('publisher-negative+visual','screened_negatives'),('human-verified','human'),('AI-provisional','provisional')]:
 group=[x for x in a if x['annotation_status']==status and x['split']==('hold' if status=='AI-provisional' else 'train')]
 table(out/(name+'.csv'),group)
support=[];seen=set()
extras=read('assisted_ids.json')
for h,k in {**strong,**extras}.items():
 r=byid.get(h)
 if not r or r['split']!='hold' or r['annotation_status']!='AI-provisional' or r['category']!=k or r['event_id'] in seen:continue
 seen.add(r['event_id']);support.append(dict(r,split='development_only'))
table(out/'fewshot_support.csv',support)
regions=[x for x in a if x.get('object_regions') and x['split']=='train']
for r in regions:
 for k,*v in r['object_regions']:
  assert C[k]==r['category'];box(*v)
(out/'regional.jsonl').write_text(''.join(json.dumps(x)+'\n'for x in regions))
# Retrieval only. No fitting or acceptance data. Exclude each reference incident from its own queries.
scores=[]
for model in ('clip','mobile'):
 with np.load(P('features')/(model+'.npz'))as z:d=dict(zip(z['keys'],z['vec']))
 for k in K:
  refs=[x for x in support if x['category']==k]
  candidates=[x for x in read('ranked.json') if x['event_id'] not in seen and x['queue']==k]
  if not refs or not candidates:continue
  def vectors(items):
   v=np.stack([d[r['sha256']]for r in items])
   return v/np.linalg.norm(v,axis=1,keepdims=True).clip(1e-7)
  sim=vectors(candidates)@vectors(refs).T
  for i in np.argsort(-sim.max(1))[:12]:
   scores.append(dict(model=model,queue=k,candidate=candidates[i]['sha256'],reference=refs[int(sim[i].argmax())]['sha256'],cosine=float(sim[i].max())))
save(out/'retrieval.json',scores)
stats=dict(support=collections.Counter(r['category']for r in support),regions=len(regions),retrieval=len(scores),deployment=False)
save(out/'summary.json',stats);print(stats)
assert all(r['sha256'] in byid and byid[r['sha256']]['split']=='hold' for r in support)
assert len({r['sha256']for r in read('ranked.json')})==read('quality_audit.json')['held']
assert len(rows('recovery1598.csv'))==1598
