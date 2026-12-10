// Deep space around the desk: nebulae, a banded ringed giant and an endless glass sea, painted
// once into a cube map; the stars are drawn live so they stay sharp.
import * as THREE from 'three';
import { backdrop, col, V, rng, resolution } from '../common.js';

// the same value noise as everywhere else, but read from a lattice: spelled out in sums, this shader
// holds a hundred octave stacks and the Windows shader compiler takes minutes over it
const LATTICE = 128;
function noiseLattice() {
  const R = rng(1203), data = new Uint8Array(LATTICE ** 3);
  for (let i = 0; i < data.length; i++) data[i] = Math.floor(R() * 256);
  const tex = new THREE.Data3DTexture(data, LATTICE, LATTICE, LATTICE);
  tex.format = THREE.RedFormat;
  tex.minFilter = tex.magFilter = THREE.LinearFilter;
  tex.wrapS = tex.wrapT = tex.wrapR = THREE.RepeatWrapping;
  tex.unpackAlignment = 1;
  tex.needsUpdate = true;
  return tex;
}

const SKY = /* glsl */ `
  uniform highp sampler3D uNoise;
  float vnoise(vec3 x){ vec3 i = floor(x), f = fract(x); f = f*f*(3.0 - 2.0*f); return textureLod(uNoise, (i + f + 0.5)/${LATTICE}.0, 0.0).r; }
  float fbm(vec3 p){ float a = 0.5, s = 0.0; for (int i = 0; i < 5; i++){ s += a*vnoise(p); p = p*2.03 + vec3(11.7, 3.1, 5.9); a *= 0.5; } return s; }
  const float H0 = -0.135; // the glass horizon

  void cloud(vec3 d, vec3 at, float size, vec3 deep, vec3 hot, vec3 edge, float seed, inout vec3 c, inout float clear){
    float m = exp(-pow(length((d - normalize(at))*vec3(1.0, 1.35, 1.0))/size, 2.0));
    if (m < 0.006) return;
    vec3 q = d*4.4 + seed;
    vec3 w = vec3(fbm(q), fbm(q + 5.2), fbm(q + 9.1)) - 0.5;
    float body = fbm(q*1.35 + w*3.4) + (fbm(q*7.0 + w*5.0) - 0.5)*0.22;
    float dens = smoothstep(0.36, 0.76, body)*m;
    float fil = pow(clamp(1.0 - abs(fbm(q*2.4 + w*4.2)*2.0 - 1.0), 0.0, 1.0), 9.0);
    vec3 glow = mix(deep, hot, smoothstep(0.47, 0.70, body))*dens*1.9 + edge*fil*m*smoothstep(0.36, 0.62, body)*0.55;
    // columns of cold dust standing in front of the glow, lit along their edges
    float pil = fbm(vec3(d.x*12.0, d.y*5.5, d.z*12.0) + w*3.6 + seed*2.0) + (fbm(d*46.0 + seed) - 0.5)*0.16;
    float dark = smoothstep(0.50, 0.57, pil)*smoothstep(0.02, 0.2, m);
    float rim = smoothstep(0.455, 0.502, pil)*(1.0 - smoothstep(0.502, 0.545, pil))*m;
    c = c*(1.0 - 0.72*dark) + glow*(1.0 - 0.9*dark) + edge*rim*smoothstep(0.3, 0.7, body)*1.5;
    clear *= 1.0 - 0.9*dark;
  }

  vec4 above(vec3 d){
    vec3 c = mix(vec3(0.0030, 0.0042, 0.0115), vec3(0.0012, 0.0012, 0.0048), smoothstep(-0.05, 0.55, d.y));
    float clear = 1.0;
    c += vec3(0.014, 0.006, 0.026)*smoothstep(0.46, 0.8, fbm(d*2.3 + 3.0));
    // the galaxy's band, cut by dust lanes
    float lat = dot(d, normalize(vec3(0.214, 0.965, 0.136))) + (fbm(d*3.4) - 0.5)*0.14;
    float band = exp(-lat*lat/0.014);
    float grain = fbm(d*26.0);
    float lanes = smoothstep(0.45, 0.60, fbm(d*9.0 + fbm(d*5.0)*2.6) + (fbm(d*40.0) - 0.5)*0.2)*exp(-lat*lat/0.006);
    c += mix(vec3(0.016, 0.019, 0.042), vec3(0.075, 0.052, 0.037), exp(-lat*lat/0.0035))*band*(0.2 + 2.2*grain*grain)*(1.0 - 0.85*lanes);
    c += vec3(0.55, 0.6, 0.75)*pow(vnoise(d*430.0), 16.0)*band*(1.0 - lanes);
    clear *= 1.0 - 0.75*lanes;

    cloud(d, vec3(-0.52, 0.04, -0.85), 0.34, vec3(0.085, 0.014, 0.030), vec3(0.30, 0.125, 0.038), vec3(0.42, 0.17, 0.07), 1.7, c, clear);
    cloud(d, vec3(0.57, -0.07, -0.82), 0.33, vec3(0.006, 0.034, 0.070), vec3(0.028, 0.17, 0.19), vec3(0.10, 0.28, 0.40), 8.3, c, clear);
    cloud(d, vec3(-0.12, 0.30, -0.95), 0.24, vec3(0.030, 0.012, 0.062), vec3(0.11, 0.055, 0.17), vec3(0.17, 0.12, 0.34), 4.1, c, clear);
    cloud(d, vec3(0.70, 0.35, 0.60), 0.55, vec3(0.04, 0.012, 0.05), vec3(0.16, 0.07, 0.13), vec3(0.2, 0.12, 0.2), 12.0, c, clear);
    cloud(d, vec3(-0.80, 0.10, 0.55), 0.55, vec3(0.006, 0.03, 0.06), vec3(0.04, 0.13, 0.17), vec3(0.08, 0.2, 0.3), 21.0, c, clear);

    // the ringed giant
    vec3 pc = normalize(vec3(0.425, 0.108, -0.898));
    if (dot(d, pc) > 0.9) {
      vec3 px = normalize(cross(pc, vec3(0.0, 1.0, 0.0))), py = cross(px, pc);
      vec2 q = vec2(dot(d, px), dot(d, py))/0.074;
      vec3 L = normalize(vec3(-0.80, 0.30, 0.42));
      vec3 rn = normalize(vec3(0.30, 0.90, 0.32));
      vec3 rp = vec3(q, -(rn.x*q.x + rn.y*q.y)/rn.z);
      float rr = length(rp), r2 = dot(q, q);
      if (r2 < 1.0) {
        vec3 n = vec3(q, sqrt(1.0 - r2));
        float lt = dot(n, rn);
        float sw = fbm(n*3.2 + 11.0);
        float b = fbm(vec3(lt*9.0 + sw*1.3, 3.0, 1.0));
        float fine = fbm(vec3(lt*42.0 + sw*5.0, fbm(n*9.0)*1.6, 2.0));
        vec3 surf = mix(vec3(0.16, 0.065, 0.032), vec3(0.62, 0.43, 0.24), smoothstep(0.34, 0.66, b));
        surf = mix(surf, vec3(0.30, 0.40, 0.55), smoothstep(0.5, 0.95, abs(lt))*0.8);
        surf *= 0.72 + 0.62*fine;
        float lit = smoothstep(-0.12, 0.55, dot(n, L));
        float t = -dot(rn, n)/dot(rn, L);
        float shadowed = t > 0.0 ? smoothstep(1.34, 1.42, length(n + L*t))*(1.0 - smoothstep(2.2, 2.3, length(n + L*t))) : 0.0;
        vec3 pl = surf*lit*(1.0 - 0.72*shadowed)*(0.55 + 0.45*n.z) + vec3(0.0012, 0.002, 0.006);
        pl += vec3(0.10, 0.26, 0.60)*pow(1.0 - n.z, 3.0)*smoothstep(-0.2, 0.4, dot(n, L));
        float aaw = smoothstep(1.0, 0.975, r2);
        c = mix(c, pl, aaw);
        clear *= 1.0 - aaw;
      } else {
        c += vec3(0.05, 0.14, 0.38)*exp(-(sqrt(r2) - 1.0)*22.0)*smoothstep(-0.3, 0.5, dot(normalize(vec3(q, 0.0)), L));
      }
      if (rr > 1.34 && rr < 2.32 && (rp.z > 0.0 || r2 >= 1.0)) {
        float fine = vnoise(vec3(rr*60.0, 1.0, 1.0))*0.6 + vnoise(vec3(rr*17.0, 5.0, 1.0))*0.4;
        float a = smoothstep(1.34, 1.42, rr)*smoothstep(2.32, 2.2, rr)*smoothstep(0.22, 0.6, fine)*(1.0 - 0.85*smoothstep(0.035, 0.015, abs(rr - 1.9)));
        float bd = dot(rp, L), disc = bd*bd - (dot(rp, rp) - 1.0);
        float shade = disc > 0.0 && -bd + sqrt(disc) > 0.0 ? 0.12 : 1.0;
        vec3 ring = mix(vec3(0.20, 0.13, 0.085), vec3(0.52, 0.45, 0.36), fine)*shade;
        c = mix(c, ring, a*0.92);
        clear *= 1.0 - a;
      }
    }
    // air glowing along the horizon
    float up = max(d.y - H0, 0.0);
    c += vec3(0.030, 0.070, 0.165)*exp(-up*30.0) + vec3(0.11, 0.075, 0.050)*exp(-up*120.0)*(0.4 + fbm(vec3(d.x*6.0, d.z*6.0, 2.0)));
    return vec4(c, clear);
  }

  vec4 sky(vec3 d){
    // below the horizon, a still sea of glass: the sky again, broken by long shallow swells
    float s = H0 - d.y;
    vec2 p = d.xz/(abs(s) + 0.012);
    vec3 look = d;
    if (s > 0.0) {
      vec2 rip = vec2(fbm(vec3(p.x*1.3, p.y*2.2, 1.0)), fbm(vec3(p.x*1.3, p.y*2.2, 9.0))) - 0.5;
      float calm = smoothstep(0.0, 0.18, s);
      look = normalize(vec3(d.x + rip.x*0.07*calm, 2.0*H0 - d.y + rip.y*0.06*calm, d.z));
      look.y = max(look.y, H0);
    }
    vec4 up = above(look); // once only: the whole sky is inlined wherever it is called
    if (s <= 0.0) return up;
    float fres = 0.10 + 0.62*pow(1.0 - clamp(s*1.7, 0.0, 1.0), 3.0);
    vec3 c = vec3(0.0010, 0.0022, 0.0062) + up.rgb*fres*vec3(0.72, 0.84, 1.0);
    // facet seams in the glass, running away to the horizon
    vec2 g = p*0.55 + vec2(fbm(vec3(p*0.35, 4.0)), fbm(vec3(p*0.35, 8.0)))*1.4;
    float seam = pow(clamp(1.0 - abs(fbm(vec3(g, 2.0))*2.0 - 1.0), 0.0, 1.0), 26.0);
    float seam2 = pow(clamp(1.0 - abs(fbm(vec3(g.yx*1.9, 6.0))*2.0 - 1.0), 0.0, 1.0), 40.0);
    float fade = smoothstep(0.012, 0.10, s)*(1.0 - smoothstep(0.35, 0.8, s)*0.6);
    c += mix(vec3(0.03, 0.12, 0.22), vec3(0.20, 0.10, 0.22), smoothstep(0.35, 0.65, fbm(vec3(p*0.2, 1.0))))*(seam*0.75 + seam2*0.4)*fade;
    c += vec3(0.05, 0.10, 0.20)*exp(-s*60.0);
    return vec4(c, up.a*fres*0.5);
  }`;

const LAMPS = [
  // direction, [width, height], colour, strength: the softboxes the crystal and metal mirror
  [[-8, 9, 8], [5.5, 4], '#ffd9a8', 4.2],
  [[10, 3, 2.5], [1.0, 13], '#9fccff', 6.0],
  [[-10, 1.5, -5], [0.7, 11], '#ff8fc4', 4.0],
  [[6, -2.5, 6.5], [6, 0.8], '#6fffe0', 2.6],
  [[-4, -1.2, 10], [7, 0.35], '#fff2d8', 3.5],
  [[1, 12, 1], [8, 2], '#c9b8ff', 1.8],
  [[4, 5, 9], [1.2, 1.2], '#ffffff', 9],
  [[-7, 3, 3], [0.5, 0.5], '#ffffff', 22],
  [[8, 8, -4], [0.6, 0.6], '#ffe0b0', 22],
  [[-2, 7, -9], [0.8, 0.8], '#b0d0ff', 16],
  [[9, 1, 8], [0.35, 3], '#ffffff', 10],
  [[-9, -2, 7], [3, 0.3], '#ffc27a', 8],
  [[2, 2, 11], [0.45, 0.45], '#ffffff', 18],
];

function cube(renderer, size, scene) {
  const target = new THREE.WebGLCubeRenderTarget(size, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter });
  new THREE.CubeCamera(0.5, 100, target).update(renderer, scene);
  return target.texture;
}

/** Paints the sky and the studio, hangs the backdrop, and returns the maps the materials use. */
export function makeSky(renderer, scene, large) {
  const paint = new THREE.Scene();
  const noise = noiseLattice();
  const ball = new THREE.Mesh(new THREE.SphereGeometry(40, 48, 24), new THREE.ShaderMaterial({
    uniforms: { uNoise: { value: noise } }, side: THREE.BackSide, depthWrite: false,
    vertexShader: 'varying vec3 vDir; void main(){ vDir = position; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.0); }',
    fragmentShader: `varying vec3 vDir; ${SKY} void main(){ gl_FragColor = sky(normalize(vDir)); }`,
  }));
  ball.frustumCulled = false;
  paint.add(ball);
  const sky = cube(renderer, large ? 1536 : 768, paint);
  noise.dispose();

  const studio = new THREE.Scene();
  studio.add(new THREE.Mesh(new THREE.SphereGeometry(40, 48, 24), new THREE.ShaderMaterial({
    uniforms: { uSky: { value: sky } }, side: THREE.BackSide, depthWrite: false,
    vertexShader: ball.material.vertexShader,
    // lifted well above the real sky, so that facets have something to flash with
    fragmentShader: 'varying vec3 vDir; uniform samplerCube uSky; void main(){ vec3 d = normalize(vDir); gl_FragColor = vec4(textureLod(uSky, d, 1.0).rgb*2.4 + vec3(0.004, 0.006, 0.016), 1.0); }',
  })));
  for (const [dir, [w, h], color, k] of LAMPS) {
    // soft-edged: a flat facet shows a hard softbox as a bright rectangle stuck on the stone
    const panel = new THREE.Mesh(new THREE.PlaneGeometry(w * 1.5, h * 1.5), new THREE.ShaderMaterial({
      uniforms: { uColor: { value: col(color, k) } }, side: THREE.DoubleSide, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.0); }',
      fragmentShader: 'varying vec2 vUv; uniform vec3 uColor; void main(){ vec2 q = abs(vUv*2.0 - 1.0); gl_FragColor = vec4(uColor*pow(max(0.0, 1.0 - q.x*q.x), 2.0)*pow(max(0.0, 1.0 - q.y*q.y), 2.0)*1.25, 1.0); }',
    }));
    panel.position.copy(V(...dir).normalize().multiplyScalar(20));
    panel.lookAt(0, 0, 0);
    studio.add(panel);
  }
  const studioMap = cube(renderer, 512, studio);
  const pm = new THREE.PMREMGenerator(renderer);
  const env = pm.fromCubemap(studioMap).texture;
  pm.dispose();

  const dome = backdrop(scene, /* glsl */ `
    vec4 base = textureLod(uSky, d, 0.0);
    c = base.rgb;
    float seaside = smoothstep(-0.131, -0.139, d.y);
    vec3 st = field(d, 95.0, 0.20, 2.4, 1.0) + field(d, 210.0, 0.28, 1.1, 5.0) + field(d, 430.0, 0.34, 0.55, 9.0);
    if (seaside > 0.0) {
      vec3 m = normalize(vec3(d.x + 0.004*sin(d.y*420.0), -0.27 - d.y, d.z));
      st = mix(st, field(m, 95.0, 0.20, 1.6, 1.0) + field(m, 210.0, 0.28, 0.8, 5.0), seaside);
    }
    c += st*base.a;
    float ph = uTime/45.0*6.2831853;
    for (int i = 0; i < 9; i++) {
      vec3 s = SPIKES[i].xyz;
      if (dot(d, s) < 0.992) continue;
      vec3 sx = normalize(cross(s, vec3(0.0, 1.0, 0.0))), sy = cross(sx, s);
      vec2 q = vec2(dot(d - s, sx), dot(d - s, sy))*1000.0;
      float k = SPIKES[i].w*(0.85 + 0.15*sin(ph*(9.0 + float(i)*2.0) + float(i)));
      float core = exp(-dot(q, q)/1.4)*7.0 + exp(-length(q)/4.5)*0.16;
      float rays = exp(-abs(q.y)/0.55)*exp(-abs(q.x)/(11.0*k)) + exp(-abs(q.x)/0.55)*exp(-abs(q.y)/(11.0*k));
      vec3 tint = mix(vec3(0.62, 0.76, 1.0), vec3(1.0, 0.80, 0.55), fract(float(i)*0.618));
      c += tint*(core + rays*1.1)*k*base.a;
    }`, /* glsl */ `
    uniform samplerCube uSky; uniform vec2 uRes;
    const vec4 SPIKES[9] = vec4[9](
      vec4(-0.3907, 0.1564, -0.9072, 1.5), vec4(0.2164, 0.1908, -0.9575, 0.8), vec4(-0.5150, -0.0349, -0.8565, 0.6),
      vec4(0.5300, 0.2250, -0.8176, 0.7), vec4(-0.1736, 0.0872, -0.9810, 0.45), vec4(0.4540, -0.0698, -0.8883, 0.55),
      vec4(-0.4226, 0.2756, -0.8634, 0.7), vec4(0.0872, 0.2924, -0.9523, 0.55), vec4(-0.2419, -0.0105, -0.9702, 0.35));
    vec3 h3(vec3 p){ p = fract(p*vec3(0.1031, 0.1030, 0.0973)); p += dot(p, p.yxz + 33.33); return fract((p.xxy + p.yxx)*p.zyx); }
    vec3 field(vec3 d, float scale, float keep, float gain, float seed){
      vec3 p = d*scale, id = floor(p);
      float px = max(length(fwidth(d))*max(uRes.y/1080.0, 1.0)*scale*0.62, 0.025);
      vec3 h = h3(id + seed);
      if (h.x > keep) return vec3(0.0);
      vec3 q = p - id - (0.22 + 0.56*h3(id + seed + 17.0));
      q -= d*dot(q, d);
      float core = exp(-dot(q, q)/(px*px));
      float tw = 0.72 + 0.28*sin(uTime/45.0*6.2831853*(7.0 + floor(h.y*19.0)) + h.z*6.2831853);
      vec3 tint = mix(vec3(0.58, 0.74, 1.0), vec3(1.0, 0.76, 0.48), h.y*h.y*h.y + 0.15);
      return tint*core*gain*(0.12 + 1.5*h.z*h.z*h.z)*tw*clamp(0.16/px, 0.25, 1.0);
    }`);
  dome.material.uniforms.uSky = { value: sky };
  dome.material.uniforms.uRes = resolution;
  return { sky, studio: studioMap, env };
}
