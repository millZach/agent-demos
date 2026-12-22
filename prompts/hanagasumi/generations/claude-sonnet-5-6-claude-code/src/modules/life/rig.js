// GPU-skinned instancing for people and animals. One bone texture row per actor, one palette row per actor,
// one draw call per body / head / hat / animal geometry. Poses are computed on the CPU as pure functions of t.
import * as THREE from 'three';

export const MAX_BONES = 21;
const BONE_W = 64;      // texels per actor in the bone texture (3 per bone)
const PAL_W = 16;       // texels per actor in the palette (slots + meta)

export function createRig(ctx, maxActors) {
  const data = new Float32Array(BONE_W * maxActors * 4);
  const pal = new Float32Array(PAL_W * maxActors * 4);
  const mk = (arr, w) => {
    const t = new THREE.DataTexture(arr, w, maxActors, THREE.RGBAFormat, THREE.FloatType);
    t.minFilter = t.magFilter = THREE.NearestFilter;
    t.generateMipmaps = false;
    t.needsUpdate = true;
    return t;
  };
  for (let i = 0; i < maxActors; i++) data[(i * BONE_W + BONE_W - 1) * 4] = -1e9;
  const boneTex = mk(data, BONE_W), palTex = mk(pal, PAL_W);
  const uniforms = { uBones: { value: boneTex }, uPal: { value: palTex } };

  const VERT_PARS = /* glsl */ `
uniform highp sampler2D uBones;
attribute float aActor;
attribute vec4 aIdx;
attribute vec4 aWt;
attribute vec3 aAlt;
attribute vec3 aSP;
varying vec3 vSP;
varying float vActor;
vec3 skinPos; vec3 skinNrm;
void lifeSkin(vec3 p, vec3 n){
  int row = int(aActor + 0.5);
  skinPos = vec3(0.0); skinNrm = vec3(0.0);
  for (int i = 0; i < 4; i++) {
    float w = aWt[i];
    if (w <= 0.0) continue;
    int b = int(aIdx[i] + 0.5);
    int x = b * 3;
    vec4 r0 = texelFetch(uBones, ivec2(x, row), 0);
    vec4 r1 = texelFetch(uBones, ivec2(x + 1, row), 0);
    vec4 r2 = texelFetch(uBones, ivec2(x + 2, row), 0);
    vec3 q = p; q.z += aAlt.z;
    skinPos += w * vec3(dot(r0.xyz, q) + r0.w, dot(r1.xyz, q) + r1.w, dot(r2.xyz, q) + r2.w);
    skinNrm += w * vec3(dot(r0.xyz, n), dot(r1.xyz, n), dot(r2.xyz, n));
  }
  if (aAlt.y > 0.5) {
    int x = aAlt.y > 1.5 ? 48 : 45;
    skinPos += aAlt.x * vec3(texelFetch(uBones, ivec2(x, row), 0).w, texelFetch(uBones, ivec2(x + 1, row), 0).w, texelFetch(uBones, ivec2(x + 2, row), 0).w);
  }
  skinPos.y = max(skinPos.y, texelFetch(uBones, ivec2(63, row), 0).x + 0.004 * aWt[1]);
}`;

  const FRAG_PARS = /* glsl */ `
uniform highp sampler2D uPal;
varying vec3 vSP;
varying float vActor;
${ctx.kit.noise.GLSL_NOISE}
vec3 lifePal(int slot, int actor){ return texelFetch(uPal, ivec2(slot, actor), 0).rgb; }
// five-petal blossom in a jittered grid; returns (petal, heart)
vec2 lifeBlossom(vec2 uv, float cell, float density){
  vec2 g = uv / cell;
  if (mod(floor(g.y), 2.0) > 0.5) g.x += 0.5;
  vec2 id = floor(g);
  vec2 f = fract(g) - 0.5;
  float h = kitHash(id);
  if (h > density) return vec2(0.0);
  f += (vec2(kitHash(id + 31.0), kitHash(id + 57.0)) - 0.5) * 0.22;
  float a = atan(f.y, f.x) + h * 17.0;
  float r = length(f) / (0.62 + 0.4 * kitHash(id + 9.0));
  float petal = 0.40 + 0.13 * pow(abs(cos(a * 2.5)), 0.6);
  return vec2(1.0 - smoothstep(petal - 0.07, petal + 0.02, r), 1.0 - smoothstep(0.09, 0.15, r));
}`;

  const FRAG_COLOR = /* glsl */ `
#include <color_fragment>
{
  int slot = int(vSP.x + 0.5);
  int actor = int(vActor + 0.5);
  vec4 meta = texelFetch(uPal, ivec2(15, actor), 0);
  vec3 base = lifePal(slot, actor);
  vec2 uv = vSP.yz;
  float fw = max(fwidth(uv.x), fwidth(uv.y)) + 1e-5;
  int pattern = int(meta.x + 0.5);
  if (slot == 1 && pattern > 0) {
    vec3 sec = lifePal(2, actor);
    vec3 acc = lifePal(8, actor);
    float detail = clamp(1.6 - fw / 0.022, 0.0, 1.0);
    float m = 0.0, avg = 0.0;
    if (pattern == 1) {                  // scattered blossom
      vec2 b = lifeBlossom(uv, 0.13, 0.62); m = b.x; avg = 0.14;
      base = mix(mix(base, sec, avg * (1.0 - detail)), sec, m * detail);
      base = mix(base, acc, b.y * detail * 0.8);
    } else if (pattern == 2) {           // fine stripes (shima)
      float s = abs(fract(uv.x / 0.052) - 0.5) * 2.0;
      m = smoothstep(0.58, 0.74, s) * 0.85 + smoothstep(0.90, 0.96, 1.0 - s) * 0.5;
      base = mix(base, sec, mix(0.22, m, detail));
    } else if (pattern == 3) {           // ichimatsu checks
      vec2 c = floor(uv / 0.075);
      m = mod(c.x + c.y, 2.0);
      base = mix(base, sec, mix(0.4, m * 0.8, detail));
    } else if (pattern == 4) {           // seigaiha waves
      vec2 g = uv / 0.09; g.y *= 2.0;
      float row = floor(g.y);
      g.x += mod(row, 2.0) * 0.5;
      vec2 f = vec2(fract(g.x) - 0.5, fract(g.y) * 0.5);
      float r = length(f);
      m = smoothstep(0.55, 0.62, abs(sin(r * 26.0))) * step(r, 0.5);
      base = mix(base, sec, mix(0.2, m * 0.75, detail));
    } else if (pattern == 5) {           // small kanoko dots
      vec2 g = uv / 0.038; if (mod(floor(g.y), 2.0) > 0.5) g.x += 0.5;
      float r = length(fract(g) - 0.5);
      m = 1.0 - smoothstep(0.2, 0.3, r);
      base = mix(base, sec, mix(0.16, m, detail));
    } else if (pattern == 6) {           // tabby: broken dark streaks
      float n = kitNoise(vec2(uv.x * 9.0, uv.y * 46.0) + meta.z * 23.0);
      base = mix(base, sec, mix(0.3, smoothstep(0.48, 0.66, n), detail) * 0.85);
    } else if (pattern == 7) {           // suso-moyo: blossoms and colour rising from the hem
      float rise = 1.0 - smoothstep(0.18, 0.72, uv.y);
      base = mix(base, sec, rise * rise * 0.75);
      vec2 b = lifeBlossom(uv, 0.105, 0.3 + 0.55 * rise);
      float k = step(uv.y, 0.74) * detail;
      base = mix(base, vec3(0.92, 0.82, 0.76), b.x * k * (0.35 + 0.65 * rise));
      base = mix(base, acc, b.y * k);
    } else if (pattern == 8) {           // fawn spots
      vec2 g = uv / 0.085; if (mod(floor(g.y), 2.0) > 0.5) g.x += 0.5;
      vec2 id = floor(g);
      float r = length(fract(g) - 0.5 + (vec2(kitHash(id), kitHash(id + 3.0)) - 0.5) * 0.3);
      base = mix(base, sec, (1.0 - smoothstep(0.16, 0.26, r)) * step(kitHash(id + 11.0), 0.7) * detail * smoothstep(0.66, 0.84, uv.y));
    } else if (pattern == 9) {           // koi blotches
      float n = kitNoise(uv * 11.0 + meta.z * 37.0);
      float n2 = kitNoise(uv * 19.0 + meta.z * 91.0 + 17.0);
      base = mix(base, sec, smoothstep(0.50, 0.56, n));
      base = mix(base, acc, smoothstep(0.66, 0.70, n2) * meta.w);
    }
  }
  // weave: a soft grain that fades out before it can shimmer
  if (slot == 1 || slot == 5 || slot == 13) {
    float grain = kitNoise(uv * vec2(90.0, 160.0));
    base *= 1.0 + (grain - 0.5) * 0.18 * clamp(1.0 - fw / 0.008, 0.0, 1.0);
    if (slot == 13) {                    // obi weave: thin gold-ish bands
      float band = smoothstep(0.7, 0.85, abs(fract(uv.y / 0.034) - 0.5) * 2.0);
      base = mix(base, base * 1.6 + 0.04, band * 0.55 * clamp(1.0 - fw / 0.01, 0.0, 1.0));
    }
  } else if (slot == 4) {                // hair sheen streaks
    base *= 0.85 + 0.4 * kitNoise(vec2(uv.x * 260.0, uv.y * 18.0)) * clamp(1.0 - fw / 0.006, 0.0, 1.0);
  } else if (slot == 6 || slot == 9) {   // straw
    base *= 0.82 + 0.36 * kitNoise(vec2(uv.x * 120.0, uv.y * 30.0)) * clamp(1.6 - fw / 0.01, 0.0, 1.0);
  }
  diffuseColor.rgb *= base;
}`;

  // rim light inside the sun's light loop, so it is shadowed correctly
  const RIM = /* glsl */ `
    {
      float rimN = 1.0 - saturate(dot(geometryNormal, geometryViewDir));
      float back = saturate(dot(geometryViewDir, -directLight.direction) * 0.55 + 0.65);
      reflectedLight.directDiffuse += directLight.color * (material.diffuseColor * 0.75 + 0.025) * pow(rimN, 3.0) * back * 0.55 * RECIPROCAL_PI;
    }
`;

  function lightsChunk() {
    const chunk = THREE.ShaderChunk.lights_fragment_begin;
    const start = chunk.indexOf('getSunLightInfo( sunLight, directLight );');
    const call = 'RE_Direct( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );';
    const at = start < 0 ? -1 : chunk.indexOf(call, start);
    return at < 0 ? chunk : chunk.slice(0, at + call.length) + RIM + chunk.slice(at + call.length);
  }

  function makeMaterial() {
    const m = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.82, metalness: 0, side: THREE.DoubleSide });
    m.name = 'life-skin';
    m.onBeforeCompile = (shader) => {
      Object.assign(shader.uniforms, uniforms);
      shader.vertexShader = shader.vertexShader
        .replace('#include <common>', `#include <common>\n${VERT_PARS}`)
        .replace('#include <beginnormal_vertex>', 'lifeSkin(position, normal);\nvec3 objectNormal = normalize(skinNrm);\nvSP = aSP; vActor = aActor;')
        .replace('#include <begin_vertex>', 'vec3 transformed = skinPos;');
      shader.fragmentShader = shader.fragmentShader
        .replace('#include <common>', `#include <common>\n${FRAG_PARS}`)
        .replace('#include <color_fragment>', FRAG_COLOR)
        .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
          { int s = int(vSP.x + 0.5); if (s == 0) roughnessFactor = 0.62; else if (s == 4) roughnessFactor = 0.46; else if (s == 7) roughnessFactor = 0.3; else if (s == 13) roughnessFactor = 0.6; }`)
        .replace('#include <lights_fragment_begin>', lightsChunk());
    };
    m.customProgramCacheKey = () => 'life-skin';
    return m;
  }

  function makeDepthMaterial() {
    const d = new THREE.MeshDepthMaterial({ side: THREE.DoubleSide });
    d.onBeforeCompile = (shader) => {
      Object.assign(shader.uniforms, uniforms);
      shader.vertexShader = shader.vertexShader
        .replace('#include <common>', `#include <common>\n${VERT_PARS}`)
        .replace('#include <begin_vertex>', 'lifeSkin(position, normal);\nvSP = aSP; vActor = aActor;\nvec3 transformed = skinPos;');
    };
    d.customProgramCacheKey = () => 'life-skin-depth';
    return d;
  }

  const material = makeMaterial(), depth = makeDepthMaterial();
  const huge = new THREE.Sphere(new THREE.Vector3(), 1e5);

  /** One instanced draw of `geometry`; call begin(), add(actorId)..., end() each frame. */
  function set(geometry, name, capacity, { cast = true } = {}) {
    const g = new THREE.InstancedBufferGeometry();
    g.index = geometry.index;
    for (const [k, a] of Object.entries(geometry.attributes)) g.setAttribute(k, a);
    const actor = new THREE.InstancedBufferAttribute(new Float32Array(Math.max(1, capacity)), 1);
    actor.setUsage(THREE.DynamicDrawUsage);
    g.setAttribute('aActor', actor);
    g.boundingSphere = huge;
    g.instanceCount = 0;
    const mesh = new THREE.Mesh(g, material);
    mesh.name = `life:${name}`;
    mesh.castShadow = cast;
    mesh.receiveShadow = true;
    mesh.customDepthMaterial = depth;
    mesh.userData.farShadow = false;
    mesh.matrixAutoUpdate = false;
    mesh.visible = false;
    ctx.root.add(mesh);
    let n = 0;
    return {
      mesh,
      tris: geometry.index.count / 3,
      begin() { n = 0; },
      add(id) { actor.array[n++] = id; },
      end() {
        g.instanceCount = n;
        mesh.visible = n > 0;
        actor.clearUpdateRanges();
        if (n) actor.addUpdateRange(0, n);
        actor.needsUpdate = true;
      },
    };
  }

  /** Write bone `b` of actor row `row`: world matrix m, folded with the bind joint j so the shader skins from bind space. */
  function writeBone(row, b, m, j) {
    const o = (row * BONE_W + b * 3) * 4;
    const jx = j[0], jy = j[1], jz = j[2];
    data[o] = m[0]; data[o + 1] = m[1]; data[o + 2] = m[2]; data[o + 3] = m[3] - (m[0] * jx + m[1] * jy + m[2] * jz);
    data[o + 4] = m[4]; data[o + 5] = m[5]; data[o + 6] = m[6]; data[o + 7] = m[7] - (m[4] * jx + m[5] * jy + m[6] * jz);
    data[o + 8] = m[8]; data[o + 9] = m[9]; data[o + 10] = m[10]; data[o + 11] = m[11] - (m[8] * jx + m[9] * jy + m[10] * jz);
  }

  /** colors: array of 15 entries (hex|Color|null) by slot, meta: [pattern, _, seed, amount]. */
  const tmp = new THREE.Color();
  function setPalette(row, colors, meta = [0, 0, 0, 0]) {
    for (let s = 0; s < 15; s++) {
      const c = colors[s];
      if (c === undefined || c === null) tmp.setRGB(1, 1, 1); else tmp.set(c);
      pal.set([tmp.r, tmp.g, tmp.b, 1], (row * PAL_W + s) * 4);
    }
    pal.set(meta, (row * PAL_W + 15) * 4);
    palTex.needsUpdate = true;
  }

  const floor = (row, y) => { data[(row * BONE_W + BONE_W - 1) * 4] = y; };

  return { set, writeBone, setPalette, floor, commit() { boneTex.needsUpdate = true; } };
}
