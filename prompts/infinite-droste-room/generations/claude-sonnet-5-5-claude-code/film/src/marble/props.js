// What stands on the altar table besides the keyboard: the obelisk lamp, the alabaster basin,
// codices, an illuminated manuscript, laurel, candelabra and a scatter of small treasures.
import * as THREE from 'three';
import { V, rng, mesh, roundedBox, tube, canvasTexture, liquid } from '../common.js';
import { LAMP, MUG } from '../layout.js';
import { PI, TAU, UP, clamp, smooth, xf, basis, euler, paint, merge, surface, turned, sweep, arc, carve, frond, curlStem, flower, stem, stamp } from './util.js';
import {
  ball, smallBall, block, acanthus, laurelLeaf, eggRow, beadRow, rosette, scallop, volute,
  urn, candle, lowLeaf, highLeaf, innerVolute, capVolute,
} from './ornament.js';

const leaf = laurelLeaf();
const flatPlace = (y) => (a, b, h) => [a, y + h, b];

// ---- the obelisk --------------------------------------------------------------------------------------
function glyph(g, kind, x, y, s, R) {
  g.save();
  g.translate(x, y);
  g.beginPath();
  const dot = (px, py, r) => { g.moveTo(px + r, py); g.arc(px, py, r, 0, TAU); };
  switch (kind % 11) {
    case 0: dot(0, 0, s * 0.42); g.stroke(); g.beginPath(); dot(0, 0, s * 0.11); g.fill(); break;
    case 1: g.moveTo(-s * 0.48, 0); g.quadraticCurveTo(0, -s * 0.38, s * 0.48, 0); g.quadraticCurveTo(0, s * 0.3, -s * 0.48, 0); g.moveTo(0, s * 0.16); g.lineTo(-s * 0.12, s * 0.46); g.stroke(); g.beginPath(); dot(0, 0, s * 0.12); g.fill(); break;
    case 2: g.ellipse(-s * 0.05, s * 0.05, s * 0.3, s * 0.18, -0.35, 0, TAU); g.moveTo(s * 0.34, -s * 0.2); g.arc(s * 0.22, -s * 0.2, s * 0.12, 0, TAU); g.fill(); g.beginPath(); g.moveTo(-s * 0.1, s * 0.2); g.lineTo(-s * 0.1, s * 0.45); g.lineTo(s * 0.12, s * 0.45); g.moveTo(-s * 0.3, s * 0.1); g.lineTo(-s * 0.48, s * 0.3); g.moveTo(s * 0.34, -s * 0.2); g.lineTo(s * 0.48, -s * 0.12); g.stroke(); break;
    case 3: for (const dy of [-0.2, 0.05, 0.3]) { g.moveTo(-s * 0.46, s * dy); for (let i = 1; i <= 8; i++) g.lineTo(-s * 0.46 + (i * s * 0.92) / 8, s * (dy + (i % 2 ? -0.13 : 0))); } g.stroke(); break;
    case 4: g.ellipse(0, -s * 0.24, s * 0.16, s * 0.23, 0, 0, TAU); g.moveTo(0, 0); g.lineTo(0, s * 0.48); g.moveTo(-s * 0.3, s * 0.04); g.lineTo(s * 0.3, s * 0.04); g.stroke(); break;
    case 5: g.moveTo(0, s * 0.48); g.quadraticCurveTo(-s * 0.34, -s * 0.1, 0, -s * 0.48); g.quadraticCurveTo(s * 0.34, -s * 0.1, 0, s * 0.48); g.moveTo(0, s * 0.48); g.lineTo(0, -s * 0.4); g.stroke(); break;
    case 6: g.moveTo(-s * 0.48, s * 0.16); g.bezierCurveTo(-s * 0.24, -s * 0.2, 0, s * 0.44, s * 0.2, s * 0.08); g.quadraticCurveTo(s * 0.34, -s * 0.24, s * 0.26, -s * 0.4); g.lineTo(s * 0.48, -s * 0.3); g.stroke(); break;
    case 7: g.moveTo(-s * 0.46, s * 0.4); g.lineTo(0, -s * 0.4); g.lineTo(s * 0.46, s * 0.4); g.closePath(); g.moveTo(-s * 0.22, s * 0.14); g.lineTo(s * 0.22, s * 0.14); g.stroke(); break;
    case 8: g.rect(-s * 0.4, -s * 0.3, s * 0.8, s * 0.6); for (let i = -2; i <= 2; i++) { g.moveTo(i * s * 0.15, -s * 0.18); g.lineTo(i * s * 0.15, s * 0.18); } g.stroke(); break;
    case 9: for (let i = 0; i <= 40; i++) { const a = i * 0.38, r = s * 0.46 * (1 - i / 48); if (i) g.lineTo(Math.cos(a) * r, Math.sin(a) * r); else g.moveTo(r, 0); } g.stroke(); break;
    default: g.ellipse(0, 0, s * 0.24, s * 0.34, 0, 0, TAU); g.moveTo(0, -s * 0.34); g.lineTo(0, s * 0.34); for (const d of [-0.2, 0, 0.2]) { g.moveTo(-s * 0.24, s * d); g.lineTo(-s * 0.46, s * (d - 0.14)); g.moveTo(s * 0.24, s * d); g.lineTo(s * 0.46, s * (d - 0.14)); } g.stroke();
  }
  g.restore();
}

function obelisk(B, I, M) {
  const ox = LAMP.base.x - 0.2, oz = LAMP.base.z - 0.2;
  B.add(roundedBox(2.3, 0.26, 2.3, 0.05), M.nero, { p: [ox, 0.13, oz] });
  B.add(roundedBox(2.02, 0.1, 2.02, 0.04), M.gold, { p: [ox, 0.31, oz] });
  B.add(roundedBox(1.62, 0.55, 1.62, 0.03), M.rosso, { p: [ox, 0.63, oz] });
  const sq = (r) => [[ox - r, oz - r], [ox - r, oz + r], [ox + r, oz + r], [ox + r, oz - r]];
  B.add(sweep(sq(0.81), [[0.12, 0], [0.12, 0.07], [0.05, 0.11], [0, 0.15]], flatPlace(0.36), { closed: true }), M.white, {});
  B.add(sweep(sq(0.81), [[0, -0.11], [0.04, -0.07], [0.11, -0.04], [0.12, 0.06], [-0.1, 0.07]], flatPlace(0.9), { closed: true }), M.white, {});
  B.add(sweep(sq(0.81), [[0.12, 0.02], [0.14, 0.035], [0.125, 0.06]], flatPlace(0.9), { closed: true }), M.burnished, {});
  // a carved garland panel on each die face
  const die = carve(1.36, 0.34, (g, w, h) => {
    flower(g, w / 2, h / 2, h * 0.42, 1, 8);
    for (const s of [-1, 1]) {
      stem(g, (u) => [w / 2 + s * (0.14 + u * 0.5), h * (0.42 + 0.3 * Math.sin(u * PI))], 0.05, 0.025, 0.7);
      for (let i = 0; i < 5; i++) frond(g, w / 2 + s * (0.16 + i * 0.09), h * (0.46 + 0.28 * Math.sin((i / 5) * PI)), (s > 0 ? 0 : PI) - s * (i % 2 ? 0.8 : -0.8), 0.19, 0.12, 0.95, 0.5);
    }
  }, { depth: 0.05, res: 80, soft: 1 });
  for (let i = 0; i < 4; i++) {
    const a = (i * PI) / 2;
    B.add(die, M.gold, { p: [ox + Math.sin(a) * 0.82, 0.64, oz + Math.cos(a) * 0.82], r: [0, a, 0], uv: 'keep', tile: 3 });
  }
  B.add(roundedBox(1.3, 0.14, 1.3, 0.05), M.nero, { p: [ox, 1.03, oz] });
  // the shaft rests on four gilt lion balls, as in the squares of Rome
  for (const sx of [-1, 1]) {
    for (const sz of [-1, 1]) {
      I.add(ball, M.burnished, V(ox + sx * 0.4, 1.23, oz + sz * 0.4), null, 0.14);
      for (let k = -1; k <= 1; k++) I.add(smallBall, M.gold, V(ox + sx * 0.4 + k * 0.07, 1.12, oz + sz * 0.4 + sz * 0.11), null, [0.04, 0.05, 0.07]);
      I.add(lowLeaf, M.gold, V(ox + sx * 0.55, 1.09, oz + sz * 0.55), euler(-0.1, Math.atan2(sx, sz), 0, 'YXZ'), 0.34);
    }
  }
  const H = 5.35, y0 = 1.36, lo = 0.5, hi = 0.29;
  const face = carve(1, H, (g, w, h) => {
    const R = rng(404);
    g.strokeStyle = '#fff'; g.fillStyle = '#fff'; g.lineCap = 'round'; g.lineJoin = 'round';
    g.lineWidth = 0.026;
    g.strokeRect(0.1, 0.12, 0.8, h - 0.24);
    g.lineWidth = 0.012;
    g.strokeRect(0.145, 0.165, 0.71, h - 0.33);
    let y = 0.45, k = 0;
    while (y < h - 0.45) {
      g.lineWidth = 0.032;
      if (k % 4 === 1) {
        // a name in its oval ring
        g.beginPath(); g.roundRect(0.28, y - 0.17, 0.44, 0.94, 0.22); g.stroke();
        g.beginPath(); g.moveTo(0.28, y + 0.8); g.lineTo(0.72, y + 0.8); g.stroke();
        for (let i = 0; i < 3; i++) glyph(g, Math.floor(R() * 11), 0.5, y + 0.07 + i * 0.27, 0.24, R);
        y += 1.12;
      } else if (k % 2) {
        glyph(g, Math.floor(R() * 11), 0.5, y + 0.06, 0.46, R);
        y += 0.52;
      } else {
        g.lineWidth = 0.028;
        for (const x of [0.33, 0.67]) glyph(g, Math.floor(R() * 11), x, y, 0.3, R);
        y += 0.4;
      }
      k++;
    }
  }, { depth: 0.045, res: 62, incise: true, soft: 2 });
  // lean the carved face in to the taper of the shaft
  const p = face.attributes.position;
  for (let i = 0; i < p.count; i++) {
    const t = (p.getY(i) + H / 2) / H, half = lo + (hi - lo) * t;
    p.setXYZ(i, p.getX(i) * 2 * half, t * H, half + p.getZ(i));
  }
  face.computeVertexNormals();
  for (let i = 0; i < 4; i++) B.add(face, M.gold, { p: [ox, y0, oz], r: [0, (i * PI) / 2, 0], uv: 'keep', tile: 3 });
  for (const sx of [-1, 1]) {
    for (const sz of [-1, 1]) B.add(paint(tube([V(ox + sx * lo, y0, oz + sz * lo), V(ox + sx * (lo + hi) / 2, y0 + H / 2, oz + sz * (lo + hi) / 2), V(ox + sx * hi, y0 + H, oz + sz * hi)], 0.02, 8, 8)), M.burnished, {});
  }
  B.add(roundedBox(lo * 2 + 0.1, 0.09, lo * 2 + 0.1, 0.025), M.burnished, { p: [ox, y0, oz] });
  B.add(roundedBox(hi * 2 + 0.12, 0.09, hi * 2 + 0.12, 0.025), M.burnished, { p: [ox, y0 + H, oz] });
  // the capstone burns, ringed with its own glory
  const top = y0 + H + 0.045;
  // the lit pyramidion: each face glows at its own strength, hottest at the point, so it keeps its edges
  const pyramid = paint(new THREE.ConeGeometry(hi * Math.SQRT2, 0.72, 4, 6).rotateY(PI / 4).toNonIndexed());
  pyramid.computeVertexNormals();
  {
    const P = pyramid.attributes.position, N = pyramid.attributes.normal, C = pyramid.attributes.color;
    for (let i = 0; i < P.count; i++) {
      const rise = P.getY(i) / 0.72 + 0.5;
      const k = (N.getZ(i) > 0.5 ? 0.46 : Math.abs(N.getX(i)) > 0.5 ? 0.24 : 0.34) * (0.7 + 0.9 * rise * rise);
      C.setXYZ(i, k, k * 0.94, k * 0.86);
    }
  }
  B.add(pyramid, M.sunGold, { p: [ox, top + 0.36, oz], cast: false });
  for (const sx of [-1, 1]) {
    for (const sz of [-1, 1]) B.add(paint(tube([V(ox + sx * hi, top, oz + sz * hi), V(ox + sx * hi / 2, top + 0.36, oz + sz * hi / 2), V(ox, top + 0.72, oz)], 0.017, 6, 6)), M.burnished, { cast: false });
  }
  I.add(ball, M.burnished, V(ox, top + 0.8, oz), null, 0.085, null, false);
  const c = V(ox, top + 0.34, oz);
  for (const [r, t] of [[0.62, 0.03], [0.72, 0.012]]) B.add(paint(new THREE.TorusGeometry(r, t, 8, 96)), M.burnished, { p: c, cast: false });
  const ray = paint(new THREE.ConeGeometry(0.036, 1, 4)).translate(0, 0.5, 0).scale(1, 1, 0.4);
  for (let i = 0; i < 48; i++) {
    const a = (i / 48) * TAU, len = i % 4 === 0 ? 0.68 : i % 2 === 0 ? 0.42 : 0.24;
    I.add(ray, i % 2 ? M.gold : M.burnished, V(c.x + Math.cos(a) * 0.73, c.y + Math.sin(a) * 0.73, c.z), euler(0, 0, a - PI / 2), [1, len, 1], null, false);
  }
  return V(ox, top + 0.36, oz);
}

// ---- the alabaster basin -------------------------------------------------------------------------------
function basin(scene, B, I, M) {
  const x = MUG.x, z = MUG.z, S = { p: [x, 0, z] };
  B.add(turned([[0.98, 0], [1.0, 0.03], [0.97, 0.07], [0.8, 0.085], [0.001, 0.09]], 72), M.nero, S);
  B.add(turned([[0.975, 0.05], [1.005, 0.068], [0.98, 0.092], [0.93, 0.095]], 72), M.burnished, S);
  B.add(turned([[0.58, 0.085], [0.58, 0.13], [0.48, 0.17], [0.3, 0.23], [0.24, 0.31], [0.3, 0.36], [0.23, 0.39], [0.3, 0.45]], 72), M.gold, S);
  for (let i = 0; i < 14; i++) {
    const a = (i / 14) * TAU;
    I.add(lowLeaf, M.burnished, V(x + Math.sin(a) * 0.56, 0.115, z + Math.cos(a) * 0.56), euler(PI / 2 - 0.08, a + PI, 0, 'YXZ'), 0.26);
    I.add(highLeaf, M.gold, V(x + Math.sin(a) * 0.29, 0.43, z + Math.cos(a) * 0.29), euler(1.02, a, 0, 'YXZ'), 0.48);
  }
  const lobes = (t, r, y) => {
    const k = smooth(0.46, 0.62, y) * (1 - smooth(0.96, 1.07, y));
    return r * (1 + 0.075 * k * (Math.pow(Math.abs(Math.sin(t * 11)), 0.45) - 0.7));
  };
  const bowl = turned([[0.27, 0.42], [0.45, 0.46], [0.68, 0.57], [0.83, 0.72], [0.91, 0.9], [0.92, 1.03], [0.88, 1.09], [0.9, 1.12], [0.9, 1.29], [0.95, 1.32], [1.015, 1.345], [1.02, 1.38], [0.975, 1.405], [0.905, 1.395], [0.87, 1.36], [0.85, 1.22], [0.74, 1.0], [0.5, 0.86], [0.001, 0.8]], 144,
    { radial: (t, r, y) => (r > 0.4 && y < 1.1 && r > 0.75 - (1.1 - y) ? lobes(t, r, y) : r), shade: (t, r, y) => (y > 0.5 && y < 1.02 && r > 0.6 ? 0.78 + 0.22 * Math.pow(Math.abs(Math.sin(t * 11)), 0.4) : 1) });
  B.add(bowl, M.alabaster, { ...S, uv: 'keep' });
  B.add(turned([[0.992, 1.34], [1.035, 1.36], [1.03, 1.395], [0.985, 1.418], [0.945, 1.41]], 96), M.burnished, S);
  for (let i = 0; i < 90; i++) { const a = (i / 90) * TAU; I.add(smallBall, M.gold, V(x + Math.sin(a) * 0.94, 1.307, z + Math.cos(a) * 0.94), null, 0.02); }
  // a gilt frieze runs round the neck
  const len = TAU * 0.9;
  const band = carve(len, 0.17, (g, w, h) => {
    const n = 14, s = w / n;
    for (let i = 0; i <= n; i++) {
      curlStem(g, (i + 0.25) * s, h * 0.55, h * 0.4, i % 2 ? 0.6 : 2.4, i % 2 ? 1 : -1, 1, 1.25, 0.2);
      frond(g, (i + 0.6) * s, h * 0.7, -0.7, h * 0.7, h * 0.34, 0.9, 0.8);
      stamp(g, (i + 0.82) * s, h * 0.3, h * 0.12, 0.9);
    }
    stem(g, (u) => [u * w, h * 0.5 + Math.sin(u * n * PI * 2) * h * 0.2], h * 0.07, h * 0.07, 0.7, 500);
  }, { depth: 0.03, res: 90, soft: 1 });
  const bp = band.attributes.position;
  for (let i = 0; i < bp.count; i++) {
    const a = (bp.getX(i) / len) * TAU, r = 0.903 + bp.getZ(i);
    bp.setXYZ(i, Math.sin(a) * r, bp.getY(i), Math.cos(a) * r);
  }
  band.computeVertexNormals();
  B.add(band, M.gold, { p: [x, 1.205, z], uv: 'keep', tile: 3 });
  for (const y of [1.11, 1.298]) B.add(paint(new THREE.TorusGeometry(0.915, 0.016, 8, 128).rotateX(PI / 2)), M.burnished, { p: [x, y, z] });
  // serpent handles
  for (const s of [-1, 1]) {
    const pts = [V(0.86, 0.82, 0), V(1.12, 0.84, 0), V(1.32, 1.08, 0), V(1.3, 1.38, 0), V(1.12, 1.52, 0), V(0.99, 1.4, 0)].map((p) => V(x + s * p.x, p.y, z + p.z));
    B.add(paint(tube(pts, (u) => 0.062 - 0.028 * u, 48, 12)), M.gold, {});
    I.add(ball, M.burnished, V(x + s * 0.99, 1.4, z), null, [0.075, 0.05, 0.05]);
    for (const e of [-1, 1]) I.add(smallBall, M.ruby, V(x + s * 0.995, 1.43, z + e * 0.034), null, 0.015);
    I.add(innerVolute, M.burnished, V(x + s * 1.07, 0.94, z), euler(0, s < 0 ? PI : 0, 0), 0.8);
    I.add(lowLeaf, M.gold, V(x + s * 0.9, 0.84, z), euler(0, 0, -s * 1.35), 0.3);
  }
  liquid(scene, { x, y: 1.27, z, r: 0.857, a: '#190a03', b: '#8f5a28', glow: 0.02 });
  const R = rng(88);
  for (let i = 0; i < 110; i++) {
    const a = i < 75 ? 2.1 + (R() - 0.5) * 1.8 : R() * TAU, rad = 0.838 - Math.pow(R(), 2.2) * (i < 75 ? 0.2 : 0.06);
    I.add(smallBall, M.pearl, V(x + Math.cos(a) * rad, 1.27, z + Math.sin(a) * rad), null, 0.005 + Math.pow(R(), 3) * 0.02, new THREE.Color('#9a6a35'), false);
  }
}

// ---- codices ---------------------------------------------------------------------------------------
function codices(B, I, M) {
  const edges = (w, h, d) => {
    // the gilt page block, ridged leaf by leaf
    const n = 14, prof = [];
    for (let i = 0; i <= n; i++) {
      const y = (i / n) * h;
      prof.push([0, y]);
      if (i < n) prof.push([i % 2 ? -0.012 : 0.006, y + h / n / 2]);
    }
    const path = [[-w / 2, -d / 2], [-w / 2, d / 2], [w / 2, d / 2], [w / 2, -d / 2]];
    return sweep(path, prof, (a, b, hh) => [a, hh, b], { closed: true, pdeg: 80 });
  };
  let y = 0;
  const specs = [[2.5, 0.46, 1.8, 0.12, '#3a0c0e'], [2.3, 0.34, 1.7, -0.1, '#0c2418'], [2.05, 0.4, 1.55, 0.04, '#0b1438']];
  specs.forEach(([w, h, d, rot, color], k) => {
    const at = new THREE.Matrix4().compose(V(-7.35, y, 3.0), euler(0, rot, 0), V(1, 1, 1));
    const put = (geo, mat, o = {}) => B.add(geo, mat, { m: at.clone().multiply(xf(o)), c: o.c });
    const c = new THREE.Color(color);
    for (const dy of [0.028, h - 0.028]) put(roundedBox(w, 0.056, d, 0.022), M.leather, { p: [0, dy, 0], c });
    put(edges(w - 0.16, h - 0.11, d - 0.16), M.gilt, { p: [0, 0.055, -0.03] });
    // the rounded spine faces the front, banded and tooled
    const spine = new THREE.CylinderGeometry(h / 2, h / 2, w, 32, 1, false, 0, PI).rotateZ(PI / 2).scale(1, 1, 0.36);
    put(paint(spine), M.leather, { p: [0, h / 2, d / 2 - 0.04], c });
    const band = paint(new THREE.TorusGeometry(h / 2, 0.022, 8, 32, PI).rotateY(-PI / 2).scale(1, 1, 0.4));
    for (const bx of [-0.4, -0.2, 0.2, 0.4]) {
      put(band, M.gold, { p: [bx * w, h / 2, d / 2 - 0.035] });
      put(band, M.burnished, { p: [bx * w + 0.07, h / 2, d / 2 - 0.04] });
    }
    const front = V(-7.35 + Math.sin(rot) * (d / 2 + 0.14), y + h / 2, 3.0 + Math.cos(rot) * (d / 2 + 0.14));
    const right = V(Math.cos(rot), 0, -Math.sin(rot));
    for (const bx of [-0.3, 0, 0.3]) {
      I.add(rosette, M.gold, front.clone().addScaledVector(right, bx * w), euler(0, rot, 0), h * 0.22);
      for (const s of [-1, 1]) I.add(innerVolute, M.burnished, front.clone().addScaledVector(right, bx * w + s * h * 0.4), euler(0, rot + (s < 0 ? PI : 0), 0), h * 1.1);
    }
    // gilt corners and clasps
    for (const sx of [-1, 1]) {
      for (const sz of [-1, 1]) {
        const corner = new THREE.Shape([[0, 0], [-0.34, 0], [-0.17, -0.07], [-0.07, -0.17], [0, -0.34]].map(([a, b]) => new THREE.Vector2(a, b)));
        const g = new THREE.ExtrudeGeometry(corner, { depth: 0.012, bevelEnabled: true, bevelThickness: 0.008, bevelSize: 0.008, bevelOffset: -0.008, bevelSegments: 1 }).rotateX(PI / 2);
        for (const dy of [h + 0.012, 0.012]) put(paint(g), M.gold, { p: [sx * (w / 2 + 0.004), dy, sz * (d / 2 + 0.004)], s: [sx, 1, sz] });
        put(smallBall, M.burnished, { p: [sx * (w / 2 - 0.09), h + 0.015, sz * (d / 2 - 0.09)], s: 0.035 });
      }
    }
    for (const cz of [-0.4, 0.4]) {
      put(roundedBox(0.02, h - 0.05, 0.14, 0.008), M.gold, { p: [w / 2 + 0.012, h / 2, cz] });
      put(roundedBox(0.2, 0.014, 0.16, 0.006), M.gold, { p: [w / 2 - 0.09, h + 0.006, cz] });
      put(smallBall, M.ruby, { p: [w / 2 + 0.028, h / 2, cz], s: [0.02, 0.045, 0.045] });
    }
    if (k === 2) {
      const e = [[-0.62, -0.46], [-0.62, 0.46], [0.62, 0.46], [0.62, -0.46]];
      const frame = sweep(e, [[0.05, 0], [0.035, 0.03], [0, 0.035], [-0.03, 0.0]], (a, b, hh) => [a, hh, b], { closed: true });
      put(frame, M.gold, { p: [0, h, 0] });
      for (let i = 0; i < 16; i++) { const a = (i / 16) * TAU; put(smallBall, M.pearl, { p: [Math.cos(a) * 0.27, h + 0.02, Math.sin(a) * 0.27], s: 0.032 }); }
      put(paint(new THREE.TorusGeometry(0.2, 0.035, 10, 40).rotateX(PI / 2)), M.burnished, { p: [0, h + 0.02, 0] });
      put(ball, M.ruby, { p: [0, h + 0.015, 0], s: [0.17, 0.11, 0.17] });
    }
    y += h;
  });
}

// ---- the illuminated manuscript ------------------------------------------------------------------
function leafPage(side, seed) {
  const W = 640, H = 1000;
  const orm = document.createElement('canvas');
  orm.width = W; orm.height = H;
  const m = orm.getContext('2d');
  m.fillStyle = 'rgb(255,226,0)'; m.fillRect(0, 0, W, H);
  const map = canvasTexture(W, H, (g) => {
    const R = rng(seed);
    const grad = g.createRadialGradient(W / 2, H / 2, 80, W / 2, H / 2, H * 0.7);
    grad.addColorStop(0, '#eadcb8'); grad.addColorStop(1, '#c4a56e');
    g.fillStyle = grad; g.fillRect(0, 0, W, H);
    for (let i = 0; i < 2600; i++) { g.fillStyle = R() < 0.5 ? '#7a5a2a14' : '#fff6d818'; g.beginPath(); g.arc(R() * W, R() * H, R() * 3, 0, TAU); g.fill(); }
    // gold is laid into both canvases, so it catches the light as metal
    const gild = (draw) => { for (const [c, col] of [[g, '#d9a43c'], [m, 'rgb(255,70,255)']]) { c.fillStyle = col; c.strokeStyle = col; c.beginPath(); draw(c); } };
    const script = (x0, x1, y, ink) => {
      g.strokeStyle = ink; g.lineCap = 'butt';
      let x = x0;
      while (x < x1 - 14) {
        const letters = 2 + Math.floor(R() * 6);
        for (let i = 0; i < letters && x < x1 - 8; i++) {
          g.lineWidth = 3.4;
          const tall = R() < 0.16 ? -9 : 0, deep = R() < 0.1 ? 8 : 0;
          g.beginPath(); g.moveTo(x, y - 12 + tall); g.lineTo(x + 2, y + deep); g.stroke();
          g.lineWidth = 1.6; g.beginPath(); g.moveTo(x, y - 11); g.lineTo(x + 6, y - 14 + R() * 5); g.moveTo(x + 2, y - R() * 5); g.lineTo(x + 7, y - 3); g.stroke();
          x += 8;
        }
        x += 9;
      }
    };
    const left = side < 0 ? 100 : 64, right = left + 470;
    g.strokeStyle = '#a3482e66'; g.lineWidth = 1.5;
    for (let y = 120; y < H - 80; y += 30) { g.beginPath(); g.moveTo(left, y + 3); g.lineTo(right, y + 3); g.stroke(); }
    if (side < 0) {
      // the great initial on its blue ground
      g.fillStyle = '#182f78'; g.fillRect(left, 108, 150, 168);
      g.strokeStyle = '#8c2618'; g.lineWidth = 5; g.strokeRect(left + 7, 115, 136, 154);
      g.strokeStyle = '#e8dcc0'; g.lineWidth = 1.4;
      for (let i = 0; i < 60; i++) { const x = left + 12 + R() * 126, y = 120 + R() * 144; g.beginPath(); g.arc(x, y, 4 + R() * 9, R() * 6, R() * 6 + 3); g.stroke(); }
      gild((c) => { c.lineWidth = 22; c.arc(left + 82, 192, 52, 0.7, TAU - 0.7); c.stroke(); c.beginPath(); c.moveTo(left + 42, 130); c.lineTo(left + 42, 256); c.stroke(); });
      for (let k = 0; k < 6; k++) script(left + 164, right, 128 + k * 30, '#241408');
      for (let k = 6; k < 27; k++) script(left, right - (k % 9 === 8 ? 180 : 0), 128 + k * 30, k % 9 === 0 ? '#8c2012' : '#241408');
    } else {
      // a ruled drawing of rooms inside rooms, then its commentary
      g.strokeStyle = '#3a2410';
      for (let i = 0; i < 7; i++) {
        const s = Math.pow(0.7, i), w = 410 * s, h = 300 * s;
        g.lineWidth = Math.max(1, 4 * s); g.strokeRect(left + 235 - w / 2, 300 - h / 2, w, h);
      }
      g.lineWidth = 1.2;
      for (const [a, b] of [[-205, -150], [205, -150], [-205, 150], [205, 150]]) { g.beginPath(); g.moveTo(left + 235 + a, 300 + b); g.lineTo(left + 235, 300); g.stroke(); }
      g.strokeStyle = '#8c2012'; for (const r of [60, 118, 176]) { g.beginPath(); g.arc(left + 235, 300, r, 0, TAU); g.stroke(); }
      gild((c) => { c.arc(left + 235, 300, 16, 0, TAU); c.fill(); });
      for (let k = 11; k < 27; k++) script(left, right - (k % 7 === 6 ? 150 : 0), 140 + k * 30, '#241408');
    }
    // the vine in the margin, with ivy leaves and gold bezants
    const mx = side < 0 ? 58 : W - 58;
    g.strokeStyle = '#2c4a1c'; g.lineWidth = 3;
    g.beginPath();
    for (let y = 70; y <= H - 60; y += 8) { const x = mx + Math.sin(y * 0.034) * 18; if (y === 70) g.moveTo(x, y); else g.lineTo(x, y); }
    for (let x = mx; side < 0 ? x < W - 90 : x > 90; x -= side * 8) g.lineTo(x, H - 60 + Math.sin(x * 0.04) * 12);
    g.stroke();
    for (let y = 90; y < H - 90; y += 46) {
      const x = mx + Math.sin(y * 0.034) * 18, s = R() < 0.5 ? -1 : 1;
      g.fillStyle = ['#1d3c8c', '#8c2012', '#2c5a24'][Math.floor(R() * 3)];
      g.beginPath(); g.ellipse(x + s * 17, y, 13, 7, s * 0.6, 0, TAU); g.fill();
      gild((c) => { c.arc(x - s * 15, y + 20, 6.5, 0, TAU); c.fill(); });
    }
  });
  const ormMap = new THREE.CanvasTexture(orm);
  ormMap.anisotropy = 8;
  return new THREE.MeshStandardMaterial({ map, roughnessMap: ormMap, metalnessMap: ormMap, roughness: 1, metalness: 1 });
}

function quill(B, M, at, q, s, tint) {
  const m = new THREE.Matrix4().compose(at, q, V(s, s, s));
  const spine = [V(0, 0, 0), V(0.02, 0.5, 0.02), V(0.08, 1.05, 0.03), V(0.2, 1.6, 0.0)];
  const curve = new THREE.CatmullRomCurve3(spine);
  B.add(paint(tube(spine, (u) => 0.022 * (1 - u * 0.85) + 0.003, 24, 7)), M.paper, { m, c: tint.clone().multiplyScalar(0.9) });
  for (const side of [-1, 1]) {
    const vane = (u, v) => {
      const p = curve.getPointAt(0.22 + 0.78 * u);
      const barb = 1 - 0.035 * Math.abs(Math.sin(u * 260 + side)) * v - 0.55 * Math.exp(-(((u - (side > 0 ? 0.37 : 0.64)) / 0.009) ** 2)) * v;
      const w = (side > 0 ? 0.17 : 0.11) * Math.pow(Math.sin(PI * (0.05 + 0.94 * u)), 0.6) * barb;
      // barbs rake up and out from the shaft, and the tip is banded dark
      const ray = 0.86 + 0.14 * Math.sin((u * 34 - v * 5) * PI);
      const band = 1 - 0.55 * smooth(0.58, 0.7, u) * (0.5 + 0.5 * Math.sin(u * 52)) - 0.3 * smooth(0.82, 1, u);
      return [p.x + side * v * w, p.y + v * w * 1.15, p.z - v * v * w * 0.45 + 0.012 * Math.sin(u * 9) * v, ray * band * (0.78 + 0.22 * v)];
    };
    for (const flip of [false, true]) B.add(surface(150, 5, vane, { flip }), M.paper, { m, c: tint });
  }
}

function manuscript(scene, B, I, M) {
  const g = new THREE.Group();
  g.position.set(-4.95, 0, 3.55);
  g.rotation.y = 0.2;
  scene.add(g);
  g.updateMatrixWorld(true);
  const at = g.matrixWorld.clone();
  const put = (geo, mat, o = {}) => B.add(geo, mat, { m: at.clone().multiply(xf(o)), c: o.c });
  put(roundedBox(2.7, 0.06, 2.14, 0.025), M.leather, { p: [0, 0.03, 0], c: new THREE.Color('#33080a') });
  const e = [[-1.35, -1.07], [-1.35, 1.07], [1.35, 1.07], [1.35, -1.07]];
  put(sweep(e, [[0.012, 0.02], [0.016, 0.045], [-0.02, 0.066], [-0.07, 0.062]], (a, b, h) => [a, h, b], { closed: true }), M.gold);
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) put(ball, M.burnished, { p: [sx * 1.27, 0.062, sz * 0.99], s: [0.055, 0.03, 0.055] });
  const lift = (x) => 0.08 + 0.1 * Math.sin(Math.min(1, x / 1.24) * PI * 0.62) * (1 - 0.38 * (x / 1.24));
  for (const side of [-1, 1]) {
    const page = new THREE.PlaneGeometry(1.24, 1.96, 30, 1).rotateX(-PI / 2);
    const p = page.attributes.position;
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i) + side * 0.62;
      p.setXYZ(i, x, lift(Math.abs(x)), p.getZ(i));
    }
    page.computeVertexNormals();
    mesh(g, page, leafPage(side, side > 0 ? 41 : 7), { cast: false });
    // fore-edge and foot of the page block, gilt
    for (let k = 0; k < 5; k++) {
      const pts = Array.from({ length: 16 }, (_, i) => { const x = (1.235 * i) / 15; return V(side * x, 0.06 + (lift(x) - 0.063) * (k / 4.2), 0.98); });
      put(paint(tube(pts, 0.0055, 30, 5)), k % 2 ? M.gilt : M.gold);
    }
  }
  put(paint(tube([V(0.03, 0.09, -0.98), V(0.07, 0.11, 0.4), V(0.12, 0.09, 1.02), V(0.22, 0.01, 1.28)], 0.024, 28, 6)), M.velvet);
  // a quill laid across the right-hand page
  quill(B, M, V(-4.05, 0.25, 4.25), euler(-PI / 2, 0, 0.95, 'ZXY').premultiply(euler(0, 0.1, 0)), 1.05, new THREE.Color('#fff4dc'));
}

// ---- laurel in a marble vase -----------------------------------------------------------------------
function laurel(B, I, M) {
  const x = 7.25, z = -0.6, S = { p: [x, 0, z] };
  B.add(roundedBox(1.16, 0.14, 1.16, 0.04), M.nero, { p: [x, 0.07, z] });
  B.add(turned([[0.46, 0.14], [0.46, 0.2], [0.3, 0.27], [0.2, 0.37], [0.24, 0.44]], 48), M.gold, S);
  B.add(turned([[0.22, 0.43], [0.5, 0.52], [0.62, 0.68], [0.64, 0.84]], 120, { radial: (t, r, y) => r * (1 + 0.07 * (Math.pow(Math.abs(Math.sin(t * 11)), 0.5) - 0.6) * smooth(0.45, 0.55, y)), shade: (t) => 0.7 + 0.3 * Math.pow(Math.abs(Math.sin(t * 11)), 0.4) }), M.white, { ...S, uv: 'keep' });
  B.add(turned([[0.64, 0.84], [0.68, 0.87], [0.62, 0.92], [0.6, 1.14], [0.68, 1.3], [0.8, 1.37], [0.81, 1.43], [0.72, 1.45], [0.66, 1.4], [0.62, 1.32], [0.57, 1.2]], 64), M.white, { ...S, uv: 'keep' });
  // dark earth sits well below the lip, strewn with grit
  const earth = new THREE.Color('#1c0f06');
  B.add(turned([[0.625, 1.28], [0.42, 1.325], [0.001, 1.35]], 48), M.leather, { ...S, c: earth });
  const G = rng(62);
  for (let i = 0; i < 150; i++) { const a = G() * TAU, r = Math.sqrt(G()) * 0.58; I.add(smallBall, M.leather, V(x + Math.cos(a) * r, 1.355 - r * r * 0.18, z + Math.sin(a) * r), null, 0.014 + G() * 0.022, new THREE.Color(i % 5 ? '#2a170a' : '#6a4a2c')); }
  for (const [y, r] of [[0.855, 0.67], [1.415, 0.805]]) B.add(paint(new THREE.TorusGeometry(r, 0.028, 8, 80).rotateX(PI / 2)), M.burnished, { p: [x, y, z] });
  for (let i = 0; i < 12; i++) { const a = (i / 12) * TAU; I.add(highLeaf, M.gold, V(x + Math.sin(a) * 0.63, 0.92, z + Math.cos(a) * 0.63), euler(0, a, 0, 'YXZ'), 0.33); }
  for (const s of [-1, 1]) {
    B.add(paint(tube([V(x + s * 0.62, 0.9, z), V(x + s * 0.88, 0.95, z), V(x + s * 0.92, 1.22, z), V(x + s * 0.76, 1.34, z)], 0.05, 24, 10)), M.gold, {});
  }
  const R = rng(61);
  for (let t = 0; t < 22; t++) {
    const a = t * 2.4 + R() * 0.5, k = t / 22;
    const reach = (0.2 + 0.72 * (1 - k * k)) * (0.75 + R() * 0.4), rise = 2.0 + k * 1.75 + R() * 0.3;
    const pts = [V(x, 1.33, z), V(x + Math.cos(a) * reach * 0.34, 1.33 + (rise - 1.33) * 0.66, z + Math.sin(a) * reach * 0.34), V(x + Math.cos(a) * reach, rise, z + Math.sin(a) * reach)];
    const curve = new THREE.CatmullRomCurve3(pts);
    B.add(paint(tube(pts, (u) => 0.022 - 0.016 * u, 18, 6)), M.gilt, {});
    for (let i = 0; i < 20; i++) {
      const u = 0.18 + (i / 19) * 0.82, p = curve.getPointAt(u), tan = curve.getTangentAt(u);
      const side = new THREE.Vector3().crossVectors(tan, UP).normalize();
      const spin = i * 2.2 + t;
      const out = side.clone().applyAxisAngle(tan, spin);
      const dir = tan.clone().multiplyScalar(i === 19 ? 1 : 0.62).addScaledVector(out, i === 19 ? 0 : 0.8).normalize();
      const normal = UP.clone().addScaledVector(dir, -dir.y).normalize();
      const right = new THREE.Vector3().crossVectors(normal, dir).normalize();
      I.add(leaf, i % 5 === 0 ? M.burnished : i % 3 === 0 ? M.gilt : M.gold, p, basis(right, new THREE.Vector3().crossVectors(dir, right), dir).multiply(euler(0, 0, (R() - 0.5) * 1.1)), 0.34 + R() * 0.17 - u * 0.06);
      if (i % 7 === 3) for (let b = 0; b < 3; b++) I.add(smallBall, M.burnished, p.clone().add(V((R() - 0.5) * 0.09, -0.05 - R() * 0.05, (R() - 0.5) * 0.09)), null, 0.028);
    }
  }
}

// ---- candelabra --------------------------------------------------------------------------------
function candelabrum(B, I, M, flames, x, z, seed) {
  B.add(turned([[0.52, 0], [0.54, 0.08], [0.4, 0.14], [0.24, 0.24], [0.14, 0.45], [0.22, 0.62], [0.24, 0.76], [0.12, 0.96], [0.08, 1.2], [0.075, 2.3], [0.17, 2.45], [0.08, 2.6], [0.07, 3.1], [0.16, 3.22], [0.1, 3.34], [0.001, 3.36]], 32), M.gold, { p: [x, 0, z] });
  for (let i = 0; i < 3; i++) {
    const a = (i / 3) * TAU + 0.4;
    I.add(innerVolute, M.burnished, V(x + Math.sin(a) * 0.52, 0.2, z + Math.cos(a) * 0.52), euler(0, a - PI / 2, 0), 1.3);
    I.add(highLeaf, M.gold, V(x + Math.sin(a) * 0.4, 0.2, z + Math.cos(a) * 0.4), euler(-0.4, a, 0, 'YXZ'), 0.6);
  }
  for (const [y, s] of [[0.66, 0.42], [1.2, 0.5], [2.45, 0.36]]) for (let i = 0; i < 7; i++) { const a = (i / 7) * TAU; I.add(lowLeaf, M.burnished, V(x + Math.sin(a) * 0.08, y, z + Math.cos(a) * 0.08), euler(0.25, a, 0, 'YXZ'), s); }
  const cup = turned([[0.04, 0], [0.15, 0.06], [0.17, 0.1], [0.07, 0.12]], 18);
  const stand = (cx, cy, h, k) => {
    B.add(cup, M.burnished, { p: [cx, cy, z] });
    for (let i = 0; i < 8; i++) { const a = (i / 8) * TAU; I.add(smallBall, M.pearl, V(cx + Math.sin(a) * 0.15, cy + 0.04 - 0.07, z + Math.cos(a) * 0.15), null, 0.02); }
    candle(B, I, M, flames, cx, cy + 0.11, z, h, 0.065, seed + k);
  };
  stand(x, 3.34, 0.85, 0);
  let k = 1;
  for (const s of [-1, 1]) {
    for (const [span, y0, y1, h] of [[0.52, 2.55, 3.18, 0.68], [0.98, 2.3, 2.98, 0.56]]) {
      const pts = [V(x, y0, z), V(x + s * span * 0.5, y0 - 0.22, z), V(x + s * span, y0 + 0.08, z), V(x + s * span, y1, z)];
      B.add(paint(tube(pts, 0.036, 32, 8)), M.gold, {});
      I.add(innerVolute, M.burnished, V(x + s * span * 0.5, y0 - 0.1, z), euler(0, s < 0 ? PI : 0, 0), 0.85);
      stand(x + s * span, y1, h, k++);
    }
  }
}

// ---- small treasures --------------------------------------------------------------------------------
function hourglass(B, I, M) {
  const x = -2.75, z = 0.7, S = { p: [x, 0, z] };
  for (const [y0, y1] of [[0, 0.1], [1.04, 1.14]]) B.add(turned([[0.001, y0], [0.37, y0], [0.4, y0 + 0.025], [0.37, y0 + 0.05], [0.39, y1 - 0.02], [0.35, y1], [0.001, y1]], 48), M.gold, S);
  for (let k = 0; k < 3; k++) {
    const a = (k / 3) * TAU + 0.5, cx = x + Math.sin(a) * 0.3, cz = z + Math.cos(a) * 0.3;
    for (const phase of [0, PI]) B.add(paint(tube(Array.from({ length: 28 }, (_, i) => V(cx + Math.cos(phase + i * 0.55) * 0.022, 0.1 + (i / 27) * 0.94, cz + Math.sin(phase + i * 0.55) * 0.022)), 0.016, 54, 6)), M.burnished, {});
    I.add(ball, M.burnished, V(cx, 1.17, cz), null, 0.035);
  }
  B.add(turned([[0.2, 0.1], [0.25, 0.18], [0.24, 0.32], [0.13, 0.48], [0.035, 0.55], [0.035, 0.59], [0.13, 0.66], [0.24, 0.82], [0.25, 0.96], [0.2, 1.04]], 36), M.glass, { ...S, cast: false });
  B.add(turned([[0.001, 0.105], [0.22, 0.11], [0.2, 0.17], [0.09, 0.27], [0.001, 0.33]], 32), M.giallo, { ...S, tile: 0.8 });
  B.add(turned([[0.001, 0.57], [0.035, 0.6], [0.12, 0.68], [0.18, 0.77], [0.001, 0.74]], 32), M.giallo, { ...S, tile: 0.8 });
  B.add(paint(new THREE.CylinderGeometry(0.005, 0.005, 0.26, 5)), M.giallo, { p: [x, 0.44, z], cast: false });
}

function treasures(B, I, M) {
  const R = rng(83);
  hourglass(B, I, M);
  // a jewel casket with its pearls running out
  const cx = -1.75, cz = 0.42;
  B.add(roundedBox(0.7, 0.24, 0.46, 0.035), M.gold, { p: [cx, 0.17, cz] });
  B.add(paint(new THREE.CylinderGeometry(0.23, 0.23, 0.7, 32, 1, false, 0, PI).rotateZ(PI / 2).scale(1, 0.6, 1)), M.lapis, { p: [cx, 0.29, cz] });
  for (const dx of [-0.34, -0.12, 0.12, 0.34]) B.add(paint(new THREE.TorusGeometry(0.235, 0.016, 8, 32, PI).rotateY(-PI / 2).scale(1, 0.6, 1)), M.burnished, { p: [cx + dx, 0.29, cz] });
  B.add(roundedBox(0.74, 0.04, 0.5, 0.015), M.burnished, { p: [cx, 0.29, cz] });
  for (const dx of [-0.3, 0.3]) for (const dz of [-0.18, 0.18]) I.add(ball, M.burnished, V(cx + dx, 0.035, cz + dz), null, 0.045);
  for (const dx of [-0.21, 0, 0.21]) { I.add(rosette, M.burnished, V(cx + dx, 0.17, cz + 0.235), null, 0.075); I.add(smallBall, M.ruby, V(cx + dx, 0.17, cz + 0.265), null, 0.025); }
  const strand = (pts, size) => {
    const c = new THREE.CatmullRomCurve3(pts), n = Math.round(c.getLength() / (size * 1.95));
    for (let i = 0; i <= n; i++) I.add(ball, M.pearl, c.getPointAt(i / n), null, size);
  };
  strand([V(cx + 0.2, 0.28, cz + 0.2), V(cx + 0.38, 0.12, cz + 0.34), V(cx + 0.62, 0.035, cz + 0.42), V(cx + 0.4, 0.035, cz + 0.62), V(cx + 0.02, 0.035, cz + 0.5), V(cx + 0.14, 0.035, cz + 0.82)], 0.033);
  strand([V(2.55, 0.045, 4.55), V(3.1, 0.045, 4.35), V(3.5, 0.045, 4.75), V(3.0, 0.045, 5.05), V(2.2, 0.045, 4.9), V(2.0, 0.045, 5.12), V(2.5, 0.045, 5.2)], 0.044);
  // a reading glass
  const gx = -3.9, gz = 0.92;
  B.add(paint(new THREE.TorusGeometry(0.36, 0.035, 12, 56).rotateX(PI / 2)), M.gold, { p: [gx, 0.06, gz] });
  B.add(paint(new THREE.TorusGeometry(0.4, 0.012, 8, 56).rotateX(PI / 2)), M.burnished, { p: [gx, 0.06, gz] });
  B.add(paint(new THREE.SphereGeometry(0.35, 40, 12).scale(1, 0.1, 1)), M.glass, { p: [gx, 0.06, gz], cast: false });
  for (let i = 0; i < 30; i++) { const a = (i / 30) * TAU; I.add(smallBall, M.pearl, V(gx + Math.cos(a) * 0.38, 0.087, gz + Math.sin(a) * 0.38), null, 0.016); }
  B.add(turned([[0.045, 0], [0.065, 0.05], [0.04, 0.1], [0.05, 0.2], [0.065, 0.5], [0.045, 0.66], [0.075, 0.72], [0.06, 0.8], [0.001, 0.83]], 24), M.nero, { m: new THREE.Matrix4().compose(V(gx - 0.28, 0.06, gz + 0.28), new THREE.Quaternion().setFromUnitVectors(UP, V(-0.707, 0, 0.707)), V(1, 1, 1)) });
  // an astrolabe
  const ax = 2.55, az = 0.86;
  B.add(turned([[0.001, 0], [0.4, 0], [0.42, 0.03], [0.4, 0.07], [0.36, 0.055], [0.001, 0.055]], 64), M.gold, { p: [ax, 0, az] });
  for (const [r, dx, dz] of [[0.31, 0, 0], [0.2, 0.06, -0.04], [0.13, -0.1, 0.08], [0.06, 0, 0]]) B.add(paint(new THREE.TorusGeometry(r, 0.009, 6, 56).rotateX(PI / 2)), M.burnished, { p: [ax + dx, 0.07, az + dz] });
  for (let i = 0; i < 48; i++) { const a = (i / 48) * TAU; I.add(block, M.burnished, V(ax + Math.cos(a) * 0.355, 0.066, az + Math.sin(a) * 0.355), euler(0, -a, 0), [i % 4 ? 0.02 : 0.045, 0.012, 0.008]); }
  B.add(roundedBox(0.82, 0.016, 0.045, 0.006), M.burnished, { p: [ax, 0.086, az], r: [0, 0.6, 0] });
  B.add(paint(new THREE.CylinderGeometry(0.03, 0.03, 0.05, 20)), M.gold, { p: [ax, 0.09, az] });
  B.add(paint(new THREE.TorusGeometry(0.08, 0.017, 8, 32).rotateX(PI / 2)), M.gold, { p: [ax, 0.035, az - 0.49] });
  // coins, some stacked
  const coin = turned([[0.001, 0], [0.13, 0], [0.135, 0.012], [0.13, 0.026], [0.112, 0.028], [0.106, 0.019], [0.05, 0.02], [0.04, 0.03], [0.001, 0.032]], 28);
  const stacks = [[-3.1, 4.95, 6], [-2.75, 5.07, 3], [1.35, 4.5, 4]];
  for (const [sx, sz, n] of stacks) for (let i = 0; i < n; i++) I.add(coin, i % 2 ? M.gold : M.burnished, V(sx + (R() - 0.5) * 0.04, i * 0.03, sz + (R() - 0.5) * 0.04), euler(0, R() * 6, 0), 1);
  for (let i = 0; i < 34; i++) {
    const px = -3.3 + R() * 5.3, pz = 4.3 + R() * 0.85;
    I.add(coin, i % 3 ? M.gold : M.gilt, V(px, 0.002 + R() * 0.006, pz), euler((R() - 0.5) * 0.08, R() * 6, (R() - 0.5) * 0.08), 0.62 + R() * 0.35);
  }
  // fallen rose petals
  const petal = (back) => (s, u) => {
    const v = s * 2 - 1, half = 0.5 * Math.pow(Math.sin(PI * (0.08 + 0.84 * u)), 0.6);
    return [v * half, 0.34 * v * v + 0.3 * u * u * u + 0.06 * Math.sin(v * 7 + u * 3) * u - (back ? 0.01 : 0), u - 0.5, 0.55 + 0.45 * u + 0.25 * v * v];
  };
  const rose = merge([{ geo: surface(8, 8, petal(false), { flip: true }) }, { geo: surface(8, 8, petal(true)) }]);
  for (const [px, pz, py] of [[-1.7, 4.55, 0], [-1.15, 4.8, 0], [-1.95, 5.05, 0], [0.45, 4.85, 0], [2.05, 4.35, 0], [4.35, 4.7, 0], [5.25, 4.15, 0], [3.65, 5.05, 0], [-6.1, 4.75, 0], [-3.55, 4.95, 0], [5.9, 1.9, 0], [2.7, 1.45, 0], [4.15, 3.65, 0.0], [-0.4, 0.75, 0]]) {
    I.add(rose, M.velvet, V(px, 0.012 + py, pz), euler((R() - 0.5) * 0.25, R() * 6, (R() - 0.5) * 0.25), [0.2 + R() * 0.09, 0.2, 0.22 + R() * 0.09]);
  }
  // a sealed scroll
  const roll = (u, v) => { const th = v * TAU * 2.4, r = 0.11 - 0.02 * v + 0.002 * Math.sin(u * 30); return [(u - 0.5) * 1.35 + 0.012 * Math.sin(th * 2) * (u > 0.5 ? 1 : -1) * Math.abs(u - 0.5), 0.11 + Math.sin(th) * r, Math.cos(th) * r]; };
  const m = new THREE.Matrix4().compose(V(5.45, 0, 4.72), euler(0, 0.38, 0), V(1, 1, 1));
  B.add(surface(30, 90, roll), M.paper, { m });
  B.add(turned([[0.001, -0.84], [0.05, -0.82], [0.07, -0.77], [0.035, -0.73], [0.03, 0.73], [0.07, 0.77], [0.05, 0.82], [0.001, 0.84]], 18), M.burnished, { m: m.clone().multiply(xf({ p: [0, 0.11, 0], r: [0, 0, -PI / 2] })) });
  B.add(paint(new THREE.TorusGeometry(0.116, 0.02, 8, 40).rotateY(PI / 2)), M.velvet, { m: m.clone().multiply(xf({ p: [0.05, 0.11, 0] })) });
  B.add(paint(new THREE.CylinderGeometry(0.1, 0.11, 0.03, 24)), M.ruby, { m: m.clone().multiply(xf({ p: [0.05, 0.225, 0.04], r: [0.35, 0, 0] })) });
}

function quillUrn(B, I, M) {
  const x = 6.75, z = 3.4, S = { p: [x, 0, z] };
  B.add(turned([[0.001, 0], [0.38, 0], [0.4, 0.06], [0.2, 0.13], [0.14, 0.24], [0.2, 0.3], [0.38, 0.4], [0.46, 0.56]], 96, { radial: (t, r, y) => r * (1 + 0.075 * (Math.abs(Math.sin(t * 9)) - 0.55) * smooth(0.28, 0.4, y)) }), M.gold, S);
  B.add(turned([[0.46, 0.56], [0.43, 0.6], [0.44, 0.86], [0.52, 0.98], [0.53, 1.03], [0.47, 1.045], [0.43, 1.0], [0.4, 0.84]], 64), M.alabaster, { ...S, uv: 'keep' });
  B.add(turned([[0.415, 0.9], [0.001, 0.9]], 48), M.nero, { ...S, c: new THREE.Color('#3a3230') });
  for (const [y, r] of [[0.575, 0.46], [1.025, 0.525]]) B.add(paint(new THREE.TorusGeometry(r, 0.022, 8, 64).rotateX(PI / 2)), M.burnished, { p: [x, y, z] });
  for (let i = 0; i < 10; i++) { const a = (i / 10) * TAU; I.add(lowLeaf, M.burnished, V(x + Math.sin(a) * 0.43, 0.59, z + Math.cos(a) * 0.43), euler(0.05, a, 0, 'YXZ'), 0.27); }
  const tints = ['#f4ead4', '#b98d4e', '#ffffff', '#8c5a34'];
  for (let i = 0; i < 4; i++) {
    const a = i * 1.62 + 0.4;
    const q = euler(Math.sin(a) * 0.3, a * 1.4, -Math.cos(a) * 0.3);
    quill(B, M, V(x + Math.cos(a) * 0.1, 0.75, z + Math.sin(a) * 0.1), q, 1.0 + (i % 3) * 0.13, new THREE.Color(tints[i]));
  }
}

export function buildProps(scene, B, I, M, flames) {
  const lampAt = obelisk(B, I, M);
  basin(scene, B, I, M);
  codices(B, I, M);
  manuscript(scene, B, I, M);
  quillUrn(B, I, M);
  laurel(B, I, M);
  candelabrum(B, I, M, flames, -5.15, -1.75, 10);
  candelabrum(B, I, M, flames, 5.7, -1.8, 20);
  treasures(B, I, M);
  return { lampAt };
}
