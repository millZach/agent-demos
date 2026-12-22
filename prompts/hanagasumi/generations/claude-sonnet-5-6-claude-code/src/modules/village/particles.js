// Chimney smoke, steam and water drops: one instanced billboard mesh, every particle a pure function of time.
import * as THREE from 'three';

const WIND = [0.94, -0.34];

export function createParticles(ctx, r) {
  const origin = [], vel = [], param = [];
  /**
   * kind 0 chimney smoke, 1 steam, 2 water drops.
   * opts: size, rise (metres over a life), life (seconds), and for drops vel [x,y,z] and spread [x,y,z].
   */
  function emit(kind, x, y, z, count, o = {}) {
    const size = o.size ?? 0.3, life = o.life ?? 5, spread = o.spread || [size * 0.35, 0.05, size * 0.35];
    for (let i = 0; i < count; i++) {
      origin.push(x + r.float(-1, 1) * spread[0], y + r.float(-1, 1) * spread[1] * (kind === 2 ? 1 : 1), z + r.float(-1, 1) * spread[2]);
      if (kind === 2) {
        const v = o.vel || [0, 1, 0];
        vel.push(v[0] + r.float(-0.35, 0.35), v[1] * r.float(0.7, 1.2), v[2] * r.float(0.7, 1.2) + r.float(-0.2, 0.2));
      } else {
        const rise = (o.rise ?? 5) / life, drift = kind === 0 ? 0.75 : 0.28;
        vel.push(WIND[0] * drift, rise, WIND[1] * drift);
      }
      // evenly spread phases, lightly jittered
      param.push((i + r.float(0.1, 0.9)) / count, kind, size * r.float(0.75, 1.25), life);
    }
  }

  function build() {
    const n = param.length / 4;
    if (!n) return null;
    const quad = new THREE.PlaneGeometry(2, 2);
    const g = new THREE.InstancedBufferGeometry();
    g.index = quad.index;
    g.setAttribute('position', quad.attributes.position);
    g.setAttribute('uv', quad.attributes.uv);
    g.setAttribute('aOrigin', new THREE.InstancedBufferAttribute(new Float32Array(origin), 3));
    g.setAttribute('aVel', new THREE.InstancedBufferAttribute(new Float32Array(vel), 3));
    g.setAttribute('aParam', new THREE.InstancedBufferAttribute(new Float32Array(param), 4));
    g.instanceCount = n;
    const uniforms = THREE.UniformsUtils.merge([THREE.UniformsLib.fog]);
    uniforms.uTime = ctx.uniforms.uTime;
    uniforms.uSun = { value: ctx.env.sunDirection };
    const material = new THREE.ShaderMaterial({
      uniforms, fog: true, transparent: true, depthWrite: false,
      vertexShader: /* glsl */ `
attribute vec3 aOrigin, aVel; attribute vec4 aParam;
uniform float uTime; uniform vec3 uSun;
varying vec2 vUv; varying vec4 vInfo; varying float vSunward;
#include <fog_pars_vertex>
void main() {
  float seed = aParam.x, kind = aParam.y, size = aParam.z, life = aParam.w;
  float age = fract(seed + uTime / life), t = age * life;
  vec3 p = aOrigin;
  vec2 corner = position.xy;
  float alpha;
  if (kind < 1.5) {
    p.y += aVel.y * t * (1.0 - 0.3 * age);
    p.xz += aVel.xz * t * age * 1.5;
    float a = seed * 43.0 + t * 0.9;
    p.xz += vec2(sin(a), cos(a * 0.83)) * size * 0.9 * age;
    size *= 0.55 + age * (kind < 0.5 ? 3.2 : 2.0);
    alpha = smoothstep(0.0, 0.14, age) * (1.0 - smoothstep(0.4, 1.0, age)) * (kind < 0.5 ? 0.42 : 0.24);
  } else {
    p += aVel * t; p.y -= 4.9 * t * t;
    alpha = 0.68 * (1.0 - smoothstep(0.75, 1.0, age));
  }
  vec4 mvPosition = viewMatrix * vec4(p, 1.0);
  if (kind > 1.5) {
    // streak along the direction of fall
    vec3 v = aVel - vec3(0.0, 9.8 * t, 0.0);
    vec2 d = (mat3(viewMatrix) * v).xy;
    d = length(d) > 0.001 ? normalize(d) : vec2(0.0, -1.0);
    // (the basis keeps the quad's winding, or the drop is culled as a back face)
    mvPosition.xy += (vec2(d.y, -d.x) * corner.x * 0.36 + d * corner.y * (1.0 + 0.45 * length(v))) * size;
  } else mvPosition.xy += corner * size;
  gl_Position = projectionMatrix * mvPosition;
  vUv = uv;
  vSunward = dot((mat3(viewMatrix) * uSun).xy, corner);
  vInfo = vec4(kind, alpha, seed, age);
  #include <fog_vertex>
}`,
      fragmentShader: /* glsl */ `
varying vec2 vUv; varying vec4 vInfo; varying float vSunward;
#include <fog_pars_fragment>
float vpHash(vec2 p) { uvec2 q = uvec2(ivec2(floor(p)) + 1024); uint n = q.x * 1597334677u ^ q.y * 3812015801u; return float(n * 2654435769u) * (1.0 / 4294967295.0); }
float vpNoise(vec2 p) { vec2 i = floor(p), f = p - i; f = f * f * (3.0 - 2.0 * f); return mix(mix(vpHash(i), vpHash(i + vec2(1, 0)), f.x), mix(vpHash(i + vec2(0, 1)), vpHash(i + vec2(1, 1)), f.x), f.y); }
void main() {
  vec2 c = vUv * 2.0 - 1.0;
  float d = length(c), a;
  vec3 col;
  if (vInfo.x < 1.5) {
    float n = vpNoise(c * 2.2 + vInfo.z * 37.0 + vInfo.w * 1.5) * 0.65 + vpNoise(c * 5.0 + vInfo.z * 11.0) * 0.35;
    a = (1.0 - smoothstep(0.25, 1.0, d + (n - 0.5) * 0.75)) * vInfo.y;
    float lit = smoothstep(-0.7, 0.9, vSunward + (n - 0.5));
    vec3 shade = vInfo.x < 0.5 ? vec3(0.22, 0.19, 0.24) : vec3(0.55, 0.45, 0.46);
    vec3 sun = vInfo.x < 0.5 ? vec3(0.95, 0.62, 0.38) : vec3(1.15, 0.86, 0.62);
    col = mix(shade, sun, lit);
  } else {
    a = (1.0 - smoothstep(0.3, 1.0, d)) * vInfo.y;
    col = vec3(1.12, 0.98, 0.84);
  }
  if (a < 0.004) discard;
  gl_FragColor = vec4(col, a);
  #include <fog_fragment>
}`,
    });
    material.name = 'village-particles';
    const mesh = new THREE.Mesh(g, material);
    mesh.name = 'village-particles';
    mesh.frustumCulled = false;
    mesh.renderOrder = 5;
    ctx.root.add(mesh);
    return mesh;
  }
  return { emit, build };
}
