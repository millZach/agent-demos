// The nest of picture frames: walnut, blueprint ink, veined marble and living vine, each
// moulded, carved and set with its own ornament, receding into the dark and slowly spiralling.
import * as THREE from 'three';
import { V, col, rng, mesh, tube, instanced, leafGeo, PI2, DUR } from '../common.js';
import { lathe } from '../kit.js';
import { LineBatch } from '../lines.js';
import { chamferBox, brilliant, merge, mat4, moulding, along, corners, curve } from './geo.js';

const CY = 3.4;

// each tier sits further back in the haze, so the nest reads as depth and not as one flat lattice
const HAZE = [1, 0.78, 0.62, 0.5, 0.42, 0.36, 0.32, 0.3];

function dimmer() {
  const cache = new Map();
  return (m, k) => {
    if (k === 1 || m.isShaderMaterial) return m;
    const id = `${m.uuid}|${k}`;
    if (!cache.has(id)) {
      const c = m.clone();
      c.onBeforeCompile = m.onBeforeCompile;
      c.customProgramCacheKey = m.customProgramCacheKey;
      c.color.multiplyScalar(k);
      if (c.envMapIntensity !== undefined) c.envMapIntensity *= k;
      if (c.emissiveIntensity !== undefined) c.emissiveIntensity *= k;
      cache.set(id, c);
    }
    return cache.get(id);
  };
}

// half opening a x b, depth z, rail width w. The first stands just behind the monitor, above the
// desk; the rest hang behind it, and two more stand in front to be flown through.
const FRAMES = [
  ['walnut', 5.25, 3.02, -0.95, 0.33],
  ['ink', 8.1, 5.0, -4.5, 0.50],
  ['marble', 12.4, 7.9, -9, 0.78],
  ['vine', 18.7, 12.2, -15, 1.1],
  ['walnut', 28, 18.8, -22, 1.8],
  ['ink', 42, 29, -31, 2.8],
  ['marble', 63, 44, -42, 4.2],
  ['vine', 94, 67, -56, 6.0],
  ['vine', 13.2, 8.1, 9.5, 0.55],
  ['marble', 7.7, 4.8, 19.5, 0.36],
];

const scale = (paths, w) => paths.map((p) => p.map(([u, v]) => [u * w, v * w]));

// ---- shared ornament shapes, each about one unit across, facing +z ---------------------------
function ornaments() {
  const ball = new THREE.SphereGeometry(1, 12, 8);
  const egg = merge([[ball, mat4(0, 0, 0, 0, 0, 0, 0.26, 0.40, 0.25)]]);
  const shell = new THREE.TorusGeometry(0.39, 0.065, 6, 24, Math.PI * 1.35);
  const dart = new THREE.ConeGeometry(0.075, 0.62, 6);
  const eggFrame = merge([
    [shell, mat4(0, 0.02, 0.02, 0, 0, Math.PI * 0.825, 0.92, 1.2, 1.2)],
    [dart, mat4(0.5, -0.05, 0.02, 0, 0, Math.PI)],
    [ball, mat4(0.5, 0.36, 0.03, 0, 0, 0, 0.1)],
  ]);
  const disc = lathe([[0, 0], [1, 0], [0.98, 0.1], [0.84, 0.17], [0.72, 0.08], [0.58, 0.13], [0, 0.17]], 40);
  const parts = [[disc, mat4(0, 0, 0, Math.PI / 2)], [ball, mat4(0, 0, 0.24, 0, 0, 0, 0.2, 0.2, 0.15)]];
  for (let i = 0; i < 8; i++) {
    const a = (i / 8) * PI2;
    parts.push([ball, mat4(Math.cos(a) * 0.44, Math.sin(a) * 0.44, 0.17, 0, 0, a, 0.27, 0.13, 0.09)]);
    parts.push([ball, mat4(Math.cos(a + PI2 / 16) * 0.56, Math.sin(a + PI2 / 16) * 0.56, 0.12, 0, 0, a + PI2 / 16, 0.2, 0.06, 0.07)]);
  }
  for (let i = 0; i < 24; i++) {
    const a = (i / 24) * PI2;
    parts.push([ball, mat4(Math.cos(a) * 0.9, Math.sin(a) * 0.9, 0.14, 0, 0, 0, 0.05)]);
  }
  const rosette = merge(parts);

  // a shell cartouche for the middle of a marble rail
  const fan = [];
  for (let i = -4; i <= 4; i++) {
    const a = (i / 4) * 1.25;
    const g = tube([V(0, -0.3, 0), V(Math.sin(a) * 0.5, -0.3 + Math.cos(a) * 0.55, 0.2), V(Math.sin(a) * 0.95, -0.3 + Math.cos(a) * 0.95, 0.04)], (u) => 0.03 + 0.085 * Math.sin(u * Math.PI * 0.82), 16, 8);
    fan.push([g]);
    fan.push([ball, mat4(Math.sin(a) * 0.97, -0.3 + Math.cos(a) * 0.97, 0.05, 0, 0, 0, 0.07)]);
  }
  for (const s of [-1, 1]) {
    const pts = [];
    for (let i = 0; i <= 40; i++) {
      const u = i / 40, a = u * Math.PI * 3.2, rad = 0.46 * (1 - u * 0.8);
      pts.push(V(s * (0.82 - Math.cos(a) * rad), -0.3 + Math.sin(a) * rad, 0.06));
    }
    fan.push([tube(pts, (u) => 0.075 * (1 - u * 0.65), 48, 8)]);
  }
  fan.push([ball, mat4(0, -0.28, 0.12, 0, 0, 0, 0.17, 0.15, 0.16)]);
  const cartouche = merge(fan);

  const blossom = [];
  const petal = leafGeo(1, 0.62, 0.55, 8);
  for (let i = 0; i < 6; i++) {
    const m = new THREE.Matrix4().makeRotationZ((i / 6) * PI2).multiply(mat4(0, 0, 0, -Math.PI / 2 + 0.42));
    blossom.push([petal, m]);
  }
  const bloom = merge(blossom);
  const stamens = [[ball, mat4(0, 0, 0.1, 0, 0, 0, 0.16)]];
  for (let i = 0; i < 7; i++) {
    const a = (i / 7) * PI2;
    stamens.push([ball, mat4(Math.cos(a) * 0.24, Math.sin(a) * 0.24, 0.42, 0, 0, 0, 0.055)]);
    stamens.push([tube([V(0, 0, 0.05), V(Math.cos(a) * 0.1, Math.sin(a) * 0.1, 0.28), V(Math.cos(a) * 0.24, Math.sin(a) * 0.24, 0.42)], 0.016, 6, 4)]);
  }
  const heart = merge(stamens);

  const curl = [];
  for (let i = 0; i <= 60; i++) {
    const u = i / 60, a = u * PI2 * 2.6, rad = 0.34 * (1 - u * 0.75);
    curl.push(V(Math.cos(a) * rad - 0.34, Math.sin(a) * rad + u * 0.15, u * 0.9));
  }
  const tendril = tube(curl, (u) => 0.035 * (1 - u * 0.8), 60, 5);

  const dentil = chamferBox(1, 1, 1, 0.16);
  const leaf = leafGeo(1, 0.6, 0.22, 10);
  return { ball, egg, eggFrame, rosette, cartouche, bloom, heart, tendril, dentil, leaf };
}

const put = (g, geo, mat, list) => instanced(g, geo, mat, list);

function walnutFrame(g, a, b, w, M, O) {
  const body = [
    [[0, -0.5], [0, 0.1]],
    curve([0, 0.1], [0.12, 0.2], 'bead', 10),
    [[0.12, 0.1], [0.18, 0.1]],
    curve([0.18, 0.1], [0.46, 0.4], 'cove', 12),
    [[0.46, 0.4], [0.5, 0.4], [0.5, 0.45]],
    curve([0.5, 0.45], [0.86, 0.62], 'bead', 14),
    [[0.86, 0.45], [0.9, 0.36], [0.96, 0.36]],
    curve([0.96, 0.36], [1.0, 0.24], 'round', 5),
    [[1.0, 0.24], [1.0, -0.5]],
  ];
  mesh(g, moulding(a, b, scale(body, w), { tileU: w * 15, tileV: w * 3.6 }), M.walnut, { cast: false });
  const inlay = [curve([0.12, 0.1], [0.18, 0.15], 'bead', 6), curve([0.455, 0.405], [0.515, 0.475], 'bead', 6), curve([0.9, 0.365], [0.945, 0.405], 'bead', 6)];
  mesh(g, moulding(a, b, scale(inlay, w)), M.gold, { cast: false });
  put(g, O.ball, M.gold, along(a, b, 0.06 * w, 0.215 * w, 0.1 * w).map(({ p, q }) => ({ p, q, s: 0.034 * w })));
  const eggs = along(a, b, 0.68 * w, 0.56 * w, 0.3 * w, 0.2 * w).map(({ p, q }) => ({ p, q, s: 0.29 * w }));
  put(g, O.egg, M.walnut, eggs);
  put(g, O.eggFrame, M.gold, eggs);
  // corner blocks, each with a gilt flower
  const block = chamferBox(w * 1.34, w * 1.34, w * 1.05, w * 0.1);
  planarBlock(block, w * 15, w * 3.6);
  const at = corners(a, b, w * 0.5, w * 0.2);
  put(g, block, M.walnut, at.map(({ p }) => ({ p })));
  put(g, O.rosette, M.gold, at.map(({ p }) => ({ p: p.clone().add(V(0, 0, w * 0.52)), s: w * 0.52 })));
}

function planarBlock(geo, su, sv) {
  const uv = geo.attributes.uv, p = geo.attributes.position, n = geo.attributes.normal;
  for (let i = 0; i < uv.count; i++) {
    if (Math.abs(n.getZ(i)) > 0.5) uv.setXY(i, p.getX(i) / su + 0.3, p.getY(i) / sv + 0.4);
    else uv.setXY(i, uv.getX(i) / su, uv.getY(i) / sv);
  }
}

function marbleFrame(g, a, b, w, M, O) {
  const body = [
    [[0, -0.5], [0, 0.16]],
    curve([0, 0.16], [0.07, 0.24], 'round', 5),
    [[0.07, 0.24], [0.19, 0.24]],
    [[0.19, 0.24], [0.2, 0.1], [0.34, 0.1]],
    [[0.34, 0.1], [0.36, 0.3]],
    curve([0.36, 0.3], [0.57, 0.54], 'round', 10),
    [[0.57, 0.54], [0.6, 0.4]],
    [[0.6, 0.4], [0.79, 0.4]],
    curve([0.79, 0.4], [0.95, 0.64], 'ogee', 14),
    [[0.95, 0.64], [1.0, 0.64]],
    [[1.0, 0.64], [1.0, -0.5]],
  ];
  mesh(g, moulding(a, b, scale(body, w), { tileU: w * 13, tileV: w * 3.25 }), M.marble, { cast: false });
  const gilt = [
    curve([0.005, 0.175], [0.04, 0.245], 'bead', 6),
    curve([0.35, 0.3], [0.39, 0.37], 'bead', 6),
    curve([0.565, 0.54], [0.61, 0.59], 'bead', 6),
    curve([0.77, 0.4], [0.82, 0.47], 'bead', 6),
    [[0.952, 0.652], [0.996, 0.652]],
  ];
  mesh(g, moulding(a, b, scale(gilt, w)), M.gold, { cast: false });
  const dentils = along(a, b, 0.265 * w, 0.17 * w, 0.2 * w, 0.2 * w).map(({ p, q }) => ({ p, q, s: [0.11 * w, 0.125 * w, 0.17 * w] }));
  put(g, O.dentil, M.marble, dentils);
  const pearls = along(a, b, 0.695 * w, 0.415 * w, 0.19 * w, 0.15 * w);
  put(g, O.ball, M.gold, pearls.map(({ p, q, i }) => ({ p, q, s: (i % 2 ? 0.037 : 0.068) * w })));
  const eggs = along(a, b, 0.465 * w, 0.46 * w, 0.24 * w, 0.2 * w).map(({ p, q }) => ({ p, q, s: [0.2 * w, 0.2 * w, 0.14 * w] }));
  put(g, O.eggFrame, M.gold, eggs);
  const at = corners(a, b, w * 0.52, w * 0.34);
  const block = chamferBox(w * 1.32, w * 1.32, w * 0.8, w * 0.12);
  planarBlock(block, w * 13, w * 3.25);
  put(g, block, M.marble, at.map(({ p }) => ({ p })));
  put(g, O.rosette, M.gold, at.map(({ p }) => ({ p: p.clone().add(V(0, 0, w * 0.4)), s: w * 0.55 })));
  put(g, O.cartouche, M.gold, [
    { p: V(0, b + w * 0.82, w * 0.55), s: w * 1.05 },
    { p: V(0, -b - w * 0.82, w * 0.55), r: [0, 0, Math.PI], s: w * 1.05 },
  ]);
}

function inkFrame(g, a, b, w, M, O) {
  const body = [
    [[0, -0.3], [0, 0.1]],
    [[0, 0.1], [0.08, 0.2]],
    [[0.08, 0.2], [0.92, 0.2]],
    [[0.92, 0.2], [1.0, 0.1]],
    [[1.0, 0.1], [1.0, -0.3]],
  ];
  // the plate's drawing fills the flat face exactly
  const face = (0.4 + Math.hypot(0.08, 0.1)) * w;
  const geo = moulding(a, b, scale(body, w), { tileU: w * 0.84 * 8, tileV: w * 0.84 });
  const uv = geo.attributes.uv;
  for (let i = 0; i < uv.count; i++) uv.setY(i, uv.getY(i) - face / (w * 0.84));
  mesh(g, geo, M.ink, { cast: false });
  const rails = [curve([0.072, 0.19], [0.112, 0.245], 'bead', 6), curve([0.888, 0.2], [0.928, 0.245], 'bead', 6)];
  mesh(g, moulding(a, b, scale(rails, w)), M.silver, { cast: false });
  mesh(g, moulding(a, b, scale([[[0.002, 0.105], [0.078, 0.2]], [[0.922, 0.2], [0.998, 0.105]]], w)), M.inkLine, { cast: false });
  // a raised brass scale along the outer rail, longer every fifth mark
  put(g, O.dentil, M.gold, along(a, b, 1.07 * w, 0.06 * w, 0.115 * w).map(({ p, q, i, e, o }) => {
    const len = i % 5 ? 0.085 : 0.17;
    return { p: p.clone().addScaledVector(o, (len / 2 - 0.06) * w), q, s: [0.026 * w, len * w, 0.07 * w] };
  }));
  put(g, O.ball, M.silver, along(a, b, 0.5 * w, 0.2 * w, 2.2 * w, 1.0 * w).map(({ p, q }) => ({ p, q, s: [0.05 * w, 0.05 * w, 0.03 * w] })));
  const hub = new THREE.TorusGeometry(1, 0.09, 8, 40);
  const hubs = corners(a, b, w * 0.5, w * 0.24);
  put(g, hub, M.gold, hubs.map(({ p }) => ({ p, s: w * 0.62 })));
  put(g, hub, M.silver, hubs.map(({ p }) => ({ p: p.clone().add(V(0, 0, w * 0.06)), s: w * 0.34 })));
  put(g, O.rosette, M.gold, hubs.map(({ p }) => ({ p, s: w * 0.2 })));
  // construction lines drawn in light around the plate
  const L = new LineBatch();
  const white = col('#cfe4ff', 0.5), blue = col('#4f98ff', 0.42), z = 0.15 * w;
  const A = a + w, B = b + w, off = w * 0.62, lw = w * 0.018;
  for (const s of [-1, 1]) {
    L.seg(V(-A, s * (B + off), z), V(A, s * (B + off), z), white, lw);
    L.seg(V(s * (A + off), -B, z), V(s * (A + off), B, z), white, lw);
    for (const t of [-1, -0.5, 0, 0.5, 1]) {
      L.seg(V(t * A, s * (B + w * 0.12), z), V(t * A, s * (B + off * 1.35), z), blue, lw * 0.7);
      L.seg(V(s * (A + w * 0.12), t * B, z), V(s * (A + off * 1.35), t * B, z), blue, lw * 0.7);
    }
    for (const t of [-1, 1]) {
      // arrow heads
      L.seg(V(t * A, s * (B + off), z), V(t * (A - w * 0.34), s * (B + off + w * 0.11), z), white, lw);
      L.seg(V(t * A, s * (B + off), z), V(t * (A - w * 0.34), s * (B + off - w * 0.11), z), white, lw);
      L.circle(V(t * A, s * B, z), w * 1.15, blue, lw * 0.6, 'z', 72);
      L.circle(V(t * A, s * B, z), w * 0.85, white, lw * 0.5, 'z', 6, 0, PI2);
    }
  }
  L.seg(V(-A - w * 1.6, -B - w * 1.6 * (B / A), 0), V(-A - w * 0.1, -B - w * 0.1 * (B / A), 0), blue, lw * 0.6);
  L.seg(V(A + w * 1.6, B + w * 1.6 * (B / A), 0), V(A + w * 0.1, B + w * 0.1 * (B / A), 0), blue, lw * 0.6);
  L.build(g, { wave: 0.7, cycles: 18, minPx: 0.9, maxPx: 2.4 });
}

function vineFrame(g, a, b, w, M, O, seed) {
  const R = rng(seed);
  const A = a + w * 0.5, B = b + w * 0.5;
  const loop = new THREE.CatmullRomCurve3([
    V(-A + w, -B, 0), V(0, -B, 0), V(A - w, -B, 0), V(A, -B + w, 0), V(A, 0, 0), V(A, B - w, 0),
    V(A - w, B, 0), V(0, B, 0), V(-A + w, B, 0), V(-A, B - w, 0), V(-A, 0, 0), V(-A, -B + w, 0),
  ], true, 'centripetal');
  const length = loop.getLength();
  const Z = V(0, 0, 1);
  const frameAt = (u) => {
    const p = loop.getPointAt(u), e = loop.getTangentAt(u);
    return { p, e, o: V(e.y, -e.x, 0).normalize() };
  };
  const strand = (radius, turns, phase, thick, mat, radial, wobble) => {
    const n = Math.round(length / (w * 0.22));
    const pts = [];
    for (let i = 0; i < n; i++) {
      const u = i / n, { p, o } = frameAt(u);
      const th = u * PI2 * turns + phase;
      const r = w * radius * (1 + wobble * Math.sin(u * PI2 * turns * 2.7 + phase * 3));
      pts.push(p.addScaledVector(o, Math.cos(th) * r).addScaledVector(Z, Math.sin(th) * r));
    }
    const path = new THREE.CatmullRomCurve3(pts, true);
    const geo = tube(path, (u) => w * thick * (1 + 0.22 * Math.sin(u * PI2 * turns * 6.3 + phase) + 0.1 * Math.sin(u * PI2 * turns * 17)), n * 2, radial);
    const uv = geo.attributes.uv;
    for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * Math.round(length / (w * 4)), uv.getY(i));
    mesh(g, geo, mat, { cast: false });
  };
  const turns = Math.round(length / (w * 4.2));
  strand(0.27, turns, 0, 0.17, M.bark, 9, 0.2);
  strand(0.30, turns, PI2 / 3, 0.13, M.bark, 8, 0.3);
  strand(0.33, turns, (PI2 / 3) * 2, 0.10, M.bark, 7, 0.35);
  strand(0.52, turns + 3, 1.4, 0.028, M.sap, 5, 0.25);

  const Y = V(0, 0, 1), q0 = new THREE.Quaternion(), q1 = new THREE.Quaternion();
  const leaves = [];
  const count = Math.round(length / (w * 0.17));
  for (let i = 0; i < count; i++) {
    const u = (i + R() * 0.8) / count, { p, e, o } = frameAt(u % 1);
    const th = R() * PI2, r = w * (0.25 + R() * 0.3);
    p.addScaledVector(o, Math.cos(th) * r).addScaledVector(Z, Math.sin(th) * r * 0.8);
    const dir = o.clone().multiplyScalar(Math.cos(th)).addScaledVector(Z, 0.35 + Math.abs(Math.sin(th)) * 0.6).addScaledVector(e, (R() - 0.5) * 1.7).normalize();
    q0.setFromUnitVectors(Y, dir);
    q1.setFromAxisAngle(dir, (R() - 0.5) * 1.6);
    // turn the blade's face to the viewer before the small random roll
    const up = V(0, 1, 0).applyQuaternion(q0), face = Z.clone().addScaledVector(dir, -dir.z).normalize();
    const roll = Math.atan2(up.clone().cross(face).dot(dir), up.dot(face));
    const q = q1.clone().multiply(new THREE.Quaternion().setFromAxisAngle(dir, roll)).multiply(q0.clone());
    leaves.push({ p, q, s: w * (0.32 + R() * R() * 0.62) });
  }
  put(g, O.leaf, M.leaf, leaves);

  const flowers = [], curls = [], buds = [];
  const every = Math.round(length / (w * 2.7));
  for (let i = 0; i < every; i++) {
    const u = (i + 0.2 + R() * 0.6) / every, { p, o } = frameAt(u % 1);
    p.addScaledVector(o, (R() - 0.5) * w * 0.7).addScaledVector(Z, w * (0.48 + R() * 0.2));
    const q = new THREE.Quaternion().setFromEuler(new THREE.Euler((R() - 0.5) * 0.9, (R() - 0.5) * 0.9, R() * 6));
    flowers.push({ p, q, s: w * (0.2 + R() * 0.17) });
    for (let k = 0; k < 4; k++) {
      const v = frameAt((u + (R() - 0.5) * 0.03 + 0.5 / every + 1) % 1);
      buds.push({ p: v.p.addScaledVector(v.o, (R() - 0.5) * w * 1.1).addScaledVector(Z, w * (0.25 + R() * 0.35)), s: w * (0.025 + R() * 0.035) });
    }
  }
  for (let i = 0; i < every * 3; i++) {
    const { p, o } = frameAt(R());
    const side = R() < 0.5 ? -1 : 1;
    const dir = o.clone().multiplyScalar(side).addScaledVector(Z, 0.5).normalize();
    curls.push({ p: p.addScaledVector(o, side * w * 0.3), q: new THREE.Quaternion().setFromUnitVectors(Z, dir), s: w * (0.5 + R() * 0.5) });
  }
  put(g, O.bloom, M.petal, flowers);
  put(g, O.heart, M.amber, flowers);
  put(g, O.tendril, M.sap, curls);
  put(g, O.ball, M.amber, buds);
  // coiled knots at the corners, each holding a seed of light
  const knot = new THREE.TorusKnotGeometry(0.55, 0.12, 120, 8, 3, 4);
  const at = corners(a, b, w * 0.5, w * 0.2);
  put(g, knot, M.bark, at.map(({ p }) => ({ p, s: w })));
  put(g, brilliant(1), M.amber, at.map(({ p }) => ({ p: p.clone().add(V(0, 0, w * 0.12)), r: [Math.PI / 2, 0, 0], s: w * 0.3 })));
}

export function buildFrames(scene, M) {
  const O = ornaments();
  const dim = dimmer();
  const list = FRAMES.map(([kind, a, b, z, w], i) => {
    const g = new THREE.Group();
    g.position.set(0, CY, z);
    scene.add(g);
    if (kind === 'walnut') walnutFrame(g, a, b, w, M, O);
    else if (kind === 'marble') marbleFrame(g, a, b, w, M, O);
    else if (kind === 'ink') inkFrame(g, a, b, w, M, O);
    else vineFrame(g, a, b, w, M, O, 900 + i);
    const k = z > 0 ? 0.8 : HAZE[Math.min(i, HAZE.length - 1)];
    g.traverse((o) => {
      o.receiveShadow = false; // far from every caster, and the soft shadows are dear
      if (o.isMesh) o.material = dim(o.material, k);
    });
    return { g, i, z };
  });
  const update = (t) => {
    const ph = (t / DUR) * PI2;
    // the swirl: each deeper frame turns a little further, then the whole spiral unwinds
    const swirl = Math.sin(((t - 29.0) / DUR) * PI2 * 3);
    for (const { g, i, z } of list) {
      const front = z > 0;
      const depth = front ? 1.2 : i;
      const room = i === 0 ? 0.12 : 1; // the first stands close above the desk
      g.rotation.z = (front ? -1 : 1) * room * (0.017 * depth * swirl + 0.012 * Math.sin(ph * 7 - i * 0.7));
      g.position.z = z + (i === 0 ? 0.04 : 0.16) * Math.sin(ph * 9 + i * 0.9);
    }
  };
  return { update };
}
