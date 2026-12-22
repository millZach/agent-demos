// Boats: hulls and fittings built in code, instanced per kind, moved along smooth paths as pure functions of t, with wakes.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { folder, loopPath, PREMULTIPLIED_FOG, premultiplied } from './util.js';
import { WAKES } from './surface.js';

const TAU = Math.PI * 2;
const lerp = (a, b, t) => a + (b - a) * t;

// ---------- hull ----------
function hullShape({ L, B, top = 0.42, bowRise = 0.5, sternRise = 0.14, draft = 0.2, stern = 0.62 }) {
  const half = (s) => {
    if (s < 0.42) return (B / 2) * (stern + (1 - stern) * Math.sin((s / 0.42) * Math.PI * 0.5));
    const k = (s - 0.42) / 0.58;
    return (B / 2) * Math.max(0.05, Math.pow(Math.max(0, Math.cos(k * Math.PI * 0.5)), 0.66));
  };
  const sheer = (s) => top + bowRise * Math.pow(Math.max(0, (s - 0.5) / 0.5), 2.4) + sternRise * Math.pow(Math.max(0, (0.36 - s) / 0.36), 2);
  const keel = (s) => -draft + (draft + 0.2) * Math.pow(Math.max(0, (s - 0.7) / 0.3), 2.2) + draft * 0.55 * Math.pow(Math.max(0, (0.16 - s) / 0.16), 2);
  return { L, half, sheer, keel, z: (s) => (s - 0.5) * L };
}

function hullParts(kit, shape, { floor = 0.09, paint = {}, N = 26 } = {}) {
  const { geo, mat } = kit;
  const { half, sheer, keel, z } = shape;
  const railSides = N > 20 ? 6 : 4;
  const parts = [];
  const push = (g, color, m = mat.wood) => parts.push({ geo: geo.paint(g, color), mat: m });
  const outer = (s, side) => {
    const k = keel(s), t = sheer(s), h = half(s);
    return [[0, k], [side * h * 0.72, k + 0.05], [side * h * 0.93, lerp(k, t, 0.55)], [side * h, t]];
  };
  const inner = (s, side) => {
    const t = sheer(s), h = half(s), f = Math.min(Math.max(floor, keel(s) + 0.07), t - 0.05);
    return [[0, f], [side * Math.max(0, h * 0.8 - 0.045), f], [side * Math.max(0, h * 0.93 - 0.06), Math.max(f + 0.02, lerp(keel(s), t, 0.6))], [side * Math.max(0, h - 0.065), t]];
  };
  const strip = (pointsOf, a, b, side, flip, lift = 0) => {
    const bd = new geo.Builder();
    const rows = [];
    for (let j = 0; j <= N; j++) {
      const s = j / N, p = pointsOf(s, side);
      const girth = Math.hypot(p[b][0] - p[a][0], p[b][1] - p[a][1]);
      rows.push([[p[a][0] + side * lift, p[a][1], z(s), a * 0.31, z(s)], [p[b][0] + side * lift * 1.6, p[b][1], z(s), a * 0.31 + girth, z(s)]]);
    }
    bd.grid(rows, flip);
    return bd.build();
  };
  const outerTints = [paint.bottom ?? 0x77665a, paint.lower ?? 0xc9b39a, paint.upper ?? 0xf6e2c4];
  for (const side of [1, -1]) {
    for (let i = 0; i < 3; i++) push(strip(outer, i, i + 1, side, side < 0, i * 0.006), outerTints[i]);
    for (let i = 0; i < 3; i++) push(strip(inner, i, i + 1, side, side > 0), i === 0 ? (paint.floor ?? 0xbfa789) : (paint.inside ?? 0xdcc3a0));
    // gunwale cap and rubbing strake
    const cap = new geo.Builder(), rows = [];
    for (let j = 0; j <= N; j++) {
      const s = j / N, a = outer(s, side)[3], b = inner(s, side)[3];
      rows.push([[a[0], a[1], z(s), 0, z(s)], [b[0], b[1], z(s), 0.07, z(s)]]);
    }
    cap.grid(rows, side < 0);
    push(cap.build(), 0x8a6f58);
    push(geo.tube(Array.from({ length: N + 1 }, (_, j) => { const s = j / N, p = outer(s, side)[3]; return [p[0], p[1] - 0.005, z(s)]; }), 0.038, 0.035, railSides), paint.rail ?? 0x6c5242);
    push(geo.tube(Array.from({ length: N + 1 }, (_, j) => { const s = j / N, p = outer(s, side)[2]; return [p[0] * 1.015, p[1], z(s)]; }), 0.018, 0.022, 3), 0x5d473a);
    // ribs inside
    for (let s = 0.14; s < 0.86; s += 0.12) {
      const p = inner(s, side);
      push(geo.tube([[p[1][0], p[1][1] + 0.01, z(s)], [p[2][0] - side * 0.015, p[2][1], z(s)], [p[3][0] - side * 0.012, p[3][1] - 0.02, z(s)]], 0.022, 0.03, 4), 0x9b7f64);
    }
  }
  // transom
  const tr = new geo.Builder();
  const o = [1, -1].map((side) => outer(0, side));
  const i0 = [1, -1].map((side) => inner(0, side));
  for (let k = 0; k < 3; k++) {
    const q = [o[1][k], o[0][k], o[0][k + 1], o[1][k + 1]].map((p) => tr.vert(p[0], p[1], z(0), p[0], p[1]));
    tr.quad(q[1], q[0], q[3], q[2]);
    const qi = [i0[1][k], i0[0][k], i0[0][k + 1], i0[1][k + 1]].map((p) => tr.vert(p[0], p[1], z(0) + 0.07, p[0], p[1]));
    tr.quad(qi[0], qi[1], qi[2], qi[3]);
  }
  push(tr.build(), 0xb89c80);
  push(geo.place(geo.box(half(0) * 2 + 0.04, 0.07, 0.11), 0, sheer(0) - 0.045, z(0) + 0.035), 0x6c5242);
  // stem post
  push(geo.tube([[0, keel(0.96) - 0.02, z(0.96)], [0, lerp(keel(1), sheer(1), 0.55), z(1) + 0.05], [0, sheer(1), z(1) + 0.1], [0, sheer(1) + 0.2, z(1) + 0.19]], (k) => 0.055 - k * 0.018, (k) => 0.055 - k * 0.018, 6), 0x5d473a);
  push(geo.place(geo.cylinder(0.05, 0.05, 0.05, 8), 0, sheer(1) + 0.19, z(1) + 0.19), 0xd9a441);
  return parts;
}

function thwart(kit, shape, s, y = 0.31) {
  return { geo: kit.geo.paint(kit.geo.place(kit.geo.box(Math.max(0.2, shape.half(s) * 1.86), 0.05, 0.24), 0, y, shape.z(s)), 0xf2dcbc), mat: kit.mat.wood };
}

// ---------- props ----------
function basket(kit, x, y, z, r = 0.19, fish = true) {
  const { geo, mat } = kit;
  const parts = [{ geo: geo.paint(geo.place(geo.lathe([[0.001, 0], [r * 0.7, 0.005], [r * 0.95, r * 0.5], [r, r * 1.15], [r * 1.06, r * 1.22], [r * 0.93, r * 1.2], [r * 0.9, r * 0.6]], 14), x, y, z), 0xd8b77a), mat: mat.woodLight }];
  for (let i = 1; i < 4; i += 2) parts.push({ geo: geo.paint(geo.place(new THREE.TorusGeometry(r * (0.86 + i * 0.05), 0.011, 3, 12).rotateX(Math.PI / 2), x, y + r * (0.25 + i * 0.3), z), 0x8a6a40), mat: mat.woodLight });
  if (fish) for (let i = 0; i < 5; i++) {
    const g = new THREE.SphereGeometry(1, 6, 4).scale(r * 0.6, r * 0.14, r * 0.17).rotateY(i * 2.4).rotateZ(Math.sin(i * 5.1) * 0.3);
    parts.push({ geo: geo.paint(geo.place(g, x + Math.cos(i * 2.4) * r * 0.35, y + r * (0.94 + (i % 3) * 0.08), z + Math.sin(i * 2.4) * r * 0.35), i % 3 ? 0xaebdc4 : 0xd09a7a), mat: mat.roofRidge });
  }
  return parts;
}

function bucket(kit, x, y, z) {
  const { geo, mat } = kit;
  const parts = [{ geo: geo.paint(geo.place(geo.lathe([[0.001, 0], [0.13, 0], [0.155, 0.27], [0.135, 0.27], [0.115, 0.04], [0.001, 0.04]], 14), x, y, z), 0xf4dfb8), mat: mat.wood }];
  for (const h of [0.05, 0.21]) parts.push({ geo: geo.paint(geo.place(new THREE.TorusGeometry(0.135 + h * 0.09, 0.012, 3, 12).rotateX(Math.PI / 2), x, y + h, z), 0x6d5030), mat: mat.woodDark });
  return parts;
}

function ropeCoil(kit, x, y, z, r = 0.16) {
  const { geo, mat } = kit;
  return [0, 1, 2].map((i) => ({ geo: geo.paint(geo.place(new THREE.TorusGeometry(r - i * 0.032, 0.019, 3, 14).rotateX(Math.PI / 2), x, y + 0.018 + i * 0.012, z), 0xcdb07a), mat: mat.woodLight }));
}

function movedParts(parts, matrix) {
  return parts.map((p) => ({ ...p, geo: p.geo.clone().applyMatrix4(matrix) }));
}

function hangingLantern(kit, x, y, z, { r = 0.16, h = 0.34, body } = {}) {
  const { geo, arch, mat } = kit;
  return arch.chochin({ r, h, body: body ?? mat.lanternWarm }).map((p) => ({ geo: geo.place(p.geo.clone(), x, y - h * 1.35, z), mat: p.mat }));
}

// ---------- boat kinds ----------
function fisherParts(kit) {
  const { geo, mat } = kit;
  const sh = hullShape({ L: 6.2, B: 1.62 });
  const parts = hullParts(kit, sh);
  parts.push(thwart(kit, sh, 0.24), thwart(kit, sh, 0.5), thwart(kit, sh, 0.68));
  parts.push(...basket(kit, 0.24, 0.09, 0.3, 0.2), ...basket(kit, -0.28, 0.09, -0.28, 0.16, false), ...bucket(kit, -0.27, 0.09, 0.55), ...ropeCoil(kit, 0.12, 0.09, -0.85), ...ropeCoil(kit, -0.05, 0.09, 1.85, 0.14));
  // a straw cushion where the fisher sits
  parts.push({ geo: geo.paint(geo.place(geo.cylinder(0.19, 0.2, 0.05, 14), 0, 0.36, sh.z(0.68)), 0xd9bd82), mat: mat.woodLight });
  // lantern on a bent bamboo pole at the stern
  parts.push({ geo: geo.paint(geo.tube([[-0.32, 0.12, -2.45], [-0.34, 1.0, -2.55], [-0.33, 1.62, -2.72], [-0.3, 1.82, -3.02]], 0.025, 0.025, 6), 0xd8c27c), mat: mat.woodLight });
  parts.push(...hangingLantern(kit, -0.3, 1.82, -3.02, { r: 0.15, h: 0.34 }));
  // oars shipped along the side, a long bamboo pole and a spare rod
  parts.push({ geo: geo.paint(geo.tube([[0.5, 0.36, -2.0], [0.55, 0.42, 1.5]], 0.022, 0.022, 6), 0xf0dcae), mat: mat.woodLight });
  parts.push({ geo: geo.paint(geo.place(geo.box(0.12, 0.02, 0.6), 0.5, 0.36, -2.2), 0xd9c39a), mat: mat.wood });
  parts.push({ geo: geo.paint(geo.tube([[-0.48, 0.4, -1.4], [-0.42, 0.55, 1.2], [-0.3, 0.72, 2.6]], (k) => 0.016 - k * 0.011, (k) => 0.016 - k * 0.011, 5), 0xe6d28e), mat: mat.woodLight });
  return { shape: sh, parts };
}

function wasenParts(kit) {
  const { geo, mat } = kit;
  const sh = hullShape({ L: 6.6, B: 1.66, bowRise: 0.56 });
  const parts = hullParts(kit, sh, { N: 15, paint: { upper: 0xe8cfae, lower: 0xb59c84 } });
  parts.push(thwart(kit, sh, 0.34), thwart(kit, sh, 0.55), thwart(kit, sh, 0.72));
  parts.push(...ropeCoil(kit, 0, 0.09, 2.1, 0.15), ...bucket(kit, 0.28, 0.09, -1.2));
  // bundles of goods amidships under a woven mat
  const bundle = (x, z, w, c) => ({ geo: geo.paint(geo.place(new THREE.SphereGeometry(1, 9, 6).scale(w, w * 0.62, w * 1.15), x, 0.09 + w * 0.5, z), c), mat: mat.woodLight });
  parts.push(bundle(-0.2, -0.35, 0.27, 0xe0c58c), bundle(0.22, -0.1, 0.23, 0xc9a96c), bundle(-0.02, 0.15, 0.2, 0xd8bb80));
  parts.push({ geo: geo.paint(geo.place(geo.box(0.16, 0.14, 0.14), 0.42, sh.sheer(0.08) - 0.04, -2.85), 0x5d473a), mat: mat.wood });
  return { shape: sh, parts };
}

function yakataParts(kit) {
  const { geo, mat, arch, roof } = kit;
  const sh = hullShape({ L: 14.6, B: 3.5, top: 0.62, bowRise: 0.82, sternRise: 0.34, draft: 0.34, stern: 0.72 });
  const parts = hullParts(kit, sh, { floor: 0.14, paint: { upper: 0xf0d6b0, lower: 0x9a7a64 } });
  const add = (g, color, m = mat.wood) => parts.push({ geo: geo.paint(g, color), mat: m });
  const F = 0.46, Z0 = -4.6, Z1 = 3.8, HX = 1.42;
  // raised deck, tatami and dark borders
  add(geo.place(geo.box(HX * 2 + 0.12, 0.16, Z1 - Z0 + 0.5), 0, F - 0.16, (Z0 + Z1) / 2), 0xc7a986);
  for (let z = Z0 + 0.25; z < Z1 - 0.2; z += 0.92) for (const x of [-0.66, 0.66]) {
    add(geo.place(geo.box(1.27, 0.014, 0.87), x, F, z + 0.44), (Math.round(z) & 1) ? 0xcfc78a : 0xc3bd80, mat.woodLight);
    add(geo.place(geo.box(1.27, 0.02, 0.04), x, F, z), 0x3a2c48, mat.woodDark);
  }
  // decks at bow and stern
  add(geo.place(geo.box(1.9, 0.06, 1.5), 0, 0.4, Z1 + 0.95), 0xd9bc96);
  add(geo.place(geo.box(2.2, 0.06, 1.7), 0, 0.4, Z0 - 1.05), 0xd9bc96);
  // posts and beams
  const posts = [];
  for (let i = 0; i <= 5; i++) posts.push(lerp(Z0, Z1, i / 5));
  for (const z of posts) for (const x of [-HX, HX]) add(geo.place(geo.box(0.11, 1.86, 0.11), x, F, z), 0xb8321d, mat.lacquer);
  for (const x of [-HX, HX]) {
    add(geo.place(geo.box(0.12, 0.14, Z1 - Z0 + 0.2), x, F + 1.8, (Z0 + Z1) / 2), 0x17110f, mat.lacquerBlack);
    add(geo.place(geo.box(0.07, 0.07, Z1 - Z0), x, F + 1.62, (Z0 + Z1) / 2), 0xb8321d, mat.lacquer);
    // low red rail
    add(geo.place(geo.box(0.07, 0.07, Z1 - Z0), x, F + 0.5, (Z0 + Z1) / 2), 0xc4391f, mat.lacquer);
    add(geo.place(geo.box(0.05, 0.05, Z1 - Z0), x, F + 0.24, (Z0 + Z1) / 2), 0xc4391f, mat.lacquer);
    for (let z = Z0 + 0.34; z < Z1; z += 0.34) add(geo.place(geo.box(0.035, 0.5, 0.035), x, F, z), 0xc4391f, mat.lacquer);
    // rolled bamboo blinds in every bay
    for (let i = 0; i < 5; i++) {
      const zc = lerp(Z0, Z1, (i + 0.5) / 5), len = (Z1 - Z0) / 5 - 0.16;
      add(geo.place(new THREE.CylinderGeometry(0.07, 0.07, len, 10).rotateX(Math.PI / 2), x, F + 1.5, zc), 0xd7bd7c, mat.woodLight);
      for (const dz of [-len * 0.34, len * 0.34]) add(geo.place(geo.box(0.155, 0.17, 0.035), x, F + 1.42, zc + dz), 0x8a2a1c, mat.lacquer);
    }
  }
  for (const z of posts) add(geo.place(geo.box(HX * 2, 0.1, 0.09), 0, F + 1.86, z), 0x17110f, mat.lacquerBlack);
  // ceiling boards
  add(geo.place(geo.box(HX * 2, 0.04, Z1 - Z0), 0, F + 1.95, (Z0 + Z1) / 2), 0xd9b88c);
  // curved roof, ridge along the boat
  const r = roof.make({ type: 'irimoya', w: Z1 - Z0 + 1.5, d: HX * 2 + 1.15, rise: 0.72, lift: 0.24, curve: 0.55, thickness: 0.09, detail: 2, ornament: 'none', mats: { tile: mat.wood, ridge: mat.lacquerBlack, wood: mat.woodDark, plaster: mat.wood, gold: mat.gold } });
  const rm = new THREE.Matrix4().makeRotationY(Math.PI / 2).setPosition(0, F + 1.98, (Z0 + Z1) / 2);
  for (const p of r.parts) {
    const g = p.geo.clone().applyMatrix4(rm);
    parts.push({ geo: p.mat === mat.wood ? geo.paint(g, 0x8c6f62) : g, mat: p.mat });
  }
  for (const s of [1, -1]) add(geo.place(new THREE.SphereGeometry(0.13, 10, 8).scale(1, 1.25, 1), 0, F + 2.72, (Z0 + Z1) / 2 + s * 2.9), 0xffffff, mat.gold);
  // strings of lanterns along both eaves
  for (const x of [-HX - 0.3, HX + 0.3]) {
    for (let z = Z0 - 0.25, i = 0; z <= Z1 + 0.3; z += 0.66, i++) parts.push(...hangingLantern(kit, x, F + 1.94, z, { r: 0.135, h: 0.29, body: i % 2 ? mat.lanternRed : mat.lanternWarm }));
    add(geo.tube([[x, F + 1.95, Z0 - 0.4], [x, F + 1.93, (Z0 + Z1) / 2], [x, F + 1.95, Z1 + 0.45]], 0.012, 0.012, 4), 0x3a2a20, mat.woodDark);
  }
  // cushions, low tables, sake flasks and little dishes
  for (let i = 0; i < 4; i++) {
    const z = Z0 + 1.15 + i * 2.02;
    add(geo.place(geo.box(0.62, 0.05, 1.05), 0, F + 0.24, z), 0x4a2018, mat.lacquer);
    for (const dx of [-0.24, 0.24]) for (const dz of [-0.44, 0.44]) add(geo.place(geo.box(0.05, 0.24, 0.05), dx, F, z + dz), 0x4a2018, mat.lacquer);
    add(geo.place(geo.lathe([[0.001, 0], [0.055, 0], [0.065, 0.07], [0.02, 0.13], [0.025, 0.17], [0.001, 0.17]], 10), 0.05, F + 0.29, z + 0.1), 0xf2f0e6, mat.plain);
    for (let k = 0; k < 5; k++) add(geo.place(geo.cylinder(0.05, 0.032, 0.035, 10), Math.sin(k * 2.4 + i) * 0.2, F + 0.29, z - 0.38 + k * 0.19), k % 2 ? 0xd8452c : 0x2f4a6e, mat.plain);
    for (const x of [-0.92, 0.92]) for (const dz of [-0.42, 0.42]) add(geo.place(geo.box(0.52, 0.07, 0.52), x, F, z + dz), (i + (x > 0 ? 1 : 0)) % 2 ? 0x7c2440 : 0x2c3f73, mat.woodLight);
  }
  // bow ornament, banner pole and stern lantern
  add(geo.tube([[0, 1.15, 7.0], [0, 1.75, 7.55], [0, 1.95, 7.72]], 0.07, 0.07, 6), 0x17110f, mat.lacquerBlack);
  add(geo.place(new THREE.SphereGeometry(0.12, 12, 10), 0, 2.0, 7.76), 0xffffff, mat.gold);
  add(geo.place(geo.cylinder(0.03, 0.035, 2.6, 8), 0.62, 0.42, 5.05), 0xd8c27c, mat.woodLight);
  add(geo.place(geo.box(0.04, 0.035, 0.66), 0.62, 2.94, 5.4), 0xd8c27c, mat.woodLight);
  parts.push(...hangingLantern(kit, -0.7, 2.35, -6.3, { r: 0.22, h: 0.5, body: mat.lanternRed }));
  add(geo.place(geo.cylinder(0.035, 0.04, 2.0, 8), -0.7, 0.42, -6.3), 0x3a2a20, mat.woodDark);
  // curtains
  for (const [w, x, y, zz, color] of [[0.62, 0.62, 2.9, 5.4, 0x8c1f18], [HX * 1.9, 0, F + 1.82, Z0 - 0.06, 0x2a3566], [HX * 1.9, 0, F + 1.82, Z1 + 0.06, 0x2a3566]]) {
    const g = arch.noren({ w, h: w < 1 ? 1.2 : 0.42, strips: w < 1 ? 1 : 6 });
    if (w < 1) g.rotateY(Math.PI / 2);
    parts.push({ geo: geo.paint(geo.place(g, x, y, zz), color), mat: mat.cloth });
  }
  return { shape: sh, parts, floor: F, posts };
}

/** Hobikisen: a low boat under one enormous billowing sail. */
function sailParts(kit) {
  const { geo, mat } = kit;
  const sh = hullShape({ L: 9.0, B: 2.2, top: 0.5, bowRise: 0.72, sternRise: 0.3, draft: 0.26 });
  const parts = hullParts(kit, sh, { floor: 0.11, paint: { upper: 0xc9a785, lower: 0x8f7360 } });
  const add = (g, color, m = mat.wood) => parts.push({ geo: geo.paint(g, color), mat: m });
  parts.push(thwart(kit, sh, 0.3, 0.38), thwart(kit, sh, 0.55, 0.38), thwart(kit, sh, 0.72, 0.38));
  parts.push(...basket(kit, 0.35, 0.11, -1.0, 0.24), ...ropeCoil(kit, -0.3, 0.11, 2.2, 0.2), ...bucket(kit, -0.45, 0.11, -2.4));
  const MZ = 0.45, H = 7.4;
  add(geo.place(geo.cylinder(0.055, 0.1, H, 10), 0, 0.1, MZ), 0xd9bd8c, mat.woodLight);
  // the sail: vertical cloth panels, bellied forward
  const W = 7.6, top = H - 0.35, bottom = 1.55;
  const belly = (u, v) => Math.sin(Math.PI * (0.06 + u * 0.88)) * (0.35 + 1.15 * Math.sin(Math.PI * Math.min(1, v * 0.86 + 0.07)));
  const at = (u, v) => [(u - 0.5) * W * (0.94 + 0.06 * v), lerp(top, bottom, v) - Math.sin(Math.PI * u) * 0.22 * v, MZ + 0.12 + belly(u, v)];
  const P = 11;
  for (let i = 0; i < P; i++) {
    const u0 = i / P + 0.004, u1 = (i + 1) / P - 0.004;
    const b = new geo.Builder(), sway = [];
    const rows = [];
    for (let j = 0; j <= 14; j++) {
      const v = j / 14, row = [];
      for (let k = 0; k <= 2; k++) { const u = lerp(u0, u1, k / 2), p = at(u, v); row.push([p[0], p[1], p[2], u * W, v * 5]); sway.push(0.16 * Math.sin(Math.PI * u) * Math.sin(Math.PI * v)); }
      rows.push(row);
    }
    b.grid(rows);
    const g = b.build();
    g.setAttribute('aSway', new THREE.Float32BufferAttribute(sway, 1));
    geo.paint(g, i % 2 ? 0xfff1d4 : 0xf4e2bd);
    if (i === 0 || i === P - 1) geo.paint(g, 0xd9b08a);
    parts.push({ geo: g, mat: mat.cloth });
  }
  // a crest: an indigo ring with three dots
  const crest = (cu, cv, r, inner) => {
    const b = new geo.Builder(), sway = [], rows = [];
    for (let j = 0; j <= 36; j++) {
      const a = (j / 36) * TAU, row = [];
      for (const rr of [r, inner]) {
        const u = cu + (Math.cos(a) * rr) / W, v = cv - (Math.sin(a) * rr) / (top - bottom), p = at(u, v);
        row.push([p[0], p[1], p[2] + 0.035, 0, 0]); sway.push(0.16 * Math.sin(Math.PI * u) * Math.sin(Math.PI * v));
      }
      rows.push(row);
    }
    b.grid(rows);
    const g = b.build();
    g.setAttribute('aSway', new THREE.Float32BufferAttribute(sway, 1));
    parts.push({ geo: geo.paint(g, 0x27305c), mat: mat.cloth });
  };
  crest(0.5, 0.42, 1.0, 0.78);
  for (let i = 0; i < 3; i++) { const a = (i / 3) * TAU + Math.PI / 2; crest(0.5 + (Math.cos(a) * 0.38) / W, 0.42 - (Math.sin(a) * 0.38) / (top - bottom), 0.27, 0.001); }
  // yards and rigging
  for (const v of [0, 1]) add(geo.tube(Array.from({ length: 13 }, (_, i) => at(i / 12, v)), 0.055, 0.055, 6), 0xd8c27c, mat.woodLight);
  const rope = (a, b) => add(geo.tube([a, b], 0.012, 0.012, 4), 0x9a8260, mat.woodDark);
  const peak = [0, H + 0.08, MZ];
  for (const u of [0, 1]) { rope(peak, at(u, 0)); rope(at(u, 1), [(u - 0.5) * 1.6, 0.55, -1.6]); rope(at(u, 0), [(u - 0.5) * 1.5, 0.55, -0.9]); }
  rope(peak, [0, 1.0, 4.45]); rope(peak, [0, 0.75, -4.4]);
  parts.push(...hangingLantern(kit, 0, 1.3, -4.45, { r: 0.14, h: 0.3 }));
  add(geo.place(geo.cylinder(0.025, 0.03, 0.9, 6), 0, 0.45, -4.45), 0x3a2a20, mat.woodDark);
  // rudder and tiller
  add(geo.place(geo.box(0.09, 0.95, 0.5), 0, -0.5, -4.72), 0x8f7360);
  add(geo.tube([[0, 0.5, -4.7], [0.04, 0.85, -3.7]], 0.04, 0.04, 6), 0xc9a785);
  return { shape: sh, parts };
}

/** The long sculling oar. Local space: the pivot pin at the origin, blade toward -z. */
function oarParts(kit) {
  const { geo, mat } = kit;
  return [
    { geo: geo.paint(geo.tube([[0.04, 0.55, 1.05], [0, 0.04, 0], [0.02, -0.42, -1.15]], 0.032, 0.032, 6), 0xf0d8ac), mat: mat.woodLight },
    { geo: geo.paint(geo.tube([[0.02, -0.4, -1.1], [0.03, -0.72, -1.9], [0.04, -0.9, -2.35]], (k) => 0.045 + Math.sin(k * 2.6) * 0.04, 0.016, 8), 0xc8ab84), mat: mat.wood },
    { geo: geo.paint(geo.place(geo.cylinder(0.022, 0.022, 0.26, 6).rotateZ(Math.PI / 2), 0.17, 0.53, 1.02), 0xf0d8ac), mat: mat.woodLight },
  ];
}

/** Merge a kind's parts by material, folding the tinted woods and lacquers into one each. */
function merged(kit, parts) {
  const map = new Map(), fold = folder(kit);
  for (const part of parts) {
    const [folded, material] = fold(part.geo, part.mat);
    const p = { geo: folded, mat: material };
    const g = p.geo.index ? p.geo : p.geo.toNonIndexed();
    if (p.mat.name === 'cloth' && !g.attributes.aSway) g.setAttribute('aSway', new THREE.BufferAttribute(new Float32Array(g.attributes.position.count), 1));
    if (p.mat.name !== 'cloth' && g.attributes.aSway) g.deleteAttribute('aSway');
    if (!map.has(p.mat)) map.set(p.mat, []);
    map.get(p.mat).push(g);
  }
  return [...map].map(([material, list]) => {
    const g = mergeGeometries(list, false);
    if (!g) throw new Error(`boat merge failed for ${material.name}`);
    return { geo: g, mat: material };
  });
}

// ---------- wakes ----------
function wakeMesh(ctx, tex, count) {
  const SAMPLES = 40, ACROSS = 6;
  const n = count * SAMPLES * (ACROSS + 1);
  const pos = new Float32Array(n * 3), uv = new Float32Array(n * 3), foam = new Float32Array(n * 3), idx = [];
  for (let b = 0; b < count; b++) for (let k = 0; k + 1 < SAMPLES; k++) for (let a = 0; a < ACROSS; a++) {
    const i = (b * SAMPLES + k) * (ACROSS + 1) + a, j = i + ACROSS + 1;
    idx.push(i, i + 1, j + 1, i, j + 1, j);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3).setUsage(THREE.DynamicDrawUsage));
  g.setAttribute('aWake', new THREE.BufferAttribute(uv, 3).setUsage(THREE.DynamicDrawUsage));
  g.setAttribute('aFoam', new THREE.BufferAttribute(foam, 3).setUsage(THREE.DynamicDrawUsage));
  g.setIndex(idx);
  const material = new THREE.ShaderMaterial({
    uniforms: { ...THREE.UniformsUtils.clone(THREE.UniformsLib.fog), uFoam: { value: tex.foam }, uTime: ctx.uniforms.uTime },
    fog: true, depthWrite: false, side: THREE.DoubleSide, ...premultiplied,
    vertexShader: `attribute vec3 aWake, aFoam; varying vec3 vWake; varying vec3 vFoam; varying vec3 vW;
#include <fog_pars_vertex>
void main(){ vWake=aWake; vFoam=aFoam; vec4 w=modelMatrix*vec4(position,1.0); vW=w.xyz; vec4 mvPosition=viewMatrix*w; gl_Position=projectionMatrix*mvPosition;
#include <fog_vertex>
}`,
    fragmentShader: `uniform sampler2D uFoam; uniform float uTime; varying vec3 vWake; varying vec3 vFoam; varying vec3 vW;
#include <fog_pars_fragment>
void main(){
  float x=abs(vWake.x), age=vWake.y, speed=vWake.z;
  // vFoam: metres across the trail, metres along the path (so the foam stays put on the water), metres behind the stern
  float streak=texture2D(uFoam, vec2(vFoam.x*0.15, vFoam.y*0.16+uTime*0.004)).b;
  float patchy=texture2D(uFoam, vec2(vFoam.x*0.16+0.37, vFoam.y*0.11)).a;
  float fleck=texture2D(uFoam, vW.xz*2.1+uTime*vec2(0.04,-0.03)).r;
  // two thin broken lines peeling off the bow, and a short ragged churn under the stern
  float arms=smoothstep(0.075,0.012,abs(x-0.83+(patchy-0.5)*0.12))*smoothstep(-1.4,1.0,vFoam.z)*(1.0-age)*(1.0-age);
  float churn=smoothstep(0.34,0.0,x)*smoothstep(-0.5,0.5,vFoam.z)*exp(-max(vFoam.z,0.0)/3.0);
  float a=arms*smoothstep(0.46,0.74,streak*0.62+fleck*0.38)*0.36
        +churn*smoothstep(0.58,0.86,streak*0.62+fleck*0.38)*0.3;
  a*=speed*smoothstep(1.0,0.9,x);
  vec3 col=vec3(0.90,0.72,0.68);
  gl_FragColor=vec4(col*a,a*0.82);
  ${PREMULTIPLIED_FOG}
}`,
  });
  const mesh = new THREE.Mesh(g, material);
  mesh.name = 'water:wakes';
  mesh.renderOrder = 2;
  mesh.frustumCulled = false;
  return { mesh, pos, uv, foam, SAMPLES, ACROSS };
}

// ---------- the fleet ----------
export function buildBoats(ctx, tex, water) {
  const { kit, layout, root, spots } = ctx;
  const kinds = { fisher: fisherParts(kit), wasen: wasenParts(kit), yakata: yakataParts(kit), sail: sailParts(kit) };

  const boats = [];
  const boat = (kind, o) => {
    const group = new THREE.Group();
    group.name = `boat:${kind}:${boats.length}`;
    root.add(group);
    const b = { kind, group, phase: boats.length * 2.17, speed: 0, ...o };
    boats.push(b);
    return b;
  };
  const oval = (cx, cz, rx, rz, turn = 1, wob = 0.14) => loopPath(layout, Array.from({ length: 10 }, (_, i) => {
    const a = (i / 10) * TAU * turn, k = 1 + Math.sin(i * 2.7 + cx) * wob;
    return [cx + Math.cos(a) * rx * k, cz + Math.sin(a) * rz * k];
  }));

  // --- anchored fishing boats; the first is the opening-shot boat
  const hero = boat('fisher', { x: -66, z: 92, yaw: -1.92, hero: true });
  const fishers = [hero, boat('fisher', { x: -126, z: 112, yaw: 0.7 }), boat('fisher', { x: -46, z: 30, yaw: 2.5 }), boat('fisher', { x: -108, z: 27, yaw: -0.5 }), boat('fisher', { x: -38, z: 123, yaw: 3.9 })];
  // --- under way
  const yakata = boat('yakata', { path: oval(-85, 49, 31, 11, 1, 0.06), speed: 0.75, s0: 34 });
  const rowers = [
    boat('wasen', { path: oval(-94, 119, 28, 8, -1), speed: 1.05, s0: 12 }),
    boat('wasen', { path: oval(-40, 74, 9, 13, 1), speed: 0.85, s0: 20 }),
  ];
  const sails = [
    boat('sail', { path: oval(-119, 74, 12, 19, 1, 0.08), speed: 0.55, s0: 8 }),
    boat('sail', { path: oval(-93, 100, 11, 6, -1, 0.05), speed: 0.45, s0: 30 }),
  ];
  // canal punts, drifting to and fro between bridges
  const punts = [
    boat('wasen', { shuttle: [[66, 10.6], [97, 10.9]], x: 0, z: 0 }),
    boat('wasen', { shuttle: [[197, 16.2], [222, 17.0]], x: 0, z: 0 }),
    boat('wasen', { shuttle: [[152.6, 84], [155.4, 130]], x: 0, z: 0 }),
  ];
  for (const b of punts) b.level = layout.canals[0].level; // the canals stand above the lake
  // moored at the piers
  for (const [x, z, yaw] of [[-9, 66.5, Math.PI / 2 + 0.04], [-19, 61.5, -Math.PI / 2 - 0.05], [-11, 89.1, Math.PI / 2 - 0.03], [-20, 82.9, -Math.PI / 2 + 0.06], [-9, 101.6, -Math.PI / 2 - 0.02], [-14, 106.6, Math.PI / 2 + 0.07], [1.8, 75, 0.12], [2.0, 95.5, -0.16]]) boat('wasen', { x, z, yaw, moored: true });

  // --- instanced meshes per kind
  const sphere = new THREE.Sphere(new THREE.Vector3(30, 0, 70), 270);
  const instanced = (parts, count, name) => merged(kit, parts).map((p) => {
    const m = new THREE.InstancedMesh(p.geo, p.mat, count);
    m.name = `water:${name}:${p.mat.name}`;
    m.castShadow = m.receiveShadow = true;
    m.boundingSphere = sphere;
    m.userData.reflect = true;
    if (p.mat.name === 'cloth') kit.wind.apply(m);
    root.add(m);
    return m;
  });
  for (const [kind, def] of Object.entries(kinds)) {
    const list = boats.filter((b) => b.kind === kind);
    list.forEach((b, i) => { b.index = i; b.shape = def.shape; });
    def.meshes = instanced(def.parts, list.length, kind);
  }
  const sculled = [...rowers, ...punts, yakata];
  const oars = instanced(oarParts(kit), sculled.length, 'oar');

  // --- motion
  const a = [0, 0], c = [0, 0];
  /** position and heading of a moving boat at time t: writes into out {x,z,yaw,speed} */
  const pose = (b, t, out) => {
    if (b.path) {
      const s = b.s0 + b.speed * t;
      b.path.at(s, c);
      out.x = c[0]; out.z = c[1];
      b.path.at(s - 2.2, a); b.path.at(s + 2.2, c);
      out.yaw = Math.atan2(c[0] - a[0], c[1] - a[1]);
      out.speed = b.speed;
    } else if (b.shuttle) {
      const [p, q] = b.shuttle;
      const w = 0.05, ph = b.phase - 1.2;
      const k = 0.5 - 0.5 * Math.cos(t * w + ph);
      out.x = lerp(p[0], q[0], k); out.z = lerp(p[1], q[1], k);
      out.yaw = Math.atan2(q[0] - p[0], q[1] - p[1]);
      out.speed = Math.sin(t * w + ph) * 0.5 * w * Math.hypot(q[0] - p[0], q[1] - p[1]);
      if (Math.sin(ph) < 0) { out.yaw += Math.PI; out.speed = -out.speed; }
    } else {
      out.x = b.x + Math.sin(t * 0.11 + b.phase) * (b.moored ? 0.05 : 0.22);
      out.z = b.z + Math.cos(t * 0.087 + b.phase * 1.3) * (b.moored ? 0.04 : 0.22);
      out.yaw = b.yaw + Math.sin(t * 0.13 + b.phase) * (b.moored ? 0.012 : 0.05);
      out.speed = 0;
    }
    return out;
  };
  const now = { x: 0, z: 0, yaw: 0, speed: 0 };
  const oarM = new THREE.Matrix4(), local = new THREE.Matrix4(), e = new THREE.Euler();
  const place = (t) => {
    for (const b of boats) {
      pose(b, t, now);
      const g = b.group, p = b.phase, heavy = b.kind === 'yakata' ? 0.4 : 1;
      g.position.set(now.x, (b.level || 0) + (Math.sin(t * 1.35 + p) * 0.024 + Math.sin(t * 2.2 + p * 2.3) * 0.009) * heavy, now.z);
      g.rotation.set(Math.sin(t * 0.93 + p * 1.7) * 0.011 * heavy, now.yaw, Math.sin(t * 1.12 + p) * 0.022 * heavy, 'YXZ');
      g.updateMatrix();
      b.speedNow = now.speed;
      for (const m of kinds[b.kind].meshes) m.setMatrixAt(b.index, g.matrix);
    }
    for (const def of Object.values(kinds)) for (const m of def.meshes) m.instanceMatrix.needsUpdate = true;
    sculled.forEach((b, i) => {
      const sh = b.shape;
      const stroke = Math.sin(t * 2.1 + b.phase);
      e.set(stroke * 0.05, stroke * 0.2 - 0.06, Math.cos(t * 2.1 + b.phase) * 0.18, 'YXZ');
      local.makeRotationFromEuler(e).setPosition(b.kind === 'yakata' ? 0.55 : 0.2, sh.sheer(0.02) + 0.06, sh.z(0.02));
      oarM.multiplyMatrices(b.group.matrix, local);
      for (const m of oars) m.setMatrixAt(i, oarM);
    });
    for (const m of oars) m.instanceMatrix.needsUpdate = true;
  };

  // --- wakes and the waves the water shader draws behind each boat
  const moving = [yakata, ...rowers, ...sails, ...punts];
  const wake = wakeMesh(ctx, tex, moving.length);
  root.add(wake.mesh);
  water.reflection.hidden.push(wake.mesh);
  const past = { x: 0, z: 0, yaw: 0, speed: 0 };
  const DT = 0.34;
  const trail = (t) => {
    let v = 0;
    for (const b of moving) {
      const beam = b.shape.half(0.45), lead = b.shape.L * 0.3, stern = lead + b.shape.L * 0.5;
      for (let k = 0; k < wake.SAMPLES; k++) {
        const age = k / (wake.SAMPLES - 1);
        pose(b, t - k * DT, past);
        const dir = past.speed < 0 ? -1 : 1;
        const fx = Math.sin(past.yaw), fz = Math.cos(past.yaw);
        const x = past.x + fx * lead * dir, z = past.z + fz * lead * dir;
        const half = beam * 0.75 + Math.pow(k, 0.85) * 0.125 * Math.max(0.5, Math.abs(past.speed));
        const strength = Math.min(1, Math.abs(past.speed) / 0.75);
        const arc = b.path ? b.s0 + b.speed * (t - k * DT) : b.shuttle ? Math.hypot(past.x - b.shuttle[0][0], past.z - b.shuttle[0][1]) : 0;
        const behind = k * DT * Math.abs(past.speed) - stern;
        for (let j = 0; j <= wake.ACROSS; j++) {
          const u = (j / wake.ACROSS) * 2 - 1;
          wake.pos[v] = x + fz * u * half; wake.pos[v + 1] = 0.018 + (b.shuttle ? 0.31 : 0); wake.pos[v + 2] = z - fx * u * half;
          wake.uv[v] = u; wake.uv[v + 1] = age; wake.uv[v + 2] = strength;
          wake.foam[v] = u * half; wake.foam[v + 1] = arc; wake.foam[v + 2] = behind;
          v += 3;
        }
      }
    }
    wake.mesh.geometry.attributes.position.needsUpdate = true;
    wake.mesh.geometry.attributes.aWake.needsUpdate = true;
    wake.mesh.geometry.attributes.aFoam.needsUpdate = true;
    const list = [yakata, ...rowers, ...sails].slice(0, WAKES);
    list.forEach((b, i) => {
      const g = b.group;
      water.boats[i].set(g.position.x, g.position.z, g.rotation.y, Math.abs(b.speedNow));
    });
  };

  ctx.onUpdate((t) => { place(t); trail(t); });
  place(ctx.uniforms.uTime.value);
  for (const def of Object.values(kinds)) for (const m of def.meshes) m.instanceMatrix.needsUpdate = true;

  // --- places for people
  const fishSpot = (b, position, yaw, land, extra = {}) => spots.add({ type: 'fish', parent: b.group, position, yaw, pose: 'sit', land, boat: b.kind, ...extra });
  fishSpot(hero, [0, 0.41, hero.shape.z(0.68)], 0, [0.35, 0, 5.9], { hero: true });
  fishSpot(fishers[1], [0, 0.41, fishers[1].shape.z(0.68)], 0.9, [3.0, 0, 3.3]);
  fishSpot(fishers[2], [0, 0.41, fishers[2].shape.z(0.68)], -1.2, [-3.2, 0, 2.2]);
  fishSpot(fishers[3], [0, 0.36, fishers[3].shape.z(0.5)], 1.57, [3.3, 0, 0.1]);
  fishSpot(fishers[4], [0, 0.41, fishers[4].shape.z(0.68)], 0.15, [0.6, 0, 5.6]);
  for (const b of rowers) {
    spots.add({ type: 'row', parent: b.group, position: [-0.08, 0.09, b.shape.z(0.11)], yaw: 0 });
    spots.add({ type: 'sit', parent: b.group, position: [0, 0.36, b.shape.z(0.55)], yaw: Math.PI, pose: 'sit' });
  }
  for (const b of punts) {
    spots.add({ type: 'row', parent: b.group, position: [-0.08, 0.09, b.shape.z(0.11)], yaw: 0 });
    spots.add({ type: 'sit', parent: b.group, position: [0, 0.36, b.shape.z(0.72)], yaw: Math.PI, pose: 'sit' });
  }
  const F = kinds.yakata.floor;
  for (let i = 0; i < 4; i++) {
    const z = -4.6 + 1.15 + i * 2.02;
    for (const [x, dz] of [[-0.92, -0.42], [0.92, 0.42], ...(i % 2 ? [[0.92, -0.42]] : [[-0.92, 0.42]])]) spots.add({ type: 'sit', parent: yakata.group, position: [x, F + 0.07, z + dz], yaw: x > 0 ? -Math.PI / 2 : Math.PI / 2, pose: 'sit', boat: 'yakata' });
  }
  spots.add({ type: 'row', parent: yakata.group, position: [0.25, 0.46, yakata.shape.z(0.085)], yaw: 0, boat: 'yakata' });
  spots.add({ type: 'sit', parent: yakata.group, position: [-0.3, 0.46, 4.9], yaw: 0, pose: 'sit', boat: 'yakata' });
  for (const b of sails) {
    spots.add({ type: 'row', parent: b.group, position: [-0.25, 0.11, -3.3], yaw: 0, boat: 'sail' });
    fishSpot(b, [0, 0.43, b.shape.z(0.3)], 1.57, [3.8, 0, -1.8]);
  }
  return { boats, hero, fishers, yakata, moving };
}
