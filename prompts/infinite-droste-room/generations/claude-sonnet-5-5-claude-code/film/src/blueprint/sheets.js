// The paperwork: title block, parts list and notes on the wall, and the detail views floating
// beside the desk: a key switch taken apart, a wheel train that runs, and section A-A.
import * as THREE from 'three';
import { V, PI2, DUR } from '../common.js';
import { KEYS, SCREEN, screenZ, MUG, DESK } from '../layout.js';
import { Ink, Draft, S, st, C, textWidth } from './ink.js';
import { Solids } from './paint.js';
import { gearPts, spring } from './wire.js';

const Y = V(0, 1, 0);

export function buildSheets(ctx) {
  titleBlock(ctx);
  partsList(ctx);
  notes(ctx);
  tolerances(ctx);
  const a = switchDetail(ctx);
  const b = wheelTrain(ctx);
  sectionAA(ctx);
  return (t) => { a(t); b(t); };
}

// ---- on the wall ---------------------------------------------------------------------------------
function wallPanel({ ink, solids }, x, y, w, h, z = -5.12) {
  solids.add('panel', new THREE.BoxGeometry(w, h, 0.04), { p: [x + w / 2, y + h / 2, z - 0.05], outline: null });
  const d = ink.on(V(x, y, z));
  d.rect(0, 0, w, h, S.heavy).rect(0.09, 0.09, w - 0.18, h - 0.18, S.thin);
  return d;
}

function titleBlock(ctx) {
  const d = wallPanel(ctx, 9.85, -7.82, 9.6, 4.35);
  const line = (x0, y0, x1, y1) => d.line(x0, y0, x1, y1, S.thin);
  const field = (x, y, label, value, h = 0.2, c = C.white) => d.text(label, x + 0.09, y + h + 0.13, 0.095, { c: C.sky }).text(value, x + 0.12, y + 0.06, h, { c });
  const x0 = 0.09, x1 = 9.51;
  for (const y of [3.24, 2.16, 1.54, 0.82]) line(x0, y, x1, y);
  // revisions
  const rev = [['REV', 'DESCRIPTION', 'BY'], ['C', 'NEXT SHEET ADDED INSIDE THE GLASS', 'RD'], ['B', 'LAMP ARM LENGTHENED, 264 UPPER', 'RD'], ['A', 'FIRST ISSUE FOR COMMENT', 'RD']];
  rev.forEach((r, i) => {
    const y = 4.01 - i * 0.235;
    d.text(r[0], 0.3, y, i ? 0.13 : 0.1, { c: i ? C.pale : C.sky }).text(r[1], 1.2, y, i ? 0.13 : 0.1, { c: i ? C.white : C.sky }).text(r[2], 8.75, y, i ? 0.13 : 0.1, { c: i ? C.white : C.sky });
    if (i) line(x0, y + 0.18, x1, y + 0.18);
  });
  line(1.0, 3.24, 1.0, 4.26); line(8.5, 3.24, 8.5, 4.26);
  d.text('TITLE', 0.18, 3.05, 0.095, { c: C.sky });
  d.text('WRITING DESK AT 02:14', 4.8, 2.6, 0.38, { align: 'c', track: 1.3, weight: 1.15 });
  d.text('GENERAL ARRANGEMENT, PLAN, ELEVATION AND DETAILS', 4.8, 2.29, 0.135, { align: 'c', c: C.gold });
  for (const x of [2.45, 4.85, 7.2]) line(x, 0.09, x, 2.16);
  field(0.09, 1.54, 'DRAWN', 'R. DOLL');
  field(2.45, 1.54, 'CHECKED', 'THE NIGHT');
  field(4.85, 1.54, 'DATE', '2026-12-09');
  field(7.2, 1.54, 'TIME', '02:14');
  field(0.09, 0.82, 'SCALE', '1 : 5', 0.34, C.pale);
  field(2.45, 0.82, 'UNITS', 'MILLIMETRES');
  field(4.85, 0.82, 'MATERIAL', 'AS LISTED');
  field(7.2, 0.82, 'SHEET', '2 OF 5', 0.34, C.pale);
  field(4.85, 0.09, 'DRAWING NUMBER', 'DRS-002', 0.36, C.pale);
  field(7.2, 0.09, 'REVISION', 'C', 0.36, C.pale);
  // third-angle projection symbol
  d.text('PROJECTION', 0.18, 0.64, 0.095, { c: C.sky });
  d.circle(0.62, 0.36, 0.2, S.med).circle(0.62, 0.36, 0.11, S.med).cross(0.62, 0.36, 0.27);
  d.path([[1.12, 0.16], [1.72, 0.25], [1.72, 0.47], [1.12, 0.56]], S.med, true).line(1.04, 0.36, 1.82, 0.36, S.centre);
  d.text('DO NOT SCALE', 2.6, 0.5, 0.17, { c: C.gold }).text('FROM DRAWING', 2.6, 0.22, 0.17, { c: C.gold });
}

function partsList(ctx) {
  const rows = [
    ['ITEM', 'QTY', 'DESCRIPTION', 'MATERIAL'],
    ['1', '1', 'DESK TOP, 1800 × 800 × 55', 'WALNUT'],
    ['2', '4', 'LEG, TURNED, WITH FERRULE', 'WALNUT, BRASS'],
    ['3', '1', 'MONITOR, 800 × 450, R3650', 'ALUMINIUM'],
    ['4', '1', 'STAND, FOOT 320 × 175', 'ALUMINIUM'],
    ['5', '1', 'LAMP BASE, WEIGHTED Ø200', 'BRASS, IRON'],
    ['6', '2', 'LAMP ARM WITH SPRINGS', 'BRASS'],
    ['7', '1', 'SHADE, Ø197', 'SPUN BRASS'],
    ['8', '1', 'FILAMENT LAMP, 2700 K', 'GLASS'],
    ['9', '1', 'MUG, Ø124 × 135', 'STONEWARE'],
    ['10', '1', `KEYBOARD, ${KEYS.length} KEYS`, 'ALUMINIUM'],
    ['11', String(KEYS.length), 'KEY SWITCH (DETAIL A)', 'AS DETAIL'],
    ['12', '1', 'MOUSE, WIRELESS', 'ABS'],
    ['13', '1', 'PLANT IN Ø162 POT', 'TERRACOTTA'],
  ];
  const rh = 0.26, h = rows.length * rh + 0.5;
  const d = wallPanel(ctx, 9.85, -3.39, 9.6, h);
  d.text('PARTS LIST', 4.8, h - 0.37, 0.22, { align: 'c', c: C.pale, track: 1.6 });
  const cols = [0.09, 1.0, 1.85, 6.75, 9.51];
  rows.forEach((r, i) => {
    const y = h - 0.5 - (i + 1) * rh + 0.06;
    d.line(0.09, y + rh - 0.06, 9.51, y + rh - 0.06, i < 2 ? S.med : S.hair);
    r.forEach((cell, j) => {
      const mid = j < 2;
      d.text(cell, mid ? (cols[j] + cols[j + 1]) / 2 : cols[j] + 0.14, y + 0.03, i ? 0.14 : 0.11, { align: mid ? 'c' : 'l', c: i === 0 ? C.sky : j === 0 ? C.pale : C.white });
    });
  });
  for (const x of cols.slice(1, -1)) d.line(x, 0.09, x, h - 0.5, S.thin);
}

function notes(ctx) {
  const d = wallPanel(ctx, -18.4, -7.55, 8.3, 4.9);
  d.text('GENERAL NOTES', 0.4, 4.35, 0.27, { c: C.pale, track: 1.4 }).line(0.4, 4.22, 4.1, 4.22, S.gold);
  [
    'ALL DIMENSIONS ARE IN MILLIMETRES.',
    'DO NOT SCALE FROM THIS DRAWING.',
    'BREAK ALL SHARP EDGES 0.5 MAX.',
    'TOLERANCE ±0.5 LINEAR, ±0.5° ANGULAR.',
    'OIL AND WAX ALL WALNUT SURFACES.',
    'EACH SCREEN HOLDS THE NEXT SHEET AT 1:5.',
    'THE NEXT SHEET IS CUT FROM MARBLE.',
    'DO NOT DRAW AFTER 02:14 WITHOUT COFFEE.',
  ].forEach((t, i) => d.text(`${i + 1}.`, 0.4, 3.72 - i * 0.46, 0.17, { c: C.gold }).text(t, 0.95, 3.72 - i * 0.46, 0.17));
}

// ---- geometric tolerances, datum flags and surface finish ------------------------------------------
function frameOf(d, x, y, symbol, value, datum, h = 0.2) {
  const w0 = h * 1.5, w1 = textWidth(value, h * 0.65) + h * 0.7, w2 = datum ? h * 1.4 : 0;
  d.rect(x, y, w0 + w1 + w2, h, S.gold).line(x + w0, y, x + w0, y + h, S.gold);
  const cx = x + w0 / 2, cy = y + h / 2, r = h * 0.3;
  if (symbol === 'flat') d.path([[cx - r * 1.3, cy - r * 0.7], [cx + r * 0.5, cy - r * 0.7], [cx + r * 1.3, cy + r * 0.7], [cx - r * 0.5, cy + r * 0.7]], S.dim, true);
  if (symbol === 'square') d.line(cx - r, cy - r, cx + r, cy - r, S.dim).line(cx, cy - r, cx, cy + r, S.dim);
  if (symbol === 'round') d.circle(cx, cy, r, S.dim, 20);
  if (symbol === 'position') d.circle(cx, cy, r * 0.75, S.dim, 20).cross(cx, cy, r * 1.25, S.dim);
  d.text(value, x + w0 + w1 / 2, y + h * 0.17, h * 0.65, { align: 'c', c: C.pale });
  if (datum) d.line(x + w0 + w1, y, x + w0 + w1, y + h, S.gold).text(datum, x + w0 + w1 + w2 / 2, y + h * 0.17, h * 0.65, { align: 'c', c: C.pale });
}

function datum(d, x, y, letter, h = 0.2) {
  d.path([[x - h * 0.4, y], [x + h * 0.4, y], [x, y + h * 0.55]], S.dim, true);
  for (const k of [-0.2, 0, 0.2]) d.line(x + k * h, y, x + k * h * 0.4, y + h * 0.35, S.ext);
  d.line(x, y + h * 0.55, x, y + h * 1.4, S.dim).rect(x - h * 0.55, y + h * 1.4, h * 1.1, h * 1.1, S.gold);
  d.text(letter, x, y + h * 1.68, h * 0.58, { align: 'c', c: C.pale });
}

function finish(d, x, y, ra, h = 0.18) {
  d.path([[x - h * 0.45, y + h * 0.8], [x, y], [x + h * 0.95, y + h * 1.7], [x + h * 2.6, y + h * 1.7]], S.dim);
  d.line(x - h * 0.45, y + h * 0.8, x + h * 0.45, y + h * 0.8, S.dim).text(ra, x + h * 1.8, y + h * 1.85, h * 0.62, { align: 'c', c: C.pale });
}

function tolerances({ ink }) {
  const front = ink.on(V(0, 0, DESK.z1 + 0.01));
  datum(front, -6.4, 0.01, 'A', 0.22);
  frameOf(front, 5.6, 0.42, 'flat', '0.5', 'A', 0.22);
  front.line(5.6, 0.53, 5.25, 0.53, S.dim).line(5.25, 0.53, 5.1, 0.01, S.dim).head(5.1, 0.01, -106, 0.12);
  finish(front, -5.7, 0.01, 'Ra 1.6', 0.17);
  const mug = ink.on(V(MUG.x - 1.55, 0, MUG.z + 0.9));
  frameOf(mug, 0, 0.5, 'round', '0.3', '', 0.17);
  mug.line(0.52, 0.58, 0.92, 0.72, S.dim).head(0.92, 0.72, 19, 0.1);
  const foot = ink.on(V(0, 0, 0.3));
  frameOf(foot, -1.28, 0.2, 'square', '0.2', 'A', 0.14);
  foot.line(-1.28, 0.27, -1.5, 0.14, S.dim).head(-1.5, 0.14, -148, 0.09);
}

// ---- floating views ----------------------------------------------------------------------------------
/** A leaf of vellum standing in space, turned toward the camera. Returns a plane centred on it. */
function leaf({ ink, solids }, centre, yaw, w, h, title, sub) {
  const q = new THREE.Quaternion().setFromAxisAngle(Y, yaw);
  const u = V(1, 0, 0).applyQuaternion(q), n = V(0, 0, 1).applyQuaternion(q);
  solids.add('panel', new THREE.BoxGeometry(w, h, 0.02), { p: centre.clone().addScaledVector(n, -0.03), q, outline: null });
  const d = ink.on(centre, u, Y);
  d.box(0, 0, w, h, S.med).box(0, 0, w - 0.14, h - 0.14, S.hair);
  for (const sx of [-1, 1]) for (const sy of [-1, 1]) {
    const x = (sx * w) / 2, y = (sy * h) / 2;
    d.line(x + sx * 0.06, y, x + sx * 0.28, y, S.gold).line(x, y + sy * 0.06, x, y + sy * 0.28, S.gold);
  }
  d.text(title, 0, h / 2 - 0.36, 0.17, { align: 'c', c: C.white, track: 1.3 }).line(-w / 2 + 0.25, h / 2 - 0.45, w / 2 - 0.25, h / 2 - 0.45, S.gold);
  d.text(sub, 0, h / 2 - 0.64, 0.1, { align: 'c', c: C.sky });
  return { d, q, u, n, centre };
}

function switchDetail(ctx) {
  const { scene, ink, M } = ctx;
  const O = V(10.7, 4.7, -1.1), k = 0.86;
  const view = leaf(ctx, O, -0.42, 4.3 * k, 6.3 * k, 'DETAIL A · KEY SWITCH', 'SCALE 6:1 · 61 OFF');
  const g = new THREE.Group();
  g.position.copy(O).addScaledVector(view.n, 0.85);
  g.scale.setScalar(k);
  scene.add(g);
  const solids = new Solids(M), pen = new Ink();
  const box = (kind, y, w, h, d, edge, outline = 'med') => {
    solids.add(kind, new THREE.BoxGeometry(w, h, d), { p: [0, y, 0], outline });
    pen.box(V(0, y, 0), [w, h, d], edge);
  };
  const square = (y, a, s) => pen.poly([V(-a, y, -a), V(a, y, -a), V(a, y, a), V(-a, y, a)], s, true);
  // 7 circuit board
  box('cut', -2.55, 1.6, 0.08, 1.6, S.gold, 'gold');
  for (const x of [-0.25, 0.3]) pen.ring(V(x, -2.5, 0.28), Y, 0.07, S.dim);
  pen.ring(V(0, -2.5, 0), Y, 0.17, S.dim);
  for (const pts of [[[-0.25, 0.28], [-0.55, 0.28], [-0.7, 0.1], [-0.7, -0.7]], [[0.3, 0.28], [0.55, 0.28], [0.55, -0.55], [0.1, -0.7]]]) pen.poly(pts.map(([x, z]) => V(x, -2.505, z)), S.ext);
  // 6 base housing
  box('raised', -1.85, 1.12, 0.42, 1.12, S.med);
  square(-1.635, 0.42, S.thin);
  pen.ring(V(0, -1.63, 0), Y, 0.2, S.med);
  pen.ring(V(0, -1.45, 0), Y, 0.1, S.med);
  for (const a of [0, 90, 180, 270]) pen.seg(V(Math.cos(a) * 0.1, -1.63, Math.sin(a) * 0.1), V(Math.cos(a) * 0.1, -1.45, Math.sin(a) * 0.1), S.thin);
  for (const [x, z] of [[-0.25, 0.28], [0.3, 0.28]]) pen.seg(V(x, -2.06, z), V(x, -2.4, z), S.gold);
  // 5 contact leaves
  for (const s of [-1, 1]) {
    const pts = [V(s * 0.1, -1.28, 0.3), V(s * 0.34, -1.18, 0.3), V(s * 0.34, -0.86, 0.3), V(s * 0.2, -0.76, 0.3)];
    for (const dz of [0, 0.14]) pen.poly(pts.map((p) => p.clone().add(V(0, 0, dz - 0.07))), S.gold);
    for (const p of pts) pen.seg(p.clone().add(V(0, 0, -0.07)), p.clone().add(V(0, 0, 0.07)), S.dim);
    pen.ring(V(s * 0.2, -0.78, 0.3), V(0, 0, 1), 0.03, S.dim, 0, 360, 8);
  }
  // 3 spring
  spring(pen, [V(0, -0.52, 0), V(0, -0.12, 0), V(0, 0.28, 0)], 0.22, 8, st(S.gold, {}), 18);
  // 4 top housing
  box('raised', 0.68, 1.16, 0.32, 1.16, S.med);
  square(0.85, 0.34, S.heavy);
  square(0.85, 0.5, S.thin);
  for (const s of [-1, 1]) pen.box(V(s * 0.62, 0.62, 0), [0.07, 0.18, 0.36], S.thin);
  // 2 stem
  box('gold', 1.3, 0.56, 0.26, 0.56, S.dim, 'gold');
  for (const s of [-1, 1]) pen.box(V(s * 0.33, 1.28, 0), [0.1, 0.2, 0.14], S.dim);
  for (const [a, b] of [[0.36, 0.1], [0.1, 0.36]]) box('gold', 1.55, a, 0.24, b, S.gold, 'gold');
  // 1 key cap, tapered and dished
  const lo = 0.68, hi = 0.54;
  square(1.92, lo, S.med);
  square(2.36, hi, S.heavy);
  square(2.355, hi - 0.07, S.hair);
  for (const [x, z] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) pen.seg(V(x * lo, 1.92, z * lo), V(x * hi, 2.36, z * hi), S.med);
  for (const z of [-0.4, 0, 0.4]) pen.poly(Array.from({ length: 13 }, (_, i) => { const x = -0.47 + (0.94 * i) / 12; return V(x, 2.36 - 0.07 * (1 - (x / 0.47) ** 2), z); }), S.thin);
  for (const [a, b] of [[0.36, 0.1], [0.1, 0.36]]) pen.box(V(0, 2.02, 0), [a, 0.18, b], st(S.hidden, { ds: 0.5 }));
  pen.seg(V(0, -2.75, 0), V(0, 2.6, 0), S.centre);
  solids.build(g);
  pen.build(g);

  // numbered balloons stay put while the parts turn
  const f = ink.on(O.clone().addScaledVector(view.n, 0.85), view.u, Y);
  const parts = [['A1', 2.14, 'KEY CAP', 1], ['A2', 1.35, 'STEM', -1], ['A4', 0.68, 'TOP HOUSING', 1], ['A3', -0.12, 'SPRING 55 g', -1], ['A5', -1.02, 'CONTACTS', 1], ['A6', -1.85, 'BASE', -1], ['A7', -2.55, 'CIRCUIT BOARD', 1]];
  for (const [id, y, name, s] of parts) {
    f.balloon(s * 1.55 * k, y * k, id, s * 0.82 * k, y * k, 0.17);
    f.text(name, s * 1.55 * k, y * k - 0.33, 0.085, { align: 'c', c: C.sky });
  }
  // detail circle round the socket it was drawn from, and the leader across to this view
  const h = KEYS.find((k) => k.label === 'H');
  ink.ring(V(h.x, 0.34, h.z), Y, 0.27, st(S.gold, { w: 0.012 }));
  return (t) => { g.rotation.y = 0.55 + (t / DUR) * PI2 * 2; };
}

function wheelTrain(ctx) {
  const { scene, ink } = ctx;
  const O = V(-9.7, 5.5, -1.7);
  const view = leaf(ctx, O, 0.38, 4.0, 4.4, 'DETAIL B · MOVEMENT', 'SCALE 8:1 · THE 02:14 WATCH');
  const base = O.clone().addScaledVector(view.n, 0.08);
  const plate = ink.on(base, view.u, Y);
  const A = [-0.5, -0.25], th = 0.62;
  const m1 = 0.052, rA = (m1 * 36) / 2, rB = (m1 * 12) / 2;
  const B = [A[0] + Math.cos(th) * (rA + rB), A[1] + Math.sin(th) * (rA + rB)];
  const th2 = -0.5, m2 = 0.045, rC = (m2 * 30) / 2, rD = (m2 * 10) / 2;
  const Dp = [B[0] + Math.cos(th2) * (rC + rD), B[1] + Math.sin(th2) * (rC + rD)];
  const bal = [-0.05, -1.45];
  plate.circle(A[0] + 0.45, A[1] - 0.15, 1.72, S.hair).circle(A[0] + 0.45, A[1] - 0.15, 1.66, S.faint);
  for (const [p, r] of [[A, rA], [B, rB], [B, rC], [Dp, rD]]) plate.circle(p[0], p[1], r, S.centre);
  plate.line(A[0], A[1], B[0], B[1], S.centre).line(B[0], B[1], Dp[0], Dp[1], S.centre);
  plate.dim(A[0], A[1], B[0], B[1], 0.62, '15.6', 0.09);

  const wheels = [];
  const wheel = (p, depth, build, cycles, phase) => {
    const g = new THREE.Group();
    g.position.copy(plate.P(p[0], p[1], depth));
    g.quaternion.copy(view.q);
    scene.add(g);
    const pen = new Ink();
    build(pen.on(V(0, 0, 0)));
    pen.build(g);
    wheels.push({ g, cycles, phase });
  };
  const gear = (r, teeth, spokes, s) => (d) => {
    d.path(gearPts(0, 0, r, teeth), s, true);
    d.circle(0, 0, r * 0.16, S.med).circle(0, 0, r * 0.07, S.gold);
    if (spokes) {
      d.circle(0, 0, r * 0.74, S.thin);
      for (let i = 0; i < spokes; i++) {
        const a = (i / spokes) * PI2;
        for (const o of [-0.1, 0.1]) d.line(Math.cos(a + o * 2.2) * r * 0.18, Math.sin(a + o * 2.2) * r * 0.18, Math.cos(a + o * 0.5) * r * 0.74, Math.sin(a + o * 0.5) * r * 0.74, S.thin);
      }
    }
  };
  const turned = new THREE.Euler();
  wheel(A, 0.06, gear(rA, 36, 5, S.gold), 2, th);
  wheel(B, 0.06, gear(rB, 12, 0, st(S.heavy, {})), -6, th + Math.PI + Math.PI / 12);
  wheel(B, 0.2, gear(rC, 30, 4, S.med), -6, th2);
  wheel(Dp, 0.2, gear(rD, 10, 0, S.gold), 18, th2 + Math.PI + Math.PI / 10);

  // balance wheel and hairspring, beating
  const balance = new THREE.Group();
  balance.position.copy(plate.P(bal[0], bal[1], 0.14));
  scene.add(balance);
  const pen = new Ink();
  const d = pen.on(V(0, 0, 0));
  d.circle(0, 0, 0.42, S.heavy).circle(0, 0, 0.36, S.thin);
  for (const a of [0, 1, 2]) d.line(0, 0, Math.cos((a * PI2) / 3) * 0.36, Math.sin((a * PI2) / 3) * 0.36, S.med);
  for (let i = 0; i < 12; i++) d.circle(Math.cos((i / 12) * PI2) * 0.46, Math.sin((i / 12) * PI2) * 0.46, 0.022, S.dim, 8);
  d.path(Array.from({ length: 121 }, (_, i) => { const a = (i / 24) * PI2, r = 0.05 + i * 0.0021; return [Math.cos(a) * r, Math.sin(a) * r]; }), S.dim);
  pen.build(balance);
  plate.circle(bal[0], bal[1], 0.55, S.hidden);
  plate.leader(A[0] - rA * 0.7, A[1] + rA * 0.7, -1.35, 1.2, 'Z 36', 0.11, {});
  plate.leader(Dp[0] + 0.05, Dp[1] - rD, 1.05, -1.05, 'Z 10', 0.11, {});
  plate.leader(bal[0] + 0.46, bal[1], 0.85, -1.75, 'BALANCE 4 Hz', 0.1, {});

  return (t) => {
    const ph = (t / DUR) * PI2;
    for (const w of wheels) {
      turned.set(0, 0, w.phase + ph * w.cycles);
      w.g.quaternion.copy(view.q).multiply(new THREE.Quaternion().setFromEuler(turned));
    }
    turned.set(0, 0, Math.sin(ph * 90) * 2.1);
    balance.quaternion.copy(view.q).multiply(new THREE.Quaternion().setFromEuler(turned));
  };
}

// section through the monitor on A-A, seen from the side
function sectionAA(ctx) {
  const view = leaf(ctx, V(-10.9, 1.55, 0.2), 0.5, 3.2, 6.9, 'SECTION A–A', 'THROUGH THE MONITOR · 1:5');
  const d = view.d.at(0.45, -2.85, 0.04);
  const top = SCREEN.cy + SCREEN.h / 2, bot = SCREEN.cy - SCREEN.h / 2;
  const K = 0.86; // heights, to fit the leaf
  const p = (z, y) => [z * 1.5, y * K];
  const poly = (pts, s) => d.path(pts.map(([z, y]) => p(z, y)), s, true);
  const zg = screenZ(1.85);
  // glass, panel, light guide and shell
  poly([[zg, bot], [zg + 0.035, bot], [zg + 0.035, top], [zg, top]], S.heavy);
  poly([[zg - 0.07, bot], [zg - 0.01, bot], [zg - 0.01, top], [zg - 0.07, top]], S.med);
  d.hatch([p(zg - 0.07, bot), p(zg - 0.01, bot), p(zg - 0.01, top), p(zg - 0.07, top)], 45, 0.09, S.hair);
  poly([[-0.22, bot - 0.15], [-0.34, bot], [-0.34, top], [-0.22, top + 0.15]], S.med);
  for (const [y0, y1] of [[bot - 0.17, bot], [top, top + 0.17]]) {
    const f = [p(-0.24, y0), p(0.1, y0), p(0.1, y1), p(-0.24, y1)];
    d.path(f, S.heavy, true).hatch(f, 45, 0.045, st(S.hair, { c: C.gold }));
  }
  // neck and foot, cut
  const neck = [p(-0.74, 0.13), p(-0.5, 0.13), p(-0.5, 2.7), p(-0.34, 2.75), p(-0.34, 2.95), p(-0.62, 2.8), p(-0.74, 2.6)];
  const foot = [p(-1.5, 0), p(0.26, 0), p(0.2, 0.14), p(-1.44, 0.14)];
  for (const loop of [neck, foot]) d.path(loop, S.heavy, true).hatch(loop, -45, 0.07, S.hair);
  poly([[-0.16, top + 0.21], [0.12, top + 0.21], [0.12, top + 0.45], [-0.16, top + 0.45]], S.med);
  d.circle(...p(0.12, top + 0.33), 0.08, S.gold, 12);
  d.line(...p(-0.62, -0.25), ...p(-0.62, 3.2), S.centre);
  d.dim(...p(-1.5, 0), ...p(0.26, 0), -0.32, '176', 0.11);
  d.dim(...p(0.1, 0), ...p(0.1, top), -0.38, '565', 0.12);
  d.leader(...p(zg + 0.02, 4.4), 0.62, 4.45 * K, 'GLASS', 0.095, {});
  d.leader(...p(zg - 0.04, 3.5), 0.62, 3.5 * K, 'PANEL', 0.095, {});
  d.leader(...p(-0.3, 2.35), -0.95, 2.0 * K, 'SHELL', 0.095, {});
}
