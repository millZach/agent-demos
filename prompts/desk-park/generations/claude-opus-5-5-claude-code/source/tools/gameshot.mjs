// One picture of the game as the player sees it. usage: node tools/gameshot.mjs <url> <out.png> <w> <h> <dpr> [x z heading-deg ride-seconds]
import { createRequire } from 'node:module';
const require = createRequire(process.env.PW_DIR + '/');
const { chromium } = require('playwright-core');
const [url, out, w = 844, h = 390, dpr = 2, x, z, hd, secs = 0] = process.argv.slice(2);
const browser = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
const ctx = await browser.newContext({ viewport: { width: +w, height: +h }, deviceScaleFactor: +dpr, hasTouch: true, isMobile: true });
const page = await ctx.newPage();
const logs = [];
page.on('console', (m) => { if (m.type() === 'error') logs.push(m.text()); });
page.on('pageerror', (e) => logs.push('pageerror: ' + e.message));
await page.goto(url);
await page.waitForFunction(() => window.__ready || window.__error, null, { timeout: 60000 });
await page.waitForTimeout(1200);
if (x !== undefined) {
  await page.evaluate(({ x, z, hd, secs }) => {
    const fb = window.__fb, k = fb.skater;
    fb.state.paused = true;
    k.respawn({ x, z, heading: hd * Math.PI / 180 });
    fb.rider.ready = false;
    fb.rig.yaw = k.heading - Math.PI / 2; fb.rig.pos.copy(fb.board.root.position); fb.rig.y = 0; fb.rig.camY = 0.085;
    for (let i = 0; i < Math.max(30, secs * 120); i++) { k.input.throttle = secs > 0 ? 1 : 0; fb.step(1 / 120); }
    fb.draw();
  }, { x: +x, z: +z, hd: +hd, secs: +secs });
}
await page.screenshot({ path: out });
console.log('saved', out, 'errors', JSON.stringify(logs));
await browser.close();
