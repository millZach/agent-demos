// Runs whole races with no browser and prints track facts, lap times, and what went wrong to whom. usage: node tools/races.mjs [races=20] [bots=5] [your speed, 1 = perfect]
import './three-node.mjs';
const { Race, NAMES } = await import('../game/src/sim.js');
const n = +(process.argv[2] || 20), bots = +(process.argv[3] || 5), handicap = +(process.argv[4] || 1);
const r0 = new Race({ seed: 1 }), tr = r0.track;
console.log('lap length', tr.L.toFixed(0), 'samples', tr.N, 'tags', Object.entries(tr.tagS).sort((a, b) => a[1] - b[1]).map(([k, v]) => k + ':' + v.toFixed(0)).join(' '));
let flip = 0, worstTurn = 0, steep = 0, seam = 0; for (let i = 0; i < tr.N; i++) { const j = (i + 1) % tr.N; flip = Math.max(flip, tr.U[i].angleTo(tr.U[j])); seam = Math.max(seam, tr.T[i].angleTo(tr.T[j])); const f = tr.frame(i * tr.step); worstTurn = Math.max(worstTurn, Math.abs(f.kRight)); if (!tr.loop[i]) steep = Math.max(steep, Math.abs(f.t.y)); }
console.log('biggest twist between samples', (flip * 57.3).toFixed(1) + 'deg', 'biggest bend between samples', (seam * 57.3).toFixed(1) + 'deg', 'tightest flat bend radius', (1 / worstTurn).toFixed(1), 'steepest', steep.toFixed(2));
const sum = {}, laps = [], wins = NAMES.map(() => 0), places = NAMES.map(() => 0), spread = []; let stuck = 0, nan = 0; const ev = {}, dist = [], mine = { item: 0, spin: 0, hit: 0, wreck: 0 };
const t0 = performance.now();
for (let k = 1; k <= n; k++) {
  const r = new Race({ seed: k * 977, bots, handicap, autopilot: true }); const still = r.cars.map(() => 0);
  while (r.finished.length <= bots && r.clock < 300) { r.step(1 / 120); for (const e of r.events) ev[e.type + (e.why ? ':' + e.why : '')] = (ev[e.type + (e.why ? ':' + e.why : '')] || 0) + 1; r.events.length = 0; for (const c of r.cars) { if (!Number.isFinite(c.s + c.d + c.v + c.pos.x)) nan++; still[c.id] = c.mode === 'ground' && Math.abs(c.v) < 3 && r.clock > 1 ? still[c.id] + 1 / 120 : 0; if (still[c.id] > 2.5) { stuck++; still[c.id] = -1e9; console.log('STUCK race', k, c.name, 's', c.s.toFixed(0), 'v', c.v.toFixed(1)); } } }
  wins[r.finished[0]]++; for (const k in mine) mine[k] += r.cars[0].count[k]; for (const c of r.cars) if (c.done && c.laps !== r.T.laps) console.log('WRONG LAP COUNT', c.name, c.laps); dist.push(...r.cars.map((c) => r.progress(c) - tr.tagS.start)); r.cars.forEach((c) => { places[c.id] += c.place; laps.push(c.done / r.T.laps); for (const q in c.count) sum[q] = (sum[q] || 0) + c.count[q]; }); spread.push(Math.max(...r.cars.map((c) => c.done)) - Math.min(...r.cars.map((c) => c.done)));
  if (r.finished.length <= bots) console.log('UNFINISHED race', k, r.cars.map((c) => c.name + ':' + (c.laps || 0)).join(' '));
}
laps.sort((a, b) => a - b); const per = n * (bots + 1);
console.log(`${n} races in ${((performance.now() - t0) / 1000).toFixed(1)} s. average lap`, (laps.reduce((a, b) => a + b, 0) / laps.length).toFixed(1), 'best', laps[0].toFixed(1), 'worst', laps.at(-1).toFixed(1), 'first to last', (spread.reduce((a, b) => a + b, 0) / n).toFixed(1) + 's');
console.log('per car per race', Object.entries(sum).map(([k, v]) => k + ' ' + (v / per).toFixed(2)).join(', ')); console.log('you, per race:', ['item', 'spin', 'hit', 'wreck'].map((k) => `${k} ${(mine[k] / n).toFixed(1)}`).join(', ')); console.log('your average place', (places[0] / n).toFixed(1)); console.log('wins', NAMES.slice(0, bots + 1).map((x, i) => x + ' ' + wins[i]).join(', ')); console.log('events per race', Object.entries(ev).map(([k, v]) => k + ' ' + (v / n).toFixed(1)).join(', ')); console.log('laps driven at the flag, least and most', (Math.min(...dist) / tr.L).toFixed(2), (Math.max(...dist) / tr.L).toFixed(2)); console.log('stuck', stuck, 'not a number', nan);
