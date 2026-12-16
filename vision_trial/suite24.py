from api import *
sys.path.append(str(root.parent.parent/'CivicLensAI_Research_Excellence_V5/prototype/.venv/Lib/site-packages'))
from playwright.sync_api import sync_playwright
labels={'water':'Water Leakage','infrastructure':'Damaged Infrastructure','electricity':'Streetlight Issue','open_manhole':'Open Manhole','pothole':'Pothole / Road Damage','garbage':'Garbage / Littering',None:'Select a category manually'}
from photos24 import payload
import hashlib
def check(cond,msg):
 if not cond:raise AssertionError(msg)
def verify(j,status,obj,allowed):
 if j==20:
  check(status==422 and obj.get('status')=='invalid_input','invalid image accepted')
  return
 check(status==200 and obj.get('review_required')==True,'unsafe response')
 if j==21:check(obj.get('error_code')=='image_quality','blur reached model')
 if j==23:check(obj['status']=='unavailable','fallback absent')
 else:
  check(obj['status']=='ok' and obj.get('experimental')==True,'trial inactive')
  check(obj['checkpoint_sha256']==cfg,'stale configuration')
 if j==24:check(obj.get('suggested_category') in labels and obj.get('suggested_category')!=None,'no suggestion to override')
 else:check((obj.get('suggested_category') or '-') in allowed.split(),'unexpected category')
def run(rows,out):
 results=[]
 with sync_playwright() as pw:
  b=pw.chromium.launch(channel='chrome')
  page=b.new_page(viewport=dict(width=375,height=740),has_touch=True,is_mobile=True,permissions=['geolocation'],geolocation=dict(latitude=26.84,longitude=80.98,accuracy=12))
  page.set_default_timeout(12000)
  errors=[]
  page.on('pageerror',lambda e:errors.append(str(e)[:100]))
  for r in rows:
   j=r['case'];raw=payload(r);errors.clear()
   result=dict(case=j,id=r['id'],expected=r['expect'],api=False,browser=False)
   port=5000 if j==23 else 5074
   try:
    for attempt in range(2):
     status,ms,obj=upload(raw,port)
     if status!=429:break
     print('rate limit pause',flush=True);time.sleep(62)
    result.update(status=status,ms=ms,response=obj)
    verify(j,status,obj,r['expect'])
    result['api']=True
   except Exception as e:result['api_error']=str(e)[:120]
   try:
    for attempt in range(2):
     page.goto('http://localhost:'+('5173' if j==23 else '5174')+'/register',wait_until='domcontentloaded')
     with page.expect_response(lambda a:a.request.method=='POST' and a.url.endswith('/complaints/classify')) as req:
      page.locator('input[type=file]').set_input_files(dict(name='capture.jpg',mimeType='image/jpeg',buffer=raw))
     resp=req.value
     if resp.status!=429:break
     time.sleep(62)
    body=resp.json()
    result.update(browser_status=resp.status,endpoint=resp.url,observed=body.get('suggested_category'))
    check(str(port) in resp.url,'wrong backend')
    if j==23:check(body['status']=='unavailable','fallback absent')
    display=page.locator('.detection-issue').inner_text()
    result['display']=display
    category=body.get('suggested_category')
    nxt=page.get_by_text('Next Step',exact=True)
    if j==20:
     check('valid JPEG' in display and nxt.is_disabled(),'invalid photo can proceed')
    else:
     check(labels[category] in display,'display mismatch')
     check(page.evaluate('document.documentElement.scrollWidth')<=375,'overflow')
     for k in range(2):nxt.click()
     box=page.get_by_role('combobox')
     check((labels[category] if category else 'Select a category') in box.inner_text(),'prefill mismatch')
     if j==24 and category:
      target='infrastructure' if category!='infrastructure' else 'water'
      box.click();page.get_by_role('option').filter(has_text=labels[target]).click()
      check(labels[target] in box.inner_text(),'correction ignored')
      page.locator('textarea').fill('Local QA category override check')
      nxt.click()
      with page.expect_response(lambda a:a.request.method=='POST' and a.url.endswith('/api/complaints')) as posted:
       page.get_by_role('button',name='Submit Ticket').click()
      q=posted.value;result['saved']=q.status
      check(q.status==201 and q.json()['data']['category']==target and q.json()['data']['aiSuggestedCategory']==category,'override persistence failed')
      page.get_by_text('Issue Reported!',exact=True).wait_for()
    check(not errors,str(errors))
    result['ui_consistent']=True
    verify(j,resp.status,body,r['expect'])
    check(obj.get('suggested_category')==category,'API/browser divergence')
    result['browser']=True
   except Exception as e:result['ui_error']=str(e)[:160]
   results.append(result)
   print(j,r['id'],result.get('observed'),result.get('api_error',''),result.get('ui_error',''),flush=True)
   out.write_text(json.dumps(results,indent=2))
  b.close()
 bad=[r for r in results if not(r['api'] and r['browser'])]
 print(len(results),'failures',len(bad))
 return len(bad)
if __name__=='__main__':
 cfg=hashlib.sha256(Path('trial.json').read_bytes()).hexdigest()
 assert requests.get('http://127.0.0.1:5074/health',timeout=5).json()['visionTrial']=='ready'
 mode,tag=sys.argv[1:]
 assert mode in ['dev24','extended24','accept24']
 rows=json.loads(Path(mode+'.json').read_text())
 out=Path(tag+'.json')
 assert not out.exists()
 sys.exit(int(bool(run(rows,out))))
