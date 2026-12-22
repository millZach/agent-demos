// Falling petals. Each one's place is a pure function of its seed and the world clock.
//  - "air": a wrapping box that travels with the camera, thick where cherries stand nearby
//  - "fall": petals shed from each tree's own crown, seen from across the island
import * as THREE from 'three';
import { GROUND_GLSL } from './grass.js';

function petalShape() {
  // notched sakura petal with a little curl
  const pts = [[0, -0.55, 0], [-0.4, -0.02, 0.1], [-0.27, 0.46, 0.2], [0, 0.3, 0.06], [0.27, 0.46, 0.2], [0.4, -0.02, 0.1], [0, 0.0, -0.04]];
  const g = new THREE.InstancedBufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pts.flat(), 3));
  g.setIndex([6, 0, 1, 6, 1, 2, 6, 2, 3, 6, 3, 4, 6, 4, 5, 6, 5, 0].reduce((a, v) => (a.push(v), a), []));
  return g;
}

/** Where cherries stand, 0..1, on a 256 grid over the island. */
export function densityTexture(blossoms, giant) {
  const N = 256, cell = 660 / N;
  const f = new Float32Array(N * N).fill(0.1);
  const splat = (x, z, sigma, amount) => {
    const R = sigma * 2.4;
    for (let j = Math.max(0, Math.floor((z - R + 330) / cell)); j <= Math.min(N - 1, Math.floor((z + R + 330) / cell)); j++) {
      for (let i = Math.max(0, Math.floor((x - R + 330) / cell)); i <= Math.min(N - 1, Math.floor((x + R + 330) / cell)); i++) {
        const dx = (i + 0.5) * cell - 330 - x, dz = (j + 0.5) * cell - 330 - z;
        f[j * N + i] += amount * Math.exp(-(dx * dx + dz * dz) / (sigma * sigma));
      }
    }
  };
  for (const t of blossoms) splat(t.x + 1.5, t.z - 0.6, t.radius * 1.5, 0.42);
  if (giant) splat(giant.x, giant.z, 34, 1.0);
  const data = new Uint8Array(N * N);
  for (let i = 0; i < N * N; i++) data[i] = Math.min(255, f[i] * 255);
  const tex = new THREE.DataTexture(data, N, N, THREE.RedFormat, THREE.UnsignedByteType);
  tex.magFilter = tex.minFilter = THREE.LinearFilter;
  tex.needsUpdate = true;
  return tex;
}

const FRAGMENT = /* glsl */ `
uniform vec3 uSunDir, uSun;
varying vec3 vNormalW, vView, vTint; varying float vBase;
#include <fog_pars_fragment>
void main(){
  vec3 n = normalize(vNormalW);
  vec3 v = normalize(vView);
  float side = abs(dot(n, uSunDir));
  float back = pow(max(dot(v, uSunDir), 0.0), 4.0);
  vec3 albedo = mix(vec3(0.87, 0.3, 0.48), vTint, smoothstep(0.0, 0.55, vBase));
  vec3 col = albedo * (vec3(0.38, 0.3, 0.45) + uSun * (0.1 + 0.2 * side + 0.55 * back));
  gl_FragColor = vec4(col, 1.0);
  #include <fog_fragment>
}`;

const COMMON = /* glsl */ `
uniform float uTime, uWindStrength; uniform vec2 uWindDir;
varying vec3 vNormalW, vView, vTint; varying float vBase;
${GROUND_GLSL}
mat3 tumble(vec3 axis, float a){
  float c = cos(a), s = sin(a), k = 1.0 - c;
  return mat3(k*axis.x*axis.x + c, k*axis.x*axis.y + s*axis.z, k*axis.x*axis.z - s*axis.y,
              k*axis.x*axis.y - s*axis.z, k*axis.y*axis.y + c, k*axis.y*axis.z + s*axis.x,
              k*axis.x*axis.z + s*axis.y, k*axis.y*axis.z - s*axis.x, k*axis.z*axis.z + c);
}
#include <fog_pars_vertex>
void emit(vec3 centre, float size, vec4 seed){
  vec3 axis = normalize(vec3(fract(seed.x*13.7)-0.5, fract(seed.y*7.3)-0.3, fract(seed.z*11.9)-0.5) + 1e-3);
  float angle = uTime * (1.6 + 3.2*fract(seed.w*5.1)) + seed.w*40.0;
  mat3 R = tumble(axis, angle);
  vec3 world = centre + R * (position * size);
  vNormalW = R * vec3(0.0, 0.0, 1.0);
  vView = world - cameraPosition;
  vBase = position.y + 0.55;
  float pale = fract(seed.x*31.0);
  vTint = mix(vec3(0.97, 0.58, 0.73), vec3(1.0, 0.86, 0.89), pale);
  vec4 mvPosition = viewMatrix * vec4(world, 1.0);
  gl_Position = projectionMatrix * mvPosition;
  #include <fog_vertex>
}`;

export function createPetals(ctx, { height, density, blossoms }) {
  const { root, kit, uniforms, env, rng, quality, layout } = ctx;
  const r = rng('petals');
  const scale = quality === 'medium' ? 0.55 : quality === 'ultra' ? 1.35 : 1;
  const shared = {
    uTime: uniforms.uTime, uWindDir: kit.wind.uniforms.uWindDir, uWindStrength: kit.wind.uniforms.uWindStrength,
    uHeight: { value: height }, uSunDir: { value: env.sunDirection }, uSun: { value: env.sunColor.clone().multiplyScalar(env.sunIntensity / Math.PI) },
  };
  const material = (vertexShader, own) => new THREE.ShaderMaterial({
    uniforms: { ...THREE.UniformsUtils.clone(THREE.UniformsLib.fog), ...shared, ...own },
    vertexShader, fragmentShader: FRAGMENT, side: THREE.DoubleSide, fog: true,
  });
  const seeds = (n) => {
    const a = new Float32Array(n * 4);
    for (let i = 0; i < n * 4; i++) a[i] = r();
    return new THREE.InstancedBufferAttribute(a, 4);
  };
  const add = (name, geometry, mat, count) => {
    geometry.instanceCount = count;
    const mesh = new THREE.Mesh(geometry, mat);
    mesh.name = name;
    mesh.frustumCulled = false;
    mesh.castShadow = mesh.receiveShadow = false;
    mesh.userData.farShadow = false;
    root.add(mesh);
    return mesh;
  };

  const airLayer = (name, W, H, count, size) => {
    const own = { uBox: { value: new THREE.Vector2() }, uW: { value: W }, uH: { value: H }, uSize: { value: size }, uDensity: { value: density } };
    const g = petalShape();
    g.setAttribute('aSeed', seeds(count));
    const mat = material(/* glsl */ `
      attribute vec4 aSeed; uniform vec2 uBox; uniform float uW, uH, uSize; uniform sampler2D uDensity;
      ${COMMON}
      void main(){
        float speed = 0.38 + 0.42 * fract(aSeed.w * 3.7);
        float life = fract(aSeed.y + uTime * speed / uH);
        vec2 p = aSeed.xz * uW + uWindDir * uTime * (0.7 + 0.8 * fract(aSeed.w * 9.1)) * uWindStrength
               + vec2(sin(uTime * 1.1 + aSeed.w * 50.0), cos(uTime * 0.83 + aSeed.w * 31.0)) * 0.9;
        p = mod(p - uBox + 0.5 * uW, uW) + uBox - 0.5 * uW;
        float ground = max(groundAt(p), 0.03);
        float y = ground + uH * (1.0 - life) + sin(uTime * 2.1 + aSeed.w * 23.0) * 0.22 * (1.0 - life * 0.6);
        float thick = texture2D(uDensity, (p + 330.0) / 660.0).r;
        vec2 rel = abs(p - uBox) / (0.5 * uW);
        float fade = (1.0 - smoothstep(0.82, 1.0, max(rel.x, rel.y))) * smoothstep(0.0, 0.08, life);
        float show = step(fract(aSeed.w * 17.3) * 0.92 + 0.04, thick);
        vec3 c = vec3(p.x, y, p.y);
        float near = smoothstep(1.1, 3.2, distance(c, cameraPosition));
        emit(c, uSize * (0.75 + 0.55 * fract(aSeed.w * 29.0)) * show * fade * near, aSeed);
      }`, own);
    add(name, g, mat, count);
    return own;
  };
  const near = airLayer('petals-near', 18, 8, Math.round(1300 * scale), 0.048);
  const mid = airLayer('petals-mid', 58, 17, Math.round(7500 * scale), 0.085);

  // shed from the crowns
  {
    const per = Math.round(24 * scale);
    const list = blossoms.filter((t) => layout.rimDistance(t.x, t.z) > -0.6 || t.y > -100);
    const n = list.length * per;
    const origin = new Float32Array(n * 4), ground = new Float32Array(n);
    list.forEach((t, i) => {
      for (let k = 0; k < per; k++) {
        const o = i * per + k;
        origin.set([t.x, t.y + t.height * 0.68, t.z, t.radius], o * 4);
        ground[o] = t.y;
      }
    });
    const g = petalShape();
    g.setAttribute('aSeed', seeds(n));
    g.setAttribute('aOrigin', new THREE.InstancedBufferAttribute(origin, 4));
    g.setAttribute('aGround', new THREE.InstancedBufferAttribute(ground, 1));
    const mat = material(/* glsl */ `
      attribute vec4 aSeed, aOrigin; attribute float aGround;
      ${COMMON}
      void main(){
        float drop = max(2.0, aOrigin.y - aGround);
        float life = fract(aSeed.y + uTime * (0.34 + 0.3 * aSeed.w) / drop * 0.62);
        float a = aSeed.x * 6.2832, d = sqrt(aSeed.z) * aOrigin.w * 0.95;
        vec3 c = vec3(aOrigin.x + cos(a) * d, aOrigin.y + (fract(aSeed.w * 7.0) - 0.4) * aOrigin.w * 0.5, aOrigin.z + sin(a) * d);
        c.y = mix(c.y, aGround + 0.05, life);
        c.xz += uWindDir * life * drop * (0.6 + 1.1 * fract(aSeed.w * 13.0)) * uWindStrength;
        c.x += sin(uTime * 1.5 + aSeed.w * 60.0 + life * 9.0) * 0.55 * life;
        c.z += cos(uTime * 1.2 + aSeed.w * 47.0 + life * 7.0) * 0.55 * life;
        float fade = smoothstep(0.0, 0.07, life) * (1.0 - smoothstep(0.93, 1.0, life));
        float dist = distance(c, cameraPosition);
        // a touch larger far away so the shimmer survives, never a blob up close
        float size = (0.085 + 0.1 * smoothstep(60.0, 320.0, dist)) * fade * smoothstep(0.7, 2.0, dist);
        emit(c, size, aSeed);
      }`, {});
    add('petals-fall', g, mat, n);
  }

  const dir = new THREE.Vector3();
  return function update(camera) {
    camera.getWorldDirection(dir);
    near.uBox.value.set(camera.position.x + dir.x * 6, camera.position.z + dir.z * 6);
    mid.uBox.value.set(camera.position.x + dir.x * 22, camera.position.z + dir.z * 22);
  };
}
