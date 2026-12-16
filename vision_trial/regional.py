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
