"""Single-model MobileNetV3 transfer learning, validation calibration, locked test."""
from balance import verify_receipt

import argparse, hashlib, json, pathlib, random, time
import numpy as np
import torch
from torch import nn
from torch.utils.data import Dataset,DataLoader,WeightedRandomSampler
from torchvision import models, transforms
from sklearn.metrics import classification_report,confusion_matrix,f1_score,accuracy_score
from kit import ROOT,LABELS,validate,decode,read_ref,digest
WEIGHTS=ROOT/'weights/mobilenet_v3_small-047dcff4.pth'
EXPECTED='047dcff4addef86ea5bc2eff13c9614dc11f47ab1160d0a71a25e7db994f4e1f'
MEAN=[.485,.456,.406]; STD=[.229,.224,.225]
def transform(train=False):
    # aspect-preserving letterbox to avoid losing border defects
    return transforms.Compose([transforms.Lambda(square), *([transforms.ColorJitter(.2,.2,.15,.02),transforms.RandomHorizontalFlip()] if train else []),transforms.ToTensor(),transforms.Normalize(MEAN,STD)])
def square(im):
    from PIL import Image
    im=im.copy();im.thumbnail((224,224),Image.Resampling.BILINEAR)
    # upscale smaller images consistently
    if max(im.size)<224:
        ratio=224/max(im.size);im=im.resize(tuple(max(1,round(x*ratio)) for x in im.size),Image.Resampling.BILINEAR)
    canvas=Image.new('RGB',(224,224),(124,116,104));canvas.paste(im,((224-im.width)//2,(224-im.height)//2));return canvas
class Images(Dataset):
    def __init__(self,rr,training=False):self.rr=rr;self.t=transform(training)
    def __len__(self):return len(self.rr)
    def __getitem__(self,i):
        r=self.rr[i];return self.t(decode(read_ref(r['path']))),LABELS.index(r['label'])
def build():
    if digest(WEIGHTS.read_bytes())!=EXPECTED:raise ValueError('pretrained weights checksum mismatch')
    m=models.mobilenet_v3_small(weights=None)
    m.load_state_dict(torch.load(WEIGHTS,map_location='cpu',weights_only=True))
    m.classifier[-1]=nn.Linear(m.classifier[-1].in_features,len(LABELS))
    return m
@torch.no_grad()
def logits(m,loader,device):
    m.eval();x=[];y=[]
    for a,b in loader:x.append(m(a.to(device)).cpu());y.append(b)
    return torch.cat(x),torch.cat(y)
def probs(z,temp):return (z/temp).softmax(-1).numpy()
def gate(p,t):
    a=p.argmax(1);c=p.max(1)
    return np.where((a==6)|(c<t),6,a)
def metrics(y,p,t):
    pred=gate(p,t);return {'accuracy':float(accuracy_score(y,pred)),'macro_f1_six':float(f1_score(y,pred,labels=list(range(6)),average='macro',zero_division=0)),'per_class':classification_report(y,pred,labels=list(range(7)),target_names=LABELS,zero_division=0,output_dict=True),'unknown_false_acceptance':float(np.mean(pred[y==6]!=6)),'known_coverage':float(np.mean(pred[y!=6]!=6)),'confusion_matrix':confusion_matrix(y,pred,labels=list(range(7))).tolist()}
def main():
    p=argparse.ArgumentParser();p.add_argument('--manifest',required=True);p.add_argument('--out',required=True);p.add_argument('--epochs',type=int,default=20);p.add_argument('--batch',type=int,default=8);p.add_argument('--threads',type=int,default=4);p.add_argument('--min-per',type=int,default=20);p.add_argument('--device',choices=['cpu','cuda'],default='cpu');p.add_argument('--dev-only',action='store_true');p.add_argument('--dataset-receipt',required=True);a=p.parse_args()
    out=pathlib.Path(a.out).resolve()
    if out.exists() and any(out.iterdir()):raise ValueError('Use an empty run directory; never overwrite a frozen model.')
    out.mkdir(parents=True,exist_ok=True)
    torch.set_num_threads(a.threads);torch.manual_seed(913);random.seed(913);np.random.seed(913)
    rr=verify_receipt(a.manifest,a.dataset_receipt); by={s:[r for r in rr if r['split']==s] for s in ('train','val','test')}
    train=Images(by['train'],True); counts=np.bincount([LABELS.index(r['label']) for r in by['train']],minlength=7)
    sampler=WeightedRandomSampler([1/counts[LABELS.index(r['label'])] for r in by['train']],len(train),replacement=True)
    tr=DataLoader(train,batch_size=a.batch,sampler=sampler,num_workers=0)
    va=DataLoader(Images(by['val']),batch_size=a.batch,num_workers=0)
    te=DataLoader(Images(by['test']),batch_size=a.batch,num_workers=0)
    m=build().to(a.device)
    for q in m.features.parameters():q.requires_grad=False
    opt=torch.optim.AdamW(m.classifier.parameters(),lr=3e-4);best=-1;wait=0;history=[]
    for epoch in range(a.epochs):
        if epoch==3:
            for q in m.features[-3:].parameters():q.requires_grad=True
            opt=torch.optim.AdamW(filter(lambda x:x.requires_grad,m.parameters()),lr=1e-4)
        m.train()
        # keep frozen batch normalization statistics fixed
        m.features.eval()
        if epoch>=3: m.features[-3:].train()
        for x,y in tr:
            opt.zero_grad();loss=nn.functional.cross_entropy(m(x.to(a.device)),y.to(a.device));loss.backward();opt.step()
        z,y=logits(m,va,a.device);score=f1_score(y.numpy(),z.argmax(1).numpy(),labels=list(range(7)),average='macro',zero_division=0)
        history.append({'epoch':epoch+1,'val_macro_f1':float(score)});print(history[-1],flush=True)
        if score>best:best=score;wait=0;torch.save(m.state_dict(),out/'candidate.pth')
        else:wait+=1
        if wait>=5 and epoch>=3:break
    m.load_state_dict(torch.load(out/'candidate.pth',map_location=a.device,weights_only=True));z,y=logits(m,va,a.device)
    # choose temperature and gate using validation only
    temp=min(np.geomspace(.5,5,40),key=lambda t:float(nn.functional.cross_entropy(z/float(t),y)))
    pp=probs(z,float(temp)); yy=y.numpy()
    options=[(float(t),metrics(yy,pp,float(t))) for t in np.arange(.30,.96,.05)]
    feasible=[(t,r) for t,r in options if r['unknown_false_acceptance']<=.05]
    threshold,vm=max(feasible or options,key=lambda x:(x[1]['macro_f1_six'],x[1]['known_coverage']))
    if a.dev_only:
        (out/'validation_only.json').write_text(json.dumps({'validation':vm,'temperature':float(temp),'threshold':threshold,'history':history,'test_not_scored':True},indent=2))
        return
    zt,yt=logits(m,te,a.device);tm=metrics(yt.numpy(),probs(zt,float(temp)),threshold)
    # test is inspected once after freeze; never tune against this output
    m=m.cpu().eval(); sample=torch.zeros(1,3,224,224)
    torch.onnx.export(m,sample,str(out/'candidate.onnx'),input_names=['image'],output_names=['logits'],opset_version=17,dynamo=False,dynamic_axes={'image':{0:'batch'},'logits':{0:'batch'}})
    import onnxruntime as ort
    sess=ort.InferenceSession(str(out/'candidate.onnx'),providers=['CPUExecutionProvider'])
    sample=transform()(decode(read_ref(by['test'][0]['path']))).unsqueeze(0)
    ref=m(sample).detach().numpy();got=sess.run(None,{'image':sample.numpy()})[0]
    parity=float(np.max(np.abs(ref-got)))
    # Quantitative gate on exported model across the frozen test set, not only PyTorch.
    exported=[]; exported_labels=[]
    for x,y in te:
        out_z=sess.run(None,{'image':x.numpy()})[0]
        exported.append(out_z);exported_labels.extend(y.numpy().tolist())
    onnx_z=np.concatenate(exported)
    parity=max(parity,float(np.max(np.abs(onnx_z-zt.numpy()))))
    tm=metrics(np.asarray(exported_labels),probs(torch.from_numpy(onnx_z),float(temp)),threshold)
    for _ in range(5):sess.run(None,{'image':sample.numpy()})
    timings=[]
    for _ in range(30):
        start=time.perf_counter();sess.run(None,{'image':sample.numpy()});timings.append((time.perf_counter()-start)*1000)
    p95=float(np.percentile(timings,95))
    checks={'accuracy':tm['accuracy']>=.85,'macro_f1':tm['macro_f1_six']>=.8,'per_category_f1':all(tm['per_class'][c]['f1-score']>=.75 for c in LABELS[:6]),'garbage_recall':tm['per_class']['garbage_accumulation']['recall']>=.85,'unknown_false_acceptance':tm['unknown_false_acceptance']<=.05,'onnx_parity':parity<=1e-3,'cpu_session_p95_ms':p95<=1000,'size':(out/'candidate.onnx').stat().st_size<=30*1024**2}
    import subprocess, sys
    cpu = json.loads(subprocess.check_output([
        sys.executable, str(ROOT/'benchmark_cpu.py'), str(out/'candidate.onnx'), str(a.manifest)
    ], text=True))
    checks.update(ram=cpu['peak_additional_bytes']<=500_000_000,
                  decode_p95=cpu['decode_and_session_p95_ms']<=1000,
                  size=(out/'candidate.onnx').stat().st_size<=30_000_000)
    report={'cpu_process':cpu,'labels':LABELS,'validation':vm,'test':tm,'temperature':float(temp),'threshold':threshold,'history':history,'manifest_sha256':digest(pathlib.Path(a.manifest).read_bytes()),'onnx_sha256':digest((out/'candidate.onnx').read_bytes()),'onnx_parity_max_abs':parity,'cpu_session_p95_ms':p95,'release_checks':checks,'numeric_gates_passed':all(checks.values()),'human_release_approval':False,'limitations':'No source independence guarantee, site audit and physical device testing still required; session latency excludes decoding and API overhead.'}
    (out/'evaluation.json').write_text(json.dumps(report,indent=2));print(json.dumps(checks,indent=2))
if __name__=='__main__':main()
