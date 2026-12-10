// Everything else on the walnut desk, redrawn: the mouse taken apart, the notebook, the books,
// the plant, the pencil cup, glasses, watch, phone and the small litter of a late night.
import * as THREE from 'three';
import { V, rng, roundedBox, PI2 } from '../common.js';
import { MOUSE } from '../layout.js';
import { lathe, slab, roundRect } from '../kit.js';
import { Draft, S, st, C } from './ink.js';
import { shadow } from './paint.js';
import { lathed, piped, screw } from './wire.js';
import { strokeText, textWidth } from './font.js';

const Y = V(0, 1, 0);
const yaw = (a) => new THREE.Quaternion().setFromAxisAngle(Y, a);
// a local frame on the desk: at(x, y, z) in world space, plus drawing planes lying flat in it
function frame(ink, x, y, z, ry) {
  const q = yaw(ry), o = V(x, y, z);
  const at = (a, b, c) => V(a, b, c).applyQuaternion(q).add(o);
  const flat = (h = 0) => ink.on(at(0, h, 0), V(1, 0, 0).applyQuaternion(q), V(0, 0, -1).applyQuaternion(q));
  const outline = (w, d, r, h, s) => ink.poly(Draft.rrectPts(0, 0, w, d, r, 4).map(([a, c]) => at(a, h, c)), s, true);
  return { q, o, at, flat, outline };
}
const flatSlab = (w, d, r, h, bevel = 0.015) => slab(roundRect(w, d, r), h, bevel, 2).rotateX(-Math.PI / 2);

export function buildProps(ctx) {
  mouse(ctx);
  books(ctx);
  notebook(ctx);
  plant(ctx);
  cup(ctx);
  stationery(ctx);
  glasses(ctx);
  watch(ctx);
  phone(ctx);
}

// ---- mouse, taken apart upwards -------------------------------------------------------------
function mouse({ scene, ink, solids }) {
  const f = frame(ink, MOUSE.x, 0, MOUSE.z + 0.28, 0);
  // the mat, stitched round
  const mz = MOUSE.z + 0.3;
  solids.add('wood', flatSlab(1.75, 2.15, 0.14, 0.04), { p: [MOUSE.x, 0.022, mz], outline: 'fine' });
  const m = frame(ink, MOUSE.x, 0.047, mz, 0);
  m.outline(1.75, 2.15, 0.14, 0, S.med);
  m.outline(1.6, 2.0, 0.09, 0, st(S.dim, { dash: 1, ds: 0.45 }));

  const shape = (x, y, z) => {
    const back = z + 0.5;
    return V(x * (0.62 + 0.1 * back), y > 0 ? y * (0.34 + 0.24 * back - 0.14 * back * back) : y * 0.1, z * 1.08);
  };
  const dome = new THREE.SphereGeometry(0.5, 40, 12, 0, PI2, 0, Math.PI / 2);
  const p = dome.attributes.position;
  for (let i = 0; i < p.count; i++) shape(p.getX(i), p.getY(i), p.getZ(i)).toArray(p.array, i * 3);
  dome.computeVertexNormals();
  const lift = 1.02;
  solids.add('raised', dome, { p: f.at(0, lift, 0), outline: 'heavy' });
  const surf = (th, ph) => shape(0.5 * Math.sin(th) * Math.cos(ph), 0.5 * Math.cos(th), 0.5 * Math.sin(th) * Math.sin(ph)).add(f.at(0, lift + 0.003, 0));
  for (let j = 0; j < 12; j++) ink.poly(Array.from({ length: 17 }, (_, i) => surf((i / 16) * Math.PI / 2, (j / 12) * PI2)), S.hair);
  for (const th of [0.62, 1.12, 1.5708]) ink.poly(Array.from({ length: 49 }, (_, i) => surf(th, (i / 48) * PI2)), th > 1.4 ? S.heavy : S.thin);
  // button split and scroll slot
  ink.poly(Array.from({ length: 11 }, (_, i) => surf(1.5 - (i / 10) * 1.35, -Math.PI / 2)), S.med);
  ink.poly(Array.from({ length: 21 }, (_, i) => surf(0.62 + 0.18 * Math.abs(i - 10) / 10, -Math.PI / 2 + ((i - 10) / 10) * 1.5)), S.thin);

  // scroll wheel, circuit board and base plate, each on its own level
  const wheel = f.at(0, lift - 0.2, -0.27);
  for (const dx of [-0.035, 0.035]) ink.ring(wheel.clone().add(V(dx, 0, 0)), V(1, 0, 0), 0.085, S.gold);
  for (let i = 0; i < 20; i++) {
    const a = (i / 20) * PI2;
    ink.seg(wheel.clone().add(V(-0.035, Math.cos(a) * 0.085, Math.sin(a) * 0.085)), wheel.clone().add(V(0.035, Math.cos(a) * 0.085, Math.sin(a) * 0.085)), S.dim);
  }
  ink.seg(wheel.clone().add(V(-0.12, 0, 0)), wheel.clone().add(V(0.12, 0, 0)), S.centre);
  const pcb = 0.42;
  solids.add('cut', flatSlab(0.52, 0.86, 0.12, 0.025, 0.005), { p: f.at(0, pcb, 0), outline: 'gold' });
  const b = f.flat(pcb + 0.016);
  b.rrect(0, 0, 0.52, 0.86, 0.12, S.gold);
  b.box(0, -0.04, 0.17, 0.17, S.dim).box(0, -0.04, 0.12, 0.12, S.ext);
  for (let i = -3; i <= 3; i++) {
    for (const s of [-1, 1]) b.line(s * 0.085, -0.04 + i * 0.022, s * 0.11, -0.04 + i * 0.022, S.ext).line(i * 0.022, -0.04 + s * 0.085, i * 0.022, -0.04 + s * 0.11, S.ext);
  }
  for (const [x, y] of [[-0.14, 0.27], [0.14, 0.27]]) b.box(x, y, 0.11, 0.07, S.gold).circle(x, y, 0.017, S.dim, 8);
  for (const pts of [[[-0.11, -0.04], [-0.2, -0.04], [-0.2, 0.22]], [[0.11, -0.02], [0.2, -0.02], [0.2, 0.22]], [[0, -0.15], [0, -0.24], [-0.16, -0.34]], [[0.04, 0.07], [0.04, 0.16], [0.09, 0.2], [0.09, 0.27]], [[-0.04, 0.07], [-0.04, 0.2], [-0.09, 0.25]]]) b.path(pts, S.ext);
  for (let i = 0; i < 6; i++) b.circle(-0.15 + i * 0.06, -0.36, 0.014, S.dim, 8);
  const floorY = 0.1;
  solids.add('body', flatSlab(0.68, 1.06, 0.3, 0.05), { p: f.at(0, floorY, 0), outline: 'med' });
  const base = f.flat(floorY + 0.03);
  base.rrect(0, 0, 0.68, 1.06, 0.3, S.med).rrect(0, 0, 0.58, 0.95, 0.25, S.hair).rrect(0, 0.1, 0.34, 0.4, 0.06, S.thin);
  base.text('2.4 GHz', 0, 0.06, 0.045, { align: 'c', c: C.sky });
  for (const [x, z] of [[-0.24, -0.34], [0.24, -0.34], [-0.24, 0.36], [0.24, 0.36]]) {
    ink.seg(f.at(x, floorY, z), f.at(x, lift + 0.05, z), S.centre);
    screw(ink, f.at(x, floorY + 0.032, z), Y, 0.026, S.hair);
  }
  shadow(scene, MOUSE.x, 0.05, MOUSE.z + 0.28, 0.72, 1.12, { round: 0.34, soft: 0.2 });
  const note = ink.on(V(MOUSE.x + 0.45, 0, MOUSE.z + 0.35));
  note.balloon(-1.12, 1.72, '12', -0.62, 1.28, 0.17);
  note.leader(-0.18, 0.43, 0.55, 0.62, 'SENSOR BOARD', 0.1, { sub: '1600 DPI' });
}

// ---- books ----------------------------------------------------------------------------------
function books({ scene, ink, solids }) {
  let y = 0;
  const titles = [['DESCRIPTIVE GEOMETRY', 'VOL. II'], ['STRENGTH OF MATERIALS', '6TH ED.'], ['PERSPECTIVE & RECURSION', 'M.C.E.']];
  [[2.5, 0.44, 1.8, 0.12], [2.3, 0.3, 1.7, -0.1], [2.05, 0.38, 1.55, 0.04]].forEach(([w, h, d, rot], i) => {
    const f = frame(ink, -7.35, y, 3.0, rot);
    for (const dy of [0.022, h - 0.022]) solids.add('body', roundedBox(w, 0.044, d, 0.018), { p: f.at(0, dy, 0), q: f.q, outline: 'med' });
    solids.add('paper', roundedBox(w - 0.14, h - 0.088, d - 0.12, 0.012), { p: f.at(0, h / 2, -0.045), q: f.q, outline: null });
    const spine = new THREE.CylinderGeometry(h / 2, h / 2, w, 20, 1, false, 0, Math.PI).rotateZ(Math.PI / 2).scale(1, 1, 0.34);
    solids.add('raised', spine, { p: f.at(0, h / 2, d / 2 - 0.03), q: f.q, outline: 'med' });
    f.outline(w, d, 0.02, h, S.med);
    f.outline(w, d, 0.02, 0.004, S.thin);
    for (const sx of [-1, 1]) {
      for (let k = 1; k < 7; k++) {
        const yy = 0.044 + ((h - 0.088) * k) / 7;
        ink.seg(f.at(sx * (w / 2 - 0.068), yy, -d / 2 + 0.02), f.at(sx * (w / 2 - 0.068), yy, d / 2 - 0.09), S.hair);
      }
    }
    const face = ink.on(f.at(0, h / 2, d / 2 - 0.03 + h * 0.17 + 0.006), V(1, 0, 0).applyQuaternion(f.q), Y);
    face.rect(-w * 0.43, -h * 0.33, w * 0.86, h * 0.66, S.gold);
    // the title is sized to leave the edition its own room
    const room = w * 0.77 - textWidth(titles[i][1], 0.062) - 0.14;
    const size = Math.min(0.105, h * 0.3, room / textWidth(titles[i][0], 1));
    face.text(titles[i][0], -w * 0.39, -size * 0.5, size, { c: C.pale });
    face.text(titles[i][1], w * 0.39, -0.031, 0.062, { align: 'r', c: C.gold });
    y += h;
  });
  shadow(scene, -7.35, 0.004, 3.0, 2.5, 1.8, { ry: 0.12, round: 0.1, soft: 0.4 });

  // a notebook and a brass magnifier on top
  const f = frame(ink, -7.3, y, 3.05, -0.35);
  solids.add('wood', roundedBox(1.05, 0.09, 1.3, 0.025), { p: f.at(0, 0.045, 0), q: f.q, outline: 'med' });
  f.outline(1.05, 1.3, 0.04, 0.092, S.med);
  f.outline(0.93, 1.18, 0.03, 0.093, S.hair);
  const lens = f.at(0.1, 0.135, -0.15);
  for (const r of [0.34, 0.3, 0.28]) ink.ring(lens, Y, r, r > 0.3 ? S.gold : S.dim);
  piped(ink, [f.at(0.34, 0.13, 0.08), f.at(0.5, 0.13, 0.25), f.at(0.72, 0.125, 0.46)], 0.055, { sides: 4, rings: 6, s: S.gold, ring: S.dim, segs: 14 });
  // what the glass shows: a screw thread, much enlarged
  const g = ink.on(lens.clone().add(V(0, 0.004, 0)), V(1, 0, 0), V(0, 0, -1));
  for (const s of [1, -1]) g.path(Array.from({ length: 17 }, (_, i) => [-0.2 + i * 0.025, s * (i % 2 ? 0.11 : 0.075)]), S.thin);
  for (let i = 0; i < 8; i++) g.line(-0.2 + i * 0.05 + 0.025, 0.11, -0.2 + i * 0.05 + 0.05, -0.075, S.hair);
  g.line(-0.25, 0, 0.25, 0, S.centre).text('M6 × 1.0', 0, -0.19, 0.055, { align: 'c', c: C.pale });
}

// ---- open notebook and fountain pen -----------------------------------------------------------
function notebook({ scene, ink, solids }) {
  const f = frame(ink, -4.95, 0, 3.55, 0.2);
  solids.add('wood', roundedBox(2.66, 0.07, 2.12, 0.025), { p: f.at(0, 0.035, 0), q: f.q, outline: 'med' });
  f.outline(2.66, 2.12, 0.07, 0.072, S.med);
  const lift = (x) => 0.082 + 0.085 * Math.sin(Math.min(1, x / 1.24) * Math.PI * 0.62) * (1 - 0.35 * (x / 1.24));
  for (const side of [-1, 1]) {
    const leaf = new THREE.PlaneGeometry(1.24, 1.96, 20, 1).rotateX(-Math.PI / 2);
    const p = leaf.attributes.position;
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i) + side * 0.62;
      p.setXYZ(i, x, lift(Math.abs(x)), p.getZ(i));
    }
    leaf.computeVertexNormals();
    solids.add('paper', leaf, { p: f.o, q: f.q, outline: null });
    const surf = (u, v) => f.at(side * u, lift(u) + 0.004, v);
    const run = (pts, s) => ink.poly(pts.map(([u, v]) => surf(u, v)), s);
    const edge = Array.from({ length: 15 }, (_, i) => (1.24 * i) / 14);
    for (const v of [-0.98, 0.98]) run(edge.map((u) => [u, v]), S.med);
    run([[1.24, -0.98], [1.24, 0.98]], S.med);
    for (let k = 1; k <= 4; k++) run(edge.map((u) => [u, 0.98 - k * 0.004]), S.hair);
    for (let i = 0; i < 13; i++) run(edge.slice(1, 14).map((u) => [u, -0.66 + i * 0.12]), S.hair);
    // lettering follows the page
    const write = (str, u, v, h, c) => {
      // u counts out from the gutter, so on the left page the line starts at the outer edge
      const style = st(S.text, { c, w: h * 0.09, min: 0.8, max: 2.4 });
      strokeText(str, h, 0, 0, (pts) => ink.poly(pts.map(([px, py]) => surf(side < 0 ? u - px : u + px, v - py)), style));
    };
    if (side > 0) {
      write('ROOM INSIDE A SCREEN', 0.1, -0.82, 0.075, C.pale);
      for (let i = 0; i < 4; i++) {
        const s = Math.pow(0.66, i), w = 0.9 * s, h = 0.66 * s, cx = 0.66 + 0.06 * (1 - s), cy = -0.28 - 0.03 * (1 - s);
        run([[cx - w / 2, cy - h / 2], [cx + w / 2, cy - h / 2], [cx + w / 2, cy + h / 2], [cx - w / 2, cy + h / 2], [cx - w / 2, cy - h / 2]], S.thin);
      }
      for (const [dx, dy] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) run([[0.66 + dx * 0.45, -0.28 + dy * 0.33], [0.72, -0.31]], S.hair);
      write('S = 1/5', 0.12, 0.28, 0.085, C.white);
      write('T = 0 → 45 s', 0.12, 0.46, 0.075, C.white);
      write('PASS THROUGH GLASS', 0.12, 0.64, 0.07, C.sky);
      write('AT 1.7  10.3  19.4', 0.12, 0.82, 0.06, C.sky);
    } else {
      const notes = ['LAMP ARM 321 + 264', 'ELBOW SET AT 123°', 'MUG Ø124 — SECTION', 'KEYS 61, PITCH 40', 'MONITOR R3650', 'DESK 1800 × 800', 'PENCIL FIRST, THEN', 'INK ONCE.'];
      notes.forEach((l, i) => write(l, 1.14, -0.66 + i * 0.185, 0.062, i > 5 ? C.pale : C.white));
    }
  }
  ink.poly([f.at(0, 0.09, -0.98), f.at(0, 0.09, 0.98)], S.med);
  ink.poly([f.at(0.06, 0.09, -0.98), f.at(0.1, 0.1, 0.5), f.at(0.14, 0.09, 1.04), f.at(0.3, 0.02, 1.34)], st(S.gold, {}));
  shadow(scene, -4.95, 0.003, 3.55, 2.66, 2.12, { ry: 0.2, round: 0.08, soft: 0.3 });

  // fountain pen across the pages
  const q = new THREE.Quaternion().setFromEuler(new THREE.Euler(Math.PI / 2, 0, -0.42));
  const o = V(-4.3, 0.24, 3.85);
  const barrel = [[0.001, -0.82], [0.045, -0.8], [0.065, -0.7], [0.07, 0.12], [0.064, 0.14]];
  const cap = [[0.075, 0.14], [0.078, 0.62], [0.062, 0.76], [0.001, 0.78]];
  for (const [prof, rings] of [[barrel, [1, 2, 3]], [cap, [0, 1, 2]]]) {
    solids.add('dark', lathe(prof, 20), { p: o, q, outline: 'med' });
    lathed(ink, prof, { p: o, q }, { rings, meridians: 5, ring: S.gold, gen: S.hair });
  }
}

// ---- plant, drawn as a botanical plate ----------------------------------------------------------
function leafPoint(u, v) {
  let wide = 0.5 * Math.pow(Math.sin(Math.PI * Math.min(1, v * 0.93 + 0.05)), 0.62);
  for (const [at, depth, span] of [[0.27, 0.55, 0.035], [0.5, 0.62, 0.032], [0.72, 0.5, 0.028]]) wide *= 1 - depth * Math.exp(-Math.pow((v - at) / span, 2));
  const x = u * wide, z = v * 1.04 + u * u * 0.11 * (1 - v);
  return V(x, 0.3 * x * x - 0.28 * z * z + 0.05 * z + 0.012 * Math.sin(v * 19) * Math.abs(u), z);
}

function plant({ scene, ink, solids }) {
  const x = 6.6, z = -0.9;
  const saucer = [[0.001, 0], [0.74, 0], [0.82, 0.12], [0.76, 0.14], [0.68, 0.09], [0.001, 0.09]];
  const pot = [[0.001, 0.09], [0.52, 0.09], [0.56, 0.14], [0.72, 1.06], [0.8, 1.08], [0.81, 1.28], [0.77, 1.31], [0.71, 1.27], [0.69, 1.1], [0.001, 1.1]];
  solids.add('wood', lathe(saucer, 48), { p: [x, 0, z], outline: 'med' });
  solids.add('body', lathe(pot, 48), { p: [x, 0, z], outline: 'heavy' });
  lathed(ink, saucer, { p: V(x, 0, z) }, { rings: [1, 2, 3], meridians: 0 });
  lathed(ink, pot, { p: V(x, 0, z) }, { rings: [2, 3, 4, 5, 6, 7], meridians: 14, ring: S.med, gen: S.hair });
  shadow(scene, x, 0.004, z, 1.64, 1.64, { round: 0.82, soft: 0.35 });
  const R = rng(61);
  for (let i = 0; i < 260 * 7; i++) R(); // walnut's gravel comes first in its sequence
  const grit = rng(8);
  for (let i = 0; i < 70; i++) {
    const a = grit() * PI2, d = Math.sqrt(grit()) * 0.62;
    ink.ring(V(x + Math.cos(a) * d, 1.12, z + Math.sin(a) * d), Y, 0.018 + grit() * 0.035, S.hair, 0, 360, 7);
  }

  const cols = 6, rows = 28;
  const blade = new THREE.BufferGeometry();
  const pos = [], idx = [];
  for (let i = 0; i <= rows; i++) for (let j = -cols; j <= cols; j++) pos.push(...leafPoint(j / cols, i / rows).toArray());
  const n = cols * 2 + 1;
  for (let i = 0; i < rows; i++) for (let j = 0; j < n - 1; j++) { const a = i * n + j; idx.push(a, a + n, a + 1, a + n, a + n + 1, a + 1); }
  blade.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  blade.setIndex(idx);
  blade.computeVertexNormals();

  for (let i = 0; i < 19; i++) {
    const a = i * 2.4 + R() * 0.4, rise = 1.75 + (i / 19) * 1.9 + R() * 0.35, reach = 0.35 + (1 - i / 19) * 0.7;
    const tip = V(x + Math.cos(a) * reach, rise, z + Math.sin(a) * reach);
    piped(ink, [V(x, 1.12, z), V(x + Math.cos(a) * reach * 0.25, rise * 0.86, z + Math.sin(a) * reach * 0.25), tip], (u) => 0.034 - 0.018 * u, { sides: 2, rings: 0, s: S.thin, segs: 16 });
    const s = 0.62 + (1 - i / 19) * 0.5 + R() * 0.2;
    const q = new THREE.Quaternion().setFromEuler(new THREE.Euler(0.25 + R() * 0.45, Math.PI / 2 - a, (R() - 0.5) * 0.5, 'YXZ'));
    solids.add('leaf', blade, { p: tip, q, s, outline: null });
    const at = (u, v) => leafPoint(u, v).multiplyScalar(s).applyQuaternion(q).add(tip);
    for (const side of [-1, 1]) ink.poly(Array.from({ length: 41 }, (_, k) => at(side, k / 40)), i % 3 === 0 ? S.heavy : S.med);
    ink.poly(Array.from({ length: 13 }, (_, k) => at(0, (k / 12) * 0.97)), S.med);
    for (const v of [0.1, 0.19, 0.36, 0.43, 0.6, 0.65, 0.81, 0.88]) {
      for (const side of [-1, 1]) ink.poly(Array.from({ length: 7 }, (_, k) => at(side * (k / 6) * 0.86, v + 0.09 * Math.pow(k / 6, 1.6))), S.hair);
    }
  }
  const f = ink.on(V(x, 0, z + 0.9));
  f.balloon(1.5, 0.45, '13', 0.66, 0.65, 0.18);
  f.leader(0.05, 3.72, -0.45, 4.25, 'MONSTERA', 0.14, { sub: 'DELICIOSA · 19 LEAVES' });
  ink.dim(V(x + 0.81, 0, z), V(x + 0.81, 1.31, z), V(0.5, 0, 0), '131', 0.13);
}

// ---- pencils ----------------------------------------------------------------------------------
function pencil({ ink, solids }, o, q, length, { gold = false } = {}) {
  const at = (v) => v.applyQuaternion(q).add(o);
  const hex = (r, y) => Array.from({ length: 6 }, (_, i) => at(V(Math.cos((i / 6) * PI2) * r, y, Math.sin((i / 6) * PI2) * r)));
  solids.add(gold ? 'gold' : 'raised', new THREE.CylinderGeometry(0.052, 0.052, length, 6), { p: at(V(0, length / 2, 0)), q, outline: 'fine' });
  const lo = hex(0.052, 0), hi = hex(0.052, length), nib = hex(0.018, length + 0.19);
  const s = gold ? S.dim : S.thin;
  ink.poly(lo, s, true); ink.poly(hi, s, true); ink.poly(nib, S.thin, true);
  const tip = at(V(0, length + 0.265, 0));
  for (let i = 0; i < 6; i++) {
    ink.seg(lo[i], hi[i], s);
    ink.seg(hi[i], nib[i], S.thin);
    ink.seg(nib[i], tip, S.hair);
  }
  for (const [r, y] of [[0.058, 0], [0.058, -0.05], [0.058, -0.12], [0.05, -0.25]]) ink.poly([...hex(r, y), hex(r, y)[0]], y > -0.2 ? S.gold : S.med);
  for (let i = 0; i < 6; i++) ink.seg(hex(0.05, -0.12)[i], hex(0.05, -0.25)[i], S.thin);
}

function cup(ctx) {
  const { scene, ink, solids } = ctx;
  const cx = 6.75, cz = 3.4;
  const prof = [[0.001, 0], [0.4, 0], [0.43, 0.04], [0.47, 0.98], [0.455, 1.01], [0.43, 0.98], [0.395, 0.08], [0.001, 0.08]];
  solids.add('body', lathe(prof, 40), { p: [cx, 0, cz], outline: 'heavy' });
  lathed(ink, prof, { p: V(cx, 0, cz) }, { rings: [2, 3, 4, 5], meridians: 18, ring: S.med, gen: S.hair });
  ink.ring(V(cx, 0.9, cz), Y, 0.466, S.gold);
  shadow(scene, cx, 0.003, cz, 0.94, 0.94, { round: 0.47, soft: 0.3 });
  const R = rng(55);
  for (let i = 0; i < 7; i++) {
    const a = i * 0.9;
    const q = new THREE.Quaternion().setFromEuler(new THREE.Euler(Math.sin(a) * 0.2, R() * 3, -Math.cos(a) * 0.2));
    pencil(ctx, V(cx + Math.cos(a) * 0.19, 0.34, cz + Math.sin(a) * 0.19), q, 1.25 + R() * 0.45, { gold: i % 5 === 0 });
  }
  for (const s of [-1, 1]) {
    const q = new THREE.Quaternion().setFromEuler(new THREE.Euler(0, 0, -s * 0.09 - 0.05));
    const o = V(cx - 0.05 + s * 0.06, 0.55, cz + 0.12);
    const at = (x, y) => V(x, y, s * 0.012).applyQuaternion(q).add(o);
    ink.poly([at(-0.028, -0.25), at(0.028, -0.25), at(0.028, 0.55), at(-0.028, 0.55)], S.med, true);
    for (const r of [0.17, 0.11]) ink.poly(Array.from({ length: 25 }, (_, i) => at(s * 0.09 + Math.cos((i / 24) * PI2) * r * 0.85, 0.7 + Math.sin((i / 24) * PI2) * r * 1.15)), r > 0.15 ? S.med : S.thin);
  }
  ink.on(V(cx, 0, cz + 0.5)).leader(0.35, 0.3, 0.95, 0.08, 'PENCILS 2H – 6B', 0.11, {});
}

function stationery(ctx) {
  const { scene, ink, solids } = ctx;
  // the pencil in use, its shavings and the eraser
  const q = new THREE.Quaternion().setFromEuler(new THREE.Euler(0, 0.45, Math.PI / 2));
  pencil(ctx, V(5.35, 0.052, 4.45), q, 1.5, { gold: true });
  const R = rng(55);
  for (let i = 0; i < 26; i++) {
    const c = V(6.0 + (R() - 0.5) * 0.75, 0.012, 4.55 + (R() - 0.5) * 0.5), a0 = R() * 6, r = 0.03 + R() * 0.035;
    ink.poly(Array.from({ length: 12 }, (_, k) => {
      const a = a0 + k * 0.42, rr = r * (1 - k * 0.035);
      return c.clone().add(V(Math.cos(a) * rr, k * 0.0025, Math.sin(a) * rr));
    }), i % 4 ? S.ext : S.dim);
  }
  const e = frame(ink, 4.9, 0, 4.65, -0.5);
  solids.add('raised', roundedBox(0.46, 0.16, 0.24, 0.045), { p: e.at(0, 0.08, 0), q: e.q, outline: 'med' });
  solids.add('body', roundedBox(0.27, 0.168, 0.248, 0.02), { p: e.at(0, 0.08, 0), q: e.q, outline: 'fine' });
  for (const [w, d, h] of [[0.27, 0.25, 0.168], [0.46, 0.24, 0.16]]) e.outline(w, d, 0.04, h + 0.002, S.med);
  e.flat(0.172).text('2B', 0, -0.03, 0.07, { align: 'c', c: C.pale });
  shadow(scene, 4.9, 0.003, 4.65, 0.46, 0.24, { ry: -0.5, round: 0.05, soft: 0.12 });

  // paper clips and small change
  const clip = [[0.02, -0.13], [0.02, 0.1], [-0.04, 0.1], [-0.04, -0.15], [0.06, -0.15], [0.06, 0.15], [-0.065, 0.15], [-0.065, -0.07]];
  for (const [x, z, ry] of [[-2.85, 4.5, 0.7], [-2.5, 4.72, 2.4], [-3.55, 1.45, 1.2]]) {
    const f = frame(ink, x, 0.012, z, ry);
    const curve = new THREE.CatmullRomCurve3(clip.map(([a, b]) => V(a, 0, b)), false, 'catmullrom', 0.2);
    ink.poly(curve.getPoints(60).map((p) => f.at(p.x, 0, p.z)), S.dim);
  }
  for (const [x, z, r] of [[2.62, 1.28, 0.17], [2.95, 1.52, 0.14], [2.83, 1.12, 0.12]]) {
    solids.add('gold', new THREE.CylinderGeometry(r, r, 0.034, 32), { p: [x, 0.018, z], outline: 'gold' });
    for (const k of [1, 0.84]) ink.ring(V(x, 0.037, z), Y, r * k, S.dim);
    ink.on(V(x, 0.039, z), V(1, 0, 0), V(0, 0, -1)).text('5', 0, -r * 0.35, r * 0.7, { align: 'c', c: C.pale });
  }
  const crumb = rng(55);
  for (let i = 0; i < 60; i++) {
    const p = V(-2 + crumb() * 7.5, 0.008, 4.2 + crumb() * 0.9), a = crumb() * 6, s = 0.008 + crumb() * crumb() * 0.025;
    ink.poly([0, 1, 2].map((k) => p.clone().add(V(Math.cos(a + k * 2.1) * s, 0, Math.sin(a + k * 2.1) * s))), S.hair, true);
  }
}

// ---- spectacles ---------------------------------------------------------------------------------
function glasses({ scene, ink }) {
  const f = frame(ink, -3.9, 0, 1.35, 0.5);
  for (const s of [-1, 1]) {
    const tilt = new THREE.Quaternion().setFromAxisAngle(V(1, 0, 0), -0.22);
    const eye = (a, r) => V(Math.cos(a) * r * 1.1, Math.sin(a) * r * 0.88, 0).applyQuaternion(tilt).add(V(s * 0.42, 0.28, 0));
    for (const [r, sty] of [[0.322, S.gold], [0.28, S.dim], [0.2, S.faint]]) ink.poly(Array.from({ length: 41 }, (_, i) => { const p = eye((i / 40) * PI2, r); return f.at(p.x, p.y, p.z); }), sty);
    for (const [a, b] of [[2.0, 0.75], [1.65, 0.62]]) { const p = eye(a, 0.22), q = eye(a - b, 0.22); ink.seg(f.at(p.x, p.y, p.z), f.at(q.x, q.y, q.z), st(S.thin, { c: C.white })); }
    piped(ink, [f.at(s * 0.75, 0.34, -0.01), f.at(s * 0.8, 0.28, -0.18), f.at(s * 0.62, 0.08, -0.7), f.at(s * 0.16, 0.03, -0.92), f.at(-s * 0.3, 0.025, -0.78)], 0.018, { sides: 2, rings: 0, s: S.dim, segs: 30 });
    ink.ring(f.at(s * 0.14, 0.2, 0.07), V(0, 0, 1), 0.035, S.dim, 0, 360, 8);
  }
  piped(ink, [f.at(-0.1, 0.36, 0), f.at(0, 0.42, 0.015), f.at(0.1, 0.36, 0)], 0.019, { sides: 2, rings: 0, s: S.gold, segs: 12 });
  ink.dim(f.at(-0.42, 0.55, 0), f.at(0.42, 0.55, 0), V(0, 0.16, 0), 'PD 84', 0.09);
  shadow(scene, -3.9, 0.003, 1.2, 1.5, 0.7, { ry: 0.5, round: 0.35, soft: 0.25, dark: 0.45 });
}

// ---- wristwatch ---------------------------------------------------------------------------------
function watch({ scene, ink, solids }) {
  const f = frame(ink, 2.55, 0, 0.78, -0.55);
  solids.add('body', lathe([[0.001, 0.02], [0.3, 0.02], [0.33, 0.05], [0.33, 0.13], [0.3, 0.16], [0.001, 0.16]], 40), { p: f.o, outline: 'heavy' });
  const dial = f.flat(0.164);
  for (const r of [0.33, 0.3, 0.268]) dial.circle(0, 0, r, r > 0.31 ? S.heavy : S.med);
  for (let i = 0; i < 60; i++) {
    const a = (i / 60) * PI2, r0 = i % 5 ? 0.24 : 0.215;
    dial.line(Math.sin(a) * r0, Math.cos(a) * r0, Math.sin(a) * 0.258, Math.cos(a) * 0.258, i % 5 ? S.hair : S.dim);
  }
  const hand = (turn, len, s) => dial.line(-Math.sin(turn * PI2) * 0.035, -Math.cos(turn * PI2) * 0.035, Math.sin(turn * PI2) * len, Math.cos(turn * PI2) * len, s);
  hand(2.233 / 12, 0.135, st(S.gold, { w: 0.022 }));
  hand(14 / 60, 0.21, st(S.gold, { w: 0.015 }));
  dial.circle(0, 0, 0.016, S.dim, 8).circle(0, -0.11, 0.06, S.thin).line(0, -0.11, 0.03, -0.08, S.dim);
  for (const s of [1.0, -1.0]) ink.box(f.at(0.36 * s, 0.09, 0), [0.07, 0.07, 0.07], S.dim, f.q);
  for (const s of [-1, 1]) {
    const lift = (u) => 0.012 + 0.08 * Math.pow(1 - u, 2);
    for (const k of [-1, 1]) ink.poly(Array.from({ length: 13 }, (_, i) => { const u = i / 12; return f.at(k * 0.16 * (1 - 0.18 * u), lift(u), s * (0.29 + u * 0.82)); }), S.med);
    for (const k of [-1, 1]) ink.poly(Array.from({ length: 13 }, (_, i) => { const u = i / 12; return f.at(k * 0.125 * (1 - 0.18 * u), lift(u) + 0.002, s * (0.29 + u * 0.82)); }), st(S.hidden, { ds: 0.5 }));
    ink.seg(f.at(-0.13, 0.012, s * 1.11), f.at(0.13, 0.012, s * 1.11), S.med);
    if (s > 0) for (let i = 0; i < 5; i++) ink.ring(f.at(0, lift(0.4 + i * 0.1) + 0.003, 0.29 + (0.4 + i * 0.1) * 0.82), Y, 0.018, S.thin, 0, 360, 8);
  }
  ink.poly([[-0.17, 1.02], [0.17, 1.02], [0.17, 1.2], [-0.17, 1.2]].map(([a, b]) => f.at(a, 0.02, b)), S.dim, true);
  shadow(scene, 2.55, 0.003, 0.78, 0.66, 0.66, { round: 0.33, soft: 0.2 });
}

// ---- phone and earbud case ------------------------------------------------------------------------
function phone({ scene, ink, solids }) {
  const f = frame(ink, -2.75, 0, 0.7, 0.28);
  solids.add('body', flatSlab(0.78, 1.56, 0.11, 0.085, 0.022), { p: f.at(0, 0.045, 0), q: f.q, outline: 'heavy' });
  const s = f.flat(0.093);
  s.rrect(0, 0, 0.78, 1.56, 0.11, S.med).rrect(0, 0, 0.71, 1.48, 0.085, S.thin);
  s.circle(0, 0.66, 0.022, S.thin, 10);
  s.text('02:14', 0, 0.34, 0.17, { align: 'c', c: C.white, weight: 1.2 });
  s.text('WED 9 DEC', 0, 0.22, 0.058, { align: 'c', c: C.sky });
  for (const [y, a, b] of [[-0.1, 'PRINTS READY', 'SHEET 2 OF 5'], [-0.38, 'ALARM 07:30', 'GO TO SLEEP']]) {
    s.rrect(0, y, 0.62, 0.22, 0.05, S.thin).circle(-0.23, y, 0.045, S.dim, 12);
    s.text(a, -0.15, y + 0.015, 0.052, { c: C.white }).text(b, -0.15, y - 0.065, 0.044, { c: C.sky });
  }
  s.line(-0.12, -0.68, 0.12, -0.68, S.med);
  shadow(scene, -2.75, 0.003, 0.7, 0.78, 1.56, { ry: 0.28, round: 0.11, soft: 0.2 });

  const p = frame(ink, -1.85, 0, 0.35, -0.35);
  solids.add('raised', roundedBox(0.62, 0.26, 0.5, 0.125, 4), { p: p.at(0, 0.13, 0), q: p.q, outline: 'heavy' });
  p.outline(0.6, 0.48, 0.12, 0.172, S.med);
  p.outline(0.38, 0.26, 0.1, 0.263, S.hair);
  ink.ring(p.at(0, 0.115, 0.253), V(0, 0, 1).applyQuaternion(p.q), 0.018, S.gold, 0, 360, 8);
  shadow(scene, -1.85, 0.003, 0.35, 0.62, 0.5, { ry: -0.35, round: 0.12, soft: 0.16 });
}
