// Frame-by-frame trace of one aim scenario. usage: node tools/trace.mjs <url> <x> <z> <heading> <aimx> <aimz> <from-s> <to-s> [hold]
import { createRequire } from 'node:module';
const require = createRequire(process.env.PW_DIR + '/');
const { chromium } = require('playwright-core');
const [url, x, z, hd, ax, az, t0, t1, hold] = process.argv.slice(2);
const browser = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
const page = await (await browser.newContext({ viewport: { width: 844, height: 390 } })).newPage();
await page.goto(url);
await page.waitForFunction(() => window.__ready || window.__error, null, { timeout: 60000 });
const out = await page.evaluate(({ x, z, hd, ax, az, t0, t1, hold }) => {
  const fb = window.__fb, k = fb.skater; fb.state.paused = true;
  k.respawn({ x, z, heading: hd * Math.PI / 180 });
  const rows = []; const mm = (v) => (v * 1000).toFixed(1);
  for (let i = 0; i < t1 * 120; i++) {
    const n = Math.hypot(ax, az); k.input.aim = { x: ax / n, z: az / n, mag: 1 }; k.input.crouch = hold ? 1 : 0;
    fb.step(1 / 120);
    if (i / 120 >= t0 && i % 3 === 0) { const g = k._support(k.pos.x, k.pos.z, k.heading); rows.push(`${(i / 120).toFixed(2)} x=${mm(k.pos.x)} z=${mm(k.pos.z)} y=${mm(k.pos.y)} head=${(k.heading * 57.3).toFixed(0)} v=${k.speed.toFixed(2)} air=${+k.air} trick=${k.trick ? (k.trick.auto ? 'auto' : 'yes') : '-'} pts=${g.points.map(mm).join(',')} gy=${mm(g.y)} prop=${+g.propped} slip=${g.slip}`); }
  }
  return rows;
}, { x: +x, z: +z, hd: +hd, ax: +ax, az: +az, t0: +t0, t1: +t1, hold: !!hold });
console.log(out.join('\n'));
await browser.close();
