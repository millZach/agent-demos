// Everything that grows: leaves, vines, ferns, orchids, lilies, glass flowers, fungi, moss and dew.
import * as THREE from 'three';
import { V, col, PI2 } from '../common.js';
import { UP, random, aim, matrix, merge, blade, pipe, paint, bumpy, noise3, Swarm, smooth } from './lib.js';

const WHITE = col('#ffffff');

// ---- shapes -----------------------------------------------------------------------------------
const S = {
  heart: (u) => Math.pow(Math.max(0, Math.sin(Math.PI * (0.18 + 0.82 * u))), 0.8) * (1 - 0.1 * u),
  lance: (u) => Math.pow(Math.max(0, Math.sin(Math.PI * Math.pow(u, 0.8))), 0.75) * (1 - 0.15 * u) + 0.06 * (1 - u),
  broad: (u) => Math.pow(Math.max(0, Math.sin(Math.PI * (0.1 + 0.9 * u))), 0.62) * (1 - 0.08 * u),
  pinna: (u) => Math.pow(1 - u * u, 0.8) * smooth(-0.15, 0.12, u),
  oval: (u) => Math.pow(Math.max(0, Math.sin(Math.PI * Math.pow(u, 0.82))), 0.7),
  round: (u) => Math.pow(Math.max(0, Math.sin(Math.PI * Math.pow(u, 0.92))), 0.52),
  claw: (u) => Math.pow(Math.max(0, Math.sin(Math.PI * Math.pow(u, 1.25))), 0.7) + 0.12 * (1 - u),
};

export function leafShapes() {
  const quarter = (i) => [i * 0.25, 0, 0.25, 1];
  return {
    heart: blade({ len: 1, wid: 0.8, shape: S.heart, segU: 8, segV: 2, fold: 0.2, arch: 0.16, droop: 0.24, ruffle: 0.06, ruffles: 5, cordate: 0.2, cell: quarter(0) }),
    strap: blade({ len: 1, wid: 0.19, shape: S.lance, segU: 12, segV: 2, fold: 0.42, arch: 0.4, droop: 0.5, cell: quarter(1) }),
    lance: blade({ len: 1, wid: 0.3, shape: S.lance, segU: 9, segV: 2, fold: 0.22, arch: 0.18, droop: 0.2, cell: quarter(1) }),
    broad: blade({ len: 1, wid: 0.68, shape: S.broad, segU: 16, segV: 7, fold: 0.22, arch: 0.22, droop: 0.34, ruffle: 0.07, ruffles: 6, cordate: 0.2, cell: quarter(2) }),
    // fern pinna: the margin is cut into rounded pinnules
    pinna: blade({
      len: 1, wid: 0.3, shape: S.pinna, segU: 12, segV: 2, fold: 0.22, arch: 0.14, droop: 0.2, sweep: 0.55, cell: quarter(3),
      lobes: (u, v) => (Math.abs(v) > 0.7 ? 0.52 + 0.48 * Math.pow(Math.abs(Math.sin(u * Math.PI * 4.1)), 0.45) : 1),
    }),
    pinnaFar: blade({ len: 1, wid: 0.3, shape: S.pinna, segU: 6, segV: 2, fold: 0.22, arch: 0.14, droop: 0.2, sweep: 0.55, cell: quarter(3) }),
    // the same blades with fewer facets, for what is only ever seen across the house
    heartFar: blade({ len: 1, wid: 0.8, shape: S.heart, segU: 5, segV: 2, fold: 0.2, arch: 0.16, droop: 0.24, cordate: 0.2, cell: quarter(0) }),
    strapFar: blade({ len: 1, wid: 0.19, shape: S.lance, segU: 5, segV: 2, fold: 0.42, arch: 0.4, droop: 0.5, cell: quarter(1) }),
    broadFar: blade({ len: 1, wid: 0.68, shape: S.broad, segU: 7, segV: 4, fold: 0.22, arch: 0.22, droop: 0.34, cordate: 0.2, cell: quarter(2) }),
  };
}

// ---- orchids -------------------------------------------------------------------------------------
// the petal sheet is 4x4: column = sepal / petal / lip / column, row = species
const sheet = (part, row) => [part * 0.25 + 0.003, row * 0.25 + 0.003, 0.244, 0.244];

function toCell(geo, cell, u0 = 0, v0 = 0, u1 = 1, v1 = 1) {
  const uv = geo.attributes.uv;
  let mx = 1e-6, my = 1e-6;
  for (let i = 0; i < uv.count; i++) { mx = Math.max(mx, uv.getX(i)); my = Math.max(my, uv.getY(i)); }
  for (let i = 0; i < uv.count; i++) uv.setXY(i, cell[0] + cell[2] * (u0 + (uv.getX(i) / mx) * (u1 - u0)), cell[1] + cell[3] * (v0 + (uv.getY(i) / my) * (v1 - v0)));
  return geo;
}

/** A floral part laid out from the centre at `deg`, its face toward +z, leaning `tilt` forward. */
function spread(geo, deg, tilt, z = 0) {
  const a = (deg * Math.PI) / 180;
  const dir = V(Math.cos(a), Math.sin(a), tilt).normalize();
  return { geo, matrix: matrix(V(Math.cos(a) * 0.025, Math.sin(a) * 0.025, z), aim(dir, V(0, 0, 1)), 1) };
}

export function orchidShapes() {
  const part = (cell, o) => blade({ segU: 12, segV: 6, cell, ...o });
  const column = (row, tint) => {
    const stem = toCell(pipe([V(0, 0.01, 0), V(0, 0.015, 0.07), V(0, -0.015, 0.125), V(0, -0.05, 0.135)], (u) => 0.036 - 0.012 * u, 12, 10, { cap: true }), sheet(3, row), 0.2, 0.1, 0.8, 0.6);
    const cap = toCell(new THREE.SphereGeometry(0.03, 12, 8), sheet(3, row), 0.2, 0.92, 0.8, 0.99);
    return [{ geo: stem }, { geo: cap, matrix: matrix(V(0, -0.052, 0.14)) }, ...(tint || [])];
  };
  const callus = (row) => [-1, 1].map((s) => ({
    geo: toCell(new THREE.SphereGeometry(0.028, 10, 8), sheet(2, row), 0.3, 0.12, 0.7, 0.22),
    matrix: matrix(V(s * 0.028, -0.075, 0.07), undefined, [0.8, 1.2, 0.8]),
  }));
  const whisker = (row, from, to, mid) => [-1, 1].map((s) => ({
    geo: toCell(pipe([V(s * from[0], from[1], from[2]), V(s * mid[0], mid[1], mid[2]), V(s * to[0], to[1], to[2])], (u) => 0.007 * (1 - u * 0.7), 10, 4), sheet(2, row), 0.4, 0.8, 0.6, 0.95),
  }));

  const moth = merge([
    spread(part(sheet(0, 0), { len: 0.52, wid: 0.3, shape: S.oval, cup: 0.22, arch: -0.04 }), 90, -0.12, -0.012),
    spread(part(sheet(0, 0), { len: 0.5, wid: 0.28, shape: S.oval, cup: 0.18, arch: -0.05, droop: -0.05 }), 233, -0.1, -0.03),
    spread(part(sheet(0, 0), { len: 0.5, wid: 0.28, shape: S.oval, cup: 0.18, arch: -0.05, droop: -0.05 }), 307, -0.1, -0.024),
    spread(part(sheet(1, 0), { len: 0.54, wid: 0.54, shape: S.round, cup: 0.1, arch: 0.06, droop: 0.04, ruffle: 0.045, ruffles: 4, segU: 14, segV: 9 }), 166, 0.05, 0.004),
    spread(part(sheet(1, 0), { len: 0.54, wid: 0.54, shape: S.round, cup: 0.1, arch: 0.06, droop: 0.04, ruffle: 0.045, ruffles: 4, segU: 14, segV: 9, phase: 1.3 }), 14, 0.05, 0.012),
    spread(part(sheet(2, 0), { len: 0.34, wid: 0.32, shape: (u) => (u < 0.5 ? 0.35 + 0.65 * Math.sin(Math.PI * u * 2) : 0.2 + 0.5 * Math.sin(Math.PI * (u - 0.5) * 1.8)), curlSide: (u) => 2.3 * (1 - smooth(0.3, 0.6, u)) + 0.3, arch: 0.18, droop: 0.24, segU: 16, segV: 8 }), 270, 0.75, 0.02),
    ...column(0),
    ...callus(0),
    ...whisker(0, [0.012, -0.285, 0.17], [0.11, -0.33, 0.25], [0.06, -0.34, 0.17]),
  ]);

  const cattleya = merge([
    spread(part(sheet(0, 1), { len: 0.58, wid: 0.2, shape: S.lance, fold: 0.18, arch: 0.08, droop: 0.12 }), 90, -0.1, -0.015),
    spread(part(sheet(0, 1), { len: 0.55, wid: 0.19, shape: S.lance, fold: 0.18, arch: 0.08, droop: 0.12 }), 222, -0.1, -0.028),
    spread(part(sheet(0, 1), { len: 0.55, wid: 0.19, shape: S.lance, fold: 0.18, arch: 0.08, droop: 0.12 }), 318, -0.1, -0.022),
    spread(part(sheet(1, 1), { len: 0.56, wid: 0.46, shape: S.claw, ruffle: 0.2, ruffles: 7, arch: 0.1, droop: 0.12, segU: 18, segV: 9 }), 158, 0.1, 0.006),
    spread(part(sheet(1, 1), { len: 0.56, wid: 0.46, shape: S.claw, ruffle: 0.2, ruffles: 7, arch: 0.1, droop: 0.12, segU: 18, segV: 9, phase: 1.1 }), 22, 0.1, 0.014),
    spread(part(sheet(2, 1), { len: 0.5, wid: 0.54, shape: (u) => 0.42 + 0.58 * smooth(0.35, 0.72, u) * (1 - smooth(0.84, 1.02, u) * 0.75), curlSide: (u) => 2.7 * (1 - smooth(0.35, 0.8, u)) + 0.5, ruffle: 0.26, ruffles: 13, arch: 0.16, droop: 0.3, segU: 20, segV: 12 }), 270, 0.85, 0.02),
    ...column(1),
  ]);

  const ghost = merge([
    spread(part(sheet(0, 2), { len: 0.52, wid: 0.15, shape: S.lance, fold: 0.2, arch: 0.1, droop: 0.2 }), 90, -0.05, -0.01),
    spread(part(sheet(0, 2), { len: 0.55, wid: 0.15, shape: S.lance, fold: 0.2, arch: 0.1, droop: 0.2 }), 215, -0.1, -0.02),
    spread(part(sheet(0, 2), { len: 0.55, wid: 0.15, shape: S.lance, fold: 0.2, arch: 0.1, droop: 0.2 }), 325, -0.1, -0.02),
    spread(part(sheet(1, 2), { len: 0.5, wid: 0.13, shape: S.lance, fold: 0.15, arch: 0.14, droop: 0.2 }), 160, 0.06, 0),
    spread(part(sheet(1, 2), { len: 0.5, wid: 0.13, shape: S.lance, fold: 0.15, arch: 0.14, droop: 0.2 }), 20, 0.06, 0),
    spread(part(sheet(2, 2), { len: 0.36, wid: 0.42, shape: (u) => 0.28 + 0.72 * smooth(0.25, 0.6, u) * (1 - smooth(0.75, 1.0, u)), curlSide: (u) => 1.6 * (1 - smooth(0.3, 0.7, u)), arch: 0.12, droop: 0.2, ruffle: 0.06, segU: 14, segV: 8 }), 270, 0.55, 0.02),
    ...column(2),
    ...callus(2),
    ...whisker(2, [0.07, -0.31, 0.15], [0.11, -0.86, 0.14], [0.28, -0.52, 0.2]),
  ]);

  // a closed bud
  const bud = merge([0, 120, 240].map((a) => ({
    geo: blade({ len: 1, wid: 0.9, shape: (u) => Math.sin(Math.PI * Math.min(1, u * 0.93 + 0.07)), curlSide: 2.4, arch: 0.3, droop: 0.3, segU: 9, segV: 5, cell: sheet(3, 3) }),
    matrix: matrix(V(0, 0, 0), aim(V(0, 0, 1)).multiply(new THREE.Quaternion().setFromAxisAngle(V(0, 0, 1), (a * Math.PI) / 180))),
  })));

  // water lily: three whorls, the inner ones standing more upright, and a boss of stamens
  const lilyParts = [];
  const petalGeo = blade({ len: 1, wid: 0.34, shape: S.oval, fold: 0.32, cup: 0.25, arch: 0.2, droop: -0.1, segU: 8, segV: 4, cell: sheet(0, 3) });
  for (const [n, lift, len, off] of [[13, 0.18, 1.0, 0], [10, 0.55, 0.86, 0.3], [8, 1.1, 0.66, 0.1]]) {
    for (let i = 0; i < n; i++) {
      const a = (i / n) * PI2 + off;
      const dir = V(Math.cos(a) * Math.cos(lift), Math.sin(lift), Math.sin(a) * Math.cos(lift));
      lilyParts.push({ geo: petalGeo, matrix: matrix(V(0, 0.02, 0), aim(dir, UP), len) });
    }
  }
  for (let i = 0; i < 26; i++) {
    const a = i * 2.39996, r = 0.05 + (i % 5) * 0.028;
    lilyParts.push({ geo: toCell(pipe([V(0, 0.05, 0), V(Math.cos(a) * r, 0.22, Math.sin(a) * r), V(Math.cos(a) * r * 1.5, 0.3, Math.sin(a) * r * 1.5)], (u) => 0.009 + 0.012 * smooth(0.65, 0.9, u), 8, 4, { cap: true }), sheet(3, 0), 0.2, 0.85, 0.8, 0.98) });
  }
  return { moth, cattleya, ghost, bud, lily: merge(lilyParts) };
}

// ---- glass crystal flowers -----------------------------------------------------------------------
export function crystalShapes() {
  const parts = [];
  // a rounded spoon of cut glass with a small point: three whorls close into a cup
  const outline = (u) => Math.pow(Math.sin(Math.PI * (0.07 + 0.93 * Math.pow(u, 0.9))), 0.62) * (1 - 0.35 * Math.pow(u, 6));
  const petal = (len, wid, segU, rest) => {
    const geo = blade({ len, wid, shape: outline, segU, segV: 4, ...rest });
    paint(geo, (p, tx, ty, i) => {
      const t = Math.min(1, Math.max(0, p.z / len));
      // facets alternate bright and clear across the width, like a fluted cut
      return col('#ffffff', 0.1 + Math.pow(1 - t, 3) * 1.1 + [0.34, 0.02, 0.2, 0.02, 0.34][i % 5] + smooth(0.65, 1, t) * 0.25);
    });
    const at = geo.attributes.position;
    const ribs = [[0, 0.0062], [2, 0.0036], [4, 0.0062]].map(([side, r]) => {
      const pts = Array.from({ length: segU + 1 }, (_, k) => new THREE.Vector3().fromBufferAttribute(at, k * 5 + side));
      return paint(pipe(pts, (u) => r * (1 - u * 0.35), segU * 2, 3), (p) => col('#ffffff', (side === 2 ? 0.35 : 0.6) + smooth(0.55, 1, p.z / len) * 0.8));
    });
    return [geo, ...ribs];
  };
  const whorls = [
    [petal(1, 0.5, 6, { fold: 0.28, cup: 0.5, arch: 0.12, droop: -0.04 }), 7, 0.22, 0],
    [petal(0.84, 0.42, 5, { fold: 0.3, cup: 0.55, arch: 0.05, droop: -0.1 }), 6, 0.68, 0.45],
    [petal(0.62, 0.3, 4, { fold: 0.34, cup: 0.6, arch: 0, droop: -0.12 }), 5, 1.08, 0.2],
  ];
  for (const [geos, n, lift, off] of whorls) {
    for (let i = 0; i < n; i++) {
      const a = (i / n) * PI2 + off;
      const m = matrix(V(0, 0, 0), aim(V(Math.cos(a) * Math.cos(lift), Math.sin(a) * Math.cos(lift), Math.sin(lift)), V(0, 0, 1)), 1);
      for (const geo of geos) parts.push({ geo, matrix: m });
    }
  }
  const shell = merge(parts);
  const stamens = [];
  for (let i = 0; i < 9; i++) {
    const a = i * 2.39996, r = 0.05 + 0.02 * (i % 3), tip = V(Math.cos(a) * r * 2.2, Math.sin(a) * r * 2.2, 0.38 + 0.05 * (i % 4));
    stamens.push({ geo: pipe([V(0, 0, 0), V(Math.cos(a) * r, Math.sin(a) * r, 0.2), tip], 0.008, 8, 5) });
    stamens.push({ geo: new THREE.IcosahedronGeometry(0.028, 0), matrix: matrix(tip) });
  }
  return { shell, stamens: merge(stamens) };
}

// ---- fungi and moss --------------------------------------------------------------------------------
export function mushroomShape() {
  const profile = [[0, 0.17], [0.11, 0.138], [0.172, 0.056], [0.186, 0.012], [0.1, 0.045], [0, 0.062]];
  const cap = new THREE.LatheGeometry(profile.map(([r, y]) => new THREE.Vector2(r, y)).reverse(), 12);
  paint(cap, (p) => {
    const r = Math.hypot(p.x, p.z), under = p.y < 0.02 + (0.19 - r) * 0.28;
    const rib = 0.75 + 0.25 * Math.sin(Math.atan2(p.z, p.x) * 30);
    return under ? col('#ffffff', 0.9 * rib) : col('#ffffff', (0.22 + 0.5 * smooth(0.09, 0.19, r)) * rib);
  });
  const parts = [{ geo: cap, matrix: matrix(V(0, 0.5, 0)) }];
  // gills: thin blades hanging under the cap
  const gill = new THREE.BufferGeometry();
  gill.setAttribute('position', new THREE.Float32BufferAttribute([0.03, 0.062, 0, 0.176, 0.006, 0, 0.1, 0.012, 0, 0.03, 0.028, 0], 3));
  gill.setAttribute('normal', new THREE.Float32BufferAttribute([0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1], 3));
  gill.setAttribute('uv', new THREE.Float32BufferAttribute([0, 0, 1, 0, 0.5, 1, 0, 1], 2));
  gill.setIndex([0, 2, 1, 0, 3, 2, 0, 1, 2, 0, 2, 3]);
  paint(gill, () => col('#ffffff', 1.25));
  for (let i = 0; i < 11; i++) parts.push({ geo: gill, matrix: matrix(V(0, 0.5, 0), new THREE.Quaternion().setFromAxisAngle(UP, (i / 11) * PI2)) });
  const stem = pipe([V(0, 0, 0), V(0.03, 0.18, 0.01), V(0.01, 0.38, 0), V(0, 0.57, 0)], (u) => 0.026 - 0.01 * u + 0.016 * Math.max(0, 0.12 - u) * 8, 5, 5);
  paint(stem, (p) => col('#ffffff', 0.18 + 0.35 * smooth(0.25, 0.6, p.y)));
  parts.push({ geo: stem });
  return merge(parts);
}

export function mossShape(seed) {
  const r = random(seed);
  const pos = [], nor = [], uv = [], color = [], idx = [];
  for (let i = 0; i < 8; i++) {
    const a = (i / 8) * PI2 + r(-0.4, 0.4), lean = r(0, 0.95), h = r(0.55, 1.0);
    const bx = Math.cos(a) * r(0, 0.55), bz = Math.sin(a) * r(0, 0.55);
    const dx = Math.cos(a) * Math.sin(lean), dz = Math.sin(a) * Math.sin(lean), dy = Math.cos(lean);
    const w = r(0.18, 0.27), sx = -Math.sin(a) * w, sz = Math.cos(a) * w;
    const o = pos.length / 3;
    const mid = [bx + dx * h * 0.55, dy * h * 0.62, bz + dz * h * 0.55];
    pos.push(bx - sx * 0.6, 0, bz - sz * 0.6, bx + sx * 0.6, 0, bz + sz * 0.6, mid[0] - sx, mid[1], mid[2] - sz, mid[0] + sx, mid[1], mid[2] + sz, bx + dx * h * 1.15, dy * h, bz + dz * h * 1.15);
    for (let k = 0; k < 5; k++) nor.push(dx * 0.5, 0.85, dz * 0.5);
    uv.push(0, 0, 1, 0, 0, 0.5, 1, 0.5, 0.5, 1);
    color.push(0.25, 0.25, 0.25, 0.25, 0.25, 0.25, 0.75, 0.75, 0.75, 0.75, 0.75, 0.75, 1.5, 1.5, 1.2);
    idx.push(o, o + 1, o + 3, o, o + 3, o + 2, o + 2, o + 3, o + 4);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setAttribute('color', new THREE.Float32BufferAttribute(color, 3));
  g.setIndex(idx);
  return g;
}

/** A lumpy cushion of moss, unit radius. */
export function cushionShape(seed) {
  const g = new THREE.SphereGeometry(1, 20, 10, 0, PI2, 0, Math.PI * 0.56);
  bumpy(g, (p) => (noise3(p.x * 3.1 + seed, p.y * 3.1, p.z * 3.1) - 0.5) * 0.34 + (noise3(p.x * 9 + seed, p.y * 9, p.z * 9) - 0.5) * 0.14);
  paint(g, (p) => {
    const n = noise3(p.x * 6 + seed, p.y * 6, p.z * 6), m = noise3(p.x * 2.2, p.y * 2.2 + seed, p.z * 2.2);
    return col('#16400c').lerp(col('#6c8a14'), smooth(0.45, 0.85, m)).multiplyScalar(0.45 + n * 0.9);
  });
  return g;
}

// ---- the garden ----------------------------------------------------------------------------------
/** Collects everything planted, then draws each kind once. */
export class Garden {
  constructor(M, batch) {
    this.M = M;
    this.batch = batch;
    this.R = random(2024);
    this.leaves = leafShapes();
    this.orchids = orchidShapes();
    const crystal = crystalShapes();
    this.mushroomGeo = mushroomShape();
    this.cushionGeo = [cushionShape(1), cushionShape(5), cushionShape(9)];
    const sw = (geo, mat, o) => new Swarm(geo, mat, o);
    const l = this.leaves;
    const far = { receive: false };
    this.sw = {
      heart: sw(l.heart, M.leaf, { cast: true }),
      heartKey: sw(l.heart, M.leaf, far),
      strap: sw(l.strap, M.leaf, { cast: true }),
      lance: sw(l.lance, M.leaf),
      broad: sw(l.broad, M.leaf, { cast: true }),
      pinna: sw(l.pinna, M.leaf, { cast: true }),
      pinnaGlow: sw(l.pinna, M.leafGlow),
      heartFar: sw(l.heartFar, M.leafFar, far),
      strapFar: sw(l.strapFar, M.leafFar, far),
      broadFar: sw(l.broadFar, M.leafFar, far),
      pinnaFar: sw(l.pinnaFar, M.leafFar, far),
      moth: sw(this.orchids.moth, M.petal, { cast: true }),
      cattleya: sw(this.orchids.cattleya, M.petal, { cast: true }),
      ghost: sw(this.orchids.ghost, M.petal),
      bud: sw(this.orchids.bud, M.petal),
      lily: sw(this.orchids.lily, M.petal),
      crystal: sw(crystal.shell, M.crystal),
      stamens: sw(crystal.stamens, M.stamen),
      mushroom: sw(this.mushroomGeo, M.mushroom, far),
      moss: sw(mossShape(3), M.moss, far),
      dew: sw(new THREE.SphereGeometry(1, 6, 4), M.dew, far),
    };
    // what grows across the house is drawn after what stands in front of it
    for (const k of ['heartFar', 'strapFar', 'broadFar', 'pinnaFar']) this.sw[k].order = 1;
  }

  /** One leaf from `p` pointing along `dir`, its face turned toward `face`. */
  leaf(type, p, dir, size, color, { face = V(0, 0.8, 0.6), roll = 0, wide = 1 } = {}) {
    const q = aim(dir, face, roll);
    this.sw[type].add(p.clone(), q, [size * wide, size, size], color || this.green());
    return q;
  }

  green(far = false) {
    const R = this.R;
    const c = col(R.pick(['#ffffff', '#d6f0cc', '#b8e2c4', '#f0f4b8', '#a8d8d0', '#e0ffe0']), R(0.55, 1.15));
    if (far) c.multiplyScalar(0.65);
    return c;
  }

  /** Beads of water sitting on a leaf already placed. */
  dewOn(type, p, q, size, n, r = 0.016) {
    const R = this.R, geo = this.sw[type].geo, P = geo.attributes.position, N = geo.attributes.normal;
    const v = new THREE.Vector3(), nn = new THREE.Vector3();
    for (let i = 0; i < n; i++) {
      const k = R.int(P.count);
      v.fromBufferAttribute(P, k);
      nn.fromBufferAttribute(N, k);
      if (nn.y < 0) nn.negate();
      const s = r * R(0.45, 1.3);
      v.multiplyScalar(size).addScaledVector(nn, s * 0.45).applyQuaternion(q).add(p);
      this.drop(v, s, nn.applyQuaternion(q));
    }
  }

  drop(p, s, normal = UP) {
    this.sw.dew.add(p.clone(), aim(normal, V(0, 0, 1)), [s, s, s * 0.72]);
  }

  /** A stem with leaves along it and curling tendrils. */
  vine(points, r0, { type = 'heart', every = 0.22, size = 0.3, glow = true, tendrils = 2, taper = 0.7, dew = 0, face = V(0, 0.7, 0.7), segs, color, outward, up = 0.5, mat } = {}) {
    const R = this.R;
    const curve = points instanceof THREE.Curve ? points : new THREE.CatmullRomCurve3(points);
    const len = curve.getLength();
    const n = segs || Math.max(10, Math.min(200, Math.round(len * 10)));
    this.batch.add(mat || (glow ? this.M.vineGlow : this.M.vine), pipe(curve, (u) => r0 * (1 - u * taper), n, r0 > 0.05 ? 8 : 5, { vScale: 1.1 }), { cast: r0 > 0.04 });
    if (every) {
      let side = 1;
      for (let d = every * R(0.2, 0.9); d < len; d += every * R(0.55, 1.45)) {
        const u = Math.min(0.999, d / len);
        const p = curve.getPointAt(u), t = curve.getTangentAt(u);
        side = -side;
        const across = outward ? outward(p, side) : new THREE.Vector3().crossVectors(t, face).normalize().multiplyScalar(side);
        const dir = across.addScaledVector(t, R(0.1, 0.7)).add(V(R(-0.3, 0.3), R(-0.2, up), R(-0.2, 0.35)));
        dir.normalize();
        const s = size * R(0.55, 1.3) * (1 - u * 0.35);
        const base = p.clone().addScaledVector(dir, s * 0.2);
        this.batch.add(this.M.vine, pipe([p, p.clone().lerp(base, 0.5).add(V(0, s * 0.06, 0)), base], r0 * 0.28 * (1 - u * 0.5) + 0.003, 5, 4), { cast: false });
        const q = this.leaf(type, base, dir, s, color ? color() : undefined, { face: V(face.x + R(-0.4, 0.4), face.y + R(-0.3, 0.3), face.z + R(-0.3, 0.3)) });
        if (dew && R.chance(dew)) this.dewOn(type, base, q, s, 2 + R.int(4), Math.min(0.022, s * 0.05));
      }
    }
    for (let k = 0; k < tendrils; k++) {
      const u = R(0.25, 1), p = curve.getPointAt(u), t = curve.getTangentAt(u);
      const dir = outward
        ? outward(p, k % 2 ? 1 : -1).clone().normalize().add(V(0, 0, R(0.1, 0.7))).normalize()
        : new THREE.Vector3().crossVectors(t, V(R(-1, 1), R(-1, 1), R(-1, 1))).normalize().add(V(0, R(-0.2, 0.5), 0.15)).normalize();
      this.tendril(p, dir, R(0.22, 0.55) * Math.min(1.6, size * 2.4), R(0.05, 0.11), R(2.2, 4.2), glow);
    }
    return curve;
  }

  tendril(p, dir, len, radius, turns, glow = true) {
    const a = new THREE.Vector3().crossVectors(dir, V(0.3, 0.2, 1)).normalize(), b = new THREE.Vector3().crossVectors(dir, a);
    const pts = [];
    const steps = Math.round(turns * 9);
    for (let i = 0; i <= steps; i++) {
      const u = i / steps, ang = u * u * turns * PI2 * 1.15, r = radius * smooth(0.05, 0.4, u) * (1 - u * 0.65);
      pts.push(p.clone().addScaledVector(dir, len * (1 - Math.pow(1 - u, 1.7)) * 0.85).addScaledVector(a, Math.cos(ang) * r - radius * smooth(0.05, 0.4, u) * (1 - u * 0.65)).addScaledVector(b, Math.sin(ang) * r));
    }
    this.batch.add(glow ? this.M.vineGlow : this.M.vine, pipe(pts, (u) => 0.011 * (1 - u * 0.75), steps * 2, 4, { vScale: 1.4 }), { cast: false });
  }

  /** A fern frond along a bezier: a tapering rachis carrying paired pinnae. */
  frond(a, b, c, { size = 1, pairs = 30, glow = 0, litFrom = 0.68, taper = 0.6, far = false, droopy = 0.28, color, up = UP, curlTip = true } = {}) {
    const R = this.R;
    const curve = new THREE.QuadraticBezierCurve3(a, b, c);
    const r = size * 0.045;
    this.batch.add(far ? this.M.stemFar : this.M.stem, pipe(curve, (u) => r * (1 - u * 0.88) + 0.004, 40, 6), { cast: !far, receive: !far });
    for (let i = 0; i < pairs; i++) {
      const u = 0.07 + (i / pairs) * 0.91;
      const p = curve.getPoint(u), t = curve.getTangent(u).normalize();
      const n = up.clone().addScaledVector(t, -up.dot(t));
      if (n.lengthSq() < 0.05) n.set(0, 0, 1).addScaledVector(t, -t.z);
      n.normalize();
      const side = new THREE.Vector3().crossVectors(t, n).normalize();
      const env = Math.pow(Math.sin(Math.PI * Math.min(0.97, u * 0.8 + 0.14)), 0.8) * (1 - smooth(0.8, 1.02, u) * taper);
      for (const s of [-1, 1]) {
        const dir = side.clone().multiplyScalar(s).addScaledVector(t, 0.42 + u * 0.35).addScaledVector(n, -droopy * R(0.4, 1.4) + 0.1).add(V(0, -droopy * 0.3, 0));
        const len = size * env * R(0.86, 1.12);
        const lit = glow && (u > litFrom ? R.chance(glow) : R.chance(glow * 0.15));
        const type = far ? 'pinnaFar' : lit ? 'pinnaGlow' : 'pinna';
        const tone = color ? color() : this.green(far);
        this.sw[type].add(p.clone(), aim(dir, n, s * R(0, 0.25)), len, tone);
      }
    }
    if (curlTip && !far) this.tendril(c.clone(), curve.getTangent(1).normalize(), size * 0.2, size * 0.1, 1.7, glow > 0);
    return curve;
  }

  /** An unrolling crozier. */
  fiddlehead(p, height, lean, turn) {
    const pts = [];
    const side = V(Math.cos(turn), 0, Math.sin(turn));
    for (let i = 0; i <= 12; i++) { const u = i / 12; pts.push(p.clone().addScaledVector(UP, height * u).addScaledVector(side, lean * u * u)); }
    const top = pts[pts.length - 1];
    const rad = height * 0.2;
    const c = top.clone().addScaledVector(side, rad);
    for (let i = 1; i <= 30; i++) {
      const u = i / 30, a = Math.PI - u * Math.PI * 3.2, r = rad * (1 - u * 0.78);
      pts.push(c.clone().addScaledVector(side, Math.cos(a) * r).addScaledVector(UP, Math.sin(a) * r));
    }
    this.batch.add(this.M.stem, pipe(pts, (u) => height * 0.04 * (1 - u * 0.6) + 0.006, 70, 7), { cast: false });
    const R = this.R;
    for (let i = 4; i < pts.length - 4; i += 2) {
      const d = pts[i].clone().sub(pts[i - 1]).normalize();
      const n = V(-d.y, d.x, 0).normalize();
      for (const s of [-1, 1]) this.sw.moss.add(pts[i].clone().addScaledVector(n, height * 0.02), aim(V(R(-1, 1), R(-1, 1), s), n), height * 0.035, col('#c08a3a', R(0.5, 1)));
    }
  }

  orchid(type, p, face, size, color = WHITE, roll = 0) {
    const R = this.R;
    const f = face.clone().add(V(R(-0.16, 0.16), R(-0.14, 0.14), R(-0.1, 0.16))).normalize();
    this.sw[type].add(p.clone(), aim(f, UP, roll + R(-0.22, 0.22)), size, color);
  }

  /** A flower spike: an arching stem with blooms facing out along it and buds at the tip. */
  spike(type, points, { size = 0.5, blooms = 5, buds = 4, face = V(0, 0.1, 1), r = 0.028, color, dew = true } = {}) {
    const R = this.R;
    const curve = new THREE.CatmullRomCurve3(points);
    this.batch.add(this.M.stem, pipe(curve, (u) => r * (1 - u * 0.6), 60, 7), { cast: true });
    for (let i = 0; i < blooms; i++) {
      const u = 0.36 + (i / Math.max(1, blooms - 0.4)) * 0.5;
      const p = curve.getPointAt(Math.min(0.9, u));
      const s = size * (1 - i * 0.055) * R(0.9, 1.1);
      const out = face.clone().normalize();
      const at = p.clone().addScaledVector(out, s * 0.22).add(V((i % 2 ? 1 : -1) * s * 0.3, -s * 0.12 + R(-0.05, 0.05), 0));
      this.batch.add(this.M.stem, pipe([p, p.clone().lerp(at, 0.5).add(V(0, s * 0.12, 0)), at.clone().addScaledVector(out, -s * 0.04)], r * 0.4, 8, 5), { cast: false });
      this.orchid(type, at, out, s, color ? color() : WHITE);
      if (dew && R.chance(0.7)) {
        for (let k = 0; k < 3; k++) this.drop(at.clone().add(V(R(-0.26, 0.26) * s, R(-0.2, 0.26) * s, s * R(0.03, 0.08))), s * R(0.012, 0.026), V(0, 0.2, 1));
      }
    }
    for (let i = 0; i < buds; i++) {
      const u = 0.86 + (i / buds) * 0.14;
      const p = curve.getPointAt(Math.min(1, u)), t = curve.getTangentAt(Math.min(1, u));
      const d = i === buds - 1 ? t : V((i % 2 ? 1 : -1) * 0.7, 0.5, 0.4).add(t);
      const s = size * 0.2 * (1 - i / (buds + 1.5));
      this.sw.bud.add(p.clone(), aim(d), [s, s, s * 1.25], col('#ffffff'));
    }
    return curve;
  }

  crystal(p, face, size, color) {
    const R = this.R;
    const q = aim(face, UP, R(0, 6.28));
    this.sw.crystal.add(p.clone(), q, size, color);
    this.sw.stamens.add(p.clone(), q, size, color);
  }

  mushrooms(center, n, spread, size, hue = '#37ffc0', { lean = 0.35, ground } = {}) {
    const R = this.R;
    for (let i = 0; i < n; i++) {
      const a = R(0, PI2), d = spread * Math.sqrt(R());
      const p = V(center.x + Math.cos(a) * d, center.y, center.z + Math.sin(a) * d);
      if (ground) p.y = ground(p.x, p.z);
      const s = size * R(0.45, 1.25) * (1 - (d / (spread + 0.001)) * 0.35);
      const dir = V(Math.cos(a) * lean * R(0.2, 1), 1, Math.sin(a) * lean * R(0.2, 1)).normalize();
      const q = new THREE.Quaternion().setFromUnitVectors(UP, dir);
      this.sw.mushroom.add(p, q, [s * R(0.85, 1.2), s, s * R(0.85, 1.2)], col(hue, R(0.5, 1.2)));
    }
  }

  tuft(p, size, color, normal = UP) {
    const q = new THREE.Quaternion().setFromUnitVectors(UP, normal).multiply(new THREE.Quaternion().setFromAxisAngle(UP, this.R(0, 6.28)));
    this.sw.moss.add(p.clone(), q, size, color || this.mossTone());
  }

  mossTone() {
    const R = this.R;
    return col(R.pick(['#2f6a14', '#47861a', '#6c9416', '#1d5018', '#92a224', '#2a7a38']), R(0.65, 1.3));
  }

  /** A cushion of moss with tufts bristling over it. */
  cushion(p, r, h, tufts = 40) {
    const R = this.R;
    this.batch.add(this.M.cushion, this.cushionGeo[R.int(3)], { m: matrix(p, new THREE.Quaternion().setFromAxisAngle(UP, R(0, 6.28)), [r, h, r * R(0.75, 1.15)]), cast: false });
    for (let i = 0; i < tufts; i++) {
      const a = R(0, PI2), d = Math.sqrt(R()) * 1.04;
      const y = Math.sqrt(Math.max(0.03, 1 - d * d * 0.92));
      const n = V(Math.cos(a) * d / r, y / h, Math.sin(a) * d / r).normalize().lerp(UP, 0.35).normalize();
      this.tuft(V(p.x + Math.cos(a) * d * r * 0.95, p.y + y * h * 0.9, p.z + Math.sin(a) * d * r * 0.85), R(0.045, 0.095) * Math.min(1.3, Math.max(0.55, r * 2.2)), null, n);
    }
  }

  build(scene) {
    for (const s of Object.values(this.sw)) {
      const m = s.build(scene);
      if (!m) continue;
      if (s.order) m.renderOrder = s.order;
      if (s === this.sw.crystal || s === this.sw.dew) m.renderOrder = s === this.sw.dew ? 3 : 2;
    }
  }
}
