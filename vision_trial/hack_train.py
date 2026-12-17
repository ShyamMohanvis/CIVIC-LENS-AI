import train_supervised as t
from train_supervised import *
from make_supervised import *
from PIL import Image
t.seed();t.capacity()
s=read('supervised_expanded')
pool=read('hack/publisher')
old={x['sha256'] for x in s+list(archive())+read('pending17')+read('screen17')}
assert not old.intersection(r['sha256'] for r in pool)
for r in pool:r.update(split='train')
s.extend(pool)
a=read('hack/rights')
refs=[int(r['dhash'],16) for r in pool]+[int(r['dh'],16) for r in read('supervised_expanded')]+[dh(content(r)) for r in list(archive())+read('pending17')+read('screen17')]
for i in [70,71,72,74,76,77,78,84,87,90,93,99,103,107,139,140,147,148]:
 r=a[i]
 r['path']=str(Path('hack')/r['path'])
 h=dh(content(r))
 if not r['verified'] or min((h^x).bit_count() for x in refs)<=8:continue
 refs.append(h)
 s.append(dict(r,split='train',label='background',review='provisional visual',event=r['source']))
t.RUN=Path('hack/training');t.RUN.mkdir()
(t.RUN/'data.json').write_text(json.dumps(s))
t.device='cuda';t.records=s
t.labels=[LABELS.index(r['label']) for r in s]
t.target=torch.tensor(t.labels,device=t.device)
t.groups={k:[i for i,r in enumerate(s) if r['split']==k] for k in ['train','tune','cal','select']}
t.by_class=[[i for i in t.groups['train'] if t.labels[i]==k] for k in range(7)]
t.y=xy(t.groups,t.labels,t.device)
t.pics=[];t.orig=[]
for r in s:
 im=Image.open(r['cache']).convert('RGB') if r.get('cache') else prep(content(r))
 t.orig.append(im.size);t.pics.append(reduced(im))
print('train pools',list(map(len,t.by_class)),flush=True)
for name in ['mobile','efficient']:t.train(name)
gc.collect();torch.cuda.empty_cache();seed()
enc=Vision('clip',device='cuda')
bank=features(enc)
for name in ['clip_full','clip_tiles']:t.train(name,enc,bank)
