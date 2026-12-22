// The gathering places: tea house, bath house with its hot pool, the mill and its turning wheel, the festival corner.
import * as THREE from 'three';
import { CB, WOOD, hex, mul } from './lib.js';
import { thatchRoof } from './thatch.js';
import { facade, paperWindow, ricebale } from './houses.js';
import { woodpile, basket, barrel, shimenawa, persimmons, hat, bambooFence, BAMBOO, STRAW, VERMILION, INDIGO, WHITE } from './props.js';

const RED_FELT = hex('#c0261c');

function sign(lib, F, text, style, w, h, x, y, z, ry = 0) {
  const s = lib.kit.signs.plane({ text, style, w, h });
  F.add(s.geo, s.mat, { x, y, z, yaw: ry, cast: false });
  // a second face, turned round, so the writing is never mirrored from behind
  F.add(s.geo, s.mat, { x: x - Math.sin(ry) * 0.014, y, z: z - Math.cos(ry) * 0.014, yaw: ry + Math.PI, cast: false });
}

/** Low tea bench spread with red felt. */
export function bench(lib, F, x, z, ry = 0, len = 1.8, y = 0) {
  const { mat } = lib;
  const W = F.sub(x, y, z, ry);
  for (const s of [-1, 1]) for (const k of [-1, 1]) W.box(0.08, 0.38, 0.08, mat.wood, s * (len / 2 - 0.12), 0, k * 0.24, { color: WOOD.dark });
  W.box(len, 0.07, 0.62, mat.wood, 0, 0.36, 0, { color: WOOD.old });
  W.box(len * 0.97, 0.014, 0.66, mat.cloth, 0, 0.432, 0, { color: RED_FELT });
  for (const k of [-1, 1]) W.box(len * 0.97, 0.2, 0.014, mat.cloth, 0, 0.242, k * 0.33, { color: RED_FELT });
  return W;
}

export function teaTray(lib, r, F, x, y, z) {
  const { mat, geo } = lib;
  F.box(0.42, 0.025, 0.3, mat.lacquerBlack, x, y, z, { fine: true });
  F.add(geo.sphere(0.07, 9, 7), mat.bronze, { x: x - 0.1, y: y + 0.085, z, scale: [1, 0.85, 1] });
  F.add(geo.cylinder(0.008, 0.018, 0.1, 5), mat.bronze, { x: x - 0.03, y: y + 0.06, z, roll: -0.9, fine: true });
  for (const [px, pz] of [[0.07, 0.07], [0.13, -0.06]]) F.add(geo.cylinder(0.035, 0.027, 0.065, 9), mat.plain, { x: x + px, y: y + 0.025, z: z + pz, color: hex('#cfd8c6'), fine: true });
  // dango on a plate
  F.add(geo.cylinder(0.11, 0.08, 0.02, 10), mat.plain, { x: x + 0.34, y, z, color: WHITE, fine: true });
  for (let k = 0; k < 2; k++) {
    F.rod([x + 0.25, y + 0.035, z - 0.04 + k * 0.07], [x + 0.47, y + 0.035, z - 0.02 + k * 0.07], 0.004, mat.plain, { color: STRAW, fine: true, cast: false, sides: 4 });
    ['#f0a0b4', '#f3ecdc', '#8fae5b'].forEach((c, i) => F.put('bloom', { x: x + 0.3 + i * 0.047, y: y + 0.038, z: z - 0.035 + k * 0.07 + i * 0.006, scale: 0.62, color: hex(c) }));
  }
}

/** Big red paper parasol (nodate-gasa) with bamboo ribs. */
export function parasol(lib, F, x, z, rad, h, colour = hex('#cf2e1d'), y = 0) {
  const { mat, geo } = lib;
  const P = F.sub(x, y, z, 0.3);
  const N = 22;
  const b = new CB();
  const ring = (rr, py, droop, col) => Array.from({ length: N * 2 + 1 }, (_, i) => {
    const a = (i / (N * 2)) * Math.PI * 2, rib = i % 2 === 0, k = rib ? 1 : 0.985;
    return [Math.cos(a) * rr * k, py - (rib ? 0 : droop), Math.sin(a) * rr * k, a * rr, rr, col];
  });
  b.grid([ring(0.05, h + 0.5, 0, colour), ring(rad * 0.4, h + 0.36, 0.012, colour), ring(rad * 0.75, h + 0.19, 0.03, colour), ring(rad * 0.93, h + 0.06, 0.045, colour)]);
  b.grid([ring(rad * 0.93, h + 0.06, 0.045, mul(WHITE, 0.9)), ring(rad, h, 0.05, mul(WHITE, 0.9))]);
  P.add(b.build(), mat.cloth);
  for (let i = 0; i < N; i++) {
    const a = (i / N) * Math.PI * 2, c = Math.cos(a), s = Math.sin(a);
    P.rod([c * 0.04, h + 0.46, s * 0.04], [c * rad * 0.75, h + 0.168, s * rad * 0.75], 0.011, mat.plain, { color: BAMBOO, fine: true, cast: false, sides: 4 });
    P.rod([c * rad * 0.75, h + 0.168, s * rad * 0.75], [c * rad * 1.015, h - 0.022, s * rad * 1.015], 0.009, mat.plain, { color: BAMBOO, fine: true, cast: false, sides: 4 });
    if (i % 2 === 0) P.rod([c * 0.04, h - 0.25, s * 0.04], [c * rad * 0.45, h + 0.28, s * rad * 0.45], 0.008, mat.plain, { color: BAMBOO, fine: true, cast: false, sides: 4 });
  }
  P.add(geo.cylinder(0.032, 0.038, h + 0.55, 7), mat.plain, { color: BAMBOO });
  P.add(geo.sphere(0.065, 8, 6), mat.lacquerBlack, { y: h + 0.56 });
  P.add(geo.cylinder(0.26, 0.3, 0.12, 8), mat.stone, {});
}

export function teaHouse(lib, r, pad, steam) {
  const { mat, geo, arch, roof } = lib;
  const { x, y, z, yaw } = pad;
  const F = lib.frame(x, y, z, yaw);
  const look = { plaster: hex('#e8d2ac'), noren: '#27355e' };
  F.box(7.9, 0.45, 4.9, mat.stoneWall, 0, -0.1, -0.55);
  // tatami floor with dark borders
  for (let i = 0; i < 6; i++) for (let k = 0; k < 2; k++) {
    const px = -3.0 + i * 1.2, pz = -1.9 + k * 1.8;
    F.box(1.18, 0.1, 1.77, mat.cloth, px, 0.35, pz, { color: mul(hex('#a9a361'), r.float(0.85, 1.1)) });
    for (const s of [-1, 1]) F.box(0.07, 0.008, 1.77, mat.cloth, px + s * 0.555, 0.45, pz, { color: hex('#3d3b2a'), fine: true });
  }
  F.box(7.5, 0.16, 0.14, mat.wood, 0, 0.3, 0.9, { color: WOOD.dark });
  F.box(7.6, 0.08, 0.6, mat.wood, 0, 0.14, 1.28, { color: WOOD.light });
  facade(lib, r, F.sub(0, 0.45, -2.75, Math.PI), 7.3, ['window', 'shoji', 'shoji', 'shoji', 'window'], look);
  for (const s of [-1, 1]) facade(lib, r, F.sub(s * 3.65, 0.45, -1.55, (s * Math.PI) / 2), 2.4, ['window', 'plank'], look);
  for (const px of [-3.65, -1.22, 1.22, 3.65]) {
    F.box(0.17, 2.75, 0.17, mat.wood, px, 0, 1.65, { color: WOOD.old });
    F.put('stone', { x: px, y: 0.05, z: 1.65, scale: [0.22, 0.14, 0.22] });
  }
  F.beam([-3.9, 2.74, 1.65], [3.9, 2.74, 1.65], 0.16, 0.2, mat.wood, { color: WOOD.old });
  for (const s of [-1, 1]) F.beam([s * 3.65, 2.74, 1.75], [s * 3.65, 2.74, -2.85], 0.14, 0.18, mat.wood, { color: WOOD.old });
  thatchRoof(lib, F.sub(0, 2.95, -0.5), r, { w: 9.8, d: 7.2, rise: 2.8, hip: 0.56, thick: 0.46, tint: [1.08, 1.0, 0.86], moss: 0.55, seed: 3, chigi: true });
  sign(lib, F, 'お茶処', 'noren', 2.3, 0.56, 0, 2.36, 1.72);
  for (const px of [-2.43, 2.43]) {
    F.add(arch.noren({ w: 2.1, h: 0.5, strips: 4 }), mat.cloth, { x: px, y: 2.63, z: 1.72, color: hex('#7a2a1d') });
    F.parts(arch.chochin({ r: 0.19, h: 0.44 }), { x: px * 1.55, y: 1.92, z: 2.0 });
    F.glow(px, 0, 2.2, 2.2);
  }
  sign(lib, F, '茶屋', 'kanbanLight', 0.36, 1.15, -3.62, 1.55, 1.76);
  // counter and shelves
  F.box(2.2, 0.62, 0.55, mat.wood, -2.2, 0.45, 0.35, { color: WOOD.mid });
  F.box(2.36, 0.07, 0.68, mat.wood, -2.2, 1.07, 0.35, { color: WOOD.light });
  teaTray(lib, r, F, -2.75, 1.14, 0.35);
  teaTray(lib, r, F, -1.8, 1.14, 0.38);
  for (const py of [1.45, 2.05]) {
    F.box(2.3, 0.05, 0.32, mat.wood, 2.2, py, -2.52, { color: WOOD.old });
    for (let px = 1.25; px < 3.2; px += r.float(0.24, 0.34)) F.add(geo.lathe([[0.001, 0], [0.08, 0], [0.11, 0.1], [0.08, 0.2], [0.05, 0.23], [0.06, 0.25], [0.001, 0.26]], 8), mat.plain, { x: px, y: py + 0.05, z: -2.52, scale: r.float(0.75, 1.15), color: hex(r.pick(['#7a4a33', '#37506a', '#d8ceb8', '#5d6b45'])) });
  }
  // sunken hearth with an iron kettle
  F.box(1.0, 0.06, 1.0, mat.wood, 1.6, 0.45, -0.7, { color: WOOD.black });
  F.box(0.74, 0.02, 0.74, mat.sand, 1.6, 0.51, -0.7, { color: [0.45, 0.42, 0.4] });
  F.box(0.22, 0.03, 0.2, mat.lanternWarm, 1.6, 0.525, -0.7, { color: [1, 0.35, 0.1], cast: false });
  F.add(geo.lathe([[0.001, 0], [0.13, 0.01], [0.2, 0.1], [0.17, 0.2], [0.08, 0.24], [0.04, 0.27], [0.001, 0.28]], 10), mat.lacquerBlack, { x: 1.6, y: 0.68, z: -0.7 });
  F.rod([1.6, 0.96, -0.7], [1.6, 3.5, -0.7], 0.016, mat.wood, { color: WOOD.black });
  const k = F.at(1.6, 0.98, -0.7);
  steam(1, k.x, k.y, k.z, 10, { size: 0.16, rise: 1.0, life: 2.6 });
  F.glow(1.6, 0.46, -0.7, 1.6);

  // out front: benches under parasols
  const seats = [[-2.6, 3.5, 0.18], [0.45, 3.9, -0.05], [3.2, 3.2, -0.32]];
  seats.forEach(([px, pz, ry], i) => {
    const W = bench(lib, F, px, pz, ry, i === 1 ? 2.1 : 1.8);
    teaTray(lib, r, W, -0.12, 0.446, 0);
    W.spot('tea', 0.6, 0.45, 0, 0, { pose: 'sit' });
    W.spot('tea', -0.6, 0.45, 0, 0, { pose: 'sit' });
  });
  parasol(lib, F, -3.55, 3.2, 1.5, 2.3);
  parasol(lib, F, 4.0, 2.7, 1.3, 2.1);
  F.spot('vendor', -2.2, 0.45, -0.3, 0);
  F.spot('sit', 2.6, 0.45, 0.7, 0, { pose: 'sit' });
  // nobori banners
  for (const [px, pz, text, style] of [[-4.9, 3.2, '団子', 'banner'], [5.0, 2.2, '抹茶', 'bannerRed']]) {
    F.rod([px, 0, pz], [px, 3.0, pz], 0.03, mat.plain, { color: BAMBOO });
    F.rod([px, 2.92, pz], [px + 0.62, 2.92, pz], 0.018, mat.plain, { color: BAMBOO });
    sign(lib, F, text, style, 0.55, 2.0, px + 0.32, 1.9, pz);
  }
  // water basin and lantern
  F.add(geo.lathe([[0.3, 0], [0.4, 0.2], [0.42, 0.5], [0.3, 0.52], [0.27, 0.4], [0.001, 0.4]], 10), mat.stone, { x: 5.0, z: -0.4 });
  F.add(geo.cylinder(0.27, 0.27, 0.02, 12), mat.lacquerBlack, { x: 5.0, y: 0.47, z: -0.4, color: [0.5, 0.75, 0.9] });
  F.rod([5.62, 0, -0.55], [5.62, 0.82, -0.55], 0.045, mat.plain, { color: BAMBOO });
  F.rod([5.66, 0.76, -0.55], [5.15, 0.66, -0.45], 0.03, mat.plain, { color: BAMBOO });
  F.parts(arch.stoneLantern({ h: 1.5 }), { x: -5.1, z: 0.8 });
  F.glow(-5.1, 0, 0.8, 1.7);
  barrel(lib, F, 4.3, 0, -1.9);
  woodpile(lib, r, F, -4.35, -1.3, 2.3, 6, Math.PI / 2);
  const a = F.at(-5.8, 0, 0.2), b = F.at(-5.6, 0, -4.6), c = F.at(3.6, 0, -4.8), d = F.at(6.0, 0, -1.6);
  bambooFence(lib, r, [[a.x, a.z], [b.x, b.z], [c.x, c.z], [d.x, d.z]], 1.15);
  F.claim(0, 0.6, 12.5, 11);
  return F;
}

export function bathHouse(lib, r, x, z, yaw, steam, water) {
  const { mat, geo, arch, roof } = lib;
  const { lo, hi } = lib.span(x, z, 9, 7, yaw);
  const F = lib.frame(x, hi - 0.1, z, yaw);
  const look = { plaster: hex('#e9dcc0'), noren: '#1f2f5a' };
  const bw = 7.2, bd = 5.0, fy = 0.45;
  const yard = (lx, lz) => { const p = F.at(lx, 0, lz); return lib.ground(p.x, p.z) - (hi - 0.1) + 0.02; }; // people in the yard stand on the slope
  F.box(bw + 0.5, fy + hi - lo + 0.1, bd + 0.5, mat.stoneWall, 0, lo - hi, 0);
  F.box(bw - 0.85, 3.2, bd - 0.85, mat.interior, 0, fy, 0);
  facade(lib, r, F.sub(0, fy, bd / 2, 0), bw, ['plank', 'window', 'door', 'window', 'plank'], look, 2.55);
  facade(lib, r, F.sub(0, fy, -bd / 2, Math.PI), bw, ['plank', 'window', 'plank', 'window', 'plank'], look, 2.55);
  for (const s of [-1, 1]) facade(lib, r, F.sub((s * bw) / 2, fy, 0, (s * Math.PI) / 2), bd, ['window', 'plank', 'window'], look, 2.55);
  F.parts(roof.make({ type: 'irimoya', w: bw + 2.4, d: bd + 2.5, rise: 2.3, detail: 2, ornament: 'oni' }).parts, { y: fy + 2.62 });
  // steam vent on the ridge
  const vy = fy + 2.62 + 1.95;
  F.box(1.9, 0.75, 1.1, mat.wood, 0, vy, 0, { color: WOOD.dark });
  for (let i = -4; i <= 4; i++) F.box(0.07, 0.55, 0.04, mat.wood, i * 0.2, vy + 0.1, 0.57, { color: WOOD.old });
  F.parts(roof.make({ type: 'gable', w: 2.7, d: 2.0, rise: 0.62, detail: 1, ornament: 'oni', thickness: 0.1 }).parts, { y: vy + 0.72 });
  const vent = F.at(0, vy + 0.6, 0);
  steam(1, vent.x, vent.y, vent.z, 14, { size: 0.55, rise: 2.8, life: 4.5 });
  // boiler chimney
  F.box(0.55, 6.4, 0.55, mat.wood, -2.7, 0, -bd / 2 - 0.45, { color: WOOD.black });
  for (const h of [1.6, 3.4, 5.2]) F.box(0.63, 0.1, 0.63, mat.bronze, -2.7, h, -bd / 2 - 0.45);
  F.box(0.85, 0.08, 0.85, mat.wood, -2.7, 6.62, -bd / 2 - 0.45, { color: WOOD.old });
  const ch = F.at(-2.7, 6.75, -bd / 2 - 0.45);
  steam(0, ch.x, ch.y, ch.z, 28, { size: 0.42, rise: 8, life: 9 });
  woodpile(lib, r, F, 0.7, -bd / 2 - 0.52, 3.8, 8, 0);
  F.spot('carry', 3.4, yard(3.4, -bd / 2 - 1.3), -bd / 2 - 1.3, Math.PI / 2);
  // the big hot-water curtain and signs
  sign(lib, F, 'ゆ', 'noren', 1.45, 1.0, 0, fy + 1.62, bd / 2 + 0.2);
  F.rod([-0.85, fy + 2.14, bd / 2 + 0.2], [0.85, fy + 2.14, bd / 2 + 0.2], 0.028, mat.wood, { color: WOOD.dark });
  sign(lib, F, '湯屋', 'kanban', 0.42, 1.25, 1.15, fy + 1.3, bd / 2 + 0.14);
  for (const s of [-1, 1]) F.parts(arch.chochin({ r: 0.24, h: 0.55, body: mat.lanternWarm }), { x: s * 2.0, y: fy + 1.75, z: bd / 2 + 0.55 });
  for (const k of [0, 1, 2]) F.box(2.3 - k * 0.1, 0.15, 0.36, mat.stone, 0, fy - 0.18 * (k + 1), bd / 2 + 0.3 + k * 0.33);
  F.glow(0, 0, bd / 2 + 1.7, 3);
  bench(lib, F, -2.6, bd / 2 + 1.5, 0.15, 1.7, 0.02).spot('sit', 0.3, 0.45, 0, 0, { pose: 'sit' });
  barrel(lib, F, 3.3, 0.05, bd / 2 + 0.6, 1.05);
  F.spot('sweep', 2.4, yard(2.4, bd / 2 + 2.4), bd / 2 + 2.4, -0.6);

  // open-air hot pool
  const px = 7.9, pz = 0.9, rx = 2.7, rz = 2.25;
  const pw = F.at(px, 0, pz);
  const ground = lib.ground(pw.x, pw.z) - F.at(0, 0, 0).y;
  const surface = ground + 0.36;
  const disc = (rad, y) => {
    const b = new CB();
    const c = b.vert(0, y, 0, 0, 0);
    const ids = Array.from({ length: 25 }, (_, i) => { const a = (i / 24) * Math.PI * 2; return b.vert(Math.cos(a) * rx * rad, y, Math.sin(a) * rz * rad, Math.cos(a) * rx, Math.sin(a) * rz); });
    for (let i = 0; i < 24; i++) b.tri(c, ids[i + 1], ids[i]);
    return b.build();
  };
  F.add(disc(1.02, surface), water, { x: px, z: pz, cast: false });
  F.add(geo.cylinder(1, 1, 1.0, 24, { open: true }), mat.rock, { x: px, y: surface - 0.98, z: pz, scale: [rx + 0.28, 1, rz + 0.28], color: [0.7, 0.66, 0.62] });
  for (let i = 0; i < 26; i++) {
    const a = (i / 26) * Math.PI * 2 + r.float(-0.08, 0.08), s = r.float(0.3, 0.55) * (i % 7 === 3 ? 1.7 : 1);
    F.put('boulder', { x: px + Math.cos(a) * (rx + 0.22), y: surface - 0.1 + r.float(-0.05, 0.08), z: pz + Math.sin(a) * (rz + 0.22), scale: [s, s * r.float(0.55, 0.9), s * r.float(0.8, 1.1)], yaw: r.float(0, 6), color: mul([1.35, 1.25, 1.1], r.float(0.85, 1.15)) });
  }
  for (const [a, rr] of [[0.6, 0.5], [2.2, 0.62], [3.9, 0.55], [5.3, 0.45]]) F.spot('sit', px + Math.cos(a) * rx * rr, surface - 0.62, pz + Math.sin(a) * rz * rr, Math.atan2(-Math.cos(a), -Math.sin(a)), { pose: 'sit', onsen: true });
  for (let i = 0; i < 6; i++) steam(1, pw.x + r.float(-1.7, 1.7), F.at(0, surface + 0.05, 0).y, pw.z + r.float(-1.4, 1.4), 7, { size: 0.6, rise: 2.4, life: 5.5 });
  // boardwalk from the house, stacked wooden buckets, towel rail, lantern
  for (let k = 0; k < 9; k++) F.box(0.27, 0.07, 2.3, mat.wood, bw / 2 + 0.34 + k * 0.29, surface - 0.04, pz + 0.1, { color: mul(WOOD.light, r.float(0.7, 1.0)), pitch: 0 });
  for (const k of [-1, 1]) for (let i = 0; i < 3; i++) F.box(0.14, 0.7, 0.14, mat.wood, bw / 2 + 0.4 + i * 1.15, surface - 0.74, pz + 0.1 + k, { color: WOOD.dark });
  const pail = (qx, qy, qz) => {
    F.add(geo.cylinder(0.17, 0.15, 0.2, 11, { open: true }), mat.wood, { x: qx, y: qy, z: qz, color: WOOD.pale });
    F.add(geo.cylinder(0.172, 0.172, 0.025, 11, { open: true }), mat.bronze, { x: qx, y: qy + 0.04, z: qz, fine: true });
    F.add(geo.cylinder(0.145, 0.145, 0.015, 11), mat.wood, { x: qx, y: qy + 0.02, z: qz, color: WOOD.light });
  };
  for (const [qx, qy] of [[0, 0], [0.36, 0], [0.72, 0], [0.18, 0.21], [0.54, 0.21], [0.36, 0.42]]) pail(bw / 2 + 0.55 + qx, surface + 0.03, pz - 0.85 + qy * 0.1);
  F.parts(arch.stoneLantern({ h: 1.7 }), { x: px + rx + 0.75, y: ground - 0.05, z: pz + 1.5 });
  F.glow(px + rx, ground, pz + 1.4, 2.2);
  // tall bamboo screen behind the pool
  const screen = (ax, az, bx, bz, h) => {
    const len = Math.hypot(bx - ax, bz - az), n = Math.round(len / 0.072);
    for (let i = 0; i <= n; i++) {
      const sx = ax + ((bx - ax) * i) / n, sz = az + ((bz - az) * i) / n, p = F.at(sx, 0, sz), gy = lib.ground(p.x, p.z) - F.at(0, 0, 0).y;
      F.rod([sx, gy - 0.1, sz], [sx, gy + h + r.float(-0.04, 0.04), sz], 0.043, mat.plain, { color: mul(BAMBOO, r.float(0.45, 0.8)), sides: 4 });
    }
    for (const k of [0.3, 0.85]) F.beam([ax, ground + h * k, az], [bx, ground + h * k, bz], 0.14, 0.06, mat.wood, { color: WOOD.dark });
  };
  screen(bw / 2 + 0.6, -2.4, px + rx + 0.3, -2.5, 1.95);
  screen(px + rx + 0.3, -2.5, px + rx + 1.1, 0.4, 1.95);
  F.claim(2.2, 0.2, 17, 9.5);
  return F;
}

/** The mill house and the water wheel dipping into the village stream. Returns the wheel group. */
export function mill(lib, r, ctx, steam) {
  const { mat, geo, kit } = lib;
  const W = ctx.layout.WATER_WHEEL;
  const R = W.radius;
  const cx = -185.65, cz = W.z, level = 5.76, cy = level + R - 0.5;
  // ---- the wheel, built around its axle (axle along x) ----
  const wheel = new THREE.Group();
  wheel.name = 'water-wheel';
  wheel.position.set(cx, cy, cz);
  const batch = new kit.Batch({ name: 'wheel', cellSize: 1000 });
  const put = (g, m, t) => batch.add(g, m, t);
  const spar = (a, b, w, h, x, color) => {
    const dy = b[0] - a[0], dz = b[1] - a[1], len = Math.hypot(dy, dz);
    put(geo.box(w, h, len, { centered: true }), mat.wood, { x, y: (a[0] + b[0]) / 2, z: (a[1] + b[1]) / 2, pitch: -Math.atan2(dy, dz), color });
  };
  const N = 24;
  const onRim = (k, rad) => { const a = (k / N) * Math.PI * 2; return [Math.sin(a) * rad, Math.cos(a) * rad]; };
  for (const x of [-0.5, 0.5]) for (let k = 0; k < N; k++) {
    spar(onRim(k - 0.04, R - 0.08), onRim(k + 1.04, R - 0.08), 0.12, 0.2, x, mul(WOOD.old, k % 2 ? 0.95 : 1.08));
    spar(onRim(k - 0.04, R - 0.72), onRim(k + 1.04, R - 0.72), 0.1, 0.13, x, WOOD.dark);
    if (k % 3 === 0) {
      spar([0, 0], onRim(k, R - 0.1), 0.13, 0.15, x * 0.86, WOOD.old);
      put(geo.box(0.16, 0.24, 0.1, { centered: true }), mat.lacquerBlack, { x, y: onRim(k, R - 0.08)[0], z: onRim(k, R - 0.08)[1], pitch: -(k / N) * Math.PI * 2, color: [1.6, 1.4, 1.2] });
    }
  }
  for (let k = 0; k < 20; k++) {
    const a = (k / 20) * Math.PI * 2;
    put(geo.box(1.14, 0.06, 0.62, { centered: true }), mat.wood, { y: Math.sin(a) * (R - 0.16), z: Math.cos(a) * (R - 0.16), pitch: -a, color: mul(WOOD.mid, r.float(0.6, 0.85)) });
    const lip = a + 0.055;
    put(geo.box(1.14, 0.3, 0.05, { centered: true }), mat.wood, { y: Math.sin(lip) * (R + 0.12), z: Math.cos(lip) * (R + 0.12), pitch: -lip + Math.PI / 2 - 0.5, color: mul(WOOD.old, r.float(0.8, 1.05)) });
  }
  put(geo.cylinder(0.34, 0.34, 1.35, 12), mat.wood, { x: 0.675, roll: Math.PI / 2, color: WOOD.dark });
  for (const x of [-0.6, 0.6]) put(geo.cylinder(0.37, 0.37, 0.09, 12, { open: true }), mat.lacquerBlack, { x: x + 0.045, roll: Math.PI / 2 });
  put(geo.cylinder(0.13, 0.13, 4.3, 10), mat.wood, { x: 1.0, roll: Math.PI / 2, color: WOOD.black });
  batch.build(wheel);
  ctx.root.add(wheel);
  ctx.onUpdate((t) => { wheel.rotation.x = -t * 0.55; wheel.updateMatrixWorld(); });

  // ---- static bearings, posts and splashes ----
  const S = lib.frame(cx, 0, cz, 0);
  const bed = 4.2;
  for (const k of [-1, 1]) S.rod([0.98, bed, k * 0.75], [0.98, cy + 0.05, k * 0.1], 0.11, mat.wood, { color: WOOD.dark });
  S.box(0.34, 0.26, 0.5, mat.wood, 0.98, cy - 0.28, 0, { color: WOOD.black });
  S.beam([0.98, level + 0.8, -0.55], [0.98, level + 0.8, 0.55], 0.1, 0.12, mat.wood, { color: WOOD.dark });
  for (const k of [-0.95, 0.95]) S.box(0.2, cy - 6.2, 0.2, mat.wood, -1.9, 6.2, k * 0.35, { color: WOOD.dark });
  S.box(0.42, 0.3, 1.1, mat.wood, -1.9, cy - 0.3, 0, { color: WOOD.old });
  steam(2, cx, level + 0.05, cz + 0.55, 70, { size: 0.07, life: 0.75, vel: [0.0, 2.6, 2.2], spread: [0.5, 0.25, 0.4] });
  steam(2, cx, cy - 1.0, cz + 2.55, 55, { size: 0.055, life: 0.62, vel: [0.0, -0.2, 0.3], spread: [0.5, 0.9, 0.3] });
  steam(2, cx, level + 0.02, cz - 0.9, 30, { size: 0.09, life: 0.55, vel: [0.0, 1.4, -1.1], spread: [0.55, 0.05, 0.3] });
  steam(1, cx, level + 0.1, cz + 1.3, 7, { size: 0.3, rise: 0.7, life: 2.2 });
  // water sheeting off the paddles as they climb, and dripping from the crown
  for (let k = 0; k < 7; k++) {
    const a = -0.2 + k * 0.3, y = cy + Math.sin(a) * (R + 0.15), z = cz + Math.cos(a) * (R + 0.15);
    steam(2, cx, y, z, 22, { size: 0.045, life: Math.sqrt(Math.max(0.4, y - level) / 4.9), vel: [0.0, 0.1, -0.2], spread: [0.55, 0.06, 0.1] });
  }
  for (const k of [-0.9, 0.9]) steam(2, cx, cy + R - 0.1, cz + k, 14, { size: 0.04, life: 0.9, vel: [0.0, 0.3, k * 0.4], spread: [0.55, 0.05, 0.4] });

  // ---- mill house ----
  const hx = -190.9;
  const { lo, hi } = lib.span(hx, cz, 4.8, 6.2);
  const F = lib.frame(hx, hi - 0.05, cz, 0);
  const look = { plaster: hex('#e6d6b6'), noren: '#5a3a22' };
  const bw = 4.5, bd = 5.8, fy = 0.5;
  F.box(bw + 0.4, fy + hi - lo + 0.3, bd + 0.4, mat.stoneWall, 0, lo - hi - 0.3, 0);
  F.box(bw - 0.85, 2.9, bd - 0.85, mat.interior, 0, fy, 0);
  facade(lib, r, F.sub(0, fy, bd / 2, 0), bw, ['plaster', 'door', 'window'], look, 2.45);
  facade(lib, r, F.sub(0, fy, -bd / 2, Math.PI), bw, ['plank', 'window', 'plank'], look, 2.45);
  facade(lib, r, F.sub(bw / 2, fy, 0, Math.PI / 2), bd, ['plank', 'plank', 'plank', 'window'], look, 2.45);
  facade(lib, r, F.sub(-bw / 2, fy, 0, -Math.PI / 2), bd, ['window', 'plaster', 'window'], look, 2.45);
  const R2 = thatchRoof(lib, F.sub(0, fy + 2.6, 0, Math.PI / 2), r, { w: bd + 1.6, d: bw + 1.7, rise: 2.9, hip: 0.4, thick: 0.52, tint: [0.92, 0.86, 0.78], moss: 0.85, seed: 5 });
  const top = F.at(0, fy + 2.6 + 3.3, -1.2);
  steam(0, top.x, top.y, top.z, 18, { size: 0.3, rise: 6, life: 8 });
  // rice bales, millstone, hand cart, sacks of flour
  for (const [px, py] of [[-1.55, 0], [-1.55, 0.5], [-0.7, 0]]) ricebale(lib, F, px - 0.2, py + 0.05, bd / 2 + 0.75, 0);
  F.add(geo.lathe([[0.12, 0.02], [0.55, 0], [0.6, 0.08], [0.55, 0.19], [0.12, 0.2], [0.12, 0.02]], 16), mat.stone, { x: bw / 2 + 0.2, y: 0.62, z: bd / 2 - 0.5, roll: -1.35, color: [0.5, 0.47, 0.42] });
  const C = F.sub(1.5, 0.1, bd / 2 + 1.7, -0.5);
  C.box(1.0, 0.09, 1.6, mat.wood, 0, 0.45, 0, { color: WOOD.mid });
  for (const s of [-1, 1]) {
    C.box(0.06, 0.22, 1.6, mat.wood, s * 0.5, 0.54, 0, { color: WOOD.old });
    C.rod([s * 0.42, 0.5, 0.8], [s * 0.3, 0.3, 1.75], 0.035, mat.wood, { color: WOOD.old });
    for (let k = 0; k < 12; k++) {
      const a = (k / 12) * 6.2832, b = ((k + 1) / 12) * 6.2832;
      C.beam([s * 0.62, 0.43 + Math.sin(a) * 0.42, Math.cos(a) * 0.42], [s * 0.62, 0.43 + Math.sin(b) * 0.42, Math.cos(b) * 0.42], 0.07, 0.07, mat.wood, { color: WOOD.dark });
      if (k % 2 === 0) C.rod([s * 0.62, 0.43, 0], [s * 0.62, 0.43 + Math.sin(a) * 0.4, Math.cos(a) * 0.4], 0.022, mat.wood, { color: WOOD.old, sides: 5 });
    }
  }
  for (const [px, pz] of [[-0.2, -0.45], [0.22, 0.05], [-0.18, 0.42]]) C.add(geo.lathe([[0.001, 0], [0.19, 0.02], [0.22, 0.18], [0.15, 0.32], [0.05, 0.37], [0.08, 0.43], [0.001, 0.42]], 9), mat.cloth, { x: px, y: 0.54, z: pz, color: hex('#cbb488') });
  basket(lib, r, F, -bw / 2 - 0.45, 0.05, bd / 2 - 0.2, hex('#e8dfc4'));
  // ---- the two faces that look over the stream: a miller's clutter and lamps ----
  const yardY = (lx, lz) => { const q = F.at(lx, 0, lz); return lib.ground(q.x, q.z) - F.at(0, 0, 0).y; };
  const north = -bd / 2 - 0.42, east = bw / 2 + 0.3;
  persimmons(lib, r, F, -1.85, -0.35, fy + 2.3, north - 0.1);
  F.parts(lib.arch.chochin({ r: 0.2, h: 0.46, body: mat.lanternWarm }), { x: bw / 2 + 0.3, y: fy + 1.72, z: -bd / 2 - 0.32 });
  F.parts(lib.arch.chochin({ r: 0.18, h: 0.42, body: mat.lanternRed }), { x: bw / 2 + 0.55, y: fy + 1.78, z: 1.95 });
  F.glow(bw / 2 + 0.7, yardY(bw / 2 + 0.7, -bd / 2 - 0.6), -bd / 2 - 0.6, 1.7);
  for (const [bx, by] of [[0.4, 0], [1.35, 0], [0.87, 0.47]]) ricebale(lib, F, bx, by + 0.02, north - 0.05);
  // straw raincoat and two sedge hats on their pegs
  F.add(geo.lathe([[0.42, 0], [0.3, 0.32], [0.2, 0.62], [0.07, 0.8], [0.001, 0.81]], 10), mat.thatch, { x: east - 0.05, y: fy + 0.62, z: -1.75, scale: [0.34, 1, 1], color: [1.55, 1.25, 0.72] });
  for (let k = 0; k < 14; k++) {
    const z = -1.75 + (k - 6.5) * 0.058;
    F.rod([east, fy + 0.7, z], [east + 0.04, fy + 0.48 - r.float(0, 0.1), z + r.float(-0.04, 0.04)], 0.012, mat.thatch, { color: [1.7, 1.35, 0.75], top: 0.002, sides: 3, cast: false });
  }
  for (const [hz, hy] of [[-0.8, 1.62]]) F.add(geo.lathe([[0.001, 0.15], [0.06, 0.13], [0.33, 0], [0.31, -0.012], [0.001, 0.11]], 12), mat.thatch, { x: east - 0.04, y: fy + hy, z: hz, roll: -Math.PI / 2, color: [1.7, 1.45, 0.9] });
  // braids of seed corn drying
  F.rod([east, fy + 2.3, 0.0], [east, fy + 2.3, 1.25], 0.028, mat.plain, { color: BAMBOO });
  for (let k = 0; k < 6; k++) for (let j = 0; j < 4; j++) F.put('veg', { x: east + 0.02, y: fy + 2.18 - j * 0.15, z: 0.1 + k * 0.21 + (j % 2) * 0.04, scale: [0.048, 0.092, 0.048], color: j === 3 ? [0.9, 0.3, 0.02] : [1.0, 0.64, 0.05], yaw: r.float(0, 6) });
  barrel(lib, F, east + 0.22, yardY(east + 0.22, 0.55), 0.55, 0.95);
  barrel(lib, F, east + 0.3, yardY(east + 0.3, 1.3), 1.3, 0.75);
  sign(lib, F, '水車小屋', 'kanban', 0.34, 1.25, bw / 2 + 0.16, fy + 1.35, 2.45, Math.PI / 2);
  F.spot('carry', 0.3, 0.05, bd / 2 + 1.7, 0.4);
  F.spot('woodwork', -3.4, 0, 1.2, Math.PI / 2);
  F.claim(0.5, 0.5, 8, 9);
  // a small sluice upstream
  const G = lib.frame(-184.9, 0.5, -47, -0.03);
  for (const px of [-2.1, -0.7, 0.7, 2.1]) G.box(0.18, 2.6, 0.18, mat.wood, px, 4.4, 0, { color: WOOD.dark });
  G.beam([-2.3, 6.85, 0], [2.3, 6.85, 0], 0.16, 0.18, mat.wood, { color: WOOD.old });
  G.box(1.2, 0.8, 0.08, mat.wood, -1.4, 5.45, 0, { color: WOOD.old });
  G.box(1.2, 0.8, 0.08, mat.wood, 1.4, 5.2, 0, { color: WOOD.old });
  for (const px of [-2.6, 2.6]) for (let i = 0; i < 4; i++) G.put('boulder', { x: px + r.float(-0.3, 0.3), y: 6.0 + r.float(-0.2, 0.25), z: r.float(-0.7, 0.7), scale: r.float(0.3, 0.6), yaw: r.float(0, 6) });
  streamside(lib, r, ctx);
  return wheel;
}

/** Irises, rushes and mossy stones along the mill reach, so the banks do not read as bare gravel. */
function streamside(lib, r, ctx) {
  const { layout } = ctx;
  const W = lib.frame(0, 0, 0, 0);
  const centre = (z) => (z < -32 ? -184 : -184 + ((z + 32) / 24) * 2);
  const surface = (z) => layout.waterAt(centre(z), z)?.level ?? 5.8;
  const bridges = layout.bridges.filter((b) => b.kind === 'village');
  const underBridge = (x, z) => bridges.some((b) => {
    const dx = b.b[0] - b.a[0], dz = b.b[2] - b.a[2], k = Math.max(0, Math.min(1, ((x - b.a[0]) * dx + (z - b.a[2]) * dz) / (dx * dx + dz * dz)));
    return Math.hypot(x - b.a[0] - dx * k, z - b.a[2] - dz * k) < b.width / 2 + 0.5;
  });
  for (const side of [-1, 1]) {
    for (let z = -54; z < -15; z += 0.62) {
      // the wheel and its race stay clear: beside them the planting keeps to the foot of the mill wall
      const byWheel = side < 0 && z > -35.4 && z < -26.8;
      const x = centre(z) + side * (byWheel ? 3.3 + r.float(-0.2, 0.7) : 2.0 + r.float(-0.12, 0.3));
      if (underBridge(x, z)) continue;
      const y = Math.max(lib.ground(x, z), surface(z) - 0.1);
      const clump = Math.sin(z * 1.7 + side * 2.1) + Math.sin(z * 0.63 + side);
      if (clump > 0.35) W.put('iris', { x: x + r.float(-0.15, 0.15), y: y - 0.03, z, yaw: r.float(0, 6.3), scale: r.float(0.75, 1.15) });
      for (let k = 0; k < 3; k++) {
        const tx = x + side * r.float(-0.2, 0.9), tz = z + r.float(-0.35, 0.35);
        W.put('tuft', { x: tx, y: Math.max(lib.ground(tx, tz), surface(tz) - 0.1) - 0.03, z: tz, yaw: r.float(0, 6.3), scale: [r.float(0.9, 1.4), r.float(1.0, 2.1), r.float(0.9, 1.4)] });
      }
      if (r.chance(0.3)) {
        const sx = x - side * r.float(0.05, 0.35);
        W.put('stone', { x: sx, y: surface(z) + 0.01, z: z + r.float(-0.3, 0.3), scale: [r.float(0.16, 0.34), r.float(0.1, 0.2), r.float(0.16, 0.34)], yaw: r.float(0, 6), color: [0.8, 0.86, 0.66] });
      }
      if (clump < -0.9 && r.chance(0.5)) W.put(r.pick(['posyGold', 'posyWhite', 'posyPink']), { x: x + side * r.float(0.4, 1.0), y: lib.ground(x + side * 0.7, z) - 0.02, z, yaw: r.float(0, 6.3), scale: r.float(0.8, 1.2) });
    }
  }
}

function yatai(lib, r, x, y, z, yaw, kind, steam) {
  const { mat, geo, arch } = lib;
  const F = lib.frame(x, y, z, yaw); // front (+z) faces the customers
  const stripes = { dango: ['#b93022', '#efe6d2'], goldfish: ['#2b4a7a', '#efe6d2'], masks: ['#6d2b55', '#e8c56a'], fruit: ['#3f6a45', '#efe6d2'] }[kind];
  for (const s of [-1, 1]) {
    F.box(0.09, 2.45, 0.09, mat.wood, s * 1.2, -0.35, 0.55, { color: WOOD.old });
    F.box(0.09, 2.75, 0.09, mat.wood, s * 1.2, -0.35, -0.65, { color: WOOD.old });
    F.box(0.06, 0.9, 1.1, mat.wood, s * 1.12, -0.05, 0.0, { color: WOOD.old });
  }
  for (let i = 0; i < 9; i++) F.box(0.305, 0.03, 1.85, mat.cloth, -1.22 + i * 0.305, 2.22, 0.0, { pitch: 0.2, color: hex(stripes[i % 2]) });
  for (let i = 0; i < 9; i++) F.box(0.29, 0.2, 0.015, mat.cloth, -1.22 + i * 0.305, 1.86, 0.93, { color: hex(stripes[(i + 1) % 2]) });
  F.box(2.4, 0.85, 0.07, mat.wood, 0, -0.05, 0.56, { color: WOOD.mid });
  F.box(2.5, 0.07, 0.72, mat.wood, 0, 0.82, 0.34, { color: WOOD.light });
  const text = { dango: '団子', goldfish: '金魚', masks: 'お面', fruit: '果物' }[kind];
  sign(lib, F, text, kind === 'dango' || kind === 'masks' ? 'norenRed' : 'noren', 1.1, 0.4, 0, 1.64, 0.94);
  for (const s of [-1, 1]) F.parts(arch.chochin({ r: 0.15, h: 0.36, body: s > 0 ? mat.lanternWarm : mat.lanternRed }), { x: s * 1.34, y: 1.45, z: 0.82 });
  const lit = F.at(0, 0, 1.4);
  F.glow(0, lib.ground(lit.x, lit.z) - F.at(0, 0, 0).y, 1.4, 1.8);
  if (kind === 'dango') {
    F.box(0.95, 0.14, 0.34, mat.lacquerBlack, -0.55, 0.89, 0.34);
    F.box(0.85, 0.02, 0.22, mat.lanternWarm, -0.55, 1.03, 0.34, { color: [1, 0.32, 0.08], cast: false });
    for (let k = 0; k < 8; k++) {
      const px = -0.95 + k * 0.115;
      F.rod([px, 1.07, 0.12], [px, 1.07, 0.56], 0.006, mat.plain, { color: STRAW, fine: true, sides: 4, cast: false });
      for (let i = 0; i < 3; i++) F.put('bloom', { x: px, y: 1.075, z: 0.25 + i * 0.07, scale: 0.85, color: hex(k % 2 ? '#c98a3f' : ['#f0a0b4', '#f3ecdc', '#8fae5b'][i]) });
    }
    const p = F.at(-0.55, 1.1, 0.34);
    steam(1, p.x, p.y, p.z, 8, { size: 0.2, rise: 1.3, life: 2.8 });
    for (const px of [0.3, 0.75]) F.add(geo.cylinder(0.16, 0.12, 0.05, 10), mat.plain, { x: px, y: 0.89, z: 0.35, color: WHITE });
  } else if (kind === 'goldfish') {
    F.add(geo.cylinder(0.85, 0.8, 0.14, 4, { open: true }), mat.wood, { y: 0.9, z: 0.3, yaw: Math.PI / 4, scale: [1.6, 1, 0.55], color: WOOD.pale });
    F.box(1.86, 0.03, 0.62, mat.plain, 0, 0.93, 0.3, { color: hex('#4f8fb5') });
    for (let i = 0; i < 24; i++) {
      const px = r.float(-0.8, 0.8), pz = r.float(0.06, 0.54), ry = r.float(0, 6.3);
      F.put('veg', { x: px, y: 0.965, z: pz, yaw: ry, scale: [0.022, 0.012, 0.055], color: r.chance(0.8) ? hex('#f2661d') : hex('#f6efe2') });
    }
  } else if (kind === 'masks') {
    F.box(2.2, 1.0, 0.04, mat.wood, 0, 0.95, -0.58, { color: WOOD.dark });
    for (let i = 0; i < 4; i++) for (let k = 0; k < 2; k++) {
      const px = -0.78 + i * 0.52, py = 1.2 + k * 0.46;
      const face = hex(['#f4eee2', '#c8301f', '#f4eee2', '#e9a82c', '#3c5f8f', '#f4eee2', '#c8301f', '#f4eee2'][i + k * 4]);
      F.add(geo.sphere(0.15, 10, 8), mat.plain, { x: px, y: py, z: -0.54, scale: [1, 1.12, 0.42], color: face });
      for (const s of [-1, 1]) {
        F.add(geo.cylinder(0.001, 0.05, 0.12, 4), mat.plain, { x: px + s * 0.09, y: py + 0.11, z: -0.53, roll: -s * 0.4, color: face });
        F.box(0.05, 0.015, 0.012, mat.plain, px + s * 0.055, py + 0.025, -0.47, { roll: s * 0.45, color: [0.03, 0.02, 0.02], fine: true, cast: false });
      }
      F.box(0.07, 0.018, 0.012, mat.plain, px, py - 0.07, -0.47, { color: hex('#8a1d12'), fine: true, cast: false });
    }
    for (let i = 0; i < 6; i++) F.add(geo.cylinder(0.01, 0.1, 0.13, 8), mat.plain, { x: -0.9 + i * 0.36, y: 0.89, z: 0.38, color: hex(['#d93a2b', '#e9a82c', '#2d6fa8'][i % 3]) });
  } else {
    for (const [px, c] of [[-0.75, '#e8641c'], [0, '#c72a22'], [0.75, '#e7c33a']]) basket(lib, r, F, px, 0.89, 0.34, hex(c), true, 0.8);
  }
  // crates behind
  for (const [px, pz, s] of [[0.9, -1.15, 0.45], [1.25, -0.75, 0.3], [-1.0, -1.1, 0.4]]) F.box(s, s, s, mat.wood, px, -0.05, pz, { color: WOOD.light, yaw: r.float(-0.4, 0.4) });
  F.spot('vendor', 0, 0, -0.35, 0);
  F.spot('shop', r.float(-0.6, 0.6), 0, 1.45, Math.PI);
  F.claim(0, -0.1, 3.2, 2.6, 0, 'prop');
}

/** The festival corner: drum tower hung with lanterns, four stalls, stacked sake barrels and banners. */
export function festival(lib, r, cx, cz, steam) {
  const { mat, geo, arch } = lib;
  const y0 = lib.ground(cx, cz);
  const F = lib.frame(cx, y0, cz, 0);
  const P = 1.15, deck = 2.05;
  // trodden earth, ragged at the edge and following the slope
  {
    const b = new CB();
    const rows = [0.001, 2.2, 4.4, 6.2, 7.6, 8.4].map((rad, j) => Array.from({ length: 41 }, (_, i) => {
      const a = ((i % 40) / 40) * Math.PI * 2;
      const k = j === 5 ? 1 + Math.sin(a * 7) * 0.06 + Math.sin(a * 13 + 2) * 0.05 : 1;
      const x = cx + Math.cos(a) * rad * k, z = cz + Math.sin(a) * rad * k;
      const c = j === 5 ? [0.2, 0.42, 0.09] : j === 4 ? [0.56, 0.48, 0.2] : [0.82, 0.6, 0.36];
      return [x, lib.ground(x, z) + (j === 5 ? 0.0 : 0.05), z, x, z, c];
    }));
    b.grid(rows, false);
    lib.batch.add(b.build(), mat.sand, { cast: false });
  }
  for (const s of [-1, 1]) for (const k of [-1, 1]) {
    F.box(0.19, 5.1, 0.19, mat.wood, s * P, -0.7, k * P, { color: WOOD.dark });
    F.put('stone', { x: s * P, y: 0.08, z: k * P, scale: [0.26, 0.17, 0.26] });
  }
  for (const s of [-1, 1]) {
    F.beam([s * P, 0.2, -P], [s * P, 1.5, P], 0.07, 0.1, mat.wood, { color: WOOD.old });
    F.beam([-P, 0.2, s * P], [P, 1.5, s * P], 0.07, 0.1, mat.wood, { color: WOOD.old });
  }
  for (let k = 0; k < 11; k++) F.box(0.23, 0.09, P * 2 + 0.3, mat.wood, -P + 0.02 + k * 0.227, deck - 0.09, 0, { color: mul(WOOD.light, r.float(0.75, 1.05)) });
  F.parts(arch.railing([[-P, deck, P], [P, deck, P], [P, deck, -P], [-P, deck, -P], [-P, deck, P]], { height: 0.75, spacing: 1.15 }));
  // red and white festival curtain
  for (let side = 0; side < 4; side++) {
    const W = F.sub(0, 0, 0, (side * Math.PI) / 2);
    for (let i = 0; i < 9; i++) W.box(0.272, 0.82, 0.03, mat.cloth, -1.2 + i * 0.3, deck - 0.9, P + 0.14 + (i % 2) * 0.02, { color: i % 2 ? WHITE : RED_FELT });
    W.box(2.75, 0.09, 0.07, mat.wood, 0, deck - 0.13, P + 0.15, { color: WOOD.black });
    W.beam([-P - 0.2, 4.28, P], [P + 0.2, 4.28, P], 0.1, 0.13, mat.wood, { color: WOOD.old });
    for (let i = -1; i <= 1; i++) W.parts(arch.chochin({ r: 0.17, h: 0.4, body: i ? mat.lanternRed : mat.lanternWarm }), { x: i * 0.68, y: 3.72, z: P + 0.04 });
  }
  // the drum
  F.add(geo.lathe([[0.001, -0.48], [0.4, -0.48], [0.48, -0.3], [0.52, 0], [0.48, 0.3], [0.4, 0.48], [0.001, 0.48]], 16), mat.wood, { y: deck + 0.95, roll: Math.PI / 2, color: WOOD.red });
  for (const s of [-1, 1]) {
    F.add(geo.cylinder(0.405, 0.405, 0.025, 16), mat.plain, { x: s * 0.49 + 0.012, y: deck + 0.95, roll: Math.PI / 2, color: hex('#e8ddc4') });
    for (let i = 0; i < 16; i++) F.add(geo.sphere(0.028, 6, 5), mat.lacquerBlack, { x: s * 0.42, y: deck + 0.95 + Math.sin((i / 16) * 6.2832) * 0.435, z: Math.cos((i / 16) * 6.2832) * 0.435, fine: true });
    for (const k of [-1, 1]) F.beam([s * 0.3, deck, k * 0.45], [s * 0.3, deck + 0.62, -k * 0.1], 0.09, 0.09, mat.wood, { color: WOOD.dark });
  }
  F.spot('drum', -0.95, deck, 0, Math.PI / 2);
  for (const s of [-0.24, 0.24]) F.rod([s - 0.75, 0, P + 0.75], [s - 0.75, deck, P + 0.1], 0.04, mat.wood, { color: WOOD.old });
  for (let i = 1; i < 7; i++) F.box(0.52, 0.05, 0.08, mat.wood, -0.75, (i * deck) / 7, P + 0.75 - (i / 7) * 0.65, { color: WOOD.old });

  // lantern strings fanning out to bamboo poles
  const poles = 7;
  for (let i = 0; i < poles; i++) {
    const a = (i / poles) * Math.PI * 2 + 0.25;
    const px = Math.cos(a) * 8.6, pz = Math.sin(a) * 8.6;
    const gy = lib.ground(cx + px, cz + pz) - y0;
    F.rod([px, gy - 0.3, pz], [px * 1.01, Math.max(gy + 3.1, 2.6), pz * 1.01], 0.07, mat.plain, { color: BAMBOO });
    const start = [Math.cos(a) * 1.55, 4.25, Math.sin(a) * 1.55], end = [px * 1.01, Math.max(gy + 3.05, 2.55), pz * 1.01];
    const at = (t) => [start[0] + (end[0] - start[0]) * t, start[1] + (end[1] - start[1]) * t - 1.7 * t * (1 - t), start[2] + (end[2] - start[2]) * t];
    F.add(geo.tube(Array.from({ length: 13 }, (_, k) => at(k / 12)), 0.012, 0.012, 4, { caps: false }), mat.plain, { color: [0.05, 0.035, 0.02], cast: false });
    const len = Math.hypot(end[0] - start[0], end[2] - start[2]);
    const n = Math.floor(len / 0.82);
    for (let k = 1; k <= n; k++) {
      const p = at(k / (n + 0.6));
      F.parts(arch.chochin({ r: 0.13, h: 0.3, body: k % 2 ? mat.lanternRed : mat.lanternWarm }), { x: p[0], y: p[1] - 0.4, z: p[2] });
    }
    F.glow(px * 0.6, lib.ground(cx + px * 0.6, cz + pz * 0.6) - y0, pz * 0.6, 1.6);
    F.claim(px, pz, 0.6, 0.6, 0, 'prop');
  }

  // stalls face the tower
  const stalls = [['dango', -0.55, 6.6], ['goldfish', 1.15, 7.0], ['masks', 2.6, 6.8], ['fruit', 4.35, 6.7]];
  for (const [kind, a, d] of stalls) {
    const x = cx + Math.cos(a) * d, z = cz + Math.sin(a) * d;
    yatai(lib, r, x, lib.ground(x, z) + 0.04, z, Math.atan2(cx - x, cz - z), kind, steam);
  }
  // stacked sake barrels
  {
    const x = cx - 1.0, z = cz - 6.6;
    const S = lib.frame(x, lib.ground(x, z), z, 0.1);
    S.box(2.6, 0.24, 1.0, mat.wood, 0, -0.04, 0, { color: WOOD.dark });
    const names = ['鶴亀', '松風', '櫻屋', '月見', '福'];
    [[-0.8, 0.2], [0, 0.2], [0.8, 0.2], [-0.4, 0.93], [0.4, 0.93]].forEach(([px, py], i) => {
      S.add(geo.lathe([[0.001, 0], [0.31, 0], [0.37, 0.1], [0.38, 0.55], [0.33, 0.7], [0.001, 0.72]], 14), mat.thatch, { x: px, y: py, color: [2.3, 2.2, 1.9] });
      for (const h of [0.1, 0.6]) S.add(geo.cylinder(0.388, 0.388, 0.05, 14, { open: true }), mat.plain, { x: px, y: py + h, color: h < 0.3 ? hex('#8a2a1c') : [0.12, 0.08, 0.03] });
      sign(lib, S, names[i], 'banner', 0.4, 0.4, px, py + 0.34, 0.392);
    });
    S.claim(0, 0, 3, 1.4, 0, 'prop');
  }
  // tall banners
  for (const [a, d, text, style] of [[0.35, 9.4, '桜まつり', 'banner'], [2.0, 9.2, '祭', 'bannerRed'], [3.5, 9.6, '桜まつり', 'bannerRed'], [5.2, 9.0, '祭', 'banner']]) {
    const x = cx + Math.cos(a) * d, z = cz + Math.sin(a) * d;
    const B = lib.frame(x, lib.ground(x, z), z, Math.atan2(cx - x, cz - z) + 0.5);
    B.rod([0, -0.2, 0], [0, 3.6, 0], 0.035, mat.plain, { color: BAMBOO });
    B.rod([0, 3.5, 0], [0.7, 3.5, 0], 0.02, mat.plain, { color: BAMBOO });
    sign(lib, B, text, style, 0.62, 2.5, 0.36, 2.22, 0);
  }
  // benches and a parasol
  for (const [a, d] of [[2.05, 4.4], [3.55, 4.2], [5.55, 4.6]]) {
    const x = cx + Math.cos(a) * d, z = cz + Math.sin(a) * d;
    const B = bench(lib, lib.frame(x, lib.ground(x, z), z, 0), 0, 0, Math.atan2(cx - x, cz - z), 1.7);
    B.spot('sit', 0.4, 0.45, 0, 0, { pose: 'sit' });
    B.spot('sit', -0.45, 0.45, 0, 0, { pose: 'sit' });
  }
  parasol(lib, lib.frame(cx + 4.9, lib.ground(cx + 4.9, cz - 1.2), cz - 1.2, 0), 0, 0, 1.3, 2.2);
  const loop = Array.from({ length: 25 }, (_, i) => {
    const a = (i / 24) * Math.PI * 2, x = cx + Math.cos(a) * 4.2 * 1.0, z = cz + Math.sin(a) * 4.2;
    return [x, lib.ground(x, z) + 0.02, z];
  });
  return loop;
}
