from pathlib import Path
import requests,subprocess,os,secrets,time,re
db='civic_v6_qa_'+secrets.token_hex(7)
env=dict(os.environ,HOST='127.0.0.1',NODE_ENV='test',PORT='5095',CORS_ORIGIN='http://localhost:5174',JWT_SECRET=secrets.token_hex(42),GEMINI_API_KEY='',GROQ_API_KEY='',MONGODB_URI='mongodb://127.0.0.1:27017/'+db,INCIDENT_REVIEW_ENABLED='true')
server=subprocess.Popen(['node','index.js'],cwd='server',env=env,stdout=open('vision_trial/mvp5/operator_server.log','w'),stderr=subprocess.STDOUT)
try:
 for _ in range(100):
  assert server.poll() is None
  try:
   if requests.get('http://127.0.0.1:5095/health',timeout=1).ok:break
  except requests.RequestException:time.sleep(.4)
 src=Path('classifier_v5/qa.py').read_text(encoding='utf-8-sig').split("base='http")[0]
 exec(re.sub('civic_v5_qa_[a-f0-9]+',db,src))
 base='http://127.0.0.1:5095/api/'
 r=requests.post(base+'complaints',files={'image':('issue.jpg',Path('vision_trial/hack/demo-photos/garbage.jpg').read_bytes(),'image/jpeg')},headers={'Idempotency-Key':secrets.token_hex(15)},data=dict(categoryOverride='garbage',lat='26.84',lng='80.91',description='Hackathon simulation - test cleanup'))
 print('submit',r.status_code);assert r.status_code==201
 with sync_playwright()as pl:
  b=pl.chromium.launch(channel='chrome')
  p=b.new_page(viewport={'width':375,'height':812},geolocation={'latitude':26.84,'longitude':80.91,'accuracy':5},permissions=['geolocation'])
  p.set_default_timeout(20000)
  p.route('http://127.0.0.1:5074/**',lambda r:r.continue_(url=r.request.url.replace(':5074',':5095')))
  p.goto('http://localhost:5174/login')
  p.locator('#employeeId').fill(prefix+'0');p.locator('#password').fill(pw)
  p.locator('button[type=submit]').click();p.locator('[name=otp]').fill(code(keys[0]));p.locator('button[type=submit]').click()
  p.wait_for_url('**/dashboard/operator')
  with p.expect_response(lambda r:r.url.endswith('/claim'))as ev:p.get_by_text('Claim complaint',exact=True).click()
  print('claim',ev.value.status);assert ev.value.status==200
  p.locator('input[name=photo]').set_input_files(dict(name='repair.jpg',mimeType='image/jpeg',buffer=Path('vision_trial/hack/demo-photos/infrastructure.jpg').read_bytes()))
  with p.expect_response(lambda r:r.url.endswith('/resolve'))as ev:p.get_by_text('Verify repair',exact=True).click()
  print('resolution simulation',ev.value.status,ev.value.json().get('message'));assert ev.value.status==200
  assert ev.value.json()['requiresHumanReview'] and not ev.value.json()['autoApproved']
  assert p.evaluate('document.documentElement.scrollWidth')<=375
  b.close()
finally:server.terminate();server.wait()
