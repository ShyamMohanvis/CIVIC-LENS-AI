from api import *
import hashlib,os
from PIL import ImageFilter,ImageOps
names=['Road pothole','Water-filled pothole','Patched road','Garbage accumulation','Empty dustbin','Overflowing dustbin','Hanging light fixture','Broken light pole','Intact light','Utility pole','Broken leaking pipe','Active water leakage','Rainwater puddle','Uncovered manhole','Closed manhole','Damaged steps','Collapsed wall','Intact structure','Unrelated','Corruption','Extreme blur','Multiple issues','Unavailable','Correction']
spec=[
('pothole','n96 x42'),('pothole','x45 v5-140'),('-','v5-207 c204'),
('garbage','x11 x19'),('-','g32 g117'),('garbage','x5 x87'),
('electricity','original g70'),('electricity','e0 d7'),('-','f25 e159'),('-','g96 c5'),
('water','g45 d46'),('water','n134 v5-118'),('-','v5-184 v5-196'),
('open_manhole','n1 n4'),('-','n55 n67'),('infrastructure','g0 g1'),('infrastructure','n72 n75'),('-','v5-9 v6-14'),
('-','n7 x157'),('reject','x12 n2'),('-','x153 n103'),('mixed','x37 g127 x11+n96 n4+x87'),('-','n1 x5'),('override','original n96')]
def photo(n):
 if n=='original':return Path('original.jpg'),{}
 if n[0] in 'nxv':
  r=next(t for t in data if t['id']==n)
  return root.parent/'classifier_v6'/r['path'],r
 path={'a':'../classifier_v3/new','c':'../classifier_v5/new','d':'../classifier_v6/new','e':'../product_qa/provenance','f':'last','g':'new24'}[n[0]]
 r=list(csv.DictReader(open(path+'.csv',encoding='utf8')))[int(n[1:])]
 if n[0] in 'gf':
  checks=list(csv.DictReader(open(path+'-rights.csv',encoding='utf8')))
  z=next(z for z in checks if z['source']==r['source'])
  assert z['creator_seen']==z['photo_id_seen']=='True' and z['license_element'] in r['license'],n
 assert r.get('pool')!='test_pool'
 return Path(path).parent/r['path'],r
def build():
 rows=[]
 for j,(cat,ids) in enumerate(spec,1):
  for n in ids.split():
   paths=[photo(v) for v in n.split('+')]
   allowed=cat
   if cat=='mixed':
    allowed={'x37':'garbage -','g127':'infrastructure -','x11+n96':'garbage pothole -','n4+x87':'open_manhole garbage -'}[n]
   rows.append(record(j,n,allowed,paths))
 return rows
def record(j,n,cat,paths):
 src=[]
 for p,r in paths:
  h=hashlib.sha256(p.read_bytes()).hexdigest()
  assert h==r.get('sha256',h)
  src.append(dict(path=os.path.relpath(p,root),sha256=h,**{k:r.get(k) for k in ['source','creator','license']}))
 return dict(case=j,name=names[j-1] if j else 'Acceptance',id=n,expect=cat,inputs=src)
def payload(row):
 raw=[]
 for a in row['inputs']:
  b=Path(a['path']).read_bytes()
  assert hashlib.sha256(b).hexdigest()==a['sha256']
  raw.append(b)
 if row['case']==20:return raw[0][:32]
 if row['case']!=21 and len(raw)==1 and len(raw[0])<5*1024**2:return raw[0]
 pics=[ImageOps.exif_transpose(Image.open(io.BytesIO(b))).convert('RGB') for b in raw]
 im=pics[0]
 if len(pics)>1:
  im=Image.new('RGB',(896,448))
  for i,p in enumerate(pics):im.paste(ImageOps.fit(p,(448,448)),(448*i,0))
 if row['case']==21:im=im.filter(ImageFilter.GaussianBlur(min(im.size)*.10))
 im.thumbnail((1600,1600))
 buf=io.BytesIO();im.save(buf,'JPEG',quality=93);return buf.getvalue()
if __name__=='__main__':
 dev=build()
 dev.insert(22,record(11,'a132','water',[photo('a132')]))
 hold=[record(0,r['id'],mapping[r['provisional']] or '-',[(Path('../product_qa')/r['path'],r)]) for r in csv.DictReader(open('../product_qa/balanced.csv',encoding='utf8')) if r['pool']=='test_pool']
 assert len(hold)==7 and len(set(a['sha256'] for r in hold for a in r['inputs']) & {a['sha256'] for r in dev for a in r['inputs']})==0
 for k,rows in [('extended24',dev),('hold24',hold)]:
  p=Path(k+'.json');s=json.dumps(rows,indent=2)
  if p.exists():assert p.read_text()==s
  else:p.write_text(s)
  print(k,len(rows),hashlib.sha256(p.read_bytes()).hexdigest())
