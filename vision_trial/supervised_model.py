"""Common inference code for the offline and shadow-only supervised models."""
from pathlib import Path
from PIL import Image, ImageOps
import hashlib, json, time
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from torchvision import models, transforms as T
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'supervised'
LABELS=['pothole','garbage','electricity','water','open_manhole','infrastructure','background']
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def letterbox(im,side=224):
    return ImageOps.pad(im,(side,side),method=Image.Resampling.BILINEAR,color=im.resize((1,1)).getpixel((0,0)))
def reduced(im):
    im.thumbnail((640,640))
    return im
def views(im):
    # Context plus overlapping tiles. No boxes or labels needed at inference.
    w,h=im.size
    dx,dy=int(w*.36),int(h*.36)
    return [letterbox(im)]+[letterbox(im.crop((x,y,x+w-dx,y+h-dy))) for x in (0,dx) for y in (0,dy)]
transform=T.Compose([T.ToTensor(),T.Normalize([.485,.456,.406],[.229,.224,.225])])
def cnn(name,init=False):
    if name=='mobile':
        m=models.mobilenet_v3_small(weights=None)
        p=ROOT.parent/'classifier_v2/weights/mobilenet_v3_small-047dcff4.pth'
        check='047dcff4addef86ea5bc2eff13c9614dc11f47ab1160d0a71a25e7db994f4e1f'
    elif name=='efficient':
        m=models.efficientnet_b0(weights=None)
        p=OUT/'efficientnet_b0_rwightman-7f5810bc.pth'
        check='7f5810bc96def8f7552d5b7e68d53c4786f81167d28291b21c0d90e1fca14934'
    else:
        raise ValueError('unsupported architecture')
    if init:
        if sha(p)!=check:raise ValueError('backbone hash mismatch')
        m.load_state_dict(torch.load(p,map_location='cpu',weights_only=True))
    m.features.requires_grad_(False)
    m.features[-2:].requires_grad_(True)
    m.classifier[-1]=nn.Linear(m.classifier[-1].in_features,len(LABELS))
    return m
def embed(encoder,images):
    batch=[v for im in images for v in views(im)]
    z=torch.stack([encoder.pre(v) for v in batch]).to(encoder.device)
    with torch.no_grad(),torch.amp.autocast('cuda',enabled=str(encoder.device).startswith('cuda')):
        feat=F.normalize(encoder.net(z).float()).reshape(len(images),5,-1)
    return feat
def pool(feat,tiles):
    context=feat[:,0]
    if not tiles:return context
    local=feat[:,1:]
    return torch.cat((context,F.normalize(local.mean(1))*.7,F.normalize(local.amax(1))*.45),1)
def decision(logits,temp,floor):
    prob=(logits/temp).softmax(-1)
    if not torch.isfinite(prob).all():raise ValueError('invalid posterior')
    peak,k=prob.max(-1)
    return torch.where(peak>=floor,k,6),peak
def classify(net,mode,encoder,im):
    im=reduced(im)
    if mode.startswith('clip'):
        if mode=='clip_full':
            with torch.amp.autocast('cuda',enabled=str(encoder.device).startswith('cuda')):
                z=encoder.net(encoder.pre(letterbox(im))[None].to(encoder.device))
            return net(F.normalize(z.float()))
        return net(pool(embed(encoder,[im]),True))
    x=transform(letterbox(im))[None].to(next(net.parameters()).device)
    with torch.amp.autocast('cuda',enabled=x.is_cuda):
        return net(x).float()
def metrics(y,h):
    m=np.zeros((7,7),int)
    for i,j in zip(y,h,strict=True):m[int(i),int(j)]+=1
    tp=m.diagonal();f=2*tp/np.maximum(1,m.sum(1)+m.sum(0))
    return dict(n=int(m.sum()),accuracy=float(tp.sum()/m.sum()),macro_f1=float(f[:6].mean()),
                seven_macro_f1=float(f.mean()),f1=dict(zip(LABELS,f.tolist())),
                background_false_accept=float(1-tp[6]/m[6].sum()) if m[6].sum() else None,
                suggested=int(m[:,:6].sum()),confusion=m.tolist())
