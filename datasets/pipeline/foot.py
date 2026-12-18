from acquire import *
import zipfile,io
class Remote(io.RawIOBase):
 def __init__(self):
  self.i=0;self.N=4504525071;self.url=json.load(open('zen.json'))['files'][3]['links']['self']
 def tell(self):return self.i
 def seek(self,o,w=0):self.i=max(0,[0,self.i,self.N][w]+o);return self.i
 def seekable(self):return True
 def read(self,n=-1):
  if n<0:n=self.N-self.i
  if self.i>=self.N-65536:b=P('tail').read_bytes()[self.i-self.N:][:n]
  else:
   assert n<40000000
   p=P('index.part')
   if self.i>self.N-1000000 and p.exists():b=p.read_bytes()
   else:
    with session().get(self.url,headers={'Range':f'bytes={self.i}-{self.i+n-1}'},stream=True,timeout=30) as r:
     if r.status_code!=206 or not r.headers['Content-Range'].startswith(f'bytes {self.i}-'):raise ValueError(str(r.headers.get('Content-Range')))
     b=r.content
    if self.i>self.N-1000000:p.write_bytes(b)
  self.i+=len(b);return b
if __name__=='__main__':
 z=zipfile.ZipFile(Remote());print(len(z.namelist()),[(i.filename,i.compress_size) for i in z.infolist()[::max(1,len(z.namelist())//5)]])
