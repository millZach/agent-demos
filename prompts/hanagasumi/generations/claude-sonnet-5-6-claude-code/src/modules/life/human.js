// The character kit: bind skeleton, clothes, heads, hats. Figures face +Z, their left is +X.
// Palette slots: 0 skin, 1 kimono, 2 pattern, 3 collar/lining, 4 hair, 5 lower, 6 straw, 7 dark,
// 8 accent, 9 hat, 10 lip, 11 white, 12 blush, 13 obi.
import { SB } from './skinbuilder.js';
import { clamp, mix, smooth, TAU } from './math.js';

export const P = 0, C = 1, H = 2, UL = 3, FL = 4, HL = 5, UR = 6, FR = 7, HR = 8, TL = 9, SL = 10, FtL = 11, TR = 12, SR = 13, FtR = 14, SvL = 15, SvR = 16;
export const BONES = 17;

export const J = [
  [0, 0.92, 0], [0, 1.12, 0], [0, 1.43, 0],
  [0.19, 1.365, 0], [0.19, 1.085, 0], [0.19, 0.84, 0],
  [-0.19, 1.365, 0], [-0.19, 1.085, 0], [-0.19, 0.84, 0],
  [0.09, 0.9, 0], [0.09, 0.49, 0], [0.09, 0.08, 0],
  [-0.09, 0.9, 0], [-0.09, 0.49, 0], [-0.09, 0.08, 0],
  [0.19, 0.84, 0], [-0.19, 0.84, 0],
];
export const UPPER_ARM = 0.28, FORE_ARM = 0.245, THIGH = 0.41, SHIN = 0.41;

// ---------- weights ----------
const torsoW = (y) => { const t = smooth(0.99, 1.19, y); return [[P, 1 - t], [C, t]]; };
/** Kimono skirt: hips at the top, thighs, then shins; the front seam follows both legs. */
function skirtW(x, y) {
  if (y >= 0.9) return [[P, 1]];
  const left = smooth(-0.085, 0.085, x);
  const hip = smooth(0.62, 0.9, y);
  const shin = 1 - smooth(0.4, 0.62, y);
  const legs = 1 - hip;
  return [[P, hip], [TL, legs * left * (1 - shin)], [TR, legs * (1 - left) * (1 - shin)], [SL, legs * left * shin], [SR, legs * (1 - left) * shin]];
}
const legW = (side, y) => {
  const th = side > 0 ? TL : TR, sh = side > 0 ? SL : SR;
  if (y > 0.86) { const k = smooth(0.86, 0.98, y); return [[P, k], [th, 1 - k]]; }
  const k = smooth(0.42, 0.56, y);
  return [[th, k], [sh, 1 - k]];
};

/** Monotone interpolation through [[y, ...values]] rows. */
function sample(table, y) {
  if (y <= table[0][0]) return table[0];
  for (let i = 1; i < table.length; i++) {
    if (y <= table[i][0]) {
      const a = table[i - 1], b = table[i], k = (y - a[0]) / (b[0] - a[0]);
      return a.map((v, j) => mix(v, b[j], k));
    }
  }
  return table[table.length - 1];
}

// y, half width, half depth, z offset
const TORSO = {
  F: [[0.93, 0.15, 0.112, 0], [1.02, 0.138, 0.103, 0], [1.12, 0.143, 0.106, 0.003], [1.23, 0.16, 0.12, 0.012], [1.31, 0.172, 0.112, 0.006], [1.37, 0.17, 0.095, -0.002], [1.408, 0.142, 0.082, -0.006], [1.437, 0.082, 0.063, -0.008], [1.455, 0.05, 0.05, -0.008]],
  M: [[0.93, 0.145, 0.108, 0], [1.02, 0.14, 0.104, 0], [1.12, 0.15, 0.11, 0.004], [1.23, 0.172, 0.12, 0.008], [1.31, 0.19, 0.114, 0.004], [1.37, 0.188, 0.1, -0.004], [1.41, 0.158, 0.086, -0.008], [1.44, 0.09, 0.066, -0.008], [1.458, 0.054, 0.054, -0.008]],
};

/** Point on the torso surface at angle th (0 = front) and height y, pushed out by `off`. */
function torsoPoint(table, th, y, off = 0) {
  const [, rx, rz, zc] = sample(table, y);
  return [Math.sin(th) * (rx + off), y, Math.cos(th) * (rz + off) + zc];
}

function torso(sb, table, lod, { grow = 0, from = 0.93, slot = 1, open = 0, openTo = 1.3, hemW = null } = {}) {
  const nu = lod ? 8 : 22;
  const ys = lod ? [from, 1.04, 1.23, 1.37, 1.455] : [from, 0.975, 1.02, 1.07, 1.12, 1.175, 1.23, 1.27, 1.31, 1.345, 1.37, 1.39, 1.408, 1.425, 1.437, 1.455];
  const list = ys.filter((y, i) => i === 0 || y > from);
  const rows = list.map((y) => {
    const row = [];
    for (let i = 0; i <= nu; i++) {
      const th = -Math.PI + (i / nu) * TAU;
      const p = torsoPoint(table, th, y, grow * (y > 1.4 ? 0.3 : 1));
      const w = hemW && y < 0.95 ? hemW(p[0], y) : torsoW(y);
      row.push({ id: sb.vert(p, w, slot, th * 0.155, y, 1 - 0.1 * (1 - smooth(1.0, 1.12, y))), th, y });
    }
    return row;
  });
  for (let j = 0; j + 1 < rows.length; j++) for (let i = 0; i < nu; i++) {
    const mid = (rows[j][i].th + rows[j][i + 1].th) / 2;
    if (open && Math.abs(mid) < open && rows[j][i].y < openTo) continue;
    sb.quad(rows[j][i].id, rows[j][i + 1].id, rows[j + 1][i + 1].id, rows[j + 1][i].id);
  }
}

/** A flat band lying on the torso along [[theta, y]] points. */
function band(sb, table, path, width, off, slot, tint = 1, n = 4) {
  const pts = [];
  for (let k = 0; k + 1 < path.length; k++) {
    for (let s = 0; s < n; s++) pts.push([mix(path[k][0], path[k + 1][0], s / n), mix(path[k][1], path[k + 1][1], s / n)]);
  }
  pts.push(path[path.length - 1]);
  const surf = pts.map(([th, y]) => torsoPoint(table, th, y, off));
  let prev = null;
  for (let i = 0; i < pts.length; i++) {
    const a = surf[Math.max(0, i - 1)], c = surf[Math.min(pts.length - 1, i + 1)], p = surf[i];
    const tx = c[0] - a[0], ty = c[1] - a[1], tz = c[2] - a[2];
    const nx = p[0], nz = p[2], nl = Math.hypot(nx, nz) || 1;
    // width direction = normal x tangent
    let wx = 0 * tz - (nz / nl) * ty, wy = (nz / nl) * tx - (nx / nl) * tz, wz = (nx / nl) * ty - 0 * tx;
    const wl = Math.hypot(wx, wy, wz) || 1; wx *= width / 2 / wl; wy *= width / 2 / wl; wz *= width / 2 / wl;
    const w = torsoW(p[1]);
    const l = sb.vert([p[0] - wx, p[1] - wy, p[2] - wz], w, slot, i * 0.04, p[1], tint);
    const r = sb.vert([p[0] + wx, p[1] + wy, p[2] + wz], w, slot, i * 0.04 + width, p[1], tint);
    if (prev) sb.quad(prev[0], prev[1], r, l);
    prev = [l, r];
  }
}

function collar(sb, table, lod, lowY, slot = 3, inner = true, off = 0) {
  const over = [[2.9, 1.452], [1.9, 1.443], [0.95, 1.405], [0.45, 1.345], [-0.05, 1.255], [-0.42, lowY]];
  const under = over.map(([th, y]) => [-th, y]);
  band(sb, table, under, 0.038, 0.006 + off, slot, 0.92, lod ? 1 : 4);
  band(sb, table, over, 0.042, 0.011 + off, slot, 1, lod ? 1 : 4);
  if (inner && !lod) {
    const lift = ([th, y]) => [th * 0.84, y + 0.014];
    band(sb, table, under.slice(0, 5).map(lift), 0.02, 0.013 + off, 11);
    band(sb, table, over.slice(0, 5).map(lift), 0.022, 0.018 + off, 11);
  }
}

/** Long kimono skirt from `hem` to the waist. */
function skirt(sb, lod, { hem = 0.085, male = false, slot = 1, lining = 3 } = {}) {
  const nu = lod ? 8 : 26;
  const prof = male
    ? [[0.085, 0.145, 0.118], [0.2, 0.135, 0.108], [0.4, 0.132, 0.104], [0.56, 0.138, 0.108], [0.7, 0.15, 0.114], [0.84, 0.158, 0.118], [0.96, 0.148, 0.11]]
    : [[0.085, 0.158, 0.13], [0.2, 0.138, 0.112], [0.4, 0.128, 0.102], [0.56, 0.14, 0.112], [0.7, 0.158, 0.124], [0.84, 0.17, 0.128], [0.96, 0.144, 0.108]];
  const ys = lod ? [hem, 0.5, 0.96] : [hem, hem + 0.035, 0.18, 0.28, 0.38, 0.45, 0.52, 0.6, 0.69, 0.78, 0.86, 0.91, 0.96];
  const list = ys.filter((y, i) => i === 0 || y > hem + 0.01);
  const fold = (th, y) => 1 + 0.05 * Math.sin(th * 7 + 1.3 + y * 2) * (1 - smooth(0.25, 0.92, y)) + 0.018 * Math.sin(th * 13 + y * 9) * (1 - smooth(0.4, 0.9, y));
  const point = (th, y, off = 0) => {
    const [, rx, rz] = sample(prof, y);
    const f = fold(th, y);
    return [Math.sin(th) * (rx * f + off), y, Math.cos(th) * (rz * f + off)];
  };
  const rows = list.map((y) => {
    const row = [];
    for (let i = 0; i <= nu; i++) {
      const th = -Math.PI + (i / nu) * TAU;
      const p = point(th, y);
      row.push(sb.vert(p, skirtW(p[0], y), slot, th * 0.15, y, 0.9 + 0.1 * fold(th, y) * fold(th, y) * smooth(0.0, 0.5, y) + (lod ? 0 : 0.03 * Math.sin(th * 7 + 1.3))));
    }
    return row;
  });
  for (let j = 0; j + 1 < rows.length; j++) for (let i = 0; i < nu; i++) sb.quad(rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]);
  if (lod) return;
  // lining at the hem and the diagonal front edge of the overlapped kimono
  const strip = (pts, width, off, s, tint = 1) => {
    let prev = null;
    for (const [th, y, dth] of pts) {
      const a = point(th - dth, y, off), b = point(th + dth, y + width, off);
      const l = sb.vert(a, skirtW(a[0], y), s, th * 0.15, y, tint), r = sb.vert(b, skirtW(b[0], y + width), s, th * 0.15 + 0.01, y + width, tint);
      if (prev) sb.quad(prev[0], l, r, prev[1]);
      prev = [l, r];
    }
  };
  const ring = [];
  for (let i = 0; i <= nu; i++) ring.push([-Math.PI + (i / nu) * TAU, hem, 0]);
  strip(ring, 0.022, 0.003, lining, 0.9);
  // sampled on the skirt's own rows, so the band bends with the cloth under it
  const edge = list.map((y) => [mix(-0.28, 0.42, (y - hem) / (0.94 - hem)), y, 0.055]);
  strip(edge, 0.004, 0.009, lining, 0.85);
}

function obi(sb, lod, table, { y0 = 0.955, y1 = 1.135, bow = true, cords = true, slot = 13 } = {}) {
  const nu = lod ? 8 : 22;
  const ys = lod ? [y0, y1] : [y0, y0 + 0.012, (y0 + y1) / 2, y1 - 0.012, y1];
  const off = (j) => (lod || (j > 0 && j < ys.length - 1) ? 0.016 : 0.008);
  sb.shell(nu, ys.length - 1, (a, b, i, j) => {
    const th = -Math.PI + a * TAU, y = ys[j];
    return { p: torsoPoint(table, th, y, off(j)), b: torsoW(y), s: slot, u: th * 0.16, v: y };
  });
  if (cords && !lod) {
    const mid = (y0 + y1) / 2 + 0.005;
    for (const [y, h, s, o] of [[mid, 0.017, 8, 0.022], [y1 - 0.008, 0.026, 8, 0.019]]) {
      sb.shell(nu, 2, (a, b, i, j) => {
        const th = -Math.PI + a * TAU;
        return { p: torsoPoint(table, th, y + ((j - 1) * h) / 2, o + (j === 1 ? 0.005 : 0)), b: torsoW(y), s, u: th * 0.16, v: y };
      });
    }
    sb.blob([0, mid, sample(table, mid)[2] + 0.03], [0.018, 0.016, 0.01], 8, 5, torsoW(mid), 3);
  }
  if (bow) {
    // taiko knot: a soft folded pad on the back with a flap below
    const rz = sample(table, 1.07)[2];
    const boxy = (x, y, z) => [Math.sign(x) * Math.pow(Math.abs(x), 0.45), Math.sign(y) * Math.pow(Math.abs(y), 0.55), Math.sign(z) * Math.pow(Math.abs(z), 0.7)];
    sb.blob([0, 1.075, -rz - 0.045], [0.13, 0.105, 0.052], lod ? 6 : 16, lod ? 3 : 10, torsoW(1.08), slot, 1, { shape: boxy });
    if (!lod) sb.blob([0, 0.97, -rz - 0.038], [0.108, 0.05, 0.035], 12, 7, torsoW(0.99), slot, 0.85, { shape: boxy });
    if (!lod) sb.blob([0, 1.08, -rz - 0.098], [0.12, 0.014, 0.01], 10, 5, torsoW(1.08), 8);
  } else if (!lod) {
    const rz = sample(table, y0)[2];
    sb.blob([0.02, (y0 + y1) / 2, -rz - 0.03], [0.06, 0.038, 0.026], 10, 6, torsoW(y0 + 0.02), slot, 0.85);
  }
}

/** Kimono sleeve: a loose tube on the arm whose pouch falls under its own weight (see solve.js hang vector). */
function sleeve(sb, lod, side, { drop = 0.34, end = 0.93, top = 1.385, r = 0.062, slot = 1 } = {}) {
  const x = side * 0.19;
  const up = side > 0 ? UL : UR, fore = side > 0 ? FL : FR, id = side > 0 ? 1 : 2;
  const stations = lod ? 3 : 9;
  const armW = (y, k) => {
    if (k === 0) return [[C, 0.8], [up, 0.2]];
    const f = 1 - smooth(1.04, 1.14, y);
    return [[up, 1 - f], [fore, f]];
  };
  // ring: [x, z (arm frame: + is on top), hang 0..1]
  const ring = lod
    ? [[0, 1, 0], [1, 0.1, 0], [0.75, -0.8, 0.5], [0, -1, 1], [-0.75, -0.8, 0.5], [-1, 0.1, 0]]
    : [[0, 1, 0], [0.72, 0.72, 0], [1, 0.05, 0], [0.98, -0.6, 0.04], [0.92, -1, 0.34], [0.7, -1, 0.72], [0.36, -1, 0.95], [0, -1, 1], [-0.36, -1, 0.95], [-0.7, -1, 0.72], [-0.92, -1, 0.34], [-0.98, -0.6, 0.04], [-1, 0.05, 0], [-0.72, 0.72, 0]];
  const rows = [];
  const mouth = [];
  for (let k = 0; k <= stations; k++) {
    const s = k / stations;
    const y = k === 0 ? top + 0.02 : mix(top, end, s);
    const rr = r * (1 + 0.16 * Math.sin(s * Math.PI * 0.9 + 0.3) + (k === stations ? 0.08 : 0)) * (k === 0 ? 0.25 : k === 1 ? 0.82 : 1);
    const xk = k === 0 ? side * 0.14 : k === 1 ? side * 0.182 : x;
    const d = drop * smooth(0.02, 0.7, s) * (1 - 0.1 * smooth(0.82, 1, s));
    const row = [];
    for (let i = 0; i <= ring.length; i++) {
      const [cx, cz, hang] = ring[i % ring.length];
      const th = (i / ring.length) * TAU;
      const flare = 1 - 0.55 * hang;
      const ripple = lod ? 0 : 0.01 * Math.sin(s * 9 + hang * 7 + side * 2) * hang;
      const sag = hang * d * 0.65;
      const p = [xk + cx * rr * flare + ripple, y, cz * rr - sag];
      const w = armW(y, k), alt = [hang * d, id, sag];
      const v = mix(1.25, 0.3, hang * clamp(d / 0.34));
      row.push(sb.vert(p, w, slot, th * 0.075 + s * 0.2, v, 1 - 0.1 * hang, alt));
      if (k === stations) mouth.push({ p, w, alt, th });
    }
    rows.push(row);
  }
  for (let j = 0; j < stations; j++) for (let i = 0; i < ring.length; i++) sb.quad(rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]);
  if (lod) return;
  // the lining shows at the open end
  const inner = mouth.map((q) => sb.vert([q.p[0], q.p[1] - 0.016, q.p[2]], q.w, 3, q.th * 0.075, 1, 0.92, q.alt));
  for (let i = 0; i < ring.length; i++) sb.quad(rows[stations][i], rows[stations][i + 1], inner[i + 1], inner[i]);
}

/** Tight work sleeve to `end`, then bare forearm. */
function armBare(sb, lod, side, { sleeveEnd = 1.1, slot = 1, band = null } = {}) {
  const x = side * 0.19;
  const up = side > 0 ? UL : UR, fore = side > 0 ? FL : FR;
  const w = (y) => { const f = 1 - smooth(1.05, 1.12, y); return [[up, 1 - f], [fore, f]]; };
  const n = lod ? 5 : 10;
  const upper = lod ? [1.38, 1.2, sleeveEnd] : [1.392, 1.37, 1.29, 1.2, 1.12, sleeveEnd];
  sb.tube(upper.map((y) => [x, y, 0]), (i) => (i === 0 ? 0.035 : i === 1 && !lod ? 0.062 : 0.056 - 0.012 * (i / upper.length)), n, (i, p) => (i === 0 ? [[C, 0.5], [up, 0.5]] : w(p[1])), slot, { cap0: true });
  const lower = lod ? [sleeveEnd + 0.01, 0.95, 0.84] : [sleeveEnd + 0.02, 1.085, 1.02, 0.94, 0.88, 0.835];
  sb.tube(lower.map((y) => [x, y, 0]), (i, k) => 0.042 - 0.015 * k, n, (i, p) => w(p[1]), 0);
  if (band !== null && !lod) sb.tube([[x, sleeveEnd + 0.02, 0], [x, sleeveEnd - 0.015, 0]], 0.049, n, w(sleeveEnd), band);
}

function forearm(sb, lod, side) {
  const x = side * 0.19;
  const up = side > 0 ? UL : UR, fore = side > 0 ? FL : FR;
  const ys = lod ? [1.06, 0.84] : [1.14, 1.085, 1.02, 0.93, 0.87, 0.835];
  sb.tube(ys.map((y) => [x, y, 0]), (i, k) => 0.039 - 0.012 * k, lod ? 5 : 9, (i, p) => { const f = 1 - smooth(1.05, 1.12, p[1]); return [[up, 1 - f], [fore, f]]; }, 0);
}

function hand(sb, lod, side) {
  const x = side * 0.19;
  const b = side > 0 ? HL : HR;
  if (lod) { sb.blob([x, 0.795, 0.005], [0.027, 0.056, 0.039], 4, 3, b, 0); return; }
  sb.blob([x, 0.79, 0.006], [0.022, 0.064, 0.036], 12, 10, b, 0, 1, { shape: (px, py, pz) => [px, py, pz * (1 - 0.22 * Math.max(0, py))] });
  sb.tube([[x - side * 0.006, 0.825, 0.022], [x - side * 0.012, 0.8, 0.042], [x - side * 0.014, 0.778, 0.048]], (i) => [0.012, 0.009, 0.006][i], 6, b, 0, { cap1: true });
}

function foot(sb, lod, side, { sock = 11, sole = 6, strap = 8, high = 0.19 } = {}) {
  const x = side * 0.092;
  const b = side > 0 ? FtL : FtR, sh = side > 0 ? SL : SR;
  if (lod) {
    sb.blob([x, 0.045, 0.035], [0.048, 0.042, 0.112], 5, 3, b, sock);
    return;
  }
  sb.blob([x, 0.056, 0.038], [0.043, 0.033, 0.097], 12, 7, b, sock);
  sb.tube([[x, 0.055, -0.002], [x, 0.11, -0.004], [x, high, 0]], (i) => [0.04, 0.036, 0.038][i], 9, (i) => (i === 2 ? sh : [[b, 0.7], [sh, 0.3]]), sock);
  sb.blob([x, 0.016, 0.036], [0.052, 0.016, 0.122], 14, 6, b, sole);
  sb.tube([[x, 0.088, 0.093], [x + 0.028, 0.08, 0.055], [x + 0.047, 0.035, 0.015]], 0.0065, 5, b, strap);
  sb.tube([[x, 0.088, 0.093], [x - 0.028, 0.08, 0.055], [x - 0.047, 0.035, 0.015]], 0.0065, 5, b, strap);
}

function shins(sb, lod, { slot = 5, top = 0.52, r = [0.052, 0.038] } = {}) {
  for (const side of [1, -1]) {
    const ys = lod ? [top, 0.1] : [top, 0.44, 0.32, 0.2, 0.1];
    sb.tube(ys.map((y) => [side * 0.09, y, 0]), (i, k) => mix(r[0], r[1], k), lod ? 5 : 9, (i, p) => legW(side, p[1]), slot);
  }
}

function hips(sb, lod, slot, grow = 0) {
  sb.shell(lod ? 8 : 16, lod ? 2 : 4, (a, b) => {
    const th = -Math.PI + a * TAU, y = mix(0.8, 1.0, b);
    const rx = mix(0.14, 0.142, b) + grow, rz = mix(0.092, 0.108, b) + grow;
    const p = [Math.sin(th) * rx, y, Math.cos(th) * rz];
    return { p, b: skirtW(p[0], Math.max(y, 0.66)), s: slot, u: th * 0.15, v: y };
  });
}

function hakama(sb, lod) {
  const n = lod ? 7 : 28;
  const ys = lod ? [1.0, 0.55, 0.12] : [1.02, 0.96, 0.88, 0.78, 0.66, 0.56, 0.49, 0.42, 0.32, 0.22, 0.12];
  for (const side of [1, -1]) {
    const rows = ys.map((y) => {
      const k = clamp((1.02 - y) / 0.9);
      const cx = side * mix(0.058, 0.1, smooth(0.05, 0.75, k));
      const rx = mix(0.085, 0.108, k), rz = mix(0.1, 0.128, k);
      const row = [];
      for (let i = 0; i <= n; i++) {
        const th = -Math.PI + (i / n) * TAU;
        const pleat = lod ? 1 : 1 + (0.085 * k + 0.02) * Math.sin(th * 9 + side);
        const p = [cx + Math.sin(th) * rx * pleat, y, Math.cos(th) * rz * pleat];
        row.push(sb.vert(p, legW(side, y), 5, th * 0.12 + side, y, lod ? 1 : 0.92 + 0.09 * Math.sin(th * 9 + side + 0.8)));
      }
      return row;
    });
    for (let j = 0; j + 1 < rows.length; j++) for (let i = 0; i < n; i++) sb.quad(rows[j][i], rows[j + 1][i], rows[j + 1][i + 1], rows[j][i + 1]);
  }
  hips(sb, lod, 5, 0.014);
  if (!lod) {
    sb.box([0, 1.04, -0.12], [0.13, 0.055, 0.016], torsoW(1.05), 5, 0.6);
    sb.box([0, 1.0, 0.128], [0.05, 0.05, 0.022], torsoW(1.0), 5, 0.8);
  }
}

// ---------- body types ----------
export const BODY_TYPES = ['F', 'M', 'H', 'W', 'C'];
export function buildBody(type, lod) {
  const sb = new SB();
  if (type === 'F') {
    torso(sb, TORSO.F, lod);
    skirt(sb, lod);
    collar(sb, TORSO.F, lod, 1.13);
    obi(sb, lod, TORSO.F, {});
    for (const s of [1, -1]) { sleeve(sb, lod, s, { drop: 0.36 }); forearm(sb, lod, s); hand(sb, lod, s); foot(sb, lod, s); }
    if (!lod) shins(sb, lod, { top: 0.3, slot: 3, r: [0.034, 0.033] });
  } else if (type === 'M') {
    torso(sb, TORSO.M, lod);
    skirt(sb, lod, { male: true });
    collar(sb, TORSO.M, lod, 1.04);
    obi(sb, lod, TORSO.M, { y0: 0.935, y1: 1.02, bow: false, cords: false });
    for (const s of [1, -1]) { sleeve(sb, lod, s, { drop: 0.21, r: 0.066 }); forearm(sb, lod, s); hand(sb, lod, s); foot(sb, lod, s, { strap: 7 }); }
    if (!lod) shins(sb, lod, { top: 0.3, slot: 3, r: [0.034, 0.033] });
  } else if (type === 'H') {
    torso(sb, TORSO.M, lod);
    torso(sb, TORSO.M, lod, { grow: 0.018, from: 0.8, open: 0.34, openTo: 1.36, slot: 1, hemW: skirtW });
    collar(sb, TORSO.M, lod, 1.05, 3, true);
    band(sb, TORSO.M, [[2.9, 1.455], [1.6, 1.44], [0.55, 1.38], [0.36, 1.2], [0.36, 0.83]], 0.045, 0.026, 7);
    band(sb, TORSO.M, [[-2.9, 1.455], [-1.6, 1.44], [-0.55, 1.38], [-0.36, 1.2], [-0.36, 0.83]], 0.045, 0.026, 7);
    if (!lod) band(sb, TORSO.M, [[-0.36, 1.17], [0, 1.13], [0.36, 1.17]], 0.018, 0.034, 11);
    hakama(sb, lod);
    for (const s of [1, -1]) { sleeve(sb, lod, s, { drop: 0.25, r: 0.072, end: 0.95 }); forearm(sb, lod, s); hand(sb, lod, s); foot(sb, lod, s, { strap: 7 }); }
  } else if (type === 'W') {
    torso(sb, TORSO.M, lod);
    torso(sb, TORSO.M, lod, { grow: 0.016, from: 0.74, slot: 1, hemW: skirtW });
    collar(sb, TORSO.M, lod, 1.04, 3, false, 0.018);
    obi(sb, lod, TORSO.M, { y0: 0.965, y1: 1.035, bow: false, cords: false });
    hips(sb, lod, 5);
    for (const side of [1, -1]) {
      const ys = lod ? [0.95, 0.7, 0.45, 0.2] : [0.96, 0.86, 0.76, 0.64, 0.54, 0.47, 0.38, 0.28, 0.18];
      sb.tube(ys.map((y) => [side * 0.09, y, 0]), (i, k) => mix(0.082, 0.047, k), lod ? 6 : 12, (i, p) => legW(side, p[1]), 5);
      if (!lod) sb.tube([0.44, 0.34, 0.24, 0.13].map((y) => [side * 0.09, y, 0]), (i, k) => mix(0.062, 0.044, k), 12, (i, p) => legW(side, p[1]), 2);
      armBare(sb, lod, side, { sleeveEnd: 1.09, band: 2 });
      hand(sb, lod, side);
      foot(sb, lod, side, { sock: 7, strap: 6 });
    }
    // crest on the back of the happi coat
    if (!lod) {
      const rz = sample(TORSO.M, 1.23)[2];
      sb.blob([0, 1.225, -rz - 0.014], [0.072, 0.072, 0.008], 16, 8, torsoW(1.23), 11);
      sb.blob([0, 1.225, -rz - 0.02], [0.046, 0.046, 0.006], 14, 6, torsoW(1.23), 1);
      sb.box([0, 1.225, -rz - 0.028], [0.07, 0.014, 0.004], torsoW(1.23), 11);
    }
  } else if (type === 'C') {
    torso(sb, TORSO.F, lod);
    skirt(sb, lod, { hem: 0.46 });
    collar(sb, TORSO.F, lod, 1.13, 3, false);
    obi(sb, lod, TORSO.F, { bow: true, cords: !lod, y0: 0.96, y1: 1.1 });
    for (const s of [1, -1]) { sleeve(sb, lod, s, { drop: 0.22, end: 0.98, r: 0.064 }); forearm(sb, lod, s); hand(sb, lod, s); foot(sb, lod, s, { sock: 0, high: 0.12 }); }
    shins(sb, lod, { top: 0.58, slot: 0, r: [0.058, 0.042] });
  }
  return sb.build();
}

// ---------- heads ----------
const HC = [0, 1.578, 0.008], HRX = 0.1, HRY = 0.119, HRZ = 0.108;
/** Point on the head at latitude/longitude, scaled by k from the centre. */
function headPoint(lat, lon, k = 1) {
  const y = Math.sin(lat), c = Math.cos(lat);
  const x = c * Math.sin(lon), z = c * Math.cos(lon);
  const low = Math.max(0, -y);
  const sx = 1 - 0.25 * low * low, sz = z > 0 ? 0.985 - 0.06 * low * low : 1.0;
  return [HC[0] + x * HRX * sx * k, HC[1] + y * HRY * k, HC[2] + z * HRZ * sz * k];
}
const faceAt = (lat, lon, out = 0) => headPoint(lat, lon, 1 + out / HRZ);

function skull(sb, lod) {
  const nu = lod ? 10 : 24, nv = lod ? 6 : 18;
  sb.shell(nu, nv, (a, b) => {
    const lon = -Math.PI + a * TAU, lat = -Math.PI / 2 + b * Math.PI;
    const p = headPoint(lat, lon);
    return { p, b: H, s: 0, u: lon * 0.1, v: p[1] };
  });
  sb.tube([[0, 1.425, -0.008], [0, 1.47, -0.006], [0, 1.52, 0.002]], (i) => [0.043, 0.036, 0.038][i], lod ? 4 : 12, (i) => (i === 0 ? C : i === 1 ? [[C, 0.35], [H, 0.65]] : H), 0, { tint: 0.95 });
}

function face(sb, { mouthOpen = false, age = 0 } = {}) {
  for (const s of [1, -1]) {
    // narrow almond eyes under a lash line, not round dots
    const eye = faceAt(-0.035, s * 0.36, -0.0012);
    sb.blob(eye, [0.0122, 0.0078, 0.0048], 10, 6, H, 7);
    sb.blob([eye[0] - 0.0028, eye[1] + 0.0022, eye[2] + 0.0046], [0.0023, 0.0023, 0.0012], 6, 4, H, 11, 1.1);
    sb.tube([faceAt(0.0, s * 0.215, 0.0028), faceAt(0.04, s * 0.36, 0.0046), faceAt(0.012, s * 0.52, 0.0028)], (i) => [0.001, 0.0022, 0.0009][i], 4, H, 7);
    sb.tube([faceAt(0.17, s * 0.17, 0.0016), faceAt(0.215, s * 0.36, 0.003), faceAt(0.165, s * 0.55, 0.0012)], (i) => [0.0021, 0.0024, 0.0007][i], 4, H, age ? 11 : 4, { tint: age ? 0.7 : 1 });
    sb.blob(faceAt(-0.27, s * 0.57, -0.0033), [0.02, 0.01, 0.0046], 10, 5, H, 12);
    sb.blob(headPoint(-0.06, s * 1.55, 1.0), [0.01, 0.022, 0.015], 8, 6, H, 0, 0.93);
  }
  // a nose with a bridge, so that the face has a profile and a shadow line
  sb.tube([faceAt(0.07, 0, -0.002), faceAt(-0.08, 0, 0.0035), faceAt(-0.21, 0, 0.0095), faceAt(-0.265, 0, 0.0015)], (i) => [0.0026, 0.0042, 0.0062, 0.003][i], 6, H, 0, { tint: 0.95, cap0: true, cap1: true });
  if (mouthOpen) sb.blob(faceAt(-0.47, 0, -0.001), [0.012, 0.0085, 0.0048], 10, 6, H, 10, 0.6);
  else sb.tube([faceAt(-0.455, -0.14, 0.001), faceAt(-0.48, 0, 0.0028), faceAt(-0.455, 0.14, 0.001)], (i) => [0.0016, 0.0038, 0.0016][i], 5, H, 10);
}
/** The least a face needs to read as one from across a square: two eyes, brows and a mouth,
 *  as flat patches lying on the skull (each covers a few pixels beyond the near range). */
function farFace(sb) {
  const patch = (lat, lon, h, w, slot) => sb.shell(1, 1, (a, b) => {
    const p = faceAt(lat + (b - 0.5) * h, lon + (a - 0.5) * w, 0.0025);
    return { p, b: H, s: slot, u: 0, v: p[1] };
  });
  for (const s of [1, -1]) {
    patch(-0.03, s * 0.36, 0.14, 0.22, 7);
    patch(0.19, s * 0.36, 0.055, 0.34, 4);
  }
  patch(-0.47, 0, 0.085, 0.23, 10);
}

/** Hair shell: hairline(lon) gives the lowest latitude of hair in each direction. */
function hairCap(sb, lod, hairline, { k = 1.075, puff = null, slot = 4, tint = 1 } = {}) {
  const nu = lod ? 9 : 36, nv = lod ? 2 : 10;
  sb.shell(nu, nv + 1, (a, b, i, j) => {
    const lon = -Math.PI + a * TAU;
    const low = hairline(lon);
    const f = j === 0 ? 0 : (j - 1) / nv;
    const lat = mix(low, Math.PI / 2, f);
    let s = j === 0 ? 1.004 : k + (puff ? puff(lat, lon) : 0);
    if (j === 1) s = 1 + (s - 1) * 0.65;
    const p = headPoint(lat, lon, s);
    return { p, b: H, s: slot, u: lon * 0.11, v: p[1], t: tint };
  });
}
/** Interpolate hairline latitude over |lon|: [[angle, lat]]. */
const line = (table, wave = 0, freq = 0) => (lon) => sample(table, Math.abs(lon))[1] + (wave ? wave * Math.abs(Math.sin(lon * freq)) * (Math.abs(lon) < 1.0 ? 1 : 0) : 0);

export const HEAD_TYPES = ['man', 'bun', 'long', 'child', 'elder', 'monk', 'crop'];
export function buildHead(type, lod) {
  const sb = new SB();
  skull(sb, lod);
  if (!lod) face(sb, { mouthOpen: type === 'child', age: type === 'elder' });
  else farFace(sb);
  if (type === 'man') {
    hairCap(sb, lod, line([[0, 0.58], [0.7, 0.6], [1.0, 0.24], [1.35, -0.16], [1.9, -0.22], [2.4, -0.56], [3.15, -0.64]]), { k: 1.09, puff: (lat, lon) => 0.04 * Math.max(0, Math.cos(lon)) * Math.max(0, lat) });
    sb.tube([[0, 1.69, -0.055], [0, 1.716, -0.035], [0, 1.728, 0.002], [0, 1.724, 0.04]], (i) => [0.022, 0.027, 0.02, 0.012][i], lod ? 5 : 10, H, 4, { cap1: true, cap0: true });
    if (!lod) sb.tube([[0, 1.71, -0.045], [0, 1.722, -0.028]], 0.029, 10, H, 11);
  } else if (type === 'bun') {
    hairCap(sb, lod, line([[0, 0.5], [0.45, 0.55], [0.9, 0.26], [1.4, -0.06], [1.8, -0.2], [2.4, -0.55], [3.15, -0.66]], 0, 0), {
      k: 1.125, puff: (lat, lon) => 0.105 * Math.max(0, Math.sin(Math.abs(lon))) * (1 - Math.abs(lat)) + 0.04 * Math.max(0, -Math.cos(lon)) * (1 - Math.abs(lat - 0.2)),
    });
    sb.blob([0, 1.688, -0.052], [0.068, 0.05, 0.058], lod ? 6 : 18, lod ? 3 : 11, H, 4);
    if (!lod) sb.blob([0, 1.565, -0.118], [0.058, 0.042, 0.035], 12, 8, H, 4);
    if (!lod) {
      sb.tube([[0.11, 1.635, -0.075], [0.028, 1.695, -0.03], [-0.085, 1.72, 0.012]], 0.0042, 5, H, 6, { cap0: true, cap1: true });
      for (let i = 0; i < 5; i++) {
        const a = (i / 5) * TAU;
        sb.blob([0.083 + Math.cos(a) * 0.018, 1.655 + Math.sin(a) * 0.018, 0.036 - Math.cos(a) * 0.006], [0.014, 0.014, 0.008], 8, 5, H, 8);
      }
      sb.blob([0.083, 1.655, 0.043], [0.008, 0.008, 0.007], 6, 4, H, 9);
      for (let i = 0; i < 3; i++) {
        const x = 0.096 + i * 0.008, z = 0.026 - i * 0.012;
        sb.tube([[x, 1.645, z], [x + 0.004, 1.605 - i * 0.008, z]], 0.0022, 4, H, 11);
        sb.blob([x + 0.004, 1.6 - i * 0.008, z], [0.006, 0.009, 0.006], 6, 4, H, 8);
      }
      sb.tube([[0, 1.674, -0.104], [0, 1.69, -0.114], [0, 1.706, -0.096]], 0.011, 6, H, 8);
    }
  } else if (type === 'long') {
    hairCap(sb, lod, line([[0, 0.4], [0.5, 0.45], [0.85, 0.22], [1.2, -0.3], [1.7, -0.55], [3.15, -0.7]], 0.06, 14), {
      k: 1.095, puff: (lat, lon) => 0.05 * Math.max(0, -Math.cos(lon)) + 0.03 * Math.abs(Math.sin(lon)),
    });
    sb.tube([[0, 1.6, -0.085], [0, 1.5, -0.112], [0, 1.4, -0.12], [0, 1.3, -0.135], [0, 1.18, -0.14]], (i) => [[0.07, 0.035], [0.066, 0.03], [0.058, 0.024], [0.046, 0.02], [0.012, 0.008]][i], lod ? 6 : 12, (i) => (i === 0 ? H : i === 1 ? [[H, 0.7], [C, 0.3]] : i === 2 ? [[H, 0.3], [C, 0.7]] : C), 4, { cap1: true });
    if (!lod) sb.tube([[0, 1.455, -0.118], [0, 1.425, -0.12]], [0.066, 0.03], 12, [[C, 0.5], [H, 0.5]], 8);
  } else if (type === 'child') {
    hairCap(sb, lod, line([[0, 0.34], [0.8, 0.3], [1.1, -0.34], [1.8, -0.48], [3.15, -0.6]], 0.075, 12), {
      k: 1.13, puff: (lat, lon) => 0.03 * Math.abs(Math.sin(lon)) * (1 - Math.abs(lat)),
    });
    sb.tube([[0, 1.698, -0.01], [0.004, 1.735, -0.014], [0.014, 1.755, 0.004]], (i) => [0.022, 0.016, 0.004][i], lod ? 5 : 8, H, 4);
    if (!lod) sb.tube([[0, 1.706, -0.011], [0.001, 1.722, -0.012]], 0.023, 8, H, 8);
  } else if (type === 'elder') {
    hairCap(sb, lod, (lon) => (Math.abs(lon) < 1.15 ? sample([[0, 0.92], [0.55, 0.86], [1.15, 0.3]], Math.abs(lon))[1] : sample([[1.15, 0.0], [1.9, -0.24], [2.4, -0.5], [3.15, -0.6]], Math.abs(lon))[1]), { k: 1.07 });
    sb.blob([0, 1.47, 0.076], [0.042, 0.062, 0.026], lod ? 6 : 12, lod ? 4 : 8, H, 4);
    // a small tied knot, so that a white head is not a ball from behind
    sb.blob([0, 1.694, -0.058], [0.03, 0.026, 0.036], lod ? 6 : 10, lod ? 3 : 7, H, 4);
    if (!lod) sb.tube([[0, 1.678, -0.055], [0, 1.69, -0.056]], 0.022, 8, H, 8);
    if (!lod) for (const s of [1, -1]) sb.tube([faceAt(-0.38, 0, 0.008), faceAt(-0.45, s * 0.22, 0.01), faceAt(-0.62, s * 0.34, 0.006)], (i) => [0.007, 0.006, 0.0015][i], 5, H, 4);
  } else if (type === 'monk') {
    hairCap(sb, lod, line([[0, 0.66], [0.9, 0.5], [1.4, 0.0], [3.15, -0.45]]), { k: 1.006, slot: 0, tint: 0.86 });
  } else if (type === 'crop') {
    hairCap(sb, lod, line([[0, 0.55], [0.6, 0.6], [1.0, 0.28], [1.4, -0.05], [2.2, -0.3], [3.15, -0.45]], 0.05, 16), { k: 1.085 });
  }
  return sb.build();
}

// ---------- hats (worn on the head bone) ----------
export const HAT_TYPES = ['kasa', 'suge', 'band', 'cloth'];
export function buildHat(type, lod) {
  const sb = new SB();
  const nu = lod ? 9 : 36;
  const dome = (prof, slot, ridge = 0) => {
    sb.shell(nu, prof.length - 1, (a, b, i, j) => {
      const th = a * TAU, [r, y] = prof[j];
      const rr = r * (1 + (ridge && !lod && j % 2 ? ridge : 0));
      const p = [Math.sin(th) * rr, y, Math.cos(th) * rr - 0.005];
      return { p, b: H, s: slot, u: th * r, v: r, t: j === 0 ? 0.7 : j % 2 ? 0.9 : 1.06 };
    });
  };
  if (type === 'kasa') {
    dome([[0.285, 1.64], [0.29, 1.65], [0.235, 1.688], [0.18, 1.726], [0.125, 1.76], [0.07, 1.79], [0.018, 1.812], [0.001, 1.815]], 9, 0.02);
    dome([[0.27, 1.64], [0.13, 1.688], [0.098, 1.7]], 6);
    sb.blob([0, 1.816, -0.005], [0.022, 0.016, 0.022], 8, 5, H, 7);
  } else if (type === 'suge') {
    dome([[0.34, 1.652], [0.342, 1.664], [0.28, 1.69], [0.21, 1.714], [0.14, 1.736], [0.07, 1.75], [0.001, 1.756]], 9, 0.018);
    dome([[0.32, 1.652], [0.11, 1.69]], 6);
  } else if (type === 'band') {
    for (const [dy, k] of [[0, 1]]) {
      sb.shell(nu, 3, (a, b, i, j) => {
        const lon = -Math.PI + a * TAU;
        const lat = 0.46 + j * 0.075 - 0.1 * Math.abs(Math.sin(lon / 2)) + dy;
        const p = headPoint(lat, lon, k * (j === 0 || j === 3 ? 1.085 : 1.12));
        return { p, b: H, s: 11, u: lon * 0.11, v: p[1], t: j === 1 ? 0.92 : 1 };
      });
    }
    sb.blob([0, 1.622, -0.118], [0.028, 0.022, 0.02], 8, 5, H, 11);
    for (const s of [1, -1]) sb.tube([[s * 0.01, 1.62, -0.125], [s * 0.04, 1.575, -0.145], [s * 0.055, 1.525, -0.15]], (i) => [[0.012, 0.005], [0.016, 0.004], [0.008, 0.003]][i], 6, H, 11);
  } else if (type === 'cloth') {
    // tenugui tied over the hair, farm style
    hairCap(sb, lod, line([[0, 0.62], [0.8, 0.5], [1.4, 0.1], [2.2, -0.2], [3.15, -0.42]]), { k: 1.13, slot: 3 });
    sb.tube([[0, 1.54, -0.118], [0, 1.45, -0.135], [0, 1.37, -0.13]], (i) => [[0.075, 0.014], [0.06, 0.01], [0.02, 0.004]][i], lod ? 5 : 10, H, 3);
    sb.blob([0, 1.53, -0.13], [0.03, 0.03, 0.022], 8, 5, H, 3);
    for (const s of [1, -1]) sb.tube([[s * 0.01, 1.52, -0.13], [s * 0.035, 1.47, -0.145]], (i) => [[0.02, 0.006], [0.008, 0.003]][i], 6, H, 3);
  }
  return sb.build();
}
