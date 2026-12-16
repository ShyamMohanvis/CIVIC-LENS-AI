from pathlib import Path
import json,csv,hashlib,statistics,math
root=Path(__file__).resolve().parent
def read(name):return json.loads((root/(name+'.json')).read_text())
def lines(name):return (root/(name+'.log')).read_text(encoding='utf8').splitlines()
cfg=read('trial')
assert cfg['approved'] is False
for k in ['clip','mobile']:
 assert hashlib.sha256((root/(k+'_text.npy')).read_bytes()).hexdigest()==cfg[k]['text_sha']
for k,d in cfg['probes'].items():assert hashlib.sha256((root/(k+'.npy')).read_bytes()).hexdigest()==d
report={}
old=json.loads((root.parent/'classifier_v6/current.json').read_text())
report['mobilenet_v3_frozen_reference']={k:old[k] for k in ('n','accuracy','macro','min_civic','false_accept')}
for k in ['clip_baseline','clip','mobile_baseline','mobile','combined']:
 r=read('combined') if k=='combined' else read('metrics')[k]
 report[k]={s:{a:r[s][a] for a in ['n','correct','accepted','right','macro','accuracy','fa','neg','rejected']} for s in ['cal','val','challenge']}
 for s in ['challenge']:report[k][s]['macro']=None
live=read('live');assert len(live)==38
expect={r['id']:r['prediction'] for r in read('combined')['decisions'] if r['split'] in ['val','challenge']}
assert {r['id']:r['decision'] for r in live}==expect
times=[r['ms'] for r in live]
report['live']=dict(n=len(times),median_ms=statistics.median(times),p95_ms=statistics.quantiles(times,n=100,method='inclusive')[94])
report['controlled_duplicates']=read('synthetic')['summary']
for s in ['dev','audit']:
 pairs=read('documentary-'+s)
 tp=sum(p['truth'] and p['review'] for p in pairs);fp=sum(not p['truth'] and p['review'] for p in pairs)
 pos=sum(p['truth'] for p in pairs)
 report['documentary_'+s]=dict(tp=tp,fp=fp,fn=pos-tp,tn=len(pairs)-pos-fp,recall=tp/pos,precision=tp/(tp+fp),same_caption=sum(p['truth'] and p['captionEqual'] for p in pairs),closest_negative_m=min((p['meters'] for p in pairs if not p['truth']),default=None))
for k in ['browser','api-check','api','qa','upload','suite']:report[k]=lines(k)
assert report['suite']==["[('api', 0), ('qa', 0), ('upload', 0)]"]
assert report['qa'].count('width 375')==4 and 'rotation 200 replay 401' in report['qa']
assert not any('render error' in l for l in report['qa'])
assert 'PASS protected code at rest' in report['api']
assert report['browser'].count('width 375')==7 and report['browser'][-1].startswith('PASS')
assert 'retry matched' in report['upload']
report['builds']={k:[x for x in lines(k) if 'built in' in x or 'index-' in x and '.js' in x] for k in ['manual-build','build']}
assert all('built in' in l[-1] for l in report['builds'].values())
(root/'verification.json').write_text(json.dumps(report,indent=2))
print('PASS all checks',report['live'],report['documentary_audit'])
