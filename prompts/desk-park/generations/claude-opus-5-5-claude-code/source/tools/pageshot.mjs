// Screenshot any page of the build as loaded, with console errors. usage: node tools/pageshot.mjs <url> <out.png> <w> <h> [touch]     PLAIN=1: any other page, whole length
import { createRequire } from 'node:module';
const require = createRequire(process.env.PW_DIR + '/');
const { chromium } = require('playwright-core');
const [url, out, w, h, touch] = process.argv.slice(2);
const browser = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
const ctx = await browser.newContext({ viewport: { width: +w, height: +h }, deviceScaleFactor: touch ? 2 : 1, hasTouch: !!touch, isMobile: !!touch });
const page = await ctx.newPage();
const logs = [];
page.on('console', (m) => { if (m.type() === 'error') logs.push(m.text()); });
page.on('pageerror', (e) => logs.push('pageerror: ' + e.message));
page.on('response', (r) => { if (r.status() >= 400) logs.push(r.status() + ': ' + r.url()); });
await page.goto(url);
if (process.env.PLAIN) { // an ordinary page, not the game. Pictures further down only load once they are scrolled to
  await page.waitForLoadState('networkidle');
  await page.evaluate(async () => { for (const i of document.images) { i.loading = 'eager'; i.scrollIntoView(); await i.decode().catch(() => {}); } scrollTo(0, 0); });
  logs.push(...await page.evaluate(() => [...document.images].filter((i) => !i.naturalWidth).map((i) => 'picture missing: ' + i.src)));
}
else { await page.waitForFunction(() => window.__ready || window.__error, null, { timeout: 60000 }); await page.waitForTimeout(1500); }
await page.screenshot({ path: out, fullPage: !!process.env.PLAIN });
console.log('saved', out, 'errors', JSON.stringify(logs));
await browser.close();
