// Species generators. Each returns { tiers: [{wood, leaf}], near?, height, radius, center }.
// `near` lists the close-up pieces (sprays, whips, single flowers) that grove.js instances by the camera.
// tier 0 is the close-up tree, tier 1 the middle distance, tier 2 the far silhouette.
import * as THREE from 'three';
import { MB, V, UP, along, tube, card, strand, randDir, growPath, taperRadii } from './geom.js';
import { rectOf, sprayRect } from './textures.js';
import { noise3, smoothstep, clamp } from '../../kit/noise.js';
import { makeRng } from '../../kit/rng.js';

const mix3 = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
const mul = (c, k) => [c[0] * k, c[1] * k, c[2] * k];

/** Crown ellipsoid fitted to the clump anchors; gives lighting normals and inner shading. */
export function crownOf(anchors, pad = 0.6) {
  const min = new V(Infinity, Infinity, Infinity), max = new V(-Infinity, -Infinity, -Infinity);
  for (const a of anchors) { min.min(a.p); max.max(a.p); }
  const C = new V((min.x + max.x) / 2, min.y + (max.y - min.y) * 0.34, (min.z + max.z) / 2);
  const R = new V((max.x - min.x) / 2 + pad, (max.y - C.y) + pad, (max.z - min.z) / 2 + pad);
  return {
    C, R, min, max,
    depth: (p) => Math.hypot((p.x - C.x) / R.x, (p.y - C.y) / R.y, (p.z - C.z) / R.z),
    normal: (p, out = new V(), lift = 0.3) => {
      out.set((p.x - C.x) / (R.x * R.x), (p.y - C.y) / (R.y * R.y), (p.z - C.z) / (R.z * R.z)).normalize();
      out.y += lift;
      return out.normalize();
    },
    height: (p) => clamp((p.y - min.y) / Math.max(0.1, max.y - min.y)),
  };
}

/** Colour of a card: deep rose inside and underneath, full white outside and on top. */
export function shadeAt(crown, p, deep, light, rng) {
  const d = crown.depth(p), h = crown.height(p);
  const c = mix3(deep, light, smoothstep(0.28, 1.0, d * 0.7 + h * 0.45));
  return mul(c, (0.86 + 0.2 * h) * rng.float(0.93, 1.07));
}

// ---------- what stands in for the blossom cards close to the camera ----------
const _twist = new THREE.Quaternion(), _jit = new V();

/** One close-up piece: where it sits, which way it faces, and the card (anchor) it replaces. */
export function part(pos, up, scale, color, sway, anchor = pos, twist = 0) {
  const q = new THREE.Quaternion().setFromUnitVectors(UP, up).multiply(_twist.setFromAxisAngle(UP, twist));
  return { m: new THREE.Matrix4().compose(pos, q, new V().setScalar(scale)), a: anchor.clone(), c: color, s: sway };
}

export const emptyParts = () => ({ spray0: [], spray1: [], spray2: [], spray3: [], whip: [] });

/** The spray clump for a blossom card: it leans out the way the crown does, with its own tilt. */
export function sprayPart(near, rng, variants, pos, outward, size, color, sway, depth) {
  const v = variants[rng.int(0, variants.length - 1)];
  const up = outward.clone().addScaledVector(randDir(rng, _jit), 0.6).normalize();
  // outer bloom catches the light, what is buried stays in the shade of it: rose, not violet
  const lit = 0.94 + 0.2 * clamp((depth - 0.42) * 1.7);
  near[`spray${v}`].push(part(pos.clone(), up, size / 0.83, [color[0] * lit * 1.09, color[1] * lit * 0.99, color[2] * lit * 0.97], sway, pos, rng.float(0, 6.28)));
}

/** Six small domed sprays facing every way round a 25 cm ball: no flat face, no card over 40 cm. */
export function sprayGeometry(variant) {
  const rng = makeRng(`spray:${variant}`);
  const mb = new MB();
  const rect = sprayRect(variant);
  const tmp = new V();
  [[0.05, 1, 0.1], [0.92, 0.3, 0.15], [-0.45, 0.42, 0.78], [-0.82, 0.2, -0.52], [0.3, 0.28, -0.92], [0.4, -0.55, 0.68]].forEach((d, i) => {
    const dir = new V(...d).normalize();
    const c = dir.clone().multiplyScalar(i === 0 ? 0.16 : 0.22);
    const face = dir.clone().addScaledVector(randDir(rng, tmp), 0.45).normalize();
    const lit = 0.8 + 0.3 * clamp((dir.y + 0.45) / 1.45);
    const size = 0.36 * rng.float(0.86, 1.12);
    card(mb, c, face, size, size, rect, {
      normal: c.clone().sub(new V(0, -0.15, 0)).normalize(), color: [lit, lit * (0.94 + 0.06 * lit), lit * (0.97 + 0.03 * lit)],
      roll: rng.float(0, 6.28), seg: 2, cup: 0.42, round: 0.8, shadeY: 0.08, flip: i % 2 === 1,
    });
  });
  return instancedSway(mb.build());
}

/** A short length of weeping whip: three small sprays round a twig (local +Y runs back up the whip). */
export function whipGeometry() {
  const rng = makeRng('whip');
  const mb = new MB();
  const rect = sprayRect(0);
  for (let i = 0; i < 3; i++) {
    const a = i * 2.2 + rng.float(-0.3, 0.3), y = (i - 1) * 0.075;
    const out = new V(Math.cos(a), rng.float(-0.15, 0.4), Math.sin(a)).normalize();
    const c = new V(out.x * 0.065, y, out.z * 0.065);
    const size = 0.25 * rng.float(0.86, 1.14);
    card(mb, c, out, size, size, rect, { normal: out.clone().add(new V(0, 0.25, 0)).normalize(), color: [1, 1, 1], roll: rng.float(0, 6.28), seg: 2, cup: 0.42, round: 0.8, shadeY: 0.1, flip: i === 1 });
  }
  return instancedSway(mb.build());
}

/** The bare wood between the flowers of a whip. */
export function twigGeometry() {
  const mb = new MB();
  tube(mb, [new V(0, -0.13, 0), new V(0.012, 0, 0), new V(0, 0.13, 0)], [0.007, 0.009, 0.009], 3, { color: [0.2, 0.12, 0.09], cap: false });
  return instancedSway(mb.build());
}

/** Wind travel is per instance for these (a whip's tip sways more than its shoulder). */
function instancedSway(g) {
  g.deleteAttribute('aSway');
  return g;
}

// ---------- branching skeleton shared by the broad-crowned trees ----------
function skeleton(rng, o) {
  const branches = [], anchors = [];
  const lean = new V(rng.float(-0.14, 0.14), 1, rng.float(-0.14, 0.14));
  const trunk = growPath(rng, new V(0, -0.45, 0), lean, o.trunkH + 0.45, 7, { jitter: 0.085 });
  const tr = taperRadii(o.trunkR, o.trunkR * 0.72, trunk.length);
  tr[0] *= 1.9; tr[1] *= 1.22;
  branches.push({ pts: trunk, radii: tr, level: 0 });
  const addAnchor = (p, r) => anchors.push({ p: p.clone(), r });
  const secondaries = (pts, radii, len) => {
    const flip = rng.sign();
    [0.3, 0.48, 0.66, 0.84].forEach((k, j) => {
      const at = along(pts, k + rng.float(-0.05, 0.05));
      const d = at.t.clone().applyAxisAngle(UP, flip * (j % 2 ? 1 : -1) * rng.float(0.55, 1.25));
      d.y += rng.float(0.05, 0.75);
      const L = o.secLen * rng.float(0.75, 1.2) * (1.15 - k * 0.4);
      const sp = growPath(rng, at.p, d, L, 5, { lift: -0.3, jitter: 0.2 });
      const r0 = radii[at.i] * 0.62;
      branches.push({ pts: sp, radii: taperRadii(r0, 0.014, sp.length), level: 2 });
      addAnchor(along(sp, 0.55).p, 0.7);
      addAnchor(along(sp, 0.82).p, 0.66);
      addAnchor(sp[sp.length - 1], 0.6);
      for (const k2 of [0.4, 0.72]) {
        const b = along(sp, k2);
        const td = b.t.clone().applyAxisAngle(UP, rng.sign() * rng.float(0.7, 1.3));
        td.y += rng.float(-0.1, 0.8);
        const tw = growPath(rng, b.p, td, rng.float(0.45, 0.95) * o.secLen * 0.55, 3, { jitter: 0.24 });
        branches.push({ pts: tw, radii: taperRadii(0.026, 0.007, tw.length), level: 3 });
        if (rng.chance(0.75)) addAnchor(tw[tw.length - 1], 0.52);
      }
    });
    addAnchor(pts[pts.length - 1], 0.65);
    addAnchor(along(pts, 0.75).p, 0.6);
  };
  const a0 = rng.float(0, 6.28);
  for (let k = 0; k < o.limbs; k++) {
    const az = a0 + (k / o.limbs) * Math.PI * 2 + rng.float(-0.35, 0.35);
    const el = rng.float(o.elev[0], o.elev[1]);
    const dir = new V(Math.cos(az) * Math.cos(el), Math.sin(el), Math.sin(az) * Math.cos(el));
    const start = along(trunk, rng.float(0.8, 0.999)).p;
    const len = o.limbLen * rng.float(0.82, 1.15);
    const pts = growPath(rng, start, dir, len, 8, { lift: -o.droop, jitter: 0.15 });
    const radii = taperRadii(o.trunkR * 0.56, 0.032, pts.length, 0.8);
    branches.push({ pts, radii, level: 1 });
    secondaries(pts, radii, len);
  }
  if (o.leader) {
    const pts = growPath(rng, trunk[trunk.length - 1], new V(rng.float(-0.2, 0.2), 1, rng.float(-0.2, 0.2)), o.leader, 6, { jitter: 0.16 });
    const radii = taperRadii(o.trunkR * 0.5, 0.03, pts.length);
    branches.push({ pts, radii, level: 1 });
    secondaries(pts, radii, o.leader);
  }
  return { branches, anchors, trunk };
}

const WOOD_SIDES = [[11, 8, 5, 3], [7, 5, 3, 0], [5, 3, 0, 0]];
function woodGeometry(branches, tier, { seed = 1, gnarl = 0.16, sway = 0.0, color = [1, 1, 1] } = {}) {
  const mb = new MB();
  for (const b of branches) {
    const sides = WOOD_SIDES[tier][b.level];
    if (!sides) continue;
    let pts = b.pts, radii = b.radii;
    if (tier > 0) {
      // fewer rings in the distance
      const step = tier === 1 ? 2 : 3;
      pts = b.pts.filter((_, i) => i % step === 0 || i === b.pts.length - 1);
      radii = b.radii.filter((_, i) => i % step === 0 || i === b.radii.length - 1);
    }
    tube(mb, pts, radii, sides, {
      color, gnarl: b.level === 0 ? gnarl : gnarl * 0.5, ridges: b.level === 0 ? 5 : 0, ridgeDepth: 0.22, twist: 1.1, seed: seed + b.level,
      sway: b.level >= 2 ? (k) => sway * (b.level === 2 ? 0.4 + 0.6 * k : 0.8 + 0.3 * k) : b.level === 1 ? (k) => sway * 0.4 * k * k : null,
      cap: b.level > 0,
    });
  }
  return mb.build({ smooth: tier === 0 });
}

// ---------- cherry trees with a spreading crown ----------
export function sakuraTree(seed, o) {
  const rng = makeRng(`sakura:${seed}`);
  const sk = skeleton(rng, o);
  const crown = crownOf(sk.anchors);
  const rects = o.rects.map((n) => rectOf(n));
  const edge = rectOf(o.edgeRect || 'blossomC');
  const tmp = new V(), nrm = new V(), face = new V(), pos = new V();
  const [s0, s1] = o.cardSize;

  // clumps of bloom that fill the crown between the branches
  const fill = [];
  for (let i = 0; i < 400 && fill.length < o.fill; i++) {
    const d = randDir(rng, new V());
    if (d.y < -0.28) continue;
    const k = rng.float(0.55, 0.96);
    if (noise3(d.x * 2.1 + seed, d.y * 2.1, d.z * 2.1) < -0.14) continue;
    const at = new V(crown.C.x + d.x * crown.R.x * k, crown.C.y + d.y * crown.R.y * k, crown.C.z + d.z * crown.R.z * k);
    if (!sk.anchors.some((a) => a.p.distanceToSquared(at) < 1.5 * 1.5)) continue;
    fill.push({ p: at, r: 0.75 });
  }

  const near = emptyParts();
  const tiers = [];
  // tier 0: many small cards in clumps
  {
    const r = makeRng(`sakura:${seed}:t0`);
    const rn = makeRng(`sakura:${seed}:near`);
    const mb = new MB();
    const put = (a, count) => {
      for (let i = 0; i < count; i++) {
        randDir(r, tmp);
        const rr = a.r * Math.pow(r(), 0.45);
        pos.copy(a.p).addScaledVector(tmp, rr);
        pos.y = a.p.y + tmp.y * rr * 0.7;
        const depth = crown.depth(pos);
        crown.normal(pos, nrm, 0.34);
        face.copy(nrm).multiplyScalar(0.55).add(randDir(r, tmp));
        const size = r.float(s0, s1);
        const rect = depth > 0.86 && r.chance(0.36) ? edge : r.pick(rects);
        const color = shadeAt(crown, pos, o.deep, o.light, r), sway = 0.045 + 0.055 * smoothstep(0.4, 1.1, depth);
        card(mb, pos, face, size, size, rect, { normal: nrm, color, sway, roll: r.float(0, 6.28), seg: depth > 0.62 ? 2 : 1, cup: 0.3, code: 2 });
        sprayPart(near, rn, o.sprays, pos, nrm, size, color, sway, depth);
      }
    };
    for (const a of sk.anchors) put(a, r.int(o.perAnchor[0], o.perAnchor[1]));
    for (const a of fill) put(a, 4);
    tiers.push({ leaf: mb.build(), wood: woodGeometry(sk.branches, 0, { seed, sway: 0.07 }) });
  }
  // tier 1: one bigger card per clump
  {
    const r = makeRng(`sakura:${seed}:t1`);
    const mb = new MB();
    const list = [...sk.anchors.filter((_, i) => i % 3 === 0), ...fill];
    for (const a of list) {
      for (let i = 0; i < 2; i++) {
        pos.copy(a.p).addScaledVector(randDir(r, tmp), a.r * 0.6);
        crown.normal(pos, nrm, 0.34);
        face.copy(nrm).multiplyScalar(0.8).add(randDir(r, tmp).multiplyScalar(0.8));
        const size = r.float(s0, s1) * 1.95;
        card(mb, pos, face, size, size, r.pick(rects), { normal: nrm, color: shadeAt(crown, pos, o.deep, o.light, r), sway: 0.08, roll: r.float(0, 6.28), seg: 1, cup: 0.2 });
      }
    }
    tiers.push({ leaf: mb.build(), wood: woodGeometry(sk.branches, 1, { seed, sway: 0.05 }) });
  }
  // tier 2: a few very large cards
  {
    const r = makeRng(`sakura:${seed}:t2`);
    const mb = new MB();
    const count = 30;
    for (let i = 0; i < count; i++) {
      const y = 1 - (i / (count - 1)) * 1.3, a = i * 2.39996, s = Math.sqrt(Math.max(0, 1 - y * y));
      const k = i % 5 === 4 ? 0.3 : r.float(0.62, 0.8);
      pos.set(crown.C.x + Math.cos(a) * s * crown.R.x * k, crown.C.y + y * crown.R.y * k, crown.C.z + Math.sin(a) * s * crown.R.z * k);
      crown.normal(pos, nrm, 0.34);
      face.copy(nrm).add(randDir(r, tmp).multiplyScalar(0.45));
      const size = r.float(0.56, 0.72) * (crown.R.x + crown.R.z) * 0.5;
      card(mb, pos, face, size, size, r.pick(rects), { normal: nrm, color: shadeAt(crown, pos, o.deep, o.light, r), sway: 0.07, roll: r.float(0, 6.28), seg: 1, cup: 0.22 });
    }
    tiers.push({ leaf: mb.build(), wood: woodGeometry(sk.branches, 2, { seed }) });
  }
  return { tiers, near, height: crown.max.y + 0.6, radius: Math.max(crown.R.x, crown.R.z), center: crown.C, anchors: sk.anchors, branches: sk.branches };
}

/** Sprays strung along a whip; each takes the place of the ribbon segment it sits on. */
export function whipParts(near, rng, pts, base, swayFn, scale, spacing) {
  const lens = [0];
  for (let i = 1; i < pts.length; i++) lens.push(lens[i - 1] + pts[i].distanceTo(pts[i - 1]));
  const total = lens[lens.length - 1];
  let i = 0;
  for (let d = rng.float(0.02, spacing); d < total; d += spacing * rng.float(0.8, 1.2)) {
    while (i < pts.length - 2 && lens[i + 1] < d) i++;
    const a = pts[i], b = pts[i + 1];
    const p = new V().lerpVectors(a, b, (d - lens[i]) / Math.max(1e-4, lens[i + 1] - lens[i]));
    const mid = new V().addVectors(a, b).multiplyScalar(0.5);
    const up = new V().subVectors(a, b).normalize().addScaledVector(randDir(rng, _jit), 0.25).normalize();
    const k = d / total;
    near.whip.push(part(p, up, scale * (1 - 0.52 * Math.pow(k, 1.7)) * rng.float(0.82, 1.2), mul(base, (0.9 + 0.24 * k) * rng.float(0.92, 1.08)), swayFn(k), mid, rng.float(0, 6.28)));
  }
}

// ---------- weeping trees: cherry and willow ----------
export function weepingTree(seed, o) {
  const rng = makeRng(`weep:${seed}`);
  const branches = [];
  const lean = new V(rng.float(-0.18, 0.18), 1, rng.float(-0.18, 0.18));
  const trunk = growPath(rng, new V(0, -0.45, 0), lean, o.trunkH + 0.45, 7, { jitter: 0.1 });
  const tr = taperRadii(o.trunkR, o.trunkR * 0.7, trunk.length);
  tr[0] *= 1.9; tr[1] *= 1.25;
  branches.push({ pts: trunk, radii: tr, level: 0 });
  const top = trunk[trunk.length - 1];
  const hangs = [], caps = [];
  const a0 = rng.float(0, 6.28);
  for (let k = 0; k < o.limbs; k++) {
    const az = a0 + (k / o.limbs) * Math.PI * 2 + rng.float(-0.3, 0.3);
    const reach = o.reach * rng.float(0.75, 1.15), rise = o.rise * rng.float(0.75, 1.25);
    const pts = [];
    for (let i = 0; i <= 9; i++) {
      const u = i / 9;
      const out = reach * Math.pow(u, 0.85), w = Math.sin(u * 3.4 + k) * 0.22 * u;
      pts.push(new V(top.x + Math.cos(az) * out - Math.sin(az) * w, top.y + rise * (2.3 * u - 1.75 * u * u) + rng.float(-0.08, 0.08) * u, top.z + Math.sin(az) * out + Math.cos(az) * w));
    }
    branches.push({ pts, radii: taperRadii(o.trunkR * 0.55, 0.035, pts.length, 0.75), level: 1 });
    for (const u of [0.25, 0.42, 0.58, 0.74, 0.9, 1]) {
      const at = along(pts, u);
      caps.push({ p: at.p.clone().add(new V(0, 0.15, 0)), r: 0.8 });
      if (u >= 0.4) {
        const d = at.t.clone().applyAxisAngle(UP, rng.sign() * rng.float(0.8, 1.4));
        d.y = rng.float(0.15, 0.5);
        const sp = growPath(rng, at.p, d, rng.float(0.8, 1.7), 5, { lift: -1.5, jitter: 0.14 });
        branches.push({ pts: sp, radii: taperRadii(0.06, 0.012, sp.length), level: 2 });
        for (const s of [0.5, 0.75, 1]) hangs.push({ p: along(sp, s).p, az: Math.atan2(sp[5].z - top.z, sp[5].x - top.x) });
        caps.push({ p: sp[3].clone(), r: 0.6 });
      }
      hangs.push({ p: at.p, az });
    }
  }
  caps.push({ p: top.clone().add(new V(0, 0.9, 0)), r: 1.1 }, { p: top.clone().add(new V(0.6, 0.6, -0.5)), r: 1 });
  const crown = crownOf(caps);
  const rects = o.rects.map((n) => rectOf(n));
  const strip = rectOf(o.strip);
  const narrow = { u0: strip.u0 + (strip.u1 - strip.u0) * 0.2, v0: strip.v0, u1: strip.u1 - (strip.u1 - strip.u0) * 0.2, v1: strip.v1 };
  const tmp = new V(), nrm = new V(), face = new V(), pos = new V();
  const near = emptyParts();
  const blooms = !!o.sprays;
  const rn = makeRng(`weep:${seed}:near`);

  // whips that leave the limb sideways, arch over and fall, no two the same length
  const strandsOf = (r, count, maxSeg) => {
    const out = [];
    for (let i = 0; i < count; i++) {
      const h = hangs[i < hangs.length ? i : r.int(0, hangs.length - 1)];
      const start = h.p.clone().add(new V(r.float(-0.22, 0.22), r.float(-0.1, 0.2), r.float(-0.22, 0.22)));
      const az = h.az + r.float(-0.85, 0.85), dx = Math.cos(az), dz = Math.sin(az);
      const clear = r.float(o.clear[0], o.clear[1]);
      const L = clamp(start.y - clear, 0.9, o.maxLen) * (r.chance(0.24) ? r.float(0.34, 0.6) : r.float(0.7, 1.08));
      const lift = r.float(0.05, 0.8), turn = r.float(0.4, 1.0);
      const wa = r.float(-0.15, 0.15), wf = r.float(2.2, 4.6), wp = r.float(0, 6.28);
      const STEPS = 30, ds = L / STEPS;
      const fine = [start];
      let x = start.x, y = start.y, z = start.z;
      for (let k = 1; k <= STEPS; k++) {
        const at = (k - 0.5) * ds;
        const th = -Math.PI / 2 + (lift + Math.PI / 2) * Math.exp(-at / turn);
        x += Math.cos(th) * dx * ds;
        z += Math.cos(th) * dz * ds;
        y += Math.sin(th) * ds;
        const w = wa * Math.sin(at * wf + wp) * Math.min(1, at);
        fine.push(new V(x - dz * w, Math.max(y, clear * 0.5), z + dx * w));
      }
      const segs = Math.max(3, Math.min(maxSeg, Math.round(L / 0.45)));
      const pts = Array.from({ length: segs + 1 }, (_, j) => along(fine, j / segs).p);
      pts[segs] = fine[STEPS];
      out.push({ pts, az, L });
    }
    return out;
  };
  const addStrands = (mb, r, list, width, crossed, swayTip) => {
    list.forEach((s, i) => {
      const mid = s.pts[Math.floor(s.pts.length / 2)];
      crown.normal(mid, nrm, 0.55);
      const base = s.base = shadeAt(crown, s.pts[0], o.deep, o.light, r);
      s.swayFn = (k) => 0.04 + swayTip * Math.pow(k, 1.5);
      const yaw = s.az + Math.PI / 2 + r.float(-0.5, 0.5);
      const opts = { normal: nrm, colorFn: (k) => mul(base, 0.92 + 0.2 * k), swayFn: s.swayFn, taper: 0.15, code: blooms ? 2 : 0 };
      strand(mb, s.pts, width * r.float(0.8, 1.2), yaw, narrow, opts);
      if (crossed && i % 2 === 0) strand(mb, s.pts, width * 0.8, yaw + 1.3, narrow, opts);
    });
  };
  const addCaps = (mb, r, list, per, size, seg) => {
    for (const a of list) for (let i = 0; i < per; i++) {
      pos.copy(a.p).addScaledVector(randDir(r, tmp), a.r * Math.pow(r(), 0.5));
      crown.normal(pos, nrm, 0.4);
      face.copy(nrm).multiplyScalar(0.6).add(randDir(r, tmp));
      const s = size * r.float(0.82, 1.18);
      const color = shadeAt(crown, pos, o.deep, o.light, r), close = blooms && seg === 2;
      card(mb, pos, face, s, s, r.pick(rects), { normal: nrm, color, sway: 0.06, roll: r.float(0, 6.28), seg, cup: 0.3, code: close ? 2 : 0 });
      if (close) sprayPart(near, rn, o.sprays, pos, nrm, s, color, 0.06, crown.depth(pos));
    }
  };

  const tiers = [];
  {
    const r = makeRng(`weep:${seed}:t0`);
    const mb = new MB();
    const list = strandsOf(r, o.strands, 9);
    addStrands(mb, r, list, o.width, true, o.sway);
    addCaps(mb, r, caps, o.capCards, o.cardSize, 2);
    // close up, each whip is a string of small sprays that thins to its tip
    if (blooms) for (const s of list) whipParts(near, rn, s.pts, s.base, s.swayFn, 1, 0.2);
    tiers.push({ leaf: mb.build(), wood: woodGeometry(branches, 0, { seed, sway: 0.05 }) });
  }
  {
    const r = makeRng(`weep:${seed}:t1`);
    const mb = new MB();
    addStrands(mb, r, strandsOf(r, Math.round(o.strands * 0.36), 4), o.width * 2.1, false, o.sway);
    addCaps(mb, r, caps.filter((_, i) => i % 2 === 0), 2, o.cardSize * 1.9, 1);
    tiers.push({ leaf: mb.build(), wood: woodGeometry(branches, 1, { seed }) });
  }
  {
    const r = makeRng(`weep:${seed}:t2`);
    const mb = new MB();
    addStrands(mb, r, strandsOf(r, 22, 3), o.width * 4.4, false, o.sway * 0.6);
    addCaps(mb, r, caps.filter((_, i) => i % 6 === 0), 1, o.cardSize * 3.4, 1);
    tiers.push({ leaf: mb.build(), wood: woodGeometry(branches, 2, { seed }) });
  }
  return { tiers, near, height: crown.max.y + 0.6, radius: Math.max(crown.R.x, crown.R.z), center: crown.C, anchors: caps, branches };
}

// ---------- black pine ----------
export function pineTree(seed, o) {
  const rng = makeRng(`pine:${seed}`);
  const H = o.height;
  const trunk = [];
  const bend = rng.float(0.5, 1.3) * o.bend, phase = rng.float(0, 6.28), ax = rng.float(0, 6.28);
  for (let i = 0; i <= 10; i++) {
    const u = i / 10;
    const s = Math.sin(u * 4.4 + phase) * bend * u + u * u * o.lean;
    trunk.push(new V(Math.cos(ax) * s + rng.float(-0.06, 0.06), -0.4 + u * (H + 0.4), Math.sin(ax) * s * 0.6 + rng.float(-0.06, 0.06)));
  }
  const tr = taperRadii(o.trunkR, 0.05, trunk.length, 0.8);
  tr[0] *= 1.8; tr[1] *= 1.2;
  const branches = [{ pts: trunk, radii: tr, level: 0 }];
  const pads = [];
  let az = rng.float(0, 6.28);
  const hs = [0.44, 0.56, 0.66, 0.76, 0.86];
  for (const h of hs) {
    az += 2.4 + rng.float(-0.5, 0.5);
    const at = along(trunk, h + rng.float(-0.03, 0.03));
    const len = ((1 - h) * 3.4 + 1.1) * rng.float(0.75, 1.2) * o.spread;
    const d = new V(Math.cos(az), 0.08, Math.sin(az));
    const pts = growPath(rng, at.p, d, len, 6, { lift: 0.22, jitter: 0.13 });
    branches.push({ pts, radii: taperRadii(tr[at.i] * 0.55, 0.03, pts.length), level: 1 });
    const rx = rng.float(1.15, 1.9) * (1.15 - h * 0.4) * o.spread;
    pads.push({ p: pts[6].clone().add(new V(0, 0.2, 0)), rx, rz: rx * rng.float(0.65, 0.95), ry: 0.36, yaw: -az });
    if (len > 2.1) pads.push({ p: pts[3].clone().add(new V(rng.float(-0.4, 0.4), 0.3, rng.float(-0.4, 0.4))), rx: rx * 0.62, rz: rx * 0.52, ry: 0.3, yaw: -az });
  }
  pads.push({ p: trunk[10].clone().add(new V(0, 0.1, 0)), rx: 1.35 * o.spread, rz: 1.2 * o.spread, ry: 0.55, yaw: 0 });
  const rect = rectOf('pine');
  const tmp = new V(), face = new V(), pos = new V(), nrm = new V();
  const build = (tier) => {
    const r = makeRng(`pine:${seed}:t${tier}`);
    const mb = new MB();
    for (const pad of pads) {
      const c = Math.cos(pad.yaw), s = Math.sin(pad.yaw);
      const size = tier === 0 ? 0.74 : tier === 1 ? 1.35 : 2.3;
      const n = Math.max(3, Math.round(pad.rx * pad.rz * (tier === 0 ? 30 : tier === 1 ? 8 : 2.4)));
      for (let i = 0; i < n; i++) {
        const a = i * 2.39996, d = Math.sqrt((i + 0.5) / n) * r.float(0.85, 1.12);
        const lx = Math.cos(a) * d * pad.rx, lz = Math.sin(a) * d * pad.rz;
        const y = pad.ry * (1 - d * d) * r.float(0.3, 1.2) + r.float(-0.1, 0.1);
        pos.set(pad.p.x + lx * c + lz * s, pad.p.y + y, pad.p.z - lx * s + lz * c);
        const side = r.chance(0.26);
        if (side) face.set(r.float(-1, 1), 0.2, r.float(-1, 1));
        else face.set(0, 1, 0).add(randDir(r, tmp).multiplyScalar(0.55));
        nrm.set((pos.x - pad.p.x) / pad.rx * 0.6, 0.85, (pos.z - pad.p.z) / pad.rz * 0.6).normalize();
        const k = 0.62 + 0.55 * clamp(y / pad.ry) + r.float(-0.08, 0.08);
        card(mb, pos, face, size, size * (side ? 0.7 : 1), rect, { normal: nrm, color: mul(o.tint, k), sway: 0.02 + 0.02 * d, roll: r.float(-0.6, 0.6), seg: tier === 0 ? 2 : 1, cup: 0.12 });
      }
    }
    return { leaf: mb.build(), wood: woodGeometry(branches, tier, { seed, gnarl: 0.2 }) };
  };
  const radius = Math.max(...pads.map((p) => Math.hypot(p.p.x, p.p.z) + p.rx));
  return { tiers: [build(0), build(1), build(2)], height: H + 0.8, radius, center: new V(0, H * 0.65, 0), anchors: pads.map((p) => ({ p: p.p, r: p.rx })), branches };
}

// ---------- Japanese maple ----------
export function mapleTree(seed, o) {
  const rng = makeRng(`maple:${seed}`);
  const branches = [], pads = [];
  const stems = 3;
  const a0 = rng.float(0, 6.28);
  for (let k = 0; k < stems; k++) {
    const az = a0 + (k / stems) * 6.283 + rng.float(-0.4, 0.4);
    const base = new V(Math.cos(az) * 0.12, -0.3, Math.sin(az) * 0.12);
    const pts = growPath(rng, base, new V(Math.cos(az) * 0.42, 1, Math.sin(az) * 0.42), o.height * rng.float(0.8, 1.05), 7, { jitter: 0.14 });
    branches.push({ pts, radii: taperRadii(0.17, 0.035, pts.length), level: 0 });
    for (const u of [0.55, 0.75, 1]) {
      const at = along(pts, u);
      const d = new V(Math.cos(az + rng.float(-1.3, 1.3)), rng.float(0.05, 0.4), Math.sin(az + rng.float(-1.3, 1.3)));
      const sp = growPath(rng, at.p, d, rng.float(0.8, 1.7), 4, { lift: -0.4, jitter: 0.15 });
      branches.push({ pts: sp, radii: taperRadii(0.05, 0.01, sp.length), level: 2 });
      pads.push({ p: sp[4].clone(), r: rng.float(0.75, 1.15) }, { p: sp[2].clone().add(new V(0, 0.2, 0)), r: rng.float(0.6, 0.9) });
    }
  }
  pads.push({ p: new V(0, o.height * 1.02, 0), r: 1.1 });
  const crown = crownOf(pads);
  const rect = rectOf('maple');
  const tmp = new V(), face = new V(), pos = new V(), nrm = new V();
  const build = (tier) => {
    const r = makeRng(`maple:${seed}:t${tier}`);
    const mb = new MB();
    pads.forEach((pad, idx) => {
      if (tier === 2 && idx % 2) return;
      const n = tier === 0 ? Math.round(pad.r * 13) : tier === 1 ? 4 : 2;
      const size = tier === 0 ? 0.62 : tier === 1 ? 1.15 : 2.1;
      for (let i = 0; i < n; i++) {
        const a = i * 2.39996, d = Math.sqrt((i + 0.5) / n) * pad.r;
        pos.set(pad.p.x + Math.cos(a) * d, pad.p.y + r.float(-0.16, 0.22) - d * d * 0.18, pad.p.z + Math.sin(a) * d);
        face.set(0, 1, 0).add(randDir(r, tmp).multiplyScalar(0.9));
        crown.normal(pos, nrm, 0.6);
        card(mb, pos, face, size, size, rect, { normal: nrm, color: mul(o.tint, (0.72 + 0.5 * crown.height(pos)) * r.float(0.85, 1.15)), sway: 0.04, roll: r.float(0, 6.28), seg: tier === 0 ? 2 : 1, cup: -0.14 });
      }
    });
    return { leaf: mb.build(), wood: woodGeometry(branches, tier, { seed, sway: 0.03 }) };
  };
  return { tiers: [build(0), build(1), build(2)], height: crown.max.y + 0.5, radius: Math.max(crown.R.x, crown.R.z), center: crown.C, anchors: pads, branches };
}

// ---------- forest trees for the slopes (two tiers, cheap) ----------
export function forestTree(seed, o) {
  const tmp = new V(), face = new V(), pos = new V(), nrm = new V();
  const rect = rectOf(o.rect);
  const C = new V(0, o.crownY, 0);
  const trunkPts = [new V(0, -1.4, 0), new V(0.06, o.crownY * 0.5, -0.04), new V(0, o.crownY + o.ry * 0.3, 0)];
  const wood = (sides) => {
    const mb = new MB();
    tube(mb, trunkPts, [o.trunkR * 1.4, o.trunkR, 0.05], sides, { cap: false });
    return mb.build();
  };
  const build = (tier) => {
    const r = makeRng(`forest:${seed}:t${tier}`);
    const mb = new MB();
    if (o.cone) {
      const rings = tier === 0 ? 11 : 5;
      for (let j = 0; j < rings; j++) {
        const k = j / (rings - 1);
        const y = o.crownY - o.ry + k * o.ry * 2;
        const rad = (1 - k) * o.rx + 0.22;
        const n = tier === 0 ? Math.max(3, Math.round(rad * 4.4)) : 3;
        const a0 = r.float(0, 6.28);
        for (let i = 0; i < n; i++) {
          const a = a0 + (i / n) * 6.283;
          const size = (tier === 0 ? 1.4 : 2.1) * (0.55 + rad / o.rx * 0.6);
          pos.set(Math.cos(a) * rad * 0.68, y + r.float(-0.2, 0.2), Math.sin(a) * rad * 0.68);
          face.set(Math.cos(a) * 0.82, 0.57, Math.sin(a) * 0.82); // drooping boughs, deep enough to meet the tier below
          nrm.set(Math.cos(a), 0.55, Math.sin(a)).normalize();
          card(mb, pos, face, size, size, rect, { normal: nrm, color: mul(o.tint, 0.7 + 0.5 * k + r.float(-0.08, 0.08)), sway: 0.02 + 0.06 * k, roll: r.float(-0.5, 0.5), seg: 1, cup: 0.2 });
        }
      }
    } else {
      const n = tier === 0 ? o.cards : 9;
      const size = tier === 0 ? o.size : o.size * 2.15;
      for (let i = 0; i < n; i++) {
        // the crown reaches well down the stem, so a hillside of these reads as canopy and not as poles
        const y = 1 - (i / (n - 1)) * 1.86, a = i * 2.39996, s = Math.max(Math.sqrt(Math.max(0, 1 - y * y)), y < 0 ? 0.72 : 0);
        const k = i % 6 === 5 ? 0.35 : r.float(0.68, 0.98) * (tier === 0 ? 1 : 0.7);
        pos.set(Math.cos(a) * s * o.rx * k, o.crownY + y * o.ry * k, Math.sin(a) * s * o.rx * k);
        nrm.copy(pos).sub(C).normalize();
        nrm.y += 0.35;
        nrm.normalize();
        face.copy(nrm).add(randDir(r, tmp).multiplyScalar(0.8));
        card(mb, pos, face, size, size, rect, { normal: nrm, color: mul(o.tint, 0.74 + 0.36 * clamp((y + 0.6) / 1.6) + r.float(-0.1, 0.1)), sway: 0.05, roll: r.float(0, 6.28), seg: 1, cup: 0.24 });
      }
    }
    return { leaf: mb.build(), wood: tier === 0 ? wood(5) : null };
  };
  return { tiers: [build(0), build(1)], height: o.crownY + o.ry, radius: o.rx, center: C };
}

// ---------- bamboo ----------
export function bambooCulm(seed, o) {
  const rng = makeRng(`bamboo:${seed}`);
  const H = o.height;
  const lean = rng.float(0.2, 1.1), az = rng.float(0, 6.28);
  const at = (u) => new V(Math.cos(az) * lean * u * u, u * H - 0.3, Math.sin(az) * lean * u * u);
  const sway = (k) => 0.42 * k * k;
  const wood = (tier) => {
    const mb = new MB();
    const pts = [], radii = [], tones = [];
    if (tier === 0) {
      const nodes = 16;
      for (let i = 0; i < nodes; i++) {
        const u0 = i / nodes, u1 = (i + 1) / nodes;
        const r = 0.078 * (1 - u0 * 0.5);
        for (const [u, rr, tone] of [[u0 + 0.0015, r * 1.16, 1.5], [u0 + 0.012, r, 0.86], [(u0 + u1) / 2, r * 0.97, 1.0], [u1 - 0.008, r, 1.06]]) {
          pts.push(at(u)); radii.push(rr); tones.push(tone);
        }
      }
    } else {
      for (let i = 0; i <= 5; i++) { pts.push(at(i / 5)); radii.push(0.085 * (1 - (i / 5) * 0.5)); tones.push(1); }
    }
    let idx = 0, lastLen = -1;
    tube(mb, pts, radii, tier === 0 ? 7 : 4, {
      sway: (k) => sway(k), cap: true,
      colorFn: (c, P, M, len) => { if (len !== lastLen) { lastLen = len; idx = Math.min(tones.length - 1, idx + (len > 0 ? 1 : 0)); } const t = tones[idx]; c.set(0.16 * t, 0.27 * t, 0.055 * t); },
    });
    return mb.build({ smooth: false });
  };
  const rect = rectOf('bamboo');
  const tmp = new V(), face = new V(), pos = new V(), nrm = new V();
  const leaves = (tier) => {
    const r = makeRng(`bamboo:${seed}:t${tier}`);
    const mb = new MB();
    const n = tier === 0 ? 30 : 13;
    const size = tier === 0 ? 1.05 : 2.25;
    for (let i = 0; i < n; i++) {
      const u = 0.52 + (i / n) * 0.5 + r.float(-0.02, 0.02);
      const a = i * 2.39996;
      const reach = r.float(0.25, 1.15) * (1.15 - Math.abs(u - 0.76) * 1.4);
      pos.copy(at(Math.min(1, u))).add(tmp.set(Math.cos(a) * reach, r.float(-0.2, 0.3), Math.sin(a) * reach));
      face.set(Math.cos(a) * 0.5, r.float(0.4, 1), Math.sin(a) * 0.5);
      nrm.set(Math.cos(a) * 0.7, 0.75, Math.sin(a) * 0.7).normalize();
      card(mb, pos, face, size, size, rect, { normal: nrm, color: mul(o.tint, 0.62 + 0.6 * u + r.float(-0.1, 0.1)), sway: sway(Math.min(1, u)) + 0.05, roll: r.float(-0.7, 0.7), seg: 1, cup: 0.2 });
    }
    return mb.build();
  };
  return { tiers: [{ leaf: leaves(0), wood: wood(0) }, { leaf: leaves(1), wood: wood(1) }], height: H, radius: 1.4, center: new V(0, H * 0.6, 0) };
}

// ---------- blossom within arm's reach: every flower on its own ----------
/** One cupped flower about 10 cm across, turned to face `normal`, on a short stalk back to `from`. */
function openFlower(mb, rng, variant, center, normal, size, dome, lit, from) {
  card(mb, center, normal, size, size, sprayRect(variant), {
    normal: normal.clone().addScaledVector(dome, 0.8).normalize(), color: [lit, lit * (0.95 + 0.05 * lit), lit],
    roll: rng.float(0, 6.28), seg: 2, cup: -0.26, round: 0.5, shadeY: 0.03,
  });
  if (from) tube(mb, [from, center.clone().addScaledVector(normal, -size * 0.12)], [0.0024, 0.0016], 3, { color: [0.32, 0.22, 0.12], cap: false, sway: () => 0 });
}

/** The same clump as a spray, in the round: umbels of single flowers on short stalks. */
export function bloomGeometry(variant) {
  const rng = makeRng(`bloom:${variant}`);
  const mb = new MB();
  const tmp = new V();
  [[0.05, 1, 0.1], [0.92, 0.3, 0.15], [-0.45, 0.42, 0.78], [-0.82, 0.2, -0.52], [0.3, 0.28, -0.92], [0.4, -0.55, 0.68], [-0.5, -0.5, -0.1], [0.62, 0.55, -0.45], [-0.3, 0.75, -0.3]].forEach((d) => {
    const dir = new V(...d).normalize();
    const hub = dir.clone().multiplyScalar(rng.float(0.11, 0.2));
    const lit = 0.82 + 0.26 * clamp((dir.y + 0.5) / 1.5);
    for (let k = 0; k < 5; k++) {
      const n = dir.clone().addScaledVector(randDir(rng, tmp), 0.9).normalize();
      const c = hub.clone().addScaledVector(n, 0.045).addScaledVector(randDir(rng, tmp), 0.055);
      openFlower(mb, rng, variant, c, n, rng.float(0.095, 0.122), dir, lit * rng.float(0.94, 1.06), k < 3 ? hub.clone().multiplyScalar(0.8) : null);
    }
  });
  return instancedSway(mb.build());
}

/** The same length of whip as whipGeometry, flower by flower. */
export function whipBloomGeometry() {
  const rng = makeRng('whipbloom');
  const mb = new MB();
  for (let i = 0; i < 13; i++) {
    const a = i * 2.39996, y = (i / 12 - 0.5) * 0.25;
    const out = new V(Math.cos(a), rng.float(-0.25, 0.55), Math.sin(a)).normalize();
    const c = new V(out.x * rng.float(0.035, 0.07), y + out.y * 0.02, out.z * rng.float(0.035, 0.07));
    openFlower(mb, rng, 0, c, out, rng.float(0.07, 0.092), out, rng.float(0.94, 1.08), new V(0, y - 0.015, 0));
  }
  return instancedSway(mb.build());
}
