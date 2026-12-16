"""Supervised transfer on a locked experimental development manifest."""
import gc, shutil, random, copy, sys
from supervised_model import *
from make_supervised import content, decode, archive, read, dh
from vision import prep, Vision
from collections import Counter
SEED=201913
torch.set_num_threads(3)
torch.backends.cudnn.benchmark=False
torch.backends.cudnn.deterministic=True
def seed():
    random.seed(SEED);np.random.seed(SEED);torch.manual_seed(SEED)
def capacity():
    if shutil.disk_usage('D:/').free<10*1024**3+180*1024**2:raise RuntimeError('disk reserve')
def audit(records):
    old=list(archive())+sum((read(name) for name in ('pending17','screen17','publisher_cases','fresh_road')),[])
    old.extend(x for name in ('extended24','accept24') for case in read(name) for x in case['inputs'])
    assert not {r['sha256'] for r in old}.intersection(r['sha256'] for r in records)
    assert len(records)==len({r['event'] for r in records})==len({r['sha256'] for r in records})
    assert all(set(r['label'] for r in records if r['split']==sp)==set(LABELS) for sp in ('train','tune','cal','select'))
    refs=[dh(content(r)) for r in old if 'path' in r]
    near=64
    for r in records:
        h=dh(content(r))
        near=min(near,min((h^k).bit_count() for k in refs))
        refs.append(h)
    assert near>8,near
    return near
def xy(groups,labels,device):
    return {k:torch.tensor([labels[i] for i in idx],device=device) for k,idx in groups.items()}
augment=T.Compose([T.RandomHorizontalFlip(),T.RandomAffine(6,translate=(.028,.028),scale=(.92,1.10),interpolation=T.InterpolationMode.BILINEAR,fill=(115,115,115)),T.ColorJitter(.22,.22,.16,.015)])
def image(i,aug=False):
    im=pics[i]
    if not aug:return im
    if records[i].get('boxes') and random.random()<.55:
        # Optional close view of annotated training defects only.
        a,b,c,d=max(records[i]['boxes'],key=lambda z:(z[2]-z[0])*(z[3]-z[1]))
        w,h=orig[i];sx=im.width/w;sy=im.height/h
        side=max(120,random.uniform(1.8,3.1)*max((c-a)*sx,(d-b)*sy))
        x,y=(a+c)*sx/2,(b+d)*sy/2
        im=im.crop((max(0,x-side/2),max(0,y-side/2),min(im.width,x+side/2),min(im.height,y+side/2)))
    return augment(im)
def balanced():
    n=24
    ids=[]
    for xs in by_class:
        ids+=random.sample(xs,min(n,len(xs)))+random.choices(xs,k=max(0,n-len(xs)))
    random.shuffle(ids)
    return ids
def batch(ids,aug=False):
    return torch.stack([transform(letterbox(image(i,aug))) for i in ids]).to(device)
def measure(fn):
    t=time.perf_counter()
    z=fn()
    torch.cuda.synchronize()
    return z,1000*(time.perf_counter()-t)
def train(name,encoder=None,bank=None):
    seed();capacity();gc.collect();torch.cuda.empty_cache();torch.cuda.reset_peak_memory_stats()
    clip=encoder is not None
    t0=time.perf_counter()
    probes={}
    if clip:
        x=pool(bank.flatten(0,1),name=='clip_tiles').reshape(*bank.shape[:2],-1)
        net=nn.Linear(x.shape[2],7).to(device)
        opt=torch.optim.AdamW(net.parameters(),lr=.035,weight_decay=.02)
        bs=42
    else:
        net=cnn(name,True).to(device).eval()
        opt=torch.optim.AdamW([{'params':net.features[-2:].parameters(),'lr':.00022},{'params':net.classifier.parameters(),'lr':.001}],weight_decay=.01)
        # Measure real forward + backward without touching weights or BN.
        for n in [8,16,32]:
            try:
                b=batch((groups['train']*2)[:n])
                def probe():
                    net.zero_grad(set_to_none=True)
                    with torch.amp.autocast('cuda'):net(b).float().sum().backward()
                probe();torch.cuda.synchronize()
                _,ms=measure(probe)
                probes[n]=dict(ms_image=ms/n,peak_mb=torch.cuda.max_memory_allocated()/2**20)
                del b
            except torch.cuda.OutOfMemoryError:
                net.zero_grad(set_to_none=True);torch.cuda.empty_cache();break
        bs=min((n for n in probes if probes[n]['peak_mb']<1650),key=lambda n:probes[n]['ms_image'])
    scaler=torch.amp.GradScaler('cuda')
    def forward(ids,aug):
        if clip:
            which=torch.randint(x.shape[0],(len(ids),),device=device) if aug else 0
            z=x[which,ids]
        else:z=batch(ids,aug)
        with torch.amp.autocast('cuda'):return net(z).float()
    @torch.no_grad()
    def evaluate(split):
        net.eval()
        ids=groups[split]
        return torch.cat([forward(ids[i:i+bs],False) for i in range(0,len(ids),bs)])
    hist=[];best=1e9
    for e in range(40 if clip else 24):
        net.train()
        if not clip:net.features.eval() # fixed running stats, last two blocks retain gradients
        order=balanced();losses=[]
        for j in range(0,len(order),bs):
            ids=order[j:j+bs]
            opt.zero_grad(set_to_none=True)
            loss=F.cross_entropy(forward(ids,True),target[ids],label_smoothing=.035)
            if not torch.isfinite(loss):raise ValueError('loss')
            scaler.scale(loss).backward()
            scaler.unscale_(opt);torch.nn.utils.clip_grad_norm_(net.parameters(),2.)
            scaler.step(opt);scaler.update()
            losses.append(loss.item())
        score=F.cross_entropy(evaluate('tune'),y['tune']).item()
        hist.append([float(np.mean(losses)),score])
        if score<best-.001:
            best=score;epoch=e;state=copy.deepcopy(net.state_dict())
        if e-epoch>=5:break
    net.load_state_dict(state);net.eval()
    cal=evaluate('cal')
    temp=min(np.geomspace(.35,5,121),key=lambda t:F.cross_entropy(cal/float(t),y['cal']).item())
    prob=(cal/float(temp)).softmax(1)
    # No optimistic quantile from a tiny control pool. Reject every false
    # suggestion on calibration controls and retain an absolute safety floor.
    floor=max(.65,float(prob[y['cal']==6,:6].max().item())+1e-5)
    logits=evaluate('select')
    predicted,peaks=decision(logits,float(temp),floor)
    raw=metrics(y['select'],logits.argmax(1))
    safe=metrics(y['select'],predicted)
    path=RUN/(name+'.pt')
    torch.save({k:v.cpu() for k,v in net.state_dict().items()},path)
    times=[]
    with torch.inference_mode():
        for i in groups['select'][:3]+groups['select']:
            _,ms=measure(lambda:classify(net,name,encoder,pics[i].copy()))
            times.append(ms)
    result=dict(model=name,checkpoint=sha(path),batch=bs,probes=probes,epochs=len(hist),best_epoch=epoch+1,
       loss=hist,temp=float(temp),floor=floor,cal_nll=[F.cross_entropy(z,y['cal']).item() for z in (cal,cal/float(temp))],
       raw=raw,safe=safe,predictions=[dict(sha256=records[i]['sha256'],winner=LABELS[int(z.argmax())],confidence=float(p),decision=LABELS[int(h)]) for i,z,p,h in zip(groups['select'],logits,peaks,predicted)],
       peak_alloc_mib=torch.cuda.max_memory_allocated()/2**20,peak_reserved_mib=torch.cuda.max_memory_reserved()/2**20,
       inference_ms=np.percentile(times[3:],[50,95]).tolist(),seconds=time.perf_counter()-t0)
    (RUN/(name+'.json')).write_text(json.dumps(result,indent=1))
    print(name,bs,len(hist),raw['accuracy'],safe['accuracy'],safe['macro_f1'],safe['background_false_accept'],result['inference_ms'],flush=True)
    return result
def features(enc):
    variants=[]
    for j in range(5):
        ids=groups['train'] if j else list(range(len(records)))
        z=torch.cat([embed(enc,[image(i,j>0) for i in ids[t:t+4]]) for t in range(0,len(ids),4)])
        if j:
            x=variants[0].clone();x[ids]=z
        else:x=z
        variants.append(x)
    return torch.stack(variants)
if __name__=='__main__':
    seed();capacity()
    device='cuda'
    expanded='--expanded' in sys.argv
    path=ROOT/('supervised_expanded.json' if expanded else 'supervised_data.json')
    RUN=OUT/('expanded' if expanded else 'initial')
    RUN.mkdir(exist_ok=False)
    if expanded:
        original=json.loads((ROOT/'supervised_data.json').read_bytes())
        assert json.loads(path.read_bytes())[:len(original)]==original
    records=json.loads(path.read_bytes())
    near=audit(records)
    labels=[LABELS.index(r['label']) for r in records]
    target=torch.tensor(labels,device=device)
    groups={s:[i for i,r in enumerate(records) if r['split']==s] for s in ['train','tune','cal','select']}
    by_class=[[i for i in groups['train'] if labels[i]==k] for k in range(7)]
    y=xy(groups,labels,device)
    pics=[];orig=[]
    for r in records:
        im=prep(content(r));orig.append(im.size);pics.append(reduced(im))
    result=dict(data=sha(path),seed=SEED,nearest_dhash=near,device=torch.cuda.get_device_name(),torch=torch.__version__,
                counts={s:dict(Counter(records[i]['label'] for i in ids)) for s,ids in groups.items()},
                exposures_per_class=24,runs=[])
    print(result,flush=True)
    for name in ['mobile','efficient']:
        result['runs'].append(train(name))
    gc.collect();torch.cuda.empty_cache();seed()
    torch.cuda.reset_peak_memory_stats()
    enc=Vision('clip',device=device)
    t=time.perf_counter();bank=features(enc)
    result['embed_seconds']=time.perf_counter()-t
    result['embed_peak_mib']=torch.cuda.max_memory_allocated()/2**20
    for name in ['clip_full','clip_tiles']:
        result['runs'].append(train(name,enc,bank))
    def rank(run):
        return (run['safe']['background_false_accept']<=.05,run['safe']['macro_f1'],run['raw']['macro_f1'],-run['inference_ms'][0])
    result['winner']=max(result['runs'],key=rank)['model']
    result['approved']=False
    (RUN/'comparison.json').write_text(json.dumps(result,indent=1))
    print('shadow only',result['winner'])
