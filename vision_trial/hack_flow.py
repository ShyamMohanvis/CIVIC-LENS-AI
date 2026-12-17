from make_supervised import *
from suite24 import sync_playwright,labels,upload
import secrets
address='http://localhost:5174'
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome')
 page=b.new_page(viewport=dict(width=375,height=740),has_touch=True,is_mobile=True,permissions=['geolocation'],geolocation=dict(latitude=26.8521,longitude=80.9223,accuracy=10))
 page.set_default_timeout(15000)
 page.goto(address+'/demo.html')
 page.get_by_text('Report an issue',exact=False).first.click()
 body=content(next(x for x in read('supervised_data') if x['sheet']==495))
 desc='Pothole on east market road outside the clinic '+secrets.token_hex(4)
 receipts=[]
 for i in range(2):
  page.goto(address+'/register')
  with page.expect_response(lambda r:r.request.method=='POST' and r.url.endswith('/classify')) as call:
   page.locator('input[type=file]').set_input_files(dict(name='street.jpg',mimeType='image/jpeg',buffer=body))
  print('suggestion',call.value.json()['suggested_category'])
  nxt=page.get_by_text('Next Step',exact=True)
  nxt.click();nxt.click()
  box=page.get_by_role('combobox')
  if labels['pothole'] not in box.inner_text():
   box.click();page.get_by_role('option').filter(has_text=labels['pothole']).click()
  page.locator('textarea').fill(desc)
  nxt.click()
  with page.expect_response(lambda r:r.request.method=='POST' and r.url.endswith('/api/complaints')) as call:
   page.get_by_role('button',name='Submit Ticket').click()
  r=call.value.json();print(call.value.status,r.get('duplicateInfo'),r.get('error'))
  assert call.value.status==201
  ticket='CL-'+r['data']['_id'][-8:].upper()
  page.get_by_text(ticket,exact=True).wait_for()
  receipts.append(ticket)
  assert not r['duplicateInfo']['isDuplicate']
  if i:page.get_by_text('A nearby report',exact=False).wait_for()
  assert page.evaluate('document.documentElement.scrollWidth')<=375
 assert len(set(receipts))==2
 page.goto(address+'/track')
 for code in receipts:page.get_by_text(code,exact=True).first.wait_for()
 print('tracking matched',receipts)
 b.close()
