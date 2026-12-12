/* geometry and drawing helpers. Everything here is deterministic. */
const NS = 'http://www.w3.org/2000/svg';
const TAU = Math.PI * 2, D2R = Math.PI / 180;
const clamp = (x, a = 0, b = 1) => (x < a ? a : x > b ? b : x);
const lerp = (a, b, u) => a + (b - a) * u;
const smooth = (u) => { u = clamp(u); return u * u * (3 - 2 * u); };
const ease = (u) => { u = clamp(u); return u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2; };
const ramp = (t, a, b) => clamp((t - a) / (b - a));
const frac = (v) => v - Math.floor(v);
const R2 = (v) => Math.round(v * 100) / 100;
const pt = (p) => R2(p[0]) + ' ' + R2(p[1]);
const add = (a, b) => [a[0] + b[0], a[1] + b[1]];
const sub = (a, b) => [a[0] - b[0], a[1] - b[1]];
const mul = (a, k) => [a[0] * k, a[1] * k];
const len = (a) => Math.hypot(a[0], a[1]);
const norm = (a) => { const l = len(a) || 1; return [a[0] / l, a[1] / l]; };
const perp = (a) => [-a[1], a[0]];
const polar = (c, r, a) => [c[0] + r * Math.cos(a), c[1] + r * Math.sin(a)];
const rot = (p, c, a) => {
  const s = Math.sin(a), k = Math.cos(a), x = p[0] - c[0], y = p[1] - c[1];
  return [c[0] + x * k - y * s, c[1] + x * s + y * k];
};

function el(tag, attrs, parent) {
  const e = document.createElementNS(NS, tag);
  if (attrs) for (const k in attrs) e.setAttribute(k, attrs[k]);
  if (parent) parent.appendChild(e);
  return e;
}
function att(e, attrs) { for (const k in attrs) e.setAttribute(k, attrs[k]); return e; }

function rng(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/* Catmull-Rom to cubic. A point written [x, y, 1] is a sharp corner. */
function segs(pts, closed) {
  const n = pts.length, out = [];
  const get = (i) => (closed ? pts[(i + n) % n] : pts[clamp(i, 0, n - 1)]);
  for (let i = 0; i < (closed ? n : n - 1); i++) {
    const p0 = get(i - 1), p1 = get(i), p2 = get(i + 1), p3 = get(i + 2);
    const c1 = p1[2] ? [p1[0] + (p2[0] - p1[0]) / 8, p1[1] + (p2[1] - p1[1]) / 8]
      : [p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6];
    const c2 = p2[2] ? [p2[0] - (p2[0] - p1[0]) / 8, p2[1] - (p2[1] - p1[1]) / 8]
      : [p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6];
    out.push([p1, c1, c2, p2]);
  }
  return out;
}
function dOf(S, closed) {
  let d = 'M' + pt(S[0][0]);
  for (const s of S) d += 'C' + pt(s[1]) + ' ' + pt(s[2]) + ' ' + pt(s[3]);
  return closed ? d + 'Z' : d;
}
const spline = (pts, closed) => dOf(segs(pts, closed), closed);

function poly(pts, closed, per = 18) {
  const S = segs(pts, closed), out = [];
  for (const s of S) {
    for (let i = 0; i < per; i++) {
      const u = i / per, v = 1 - u;
      out.push([
        v * v * v * s[0][0] + 3 * v * v * u * s[1][0] + 3 * v * u * u * s[2][0] + u * u * u * s[3][0],
        v * v * v * s[0][1] + 3 * v * v * u * s[1][1] + 3 * v * u * u * s[2][1] + u * u * u * s[3][1],
      ]);
    }
  }
  out.push(closed ? out[0] : [S[S.length - 1][3][0], S[S.length - 1][3][1]]);
  return out;
}
function cumulative(P) {
  const c = [0];
  for (let i = 1; i < P.length; i++) c.push(c[i - 1] + Math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1]));
  return c;
}
function along(P, u) {
  const c = cumulative(P), L = c[c.length - 1] * clamp(u);
  let i = 1;
  while (i < P.length - 1 && c[i] < L) i++;
  const k = clamp((L - c[i - 1]) / (c[i] - c[i - 1] || 1));
  const p = [lerp(P[i - 1][0], P[i][0], k), lerp(P[i - 1][1], P[i][1], k)];
  const t = norm(sub(P[i], P[i - 1]));
  return { p, t, a: Math.atan2(t[1], t[0]) };
}
function inside(P, x, y) {
  let c = false;
  for (let i = 0, j = P.length - 1; i < P.length; j = i++) {
    const a = P[i], b = P[j];
    if (a[1] > y !== b[1] > y && x < ((b[0] - a[0]) * (y - a[1])) / (b[1] - a[1]) + a[0]) c = !c;
  }
  return c;
}

/* A pen stroke with swelling width, as a filled outline, drawn up to `upto`. */
function taper(P, w, o = {}, upto = 1) {
  if (upto <= 0.001) return '';
  const { a = 0.2, b = 0.2, s = 0.15, e = 0.15 } = o;
  const c = cumulative(P), L = c[c.length - 1], lim = L * Math.min(upto, 1);
  const left = [], right = [];
  for (let i = 0; i < P.length; i++) {
    let p = P[i], d = c[i], last = false;
    if (d > lim) {
      const k = (lim - c[i - 1]) / (c[i] - c[i - 1] || 1);
      p = [lerp(P[i - 1][0], p[0], k), lerp(P[i - 1][1], p[1], k)];
      d = lim; last = true;
    }
    const u = d / (L || 1);
    const h = (w / 2) * Math.min(1, s + (1 - s) * (u / a), e + (1 - e) * ((1 - u) / b));
    const t = norm(sub(P[Math.min(i + 1, P.length - 1)], P[Math.max(i - 1, 0)]));
    const nr = perp(t);
    left.push([p[0] + nr[0] * h, p[1] + nr[1] * h]);
    right.push([p[0] - nr[0] * h, p[1] - nr[1] * h]);
    if (last) break;
  }
  if (left.length < 2) return '';
  return 'M' + left.map(pt).join('L') + 'L' + right.reverse().map(pt).join('L') + 'Z';
}

/* convex hull of two circles: crank arms, stays, toes */
function hull(c1, r1, c2, r2) {
  const v = sub(c2, c1), d = len(v) || 1, base = Math.atan2(v[1], v[0]);
  const b = Math.acos(clamp((r1 - r2) / d, -1, 1));
  const a1 = polar(c1, r1, base + b), a2 = polar(c2, r2, base + b);
  const b2 = polar(c2, r2, base - b), b1 = polar(c1, r1, base - b);
  const big2 = b > Math.PI / 2 ? 1 : 0, big1 = b < Math.PI / 2 ? 1 : 0;
  return `M${pt(a1)}L${pt(a2)}A${R2(r2)} ${R2(r2)} 0 ${big2} 0 ${pt(b2)}L${pt(b1)}A${R2(r1)} ${R2(r1)} 0 ${big1} 0 ${pt(a1)}Z`;
}
const circleD = (c, r) => `M${R2(c[0] - r)} ${R2(c[1])}a${r} ${r} 0 1 0 ${2 * r} 0a${r} ${r} 0 1 0 ${-2 * r} 0Z`;

/* an outline round a smooth centreline with its own width at every control point */
function limb(pts, ws, shift = 0, k = 1, cap = false) {
  const S = segs(pts, false), per = 10, P = [], W = [];
  S.forEach((g, i) => {
    for (let j = 0; j <= per; j++) {
      if (j === per && i < S.length - 1) continue;
      const u = j / per, v = 1 - u;
      P.push([0, 1].map((c) => v * v * v * g[0][c] + 3 * v * v * u * g[1][c] + 3 * v * u * u * g[2][c] + u * u * u * g[3][c]));
      W.push(lerp(ws[i], ws[i + 1], u));
    }
  });
  const left = [], right = [];
  P.forEach((p, i) => {
    const t = norm(sub(P[Math.min(i + 1, P.length - 1)], P[Math.max(i - 1, 0)])), n = perp(t);
    const c = add(p, mul(n, shift * W[i])), h = (W[i] * k) / 2;
    left.push(add(c, mul(n, h)));
    right.push(add(c, mul(n, -h)));
  });
  right.reverse();
  if (cap) {
    /* a rounded end */
    const r = R2(len(sub(left[left.length - 1], right[0])) / 2);
    return 'M' + left.map(pt).join('L') + `A${r} ${r} 0 0 0 ${pt(right[0])}L` + right.slice(1).map(pt).join('L') + 'Z';
  }
  return 'M' + left.map(pt).join('L') + 'L' + right.map(pt).join('L') + 'Z';
}
