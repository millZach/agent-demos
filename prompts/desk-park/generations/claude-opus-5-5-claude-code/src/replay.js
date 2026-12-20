// Replays. The recorder keeps the last minute of every joint of the hand and where the board was; a banked combo is cut out of it (a Tape).
// The player puts a tape back on the board and hand, moment by moment, through the cameras of edit.js. The skater is told what it was doing then, so particles and sounds follow by themselves.
import { Edit } from './edit.js';

const KEEP = 75 * 120; // rows
const LEAD = 1.2, TAIL = 0.9, LONGEST = 32; // seconds before the first trick and after the last one, and the most a tape holds
const STYLES = ['', 'fifty', 'five0', 'nose', 'board'];
// a row: board place 3 and turn 4, wheels, skater place 3, heading, speed, height followed, ground, pitch, turn off its heading, balance | in the air, manual, falling, rail, its style | arm place 3 and turn 4, then 4 for every bone
const SMOOTH = 18, FLAGS = 5, BODY = SMOOTH + FLAGS;

export class Recorder {
  constructor(board, hand, skater) {
    this.board = board; this.hand = hand; this.skater = skater;
    this.bones = Object.values(hand.bones); this.wide = BODY + 7 + this.bones.length * 4;
    this.rows = new Float32Array(KEEP * this.wide); this.times = new Float64Array(KEEP);
    this.n = 0; this.time = 0; this.from = 0; // rows so far, the clock, and the first row since the board last jumped from one place to another
    this.events = [];
  }

  /** What the board did, as it happens. */
  on(e) { this.events.push({ t: this.time, e }); if (this.events.length > 600) this.events.splice(0, 200); }
  /** The menu was open or the board was put somewhere else: what comes does not follow from what was. */
  gap() { this.from = this.n; }

  /** One step of the game. */
  take(dt) {
    this.time += dt;
    const { board, skater: k, rows, wide } = this, at = (this.n % KEEP) * wide, r = board.root, p = r.position, q = r.quaternion;
    if (this.n > this.from) { const b = ((this.n - 1) % KEEP) * wide; if (Math.hypot(p.x - rows[b], p.z - rows[b + 2]) > 0.04) this.gap(); }
    this.times[this.n % KEEP] = this.time;
    const rail = k.rail ? k.terrain.rails.indexOf(k.rail.r) : -1;
    rows.set([p.x, p.y, p.z, q.x, q.y, q.z, q.w, board.wheelAngle, k.pos.x, k.pos.y, k.pos.z, k.heading, k.speed, k.view, k.ground, k.pitchT, k.turnOff || 0, k.rail?.bal ?? 0,
      k.air ? 1 : 0, k.manual ? 1 : 0, k.fallT > 0 ? 1 : 0, rail, k.rail ? STYLES.indexOf(k.rail.style) : 0], at);
    const arm = this.hand.armature; let i = at + BODY;
    for (const v of [arm.position.x, arm.position.y, arm.position.z, arm.quaternion.x, arm.quaternion.y, arm.quaternion.z, arm.quaternion.w]) rows[i++] = v;
    for (const { quaternion: b } of this.bones) { rows[i++] = b.x; rows[i++] = b.y; rows[i++] = b.z; rows[i++] = b.w; }
    this.n++;
  }

  /** The combo that began at `since` (on this clock), up to now. done: what score.js says about it. song: what was playing, and where it had got to. */
  cut(since, done, song) {
    const { events, times, wide, rows } = this, first = Math.max(this.from, this.n - KEEP);
    if (this.n - first < 30) return null;
    const pop = events.findLast((q) => q.e.type === 'pop' && q.t <= since && since - q.t < 1.5)?.t ?? since; // a jump counts when it lands, but began earlier
    const last = events.findLast((q) => ['trick', 'grindEnd', 'manualEnd'].includes(q.e.type))?.t ?? this.time;
    const end = Math.min(this.time, last + TAIL), begin = Math.max(times[first % KEEP], pop - LEAD, end - LONGEST);
    let a = first, b = this.n; while (a < b - 1 && times[(a + 1) % KEEP] <= begin) a++; while (b > a + 1 && times[(b - 1) % KEEP] > end) b--;
    if (times[(b - 1) % KEEP] - times[a % KEEP] < 0.6) return null;
    const out = new Float32Array((b - a) * wide), when = new Float64Array(b - a), t0 = times[a % KEEP];
    for (let i = a; i < b; i++) { const f = (i % KEEP) * wide; out.set(rows.subarray(f, f + wide), (i - a) * wide); when[i - a] = times[i % KEEP] - t0; }
    const at = song?.song ? Math.max(0, song.at - (this.time - t0)) : 0;
    return new Tape(out, when, wide, events.filter((q) => q.t >= t0 && q.t <= end).map(({ t, e }) => ({ t: t - t0, e })), done, song?.song ? { song: song.song, at } : null);
  }
}

class Tape {
  constructor(rows, times, wide, events, done, song) { Object.assign(this, { rows, times, wide, events, done, song }); this.secs = times.at(-1); this._row = {}; }

  /** The row before this moment, and how far it is to the next one. */
  find(t) {
    const { times } = this; let lo = 0, hi = times.length - 1;
    while (hi - lo > 1) { const m = (lo + hi) >> 1; if (times[m] <= t) lo = m; else hi = m; }
    return [lo, hi, Math.min(1, Math.max(0, (t - times[lo]) / Math.max(1e-9, times[hi] - times[lo])))];
  }
  /** What the camera needs to know (edit.js). */
  at(t) {
    const [a, b, u] = this.find(t), { rows, wide } = this, v = (i) => rows[a * wide + i] + (rows[b * wide + i] - rows[a * wide + i]) * u;
    return { x: v(0), y: v(1), z: v(2), view: v(13), heading: v(11) };
  }
}

const turn = (rows, a, b, u, q) => { // between two turns, the short way round
  const s = rows[a] * rows[b] + rows[a + 1] * rows[b + 1] + rows[a + 2] * rows[b + 2] + rows[a + 3] * rows[b + 3] < 0 ? -u : u, w = 1 - u;
  q.set(rows[a] * w + rows[b] * s, rows[a + 1] * w + rows[b + 1] * s, rows[a + 2] * w + rows[b + 2] * s, rows[a + 3] * w + rows[b + 3] * s).normalize();
};

const FIELDS = ['heading', 'speed', 'view', 'ground', 'pitchT', 'turnOff', 'air', 'manual', 'fallT', 'rail'];

export class Player {
  /** api: board, hand, skater, camera, world(), fx(), lens() of the look, on(e, slow) for sounds, start(tape) when the film begins, aspect(). */
  constructor(api) { this.api = api; this.bones = Object.values(api.hand.bones); this.on = false; this.tape = null; this.kept = new WeakMap(); }

  open(tape) {
    const { board, skater: k } = this.api;
    if (!this.on) {
      this.real = { pos: k.pos.clone(), at: board.root.position.clone(), turn: board.root.quaternion.clone(), wheels: board.wheelAngle, rest: FIELDS.map((f) => k[f]) };
      this.on = true;
    }
    this.tape = tape; this.cut(); this.seek(0); this.api.start(tape);
  }

  /** Puts the board back where the player left it. The hand follows by itself. */
  close() {
    if (!this.on) return;
    const { board, skater: k } = this.api, r = this.real;
    k.pos.copy(r.pos); FIELDS.forEach((f, i) => { k[f] = r.rest[i]; });
    board.root.position.copy(r.at); board.root.quaternion.copy(r.turn); board.wheelAngle = r.wheels; board.roll(0); board.root.updateMatrixWorld(true);
    this.on = false; this.tape = null; this.slow = 1;
  }

  /** The film of this tape in the current shape, with the angles the player has put in. */
  cut(aspect = this.api.aspect()) {
    const t = this.edit ? this.t : 0;
    this.edit = new Edit(this.tape, this.api.skater.terrain, aspect, this.api.lens(), this.kept.get(this.tape));
    this.s = this.edit.filmAt(t);
  }
  /** Another angle for the shot that is on. */
  next() { const g = this.edit.next(this.shot); this.kept.set(this.tape, this.edit.kept); return g; }

  get secs() { return this.edit.secs; }

  /** To this moment of the film, without what happened on the way. */
  seek(s) { this.s = Math.max(0, Math.min(this.edit.secs, s)); this.t = this.edit.tapeAt(this.s); this.held = 0; this._put(this.t); this._shoot(0); }

  /** dt seconds of film. Returns false when it is over. tell(e, slow): what the board did in them. */
  step(dt, tell = this.api.on) {
    if (this.s >= this.edit.secs) { this.api.skater.speed = 0; this.api.skater.rail = null; this._shoot(dt); return false; }
    const from = this.t;
    this.s = Math.min(this.edit.secs, this.s + dt); this.t = this.edit.tapeAt(this.s); this.slow = Math.min(1, this.edit.speedAt(this.t));
    this._put(this.t);
    for (const { t, e } of this.tape.events) if (t > from && t <= this.t) { this.api.fx()?.on(e); tell?.(e, this.slow); }
    this._shoot(this.t - from);
    return true;
  }

  /** The same for the ears only (clip.js): no camera, no particles. tell(e, slow) and then rolling(slow), with the skater as it was then. */
  listen(dt, tell, rolling) {
    const from = this.t;
    this.s = Math.min(this.edit.secs, this.s + dt); this.t = this.edit.tapeAt(this.s); this._put(this.t);
    const slow = Math.min(1, this.edit.speedAt(this.t));
    for (const { t, e } of this.tape.events) if (t > from && t <= this.t) tell(e, slow);
    rolling(slow);
  }

  /** Plays it round and round, with a moment's rest at the end. */
  play(dt) { if (!this.step(dt) && (this.held += dt) > 0.9) { this.seek(0); this.api.start(this.tape); } }

  _shoot(dt) {
    const { api } = this;
    this.shot = this.edit.aim(api.camera, this.t, this.s); api.camera.updateMatrixWorld();
    api.world().update(api.board, dt); api.fx()?.update(dt);
  }

  _put(t) {
    const { board, hand, skater: k } = this.api, { tape } = this, { rows, wide } = tape, [i, j, u] = tape.find(t), a = i * wide, b = j * wide, v = (n) => rows[a + n] + (rows[b + n] - rows[a + n]) * u, flag = (n) => rows[b + n];
    board.root.position.set(v(0), v(1), v(2)); turn(rows, a + 3, b + 3, u, board.root.quaternion);
    board.wheelAngle = v(7); board.roll(0); board.root.updateMatrixWorld(true);
    k.pos.set(v(8), v(9), v(10)); k.heading = v(11); k.speed = v(12); k.view = v(13); k.ground = v(14); k.pitchT = v(15); k.turnOff = v(16);
    k.air = !!flag(18); k.manual = flag(19) ? REST : null; k.fallT = flag(20);
    k.rail = flag(21) >= 0 ? { r: k.terrain.rails[flag(21)], style: STYLES[flag(22)], bal: v(17) } : null;
    const arm = hand.armature; arm.position.set(v(BODY), v(BODY + 1), v(BODY + 2)); turn(rows, a + BODY + 3, b + BODY + 3, u, arm.quaternion);
    this.bones.forEach((bone, n) => turn(rows, a + BODY + 7 + n * 4, b + BODY + 7 + n * 4, u, bone.quaternion));
    arm.updateMatrixWorld(true); hand.wrist.copy(arm.position);
  }
}
const REST = {}; // only that it is in a manual matters to whoever looks

/** The last combo, and the best one since the page was opened. */
export class Shelf {
  constructor() { this.last = this.best = null; }
  add(tape) { if (!tape) return; this.last = tape; if (!this.best || tape.done.value > this.best.done.value) this.best = tape; }
}
