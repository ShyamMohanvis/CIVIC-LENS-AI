import sys,io,os,json,time,hashlib
from pathlib import Path
sys.path.insert(0,'../classifier_v2')
import torch,numpy as np,joblib,onnxruntime as ort
from torch import nn
from torchvision.models import mobilenet_v3_small,MobileNet_V3_Small_Weights
from kit import decode,read_ref,rows,digest
from train_heads import stats,ds,val,cal,y,LABELS
torch.set_num_threads(4)
ck=joblib.load('mobile.joblib')
assert ck['name']=='mobile_linear10'
civic=ck['head'];floor=ck['threshold']
net=mobilenet_v3_small();p=Path('../classifier_v2/weights/mobilenet_v3_small-047dcff4.pth')
assert digest(p.read_bytes())=='047dcff4addef86ea5bc2eff13c9614dc11f47ab1160d0a71a25e7db994f4e1f'
net.load_state_dict(torch.load(p,weights_only=True,map_location='cpu'));net.classifier=nn.Identity()
class Candidate(nn.Module):
 def __init__(self):
  super().__init__();self.net=net
  for key,v in [('cw',civic.coef_),('cb',civic.intercept_)]:self.register_buffer(key,torch.tensor(v,dtype=torch.float32))
 def forward(self,x):
  z=nn.functional.normalize(self.net(x))
  return torch.softmax(z@self.cw.T+self.cb,1)
m=Candidate().eval()
pre=MobileNet_V3_Small_Weights.DEFAULT.transforms()
buf=io.BytesIO();torch.onnx.export(m,torch.zeros(1,3,224,224),buf,input_names=['image'],output_names=['scores'],opset_version=17,dynamo=False)
b=buf.getvalue();opts=ort.SessionOptions();opts.intra_op_num_threads=3
sess=ort.InferenceSession(b,opts,providers=['CPUExecutionProvider'])
scores=[];delta=[];changes=0
for i in [*cal,*val]:
 x=pre(decode(read_ref(ds[i]['path'])))[None]
 with torch.no_grad():ref=m(x).numpy()[0]
 v=sess.run(None,{'image':x.numpy()})[0][0]
 delta.append(float(abs(v-ref).max()));changes+=int(v.argmax()!=ref.argmax() or (v.max()<floor)!=(ref.max()<floor));scores.append(v)
assert max(delta)<1e-4 and changes==0
a=np.array(scores);c=a[:len(cal)];v=a[len(cal):]
base=stats(y[val],v,floor)
thresholds=np.array([max(floor,float(c[y[cal]==6,j].max())+.001) for j in range(6)]+[0.])
variant=stats(y[val],v,thresholds[v.argmax(1)])
print('parity',max(delta),changes,'base',base['macro'],base['false_accept'],'variant',variant['macro'],variant['false_accept'])
Path('mobile-experiment.onnx').write_bytes(b)
Path('onnx.json').write_text(json.dumps(dict(sha256=digest(b),size=len(b),tolerance=.0001,max_delta=max(delta),changes=changes,labels=LABELS,threshold=floor,validation=base,exploratory_thresholds=thresholds.tolist(),exploratory_validation=variant,approved=False),indent=2))
