from pathlib import Path
import sys
sys.path.insert(0,'../classifier_v2')
from kit import *
v4=Path('../classifier_v4')
data=[]
for r in rows(v4/'split.csv'):
 if r['split']=='exclude':continue
 r['path']=str(v4/r['path'])
 data.append(r)
groups={r['group']:r['split'] for r in data}
annotations=[
 [138,140],
 [151,152,153,160],
 [2,3,276,278,281,285,288],
 [118],
 [292],
 [8,31,33,45,56,58,243,253],
 [0,1,9,12,42,46,66,77,79,82,83,84,85,86,87,88,89,91,92,93,94,98,102,103,104,106,109,110,111,112,114,164,171,175,184,188,192,193,196,204,207,208,209,218,224,228,268,270,286,294,314,316,320,324,337,345]]
labels={i:LABELS[j] for j,ids in enumerate(annotations) for i in ids}
rights={r['id']:r for f in ['fresh-rights.csv','target-rights.csv'] for r in rows(f)}
a=rows('new.csv');assert len(a)==len(rights)
old=[(r['sha256'],int(r['dhash'],16)) for f in ['../classifier_v2/normalized.csv','../classifier_v4/approval.csv'] for r in rows(f) if r['dhash']]
queue=[]
for i,r in enumerate(a):
 check=rights['x'+str(i)]
 assert check['source']==r['source'] and digest(read_ref(r['path']))==r['sha256']
 h=int(r['dhash'],16)
 group=r['source'].split('/photos/')[-1].split('/')[0]
 status='unresolved'
 if not (check['status']=='200' and check['license_element'] and check['license_element'] in r['license'] and check['photo_id_seen']==check['creator_seen']=='True' and '/photos/' in r['source']):status='rights hold'
 elif any((h^d).bit_count()<=5 or r['sha256']==sha for sha,d in old):status='duplicate review'
 elif i in labels:status='development'
 split='hold'
 if status=='development':
  split=groups.setdefault(group,'val' if i in [3,45,152,79,83,95,103,112,184,208,270,294] else 'cal' if i in [31,285,151,82,109,171,193,218,320] else 'train')
  old.append((r['sha256'],h))
 r.update(id='v5-'+str(i),label=labels.get(i,''),group=group,split=split,status=status,approved_release='no')
 queue.append(r)
 if split!='hold':data.append({k:r[k] for k in data[0]})
write('queue.csv',queue);write('development.csv',data)
print(Counter(r['status'] for r in queue))
for k in LABELS:print(k,[r['id'] for r in queue if r['label']==k and r['status']=='development'])
