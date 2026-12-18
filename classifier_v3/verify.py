import io
from PIL import Image
from predict import *
assert classify(None,b'',{})['category'] is None
dummy=object.__new__(Engine)
b=io.BytesIO();Image.new('RGB',(128,128)).save(b,format='PNG')
for raw in (b.getvalue(),b'corrupt'):
 assert classify(dummy,raw,{})==dict(category=None,confidence=None,review_required=True)
assert choose([.2,.2,.1,.1,.1,.1,.1])=='abstain'
assert choose([.2]*6+[.25])=='unknown'
for name in ('mobile','clip'):
 a=json.loads(Path(name+'.results').read_text())
 assert len(a['outputs'])==len(rows('evaluation.csv'))
 assert len(set(r['sha256'] for r in rows('evaluation.csv')))==66
 states={}
 for r in rows('evaluation.csv'):
  assert states.setdefault(r['group'],r['split'])==r['split']
 print(name,len(a['outputs']),'rows')
print('PASS fallbacks, decision checks, manifest consistency')
