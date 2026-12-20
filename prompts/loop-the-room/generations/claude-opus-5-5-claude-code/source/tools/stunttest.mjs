// Are the four stunts fair, and do they do what they should? No browser. usage: node tools/stunttest.mjs
// Sends one car through each stunt at every moment of its beat and in every lane, holding its line, and says how often it is hit and whether some lane was free.
import './three-node.mjs';
const { Race, TUNE } = await import('../game/src/sim.js');
let bad = 0; const check = (ok, what) => { console.log((ok ? 'PASS ' : 'FAIL ') + what); if (!ok) bad++; }, dt = 1 / 120, LANES = [-3.2, -2.4, -1.6, -0.8, 0, 0.8, 1.6, 2.4, 3.2];
const T = TUNE, beat = { vac: 2 * ((T.vac.from - T.vac.to) / T.vac.speed + T.vac.turn), ball: T.ball.beat, pail: 2 * (T.pail.rest + T.pail.tip + T.pail.pour + T.pail.hold + T.pail.back) };
const r = new Race({ bots: 0, seed: 5 }), c = r.cars[0]; r.clock = 0.01; r.phase = 'race';
/** One pass: from `back` before the place, straight down lane d. Returns why it was wrecked, or null. */
function pass(why, t0, d, v = 43, back = 30) {
  r.t = t0; r.marbles.length = 0; r.events.length = 0; r._pt = undefined; r.fell = -1; Object.assign(c, { mode: 'ground', s: T[why].at - back, d, v, psi: 0, vk: 0, fresh: 0, safe: 0, spin: 0, boost: 0, nitro: 0, item: null, lap: 1, laps: 1 });
  if (why === 'pail') { for (let k = 0; k < 420; k++) { r.t = t0 - 3.5 + k * dt; c.s = T.pail.at - back; c.mode = 'ground'; c.v = 0; r._weapons(dt); r._hazards(); } c.s = T.pail.at - back; c.v = v; c.mode = 'ground'; r.t = t0; } // the marbles already on the track when you get there
  for (let k = 0; k < 400; k++) { const want = (d - c.d) * 2.6 + r.track.frame(c.s).kRight * c.v * c.v * r.T.push; r.step(dt, { gas: 1, steer: Math.max(-1, Math.min(1, Math.asin(Math.max(-0.9, Math.min(0.9, want / Math.max(8, c.v)))) / r.T.steer)) }); if (c.mode === 'wreck') return c.why; if (r.track.delta(c.s, T[why].at) > 16) return null; }
  return 'never arrived';
}
for (const why of ['vac', 'ball', 'pail']) {
  const n = 90, hit = LANES.map(() => 0), other = new Set(); let shut = 0, open = 0;
  for (let i = 0; i < n; i++) { let free = 0; LANES.forEach((d, j) => { const w = pass(why, 100 + (i / n) * beat[why], d); if (w === why) hit[j]++; else if (w) other.add(w); else free++; }); if (!free) shut++; open += free / LANES.length; }
  console.log(`${why}: hit in each lane, left to right, % of arrivals: ${hit.map((x) => Math.round((x / n) * 100)).join(' ')}. Blind driver hit ${Math.round((1 - open / n) * 100)}%. No lane free ${Math.round((shut / n) * 100)}% of the time${other.size ? '. ALSO ' + [...other] : ''}`);
  const all = hit.reduce((a, b) => a + b, 0) / (n * LANES.length); check(all > 0.1 && all < 0.45, `${why}: dangerous, not hopeless`); check(shut / n < 0.16, `${why}: nearly always a way past without braking`); check(!other.size, `${why}: nothing else happens there`);
}
// what a hit does: off the track, then back on it, before the stunt, with a moment of grace
for (const why of ['vac', 'ball', 'pail']) {
  let t = 100, w = null; while (t < 120 && (w = pass(why, t, 0.8)) !== why) t += 0.05; let far = 0, high = 0, ticks = 0; const s0 = c.s; while (c.mode === 'wreck' && ticks++ < 400) { r.step(dt, {}); const f = r.track.frame(s0); far = Math.max(far, Math.hypot(c.pos.x - f.p.x, c.pos.z - f.p.z)); high = Math.max(high, c.pos.y - f.p.y); }
  check(w === why && far > 8 && high > 2, `${why}: a hit throws you off (${far.toFixed(0)} away, ${high.toFixed(0)} up)`); check(c.mode === 'ground' && r.track.delta(c.s, T[why].at) < -4 && c.fresh > 1.5 && Number.isFinite(c.pos.x), `${why}: back on the track ${Math.round(-r.track.delta(c.s, T[why].at))} before it after ${(ticks * dt).toFixed(1)} s`);
}
// the books: fall once, as you come to the last lap; then everyone jumps
{ const q = new Race({ bots: 5, seed: 12, autopilot: true }), g = q.track.tagS, L = q.track.L, jumps = new Set(), lands = []; let fell = 0, at = null, thud = 0, before = 0, flying = new Set();
  while (q.finished.length < 6 && q.clock < 200) { q.step(dt); for (const e of q.events) { if (e.type === 'topple') { fell++; at = q.progress(q.cars[0]) - (2 * L + g.start); } if (e.type === 'thud') thud++; } q.events.length = 0; for (const k of q.cars) { const here = k.s > 46 && k.s < 53; if (here && k.mode === 'air') { if (!thud) before++; else { jumps.add(k.id); flying.add(k.id); } } if (flying.has(k.id) && k.mode === 'ground' && k.s > 53) { flying.delete(k.id); lands.push(k.s); } } }
  check(fell === 1 && thud === 1 && at > -T.book.lead - 2 && at < 0, `books: fall once, ${Math.round(-at)} before the line of the last lap`); check(!before, 'books: no jump there on laps 1 and 2'); check(jumps.size >= 1 && lands.every((s) => s < 112), `books: ${jumps.size} cars jumped, landed at ${lands.map((s) => Math.round(s)).join(' ')}, all before the launcher at 117`);
  for (const v of [12, 25, 43, 60, 69]) { Object.assign(c, { mode: 'ground', s: 30, d: 1, v, psi: 0, vk: 0, fresh: 9, safe: 9, boost: 0, nitro: v > 45 ? 2 : 0, lap: 1, laps: 1 }); r.t = 300; r.fell = 290; r._down = 1; let top = 0, k = 0; for (; k < 600 && !(c.mode === 'ground' && c.s > 51); k++) { r.step(dt, { gas: 1 }); top = Math.max(top, c.pos.y - 30); if (c.mode === 'wreck') break; } check(c.mode === 'ground' && c.s < 112, `books: at ${v} you rise ${top.toFixed(1)} and land at ${Math.round(c.s)}`); }
}
console.log(bad ? `${bad} FAILED` : 'ALL PASS');
