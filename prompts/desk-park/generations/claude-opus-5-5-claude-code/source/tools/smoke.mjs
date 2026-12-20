// Open pages, let them run a moment, report messages and take one picture each. usage: node tools/smoke.mjs <base-url> <out-prefix> <query> [query...]
import { createRequire } from 'node:module';
const { chromium } = createRequire(process.env.PW_DIR + '/')('playwright-core');
const [base, prefix, ...queries] = process.argv.slice(2);
const browser = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
const ctx = await browser.newContext({ viewport: { width: 844, height: 390 }, deviceScaleFactor: 2, hasTouch: true, isMobile: true });
await Promise.all(queries.map(async (q) => {
  const page = await ctx.newPage(), logs = [];
  page.on('console', (m) => { if (m.type() === 'error' || m.type() === 'warning') logs.push(m.text().slice(0, 500)); });
  page.on('pageerror', (e) => logs.push('pageerror: ' + e.message));
  await page.goto(`${base}?${q}`);
  await page.waitForFunction(() => window.__ready || window.__error, null, { timeout: 60000 });
  const n = await page.evaluate(() => new Promise((res) => { let i = 0; const f = () => (++i < 40 ? requestAnimationFrame(f) : res({ error: window.__error ?? null, quality: window.__fb?.post?.quality ?? null, size: window.__fb?.post ? [window.__fb.post.targets.full.width, window.__fb.post.targets.full.height] : null })); requestAnimationFrame(f); }));
  await page.screenshot({ path: `${prefix}_${q.replace(/\W+/g, '_')}.jpg`, type: 'jpeg', quality: 90 });
  console.log(q, JSON.stringify(n), 'logs', JSON.stringify(logs));
  await page.close();
}));
await browser.close();
