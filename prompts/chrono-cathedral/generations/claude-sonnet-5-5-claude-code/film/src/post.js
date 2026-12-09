// HDR finishing: multi-level bloom, a cool anamorphic streak, lens dispersion,
// filmic tonemap, vignette and grain seeded by film time.
import * as THREE from 'three';

const LEVELS = 6;

const VERT = /* glsl */ `
varying vec2 vUv;
void main(){ vUv = position.xy * 0.5 + 0.5; gl_Position = vec4(position.xy, 0.0, 1.0); }
`;

const HEAD = /* glsl */ `
varying vec2 vUv;
layout(location = 0) out highp vec4 fragColor;
`;

const COPY = HEAD + /* glsl */ `
uniform sampler2D tMap;
void main(){ fragColor = texture(tMap, vUv); }
`;

const DOWN = HEAD + /* glsl */ `
uniform sampler2D tMap;
uniform vec2 uTexel;
uniform float uThreshold;
vec3 tap(float x, float y){ return texture(tMap, vUv + uTexel * vec2(x, y)).rgb; }
void main(){
  vec3 c = tap(0.0, 0.0) * 0.125;
  c += (tap(-1.0, -1.0) + tap(1.0, -1.0) + tap(-1.0, 1.0) + tap(1.0, 1.0)) * 0.125;
  c += (tap(-2.0, 0.0) + tap(2.0, 0.0) + tap(0.0, -2.0) + tap(0.0, 2.0)) * 0.0625;
  c += (tap(-2.0, -2.0) + tap(2.0, -2.0) + tap(-2.0, 2.0) + tap(2.0, 2.0)) * 0.03125;
  if (uThreshold > 0.0) {
    float l = max(c.r, max(c.g, c.b));
    float soft = clamp(l - uThreshold * 0.5, 0.0, uThreshold);
    soft = soft * soft / (2.0 * uThreshold);
    c *= max(soft, l - uThreshold) / max(l, 1e-4);
  }
  fragColor = vec4(min(c, vec3(40.0)), 1.0);
}
`;

const UP = HEAD + /* glsl */ `
uniform sampler2D tMap;
uniform sampler2D tBase;
uniform vec2 uTexel;
void main(){
  vec3 c = texture(tMap, vUv).rgb * 4.0;
  c += (texture(tMap, vUv + vec2(uTexel.x, 0.0)).rgb + texture(tMap, vUv - vec2(uTexel.x, 0.0)).rgb
      + texture(tMap, vUv + vec2(0.0, uTexel.y)).rgb + texture(tMap, vUv - vec2(0.0, uTexel.y)).rgb) * 2.0;
  c += texture(tMap, vUv + uTexel).rgb + texture(tMap, vUv - uTexel).rgb
     + texture(tMap, vUv + vec2(uTexel.x, -uTexel.y)).rgb + texture(tMap, vUv + vec2(-uTexel.x, uTexel.y)).rgb;
  fragColor = vec4(texture(tBase, vUv).rgb + c / 16.0 * 0.82, 1.0);
}
`;

const STREAK = HEAD + /* glsl */ `
uniform sampler2D tMap;
uniform float uStep;
uniform float uThreshold;
void main(){
  vec3 sum = vec3(0.0);
  float total = 0.0;
  for (int i = -8; i <= 8; i++) {
    float w = exp(-abs(float(i)) * 0.32);
    vec3 c = texture(tMap, vUv + vec2(float(i) * uStep, 0.0)).rgb;
    sum += max(c - uThreshold, 0.0) * w;
    total += w;
  }
  fragColor = vec4(sum / total, 1.0);
}
`;

const FINAL = HEAD + /* glsl */ `
uniform sampler2D tScene;
uniform sampler2D tBloom;
uniform sampler2D tStreak;
uniform vec2 uRes;
uniform float uFlash;
uniform float uSeed;
uniform float uExposure;
const mat3 IN = mat3(0.59719, 0.07600, 0.02840, 0.35458, 0.90834, 0.13383, 0.04823, 0.01566, 0.83777);
const mat3 OUT = mat3(1.60475, -0.10208, -0.00327, -0.53108, 1.10813, -0.07276, -0.07367, -0.00605, 1.07602);
vec3 fit(vec3 v){ return (v * (v + 0.0245786) - 0.000090537) / (v * (0.983729 * v + 0.4329510) + 0.238081); }
float hash(vec2 p){ vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
void main(){
  vec2 d = vUv - 0.5;
  float r2 = dot(d, d);
  float ab = 0.0036 * r2 + uFlash * 0.0048;
  vec3 col = vec3(texture(tScene, vUv - d * ab).r, texture(tScene, vUv).g, texture(tScene, vUv + d * ab).b);
  col += texture(tBloom, vUv).rgb * 0.24;
  col += texture(tStreak, vUv).rgb * vec3(0.30, 0.55, 1.0) * 0.55;
  // rainbow caustics thrown across the lens as a front passes through it
  vec2 p = d * vec2(uRes.x / uRes.y, 1.0) * 9.0;
  float web = pow(1.0 - abs(sin(p.x * 1.7 + sin(p.y * 2.3) * 1.6) * sin(p.y * 1.9 + sin(p.x * 1.3) * 1.9)), 12.0);
  vec3 hue = 0.5 + 0.5 * cos(6.2831853 * (r2 * 2.2 + p.x * 0.05 + vec3(0.0, 0.67, 0.33)));
  col += uFlash * (vec3(0.10, 0.052, 0.012) * (0.2 + r2) + hue * web * 0.16 * (0.15 + 2.2 * r2));
  col *= uExposure;
  col = clamp(OUT * fit(IN * col), 0.0, 1.0);
  col *= 1.0 - 0.42 * smoothstep(0.08, 0.62, r2);
  col = pow(col, vec3(1.0 / 2.2));
  col += (hash(gl_FragCoord.xy + uSeed * 1.37) - 0.5) / 150.0;
  fragColor = vec4(col, 1.0);
}
`;

export class Post {
  constructor(renderer) {
    this.renderer = renderer;
    const tri = new THREE.BufferGeometry();
    tri.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3));
    this.quad = new THREE.Mesh(tri);
    this.quad.frustumCulled = false;
    this.scene = new THREE.Scene();
    this.scene.add(this.quad);
    this.camera = new THREE.OrthographicCamera();
    const mat = (fragmentShader, uniforms) => new THREE.ShaderMaterial({
      glslVersion: THREE.GLSL3, vertexShader: VERT, fragmentShader, uniforms, depthTest: false, depthWrite: false,
    });
    this.copy = mat(COPY, { tMap: { value: null } });
    this.down = mat(DOWN, { tMap: { value: null }, uTexel: { value: new THREE.Vector2() }, uThreshold: { value: 0 } });
    this.up = mat(UP, { tMap: { value: null }, tBase: { value: null }, uTexel: { value: new THREE.Vector2() } });
    this.streak = mat(STREAK, { tMap: { value: null }, uStep: { value: 0.004 }, uThreshold: { value: 1.6 } });
    this.final = mat(FINAL, {
      tScene: { value: null }, tBloom: { value: null }, tStreak: { value: null },
      uRes: { value: new THREE.Vector2() }, uFlash: { value: 0 }, uSeed: { value: 0 }, uExposure: { value: 1.18 },
    });
    const target = (opts = {}) => new THREE.WebGLRenderTarget(4, 4, {
      type: THREE.HalfFloatType, depthBuffer: false, ...opts,
    });
    this.back = target({ depthBuffer: true });
    this.main = target({ depthBuffer: true, samples: 4 });
    this.mips = Array.from({ length: LEVELS }, () => target());
    this.ups = Array.from({ length: LEVELS - 1 }, () => target());
    this.streaks = [target(), target()];
  }

  setSize(w, h) {
    this.back.setSize(w, h);
    this.main.setSize(w, h);
    let mw = w, mh = h;
    for (let i = 0; i < LEVELS; i++) {
      mw = Math.max(2, mw >> 1);
      mh = Math.max(2, mh >> 1);
      this.mips[i].setSize(mw, mh);
      if (i < LEVELS - 1) this.ups[i].setSize(mw, mh);
    }
    this.streaks.forEach((t) => t.setSize(Math.max(2, w >> 2), Math.max(2, h >> 2)));
    this.final.uniforms.uRes.value.set(w, h);
  }

  draw(material, target) {
    this.quad.material = material;
    this.renderer.setRenderTarget(target);
    this.renderer.render(this.scene, this.camera);
  }

  blit(texture, target) {
    this.copy.uniforms.tMap.value = texture;
    this.draw(this.copy, target);
  }

  finish(flash, seed, exposure = 1.18) {
    let src = this.main;
    for (let i = 0; i < LEVELS; i++) {
      this.down.uniforms.tMap.value = src.texture;
      this.down.uniforms.uTexel.value.set(1 / src.width, 1 / src.height);
      this.down.uniforms.uThreshold.value = i === 0 ? 1.0 : 0;
      this.draw(this.down, this.mips[i]);
      src = this.mips[i];
    }
    let low = this.mips[LEVELS - 1];
    for (let i = LEVELS - 2; i >= 0; i--) {
      this.up.uniforms.tMap.value = low.texture;
      this.up.uniforms.tBase.value = this.mips[i].texture;
      this.up.uniforms.uTexel.value.set(1 / low.width, 1 / low.height);
      this.draw(this.up, this.ups[i]);
      low = this.ups[i];
    }
    this.streak.uniforms.tMap.value = this.mips[1].texture;
    this.streak.uniforms.uStep.value = 0.0045;
    this.streak.uniforms.uThreshold.value = 1.4;
    this.draw(this.streak, this.streaks[0]);
    this.streak.uniforms.tMap.value = this.streaks[0].texture;
    this.streak.uniforms.uStep.value = 0.0007;
    this.streak.uniforms.uThreshold.value = 0;
    this.draw(this.streak, this.streaks[1]);
    const u = this.final.uniforms;
    u.tScene.value = this.main.texture;
    u.tBloom.value = this.ups[0].texture;
    u.tStreak.value = this.streaks[1].texture;
    u.uFlash.value = flash;
    u.uSeed.value = seed;
    u.uExposure.value = exposure;
    this.draw(this.final, null);
  }
}
