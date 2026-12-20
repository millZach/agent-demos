// The board set down across a rail at several angles, top row without the part of skate.js that keeps the deck out of things, bottom row with it.
// Prints how far the rail shows through the deck. usage: node tools/railcross.mjs <url> <out.jpg> [rail-index=2]
import { createRequire } from 'node:module';
import { mkdtemp, rm } from 'node:fs/promises';
import { execFileSync } from 'node:child_process';
import os from 'node:os'; import path from 'node:path';
const { chromium } = createRequire(process.env.PW_DIR + '/')('playwright-core');
const [url, out, rail = 2] = process.argv.slice(2);
const browser = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
const page = await (await browser.newContext({ viewport: { width: 844, height: 390 } })).newPage();
page.on('pageerror', (e) => console.log('pageerror: ' + e.message));
await page.goto(url); await page.waitForFunction(() => window.__ready || window.__error, null, { timeout: 60000 }); await page.waitForTimeout(600);
await page.addStyleTag({ content: '#hint,#hud,#open-menu,.zone{display:none!important}' });
const dir = await mkdtemp(path.join(os.tmpdir(), 'rail-')); let n = 0;
for (const on of [false, true]) for (const [u, turn, off] of [[0.02, 35, 0.02], [0.02, 70, -0.03], [0.5, 50, 0.034], [0.98, -40, 0]]) {
  const mm = await page.evaluate(({ on, u, turn, off, rail }) => {
    const fb = window.__fb, k = fb.skater, r = k.terrain.rails[rail], V = fb.THREE.Vector3; fb.state.paused = true;
    if (on) delete k._keepClear; else k._keepClear = () => {};
    const x = r.a[0] + (r.b[0] - r.a[0]) * u, z = r.a[1] + (r.b[1] - r.a[1]) * u, h = Math.atan2(-(r.b[0] - r.a[0]), -(r.b[1] - r.a[1])) + turn * Math.PI / 180;
    k.respawn({ x: x - Math.sin(h) * off, z: z - Math.cos(h) * off, heading: h }); fb.rider.ready = false; fb.rig.snap();
    k.input.throttle = k.input.steer = k.input.lean = k.input.crouch = 0;
    for (let i = 0; i < 60; i++) fb.step(1 / 120);
    fb.draw(); let deep = 0; const p = new V();
    for (let a = -12; a <= 12; a += 2) for (let b = -44; b <= 44; b += 2) { if (Math.hypot(a, Math.max(0, Math.abs(b) - 34)) > 12) continue; p.set(a / 1000, k.board.topHeight(a / 1000, b / 1000), b / 1000).applyMatrix4(k.board.root.matrixWorld); deep = Math.max(deep, k.terrain.height(p.x, p.z) - p.y); }
    return +(deep * 1000).toFixed(1);
  }, { on, u, turn, off, rail: +rail });
  console.log(on ? 'with   ' : 'without', `at ${u} turned ${turn}: shows ${mm} mm`);
  await page.screenshot({ path: path.join(dir, `f${String(n++).padStart(2, '0')}.png`) });
}
await browser.close();
execFileSync('ffmpeg', ['-y', '-v', 'error', '-i', path.join(dir, 'f%02d.png'), '-vf', 'crop=520:300:162:80,tile=4x2', '-frames:v', '1', '-q:v', '3', out]);
await rm(dir, { recursive: true }); console.log('wrote', out);
