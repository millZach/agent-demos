// Does anything in the park stick up through the deck? Random play in fixed steps; every 1/60 s it looks at a 2 mm grid of points on the grip tape and compares them with the park's height there.
// Only points at least 3 mm in from the deck's edge count (IN=<mm> changes it): nearer the edge it is the deck brushing a wall it stands beside.
// Prints, for each way of riding, how much of the time something shows by more than 0.4 mm and the deepest spots with the pose. SHOT=<file.png> takes a picture of where the play stops.
// usage: node tools/pokecheck.mjs <url> [sim-seconds=200] [seeds=1,2,3]
// SKATE=<file> plays with another copy of skate.js instead, to compare two versions.
import { createRequire } from 'node:module';
const { chromium } = createRequire(process.env.PW_DIR + '/')('playwright-core');
const [url, secs = 200, seeds = '1,2,3'] = process.argv.slice(2);
const browser = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
const IN = +(process.env.IN || 3);
async function play(seed) {
  const page = await (await browser.newContext({ viewport: { width: 844, height: 390 } })).newPage();
  page.on('pageerror', (e) => console.log('pageerror: ' + e.message));
  if (process.env.SKATE) await page.route('**/src/skate.js*', (r) => r.fulfill({ path: process.env.SKATE, contentType: 'text/javascript' }));
  await page.goto(url); await page.waitForFunction(() => window.__ready || window.__error, null, { timeout: 60000 });
  const out = await page.evaluate(({ secs, seed, IN }) => {
    const fb = window.__fb, k = fb.skater, b = k.board, V = fb.THREE.Vector3; fb.state.paused = true;
    let a = seed >>> 0;
    const rnd = () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
    const r = (v, n = 3) => +v.toFixed(n), pts = [];
    for (let x = -14; x <= 14; x += 2) for (let z = -46; z <= 46; z += 2) { // the ends of the deck are round
      const past = Math.max(0, Math.abs(z) - 34); if (Math.hypot(x, past) > 14.5 - IN) continue;
      pts.push([x, z, new V(x / 1000, b.topHeight(x / 1000, z / 1000), z / 1000)]);
    }
    const by = {}, worst = [], p = new V(); let shake = 0, moved = 0, ax = 0, az = 0, vx = 0, vz = 0, turnT = -9; let t = 0, n = 0, last = -9, spell = 0; const spells = [];
    k.respawn(k.terrain.spawn);
    while (t < secs) {
      const len = 0.35 + rnd() * 1.3, hold = rnd() < 0.3, tap = rnd() < 0.2, flick = rnd() < 0.5 ? ['kickflip', 'heelflip', 'shove', 'tre'][Math.floor(rnd() * 4)] : '';
      const steer = rnd() < 0.4 ? 0 : rnd() * 2 - 1, back = rnd() < 0.1, lean = rnd() < 0.5 ? 0 : rnd() * 2 - 1;
      for (let i = 0; i < len * 120 && t < secs; i++) {
        k.input.throttle = back ? -0.6 : 1; k.input.steer = steer; k.input.lean = back ? -1 : lean; k.input.crouch = hold ? 1 : 0;
        if (i === Math.floor(len * 60) && tap) { k.input.pop = true; k.input.popPower = 0.6; if (flick) k.input.flick = flick; }
        fb.step(1 / 120); t += 1 / 120;
        if (k.aside) { const ux = k.aside.x - ax, uz = k.aside.z - az, m = Math.hypot(ux, uz); ax = k.aside.x; az = k.aside.z; if (m > 0.0004) { moved++; if (ux * vx + uz * vz < 0) { if (t - turnT < 0.1) shake++; turnT = t; } vx = ux; vz = uz; } } if (i % 2 || k.fallT > 0) continue;
        b.root.updateMatrixWorld(true);
        const spinning = k.trick && k.trick.landK === null && k.trick.flip;
        const how = spinning ? 'flipping' : k.air ? 'air' : k.rail ? 'grind ' + (k.rail.style || '') : k.manual ? 'manual' : k._support(k.pos.x, k.pos.z, k.heading).beached ? 'hung up' : 'rolling';
        let deep = 0, at = null;
        for (const [x, z, v] of pts) { p.copy(v).applyMatrix4(b.root.matrixWorld); const d = k.terrain.height(p.x, p.z) - p.y; if (d > deep) { deep = d; at = [x, z]; } }
        const s = by[how] ??= { n: 0, shows: 0, deep: 0 }; s.n++; n++;
        if (deep > 0.0004) {
          spell += 1 / 60;
          s.shows++; s.deep = Math.max(s.deep, r(deep * 1000, 1));
          if (t - last > 0.4) { worst.push({ mm: r(deep * 1000, 1), how, at, pose: '' }); last = t; }
          const w = worst[worst.length - 1]; if (w.pose === '' || deep * 1000 > w.mm) Object.assign(w, { mm: r(deep * 1000, 1), how, at, pose: `t=${r(t, 2)} x=${r(k.pos.x)} z=${r(k.pos.z)} y=${r(k.pos.y * 1000, 1)} head=${r(k.heading * 57.3, 0)} pitch=${r(k.pitchT * 57.3, 0)} roll=${r((k.rollT ?? 0) * 57.3, 0)} v=${r(k.speed, 2)} tr=${k.trick ? (k.trick.auto ? 'auto' : k.trick.flip || 'ollie') + r(k.trick.k, 2) : 0}` });
        } else if (spell) { spells.push([r(spell, 2), r(t, 1)]); spell = 0; }
      }
    }
    return { shake, moved, spells, by, worst: worst.sort((p, q) => q.mm - p.mm), n };
  }, { secs: +secs, seed, IN });
  if (process.env.SHOT) {
    console.log(await page.evaluate(() => { const fb = window.__fb, k = fb.skater, g = k._support(k.pos.x, k.pos.z, k.heading); fb.draw(); return JSON.stringify({ pos: k.pos, pitch: k.pitchT * 57.3, roll: k.rollT * 57.3, air: k.air, onTop: k.onTop, inside: k._inside(k.pos.x, k.pos.z), deep: k.deep, g }); }));
    await page.screenshot({ path: process.env.SHOT });
  }
  await page.context().close(); return { seed, ...out };
}
const all = await Promise.all(seeds.split(',').slice(0, 3).map((s) => play(+s)));
const sum = {}; let frames = 0;
for (const o of all) { frames += o.n; for (const [h, s] of Object.entries(o.by)) { const q = sum[h] ??= { n: 0, shows: 0, deep: 0 }; q.n += s.n; q.shows += s.shows; q.deep = Math.max(q.deep, s.deep); } }
for (const [h, s] of Object.entries(sum).sort((p, q) => q[1].shows - p[1].shows)) console.log(`${h.padEnd(16)} ${String(s.n).padStart(6)} looks, shows in ${s.shows} (${(100 * s.shows / s.n).toFixed(2)}%), deepest ${s.deep} mm`);
console.log(`drawn aside: moving in ${all.reduce((a, o) => a + o.moved, 0)} steps, turned back within 0.1 s ${all.reduce((a, o) => a + o.shake, 0)} times (a shake)`);
const list = all.flatMap((o) => o.worst.map((w) => ({ seed: o.seed, ...w }))).sort((p, q) => q.mm - p.mm);
console.log(`${list.length} separate times in ${frames} looks; over 1 mm: ${list.filter((w) => w.mm > 1).length}, over 2 mm: ${list.filter((w) => w.mm > 2).length}`);
const long = all.flatMap((o) => o.spells.map(([d, t]) => ({ d, t, seed: o.seed }))).sort((p, q) => q.d - p.d);
console.log('longest, in seconds:', long.slice(0, 8).map((l) => `${l.d} (seed ${l.seed} t=${l.t})`).join(', '), '| over 0.1 s:', long.filter((l) => l.d > 0.1).length);
for (const w of list.slice(0, +(process.env.TOP || 14))) console.log(`  ${w.mm} mm ${w.how} at deck x=${w.at[0]} z=${w.at[1]}  seed ${w.seed} ${w.pose}`);
await browser.close();
