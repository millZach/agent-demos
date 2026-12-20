// Drive the page the way a phone does: real taps, real time. usage: node tools/playthrough.mjs <url> <out-prefix>
import { createRequire } from 'node:module';
const require = createRequire(process.env.PW_DIR + '/');
const { chromium } = require('playwright-core');
const [url, prefix] = process.argv.slice(2);
const browser = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
const page = await ctx.newPage();
const logs = [];
page.on('console', (m) => { if (m.type() === 'error' || m.type() === 'warning') logs.push(m.type() + ': ' + m.text()); });
page.on('pageerror', (e) => logs.push('pageerror: ' + e.message));
page.on('requestfailed', (r) => logs.push('failed: ' + r.url()));
page.on('response', (r) => { if (r.status() >= 400) logs.push(r.status() + ': ' + r.url()); });
const t0 = Date.now();
await page.goto(url + (url.includes('?') ? '&' : '?') + 'look=1'); // the look test, not the game
await page.waitForFunction(() => window.__ready || window.__error, null, { timeout: 60000 });
console.log('load ms', Date.now() - t0, 'error', await page.evaluate(() => window.__error || null));
const pace = async (label) => {
  const r = await page.evaluate(() => new Promise((res) => {
    const ts = []; let n = 0;
    const f = (t) => { ts.push(t); if (++n < 180) requestAnimationFrame(f); else {
      const d = ts.slice(1).map((v, i) => v - ts[i]).sort((a, b) => a - b);
      res({ median: d[d.length >> 1].toFixed(1), p95: d[Math.floor(d.length * 0.95)].toFixed(1), worst: d[d.length - 1].toFixed(1) });
    } };
    requestAnimationFrame(f);
  }));
  console.log('frame ms', label, JSON.stringify(r));
};
await pace('rest');
await page.screenshot({ path: `${prefix}_1_rest.png` });
const tap = async (name) => { await page.getByRole('button', { name }).tap(); };
await tap('Ollie'); await page.waitForTimeout(1050); await page.screenshot({ path: `${prefix}_2_ollie.png` });
await pace('ollie');
await tap('Kickflip'); await page.waitForTimeout(1000); await tap('Slow motion'); await page.waitForTimeout(450); await page.screenshot({ path: `${prefix}_3_kickflip_slow.png` });
console.log('rate after slow tap', await page.evaluate(() => window.__fb.motion.rate));
await tap('Slow motion');
await tap('Roll'); await page.waitForTimeout(900); await page.screenshot({ path: `${prefix}_4_roll.png` });
for (const n of ['Player', 'Close', 'Top']) {
  await page.getByRole('button', { name: /Camera/ }).tap(); await page.waitForTimeout(300);
  await page.screenshot({ path: `${prefix}_5_cam_${n.toLowerCase()}.png` });
  console.log('camera label', await page.getByRole('button', { name: /Camera/ }).textContent());
}
// drag to orbit with a real touch-style pointer
await page.mouse.move(195, 400); await page.mouse.down(); await page.mouse.move(120, 380, { steps: 8 }); await page.mouse.up();
await page.waitForTimeout(200);
console.log('camera label after drag', await page.getByRole('button', { name: /Camera/ }).textContent());
console.log('LOGS', JSON.stringify(logs));
await browser.close();
