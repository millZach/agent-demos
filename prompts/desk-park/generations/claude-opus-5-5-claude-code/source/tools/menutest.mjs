// The menu with real touches: every look, start, roll, open it again, change look in play, score kept. Sizes run side by side, each in its own page.
// usage: node tools/menutest.mjs <url> <out-prefix> [sizes=844x390,390x844]
import { createRequire } from 'node:module';
const { chromium } = createRequire(process.env.PW_DIR + '/')('playwright-core');
const [url, out, sizes = '844x390,390x844'] = process.argv.slice(2);
const browser = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
let bad = 0; const logs = [];
async function run(size) {
  const [width, height] = size.split('x').map(Number), said = [], ok = (label, v) => { if (!v) bad++; said.push((v ? 'PASS ' : 'FAIL ') + `${size}: ${label}`); };
  const page = await (await browser.newContext({ viewport: { width, height }, deviceScaleFactor: 2, hasTouch: true, isMobile: true })).newPage();
  page.on('pageerror', (e) => logs.push(size + ' pageerror: ' + e.message));
  page.on('console', (m) => { if (m.type() === 'error') logs.push(size + ' ' + m.text().slice(0, 200)); });
  await page.goto(url); await page.waitForFunction(() => window.__ready || window.__error, null, { timeout: 60000 });
  const look = () => page.evaluate(() => window.__fb.variant), open = () => page.evaluate(() => window.__fb.menu.open);
  const settled = (key) => page.waitForFunction((key) => window.__fb.variant === key && !document.getElementById('veil').classList.contains('on') && getComputedStyle(document.getElementById('veil')).opacity === '0' && document.getAnimations().every((a) => a.playState !== 'running'), key, { timeout: 30000 });
  const closed = () => page.waitForFunction(() => !window.__fb.menu.open, null, { timeout: 30000 }), shot = (n) => page.screenshot({ path: `${out}_${size}_${n}.png` });
  ok('the menu is open at the start', await open());
  ok('the name is on it', (await page.title()) === 'Desk Park' && await page.locator('#menu h1 [aria-label="Desk Park"]').isVisible());
  await settled('A'); await shot(1);
  await page.tap('.wall [data-k=B]'); await settled('B'); ok('tapping a deck changes the look', await look() === 'B'); await shot(2);
  await page.tap('.wall [data-k=C]'); await settled('C'); await shot(3);
  await page.tap('.go'); await closed(); ok('playing in the picked look', await look() === 'C');
  const x0 = await page.evaluate(() => window.__fb.skater.pos.x), c = await page.context().newCDPSession(page);
  await c.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x: width * 0.22, y: height * 0.65 }] });
  ok('the left thumb rolls the board', await page.waitForFunction((x0) => Math.abs(window.__fb.skater.pos.x - x0) > 0.05, x0, { timeout: 8000 }).then(() => true, () => false));
  await c.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
  const total = await page.evaluate(() => (window.__fb.score.total = 1234));
  await page.tap('#open-menu'); ok('the menu button opens it again', await open());
  await page.tap('.wall [data-k=A]'); await settled('A'); await shot(4);
  await page.tap('.go'); await closed();
  ok('look changed in play, score kept', await look() === 'A' && await page.evaluate((t) => window.__fb.score.total >= t, total));
  await page.reload(); await page.waitForFunction(() => window.__ready || window.__error, null, { timeout: 60000 });
  ok('it remembers the look next time', await look() === 'A' && await open());
  said.push('   memory ' + JSON.stringify(await page.evaluate(() => window.__fb.renderer.info.memory)));
  await page.context().close(); console.log(said.join('\n'));
}
await Promise.all(sizes.split(',').map(run));
console.log(bad ? bad + ' FAILED' : 'all pass', 'LOGS', JSON.stringify(logs));
await browser.close();
