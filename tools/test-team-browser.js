const {chromium}=require('playwright');
const fs=require('fs'),path=require('path'),assert=require('assert/strict');
const DIR=process.env.AFTERDARK_TEST_EXTRACTED, ASSETS=process.env.AFTERDARK_TEST_TEAM_ASSETS;
const html=fs.readFileSync(path.join(DIR,'app.html'),'utf8'),themeJs=fs.readFileSync(path.join(DIR,'theme.js'),'utf8');
const themes=JSON.parse(fs.readFileSync(path.join(DIR,'themes.json'),'utf8'));
const prefix='https://raw.githubusercontent.com/C13ANK1LL01/Afterdark-Cloud/fb998071b9f11943893835feed53967fe0019f54/assets/f1/team-history-v1/';
const driverPrefix='https://raw.githubusercontent.com/C13ANK1LL01/Afterdark-Cloud/f4c061af0f1a445a64fbc540656e1320dfa39227/assets/f1/driver-history-v1/', DRIVER_ASSETS=process.env.AFTERDARK_TEST_DRIVER_ASSETS,hasDrivers=themes.length===1421;
(async()=>{
const browser=await chromium.launch({headless:true,channel:'msedge',args:['--no-sandbox']});
const p=await browser.newPage({viewport:{width:1440,height:900}});
const errors=[],requests=[];
p.on('pageerror',e=>errors.push(e.message));
await p.route('**/*',async route=>{
 const u=route.request().url();
 if(u==='http://127.0.0.1:47829/')return route.fulfill({status:200,contentType:'text/html',body:html});
 if(u==='https://soundcloud.com/')return route.fulfill({status:200,contentType:'text/html',body:'<!doctype html><html><head></head><body class="theme-dark"><div id="app" style="width:100%;height:100%;margin:0"><main></main></div></body></html>'});
 if(u.startsWith(prefix)){requests.push(u);const rel=u.slice(prefix.length);return route.fulfill({status:200,contentType:'image/webp',path:path.join(ASSETS,rel)})}
 if(DRIVER_ASSETS&&u.startsWith(driverPrefix)){requests.push(u);return route.fulfill({status:200,contentType:'image/webp',path:path.join(DRIVER_ASSETS,u.slice(driverPrefix.length))})}
 return route.abort();
});
await p.goto('http://127.0.0.1:47829/');await p.locator('button[data-view=settings]').click();
assert.equal(await p.locator('[data-team-history]').count(),187);
assert.equal(await p.locator('.team-history-group:not(.driver-history-group)').count(),9);
assert.equal(await p.locator('.team-history-group:not(.driver-history-group)[open]').count(),0);
assert.equal(requests.length,0);
if(hasDrivers){
 assert.equal(await p.locator('[data-driver-history]').count(),921);
 assert.equal(await p.locator('.driver-history-group').count(),10);
 assert.equal(await p.locator('.driver-history-group[open]').count(),0);
 await p.locator('#driverSearch').fill('Kimi Raikkonen');
 await p.locator('[data-theme-id="f1-driver-kimi-raikkonen"]').scrollIntoViewIfNeeded();await p.waitForTimeout(600);
 assert.equal(await p.locator('[data-driver-history]:visible').count(),1);
 await p.locator('[data-theme-id="f1-driver-kimi-raikkonen"]').click();
 await p.waitForTimeout(500);
 assert.equal(await p.locator('html').getAttribute('data-ad-theme'),'f1-driver-kimi-raikkonen');
 assert(requests.includes(driverPrefix+'wallpapers/f1-driver-kimi-raikkonen.webp'));
 assert(requests.includes(driverPrefix+'thumbnails/f1-driver-kimi-raikkonen.webp'));
 const size=await p.locator('#afterdark-circuit-vector').boundingBox();assert.equal(size.width,1440);assert.equal(size.height,900);
 await p.locator('#driverSearch').fill('zzzz no such driver');
 assert.equal(await p.locator('[data-driver-history]:visible').count(),0);
 await p.locator('#driverSearch').fill('');
 // Group visibility is isolated; team filtering must not hide driver groups.
}
await p.locator('#teamSearch').fill('Ferrari');
if(hasDrivers)assert.equal(await p.locator('.driver-history-group:not([hidden])').count(),10);
await p.locator('[data-theme-id="f1-team-ferrari"]').scrollIntoViewIfNeeded();await p.waitForTimeout(600);
assert.equal(await p.locator('[data-team-history]:visible').count(),1);
await p.locator('[data-theme-id="f1-team-ferrari"]').click();
await p.waitForTimeout(600);
assert.equal(await p.locator('html').getAttribute('data-ad-theme'),'f1-team-ferrari');
assert.equal(await p.locator('#afterdark-circuit-vector').count(),1);
const size=await p.locator('#afterdark-circuit-vector').boundingBox();assert.equal(size.width,1440);assert.equal(size.height,900);
assert(requests.includes(prefix+'wallpapers/f1-team-ferrari.webp'));assert(requests.includes(prefix+'thumbnails/f1-team-ferrari.webp'));
await p.locator('#teamSearch').fill('zzzz no such team');
assert.equal(await p.locator('[data-team-history]:visible').count(),0);
await p.locator('#teamSearch').fill('');
await p.locator('[data-theme-id="ember"]').click();
assert.equal(await p.locator('#afterdark-circuit-vector').count(),0);
await p.goto('https://soundcloud.com/');
const apply=async(id)=>p.evaluate(({t,js})=>{new Function('theme','glass','adTextMode',js)(t,0,0)}, {t:themes.find(t=>t.id===id),js:themeJs});
await apply('f1-team-ferrari');await p.waitForTimeout(500);
assert.equal(await p.locator('#afterdark-circuit-vector').count(),1);
const s=await p.locator('#afterdark-circuit-vector').boundingBox();assert.equal(s.width,1440);assert.equal(s.height,900);
await p.screenshot({path:path.join(DIR,'f1-ferrari-browser.png')});
await apply('original');assert.equal(await p.locator('#afterdark-circuit-vector').count(),0);
if(hasDrivers){
 await apply('f1-driver-lewis-hamilton');await p.waitForTimeout(600);
 assert.equal(await p.locator('#afterdark-circuit-vector').count(),1);
 const ds=await p.locator('#afterdark-circuit-vector').boundingBox();assert.equal(ds.width,1440);assert.equal(ds.height,900);
 await p.screenshot({path:path.join(DIR,'f1-lewis-hamilton-browser.png')});
 await apply('original');assert.equal(await p.locator('#afterdark-circuit-vector').count(),0);
}
assert.deepEqual(errors,[]);
await browser.close();console.log('PASS: historical team and driver filters, accent-insensitive driver search, and thumbnails; full viewport native injection and local selection; no team URL on initial load; old theme restoration.');
})().catch(e=>{console.error(e);process.exit(1)});
