// Plays a whole race in real time through the page's real controls, as a sloppy driver: late, all-or-nothing steering, never brakes.
// usage: PW_DIR=<folder with node_modules/playwright-core> node tools/playtest.mjs <url> <out-prefix> keys|touch
// Starts from the menu, checks pause, finishes, reads the results, then races again. Prints every on-screen message.
import { createRequire } from 'node:module';
const { chromium } = createRequire(process.env.PW_DIR + '/')('playwright-core');
const [url, out, how = 'keys'] = process.argv.slice(2), thumb = how === 'touch', logs = [];
const browser = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
const ctx = await browser.newContext(thumb ? { viewport: { width: 844, height: 390 }, deviceScaleFactor: 2, hasTouch: true, isMobile: true } : { viewport: { width: 1280, height: 720 } }), page = await ctx.newPage();
page.on('console', (m) => { if (m.type() === 'error') logs.push(m.text().slice(0, 300)); }); page.on('pageerror', (e) => logs.push('PAGE ERROR ' + e.message)); page.on('response', (r) => { if (r.status() >= 400) logs.push(r.status() + ' ' + r.url()); });
const t0 = Date.now(); await page.goto(url); await page.waitForFunction(() => window.__ready, null, { timeout: 30000 }); console.log(how, 'ready after', Date.now() - t0, 'ms. automatic gas', await page.isChecked('#autogas'));
await page.evaluate(() => { window.__said = []; new MutationObserver(() => { const t = document.getElementById('msg').textContent; if (t && __said.at(-1)?.[1] !== t) __said.push([+__g.S.race.clock.toFixed(1), t]); }).observe(document.getElementById('msg'), { childList: true, characterData: true, subtree: true }); });
if (thumb) await page.tap('#go'); else await page.click('#go');
const cdp = await ctx.newCDPSession(page), held = {}; let finger = false, shots = 0, paused = false, useDown = 0;
const key = async (k, on) => { if (!!held[k] === on) return; held[k] = on; await page.keyboard[on ? 'down' : 'up'](k); };
const X = 180, Y = 250, touches = async (type, pts) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: pts });
if (!thumb) await key('w', true);
const peek = () => page.evaluate(() => { const g = __g, r = g.S.race, y = r.cars[0], t = r.track, f = t.frame(y.s + y.v * 0.1); return { mode: g.S.mode, clock: r.clock, d: y.d, lat: y.side || 0, cat: ((t.tagS.cat - y.s + t.L) % t.L), item: y.item, age: y.itemAge, slow: g.S.slow, place: y.place, done: y.done, bend: f.kRight, v: y.v, m: y.mode }; });
for (let n = 0; n < 4000; n++) {
  const p = await peek(); if (p.mode === 'done' || p.clock > 200) break;
  if (p.done) { await page.waitForTimeout(200); continue; }
  const err = (p.cat < 45 ? 2.2 : 0) - (p.d + p.lat * 0.18), s = Math.abs(err) < 0.7 ? 0 : Math.sign(err);
  if (thumb) { const pts = [{ x: X + s * 50, y: Y, id: 1 }]; if (p.item && p.age > 1.2 && !useDown) { const b = await page.locator('#use').boundingBox(); pts.push({ x: b.x + b.width / 2, y: b.y + b.height / 2, id: 2 }); useDown = 1; await touches('touchStart', pts); } else if (useDown) { useDown = 0; const b = await page.locator('#use').boundingBox(); await touches('touchEnd', [{ x: b.x + b.width / 2, y: b.y + b.height / 2, id: 2 }]); } /* touchEnd lifts the fingers it lists */ if (!finger) { finger = true; await touches('touchStart', [{ x: X, y: Y, id: 1 }]); } await touches('touchMove', pts.slice(0, 1 + useDown)); }
  else { await key('a', s < 0); await key('d', s > 0); if (p.item && p.age > 1.2) await page.keyboard.press('Space'); }
  if (p.slow > 0 && shots < 4) await page.screenshot({ path: `${out}-slow${shots++}.jpg`, type: 'jpeg', quality: 80 });
  if (!paused && p.clock > 12) { paused = true; if (thumb) { await touches('touchEnd', []); finger = false; await page.tap('#pausebtn'); } else await page.keyboard.press('p'); const a = await peek(); await page.waitForTimeout(500); const b = await peek(); console.log('pause holds the race still:', a.clock === b.clock); if (thumb) await page.tap('#resume'); else await page.click('#resume'); }
  await page.waitForTimeout(70);
}
if (finger) await touches('touchEnd', []); for (const k of Object.keys(held)) await key(k, false);
await page.waitForSelector('#results:not([hidden])', { timeout: 15000 }).catch(() => logs.push('NO RESULTS SHEET')); await page.waitForTimeout(700); await page.screenshot({ path: `${out}-results.jpg`, type: 'jpeg', quality: 82 });
console.log('result', JSON.stringify(await page.evaluate(() => { const y = __g.S.race.cars[0]; return { title: document.getElementById('rtitle').textContent, time: +(y.done || 0).toFixed(1), ...y.count, sharpness: +__g.S.dpr.toFixed(2) }; })));
console.log('said', (await page.evaluate(() => __said)).map(([t, m]) => `${t} ${m}`).join(' | '));
if (thumb) await page.tap('#again'); else await page.click('#again'); await page.waitForTimeout(800); console.log('race again', JSON.stringify(await page.evaluate(() => ({ mode: __g.S.mode, clock: +__g.S.race.clock.toFixed(1), sheetGone: document.getElementById('results').hidden }))));
console.log('problems', JSON.stringify([...new Set(logs)])); await browser.close();
