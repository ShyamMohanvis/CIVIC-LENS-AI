from suite24 import sync_playwright,labels
from pathlib import Path
import json,io,requests,statistics,time
from PIL import Image
D=Path('D:/Model/CivicLensDataset')
rows=json.load(open('mvp5/diags.json'))
base='http://localhost:5174'
for k in ['pothole','garbage','electricity','water','open_manhole','infrastructure']:
 rows.append(dict(category=k,path=str(Path('hack/demo-photos',k+'.jpg').resolve()),sha256=__import__('hashlib').sha256(Path('hack/demo-photos',k+'.jpg').read_bytes()).hexdigest()))
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome')
 p=b.new_page(viewport=dict(width=375,height=812),is_mobile=True,has_touch=True)
 p.goto(base+'/demo.html');p.get_by_text('Track a complaint',exact=False).first.click()
 p.get_by_placeholder('CL-12345678').fill('CL-AF4DB0B0')
 p.get_by_text('CL-AF4DB0B0',exact=True).first.wait_for(timeout=12000)
 print('Track ID passed',flush=True)
 p.screenshot(path='mvp5/tracking.png')
 out=[]
 for i,r in enumerate(rows):
  im=Image.open(D/r['path']).convert('RGB');im.thumbnail((1200,1200))
  buf=io.BytesIO();im.save(buf,'JPEG',quality=92)
  for attempt in range(3):
   p.goto(base+'/register')
   with p.expect_response(lambda res:res.request.method=='POST' and res.url.endswith('/classify'),timeout=20000)as call:
    p.locator('input[type=file]').set_input_files(dict(name='photo.jpg',mimeType='image/jpeg',buffer=buf.getvalue()))
   a=call.value.json()
   if call.value.status!=429:break
   time.sleep(62)
  assert a.get('status')=='ok' and a.get('review_required') and a.get('experimental'),(i,call.value.status,a)
  h=a['suggested_category']
  p.locator('.detection-issue').get_by_text(labels[h],exact=False).first.wait_for(timeout=6000)
  out.append(dict(sha=r['sha256'],hint=r['category'],suggestion=h or 'background',cohort='development' if i<25 else 'unverified' if i<43 else 'demo'))
  Path('mvp5/browser.json').write_text(json.dumps(out,indent=1))
  if i in [7,10,16,36,42]:p.screenshot(path='mvp5/photo'+str(i)+'.png')
  print(i,r['category'],h,flush=True)
 b.close()
