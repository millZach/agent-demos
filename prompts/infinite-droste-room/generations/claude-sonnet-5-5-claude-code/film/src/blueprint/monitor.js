// The monitor: curved bezel, webcam, stand and every dimension of it. Nothing here may cross
// the glass: the film passes through it.
import * as THREE from 'three';
import { V, roundedBox } from '../common.js';
import { SCREEN, screenZ } from '../layout.js';
import { slab, roundRect } from '../kit.js';
import { Draft, S, st, C } from './ink.js';
import { shadow } from './paint.js';
import { screw, piped } from './wire.js';

const { w: W, h: H, cy: CY } = SCREEN;

// like common.bend, but keeps the rounded box's own smooth normals for the silhouette pass
function bendKeep(g) {
  const p = g.attributes.position;
  for (let i = 0; i < p.count; i++) p.setZ(i, p.getZ(i) + screenZ(p.getX(i)));
  return g;
}

/** A rectangle round the glass, `m` outside it, following the curve at depth z. */
function curved(m, z, y0 = CY - H / 2 - m, y1 = CY + H / 2 + m) {
  const pts = [];
  const half = W / 2 + m;
  for (let i = 0; i <= 36; i++) { const x = -half + (2 * half * i) / 36; pts.push(V(x, y1, screenZ(x) + z)); }
  for (let i = 36; i >= 0; i--) { const x = -half + (2 * half * i) / 36; pts.push(V(x, y0, screenZ(x) + z)); }
  return pts;
}

export function buildMonitor({ scene, ink, solids }) {
  const flat = (g) => g.rotateX(-Math.PI / 2);
  const bar = (bw, bh, x, y, mid, kind = 'body', d = 0.34, z = -0.07, outline = 'med') => {
    const g = roundedBox(bw, bh, d, Math.min(0.05, bh / 2, bw / 2), 3, mid);
    g.translate(x, y, z);
    solids.add(kind, bendKeep(g), { outline });
  };
  const t = 0.17;
  for (const side of [1, -1]) {
    bar(W + 2 * t, t, 0, CY + side * (H / 2 + t / 2), 40);
    bar(t, H + 0.02, side * (W / 2 + t / 2), CY, 1);
  }
  const shell = roundedBox(W + 0.3, H + 0.3, 0.14, 0.05, 2, 40);
  shell.translate(0, CY, -0.27);
  solids.add('dark', bendKeep(shell), { outline: null });

  // front arrises: glass edge, bezel, outer rim and the back edge
  ink.poly(curved(0.014, 0.11), S.heavy, true);
  ink.poly(curved(0.05, 0.115), S.hair, true);
  ink.poly(curved(0.17, 0.105), S.med, true);
  ink.poly(curved(0.205, 0.095), S.thin, true);
  ink.poly(curved(0.19, -0.345), S.thin, true);
  for (const sx of [-1, 1]) {
    for (const sy of [-1, 1]) {
      const x = sx * (W / 2 + 0.19), y = CY + sy * (H / 2 + 0.19);
      ink.seg(V(x, y, screenZ(x) + 0.1), V(x, y, screenZ(x) - 0.345), S.thin);
      screw(ink, V(sx * (W / 2 + 0.085), CY + sy * (H / 2 + 0.085), screenZ(W / 2) + 0.102), V(0, 0, 1), 0.04, S.hair);
    }
  }
  // ventilation slots along the top of the shell
  for (let i = -15; i <= 15; i++) {
    const x = i * 0.2;
    ink.seg(V(x, CY + H / 2 + 0.172, screenZ(x) - 0.29), V(x + 0.08, CY + H / 2 + 0.172, screenZ(x) - 0.14), S.hair);
  }

  // stand: neck, foot and cable port
  solids.add('body', flat(slab(roundRect(0.78, 0.24, 0.1), 2.6, 0.03)), { p: [0, 1.45, -0.62], outline: 'med' });
  solids.add('raised', flat(slab(roundRect(3.2, 1.75, 0.3), 0.13, 0.05)), { p: [0, 0.075, -0.62], outline: 'heavy' });
  for (const y of [0.012, 0.138]) ink.poly(Draft.rrectPts(0, -0.62, 3.2, 1.75, 0.3, 6).map(([x, z]) => V(x, y, z)), y > 0.1 ? S.heavy : S.med, true);
  ink.poly(Draft.rrectPts(0, -0.62, 3.02, 1.57, 0.24, 6).map(([x, z]) => V(x, 0.14, z)), S.hair, true);
  for (const x of [-1.35, 1.35]) screw(ink, V(x, 0.145, 0.05), V(0, 1, 0), 0.05);
  for (const sx of [-0.39, 0.39]) for (const sz of [-0.12, 0.12]) ink.seg(V(sx, 0.14, -0.62 + sz), V(sx, 2.75, -0.62 + sz), Math.abs(sz) > 0 && sz > 0 ? S.med : S.thin);
  ink.seg(V(0, -0.1, -0.5), V(0, 2.9, -0.5), S.centre);
  for (const r of [0.19, 0.125]) ink.ring(V(0, 0.72, -0.49), V(0, 0, 1), r, r > 0.15 ? S.med : S.thin);
  ink.ring(V(0, 1.45, -0.495), V(0, 0, 1), 0.06, S.thin);
  piped(ink, [V(0.1, 2.2, -0.55), V(0.0, 0.8, -0.5), V(0.15, 0.35, -1.1), V(1.0, 0.04, -1.9), V(1.2, 0.04, -2.55)], 0.028, { sides: 2, rings: 0, s: S.thin });
  shadow(scene, 0, 0.006, -0.62, 3.2, 1.75, { round: 0.3, soft: 0.45 });

  webcam(ink, solids);
  chin(ink);
  notes(ink, solids);
  dimensions(ink);
}

function webcam(ink, solids) {
  const y = CY + H / 2 + 0.33, z = -0.02;
  solids.add('body', roundedBox(1.0, 0.24, 0.28, 0.1), { p: [0, y, z], outline: 'med' });
  solids.add('dark', roundedBox(0.4, 0.14, 0.34, 0.03), { p: [0, y - 0.125, -0.12], outline: 'fine' });
  const f = ink.on(V(0, y, z + 0.145));
  f.rrect(0, 0, 0.98, 0.22, 0.1, S.med);
  for (const [r, s] of [[0.095, S.heavy], [0.07, S.thin], [0.035, S.gold]]) f.circle(0, 0, r, s);
  f.arc(0, 0, 0.05, 100, 160, st(S.thin, { c: C.white }));
  f.cross(0, 0, 0.17, S.centre);
  f.circle(0.3, 0, 0.016, S.gold, 10);
  for (let i = -2; i <= 2; i++) f.line(-0.31 + i * 0.03, -0.05, -0.31 + i * 0.03, 0.05, S.hair);
}

// maker's plate, power button and indicator on the bottom bezel
function chin(ink) {
  const y = CY - H / 2 - 0.09;
  const f = ink.on(V(0, y, 0.118));
  for (let i = 0; i < 3; i++) f.rect(-0.47 + i * 0.019, -0.05 + i * 0.014, 0.14 - i * 0.038, 0.1 - i * 0.028, S.thin);
  f.text('D R O S T E', -0.25, -0.038, 0.076, { c: C.white });
  const r = ink.on(V(0, y, screenZ(3.2) + 0.12));
  for (let i = 0; i < 3; i++) r.circle(2.7 + i * 0.17, 0, 0.028, S.thin, 12);
  r.circle(3.55, 0, 0.022, S.gold, 10).circle(3.55, 0, 0.04, S.hair, 12);
}

// the two notes stuck below the glass
function notes(ink, solids) {
  for (const [x, rz, ry, lines] of [[3.5, -0.07, -0.09, ['NEXT SHEET', 'IS INSIDE', 'THE GLASS']], [-3.62, 0.09, 0.09, ['CHECK FIT', 'AT 1:5', 'BEFORE 3 AM']]]) {
    const p = V(x, 0.76, 0.3);
    const q = new THREE.Quaternion().setFromEuler(new THREE.Euler(0, ry, rz));
    solids.add('gold', new THREE.BoxGeometry(0.6, 0.6, 0.012), { p, q, outline: null });
    const f = ink.on(p.clone().add(V(0, 0, 0.012)), V(1, 0, 0).applyQuaternion(q), V(0, 1, 0).applyQuaternion(q));
    f.path([[-0.3, -0.3], [0.2, -0.3], [0.3, -0.2], [0.3, 0.3], [-0.3, 0.3]], S.gold, true).path([[0.2, -0.3], [0.2, -0.2], [0.3, -0.2]], S.dim);
    f.circle(0, 0.255, 0.028, S.gold, 10);
    lines.forEach((l, i) => f.text(l, 0, 0.12 - i * 0.14, 0.064, { align: 'c', c: C.pale }));
  }
}

function dimensions(ink) {
  const z = 0.14;
  const top = CY + H / 2, bot = CY - H / 2;
  ink.dim(V(-W / 2, top, screenZ(4) + z), V(W / 2, top, screenZ(4) + z), V(0, 1.12, 0), '800  VIEWABLE', 0.2);
  ink.dim(V(W / 2, bot, screenZ(4) + z), V(W / 2, top, screenZ(4) + z), V(0.95, 0, 0), '450', 0.22);
  ink.dim(V(W / 2 + 0.17, bot - 0.17, screenZ(4) + z), V(W / 2 + 0.17, top + 0.17, screenZ(4) + z), V(1.5, 0, 0), '484 OVERALL', 0.17);
  ink.dim(V(-W / 2, 0, screenZ(4) + z), V(-W / 2, bot, screenZ(4) + z), V(-0.75, 0, 0), '115', 0.15);
  ink.dim(V(-W / 2 - 0.17, top + 0.17, screenZ(4) + z), V(W / 2 + 0.17, top + 0.17, screenZ(4) + z), V(0, 1.5, 0), '834', 0.17);

  const f = ink.on(V(0, 0, 0.16));
  // radius of the curve, struck from far in front
  f.leader(-2.55, top + 0.1, -3.05, top + 0.46, 'R3650', 0.15, { sub: 'SAG 22' });
  f.leader(2.55, top + 0.1, 3.0, top + 0.5, 'Ø918 DIAGONAL', 0.13, { sub: '16 : 9' });
  // section line A-A, broken where it would cross the glass
  for (const [y0, y1] of [[top + 0.26, top + 0.82], [bot - 0.28, bot - 0.82]]) {
    const x = 1.85, zz = ink.on(V(0, 0, screenZ(x) + 0.17));
    zz.line(x, y0, x, y1, st(S.heavy, { c: C.gold, w: 0.04 }));
    const ya = Math.abs(y1 - CY) > Math.abs(y0 - CY) ? y1 : y0;
    zz.line(x, ya, x + 0.34, ya, S.gold).head(x + 0.36, ya, 0, 0.17, S.gold);
    zz.text('A', x + 0.18, ya + (ya > CY ? 0.1 : -0.3), 0.2, { align: 'c', c: C.pale, weight: 1.2 });
  }
  // screen centre lines, outside the frame only
  for (const side of [-1, 1]) f.line(side * 4.28, CY, side * 5.1, CY, S.centre);
  f.line(0, top + 0.62, 0, top + 1.9, S.centre);
  f.balloon(-4.9, 4.55, '3', -4.12, 4.2, 0.2);
  f.text('MONITOR', -4.9, 4.9, 0.1, { align: 'c', c: C.sky });
  const g = ink.on(V(0, 0, 0.3));
  g.balloon(2.35, 0.55, '4', 1.45, 0.14, 0.17);
  g.text('STAND', 2.6, 0.54, 0.09, { c: C.sky }).text('320 × 175', 2.6, 0.38, 0.08, { c: C.sky });
}
