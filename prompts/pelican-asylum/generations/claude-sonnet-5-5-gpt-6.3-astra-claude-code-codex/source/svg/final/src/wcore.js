// core: DOM helpers, maths, curves, gradients and the timeline registries.
const NS = 'http://www.w3.org/2000/svg';
const W = 1920, H = 1080, TAU = Math.PI * 2, DEG = Math.PI / 180;
const root = document.documentElement;

const n = v => Math.round(v * 100) / 100;
function el(tag, attrs, parent) {
  const e = document.createElementNS(NS, tag);
  if (attrs) for (const k in attrs) if (attrs[k] !== undefined && attrs[k] !== null) e.setAttribute(k, attrs[k]);
  if (parent) parent.appendChild(e);
  return e;
}
const G = (p, a) => el('g', a, p);
const P = (p, d, a) => el('path', Object.assign({ d }, a), p);
const C = (p, cx, cy, r, a) => el('circle', Object.assign({ cx: n(cx), cy: n(cy), r: n(r) }, a), p);
const E = (p, cx, cy, rx, ry, a) => el('ellipse', Object.assign({ cx: n(cx), cy: n(cy), rx: n(rx), ry: n(ry) }, a), p);
const R = (p, x, y, w, h, a) => el('rect', Object.assign({ x: n(x), y: n(y), width: n(w), height: n(h) }, a), p);
const L = (p, a, b, attrs) => el('line', Object.assign({ x1: n(a[0]), y1: n(a[1]), x2: n(b[0]), y2: n(b[1]) }, attrs), p);

// write an attribute only when it changes
function set(e, k, v) {
  const c = e._c || (e._c = {});
  if (c[k] === v) return;
  c[k] = v;
  if (v === null) e.removeAttribute(k); else e.setAttribute(k, v);
}

function rng(seed) {
  let a = seed >>> 0;
  return function () {
    a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
const clamp = (v, a = 0, b = 1) => v < a ? a : v > b ? b : v;
const lerp = (a, b, u) => a + (b - a) * u;
const prog = (t, a, b) => clamp((t - a) / (b - a));
const ss = u => u * u * (3 - 2 * u);
const eoc = u => 1 - Math.pow(1 - u, 3);
const eio = u => u < .5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2;
const eob = u => { const c = 1.9; return 1 + (c + 1) * Math.pow(u - 1, 3) + c * Math.pow(u - 1, 2); };

const add = (a, b) => [a[0] + b[0], a[1] + b[1]];
const sub = (a, b) => [a[0] - b[0], a[1] - b[1]];
const mul = (a, s) => [a[0] * s, a[1] * s];
const len = a => Math.hypot(a[0], a[1]);
const norm = a => { const l = len(a) || 1; return [a[0] / l, a[1] / l]; };
const perp = a => [-a[1], a[0]];
const mix = (a, b, u) => [lerp(a[0], b[0], u), lerp(a[1], b[1], u)];
const polar = (c, r, a) => [c[0] + r * Math.cos(a), c[1] + r * Math.sin(a)];
const pt = p => n(p[0]) + ' ' + n(p[1]);

function bez(p0, p1, p2, p3, t) {
  const u = 1 - t, a = u * u * u, b = 3 * u * u * t, c = 3 * u * t * t, d = t * t * t;
  return [a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0], a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]];
}
function bezT(p0, p1, p2, p3, t) {
  const u = 1 - t, a = 3 * u * u, b = 6 * u * t, c = 3 * t * t;
  return norm([a * (p1[0] - p0[0]) + b * (p2[0] - p1[0]) + c * (p3[0] - p2[0]),
    a * (p1[1] - p0[1]) + b * (p2[1] - p1[1]) + c * (p3[1] - p2[1])]);
}
const cub = (a, b, c, d) => 'M' + pt(a) + 'C' + pt(b) + ' ' + pt(c) + ' ' + pt(d);

// Catmull-Rom through points
function smooth(pts, closed, k = 1) {
  const N = pts.length, get = i => closed ? pts[(i + N) % N] : pts[clamp(i, 0, N - 1)];
  let d = 'M' + pt(pts[0]);
  const end = closed ? N : N - 1;
  for (let i = 0; i < end; i++) {
    const p0 = get(i - 1), p1 = get(i), p2 = get(i + 1), p3 = get(i + 2);
    const c1 = add(p1, mul(sub(p2, p0), k / 6)), c2 = sub(p2, mul(sub(p3, p1), k / 6));
    d += 'C' + pt(c1) + ' ' + pt(c2) + ' ' + pt(p2);
  }
  return d + (closed ? 'Z' : '');
}

// a filled, tapering stroke along a cubic
function taper(p0, p1, p2, p3, w0, w1, steps = 14, bulge = 0) {
  const left = [], right = [];
  for (let i = 0; i <= steps; i++) {
    const t = i / steps, p = bez(p0, p1, p2, p3, t), tn = bezT(p0, p1, p2, p3, clamp(t, .001, .999));
    const w = (lerp(w0, w1, t) + bulge * Math.sin(Math.PI * t)) / 2, nn = perp(tn);
    left.push(add(p, mul(nn, w))); right.push(sub(p, mul(nn, w)));
  }
  let d = 'M' + pt(left[0]);
  for (let i = 1; i < left.length; i++) d += 'L' + pt(left[i]);
  const r1 = Math.max(w1 / 2, .05);
  d += 'A' + n(r1) + ' ' + n(r1) + ' 0 0 0 ' + pt(right[steps]);
  for (let i = steps - 1; i >= 0; i--) d += 'L' + pt(right[i]);
  const r0 = Math.max(w0 / 2, .05);
  d += 'A' + n(r0) + ' ' + n(r0) + ' 0 0 0 ' + pt(left[0]);
  return d + 'Z';
}

// a vaned feather: base, direction (rad), length, width, bend, tip roundness
function feather(base, ang, L_, w, bend = 0, round = 1) {
  const d = [Math.cos(ang), Math.sin(ang)], q = perp(d);
  const at = (u, s) => [base[0] + d[0] * L_ * u + q[0] * s, base[1] + d[1] * L_ * u + q[1] * s];
  const tip = at(1, bend * .9);
  const h = w / 2;
  const path = 'M' + pt(at(0, h * .35)) +
    'C' + pt(at(.22, h * 1.12 + bend * .5)) + ' ' + pt(at(.72, h * 1.2 + bend * 1.05)) + ' ' + pt(at(.9, h * .78 * round + bend * .95)) +
    'Q' + pt(at(.99, h * .52 * round + bend * .92)) + ' ' + pt(tip) +
    'Q' + pt(at(.99, -h * .52 * round + bend * .92)) + ' ' + pt(at(.9, -h * .78 * round + bend * .9)) +
    'C' + pt(at(.72, -h * 1.05 + bend * .95)) + ' ' + pt(at(.22, -h * .95 + bend * .4)) + ' ' + pt(at(0, -h * .35)) + 'Z';
  const shaft = 'M' + pt(at(.02, 0)) + 'Q' + pt(at(.5, bend * 1.1)) + ' ' + pt(at(.93, bend * .9));
  return { d: path, shaft, tip, at };
}

// ---------- defs ----------
const defs = el('defs', null, root);
function stops(g, list) {
  for (const [o, c, a] of list) el('stop', { offset: o, 'stop-color': c, 'stop-opacity': a === undefined ? null : a }, g);
}
function lin(id, list, x1 = 0, y1 = 0, x2 = 0, y2 = 1, user = false) {
  const g = el('linearGradient', { id, x1, y1, x2, y2, gradientUnits: user ? 'userSpaceOnUse' : null }, defs);
  stops(g, list); return 'url(#' + id + ')';
}
function rad(id, list, cx = .5, cy = .5, r = .5, user = false, fx, fy) {
  const g = el('radialGradient', { id, cx, cy, r, fx, fy, gradientUnits: user ? 'userSpaceOnUse' : null }, defs);
  stops(g, list); return 'url(#' + id + ')';
}
function clip(id, d, attrs) {
  const c = el('clipPath', { id }, defs);
  const p = P(c, d, attrs);
  return { url: 'url(#' + id + ')', path: p };
}

// ---------- timeline ----------
const DRAWS = [], FADES = [], POPS = [], ANIMS = [], INK = [], PENS = [];
const anim = f => ANIMS.push(f);

// line art that draws itself on
function drawn(e, t0, dur, pen) {
  e.setAttribute('pathLength', '1');
  DRAWS.push({ e, t0, dur });
  if (pen) PENS.push({ e, t0, dur });
  return e;
}
function ink(p, d, t0, dur, w = 3, color = '#1d2750', pen = false, attrs) {
  return drawn(P(p, d, Object.assign({ fill: 'none', stroke: color, 'stroke-width': w, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, attrs)), t0, dur, pen);
}
// colour that floods in behind the line art
function flood(p, attrs) { const g = G(p, attrs); INK.push(g); return g; }
function fade(e, t0, dur = .25, to = 1) { FADES.push({ e, t0, dur, to }); return e; }
// spring up from a point
function pop(p, x, y, t0, dur = .55, rise = 0) {
  const g = G(p); POPS.push({ e: g, x, y, t0: Math.min(t0, 3.96 - dur), dur, rise }); return g;
}
