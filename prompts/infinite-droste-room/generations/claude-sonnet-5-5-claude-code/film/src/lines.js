// Anti-aliased screen-space lines for the blueprint reality and glowing edges.
import * as THREE from 'three';
import { clock, resolution, additive, PI2, DUR } from './common.js';

export class LineBatch {
  constructor() { this.a = []; this.b = []; this.c = []; this.w = []; }

  seg(p, q, color, width = 0.012) {
    this.a.push(p.x, p.y, p.z);
    this.b.push(q.x, q.y, q.z);
    this.c.push(color.r, color.g, color.b);
    this.w.push(width);
  }

  poly(pts, color, width, closed = false) {
    for (let i = 0; i < pts.length - 1; i++) this.seg(pts[i], pts[i + 1], color, width);
    if (closed) this.seg(pts[pts.length - 1], pts[0], color, width);
  }

  circle(c, r, color, width, axis = 'y', n = 48, a0 = 0, a1 = PI2) {
    const pts = [];
    for (let i = 0; i <= n; i++) {
      const a = a0 + ((a1 - a0) * i) / n, u = Math.cos(a) * r, v = Math.sin(a) * r;
      pts.push(axis === 'y' ? new THREE.Vector3(c.x + u, c.y, c.z + v)
        : axis === 'z' ? new THREE.Vector3(c.x + u, c.y + v, c.z)
          : new THREE.Vector3(c.x, c.y + u, c.z + v));
    }
    this.poly(pts, color, width);
  }

  box(c, s, color, width, quat) {
    const P = [];
    for (let i = 0; i < 8; i++) {
      const v = new THREE.Vector3((i & 1 ? 1 : -1) * s[0] / 2, (i & 2 ? 1 : -1) * s[1] / 2, (i & 4 ? 1 : -1) * s[2] / 2);
      if (quat) v.applyQuaternion(quat);
      P.push(v.add(c));
    }
    for (const [i, j] of [[0, 1], [2, 3], [4, 5], [6, 7], [0, 2], [1, 3], [4, 6], [5, 7], [0, 4], [1, 5], [2, 6], [3, 7]]) this.seg(P[i], P[j], color, width);
  }

  /** wave: brightness rings that travel out from the screen, whole cycles per loop. */
  build(parent, { wave = 1, cycles = 30, minPx = 1.25, maxPx = 4.5, glow = 1, depthTest = true } = {}) {
    const g = new THREE.InstancedBufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute([0, -1, 0, 1, -1, 0, 1, 1, 0, 0, 1, 0], 3));
    g.setIndex([0, 1, 2, 0, 2, 3]);
    g.setAttribute('iA', new THREE.InstancedBufferAttribute(new Float32Array(this.a), 3));
    g.setAttribute('iB', new THREE.InstancedBufferAttribute(new Float32Array(this.b), 3));
    g.setAttribute('iC', new THREE.InstancedBufferAttribute(new Float32Array(this.c), 3));
    g.setAttribute('iW', new THREE.InstancedBufferAttribute(new Float32Array(this.w), 1));
    g.instanceCount = this.w.length;
    const mat = additive(new THREE.ShaderMaterial({
      depthTest,
      side: THREE.DoubleSide,
      uniforms: { uTime: clock, uRes: resolution, uWave: { value: wave }, uCycles: { value: cycles }, uMin: { value: minPx }, uMax: { value: maxPx }, uGlow: { value: glow } },
      vertexShader: `attribute vec3 iA, iB, iC; attribute float iW;
        uniform vec2 uRes; uniform float uTime, uWave, uCycles, uMin, uMax;
        varying vec3 vC; varying float vD, vHalf, vWave;
        void main(){
          vec4 a = modelViewMatrix * vec4(iA,1.0), b = modelViewMatrix * vec4(iB,1.0);
          float nz = -projectionMatrix[3][2] / (projectionMatrix[2][2] - 1.0);
          if (a.z > -nz && b.z > -nz) { gl_Position = vec4(2.0,2.0,2.0,1.0); return; }
          if (a.z > -nz) a.xyz = mix(a.xyz, b.xyz, (-nz - a.z) / (b.z - a.z));
          if (b.z > -nz) b.xyz = mix(b.xyz, a.xyz, (-nz - b.z) / (a.z - b.z));
          vec4 ca = projectionMatrix * a, cb = projectionMatrix * b;
          vec2 sa = ca.xy / ca.w * uRes * 0.5, sb = cb.xy / cb.w * uRes * 0.5;
          vec2 dir = sb - sa; dir = length(dir) > 1e-4 ? normalize(dir) : vec2(1.0, 0.0);
          vec2 n = vec2(-dir.y, dir.x);
          float depth = -mix(a.z, b.z, position.x);
          float k = uRes.y / 1080.0;
          float want = iW * uRes.y * 0.5 * projectionMatrix[1][1] / depth;
          float px = clamp(want, uMin*k, uMax*k);
          float ext = px*0.5 + 1.0;
          vec4 c = mix(ca, cb, position.x);
          c.xy += (n * position.y * ext + dir * (position.x*2.0 - 1.0) * px*0.4) / (uRes*0.5) * c.w;
          vD = position.y * ext; vHalf = px*0.5 + 0.1*max(k - 1.0, 0.0);
          vec3 w = (modelMatrix * vec4(mix(iA, iB, position.x), 1.0)).xyz;
          float ph = fract(length(w - vec3(0.0,3.4,0.0))*0.09 - uTime*uCycles/${DUR.toFixed(1)});
          vWave = uWave * pow(max(0.0, 1.0 - abs(ph - 0.5)*5.0), 2.0);
          // very thin lines dim instead of dropping out
          vC = iC * clamp(want / (uMin*k), 0.45, 1.0);
          gl_Position = c;
        }`,
      fragmentShader: `varying vec3 vC; varying float vD, vHalf, vWave; uniform float uGlow;
        void main(){ float a = 1.0 - smoothstep(vHalf - 0.6, vHalf + 0.8, abs(vD));
          gl_FragColor = vec4(vC * uGlow * (1.0 + 1.9*vWave), a); }`,
    }));
    const m = new THREE.Mesh(g, mat);
    m.frustumCulled = false;
    m.renderOrder = 3;
    parent.add(m);
    return m;
  }
}
