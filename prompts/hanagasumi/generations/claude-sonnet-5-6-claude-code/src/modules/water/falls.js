// Falling water: the great falls off the island rim, springs out of the cliffs, the islet falls,
// the mountain's tall fall and cascades, with their spray, mist and wet rocks.
import * as THREE from 'three';
import { mergeVertices } from 'three/addons/utils/BufferGeometryUtils.js';
import { GRAVITY, PREMULTIPLIED_FOG, premultiplied } from './util.js';

const lerp = (a, b, t) => a + (b - a) * t;
const NEVER = -10000;
const CLOUD_FADE = -186;

// ---------- sheets ----------
class Sheets {
  constructor(sun) { this.sun = sun; this.pos = []; this.fall = []; this.fade = []; this.style = []; this.idx = []; }
  /** rows: [{c:[x,y,z], tau, width, bulge, alpha}]; dir is the horizontal way the water leaves.
      style: 0 the dense core, 1 the broad soft veil, 2 a torn-off strand, 3 white water on the mountain.
      jag: how far (metres) the columns stagger along dir, so a lip is never a ruled line. */
  add(rows, dir, { cols = 14, fadeY = NEVER, seed = 0, grain = 1, style = 0, jag = 0 } = {}) {
    const perp = [-dir[1], dir[0]];
    const base = this.pos.length / 3;
    // which edge of the column the low sun lights
    const side = (perp[0] * this.sun.x + perp[1] * this.sun.z) / (Math.hypot(this.sun.x, this.sun.z) || 1);
    for (const r of rows) {
      for (let i = 0; i <= cols; i++) {
        const u = (i / cols) * 2 - 1;
        const o = (u * r.width) / 2;
        // the sheet bellies out and its edge strands wander as they fall
        const b = (1 - u * u) * r.bulge + Math.sin(u * 7.3 + seed * 3.1) * r.bulge * 0.22 + (Math.sin(u * 9.1 + seed * 5.3) + Math.sin(u * 4.3 + seed * 2.2)) * 0.5 * jag;
        this.pos.push(r.c[0] + perp[0] * o + dir[0] * b, r.c[1], r.c[2] + perp[1] * o + dir[1] * b);
        this.fall.push(o * grain + seed * 13.7, r.tau, u, r.alpha);
        this.fade.push(fadeY);
        this.style.push(style, side);
      }
    }
    const w = cols + 1;
    for (let j = 0; j + 1 < rows.length; j++) for (let i = 0; i < cols; i++) {
      const a = base + j * w + i, b = a + 1, c = a + w + 1, d = a + w;
      this.idx.push(a, d, c, a, c, b);
    }
  }
  build() {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(this.pos, 3));
    g.setAttribute('aFall', new THREE.Float32BufferAttribute(this.fall, 4));
    g.setAttribute('aFade', new THREE.Float32BufferAttribute(this.fade, 1));
    g.setAttribute('aStyle', new THREE.Float32BufferAttribute(this.style, 2));
    g.setIndex(this.idx);
    g.computeBoundingSphere();
    return g;
  }
}

function sheetMaterial(ctx, tex) {
  return new THREE.ShaderMaterial({
    uniforms: { ...THREE.UniformsUtils.clone(THREE.UniformsLib.fog), uFoam: { value: tex.foam }, uTime: ctx.uniforms.uTime, uSun: { value: ctx.env.sunDirection } },
    fog: true, depthWrite: false, side: THREE.DoubleSide, ...premultiplied,
    vertexShader: /* glsl */ `
attribute vec4 aFall; attribute float aFade; attribute vec2 aStyle; uniform float uTime; uniform sampler2D uFoam;
varying vec4 vFall; varying vec3 vW; varying float vFade; varying vec2 vStyle;
#include <fog_pars_vertex>
void main(){
  vFall=aFall; vFade=aFade; vStyle=aStyle;
  vec3 p=position;
  float t = max(aFall.y, 0.0);
  float n = textureLod(uFoam, vec2(aFall.x*0.06, (aFall.y - uTime)*0.3), 2.0).a - 0.5;
  p.x += n * min(t, 3.0) * 0.55; p.z += n * min(t, 3.0) * 0.55;
  vec4 w=modelMatrix*vec4(p,1.0); vW=w.xyz;
  vec4 mvPosition=viewMatrix*w; gl_Position=projectionMatrix*mvPosition;
  #include <fog_vertex>
}`,
    fragmentShader: /* glsl */ `
uniform sampler2D uFoam; uniform float uTime; uniform vec3 uSun;
varying vec4 vFall; varying vec3 vW; varying float vFade; varying vec2 vStyle;
#include <fog_pars_fragment>
void main(){
  float lat=vFall.x, tau=vFall.y, u=vFall.z;
  float veil = step(0.5, vStyle.x) * step(vStyle.x, 1.5), rough = step(2.5, vStyle.x);
  float q = tau - uTime;   // patterns keyed to flight time accelerate as they fall
  float w = texture2D(uFoam, vec2(lat*0.031, q*0.19)).a - 0.5;
  float a = texture2D(uFoam, vec2(lat*0.047 + w*0.10, q*0.21)).b;
  float b = texture2D(uFoam, vec2(lat*0.139 + w*0.17 + 0.31, q*0.57)).b;
  float c = texture2D(uFoam, vec2(lat*0.33 + 0.67, q*1.45)).r;
  // great clumps of water that fall as one: what the fall is made of when seen from far off
  float g = texture2D(uFoam, vec2(lat*0.052 + w*0.30, q*0.34 + 0.17)).a;
  // turbulence: heads of water bursting ahead of one another, each trailing a tail
  float h = texture2D(uFoam, vec2(lat*0.115 + w*0.55 + 0.21, q*0.92)).a;
  float dens = a*0.50 + b*0.33 + c*0.17;
  float breakup = max(smoothstep(0.1, 3.6, tau), rough * smoothstep(0.0, 1.3, tau) * 0.55);
  float cover = smoothstep(0.21 + breakup*0.19, 0.52 + breakup*0.12, dens + (1.0-abs(u))*0.20 - 0.035 + (g - 0.5)*0.55*breakup);
  float alpha = mix(0.93, cover, smoothstep(0.03, 0.9, tau));
  // the veil is soft broken masses hung about the column, never hard strings
  alpha = mix(alpha, smoothstep(0.22, 0.70, g*0.62 + dens*0.38 + (1.0-abs(u))*0.24 - 0.10) * smoothstep(0.1, 1.3, tau), veil);
  float torn = abs(u) + (b-0.5)*0.6 + (g-0.5)*1.0*breakup + rough*(c - 0.5)*0.55;
  alpha *= smoothstep(1.0, 0.60 - 0.26*breakup - 0.18*rough, torn);
  alpha *= mix(1.0, 0.35 + 0.65*smoothstep(0.24, 0.58, h), breakup * (1.0 - veil*0.6));
  alpha *= smoothstep(vFade, vFade+74.0, vW.y);
  alpha *= smoothstep(-0.55, 0.04, tau) * vFall.w;
  if (alpha < 0.004) discard;
  vec3 V = normalize(cameraPosition - vW);
  float back = pow(max(dot(-V, uSun), 0.0), 5.0);
  vec3 lit = mix(vec3(0.44,0.55,0.88), vec3(1.22,1.02,0.94), smoothstep(0.30,0.70,dens));
  lit += vec3(1.05,0.55,0.22) * (0.20 + back*1.25) * smoothstep(0.42,0.82,b);
  // glassy green where it curls over the lip
  vec3 glass = mix(vec3(0.20,0.27,0.44), vec3(0.74,0.73,0.89), smoothstep(0.40,0.74,a));
  vec3 col = mix(glass, lit, smoothstep(0.02, 0.48, tau));
  col *= mix(0.80, 1.14, smoothstep(0.34, 0.72, b));   // strands: brighter cores, shaded gaps
  // round it like a column: gold on the sunward flank, violet in the lee, and the clumps light and dark
  float round_ = smoothstep(-0.85, 0.85, u*vStyle.y + (g - 0.5)*1.6);
  col *= mix(vec3(0.62,0.64,0.90), vec3(1.20,1.07,0.95), mix(0.5, round_, smoothstep(0.1, 1.0, tau)));
  col = mix(col, vec3(0.98, 0.86, 0.90), veil*0.35);
  col *= mix(1.0, mix(0.76, 1.22, smoothstep(0.30, 0.70, h)), smoothstep(0.15, 1.2, tau) * (1.0 - veil*0.6));
  // a ragged white crest where the water tips over, so the lip is never a ruled line
  float crest = smoothstep(0.34, 0.02, abs(tau - 0.04 - (c - 0.5)*0.30)) * smoothstep(0.42, 0.70, c*0.5 + b*0.5);
  col = mix(col, vec3(1.02, 0.94, 0.98), crest*0.75);
  gl_FragColor = vec4(col*alpha, alpha);
  ${PREMULTIPLIED_FOG}
}`,
  });
}

// ---------- mist and spray ----------
function mistMesh(ctx, tex, puffs) {
  const g = new THREE.InstancedBufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3));
  g.setIndex([0, 1, 2, 0, 2, 3]);
  const pos = new Float32Array(puffs.length * 3), par = new Float32Array(puffs.length * 4), drift = new Float32Array(puffs.length * 3);
  puffs.forEach((p, i) => { pos.set(p.pos, i * 3); par.set([p.size, p.phase, p.life, p.alpha], i * 4); drift.set(p.drift, i * 3); });
  g.setAttribute('aPos', new THREE.InstancedBufferAttribute(pos, 3));
  g.setAttribute('aParam', new THREE.InstancedBufferAttribute(par, 4));
  g.setAttribute('aDrift', new THREE.InstancedBufferAttribute(drift, 3));
  g.instanceCount = puffs.length;
  const m = new THREE.ShaderMaterial({
    uniforms: { ...THREE.UniformsUtils.clone(THREE.UniformsLib.fog), uFoam: { value: tex.foam }, uTime: ctx.uniforms.uTime, uSun: { value: ctx.env.sunDirection } },
    fog: true, depthWrite: false, ...premultiplied,
    vertexShader: /* glsl */ `
attribute vec3 aPos; attribute vec4 aParam; attribute vec3 aDrift; uniform float uTime; uniform vec3 uSun;
varying vec2 vQ; varying float vA; varying vec3 vW; varying float vSeed; varying vec2 vSunScreen; varying float vBow;
#include <fog_pars_vertex>
void main(){
  vBow = step(aParam.z, 0.0);   // a life of zero marks the rainbow that stands in the spray
  float age = mix(fract(uTime/max(aParam.z, 0.01) + aParam.y), 0.4, vBow);
  vec3 p = aPos + aDrift*age;
  float size = aParam.x*mix(0.55 + 0.8*age, 1.0, vBow);
  vA = aParam.w * mix(smoothstep(0.0, 0.25, age) * (1.0 - smoothstep(0.5, 1.0, age)), 1.0, vBow);
  vec4 mvPosition = viewMatrix*vec4(p,1.0);
  vA *= smoothstep(size*0.5, size*2.4, -mvPosition.z);
  mvPosition.xy += position.xy*size*mix(vec2(1.15, 0.85), vec2(1.0), vBow);
  vQ = position.xy; vW = p; vSeed = aParam.y; vSunScreen = (mat3(viewMatrix)*uSun).xy;
  gl_Position = projectionMatrix*mvPosition;
  #include <fog_vertex>
}`,
    fragmentShader: /* glsl */ `
uniform sampler2D uFoam; uniform float uTime; uniform vec3 uSun;
varying vec2 vQ; varying float vA; varying vec3 vW; varying float vSeed; varying vec2 vSunScreen; varying float vBow;
#include <fog_pars_fragment>
void main(){
  float r = length(vQ);
  if (r > 1.0) discard;
  if (vBow > 0.5) {
    float band = (r - 0.76)/0.20;
    if (band < 0.0 || band > 1.0) discard;
    vec3 hue = clamp(vec3(1.5) - abs(vec3(band) - vec3(0.78, 0.50, 0.22))*3.6, 0.0, 1.0);
    float k = sin(band*3.14159) * smoothstep(-0.15, 0.45, vQ.y) * smoothstep(1.0, 0.4, abs(vQ.x)) * vA;
    gl_FragColor = vec4(hue*k, k*0.3);
    return;
  }
  float n = texture2D(uFoam, vQ*0.27 + vec2(vSeed*7.1, vSeed*3.3 - uTime*0.017)).r;
  float m = texture2D(uFoam, vQ*0.71 + vec2(vSeed*2.7, -uTime*0.029)).r;
  float a = smoothstep(1.0, 0.05, r + (n-0.5)*1.0 + (m-0.5)*0.45) * smoothstep(1.0, 0.7, r) * vA;
  vec3 V = normalize(cameraPosition - vW);
  float back = pow(max(dot(-V,uSun),0.0),4.0);
  float lit = clamp(dot(vQ, vSunScreen)*0.55 + 0.5 + vQ.y*0.22 + (n-0.5)*0.8, 0.0, 1.0);
  vec3 col = mix(vec3(0.52,0.47,0.74), vec3(1.20,0.90,0.76), lit) + vec3(0.65,0.32,0.11)*back;
  gl_FragColor = vec4(col*a, a);
  ${PREMULTIPLIED_FOG}
}`,
  });
  const mesh = new THREE.Mesh(g, m);
  mesh.name = 'water:mist';
  mesh.renderOrder = 4;
  mesh.frustumCulled = false;
  return mesh;
}

function sprayMesh(ctx, drops) {
  const g = new THREE.InstancedBufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3));
  g.setIndex([0, 1, 2, 0, 2, 3]);
  const a = new Float32Array(drops.length * 3), b = new Float32Array(drops.length * 4), c = new Float32Array(drops.length * 4), d = new Float32Array(drops.length * 2);
  drops.forEach((p, i) => { a.set(p.lip, i * 3); b.set([p.dir[0], p.dir[1], p.v0, p.side], i * 4); c.set([p.phase, p.width, p.length, p.alpha], i * 4); d.set([p.time, p.fade], i * 2); });
  g.setAttribute('aLip', new THREE.InstancedBufferAttribute(a, 3));
  g.setAttribute('aDir', new THREE.InstancedBufferAttribute(b, 4));
  g.setAttribute('aP', new THREE.InstancedBufferAttribute(c, 4));
  g.setAttribute('aT', new THREE.InstancedBufferAttribute(d, 2));
  g.instanceCount = drops.length;
  const m = new THREE.ShaderMaterial({
    uniforms: { ...THREE.UniformsUtils.clone(THREE.UniformsLib.fog), uTime: ctx.uniforms.uTime },
    fog: true, depthWrite: false, side: THREE.DoubleSide, ...premultiplied,
    vertexShader: /* glsl */ `
attribute vec3 aLip; attribute vec4 aDir; attribute vec4 aP; attribute vec2 aT; uniform float uTime;
varying vec2 vQ; varying float vA;
#include <fog_pars_vertex>
void main(){
  float tau = fract(uTime/aT.x + aP.x)*aT.x;
  vec3 dir = vec3(aDir.x, 0.0, aDir.y), side = vec3(-aDir.y, 0.0, aDir.x);
  float spread = 1.0 + 0.55*min(tau, 4.0);
  vec3 centre = aLip + dir*(aDir.z*tau) + side*(aDir.w*spread) - vec3(0.0, ${(GRAVITY / 2).toFixed(2)}*tau*tau, 0.0);
  vec3 axis = normalize(dir*aDir.z + vec3(0.0, -${GRAVITY.toFixed(1)}*tau, 0.0));
  vec3 across = normalize(cross(axis, normalize(cameraPosition - centre)));
  float len = aP.z*(0.35 + tau*0.45);
  vec3 p = centre + across*position.x*aP.y*(0.6+0.4*min(tau,2.0)) + axis*position.y*len;
  vQ = position.xy;
  vA = aP.w * smoothstep(0.0, 0.15, tau/aT.x) * (1.0 - smoothstep(0.7, 1.0, tau/aT.x)) * smoothstep(aT.y, aT.y + 60.0, centre.y);
  vec4 mvPosition = viewMatrix*vec4(p,1.0);
  gl_Position = projectionMatrix*mvPosition;
  #include <fog_vertex>
}`,
    fragmentShader: /* glsl */ `
varying vec2 vQ; varying float vA;
#include <fog_pars_fragment>
void main(){
  float a = max(1.0 - dot(vQ, vQ), 0.0) * vA;
  gl_FragColor = vec4(vec3(1.15,0.98,0.90)*a, a);
  ${PREMULTIPLIED_FOG}
}`,
  });
  const mesh = new THREE.Mesh(g, m);
  mesh.name = 'water:spray';
  mesh.renderOrder = 3.5;
  mesh.frustumCulled = false;
  return mesh;
}

// ---------- cliff probing ----------
/** How far the rock below (x,z) sticks out along dir at a given height. */
function cliffProbe(scene, name, x, z) {
  const source = scene.getObjectByName(name);
  if (!source) return () => -50;
  const p = source.geometry.attributes.position.array;
  const near = [];
  for (let i = 0; i + 8 < p.length; i += 9) if (Math.abs(p[i] - x) < 75 && Math.abs(p[i + 2] - z) < 75) for (let k = 0; k < 9; k++) near.push(p[i + k]);
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(near, 3));
  const mesh = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ side: THREE.DoubleSide }));
  const ray = new THREE.Raycaster();
  const origin = new THREE.Vector3(), back = new THREE.Vector3();
  return (px, py, pz, dir) => {
    origin.set(px + dir[0] * 70, py, pz + dir[1] * 70);
    back.set(-dir[0], 0, -dir[1]);
    ray.set(origin, back);
    ray.far = 130;
    const hit = ray.intersectObject(mesh, false)[0];
    return hit ? 70 - hit.distance : -50;
  };
}

/** Launch speed that keeps the whole parabola clear of the cliff. */
function clearSpeed(probe, lip, dir, width, base) {
  let v0 = base;
  const perp = [-dir[1], dir[0]];
  for (const h of [3, 7, 12, 18, 26, 38, 55, 80, 115]) {
    for (const s of [-0.55, 0, 0.55]) {
      const out = probe(lip[0] + perp[0] * width * s, lip[1] - h, lip[2] + perp[1] * width * s, dir);
      v0 = Math.max(v0, (out + 2.2) / Math.sqrt((2 * h) / GRAVITY));
    }
  }
  return Math.min(v0, 19);
}

export function buildFalls(ctx, tex, water) {
  const { kit, layout, root, scene, footprints } = ctx;
  const r = ctx.rng('falls');
  const sheets = new Sheets(ctx.env.sunDirection);
  const puffs = [], drops = [], rocks = [];

  const puff = (x, y, z, size, alpha, life, drift) => puffs.push({ pos: [x, y, z], size, alpha, life, drift, phase: r() });

  /** A free fall from a lip into the clouds: a thick tongue, a dense core that widens, a broad torn veil,
      strands that peel away, clumps and spray thrown off it, and billows of mist boiling out on the way down. */
  const plunge = (lip, dir, width, probe, { base = 5, layers = 4, mist = 1, spray = 260, tongue = 3.2, rim = false } = {}) => {
    const v0 = clearSpeed(probe, lip, dir, width, base);
    const drop = lip[1] - CLOUD_FADE;
    const tauMax = Math.sqrt((2 * drop) / GRAVITY);
    const perp = [-dir[1], dir[0]];
    const at = (tau, k = 1) => {
      // the column wanders a little from side to side as it breaks up
      const sway = Math.sin(tau * 2.1 + lip[0] + k * 9) * Math.min(tau, 3) * (0.12 + width * 0.025);
      return [lip[0] + dir[0] * v0 * k * tau - dir[1] * sway, lip[1] - 0.5 * GRAVITY * tau * tau, lip[2] + dir[1] * v0 * k * tau + dir[0] * sway];
    };
    const specs = [
      { style: 0, k: 1.0, alpha: 1.0, cols: rim ? 12 : 8, off: () => 0, w: (f) => 1.04 + 1.35 * Math.pow(f, 0.75) },
      { style: 1, k: 1.08, alpha: 0.82, cols: rim ? 10 : 6, off: () => 0, w: (f) => 1.15 + 3.1 * Math.pow(f, 0.7) },
      { style: 2, k: 0.9, alpha: 0.95, cols: 4, off: (f) => -(0.42 + 1.55 * Math.pow(f, 0.8)), w: (f) => 0.3 + 0.85 * f },
      { style: 2, k: 1.2, alpha: 0.9, cols: 4, off: (f) => 0.48 + 1.25 * Math.pow(f, 0.85), w: (f) => 0.24 + 0.7 * f },
    ].slice(0, layers);
    specs.forEach((s, li) => {
      const rows = [];
      // the thick glassy tongue heaps up before it tips over
      for (const [tau, up, bulge] of [[-0.55, 0.04, 0], [-0.3, 0.1, 0.02], [-0.12, 0.2, 0.05]]) {
        const c = [lip[0] + dir[0] * tau * tongue * 2 + perp[0] * s.off(0) * width, lip[1] + up * (s.style === 0 ? Math.min(1.4, width * 0.16) : 0.3) - li * 0.015, lip[2] + dir[1] * tau * tongue * 2 + perp[1] * s.off(0) * width];
        rows.push({ c, tau, width: width * s.w(0), bulge: width * bulge, alpha: s.alpha });
      }
      const N = 28;
      for (let j = 0; j <= N; j++) {
        const tau = tauMax * Math.pow(j / N, 1.25);
        const f = tau / tauMax, o = s.off(f) * width, c = at(tau, s.k);
        rows.push({ c: [c[0] + perp[0] * o, c[1], c[2] + perp[1] * o], tau, width: width * s.w(f), bulge: width * 0.24 * Math.min(1, tau), alpha: s.alpha * (1 - 0.22 * f) });
      }
      sheets.add(rows, dir, { cols: s.cols, fadeY: CLOUD_FADE, seed: li + lip[0] * 0.01, style: s.style, jag: s.style === 0 ? 0.25 : 0 });
    });
    for (let i = 0; i < spray; i++) {
      const side = r.float(-0.55, 0.55) * width;
      drops.push({ lip: [lip[0], lip[1] + r.float(-0.3, 0.2), lip[2]], dir, v0: v0 * r.float(0.82, 1.22), side, phase: r(), width: r.float(0.04, 0.12) * (width > 5 ? 1.5 : 1), length: r.float(0.2, 0.8), alpha: r.float(0.12, 0.42), time: tauMax * 0.92, fade: CLOUD_FADE });
    }
    // gouts torn off the edges: big enough to be seen from across the island
    for (let i = 0; i < 46 * mist; i++) {
      const side = (r.chance(0.5) ? -1 : 1) * r.float(0.3, 0.9) * width;
      drops.push({ lip: [lip[0], lip[1], lip[2]], dir, v0: v0 * r.float(0.7, 1.45), side, phase: r(), width: r.float(0.025, 0.06) * width, length: r.float(2.0, 4.2), alpha: r.float(0.12, 0.3), time: tauMax * r.float(0.7, 0.92), fade: CLOUD_FADE });
    }
    // boiling white at the lip
    for (let i = 0; i < 9 * mist; i++) {
      const s = r.float(-0.5, 0.5) * width;
      const p = at(r.float(0.05, 0.6));
      puff(p[0] + perp[0] * s, p[1], p[2] + perp[1] * s, r.float(0.5, 0.2 * width + 0.9), r.float(0.16, 0.34), r.float(2.5, 4.5), [dir[0] * 2, r.float(-3, 1.5), dir[1] * 2]);
    }
    // veils drifting off the falling water
    for (let i = 0; i < 12 * mist; i++) {
      const tau = r.float(1.1, tauMax * 0.75), p = at(tau), s = r.float(-1.1, 1.1) * width;
      puff(p[0] + perp[0] * s + dir[0] * 1.5, p[1], p[2] + perp[1] * s + dir[1] * 1.5, r.float(0.7, 1.3) * (width * 0.7 + tau * 1.4), r.float(0.12, 0.24), r.float(5, 9), [dir[0] * 5, -r.float(6, 16), dir[1] * 5]);
    }
    // great soft billows rolling out of it part of the way down, then the cloud where it meets the cloud sea
    for (let i = 0; i < 12 * mist; i++) {
      const tau = r.float(2.2, 4.3), p = at(tau), s = r.float(-1.7, 1.7) * width;
      puff(p[0] + perp[0] * s + dir[0] * r.float(-1, 5), p[1] + r.float(-4, 4), p[2] + perp[1] * s + dir[1] * r.float(-1, 5), width * r.float(0.85, 1.5) + r.float(3, 5), r.float(0.34, 0.55), r.float(6, 11), [dir[0] * 7 + perp[0] * s * 0.5, r.float(-9, 3), dir[1] * 7 + perp[1] * s * 0.5]);
    }
    for (let i = 0; i < 20 * mist; i++) {
      const tau = tauMax * r.float(0.74, 0.98), p = at(tau), s = r.float(-2.4, 2.4) * width;
      puff(p[0] + perp[0] * s + dir[0] * r.float(-6, 14), Math.max(-176, p[1]) + r.float(-8, 22), p[2] + perp[1] * s + dir[1] * r.float(-6, 14), r.float(9, 16) + width * r.float(0.8, 1.6), r.float(0.24, 0.46), r.float(9, 17), [r.float(-6, 10), r.float(8, 26), r.float(-6, 6)]);
    }
    return { v0, at };
  };

  // ---------- the three rim waterfalls ----------
  const widths = { 'river-fall': 11.6, 'east-fall': 9.5, 'south-east-fall': 8 };
  for (const f of layout.falls) {
    const probe = cliffProbe(scene, 'underside', f.x, f.z);
    const fall = plunge([f.x, f.y, f.z], f.dir, widths[f.name] ?? f.width, probe, { base: 5.5, mist: 1, spray: 300, tongue: 2, rim: true });
    if (f.name === 'river-fall') {
      // a faint bow standing in the spray of the great fall
      const p = fall.at(2.9);
      puffs.push({ pos: [p[0] + f.dir[0] * 9, p[1] - 9, p[2] + f.dir[1] * 9], size: 36, alpha: 0.13, life: 0, drift: [0, 0, 0], phase: 0 });
    }
  }

  // ---------- springs bursting from the cliffs ----------
  for (const [tx, tz, width] of [[-268, 150, 3.6], [-190, 236, 4.8], [-58, 292, 3.0], [156, 258, 4.2], [262, 138, 3.0], [-298, -42, 4.0], [228, -214, 3.2], [-222, -188, 3.4]]) {
    let best = null, bd = 1e9;
    for (const p of layout.outline) { const d = Math.hypot(p[0] - tx, p[1] - tz); if (d < bd) { bd = d; best = p; } }
    const l = Math.hypot(best[0], best[1]);
    const dir = [best[0] / l, best[1] / l];
    const y = layout.heightAt(best[0] * 0.99, best[1] * 0.99) - 2.1;
    const probe = cliffProbe(scene, 'underside', best[0], best[1]);
    const out = probe(best[0], y, best[1], dir);
    if (out < -40) continue;
    const lip = [best[0] + dir[0] * (out + 0.2), y, best[1] + dir[1] * (out + 0.2)];
    plunge(lip, dir, width * 1.9, probe, { base: 3.4, layers: 3, mist: 0.75, spray: 70, tongue: 1.1 });
    // the rocky notch it spills from
    const perp = [-dir[1], dir[0]];
    for (const [s, dy, size] of [[-0.95, 0.2, 1.7], [0.95, 0.4, 1.5], [-0.6, -1.3, 1.1], [0.7, -1.6, 1.0]]) rocks.push({ x: lip[0] + perp[0] * width * s - dir[0] * 0.9, y: lip[1] + dy * size, z: lip[2] + perp[1] * width * s - dir[1] * 0.9, s: size * (0.6 + width * 0.14), wet: 0.55 });
  }

  // ---------- falls off two of the floating islets ----------
  for (const [name, ang, width] of [['east', 1.15, 5.5], ['northeast', 1.9, 4.5]]) {
    const it = layout.ISLETS.find((i) => i.name === name);
    const R = layout.isletRadius(it, ang) * 0.985;
    const x = it.x + Math.cos(ang) * R, z = it.z + Math.sin(ang) * R;
    const dir = [Math.cos(ang), Math.sin(ang)];
    const probe = cliffProbe(scene, `islet-rock:${name}`, x, z);
    plunge([x, (layout.isletHeight(it, x, z) ?? it.y) + 0.15, z], dir, width, probe, { base: 4.5, layers: 3, mist: 0.7, spray: 110, tongue: 2 });
  }

  // ---------- the tall fall down the face of the mountain into the spring pool ----------
  {
    const spring = [20, -172.6], peak = [14, -222];
    const l = Math.hypot(peak[0] - spring[0], peak[1] - spring[1]);
    const up = [(peak[0] - spring[0]) / l, (peak[1] - spring[1]) / l];
    let s = 1;
    while (s < 30 && layout.heightAt(spring[0] + up[0] * s, spring[1] + up[1] * s) < 84) s += 0.25;
    const top = [spring[0] + up[0] * s, spring[1] + up[1] * s];
    const topY = layout.heightAt(top[0], top[1]) + 1.2;
    const dir = [-up[0], -up[1]];
    const N = 48;
    const line = [];
    let last = topY;
    for (let i = 0; i <= N; i++) {
      const k = i / N;
      const x = lerp(top[0], spring[0], k), z = lerp(top[1], spring[1], k);
      const ground = layout.heightAt(x, z) + 1.25;
      // never climbs, never sinks into the rock, leaps where the face drops away
      const free = lerp(topY, 50.1, Math.pow(k, 1.45));
      last = Math.min(last, Math.max(ground, free));
      line.push([x, k > 0.97 ? Math.min(last, 50.3) : last, z]);
    }
    // a narrow lip that tears into a core, two ropes that part from it, and a thin veil round them all
    const across = [-dir[1], dir[0]];
    for (const [li, spec] of [
      { cols: 7, style: 3, a: 1, out: 0, off: () => 0, w: (k) => 2.0 + 4.6 * Math.pow(k, 1.2) },
      { cols: 4, style: 3, a: 0.95, out: 0.7, off: (k) => -(0.8 + 4.2 * Math.pow(k, 1.1)), w: (k) => 0.7 + 2.3 * k },
      { cols: 4, style: 3, a: 0.9, out: 1.1, off: (k) => 0.9 + 3.3 * Math.pow(k, 0.9), w: (k) => 0.3 + 2.0 * k },
      { cols: 6, style: 1, a: 0.5, out: 1.5, off: () => 0, w: (k) => 2.2 + 11.0 * Math.pow(k, 1.3) },
    ].entries()) {
      const rows = [{ c: [top[0] - dir[0] * 1.6, topY + 0.1, top[1] - dir[1] * 1.6], tau: -0.55, width: spec.w(0), bulge: 0, alpha: spec.a }];
      line.forEach((p, i) => {
        const k = i / N, tau = Math.sqrt((2 * Math.max(0, topY - p[1])) / GRAVITY);
        const o = spec.off(k) + Math.sin(k * 11 + li * 2.4) * 0.7 * k;
        // the foot dissolves into its own spray rather than ending in a rounded hem
        const foot = 1 - kit.noise.smoothstep(spec.style === 1 ? 0.55 : 0.82, 1, k) * (spec.style === 1 ? 1 : 0.55);
        rows.push({ c: [p[0] + dir[0] * spec.out + across[0] * o, p[1] + spec.out * 0.4, p[2] + dir[1] * spec.out + across[1] * o], tau, width: spec.w(k) * (1 + 0.16 * Math.sin(k * 23 + li * 1.7)), bulge: 0.8 * Math.min(1, k * 4), alpha: spec.a * foot });
      });
      sheets.add(rows, dir, { cols: spec.cols, seed: 4 + li, style: spec.style, jag: 0.4 });
    }
    footprints.add({ pts: [[top[0], top[1]], [spring[0], spring[1]]], width: 9 }, 'water');
    for (let i = 0; i < 90; i++) {
      const k = r.float(0.05, 1), p = line[Math.round(k * N)];
      drops.push({ lip: [p[0] + r.float(-1.5, 1.5), p[1] + 1, p[2] + 0.8], dir, v0: r.float(0.5, 2.5), side: r.float(-2, 2) * (0.6 + k), phase: r(), width: r.float(0.05, 0.14), length: r.float(0.4, 1), alpha: r.float(0.3, 0.7), time: r.float(1, 2), fade: NEVER });
    }
    for (let i = 0; i < 34; i++) puff(spring[0] + r.float(-7, 7), 52 + r.float(-1, 6), spring[1] + r.float(4, 11), r.float(3.4, 7.0), r.float(0.28, 0.52), r.float(3.5, 7), [r.float(-3, 3), r.float(2, 8), r.float(1, 6)]);
    for (let i = 0; i < 18; i++) { const p = line[r.int(8, 46)]; puff(p[0] + r.float(-4, 4), p[1], p[2] + 2, r.float(2.4, 4.6), r.float(0.16, 0.28), r.float(3, 6), [r.float(-2, 2), r.float(-4, 2), r.float(1, 5)]); }
    for (const s2 of [-1, 1]) {
      const perp = [-dir[1] * s2, dir[0] * s2];
      for (let i = 0; i < 4; i++) rocks.push({ x: top[0] + perp[0] * (2 + i * 0.3) - dir[0] * (i * 0.2), y: topY - 1.4 - i * 0.5 + (i % 2), z: top[1] + perp[1] * (2 + i * 0.3) - dir[1] * (i * 0.2), s: 1.7 - i * 0.18, wet: 0.65 });
      for (let i = 0; i < 4; i++) rocks.push({ x: spring[0] + perp[0] * r.float(2.8, 5.2), y: 49.5, z: spring[1] + perp[1] * 2 + r.float(-1.5, 4), s: r.float(0.8, 1.8), wet: 0.7 });
    }
  }

  // ---------- the stream's cascades ----------
  const cascade = (a, b, width, i, { rocky = true, spray = 34, mist = 7, froth = false } = {}) => {
      const len = Math.hypot(b[0] - a[0], b[1] - a[1]), drop = a[2] - b[2];
      const dir = [(b[0] - a[0]) / len, (b[1] - a[1]) / len], perp = [-dir[1], dir[0]];
      const s0 = 0.2, s1 = 1.04;
      const lip = [a[0] + (b[0] - a[0]) * s0, a[2] + 0.06, a[1] + (b[1] - a[1]) * s0];
      // a weir is one even spill; a fall in the stream is two unequal tongues and a ragged skirt under them
      const strands = froth
        ? [{ w: 0.86, off: 0, reach: 1, a: 1, lift: 0, cols: 14 }, { w: 0.96, off: 0, reach: 1.1, a: 0.66, lift: 0.14, cols: 14 }]
        : [{ w: 0.52, off: -0.25, reach: 0.94, a: 1, lift: 0.06, cols: 7 }, { w: 0.34, off: 0.33, reach: 1.2, a: 0.95, lift: 0.18, cols: 5 }, { w: 1.12, off: 0.02, reach: 1.06, a: 0.46, lift: -0.05, cols: 8 }];
      strands.forEach((spec, li) => {
        const bend = froth ? 0 : r.float(-0.12, 0.12);
        const o0 = spec.off * width;
        const rows = [{ c: [lip[0] - dir[0] * 1.6 + perp[0] * o0, lip[1] + spec.lift * 0.4, lip[2] - dir[1] * 1.6 + perp[1] * o0], tau: -0.55, width: width * spec.w * (froth ? 1 : 0.8), bulge: 0, alpha: spec.a }];
        for (let j = 0; j <= 10; j++) {
          const k = j / 10, s = lerp(s0, s0 + (s1 - s0) * spec.reach, k), h = drop * Math.pow(k, 1.75);
          // the foot breaks up and fades into the pool below
          const foot = 1 - kit.noise.smoothstep(froth ? 0.5 : 0.72, 1, k) * (froth ? 1 : 0.8);
          const o = o0 + bend * width * k * k;
          const flare = froth ? 1 + 0.16 * k : 0.8 + 0.75 * k * k + 0.14 * Math.sin(k * 9 + i + li * 2);
          // the lip rolls over: the water rises a little before it drops
          const roll = froth ? 0 : Math.sin(Math.min(1, k * 2.4) * Math.PI) * 0.22;
          rows.push({ c: [a[0] + (b[0] - a[0]) * s + perp[0] * o, a[2] + 0.06 - h + roll + spec.lift * Math.sin(k * 3), a[1] + (b[1] - a[1]) * s + perp[1] * o], tau: Math.sqrt((2 * h) / GRAVITY) * 1.5 + k * (froth ? 0.9 : 0.14), width: width * spec.w * flare, bulge: 0.42 * Math.min(1, k * 3), alpha: spec.a * foot });
        }
        sheets.add(rows, dir, { cols: spec.cols, seed: i + li * 2.5, grain: froth ? 3.4 : 1.5, style: froth ? 0 : 3, jag: froth ? 0 : 0.42 });
      });
      const fallTime = Math.sqrt((2 * drop) / GRAVITY);
      for (let k = 0; k < spray; k++) drops.push({ lip: [lip[0], lip[1], lip[2]], dir, v0: ((s1 - s0) * len / fallTime) * r.float(0.8, 1.35), side: r.float(-0.45, 0.45) * width, phase: r(), width: r.float(0.03, 0.09), length: r.float(0.2, 0.6), alpha: r.float(0.3, 0.8), time: fallTime * 1.05, fade: NEVER });
      for (let k = 0; k < mist; k++) puff(b[0] + perp[0] * r.float(-0.5, 0.5) * width, b[2] + r.float(0.1, 1.1), b[1] + perp[1] * r.float(-0.5, 0.5) * width, r.float(0.8, 1.7) * Math.min(1, 0.4 + drop * 0.3) + drop * 0.11, r.float(0.18, 0.36), r.float(2.4, 4.5), [dir[0] * 1.8, r.float(0.8, 2.8), dir[1] * 1.8]);
      // the boil where it lands, which hides the join with the reach below
      for (let k = 0; k < 6; k++) {
        const o = (k / 5 - 0.5) * width * 1.1;
        puff(b[0] + perp[0] * o - dir[0] * r.float(-0.2, 0.6), b[2] + r.float(0.0, 0.35), b[1] + perp[1] * o - dir[1] * r.float(-0.2, 0.6), r.float(0.7, 1.3) + drop * 0.04, r.float(0.4, 0.6), r.float(1.0, 1.8), [dir[0] * 1.2, r.float(0.3, 0.9), dir[1] * 1.2]);
      }
      if (rocky) {
        const on = (s, o) => ({ x: a[0] + (b[0] - a[0]) * s + perp[0] * o, z: a[1] + (b[1] - a[1]) * s + perp[1] * o });
        for (const side of [-1, 1]) {
          rocks.push({ ...on(0.18, side * (width / 2 + 0.55)), y: a[2] - 0.35, s: r.float(0.8, 1.35), wet: 0.6 });
          rocks.push({ ...on(0.55, side * (width / 2 + 0.8)), y: lerp(a[2], b[2], 0.58) - 0.5, s: r.float(1.0, 1.7), wet: 0.55 });
          rocks.push({ ...on(1.05, side * (width / 2 + 0.6)), y: b[2] - 0.25, s: r.float(0.7, 1.3), wet: 0.6 });
          rocks.push({ ...on(1.3, side * (width / 2 + 0.2)), y: b[2] - 0.3, s: r.float(0.35, 0.7), wet: 0.5 });
        }
        // boulders standing in the water: one splits the lip, one breaks the landing
        rocks.push({ ...on(0.2, width * 0.1), y: a[2] - 0.2, s: r.float(0.45, 0.7), wet: 0.6 });
        rocks.push({ ...on(1.14, r.float(-0.35, 0.35) * width), y: b[2] - 0.2, s: r.float(0.45, 0.85), wet: 0.65 });
      }
  };
  for (const river of layout.RIVERS) {
    for (let i = 0; i + 1 < river.pts.length; i++) {
      const a = river.pts[i], b = river.pts[i + 1];
      // a corridor so that the woods do not hide the stream coming down the mountain
      if (a[2] > 3) footprints.add({ pts: [[a[0], a[1]], [b[0], b[1]]], width: a[3] + 7 }, 'water');
      if (a[2] - b[2] < 2 || Math.hypot(b[0] - a[0], b[1] - a[1]) > 8) continue;
      cascade(a, b, (a[3] + b[3]) / 2 + 0.3, i);
    }
  }
  water.weirs.forEach((w, i) => cascade([w.x - w.dir[0] * 0.5, w.z - w.dir[1] * 0.5, w.top], [w.x + w.dir[0] * 1.5, w.z + w.dir[1] * 1.5, w.bottom], w.width - 0.6, 20 + i, { rocky: false, spray: 50, mist: 9, froth: true }));

  // ---------- stones along the stream banks ----------
  const pebbles = [];
  {
    const W = layout.WATER_WHEEL;
    const nearCanal = (x, z) => layout.canals.some((c) => c.pts.some((p, i) => i && layout.segDist(x, z, c.pts[i - 1][0], c.pts[i - 1][1], p[0], p[1]).d < c.width / 2 + 2));
    for (const river of layout.rivers) for (let i = 0; i + 1 < river.pts.length; i++) {
      const a = river.pts[i], b = river.pts[i + 1];
      const len = Math.hypot(b[0] - a[0], b[1] - a[1]);
      if (len < 0.3 || (a[2] - b[2] >= 2 && len <= 8)) continue;
      const tx = (b[0] - a[0]) / len, tz = (b[1] - a[1]) / len;
      for (let s = r.float(0, 2); s < len; s += 2.7) for (const side of [-1, 1]) {
        if (!r.chance(0.34)) continue;
        const k = s / len, w = lerp(a[3], b[3], k), level = lerp(a[2], b[2], k);
        const o = side * (w / 2 + r.float(0.1, 0.75));
        const x = a[0] + tx * s - tz * o, z = a[1] + tz * s + tx * o;
        if (layout.pointInPolygon(x, z, layout.lake.polygon) || layout.rimDistance(x, z) < 3 || Math.hypot(x - W.x, z - W.z) < 10 || nearCanal(x, z)) continue;
        if (footprints.hit(x, z, 0.8, { only: ['road', 'building', 'lot'] })) continue;
        const size = r.chance(0.12) ? r.float(0.7, 1.15) : r.float(0.24, 0.6);
        const wet = r.float(0.62, 0.95);
        pebbles.push({ x, y: Math.max(level - 0.22, Math.min(layout.heightAt(x, z) - 0.12, level + 0.12)), z, s: size, wet });
        if (r.chance(0.4)) pebbles.push({ x: x + r.float(-0.7, 0.7), y: level - 0.1, z: z + r.float(-0.7, 0.7), s: size * 0.45, wet: wet * 0.85 });
      }
    }
  }

  // ---------- meshes ----------
  const sheet = new THREE.Mesh(sheets.build(), sheetMaterial(ctx, tex));
  sheet.name = 'water:falls';
  sheet.renderOrder = 3;
  root.add(sheet);
  root.add(sprayMesh(ctx, drops));
  root.add(mistMesh(ctx, tex, puffs));

  // wet, craggy rocks framing the drops
  const rockGeometry = (detail) => {
    let g = new THREE.IcosahedronGeometry(1, detail);
    g.deleteAttribute('normal'); g.deleteAttribute('uv');
    g = mergeVertices(g);
    const p = g.attributes.position;
    const uv = new Float32Array(p.count * 2), col = new Float32Array(p.count * 3);
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i), y = p.getY(i), z = p.getZ(i);
      const n = 1 + kit.noise.fbm3(x * 1.4 + 3, y * 1.4, z * 1.4, 4) * 0.85 + Math.abs(kit.noise.noise3(x * 3.2, y * 3.2 + 7, z * 3.2)) * 0.2;
      p.setXYZ(i, x * n * 1.1, y * n * 0.78, z * n);
      uv[i * 2] = (x + z) * 2.6; uv[i * 2 + 1] = (y + z * 0.4) * 2.6;
      const moss = kit.noise.smoothstep(0.2, 0.8, y + kit.noise.noise3(x * 2, y * 2, z * 2) * 0.5);
      col.set([1 - moss * 0.45, 1 - moss * 0.1, 1 - moss * 0.65], i * 3);
    }
    g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
    g.setAttribute('color', new THREE.BufferAttribute(col, 3));
    g.computeVertexNormals();
    return g;
  };
  /** One instanced mesh for a list of {x,y,z,s,wet}. */
  const placeRocks = (geometry, list, name) => {
    const mesh = new THREE.InstancedMesh(geometry, kit.mat.rock, list.length);
    const d = new THREE.Object3D(), c = new THREE.Color();
    list.forEach((k, i) => {
      d.position.set(k.x, k.y, k.z);
      d.rotation.set(0, r.float(0, 6.3), r.float(-0.25, 0.25));
      d.scale.setScalar(k.s);
      d.updateMatrix();
      mesh.setMatrixAt(i, d.matrix);
      mesh.setColorAt(i, c.setRGB(k.wet, k.wet * 0.98, k.wet * 1.02));
    });
    mesh.name = name;
    mesh.castShadow = mesh.receiveShadow = true;
    mesh.computeBoundingSphere();
    root.add(mesh);
    return mesh;
  };
  placeRocks(rockGeometry(2), rocks, 'water:rocks');
  /** The rounder, lighter stone used for stream banks and the pond rim. */
  const smallRock = rockGeometry(1);
  // the smallest pebbles make do with far fewer triangles
  placeRocks(smallRock, pebbles.filter((k) => k.s >= 0.42), 'water:bank-stones');
  placeRocks(rockGeometry(0), pebbles.filter((k) => k.s < 0.42), 'water:pebbles');
  return { rockGeo: smallRock, placeRocks };
}
