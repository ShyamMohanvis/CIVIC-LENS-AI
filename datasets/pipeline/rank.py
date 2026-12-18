from visual import *
from export import table
K=['electricity','water','open_manhole','garbage','infrastructure']
first=read('first30.json')
# Photo review decisions are label proposals only, never inference rules.
seeds=[0,3,4,5,7,8,9,11,12,13,14,16,17,18,19,20,24,25,27]
strong={first[i]['sha256']:first[i]['category']for i in seeds}
pairs={first[i]['sha256']:first[j]['sha256']for i,j in [(10,9),(23,19),(26,20)]}
flag={r['sha256']:'alternate view' if r['sha256']in pairs else 'visible defect candidate' if i in seeds else 'cause or fixture unclear' for i,r in enumerate(first)}
def rank(a,s):
 eligible={x['sha256']for x in s}
 groups={k:[r['sha256']for r in a if r['split']=='train' and r['category']==k and r['source']!='SDNET2018']+[h for h,v in strong.items()if v==k and h in eligible] for k in K+['background']}
 total=0
 for model in ['clip','mobile']:
  with np.load(P('features')/(model+'.npz')) as z:d=dict(zip(z['keys'],z['vec']))
  def norm(v):return v/np.maximum(1e-8,np.linalg.norm(v,axis=-1,keepdims=True))
  x=norm(np.stack([d[r['sha256']]for r in s]))
  means=norm(np.stack([np.mean([d[h]for h in hs],axis=0)for hs in groups.values()]))
  v=x@means.T
  total=total+(v-v.mean(0))/np.maximum(.001,v.std(0))
 for r,v in zip(s,total):
  h=r['sha256']; k=r['category']
  for t in ('clip','mobile'):
   if r[t]in K:v[K.index(r[t])]+=.55
  if k not in K:k=K[int(v[:-1].argmax())]
  r.update(queue=k,rank=round(float(v[K.index(k)]-.45*v[-1]),3),visual=flag.get(h,''),related=pairs.get(h,''),priority=h in strong or (h in readproof and readproof[h]['category'] in K))
 return sorted(s,key=lambda r:(K.index(r['queue']),r['sha256']not in strong,not r['priority'],-r['rank']))
readproof=read('publisher_check.json')
def main():
 guard()
 a=rows('dataset_manifest.csv');s=rank(a,[x for x in a if x['split']=='hold'])
 save('ranked.json',s)
 # Do not drop earlier reviewed records when exporting the next batch.
 history=read('reviewed.json') if P('reviewed.json').exists() else {}
 out=P('contact');out.mkdir(exist_ok=True)
 for k in K:sheet([r for r in s if r['queue']==k],'contact/'+k)
 old=read('held1598.json');cur={x['sha256']:x for x in a}
 for r in old:
  x=cur.get(r['sha256'],{})
  r.update(outcome=x.get('split','excluded'),queue=x.get('queue',''),rank=x.get('rank',''),visual=flag.get(r['sha256'],''))
 with open('recovery1598.csv','w',newline='',encoding='utf8')as f:
  w=csv.DictWriter(f,list(old[0]));w.writeheader();w.writerows(old)
 save('hold_audit.json',dict(original=len(old),reasons=collections.Counter(x['review_reason']for x in old),outcomes=collections.Counter(x['outcome'] for x in old),ranked=len(s)))
 data=[{k:x[k] for k in ('path','sha256','queue','rank','clip','mobile','source','event_id','visual','related','review_reason')}for x in s]
 P('bulk_review.html').write_text(P('bulk.template').read_text(encoding='utf8').replace('/*PRIOR*/',json.dumps(history).replace('<',r'\u003c')).replace('/*DATA*/',json.dumps(data).replace('<',r'\u003c')),encoding='utf8')
 print(len(s),collections.Counter(x['queue']for x in s))
if __name__=='__main__':main()
