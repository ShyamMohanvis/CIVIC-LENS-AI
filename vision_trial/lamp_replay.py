from api import *
import hashlib
assert requests.get('http://127.0.0.1:5074/health',timeout=3).json()['visionTrial']=='ready'
out=[]
for row,expected in zip(data,pred):
 if row['split'] not in ['challenge','val']:continue
 raw=(root.parent/'classifier_v6'/row['path']).read_bytes()
 assert hashlib.sha256(raw).hexdigest()==row['sha256']
 status,ms,result=upload(raw)
 if status==429:
  print('Rate limited, waiting one minute',flush=True)
  time.sleep(61)
  status,ms,result=upload(raw)
 assert status==200 and result['status']=='ok',(row['id'],status,result)
 assert result['raw_score'] is None and result['review_required']
 observed=result['suggested_category']
 want=mapping.get(expected['prediction'])
 assert observed==want,(row['id'],observed,want)
 if want is None:
  assert (result.get('error_code')=='unknown')==(expected['prediction']=='unknown')
 out.append(dict(id=row['id'],split=row['split'],ms=ms,provisional=row['label'],decision=expected['prediction']))
(root/'lamp-replay.json').write_text(json.dumps(out,indent=2))
print(len(out),'live predictions matched, median ms',statistics.median(r['ms'] for r in out),'p95',statistics.quantiles([r['ms'] for r in out],n=100,method='inclusive')[94])
