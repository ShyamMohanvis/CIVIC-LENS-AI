from make_supervised import *
from vision import prep, Vision
import numpy as np
p=read('supervised/pool')
assert hashlib.sha256((D/'pool.json').read_bytes()).hexdigest()=='48573e63fc0023aab583ead408b69935faecce263a54419691a7def624e24672'
# Visually screened provisional positives only, keyed by contact sheet position.
indices={
'pothole':[249,292,316,410,423,477,487,489,492,495,496,498,499,503,511,515,520,525],
'garbage':[251,252,253,254,255,256,264,265,268,269,273,274,277,282,283,289,290,291,293,294,296,299,306,307,310,312,313,315,317,319],
'electricity':[54,339,340,344,346,347,348,354,356,357,358],
'water':[64,66,87,101,106,117,130,171,178,342,350,352,353,461],
'open_manhole':[65,189,191,333,336,337,427,488,528,530,531],
'infrastructure':[107,134,179,183,184,202,232,245,246,247,248,280,286,295,308,323,326,328,329,330],
'background':[0,1,3,5,6,8,10,11,12,15,20,21,25,28,30,31,32,33,37,40,44,46,47,50,72,74,79,82,85,92,102,118,120,131,138,142,144,157,163,173,177,193,203,210,212,217,226,235,242,243,397,406,421,443,444]}
sel=[]
for label,ix in indices.items():
 for i in ix:
  r=p[i];im=prep(content(r));r.update(label=label,review='AI visual development only',sheet=i)
  if r['source'].startswith('https:'):r['event']='flickr:'+r['source'].split('/')[-2]
  sel.append(r)
print(len(sel),flush=True)
def feat(x):
 net=Vision('clip')
 for i in range(0,len(x),12):
  ims=[]
  for r in x[i:i+12]:
   im=decode(content(r));im.thumbnail((400,400));ims.append(im)
  yield net.encode(ims)
other=list(archive())+read('screen17')+[a for f in ('extended24','accept24') for x in read(f) for a in x['inputs']]
x=np.concatenate(list(feat(sel+other)))
sim=x[:len(sel)]@x.T
for i in range(len(sel)):
 for j in np.flatnonzero(sim[i]>.932):
  if j>i:print('review',sel[i]['sheet'],sel[j]['sheet'] if j<len(sel) else 'old'+str(j-len(sel)),round(sim[i,j],3))
print('author dupes',[(k,[r['sheet'] for r in sel if r['author']==k]) for k,n in Counter(x['author'] for x in sel).items() if k and n>1])
(D/'reviewed.json').write_text(json.dumps(sel,indent=1))

# Lock only approved development positions. Do not derive truth from model output.
frozen=read('supervised_data')
for r in frozen:
 selected=next(x for x in sel if x['sha256']==r['sha256'])
 assert selected['label']==r['label'] and selected['event']==r['event']
controls=read('supervised/hard')
expanded=read('supervised_expanded')
assert expanded[:len(frozen)]==frozen
for r in expanded[len(frozen):]:
 assert controls[int(r['sheet'][7:])]['sha256']==r['sha256']
