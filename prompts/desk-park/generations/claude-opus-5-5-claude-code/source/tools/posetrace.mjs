// Set the board down in one pose, hold the stick, and print what it does: every change of state, and the pose ten times a second.
// usage: node tools/posetrace.mjs <url> <x> <z> <heading-deg> [throttle,steer=1,0] [more sticks...]   SECS=3
// Several sticks play side by side, each in its own page of the one browser.
import { createRequire } from 'node:module';
const { chromium } = createRequire(process.env.PW_DIR + '/')('playwright-core');
const [url, x, z, hd, ...given] = process.argv.slice(2), secs = +(process.env.SECS || 3), sticks = (given.length ? given : ['1,0']).map((t) => t.split(',').map(Number));
const browser = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
async function play([thr, steer]) {
const page = await (await browser.newContext({ viewport: { width: 844, height: 390 } })).newPage();
page.on('pageerror', (e) => console.log('pageerror: ' + e.message));
await page.goto(url); await page.waitForFunction(() => window.__ready || window.__error, null, { timeout: 60000 });
const out = (await page.evaluate(({ x, z, hd, thr, steer, secs }) => {
  const fb = window.__fb, k = fb.skater, out = [], mm = (v) => (v * 1000).toFixed(1); fb.state.paused = true;
  k.respawn({ x, z, heading: hd * Math.PI / 180 }); let was = '';
  const hit = k._airHit.bind(k); let why = ''; k._airHit = (...a) => { const r = hit(...a); if (r !== null) why = ` airHit needs ${mm(r)}`; return r; };
  for (let i = 0; i < secs * 120; i++) {
    k.input.throttle = thr; k.input.steer = steer; k.input.lean = 0; k.input.crouch = 0; why = '';
    fb.step(1 / 120); const g = k._support(k.pos.x, k.pos.z, k.heading);
    const now = `${k.air ? 'air' : k.rail ? 'RAIL' : k.free ? 'lifted' : 'ground'}${k.trick ? ' ' + (k.trick.auto ? 'auto' : 'trick') : ''}${why ? ' blocked' : ''}`;
    if (now !== was || i % 12 === 0) out.push(`${((i + 1) / 120).toFixed(3)} ${now.padEnd(16)} x=${mm(k.pos.x)} z=${mm(k.pos.z)} y=${mm(k.pos.y)} rest=${mm(g.y)} v=${k.speed.toFixed(3)} vy=${k.vy.toFixed(2)} drift=${k.drift.toFixed(3)} push=${k.pushT.toFixed(2)} back=${k.backT.toFixed(2)} stay=${k.stay.t.toFixed(2)} on=${g.onTrucks} slip=${g.slip}${why}`);
    was = now;
  }
  return out;
}, { x: +x, z: +z, hd: +hd, thr: +thr, steer: +steer, secs })).join('\n');
await page.context().close(); return `== throttle ${thr}, steer ${steer}\n${out}`;
}
for (const t of await Promise.all(sticks.slice(0, 5).map(play))) console.log(t);
await browser.close();
