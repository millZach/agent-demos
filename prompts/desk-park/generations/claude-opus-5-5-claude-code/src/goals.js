// The goals: one trick at one place each. The player ticks the ones to try on the menu's goals page and does them in their own time.
// Knows what counts and when it has happened. What the player sees while skating is in goalview.js.
import { earned } from './decks.js';

// Where things are. mark: where its arrow hangs (x, z), out of the way of the board and on the far side of the piece from the camera as it is usually ridden.
// rail: the middle of the rail it is about. gap: a named gap of the park. box: the top of something to ride over (x0, x1, z0, z1).
// off: something to jump off (x0, x1, z0, z1): the board leaves the ground on it and lands clear of it.
const SPOTS = {
  stairs: { mark: [-0.03, 0.39], gap: 'Four Stair' },
  handrail: { mark: [-0.03, 0.39], rail: [-0.031, 0.265] },
  curb: { mark: [-0.05, 0.505], rail: [-0.05, 0.455] },
  flat: { mark: [0.65, 0.505], rail: [0.65, 0.455] },
  pyramid: { mark: [-0.42, 0.378], gap: 'Over the Pyramid' },
  laptop: { mark: [-0.27, -0.03], off: [-0.43, -0.1, -0.29, -0.06] },
  table: { mark: [1.06, -0.32], gap: 'Desk to Table' },
  set: { mark: [0.64, -0.35], gap: 'Big Set' },
  setrail: { mark: [0.64, -0.35], rail: [0.42, -0.333] },
  setledge: { mark: [0.64, -0.35], rail: [0.558, -0.3335] },
  sill: { mark: [0.275, -0.5], gap: 'Sill Drop' },
  sillledge: { mark: [-0.23, -0.53], rail: [-0.23, -0.468] },
  keyboard: { mark: [-0.18, -0.6], box: [-0.36, 0, -0.78, -0.62] },
  cable: { mark: [0.78, -0.665], rail: [0.78, -0.6] },
  window: { mark: [1.07, -0.825], gap: 'Window Drop' },
  ruler: { mark: [1.77, 0.39], rail: [1.77, 0.33] },
};

// level 1 to 3: how hard. act: what to do, at: where.
// trick: this one (any if not given). style: this grind (any if not given). far: metres of it in one go. onto: the trick it has to be landed with.
export const GOALS = [
  { id: 'jump-stairs', level: 1, act: 'Jump', at: 'the four stair', spot: 'stairs' },
  { id: 'grind-curb', level: 1, act: 'Grind', at: 'the front curb', spot: 'curb' },
  { id: 'slide-curb', level: 1, act: 'Boardslide', at: 'the front curb', spot: 'curb', style: 'board' },
  { id: 'grind-flat', level: 1, act: 'Grind', at: 'the flat rail', spot: 'flat' },
  { id: 'jump-pyramid', level: 1, act: 'Jump', at: 'the pyramid', spot: 'pyramid' },
  { id: 'jump-sill', level: 1, act: 'Jump', at: 'off the sill', spot: 'sill' },
  { id: 'jump-table', level: 1, act: 'Jump', at: 'desk to table', spot: 'table' },
  { id: 'grind-ruler', level: 1, act: 'Grind', at: 'the ruler', spot: 'ruler' },
  { id: 'flip-stairs', level: 2, act: 'Kickflip', at: 'the four stair', spot: 'stairs', trick: 'kickflip' },
  { id: 'grind-handrail', level: 2, act: 'Grind', at: 'the stair rail', spot: 'handrail' },
  { id: 'flip-laptop', level: 2, act: 'Kickflip', at: 'off the laptop', spot: 'laptop', trick: 'kickflip' },
  { id: 'heel-pyramid', level: 2, act: 'Heelflip', at: 'the pyramid', spot: 'pyramid', trick: 'heelflip' },
  { id: 'nose-curb', level: 2, act: 'Nosegrind', at: 'the front curb', spot: 'curb', style: 'nose' },
  { id: 'shove-sill', level: 2, act: 'Shove-it', at: 'off the sill', spot: 'sill', trick: 'shove' },
  { id: 'manual-keys', level: 2, act: 'Manual', at: 'the keyboard', spot: 'keyboard', far: 0.16 },
  { id: 'grind-cable', level: 2, act: 'Grind', at: 'the cable', spot: 'cable' },
  { id: 'slide-ruler', level: 2, act: 'Boardslide', at: 'the ruler', spot: 'ruler', style: 'board' },
  { id: 'flip-curb', level: 3, act: 'Kickflip', at: 'onto the front curb', spot: 'curb', onto: 'kickflip' },
  { id: 'flip-set', level: 3, act: 'Kickflip', at: 'the big stairs', spot: 'set', trick: 'kickflip' },
  { id: 'grind-setrail', level: 3, act: 'Grind', at: 'the big handrail', spot: 'setrail' },
  { id: 'five0-setledge', level: 3, act: '5-0', at: 'the big ledge', spot: 'setledge', style: 'five0' },
  { id: 'long-sill', level: 3, act: 'Grind 50 cm', at: 'of the sill ledge', spot: 'sillledge', far: 0.5 },
  { id: 'tre-table', level: 3, act: '360 flip', at: 'desk to table', spot: 'table', trick: 'tre' },
  { id: 'flip-window', level: 3, act: 'Kickflip', at: 'sill to table', spot: 'window', trick: 'kickflip' },
].map((g) => ({ ...g, text: `${g.act} ${g.at}`, points: g.level * 1000, ...SPOTS[g.spot] }));

export const byId = (id) => GOALS.find((g) => g.id === id);
export const MOST = 6; // goals at a time

const within = (b, x, z) => x > b[0] && x < b[1] && z > b[2] && z < b[3];
const HOLD = 0.3; // seconds on a rail before it counts as a grind

/** Watches the board and says which of the goals it is given have just been done. */
export class Watch {
  constructor(skater) { this.skater = skater; this.goals = []; this.clear(); }
  clear() { this.t = 0; this.trick = this.grind = this.manual = this.from = null; this.got = []; }

  _railAt(x, z) {
    let best = null, near = 0.03;
    for (const r of this.skater.terrain.rails) {
      const ax = r.b[0] - r.a[0], az = r.b[1] - r.a[1], u = Math.min(1, Math.max(0, ((x - r.a[0]) * ax + (z - r.a[1]) * az) / (ax * ax + az * az)));
      const d = Math.hypot(x - r.a[0] - ax * u, z - r.a[1] - az * u);
      if (d < near) { near = d; best = [(r.a[0] + r.b[0]) / 2, (r.a[1] + r.b[1]) / 2]; }
    }
    return best;
  }
  _hit(test) { for (const g of this.goals) if (!this.got.includes(g) && test(g)) this.got.push(g); }

  /** Something the board did (see skate.js). A trick, the gap it cleared and the rail it landed on are told in the same step. */
  on(e) {
    if (e.type === 'pop') this.from = { x: e.x, z: e.z };
    else if (e.type === 'trick') {
      this.trick = { key: e.key, t: this.t }; const a = this.from;
      if (a && !this.skater.rail) this._hit((g) => g.off && (!g.trick || g.trick === e.key) && within(g.off, a.x, a.z) && !within(g.off, e.x, e.z));
    }
    else if (e.type === 'gap' && this.trick?.t === this.t) this._hit((g) => g.gap === e.name && (!g.trick || g.trick === this.trick.key));
    else if (e.type === 'grind') {
      const same = this.grind, fresh = this.trick?.t === this.t ? this.trick.key : '';
      this.grind = { mid: this._railAt(e.x, e.z), style: e.style, t: 0, x: same?.x ?? e.x, z: same?.z ?? e.z, onto: same?.onto ?? fresh };
    } else if (e.type === 'manual') this.manual = { x: e.x, z: e.z, far: 0 };
    else if (e.type === 'grindEnd') this.grind = null;
    else if (e.type === 'manualEnd') this.manual = null;
    else if (e.type === 'bail' || e.type === 'fall') this.grind = this.manual = this.trick = null;
  }

  /** The goals done in this step. */
  update(dt) {
    const p = this.skater.pos, R = this.grind, M = this.manual;
    this.t += dt;
    if (R?.mid) {
      R.t += dt;
      const far = Math.hypot(p.x - R.x, p.z - R.z);
      if (R.t >= HOLD) this._hit((g) => g.rail && Math.hypot(g.rail[0] - R.mid[0], g.rail[1] - R.mid[1]) < 0.03 && (!g.style || g.style === R.style) && (!g.onto || g.onto === R.onto) && (!g.far || far >= g.far));
    }
    if (M) {
      const step = Math.hypot(p.x - M.x, p.z - M.z); M.x = p.x; M.z = p.z;
      for (const g of this.goals) if (g.box && within(g.box, p.x, p.z)) { M.far += step; if (M.far >= g.far) this._hit((o) => o === g); }
    }
    return this.got.splice(0);
  }
}

const read = (key) => { try { const ids = JSON.parse(localStorage.getItem(key)); return Array.isArray(ids) ? ids.filter((id) => byId(id)) : []; } catch { return []; } };
const write = (key, ids) => localStorage.setItem(key, JSON.stringify([...ids]));

/** The player's own: which are ticked to try, and which have ever been done. Both are remembered. */
export class Goals {
  /** listeners get f(what, data): picks (they changed), goal ({ goal, first, decks: earned by it, left: how many are still ticked }). */
  constructor(skater, score) {
    this.score = score; this.watch = new Watch(skater); this.listeners = [];
    this.done = new Set(read('fb.goals')); this.picks = new Set(read('fb.picks').slice(0, MOST));
    this.watch.goals = this.list;
  }
  get list() { return GOALS.filter((g) => this.picks.has(g.id)); }
  _tell(what, data) { for (const f of this.listeners) f(what, data); }

  /** Tick it, or take the tick away. False if there is no room for another. */
  toggle(id) {
    if (!this.picks.delete(id)) { if (this.picks.size >= MOST) return false; this.picks.add(id); }
    this._picked(); return true;
  }
  _picked() { write('fb.picks', this.picks); this.watch.goals = this.list; this._tell('picks'); }

  on(e) { this.watch.on(e); }
  update(dt) {
    for (const goal of this.watch.update(dt)) {
      const first = !this.done.has(goal.id), before = this.done.size;
      this.done.add(goal.id); write('fb.goals', this.done); this.score.award(goal.points);
      this.picks.delete(goal.id); this._picked();
      this._tell('goal', { goal, first, decks: earned(before, this.done.size), left: this.picks.size });
    }
  }
}
