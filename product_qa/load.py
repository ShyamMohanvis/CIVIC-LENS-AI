from pathlib import Path
import secrets,os,time,json,requests,subprocess,concurrent.futures,statistics,shutil
db='civic_recovery_'+secrets.token_hex(6)
ports=[5101,5102]
pool=[]
def start(port,crash=False):
 assert shutil.disk_usage('.').free>11*10**9
 env=dict(os.environ,HOST='127.0.0.1',PORT=str(port),MONGODB_URI='mongodb://127.0.0.1:27017/'+db,GEMINI_API_KEY='',GROQ_API_KEY='',INCIDENT_REVIEW_ENABLED='false')
 cmd=['node']+(['-r','../product_qa/crash.cjs'] if crash else [])+['index.js']
 p=subprocess.Popen(cmd,cwd='server',env=env,stdout=open('product_qa/'+str(port)+'.log','a'),stderr=subprocess.STDOUT)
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

 # Use a temporary QA collection and synthetic records only.
 program="""const m=require('mongoose');(async()=>{
 const db=process.env.TEST_DB;
 if(!/^civic_recovery_[a-f0-9]+$/.test(db))throw Error('QA only');
 await m.connect('mongodb://127.0.0.1:27017/'+db);
 const C=require('./models/Complaint');
 const docs=Array.from({length:500},(_,i)=>({createdAt:new Date(Date.now()-i*3600000),status:i%4?'pending':'resolved',category:['infrastructure','water','road','garbage'][i%4],location:{type:'Point',coordinates:[80+i/10000,25]},imageUrl:'data:image/jpeg;base64,'+'A'.repeat(16384),description:'QA row '+i}));
 await C.collection.insertMany(docs);await m.disconnect();
 })()"""
 subprocess.run(['node','-e',program],cwd='server',env=dict(os.environ,TEST_DB=db),check=True)
 import io
 from PIL import Image
 import csv
 photos=[Path('product_qa',r['path']).read_bytes() for r in csv.DictReader(open('product_qa/balanced.csv',encoding='utf8')) if r['pool']=='train_pool']
 photos=[b for b in photos if len(b)<5*1024**2]
 assert photos
 print('photo sizes',list(map(len,photos)),flush=True)
 def request(i):
  t=time.monotonic()
  url=f'http://127.0.0.1:{ports[i%2]}'
  kind=['list','health','classify','list','health','list'][i%6]
  try:
   if kind=='classify':r=requests.post(url+'/api/complaints/classify',files={'image':('load.jpg',photos[(i//6)%len(photos)],'image/jpeg')},timeout=40)
   else:r=requests.get(url+('/api/complaints?view=public&sortBy=priority' if kind=='list' else '/health'),timeout=30)
   ms=(time.monotonic()-t)*1000
   ok=r.status_code==200
   if ok and kind=='list':ok=r.json()['count']==502 and 'imageUrl' not in r.text and 'description' not in r.text
   if ok and kind=='classify':ok=r.json().get('error_code')=='manual_selection' and r.json()['suggested_category'] is None
   return [kind,r.status_code,round(ms,1),ok]
  except Exception as e:return [kind,type(e).__name__,round((time.monotonic()-t)*1000,1),False]
 results=[]
 with concurrent.futures.ThreadPoolExecutor(6) as t:
  begin=time.monotonic()
  for i in range(40):
   results.extend(t.map(request,range(i*6,i*6+6)))
   time.sleep(max(0,begin+3*(i+1)-time.monotonic()))
 duration=time.monotonic()-begin
 report={'seconds':duration,'requests':len(results),'ok':sum(x[3] for x in results),'records':502}
 for kind in ['list','health','classify']:
  v=[x[2] for x in results if x[0]==kind]
  report[kind]=dict(n=len(v),median=statistics.median(v),p95=statistics.quantiles(v,n=100,method='inclusive')[94],max=max(v))
 print(report,flush=True)
 # Real limit across the two processes. The first excess request must be 429.
 statuses=[]
 for i in range(101):
  u=f'http://127.0.0.1:{ports[i%2]}/api/complaints?view=public&status=in_progress'
  r=requests.get(u,timeout=10)
  statuses.append(r.status_code)
  if r.status_code==429:break
 report['shared_window']={'first_denial':len(statuses),'status':statuses[-1]}
 Path('product_qa/load.json').write_text(json.dumps(dict(report=report,samples=results),indent=2))
 assert statuses[-1]==429 and len(statuses)<=101 and all(x==200 for x in statuses[:-1])
 assert report['ok']==len(results)
finally:
 for p in pool:
  if p.poll() is None:p.terminate();p.wait()
