// Every camera of the replay films, wide and upright, over the combos of minutes of random play: is it ever inside something, does it lose the board, does it jolt inside a shot? No pictures, only numbers.
// usage: node tools/filmcheck.mjs <url> [seconds of play=600] [seeds=1,2,3]
import { createRequire } from 'node:module';
const { chromium } = createRequire(process.env.PW_DIR + '/')('playwright-core');
const [url, secs = '600', seeds = '1,2,3'] = process.argv.slice(2);
const b = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] }), logs = []; const all = [];
await Promise.all(seeds.split(',').map(async (seed) => {
  const p = await (await b.newContext({ viewport: { width: 320, height: 180 } })).newPage(); p.on('pageerror', (e) => logs.push(e.message));
  await p.goto(url + '?variant=A'); await p.waitForFunction(() => window.__ready || window.__error, null, { timeout: 90000 });
  all.push(...await p.evaluate(async ({ secs, seed }) => {
    const { Edit } = await import('./src/edit.js'), fb = __fb, k = fb.skater, I = k.input, T = k.terrain; fb.state.paused = true; k.steady = true;
    let s = seed * 7919; const rnd = () => ((s = (s * 48271) % 2147483647) / 2147483647), tapes = [], add = fb.shelf.add.bind(fb.shelf); fb.shelf.add = (t) => { if (t) tapes.push(t); add(t); };
    let until = 0, st = 0, hold = 0;
    for (let t = 0; t < secs; t += 1 / 120) {
      if (t > until) { until = t + 0.4 + rnd() * 1.4; st = rnd() < 0.45 ? 0 : (rnd() * 2 - 1) * 0.8; hold = rnd() < 0.7 ? 1 : 0; if (rnd() < 0.5) { I.pop = true; I.popPower = 0.5 + rnd() / 2; I.flick = ['', 'kickflip', 'heelflip', 'shove', 'tre'][Math.floor(rnd() * 5)]; } }
      Object.assign(I, { throttle: 1, steer: st, lean: 0, crouch: hold }); k.update(1 / 120); fb.rider.update(1 / 120);
      for (const e of k.events.splice(0)) { fb.tape.on(e); fb.score.on(e); } fb.tape.take(1 / 120); fb.score.update(1 / 120);
    }
    const cam = fb.camera, out = [], v = cam.position.clone();
    for (const tape of tapes) for (const aspect of [16 / 9, 9 / 16]) {
      const E = new Edit(tape, T, aspect), r = { seed, n: tapes.indexOf(tape), up: aspect < 1, film: E.secs, shots: E.shots.length, inside: 0, hidden: 0, out: 0, jolt: 0, frames: 0, bad: '' }; let was = null, shot = -1;
      for (let f = 0; f < E.secs; f += 1 / 30) {
        const t = E.tapeAt(f), q = tape.at(t), i = E.aim(cam, t, f); cam.updateMatrixWorld(); const c = cam.position, g = T.height(c.x, c.z); r.frames++; let why = '';
        if (g > -0.5 && c.y < g + 0.004) { r.inside++; why = 'inside'; }
        let seen = 0; for (const a of [-0.035, 0, 0.035]) { const bx = q.x - Math.sin(q.heading) * a, bz = q.z - Math.cos(q.heading) * a, by = Math.max(q.y + 0.016, 0); let clear = true; for (let n = 1; n < 24 && clear; n++) { const u = n / 24; if (T.height(bx + (c.x - bx) * u, bz + (c.z - bz) * u) > by + (c.y - by) * u + 0.002) clear = false; } if (clear) seen++; }
        if (seen < 2) { r.hidden++; why ||= 'hidden'; }
        v.set(q.x, q.y + 0.015, q.z).project(cam); if (Math.abs(v.x) > 0.85 || Math.abs(v.y) > 0.85) { r.out++; why ||= 'out'; }
        if (was && shot === i) { const d = Math.hypot(c.x - was[0], c.y - was[1], c.z - was[2]); if (d > 0.055) { r.jolt++; why ||= 'jolt ' + (d * 100).toFixed(1) + ' cm'; } }
        if (why && !r.bad) r.bad = `${why} at ${f.toFixed(1)}s, ${E.shots[i].angle}, board ${q.x.toFixed(2)},${q.z.toFixed(2)}`; was = [c.x, c.y, c.z]; shot = i;
      }
      r.angles = E.shots.map((z) => z.angle); out.push(r);
    }
    return out;
  }, { secs: +secs, seed: +seed }));
}));
const n = (f) => all.reduce((s, r) => s + f(r), 0), pc = (x) => (100 * x / n((r) => r.frames)).toFixed(2) + '%', used = {}; for (const r of all) for (const a of r.angles) used[a] = (used[a] ?? 0) + 1;
console.log(`${all.length} films of ${all.length / 2} combos, ${Math.min(...all.map((r) => r.film)).toFixed(1)} to ${Math.max(...all.map((r) => r.film)).toFixed(1)} s. inside ${pc(n((r) => r.inside))}, board hidden ${pc(n((r) => r.hidden))}, out of the picture ${pc(n((r) => r.out))}, jolts ${n((r) => r.jolt)}`);
console.log('angles used', JSON.stringify(used));
for (const r of all.filter((r) => r.bad).sort((a, b) => (b.inside * 3 + b.hidden + b.out + b.jolt) / b.frames - (a.inside * 3 + a.hidden + a.out + a.jolt) / a.frames).slice(0, 14)) console.log(`  seed ${r.seed} combo ${r.n}${r.up ? ' upright' : ''}: inside ${r.inside} hidden ${r.hidden} out ${r.out} jolt ${r.jolt} of ${r.frames}; first ${r.bad}`);
await b.close(); console.log('LOGS', JSON.stringify(logs));
