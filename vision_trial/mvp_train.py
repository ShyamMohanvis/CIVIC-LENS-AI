from supervised_model import *
import concurrent.futures,shutil,collections
from sklearn.metrics import f1_score,recall_score
D=ROOT.parent/'.local'/'training'
O=ROOT/'mvp5'
C=['pothole','garbage','open_manhole','infrastructure','background']
def net(name,init=False):
 m=cnn(name,init);m.classifier=nn.Identity()
 return m
def run(output):
 output.mkdir(parents=True,exist_ok=False)
 assert shutil.disk_usage(D).free>11*10**9
 torch.manual_seed(913);torch.set_num_threads(3)
 a=[json.loads(l)for l in (D/'dataset_manifest.jsonl').read_text().splitlines()]
 a=sorted([r for r in a if r['split']=='train' and r['category'] in C],key=lambda r:r['sha256'])
 assert len(a)==2436
 count=collections.Counter()
 def split(r):
  k=r['category'];count[k]+=1
  return {0:'dev',1:'cal'}.get(count[k]%8,'train')
 s=np.array([split(r)for r in a]);y=torch.tensor([C.index(r['category'])for r in a])
 (output/'split.json').write_text(json.dumps(dict(zip([r['sha256']for r in a],s))))
 print(count,flush=True)
 def read(r):
  p=D/r['path'];assert sha(p)==r['export_sha256']
  with Image.open(p)as im:
   im.draft('RGB',(245,245));return transform(letterbox(im.convert('RGB')))
 scores={}
 for name in ['mobile','efficient']:
  torch.cuda.reset_peak_memory_stats();m=net(name,True).cuda().eval();z=[];t=time.time()
  with concurrent.futures.ThreadPoolExecutor(5)as ex,torch.no_grad(),torch.autocast('cuda'):
   for i in range(0,len(a),24):
    x=torch.stack(list(ex.map(read,a[i:i+24]))).cuda()
    z.append(torch.stack([m(x),m(x.flip(3))]).float().cpu())
    if i%480==0:print(name,i,flush=True)
  v=torch.cat(z,1);tr=s=='train';cal=s=='cal';dev=s=='dev'
  mean=v[:,tr].mean((0,1));sd=v[:,tr].std((0,1)).clamp_min(.02);v=(v-mean)/sd
  h=nn.Linear(v.size(-1),5);opt=torch.optim.AdamW(h.parameters(),lr=.004,weight_decay=.1)
  w=y[tr].bincount().float().rsqrt();best=1e6
  for epoch in range(60):
   h.train()
   for ids in torch.where(torch.tensor(tr))[0][torch.randperm(sum(tr))].split(96):
    loss=F.cross_entropy(h(F.dropout(v[epoch%2,ids],.3)),y[ids],weight=w)
    opt.zero_grad();loss.backward();opt.step()
   with torch.no_grad():
    l=float(F.cross_entropy(h(v[0,cal]),y[cal]))
    if l<best:best=l;state={k:b.clone()for k,b in h.state_dict().items()};last=epoch
    if epoch-last>=6:break
  h.load_state_dict(state);log=h(v[0]).detach()
  temp=min(np.arange(.5,4,.05),key=lambda t:float(F.cross_entropy(log[cal]/t,y[cal])))
  p=(log/temp).softmax(1);pred=p[dev].argmax(1);truth=y[dev]
  scores[name]=dict(n=len(truth),accuracy=float((pred==truth).float().mean()),macro=f1_score(truth,pred,average='macro'),recall=recall_score(truth,pred,average=None).tolist(),false_accept=float((pred[truth==4]!=4).float().mean()),temp=float(temp),epoch=last+1,peakMB=torch.cuda.max_memory_allocated()/1e6,seconds=time.time()-t)
  torch.save(dict(net=m.cpu().state_dict(),head=state,mean=mean,sd=sd,temp=float(temp),classes=C),output/(name+'.pt'))
  print(scores,flush=True)
 pick=max(scores,key=lambda k:scores[k]['macro'])
 (output/'benchmark.json').write_text(json.dumps(dict(scores=scores,pick=pick,sha=sha(output/(pick+'.pt'))),indent=2))
if __name__=='__main__':
 if not torch.cuda.is_available():raise SystemExit('Training requires CUDA')
 run(ROOT.parent/'.local'/'runs'/time.strftime('%Y%m%d-%H%M%S'))
