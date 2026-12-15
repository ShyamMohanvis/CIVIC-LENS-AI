from pathlib import Path
import sys
sys.path.insert(0,'../classifier_v2')
from kit import *
data=rows('../classifier_v5/split.csv')
for r in data:r['path']=str(Path('../classifier_v5')/r['path'])
groups={r['group']:r['split'] for r in data}
old=[(r['sha256'],int(r['dhash'],16)) for f in ['../classifier_v2/normalized.csv','../classifier_v4/approval.csv','../classifier_v5/new.csv'] for r in rows(f) if r['dhash']]
rights=rows('fresh-rights.csv')
a=rows('new.csv')
assert len(a)==len(rights)
# Lock challenge before training. Exclude ambiguous infrastructure and maintenance scenes.
ids=[[],[],[1,5,7],[46,51,55,56],[105],[27,29],[3,8,9,10,11,14,30,31,49,59,90,91,94,98,99,100,102,104,109,110,111]]
labels={i:LABELS[j] for j,indices in enumerate(ids) for i in indices}
for i,(r,c) in enumerate(zip(a,rights)):
 assert digest(read_ref(r['path']))==r['sha256'] and c['source']==r['source']
 group=r['source'].split('/photos/')[-1].split('/')[0]
 status='unresolved';split='hold';h=int(r['dhash'],16)
 if not(c['status']=='200' and c['license_element'] and c['license_element'] in r['license'] and c['photo_id_seen']==c['creator_seen']=='True'):status='rights hold'
 elif any((h^d).bit_count()<=5 or r['sha256']==sha for sha,d in old):status='duplicate review'
 elif i in labels:
  split=groups.setdefault(group,'challenge' if i in (7,29,55,62,105,9,31,49,59,91,99,109,110) else 'train')
  status='visual development'
  if split in ('cal','val'):split='hold';status='prior group'
  old.append((r['sha256'],h))
 r.update(id='v6-'+str(i),label=labels.get(i,''),group=group,split=split,status=status,approved_release='no')
 if split!='hold':
  print(i,split,r['label'])
  data.append({k:r[k] for k in data[0]})
write('queue.csv',a);write('development.csv',data)
print(Counter(r['status'] for r in a))
