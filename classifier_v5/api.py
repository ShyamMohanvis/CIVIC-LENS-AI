import sys,pathlib,secrets,subprocess,time,os,json,io,base64,hmac,hashlib,struct
from PIL import Image,ImageDraw
from pathlib import Path
sys.path.append(str(Path('../CivicLensAI_Research_Excellence_V5/prototype/.venv/Lib/site-packages').resolve()))
from playwright.sync_api import sync_playwright
out=Path('classifier_v5')
pw=secrets.token_hex(16);prefix='QA'+secrets.token_hex(3).upper()
js="""const m=require('mongoose'),User=require('./models/User'),otp=require('otplib');
(async()=>{await m.connect('mongodb://127.0.0.1:27017/civic_v5_qa_9b46a124f963');
for(const [j,role] of ['MUNICIPAL_OPERATOR','MUNICIPAL_ADMIN','STATE_ADMIN'].entries()){
let u=await User.create({employeeId:process.env.PREF+j,name:'QA Staff',role,email:process.env.PREF+j+'@test.gov.in',createdBy:new m.Types.ObjectId(),isVerified:true,password:process.env.PW,mfaEnabled:true,mfaSecret:otp.generateSecret(),jurisdiction:{ulbCode:'UP-LKO-001',city:'Lucknow',state:'Uttar Pradesh'}});console.log(u.mfaSecret)}
await m.disconnect()})()"""
keys=subprocess.check_output(['node','-e',js],cwd='server',env=dict(os.environ,PREF=prefix,PW=pw),stderr=subprocess.DEVNULL).decode().splitlines()
def code(k):
 d=hmac.digest(base64.b32decode(k+'='*(-len(k)%8)),struct.pack('>Q',int(time.time())//30),'sha1');i=d[-1]&15
 return '%06d'%((int.from_bytes(d[i:i+4],'big')&2147483647)%1000000)
base='http://127.0.0.1:5091/api/'
import requests,concurrent.futures,datetime
def img(color):
 im=Image.new('RGB',(255,180),color);ImageDraw.Draw(im).ellipse((40,30,110,120),fill='green');b=io.BytesIO();im.save(b,'PNG');return b.getvalue()
raw=img('gray')
def login(i):
 r=requests.post(base+'auth/login',json=dict(employeeId=prefix+str(i),password=pw)).json()
 a=requests.post(base+'auth/mfa/verify',json=dict(userId=r['userId'],challenge=r['challenge'],token=code(keys[i])))
 return {'Authorization':'Bearer '+a.json()['token']}
auth=login(0)
x=requests.post(base+'auth/register',json=dict(name='Example Citizen',email=prefix+'@example.org',password=pw,phone='98'+str(secrets.randbelow(90000000)+10000000)))
headers={'Authorization':'Bearer '+x.json()['token']}
key=secrets.token_hex(14)
lat=12+secrets.randbelow(5000)/1000
def submit(desc,ll=lat,k=None,image=raw):
 d=dict(lat=ll,lng=79.2,categoryOverride='infrastructure')
 if desc:d.update(description=desc)
 r=requests.post(base+'complaints',data=d,files={'image':('sample.png',image,'image/png')},headers={**headers,'Idempotency-Key':k or secrets.token_hex(16)},timeout=50)
 j=r.json();doc=j.get('data',{})
 print(desc,r.status_code,doc.get('description'),doc.get('riskLevel'),j.get('_idempotent'),j.get('duplicateInfo',{}).get('isDuplicate'),flush=True)
 return doc.get('_id')
first=submit('Damaged wall',k=key)
assert first and submit('Damaged wall',k=key)==first
assert submit('Damaged wall')==first
assert submit('Damaged wall beside gate')!=first
assert submit('Unrelated event',lat+1,image=img('blue'))!=first
assert submit(None,lat+2)!=submit('Historical neighbour',lat+2)
with concurrent.futures.ThreadPoolExecutor(2) as pool:
 twins=list(pool.map(lambda i:submit('Concurrent report',lat+3),range(2)))
 assert twins[0] and twins[0]==twins[1]
print('concurrent match')
oth=requests.post(base+'auth/register',json=dict(name='Other Citizen',email=prefix+'b@example.org',password=pw,phone='97'+str(secrets.randbelow(90000000)+10000000)))
cross=requests.post(base+'complaints',data=dict(lat=lat,lng=79.2,categoryOverride='infrastructure',description='Damaged wall'),files={'image':('sample.png',raw,'image/png')},headers={'Authorization':'Bearer '+oth.json()['token'],'Idempotency-Key':secrets.token_hex(16)})
print('other citizen',cross.status_code,cross.json().get('duplicateInfo'))
assert cross.status_code==201 and cross.json()['data']['_id']!=first and cross.json()['data']['duplicateClusterId']==first
for lt in [lat+5,lat]:
 r=requests.post(base+'complaints/'+first+'/resolve',headers=auth,files={'evidenceImage':('fixed.png',img('yellow'),'image/png')},data=dict(evidenceLat=lt,evidenceLng=79.2,evidenceTimestamp=datetime.datetime.now(datetime.timezone.utc).isoformat(),notes='Fixture repair'))
 print('resolution',r.status_code,r.json().get('error'))
def preview(i):
 t=time.perf_counter();r=requests.post(base+'complaints/classify',files={'image':('a.png',raw if i>=0 else b'corrupt','image/png')},timeout=40)
 return [r.status_code,r.json().get('status'),round((time.perf_counter()-t)*1000)]
print('corrupt',preview(-1))
with concurrent.futures.ThreadPoolExecutor(5) as pool:print('parallel',list(pool.map(preview,range(5))))
print('warm',[preview(i) for i in range(10)])
