// Casting: turns the spots other districts registered (and the plan itself, where they are thin) into actors.
import { person, crowdRole, CANOPY } from './folk.js';
import { BEAT } from './acts.js';
import { clamp, smooth, TAU } from './math.js';

const WALK_TARGET = 88;
/** The streets a camera looks down get their own crowd (metres of street per stroller), whatever else is registered. */
const SHOWPIECE = { 'grand-street': 9, 'sakura-dori': 12, quay: 8 };
/** The most spots of each kind that get somebody: districts register far more than the frame budget holds. */
const QUOTA = { sit: 48, vendor: 40, shop: 42, sweep: 22, carry: 18, cat: 16, deer: 20, perch: 16, farm: 26, woodwork: 9 };
const PICNICKERS = 78, TEA_GROUPS = 9, BENCH_DRINKERS = 22;

export function createCast(ctx) {
  const { layout, footprints, spots, rng } = ctx;
  const r = rng('cast');
  const actors = [], statics = [];
  const all = spots.list();
  const of = (type) => all.filter((s) => s.type === type);
  /** An even stride through a list, so that dense places stay dense. Boat spots are always kept. */
  function thin(list, max) {
    // boats and the festival ground are always peopled
    const keep = (s) => s.parent || Math.hypot(s.position.x - 122, s.position.z - 60) < 28;
    const loose = list.filter((s) => !keep(s)), room = Math.max(0, max - (list.length - loose.length));
    if (loose.length <= room) return list;
    let i = -1;
    return list.filter((s) => { if (keep(s)) return true; i++; return Math.floor(((i + 1) * room) / loose.length) > Math.floor((i * room) / loose.length); });
  }
  const some = (type) => thin(of(type), QUOTA[type] ?? Infinity);
  const windYaw = Math.atan2(ctx.kit.wind.dir.x, ctx.kit.wind.dir.y);

  // ---------- ground helpers ----------
  const paddyAt = (x, z) => layout.paddies.find((p) => layout.pointInPolygon(x, z, p.polygon)) || null;
  const ground = (x, z) => layout.heightAt(x, z);
  const taken = [];
  const occupy = (x, z, rad = 0.6) => taken.push([x, z, rad]);
  const free = (x, z, rad = 0.6) => {
    if (!layout.isLand(x, z) || layout.waterAt(x, z, rad * 0.6)) return false;
    if (footprints.blocked(x, z, rad, { only: ['building', 'prop', 'tree'] })) return false;
    for (const [tx, tz, tr] of taken) if (Math.hypot(tx - x, tz - z) < tr + rad) return false;
    return true;
  };
  const near = (type, x, z, d) => of(type).some((s) => !s.parent && Math.hypot(s.position.x - x, s.position.z - z) < d);

  // ---------- actor helpers ----------
  function human(act, role, place, extra = {}) {
    const P = typeof role === 'string' ? person(r, role) : role;
    const A = {
      kind: 'human', act, ...P, x: 0, y: 0, z: 0, yaw: 0, parent: null, phase: r(), radius: 2.6,
      canopy: r.pick(CANOPY), goods: r.pick([0xd9702c, 0x6d9a3a, 0xc23b2a, 0xe8d8b0, 0xf0c040]),
      ...place, ...extra,
    };
    actors.push(A);
    return A;
  }
  function beast(beastName, geoName, place, extra = {}) {
    const A = { kind: 'beast', beast: beastName, geo: geoName, x: 0, y: 0, z: 0, yaw: 0, scale: 1, parent: null, phase: r(), radius: 2.5, colors: [], meta: [0, 0, r(), 0], ...place, ...extra };
    actors.push(A);
    return A;
  }
  const at = (s) => (s.parent
    ? { parent: s.parent, local: { x: s.position.x, y: s.position.y, z: s.position.z, yaw: s.yaw } }
    : { x: s.position.x, y: s.position.y, z: s.position.z, yaw: s.yaw });
  const facing = (x, z, tx, tz) => Math.atan2(tx - x, tz - z);

  // ---------- walking paths ----------
  const paths = [];
  function preparePath(points, { loop = false, width = 3, style = null, density = 1, roles = null, every = 0 } = {}) {
    const pts = [];
    for (let i = 0; i + 1 < points.length; i++) {
      const a = points[i], b = points[i + 1];
      const len = Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2]);
      const n = Math.max(1, Math.ceil(len / 0.8));
      for (let k = 0; k < n; k++) pts.push([a[0] + ((b[0] - a[0]) * k) / n, a[1] + ((b[1] - a[1]) * k) / n, a[2] + ((b[2] - a[2]) * k) / n]);
    }
    pts.push(points[points.length - 1]);
    if (loop) {
      const a = pts[pts.length - 1], b = pts[0];
      if (Math.hypot(a[0] - b[0], a[2] - b[2]) > 0.5) pts.push(b.slice());
    }
    const len = [0];
    for (let i = 1; i < pts.length; i++) len.push(len[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][2] - pts[i - 1][2]));
    const total = len[len.length - 1];
    if (total < 3) return;
    paths.push({ pts, len, total, loop, width, style, density, roles, every });
  }

  function sampleAt(path, s, out) {
    const { pts, len, total, loop } = path;
    if (loop) s = ((s % total) + total) % total; else s = clamp(s, 0, total);
    let lo = 0, hi = len.length - 1;
    while (hi - lo > 1) { const m = (lo + hi) >> 1; if (len[m] <= s) lo = m; else hi = m; }
    const k = (s - len[lo]) / Math.max(1e-6, len[hi] - len[lo]);
    const a = pts[lo], b = pts[hi];
    out[0] = a[0] + (b[0] - a[0]) * k; out[1] = a[1] + (b[1] - a[1]) * k; out[2] = a[2] + (b[2] - a[2]) * k;
    return out;
  }

  const p0 = [0, 0, 0], p1 = [0, 0, 0], p2 = [0, 0, 0];
  /** Position and heading on a path at time t: there and back (turning at the ends) or round a loop. */
  function walkMover(A, t) {
    const path = A.path, L = path.total;
    const travel = A.offset + t * A.speed;
    let s, turn = 0;
    if (path.loop) s = travel % L;
    else {
      const w = ((travel % (2 * L)) + 2 * L) % (2 * L);
      s = w < L ? w : 2 * L - w;
      turn = smooth(L - 0.9, L + 0.9, w) + smooth(2 * L - 0.9, 2 * L + 0.9, w) + smooth(-0.9, 0.9, w) - 1;
    }
    sampleAt(path, s, p0); sampleAt(path, s - 0.9, p1); sampleAt(path, s + 0.9, p2);
    const fwd = Math.atan2(p2[0] - p1[0], p2[2] - p1[2]);
    const side = A.lane * Math.cos(Math.PI * turn) + A.pair;
    A.yaw = fwd + Math.PI * turn;
    A.x = p0[0] + Math.cos(fwd) * side;
    A.z = p0[2] - Math.sin(fwd) * side;
    A.y = p0[1];
    A.dist = travel / A.scale + A.gaitShift;
  }

  // where the film's camera flies through the square (world time, x, z): nobody may stand in the lens
  const LENS = [[4.0, 94, 74.8], [4.45, 99.7, 74.4], [4.9, 103.6, 70.6], [5.35, 106.9, 66.9], [5.8, 110, 63.8], [6.25, 113, 61.5], [6.7, 115.4, 59.9]];
  function lensGap(x, z, t) {
    let i = 1;
    while (i < LENS.length - 1 && t > LENS[i][0]) i++;
    const a = LENS[i - 1], b = LENS[i], k = clamp((t - a[0]) / (b[0] - a[0]));
    return Math.hypot(x - a[1] - (b[1] - a[1]) * k, z - a[2] - (b[2] - a[2]) * k);
  }
  const inShot = (x, z) => { for (let t = 4; t <= 6.7; t += 0.15) if (lensGap(x, z, t) < 2.0) return true; return false; };

  /** Does this walker pass within arm's reach of the film's camera while it flies through? */
  function crossesLens(w) {
    const A = { ...w, x: 0, y: 0, z: 0 };
    for (let t = 4; t <= 6.7; t += 0.15) {
      walkMover(A, t);
      if (lensGap(A.x, A.z, t) < 1.5) return true;
    }
    return false;
  }

  function spawnWalkers() {
    const total = paths.reduce((s, p) => s + (p.every ? 0 : p.total * p.density), 0);
    if (!paths.length) return;
    const per = Math.min(1 / 11, WALK_TARGET / total);
    let share = 0.5;
    for (const path of paths) {
      let n;
      if (path.every) n = Math.round(path.total / path.every);
      else {
        share += path.total * path.density * per;
        n = Math.floor(share);
        share -= n;
      }
      const cycle = path.loop ? path.total : path.total * 2;
      for (let i = 0; i < n; i++) {
        const offset = ((i + r.float(0.15, 0.85)) / n) * cycle;
        const lane = path.width > 2 ? r.float(0.14, 0.34) * path.width * (path.loop ? r.sign() : 1) : r.float(-0.15, 0.15);
        let role = path.roles ? r.pick(path.roles) : crowdRole(r);
        let style = path.style || 'plain';
        const P = person(r, role);
        if (!path.style) {
          if (P.female) style = r.pick(['parasol', 'parasol', 'basket', 'plain', 'fan']);
          else if (P.child) style = r.pick(['run', 'run', 'plain']);
          else if (role === 'worker') style = r.pick(['yoke', 'yoke', 'basket', 'plain']);
          else if (role === 'man') style = r.pick(['plain', 'plain', 'lantern', 'fan', 'basket']);
          else if (role === 'monk') style = 'monk';
          else style = r.pick(['plain', 'lantern', 'plain']);
        }
        if (style === 'parasol' && !P.female) style = 'plain';
        const speed = (style === 'run' ? r.float(1.7, 2.2) : style === 'yoke' ? r.float(1.0, 1.2) : r.float(0.68, 0.98)) * (P.stoop ? 0.7 : 1);
        if (P.child && style === 'run') P.stride = 0.66;
        const couple = !path.style && path.width > 2.4 && (style === 'parasol' || style === 'plain' || style === 'fan') && r.chance(0.55);
        const base = { path, offset, speed, mover: walkMover, style, lane, pair: 0, gaitShift: r() * 3, scale: P.scale };
        for (let tries = 0; tries < 8 && crossesLens(base); tries++) base.offset += 3.1;
        if (crossesLens(base)) continue;
        if (style === 'parasol') base.shade = couple ? [0.3, 0.04] : [0.02, 0.02];
        human('walk', P, base);
        if (couple) {
          const other = person(r, style === 'parasol' ? r.pick(['man', 'man', 'woman', 'child']) : r.pick(['man', 'woman', 'child', 'child']));
          if (other.child) other.stride = 0.5;
          other.stride = Math.min(other.stride, P.stride * 1.2);
          human('walk', other, { path, offset: base.offset, speed, mover: walkMover, style: 'plain', lane, pair: 0.56, gaitShift: r() * 3 });
        }
      }
    }
  }

  // ---------- what the districts asked for ----------
  for (const s of of('walk')) if (s.path && !s.dance) preparePath(s.path.map((p) => [p.x, Math.max(p.y, layout.isLand(p.x, p.z) && !layout.waterAt(p.x, p.z) ? ground(p.x, p.z) : p.y), p.z]), { loop: !!s.loop, width: s.width || 3, style: s.style || null });

  const waterLevel = (x, z, fallback) => layout.waterAt(x, z)?.level ?? fallback;

  function fisher(s, seated) {
    const A = human('fish', r.pick(['man', 'man', 'elder', 'worker', 'man', 'child', 'woman']), at(s), { seated, drop: 0.36, cast: r.float(3.8, 6.2), castSide: r.float(-0.8, 0.8), fishColor: r.pick([0xc8d6e8, 0xe8a850, 0xb8c8a0]), basketX: r.pick([-0.55, 0.55]), radius: 9 });
    if (A.hat === null && r.chance(0.6) && !A.child) A.hat = r.pick(['kasa', 'suge']);
    A.basket = !seated || !!s.parent;
    if (seated) A.basket = false;
    if (s.hero) {
      // the fisher the film opens on: hero.js draws her up close; from afar she wears the same colours
      Object.assign(A, { hero: true, land: s.land, seated: true, body: 'F', head: 'bun', hat: null, scale: 0.96, headScale: 1.0, female: true, child: false, meta: [1, 0, A.meta[2], 0] });
      A.colors = A.colors.slice();
      for (const [i, v] of [[1, 0xede0c2], [5, 0xede0c2], [2, 0xc23430], [13, 0x2f4e3a], [8, 0xe0a030], [4, 0x1a1210]]) A.colors[i] = v;
    }
    if (s.parent) {
      s.parent.updateWorldMatrix(true, false);
      const e = s.parent.matrixWorld.elements;
      A.waterY = waterLevel(e[12], e[14], 0);
      return A;
    }
    // face the water: try the requested heading first, then fan out
    const p = s.position;
    A.waterY = p.y - 0.9;
    for (const dy of [0, 0.5, -0.5, 1.0, -1.0, 1.7, -1.7, Math.PI]) {
      for (const d of [A.cast, 3.2, 2.4]) {
        const yaw = s.yaw + dy, x = p.x + Math.sin(yaw) * d, z = p.z + Math.cos(yaw) * d;
        const w = layout.waterAt(x, z);
        if (w) { A.yaw = yaw; A.cast = d; A.castSide = 0; A.waterY = w.level; return A; }
      }
    }
    return A;
  }
  for (const s of of('fish')) fisher(s, s.pose === 'sit');

  for (const s of of('row')) {
    const A = human('row', r.pick(['worker', 'worker', 'man']), at(s), { seated: s.pose === 'sit', drop: 0.34, waterY: 0, radius: 6 });
    A.hat = r.pick(['kasa', 'kasa', 'band', 'suge']);
    if (s.parent) {
      s.parent.updateWorldMatrix(true, false);
      const e = s.parent.matrixWorld.elements;
      A.waterY = waterLevel(e[12], e[14], 0);
    } else A.waterY = waterLevel(s.position.x, s.position.z, s.position.y - 0.4);
  }

  // passengers: anyone else who was put on a boat
  for (const s of some('sit')) {
    let chair = !!s.parent || s.pose === 'chair' || s.pose === 'seat', drop = 0.36;
    if (!s.parent) {
      const h = s.position.y - ground(s.position.x, s.position.z);
      if (s.pose !== 'floor' && h > 0.22 && h < 0.9) { chair = true; drop = clamp(h, 0.3, 0.52); }
    }
    if (s.pose === 'floor') chair = false;
    const A = human('sit', crowdRole(r), at(s), { chair, drop, seiza: r.chance(0.7), fanning: r.chance(0.3) });
    if (s.onsen) {
      // bathers: bare shoulders above the water, so the clothing slots take the skin colour
      A.colors = A.colors.slice();
      for (const i of [1, 2, 3, 7, 8, 11, 12, 13]) A.colors[i] = A.colors[0];
      A.meta = [0, A.meta[1], A.meta[2], 0];
      A.hat = null; A.fanning = false;
    }
    if (!s.parent) occupy(s.position.x, s.position.z, 0.4);
  }

  for (const s of some('vendor')) { human('vendor', r.pick(['worker', 'woman', 'man', 'woman', 'elder', 'crone']), at(s)); if (!s.parent) occupy(s.position.x, s.position.z, 0.5); }
  for (const s of some('shop')) { human('shop', r.pick(['woman', 'woman', 'man', 'elder', 'child', 'crone']), at(s)); if (!s.parent) occupy(s.position.x, s.position.z, 0.45); }

  /** Group spots that sit close together. */
  function cluster(list, d) {
    const groups = [];
    for (const s of list) {
      const g = !s.parent && groups.find((q) => !q[0].parent && q.some((o) => o.position.distanceTo(s.position) < d));
      if (g) g.push(s); else groups.push([s]);
    }
    return groups;
  }

  function picnicGroup(x, y, z, n, members = null, parent = null) {
    const subs = ['drink', 'eat', 'laugh', 'point', 'fan', 'drink', 'eat'];
    const first = r.int(0, subs.length - 1);
    const a0 = r.float(0, TAU);
    for (let i = 0; i < n; i++) {
      let px, py, pz, yaw;
      if (members) {
        px = members[i].position.x; py = members[i].position.y; pz = members[i].position.z;
        yaw = Math.hypot(x - px, z - pz) > 0.3 ? facing(px, pz, x, z) : members[i].yaw;
      } else {
        const a = a0 + (i / n) * TAU + r.float(-0.2, 0.2), rad = r.float(0.92, 1.08);
        px = x + Math.sin(a) * rad; pz = z + Math.cos(a) * rad; py = parent ? y : ground(px, pz);
        yaw = a + Math.PI;
      }
      const role = i === 2 && r.chance(0.5) ? 'child' : r.pick(['woman', 'woman', 'man', 'man', 'elder', 'gentleman']);
      const A = human('picnic', role, { x: px, y: py + 0.02, z: pz, yaw }, { sub: subs[(first + i) % subs.length], seiza: r.chance(0.65) });
      if (A.hat === 'kasa') A.hat = null;
    }
    if (parent) return;
    // the mat and everything on it lie with the slope
    const gx = clamp((ground(x + 1, z) - ground(x - 1, z)) / 2, -0.4, 0.4), gz = clamp((ground(x, z + 1) - ground(x, z - 1)) / 2, -0.4, 0.4);
    const pitch = -Math.atan(gx * Math.sin(a0) + gz * Math.cos(a0)), roll = Math.atan(gx * Math.cos(a0) - gz * Math.sin(a0));
    const lay = statics.length;
    statics.push({ name: 'rug', x, y: y + 0.01, z, yaw: a0, pitch, roll, sx: 2.7, sy: 1, sz: 2.5, color: r.pick([0xb8221e, 0xb8221e, 0x8a1c3a, 0x2c4a7a]), radius: 3 });
    statics.push({ name: 'bento', x: x + 0.18, y: y + 0.03, z: z - 0.05, yaw: a0 + 0.4, radius: 1 });
    statics.push({ name: 'bento', x: x - 0.25, y: y + 0.03, z: z + 0.2, yaw: a0 - 0.7, sx: 0.75, sy: 1, sz: 0.75, radius: 1 });
    statics.push({ name: 'bottle', x: x - 0.12, y: y + 0.035, z: z - 0.3, yaw: 0, color: 0xf4efe4, radius: 1 });
    statics.push({ name: 'bottle', x: x + 0.0, y: y + 0.035, z: z - 0.34, yaw: 0, color: 0x9ab0c8, radius: 1 });
    for (let i = 0; i < 4; i++) statics.push({ name: 'cup', x: x + Math.sin(i * 1.7 + a0) * 0.48, y: y + 0.035, z: z + Math.cos(i * 1.7 + a0) * 0.48, yaw: 0, color: 0xf0ead8, radius: 1 });
    for (let i = lay + 1; i < statics.length; i++) statics[i].y += gx * (statics[i].x - x) + gz * (statics[i].z - z) + 0.01;
    occupy(x, z, 1.7);
  }
  /** Someone on a bench or porch with a cup of tea. */
  const onSeat = (place, y, x, z) => human('tea', r.pick(['woman', 'gentleman', 'elder', 'crone', 'man', 'woman']), place, { chair: true, drop: clamp(y - ground(x, z), 0.3, 0.52), host: false, teaPhase: r() });
  // spots that come with seats are already furnished by their district: fill the seats, add nothing
  const laid = of('picnic').filter((s) => s.seats);
  for (const s of laid.filter((q) => q.bench)) for (const [x, y, z, yaw] of s.seats) onSeat({ x, y, z, yaw }, y, x, z);
  const rugs = laid.filter((q) => !q.bench);
  for (const s of thin(rugs, Math.floor(PICNICKERS / 3.4))) {
    const seats = s.seats.slice(0, r.int(3, 4)).map(([x, y, z, yaw]) => ({ position: { x, y, z }, yaw }));
    picnicGroup(s.position.x, s.position.y, s.position.z, seats.length, seats, true);
    occupy(s.position.x, s.position.z, 1.7);
  }

  const parties = cluster(of('picnic').filter((s) => !s.seats), 3.2);
  const heads = parties.reduce((n, g) => n + Math.max(g.length, 3.5), 0);
  for (const g of thin(parties.map((g) => ({ g })), Math.round(parties.length * Math.min(1, PICNICKERS / Math.max(1, heads)))).map((q) => q.g)) {
    let x = 0, y = 0, z = 0;
    for (const s of g) { x += s.position.x; y += s.position.y; z += s.position.z; }
    x /= g.length; y /= g.length; z /= g.length;
    if (g.length >= 3) picnicGroup(x, y, z, g.length, g);
    else picnicGroup(x, y, z, r.int(3, 4));
  }

  function sweeper(place, role = null) { return human('sweep', role || r.pick(['worker', 'woman', 'elder', 'worker', 'crone']), place, { radius: 3 }); }
  for (const s of some('sweep')) sweeper(at(s), s.monk || layout.zoneAt(s.position.x, s.position.z) === 'temple' ? 'monk' : null);

  for (const s of some('carry')) {
    if (s.path) preparePath(s.path.map((p) => [p.x, p.y, p.z]), { loop: !!s.loop, width: 2, style: 'yoke', density: 0.5, roles: ['worker', 'farmer', 'farmwife'] });
    else human('carry', r.pick(['worker', 'farmer', 'farmwife']), at(s));
  }

  function farmer(x, z, yaw, paddy, parent = null) {
    const role = r.pick(['farmer', 'farmwife', 'farmer']);
    if (paddy) {
      const y = Math.min(ground(x, z), paddy.level - 0.08);
      human('plant', role, { x, y, z, yaw }, { waterY: paddy.level, radius: 3 });
    } else human('hoe', role, parent || { x, y: ground(x, z), z, yaw }, { radius: 3 });
    occupy(x, z, 0.8);
  }
  for (const s of some('farm')) {
    const paddy = paddyAt(s.position.x, s.position.z);
    if (paddy) farmer(s.position.x, s.position.z, s.yaw, paddy);
    else if (s.pose === 'plant') human('plant', r.pick(['farmer', 'farmwife']), at(s), { waterY: s.position.y + 0.1 });
    else human('hoe', r.pick(['farmer', 'farmwife']), at(s), { radius: 3 });
  }

  const inTemple = (p) => ['temple', 'shrine'].includes(layout.zoneAt(p.x, p.z));
  for (const s of of('pray')) {
    const monk = s.monk || (inTemple(s.position) && r.chance(0.4));
    human(monk && r.chance(0.6) ? 'chant' : 'pray', monk ? 'monk' : r.pick(['woman', 'man', 'elder', 'crone', 'child', 'woman']), at(s));
  }

  function drummer(place) {
    return human('drum', 'drummer', place, { lifts: [0, 0], drumShift: r.pick([0, 0, 8]), radius: 3 });
  }
  // a district that registers a drum spot has built the drum: stand a comfortable stroke from its head
  const drums = of('drum');
  for (const s of drums) {
    const tower = drums.some((o) => o !== s && o.position.distanceTo(s.position) < 3.5);   // the market tower seats a pair
    const step = (tower ? 0.84 : 0.46) - 0.6;                                              // head distance from the spot
    const place = at(s);
    place.x += Math.sin(s.yaw) * step; place.z += Math.cos(s.yaw) * step;
    drummer(place).hasDrum = true;
  }

  function kiteFlyer(x, y, z, role) {
    const yaw = windYaw + r.float(-0.25, 0.25);
    const k = { dist: r.float(9, 16), h: r.float(8, 14), wx: Math.sin(yaw), wz: Math.cos(yaw), size: r.float(1.0, 1.5), color: r.pick([0xffffff, 0xffe0b0, 0xffd0d0, 0xd0e8ff]), phase: r.float(0, TAU) };
    human('kite', role, { x, y, z, yaw }, { kite: k, radius: 20 });
    occupy(x, z, 0.8);
  }
  for (const s of of('kite')) kiteFlyer(s.position.x, s.position.y, s.position.z, r.pick(['child', 'child', 'man', 'child']));

  function teaGroup(host, guests) {
    const make = (role, place, extra) => human('tea', role, place, { seiza: true, ...extra });
    const phase = r();
    const h = make(r.pick(['woman', 'woman', 'gentleman']), host, { host: true, teaPhase: phase });
    for (const g of guests) make(r.pick(['woman', 'gentleman', 'elder', 'crone', 'man']), g, { host: false, teaPhase: phase });
    return h;
  }
  const raised = (s) => !s.parent && s.position.y - ground(s.position.x, s.position.z) > 0.22;
  for (const s of thin(of('tea').filter(raised), BENCH_DRINKERS)) onSeat(at(s), s.position.y, s.position.x, s.position.z);
  for (const g of thin(cluster(of('tea').filter((s) => !raised(s)), 3.4).map((g) => ({ g })), TEA_GROUPS).map((q) => q.g)) {
    const s = g[0], p = s.position;
    if (g.length > 1) teaGroup(at(s), g.slice(1).map((o) => ({ x: o.position.x, y: o.position.y, z: o.position.z, yaw: facing(o.position.x, o.position.z, p.x, p.z) })));
    else {
      const guests = [];
      if (!s.parent) for (const da of r.chance(0.5) ? [-0.35, 0.4] : [0.05]) {
        const a = s.yaw + da;
        guests.push({ x: p.x + Math.sin(a) * 1.3, y: p.y, z: p.z + Math.cos(a) * 1.3, yaw: a + Math.PI });
      }
      teaGroup(at(s), guests);
    }
    if (!s.parent) occupy(p.x, p.z, 1.6);
  }

  let benches = 0;
  function carpenter(place) { return human('woodwork', 'worker', place, { hammer: benches++ % 3 === 2, radius: 3 }); }
  // in the village the work is splitting wood, in the city sawing
  for (const s of some('woodwork')) {
    const A = carpenter(at(s));
    if (layout.zoneAt(s.position.x, s.position.z) === 'village') A.hammer = true;
  }

  // ---------- animals the districts asked for ----------
  // coat, patches, pattern (6 tabby streaks, 9 calico blotches)
  const CAT_COATS = [[0xd8853a, 0x9a4a18, 6], [0x2a2628, 0x5a5050, 0], [0xf2ece0, 0xd8853a, 9], [0x8a847c, 0x3a342e, 6], [0xf4f0e8, 0x2a2628, 9]];
  function cat(place) {
    const k = r.pick(CAT_COATS);
    beast('cat', 'cat', place, { colors: [k[0], k[0], k[1], 0xf4ede0, k[0], 0, 0, 0x14100c, 0xe89a92, 0xd8a028, 0, 0xf4efe6], meta: [k[2], 0, r(), 0.4], scale: r.float(0.95, 1.2), radius: 1.2 });
  }
  for (const s of some('cat')) cat(at(s));

  function deer(x, y, z, yaw) {
    const stag = r.chance(0.4), fawn = !stag && r.chance(0.3);
    const fur = r.pick([0xa4602c, 0x96582c, 0xb06c34]);
    beast('deer', stag ? 'stag' : 'doe', { x, y, z, yaw }, { colors: [fur, fur, 0xf4e6c8, 0xe8d4ae, 0xc8ab80, 0x4a3426, 0, 0x1a120e, 0xc8887a], meta: [8, 0, r(), 0], scale: fawn ? r.float(0.6, 0.72) : stag ? r.float(1.05, 1.15) : r.float(0.92, 1.02), alert: r.chance(0.3), radius: 2.5 });
    occupy(x, z, 1.3);
  }
  for (const s of some('deer')) deer(s.position.x, s.position.y, s.position.z, s.yaw || r.float(0, TAU));

  function wader(x, y, z, yaw) {
    beast('wader', 'wader', { x, y, z, yaw }, { colors: [0xf4f1ea, 0xf4f1ea, 0, 0, 0, 0x3a3634, 0xf4f1ea, 0x141216, 0xd8201a, 0x8a9050], scale: r.float(1.0, 1.15), radius: 2 });
    occupy(x, z, 1.0);
  }
  for (const s of of('crane')) wader(s.position.x, s.position.y, s.position.z, s.yaw || r.float(0, TAU));

  function sparrow(place) {
    beast('percher', 'sparrow', place, { colors: [0x8a5c38, 0x8a5c38, 0, 0, 0, 0x5a4030, 0x6a3a22, 0x161010, 0x6a3a22, 0x3a2a1a], scale: r.float(0.9, 1.15), radius: 0.6 });
  }
  for (const s of some('perch')) sparrow(at(s));

  // ---------- koi ----------
  const KOI = [[0xf4f0e6, 0xe2501c, 0x18121a, 1], [0xf08018, 0xf4f0e6, 0x18121a, 0], [0xf4f0e6, 0xd42a1a, 0x18121a, 0], [0xf2c030, 0xf6d870, 0x6a4a10, 0], [0x1c1a22, 0xe8601c, 0xf4f0e6, 1], [0xe8e4da, 0x3a3a48, 0xe2501c, 1]];
  function koiSchool(cx, y, cz, radius, n, rMin = 0.35) {
    for (let i = 0; i < n; i++) {
      const k = r.pick(KOI);
      const orbit = radius * r.float(rMin, 1), w = r.sign() > 0 ? 1 : -1, speed = r.float(0.22, 0.5), a0 = r.float(0, TAU), wob = r.float(0, TAU);
      beast('koi', 'koi', { x: cx, y, z: cz }, {
        colors: [k[0], k[0], k[1], k[0], 0, 0, 0, 0x100c10, k[2]], meta: [9, 0, r(), k[3]], scale: r.float(0.8, 1.35), swim: r.float(2.6, 4.2), radius: 1,
        mover(A, t) {
          const a = a0 + (t * speed * w) / Math.max(0.6, orbit) ;
          const rr = orbit * (1 + 0.18 * Math.sin(t * 0.31 + wob) + 0.08 * Math.sin(t * 0.83 + wob * 2));
          const rn = orbit * (1 + 0.18 * Math.sin((t + 0.2) * 0.31 + wob) + 0.08 * Math.sin((t + 0.2) * 0.83 + wob * 2));
          const an = a + (0.2 * speed * w) / Math.max(0.6, orbit);
          A.x = cx + Math.sin(a) * rr; A.z = cz + Math.cos(a) * rr;
          A.y = y + 0.012 * Math.sin(t * 0.7 + wob);
          A.yaw = Math.atan2(cx + Math.sin(an) * rn - A.x, cz + Math.cos(an) * rn - A.z);
        },
      });
    }
  }
  const koiSpots = of('koi');
  if (koiSpots.length) {
    for (const g of cluster(koiSpots, 2.5)) {
      const p = g[0].position;
      koiSchool(p.x, p.y - 0.045, p.z, g[0].radius || 1.6, clamp(g.length * 2, 3, 9));
    }
  } else for (const pond of layout.ponds) koiSchool(pond.x, pond.level - 0.05, pond.z, pond.r - 1.2, 18, 0.25);

  // ---------- fill the gaps from the plan itself ----------
  fillRoads();
  spawnWalkers();

  function fillRoads() {
    const covered = (x, z, reach) => paths.some((p) => p.pts.some((q, i) => i % 2 === 0 && Math.abs(q[0] - x) < reach && Math.abs(q[2] - z) < reach));
    const add = (stretch, road) => {
      if (stretch.length < 4) return;
      const every = SHOWPIECE[road.name];
      if (every) return preparePath(stretch, { width: road.width - 2.4, every });
      let hits = 0;
      for (const q of stretch) if (covered(q[0], q[2], road.width / 2 + 2)) hits++;
      if (hits > stretch.length * 0.4) return;
      const city = road.kind !== 'path';
      preparePath(stretch, { width: city ? road.width - 1.6 : Math.min(road.width, 2.2), density: city ? 0.85 : 0.4, roles: city ? null : ['farmer', 'farmwife', 'child', 'woman', 'elder', 'man', 'worker'] });
    };
    for (const road of layout.roads) {
      const gaps = layout.bridges.filter((b) => b.road === road.name).map((b) => [b.a, b.b]);
      let stretch = [];
      for (let i = 0; i + 1 < road.pts.length; i++) {
        const a = road.pts[i], b = road.pts[i + 1], len = Math.hypot(b[0] - a[0], b[1] - a[1]);
        for (let s = 0; s <= len; s += 2) {
          const x = a[0] + ((b[0] - a[0]) * s) / len, z = a[1] + ((b[1] - a[1]) * s) / len;
          const onBridge = gaps.some(([g0, g1]) => layout.segDist(x, z, g0[0], g0[2], g1[0], g1[2]).d < 2.2);
          const bad = onBridge || layout.waterAt(x, z, 0.8) || layout.rimDistance(x, z) < 2 || footprints.blocked(x, z, 0.6, { only: ['building'] });
          if (bad) { add(stretch, road); stretch = []; continue; }
          stretch.push([x, ground(x, z), z]);
        }
      }
      add(stretch, road);
    }
    // pilgrims on the torii steps
    const torii = layout.toriiPath;
    if (!covered(torii[30][0], torii[30][2], 4)) preparePath(torii.map((p) => [p[0], p[1], p[2]]), { width: 1.6, density: 0.8, roles: ['woman', 'man', 'elder', 'monk', 'child', 'monk', 'crone'] });
  }

  // fishers on the piers and the lake shore
  for (const pier of layout.HARBOUR.piers) {
    if (near('fish', pier.x1, pier.z, 6)) continue;
    const y = layout.HARBOUR.deckY + 0.06;
    fisher({ position: { x: pier.x1 + 0.3, y, z: pier.z + pier.width / 2 - 0.75 }, yaw: -Math.PI / 2 }, false);
    fisher({ position: { x: pier.x1 + 3.4, y: y + 0.02, z: pier.z + pier.width / 2 - 0.18 }, yaw: 0 }, true);
    fisher({ position: { x: pier.x1 + 9, y, z: pier.z - pier.width / 2 + 0.55 }, yaw: Math.PI }, false);
  }
  if (of('fish').length < 14) {
    const poly = layout.lake.polygon;
    let placed = 0;
    for (let i = 3; i < poly.length && placed < 8; i += 9) {
      const [x, z] = poly[i];
      if (x > -4) continue;
      const a = poly[(i + 1) % poly.length], b = poly[(i - 1 + poly.length) % poly.length];
      let nx = a[1] - b[1], nz = b[0] - a[0];
      const l = Math.hypot(nx, nz) || 1; nx /= l; nz /= l;
      if (layout.pointInPolygon(x + nx, z + nz, poly)) { nx = -nx; nz = -nz; }
      const px = x + nx * 1.0, pz = z + nz * 1.0;
      if (near('fish', px, pz, 6) || !free(px, pz, 0.5)) continue;
      fisher({ position: { x: px, y: ground(px, pz), z: pz }, yaw: Math.atan2(-nx, -nz) }, false);
      occupy(px, pz, 0.8);
      placed++;
    }
  }

  // hanami under the blossoms
  for (const lawn of layout.HANAMI_LAWNS) {
    if (near('picnic', lawn.x, lawn.z, lawn.r + 3)) continue;
    let made = 0;
    for (let i = 0; i < 40 && made < (lawn.r > 16 ? 4 : 3); i++) {
      const a = r.float(0, TAU), d = Math.sqrt(r()) * (lawn.r - 2.5);
      const x = lawn.x + Math.sin(a) * d, z = lawn.z + Math.cos(a) * d;
      if (!free(x, z, 1.8)) continue;
      picnicGroup(x, ground(x, z), z, r.int(3, 5));
      made++;
    }
  }

  function scatter(n, cx, cz, rmin, rmax, rad, fn, tries = 60) {
    let made = 0;
    for (let i = 0; i < tries && made < n; i++) {
      const a = r.float(0, TAU), d = r.float(rmin, rmax);
      const x = cx + Math.sin(a) * d, z = cz + Math.cos(a) * d;
      if (!free(x, z, rad)) continue;
      fn(x, ground(x, z), z, a);
      occupy(x, z, rad);
      made++;
    }
    return made;
  }

  // the market
  if (!near('vendor', 130, 55, 22) && !near('shop', 130, 55, 22)) {
    for (const [x, z, yaw] of [[121, 48, 0], [130, 47, 0.1], [139, 49, -0.2], [141, 61, -Math.PI / 2]]) {
      if (!free(x, z, 0.5)) continue;
      human('vendor', r.pick(['worker', 'woman', 'man']), { x, y: ground(x, z), z, yaw });
      const bx = x + Math.sin(yaw) * 1.5 + r.float(-0.3, 0.3), bz = z + Math.cos(yaw) * 1.5;
      human('shop', r.pick(['woman', 'man', 'child', 'crone']), { x: bx, y: ground(bx, bz), z: bz, yaw: yaw + Math.PI + r.float(-0.3, 0.3) });
      occupy(x, z, 1.4);
    }
  }

  // ---------- the festival: a bon dance round the drum tower, and the town come to see it ----------
  function bonMover(A, t) {
    const { cx, cz, rad, a0, y } = A.ring;
    const beat = (t + A.lag) / BEAT, bar = Math.floor(beat / 8), u = beat - bar * 8;
    // six steps on through the figure, holding through the clap and drawing back once
    const step = u < 4 ? u : u < 5 ? 4 : u < 6 ? 4 - 0.7 * (u - 5) : 3.3 + (u - 6) * 1.35;
    const ang = a0 - ((bar * 6 + step) * 0.25) / rad;
    A.x = cx + Math.cos(ang) * rad; A.z = cz + Math.sin(ang) * rad; A.y = y;
    // along the ring, turning in to the tower as the hands go up and out again on the sweep
    A.yaw = Math.atan2(Math.sin(ang), -Math.cos(ang)) + 0.45 + 0.7 * Math.sin((Math.PI * beat) / 4);
  }

  const dance = of('walk').find((s) => s.dance && s.path);
  if (dance) {
    const n = dance.path.length - 1;
    let cx = 0, cz = 0;
    for (let i = 0; i < n; i++) { cx += dance.path[i].x / n; cz += dance.path[i].z / n; }
    const y = ground(cx + 7, cz), rad = 6.25, count = 24;
    for (let i = 0; i < count; i++) {
      const role = r.pick(['woman', 'woman', 'woman', 'woman', 'man', 'man', 'child', 'woman', 'elder']);
      const P = person(r, role);
      const small = role === 'child';
      human('bon', P, { mover: bonMover, ring: { cx, cz, rad, a0: (i / count) * TAU, y } }, { lag: r.float(-0.05, 0.05), fan: !small && r.chance(0.3), radius: 2.6, detail: 0.72 });
    }
    // the onlookers, in knots, facing the tower
    let made = 0;
    for (let tries = 0; tries < 900 && made < 40; tries++) {
      const a = r.float(0, TAU), d = r.float(8.3, 13);
      const x = cx + Math.cos(a) * d * 1.15, z = cz + Math.sin(a) * d * 0.82;
      if (!free(x, z, 0.36) || inShot(x, z)) continue;
      const knot = r.chance(0.6) ? 3 : 2;
      for (let k = 0; k < knot && made < 40; k++) {
        const px = x + (k ? r.float(-0.9, 0.9) : 0), pz = z + (k ? r.float(-0.9, 0.9) : 0);
        if (k && (!free(px, pz, 0.34) || inShot(px, pz))) continue;
        const role = r.pick(['woman', 'woman', 'man', 'man', 'child', 'child', 'elder', 'crone', 'worker', 'gentleman']);
        human('cheer', role, { x: px, y: ground(px, pz), z: pz, yaw: facing(px, pz, cx, cz) + r.float(-0.35, 0.35) }, { lag: r.float(-0.08, 0.08), clapper: r.chance(0.55), fan: r.chance(0.18), detail: 0.72 });
        occupy(px, pz, 0.36);
        made++;
      }
    }
    // people streaming in along the street and across the square
    const way = (pts, every, width) => preparePath(pts.map(([x, z]) => [x, ground(x, z), z]), { width, every, style: null });
    way([[105.6, 34], [106, 52], [105.4, 70], [106.4, 92]], 4.2, 3.2);
    way([[110.8, 96], [109.2, 78], [111, 56], [110.6, 36]], 5.2, 3.0);
    way([[97, 72.4], [106, 71.4], [115, 64.6], [122, 63.2], [134, 63.4]], 3.6, 1.6);
    way([[99, 77], [105, 74], [112, 72], [118, 70]], 3.0, 1.4);
    way([[99.5, 68], [106, 62], [113, 61], [119, 61.5]], 3.2, 1.4);
    way([[102, 88], [101.5, 78], [105, 72], [110.5, 68], [116, 68]], 2.8, 1.6);
  }

  // little conversations and admirers along the streets and water
  const haunts = [[130, 56, 3, 11], [108, 74, 4, 16], [40, 48, 2, 14], [86, -44, 3, 14], [13, 92, 1, 3], [-96, 207, 9, 17], [60, 24, 3, 12], [186, 74, 4, 14], [-150, -40, 4, 12]];
  for (const [cx, cz, a, b] of haunts) {
    scatter(3, cx, cz, a, b, 0.7, (x, y, z) => {
      for (let t = 4; t <= 6.7; t += 0.15) if (lensGap(x, z, t) < 6.5) return;   // nobody standing full-face in the film's way
      if (r.chance(0.55)) {
        const yaw = r.float(0, TAU), turn = r();
        const x2 = x + Math.sin(yaw) * 0.95, z2 = z + Math.cos(yaw) * 0.95;
        human('chat', crowdRole(r), { x, y, z, yaw }, { turn });
        if (free(x2, z2, 0.3)) human('chat', crowdRole(r), { x: x2, y: ground(x2, z2), z: z2, yaw: yaw + Math.PI }, { turn: turn + 0.5 });
      } else {
        const sun = ctx.env.sunDirection;
        const yaw = Math.atan2(sun.x, sun.z) + r.float(-0.8, 0.8);
        const P = person(r, r.pick(['woman', 'woman', 'man', 'child', 'elder']));
        human('gaze', P, { x, y, z, yaw }, { pointer: r.chance(0.4), shade: P.female && r.chance(0.6) ? [0.02, 0.02] : null });
      }
    });
  }

  // rice terraces
  if (of('farm').length < 10) {
    let made = 0;
    for (let i = 0; i < layout.paddies.length && made < 16; i += 2) {
      const p = layout.paddies[i];
      let x = 0, z = 0;
      for (const v of p.polygon) { x += v[0]; z += v[1]; }
      x /= p.polygon.length; z /= p.polygon.length;
      for (const dz of r.chance(0.5) ? [-2.5, 2.2] : [0]) {
        const px = x + r.float(-2, 2), pz = z + dz;
        if (!layout.pointInPolygon(px, pz, p.polygon) || near('farm', px, pz, 3)) continue;
        farmer(px, pz, r.float(-2.2, -0.9), p);
        made++;
      }
    }
    for (const f of layout.fields) if (!near('farm', f.x, f.z, 8)) farmer(f.x + r.float(-3, 3), f.z + r.float(-2, 2), r.float(0, TAU), null);
  }

  // temple, shrine, pagoda court
  const praysNear = (x, z, d) => near('pray', x, z, d);
  if (!praysNear(-93, -90, 40)) {
    for (const [x, z] of [[-103, -97.5], [-100.5, -97], [-97.5, -97.8]]) if (free(x, z, 0.4)) { human(r.chance(0.6) ? 'pray' : 'chant', 'monk', { x, y: ground(x, z), z, yaw: Math.PI }); occupy(x, z, 0.5); }
    for (const [x, z] of [[-90, -76], [-86, -66]]) if (free(x, z, 0.6) && !near('sweep', x, z, 5)) sweeper({ x, y: ground(x, z), z, yaw: r.float(0, TAU) }, 'monk');
  }
  const S = layout.SHRINE;
  if (!praysNear(S.x, S.z, S.r + 4)) {
    for (const [dx, dz, role] of [[-1.3, 7, 'woman'], [0.1, 7.3, 'elder'], [1.5, 6.9, 'child'], [6, 9, 'monk']]) {
      const x = S.x + dx, z = S.z + dz;
      if (free(x, z, 0.4)) { human('pray', role, { x, y: ground(x, z), z, yaw: Math.PI }); occupy(x, z, 0.5); }
    }
  }
  if (!of('drum').length) {
    for (const [x, z] of [[68.5, -53.5], [87.5, -53.5], [91.5, -55]]) if (free(x, z, 1.0)) { drummer({ x, y: ground(x, z), z, yaw: r.float(-0.2, 0.2) }); occupy(x, z, 1.3); }
  }

  // children with kites on the western lawns
  if (of('kite').length < 3) {
    for (const [cx, cz] of [[-128, 168], [-82, 224], [128, 182], [-176, 30]]) scatter(2, cx, cz, 2, 13, 1.2, (x, y, z) => kiteFlyer(x, y, z, r.pick(['child', 'child', 'man'])));
  }

  // village chores
  if (!of('tea').length) {
    const h = layout.TEA_HOUSE;
    scatter(1, h.x + Math.sin(h.yaw) * 7, h.z + Math.cos(h.yaw) * 7, 0, 3, 1.6, (x, y, z) => {
      const yaw = h.yaw;
      teaGroup({ x, y, z, yaw }, [-0.4, 0.45].map((d) => ({ x: x + Math.sin(yaw + d) * 1.3, y, z: z + Math.cos(yaw + d) * 1.3, yaw: yaw + d + Math.PI })));
      statics.push({ name: 'rug', x: x + Math.sin(yaw) * 0.65, y, z: z + Math.cos(yaw) * 0.65, yaw, sx: 2.8, sy: 1, sz: 2.6, color: 0xb8221e, radius: 3 });
    });
  }
  const houses = layout.villagePads.slice(0, 9);
  const front = (h, ahead, side) => [h.x + Math.sin(h.yaw) * (h.d / 2 + ahead) + Math.cos(h.yaw) * side, h.z + Math.cos(h.yaw) * (h.d / 2 + ahead) - Math.sin(h.yaw) * side];
  if (!of('woodwork').length) for (const i of [2, 5]) {
    const [x, z] = front(houses[i], 2.2, 2.5);
    if (free(x, z, 1.1)) { carpenter({ x, y: ground(x, z), z, yaw: houses[i].yaw }); occupy(x, z, 1.4); }
  }
  if (of('sweep').length < 4) {
    for (const i of [0, 4, 6]) {
      const [x, z] = front(houses[i], 1.6, -2);
      if (free(x, z, 0.8)) { sweeper({ x, y: ground(x, z), z, yaw: houses[i].yaw + r.float(-0.6, 0.6) }); occupy(x, z, 1); }
    }
    for (const [x, z] of [[104, 60], [62, 40], [112, -38]]) if (free(x, z, 0.8)) { sweeper({ x, y: ground(x, z), z, yaw: r.float(0, TAU) }); occupy(x, z, 1); }
  }
  if (of('cat').length < 6) {
    houses.forEach((h, i) => { if (i % 2) return; const [x, z] = front(h, 0.8, r.float(-3, 3)); if (free(x, z, 0.3)) cat({ x, y: ground(x, z), z, yaw: h.yaw + r.float(-0.8, 0.8) }); });
    for (const [x, z] of [[13.5, 70], [112.5, 66], [105, 30]]) if (free(x, z, 0.3)) cat({ x, y: ground(x, z), z, yaw: r.float(0, TAU) });
  }
  if (of('deer').length < 6) {
    for (const [cx, cz, n] of [[-30, -92, 3], [-140, -96, 3], [-66, 190, 3], [-236, -100, 3], [-20, -130, 2]]) scatter(n, cx, cz, 0, 14, 1.4, (x, y, z) => deer(x, y, z, r.float(0, TAU)));
  }
  if (of('crane').length < 5) {
    let made = 0;
    for (let i = 1; i < layout.paddies.length && made < 7; i += 3) {
      const p = layout.paddies[i], v = p.polygon[1], w = p.polygon[p.polygon.length - 2];
      const x = v[0] + (w[0] - v[0]) * r.float(0.3, 0.7), z = v[1] + (w[1] - v[1]) * r.float(0.3, 0.7);
      wader(x, p.level - 0.3, z, r.float(0, TAU));
      made++;
    }
  }

  // ---------- birds in the air ----------
  const CRANE = [0xf6f3ec, 0xf6f3ec, 0, 0, 0, 0x2c2a2c, 0x17141a, 0x17141a, 0xd8201a, 0x9a9858];
  /** A V of cranes on an elliptical course. */
  function flock(n, cx, cy, cz, rx, rz, speed, { dir = 1, start = 0, spread = 1.7, scale = 1.25, tilt = 6 } = {}) {
    const omega = (dir * speed) / ((rx + rz) / 2);
    for (let i = 0; i < n; i++) {
      const rank = Math.ceil(i / 2), side = i % 2 ? 1 : -1;
      const back = rank * spread * 1.35 + r.float(-0.3, 0.3), out = side * rank * spread + r.float(-0.3, 0.3), lift = r.float(-0.4, 0.4);
      beast('flyer', 'crane', {}, {
        colors: CRANE, scale: scale * r.float(0.92, 1.06), flapRate: r.float(4.1, 4.7), flapAmp: r.float(0.9, 1.1), glides: 0.5, radius: 3,
        mover(A, t) {
          const a = start + omega * t - (back * dir) / ((rx + rz) / 2);
          const x = cx + Math.sin(a) * rx, z = cz + Math.cos(a) * rz;
          const hx = Math.cos(a) * rx * dir, hz = -Math.sin(a) * rz * dir;
          const hl = Math.hypot(hx, hz) || 1;
          A.x = x + (hz / hl) * out; A.z = z - (hx / hl) * out;
          A.y = cy + lift + Math.sin(a * 3 + 1) * tilt + Math.sin(t * 1.1 + i) * 0.25;
          A.yaw = Math.atan2(hx, hz);
          A.pitch = -0.04;
          A.roll = -dir * 0.14;
        },
      });
    }
  }
  flock(9, 110, 54, 30, 150, 100, 10, { start: 3.6 });
  flock(7, -52, 24, 78, 84, 58, 8, { dir: -1, start: 1.2, tilt: 3 });
  flock(5, 0, 104, -160, 130, 100, 9, { start: 0.5 });
  flock(7, -205, 38, 66, 66, 92, 8.5, { dir: -1, start: 4.0, tilt: 4 });
  flock(11, 0, 66, 10, 390, 360, 12, { start: 1.0, spread: 2.6, scale: 1.6, tilt: 14 });
  flock(3, 78, 42, -66, 34, 34, 7.5, { start: 2.2, spread: 2.1, tilt: 3 });
  flock(3, 96, 17, 66, 62, 30, 7, { dir: -1, start: 0, spread: 2.0, tilt: 2 });

  function swarm(n, cx, cy, cz, radius, geo, colors, { speed = 1, scale = 1, flap = 16, height = 3 } = {}) {
    for (let i = 0; i < n; i++) {
      const rx = radius * r.float(0.35, 1), rz = radius * r.float(0.35, 1), w = r.sign() * r.float(0.25, 0.55) * speed, a0 = r.float(0, TAU), h = r.float(-height, height), wob = r.float(0, TAU);
      const ox = r.float(-radius, radius) * 0.4, oz = r.float(-radius, radius) * 0.4;
      const pos = (t, out) => {
        const a = a0 + w * t;
        out[0] = cx + ox + Math.sin(a) * rx + Math.sin(a * 2.7 + wob) * radius * 0.12;
        out[1] = cy + h + Math.sin(a * 1.9 + wob) * height * 0.7 + Math.sin(t * 2.3 + wob) * 0.25;
        out[2] = cz + oz + Math.cos(a) * rz + Math.cos(a * 3.1 + wob) * radius * 0.12;
        return out;
      };
      const q = [0, 0, 0], q2 = [0, 0, 0];
      beast('flyer', geo, {}, {
        colors, scale: scale * r.float(0.85, 1.15), flapRate: flap * r.float(0.85, 1.2), flapAmp: 1.15, glides: r.float(1.4, 2.4), radius: 1.2,
        mover(A, t) {
          pos(t, q); pos(t + 0.15, q2);
          A.x = q[0]; A.y = q[1]; A.z = q[2];
          const dx = q2[0] - q[0], dy = q2[1] - q[1], dz = q2[2] - q[2];
          A.yaw = Math.atan2(dx, dz);
          A.pitch = -Math.atan2(dy, Math.hypot(dx, dz));
          A.roll = Math.sign(w) * -0.3;
        },
      });
    }
  }
  const SPARROW = [0x9a6a44, 0x7a5030, 0, 0, 0, 0x4a3426, 0x6a3a22, 0x161010, 0x6a3a22, 0x3a2a1a];
  const SWALLOW = [0x222a44, 0x222a44, 0, 0, 0, 0x181c30, 0xb84a30, 0x101018, 0xb84a30, 0x141418];
  const GULL = [0xf2efe8, 0xd8d8dc, 0, 0, 0, 0xc8a040, 0xf2efe8, 0x1a1a1e, 0xd8a030, 0xe0a828];
  swarm(16, 78, 30, -62, 18, 'sparrow', SPARROW, { height: 5 });
  swarm(12, 128, 11, 56, 14, 'sparrow', SWALLOW, { speed: 1.5, scale: 1.1 });
  swarm(10, -214, 16, -6, 20, 'sparrow', SPARROW, { height: 3 });
  swarm(8, 46, 9, 26, 24, 'sparrow', SWALLOW, { speed: 1.4, height: 2 });
  swarm(10, -10, 13, 92, 34, 'gull', GULL, { speed: 0.55, flap: 8, height: 4 });
  swarm(5, -90, 20, 70, 40, 'gull', GULL, { speed: 0.45, flap: 7.5, height: 5 });
  // a few small birds resting on the harbour posts
  for (const pier of layout.HARBOUR.piers) for (let i = 0; i < 3; i++) sparrow({ x: pier.x1 + 2 + i * 6.5, y: layout.HARBOUR.deckY + 0.04, z: pier.z - pier.width / 2 + 0.2, yaw: r.float(0, TAU) });

  // ---------- butterflies among the flowers ----------
  const WINGS = [[0xfaf6ee, 0x3a3030], [0xf8d040, 0x4a2a10], [0x9ac8f0, 0x20304a], [0xf08030, 0x2a1408], [0xf6c0d0, 0x6a2a40]];
  const flowers = [];
  for (const l of layout.HANAMI_LAWNS) flowers.push([l.x, l.z, l.r * 0.8, 6]);
  flowers.push([-96, 207, 14, 14], [-72, -76, 13, 10], [-222, 8, 12, 8], [-150, -56, 9, 8], [112, 74, 16, 8], [44, 16, 12, 6], [-168, 40, 14, 8]);
  for (const [cx, cz, rad, n] of flowers) {
    for (let i = 0; i < n; i++) {
      const x0 = cx + r.float(-rad, rad), z0 = cz + r.float(-rad, rad);
      if (!layout.isLand(x0, z0)) continue;
      const y0 = Math.max(ground(x0, z0), 0) + r.float(0.5, 2.2), a = r.float(0, TAU), b = r.float(0, TAU), k = r.float(0.7, 1.5);
      const w = r.pick(WINGS);
      beast('butterfly', 'butterfly', { x: x0, y: y0, z: z0 }, {
        colors: [w[0], w[0], w[1], 0, 0, 0, 0, 0x1a1410], scale: r.float(0.5, 0.75), radius: 0.4, small: true,
        mover(A, t) {
          const fx = (tt) => x0 + Math.sin(tt * 0.55 * k + a) * 1.6 + Math.sin(tt * 1.7 * k + b) * 0.45;
          const fz = (tt) => z0 + Math.cos(tt * 0.43 * k + b) * 1.6 + Math.sin(tt * 1.3 * k + a) * 0.45;
          A.x = fx(t); A.z = fz(t);
          A.y = y0 + Math.sin(t * 1.9 * k + a) * 0.3 + Math.sin(t * 4.7 + b) * 0.08;
          A.yaw = Math.atan2(fx(t + 0.1) - A.x, fz(t + 0.1) - A.z);
        },
      });
    }
  }

  return { actors, statics, walkPaths: paths.length };
}
