import sys,json,hashlib
from pathlib import Path
sys.path.insert(0,'../classifier_v2')
from kit import rows,write,LABELS
from PIL import Image
from collections import defaultdict
data=[];bins=defaultdict(list)
for r in rows('approval.csv'):
 k=r['id'];i=int(k[1:]);p='../classifier_v3/' if k.startswith('n') else ''
 data.append([k,p+'new'+str(i//48*48)+'.jpg',i%8*120,i%48//8*130,r['label'],r['status'],r['sha256'],r['source'],r['title']])
for r in rows('../classifier_v2/normalized.csv'):
 if r['split']!='test' and r['status'] in ['pending','near-review']:bins[r['proposed_label'] or 'unresolved'].append(r)
count=0
for k,a in bins.items():
 for j in range(0,len(a),36):
  chunk=a[j:j+36];file='../classifier_v2/sheets/'+k+'_'+chunk[-1]['index']+'.jpg'
  with Image.open(file) as im:im.verify()
  count+=1
  for i,r in enumerate(chunk):data.append(['v'+r['index'],file,i%6*150,i//6*120,r['proposed_label'],r['status'],r['sha256'],r['source'],r['member']])
assert count==176
print(count,len(data))
Path('review.html').write_text(Path('template.html').read_text(encoding='utf8').replace('__ROWS__',json.dumps(data).replace('<','\\u003c')).replace('__LABELS__',json.dumps(LABELS)),encoding='utf8')
