from ranges import *
def download_part(k,ref):
 url='https://www.kaggle.com/api/v1/datasets/download/'+ref
 with session().get(url,headers={'Range':'bytes=-65536'},stream=True,timeout=25)as r:
  assert r.status_code==206,(r.status_code,r.headers.get('Content-Type'));n=int(r.headers['Content-Range'].split('/')[-1])
  print(k,n,flush=True);P(k+'.tail').write_bytes(r.content)
 save(k+'_source.json',dict(url=url,n=n));u=Partial(k,url,n);z=zipfile.ZipFile(u)
 print(k,len(z.namelist()),z.namelist()[:2],z.namelist()[-2:],flush=True)
 print([x for x in z.namelist() if x.endswith(('.yaml','classes.txt','.csv','.md','.json'))][:10],flush=True)
 print(collections.Counter(str(P(i).parent)for i in z.namelist()).most_common(10),flush=True)
if __name__=='__main__':
 with cf.ThreadPoolExecutor(2)as e:list(e.map(lambda r:download_part(*r),[('community','rajeevpaudel1/urban-community-issues'),('sd','aniruddhsharma/structural-defects-network-concrete-crack-images')]))
