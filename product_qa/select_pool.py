import csv,json,hashlib,sys
from pathlib import Path
from collections import Counter
def rows(p):return list(csv.DictReader(open(p,encoding='utf8')))
def write(p,a):
 with open(p,'w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(a[0]));w.writeheader();w.writerows(a)
old=[r for f in ['../classifier_v2/normalized.csv','../classifier_v3/additional.csv','../classifier_v4/new.csv','../classifier_v5/new.csv','../classifier_v6/new.csv'] for r in rows(f)]
oldhash={r['sha256'] for r in old}
near=[int(r['dhash'],16) for r in old if r.get('dhash')]
selected=[['m30','l100'],['n54','m62'],['n0','n3'],['l60','l73'],['l30','l33'],['m98','m113'],['n95','m53']]
lookup={idx:(j,'train_pool' if k==0 else 'test_pool') for j,items in enumerate(selected) for k,idx in enumerate(items)}
labels=json.load(open('../classifier_v6/onnx.json'))['labels']
allrows=[];ready=[]
for src,check in [('new','fresh'),('more','more'),('last','last')]:
 a=rows(src+'.csv');rights=rows(check+'-rights.csv')
 assert len(a)==len(rights)
 for i,(r,v) in enumerate(zip(a,rights)):
  assert r['source']==v['source'] and hashlib.sha256(Path(r['path']).read_bytes()).hexdigest()==r['sha256']
  name=src[0]+str(i)
  good=v['status']=='200' and v['creator_seen']==v['photo_id_seen']=='True' and bool(v['license_element']) and v['license_element'] in r['license']
  h=int(r['dhash'],16);close=min((h^d).bit_count() for d in near)
  row=dict(id=name,**r,rights_check='matched' if good else 'hold',prior_distance=close,group=r['source'].split('/photos/')[1].split('/')[0],approved=False)
  allrows.append(row)
  if name in lookup:
   j,split=lookup[name];row.update(provisional=labels[j],pool=split)
   print(name,good,close,row['group'],r['license'])
   if good and close>5 and r['sha256'] not in oldhash:ready.append(row)
for r in allrows:r.setdefault('provisional','');r.setdefault('pool','hold')
write('provenance.csv',allrows)
print(Counter(r['rights_check'] for r in allrows),len(ready))
assert len(ready)==14 and len(set(r['group'] for r in ready))==14
assert min((int(a['dhash'],16)^int(b['dhash'],16)).bit_count() for a in ready for b in ready if a!=b)>5
write('balanced.csv',ready)
