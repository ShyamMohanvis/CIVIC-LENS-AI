import urllib.request as u,io,zipfile
class Remote(io.RawIOBase):
 pos=0
 def seek(self,v,w=0):
  self.pos=[0,self.pos,3523274853][w]+v;return self.pos
 def tell(self):return self.pos
 def read(self,n=-1):
  n=min(n if n>=0 else 3523274853-self.pos,25000000)
  if not n:return b''
  a=self.pos
  with u.urlopen(u.Request('https://huggingface.co/datasets/liup93/manhole/resolve/main/manholev2.0_cp.yolov8.zip',headers={'Range':f'bytes={a}-{a+n-1}'}),timeout=20) as f:
   assert f.status==206
   print(f.headers.get("Content-Range"),n);b=f.read(n);self.pos+=len(b);return b
z=zipfile.ZipFile(Remote())
print([i for i in z.namelist() if i.endswith(('yaml','txt')) and 'labels' not in i][:5])
for n in z.namelist():
 if n.endswith('yaml'):print(z.read(n)[:480])

import json
json.dump([(i.filename,i.header_offset,i.compress_size) for i in z.infolist()],open('hf_index.json','w'))
for n in z.namelist():
 if n.endswith('README.roboflow.txt'):print(z.read(n)[-960:])
