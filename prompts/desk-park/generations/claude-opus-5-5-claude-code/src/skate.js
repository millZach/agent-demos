// The playable board: free roaming over a height map, with assisted tricks.
// It moves the board and says where the two fingertips are; the hand is solved from those every frame (rider.js).
import * as THREE from 'three';

const DEG = Math.PI / 180;
const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
const clamp01 = (x) => clamp(x, 0, 1);
const smooth = (x) => { x = clamp01(x); return x * x * (3 - 2 * x); };
const lerp = (a, b, t) => a + (b - a) * t;

/** Value of a keyframed track at time t. keys: [[time, value, ease?], ...]; ease 'in' | 'out' | 'lin' | default smooth. */
function track(t, keys) {
  if (t <= keys[0][0]) return keys[0][1];
  for (let i = 1; i < keys.length; i++) {
    if (t <= keys[i][0]) {
      const [t0, v0] = keys[i - 1];
      const [t1, v1, ease] = keys[i];
      let k = (t - t0) / (t1 - t0);
      if (ease === 'in') k = k * k;
      else if (ease === 'out') k = 1 - (1 - k) * (1 - k);
      else if (ease !== 'lin') k = smooth(k);
      return lerp(v0, v1, k);
    }
  }
  return keys[keys.length - 1][1];
}

const GRAVITY = 7.5; // a touch floatier than real life so the air time can be read
const POP = 0.16; // seconds from the start of a trick to the moment the tail snaps down
const VMAX = 0.52; // metres a second, about as fast as a hand pushes a fingerboard
const TURN = 2.3; // radians a second at full lock
const STEP = 0.0024; // the tallest bump the wheels roll over
const SLOPE = 2.6; // how hard a slope pulls, metres a second squared (well under real gravity)
const SEEK_STEP = 90; // height look-ups in one step of the search for a way out: a phone must not stall on it
const AUTO_HOP = 0.021; // the board hops kerbs up to this tall by itself
const MAX_RISE = 0.05; // the tallest thing a timed pop will carry it onto
const LIFT_T = 0.06; // seconds between starting a pop and leaving the ground
const HANGER = 0.003; // underside of the trucks above the bottom of the wheels
const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));
const UNDER = [-0.02, -0.016, -0.012, -0.008, -0.004, 0.004, 0.008, 0.012, 0.016, 0.02]; // where the underside of the deck is checked, along the board
/** Tricks a swipe can ask for: full turns about the board's length (roll) and half turns flat under the hand (yaw). */
export const TRICKS = {
  kickflip: { name: 'Kickflip', roll: 1, yaw: 0, end: 0.72 },
  heelflip: { name: 'Heelflip', roll: -1, yaw: 0, end: 0.72 },
  shove: { name: 'Shove-it', roll: 0, yaw: 1, end: 0.7 },
  tre: { name: '360 flip', roll: 1, yaw: 2, end: 0.82 },
};
/** Ways to ride a rail. yaw: turned across it; tilt: the leading end up (+) or down (-); hard: how quickly it tips over. */
export const GRINDS = {
  fifty: { name: '50-50', yaw: 0, tilt: 0, hard: 1 },
  five0: { name: '5-0', yaw: 0, tilt: 13 * DEG, hard: 1.25 },
  nose: { name: 'Nosegrind', yaw: 0, tilt: -13 * DEG, hard: 1.25 },
  board: { name: 'Boardslide', yaw: Math.PI / 2, tilt: 0, hard: 1.1 },
};
// Balance on a rail: a lean from -1 (falling off to the left) to 1 (to the right) that grows by itself, faster the longer the grind, until the thumb pushes it back.
const TIP = 1.5, PUSH = 3.4, SWAY = 0.3, LEAN = 18 * DEG; // how fast it grows, how hard a full thumb pushes, how much it sways by itself, how far over the board is at 1
const PICK = 0.45; // seconds after landing on a rail in which a sideways thumb asks for a boardslide; after that it is balance
const GRIND_V = 0.27; // metres a second a grind settles to: metal on metal drags, and there has to be time to balance
const CLEAR = [0.0007, 0.0015, 0.0025, 0.004, 0.006, 0.0085, 0.012, 0.016]; // how far off the nearest clear spot may be
const MANUAL = 11 * DEG; // how far the nose is held up in a manual
export const VOID = -1; // height reported where there is no desk

/** Flat desk used when no park is loaded. */
export function flatTerrain(halfX = 1.15, halfZ = 0.65) {
  return {
    height: (x, z) => (Math.abs(x) > halfX || Math.abs(z) > halfZ ? VOID : 0),
    rails: [],
    spawn: { x: 0, z: 0, heading: Math.PI / 2 },
  };
}

export class Skater {
  constructor(board, rider, terrain) {
    this.board = board;
    this.rider = rider;
    this.terrain = terrain;
    this.deckPts = []; // the underside of the deck, a point every 4 mm along and 2 mm across (a rail is thin), the rim included
    for (let x = -13; x <= 13.01; x += 13 / 6) for (let z = -46; z <= 46; z += 4) {
      const past = Math.abs(z) - 34; if (past > 0 && Math.hypot(x, past) > 13.6) continue;
      this.deckPts.push([x / 1000, z / 1000, board.topHeight(x / 1000, z / 1000) - board.info.thickness + 0.0004]);
    }
    this.home = { index: rider.contact.index.clone(), middle: rider.contact.middle.clone() };
    this._ci = this.home.index.clone();
    this._cm = this.home.middle.clone();
    // what the player is asking for; pop and flick are one-shot
    // lean is the raw stick, up and down, for choosing how to ride a rail; flick is a key of TRICKS
    this.input = { throttle: 0, steer: 0, lean: 0, crouch: 0, pop: false, popPower: 0.5, flick: '' };
    this.rate = 1;
    this.stats = { speed: 0, height: 0, last: '', tricks: 0, lands: 0, grind: false, air: false };
    // what just happened, oldest first; whoever reads them empties the list. All carry x, y, z.
    //   pop { flip, power } - land { impact, grind, name, drop } - trick { key, name, peak } (landed clean, asked for by the player) - gap { name, points }
    //   grind { style, name, kind } (also when the style changes) - grindEnd { secs } - manual - manualEnd { secs } - knock { impact } - bail - fall
    this.events = [];
    this.pos = new THREE.Vector3();
    this.safe = { x: 0, z: 0, heading: 0, t: 0 };
    this.manualN = 0; // manuals so far in this combo: each one is harder to hold (score.js clears it)
    this.assist = true; // timed pops, kerb hops, late-pop lift and the pull toward rails
    this.respawn(terrain.spawn);
  }

  /** How many points of the deck's underside are inside something with the board here (it stops counting past most), and in this.deep by how much the deepest is. */
  _inside(x, z, most = 999) {
    const b = this.board.info, t = this.terrain, po = this.pitchOff, h0 = this.heading + (this.rail ? this.turnOff : 0), s = Math.sin(h0), c = Math.cos(h0);
    const sp = Math.sin(this.pitchT + po), cp = Math.cos(this.pitchT + po), sr = Math.sin(this.rollT), cr = Math.cos(this.rollT);
    const y = this.pos.y + b.axles.truck_f[1] * Math.abs(Math.sin(po)) + b.wheelRadius * (1 - Math.cos(po)); // as _apply puts it
    let n = 0; this.deep = 0;
    for (const [px, pz, h] of this.deckPts) {
      const up = px * sr + h * cr, lx = px * cr - h * sr, lz = pz * cp + up * sp; // tipped about the ground under the board, so the deck also moves sideways
      const d = t.height(x + lx * c + lz * s, z - lx * s + lz * c) - (y + up * cp - pz * sp);
      if (d > 0) { if (++n > most) return n; if (d > this.deep) this.deep = d; }
    }
    return n;
  }

  /**
   * The wheels decide where the board can roll; this keeps the rest of the deck out of things. With a nose swung into a wall or a corner brushing a ramp
   * the board is drawn off it, the shortest way; with no way clear (a low rail under the deck) it is drawn up on top. Only the picture moves, this.aside
   * and this.onTop: the riding never knows, as a board that is really pushed about here gets jammed in corners.
   */
  _keepClear(dt, on) {
    const { aside, pos } = this; let lift = 0, out = false;
    // sideways on a rail it leans onto whatever is beside it (the platform behind a coping): the low end rests there and the rest comes up
    if (this.rail && this.rail.style === 'board' && this._inside(pos.x, pos.z) && this.deep < 0.016) lift = this.deep;
    const n0 = on ? this._inside(pos.x, pos.z) : 0;
    if (n0) {
      const deep = this.deep, over = this._support(pos.x, pos.z, this.heading).out;
      const stands = (x, z) => { const g = this._support(x, z, this.heading); return g.out <= over && g.y < pos.y + 0.002 && (this.air || g.y > pos.y - 0.004); };
      out = true;
      // a new way is looked for when the spot where it is drawn no longer does, and at most every third step
      const clear = !this._inside(pos.x + aside.x, pos.z + aside.z, 0);
      if (!clear && (this.asideN = (this.asideN + 1) % 3) === 0) {
        let way = null, least = n0;
        for (const r of CLEAR) {
          let best = -9;
          for (let k = 0; k < 16; k++) {
            const ux = Math.cos(k * Math.PI / 8), uz = Math.sin(k * Math.PI / 8), near = ux * aside.x + uz * aside.z; // of the ways equally far, the one nearest to where it is drawn
            const n = this._inside(pos.x + ux * r, pos.z + uz * r, least);
            if (n > least || (n === least && (n || near <= best)) || !stands(pos.x + ux * r, pos.z + uz * r)) continue;
            least = n; best = near; way = [ux * r, uz * r];
          }
          if (way && !least) break;
        }
        this.asideTo = way && least < n0 * 0.6 ? way : null;
      } else if (clear) this.asideTo = [aside.x, aside.z];
      if (!this.asideTo && !this.air && deep < 0.016) lift = deep;
    }
    if (out && this.asideTo) {
      const dx = this.asideTo[0] - aside.x, dz = this.asideTo[1] - aside.z, far = Math.hypot(dx, dz), step = far ? Math.min(1, (0.6 * dt) / far) : 0;
      aside.x += dx * step; aside.z += dz * step;
    } else { const back = Math.exp(-dt * 5); aside.x *= back; aside.z *= back; } // out fast, home gently
    this.onTop += (lift - this.onTop) * (1 - Math.exp(-dt * (lift > this.onTop ? 60 : 14)));
  }

  _event(type, more = {}) { this.events.push({ type, x: this.pos.x, y: this.pos.y, z: this.pos.z, ...more }); }

  respawn(s) {
    this.pos.set(s.x, 0, s.z);
    this.heading = s.heading;
    this.speed = 0; this.vy = 0; this.air = false; this.trick = null;
    this.pitchT = 0; this.rollT = 0; this.landK = 0; this.sinceLand = 9; this.fallT = 0; this.offY = 0; this.airT = 0; this.wish = null; this.pitchOff = 0; this.turnOff = 0; this.pushT = 0; this.want = 1; this.backT = 0; this.backTurn = 0; this.hung = false; this.glanced = 0; this.unjam = 0; this.unjamKick = 0; this.beachT = 0; this.hangT = 0; this.knockT = 9; this.free = null; this.freeWait = 0; this.seeks = { near: null, wide: null }; this.slip = null; this.onTop = 0; this.aside = { x: 0, z: 0 }; this.asideTo = null; this.asideN = 2; this.stay = { x: s.x, z: s.z, h: s.heading, t: 0 };
    this.apex = 0; this.leap = false; this.tookOff = { x: s.x, z: s.z }; this.rail = null; this.railWait = 0; this.drift = 0; this.manual = null; this.manTilt = 0;
    const g = this._support(this.pos.x, this.pos.z, this.heading);
    this.pos.y = Math.max(0, g.y);
    this.ground = this.view = this.pos.y; // view: the height the camera follows, held steady over a gap
    this._apply(0, 0, 0);
  }

  /** Where the board would rest at this spot: height, slope along and across, and what is holding it up. */
  _support(x, z, heading) {
    const b = this.board.info, t = this.terrain;
    const s = Math.sin(heading), c = Math.cos(heading);
    // board space (lx across, lz along with the nose at -z) to the world
    const H = (lx, lz) => t.height(x + lx * c + lz * s, z - lx * s + lz * c);
    const ax = b.axles.truck_f[1], wx = b.wheelX, half = b.length / 2 - 0.003;
    const fl = H(-wx, -ax), fr = H(wx, -ax), rl = H(-wx, ax), rr = H(wx, ax);
    // a truck catches anything under its whole width, not just under the middle of the board (a pencil is thin)
    const across = (lz) => Math.max(H(-0.008, lz), H(-0.004, lz), H(0, lz), H(0.004, lz), H(0.008, lz));
    const tf = across(-ax) - HANGER, trr = across(ax) - HANGER;
    const centre = across(0);
    const wheelsF = Math.max(fl, fr), wheelsR = Math.max(rl, rr);
    // an end hanging over an edge can only droop so far before the deck rests on the edge
    const lo = Math.max(wheelsF, wheelsR, tf, trr) - 0.025;
    const front = Math.max(wheelsF, tf, lo), rear = Math.max(wheelsR, trr, lo);
    const truckF = tf > wheelsF + 0.001, truckR = trr > wheelsR + 0.001;
    // anything standing up under the deck between the trucks (a rail it came down across) holds the deck up
    const tiltPer = (front - rear) / (2 * ax); // how much higher the deck sits toward the nose, per metre
    let under = centre, deck = centre;
    for (const lz of UNDER) {
      const h = Math.max(H(-0.008, lz), H(0, lz), H(0.008, lz));
      under = Math.max(under, h); deck = Math.max(deck, h + lz * tiltPer);
    }
    const belly = deck - b.deckBottom; // the lowest the middle of the board can sit
    let y = Math.max((front + rear) / 2, belly);
    let pitch = Math.atan2(front - rear, 2 * ax);
    let onTrucks = truckF && truckR;
    let roll = onTrucks ? 0 : clamp(Math.atan2(Math.max(fr, rr) - Math.max(fl, rl), 2 * wx), -0.5, 0.5);
    let slip = 0;
    // one end on a flat top and the middle of the board over it too: it sits level up there, the other end hanging off
    const hiTruck = front >= rear ? truckF : truckR;
    const top = centre - (hiTruck ? HANGER : 0);
    if (top - (front + rear) / 2 > STEP / 2 + 0.0002 && Math.abs(Math.max(front, rear) - top) < 0.003) {
      y = top; pitch = 0; onTrucks = hiTruck;
      if (onTrucks) roll = 0;
    }
    // one side up on a ledge: level if the middle is up there too, otherwise it slides off toward the low side
    const left = Math.max(fl, rl), right = Math.max(fr, rr);
    if (!onTrucks && Math.abs(right - left) > 2 * STEP) {
      if (Math.abs(Math.max(left, right) - centre) < 0.003) roll = 0;
      else if (Math.abs(Math.min(left, right) - centre) < 0.003) { slip = right > left ? -1 : 1; y = Math.min(y, (left + right) / 2); }
    }
    return {
      y, front, rear, centre, pitch, roll, onTrucks, slip,
      propped: Math.abs(front - rear) > 0.008 && centre - Math.min(front, rear) < 0.0025, // one end up on a ledge, the middle not there yet
      points: [fl, fr, rl, rr, tf, trr, belly], // what each wheel, each truck and the belly of the deck would rest on
      under, beached: belly > (front + rear) / 2 + 0.003, // hung up across something, wheels off the ground
      truckF, truckR,
      // the two ends of the deck, across their width
      nose: Math.max(H(-0.01, -half), H(0, -half), H(0.01, -half)), tail: Math.max(H(-0.01, half), H(0, half), H(0.01, half)),
      solid: Math.min(fl, fr, rl, rr) > VOID + 0.5,
      out: (fl < -0.5) + (fr < -0.5) + (rl < -0.5) + (rr < -0.5), // wheels past the edge of the park
    };
  }

  /** True when moving to this pose would push a wheel, a truck or an end of the deck into something it cannot roll over. */
  _blocked(x, z, heading, y, pitch, travelled, dir = 0) {
    const b = this.board.info;
    // look a little way ahead, so a slow board meets a wall as a wall and not as a very short ramp
    const PROBE = 0.0025;
    const g = this._support(x - Math.sin(heading) * PROBE * dir, z - Math.cos(heading) * PROBE * dir, heading);
    const ax = b.axles.truck_f[1], sp = Math.sin(pitch);
    const reach = travelled + (dir ? PROBE : 0);
    const lim = Math.max(STEP, reach * 1.45); // slopes up to about 55 degrees are rideable
    // each wheel and truck starts from whatever it stands on now, or from where the pose holds it if it hangs in the air
    const here = this._support(this.pos.x, this.pos.z, this.heading), now = here.points;
    // the hand does not push it off the desk: no wheel may go over the edge, here or just ahead
    if (g.out > here.out || (dir && this._support(x, z, heading).out > here.out)) return true;
    const yf = y + ax * sp, yr = y - ax * sp;
    const at = [yf, yf, yr, yr, yf, yr, y];
    // come down across a rail and hung up on it, the hand drags it on over: the thing it sits on does not stop its own wheels
    const pass = this.hung && here.beached ? here.under + 0.002 : -9;
    // going up steps slowly, the leading wheels get up first: the hand then drags the trailing wheels up the same low kerbs
    const trail = dir > 0 ? [2, 3, 5] : dir < 0 ? [0, 1, 4] : [];
    const leadUp = dir > 0 ? Math.max(now[0], now[1]) : Math.max(now[2], now[3]);
    for (let i = 0; i < 7; i++) {
      if (i < 6 && g.points[i] <= pass) continue;
      let drag = trail.includes(i) && leadUp - now[i] > 0.004 && g.points[i] <= leadUp + 0.001 ? AUTO_HOP : 0;
      // came down with only the leading truck on a rail: the trailing truck follows it up onto the rail
      if ((i === 5 && dir > 0 && here.truckF) || (i === 4 && dir < 0 && here.truckR)) drag = Math.max(drag, 0.012);
      if (g.points[i] - Math.max(at[i], now[i]) > lim + drag) return true;
    }
    // the ends of the deck reach things the wheels have not got to yet
    const tip = b.deckBottom + b.noseTipRise, half = b.length / 2 - 0.003;
    const sn = Math.sin(pitch + this.pitchOff); // the nose comes up as a pop starts
    if (dir > 0 && g.nose - (y + half * sn + tip) > 0.0005 + reach * 1.45) return true;
    if (dir < 0 && g.tail - (y - half * sp + tip) > 0.0005 + reach * 1.45) return true;
    return false;
  }

  /**
   * Wedged: the nearest pose, a short lift away, from which the board can roll off one way or the other, as { x, z, heading }, or null.
   * All four wheels on the park there, at about the height it stands now. wide: further off, as much as 12 cm lower, and it must roll the way it is pushed.
   * A generator: it looks at thousands of poses, so it stops for breath every SEEK_STEP height look-ups and goes on at the next step (see _seek).
   */
  *_wayFree(wide = false) {
    const { x, z } = this.pos, h0 = this.heading, y = this.pos.y, STEPS = wide ? 16 : 8, D = 0.003;
    const [far, apart, turns, down] = wide ? [0.072, 0.006, [0, 0.4, -0.4, 0.8, -0.8, 1.2, -1.2], 0.12] : [0.028, 0.004, [0, 0.12, -0.12, 0.25, -0.25, 0.4, -0.4], 0.012];
    const ways = wide ? [this.want] : [this.want, -this.want];
    let cost = 0;
    for (let r = wide ? apart : 0; r <= far + 1e-6; r += apart) for (let k = 0; k < (r ? 16 : 1); k++) for (const turn of turns) {
      if (cost > SEEK_STEP) { cost = 0; yield; }
      const px = x + Math.cos(k * Math.PI / 8) * r, pz = z + Math.sin(k * Math.PI / 8) * r, h = h0 + turn;
      const g = this._support(px, pz, h); cost++;
      if (g.out || g.beached || g.y - y > 0.012 || y - g.y > down || (wide && g.onTrucks) || Math.abs(g.roll) > 0.15 || Math.abs(g.pitch) > 0.5) continue;
      for (const dir of ways) {
        const sx = this.pos.x, sz = this.pos.z, sh = this.heading;
        this.pos.x = px; this.pos.z = pz; this.heading = h;
        let py = g.y, pp = g.pitch, n = 0;
        for (; n < STEPS; n++) {
          const nx = this.pos.x - Math.sin(h) * D * dir, nz = this.pos.z - Math.cos(h) * D * dir;
          cost += 4;
          if (this._blocked(nx, nz, h, py, pp, D, dir)) break;
          this.pos.x = nx; this.pos.z = nz;
          const at = this._support(nx, nz, h); py = at.y; pp = at.pitch;
        }
        this.pos.x = sx; this.pos.z = sz; this.heading = sh;
        if (n === STEPS) return { x: px, z: pz, heading: h, t: 0, y0: y, y: g.y, wide };
      }
    }
    return null;
  }

  /** One step's worth of the search above. Started before its answer is needed, so that it is ready in time. Returns { done, way }. */
  _seek(wide) {
    const k = wide ? 'wide' : 'near';
    let s = this.seeks[k];
    if (!s || s.want !== this.want) s = this.seeks[k] = { gen: this._wayFree(wide), want: this.want, done: false, way: null };
    if (!s.done) { const r = s.gen.next(); if (r.done) { s.done = true; s.way = r.value; } }
    return s;
  }

  /** The board is lifted to the spot the search found, from wherever it is now. */
  _liftTo(s) {
    if (s.way) { s.way.y0 = this.pos.y; this.free = s.way; if (s.way.wide) this.stay.t = 0; }
    this.seeks[s === this.seeks.wide ? 'wide' : 'near'] = null;
  }

  /** Half over the edge of the park: the shortest way to a spot with all four wheels on it again, as [x, z], or null if there is none close by. */
  _homeWay() {
    for (let r = 0.004; r <= 0.06; r += 0.004) {
      let best = null, low = 9;
      for (let k = 0; k < 16; k++) {
        const dx = Math.cos(k * Math.PI / 8), dz = Math.sin(k * Math.PI / 8), g = this._support(this.pos.x + dx * r, this.pos.z + dz * r, this.heading);
        if (g.out === 0 && g.y < low) { low = g.y; best = [dx, dz]; }
      }
      if (best) return low < this.pos.y + 0.02 ? best : null;
    }
    return null;
  }

  /** In the air: null if this move is clear, otherwise the height the board would need to be at to clear what it is flying into. */
  _airHit(nx, nz, dir = 1) {
    const b = this.board.info, y = this.pos.y;
    const a = this._support(this.pos.x, this.pos.z, this.heading), g = this._support(nx, nz, this.heading);
    if (g.out > a.out && !this.leap) return -1; // the edge of the desk, unless this jump clears the gap
    let need = null;
    for (let i = 0; i < 7; i++) if (g.points[i] - y > STEP && a.points[i] - y <= STEP) need = Math.max(need ?? -9, g.points[i] + 0.002);
    // the ends of the deck, tipped by whatever the trick is doing
    const half = b.length / 2 - 0.003, tilt = half * Math.sin(this.pitchT + this.pitchOff);
    const tip = b.deckBottom + b.noseTipRise + 0.001;
    if (dir >= 0 && g.nose > y + tip + tilt && a.nose <= y + tip + tilt) need = Math.max(need ?? -9, g.nose - tip - tilt + 0.002);
    if (dir < 0 && g.tail > y + tip - tilt && a.tail <= y + tip - tilt) need = Math.max(need ?? -9, g.tail - tip + tilt + 0.002);
    return need;
  }

  /** In the air, about to clip something: true if it is an edge the hand can lift the board over, false if it is a wall. */
  _liftable(needY, nx, nz, sign, tr) {
    // the edge of a wall reads low in the height map: look a centimetre further for its real top
    const far = this._airHit(nx - Math.sin(this.heading) * sign * 0.01, nz - Math.cos(this.heading) * sign * 0.01, sign);
    if (far === -1) return false;
    const top = Math.max(needY, far ?? -9);
    return top - this.pos.y < 0.03 && (tr.lifted || 0) + (top - this.pos.y) < 0.04 && top - (tr.y0 ?? this.pos.y) < MAX_RISE + 0.004;
  }

  /** Rolls the board ahead in small steps to find the first thing it could not roll over: how far off, how high its top is, and whether it is a rail. */
  _wallAhead(dir, maxDist) {
    const b = this.board.info, t = this.terrain;
    const hs = Math.sin(this.heading), hc = Math.cos(this.heading);
    const s = hs * dir, c = hc * dir;
    const D = 0.003, lim = Math.max(STEP, D * 1.45);
    const ax = b.axles.truck_f[1], wx = b.wheelX, half = b.length / 2 - 0.003, tip = b.deckBottom + b.noseTipRise;
    const wheels = dir > 0 ? [0, 1] : [2, 3], truck = dir > 0 ? 4 : 5;
    let prev = this._support(this.pos.x, this.pos.z, this.heading);
    let py = this.pos.y, pp = this.pitchT; // the pose it has rolled to so far
    for (let d = D; d <= maxDist; d += D) {
      const g = this._support(this.pos.x - s * d, this.pos.z - c * d, this.heading);
      if (!g.solid) return null;
      const lead = py + ax * Math.sin(pp) * dir; // where the leading wheels are held
      const byWheel = wheels.some((i) => g.points[i] - Math.max(prev.points[i], lead) > lim);
      const byTruck = g.points[truck] - Math.max(prev.points[truck], lead) > lim;
      const end = dir > 0 ? g.nose : g.tail;
      const byNose = end - (py + half * Math.sin(pp) * dir + tip) > 0.0005 + D * 1.45;
      if (byWheel || byTruck || byNose) {
        // how high it is: the most the leading wheels and truck would stand on over the next few centimetres
        let top = -9, beyond = 9;
        for (let e = 0; e <= 0.036; e += D) {
          const cx = this.pos.x - s * (d + e), cz = this.pos.z - c * (d + e);
          const g2 = this._support(cx, cz, this.heading);
          if (!g2.solid) break;
          top = Math.max(top, g2.points[wheels[0]], g2.points[wheels[1]], g2.points[truck]);
          if (e >= 0.02) beyond = Math.min(beyond, Math.max(g2.points[wheels[0]], g2.points[wheels[1]], g2.points[truck]));
          // a wheel riding the very edge of a wall reads half its height: look a little to each side as well
          const lz = -ax * dir;
          // (only where the wheel itself is on the slope of that edge: a rail standing beside a low step is not the step's top)
          if ((byWheel || byNose) && e <= 0.012) for (const [i, lx] of [[0, -wx - 0.005], [1, wx + 0.005]]) {
            const own = g2.points[wheels[i]] - lead, side = t.height(cx + lx * hc + lz * hs, cz - lx * hs + lz * hc) - lead;
            if (own > lim && own >= side * 0.4) top = Math.max(top, side + lead);
          }
        }
        // a thin wall reads low between the 3 mm steps above: go over the leading wheels' path again, a millimetre at a time
        for (let e = 0; e <= 0.04; e += 0.001) {
          const cx = this.pos.x - s * (d + e), cz = this.pos.z - c * (d + e), lz = -ax * dir;
          for (const lx of [-wx, 0, wx]) {
            const h = t.height(cx + lx * hc + lz * hs, cz - lx * hs + lz * hc);
            if (h <= VOID + 0.5) break;
            top = Math.max(top, h - (lx ? 0 : HANGER));
          }
        }
        // narrow things (a rail, a curb) are not hopped by accident: count how much of the board's width meets it
        let wide = 0;
        for (let k = -2; k <= 2; k++) {
          const lx = (k * wx) / 2;
          let h = -9;
          for (const lz of [-ax * dir, -half * dir]) h = Math.max(h, t.height(this.pos.x - s * (d + 0.002) + lx * hc + lz * hs, this.pos.z - c * (d + 0.002) - lx * hs + lz * hc));
          if (h - lead > lim) wide++;
        }
        // thin: two or three centimetres on, the ground is back down. Nothing to stand on, so it is cleared whole or not at all.
        return top > -1 ? { dist: d, top, from: lead, nose: byNose && !byWheel && !byTruck, rail: wide <= 3, thin: beyond - lead <= lim + 0.001 } : null;
      }
      prev = g; py = g.y; pp = g.pitch;
    }
    return null;
  }

  /** Which way round has more room to roll: 1 is a left turn, -1 a right turn. */
  _openSide() {
    const room = (side) => {
      let total = 0;
      for (const a of [0.8, 1.3, 1.8]) {
        const h = this.heading + side * a, s = Math.sin(h), c = Math.cos(h);
        let prev = this.pos.y, d = 0.03;
        for (; d < 0.4; d += 0.01) {
          const y = this.terrain.height(this.pos.x - s * d, this.pos.z - c * d);
          if (y < VOID + 0.5 || y - prev > 0.016) break;
          prev = y;
        }
        total += d;
      }
      return total;
    };
    return room(1) >= room(-1) ? 1 : -1;
  }

  /** True when the leading wheels are about to roll off a drop. */
  _dropAhead(dir, dist) {
    const g = this._support(this.pos.x - Math.sin(this.heading) * dir * dist, this.pos.z - Math.cos(this.heading) * dir * dist, this.heading);
    if (!g.solid) return false;
    const lead = dir > 0 ? g.front : g.rear;
    const ax = this.board.info.axles.truck_f[1];
    return lead < this.pos.y + ax * Math.sin(this.pitchT) * dir - 0.008;
  }

  /** Where a jump from here comes down: the spot and whether it crosses a gap (over), or null if that is nowhere the board can stand. */
  _flight(vy, dist = 0, spare = 1, drift = 0) {
    const s = Math.sin(this.heading), c = Math.cos(this.heading), dt = 0.01, sgn = Math.sign(this.speed) || 1;
    let x = this.pos.x - s * dist * sgn, z = this.pos.z - c * dist * sgn, y = this.pos.y, t = 0, over = false;
    const v = this.speed * spare; // a little slower than it really goes, when planning a jump
    for (; t < 1; t += dt) {
      vy -= GRAVITY * dt; y += vy * dt; x += (c * drift - s * v) * dt; z -= (c * v + s * drift) * dt; drift *= 0.975;
      const h = this.terrain.height(x, z);
      if (h <= VOID + 0.5) over = true;
      if (h > VOID + 0.5 && y < h - 0.02) return null; // into the side of something
      if (vy < 0 && h > VOID + 0.5 && y <= h) return this._support(x, z, this.heading).out === 0 ? { x, z, y: h, t, over } : null;
      if (y < -0.05) return null;
    }
    return null;
  }

  /** How far until the leading wheels reach the edge of a gap, or null. */
  _edgeAhead(dir, maxDist) {
    const s = Math.sin(this.heading) * dir, c = Math.cos(this.heading) * dir;
    for (let d = 0.004; d <= maxDist; d += 0.004) if (this._support(this.pos.x - s * d, this.pos.z - c * d, this.heading).out > 0) return d;
    return null;
  }

  get canPop() {
    if (this.fallT > 0 || (this.slip && this.slip.t < this.slip.time)) return false;
    if (this.air && !this.trick) return this.airT < 0.14; // just rolled off an edge: the pop still counts
    const tr = this.trick;
    return !tr || (tr.landK !== null && tr.k - tr.landK > 0.1);
  }

  update(dtReal) {
    // short steps: a fast board must meet the side of a thing as a wall, not step over it
    const dt = dtReal * this.rate, n = Math.max(1, Math.ceil((Math.abs(this.speed) * dt) / 0.0034));
    for (let i = 0; i < n; i++) this._step(dt / n);
  }

  _step(dt) {
    const { rider, home, input: inp, terrain } = this;
    const c = rider.contact, lift = rider.lift, follow = rider.follow;
    c.index.copy(home.index); c.middle.copy(home.middle);
    lift.index = lift.middle = 0;
    follow.index = follow.middle = 1;
    rider.crouch = 0.006 * clamp01(inp.crouch);
    rider.tilt.index = 55; rider.tilt.middle = 68;

    // --- start a trick, or add a flip to one that has just left the ground
    // Timing is assisted. A pop asked for near a ledge waits for the right distance and gets the height it needs.
    // Holding the trick thumb down arms it: the board pops by itself at a ledge, a rail or a drop. Low kerbs need nothing.
    if (inp.pop) this.wish = { power: inp.popPower, flick: inp.flick || '', t: 0.45 };
    if (this.wish && (this.wish.t -= dt) < 0) this.wish = null;
    const armed = inp.crouch > 0.3;
    let start = null;
    if (this.rail) {
      if (this.wish && this.canPop) start = { v0: lerp(0.7, 0.92, clamp01(this.wish.power)), flick: this.wish.flick, auto: false };
    } else if (this.canPop && !(this.fallT > 0)) {
      const leaning = !this.air && this.pushT > 0.12; // pushed up against something from a standstill
      const v = leaning ? 0.22 : Math.abs(this.speed), dir = leaning ? this.want : this.speed >= 0 ? 1 : -1;
      const moving = !this.air && (leaning || Math.abs(this.speed) > 0.12) && Math.abs(this.pitchT) < 0.3; // not part way up a ramp
      const wall = moving && this.assist ? this._wallAhead(dir, v * 0.4 + 0.05) : null;
      // a gap ahead: it jumps by itself when the jump would land, and the thumb makes it a bigger one
      const edge = !wall && !this.air && !leaning && v > 0.25 && this.assist ? this._edgeAhead(dir, v * 0.4 + 0.05) : null;
      const leap = edge !== null ? (this.wish || armed ? [0.85, 0.95, 1.05, 1.15] : [0.5, 0.6, 0.7, 0.8, 0.9, 1, 1.1]).find((v0) => this._flight(v0 + Math.max(0, this.speed * Math.sin(this.pitchT)), Math.max(0, edge - 0.012), 0.9)) : undefined;
      const rise = wall ? wall.top - this.pos.y : 0;
      // a kerb is low if it is low for the wheels that meet it: half way up a flight of steps they are already on the last one
      const kerb = wall && Math.min(rise, wall.top - wall.from) <= AUTO_HOP && !wall.rail && !wall.thin;
      if (wall && rise <= MAX_RISE && (this.wish || armed || kerb)) {
        if (wall.dist <= v * LIFT_T + (wall.nose ? 0.012 : 0.028)) {
          const run = Math.max(0.004, wall.dist - v * LIFT_T) + (wall.nose ? 0.022 : 0); // what the wheels still cover before they cross its edge
          const t = run / v;
          const need = (rise + 0.005 + 0.5 * GRAVITY * t * t) / t;
          const base = this.wish ? lerp(0.7, 0.92, clamp01(this.wish.power)) : armed ? 0.8 : 0.5;
          start = { v0: clamp(Math.max(base, need), 0.45, 0.98), flick: this.wish ? this.wish.flick : '', auto: !this.wish && !armed,
            // from a standstill the hop takes the board forward with it; over a rail met side on it carries it right across
            kick: wall.thin && !wall.rail ? dir * 0.44 : leaning ? dir * 0.22 : 0 };
        }
      } else if (leap) {
        if (edge <= v * LIFT_T + 0.012) start = { v0: leap, flick: this.wish ? this.wish.flick : '', auto: false };
      } else if (this.wish) {
        start = { v0: lerp(0.7, 0.92, clamp01(this.wish.power)), flick: this.wish.flick, auto: false };
      } else if (armed && moving && !leaning && this.assist && !wall && this._dropAhead(dir, v * LIFT_T + 0.008)) {
        start = { v0: 0.8, flick: '', auto: false };
      }
    }
    let turn = 0;
    if (!start && this.unjam && this.canPop && !this.air && !(this.fallT > 0)) {
      start = { v0: 0.62, flick: '', auto: true, kick: this.unjamKick }; turn = this.unjam;
    }
    this.unjam = 0;
    if (start) {
      this.trick = { k: 0.1, v0: start.v0, air: (2 * start.v0) / GRAVITY, flip: start.flick, flipAt: 0, popped: false, landK: null, name: 'Ollie', sp: 0, peak: 0, manual: !!this.manual, auto: start.auto, kick: start.kick || 0, turn };
      this.pushT = 0;
      if (!start.auto) this.stats.tricks++;
      this.wish = null;
    } else if (this.trick && inp.flick && !this.trick.flip && this.trick.landK === null && this.trick.k < POP + this.trick.air * 0.5) {
      this.trick.flip = inp.flick;
      this.trick.flipAt = this.trick.k;
      this.trick.auto = false;
    }
    inp.pop = false; inp.flick = '';
    const tr = this.trick, wasAir = this.air;
    if (tr || this.air || this.rail) this.free = null;
    if (tr) {
      tr.k += dt;
      if (tr.flip) tr.name = TRICKS[tr.flip].name;
      if (!tr.popped && tr.k >= POP) {
        tr.popped = true;
        this._event('pop', { flip: tr.flip, power: tr.v0 });
        if (tr.kick && Math.abs(this.speed) < Math.abs(tr.kick)) this.speed = tr.kick; // a hop from a standstill takes the board forward with it
        tr.y0 = Math.max(0, this.ground); // what it took off from
        if (this.rail) this._leaveRail(0.12);
        if (this.manual) this._endManual();
        // leaning on the stick as it pops carries it off to that side, unless it is lined up with a rail: then sideways asks for a boardslide
        this.drift = this.air || tr.auto || (!(this.fromRail > 0) && this._railAhead()) ? 0 : -inp.steer * 0.12;
        if (!this.air) { this.air = true; this.vy = tr.v0 + Math.max(0, this.speed * Math.sin(this.pitchT)); }
        else if (this.vy > -0.4) this.vy += tr.v0 * 0.85; // rolled off an edge mid-crouch: a late pop still counts
        // time the trick to the air it will really get from here
        let down = this._flight(this.vy, 0, 1, this.drift);
        if (!down && this.drift) { const straight = this._flight(this.vy); if (straight) { down = straight; this.drift = 0; } } // leaning would carry it off the edge
        this.leap = !!down && down.over; // only a jump that clears a gap may leave the edge behind
        const drop = Math.max(0, this.pos.y - Math.max(0, this.ground));
        if (this.vy > 0) tr.air = Math.max(0.16, down ? down.t : (this.vy + Math.sqrt(this.vy * this.vy + 2 * GRAVITY * drop)) / GRAVITY);
      }
    }

    // --- move
    const s0 = Math.sin(this.heading), c0 = Math.cos(this.heading);
    let dx = 0;
    if (this.fallT > 0) {
      // dropped off the desk: it falls away, then comes back to the last good spot
      this.fallT += dt;
      this.vy -= GRAVITY * dt; this.pos.y += this.vy * dt;
      this.pos.x += -s0 * this.speed * dt; this.pos.z += -c0 * this.speed * dt;
      if (this.fallT > 0.75) { this.respawn(this.safe); this.stats.last = 'fell off'; this.stats.lands++; }
    } else if (this.rail) {
      this._grindStep(dt, inp, tr);
    } else if (this.free && !this.air && !tr) {
      const f = this.free, T = f.wide ? 0.32 : 0.16, k = Math.min(1, dt / Math.max(dt, T - f.t)); f.t += dt;
      this.pos.x = lerp(this.pos.x, f.x, k); this.pos.z = lerp(this.pos.z, f.z, k); this.heading = lerp(this.heading, f.heading, k);
      const g = this._support(this.pos.x, this.pos.z, this.heading);
      if (f.wide) this.pos.y = lerp(f.y0, f.y, smooth(f.t / T));
      this.ground = f.t >= T ? g.y : this.pos.y;
      this.offY = (f.wide ? 0.022 : 0.007) * Math.sin(Math.PI * clamp01(f.t / T));
      if (f.t >= T) { this.pos.y = g.y; this.pitchT = g.pitch; this.rollT = g.roll; this.free = null; this.pushT = 0; this.speed = 0; this.backT = Math.min(this.backT, 0); }
    } else if (!this.air) {
      const g0 = this._support(this.pos.x, this.pos.z, this.heading);
      let throttle = inp.throttle, heading = this.heading;
      // Turns the way the board is travelling, less when it is barely moving.
      // Held against something it backs off and swings round, like a three point turn: the way it is steered, or else the more open way.
      const steering = Math.abs(inp.steer) > 0.2;
      if (this.pushT > (steering ? 0.25 : 0.5) && throttle > 0) {
        this.backT = steering ? 0.4 : 0.8;
        this.backTurn = steering ? 0 : this._openSide();
      }
      if (this.backT > 0) { this.backT -= dt; throttle = -0.55; heading += (steering ? inp.steer : this.backTurn) * TURN * 1.3 * dt; }
      else heading += inp.steer * TURN * (this.speed < -0.02 ? -1 : 1) * (this.pushT > 0.1 ? 1 : clamp(Math.abs(this.speed) / 0.12, 0.3, 1)) * (this.manual ? 0.6 : 1) * dt;
      // pushing, coasting, slopes
      if (Math.abs(throttle) > 0.05) this.speed = lerp(this.speed, throttle * VMAX, 1 - Math.exp(-dt * 4));
      else this.speed *= Math.exp(-dt * 0.5);
      // slopes pull the board back, but gently: the hand is doing most of the pushing. Propped half way onto a ledge, the hand holds it.
      if (!g0.propped) this.speed -= SLOPE * Math.sin(g0.pitch) * dt;
      this.speed = clamp(this.speed, -VMAX * 1.6, VMAX * 1.6);
      // turning beside something pushes the board off it rather than being refused
      if (heading !== this.heading && this._blocked(this.pos.x, this.pos.z, heading, this.pos.y, this.pitchT, 0)) {
        let freed = false;
        for (const r of [0.002, 0.004, 0.007]) {
          for (let k = 0; k < 8 && !freed; k++) {
            const px = this.pos.x + Math.cos(k * Math.PI / 4) * r, pz = this.pos.z + Math.sin(k * Math.PI / 4) * r;
            if (!this._blocked(px, pz, heading, this.pos.y, this.pitchT, 0)) { this.pos.x = px; this.pos.z = pz; freed = true; }
          }
          if (freed) break;
        }
        if (!freed) heading = this.heading;
      }
      const step = this.speed * dt, far = Math.abs(step), sgn = Math.sign(step);
      let nx = this.pos.x - Math.sin(heading) * step, nz = this.pos.z - Math.cos(heading) * step;
      let stopped = step !== 0 && this._blocked(nx, nz, heading, this.pos.y, this.pitchT, far, sgn);
      if (stopped && heading !== this.heading) {
        // steering into something it is already sliding along: hold the line instead
        const hx = this.pos.x - Math.sin(this.heading) * step, hz = this.pos.z - Math.cos(this.heading) * step;
        if (!this._blocked(hx, hz, this.heading, this.pos.y, this.pitchT, far, sgn)) { heading = this.heading; nx = hx; nz = hz; stopped = false; }
      }
      this.glanced *= Math.exp(-dt * 2);
      if (stopped && Math.abs(this.speed) > 0.05 && !(tr && !tr.popped) && this.glanced < 1.1) { // a deflection, never a spin
        // met at an angle: glance off it, swinging toward the nearest open direction. Met square on, it just stops.
        search: for (let k = 1; k <= 2; k++) {
          for (const side of [1, -1]) {
            const h2 = heading + side * k * 0.19;
            if (this._blocked(this.pos.x - Math.sin(h2) * step, this.pos.z - Math.cos(h2) * step, h2, this.pos.y, this.pitchT, far, sgn)) continue;
            const hp = heading + side * Math.min(k * 0.19, 0.1); // a part of the turn now, the rest over the next steps
            const px = this.pos.x - Math.sin(hp) * step, pz = this.pos.z - Math.cos(hp) * step;
            // sliding along a wall the trailing wheels are against it too: swing the leading end out about them
            const axl = this.board.info.axles.truck_f[1] * sgn;
            const qx = this.pos.x + Math.sin(heading) * axl - Math.sin(hp) * (axl + step), qz = this.pos.z + Math.cos(heading) * axl - Math.cos(hp) * (axl + step);
            if (!this._blocked(px, pz, hp, this.pos.y, this.pitchT, far, sgn)) { nx = px; nz = pz; stopped = false; }
            else if (!this._blocked(qx, qz, hp, this.pos.y, this.pitchT, far, sgn)) { nx = qx; nz = qz; stopped = false; }
            else if (!this._blocked(this.pos.x, this.pos.z, hp, this.pos.y, this.pitchT, 0)) { nx = this.pos.x; nz = this.pos.z; stopped = false; }
            if (!stopped) { this.glanced += Math.abs(hp - heading); heading = hp; this.speed *= 1 - Math.min(0.5, 3 * dt * k); }
            break search;
          }
        }
      }
      if (stopped && this.pushT > 0.3 && Math.abs(this.speed) <= 0.05 && !tr) {
        // still being pushed into something it met at an angle (more than about 20 degrees off square): swing round until it can
        // slide along it. Met square on, it stays put.
        const open = [0, 0];
        for (const [i, side] of [[0, 1], [1, -1]]) {
          for (let k = 1; k <= 2 && !open[i]; k++) {
            const h2 = this.heading + side * k * 0.19;
            if (!this._blocked(this.pos.x - Math.sin(h2) * step, this.pos.z - Math.cos(h2) * step, h2, this.pos.y, this.pitchT, far, sgn)) open[i] = k;
          }
        }
        const side = open[0] && (!open[1] || open[0] < open[1]) ? 1 : open[1] && (!open[0] || open[1] < open[0]) ? -1 : 0;
        if (side) {
          const hp = this.heading + side * 3.5 * dt;
          // the leading end swings away while the trailing wheels stay where they are; failing that it turns about its middle,
          // and failing that it eases back off as it turns
          const axl = this.board.info.axles.truck_f[1] * sgn;
          const tx = this.pos.x + Math.sin(this.heading) * axl, tz = this.pos.z + Math.cos(this.heading) * axl;
          const tries = [[tx - Math.sin(hp) * axl, tz - Math.cos(hp) * axl], [this.pos.x, this.pos.z]];
          for (const r of [0.002, 0.004]) tries.push([this.pos.x + Math.sin(this.heading) * r * sgn, this.pos.z + Math.cos(this.heading) * r * sgn]);
          for (const [px, pz] of tries) {
            if (this._blocked(px, pz, hp, this.pos.y, this.pitchT, 0)) continue;
            this.pos.x = px; this.pos.z = pz; heading = hp;
            break;
          }
        }
      }
      // Pushed for a good while and got nowhere, whatever the reason: the hand picks it up and sets it down at the nearest spot it can roll on from.
      if (this.stay.t > 1.4 && !tr && this.seeks.wide?.done) { const s = this.seeks.wide; this._liftTo(s); if (!s.way) this.stay.t = 0.9; }
      // Still held, ahead and behind: jammed between two things. The hand lifts it over to where it can roll again.
      else if (stopped && this.pushT > 0.5 && !tr && (this.freeWait -= dt) < 0) {
        const s = this._seek(false);
        if (s.done && this.pushT > 0.8) { this._liftTo(s); this.freeWait = 0.5; }
      } else if (!stopped) this.seeks.near = null;
      // Came down half over the edge of the park: the hand draws it back on. If it cannot, the board tips off.
      if (g0.out && !tr) {
        this.hangT += dt; this.speed *= Math.exp(-dt * 12);
        const way = this._homeWay();
        if (way) { nx = this.pos.x + way[0] * 0.3 * dt; nz = this.pos.z + way[1] * 0.3 * dt; heading = this.heading; stopped = false; }
        if (this.hangT > 0.7) { this._event('fall'); this.fallT = 1e-4; this.vy = 0; this.hangT = 0; return this._step(dt); }
      } else if (!g0.out) this.hangT = 0;
      // Last resort, so that nothing holds the board for good: sitting with its deck on a rail and its wheels in the air,
      // the hand lifts it and sets it down again a little further on.
      this.beachT = g0.beached && Math.abs(this.speed) < 0.08 && Math.abs(throttle) > 0.25 && !tr ? this.beachT + dt : 0;
      if (this.beachT > 0.45) { this.unjam = 1e-6; this.unjamKick = Math.sign(throttle) * 0.3; this.beachT = 0; }
      this.want = Math.abs(throttle) > 0.25 ? Math.sign(throttle) : this.want;
      this.pushT = stopped && Math.abs(throttle) > 0.25 ? this.pushT + dt : 0;
      if (stopped) {
        if (tr && !tr.popped) { /* mid pop: the hand holds it there until it leaves the ground */ }
        else if (Math.abs(this.speed) > 0.15 && this.knockT > 0.9) { this._event('knock', { impact: Math.abs(this.speed) / VMAX }); this.speed *= -0.25; this.knockT = 0; } // a knock at speed
        else { this.speed = 0; this.knockT = Math.min(this.knockT, 0.5); } // otherwise, or pushed straight back into it, it just rests against it
      } else {
        dx = Math.hypot(nx - this.pos.x, nz - this.pos.z) * sgn;
        this.pos.x = nx; this.pos.z = nz;
      }
      this.heading = heading;
      const g = this._support(this.pos.x, this.pos.z, this.heading);
      if (!g.beached) this.hung = false;
      const reach = this.board.info.axles.truck_f[1] * Math.sin(this.pitchT) * (this.speed >= 0 ? 1 : -1);
      const leadGone = (this.speed >= 0 ? g.front : g.rear) < this.pos.y + reach - 0.004;
      if (leadGone && g.centre >= this.pos.y - 0.004) {
        // the leading wheels are over an edge: carry on in the same line until the middle of the board passes it
        g.y = this.pos.y + step * Math.sin(this.pitchT);
        this.pos.y = g.y;
      } else if (g.y < this.pos.y - 0.004) {
        // the ground fell away: off a ledge, or launched from the end of a ramp
        this.air = true; this.drift = 0;
        this.vy = this.speed * Math.sin(this.pitchT);
      } else {
        // a sudden step up (the tail pulled onto a ledge after the nose) is eased in rather than snapped
        const rise = g.y - this.pos.y, fair = Math.abs(step) * 1.4 + 0.0008;
        if (Math.abs(rise) > fair) this.offY -= rise - Math.sign(rise) * fair;
        this.pos.y = g.y;
        if (g.slip) {
          // half on a ledge: it slides off sideways, but never over the edge of the park
          const px = this.pos.x + Math.cos(this.heading) * g.slip * 0.12 * dt, pz = this.pos.z - Math.sin(this.heading) * g.slip * 0.12 * dt;
          if (this._support(px, pz, this.heading).solid) { this.pos.x = px; this.pos.z = pz; }
        }
        if (!g.solid) {
          // a wheel is over the edge of the park all the same: the hand draws it back in toward the last good spot
          const bx = this.safe.x - this.pos.x, bz = this.safe.z - this.pos.z, n = Math.hypot(bx, bz) || 1;
          this.pos.x += (bx / n) * 0.3 * dt; this.pos.z += (bz / n) * 0.3 * dt;
        }
        this.pitchT = lerp(this.pitchT, g.pitch, 1 - Math.exp(-dt * 45));
        this.rollT = lerp(this.rollT, g.roll, 1 - Math.exp(-dt * 30));
        if (g.onTrucks) { const r = this._railNear(0.012, 40 * DEG); if (r) this._lockRail(r, inp); } // rolled or scrambled onto a rail
        if (g.solid && !this.rail) {
          this.safe.t += dt;
          if (this.safe.t > 0.4) { this.safe.t = 0; this.safe.x = this.pos.x; this.safe.z = this.pos.z; this.safe.heading = this.heading; }
        }
      }
      this.ground = g.y;
      // off the end of a rail with the thumb still down, whether it dropped or rolled off
      if (this.railHeld && this.fromRail > 0 && !this.manual && !this.air && !tr && !stopped && Math.abs(g.pitch) < 0.15 && Math.abs(this.speed) > 0.12) { this.railHeld = false; this._startManual(); }
      if (this.manual) {
        const m = this.manual; m.t += dt;
        if (m.t > m.limit || armed === false || stopped || Math.abs(this.speed) < 0.07 || Math.abs(g.pitch) > 0.3 || this.air) this._endManual();
      }
    } else {
      this.vy -= GRAVITY * dt;
      this.apex = this.airT > 0 ? Math.max(this.apex, this.pos.y) : this.pos.y; // the top of this flight
      if (tr && tr.turn && tr.landK === null) this.heading += (tr.turn * dt) / tr.air; // lifted out of a wedge: it comes round in the air
      const step = this.speed * dt;
      this.drift *= Math.exp(-dt * 2.5);
      const nx = this.pos.x - s0 * step + c0 * this.drift * dt, nz = this.pos.z - c0 * step - s0 * this.drift * dt;
      const needY = this._airHit(nx, nz, Math.sign(step));
      if (needY === null) { this.pos.x = nx; this.pos.z = nz; dx = step * 0.4; }
      else if (this.assist && tr && tr.landK === null && needY > -0.5 && this._liftable(needY, nx, nz, Math.sign(step), tr)) {
        // popped a little late or low: the hand lifts it over the edge
        const up = needY - this.pos.y;
        this.pos.y = needY; this.offY -= up; this.vy = Math.max(this.vy, 0.12); tr.lifted = (tr.lifted || 0) + up;
        this.pos.x = nx; this.pos.z = nz; dx = step * 0.4;
      } else { // flew into the side of something
        if (Math.abs(this.speed) > 0.15 && this.knockT > 0.35) { this._event('knock', { impact: Math.abs(this.speed) / VMAX }); this.knockT = 0; }
        this.speed *= -0.3; this.drift = 0;
      }
      this.pos.y += this.vy * dt;
      if (tr) tr.peak = Math.max(tr.peak, this.pos.y - (tr.y0 ?? this.pos.y));
      this.railWait -= dt;
      // rails are for the thumb: a kerb hop does not grab one, and neither does a board leaning away from it
      if (this.assist && tr && tr.landK === null && !tr.auto && this.railWait <= 0 && Math.abs(this.drift) < 0.08) {
        const r = this._railNear(0.03, 60 * DEG, true);
        if (r) {
          const k = 1 - Math.exp(-dt * 14);
          this.heading += r.turn * k;
          this.pos.x = lerp(this.pos.x, r.px, k); this.pos.z = lerp(this.pos.z, r.pz, k);
          if (this.vy <= 0 && r.inside && r.d < 0.014 && this.pos.y <= r.top - HANGER + 0.001) this._touchRail(r, inp, tr);
        }
      }
      this.pitchT *= Math.exp(-dt * 3);
      this.rollT *= Math.exp(-dt * 6);
      const g = this._support(this.pos.x, this.pos.z, this.heading);
      this.ground = g.y;
      if (this.rail) { /* caught a rail just now */ }
      else if (g.y <= VOID + 0.5 && this.pos.y < -0.012) {
        this._event('fall');
        this.fallT = 1e-4; this.trick = null; // over the edge of the desk
      } else if (this.vy <= 0 && this.pos.y <= g.y) {
        this.pos.y = g.y; this.air = false;
        this.hung = g.beached;
        this.pitchT = g.pitch; this.rollT = g.roll;
        this.sinceLand = 0;
        this.impact = clamp(-this.vy / 0.9, 0.3, 1.6);
        rider.landed = this.impact;
        this._event('land', { impact: this.impact, grind: false, name: tr?.name ?? null, drop: this.apex - this.pos.y });
        this.vy = 0;
        this.drift = 0; this.leap = false;
        if (tr && tr.landK === null) {
          tr.landK = tr.k;
          if (this._landTrick(tr) && !tr.auto && armed && Math.abs(g.pitch) < 0.15 && Math.abs(this.speed) > 0.12) this._startManual();
        }
      }
    }
    this._keepClear(dt, !this.rail && !this.free);
    this.sinceLand += dt; this.knockT += dt;
    const w = this.stay;
    if (Math.abs(inp.throttle) <= 0.25 || Math.hypot(this.pos.x - w.x, this.pos.z - w.z) > 0.018 || Math.abs(this.heading - w.h) > 0.3) { w.x = this.pos.x; w.z = this.pos.z; w.h = this.heading; w.t = 0; } else w.t += dt;
    if (w.t < 0.3 || this.free) this.seeks.wide = null; // its answer is only good while the board is still where the search began
    else if (!tr && (this.seeks.wide || !this.air)) this._seek(true);
    if (!this.air || this.airT === 0) { if (!this.air && wasAir && !this.rail) this._gap(); this.tookOff.x = this.pos.x; this.tookOff.z = this.pos.z; }
    if (this.ground > VOID + 0.5) this.view = Math.max(0, this.ground);
    this.fromRail = this.rail ? 0.5 : (this.fromRail ?? 0) - dt;
    this.railHeld = !!armed && (this.rail ? true : this.railHeld); // the thumb has been down since the rail
    if (!this.rail) this.turnOff *= Math.exp(-dt * 16); // comes back straight after a boardslide
    const manAim = this.manual ? MANUAL * (1 + (0.1 + 0.5 * this.manual.t / this.manual.limit) * Math.sin(this.manual.t * 7)) * Math.sign(this.speed || 1) : 0;
    this.manTilt += (manAim - this.manTilt) * (1 - Math.exp(-dt * 16));
    this.airT = this.air ? this.airT + dt : 0;
    this.offY *= Math.exp(-dt * 28);

    // --- the trick itself: what the board and the two fingers do through a pop
    let pitchOff = 0, flipRoll = 0, spin = 0;
    if (tr) {
      const k = tr.k, air = tr.air;
      const landed = tr.landK !== null;
      const after = landed ? k - tr.landK : -1;
      rider.crouch = landed
        ? track(after, [[0, -0.002], [0.07, 0.007, 'out'], [0.4, 0]])
        : track(k, [[0.02, 0.006], [POP, 0.002, 'in'], [POP + 0.08, -0.003]]);
      pitchOff = track(k, [[0.06, 0], [POP, 33 * DEG, 'in'], [POP + air * 0.30, 22 * DEG, 'out'], [POP + air * 0.62, -3 * DEG], [POP + air, -5 * DEG]]);
      if (landed) pitchOff *= 1 - smooth(after / 0.06);
      // back finger: stamps the tail, lets go, then rides the tail up as the board levels
      rider.tilt.middle = track(k, [[0, 68], [POP, 82, 'in'], [POP + 0.1, 60], [POP + air, 68]]);
      lift.middle = track(k, [[POP, 0], [POP + air * 0.22, 0.007, 'out'], [POP + air * 0.6, 0.001], [POP + air, 0]]);
      // front finger: drags up the grip toward the nose
      let slide = track(k, [[POP - 0.03, 0], [POP + air * 0.5, 1, 'out']]);
      if (landed) slide *= 1 - smooth((after - 0.12) / 0.3);
      c.index.z = lerp(home.index.z, -0.030, slide);
      rider.tilt.index = track(k, [[0, 55], [POP + air * 0.3, 38], [POP + air, 50]]);
      if (landed) rider.tilt.index = lerp(rider.tilt.index, 55, smooth(after / 0.3));
      lift.index = track(k, [[POP - 0.02, 0], [POP + air * 0.15, 0.0025, 'out'], [POP + air * 0.5, 0.0]]);
      if (tr.flip) {
        // the front finger leaves off one edge of the nose and the board spins once under the hand
        const T = TRICKS[tr.flip];
        const spinStart = Math.max(POP + air * 0.14, tr.flipAt);
        const spinEnd = POP + air * (tr.flipAt > POP + air * 0.2 ? Math.max(0.88, T.end) : T.end); // a late flick spins faster and is caught later
        const sp = clamp01((k - spinStart) / (spinEnd - spinStart));
        const turned = sp >= 1 ? 0 : sp * sp * (3 - 2 * sp) * 0.35 + sp * 0.65; // a whole number of turns looks the same as none
        flipRoll = -T.roll * 2 * Math.PI * turned;
        spin = -T.yaw * Math.PI * turned;
        pitchOff *= Math.cos(spin); // the same end of the deck stays up while the board turns under the hand
        tr.sp = sp;
        const off = track(k, [[spinStart - 0.02, 0], [spinStart + 0.01, 1, 'in'], [spinEnd - 0.02, 1], [spinEnd + 0.035, 0]]);
        follow.index = follow.middle = 1 - off;
        let side = track(k, [[spinStart - 0.02, 0], [spinStart + 0.02, 1, 'in'], [spinEnd, 1]]);
        if (landed) side *= 1 - smooth(after / 0.3);
        c.index.x = lerp(home.index.x, 0.011 * (T.roll || 0.6), side);
        lift.index = Math.max(lift.index, 0.02 * off);
        lift.middle = Math.max(lift.middle, 0.021 * off);
        rider.tilt.index = lerp(rider.tilt.index, 30, off);
      }
      if (landed && after > 0.42) this.trick = null;
    } else if (this.sinceLand < 0.4) {
      // a plain drop still runs up into the hand
      rider.crouch += track(this.sinceLand, [[0, 0], [0.07, 0.006 * (this.impact || 1), 'out'], [0.4, 0]]);
    }
    if (!tr || tr.landK !== null) pitchOff += this.manTilt; // a manual: up on the trailing wheels
    // a boardslide: the board turns under a hand that only follows part of the way, with the fingertips closer together
    const across = Math.min(1, Math.abs(this.turnOff) / (Math.PI / 2));
    if (across > 0.01) { c.index.z = lerp(c.index.z, -0.011, across); c.middle.z = lerp(c.middle.z, 0.02, across); }
    rider.yaw = this.heading + this.turnOff * 0.4;
    if (this.slip) {
      // kicked out from under the fingers: one quick turn over, the fingers up and clear, then back onto it
      const q = this.slip, k = clamp01((q.t += dt) / q.time);
      flipRoll += k < 1 ? lerp(q.lean, -q.side * 2 * Math.PI, 1 - (1 - k) * (1 - k)) : 0;
      const off = q.t < q.time ? clamp01(q.t / 0.05) : 1 - clamp01((q.t - q.time - 0.08) / 0.22);
      follow.index = follow.middle = 1 - off; lift.index = 0.02 * off; lift.middle = 0.024 * off;
      if (q.t > q.time + 0.3) this.slip = null;
    }
    const bal = this.rail ? this.rail.bal : 0;
    rider.sway += (bal - rider.sway) * (1 - Math.exp(-dt * (this.rail ? 30 : 7)));
    if (this.fallT > 0) { follow.index = follow.middle = 0; lift.index = lift.middle = 0.012; }
    this.pitchOff = pitchOff;

    // fingers never teleport when one trick cuts into the end of another
    const kS = 1 - Math.exp(-dt * 40);
    this._ci.lerp(c.index, kS); this._cm.lerp(c.middle, kS);
    c.index.copy(this._ci); c.middle.copy(this._cm);

    this._apply(pitchOff, flipRoll, dx, spin);
    const st = this.stats;
    st.speed = this.speed; st.height = this.pos.y - Math.max(0, this.ground); st.grind = !!this.rail; st.air = this.air; st.manual = !!this.manual;
  }

  /** The nearest rail the board is on or over and pointing along: how far off, the point on it, its height and slope there. */
  _railNear(reach, maxTurn, fromAbove = false) {
    let best = null;
    for (const r of this.terrain.rails) {
      const ax = r.b[0] - r.a[0], az = r.b[1] - r.a[1], len = Math.hypot(ax, az);
      const u = ((this.pos.x - r.a[0]) * ax + (this.pos.z - r.a[1]) * az) / (len * len);
      const before = fromAbove ? 0.045 / len : 0; // in the air it starts lining up this far short of the rail's end
      if (u < -before || u > 1 + before) continue;
      const px = r.a[0] + ax * u, pz = r.a[1] + az * u, d = Math.hypot(this.pos.x - px, this.pos.z - pz);
      const top = lerp(r.ya, r.yb, clamp01(u));
      if (d > reach || (best && d > best.d)) continue;
      if (fromAbove && this.pos.y < top - HANGER - 0.006) continue; // below it: it would have to climb through the rail
      // the rail runs both ways: take the direction nearer to where the board already points
      let turn = wrap(Math.atan2(-ax, -az) - this.heading), dir = 1;
      if (Math.abs(turn) > Math.PI / 2) { turn -= Math.sign(turn) * Math.PI; dir = -1; }
      if (Math.abs(turn) > maxTurn) continue; // across the rail, not along it
      best = { r, u, d, px, pz, top, turn, dir, len, inside: u > -0.012 / len && u < 1 + 0.012 / len };
    }
    return best;
  }

  /** Is there a rail dead ahead, close enough to land on from here? */
  _railAhead() {
    const sg = Math.sign(this.speed) || 1, s = -Math.sin(this.heading) * sg, c = -Math.cos(this.heading) * sg;
    return this.terrain.rails.some((r) => {
      const ax = r.b[0] - r.a[0], az = r.b[1] - r.a[1], len = Math.hypot(ax, az);
      if (Math.abs(ax * s + az * c) < 0.94 * len) return false; // not along it
      for (let d = 0; d <= 0.15; d += 0.015) {
        const px = this.pos.x + s * d - r.a[0], pz = this.pos.z + c * d - r.a[1], u = (px * ax + pz * az) / (len * len);
        if (u >= 0 && u <= 1 && Math.abs(px * az - pz * ax) / len < 0.014) return true;
      }
      return false;
    });
  }

  /** Came down on a rail: lands the trick on it, or not. */
  _touchRail(near, inp, tr) {
    this.impact = clamp(-this.vy / 0.9, 0.3, 1.6);
    this.rider.landed = this.impact; this.sinceLand = 0;
    this._event('land', { impact: this.impact, grind: true, name: tr.name, drop: this.apex - this.pos.y });
    tr.landK = tr.k;
    if (this._landTrick(tr)) this._lockRail(near, inp);
    else this.railWait = 0.4; // still upside down: it clatters off
  }

  /** A trick has touched down. True if the board was the right way up. */
  _landTrick(tr) {
    if (tr.flip && tr.sp < 0.55) {
      this.stats.last = 'Bail'; this.speed *= 0.5; tr.flip = ''; tr.landK = tr.k;
      this._event('bail');
      return false;
    }
    if (!tr.auto) { this.stats.last = tr.name; this.stats.lands++; this._event('trick', { key: tr.flip || 'ollie', name: tr.name, peak: tr.peak }); }
    return true;
  }

  /** Came down somewhere: was that one of the named gaps? */
  _gap() {
    const a = this.tookOff, b = this.pos, has = (r, p) => p.x >= r[0] && p.x <= r[1] && p.z >= r[2] && p.z <= r[3];
    const g = this.terrain.gaps?.find((g) => has(g.from, a) && has(g.to, b));
    if (g) this._event('gap', { name: g.name, points: g.points });
  }

  _startManual() {
    this.manual = { t: 0, limit: 2.6 / (1 + 0.35 * this.manualN) };
    this.manualN++;
    this.stats.last = 'Manual';
    this._event('manual');
  }

  _endManual() { this._event('manualEnd', { secs: this.manual.t }); this.manual = null; }

  /** From here the board runs along the rail until it ends, the player pops off or it slows to a stop. */
  _lockRail(near, inp) {
    const { r, u, dir, len } = near;
    this.heading += near.turn;
    this.rail = { r, len, dir, along: u * len, style: '', t: 0, hold: 0, yaw: this.turnOff, tilt: 0, y: this.pos.y };
    this.air = false; this.vy = 0; this.pushT = 0; this.beachT = 0; this.hung = false;
    if (this.manual) this._endManual();
    // landed off to one side or crooked, it starts with that much more of a lean
    const R = this.rail, offside = (this.pos.x - near.px) * Math.cos(this.heading) - (this.pos.z - near.pz) * Math.sin(this.heading);
    R.seed = (this.stats.lands * 2.399) % 6.283; R.bal = (Math.abs(offside) > 0.001 ? Math.sign(offside) : Math.sign(Math.sin(R.seed)) || 1) * clamp(0.13 + Math.abs(offside) * 8 + Math.abs(near.turn) * 0.3, 0.13, 0.36);
    R.balV = 0; R.worst = 0; R.from = inp.steer; R.armed = Math.abs(inp.steer) < 0.3; R.asked = 0; R.asking = false;
    this._grindStyle(this._styleWanted(inp, R), inp);
  }

  /** One step of keeping upright on the rail. Returns the side it has fallen off to, or 0. */
  _balance(dt, inp) {
    const R = this.rail;
    // a thumb still over to the side from steering here, or from asking for a boardslide, only counts as a push little by little, unless it comes back first
    if (!R.asking && R.t < PICK && R.style !== 'board' && Math.abs(inp.steer) > 0.55) { R.asking = true; R.armed = false; R.from = inp.steer; R.asked = R.t; } // this push asks for the boardslide, so it does not also tip the board
    if (!R.armed && (Math.abs(inp.steer) < 0.3 || inp.steer * R.from < 0)) R.armed = true;
    const s = -inp.steer, push = Math.abs(s) > 0.1 ? (s - Math.sign(s) * 0.1) / 0.9 * (R.armed ? 1 : smooth((R.t - R.asked - 0.3) / 0.6)) : 0;
    const sway = SWAY * Math.min(1, R.t / 0.4) * (Math.sin(R.t * 2.1 + R.seed) * 0.6 + Math.sin(R.t * 5.3 + R.seed * 2) * 0.4);
    const want = TIP * GRINDS[R.style].hard * (1 + 0.3 * R.t) * R.bal + sway + PUSH * push;
    if (this.steady) { R.bal = 0; return 0; } // for the checks that are about something else
    R.balV += (want - R.balV) * (1 - Math.exp(-dt * 14)); // the hand takes a moment to follow the thumb
    R.bal += R.balV * dt;
    const a = Math.abs(R.bal);
    R.worst = Math.max(R.worst, a);
    if (R.worst > 0.7 && a < 0.3) { R.worst = 0; this._event('save'); }
    return a >= 1 ? Math.sign(R.bal) : 0;
  }

  /** Lost it: the board kicks out from under the fingers to that side, turns over once and lands; the combo is gone. */
  _tipOff(side) {
    const lean = -side * LEAN;
    this._leaveRail(0.6);
    this.pitchT = this.rollT = 0;
    this.air = true; this.vy = 0.42; this.drift = side * 0.3; this.speed *= 0.6;
    const down = this._flight(this.vy, 0, 1, this.drift);
    this.slip = { t: 0, side, lean, time: clamp(down ? down.t : 0.25, 0.16, 0.4) };
    this.trick = null; this.wish = null;
    this.stats.last = 'Bail'; this._event('bail', { why: 'balance' });
  }

  /** Sideways as it lands on the rail, or one push just after, is a boardslide and stays one; from then on sideways is balance, and only up and down change the grind. */
  _styleWanted(inp, R) {
    if (Math.abs(inp.steer) > 0.55) return !R?.style || (R.asking && R.t < R.asked + 0.3) ? 'board' : R.style;
    return inp.lean < -0.5 ? 'five0' : inp.lean > 0.65 ? 'nose' : R?.style === 'board' ? 'board' : 'fifty';
  }

  _grindStyle(style, inp) {
    const R = this.rail;
    if (style === 'board') R.side = inp.steer > 0 ? 1 : -1;
    R.style = style; R.hold = 0;
    this.stats.last = GRINDS[style].name; this.stats.lands++;
    this._event('grind', { style, name: GRINDS[style].name, kind: R.r.kind });
  }

  _leaveRail(wait) {
    this._event('grindEnd', { secs: this.rail.t });
    this.rail = null; this.railWait = wait; this.drift = 0;
  }

  /** One step along a rail. The stick chooses the style: straight 50-50, sideways boardslide, up nosegrind, down 5-0. */
  _grindStep(dt, inp, tr) {
    const R = this.rail, { r, len } = R, ax = this.board.info.axles.truck_f[1];
    R.t += dt;
    const slope = Math.atan2(r.yb - r.ya, len); // rising from a to b
    const going = Math.sign(this.speed) || 1; // along the board
    const held = Math.abs(inp.throttle) > 0.05;
    if (held && Math.abs(this.speed) < GRIND_V) this.speed = lerp(this.speed, going * GRIND_V * 1.05, 1 - Math.exp(-dt * 2));
    else this.speed *= Math.exp(-dt * 0.9);
    if (Math.abs(this.speed) > GRIND_V) this.speed = lerp(this.speed, going * GRIND_V, 1 - Math.exp(-dt * 2.6));
    this.speed -= SLOPE * 0.5 * Math.sin(slope) * R.dir * dt;
    R.along += this.speed * R.dir * dt;
    const way = Math.sign(this.speed * R.dir) || 1; // 1 toward b

    const side = this._balance(dt, inp);
    const want = this._styleWanted(inp, R);
    R.hold = want !== R.style ? R.hold + dt : 0;
    if (R.hold > (want === 'fifty' ? 0.25 : 0.1) && !(tr && !tr.popped)) this._grindStyle(want, inp);

    // past the end the leading end dips, until the trailing truck comes off
    const over = Math.max(0, way > 0 ? R.along - len : -R.along);
    const G = GRINDS[R.style], across = R.style === 'board';
    const dip = across ? 0 : -clamp01(over / ax) * 11 * DEG;
    const tilt = (over > 0.004 && G.tilt <= 0 ? dip : G.tilt) * going; // board space: nose up is positive
    const u = clamp01(R.along / len), top = lerp(r.ya, r.yb, u);
    // which truck carries it: both, or the one that is not lifted
    const y = across ? top - this.board.info.deckBottom : top - HANGER + ax * Math.sin(Math.abs(tilt));
    const k = 1 - Math.exp(-dt * 18);
    R.yaw += ((across ? R.side * G.yaw : 0) - R.yaw) * k;
    R.tilt += (tilt - R.tilt) * k;
    R.y += (y - R.y) * (1 - Math.exp(-dt * 40));
    this.turnOff = R.yaw;
    const along = slope * R.dir; // the rail's slope as the board's heading sees it
    this.pitchT = along * Math.cos(R.yaw) + R.tilt; this.rollT = along * Math.sin(R.yaw); // turned across a sloping rail, the side that points up it is the high one
    const ux = (r.b[0] - r.a[0]) / len, uz = (r.b[1] - r.a[1]) / len;
    // the lean: it tips about the rail's own line, over the low edge of whatever it stands on
    const lean = -R.bal * LEAN * (over > 0 ? 1 - clamp01(over / ax) : 1), sl = Math.sin(lean), cl = 1 - Math.cos(lean);
    const high = across ? this.board.info.deckBottom : HANGER, half = r.kind === 'ledge' ? 0.007 : 0.0015;
    this.pitchT -= lean * Math.sin(R.yaw); this.rollT += lean * Math.cos(R.yaw);
    const off = Math.sign(R.bal) * half * cl + high * sl;
    this.pos.set(r.a[0] + ux * R.along + Math.cos(this.heading) * off, R.y + half * Math.abs(sl) + high * cl, r.a[1] + uz * R.along - Math.sin(this.heading) * off);
    this.ground = this.pos.y;
    if (side && !(tr && !tr.popped)) { this._tipOff(side); return; }

    if (over > (across ? 0.014 : ax + 0.002)) {
      this._leaveRail(0.3);
      this.air = true; this.vy = Math.min(0, this.speed * Math.sin(this.pitchT)) - 0.05;
      this.pitchT = along - 4 * DEG * going;
    } else if (Math.abs(this.speed) < 0.05) {
      this._leaveRail(0.5); // ran out of speed: it drops off to the side
      // a hop that got it nowhere (beside a sloping ledge the wheels cannot pass the part further up): the hand lifts it off
      if (this.stay.t > 0.3 && !tr && this.seeks.wide?.way) this._liftTo(this.seeks.wide);
      else { this.air = true; this.vy = 0.25; this.drift = 0.16; }
    }
  }

  /** Place the board, keeping wheels and tail out of whatever it stands on. */
  _apply(pitchOff, flipRoll, dx, spin = 0) {
    const { board } = this;
    const b = board.info, r = board.root;
    const axleZ = b.axles.truck_f[1];
    const s = Math.sin(pitchOff), c = Math.cos(pitchOff);
    const flat = Math.abs(Math.cos(flipRoll)) > 0.9 ? 1 : 0; // wheels only matter when they face down
    const wheelDrop = axleZ * Math.abs(s) + b.wheelRadius * (1 - c);
    const tipDrop = (b.length / 2) * Math.abs(s) - (b.deckBottom + b.noseTipRise) * c;
    const edgeDrop = Math.abs(Math.sin(flipRoll)) * (b.width / 2) - b.deckBottom * Math.abs(Math.cos(flipRoll)) + 0.002;
    const floor = Math.max(flat * wheelDrop, tipDrop, flat ? -1 : edgeDrop, 0);
    const y = this.fallT > 0 ? this.pos.y : Math.max(this.pos.y, this.ground + floor) + this.offY + this.onTop;
    r.position.set(this.pos.x + this.aside.x, y, this.pos.z + this.aside.z);
    r.rotation.set(this.pitchT + pitchOff, this.heading + this.turnOff + spin, this.rollT + flipRoll, 'YXZ');
    r.updateMatrixWorld(true);
    // the same frame without the flip, for fingers hovering over a spinning board; frozen while the board falls away
    if (!(this.fallT > 0)) {
      this.rider.hoverMatrix.compose(
        r.position,
        new THREE.Quaternion().setFromEuler(new THREE.Euler((this.pitchT + pitchOff) * 0.5, this.heading + this.turnOff, 0, 'YXZ')),
        new THREE.Vector3(1, 1, 1),
      );
    }
    board.roll(dx);
  }
}
