// List every failed or non-200 request while the page loads. usage: node tools/loadcheck.mjs <url>
import { createRequire } from 'node:module';
const require = createRequire(process.env.PW_DIR + '/');
const { chromium } = require('playwright-core');
const browser = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
const page = await (await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true })).newPage();
page.on('console', (m) => { if (m.type() === 'error' || m.type() === 'warning') console.log(m.type() + ': ' + m.text().slice(0, 300)); });
page.on('pageerror', (e) => console.log('pageerror: ' + e.message));
page.on('requestfailed', (r) => console.log('failed: ' + r.url() + ' ' + r.failure()?.errorText));
page.on('response', (r) => { if (r.status() !== 200) console.log(r.status() + ': ' + r.url()); });
await page.goto(process.argv[2]);
await page.waitForFunction(() => window.__ready || window.__error, null, { timeout: 60000 }).catch(() => console.log('timeout'));
console.log('ready', await page.evaluate(() => [!!window.__ready, String(window.__error || '')]));
await browser.close();
