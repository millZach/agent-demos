// Grass and wildflowers that follow the camera. Every tuft belongs to a fixed cell of the world,
// so the meadow looks the same from any direction and in any frame order.
import * as THREE from 'three';
import { GLSL_NOISE } from '../../kit/noise.js';

const SIZE = 1024;

/** RGBA mask over the island: r = how much grass, g = flowers, b = blade height. */
export function paintMask(ctx) {
  const { layout, footprints, terrain, kit } = ctx;
  const half = layout.grid.half, scale = SIZE / (half * 2);
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = SIZE;
  const g = canvas.getContext('2d', { willReadFrequently: true });
  const tx = (x) => (x + half) * scale, tz = (z) => (z + half) * scale;
  g.fillStyle = '#000';
  g.fillRect(0, 0, SIZE, SIZE);
  g.fillStyle = '#fff';
  g.strokeStyle = '#fff';
  g.beginPath();
  layout.outline.forEach(([x, z], i) => (i ? g.lineTo(tx(x), tz(z)) : g.moveTo(tx(x), tz(z))));
  g.closePath();
  g.fill();
  g.fillStyle = g.strokeStyle = '#000';
  g.lineCap = 'round';
  g.lineJoin = 'round';
  const poly = (pts) => {
    g.beginPath();
    pts.forEach(([x, z], i) => (i ? g.lineTo(tx(x), tz(z)) : g.moveTo(tx(x), tz(z))));
    g.closePath();
    g.fill();
  };
  for (const kind of ['road', 'water', 'lot', 'building', 'plaza', 'paddy', 'field', 'landmark', 'prop']) {
    for (const e of footprints.list(kind)) {
      const s = e.shape;
      if (s.polygon) poly(s.polygon);
      else if (s.pts) {
        g.lineWidth = ((s.width || 1) + 0.2) * scale;
        g.beginPath();
        g.moveTo(tx(s.pts[0][0]), tz(s.pts[0][1]));
        g.lineTo(tx(s.pts[1][0]), tz(s.pts[1][1]));
        g.stroke();
      } else if (s.r !== undefined) {
        g.beginPath();
        g.arc(tx(s.x), tz(s.z), (s.r + 0.1) * scale, 0, 7);
        g.fill();
      } else {
        g.save();
        g.translate(tx(s.x), tz(s.z));
        g.rotate(-(s.yaw || 0));
        g.fillRect((-s.w / 2 - 0.15) * scale, (-s.d / 2 - 0.15) * scale, (s.w + 0.3) * scale, (s.d + 0.3) * scale);
        g.restore();
      }
    }
  }
  const base = g.getImageData(0, 0, SIZE, SIZE).data;
  const out = new Uint8Array(SIZE * SIZE * 4);
  const c1 = terrain?.controls?.[0]?.image, c2 = terrain?.controls?.[1]?.image;
  const k = c1 ? c1.width / SIZE : 0;
  const { noise2 } = kit.noise;
  const lawns = layout.HANAMI_LAWNS;
  for (let j = 0; j < SIZE; j++) {
    const z = (j + 0.5) / scale - half;
    for (let i = 0; i < SIZE; i++) {
      const o = (j * SIZE + i) * 4;
      let d = base[o] / 255;
      if (d > 0.01 && c1) {
        const s = (Math.floor((j + 0.5) * k) * c1.width + Math.floor((i + 0.5) * k)) * 4;
        const paving = c1.data[s] / 255, earth = c1.data[s + 1] / 255, gravel = c1.data[s + 2] / 255, soil = c1.data[s + 3] / 255, sand = c2.data[s] / 255;
        d *= Math.max(0, 1 - Math.max(paving * 1.6, earth * 0.93, gravel * 2.6, soil * 1.4, sand * 0.85));
      }
      if (d <= 0.01) continue;
      const x = (i + 0.5) / scale - half;
      const slope = layout.slopeAt(x, z);
      d *= 1 - Math.min(1, Math.max(0, (slope - 0.2) / 0.2));
      const rim = layout.rimDistance(x, z);
      if (rim < 1.2) d = 0;
      let tall = 0.62 + noise2(x / 13, z / 13) * 0.42 + noise2(x / 4.1 + 5, z / 4.1) * 0.22;
      if (rim < 7) tall += 0.3;
      let flowers = Math.max(0, noise2(x / 19 + 8, z / 19 - 3) - 0.08) * 1.7;
      for (const l of lawns) if ((x - l.x) ** 2 + (z - l.z) ** 2 < l.r * l.r) { tall *= 0.55; flowers *= 0.4; }
      if (z > -115 && z < 215 && x > 9) { tall *= 0.6; flowers *= 0.35; } // trodden ground in the city
      out[o] = d * 255;
      out[o + 1] = Math.min(1, flowers) * 255;
      out[o + 2] = Math.min(1, Math.max(0.1, tall / 1.5)) * 255;
      out[o + 3] = 255;
    }
  }
  const tex = new THREE.DataTexture(out, SIZE, SIZE, THREE.RGBAFormat, THREE.UnsignedByteType);
  tex.magFilter = tex.minFilter = THREE.LinearFilter;
  tex.needsUpdate = true;
  return tex;
}

export function heightTexture(layout) {
  const { n, heights } = layout.grid;
  const tex = new THREE.DataTexture(new Float32Array(heights), n, n, THREE.RedFormat, THREE.FloatType);
  tex.magFilter = tex.minFilter = THREE.NearestFilter;
  tex.needsUpdate = true;
  return tex;
}

/** Ground height in the shader, matching the terrain triangles exactly. */
export const GROUND_GLSL = /* glsl */ `
uniform highp sampler2D uHeight;
float groundAt(vec2 p){
  vec2 f = clamp((p + 330.0) / 1.25, vec2(0.0), vec2(527.999));
  ivec2 i = ivec2(floor(f)); vec2 t = fract(f);
  float a = texelFetch(uHeight, i, 0).r, b = texelFetch(uHeight, i + ivec2(1,0), 0).r;
  float c = texelFetch(uHeight, i + ivec2(1,1), 0).r, d = texelFetch(uHeight, i + ivec2(0,1), 0).r;
  return t.x > t.y ? a + (b - a) * t.x + (c - b) * t.y : a + (c - d) * t.x + (d - a) * t.y;
}`;

/** One tuft: curved blades, plus two flower heads that only some cells keep. */
function tuftGeometry({ blades, height, width, spread, flowers, segments }) {
  const pos = [], nor = [], col = [], tip = [], part = [], idx = [];
  let seed = 7;
  const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
  const vert = (x, y, z, nx, nz, c, k, p = 0) => { pos.push(x, y, z); nor.push(nx, 1, nz); col.push(...c); tip.push(k); part.push(p); return pos.length / 3 - 1; };
  for (let b = 0; b < blades; b++) {
    const a = b * 2.39996 + rnd(), d = Math.sqrt((b + 0.3) / blades) * spread;
    const x = Math.cos(a) * d, z = Math.sin(a) * d;
    const h = height * (0.55 + rnd() * 0.6), lean = 0.25 + rnd() * 0.55, la = a + (rnd() - 0.5) * 2.2;
    const lx = Math.cos(la), lz = Math.sin(la), w = width * (0.7 + rnd() * 0.6);
    let prev = null;
    for (let s = 0; s <= segments; s++) {
      const k = s / segments;
      const cx = x + lx * h * lean * k * k, cy = h * (k - lean * 0.28 * k * k * k), cz = z + lz * h * lean * k * k;
      const c = [0.13 + 0.2 * k * k, 0.26 + 0.28 * k * k + 0.03 * k, 0.045 + 0.028 * k];
      if (s === segments) {
        const t = vert(cx, cy, cz, lx * 0.4, lz * 0.4, c, k);
        idx.push(prev[0], prev[1], t);
      } else {
        const half = w * (1 - k * 0.72);
        const pair = [vert(cx + lz * half, cy, cz - lx * half, lx * 0.4, lz * 0.4, c, k), vert(cx - lz * half, cy, cz + lx * half, lx * 0.4, lz * 0.4, c, k)];
        if (prev) idx.push(prev[0], prev[1], pair[1], prev[0], pair[1], pair[0]);
        prev = pair;
      }
    }
  }
  for (let f = 0; f < flowers; f++) {
    const fx = (rnd() - 0.5) * spread * 2, fz = (rnd() - 0.5) * spread * 2, fy = height * (0.6 + rnd() * 0.45), r = 0.03 + rnd() * 0.014;
    const c = vert(fx, fy + r * 0.35, fz, 0, 0, [0.7, 0.55, 0.08], 0.8, 2);
    const ring = [];
    for (let k = 0; k < 10; k++) {
      const a = (k / 10) * 6.283, rr = k % 2 ? r * 0.55 : r;
      ring.push(vert(fx + Math.cos(a) * rr, fy, fz + Math.sin(a) * rr, 0, 0, [1, 1, 1], 0.8, 1));
    }
    for (let k = 0; k < 10; k++) idx.push(c, ring[(k + 1) % 10], ring[k]);
    // stalk
    const s0 = vert(fx - 0.005, 0, fz, 0, 0, [0.05, 0.1, 0.02], 0), s1 = vert(fx + 0.005, 0, fz, 0, 0, [0.05, 0.1, 0.02], 0), s2 = vert(fx, fy, fz, 0, 0, [0.12, 0.2, 0.04], 0.8);
    idx.push(s0, s1, s2);
  }
  return { pos, nor, col, tip, part, idx };
}

export function createGrass(ctx, { mask, height }) {
  const { kit, root, uniforms, layout, quality } = ctx;
  const density = quality === 'ultra' ? 0.88 : quality === 'medium' ? 1.3 : 1;
  const layers = [
    { name: 'grass-near', radius: 30, spacing: 0.5 * density, fade: [-2, -1], tuft: { blades: 10, height: 0.25, width: 0.0165, spread: 0.23, flowers: 2, segments: 2 }, maxUp: 60 },
    { name: 'grass-mid', radius: 104, spacing: 1.3 * density, fade: [20, 30], tuft: { blades: 6, height: 0.42, width: 0.055, spread: 0.55, flowers: 2, segments: 1 }, maxUp: 130 },
  ];
  const meshes = layers.map((L) => {
    const side = Math.ceil((L.radius * 1.6) / L.spacing);
    const t = tuftGeometry(L.tuft);
    const g = new THREE.InstancedBufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(t.pos, 3));
    g.setAttribute('normal', new THREE.Float32BufferAttribute(t.nor, 3));
    g.setAttribute('color', new THREE.Float32BufferAttribute(t.col, 3));
    g.setAttribute('aTip', new THREE.Float32BufferAttribute(t.tip, 1));
    g.setAttribute('aPart', new THREE.Float32BufferAttribute(t.part, 1));
    g.setIndex(t.idx);
    g.instanceCount = side * side;
    const own = {
      uCentre: { value: new THREE.Vector2() }, uEye: { value: new THREE.Vector3() }, uSpacing: { value: L.spacing }, uRadius: { value: L.radius },
      uFade: { value: new THREE.Vector2(...L.fade) }, uSide: { value: side }, uMask: { value: mask }, uHeight: { value: height },
    };
    const m = new THREE.MeshLambertMaterial({ vertexColors: true, side: THREE.DoubleSide });
    m.name = L.name;
    kit.translucent(m, 0.7);
    m.onBeforeCompile = (shader) => {
      Object.assign(shader.uniforms, own, kit.wind.uniforms);
      shader.vertexShader = shader.vertexShader
        .replace('#include <common>', /* glsl */ `#include <common>
attribute float aTip, aPart;
uniform vec2 uCentre, uFade; uniform vec3 uEye; uniform float uSpacing, uRadius; uniform int uSide; uniform sampler2D uMask;
${GLSL_NOISE}
${GROUND_GLSL}
${kit.wind.glsl}
vec3 gPos; vec3 gNrm; vec3 gTint;
void grassVertex(){
  vec2 cell = floor(uCentre / uSpacing) + vec2(float(gl_InstanceID % uSide), float(gl_InstanceID / uSide)) - float(uSide / 2);
  float h1 = kitHash(cell), h2 = kitHash(cell + 71.0), h3 = kitHash(cell + 193.0), h4 = kitHash(cell + 411.0), h5 = kitHash(cell + 977.0);
  vec2 wp = (cell + vec2(h1, h2)) * uSpacing;
  vec4 mk = texture2D(uMask, (wp + 330.0) / 660.0);
  float dist = length(wp - uEye.xz);
  float fade = (1.0 - smoothstep(uRadius * 0.68, uRadius, dist)) * smoothstep(uFade.x, uFade.y, dist);
  float keep = step(h3 * 0.92 + 0.04, mk.r) * fade;
  float tall = mk.b * 1.5;
  float scale = keep * (0.65 + 0.7 * h4) * tall;
  float c = cos(h5 * 6.2832), s = sin(h5 * 6.2832);
  vec3 local = position;
  float big = kitNoise(wp / 23.0), patchy = kitNoise(wp / 6.5 + 31.0);
  float flowerCell = step(1.0 - mk.g * 0.85, kitHash(cell + 53.0)) * step(0.35, patchy);
  if (aPart > 0.5 && flowerCell < 0.5) local = vec3(0.0);
  local = vec3(local.x * c - local.z * s, local.y, local.x * s + local.z * c);
  local.xz *= keep > 0.0 ? (0.75 + 0.35 * h4) : 0.0;
  local.y *= scale;
  float ground = groundAt(wp);
  gPos = vec3(wp.x + local.x, ground + local.y - 0.015, wp.y + local.z);
  vec3 w = windOffset(vec3(wp.x, ground, wp.y));
  gPos += w * (aTip * aTip * 0.11 * scale);
  vec3 n = vec3(normal.x * c - normal.z * s, 1.0, normal.x * s + normal.z * c);
  gNrm = normalize(n);
  // golden and fresh patches, like the ground underneath
  gTint = mix(vec3(0.82, 0.95, 0.9), vec3(1.3, 1.12, 0.62), smoothstep(0.38, 0.8, big)) * (0.82 + 0.36 * patchy);
  if (aPart > 0.5 && aPart < 1.5) {
    float kind = kitHash(floor(wp / 7.0) + 5.0);
    vec3 petal = kind < 0.34 ? vec3(0.92, 0.9, 0.95) : kind < 0.6 ? vec3(0.98, 0.72, 0.04) : kind < 0.8 ? vec3(0.34, 0.16, 0.82) : vec3(0.95, 0.3, 0.62);
    gTint = petal;
  } else if (aPart > 1.5) gTint = vec3(1.0);
}`)
        .replace('#include <color_vertex>', '#include <color_vertex>\ngrassVertex();\nvColor.rgb *= gTint;')
        .replace('#include <beginnormal_vertex>', 'vec3 objectNormal = gNrm;')
        .replace('#include <begin_vertex>', 'vec3 transformed = gPos;');
      shader.fragmentShader = shader.fragmentShader
        .replace('#include <normal_fragment_begin>', 'float faceDirection = gl_FrontFacing ? 1.0 : -1.0;\nvec3 normal = normalize(vNormal);\nvec3 nonPerturbedNormal = normal;');
    };
    m.customProgramCacheKey = () => 'nature-grass';
    const mesh = new THREE.Mesh(g, m);
    mesh.name = L.name;
    mesh.frustumCulled = false;
    mesh.castShadow = false;
    mesh.receiveShadow = true;
    mesh.userData.farShadow = false;
    root.add(mesh);
    return { mesh, own, L };
  });

  const dir = new THREE.Vector3();
  return function update(camera) {
    camera.getWorldDirection(dir);
    const flat = Math.hypot(dir.x, dir.z);
    const up = camera.position.y - Math.max(0, layout.heightAt(camera.position.x, camera.position.z));
    for (const { mesh, own, L } of meshes) {
      mesh.visible = up < L.maxUp;
      const push = (L.radius * 0.52) / Math.max(flat, 1) * Math.min(1, flat * 1.3);
      own.uCentre.value.set(camera.position.x + dir.x * push, camera.position.z + dir.z * push);
      own.uEye.value.copy(camera.position);
    }
    void uniforms;
  };
}
