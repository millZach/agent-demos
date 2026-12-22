// Builds the island plan: heightfield, water, roads, bridges, building lots. Pure and deterministic.
import * as D from './data.js';
import { makeRng } from '../kit/rng.js';
import { noise2, fbm2, ridged2, clamp, smoothstep, mix } from '../kit/noise.js';

const HALF = 330;
const STEP = 1.25;
const N = Math.round((2 * HALF) / STEP) + 1;
const SDF_MAX = 30;
const xOf = (i) => -HALF + i * STEP;

// ---------- small geometry helpers ----------
export function segDist(px, pz, ax, az, bx, bz) {
  const dx = bx - ax, dz = bz - az;
  const l2 = dx * dx + dz * dz || 1e-9;
  const t = clamp(((px - ax) * dx + (pz - az) * dz) / l2);
  return { d: Math.hypot(px - ax - dx * t, pz - az - dz * t), t };
}
export function pointInPolygon(x, z, poly) {
  let inside = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [xi, zi] = poly[i], [xj, zj] = poly[j];
    if (zi > z !== zj > z && x < ((xj - xi) * (z - zi)) / (zj - zi) + xi) inside = !inside;
  }
  return inside;
}
function polygonDistance(x, z, poly) {
  let best = Infinity;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const d = segDist(x, z, poly[j][0], poly[j][1], poly[i][0], poly[i][1]).d;
    if (d < best) best = d;
  }
  return best;
}
function catmull(p0, p1, p2, p3, t) {
  const t2 = t * t, t3 = t2 * t;
  return p1.map((_, k) => 0.5 * (2 * p1[k] + (-p0[k] + p2[k]) * t + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t2 + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * t3));
}
/** Smooth a control polyline (any dimension) with Catmull-Rom, roughly one point every `spacing` metres. */
export function smoothPath(pts, spacing = 3, closed = false) {
  const n = pts.length;
  const at = (i) => (closed ? pts[((i % n) + n) % n] : pts[Math.max(0, Math.min(n - 1, i))]);
  const out = [];
  const segs = closed ? n : n - 1;
  for (let i = 0; i < segs; i++) {
    const len = Math.hypot(at(i + 1)[0] - at(i)[0], at(i + 1)[1] - at(i)[1]);
    const steps = Math.max(1, Math.round(len / spacing));
    for (let s = 0; s < steps; s++) out.push(catmull(at(i - 1), at(i), at(i + 1), at(i + 2), s / steps));
  }
  if (!closed) out.push(pts[n - 1].slice());
  return out;
}

// ---------- outline and its signed distance field ----------
const outline = smoothPath(D.OUTLINE_CONTROL, 6, true).map(([x, z]) => {
  const r = Math.hypot(x, z);
  const a = Math.atan2(z, x);
  const k = 1 + (fbm2(Math.cos(a) * 7.3, Math.sin(a) * 7.3, 3) * 9) / r;
  return [x * k, z * k];
});

function forBox(x0, x1, z0, z1, fn) {
  const i0 = Math.max(0, Math.ceil((x0 + HALF) / STEP)), i1 = Math.min(N - 1, Math.floor((x1 + HALF) / STEP));
  const j0 = Math.max(0, Math.ceil((z0 + HALF) / STEP)), j1 = Math.min(N - 1, Math.floor((z1 + HALF) / STEP));
  for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) fn(j * N + i, xOf(i), xOf(j));
}

const sdf = new Float32Array(N * N);
{
  const inside = new Uint8Array(N * N);
  for (let j = 0; j < N; j++) {
    const z = xOf(j);
    const xs = [];
    for (let a = 0, b = outline.length - 1; a < outline.length; b = a++) {
      const [ax, az] = outline[a], [bx, bz] = outline[b];
      if (az > z !== bz > z) xs.push(((bx - ax) * (z - az)) / (bz - az) + ax);
    }
    xs.sort((p, q) => p - q);
    for (let k = 0; k + 1 < xs.length; k += 2) {
      const i0 = Math.max(0, Math.ceil((xs[k] + HALF) / STEP)), i1 = Math.min(N - 1, Math.floor((xs[k + 1] + HALF) / STEP));
      for (let i = i0; i <= i1; i++) inside[j * N + i] = 1;
    }
  }
  const dist = new Float32Array(N * N).fill(SDF_MAX);
  for (let a = 0, b = outline.length - 1; a < outline.length; b = a++) {
    const [ax, az] = outline[b], [bx, bz] = outline[a];
    forBox(Math.min(ax, bx) - SDF_MAX, Math.max(ax, bx) + SDF_MAX, Math.min(az, bz) - SDF_MAX, Math.max(az, bz) + SDF_MAX, (idx, x, z) => {
      const d = segDist(x, z, ax, az, bx, bz).d;
      if (d < dist[idx]) dist[idx] = d;
    });
  }
  for (let i = 0; i < N * N; i++) sdf[i] = inside[i] ? dist[i] : -dist[i];
}

function bilinear(arr, x, z) {
  const fx = clamp((x + HALF) / STEP, 0, N - 1.001), fz = clamp((z + HALF) / STEP, 0, N - 1.001);
  const i = Math.floor(fx), j = Math.floor(fz), u = fx - i, v = fz - j;
  const a = arr[j * N + i], b = arr[j * N + i + 1], c = arr[(j + 1) * N + i], d = arr[(j + 1) * N + i + 1];
  return (a * (1 - u) + b * u) * (1 - v) + (c * (1 - u) + d * u) * v;
}

/** Signed distance to the island edge: positive on land, capped at +-30. */
const rimDistance = (x, z) => (Math.abs(x) > HALF || Math.abs(z) > HALF ? -SDF_MAX : bilinear(sdf, x, z));

// ---------- water plan ----------
const lake = { ...D.LAKE, polygon: smoothPath(D.LAKE.control, 4, true) };
// x and z follow a smooth curve, level and width stay linear, so pools are flat and drops are clean
const smoothRiver = (pts) => {
  const out = [];
  for (let i = 0; i + 1 < pts.length; i++) {
    const p0 = pts[Math.max(0, i - 1)], a = pts[i], b = pts[i + 1], p3 = pts[Math.min(pts.length - 1, i + 2)];
    const steps = Math.max(1, Math.round(Math.hypot(b[0] - a[0], b[1] - a[1]) / 3));
    for (let s = 0; s < steps; s++) {
      const u = s / steps, q = catmull(p0, a, b, p3, u);
      out.push([q[0], q[1], mix(a[2], b[2], u), mix(a[3], b[3], u)]);
    }
  }
  out.push(pts[pts.length - 1].slice());
  return out;
};
const rivers = D.RIVERS.map((r) => ({ ...r, pts: smoothRiver(r.pts) }));
// short steep steps in a river: little waterfalls for the water builder
const cascades = D.RIVERS.flatMap((r) => r.pts.slice(1).map((b, i) => {
  const a = r.pts[i], len = Math.hypot(b[0] - a[0], b[1] - a[1]);
  if (a[2] - b[2] < 2 || len > 8) return null;
  return { river: r.name, x: (a[0] + b[0]) / 2, z: (a[1] + b[1]) / 2, top: a[2], bottom: b[2], dir: [(b[0] - a[0]) / len, (b[1] - a[1]) / len], width: (a[3] + b[3]) / 2 };
}).filter(Boolean));
const canals = D.CANALS.map((c) => ({ ...c, pts: smoothPath(c.pts, 4) }));
const ponds = D.PONDS;

function polylineInfo(x, z, pts) {
  let best = null;
  for (let i = 0; i + 1 < pts.length; i++) {
    const a = pts[i], b = pts[i + 1];
    const { d, t } = segDist(x, z, a[0], a[1], b[0], b[1]);
    if (!best || d < best.d) best = { d, t, i };
  }
  return best;
}

/** What water covers (x,z)? {type:'lake'|'river'|'canal'|'pond', name, level} or null. */
function waterAt(x, z, margin = 0) {
  if (pointInPolygon(x, z, lake.polygon) || (margin > 0 && polygonDistance(x, z, lake.polygon) < margin)) return { type: 'lake', name: 'lake', level: lake.level };
  for (const p of ponds) if (Math.hypot(x - p.x, z - p.z) < p.r + margin) return { type: 'pond', name: p.name, level: p.level };
  for (const c of canals) {
    const q = polylineInfo(x, z, c.pts);
    if (q.d < c.width / 2 + margin) return { type: 'canal', name: c.name, level: c.level };
  }
  for (const r of rivers) {
    const q = polylineInfo(x, z, r.pts);
    const a = r.pts[q.i], b = r.pts[q.i + 1];
    if (q.d < mix(a[3], b[3], q.t) / 2 + margin) return { type: 'river', name: r.name, level: mix(a[2], b[2], q.t) };
  }
  return null;
}

// ---------- roads ----------
const roads = D.ROADS.map((r) => ({ ...r, pts: r.kind === 'path' ? smoothPath(r.pts, 3) : r.pts.map((p) => p.slice()) }));
/** Nearest road: d = distance to centreline, edge = distance to its edge (negative when on it). */
function roadDistance(x, z, skip = null) {
  let best = { d: Infinity, edge: Infinity, road: null };
  for (const r of roads) {
    if (r === skip) continue;
    for (let i = 0; i + 1 < r.pts.length; i++) {
      const d = segDist(x, z, r.pts[i][0], r.pts[i][1], r.pts[i + 1][0], r.pts[i + 1][1]).d;
      if (d - r.width / 2 < best.edge) best = { d, edge: d - r.width / 2, road: r };
    }
  }
  return best;
}

// ---------- heightfield ----------
const terraceZ = (x) => -24 + 4 * Math.sin(x / 37);
const CITY = { low: 2.6, high: 8 };

function mountainHeight(x, z) {
  let m = 0;
  const warp = fbm2(x / 46, z / 46, 3) * 0.2;
  for (const [cx, cz, rx, rz, h] of D.MOUNTAIN_PEAKS) {
    const d = Math.hypot((x - cx) / rx, (z - cz) / rz) + warp;
    if (d < 1) {
      const v = h * Math.pow(1 - Math.max(0, d), 1.55);
      m = Math.max(m, v) + Math.min(m, v) * 0.18;
    }
  }
  if (m <= 0.01) return 0;
  m += (ridged2(x / 34, z / 34, 4) - 0.55) * m * 0.34;
  const step = 9, t = m / step;
  const terr = (Math.floor(t) + smoothstep(0.2, 0.8, t - Math.floor(t))) * step;
  return Math.max(0, mix(m, terr, 0.4 * smoothstep(20, 55, m)));
}

function naturalHeight(x, z) {
  const base = 4.2 + fbm2(x / 115, z / 115, 4) * 6 + fbm2(x / 27, z / 27, 3) * 1.0 + 6 * smoothstep(-175, -295, x);
  return base + mountainHeight(x, z);
}

const H = new Float32Array(N * N);
for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) H[j * N + i] = naturalHeight(xOf(i), xOf(j));

function flattenRect({ x0, x1, z0, z1 }, y, blend) {
  forBox(x0 - blend, x1 + blend, z0 - blend, z1 + blend, (k, x, z) => {
    const dx = Math.max(x0 - x, 0, x - x1), dz = Math.max(z0 - z, 0, z - z1);
    const w = 1 - smoothstep(0, blend, Math.hypot(dx, dz));
    if (w > 0) H[k] = mix(H[k], typeof y === 'function' ? y(x, z) : y, w);
  });
}
function flattenCircle(cx, cz, r, y, blend) {
  forBox(cx - r - blend, cx + r + blend, cz - r - blend, cz + r + blend, (k, x, z) => {
    const w = 1 - smoothstep(r, r + blend, Math.hypot(x - cx, z - cz));
    if (w > 0) H[k] = mix(H[k], y, w);
  });
}
function flattenPoly(poly, y, blend) {
  const xs = poly.map((p) => p[0]), zs = poly.map((p) => p[1]);
  forBox(Math.min(...xs) - blend, Math.max(...xs) + blend, Math.min(...zs) - blend, Math.max(...zs) + blend, (k, x, z) => {
    const d = pointInPolygon(x, z, poly) ? 0 : polygonDistance(x, z, poly);
    const w = 1 - smoothstep(0, blend, d);
    if (w > 0) H[k] = mix(H[k], typeof y === 'function' ? y(x, z) : y, w);
  });
}
/** Flatten a ramp along a path whose points are [x, z, y]. */
function flattenPath(pts, halfWidth, blend) {
  const touched = new Map();
  const reach = halfWidth + blend;
  for (let i = 0; i + 1 < pts.length; i++) {
    const a = pts[i], b = pts[i + 1];
    forBox(Math.min(a[0], b[0]) - reach, Math.max(a[0], b[0]) + reach, Math.min(a[1], b[1]) - reach, Math.max(a[1], b[1]) + reach, (k, x, z) => {
      const q = segDist(x, z, a[0], a[1], b[0], b[1]);
      if (q.d > reach) return;
      const prev = touched.get(k);
      if (!prev || q.d < prev.d) touched.set(k, { d: q.d, y: mix(a[2], b[2], q.t) });
    });
  }
  for (const [k, v] of touched) H[k] = mix(H[k], v.y, 1 - smoothstep(halfWidth, reach, v.d));
}

// village basin and city terraces
flattenPoly(D.VILLAGE_ZONE, (x, z) => 6.0 + 4.2 * smoothstep(-165, -268, x) + fbm2(x / 40, z / 40, 3) * 1.1, 34);
flattenPoly(D.CITY_ZONE, (x, z) => mix(CITY.high, CITY.low, smoothstep(terraceZ(x) - 0.9, terraceZ(x) + 0.4, z)), 12);
flattenRect(D.CASTLE.platform, D.CASTLE.y, 0.9);
flattenRect(D.TEMPLE.rect, D.TEMPLE.y, 12);
flattenRect(D.GRAND_PAGODA.platform, D.GRAND_PAGODA.y, 0.9);
flattenCircle(D.SHRINE.x, D.SHRINE.z, D.SHRINE.r, D.SHRINE.y, 13);

// stairs ramps where city streets climb the upper terrace
const stairs = [];
for (const x of [43, 55, 108, 186, 232]) {
  const zT = terraceZ(x);
  const road = roads.find((r) => r.kind !== 'path' && r.pts.some((p, i) => i && segDist(x, zT, r.pts[i - 1][0], r.pts[i - 1][1], p[0], p[1]).d < 3));
  if (!road) continue;
  const zTop = zT - 6, zBot = zT + 5, w = road.width - 0.8;
  flattenPath([[x, zTop - 0.6, CITY.high], [x, zTop, CITY.high], [x, zBot, CITY.low], [x, zBot + 0.6, CITY.low]], w / 2 + 0.6, 0.7);
  stairs.push({ a: [x, CITY.low, zBot], b: [x, CITY.high, zTop], width: w, kind: 'city' });
}
// castle and pagoda stairs
flattenPath([[159, -48, CITY.high], [160, -52, CITY.high], [160, -66, D.CASTLE.y], [160, -70, D.CASTLE.y]], 3.6, 0.8);
stairs.push({ a: [160, CITY.high, -52], b: [160, D.CASTLE.y, -66], width: 5.5, kind: 'castle' });
flattenPath([[78, -48, CITY.high], [78, -49.5, CITY.high], [78, -52.5, D.GRAND_PAGODA.y], [78, -54, D.GRAND_PAGODA.y]], 4.4, 0.7);
stairs.push({ a: [78, CITY.high, -49.5], b: [78, D.GRAND_PAGODA.y, -52.5], width: 7.5, kind: 'pagoda' });

// torii path up the mountain: [x, y, z] points
const toriiPath = (() => {
  const pts = smoothPath(D.TORII_PATH, 2.2);
  const len = [0];
  for (let i = 1; i < pts.length; i++) len.push(len[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
  const total = len[len.length - 1];
  const y0 = bilinear(H, pts[0][0], pts[0][1]);
  return pts.map((p, i) => [p[0], mix(y0, D.SHRINE.y, len[i] / total), p[1]]);
})();
flattenPath(toriiPath.map((p) => [p[0], p[2], p[1]]), 2.6, 7);

// giant sakura mound
{
  const g = D.GIANT_SAKURA;
  forBox(g.x - 55, g.x + 55, g.z - 55, g.z + 55, (k, x, z) => { H[k] += g.mound * Math.exp(-(((x - g.x) ** 2 + (z - g.z) ** 2) / g.moundRadius ** 2)); });
}
// rocky lip at the rim
for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
  const k = j * N + i;
  if (sdf[k] < 7 && sdf[k] > -5) H[k] += Math.max(0, ridged2(xOf(i) / 9, xOf(j) / 9, 3) - 0.45) * 2.6 * (1 - smoothstep(2, 7, sdf[k]));
}
// flat pads under village buildings and fields
const villagePads = [...D.VILLAGE_HOUSES.map(([x, z, yaw, w, d]) => ({ x, z, yaw, w, d })), { ...D.TEA_HOUSE }];
for (const h of villagePads) {
  h.y = bilinear(H, h.x, h.z);
  flattenCircle(h.x, h.z, Math.hypot(h.w, h.d) / 2 + 0.8, h.y, 4);
}
const fields = D.FIELDS.map((f) => ({ ...f, y: bilinear(H, f.x, f.z) }));
for (const f of fields) flattenCircle(f.x, f.z, Math.hypot(f.w, f.d) / 2, f.y, 5);

// rice terraces
const paddies = [];
{
  const P = D.PADDY_REGION;
  const wiggle = (z) => 5 * Math.sin(z / 21) + 2.4 * Math.sin(z / 8.5 + 1.3);
  const levelOf = (k) => P.top - k * P.drop;
  const maxBand = Math.floor((P.x1 - P.x0) / P.band);
  forBox(P.x0 - 16, P.x1 + 10, P.z0 - 8, P.z1 + 8, (idx, x, z) => {
    const u = x - P.x0 + wiggle(z);
    const k = clamp(Math.floor(u / P.band), 0, maxBand);
    const into = u - Math.floor(u / P.band) * P.band;
    const rim = smoothstep(9, 20, sdf[idx]);
    const inX = smoothstep(-9, 0, u) * (1 - smoothstep((maxBand + 1) * P.band, (maxBand + 1) * P.band + 7, u));
    const inZ = smoothstep(P.z0 - 7, P.z0, z) * (1 - smoothstep(P.z1, P.z1 + 7, z));
    const w = inX * inZ * rim;
    if (w <= 0) return;
    const offset = (k * 13) % P.segment;
    const along = (((z - P.z0 + offset) % P.segment) + P.segment) % P.segment;
    const levee = into < 1.1 || into > P.band - 1.1 || along < 1.0 || along > P.segment - 1.0;
    H[idx] = mix(H[idx], levelOf(k) + (levee ? 0.22 : -0.35), w);
  });
  for (let k = 0; k <= maxBand; k++) {
    const offset = (k * 13) % P.segment;
    for (let seg = 0; seg < 8; seg++) {
      const za = Math.max(P.z0, P.z0 - offset + seg * P.segment + 1.0);
      const zb = Math.min(P.z1, P.z0 - offset + (seg + 1) * P.segment - 1.0);
      if (za > P.z1) break;
      if (zb - za < 6) continue;
      const left = [], right = [];
      let ok = true;
      for (let s = 0; s <= 6; s++) {
        const z = mix(za, zb, s / 6);
        const xl = P.x0 + k * P.band - wiggle(z) + 1.2, xr = xl + P.band - 2.4;
        if (rimDistance(xl, z) < 19 || rimDistance(xr, z) < 19) ok = false;
        left.push([xl, z]); right.push([xr, z]);
      }
      if (ok) paddies.push({ polygon: [...left, ...right.reverse()], level: levelOf(k), band: k });
    }
  }
}

// village paths: level across their width
for (const r of roads) {
  if (r.kind !== 'path') continue;
  const ys = r.pts.map((p) => bilinear(H, p[0], p[1]));
  const smooth = ys.map((_, i) => { let s = 0, n = 0; for (let k = -3; k <= 3; k++) if (ys[i + k] !== undefined) { s += ys[i + k]; n++; } return s / n; });
  flattenPath(r.pts.map((p, i) => [p[0], p[1], smooth[i]]), r.width / 2 + 0.3, 2.4);
}

// lake bed and shore
{
  const xs = lake.polygon.map((p) => p[0]), zs = lake.polygon.map((p) => p[1]);
  forBox(Math.min(...xs) - 16, Math.max(...xs) + 16, Math.min(...zs) - 16, Math.max(...zs) + 16, (k, x, z) => {
    const d = polygonDistance(x, z, lake.polygon);
    if (pointInPolygon(x, z, lake.polygon)) { H[k] = Math.min(H[k], -Math.min(4.5, 0.6 + d * 0.22)); return; }
    const quay = x > 3 && z > 46 && z < 134;
    if (!quay && d < 16) H[k] = mix(0.55 + fbm2(x / 9, z / 9, 2) * 0.35, H[k], smoothstep(0.5, 16, d));
  });
}
// river banks first, then every channel, so a bank never dams another stream
const riverPass = (fn) => {
  for (const r of rivers) {
    const touched = new Map();
    for (let i = 0; i + 1 < r.pts.length; i++) {
      const a = r.pts[i], b = r.pts[i + 1], reach = Math.max(a[3], b[3]) / 2 + (r.bank || 6);
      forBox(Math.min(a[0], b[0]) - reach, Math.max(a[0], b[0]) + reach, Math.min(a[1], b[1]) - reach, Math.max(a[1], b[1]) + reach, (k, x, z) => {
        const q = segDist(x, z, a[0], a[1], b[0], b[1]);
        const hw = mix(a[3], b[3], q.t) / 2, edge = q.d - hw;
        const prev = touched.get(k);
        if (!prev || edge < prev.edge) touched.set(k, { edge, level: mix(a[2], b[2], q.t), x, z });
      });
    }
    for (const [k, v] of touched) fn(k, v, r.bank || 6);
  }
};
riverPass((k, { edge, level, x, z }, bank) => {
  // no banks inside the lake: they would stand out of it as spits and steps where a river runs in or out
  if (edge <= 0 || edge > bank || pointInPolygon(x, z, lake.polygon)) return;
  H[k] = mix(level + 0.55, H[k], smoothstep(0.6, bank, edge));
});
riverPass((k, { edge, level }) => {
  if (edge < 0.7) H[k] = Math.min(H[k], level - 0.25 - 1.3 * smoothstep(0.7, -3.5, edge));
});
for (const c of canals) {
  for (let i = 0; i + 1 < c.pts.length; i++) {
    const a = c.pts[i], b = c.pts[i + 1], reach = c.width / 2 + 1;
    forBox(Math.min(a[0], b[0]) - reach, Math.max(a[0], b[0]) + reach, Math.min(a[1], b[1]) - reach, Math.max(a[1], b[1]) + reach, (k, x, z) => {
      if (segDist(x, z, a[0], a[1], b[0], b[1]).d < c.width / 2 + 0.5) H[k] = Math.min(H[k], c.level - 1.5);
    });
  }
}
for (const p of ponds) {
  forBox(p.x - p.r, p.x + p.r, p.z - p.r, p.z + p.r, (k, x, z) => {
    const d = Math.hypot(x - p.x, z - p.z);
    if (d < p.r) H[k] = Math.min(H[k], p.level - 0.25 - 0.9 * smoothstep(p.r, p.r * 0.5, d));
  });
}

// ---------- heights and queries ----------
function isletRadius(it, a) { return it.r * (1 + 0.2 * noise2(Math.cos(a) * 1.9 + it.seed, Math.sin(a) * 1.9)); }
function isletHeight(it, x, z) {
  const dx = x - it.x, dz = z - it.z, d = Math.hypot(dx, dz);
  if (d > it.r * 1.25) return null;
  const R = isletRadius(it, Math.atan2(dz, dx));
  if (d > R) return null;
  return it.y + fbm2(x / 19 + it.seed, z / 19, 3) * 2.4 * smoothstep(0.3, 0.8, d / R) + (1 - (d / R) ** 2) * 1.6;
}
/** Ground height of the main island or an islet. Returns -200 off any land. */
function heightAt(x, z) {
  if (rimDistance(x, z) > -0.6) return bilinear(H, x, z);
  for (const it of D.ISLETS) {
    const h = isletHeight(it, x, z);
    if (h !== null) return h;
  }
  return -200;
}
const isLand = (x, z) => rimDistance(x, z) > 0 || D.ISLETS.some((it) => isletHeight(it, x, z) !== null);
function normalAt(x, z, out = { x: 0, y: 1, z: 0 }) {
  const e = STEP;
  const nx = heightAt(x - e, z) - heightAt(x + e, z), nz = heightAt(x, z - e) - heightAt(x, z + e), ny = 2 * e;
  const l = Math.hypot(nx, ny, nz);
  out.x = nx / l; out.y = ny / l; out.z = nz / l;
  return out;
}
const slopeAt = (x, z) => 1 - normalAt(x, z).y;

// ---------- bridges where roads cross water ----------
const bridges = [];
for (const r of roads) {
  const samples = [];
  for (let i = 0; i + 1 < r.pts.length; i++) {
    const a = r.pts[i], b = r.pts[i + 1], len = Math.hypot(b[0] - a[0], b[1] - a[1]);
    for (let s = 0; s < len; s += 0.5) samples.push([mix(a[0], b[0], s / len), mix(a[1], b[1], s / len)]);
  }
  let run = null;
  for (let i = 0; i < samples.length; i++) {
    const w = waterAt(samples[i][0], samples[i][1], 0.3);
    if (w && !run) run = { start: i, level: w.level };
    if (!w && run) {
      const a = samples[Math.max(0, run.start - 4)], b = samples[Math.min(samples.length - 1, i + 3)];
      const span = Math.hypot(b[0] - a[0], b[1] - a[1]);
      if (span > 4.5 && span < 40 && run.start > 0) {
        bridges.push({ a: [a[0], bilinear(H, a[0], a[1]), a[1]], b: [b[0], bilinear(H, b[0], b[1]), b[1]], width: Math.max(2.4, r.width * (r.kind === 'path' ? 1 : 0.8)), road: r.name, kind: r.kind === 'path' ? 'village' : 'city', waterLevel: run.level, span });
      }
      run = null;
    }
  }
}
const isletBridges = D.ISLET_BRIDGES.map((b) => {
  const it = D.ISLETS.find((i) => i.name === b.islet);
  return { ...b, a: [b.from[0], bilinear(H, b.from[0], b.from[1]), b.from[1]], b: [b.to[0], isletHeight(it, b.to[0], b.to[1]) ?? it.y, b.to[1]] };
});

// ---------- waterfalls pouring off the rim ----------
function rimExit(name, pts, width, level) {
  for (let i = 0; i + 1 < pts.length; i++) {
    const a = pts[i], b = pts[i + 1];
    for (let s = 0; s <= 20; s++) {
      const x = mix(a[0], b[0], s / 20), z = mix(a[1], b[1], s / 20);
      if (rimDistance(x, z) < 0.3) {
        const l = Math.hypot(b[0] - a[0], b[1] - a[1]);
        return { name, x, y: level, z, dir: [(b[0] - a[0]) / l, (b[1] - a[1]) / l], width };
      }
    }
  }
  return null;
}
const falls = [
  rimExit('river-fall', rivers[1].pts, 11, -1.1),
  rimExit('east-fall', canals[0].pts, 8, 0.3),
  rimExit('south-east-fall', canals[1].pts, 6, 0.3),
].filter(Boolean);

// ---------- building lots ----------
function rectCorners(x, z, w, d, yaw) {
  const c = Math.cos(yaw), s = Math.sin(yaw);
  return [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([sx, sz]) => [x + (sx * w / 2) * c + (sz * d / 2) * s, z - (sx * w / 2) * s + (sz * d / 2) * c]);
}
function obbOverlap(a, b) {
  for (const poly of [a, b]) for (let i = 0; i < 4; i++) {
    const p = poly[i], q = poly[(i + 1) % 4];
    const ax = q[1] - p[1], az = p[0] - q[0];
    let a0 = Infinity, a1 = -Infinity, b0 = Infinity, b1 = -Infinity;
    for (const v of a) { const t = v[0] * ax + v[1] * az; a0 = Math.min(a0, t); a1 = Math.max(a1, t); }
    for (const v of b) { const t = v[0] * ax + v[1] * az; b0 = Math.min(b0, t); b1 = Math.max(b1, t); }
    if (a1 < b0 || b1 < a0) return false;
  }
  return true;
}

const lots = [];
{
  const rng = makeRng('city-lots');
  const reserved = [
    ...D.PLAZAS, D.TEMPLE.rect, D.GRAND_PAGODA.platform,
    { x0: D.CASTLE.platform.x0 - 3, x1: D.CASTLE.platform.x1 + 3, z0: D.CASTLE.platform.z0 - 3, z1: D.CASTLE.platform.z1 + 3 },
    ...stairs.map((s) => ({ x0: s.a[0] - s.width / 2 - 1, x1: s.a[0] + s.width / 2 + 1, z0: Math.min(s.a[2], s.b[2]) - 2, z1: Math.max(s.a[2], s.b[2]) + 2 })),
    ...D.HANAMI_LAWNS.map((l) => ({ x0: l.x - l.r, x1: l.x + l.r, z0: l.z - l.r, z1: l.z + l.r })),
  ].map((r) => [[r.x0, r.z0], [r.x1, r.z0], [r.x1, r.z1], [r.x0, r.z1]]);

  const tryLot = (x, z, w, d, yaw, kindBias) => {
    const corners = rectCorners(x, z, w, d, yaw);
    const probes = [...corners, [x, z]];
    for (let i = 0; i < 4; i++) probes.push([(corners[i][0] + corners[(i + 1) % 4][0]) / 2, (corners[i][1] + corners[(i + 1) % 4][1]) / 2]);
    let lo = Infinity, hi = -Infinity;
    for (const [px, pz] of probes) {
      if (!pointInPolygon(px, pz, D.CITY_ZONE) || rimDistance(px, pz) < 7) return false;
      const h = bilinear(H, px, pz);
      lo = Math.min(lo, h); hi = Math.max(hi, h);
    }
    if (hi - lo > 0.45) return false;
    const grown = rectCorners(x, z, w + 0.25, d + 0.25, yaw);
    for (const o of lots) if (Math.abs(o.x - x) < 20 && Math.abs(o.z - z) < 20 && obbOverlap(grown, o.corners)) return false;
    if (reserved.some((r) => obbOverlap(corners, r))) return false;
    for (const [px, pz] of probes) {
      if (roadDistance(px, pz).edge < 0.35) return false;
      if (waterAt(px, pz, 1.4)) return false;
    }
    const roll = rng();
    const main = kindBias === 'avenue';
    const kind = main ? (roll < 0.62 ? 'shop' : roll < 0.8 ? 'inn' : 'machiya') : roll < 0.55 ? 'machiya' : roll < 0.72 ? 'shop' : roll < 0.87 ? 'house' : 'kura';
    const floors = main ? rng.int(2, 3) : kind === 'house' || kind === 'kura' ? rng.int(1, 2) : rng.int(1, 2) + (rng.chance(0.14) ? 1 : 0);
    lots.push({ x, z, y: bilinear(H, x, z), w, d, yaw, kind, floors, seed: lots.length + 1, corners });
    return true;
  };

  const frontRoads = roads.filter((r) => r.kind !== 'path').sort((a, b) => b.width - a.width);
  for (const road of frontRoads) {
    for (let i = 0; i + 1 < road.pts.length; i++) {
      const a = road.pts[i], b = road.pts[i + 1], len = Math.hypot(b[0] - a[0], b[1] - a[1]);
      const tx = (b[0] - a[0]) / len, tz = (b[1] - a[1]) / len;
      for (const side of [1, -1]) {
        const nx = -tz * side, nz = tx * side;
        let s = 1;
        while (s < len - 3) {
          const w = rng.float(6.4, 11), d = rng.float(7.6, 11);
          const off = road.width / 2 + 0.6 + d / 2;
          const x = a[0] + tx * (s + w / 2) + nx * off, z = a[1] + tz * (s + w / 2) + nz * off;
          if (tryLot(x, z, w, d, Math.atan2(-nx, -nz), road.kind)) s += w + rng.float(0.25, 0.9);
          else s += 1.6;
        }
      }
    }
  }
  // back buildings filling the blocks
  for (let i = 0; i < 7000 && lots.length < 330; i++) {
    const x = rng.float(14, 292), z = rng.float(-112, 208);
    if (!pointInPolygon(x, z, D.CITY_ZONE)) continue;
    const near = roadDistance(x, z);
    if (near.edge > 26 || near.edge < 3 || !near.road) continue;
    let yaw = 0, best = Infinity;
    for (let k = 0; k + 1 < near.road.pts.length; k++) {
      const a = near.road.pts[k], b = near.road.pts[k + 1];
      const q = segDist(x, z, a[0], a[1], b[0], b[1]);
      if (q.d < best) { best = q.d; yaw = Math.abs(b[0] - a[0]) > Math.abs(b[1] - a[1]) ? (mix(a[1], b[1], q.t) > z ? 0 : Math.PI) : mix(a[0], b[0], q.t) > x ? Math.PI / 2 : -Math.PI / 2; }
    }
    tryLot(x, z, rng.float(5, 8.5), rng.float(4.8, 7.5), yaw, 'back');
  }
}

// ---------- suggested planting lines ----------
function offsetLine(pts, off) {
  return pts.map((p, i) => {
    const a = pts[Math.max(0, i - 1)], b = pts[Math.min(pts.length - 1, i + 1)];
    const l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
    return [p[0] - ((b[1] - a[1]) / l) * off, p[1] + ((b[0] - a[0]) / l) * off];
  });
}
const plantLines = [];
for (const c of canals) for (const s of [1, -1]) plantLines.push({ kind: 'sakura', name: c.name, spacing: 11, pts: offsetLine(c.pts, s * (c.width / 2 + 1.7)) });
for (const s of [1, -1]) plantLines.push({ kind: 'sakura', name: 'avenue', spacing: 13, pts: offsetLine([[20, 74], [140, 74], [262, 74]], s * 3.9) });
plantLines.push({ kind: 'sakura', name: 'lake-shore', spacing: 10, pts: offsetLine(roads.find((r) => r.name === 'lake-path').pts, 3.2) });
plantLines.push({ kind: 'willow', name: 'quay', spacing: 12, pts: [[9, 56], [9, 128]] });
for (const s of [1, -1]) plantLines.push({ kind: 'sakura', name: 'temple', spacing: 9, pts: offsetLine(roads.find((r) => r.name === 'temple-road').pts, s * 3.6) });
for (const s of [1, -1]) plantLines.push({ kind: 'sakura', name: 'village', spacing: 17, pts: offsetLine(roads.find((r) => r.name === 'village-road').pts, s * 4) });

function zoneAt(x, z) {
  const w = waterAt(x, z);
  if (w) return w.type === 'lake' ? 'lake' : 'water';
  if (rimDistance(x, z) <= 0) return 'sky';
  if (paddies.some((p) => pointInPolygon(x, z, p.polygon))) return 'paddy';
  const t = D.TEMPLE.rect;
  if (x > t.x0 && x < t.x1 && z > t.z0 && z < t.z1) return 'temple';
  if (Math.hypot(x - D.SHRINE.x, z - D.SHRINE.z) < D.SHRINE.r + 4) return 'shrine';
  if (pointInPolygon(x, z, D.CITY_ZONE)) return 'city';
  if (Math.hypot(x - D.BAMBOO_GROVE.x, z - D.BAMBOO_GROVE.z) < D.BAMBOO_GROVE.r) return 'bamboo';
  if (pointInPolygon(x, z, D.VILLAGE_ZONE)) return 'village';
  if (mountainHeight(x, z) > 9) return 'mountain';
  if (D.HANAMI_LAWNS.some((l) => Math.hypot(x - l.x, z - l.z) < l.r)) return 'lawn';
  if (rimDistance(x, z) < 9) return 'rim';
  return 'meadow';
}

export const layout = {
  ...D,
  grid: { half: HALF, step: STEP, n: N, heights: H, sdf },
  outline, lake, rivers, cascades, canals, ponds, roads, bridges, isletBridges, stairs, falls, lots, paddies, toriiPath, plantLines,
  villagePads, fields,
  heightAt, isLand, rimDistance, normalAt, slopeAt, waterAt, roadDistance, zoneAt, isletHeight, isletRadius, smoothPath, pointInPolygon, segDist,
  terraceZ, mountainHeight,
};
export default layout;
