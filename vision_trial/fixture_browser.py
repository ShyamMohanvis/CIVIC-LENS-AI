from api import *
sys.path.append(str(root.parent.parent/'CivicLensAI_Research_Excellence_V5/prototype/.venv/Lib/site-packages'))
from playwright.sync_api import sync_playwright
labels={'water':'Water Leakage','infrastructure':'Damaged Infrastructure','electricity':'Streetlight Issue','open_manhole':'Open Manhole','pothole':'Pothole / Road Damage','garbage':'Garbage / Littering',None:'Select a category manually'}
for _ in range(100):
 if requests.get('http://127.0.0.1:5074/health',timeout=3).json()['visionTrial']=='ready':break
 time.sleep(1)
else:raise RuntimeError('worker unavailable')
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome')
 page=b.new_page(viewport=dict(width=375,height=740),has_touch=True,is_mobile=True,permissions=['geolocation'],geolocation=dict(latitude=26.84,longitude=80.98,accuracy=12))
 page.set_default_timeout(16000)
 import hashlib
 photos=list(csv.DictReader(open('last.csv',encoding='utf8')))
 rights={r['id']:r for r in csv.DictReader(open('last-rights.csv'))}
 tests={'damage':[1,2],'intact':[22,23,24,25,26,29,32],'other':[14,15,33,43,44,47],'fresh':[48,50,52,57,60],'ambiguous':[0]}
 rows=[('user',Path('original.jpg'),{})]
 for kind,indices in tests.items():
  for i in indices:
   r=photos[i];v=rights['x'+str(i)]
   assert v['creator_seen']==v['photo_id_seen']=='True' and v['license_element'] in r['license']
   assert r['sha256'] not in [x['sha256'] for x in data]
   rows.append((kind,Path(r['path']),dict(index=i,source=r['source'],creator=r['creator'],license=r['license'])))
 for j in [2,3,7,22,23,25,26,27,28,29,30,32,33,39,40,41]:
  rows.append(('archive',Path(json.load(open('pool.json'))[j][0]),dict(index=j)))
 results=[]
 for kind,p,info in rows:
  page.goto('http://localhost:5174/register')
  with page.expect_response(lambda r:r.request.method=='POST' and r.url.endswith('/complaints/classify')) as res:
   page.locator('input[type=file]').set_input_files(dict(name='capture.jpg',mimeType='image/jpeg',buffer=p.read_bytes()))
  response=res.value
  h=page.locator('.detection-issue').inner_text()
  obj=response.json()
  print(kind,info.get('index'),response.status,h,obj.get('error_code'),flush=True)
  assert response.status==200 and obj['status']=='ok' and labels[obj['suggested_category']] in h
  assert obj['checkpoint_sha256']==hashlib.sha256(Path('trial.json').read_bytes()).hexdigest()
  if kind in ('user','damage'):assert 'Streetlight Issue' in h
  if kind in ('intact','other','fresh','ambiguous'):assert obj['suggested_category'] is None
  if kind=='user' or kind=='damage' or kind=='archive' and info['index']==22:page.screenshot(path='lamp-'+str(len(results))+'.png')
  results.append(dict(kind=kind,**info,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),url=response.url,display=h,response=obj))
 Path('fixture-browser.json').write_text(json.dumps(results,indent=2))
 b.close()
