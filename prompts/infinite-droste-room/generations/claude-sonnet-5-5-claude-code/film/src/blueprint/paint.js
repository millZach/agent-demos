// The solid side of the drawing: ghosted cobalt volumes that hide the lines behind them, heavy
// silhouette outlines that follow the camera, soft contact shadows and the real brass and acrylic.
import * as THREE from 'three';
import { NOISE, clock, resolution } from '../common.js';
import { LAMP } from '../layout.js';
import { C, ink } from './palette.js';

const V3 = THREE.Vector3;

// ---- ghost fills -------------------------------------------------------------------------
const FILL_VERT = /* glsl */ `
  varying vec3 vN, vW;
  void main(){ vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz; vN = mat3(modelMatrix) * normal;
    gl_Position = projectionMatrix * viewMatrix * w; }`;

const FILL_FRAG = /* glsl */ `
  uniform vec3 uBase, uRim, uWarm, uGridColor; uniform float uGrid; uniform vec2 uRes;
  varying vec3 vN, vW;
  ${NOISE}
  float gridLine(vec2 p, float s){ vec2 q = p/s; vec2 w = max(fwidth(q)*max(uRes.y/1080.0, 1.0), vec2(1e-5));
    vec2 g = abs(fract(q - 0.5) - 0.5)/w;
    return (1.0 - min(min(g.x, g.y), 1.0)) * (1.0 - smoothstep(0.18, 0.45, max(w.x, w.y))); }
  void main(){
    vec3 N = normalize(vN); if (!gl_FrontFacing) N = -N;
    vec3 E = normalize(cameraPosition - vW);
    vec3 L1 = normalize(vec3(-0.45, 0.8, 0.5)), L2 = normalize(vec3(0.85, 0.12, 0.3));
    float key = max(dot(N, L1), 0.0), side = max(dot(N, L2), 0.0);
    float rim = pow(clamp(1.0 - abs(dot(N, E)), 0.0, 1.0), 3.0);
    vec3 c = uBase * (0.42 + 0.9*key + 0.5*side) + uRim * rim;
    c += uRim * 0.55 * pow(max(dot(reflect(-E, N), L1), 0.0), 26.0);
    // the lamp's pool of warm light
    vec2 q = (vW.xz - vec2(${LAMP.aim.x.toFixed(2)}, ${LAMP.aim.z.toFixed(2)})) * vec2(0.3, 0.44);
    c += uWarm * exp(-dot(q, q)) * max(N.y, 0.0) * step(-0.4, vW.y);
    // the tooth and blotching of real blueprint stock
    float blot = fbm(vW*1.7 + vec3(3.1));
    float tooth = vnoise(vW*55.0);
    float fine = 1.0 - smoothstep(0.35, 1.0, length(fwidth(vW))*55.0);
    c *= 0.72 + 0.56*blot + 0.3*(tooth - 0.5)*fine;
    if (uGrid > 0.0) {
      vec2 p = abs(N.y) > 0.6 ? vW.xz : abs(N.z) > 0.6 ? vW.xy : vW.zy;
      float g = gridLine(p, 0.1)*0.28 + gridLine(p, 0.5)*0.42 + gridLine(p, 1.0)*0.55;
      c += uGridColor * g * uGrid;
    }
    gl_FragColor = vec4(c, 1.0);
  }`;

export function fillMaterial({ base, rim = C.cobalt.clone().multiplyScalar(0.55), warm = C.amber.clone().multiplyScalar(0.07), grid = 0, gridColor = C.deep }) {
  const mat = new THREE.ShaderMaterial({
    uniforms: { uBase: { value: base }, uRim: { value: rim }, uWarm: { value: warm }, uGrid: { value: grid }, uGridColor: { value: gridColor }, uRes: resolution },
    vertexShader: FILL_VERT, fragmentShader: FILL_FRAG, side: THREE.DoubleSide,
    // pushed back so that lines lying on a face always win the depth test
    polygonOffset: true, polygonOffsetFactor: 3, polygonOffsetUnits: 4,
  });
  // the offset is counted in depth change per pixel, which halves at twice the resolution
  mat.onBeforeRender = () => { mat.polygonOffsetFactor = 3 * Math.max(1, resolution.value.y / 1080); };
  return mat;
}

// ---- silhouette outlines (inverted hull) ---------------------------------------------------
function outlineMaterial(color, px) {
  return new THREE.ShaderMaterial({
    side: THREE.BackSide,
    uniforms: { uColor: { value: color }, uPx: { value: px }, uRes: resolution },
    vertexShader: `uniform vec2 uRes; uniform float uPx;
      void main(){ vec4 mv = modelViewMatrix * vec4(position, 1.0); vec4 c = projectionMatrix * mv;
        vec2 d = (projectionMatrix * vec4(normalize(normalMatrix * normal), 0.0)).xy * uRes;
        d = length(d) > 1e-5 ? normalize(d) : vec2(0.0);
        c.xy += d * uPx * (uRes.y/1080.0) * 2.0 / uRes * c.w;
        gl_Position = c; }`,
    fragmentShader: 'uniform vec3 uColor; void main(){ gl_FragColor = vec4(uColor, 1.0); }',
  });
}

function merge(list) {
  let verts = 0, tris = 0;
  for (const { geo } of list) {
    verts += geo.attributes.position.count;
    tris += geo.index ? geo.index.count : geo.attributes.position.count;
  }
  const pos = new Float32Array(verts * 3), nor = new Float32Array(verts * 3), idx = new Uint32Array(tris);
  const v = new V3(), nm = new THREE.Matrix3();
  let base = 0, at = 0;
  for (const { geo, matrix } of list) {
    const p = geo.attributes.position, n = geo.attributes.normal;
    nm.getNormalMatrix(matrix);
    for (let i = 0; i < p.count; i++) {
      v.fromBufferAttribute(p, i).applyMatrix4(matrix).toArray(pos, (base + i) * 3);
      v.fromBufferAttribute(n, i).applyMatrix3(nm).normalize().toArray(nor, (base + i) * 3);
    }
    const flip = matrix.determinant() < 0;
    const count = geo.index ? geo.index.count : p.count;
    for (let i = 0; i < count; i += 3) {
      const t = [0, 1, 2].map((k) => base + (geo.index ? geo.index.getX(i + k) : i + k));
      if (flip) [t[1], t[2]] = [t[2], t[1]];
      idx.set(t, at);
      at += 3;
    }
    base += p.count;
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.BufferAttribute(nor, 3));
  g.setIndex(new THREE.BufferAttribute(idx, 1));
  return g;
}

export function matrixOf({ p, r, q, s } = {}) {
  const quat = q ? q.clone() : new THREE.Quaternion();
  if (r) quat.setFromEuler(new THREE.Euler(...r));
  const pos = p ? (Array.isArray(p) ? new V3(...p) : p.clone()) : new V3();
  const scl = s === undefined ? new V3(1, 1, 1) : Array.isArray(s) ? new V3(...s) : new V3(s, s, s);
  return new THREE.Matrix4().compose(pos, quat, scl);
}

/** Collects solids and welds them into one mesh per material, plus one per outline weight. */
export class Solids {
  constructor(materials) {
    this.materials = materials;
    this.fills = new Map();
    this.lines = new Map();
  }

  /** opts: p, r, q, s as for a mesh, or matrix; outline 'heavy' | 'med' | 'fine' | 'gold' | null. */
  add(kind, geo, opts = {}) {
    const item = { geo, matrix: opts.matrix || matrixOf(opts) };
    if (kind) {
      if (!this.fills.has(kind)) this.fills.set(kind, []);
      this.fills.get(kind).push(item);
    }
    const o = opts.outline === undefined ? 'med' : opts.outline;
    if (o) {
      if (!this.lines.has(o)) this.lines.set(o, []);
      this.lines.get(o).push(item);
    }
    return this;
  }

  build(parent) {
    const put = (geo, mat) => {
      const m = new THREE.Mesh(geo, mat);
      m.frustumCulled = false;
      parent.add(m);
      return m;
    };
    for (const [kind, list] of this.fills) put(merge(list), this.materials.fill[kind]);
    for (const [kind, list] of this.lines) put(merge(list), this.materials.outline[kind]);
    this.fills.clear();
    this.lines.clear();
  }
}

// ---- contact shadows ------------------------------------------------------------------------
const shadowCache = new Map();
/** A soft dark pool under an object, lying on a horizontal surface. */
export function shadow(parent, x, y, z, w, d, { ry = 0, round = 0.5, soft = 0.4, dark = 0.7 } = {}) {
  const W = w + soft * 2, D = d + soft * 2;
  const mat = new THREE.ShaderMaterial({
    uniforms: { uHalf: { value: new THREE.Vector2(w / 2, d / 2) }, uSize: { value: new THREE.Vector2(W, D) }, uRound: { value: Math.min(round, w / 2, d / 2) }, uSoft: { value: soft }, uDark: { value: dark } },
    transparent: true, depthWrite: false,
    blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor,
    vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: `varying vec2 vUv; uniform vec2 uHalf, uSize; uniform float uRound, uSoft, uDark;
      void main(){ vec2 p = abs((vUv - 0.5)*uSize) - uHalf + uRound;
        float d = length(max(p, 0.0)) + min(max(p.x, p.y), 0.0) - uRound;
        gl_FragColor = vec4(vec3(0.0003, 0.0008, 0.003), uDark * pow(clamp(1.0 - (d + uSoft*0.35)/(uSoft*1.35), 0.0, 1.0), 1.6)); }`,
  });
  const key = `${W.toFixed(3)}x${D.toFixed(3)}`;
  if (!shadowCache.has(key)) shadowCache.set(key, new THREE.PlaneGeometry(W, D).rotateX(-Math.PI / 2));
  const m = new THREE.Mesh(shadowCache.get(key), mat);
  m.position.set(x, y, z);
  m.rotation.y = ry;
  m.renderOrder = 1;
  parent.add(m);
  return m;
}

// ---- the materials --------------------------------------------------------------------------
export function makeMaterials() {
  const fill = {
    body: fillMaterial({ base: ink('#0b1e4c') }),
    deskTop: fillMaterial({ base: ink('#091a44'), grid: 0.22, rim: C.cobalt.clone().multiplyScalar(0.2) }),
    wood: fillMaterial({ base: ink('#081738') }),
    raised: fillMaterial({ base: ink('#10296a') }),
    panel: fillMaterial({ base: ink('#06102b'), grid: 0.13, rim: C.cobalt.clone().multiplyScalar(0.15), warm: new THREE.Color(0, 0, 0) }),
    cut: fillMaterial({ base: ink('#2a1d10'), rim: C.amber.clone().multiplyScalar(0.3) }),
    dark: fillMaterial({ base: ink('#040a1d') }),
    gold: fillMaterial({ base: ink('#4a3310'), rim: C.gold.clone().multiplyScalar(0.6) }),
    leaf: fillMaterial({ base: ink('#0a2452'), rim: C.cobalt.clone().multiplyScalar(0.4) }),
    paper: fillMaterial({ base: ink('#122c68'), grid: 0.12, rim: C.cobalt.clone().multiplyScalar(0.2) }),
  };
  const outline = {
    heavy: outlineMaterial(C.sky.clone(), 2.3),
    med: outlineMaterial(C.cobalt.clone(), 1.7),
    fine: outlineMaterial(C.cobalt.clone().multiplyScalar(0.75), 1.1),
    gold: outlineMaterial(C.gold.clone(), 1.6),
  };
  // the real drafting instruments
  const metal = (color, roughness, glow = '#000000') => new THREE.MeshStandardMaterial({ color: new THREE.Color(color), metalness: 1, roughness, emissive: new THREE.Color(glow), envMapIntensity: 1.5 });
  const real = {
    brass: metal('#e0ac52', 0.3, '#241604'),
    brassDull: metal('#b4863a', 0.46, '#180e03'),
    steel: metal('#b9c3d6', 0.24),
    gunmetal: metal('#39415a', 0.38),
    lacquer: new THREE.MeshPhysicalMaterial({ color: new THREE.Color('#071026'), roughness: 0.22, clearcoat: 1, clearcoatRoughness: 0.12 }),
    graphite: new THREE.MeshStandardMaterial({ color: new THREE.Color('#20232c'), roughness: 0.4, metalness: 0.7 }),
    rubber: new THREE.MeshStandardMaterial({ color: new THREE.Color('#9a8f80'), roughness: 0.9 }),
    amber: new THREE.MeshPhysicalMaterial({
      color: new THREE.Color('#d08a22'), roughness: 0.08, metalness: 0, clearcoat: 1, transparent: true, opacity: 0.34, depthWrite: false, side: THREE.DoubleSide,
      emissive: new THREE.Color('#3a2204'), emissiveIntensity: 0.5,
      blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor,
    }),
  };
  return { fill, outline, real, clock };
}
