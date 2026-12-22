// Shared textures and small helpers for the water module. Everything is generated here and deterministic.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

export const GRAVITY = 9.8;

function dataTexture(data, size, type, anisotropy = 8) {
  const t = new THREE.DataTexture(data, size, size, THREE.RGBAFormat, type);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.magFilter = THREE.LinearFilter;
  t.minFilter = THREE.LinearMipmapLinearFilter;
  t.generateMipmaps = true;
  t.anisotropy = anisotropy;
  t.needsUpdate = true;
  return t;
}

/** Tileable wave slopes: R,G = dh/dx, dh/dz (rms 1); B,A = their squares, so mipmaps keep the variance (LEAN). */
export function slopeTexture(r, size = 512) {
  const waves = [];
  while (waves.length < 52) {
    const mag = 3 * Math.pow(16, r());
    const ang = r.float(-1.15, 1.15) + (r.chance(0.28) ? 1.55 : 0);
    const kx = Math.round(Math.cos(ang) * mag), kz = Math.round(Math.sin(ang) * mag);
    if (kx || kz) waves.push({ kx, kz, a: Math.pow(Math.hypot(kx, kz), -1.6), p: r.float(0, Math.PI * 2) });
  }
  const sx = new Float32Array(size * size), sz = new Float32Array(size * size);
  const step = (Math.PI * 2) / size;
  for (const w of waves) {
    const dc = Math.cos(step * w.kx), ds = Math.sin(step * w.kx), ax = w.a * w.kx, az = w.a * w.kz;
    for (let j = 0; j < size; j++) {
      const base = w.p + step * w.kz * j;
      let c = Math.cos(base), s = Math.sin(base);
      for (let i = 0, k = j * size; i < size; i++, k++) {
        sx[k] -= ax * s; sz[k] -= az * s;
        const nc = c * dc - s * ds; s = s * dc + c * ds; c = nc;
      }
    }
  }
  let sum = 0;
  for (let i = 0; i < size * size; i++) sum += sx[i] * sx[i] + sz[i] * sz[i];
  const norm = 1 / Math.sqrt(sum / (2 * size * size));
  const data = new Uint16Array(size * size * 4);
  const half = THREE.DataUtils.toHalfFloat;
  for (let i = 0; i < size * size; i++) {
    const x = sx[i] * norm, z = sz[i] * norm;
    data[i * 4] = half(x); data[i * 4 + 1] = half(z); data[i * 4 + 2] = half(x * x); data[i * 4 + 3] = half(z * z);
  }
  return dataTexture(data, size, THREE.HalfFloatType);
}

function lattice(r, fx, fy) {
  const v = Float32Array.from({ length: fx * fy }, () => r());
  return (u, w) => {
    const x = u * fx, y = w * fy, i = Math.floor(x), j = Math.floor(y);
    let a = x - i, b = y - j;
    a = a * a * (3 - 2 * a); b = b * b * (3 - 2 * b);
    const i0 = ((i % fx) + fx) % fx, j0 = ((j % fy) + fy) % fy, i1 = (i0 + 1) % fx, j1 = (j0 + 1) % fy;
    const top = v[j0 * fx + i0] + (v[j0 * fx + i1] - v[j0 * fx + i0]) * a;
    const bot = v[j1 * fx + i0] + (v[j1 * fx + i1] - v[j1 * fx + i0]) * a;
    return top + (bot - top) * b;
  };
}
function fbm(r, fx, fy, octaves) {
  const o = Array.from({ length: octaves }, (_, i) => lattice(r, fx << i, fy << i));
  return (u, v) => {
    let s = 0, a = 1, n = 0;
    for (const f of o) { s += f(u, v) * a; n += a; a *= 0.55; }
    return s / n;
  };
}
function cells(r, n) {
  const pts = Array.from({ length: n * n }, () => [r.float(0.08, 0.92), r.float(0.08, 0.92)]);
  return (u, v) => {
    const x = u * n, y = v * n, i = Math.floor(x), j = Math.floor(y);
    let f1 = 9, f2 = 9;
    for (let b = -1; b <= 1; b++) for (let a = -1; a <= 1; a++) {
      const gx = i + a, gy = j + b, p = pts[(((gy % n) + n) % n) * n + (((gx % n) + n) % n)];
      const d = Math.hypot(gx + p[0] - x, gy + p[1] - y);
      if (d < f1) { f2 = f1; f1 = d; } else if (d < f2) f2 = d;
    }
    return [f1, f2];
  };
}

/** R = fine fbm, G = lacy cell borders, B = long streaks along v, A = broad patches. */
export function foamTexture(r, size = 256) {
  const a = fbm(r, 8, 8, 5), lace = cells(r, 11), wobble = fbm(r, 6, 6, 3), streak = fbm(r, 28, 3, 4), big = fbm(r, 3, 3, 4);
  const data = new Uint8Array(size * size * 4);
  const clamp = (v) => Math.max(0, Math.min(255, Math.round(v * 255)));
  for (let j = 0; j < size; j++) for (let i = 0; i < size; i++) {
    const u = i / size, v = j / size, k = (j * size + i) * 4;
    const [f1, f2] = lace(u + (wobble(u, v) - 0.5) * 0.07, v + (wobble(v, u) - 0.5) * 0.07);
    const edge = Math.max(0, 1 - (f2 - f1) / 0.24);
    data[k] = clamp((a(u, v) - 0.5) * 1.7 + 0.5);
    data[k + 1] = clamp(edge * edge);
    data[k + 2] = clamp((streak(u + (wobble(u, v) - 0.5) * 0.03, v) - 0.5) * 2.1 + 0.5);
    data[k + 3] = clamp((big(u, v) - 0.5) * 2.0 + 0.5);
  }
  return dataTexture(data, size, THREE.UnsignedByteType, 8);
}

/** The terrain heightfield as a texture, so water knows its own depth per pixel. Off the island reads very deep. */
export function heightTexture(layout) {
  const { n, heights, sdf } = layout.grid;
  const data = new Uint16Array(n * n);
  for (let i = 0; i < n * n; i++) data[i] = THREE.DataUtils.toHalfFloat(sdf[i] < -0.8 ? -30 : heights[i]);
  const t = new THREE.DataTexture(data, n, n, THREE.RedFormat, THREE.HalfFloatType);
  t.magFilter = t.minFilter = THREE.LinearFilter;
  t.generateMipmaps = false;
  t.needsUpdate = true;
  return t;
}

/** A closed, smooth boat path sampled by arc length. */
export function loopPath(layout, control) {
  const pts = layout.smoothPath(control, 1.2, true);
  pts.push(pts[0]);
  const len = [0];
  for (let i = 1; i < pts.length; i++) len.push(len[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
  const total = len[len.length - 1];
  const at = (s, out = [0, 0]) => {
    s = ((s % total) + total) % total;
    let lo = 0, hi = len.length - 1;
    while (hi - lo > 1) { const m = (lo + hi) >> 1; if (len[m] <= s) lo = m; else hi = m; }
    const k = (s - len[lo]) / (len[hi] - len[lo] || 1);
    out[0] = pts[lo][0] + (pts[hi][0] - pts[lo][0]) * k;
    out[1] = pts[lo][1] + (pts[hi][1] - pts[lo][1]) * k;
    return out;
  };
  return { total, at };
}

/** GLSL wrapper that applies the scene haze to a premultiplied-alpha colour. */
export const PREMULTIPLIED_FOG = /* glsl */ `
  { float fa = gl_FragColor.a; gl_FragColor.rgb /= max(fa, 0.015);
    #include <fog_fragment>
    gl_FragColor.rgb *= fa; }
`;

export const premultiplied = {
  transparent: true,
  blending: THREE.CustomBlending,
  blendSrc: THREE.OneFactor,
  blendDst: THREE.OneMinusSrcAlphaFactor,
  blendSrcAlpha: THREE.OneFactor,
  blendDstAlpha: THREE.OneMinusSrcAlphaFactor,
};

/**
 * Fold the tinted kit materials into their base material by scaling vertex colours, so that
 * pale, dark and plain timber (and red and black lacquer) merge into one draw call each.
 * Returns (geometry, material, tint?) => [geometry, material].
 */
export function folder(kit) {
  const { mat, geo } = kit;
  const into = new Map([[mat.woodDark, mat.wood], [mat.woodLight, mat.wood], [mat.lacquerBlack, mat.lacquer]]);
  return (geometry, material, tint) => {
    const base = into.get(material);
    if (!base && tint === undefined) return [geometry, material];
    const g = geometry.clone();
    geo.ensure(g);
    if (tint !== undefined) geo.paint(g, tint);
    if (!base) return [g, material];
    const kr = material.color.r / base.color.r, kg = material.color.g / base.color.g, kb = material.color.b / base.color.b;
    const c = g.attributes.color;
    for (let i = 0; i < c.count; i++) c.setXYZ(i, c.getX(i) * kr, c.getY(i) * kg, c.getZ(i) * kb);
    return [g, base];
  };
}

/** Merge meshes that share a material (whatever batch cell they fell in) into one. */
export function mergeByMaterial(ctx, meshes, parent, fineDistance = 260) {
  const groups = new Map();
  for (const m of meshes) {
    const fine = m.userData.farShadow === false;
    const key = `${m.material.uuid}|${fine}|${m.castShadow}|${Object.keys(m.geometry.attributes).sort().join()}`;
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(m);
  }
  for (const list of groups.values()) {
    if (list.length < 2) continue;
    const first = list[0];
    const geometry = mergeGeometries(list.map((m) => m.geometry), false);
    geometry.computeBoundingSphere();
    const mesh = new THREE.Mesh(geometry, first.material);
    mesh.name = first.name;
    mesh.castShadow = first.castShadow;
    mesh.receiveShadow = first.receiveShadow;
    mesh.matrixAutoUpdate = false;
    for (const m of list) { m.removeFromParent(); m.geometry.dispose(); }
    if (first.userData.farShadow === false) { mesh.userData.farShadow = false; ctx.kit.lod.register(mesh, fineDistance); }
    parent.add(mesh);
  }
}
