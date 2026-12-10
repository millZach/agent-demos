// The glasshouse around the bench: wrought iron and rain-beaded glass, paving, staging, plants in
// every corner, a lily pond, hanging baskets, lanterns, and the wet garden outside.
import * as THREE from 'three';
import { V, col, mesh, roundedBox, additive, clock, DUR, PI2 } from '../common.js';
import { DESK } from '../layout.js';
import { lathe, planarUV } from '../kit.js';
import { UP, random, aim, euler, matrix, blade, pipe, paint, bumpy, noise3, grid, scroll, lerp, Swarm, Batch } from './lib.js';
import { pot } from './desk.js';

const FLOOR = DESK.floor;
const WALL = -9;
const EAVES = 10;
const SILL = -3.6;
const WHITE = col('#ffffff');

const box = (w, h, d, r = 0.03, n = 1) => roundedBox(w, h, d, r, n);

// ---- iron and glass --------------------------------------------------------------------------------
function architecture(scene, M, G) {
  const B = G.batch;
  const R = random(3);
  const iron = (pts, r, segs = 40, radial = 6, color) => B.add(M.iron, pipe(pts, r, segs, radial, { vScale: 0.45 }), { color, cast: false });
  const bar = (w, h, d, x, y, z, color) => B.add(M.iron, planarUV(box(w, h, d), 0.3, 0.3), { p: [x, y, z], color, cast: false });

  // brick dwarf wall under the glass, capped in stone
  B.add(M.brick, planarUV(roundedBox(80, SILL - FLOOR, 0.7, 0.05, 1), 0.125, 0.125), { p: [0, (SILL + FLOOR) / 2, WALL - 0.1], color: col('#b8a8a0') });
  for (let x = -38; x <= 38; x += 3.3) B.add(M.rock, planarUV(roundedBox(3.26, 0.34, 1.1, 0.09, 2), 0.3, 0.5, R(0, 1), 0), { p: [x, SILL + 0.1, WALL], color: col('#c8d0c8', R(0.8, 1.2)), cast: false });

  // glazing bars
  for (let x = -35.2; x <= 35.3; x += 2.2) bar(0.09, EAVES - SILL, 0.14, x, (EAVES + SILL) / 2, WALL);
  for (const y of [SILL + 0.35, 1.2, 6.0]) bar(72, 0.09, 0.12, 0, y, WALL + 0.01);
  // eaves beam with a pierced frieze of rings
  bar(72, 0.24, 0.34, 0, EAVES, WALL + 0.06);
  bar(72, 0.12, 0.24, 0, EAVES - 0.85, WALL + 0.06);
  const ring = new THREE.TorusGeometry(0.33, 0.045, 4, 16);
  for (let x = -34; x <= 34; x += 0.74) B.add(M.iron, ring, { p: [x, EAVES - 0.46, WALL + 0.1], cast: false });

  // fluted columns with moulded bases and leafy capitals
  const shaft = lathe([[0, 0], [0.4, 0], [0.4, 0.1], [0.34, 0.24], [0.27, 0.34], [0.23, 0.9], [0.2, 8.4], [0.19, 17.0], [0.26, 17.15], [0.22, 17.3], [0.3, 17.55], [0.46, 17.95], [0.48, 18.2], [0, 18.2]], 24);
  const p = shaft.attributes.position;
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i), y = p.getY(i), z = p.getZ(i);
    if (y > 0.95 && y < 17) { const k = 1 - 0.16 * Math.abs(Math.sin(Math.atan2(z, x) * 6)); p.setX(i, x * k); p.setZ(i, z * k); }
  }
  shaft.computeVertexNormals();
  const leafIron = blade({ len: 0.7, wid: 0.34, shape: (u) => Math.pow(Math.sin(Math.PI * (0.1 + 0.88 * u)), 0.7), fold: 0.35, arch: 0.0, droop: 0.5, segU: 8, segV: 3 });
  for (const x of [-33, -22, -11, 11, 22, 33]) {
    B.add(M.iron, shaft, { p: [x, FLOOR, WALL + 0.4], color: col('#e8f0e8'), cast: false });
    for (let i = 0; i < 8; i++) {
      const a = (i / 8) * PI2;
      B.add(M.bronze, leafIron, { p: V(x + Math.cos(a) * 0.2, EAVES - 0.62, WALL + 0.4 + Math.sin(a) * 0.2), q: aim(V(Math.cos(a) * 0.35, 1, Math.sin(a) * 0.35), V(Math.cos(a), 0, Math.sin(a))), cast: false });
    }
    for (const y of [SILL, 1.2, 6]) B.add(M.bronze, new THREE.TorusGeometry(0.25, 0.05, 8, 24), { p: [x, y, WALL + 0.4], r: [Math.PI / 2, 0, 0], cast: false });
  }

  // the gable: one sheet of rain-beaded glass from the sill to the roof, barred round the arches
  const glassWall = new THREE.Mesh(grid(1, 1, (v, u) => ({ x: lerp(-36, 36, u), y: lerp(SILL + 0.2, 24, v), z: WALL - 0.07, u: lerp(-36, 36, u), v: lerp(SILL + 0.2, 24, v) })), M.panes);
  glassWall.renderOrder = 1;
  scene.add(glassWall);
  const BAYS = [[0, 11, 8.6, 15], [-16.5, 5.5, 5.2, 7], [16.5, 5.5, 5.2, 7], [-27.5, 5.5, 5.2, 7], [27.5, 5.5, 5.2, 7]];
  const under = (x) => BAYS.reduce((y, [cx, rx, ry]) => (Math.abs(x - cx) < rx ? Math.max(y, EAVES + ry * Math.sqrt(1 - ((x - cx) / rx) ** 2)) : y), EAVES);
  for (let x = -35.2; x <= 35.3; x += 2.2) bar(0.08, 23 - under(x), 0.12, x, (23 + under(x)) / 2, WALL);
  for (const y of [19.4, 22.6]) bar(72, 0.1, 0.14, 0, y, WALL);

  // arched bays above the eaves, radiating glazing, scrolls in the spandrels
  for (const [cx, rx, ry, ribs] of BAYS) {
    const arc = (k, a) => V(cx + Math.cos(a) * rx * k, EAVES + Math.sin(a) * ry * k, WALL + 0.02);
    const curve = (k) => Array.from({ length: 33 }, (_, i) => arc(k, (i / 32) * Math.PI));
    iron(curve(1.0), 0.14, 80, 8);
    iron(curve(0.9), 0.06, 70, 6);
    iron(curve(0.5), 0.055, 50, 5);
    iron(curve(0.2), 0.07, 30, 6);
    for (let i = 0; i <= ribs; i++) {
      const a = (i / ribs) * Math.PI;
      iron([arc(0.2, a), arc(0.9, a)], 0.04, 2, 4);
      if (i < ribs) {
        const m = ((i + 0.5) / ribs) * Math.PI;
        B.add(M.iron, new THREE.TorusGeometry(rx * 0.045, 0.035, 5, 18), { p: arc(0.95, m), cast: false });
      }
    }
    // finial on the crown
    B.add(M.bronze, lathe([[0, 0], [0.24, 0.05], [0.08, 0.25], [0.2, 0.5], [0.1, 0.8], [0.03, 1.1], [0, 1.4]], 16), { p: [cx, EAVES + ry + 0.05, WALL + 0.05], cast: false });
  }
  for (const x of [-22, -11, 11, 22]) {
    for (const s of [-1, 1]) {
      iron(scroll(V(x + s * 1.0, EAVES + 1.2, WALL + 0.06), V(-s, 0, 0), UP, 0.95, -1.4, 1.6, 48), (u) => 0.08 * (1 - u * 0.5), 60);
      iron(scroll(V(x + s * 0.55, EAVES + 2.7, WALL + 0.06), V(-s, 0, 0), UP, 0.55, -1.7, 1.5, 36), (u) => 0.06 * (1 - u * 0.5), 44);
      iron([V(x, EAVES + 0.1, WALL + 0.06), V(x + s * 0.2, EAVES + 2.0, WALL + 0.06), V(x + s * 0.9, EAVES + 3.4, WALL + 0.06)], 0.06, 16);
    }
    B.add(M.bronze, new THREE.SphereGeometry(0.3, 16, 12), { p: [x, EAVES + 4.0, WALL + 0.1], cast: false });
  }
  // bracket scrolls under the eaves at every column
  for (const x of [-22, -11, 11, 22]) for (const s of [-1, 1]) iron(scroll(V(x + s * 1.0, EAVES - 1.9, WALL + 0.4), V(-s, 0, 0), V(0, -1, 0), 0.95, -1.35, 1.6, 44), (u) => 0.07 * (1 - u * 0.5), 56);

  // roof trusses reaching forward overhead, and the rails the baskets hang from
  const truss = (a, b, depth, n) => {
    const dy = V(0, -depth, 0);
    iron([a, b], 0.11, 2, 8); iron([a.clone().add(dy), b.clone().add(dy)], 0.08, 2, 6);
    for (let i = 0; i <= n; i++) {
      const p = a.clone().lerp(b, i / n), q = a.clone().lerp(b, (i + 1) / n);
      iron([p, p.clone().add(dy)], 0.045, 1, 5);
      if (i < n) iron(i % 2 ? [p, q.clone().add(dy)] : [p.clone().add(dy), q], 0.035, 1, 4);
    }
  };
  truss(V(-34, 14.6, -3.5), V(34, 14.6, -3.5), 1.0, 56);
  truss(V(-34, 15.4, 4.5), V(34, 15.4, 4.5), 1.0, 56);
  for (const x of [-22, 22]) truss(V(x, 11.4, WALL + 0.5), V(x, 11.4, 12), 0.85, 22);
}

// ---- paving and what lies on it ---------------------------------------------------------------------
function paving(scene, M, G) {
  const R = random(13);
  const g = new THREE.PlaneGeometry(170, 110, 1, 1).rotateX(-Math.PI / 2);
  g.translate(0, FLOOR, 46);
  planarUV(g, 0.125, 0.125);
  mesh(scene, g, M.floor, { cast: false }).renderOrder = 2;
  // moss thick along the foot of the wall and round everything standing
  for (let i = 0; i < 900; i++) {
    const x = R(-30, 30), z = WALL + 0.35 + Math.pow(R(), 3) * 2.2;
    G.tuft(V(x, FLOOR, z), R(0.12, 0.34));
  }
  for (let i = 0; i < 650; i++) {
    const x = R(-26, 26), z = R(-5, 20);
    if (noise3(x * 0.55, 1.1, z * 0.55) < 0.62) continue;
    G.tuft(V(x, FLOOR, z), R(0.08, 0.22));
  }
  // dropped leaves, pale petals
  for (let i = 0; i < 700; i++) {
    const x = R(-24, 24), z = R(-5, 22);
    if (Math.hypot(x - 14.5, z - 4.5) < 5.6) continue;
    const a = R(0, PI2);
    G.leaf(R.pick(['heartFar', 'strapFar', 'heartFar']), V(x, FLOOR + 0.03 + R(0, 0.03), z), V(Math.cos(a), R(-0.04, 0.08), Math.sin(a)), R(0.18, 0.55), col(R.pick(['#c8b060', '#a07838', '#80a850', '#d8c878']), R(0.3, 0.75)), { face: UP, roll: R(-0.3, 0.3) });
  }
}

// ---- plants -----------------------------------------------------------------------------------------
/** A potted plant of one of several kinds, standing at p. */
function potted(G, M, p, kind, s, { far = false } = {}) {
  const R = G.R;
  const r = 0.4 * s, h = 0.66 * s;
  pot(G, M, p, r, h, { color: col(R.pick(['#ffffff', '#e8c0a8', '#c8d0b8', '#f0d8c0']), R(0.65, 1.1)), tag: R.chance(0.28) && !far ? M.T.tags[R.int(3)] : null });
  const top = V(p.x, p.y + h * 0.86, p.z);
  const around = (n, f) => { const a0 = R(0, PI2); for (let i = 0; i < n; i++) f((i / n) * PI2 + a0 + R(-0.3, 0.3), i); };
  if (kind === 'fern') {
    around(9 + R.int(5), (a) => {
      const d = V(Math.cos(a), 0, Math.sin(a));
      const reach = R(0.8, 1.5) * s;
      const mid = top.clone().addScaledVector(d, reach * 0.45).add(V(0, R(0.6, 1.3) * s, 0));
      const end = top.clone().addScaledVector(d, reach).add(V(0, R(-0.1, 0.7) * s, 0));
      G.frond(top, mid, end, { size: 0.3 * s, pairs: 17, glow: R.chance(0.25) ? 0.35 : 0, curlTip: false });
    });
  } else if (kind === 'bromeliad') {
    for (const [n, tilt, len] of [[9, 0.35, 0.9], [7, 0.8, 0.75], [5, 1.8, 0.55]]) around(n, (a) => G.leaf('strap', top, V(Math.cos(a), tilt, Math.sin(a)), len * s, tilt > 1 ? col('#ff4a58', R(0.7, 1.1)) : col('#ffffff', R(0.65, 1.1)), { face: UP, wide: 1.5 }));
    G.mushrooms(V(top.x, top.y + 0.04, top.z), 3, 0.08 * s, 0.1 * s, '#ffc86a');
  } else if (kind === 'begonia') {
    around(11 + R.int(5), (a) => {
      const d = V(Math.cos(a), 0, Math.sin(a));
      const end = top.clone().addScaledVector(d, R(0.15, 0.62) * s).add(V(0, R(0.2, 1.0) * s, 0));
      G.batch.add(M.stem, pipe([top, top.clone().lerp(end, 0.5).add(V(0, 0.18 * s, 0)), end], 0.014 * s, 7, 4), { color: col('#d87860'), cast: false });
      G.leaf('heart', end, d.clone().add(V(0, R(-0.2, 0.4), 0)), R(0.34, 0.66) * s, col(R.chance(0.35) ? '#c86878' : '#ffffff', R(0.6, 1.1)), { face: V(0, 1, 0.4) });
    });
  } else if (kind === 'orchid') {
    around(5, (a) => G.leaf('strap', top, V(Math.cos(a), R(0.2, 0.7), Math.sin(a)), R(0.7, 1.15) * s, null, { face: UP, wide: 1.5 }));
    const type = R.pick(['moth', 'moth', 'cattleya', 'ghost']);
    const dir = R(-1, 1) < 0 ? -1 : 1;
    G.spike(type, [top, top.clone().add(V(0, 0.9 * s, 0)), top.clone().add(V(dir * 0.35 * s, 1.55 * s, 0.1)), top.clone().add(V(dir * 0.95 * s, 1.5 * s, 0.25))], { size: 0.42 * s, blooms: 3 + R.int(3), buds: 2, face: V(-dir * 0.15, 0.1, 1), r: 0.016 * s, dew: false });
  } else if (kind === 'trailer') {
    around(7, (a) => {
      const d = V(Math.cos(a), 0, Math.sin(a));
      const out = top.clone().addScaledVector(d, r * 1.1).add(V(0, 0.12, 0));
      G.vine([top, out, out.clone().addScaledVector(d, 0.15 * s).add(V(0, -R(0.5, 1.7) * s, 0))], 0.014, { every: 0.18, size: 0.22 * s, tendrils: 1, glow: R.chance(0.4), face: V(d.x, 0.4, d.z + 0.5) });
    });
    around(9, (a) => G.leaf('heart', top, V(Math.cos(a), R(0.4, 1.2), Math.sin(a)), R(0.3, 0.55) * s, null, { face: V(0, 1, 0.4) }));
  } else if (kind === 'crystal') {
    around(7, (a) => G.leaf('lance', top, V(Math.cos(a), R(0.3, 1.0), Math.sin(a)), R(0.5, 0.9) * s, col('#a8d8d0'), { face: UP }));
    for (let i = 0; i < 3; i++) {
      const at = V(top.x + R(-0.3, 0.3) * s, top.y + R(0.5, 1.1) * s, top.z + R(-0.2, 0.3) * s);
      G.batch.add(M.stem, pipe([top, top.clone().lerp(at, 0.5).add(V(R(-0.1, 0.1), 0, 0)), at], 0.016 * s, 8, 4), { cast: false });
      G.crystal(at, V(R(-0.4, 0.4), R(0.2, 0.9), 1), R(0.28, 0.42) * s, col(R.pick(['#ffffff', '#ffd0f0', '#d0ffe8'])));
    }
  } else { // tall dracaena-like
    G.batch.add(M.root, pipe([top, top.clone().add(V(0.04, 0.7 * s, 0)), top.clone().add(V(-0.05, 1.35 * s, 0.03))], 0.07 * s, 12, 8));
    around(22, (a, i) => G.leaf('strap', top.clone().add(V(-0.04, (1.1 + (i % 5) * 0.09) * s, 0)), V(Math.cos(a), R(-0.1, 1.2), Math.sin(a)), R(0.7, 1.15) * s, null, { face: UP }));
  }
}

function staging(M, G) {
  const B = G.batch;
  const R = random(29);
  const bench = (x0, x1, z, y, depth) => {
    for (let k = 0; k < 4; k++) B.add(M.wood, planarUV(box(x1 - x0, 0.12, depth / 4 - 0.07, 0.02), 0.16, 0.9, R(0, 1), R(0, 1)), { p: [(x0 + x1) / 2, y - 0.06, z - depth / 2 + (k + 0.5) * (depth / 4)], color: col('#ffffff', R(0.45, 0.85)) });
    const n = Math.ceil((x1 - x0) / 3.6);
    for (let i = 0; i <= n; i++) {
      const x = lerp(x0 + 0.15, x1 - 0.15, i / n);
      for (const dz of [-depth / 2 + 0.12, depth / 2 - 0.12]) B.add(M.iron, pipe([V(x, FLOOR, z + dz), V(x, y - 0.1, z + dz)], 0.07, 1, 8), {});
      for (const s of [-1, 1]) B.add(M.iron, pipe(scroll(V(x + s * 0.42, y - 0.6, z + depth / 2 - 0.12), V(-s, 0, 0), UP, 0.4, -0.4, 1.5, 32), (u) => 0.035 * (1 - u * 0.5), 36, 5), { cast: false });
    }
    B.add(M.iron, pipe([V(x0, y - 0.18, z + depth / 2 - 0.1), V(x1, y - 0.18, z + depth / 2 - 0.1)], 0.06, 1, 8), {});
  };
  const row = (x0, x1, z, y, kinds, scale, step, far = false) => {
    for (let x = x0; x < x1; x += step * R(0.8, 1.25)) {
      potted(G, M, V(x, y, z + R(-0.45, 0.45)), R.pick(kinds), R(scale[0], scale[1]), { far });
      if (R.chance(0.7)) pot(G, M, V(x + step * 0.48, y, z + R(0.2, 0.7)), R(0.12, 0.22), R(0.2, 0.34), { color: col('#ffffff', R(0.5, 1)) });
      if (R.chance(0.35)) G.mushrooms(V(x + step * 0.4, y, z + R(-0.3, 0.5)), 4 + R.int(6), 0.25, R(0.12, 0.2), R.pick(['#37ffc0', '#7dffb0', '#46d8ff', '#ffc86a']));
    }
  };
  const all = ['fern', 'bromeliad', 'begonia', 'orchid', 'orchid', 'trailer', 'crystal', 'tall'];
  // behind the monitor
  bench(-9.6, 9.6, -6.7, -1.7, 1.9);
  row(-9.0, 9.4, -6.8, -1.7, all, [0.8, 1.35], 1.35);
  row(-8.6, 9.0, -6.2, -4.6, ['fern', 'begonia', 'trailer'], [0.7, 1.1], 1.8, true);
  bench(-9.4, 9.4, -6.0, -4.6, 1.2);
  // tiered stands to either side
  bench(-21, -10.4, -7.0, -2.2, 1.9); bench(-20.4, -11, -4.9, -4.9, 1.6);
  row(-20.6, -10.8, -7.1, -2.2, all, [0.9, 1.7], 1.55);
  row(-20, -11.3, -4.9, -4.9, all, [0.8, 1.4], 1.5);
  bench(10.4, 21, -6.9, -2.0, 1.9); bench(11, 20.4, -4.7, -4.7, 1.6);
  row(10.8, 20.6, -7.0, -2.0, all, [0.9, 1.7], 1.5);
  row(11.3, 20, -4.7, -4.7, all, [0.8, 1.35], 1.45);
  row(-31, -23, -6.8, FLOOR, ['fern', 'tall', 'begonia'], [2.0, 3.0], 2.8, true);
  row(23, 31, -6.8, FLOOR, ['fern', 'tall', 'begonia'], [2.0, 3.0], 2.8, true);
}

function treeFern(M, G, x, z, height, spread, seed, { glow = 0.6, fronds = 13 } = {}) {
  const B = G.batch;
  const R = random(seed);
  const top = V(x + R(-0.5, 0.5), FLOOR + height, z + R(-0.3, 0.3));
  const base = V(x, FLOOR, z);
  const mid = base.clone().lerp(top, 0.5).add(V(R(-0.7, 0.7), 0, R(-0.4, 0.4)));
  const curve = new THREE.CatmullRomCurve3([base, mid, top]);
  const rad = 0.3 + spread * 0.02;
  B.add(M.root, bumpy(pipe(curve, (u) => rad * (1.35 - 0.5 * u), 90, 20, { vScale: 0.5, uScale: 2 }), (p) => (noise3(p.x * 7, p.y * 4, p.z * 7) - 0.5) * 0.14), { color: col('#c09878') });
  // old frond bases, spiralling up the trunk
  const stub = new THREE.ConeGeometry(0.09, 0.42, 6);
  stub.translate(0, 0.21, 0);
  const frames = curve.computeFrenetFrames(40, false);
  for (let i = 0; i < 90; i++) {
    const u = 0.25 + (i / 90) * 0.74, k = Math.round(u * 40), a = i * 2.39996;
    const out = frames.normals[k].clone().multiplyScalar(Math.cos(a)).addScaledVector(frames.binormals[k], Math.sin(a));
    const p = curve.getPointAt(u).addScaledVector(out, rad * (1.3 - 0.5 * u));
    B.add(M.root, stub, { p, q: new THREE.Quaternion().setFromUnitVectors(UP, out.add(V(0, 1.1, 0)).normalize()), s: 0.6 + u * 0.7, color: col(R.pick(['#8a5a30', '#b88048', '#5a3a20'])), cast: false });
  }
  G.vine(Array.from({ length: 16 }, (_, i) => { const u = i / 15, a = u * 12; return curve.getPointAt(u * 0.85).add(V(Math.cos(a) * rad * 1.4, 0, Math.sin(a) * rad * 1.4)); }), 0.035, { every: 0.32, size: 0.45, tendrils: 3, face: V(0, 0.4, 1) });
  for (let i = 0; i < 26; i++) { const a = R(0, PI2); G.tuft(top.clone().add(V(Math.cos(a) * rad, R(-0.3, 0.25), Math.sin(a) * rad)), R(0.16, 0.3), col('#a86a28', R(0.5, 1.1))); }
  for (let i = 0; i < fronds; i++) {
    const a = (i / fronds) * PI2 + R(-0.2, 0.2);
    const reach = spread * R(0.75, 1.15);
    const d = V(Math.cos(a), 0, Math.sin(a));
    const lift = R(1.6, 3.6) * (spread / 6);
    const b = top.clone().addScaledVector(d, reach * 0.45).add(V(0, lift * 1.5, 0));
    const c = top.clone().addScaledVector(d, reach).add(V(0, R(-1.4, 0.9) * (spread / 6), 0));
    G.frond(top, b, c, { size: reach * 0.2, pairs: 34, glow });
  }
  for (let i = 0; i < 4; i++) G.fiddlehead(top.clone(), R(0.8, 1.6), R(0.2, 0.6), R(0, PI2));
  G.mushrooms(V(x + 0.7, FLOOR, z + 0.6), 10, 0.7, 0.45, '#37ffc0');
}

/** A single great frond reaching in from the side, high over the camera's path. */
function reach(G, a, b, c, size) {
  // laid half toward the lens, so the pinnae read as fronds instead of edge-on lines. The
  // last bare stretch of rachis is left off: it dipped across the top of the screen
  const END = 0.92, mid = a.clone().lerp(b, END), tip = new THREE.QuadraticBezierCurve3(a, b, c).getPoint(END);
  G.frond(a, mid, tip, { size, pairs: 42, glow: 0.55, litFrom: 0.5, taper: 0.12, droopy: 0.35, up: V(0, 0.75, 1).normalize(), curlTip: false });
  // a thread of light under the rachis, strongest toward the tip
  const curve = new THREE.QuadraticBezierCurve3(a, b, c);
  const under = Array.from({ length: 11 }, (_, i) => {
    const u = 0.45 + 0.048 * i;
    return curve.getPoint(u).add(V(0, -size * 0.05 * (1 - 0.8 * u) - 0.012, 0.012));
  });
  G.batch.add(G.M.vineGlow, pipe(under, (u) => size * 0.011 * (1 - u * 0.6), 40, 4, { vScale: 1.4 }), { cast: false });
}

function broadPlant(M, G, p, s, seed, n = 9) {
  const R = random(seed);
  pot(G, M, p, 0.5 * s, 0.7 * s, { color: col('#ffffff', R(0.6, 0.9)) });
  const top = V(p.x, p.y + 0.6 * s, p.z);
  for (let i = 0; i < n; i++) {
    const a = (i / n) * PI2 + R(-0.4, 0.4), h = R(1.0, 2.8) * s, out = R(0.3, 1.2) * s;
    const end = top.clone().add(V(Math.cos(a) * out, h, Math.sin(a) * out));
    G.batch.add(M.stem, pipe([top, top.clone().add(V(Math.cos(a) * out * 0.2, h * 0.7, Math.sin(a) * out * 0.2)), end], (u) => 0.06 * s * (1 - u * 0.5), 18, 7), {});
    const dir = V(Math.cos(a), R(-0.5, 0.35), Math.sin(a) + 0.35);
    const size = R(1.0, 1.9) * s;
    const q = G.leaf('broad', end, dir, size, col('#ffffff', R(0.55, 1.05)), { face: V(0, 0.8, 0.6) });
    if (R.chance(0.5)) G.dewOn('broad', end, q, size, 14, 0.035);
  }
}

function palm(M, G, x, z, h, seed) {
  const R = random(seed);
  const top = V(x, FLOOR + h, z);
  G.batch.add(M.root, bumpy(pipe([V(x + 0.4, FLOOR, z), V(x - 0.1, FLOOR + h * 0.55, z), top], (u) => 0.34 - 0.14 * u + 0.025 * Math.sin(u * 130), 140, 14, { vScale: 0.5 }), (p) => (noise3(p.x * 6, p.y * 6, p.z * 6) - 0.5) * 0.07), { color: col('#a89070') });
  for (let i = 0; i < 11; i++) {
    const a = (i / 11) * PI2 + R(-0.2, 0.2), d = V(Math.cos(a), 0, Math.sin(a));
    const len = R(4.5, 6.5);
    const curve = new THREE.QuadraticBezierCurve3(top, top.clone().addScaledVector(d, len * 0.5).add(V(0, R(2, 4), 0)), top.clone().addScaledVector(d, len).add(V(0, R(-2, 0.5), 0)));
    G.batch.add(M.stemFar, pipe(curve, (u) => 0.07 * (1 - u * 0.8), 30, 5), { cast: false });
    for (let k = 0; k < 30; k++) {
      const u = 0.1 + (k / 30) * 0.88, p = curve.getPoint(u), t = curve.getTangent(u);
      const side = new THREE.Vector3().crossVectors(t, UP).normalize();
      for (const s of [-1, 1]) G.leaf('strapFar', p, side.clone().multiplyScalar(s).addScaledVector(t, 0.7).add(V(0, -0.35, 0)), len * 0.24 * (1 - u * 0.4), G.green(true), { face: UP, wide: 0.65 });
    }
  }
}

function plants(M, G) {
  const R = random(47);
  treeFern(M, G, -13.2, -3.0, 13.2, 6.4, 101);
  treeFern(M, G, 13.4, -3.6, 12.0, 6.0, 102);
  treeFern(M, G, 21.0, 1.5, 9.6, 5.2, 103, { glow: 0.4, fronds: 11 });
  treeFern(M, G, -19.5, 3.0, 10.4, 5.4, 104, { glow: 0.4, fronds: 11 });
  treeFern(M, G, -6.6, -7.6, 11.0, 4.6, 105, { glow: 0.35, fronds: 9 });
  treeFern(M, G, 7.4, -7.8, 10.2, 4.4, 106, { glow: 0.35, fronds: 9 });
  broadPlant(M, G, V(-10.4, FLOOR, -3.4), 2.0, 61);
  broadPlant(M, G, V(10.6, FLOOR, -2.6), 1.8, 62);
  broadPlant(M, G, V(-17, FLOOR, -1.8), 2.3, 63, 11);
  broadPlant(M, G, V(23.5, FLOOR, -3.5), 2.4, 64, 11);
  broadPlant(M, G, V(-24, FLOOR, 4), 2.2, 65);
  palm(M, G, -26.5, -5.5, 16.5, 71);
  palm(M, G, 27, -5.0, 15.5, 72);

  // the great arching fronds the dive threads beneath: their middles stay out past the glass,
  // and their tips only close over the path behind where the camera ends up
  const T = (x, y, z) => V(x, y, z);
  reach(G, T(-12.6, 5.2, -2.2), T(-9.8, 10.3, 5.6), T(-2.2, 6.2, 8.3), 1.5);
  reach(G, T(12.8, 4.0, -2.8), T(10.6, 9.6, 4.6), T(2.7, 5.6, 7.7), 1.45);
  reach(G, T(-12.6, 5.2, -2.2), T(-12.4, 10.8, 8.0), T(-5.6, 6.4, 11.4), 1.35);
  reach(G, T(12.8, 4.0, -2.8), T(13.2, 9.4, 6.4), T(5.8, 5.2, 9.8), 1.3);
  reach(G, T(-12.8, 5.4, -3.0), T(-8, 11.0, -1.0), T(-1.0, 6.25, 1.0), 1.5);
  reach(G, T(13.0, 4.2, -3.6), T(8, 10.8, -2.0), T(2.7, 6.2, 0.8), 1.45);

  // ivy and climbing blooms up the iron columns
  for (const [x, glow] of [[-11, true], [11, true], [-22, false], [22, false]]) {
    for (let k = 0; k < 2; k++) {
      const pts = [];
      for (let i = 0; i <= 40; i++) { const u = i / 40, a = u * 21 + k * Math.PI; pts.push(V(x + Math.cos(a) * 0.36, FLOOR + u * (17.4 + k), WALL + 0.4 + Math.sin(a) * 0.36)); }
      G.vine(pts, 0.05, { every: 0.34, size: 0.6, tendrils: 6, glow: glow && k === 0, face: V(0, 0.3, 1), segs: 160 });
    }
    for (let i = 0; i < 9; i++) G.orchid(R.pick(['ghost', 'moth', 'cattleya']), V(x + R(-0.8, 0.8), R(-2, 12), WALL + 0.9), V(0, 0.1, 1), R(0.5, 0.85));
  }
  // swags of vine along the eaves and arches
  for (const [x0, x1, y, sag] of [[-22, -11, 10.0, 1.8], [-11, -2, 10.2, 2.4], [2, 11, 10.2, 2.2], [11, 22, 10.0, 1.7], [-9, 9, 15.5, -2.5]]) {
    const pts = [];
    for (let i = 0; i <= 20; i++) { const u = i / 20; pts.push(V(lerp(x0, x1, u), y - Math.sin(u * Math.PI) * sag + Math.sin(u * 17) * 0.18, WALL + 0.55 + Math.sin(u * 29) * 0.2)); }
    G.vine(pts, 0.045, { every: 0.3, size: 0.55, tendrils: 7, face: V(0, 0.2, 1), taper: 0.3 });
    for (let i = 2; i < 19; i += 4) {
      const len = 0.8 + R() * 2.4;
      G.vine([pts[i], pts[i].clone().add(V(0.15, -len * 0.5, 0.15)), pts[i].clone().add(V(-0.05, -len, 0.1))], 0.018, { every: 0.22, size: 0.32, tendrils: 1, face: V(0, 0.2, 1) });
    }
  }
}

// ---- hanging baskets and lanterns ----------------------------------------------------------------------
function hanging(scene, M, G) {
  const B = G.batch;
  const R = random(83);
  const pearl = new Swarm(paint(new THREE.SphereGeometry(1, 6, 4), () => WHITE), M.soft, { receive: false });
  const chain = (a, b) => {
    const d = b.clone().sub(a), n = Math.max(2, Math.round(d.length() / 0.17));
    const link = new THREE.TorusGeometry(0.065, 0.016, 4, 8);
    const q = new THREE.Quaternion().setFromUnitVectors(UP, d.clone().normalize());
    for (let i = 0; i < n; i++) B.add(M.iron, link, { p: a.clone().addScaledVector(d, (i + 0.5) / n), q: q.clone().multiply(euler(0, i % 2 ? Math.PI / 2 : 0, 0)), s: [1, 1.45, 1], cast: false });
  };
  const bowl = new THREE.SphereGeometry(1, 30, 12, 0, PI2, Math.PI / 2, Math.PI / 2);
  const rough = bumpy(bowl.clone(), (p) => (noise3(p.x * 9, p.y * 9, p.z * 9) - 0.5) * 0.12);
  for (const [x, y, z, r, kind, hang] of [
    [-12.2, 7.4, 0.4, 0.95, 'pearls', 15.4], [11.8, 6.8, -1.2, 0.9, 'orchid', 14.6], [-8.4, 9.4, -5.4, 0.8, 'vine', 14], [8.8, 9.8, -5.8, 0.85, 'pearls', 14],
    [17.2, 7.6, 2.5, 1.0, 'vine', 15], [-17.5, 8.6, -2, 1.0, 'orchid', 15], [14.6, 10.8, -6, 0.8, 'vine', 15], [-14.8, 11.2, -6.4, 0.8, 'pearls', 15], [20.5, 11, -3.5, 0.9, 'orchid', 15],
  ]) {
    const c = V(x, y, z);
    B.add(M.root, rough, { p: c, s: [r, r * 0.8, r], color: col('#c89058') });
    for (const [k, yy] of [[1.0, 0], [0.86, -0.4 * r], [0.5, -0.7 * r]]) B.add(M.iron, new THREE.TorusGeometry(r * k * 1.03, 0.028, 5, 36), { p: [x, y + yy, z], r: [Math.PI / 2, 0, 0], cast: false });
    for (let i = 0; i < 10; i++) { const a = (i / 10) * PI2; B.add(M.iron, pipe(Array.from({ length: 5 }, (_, j) => { const t = (j / 4) * Math.PI / 2; return V(x + Math.cos(a) * r * 1.04 * Math.cos(t), y - r * 0.83 * Math.sin(t), z + Math.sin(a) * r * 1.04 * Math.cos(t)); }), 0.018, 8, 4), { cast: false }); }
    const hook = V(x, y + 2.0 * r, z);
    for (let i = 0; i < 3; i++) { const a = (i / 3) * PI2 + 0.5; chain(V(x + Math.cos(a) * r, y, z + Math.sin(a) * r), hook); }
    chain(hook, V(x, hang, z));
    for (let i = 0; i < 40; i++) { const a = R(0, PI2), d = Math.sqrt(R()) * r * 0.85; G.tuft(V(x + Math.cos(a) * d, y - 0.02, z + Math.sin(a) * d), R(0.1, 0.2)); }
    for (let i = 0; i < 16; i++) { const a = R(0, PI2); G.leaf(R.chance(0.5) ? 'heart' : 'lance', V(x + Math.cos(a) * r * 0.5, y, z + Math.sin(a) * r * 0.5), V(Math.cos(a), R(0, 1.3), Math.sin(a)), R(0.45, 0.85), null, { face: V(0, 1, 0.4) }); }
    if (kind === 'pearls') {
      for (let s = 0; s < 30; s++) {
        const a = (s / 30) * PI2 + R(-0.1, 0.1), len = R(0.8, 3.0);
        const from = V(x + Math.cos(a) * r, y + 0.03, z + Math.sin(a) * r);
        const curve = new THREE.CatmullRomCurve3([V(x + Math.cos(a) * r * 0.6, y + 0.1, z + Math.sin(a) * r * 0.6), from.clone().add(V(Math.cos(a) * 0.16, 0.02, Math.sin(a) * 0.16)), from.clone().add(V(Math.cos(a) * 0.24, -len * 0.5, Math.sin(a) * 0.24)), from.clone().add(V(Math.cos(a) * 0.2 + R(-0.1, 0.1), -len, Math.sin(a) * 0.2))]);
        B.add(M.stem, pipe(curve, 0.008, 20, 3), { cast: false });
        const n = Math.round(curve.getLength() / 0.11);
        for (let i = 0; i < n; i++) {
          const p = curve.getPointAt(i / n).add(V(R(-0.04, 0.04), 0, R(-0.04, 0.04)));
          const sz = R(0.038, 0.062) * (1 - (i / n) * 0.4);
          pearl.add(p, null, sz, col(R.pick(['#5a9a2a', '#7ac83a', '#3a7a30']), R(0.6, 1.1)));
        }
      }
    } else if (kind === 'vine') {
      for (let s = 0; s < 11; s++) {
        const a = (s / 11) * PI2 + R(-0.2, 0.2), len = R(1.2, 3.6);
        const from = V(x + Math.cos(a) * r, y, z + Math.sin(a) * r);
        G.vine([V(x, y + 0.05, z), from.clone().add(V(Math.cos(a) * 0.2, 0.12, Math.sin(a) * 0.2)), from.clone().add(V(Math.cos(a) * 0.45, -len * 0.5, Math.sin(a) * 0.45)), from.clone().add(V(Math.cos(a) * 0.3, -len, Math.sin(a) * 0.3))], 0.02, { every: 0.25, size: 0.36, tendrils: 2, glow: s % 3 === 0, face: V(Math.cos(a), 0.3, Math.sin(a) + 0.6) });
      }
    } else {
      for (let s = 0; s < 4; s++) {
        const d = s % 2 ? 1 : -1;
        G.spike(s < 2 ? 'moth' : 'ghost', [V(x, y, z), V(x + d * r * 0.9, y + 0.7 - (s > 1 ? 0.4 : 0), z + 0.5), V(x + d * (r + 0.7), y + 0.2, z + 0.8), V(x + d * (r + 0.9), y - 0.9 - (s > 1 ? 0.5 : 0), z + 0.9)], { size: 0.6, blooms: 4, buds: 2, face: V(0, 0.05, 1), r: 0.018, dew: false });
      }
      for (let s = 0; s < 14; s++) { const a = R(0, PI2); B.add(M.soft, pipe([V(x + Math.cos(a) * r * 0.5, y - r * 0.7, z + Math.sin(a) * r * 0.5), V(x + Math.cos(a) * r * 0.7, y - r * 1.4, z + Math.sin(a) * r * 0.7), V(x + Math.cos(a) * r * 0.6 + R(-0.2, 0.2), y - r * R(1.7, 2.6), z + Math.sin(a) * r * 0.6)], 0.016, 12, 4), { color: col('#8a9a88', 0.6), cast: false }); }
    }
  }
  pearl.build(scene);

  // brass lanterns with a living flame
  const flames = [];
  for (const [x, y, z, s, hang] of [[-10.0, 6.4, -4.4, 1.0, 14.6], [10.2, 5.6, -5.0, 0.95, 14.6], [-16.0, 3.2, 1.0, 1.1, 15], [18.0, 4.4, -1.5, 1.15, 15], [4.2, 9.9, -7.2, 0.8, 14.6], [-5.4, 10.6, -7.6, 0.8, 14.6], [19.2, -6.9, 9.4, 1.1, null], [-15.4, -6.9, 8.6, 1.1, null], [2.9, -4.44, 3.9, 0.85, null]]) {
    const c = V(x, y, z);
    const put = (mat, geo, o = {}) => B.add(mat, geo, { m: matrix(c, euler(0, x * 0.3, 0), s).multiply(matrix(o.p || V(0, 0, 0), o.q || (o.r ? euler(...o.r) : undefined), o.s || 1)), color: o.color, cast: false });
    put(M.bronze, lathe([[0, 0.62], [0.52, 0.64], [0.5, 0.72], [0.3, 0.86], [0.14, 0.96], [0.09, 1.08], [0.13, 1.14], [0, 1.18]], 6));
    put(M.bronze, lathe([[0, -0.7], [0.3, -0.7], [0.42, -0.62], [0.4, -0.54], [0, -0.54]], 6));
    for (let i = 0; i < 6; i++) {
      const a = (i / 6) * PI2;
      put(M.bronze, pipe([V(Math.sin(a) * 0.38, -0.56, Math.cos(a) * 0.38), V(Math.sin(a) * 0.44, 0.08, Math.cos(a) * 0.44), V(Math.sin(a) * 0.46, 0.64, Math.cos(a) * 0.46)], 0.025, 8, 5));
    }
    put(M.bronze, new THREE.TorusGeometry(0.46, 0.022, 5, 6), { p: V(0, 0.2, 0), r: [Math.PI / 2, 0, Math.PI / 2] });
    put(M.paper, new THREE.CylinderGeometry(0.07, 0.07, 0.3, 12), { p: V(0, -0.38, 0), color: col('#d8c8a0') });
    flames.push({ p: V(x, y - 0.1 * s, z), s: [0.07 * s, 0.17 * s, 0.07 * s] });
    put(M.iron, new THREE.TorusGeometry(0.13, 0.025, 6, 20), { p: V(0, 1.28, 0) });
    if (hang !== null) chain(V(x, y + 1.38 * s, z), V(x, hang, z));
    const pane = mesh(scene, new THREE.CylinderGeometry(0.43, 0.37, 1.18, 6, 1, true), M.glass, { p: [x, y + 0.04 * s, z], s: s, cast: false });
    pane.rotation.y = x * 0.3;
    pane.renderOrder = 4;
  }
  const flame = new THREE.InstancedMesh(new THREE.SphereGeometry(1, 12, 10), new THREE.MeshBasicMaterial({ color: col('#ffb858', 6) }), flames.length);
  flames.forEach((f, i) => flame.setMatrixAt(i, matrix(f.p, undefined, f.s)));
  flame.frustumCulled = false;
  scene.add(flame);
  // each flame breathes on its own whole number of cycles
  const place = new THREE.Matrix4();
  return (t) => {
    const ph = (t / DUR) * PI2;
    flames.forEach((f, i) => {
      const k = 1 + 0.14 * Math.sin(ph * (61 + i * 7) + i) + 0.08 * Math.sin(ph * (137 + i * 11) + i * 2);
      place.makeScale(f.s[0] * (2 - k), f.s[1] * k, f.s[2] * (2 - k)).setPosition(f.p);
      flame.setMatrixAt(i, place);
    });
    flame.instanceMatrix.needsUpdate = true;
  };
}

// ---- the lily pond, front right ---------------------------------------------------------------------------
function pond(scene, M, G) {
  const B = G.batch;
  const R = random(37);
  const C = V(14.6, FLOOR, 4.4), RAD = 4.7;
  mesh(scene, new THREE.CircleGeometry(RAD, 96).rotateX(-Math.PI / 2), M.water, { p: [C.x, FLOOR + 0.42, C.z], cast: false });
  for (let ring = 0; ring < 2; ring++) {
    const n = ring ? 33 : 37;
    for (let i = 0; i < n; i++) {
      const a = (i / n) * PI2 + ring * 0.09 + R(-0.02, 0.02);
      const rr = RAD + 0.12 + ring * 0.05;
      const g = bumpy(roundedBox((PI2 * rr) / n - 0.05, 0.3, R(0.5, 0.75), 0.11, 3), (p) => (noise3(p.x * 4 + i, p.y * 4, p.z * 4 + ring) - 0.5) * 0.08);
      B.add(M.rock, planarUV(g, 0.5, 0.5, R(0, 1), R(0, 1)), { p: [C.x + Math.cos(a) * rr, FLOOR + 0.16 + ring * 0.3, C.z + Math.sin(a) * rr], r: [R(-0.04, 0.04), Math.PI / 2 - a, R(-0.04, 0.04)], color: col('#b8c4b8', R(0.65, 1.25)) });
      if (R.chance(0.4)) G.cushion(V(C.x + Math.cos(a) * rr, FLOOR + 0.28 + ring * 0.3, C.z + Math.sin(a) * rr), R(0.12, 0.32), R(0.06, 0.12), 14);
    }
  }
  // pads, notched and veined: the broad leaf's midrib repeated round as radiating veins
  const pad = new THREE.RingGeometry(0.02, 1, 40, 4, 0.16, PI2 - 0.32).rotateX(-Math.PI / 2);
  const pp = pad.attributes.position, uv = pad.attributes.uv;
  for (let i = 0; i < pp.count; i++) {
    const x = pp.getX(i), z = pp.getZ(i), r = Math.hypot(x, z), a = Math.atan2(z, x);
    pp.setY(i, 0.07 * Math.pow(r, 4) * (0.5 + Math.sin(a * 5)) + 0.012 * (1 - r));
    const wedge = Math.abs((((a / PI2) * 8) % 1 + 1) % 1 - 0.5) * 2;
    uv.setXY(i, 0.625 + (wedge - 0.5) * 0.13, 0.08 + r * 0.82);
  }
  pad.computeVertexNormals();
  const pads = new Swarm(pad, M.leaf);
  const used = [];
  for (let i = 0; i < 300 && used.length < 38; i++) {
    const a = R(0, PI2), d = Math.sqrt(R()) * (RAD - 0.55), s = R(0.28, 0.72);
    const x = C.x + Math.cos(a) * d, z = C.z + Math.sin(a) * d;
    if (used.some(([ux, uz, us]) => Math.hypot(x - ux, z - uz) < (s + us) * 0.86)) continue;
    used.push([x, z, s]);
    pads.add(V(x, FLOOR + 0.43 + R(0, 0.012), z), euler(0, R(0, 6.28), 0), s, col(R.pick(['#ffffff', '#c8e0a8', '#e0c890']), R(0.6, 1)));
    for (let k = 0; k < 5; k++) G.drop(V(x + R(-0.6, 0.6) * s, FLOOR + 0.47, z + R(-0.6, 0.6) * s), R(0.015, 0.06));
  }
  pads.build(scene);
  for (const [i, s] of [[0, 0.95], [4, 0.7], [9, 0.85], [13, 0.55], [19, 0.75], [25, 0.62], [31, 0.5]]) {
    const [x, z] = used[i % used.length];
    G.sw.lily.add(V(x, FLOOR + 0.48, z), euler(0, R(0, 6.28), 0), s, col('#ffffff', R(0.85, 1.1)));
  }
  // papyrus and rushes at the back edge
  for (let i = 0; i < 46; i++) {
    const a = R(3.5, 5.6), d = RAD - R(0.1, 0.9);
    const base = V(C.x + Math.cos(a) * d, FLOOR + 0.4, C.z + Math.sin(a) * d);
    const h = R(1.4, 4.2);
    const tip = base.clone().add(V(R(-0.5, 0.5), h, R(-0.4, 0.4)));
    B.add(M.stem, pipe([base, base.clone().lerp(tip, 0.55).add(V(R(-0.12, 0.12), 0, 0)), tip], (u) => 0.035 * (1 - u * 0.5), 14, 5), { cast: false });
    if (i % 2) for (let k = 0; k < 22; k++) { const b = R(0, PI2); G.leaf('strapFar', tip, V(Math.cos(b), R(-0.1, 1), Math.sin(b)), R(0.35, 0.8), col('#d8e8a0', R(0.6, 1)), { face: UP, wide: 0.3 }); }
  }
}

// ---- watering can, crates and tools on the floor -------------------------------------------------------------
function clutter(M, G) {
  const B = G.batch;
  const R = random(53);
  // copper watering can on the lower shelf of the bench, and another on the floor
  const can = (p, s, yaw) => {
    const root = matrix(p, euler(0, yaw, 0), s);
    const put = (geo, mm = new THREE.Matrix4(), mat = M.brass, color = col('#ffb890')) => B.add(mat, geo, { m: root.clone().multiply(mm), color });
    put(lathe([[0, 0], [0.62, 0], [0.66, 0.06], [0.62, 0.1], [0.6, 0.9], [0.65, 0.95], [0.62, 1.0], [0.56, 1.02], [0, 1.02]], 36));
    put(pipe([V(0.5, 0.18, 0), V(1.0, 0.6, 0), V(1.55, 1.18, 0)], (u) => 0.13 - 0.07 * u, 20, 12));
    put(lathe([[0, 0], [0.07, 0], [0.22, 0.2], [0.22, 0.24], [0, 0.25]], 24), matrix(V(1.52, 1.15, 0), euler(0, 0, -0.75)));
    put(pipe([V(0.35, 1.0, 0), V(0.2, 1.55, 0), V(-0.45, 1.6, 0), V(-0.62, 1.05, 0)], 0.045, 30, 8));
    put(pipe([V(-0.56, 0.9, 0), V(-1.0, 0.76, 0), V(-0.98, 0.32, 0), V(-0.58, 0.18, 0)], 0.05, 24, 8));
    for (const y of [0.1, 0.9]) put(new THREE.TorusGeometry(0.625, 0.022, 6, 48), matrix(V(0, y, 0), euler(Math.PI / 2, 0, 0)));
  };
  can(V(-3.6, -5.04, 3.2), 1.0, -0.4);
  can(V(-13.6, FLOOR, 7.2), 1.6, 0.9);
  // on the shelf under the bench
  for (let x = -7.4; x < 7.6; x += R(0.9, 1.6)) {
    if (Math.abs(x + 3.4) < 1.6 || Math.abs(x - 2.9) < 0.9) continue;
    const z = R(-0.4, 3.9);
    const roll = R();
    if (roll < 0.4) potted(G, M, V(x, -5.04, z), R.pick(['fern', 'trailer', 'begonia']), R(0.7, 1.1));
    else if (roll < 0.72) { let y = -5.04; const r = R(0.3, 0.46); for (let k = 0; k < 1 + R.int(4); k++) { pot(G, M, V(x, y, z), r, r * 1.2, { soil: false }); y += r * 0.42; } }
    else { for (let k = 0; k < 4; k++) { const jx = x + R(-0.4, 0.4), jz = z + R(-0.5, 0.5); B.add(M.gloss, lathe([[0, 0], [0.16, 0], [0.18, 0.05], [0.18, 0.36], [0.07, 0.48], [0.06, 0.62], [0.08, 0.64], [0, 0.64]], 20), { p: [jx, -5.04, jz], s: R(0.8, 1.4), color: col(R.pick(['#16483a', '#3a2408', '#102838'])) }); } }
    for (let k = 0; k < 3; k++) G.mushrooms(V(x + R(-0.5, 0.5), -5.04, R(-1, 4.4)), 2 + R.int(4), 0.2, R(0.12, 0.2), R.pick(['#37ffc0', '#7dffb0']));
  }
  // vines taking the legs and the shelf
  for (const sx of [-1, 1]) {
    for (const z of [-1.75, 4.55]) {
      const pts = [];
      for (let i = 0; i <= 30; i++) { const u = i / 30, a = u * 15 + sx; pts.push(V(sx * 8.05 + Math.cos(a) * (0.34 + 0.1 * Math.sin(u * 7)), FLOOR + u * 7.5, z + Math.sin(a) * 0.36)); }
      G.vine(pts, 0.035, { every: 0.24, size: 0.45, tendrils: 5, face: V(sx * 0.2, 0.3, 1), segs: 120 });
    }
  }
  for (let i = 0; i < 14; i++) {
    const x = -7.6 + i * 1.17, len = R(0.5, 2.2);
    G.vine([V(x, -5.0, 3.9), V(x + R(-0.2, 0.2), -4.98, 4.5), V(x + R(-0.3, 0.3), -5.0 - len, 4.62)], 0.016, { every: 0.2, size: 0.28, tendrils: 1, face: V(0, 0.2, 1), outward: (p, s) => V(s, -0.3, 0.3) });
  }
  // crates of pots and big tubs either side
  const crate = (p, w, yaw) => {
    const root = matrix(p, euler(0, yaw, 0), 1);
    const put = (geo, m) => B.add(M.wood, planarUV(geo, 0.35, 1.2, R(0, 1), R(0, 1)), { m: root.clone().multiply(m), color: col('#d8b898', R(0.6, 1)) });
    for (let k = 0; k < 3; k++) for (const s of [-1, 1]) { put(box(w, 0.26, 0.09, 0.02), matrix(V(0, 0.18 + k * 0.34, s * w * 0.34))); put(box(0.09, 0.26, w * 0.68, 0.02), matrix(V(s * w * 0.48, 0.18 + k * 0.34, 0))); }
    for (let i = 0; i < 4; i++) pot(G, M, V(p.x + R(-0.5, 0.5), p.y + 0.3 + R(0, 0.35), p.z + R(-0.35, 0.35)), R(0.26, 0.36), 0.5, { soil: false });
  };
  crate(V(-11.8, FLOOR, 2.6), 2.2, 0.4);
  crate(V(10.4, FLOOR, 8.6), 2.0, -0.5);
  for (const [x, z, k, s] of [[-12.6, 5.0, 'fern', 3.0], [-16.4, 6.6, 'begonia', 2.8], [-11.0, 9.8, 'bromeliad', 2.4], [-20.5, 9.2, 'tall', 3.2], [12.8, -1.4, 'fern', 2.6],[20.8, 8.0, 'tall', 3.0], [21.6, 0.2, 'crystal', 2.6], [10.2, 11.4, 'orchid', 2.2], [-9.8, -1.2, 'orchid', 2.4], [-14.5, 11.5, 'crystal', 2.2], [15.5, 11.8, 'bromeliad', 2.6], [9.6, -0.8, 'begonia', 2.2]]) {
    potted(G, M, V(x, FLOOR, z), k, s);
    G.mushrooms(V(x + 1.0, FLOOR, z + 0.7), 7 + R.int(6), 0.55, R(0.3, 0.5), R.pick(['#37ffc0', '#46d8ff', '#7dffb0']));
    G.cushion(V(x - 0.8, FLOOR, z + 0.8), R(0.35, 0.7), R(0.14, 0.26), 60);
  }
}

// ---- outside: the wet garden in the moonlight, and the rain ------------------------------------------------------
function outside(scene, M, G) {
  const R = random(97);
  // shrubs standing close to the glass, silvered by the moon, giving depth beyond it
  const dim = (k) => col(R.pick(['#a8d8e8', '#80c0b8', '#b8e0c8']), k);
  for (let i = 0; i < 230; i++) {
    const x = R(-42, 42), z = R(-19, -10.6);
    const tall = Math.pow(R(), 2) * 10 + (Math.abs(x) > 16 ? 5 : 0);
    const c = V(x, FLOOR + 1 + tall, z);
    const kind = R.pick(['heartFar', 'strapFar', 'broadFar', 'heartFar']);
    const n = 9 + R.int(9);
    for (let k = 0; k < n; k++) {
      const a = R(0, PI2);
      const q = V(Math.cos(a), R(-0.6, 0.9), Math.sin(a) * 0.4);
      G.leaf(kind, c.clone().add(V(R(-0.9, 0.9), R(-1.4, 1.0), R(-0.6, 0.6))), q, R(0.6, 1.5), dim(R(0.35, 0.95)), { face: V(0.3, 0.9, -0.2) });
    }
  }
  // falling rain, seen between the bars
  const N = 900;
  const base = new Float32Array(N * 3), seed = new Float32Array(N);
  for (let i = 0; i < N; i++) { base.set([R(-36, 36), 0, R(-16, -9.6)], i * 3); seed[i] = R(); }
  const g = new THREE.InstancedBufferGeometry();
  const quad = new THREE.PlaneGeometry(1, 1);
  g.index = quad.index;
  g.setAttribute('position', quad.attributes.position);
  g.setAttribute('uv', quad.attributes.uv);
  g.setAttribute('iBase', new THREE.InstancedBufferAttribute(base, 3));
  g.setAttribute('iSeed', new THREE.InstancedBufferAttribute(seed, 1));
  g.instanceCount = N;
  const mat = additive(new THREE.ShaderMaterial({
    uniforms: { uTime: clock },
    vertexShader: `attribute vec3 iBase; attribute float iSeed; uniform float uTime; varying vec2 vUv; varying float vA;
      void main(){ vUv = uv;
        float fall = fract(iSeed*13.7 + uTime/${DUR.toFixed(1)}*floor(28.0 + iSeed*20.0));
        vec3 p = vec3(iBase.x + fall*1.4, mix(22.0, -6.0, fall), iBase.z);
        vec4 mv = viewMatrix*vec4(p, 1.0);
        vec3 axis = mat3(viewMatrix)*normalize(vec3(0.05, -1.0, 0.0));
        vec3 side = normalize(cross(axis, vec3(0.0,0.0,1.0)));
        mv.xyz += axis*position.y*(0.5 + iSeed*0.6) + side*position.x*0.022;
        vA = 0.4 + 0.6*fract(iSeed*7.3);
        gl_Position = projectionMatrix*mv; }`,
    fragmentShader: `varying vec2 vUv; varying float vA;
      void main(){ float a = (1.0 - abs(vUv.x - 0.5)*2.0)*sin(vUv.y*3.14159)*vA*0.22; gl_FragColor = vec4(0.45, 0.68, 0.85, a); }`,
  }));
  const rain = new THREE.Mesh(g, mat);
  rain.frustumCulled = false;
  rain.renderOrder = 0;
  scene.add(rain);
}

export function buildHouse(scene, M, G) {
  // the iron and brick at the back are batched apart and drawn after everything standing in front
  const near = G.batch, back = new Batch();
  G.batch = back;
  architecture(scene, M, G);
  G.batch = near;
  paving(scene, M, G);
  staging(M, G);
  plants(M, G);
  const flicker = hanging(scene, M, G);
  pond(scene, M, G);
  clutter(M, G);
  outside(scene, M, G);
  back.build(scene, 1);
  return { update: flicker };
}
