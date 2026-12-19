const assert=require('node:assert/strict');
const {spawn}=require('node:child_process');
const {chromium}=require('playwright-core');
const path=require('node:path');
const fs=require('node:fs');
const otp=require('../server/node_modules/otplib');
const Complaint=require('../server/models/Complaint');
const ui='http://127.0.0.1:5189';
const api='http://127.0.0.1:5097/api';
const sleep=ms=>new Promise(resolve=>setTimeout(resolve,ms));
const button=(page,name)=>page.getByRole('button',{name,exact:true}).first();
const post=(page,suffix)=>page.waitForResponse(r=>r.url().endsWith(suffix)&&!['OPTIONS','GET'].includes(r.request().method()));
module.exports=async function dashboards(users,password,id) {
  const vite=spawn(process.execPath,['node_modules/vite/bin/vite.js','preview','--outDir','../.local/dashboard-ui','--host','127.0.0.1','--port','5189','--strictPort'],{
    cwd:path.resolve(__dirname,'../client'),windowsHide:true,stdio:'ignore',
    env:{...process.env,VITE_API_URL:'http://127.0.0.1:5097',VITE_CIVIC_TRIAL:'true'}
  });
  let browser;
  const errors=[];
  try {
    for(let i=0;i<60;i++){
      await sleep(250);
      assert.equal(vite.exitCode,null);
      if((await fetch(ui).catch(()=>null))?.ok)break;
    }
    browser=await chromium.launch({channel:'chrome',headless:true});
    const pages={};
    for(const [role,{employeeId,secret}] of Object.entries(users)){
      const page=await browser.newPage({viewport:{width:1280,height:900},permissions:['geolocation'],geolocation:{latitude:26.84,longitude:80.91,accuracy:8}});
      pages[role]=page;
      page.setDefaultTimeout(12000);
      page.on('pageerror',e=>errors.push(role+' '+e.message));
      page.on('response',r=>{if(r.url().startsWith(api)&&r.status()>=400)errors.push(role+' '+r.status()+' '+new URL(r.url()).pathname)});
      await page.route('**/*',route=>[ui, new URL(api).origin].includes(new URL(route.request().url()).origin)?route.continue():route.abort());
      await page.goto(ui+'/login');
      await page.fill('#employeeId',employeeId);
      await page.fill('#password',password);
      await page.click('button[type=submit]');
      if(secret){
        await page.waitForSelector('input[name=otp]');
        await page.fill('input[name=otp]',otp.generateSync({secret}));
        await page.click('button[type=submit]');
      }
      await page.waitForURL(ui+'/dashboard/'+role);
      const heading={citizen:'Welcome, Local Test',operator:'Operator Dashboard',
        admin:'Municipal Admin Dashboard',state:'State Admin Dashboard'}[role];
      await page.getByRole('heading',{name:heading,exact:true}).waitFor();
      console.log('PASS dashboard',role,heading);
    }
    const {citizen,operator,admin,state}=pages;
    const citizenToken=await citizen.evaluate(()=>localStorage.getItem('token'));
    const forbidden=await citizen.request.patch(api+'/complaints/'+id+'/claim',{headers:{Authorization:'Bearer '+citizenToken}});
    assert.equal(forbidden.status(),403);
    const sanctions=citizen.waitForResponse(r=>r.url()===api+'/moderation/my-penalties' && r.request().method()==='GET');
    await citizen.goto(ui+'/dashboard/appeal');
    assert.equal((await sanctions).status(),200);
    await citizen.getByText(/No penalties found/).waitFor();
    await admin.goto(ui+'/admin');
    await admin.getByRole('heading',{name:'Admin Dashboard',exact:true}).waitFor();
    await admin.goto(ui+'/dashboard/admin');
    await admin.getByRole('heading',{name:'Municipal Admin Dashboard'}).first().waitFor();
    console.log('PASS citizen appeal status and administrator overview');
    await citizen.goto(ui+'/sos');
    await citizen.getByText(/Location Detected: 26.8400, 80.9100/).waitFor();
    await citizen.goto(ui+'/register');
    const next=button(citizen,'Next Step');
    await citizen.locator('input[type=file]').first().setInputFiles(path.resolve(__dirname,'../vision_trial/hack/demo-photos/garbage.jpg'));
    await citizen.getByText('Select a category manually',{exact:true}).first().waitFor();
    await next.click();
    await citizen.getByText(/26\.84/).first().waitFor();
    await next.click();
    await citizen.getByRole('combobox').first().click();
    await citizen.getByRole('option',{name:/Garbage/}).click();
    await citizen.locator('textarea').first().fill('Test litter near bus shelter');
    await next.click();
    const submitted=post(citizen,'/api/complaints');
    await button(citizen,'Submit Ticket').click();
    const report=await submitted;
    assert.equal(report.status(),201);
    const reportId=(await report.json()).data._id;
    const tracking='CL-'+reportId.slice(-8).toUpperCase();
    await citizen.getByText(tracking,{exact:false}).first().waitFor();
    await operator.reload();
    const work=operator.getByText(tracking,{exact:false}).locator('..').getByRole('button',{name:'Claim complaint'});
    console.log('PASS citizen photo, location, category, submission and tracking ID');
    const claim=post(operator,'/claim');
    await work.click();
    const claimed=await claim;
    assert.equal(claimed.status(),200);
    const ticket=(await claimed.json()).data._id;
    assert.equal(ticket,reportId);
    const bytes=fs.readFileSync(path.resolve(__dirname,'../vision_trial/hack/demo-photos/infrastructure.jpg'));
    const token=await operator.evaluate(()=>localStorage.getItem('token'));
    const headers={Authorization:'Bearer '+token};
    const resolveUrl=api+'/complaints/'+ticket+'/resolve';
    const evidence={evidenceLat:'26.84',evidenceLng:'80.91',evidenceImage:{name:'repair.jpg',mimeType:'image/jpeg',buffer:bytes}};
    for(const change of [{evidenceLat:'26.9',evidenceTimestamp:new Date().toISOString()},{evidenceTimestamp:'2001-01-01T12:00:00Z'}, {},{evidenceTimestamp:'invalid'},{evidenceTimestamp:'2099-12-01T00:00:00Z'},{evidenceTimestamp:new Date().toISOString(),evidenceImage:{...evidence.evidenceImage,buffer:Buffer.from('corrupt')}},{evidenceTimestamp:new Date().toISOString(),evidenceImage:{...evidence.evidenceImage,buffer:fs.readFileSync(path.resolve(__dirname,'../vision_trial/hack/demo-photos/garbage.jpg'))}}]){
      const r=await operator.request.post(resolveUrl,{headers,multipart:{...evidence,...change}});
      assert.equal(r.status(),422,'invalid repair accepted or server error '+r.status());
      assert.equal((await Complaint.findById(ticket)).status,'in_progress');
    }
    console.log('PASS assignment and seven rejected repairs');
    await operator.locator('input[name=photo]').first().setInputFiles(evidence.evidenceImage);
    const repair=post(operator,'/resolve');
    await button(operator,'Verify repair').click();
    const verified=await repair;
    assert.equal(verified.status(),200);
    const data=await verified.json();
    assert(data.requiresHumanReview && !data.autoApproved);
    await operator.getByText(/Evidence requires human inspector review/).first().waitFor();
    const saved=await Complaint.findById(ticket);
    assert(saved.requiresManualReview && saved.status==='resolved');
    console.log('PASS repair and inspector review flag');
    const inspect=async(page,label)=>{
      await button(page,'Refresh').click();
      await page.getByText('Inspect CL-'+ticket.slice(-8).toUpperCase(),{exact:false}).click();
      await page.getByAltText('Repair evidence').waitFor();
      const result=post(page,'/inspection');
      await button(page,label).click();
      assert.equal((await result).status(),200);
    };
    const inspectionUrl=api+'/complaints/'+ticket+'/inspection';
    const decision={decision:'approve',resolvedAt:saved.resolvedAt};
    assert.equal((await operator.request.patch(inspectionUrl,{headers,data:decision})).status(),403);
    await inspect(admin,'Return to operator');
    assert.equal((await Complaint.findById(ticket)).status,'in_progress');
    await operator.reload();
    await operator.locator('input[name=photo]').first().setInputFiles(evidence.evidenceImage);
    const retry=post(operator,'/resolve');
    await button(operator,'Verify repair').click();
    assert.equal((await retry).status(),200);
    const adminToken=await admin.evaluate(()=>localStorage.getItem('token'));
    assert.equal((await admin.request.patch(inspectionUrl,{headers:{Authorization:'Bearer '+adminToken},data:decision})).status(),409);
    await inspect(state,'Approve repair');
    const inspected=await Complaint.findById(ticket);
    assert(inspected.resolutionVerified && !inspected.requiresManualReview && inspected.status==='resolved');
    await citizen.goto(ui+'/dashboard/citizen');
    await citizen.getByText(/Repair approved after inspection/).first().waitFor();
    console.log('PASS return, resubmission, stale decision rejection, approval and citizen tracking');
    // All four simulated users share one loopback IP. Respect the API
    // budget before the SOS sequence, which includes live socket refreshes.
    const budget=await citizen.request.get(api+'/emergencies');
    const remaining=Number(budget.headers()['ratelimit-remaining']);
    if(remaining<30){
      const reset=Number(budget.headers()['ratelimit-reset']);
      assert(reset>=0 && reset<=60);
      await sleep(1000*(reset+1));
    }
    await button(admin,'Emergency dashboard').click();
    await admin.waitForURL(ui+'/emergency-dashboard');
    await admin.locator('h1').first().waitFor();
    await button(citizen,'Emergency SOS').click();
    await citizen.getByText('life-threatening emergency',{exact:true}).click();
    const sent=post(citizen,'/api/emergencies');
    await button(citizen,'Submit Emergency Alert').click();
    const created=await sent;
    assert.equal(created.status(),201);
    const sos=(await created.json()).data._id;
    console.log('PASS SOS created');
    const statusUrl=api+'/emergencies/'+sos+'/status';
    const blocked=await operator.request.patch(statusUrl,{headers,data:{status:'resolved'}});
    assert.equal(blocked.status(),409);
    await admin.reload();
    const start=post(admin,'/status');
    await button(admin,'START ACTION').click();
    assert.equal((await start).status(),200);
    const code=citizen.locator('[data-sos-code]');
    await code.waitFor();
    const initialCode=await code.innerText();
    const emergency=require('../server/models/EmergencyComplaint');
    await emergency.updateOne({_id:sos},{$set:{codeExpiresAt:new Date(Date.now()-1000)}});
    const expired=await operator.request.post(api+'/emergencies/'+sos+'/verify',{headers,data:{otp:initialCode}});
    assert.equal(expired.status(),400);
    await citizen.waitForFunction(()=>!document.querySelector('[data-sos-code]'));
    await button(admin,'ACKNOWLEDGE').click();
    await code.waitFor();
    const pin=await code.innerText();
    console.log('PASS expired code rejected, replacement delivered');

    console.log('PASS citizen received code');
    await operator.getByRole('button',{name:/View Details.*Verify/}).first().click();
    const verifyUrl=api+'/emergencies/'+sos+'/verify';
    const invalid=await operator.request.post(verifyUrl,{headers,data:{otp:'0000'}});
    assert.equal(invalid.status(),400);
    await operator.getByPlaceholder('0 0 0 0').fill(pin);
    const verifiedSOS=post(operator,'/verify');
    await button(operator,'VERIFY').click();
    assert.equal((await verifiedSOS).status(),200);
    const replay=await operator.request.post(verifyUrl,{headers,data:{otp:pin}});
    assert([400,409].includes(replay.status()));
    await citizen.getByText('Emergency report closed').waitFor();
    await admin.getByText(/ID: .*resolved/).first().waitFor();
    let listing=await citizen.request.get(api+'/emergencies');
    if(listing.status()===429){
      const seconds=Number(listing.headers()['retry-after']);
      assert(seconds>0 && seconds<=60);
      console.log('Waiting for shared localhost API window',seconds);
      await sleep(1000*(seconds+1));
      listing=await citizen.request.get(api+'/emergencies');
    }
    assert.equal(listing.status(),200);
    const list=await listing.json();
    assert(list.data.some(row=>row._id===sos && row.status==='resolved' && !row.verificationCode));
    console.log('PASS emergency closure and replay prevention');
    { // Simulate only the microphone and browser speech engine. Send the
    // final result after stop(), as real recognizers can do.
    await citizen.addInitScript(() => {
      class SpeechFixture {
        start() {}
        stop() {
          const result=[{transcript:'The streetlight is broken outside the school'}];
          result.isFinal=true;
          this.onresult({resultIndex:0,results:[result]});
          this.onend();
        }
        abort() {}
      }
      window.SpeechRecognition=window.webkitSpeechRecognition=SpeechFixture;
    });
    await citizen.goto(ui+'/voice');
    await button(citizen,'Start recording').click();
    const analyzed=post(citizen,'/voice/analyze');
    await button(citizen,'Stop recording').click();
    assert.equal((await (await analyzed).json()).analysis.category,'electricity');
    const saved=post(citizen,'/complaints/voice');
    await button(citizen,'Submit Complaint').click();
    const voice=await saved;
    assert.equal(voice.status(),201);
    const report=(await voice.json()).data;
    assert.equal(report.locationSource,'gps');
    assert.equal(report.locationAccuracy,8);
    assert.equal(report.category,'electricity');
    assert(report.userId);
    const tracking='CL-'+report._id.slice(-8).toUpperCase();
    await citizen.waitForURL(ui+'/track?id='+tracking);
    assert.equal(await citizen.getByRole('searchbox').inputValue(),tracking);
    console.log('PASS speech fixture, analysis, authenticated complaint and tracking');
    }
    assert.deepEqual(errors,[]);
  }finally{
    if(errors.length)console.log(errors);
    await browser?.close();
    vite.kill();
  }
};
