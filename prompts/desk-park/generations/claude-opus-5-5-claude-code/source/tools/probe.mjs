// Sweep hand stances and print the solved finger angles. usage: node tools/probe.mjs
import { createRequire } from 'node:module';
const require = createRequire(process.env.PW_DIR + '/');
const { chromium } = require('playwright-core');
const browser = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
const page = await (await browser.newContext({ viewport: { width: 320, height: 240 } })).newPage();
await page.goto('http://127.0.0.1:8377/?mode=rest&dof=0');
await page.waitForFunction(() => window.__ready || window.__error, null, { timeout: 30000 });
const rows = await page.evaluate(() => {
  const fb = window.__fb; fb.state.paused = true;
  const out = [];
  const r = (x) => Math.round(x * 180 / Math.PI);
  let seed = 7; const rnd = (lo, hi) => { seed = (seed * 16807) % 2147483647; return lo + (hi - lo) * (seed / 2147483647); };
  for (let n = 0; n < 6000; n++) {
    const yaw = rnd(-112, -76), pitch = rnd(8, 42), roll = rnd(-12, 12), back = rnd(0.042, 0.078), height = rnd(0.045, 0.082);
    Object.assign(fb.rider.stance, { yaw, pitch, back, height, roll });
    fb.rider.ready = false; fb.rider.wristVel.set(0, 0, 0);
    fb.rider.tilt.index = 55; fb.rider.tilt.middle = 68;
    fb.rider.update(0);
    const i = fb.hand.solved.index, m = fb.hand.solved.middle;
    const bad = (s, pip, dip, tilt) => Math.max(0, -r(s.mcpFlex) - 8) * 2 + Math.max(0, r(s.mcpFlex) - 30) + Math.abs(r(s.dipFlex) - dip) + Math.abs(r(s.pipFlex) - pip) * 0.7 + Math.abs(s.a - tilt) * 0.3 + Math.abs(s.stretch) * 20000;
    out.push({ score: Math.round(bad(i, 36, 16, 55) + bad(m, 48, 18, 68)), yaw: Math.round(yaw), pitch: Math.round(pitch), roll: Math.round(roll), back: +back.toFixed(3), height: +height.toFixed(3),
      i: [i.a, r(i.mcpFlex), r(i.pipFlex), r(i.dipFlex)], m: [m.a, r(m.mcpFlex), r(m.pipFlex), r(m.dipFlex)] });
  }
  out.sort((a, b) => a.score - b.score);
  return out.slice(0, 14);
});
for (const o of rows) console.log(JSON.stringify(o));
await browser.close();
