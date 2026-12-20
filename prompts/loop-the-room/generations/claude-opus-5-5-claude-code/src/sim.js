// PROTOTYPE. The whole race with no drawing in it: driving, contact, weapons, hazards, bots. step(dt) moves it on, `events` says what happened.
import { Vector3, Quaternion, Matrix4 } from 'three';
import { buildTrack, HALF } from './track.js';

export const TUNE = {
  g: 30, clear: 43, accel: 30, vmax: 43, brake: 55, boost: 1.45, nitro: 1.6,
  spinSafe: 4, steer: 0.36, steerRate: 9, push: 0.1,          // push: how hard a bend carries you outwards
  carL: 2.2, carW: 1.1, laps: 3, boxBack: 1.1, botGrab: 0.4, youSafe: 8,
  shark: { open: 2.3, warn: 0.55, shut: 0.7, reopen: 0.35, reach: 3.2 },
  // the four that throw you off the track. at: where on the lap. Little or no warning
  vac: { at: 735, r: 4.6, from: 17, to: -15, speed: 13, turn: 0.7 },                                    // robot vacuum: drives across and back
  ball: { at: 270, r: 1.9, rope: 9, high: 11, swing: 1.0, beat: 2.4 },                                   // wrecking ball: rope length, how high it hangs from, swing in radians, seconds there and back
  pail: { at: 933, rest: 3.5, tip: 0.35, pour: 0.5, hold: 0.45, back: 0.6, n: 12, long: 9, life: 2.4 },   // bucket of marbles
  book: { at: 40, end: 50, high: 2.3, fall: 0.8, lead: 38 },                                              // the pile comes down as you start the last lap; from at to end it is a ramp
  cat: { rest: 2.6, warn: 0.7, swipe: 0.28, hold: 0.35, back: 0.5, reach: 2.6, far: 1.6 },
};
export const ITEMS = ['rocket', 'marbles', 'shock', 'nitro'];
export const NAMES = ['You', 'Razorback', 'Dune Bug', 'Hot Toast', 'Vanilla Ice Van', 'Night Shift'];
const clamp = (x, a, b) => Math.max(a, Math.min(b, x)), TAU = Math.PI * 2;

export class Race {
  constructor({ seed = 1, bots = 5, autopilot = false, handicap = 1, tune = {} } = {}) {
    this.T = { ...TUNE, ...tune }; this.track = buildTrack(); this.autopilot = autopilot; this.seed = seed >>> 0 || 1;
    this.events = []; this.t = 0; this.clock = -3.2; this.phase = 'grid'; this.rockets = []; this.marbles = []; this.finished = []; this.fell = -1; // fell: when the books started to fall
    this.off = { vac: this.rnd() * 60, ball: this.rnd() * 60, pail: this.rnd() * 60 }; // where in their beat the new stunts start: different every race, or the ball would meet you at the same spot each time
    this.f = this.track.mk(); this.f2 = this.track.mk();
    const g = this.track.tagS, L = this.track.L;
    this.pads = [ // boost pads: s, sideways centre, half width
      { s: g.deskBoost, d: -2, w: 1.5 }, { s: g.deskBoost + 14, d: 2, w: 1.5 }, { s: g.gapStart - 24, d: 0, w: HALF, wheels: true },
      { s: g.loopBoost, d: 0, w: HALF, wheels: true }, { s: g.midBoost, d: 2.2, w: 1.4 }, { s: g.crossB + 20, d: -1.8, w: 1.5 },
    ];
    this.boxes = [];
    for (const s of [g.start + 34, g.gapEnd + 70, g.loopEnd + 22, g.shark + 78, g.crossA + 30, g.openStart - 16])
      for (const d of [-2.4, 0, 2.4]) this.boxes.push({ s: this.track.wrap(s), d, off: 0 });
    // places to be put back on the track: never in the loop, the gap, the jaws or under the paw
    this.safe = []; const bad = [[g.gapStart - 46, g.gapEnd + 6], [g.loopBoost - 4, g.loopEnd + 4], [g.shark - 14, g.shark + 8], [g.cat - 12, g.cat + 8], [g.crossA - 8, g.crossA + 8], [g.crossB - 8, g.crossB + 8], [this.T.vac.at - 14, this.T.vac.at + 8], [this.T.ball.at - 12, this.T.ball.at + 6], [this.T.pail.at - 14, this.T.pail.at + 14], [this.T.book.at - 8, this.T.book.end + 6]];
    for (let s = 0; s < L; s += 8) if (!bad.some(([a, b]) => this.track.between(s, this.track.wrap(a), this.track.wrap(b)))) this.safe.push(s);
    this.cars = [];
    for (let i = 0; i <= bots; i++) {
      const slot = i === 0 ? bots : i - 1; // you start at the back
      this.cars.push({
        id: i, name: NAMES[i], bot: i > 0, s: this.track.wrap(g.start - 6 - slot * 3.4), d: slot % 2 ? 1.9 : -1.9, v: 0, psi: 0, vk: 0, lap: g.start - 6 - slot * 3.4 < 0 ? -1 : 0, mode: 'ground',
        pos: new Vector3(), vel: new Vector3(), q: new Quaternion(), spinAxis: new Vector3(1, 0, 0), spinV: 0,
        boost: 0, nitro: 0, spin: 0, spinDir: 1, safe: 0, fresh: 0, wreck: 0, item: null, itemAge: 0, air: 0, steer: 0, gas: 0, stop: 0, use: false, place: i + 1, done: 0,
        skill: i ? 0.99 - i * 0.01 : handicap, lane: 0, laneT: 0, nerve: {}, count: { wreck: 0, spin: 0, hit: 0, shark: 0, cat: 0, gap: 0, loop: 0, edge: 0, item: 0, vac: 0, ball: 0, pail: 0, book: 0 },
      });
    }
    for (const c of this.cars) this._pose(c, 0);
    this._rank();
  }
  rnd() { let t = (this.seed = (this.seed + 0x6d2b79f5) >>> 0); t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }
  emit(type, o = {}) { this.events.push({ type, t: this.t, ...o }); }
  progress(c) { return c.lap * this.track.L + c.s; }

  // ---- hazards are pure functions of time, so bots can look ahead
  shark(t = this.t) { const k = this.T.shark, n = k.open + k.warn + k.shut + k.reopen, x = ((t % n) + n) % n; if (x < k.open) return { st: 'open', jaw: 1, k: x / k.open }; if (x < k.open + k.warn) return { st: 'warn', jaw: 1, k: (x - k.open) / k.warn }; if (x < k.open + k.warn + k.shut) return { st: 'shut', jaw: 0, k: (x - k.open - k.warn) / k.shut }; return { st: 'reopen', jaw: (x - n + k.reopen) / k.reopen, k: 0 }; }
  cat(t = this.t) { const k = this.T.cat, n = k.rest + k.warn + k.swipe + k.hold + k.back, x = (((t + 1.3) % n) + n) % n; let a = k.rest; if (x < a) return { st: 'rest', k: x / a, x: 0 }; if (x < a + k.warn) return { st: 'warn', k: (x - a) / k.warn, x: 0 }; a += k.warn; if (x < a + k.swipe) return { st: 'swipe', k: (x - a) / k.swipe, x: (x - a) / k.swipe }; a += k.swipe; if (x < a + k.hold) return { st: 'hold', k: (x - a) / k.hold, x: 1 }; a += k.hold; return { st: 'back', k: (x - a) / k.back, x: 1 - (x - a) / k.back }; }
  /** The vacuum: d, how far across; way, which way it heads; turn, 0 to 1 while it turns round at an end. */
  vac(t = this.t) { const k = this.T.vac, go = (k.from - k.to) / k.speed, n = 2 * (go + k.turn), x = (((t + this.off.vac) % n) + n) % n, half = x < go + k.turn ? 0 : 1, y = x - half * (go + k.turn), a = half ? k.to : k.from, b = half ? k.from : k.to; return { d: y < go ? a + (b - a) * (y / go) : b, way: half ? 1 : -1, turn: y < go ? 0 : (y - go) / k.turn, on: y < go }; }
  /** The ball: angle of the rope, where it is across the track and how high its middle hangs. */
  ball(t = this.t) { const k = this.T.ball, w = (Math.PI * 2) / k.beat, u = (t + this.off.ball) * w, a = k.swing * Math.sin(u); return { a, d: k.rope * Math.sin(a), h: k.high - k.rope * Math.cos(a), way: Math.cos(u) > 0 ? 1 : -1 }; }
  /** The bucket. side: which half of the track this pour falls on; they take turns, so there is always a way past. */
  pail(t = this.t) { const k = this.T.pail, n = k.rest + k.tip + k.pour + k.hold + k.back, u = t + this.off.pail, x = ((u % n) + n) % n, side = Math.floor(u / n) % 2 ? 1 : -1, a1 = k.rest, a2 = a1 + k.tip, a3 = a2 + k.pour, a4 = a3 + k.hold; if (x < a1) return { st: 'rest', k: x / k.rest, side, x }; if (x < a2) return { st: 'tip', k: (x - a1) / k.tip, side, x }; if (x < a3) return { st: 'pour', k: (x - a2) / k.pour, side, x }; if (x < a4) return { st: 'hold', k: (x - a3) / k.hold, side, x }; return { st: 'back', k: (x - a4) / k.back, side, x }; }
  /** The books: 0 still on the pile, 1 lying on the track. */
  books() { return this.fell < 0 ? 0 : clamp((this.t - this.fell) / this.T.book.fall, 0, 1); }
  /** How high the fallen book lifts you here. */
  rise(s) { const k = this.T.book; return this.books() < 1 || s < k.at || s > k.end ? 0 : (k.high * (s - k.at)) / (k.end - k.at); }
  _ballHits(t, d) { const b = this.ball(t), x = Math.max(0, Math.abs(b.d - d) - 0.55), y = Math.max(0, b.h - 0.9), r = this.T.ball.r; return x * x + y * y < r * r; }
  pawD(t = this.t) { return -HALF - 5 + this.cat(t).x * (HALF + 5 + this.T.cat.far); } // how far across the track the paw has come

  step(dt, input = {}) {
    this.t += dt; this.clock += dt;
    if (this.phase === 'grid' && this.clock >= 0) { this.phase = 'race'; this.emit('go'); }
    const you = this.cars[0], T = this.T;
    for (const c of this.cars) {
      if (c.bot || this.autopilot || c.done) this._think(c, dt);
      else { c.steer = input.steer || 0; c.gas = input.gas || 0; c.stop = input.brake || 0; if (input.use) c.use = true; }
      if (this.phase === 'grid') { c.gas = 0; c.stop = 0; c.use = false; }
      for (const k of ['boost', 'nitro', 'spin', 'safe', 'fresh']) if (c[k] > 0) c[k] = Math.max(0, c[k] - dt);
      c.itemAge += dt;
      if (c.mode === 'ground') this._ground(c, dt); else if (c.mode === 'air') this._air(c, dt); else this._wrecked(c, dt);
    }
    this._contact(dt);
    for (const c of this.cars) { this._touch(c); if (c.use) { c.use = false; this._useItem(c); } this._pose(c, dt); }
    this._weapons(dt); this._hazards(); this._rank();
    for (const b of this.boxes) if (b.off > 0) b.off -= dt;
  }

  _ground(c, dt) {
    const T = this.T, tr = this.track, f = tr.frame(c.s, this.f), i = f.i;
    const spinning = c.spin > 0, top = T.vmax * (c.bot ? c.skill + this._band(c) : c.skill) * (c.nitro > 0 ? T.nitro : c.boost > 0 ? T.boost : 1);
    const gas = spinning ? 0 : c.gas;
    let a = -T.g * f.t.y * 0.8;
    a += c.v < top ? T.accel * (c.boost > 0 || c.nitro > 0 ? 2.6 : 1) * gas * (1 - Math.max(0, c.v) / top) * 1.6 : -(c.v - top) * 1.1;
    if (!gas) a -= Math.sign(c.v) * 5; if (spinning) a -= c.v * 0.9;
    if (c.stop && c.v > -8) a -= T.brake * c.stop;
    c.v += a * dt; if (this.phase === 'grid') c.v = 0;
    const want = (spinning ? 0 : c.steer) * T.steer;
    c.psi += (want - c.psi) * Math.min(1, T.steerRate * dt);
    const push = -f.kRight * c.v * c.v * T.push;
    const side = Math.abs(c.v) * Math.sin(c.psi) * 1.05 + push + c.vk;
    c.vk *= Math.exp(-3.6 * dt); c.side = side;
    const s0 = c.s; c.s += c.v * Math.cos(c.psi) * dt; c.d += side * dt; this._lap(c);
    if (this.books() === 1 && s0 <= T.book.end && s0 > T.book.at && c.s > T.book.end && c.v > 6) { // off the end of the book
      const up = Math.atan(T.book.high / (T.book.end - T.book.at)); this._fly(c); const g = this.f; c.pos.addScaledVector(g.u, T.book.high); c.vel.addScaledVector(g.u, c.v * Math.sin(up)); c.falling = 'hop'; if (!c.bot) this.emit('jump', { c: c.id, v: c.v }); return;
    }
    const lim = HALF - T.carW / 2;
    if (tr.open[i] && !tr.cross[i]) {
      if (Math.abs(c.d) > HALF + 0.15) { this._fly(c); c.falling = 'edge'; return; }
    } else if (Math.abs(c.d) > lim) { c.d = Math.sign(c.d) * lim; if (Math.abs(c.vk) > 6) this.emit('scrape', { c: c.id }); if (c.vk * c.d > 0) c.vk *= -0.35; c.v -= Math.min(c.v, 7 * dt); }
    if (tr.gap[tr.idx(c.s)]) { this._fly(c); c.falling = 'gap'; if (!c.bot) this.emit('jump', { c: c.id, v: c.v }); return; }
    // grip: the track has to be pushing back, or it lets go
    const press = T.g * f.u.y + c.v * c.v * f.kUp;
    if (tr.loop[i]) { if (press < -1 || (c.v < 7 && f.u.y < 0.6)) { this._fly(c); this._wreck(c, 'loop'); } }
    else if (press < -16) { const lip = tr.gap[tr.idx(c.s + 5)]; this._fly(c); c.falling = lip ? 'gap' : 'hop'; if (lip && !c.bot) this.emit('jump', { c: c.id, v: c.v }); }
  }
  _fly(c) { const f = this.track.frame(c.s, this.f); c.pos.copy(f.p).addScaledVector(f.r, c.d); c.vel.copy(f.t).multiplyScalar(c.v * Math.cos(c.psi)).addScaledVector(f.r, c.side || 0); c.mode = 'air'; c.air = 0; c.h = 0; c.v0 = Math.abs(c.v); }
  _air(c, dt) {
    const T = this.T, tr = this.track; c.air += dt;
    // a fast car is pulled down harder, so every jump above `clear` comes down in the same place; slower ones fall short
    const heavy = c.falling === 'gap' || c.falling === 'hop' ? clamp((c.v0 / T.clear) ** 2, 1, 3) : 1;
    c.vel.y -= T.g * heavy * dt; let f = tr.frame(c.s, this.f);
    if (heavy >= 1 && c.falling !== 'edge' && c.mode === 'air') { const a = c.vel.dot(f.r); c.vel.addScaledVector(f.r, (clamp(-(c.d || 0) * 1.2, -4, 4) * (Math.abs(c.d || 0) > 3 ? 1 : 0) + c.steer * 7 - a) * Math.min(1, 5 * dt)); } c.pos.addScaledVector(c.vel, dt);
    c.s += c.vel.dot(f.t) * dt;
    for (let n = 0; n < 2; n++) { f = tr.frame(c.s, this.f); c.s += this.f2.p.copy(c.pos).sub(f.p).dot(f.t); }
    this._lap(c); f = tr.frame(c.s, this.f); const rel = this.f2.p.copy(c.pos).sub(f.p), h = rel.dot(f.u), d = rel.dot(f.r), down = c.vel.dot(f.u); c.h = h; c.d = d; c.v = c.vel.dot(f.t);
    if (!tr.gap[f.i] && h <= 0.06 && h > -2.2 && Math.abs(d) < HALF + 0.3 && down < 2) {
      c.mode = 'ground'; c.d = clamp(d, -HALF + 0.5, HALF - 0.5); c.vk = c.vel.dot(f.r) * 0.5; c.psi = 0; c.h = 0; if (c.air > 0.25) this.emit('land', { c: c.id, hard: -down, air: c.air }); return;
    }
    if (c.pos.y < 0.4 || h < -5) this._wreck(c, c.falling || 'edge');
  }
  _wreck(c, why) { if (c.mode === 'wreck') return; if (c.mode === 'ground') this._fly(c); c.mode = 'wreck'; c.wreck = 1.35; c.why = why; c.count.wreck++; c.count[why] = (c.count[why] || 0) + 1; c.spinAxis.set(this.rnd() - 0.5, this.rnd() - 0.5, this.rnd() - 0.5).normalize(); c.spinV = 9 + this.rnd() * 6; c.nitro = c.boost = c.spin = 0; this.emit('wreck', { c: c.id, why }); }
  /** Knocked clean off the track: sideways, up, and how much of its own speed it keeps. */
  _throw(c, why, side, up, keep) { const f = this.track.frame(c.s, this.f); this._wreck(c, why); c.vel.copy(f.t).multiplyScalar(c.v * keep).addScaledVector(f.r, side); c.vel.y = up; c.spinV = 12 + this.rnd() * 8; }
  _wrecked(c, dt) {
    const floor = 0.45; if (c.why === 'ball' && c.pos.x > 137) { c.pos.x = 137; c.vel.x *= -0.35; this.emit('bump', { c: c.id, o: c.id, f: 18 }); } // the bookcase
    if (c.why !== 'shark') { c.vel.y -= this.T.g * dt; c.pos.addScaledVector(c.vel, dt); if (c.pos.y < floor) { c.pos.y = floor; if (c.vel.y < -2) c.spinV *= 0.6; c.vel.y = Math.abs(c.vel.y) * 0.4; c.vel.x *= 0.8; c.vel.z *= 0.8; } }
    if ((c.wreck -= dt) > 0) return;
    if (c.why === 'shark') { c.s = this.track.tagS.shark + 5; c.d = clamp(c.d, -2, 2); c.v = 30; this.emit('spit', { c: c.id }); }
    else { const here = c.s; let best = this.safe[0], bd = 1e9; for (const s of this.safe) { const e = this.track.wrap(here - s); if (e < bd) { bd = e; best = s; } } c.s = best; if (best > here + 1) c.lap--; c.d = (c.id % 3 - 1) * 1.8; c.v = 26; }
    c.mode = 'ground'; c.psi = c.vk = c.h = 0; c.safe = c.fresh = 2; c.falling = null; this.emit('back', { c: c.id });
  }
  _lap(c) {
    const L = this.track.L, st = this.track.tagS.start;
    if (c.s >= L) { c.s -= L; c.lap++; } else if (c.s < 0) { c.s += L; c.lap--; }
    const laps = Math.floor((this.progress(c) - st) / L); // the line is at `start`, not at s = 0
    if (laps > (c.laps ?? 0)) { c.laps = laps; if (laps >= this.T.laps && !c.done) { c.done = this.clock; this.finished.push(c.id); this.emit('finish', { c: c.id, place: this.finished.length, time: this.clock }); } else this.emit('lap', { c: c.id, lap: laps }); }
    if (c.laps === undefined) c.laps = Math.min(0, laps);
  }
  _band(c) { const y = this.progress(this.cars[0]) - this.progress(c); return clamp(y / 420, -0.15, 0.2); } // bots behind you get quicker, bots ahead ease off

  _contact(dt) {
    const T = this.T, cs = this.cars, tr = this.track;
    for (let a = 0; a < cs.length; a++) for (let b = a + 1; b < cs.length; b++) {
      const A = cs[a], B = cs[b]; if (A.mode !== 'ground' || B.mode !== 'ground') continue;
      const ds = tr.delta(A.s, B.s);
      if (Math.abs(ds) < 8) {
        const dd = A.d - B.d, ox = T.carL - Math.abs(ds), oy = T.carW - Math.abs(dd); if (ox <= 0 || oy <= 0) continue;
        const ma = A.nitro > 0 ? 3 : 1, mb = B.nitro > 0 ? 3 : 1, wa = mb / (ma + mb), wb = 1 - wa;
        if (oy < ox * 0.9) { // side by side: whoever leans in harder does the shoving
          const n = Math.sign(dd) || 1, close = (B.side || 0) * n - (A.side || 0) * n; A.d += n * oy * wa; B.d -= n * oy * wb;
          if (close > 0) { const j = 3 + close * 1.15; A.vk += n * j * wa * 1.5; B.vk -= n * j * wb * 1.5; if (close > 5) this._bump(A, B, close); }
        } else { // nose to tail
          const n = Math.sign(ds) || 1, close = (B.v - A.v) * n; A.s += n * ox * wa; B.s -= n * ox * wb;
          if (close > 0) { A.v += n * close * 1.25 * wa; B.v -= n * close * 1.1 * wb; A.vk += (Math.sign(dd) || 1) * close * 0.18; if (close > 8) { this._bump(A, B, close); const front = n > 0 ? A : B, back = n > 0 ? B : A; if ((back.nitro > 0 || close > 22) && !front.safe) this._spin(front, 'ram', back); } }
        }
      } else if (A.pos.distanceToSquared(B.pos) < 3.2 && !A.safe && !B.safe) { // the crossing: two different stretches of track
        const fa = tr.frame(A.s, this.f), fb = tr.frame(B.s, this.f2), hit = (X, fx, Y2, fy) => fy.t.dot(fx.r) * Y2.v;
        const va = hit(A, fa, B, fb), vb = hit(B, fb, A, fa); const rel = this.f.p.copy(A.pos).sub(B.pos);
        const aT = rel.dot(fa.t) > 0 ? 0 : 1; // is B ahead of A's nose?
        A.vk += va * 0.5; B.vk += vb * 0.5; A.v *= aT ? 0.45 : 0.8; B.v *= aT ? 0.8 : 0.45; this._spin(aT ? B : A, 'cross', aT ? A : B); this._spin(aT ? A : B, 'cross', aT ? B : A); this._bump(A, B, 30);
      }
    }
  }
  _bump(A, B, f) { if ((A.bumpT || 0) > this.t - 0.2 && (B.bumpT || 0) > this.t - 0.2) return; A.bumpT = B.bumpT = this.t; this.emit('bump', { c: A.id, o: B.id, f }); }
  _spin(c, why, by) { if (c.spin > 0 || c.safe > 0 || c.mode !== 'ground') return false; c.spin = 0.95; c.spinDir = this.rnd() < 0.5 ? -1 : 1; c.v *= 0.55; c.vk += (this.rnd() - 0.5) * 10; c.boost = c.nitro = 0; c.safe = c.bot ? this.T.spinSafe : this.T.youSafe; c.count.spin++; if (by) by.count.hit++; this.emit('spin', { c: c.id, why, by: by ? by.id : -1 }); return true; }

  _touch(c) {
    if (c.mode !== 'ground') return; const tr = this.track;
    for (const p of this.pads) { const e = tr.delta(c.s, p.s); if (e > -1 && e < 2.2 && Math.abs(c.d - p.d) < p.w + 0.3 && c.boost < 0.9 && !c.spin) { c.boost = p.wheels ? 1.25 : 1; c.v = Math.max(c.v, p.wheels ? 52 : c.v + 7); this.emit('boost', { c: c.id, wheels: !!p.wheels }); } }
    if (!c.item && !c.done) for (const b of this.boxes) if (b.off <= 0 && Math.abs(tr.delta(c.s, b.s)) < 1.5 && Math.abs(c.d - b.d) < 1.15 && !(c.bot && this._passUp(c))) {
      b.off = this.T.boxBack; const lead = c.place <= 2, r = this.rnd(); c.item = lead ? (r < 0.15 ? 'rocket' : r < 0.6 ? 'marbles' : r < 0.85 ? 'shock' : 'nitro') : r < 0.42 ? 'rocket' : r < 0.55 ? 'marbles' : r < 0.75 ? 'shock' : 'nitro'; c.itemAge = 0; c.count.item++; this.emit('pickup', { c: c.id, item: c.item, box: this.boxes.indexOf(b) }); break;
    }
  }
  _passUp(c) { if (this.t > (c.grabT || 0)) { c.grabT = this.t + 1.5; c.grab = this.rnd() < this.T.botGrab; } return !c.grab; }
  _useItem(c) {
    if (!c.item || c.mode === 'wreck' || c.spin > 0) return; const it = c.item; c.item = null; this.emit('use', { c: c.id, item: it });
    if (it === 'nitro') { c.nitro = 2; c.boost = 0; c.v = Math.max(c.v, 50); }
    else if (it === 'rocket') { let tgt = null, bd = 190; for (const o of this.cars) if (o !== c && !o.done) { const e = this.progress(o) - this.progress(c); if (e > 0 && e < bd) { bd = e; tgt = o; } } this.rockets.push({ s: c.s + 2, d: c.d, v: Math.max(78, c.v + 30), by: c, tgt, life: 3.6, id: (this.rid = (this.rid || 0) + 1) }); }
    else if (it === 'marbles') for (let i = 0; i < 5; i++) this.marbles.push({ s: this.track.wrap(c.s - 2.4 - this.rnd() * 5), d: clamp(c.d + (i - 2) * 1.1 + this.rnd() * 0.5, -HALF + 0.4, HALF - 0.4), life: 8, by: c, age: 0, k: Math.floor(this.rnd() * 6), id: (this.rid = (this.rid || 0) + 1) });
    else for (const o of this.cars) if (o !== c && o.mode === 'ground' && !o.safe && o.pos.distanceTo(c.pos) < 10) { const side = this.track.delta(o.s, c.s) !== 0 && Math.abs(o.d - c.d) < 0.3 ? (this.rnd() < 0.5 ? -1 : 1) : Math.sign(o.d - c.d); if (o.pos.distanceTo(c.pos) < 4.5) this._spin(o, 'shock', c); else this.emit('shove', { c: o.id }); o.vk += side * 15; }
  }
  _weapons(dt) {
    const tr = this.track;
    for (const r of this.rockets) {
      r.life -= dt; r.s = tr.wrap(r.s + r.v * dt); if (r.tgt && r.tgt.mode !== 'wreck') r.d += clamp(r.tgt.d - r.d, -14 * dt, 14 * dt);
      for (const o of this.cars) if (o !== r.by && o.mode === 'ground' && Math.abs(tr.delta(o.s, r.s)) < 2 && Math.abs(o.d - r.d) < 1.1 && r.life > 0) { r.life = 0; r.hit = true; if (!this._spin(o, 'rocket', r.by)) this.emit('fizz', { c: o.id }); }
      if (r.life <= 0) this.emit('boom', { s: r.s, d: r.d, hit: !!r.hit });
    }
    this.rockets = this.rockets.filter((r) => r.life > 0);
    for (const m of this.marbles) { m.life -= dt; m.age += dt; if (m.pail) { if (m.age > 0) { m.s += m.vs * dt; m.d = clamp(m.d + m.vd * dt, -HALF + 0.4, HALF - 0.4); m.vs *= Math.exp(-1.2 * dt); m.vd *= Math.exp(-2 * dt); } for (const o of this.cars) if (m.life > 0 && m.age > -0.06 && o.mode === 'ground' && !o.fresh && o.nitro <= 0 && Math.abs(tr.delta(o.s, m.s)) < 1.3 && Math.abs(o.d - m.d) < 0.75) { m.life = 0; this._throw(o, 'pail', (this.rnd() < 0.5 ? -1 : 1) * (8 + this.rnd() * 8), 13, 0.55); } continue; } for (const o of this.cars) if (m.life > 0 && o.mode === 'ground' && (o !== m.by || m.age > 1) && Math.abs(tr.delta(o.s, m.s)) < 1.3 && Math.abs(o.d - m.d) < 0.75) { m.life = 0; if (o.nitro <= 0) this._spin(o, 'marbles', m.by); } }
    this.marbles = this.marbles.filter((m) => m.life > 0);
  }
  _hazards() {
    const tr = this.track, g = tr.tagS, sh = this.shark(), was = this._sh, you = this.cars[0], T = this.T; this._sh = sh.st;
    const snap = sh.st === 'shut' && was === 'warn', k = this.T.shark.reach; if (snap) this.emit('snap');
    if (sh.st === 'shut') for (const c of this.cars) if (c.mode === 'ground' && !c.safe) { const e = tr.delta(c.s, g.shark); if (Math.abs(e) < k * (snap ? 1 : 0.8)) { c.count.shark++; this._wreck(c, 'shark'); c.count.shark--; this.emit('chomp', { c: c.id }); } else if (snap && c === you && e >= k && e < 14 && c.v > 20) this.emit('near', { c: 0, what: 'shark' }); }
    const ct = this.cat(), w2 = this._ct; this._ct = ct.st; if (ct.st === 'swipe' && w2 === 'warn') this.emit('swipe');
    if (ct.st === 'swipe' || ct.st === 'hold') { const x = this.pawD(); for (const c of this.cars) if (c.mode === 'ground' && !c.safe) { const e = tr.delta(c.s, g.cat); if (Math.abs(e) < this.T.cat.reach && x > c.d - 1 && (ct.st === 'hold' || x < c.d + 2.5)) { c.vk = 24; c.spin = 0.8; c.spinDir = 1; c.safe = 0.9; c.count.cat++; this.emit('swat', { c: c.id }); } else if (c === you && ct.k > 0.6 && !this._nearCat && Math.abs(e) < 9 && c.v > 20) { this._nearCat = this.t; this.emit('near', { c: 0, what: 'cat' }); } } }
    // the vacuum, the ball, the bucket, the books: they take no notice of `safe`, only of a car that was just put back
    const V = T.vac, v = this.vac(), B = T.ball, b = this.ball(), K = T.pail, p = this.pail();
    for (const c of this.cars) if (c.mode === 'ground') {
      const ev = tr.delta(c.s, V.at), eb = tr.delta(c.s, B.at);
      if (Math.abs(ev) < V.r + 1.1) { const x = Math.max(0, Math.abs(ev) - 1), y = Math.max(0, Math.abs(v.d - c.d) - 0.5), near = Math.hypot(x, y) - V.r; if (near < 0 && !c.fresh) this._throw(c, 'vac', v.way * 20, 13, 0.4); else if (c === you && near < 1.1 && v.on && Math.abs(v.d) < 9) this._near('vac'); }
      if (c.mode === 'ground' && Math.abs(eb) < B.r + 0.9) { if (!c.fresh && this._ballHits(this.t, c.d)) this._throw(c, 'ball', b.way * 30, 12, 0.5); else if (c === you && b.h < 3.2 && Math.abs(b.d - c.d) < B.r + 1.8) this._near('ball'); }
    }
    if (p.st === 'tip' && this._pt === 'rest') this.emit('tip'); if (p.st === 'pour' && this._pt === 'tip') { this.emit('pour'); for (let i = 0; i < K.n; i++) this.marbles.push({ pail: true, s: K.at + (this.rnd() - 0.5) * K.long, d: p.side * (-0.3 + 3.5 * this.rnd()), vs: 3 + this.rnd() * 7, vd: p.side * this.rnd() * 1.5, age: -0.42 - this.rnd() * K.pour, life: K.life + this.rnd() * 0.6, by: null, k: Math.floor(this.rnd() * 6), id: (this.rid = (this.rid || 0) + 1) }); } this._pt = p.st;
    const D = T.book; if (this.fell < 0 && this.phase === 'race' && this.progress(you) > (T.laps - 1) * tr.L + g.start - D.lead) { this.fell = this.t; this.emit('topple'); }
    const down = this.books(); if (down === 1 && this._down < 1) { this.emit('thud'); for (const c of this.cars) if (c.mode === 'ground' && !c.fresh && c.s > D.at - 2 && c.s < D.end + 2) this._throw(c, 'book', 24, 10, 0.3); } this._down = down;
    if (this._nearCat && this.t - this._nearCat > 2) this._nearCat = 0;
  }
  _near(what) { if (this.t < (this._nearT || 0)) return; this._nearT = this.t + 3; this.emit('near', { c: 0, what }); }
  _rank() { const order = [...this.cars].sort((a, b) => (a.done && b.done ? a.done - b.done : a.done ? -1 : b.done ? 1 : this.progress(b) - this.progress(a))); order.forEach((c, i) => (c.place = i + 1)); this.order = order; }

  // ---- bots. Also drives your car after the flag, and for tests.
  _think(c, dt) {
    const T = this.T, tr = this.track, g = tr.tagS, f = tr.frame(c.s + c.v * 0.12, this.f), v = Math.max(8, c.v); c.gas = 1; c.stop = 0;
    if ((c.laneT -= dt) < 0) { c.laneT = 0.8 + this.rnd() * 1.8; c.lane = (this.rnd() - 0.5) * 5; }
    let want = c.lane; const ahead = (s) => tr.wrap(s - c.s);
    if (!c.item) { let bd = 34; for (const b of this.boxes) if (b.off <= 0) { const e = ahead(b.s); if (e < bd && Math.abs(b.d - c.d) < e * 0.3 + 0.6) { const cost = e + Math.abs(b.d - c.d) * 5; if (cost < bd) { bd = cost; want = b.d; } } } }
    for (const p of this.pads) if (!p.wheels) { const e = ahead(p.s); if (e < 30 && Math.abs(p.d - c.d) < e * 0.25 + 1) want = p.d; }
    for (const o of this.cars) if (o !== c && o.mode === 'ground') { const e = ahead(o.s); if (e < 9 && Math.abs(o.d - c.d) < 1.5 && o.v < c.v + 1) { if (c.nitro > 0) want = o.d; else want = o.d + (o.d > 0 ? -2.4 : 2.4); } else if (e < 2.4 && this.rnd() < dt * 0.5) c.vk += Math.sign(o.d - c.d) * 5; } // now and then, lean on a neighbour
    for (const m of this.marbles) { const e = ahead(m.s); if (e < 16 && Math.abs(m.d - want) < 1.1) want = m.d + (m.d > 0 ? -1.6 : 1.6); }
    if (tr.open[tr.idx(c.s + 10)]) want = clamp(want, -2.2, 2.2);
    const dare = (key, e, reach, risky) => { // a hazard: guess when we get there, and sometimes guess wrong
      if (e > 60 || e < reach) { if (e > 60) c.nerve[key] = undefined; return; }
      if (c.nerve[key] === undefined) c.nerve[key] = this.rnd(); if (c.nerve[key] < 0.12) return;
      const go = Math.max(20, c.v), t0 = this.t + (e - reach - 1) / go, t1 = this.t + (e + reach + 1) / go; // 20: from a standstill you are soon faster than you are now
      for (let k = 0; k <= 4; k++) if (risky(t0 + ((t1 - t0) * k) / 4)) { if (e < 34) { c.gas = 0; c.stop = c.v > 12 ? 0.7 : 0; } return; }
    };
    dare('shark', ahead(g.shark), T.shark.reach, (t) => this.shark(t).st === 'shut');
    const ec = ahead(g.cat); if (ec < 40) want = clamp(want, 1.8, 2.6); dare('cat', ec, T.cat.reach, (t) => /swipe|hold/.test(this.cat(t).st));
    dare('vac', ahead(T.vac.at), T.vac.r, (t) => Math.abs(this.vac(t).d - c.d) < T.vac.r + 0.9); dare('ball', ahead(T.ball.at), T.ball.r, (t) => this._ballHits(t, c.d)); dare('pail', ahead(T.pail.at), T.pail.long / 2, (t) => { const p = this.pail(t - 0.4); return (p.st === 'pour' || p.st === 'hold' || p.st === 'back') && c.d * p.side > -1; });
    const push = -f.kRight * v * v * T.push, need = (want - c.d) * 2.6 - push - c.vk * 0.6; c.steer = clamp(Math.asin(clamp(need / v, -0.9, 0.9)) / T.steer, -1, 1);
    if (c.item && c.itemAge > 2.2 && c.spin <= 0 && this.phase === 'race' && !c.done) {
      const gapTo = (sign) => { let m = 1e9; for (const o of this.cars) if (o !== c) { const e = (this.progress(o) - this.progress(c)) * sign; if (e > 0 && e < m) m = e; } return m; }, go = this.rnd() < dt * 0.6;
      if (c.item === 'rocket' && go && gapTo(1) < 110) c.use = true; else if (c.item === 'marbles' && go && gapTo(-1) < 26) c.use = true; else if (c.item === 'shock' && Math.min(gapTo(1), gapTo(-1)) < 5) c.use = true; else if (c.item === 'nitro' && go && Math.abs(f.kRight) < 0.012) c.use = true; else if (c.itemAge > 14) c.use = true;
    }
  }

  // where the car is drawn
  _pose(c, dt) {
    const f = this.track.frame(c.s, this.f), m = (this._m ||= new Matrix4()), q = (this._q ||= new Quaternion()), a = (this._a ||= new Vector3()), b = (this._b ||= new Vector3()), e = (this._e ||= new Vector3());
    if (c.mode === 'wreck') { q.setFromAxisAngle(c.spinAxis, c.spinV * dt); c.q.premultiply(q); return; }
    const yaw = -c.psi - (c.vk || 0) * 0.012 - (c.spin > 0 ? c.spinDir * (1 - c.spin / 0.95) ** 0.7 * TAU * 2 : 0);
    if (c.mode === 'ground') { c.pos.copy(f.p).addScaledVector(f.r, c.d); a.copy(f.t); b.copy(f.u); const up = this.rise(c.s); if (up) { c.pos.addScaledVector(f.u, up); a.addScaledVector(f.u, this.T.book.high / (this.T.book.end - this.T.book.at)).normalize(); } }
    else { a.copy(c.vel).normalize(); b.copy(f.u); }
    e.crossVectors(a, b).normalize(); b.crossVectors(e, a).normalize(); m.makeBasis(e, b, a.negate()); q.setFromRotationMatrix(m); // the car looks down its own -z
    if (yaw) q.multiply((this._q2 ||= new Quaternion()).setFromAxisAngle(this._y ||= new Vector3(0, 1, 0), yaw));
    if (dt === 0) c.q.copy(q); else c.q.slerp(q, c.spin > 0 ? 1 : 1 - Math.exp(-(c.mode === 'air' ? 5 : 22) * dt));
  }
}
