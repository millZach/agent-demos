// Appends quads, boxes, cylinders and tubes straight into growing typed arrays, bucketed by material, cell and flags.
// Everything is placed through a Frame (origin + yaw) so a building is written in its own local coordinates.
import * as THREE from 'three';

const _col = new THREE.Color();
const colorCache = new Map();
/** hex number (sRGB) or linear [r,g,b] -> linear [r,g,b] */
export function lin(c) {
  if (c === undefined || c === null) return WHITE;
  if (Array.isArray(c)) return c;
  let v = colorCache.get(c);
  if (!v) { _col.set(c); colorCache.set(c, (v = [_col.r, _col.g, _col.b])); }
  return v;
}
const WHITE = [1, 1, 1];
export const scaleColor = (c, k) => { const v = lin(c); return [v[0] * k, v[1] * k, v[2] * k]; };

/** Flags: what a primitive does. N = structure, D = small detail (culled far away, casts no shadow). */
export const N = {};
export const S = { cast: false };
export const D = { fine: true, cast: false };
export const DC = { fine: true, cast: true };

class Buf {
  constructor(Type, size) { this.Type = Type; this.a = new Type(size); this.n = 0; }
  grow(k) {
    let s = this.a.length * 2;
    while (s < this.n + k) s *= 2;
    const b = new this.Type(s);
    b.set(this.a.subarray(0, this.n));
    this.a = b;
  }
}

class Bucket {
  constructor(mat, fine, cast, sway) {
    Object.assign(this, { mat, fine, cast });
    this.pos = new Buf(Float32Array, 3072);
    this.nor = new Buf(Float32Array, 3072);
    this.uv = new Buf(Float32Array, 2048);
    this.col = new Buf(Float32Array, 3072);
    this.sway = sway ? new Buf(Float32Array, 1024) : null;
    this.idx = new Buf(Uint32Array, 3072);
    this.nv = 0;
  }
  vert(x, y, z, nx, ny, nz, u, v, c, s = 0) {
    const p = this.pos, n = this.nor, t = this.uv, k = this.col;
    if (p.n + 3 > p.a.length) p.grow(3);
    if (n.n + 3 > n.a.length) n.grow(3);
    if (t.n + 2 > t.a.length) t.grow(2);
    if (k.n + 3 > k.a.length) k.grow(3);
    p.a[p.n++] = x; p.a[p.n++] = y; p.a[p.n++] = z;
    n.a[n.n++] = nx; n.a[n.n++] = ny; n.a[n.n++] = nz;
    t.a[t.n++] = u; t.a[t.n++] = v;
    k.a[k.n++] = c[0]; k.a[k.n++] = c[1]; k.a[k.n++] = c[2];
    if (this.sway) { const w = this.sway; if (w.n + 1 > w.a.length) w.grow(1); w.a[w.n++] = s; }
    return this.nv++;
  }
  tri(a, b, c) {
    const i = this.idx;
    if (i.n + 3 > i.a.length) i.grow(3);
    i.a[i.n++] = a; i.a[i.n++] = b; i.a[i.n++] = c;
  }
}

export class Mesher {
  constructor(kit, { name = 'city', cell = 150, fineDistance = 230, swayMaterials = [] } = {}) {
    Object.assign(this, { kit, name, cell, fineDistance });
    this.sway = new Set(swayMaterials);
    this.buckets = new Map();
    this.triangles = 0;
  }
  bucket(mat, cellKey, o) {
    const fine = !!o.fine, cast = o.cast ?? true;
    const key = mat.id * 1000000 + cellKey * 4 + (fine ? 2 : 0) + (cast ? 1 : 0);
    let b = this.buckets.get(key);
    if (!b) this.buckets.set(key, (b = new Bucket(mat, fine, cast, this.sway.has(mat))));
    return b;
  }
  /** Culling regions rather than a fine grid: every region costs one mesh per material and flag set. */
  cellOf(x, z) {
    if (x > 310 || x < -290 || z < -215) return 4; // the islets
    if (x < 0) return 3; // temple, shrine and the western hills
    if (z < -22) return 0; // upper terrace
    return x < 150 ? 1 : 2;
  }
  /** A frame at world (x,y,z) turned by yaw (rotation.y convention: front is local +z). */
  frame(x, y, z, yaw = 0, cellKey = this.cellOf(x, z)) { return new Frame(this, x, y, z, yaw, cellKey); }

  build(root) {
    const meshes = [];
    let tris = 0;
    for (const b of this.buckets.values()) {
      if (!b.nv) continue;
      const g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.BufferAttribute(b.pos.a.slice(0, b.pos.n), 3));
      const nor = new Int16Array(b.nor.n);
      for (let i = 0; i < b.nor.n; i++) nor[i] = Math.max(-32767, Math.min(32767, Math.round(b.nor.a[i] * 32767)));
      g.setAttribute('normal', new THREE.BufferAttribute(nor, 3, true));
      g.setAttribute('uv', new THREE.BufferAttribute(b.uv.a.slice(0, b.uv.n), 2));
      // half floats, not normalised bytes: tints above 1 lighten dark tiles and make chosen windows sparkle
      g.setAttribute('color', new THREE.Float16BufferAttribute(b.col.a.subarray(0, b.col.n), 3));
      if (b.sway) g.setAttribute('aSway', new THREE.BufferAttribute(b.sway.a.slice(0, b.sway.n), 1));
      g.setIndex(new THREE.BufferAttribute(b.idx.a.slice(0, b.idx.n), 1));
      g.computeBoundingSphere();
      tris += b.idx.n / 3;
      const mesh = new THREE.Mesh(g, b.mat);
      mesh.name = `${this.name}:${b.mat.name}${b.fine ? ':fine' : ''}`;
      mesh.castShadow = b.cast;
      mesh.receiveShadow = true;
      mesh.matrixAutoUpdate = false;
      if (b.fine) { mesh.userData.farShadow = false; this.kit.lod.register(mesh, this.fineDistance); }
      if (b.sway && b.cast) this.kit.wind.apply(mesh);
      root.add(mesh);
      meshes.push(mesh);
    }
    this.buckets.clear();
    this.triangles = tris;
    return meshes;
  }
}

export const FACE = { px: 1, nx: 2, py: 4, ny: 8, pz: 16, nz: 32, all: 63, noBottom: 55, sides: 51 };

export class Frame {
  constructor(mesher, x, y, z, yaw, cellKey) {
    this.M = mesher;
    this.x = x; this.y = y; this.z = z; this.yaw = yaw; this.cellKey = cellKey;
    this.c = Math.cos(yaw); this.s = Math.sin(yaw);
    this.uo = Math.abs((x * 0.377 + z * 0.719) % 5);
  }
  sub(lx, ly, lz, yaw = 0) {
    const f = new Frame(this.M, this.x + lx * this.c + lz * this.s, this.y + ly, this.z - lx * this.s + lz * this.c, this.yaw + yaw, this.cellKey);
    f.remap = this.remap;
    return f;
  }
  world(lx, ly, lz) { return [this.x + lx * this.c + lz * this.s, this.y + ly, this.z - lx * this.s + lz * this.c]; }
  bucket(mat, o) { return this.M.bucket(this.remap ? this.remap.get(mat) || mat : mat, this.cellKey, o); }
  /** A copy of this frame that swaps materials (Map from -> to). */
  swapped(remap) { const f = this.sub(0, 0, 0); f.remap = remap; return f; }

  /** emit a vertex given in local coords with a local normal */
  v(b, lx, ly, lz, nx, ny, nz, u, v, c, s) {
    return b.vert(this.x + lx * this.c + lz * this.s, this.y + ly, this.z - lx * this.s + lz * this.c,
      nx * this.c + nz * this.s, ny, -nx * this.s + nz * this.c, u, v, c, s);
  }

  /** a,b,c,d counter-clockwise seen from the front. o.uv = [u0,v0,u1,v1] maps an atlas rect (a=bottom-left). */
  quad(mat, a, b, c, d, color, o = N) {
    const bk = this.bucket(mat, o), col = lin(color);
    const ux = b[0] - a[0], uy = b[1] - a[1], uz = b[2] - a[2], vx = d[0] - a[0], vy = d[1] - a[1], vz = d[2] - a[2];
    let nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx;
    let l = Math.hypot(nx, ny, nz);
    if (l < 1e-9) { // degenerate first edge (triangle given as quad): use the other diagonal
      const wx = c[0] - a[0], wy = c[1] - a[1], wz = c[2] - a[2];
      nx = wy * vz - wz * vy; ny = wz * vx - wx * vz; nz = wx * vy - wy * vx; l = Math.hypot(nx, ny, nz) || 1;
    }
    nx /= l; ny /= l; nz /= l;
    let ua, va, ub, vb, uc, vc, ud, vd;
    const r = o.uv;
    if (r) {
      ua = r[0]; va = r[1]; ub = r[2]; vb = r[1]; uc = r[2]; vc = r[3]; ud = r[0]; vd = r[3];
    } else {
      const lu = Math.hypot(ux, uy, uz), lv = Math.hypot(vx, vy, vz), lc = Math.hypot(c[0] - d[0], c[1] - d[1], c[2] - d[2]);
      const u0 = this.uo, v0 = this.uo * 0.37 + a[1];
      ua = u0; va = v0; ub = u0 + lu; vb = v0; uc = u0 + lc; vc = v0 + lv; ud = u0; vd = v0 + lv;
      if (o.grain) { [ua, va, ub, vb, uc, vc, ud, vd] = [va, ua, vb, ub, vc, uc, vd, ud]; }
    }
    const s = o.sway;
    const i0 = this.v(bk, a[0], a[1], a[2], nx, ny, nz, ua, va, col, s ? s[0] : 0);
    const i1 = this.v(bk, b[0], b[1], b[2], nx, ny, nz, ub, vb, col, s ? s[1] : 0);
    const i2 = this.v(bk, c[0], c[1], c[2], nx, ny, nz, uc, vc, col, s ? s[2] : 0);
    const i3 = this.v(bk, d[0], d[1], d[2], nx, ny, nz, ud, vd, col, s ? s[3] : 0);
    bk.tri(i0, i1, i2); bk.tri(i0, i2, i3);
  }

  tri(mat, a, b, c, color, o = N) {
    const bk = this.bucket(mat, o), col = lin(color);
    const ux = b[0] - a[0], uy = b[1] - a[1], uz = b[2] - a[2], vx = c[0] - a[0], vy = c[1] - a[1], vz = c[2] - a[2];
    let nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx;
    const l = Math.hypot(nx, ny, nz) || 1; nx /= l; ny /= l; nz /= l;
    const i0 = this.v(bk, a[0], a[1], a[2], nx, ny, nz, a[0] + a[2], a[1], col);
    const i1 = this.v(bk, b[0], b[1], b[2], nx, ny, nz, b[0] + b[2], b[1], col);
    const i2 = this.v(bk, c[0], c[1], c[2], nx, ny, nz, c[0] + c[2], c[1], col);
    bk.tri(i0, i1, i2);
  }

  /** Box centred on x,z with base at y. o.faces bitmask (default: all but the bottom). o.grain swaps uv. */
  box(mat, x, y, z, w, h, d, color, o = N) {
    const f = o.faces ?? FACE.noBottom;
    const bk = this.bucket(mat, o), col = lin(color);
    const x0 = x - w / 2, x1 = x + w / 2, y0 = y, y1 = y + h, z0 = z - d / 2, z1 = z + d / 2;
    const uo = this.uo, g = o.grain;
    const face = (nx, ny, nz, ax, ay, az, bx, by, bz, cx, cy, cz, dx, dy, dz, lu, lv, ou, ov) => {
      const u0 = uo + ou, v0 = ov;
      let p = [u0, v0, u0 + lu, v0, u0 + lu, v0 + lv, u0, v0 + lv];
      if (g) p = [v0, u0, v0, u0 + lu, v0 + lv, u0 + lu, v0 + lv, u0];
      const i0 = this.v(bk, ax, ay, az, nx, ny, nz, p[0], p[1], col);
      const i1 = this.v(bk, bx, by, bz, nx, ny, nz, p[2], p[3], col);
      const i2 = this.v(bk, cx, cy, cz, nx, ny, nz, p[4], p[5], col);
      const i3 = this.v(bk, dx, dy, dz, nx, ny, nz, p[6], p[7], col);
      bk.tri(i0, i1, i2); bk.tri(i0, i2, i3);
    };
    if (f & 16) face(0, 0, 1, x0, y0, z1, x1, y0, z1, x1, y1, z1, x0, y1, z1, w, h, x0, y0);
    if (f & 32) face(0, 0, -1, x1, y0, z0, x0, y0, z0, x0, y1, z0, x1, y1, z0, w, h, x0 + 1.3, y0);
    if (f & 1) face(1, 0, 0, x1, y0, z1, x1, y0, z0, x1, y1, z0, x1, y1, z1, d, h, z0 + 2.1, y0);
    if (f & 2) face(-1, 0, 0, x0, y0, z0, x0, y0, z1, x0, y1, z1, x0, y1, z0, d, h, z0 + 3.7, y0);
    if (f & 4) face(0, 1, 0, x0, y1, z1, x1, y1, z1, x1, y1, z0, x0, y1, z0, w, d, x0, z0);
    if (f & 8) face(0, -1, 0, x0, y0, z0, x1, y0, z0, x1, y0, z1, x0, y0, z1, w, d, x0, z0);
  }

  /** Rectangular beam from p0 to p1 (local), cross-section tw (across) x th (up). o.faces: 'all' or 'open' (no top). */
  beam(mat, p0, p1, tw, th, color, o = N) {
    let tx = p1[0] - p0[0], ty = p1[1] - p0[1], tz = p1[2] - p0[2];
    const len = Math.hypot(tx, ty, tz) || 1e-6; tx /= len; ty /= len; tz /= len;
    let sx = tz, sz = -tx; const sl = Math.hypot(sx, sz);
    if (sl < 1e-4) { sx = 1; sz = 0; } else { sx /= sl; sz /= sl; }
    // up = t x s
    let ux = ty * sz, uy = tz * sx - tx * sz, uz = -ty * sx;
    const ul = Math.hypot(ux, uy, uz) || 1; ux /= ul; uy /= ul; uz /= ul;
    const hw = tw / 2, hh = th / 2;
    const P = (p, a, b) => [p[0] + sx * a + ux * b, p[1] + uy * b, p[2] + sz * a + uz * b];
    const a0 = P(p0, -hw, -hh), b0 = P(p0, hw, -hh), c0 = P(p0, hw, hh), d0 = P(p0, -hw, hh);
    const a1 = P(p1, -hw, -hh), b1 = P(p1, hw, -hh), c1 = P(p1, hw, hh), d1 = P(p1, -hw, hh);
    const bk = this.bucket(mat, o), col = lin(color), uo = this.uo;
    const face = (nx, ny, nz, q0, q1, q2, q3, w) => {
      const i0 = this.v(bk, q0[0], q0[1], q0[2], nx, ny, nz, uo, 0, col);
      const i1 = this.v(bk, q1[0], q1[1], q1[2], nx, ny, nz, uo + w, 0, col);
      const i2 = this.v(bk, q2[0], q2[1], q2[2], nx, ny, nz, uo + w, len, col);
      const i3 = this.v(bk, q3[0], q3[1], q3[2], nx, ny, nz, uo, len, col);
      // make the winding agree with the normal
      const e1x = q1[0] - q0[0], e1y = q1[1] - q0[1], e1z = q1[2] - q0[2], e2x = q3[0] - q0[0], e2y = q3[1] - q0[1], e2z = q3[2] - q0[2];
      const d = (e1y * e2z - e1z * e2y) * nx + (e1z * e2x - e1x * e2z) * ny + (e1x * e2y - e1y * e2x) * nz;
      if (d >= 0) { bk.tri(i0, i1, i2); bk.tri(i0, i2, i3); } else { bk.tri(i0, i2, i1); bk.tri(i0, i3, i2); }
    };
    face(sx, 0, sz, b0, b1, c1, c0, th);
    face(-sx, 0, -sz, a0, a1, d1, d0, th);
    face(-ux, -uy, -uz, a0, a1, b1, b0, tw);
    if (o.faces !== 'open') face(ux, uy, uz, d0, c0, c1, d1, tw);
    if (o.ends !== false) {
      face(-tx, -ty, -tz, a0, b0, c0, d0, tw);
      face(tx, ty, tz, a1, b1, c1, d1, tw);
    }
  }

  /** Vertical (tapered) cylinder, base at y. o.capTop (default true), o.capBottom, o.phase. */
  cyl(mat, x, y, z, r0, r1, h, seg, color, o = N) {
    const bk = this.bucket(mat, o), col = lin(color), uo = this.uo;
    const sl = Math.hypot(r0 - r1, h) || 1, ny = (r0 - r1) / sl, nr = h / sl;
    const phase = o.phase || 0;
    let prevB = 0, prevT = 0;
    for (let i = 0; i <= seg; i++) {
      const a = (i / seg) * Math.PI * 2 + phase, sa = Math.sin(a), ca = Math.cos(a);
      const u = uo + (i / seg) * Math.PI * (r0 + r1);
      const b = this.v(bk, x + sa * r0, y, z + ca * r0, sa * nr, ny, ca * nr, u, y, col);
      const t = this.v(bk, x + sa * r1, y + h, z + ca * r1, sa * nr, ny, ca * nr, u, y + h, col);
      if (i) { bk.tri(prevB, b, t); bk.tri(prevB, t, prevT); }
      prevB = b; prevT = t;
    }
    const cap = (cy, r, dir) => {
      const c = this.v(bk, x, cy, z, 0, dir, 0, x, z, col);
      const ring = [];
      for (let i = 0; i < seg; i++) {
        const a = (i / seg) * Math.PI * 2 + phase;
        ring.push(this.v(bk, x + Math.sin(a) * r, cy, z + Math.cos(a) * r, 0, dir, 0, x + Math.sin(a) * r, z + Math.cos(a) * r, col));
      }
      for (let i = 0; i < seg; i++) dir > 0 ? bk.tri(c, ring[i], ring[(i + 1) % seg]) : bk.tri(c, ring[(i + 1) % seg], ring[i]);
    };
    if (o.capTop !== false && r1 > 0.001) cap(y + h, r1, 1);
    if (o.capBottom && r0 > 0.001) cap(y, r0, -1);
  }

  /** Lathe [[r,y],...] bottom to top around (x,y,z). o.uv=[u0,v0,u1,v1] wraps an atlas rect around it (front = middle). */
  lathe(mat, x, y, z, profile, seg, color, o = N) {
    const bk = this.bucket(mat, o), col = lin(color), r = o.uv;
    const n = profile.length;
    const y0 = profile[0][1], y1 = profile[n - 1][1];
    let prev = null, len = 0;
    for (let j = 0; j < n; j++) {
      const [pr, py] = profile[j];
      if (j) len += Math.hypot(pr - profile[j - 1][0], py - profile[j - 1][1]);
      const a = profile[Math.max(0, j - 1)], b = profile[Math.min(n - 1, j + 1)];
      let nr = b[1] - a[1], ny = -(b[0] - a[0]);
      const nl = Math.hypot(nr, ny) || 1; nr /= nl; ny /= nl;
      const row = [];
      const sw = o.swayFn ? o.swayFn(py) : 0;
      for (let i = 0; i <= seg; i++) {
        const k = i / seg, ang = k * Math.PI * 2 + (r ? Math.PI : 0) + (o.phase || 0);
        const sa = Math.sin(ang), ca = Math.cos(ang);
        const u = r ? r[0] + (r[2] - r[0]) * k : k * Math.PI * 2 * Math.max(pr, 0.05);
        const v = r ? r[1] + (r[3] - r[1]) * ((py - y0) / (y1 - y0 || 1)) : len;
        row.push(this.v(bk, x + sa * pr, y + py, z + ca * pr, sa * nr, ny, ca * nr, u, v, col, sw));
      }
      if (prev) for (let i = 0; i < seg; i++) { bk.tri(prev[i], prev[i + 1], row[i + 1]); bk.tri(prev[i], row[i + 1], row[i]); }
      prev = row;
    }
  }

  /** Round-ish tube along local points; rx, ry numbers or fn(k). */
  tube(mat, pts, rx, ry, sides, color, o = N) {
    const bk = this.bucket(mat, o), col = lin(color);
    const n = pts.length;
    let prev = null, len = 0;
    for (let i = 0; i < n; i++) {
      const p = pts[i], a = pts[Math.max(0, i - 1)], c = pts[Math.min(n - 1, i + 1)];
      if (i) len += Math.hypot(p[0] - pts[i - 1][0], p[1] - pts[i - 1][1], p[2] - pts[i - 1][2]);
      let tx = c[0] - a[0], ty = c[1] - a[1], tz = c[2] - a[2];
      const tl = Math.hypot(tx, ty, tz) || 1; tx /= tl; ty /= tl; tz /= tl;
      let sx = -tz, sz = tx; const sl = Math.hypot(sx, sz);
      if (sl < 1e-4) { sx = 1; sz = 0; } else { sx /= sl; sz /= sl; }
      const ux = -sz * ty, uy = sz * tx - sx * tz, uz = sx * ty;
      const k = n > 1 ? i / (n - 1) : 0;
      const w = typeof rx === 'function' ? rx(k) : rx, h = typeof ry === 'function' ? ry(k) : ry;
      const row = [];
      for (let s = 0; s <= sides; s++) {
        const t = (s / sides) * Math.PI * 2 + (o.phase || 0);
        const co = Math.cos(t), si = Math.sin(t);
        let nx = sx * co + ux * si, ny = uy * si, nz = sz * co + uz * si;
        const nl = Math.hypot(nx, ny, nz) || 1; nx /= nl; ny /= nl; nz /= nl;
        row.push(this.v(bk, p[0] + sx * co * w + ux * si * h, p[1] + uy * si * h, p[2] + sz * co * w + uz * si * h, nx, ny, nz, (s / sides) * 6.28 * w, len, col));
      }
      if (prev) for (let s = 0; s < sides; s++) { bk.tri(prev[s], row[s], row[s + 1]); bk.tri(prev[s], row[s + 1], prev[s + 1]); }
      prev = row;
    }
    if (o.caps) for (const [i, dir] of [[0, -1], [n - 1, 1]]) {
      const p = pts[i], q = pts[i === 0 ? 1 : n - 2];
      let nx = p[0] - q[0], ny = p[1] - q[1], nz = p[2] - q[2]; const l = Math.hypot(nx, ny, nz) || 1; nx /= l; ny /= l; nz /= l;
      const c = this.v(bk, p[0], p[1], p[2], nx, ny, nz, 0, 0, col);
      const k = n > 1 ? i / (n - 1) : 0;
      const w = typeof rx === 'function' ? rx(k) : rx, h = typeof ry === 'function' ? ry(k) : ry;
      let tx = (p[0] - q[0]) * dir, tz = (p[2] - q[2]) * dir; const tl = Math.hypot(tx, tz) || 1; tx /= tl; tz /= tl;
      const sx = -tz, sz = tx;
      const ring = [];
      for (let s = 0; s < sides; s++) {
        const t = (s / sides) * Math.PI * 2 + (o.phase || 0);
        ring.push(this.v(bk, p[0] + sx * Math.cos(t) * w, p[1] + Math.sin(t) * h, p[2] + sz * Math.cos(t) * w, nx, ny, nz, Math.cos(t) * w, Math.sin(t) * h, col));
      }
      for (let s = 0; s < sides; s++) {
        const A = ring[s], B = ring[(s + 1) % sides];
        dir > 0 ? bk.tri(c, B, A) : bk.tri(c, A, B);
      }
    }
  }

  /** Low-poly smooth ellipsoid (20 faces), for goods, rocks, bushes. */
  blob(mat, x, y, z, rx, ry, rz, color, o = N, jitter = 0, seed = 1) {
    const bk = this.bucket(mat, o), col = lin(color);
    const ids = ICO_V.map((p, i) => {
      const j = 1 + jitter * (Math.sin(seed * 12.9898 + i * 78.233) * 0.5);
      return this.v(bk, x + p[0] * rx * j, y + p[1] * ry * j, z + p[2] * rz * j, p[0], p[1], p[2], p[0] * rx + p[2] * rz, p[1] * ry, col);
    });
    for (const f of ICO_F) bk.tri(ids[f[0]], ids[f[1]], ids[f[2]]);
  }

  /** Append an arbitrary BufferGeometry (position, normal, uv), optionally scaled. */
  geo(mat, g, x, y, z, color, o = N, yaw = 0, scale = 1) {
    const bk = this.bucket(mat, o), col = lin(color);
    const p = g.attributes.position, n = g.attributes.normal, t = g.attributes.uv;
    const c = Math.cos(yaw), s = Math.sin(yaw);
    const ids = new Array(p.count);
    for (let i = 0; i < p.count; i++) {
      const px = p.getX(i) * scale, py = p.getY(i) * scale, pz = p.getZ(i) * scale;
      const nx = n.getX(i), ny = n.getY(i), nz = n.getZ(i);
      ids[i] = this.v(bk, x + px * c + pz * s, y + py, z - px * s + pz * c, nx * c + nz * s, ny, -nx * s + nz * c, t ? t.getX(i) : 0, t ? t.getY(i) : 0, col);
    }
    const ix = g.index;
    const count = ix ? ix.count : p.count;
    for (let i = 0; i < count; i += 3) bk.tri(ids[ix ? ix.getX(i) : i], ids[ix ? ix.getX(i + 1) : i + 1], ids[ix ? ix.getX(i + 2) : i + 2]);
  }

  /** Grid surface: rows[j][i] = [x,y,z,u,v]; faces point along (di x dj); normals smoothed over the grid. */
  grid(mat, rows, color, o = N, flip = false) {
    const bk = this.bucket(mat, o), col = lin(color);
    const nr = rows.length, nc = rows[0].length;
    const ids = [];
    for (let j = 0; j < nr; j++) {
      const row = [];
      for (let i = 0; i < nc; i++) {
        const p = rows[j][i];
        let a = rows[j][Math.max(0, i - 1)], b = rows[j][Math.min(nc - 1, i + 1)];
        // a row pinched to a point (pyramid apex) has no tangent of its own: borrow the neighbouring row's
        if (nr > 1 && Math.abs(b[0] - a[0]) + Math.abs(b[1] - a[1]) + Math.abs(b[2] - a[2]) < 1e-4) {
          const jn = j > 0 ? j - 1 : j + 1;
          a = rows[jn][Math.max(0, i - 1)]; b = rows[jn][Math.min(nc - 1, i + 1)];
        }
        const c = rows[Math.max(0, j - 1)][i], d = rows[Math.min(nr - 1, j + 1)][i];
        const ux = b[0] - a[0], uy = b[1] - a[1], uz = b[2] - a[2], vx = d[0] - c[0], vy = d[1] - c[1], vz = d[2] - c[2];
        let nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx;
        const l = Math.hypot(nx, ny, nz) || 1; const k = flip ? -1 / l : 1 / l;
        nx *= k; ny *= k; nz *= k;
        row.push(this.v(bk, p[0], p[1], p[2], nx, ny, nz, p[3], p[4], col));
      }
      ids.push(row);
    }
    for (let j = 0; j + 1 < nr; j++) for (let i = 0; i + 1 < nc; i++) {
      const a = ids[j][i], b = ids[j][i + 1], c = ids[j + 1][i + 1], d = ids[j + 1][i];
      if (flip) { bk.tri(a, d, c); bk.tri(a, c, b); } else { bk.tri(a, b, c); bk.tri(a, c, d); }
    }
  }
}

const ICO_T = (1 + Math.sqrt(5)) / 2;
const ICO_V = [[-1, ICO_T, 0], [1, ICO_T, 0], [-1, -ICO_T, 0], [1, -ICO_T, 0], [0, -1, ICO_T], [0, 1, ICO_T], [0, -1, -ICO_T], [0, 1, -ICO_T], [ICO_T, 0, -1], [ICO_T, 0, 1], [-ICO_T, 0, -1], [-ICO_T, 0, 1]]
  .map((v) => { const l = Math.hypot(...v); return [v[0] / l, v[1] / l, v[2] / l]; });
const ICO_F = [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8], [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]];
