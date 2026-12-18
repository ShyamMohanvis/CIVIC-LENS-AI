from new_sources import *
import itertools
def span(u,lo,hi):
 p=P(f'{u.key}_{lo}_{hi}.partcache')
 if not p.exists():
  raw=u.get(lo,hi-lo)
  if len(raw)!=hi-lo:raise ValueError('length')
  t=p.with_suffix('.tmp');t.write_bytes(raw);t.replace(p)
 return p.read_bytes()
def main():
 k='community';u=Partial(k,**read(k+'_source.json'));z=zipfile.ZipFile(u)
 P('community').mkdir(exist_ok=True)
 for lo,hi in [(222162038,232614198),(213446087,222162383),(198087752,213446136)]:
  b=span(u,lo,hi)
  for i in z.infolist():
   if lo<=i.header_offset<hi-100 and i.filename.endswith(('.jpg','.txt')):
    p=P('community')/P(i.filename).name
    if i.header_offset+i.compress_size+100<hi:p.write_bytes(unpack(b,i,lo))
  print(lo,len(list(P('community').glob('*.jpg'))),flush=True)
if __name__=='__main__':main()
