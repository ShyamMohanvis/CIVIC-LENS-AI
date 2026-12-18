from structures import *
from visual import sheet
a=[r for r in read('struct_labels.json') if all(v[0] in ('damage','crack')for v in r['rects'])and any(v[0]=='damage' and v[3]*v[4]>.035 for v in r['rects'])]
print(len(a))
byname={r['file']:r for r in sorted(a,key=lambda r:hashb(r['file'].encode()))[:350]}
jobs=[]
for i in z.infolist():
 if P(i.filename).name not in byname:continue
 if not jobs or i.header_offset-jobs[-1][-1].header_offset-jobs[-1][-1].compress_size>390000 or i.header_offset-jobs[-1][0].header_offset>6000000:jobs.append([])
 jobs[-1].append(i)
P('structures').mkdir(exist_ok=True)
def batch(g):
 try:
  lo=g[0].header_offset;b=span(u,lo,min(u.N,g[-1].header_offset+g[-1].compress_size+300))
  for i in g:
   raw=unpack(b,i,lo);r=byname[P(i.filename).name];im,o=decode(raw)
   if im.size!=(416,416)or o!=1:continue
   p=P('structures')/r['file'];p.write_bytes(raw)
   save(p.with_suffix('.json'),dict(r,path=str(p),sha256=hashb(raw),member=i.filename))
 except Exception as e:print('failure',str(e)[:60])
with cf.ThreadPoolExecutor(5)as ex:
 for j,_ in enumerate(ex.map(batch,jobs)):
  if j%20==0:print(j,len(jobs))
s=[read(p)for p in sorted(P('structures').glob('*.json'))];print(len(s));sheet(s,'construction')
