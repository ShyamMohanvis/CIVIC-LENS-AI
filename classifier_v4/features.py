import torch,sys,numpy as np,hashlib,time,os,json,psutil
from pathlib import Path
from torchvision import models,transforms as T
sys.path.insert(0,'../classifier_v2')
from kit import rows,read_ref,decode,digest
torch.manual_seed(913);torch.set_num_threads(4)
name=sys.argv[1];ds=rows('development.csv')
device='cuda' if torch.cuda.is_available() else 'cpu'
t=time.monotonic()
if name=='mobile':
 p=Path('../classifier_v2/weights/mobilenet_v3_small-047dcff4.pth')
 assert digest(p.read_bytes())=='047dcff4addef86ea5bc2eff13c9614dc11f47ab1160d0a71a25e7db994f4e1f'
 net=models.mobilenet_v3_small();net.load_state_dict(torch.load(p,map_location='cpu',weights_only=True));net.classifier=torch.nn.Identity()
 pre=models.MobileNet_V3_Small_Weights.DEFAULT.transforms()
else:
 import open_clip
 p=Path('../classifier_v3/clip.pt')
 assert hashlib.file_digest(p.open('rb'),'sha256').hexdigest()=='40d365715913c9da98579312b702a82c18be219cc2a73407c4526f58eba950af'
 net=open_clip.load_openai_model(str(p),device='cpu',precision='fp32').visual
 pre=open_clip.image_transform(224,is_train=False)
net=net.eval().to(device);aug=T.Compose([T.RandomHorizontalFlip(),T.ColorJitter(.12,.12,.08)])
feature=[]
with torch.inference_mode():
 for i in range(0,len(ds),4):
  tensor=[]
  for r in ds[i:i+4]:
   b=read_ref(r['path']);assert digest(b)==r['sha256'];im=decode(b)
   tensor.extend([pre(im),pre(aug(im))])
  x=torch.stack(tensor).to(device)
  with torch.autocast('cuda',enabled=device=='cuda'):v=net(x)
  if not torch.isfinite(v).all():v=net(x)
  assert torch.isfinite(v).all()
  feature.extend(torch.nn.functional.normalize(v.float()).cpu().numpy())
a=np.array(feature).reshape(len(ds),2,-1)
np.savez(name+'.npz',features=a,ids=[r['sha256'] for r in ds])
print(name,device,a.shape,'seconds',time.monotonic()-t,'peak_gpu_MB',torch.cuda.max_memory_allocated()/1e6,'rss_MB',psutil.Process().memory_info().rss/1e6)
