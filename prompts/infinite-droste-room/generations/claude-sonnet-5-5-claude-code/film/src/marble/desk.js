// The altar table and what rides on it: pietra dura inlay, a keyboard of stone tablets set in
// gold, a gold scarab for a mouse and the carved frame round the glass.
import * as THREE from 'three';
import { V, rng, mesh, roundedBox, tube, canvasTexture, bend } from '../common.js';
import { SCREEN, DESK, KB, KEYS, MOUSE, screenZ } from '../layout.js';
import { PI, TAU, UP, clamp, smooth, xf, basis, euler, paint, merge, surface, turned, sweep, line, carve, frond, curlStem, flower, stem, boxUV } from './util.js';
import {
  ball, smallBall, block, acanthus, laurelLeaf, eggRow, beadRow, dentilRow, rosette, scallop, volute,
  column, urn, lowLeaf, highLeaf, innerVolute, capVolute,
} from './ornament.js';
import { FLOOR } from './architecture.js';

const leaf = laurelLeaf();
const wideLeaf = acanthus({ h: 1, w: 1.1, curl: 0.6 });
const crestShell = scallop(11, 1.5, 0.3);
const flatPlace = (y) => (a, b, h) => [a, y + h, b];
const DAIS = FLOOR + 0.9;

// a flat gold wire let into a stone surface
function ribbon(pts, width, y) {
  const pos = [], idx = [];
  for (let i = 0; i < pts.length; i++) {
    const a = pts[Math.max(0, i - 1)], b = pts[Math.min(pts.length - 1, i + 1)];
    let dx = b[0] - a[0], dz = b[1] - a[1];
    const l = Math.hypot(dx, dz) || 1;
    dx /= l; dz /= l;
    const w = (typeof width === 'function' ? width(i / (pts.length - 1)) : width) / 2;
    const h = typeof y === 'function' ? y(pts[i][0], pts[i][1]) : y;
    pos.push(pts[i][0] - dz * w, h, pts[i][1] + dx * w, pts[i][0] + dz * w, h, pts[i][1] - dx * w);
  }
  for (let i = 0; i < pts.length - 1; i++) { const k = i * 2; idx.push(k, k + 2, k + 1, k + 1, k + 2, k + 3); }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setIndex(idx);
  g.computeVertexNormals();
  const n = g.attributes.normal;
  if (n.getY(0) < 0) { idx.reverse(); g.setIndex(idx); g.computeVertexNormals(); }
  return paint(boxUV(g, 1));
}

const spiral = (cx, cz, r, a0, dir, turns = 1.5, n = 44) => Array.from({ length: n + 1 }, (_, i) => {
  const t = i / n, a = a0 + dir * t * TAU * turns, k = r * (1 - 0.8 * t);
  return [cx + Math.cos(a) * k, cz + Math.sin(a) * k];
});

// ---- the altar table ---------------------------------------------------------------------------
function inlay(B, I, M) {
  const x = 8.42, z0 = -2.02, z1 = 4.82, w = 0.46;
  const strip = (cx, cz, sx, sz, mat) => B.add(paint(new THREE.PlaneGeometry(sx, sz).rotateX(-PI / 2)), mat, { p: [cx, 0.0022, cz], tile: 3.5, cast: false });
  for (const cz of [z0, z1]) strip(0, cz, 2 * x - w, w, M.nero);
  for (const s of [-1, 1]) strip(s * x, (z0 + z1) / 2, w, z1 - z0 - w, M.nero);
  const rail = (d) => {
    const X = x + d, A = z0 - d, Z = z1 + d;
    const pts = [[-X, A], [X, A], [X, Z], [-X, Z], [-X, A]];
    for (let i = 0; i < 4; i++) B.add(ribbon(line(pts[i], pts[i + 1], 2), 0.04, 0.0045), M.gold, { cast: false });
  };
  rail(w / 2 + 0.02); rail(-w / 2 - 0.02); rail(w / 2 + 0.12);
  // a running vine of gold wire inside the black band
  const vine = (a, b) => {
    const dx = b[0] - a[0], dz = b[1] - a[1], len = Math.hypot(dx, dz), ux = dx / len, uz = dz / len;
    const n = Math.round(len / 0.72), step = len / n;
    const at = (s, o) => [a[0] + ux * s - uz * o, a[1] + uz * s + ux * o];
    B.add(ribbon(Array.from({ length: n * 10 + 1 }, (_, i) => { const s = (i / (n * 10)) * len; return at(s, Math.sin((s / step) * PI) * 0.1); }), 0.026, 0.005), M.gold, { cast: false });
    for (let i = 0; i < n; i++) {
      const side = i % 2 ? -1 : 1;
      const [cx, cz] = at((i + 0.5) * step, -side * 0.025);
      B.add(ribbon(spiral(cx, cz, 0.11, Math.atan2(uz, ux) + side * PI * 0.5, side, 1.4, 30), (t) => 0.026 - 0.016 * t, 0.0052), M.gold, { cast: false });
      I.add(smallBall, M.pearl, V(cx, 0.003, cz), null, [0.022, 0.008, 0.022], null, false);
    }
  };
  vine([-x + 0.45, z0], [x - 0.45, z0]);
  vine([-x + 0.45, z1], [x - 0.45, z1]);
  vine([-x, z0 + 0.45], [-x, z1 - 0.45]);
  vine([x, z0 + 0.45], [x, z1 - 0.45]);
  for (const cx of [-x, x]) {
    for (const cz of [z0, z1]) {
      const disc = (r, y, mat) => B.add(paint(new THREE.CircleGeometry(r, 40).rotateX(-PI / 2)), mat, { p: [cx, y, cz], tile: 1.6, cast: false });
      disc(0.36, 0.006, M.gold); disc(0.31, 0.007, M.verde); disc(0.17, 0.008, M.gold); disc(0.13, 0.009, M.rosso);
      for (let i = 0; i < 8; i++) { const a = (i / 8) * TAU; I.add(smallBall, M.pearl, V(cx + Math.cos(a) * 0.24, 0.006, cz + Math.sin(a) * 0.24), null, [0.033, 0.016, 0.033], null, false); }
    }
  }
}

function table(B, I, M) {
  const width = DESK.x1 - DESK.x0, depth = DESK.z1 - DESK.z0, midZ = (DESK.z0 + DESK.z1) / 2;
  B.add(roundedBox(width, DESK.thick, depth, 0.09, 4), M.polished, { p: [0, -DESK.thick / 2, midZ], off: [0.13, 0.41] });
  inlay(B, I, M);
  // the edge: a gilt arris, egg-and-dart on a black ground, and beads beneath
  const x1 = DESK.x1, z0 = DESK.z0, z1 = DESK.z1;
  const edge = [[-x1, z0], [-x1, z1], [x1, z1], [x1, z0]];
  B.add(sweep(edge, [[0.0, -0.09], [0.04, -0.075], [0.055, -0.04], [0.03, -0.015], [-0.02, -0.012]], flatPlace(0)), M.trim, {});
  B.add(sweep(edge, [[0.004, -0.43], [0.004, -0.12]], flatPlace(0)), M.nero, {});
  B.add(sweep(edge, [[0.0, -0.55], [0.05, -0.53], [0.075, -0.48], [0.04, -0.44], [0.0, -0.43]], flatPlace(0)), M.trim, {});
  const front = V(0, 0, 1);
  eggRow(I, M.gold, V(-x1 + 0.06, -0.265, z1 + 0.012), V(x1 - 0.06, -0.265, z1 + 0.012), front, 0.26);
  for (const s of [-1, 1]) eggRow(I, M.gold, V(s * (x1 + 0.012), -0.265, z0 + 0.05), V(s * (x1 + 0.012), -0.265, z1 - 0.06), V(s, 0, 0), 0.26);
  beadRow(I, M.gold, V(-x1, -0.6, z1 - 0.02), V(x1, -0.6, z1 - 0.02), 0.13);

  // the apron: a carved frieze, gilt on black marble
  const ax = 8.1, az = 4.75;
  B.add(roundedBox(2 * ax, 1.02, az + 2.1, 0.05), M.white, { p: [0, -1.07, (az - 2.1) / 2] });
  const scroll = carve(3.8, 0.74, (g, w, h) => {
    const f = (u) => [u * w, h / 2 + Math.sin(u * TAU) * h * 0.2];
    stem(g, f, 0.035, 0.035, 0.7, 150);
    for (const [u, s] of [[0.18, -1], [0.34, 1], [0.68, -1], [0.84, 1]]) curlStem(g, u * w, h / 2 + s * h * 0.15, h * 0.25, s * PI * 0.5, s, 1, 1.3, 0.15);
    for (let i = 0; i < 14; i++) {
      const u = (i + 0.5) / 14, [x, y] = f(u), a = (i % 2 ? 1 : -1) * 0.8;
      frond(g, x, y, a, h * 0.44, h * 0.22, 0.9, -a);
    }
    flower(g, w / 2, h / 2, h * 0.24, 1, 8);
  }, { depth: 0.12, res: 46, soft: 1 });
  B.add(roundedBox(2 * ax - 0.9, 0.78, 0.05, 0.01), M.nero, { p: [0, -1.07, az + 0.01] });
  for (let i = 0; i < 4; i++) B.add(scroll, M.gold, { p: [-5.7 + i * 3.8, -1.07, az + 0.045], s: [i % 2 ? -1 : 1, 1, 1], uv: 'keep', tile: 3 });
  for (const s of [-1, 1]) {
    B.add(roundedBox(0.05, 0.78, 6.2, 0.01), M.nero, { p: [s * (ax + 0.005), -1.07, 1.3] });
    for (const z of [-0.2, 2.9]) B.add(scroll, M.gold, { p: [s * (ax + 0.04), -1.07, z], r: [0, (s * PI) / 2, 0], s: [0.8, 1, 1], uv: 'keep', tile: 3 });
    // corner blocks carrying rosettes
    B.add(roundedBox(0.86, 1.1, 0.86, 0.05), M.white, { p: [s * 8, -1.07, 4.45] });
    B.add(paint(new THREE.TorusGeometry(0.32, 0.04, 10, 48)), M.burnished, { p: [s * 8, -1.07, 4.9] });
    I.add(rosette, M.gold, V(s * 8, -1.07, 4.9), null, 0.3);
  }
  for (const y of [-0.64, -1.52]) {
    B.add(roundedBox(2 * ax + 0.1, 0.07, 0.1, 0.03), M.trim, { p: [0, y, az + 0.04] });
    beadRow(I, M.gold, V(-ax + 0.5, y + (y > -1 ? -0.09 : -0.1), az + 0.05), V(ax - 0.5, y + (y > -1 ? -0.09 : -0.1), az + 0.05), 0.12);
  }
  // swags of bay between ribboned bosses, and a shell at the middle
  const R = rng(71);
  const hooks = [-7.4, -3.85, -0.75, 0.75, 3.85, 7.4];
  for (const [a, b] of [[0, 1], [1, 2], [3, 4], [4, 5]]) {
    const x0 = hooks[a], xe = hooks[b];
    const at = (t) => V(x0 + (xe - x0) * t, -1.6 - 0.72 * Math.sin(PI * t), az + 0.1 + 0.08 * Math.sin(PI * t));
    for (let i = 0; i < 190; i++) {
      const t = (i + R()) / 190, p = at(t), thick = 0.055 + 0.13 * Math.sin(PI * t);
      const ang = R() * TAU;
      p.y += Math.cos(ang) * thick;
      p.z += Math.sin(ang) * thick * 0.7;
      const dir = V((t < 0.5 ? 1 : -1) * (0.8 + R() * 0.4), (R() - 0.5) * 1.3, (R() - 0.2) * 0.8).normalize();
      const side = new THREE.Vector3().crossVectors(UP, dir).normalize(), up = new THREE.Vector3().crossVectors(dir, side);
      I.add(leaf, i % 3 ? M.gold : M.gilt, p, basis(side, up, dir).multiply(euler(0, 0, (R() - 0.5) * 2.4)), 0.2 + R() * 0.08);
      if (i % 9 === 0) I.add(smallBall, M.burnished, p.clone().add(V(0, 0, 0.08)), null, 0.035);
    }
  }
  for (const x of [...hooks.slice(0, 2), ...hooks.slice(4)]) {
    I.add(rosette, M.burnished, V(x, -1.6, az + 0.15), null, 0.2);
    for (const s of [-1, 1]) B.add(paint(tube([V(x, -1.66, az + 0.14), V(x + s * 0.12, -2.0, az + 0.18), V(x + s * 0.05, -2.3, az + 0.14), V(x + s * 0.2, -2.55, az + 0.1)], (u) => 0.035 * (1 - u * 0.6), 20, 6)), M.gold, {});
  }
  // a hanging shell, with bay and acanthus sweeping out to meet the swags
  I.add(crestShell, M.burnished, V(0, -1.6, az + 0.14), euler(0, 0, PI), 0.6);
  for (const x of [-1, 1]) {
    I.add(highLeaf, M.gold, V(x * 0.3, -1.64, az + 0.17), euler(0, 0, -x * 1.5), 0.62);
    I.add(wideLeaf, M.burnished, V(x * 0.24, -1.76, az + 0.14), euler(0, 0, -x * 2.15), 0.55);
    I.add(lowLeaf, M.gold, V(x * 0.22, -1.54, az + 0.15), euler(0, 0, -x * 0.95), 0.4);
  }
  I.add(rosette, M.gold, V(0, -1.6, az + 0.3), null, 0.19);
  for (let i = 0; i < 4; i++) I.add(ball, M.burnished, V(0, -2.2 - i * 0.09, az + 0.16), null, 0.05 - i * 0.008);

  // fluted legs on the dais, braced by a stretcher that carries an urn
  for (const x of [-8, 8]) for (const z of [-1.7, 4.45]) column(B, I, M, x, z, DAIS, -1.58, 0.37, { reed: true });
  for (const z of [-1.7, 4.45]) B.add(roundedBox(15.2, 0.26, 0.4, 0.07), M.white, { p: [0, DAIS + 0.42, z] });
  for (const x of [-8, 8]) B.add(roundedBox(0.4, 0.26, 5.6, 0.07), M.white, { p: [x, DAIS + 0.42, 1.4] });
  B.add(roundedBox(15.2, 0.05, 0.46, 0.02), M.trim, { p: [0, DAIS + 0.57, 4.45] });
  urn(B, I, M, 0, DAIS + 0.56, 4.45, 1.15);
}

// ---- keyboard ------------------------------------------------------------------------------------
const CAP_H = 0.15, DISH = 0.018, CAP_Y = KB.caseTop + 0.145;

function capGeometry(kw, kd) {
  const g = roundedBox(kw, CAP_H, kd, 0.036, 3, 8);
  const p = g.attributes.position;
  for (let i = 0; i < p.count; i++) {
    let x = p.getX(i), y = p.getY(i), z = p.getZ(i);
    const rise = Math.max(0, (y + CAP_H / 2) / CAP_H);
    x *= 1 - (0.04 / kw) * rise;
    z *= 1 - (0.048 / kd) * rise;
    if (y > CAP_H * 0.2) y -= DISH * Math.max(0, 1 - (x / (kw / 2 - 0.03)) ** 2) * ((y / (CAP_H / 2)) ** 3);
    p.setXYZ(i, x, y, z);
  }
  g.computeVertexNormals();
  return paint(g);
}

function keyboard(scene, B, I, M) {
  const w = KB.w + 0.18, d = KB.d + 0.18;
  B.add(roundedBox(w, KB.caseTop, d, 0.04), M.nero, { p: [KB.cx, KB.caseTop / 2, KB.cz], tile: 3 });
  const x0 = KB.cx - w / 2, x1 = KB.cx + w / 2, z0 = KB.cz - d / 2, z1 = KB.cz + d / 2;
  const edge = [[x0, z0], [x0, z1], [x1, z1], [x1, z0], [x0, z0]];
  B.add(sweep(edge, [[0.07, 0], [0.075, 0.035], [0.045, 0.055], [0.02, 0.06], [0, 0.07]], flatPlace(0)), M.trim, {});
  B.add(sweep(edge, [[0, KB.caseTop - 0.065], [0.035, KB.caseTop - 0.045], [0.05, KB.caseTop - 0.015], [0.03, KB.caseTop + 0.012], [-0.045, KB.caseTop + 0.014]], flatPlace(0)), M.trim, {});
  eggRow(I, M.gold, V(x0 + 0.04, 0.11, z1 + 0.004), V(x1 - 0.04, 0.11, z1 + 0.004), V(0, 0, 1), 0.105);
  for (const x of [x0 - 0.004, x1 + 0.004]) eggRow(I, M.gold, V(x, 0.11, z0 + 0.06), V(x, 0.11, z1 - 0.06), V(Math.sign(x - KB.cx), 0, 0), 0.105);
  for (const x of [x0, x1]) for (const z of [z0, z1]) {
    I.add(ball, M.burnished, V(x, KB.caseTop + 0.03, z), null, 0.065);
    B.add(turned([[0.085, 0], [0.09, 0.03], [0.06, 0.06], [0.075, 0.18], [0.095, 0.22], [0.001, 0.24]], 20), M.gold, { p: [x, 0, z] });
  }

  const shapes = new Map();
  const bezels = new Map();
  KEYS.forEach((k) => {
    const id = k.w.toFixed(3);
    if (!shapes.has(id)) {
      shapes.set(id, capGeometry(k.w - 0.012, k.d - 0.012));
      bezels.set(id, roundedBox(k.w + 0.03, 0.062, k.d + 0.03, 0.022));
    }
    const dark = k.units > 1 && k.label !== '';
    const stone = ['Esc', 'Enter'].includes(k.label) ? M.rosso : dark || k.label.length > 1 ? M.nero : M.white;
    B.add(bezels.get(id), M.gold, { p: [k.x, KB.caseTop + 0.04, k.z] });
    B.add(shapes.get(id), stone, { p: [k.x, CAP_Y, k.z], tile: stone === M.white ? 2.6 : 1.8 });
  });

  // legends: gold leaf laid into each dish, from one atlas
  const cols = 8, cw = 192, ch = 168;
  const atlas = canvasTexture(cols * cw, 8 * ch, (g) => {
    g.textAlign = 'center'; g.textBaseline = 'middle';
    const SUB = { 1: '!', 2: '@', 3: '#', 4: '$', 5: '%', 6: '^', 7: '&', 8: '*', 9: '(', 0: ')', '-': '_', '=': '+', '[': '{', ']': '}', '\\': '|', ';': ':', "'": '"', ',': '<', '.': '>', '/': '?' };
    KEYS.forEach((k, i) => {
      const x = (i % cols) * cw + cw / 2, y = Math.floor(i / cols) * ch + ch / 2;
      const light = k.label.length > 1 || k.units > 1 || k.label === 'Esc';
      const font = (px) => `bold ${px}px Georgia, "Times New Roman", serif`;
      const write = (t, tx, ty, px) => {
        g.font = font(px);
        g.lineWidth = 3.5; g.strokeStyle = light ? '#3a2604' : '#5c3c08'; g.strokeText(t, tx, ty);
        g.fillStyle = light ? '#ffd277' : '#c9952c'; g.fillText(t, tx, ty);
      };
      if (SUB[k.label]) { write(SUB[k.label], x - 26, y - 34, 48); write(k.label, x - 26, y + 34, 66); }
      else write(k.label, x, y, k.label.length > 1 ? 46 : 84);
    });
  });
  const pos = [], uv = [], idx = [];
  const STEPS = 6, hw = 0.15, hd = 0.132;
  KEYS.forEach((k, i) => {
    const n = pos.length / 3, cu = (i % cols) / cols, cv = 1 - Math.floor(i / cols) / 8, half = (k.w - 0.012) / 2 - 0.03;
    for (let s = 0; s <= STEPS; s++) {
      const x = -hw + (2 * hw * s) / STEPS;
      const y = CAP_Y + CAP_H / 2 - DISH * Math.max(0, 1 - (x / half) ** 2) + 0.0026;
      pos.push(k.x + x, y, k.z - hd, k.x + x, y, k.z + hd);
      uv.push(cu + s / STEPS / cols, cv, cu + s / STEPS / cols, cv - 1 / 8);
    }
    for (let s = 0; s < STEPS; s++) { const a = n + s * 2; idx.push(a, a + 1, a + 2, a + 2, a + 1, a + 3); }
  });
  const legends = new THREE.BufferGeometry();
  legends.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  legends.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  legends.setIndex(idx);
  legends.computeVertexNormals();
  mesh(scene, legends, new THREE.MeshStandardMaterial({ map: atlas, metalness: 0.9, roughness: 0.24, transparent: true, depthWrite: false }), { cast: false });

  // gold scrollwork let into the space bar
  const bar = KEYS.find((k) => k.label === '');
  const half = (bar.w - 0.012) / 2 - 0.03;
  const top = (x) => CAP_Y + CAP_H / 2 - DISH * Math.max(0, 1 - ((x - bar.x) / half) ** 2) + 0.003;
  const wire = (pts, wd) => B.add(ribbon(pts, wd, top), M.burnished, { cast: false });
  for (const s of [-1, 1]) {
    wire(line([bar.x, bar.z], [bar.x + s * (half - 0.12), bar.z], 20), (t) => 0.018 - 0.01 * t);
    for (let i = 0; i < 4; i++) {
      const side = i % 2 ? -1 : 1;
      wire(spiral(bar.x + s * (0.22 + i * 0.24), bar.z + side * 0.048, 0.062, -side * PI / 2, side * s, 1.35, 30), (t) => 0.014 - 0.008 * t);
    }
  }
  I.add(rosette, M.burnished, V(bar.x, top(bar.x) - 0.006, bar.z), euler(-PI / 2, 0, 0), 0.075);
}

// ---- the scarab -------------------------------------------------------------------------------------
function scarab(B, I, M) {
  const x = MOUSE.x, z = MOUSE.z + 0.35;
  B.add(roundedBox(1.42, 0.09, 1.94, 0.025), M.rosso, { p: [x, 0.045, z], tile: 2 });
  const edge = [[x - 0.71, z - 0.97], [x - 0.71, z + 0.97], [x + 0.71, z + 0.97], [x + 0.71, z - 0.97], [x - 0.71, z - 0.97]];
  B.add(sweep(edge, [[0.045, 0], [0.05, 0.035], [0.02, 0.07], [0.015, 0.095], [-0.05, 0.1]], flatPlace(0)), M.burnished, {});
  const y = 0.12;
  // wing cases: a domed shell split down the middle and ribbed along its length
  const dome = (cx, cz, rx, ry, rz, ribs, nose) => surface(72, 40, (u, v) => {
    const th = u * TAU, ph = v * PI * 0.5;
    const c = Math.cos(ph), s = Math.sin(ph);
    const px = Math.sin(th) * c, pz = Math.cos(th) * c;
    const seam = Math.exp(-((px / 0.035) ** 2)) * (nose ? 0 : 1);
    const rib = ribs ? Math.pow(Math.abs(Math.cos(px * ribs)), 0.35) : 1;
    const k = (1 - 0.09 * seam) * (ribs ? 0.955 + 0.045 * rib : 1);
    return [cx + px * rx * (1 - 0.12 * Math.max(0, pz)), y + s * ry * k, cz + pz * rz, (1 - 0.55 * seam) * (ribs ? 0.66 + 0.34 * rib : 1)];
  });
  B.add(dome(x, z + 0.17, 0.4, 0.27, 0.46, 17, false), M.gold, {});
  B.add(dome(x, z - 0.3, 0.37, 0.22, 0.2, 0, false), M.burnished, {});
  B.add(dome(x, z - 0.51, 0.21, 0.13, 0.17, 0, true), M.gold, {});
  for (let i = 0; i < 6; i++) {
    const a = (i / 5 - 0.5) * 1.7;
    B.add(paint(new THREE.ConeGeometry(0.036, 0.13, 6)), M.burnished, { p: [x + Math.sin(a) * 0.2, y + 0.035, z - 0.51 - Math.cos(a) * 0.17], r: [-PI / 2, 0, -a * 0.7] });
  }
  for (const s of [-1, 1]) {
    I.add(ball, M.lapis, V(x + s * 0.13, y + 0.1, z - 0.6), null, 0.045);
    for (const [z0, z1, z2] of [[-0.32, -0.55, -0.78], [0.02, 0.06, -0.04], [0.28, 0.56, 0.82]]) {
      const pts = [V(x + s * 0.3, y + 0.02, z + z0), V(x + s * 0.54, y + 0.09, z + z1), V(x + s * 0.57, y - 0.01, (z + z1 + z + z2) / 2), V(x + s * 0.5, y - 0.025, z + z2)];
      B.add(paint(tube(pts, (u) => 0.042 - 0.028 * u, 28, 8)), M.gold, {});
      for (let i = 1; i < 5; i++) I.add(smallBall, M.burnished, pts[1].clone().lerp(pts[2], i / 5).add(V(s * 0.025, 0.025, 0)), null, 0.015);
    }
    // lapis let into the wing cases
    for (let i = 0; i < 5; i++) I.add(ball, M.lapis, V(x + s * (0.19 - 0.012 * i), y + 0.238 - 0.016 * Math.abs(i - 1.6) - 0.006 * i, z - 0.02 + i * 0.11), null, [0.036, 0.022, 0.048]);
  }
  I.add(ball, M.lapis, V(x, y + 0.215, z - 0.3), null, [0.1, 0.05, 0.085]);
  B.add(paint(new THREE.TorusGeometry(0.1, 0.017, 8, 40)), M.burnished, { p: [x, y + 0.22, z - 0.3], r: [PI / 2, 0, 0], s: [1.05, 0.9, 1] });
}

// ---- the monitor ---------------------------------------------------------------------------------------
function monitor(scene, B, I, M) {
  const hw = SCREEN.w / 2, hh = SCREEN.h / 2, cy = SCREEN.cy;
  const path = [
    ...line([-hw, cy + hh], [hw, cy + hh], 40),
    ...line([hw, cy + hh], [hw, cy - hh], 4).slice(1),
    ...line([hw, cy - hh], [-hw, cy - hh], 40).slice(1),
    ...line([-hw, cy - hh], [-hw, cy + hh], 4).slice(1, -1),
  ];
  const place = (a, b, h) => [a, b, screenZ(a) + h];
  const put = (prof, mat, tile) => B.add(sweep(path, prof, place, { closed: true }), mat, tile ? { tile } : {});
  put([[0.004, -0.12], [0.004, 0.12], [0.03, 0.165], [0.065, 0.17], [0.095, 0.13]], M.burnished);
  put([[0.095, 0.13], [0.11, 0.07], [0.15, 0.065], [0.2, 0.1], [0.215, 0.14]], M.nero, 3);
  put([[0.215, 0.14], [0.22, 0.2], [0.27, 0.255], [0.34, 0.265], [0.39, 0.21], [0.4, 0.15]], M.gold);
  put([[0.4, 0.15], [0.57, 0.15]], M.rosso, 3);
  put([[0.57, 0.15], [0.585, 0.23], [0.63, 0.285], [0.7, 0.3], [0.77, 0.26], [0.81, 0.17], [0.815, -0.2], [0.5, -0.22]], M.gold);

  // walk the four sides at a given distance out from the glass
  const sides = [
    { a: [-hw, cy + hh], b: [hw, cy + hh], n: [0, 1] },
    { a: [hw, cy + hh], b: [hw, cy - hh], n: [1, 0] },
    { a: [hw, cy - hh], b: [-hw, cy - hh], n: [0, -1] },
    { a: [-hw, cy - hh], b: [-hw, cy + hh], n: [-1, 0] },
  ];
  const along = (out, z, spacing, f) => {
    for (const side of sides) {
      const t = V(side.b[0] - side.a[0], side.b[1] - side.a[1], 0);
      const len = t.length() + 2 * out;
      t.normalize();
      const n = Math.max(1, Math.round(len / spacing));
      for (let i = 0; i < n; i++) {
        const s = ((i + 0.5) / n) * len - out;
        const x = side.a[0] + t.x * s + side.n[0] * out, y = side.a[1] + t.y * s + side.n[1] * out;
        const dz = screenZ(x + 0.05) - screenZ(x - 0.05);
        const dir = V(t.x, t.y, (dz / 0.1) * t.x).normalize();
        f(V(x, y, screenZ(x) + z), dir, V(side.n[0], side.n[1], 0), i, len / n);
      }
    }
  };
  along(0.058, 0.178, 0.068, (p) => I.add(ball, M.pearl, p, null, 0.026, null, false));
  for (const side of sides) {
    const out = 0.3, k = side.n[1] ? 16 : 9;
    for (let i = 0; i < k; i++) {
      const at = (t) => {
        const x = side.a[0] + (side.b[0] - side.a[0]) * t + side.n[0] * out, y = side.a[1] + (side.b[1] - side.a[1]) * t + side.n[1] * out;
        return V(x, y, screenZ(x) + 0.255);
      };
      eggRow(I, M.gold, at(i / k), at((i + 1) / k), V(0, 0, 1), 0.125);
    }
  }
  // a running garland on the red ground
  const front = V(0, 0, 1);
  along(0.485, 0.17, 0.15, (p, dir, n, i) => {
    for (const s of [-1, 1]) {
      const d = dir.clone().multiplyScalar(0.8).addScaledVector(n, s * 0.6).normalize();
      const right = new THREE.Vector3().crossVectors(front, d).normalize();
      I.add(leaf, M.gold, p.clone().addScaledVector(n, s * 0.012), basis(right, new THREE.Vector3().crossVectors(d, right), d), 0.16, null, false);
    }
    if (i % 3 === 0) I.add(smallBall, M.burnished, p.clone().add(V(0, 0, 0.012)), null, 0.026, null, false);
  });
  // the outer torus is bound with bay leaves and crossed ribbons
  along(0.69, 0.3, 0.1, (p, dir, n, i) => {
    for (const s of [-1, 0, 1]) {
      const right = new THREE.Vector3().crossVectors(front, dir).normalize();
      const q = basis(right, front, dir).multiply(euler(0, s * 0.42, 0));
      I.add(leaf, s ? M.gold : M.burnished, p.clone().addScaledVector(n, s * 0.055).add(V(0, 0, s ? -0.035 : -0.006)), q, 0.19, null, false);
    }
  });
  along(0.69, 0.18, 1.5, (p, dir) => {
    const q = new THREE.Quaternion().setFromUnitVectors(V(0, 0, 1), dir);
    B.add(paint(new THREE.TorusGeometry(0.15, 0.022, 8, 28)), M.burnished, { p, q });
  });
  // corners
  for (const sx of [-1, 1]) {
    for (const sy of [-1, 1]) {
      const x = sx * (hw + 0.44), y = cy + sy * (hh + 0.44), z = screenZ(x) + 0.28;
      const a = Math.atan2(sy, sx) - PI / 2;
      for (const [turn, s] of [[0, 0.62], [-0.95, 0.46], [0.95, 0.46], [PI, 0.3]]) {
        const at = a + turn;
        I.add(wideLeaf, turn === 0 ? M.burnished : M.gold, V(x - Math.sin(at) * 0.06, y + Math.cos(at) * 0.06, z - 0.01), euler(0.12, 0, at, 'ZXY'), s);
      }
      I.add(rosette, M.burnished, V(x, y, z + 0.07), null, 0.19);
      I.add(ball, M.ruby, V(x, y, z + 0.14), null, 0.062);
    }
  }
  // the crest: a shell between running scrolls
  const top = cy + hh + 0.8;
  I.add(crestShell, M.burnished, V(0, top + 0.02, 0.17), euler(-0.05, 0, 0), 0.74);
  I.add(rosette, M.gold, V(0, top + 0.07, 0.42), null, 0.2);
  I.add(ball, M.lapis, V(0, top + 0.07, 0.53), null, 0.08);
  for (const s of [-1, 1]) {
    B.add(paint(volute(0.36, 0.062, 1.8, s, s > 0 ? PI : 0)), M.gold, { p: [s * 1.05, top + 0.27, 0.12] });
    B.add(paint(volute(0.22, 0.042, 1.6, -s, s > 0 ? PI : 0)), M.gold, { p: [s * 1.64, top + 0.1, 0.12] });
    B.add(paint(tube([V(s * 0.45, top + 0.02, 0.2), V(s * 0.72, top - 0.05, 0.24), V(s * 1.15, top - 0.08, 0.2), V(s * 1.62, top - 0.11, 0.16), V(s * 2.3, top - 0.01, 0.1)], (u) => 0.062 - 0.045 * u, 40, 8)), M.gold, {});
    for (let i = 0; i < 4; i++) I.add(highLeaf, M.gold, V(s * (0.52 + i * 0.4), top - 0.04, 0.17), euler(0, 0, -s * (0.55 + i * 0.28)), 0.5 - i * 0.07);
  }
  // side consoles: great scrolls that carry the frame down to the table
  for (const s of [-1, 1]) {
    B.add(paint(volute(0.55, 0.095, 2.0, s, s > 0 ? PI : 0)), M.gold, { p: [s * 4.98, 1.02, 0.02] });
    B.add(paint(tube([V(s * 4.43, 1.02, 0.02), V(s * 4.55, 1.75, 0.02), V(s * 5.02, 2.45, 0.0), V(s * 4.9, 3.15, -0.02), V(s * 4.7, 3.4, -0.04)], (u) => 0.095 - 0.055 * u, 44, 10)), M.gold, {});
    for (let i = 0; i < 4; i++) I.add(highLeaf, M.burnished, V(s * (4.66 + 0.14 * Math.sin(i * 1.1)), 1.65 + i * 0.4, 0.06), euler(0, 0, -s * (0.42 + 0.1 * i)), 0.52 - i * 0.06);
    I.add(rosette, M.burnished, V(s * 4.98, 1.02, 0.12), null, 0.16);
    I.add(rosette, M.burnished, V(s * (hw + 0.46), cy, screenZ(hw) + 0.31), null, 0.2);
  }

  const backing = roundedBox(SCREEN.w + 1.5, SCREEN.h + 1.5, 0.16, 0.05, 2, 40);
  backing.translate(0, cy, -0.31);
  B.add(paint(bend(backing)), M.nero, {});

  // the stand: a turned and fluted gilt foot on a stepped plinth
  B.add(turned([[0.62, 0.24], [0.62, 0.3], [0.46, 0.36], [0.28, 0.44], [0.24, 0.54], [0.34, 0.62], [0.3, 0.8], [0.24, 1.02], [0.42, 1.14], [0.001, 1.16]], 64, { radial: (t, r, y) => r * (1 + (y > 0.6 && y < 1.1 ? 0.09 * (Math.abs(Math.sin(t * 8)) - 0.5) : 0)) }), M.gold, { p: [0, 0, -0.62] });
  B.add(roundedBox(3.3, 0.14, 1.7, 0.04), M.nero, { p: [0, 0.07, -0.62] });
  B.add(roundedBox(2.7, 0.12, 1.36, 0.05), M.rosso, { p: [0, 0.2, -0.62], tile: 2 });
  // the step the foot stands on: egg-and-dart across its face, beads on its lip, rosettes at the corners
  eggRow(I, M.gold, V(-1.24, 0.2, 0.062), V(1.24, 0.2, 0.062), V(0, 0, 1), 0.1);
  beadRow(I, M.gold, V(-1.32, 0.262, 0.045), V(1.32, 0.262, 0.045), 0.05);
  for (const s of [-1, 1]) {
    beadRow(I, M.gold, V(s * 1.335, 0.262, -1.24), V(s * 1.335, 0.262, 0.0), 0.05);
    I.add(rosette, M.burnished, V(s * 1.5, 0.15, 0.02), euler(-PI / 2, 0, 0), 0.12);
  }
  const e = [[-1.65, -1.47], [-1.65, 0.23], [1.65, 0.23], [1.65, -1.47]];
  B.add(sweep(e, [[0.04, 0], [0.045, 0.05], [0.01, 0.09]], flatPlace(0)), M.trim, {});
  for (const s of [-1, 1]) {
    I.add(capVolute, M.gold, V(s * 0.9, 0.55, -0.2), euler(0, s < 0 ? PI : 0, 0), 1.0);
    I.add(wideLeaf, M.gold, V(s * 0.32, 0.27, -0.22), euler(0, 0, -s * 1.35), 0.72);
  }
  for (let i = -2; i <= 2; i++) I.add(lowLeaf, M.burnished, V(i * 0.17, 0.26, -0.12), euler(0, i * 0.2, -i * 0.22), 0.42);
}

export function buildDesk(scene, B, I, M) {
  table(B, I, M);
  keyboard(scene, B, I, M);
  scarab(B, I, M);
  monitor(scene, B, I, M);
}
