from pathlib import Path
import sys
sys.path.insert(0,'../classifier_v2')
from kit import rows,write
a=rows('queue.csv');d={r['id']:r for r in rows('split.csv')}
for r in a:
 k=r['id'];r['split']=d.get(k,{}).get('split','pending')
 if r['split']=='exclude':r.update(label='',status='excluded, recheck manually')
 elif r['split']!='pending':r.update(status='development only '+r['split'])
 if k=='x9':r.update(status='ambiguous dumped drum, not a clean bin')
write('approval.csv',a)
p=Path('review.py');p.write_text(p.read_text().replace("rows('queue.csv')","rows('approval.csv')"))
