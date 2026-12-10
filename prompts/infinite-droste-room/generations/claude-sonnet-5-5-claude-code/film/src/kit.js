// Realism kit shared by the realities: GPU-baked PBR textures, contact-hardening shadows,
// reflections captured from the room itself, and the geometry helpers the props are made of.
import * as THREE from 'three';
import { NOISE, mesh, tube, V, PI2 } from './common.js';

// ---- baked materials ---------------------------------------------------------------------
const BAKE_NOISE = /* glsl */ `
${NOISE}
float h21(vec2 p){ p = fract(p*vec2(123.34, 456.21)); p += dot(p, p+45.32); return fract(p.x*p.y); }
float n2(vec2 x){ vec2 i=floor(x), f=fract(x); f=f*f*(3.0-2.0*f);
  return mix(mix(h21(i), h21(i+vec2(1,0)), f.x), mix(h21(i+vec2(0,1)), h21(i+vec2(1,1)), f.x), f.y); }
float f2(vec2 p){ float a=0.5, s=0.0; for(int i=0;i<5;i++){ s+=a*n2(p); p=mat2(1.6,1.2,-1.2,1.6)*p+vec2(3.7,9.2); a*=0.5; } return s; }
// distance to nearest and second nearest cell point, plus the nearest cell's id
vec3 worley(vec2 p){ vec2 i=floor(p), f=fract(p); float d1=8.0, d2=8.0, id=0.0;
  for(int y=-1;y<=1;y++) for(int x=-1;x<=1;x++){ vec2 g=vec2(x,y); vec2 o=vec2(h21(i+g), h21(i+g+19.7)); float d=length(g+o-f);
    if(d<d1){ d2=d1; d1=d; id=h21(i+g+7.3); } else if(d<d2) d2=d; }
  return vec3(d1, d2, id); }
`;

const FULL_VERT = 'varying vec2 vUv; void main(){ vUv = position.xy*0.5+0.5; gl_Position = vec4(position.xy, 0.0, 1.0); }';
const fullPass = (uniforms, fragmentShader) => new THREE.ShaderMaterial({ uniforms, vertexShader: FULL_VERT, fragmentShader: 'varying vec2 vUv;\n' + fragmentShader, depthTest: false, depthWrite: false });
const triangle = (() => {
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3));
  return g;
})();
const quadCamera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
// normal map from the height channel, and the roughness/metalness map; compiled once
const toNormal = fullPass({ tData: { value: null }, uTexel: { value: new THREE.Vector2() }, uRelief: { value: 1 } }, `
  uniform sampler2D tData; uniform vec2 uTexel; uniform float uRelief;
  void main(){
    float dx = textureLod(tData, vUv + vec2(uTexel.x, 0.0), 0.0).r - textureLod(tData, vUv - vec2(uTexel.x, 0.0), 0.0).r;
    float dy = textureLod(tData, vUv + vec2(0.0, uTexel.y), 0.0).r - textureLod(tData, vUv - vec2(0.0, uTexel.y), 0.0).r;
    gl_FragColor = vec4(normalize(vec3(-dx*uRelief, -dy*uRelief, 1.0))*0.5+0.5, 1.0);
  }`);
const toORM = fullPass({ tData: { value: null } }, `
  uniform sampler2D tData;
  void main(){ vec3 d = textureLod(tData, vUv, 0.0).rgb; gl_FragColor = vec4(1.0, clamp(d.g, 0.02, 1.0), clamp(d.b, 0.0, 1.0), 1.0); }`);

/**
 * Renders a surface once into mipmapped colour, normal and roughness/metalness textures.
 * `body` is GLSL that reads `vec2 uv` and sets `vec3 albedo` (linear), `float height`,
 * `float rough` and `float metal`. `relief` is the slope scale of the normal map.
 */
export async function bake(renderer, { width = 1024, height = 1024, body, pars = '', relief = 1, repeat = null }) {
  const surface = fullPass({ uData: { value: 0 } }, `uniform int uData;
    ${BAKE_NOISE}
    ${pars}
    void main(){
      vec2 uv = vUv;
      vec3 albedo = vec3(0.5); float height = 0.0, rough = 0.5, metal = 0.0;
      ${body}
      gl_FragColor = uData == 0 ? vec4(albedo, 1.0) : vec4(height, rough, metal, 1.0);
    }`);
  const scene = new THREE.Scene();
  const quad = new THREE.Mesh(triangle, surface);
  quad.frustumCulled = false;
  scene.add(quad);
  const make = (srgb) => {
    const rt = new THREE.WebGLRenderTarget(width, height, {
      depthBuffer: false, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter,
      colorSpace: srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace,
    });
    rt.texture.anisotropy = 16;
    if (repeat) { rt.texture.wrapS = rt.texture.wrapT = THREE.RepeatWrapping; rt.texture.repeat.set(...repeat); }
    return rt;
  };
  const [map, normal, orm] = [make(true), make(false), make(false)];
  const data = new THREE.WebGLRenderTarget(width, height, { depthBuffer: false, type: THREE.HalfFloatType });
  renderer.setRenderTarget(data);
  const compiled = renderer.compileAsync(scene, quadCamera);
  renderer.setRenderTarget(null);
  await compiled;
  const draw = (material, target) => {
    quad.material = material;
    renderer.setRenderTarget(target);
    renderer.render(scene, quadCamera);
  };
  surface.uniforms.uData.value = 0;
  draw(surface, map);
  surface.uniforms.uData.value = 1;
  draw(surface, data);
  toNormal.uniforms.tData.value = toORM.uniforms.tData.value = data.texture;
  toNormal.uniforms.uTexel.value.set(1 / width, 1 / height);
  toNormal.uniforms.uRelief.value = relief;
  draw(toNormal, normal);
  draw(toORM, orm);
  renderer.setRenderTarget(null);
  data.dispose();
  surface.dispose();
  return { map: map.texture, normalMap: normal.texture, orm: orm.texture };
}

/** A standard (or physical) material wearing a baked set. */
export function baked(set, opts = {}, physical = false) {
  const M = physical ? THREE.MeshPhysicalMaterial : THREE.MeshStandardMaterial;
  return new M({ map: set.map, normalMap: set.normalMap, roughnessMap: set.orm, metalnessMap: set.orm, roughness: 1, metalness: 1, ...opts });
}

// ---- soft shadows -------------------------------------------------------------------------
// Replaces the plain depth compare with percentage-closer soft shadows: crisp where an object
// touches the surface, softer the further it is from it. `light.shadow.radius` is the size.
const SOFT = /* glsl */ `
  float getShadow( sampler2D shadowMap, vec2 shadowMapSize, float shadowIntensity, float shadowBias, float shadowRadius, vec4 shadowCoord ) {
    float persp = abs(shadowCoord.w - 1.0) > 1e-4 ? 1.0 : 0.0;
    float shadow = 1.0;
    shadowCoord.xyz /= shadowCoord.w;
    shadowCoord.z += shadowBias;
    if (shadowCoord.x >= 0.0 && shadowCoord.x <= 1.0 && shadowCoord.y >= 0.0 && shadowCoord.y <= 1.0 && shadowCoord.z <= 1.0) {
      vec2 texel = 1.0 / shadowMapSize;
      float phi = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))) * 6.2831853;
      float sum = 0.0, count = 0.0;
      for (int i = 0; i < 10; i++) {
        float r = sqrt((float(i) + 0.5) / 10.0), a = float(i) * 2.399963 + phi;
        float d = textureLod(shadowMap, shadowCoord.xy + vec2(cos(a), sin(a)) * r * shadowRadius * 3.0 * texel, 0.0).r;
        if (d < shadowCoord.z) { sum += d; count += 1.0; }
      }
      if (count > 0.5) {
        float blocker = sum / count;
        float gap = persp > 0.5 ? (shadowCoord.z - blocker) / max(1.0 - shadowCoord.z, 1e-4) * 7.0 : (shadowCoord.z - blocker) * 260.0;
        vec2 radius = shadowRadius * texel * clamp(gap, 0.25, 4.0);
        shadow = 0.0;
        for (int i = 0; i < 20; i++) {
          float r = sqrt((float(i) + 0.5) / 20.0), a = float(i) * 2.399963 + phi;
          shadow += step(shadowCoord.z, textureLod(shadowMap, shadowCoord.xy + vec2(cos(a), sin(a)) * r * radius, 0.0).r);
        }
        shadow /= 20.0;
      }
    }
    return mix(1.0, shadow, shadowIntensity);
  }
`;

/** Call before any material compiles. The renderer must use THREE.BasicShadowMap. */
export function softShadows() {
  const chunk = THREE.ShaderChunk.shadowmap_pars_fragment;
  const start = chunk.lastIndexOf('float getShadow( sampler2D shadowMap');
  const end = chunk.indexOf('#if NUM_SUN_LIGHT_SHADOWS > 0', start);
  const close = chunk.lastIndexOf('#endif', end);
  if (start < 0 || close < start) throw new Error('shadow shader changed; soft shadows not applied');
  THREE.ShaderChunk.shadowmap_pars_fragment = chunk.slice(0, start) + SOFT + chunk.slice(close);
}

// ---- reflections ----------------------------------------------------------------------------
/** Photographs the finished room from `position` and uses it as that room's reflections. */
export function captureEnv(renderer, scene, position, intensity = 1) {
  // 256 matches the placeholder environment, so no material has to compile a second time
  const target = new THREE.WebGLCubeRenderTarget(256, { type: THREE.HalfFloatType });
  const cube = new THREE.CubeCamera(0.15, 300, target);
  cube.position.copy(position);
  scene.add(cube);
  cube.update(renderer, scene);
  scene.remove(cube);
  const pm = new THREE.PMREMGenerator(renderer);
  scene.environment = pm.fromCubemap(target.texture).texture;
  scene.environmentIntensity = intensity;
  pm.dispose();
  target.dispose();
}

// ---- geometry -----------------------------------------------------------------------------
export const lathe = (points, segments = 64) => new THREE.LatheGeometry(points.map(([r, y]) => new THREE.Vector2(r, y)), segments);

/** A cylinder from a to b. */
export function rod(parent, a, b, radius, material, radial = 16, opts = {}) {
  const m = mesh(parent, new THREE.CylinderGeometry(radius, radius, a.distanceTo(b), radial), material, { p: a.clone().lerp(b, 0.5), ...opts });
  m.quaternion.setFromUnitVectors(V(0, 1, 0), b.clone().sub(a).normalize());
  return m;
}

class Helix extends THREE.Curve {
  constructor(path, radius, turns) {
    super();
    this.path = path; this.radius = radius; this.turns = turns;
    this.frames = path.computeFrenetFrames(256, false);
  }
  getPoint(t, out = new THREE.Vector3()) {
    const i = Math.min(256, Math.round(t * 256)), a = t * this.turns * PI2;
    return this.path.getPointAt(t, out).addScaledVector(this.frames.normals[i], Math.cos(a) * this.radius).addScaledVector(this.frames.binormals[i], Math.sin(a) * this.radius);
  }
}
/** A spring or coiled cable wound around the path through `points`. */
export function coil(points, radius, wire, turns, radial = 6) {
  const path = new THREE.CatmullRomCurve3(points);
  return tube(new Helix(path, radius, turns), wire, Math.round(turns * 14), radial);
}

/** Texture coordinates projected from whichever axis each face points along, in world units. */
export function planarUV(geo, sx, sy, ox = 0, oy = 0) {
  const p = geo.attributes.position, n = geo.attributes.normal;
  const uv = new Float32Array(p.count * 2);
  for (let i = 0; i < p.count; i++) {
    const ax = Math.abs(n.getX(i)), ay = Math.abs(n.getY(i)), az = Math.abs(n.getZ(i));
    const [u, v] = ay >= ax && ay >= az ? [p.getX(i), p.getZ(i)] : az >= ax ? [p.getX(i), p.getY(i)] : [p.getZ(i), p.getY(i)];
    uv[i * 2] = u * sx + ox;
    uv[i * 2 + 1] = v * sy + oy;
  }
  geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  return geo;
}

/** A flat shape with a soft bevel, standing in the XY plane and centred on z. */
export function slab(points, depth, bevel = 0.02, segments = 3) {
  const shape = new THREE.Shape(points.map(([x, y]) => new THREE.Vector2(x, y)));
  const g = new THREE.ExtrudeGeometry(shape, { depth: Math.max(0.001, depth - bevel * 2), bevelEnabled: bevel > 0, bevelThickness: bevel, bevelSize: bevel, bevelOffset: -bevel, bevelSegments: segments, curveSegments: 24 });
  g.translate(0, 0, -Math.max(0.001, depth - bevel * 2) / 2);
  return g;
}

/** Points around a rounded rectangle, for slab(). */
export function roundRect(w, h, r, n = 6) {
  const out = [];
  for (const [cx, cy, a0] of [[w / 2 - r, h / 2 - r, 0], [-w / 2 + r, h / 2 - r, 90], [-w / 2 + r, -h / 2 + r, 180], [w / 2 - r, -h / 2 + r, 270]]) {
    for (let i = 0; i <= n; i++) {
      const a = ((a0 + (i * 90) / n) * Math.PI) / 180;
      out.push([cx + Math.cos(a) * r, cy + Math.sin(a) * r]);
    }
  }
  return out;
}
