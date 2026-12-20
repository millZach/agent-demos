// Random play in fixed time steps, looking for places the board gets stuck, falls through or flies off. usage: node tools/soak.mjs <url> [sim-seconds=240] [seed=1]
// Holds to roll and steers at random. Seeds may be a list, as in 1,2,3. (tools/growth.mjs is the one that watches memory.) Prints every fall, every time it hangs over an edge for more than half a second (OVER) and every stuck spot with the pose, ready for tools/trace.mjs or evalat.mjs.
// TRACE=<from>-<to> also prints the pose ten times a second between those two moments, to see how it got there.
// SKATE=<file> plays with another copy of skate.js instead, to compare two versions.
import { createRequire } from 'node:module';
const require = createRequire(process.env.PW_DIR + '/');
const { chromium } = require('playwright-core');
const [url, secs = 240, seed = 1] = process.argv.slice(2);
const browser = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
// Fixed steps, so the seeds do not disturb each other: up to three (PAGES=<n>) play at once, each in its own page of the one browser.
const trace = (process.env.TRACE || '').split('-').map(Number);
const todo = String(seed).split(','), said = new Map();
async function play(one) {
  const lines = [];
  const page = await (await browser.newContext({ viewport: { width: 844, height: 390 } })).newPage();
  const logs = [];
  page.on('pageerror', (e) => logs.push('pageerror: ' + e.message));
  page.on('console', (m) => { if (m.type() === 'error') logs.push(m.text()); });
  if (process.env.SKATE) await page.route('**/src/skate.js*', (r) => r.fulfill({ path: process.env.SKATE, contentType: 'text/javascript' }));
  await page.goto(url);
  await page.waitForFunction(() => window.__ready || window.__error, null, { timeout: 60000 });
  const out = await page.evaluate(({ secs, seed, trace }) => {
    const fb = window.__fb, k = fb.skater; fb.state.paused = true;
    let a = seed >>> 0;
    const rnd = () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
    const drive = true;
    const r = (v, n = 3) => +v.toFixed(n);
    const pose = () => `x=${r(k.pos.x)} z=${r(k.pos.z)} y=${r(k.pos.y * 1000, 0)}mm head=${r(k.heading * 57.2958, 0)} v=${r(k.speed, 2)}${k.air ? ' air' : ''}${k.rail ? ' grind' : ''}`;
    const ev = []; const count = { segs: 0, blocked: 0, falls: 0, over: 0, bumps: 0, stuck: 0, tricks: 0, grinds: 0, bails: 0 };
    let bump0 = -9, t = 0, hang = 0, out0 = '', bump = 0, run = 0, lastLands = 0; const trail = [];
    const seen = [], say = k._event.bind(k); k._event = (type, more) => { seen.push(type); say(type, more); }; // the score empties the board's own list
    k.respawn(k.terrain.spawn);
    while (t < secs) {
      const len = 0.35 + rnd() * 1.3, ang = rnd() * Math.PI * 2, hold = rnd() < 0.3, tap = rnd() < 0.2, flick = rnd() < 0.5 ? ['kickflip', 'heelflip', 'shove', 'tre'][Math.floor(rnd() * 4)] : '';
      const steer = rnd() < 0.5 ? 0 : rnd() * 2 - 1, back = rnd() < 0.1, lean = rnd() < 0.5 ? 0 : rnd() * 2 - 1;
      const from = { x: k.pos.x, z: k.pos.z, h: k.heading }, desc = drive ? `steer ${r(steer, 2)}${back ? ' back' : ''}` : `aim ${r(Math.cos(ang), 2)},${r(Math.sin(ang), 2)}`;
      const start = pose();
      let fell = false, peak = 0;
      for (let i = 0; i < len * 120; i++) {
        if (drive) { k.input.aim = null; k.input.throttle = back ? -0.6 : 1; k.input.steer = steer; k.input.lean = back ? -1 : lean; }
        else k.input.aim = { x: Math.cos(ang), z: Math.sin(ang), mag: 1 };
        k.input.crouch = hold ? 1 : 0;
        if (i === Math.floor(len * 60) && tap) { k.input.pop = true; k.input.popPower = 0.6; if (flick) k.input.flick = flick; }
        fb.step(1 / 120); t += 1 / 120;
        peak = Math.max(peak, k.pos.y);
        // half off the edge of the park, and not in the middle of a jump
        if (i % 6 === 0) { const g = k._support(k.pos.x, k.pos.z, k.heading); if (g.out && !(k.fallT > 0) && Math.abs(k.pos.y - g.y) < 0.03) { if (!hang) out0 = `${pose()} tr=${k.trick ? k.trick.name : 0} ${desc}`; hang += 0.05; if (hang > 0.5 && hang < 0.56) { count.over++; ev.push(`OVER t=${r(t, 1)} since [${out0}] now [${pose()}]`); } } else hang = 0; }
        for (const e of seen.splice(0)) if (e === 'knock') { bump = t - bump0 < 1 ? bump + 1 : 1; bump0 = t; if (bump === 4) { count.bumps++; ev.push(`BUMPS t=${r(t, 1)} ${pose()} ${desc}`); } }
        if (t > trace[0] && t < trace[1] && i % 12 === 0) ev.push(`  ${r(t, 2)} ${pose()} pitch=${r(k.pitchT * 57.3, 0)} push=${r(k.pushT, 2)} back=${r(k.backT, 2)} beach=${r(k.beachT, 2)} tr=${k.trick ? (k.trick.auto ? 'auto' : 'asked') + r(k.trick.k, 2) : 0} | ${desc}`);
        if (k.fallT > 0 && !fell) { fell = true; count.falls++; ev.push(`FALL t=${r(t, 1)} from [${start}] ${desc}${hold ? ' hold' : ''}${tap ? ' tap' : ''} -> ${pose()}`); }
        if (!Number.isFinite(k.pos.x + k.pos.y + k.pos.z + k.heading + k.speed)) { ev.push(`NAN t=${r(t, 1)} from [${start}] ${desc}`); return { ev, count }; }
      }
      if (k.stats.lands !== lastLands) { lastLands = k.stats.lands; if (/grind|50-50|5-0|slide/.test(k.stats.last)) count.grinds++; else if (k.stats.last === 'Bail') count.bails++; else if (k.stats.last !== 'fell off') count.tricks++; }
      if (peak > 0.16) ev.push(`HIGH ${r(peak * 1000, 0)}mm t=${r(t, 1)} from [${start}] ${desc}${hold ? ' hold' : ''}${tap ? ' tap' : ''}`);
      count.segs++;
      const moved = Math.hypot(k.pos.x - from.x, k.pos.z - from.z), turned = Math.abs(Math.atan2(Math.sin(k.heading - from.h), Math.cos(k.heading - from.h)));
      if (!fell && len > 0.7 && moved < 0.012 && turned < 0.2) { count.blocked++; run++; trail.push(desc); } else { run = 0; trail.length = 0; }
      if (run === 4) { count.stuck++; ev.push(`STUCK t=${r(t, 1)} at ${pose()} after ${trail.join(' | ')}`); }
    }
    return { ev, count };
  }, { secs: +secs, seed: +one, trace });
  for (const e of out.ev) lines.push(e);
  lines.push(`seed ${one} ${JSON.stringify(out.count)} LOGS ${JSON.stringify(logs)}`);
  await page.context().close();
  said.set(one, lines);
}
const queue = [...todo];
await Promise.all(Array.from({ length: Math.min(+(process.env.PAGES || 3), todo.length) }, async () => { while (queue.length) await play(queue.shift()); }));
for (const one of todo) for (const l of said.get(one)) console.log(l);
await browser.close();
