from get_community import *
def main():
 u=Partial('sd',**read('sd_source.json'));z=zipfile.ZipFile(u)
 P('concrete').mkdir(exist_ok=True)
 jobs=[]
 for k,g in itertools.groupby(z.infolist(),lambda i:str(P(i.filename).parent)):
  if 'Decks' in k:continue
  a=list(g);batch=[]
  for i in a:
   if batch and i.header_offset-batch[0].header_offset>7000000:jobs.append(batch);batch=[]
   batch.append(i)
  if batch:jobs.append(batch)
 def run(items):
  lo=items[0].header_offset;last=items[-1]
  b=span(u,lo,last.header_offset+last.compress_size+200)
  for i in items:
   group=i.filename.split('/')[0]+P(i.filename).stem.split('-')[0]
   p=P('concrete')/group;p.mkdir(exist_ok=True)
   kind=i.filename.split('/')[1]
   if len(list(p.glob(kind+'_*.jpg')))>=4:continue
   raw=unpack(b,i,lo);im,o=decode(raw)
   if im.size==(256,256) and o==1:(p/(kind+'_'+P(i.filename).name)).write_bytes(raw)
 with cf.ThreadPoolExecutor(3)as ex:
  for n,_ in enumerate(ex.map(run,jobs)):print(n+1,len(jobs),flush=True)
if __name__=='__main__':main()
