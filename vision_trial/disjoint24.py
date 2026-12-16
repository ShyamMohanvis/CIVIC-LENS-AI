from photos24 import *
import numpy as np
a=json.load(open('extended24.json'))
b=[r for r in json.load(open('hold24.json')) if r['id']!='m53']
b.append(record(0,'g63','-',[photo('g63')]))
assert len(b)==7

def dh(p):
 x=np.array(ImageOps.exif_transpose(Image.open(p)).convert('L').resize((9,8)),dtype=int)
 return x[:,1:]>x[:,:-1]
seen={p['path']:p.get('creator') for row in a for p in row['inputs']}
seen.update({str(Path('../classifier_v6')/r['path']):r['creator'] for r in data})
for row in json.load(open('streetlight-results.json'))['browser']:
 if row.get('source'):
  hit=next(r for r in csv.DictReader(open('last.csv',encoding='utf8')) if r['source']==row['source'])
  seen[hit['path']]=hit['creator']
refs=[(p,dh(p)) for p in seen]
for r in b:
 a=r['inputs'][0];x=dh(a['path'])
 assert min(int((x!=y).sum()) for p,y in refs)>8
 print(r['id'],a['creator'],a['creator'] in seen.values(),min((int((x!=y).sum()),Path(p).name[:10]) for p,y in refs))

p=Path('accept24.json')
s=json.dumps(b,indent=2)
if p.exists():assert p.read_text()==s
else:p.write_text(s)
print(hashlib.sha256(p.read_bytes()).hexdigest())
