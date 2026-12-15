from pathlib import Path
import sys
sys.path.insert(0,'../classifier_v2')
from kit import *
v3=Path('../classifier_v3')
rights={r['id']:r for f in ['rights.csv','fresh-rights.csv'] for r in rows(f)}
historic=rows('../classifier_v2/normalized.csv')
old=[(r['sha256'],int(r['dhash'],16)) for r in historic if r['dhash']]
choices=['x42 x45 x49 x121 n96 n103','x5 x11 x12 x19 x20 x25 x37 x86 x87 x92 x150 x152 x153 x154 x159 x161 x166','x56 x59 n34 n113 n117','x112 x203 n22 n122 n134 n140','x53 n1 n2 n4 n11','n72 n75 x132 x183','n7 n40 n43 n50 n53 n54 n55 n57 n58 n59 n61 n67 n69 n70 n84 n90 n109 n163 n165 n167 n171 n185 n189 n190 x6 x9 x29 x41 x48 x54 x55 x65 x72 x74 x76 x95 x96 x114 x117 x126 x135 x157 x171 x188 x191 x193 x197']
labels={k:LABELS[j] for j,g in enumerate(choices) for k in g.split()}
data=[];dev=[]
for i,r in enumerate(rows(v3/'additional.csv')+rows('new.csv')):
 k=r.get('id','x'+str(i-212));c=rights[k];p=(v3 if i<212 else Path('.'))/r['path']
 assert digest(p.read_bytes())==r['sha256']
 ok=c['status']=='200' and c['license_element'] and c['license_element'] in r['license'] and c['creator_seen']==c['photo_id_seen']=='True'
 label=labels.get(k,'');reason='review'
 if not ok:reason='credit or rights check'
 elif label:
  if any(h==r['sha256'] or (int(r['dhash'],16)^d).bit_count()<=5 for h,d in old):reason='hash overlap'
  else:reason='visual development'
 row=dict(id=k,path=str(p),sha256=r['sha256'],dhash=r['dhash'],source=r['source'],creator=r['creator'],license=r['license'],title=r['title'],label=label,group=r['source'].split('/photos/')[-1].split('/')[0],status=reason,approved_release='no')
 if reason=='visual development':
  dev.append(row);old.append((row['sha256'],int(r['dhash'],16)))
 data.append(row)
write('queue.csv',data);write('development.csv',dev)
for l in LABELS:print(l,[(r['id'],r['creator'][:8]) for r in dev if r['label']==l])
print(len(dev),Counter(r['status'] for r in data))

