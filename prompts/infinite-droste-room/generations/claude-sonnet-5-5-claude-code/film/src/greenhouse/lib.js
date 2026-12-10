// Greenhouse building blocks: seeded variation, merged batches, organic geometry, shared shaders.
import * as THREE from 'three';
import { V, rng, clock, DUR, PI2, instanced } from '../common.js';

export const UP = V(0, 1, 0);

export function random(seed) {
  const r = rng(seed);
  const f = (a = 0, b = 1) => a + r() * (b - a);
  f.int = (n) => Math.floor(r() * n);
  f.pick = (list) => list[Math.floor(r() * list.length)];
  f.chance = (p) => r() < p;
  return f;
}

export const smooth = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
export const lerp = (a, b, t) => a + (b - a) * t;

/** Quaternion that points +z along `dir`, keeping +y as close to `up` as it can. */
export function aim(dir, up = UP, roll = 0) {
  const z = dir.clone().normalize();
  const u = up.clone().normalize();
  if (Math.abs(u.dot(z)) > 0.995) u.set(u.z, u.x, u.y);
  const x = u.cross(z).normalize();
  const y = z.clone().cross(x);
  const q = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, y, z));
  if (roll) q.multiply(new THREE.Quaternion().setFromAxisAngle(V(0, 0, 1), roll));
  return q;
}

export const euler = (x, y, z, order = 'XYZ') => new THREE.Quaternion().setFromEuler(new THREE.Euler(x, y, z, order));

export function matrix(p = V(0, 0, 0), q, s = 1) {
  const sc = typeof s === 'number' ? V(s, s, s) : Array.isArray(s) ? V(...s) : s;
  return new THREE.Matrix4().compose(Array.isArray(p) ? V(...p) : p, q || new THREE.Quaternion(), sc);
}

// ---- merging ------------------------------------------------------------------------------
export function merge(parts) {
  let nv = 0, ni = 0;
  for (const { geo } of parts) {
    nv += geo.attributes.position.count;
    ni += geo.index ? geo.index.count : geo.attributes.position.count;
  }
  const pos = new Float32Array(nv * 3), nor = new Float32Array(nv * 3), uv = new Float32Array(nv * 2), col = new Float32Array(nv * 3);
  const idx = new Uint32Array(ni);
  const v = new THREE.Vector3(), nm = new THREE.Matrix3();
  let ov = 0, oi = 0;
  for (const part of parts) {
    const { geo, color } = part;
    const m = part.matrix || new THREE.Matrix4();
    const P = geo.attributes.position, N = geo.attributes.normal, U = geo.attributes.uv, C = geo.attributes.color;
    nm.getNormalMatrix(m);
    for (let i = 0; i < P.count; i++) {
      const o = (ov + i) * 3;
      v.fromBufferAttribute(P, i).applyMatrix4(m);
      pos[o] = v.x; pos[o + 1] = v.y; pos[o + 2] = v.z;
      v.fromBufferAttribute(N, i).applyMatrix3(nm).normalize();
      nor[o] = v.x; nor[o + 1] = v.y; nor[o + 2] = v.z;
      if (U) { uv[(ov + i) * 2] = U.getX(i); uv[(ov + i) * 2 + 1] = U.getY(i); }
      let r = 1, g = 1, b = 1;
      if (C) { r = C.getX(i); g = C.getY(i); b = C.getZ(i); }
      if (color) { r *= color.r; g *= color.g; b *= color.b; }
      col[o] = r; col[o + 1] = g; col[o + 2] = b;
    }
    if (geo.index) for (let k = 0; k < geo.index.count; k++) idx[oi + k] = geo.index.getX(k) + ov;
    else for (let k = 0; k < P.count; k++) idx[oi + k] = k + ov;
    oi += geo.index ? geo.index.count : P.count;
    ov += P.count;
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.BufferAttribute(nor, 3));
  g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  g.setAttribute('color', new THREE.BufferAttribute(col, 3));
  g.setIndex(new THREE.BufferAttribute(idx, 1));
  return g;
}

/** Gathers many one-off pieces and draws them as one mesh per material. */
export class Batch {
  constructor() { this.groups = new Map(); }

  add(mat, geo, { p, q, r, s = 1, m, color, cast = true, receive = true } = {}) {
    const mm = m || matrix(p, q || (r ? euler(...r) : undefined), s);
    const key = `${mat.uuid}${cast ? 1 : 0}${receive ? 1 : 0}`;
    let g = this.groups.get(key);
    if (!g) this.groups.set(key, (g = { mat, cast, receive, parts: [] }));
    g.parts.push({ geo, matrix: mm, color });
  }

  build(scene, order = 0) {
    for (const g of this.groups.values()) {
      const m = new THREE.Mesh(merge(g.parts), g.mat);
      m.castShadow = g.cast;
      m.receiveShadow = g.receive;
      m.renderOrder = order;
      scene.add(m);
    }
    this.groups.clear();
  }
}

/** Instances collected from anywhere, drawn once, nearest first so hidden ones are rejected early. */
export class Swarm {
  constructor(geo, mat, { cast = false, receive = true } = {}) {
    this.geo = geo; this.mat = mat; this.cast = cast; this.receive = receive; this.list = [];
  }

  add(p, q, s, c) { this.list.push({ p, q, s, c }); }

  build(scene) {
    if (!this.list.length) return null;
    this.list.sort((a, b) => (b.p.z - b.p.x * 0.15) - (a.p.z - a.p.x * 0.15));
    return instanced(scene, this.geo, this.mat, this.list, { cast: this.cast, receive: this.receive });
  }
}

// ---- geometry -----------------------------------------------------------------------------
function grid(rows, cols, at) {
  const pos = [], uv = [], idx = [], color = [];
  let hasColor = false;
  for (let i = 0; i <= rows; i++) {
    for (let j = 0; j <= cols; j++) {
      const s = at(i / rows, j / cols);
      pos.push(s.x, s.y, s.z);
      uv.push(s.u, s.v);
      if (s.c) { hasColor = true; color.push(s.c[0], s.c[1], s.c[2]); }
    }
  }
  const w = cols + 1;
  for (let i = 0; i < rows; i++) {
    for (let j = 0; j < cols; j++) {
      const a = i * w + j, b = a + w;
      idx.push(a, b, a + 1, b, b + 1, a + 1);
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  if (hasColor) g.setAttribute('color', new THREE.Float32BufferAttribute(color, 3));
  g.setIndex(idx);
  g.computeVertexNormals();
  return g;
}
export { grid };

/**
 * A leaf or petal growing along +z from the origin, upper face +y.
 * `shape(u)` is the half-width profile (0..1) from base to tip. `cell` places it in a texture atlas
 * [x, y, w, h]; texture x runs across the blade and texture y from base to tip.
 */
export function blade({
  len = 1, wid = 0.5, shape = (u) => Math.sin(Math.PI * u), segU = 12, segV = 6, fold = 0, cup = 0, arch = 0, droop = 0,
  ruffle = 0, ruffles = 7, cordate = 0, sweep = 0, curlSide = 0, phase = 0, cell = [0, 0, 1, 1], lobes = null,
}) {
  return grid(segU, segV, (u, vv) => {
    const v = vv * 2 - 1;
    let half = (shape(u) * wid) / 2;
    if (lobes) half *= lobes(u, v);
    let x = v * half;
    const z = u * len - cordate * len * Math.pow(Math.abs(v), 1.4) * Math.pow(1 - u, 3) + sweep * Math.abs(v) * half;
    let y = fold * Math.abs(x) + (cup * v * v * half) + len * (arch * Math.sin(u * Math.PI * 0.85) - droop * u * u)
      + ruffle * half * v * v * Math.sin(u * ruffles * Math.PI + (v > 0 ? phase : phase + 1.9));
    if (curlSide) {
      // roll the two margins up toward each other
      const a = v * (typeof curlSide === 'function' ? curlSide(u) : curlSide);
      if (Math.abs(a) > 1e-3) { const R = x / a; x = Math.sin(a) * R; y += (1 - Math.cos(a)) * R; }
    }
    const tx = Math.max(0.004, Math.min(0.996, 0.5 + (v * Math.min(1, half / (wid / 2 + 1e-6)) * 0.5)));
    return { x, y, z, u: cell[0] + tx * cell[2], v: cell[1] + Math.max(0.004, Math.min(0.996, u)) * cell[3] };
  });
}

/** Tube with texture coordinates that run around once (x) and along in world units (y). */
export function pipe(points, radius, segs = 40, radial = 8, { vScale = 1, uScale = 1, closed = false, cap = false } = {}) {
  const curve = points instanceof THREE.Curve ? points : new THREE.CatmullRomCurve3(points, closed);
  const frames = curve.computeFrenetFrames(segs, closed);
  const len = curve.getLength();
  const rf = typeof radius === 'function' ? radius : () => radius;
  // hair-thin runs are a pixel or two wide: they need far fewer sides than they ask for
  const thick = Math.max(rf(0), rf(0.25), rf(0.5), rf(0.75), rf(1));
  if (thick < 0.025) radial = Math.min(radial, thick < 0.012 ? 3 : 4);
  const pos = [], nor = [], uv = [], idx = [];
  const P = new THREE.Vector3(), N = new THREE.Vector3();
  for (let i = 0; i <= segs; i++) {
    const u = i / segs;
    curve.getPointAt(u, P);
    const r = rf(u);
    for (let j = 0; j <= radial; j++) {
      const a = (j / radial) * PI2;
      N.set(0, 0, 0).addScaledVector(frames.normals[i], Math.cos(a)).addScaledVector(frames.binormals[i], Math.sin(a));
      pos.push(P.x + N.x * r, P.y + N.y * r, P.z + N.z * r);
      nor.push(N.x, N.y, N.z);
      uv.push((j / radial) * uScale, u * len * vScale);
    }
  }
  const w = radial + 1;
  for (let i = 0; i < segs; i++) {
    for (let j = 0; j < radial; j++) {
      const a = i * w + j, b = a + w;
      idx.push(a, b, a + 1, b, b + 1, a + 1);
    }
  }
  if (cap) {
    for (const [i, flip] of [[0, true], [segs, false]]) {
      curve.getPointAt(i / segs, P);
      const T = curve.getTangentAt(i / segs).multiplyScalar(flip ? -1 : 1);
      const c = pos.length / 3;
      pos.push(P.x, P.y, P.z); nor.push(T.x, T.y, T.z); uv.push(0, 0);
      for (let j = 0; j < radial; j++) {
        const a = i * w + j;
        if (flip) idx.push(c, a, a + 1); else idx.push(c, a + 1, a);
      }
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(idx);
  return g;
}

/** Paint every vertex of a geometry from a function of its position and uv. */
export function paint(geo, fn) {
  const p = geo.attributes.position, uv = geo.attributes.uv;
  const c = new Float32Array(p.count * 3);
  const v = new THREE.Vector3();
  for (let i = 0; i < p.count; i++) {
    v.fromBufferAttribute(p, i);
    const out = fn(v, uv ? uv.getX(i) : 0, uv ? uv.getY(i) : 0, i);
    c[i * 3] = out.r; c[i * 3 + 1] = out.g; c[i * 3 + 2] = out.b;
  }
  geo.setAttribute('color', new THREE.BufferAttribute(c, 3));
  return geo;
}

/** Push vertices along their normals by `fn(position)`, then relight. */
export function bumpy(geo, fn) {
  const p = geo.attributes.position, n = geo.attributes.normal;
  const v = new THREE.Vector3();
  for (let i = 0; i < p.count; i++) {
    v.fromBufferAttribute(p, i);
    const d = fn(v, i);
    p.setXYZ(i, v.x + n.getX(i) * d, v.y + n.getY(i) * d, v.z + n.getZ(i) * d);
  }
  geo.computeVertexNormals();
  return geo;
}

/** Smooth 3D value noise on the CPU, for shaping geometry. */
export function noise3(x, y, z) {
  const h = (i, j, k) => { const s = Math.sin(i * 127.1 + j * 311.7 + k * 74.7) * 43758.5453; return s - Math.floor(s); };
  const i = Math.floor(x), j = Math.floor(y), k = Math.floor(z);
  const f = (t) => t * t * (3 - 2 * t);
  const a = f(x - i), b = f(y - j), c = f(z - k);
  return lerp(lerp(lerp(h(i, j, k), h(i + 1, j, k), a), lerp(h(i, j + 1, k), h(i + 1, j + 1, k), a), b),
    lerp(lerp(h(i, j, k + 1), h(i + 1, j, k + 1), a), lerp(h(i, j + 1, k + 1), h(i + 1, j + 1, k + 1), a), b), c);
}

/** Points of a spiral scroll lying in the plane spanned by `ex` and `ey`, ending at its eye. */
export function scroll(center, ex, ey, r, a0, turns = 1.35, n = 40) {
  const out = [];
  for (let i = 0; i <= n; i++) {
    const t = i / n, a = a0 + t * turns * PI2, k = r * Math.pow(1 - t * 0.78, 1.1);
    out.push(center.clone().addScaledVector(ex, Math.cos(a) * k).addScaledVector(ey, Math.sin(a) * k));
  }
  return out;
}

// ---- shaders ------------------------------------------------------------------------------
const PHASE = `float ghPh = uTime/${DUR.toFixed(1)}*6.2831853;`;

/**
 * Teaches a standard material what living things do: moonlight bleeding through from behind,
 * a slow sway toward the tip (periodic over the loop), and glow that follows the vertex colour.
 */
export function living(mat, { key, trans = 0, sway = 0, glowColor = false, vein = null }) {
  mat.onBeforeCompile = (sh) => {
    sh.uniforms.uTime = clock;
    if (sway) {
      sh.vertexShader = sh.vertexShader
        .replace('#include <common>', '#include <common>\nuniform float uTime;')
        .replace('#include <begin_vertex>', `#include <begin_vertex>
        { ${PHASE}
          vec3 at = vec3(0.0);
          #ifdef USE_INSTANCING
          at = instanceMatrix[3].xyz;
          #endif
          float k = clamp(position.z, 0.0, 1.0); k *= k * ${sway.toFixed(4)};
          transformed.y += sin(ghPh*9.0 + dot(at, vec3(0.7,1.3,0.9)))*k;
          transformed.x += sin(ghPh*7.0 + dot(at, vec3(1.1,0.3,0.5)))*k*0.7; }`);
    }
    let extra = '';
    if (glowColor) extra += '\n#if defined( USE_COLOR ) || defined( USE_INSTANCING_COLOR )\ntotalEmissiveRadiance *= vColor.rgb;\n#endif';
    if (trans) {
      extra += `
      #if NUM_DIR_LIGHTS > 0
      totalEmissiveRadiance += diffuseColor.rgb * directionalLights[0].color * (saturate(dot(-normal, directionalLights[0].direction))*0.75 + 0.06) * ${trans.toFixed(3)};
      #endif`;
    }
    if (extra) sh.fragmentShader = sh.fragmentShader.replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>${extra}`);
    if (vein) {
      sh.fragmentShader = sh.fragmentShader
        .replace('#include <common>', '#include <common>\nuniform float uTime;')
        .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
        { ${PHASE}
          #ifdef USE_MAP
          vec2 q = vMapUv;
          #else
          vec2 q = vec2(0.0);
          #endif
          float line = pow(max(0.0, cos((q.x + 0.09*sin(q.y*5.3) + 0.05*sin(q.y*13.0))*6.2831853*${vein.lines.toFixed(1)})), 90.0);
          float pulse = pow(0.5 + 0.5*sin(q.y*${vein.wave.toFixed(2)} - ghPh*14.0), 6.0);
          totalEmissiveRadiance += vec3(${vein.color.toArray().map((x) => x.toFixed(4)).join(',')}) * line * (0.18 + 1.6*pulse); }`);
    }
  };
  mat.customProgramCacheKey = () => key;
  return mat;
}

/** Clear glass: faint face-on, bright at grazing angles, with reflections that stay bright. */
export function glass({ color = '#cfeeff', opacity = 0.12, rim = 0.5, glow = '#000000', env = 2.2, rough = 0.05, flat = false, vertexColors = false, key = 'gh-glass', iridescence = 0, side = THREE.DoubleSide } = {}) {
  const opts = {
    color: new THREE.Color(color), roughness: rough, metalness: 0, transparent: true, opacity, depthWrite: false, side,
    envMapIntensity: env, emissive: new THREE.Color(glow), flatShading: flat, vertexColors, fog: false,
    blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor,
    blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor,
  };
  const mat = iridescence ? new THREE.MeshPhysicalMaterial({ ...opts, iridescence, iridescenceIOR: 1.4 }) : new THREE.MeshStandardMaterial(opts);
  mat.onBeforeCompile = (sh) => {
    sh.uniforms.uRim = { value: rim };
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform float uRim;')
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>${vertexColors ? '\ntotalEmissiveRadiance *= vColor.rgb;' : ''}`)
      .replace('#include <opaque_fragment>', `
      { float fr = pow(1.0 - saturate(abs(dot(normal, normalize(vViewPosition)))), 2.4);
        float al = clamp(diffuseColor.a + fr*uRim, 0.0, 0.95);
        vec3 spec = outgoingLight - totalDiffuse - totalEmissiveRadiance;
        gl_FragColor = vec4(totalDiffuse*al + spec + totalEmissiveRadiance*(0.35 + fr*1.8), al); }`);
  };
  // the rim is a uniform, so clear glass of every strength shares one program
  mat.customProgramCacheKey = () => `${key}-${vertexColors}`;
  return mat;
}
