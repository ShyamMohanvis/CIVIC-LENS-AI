from kit import *
from balance import Tree,dhash
from PIL import ImageDraw
from functools import lru_cache
P=pathlib.Path
@lru_cache(None)
def archive(f):return zipfile.ZipFile(f)
def load(f):
 a,_,b=f.partition('::')
 return archive(a).read(b) if b else P(a).read_bytes()
rr=[r for r in rows('recovered.csv') if r['path']]
z=archive('irdid.zip');root=z.namelist()[0]
def table(f):return csv.DictReader(z.read(root+f).decode('utf-8-sig').splitlines())
meta={r['filename']:r['source'] for r in table('metadata/dataset_metadata.csv')}
labels={r['image']:r['label'] for r in table('annotations/labels.csv')}
spl=defaultdict(set)
for s in ['train','val','test']:
 for x in z.read(root+'splits/'+s+'.txt').decode().splitlines():spl[P(x.strip()).stem].add(s)
def add(src,f,member,lab,s,note,url='',lic='unverified'):
 rr.append(dict(id=src+':'+str(len(rr)),source=src,path=f,member=member,proposed_label=lab,label='',approved='no',split=s,group='',license=lic,url=url,notes=note,sha256=''))
for n in z.namelist():
 if not n.lower().endswith(('.jpg','.png','.jpeg','.webp')):continue
 m=n[len(root):];l=labels.get(m,'');ss=spl[P(m).stem]
 add('IRDID',str(P('irdid.zip').resolve())+'::'+n,m,{'pothole':'pothole','open_manhole':'open_manhole','broken_edges':'damaged_infrastructure','crack':'damaged_infrastructure'}.get(l,''),next(iter(ss)) if len(ss)==1 else '',l+'; '+meta.get(P(m).name,'')+'; check split by stem and upstream rights','https://github.com/ahs695/Indian-Road-Damage-Infrastructure-Dataset','CC BY 4.0 repository only')
for base,src,lab in [('../ai_detectron/dataset','original',''),('../../ANTIGRAVITY_FINAL_RESEARCH/data_cache/track_b_cracks/images','cracks','damaged_infrastructure')]:
 for f in sorted(P(base).rglob('*.jpg')):
  add(src,str(f.resolve()),str(f.relative_to(base)),lab or {'garbage_dumping':'garbage_accumulation','pothole':'pothole'}.get(f.parent.name,''),str(f.relative_to(base).parts[0]).split('_')[0],'Check scene, rights, augmentation and prior evaluation')
tree=Tree();seen={};groups=defaultdict(list);bad=set();sheets=P('sheets');sheets.mkdir(exist_ok=True)
def sheet(k):
 canvas=Image.new('RGB',(900,720),'white');draw=ImageDraw.Draw(canvas)
 for j,(idx,im) in enumerate(groups[k]):
  x=j%6*150;y=(j//6%6)*120;canvas.paste(im,(x,y));draw.text((x,y+102),str(idx),fill='black')
 canvas.save(sheets/(k+'_'+str(idx)+'.jpg'),quality=84);groups[k].clear()
for i,r in enumerate(rr):
 r.update(index=i,class_id=LABELS.index(r['proposed_label']) if r['proposed_label'] else '',rgb='',dhash='',match='',status='pending')
 try:
  raw=load(r['path']);h=digest(raw);assert not r['sha256'] or h==r['sha256']
  r['sha256']=h
  if h in seen:r.update(match=seen[h],status='duplicate');continue
  im=decode(raw);seen[h]=i;r['rgb']=str(im.size);key=dhash(im);r['dhash']=format(key,'016x')
  near=tree.search(key,4);tree.add(key,i)
  if near:r['match']=near[0];bad.update(near);bad.add(i)
  if r['split']!='test':
   im.thumbnail((148,100));k=r['proposed_label'] or 'unresolved';groups[k].append((i,im))
   if len(groups[k])==36:sheet(k)
 except Exception as e:r['status']='error '+str(e)
 if i%1000==0:print(i,flush=True)
for k in groups:
 if groups[k]:sheet(k)
for i in bad:rr[i]['status']='near-review'
write('normalized.csv',rr)
report=[]
for k in LABELS+['']:
 a=[r for r in rr if r['proposed_label']==k]
 report.append(dict(label=k or 'unresolved',rows=len(a),distinct=len({r['sha256'] for r in a if r['sha256'] and not r['status'].startswith('error')}),pending_after_screen=sum(r['status']=='pending' for r in a),approved=0,full_gap=1500 if k else '',balanced_gap=750 if k else ''))
write('inventory.csv',report)
print(Counter(r['status'] for r in rr).most_common(6),Counter(r['source'] for r in rr))
