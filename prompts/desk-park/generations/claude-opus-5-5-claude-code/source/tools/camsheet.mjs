// The same spots in the park as one look (?variant=) shows them, on one sheet. usage: node tools/camsheet.mjs <base-url> <out-prefix> <variant> [extra-query]
import { createRequire } from 'node:module';
const require = createRequire(process.env.PW_DIR + '/');
const { chromium } = require('playwright-core');
const [base, prefix, variant = 'A', extra = ''] = process.argv.slice(2);
const SPOTS = [
  ['start', 0.55, 0.21, 90, 0], ['stair top', 0.10, 0.22, 90, 0], ['flat rail lane', 0.72, 0.375, 90, 0.4],
  ['left pipe', -0.60, 0.16, 90, 0.5], ['back lane', 0.72, -0.07, 90, 0.3], ['toward the camera', -0.15, 0.20, 180, 0.4],
];
const browser = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
const ctx = await browser.newContext({ viewport: { width: 844, height: 390 }, deviceScaleFactor: 1.5, hasTouch: true, isMobile: true });
const page = await ctx.newPage();
const logs = [];
page.on('console', (m) => { if (m.type() === 'error') logs.push(m.text()); });
page.on('pageerror', (e) => logs.push('pageerror: ' + e.message));
await page.goto(`${base}?variant=${variant}${extra ? '&' + extra : ''}`);
await page.waitForFunction(() => window.__ready || window.__error, null, { timeout: 60000 });
await page.waitForTimeout(1200);
let n = 0;
for (const [name, x, z, hd, secs] of SPOTS) {
  await page.evaluate(({ x, z, hd, secs }) => {
    const fb = window.__fb, k = fb.skater;
    fb.state.paused = true;
    k.respawn({ x, z, heading: hd * Math.PI / 180 });
    fb.rider.ready = false;
    fb.rig.snap();
    const total = Math.round((0.6 + secs) * 120);
    for (let i = 0; i < total; i++) {
      const go = i > 72;
      k.input.throttle = go ? 1 : 0; k.input.steer = 0;
      fb.step(1 / 120);
    }
    fb.draw();
  }, { x, z, hd, secs });
  await page.screenshot({ path: `${prefix}_${++n}.png` });
  console.log(n, name);
}
console.log('errors', JSON.stringify(logs));
await browser.close();
