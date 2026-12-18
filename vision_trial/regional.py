"""Paired evidence on the center, full frame and overlapping detail crops."""
import numpy as np
from PIL import ImageOps

def concepts(x,cfg,name):
    context=x@cfg['context24_'+name].T
    detail=x@cfg['detail_'+name].T
    if not np.isfinite(context).all() or not np.isfinite(detail).all():
        raise ValueError('nonfinite regional scores')
    def mean2(a):
        return np.sort(a,axis=-1)[...,-2:].mean(-1)
    return mean2(context.reshape(len(x),-1,3)),np.stack(
        [mean2(g) for g in np.split(detail,[6,12,16,20],axis=1)],axis=1)

def check(im,models,features,cfg,first,second,a,b,target,trace):
    # Return a suggestion only with corroboration. A veto stays manual.
    names=('clip','mobile')
    center=[concepts(features[n],cfg,n) for n in names]
    def both(test):
        return all(test(c[0],d[0],cfg[n]) for n,(c,d) in zip(names,center))
    if target in (0,4) and both(lambda c,d,p:c[2]>=p['floor'] and c[2]-max(c[3],c[4],c[5])>=p['margin']):
        return 'sign'
    if target==2:
        if both(lambda c,d,p:c[7]-c[8]>=p['margin'] and c[7]>=p['floor']) and b!=2:
            return 'utility'
        # A bright source on a predominantly black frame can score as
        # a lamp without revealing the condition of its mounting. Respect
        # a background vote when both context probes prefer intact lamps.
        if 6 in (a,b) and both(lambda c,d,p:c[1]>c[0]):
            luminance = np.asarray(im.convert('L').resize((128,128)))
            underexposed = np.mean(luminance < 16)
            if trace is not None:
                trace['shadow_fraction'] = float(underexposed)
            if underexposed > .5:
                return 'insufficient_fixture_detail'
        if both(lambda c,d,p:c[1]-c[0]>=p['margin'] and d[1]>d[0]):
            return 'intact'
    road=(target==4 and a in (6,7) and b>=6 and
          first[0]>=cfg['clip']['floor'] and second[0]>=cfg['mobile']['floor'] and
          both(lambda c,d,p:d[2]>d[3] and d[2]-d[4]>=p['margin']))
    lamp=(target==2 and a in (6,7) and b>=6 and
          both(lambda c,d,p:d[0]>=p['floor'] and d[0]+p['margin']>d[1] and c[8]>c[7]))
    # For other ambiguous complaints require two models and two matching views.
    pair={1:9,3:11,5:13}.get(target)
    confirm=(pair is not None and a==7 and b==7 and second[:6].argmax()==target and
             both(lambda c,d,p:c[pair]>=p['floor'] and c[pair]-c[pair+1]>=p['margin']))
    if not (road or lamp or confirm):return None
    w,h=im.size
    crops=[ImageOps.pad(im,(336,336),color=im.resize((1,1)).getpixel((0,0)))]
    for x,y in [(0,0),(.38,0),(0,.38),(.38,.38),(.19,.19)]:
        crops.append(im.crop((int(w*x),int(h*y),int(w*(x+.62)),int(h*(y+.62)))))
    votes=[]
    gaps=[]
    for name in names:
        c,d=concepts(models[name].encode(crops),cfg,name)
        floor,margin=cfg[name]['floor'],cfg[name]['margin']
        if lamp:
            gap=d[:,0]-d[:,1]
            votes.append((d[:,0]>=floor)&(gap>0)&(c[:,8]>c[:,7]))
        elif road:
            gap=d[:,2]-np.maximum(d[:,3],d[:,4])
            votes.append((d[:,2]>=floor)&(gap>=margin)&(c[:,3]>c[:,5]))
        else:
            gap=c[:,pair]-c[:,pair+1]
            votes.append((gap>=margin)&(c[:,pair]>=floor))
        gaps.append(gap)
    joint=votes[0]&votes[1]
    if trace is not None:
        trace['regional']={'joint':joint.tolist(),'gaps':[g.tolist() for g in gaps]}
    if lamp:
        # Combined margin budget, same crop, neither model may prefer an intact lamp.
        if np.any(joint & (gaps[0]+gaps[1]>=cfg['clip']['margin']+cfg['mobile']['margin'])):return 2
    elif joint.sum()>=2:
        return 0 if road else target
    return None


def corroborate(im, models, cfg, target, first, second, trace):
    # A centre crop can exclude a small defect. Require both encoders to
    # independently accept the same category on two overlapping regions.
    from vision import scores, supplement
    from calibrate import decide

    if target not in (0, 1, 5):
        return False
    if any(int(v[:6].argmax()) != target or v[target] < cfg[name]['floor']
           or v.max() - v[target] >= cfg[name]['margin']
           for name, v in [('clip', first), ('mobile', second)]):
        return False
    w, h = im.size
    regions = [im.crop((round(w*x), round(h*y), round(w*(x+.65)), round(h*(y+.65))))
               for x,y in [(0,0), (.35,0), (0,.35), (.35,.35), (.175,.175)]]
    support = np.ones(len(regions), dtype=bool)
    for name in ('clip', 'mobile'):
        model = models[name]
        features = model.encode(regions)
        params = cfg[name]
        raw = scores(features, model.text, params['expanded'], params['alpha'])
        if name == 'clip':
            raw = supplement(raw, features, cfg['vectors'])
        if not np.isfinite(raw).all():
            return False
        votes, _ = decide(raw, params)
        if trace is not None:
            trace['crop_'+name] = votes.tolist()
        support &= votes == target
        if support.sum() < 2:
            return False
    return True
