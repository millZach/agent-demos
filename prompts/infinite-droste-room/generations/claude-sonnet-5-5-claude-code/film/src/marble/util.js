// Geometry plumbing for the marble temple: merged static meshes, instance lists, turned and
// swept mouldings with crisp creases, and carved reliefs raised from a painted height map.
import * as THREE from 'three';
import { V, rng, instanced } from '../common.js';

export const PI = Math.PI;
export const TAU = Math.PI * 2;
export const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
export const smooth = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
export const UP = V(0, 1, 0);

export function xf({ p, r, s, q } = {}) {
  const pos = p ? (Array.isArray(p) ? V(...p) : p) : V(0, 0, 0);
  const quat = q || new THREE.Quaternion().setFromEuler(new THREE.Euler(...(r || [0, 0, 0])));
  const sc = s === undefined ? V(1, 1, 1) : Array.isArray(s) ? V(...s) : V(s, s, s);
  return new THREE.Matrix4().compose(pos, quat, sc);
}

export const basis = (right, up, normal) => new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(right, up, normal));
export const euler = (x, y, z, order = 'XYZ') => new THREE.Quaternion().setFromEuler(new THREE.Euler(x, y, z, order));

/** Gives a geometry the uv and colour attributes every temple material expects. */
export function paint(geo, k = 1) {
  const n = geo.attributes.position.count;
  if (!geo.attributes.color) geo.setAttribute('color', new THREE.BufferAttribute(new Float32Array(n * 3).fill(k), 3));
  if (!geo.attributes.uv) geo.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(n * 2), 2));
  if (!geo.attributes.normal) geo.computeVertexNormals();
  return geo;
}

/** World-unit texture coordinates, projected along each face's dominant axis. */
export function boxUV(geo, tile = 1) {
  const p = geo.attributes.position, n = geo.attributes.normal;
  const uv = new Float32Array(p.count * 2);
  for (let i = 0; i < p.count; i++) {
    const ax = Math.abs(n.getX(i)), ay = Math.abs(n.getY(i)), az = Math.abs(n.getZ(i));
    const top = ay >= ax && ay >= az, front = !top && az >= ax;
    uv[i * 2] = (top || front ? p.getX(i) : p.getZ(i)) / tile;
    uv[i * 2 + 1] = (top ? p.getZ(i) : p.getY(i)) / tile;
  }
  geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  return geo;
}

/**
 * Bakes a list of parts into one indexed geometry.
 * part: { geo, m, c, uv: 'box' | 'keep', tile, off }
 */
export function merge(parts) {
  let nv = 0, ni = 0;
  for (const { geo } of parts) {
    nv += geo.attributes.position.count;
    ni += geo.index ? geo.index.count : geo.attributes.position.count;
  }
  const pos = new Float32Array(nv * 3), nor = new Float32Array(nv * 3), uv = new Float32Array(nv * 2), col = new Float32Array(nv * 3);
  const idx = new Uint32Array(ni);
  const p = new THREE.Vector3(), n = new THREE.Vector3(), nm = new THREE.Matrix3(), I = new THREE.Matrix4();
  let v = 0, o = 0;
  for (const part of parts) {
    const g = part.geo, P = g.attributes.position, N = g.attributes.normal, U = g.attributes.uv, C = g.attributes.color;
    const m = part.m || I;
    nm.getNormalMatrix(m);
    const flip = m.determinant() < 0;
    const mode = part.uv || 'keep', tile = part.tile || 1, off = part.off || [0, 0], c = part.c;
    for (let k = 0; k < P.count; k++) {
      p.fromBufferAttribute(P, k).applyMatrix4(m);
      n.fromBufferAttribute(N, k).applyMatrix3(nm).normalize();
      const j = (v + k) * 3;
      pos[j] = p.x; pos[j + 1] = p.y; pos[j + 2] = p.z;
      nor[j] = n.x; nor[j + 1] = n.y; nor[j + 2] = n.z;
      col[j] = (C ? C.getX(k) : 1) * (c ? c.r : 1);
      col[j + 1] = (C ? C.getY(k) : 1) * (c ? c.g : 1);
      col[j + 2] = (C ? C.getZ(k) : 1) * (c ? c.b : 1);
      let a, b;
      if (mode === 'keep' && U) { a = U.getX(k) / tile; b = U.getY(k) / tile; }
      else {
        const ax = Math.abs(n.x), ay = Math.abs(n.y), az = Math.abs(n.z);
        const top = ay >= ax && ay >= az, front = !top && az >= ax;
        a = (top || front ? p.x : p.z) / tile;
        b = (top ? p.z : p.y) / tile;
      }
      uv[(v + k) * 2] = a + off[0];
      uv[(v + k) * 2 + 1] = b + off[1];
    }
    const count = g.index ? g.index.count : P.count;
    const at = g.index ? g.index.array : null;
    for (let k = 0; k < count; k += 3) {
      const a = at ? at[k] : k, b = at ? at[k + 1] : k + 1, d = at ? at[k + 2] : k + 2;
      idx[o++] = v + a;
      idx[o++] = v + (flip ? d : b);
      idx[o++] = v + (flip ? b : d);
    }
    v += P.count;
  }
  const out = new THREE.BufferGeometry();
  out.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  out.setAttribute('normal', new THREE.BufferAttribute(nor, 3));
  out.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  out.setAttribute('color', new THREE.BufferAttribute(col, 3));
  out.setIndex(new THREE.BufferAttribute(idx, 1));
  return out;
}

/** Static geometry, gathered per material and drawn as one mesh each. */
export class Batch {
  constructor(seed = 5) { this.buckets = new Map(); this.R = rng(seed); }

  add(geo, mat, o = {}) {
    const cast = o.cast ?? true, receive = o.receive ?? true;
    const key = `${mat.uuid}${cast ? 1 : 0}${receive ? 1 : 0}`;
    let b = this.buckets.get(key);
    if (!b) this.buckets.set(key, (b = { mat, cast, receive, parts: [] }));
    b.parts.push({ geo, m: o.m || xf(o), uv: o.uv || 'box', tile: o.tile || mat.userData.tile || 4, c: o.c, off: o.off || [this.R(), this.R()] });
  }

  build(parent) {
    for (const b of this.buckets.values()) {
      const geo = merge(b.parts);
      geo.computeBoundingSphere();
      const m = new THREE.Mesh(geo, b.mat);
      m.castShadow = b.cast;
      m.receiveShadow = b.receive;
      parent.add(m);
    }
    this.buckets.clear();
  }
}

/** Repeated ornaments, gathered per (geometry, material). */
export class Instances {
  constructor() { this.lists = new Map(); }

  add(geo, mat, p, q, s = 1, c = null, cast = true) {
    const key = `${geo.uuid}${mat.uuid}${cast ? 1 : 0}`;
    let l = this.lists.get(key);
    if (!l) this.lists.set(key, (l = { geo, mat, cast, items: [] }));
    l.items.push({ p, q, s, c });
  }

  build(parent) {
    const white = new THREE.Color(1, 1, 1);
    for (const { geo, mat, cast, items } of this.lists.values()) {
      paint(geo);
      if (items.some((i) => i.c)) for (const i of items) i.c = i.c || white;
      instanced(parent, geo, mat, items, { cast, receive: true });
    }
    this.lists.clear();
  }
}

// a polyline split wherever it turns sharply, so computed normals stay crisp at the arris
function runs(points, deg) {
  const out = [[points[0]]];
  for (let j = 1; j < points.length; j++) {
    out[out.length - 1].push(points[j]);
    if (j < points.length - 1) {
      const [ax, ay] = points[j - 1], [bx, by] = points[j], [cx, cy] = points[j + 1];
      let d = Math.abs(Math.atan2(cy - by, cx - bx) - Math.atan2(by - ay, bx - ax));
      if (d > PI) d = TAU - d;
      if (d > (deg * PI) / 180) out.push([points[j]]);
    }
  }
  return out;
}

function geometry(pos, uv, col, idx) {
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
  g.setIndex(idx);
  g.computeVertexNormals();
  return g;
}

/** A grid of (nu+1) x (nv+1) points from f(u, v) -> [x, y, z, shade?]. */
export function surface(nu, nv, f, { flip = false, uv = null } = {}) {
  const pos = [], tx = [], col = [], idx = [];
  for (let j = 0; j <= nv; j++) {
    for (let i = 0; i <= nu; i++) {
      const u = i / nu, v = j / nv;
      const q = f(u, v);
      pos.push(q[0], q[1], q[2]);
      const s = q.length > 3 ? q[3] : 1;
      col.push(s, s, s);
      if (uv) tx.push(...uv(u, v)); else tx.push(u, v);
    }
  }
  for (let j = 0; j < nv; j++) {
    for (let i = 0; i < nu; i++) {
      const a = j * (nu + 1) + i, b = a + 1, c = a + nu + 1, d = c + 1;
      if (flip) idx.push(a, c, b, b, c, d);
      else idx.push(a, b, c, b, d, c);
    }
  }
  return geometry(pos, tx, col, idx);
}

/**
 * A lathe with sharp mouldings. profile: [[r, y], ...] from bottom to top.
 * radial(theta, r, y) may flute or gadroon the radius; shade(theta, r, y) darkens hollows.
 */
export function turned(profile, seg = 48, { deg = 38, radial = null, shade = null, a0 = -PI, a1 = PI } = {}) {
  // the texture seam sits at the back
  const pos = [], uv = [], col = [], idx = [], seams = [];
  const rmax = Math.max(...profile.map((p) => p[0]));
  let length = 0;
  for (const run of runs(profile, deg)) {
    const base = pos.length / 3;
    for (let j = 0; j < run.length; j++) {
      const [r0, y] = run[j];
      if (j) length += Math.hypot(r0 - run[j - 1][0], y - run[j - 1][1]);
      for (let i = 0; i <= seg; i++) {
        const th = a0 + ((a1 - a0) * i) / seg;
        const r = Math.max(0.0015, radial ? radial(th, r0, y) : r0);
        pos.push(r * Math.sin(th), y, r * Math.cos(th));
        uv.push(th * rmax, length);
        const s = shade ? shade(th, r0, y) : 1;
        col.push(s, s, s);
      }
      seams.push([base + j * (seg + 1), base + j * (seg + 1) + seg]);
    }
    for (let j = 0; j < run.length - 1; j++) {
      for (let i = 0; i < seg; i++) {
        const a = base + j * (seg + 1) + i, b = a + 1, c = a + seg + 1, d = c + 1;
        idx.push(a, b, c, b, d, c);
      }
    }
  }
  const g = geometry(pos, uv, col, idx);
  if (Math.abs(a1 - a0 - TAU) < 1e-6) {
    const n = g.attributes.normal;
    const t = new THREE.Vector3(), u = new THREE.Vector3();
    for (const [a, b] of seams) {
      t.fromBufferAttribute(n, a).add(u.fromBufferAttribute(n, b)).normalize();
      n.setXYZ(a, t.x, t.y, t.z);
      n.setXYZ(b, t.x, t.y, t.z);
    }
  }
  return g;
}

/**
 * Sweeps a moulding profile [[out, h], ...] along a 2D path with mitred corners.
 * "out" is to the left of travel; place(a, b, h) turns a path point and height into [x, y, z].
 */
export function sweep(path, profile, place = (a, b, h) => [a, b, h], { closed = false, deg = 35, pdeg = 38 } = {}) {
  const n = path.length;
  const dir = (a, b) => { const dx = b[0] - a[0], dy = b[1] - a[1], l = Math.hypot(dx, dy) || 1; return [dx / l, dy / l]; };
  const miter = path.map((p, i) => {
    const prev = closed ? path[(i - 1 + n) % n] : path[i - 1];
    const next = closed ? path[(i + 1) % n] : path[i + 1];
    const d1 = prev ? dir(prev, p) : dir(p, next), d2 = next ? dir(p, next) : d1;
    const dot = clamp(d1[0] * d2[0] + d1[1] * d2[1], -1, 1);
    const k = Math.max(0.2, 1 + dot);
    return [(-d1[1] - d2[1]) / k, (d1[0] + d2[0]) / k, (Math.acos(dot) * 180) / PI];
  });
  const pathRuns = [];
  let cur = [0];
  const total = closed ? n + 1 : n;
  for (let i = 1; i < total; i++) {
    const j = i % n;
    cur.push(j);
    if (i < total - 1 && miter[j][2] > deg) { pathRuns.push(cur); cur = [j]; }
  }
  pathRuns.push(cur);
  const pos = [], uv = [], col = [], idx = [];
  const profiles = runs(profile, pdeg);
  let along = 0;
  for (const run of pathRuns) {
    const lengths = [along];
    for (let i = 1; i < run.length; i++) { along += Math.hypot(path[run[i]][0] - path[run[i - 1]][0], path[run[i]][1] - path[run[i - 1]][1]); lengths.push(along); }
    let up = 0;
    for (const pr of profiles) {
      const base = pos.length / 3, w = run.length;
      for (let j = 0; j < pr.length; j++) {
        const [out, h] = pr[j];
        if (j) up += Math.hypot(out - pr[j - 1][0], h - pr[j - 1][1]);
        for (let i = 0; i < w; i++) {
          const k = run[i];
          pos.push(...place(path[k][0] + miter[k][0] * out, path[k][1] + miter[k][1] * out, h));
          uv.push(lengths[i], up);
          const s = pr[j].length > 2 ? pr[j][2] : 1;
          col.push(s, s, s);
        }
      }
      for (let j = 0; j < pr.length - 1; j++) {
        for (let i = 0; i < w - 1; i++) {
          const a = base + j * w + i, b = a + 1, c = a + w, d = c + 1;
          idx.push(a, b, c, b, d, c);
        }
      }
    }
  }
  return geometry(pos, uv, col, idx);
}

/** Points along an arc, for sweep paths. */
export const arc = (cx, cy, r, a0, a1, n) => Array.from({ length: n + 1 }, (_, i) => { const a = a0 + ((a1 - a0) * i) / n; return [cx + Math.cos(a) * r, cy + Math.sin(a) * r]; });
export const line = (a, b, n) => Array.from({ length: n + 1 }, (_, i) => [a[0] + ((b[0] - a[0]) * i) / n, a[1] + ((b[1] - a[1]) * i) / n]);

// ---- carved relief -------------------------------------------------------------------------
const grey = (v) => { const k = Math.round(clamp(v) * 255); return `rgb(${k},${k},${k})`; };

/** A rounded boss in the height map; overlapping ones merge like carving (lighten). */
export function stamp(g, x, y, r, level = 1) {
  if (r <= 0.002) return;
  const gr = g.createRadialGradient(x, y, 0, x, y, r);
  for (const t of [0, 0.35, 0.55, 0.72, 0.84, 0.93, 0.98]) gr.addColorStop(t, grey(level * Math.sqrt(1 - t * t * 0.96)));
  gr.addColorStop(1, '#000');
  g.fillStyle = gr;
  g.beginPath(); g.arc(x, y, r, 0, TAU); g.fill();
}

/** A tapering carved stem along f(u) -> [x, y]. */
export function stem(g, f, r0, r1, level, steps = 90) {
  for (let i = 0; i <= steps; i++) {
    const u = i / steps;
    const [x, y] = f(u);
    stamp(g, x, y, r0 + (r1 - r0) * u, level);
  }
}

/** A cupped, lobed acanthus frond in the height map, from (x, y) toward angle a. */
export function frond(g, x, y, a, len, wid, level = 1, curl = 0) {
  const at = (u) => {
    const bend = a + curl * u * u;
    return [x + Math.cos(a + curl * u * 0.5) * len * u, y + Math.sin(a + curl * u * 0.5) * len * u, bend];
  };
  const N = 26;
  for (let i = 0; i <= N; i++) {
    const u = i / N, [px, py, b] = at(u);
    const w = wid * 0.5 * Math.pow(Math.sin(PI * Math.min(1, u * 0.92 + 0.06)), 0.7);
    stamp(g, px, py, w * 0.62, level * (0.55 + 0.45 * Math.sin(PI * u)));
    if (i % 4 === 2 && u < 0.9) {
      for (const side of [-1, 1]) {
        const la = b + side * (0.95 - u * 0.35);
        for (let k = 0; k <= 6; k++) {
          const t = k / 6;
          stamp(g, px + Math.cos(la) * w * 1.05 * t, py + Math.sin(la) * w * 1.05 * t, w * 0.34 * (1 - t * 0.75), level * 0.72 * (1 - t * 0.35));
        }
      }
    }
  }
  // the midrib is a cut, with veins running off it
  g.save();
  g.globalCompositeOperation = 'multiply';
  g.strokeStyle = '#8a8a8a';
  g.lineCap = 'round';
  g.lineWidth = wid * 0.055;
  g.beginPath();
  for (let i = 0; i <= 12; i++) { const [px, py] = at((i / 12) * 0.86); if (i) g.lineTo(px, py); else g.moveTo(px, py); }
  g.stroke();
  g.lineWidth = wid * 0.032;
  for (let i = 2; i < 10; i += 2) {
    const u = i / 12, [px, py, b] = at(u);
    for (const side of [-1, 1]) {
      g.beginPath(); g.moveTo(px, py);
      g.lineTo(px + Math.cos(b + side * 0.8) * wid * 0.34, py + Math.sin(b + side * 0.8) * wid * 0.34);
      g.stroke();
    }
  }
  g.restore();
}

/** A spiral stem curling in on itself, with a flower in its eye. */
export function curlStem(g, cx, cy, r, a0, dir, level = 1, turns = 1.5, thick = 0.12) {
  const f = (u) => { const a = a0 + dir * u * TAU * turns, rr = r * (1 - 0.78 * u); return [cx + Math.cos(a) * rr, cy + Math.sin(a) * rr]; };
  stem(g, f, r * thick * 1.25, r * thick * 0.6, level * 0.8);
  for (let i = 0; i < 7; i++) {
    const u = 0.06 + i * 0.105, [x, y] = f(u), a = a0 + dir * u * TAU * turns;
    frond(g, x, y, a + (i % 2 ? 0.15 : -0.15) * dir + dir * 0.7, r * (0.55 - i * 0.05), r * (0.3 - i * 0.025), level * 0.9, dir * 1.4);
  }
  flower(g, cx, cy, r * 0.24, level);
}

export function flower(g, x, y, r, level = 1, petals = 7) {
  for (let i = 0; i < petals; i++) {
    const a = (i / petals) * TAU;
    for (let k = 0; k < 4; k++) stamp(g, x + Math.cos(a) * r * (0.35 + k * 0.17), y + Math.sin(a) * r * (0.35 + k * 0.17), r * (0.2 + k * 0.045), level * (0.55 + k * 0.1));
  }
  stamp(g, x, y, r * 0.36, level);
}

/**
 * Raises the drawing into a w x h panel in the XY plane, facing +z.
 * draw(g, w, h) paints heights (white = high) in world units, y downward.
 * With incise, the drawing is cut into a flat face instead.
 */
export function carve(w, h, draw, { depth = 0.1, res = 40, incise = false, soft = 2, ground = -0.012 } = {}) {
  const nx = Math.ceil(w * res), ny = Math.ceil(h * res);
  const cw = (nx + 1) * 2, ch = (ny + 1) * 2;
  const canvas = document.createElement('canvas');
  canvas.width = cw; canvas.height = ch;
  const g = canvas.getContext('2d', { willReadFrequently: true });
  g.fillStyle = '#000';
  g.fillRect(0, 0, cw, ch);
  g.scale(cw / w, ch / h);
  g.globalCompositeOperation = 'lighten';
  draw(g, w, h);
  const data = g.getImageData(0, 0, cw, ch).data;
  const W = nx + 1, H = ny + 1;
  let hgt = new Float32Array(W * H);
  for (let j = 0; j < H; j++) {
    const row = (ny - j) * 2;
    for (let i = 0; i < W; i++) {
      const a = (row * cw + i * 2) * 4, b = ((row + 1) * cw + i * 2) * 4;
      hgt[j * W + i] = (data[a] + data[a + 4] + data[b] + data[b + 4]) / 1020;
    }
  }
  const blur = (src, r) => {
    const tmp = new Float32Array(W * H), out = new Float32Array(W * H);
    for (let j = 0; j < H; j++) {
      for (let i = 0; i < W; i++) {
        let s = 0, c = 0;
        for (let k = Math.max(0, i - r); k <= Math.min(W - 1, i + r); k++) { s += src[j * W + k]; c++; }
        tmp[j * W + i] = s / c;
      }
    }
    for (let j = 0; j < H; j++) {
      for (let i = 0; i < W; i++) {
        let s = 0, c = 0;
        for (let k = Math.max(0, j - r); k <= Math.min(H - 1, j + r); k++) { s += tmp[k * W + i]; c++; }
        out[j * W + i] = s / c;
      }
    }
    return out;
  };
  for (let k = 0; k < soft; k++) hgt = blur(hgt, 1);
  const wide = blur(hgt, Math.max(2, Math.round(res * 0.08)));
  const pos = [], uv = [], col = [], idx = [];
  const EDGE = 0.1;
  const raised = new Uint8Array(W * H);
  for (let k = 0; k < W * H; k++) raised[k] = hgt[k] > EDGE ? 1 : 0;
  for (let j = 0; j < H; j++) {
    for (let i = 0; i < W; i++) {
      const k = j * W + i, v = hgt[k];
      let gi = i, gj = j;
      // pull the ground just outside a form onto its outline, so the silhouette has no stair steps
      if (!incise && !raised[k]) {
        let si = 0, sj = 0, n = 0;
        for (let dj = -1; dj <= 1; dj++) {
          for (let di = -1; di <= 1; di++) {
            const a = i + di, b = j + dj;
            if (a < 0 || b < 0 || a >= W || b >= H || !raised[b * W + a]) continue;
            const t = (EDGE - v) / (hgt[b * W + a] - v);
            si += di * t; sj += dj * t; n++;
          }
        }
        if (n) { gi += si / n; gj += sj / n; }
      }
      const x = (gi / nx) * w - w / 2, y = (gj / ny) * h - h / 2;
      pos.push(x, y, incise ? -v * depth : raised[k] ? v * depth : ground);
      uv.push(x, y);
      // dirt and shadow settle where the surroundings stand higher
      const cavity = incise ? 1 - 0.62 * clamp(v * 2.4) : clamp(1 - Math.max(0, wide[k] - v) * 3.1, 0.32, 1);
      col.push(cavity, cavity * (incise ? 0.93 : 0.95), cavity * (incise ? 0.84 : 0.88));
    }
  }
  for (let j = 0; j < ny; j++) {
    for (let i = 0; i < nx; i++) {
      const a = j * W + i, b = a + 1, c = a + W, d = c + 1;
      if (incise || raised[a] || raised[b] || raised[c]) idx.push(a, b, c);
      if (incise || raised[b] || raised[c] || raised[d]) idx.push(b, d, c);
    }
  }
  return geometry(pos, uv, col, idx);
}
