// Cut stones, mitred mouldings and the small geometry helpers of the prism room.
import * as THREE from 'three';
import { V, PI2 } from '../common.js';

const FAR = 1e4; // "no outline on this side" for aEdge

function build(pos, nor, uv, edge) {
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setAttribute('aEdge', new THREE.Float32BufferAttribute(edge, 3));
  return g;
}

/**
 * A cut stone: the solid inside every plane [nx, ny, nz, d] (n.p <= d). Faces stay flat and
 * `aEdge` holds the distance to each face's outline, so facet edges can catch the light.
 */
export function hull(planes) {
  const P = planes.map(([x, y, z, d]) => { const l = Math.hypot(x, y, z); return { n: V(x / l, y / l, z / l), d: d / l }; });
  const pos = [], nor = [], uv = [], edge = [];
  P.forEach(({ n, d }, i) => {
    const u = (Math.abs(n.y) < 0.9 ? V(0, 1, 0) : V(1, 0, 0)).cross(n).normalize();
    const v = n.clone().cross(u);
    const c = n.clone().multiplyScalar(d);
    let poly = [[1, 1], [-1, 1], [-1, -1], [1, -1]].map(([a, b]) => c.clone().addScaledVector(u, a * 500).addScaledVector(v, b * 500));
    for (let j = 0; j < P.length && poly.length; j++) {
      if (j === i) continue;
      const { n: m, d: e } = P[j];
      const out = [];
      for (let k = 0; k < poly.length; k++) {
        const a = poly[k], b = poly[(k + 1) % poly.length];
        const da = m.dot(a) - e, db = m.dot(b) - e;
        if (da <= 1e-7) out.push(a);
        if ((da < -1e-7 && db > 1e-7) || (da > 1e-7 && db < -1e-7)) out.push(a.clone().lerp(b, da / (da - db)));
      }
      poly = out;
    }
    poly = poly.filter((a, k) => a.distanceToSquared(poly[(k + 1) % poly.length]) > 1e-9);
    if (poly.length < 3) return;
    const mid = poly.reduce((s, p) => s.add(p), V(0, 0, 0)).multiplyScalar(1 / poly.length);
    poly.forEach((a, k) => {
      const b = poly[(k + 1) % poly.length];
      const h = mid.clone().sub(a).cross(b.clone().sub(a)).length() / a.distanceTo(b);
      for (const [p, dist] of [[mid, h], [a, 0], [b, 0]]) {
        pos.push(p.x, p.y, p.z);
        nor.push(n.x, n.y, n.z);
        uv.push(p.dot(u), p.dot(v));
        edge.push(dist, FAR, FAR);
      }
    });
  });
  return build(pos, nor, uv, edge);
}

/** A box with every edge and corner cut: the basic crystal block. */
export function chamferBox(w, h, d, c) {
  const x = w / 2, y = h / 2, z = d / 2;
  const P = [[1, 0, 0, x], [-1, 0, 0, x], [0, 1, 0, y], [0, -1, 0, y], [0, 0, 1, z], [0, 0, -1, z]];
  for (const a of [-1, 1]) {
    for (const b of [-1, 1]) {
      P.push([a, b, 0, x + y - c], [a, 0, b, x + z - c], [0, a, b, y + z - c]);
      for (const e of [-1, 1]) P.push([a, b, e, x + y + z - c * 2.2]);
    }
  }
  return hull(P);
}

/** A keycap or table-cut stone: base w x d at y=0, narrowing by `lean` to the top at y=h. */
export function tableCut(w, h, d, lean, c) {
  const x = w / 2, z = d / 2;
  const P = [[0, 1, 0, h], [0, -1, 0, 0]];
  for (const s of [-1, 1]) {
    P.push([s * h, lean, 0, h * x], [0, lean, s * h, h * z]);
    P.push([s, 1, 0, x - lean + h - c], [0, 1, s, z - lean + h - c]);
    for (const t of [-1, 1]) P.push([s, 0, t, x + z - c * 2.4]);
  }
  return hull(P);
}

/** An n-sided prism standing on y=0, with bevelled ends. r0 and r1 are the radii at foot and top. */
export function prismCut(n, r0, r1, h, bevel = 0.04, turn = 0) {
  const P = [[0, 1, 0, h], [0, -1, 0, 0]];
  const k = Math.cos(Math.PI / n);
  for (let i = 0; i < n; i++) {
    const a = (i / n) * PI2 + turn, cx = Math.cos(a), cz = Math.sin(a);
    const a0 = r0 * k, a1 = r1 * k;
    P.push([cx * h, a0 - a1, cz * h, h * a0]);
    P.push([cx, 1, cz, a1 + h - bevel], [cx, -1, cz, a0 - bevel]);
  }
  return hull(P);
}

/** A quartz point: six sides and a six-faced tip. */
export function quartz(r, h, tip, skew = 0) {
  const P = [[0, -1, 0, 0]];
  const k = r * Math.cos(Math.PI / 6);
  for (let i = 0; i < 6; i++) {
    const a = (i / 6) * PI2, cx = Math.cos(a), cz = Math.sin(a), q = tip * (1 + skew * Math.sin(i * 2.7));
    P.push([cx, 0, cz, k], [cx * q, k, cz * q, k * (h + q)]);
  }
  return hull(P);
}

/** A brilliant-cut stone of radius r, table up. */
export function brilliant(r) {
  const P = [[0, 1, 0, r * 0.36]];
  for (let i = 0; i < 16; i++) {
    const a = (i / 16) * PI2;
    P.push([Math.cos(a), 0, Math.sin(a), r]);
  }
  const ring = (n, turn, tilt, y, up) => {
    for (let i = 0; i < n; i++) {
      const a = ((i + turn) / n) * PI2;
      const nx = Math.sin(tilt) * Math.cos(a), ny = Math.cos(tilt) * up, nz = Math.sin(tilt) * Math.sin(a);
      P.push([nx, ny, nz, nx * r * Math.cos(a) + ny * y * r + nz * r * Math.sin(a)]);
    }
  };
  ring(8, 0, 0.62, 0.05, 1);
  ring(8, 0.5, 0.78, 0.04, 1);
  ring(8, 0, 0.86, -0.05, -1);
  ring(8, 0.5, 0.78, -0.04, -1);
  return hull(P);
}

/** A faceted ellipsoid, for domes and polished pebbles of crystal. */
export function facetDome(rx, ry, rz, rows = 3, n = 10, floor = null) {
  const P = [];
  if (floor !== null) P.push([0, -1, 0, -floor]);
  const plane = (el, az) => {
    const u = [Math.cos(el) * Math.cos(az), Math.sin(el), Math.cos(el) * Math.sin(az)];
    P.push([u[0] / rx, u[1] / ry, u[2] / rz, 1]);
  };
  const lo = floor !== null ? 0 : -rows;
  for (let j = lo; j <= rows; j++) {
    if (Math.abs(j) === rows) { plane((Math.sign(j) * Math.PI) / 2, 0); continue; }
    const el = (j / rows) * (Math.PI / 2) + (floor !== null && j === 0 ? 0.12 : 0);
    for (let i = 0; i < n; i++) plane(el, ((i + (j & 1) * 0.5) / n) * PI2);
  }
  return hull(P);
}

/** An irregular splinter, roughly of radius 1. */
export function shard(R, planes = 9, stretch = [1, 1, 1]) {
  const P = [];
  for (let i = 0; i < planes; i++) {
    const y = 1 - (2 * (i + 0.5)) / planes, a = i * 2.39996 + R() * 1.1, s = Math.sqrt(Math.max(0, 1 - y * y));
    const n = [Math.cos(a) * s + (R() - 0.5) * 0.5, y + (R() - 0.5) * 0.5, Math.sin(a) * s + (R() - 0.5) * 0.5];
    const d = 0.35 + R() * 0.4;
    P.push([n[0] / stretch[0], n[1] / stretch[1], n[2] / stretch[2], d * Math.hypot(...n)]);
  }
  for (let a = 0; a < 3; a++) for (const s of [-1, 1]) { const n = [0, 0, 0]; n[a] = s / stretch[a]; P.push([...n, 1]); }
  return hull(P);
}

/** Flat triangles from a list of corner triples, each with its own outline distances. */
export function facets(tris) {
  const pos = [], nor = [], uv = [], edge = [];
  const e1 = V(0, 0, 0), e2 = V(0, 0, 0), n = V(0, 0, 0);
  for (const [a, b, c] of tris) {
    n.crossVectors(e1.subVectors(b, a), e2.subVectors(c, a));
    const area = n.length();
    if (area < 1e-9) continue;
    n.divideScalar(area);
    const h = [area / b.distanceTo(c), area / c.distanceTo(a), area / a.distanceTo(b)];
    [a, b, c].forEach((p, i) => {
      pos.push(p.x, p.y, p.z);
      nor.push(n.x, n.y, n.z);
      uv.push(Math.atan2(p.z, p.x) / PI2, p.y);
      edge.push(i === 0 ? h[0] : 0, i === 1 ? h[1] : 0, i === 2 ? h[2] : 0);
    });
  }
  return build(pos, nor, uv, edge);
}

/** One geometry out of several [geometry, matrix?] parts (position, normal, uv). */
export function merge(parts) {
  const pos = [], nor = [], uv = [];
  for (const [geo, m] of parts) {
    const g = geo.index ? geo.toNonIndexed() : geo.clone();
    if (m) g.applyMatrix4(m);
    pos.push(...g.attributes.position.array);
    nor.push(...g.attributes.normal.array);
    uv.push(...(g.attributes.uv ? g.attributes.uv.array : new Float32Array(g.attributes.position.count * 2)));
  }
  const out = new THREE.BufferGeometry();
  out.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  out.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
  out.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  return out;
}

export function mat4(x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0, sx = 1, sy = sx, sz = sx) {
  return new THREE.Matrix4().compose(V(x, y, z), new THREE.Quaternion().setFromEuler(new THREE.Euler(rx, ry, rz)), V(sx, sy, sz));
}

// ---- mouldings ------------------------------------------------------------------------------
// The four rails of a rectangle: e runs along the rail, o points away from the opening.
const sides = (a, b) => [
  { e: V(1, 0, 0), o: V(0, 1, 0), inner: b, half: a },
  { e: V(0, -1, 0), o: V(1, 0, 0), inner: a, half: b },
  { e: V(-1, 0, 0), o: V(0, -1, 0), inner: b, half: a },
  { e: V(0, 1, 0), o: V(-1, 0, 0), inner: a, half: b },
];

/**
 * A mitred frame around an opening of half size a x b. `paths` are strips of the cross
 * section as [u outward, v toward the viewer], listed from the inner back to the outer back;
 * each strip shades smoothly and the joins between strips stay crisp.
 */
export function moulding(a, b, paths, { tileU = 1, tileV = 1, seg = 1, deform = null } = {}) {
  const pos = [], nor = [], uv = [], edge = [];
  const strips = [];
  let arc = 0;
  for (const path of paths) {
    const len = [0];
    for (let i = 1; i < path.length; i++) len.push(len[i - 1] + Math.hypot(path[i][0] - path[i - 1][0], path[i][1] - path[i - 1][1]));
    const flat = path.slice(1).map((p, i) => { const du = p[0] - path[i][0], dv = p[1] - path[i][1], l = Math.hypot(du, dv) || 1; return [-dv / l, du / l]; });
    const smooth = path.map((_, i) => {
      const m = flat[Math.max(0, i - 1)], n = flat[Math.min(flat.length - 1, i)];
      const x = m[0] + n[0], y = m[1] + n[1], l = Math.hypot(x, y) || 1;
      return [x / l, y / l];
    });
    strips.push({ path, len, smooth, from: arc });
    arc += len[len.length - 1];
  }
  const P = V(0, 0, 0);
  sides(a, b).forEach(({ e, o, inner, half }, k) => {
    for (const { path, len, smooth, from } of strips) {
      const total = len[len.length - 1];
      const corner = (i, s) => {
        const [u, v] = path[i], along = s * (half + u);
        P.copy(o).multiplyScalar(inner + u).addScaledVector(e, along);
        P.z = v;
        if (deform) deform(P);
        pos.push(P.x, P.y, P.z);
        const [nu, nv] = smooth[i];
        nor.push(o.x * nu, o.y * nu, nv);
        uv.push(along / tileU + k * 0.37, (from + len[i]) / tileV);
        edge.push(len[i], total - len[i], Math.max(0, half + u - Math.abs(along)) * 0.71);
      };
      for (let i = 0; i < path.length - 1; i++) {
        for (let j = 0; j < seg; j++) {
          const s0 = -1 + (2 * j) / seg, s1 = -1 + (2 * (j + 1)) / seg;
          corner(i, s0); corner(i, s1); corner(i + 1, s1);
          corner(i, s0); corner(i + 1, s1); corner(i + 1, s0);
        }
      }
    }
  });
  return build(pos, nor, uv, edge);
}

/** Evenly spaced places along the four rails, oriented x along, y outward, z to the viewer. */
export function along(a, b, u, v, spacing, margin = 0) {
  const out = [];
  const Z = V(0, 0, 1);
  sides(a, b).forEach(({ e, o, inner, half }, k) => {
    const q = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(e, o, Z));
    const len = 2 * (half + u - margin), n = Math.max(1, Math.round(len / spacing));
    for (let i = 0; i < n; i++) {
      const s = -len / 2 + ((i + 0.5) * len) / n;
      const p = o.clone().multiplyScalar(inner + u).addScaledVector(e, s);
      p.z = v;
      out.push({ p, q, k, i, n, e, o });
    }
  });
  return out;
}

export const corners = (a, b, u, v = 0) => [[-1, 1], [1, 1], [1, -1], [-1, -1]].map(([x, y]) => ({ p: V(x * (a + u), y * (b + u), v), x, y }));

/** A quarter-round, a hollow or an S between two points of a cross section. */
export function curve([u0, v0], [u1, v1], kind, n = 8) {
  const out = [];
  for (let i = 0; i <= n; i++) {
    const t = i / n, a = (t * Math.PI) / 2;
    let x = t, y = t;
    if (kind === 'round') { x = 1 - Math.cos(a); y = Math.sin(a); }
    else if (kind === 'cove') { x = Math.sin(a); y = 1 - Math.cos(a); }
    else if (kind === 'ogee') { y = t - Math.sin(t * PI2) / PI2 * 0.85; }
    else if (kind === 'bead') { y = Math.sin(t * Math.PI); out.push([u0 + (u1 - u0) * (0.5 - 0.5 * Math.cos(t * Math.PI)), v0 + (v1 - v0) * y]); continue; }
    out.push([u0 + (u1 - u0) * x, v0 + (v1 - v0) * y]);
  }
  return out;
}
