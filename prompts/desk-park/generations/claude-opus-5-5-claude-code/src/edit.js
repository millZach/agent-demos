// Cuts a recorded combo (see replay.js) into a film: where it slows down, which angle films which part, and how the camera moves in each.
import * as THREE from 'three';

const RATE = 60; // camera positions a second of the recording
const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));
const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
const drift = (t, a) => Math.sin(t * 1.13 + a) * 0.5 + Math.sin(t * 2.37 + a * 2.3) * 0.32 + Math.sin(t * 5.9 + a * 3.7) * 0.18;

/**
 * Where a camera stands. az: degrees round from straight ahead of the nose, negative on the board's right, where nothing hides it: the arm comes from its left. dist, up: metres from the board and above what it rides on.
 * look: height it looks at above the same. wide: how many metres it sees across at the board. orbit: degrees it goes round during a shot. push: part of the distance it closes in.
 * rise: how much of each jump it goes up with.
 */
export const ANGLES = {
  front: { name: 'Head on', az: -14, dist: 0.21, up: 0.014, look: 0.034, wide: 0.27, orbit: 10, push: 0.1, rise: 0.25 },
  low: { name: 'Low', az: -44, dist: 0.2, up: 0.012, look: 0.03, wide: 0.27, orbit: 16, push: 0.1, rise: 0.25 },
  fingers: { name: 'Fingers', az: -62, dist: 0.18, up: 0.075, look: 0.028, wide: 0.225, orbit: 14, push: 0.12, rise: 0.8 },
  side: { name: 'Side', az: -92, dist: 0.34, up: 0.03, look: 0.034, wide: 0.27, orbit: 10, push: 0, rise: 0.35 },
  behind: { name: 'Behind', az: -152, dist: 0.28, up: 0.055, look: 0.034, wide: 0.34, orbit: 14, push: 0.15, rise: 0.3 },
  above: { name: 'Above', az: -150, dist: 0.1, up: 0.36, look: 0.01, wide: 0.3, orbit: 20, push: 0.1, rise: 0.2 },
  tripod: { name: 'Tripod', wide: 0.42, up: 0.035, look: 0.034, rise: 0 },
};

/**
 * How it is cut. slow: speeds for each kind of thing the board does. before: seconds a shot starts ahead of its trick. least: shortest shot, seconds of film.
 * split: a longer grind than this gets a second angle. prefer: angles for each kind, best first.
 */
const SLOW = { flip: 0.36, jump: 0.8, gap: 0.45, grind: 0.55 }, BEFORE = 0.22, LEAST = 0.8, SPLIT = 1.1;
const PREFER = { roll: ['behind', 'low'], flip: ['low', 'fingers', 'tripod'], jump: ['tripod', 'side', 'low'], gap: ['tripod', 'side'], grind: ['low', 'behind', 'front', 'side', 'tripod'], manual: ['side', 'low', 'tripod'] };

/** Evened out over time, both ways: a replay knows what comes next. */
function smooth(list, secs) {
  const s = secs * RATE, r = Math.ceil(s * 2.5), k = [], out = new Float64Array(list.length), n = list.length - 1;
  let sum = 0; for (let i = -r; i <= r; i++) { const w = Math.exp(-0.5 * (i / s) ** 2); k.push(w); sum += w; }
  for (let i = 0; i <= n; i++) { let v = 0; for (let j = -r; j <= r; j++) v += list[clamp(i + j, 0, n)] * k[j + r]; out[i] = v / sum; }
  return out;
}
const most = (list, r) => list.map((_, i) => { let m = -1e9; for (let j = Math.max(0, i - r); j <= Math.min(list.length - 1, i + r); j++) m = Math.max(m, list[j]); return m; });
const at = (list, f) => { const i = clamp(Math.floor(f), 0, list.length - 1), j = Math.min(i + 1, list.length - 1); return list[i] + (list[j] - list[i]) * clamp(f - i, 0, 1); };

/** What the board did, one thing after another: [{ kind, a, b }]. */
function beats(tape) {
  const list = []; let on = null;
  const open = (kind, t) => { if (on) on.b = t; list.push(on = { kind, a: t, b: tape.secs }); }, shut = (t) => { if (on) { on.b = t; on = null; } };
  for (const { t, e } of tape.events) {
    if (e.type === 'pop') open(e.flip ? 'flip' : 'jump', t);
    else if (e.type === 'land') { if (on && (on.kind === 'flip' || on.kind === 'jump')) shut(t); }
    else if (e.type === 'trick') { const last = list.at(-1); if (last && e.key !== 'ollie' && last.kind === 'jump') last.kind = 'flip'; } // the flip was added in the air
    else if (e.type === 'gap') { const last = list.findLast((q) => q.kind === 'jump' || q.kind === 'flip'); if (last?.kind === 'jump') last.kind = 'gap'; }
    else if (e.type === 'grind') { if (on?.kind !== 'grind') open('grind', t); }
    else if (e.type === 'manual') open('manual', t);
    else if (e.type === 'grindEnd' || e.type === 'manualEnd') { if (on && (on.kind === 'grind' || on.kind === 'manual')) shut(t); }
  }
  return list;
}

export class Edit {
  /** lens: { near, wide } how much closer and wider this look's lens likes to be. aspect: of the picture. kept: angles the player has put in, by shot. */
  constructor(tape, terrain, aspect, lens = {}, kept = {}) {
    this.tape = tape; this.terrain = terrain; this.aspect = aspect; this.lens = { near: 1, wide: 1, ...lens }; this.kept = { ...kept };
    const n = this.n = Math.ceil(tape.secs * RATE) + 1, P = this.raw = { x: [], y: [], z: [], v: [], h: [] };
    for (let i = 0; i < n; i++) { const r = tape.at(i / RATE); P.x.push(r.x); P.y.push(r.y); P.z.push(r.z); P.v.push(r.view); P.h.push(r.heading); }
    this.path = { x: smooth(P.x, 0.09), z: smooth(P.z, 0.09), v: smooth(P.v, 0.16), h: smooth(P.h, 0.28), hop: smooth(P.y.map((y, i) => Math.max(0, y - P.v[i])), 0.07) };
    this._time(); this._cut(); this._shoot();
  }

  /** Slow motion: how long the film is, and which moment of the recording each moment of it shows. */
  _time() {
    const { n, tape } = this, speed = new Array(n).fill(1);
    this.beats = beats(tape);
    for (const q of this.beats) {
      const s = SLOW[q.kind] ?? 1, b = q.kind === 'grind' ? Math.min(q.b, q.a + 0.28) : q.kind === 'manual' ? q.a : q.b + 0.05;
      for (let i = Math.max(0, Math.floor((q.a - 0.03) * RATE)); i <= Math.min(n - 1, b * RATE); i++) speed[i] = Math.min(speed[i], s);
    }
    this.speed = smooth(speed.map(Math.log), 0.05).map(Math.exp);
    this.film = new Float64Array(n);
    for (let i = 1; i < n; i++) this.film[i] = this.film[i - 1] + 2 / (this.speed[i - 1] + this.speed[i]) / RATE;
    this.secs = this.film[n - 1];
  }
  /** Film time of a moment of the recording, and back. */
  filmAt(t) { return at(this.film, t * RATE); }
  tapeAt(s) {
    let lo = 0, hi = this.n - 1; while (hi - lo > 1) { const m = (lo + hi) >> 1; if (this.film[m] <= s) lo = m; else hi = m; }
    return (lo + clamp((s - this.film[lo]) / Math.max(1e-9, this.film[hi] - this.film[lo]), 0, 1)) / RATE;
  }
  speedAt(t) { return at(this.speed, t * RATE); }

  /** Where one shot ends and the next begins. */
  _cut() {
    const { tape } = this, cuts = [{ t: 0, kind: 'roll' }];
    const long = (a, b) => this.filmAt(b) - this.filmAt(a);
    for (const q of this.beats) {
      const t = Math.max(0, q.a - BEFORE * Math.sqrt(this.speedAt(q.a))), last = cuts.at(-1);
      if (long(last.t, t) < LEAST) { if (last.kind === 'roll' || (q.kind === 'flip' && last.kind !== 'flip')) last.kind = q.kind; } else cuts.push({ t, kind: q.kind });
      if ((q.kind === 'grind' || q.kind === 'manual') && q.b - q.a > SPLIT && long(cuts.at(-1).t, (q.a + q.b) / 2) > LEAST) cuts.push({ t: (q.a + q.b) / 2, kind: q.kind });
    }
    while (cuts.length > 1 && long(cuts.at(-1).t, tape.secs) < LEAST * 0.8) cuts.pop();
    this.shots = cuts.map((c, i) => ({ a: c.t, b: cuts[i + 1]?.t ?? tape.secs, kind: c.kind }));
  }

  /** An angle for every shot: the first that sees the board all the way and is not the one before it. */
  _shoot() {
    let before = null;
    this.shots.forEach((shot, i) => {
      const want = PREFER[shot.kind] ?? PREFER.roll, rest = Object.keys(ANGLES).filter((k) => !want.includes(k));
      const pick = (keys) => keys.map((k, n) => ({ k, cost: this._cost(k, shot) + n * 0.12 + (k === before ? 0.7 : 0) })).sort((a, b) => a.cost - b.cost)[0];
      let best = pick(want); if (best.cost > 1.2) { const other = pick(rest); if (other.cost + 0.4 < best.cost) best = other; }
      shot.angle = this.kept[i] ?? best.k; before = shot.angle;
    });
    this._track();
  }
  _cost(key, shot) { const t = this._camera(key, shot); return t.cost; }
  _track() { for (const s of this.shots) s.track = this._camera(s.angle, s); }

  /** The player wants another angle for this shot: the next one that sees the board. */
  next(i) {
    const keys = Object.keys(ANGLES), shot = this.shots[i], from = keys.indexOf(shot.angle);
    for (let n = 1; n < keys.length; n++) { const k = keys[(from + n) % keys.length]; if (this._cost(k, shot) < 2) { shot.angle = this.kept[i] = k; break; } }
    this._track(); return ANGLES[shot.angle];
  }

  /** How high a camera over (cx, cz) has to be for the whole board to show over whatever stands between them. */
  _need(cx, cz, x, z, y, h) {
    const t = this.terrain, hs = Math.sin(h), hc = Math.cos(h), floor = t.height(cx, cz); let need = floor > -0.5 ? floor + 0.011 : y - 0.05;
    for (const along of [-0.04, 0, 0.04]) {
      const bx = x - hs * along, bz = z - hc * along;
      for (let i = 2; i <= 16; i++) { const u = i / 16, g = t.height(bx + (cx - bx) * u, bz + (cz - bz) * u); if (g > 0) need = Math.max(need, y + (g + 0.004 - y) / u); }
    }
    return need;
  }

  /** The camera of one shot, a place and something to look at for every moment. */
  _camera(key, shot) {
    const { path: p, raw, lens } = this, box = this.terrain.camBox, upright = this.aspect < 1, near = lens.near * (upright ? 1.25 : 1);
    const a = Math.max(0, Math.floor(shot.a * RATE) - 6), b = Math.min(this.n - 1, Math.ceil(shot.b * RATE) + 6), n = b - a + 1;
    const x = [], y = [], z = [], wide = [], look = [];
    const set = key === 'tripod' ? this._tripod(shot, near) : null;
    let squeezed = 0;
    const g = ANGLES[key];
    for (let i = a; i <= b; i++) {
      const u = n > 1 ? (i - a) / (n - 1) : 0;
      if (set) { x.push(set.x); z.push(set.z); y.push(set.y); wide.push(g.wide); look.push(g.look); continue; }
      const az = (g.az + g.orbit * (u - 0.5)) * Math.PI / 180, d = g.dist * near * (1 - g.push * u), h = p.h[i];
      // (-sin h, -cos h) is ahead of the nose, (-cos h, sin h) the side the arm comes from
      const c = Math.cos(az), s = Math.sin(az);
      let cx = p.x[i] + (-Math.sin(h) * c - Math.cos(h) * s) * d, cz = p.z[i] + (-Math.cos(h) * c + Math.sin(h) * s) * d;
      if (box) { cx = clamp(cx, box.xMin, box.xMax); cz = clamp(cz, box.zMin, box.zMax); } // never through a wall
      squeezed = Math.max(squeezed, 0.7 - Math.hypot(cx - p.x[i], cz - p.z[i]) / d); // a wall that pushes it onto the board makes it a poor choice
      x.push(cx); z.push(cz); y.push(p.v[i] + g.up * (0.5 + 0.5 * near) + p.hop[i] * g.rise); wide.push(g.wide); look.push(g.look);
    }
    const lift = [], step = 3; // up and over whatever is in the way, early enough not to jolt
    for (let i = 0; i < n; i++) lift.push(i % step ? lift[i - 1] : Math.max(0, this._need(x[i], z[i], p.x[a + i], p.z[a + i], raw.v[a + i] + 0.012, raw.h[a + i]) - y[i]));
    const high = smooth(most(lift, Math.round(0.16 * RATE)), 0.07), top = Math.max(...high);
    const cost = top / 0.06 + squeezed * 5 + (set?.cost ?? 0);
    if (set) for (let i = 0; i < n; i++) y[i] += top; else for (let i = 0; i < n; i++) y[i] += high[i];
    // looking after it like someone with a camera: a little late, and not up with every bump
    const tx = smooth(raw.x.slice(a, b + 1), set ? 0.06 : 0.03), tz = smooth(raw.z.slice(a, b + 1), set ? 0.06 : 0.03), hop = p.hop, ty = look.map((l, i) => p.v[a + i] + l + hop[a + i] * 0.75);
    return { a, x, y, z, tx, ty, tz, wide, cost };
  }

  /** A camera that stays where it is and turns after the board: beside the middle of the shot, off the line the board takes. */
  _tripod(shot, near) {
    const { path: p } = this, a = Math.floor(shot.a * RATE), b = Math.min(this.n - 1, Math.ceil(shot.b * RATE)), box = this.terrain.camBox; let best = null;
    for (const part of [0.5, 0.68, 0.85, 1]) for (const off of [-0.17, -0.26, 0.2]) for (const ahead of [0, 0.12]) {
      const i = Math.round(a + (b - a) * part), h = p.h[i], d = off * near;
      const x = p.x[i] - Math.cos(h) * d - Math.sin(h) * ahead, z = p.z[i] + Math.sin(h) * d - Math.cos(h) * ahead;
      if (box && (x < box.xMin || x > box.xMax || z < box.zMin || z > box.zMax)) continue;
      const ground = this.terrain.height(x, z); let far = 0, close = 9, arm = 0, n = 0;
      for (let j = a; j <= b; j += 4) { const dx = x - p.x[j], dz = z - p.z[j], q = Math.hypot(dx, dz); far = Math.max(far, q); close = Math.min(close, q); n++; if ((-dx * Math.cos(p.h[j]) + dz * Math.sin(p.h[j])) / q > 0.2) arm++; } // seen from the arm's side
      const y = Math.max(ground > -0.5 ? ground + 0.012 : -1, p.v[i] + ANGLES.tripod.up);
      const cost = Math.max(0, far - 0.75) * 1.5 + Math.max(0, 0.13 - close) * 12 + arm / n * 0.9 + (ground < -0.5 ? 0.1 : 0);
      if (!best || cost < best.cost) best = { x, y, z, cost };
    }
    return best ?? { x: p.x[b], y: p.v[b] + 0.2, z: p.z[b], cost: 9 };
  }

  shotAt(t) { return Math.max(0, this.shots.findLastIndex((s) => s.a <= t + 1e-6)); }

  /** Puts the camera where it is at this moment of the recording. s: the moment of the film, for the hands that hold it. */
  aim(camera, t, s) {
    const i = this.shotAt(t), k = this.shots[i].track, f = t * RATE - k.a, v = (name) => at(k[name], f);
    camera.position.set(v('x'), v('y'), v('z'));
    _to.set(v('tx'), v('ty'), v('tz'));
    const d = camera.position.distanceTo(_to), seed = i * 2.7;
    camera.position.x += drift(s, 0.4 + seed) * 0.006 * d; camera.position.y += drift(s * 1.2, 2.1 + seed) * 0.004 * d; camera.position.z += drift(s * 0.9, 4.4 + seed) * 0.006 * d;
    camera.lookAt(_to);
    camera.rotateX(drift(s * 1.1, 7.7 + seed) * 0.006); camera.rotateY(drift(s, 5.2 + seed) * 0.007); camera.rotateZ(drift(s * 0.8, 1.3 + seed) * 0.009);
    // wide enough for the board and the hand, upright or not. A tripod zooms as the board comes and goes, though not all the way
    const set = this.shots[i].angle === 'tripod', upright = this.aspect < 1;
    const across = v('wide') * this.lens.wide * (upright ? 0.56 : 1), from = set ? 0.16 + 0.75 * d : d;
    const fov = 2 * Math.atan(across / 2 / Math.max(0.1, from) / Math.min(1.78, this.aspect)) * 180 / Math.PI;
    camera.fov = clamp(fov, 12, 88); camera.aspect = this.aspect; camera.userData.open = 0; camera.updateProjectionMatrix();
    return i;
  }
}
const _to = new THREE.Vector3();
