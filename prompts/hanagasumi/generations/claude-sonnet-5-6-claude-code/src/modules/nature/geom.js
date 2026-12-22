// Small mesh builders for plants: gnarled tubes, cupped foliage cards and hanging strands.
// Every geometry carries position, normal, uv, color and aSway (metres of wind travel).
import * as THREE from 'three';
import { noise3 } from '../../kit/noise.js';

export const V = THREE.Vector3;
export const UP = new THREE.Vector3(0, 1, 0);

export class MB {
  constructor() { this.p = []; this.n = []; this.u = []; this.c = []; this.s = []; this.i = []; this.seams = []; this.a = []; this.anchor = null; this.anchored = false; }
  get count() { return this.p.length / 3; }
  v(x, y, z, nx, ny, nz, u, v, r, g, b, s) {
    this.p.push(x, y, z); this.n.push(nx, ny, nz); this.u.push(u, v); this.c.push(r, g, b); this.s.push(s);
    if (this.anchor) this.a.push(...this.anchor); else this.a.push(0, 0, 0, 0);
    return this.p.length / 3 - 1;
  }
  quad(a, b, c, d) { this.i.push(a, b, c, a, c, d); }
  tri(a, b, c) { this.i.push(a, b, c); }
  build({ smooth = false } = {}) {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(this.p, 3));
    g.setAttribute('normal', new THREE.Float32BufferAttribute(this.n, 3));
    g.setAttribute('uv', new THREE.Float32BufferAttribute(this.u, 2));
    g.setAttribute('color', new THREE.Float32BufferAttribute(this.c, 3));
    g.setAttribute('aSway', new THREE.Float32BufferAttribute(this.s, 1));
    // aAnchor = (x, y, z, code): the card's centre, so the shader can hide whole cards (see materials.js)
    if (this.anchored) g.setAttribute('aAnchor', new THREE.Float32BufferAttribute(this.a, 4));
    g.setIndex(this.i);
    if (smooth && this.i.length) {
      g.computeVertexNormals();
      const n = g.attributes.normal;
      const a = new V(), b = new V();
      for (const [i, j] of this.seams) {
        a.fromBufferAttribute(n, i); b.fromBufferAttribute(n, j); a.add(b).normalize();
        n.setXYZ(i, a.x, a.y, a.z); n.setXYZ(j, a.x, a.y, a.z);
      }
    }
    g.computeBoundingSphere();
    g.computeBoundingBox();
    return g;
  }
}

/** Position and tangent at fraction k of a polyline [Vector3]. */
export function along(pts, k) {
  const f = Math.min(0.9999, Math.max(0, k)) * (pts.length - 1);
  const i = Math.floor(f), t = f - i;
  return { p: new V().lerpVectors(pts[i], pts[i + 1], t), t: new V().subVectors(pts[i + 1], pts[i]).normalize(), i, f };
}

/** A branch or trunk. radii per point; gnarl roughens, ridges adds spiralling buttresses. */
export function tube(mb, pts, radii, sides, { color = [1, 1, 1], gnarl = 0, ridges = 0, ridgeDepth = 0, twist = 0, seed = 0, sway = null, tile = 1.6, cap = true, colorFn = null } = {}) {
  const n = pts.length;
  let N = null, len = 0;
  const T = new V(), B = new V(), M = new V(), P = new V(), C = new V();
  const uSpan = Math.max(1, Math.round((Math.PI * 2 * radii[Math.min(1, n - 1)]) / tile)) * tile;
  let prev = null;
  for (let i = 0; i < n; i++) {
    T.subVectors(pts[Math.min(n - 1, i + 1)], pts[Math.max(0, i - 1)]).normalize();
    if (!N) N = Math.abs(T.y) > 0.9 ? new V(1, 0, 0) : new V(0, 1, 0);
    N.addScaledVector(T, -N.dot(T)).normalize();
    B.crossVectors(T, N);
    if (i) len += pts[i].distanceTo(pts[i - 1]);
    const ring = [];
    const s0 = sway ? sway(i / (n - 1), pts[i]) : 0;
    for (let s = 0; s <= sides; s++) {
      const a = ((s % sides) / sides) * Math.PI * 2;
      let r = radii[i];
      if (gnarl) r *= 1 + gnarl * (noise3(Math.cos(a) * 1.7 + seed, Math.sin(a) * 1.7 - seed, len * 0.85) + 0.5 * noise3(Math.cos(a) * 4 + seed, Math.sin(a) * 4, len * 2.2));
      if (ridges) r *= 1 + ridgeDepth * Math.pow(Math.abs(Math.sin((a * ridges) / 2 + len * twist + seed)), 0.6) - ridgeDepth * 0.55;
      const aa = a + twist * len * 0.15;
      M.set(0, 0, 0).addScaledVector(N, Math.cos(aa)).addScaledVector(B, Math.sin(aa));
      P.copy(pts[i]).addScaledVector(M, r);
      let cr = color[0], cg = color[1], cb = color[2];
      if (colorFn) { colorFn(C.set(cr, cg, cb), P, M, len); cr = C.x; cg = C.y; cb = C.z; }
      ring.push(mb.v(P.x, P.y, P.z, M.x, M.y, M.z, (s / sides) * uSpan, len, cr, cg, cb, s0));
    }
    mb.seams.push([ring[0], ring[sides]]);
    if (prev) for (let s = 0; s < sides; s++) mb.quad(prev[s], prev[s + 1], ring[s + 1], ring[s]);
    prev = ring;
  }
  if (cap) {
    const e = pts[n - 1];
    const tip = mb.v(e.x + T.x * radii[n - 1], e.y + T.y * radii[n - 1], e.z + T.z * radii[n - 1], T.x, T.y, T.z, 0, len, color[0], color[1], color[2], sway ? sway(1, e) : 0);
    for (let s = 0; s < sides; s++) mb.tri(prev[s], prev[s + 1], tip);
  }
}

const _n = new V(), _r = new V(), _u = new V(), _p = new V(), _ln = new V();

/** A cupped foliage card. face = geometric facing, normal = lighting normal (the canopy's, not the card's). */
export function card(mb, center, face, w, h, rect, { normal = face, color = [1, 1, 1], sway = 0, cup = 0.18, roll = 0, seg = 2, round = 0.7, shadeY = 0.16, flip = false, code = 0 } = {}) {
  if (code) { mb.anchor = [center.x, center.y, center.z, code]; mb.anchored = true; }
  _n.copy(face).normalize();
  _r.set(0, 1, 0);
  if (Math.abs(_n.y) > 0.95) _r.set(1, 0, 0);
  _r.cross(_n).normalize();
  _u.crossVectors(_n, _r);
  if (roll) {
    const c = Math.cos(roll), s = Math.sin(roll);
    _p.copy(_r).multiplyScalar(c).addScaledVector(_u, s);
    _u.multiplyScalar(c).addScaledVector(_r, -s);
    _r.copy(_p);
  }
  const base = mb.count;
  for (let j = 0; j <= seg; j++) {
    for (let i = 0; i <= seg; i++) {
      const a = i / seg - 0.5, b = j / seg - 0.5;
      _p.copy(center).addScaledVector(_r, a * w).addScaledVector(_u, b * h).addScaledVector(_n, cup * w * (0.5 - (a * a + b * b)) * 2);
      _ln.copy(normal).addScaledVector(_r, a * round).addScaledVector(_u, b * round).normalize();
      const k = 1 + b * shadeY * 2;
      const fu = flip ? 1 - i / seg : i / seg;
      mb.v(_p.x, _p.y, _p.z, _ln.x, _ln.y, _ln.z, rect.u0 + fu * (rect.u1 - rect.u0), rect.v1 + (j / seg) * (rect.v0 - rect.v1), color[0] * k, color[1] * k, color[2] * k, sway);
    }
  }
  const row = seg + 1;
  for (let j = 0; j < seg; j++) for (let i = 0; i < seg; i++) {
    const a = base + j * row + i;
    mb.quad(a, a + 1, a + row + 1, a + row);
  }
  mb.anchor = null;
}

/** A ribbon hanging along pts (top first); the strip repeats every two segments. */
export function strand(mb, pts, width, yaw, rect, { colorFn, swayFn, normal, taper = 0.55, code = 0 } = {}) {
  const dx = Math.cos(yaw), dz = Math.sin(yaw);
  const n = pts.length - 1;
  const mid = (rect.v0 + rect.v1) / 2;
  for (let i = 0; i < n; i++) {
    const ids = [];
    if (code) { mb.anchor = [(pts[i].x + pts[i + 1].x) / 2, (pts[i].y + pts[i + 1].y) / 2, (pts[i].z + pts[i + 1].z) / 2, code]; mb.anchored = true; }
    for (let e = 0; e < 2; e++) {
      const k = (i + e) / n, p = pts[i + e];
      const w = (width * (1 - (1 - taper) * Math.pow(k, 3))) / 2;
      const col = colorFn(k, p), s = swayFn(k);
      const v = i % 2 === 0 ? (e === 0 ? rect.v0 : mid) : (e === 0 ? mid : rect.v1);
      ids.push(mb.v(p.x - dx * w, p.y, p.z - dz * w, normal.x, normal.y, normal.z, rect.u0, v, col[0], col[1], col[2], s));
      ids.push(mb.v(p.x + dx * w, p.y, p.z + dz * w, normal.x, normal.y, normal.z, rect.u1, v, col[0], col[1], col[2], s));
    }
    mb.quad(ids[2], ids[3], ids[1], ids[0]);
    mb.anchor = null;
  }
}

/** A random unit vector. */
export function randDir(rng, out = new V()) {
  const y = rng.float(-1, 1), a = rng.float(0, Math.PI * 2), s = Math.sqrt(1 - y * y);
  return out.set(Math.cos(a) * s, y, Math.sin(a) * s);
}

/** A jittery path from start heading along dir. lift bends it up (+) or down (-) over its length. */
export function growPath(rng, start, dir, length, segs, { lift = 0, jitter = 0.15 } = {}) {
  const pts = [start.clone()];
  const d = dir.clone().normalize(), p = start.clone();
  for (let i = 1; i <= segs; i++) {
    d.x += rng.float(-jitter, jitter);
    d.y += rng.float(-jitter, jitter) * 0.7 + lift / segs;
    d.z += rng.float(-jitter, jitter);
    d.normalize();
    p.addScaledVector(d, length / segs);
    pts.push(p.clone());
  }
  return pts;
}

export const taperRadii = (r0, r1, n, pow = 0.9) => Array.from({ length: n }, (_, i) => r0 + (r1 - r0) * Math.pow(i / (n - 1), pow));
