// Builds skinned geometry from code: every vertex knows its bone weights, palette slot and pattern coordinates.
import * as THREE from 'three';

export class SB {
  constructor() {
    this.pos = []; this.alt = []; this.bi = []; this.bw = []; this.sp = []; this.col = []; this.index = [];
  }

  /** bones: index or [[bone, weight], ...]. alt: [hang length m, side 1|2, bind-pose sag] for hanging sleeve cloth. */
  vert(p, bones, slot = 0, u = 0, v = 0, tint = 1, alt = null) {
    const list = typeof bones === 'number' ? [[bones, 1]] : bones.filter((b) => b[1] > 0.001).sort((a, b) => b[1] - a[1]).slice(0, 4);
    let sum = 0;
    for (const b of list) sum += b[1];
    for (let i = 0; i < 4; i++) {
      this.bi.push(i < list.length ? list[i][0] : 0);
      this.bw.push(i < list.length ? list[i][1] / sum : 0);
    }
    this.pos.push(p[0], p[1], p[2]);
    const a = alt || [0, 0, 0];
    this.alt.push(a[0], a[1], a[2]);
    this.sp.push(slot, u, v);
    if (typeof tint === 'number') this.col.push(tint, tint, tint);
    else this.col.push(tint[0], tint[1], tint[2]);
    return this.pos.length / 3 - 1;
  }

  tri(a, b, c) { this.index.push(a, b, c); }
  quad(a, b, c, d) { this.index.push(a, b, c, a, c, d); }

  /** fn(i/nu, j/nv) -> {p, b, s, u, v, t, a}. */
  shell(nu, nv, fn) {
    const rows = [];
    for (let j = 0; j <= nv; j++) {
      const row = [];
      for (let i = 0; i <= nu; i++) {
        const r = fn(i / nu, j / nv, i, j);
        row.push(this.vert(r.p, r.b, r.s, r.u ?? 0, r.v ?? r.p[1], r.t ?? 1, r.a));
      }
      rows.push(row);
    }
    for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) this.quad(rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]);
    return rows;
  }

  /** Ellipsoid. opts.shape(x,y,z unit) -> [x,y,z] to deform. */
  blob(c, r, nu, nv, bones, slot = 0, tint = 1, { shape = null, lat0 = -Math.PI / 2, lat1 = Math.PI / 2 } = {}) {
    return this.shell(nu, nv, (a, k) => {
      const lon = a * Math.PI * 2, lat = lat0 + (lat1 - lat0) * k;
      let x = Math.cos(lat) * Math.sin(lon), y = Math.sin(lat), z = Math.cos(lat) * Math.cos(lon);
      if (shape) [x, y, z] = shape(x, y, z);
      const p = [c[0] + x * r[0], c[1] + y * r[1], c[2] + z * r[2]];
      return { p, b: typeof bones === 'function' ? bones(p) : bones, s: slot, u: lon * r[0], v: p[1], t: tint };
    });
  }

  /** Tube along path [[x,y,z]]. rad: number | fn(i, k) -> r or [rx, rz]. bones: weights or fn(i, p). */
  tube(path, rad, n, bones, slot = 0, { tint = 1, cap0 = false, cap1 = false, uScale = 1 } = {}) {
    const rows = [];
    const L = path.length;
    let len = 0;
    for (let i = 0; i < L; i++) {
      const p = path[i], a = path[Math.max(0, i - 1)], c = path[Math.min(L - 1, i + 1)];
      if (i) len += Math.hypot(p[0] - path[i - 1][0], p[1] - path[i - 1][1], p[2] - path[i - 1][2]);
      let dx = c[0] - a[0], dy = c[1] - a[1], dz = c[2] - a[2];
      const dl = Math.hypot(dx, dy, dz) || 1; dx /= dl; dy /= dl; dz /= dl;
      // A = +Z made perpendicular to the path (or +X when the path runs along Z), B = d x A
      let ax = -dz * dx, ay = -dz * dy, az = 1 - dz * dz;
      if (Math.abs(dz) > 0.94) { ax = 1 - dx * dx; ay = -dx * dy; az = -dx * dz; }
      const al = Math.hypot(ax, ay, az) || 1; ax /= al; ay /= al; az /= al;
      const bx = dy * az - dz * ay, by = dz * ax - dx * az, bz = dx * ay - dy * ax;
      let r = typeof rad === 'function' ? rad(i, i / (L - 1)) : rad;
      if (typeof r === 'number') r = [r, r];
      const row = [];
      const w = typeof bones === 'function' ? bones(i, p) : bones;
      for (let s = 0; s <= n; s++) {
        const t = (s / n) * Math.PI * 2;
        const co = Math.cos(t) * r[1], si = Math.sin(t) * r[0];
        row.push(this.vert([p[0] + ax * co + bx * si, p[1] + ay * co + by * si, p[2] + az * co + bz * si], w, slot, (s / n) * Math.PI * 2 * r[0] * uScale, len, tint));
      }
      rows.push(row);
    }
    for (let j = 0; j + 1 < L; j++) for (let i = 0; i < n; i++) this.quad(rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]);
    for (const [cap, i] of [[cap0, 0], [cap1, L - 1]]) {
      if (!cap) continue;
      const w = typeof bones === 'function' ? bones(i, path[i]) : bones;
      const c = this.vert(path[i], w, slot, 0, 0, tint);
      for (let s = 0; s < n; s++) this.tri(c, rows[i][s], rows[i][s + 1]);
    }
    return rows;
  }

  box(c, size, bones, slot = 0, tint = 1) {
    const [w, h, d] = [size[0] / 2, size[1] / 2, size[2] / 2];
    const faces = [
      [[1, -1, 1], [1, -1, -1], [1, 1, -1], [1, 1, 1]], [[-1, -1, -1], [-1, -1, 1], [-1, 1, 1], [-1, 1, -1]],
      [[-1, 1, 1], [1, 1, 1], [1, 1, -1], [-1, 1, -1]], [[-1, -1, -1], [1, -1, -1], [1, -1, 1], [-1, -1, 1]],
      [[-1, -1, 1], [1, -1, 1], [1, 1, 1], [-1, 1, 1]], [[1, -1, -1], [-1, -1, -1], [-1, 1, -1], [1, 1, -1]],
    ];
    for (const f of faces) {
      const ids = f.map((q) => {
        const p = [c[0] + q[0] * w, c[1] + q[1] * h, c[2] + q[2] * d];
        return this.vert(p, typeof bones === 'function' ? bones(p) : bones, slot, p[0] + p[2], p[1], tint);
      });
      this.quad(ids[0], ids[1], ids[2], ids[3]);
    }
  }

  build() {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(this.pos, 3));
    g.setAttribute('color', new THREE.Float32BufferAttribute(this.col, 3));
    g.setAttribute('aIdx', new THREE.Float32BufferAttribute(this.bi, 4));
    g.setAttribute('aWt', new THREE.Float32BufferAttribute(this.bw, 4));
    g.setAttribute('aAlt', new THREE.Float32BufferAttribute(this.alt, 3));
    g.setAttribute('aSP', new THREE.Float32BufferAttribute(this.sp, 3));
    g.setIndex(this.index);
    g.computeVertexNormals();
    weld(g);
    return g;
  }
}

/** Smooth normals across duplicated seam vertices, keeping real corners hard. */
function weld(g) {
  const p = g.attributes.position.array, n = g.attributes.normal.array;
  const map = new Map();
  for (let i = 0; i < p.length / 3; i++) {
    const k = `${Math.round(p[i * 3] * 2000)},${Math.round(p[i * 3 + 1] * 2000)},${Math.round(p[i * 3 + 2] * 2000)}`;
    let a = map.get(k);
    if (!a) map.set(k, (a = []));
    a.push(i);
  }
  const src = n.slice();
  for (const group of map.values()) {
    if (group.length < 2) continue;
    for (const i of group) {
      let x = 0, y = 0, z = 0;
      for (const j of group) {
        const d = src[i * 3] * src[j * 3] + src[i * 3 + 1] * src[j * 3 + 1] + src[i * 3 + 2] * src[j * 3 + 2];
        if (d > 0.3) { x += src[j * 3]; y += src[j * 3 + 1]; z += src[j * 3 + 2]; }
      }
      const l = Math.hypot(x, y, z);
      if (l > 1e-6) { n[i * 3] = x / l; n[i * 3 + 1] = y / l; n[i * 3 + 2] = z / l; }
    }
  }
}
