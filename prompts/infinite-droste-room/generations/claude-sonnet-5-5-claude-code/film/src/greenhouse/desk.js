// The bench top and everything on it, on the coordinates every room shares (layout.js).
import * as THREE from 'three';
import { V, col, rng, mesh, roundedBox, tube, bend, liquid, steam, canvasTexture, PI2 } from '../common.js';
import { SCREEN, DESK, KB, KEYS, MUG, LAMP, MOUSE, screenZ } from '../layout.js';
import { lathe, planarUV } from '../kit.js';
import { UP, random, aim, euler, matrix, blade, pipe, paint, bumpy, noise3, grid, scroll, smooth, lerp, Swarm } from './lib.js';

const WHITE = col('#ffffff');
const CZ = (DESK.z0 + DESK.z1) / 2;

// footprints of the things standing on the bench, so nothing grows through them
export function occupied(x, z, pad = 0) {
  if (Math.abs(x - KB.cx) < KB.w / 2 + 0.24 + pad && Math.abs(z - KB.cz) < KB.d / 2 + 0.24 + pad) return true;
  for (const [cx, cz, r] of [[MUG.x, MUG.z, 0.74], [LAMP.base.x, LAMP.base.z, 1.05], [6.75, 3.4, 0.95], [MOUSE.x + 0.05, MOUSE.z + 0.05, 0.55], [0, -0.85, 0.45]]) {
    if (Math.hypot(x - cx, z - cz) < r + pad) return true;
  }
  if (Math.abs(x + 7.35) < 1.35 + pad && Math.abs(z - 3.0) < 1.05 + pad) return true;
  if (Math.abs(x + 4.95) < 1.2 + pad && Math.abs(z - 3.6) < 0.88 + pad) return true;
  return false;
}

// ---- the slab itself ---------------------------------------------------------------------------
function slabTop(scene, M, G) {
  const field = M.T.field;
  const { x0, x1, z0, z1, thick } = DESK;
  const edge = (x, z) => Math.min(x - x0, x1 - x, z - z0, z1 - z);
  const height = (x, z) => {
    const d = edge(x, z);
    let y = -0.085 * field.core(x, z) - 0.022 * field.wide(x, z) + 0.034 * smooth(0.2, 0.85, field.moss(x, z))
      + (noise3(x * 1.7, 0.3, z * 1.7) - 0.5) * 0.024 + (noise3(x * 8, 1.7, z * 8) - 0.5) * 0.008;
    if (d < 0.3) y -= Math.pow(1 - d / 0.3, 2) * (0.035 + 0.14 * smooth(0.52, 0.82, noise3(x * 2.6, 4.1, z * 2.6)));
    return y;
  };
  const warp = (x, z) => {
    const k = (v) => Math.max(0, 1 - v / 0.35);
    return [
      x + (k(x - x0) - k(x1 - x)) * (noise3(z * 3.1, 2.2, 7.7) - 0.4) * 0.17,
      z + (k(z - z0) - k(z1 - z)) * (noise3(x * 3.1, 5.2, 1.7) - 0.4) * 0.17,
    ];
  };
  const NX = 300, NZ = 135;
  const top = grid(NZ, NX, (v, u) => {
    const gx = lerp(x0, x1, u), gz = lerp(z0, z1, v);
    const [x, z] = warp(gx, gz);
    const shade = 1 - 0.55 * field.core(gx, gz);
    return { x, y: height(gx, gz), z, u: u, v: v, c: [shade, shade, shade] };
  });
  mesh(scene, top, M.desk, { cast: true });

  // broken stone faces round the edge
  const ring = [];
  const side = (n, at) => { for (let i = 0; i < n; i++) ring.push(at(i / n)); };
  side(240, (t) => [lerp(x0, x1, t), z1]);
  side(110, (t) => [x1, lerp(z1, z0, t)]);
  side(240, (t) => [lerp(x1, x0, t), z0]);
  side(110, (t) => [x0, lerp(z0, z1, t)]);
  ring.push(ring[0]);
  let run = 0;
  const along = ring.map((p, i) => { if (i) run += Math.hypot(p[0] - ring[i - 1][0], p[1] - ring[i - 1][1]); return run; });
  const face = grid(10, ring.length - 1, (v, u) => {
    const i = Math.round(u * (ring.length - 1));
    const [gx, gz] = ring[i];
    const [wx, wz] = warp(gx, gz);
    const yTop = height(gx, gz), y = lerp(yTop, -thick - 0.02, v);
    const ox = (gx === x1 ? 1 : 0) - (gx === x0 ? 1 : 0), oz = (gz === z1 ? 1 : 0) - (gz === z0 ? 1 : 0);
    const b = Math.sin(v * Math.PI) * ((noise3(along[i] * 2.3, v * 4, 0.5) - 0.42) * 0.24 + (noise3(along[i] * 9, v * 14, 3) - 0.5) * 0.07);
    const damp = smooth(0.5, 0.75, noise3(along[i] * 1.3, v * 2, 9)) * (1 - v * 0.6);
    return { x: wx + ox * b, y, z: wz + oz * b, u: along[i] * 0.23, v: y * 0.5, c: [lerp(0.8, 0.3, damp), lerp(0.85, 0.75, damp), lerp(0.85, 0.2, damp)] };
  });
  mesh(scene, face, M.rock);
  G.batch.add(M.rock, planarUV(roundedBox(x1 - x0 - 0.5, 0.1, z1 - z0 - 0.5, 0.03), 0.23, 0.4), { p: [0, -thick - 0.01, CZ], color: col('#606060') });
  return height;
}

function growBench(M, G, height) {
  const R = random(77);
  const field = M.T.field;
  const { x0, x1, z0, z1, thick } = DESK;
  // moss where the texture says moss is, standing proud of it
  for (let i = 0, n = 0; i < 90000 && n < 5200; i++) {
    const x = R(x0 + 0.08, x1 - 0.08), z = R(z0 + 0.08, z1 - 0.06);
    const m = field.moss(x, z);
    if (R() > (m - 0.28) * 1.5 || occupied(x, z, 0.02)) continue;
    G.tuft(V(x, height(x, z) - 0.008, z), R(0.035, 0.085) * (0.6 + m * 0.6));
    n++;
  }
  // thick pads of it
  for (let i = 0, n = 0; i < 6000 && n < 150; i++) {
    const x = R(x0 + 0.3, x1 - 0.3), z = R(z0 + 0.3, z1 - 0.2);
    const r = R(0.1, 0.3);
    if (field.moss(x, z) < 0.62 || occupied(x, z, r)) continue;
    G.cushion(V(x, height(x, z) - 0.025, z), r, r * R(0.3, 0.55), Math.round(r * 90));
    if (R() < 0.16) G.mushrooms(V(x + r * 0.7, height(x, z), z), 3 + R.int(6), r, R(0.09, 0.2), R.pick(['#37ffc0', '#37ffc0', '#7dffb0', '#46d8ff', '#ffc86a']), { ground: height });
    n++;
  }
  // moss curtains and trailing stems over the front and side edges
  for (let i = 0; i < 240; i++) {
    const front = i < 190;
    const x = front ? R(x0, x1) : R.chance(0.5) ? x0 : x1, z = front ? z1 : R(z0, z1);
    const s = R(0.05, 0.12);
    G.tuft(V(x + (front ? 0 : Math.sign(x) * 0.02), height(x, z) - R(0, 0.25), z + (front ? 0.02 : 0)), s, null, V(front ? 0 : Math.sign(x), 0.2, front ? 1 : 0).normalize());
  }
  for (let i = 0; i < 17; i++) {
    const x = -8.6 + i * 1.08 + R(-0.35, 0.35);
    const len = R(0.7, 2.6) * (i % 4 === 1 ? 1.7 : 1);
    const y = height(x, z1 - 0.2);
    G.vine([V(x, y + 0.02, z1 - R(0.4, 1.2)), V(x + R(-0.2, 0.2), y + 0.06, z1 + 0.04), V(x + R(-0.3, 0.3), -len * 0.5, z1 + R(0.14, 0.3)), V(x + R(-0.5, 0.5), -len, z1 + R(0.02, 0.22))],
      R(0.022, 0.04), { type: 'heart', every: 0.2, size: 0.25, tendrils: 2, face: V(0, 0.15, 1), outward: (p, s) => V(s, -0.35, 0.3) });
  }
  // creeping stems across the top, in from the edges
  for (let v = 0; v < 18; v++) {
    const side = v % 2 ? 1 : -1;
    let x = side * R(6.2, 8.9), z = R(z0 + 0.2, z1 - 0.2), a = Math.atan2(R(-1, 1), -side);
    const pts = [];
    for (let i = 0; i < 8; i++) {
      pts.push(V(x, height(x, z) + R(0.03, 0.09), z));
      a += R(-0.8, 0.8);
      x += Math.cos(a) * 0.52; z += Math.sin(a) * 0.52;
      x = Math.max(x0 + 0.1, Math.min(x1 - 0.1, x)); z = Math.max(z0 + 0.1, Math.min(z1 - 0.1, z));
      if (occupied(x, z, 0.1)) { x += side * 0.6; z += z > CZ ? 0.35 : -0.35; }
    }
    G.vine(pts, R(0.022, 0.05), { type: 'heart', every: 0.24, size: 0.26, tendrils: 2, face: V(0, 1, 0.25), up: 0.9, dew: 0.25, glow: v % 3 !== 0 });
  }
  // fallen petals
  const petal = blade({ len: 1, wid: 0.7, shape: (u) => Math.pow(Math.sin(Math.PI * Math.pow(u, 0.9)), 0.6), cup: 0.35, arch: 0.08, droop: -0.12, segU: 7, segV: 4, cell: [0.253, 0.003, 0.244, 0.244] });
  const fallen = new Swarm(petal, M.petal);
  for (let i = 0; i < 150; i++) {
    const near = i < 70;
    const x = near ? R(-4.4, 4.2) : R(x0 + 0.3, x1 - 0.3), z = near ? R(0.3, 5.2) : R(z0 + 0.3, z1 - 0.2);
    if (occupied(x, z, 0.02)) continue;
    fallen.add(V(x, height(x, z) + 0.016, z), euler(R(-0.2, 0.2), R(0, 6.28), R(-0.2, 0.2)), R(0.09, 0.2), col(R.pick(['#ffffff', '#ffe0f0', '#e8e0ff']), R(0.7, 1.05)));
  }
  fallen.build(G.scene);
  // beads of water standing on the stone
  for (let i = 0, n = 0; i < 4000 && n < 520; i++) {
    const x = R(x0 + 0.2, x1 - 0.2), z = R(z0 + 0.2, z1 - 0.1);
    if (field.moss(x, z) > 0.25 || occupied(x, z, 0.02)) continue;
    const s = Math.pow(R(), 3) * 0.04 + 0.009;
    G.drop(V(x, height(x, z) + s * 0.3, z), s);
    n++;
  }
}

// ---- cast-iron bench frame ----------------------------------------------------------------------
function frame(M, G) {
  const R = random(5);
  const B = G.batch;
  const { thick, floor } = DESK;
  const iron = (pts, r, segs = 40) => B.add(M.iron, pipe(pts, r, segs, 10, { vScale: 0.5 }));
  const X = V(1, 0, 0), Z = V(0, 0, 1);
  for (const sx of [-1, 1]) {
    const x = sx * 8.05;
    for (const [z, sz] of [[-1.75, -1], [4.55, 1]]) {
      iron([V(x, -thick - 0.1, z - sz * 0.1), V(x + sx * 0.3, -1.5, z + sz * 0.28), V(x - sx * 0.14, -3.6, z - sz * 0.06), V(x - sx * 0.05, -6.0, z + sz * 0.06), V(x + sx * 0.4, floor + 0.24, z + sz * 0.42), V(x + sx * 0.7, floor + 0.14, z + sz * 0.52), V(x + sx * 0.66, floor + 0.42, z + sz * 0.5)], (u) => 0.19 - 0.09 * Math.sin(u * Math.PI) * 0.6, 70);
      B.add(M.iron, lathe([[0, 0], [0.34, 0], [0.3, 0.09], [0.17, 0.14], [0, 0.14]], 24), { p: [x + sx * 0.62, floor, z + sz * 0.5] });
      for (const [y, r] of [[-1.05, 0.25], [-5.25, 0.22]]) B.add(M.bronze, new THREE.TorusGeometry(r * 0.8, 0.055, 8, 24), { p: [x, y, z], r: [Math.PI / 2, 0, 0] });
    }
    // scrolls and braces filling each end
    for (const [cy, cz, r, a0, dir] of [[-1.9, 0.0, 0.85, 2.2, 1], [-1.9, 2.8, 0.85, 1.0, -1], [-3.9, 1.4, 1.1, -1.57, 1], [-3.9, 1.4, 1.1, 1.57, 1]]) {
      iron(scroll(V(x, cy, cz), V(0, 0, dir), UP, r, a0, 1.5, 56), (u) => 0.085 * (1 - u * 0.6), 80);
      B.add(M.bronze, new THREE.SphereGeometry(0.09, 12, 8), { p: scroll(V(x, cy, cz), V(0, 0, dir), UP, r, a0, 1.5, 56)[56] });
    }
    iron([V(x, -1.05, -1.75), V(x, -0.95, 1.4), V(x, -1.05, 4.55)], 0.08, 20);
    iron([V(x, -5.25, -1.75), V(x, -5.25, 4.55)], 0.09, 4);
    for (let i = 0; i < 9; i++) B.add(M.bronze, new THREE.SphereGeometry(0.07, 8, 6), { p: [x + sx * 0.05, -1.0, -1.35 + i * 0.69] });
  }
  // front apron: a run of scrolls under the top
  for (let i = -6; i <= 6; i++) {
    const x = i * 1.22;
    for (const s of [-1, 1]) iron(scroll(V(x + s * 0.3, -1.02, 4.62), V(-s, 0, 0), UP, 0.28, -0.3, 1.5, 36), (u) => 0.036 * (1 - u * 0.5), 44);
    B.add(M.bronze, new THREE.SphereGeometry(0.075, 10, 8), { p: [x, -0.8, 4.66] });
  }
  iron([V(-8.0, -0.68, 4.6), V(8.0, -0.68, 4.6)], 0.06, 4);
  iron([V(-8.0, -1.38, 4.6), V(8.0, -1.38, 4.6)], 0.05, 4);
  // slatted lower shelf
  for (let i = 0; i < 9; i++) B.add(M.wood, planarUV(roundedBox(16.0, 0.12, 0.52, 0.03), 0.18, 0.8, R(0, 1), R(0, 1)), { p: [0, -5.1, -1.55 + i * 0.73], color: col('#ffffff', R(0.55, 1.0)) });
}

// ---- monitor -------------------------------------------------------------------------------------
const HW = SCREEN.w / 2, HH = SCREEN.h / 2, CY = SCREEN.cy;
/** Point at fraction u round the screen, `m` outside the glass, with its outward normal. */
function rim(u, m) {
  const W = 2 * (HW + m), H = 2 * (HH + m);
  let d = (((u % 1) + 1) % 1) * 2 * (W + H);
  if (d < W) return [-W / 2 + d, CY - H / 2, 0, -1];
  d -= W;
  if (d < H) return [W / 2, CY - H / 2 + d, 1, 0];
  d -= H;
  if (d < W) return [W / 2 - d, CY + H / 2, 0, 1];
  d -= W;
  return [-W / 2, CY + H / 2 - d, -1, 0];
}
const outwardFrom = (p) => {
  const dx = Math.abs(p.x) - HW, dy = Math.abs(p.y - CY) - HH;
  return dx > dy ? V(Math.sign(p.x), 0, 0) : V(0, Math.sign(p.y - CY), 0);
};

function monitor(M, G, height) {
  const R = random(311);
  const B = G.batch;
  const bar = (w, h, d, x, y, z, mat, color) => {
    const g = roundedBox(w, h, d, Math.min(0.045, d / 3), 3, w > 1 ? 40 : 1);
    g.translate(x, y, z);
    B.add(mat, bend(g), { color });
  };
  // iron surround, with a bronze fillet and bead against the glass
  for (const [t, d, z, m, grow] of [[0.2, 0.32, -0.09, M.iron, 0.02], [0.045, 0.1, 0.075, M.bronze, 0.0], [0.05, 0.08, 0.07, M.bronze, 0.19]]) {
    for (const s of [1, -1]) {
      bar(SCREEN.w + 2 * (t + grow), t, d, 0, CY + s * (HH + grow + t / 2), z, m);
      bar(t, SCREEN.h + 2 * grow, d, s * (HW + grow + t / 2), CY, z, m);
    }
  }
  const back = roundedBox(SCREEN.w + 0.36, SCREEN.h + 0.36, 0.12, 0.04, 2, 40);
  back.translate(0, CY, -0.3);
  B.add(M.iron, bend(back), { color: col('#505050') });
  for (let i = 0; i < 74; i++) {
    const [x, y] = rim(i / 74 + 0.004, 0.12);
    B.add(M.bronze, new THREE.SphereGeometry(0.036, 10, 8), { p: [x, y, screenZ(x) + 0.085], cast: false });
  }
  // cresting: mirrored scrolls and finials along the top, brackets at the corners
  const X = V(1, 0, 0);
  const ribbon = (pts, r) => B.add(M.iron, pipe(pts, (u) => r * (1 - u * 0.55), 60, 8, { vScale: 0.7 }));
  for (const s of [-1, 1]) {
    ribbon(scroll(V(s * 0.62, 6.27, -0.05), V(-s, 0, 0), UP, 0.46, -1.2, 1.6, 48), 0.05);
    ribbon(scroll(V(s * 1.62, 6.1, -0.05), V(-s, 0, 0), UP, 0.3, -1.6, 1.5, 40), 0.038);
    ribbon([V(s * 0.9, 5.88, -0.05), V(s * 1.9, 6.0, -0.05), V(s * 2.9, 5.84, -0.03), V(s * 3.55, 5.86, 0.12)], 0.045);
    ribbon(scroll(V(s * 4.55, 6.05, 0.16), V(-s, 0, 0), UP, 0.34, -1.4, 1.5, 40), 0.045);
    ribbon(scroll(V(s * 4.62, 0.98, 0.16), V(-s, 0, 0), V(0, -1, 0), 0.34, -1.4, 1.5, 40), 0.045);
    B.add(M.bronze, new THREE.SphereGeometry(0.1, 16, 12), { p: [s * 4.32, 5.9, screenZ(4) + 0.08] });
    B.add(M.bronze, new THREE.SphereGeometry(0.1, 16, 12), { p: [s * 4.32, 0.9, screenZ(4) + 0.08] });
  }
  B.add(M.bronze, lathe([[0, 0], [0.16, 0.02], [0.07, 0.1], [0.13, 0.22], [0.09, 0.36], [0.02, 0.44], [0.035, 0.52], [0, 0.6]], 20), { p: [0, 5.82, -0.05] });

  // driftwood and living stems wound round the frame, always outside the glass
  for (let k = 0; k < 3; k++) {
    const pts = [];
    const from = [0.0, 0.34, 0.68][k], span = [0.46, 0.42, 0.44][k];
    for (let i = 0; i <= 44; i++) {
      const u = from + (i / 44) * span, a = (i / 44) * PI2 * 4.5 + k * 2;
      const [x, y, nx, ny] = rim(u, 0.4);
      const o = Math.cos(a) * 0.09;
      pts.push(V(x + nx * o, y + ny * o, screenZ(x) - 0.06 + Math.sin(a) * 0.16));
    }
    B.add(M.root, pipe(pts, (u) => 0.035 + 0.07 * Math.sin(Math.PI * Math.min(0.98, u * 0.9 + 0.05)), 220, 8, { uScale: 1, vScale: 0.8 }));
  }
  for (let k = 0; k < 4; k++) {
    const pts = [];
    for (let i = 0; i <= 38; i++) {
      const u = k * 0.25 + (i / 38) * 0.3, a = (i / 38) * PI2 * 6 + k * 1.7;
      const [x, y, nx, ny] = rim(u, 0.47);
      const o = Math.cos(a) * 0.1;
      pts.push(V(x + nx * o, y + ny * o, screenZ(x) + 0.02 + Math.sin(a) * 0.2));
    }
    G.vine(pts, 0.032, { type: 'heart', every: 0.17, size: 0.27, tendrils: 4, face: V(0, 0.25, 1), taper: 0.5, dew: 0.4, outward: (p) => outwardFrom(p).multiplyScalar(R(0.4, 1)).add(V(R(-0.25, 0.25) * (Math.abs(p.y - CY) > HH + 0.2 ? 1 : 0), R(-0.2, 0.2) * (Math.abs(p.x) > HW + 0.2 ? 1 : 0), R(0, 0.3))) });
  }
  // hanging strands beside the glass, ending in lit buds
  for (let i = 0; i < 12; i++) {
    const s = i % 2 ? 1 : -1;
    const x = s * R(4.55, 5.1), y = CY + HH + R(0.1, 0.45), len = R(0.9, 3.0);
    G.vine([V(x - s * 0.3, y + 0.05, 0.05), V(x + s * 0.06, y - len * 0.3, 0.14), V(x - s * 0.03, y - len * 0.72, 0.1), V(x + s * R(0, 0.1), y - len, 0.14)], 0.016, { type: 'heart', every: 0.19, size: 0.19, tendrils: 1, face: V(0, 0.2, 1), outward: (p, k) => V(k * 0.55 + s * 0.5, -0.5, 0.25) });
  }
  // moss along the top, fungi on the roots
  for (let i = 0; i < 46; i++) {
    const x = R(-4.35, 4.35);
    if (Math.abs(x) < 0.3) continue;
    G.cushion(V(x, CY + HH + 0.17, screenZ(x) - 0.08), R(0.09, 0.24), R(0.04, 0.09), 22);
  }
  for (const s of [-1, 1]) {
    // fungi on the stone under each corner of the frame
    G.mushrooms(V(s * 4.55, 0, 0.5), 12, 0.34, 0.3, '#37ffc0', { ground: height });
    G.mushrooms(V(s * 3.4, 0, 0.4), 6, 0.22, 0.18, '#7dffb0', { ground: height });
    G.mushrooms(V(s * 4.5, 3.2 + s * 0.9, 0.28), 5, 0.1, 0.12, '#46d8ff', { lean: 1.4 });
  }

  // blooms at the corners: orchids on one diagonal, glass crystal on the other
  const zc = screenZ(HW);
  G.spike('moth', [V(-4.35, 5.5, zc), V(-5.0, 6.35, 0.45), V(-4.45, 6.85, 0.55), V(-3.2, 6.75, 0.6), V(-2.4, 6.35, 0.7)], { size: 0.62, blooms: 6, buds: 4, face: V(0.12, -0.05, 1) });
  G.orchid('moth', V(-4.78, 5.82, zc + 0.34), V(0.2, 0.05, 1), 0.82);
  G.spike('cattleya', [V(4.3, 1.1, zc), V(5.1, 1.35, 0.5), V(5.45, 2.05, 0.65), V(5.2, 2.75, 0.75)], { size: 0.66, blooms: 3, buds: 3, face: V(-0.25, 0.15, 1) });
  G.orchid('cattleya', V(4.7, 1.0, zc + 0.42), V(-0.2, 0.2, 1), 0.86);
  for (const [x, y, s] of [[4.66, 5.98, 0.68], [5.2, 5.42, 0.46], [3.98, 6.2, 0.38]]) {
    G.batch.add(M.stem, pipe([V(4.32, 5.88, zc), V((x + 4.32) / 2, y - 0.2, zc), V(x, y, zc + 0.12)], 0.022, 12, 5));
    G.crystal(V(x, y, zc + 0.14), V(-0.2, 0.0, 1), s, col('#ffffff'));
  }
  for (const [x, y, s] of [[-4.68, 1.04, 0.62], [-5.18, 1.52, 0.4]]) {
    G.batch.add(M.stem, pipe([V(x + 0.3, height(x + 0.3, 0.35), 0.35), V(x - 0.06, y * 0.62, zc + 0.14), V(x, y, zc + 0.28)], 0.026, 14, 5));
    for (let i = 0; i < 6; i++) G.leaf('lance', V(x + 0.3 + R(-0.1, 0.1), 0.02, 0.35), V(R(-1, 0.6), R(0.5, 1.2), R(-0.3, 1)), R(0.34, 0.62), null, { face: V(0, 1, 0.4) });
    G.crystal(V(x, y, zc + 0.3), V(0.2, 0.35, 1), s, col('#ffc8ec'));
  }
  for (const [x, y] of [[-4.5, 5.8], [4.5, 5.8], [-4.55, 1.0], [4.55, 1.0]]) {
    for (let i = 0; i < 11; i++) G.leaf(R.chance(0.6) ? 'heart' : 'strap', V(x + R(-0.15, 0.15), y + R(-0.15, 0.15), 0.1), V(Math.sign(x) * R(0.2, 1), Math.sign(y - CY) * R(-0.1, 1), R(0, 0.4)), R(0.35, 0.62), null, { face: V(R(-0.3, 0.3), 0.3, 1) });
  }

  // the stand: three twisted roots rising out of the stone
  for (const [x, z, s] of [[-0.75, -0.7, -1], [0.7, -0.85, 1], [0.05, -1.25, 0.2]]) {
    const pts = [];
    for (let i = 0; i <= 10; i++) {
      const u = i / 10;
      pts.push(V(lerp(x, -s * 0.3, u) + Math.sin(u * 7 + x * 3) * 0.14, u * 1.0 - 0.02, lerp(z, -0.52, u) + Math.cos(u * 6 + z) * 0.1));
    }
    B.add(M.root, bumpy(pipe(pts, (u) => 0.26 - 0.12 * Math.sin(u * Math.PI * 0.9), 40, 14, { uScale: 1, vScale: 0.7 }), (p) => (noise3(p.x * 7, p.y * 7, p.z * 7) - 0.5) * 0.07));
    for (let k = 0; k < 3; k++) {
      const a = Math.atan2(z + 0.8, x) + (k - 1) * 0.8;
      B.add(M.root, pipe([V(x, 0.14, z), V(x + Math.cos(a) * 0.4, 0.07, z + Math.sin(a) * 0.35), V(x + Math.cos(a) * 0.85 + R(-0.2, 0.2), -0.02, z + Math.sin(a) * 0.7 + R(-0.2, 0.2))], (u) => 0.1 * (1 - u * 0.85), 18, 8, { vScale: 0.8 }));
    }
    G.vine(Array.from({ length: 12 }, (_, i) => { const u = i / 11, a = u * 9 + x * 4; return V(lerp(x, -s * 0.3, u) + Math.cos(a) * 0.29, u * 1.05, lerp(z, -0.52, u) + Math.sin(a) * 0.29); }), 0.026, { every: 0.2, size: 0.22, tendrils: 2 });
  }
  G.cushion(V(0, 1.0, -0.4), 0.55, 0.14, 60);
  G.mushrooms(V(0.62, 0.02, -0.32), 11, 0.32, 0.24, '#37ffc0');
  G.mushrooms(V(-0.95, 0.02, -0.5), 8, 0.28, 0.19, '#ffc86a');
}

// ---- keyboard: wet river stones, each one wound with glowing vine --------------------------------
const CAP_H = 0.17, CAP_Y = KB.caseTop + 0.12;
const dome = (k, x, z) => 0.022 * Math.max(0, 1 - Math.pow((2 * x) / k.w, 2)) * Math.max(0, 1 - Math.pow((2 * z) / k.d, 2));

function keyboard(scene, M, G) {
  const R = random(55);
  const B = G.batch;
  const w = KB.w + 0.34, d = KB.d + 0.34;
  B.add(M.wood, planarUV(roundedBox(w, KB.caseTop, d, 0.1, 4), 0.3, 0.9), { p: [KB.cx, KB.caseTop / 2, KB.cz], color: col('#6a5040') });
  for (const [bw, bd, x, z] of [[w, 0.13, 0, -d / 2 + 0.065], [w, 0.13, 0, d / 2 - 0.065], [0.13, d - 0.2, -w / 2 + 0.065, 0], [0.13, d - 0.2, w / 2 - 0.065, 0]]) {
    B.add(M.wood, planarUV(roundedBox(bw, 0.12, bd, 0.05, 3), 0.35, 1.4, x, z), { p: [KB.cx + x, KB.caseTop + 0.04, KB.cz + z], color: col('#c09878') });
  }
  // the bed under the keys: cold light coming up through wet moss
  const bed = grid(40, 120, (v, u) => {
    const x = KB.cx + (u - 0.5) * (KB.w + 0.02), z = KB.cz + (v - 0.5) * (KB.d + 0.02);
    const n = noise3(x * 4.3, 1.5, z * 4.3), f = noise3(x * 15, 3.5, z * 15);
    const g = smooth(0.42, 0.8, n) * (0.35 + f);
    return { x, y: KB.caseTop + 0.004, z, u, v, c: [0.004 + 0.02 * g, 0.03 + 0.62 * g, 0.025 + 0.42 * g] };
  });
  mesh(scene, bed, M.glow, { cast: false, receive: false });

  const tones = ['#e8f4ee', '#c4dce4', '#acc8b8', '#f4f4e4', '#b8c4d8', '#d4e4d0', '#98b0b0'];
  KEYS.forEach((k, n) => {
    const g = roundedBox(k.w - 0.012, CAP_H, k.d - 0.012, 0.07, 5, Math.max(3, Math.round(k.w * 10)));
    const p = g.attributes.position;
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i), y = p.getY(i), z = p.getZ(i);
      const rise = (y + CAP_H / 2) / CAP_H;
      const taper = 1 - 0.1 * rise * rise;
      const lump = (noise3(x * 11 + n * 3.1, y * 11, z * 11 + n) - 0.5) * 0.02 * (rise > 0.9 ? 0.3 : 1);
      p.setXYZ(i, x * taper + lump, y + (rise > 0.75 ? dome(k, x, z) : 0) + lump * 0.25, z * taper + lump);
    }
    g.computeVertexNormals();
    planarUV(g, 0.5, 0.5, R(0, 1), R(0, 1));
    B.add(M.stone, g, { p: [k.x, CAP_Y, k.z], color: col(R.pick(tones), R(1.35, 2.1)) });
  });

  // legends cut into the crown of each stone, glowing from within
  const cols = 8, cw = 256, ch = 224;
  const SUB = { 1: '!', 2: '@', 3: '#', 4: '$', 5: '%', 6: '^', 7: '&', 8: '*', 9: '(', 0: ')', '-': '_', '=': '+', '[': '{', ']': '}', '\\': '|', ';': ':', "'": '"', ',': '<', '.': '>', '/': '?' };
  const atlas = canvasTexture(cols * cw, 8 * ch, (g) => {
    g.fillStyle = '#fff'; g.textAlign = 'center'; g.textBaseline = 'middle';
    KEYS.forEach((k, i) => {
      const x = (i % cols) * cw + cw / 2, y = Math.floor(i / cols) * ch + ch / 2;
      const font = (px) => `600 ${px}px "Segoe UI", "DejaVu Sans", Arial, sans-serif`;
      g.shadowColor = 'rgba(255,255,255,0.8)'; g.shadowBlur = 14;
      if (SUB[k.label]) {
        g.font = font(64); g.fillText(SUB[k.label], x - 30, y - 38);
        g.font = font(82); g.fillText(k.label, x - 30, y + 44);
      } else {
        g.font = font(k.label.length > 1 ? 60 : 108);
        g.fillText(k.label, x, y);
      }
    });
  });
  const pos = [], uv = [], idx = [];
  const NU = 8, NV = 6, hw = 0.15, hd = 0.132;
  KEYS.forEach((k, i) => {
    const o = pos.length / 3, cu = (i % cols) / cols, cv = 1 - Math.floor(i / cols) / 8;
    for (let b = 0; b <= NV; b++) {
      for (let a = 0; a <= NU; a++) {
        const x = -hw + (2 * hw * a) / NU, z = -hd + (2 * hd * b) / NV;
        pos.push(k.x + x * (k.label.length > 1 && k.w < 0.5 ? 0.86 : 1), CAP_Y + CAP_H / 2 + dome(k, x, z) + 0.009, k.z + z);
        uv.push(cu + a / NU / cols, cv - b / NV / 8);
      }
    }
    for (let b = 0; b < NV; b++) {
      for (let a = 0; a < NU; a++) {
        const p = o + b * (NU + 1) + a, q = p + NU + 1;
        idx.push(p, q, p + 1, q, q + 1, p + 1);
      }
    }
  });
  const legends = new THREE.BufferGeometry();
  legends.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  legends.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  legends.setIndex(idx);
  mesh(scene, legends, new THREE.MeshBasicMaterial({ color: col('#b0ffe4', 3.2), map: atlas, transparent: true, depthWrite: false, fog: false }), { cast: false, receive: false });

  // a vine round every cap, in the gaps, with leaflets
  KEYS.forEach((k, n) => {
    const hx = k.w / 2 + 0.012, hz = k.d / 2 + 0.012, r = 0.06;
    const pts = [];
    const corners = [[hx - r, hz - r, 0], [-hx + r, hz - r, 90], [-hx + r, -hz + r, 180], [hx - r, -hz + r, 270]];
    const phase = R(0, 6.28), over = R.chance(0.42) ? R.int(4) : -1;
    corners.forEach(([cx, cz, a0], c) => {
      for (let s = 0; s <= 3; s++) {
        const a = ((a0 + s * 30) * Math.PI) / 180;
        let x = cx + Math.cos(a) * r, z = cz + Math.sin(a) * r;
        let y = CAP_Y - 0.01 + Math.sin(pts.length * 0.9 + phase) * 0.045;
        // here and there the stem climbs up over a corner of the stone
        if (c === over && (s === 1 || s === 2)) { x *= 0.86; z *= 0.8; y = CAP_Y + CAP_H / 2 + 0.018; }
        pts.push(V(k.x + x, y, k.z + z));
      }
    });
    const curve = new THREE.CatmullRomCurve3(pts, true);
    B.add(M.keyVine, pipe(curve, 0.013, Math.round(40 + k.w * 30), 5, { vScale: 2.2, closed: true }), { cast: false });
    const leaves = 2 + R.int(3 + (k.w > 0.5 ? 4 : 0));
    for (let i = 0; i < leaves; i++) {
      const u = R(), p = curve.getPointAt(u), t = curve.getTangentAt(u);
      const out = V(t.z, 0.0, -t.x).normalize().multiplyScalar(R.chance(0.5) ? 1 : -1);
      out.y = R(0.25, 1.0);
      const s = R(0.055, 0.12);
      G.leaf('heartKey', p, out, s, null, { face: V(R(-0.3, 0.3), 1, R(-0.2, 0.5)) });
      if (R() < 0.18) G.drop(p.clone().add(V(0, 0.016, 0)), R(0.008, 0.016));
    }
    if (R() < 0.35) G.tendril(curve.getPointAt(R()), V(R(-1, 1), R(0.5, 1.4), R(-0.4, 0.8)).normalize(), R(0.12, 0.22), 0.04, R(2, 3), true);
  });
  // moss packed between the stones and creeping over the rim
  for (let i = 0; i < 900; i++) {
    const k = R.pick(KEYS);
    const along = R(-0.5, 0.5), edge = R.chance(0.5) ? 1 : -1;
    const x = R.chance(0.6) ? k.x + along * k.w : k.x + edge * (k.w / 2 + 0.026);
    const z = x === k.x + along * k.w ? k.z + edge * (k.d / 2 + 0.026) : k.z + along * k.d;
    G.tuft(V(x, KB.caseTop + R(0, 0.05), z), R(0.022, 0.048));
  }
  for (let i = 0; i < 700; i++) {
    const t = R(), long = R.chance(KB.w / (KB.w + KB.d)), s = R.chance(0.5) ? 1 : -1;
    const x = KB.cx + (long ? (t - 0.5) * w : s * (w / 2 - R(-0.02, 0.1))), z = KB.cz + (long ? s * (d / 2 - R(-0.02, 0.1)) : (t - 0.5) * d);
    if (noise3(x * 2.2, 0.7, z * 2.2) < 0.47) continue;
    G.tuft(V(x, KB.caseTop + 0.09, z), R(0.025, 0.065));
  }
  // orchids and toadstools coming up between the keys
  for (const [x, z, s, kind] of [
    [-3.55, 1.62, 0.34, 'moth'], [-3.25, 1.5, 0.2, 'moth'], [2.95, 1.55, 0.36, 'cattleya'], [2.62, 1.46, 0.2, 'moth'], [-3.62, 3.75, 0.26, 'ghost'], [3.05, 3.9, 0.24, 'moth'],
    [-1.15, 1.5, 0.17, 'moth'], [1.1, 1.48, 0.2, 'ghost'], [-2.3, 1.52, 0.15, 'cattleya'], [0.2, 1.47, 0.13, 'moth'], [3.0, 2.7, 0.2, 'cattleya'], [-3.65, 2.55, 0.22, 'cattleya'],
  ]) {
    const at = V(x, 0.32 + s * 0.55, z);
    B.add(M.stem, pipe([V(x, 0.18, z - 0.05), V(x - 0.03, 0.24 + s * 0.4, z - 0.09), at], 0.012, 12, 5), { cast: false });
    G.orchid(kind, at, V(x * -0.06, 0.75, 0.75), s);
    for (let i = 0; i < 4; i++) G.leaf('lance', V(x, 0.2, z - 0.04), V(R(-1, 1), R(0.2, 0.8), R(-1, 0.4)), R(0.18, 0.34), null, { face: V(0, 1, 0.3) });
  }
  G.mushrooms(V(KB.cx - w / 2 - 0.04, 0.0, KB.cz - 0.55), 9, 0.2, 0.17, '#37ffc0');
  G.mushrooms(V(KB.cx + w / 2 + 0.02, 0.0, KB.cz + 0.8), 8, 0.18, 0.15, '#46d8ff');
  G.mushrooms(V(KB.cx + 1.3, KB.caseTop + 0.08, KB.cz - d / 2 + 0.06), 6, 0.12, 0.1, '#7dffb0');
  // roots running off the back of the board
  for (let i = 0; i < 7; i++) {
    const x = KB.cx + R(-3, 3);
    G.vine([V(x, KB.caseTop + 0.06, KB.cz - d / 2 + 0.08), V(x + R(-0.4, 0.4), 0.1, KB.cz - d / 2 - 0.35), V(x + R(-0.9, 0.9), 0.04, KB.cz - d / 2 - R(0.9, 1.7))], 0.02, { every: 0.17, size: 0.18, tendrils: 2, face: V(0, 1, 0.3), up: 0.8 });
  }
}

// ---- a snail, where the mouse was ------------------------------------------------------------------
function snail(M, G, height) {
  const B = G.batch;
  const root = matrix(V(MOUSE.x + 0.08, height(MOUSE.x, MOUSE.z) - 0.005, MOUSE.z + 0.05), euler(0, 3.55, 0), 1);
  const put = (mat, geo, color, m = new THREE.Matrix4(), cast = true) => B.add(mat, geo, { m: root.clone().multiply(m), color, cast });
  // shell: a logarithmic spiral, banded and ridged with growth lines
  const TURNS = 3.4, RMAX = 0.25;
  const shell = grid(260, 26, (u, v) => {
    const th = u * TURNS * PI2, g = Math.exp((u - 1) * TURNS * 0.72);
    const ang = th - TURNS * PI2 - Math.PI / 2, ph = v * PI2;
    const ridge = 1 + 0.035 * Math.pow(Math.abs(Math.sin(th * 21)), 6) + 0.012 * Math.sin(th * 57);
    const R = RMAX * g, r = R * 0.66 * ridge;
    const band = smooth(0.55, 0.9, Math.sin(ph * 3 + 0.4)) + 0.6 * smooth(0.75, 0.95, Math.sin(ph * 7 + 1.3));
    const streak = noise3(th * 5, 2.2, 0.4);
    const c = col('#c89048').lerp(col('#3a1a08'), Math.min(1, band * 0.85)).lerp(col('#e8d4a0'), smooth(0.62, 0.85, streak) * 0.4);
    c.multiplyScalar(0.75 + 0.35 * Math.sin(th * 21) ** 2);
    return {
      x: Math.cos(ang) * (R + Math.cos(ph) * r), y: Math.sin(ang) * (R + Math.cos(ph) * r), z: Math.sin(ph) * r * 1.05 + (1 - g) * 0.13,
      u, v, c: [c.r, c.g, c.b],
    };
  });
  put(M.gloss, shell, null, matrix(V(-0.04, RMAX * 1.62, 0), euler(-0.14, 0, 0.12), 1));
  const flesh = (pts, r, color) => put(M.gloss, bumpy(pipe(pts, r, 40, 12, { cap: true }), (p) => (noise3(p.x * 38, p.y * 38, p.z * 38) - 0.5) * 0.014), color);
  const tan = col('#8a7452');
  flesh([V(-0.46, 0.012, 0.02), V(-0.2, 0.05, 0), V(0.05, 0.085, 0), V(0.27, 0.08, 0), V(0.42, 0.13, 0), V(0.47, 0.2, 0)], (u) => 0.016 + 0.075 * Math.pow(Math.sin(Math.PI * Math.min(0.93, u * 0.95)), 0.7), tan);
  for (const s of [-1, 1]) {
    flesh([V(0.45, 0.2, s * 0.025), V(0.56, 0.32, s * 0.07), V(0.66, 0.4, s * 0.11)], (u) => 0.022 - 0.01 * u, tan);
    put(M.gloss, new THREE.SphereGeometry(0.024, 12, 8), col('#0a0806'), matrix(V(0.665, 0.408, s * 0.112)));
    flesh([V(0.49, 0.15, s * 0.03), V(0.57, 0.14, s * 0.07)], (u) => 0.013 - 0.007 * u, tan);
  }
  const trail = grid(60, 4, (u, v) => {
    const x = -0.42 - u * 1.4, z = Math.sin(u * 4.2) * 0.22 * u + (v - 0.5) * 0.14 * (1 - u * 0.5);
    const p = V(x, 0, z).applyMatrix4(root);
    return { x: p.x, y: height(p.x, p.z) + 0.012, z: p.z, u, v };
  });
  B.add(M.lens, trail, { cast: false, receive: false });
  G.cushion(V(MOUSE.x - 0.12, height(MOUSE.x, MOUSE.z) - 0.04, MOUSE.z + 0.45), 0.2, 0.08, 40);
  G.mushrooms(V(MOUSE.x + 0.45, 0, MOUSE.z + 0.45), 7, 0.17, 0.15, '#ffc86a', { ground: height });
}

// ---- crystal chalice of glowing nectar --------------------------------------------------------------
function chalice(scene, M, G) {
  const B = G.batch;
  const at = [MUG.x, 0.03, MUG.z];
  const profile = [[0, 0.02], [0.5, 0.02], [0.53, 0.05], [0.42, 0.09], [0.16, 0.14], [0.09, 0.26], [0.15, 0.34], [0.09, 0.42], [0.13, 0.5], [0.4, 0.6], [0.6, 0.78], [0.68, 1.02], [0.665, 1.34], [0.645, 1.36], [0.62, 1.34], [0.625, 1.04], [0.55, 0.82], [0.36, 0.67], [0, 0.62]];
  const cup = lathe(profile, 18).toNonIndexed();
  cup.computeVertexNormals();
  const m = mesh(scene, cup, M.cut, { p: at, cast: false });
  m.renderOrder = 4;
  B.add(M.bronze, new THREE.TorusGeometry(0.655, 0.018, 8, 72), { p: [MUG.x, 1.37, MUG.z], r: [Math.PI / 2, 0, 0] });
  B.add(M.bronze, new THREE.TorusGeometry(0.16, 0.022, 8, 40), { p: [MUG.x, 0.37, MUG.z], r: [Math.PI / 2, 0, 0] });
  for (let i = 0; i < 12; i++) {
    const a = (i / 12) * PI2;
    B.add(M.bronze, pipe([V(0.5, 0.055, 0), V(0.3, 0.12, 0.04), V(0.13, 0.17, 0)], (u) => 0.012 * (1 - u * 0.5), 10, 5), { p: at, r: [0, a, 0], cast: false });
  }
  liquid(scene, { x: MUG.x, y: 1.17, z: MUG.z, r: 0.61, a: '#043830', b: '#7affd8', glow: 1.5 });
  const R = random(8);
  for (let i = 0; i < 70; i++) {
    const a = R(0, PI2), r = 0.6 - R() * R() * 0.5;
    G.drop(V(MUG.x + Math.cos(a) * r, 1.172, MUG.z + Math.sin(a) * r), R(0.006, 0.022));
  }
  steam(scene, { x: MUG.x, y: 1.28, z: MUG.z, color: '#6affd8', k: 0.9, height: 2.6, width: 0.8, opacity: 0.26, count: 4, seed: 44 });
  G.vine(Array.from({ length: 12 }, (_, i) => { const u = i / 11, a = u * 8 + 1; return V(MUG.x + Math.cos(a) * lerp(0.62, 0.2, smooth(0, 0.35, u)), 0.04 + u * 0.55, MUG.z + Math.sin(a) * lerp(0.62, 0.2, smooth(0, 0.35, u))); }), 0.018, { every: 0.17, size: 0.18, tendrils: 3 });
  for (const [dx, dz, s] of [[0.95, -0.5, 0.42], [1.25, -0.2, 0.26], [0.72, -0.82, 0.24]]) {
    const p = V(MUG.x + dx, 0.2 + s * 0.35, MUG.z + dz);
    B.add(M.stem, pipe([V(p.x, 0, p.z - 0.1), V(p.x - 0.05, p.y * 0.6, p.z - 0.15), p], 0.02, 10, 5));
    G.crystal(p, V(-0.2, 0.8, 0.7), s, col('#ffffff'));
    for (let i = 0; i < 5; i++) G.leaf('lance', V(p.x, 0.02, p.z - 0.1), V(R(-1, 1), R(0.4, 1.1), R(-1, 1)), R(0.35, 0.6), null, { face: V(0, 1, 0.3) });
  }
}

// ---- clumps of glass flowers rooted in the moss ----------------------------------------------------
function crystalBeds(M, G, height) {
  const R = random(57);
  for (const [cx, cz, tint, blooms] of [
    [5.15, 4.25, '#ffffff', [[0, 0, 0.46, 0.62], [0.52, -0.25, 0.31, 0.42], [-0.36, 0.2, 0.27, 0.28], [0.2, 0.4, 0.2, 0.2]]],
    [-3.85, 1.25, '#e4ccff', [[0, 0, 0.42, 0.56], [-0.42, 0.2, 0.29, 0.34], [0.3, 0.28, 0.21, 0.2]]],
  ]) {
    G.cushion(V(cx, height(cx, cz), cz), 0.5, 0.1, 46);
    for (const [dx, dz, size, tall] of blooms) {
      const x = cx + dx, z = cz + dz, y = height(x, z);
      const head = V(x + R(-0.06, 0.06), y + tall, z + R(-0.05, 0.05));
      G.batch.add(M.stem, pipe([V(x, y, z - 0.06), V(x - 0.04, y + tall * 0.6, z - 0.1), head], 0.018, 10, 5));
      G.crystal(head, V(R(-0.35, 0.2), 1, R(0.12, 0.45)), size, col(tint));
      for (let i = 0; i < 4; i++) G.leaf('lance', V(x, y + 0.02, z), V(R(-1, 1), R(0.5, 1.1), R(-1, 1)), R(0.26, 0.46), null, { face: V(0, 1, 0.3) });
    }
  }
}

// ---- the lamp: wrought iron, climbed by ivy, carrying a leaded-glass bell -----------------------------
function lamp(scene, M, G) {
  const B = G.batch;
  const { base, elbow, head } = LAMP;
  const R = random(19);
  const at = [base.x, 0, base.z];
  B.add(M.iron, lathe([[0, 0.01], [0.9, 0.01], [0.95, 0.06], [0.88, 0.13], [0.62, 0.17], [0.55, 0.24], [0.28, 0.3], [0.2, 0.46], [0.14, 0.52], [0.17, 0.62], [0, 0.66]], 48), { p: at });
  const petalIron = blade({ len: 0.78, wid: 0.42, shape: (u) => Math.pow(Math.sin(Math.PI * (0.12 + 0.88 * u)), 0.7), fold: 0.3, arch: 0.12, droop: 0.1, segU: 9, segV: 4 });
  for (let i = 0; i < 9; i++) {
    const a = (i / 9) * PI2;
    B.add(M.bronze, petalIron, { p: V(base.x + Math.cos(a) * 0.26, 0.19, base.z + Math.sin(a) * 0.26), q: aim(V(Math.cos(a), -0.1, Math.sin(a))) });
  }
  B.add(M.bronze, new THREE.TorusGeometry(0.91, 0.028, 8, 72), { p: [base.x, 0.1, base.z], r: [Math.PI / 2, 0, 0] });
  const stem = new THREE.CatmullRomCurve3([V(base.x, 0.55, base.z), V(base.x - 0.42, 1.8, base.z - 0.2), elbow.clone(), V(-6.65, 5.0, 0.42), V(-6.0, 6.05, 0.74), V(head.x - 0.12, 6.15, head.z - 0.02), V(head.x + 0.0, 5.72, head.z + 0.03)]);
  B.add(M.iron, pipe(stem, (u) => 0.12 - 0.055 * u, 160, 12, { vScale: 0.6 }));
  for (const u of [0.02, 0.22, 0.43, 0.62, 0.8]) {
    const p = stem.getPointAt(u), t = stem.getTangentAt(u);
    B.add(M.bronze, new THREE.TorusGeometry(0.13 - 0.05 * u, 0.034, 8, 24), { p, q: new THREE.Quaternion().setFromUnitVectors(V(0, 0, 1), t) });
  }
  for (const [c, ex, r, a0] of [[V(-6.2, 4.35, 0.42), V(1, 0, 0), 0.55, 2.4], [V(-6.45, 2.5, 0.3), V(1, 0, 0), 0.4, 3.4], [V(-5.75, 5.55, 0.8), V(1, 0, 0), 0.34, 1.7]]) {
    B.add(M.iron, pipe(scroll(c, ex, UP, r, a0, 1.6, 44), (u) => 0.04 * (1 - u * 0.5), 60, 6));
  }
  // ivy up the iron
  for (let k = 0; k < 2; k++) {
    const frames = stem.computeFrenetFrames(60, false);
    const pts = [];
    for (let i = 0; i <= 44; i++) {
      const u = (i / 44) * 0.86, j = Math.round(u * 60), a = u * 38 + k * Math.PI;
      pts.push(stem.getPointAt(u).addScaledVector(frames.normals[j], Math.cos(a) * 0.17).addScaledVector(frames.binormals[j], Math.sin(a) * 0.17));
    }
    G.vine(pts, 0.026, { type: 'heart', every: k ? 0.2 : 0.3, size: 0.36, tendrils: 5, face: V(0.1, 0.35, 1), dew: 0.3, segs: 200 });
  }
  G.spike('ghost', [V(-6.6, 4.6, 0.55), V(-7.35, 4.9, 1.0), V(-7.6, 4.35, 1.25), V(-7.5, 3.6, 1.35)], { size: 0.5, blooms: 4, buds: 3, face: V(0.2, 0.1, 1), r: 0.018 });

  // leaded-glass bell, tipped toward the desk
  const dir = LAMP.aim.clone().sub(head).normalize();
  const q = new THREE.Quaternion().setFromUnitVectors(V(0, -1, 0), dir);
  const profile = [[0.13, 0.04], [0.3, 0.0], [0.52, -0.1], [0.72, -0.24], [0.88, -0.42], [0.98, -0.62], [1.04, -0.8], [1.12, -0.93], [1.2, -1.02]];
  const shade = lathe(profile, 96);
  const p = shade.attributes.position;
  for (let i = 0; i < p.count; i++) {
    const y = p.getY(i), a = Math.atan2(p.getZ(i), p.getX(i));
    const scallop = smooth(0.7, 1.02, -y);
    p.setY(i, y - scallop * 0.1 * Math.abs(Math.sin(a * 8)));
  }
  shade.computeVertexNormals();
  const S = 0.92;
  const m = mesh(scene, shade, M.leaded, { p: head, cast: false, receive: false });
  m.quaternion.copy(q);
  m.scale.setScalar(S);
  const local = (x, y, z) => V(x, y, z).multiplyScalar(S).applyQuaternion(q).add(head);
  B.add(M.bronze, lathe([[0, 0.34], [0.03, 0.3], [0.08, 0.24], [0.05, 0.18], [0.12, 0.12], [0.18, 0.04], [0.14, 0.0], [0, 0.0]], 24), { p: head, q, s: S, cast: false });
  const hang = new THREE.Vector3();
  for (let i = 0; i < 32; i++) {
    const a = ((i + 0.5) / 32) * PI2, y = -1.02 - 0.1 * Math.abs(Math.sin(a * 8));
    hang.copy(local(Math.cos(a) * 1.2, y, Math.sin(a) * 1.2));
    const len = 0.07 + 0.1 * Math.abs(Math.sin(a * 8));
    B.add(M.brass, pipe([hang, hang.clone().add(V(0, -len, 0))], 0.004, 2, 4), { cast: false });
    B.add(M.glow, new THREE.OctahedronGeometry(0.035, 0), { p: hang.clone().add(V(0, -len - 0.04, 0)), s: [0.8, 1.5, 0.8], color: col(R.pick(['#ffb050', '#ff7a30', '#8affc8']), 0.9), cast: false });
  }
  for (let i = 0; i < 97; i += 1) {
    if (i >= 96) break;
    const a0 = (i / 96) * PI2, a1 = ((i + 1) / 96) * PI2;
    const at0 = local(Math.cos(a0) * 1.2, -1.02 - 0.1 * Math.abs(Math.sin(a0 * 8)), Math.sin(a0) * 1.2), at1 = local(Math.cos(a1) * 1.2, -1.02 - 0.1 * Math.abs(Math.sin(a1 * 8)), Math.sin(a1) * 1.2);
    B.add(M.bronze, pipe([at0, at1], 0.018, 1, 6), { cast: false });
  }
  B.add(M.glow, new THREE.SphereGeometry(0.2, 24, 16), { p: local(0, -0.55, 0), color: col('#ffd9a0', 5), cast: false, receive: false });
  return { dir };
}

// ---- books, a cloche, a field journal --------------------------------------------------------------
function library(scene, M, G, height) {
  const B = G.batch;
  const R = random(23);
  let y = height(-7.35, 3.0);
  const covers = ['#47190f', '#12382c', '#2a1a3a'];
  [[2.5, 0.44, 1.8, 0.12], [2.15, 0.36, 1.58, -0.24], [1.72, 0.38, 1.34, 0.22]].forEach(([w, h, d, rot], i) => {
    const root = matrix(V(-7.35, y + h / 2, 3.0), euler(0, rot, 0), 1);
    const put = (mat, geo, color, m) => B.add(mat, geo, { m: root.clone().multiply(m), color });
    for (const s of [1, -1]) put(M.leather, planarUV(roundedBox(w, 0.06, d, 0.025), 1.2, 1.2), col(covers[i], 1.5), matrix(V(0, s * (h / 2 - 0.03), 0)));
    put(M.paper, roundedBox(w - 0.16, h - 0.11, d - 0.13, 0.02), col('#b8a478'), matrix(V(0.05, 0, -0.02)));
    for (let k = 1; k < 9; k++) put(M.paper, new THREE.BoxGeometry(w - 0.15, 0.003, d - 0.12), col('#6a5a3a'), matrix(V(0.05, -h / 2 + 0.055 + (k / 9) * (h - 0.11), -0.02)));
    put(M.leather, roundedBox(w, h, 0.09, 0.04), col(covers[i], 1.5), matrix(V(0, 0, d / 2 - 0.045)));
    const label = mesh(scene, new THREE.PlaneGeometry(w * 0.92, h * 0.86), new THREE.MeshStandardMaterial({ map: M.T.spines[i], roughness: 0.55 }), { cast: false });
    label.applyMatrix4(root.clone().multiply(matrix(V(0, 0, d / 2 + 0.002))));
    for (const sx of [-1, 1]) for (const sz of [-1, 1]) put(M.brass, roundedBox(0.2, 0.014, 0.2, 0.006), WHITE, matrix(V(sx * (w / 2 - 0.09), h / 2 + 0.002, sz * (d / 2 - 0.09))));
    y += h;
  });
  // moss taking the top one, ivy down its side
  for (let i = 0; i < 26; i++) {
    const a = R(0, PI2), rad = R(0.62, 0.86);
    G.cushion(V(-7.35 + Math.cos(a) * rad * 0.9, y - 0.03, 3.0 + Math.sin(a) * rad * 0.66), R(0.07, 0.17), R(0.03, 0.08), 16);
  }
  G.vine([V(-7.0, y + 0.02, 2.5), V(-6.35, y + 0.02, 3.2), V(-6.05, y - 0.5, 3.7), V(-6.25, y - 1.0, 4.1), V(-6.4, 0.05, 4.7)], 0.024, { every: 0.18, size: 0.24, face: V(0, 0.6, 1), dew: 0.3 });
  G.mushrooms(V(-8.45, 0.0, 3.95), 10, 0.34, 0.24, '#37ffc0', { ground: height });
  G.mushrooms(V(-6.55, y - 0.75, 3.55), 5, 0.08, 0.12, '#7dffb0', { lean: 1.2 });

  // glass cloche with a little world under it
  const c = V(-7.3, y, 2.95);
  B.add(M.wood, lathe([[0, 0], [0.74, 0], [0.76, 0.05], [0.68, 0.09], [0, 0.09]], 48), { p: c, color: col('#b88a66') });
  G.cushion(V(c.x, c.y + 0.07, c.z), 0.46, 0.18, 90);
  G.spike('ghost', [V(c.x - 0.05, c.y + 0.15, c.z), V(c.x - 0.14, c.y + 0.7, c.z), V(c.x + 0.06, c.y + 0.98, c.z + 0.08), V(c.x + 0.24, c.y + 0.82, c.z + 0.14)], { size: 0.34, blooms: 3, buds: 2, r: 0.012, face: V(0.15, 0.1, 1), dew: false });
  for (let i = 0; i < 7; i++) G.leaf('lance', V(c.x, c.y + 0.2, c.z), V(R(-1, 1), R(0.3, 1), R(-0.6, 1)), R(0.24, 0.42), null, { face: V(0, 1, 0.3) });
  G.mushrooms(V(c.x + 0.24, c.y + 0.2, c.z + 0.18), 6, 0.1, 0.16, '#46d8ff');
  G.mushrooms(V(c.x - 0.26, c.y + 0.18, c.z + 0.16), 4, 0.08, 0.12, '#37ffc0');
  const bell = mesh(scene, lathe([[0.64, 0.09], [0.645, 0.16], [0.63, 0.85], [0.57, 1.08], [0.44, 1.26], [0.24, 1.37], [0.08, 1.4], [0.06, 1.46], [0.1, 1.52], [0.06, 1.58], [0, 1.59]], 64), M.glass, { p: c, cast: false });
  bell.renderOrder = 4;
  B.add(M.bronze, new THREE.TorusGeometry(0.645, 0.022, 8, 64), { p: [c.x, c.y + 0.11, c.z], r: [Math.PI / 2, 0, 0] });

  // field journal, open
  const J = matrix(V(-4.92, height(-4.9, 3.6) + 0.005, 3.62), euler(0, 0.2, 0), 1);
  const put = (mat, geo, color, m = new THREE.Matrix4(), o = {}) => B.add(mat, geo, { m: J.clone().multiply(m), color, ...o });
  put(M.leather, planarUV(roundedBox(2.34, 0.055, 1.66, 0.025), 1.2, 1.2), col('#2c150c', 1.6), matrix(V(0, 0.028, 0)));
  const lift = (u) => 0.062 + 0.095 * Math.sin(Math.PI * Math.min(1, u * 1.6) * 0.5) * (1 - 0.55 * u);
  for (const side of [-1, 1]) {
    const leaf = grid(24, 24, (v, u) => {
      const s = side < 0 ? 1 - u : u;
      return { x: side * (0.012 + s * 1.09), y: lift(s) + 0.012 * Math.max(0, s - 0.8) * Math.max(0, v - 0.7) * 20, z: (v - 0.5) * 1.55, u: u, v: 1 - v };
    });
    const pm = mesh(scene, leaf, new THREE.MeshStandardMaterial({ map: M.T.journal[side < 0 ? 0 : 1], roughness: 0.82, side: THREE.DoubleSide }), { cast: false });
    pm.applyMatrix4(J);
    for (let k = 1; k <= 6; k++) {
      const under = grid(1, 24, (v, u) => ({ x: side * (0.012 + u * (1.09 + k * 0.004)), y: lift(u) - 0.008 * k - v * 0.005, z: 0.776 + k * 0.004, u, v }));
      put(M.paper, under, col(k % 2 ? '#c0ac80' : '#8a7650'), new THREE.Matrix4(), { cast: false });
    }
  }
  put(M.soft, pipe([V(0.02, 0.13, -0.8), V(0.06, 0.16, -0.2), V(0.03, 0.15, 0.5), V(0.2, 0.08, 0.92), V(0.34, 0.012, 1.08)], 0.014, 30, 5), col('#7a1424'));
  // dip pen laid across the right-hand page
  const pen = matrix(V(0.58, 0.19, 0.18), euler(0, 0.9, -0.03), 1);
  put(M.gloss, lathe([[0, -0.5], [0.014, -0.49], [0.04, -0.2], [0.045, 0.12], [0.03, 0.2], [0, 0.2]], 20), col('#2a1006'), pen.clone().multiply(matrix(undefined, euler(0, 0, Math.PI / 2))));
  put(M.brass, new THREE.CylinderGeometry(0.036, 0.034, 0.14, 20), WHITE, pen.clone().multiply(matrix(V(-0.27, 0, 0), euler(0, 0, Math.PI / 2))));
  put(M.brass, lathe([[0, 0], [0.03, 0.0], [0.022, 0.08], [0.003, 0.17], [0, 0.17]], 8), WHITE, pen.clone().multiply(matrix(V(-0.34, 0, 0), euler(0, 0, Math.PI / 2), [1, 1, 0.45])));
  // magnifying glass, a pressed frond and a petal
  const mg = V(-0.72, 0.19, 0.5);
  put(M.brass, new THREE.TorusGeometry(0.27, 0.028, 12, 56), WHITE, matrix(mg, euler(Math.PI / 2 - 0.08, 0, 0)));
  put(M.lens, new THREE.SphereGeometry(0.265, 40, 16), WHITE, matrix(mg, euler(-0.08, 0, 0), [1, 0.13, 1]), { cast: false });
  put(M.wood, lathe([[0, 0], [0.036, 0.02], [0.05, 0.28], [0.042, 0.44], [0, 0.47]], 20), col('#7a4a30'), matrix(V(mg.x - 0.2, 0.18, mg.z + 0.19), euler(Math.PI / 2, 0, 0.8)));
  const press = V(-0.55, 0.175, -0.3).applyMatrix4(J);
  G.frond(press, press.clone().add(V(0.35, 0.02, -0.1)), press.clone().add(V(0.7, 0.0, 0.12)), { size: 0.17, pairs: 11, droopy: 0.0, curlTip: false, color: () => col('#b89858', 0.8) });
}

// ---- potted moth orchid, front right ----------------------------------------------------------------
export function pot(G, M, p, r, h, { color, soil = true, tag } = {}) {
  const B = G.batch;
  const R = G.R;
  const wall = [[0, 0], [r * 0.72, 0], [r * 0.76, h * 0.04], [r * 0.97, h * 0.82], [r * 1.08, h * 0.83], [r * 1.1, h * 0.97], [r * 1.04, h], [r * 0.94, h * 0.98], [r * 0.9, h * 0.86], [r * 0.86, h * 0.8]];
  const geo = lathe(wall, 26);
  const uv = geo.attributes.uv, pa = geo.attributes.position;
  for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * Math.max(1, Math.round(r * 3)), pa.getY(i) / h);
  B.add(M.terracotta, geo, { p, color: color || col('#ffffff', R(0.7, 1.15)), r: [0, R(0, 6.28), 0] });
  if (soil) B.add(M.root, new THREE.CircleGeometry(r * 0.9, 32).rotateX(-Math.PI / 2), { p: [p.x, p.y + h * 0.84, p.z], color: col('#302018'), cast: false });
  if (tag) {
    const a = R(-0.7, 0.7), at = V(p.x + Math.sin(a) * r * 0.7, p.y + h * 1.12, p.z + Math.cos(a) * r * 0.7);
    B.add(M.paper, new THREE.BoxGeometry(r * 0.1, h * 0.5, 0.012), { p: [at.x, at.y - h * 0.12, at.z - 0.008], r: [0, a, 0], color: col('#8a7a58') });
    const m = mesh(G.scene, new THREE.PlaneGeometry(r * 0.52, r * 0.38), new THREE.MeshStandardMaterial({ map: tag, roughness: 0.8, side: THREE.DoubleSide }), { p: [at.x, at.y + h * 0.1, at.z], r: [-0.1, a, R(-0.12, 0.12)], cast: false });
    m.receiveShadow = true;
  }
}

function barkChips(G, M, p, r, n) {
  const R = G.R;
  for (let i = 0; i < n; i++) {
    const a = R(0, PI2), d = Math.sqrt(R()) * r;
    G.batch.add(M.root, roundedBox(R(0.05, 0.16), R(0.03, 0.07), R(0.04, 0.12), 0.012, 1), { p: [p.x + Math.cos(a) * d, p.y + R(-0.02, 0.05), p.z + Math.sin(a) * d], r: [R(-0.5, 0.5), R(0, 6.28), R(-0.5, 0.5)], color: col(R.pick(['#8a5a38', '#5a3a28', '#a87848']), R(0.5, 1)), cast: false });
  }
}

function orchidPot(M, G, height) {
  const B = G.batch;
  const R = random(91);
  const c = V(6.75, 0.04, 3.4);
  B.add(M.terracotta, lathe([[0, 0], [0.74, 0], [0.82, 0.1], [0.78, 0.12], [0.7, 0.05], [0, 0.05]], 48), { p: [c.x, 0.0, c.z] });
  pot(G, M, V(c.x, 0.05, c.z), 0.64, 0.98, { tag: M.T.tags[0] });
  const top = V(c.x, 0.05 + 0.98 * 0.84, c.z);
  barkChips(G, M, top, 0.52, 90);
  for (let i = 0; i < 34; i++) { const a = R(0, PI2), d = R(0, 0.5); G.tuft(V(top.x + Math.cos(a) * d, top.y, top.z + Math.sin(a) * d), R(0.05, 0.1)); }
  // aerial roots wandering over the rim and clinging to the clay
  for (let i = 0; i < 11; i++) {
    let a = R(-0.6, 3.8), y = top.y + R(0.0, 0.06), rad = R(0.4, 0.56);
    const pts = [V(c.x + Math.cos(a) * rad, y, c.z + Math.sin(a) * rad)];
    pts.push(V(c.x + Math.cos(a) * 0.72, y + R(0.1, 0.2), c.z + Math.sin(a) * 0.72));
    const drop = R(0.3, 0.92), turn = R(-1.3, 1.3);
    for (let k = 1; k <= 5; k++) {
      const u = k / 5, h = top.y - drop * u;
      const wall = 0.05 + 0.64 * (0.76 + 0.34 * Math.min(1, h / 0.98)) + 0.012 + R(0, 0.05);
      a += turn * 0.2 + R(-0.2, 0.2);
      pts.push(V(c.x + Math.cos(a) * wall, Math.max(0.07, h + R(-0.05, 0.05)), c.z + Math.sin(a) * wall));
    }
    B.add(M.soft, pipe(pts, (u) => 0.019 - 0.008 * u, 40, 5), { color: col(R.pick(['#9aa890', '#b8b49a', '#7a8a70']), R(0.45, 0.8)), cast: false });
    B.add(M.gloss, new THREE.SphereGeometry(0.014, 6, 5), { p: pts[pts.length - 1], s: [1, 1.8, 1], color: col('#7ab040'), cast: false });
  }
  for (const [yaw, tilt, s] of [[0.5, 0.45, 1.75], [2.4, 0.35, 1.5], [4.1, 0.55, 1.6], [5.3, 0.3, 1.35], [1.5, 0.7, 1.1], [3.3, 0.6, 1.2]]) {
    const dir = V(Math.cos(yaw), tilt, Math.sin(yaw));
    const q = G.leaf('strap', V(c.x + Math.cos(yaw) * 0.1, top.y, c.z + Math.sin(yaw) * 0.1), dir, s, col('#ffffff', R(0.7, 1)), { face: V(0, 1, 0.1), wide: 1.55 });
    G.dewOn('strap', V(c.x, top.y, c.z), q, s, 26, 0.02);
  }
  G.spike('moth', [V(c.x - 0.1, top.y, c.z), V(c.x - 0.2, 2.4, c.z - 0.15), V(c.x - 0.45, 3.35, c.z + 0.05), V(c.x - 1.15, 3.55, c.z + 0.4), V(c.x - 1.65, 3.1, c.z + 0.6)], { size: 0.8, blooms: 6, buds: 4, face: V(-0.22, 0.05, 1), r: 0.034 });
  G.spike('moth', [V(c.x + 0.12, top.y, c.z), V(c.x + 0.35, 2.1, c.z - 0.25), V(c.x + 0.75, 2.8, c.z - 0.1), V(c.x + 1.35, 2.65, c.z + 0.2)], { size: 0.66, blooms: 4, buds: 3, face: V(0.05, 0.15, 1), r: 0.028 });
  G.spike('cattleya', [V(c.x, top.y, c.z + 0.1), V(c.x + 0.05, 1.7, c.z + 0.35), V(c.x - 0.3, 1.95, c.z + 0.7)], { size: 0.62, blooms: 2, buds: 1, face: V(-0.3, 0.3, 1), r: 0.025 });
  B.add(M.wood, pipe([V(c.x - 0.08, top.y - 0.2, c.z - 0.08), V(c.x - 0.38, 3.3, c.z - 0.06)], 0.02, 6, 6), { color: col('#d8b878') });
  for (const y of [1.9, 2.7]) B.add(M.soft, new THREE.TorusGeometry(0.05, 0.012, 6, 16), { p: [c.x - 0.08 - (y - 0.7) * 0.115, y, c.z - 0.08], r: [Math.PI / 2, 0, 0], color: col('#8a7a50'), cast: false });
  for (let i = 0; i < 14; i++) G.drop(V(c.x + R(-0.6, 0.6), 0.02, c.z + R(0.65, 0.95)), R(0.012, 0.035));
}

// ---- pitcher plant and venus flytrap ------------------------------------------------------------------
function carnivores(M, G, height) {
  const B = G.batch;
  const R = random(17);
  const c = V(7.85, 0.0, 0.55);
  pot(G, M, c, 0.45, 0.62, { tag: M.T.tags[1] });
  const top = V(c.x, 0.52, c.z);
  for (let i = 0; i < 40; i++) G.tuft(V(c.x + R(-0.34, 0.34), 0.52, c.z + R(-0.34, 0.34)), R(0.06, 0.13));
  const cell = [0.253, 0.753, 0.244, 0.244];
  for (const [yaw, reach, h, s] of [[3.3, 0.55, 1.15, 1.0], [2.2, 0.62, 0.7, 0.86], [4.5, 0.58, 0.95, 0.9], [1.2, 0.5, 1.45, 0.95], [5.6, 0.55, 0.6, 0.72], [0.2, 0.5, 1.1, 0.8]]) {
    const d = V(Math.cos(yaw), 0, Math.sin(yaw));
    const a = top.clone().addScaledVector(d, reach), mouth = a.clone().add(V(0, h * 0.75, 0)).addScaledVector(d, 0.1);
    B.add(M.stem, pipe([top, top.clone().addScaledVector(d, reach * 0.55).add(V(0, h * 0.3, 0)), a.clone().add(V(0, -0.06, 0)).addScaledVector(d, 0.05), a], 0.015, 20, 6), { cast: false });
    const tube = pipe([a.clone(), a.clone().add(V(0, h * 0.16, 0)).addScaledVector(d, 0.05), a.clone().add(V(0, h * 0.42, 0)).addScaledVector(d, 0.02), mouth], (u) => s * (0.035 + 0.125 * Math.sin(Math.PI * Math.min(1, u * 1.25) * 0.62) - 0.03 * smooth(0.55, 0.85, u) + 0.035 * smooth(0.86, 1, u)), 30, 22);
    const uv = tube.attributes.uv;
    const len = uv.getY(uv.count - 1);
    for (let i = 0; i < uv.count; i++) uv.setXY(i, cell[0] + cell[2] * (0.02 + 0.96 * (uv.getX(i) % 1.0001)), cell[1] + cell[3] * (0.02 + 0.96 * (uv.getY(i) / len)));
    B.add(M.petal, tube);
    const lipR = s * 0.15;
    B.add(M.gloss, new THREE.TorusGeometry(lipR, 0.017 * s, 8, 36), { p: mouth, r: [Math.PI / 2, 0, 0], color: col('#7a1830'), cast: false });
    const lid = blade({ len: lipR * 2.3, wid: lipR * 2.2, shape: (u) => Math.pow(Math.sin(Math.PI * (0.08 + 0.9 * u)), 0.55), cup: -0.15, arch: 0.2, droop: 0.3, segU: 9, segV: 5, cell });
    B.add(M.petal, lid, { p: mouth.clone().addScaledVector(d, -lipR), q: aim(d.clone().add(V(0, 0.75, 0))), cast: false });
    for (let k = 0; k < 3; k++) G.drop(mouth.clone().add(V(R(-lipR, lipR), 0.012, R(-lipR, lipR) * 0.4)), R(0.008, 0.018));
  }
  for (let i = 0; i < 9; i++) G.leaf('lance', top, V(R(-1, 1), R(0.15, 0.9), R(-1, 1)), R(0.55, 0.95), null, { face: V(0, 1, 0.2) });

  // flytrap, back left
  const f = V(-3.75, height(-3.75, -1.7), -1.7);
  const trapCell = [0.503, 0.753, 0.244, 0.244];
  const half = (u) => 0.36 * Math.pow(Math.sin(Math.PI * (0.04 + 0.92 * u)), 0.55);
  const cup = (v) => 0.55 * v * (1 - v * 0.45);
  // each half of the trap is hinged on the midrib (x = 0, running along +z)
  const lobes = [-1, 1].map((s) => grid(12, 7, (u, v) => {
    const vv = s > 0 ? v : 1 - v, h = half(u);
    return { x: s * vv * h, y: cup(vv) * h, z: u, u: trapCell[0] + trapCell[2] * (0.5 + s * vv * 0.49), v: trapCell[1] + trapCell[3] * (0.02 + u * 0.96) };
  }));
  const tooth = new THREE.ConeGeometry(0.014, 0.19, 5);
  tooth.translate(0, 0.095, 0);
  for (let i = 0; i < 9; i++) {
    const yaw = i * 2.39996, reach = R(0.35, 0.85), h = R(0.14, 0.55);
    const d = V(Math.cos(yaw), 0, Math.sin(yaw));
    const tip = f.clone().addScaledVector(d, reach).add(V(0, h, 0));
    B.add(M.stem, pipe([f, f.clone().addScaledVector(d, reach * 0.55).add(V(0, h * 1.15, 0)), tip], (u) => 0.016 + 0.024 * Math.sin(Math.PI * u), 18, 6));
    const size = R(0.26, 0.4);
    const trap = aim(d.clone().add(V(0, R(0.5, 1.1), 0.3)), UP);
    const open = R(0.55, 1.0);   // angle of each lobe above flat
    [-1, 1].forEach((s, k) => {
      const q = trap.clone().multiply(new THREE.Quaternion().setFromAxisAngle(V(0, 0, 1), s * open));
      B.add(M.petal, lobes[k], { p: tip, q, s: size });
      for (let n = 0; n < 9; n++) {
        const u = 0.1 + n * 0.095;
        const at = V(s * half(u), cup(1) * half(u), u).multiplyScalar(size).applyQuaternion(q).add(tip);
        const out = V(s * 0.45, 0.9, 0.2).normalize().applyQuaternion(q);
        B.add(M.soft, tooth, { p: at, q: new THREE.Quaternion().setFromUnitVectors(UP, out), s: size * 1.9, color: col('#b8c860'), cast: false });
      }
    });
  }
  G.cushion(V(f.x, f.y - 0.05, f.z), 0.42, 0.11, 60);
}

// ---- smaller things: jars, mister, snips, twine, stacked pots ---------------------------------------
function sundries(scene, M, G, height) {
  const B = G.batch;
  const R = random(41);
  // specimen jars with a sprout in each
  for (const [x, z, r, h] of [[3.45, -1.75, 0.36, 1.05], [4.3, -2.05, 0.28, 0.8], [-2.45, -2.0, 0.3, 0.9], [-6.1, -2.05, 0.34, 1.2]]) {
    const y = height(x, z);
    const jar = mesh(scene, lathe([[0, 0.02], [r * 0.92, 0.02], [r, 0.08], [r, h * 0.78], [r * 0.7, h * 0.88], [r * 0.68, h], [r * 0.76, h * 1.01]], 40), M.glass, { p: [x, y, z], cast: false });
    jar.renderOrder = 4;
    B.add(M.wood, lathe([[0, 0], [r * 0.66, 0], [r * 0.7, h * 0.12], [0, h * 0.12]], 24), { p: [x, y + h * 0.96, z], color: col('#d8b080') });
    G.cushion(V(x, y + 0.06, z), r * 0.8, r * 0.34, 24);
    G.fiddlehead(V(x, y + 0.14, z), h * 0.42, r * 0.3, R(0, 6.28));
    for (let i = 0; i < 4; i++) G.leaf('pinnaGlow', V(x, y + 0.2, z), V(R(-0.4, 0.4), R(0.8, 1.4), R(-0.4, 0.4)), h * R(0.28, 0.46), null, { face: V(0, 0.2, 1) });
    B.add(M.soft, new THREE.TorusGeometry(r * 0.72, 0.014, 6, 36), { p: [x, y + h * 0.9, z], r: [Math.PI / 2, 0, 0], color: col('#8a7048') });
  }
  // brass mister
  const m = V(8.25, height(8.25, 4.55), 4.55);
  B.add(M.brass, lathe([[0, 0], [0.34, 0.0], [0.37, 0.05], [0.37, 0.55], [0.3, 0.68], [0.12, 0.74], [0.09, 0.9], [0.13, 0.92], [0.13, 1.0], [0, 1.0]], 40), { p: m });
  for (const y of [0.08, 0.5]) B.add(M.bronze, new THREE.TorusGeometry(0.375, 0.014, 8, 56), { p: [m.x, m.y + y, m.z], r: [Math.PI / 2, 0, 0] });
  B.add(M.brass, pipe([V(m.x, m.y + 0.96, m.z), V(m.x - 0.3, m.y + 1.1, m.z), V(m.x - 0.52, m.y + 1.08, m.z + 0.05)], (u) => 0.045 - 0.022 * u, 16, 8, { cap: true }));
  B.add(M.brass, pipe([V(m.x + 0.1, m.y + 0.95, m.z), V(m.x + 0.52, m.y + 0.92, m.z), V(m.x + 0.52, m.y + 0.48, m.z), V(m.x + 0.36, m.y + 0.3, m.z)], 0.032, 24, 8));
  // pruning snips
  const sn = matrix(V(5.45, height(5.45, 4.75) + 0.05, 4.75), euler(0, -0.55, 0), 1);
  const put = (mat, geo, color, mm = new THREE.Matrix4()) => B.add(mat, geo, { m: sn.clone().multiply(mm), color });
  for (const s of [-1, 1]) {
    put(M.iron, pipe([V(0, 0, 0), V(0.22, 0, s * 0.03), V(0.55, 0, -s * 0.012)], (u) => 0.036 * (1 - u * 0.92), 16, 6), col('#d8d8e0'));
    put(M.gloss, pipe([V(0, 0, 0), V(-0.3, 0, s * 0.11), V(-0.66, 0, s * 0.13), V(-0.78, 0, s * 0.07)], (u) => 0.038 + 0.012 * Math.sin(u * Math.PI), 20, 8, { cap: true }), col('#7a1c14'));
  }
  put(M.brass, new THREE.CylinderGeometry(0.036, 0.036, 0.09, 16), WHITE);
  // ball of twine
  const tw = V(-2.9, height(-2.9, 4.95) + 0.2, 4.95);
  B.add(M.soft, new THREE.SphereGeometry(0.17, 20, 14), { p: tw, color: col('#7a6238') });
  for (let i = 0; i < 44; i++) B.add(M.soft, new THREE.TorusGeometry(0.19, 0.012, 5, 32), { p: tw, r: [R(-0.7, 0.7) + (i % 2) * 1.4, R(0, 3.14), R(-0.5, 0.5)], color: col('#a88c54', R(0.7, 1.2)), cast: false });
  B.add(M.soft, pipe([tw.clone().add(V(0.15, -0.12, 0)), V(-2.5, height(-2.5, 5.1) + 0.02, 5.15), V(-2.0, height(-2, 4.8) + 0.02, 4.9), V(-1.6, 0.02, 5.25), V(-1.45, -0.55, 5.55), V(-1.5, -1.4, 5.52)], 0.012, 60, 5), { color: col('#a88c54') });
  // stacked empty pots, back corner
  let y = height(-8.1, -1.4);
  for (const r of [0.52, 0.46, 0.4]) { pot(G, M, V(-8.1, y, -1.4), r, r * 1.2, { soil: false }); y += r * 0.45; }
  pot(G, M, V(-7.0, height(-7, -1.9), -1.9), 0.34, 0.46, { tag: M.T.tags[2] });
  for (let i = 0; i < 11; i++) G.leaf('heart', V(-7.0, 0.38, -1.9), V(R(-1, 1), R(0.2, 1.2), R(-0.5, 1)), R(0.4, 0.7), null, { face: V(0, 0.8, 0.8) });
  // a mossy bough with bracket fungi
  const bough = [V(5.2, 0.12, -0.35), V(6.2, 0.3, -0.9), V(7.2, 0.18, -1.45), V(8.4, 0.34, -1.35)];
  B.add(M.root, bumpy(pipe(bough, (u) => 0.19 - 0.07 * u, 60, 18, { vScale: 0.6, cap: true }), (p) => (noise3(p.x * 6, p.y * 6, p.z * 6) - 0.5) * 0.1));
  const curve = new THREE.CatmullRomCurve3(bough);
  for (let i = 0; i < 22; i++) { const p = curve.getPointAt(R()); G.cushion(V(p.x + R(-0.05, 0.05), p.y + 0.11, p.z), R(0.07, 0.15), R(0.03, 0.07), 14); }
  for (let i = 0; i < 16; i++) {
    const u = R(), p = curve.getPointAt(u);
    const s = R(0.09, 0.22), a = R(-0.5, 2.2);
    const shelf = new THREE.SphereGeometry(1, 20, 6, 0, Math.PI, 0, Math.PI / 2);
    paint(shelf, (v) => { const k = Math.hypot(v.x, v.z); return col(k > 0.9 ? '#e8d8b0' : Math.sin(k * 24) > 0 ? '#8a4a1c' : '#b87a34'); });
    B.add(M.gloss, shelf, { p: V(p.x, p.y + R(-0.08, 0.06), p.z + 0.14), r: [R(-0.2, 0.2), a * 0.3 - 0.4, 0], s: [s, s * 0.32, s * 0.85] });
  }
  G.mushrooms(V(8.35, 0.0, -0.9), 12, 0.3, 0.22, '#7dffb0', { ground: height });
}

export function buildDesk(scene, M, G) {
  const height = slabTop(scene, M, G);
  frame(M, G);
  monitor(M, G, height);
  keyboard(scene, M, G);
  snail(M, G, height);
  chalice(scene, M, G);
  crystalBeds(M, G, height);
  const lampInfo = lamp(scene, M, G);
  library(scene, M, G, height);
  orchidPot(M, G, height);
  carnivores(M, G, height);
  sundries(scene, M, G, height);
  growBench(M, G, height);
  return { height, ...lampInfo };
}
