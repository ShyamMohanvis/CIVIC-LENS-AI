import urllib.request as u,hashlib,shutil,json,sys,pathlib,re
name=sys.argv[1]
if name=='mobile':
 j=json.load(open('mobile.meta'));d=next(i for i in j['siblings'] if i['rfilename']=='mobileclip_s0.pt')
 url='https://huggingface.co/apple/MobileCLIP-S0/resolve/'+j['sha']+'/mobileclip_s0.pt';sha=d['lfs']['sha256'];size=d['size']
else:
 url=re.search('"ViT-B/32": "([^"]+)"',open('clip.meta').read())[1];sha=url.split('/')[-2]
 with u.urlopen(u.Request(url,headers={'Range':'bytes=0-0'}),timeout=45) as f:size=int(f.headers.get('Content-Range','/0').split('/')[-1]) or int(f.headers['Content-Length'])
assert 100000000<size<450000000 and shutil.disk_usage('.').free>10*1024**3+size+200000000
print(name,url,size,sha,flush=True)
p=pathlib.Path(name+'.pt')
if not p.exists():
 with u.urlopen(url,timeout=100) as f,open(name+'.part','wb') as o:shutil.copyfileobj(f,o,1048576)
 t=pathlib.Path(name+'.part');assert t.stat().st_size==size and hashlib.file_digest(t.open('rb'),'sha256').hexdigest()==sha;t.rename(p)
assert hashlib.file_digest(p.open('rb'),'sha256').hexdigest()==sha
print('verified')
