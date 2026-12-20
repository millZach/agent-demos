// A minute of play without stopping, as fast as it will draw: does anything grow? usage: node tools/growth.mjs <base-url> <variant> [seconds of play] [extra-query]
import { createRequire } from 'node:module';
const { chromium } = createRequire(process.env.PW_DIR + '/')('playwright-core');
const [base, v, secs = '60', extra = ''] = process.argv.slice(2);
const browser = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
const ctx = await browser.newContext({ viewport: { width: 844, height: 390 }, deviceScaleFactor: 2, hasTouch: true, isMobile: true });
const page = await ctx.newPage(), logs = [];
page.on('console', (m) => { if (m.type() === 'error' || m.type() === 'warning') logs.push(m.text().slice(0, 500)); });
page.on('pageerror', (e) => logs.push('pageerror: ' + e.message));
await page.goto(`${base}?variant=${v}${extra ? '&' + extra : ''}`);
await page.waitForFunction(() => window.__ready || window.__error, null, { timeout: 60000 });
await page.evaluate(() => {
  const fb = window.__fb, k = fb.skater, R = fb.renderer; fb.state.paused = true; R.info.autoReset = false;
  let s = 7; const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647;
  const seen = {}; const on = fb.fx.on; fb.fx.on = (e) => { seen[e.type] = (seen[e.type] ?? 0) + 1; on(e); };
  let n = 0, steer = 0, calls = 0, most = 0, frames = 0;
  window.__play = async (seconds) => {
    most = 0; calls = 0; frames = 0;
    for (let f = 0; f < seconds * 60; f++) {
      if (n % 70 === 0) { steer = rnd() < 0.45 ? 0 : rnd() * 2 - 1; k.input.flick = ''; k.input.pop = true; k.input.popPower = 0.5 + rnd() * 0.5; if (rnd() < 0.4) k.input.flick = ['kickflip', 'heelflip', 'shove', 'tre'][rnd() * 4 | 0]; }
      if (n % 1200 === 1199) { const at = [[0.55, 0.21, 90], [0.16, 0.30, 90], [-0.12, 0.375, 90], [0.52, 0.34, 0]][(n / 1200 | 0) % 4]; k.respawn({ x: at[0], z: at[1], heading: at[2] * Math.PI / 180 }); fb.rig.snap(); }
      k.input.throttle = 1; k.input.steer = steer; n++;
      fb.step(1 / 120); fb.step(1 / 120); R.info.reset(); fb.draw(); const c = R.info.render.calls; calls += c; most = Math.max(most, c); frames++;
      if (f % 30 === 29) await new Promise((r) => setTimeout(r));
    }
    return { draws: +(calls / frames).toFixed(1), most, geometries: R.info.memory.geometries, textures: R.info.memory.textures, programs: R.info.programs.length, sceneChildren: fb.scene.children.length, seen: { ...seen } };
  };
});
const cdp = await ctx.newCDPSession(page);
const heap = async () => { await cdp.send('HeapProfiler.collectGarbage'); return +((await cdp.send('Runtime.getHeapUsage')).usedSize / 1e6).toFixed(2); };
await page.evaluate(() => window.__play(5)); // let everything be used once
const parts = 4; console.log(v, 'start heap MB', await heap());
for (let i = 0; i < parts; i++) { const r = await page.evaluate((t) => window.__play(t), secs / parts); console.log(v, `${((i + 1) * secs / parts).toFixed(0)} s`, 'heap MB', await heap(), JSON.stringify(r)); }
console.log(v, 'logs', JSON.stringify(logs));
await browser.close();
