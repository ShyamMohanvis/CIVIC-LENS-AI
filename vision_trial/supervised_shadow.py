"""Fail-closed diagnostics. Never assign the user-facing suggestion or save data."""
from supervised_model import *
from vision import weights

class Shadow:
    def __init__(self, encoder, manifest=None):
        cfg=json.loads((ROOT/'supervised_lock.json').read_bytes()) if manifest is None else manifest
        mode=cfg['model']
        if mode not in ('mobile','efficient','clip_full','clip_tiles') or cfg['approved'] is not False:
            raise ValueError('unsupported trial')
        if cfg['labels']!=LABELS or cfg['clip_sha']!=weights['clip'] or cfg['implementation']!=sha(ROOT/'supervised_model.py'):
            raise ValueError('trial mismatch')
        if not (.65<=cfg['floor']<=1 and .35<=cfg['temp']<=5):
            raise ValueError('invalid calibration')
        if cfg['round'] not in ('initial','expanded'):raise ValueError('unknown round')
        p=OUT/cfg['round']/(mode+'.pt')
        if sha(p)!=cfg['checkpoint']:raise ValueError('weight mismatch')
        net=nn.Linear(512 if mode=='clip_full' else 1536,7) if mode.startswith('clip') else cnn(mode)
        net.load_state_dict(torch.load(p,map_location='cpu',weights_only=True))
        self.net=net.eval().to(encoder.device)
        self.encoder=encoder
        self.cfg=cfg
    @torch.inference_mode()
    def run(self,im):
        cfg=self.cfg
        logits=classify(self.net,cfg['model'],self.encoder,im.copy())
        label,peak=decision(logits,cfg['temp'],cfg['floor'])
        k=int(label[0])
        return dict(mode='shadow',model=cfg['model'],review_required=True,
                    decision=LABELS[k] if k!=6 else None,raw_top=LABELS[int(logits[0].argmax())],
                    probability=round(float(peak[0]),6))
    def __call__(self,im):
        try:return self.run(im)
        except Exception:return unavailable(im)
def unavailable(_):
    return dict(mode='shadow',review_required=True,decision=None,error='unavailable')
def optional(encoder):
    try:return Shadow(encoder)
    except Exception:return unavailable

def lock():
    # Pin the development choice before any replay. Never promote.
    candidates=[]
    for name in ('initial','expanded'):
        result=json.loads((OUT/name/'comparison.json').read_bytes())
        path='supervised_data.json' if name=='initial' else 'supervised_expanded.json'
        if sha(ROOT/path)!=result['data']:raise ValueError('manifest changed')
        for run in result['runs']:
            candidates.append((name,result,run))
    def rank(trial):
        run=trial[2]
        return (run['safe']['background_false_accept']<=.05,run['safe']['macro_f1'],run['raw']['macro_f1'],-run['inference_ms'][0])
    name,result,selection=max(candidates,key=rank)
    cfg={k:selection[k] for k in ('model','checkpoint','temp','floor')}
    cfg.update(approved=False,labels=LABELS,clip_sha=weights['clip'],data=result['data'],round=name,
               implementation=sha(ROOT/'supervised_model.py'))
    with (ROOT/'supervised_lock.json').open('x',newline='\n') as f:json.dump(cfg,f,indent=2)
    print(cfg)
if __name__=='__main__':lock()
