// Seeded randomness, procedural materials and geometry shared by every reality.
import * as THREE from 'three';
import { SCREEN, screenZ } from './layout.js';

export const PI2 = Math.PI * 2;
export const DUR = 45;
// One clock for every shader. All motion uses whole cycles per DUR so t=45 equals t=0.
export const clock = { value: 0 };
export const resolution = { value: new THREE.Vector2(1920, 1080) };

export function rng(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export const V = (x, y, z) => new THREE.Vector3(x, y, z);
export const col = (hex, k = 1) => new THREE.Color(hex).multiplyScalar(k);

export const NOISE = /* glsl */ `
float h31(vec3 p){ p = fract(p*0.3183099 + vec3(0.11,0.23,0.37)); p *= 17.0; return fract(p.x*p.y*p.z*(p.x+p.y+p.z)); }
float vnoise(vec3 x){ vec3 i=floor(x), f=fract(x); f=f*f*(3.0-2.0*f);
  return mix(mix(mix(h31(i),h31(i+vec3(1,0,0)),f.x), mix(h31(i+vec3(0,1,0)),h31(i+vec3(1,1,0)),f.x),f.y),
             mix(mix(h31(i+vec3(0,0,1)),h31(i+vec3(1,0,1)),f.x), mix(h31(i+vec3(0,1,1)),h31(i+vec3(1,1,1)),f.x),f.y),f.z); }
float fbm(vec3 p){ float a=0.5, s=0.0; for(int i=0;i<5;i++){ s+=a*vnoise(p); p=p*2.03+vec3(11.7,3.1,5.9); a*=0.5; } return s; }
// fades detail that is smaller than a pixel so far views do not shimmer
float aa(float v){ return 1.0 - smoothstep(0.35, 1.1, fwidth(v)); }
`;

/** MeshStandard/Physical with a GLSL body that may set diffuseColor, pRough, pMetal, pHeight, pEmit. */
export function procMaterial(opts, snip) {
  const mat = snip.physical ? new THREE.MeshPhysicalMaterial(opts) : new THREE.MeshStandardMaterial(opts);
  mat.onBeforeCompile = (sh) => {
    sh.uniforms.uTime = clock;
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vW;')
      .replace('#include <fog_vertex>', `#include <fog_vertex>
      { vec4 wp = vec4(transformed, 1.0);
      #ifdef USE_INSTANCING
        wp = instanceMatrix * wp;
      #endif
        vW = (modelMatrix * wp).xyz; }`);
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vW;\nuniform float uTime;\n' + NOISE + (snip.pars || ''))
      .replace('#include <color_fragment>', '#include <color_fragment>\nfloat pRough = roughness; float pMetal = metalness; float pHeight = 0.0; vec3 pEmit = vec3(0.0);\n{' + snip.body + '}')
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = clamp(pRough, 0.04, 1.0);')
      .replace('#include <metalnessmap_fragment>', 'float metalnessFactor = clamp(pMetal, 0.0, 1.0);')
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
      { vec3 sp = -vViewPosition; vec3 sx = dFdx(sp), sy = dFdy(sp);
        vec3 r1 = cross(sy, normal), r2 = cross(normal, sx); float det = dot(sx, r1);
        vec3 grad = sign(det) * (dFdx(pHeight) * r1 + dFdy(pHeight) * r2);
        normal = normalize(abs(det) * normal - grad + normal * 1e-9); }`)
      .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance += pEmit;');
  };
  mat.customProgramCacheKey = () => snip.key;
  return mat;
}

export function mesh(parent, geo, mat, { p, r, s, cast = true, receive = true } = {}) {
  const m = new THREE.Mesh(geo, mat);
  if (p) m.position.set(...(Array.isArray(p) ? p : p.toArray()));
  if (r) m.rotation.set(...r);
  if (s !== undefined) Array.isArray(s) ? m.scale.set(...s) : m.scale.setScalar(s);
  m.castShadow = cast;
  m.receiveShadow = receive;
  parent.add(m);
  return m;
}

/** Box with rounded edges. midX subdivides the long span so it can be bent. */
export function roundedBox(w, h, d, r = 0.05, n = 3, midX = 1) {
  const half = [w / 2, h / 2, d / 2];
  r = Math.min(r, half[0], half[1], half[2]);
  const inner = half.map((v) => v - r);
  const coords = (a) => {
    const out = [];
    const I = inner[a];
    const mids = a === 0 ? midX : 1;
    for (let i = n; i >= 1; i--) out.push(-(I + r * Math.tan((i / n) * (Math.PI / 4))));
    for (let i = 0; i <= mids; i++) out.push(-I + (2 * I * i) / mids);
    for (let i = 1; i <= n; i++) out.push(I + r * Math.tan((i / n) * (Math.PI / 4)));
    return out;
  };
  const C = [coords(0), coords(1), coords(2)];
  const pos = [], nor = [], uv = [], idx = [];
  const p = [0, 0, 0], q = [0, 0, 0];
  for (let a = 0; a < 3; a++) {
    const u = (a + 1) % 3, v = (a + 2) % 3;
    for (const s of [1, -1]) {
      const base = pos.length / 3;
      const nu = C[u].length, nv = C[v].length;
      for (let j = 0; j < nv; j++) {
        for (let i = 0; i < nu; i++) {
          p[a] = s * half[a]; p[u] = C[u][i]; p[v] = C[v][j];
          let len = 0;
          for (let k = 0; k < 3; k++) { q[k] = Math.max(-inner[k], Math.min(inner[k], p[k])); len += (p[k] - q[k]) ** 2; }
          len = Math.sqrt(len) || 1;
          const nx = (p[0] - q[0]) / len, ny = (p[1] - q[1]) / len, nz = (p[2] - q[2]) / len;
          pos.push(q[0] + nx * r, q[1] + ny * r, q[2] + nz * r);
          nor.push(nx, ny, nz);
          uv.push(i / (nu - 1), j / (nv - 1));
        }
      }
      for (let j = 0; j < nv - 1; j++) {
        for (let i = 0; i < nu - 1; i++) {
          const A = base + j * nu + i, B = A + 1, D = A + nu, E = D + 1;
          if (s > 0) idx.push(A, B, E, A, E, D);
          else idx.push(A, E, B, A, D, E);
        }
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

/** Bends a geometry (already translated into monitor space) along the screen curve. */
export function bend(geo) {
  const p = geo.attributes.position;
  for (let i = 0; i < p.count; i++) p.setZ(i, p.getZ(i) + screenZ(p.getX(i)));
  p.needsUpdate = true;
  geo.computeVertexNormals();
  return geo;
}

/** A frame that follows the curved screen: bar thickness t, depth d, centred z. */
export function curvedFrame(parent, mat, { t = 0.18, d = 0.3, z = 0, grow = 0, r = 0.06 } = {}) {
  const { w, h, cy } = SCREEN;
  const W = w + 2 * (t + grow), H = h + 2 * (t + grow);
  for (const side of [1, -1]) {
    const g = roundedBox(W, t, d, r, 3, 40);
    g.translate(0, cy + side * (h / 2 + grow + t / 2), z);
    mesh(parent, bend(g), mat);
    const g2 = roundedBox(t, H - 2 * t + 0.02, d, r, 3, 1);
    g2.translate(side * (w / 2 + grow + t / 2), cy, z);
    mesh(parent, bend(g2), mat);
  }
}

export function screenGeometry() {
  const g = new THREE.PlaneGeometry(SCREEN.w + 0.04, SCREEN.h + 0.04, 64, 2);
  g.translate(0, SCREEN.cy, 0);
  return bend(g);
}

/** Tube with a radius that changes along the curve. */
export function tube(points, radius, segs = 64, radial = 8) {
  const curve = points instanceof THREE.Curve ? points : new THREE.CatmullRomCurve3(points);
  const frames = curve.computeFrenetFrames(segs, false);
  const rf = typeof radius === 'function' ? radius : () => radius;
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
      uv.push(u, j / radial);
    }
  }
  for (let i = 0; i < segs; i++) {
    for (let j = 0; j < radial; j++) {
      const a = i * (radial + 1) + j, b = a + radial + 1;
      idx.push(a, b, a + 1, b, b + 1, a + 1);
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(idx);
  return g;
}

/** A cupped leaf or petal growing along +z from the origin. */
export function leafGeo(len = 1, wid = 0.4, curl = 0.18, seg = 10) {
  const pos = [], uv = [], idx = [];
  for (let i = 0; i <= seg; i++) {
    const u = i / seg;
    const half = (wid / 2) * Math.sin(Math.PI * Math.pow(u, 0.75)) * (1 - 0.15 * u) + 0.004;
    for (let j = -2; j <= 2; j++) {
      const v = j / 2;
      pos.push(v * half, curl * len * (v * v * 0.35 + Math.sin(u * Math.PI * 0.8) * 0.5 - u * u * 0.4), u * len);
      uv.push(u, (v + 1) / 2);
    }
  }
  for (let i = 0; i < seg; i++) {
    for (let j = 0; j < 4; j++) {
      const a = i * 5 + j, b = a + 5;
      idx.push(a, b, a + 1, b, b + 1, a + 1);
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(idx);
  g.computeVertexNormals();
  return g;
}

export function instanced(parent, geo, mat, list, { cast = false, receive = true } = {}) {
  const m = new THREE.InstancedMesh(geo, mat, list.length);
  const o = new THREE.Object3D();
  list.forEach((it, i) => {
    o.position.copy(it.p);
    o.rotation.set(0, 0, 0);
    if (it.q) o.quaternion.copy(it.q);
    else if (it.r) o.rotation.set(...it.r);
    if (Array.isArray(it.s)) o.scale.set(...it.s);
    else o.scale.setScalar(it.s ?? 1);
    o.updateMatrix();
    m.setMatrixAt(i, o.matrix);
    if (it.c) m.setColorAt(i, it.c);
  });
  m.castShadow = cast;
  m.receiveShadow = receive;
  m.frustumCulled = false;
  parent.add(m);
  return m;
}

export function canvasTexture(w, h, draw) {
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  return t;
}

/** Blend that adds light without disturbing the alpha flag the portal writes. */
export function additive(mat) {
  mat.blending = THREE.CustomBlending;
  mat.blendSrc = THREE.SrcAlphaFactor;
  mat.blendDst = THREE.OneFactor;
  mat.blendSrcAlpha = THREE.ZeroFactor;
  mat.blendDstAlpha = THREE.OneFactor;
  mat.transparent = true;
  mat.depthWrite = false;
  return mat;
}

/** Full-view backdrop shaded by view direction, so it holds up from any distance. */
export function backdrop(scene, body, pars = '') {
  const mat = new THREE.ShaderMaterial({
    uniforms: { uTime: clock },
    depthWrite: false,
    depthTest: false,
    vertexShader: `varying vec3 vDir;
      void main(){ vec4 v = inverse(projectionMatrix) * vec4(position.xy, 0.5, 1.0);
        vDir = transpose(mat3(viewMatrix)) * (v.xyz / v.w);
        gl_Position = vec4(position.xy, 1.0, 1.0); }`,
    fragmentShader: `varying vec3 vDir; uniform float uTime; ${NOISE} ${pars}
      void main(){ vec3 d = normalize(vDir); vec3 c = vec3(0.0); ${body} gl_FragColor = vec4(c, 1.0); }`,
  });
  const m = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), mat);
  m.frustumCulled = false;
  m.renderOrder = -1000;
  scene.add(m);
  return m;
}

/** A small studio built from glowing panels, baked into a reflection map. */
export function makeEnv(renderer, ground, panels) {
  const s = new THREE.Scene();
  s.background = col(ground);
  for (const [dir, size, color, k] of panels) {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(size[0], size[1]), new THREE.MeshBasicMaterial({ color: col(color, k), side: THREE.DoubleSide }));
    m.position.copy(V(...dir).normalize().multiplyScalar(20));
    m.lookAt(0, 0, 0);
    s.add(m);
  }
  const pm = new THREE.PMREMGenerator(renderer);
  const tex = pm.fromScene(s, 0.03).texture;
  pm.dispose();
  return tex;
}

export function shadowLight(light, size = 2048, extent = 14) {
  light.castShadow = true;
  light.shadow.mapSize.set(size, size);
  light.shadow.bias = -0.0004;
  light.shadow.normalBias = 0.025;
  light.shadow.radius = 4;
  // Sets are static, so each shadow map is drawn once.
  light.shadow.autoUpdate = false;
  light.shadow.needsUpdate = true;
  if (light.isDirectionalLight) {
    const c = light.shadow.camera;
    c.left = c.bottom = -extent; c.right = c.top = extent; c.near = 1; c.far = 80;
  } else {
    light.shadow.camera.near = 0.5;
    light.shadow.camera.far = 40;
  }
  return light;
}

/** Wisps that always turn to face the camera and loop every DUR seconds. */
export function steam(parent, { x, y, z, color = '#d8dfe8', k = 1, height = 2.6, width = 0.9, opacity = 0.3, count = 3, seed = 3 }) {
  const r = rng(seed);
  for (let i = 0; i < count; i++) {
    const geo = new THREE.PlaneGeometry(width, height, 8, 40);
    geo.translate(0, height / 2, 0);
    const mat = new THREE.ShaderMaterial({
      uniforms: { uTime: clock, uColor: { value: col(color, k) }, uSeed: { value: r() * 17 }, uOpacity: { value: opacity } },
      transparent: true, depthWrite: false, side: THREE.DoubleSide,
      blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor,
      blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor,
      vertexShader: `varying vec2 vUv; uniform float uTime, uSeed;
        void main(){ vUv = uv;
          vec3 base = (modelMatrix * vec4(0.0,0.0,0.0,1.0)).xyz;
          vec3 side = normalize(cross(vec3(0.0,1.0,0.0), cameraPosition - base));
          float ph = uTime / ${DUR.toFixed(1)} * 6.2831853;
          float sway = (sin(uv.y*7.0 - ph*14.0 + uSeed) * 0.22 + sin(uv.y*13.0 - ph*23.0 + uSeed*2.0)*0.09) * uv.y;
          vec3 w = base + side * (position.x * (0.45 + uv.y*1.1) + sway) + vec3(0.0, position.y, 0.0);
          gl_Position = projectionMatrix * viewMatrix * vec4(w, 1.0); }`,
      fragmentShader: `varying vec2 vUv; uniform float uTime, uSeed, uOpacity; uniform vec3 uColor;
        float h(vec2 p){ p.y = mod(p.y, 36.0); return fract(sin(dot(p, vec2(41.3, 289.1)) + uSeed) * 43758.5453); }
        float n(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.0-2.0*f);
          return mix(mix(h(i),h(i+vec2(1,0)),f.x), mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x), f.y); }
        void main(){
          // scrolls exactly 36 noise cells per loop
          vec2 p = vec2(vUv.x*3.0, vUv.y*4.5 - uTime*36.0/${DUR.toFixed(1)});
          p.x += n(p*vec2(1.0,1.0)+vec2(3.1,0.0))*1.1;
          float f = n(p)*0.65 + n(vec2(p.x*2.0, p.y*2.0))*0.35;
          float edge = smoothstep(0.0, 0.35, vUv.x) * smoothstep(1.0, 0.65, vUv.x);
          float rise = smoothstep(0.0, 0.1, vUv.y) * smoothstep(1.0, 0.35, vUv.y);
          gl_FragColor = vec4(uColor, smoothstep(0.42, 0.85, f) * edge * rise * uOpacity); }`,
    });
    const m = new THREE.Mesh(geo, mat);
    m.position.set(x + (r() - 0.5) * 0.35, y, z + (r() - 0.5) * 0.35);
    m.renderOrder = 5;
    m.frustumCulled = false;
    parent.add(m);
  }
}

/** Glowing motes on closed orbits: fireflies, spores, dust. */
export function motes(parent, { count, box, center, color, k = 2, size = 0.06, drift = 0.5, seed = 11, keepClear = true }) {
  const r = rng(seed);
  const base = new Float32Array(count * 3), prm = new Float32Array(count * 4);
  for (let i = 0; i < count; i++) {
    let x, y, z;
    do {
      x = center[0] + (r() - 0.5) * box[0];
      y = center[1] + (r() - 0.5) * box[1];
      z = center[2] + (r() - 0.5) * box[2];
      // leave the flight corridor into the screen empty
    } while (keepClear && Math.abs(x) < 4.6 && y > 1.2 && y < 7 && z > -0.5 && z < 9);
    base.set([x, y, z], i * 3);
    prm.set([r() * PI2, 2 + Math.floor(r() * 7), r(), 4 + Math.floor(r() * 20)], i * 4);
  }
  const g = new THREE.InstancedBufferGeometry();
  const q = new THREE.PlaneGeometry(1, 1);
  g.index = q.index;
  g.setAttribute('position', q.attributes.position);
  g.setAttribute('uv', q.attributes.uv);
  g.setAttribute('iBase', new THREE.InstancedBufferAttribute(base, 3));
  g.setAttribute('iPrm', new THREE.InstancedBufferAttribute(prm, 4));
  g.instanceCount = count;
  const mat = additive(new THREE.ShaderMaterial({
    uniforms: { uTime: clock, uColor: { value: col(color, k) }, uSize: { value: size }, uDrift: { value: drift } },
    vertexShader: `attribute vec3 iBase; attribute vec4 iPrm; varying vec2 vUv; varying float vB; uniform float uTime, uSize, uDrift;
      void main(){ vUv = uv; float ph = uTime / ${DUR.toFixed(1)} * 6.2831853;
        vec3 p = iBase + uDrift * vec3(sin(ph*iPrm.y + iPrm.x), 0.6*sin(ph*(iPrm.y+1.0) + iPrm.x*2.0), cos(ph*iPrm.y + iPrm.x*1.7));
        vB = 0.55 + 0.45*sin(ph*iPrm.w + iPrm.x*3.0);
        vec4 mv = viewMatrix * modelMatrix * vec4(p, 1.0);
        mv.xy += position.xy * uSize * (0.5 + iPrm.z);
        gl_Position = projectionMatrix * mv; }`,
    fragmentShader: `varying vec2 vUv; varying float vB; uniform vec3 uColor;
      void main(){ float d = length(vUv - 0.5)*2.0; float a = pow(max(0.0, 1.0-d), 2.2);
        gl_FragColor = vec4(uColor * (1.0 + 3.0*pow(max(0.0,1.0-d*2.5),2.0)), a*vB); }`,
  }));
  const m = new THREE.Mesh(g, mat);
  m.frustumCulled = false;
  m.renderOrder = 6;
  parent.add(m);
  return m;
}

/** Coffee, nectar or liquid light in a cup. */
export function liquid(parent, { x, y, z, r, a = '#24100a', b = '#a8683a', glow = 0 }) {
  const mat = procMaterial({ color: col(a), roughness: 0.12, metalness: 0 }, {
    key: 'liquid' + a + b,
    body: `
      vec2 q = vW.xz - vec2(${x.toFixed(3)}, ${z.toFixed(3)});
      float rad = length(q)/${r.toFixed(3)};
      float ang = atan(q.y, q.x) + rad*4.5 - uTime/45.0*6.2831853*4.0;
      float sw = fbm(vec3(cos(ang)*rad*2.6, sin(ang)*rad*2.6, 3.0));
      float crema = smoothstep(0.46, 0.68, sw) + smoothstep(0.82, 0.98, rad)*0.7;
      diffuseColor.rgb = mix(diffuseColor.rgb, vec3(${col(b).toArray().map((v) => v.toFixed(4))}), clamp(crema,0.0,1.0));
      pRough = mix(0.08, 0.45, clamp(crema,0.0,1.0));
      pEmit = diffuseColor.rgb * ${glow.toFixed(2)} * (0.4 + crema);`,
  });
  mesh(parent, new THREE.CircleGeometry(r, 64), mat, { p: [x, y, z], r: [-Math.PI / 2, 0, 0], cast: false });
}
