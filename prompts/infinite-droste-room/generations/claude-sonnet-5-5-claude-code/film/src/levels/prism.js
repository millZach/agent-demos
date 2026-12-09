// Reality 5: a crystal desk in the void, ringed by frames of every material before it.
import * as THREE from 'three';
import {
  V, col, rng, mesh, roundedBox, curvedFrame, tube, leafGeo, instanced, backdrop, makeEnv,
  motes, liquid, steam, additive, clock, bend, PI2, DUR,
} from '../common.js';
import { SCREEN, DESK, KB, KEYS, MUG, LAMP, MOUSE } from '../layout.js';
import { LineBatch } from '../lines.js';
import { makePortal } from '../portal.js';
import { keyLegends } from '../props.js';
import { walnutMaterial } from './walnut.js';
import { marbleMat, goldMat } from './marble.js';
import { vineMat } from './greenhouse.js';

/** Thin-film glass: clear face-on, bright and iridescent at grazing angles. */
function glass(tint = '#8fb4ff', body = 0.1, rim = 1) {
  return new THREE.ShaderMaterial({
    uniforms: { uTime: clock, uTint: { value: col(tint) }, uBody: { value: body }, uRim: { value: rim } },
    transparent: true, depthWrite: false, side: THREE.DoubleSide,
    blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor,
    blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor,
    vertexShader: `varying vec3 vN, vP, vW;
      void main(){ vec4 w = vec4(position,1.0);
        #ifdef USE_INSTANCING
        w = instanceMatrix * w;
        #endif
        vW = (modelMatrix*w).xyz; vec4 mv = viewMatrix * vec4(vW,1.0); vP = mv.xyz; vN = normalMatrix * normal; gl_Position = projectionMatrix * mv; }`,
    fragmentShader: `varying vec3 vN, vP, vW; uniform float uTime, uBody, uRim; uniform vec3 uTint;
      vec3 spectrum(float x){ return 0.5 + 0.5*cos(6.2831853*(x + vec3(0.0,0.33,0.67))); }
      void main(){
        vec3 n = normalize(vN), v = normalize(-vP);
        float f = pow(1.0 - abs(dot(n,v)), 3.0);
        vec3 iri = spectrum(f*1.3 + dot(vW, vec3(0.07,0.11,0.05)) + uTime/${DUR.toFixed(1)}*3.0);
        vec3 r = reflect(-v, n);
        float glint = pow(max(0.0, dot(r, normalize(vec3(0.4,0.7,0.55)))), 60.0) + pow(max(0.0, dot(r, normalize(vec3(-0.7,0.3,0.6)))), 30.0)*0.5;
        float stripe = pow(0.5+0.5*sin(dot(vW, vec3(1.7,0.9,1.3))*1.3), 14.0);
        vec3 c = uTint*uBody + (iri*(f*0.75 + stripe*0.07) + vec3(glint*2.2))*uRim;
        gl_FragColor = vec4(c, clamp(uBody*1.6 + f*0.55*uRim, 0.0, 0.92)); }`,
  });
}

export function build(renderer) {
  const scene = new THREE.Scene();
  const R = rng(505);
  const rr = (a, b) => a + R() * (b - a);
  scene.environment = makeEnv(renderer, '#0b0620', [
    [[-8, 8, 8], [6, 6], '#ffc98a', 3.0],
    [[10, 4, 3], [4, 9], '#59b8ff', 3.0],
    [[0, 12, -6], [12, 6], '#c36aff', 2.0],
    [[2, -2, 10], [10, 3], '#3affb0', 1.0],
  ]);
  backdrop(scene, `
    float ph = uTime/${DUR.toFixed(1)}*6.2831853;
    vec3 q = d*2.4 + 0.18*vec3(cos(ph), sin(ph), cos(ph));
    float n1 = fbm(q + fbm(q*1.7)*1.6);
    float n2 = fbm(q*1.9 + 7.0 + n1*2.0);
    c = vec3(0.004,0.003,0.016);
    c += vec3(0.12,0.015,0.2)*pow(n1,3.5)*1.9;
    c += vec3(0.006,0.085,0.16)*pow(n2,4.0)*2.4;
    float core = pow(max(0.0, dot(d, normalize(vec3(0.0,-0.05,-1.0)))), 60.0);
    c += vec3(0.12,0.055,0.025)*core*(0.3+n2);
    c += vec3(0.8,0.85,1.0)*pow(vnoise(d*170.0), 32.0)*1.6 + vec3(1.0,0.8,0.5)*pow(vnoise(d*70.0+3.0), 40.0)*3.0;`);

  const crystal = glass('#7fa8ff', 0.09);
  const crystalDeep = glass('#4a2ab0', 0.2, 0.5);
  const deskGlass = glass('#241a6a', 0.3, 0.2);
  const unit = roundedBox(1, 1, 1, 0.02, 2);
  const tints = ['#ffab4a', '#3f8bff', '#f1ead8', '#2fe89a'];
  const L = new LineBatch();
  const rainbow = (u) => new THREE.Color().setHSL(((u % 1) + 1) % 1, 0.85, 0.62).multiplyScalar(1.35);

  // crystal desk
  const dz = (DESK.z0 + DESK.z1) / 2;
  mesh(scene, roundedBox(DESK.x1 - DESK.x0, DESK.thick, DESK.z1 - DESK.z0, 0.12), deskGlass, { p: [0, -DESK.thick / 2, dz], cast: false });
  for (const [y, m] of [[0.0, 0], [-DESK.thick, 0], [0.004, 0.3]]) {
    const c = [V(DESK.x0 + m, y, DESK.z0 + m), V(DESK.x1 - m, y, DESK.z0 + m), V(DESK.x1 - m, y, DESK.z1 - m), V(DESK.x0 + m, y, DESK.z1 - m)];
    for (let e = 0; e < 4; e++) {
      for (let s = 0; s < 8; s++) L.seg(c[e].clone().lerp(c[(e + 1) % 4], s / 8), c[e].clone().lerp(c[(e + 1) % 4], (s + 1) / 8), rainbow((e * 8 + s) / 32).multiplyScalar(m ? 0.45 : 1), m ? 0.012 : 0.035);
    }
  }
  for (const x of [-8.1, 8.1]) {
    for (const z of [-1.8, 4.5]) {
      mesh(scene, new THREE.CylinderGeometry(0.42, 0.06, 7.4, 6), crystal, { p: [x, -4.2, z], cast: false });
      for (let i = 0; i < 6; i++) {
        const a = (i / 6) * PI2 + Math.PI / 2;
        L.seg(V(x + Math.sin(a) * 0.42, -0.55, z + Math.cos(a) * 0.42), V(x + Math.sin(a) * 0.06, -7.9, z + Math.cos(a) * 0.06), rainbow(i / 6).multiplyScalar(0.55), 0.014);
      }
    }
  }

  // prism monitor
  const screen = makePortal(scene, '#ffc070');
  curvedFrame(scene, glass('#cfd8ff', 0.28), { t: 0.24, d: 0.44, z: -0.09, r: 0.1 });
  curvedFrame(scene, goldMat('prism-gold', 0.2), { t: 0.035, d: 0.2, z: -0.06 });
  const back = roundedBox(SCREEN.w + 0.2, SCREEN.h + 0.2, 0.1, 0.04, 2, 40);
  back.translate(0, SCREEN.cy, -0.28);
  mesh(scene, bend(back), new THREE.MeshStandardMaterial({ color: col('#0a0818'), metalness: 0.9, roughness: 0.2 }));
  mesh(scene, new THREE.CylinderGeometry(0.12, 0.62, 2.5, 4), crystal, { p: [0, 1.3, -0.65], r: [0, Math.PI / 4, 0] });
  mesh(scene, roundedBox(3.1, 0.14, 1.7, 0.05), crystalDeep, { p: [0, 0.07, -0.65] });

  // glass keys, tinted in turn by walnut, ink, marble and leaf
  mesh(scene, roundedBox(KB.w + 0.18, KB.caseTop, KB.d + 0.18, 0.07), crystalDeep, { p: [KB.cx, KB.caseTop / 2, KB.cz] });
  const caps = new Map();
  const keyGlass = tints.map((t) => glass(t, 0.42));
  KEYS.forEach((k) => {
    const id = k.w.toFixed(3);
    if (!caps.has(id)) caps.set(id, roundedBox(k.w, 0.18, k.d, 0.06));
    mesh(scene, caps.get(id), keyGlass[(Math.floor((k.x + 4) * 0.9) + 8) % 4], { p: [k.x, KB.caseTop + 0.12, k.z] });
  });
  keyLegends(scene, new THREE.MeshBasicMaterial({ color: col('#ffffff', 1.5) }), KB.caseTop + 0.214);

  // faceted cup of liquid light
  mesh(scene, new THREE.CylinderGeometry(0.66, 0.5, 1.38, 10, 1, true), glass('#bfe0ff', 0.16), { p: [MUG.x, 0.75, MUG.z] });
  mesh(scene, new THREE.CylinderGeometry(0.5, 0.5, 0.1, 10), crystalDeep, { p: [MUG.x, 0.08, MUG.z] });
  for (let i = 0; i < 10; i++) {
    const a = (i / 10) * PI2;
    const lo = V(MUG.x + Math.sin(a) * 0.5, 0.06, MUG.z + Math.cos(a) * 0.5), hi = V(MUG.x + Math.sin(a) * 0.66, 1.44, MUG.z + Math.cos(a) * 0.66);
    L.seg(lo, hi, rainbow(i / 10).multiplyScalar(0.6), 0.012);
    L.seg(hi, V(MUG.x + Math.sin(a + PI2 / 10) * 0.66, 1.44, MUG.z + Math.cos(a + PI2 / 10) * 0.66), col('#ffe9c0', 1.5), 0.016);
  }
  liquid(scene, { x: MUG.x, y: 1.2, z: MUG.z, r: 0.6, a: '#5a2a08', b: '#ffd070', glow: 1.6 });
  steam(scene, { x: MUG.x, y: 1.3, z: MUG.z, color: '#ffd9a0', k: 1.2, height: 2.6, width: 0.8, opacity: 0.3, count: 3, seed: 55 });

  // the lamp: a prism that splits one warm beam into colour
  const head = LAMP.head;
  const rod = (a, b) => {
    const m = mesh(scene, new THREE.CylinderGeometry(0.1, 0.1, a.distanceTo(b), 6), crystal, { p: a.clone().lerp(b, 0.5) });
    m.quaternion.setFromUnitVectors(V(0, 1, 0), b.clone().sub(a).normalize());
    L.seg(a, b, col('#ffd9a0', 1.1), 0.02);
  };
  rod(V(LAMP.base.x, 0.2, LAMP.base.z), LAMP.elbow);
  rod(LAMP.elbow, head);
  for (const p of [LAMP.elbow, head]) mesh(scene, new THREE.OctahedronGeometry(0.28), crystalDeep, { p });
  mesh(scene, new THREE.CylinderGeometry(0.9, 1.0, 0.24, 6), crystalDeep, { p: [LAMP.base.x, 0.12, LAMP.base.z] });
  mesh(scene, new THREE.OctahedronGeometry(0.75), glass('#fff0d0', 0.3), { p: head, s: [0.8, 1.25, 0.8] });
  mesh(scene, new THREE.SphereGeometry(0.2, 20, 14), new THREE.MeshBasicMaterial({ color: col('#ffe2b0', 9) }), { p: head, cast: false });
  const beamMat = (c) => additive(new THREE.ShaderMaterial({
    side: THREE.DoubleSide,
    uniforms: { uColor: { value: col(c) } },
    vertexShader: `varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0); }`,
    fragmentShader: `varying vec2 vUv; uniform vec3 uColor;
      void main(){ gl_FragColor = vec4(uColor, smoothstep(0.0,0.5,vUv.x)*smoothstep(1.0,0.5,vUv.x)*vUv.y*vUv.y*0.42); }`,
  }));
  ['#ff3a3a', '#ff9a2a', '#ffe83a', '#3aff7a', '#3ac8ff', '#5a5aff', '#c05aff'].forEach((c, i) => {
    const end = V(-8.4 + i * 0.72, 0.03, 3.7 - i * 0.2);
    const side = V(0.34, 0, 0);
    const g = new THREE.BufferGeometry().setFromPoints([end.clone().sub(side), end.clone().add(side), head.clone().add(V(0.03, 0, 0)), head.clone().sub(V(0.03, 0, 0))]);
    g.setAttribute('uv', new THREE.Float32BufferAttribute([0, 0.45, 1, 0.45, 1, 1, 0, 1], 2));
    g.setIndex([0, 1, 2, 0, 2, 3]);
    mesh(scene, g, beamMat(c), { cast: false, receive: false });
  });

  // the other props, as clear crystal
  mesh(scene, new THREE.SphereGeometry(0.5, 12, 8), glass('#8fe0ff', 0.2), { p: [MOUSE.x, 0.14, MOUSE.z + 0.35], s: [0.68, 0.45, 1.02] });
  let by = 0;
  [[2.5, 0.42, 1.8, 0.12], [2.3, 0.3, 1.7, -0.1], [2.05, 0.36, 1.55, 0.04]].forEach(([w, h, d, rot], i) => {
    mesh(scene, roundedBox(w, h - 0.03, d, 0.05), glass(tints[i], 0.32), { p: [-7.35, by + h / 2, 3.0], r: [0, rot, 0] });
    by += h;
  });
  mesh(scene, roundedBox(2.1, 0.08, 2.7, 0.03), glass(tints[2], 0.14), { p: [-4.95, 0.05, 3.55], r: [0, 0.2, 0] });
  for (let i = 0; i < 6; i++) {
    const a = i * 1.1;
    mesh(scene, new THREE.OctahedronGeometry(1), glass(tints[i % 4], 0.45), { p: [6.75 + Math.cos(a) * 0.25, 0.9, 3.4 + Math.sin(a) * 0.25], s: [0.14, 0.95 + (i % 3) * 0.2, 0.14], r: [Math.sin(a) * 0.25, 0, -Math.cos(a) * 0.25] });
  }
  for (let i = 0; i < 11; i++) {
    const a = i * 2.4;
    mesh(scene, new THREE.OctahedronGeometry(1), glass(tints[i % 4], 0.3), { p: [6.6 + Math.sin(a) * 0.45, 1.1 + (i % 4) * 0.3, -0.9 + Math.cos(a) * 0.45], s: [0.28, 1.15, 0.28], r: [Math.cos(a) * 0.5, 0, -Math.sin(a) * 0.5] });
  }

  // ---- concentric frames of the four materials, turning around the glass ----------------
  const wood = walnutMaterial('wood-prism', 1.4);
  const stone = marbleMat('marble-prism');
  const gold = goldMat('prism-frame-gold', 0.25);
  const ink = new THREE.MeshStandardMaterial({ color: col('#06205a'), emissive: col('#0a2a80'), emissiveIntensity: 0.8, transparent: true, opacity: 0.4, depthWrite: false });
  const living = vineMat('vine-prism', '#13562e', '#4affc8', 1.5);
  const leafMat = new THREE.MeshStandardMaterial({ color: col('#2aa868'), roughness: 0.45, side: THREE.DoubleSide, emissive: col('#07442a') });
  const rings = [];
  const SPEC = [
    // scale, depth
    [1.3, -0.9], [1.42, -2.2], [1.52, 0.7], [1.66, -3.8], [1.72, 2.0], [1.95, -5.8], [2.0, 3.2], [2.35, -8.2],
    [2.3, 4.4], [2.85, -11], [2.65, 5.8], [3.5, -14.5],
  ];
  SPEC.forEach(([k, z], i) => {
    const g = new THREE.Group();
    g.position.set(0, SCREEN.cy, z);
    scene.add(g);
    const W = SCREEN.w * k, H = SCREEN.h * k, t = 0.17 + 0.025 * k;
    const bars = [[0, H / 2, W + t, t], [0, -H / 2, W + t, t], [-W / 2, 0, t, H - t], [W / 2, 0, t, H - t]];
    const kind = i % 4;
    if (kind === 0 || kind === 2) {
      for (const [x, y, w, h] of bars) mesh(g, roundedBox(w, h, t, t * 0.2), kind ? stone : wood, { p: [x, y, 0], cast: false });
      for (const sx of [-1, 1]) for (const sy of [-1, 1]) mesh(g, roundedBox(t * 1.6, t * 1.6, t * 1.25, t * 0.25), gold, { p: [(sx * W) / 2, (sy * H) / 2, 0], cast: false });
    } else if (kind === 1) {
      const B = new LineBatch();
      for (const [x, y, w, h] of bars) {
        mesh(g, unit, ink, { p: [x, y, 0], s: [w, h, t * 0.6], cast: false });
        B.box(V(x, y, 0), [w, h, t * 0.6], col('#58a6ff', 1.7), 0.02);
      }
      for (let m = -10; m <= 10; m++) {
        B.seg(V((m * W) / 21, H / 2 + t, 0), V((m * W) / 21, H / 2 + t * (m % 5 ? 1.6 : 2.4), 0), col('#ffbc45', 1.4), 0.012);
      }
      B.seg(V(-W / 2, -H / 2 - t * 1.8, 0), V(W / 2, -H / 2 - t * 1.8, 0), col('#ffbc45', 1.5), 0.016);
      B.build(g, { wave: 1, cycles: 36, maxPx: 3 });
    } else {
      const corners = [V(-W / 2, -H / 2, 0), V(W / 2, -H / 2, 0), V(W / 2, H / 2, 0), V(-W / 2, H / 2, 0)];
      for (let strand = 0; strand < 2; strand++) {
        const pts = [];
        for (let e = 0; e < 4; e++) {
          const a = corners[e], b = corners[(e + 1) % 4];
          for (let s = 0; s < 22; s++) {
            const u = s / 22, ang = u * PI2 * 4 + strand * Math.PI;
            const n = V(b.y - a.y, a.x - b.x, 0).normalize();
            pts.push(a.clone().lerp(b, u).addScaledVector(n, Math.cos(ang) * t * 0.55).add(V(0, 0, Math.sin(ang) * t * 0.55)));
          }
        }
        pts.push(pts[0].clone());
        mesh(g, tube(pts, t * 0.28, 420, 7), living, { cast: false });
      }
      const lv = [];
      for (let n = 0; n < 90; n++) {
        const e = n % 4, u = R();
        const p = corners[e].clone().lerp(corners[(e + 1) % 4], u);
        const q = new THREE.Quaternion().setFromEuler(new THREE.Euler(rr(-1, 1), rr(-3, 3), rr(-1, 1)));
        lv.push({ p, q, s: rr(0.3, 0.6) });
      }
      instanced(g, leafGeo(1.0, 0.5, 0.2), leafMat, lv);
    }
    rings.push({ g, i, z });
  });

  // streams of the four materials spiralling inward
  tints.forEach((c, j) => {
    for (let s = 0; s < 2; s++) {
      let prev = null;
      for (let i = 0; i <= 90; i++) {
        const u = i / 90, a = u * 5.2 + (j * 2 + s) * (PI2 / 8);
        const r = 13 - u * 6.6;
        const p = V(Math.cos(a) * r * 1.35, SCREEN.cy + Math.sin(a) * r * 0.85, -16 + u * 15);
        if (prev) L.seg(prev, p, col(c, 0.25 + u * 0.8), 0.02 + 0.025 * u);
        prev = p;
      }
    }
  });
  L.build(scene, { wave: 1, cycles: 45, maxPx: 3.5 });

  scene.add(new THREE.HemisphereLight(col('#7a6aff'), col('#2a1408'), 1.0));
  const warm = new THREE.DirectionalLight(col('#ffc080'), 2.2);
  warm.position.set(-8, 9, 10);
  scene.add(warm);
  const cool = new THREE.DirectionalLight(col('#5aa8ff'), 2.0);
  cool.position.set(11, 4, 3);
  scene.add(cool);
  const glow = new THREE.PointLight(col('#ffb86a'), 40, 20, 2);
  glow.position.set(0, 3.4, 1.4);
  scene.add(glow);
  const lamp = new THREE.PointLight(col('#ffd8a0'), 40, 20, 2);
  lamp.position.copy(head).add(V(0.5, -0.4, 0.8));
  scene.add(lamp);

  tints.forEach((c, j) => motes(scene, { count: 150, center: [0, 3.4, -2], box: [30, 16, 20], color: c, k: 2.2, size: 0.075, drift: 0.9, seed: 71 + j }));

  const update = (t) => {
    const ph = (t / DUR) * PI2;
    for (const r of rings) {
      // twist grows with depth, the whole stack slowly rolls
      r.g.rotation.z = 0.075 * Math.sin(ph * 5 - r.i * 0.55) + 0.025 * Math.sin(ph * 11 + r.i);
      r.g.position.z = r.z + 0.18 * Math.sin(ph * 9 + r.i * 0.9);
    }
  };
  return { scene, screen, exposure: 1.05, fallback: '#ffc070', update };
}
