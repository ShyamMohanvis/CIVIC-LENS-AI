from engine import *
name='clip'
model=Engine(name)
cfg=json.load(open(name+'.config.json'))
ref={r['id']:r['scores'] for r in json.load(open(name+'.results'))['outputs']}
with torch.inference_mode():
 for module in model.net.transformer.resblocks:
  torch.ao.quantization.quantize_dynamic(module.mlp,{torch.nn.Linear},dtype=torch.qint8,inplace=True)
 changes=[];diff=[];ms=[]
 for r in rows('evaluation.csv'):
  if r['split']!='calibration' or not ref[r['id']]:continue
  b=read_ref(r['path']);t=time.perf_counter();s=model.scores(b);ms.append((time.perf_counter()-t)*1000)
  a=ref[r['id']];diff.append(float(np.max(np.abs(np.array(s)-a))))
  if choose(s,**cfg)!=choose(a,**cfg):changes.append(r['id'])
 info=dict(samples=len(diff),max_score_delta=max(diff),changed_predictions=changes,p95_ms=float(np.percentile(ms[1:],95)),parity=max(diff)<=.001 and not changes)
 Path('int8.json').write_text(json.dumps(info,indent=2));print(info)
