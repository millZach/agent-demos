// Is the menu ever drawn torn? Takes pictures of it one after another, with a tap in between as a player would. usage: node tools/seam.mjs <url> <out-prefix> [pictures=8]
import { createRequire } from 'node:module';
const { chromium } = createRequire(process.env.PW_DIR + '/')('playwright-core');
const [url, out, n = 8] = process.argv.slice(2);
const b = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
const p = await (await b.newContext({ viewport: { width: 844, height: 390 }, deviceScaleFactor: 2, hasTouch: true })).newPage();
await p.goto(url); await p.waitForFunction(() => window.__ready, null, { timeout: 60000 });
for (let i = 0; i < n; i++) { if (i === 1) await p.touchscreen.tap(412, 340); await p.waitForTimeout(i < 3 ? 250 : 900); await p.screenshot({ path: `${out}_${i}.png` }); }
await b.close(); console.log('wrote', n);
