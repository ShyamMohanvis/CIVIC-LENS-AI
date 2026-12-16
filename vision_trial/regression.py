from pathlib import Path
import os,sys,subprocess as sp,secrets,time,requests,concurrent.futures
root=Path('vision_trial')
db='civic_v6_qa_'+secrets.token_hex(6)
servers=[]
try:
 for port in (5091,5092,5093,5094):
  url=f'http://127.0.0.1:{port}/health'
  env=dict(os.environ,PORT=str(port),HOST='127.0.0.1',MONGODB_URI='mongodb://127.0.0.1:27017/'+db+(str(port) if port>=5093 else ''),GEMINI_API_KEY='',GROQ_API_KEY='',INCIDENT_REVIEW_ENABLED='true')
  p=sp.Popen(['node','index.js'],cwd='server',env=env,stdout=open(root/f'{port}.log','w'),stderr=sp.STDOUT)
  servers.append(p)
  for _ in range(140):
   time.sleep(.25)
   assert p.poll() is None
   try:
    if requests.get(url,timeout=2).ok:break
   except requests.RequestException:pass
  else:raise RuntimeError('startup')
 def run(name):
  src=Path(f'classifier_v5/{name}.py').read_text().replace('classifier_v5','vision_trial').replace('civic_v5_qa_9b46a124f963',db)
  src=src.replace('1440','375').replace('1300','667').replace(".press('Enter')",".click()").replace('p=b.new_page();',"p=b.new_page(viewport={'width':375,'height':667});")
  src=src.replace('p.screenshot(path=str(out/',"""print('width',p.evaluate('document.documentElement.scrollWidth'))
   p.screenshot(path=str(out/""").replace("except Exception as e:print('FAILED',route,p.url,p.locator('body').inner_text()[-200:])","except Exception:raise")
  src=src.replace('k=None,image=raw','k=None,image=raw,host=base').replace("r=requests.post(base+'complaints',data=d","r=requests.post(host+'complaints',data=d").replace("report',lat+3)","report',lat+3,host=base.replace('5091',str(5091+i)))")
  src=src.replace("assert submit('Damaged wall')==first","assert submit('Damaged wall',host=base.replace('5091','5092'),k=key)==first\nassert submit('Damaged wall')==first")
  if name=='upload':src=src.replace('5091','5093').replace('print(name,event.value.status,label,flush=True)','print(name,event.value.status,label,flush=True);assert event.value.status==200')
  if name=='qa':src=src.replace("print('width',p.evaluate('document.documentElement.scrollWidth'))","print('width',p.evaluate('document.documentElement.scrollWidth'));assert p.evaluate('document.documentElement.scrollWidth')<=375")
  if name=='api':
   src=src.replace("assert submit('Damaged wall')==first",'''assert submit('Damaged wall')==first
changed=requests.post(base.replace('5091','5092')+'complaints',data=dict(lat=lat,lng=79.2,categoryOverride='infrastructure',description='Different payload'),files={'image':('sample.png',raw,'image/png')},headers={**headers,'Idempotency-Key':key})
assert changed.status_code==409
print('changed retry refused')''')
   src=src.replace("print('resolution',r.status_code,r.json().get('error'))","print('resolution',r.status_code,r.json().get('error'));assert r.status_code==(200 if lt==lat else 422)")
   src+='''
public=requests.get(base+'complaints?view=public&sortBy=priority').json()['data']
assert public and all(not set(row).intersection(['userId','assignedTo','imageUrl','trustScore','description']) for row in public)
assert requests.get(base+'complaints?ulbCode=OTHER',headers=auth).status_code==403
print('public projection and jurisdiction passed')
subprocess.run(['node','vision_trial/sos.cjs'],env=dict(os.environ,QA_STAFF=auth['Authorization'],QA_DB=QA_DB),check=True,timeout=60)
'''
  if name=='qa':
   src=src.replace("p.screenshot(path=str(out/", '''if route in ('admin','state'):
    p.get_by_role('button',name='Refresh',exact=True).first.click(timeout=5000)
    p.wait_for_timeout(500)
    print('refreshed',route)
   p.screenshot(path=str(out/''')
  if name=='api':
   src="QA_DB="+repr(db)+"\n"+src
   src=src.replace("assert submit('Damaged wall')==first","second=submit('Damaged wall');assert second and second!=first").replace("assert twins[0] and twins[0]==twins[1]","assert all(twins) and twins[0]!=twins[1]").replace("print('concurrent match')","print('concurrent different keys preserved')").replace("cross.json()['data']['duplicateClusterId']==first","not cross.json()['data'].get('duplicateClusterId')")
  if name=='upload':
   src=src.replace("for _ in range(2):p.locator('button').filter(has_text='Submit').last.click()",'''submit=p.get_by_role('button',name='Submit Ticket')
 with p.expect_event("requestfailed",predicate=lambda r:r.method=="POST" and r.url.endswith('/api/complaints')):
  submit.click()
 with p.expect_response(lambda r:r.request.method=="POST" and r.url.endswith('/api/complaints')) as actual:
  submit.click()
 print('submit responses',len(seen),actual.value.status)
 assert actual.value.status==201''')
  if name=='qa':
   src=src.replace("p.locator('[name=otp]').fill(code(keys[j]))",'''p.locator('[name=otp]').wait_for()
    remaining=30-time.time()%30
    if remaining<6:time.sleep(remaining+.35)
    p.locator('[name=otp]').fill(code(keys[j]))''')
   src=src.replace("  p.on('pageerror',",'''  p.on('response',lambda r:print('auth',r.status,flush=True) if '/auth/' in r.url else None)
  p.on('pageerror',''')
   src=src.replace('5091','5094').replace(db,db+'5094')
  if name=='upload':
   src=src.replace(" p.goto('http://localhost:5173/login')",''' p.goto('http://localhost:5173/login')
 probe="""async (owner) => {
 const m=await import('/src/submissionRetry.js');
 const file=new File([new Uint8Array([1,2,3])],'test.jpg');
 const fields=[['description','QA private sample']];
 const pending=await m.pendingSubmission(file,fields,owner);
 return {key:pending.key,safe:!JSON.stringify(localStorage).includes('QA private sample')};
}"""
 before=p.evaluate(probe,'QA')
 p.reload()
 after=p.evaluate(probe,'QA')
 assert before==after and before['safe'] and p.evaluate(probe,'Other')['key']!=before['key']
 print('PASS browser reload retry and owner isolation')''')
  if name=='api':
   src=src.replace("print('public projection and jurisdiction passed')",'''print('public projection and jurisdiction passed')
assert requests.get(base+'complaints/queue/review',headers=auth).status_code==200''')
  return name,sp.run([sys.executable,'-'],input=src,text=True,stdout=open(root/(name+'.log'),'w'),stderr=sp.STDOUT,timeout=320).returncode
 with concurrent.futures.ThreadPoolExecutor(3) as t:results=list(t.map(run,['api','qa','upload']))
 print(results);assert all(v==0 for k,v in results)
finally:
 for p in servers:
  if p.poll() is None:p.terminate();p.wait()
