// Pictures of the game at chosen places, with the computer driving. usage: PW_DIR=<folder with node_modules/playwright-core> node tools/shots.mjs <url> <out-prefix> [WxH] [cam] [tags, comma separated]
// Steps time by hand, so the pictures are the same on a slow machine. Also prints page errors and draw counts.
import { createRequire } from 'node:module';
const { chromium } = createRequire(process.env.PW_DIR + '/')('playwright-core');
const [url, out, size = '1280x720', cam = 'A', tags = 'menu,grid,deskBoost,gapStart,gapEnd,loopBoost,loopTop,shark,crossA,cat'] = process.argv.slice(2), [w, h] = size.split('x').map(Number);
const browser = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
const page = await (await browser.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: w < 1000 ? 2 : 1, hasTouch: w < 1000, isMobile: w < 1000 })).newPage(), logs = [];
page.on('console', (m) => { if (m.type() === 'error' || m.type() === 'warning') logs.push(m.text().slice(0, 300)); }); page.on('pageerror', (e) => logs.push('PAGE ERROR ' + e.message)); page.on('response', (r) => { if (r.status() >= 400) logs.push(r.status() + ' ' + r.url()); });
await page.goto(`${url}?auto=1&seed=5&hold=1&cam=${cam}`);
try { await page.waitForFunction(() => window.__ready, null, { timeout: 30000 }); } catch { console.log('NOT READY', logs); await browser.close(); process.exit(1); }
for (const tag of tags.split(',')) {
  const info = await page.evaluate((tag) => {
    const g = window.__g, S = g.S; g.manual = true; if (tag === 'menu') { for (let i = 0; i < 260; i++) g.advance(1 / 60); g.draw(); return 'menu'; }
    if (S.mode === 'menu') g.begin(); if (tag === 'grid') { for (let i = 0; i < 70; i++) g.advance(1 / 60); g.draw(); return 'grid'; }
    const tr = S.race.track, y = S.race.cars[0], to = tr.tagS[tag]; let n = 0; do { g.advance(1 / 60); n++; } while (n < 9000 && !(Math.abs(tr.delta(y.s, to - (tag === 'shark' || tag === 'cat' ? 16 : tag === 'crossA' ? 12 : 0))) < 1.2 && y.mode !== 'wreck'));
    g.draw(); return `${tag} s ${y.s.toFixed(0)} v ${y.v.toFixed(0)} mode ${y.mode} place ${y.place} draws ${g.renderer.info.render.calls} triangles ${g.renderer.info.render.triangles}`;
  }, tag);
  await page.screenshot({ path: `${out}-${tag}.jpg`, quality: 82, type: 'jpeg' }); console.log(info);
}
console.log('problems', JSON.stringify([...new Set(logs)])); await browser.close();
