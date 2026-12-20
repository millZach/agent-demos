// Views camsheet.mjs does not have, without the buttons, and what each look costs. usage: node tools/artcheck.mjs <base-url> <out-prefix> [ABC]
import { createRequire } from 'node:module';
const require = createRequire(process.env.PW_DIR + '/');
const { chromium } = require('playwright-core');
const [base, prefix, looks = 'ABC'] = process.argv.slice(2);
// name, x, z, heading (90 rides to the window, 270 back, 0 to the wall), seconds of riding
const SPOTS = [
  ['riding back', -0.25, 0.21, 270, 0.3], ['back lane, back', -0.70, -0.07, 270, 0.4], ['to the wall', 0.46, 0.33, 0, 0.3],
  ['across', 0.62, 0.36, 50, 0.3], ['right pipe', 0.55, 0.16, 270, 0.5], ['from the left pipe', -0.62, 0.30, 300, 0.3],
];
const browser = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
for (const look of looks) {
  const ctx = await browser.newContext({ viewport: { width: 844, height: 390 }, deviceScaleFactor: 1.5, hasTouch: true, isMobile: true });
  const page = await ctx.newPage();
  const logs = [], files = [];
  page.on('console', (m) => { if (m.type() === 'error' || m.type() === 'warning') logs.push(m.text()); });
  page.on('pageerror', (e) => logs.push('pageerror: ' + e.message));
  page.on('requestfinished', async (r) => { try { files.push([new URL(r.url()).pathname, (await r.sizes()).responseBodySize]); } catch { /* page closed */ } });
  await page.goto(`${base}?variant=${look}`);
  await page.waitForFunction(() => window.__ready || window.__error, null, { timeout: 60000 });
  await page.addStyleTag({ content: 'body > *:not(canvas) { opacity: 0 !important; transition: none !important; }' });
  const go = (s) => page.evaluate(([, x, z, hd, secs]) => {
    const fb = window.__fb, k = fb.skater;
    fb.state.paused = true;
    k.respawn({ x, z, heading: hd * Math.PI / 180 });
    fb.rider.ready = false; fb.rig.snap();
    for (let i = 0, n = Math.round((0.6 + secs) * 120); i < n; i++) { k.input.throttle = i > 72 ? 1 : 0; k.input.steer = 0; fb.step(1 / 120); }
    fb.draw();
    const r = fb.renderer.info;
    r.autoReset = false; r.reset(); fb.draw();
    const all = { calls: r.render.calls, triangles: r.render.triangles };
    r.reset(); fb.renderer.shadowMap.enabled = true; r.autoReset = true;
    let scene = 0, meshes = 0;
    fb.scene.traverseVisible((o) => { if (o.isMesh) { meshes++; const g = o.geometry; scene += (g.index ? g.index.count : g.attributes.position.count) / 3 * (g.instanceCount > 0 && isFinite(g.instanceCount) ? g.instanceCount : 1); } });
    return { ...all, meshes, sceneTriangles: Math.round(scene), textures: r.memory.textures };
  }, s);
  let cost, n = 0;
  for (const s of SPOTS) { cost = await go(s); await page.screenshot({ path: `${prefix}${look}_${++n}.png` }); }
  await page.setViewportSize({ width: 390, height: 844 });
  await page.waitForTimeout(300);
  await go(['start', 0.55, 0.21, 90, 0]);
  await page.screenshot({ path: `${prefix}${look}_upright.png` });
  const sum = (f) => (files.filter(([p]) => f(p)).reduce((a, [, b]) => a + b, 0) / 1e6).toFixed(2) + ' MB';
  const mine = (p) => /\/park|tex\/park_/.test(p);
  console.log(look, JSON.stringify(cost), '| park files', sum(mine), '| everything', sum(() => true), '| desk_* not used by the park', sum((p) => /tex\/desk_/.test(p)));
  console.log('  other looks loaded:', files.filter(([p]) => /park_[ABC]/.test(p) && !p.includes('park_' + look)).length, 'old files:', files.filter(([p]) => /park\.glb|park_night/.test(p)).length, 'messages', JSON.stringify(logs));
  await ctx.close();
}
await browser.close();
