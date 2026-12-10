// The greenhouse's materials: one program per kind, shared by everything of that kind.
import * as THREE from 'three';
import { col, clock, DUR, additive } from '../common.js';
import { living, glass } from './lib.js';

const std = (o) => new THREE.MeshStandardMaterial(o);
const phys = (o) => new THREE.MeshPhysicalMaterial(o);
const tex = (set, extra = {}) => ({ map: set.map, normalMap: set.normalMap, roughnessMap: set.orm, metalnessMap: set.orm, roughness: 1, metalness: 1, ...extra });

/** Adds the shared pitting normal in world space over a baked surface. */
function grained(mat, grain, scale, strength, key) {
  mat.onBeforeCompile = (sh) => {
    sh.uniforms.uGrain = { value: grain.normalMap };
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vGW;')
      .replace('#include <fog_vertex>', '#include <fog_vertex>\nvGW = (modelMatrix * vec4(transformed, 1.0)).xyz;');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vGW;\nuniform sampler2D uGrain;')
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
      { vec3 g = texture2D(uGrain, vec2(vGW.x + vGW.y*0.7, vGW.z + vGW.y*0.4)*${scale.toFixed(3)}).xyz*2.0 - 1.0;
        vec3 ax = normalize((viewMatrix*vec4(1.0,0.0,0.0,0.0)).xyz), az = normalize((viewMatrix*vec4(0.0,0.0,1.0,0.0)).xyz);
        normal = normalize(normal + (ax*g.x + az*g.y)*${strength.toFixed(3)}); }`);
  };
  mat.customProgramCacheKey = () => key;
  return mat;
}

/** Sap that is alight along its whole length, with brighter beads of light travelling in it. */
function pulsing(mat, key) {
  mat.onBeforeCompile = (sh) => {
    sh.uniforms.uTime = clock;
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vGW;')
      .replace('#include <fog_vertex>', '#include <fog_vertex>\nvGW = (modelMatrix * vec4(transformed, 1.0)).xyz;');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vGW;\nuniform float uTime;')
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
      { float along = dot(vGW, vec3(7.0, 3.0, 5.0));
        float pulse = pow(0.5 + 0.5*sin(along - uTime/${DUR.toFixed(1)}*6.2831853*18.0), 8.0);
        totalEmissiveRadiance *= 0.42 + 2.4*pulse; }`);
  };
  mat.customProgramCacheKey = () => key;
  return mat;
}

/** Brick paving, with rainwater standing where the floor has settled. */
function paving(set) {
  const mat = std(tex(set, { envMapIntensity: 1.4 }));
  mat.onBeforeCompile = (sh) => {
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vGW;')
      .replace('#include <fog_vertex>', '#include <fog_vertex>\nvGW = (modelMatrix * vec4(transformed, 1.0)).xyz;');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
      varying vec3 vGW;
      float pdl(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.0-2.0*f);
        vec4 h = fract(sin(vec4(dot(i,vec2(127.1,311.7)), dot(i+vec2(1,0),vec2(127.1,311.7)), dot(i+vec2(0,1),vec2(127.1,311.7)), dot(i+vec2(1,1),vec2(127.1,311.7))))*43758.5453);
        return mix(mix(h.x,h.y,f.x), mix(h.z,h.w,f.x), f.y); }
      float standing(){ return smoothstep(0.56, 0.63, pdl(vGW.xz*0.23)*0.65 + pdl(vGW.xz*0.71 + 5.0)*0.35); }`)
      .replace('#include <map_fragment>', '#include <map_fragment>\nfloat wet = standing(); diffuseColor.rgb *= mix(1.0, 0.35, wet) * (0.75 + 0.5*pdl(vGW.xz*0.09 + 3.0));')
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor = mix(roughnessFactor, 0.035, wet);')
      .replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\nnormal = normalize(mix(normal, normalize(vNormal), wet*0.97));');
  };
  mat.customProgramCacheKey = () => 'gh-paving';
  return mat;
}

/** Iridescent night glass for the crystal flowers: light gathered in the throat, fire on the edges. */
function crystalGlass() {
  const m = glass({ color: '#c4ecff', opacity: 0.2, rim: 0.66, glow: '#58d8ff', env: 3.2, rough: 0.03, flat: true, vertexColors: true, key: 'gh-crystal', iridescence: 0.7 });
  m.emissiveIntensity = 0.62;
  return m;
}

/** Rain on the glazing: beads that catch the moon, runs that creep downward, a faint reflection. */
export function paneMaterial(drops) {
  return new THREE.ShaderMaterial({
    uniforms: { uTime: clock, uNormal: { value: drops.normalMap }, uOrm: { value: drops.orm } },
    transparent: true, depthWrite: false,
    blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor,
    vertexShader: `varying vec2 vUv; varying vec3 vW, vN;
      void main(){ vUv = uv; vec4 w = modelMatrix*vec4(position,1.0); vW = w.xyz; vN = normalize(mat3(modelMatrix)*normal); gl_Position = projectionMatrix*viewMatrix*w; }`,
    fragmentShader: `varying vec2 vUv; varying vec3 vW, vN; uniform float uTime; uniform sampler2D uNormal, uOrm;
      float h(float n){ return fract(sin(n*91.345)*47453.5453); }
      void main(){
        vec2 p = vUv*0.34;
        float mask = texture2D(uOrm, p).g;
        vec3 n = texture2D(uNormal, p).xyz*2.0 - 1.0;
        vec3 v = normalize(cameraPosition - vW);
        float fres = pow(1.0 - abs(dot(v, vN)), 3.0);
        // beads: bright lower lip where they gather the moonlight
        vec3 moon = normalize(vec3(0.32, 0.30, -0.9));
        float lens = smoothstep(0.15, 0.75, -n.y)*mask;
        float spark = pow(max(0.0, dot(normalize(vec3(n.xy*1.3, n.z)), normalize(vec3(0.35, 0.6, 0.7)))), 14.0)*mask;
        float near = pow(max(0.0, dot(-v, moon)), 6.0);
        // runs: one per column now and then, whole cycles per loop
        float col = floor(vUv.x*2.3), fx = fract(vUv.x*2.3);
        float phase = fract(h(col) + uTime/45.0*floor(2.0 + h(col+7.0)*5.0));
        float head = mix(18.0, -9.0, phase);
        float wob = sin(vUv.y*5.0 + col)*0.06 + sin(vUv.y*17.0 + col*3.0)*0.025;
        float dx = abs(fx - 0.5 - (h(col+3.0)-0.5)*0.5 - wob);
        float above = vUv.y - head;
        float run = smoothstep(0.035, 0.008, dx)*step(0.0, above)*exp(-above*0.55)*step(0.45, h(col+11.0));
        float bead = smoothstep(0.075, 0.03, length(vec2(dx, above*0.45)))*step(0.45, h(col+11.0));
        vec3 c = vec3(0.10,0.22,0.30)*(lens*0.55 + run*0.5) + vec3(0.55,0.80,1.0)*(spark*0.35 + bead*0.30)*(0.35 + near*2.0)
               + vec3(0.02,0.07,0.075)*fres + vec3(0.004,0.014,0.017);
        float film = smoothstep(2.5, -4.0, vW.y)*0.05;                 // condensation low on the panes
        c += vec3(0.05,0.12,0.12)*film;
        gl_FragColor = vec4(c, 0.10 + mask*0.10 + film + fres*0.2); }`,
  });
}

export function makeMaterials(T) {
  const M = { T };

  M.desk = grained(std(tex(T.desk, { emissiveMap: T.desk.emissiveMap, emissive: col('#ffffff'), emissiveIntensity: 1.9, envMapIntensity: 1.5, vertexColors: true })), T.grain, 0.9, 0.55, 'gh-desk');
  M.floor = paving(T.floor);
  M.bark = std(tex(T.bark, { vertexColors: true }));
  M.iron = std(tex(T.iron, { vertexColors: true, envMapIntensity: 1.3 }));
  M.bronze = std(tex(T.iron, { vertexColors: true, color: col('#ffd9a0', 3.4), envMapIntensity: 1.4 }));
  M.terracotta = std(tex(T.terracotta, { vertexColors: true, side: THREE.DoubleSide }));
  M.stone = phys(tex(T.stone, { vertexColors: true, clearcoat: 1, clearcoatRoughness: 0.08, envMapIntensity: 1.2 }));
  M.rock = std(tex(T.stone, { vertexColors: true }));
  M.brick = std(tex(T.floor, { vertexColors: true }));

  const leaf = { map: T.leaves.map, normalMap: T.leaves.normalMap, roughnessMap: T.leaves.orm, roughness: 1, metalness: 0, side: THREE.DoubleSide, normalScale: new THREE.Vector2(0.9, 0.9) };
  M.leaf = living(std({ ...leaf, envMapIntensity: 1.1 }), { key: 'gh-leaf', trans: 0.55, sway: 0.035 });
  M.leafGlow = living(std({ ...leaf, emissiveMap: T.leaves.emissiveMap, emissive: col('#52ffd0'), emissiveIntensity: 2.7 }), { key: 'gh-leafglow', trans: 0.55, sway: 0.035 });
  M.leafFar = living(new THREE.MeshLambertMaterial({ map: T.leaves.map, side: THREE.DoubleSide }), { key: 'gh-leaffar', trans: 0.5 });

  M.petal = living(std({
    map: T.petals.map, normalMap: T.petals.normalMap, roughnessMap: T.petals.orm, roughness: 1, metalness: 0, side: THREE.DoubleSide,
    emissiveMap: T.petals.emissiveMap, emissive: col('#ffffff'), emissiveIntensity: 0.85, envMapIntensity: 0.8,
  }), { key: 'gh-petal', trans: 0.4, sway: 0.02 });

  const bark = { normalMap: T.bark.normalMap, roughnessMap: T.bark.orm, roughness: 0.9, metalness: 0, vertexColors: true };
  M.stem = std({ ...bark, color: col('#3f6a1c'), roughness: 0.75, normalScale: new THREE.Vector2(0.4, 0.4) });
  M.stemFar = new THREE.MeshLambertMaterial({ color: col('#16300f'), vertexColors: true });
  M.vine = std({ ...bark, color: col('#2c4a18'), normalScale: new THREE.Vector2(0.8, 0.8) });
  M.vineGlow = living(std({ ...bark, color: col('#20502a'), map: T.bark.map }), { key: 'gh-vineglow', vein: { color: col('#2affc8', 1.25), lines: 2, wave: 1.9 } });
  M.vineGlow.color = col('#7ac88a', 2.2);
  M.root = std(tex(T.bark, { vertexColors: true, color: col('#c8b8a0', 1.5) }));
  M.keyVine = pulsing(std({ ...bark, color: col('#0c3a30'), emissive: col('#2affd0') }), 'gh-keyvine');

  M.moss = living(std({ vertexColors: true, roughness: 0.82, metalness: 0, side: THREE.DoubleSide, envMapIntensity: 0.7 }), { key: 'gh-moss', trans: 0.35 });
  M.cushion = std({ vertexColors: true, roughness: 0.92, metalness: 0, normalMap: T.bark.normalMap, normalScale: new THREE.Vector2(1.4, 1.4) });
  M.mushroom = living(std({ color: col('#b8d8c8'), vertexColors: true, roughness: 0.32, metalness: 0, emissive: col('#ffffff'), emissiveIntensity: 1.35, side: THREE.DoubleSide }), { key: 'gh-shroom', glowColor: true });

  M.glass = glass({ color: '#bfeee4', opacity: 0.07, rim: 0.42, env: 2.6 });
  M.cut = glass({ color: '#9fe8ff', opacity: 0.16, rim: 0.6, env: 3.4, flat: true, glow: '#0a4a5a', key: 'gh-cut', iridescence: 0.5 });
  M.lens = glass({ color: '#e8f8ff', opacity: 0.05, rim: 0.35, env: 3.0 });
  M.crystal = crystalGlass();
  M.stamen = std({ color: col('#9ff4ff'), roughness: 0.1, metalness: 0.2, emissive: col('#4ae8ff'), emissiveIntensity: 1.3, vertexColors: true });
  M.dew = glass({ color: '#e8fff8', opacity: 0.1, rim: 0.65, env: 4.5, rough: 0.0 });

  M.wood = std(tex(T.bark, { vertexColors: true, color: col('#b89878', 1.4), normalScale: new THREE.Vector2(0.35, 0.35) }));
  M.leather = std({ vertexColors: true, normalMap: T.grain.normalMap, roughness: 0.52, metalness: 0 });
  M.paper = std({ vertexColors: true, roughness: 0.86, metalness: 0, normalMap: T.grain.normalMap, normalScale: new THREE.Vector2(0.15, 0.15) });
  M.soft = std({ vertexColors: true, roughness: 0.55, metalness: 0 });
  M.gloss = phys({ vertexColors: true, roughness: 0.2, metalness: 0, clearcoat: 1, clearcoatRoughness: 0.08 });
  M.brass = std({ color: col('#c8964a'), vertexColors: true, roughness: 0.28, metalness: 1, normalMap: T.grain.normalMap, normalScale: new THREE.Vector2(0.2, 0.2) });
  M.black = std({ color: col('#06080a'), vertexColors: true, roughness: 0.6, metalness: 0.2 });
  M.glow = new THREE.MeshBasicMaterial({ vertexColors: true, toneMapped: false });
  M.water = water(T);
  M.panes = paneMaterial(T.drops);
  M.leaded = std({
    map: T.leaded.map, normalMap: T.leaded.normalMap, roughnessMap: T.leaded.orm, metalnessMap: T.leaded.orm, roughness: 1, metalness: 1, side: THREE.DoubleSide,
    emissiveMap: T.leaded.emissiveMap, emissive: col('#ffd8a8'), emissiveIntensity: 1.0,
  });
  return M;
}

/** Still pond water: dark, mirroring the room, ringed by slow ripples where drops land. */
function water() {
  const m = std({ color: col('#020a0b'), roughness: 0.03, metalness: 0, envMapIntensity: 3.0 });
  m.onBeforeCompile = (sh) => {
    sh.uniforms.uTime = clock;
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vGW;')
      .replace('#include <fog_vertex>', '#include <fog_vertex>\nvGW = (modelMatrix * vec4(transformed, 1.0)).xyz;');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vGW;\nuniform float uTime;')
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
      { vec2 g = vec2(0.0);
        for (int i = 0; i < 6; i++) {
          float fi = float(i);
          vec2 c = vec2(14.0, 3.5) + vec2(sin(fi*2.4), cos(fi*3.9))*(1.0 + fi*0.55);
          vec2 d = vGW.xz - c; float r = length(d) + 1e-4;
          float ph = fract(uTime/${DUR.toFixed(1)}*float(9 + i*2) + fi*0.37);
          float x = (r - ph*2.6)*9.0;
          g += d/r*cos(x)*exp(-x*x*0.18)*(1.0 - ph)*0.12;
        }
        g += vec2(sin(vGW.x*2.1 + uTime*6.2831853/${DUR.toFixed(1)}*7.0), cos(vGW.z*2.7 - uTime*6.2831853/${DUR.toFixed(1)}*5.0))*0.006;
        vec3 ax = normalize((viewMatrix*vec4(1.0,0.0,0.0,0.0)).xyz), az = normalize((viewMatrix*vec4(0.0,0.0,1.0,0.0)).xyz);
        normal = normalize(normal + ax*g.x + az*g.y); }`);
  };
  m.customProgramCacheKey = () => 'gh-water';
  return m;
}

export { additive };
