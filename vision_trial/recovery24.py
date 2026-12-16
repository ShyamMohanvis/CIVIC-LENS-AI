"""Run only on the isolated trial. Stop its Python worker and check the real recovery path."""
from suite24 import *
import subprocess
def health():
 return requests.get('http://127.0.0.1:5074/health',timeout=4).json()['visionTrial']
if __name__=='__main__':
 assert health()=='ready'
 results=[]
 with sync_playwright() as pw:
  browser=pw.chromium.launch(channel='chrome')
  pages=[]
  for r in json.load(open('extended24.json')):
   if r['case']!=23:continue
   p=browser.new_page(viewport=dict(width=375,height=740))
   p.goto('http://localhost:5174/register')
   p.locator('input[type=file]').wait_for(state='attached')
   pages.append((r,p,payload(r)))
  assert len(pages)==2
  for r,p,raw in pages:
   status,ms,obj=upload(raw)
   assert status==200 and obj['status']=='ok' and obj['suggested_category']
   results.append(dict(id=r['id'],primed=obj['suggested_category']))
  ps=Path('reload24.ps1').read_text().split('Start-Sleep 1')[0]
  try:
   subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',ps],check=True,timeout=12)
   time.sleep(.8)
   assert health()=='unavailable'
   for r,p,raw in pages:
    status,ms,obj=upload(raw)
    verify(23,status,obj,'-')
    with p.expect_response(lambda a:a.request.method=='POST' and a.url.endswith('/complaints/classify')) as req:
     p.locator('input[type=file]').set_input_files(dict(name='photo.jpg',mimeType='image/jpeg',buffer=raw))
    response=req.value
    verify(23,response.status,response.json(),'-')
    display=p.locator('.detection-issue').inner_text()
    assert 'manually' in display and p.get_by_text('Next Step',exact=True).is_enabled()
    results.append(dict(id=r['id'],api=status,body=obj,endpoint=response.url,display=display))
    print('fallback',r['id'],display,flush=True)
  finally:
   browser.close()
   for i in range(125):
    if health()=='ready':break
    time.sleep(1)
   assert health()=='ready'
  for r,p,raw in pages:
   status,ms,obj=upload(raw)
   assert status==200 and obj['status']=='ok'
   results.append(dict(id=r['id'],recovered=obj['suggested_category']))
 Path('recovery24.json').write_text(json.dumps(results,indent=2))
 print('PASS recovery')
