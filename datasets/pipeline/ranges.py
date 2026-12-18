from prepare import *
from foot_download import unpack
import struct
class Partial(io.RawIOBase):
 def __init__(self,key,url,n):
  self.i=0;self.key=key;self.N=n;self.url=url
 def tell(self):return self.i
 def seek(self,o,w=0):self.i=max(0,[0,self.i,self.N][w]+o);return self.i
 def seekable(self):return True
 def get(self,pos,n):
  n=min(n,self.N-pos);assert 0<n<30000000
  guard(n)
  with session().get(self.url,headers={'Range':f'bytes={pos}-{pos+n-1}'},stream=True,timeout=35) as r:
   if r.status_code!=206 or not r.headers.get('Content-Range','').startswith(f'bytes {pos}-{pos+n-1}/'):raise ValueError('range '+str(r.status_code))
   return r.content
 def read(self,n=-1):
  if n<0:n=self.N-self.i
  if not n:return b''
  p=P(self.key+'.tail')
  if not p.exists():p.write_bytes(self.get(self.N-65536,65536))
  if self.i>=self.N-65536:b=p.read_bytes()[self.i-self.N:][:n]
  else:
   q=P(self.key+str(self.i)+'_'+str(n)+'.idx')
   if not q.exists():q.write_bytes(self.get(self.i,n))
   b=q.read_bytes()
  self.i+=len(b);return b
 def member(self,i):
  b=self.get(i.header_offset,i.compress_size+1024)
  return unpack(b,i,i.header_offset)
def urban():
 return Partial('urban','https://www.kaggle.com/api/v1/datasets/download/abhranta/urban-visual-pollution-dataset',2343520109)
if __name__=='__main__':
 u=urban();z=zipfile.ZipFile(u);print(len(z.namelist()))
 for i in z.infolist():
  if i.filename.endswith('.csv'):
   print(i.filename,i.file_size)
   if i.file_size<20000000:P('ksa_'+P(i.filename).name).write_bytes(u.member(i))
