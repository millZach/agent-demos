// How hard is it to stay on a rail? Plays every rail many times, landing a little off and crooked, with made-up players: one who only holds the thumb forward, a beginner and a decent player
// (both see the lean late, push roughly and not always the right amount). Prints how long a grind lasts and how often each falls off, by length of rail. Fixed steps, nothing drawn.
// SET='{"TIP":1.4}' cannot reach the constants: edit skate.js and run again, or SKATE=<file> for another copy. usage: node tools/balance.mjs <url> [tries per rail and way=12]
import { createRequire } from 'node:module';
const { chromium } = createRequire(process.env.PW_DIR + '/')('playwright-core');
const [url, tries = 12] = process.argv.slice(2);
const b = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
const p = await b.newPage({ viewport: { width: 844, height: 390 } }); p.on('pageerror', (e) => console.log('pageerror', e.message));
if (process.env.SKATE) await p.route('**/src/skate.js*', (r) => r.fulfill({ path: process.env.SKATE, contentType: 'text/javascript' }));
await p.goto(url); await p.waitForFunction(() => window.__ready || window.__error, null, { timeout: 60000 });
const rows = await p.evaluate((tries) => {
  const fb = window.__fb, k = fb.skater; fb.state.paused = true;
  let a = 11; const rnd = () => { a |= 0; a = a + 0x6D2B79F5 | 0; let q = Math.imul(a ^ a >>> 15, 1 | a); q = q + Math.imul(q ^ q >>> 7, 61 | q) ^ q; return ((q ^ q >>> 14) >>> 0) / 4294967296; };
  const players = { nothing: null, beginner: { late: 0.34, gain: 1.6, rough: 0.35, dead: 0.3 }, decent: { late: 0.22, gain: 1.5, rough: 0.15, dead: 0.12 } };
  const rows = [];
  k.terrain.rails.forEach((r, n) => {
    const len = Math.hypot(r.b[0] - r.a[0], r.b[1] - r.a[1]);
    for (const way of [1, -1]) for (const style of ['fifty', 'board', 'five0']) for (const [who, pl] of Object.entries(players)) for (let i = 0; i < tries; i++) {
      const ux = (r.b[0] - r.a[0]) / len * way, uz = (r.b[1] - r.a[1]) / len * way, s = way > 0 ? r.a : r.b, y = way > 0 ? r.ya : r.yb, side = (rnd() - 0.5) * 0.024;
      k.respawn({ x: s[0] + ux * 0.02 - uz * side, z: s[1] + uz * 0.02 + ux * side, heading: Math.atan2(-ux, -uz) + (rnd() - 0.5) * 0.5 });
      k.pos.y = y; k.speed = 0.38 + rnd() * 0.12; k.stats.lands = Math.floor(rnd() * 500); k.trick = null;
      const I = k.input; Object.assign(I, { throttle: 1, steer: style === 'board' ? 1 : 0, lean: style === 'five0' ? -0.7 : 0, crouch: 0 });
      const near = k._railNear(0.03, 0.7); if (!near) continue;
      k._lockRail(near, I); const seen = []; let t = 0, push = 0, next = 0, fell = false, worst = 0; k.events.length = 0;
      while (k.rail && t < 6) {
        const R = k.rail; seen.push([R.bal, R.balV]); worst = Math.max(worst, Math.abs(R.bal));
        if (pl) { if (t > next) { next = t + 0.08; const q = seen[Math.max(0, seen.length - 1 - Math.round(pl.late * 120))], v = q[0] + q[1] * 0.12; push = Math.abs(v) < pl.dead ? 0 : Math.max(-1, Math.min(1, -v * pl.gain * (1 + (rnd() - 0.5) * 2 * pl.rough))); } I.steer = t < pl.late ? (style === 'board' ? 1 : 0) : -push; }
        else if (style === 'board' && t > 0.3) I.steer = 0;
        const was = k._event; fb.step(1 / 120); t += 1 / 120;
        if (k.slip) { fell = true; break; }
      }
      rows.push({ len, who, style, t, fell, worst });
    }
  });
  return rows;
}, +tries);
const groups = [[0, 0.22], [0.22, 0.3], [0.3, 0.42], [0.42, 0.55], [0.55, 9]];
for (const [lo, hi] of groups) {
  const g = rows.filter((r) => r.len >= lo && r.len < hi); if (!g.length) continue;
  const done = g.filter((r) => !r.fell), mean = (q) => q.reduce((s, r) => s + r.t, 0) / (q.length || 1);
  console.log(`rails ${(lo * 100).toFixed(0)}-${Math.min(hi * 100, 99).toFixed(0)} cm: a whole grind lasts ${mean(done).toFixed(2)} s | falls off: ` + ['nothing', 'beginner', 'decent'].map((w) => { const q = g.filter((r) => r.who === w); return `${w} ${(100 * q.filter((r) => r.fell).length / q.length).toFixed(0)}%`; }).join(', ') + `  (${g.length} grinds)`);
}
for (const s of ['fifty', 'five0', 'board']) console.log(s, ['nothing', 'beginner', 'decent'].map((w) => { const q = rows.filter((r) => r.who === w && r.style === s); return `${w} ${(100 * q.filter((r) => r.fell).length / q.length).toFixed(0)}%`; }).join(', '));
await b.close();
