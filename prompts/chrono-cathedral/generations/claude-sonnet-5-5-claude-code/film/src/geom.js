// Procedural geometry: faceted crystal solids, filaments of frozen light and
// stained-glass panes. Everything is built in code; nothing is loaded.
import * as THREE from 'three';

const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
export const vec = V;

export class CrystalBuilder {
  constructor(rng) {
    this.rng = rng;
    this.position = [];
    this.normal = [];
    this.tan = [];
    this.edge = [];
    this.color = [];
    this.info = [];
  }

  // One flat facet. `uv` holds each corner's [across-facet 0..1, along-length].
  // `triEdge` marks facets whose third side is also an edge (pointed tips).
  face(pts, uvs, color, tangent, kind, radius, interior) {
    const n = V().subVectors(pts[1], pts[0]).cross(V().subVectors(pts[pts.length - 1], pts[0]));
    if (n.lengthSq() < 1e-10) n.subVectors(pts[2], pts[1]).cross(V().subVectors(pts[0], pts[1]));
    if (n.lengthSq() < 1e-10) return;
    n.normalize();
    const centre = V();
    for (const p of pts) centre.add(p);
    centre.divideScalar(pts.length);
    let flip = false;
    if (interior && n.dot(V().subVectors(centre, interior)) < 0) {
      n.negate();
      flip = true;
    }
    const hash = this.rng();
    const order = pts.length === 4 ? [0, 1, 2, 0, 2, 3] : [0, 1, 2];
    if (flip) {
      for (let i = 0; i < order.length; i += 3) [order[i + 1], order[i + 2]] = [order[i + 2], order[i + 1]];
    }
    for (const k of order) {
      const p = pts[k];
      this.position.push(p.x, p.y, p.z);
      this.normal.push(n.x, n.y, n.z);
      this.tan.push(tangent.x, tangent.y, tangent.z);
      this.edge.push(uvs[k][0], uvs[k][1]);
      this.color.push(color[0], color[1], color[2]);
      this.info.push(hash, kind, radius, 0);
    }
  }

  // Sweep an n-sided cross-section along a polyline, closed with pointed tips.
  sweep(points, radius, color, { sides = 6, kind = 0, twist = 0, tip = 1.6 } = {}) {
    const n = points.length;
    const rAt = typeof radius === 'function' ? radius : () => radius;
    const tangents = points.map((p, i) =>
      V().subVectors(points[Math.min(i + 1, n - 1)], points[Math.max(i - 1, 0)]).normalize());
    // Parallel-transport frames so facets never twist by accident.
    let side = Math.abs(tangents[0].y) < 0.92 ? V(0, 1, 0) : V(1, 0, 0);
    side = side.sub(tangents[0].clone().multiplyScalar(side.dot(tangents[0]))).normalize();
    const rings = [];
    let s = 0;
    const lengths = [];
    for (let i = 0; i < n; i++) {
      const t = tangents[i];
      side = side.clone().sub(t.clone().multiplyScalar(side.dot(t))).normalize();
      const bi = V().crossVectors(t, side);
      const r = rAt(n === 1 ? 0 : i / (n - 1));
      const ring = [];
      for (let k = 0; k < sides; k++) {
        const a = (k / sides) * Math.PI * 2 + twist * (i / (n - 1));
        ring.push(points[i].clone()
          .addScaledVector(side, Math.cos(a) * r)
          .addScaledVector(bi, Math.sin(a) * r));
      }
      rings.push(ring);
      if (i > 0) s += points[i].distanceTo(points[i - 1]);
      lengths.push(s);
    }
    for (let i = 0; i < n - 1; i++) {
      const mid = V().addVectors(points[i], points[i + 1]).multiplyScalar(0.5);
      const r = rAt((i + 0.5) / (n - 1));
      for (let k = 0; k < sides; k++) {
        const k2 = (k + 1) % sides;
        this.face([rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]],
          [[0, lengths[i]], [1, lengths[i]], [1, lengths[i + 1]], [0, lengths[i + 1]]],
          color, tangents[i], kind, r, mid);
      }
    }
    for (const end of [0, n - 1]) {
      const dir = tangents[end].clone().multiplyScalar(end === 0 ? -1 : 1);
      const r = rAt(end === 0 ? 0 : 1);
      if (r < 0.02) continue;
      const apex = points[end].clone().addScaledVector(dir, r * tip);
      for (let k = 0; k < sides; k++) {
        const k2 = (k + 1) % sides;
        this.face([rings[end][k], rings[end][k2], apex], [[0, 0], [1, 0], [0.5, r * tip]],
          color, dir, kind, r, points[end].clone().addScaledVector(dir, -r));
      }
    }
  }

  // A pointed gem: n-sided girdle with a tip at each end of `axis`.
  gem(centre, axis, length, radius, color, { sides = 6, kind = 0, belly = 0.38, roll = 0 } = {}) {
    const a = axis.clone().normalize();
    let side = Math.abs(a.y) < 0.92 ? V(0, 1, 0) : V(1, 0, 0);
    side = side.sub(a.clone().multiplyScalar(side.dot(a))).normalize();
    const bi = V().crossVectors(a, side);
    const base = centre.clone().addScaledVector(a, -length / 2);
    const top = centre.clone().addScaledVector(a, length / 2);
    const girdle = [];
    const gc = base.clone().addScaledVector(a, length * belly);
    for (let k = 0; k < sides; k++) {
      const ang = (k / sides) * Math.PI * 2 + roll;
      girdle.push(gc.clone().addScaledVector(side, Math.cos(ang) * radius).addScaledVector(bi, Math.sin(ang) * radius));
    }
    for (let k = 0; k < sides; k++) {
      const k2 = (k + 1) % sides;
      this.face([girdle[k], girdle[k2], top], [[0, 0], [1, 0], [0.5, length * 0.6]], color, a, kind, radius, gc);
      this.face([girdle[k2], girdle[k], base], [[0, 0], [1, 0], [0.5, length * 0.4]], color, a, kind, radius, gc);
    }
  }

  // A thin extruded polygon (wing, fin).
  plate(pts, thickness, normal, color, { kind = 1 } = {}) {
    const n = normal.clone().normalize();
    const top = pts.map((p) => p.clone().addScaledVector(n, thickness / 2));
    const bot = pts.map((p) => p.clone().addScaledVector(n, -thickness / 2));
    const c = V();
    for (const p of pts) c.add(p);
    c.divideScalar(pts.length);
    const t = V().subVectors(pts[1], pts[0]).normalize();
    for (let i = 1; i < pts.length - 1; i++) {
      this.face([top[0], top[i], top[i + 1]], [[0.5, 0], [0, 1], [1, 1]], color, t, kind, thickness, c);
      this.face([bot[0], bot[i + 1], bot[i]], [[0.5, 0], [0, 1], [1, 1]], color, t, kind, thickness, c);
    }
    for (let i = 0; i < pts.length; i++) {
      const j = (i + 1) % pts.length;
      this.face([top[i], top[j], bot[j], bot[i]], [[0, 0], [1, 0], [1, 1], [0, 1]], color, t, kind, thickness, c);
    }
  }

  build() {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(this.position, 3));
    g.setAttribute('normal', new THREE.Float32BufferAttribute(this.normal, 3));
    g.setAttribute('aTan', new THREE.Float32BufferAttribute(this.tan, 3));
    g.setAttribute('aEdge', new THREE.Float32BufferAttribute(this.edge, 2));
    g.setAttribute('aColor', new THREE.Float32BufferAttribute(this.color, 3));
    g.setAttribute('aInfo', new THREE.Float32BufferAttribute(this.info, 4));
    g.computeBoundingSphere();
    return g;
  }
}

// Camera-facing ribbons: the photon cores inside the glass, and free beams.
export class LineBuilder {
  constructor() {
    this.position = [];
    this.tan = [];
    this.data = []; // side, arclength, width, intensity
    this.color = [];
    this.index = [];
    this.count = 0;
  }

  add(points, width, color, intensity = 1) {
    const n = points.length;
    let s = 0;
    for (let i = 0; i < n; i++) {
      const t = V().subVectors(points[Math.min(i + 1, n - 1)], points[Math.max(i - 1, 0)]).normalize();
      if (i > 0) s += points[i].distanceTo(points[i - 1]);
      const w = typeof width === 'function' ? width(i / (n - 1)) : width;
      for (const side of [-1, 1]) {
        this.position.push(points[i].x, points[i].y, points[i].z);
        this.tan.push(t.x, t.y, t.z);
        this.data.push(side, s, w, intensity);
        this.color.push(color[0], color[1], color[2]);
      }
      if (i > 0) {
        const b = this.count + (i - 1) * 2;
        this.index.push(b, b + 1, b + 2, b + 1, b + 3, b + 2);
      }
    }
    this.count += n * 2;
  }

  build() {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(this.position, 3));
    g.setAttribute('aTan', new THREE.Float32BufferAttribute(this.tan, 3));
    g.setAttribute('aData', new THREE.Float32BufferAttribute(this.data, 4));
    g.setAttribute('aColor', new THREE.Float32BufferAttribute(this.color, 3));
    g.setIndex(this.index);
    g.computeBoundingSphere();
    return g;
  }
}

export class PaneBuilder {
  constructor(rng) {
    this.rng = rng;
    this.position = [];
    this.local = [];
    this.color = [];
  }

  // Fill a planar outline given as [x, y] pairs in the basis (origin, u, v).
  add(outline, origin, u, v, color, intensity = 1) {
    const shape = outline.map(([x, y]) => new THREE.Vector2(x, y));
    const tris = THREE.ShapeUtils.triangulateShape(shape, []);
    const seed = this.rng() * 97;
    for (const tri of tris) {
      for (const i of tri) {
        const [x, y] = outline[i];
        const p = origin.clone().addScaledVector(u, x).addScaledVector(v, y);
        this.position.push(p.x, p.y, p.z);
        this.local.push(x + seed, y, intensity);
        this.color.push(color[0], color[1], color[2]);
      }
    }
  }

  // Glass stretched over a curved surface: fn(u, v) gives the point.
  surface(fn, nu, nv, width, height, color, intensity) {
    const seed = this.rng() * 97;
    const vert = (i, j) => {
      const p = fn(i / nu, j / nv);
      this.position.push(p.x, p.y, p.z);
      this.local.push((i / nu) * width + seed, (j / nv) * height, intensity);
      this.color.push(color[0], color[1], color[2]);
    };
    for (let i = 0; i < nu; i++) {
      for (let j = 0; j < nv; j++) {
        for (const [a, b] of [[0, 0], [1, 0], [1, 1], [0, 0], [1, 1], [0, 1]]) vert(i + a, j + b);
      }
    }
  }

  build() {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(this.position, 3));
    g.setAttribute('aLocal', new THREE.Float32BufferAttribute(this.local, 3));
    g.setAttribute('aColor', new THREE.Float32BufferAttribute(this.color, 3));
    g.computeBoundingSphere();
    return g;
  }
}

// Pointed (two-centred) arch from (-half, 0) over (0, rise) to (half, 0).
export function archProfile(half, rise, segments = 24) {
  const cx = (rise * rise - half * half) / (2 * half);
  const r = cx + half;
  const apex = Math.atan2(rise, -cx);
  const left = [];
  for (let i = 0; i <= segments; i++) {
    const a = Math.PI + (apex - Math.PI) * (i / segments);
    left.push([cx + Math.cos(a) * r, Math.sin(a) * r]);
  }
  const right = left.slice(0, -1).reverse().map(([x, y]) => [-x, y]);
  return left.concat(right);
}

export function lerpPoints(a, b, segments) {
  const out = [];
  for (let i = 0; i <= segments; i++) out.push(a.clone().lerp(b, i / segments));
  return out;
}

export function curvePoints(fn, segments) {
  const out = [];
  for (let i = 0; i <= segments; i++) out.push(fn(i / segments));
  return out;
}
