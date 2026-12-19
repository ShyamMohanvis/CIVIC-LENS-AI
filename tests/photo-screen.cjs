const {chromium}=require('playwright-core');
const {readFileSync,writeFileSync}=require('node:fs');
const {createHash}=require('node:crypto');
const path=require('node:path');
const assert=require('node:assert/strict');
const suites = {
  '--screen11': ['screen11.json', 'screen11-results.json'],
  '--screen9': ['screen9.json', 'screen9-results.json'],
  '--screen8': ['screen8.json', 'screen8-results.json'],
  '--screen7': ['screen7.json', 'screen7-results.json'],
  '--screen6': ['screen6.json', 'screen6-results.json'],
  '--screen5': ['screen5.json', 'screen5-results.json'],
  '--screen4': ['screen4.json', 'screen4-results.json'],
  '--fresh': ['fresh-screen.json', 'fresh-results.json'],
  '--original': ['photo-screen.json', 'observed.json'],
};
const option = process.argv[2] || '--original';
if (!Object.hasOwn(suites, option)) throw new Error('Unknown photo suite');
const [manifest, outputFile] = suites[option];
const entries = require('./' + manifest);
const rows = ['--screen5', '--screen6', '--screen7', '--screen8', '--screen9', '--screen11'].includes(option) ? entries.filter(row => row.split === 'test') : entries;
assert(rows.length > 0);
const folder=path.resolve(__dirname,'../.local/unseen');
const labels={pothole:'Pothole / Road Damage',garbage:'Garbage / Littering',
  electricity:'Streetlight Issue',water:'Water Leakage',open_manhole:'Open Manhole',
  infrastructure:'Damaged Infrastructure'};
const url='http://127.0.0.1:5074/api/complaints/classify';

async function run(){
  const health=await (await fetch('http://127.0.0.1:5074/health')).json();
  assert.equal(health.visionTrial,'ready');
  const browser=await chromium.launch({channel:'chrome',headless:true});
  try {
    const page=await browser.newPage({viewport:{width:390,height:844},serviceWorkers:'block'});
    const results=[];
    for(const row of rows){
      const buffer=readFileSync(path.join(folder,row.file));
      assert.equal(createHash('sha256').update(buffer).digest('hex'),row.sha256);
      let response;
      for(let attempt=0;attempt<2;attempt++){
        await page.goto('http://localhost:5174/register',{waitUntil:'domcontentloaded'});
        const pending=page.waitForResponse(r=>r.url()===url && r.request().method()==='POST');
        await page.locator('input[type=file]').first().setInputFiles({name:'capture.jpg',mimeType:'image/jpeg',buffer});
        response=await pending;
        if(response.status()!==429)break;
        await page.waitForTimeout(61000);
      }
      assert.equal(response.status(),200);
      const output=await response.json();
      assert.equal(output.status,'ok');
      assert.equal(output.review_required,true);
      const predicted=output.suggested_category || 'background';
      const display=output.suggested_category?'Suggested: '+labels[predicted]:'Select a category manually';
      await page.getByText(display,{exact:true}).first().waitFor({timeout:12000});
      const correct=predicted===row.expected;
      results.push({file:row.file,split:row.split,expected:row.expected,predicted,reason:output.error_code||null,correct});
      console.log(row.split,row.file,row.expected,predicted,correct?'PASS':'MISS');
      writeFileSync(path.join(folder,outputFile),JSON.stringify(results,null,2));
    }
    for(const split of new Set(rows.map(row=>row.split))){
      const entries=results.filter(r=>r.split===split);
      const bg=entries.filter(r=>r.expected==='background');
      console.log(split,entries.filter(r=>r.correct).length,'/',entries.length,'false positives',bg.filter(r=>!r.correct).length,'/',bg.length);
    }
    if(results.some(r=>!r.correct))process.exitCode=1;
  } finally {await browser.close();}
}
run().catch(e=>{console.error(e);process.exitCode=1});
