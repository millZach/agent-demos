// Shared helpers for the village: local frames over one Batch, coloured geometry, instance pools, organic shapes.
import * as THREE from 'three';
import { mergeVertices } from 'three/addons/utils/BufferGeometryUtils.js';
import { ensure } from '../../kit/geo.js';
import { noise3 } from '../../kit/noise.js';

/** sRGB hex to the linear [r,g,b] multiplier that vertex and instance colours use. */
export const hex = (h) => { const c = new THREE.Color(h); return [c.r, c.g, c.b]; };
/** Tints for the shared wood texture. */
export const WOOD = {
  black: [0.2, 0.17, 0.16], dark: [0.38, 0.3, 0.26], old: [0.56, 0.45, 0.37], mid: [0.9, 0.75, 0.6],
  light: [1.75, 1.5, 1.18], pale: [2.3, 2.05, 1.6], grey: [0.85, 0.86, 0.9], red: [1.3, 0.45, 0.28],
};
export const mul = (c, k) => [c[0] * k, c[1] * k, c[2] * k];

/** Indexed builder with per-vertex colour. */
export class CB {
  constructor() { this.p = []; this.u = []; this.c = []; this.i = []; }
  vert(x, y, z, u = 0, v = 0, col = [1, 1, 1]) { this.p.push(x, y, z); this.u.push(u, v); this.c.push(col[0], col[1], col[2]); return this.p.length / 3 - 1; }
  tri(a, b, c) { this.i.push(a, b, c); }
  quad(a, b, c, d) { this.i.push(a, b, c, a, c, d); }
  /** rows[j][i] = [x,y,z,u,v,colour]; faces point along (di x dj). */
  grid(rows, flip = false) {
    const ids = rows.map((r) => r.map((q) => this.vert(q[0], q[1], q[2], q[3], q[4], q[5])));
    for (let j = 0; j + 1 < ids.length; j++) for (let i = 0; i + 1 < ids[j].length; i++) {
      const a = ids[j][i], b = ids[j][i + 1], c = ids[j + 1][i + 1], d = ids[j + 1][i];
      if (flip) this.quad(a, d, c, b); else this.quad(a, b, c, d);
    }
  }
  get empty() { return this.i.length === 0; }
  build(normals = null) {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(this.p, 3));
    g.setAttribute('uv', new THREE.Float32BufferAttribute(this.u, 2));
    g.setAttribute('color', new THREE.Float32BufferAttribute(this.c, 3));
    g.setIndex(this.i);
    if (normals) g.setAttribute('normal', new THREE.Float32BufferAttribute(normals, 3));
    else g.computeVertexNormals();
    return g;
  }
}

const _e = new THREE.Euler(), _q = new THREE.Quaternion(), _p = new THREE.Vector3(), _s = new THREE.Vector3(), _d = new THREE.Vector3();
const UP = new THREE.Vector3(0, 1, 0);
export function matrix(t = {}) {
  const s = t.scale ?? 1;
  if (Array.isArray(s)) _s.set(s[0], s[1], s[2]); else _s.setScalar(s);
  _e.set(t.pitch || 0, t.yaw || 0, t.roll || 0, 'YXZ');
  return new THREE.Matrix4().compose(_p.set(t.x || 0, t.y || 0, t.z || 0), _q.setFromEuler(_e), _s);
}

/** A lumpy stone of radius about 1, mossy on top. */
export function rockGeometry(seed, detail = 1, rough = 0.34) {
  let g = new THREE.IcosahedronGeometry(1, detail);
  g.deleteAttribute('normal'); g.deleteAttribute('uv');
  g = mergeVertices(g);
  const p = g.attributes.position;
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i), y = p.getY(i), z = p.getZ(i);
    const k = 1 + noise3(x * 1.6 + seed, y * 1.6, z * 1.6) * rough + noise3(x * 3.3, y * 3.3 + seed, z * 3.3) * rough * 0.5;
    p.setXYZ(i, x * k, y * k, z * k);
  }
  g.computeVertexNormals();
  const n = g.attributes.normal;
  const uv = new Float32Array(p.count * 2), col = new Float32Array(p.count * 3);
  for (let i = 0; i < p.count; i++) {
    uv[i * 2] = (p.getX(i) + p.getZ(i) * 0.6) * 0.8;
    uv[i * 2 + 1] = (p.getY(i) + p.getZ(i) * 0.3) * 0.8;
    const moss = Math.max(0, n.getY(i) - 0.45) * 1.6;
    col.set([1 - 0.35 * moss, 1 + 0.05 * moss, 1 - 0.55 * moss], i * 3);
  }
  g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  g.setAttribute('color', new THREE.BufferAttribute(col, 3));
  return ensure(g);
}

/** A worn stepping stone: irregular disc, gently domed, radius about 1. */
export function discStone(seed, sides = 8) {
  const rows = [[1.0, -0.6], [0.98, 0.35], [0.8, 0.85], [0.001, 1.0]].map(([rad, y]) => Array.from({ length: sides + 1 }, (_, i) => {
    const a = ((i % sides) / sides) * Math.PI * 2;
    const k = 1 + noise3(Math.cos(a) * 1.4 + seed, Math.sin(a) * 1.4, seed) * 0.3;
    const x = Math.cos(a) * rad * k, z = Math.sin(a) * rad * k;
    return [x, y, z, x * 0.8, z * 0.8, [1, 1, 1]];
  }));
  const b = new CB();
  b.grid(rows, true);
  return b.build();
}

/** Split firewood: unit length along x, unit radius, dark bark with pale end grain. */
export function logGeometry(sides = 5) {
  const b = new CB();
  const bark = [0.42, 0.3, 0.24], end = [2.3, 1.85, 1.25], heart = [1.3, 0.85, 0.55];
  const ring = (i, x, col, u) => { const a = (i / sides) * Math.PI * 2; return [x, Math.sin(a), Math.cos(a), u, (i / sides) * 1.1, col]; };
  b.grid([Array.from({ length: sides + 1 }, (_, i) => ring(i, -0.5, bark, 0)), Array.from({ length: sides + 1 }, (_, i) => ring(i, 0.5, bark, 0.5))], true);
  for (const s of [-0.5, 0.5]) {
    const c = b.vert(s * 1.02, 0, 0, 0.3, 0.3, heart);
    const ids = Array.from({ length: sides }, (_, i) => { const a = (i / sides) * Math.PI * 2; return b.vert(s, Math.sin(a), Math.cos(a), 0.3 + Math.sin(a) * 0.1, 0.3 + Math.cos(a) * 0.1, end); });
    for (let i = 0; i < sides; i++) if (s > 0) b.tri(c, ids[(i + 1) % sides], ids[i]); else b.tri(c, ids[i], ids[(i + 1) % sides]);
  }
  return b.build();
}

export function createLib(ctx) {
  const { kit, root, layout, footprints, spots } = ctx;
  const { geo, mat } = kit;
  const batch = new kit.Batch({ name: 'village', cellSize: 400, fineDistance: 230 });
  const pools = new Map();
  const glows = [];

  function wrap(m, yaw) {
    const f = {
      m, yaw,
      add(g, material, t = {}) {
        batch.add(g, material, { matrix: m.clone().multiply(matrix(t)), color: t.color, fine: t.fine, cast: t.cast });
        return f;
      },
      parts(list, t = {}) {
        for (const p of list) f.add(p.geo, p.mat, { ...t, color: p.color ?? t.color, fine: t.fine || p.fine, cast: p.cast ?? t.cast });
        return f;
      },
      /** box with its base at y */
      box(w, h, d, material, x, y, z, t = {}) { return f.add(geo.box(w, h, d), material, { ...t, x, y, z }); },
      /** square timber from a to b */
      beam(a, b, w, h, material, t = {}) {
        const dx = b[0] - a[0], dy = b[1] - a[1], dz = b[2] - a[2];
        const len = Math.hypot(dx, dy, dz);
        return f.add(geo.box(w, h, len, { centered: true }), material, { ...t, x: (a[0] + b[0]) / 2, y: (a[1] + b[1]) / 2, z: (a[2] + b[2]) / 2, yaw: Math.atan2(dx, dz), pitch: -Math.atan2(dy, Math.hypot(dx, dz)) });
      },
      /** round pole from a to b */
      rod(a, b, r, material, t = {}) {
        _d.set(b[0] - a[0], b[1] - a[1], b[2] - a[2]);
        const len = _d.length();
        const local = new THREE.Matrix4().compose(new THREE.Vector3(a[0], a[1], a[2]), new THREE.Quaternion().setFromUnitVectors(UP, _d.normalize()), new THREE.Vector3(1, 1, 1));
        batch.add(geo.cylinder(t.top ?? r, r, len, t.sides || 4, { open: r < 0.06 }), material, { matrix: m.clone().multiply(local), color: t.color, fine: t.fine, cast: t.cast });
        return f;
      },
      sub(x, y, z, ly = 0) { return wrap(m.clone().multiply(matrix({ x, y, z, yaw: ly })), yaw + ly); },
      at(x, y, z) { return new THREE.Vector3(x, y, z).applyMatrix4(m); },
      /** queue one instance of a pool, placed in this frame */
      put(name, t = {}) { pools.get(name).items.push({ matrix: m.clone().multiply(matrix(t)), color: t.color }); return f; },
      spot(type, x, y, z, ly = 0, extra = {}) { const p = f.at(x, y, z); spots.add({ type, position: p, yaw: yaw + ly, ...extra }); return f; },
      glow(x, y, z, r = 1.5, color) { const p = f.at(x, y, z); glows.push({ x: p.x, y: p.y, z: p.z, r, color }); return f; },
      claim(x, z, w, d, ly = 0, kind = 'building') { const p = f.at(x, 0, z); footprints.add({ x: p.x, z: p.z, w, d, yaw: yaw + ly }, kind); return f; },
    };
    return f;
  }

  const lib = {
    batch,
    frame(x, y, z, yaw = 0) { return wrap(matrix({ x, y, z, yaw }), yaw); },
    /** instanced kind: name, geometry, material, kit.instances options (+ sway: true to move in the wind) */
    pool(name, geometry, material, opts = {}) { pools.set(name, { geometry, material, opts, items: [] }); },
    ground: (x, z) => layout.heightAt(x, z),
    /** lowest and highest ground under a rotated rectangle */
    span(x, z, w, d, yaw = 0) {
      const c = Math.cos(yaw), s = Math.sin(yaw);
      let lo = Infinity, hi = -Infinity;
      for (let i = -3; i <= 3; i++) for (let j = -3; j <= 3; j++) {
        const lx = (i / 6) * w, lz = (j / 6) * d;
        const h = layout.heightAt(x + lx * c + lz * s, z - lx * s + lz * c);
        lo = Math.min(lo, h); hi = Math.max(hi, h);
      }
      return { lo, hi };
    },
    flush() {
      // The village is compact, so one mesh per material beats the batch's square cells (which would split it at x=0/z=0).
      const merged = new Map();
      const tris = (list) => list.reduce((n, g) => n + g.index.count / 3, 0);
      const move = (key, e) => { const to = merged.get(key); if (to) to.list = to.list.concat(e.list); else merged.set(key, e); };
      for (const [key, e] of batch.groups) {
        const [uuid, , fine, cast, attrs] = key.split('|');
        e.list[0].computeBoundingBox();
        const region = e.list[0].boundingBox.min.x > -100 ? 'east' : 'west';
        move(`${uuid}|${region}|${fine}|${cast}|${attrs}`, { ...e });
      }
      // small detail and non-casting groups are not worth their own draw call
      for (const flag of [2, 3]) for (const [key, e] of [...merged]) {
        const parts = key.split('|');
        const want = flag === 2 ? 'false' : 'true';
        if (parts[flag] === want || tris(e.list) > 2500) continue;
        parts[flag] = want;
        merged.delete(key);
        move(parts.join('|'), { ...e, fine: flag === 2 ? false : e.fine, cast: flag === 3 ? true : e.cast });
      }
      batch.groups = merged;
      batch.build(root);
      for (const [name, p] of pools) {
        if (!p.items.length) continue;
        const { sway, ...opts } = p.opts;
        const meshes = kit.instances(p.geometry, p.material, p.items, { parent: root, name: `village-${name}`, cellSize: 1000, ...opts });
        if (sway) for (const mesh of meshes) kit.wind.apply(mesh);
      }
      if (glows.length) kit.lightPools(glows, root);
    },
  };

  // ---- materials of our own ----
  const unflipped = (translucent, roughness, key) => {
    // double sided, but both faces keep the authored (mostly upward) normal so thin blades never go black
    const m = new THREE.MeshStandardMaterial({ vertexColors: true, roughness, side: THREE.DoubleSide });
    m.onBeforeCompile = (shader) => {
      shader.fragmentShader = shader.fragmentShader.replace('#include <normal_fragment_begin>', '#include <normal_fragment_begin>\nnormal = normalize(vNormal);');
    };
    m.customProgramCacheKey = () => key;
    m.name = key;
    return kit.translucent(m, translucent);
  };
  lib.foliage = unflipped(0.75, 0.8, 'village-foliage');
  lib.straw = unflipped(0.35, 0.95, 'village-straw');
  lib.kit = kit;
  lib.mat = mat;
  lib.geo = geo;
  lib.roof = kit.roof;
  lib.arch = kit.arch;
  /** keep trees and other props off a fence or wall */
  lib.claimLine = (a, b, width = 0.6) => footprints.add({ pts: [[a[0], a[1]], [b[0], b[1]]], width }, 'prop');
  return lib;
}
