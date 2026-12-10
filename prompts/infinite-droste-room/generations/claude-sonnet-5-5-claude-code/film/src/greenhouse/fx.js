// What moves through the air and what lies beyond the glass: sky and moon, golden fireflies,
// spores lifting off the keys, shafts of moonlight and mist in the garden.
import * as THREE from 'three';
import { V, col, clock, DUR, NOISE, backdrop, additive } from '../common.js';
import { KB, KEYS } from '../layout.js';
import { random, lerp } from './lib.js';

export const MOON = new THREE.Vector3(0.32, 0.30, -0.9).normalize();
const TAU = '6.2831853';
const T45 = `uTime/${DUR.toFixed(1)}`;

// 0 where a thing at p would be seen over the monitor glass while the camera is arriving at it:
// anything left there at the hand-over would vanish with the room.
const CLEAR = /* glsl */ `
float glassClear(vec3 p){
  vec3 d = p - cameraPosition;
  if (d.z >= -1e-4) return 1.0;
  float s = (0.11 - cameraPosition.z)/d.z;
  if (s < 1.0) return 1.0;
  vec3 h = cameraPosition + d*s;
  float over = smoothstep(4.9, 4.2, abs(h.x))*smoothstep(0.4, 1.05, h.y)*smoothstep(6.5, 5.75, h.y);
  float near = 1.0 - smoothstep(6.4, 11.0, distance(cameraPosition, vec3(0.0, 3.4, 0.0)));
  return 1.0 - over*near;
}`;

// The nearer woods are drawn per pixel, so their edge stays crisp: round crowns and pointed firs.
const WOODS = `
uniform sampler2D uSky;
float firs(float az, float n, float seed){
  float x = az*n, i = floor(x), top = 0.0;
  for (int k = -1; k <= 1; k++) {
    float c = i + float(k);
    float r = fract(sin(c*91.7 + seed)*43758.5), r2 = fract(sin(c*47.3 + seed)*24634.6);
    float dx = abs(x - c - 0.2 - 0.6*r2)/(0.55 + 0.5*r);
    if (r > 0.45) top = max(top, (0.25 + 0.75*r2)*max(0.0, 1.0 - dx));
  }
  return top;
}`;

function sky(scene, T) {
  const m = backdrop(scene, `
    vec2 st = vec2(atan(d.x, -d.z)/${TAU} + 0.5, asin(clamp(d.y, -1.0, 1.0))/3.14159265 + 0.5);
    c = textureLod(uSky, st, 0.0).rgb;
    float az = atan(d.x, -d.z);
    if (d.y < 0.16 && d.y > -0.12) {
      float ragged = fbm(vec3(az*140.0, d.y*190.0, 2.0)) - 0.5;
      float edge = -0.035 + (fbm(vec3(az*13.0, 5.0, 0.0)) - 0.5)*0.12 + firs(az, 23.0, 3.0)*0.085 + ragged*(0.018 + firs(az, 61.0, 9.0)*0.02);
      float wood = smoothstep(edge + 0.0012, edge - 0.0012, d.y);
      vec3 leaf = vec3(0.003, 0.012, 0.014)*(0.55 + 1.4*smoothstep(0.35, 0.75, fbm(vec3(az*90.0, d.y*120.0, 7.0))));
      leaf += vec3(0.02, 0.07, 0.085)*smoothstep(0.016, 0.0, edge - d.y);       // moonlight along the crowns
      leaf += vec3(0.014, 0.05, 0.06)*smoothstep(0.02, -0.11, d.y - edge + 0.05); // mist pooled below
      c = mix(c, leaf, wood*smoothstep(-0.12, -0.08, d.y));
    }
    vec3 moon = normalize(vec3(0.32, 0.30, -0.9));
    float m = dot(d, moon);
    if (m > 0.99) {
      vec3 mx = normalize(cross(moon, vec3(0.0, 1.0, 0.0))), my = cross(mx, moon);
      vec2 q = vec2(dot(d, mx), dot(d, my))/0.027;
      float r = length(q);
      float limb = sqrt(max(0.0, 1.0 - r*r));
      float mare = smoothstep(0.44, 0.64, fbm(vec3(q*2.1 + 4.0, 1.0)));
      float grain = fbm(vec3(q*9.0, 3.0));
      float ray = pow(vnoise(vec3(q*5.0 + 11.0, 2.0)), 6.0);
      vec3 face = vec3(0.90, 0.96, 1.0)*(0.5 + 0.5*limb)*(1.0 - 0.38*mare)*(0.72 + 0.56*grain) + ray*0.35;
      c = mix(c, face*1.7, smoothstep(1.0, 0.94, r));
      c += vec3(0.20, 0.32, 0.45)*exp(-max(r - 1.0, 0.0)*2.2)*step(1.0, r)*0.45;
    }`, WOODS);
  m.material.uniforms.uSky = { value: T.sky.map };
  // drawn after everything solid, so it is shaded only where the sky actually shows
  m.material.depthTest = true;
  m.renderOrder = 10;
}

/** Billboards that move in the vertex shader. `move` sets p, a (opacity) and size from the attributes. */
function swarm(scene, items, move, frag, order = 6) {
  const g = new THREE.InstancedBufferGeometry();
  const quad = new THREE.PlaneGeometry(1, 1);
  g.index = quad.index;
  g.setAttribute('position', quad.attributes.position);
  g.setAttribute('uv', quad.attributes.uv);
  for (const [name, size] of [['iBase', 3], ['iAmp', 3], ['iPrm', 4], ['iColor', 3], ['iTrail', 1]]) {
    const data = new Float32Array(items.length * size);
    items.forEach((it, i) => { const v = it[name]; if (size === 1) data[i] = v; else data.set(v, i * size); });
    g.setAttribute(name, new THREE.InstancedBufferAttribute(data, size));
  }
  g.instanceCount = items.length;
  const mat = additive(new THREE.ShaderMaterial({
    uniforms: { uTime: clock },
    vertexShader: `attribute vec3 iBase, iAmp, iColor; attribute vec4 iPrm; attribute float iTrail; uniform float uTime;
      varying vec2 vUv; varying vec3 vC; varying float vA, vT;
      ${CLEAR}
      void main(){ vUv = uv; vC = iColor; vT = iTrail; vec3 p; float a, size;
        ${move}
        vA = a*glassClear(p)*smoothstep(0.7, 2.6, distance(cameraPosition, p));
        vec4 mv = viewMatrix*vec4(p, 1.0);
        mv.xy += position.xy*size;
        gl_Position = projectionMatrix*mv; }`,
    fragmentShader: `varying vec2 vUv; varying vec3 vC; varying float vA, vT;
      void main(){ float d = length(vUv - 0.5)*2.0; ${frag} }`,
  }));
  const m = new THREE.Mesh(g, mat);
  m.frustumCulled = false;
  m.renderOrder = order;
  scene.add(m);
}

function fireflies(scene) {
  const R = random(1207);
  const items = [];
  // where they gather: [centre, half extent, how many]
  const places = [
    [[0, 3.2, 4.2], [7.5, 2.6, 2.4], 44], [[-6.6, 4.4, 0.8], [2.4, 2.6, 2.0], 36], [[6.8, 3.6, 0.8], [2.6, 2.4, 2.2], 40],
    [[0, 6.9, -1.2], [8.0, 1.6, 2.0], 34], [[-12.5, 1.5, -2.0], [4.5, 6.0, 3.5], 52], [[12.5, 1.0, -2.0], [4.5, 6.0, 3.5], 52],
    [[14.6, -5.6, 4.4], [4.6, 1.8, 4.0], 46], [[0, 11.0, -3.0], [18.0, 3.5, 4.0], 60], [[0, -3.6, 2.0], [9.0, 2.2, 3.2], 40],
    [[-13.0, -4.5, 6.0], [4.5, 3.0, 5.0], 36], [[0, 1.0, -13.0], [26.0, 5.0, 3.0], 60],
  ];
  const golds = ['#ffc23a', '#ffd45a', '#ffab24', '#e8e058', '#c8f46a'];
  for (const [c, e, n] of places) {
    for (let i = 0; i < n; i++) {
      const base = [c[0] + R(-e[0], e[0]), c[1] + R(-e[1], e[1]), c[2] + R(-e[2], e[2])];
      const amp = [R(0.2, 0.75), R(0.15, 0.5), R(0.2, 0.7)];
      const size = R() < 0.1 ? R(0.34, 0.5) : R(0.14, 0.28);
      const prm = [R(0, 6.28), 1 + R.int(4), 5 + R.int(22), size];
      const tint = col(R.pick(golds), R(1.1, 2.6));
      const tail = R() < 0.55 ? 6 : 1;
      for (let k = 0; k < tail; k++) items.push({ iBase: base, iAmp: amp, iPrm: prm, iColor: [tint.r, tint.g, tint.b], iTrail: k });
    }
  }
  swarm(scene, items, `
    float t = ${T45}*${TAU} - iTrail*0.022;
    p = iBase + iAmp*vec3(
      sin(t*(iPrm.y*3.0) + iPrm.x) + 0.35*sin(t*(iPrm.y*8.0) + iPrm.x*2.7),
      sin(t*(iPrm.y*4.0) + iPrm.x*2.1) + 0.30*sin(t*(iPrm.y*11.0) + iPrm.x),
      cos(t*(iPrm.y*3.0) + iPrm.x*1.7) + 0.35*cos(t*(iPrm.y*7.0) + iPrm.x*4.0));
    float blink = 0.22 + 0.78*pow(0.5 + 0.5*sin(${T45}*${TAU}*iPrm.z + iPrm.x*3.0), 2.0);
    a = blink*(1.0 - iTrail/6.2)*(iTrail > 0.5 ? 0.55 : 1.0);
    size = iPrm.w*(iTrail > 0.5 ? 0.55 - iTrail*0.065 : 1.0);`,
  `float core = vT > 0.5 ? 0.0 : smoothstep(0.30, 0.06, d);
   float halo = pow(max(0.0, 1.0 - d), 3.0);
   gl_FragColor = vec4(vC*(core*3.2 + halo*0.9) + vec3(0.9)*core*core, vA*clamp(core + halo, 0.0, 1.0));`);
}

/** Spores lifting off the keys and the moss, swelling gold then fading out. */
function spores(scene) {
  const R = random(88);
  const items = [];
  const colors = ['#ffc84a', '#ffd878', '#ffb030', '#62ffd8', '#ffe6a0'];
  const add = (base, drift, cycles, size, tint) => items.push({ iBase: base, iAmp: drift, iPrm: [R(), cycles, R(0.6, 2.2), size], iColor: [tint.r, tint.g, tint.b], iTrail: 0 });
  for (let i = 0; i < 340; i++) {
    const k = R.pick(KEYS);
    const big = R() < 0.07;
    add([k.x + R(-0.45, 0.45) * k.w, KB.caseTop + 0.2, k.z + R(-0.45, 0.45) * k.d], [R(-0.9, 0.9), R(0.8, 4.4), R(-0.5, 0.7)], 2 + R.int(5), big ? R(0.1, 0.17) : R(0.026, 0.065), col(R.pick(colors), R(1.1, 2.8)));
  }
  // slow dust of spores through the whole house
  for (let i = 0; i < 900; i++) {
    add([R(-17, 17), R(-7, 11), R(-7, 9)], [R(-1.2, 1.2), R(0.6, 2.8), R(-0.8, 0.8)], 1 + R.int(3), R(0.022, 0.06), col(R.pick(colors), R(0.5, 1.6)));
  }
  swarm(scene, items, `
    float u = fract(${T45}*iPrm.y + iPrm.x);
    float w = u*${TAU}*iPrm.z + iPrm.x*40.0;
    p = iBase + vec3(iAmp.x*u + sin(w)*0.22*u, iAmp.y*u, iAmp.z*u + cos(w)*0.18*u);
    a = smoothstep(0.0, 0.1, u)*smoothstep(1.0, 0.5, u)*(0.7 + 0.3*sin(w*3.0));
    size = iPrm.w*(1.0 + 0.6*u);`,
  `float k = pow(max(0.0, 1.0 - d), 1.8);
   gl_FragColor = vec4(vC*(0.7 + 1.8*k), vA*k);`);
}

/** A slanting beam of moonlight with slow-moving texture in it. */
function shaft(scene, from, len, width, strength, seed) {
  const mat = additive(new THREE.ShaderMaterial({
    uniforms: { uTime: clock, uFrom: { value: from }, uDir: { value: MOON.clone().negate() }, uLen: { value: len }, uW: { value: width }, uK: { value: strength }, uSeed: { value: seed } },
    side: THREE.DoubleSide,
    vertexShader: `uniform vec3 uFrom, uDir; uniform float uLen, uW; varying vec2 vUv; varying vec3 vW;
      void main(){ vUv = uv;
        vec3 at = uFrom + uDir*uLen*(1.0 - uv.y);
        vec3 side = normalize(cross(uDir, cameraPosition - at));
        vec3 w = at + side*(uv.x - 0.5)*uW*(1.0 + (1.0 - uv.y)*0.9);
        vW = w;
        gl_Position = projectionMatrix*viewMatrix*vec4(w, 1.0); }`,
    fragmentShader: `uniform float uTime, uK, uSeed; varying vec2 vUv; varying vec3 vW;
      ${NOISE}
      ${CLEAR}
      void main(){
        float edge = pow(max(0.0, sin(vUv.x*3.14159265)), 2.2);
        float along = smoothstep(0.0, 0.45, vUv.y)*smoothstep(1.0, 0.82, vUv.y);
        float ph = ${T45}*${TAU};
        float streak = 0.45 + 0.9*vnoise(vec3(vUv.x*7.0 + uSeed + sin(ph*2.0)*0.6, vUv.x*19.0 + cos(ph*3.0)*0.4, uSeed));
        float a = edge*along*streak*uK*glassClear(vW)*smoothstep(2.0, 9.0, distance(cameraPosition, vW));
        gl_FragColor = vec4(0.30, 0.55, 0.80, a);
      }`,
  }));
  const m = new THREE.Mesh(new THREE.PlaneGeometry(1, 1, 1, 12), mat);
  m.frustumCulled = false;
  m.renderOrder = 5;
  scene.add(m);
}

/** Low banks of mist lying in the garden beyond the glass. */
function mist(scene) {
  const R = random(5);
  for (const [z, y, h, k] of [[-10.6, -2.4, 5.5, 0.20], [-15, 0.2, 8, 0.15], [-21, 2.0, 11, 0.12]]) {
    const mat = additive(new THREE.ShaderMaterial({
      uniforms: { uTime: clock, uK: { value: k }, uSeed: { value: R(0, 20) } },
      vertexShader: `varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix*modelViewMatrix*vec4(position, 1.0); }`,
      fragmentShader: `varying vec2 vUv; uniform float uTime, uK, uSeed;
        ${NOISE}
        void main(){
          float ph = ${T45}*${TAU};
          vec3 q = vec3(vUv.x*14.0 + uSeed + sin(ph)*0.8, vUv.y*4.0 + cos(ph*2.0)*0.2, cos(ph)*0.8);
          float n = vnoise(q)*0.65 + vnoise(q*2.7 + 5.0)*0.35;
          float a = smoothstep(0.35, 0.75, n)*smoothstep(0.0, 0.3, vUv.y)*smoothstep(1.0, 0.45, vUv.y)*smoothstep(0.0, 0.15, vUv.x)*smoothstep(1.0, 0.85, vUv.x);
          gl_FragColor = vec4(0.12, 0.30, 0.34, a*uK*3.0);
        }`,
    }));
    const m = new THREE.Mesh(new THREE.PlaneGeometry(90, h), mat);
    m.position.set(0, y, z);
    m.renderOrder = 0;
    scene.add(m);
  }
}

export function buildAir(scene, T) {
  sky(scene, T);
  mist(scene);
  for (const [x, y, len, w, k, s] of [[15, 15.5, 22, 3.2, 0.075, 1], [10.5, 17, 25, 1.8, 0.065, 7], [20, 13, 20, 4.5, 0.05, 13], [-6.5, 16.5, 21, 2.2, 0.045, 23], [-14, 15, 23, 3.6, 0.05, 31]]) {
    shaft(scene, V(x, y, -8.6), len, w, k, s);
  }
  fireflies(scene);
  spores(scene);
}
