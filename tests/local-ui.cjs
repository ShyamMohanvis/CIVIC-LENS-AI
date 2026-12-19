const assert = require('node:assert/strict');
const { chromium } = require('playwright-core');

async function check() {
  const browser = await chromium.launch({ channel: 'chrome', headless: true });
  try {
    const page = await browser.newPage({
      baseURL: process.argv[2] || 'http://localhost:5174',
      permissions: [], serviceWorkers: 'block', viewport: { width: 390, height: 844 }
    });
    await page.route('**/*.tile.openstreetmap.org/**', route => route.abort());
    let densityMap = [{lat: 28.461, lng: 77.501}, {lat: 28.462, lng: 77.503}];
    await page.route('**/api/analytics/heatmaps/**', route =>
      route.fulfill({json: {success: true, data: {densityMap}}}));
    await page.goto('/', {waitUntil: 'domcontentloaded'});
    const clusters = page.locator('.custom-cluster-marker');
    await clusters.first().waitFor({state: 'attached', timeout: 12000});
    assert.equal(await clusters.count(), 1);
    assert.equal((await clusters.first().textContent()).trim(), '2');
    densityMap = [];
    const response = page.waitForResponse(r => r.url().includes('/analytics/heatmaps/'));
    await page.reload({waitUntil: 'domcontentloaded'});
    await (await response).finished();
    await page.locator('.leaflet-container').waitFor();
    await page.locator('.leaflet-container').scrollIntoViewIfNeeded();
    assert.equal(await clusters.count(), 0);
    console.log('PASS aggregated and empty map fixtures');
    await page.goto('/voice', {waitUntil: 'domcontentloaded'});
    await page.getByText(/Allow location access and retry/).waitFor({timeout: 10000});
    console.log('PASS denied voice location');
  } finally {
    await browser.close();
  }
}
check().catch(error => { console.error(error); process.exitCode = 1; });
