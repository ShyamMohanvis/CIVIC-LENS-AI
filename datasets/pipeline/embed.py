from prepare import *
import vision,torch
def run():
 guard()
 os.chdir(V)
 from make_supervised import archive,content
 refs={x['sha256']:content(x) for x in list(archive())+read('screen17.json')}
 os.chdir(D)
 files={r['sha256']:P(r['path']) for r in read('stage.json')}
 cfg=read(V/'trial.json')
 for name in ('clip','mobile'):
  folder=P('features')/name;folder.mkdir(exist_ok=True,parents=True)
  todo=[h for h in [*refs,*files] if not (folder/(h+'.npy')).exists()]
  if not todo:continue
  net=vision.Vision(name,device='cuda')
  print(name,len(todo),flush=True)
  for start in range(0,len(todo),12):
   batch=todo[start:start+12];ims=[]
   for h in batch:
    im=Image.open(io.BytesIO(refs[h])) if h in refs else Image.open(files[h])
    im.draft('RGB',(320,320));im=ImageOps.exif_transpose(im).convert('RGB');im.thumbnail((360,360));ims.append(im)
   z=net.encode(ims)
   assert np.isfinite(z).all()
   for h,x in zip(batch,z):
    p=folder/(h+'.npy');tmp=p.with_suffix('.tmp.npy');np.save(tmp,x);tmp.replace(p)
   if start%300==0:print(start,flush=True)
  del net
if __name__=='__main__':run()
