from api import *
sys.path.append(str(root.parent.parent/'CivicLensAI_Research_Excellence_V5/prototype/.venv/Lib/site-packages'))
from playwright.sync_api import sync_playwright
labels={'water':'Water Leakage','infrastructure':'Damaged Infrastructure','electricity':'Streetlight Issue','open_manhole':'Open Manhole','pothole':'Pothole / Road Damage','garbage':'Garbage / Littering',None:'Select a category manually'}
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome')
 page=b.new_page(viewport=dict(width=375,height=740),has_touch=True,is_mobile=True,permissions=['geolocation'],geolocation=dict(latitude=26.84,longitude=80.98,accuracy=12))
 page.set_default_timeout(16000)
 errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 url='http://localhost:5174/register'
 for k,p in cases.items():
  page.goto(url)
  page.locator('input[type=file]').set_input_files(dict(name='capture.jpg',mimeType='image/jpeg',buffer=p.read_bytes()))
  h=page.locator('.detection-issue').inner_text()
  print('display',k,h,flush=True)
  assert labels[k] in h
  if k=='electricity':page.screenshot(path='suggested.png',full_page=True)
  width=page.evaluate('document.documentElement.scrollWidth')
  print('width',width,flush=True)
  if width>375: print(page.evaluate('''Array.from(document.querySelectorAll('*')).filter(e=>e.getBoundingClientRect().right>375).map(e=>[e.tagName,e.className]).slice(0,8)'''))
  assert width<=375
  for _ in range(2):page.get_by_text('Next Step',exact=True).click()
  box=page.get_by_role('combobox')
  assert (labels[k] if k else 'Select a category') in box.inner_text()
  if k=='electricity':
   box.click()
   page.get_by_role('option').filter(has_text=labels['infrastructure']).click()
   assert labels['infrastructure'] in box.inner_text()
   page.locator('textarea').fill('Local QA correction')
   page.screenshot(path='corrected.png',full_page=True)
   page.get_by_text('Next Step',exact=True).click()
   with page.expect_response(lambda r:r.request.method=='POST' and r.url.endswith('/api/complaints')) as posted:
    page.get_by_role('button',name='Submit Ticket').click()
   result=posted.value.json();print('corrected',posted.value.status,result.get('classification'),flush=True)
   assert posted.value.status==201 and result['data']['category']=='infrastructure' and result['data']['aiSuggestedCategory']=='electricity'
   page.get_by_text('Issue Reported!',exact=True).wait_for()
 page.goto(url);page.route('**/api/complaints/classify',lambda r:r.abort())
 page.locator('input[type=file]').set_input_files(dict(name='test.jpg',mimeType='image/jpeg',buffer=cases['water'].read_bytes()))
 assert 'manually' in page.locator('.detection-issue').inner_text()
 assert not errors,errors
 print('PASS UI, correction, offline fallback')
 b.close()
