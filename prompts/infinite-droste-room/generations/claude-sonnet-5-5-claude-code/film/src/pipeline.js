// Draws the nest from the deepest reality outward, gives each its own depth of field,
// then applies bloom, tone mapping and the lens once to the finished frame.
import * as THREE from 'three';
import { resolution, clock, DUR } from './common.js';
import { SCREEN, screenZ } from './layout.js';
import { pose, stateAt, switchTau, LEVELS } from './timeline.js';

// rooms are nested until the next window is only a few pixels wide
export const DEPTH = 5;
const SMALLEST = 7;
// the ripple's ink is that of the room just left: prism, walnut, blueprint, marble, greenhouse
const INK = ['#ffc47a', '#ffa53c', '#3f8bff', '#ffcc66', '#3affb4'];

const VERT = `varying vec2 vUv; void main(){ vUv = position.xy*0.5+0.5; gl_Position = vec4(position.xy, 0.0, 1.0); }`;
const pass = (uniforms, fragmentShader, extra = {}) => new THREE.ShaderMaterial({
  uniforms, vertexShader: VERT, fragmentShader: 'varying vec2 vUv;\n' + fragmentShader, depthTest: false, depthWrite: false, ...extra,
});

export class Pipeline {
  constructor(renderer, levels) {
    this.renderer = renderer;
    this.levels = levels;
    this.cameras = Array.from({ length: DEPTH + 1 }, () => new THREE.PerspectiveCamera());
    this.rects = Array.from({ length: DEPTH + 1 }, () => new THREE.Vector4());
    this.sampleStep = 1.0;
    this.override = null; // used by the seam check to force the outer reality

    this.quadScene = new THREE.Scene();
    this.quadCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
    const tri = new THREE.BufferGeometry();
    tri.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3));
    this.quad = new THREE.Mesh(tri, null);
    this.quad.frustumCulled = false;
    this.quadScene.add(this.quad);

    this.dof = pass({
      tColor: { value: null }, tDepth: { value: null }, uTexel: { value: new THREE.Vector2() },
      uNear: { value: 0.1 }, uFar: { value: 100 }, uFocus: { value: 10 }, uAperture: { value: 8 }, uMax: { value: 12 }, uStep: { value: 1 }, uExposure: { value: 1 },
    }, `
      uniform sampler2D tColor, tDepth; uniform vec2 uTexel; uniform float uNear, uFar, uFocus, uAperture, uMax, uStep, uExposure;
      float dist(vec2 uv){ float d = texture2D(tDepth, uv).x; return uNear*uFar / (uFar - d*(uFar - uNear)); }
      float coc(float z){ return min(uMax, abs(1.0 - uFocus/z) * uAperture); }
      void main(){
        vec4 c = texture2D(tColor, vUv);
        if (c.a < 0.5) { gl_FragColor = vec4(c.rgb*uExposure, 1.0); return; }
        float z = dist(vUv), size = coc(z), tot = 1.0, radius = uStep;
        vec3 color = c.rgb;
        float ang = 0.0;
        for (int i = 0; i < 160; i++) {
          if (radius >= uMax) break;
          vec2 tc = vUv + vec2(cos(ang), sin(ang)) * uTexel * radius;
          vec4 s = texture2D(tColor, tc);
          float sz = dist(tc), ss = coc(sz);
          if (sz > z) ss = clamp(ss, 0.0, size*2.0);
          float m = smoothstep(radius - 0.5, radius + 0.5, ss) * step(0.5, s.a);
          color += mix(color/tot, s.rgb, m);
          tot += 1.0;
          radius += uStep/radius * 1.15;
          ang += 2.39996323;
        }
        gl_FragColor = vec4(color/tot*uExposure, 1.0);
      }`);

    this.down = pass({ tMap: { value: null }, uTexel: { value: new THREE.Vector2() }, uThreshold: { value: 0 } }, `
      uniform sampler2D tMap; uniform vec2 uTexel; uniform float uThreshold;
      vec3 s(float x, float y){ return texture2D(tMap, vUv + uTexel*vec2(x,y)).rgb; }
      void main(){
        vec3 c = s(0.0,0.0)*0.125 + (s(-2.0,2.0)+s(2.0,2.0)+s(-2.0,-2.0)+s(2.0,-2.0))*0.03125
          + (s(0.0,2.0)+s(-2.0,0.0)+s(2.0,0.0)+s(0.0,-2.0))*0.0625 + (s(-1.0,1.0)+s(1.0,1.0)+s(-1.0,-1.0)+s(1.0,-1.0))*0.125;
        c = clamp(c, 0.0, 60.0);
        if (uThreshold > 0.0) { float l = max(c.r, max(c.g, c.b)); float soft = clamp(l - uThreshold + 0.4, 0.0, 0.8); soft = soft*soft/1.6; c *= max(soft, l - uThreshold)/max(l, 1e-4); }
        gl_FragColor = vec4(c, 1.0);
      }`);

    this.up = pass({ tMap: { value: null }, uTexel: { value: new THREE.Vector2() } }, `
      uniform sampler2D tMap; uniform vec2 uTexel;
      vec3 s(float x, float y){ return texture2D(tMap, vUv + uTexel*vec2(x,y)).rgb; }
      void main(){
        vec3 c = s(0.0,0.0)*4.0 + (s(-1.0,0.0)+s(1.0,0.0)+s(0.0,-1.0)+s(0.0,1.0))*2.0 + s(-1.0,-1.0)+s(1.0,-1.0)+s(-1.0,1.0)+s(1.0,1.0);
        gl_FragColor = vec4(c/16.0, 1.0);
      }`, { blending: THREE.AdditiveBlending, transparent: true });

    this.final = pass({
      tMap: { value: null }, tBloom: { value: null }, uRes: resolution, uSweep: { value: 0 }, uSweepPos: { value: 0 }, uAberr: { value: 0 }, uFrame: { value: 0 },
      uWave: { value: 0 }, uWaveAmp: { value: 0 }, uWaveColor: { value: new THREE.Color() },
    }, `
      uniform sampler2D tMap, tBloom; uniform vec2 uRes; uniform float uSweep, uSweepPos, uAberr, uFrame, uWave, uWaveAmp; uniform vec3 uWaveColor;
      float tone(vec2 uv){ float l = dot(texture2D(tMap, uv).rgb, vec3(0.3,0.6,0.1)); return sqrt(l/(1.0+l)); }
      vec3 aces(vec3 v){
        const mat3 i = mat3(0.59719,0.07600,0.02840, 0.35458,0.90834,0.13383, 0.04823,0.01566,0.83777);
        const mat3 o = mat3(1.60475,-0.10208,-0.00327, -0.53108,1.10813,-0.07276, -0.07367,-0.00605,1.07602);
        v = i*(v/0.6); vec3 a = v*(v+0.0245786)-0.000090537; vec3 b = v*(0.983729*v+0.4329510)+0.238081;
        return clamp(o*(a/b), 0.0, 1.0);
      }
      void main(){
        vec2 d = vUv - 0.5;
        vec2 off = d * dot(d,d) * (0.004 + uAberr);
        vec3 c = vec3(texture2D(tMap, vUv + off).r, texture2D(tMap, vUv).g, texture2D(tMap, vUv - off).b);
        vec3 bloom = texture2D(tBloom, vUv).rgb;
        c += bloom * 0.14;
        // hand-off ripple: the new room's edges are traced in the old room's ink as it spreads out
        if (uWaveAmp > 0.001) {
          float rd = length(d*vec2(1.7778, 1.0));
          float band = exp(-pow((rd - uWave)*5.5, 2.0)) * uWaveAmp;
          vec2 e = 1.6/uRes * max(1.0, uRes.y/1080.0);
          float edge = clamp(length(vec2(tone(vUv+vec2(e.x,0.0)) - tone(vUv-vec2(e.x,0.0)), tone(vUv+vec2(0.0,e.y)) - tone(vUv-vec2(0.0,e.y))))*5.0, 0.0, 1.0);
          c = mix(c, c*0.55 + uWaveColor*(edge*1.5 + 0.008), band*0.85);
        }
        // reflections that slide across the lens as it meets the glass
        float s = vUv.x*0.8 + vUv.y*0.5;
        float g = exp(-pow((s - uSweepPos)*7.0, 2.0)) + 0.5*exp(-pow((s - uSweepPos + 0.24)*18.0, 2.0)) + 0.25*exp(-pow((s - uSweepPos - 0.17)*40.0, 2.0));
        c += (vec3(0.55,0.72,1.0)*0.09 + bloom*0.25) * g * uSweep;
        c *= 1.0 - 0.42*smoothstep(0.28, 0.95, length(d*vec2(1.0, 0.8))*1.35);
        c = aces(c);
        c = mix(c*12.92, 1.055*pow(c, vec3(1.0/2.4)) - 0.055, step(0.0031308, c));
        vec2 px = floor(vUv*uRes);
        float n = fract(sin(dot(px + mod(uFrame, 97.0)*vec2(17.0, 31.0), vec2(12.9898, 78.233))) * 43758.5453);
        c += (n - 0.5) * 0.017;
        gl_FragColor = vec4(c, 1.0);
      }`);

    this.targets = [];
  }

  setSize(w, h) {
    this.w = w; this.h = h;
    resolution.value.set(w, h);
    this.renderer.setSize(w, h, false);
    this.targets.forEach((t) => t.dispose());
    this.targets = [];
    const rt = (tw, th, opts = {}) => {
      const t = new THREE.WebGLRenderTarget(tw, th, { type: THREE.HalfFloatType, depthBuffer: false, ...opts });
      this.targets.push(t);
      return t;
    };
    // one multisampled buffer for drawing; two that take turns holding the finished rooms
    this.rtScene = rt(w, h, { depthBuffer: true, samples: 4, depthTexture: new THREE.DepthTexture(w, h) });
    this.rtOut = [rt(w, h), rt(w, h)];
    this.mips = [];
    let mw = w, mh = h;
    for (let i = 0; i < 6; i++) {
      mw = Math.max(2, mw >> 1); mh = Math.max(2, mh >> 1);
      this.mips.push(rt(mw, mh));
    }
  }

  draw(material, target) {
    this.quad.material = material;
    this.renderer.setRenderTarget(target);
    this.renderer.render(this.quadScene, this.quadCam);
  }

  /** Pixel box of the monitor glass as seen by `camera`, clipped to `parent`. */
  windowRect(camera, parent, out) {
    const v = new THREE.Vector3();
    let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
    for (let i = 0; i <= 16; i++) {
      for (const sy of [-1, 1]) {
        const x = (i / 16 - 0.5) * (SCREEN.w + 0.1);
        v.set(x, SCREEN.cy + sy * (SCREEN.h / 2 + 0.05), screenZ(x)).applyMatrix4(camera.matrixWorldInverse);
        if (v.z > -camera.near) return out.copy(parent);
        v.applyMatrix4(camera.projectionMatrix);
        const px = (v.x * 0.5 + 0.5) * this.w, py = (v.y * 0.5 + 0.5) * this.h;
        x0 = Math.min(x0, px); x1 = Math.max(x1, px); y0 = Math.min(y0, py); y1 = Math.max(y1, py);
      }
    }
    // too small to matter: judged on the glass itself, so it does not depend on which room is outermost
    if (x1 - x0 < SMALLEST * (this.h / 1080)) return out.set(0, 0, 0, 0);
    const pad = 24;
    const ax = Math.max(parent.x, Math.floor(x0 - pad)), ay = Math.max(parent.y, Math.floor(y0 - pad));
    const bx = Math.min(parent.x + parent.z, Math.ceil(x1 + pad)), by = Math.min(parent.y + parent.w, Math.ceil(y1 + pad));
    return out.set(ax, ay, Math.max(0, bx - ax), Math.max(0, by - ay));
  }

  render(t) {
    const T = ((t % DUR) + DUR) % DUR;
    clock.value = T;
    let { tau, level } = stateAt(T);
    if (this.override !== null) level = this.override;
    const r = this.renderer;
    const infos = [];
    let depth = 0;
    this.rects[0].set(0, 0, this.w, this.h);
    infos[0] = pose(this.cameras[0], tau, level);
    for (let m = 1; m <= DEPTH; m++) {
      this.windowRect(this.cameras[m - 1], this.rects[m - 1], this.rects[m]);
      if (this.rects[m].z < 1 || this.rects[m].w < 1) break;
      infos[m] = pose(this.cameras[m], tau, level + m);
      depth = m;
    }

    const k = this.h / 1080;
    for (let m = depth; m >= 0; m--) {
      const lv = this.levels[(level + m) % LEVELS];
      const u = lv.screen.material.uniforms;
      u.uHas.value = m < depth ? 1 : 0;
      u.tMap.value = m < depth ? this.rtOut[(m + 1) % 2].texture : null;
      u.uExp.value = lv.exposure;
      u.uOverlay.value = THREE.MathUtils.smoothstep(switchTau(level + m) - tau, 0.0, 0.2);
      lv.update?.(T);
      const rect = this.rects[m];
      const out = this.rtOut[m % 2];
      for (const target of [this.rtScene, out]) {
        target.scissor.copy(rect);
        target.scissorTest = true;
      }
      r.setRenderTarget(this.rtScene);
      r.setClearColor(0x000000, 1);
      r.clear();
      r.render(lv.scene, this.cameras[m]);
      const d = this.dof.uniforms;
      d.tColor.value = this.rtScene.texture;
      d.tDepth.value = this.rtScene.depthTexture;
      d.uTexel.value.set(1 / this.w, 1 / this.h);
      d.uNear.value = this.cameras[m].near;
      d.uFar.value = this.cameras[m].far;
      d.uFocus.value = infos[m].focus;
      // a reality stays razor sharp while it is inside a monitor; blur fades in once we are in it
      d.uAperture.value = infos[m].aperture * k * THREE.MathUtils.smoothstep(tau - switchTau(level + m - 1), 0.02, 0.45);
      d.uMax.value = 11 * k;
      d.uStep.value = this.sampleStep;
      d.uExposure.value = lv.exposure;
      this.draw(this.dof, out);
    }

    // bloom
    let src = this.rtOut[0];
    for (let i = 0; i < this.mips.length; i++) {
      this.down.uniforms.tMap.value = src.texture;
      this.down.uniforms.uTexel.value.set(1 / src.width, 1 / src.height);
      this.down.uniforms.uThreshold.value = i === 0 ? 0.85 : 0;
      this.draw(this.down, this.mips[i]);
      src = this.mips[i];
    }
    r.autoClear = false;
    for (let i = this.mips.length - 1; i > 0; i--) {
      this.up.uniforms.tMap.value = this.mips[i].texture;
      this.up.uniforms.uTexel.value.set(1 / this.mips[i].width, 1 / this.mips[i].height);
      this.draw(this.up, this.mips[i - 1]);
    }
    r.autoClear = true;

    // lens: keyed to distance from the nearest pass through the glass
    let near = 9;
    for (let n = -1; n <= LEVELS; n++) {
      const x = tau - switchTau(n);
      if (Math.abs(x) < Math.abs(near)) near = x;
    }
    const W = 0.085;
    const bump = Math.abs(near) < W ? Math.cos((near / W) * (Math.PI / 2)) ** 2 : 0;
    const f = this.final.uniforms;
    f.tMap.value = this.rtOut[0].texture;
    f.tBloom.value = this.mips[0].texture;
    f.uSweep.value = bump;
    f.uSweepPos.value = 0.65 + (near / W) * 0.75;
    f.uAberr.value = bump * 0.022;
    f.uFrame.value = Math.floor(T * 60 + 1e-6);
    // `level` rooms have been passed; the last pass drives the ripple
    const since = tau - switchTau(level - 1);
    const w = since / 0.24;
    f.uWave.value = w * 1.3;
    f.uWaveAmp.value = w > 0 && w < 1 ? THREE.MathUtils.smoothstep(w, 0, 0.22) * (1 - THREE.MathUtils.smoothstep(w, 0.55, 1)) : 0;
    f.uWaveColor.value.set(INK[level % LEVELS]);
    this.draw(this.final, null);
    return { tau, level, depth };
  }
}
