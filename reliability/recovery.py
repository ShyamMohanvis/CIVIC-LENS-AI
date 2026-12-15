from pathlib import Path
import secrets,os,time,json,requests,subprocess,concurrent.futures,statistics,shutil
db='civic_recovery_'+secrets.token_hex(6)
ports=[5101,5102]
pool=[]
def start(port,crash=False):
 assert shutil.disk_usage('.').free>11*10**9
 env=dict(os.environ,HOST='127.0.0.1',PORT=str(port),MONGODB_URI='mongodb://127.0.0.1:27017/'+db,GEMINI_API_KEY='',GROQ_API_KEY='',INCIDENT_REVIEW_ENABLED='true')
 cmd=['node']+(['-r','../reliability/crash.cjs'] if crash else [])+['index.js']
 p=subprocess.Popen(cmd,cwd='server',env=env,stdout=open('reliability/'+str(port)+'.log','a'),stderr=subprocess.STDOUT)
 pool.append(p)
 for _ in range(150):
  assert p.poll() is None
  try:
   if requests.get(f'http://127.0.0.1:{port}/health',timeout=2).ok:return p
  except requests.RequestException:pass
  time.sleep(.2)
 raise RuntimeError('startup')
def post(port,key,desc):
 return requests.post(f'http://127.0.0.1:{port}/api/complaints',json=dict(lat=25,lng=80,description=desc,categoryOverride='water'),headers={'Idempotency-Key':key},timeout=25)
try:
 first=start(5101,True)
 start(5102)
 key=secrets.token_hex(14)
 try:post(5101,key,'Crash fixture')
 except requests.ConnectionError:pass
 assert first.wait(timeout=5)==77
 a=post(5102,key,'Crash fixture')
 assert a.status_code==201 and a.json()['_idempotent']
 start(5101)
 b=post(5101,key,'Crash fixture')
 assert a.json()['data']['_id']==b.json()['data']['_id']
 assert post(5101,key,'Changed').status_code==409
 print('PASS post-commit crash, cross-process recovery, restart, payload conflict',flush=True)
 race=secrets.token_hex(14)
 with concurrent.futures.ThreadPoolExecutor(6) as t:
  res=list(t.map(lambda i:post(ports[i%2],race,'Concurrent same key'),range(6)))
  print('race',[r.status_code for r in res],flush=True)
  assert all(r.status_code==201 for r in res)
  assert len({r.json()['data']['_id'] for r in res})==1
  assert sum(not r.json().get('_idempotent') for r in res)==1
 def read(i):
  start=time.monotonic()
  path='/api/complaints?view=public' if i%3!=0 else '/health'
  r=requests.get(f'http://127.0.0.1:{ports[i%2]}'+path,timeout=10)
  r.raise_for_status()
  if 'complaints' in path:assert r.json()['count']==2
  return (time.monotonic()-start)*1000
 samples=[]
 with concurrent.futures.ThreadPoolExecutor(6) as t:
  begin=time.monotonic()
  for i in range(40):
   samples.extend(t.map(read,range(6)))
   time.sleep(max(0,begin+2*(i+1)-time.monotonic()))
 result=dict(seconds=time.monotonic()-begin,n=len(samples),median_ms=statistics.median(samples),p95_ms=statistics.quantiles(samples,n=100)[94],max_ms=max(samples),public_reads=160,health_reads=80,crash_recovery=True,concurrent_same_key=6,stored_tickets=2)
 Path('reliability/load.json').write_text(json.dumps(result,indent=2));print(result)
finally:
 for p in pool:
  if p.poll() is None:p.terminate();p.wait()
