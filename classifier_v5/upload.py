import sys,pathlib,secrets,subprocess,time,os,json,io,base64,hmac,hashlib,struct
from PIL import Image,ImageDraw
from pathlib import Path
sys.path.append(str(Path('../CivicLensAI_Research_Excellence_V5/prototype/.venv/Lib/site-packages').resolve()))
from playwright.sync_api import sync_playwright
out=Path('classifier_v5')
pw=secrets.token_hex(16);prefix='QA'+secrets.token_hex(3).upper()
base='http://127.0.0.1:5091/api/'
with sync_playwright() as pl:
 b=pl.chromium.launch(channel='chrome')
 api=pl.request.new_context()
 email=prefix.lower()+'@example.com'
 phone='98'+str(secrets.randbelow(90000000)+10000000)
 x=api.post(base+'auth/register',data=dict(name='Test Citizen',email=email,password=pw,phone=phone))
 print('register',x.status,x.json().get('error'))
 if not x.ok:print(x.json().get('details'));sys.exit(1)
 headers={'Authorization':'Bearer '+x.json()['token']}
 im=Image.new('RGB',(256,192),(114,123,111));ImageDraw.Draw(im).ellipse((105,119,157,143),fill=(56,56,55));buf=io.BytesIO();im.save(buf,'PNG')
 file={'name':'sample.png','mimeType':'image/png','buffer':buf.getvalue()}

 p=b.new_page(viewport={'width':1440,'height':1300},permissions=['geolocation'],geolocation=dict(latitude=21+secrets.randbelow(995)/1000,longitude=78.3,accuracy=15))
 p.set_default_timeout(14000)
 p.route('http://localhost:5000/**',lambda r:r.continue_(url=r.request.url.replace('localhost:5000','127.0.0.1:5091')))
 p.on('pageerror',lambda e:print(str(e)[:70]))
 p.on('response',lambda r: print('api',r.status) if 'complaints' in r.url else None)
 p.goto('http://localhost:5173/login')
 p.locator('#employeeId').fill(email);p.locator('#password').fill(pw)
 p.locator('button[type=submit]').click()
 p.wait_for_url('**/dashboard/citizen')
 p.goto('http://localhost:5173/register')
 import csv
 from PIL import ImageFilter
 a=list(csv.DictReader(open('classifier_v3/additional.csv',encoding='utf8')))
 for name,idx in [('pothole',96),('streetlight',113),('water',134),('manhole',4),('infrastructure',72),('background',55),('garbage',-1),('dark',-2),('blur',-3),('mixed',-4)]:
  p.goto('http://localhost:5173/register')
  if idx>=0: pic=Image.open(Path('classifier_v3')/a[idx]['path']).convert('RGB')
  elif idx==-1:
   sys.path.insert(0,'classifier_v2')
   from kit import read_ref
   pic=Image.open(io.BytesIO(list_data:=read_ref(list(csv.DictReader(open('classifier_v3/review.csv',encoding='utf8')))[32]['path']))).convert('RGB')
  elif idx==-2: pic=Image.new('RGB',(300,300),(2,2,2))
  elif idx==-4:
   pic=Image.new('RGB',(800,400))
   for offset,ix in [(0,96),(400,113)]:pic.paste(Image.open(Path('classifier_v3')/a[ix]['path']).convert('RGB').resize((400,400)),(offset,0))
  else:pic=Image.open(Path('classifier_v3')/a[96]['path']).convert('RGB').filter(ImageFilter.GaussianBlur(18))
  pic.thumbnail((940,940));buf=io.BytesIO();pic.save(buf,'JPEG')
  with p.expect_response('**/api/complaints/classify') as event:
   p.locator('input[type=file]').set_input_files(dict(name='sample.jpg',mimeType='image/jpeg',buffer=buf.getvalue()))
  p.get_by_text('Review required',exact=True).wait_for()
  label=p.locator('.detection-issue').inner_text()
  print(name,event.value.status,label,flush=True)
  assert ('Possible pothole' in label)==(event.value.json().get('suggested_category')=='pothole')
  p.screenshot(path='classifier_v5/'+name+'.png')
  if idx!=-4:
   for i in range(2):p.get_by_text('Next Step',exact=True).click()
   p.get_by_role('combobox').click()
   choice={'streetlight':'Streetlight Issue','infrastructure':'Damaged Infrastructure','manhole':'Open Manhole','water':'Water Leakage','garbage':'Garbage / Littering','pothole':'Pothole / Road Damage'}.get(name,'Other Issue')
   p.get_by_role('option').filter(has_text=choice).press('Enter')
   assert choice in p.get_by_role('combobox').inner_text()
   print('manual',choice)
 p.goto('http://localhost:5173/register')
 p.locator('input[type=file]').set_input_files(file)
 p.get_by_text('Review required',exact=True).wait_for()
 p.screenshot(path='classifier_v5/preview.png')
 for i in range(2):p.get_by_text('Next Step',exact=True).click()
 p.get_by_role('combobox').click()
 print(p.get_by_role('option').all_inner_texts())
 p.get_by_role('option').filter(has_text='Open Manhole').click()
 p.locator('textarea').fill('Fixture for open manhole')
 p.get_by_text('Next Step',exact=True).click()
 p.screenshot(path='classifier_v5/correction.png')
 seen=[]
 def retry(route):
  seen.append(route.request.headers.get('idempotency-key'))
  if len(seen)==1:route.abort()
  else:route.continue_(url='http://127.0.0.1:5091/api/complaints')
 p.route('http://localhost:5000/api/complaints',retry)
 p.on('dialog',lambda d:d.accept())
 for _ in range(2):p.locator('button').filter(has_text='Submit').last.click()
 assert len(seen)==2 and seen[0] and seen[0]==seen[1]
 print('retry matched')
 p.get_by_text('Issue Reported!',exact=True).wait_for()
 p.screenshot(path='classifier_v5/submitted.png')
 print(p.locator('body').inner_text()[:110])
 b.close()


