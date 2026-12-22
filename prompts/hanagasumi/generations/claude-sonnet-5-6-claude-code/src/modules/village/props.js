// Yard and roadside things: firewood, drying food, baskets, fences, stone walls, jizo, the small shrine, the well, scarecrows.
import * as THREE from 'three';
import { CB, WOOD, hex, mul } from './lib.js';
import { lattice } from './joinery.js';

export const BAMBOO = hex('#a89455'), STRAW = hex('#c2a15a'), VERMILION = hex('#c2371f'), INDIGO = hex('#2b3a66'), WHITE = hex('#efe8da');

export function woodpile(lib, r, F, x, z, len, rows, ry = 0, y = 0, lid = true) {
  const { mat } = lib;
  const W = F.sub(x, y, z, ry);
  for (let j = 0; j < rows; j++) for (let px = -len / 2 + (j % 2) * 0.08; px <= len / 2; px += 0.178) {
    const rad = r.float(0.064, 0.086);
    W.put('log', { x: px + r.float(-0.015, 0.015), y: 0.09 + j * 0.146, z: r.float(-0.04, 0.04), yaw: Math.PI / 2 + r.float(-0.05, 0.05), roll: 0, pitch: r.float(0, 6.3), scale: [r.float(0.46, 0.56), rad, rad] });
  }
  for (const s of [-1, 1]) W.box(0.09, rows * 0.146 + 0.18, 0.09, mat.wood, s * (len / 2 + 0.13), 0, 0, { color: WOOD.dark });
  if (lid) W.box(len + 0.55, 0.05, 0.78, mat.wood, 0, rows * 0.146 + 0.2, 0.02, { pitch: 0.16, color: WOOD.old });
}

export function persimmons(lib, r, F, x0, x1, y, z) {
  const { mat } = lib;
  F.rod([x0 - 0.15, y, z], [x1 + 0.15, y, z], 0.028, mat.plain, { color: BAMBOO });
  for (let x = x0; x <= x1; x += r.float(0.19, 0.27)) {
    const n = r.int(3, 6);
    F.box(0.009, n * 0.13 + 0.06, 0.009, mat.plain, x, y - n * 0.13 - 0.06, z, { color: STRAW, fine: true, cast: false });
    for (let k = 0; k < n; k++) F.put('persimmon', { x: x + r.float(-0.012, 0.012), y: y - 0.13 - k * 0.13, z: z + r.float(-0.012, 0.012), scale: r.float(0.85, 1.12), yaw: r.float(0, 6) });
  }
}

export function daikonRack(lib, r, F, x, z, len, ry = 0, y = 0) {
  const { mat } = lib;
  const W = F.sub(x, y, z, ry);
  for (const s of [-1, 1]) {
    const px = (s * len) / 2;
    W.rod([px, 0, -0.55], [px, 1.82, 0.1], 0.04, mat.wood, { color: WOOD.old });
    W.rod([px, 0, 0.55], [px, 1.82, -0.1], 0.04, mat.wood, { color: WOOD.old });
  }
  for (const [py, pz] of [[1.64, 0], [1.02, 0.25], [1.02, -0.25]]) {
    W.rod([-len / 2 - 0.2, py, pz], [len / 2 + 0.2, py, pz], 0.03, mat.plain, { color: BAMBOO });
    for (let px = -len / 2 + 0.14; px < len / 2 - 0.05; px += r.float(0.13, 0.17)) for (const s of [-1, 1]) {
      W.put('daikon', { x: px, y: py - 0.04, z: pz + s * 0.055, roll: r.float(-0.08, 0.08), pitch: -s * r.float(0.05, 0.14), scale: r.float(0.8, 1.15) });
      W.put('leaf', { x: px, y: py - 0.05, z: pz + s * 0.04, yaw: r.float(0, 6.3), scale: r.float(0.5, 0.7), color: [0.75, 0.8, 0.35] });
    }
  }
}

/** A round basket, filled with vegetables of one colour, or a flat drying tray (zaru). */
export function basket(lib, r, F, x, y, z, fill = null, tray = false, size = 1) {
  const { mat, geo } = lib;
  const g = tray
    ? geo.lathe([[0.001, 0.02], [0.36, 0.02], [0.42, 0.09], [0.45, 0.085], [0.38, 0], [0.001, 0]], 14)
    : geo.lathe([[0.001, 0], [0.22, 0], [0.31, 0.12], [0.33, 0.27], [0.355, 0.29], [0.32, 0.31], [0.29, 0.26], [0.27, 0.12], [0.001, 0.1]], 12);
  F.add(g, mat.cloth, { x, y, z, scale: size, color: [0.5, 0.3, 0.11] });
  if (!fill) return;
  const n = tray ? 16 : 9;
  for (let i = 0; i < n; i++) {
    const a = r.float(0, 6.3), d = Math.sqrt(r()) * (tray ? 0.3 : 0.2) * size;
    F.put('veg', { x: x + Math.cos(a) * d, y: y + (tray ? 0.07 : 0.24) * size + r.float(0, 0.05), z: z + Math.sin(a) * d, scale: (tray ? 0.05 : 0.085) * size * r.float(0.85, 1.2), color: fill, yaw: r.float(0, 6) });
  }
}

export function barrel(lib, F, x, y, z, s = 1) {
  const { mat, geo } = lib;
  F.add(geo.lathe([[0.001, 0], [0.27, 0], [0.32, 0.25], [0.33, 0.45], [0.29, 0.74], [0.25, 0.74], [0.25, 0.68], [0.001, 0.68]], 12), mat.wood, { x, y, z, scale: s, color: WOOD.light });
  for (const [py, rad] of [[0.12, 0.3], [0.62, 0.31]]) F.add(geo.cylinder(rad + 0.012, rad + 0.012, 0.045, 12, { open: true }), mat.plain, { x, y: y + py * s, z, scale: s, color: [0.14, 0.09, 0.04], fine: true });
}

export function broom(lib, F, x, y, z, lean = -0.22) {
  const { mat, geo } = lib;
  const W = F.sub(x, y, z, 0);
  W.rod([0, 0.3, 0], [0, 1.45, Math.sin(lean) * 1.15], 0.019, mat.plain, { color: BAMBOO });
  W.add(geo.cylinder(0.05, 0.19, 0.4, 7, { open: true }), mat.thatch, { y: 0, z: 0.02, color: [1.3, 1.05, 0.7] });
}

export function hat(lib, F, x, y, z, tilt = 0.3) {
  const { mat, geo } = lib;
  F.add(geo.lathe([[0.001, 0.17], [0.06, 0.15], [0.33, 0], [0.31, -0.012], [0.001, 0.13]], 12), mat.thatch, { x, y, z, pitch: tilt, color: [1.6, 1.4, 0.95] });
}

export function flowerpot(lib, r, F, x, y, z, color) {
  const { mat, geo } = lib;
  F.add(geo.cylinder(0.17, 0.12, 0.24, 9), mat.plain, { x, y, z, color: hex('#8a4b31') });
  for (let i = 0; i < 9; i++) {
    const a = r.float(0, 6.3), d = r.float(0, 0.14);
    F.put('leaf', { x: x + Math.cos(a) * d * 0.6, y: y + 0.22, z: z + Math.sin(a) * d * 0.6, yaw: a, scale: 0.75, color: [0.5, 0.8, 0.35] });
    F.put('bloom', { x: x + Math.cos(a) * d, y: y + r.float(0.33, 0.46), z: z + Math.sin(a) * d, scale: r.float(0.7, 1.1), color, yaw: a });
  }
}

/** Kimono cloth and towels drying on a bamboo pole; stirs in the wind. */
export function laundry(lib, r, F, x, z, len, ry = 0, y = 0) {
  const { mat } = lib;
  const W = F.sub(x, y, z, ry);
  for (const s of [-1, 1]) {
    W.box(0.09, 1.85, 0.09, mat.wood, (s * len) / 2, -0.05, 0, { color: WOOD.old });
    W.beam([(s * len) / 2 - 0.16, 1.72, 0], [(s * len) / 2 + 0.16, 1.72, 0], 0.05, 0.05, mat.wood, { color: WOOD.old });
  }
  W.rod([-len / 2 - 0.2, 1.76, 0], [len / 2 + 0.2, 1.76, 0], 0.025, mat.plain, { color: BAMBOO });
  let px = -len / 2 + 0.2;
  const colours = [INDIGO, WHITE, VERMILION, hex('#c9b27a'), INDIGO, hex('#6b7f5c')];
  while (px < len / 2 - 0.45) {
    const w = r.float(0.34, 0.72), h = r.float(0.55, 1.05);
    const g = new THREE.PlaneGeometry(w, h, 2, 4);
    const uv = g.attributes.uv;
    for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * w, uv.getY(i) * h);
    g.translate(px + w / 2, 1.75 - h / 2, 0);
    const p = g.attributes.position, sway = new Float32Array(p.count);
    for (let i = 0; i < p.count; i++) sway[i] = 0.2 * ((1.75 - p.getY(i)) / h) ** 1.5;
    g.setAttribute('aSway', new THREE.BufferAttribute(sway, 1));
    W.add(g, mat.cloth, { color: r.pick(colours) });
    px += w + r.float(0.08, 0.2);
  }
}

/** Open lattice bamboo fence along [[x,z]] following the ground. */
export function bambooFence(lib, r, pts, h = 0.95) {
  const { mat } = lib;
  for (let e = 0; e + 1 < pts.length; e++) {
    const [ax, az] = pts[e], [bx, bz] = pts[e + 1];
    const len = Math.hypot(bx - ax, bz - az), n = Math.max(1, Math.round(len / 1.5));
    const at = (t) => { const x = ax + (bx - ax) * t, z = az + (bz - az) * t; return [x, lib.ground(x, z), z]; };
    const W = lib.frame(0, 0, 0, 0);
    for (let i = 0; i <= n; i++) {
      const p = at(i / n);
      W.box(0.1, h + 0.24, 0.1, mat.wood, p[0], p[1] - 0.14, p[2], { color: WOOD.dark });
      if (i === n) break;
      const q = at((i + 1) / n);
      for (const k of [0.28, 0.6, 0.93]) W.rod([p[0], p[1] + h * k, p[2]], [q[0], q[1] + h * k, q[2]], 0.026, mat.plain, { color: mul(BAMBOO, r.float(0.8, 1.15)), sides: 5 });
    }
    const m = Math.max(1, Math.round(len / 0.27));
    for (let i = 1; i < m; i++) {
      const p = at(i / m), off = (i % 2 ? 1 : -1) * 0.032, dx = -(bz - az) / len, dz = (bx - ax) / len;
      W.rod([p[0] + dx * off, p[1] - 0.02, p[2] + dz * off], [p[0] + dx * off, p[1] + h * r.float(1.0, 1.1), p[2] + dz * off], 0.018, mat.plain, { color: mul(BAMBOO, r.float(0.75, 1.2)), sides: 4, fine: true });
    }
    lib.claimLine(pts[e], pts[e + 1], 0.5);
  }
}

/** Low dry-stone wall with a mossy crown, along [[x,z]] following the ground. */
export function drystone(lib, r, pts, height = 0.62) {
  const { mat } = lib;
  const W = lib.frame(0, 0, 0, 0);
  for (let e = 0; e + 1 < pts.length; e++) {
    const [ax, az] = pts[e], [bx, bz] = pts[e + 1];
    const len = Math.hypot(bx - ax, bz - az), n = Math.max(2, Math.round(len / 0.7));
    const nx = -(bz - az) / len, nz = (bx - ax) / len;
    const rows = [];
    for (let i = 0; i <= n; i++) {
      const x = ax + ((bx - ax) * i) / n, z = az + ((bz - az) * i) / n, gy = lib.ground(x, z);
      const h = i === 0 || i === n ? height * 0.6 : height * r.float(0.86, 1.14), k = r.float(0.9, 1.12);
      rows.push([[0.34, -0.12], [0.28, h * 0.62], [0.17, h * 0.95], [0, h * 1.04], [-0.17, h * 0.95], [-0.28, h * 0.62], [-0.34, -0.12]].map(([u, y], j) => [x + nx * u * k, gy + y, z + nz * u * k, ((len * i) / n) * 1.8, j * 0.55, [1.1, 1.0, 0.8]]));
    }
    const strip = (from, to, material, colour) => {
      const b = new CB();
      b.grid(rows.map((q) => q.slice(from, to).map((p) => [p[0], p[1], p[2], p[3], p[4], colour])), false);
      lib.batch.add(b.build(), material, {});
    };
    strip(0, 3, mat.stoneWall, [1.1, 1.0, 0.8]);
    strip(2, 5, mat.moss, [1.0, 1.05, 0.65]);
    strip(4, 7, mat.stoneWall, [1.1, 1.0, 0.8]);
    for (const [row, flip] of [[rows[0], false], [rows[n], true]]) {
      const b = new CB();
      const ids = row.map((q, j) => b.vert(q[0], q[1], q[2], j * 0.4, q[1] * 1.8, [1.0, 0.92, 0.75]));
      for (let j = 1; j + 1 < ids.length; j++) if (flip) b.tri(ids[0], ids[j + 1], ids[j]); else b.tri(ids[0], ids[j], ids[j + 1]);
      lib.batch.add(b.build(), mat.stoneWall, {});
    }
    for (let s = r.float(0.3, 1.5); s < len; s += r.float(1.6, 3.2)) {
      const side = r.sign() * 0.34, x = ax + ((bx - ax) * s) / len + nx * side, z = az + ((bz - az) * s) / len + nz * side;
      W.put('stone', { x, y: lib.ground(x, z) + 0.06, z, scale: [r.float(0.16, 0.28), r.float(0.12, 0.2), r.float(0.16, 0.28)], yaw: r.float(0, 6), color: mul([1, 0.95, 0.85], r.float(0.6, 0.9)) });
    }
    lib.claimLine(pts[e], pts[e + 1], 0.7);
  }
}

export function jizo(lib, r, F, x, z, hatted, y = 0, s = 1) {
  const { mat, geo } = lib;
  const J = F.sub(x, y, z, r.float(-0.08, 0.08));
  const pale = [1.45, 1.4, 1.3];
  J.add(geo.box(0.36, 0.14, 0.34), mat.stone, { scale: s });
  J.add(geo.lathe([[0.001, 0.14], [0.17, 0.14], [0.155, 0.34], [0.125, 0.52], [0.075, 0.6], [0.001, 0.61]], 10), mat.stone, { scale: s, color: pale });
  J.add(geo.sphere(0.115, 10, 8), mat.stone, { y: 0.69 * s, scale: s, color: pale });
  // bib: wider than the body all the way down, so the stone never pokes through it
  J.add(geo.lathe([[0.176, 0.39], [0.163, 0.45], [0.14, 0.54], [0.094, 0.6], [0.078, 0.615]], 10), mat.cloth, { scale: s, color: VERMILION });
  if (hatted) J.add(geo.lathe([[0.132, 0.73], [0.11, 0.8], [0.06, 0.85], [0.001, 0.87]], 10), mat.cloth, { scale: s, color: VERMILION });
  for (const e of [-1, 1]) J.box(0.032, 0.008, 0.012, mat.plain, e * 0.043 * s, 0.7 * s, 0.108 * s, { color: [0.03, 0.025, 0.02], roll: e * 0.12, fine: true, cast: false });
}

export function jizoRow(lib, r, x, z, yaw, n = 6) {
  const { mat, geo } = lib;
  const y = lib.ground(x, z);
  const F = lib.frame(x, y, z, yaw);
  F.box(n * 0.56 + 0.3, 0.18, 0.62, mat.stone, 0, -0.08, -0.04);
  for (let i = 0; i < n; i++) {
    const px = (i - (n - 1) / 2) * 0.56;
    jizo(lib, r, F, px, -0.06, i % 3 === 1, 0.1, i === 2 ? 1.18 : r.float(0.86, 1.02));
    F.add(geo.cylinder(0.04, 0.03, 0.07, 8), mat.plain, { x: px + 0.12, y: 0.1, z: 0.22, color: WHITE, fine: true });
    if (i % 2 === 0) for (let k = 0; k < 4; k++) F.put('bloom', { x: px - 0.13 + r.float(-0.05, 0.05), y: 0.17 + r.float(0, 0.08), z: 0.2 + r.float(-0.04, 0.04), scale: 0.6, color: r.pick([hex('#f4c531'), hex('#f2a7bd'), WHITE]) });
  }
  // lean-to shelter with a mossy board roof
  for (const s of [-1, 1]) for (const [pz, h] of [[-0.42, 1.38], [0.36, 1.2]]) F.box(0.09, h, 0.09, mat.wood, s * (n * 0.28 + 0.2), 0, pz, { color: WOOD.dark });
  F.box(n * 0.56 + 0.8, 0.09, 1.25, mat.wood, 0, 1.3, 0.0, { pitch: 0.23, color: WOOD.old });
  F.box(n * 0.56 + 0.86, 0.06, 0.95, mat.moss, 0, 1.385, -0.08, { pitch: 0.23 });
  F.claim(0, 0, n * 0.56 + 1.2, 1.6, 0, 'prop');
  F.glow(0, 0, 0.7, 1.3);
}

/** A hanging straw rope with white paper streamers, from a to b. */
export function shimenawa(lib, F, a, b, sag, rad = 0.06, papers = 4) {
  const { mat, geo } = lib;
  const at = (t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t - 4 * sag * t * (1 - t), a[2] + (b[2] - a[2]) * t];
  const pts = Array.from({ length: 11 }, (_, i) => at(i / 10));
  F.add(geo.tube(pts, (k) => rad * (0.55 + 0.75 * Math.sin(Math.PI * k)), (k) => rad * (0.55 + 0.75 * Math.sin(Math.PI * k)), 6), mat.thatch, { color: [1.6, 1.4, 0.9] });
  const yaw = Math.atan2(-(b[2] - a[2]), b[0] - a[0]);
  for (let i = 1; i <= papers; i++) {
    const p = at(i / (papers + 1));
    for (let k = 0; k < 3; k++) F.box(0.085, 0.11, 0.008, mat.plain, p[0] + (k % 2) * 0.05 - 0.025, p[1] - rad - 0.11 * (k + 1), p[2], { yaw, color: [0.95, 0.93, 0.86], cast: false });
  }
}

function fox(lib, F, x, z, face) {
  const { mat, geo } = lib;
  const G = F.sub(x, 0, z, face);
  G.box(0.34, 0.42, 0.42, mat.stoneWall, 0, 0, 0);
  const white = [1.9, 1.85, 1.75];
  G.add(geo.lathe([[0.001, 0], [0.12, 0], [0.11, 0.16], [0.07, 0.3], [0.001, 0.34]], 8), mat.stone, { y: 0.42, color: white });
  G.add(geo.sphere(0.085, 9, 7), mat.stone, { y: 0.8, z: 0.03, color: white });
  G.add(geo.cylinder(0.004, 0.05, 0.12, 6), mat.stone, { y: 0.79, z: 0.1, pitch: Math.PI / 2, color: white });
  for (const s of [-1, 1]) G.add(geo.cylinder(0.001, 0.035, 0.1, 4), mat.stone, { x: s * 0.045, y: 0.855, z: 0.01, roll: -s * 0.25, color: white });
  G.add(geo.tube([[0, 0.48, -0.09], [0, 0.55, -0.2], [0, 0.72, -0.22], [0, 0.85, -0.15]], (k) => 0.035 + 0.035 * Math.sin(Math.PI * k), (k) => 0.035 + 0.035 * Math.sin(Math.PI * k), 6), mat.stone, { color: white });
  G.add(geo.lathe([[0.095, 0.66], [0.075, 0.74]], 9), mat.cloth, { color: VERMILION });
}

/** Wayside shrine: torii, stone steps, a small hall with a copper roof, foxes, lanterns and a roped rock. */
export function shrine(lib, r, x, z, yaw) {
  const { mat, geo, arch, roof } = lib;
  const { lo, hi } = lib.span(x, z, 4.5, 6, yaw);
  const F = lib.frame(x, hi - 0.06, z, yaw);
  const skirt = hi - lo + 0.4;
  F.box(2.7, 0.55 + skirt, 2.4, mat.stoneWall, 0, -skirt, -1.3);
  F.box(2.9, 0.1, 2.6, mat.stone, 0, 0.55, -1.3);
  F.box(1.4, 0.22 + skirt, 0.42, mat.stone, 0, -skirt, 0.2);
  F.box(1.4, 0.44 + skirt, 0.42, mat.stone, 0, -skirt, -0.1);
  const B = F.sub(0, 0.65, -1.45, 0);
  B.box(1.5, 0.14, 1.3, mat.wood, 0, 0, 0, { color: WOOD.red });
  B.box(1.15, 1.02, 0.92, mat.wood, 0, 0.14, -0.04, { color: WOOD.light });
  for (const s of [-1, 1]) {
    B.box(0.38, 0.76, 0.03, mat.wood, s * 0.2, 0.22, 0.43, { color: WOOD.old });
    B.add(lattice(0.3, 0.66, 0.075, 0.02, 3), mat.wood, { x: s * 0.2, y: 0.27, z: 0.47, color: WOOD.black });
    B.box(0.03, 0.05, 0.03, mat.gold, s * 0.04, 0.58, 0.48);
    for (const pz of [-0.55, 0.56]) B.box(0.1, 1.08, 0.1, mat.lacquer, s * 0.66, 0.14, pz);
  }
  B.parts(roof.make({ type: 'gable', w: 2.4, d: 2.15, rise: 0.78, detail: 2, ornament: 'none', curve: 0.75, lift: 0.12, mats: { tile: mat.copperRoof } }).parts, { y: 1.22 });
  for (const s of [-1, 1]) for (const k of [-1, 1]) B.beam([s * 1.02, 1.82, k * 0.3], [s * 1.02, 2.42, -k * 0.26], 0.06, 0.09, mat.lacquer);
  for (const px of [-0.55, 0, 0.55]) B.add(geo.cylinder(0.065, 0.065, 0.42, 8), mat.wood, { x: px, y: 2.13, z: -0.21, pitch: Math.PI / 2, color: WOOD.light });
  shimenawa(lib, B, [-0.72, 1.17, 0.68], [0.72, 1.17, 0.68], 0.1, 0.05, 3);
  F.box(0.82, 0.4, 0.42, mat.wood, 0, 0.66, -0.55, { color: WOOD.old });
  for (let i = -3; i <= 3; i++) F.box(0.035, 0.035, 0.42, mat.wood, i * 0.11, 1.065, -0.55, { color: WOOD.dark });
  F.rod([0, 1.9, -0.66], [0, 1.15, -0.5], 0.028, mat.plain, { color: VERMILION });
  F.add(geo.sphere(0.085, 9, 7), mat.bronze, { y: 1.93, z: -0.66 });

  F.parts(arch.torii({ width: 2.2, height: 2.6 }), { z: 2.1 });
  shimenawa(lib, F, [-1.02, 2.02, 2.1], [1.02, 2.02, 2.1], 0.14, 0.055, 4);
  for (const s of [-1, 1]) {
    F.parts(arch.stoneLantern({ h: 1.35 }), { x: s * 1.55, z: 0.8 });
    F.glow(s * 1.55, 0, 0.8, 1.6);
    fox(lib, F, s * 1.02, 0.34, -s * 0.35);
  }
  for (let k = 0; k < 7; k++) {
    const pz = 0.7 + k * 0.62, p = F.at(0, 0, pz);
    F.put('flat', { x: r.float(-0.14, 0.14), y: lib.ground(p.x, p.z) - p.y + 0.03, z: pz, scale: [0.42, 0.07, 0.27], yaw: r.float(-0.2, 0.2) });
  }
  // the roped rock beside the hall
  F.put('boulder', { x: 2.35, y: 0.42, z: -1.2, scale: [0.82, 1.0, 0.75], yaw: 1.2 });
  const ring = Array.from({ length: 19 }, (_, i) => [2.35 + Math.cos((i / 18) * 6.2832) * 0.83, 0.66 + Math.sin((i / 18) * 6.2832 * 2) * 0.02, -1.2 + Math.sin((i / 18) * 6.2832) * 0.77]);
  F.add(geo.tube(ring, 0.05, 0.05, 5, { caps: false }), mat.thatch, { color: [1.6, 1.4, 0.9] });
  for (let i = 0; i < 4; i++) for (let k = 0; k < 2; k++) F.box(0.08, 0.11, 0.008, mat.plain, ring[2 + i * 2][0] + k * 0.04, ring[2 + i * 2][1] - 0.15 - k * 0.11, ring[2 + i * 2][2] + 0.03, { color: [0.95, 0.93, 0.86], yaw: -((2 + i * 2) / 18) * 6.2832 + Math.PI / 2, cast: false });
  F.claim(0.4, 0.2, 6.4, 6.6, 0, 'building');
  F.spot('sit', 1.6, 0, 1.7, Math.PI * 0.9, { pose: 'sit' });
}

export function well(lib, r, x, z, yaw = 0) {
  const { mat, geo, roof } = lib;
  const y = lib.ground(x, z);
  const F = lib.frame(x, y, z, yaw);
  F.add(geo.lathe([[0.9, -0.35], [0.86, 0.66], [0.9, 0.72], [0.9, 0.8], [0.64, 0.8], [0.62, 0.3], [0.001, 0.3]], 16), mat.stoneWall);
  F.add(geo.cylinder(0.62, 0.62, 0.02, 16), mat.lacquerBlack, { y: 0.45, color: [0.4, 0.55, 0.8] });
  for (let i = 0; i < 18; i++) {
    const a = (i / 18) * 6.2832;
    F.put('stone', { x: Math.cos(a) * r.float(0.92, 1.05), y: 0.05, z: Math.sin(a) * r.float(0.92, 1.05), scale: [r.float(0.17, 0.25), r.float(0.1, 0.17), r.float(0.17, 0.24)], yaw: r.float(0, 6) });
  }
  for (const s of [-1, 1]) for (const k of [-1, 1]) F.box(0.12, 2.45, 0.12, mat.wood, s * 0.98, -0.05, k * 0.55, { color: WOOD.dark });
  for (const k of [-1, 1]) F.beam([-1.1, 2.3, k * 0.55], [1.1, 2.3, k * 0.55], 0.09, 0.12, mat.wood, { color: WOOD.dark });
  F.parts(roof.make({ type: 'gable', w: 2.7, d: 2.0, rise: 0.66, detail: 1, ornament: 'none', curve: 0.3, thickness: 0.09, mats: { tile: mat.wood, ridge: mat.wood } }).parts, { y: 2.42, color: WOOD.old });
  F.beam([-1.0, 2.2, 0], [1.0, 2.2, 0], 0.1, 0.1, mat.wood, { color: WOOD.old });
  const ring = Array.from({ length: 13 }, (_, i) => [0, 1.98 + Math.sin((i / 12) * 6.2832) * 0.14, Math.cos((i / 12) * 6.2832) * 0.14]);
  F.add(geo.tube(ring, 0.028, 0.028, 5, { caps: false }), mat.wood, { color: WOOD.mid });
  F.rod([0, 2.0, 0.14], [0, 1.12, 0.14], 0.012, mat.plain, { color: STRAW });
  const bucket = (px, py, pz) => {
    F.add(geo.cylinder(0.19, 0.16, 0.3, 10, { open: true }), mat.wood, { x: px, y: py, z: pz, color: WOOD.light });
    F.add(geo.cylinder(0.175, 0.175, 0.02, 10), mat.lacquerBlack, { x: px, y: py + 0.24, z: pz, color: [0.4, 0.55, 0.8] });
    for (const h of [0.05, 0.22]) F.add(geo.cylinder(0.197, 0.197, 0.025, 10, { open: true }), mat.plain, { x: px, y: py + h, z: pz, color: [0.14, 0.09, 0.04], fine: true });
    F.beam([px - 0.17, py + 0.36, pz], [px + 0.17, py + 0.36, pz], 0.04, 0.04, mat.wood, { color: WOOD.old });
    for (const s of [-1, 1]) F.box(0.03, 0.12, 0.05, mat.wood, px + s * 0.17, py + 0.26, pz, { color: WOOD.old });
  };
  bucket(0, 0.83, 0.14);
  bucket(1.35, 0, 0.35);
  bucket(1.15, 0, 0.82);
  // washing tub and flagstones
  F.add(geo.cylinder(0.52, 0.45, 0.26, 14, { open: true }), mat.wood, { x: -1.55, z: 0.5, color: WOOD.light });
  F.add(geo.cylinder(0.49, 0.49, 0.02, 14), mat.lacquerBlack, { x: -1.55, y: 0.18, z: 0.5, color: [0.5, 0.7, 0.9] });
  for (let i = 0; i < 16; i++) {
    const a = (i / 16) * 6.2832 + r.float(-0.1, 0.1), d = r.float(1.35, 2.0);
    F.put('flat', { x: Math.cos(a) * d, y: 0.02, z: Math.sin(a) * d, scale: [r.float(0.28, 0.45), 0.06, r.float(0.24, 0.38)], yaw: r.float(0, 6) });
  }
  F.claim(0, 0, 4, 4, 0, 'prop');
}

export function scarecrow(lib, r, x, y, z, yaw, colour) {
  const { mat, geo } = lib;
  const F = lib.frame(x, y, z, yaw);
  const STALK = [1.9, 1.45, 0.62], BURLAP = [0.66, 0.47, 0.24], INK = [0.025, 0.018, 0.015], RED = [0.78, 0.06, 0.03];
  const patch = mul(colour, 1.7), trim = mul(colour, 0.6);
  /** a bunch of straw bursting from p along the direction d */
  const burst = (p, d, n, len, spread) => {
    for (let i = 0; i < n; i++) {
      const q = [p[0] + (d[0] + r.float(-spread, spread)) * len * r.float(0.65, 1.1), p[1] + (d[1] + r.float(-spread, spread)) * len * r.float(0.65, 1.1), p[2] + (d[2] + r.float(-spread, spread)) * len * r.float(0.65, 1.1)];
      F.rod(p, q, 0.011, mat.thatch, { color: mul(STALK, r.float(0.8, 1.15)), top: 0.002, sides: 3, cast: false });
    }
  };
  F.rod([0, -0.6, 0], [0, 1.52, 0], 0.045, mat.wood, { color: WOOD.old });
  F.rod([-0.74, 1.3, 0], [0.74, 1.3, 0], 0.032, mat.wood, { color: WOOD.old });
  // short patched coat, open at the hem so the straw shows
  F.add(geo.lathe([[0.31, 0.55], [0.23, 0.84], [0.19, 1.0], [0.235, 1.26], [0.15, 1.39], [0.06, 1.45]], 11), mat.cloth, { color: colour });
  for (let i = 0; i < 9; i++) { const a = (i / 9) * 6.283; burst([Math.sin(a) * 0.2, 0.6, Math.cos(a) * 0.2], [Math.sin(a) * 0.35, -1, Math.cos(a) * 0.35], 3, 0.24, 0.25); }
  for (const s of [-1, 1]) {
    F.box(0.42, 0.14, 0.11, mat.cloth, s * 0.36, 1.23, 0, { color: colour, roll: s * 0.04 });
    F.box(0.22, 0.34, 0.05, mat.cloth, s * 0.46, 0.93, 0, { color: trim, roll: s * -0.06 });
    burst([s * 0.57, 1.3, 0], [s, -0.15, 0], 11, 0.24, 0.55);
    F.box(0.05, 0.09, 0.13, mat.cloth, s * 0.56, 1.255, 0, { color: STRAW });
    // red rags that flap to frighten the birds
    F.box(0.055, 0.3, 0.008, mat.cloth, s * 0.71, 0.99, 0.02, { color: RED, roll: s * r.float(0.15, 0.5) });
    F.beam([s * 0.015, 1.13, 0.228], [s * 0.11, 1.4, 0.16], 0.035, 0.012, mat.cloth, { color: WHITE });
  }
  F.box(0.11, 0.11, 0.012, mat.cloth, 0.1, 0.66, 0.272, { color: patch, pitch: -0.27, roll: 0.14 });
  F.box(0.09, 0.08, 0.012, mat.cloth, -0.11, 1.14, 0.222, { color: patch, pitch: 0.2, roll: -0.2 });
  // straw rope for a belt
  F.add(geo.cylinder(0.212, 0.212, 0.075, 11, { open: true }), mat.thatch, { y: 0.93, color: STALK });
  for (const k of [-1, 1]) F.rod([k * 0.02, 0.96, 0.21], [k * 0.09, 0.72, 0.28], 0.022, mat.thatch, { color: STALK, top: 0.012 });
  // sacking head with the old drawn face
  F.add(geo.sphere(0.17, 11, 8), mat.cloth, { y: 1.63, scale: [1, 1.07, 0.96], color: BURLAP });
  F.add(geo.cylinder(0.075, 0.075, 0.05, 8, { open: true }), mat.thatch, { y: 1.44, color: STALK });
  burst([0, 1.46, 0.06], [0, -0.45, 0.6], 7, 0.13, 0.55);
  const mark = (w, h, px, py, roll = 0) => F.box(w, h, 0.02, mat.plain, px, py, 0.163 - px * px * 2.2, { color: INK, roll, yaw: px * 6, cast: false });
  for (const s of [-1, 1]) { mark(0.058, 0.012, s * 0.062, 1.694, s * -0.07); mark(0.03, 0.03, s * 0.058, 1.645, 0.78); }
  mark(0.013, 0.062, 0.004, 1.59, -0.1); mark(0.034, 0.012, 0.022, 1.59);
  mark(0.085, 0.014, 0, 1.55, 0.06);
  hat(lib, F, 0, 1.73, -0.03, -0.16);
  // a sparrow who is not frightened at all
  const bx = r.sign() * 0.34;
  F.add(geo.sphere(0.055, 7, 5), mat.plain, { x: bx, y: 1.425, scale: [1.35, 0.95, 0.9], color: [0.2, 0.1, 0.035] });
  F.add(geo.sphere(0.036, 7, 5), mat.plain, { x: bx + 0.07, y: 1.47, color: [0.24, 0.11, 0.035] });
  F.box(0.1, 0.012, 0.035, mat.plain, bx - 0.11, 1.44, 0, { color: [0.09, 0.05, 0.025], roll: -0.3 });
}

/** Flat stones along [[x,z]] laid on the ground. */
export function stepping(lib, r, pts, gap = 0.62) {
  const W = lib.frame(0, 0, 0, 0);
  let carry = 0;
  for (let e = 0; e + 1 < pts.length; e++) {
    const [ax, az] = pts[e], [bx, bz] = pts[e + 1];
    const len = Math.hypot(bx - ax, bz - az);
    for (let s = carry; s < len; s += gap) {
      const x = ax + ((bx - ax) * s) / len + r.float(-0.09, 0.09), z = az + ((bz - az) * s) / len + r.float(-0.09, 0.09);
      W.put('flat', { x, y: lib.ground(x, z) + 0.008, z, scale: [r.float(0.26, 0.38), 0.038, r.float(0.21, 0.32)], yaw: r.float(0, 6), color: mul([1, 0.93, 0.82], r.float(0.55, 0.85)) });
      carry = s + gap - len;
    }
  }
}
