import sys,hashlib,json
sys.path.insert(0,'../classifier_v2')
from kit import *
from pathlib import Path
for name in ['mobile','clip']:
 sha=Path(name+'.download').read_text().splitlines()[0].split()[-1]
 old=Path(name+'-'+digest(Path('prompts.json').read_bytes()+sha.encode())[:16]+'.npy')
 target=Path(name+'-'+digest(json.dumps(json.load(open('prompts.json'))).encode()+sha.encode())[:16]+'.npy')
 if old.exists() and not target.exists():old.rename(target)
files=[]
for p in sorted(Path('../classifier_v2/sheets').glob('*.jpg')):
 with Image.open(p) as im:
  im.load();files.append(dict(sheet=p.name,size=str(im.size),sha256=digest(p.read_bytes()),review='decoded; no automatic ground truth'))
write('sheets.csv',files)
print(len(files))
rr=rows('new.csv')
old=[(int(r['dhash'],16),r['index']) for r in rows('../classifier_v2/normalized.csv') if r['dhash']]
extra=[]
for i,r in enumerate(rr):
 h=int(r['dhash'],16)
 match=next((k for a,k in old if (a^h).bit_count()<=4),'')
 r.update(id='n'+str(i),match=match,approved='no',label='',group='',split='',status='near-review' if match else 'pending')
 old.append((h,r['id']));extra.append(r)
write('additional.csv',extra)
print(Counter(r['status'] for r in extra))
