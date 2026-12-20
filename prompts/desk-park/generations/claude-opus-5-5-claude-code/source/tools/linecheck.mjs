// Ride set lines through the park with fixed time steps and log what happens. usage: node tools/linecheck.mjs <url> <out-prefix>
import { createRequire } from 'node:module';
const require = createRequire(process.env.PW_DIR + '/');
const { chromium } = require('playwright-core');
const [url, prefix] = process.argv.slice(2);
const browser = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
const page = await (await browser.newContext({ viewport: { width: 1100, height: 508 }, deviceScaleFactor: 1 })).newPage();
const logs = [];
page.on('pageerror', (e) => logs.push('pageerror: ' + e.message));
await page.goto(url);
await page.waitForFunction(() => window.__ready || window.__error, null, { timeout: 60000 });
await page.waitForTimeout(900);
await page.evaluate(() => { for (const id of ['hint', 'play']) document.getElementById(id).style.display = 'none'; window.__fb.state.paused = true; });
// a line: start pose, then a list of [untilX or seconds, input changes]; pops fire when x passes popAt going -x
const ride = (start, secs, plan, shots = []) => page.evaluate(({ start, secs, plan, shots }) => {
  const fb = window.__fb, k = fb.skater;
  k.respawn({ x: start[0], z: start[1], heading: start[2] * Math.PI / 180 });
  fb.rider.ready = false;
  fb.rig.yaw = k.heading - Math.PI / 2; fb.rig.pos.copy(fb.board.root.position); fb.rig.y = 0; fb.rig.camY = 0.085;
  const ev = []; let last = '', done = new Set(), want = [], off = false;
  const r = (v, n = 3) => +v.toFixed(n);
  for (let i = 0; i < secs * 120; i++) {
    const t = i / 120;
    if (plan.releaseX !== undefined && k.pos.x <= plan.releaseX) off = true;
    k.input.throttle = off ? 0 : (plan.throttle ?? 1); k.input.steer = 0;
    for (const [j, p] of (plan.pops || []).entries()) if (!done.has(j) && k.pos.x <= p.x) { done.add(j); k.input.pop = true; k.input.popPower = p.power ?? 0.7; if (p.flick) k.input.flick = p.flick; }
    fb.step(1 / 120);
    const state = (k.fallT > 0 ? 'fall' : k.air ? 'air' : k.grind ? 'grind' : 'ground') + (k.speed < -0.02 ? ' back' : '');
    if (state !== last) { ev.push(`${t.toFixed(2)}s ${state} x=${r(k.pos.x)} z=${r(k.pos.z)} y=${r(k.pos.y * 1000, 1)}mm v=${r(k.speed, 2)}`); last = state; }
    for (const s of shots) if (!s.done && (s.t !== undefined ? t >= s.t : (start[2] === 270 ? k.pos.x >= s.x : k.pos.x <= s.x))) { s.done = true; want.push([s.name, i]); }
  }
  ev.push(`end x=${r(k.pos.x)} z=${r(k.pos.z)} y=${r(k.pos.y * 1000, 1)}mm v=${r(k.speed, 2)} last=${k.stats.last}`);
  return { ev, want };
}, { start, secs, plan, shots });
// the same ride again, stopping at one frame for a picture
const snap = async (start, plan, frame, name) => {
  await page.evaluate(({ start, plan, frame }) => {
    const fb = window.__fb, k = fb.skater;
    k.respawn({ x: start[0], z: start[1], heading: start[2] * Math.PI / 180 });
    fb.rider.ready = false;
    fb.rig.yaw = k.heading - Math.PI / 2; fb.rig.pos.copy(fb.board.root.position); fb.rig.y = 0; fb.rig.camY = 0.085;
    const done = new Set(); let off = false;
    for (let i = 0; i <= frame; i++) {
      if (plan.releaseX !== undefined && k.pos.x <= plan.releaseX) off = true;
    k.input.throttle = off ? 0 : (plan.throttle ?? 1); k.input.steer = 0;
      for (const [j, p] of (plan.pops || []).entries()) if (!done.has(j) && k.pos.x <= p.x) { done.add(j); k.input.pop = true; k.input.popPower = p.power ?? 0.7; if (p.flick) k.input.flick = p.flick; }
      fb.step(1 / 120);
    }
    fb.draw();
  }, { start, plan, frame });
  await page.screenshot({ path: `${prefix}_${name}.png` });
};
const LINES = {
  'no pop into the laptop': { start: [0.79, 0.15, 90], secs: 2, plan: {} },
  'main line': { start: [0.79, 0.15, 90], secs: 9, plan: { pops: [{ x: 0.49, power: 0.5 }], releaseX: -0.70 }, shots: [{ name: 'on_laptop', x: 0.27 }, { name: 'on_ramp', x: -0.15 }, { name: 'on_book', x: -0.37 }, { name: 'pipe', x: -0.72 }, { name: 'pipe_back', t: 5.0 }] },
  'kickflip onto the laptop': { start: [0.79, 0.15, 90], secs: 2.2, plan: { pops: [{ x: 0.50, power: 0.9, flick: 1 }] }, shots: [{ name: 'flip', x: 0.435 }] },
  'onto the top book': { start: [-0.03, 0.09, 90], secs: 2, plan: { pops: [{ x: -0.20, power: 0.9 }] }, shots: [{ name: 'top_book', x: -0.35 }] },
  'up the pipe, throttle held': { start: [-0.33, 0.17, 90], secs: 4, plan: {}, shots: [{ name: 'deck', t: 3.0 }] },
  'pipe to deck with a pop': { start: [-0.33, 0.17, 90], secs: 4, plan: { pops: [{ x: -0.715, power: 0.8 }] }, shots: [{ name: 'deck_air', x: -0.75 }] },
  'drop in from the deck': { start: [-0.82, 0.15, 270], secs: 3, plan: {}, shots: [{ name: 'drop_in', x: -0.74 }] },
  'wedge to rail, no pop': { start: [0.6, 0.315, 90], secs: 2.2, plan: {}, shots: [{ name: 'grind', x: 0.06 }] },
  'ollie off the rail': { start: [0.6, 0.315, 90], secs: 3.2, plan: { pops: [{ x: 0.0, power: 0.7 }] }, shots: [{ name: 'rail_ollie', x: -0.05 }] },
};
for (const [name, L] of Object.entries(LINES)) {
  const res = await ride(L.start, L.secs, L.plan, L.shots || []);
  console.log('== ' + name); for (const e of res.ev) console.log('   ' + e);
  for (const [sn, frame] of res.want) await snap(L.start, L.plan, frame, sn);
}
console.log('LOGS', JSON.stringify(logs));
await browser.close();
