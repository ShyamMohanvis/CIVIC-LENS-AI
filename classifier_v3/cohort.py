import sys
sys.path.insert(0,'../classifier_v2')
from kit import *
old=rows('../classifier_v2/normalized.csv')
wiki={r['sha256']:r for r in rows('../classifier_v2/manifests/documentary_manifest.csv')}
new=rows('new.csv');v=rows('review.csv')
out=[]
def add(tag,l,ids,part):
 for i in ids:
  r=(new if tag=='n' else v)[i]
  if tag=='n' and any((int(r['dhash'],16)^int(o['dhash'],16)).bit_count()<=4 for o in old if o['dhash']):
   print('archive collision',i);continue
  if any((int(r['dhash'],16)^int(o['dhash'],16)).bit_count()<=5 for o in out):print('collision',tag,i);continue
  m=wiki.get(r['sha256'],{})
  key=m.get('repaired_incident_group') or r.get('creator') or r['member']
  if any(o['group']==key and o['split']!=part for o in out):print('group',i);continue
  out.append(dict(id=tag+str(i),split=part,label=LABELS[l],group=key,sha256=r['sha256'],path=r['path'],dhash=r['dhash'],source=r.get('url') or 'https://doi.org/10.17632/zndzygc3p3.2',license=r['license'],creator=r.get('creator') or m.get('photographer','QR4Change'),approved='no',review='visual diagnostic only'))
for part,sets in [('calibration',[[99,103],[24,26,32,35,37],[50,53,56,58],[68],[1,4],[72,75],[120,123,124,127,131,134,139]]),('diagnostic',[[96],[29,33,38,40,43,45,47],[34,117],[22,122,134,140,142],[2,11],[74,78],[7,43,50,53,55,57,61,67,70,84,90,109]])]:
 for l,ids in enumerate(sets):
  add('v' if l==1 or (part=='calibration' and l in (2,3,6)) else 'n',l,ids,part)
add('v',2,[52,55,57],'diagnostic')
add('n',3,[182],'calibration')
add('n',6,[163,165,167,171,185,189,190],'diagnostic')
add('n',2,[113],'calibration')
print(Counter((r['split'],r['label']) for r in out))
write('evaluation.csv',out)

