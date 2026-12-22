// Cranes, small birds, deer, cats, koi and butterflies: skinned on the same rig as the people.
import { SB } from './skinbuilder.js';
import { mat, mul, trs, mix, smooth, pulse, frac, noise1, TAU } from './math.js';

// ---------- geometry ----------
/** A feathered wing surface from inner to outer x, split into the arm part and the fingered hand part. */
function wing(sb, lod, side, k, { span, chord, tipDark, darkTrail }) {
  const b1 = side > 0 ? 1 : 3, b2 = side > 0 ? 2 : 4;
  const nx = lod ? 4 : 10, nz = lod ? 2 : 4;
  const x0 = 0.09 * k, x1 = 0.6 * k * span, x2 = 1.18 * k * span;
  const part = (from, to, bone, rootBlend) => {
    const rows = [];
    for (let j = 0; j <= nz; j++) {
      const v = j / nz;
      const row = [];
      for (let i = 0; i <= nx; i++) {
        const u = i / nx, x = mix(from, to, u);
        const s = (x - x0) / (x2 - x0);
        const lead = (0.17 - 0.12 * s * s) * k * chord, trail = (-0.22 + 0.1 * Math.pow(s, 1.6)) * k * chord;
        const z = mix(lead, trail, v);
        const y = 0.03 * k + 0.035 * k * Math.sin(Math.PI * Math.min(1, v * 1.4)) * (1 - s * 0.6);
        const w = rootBlend && i === 0 ? [[0, 0.6], [bone, 0.4]] : [[bone, 1]];
        const dark = (darkTrail && v > 0.72 && s < 0.62) || (tipDark && s > 0.86);
        row.push(sb.vert([side * x, y, z], w, 1, x, z, dark ? 0.06 : 1 - 0.12 * v));
      }
      rows.push(row);
    }
    for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) sb.quad(rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]);
  };
  part(x0, x1, b1, true);
  part(x1, x2 * 0.9, b2, false);
  // spread primaries
  const nf = lod ? 3 : 6;
  for (let f = 0; f < nf; f++) {
    const q = f / (nf - 1);
    const z0 = mix(0.05, -0.12, q) * k * chord, bx = x2 * (0.88 - 0.05 * q);
    const tx = x2 * (1.04 - 0.14 * q * q), tz = z0 - (0.02 + 0.16 * q) * k;
    const w = 0.032 * k * (lod ? 1.7 : 1);
    const t = tipDark ? 0.05 : 0.9;
    const p0 = sb.vert([side * bx, 0.03 * k, z0 + w], b2, 1, bx, z0, t), p1 = sb.vert([side * bx, 0.03 * k, z0 - w], b2, 1, bx, z0, t);
    const p2 = sb.vert([side * tx, 0.028 * k, tz - w * 0.35], b2, 1, tx, tz, t), p3 = sb.vert([side * tx, 0.028 * k, tz + w * 0.5], b2, 1, tx, tz, t);
    sb.quad(p0, p3, p2, p1);
  }
}

/** A bird in flight. crane: long neck and trailing legs, black secondaries, red crown. */
function buildBird(lod, { k = 1, crane = true, span = 1, chord = 1 } = {}) {
  const sb = new SB();
  const n = lod ? 6 : 14;
  sb.blob([0, 0, -0.02 * k], [0.115 * k, 0.11 * k, 0.33 * k], n, lod ? 5 : 10, 0, 1);
  wing(sb, lod, 1, k, { span, chord, tipDark: !crane, darkTrail: crane });
  wing(sb, lod, -1, k, { span, chord, tipDark: !crane, darkTrail: crane });
  const nz = crane ? 0.8 : 0.3;
  if (crane) {
    sb.tube([[0, 0.01 * k, 0.24 * k], [0, 0.04 * k, 0.42 * k], [0, 0.055 * k, 0.62 * k], [0, 0.065 * k, 0.8 * k]], (i) => [0.075, 0.04, 0.03, 0.028][i] * k, lod ? 5 : 9, (i) => (i === 0 ? 0 : i === 1 ? [[0, 0.4], [5, 0.6]] : i === 2 ? 5 : 6), 7, {});
  }
  sb.blob([0, 0.07 * k, nz * k + 0.04 * k], [0.04 * k, 0.04 * k, 0.065 * k], lod ? 6 : 10, lod ? 4 : 7, crane ? 6 : 0, 1);
  sb.tube([[0, 0.066 * k, (nz + 0.09) * k], [0, 0.056 * k, (nz + (crane ? 0.27 : 0.16)) * k]], (i) => [0.018, 0.002][i] * k, lod ? 4 : 6, crane ? 6 : 0, 9);
  if (!lod) {
    if (crane) sb.blob([0, 0.106 * k, (nz + 0.035) * k], [0.022 * k, 0.012 * k, 0.04 * k], 8, 5, 6, 8);
    for (const s of [1, -1]) sb.blob([s * 0.034 * k, 0.078 * k, (nz + 0.065) * k], [0.008 * k, 0.008 * k, 0.008 * k], 6, 4, crane ? 6 : 0, 7);
  }
  // tail fan
  const a = sb.vert([0, 0.015 * k, -0.27 * k], 7, crane ? 7 : 1, 0, 0), b = sb.vert([0.13 * k, 0.0, -0.52 * k], 7, crane ? 7 : 1, 0.1, 0), c = sb.vert([0, 0.01 * k, -0.57 * k], 7, crane ? 7 : 1, 0, 0.1), d = sb.vert([-0.13 * k, 0.0, -0.52 * k], 7, crane ? 7 : 1, -0.1, 0);
  sb.tri(a, b, c); sb.tri(a, c, d);
  if (crane) for (const s of [1, -1]) sb.tube([[s * 0.04 * k, -0.07 * k, -0.2 * k], [s * 0.045 * k, -0.07 * k, -0.7 * k], [s * 0.05 * k, -0.075 * k, -0.95 * k]], (i) => [0.014, 0.01, 0.006][i] * k, 4, 0, 5, { cap1: true });
  const J = [[0, 0, 0], [0.09 * k, 0.03 * k, 0], [0.6 * k * span, 0.03 * k, 0], [-0.09 * k, 0.03 * k, 0], [-0.6 * k * span, 0.03 * k, 0], [0, 0.03 * k, 0.3 * k], [0, 0.06 * k, nz * k], [0, 0, -0.3 * k]];
  return { geo: sb.build(), J };
}

/** A red-crowned crane wading. Bones: body, neck low, neck high, head, wings, legs. */
const CRANE_J = [[0, 0.8, 0], [0, 0.88, 0.2], [0, 1.08, 0.29], [0, 1.28, 0.27], [0.1, 0.88, 0.1], [-0.1, 0.88, 0.1], [0.065, 0.72, -0.02], [0.065, 0.38, 0.03], [-0.065, 0.72, -0.02], [-0.065, 0.38, 0.03]];
function buildStandingCrane(lod) {
  const sb = new SB();
  const n = lod ? 7 : 18;
  sb.blob([0, 0.82, -0.02], [0.15, 0.17, 0.31], n, lod ? 6 : 12, 0, 1, 1, { shape: (x, y, z) => [x, y + (z < 0 ? -z * 0.12 : z * 0.25), z] });
  // the black bustle of tertials
  sb.blob([0, 0.84, -0.29], [0.11, 0.1, 0.19], n, lod ? 4 : 8, 0, 7, 1, { shape: (x, y, z) => [x * (1 + z * 0.35), y + z * 0.5, z] });
  for (const s of [1, -1]) sb.blob([s * 0.125, 0.83, -0.04], [0.045, 0.13, 0.27], lod ? 6 : 12, lod ? 4 : 8, s > 0 ? 4 : 5, 1, 1, { shape: (x, y, z) => [x, y + z * 0.2, z] });
  // a white foot to the neck, black above it, then a white head with a black face and the red crown:
  // the pale head is what reads against dark water
  const neck = [[0, 0.84, 0.17], [0, 0.93, 0.26], [0, 1.02, 0.29], [0, 1.1, 0.29], [0, 1.2, 0.27], [0, 1.29, 0.27]];
  const skinOf = [[[0, 1]], [[1, 1]], [[1, 0.6], [2, 0.4]], [[2, 1]], [[2, 0.7], [3, 0.3]], [[3, 1]]];
  sb.tube(neck.slice(0, 3), (i) => [0.092, 0.058, 0.047][i], lod ? 5 : 10, (i) => skinOf[i], 0);
  sb.tube(neck.slice(2), (i) => [0.047, 0.043, 0.04, 0.043][i], lod ? 5 : 10, (i) => skinOf[i + 2], 7);
  sb.blob([0, 1.318, 0.29], [0.058, 0.058, 0.084], lod ? 6 : 12, lod ? 4 : 8, 3, 0);
  sb.blob([0, 1.308, 0.338], [0.045, 0.042, 0.044], lod ? 5 : 10, lod ? 3 : 7, 3, 7);
  sb.tube([[0, 1.31, 0.36], [0, 1.292, 0.46], [0, 1.272, 0.555]], (i) => [0.027, 0.016, 0.003][i], lod ? 4 : 7, 3, 9);
  sb.blob([0, 1.372, 0.29], [0.036, 0.022, 0.056], lod ? 5 : 8, lod ? 3 : 5, 3, 8);
  if (!lod) for (const s of [1, -1]) sb.blob([s * 0.048, 1.33, 0.335], [0.009, 0.009, 0.009], 6, 4, 3, 6);
  for (const [s, up, lo] of [[1, 6, 7], [-1, 8, 9]]) {
    sb.tube([[s * 0.065, 0.74, -0.02], [s * 0.065, 0.55, 0.005], [s * 0.065, 0.38, 0.03]], (i) => [0.028, 0.012, 0.014][i], lod ? 4 : 7, up, 5);
    sb.tube([[s * 0.065, 0.38, 0.03], [s * 0.065, 0.19, 0.01], [s * 0.065, 0.015, 0.0]], (i) => [0.013, 0.01, 0.011][i], lod ? 4 : 7, lo, 5);
    if (!lod) for (const dx of [-0.05, 0, 0.05]) sb.tube([[s * 0.065, 0.015, 0], [s * 0.065 + dx, 0.008, 0.09 - Math.abs(dx) * 0.4]], 0.007, 4, lo, 5);
  }
  return { geo: sb.build(), J: CRANE_J };
}

const DEER_J = [[0, 0.78, 0], [0, 0.86, 0.34], [0, 1.18, 0.55], [0.12, 0.72, 0.28], [0.12, 0.38, 0.29], [-0.12, 0.72, 0.28], [-0.12, 0.38, 0.29], [0.13, 0.76, -0.34], [0.13, 0.43, -0.44], [-0.13, 0.76, -0.34], [-0.13, 0.43, -0.44], [0, 0.86, -0.48]];
function buildDeer(lod, antlers) {
  const sb = new SB();
  const n = lod ? 8 : 20;
  // body with a pale belly
  sb.shell(n, lod ? 7 : 16, (a, b) => {
    const lat = -Math.PI / 2 + b * Math.PI, lon = a * TAU;
    let x = Math.cos(lat) * Math.sin(lon), y = Math.sin(lat), z = Math.cos(lat) * Math.cos(lon);
    const deep = 1 + 0.1 * smooth(0, 0.8, z) - 0.06 * (1 - Math.abs(z));
    const p = [x * 0.195 * (1 - 0.1 * Math.max(0, z)), 0.775 + y * 0.215 * deep + 0.03 * smooth(0.2, -0.8, z) * Math.max(0, y), -0.03 + z * 0.47];
    const belly = smooth(-0.45, -0.75, y);
    return { p, b: 0, s: 1, u: lon * 0.2, v: p[1], t: [1 + belly * 1.1, 1 + belly * 1.25, 1 + belly * 1.4] };
  });
  sb.tube([[0, 0.8, 0.27], [0, 0.93, 0.4], [0, 1.06, 0.48], [0, 1.2, 0.56]], (i) => [[0.12, 0.15], [0.085, 0.1], [0.065, 0.078], [0.062, 0.07]][i], lod ? 7 : 14, (i) => [[[0, 0.8], [1, 0.2]], [[0, 0.3], [1, 0.7]], [[1, 0.8], [2, 0.2]], [[2, 1]]][i], 1);
  sb.blob([0, 1.23, 0.6], [0.082, 0.085, 0.11], lod ? 7 : 16, lod ? 5 : 11, 2, 0);
  sb.tube([[0, 1.225, 0.66], [0, 1.195, 0.74], [0, 1.18, 0.8]], (i) => [0.055, 0.04, 0.026][i], lod ? 6 : 12, 2, 0);
  sb.blob([0, 1.182, 0.81], [0.027, 0.024, 0.022], 8, 6, 2, 7);
  for (const s of [1, -1]) {
    sb.blob([s * 0.066, 1.255, 0.655], [0.014, 0.016, 0.016], 8, 6, 2, 7);
    sb.tube([[s * 0.055, 1.29, 0.57], [s * 0.11, 1.35, 0.545], [s * 0.165, 1.385, 0.53]], (i) => [[0.02, 0.012], [0.038, 0.016], [0.004, 0.003]][i], lod ? 5 : 9, 2, 1);
    if (!lod) sb.tube([[s * 0.075, 1.315, 0.57], [s * 0.115, 1.352, 0.557], [s * 0.145, 1.372, 0.546]], (i) => [[0.008, 0.006], [0.02, 0.006], [0.002, 0.002]][i], 6, 2, 8);
    if (antlers) {
      sb.tube([[s * 0.035, 1.3, 0.6], [s * 0.09, 1.42, 0.55], [s * 0.13, 1.55, 0.54], [s * 0.12, 1.66, 0.59]], (i) => [0.018, 0.015, 0.012, 0.004][i], lod ? 4 : 7, 2, 4, { cap1: true });
      sb.tube([[s * 0.08, 1.4, 0.56], [s * 0.07, 1.48, 0.66]], (i) => [0.012, 0.003][i], 4, 2, 4);
      sb.tube([[s * 0.127, 1.53, 0.54], [s * 0.2, 1.62, 0.52]], (i) => [0.011, 0.003][i], 4, 2, 4);
    }
    // legs
    const front = s > 0 ? [3, 4] : [5, 6], back = s > 0 ? [7, 8] : [9, 10];
    sb.blob([s * 0.082, 0.715, 0.265], [0.072, 0.15, 0.11], lod ? 6 : 12, lod ? 4 : 8, [[0, 0.6], [front[0], 0.4]], 1);
    sb.tube([[s * 0.09, 0.71, 0.27], [s * 0.12, 0.6, 0.29], [s * 0.12, 0.38, 0.29]], (i) => [0.052, 0.043, 0.028][i], lod ? 5 : 10, (i) => (i === 0 ? [[0, 0.5], [front[0], 0.5]] : front[0]), 1);
    sb.tube([[s * 0.12, 0.38, 0.29], [s * 0.12, 0.2, 0.29], [s * 0.12, 0.05, 0.3]], (i) => [0.029, 0.019, 0.022][i], lod ? 5 : 8, front[1], 1);
    sb.blob([s * 0.12, 0.028, 0.31], [0.026, 0.028, 0.036], 8, 5, front[1], 7);
    sb.blob([s * 0.092, 0.73, -0.31], [0.092, 0.17, 0.15], lod ? 6 : 12, lod ? 4 : 8, [[0, 0.65], [back[0], 0.35]], 1);
    sb.tube([[s * 0.1, 0.72, -0.32], [s * 0.135, 0.6, -0.34], [s * 0.13, 0.43, -0.44]], (i) => [0.065, 0.052, 0.028][i], lod ? 5 : 10, (i) => (i === 0 ? [[0, 0.5], [back[0], 0.5]] : back[0]), 1);
    sb.tube([[s * 0.13, 0.43, -0.44], [s * 0.13, 0.24, -0.4], [s * 0.13, 0.05, -0.37]], (i) => [0.029, 0.019, 0.022][i], lod ? 5 : 8, back[1], 1);
    sb.blob([s * 0.13, 0.028, -0.36], [0.026, 0.028, 0.036], 8, 5, back[1], 7);
  }
  sb.blob([0, 0.86, -0.485], [0.052, 0.085, 0.04], lod ? 6 : 10, lod ? 4 : 7, 11, 3);
  sb.blob([0, 0.8, -0.455], [0.11, 0.11, 0.04], lod ? 6 : 12, lod ? 4 : 7, 0, 3);
  return { geo: sb.build(), J: DEER_J };
}

const CAT_J = [[0, 0.02, 0], [0, 0.33, 0.09], [0, 0.07, -0.16], [0.02, 0.05, -0.29], [0.05, 0.045, -0.4]];
function buildCat(lod) {
  const sb = new SB();
  const n = lod ? 7 : 16;
  sb.blob([0, 0.12, -0.055], [0.102, 0.12, 0.135], n, lod ? 5 : 11, 0, 1);
  sb.blob([0, 0.2, 0.035], [0.075, 0.13, 0.082], n, lod ? 5 : 11, 0, 1);
  for (const s of [1, -1]) {
    sb.tube([[s * 0.036, 0.2, 0.055], [s * 0.042, 0.11, 0.105], [s * 0.042, 0.02, 0.11]], (i) => [0.022, 0.023, 0.02][i], lod ? 5 : 9, 0, 1);
    sb.blob([s * 0.043, 0.02, 0.127], [0.026, 0.02, 0.033], 8, 5, 0, 3);
    sb.blob([s * 0.085, 0.025, 0.03], [0.03, 0.025, 0.06], 8, 5, 0, 1);
    sb.blob([s * 0.075, 0.1, -0.06], [0.045, 0.07, 0.085], n, 6, 0, 1);
  }
  sb.blob([0, 0.352, 0.098], [0.078, 0.066, 0.064], n, lod ? 5 : 12, 1, 1);
  sb.blob([0, 0.33, 0.15], [0.042, 0.029, 0.026], 10, 6, 1, 3);
  for (const s of [1, -1]) {
    sb.tube([[s * 0.042, 0.39, 0.095], [s * 0.054, 0.428, 0.09], [s * 0.062, 0.458, 0.086]], (i) => [[0.03, 0.016], [0.018, 0.01], [0.001, 0.001]][i], lod ? 4 : 8, 1, 1);
    if (!lod) {
      sb.tube([[s * 0.044, 0.398, 0.108], [s * 0.056, 0.435, 0.099]], (i) => [[0.017, 0.003], [0.002, 0.001]][i], 5, 1, 8);
      sb.blob([s * 0.029, 0.362, 0.155], [0.0145, 0.0125, 0.008], 8, 6, 1, 9);
      sb.blob([s * 0.029, 0.362, 0.163], [0.0045, 0.0105, 0.003], 6, 4, 1, 7);
      for (const dy of [-0.004, 0.006]) sb.tube([[s * 0.022, 0.328 + dy, 0.172], [s * 0.095, 0.325 + dy * 2.6, 0.15]], 0.0011, 3, 1, 11);
    }
  }
  if (!lod) sb.blob([0, 0.342, 0.177], [0.009, 0.007, 0.006], 6, 4, 1, 8);
  sb.tube([[0, 0.08, -0.15], [0.01, 0.055, -0.23], [0.02, 0.048, -0.3], [0.04, 0.045, -0.37], [0.07, 0.045, -0.43], [0.11, 0.05, -0.47]], (i) => [0.034, 0.028, 0.025, 0.023, 0.022, 0.018][i], lod ? 5 : 9, (i) => [[[0, 0.5], [2, 0.5]], [[2, 1]], [[3, 1]], [[3, 0.6], [4, 0.4]], [[4, 1]], [[4, 1]]][i], 0, { cap1: true });
  return { geo: sb.build(), J: CAT_J };
}

const KOI_J = [[0, 0, 0.1], [0, 0, -0.05], [0, 0, -0.2]];
function buildKoi(lod) {
  const sb = new SB();
  const zs = [0.27, 0.245, 0.19, 0.11, 0.02, -0.07, -0.15, -0.21, -0.26];
  const rx = [0.008, 0.04, 0.064, 0.072, 0.066, 0.05, 0.033, 0.02, 0.014];
  const ry = [0.006, 0.03, 0.05, 0.062, 0.06, 0.048, 0.033, 0.022, 0.018];
  const w = (z) => (z > 0.1 ? [[0, 1]] : z > -0.05 ? [[0, smooth(-0.05, 0.1, z)], [1, 1 - smooth(-0.05, 0.1, z)]] : [[1, smooth(-0.2, -0.05, z)], [2, 1 - smooth(-0.2, -0.05, z)]]);
  const n = lod ? 6 : 12;
  const rows = zs.map((z, j) => {
    const row = [];
    for (let i = 0; i <= n; i++) {
      const a = (i / n) * TAU;
      row.push(sb.vert([Math.sin(a) * rx[j], Math.cos(a) * ry[j], z], w(z), 1, (i / n) * 0.35, z, Math.cos(a) < -0.4 ? 1.25 : 1));
    }
    return row;
  });
  for (let j = 0; j + 1 < rows.length; j++) for (let i = 0; i < n; i++) sb.quad(rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]);
  const fin = (pts, bone, tint = 1.1) => {
    const ids = pts.map((p) => sb.vert(p, bone, 1, p[0] + 0.1, p[2], tint));
    for (let i = 1; i + 1 < ids.length; i++) sb.tri(ids[0], ids[i], ids[i + 1]);
  };
  fin([[0, 0, -0.24], [0, 0.085, -0.38], [0.004, 0.02, -0.34], [0, 0, -0.33], [0, -0.075, -0.37]], 2);
  fin([[0, 0.055, 0.06], [0, 0.12, -0.02], [0, 0.045, -0.12]], 1);
  for (const s of [1, -1]) {
    fin([[s * 0.06, -0.02, 0.13], [s * 0.15, -0.035, 0.06], [s * 0.13, -0.035, 0.02], [s * 0.065, -0.025, 0.08]], 0);
    fin([[s * 0.045, -0.035, -0.05], [s * 0.09, -0.05, -0.12], [s * 0.04, -0.035, -0.1]], 1);
    if (!lod) {
      sb.blob([s * 0.046, 0.018, 0.21], [0.009, 0.009, 0.009], 6, 4, 0, 7);
      sb.tube([[s * 0.02, -0.01, 0.26], [s * 0.045, -0.025, 0.285]], 0.0025, 3, 0, 1);
    }
  }
  return { geo: sb.build(), J: KOI_J };
}

const BUTTERFLY_J = [[0, 0, 0], [0.008, 0, 0], [-0.008, 0, 0]];
function buildButterfly() {
  const sb = new SB();
  sb.blob([0, 0, 0], [0.007, 0.007, 0.032], 6, 4, 0, 7);
  for (const s of [1, -1]) {
    const bone = s > 0 ? 1 : 2;
    const lobe = (pts, dark) => {
      const c = sb.vert([s * 0.008, 0, 0], bone, 1, 0, 0, 1);
      const ids = pts.map(([x, z]) => sb.vert([s * x, 0, z], bone, 1, x, z, 1));
      const rim = pts.map(([x, z]) => sb.vert([s * x * 1.14, 0, z * 1.1], bone, 2, x, z, 1));
      const ids2 = pts.map(([x, z]) => sb.vert([s * x, 0, z], bone, 2, x, z, 1));
      for (let i = 0; i + 1 < pts.length; i++) { sb.tri(c, ids[i], ids[i + 1]); sb.quad(ids2[i], rim[i], rim[i + 1], ids2[i + 1]); }
      return dark;
    };
    lobe([[0.012, 0.028], [0.05, 0.062], [0.082, 0.058], [0.085, 0.03], [0.055, 0.008], [0.012, 0.0]]);
    lobe([[0.012, -0.002], [0.055, -0.004], [0.066, -0.032], [0.048, -0.056], [0.022, -0.048], [0.008, -0.012]]);
    sb.tube([[s * 0.003, 0.004, 0.028], [s * 0.022, 0.014, 0.065]], 0.0012, 3, 0, 7);
  }
  return { geo: sb.build(), J: BUTTERFLY_J };
}

export function buildAnimals() {
  return {
    crane: [buildBird(0, { k: 1 }), buildBird(1, { k: 1 })],
    sparrow: [buildBird(0, { k: 0.2, crane: false, span: 0.8, chord: 1.15 }), buildBird(1, { k: 0.2, crane: false, span: 0.8, chord: 1.15 })],
    gull: [buildBird(0, { k: 0.52, crane: false, span: 1.1, chord: 0.75 }), buildBird(1, { k: 0.52, crane: false, span: 1.1, chord: 0.75 })],
    wader: [buildStandingCrane(0), buildStandingCrane(1)],
    stag: [buildDeer(0, true), buildDeer(1, true)],
    doe: [buildDeer(0, false), buildDeer(1, false)],
    cat: [buildCat(0), buildCat(1)],
    koi: [buildKoi(0), buildKoi(1)],
    butterfly: [buildButterfly(), buildButterfly()],
  };
}

// ---------- animation ----------
const L = Array.from({ length: 12 }, mat), T = mat(), W = mat();
/** bone = parent x offset(J[child] - J[parent]) x rotation */
function joint(J, child, parent, yaw = 0, pitch = 0, roll = 0) {
  trs(T, J[child][0] - J[parent][0], J[child][1] - J[parent][1], J[child][2] - J[parent][2], yaw, pitch, roll);
  return mul(L[parent], T, L[child]);
}
function root(J, yaw = 0, pitch = 0, roll = 0, dy = 0) {
  trs(L[0], J[0][0], J[0][1] + dy, J[0][2], yaw, pitch, roll);
}

/** Pose functions write local matrices into L and return how many bones they filled. */
export const BEASTS = {
  flyer(A, t, J) {
    // flap in bursts, then glide with the wings held a little raised
    const beat = A.flapRate * t + A.phase * TAU;
    const burst = A.glides ? smooth(-0.25, 0.35, Math.sin(t * A.glides + A.phase * 17) + 0.3) : 1;
    const flap = Math.sin(beat) * burst;
    const a1 = flap * 0.62 * A.flapAmp + 0.1 * (1 - burst);
    const a2 = Math.sin(beat - 0.95) * burst * 0.55 * A.flapAmp + 0.12 * (1 - burst);
    root(J, 0, 0, 0, -flap * 0.05 * A.scale);
    joint(J, 1, 0, 0, 0, a1); joint(J, 2, 1, 0, 0, a2);
    joint(J, 3, 0, 0, 0, -a1); joint(J, 4, 3, 0, 0, -a2);
    joint(J, 5, 0, 0, -0.04 * flap); joint(J, 6, 5, 0, 0.05 * flap); joint(J, 7, 0, 0, 0.1 * flap);
    return 8;
  },
  percher(A, t, J) {
    const hop = pulse(frac(t / 3.3 + A.phase * 5), 0.8, 0.84, 0.86, 0.9);
    root(J, 0, -0.35 + 0.5 * pulse(frac(t / 4.7 + A.phase * 3), 0.6, 0.66, 0.74, 0.8), 0, 0.02 + hop * 0.05);
    joint(J, 1, 0, 1.42, 0, -0.55); joint(J, 2, 1, 0.1, 0, 0);
    joint(J, 3, 0, -1.42, 0, 0.55); joint(J, 4, 3, -0.1, 0, 0);
    joint(J, 5, 0, 0, 0);
    joint(J, 6, 5, noise1(t * 2.2 + A.phase * 30) * 0.9, 0.3, 0);
    joint(J, 7, 0, 0, -0.2 + 0.2 * Math.sin(t * 9) * hop);
    return 8;
  },
  wader(A, t, J) {
    const u = frac(t / (13 + A.phase * 8) + A.phase * 3);
    const feed = pulse(u, 0.12, 0.24, 0.42, 0.52), look = pulse(u, 0.62, 0.7, 0.86, 0.94), tuck = A.phase > 0.7 ? 1 : 0;
    root(J, 0, feed * 0.36, 0, 0.004 * Math.sin(t * 2 + A.phase * 9));
    joint(J, 1, 0, noise1(t * 0.4 + A.phase * 9) * 0.4 * look, feed * 1.3 - 0.1 * look);
    joint(J, 2, 1, noise1(t * 0.5 + A.phase * 19) * 0.6 * look, feed * 0.55);
    joint(J, 3, 2, noise1(t * 0.7 + A.phase * 29) * 0.9 * look, -feed * 0.8 + 0.08 * Math.sin(t * 9) * feed);
    joint(J, 4, 0); joint(J, 5, 0);
    joint(J, 6, 0, 0, -feed * 0.45); joint(J, 7, 6, 0, 0);
    joint(J, 8, 0, 0, -feed * 0.45 + tuck * 0.9 * (1 - feed)); joint(J, 9, 8, 0, -tuck * 2.3 * (1 - feed));
    return 10;
  },
  deer(A, t, J) {
    const u = frac(t / (15 + A.phase * 9) + A.phase * 5);
    const graze = A.alert ? pulse(u, 0.55, 0.65, 0.82, 0.9) : 1 - pulse(u, 0.55, 0.62, 0.84, 0.92);
    const look = 1 - graze;
    root(J, 0, 0.07 * graze, 0, 0.004 * Math.sin(t * 2.1 + A.phase * 9));
    joint(J, 1, 0, noise1(t * 0.33 + A.phase * 9) * 0.55 * look, graze * 1.95);
    joint(J, 2, 1, noise1(t * 0.55 + A.phase * 19) * 0.6 * look, -graze * 0.75 + 0.09 * Math.sin(t * 7) * graze);
    const step = pulse(frac(t / 7.3 + A.phase * 2), 0.3, 0.45, 0.5, 0.65);
    joint(J, 3, 0, 0, -0.06 * graze - step * 0.35); joint(J, 4, 3, 0, step * 0.8);
    joint(J, 5, 0, 0, -0.06 * graze + 0.05); joint(J, 6, 5, 0, 0);
    joint(J, 7, 0, 0, 0.05); joint(J, 8, 7, 0, 0);
    joint(J, 9, 0, 0, -0.08); joint(J, 10, 9, 0, 0.04);
    joint(J, 11, 0, 0, 0.5 * pulse(frac(t * 0.37 + A.phase * 7), 0.4, 0.44, 0.48, 0.52) * Math.sin(t * 25));
    return 12;
  },
  cat(A, t, J) {
    root(J);
    const wig = Math.sin(t * 1.3 + A.phase * 20);
    joint(J, 1, 0, noise1(t * 0.4 + A.phase * 31) * 1.0, noise1(t * 0.55 + A.phase * 47) * 0.25, noise1(t * 0.3 + A.phase * 7) * 0.15);
    joint(J, 2, 0, wig * 0.2, 0);
    joint(J, 3, 2, Math.sin(t * 1.3 + A.phase * 20 - 0.8) * 0.35, 0);
    joint(J, 4, 3, Math.sin(t * 2.6 + A.phase * 20) * 0.55, -0.25 * Math.max(0, Math.sin(t * 0.9 + A.phase * 4)));
    return 5;
  },
  koi(A, t, J) {
    const w = t * A.swim + A.phase * TAU;
    root(J, Math.sin(w) * 0.09, 0, Math.sin(w * 0.5) * 0.05);
    joint(J, 1, 0, -Math.sin(w - 0.9) * 0.26);
    joint(J, 2, 1, -Math.sin(w - 1.9) * 0.42);
    return 3;
  },
  butterfly(A, t, J) {
    const w = t * (13 + A.phase * 7) + A.phase * TAU;
    const f = 0.35 + 0.95 * Math.sin(w);
    root(J, 0, -0.25, 0, Math.sin(w - 1.2) * 0.012);
    joint(J, 1, 0, 0, 0, f); joint(J, 2, 0, 0, 0, -f);
    return 3;
  },
};

export function solveBeast(A, t, J, rig) {
  const n = BEASTS[A.beast](A, t, J);
  for (let b = 0; b < n; b++) {
    mul(A.R, L[b], W);
    rig.writeBone(A.id, b, W, J[b]);
  }
}
