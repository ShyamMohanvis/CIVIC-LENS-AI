import sys,pathlib,secrets,subprocess,time,os,json,io,base64,hmac,hashlib,struct
from PIL import Image,ImageDraw
from pathlib import Path
sys.path.append(str(Path('../CivicLensAI_Research_Excellence_V5/prototype/.venv/Lib/site-packages').resolve()))
from playwright.sync_api import sync_playwright
out=Path('../LeanKit913/review')
pw=secrets.token_hex(16);prefix='QA'+secrets.token_hex(3).upper()
js="""const m=require('mongoose'),User=require('./models/User'),otp=require('otplib');
(async()=>{await m.connect('mongodb://127.0.0.1:27017/civic_restore_913_7b228');
for(const [j,role] of ['MUNICIPAL_OPERATOR','MUNICIPAL_ADMIN','STATE_ADMIN'].entries()){
let u=await User.create({employeeId:process.env.PREF+j,name:'QA Staff',role,email:process.env.PREF+j+'@test.gov.in',createdBy:new m.Types.ObjectId(),isVerified:true,password:process.env.PW,mfaEnabled:true,mfaSecret:otp.generateSecret(),jurisdiction:{ulbCode:'UP-LKO-001',city:'Lucknow',state:'Uttar Pradesh'}});console.log(u.mfaSecret)}
await m.disconnect()})()"""
keys=subprocess.check_output(['node','-e',js],cwd='server',env=dict(os.environ,PREF=prefix,PW=pw),stderr=subprocess.DEVNULL).decode().splitlines()
def code(k):
 d=hmac.digest(base64.b32decode(k+'='*(-len(k)%8)),struct.pack('>Q',int(time.time())//30),'sha1');i=d[-1]&15
 return '%06d'%((int.from_bytes(d[i:i+4],'big')&2147483647)%1000000)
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
 login=api.post(base+'auth/login',data=dict(employeeId=phone,password=pw))
 print('phone',login.status)
 rt=dict(refreshToken=login.json()['refreshToken'])
 rotation=api.post(base+'auth/refresh',data=rt)
 print('rotation',rotation.status,'replay',api.post(base+'auth/refresh',data=rt).status)
 print('citizen approve',api.post(base+'auth/approve-staff',headers=headers,data={}).status)
 proof=api.post(base+'auth/login',data=dict(employeeId=prefix+'0',password=pw)).json()
 print('staff password alone token',bool(proof.get('token')),'wrong MFA',api.post(base+'auth/mfa/verify',data=dict(userId=proof['userId'],challenge=proof['challenge'],token=str((int(code(keys[0]))+1)%1000000).zfill(6))).status)
 im=Image.new('RGB',(256,192),(114,123,111));ImageDraw.Draw(im).ellipse((105,119,157,143),fill=(56,56,55));buf=io.BytesIO();im.save(buf,'PNG')
 file={'name':'sample.png','mimeType':'image/png','buffer':buf.getvalue()}

 for i in range(2):
  if i==0:data=dict(image=file,lat=str(16+secrets.randbelow(5000)/1000),lng='79.11',description='Public pavement test',categoryOverride='infrastructure')
  r=api.post(base+'complaints',multipart=data,headers={**headers,'Idempotency-Key':secrets.token_hex(16)},timeout=45000)
  print('same photo',i,r.status,r.text()[:350])
 file['buffer']=b'invalid'
 print('corrupt',api.post(base+'complaints/classify',multipart={'image':file},headers=headers).status)
 b.close()
