// Put the board somewhere and run a snippet against it. usage: node tools/evalat.mjs <url> <x> <z> <heading-deg> "<js using k (skater), t (terrain), fb>"
import { createRequire } from 'node:module';
const require = createRequire(process.env.PW_DIR + '/');
const { chromium } = require('playwright-core');
const [url, x, z, hd, code] = process.argv.slice(2);
const browser = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
const page = await (await browser.newContext({ viewport: { width: 844, height: 390 } })).newPage();
await page.goto(url);
await page.waitForFunction(() => window.__ready || window.__error, null, { timeout: 60000 });
const out = await page.evaluate(({ x, z, hd, code }) => {
  const fb = window.__fb, k = fb.skater, t = k.terrain; fb.state.paused = true;
  k.respawn({ x, z, heading: hd * Math.PI / 180 });
  return JSON.stringify(new Function('fb', 'k', 't', code)(fb, k, t));
}, { x: +x, z: +z, hd: +hd, code });
console.log(out);
await browser.close();
