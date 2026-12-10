// Light thrown about by the cut stones: caustics and spectra lying on the desk, faint shafts in
// the air and star-shaped glints. Everything in the air is gone before the camera takes the glass.
import * as THREE from 'three';
import { V, col, mesh, additive, clock, DUR } from '../common.js';
import { DESK, LAMP, MUG, SCREEN } from '../layout.js';

const SPECTRUM = /* glsl */ `
  vec3 spectrum(float x){
    return clamp(vec3(1.0 - smoothstep(0.30, 0.52, x) + smoothstep(0.86, 1.0, x)*0.45,
      smoothstep(0.10, 0.34, x)*(1.0 - smoothstep(0.62, 0.82, x)),
      smoothstep(0.50, 0.72, x)), 0.0, 1.0);
  }`;

// air effects fade as the camera nears the monitor, so nothing pops at the hand-over
const NEAR = `smoothstep(6.6, 11.0, distance(cameraPosition, vec3(0.0, ${SCREEN.cy.toFixed(2)}, 0.0)))`;

function deskLight(scene) {
  const w = DESK.x1 - DESK.x0, d = DESK.z1 - DESK.z0;
  const mat = additive(new THREE.ShaderMaterial({
    uniforms: { uTime: clock },
    vertexShader: 'varying vec3 vW; void main(){ vec4 w = modelMatrix*vec4(position,1.0); vW = w.xyz; gl_Position = projectionMatrix*viewMatrix*w; }',
    fragmentShader: `varying vec3 vW; uniform float uTime; ${SPECTRUM}
      vec2 h2(vec2 p){ vec3 q = fract(vec3(p.xyx)*vec3(0.1031, 0.1030, 0.0973)); q += dot(q, q.yzx + 33.33); return fract((q.xx + q.yz)*q.zy); }
      float h1(float x){ return fract(sin(x*127.1)*43758.5453); }
      float n1(float x){ float i = floor(x), f = fract(x); return mix(h1(i), h1(i + 1.0), f*f*(3.0 - 2.0*f)); }
      // bright net where the cells of a slowly rolling surface meet
      float net(vec2 p, float ph){
        p += 0.45*vec2(sin(p.y*1.3 + ph*3.0), cos(p.x*1.1 - ph*2.0));
        vec2 i = floor(p), f = fract(p);
        float d1 = 8.0, d2 = 8.0;
        for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) {
          vec2 g = vec2(x, y), h = h2(i + g);
          vec2 o = 0.5 + 0.34*sin(ph*(4.0 + floor(h*4.0)) + h*6.2831853);
          float d = length(g + o - f);
          if (d < d1) { d2 = d1; d1 = d; } else if (d < d2) d2 = d;
        }
        return pow(1.0 - smoothstep(0.0, 0.30, d2 - d1), 3.0);
      }
      float pool(vec2 p, vec2 at, vec2 r){ vec2 q = (p - at)/r; return exp(-dot(q, q)*1.6); }
      // a spectrum opening from a point: p on the desk, source, mid direction, half angle, reach
      vec3 fan(vec2 p, vec2 from, vec2 dir, float spread, float reach, float ph){
        vec2 q = p - from; float r = length(q);
        if (r < 0.05 || r > reach) return vec3(0.0);
        dir = normalize(dir);
        float a = atan(dir.x*q.y - dir.y*q.x, dot(dir, q));
        float x = a/spread*0.5 + 0.5;
        if (x < 0.0 || x > 1.0) return vec3(0.0);
        float streak = 0.35 + 0.65*n1(x*38.0 + sin(ph*5.0)*1.5)*n1(x*91.0 - cos(ph*4.0)*2.0)*1.8;
        float body = smoothstep(0.0, 0.14, x)*smoothstep(1.0, 0.86, x)*smoothstep(0.05, 0.5, r)*pow(1.0 - r/reach, 1.1);
        return spectrum(1.0 - x)*body*streak;
      }
      void main(){
        vec2 p = vW.xz;
        float ph = uTime/${DUR.toFixed(1)}*6.2831853;
        float mug = pool(p, vec2(${(MUG.x + 0.1).toFixed(2)}, ${(MUG.z + 0.55).toFixed(2)}), vec2(1.55, 1.25));
        float orb = pool(p, vec2(2.7, 1.25), vec2(0.95, 0.75));
        float lampPool = pool(p, vec2(${LAMP.aim.x.toFixed(2)} - 2.2, ${LAMP.aim.z.toFixed(2)}), vec2(2.6, 1.9));
        float mouse = pool(p, vec2(3.9, 4.5), vec2(1.1, 0.7));
        float base = pool(p, vec2(0.0, 0.35), vec2(2.6, 0.9));
        float bowl = pool(p, vec2(6.4, 4.0), vec2(1.2, 0.9)) + pool(p, vec2(6.0, 0.1), vec2(1.2, 0.9));
        float strength = mug*1.0 + orb*0.9 + lampPool*0.35 + mouse*0.45 + base*0.35 + bowl*0.6;
        vec3 c = vec3(0.0);
        if (strength > 0.012) {
          vec2 q = p*2.7;
          vec3 k = vec3(net(q + vec2(0.035, 0.0), ph), net(q, ph), net(q - vec2(0.035, 0.0), ph));
          vec3 tone = (vec3(1.0, 0.68, 0.30)*(mug + lampPool + bowl*0.5) + vec3(0.65, 0.82, 1.0)*(orb + base) + vec3(0.4, 0.65, 1.0)*mouse + vec3(0.5, 1.0, 0.8)*bowl*0.5)/max(0.001, mug + orb + lampPool + mouse + base + bowl);
          c += k*tone*strength*0.3 + tone*strength*0.014;
        }
        c += fan(p, vec2(-4.95, 1.5), vec2(-0.45, 1.0), 0.50, 4.6, ph)*0.42;
        c += fan(p, vec2(-3.4, 1.24), vec2(-1.0, 0.45), 0.34, 2.8, ph)*0.55;
        c += fan(p, vec2(2.55, 1.05), vec2(0.85, 1.0), 0.30, 2.6, ph)*0.40;
        c += fan(p, vec2(-1.0, 0.55), vec2(-1.0, 0.75), 0.17, 1.7, ph)*0.30;
        c += fan(p, vec2(5.3, 2.6), vec2(0.5, 1.0), 0.28, 2.7, ph)*0.30;
        c *= 0.75;
      // the white beam that feeds the little prism
        vec2 a = vec2(-3.75, -0.7), b = vec2(-3.1, 1.02), e = b - a;
        float t = clamp(dot(p - a, e)/dot(e, e), 0.0, 1.0);
        c += vec3(1.0, 0.9, 0.75)*exp(-pow(length(p - a - e*t)/0.022, 2.0))*0.45*(0.4 + 0.6*t);
        gl_FragColor = vec4(c, 1.0);
      }`,
  }));
  const m = mesh(scene, new THREE.PlaneGeometry(w - 0.4, d - 0.4), mat, { p: [0, 0.007, (DESK.z0 + DESK.z1) / 2], r: [-Math.PI / 2, 0, 0], cast: false, receive: false });
  m.renderOrder = 1;
}

/** Thin shafts of each colour from the lamp stone down to where its spectrum lands. */
function shafts(scene) {
  const head = LAMP.head.clone().add(V(0.12, -0.55, 0.1));
  const mat = additive(new THREE.ShaderMaterial({
    side: THREE.DoubleSide,
    uniforms: { uTime: clock },
    vertexShader: `attribute vec3 aColor; varying vec2 vUv; varying vec3 vC; varying float vNear;
      void main(){ vUv = uv; vC = aColor; vNear = ${NEAR};
        gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.0); }`,
    fragmentShader: `varying vec2 vUv; varying vec3 vC; varying float vNear; uniform float uTime;
      void main(){
        float ph = uTime/${DUR.toFixed(1)}*6.2831853;
        float across = pow(max(0.0, 1.0 - abs(vUv.x*2.0 - 1.0)), 1.6);
        float shimmer = 0.75 + 0.25*sin(vUv.y*19.0 - ph*14.0 + vUv.x*7.0);
        gl_FragColor = vec4(vC, across*shimmer*smoothstep(0.0, 0.12, vUv.y)*(1.0 - vUv.y*0.75)*vNear*0.11);
      }`,
  }));
  const pos = [], uv = [], color = [], idx = [];
  ['#ff4038', '#ff9a30', '#ffe04a', '#48ff8a', '#40c8ff', '#5a68ff', '#b860ff'].forEach((c, i) => {
    const k = i / 6;
    const end = V(-7.0 + k * 1.9, 0.02, 3.9 + 0.55 * Math.sin(k * Math.PI) + k * 0.2);
    const side = V(0.17, 0, 0.06);
    const n = pos.length / 3;
    for (const p of [head, head, end.clone().add(side), end.clone().sub(side)]) pos.push(p.x, p.y, p.z);
    uv.push(0.45, 0, 0.55, 0, 1, 1, 0, 1);
    const tint = col(c);
    for (let j = 0; j < 4; j++) color.push(tint.r, tint.g, tint.b);
    idx.push(n, n + 1, n + 2, n, n + 2, n + 3);
  });
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setAttribute('aColor', new THREE.Float32BufferAttribute(color, 3));
  g.setIndex(idx);
  const m = mesh(scene, g, mat, { cast: false, receive: false });
  m.renderOrder = 7;
}

/** Four-pointed glints that blink on the best facets. */
function glints(scene) {
  const hw = SCREEN.w / 2 + 0.23, hh = SCREEN.h / 2 + 0.23;
  const at = [
    // x, y, z, size
    [-hw, SCREEN.cy + hh, 0.55, 0.34], [hw, SCREEN.cy + hh, 0.55, 0.26], [hw, SCREEN.cy - hh, 0.55, 0.2], [0.0, SCREEN.cy + hh + 0.72, 0.2, 0.3],
    [-5.32, 4.75, 1.62, 0.55], [-4.7, 4.86, 1.7, 0.28], [MUG.x - 0.5, 1.43, MUG.z + 0.42, 0.2], [MUG.x + 0.4, 0.45, MUG.z + 0.5, 0.15],
    [2.2, 1.02, 1.15, 0.24], [6.75, 1.66, 3.4, 0.24], [6.6, 3.98, -0.9, 0.28], [-7.35, 2.38, 3.02, 0.22], [-3.05, 0.46, 1.5, 0.17],
    [-8.98, -0.02, 5.4, 0.26], [8.98, -0.02, 5.4, 0.26], [-8.1, -1.1, 4.95, 0.2], [1.4, 0.34, -1.2, 0.14],
  ];
  const base = new Float32Array(at.length * 4), phase = new Float32Array(at.length * 2);
  at.forEach(([x, y, z, s], i) => {
    base.set([x, y, z, s], i * 4);
    phase.set([(i * 2.39996) % 6.283, 7 + ((i * 5) % 11)], i * 2);
  });
  const g = new THREE.InstancedBufferGeometry();
  const q = new THREE.PlaneGeometry(1, 1);
  g.index = q.index;
  g.setAttribute('position', q.attributes.position);
  g.setAttribute('uv', q.attributes.uv);
  g.setAttribute('iBase', new THREE.InstancedBufferAttribute(base, 4));
  g.setAttribute('iPhase', new THREE.InstancedBufferAttribute(phase, 2));
  g.instanceCount = at.length;
  const mat = additive(new THREE.ShaderMaterial({
    uniforms: { uTime: clock },
    vertexShader: `attribute vec4 iBase; attribute vec2 iPhase; varying vec2 vUv; varying float vA; uniform float uTime;
      void main(){ vUv = uv*2.0 - 1.0;
        float tw = pow(0.5 + 0.5*sin(uTime/${DUR.toFixed(1)}*6.2831853*iPhase.y + iPhase.x), 5.0);
        vA = (0.18 + 0.82*tw)*${NEAR};
        vec4 mv = viewMatrix*vec4(iBase.xyz, 1.0);
        mv.xy += position.xy*iBase.w*(0.7 + 0.7*tw)*2.0;
        gl_Position = projectionMatrix*mv; }`,
    fragmentShader: `varying vec2 vUv; varying float vA;
      void main(){
        float rays = exp(-abs(vUv.y)*38.0)*pow(max(0.0, 1.0 - abs(vUv.x)), 2.5) + exp(-abs(vUv.x)*38.0)*pow(max(0.0, 1.0 - abs(vUv.y)), 2.5);
        vec2 d = mat2(0.707, -0.707, 0.707, 0.707)*vUv;
        rays += 0.3*(exp(-abs(d.y)*48.0)*pow(max(0.0, 1.0 - abs(d.x)*1.9), 2.0) + exp(-abs(d.x)*48.0)*pow(max(0.0, 1.0 - abs(d.y)*1.9), 2.0));
        float core = exp(-dot(vUv, vUv)*90.0)*2.5 + exp(-dot(vUv, vUv)*14.0)*0.12;
        gl_FragColor = vec4(vec3(1.0, 0.93, 0.84)*(1.0 + core), (rays + core)*vA*0.75);
      }`,
  }));
  const m = new THREE.Mesh(g, mat);
  m.frustumCulled = false;
  m.renderOrder = 8;
  scene.add(m);
}

export function buildLight(scene) {
  deskLight(scene);
  shafts(scene);
  glints(scene);
}
