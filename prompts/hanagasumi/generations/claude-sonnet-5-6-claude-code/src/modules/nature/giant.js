// The ancient sakura: a twisted bole wrapped in a sacred rope, limbs as thick as houses propped on
// crutches, a cloud of blossom sixty metres across and weeping boughs hung with lanterns.
import * as THREE from 'three';
import { MB, V, UP, along, tube, card, strand, randDir, growPath, taperRadii } from './geom.js';
import { emptyParts, sprayPart, whipParts } from './trees.js';
import { rectOf } from './textures.js';
import { boulderGeometry } from './ground.js';
import { makeRng } from '../../kit/rng.js';

const smooth = (ctrl, n) => new THREE.CatmullRomCurve3(ctrl, false, 'centripetal').getPoints(n);
const lerpRadii = (list, n) => Array.from({ length: n + 1 }, (_, i) => { const f = (i / n) * (list.length - 1), k = Math.min(list.length - 2, Math.floor(f)); return list[k] + (list[k + 1] - list[k]) * (f - k); });

export function giantSakura(ctx, mats, grove) {
  const { layout, footprints, kit, root, rng, spots } = ctx;
  const G = layout.GIANT_SAKURA;
  const gy = layout.heightAt(G.x, G.z);
  const O = new V(G.x, gy, G.z);
  const r = rng('giant');
  const { noise3 } = kit.noise;
  const P = (x, y, z) => new V(G.x + x, gy + y, G.z + z);
  const ground = (x, z) => layout.heightAt(x, z);

  const branches = []; // {pts, radii, sides, gnarl}
  const limbs = [], clumps = [];
  const addClump = (p, rad) => clumps.push({ p: p.clone(), r: rad });

  // ----- the bole: a core with six buttresses spiralling up round it -----
  branches.push({ pts: smooth([P(0, -1, 0), P(0.2, 2, -0.1), P(-0.25, 4.5, 0.2), P(0.1, 7, 0), P(0.3, 9.5, -0.2)], 22), radii: lerpRadii([3.1, 2.35, 2.05, 2.0, 1.55], 22), sides: 26, gnarl: 0.2, ridges: 9, core: true });
  const strandTops = [];
  for (let s = 0; s < 7; s++) {
    const a0 = (s / 7) * Math.PI * 2 + r.float(-0.2, 0.2);
    const hs = [-0.9, 0.35, 1.6, 3.4, 5.4, 7.4, 9.2];
    const rc = [5.6, 3.5, 2.55, 2.05, 1.85, 1.95, 2.3];
    const twist = 1.75 + r.float(-0.25, 0.25);
    const ctrl = hs.map((h, i) => {
      const a = a0 + twist * Math.max(0, h) / 9;
      const x = Math.cos(a) * rc[i], z = Math.sin(a) * rc[i];
      const y = i < 2 ? ground(G.x + x, G.z + z) - gy + (i ? 0.45 : -0.4) : h + r.float(-0.3, 0.3);
      return P(x, y, z);
    });
    const pts = smooth(ctrl, 24);
    branches.push({ pts, radii: lerpRadii([0.3, 0.92, 1.0, 0.86, 0.8, 0.82, 0.72].map((v) => v * r.float(0.85, 1.15)), 24), sides: 11, gnarl: 0.3, ridges: 3 });
    strandTops.push(pts[pts.length - 2]);
  }
  // ----- roots running over the mound -----
  const rootPaths = [];
  for (let i = 0; i < 11; i++) {
    let a = (i / 11) * Math.PI * 2 + r.float(-0.25, 0.25);
    const len = r.float(5.5, 11);
    const ctrl = [];
    const r0 = r.float(0.65, 0.95);
    for (let k = 0; k <= 10; k++) {
      const u = k / 10, d = 3.2 + len * u;
      a += r.float(-0.12, 0.12);
      const x = G.x + Math.cos(a) * d, z = G.z + Math.sin(a) * d;
      // the thick part rides on the mound, the last third slides under the turf
      const rad = r0 + (0.03 - r0) * Math.pow(u, 0.8);
      ctrl.push(new V(x, ground(x, z) + (k === 0 ? 0.8 : rad * 0.45 - Math.max(0, u - 0.55) * 1.1 + Math.sin(k * 1.7 + i) * 0.07 * (1 - u)), z));
    }
    const pts = smooth(ctrl, 22);
    rootPaths.push({ pts, radii: taperRadii(r0, 0.03, pts.length, 0.8) });
    branches.push({ pts, radii: rootPaths[i].radii, sides: 9, gnarl: 0.35, ridges: 0 });
  }
  // ----- great limbs -----
  const LOW = [1, 4];
  for (let s = 0; s < 7; s++) {
    const a = (s / 7) * Math.PI * 2 + 1.75 + r.float(-0.2, 0.2);
    const low = LOW.includes(s);
    const reach = r.float(19, 24);
    const bend = r.float(-0.35, 0.35);
    const at = (d, y) => {
      const aa = a + bend * Math.sin((d / reach) * 3.1);
      return P(Math.cos(aa) * d, y, Math.sin(aa) * d);
    };
    const start = strandTops[s];
    const ctrl = low
      ? [start.clone().add(new V(0, -2.2, 0)), at(4.6, 7.6), at(8.6, 6.3 + r.float(-0.4, 0.4)), at(12.8, 4.6), at(reach * 0.82, 5.0 + r.float(-0.4, 0.6)), at(reach, 7.4)]
      : [start.clone().add(new V(0, -1.2, 0)), at(3.6, 11 + r.float(-0.8, 0.8)), at(7.6, 13 + r.float(-1.5, 1.8)), at(12.5, 14 + r.float(-2, 2)), at(reach * 0.84, 13 + r.float(-2, 2.5)), at(reach, 12.4 + r.float(-3, 2))];
    const pts = smooth(ctrl, 22);
    const radii = lerpRadii([1.2, 0.98, 0.76, 0.55, 0.34, 0.1], 22);
    branches.push({ pts, radii, sides: 11, gnarl: 0.22, ridges: 3 });
    limbs.push({ pts, radii, low, a });
  }
  for (let s = 0; s < 4; s++) {
    const a = s * 1.62 + 0.4;
    const pts = smooth([P(Math.cos(a) * 0.7, 8.6, Math.sin(a) * 0.7), P(Math.cos(a) * 2.6, 13.5, Math.sin(a) * 2.6), P(Math.cos(a + 0.4) * 4.6, 18.5, Math.sin(a + 0.4) * 4.6), P(Math.cos(a + 0.2) * 8, 22.5 + s, Math.sin(a + 0.2) * 8)], 16);
    const radii = lerpRadii([1.1, 0.7, 0.42, 0.1], 16);
    branches.push({ pts, radii, sides: 10, gnarl: 0.24, ridges: 3 });
    limbs.push({ pts, radii, low: false, a, leader: true });
  }
  // ----- boughs and twigs -----
  for (const limb of limbs) {
    let side = r.sign();
    for (const k of [0.3, 0.45, 0.6, 0.74, 0.88]) {
      const at = along(limb.pts, k + r.float(-0.05, 0.05));
      side = -side;
      const d = at.t.clone().applyAxisAngle(UP, side * r.float(0.6, 1.3));
      d.y += limb.low ? r.float(0.2, 0.7) : r.float(0.05, 0.8);
      const L = r.float(4, 7.5) * (1.1 - k * 0.35);
      const sp = growPath(r, at.p, d, L, 6, { lift: -0.25, jitter: 0.2 });
      const r0 = limb.radii[Math.round(at.f * (limb.radii.length - 1) / (limb.pts.length - 1))] * 0.55;
      branches.push({ pts: sp, radii: taperRadii(r0, 0.04, sp.length), sides: 6, gnarl: 0.15, thin: true });
      addClump(sp[sp.length - 1], r.float(2.1, 3.0));
      if (!limb.low || k > 0.5) addClump(along(sp, 0.55).p.add(new V(0, 1.0, 0)), r.float(1.7, 2.4));
      for (const k2 of [0.35, 0.65]) {
        const b = along(sp, k2);
        const td = b.t.clone().applyAxisAngle(UP, r.sign() * r.float(0.7, 1.4));
        td.y += r.float(0, 0.9);
        const tw = growPath(r, b.p, td, r.float(1.4, 3.0), 4, { jitter: 0.25 });
        branches.push({ pts: tw, radii: taperRadii(Math.max(0.05, r0 * 0.4), 0.014, tw.length), sides: 4, thin: true, twig: true });
        if (r.chance(0.7)) addClump(tw[tw.length - 1], r.float(1.3, 2.1));
      }
    }
    addClump(limb.pts[limb.pts.length - 1], 2.8);
  }
  // fill out the crown: a broad low dome, ragged at the edge
  const C = P(0, 13, 0), R = new V(27.5, 18, 27.5);
  for (let i = 0, made = 0; i < 900 && made < 110; i++) {
    const d = randDir(r, new V());
    if (d.y < -0.05) continue;
    const k = r.float(0.66, 0.95);
    const p = new V(C.x + d.x * R.x * k, C.y + d.y * R.y * k, C.z + d.z * R.z * k);
    if (noise3(d.x * 2.6, d.y * 2.6 + 4, d.z * 2.6) < -0.16) continue;
    if (clumps.some((c) => c.p.distanceTo(p) < 2.7)) continue;
    addClump(p, r.float(2.2, 3.4));
    made++;
  }

  const crownDepth = (p) => Math.hypot((p.x - C.x) / R.x, (p.y - C.y) / R.y, (p.z - C.z) / R.z);
  const rects = ['blossomA', 'blossomA', 'blossomB', 'blossomA', 'blossomB'].map((n) => rectOf(n));
  const airy = rectOf('blossomC');
  const strip = rectOf('weep');
  const narrow = { u0: strip.u0 + (strip.u1 - strip.u0) * 0.2, v0: strip.v0, u1: strip.u1 - (strip.u1 - strip.u0) * 0.2, v1: strip.v1 };
  const tones = [[1.03, 0.99, 0.97], [1.09, 1.07, 1.04], [1.02, 0.85, 0.9], [1.05, 0.93, 0.94], [1.02, 0.91, 0.98]];
  const deep = [0.86, 0.64, 0.78];
  const SECTORS = 8;
  const sectorOf = (p) => (Math.floor(((Math.atan2(p.z - G.z, p.x - G.x) / (Math.PI * 2)) + 0.5) * SECTORS) + SECTORS) % SECTORS;

  // ----- hanging boughs -----
  const hangs = [];
  {
    const rr = makeRng('giant:hang');
    const rim = clumps.filter((c) => c.p.y - gy < 19);
    for (let i = 0; i < 430; i++) {
      const c = rim[i % rim.length];
      const s = c.p.clone().add(new V(rr.float(-c.r, c.r) * 0.85, rr.float(-c.r * 0.55, 0), rr.float(-c.r, c.r) * 0.85));
      const radial = Math.hypot(s.x - G.x, s.z - G.z);
      if (radial < 7.5) continue;
      const floor = ground(s.x, s.z) + rr.float(2.4, 6.5) - Math.max(0, radial - 22) * 0.2;
      const L = Math.min(2.2 + Math.pow(rr(), 1.5) * 6.0, s.y - floor);
      if (L < 1.4) continue;
      const out = new V(s.x - G.x, 0, s.z - G.z).normalize();
      const segs = Math.max(2, Math.round(L / 0.85));
      const push = rr.float(0.2, 1.3), wob = rr.float(-0.2, 0.2);
      const pts = [];
      for (let j = 0; j <= segs; j++) {
        const k = j / segs, bow = 1 - Math.pow(1 - k, 2.4);
        pts.push(new V(s.x + out.x * push * bow + wob * Math.sin(k * 5), s.y + 0.55 * Math.sin(Math.min(1, k * 2.4) * Math.PI) * (1 - k) - L * Math.pow(k, 1.1), s.z + out.z * push * bow + wob * Math.cos(k * 4)));
      }
      hangs.push({ pts, out, tone: rr.pick(tones), L });
    }
  }

  // ----- meshes: a detailed set and a distant set -----
  const near = new THREE.Group(), far = new THREE.Group();
  root.add(near, far);
  const tmp = new V(), nrm = new V(), face = new V(), pos = new V(), cn = new V(), local = new V();
  const close = emptyParts();

  function canopy(group, { perClump, size, seg, strandStep, strandWidth, name, detail }) {
    const rr = makeRng(`giant:${name}`), rn = makeRng(`giant:${name}:close`);
    const code = detail ? 3 : 4; // see materials.js: the near set and the far set
    const builders = Array.from({ length: SECTORS }, () => new MB());
    clumps.forEach((c, ci) => {
      const tone = tones[ci % tones.length];
      const mb = builders[sectorOf(c.p)];
      cn.set((c.p.x - C.x) / (R.x * R.x), (c.p.y - C.y) / (R.y * R.y), (c.p.z - C.z) / (R.z * R.z)).normalize();
      const n = Math.round(perClump * (c.r / 2.5) * (c.r / 2.5));
      for (let i = 0; i < n; i++) {
        randDir(rr, local);
        const d = Math.pow(rr(), 0.36);
        pos.set(c.p.x + local.x * c.r * d, c.p.y + local.y * c.r * d * 0.62, c.p.z + local.z * c.r * d);
        nrm.set(local.x, local.y * 1.3 + 0.28, local.z).multiplyScalar(d).addScaledVector(cn, 0.85).normalize();
        face.copy(nrm).multiplyScalar(0.5).add(randDir(rr, tmp));
        const depth = crownDepth(pos);
        const k = Math.min(1, Math.max(0, (depth - 0.3) * 1.25) * 0.55 + (local.y * d + 1) * 0.3 + Math.max(0, pos.y - gy - 14) * 0.018);
        const shade = (0.86 + 0.2 * k) * rr.float(0.94, 1.07);
        const col = [(deep[0] + (tone[0] - deep[0]) * k) * shade, (deep[1] + (tone[1] - deep[1]) * k) * shade, (deep[2] + (tone[2] - deep[2]) * k) * shade];
        const s = size * rr.float(0.78, 1.22);
        const sway = 0.05 + 0.07 * Math.max(0, depth - 0.5);
        card(mb, pos, face, s, s, d > 0.82 && rr.chance(0.45) ? airy : rr.pick(rects), { normal: nrm, color: col, sway, roll: rr.float(0, 6.28), seg, cup: 0.3, code });
        if (detail) sprayPart(close, rn, [0, 0, 1], pos, nrm, Math.min(0.95, s), col, sway, depth);
      }
    });
    hangs.forEach((h, i) => {
      if (i % strandStep) return;
      const mb = builders[sectorOf(h.pts[0])];
      nrm.set(h.out.x, 0.5, h.out.z).normalize();
      const yaw = Math.atan2(h.out.x, -h.out.z) + rr.float(-0.6, 0.6);
      const colorFn = (k) => [h.tone[0] * (0.86 + 0.18 * k), h.tone[1] * (0.82 + 0.18 * k), h.tone[2] * (0.88 + 0.14 * k)];
      const swayFn = (k) => 0.06 + 0.42 * Math.pow(k, 1.5) * Math.min(1, h.L / 6);
      const w = strandWidth * rr.float(0.75, 1.25);
      strand(mb, h.pts, w, yaw, narrow, { normal: nrm, colorFn, swayFn, taper: 0.2, code });
      if (detail) whipParts(close, rn, h.pts, [h.tone[0] * 0.95, h.tone[1] * 0.93, h.tone[2] * 0.95], swayFn, 1.3, 0.25);
      // knots of bloom break up each strand, thickest near the top
      if (detail) for (let j = 0; j < h.pts.length - 1; j++) {
        const k = j / (h.pts.length - 1);
        if (!rr.chance(0.55 * (1 - k * 0.6))) continue;
        pos.copy(h.pts[j]).add(randDir(rr, tmp).multiplyScalar(0.25));
        face.copy(nrm).add(randDir(rr, tmp));
        const s = rr.float(0.5, 0.95) * (1 - k * 0.35);
        card(mb, pos, face, s, s, rr.pick(rects), { normal: nrm, color: colorFn(k), sway: swayFn(k), roll: rr.float(0, 6.28), seg: 1, cup: 0.28, code });
        sprayPart(close, rn, [0, 0, 1], pos, nrm, s, colorFn(k), swayFn(k), 0.9);
      }
      if (i % 2 === 0 && detail) strand(mb, h.pts, w * 0.8, yaw + 1.35, narrow, { normal: nrm, colorFn, swayFn, taper: 0.2, code });
    });
    builders.forEach((mb, i) => {
      if (!mb.i.length) return;
      const mesh = new THREE.Mesh(mb.build(), mats.blossom);
      mesh.name = `ancient-bloom-${name}-${i}`;
      mesh.castShadow = mesh.receiveShadow = true;
      mesh.matrixAutoUpdate = false;
      mats.dress(mesh);
      group.add(mesh);
    });
  }
  canopy(near, { perClump: 64, size: 1.08, seg: 2, strandStep: 1, strandWidth: 0.95, name: 'near', detail: true });
  canopy(far, { perClump: 11, size: 2.55, seg: 1, strandStep: 3, strandWidth: 2.2, name: 'far', detail: false });

  function timber(group, detail) {
    const mb = new MB();
    for (const b of branches) {
      if (!detail && b.twig) continue;
      let { pts, radii } = b;
      if (!detail) {
        pts = b.pts.filter((_, i) => i % 3 === 0 || i === b.pts.length - 1);
        radii = b.radii.filter((_, i) => i % 3 === 0 || i === b.radii.length - 1);
      }
      tube(mb, pts, radii, detail ? b.sides : Math.max(3, b.sides >> 1), {
        color: [1.05, 0.96, 0.9], gnarl: b.gnarl ?? 0, ridges: detail ? b.ridges ?? 0 : 0, ridgeDepth: b.core ? 0.34 : 0.22, twist: b.core ? 0.55 : 0.8, seed: pts.length + radii[0] * 7, cap: true,
        sway: b.thin ? (k) => (b.twig ? 0.05 + 0.04 * k : 0.03 * k * k) : null,
        colorFn: detail ? (c, p, n, len) => {
          // moss and pale lichen on whatever faces up
          const m = Math.max(0, n.y * 0.8 + noise3(p.x * 0.55, p.y * 0.55, p.z * 0.55) * 1.5 - 0.3);
          if (m > 0) { const t = Math.min(1, m * 1.6); c.set(c.x + (0.66 - c.x) * t, c.y + (1.35 - c.y) * t, c.z + (0.34 - c.z) * t); }
          const shade = 0.84 + noise3(p.x * 1.7, p.y * 0.9, p.z * 1.7) * 0.5;
          c.multiplyScalar(shade);
          void len;
        } : null,
      });
    }
    const mesh = new THREE.Mesh(mb.build({ smooth: detail }), mats.bark);
    mesh.name = `ancient-wood-${detail ? 'near' : 'far'}`;
    mesh.castShadow = mesh.receiveShadow = true;
    mesh.matrixAutoUpdate = false;
    mats.dress(mesh);
    group.add(mesh);
  }
  timber(near, true);
  timber(far, false);

  grove.addSource({ m: new THREE.Matrix4(), centre: P(0, 13, 0), reach: 36, parts: close });

  // ----- shimenawa: two thick straw strands twisted round the bole, hung with paper -----
  const props = new kit.Batch({ name: 'ancient-shrine', cellSize: 400, fineDistance: 150 });
  const { geo, mat } = kit;
  const ropeR = 3.72, ropeY = 3.1;
  const ringAt = (a, lift = 0, out = 0) => [G.x + Math.cos(a) * (ropeR + out), gy + ropeY + Math.sin(a * 2 + 1) * 0.12 + lift, G.z + Math.sin(a) * (ropeR + out)];
  const facing = -Math.PI / 2; // thickest toward the gate on the north side
  for (let s = 0; s < 2; s++) {
    const pts = [];
    for (let i = 0; i <= 170; i++) {
      const a = (i / 170) * Math.PI * 2, tw = a * 26 + s * Math.PI;
      const fat = 0.55 + 0.45 * Math.pow(Math.max(0, Math.cos(a - facing)), 1.2);
      pts.push(ringAt(a, Math.sin(tw) * 0.17 * fat, Math.cos(tw) * 0.17 * fat));
    }
    const thick = (k) => 0.18 * (0.55 + 0.45 * Math.pow(Math.max(0, Math.cos(k * Math.PI * 2 - facing)), 1.2));
    props.add(geo.tube(pts, thick, thick, 8, { caps: false }), mat.thatch, { color: [1.8, 1.55, 1.1] });
  }
  const paperB = new MB();
  for (let i = 0; i < 18; i++) {
    const a = (i / 18) * Math.PI * 2 + 0.11;
    const [x, y, z] = ringAt(a, -0.2, 0.2);
    const tx = -Math.sin(a), tz = Math.cos(a), nx = Math.cos(a), nz = Math.sin(a);
    // zigzag streamer: four steps of white paper
    let ox = 0, oy = 0;
    for (let k = 0; k < 4; k++) {
      const w = 0.17, h = 0.24, step = 0.11;
      const q = (u, v) => paperB.v(x + tx * (ox + u) + nx * 0.02 * k, y - oy - v, z + tz * (ox + u) + nz * 0.02 * k, nx, 0.3, nz, 0, 0, 1.0, 0.98, 0.93, 0.03 + 0.03 * k);
      const a0 = q(0, 0), a1 = q(w, 0.05), a2 = q(w, h + 0.05), a3 = q(0, h);
      paperB.quad(a0, a1, a2, a3);
      ox += step; oy += h * 0.86;
    }
    if (i % 3 === 1) {
      const [sx, sy, sz] = ringAt(a + 0.17, -0.1, 0.12);
      props.add(geo.cylinder(0.02, 0.13, 0.75, 7), mat.thatch, { x: sx, y: sy - 0.8, z: sz, color: [1.9, 1.6, 1.1] });
    }
  }
  const paper = new THREE.Mesh(paperB.build(), mats.stem);
  paper.name = 'shide';
  paper.castShadow = false;
  paper.receiveShadow = true;
  mats.dress(paper);
  root.add(paper);

  // ----- crutches under the low limbs -----
  for (const limb of limbs.filter((l) => l.low)) {
    for (const k of [0.56, 0.82]) {
      const at = along(limb.pts, k);
      const under = at.p.y - limb.radii[Math.round(k * (limb.radii.length - 1))] * 0.75;
      const side = new V(-at.t.z, 0, at.t.x).normalize();
      const top = new V(at.p.x, under - 0.05, at.p.z);
      for (const s of [1, -1]) {
        const foot = new V(at.p.x + side.x * s * 0.85, 0, at.p.z + side.z * s * 0.85);
        foot.y = ground(foot.x, foot.z) - 0.2;
        props.add(geo.tube([[foot.x, foot.y, foot.z], [top.x + side.x * s * 0.2, top.y, top.z + side.z * s * 0.2]], 0.13, 0.13, 8), mat.wood, { color: [0.75, 0.68, 0.62] });
        props.add(geo.cylinder(0.24, 0.3, 0.24, 8), mat.stone, { x: foot.x, y: foot.y + 0.14, z: foot.z });
      }
      props.add(geo.tube([[top.x - side.x * 0.65, top.y, top.z - side.z * 0.65], [top.x + side.x * 0.65, top.y, top.z + side.z * 0.65]], 0.15, 0.13, 8), mat.wood, { color: [0.75, 0.68, 0.62] });
      footprints.add({ x: at.p.x, z: at.p.z, r: 1 }, 'prop');
    }
  }

  // ----- fence, gate, little shrine -----
  const FR = 8.6;
  const posts = 58;
  const fencePts = [];
  for (let i = 0; i <= posts; i++) {
    const a = facing + 0.17 + (i / posts) * (Math.PI * 2 - 0.34);
    const x = G.x + Math.cos(a) * FR, z = G.z + Math.sin(a) * FR;
    fencePts.push([x, ground(x, z), z]);
  }
  fencePts.forEach(([x, y, z], i) => {
    const big = i === 0 || i === posts || i % 7 === 0;
    props.add(geo.box(big ? 0.17 : 0.1, big ? 1.2 : 0.95, big ? 0.17 : 0.1), mat.woodDark, { x, y: y - 0.1, z, yaw: -(facing + 0.17 + (i / posts) * (Math.PI * 2 - 0.34)) });
    if (big) props.add(geo.cylinder(0.02, 0.13, 0.12, 4), mat.bronze, { x, y: y + 1.1, z, fine: true });
  });
  for (const h of [0.42, 0.72]) props.add(geo.tube(fencePts.map(([x, y, z]) => [x, y + h, z]), 0.045, 0.045, 5, { caps: false }), mat.woodDark);
  // rope with paper across the gap of the fence, and a red gate before it
  const gz = G.z - FR - 2.4;
  props.addParts(kit.arch.torii({ width: 3.2, height: 3.5 }), { x: G.x, y: ground(G.x, gz) - 0.05, z: gz });
  // offering box and a tiny shrine on a stone plinth
  const hz = G.z - 6.4, hy = ground(G.x, hz);
  props.add(geo.box(2.2, 0.55, 1.6), mat.stone, { x: G.x, y: hy - 0.1, z: hz });
  props.add(geo.box(1.25, 0.9, 0.85), mat.wood, { x: G.x, y: hy + 0.45, z: hz, color: [1.25, 1.1, 0.95] });
  props.add(geo.box(0.42, 0.56, 0.02), mat.windowGlow, { x: G.x, y: hy + 0.56, z: hz - 0.44 });
  for (const s of [-1, 1]) {
    props.add(geo.box(1.1, 0.07, 1.35), mat.copperRoof, { x: G.x + s * 0.47, y: hy + 1.55 - 0.02, z: hz - 0.02, roll: -s * 0.55 });
    props.add(geo.cylinder(0.06, 0.06, 1.0, 8), mat.lacquer, { x: G.x + s * 0.66, y: hy + 0.45, z: hz - 0.5 });
  }
  props.add(geo.box(0.16, 0.14, 1.45), mat.lacquerBlack, { x: G.x, y: hy + 1.82, z: hz });
  props.add(geo.box(0.95, 0.42, 0.42), mat.woodDark, { x: G.x, y: hy - 0.05, z: hz - 1.35 });
  footprints.add({ x: G.x, z: G.z, r: FR + 0.4 }, 'building');
  footprints.add({ x: G.x, z: gz, r: 2 }, 'prop');

  // ----- paper lanterns in the boughs -----
  const pools = [];
  let lamps = 0;
  const lamp = (top, drop, i) => {
    const y = top.y - drop;
    props.add(geo.cylinder(0.012, 0.012, drop - 0.55, 4), mat.lacquerBlack, { x: top.x, y: y + 0.58, z: top.z, fine: true, cast: false });
    props.addParts(kit.arch.chochin({ r: 0.3, h: 0.66, body: i % 3 === 2 ? mat.lanternWarm : mat.lanternRed }), { x: top.x, y, z: top.z });
    pools.push({ x: top.x, y: ground(top.x, top.z), z: top.z, r: 2.4 });
    lamps++;
  };
  limbs.filter((l) => !l.leader).forEach((limb, li) => {
    for (const k of limb.low ? [0.3, 0.45, 0.68, 0.94] : [0.34, 0.55, 0.76]) {
      const at = along(limb.pts, k);
      const top = at.p.clone().add(new V(0, -0.5, 0));
      const want = ground(top.x, top.z) + 2.7 + ((li + lamps) % 3) * 0.55;
      lamp(top, Math.max(0.9, Math.min(top.y - want, 4.4)), lamps);
    }
  });
  // a swag of small lanterns round the outside of the fence
  const ring = 26;
  let prevTop = null;
  for (let i = 0; i <= ring; i++) {
    const a = facing + 0.55 + (i / ring) * (Math.PI * 2 - 1.1);
    const x = G.x + Math.cos(a) * 13.5, z = G.z + Math.sin(a) * 13.5, y = ground(x, z);
    const top = [x, y + 2.75, z];
    if (i % 2 === 0) { props.add(geo.cylinder(0.045, 0.055, 2.85, 6), mat.woodDark, { x, y: y - 0.05, z }); footprints.add({ x, z, r: 0.25 }, 'prop'); }
    if (prevTop) {
      const sag = (k) => [prevTop[0] + (top[0] - prevTop[0]) * k, prevTop[1] + (top[1] - prevTop[1]) * k - Math.sin(k * Math.PI) * 0.34, prevTop[2] + (top[2] - prevTop[2]) * k];
      props.add(geo.tube([0, 0.25, 0.5, 0.75, 1].map(sag), 0.012, 0.012, 4, { caps: false }), mat.lacquerBlack, { fine: true, cast: false });
      for (const k of [0.33, 0.67]) {
        const p = sag(k);
        props.addParts(kit.arch.chochin({ r: 0.13, h: 0.3, body: (i + (k > 0.5 ? 1 : 0)) % 2 ? mat.lanternRed : mat.lanternWarm }), { x: p[0], y: p[1] - 0.4, z: p[2] });
      }
    }
    prevTop = top;
  }
  // moss in ragged tufts on top of the roots
  const tufts = [0, 1, 2].map((k) => boulderGeometry(31 + k, 2, kit.noise, { flat: 0.5, crag: 0.5 }));
  const tuft = (x, y, z, size) => props.add(tufts[r.int(0, 2)], mat.moss, { x, y, z, scale: [size * r.float(0.7, 1.3), size * r.float(0.45, 0.8), size * r.float(0.7, 1.3)], yaw: r.float(0, 6.28), fine: true, color: [r.float(0.8, 1.15), r.float(0.95, 1.2), r.float(0.65, 0.9)] });
  for (const { pts, radii } of rootPaths) {
    for (let i = 3; i < pts.length; i++) {
      const p = pts[i], rad = radii[i], g = ground(p.x, p.z);
      if (p.y + rad < g) break;
      if (r.chance(0.4)) for (let k = 0; k < 4; k++) tuft(p.x + r.float(-0.7, 0.7) * rad, p.y + rad * 0.72, p.z + r.float(-0.7, 0.7) * rad, rad * r.float(0.25, 0.5));
    }
  }
  props.build(root);

  // places for birds: along the low and great limbs
  limbs.forEach((limb, i) => {
    const at = along(limb.pts, limb.leader ? 0.6 : 0.4 + (i % 3) * 0.16);
    spots.add({ type: 'perch', position: [at.p.x, at.p.y + limb.radii[Math.round(at.f * (limb.radii.length - 1) / (limb.pts.length - 1))] + 0.05, at.p.z], yaw: limb.a, tree: 'ancient' });
  });

  // near and far blossom dissolve into each other card by card across a wide band of distance
  const centre = P(0, 15, 0);
  const update = (camera) => {
    const d = camera.position.distanceTo(centre);
    const [d0, d1] = ctx.quality === 'ultra' ? [150, 300] : ctx.quality === 'medium' ? [60, 120] : [100, 200];
    mats.swap.uGiant.value.set(d, d0, d1);
    near.visible = d < d1;
    far.visible = d > d0;
  };
  void O;
  return { update, pools, x: G.x, z: G.z, y: gy, radius: 28, height: 31 };
}
