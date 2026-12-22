// Geometry helpers. All UVs are in METRES (shared textures set their own repeat), all geometries are indexed and carry a white colour attribute.
import * as THREE from 'three';

const _c = new THREE.Color();

/** Accumulates vertices and triangles. vert() returns the index. Call build() once. */
export class Builder {
  constructor() { this.pos = []; this.uvs = []; this.idx = []; }
  vert(x, y, z, u = 0, v = 0) { this.pos.push(x, y, z); this.uvs.push(u, v); return this.pos.length / 3 - 1; }
  tri(a, b, c) { this.idx.push(a, b, c); }
  /** a,b,c,d counter-clockwise seen from the front. */
  quad(a, b, c, d) { this.idx.push(a, b, c, a, c, d); }
  /** grid[j][i] of [x,y,z,u,v]; faces point along (di x dj). */
  grid(rows, flip = false) {
    const ids = rows.map((r) => r.map((p) => this.vert(p[0], p[1], p[2], p[3], p[4])));
    for (let j = 0; j + 1 < ids.length; j++) for (let i = 0; i + 1 < ids[j].length; i++) {
      const a = ids[j][i], b = ids[j][i + 1], c = ids[j + 1][i + 1], d = ids[j + 1][i];
      if (flip) this.quad(a, d, c, b); else this.quad(a, b, c, d);
    }
  }
  get empty() { return this.idx.length === 0; }
  build() {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(this.pos, 3));
    g.setAttribute('uv', new THREE.Float32BufferAttribute(this.uvs, 2));
    g.setIndex(this.idx);
    g.computeVertexNormals();
    return ensure(g);
  }
}

/** Make sure a geometry has index, normal, uv and colour so it can be merged and used with kit materials. */
export function ensure(g) {
  const n = g.attributes.position.count;
  if (!g.index) g.setIndex([...Array(n).keys()]);
  if (!g.attributes.normal) g.computeVertexNormals();
  if (!g.attributes.uv) g.setAttribute('uv', new THREE.Float32BufferAttribute(new Float32Array(n * 2), 2));
  if (!g.attributes.color) g.setAttribute('color', new THREE.Float32BufferAttribute(new Float32Array(n * 3).fill(1), 3));
  g.clearGroups();
  return g;
}

/** Multiply the vertex colours of a geometry by a colour (hex, Color or [r,g,b]). Returns the geometry. */
export function paint(g, color) {
  ensure(g);
  if (Array.isArray(color)) _c.setRGB(color[0], color[1], color[2]); else _c.set(color);
  const a = g.attributes.color;
  for (let i = 0; i < a.count; i++) a.setXYZ(i, a.getX(i) * _c.r, a.getY(i) * _c.g, a.getZ(i) * _c.b);
  return g;
}

/** Scale UVs so that they measure metres. */
function scaleUv(g, su, sv, from = 0, to = g.attributes.uv.count) {
  const uv = g.attributes.uv;
  for (let i = from; i < to; i++) uv.setXY(i, uv.getX(i) * su, uv.getY(i) * sv);
}

/** Box centred on x/z with its BASE at y=0 (set centered:true for a fully centred box). */
export function box(w, h, d, { centered = false, ws = 1, hs = 1, ds = 1 } = {}) {
  const g = new THREE.BoxGeometry(w, h, d, ws, hs, ds);
  const dims = [[d, h], [d, h], [w, d], [w, d], [w, h], [w, h]];
  let o = 0;
  const counts = [(ds + 1) * (hs + 1), (ds + 1) * (hs + 1), (ws + 1) * (ds + 1), (ws + 1) * (ds + 1), (ws + 1) * (hs + 1), (ws + 1) * (hs + 1)];
  counts.forEach((n, i) => { scaleUv(g, dims[i][0], dims[i][1], o, o + n); o += n; });
  if (!centered) g.translate(0, h / 2, 0);
  return ensure(g);
}

/** Cylinder/cone with its base at y=0. */
export function cylinder(rTop, rBottom, h, segments = 12, { open = false, heightSegments = 1 } = {}) {
  const g = new THREE.CylinderGeometry(rTop, rBottom, h, segments, heightSegments, open);
  const side = (segments + 1) * (heightSegments + 1);
  scaleUv(g, Math.PI * (rTop + rBottom), h, 0, side);
  if (g.attributes.uv.count > side) scaleUv(g, rBottom * 2, rBottom * 2, side);
  g.translate(0, h / 2, 0);
  return ensure(g);
}

export function sphere(r, ws = 12, hs = 8) {
  const g = new THREE.SphereGeometry(r, ws, hs);
  scaleUv(g, Math.PI * 2 * r, Math.PI * r);
  return ensure(g);
}

/** Flat horizontal rectangle at y=0 facing up, centred. */
export function plane(w, d, ws = 1, ds = 1) {
  const g = new THREE.PlaneGeometry(w, d, ws, ds);
  scaleUv(g, w, d);
  g.rotateX(-Math.PI / 2);
  return ensure(g);
}

/** Lathe a profile [[radius, y], ...] from bottom to top. */
export function lathe(profile, segments = 16) {
  const b = new Builder();
  const rows = [];
  let len = 0;
  for (let j = 0; j < profile.length; j++) {
    if (j) len += Math.hypot(profile[j][0] - profile[j - 1][0], profile[j][1] - profile[j - 1][1]);
    const [r, y] = profile[j];
    const row = [];
    for (let i = 0; i <= segments; i++) {
      const a = (i / segments) * Math.PI * 2;
      row.push([Math.sin(a) * r, y, Math.cos(a) * r, (i / segments) * Math.PI * 2 * Math.max(r, 0.05), len]);
    }
    rows.push(row);
  }
  b.grid(rows);
  return b.build();
}

/** Tube along points [[x,y,z]] with a flat-topped frame. rx = half width, ry = half height (number or fn(k 0..1)). */
export function tube(points, rx, ry = rx, sides = 8, { caps = true, arc = Math.PI * 2, start = 0 } = {}) {
  const b = new Builder();
  const n = points.length;
  const rows = [];
  let len = 0;
  for (let i = 0; i < n; i++) {
    const p = points[i], a = points[Math.max(0, i - 1)], c = points[Math.min(n - 1, i + 1)];
    if (i) len += Math.hypot(p[0] - points[i - 1][0], p[1] - points[i - 1][1], p[2] - points[i - 1][2]);
    let tx = c[0] - a[0], ty = c[1] - a[1], tz = c[2] - a[2];
    const tl = Math.hypot(tx, ty, tz) || 1; tx /= tl; ty /= tl; tz /= tl;
    let sx = -tz, sz = tx;
    const sl = Math.hypot(sx, sz);
    if (sl < 1e-4) { sx = 1; sz = 0; } else { sx /= sl; sz /= sl; }
    const ux = -sz * ty, uy = sz * tx - sx * tz, uz = sx * ty;
    const k = n > 1 ? i / (n - 1) : 0;
    const w = typeof rx === 'function' ? rx(k) : rx, h = typeof ry === 'function' ? ry(k) : ry;
    const row = [];
    for (let s = 0; s <= sides; s++) {
      const t = start + (s / sides) * arc;
      const co = Math.cos(t) * w, si = Math.sin(t) * h;
      row.push([p[0] + sx * co + ux * si, p[1] + uy * si, p[2] + sz * co + uz * si, (s / sides) * arc * w, len]);
    }
    rows.push(row);
  }
  b.grid(rows, true);
  if (caps) for (const [i, dir] of [[0, 1], [n - 1, -1]]) {
    const c = b.vert(points[i][0], points[i][1], points[i][2]);
    const ring = rows[i].map((p) => b.vert(p[0], p[1], p[2], p[0], p[1]));
    for (let s = 0; s < sides; s++) dir > 0 ? b.tri(c, ring[s], ring[s + 1]) : b.tri(c, ring[s + 1], ring[s]);
  }
  return b.build();
}

/** Horizontal ribbon along [[x,y,z]] (roads, decks, water). width number or fn(i). UV: across, along (metres). */
export function ribbon(points, width, { segmentsAcross = 1 } = {}) {
  const b = new Builder();
  const rows = [];
  let len = 0;
  for (let i = 0; i < points.length; i++) {
    const p = points[i], a = points[Math.max(0, i - 1)], c = points[Math.min(points.length - 1, i + 1)];
    if (i) len += Math.hypot(p[0] - points[i - 1][0], p[2] - points[i - 1][2]);
    const dx = c[0] - a[0], dz = c[2] - a[2], l = Math.hypot(dx, dz) || 1;
    const w = typeof width === 'function' ? width(i) : width;
    const row = [];
    for (let s = 0; s <= segmentsAcross; s++) {
      const o = (s / segmentsAcross - 0.5) * w;
      row.push([p[0] - (dz / l) * o, p[1], p[2] + (dx / l) * o, o, len]);
    }
    rows.push(row);
  }
  b.grid(rows);
  return b.build();
}

/** Vertical wall along [[x,z]] between yBottom and yTop (numbers or fn(i)), with thickness and a top face. */
export function wall(points, yBottom, yTop, thickness = 0.5, { batter = 0 } = {}) {
  const b = new Builder();
  const val = (v, i) => (typeof v === 'function' ? v(i) : v);
  const n = points.length;
  const normals = points.map((p, i) => {
    const a = points[Math.max(0, i - 1)], c = points[Math.min(n - 1, i + 1)];
    const dx = c[0] - a[0], dz = c[1] - a[1], l = Math.hypot(dx, dz) || 1;
    return [-dz / l, dx / l];
  });
  const len = [0];
  for (let i = 1; i < n; i++) len.push(len[i - 1] + Math.hypot(points[i][0] - points[i - 1][0], points[i][1] - points[i - 1][1]));
  const at = (i, side, y, extra = 0) => {
    const o = side * (thickness / 2 + extra);
    return [points[i][0] + normals[i][0] * o, y, points[i][1] + normals[i][1] * o];
  };
  for (const side of [1, -1]) {
    const lo = points.map((_, i) => { const p = at(i, side, val(yBottom, i), batter); return [...p, len[i], p[1]]; });
    const hi = points.map((_, i) => { const p = at(i, side, val(yTop, i)); return [...p, len[i], p[1]]; });
    b.grid([lo, hi], side < 0);
  }
  const l = points.map((_, i) => { const p = at(i, 1, val(yTop, i)); return [...p, len[i], 0]; });
  const r = points.map((_, i) => { const p = at(i, -1, val(yTop, i)); return [...p, len[i], thickness]; });
  b.grid([l, r]);
  for (const [i, dir] of [[0, 1], [n - 1, -1]]) {
    const a = at(i, 1, val(yBottom, i), batter), c = at(i, -1, val(yBottom, i), batter), d = at(i, -1, val(yTop, i)), e = at(i, 1, val(yTop, i));
    const ids = [a, c, d, e].map((p, k) => b.vert(p[0], p[1], p[2], k === 1 || k === 2 ? thickness : 0, p[1]));
    if (dir > 0) b.quad(ids[0], ids[3], ids[2], ids[1]); else b.quad(ids[0], ids[1], ids[2], ids[3]);
  }
  return b.build();
}

/** Extrude a polygon [[x,z]] from y0 to y1 (sides and top). */
export function prism(polygon, y0, y1) {
  const b = new Builder();
  let area = 0;
  for (let i = 0; i < polygon.length; i++) { const p = polygon[i], q = polygon[(i + 1) % polygon.length]; area += p[0] * q[1] - q[0] * p[1]; }
  const pts = area > 0 ? polygon.slice().reverse() : polygon;
  let len = 0;
  for (let i = 0; i < pts.length; i++) {
    const p = pts[i], q = pts[(i + 1) % pts.length], l = Math.hypot(q[0] - p[0], q[1] - p[1]);
    b.quad(b.vert(p[0], y0, p[1], len, y0), b.vert(q[0], y0, q[1], len + l, y0), b.vert(q[0], y1, q[1], len + l, y1), b.vert(p[0], y1, p[1], len, y1));
    len += l;
  }
  const faces = THREE.ShapeUtils.triangulateShape(pts.map((p) => new THREE.Vector2(p[0], p[1])), []);
  const ids = pts.map((p) => b.vert(p[0], y1, p[1], p[0], p[1]));
  for (const [i, j, k] of faces) {
    const cross = (pts[j][0] - pts[i][0]) * (pts[k][1] - pts[i][1]) - (pts[j][1] - pts[i][1]) * (pts[k][0] - pts[i][0]);
    if (cross < 0) b.tri(ids[i], ids[j], ids[k]); else b.tri(ids[i], ids[k], ids[j]);
  }
  return b.build();
}

/** Rotate by yaw then translate, in place. */
export function place(g, x = 0, y = 0, z = 0, yaw = 0) {
  if (yaw) g.rotateY(yaw);
  g.translate(x, y, z);
  return g;
}
