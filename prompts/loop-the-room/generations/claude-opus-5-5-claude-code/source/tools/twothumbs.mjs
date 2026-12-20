// Does the item button work while the other thumb steers, and does steering survive it? Real touch events, phone size.
// usage: PW_DIR=<folder with node_modules/playwright-core> node tools/twothumbs.mjs <url>
import { createRequire } from 'node:module';
const { chromium } = createRequire(process.env.PW_DIR + '/')('playwright-core');
const url = process.argv[2], bad = [], browser = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
const ctx = await browser.newContext({ viewport: { width: 844, height: 390 }, deviceScaleFactor: 2, hasTouch: true, isMobile: true }), page = await ctx.newPage();
page.on('response', (r) => { if (r.status() >= 400) bad.push(r.status() + ' ' + r.url().split('/').pop()); }); page.on('pageerror', (e) => bad.push(e.message)); page.on('requestfailed', (r) => bad.push('failed ' + r.url().split('/').pop()));
for (let k = 0; k < 3; k++) { const t = Date.now(); await page.goto(url, { waitUntil: 'load' }); await page.waitForFunction(() => window.__ready, null, { timeout: 30000 }); console.log('load', k + 1, Date.now() - t, 'ms'); }
await page.tap('#go'); await page.waitForFunction(() => __g.S.race.clock > 0.5); const cdp = await ctx.newCDPSession(page), send = (type, touchPoints) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints }), b = await page.locator('#use').boundingBox(), L = (dx) => ({ x: 180 + dx, y: 250, id: 1 }), R = { x: b.x + b.width / 2, y: b.y + b.height / 2, id: 2 };
const look = () => page.evaluate(() => ({ steer: +__g.input.steer.toFixed(2), item: __g.S.race.cars[0].item })); const give = () => page.evaluate(() => { const c = __g.S.race.cars[0]; c.item = 'nitro'; c.spin = 0; c.safe = 5; });
await send('touchStart', [L(0)]); await send('touchMove', [L(-50)]); await page.waitForTimeout(80); console.log('steering left', JSON.stringify(await look()));
let ok = 0; for (let k = 0; k < 10; k++) { await give(); await send('touchStart', [L(-50), R]); await page.waitForTimeout(60); const a = await look(); await send('touchEnd', [R]); /* lifts only the finger it lists */ await page.waitForTimeout(40); const c = await look(); if (a.item !== 'nitro' && c.steer < -0.5) ok++; else console.log('press', k, JSON.stringify(a), JSON.stringify(c)); }
console.log('item used and still steering:', ok, 'of 10'); await send('touchEnd', []); await page.waitForTimeout(60); console.log('thumb lifted', JSON.stringify(await look())); console.log('problems', JSON.stringify(bad)); await browser.close();
