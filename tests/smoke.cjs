const { chromium } = require('playwright-core');
const assert = require('node:assert/strict');
const path = require('node:path');
const root = path.resolve(__dirname, '..');
const api = 'http://127.0.0.1:5074';
const ui = 'http://localhost:5174';
const cases = {
  pothole: 'Pothole / Road Damage',
  electricity: 'Streetlight Issue',
  garbage: 'Garbage / Littering',
  water: 'Water Leakage',
  infrastructure: 'Damaged Infrastructure',
  open_manhole: 'Open Manhole',
};
async function main() {
  const mode = process.argv[2];
  assert(['run', 'manual', 'research'].includes(mode), 'Supply run, manual or research');
  const health = await (await fetch(api + '/health')).json();
  assert.equal(health.visionMode,mode);
  assert.equal(health.status, 'healthy');
  assert.equal(health.visionTrial, mode !== 'manual' ? 'ready' : 'disabled');
  const browser = await chromium.launch({channel: 'chrome', headless: true});
  try {
    const page = await browser.newPage({viewport:{width:390, height:844}, serviceWorkers:'block',
      permissions:['geolocation'], geolocation:{latitude:26.84,longitude:80.91,accuracy:9}});
    const bad = await page.request.post(api+'/api/complaints/classify', {
      multipart: {image: {name:'invalid.jpg', mimeType:'image/jpeg', buffer:Buffer.from('invalid')}}
    });
    assert.equal(bad.status(), 422);
    console.log('PASS corrupt image rejected');
    for(const [key,label] of Object.entries(cases)) {
      await page.goto(ui+'/register');
      assert.equal(await page.getByText(/Hackathon demo|Sample records/i).count(),0);
      const response = page.waitForResponse(r => r.url().endsWith('/api/complaints/classify') && r.request().method()==='POST');
      await page.locator('input[type=file]').first().setInputFiles(path.join(root,'vision_trial/hack/demo-photos',key+'.jpg'));
      const result = await (await response).json();
      assert.equal(result.review_required, true);
      assert.equal(result.suggested_category, mode !== 'manual' ? key : null);
      await page.getByText(mode !== 'manual' ? 'Suggested: '+label : 'Select a category manually', {exact:true}).first().waitFor({timeout:12000});
      assert(await page.evaluate(()=>document.documentElement.scrollWidth <= innerWidth));
      if(key==='pothole'){
        const next=page.getByRole('button',{name:'Next Step'});
        await next.click();
        await page.getByText(/26\.84/).first().waitFor({timeout:8000});
        await next.click();
        const select=page.getByRole('combobox').first();
        await select.click();
        await page.getByRole('option',{name:/Water Leakage/}).click();
        assert((await select.innerText()).includes('Water Leakage'));
        if(mode!=='manual')await page.getByText('Your selection replaces the suggestion.').waitFor();
        console.log('PASS simulated GPS and manual category correction');
      }
      console.log('PASS',key,result.suggested_category || 'manual');
    }
  } finally {
    await browser.close();
  }
}
main().catch(err => {console.error(err); process.exitCode=1;});
