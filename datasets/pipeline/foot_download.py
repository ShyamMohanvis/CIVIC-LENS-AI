from foot import *
import zlib,struct,csv,collections
from PIL import Image,ImageOps
def unpack(b,i,base):
 pos=i.header_offset-base
 assert b[pos:pos+4]==b'PK\x03\x04'
 j=pos+30+sum(struct.unpack_from('<HH',b,pos+26));raw=b[j:j+i.compress_size]
 if i.compress_type==8:raw=zlib.decompress(raw,-15)
 if zlib.crc32(raw)!=i.CRC or len(raw)!=i.file_size:raise ValueError('bad CRC')
 return raw
def main():
 guard();P('footpaths').mkdir(exist_ok=True)
 z=zipfile.ZipFile(Remote());url=Remote().url
 mapping={r[0]:r[1] for r in list(csv.reader(open('foot0')))[1:] if len(r)>=2}
 def one(i):
  p=P('footpaths')/(P(i.filename).stem+'.jpg')
  if p.with_suffix('.json').exists():return 'cached'
  try:
   m=z.getinfo(i.filename[:-3]+'png')
   label=mapping[P(m.filename).name]
   if label.lower() not in ['low','medium','high','severe']:return 'label'
   lo=i.header_offset;hi=m.header_offset+m.compress_size+512
   if hi-lo>24000000 or hi<=lo:return 'size'
   guard(hi-lo)
   with session().get(url,headers={'Range':f'bytes={lo}-{hi-1}'},stream=True,timeout=50) as r:
    if r.status_code!=206 or not r.headers['Content-Range'].startswith(f'bytes {lo}-'):return 'range'
    b=r.content
   raw=unpack(b,i,lo);mask=Image.open(io.BytesIO(unpack(b,m,lo))).convert('L')
   im=Image.open(io.BytesIO(raw))
   if im.size!=mask.size or mask.getextrema()[0]==mask.getextrema()[1]:return 'mask'
   sha=hashlib.sha256(raw).hexdigest()
   im.draft('RGB',(1280,1280));im=ImageOps.exif_transpose(im).convert('RGB');im.thumbnail((1280,1280))
   im.save(p,quality=94,exif=b'')
   save(p.with_suffix('.json'),dict(member=i.filename,original_sha=sha,size=len(raw),severity=label,path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
   return 'ok'
  except Exception as e:return str(e)[:22]
 jobs=sorted([i for i in z.infolist() if '/Train/' in i.filename and i.filename.endswith('.jpg')],key=lambda i:i.file_size)
 stats=collections.Counter()
 with cf.ThreadPoolExecutor(5) as ex:
  for r in ex.map(one,jobs):
   stats[r]+=1;save('foot_progress.json',stats)
if __name__=='__main__':main()
