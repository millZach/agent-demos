// The temple around the desk: a pierced wall, the apse behind the monitor, paired Corinthian
// columns, entablature, coffered cove, inlaid pavement, dais, balustrade and drapery.
import * as THREE from 'three';
import { V, rng, roundedBox, tube, canvasTexture, instanced } from '../common.js';
import { PI, TAU, UP, clamp, smooth, xf, basis, euler, paint, merge, surface, turned, sweep, arc, line, carve, frond, curlStem, flower, stem, stamp } from './util.js';
import {
  ball, smallBall, block, acanthus, laurelLeaf, eggRow, beadRow, dentilRow, rosette, rosetteFar, scallop, volute,
  column, urn, candle, baluster, lowLeaf, highLeaf, innerVolute,
} from './ornament.js';

export const FLOOR = -8;
export const WALL = -10.6; // front face of the back wall
export const COLZ = -9.2;
const ENT = 10.8; // underside of the entablature
const PED = -4.4; // top of the pedestals
const SPRING = 3.3, APSE = 6.2;
const COLS = [-26, -19.4, -17.2, -11.2, -8.9, 8.9, 11.2, 17.2, 19.4, 26];
const NICHES = [-14.2, 14.2];
const WINDOWS = [-22.7, 22.7];

const wallPlace = (z) => (a, b, h) => [a, b, z + h];
const flatPlace = (y) => (a, b, h) => [a, y + h, b];

const leafLaurel = laurelLeaf();
const wideLeaf = acanthus({ h: 1, w: 1.15, curl: 0.7 });
const shell = scallop(13, 1.5, 0.3);

// a moulded rectangular frame on the wall, and optionally the stone set inside it
function panel(B, M, x, y, w, h, z, { stone = null, frame = M.gold, k = 1 } = {}) {
  if (stone) B.add(roundedBox(w, h, 0.08, 0.01), stone, { p: [x, y, z] });
  const path = [[-w / 2, h / 2], [w / 2, h / 2], [w / 2, -h / 2], [-w / 2, -h / 2]];
  const prof = [[-0.17, 0], [-0.16, 0.06], [-0.1, 0.08], [-0.07, 0.07], [-0.05, 0.13], [0, 0.15], [0.05, 0.13], [0.07, 0.08], [0.11, 0.09], [0.13, 0]].map(([a, b]) => [a * k, b * k]);
  B.add(sweep(path, prof, (a, b, d) => [x + a, y + b, z + d], { closed: true }), frame, {});
}

// an arched opening's outline, from the sill on the left, over the head, to the sill on the right
const archPath = (cx, r, y0, spring, n = 40) => [
  [cx - r, y0], [cx - r, (y0 + spring) / 2],
  ...arc(cx, spring, r, PI, 0, n),
  [cx + r, (y0 + spring) / 2], [cx + r, y0],
];

const ARCHIVOLT = [[-0.02, -0.5], [-0.02, 0.1], [0.07, 0.12], [0.09, 0.2], [0.22, 0.22], [0.24, 0.15], [0.44, 0.15], [0.47, 0.25], [0.6, 0.29], [0.66, 0.23], [0.78, 0.2], [0.82, 0]];

// ---- carved panels ----------------------------------------------------------------------------
const friezeUnit = () => carve(2.4, 0.66, (g, w, h) => {
  const f = (u) => [u * w, h / 2 + Math.sin(u * TAU) * h * 0.2];
  stem(g, f, 0.045, 0.045, 0.7);
  curlStem(g, w * 0.25, h * 0.36, h * 0.27, PI * 0.55, -1, 1, 1.35, 0.14);
  curlStem(g, w * 0.75, h * 0.64, h * 0.27, -PI * 0.45, -1, 1, 1.35, 0.14);
  for (const [u, a] of [[0.02, -0.9], [0.14, 1.0], [0.4, 0.8], [0.52, 0.95], [0.64, -1.0], [0.9, -0.8], [0.5, -0.55]]) {
    const [x, y] = f(u);
    frond(g, x, y, a, h * 0.4, h * 0.22, 0.9, a > 0 ? -0.9 : 0.9);
  }
}, { depth: 0.11, res: 52, soft: 1 });

// a candelabrum of vases and scrolls, drawn as one half and mirrored
const grotesque = (variant) => carve(3.5, 4.1, (g, w, h) => {
  const cx = w / 2;
  const half = () => {
    const f = (u) => [cx, h * (0.96 - 0.9 * u)];
    stem(g, f, 0.09, 0.04, 0.75);
    for (const [y, r, a, d] of variant ? [[0.76, 0.5, 2.4, -1], [0.45, 0.4, 0.8, 1], [0.2, 0.28, 2.6, -1]] : [[0.72, 0.56, 0.9, 1], [0.37, 0.46, 2.3, -1], [0.14, 0.24, 1.0, 1]]) {
      const x = cx + r * 1.55, py = h * y;
      stem(g, (u) => [cx + (x + r * 0.2 - cx) * u, py + r * 0.9 * (1 - u) * (1 - u) + Math.sin(u * PI) * 0.14], 0.07, 0.05, 0.7);
      curlStem(g, x, py, r, a, d, 1, 1.5, 0.15);
      frond(g, cx + 0.05, py + r * 0.7, -0.5, r * 1.1, r * 0.55, 0.85, -1.2);
      frond(g, cx + 0.05, py - r * 0.1, -1.1, r * 0.9, r * 0.45, 0.8, 1.1);
    }
    // the vase at the foot and the bulbs up the stem
    for (const [y, rx, ry] of [[0.9, 0.34, 0.12], [0.84, 0.2, 0.2], [0.57, 0.17, 0.09], [0.28, 0.13, 0.08]]) {
      for (let i = 0; i <= 8; i++) stamp(g, cx + (rx * i) / 8, h * y, ry, 0.85);
    }
    frond(g, cx, h * 0.86, -0.35, 0.9, 0.4, 0.9, -0.8);
    frond(g, cx, h * 0.945, 0.15, 1.35, 0.36, 0.8, -0.5);
    for (let i = 0; i < 5; i++) frond(g, cx, h * 0.095, -PI / 2 + i * 0.42, 0.42 - i * 0.04, 0.2, 0.95 - i * 0.05, i * 0.25);
  };
  half();
  g.save(); g.translate(w, 0); g.scale(-1, 1); half(); g.restore();
  if (variant) {
    for (let i = 0; i < 22; i++) { const a = (i / 22) * TAU; frond(g, cx + Math.cos(a) * 0.46, h * 0.6 + Math.sin(a) * 0.46, a + 1.3, 0.28, 0.14, 0.9, 0.4); }
    flower(g, cx, h * 0.6, 0.4, 1, 9);
  } else {
    flower(g, cx, h * 0.54, 0.42, 1, 8);
    flower(g, cx, h * 0.54, 0.22, 1, 6);
  }
}, { depth: 0.15, res: 36, soft: 1 });

// scrollwork filling the corner between the great arch and the entablature
const spandrel = () => carve(5.4, 5.2, (g, w, h) => {
  const x0 = 2.9, top = ENT - 0.12; // panel spans world x 2.9..8.3, y (top - h)..top
  const toLocal = (x, y) => [x - x0, top - y];
  g.beginPath();
  g.rect(0, 0, w, h);
  const [ox, oy] = toLocal(0, SPRING);
  g.arc(ox, oy, APSE + 0.95, 0, TAU, true);
  g.clip('evenodd');
  const place = (x, y, r, a, d) => curlStem(g, ...toLocal(x, y), r, a, d, 1, 1.5, 0.15);
  stem(g, (u) => toLocal(3.0 + 5.0 * u, 10.45 - 0.2 * Math.sin(u * PI) - 2.9 * u * u * u), 0.08, 0.1, 0.75);
  place(6.85, 9.35, 0.78, 0.3, 1);
  place(5.35, 10.0, 0.44, 2.6, -1);
  place(7.55, 7.85, 0.46, 1.7, -1);
  for (const [x, y, a, l, c] of [[4.4, 10.3, 2.9, 0.9, 0.8], [6.0, 10.2, 1.2, 0.7, -1], [7.6, 10.2, -0.4, 0.8, 1], [7.9, 8.9, 0.9, 0.9, 0.7], [6.0, 9.0, 2.5, 0.9, -0.9], [8.0, 7.2, 1.9, 1.0, 0.6], [4.0, 10.45, 2.7, 0.8, 0.5]]) {
    frond(g, ...toLocal(x, y), a, l, l * 0.44, 0.92, c);
  }
}, { depth: 0.16, res: 30, soft: 1 });

// ---- the wall ----------------------------------------------------------------------------------
function wall(B, M) {
  const s = new THREE.Shape([[-42, -9.2], [42, -9.2], [42, ENT + 0.3], [-42, ENT + 0.3]].map(([x, y]) => new THREE.Vector2(x, y)));
  const hole = (cx, r, y0, spring) => {
    const h = new THREE.Path();
    h.moveTo(cx - r, y0);
    h.lineTo(cx - r, spring);
    h.absarc(cx, spring, r, PI, 0, true);
    h.lineTo(cx + r, y0);
    h.closePath();
    s.holes.push(h);
  };
  hole(0, APSE, -8.8, SPRING);
  for (const x of NICHES) hole(x, 1.5, -2.4, 3.2);
  for (const x of WINDOWS) hole(x, 1.75, -1.4, 5.0);
  const g = new THREE.ExtrudeGeometry(s, { depth: 0.5, bevelEnabled: false, curveSegments: 48 });
  B.add(paint(g), M.matte, { p: [0, 0, WALL - 0.5], tile: 11 });
}

// ---- apse ----------------------------------------------------------------------------------------
const back = WALL - 0.4, DEEP = 2.7;

function apse(B, I, M) {
  const R = APSE + 0.03;
  // curved wall of the recess, cut into pilasters and stone panels
  const bands = [[-0.5, -0.42, M.matte], [-0.42, -0.3, M.nero], [-0.3, -0.25, M.matte], [-0.25, -0.13, M.rosso], [-0.13, -0.08, M.matte], [-0.08, 0.08, M.verde], [0.08, 0.13, M.matte], [0.13, 0.25, M.rosso], [0.25, 0.3, M.matte], [0.3, 0.42, M.nero], [0.42, 0.5, M.matte]];
  for (const [a, b, stone] of bands) {
    const proud = stone === M.matte ? 0.07 : 0;
    const g = surface(12, 1, (u, v) => {
      const phi = (a + (b - a) * u) * PI;
      return [(R - proud) * Math.sin(phi), -8.6 + (SPRING + 8.6) * v, back - (DEEP - proud) * Math.cos(phi)];
    });
    B.add(g, stone, {});
    for (const e of [a, b]) {
      if (stone !== M.matte) {
        const phi = e * PI, x = (R - 0.08) * Math.sin(phi), z = back - (DEEP - 0.08) * Math.cos(phi);
        B.add(roundedBox(0.07, SPRING + 8.6, 0.07, 0.02), M.gold, { p: [x, (SPRING - 8.6) / 2, z], r: [0, -phi, 0] });
      }
    }
  }
  // the springing cornice runs round the recess
  const ring = arc(0, 0, 1, PI, TAU, 60).map(([c, s]) => [c * R, back + s * DEEP]);
  const prof = [[0, -0.42], [0.09, -0.38], [0.11, -0.2], [0.2, -0.14], [0.34, -0.02], [0.36, 0.1], [0.27, 0.14], [0, 0.16]];
  B.add(sweep(ring, prof, flatPlace(SPRING)), M.white, {});
  B.add(sweep(ring, [[0.35, -0.04], [0.4, 0.02], [0.38, 0.11], [0.33, 0.12]], flatPlace(SPRING)), M.gold, {});
  for (let i = 0; i < 46; i++) {
    const phi = PI + ((i + 0.5) / 46) * PI, c = Math.cos(phi), s = Math.sin(phi);
    I.add(block, M.white, V(c * (R - 0.17), SPRING - 0.27, back + s * (DEEP - 0.17)), euler(0, -phi - PI / 2, 0), [0.17, 0.2, 0.2]);
  }
  // the conch: a great scallop whose flutes spring from the back of the vault
  const N = 15;
  const conch = surface(N * 12, 30, (u, v) => {
    const l = u * PI, t = 0.001 + (v * PI) / 2;
    const flute = Math.pow(Math.abs(Math.sin(l * N)), 0.55) * Math.pow(Math.sin(t), 0.6);
    const k = 1 + 0.052 * (1 - Math.pow(Math.sin(t), 14)) * (1 - flute) - 0.004;
    return [R * k * Math.sin(t) * Math.cos(l), SPRING + R * k * Math.sin(t) * Math.sin(l), back - DEEP * k * Math.cos(t), 0.62 + 0.38 * Math.sqrt(flute) + 0.38 * (1 - Math.sin(t))];
  }, { flip: true });
  B.add(conch, M.white, { tile: 9 });
  for (let i = 0; i <= N; i++) {
    const l = (i / N) * PI;
    const pts = Array.from({ length: 22 }, (_, j) => {
      const t = 0.12 + (j / 21) * (PI / 2 - 0.15);
      const k = 1 + 0.052 * (1 - Math.pow(Math.sin(t), 14)) - 0.012;
      return V(R * k * Math.sin(t) * Math.cos(l), SPRING + R * k * Math.sin(t) * Math.sin(l), back - DEEP * k * Math.cos(t));
    });
    B.add(paint(tube(pts, (u) => 0.025 + 0.045 * u, 44, 8)), M.gold, {});
  }
  I.add(shell, M.burnished, V(0, SPRING + 0.1, back - DEEP + 0.45), null, 1.15);
}

// gilt rays and a medallion in the apse, rising behind the monitor like a monstrance
function gloria(B, I, M) {
  const c = V(0, 6.5, WALL - 0.62);
  const ray = (len, wide) => {
    const s = new THREE.Shape([[-wide * 0.45, 0], [-wide, len * 0.82], [0, len], [wide, len * 0.82], [wide * 0.45, 0]].map(([x, y]) => new THREE.Vector2(x, y)));
    return paint(new THREE.ExtrudeGeometry(s, { depth: 0.02, bevelEnabled: true, bevelThickness: 0.05, bevelSize: wide * 0.5, bevelOffset: -wide * 0.5, bevelSegments: 1 }));
  };
  const rays = [ray(3.3, 0.14), ray(2.3, 0.1), ray(2.8, 0.085), ray(1.9, 0.07)];
  for (let i = 0; i < 64; i++) {
    const a = (i / 64) * TAU, kind = i % 8 === 0 ? 0 : i % 4 === 0 ? 2 : i % 2 === 0 ? 1 : 3;
    I.add(rays[kind], kind % 2 ? M.gold : M.burnished, V(c.x + Math.cos(a) * 1.05, c.y + Math.sin(a) * 1.05, c.z + (kind % 2) * 0.05), euler(0, 0, a - PI / 2), 1);
  }
  for (const [r, th, z, m] of [[1.15, 0.09, 0.12, M.burnished], [1.0, 0.035, 0.18, M.gold], [0.7, 0.045, 0.17, M.gold]]) {
    B.add(paint(new THREE.TorusGeometry(r, th, 12, 80)), m, { p: [c.x, c.y, c.z + z] });
  }
  B.add(paint(new THREE.CylinderGeometry(1.02, 1.02, 0.1, 64).rotateX(PI / 2)), M.nero, { p: [c.x, c.y, c.z + 0.08] });
  I.add(rosette, M.burnished, V(c.x, c.y, c.z + 0.14), null, 0.5);
  for (let i = 0; i < 24; i++) { const a = (i / 24) * TAU; I.add(ball, M.pearl, V(c.x + Math.cos(a) * 0.85, c.y + Math.sin(a) * 0.85, c.z + 0.17), null, 0.06); }
}

function greatArch(B, I, M) {
  const path = archPath(0, APSE, FLOOR, SPRING, 72);
  const z = WALL;
  B.add(sweep(path, ARCHIVOLT.map(([a, b]) => [a * 1.32, b]), wallPlace(z)), M.white, {});
  B.add(sweep(path, [[0.08, 0.17], [0.11, 0.28], [0.2, 0.29], [0.24, 0.2]], wallPlace(z)), M.gold, {});
  B.add(sweep(path, [[0.84, 0.2], [0.87, 0.33], [0.93, 0.34], [0.98, 0.25]], wallPlace(z)), M.gold, {});
  B.add(sweep(path, [[1.05, 0.02], [1.08, 0.18], [1.16, 0.18], [1.18, 0.02]], wallPlace(z)), M.burnished, {});
  // egg-and-dart round the head and beads down the jambs
  const at = (a, r, dz) => V(Math.cos(a) * r, SPRING + Math.sin(a) * r, z + dz);
  const n = 54;
  for (let i = 0; i < n; i++) {
    const a = PI - (i / n) * PI, b = PI - ((i + 1) / n) * PI;
    eggRow(I, M.gold, at(a, APSE + 0.42, 0.17), at(b, APSE + 0.42, 0.17), V(0, 0, 1), 0.4);
  }
  for (const s of [-1, 1]) eggRow(I, M.gold, V(s * (APSE + 0.42), FLOOR + 3.7, z + 0.17), V(s * (APSE + 0.42), SPRING - 0.5, z + 0.17), V(0, 0, 1), 0.4);
  // impost capitals where the arch springs
  for (const s of [-1, 1]) {
    const x = s * (APSE + 0.55);
    B.add(roundedBox(1.55, 0.26, 0.7, 0.05), M.white, { p: [x, SPRING + 0.06, z + 0.3] });
    B.add(roundedBox(1.62, 0.07, 0.76, 0.02), M.burnished, { p: [x, SPRING + 0.22, z + 0.3] });
    for (const dx of [-0.46, 0, 0.46]) I.add(lowLeaf, M.gold, V(x + dx, SPRING - 0.72, z + 0.36), euler(0.05, 0, 0), 0.66);
    beadRow(I, M.gold, V(x - 0.74, SPRING - 0.76, z + 0.4), V(x + 0.74, SPRING - 0.76, z + 0.4), 0.17);
  }
  // keystone: a shell between two scrolls, with leaves falling from it
  const ky = SPRING + APSE + 0.45;
  I.add(shell, M.burnished, V(0, ky - 0.1, z + 0.5), euler(0.08, 0, 0), [0.95, 0.9, 1]);
  for (const s of [-1, 1]) {
    I.add(innerVolute, M.gold, V(s * 0.85, ky - 0.08, z + 0.62), euler(0, s < 0 ? PI : 0, 0), 2.1);
    I.add(wideLeaf, M.gold, V(s * 0.28, ky - 0.2, z + 0.52), euler(0, 0, s * -2.1), 0.85);
  }
  I.add(highLeaf, M.burnished, V(0, ky + 0.05, z + 0.58), euler(PI, 0, 0), 0.8);
  I.add(rosette, M.gold, V(0, ky - 0.05, z + 0.82), null, 0.24);

  const sp = spandrel();
  const spy = ENT - 0.12 - 2.6;
  B.add(sp, M.gold, { p: [2.9 + 2.7, spy, WALL + 0.02], uv: 'keep', tile: 3 });
  B.add(sp, M.gold, { m: new THREE.Matrix4().makeScale(-1, 1, 1).premultiply(new THREE.Matrix4().makeTranslation(-(2.9 + 2.7), spy, WALL + 0.02)), uv: 'keep', tile: 3 });
}

// ---- niches, windows, relief panels --------------------------------------------------------------
function niche(B, I, M, x) {
  const r = 1.52, y0 = -2.4, spring = 3.2, z = WALL - 0.45;
  const g = surface(30, 1, (u, v) => { const p = (u - 0.5) * PI; return [x + r * Math.sin(p), y0 + (spring - y0) * v, z - 1.15 * Math.cos(p), 0.8 + 0.2 * Math.abs(Math.sin(p))]; });
  B.add(g, M.verde, { tile: 4 });
  const conch = surface(9 * 8, 14, (u, v) => {
    const l = u * PI, t = 0.001 + (v * PI) / 2;
    const flute = Math.pow(Math.abs(Math.sin(l * 9)), 0.5) * Math.sin(t);
    const k = 1 + 0.06 * (1 - flute) * (1 - Math.pow(Math.sin(t), 10));
    return [x + r * k * Math.sin(t) * Math.cos(l), spring + r * k * Math.sin(t) * Math.sin(l), z - 1.15 * k * Math.cos(t), 0.6 + 0.4 * flute];
  }, { flip: true });
  B.add(conch, M.gold, {});
  const path = archPath(x, r, y0, spring);
  B.add(sweep(path, ARCHIVOLT.map(([a, b]) => [a * 0.62, b * 0.8]), wallPlace(WALL)), M.white, {});
  B.add(sweep(path, [[0.04, 0.09], [0.06, 0.19], [0.14, 0.19], [0.16, 0.1]], wallPlace(WALL)), M.gold, {});
  B.add(sweep(path, [[0.44, 0.1], [0.46, 0.22], [0.52, 0.22], [0.55, 0.1]], wallPlace(WALL)), M.gold, {});
  for (const s of [-1, 1]) {
    B.add(roundedBox(0.76, 0.18, 0.4, 0.03), M.burnished, { p: [x + s * (r + 0.26), spring, WALL + 0.16] });
  }
  I.add(shell, M.burnished, V(x, spring + r + 0.26, WALL + 0.34), null, 0.4);
  for (const s of [-1, 1]) I.add(innerVolute, M.gold, V(x + s * 0.42, spring + r + 0.36, WALL + 0.34), euler(0, s < 0 ? PI : 0, 0), 1.15);
  // sill, plinth and urn
  B.add(roundedBox(4.0, 0.2, 1.1, 0.05), M.white, { p: [x, y0 - 0.06, WALL + 0.15] });
  B.add(roundedBox(4.1, 0.07, 1.16, 0.02), M.gold, { p: [x, y0 + 0.07, WALL + 0.15] });
  for (const s of [-1, 1]) I.add(highLeaf, M.gold, V(x + s * 1.55, y0 - 0.16, WALL + 0.28), euler(PI, 0, 0), 0.7);
  B.add(turned([[0.8, 0], [0.8, 0.14], [0.62, 0.2], [0.56, 0.62], [0.66, 0.7], [0.74, 0.72], [0.74, 0.82], [0.001, 0.82]], 40), M.rosso, { p: [x, y0 + 0.1, WALL - 0.55], uv: 'keep', tile: 3 });
  urn(B, I, M, x, y0 + 0.92, WALL - 0.55, 1.55);
}

function windowBay(B, I, M, x) {
  const r = 1.75, y0 = -1.4, spring = 5.0;
  const path = archPath(x, r, y0, spring);
  // deep reveals, the frame outside them, and a gilt lattice in the light
  B.add(sweep(path, [[-0.02, -1.4], [-0.02, 0.02], [0.05, 0.02]], wallPlace(WALL)), M.white, {});
  B.add(sweep(path, ARCHIVOLT.map(([a, b]) => [a * 0.8, b]), wallPlace(WALL)), M.white, {});
  B.add(sweep(path, [[0.05, 0.13], [0.07, 0.25], [0.18, 0.26], [0.2, 0.15]], wallPlace(WALL)), M.gold, {});
  B.add(sweep(path, [[0.56, 0.16], [0.58, 0.3], [0.66, 0.3], [0.68, 0.14]], wallPlace(WALL)), M.gold, {});
  const z = WALL - 0.95;
  const bar = (a, b, t = 0.035) => {
    const g = paint(new THREE.CylinderGeometry(t, t, a.distanceTo(b), 8));
    B.add(g, M.gold, { m: new THREE.Matrix4().compose(a.clone().lerp(b, 0.5), new THREE.Quaternion().setFromUnitVectors(UP, b.clone().sub(a).normalize()), V(1, 1, 1)) });
  };
  for (const dx of [-1.17, -0.58, 0, 0.58, 1.17]) bar(V(x + dx, y0, z), V(x + dx, spring, z));
  for (let y = y0 + 1.07; y <= spring + 0.01; y += 1.07) {
    bar(V(x - r, y, z), V(x + r, y, z), 0.045);
    for (const dx of [-1.17, -0.58, 0, 0.58, 1.17]) I.add(smallBall, M.burnished, V(x + dx, y, z + 0.04), null, 0.075);
  }
  for (let i = 1; i < 6; i++) { const a = (i / 6) * PI; bar(V(x, spring, z), V(x + Math.cos(a) * r, spring + Math.sin(a) * r, z)); }
  for (const k of [0.5, 0.78]) B.add(paint(new THREE.TorusGeometry(r * k, 0.035, 8, 48, PI)), M.gold, { p: [x, spring, z] });
  B.add(roundedBox(4.6, 0.24, 1.2, 0.05), M.white, { p: [x, y0 - 0.1, WALL - 0.25] });
  B.add(roundedBox(4.7, 0.08, 0.5, 0.02), M.gold, { p: [x, y0 + 0.05, WALL + 0.14] });
  I.add(shell, M.burnished, V(x, spring + r + 0.36, WALL + 0.4), null, 0.46);
  // a wreathed roundel over the window
  const c = V(x, 9.0, WALL + 0.05);
  B.add(paint(new THREE.CylinderGeometry(1.05, 1.05, 0.12, 56).rotateX(PI / 2)), M.giallo, { p: c });
  B.add(paint(new THREE.TorusGeometry(1.07, 0.07, 10, 64)), M.gold, { p: [c.x, c.y, c.z + 0.07] });
  for (let i = 0; i < 52; i++) {
    const a = (i / 52) * TAU;
    for (const [dr, tilt] of [[0.13, 0.6], [-0.09, -0.6], [0.02, 0.05]]) {
      const rr = 0.8 + dr;
      I.add(leafLaurel, M.gold, V(c.x + Math.cos(a) * rr, c.y + Math.sin(a) * rr, c.z + 0.11), basis(V(Math.cos(a - tilt), Math.sin(a - tilt), 0).negate(), V(0, 0, 1), V(-Math.sin(a - tilt), Math.cos(a - tilt), 0)), 0.36);
    }
  }
  I.add(rosette, M.burnished, V(c.x, c.y, c.z + 0.09), null, 0.42);
}

function bays(B, I, M) {
  const relief = [grotesque(0), grotesque(1)];
  NICHES.forEach((x, i) => {
    niche(B, I, M, x);
    // the carved panel above, gilt on red
    panel(B, M, x, 7.7, 3.95, 4.5, WALL + 0.03, { stone: M.rosso });
    B.add(relief[i], M.gold, { p: [x, 7.7, WALL + 0.08], uv: 'keep', tile: 3 });
    panel(B, M, x, -5.9, 3.6, 2.5, WALL + 0.03, { stone: M.verde });
    I.add(rosette, M.gold, V(x, -5.9, WALL + 0.1), null, 0.8);
    for (const s of [-1, 1]) I.add(innerVolute, M.gold, V(x + s * 1.1, -5.9, WALL + 0.13), euler(0, s < 0 ? PI : 0, 0), 2.6);
  });
  for (const x of WINDOWS) {
    windowBay(B, I, M, x);
    panel(B, M, x, -5.2, 4.1, 3.4, WALL + 0.03, { stone: M.nero });
    I.add(shell, M.gold, V(x, -5.9, WALL + 0.14), null, 1.1);
  }
  for (const x of [-31, 31]) {
    panel(B, M, x, 4.6, 6.2, 10.4, WALL + 0.03, { stone: M.verde, k: 1.4 });
    panel(B, M, x, -5.2, 6.2, 3.4, WALL + 0.03, { stone: M.giallo });
    panel(B, M, x, 4.6, 3.6, 4.1, WALL + 0.1, { stone: M.rosso });
    B.add(relief[0], M.gold, { p: [x, 4.6, WALL + 0.16], uv: 'keep', tile: 3 });
  }
  // string course and dado moulding, broken where the openings are
  const course = (a, b, y, k = 1) => {
    const prof = [[0, 0], [0.08 * k, 0.03], [0.1 * k, 0.12], [0.2 * k, 0.18], [0.22 * k, 0.28], [0, 0.3]];
    B.add(sweep(line([a, 0], [b, 0], 1), prof.map(([o, h]) => [o, h]), (px, pz, h) => [px, y + h, WALL + pz]), M.white, {});
    B.add(roundedBox(b - a, 0.05, 0.1, 0.02), M.gold, { p: [(a + b) / 2, y - 0.04, WALL + 0.06] });
    beadRow(I, M.gold, V(a, y - 0.13, WALL + 0.08), V(b, y - 0.13, WALL + 0.08), 0.17);
  };
  for (const s of [-1, 1]) {
    for (const [a, b] of [[11.9, 16.5], [20.1, 25.3], [26.8, 40]]) {
      const [p, q] = s > 0 ? [a, b] : [-b, -a];
      course(p, q, 5.02, 1);
      course(p, q, PED, 1.4);
    }
  }
}

// flat pilasters of coloured stone behind each column
function pilasters(B, I, M) {
  for (const x of COLS) {
    const stone = Math.abs(x) % 8 > 4 ? M.verde : M.rosso;
    B.add(roundedBox(1.72, ENT - PED, 0.22, 0.03), M.white, { p: [x, (ENT + PED) / 2, WALL + 0.06] });
    B.add(roundedBox(1.22, ENT - PED - 3.2, 0.08, 0.02), stone, { p: [x, (ENT + PED) / 2 - 0.4, WALL + 0.19] });
    for (const dx of [-0.66, 0.66]) B.add(roundedBox(0.06, ENT - PED - 3.1, 0.09, 0.025), M.gold, { p: [x + dx, (ENT + PED) / 2 - 0.4, WALL + 0.2] });
  }
}

// pedestal blocks with base and cornice mouldings and a framed stone die
function pedestal(B, I, M, x0, x1, z, depth, y0, y1) {
  const w = x1 - x0, cx = (x0 + x1) / 2, zf = z + depth / 2;
  B.add(roundedBox(w, y1 - y0, depth, 0.04), M.white, { p: [cx, (y0 + y1) / 2, z] });
  const around = [[x0, z - depth / 2], [x0, zf], [x1, zf], [x1, z - depth / 2]];
  // travelling +z, then +x, then -z keeps "left" pointing out of the block
  const base = [[0.32, 0], [0.32, 0.22], [0.26, 0.28], [0.18, 0.3], [0.14, 0.42], [0.06, 0.46], [0, 0.52]];
  const top = [[0, -0.5], [0.06, -0.46], [0.1, -0.34], [0.22, -0.26], [0.24, -0.1], [0.3, -0.06], [0.3, 0.02], [0, 0.04]];
  const path = around.map(([a, b]) => [a, b]);
  B.add(sweep(path, base, flatPlace(y0)), M.white, {});
  B.add(sweep(path, top, flatPlace(y1)), M.white, {});
  B.add(sweep(path, [[0.27, 0.27], [0.28, 0.33], [0.2, 0.36]], flatPlace(y0)), M.gold, {});
  B.add(sweep(path, [[0.2, -0.29], [0.26, -0.24], [0.25, -0.17]], flatPlace(y1)), M.gold, {});
  eggRow(I, M.gold, V(x0 - 0.04, y1 - 0.4, zf + 0.1), V(x1 + 0.04, y1 - 0.4, zf + 0.1), V(0, 0, 1), 0.22);
  const pw = w - 0.62, ph = y1 - y0 - 1.42, py = (y0 + y1) / 2 - 0.02;
  panel(B, M, cx, py, pw, ph, zf + 0.02, { stone: M.rosso, k: 0.75 });
  I.add(rosette, M.burnished, V(cx, py, zf + 0.08), null, Math.min(0.55, ph * 0.28));
  for (const s of [-1, 1]) I.add(innerVolute, M.gold, V(cx + s * Math.min(0.9, pw * 0.27), py, zf + 0.1), euler(0, s < 0 ? PI : 0, 0), pw > 2 ? 1.8 : 0.9);
}

function colonnade(B, I, M) {
  for (const x of COLS) column(B, I, M, x, COLZ, PED, ENT, 0.72);
  for (const [a, b] of [[8.9, 11.2], [17.2, 19.4]]) {
    pedestal(B, I, M, a - 1.05, b + 1.05, COLZ, 1.9, FLOOR, PED);
    pedestal(B, I, M, -b - 1.05, -a + 1.05, COLZ, 1.9, FLOOR, PED);
  }
  for (const x of [-26, 26]) pedestal(B, I, M, x - 1.05, x + 1.05, COLZ, 1.9, FLOOR, PED);
}

// ---- entablature --------------------------------------------------------------------------------
const FRONT = COLZ + 0.62, BACK = WALL + 0.28;
const BREAKS = [[-26.85, -25.15], [-20.25, -16.35], [-12.05, -8.05], [8.05, 12.05], [16.35, 20.25], [25.15, 26.85]];

function entablature(B, I, M) {
  const path = [[-41, BACK]];
  for (const [a, b] of BREAKS) path.push([a, BACK], [a, FRONT], [b, FRONT], [b, BACK]);
  path.push([41, BACK]);
  const put = (prof, mat, tile) => B.add(sweep(path, prof, flatPlace(ENT)), mat, tile ? { tile } : {});
  put([[-0.9, 0.02], [0, 0], [0, 0.24], [0.04, 0.26], [0.04, 0.52], [0.08, 0.54], [0.08, 0.78], [0.14, 0.82], [0.18, 0.9], [0.03, 0.93], [0.03, 1.64], [0.1, 1.67], [0.18, 1.74], [0.26, 1.8], [0.27, 2.04], [0.4, 2.07], [0.5, 2.15], [0.56, 2.25], [0.98, 2.28], [1.0, 2.54], [1.05, 2.57], [1.1, 2.66], [1.2, 2.8], [1.22, 2.9], [-0.9, 2.95]], M.white);
  put([[0.14, 0.81], [0.2, 0.86], [0.19, 0.93], [0.1, 0.95]], M.gold);
  put([[0.99, 2.5], [1.05, 2.52], [1.07, 2.58], [1.02, 2.6]], M.gold);
  put([[1.12, 2.66], [1.19, 2.7], [1.25, 2.83], [1.24, 2.92], [1.16, 2.93]], M.burnished);
  const unit = friezeUnit();
  // every straight run of the front gets beads, dentils, eggs, brackets and the carved frieze
  const runs = [];
  let from = -34;
  for (const [a, b] of BREAKS) {
    if (a > from) runs.push([from, a, BACK, false]);
    runs.push([a, b, FRONT, true]);
    from = b;
  }
  runs.push([from, 34, BACK, false]);
  const n = V(0, 0, 1);
  const bracket = merge([
    { geo: paint(roundedBox(0.22, 0.13, 0.42, 0.04)), m: xf({ p: [0, 0, 0.2] }) },
    { geo: paint(new THREE.CylinderGeometry(0.085, 0.085, 0.25, 14).rotateZ(PI / 2)), m: xf({ p: [0, -0.07, 0.38] }) },
    { geo: paint(new THREE.CylinderGeometry(0.11, 0.11, 0.25, 14).rotateZ(PI / 2)), m: xf({ p: [0, -0.1, 0.06] }) },
    { geo: lowLeaf, m: xf({ p: [0, -0.09, 0.08], r: [PI / 2, 0, 0], s: 0.3 }) },
  ]);
  let flip = 0;
  for (const [a, b, z, ressaut] of runs) {
    const at = (x, h, out) => V(x, ENT + h, z + out);
    beadRow(I, M.gold, at(a, 0.53, 0.07), at(b, 0.53, 0.07), 0.2);
    dentilRow(I, M.white, at(a, 1.93, 0.25), at(b, 1.93, 0.25), n, 0.14, 0.17);
    eggRow(I, M.gold, at(a, 2.16, 0.47), at(b, 2.16, 0.47), n, 0.27);
    const m = Math.max(1, Math.round((b - a) / 0.85));
    for (let i = 0; i < m; i++) I.add(bracket, M.white, at(a + ((i + 0.5) * (b - a)) / m, 2.2, 0.52), null, 1);
    const inner = [a + (ressaut ? 0.12 : 1.15), b - (ressaut ? 0.12 : 1.15)];
    const len = inner[1] - inner[0];
    if (len > 1) {
      const k = Math.max(1, Math.round(len / 2.4));
      for (let i = 0; i < k; i++, flip++) {
        I.add(unit, M.gold, at(inner[0] + ((i + 0.5) * len) / k, 1.28, 0.04), null, [(len / k / 2.4) * (flip % 2 ? -1 : 1), 1, 1]);
      }
    }
    if (!ressaut) for (const x of [a + 0.62, b - 0.62]) I.add(rosette, M.burnished, at(x, 1.28, 0.08), null, 0.3);
  }
}

// ---- coffered cove above ---------------------------------------------------------------------------
function cove(B, I, M) {
  const R = 9, y0 = 14.5, top = 1.35;
  const at = (th, lift = 0) => [WALL + (R - lift) * (1 - Math.cos(th)) + lift, y0 + (R - lift) * Math.sin(th)];
  // attic band between the cornice and the springing of the vault
  B.add(roundedBox(84, y0 - ENT - 2.6, 0.5, 0.04), M.matte, { p: [0, (y0 + ENT + 2.8) / 2, WALL - 0.1] });
  B.add(roundedBox(84, 0.2, 0.7, 0.05), M.gold, { p: [0, y0 - 0.05, WALL + 0.05] });
  const sheet = surface(1, 24, (u, v) => { const [z, y] = at(v * top); return [-42 + 84 * u, y, z, 0.8]; });
  B.add(sheet, M.nero, { tile: 12 });
  const size = 1.95, q = 0.86;
  const square = [[-q, q], [q, q], [q, -q], [-q, -q]];
  // each coffer steps back toward its centre
  const coffer = merge([
    { geo: sweep(square, [[-0.28, 0.02], [-0.24, 0.14], [-0.15, 0.16], [-0.12, 0.28], [0, 0.3], [0.02, 0.42], [0.1, 0.42], [0.11, 0.3]], (a, b, h) => [a, b, h], { closed: true }) },
  ]);
  const gilt = sweep(square, [[-0.26, 0.1], [-0.22, 0.2], [-0.17, 0.17]], (a, b, h) => [a, b, h], { closed: true });
  const rows = Math.floor((R * top) / size);
  for (let j = 0; j < rows; j++) {
    const th = (0.55 + j * size) / R + 0.04;
    const [z, y] = at(th);
    const up = V(0, Math.cos(th), Math.sin(th)), normal = V(0, -Math.sin(th), Math.cos(th));
    const turn = basis(V(1, 0, 0), up, normal);
    for (let i = -16; i <= 16; i++) {
      const p = V(i * size, y, z);
      I.add(coffer, M.white, p, turn, 1, null, false);
      I.add(gilt, M.gold, p, turn, 1, null, false);
      I.add(rosetteFar, M.burnished, p.clone().addScaledVector(normal, 0.05), turn, 0.42, null, false);
      I.add(ball, M.gold, p.clone().addScaledVector(normal, 0.35).add(V(size / 2, 0, 0)).addScaledVector(up, size / 2), null, 0.09, null, false);
    }
  }
}

// ---- floor, dais, balustrade, torcheres, drapes ------------------------------------------------------
function floor(scene, M) {
  const g = new THREE.PlaneGeometry(200, 160);
  g.rotateX(-PI / 2);
  g.translate(0, FLOOR, 60);
  const p = g.attributes.position, uv = g.attributes.uv;
  for (let i = 0; i < p.count; i++) uv.setXY(i, (p.getX(i) + 6) / 12, (-p.getZ(i) + 1) / 12);
  const m = new THREE.Mesh(g, M.floor);
  paint(g);
  m.receiveShadow = true;
  scene.add(m);
}

function dais(B, I, M) {
  for (let k = 0; k < 3; k++) {
    const x = 11.4 - k * 0.5, z0 = -5.2 + k * 0.5, z1 = 8.2 - k * 0.5, y = FLOOR + k * 0.3;
    B.add(roundedBox(x * 2, 0.3, z1 - z0, 0.03), M.white, { p: [0, y + 0.15, (z0 + z1) / 2], tile: 6 });
    const edge = [[-x, z0], [-x, z1], [x, z1], [x, z0]];
    B.add(sweep(edge, [[0, 0.19], [0.07, 0.21], [0.09, 0.27], [0.05, 0.31], [-0.03, 0.31]], flatPlace(y)), M.gold, {});
    B.add(sweep(edge, [[0.012, 0.02], [0.012, 0.15]], flatPlace(y)), M.rosso, {});
  }
}

// a knotted carpet under the altar table: crimson field, gold and indigo borders, medallions
function carpet(scene) {
  const W = 2048, H = 1120;
  const map = canvasTexture(W, H, (g) => {
    const R = rng(1207);
    const ink = { red: '#5a0b12', deep: '#37060c', gold: '#b98a35', pale: '#d9c28c', blue: '#101a45', green: '#14352a' };
    const rect = (inset, color) => { g.fillStyle = color; g.fillRect(inset, inset, W - inset * 2, H - inset * 2); };
    const bloom = (x, y, r, petals, a, b, c) => {
      for (const [k, color, turn] of [[1, a, 0], [0.66, b, 0.5], [0.34, c, 0]]) {
        g.fillStyle = color;
        for (let i = 0; i < petals; i++) {
          const t = ((i + turn) / petals) * TAU;
          g.beginPath();
          g.ellipse(x + Math.cos(t) * r * k * 0.55, y + Math.sin(t) * r * k * 0.55, r * k * 0.5, r * k * 0.24, t, 0, TAU);
          g.fill();
        }
      }
    };
    const vine = (x0, y0, x1, y1, n) => {
      const len = Math.hypot(x1 - x0, y1 - y0), ux = (x1 - x0) / len, uy = (y1 - y0) / len;
      g.strokeStyle = ink.pale; g.lineWidth = 5;
      g.beginPath();
      for (let i = 0; i <= n * 12; i++) {
        const s = (i / (n * 12)) * len, o = Math.sin((i / 12) * PI) * 17;
        const x = x0 + ux * s - uy * o, y = y0 + uy * s + ux * o;
        if (i) g.lineTo(x, y); else g.moveTo(x, y);
      }
      g.stroke();
      for (let i = 0; i < n; i++) {
        const s = ((i + 0.5) / n) * len;
        bloom(x0 + ux * s, y0 + uy * s, 25, i % 2 ? 6 : 8, i % 2 ? ink.gold : ink.pale, ink.red, ink.gold);
      }
    };
    rect(0, ink.deep); rect(16, ink.gold); rect(26, ink.blue); rect(112, ink.gold); rect(122, ink.pale); rect(134, ink.deep); rect(144, ink.red);
    vine(69, 69, W - 69, 69, 24); vine(69, H - 69, W - 69, H - 69, 24);
    vine(69, 130, 69, H - 130, 12); vine(W - 69, 130, W - 69, H - 130, 12);
    for (const [x, y] of [[69, 69], [W - 69, 69], [69, H - 69], [W - 69, H - 69]]) bloom(x, y, 52, 8, ink.gold, ink.pale, ink.red);
    // an all-over lattice of small flowers in the field
    for (let y = 200, row = 0; y < H - 170; y += 62, row++) {
      for (let x = 200 + (row % 2) * 34; x < W - 170; x += 68) {
        bloom(x, y, 17, 6, row % 3 ? ink.deep : ink.green, ink.gold, ink.deep);
        g.fillStyle = '#b98a3540'; g.fillRect(x + 30, y - 3, 8, 6);
      }
    }
    // the great medallion and its quarters in the corners
    const medallion = (x, y, r) => {
      for (const [k, color] of [[1.0, ink.gold], [0.95, ink.blue], [0.72, ink.gold], [0.69, ink.red], [0.46, ink.pale], [0.43, ink.blue]]) {
        g.fillStyle = color;
        g.beginPath();
        for (let i = 0; i <= 160; i++) {
          const t = (i / 160) * TAU, rr = r * k * (1 + 0.075 * Math.abs(Math.sin(t * 8)));
          const px = x + Math.cos(t) * rr * 1.35, py = y + Math.sin(t) * rr;
          if (i) g.lineTo(px, py); else g.moveTo(px, py);
        }
        g.fill();
      }
      for (let i = 0; i < 16; i++) { const t = (i / 16) * TAU; bloom(x + Math.cos(t) * r * 0.82 * 1.35, y + Math.sin(t) * r * 0.82, r * 0.095, 6, ink.pale, ink.red, ink.gold); }
      for (let i = 0; i < 10; i++) { const t = (i / 10) * TAU; bloom(x + Math.cos(t) * r * 0.57 * 1.35, y + Math.sin(t) * r * 0.57, r * 0.1, 8, ink.gold, ink.pale, ink.blue); }
      bloom(x, y, r * 0.36, 12, ink.gold, ink.red, ink.pale);
    };
    g.save();
    g.beginPath(); g.rect(144, 144, W - 288, H - 288); g.clip();
    medallion(W / 2, H / 2, 330);
    for (const [x, y] of [[144, 144], [W - 144, 144], [144, H - 144], [W - 144, H - 144]]) medallion(x, y, 215);
    g.restore();
    // the pile: tiny flecks of thread
    for (let i = 0; i < 90000; i++) {
      g.fillStyle = R() < 0.5 ? '#00000050' : '#fff0c818';
      g.fillRect(R() * W, R() * H, 2, 3);
    }
  });
  map.anisotropy = 16;
  const mat = new THREE.MeshStandardMaterial({ map, roughness: 0.96, metalness: 0 });
  const rug = new THREE.Mesh(new THREE.PlaneGeometry(18.6, 10.2).rotateX(-PI / 2), mat);
  rug.position.set(0, FLOOR + 0.912, 1.55);
  rug.receiveShadow = true;
  scene.add(rug);
  // knotted fringe at both ends
  const R = rng(88);
  const tassel = [];
  for (const s of [-1, 1]) {
    for (let i = 0; i < 150; i++) {
      const z = 1.55 - 5.05 + (i / 149) * 10.1, len = 0.34 + R() * 0.08, a = (R() - 0.5) * 0.35;
      tassel.push({ p: V(s * (9.3 + (Math.cos(a) * len) / 2), FLOOR + 0.915, z + (Math.sin(a) * len) / 2), r: [0, -a * s, 0], s: [len, 0.014, 0.022] });
    }
  }
  instanced(scene, paint(roundedBox(1, 1, 1, 0.3, 1)), new THREE.MeshStandardMaterial({ color: new THREE.Color('#cdb98a'), roughness: 0.9 }), tassel);
}

function balustrade(B, I, M) {
  const z = -6.2;
  for (const s of [-1, 1]) {
    const posts = [12.9, 18.9, 25, 31];
    for (let k = 0; k < posts.length - 1; k++) {
      const a = posts[k] + 0.6, b = posts[k + 1] - 0.6, n = Math.round((b - a) / 0.62);
      for (let i = 0; i < n; i++) I.add(baluster, M.white, V(s * (a + ((i + 0.5) * (b - a)) / n), FLOOR + 0.35, z), null, 1.05);
      const cx = (s * (a + b)) / 2, w = b - a + 0.1;
      B.add(roundedBox(w, 0.35, 0.72, 0.05), M.white, { p: [cx, FLOOR + 0.17, z] });
      B.add(roundedBox(w, 0.22, 0.78, 0.07), M.white, { p: [cx, FLOOR + 2.56, z] });
      B.add(roundedBox(w, 0.06, 0.82, 0.02), M.gold, { p: [cx, FLOOR + 2.43, z] });
    }
    for (const x of posts) {
      B.add(roundedBox(1.0, 2.75, 1.0, 0.05), M.white, { p: [s * x, FLOOR + 1.37, z] });
      B.add(roundedBox(1.22, 0.22, 1.22, 0.06), M.white, { p: [s * x, FLOOR + 2.84, z] });
      B.add(roundedBox(1.14, 0.07, 1.14, 0.02), M.gold, { p: [s * x, FLOOR + 2.7, z] });
      panel(B, M, s * x, FLOOR + 1.35, 0.56, 1.7, z + 0.52, { stone: M.verde, k: 0.5 });
      urn(B, I, M, s * x, FLOOR + 2.95, z, 0.8);
    }
  }
}

/** Tall gilt stands holding seven candles, either side of the dais. */
function torchere(B, I, M, flames, x, z, seed) {
  const y = FLOOR;
  B.add(roundedBox(1.7, 0.3, 1.7, 0.1), M.nero, { p: [x, y + 0.15, z] });
  for (let i = 0; i < 3; i++) {
    const a = (i / 3) * TAU + 0.5;
    I.add(innerVolute, M.gold, V(x + Math.sin(a) * 0.62, y + 0.52, z + Math.cos(a) * 0.62), euler(0, a - PI / 2, 0), 2.1);
    I.add(highLeaf, M.burnished, V(x + Math.sin(a) * 0.5, y + 0.55, z + Math.cos(a) * 0.5), euler(-0.35, a, 0, 'YXZ'), 1.15);
  }
  B.add(turned([[0.45, 0.3], [0.3, 0.55], [0.17, 1.2], [0.3, 1.5], [0.34, 1.7], [0.19, 2.0], [0.12, 2.4], [0.1, 4.2], [0.2, 4.35], [0.1, 4.5], [0.08, 5.9], [0.3, 6.2], [0.12, 6.35], [0.1, 6.75], [0.55, 7.0], [0.58, 7.1], [0.001, 7.1]], 32), M.gold, { p: [x, y, z] });
  for (const [h, s] of [[2.45, 0.85], [4.55, 0.55], [5.95, 0.5]]) {
    for (let i = 0; i < 8; i++) { const a = (i / 8) * TAU; I.add(lowLeaf, M.burnished, V(x + Math.sin(a) * 0.1, y + h, z + Math.cos(a) * 0.1), euler(0.2, a, 0, 'YXZ'), s); }
  }
  candle(B, I, M, flames, x, y + 7.45, z, 0.9, 0.09, seed);
  B.add(turned([[0.07, 0], [0.2, 0.2], [0.22, 0.32], [0.09, 0.36]], 20), M.burnished, { p: [x, y + 7.1, z] });
  for (let i = 0; i < 6; i++) {
    const a = (i / 6) * TAU + 0.26, dx = Math.sin(a), dz = Math.cos(a);
    const pts = [V(x, y + 6.55, z), V(x + dx * 0.5, y + 6.3, z + dz * 0.5), V(x + dx * 0.98, y + 6.55, z + dz * 0.98), V(x + dx * 1.02, y + 7.0, z + dz * 1.02)];
    B.add(paint(tube(pts, 0.045, 28, 8)), M.gold, {});
    B.add(turned([[0.05, 0], [0.17, 0.08], [0.18, 0.12], [0.09, 0.13]], 18), M.burnished, { p: [x + dx * 1.02, y + 6.98, z + dz * 1.02] });
    candle(B, I, M, flames, x + dx * 1.02, y + 7.1, z + dz * 1.02, 0.55, 0.075, seed + i + 1);
  }
}

// velvet drawn back to either side of the apse
function drapes(B, I, M) {
  for (const s of [-1, 1]) {
    const top = 6.9, bottom = -6.9, tie = 0.4;
    const cloth = surface(96, 70, (u, v) => {
      const y = top + (bottom - top) * v;
      const pinch = Math.exp(-(((y - tie) / 1.5) ** 2));
      const wide = 2.05 * (1 - 0.68 * pinch) + 0.28 * smooth(tie, bottom, y);
      const outer = APSE - 0.05 - 0.9 * smooth(4.5, 7.0, y) * 1;
      const x = outer - (1 - u) * wide;
      const fold = Math.sin(u * 44 + Math.sin(v * 7 + u * 3) * 1.1) * 0.17 + Math.sin(u * 19 + 1.7) * 0.09;
      const z = WALL + 0.02 + fold * (0.55 + 0.75 * pinch + 0.2 * v) - 0.25 * smooth(tie, top, y) + 0.12 * pinch;
      return [s * x, y, z, 0.6 + 0.4 * smooth(-0.18, 0.2, fold)];
    }, { flip: s < 0 });
    B.add(cloth, M.velvet, {});
    const x = s * (APSE - 0.5);
    B.add(paint(tube([V(x - 0.55, tie + 0.2, WALL + 0.1), V(x - 0.1, tie - 0.12, WALL + 0.55), V(x + 0.35, tie + 0.05, WALL + 0.3)], 0.07, 24, 8)), M.burnished, {});
    I.add(rosette, M.gold, V(x + 0.4, tie + 0.06, WALL + 0.38), null, 0.27);
    for (const dx of [-0.2, 0.08]) {
      const t = V(x + dx, tie - 0.35 + dx * 0.4, WALL + 0.55);
      B.add(turned([[0.001, 0], [0.19, -0.02], [0.12, 0.34], [0.07, 0.42], [0.1, 0.5], [0.05, 0.56], [0.001, 0.57]], 24, { radial: (th, r, y) => r * (1 + (y < 0.3 ? 0.09 * Math.sin(th * 24) : 0)) }), M.gold, { p: [t.x, t.y - 0.5, t.z] });
      B.add(paint(tube([V(x, tie - 0.1, WALL + 0.52), t.clone().add(V(0, 0.08, 0.02))], 0.025, 8, 6)), M.gold, {});
    }
  }
}

export function buildArchitecture(scene, B, I, M, flames) {
  wall(B, M);
  apse(B, I, M);
  gloria(B, I, M);
  greatArch(B, I, M);
  bays(B, I, M);
  pilasters(B, I, M);
  colonnade(B, I, M);
  entablature(B, I, M);
  cove(B, I, M);
  floor(scene, M);
  dais(B, I, M);
  carpet(scene);
  balustrade(B, I, M);
  torchere(B, I, M, flames, -13.2, 1.2, 40);
  torchere(B, I, M, flames, 13.2, 1.2, 60);
  drapes(B, I, M);
}
