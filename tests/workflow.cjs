const assert = require('node:assert/strict');
const {spawn} = require('node:child_process');
const {randomBytes,randomUUID} = require('node:crypto');
const {readFileSync} = require('node:fs');
const path = require('node:path');
const mongo = require('../server/node_modules/mongoose');
const otp = require('../server/node_modules/otplib');
const User = require('../server/models/User');
const Complaint = require('../server/models/Complaint');
const db = 'civic_disposable_'+randomBytes(12).toString('hex');
const uri = 'mongodb://127.0.0.1:27017/'+db;
const origin = 'http://127.0.0.1:5097';
const password = randomBytes(18).toString('hex')+'7!aB';
const wait = ms => new Promise(resolve=>setTimeout(resolve,ms));
async function request(route,body,token,method='POST',codes=[200],extra={}) {
  const headers = {...extra};
  if(token) headers.Authorization='Bearer '+token;
  if(body && !(body instanceof FormData)) {
    headers['Content-Type']='application/json';
    body=JSON.stringify(body);
  }
  const res = await fetch(origin+'/api/'+route,{method,body,headers,signal:AbortSignal.timeout(25000)});
  assert(codes.includes(res.status),route+' returned '+res.status);
  return res.json();
}
async function run() {
  await mongo.connect(uri);
  // Wait for our process to bind. A health probe alone may hit another
  // checkout or an overlapping test on the same port.
  const entry = "require('./index').server.once('listening',()=>process.send('bound'))";
  const child = spawn(process.execPath,['-e',entry],{
    cwd:path.resolve(__dirname,'../server'),windowsHide:true,stdio:['ignore','ignore','ignore','ipc'],
    env:{...process.env,HOST:'127.0.0.1',PORT:'5097',CORS_ORIGIN:'http://127.0.0.1:5189',MONGODB_URI:uri,NODE_ENV:'test',
      JWT_SECRET:randomBytes(48).toString('hex'),GEMINI_API_KEY:'',GROQ_API_KEY:'',
      INCIDENT_REVIEW_ENABLED:'true',DUPLICATE_DETECTION_ENABLED:'true'}
  });
  try {
    const [signal] = await require('node:events').once(child,'message',{
      signal:AbortSignal.timeout(30000)
    });
    assert.equal(signal,'bound');
    for(let i=0;i<60;i++){
      await wait(250);
      assert.equal(child.exitCode,null);
      if((await fetch(origin+'/health').catch(()=>null))?.ok)break;
      if(i===59)throw new Error('No isolated API');
    }
    const email=db+'@example.com';
    await request('auth/register',{name:'Local Test',email,password},null,'POST',[201]);
    const citizen=await request('auth/login',{employeeId:email,password});
    assert(citizen.token);
    console.log('PASS registration and login');
    const form=new FormData();
    form.append('image',new Blob([readFileSync(path.join(__dirname,'../vision_trial/hack/demo-photos/garbage.jpg'))],{type:'image/jpeg'}),'issue.jpg');
    for(const [k,v] of Object.entries({lat:'26.84',lng:'80.91',accuracy:'9',locationSource:'gps',categoryOverride:'garbage',description:'Garbage bags blocking the public footpath near the bus stop'}))form.append(k,v);
    const submit=key=>request('complaints',form,citizen.token,'POST',[200,201],{'Idempotency-Key':key});
    const key=randomUUID();
    const first=await submit(key);
    assert.equal(first.classification.finalCategory,'garbage');
    await submit(key);
    assert.equal(await Complaint.countDocuments(),1);
    const id=first.data._id;
    const list=await request('complaints?view=public',null,null,'GET');
    assert(JSON.stringify(list).includes(id));
    assert(!JSON.stringify(list).includes(email));
    console.log('PASS complaint, GPS fields, manual category, retry and public tracking');
    const second=await submit(randomUUID());
    assert.equal(await Complaint.countDocuments(),2);
    assert(second.duplicateInfo.possibleMatch || second.duplicateInfo.isDuplicate);
    console.log('PASS duplicate hint without merge');
    const users={citizen:{employeeId:email}};
    for(const role of ['MUNICIPAL_OPERATOR','MUNICIPAL_ADMIN','STATE_ADMIN']){
      const employeeId='TEST'+randomBytes(5).toString('hex').toUpperCase();
      const secret=otp.generateSecret();
      const user=await User.create({employeeId,password,name:'Test '+role,role,email:employeeId+'@demo.gov.in',createdBy:new mongo.Types.ObjectId(),isVerified:true,mfaEnabled:true,mfaSecret:secret,jurisdiction:{ulbCode:'UP-LKO-001',city:'Lucknow',state:'Uttar Pradesh'}});
      if(process.argv.includes('--dashboards')){
        const page={MUNICIPAL_OPERATOR:'operator',MUNICIPAL_ADMIN:'admin',STATE_ADMIN:'state'}[role];
        users[page]={employeeId,secret};
        continue;
      }
      const challenge=await request('auth/login',{employeeId,password});
      assert(challenge.mfaRequired && !challenge.token);
      const login=await request('auth/mfa/verify',{challenge:challenge.challenge,userId:user.id,token:otp.generateSync({secret})});
      assert(login.token);
      console.log('PASS MFA',role);
      if(role==='MUNICIPAL_OPERATOR'){
        const claim=()=>fetch(origin+'/api/complaints/'+id+'/claim',{method:'PATCH',headers:{Authorization:'Bearer '+login.token}}).then(r=>r.status);
        assert.deepEqual((await Promise.all([claim(),claim()])).sort(),[200,409]);
        console.log('PASS concurrent assignment');
      }
    }
    if(process.argv.includes('--dashboards'))await require('./dashboards.cjs')(users,password,id);
  } finally {
    child.kill();
    if(mongo.connection.name===db)await mongo.connection.dropDatabase();
  }
}
run().catch(e=>{console.error(e.stack);process.exitCode=1}).finally(()=>mongo.disconnect());
