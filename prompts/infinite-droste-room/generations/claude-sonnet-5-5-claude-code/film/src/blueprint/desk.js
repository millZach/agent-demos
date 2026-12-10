// The desk: solid volumes, its construction lines, the millimetre scales engraved along its
// edges, the lamp's illuminance contours and its plan projected onto the floor.
import { V, rng, roundedBox } from '../common.js';
import { lathe } from '../kit.js';
import { DESK, KB, MUG, LAMP, MOUSE } from '../layout.js';
import { Draft, S, st, C } from './ink.js';
import { shadow } from './paint.js';

const mm = (units) => String(Math.round(units * 100));
const LEG = [[0, 0], [0.2, 0.02], [0.24, 0.5], [0.33, 6.2], [0.36, 6.5], [0.3, 6.75], [0.34, 6.9]];

export function buildDesk({ scene, ink, solids }) {
  const { x0, x1, z0, z1, thick, floor } = DESK;
  const W = x1 - x0, D = z1 - z0, midZ = (z0 + z1) / 2;

  solids.add('deskTop', roundedBox(W, thick, D, 0.07, 3), { p: [0, -thick / 2, midZ], outline: 'heavy' });
  solids.add('wood', roundedBox(16.2, 0.75, 6.8, 0.05), { p: [0, -0.92, 1.3], outline: 'med' });
  // arrises of the slab
  for (const y of [-0.055, -thick + 0.055]) {
    ink.poly(Draft.rrectPts(0, midZ, W - 0.02, D - 0.02, 0.07, 4).map(([x, z]) => V(x, y, z)), y > -0.3 ? S.med : S.thin, true);
  }
  // breadboard joint and the hidden edges of the apron
  for (const x of [x0 + 0.75, x1 - 0.75]) ink.seg(V(x, 0.004, z0 + 0.1), V(x, 0.004, z1 - 0.1), S.hair);
  ink.box(V(0, -0.92, 1.3), [16.0, 0.55, 6.6], st(S.hidden, { c: C.deep }));

  // drawers with turned brass pulls
  for (const x of [-5.2, 5.2]) {
    solids.add('wood', roundedBox(4.4, 0.5, 0.06, 0.02), { p: [x, -0.92, 4.72], outline: 'fine' });
    const face = ink.on(V(x, -0.92, 4.76));
    face.box(0, 0, 4.18, 0.34, S.thin).box(0, 0, 4.4, 0.5, S.med);
    face.circle(-1.75, 0, 0.055, S.thin).cross(-1.75, 0, 0.09, S.hair);
    for (const dx of [-0.7, 0.7]) ink.ring(V(x + dx, -0.92, 4.87), V(0, 0, 1), 0.065, S.gold);
    for (const dy of [-0.055, 0.055]) ink.seg(V(x - 0.7, -0.92 + dy, 4.86), V(x + 0.7, -0.92 + dy, 4.86), S.gold);
  }

  // turned legs with brass ferrules
  const profile = lathe(LEG, 24), ferrule = lathe([[0, 0], [0.23, 0.03], [0.21, 0.55], [0, 0.55]], 24);
  for (const x of [-8.1, 8.1]) {
    for (const z of [-1.8, 4.5]) {
      solids.add('wood', profile, { p: [x, floor + 0.55, z], outline: 'med' });
      solids.add('raised', ferrule, { p: [x, floor, z], outline: 'gold' });
      for (const [r, y] of LEG.slice(1)) ink.ring(V(x, floor + 0.55 + y, z), V(0, 1, 0), r + 0.004, S.thin);
      for (const y of [1.1, 1.18, 5.7, 5.78]) ink.ring(V(x, floor + 0.55 + y, z), V(0, 1, 0), 0.25 + y * 0.0145, S.thin);
      for (let i = 0; i < 8; i++) {
        const a = (i / 8) * Math.PI * 2 + 0.2;
        ink.poly(LEG.slice(1).map(([r, y]) => V(x + Math.cos(a) * (r + 0.003), floor + 0.55 + y, z + Math.sin(a) * (r + 0.003))), S.hair);
      }
      ink.seg(V(x, floor - 0.3, z), V(x, 0.35, z), S.centre);
      shadow(scene, x, floor + 0.01, z, 0.5, 0.5, { round: 0.25, soft: 0.5 });
    }
  }

  grain(ink);
  surface(scene, ink);
  dimensions(ink);
  floorPlan(ink);
}

// the timber convention: figured walnut on the face and front edge, growth rings on the end grain
function grain(ink) {
  const { x0, x1, z0, z1, thick } = DESK;
  const R = rng(71);
  const knots = [[-2.9, 4.62, 0.34], [1.7, -1.5, 0.3], [5.6, 1.15, 0.26], [-5.9, -1.35, 0.3]];
  // the figure parts round each knot
  const bent = (x, z) => knots.reduce((v, [kx, kz, r]) => {
    const dx = (x - kx) / (r * 3.2), dz = z - kz;
    return v + Math.sign(dz || 1) * r * 0.55 * Math.exp(-dx * dx - (dz * dz) / (r * r * 2.5));
  }, z);
  const pale = C.deep.clone().multiplyScalar(0.75);
  for (let z = z0 + 0.22; z < z1 - 0.34; z += 0.13 + R() * 0.17) {
    let x = x0 + 0.3 + R() * 1.5;
    while (x < x1 - 1) {
      const len = 1.2 + R() * 4.5, end = Math.min(x + len, x1 - 0.3), ph = R() * 6, amp = 0.012 + R() * 0.045;
      const n = Math.ceil((end - x) / 0.2);
      const pts = Array.from({ length: n + 1 }, (_, i) => {
        const px = x + ((end - x) * i) / n;
        return V(px, 0.0035, bent(px, z + Math.sin(px * 1.3 + ph) * amp + Math.sin(px * 0.37 + ph * 2) * amp * 1.6));
      });
      ink.poly(pts, st(S.hair, { c: pale, w: 0.005, wave: 0.2 }));
      x = end + 0.25 + R() * 1.3;
    }
  }
  for (const [x, z, r] of knots) {
    for (let k = 1; k <= 4; k++) {
      ink.poly(Array.from({ length: 29 }, (_, i) => {
        const a = (i / 28) * Math.PI * 2, s = (r * k) / 4 * (1 + 0.09 * Math.sin(a * 3 + k));
        return V(x + Math.cos(a) * s * 1.35, 0.0035, z + Math.sin(a) * s * 0.42);
      }), st(S.hair, { c: k < 2 ? C.cobalt : pale, w: 0.005, wave: 0.2 }));
    }
  }
  // long grain on the front edge
  for (let k = 1; k <= 5; k++) {
    const y = -(thick * k) / 6, ph = R() * 6;
    ink.poly(Array.from({ length: 91 }, (_, i) => {
      const px = x0 + 0.15 + ((x1 - x0 - 0.3) * i) / 90;
      return V(px, y + Math.sin(px * 0.8 + ph) * 0.022, z1 + 0.004);
    }), st(S.hair, { c: pale, w: 0.005, wave: 0.2 }));
  }
  // end grain: rings struck from the heart of each board
  for (const x of [x0 - 0.004, x1 + 0.004]) {
    for (const [cz, cy] of [[-1.2, -1.05], [1.55, 0.6], [4.3, -1.2]]) {
      for (let r = 0.12; r < 2.4; r += 0.09 + R() * 0.05) {
        let run = [];
        const flush = () => { if (run.length > 1) ink.poly(run, st(S.hair, { c: pale, w: 0.004, wave: 0 })); run = []; };
        for (let i = 0; i <= 120; i++) {
          const a = (i / 120) * Math.PI * 2;
          const z = cz + Math.cos(a) * r, y = cy + Math.sin(a) * r * 0.8;
          if (y > -thick + 0.04 && y < -0.04 && Math.abs(z - cz) < 1.37 && z > z0 + 0.08 && z < z1 - 0.08) run.push(V(x, y, z));
          else flush();
        }
        flush();
      }
    }
  }
}

// everything printed flat on the top of the desk; u runs right, v runs toward the back
function surface(scene, ink) {
  const { x0, x1, z0, z1 } = DESK;
  const t = ink.on(V(0, 0.006, 0), V(1, 0, 0), V(0, 0, -1));
  const at = (x, z) => [x, -z];

  // engraved scales along the front and left edges, one tick every 10 mm
  const fz = -(z1 - 0.07);
  for (let i = 0; i <= 180; i++) {
    const x = x0 + i * 0.1;
    const len = i % 10 === 0 ? 0.17 : i % 5 === 0 ? 0.115 : 0.07;
    t.line(x, fz, x, fz + len, i % 10 === 0 ? S.dim : S.ext);
    if (i % 10 === 0 && i > 0 && i < 180) t.text(String(i * 10), x, fz + 0.21, 0.085, { align: 'c', c: C.pale });
  }
  for (let i = 0; i <= 80; i++) {
    const z = z1 - i * 0.1;
    const len = i % 10 === 0 ? 0.17 : i % 5 === 0 ? 0.115 : 0.07;
    t.line(x0 + 0.07, -z, x0 + 0.07 + len, -z, i % 10 === 0 ? S.dim : S.ext);
    if (i % 10 === 0 && i > 0 && i < 80) t.text(String(i * 10), x0 + 0.29, -z - 0.04, 0.085, { c: C.pale });
  }
  t.rect(x0 + 0.36, -(z1 - 0.4), x1 - x0 - 0.72, z1 - z0 - 0.8, S.hair);

  // centre lines of the desk and of the monitor
  t.line(0, -(z1 + 0.3), 0, -(z0 - 0.3), S.centre);
  t.line(x0 - 0.3, -((z0 + z1) / 2), x1 + 0.3, -((z0 + z1) / 2), S.centre);
  t.line(x0 + 0.5, 0.62, x1 - 0.5, 0.62, S.centre);
  t.text('℄ DESK', 0.1, -4.15, 0.11, { c: C.gold });

  // illuminance contours from the lamp
  const [ax, ay] = at(LAMP.aim.x, LAMP.aim.z);
  for (const [rx, ry, label, sty] of [[0.55, 0.4, '750 lx', S.dim], [1.5, 1.05, '500 lx', S.ext], [2.55, 1.8, '300 lx', S.ext], [3.7, 2.6, '150 lx', st(S.ext, { dash: 1 })]]) {
    t.ellipse(ax, ay, rx, ry, st(sty, { dash: 1, ds: 1.4 }));
    t.text(label, ax - rx - 0.04, ay - 0.045, 0.09, { align: 'r', c: C.gold });
  }
  t.cross(ax, ay, 0.2, st(S.dim, {}));
  t.circle(ax, ay, 0.08, S.dim, 16);

  // setting-out of each object: centre marks, footprint and position from the datum corner
  const marks = [
    [MUG.x, MUG.z, 0.92, '9'], [6.75, 3.4, 0.47, null], [6.6, -0.9, 0.82, '13'], [LAMP.base.x, LAMP.base.z, 0.98, '5'],
  ];
  for (const [x, z, r] of marks) {
    t.circle(x, -z, r + 0.09, st(S.hidden, { c: C.sky }));
    t.cross(x, -z, r + 0.36);
  }
  for (const [x, z, w, d] of [[KB.cx, KB.cz, KB.w + 0.62, KB.d + 0.62], [MOUSE.x, MOUSE.z + 0.3, 1.95, 2.35]]) {
    t.rrect(x, -z, w, d, 0.22, st(S.phantom, { c: C.cobalt }));
  }
  t.cross(KB.cx, -KB.cz, 0.3);

  // datum corner
  const dz = -(z1 - 0.62), dx = x0 + 0.62;
  t.circle(dx, dz, 0.14, S.gold).cross(dx, dz, 0.24, S.dim);
  t.path([[dx, dz], [dx + 0.099, dz], [dx + 0.07, dz + 0.07], [dx, dz + 0.099]], S.gold, true);
  t.hatch([[dx, dz], [dx + 0.099, dz], [dx + 0.07, dz + 0.07], [dx, dz + 0.099]], 45, 0.018, S.dim);
  t.text('DATUM 0,0', dx + 0.3, dz - 0.05, 0.1, { c: C.gold });

  // bits of draughtsman's setting-out around the keyboard
  t.arc(KB.cx, -KB.cz, 4.15, 195, 232, S.hair).arc(KB.cx, -KB.cz, 4.15, -52, -15, S.hair);
  for (const [x, z, label] of [[1.3, 4.62, 'KEYBOARD  10'], [3.3, 4.98, 'MOUSE  12']]) {
    t.text(label, x, -z - 0.05, 0.11, { align: 'c', c: C.sky });
  }
  t.text('DESK TOP  1  ·  SOLID WALNUT  ·  55 THK', 5.7, -0.5, 0.11, { align: 'c', c: C.sky });
}

function dimensions(ink) {
  const { x0, x1, z0, z1, thick, floor } = DESK;
  ink.dim(V(x0, 0, z1), V(x1, 0, z1), V(0, -1.75, 0.42), mm(x1 - x0), 0.34);
  ink.dim(V(x1, 0, z0), V(x1, 0, z1), V(0.85, 0, 0), mm(z1 - z0), 0.27);
  ink.dim(V(x1, floor, z1), V(x1, 0, z1), V(1.55, 0, 0), mm(-floor), 0.3);
  ink.dim(V(x1, -thick, z1), V(x1, 0, z1), V(0.55, 0, 0), mm(thick), 0.15);
  ink.dim(V(-8.1, -2.4, 4.5), V(8.1, -2.4, 4.5), V(0, -0.9, 0), `${mm(16.2)} LEG CTRS`, 0.26);
  ink.dim(V(8.1, -4.4, -1.8), V(8.1, -4.4, 4.5), V(0, -0.8, 0), mm(6.3), 0.22);
  ink.dim(V(-8.1, -1.3, 4.5), V(-8.1, 0, 4.5), V(-1.55, 0, 0), '130', 0.2);
  // turned leg, a few diameters
  ink.on(V(-8.1, 0, 4.5)).leader(0.28, -3.5, 0.9, -4.1, 'Ø66 → Ø40', 0.2, { sub: 'LEG, TURNED  2  (4 OFF)' });
  ink.on(V(8.1, 0, 4.5)).leader(0.22, -7.7, -0.9, -7.2, 'BRASS FERRULE', 0.2, { sub: 'Ø46 × 55' });
}

// the plan view, projected down onto the floor in the manner of a glass projection box
function floorPlan(ink) {
  const { x0, x1, z0, z1, floor } = DESK;
  const f = ink.on(V(0, floor + 0.012, 0), V(1, 0, 0), V(0, 0, -1));
  const proj = st(S.phantom, { c: C.cobalt, ds: 1.8 });
  for (const [x, z] of [[x0, z0], [x1, z0], [x0, z1], [x1, z1]]) ink.seg(V(x, -0.55, z), V(x, floor, z), proj);
  f.rect(x0, -z1, x1 - x0, z1 - z0, st(S.dim, { dash: 1, ds: 2 }));
  for (const x of [-8.1, 8.1]) for (const z of [-1.8, 4.5]) f.circle(x, -z, 0.36, S.med).circle(x, -z, 0.2, S.thin).cross(x, -z, 0.7);
  f.line(0, -(z1 + 2.4), 0, -(z0 - 1.6), S.centre);
  // the rug and its border
  f.rect(-13, -14, 26, 18, st(S.thin, { w: 0.03 })).rect(-12.2, -13.2, 24.4, 16.4, st(S.hair, { w: 0.02 }));
  for (let x = -12.2; x < 12.15; x += 0.8) {
    for (const v of [-14, 3.2]) f.path([[x, v], [x + 0.4, v + 0.8], [x + 0.8, v]], st(S.hair, { w: 0.02 }));
  }
  // floorboards
  for (let x = -22; x <= 30.8; x += 2.2) {
    const outside = Math.abs(x) > 13;
    for (const [a, b] of outside ? [[-14, 5.5]] : [[-14, -14], [4, 5.5]]) if (b > a) f.line(x, a, x, b, S.faint);
  }
  f.text('PLAN VIEW  —  PROJECTED  ·  SCALE 1:20', 0, -9.6, 0.42, { align: 'c', c: C.sky, track: 1.3 });
  f.text('RUG 2600 × 1800', -12.5, -12.6, 0.32, { c: C.cobalt });
  f.dim(x0, -z1, x1, -z1, -1.9, '1800', 0.4);
  // north point
  f.circle(11, -9, 1.1, S.thin).line(11, -10.4, 11, -7.5, S.thin).path([[11, -7.5], [10.55, -9], [11, -8.6], [11.45, -9]], S.gold, true).text('N', 11, -7.3, 0.55, { align: 'c', c: C.pale });
}
