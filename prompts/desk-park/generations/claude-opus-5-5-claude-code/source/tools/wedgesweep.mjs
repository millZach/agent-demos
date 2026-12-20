// Drop the board in every pose around a spot and push it four ways in turn (ahead, back, ahead steering left, ahead steering right): reports poses it can never leave,
// and poses where steering alone, held for four seconds, neither moves nor turns it. usage: node tools/wedgesweep.mjs <url> <x0>,<x1>,<z0>,<z1> [more areas...]
// Each area plays in its own page of the one browser, all at once (at most 5). STEP=0.005 is the spacing, in metres.
import { createRequire } from 'node:module';
const require = createRequire(process.env.PW_DIR + '/');
const { chromium } = require('playwright-core');
const [url, ...areas] = process.argv.slice(2), st = +(process.env.STEP || 0.005);
if (!areas.length || areas.some((a) => a.split(',').length !== 4)) { console.log('FAIL give at least one area as x0,x1,z0,z1'); process.exit(1); }
const browser = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
async function sweep(area) {
const [x0, x1, z0, z1] = area.split(',').map(Number);
const page = await (await browser.newContext({ viewport: { width: 844, height: 390 } })).newPage();
await page.goto(url);
await page.waitForFunction(() => window.__ready || window.__error, null, { timeout: 60000 });
const out = await page.evaluate(({ x0, x1, z0, z1, st }) => {
  const fb = window.__fb, k = fb.skater; fb.state.paused = true;
  const out = []; let n = 0, stuck = 0;
  const run = (secs, thr, steer) => { for (let i = 0; i < secs * 120; i++) { k.input.throttle = thr; k.input.steer = steer; k.input.lean = thr < 0 ? -1 : 0; k.input.crouch = 0; fb.step(1 / 120); } };
  let held = 0;
  const DIRS = [[1, 0], [-0.6, 0], [1, 0.9], [1, -0.9]];
  for (let x = x0; x <= x1 + 1e-6; x += st) for (let z = z0; z <= z1 + 1e-6; z += st) for (const hd of [0, 30, 60, 90, 120, 150, 180, 210, 240, 270, 300, 330]) for (const hung of [false, true]) {
    k.respawn({ x, z, heading: hd * Math.PI / 180 }); k.hung = hung; n++;
    const p0 = { x: k.pos.x, z: k.pos.z }; let far = 0;
    for (let round = 0; round < 2 && far < 0.05; round++) for (const [ax, az] of DIRS) {
      for (let i = 0; i < 1.6 * 120 && far < 0.05; i++) { run(1 / 120, ax, az); far = Math.max(far, Math.hypot(k.pos.x - p0.x, k.pos.z - p0.z)); }
    }
    if (!hung) for (const st of [0.9, -0.9]) {
      k.respawn({ x, z, heading: hd * Math.PI / 180 }); const a = { x: k.pos.x, z: k.pos.z, h: k.heading }; let did = false;
      for (let i = 0; i < 480 && !did; i++) { run(1 / 120, 1, st); did = Math.hypot(k.pos.x - a.x, k.pos.z - a.z) > 0.02 || Math.abs(k.heading - a.h) > 0.3; }
      if (!did) { held++; if (held <= 12) out.push(`HELD steer ${st} from ${x.toFixed(3)},${z.toFixed(3)},${hd} -> ${k.pos.x.toFixed(3)},${k.pos.z.toFixed(3)},${(k.heading * 57.3).toFixed(0)}`); }
    }
    if (far < 0.05) { stuck++; const g = k._support(k.pos.x, k.pos.z, k.heading); if (out.length < 16) out.push(`start ${x.toFixed(3)},${z.toFixed(3)},${hd} hung=${hung} -> x=${(k.pos.x * 1000).toFixed(0)} z=${(k.pos.z * 1000).toFixed(0)} y=${(k.pos.y * 1000).toFixed(1)} h=${(k.heading * 57.3).toFixed(0)} far=${(far * 1000).toFixed(0)}mm beached=${g.beached} hung=${k.hung} pts=${g.points.map((v) => (v * 1000).toFixed(0)).join(',')}`); }
  }
  out.push(`${n && !stuck && !held ? 'PASS' : 'FAIL'} poses ${n}, never left: ${stuck}, steering did nothing: ${held}`);
  return out;
}, { x0, x1, z0, z1, st });
await page.context().close();
return `area ${area}: ` + out.join('\n  ');
}
const queue = areas.map((a, i) => [a, i]), said = [];
await Promise.all(Array.from({ length: Math.min(5, areas.length) }, async () => { for (let q; (q = queue.shift());) said[q[1]] = await sweep(q[0]); }));
console.log(said.join('\n'));
await browser.close();
