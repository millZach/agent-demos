// Reality 3: Carrara marble and 24k gold under a baroque sky.
import * as THREE from 'three';
import {
  V, col, rng, mesh, roundedBox, curvedFrame, tube, leafGeo, instanced, backdrop, makeEnv, shadowLight,
  steam, motes, liquid, procMaterial, bend, additive, clock, PI2, NOISE,
} from '../common.js';
import { SCREEN, DESK, KB, KEYS, MUG, LAMP, MOUSE, screenZ } from '../layout.js';
import { makePortal } from '../portal.js';
import { keyLegends } from '../props.js';

export const marbleMat = (key, base = [0.72, 0.69, 0.63], vein = [0.12, 0.13, 0.15], scale = 1, rough = 0.3) => procMaterial(
  { color: col('#ffffff'), roughness: rough, clearcoat: 0.45, clearcoatRoughness: 0.22 },
  {
    key,
    physical: true,
    body: `
    vec3 q = vW * ${scale.toFixed(3)};
    vec3 w = vec3(fbm(q*0.55), fbm(q*0.55 + 19.0), fbm(q*0.55 + 37.0)) - 0.5;
    float a = abs(sin(dot(q, vec3(0.55, 0.8, 0.9)) + w.x*9.0 + w.y*4.0));
    float b = abs(sin(dot(q, vec3(-1.5, 0.6, 1.1)) + w.z*13.0 + 1.7));
    float big = pow(1.0 - a, 9.0) * smoothstep(0.25, 0.6, fbm(q*0.8 + 3.0));
    float thin = pow(1.0 - b, 26.0) * 0.75;
    float cloud = smoothstep(0.35, 0.75, fbm(q*1.7 + w*2.0));
    vec3 m = vec3(${base.join(',')}) * (0.86 + 0.2*cloud);
    m = mix(m, vec3(${vein.join(',')}), clamp(big*1.15 + thin*aa(dot(q, vec3(2.0))*3.0), 0.0, 0.92));
    float au = pow(1.0 - abs(sin(dot(q, vec3(0.9, -0.4, 0.5)) + w.y*11.0 + 4.0)), 60.0) * smoothstep(0.5, 0.62, fbm(q*0.4 + 8.0));
    diffuseColor.rgb = mix(m, vec3(1.0, 0.66, 0.24), au);
    pMetal = au;
    pRough = roughness + 0.12*cloud*0.4 + au*0.08;`,
  },
);

export const goldMat = (key, rough = 0.26) => procMaterial({ color: col('#ffc45e'), metalness: 1, roughness: rough }, {
  key,
  body: `float t = fbm(vW*3.1), s = fbm(vW*14.0);
    diffuseColor.rgb *= 0.72 + 0.5*t;
    pRough = roughness*0.6 + 0.3*t*t + 0.08*s;
    pHeight = s*0.006*aa(vW.x*14.0);`,
});

export function build(renderer) {
  const scene = new THREE.Scene();
  const R = rng(303);
  scene.environment = makeEnv(renderer, '#6d5a44', [
    [[9, 10, 6], [9, 9], '#fff0d2', 4.5],
    [[0, 16, -2], [20, 14], '#9fc4ff', 1.1],
    [[-10, 4, 8], [10, 8], '#ffcf94', 1.4],
    [[0, 1, 12], [20, 3], '#8a7256', 1.0],
  ]);
  scene.environmentIntensity = 0.7;
  backdrop(scene, `
    float h = d.y;
    vec3 sun = normalize(vec3(-0.35, 0.2, -0.9));
    c = mix(vec3(0.80,0.48,0.24), vec3(0.18,0.27,0.52), smoothstep(-0.02, 0.5, h));
    c = mix(vec3(0.24,0.16,0.1), c, smoothstep(-0.18, 0.03, h));
    float cl = fbm(vec3(d.x*3.0, h*9.0, d.z*3.0));
    c = mix(c, vec3(1.15,0.82,0.55), smoothstep(0.48,0.75,cl)*smoothstep(-0.02,0.12,h)*smoothstep(0.65,0.15,h));
    float s = max(dot(d, sun), 0.0);
    c += vec3(1.6,1.0,0.5)*pow(s, 24.0) + vec3(6.0,4.4,2.6)*pow(s, 900.0);`);

  const white = marbleMat('marble-white');
  const warm = marbleMat('marble-warm', [0.62, 0.5, 0.38], [0.2, 0.09, 0.05], 0.8);
  const noir = marbleMat('marble-noir', [0.025, 0.028, 0.034], [0.55, 0.52, 0.45], 0.55, 0.16);
  const gold = goldMat('gold', 0.26);
  const goldSoft = goldMat('gold-soft', 0.45);
  const alabaster = procMaterial({ color: col('#f3e2c4'), roughness: 0.24, clearcoat: 1, clearcoatRoughness: 0.1 }, {
    key: 'alabaster', physical: true,
    body: `float v = fbm(vW*vec3(2.0,5.0,2.0));
      diffuseColor.rgb *= 0.72 + 0.5*v;
      pEmit = vec3(0.32,0.15,0.045) * pow(v, 2.0);`,
  });
  const ball = new THREE.SphereGeometry(1, 14, 10);

  // desk slab with gilded mouldings
  const dw = DESK.x1 - DESK.x0, dd = DESK.z1 - DESK.z0, dz = (DESK.z0 + DESK.z1) / 2;
  mesh(scene, roundedBox(dw, DESK.thick, dd, 0.1, 4), white, { p: [0, -DESK.thick / 2, dz] });
  for (const y of [-0.06, -DESK.thick + 0.05]) {
    mesh(scene, roundedBox(dw + 0.12, 0.09, 0.09, 0.04), gold, { p: [0, y, DESK.z1 + 0.01] });
    for (const x of [DESK.x0 - 0.01, DESK.x1 + 0.01]) mesh(scene, roundedBox(0.09, 0.09, dd + 0.1, 0.04), gold, { p: [x, y, dz] });
  }
  mesh(scene, roundedBox(16.4, 1.0, 7.0, 0.06), warm, { p: [0, -1.05, 1.3] });
  const beads = [];
  for (let x = -8; x <= 8.01; x += 0.3) beads.push({ p: V(x, -0.62, 4.84), s: [0.085, 0.085, 0.085] });
  for (let x = -7.9; x <= 7.91; x += 0.4) beads.push({ p: V(x, -1.46, 4.82), s: [0.13, 0.07, 0.06] });
  instanced(scene, ball, gold, beads);
  const scroll = (cx, cy, z, size, dir, r = 0.045) => {
    const pts = [];
    for (let i = 0; i <= 50; i++) {
      const u = i / 50, a = u * Math.PI * 3.4, rad = size * (1 - u * 0.82);
      pts.push(V(cx + dir * Math.cos(a) * rad, cy + Math.sin(a) * rad, z));
    }
    mesh(scene, tube(pts, (u) => r * (1 - u * 0.65), 64, 8), gold, { cast: false });
  };
  for (const x of [-6.2, -3.1, 0, 3.1, 6.2]) {
    scroll(x - 0.65, -1.04, 4.86, 0.34, -1);
    scroll(x + 0.65, -1.04, 4.86, 0.34, 1);
    mesh(scene, new THREE.SphereGeometry(0.2, 20, 14), gold, { p: [x, -1.04, 4.82], s: [1, 1.25, 0.5] });
  }

  // fluted columns (desk legs and the colonnade)
  const fluted = (r, h, taper = 0.84) => {
    const g = new THREE.CylinderGeometry(r * taper, r, h, 96, 8);
    const p = g.attributes.position;
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i), z = p.getZ(i), rad = Math.hypot(x, z);
      if (rad < 0.001) continue;
      const k = (1 - 0.09 * Math.abs(Math.sin(Math.atan2(z, x) * 10))) * (1 + 0.05 * Math.cos((p.getY(i) / h) * Math.PI));
      p.setX(i, x * k); p.setZ(i, z * k);
    }
    g.computeVertexNormals();
    return g;
  };
  const column = (x, z, y0, h, r, stone) => {
    mesh(scene, fluted(r, h), stone, { p: [x, y0 + h / 2, z] });
    mesh(scene, new THREE.TorusGeometry(r * 1.1, r * 0.17, 12, 48), gold, { p: [x, y0 + r * 0.2, z], r: [Math.PI / 2, 0, 0] });
    mesh(scene, new THREE.TorusGeometry(r * 0.94, r * 0.13, 12, 48), gold, { p: [x, y0 + h, z], r: [Math.PI / 2, 0, 0] });
    mesh(scene, new THREE.CylinderGeometry(r * 1.4, r * 0.86, r * 0.8, 32), goldSoft, { p: [x, y0 + h + r * 0.42, z] });
    mesh(scene, roundedBox(r * 3, r * 0.36, r * 3, r * 0.06), stone, { p: [x, y0 + h + r * 1.0, z] });
    for (let i = 0; i < 8; i++) {
      const a = (i / 8) * PI2;
      mesh(scene, ball, gold, { p: [x + Math.cos(a) * r * 1.18, y0 + h + r * 0.55, z + Math.sin(a) * r * 1.18], s: [r * 0.22, r * 0.34, r * 0.22], cast: false });
    }
  };
  for (const x of [-8.0, 8.0]) for (const z of [-1.7, 4.4]) column(x, z, DESK.floor, 6.2, 0.5, white);
  for (const x of [-26, -17.5, -11, 11, 17.5, 26]) column(x, -9, DESK.floor, 21, Math.abs(x) > 12 ? 1.1 : 0.95, Math.abs(x) === 17.5 ? warm : white);
  for (const x of [-21, 21]) column(x, 8, DESK.floor, 17, 1.0, white);
  mesh(scene, roundedBox(60, 1.5, 3.0, 0.1), white, { p: [0, 15.9, -9] });
  mesh(scene, roundedBox(60.5, 0.25, 3.3, 0.08), gold, { p: [0, 15.05, -9] });
  mesh(scene, roundedBox(60.5, 0.3, 3.4, 0.08), gold, { p: [0, 16.75, -9] });
  const dentils = [];
  for (let x = -29; x <= 29; x += 0.9) dentils.push({ p: V(x, 15.5, -7.45), s: [0.45, 0.45, 0.3] });
  instanced(scene, roundedBox(1, 1, 1, 0.08, 2), goldSoft, dentils);
  // great arch behind the monitor
  for (const [r, th, m, z] of [[10.4, 0.62, white, -9], [9.65, 0.16, gold, -8.7], [11.15, 0.2, gold, -8.7]]) {
    mesh(scene, new THREE.TorusGeometry(r, th, 16, 120, Math.PI), m, { p: [0, 3.6, z] });
  }
  for (let i = 0; i <= 18; i++) {
    const a = (i / 18) * Math.PI;
    mesh(scene, new THREE.SphereGeometry(0.28, 16, 12), gold, { p: [Math.cos(a) * 10.4, 3.6 + Math.sin(a) * 10.4, -8.25], cast: false });
  }
  for (const x of [-10.4, 10.4]) column(x, -9, DESK.floor, 11, 0.62, warm);

  // checkered floor with brass inlay
  const floor = procMaterial({ color: col('#ffffff'), roughness: 0.12 }, {
    key: 'checker',
    body: `vec2 g = vW.xz/3.4; vec2 id = floor(g); float chk = mod(id.x+id.y, 2.0);
      float v = fbm(vec3(vW.xz*0.45 + id*3.1, 1.0));
      float vein = pow(1.0 - abs(sin((vW.x+vW.z)*0.9 + v*14.0)), 14.0);
      vec3 w = mix(vec3(0.55,0.5,0.44), vec3(0.045,0.04,0.045), chk) * (0.7 + 0.6*v);
      w = mix(w, mix(vec3(0.16,0.14,0.14), vec3(0.45,0.4,0.33), chk), vein*0.7);
      vec2 e = min(fract(g), 1.0-fract(g));
      float inlay = 1.0 - smoothstep(0.008, 0.008 + fwidth(g.x), min(e.x,e.y));
      diffuseColor.rgb = mix(w, vec3(0.9,0.6,0.22), inlay);
      pMetal = inlay; pRough = mix(0.12 + 0.1*v, 0.3, inlay);`,
  });
  mesh(scene, new THREE.PlaneGeometry(240, 240), floor, { p: [0, DESK.floor, 40], r: [-Math.PI / 2, 0, 0], cast: false });

  // gilded monitor
  const screen = makePortal(scene, '#ffc46a');
  curvedFrame(scene, gold, { t: 0.1, d: 0.36, z: -0.07, r: 0.045 });
  curvedFrame(scene, white, { t: 0.2, d: 0.28, z: -0.11, grow: 0.1 });
  curvedFrame(scene, gold, { t: 0.09, d: 0.38, z: -0.1, grow: 0.3, r: 0.04 });
  const back = roundedBox(SCREEN.w + 0.6, SCREEN.h + 0.6, 0.14, 0.05, 2, 40);
  back.translate(0, SCREEN.cy, -0.32);
  mesh(scene, bend(back), noir);
  const hw = SCREEN.w / 2 + 0.2, hh = SCREEN.h / 2 + 0.2, cy = SCREEN.cy;
  const pearls = [];
  for (let x = -hw; x <= hw + 0.01; x += (2 * hw) / 46) for (const y of [cy - hh, cy + hh]) pearls.push({ p: V(x, y, screenZ(x) + 0.05), s: 0.062 });
  for (let y = cy - hh; y <= cy + hh + 0.01; y += (2 * hh) / 26) for (const x of [-hw, hw]) pearls.push({ p: V(x, y, screenZ(x) + 0.05), s: 0.062 });
  instanced(scene, ball, gold, pearls);
  for (const sx of [-1, 1]) {
    for (const sy of [-1, 1]) {
      const x = sx * (hw + 0.14), y = cy + sy * (hh + 0.14), z = screenZ(x) + 0.08;
      mesh(scene, new THREE.TorusKnotGeometry(0.2, 0.052, 90, 10, 3, 5), gold, { p: [x, y, z], s: [1, 1, 0.5] });
      mesh(scene, ball, gold, { p: [x, y, z + 0.08], s: 0.11 });
    }
    scroll(sx * 0.95, cy + hh + 0.55, 0.0, 0.48, sx, 0.085);
    scroll(sx * 2.1, cy + hh + 0.34, 0.02, 0.27, -sx, 0.055);
    scroll(sx * 1.35, 0.55, -0.35, 0.55, sx, 0.1);
  }
  // shell crest
  for (let i = -5; i <= 5; i++) {
    const a = (i / 5) * 1.25;
    mesh(scene, tube([V(0, cy + hh + 0.2, -0.02), V(Math.sin(a) * 0.45, cy + hh + 0.2 + Math.cos(a) * 0.55, 0.08), V(Math.sin(a) * 0.85, cy + hh + 0.2 + Math.cos(a) * 0.95, -0.02)], (u) => 0.025 + 0.07 * Math.sin(u * Math.PI * 0.85), 24, 8), gold, { cast: false });
  }
  mesh(scene, new THREE.SphereGeometry(0.2, 24, 16), alabaster, { p: [0, cy + hh + 0.22, 0.1] });
  mesh(scene, fluted(0.34, 2.3, 0.8), gold, { p: [0, 1.3, -0.65] });
  mesh(scene, roundedBox(3.2, 0.16, 1.75, 0.05), noir, { p: [0, 0.08, -0.65] });
  mesh(scene, roundedBox(2.6, 0.14, 1.4, 0.05), gold, { p: [0, 0.22, -0.65] });

  // keyboard of marble tablets in gold settings
  mesh(scene, roundedBox(KB.w + 0.16, KB.caseTop, KB.d + 0.16, 0.06), noir, { p: [KB.cx, KB.caseTop / 2, KB.cz] });
  for (const y of [0.035, KB.caseTop - 0.01]) mesh(scene, roundedBox(KB.w + 0.21, 0.035, KB.d + 0.21, 0.015), gold, { p: [KB.cx, y, KB.cz] });
  const caps = new Map();
  for (const k of KEYS) {
    const id = k.w.toFixed(3);
    if (!caps.has(id)) caps.set(id, [roundedBox(k.w - 0.02, 0.15, k.d - 0.02, 0.045), roundedBox(k.w + 0.02, 0.06, k.d + 0.02, 0.02)]);
    const [top, rim] = caps.get(id);
    mesh(scene, rim, gold, { p: [k.x, KB.caseTop + 0.045, k.z] });
    mesh(scene, top, white, { p: [k.x, KB.caseTop + 0.15, k.z] });
  }
  keyLegends(scene, new THREE.MeshStandardMaterial({ color: col('#a9741f'), metalness: 0.8, roughness: 0.3 }), KB.caseTop + 0.227, 'Georgia, "Times New Roman", serif');

  // gold scarab mouse on a velvet-dark slab
  mesh(scene, roundedBox(1.5, 0.07, 2.0, 0.03), noir, { p: [MOUSE.x, 0.035, MOUSE.z + 0.35] });
  mesh(scene, new THREE.SphereGeometry(0.5, 32, 20), gold, { p: [MOUSE.x, 0.14, MOUSE.z + 0.35], s: [0.68, 0.44, 1.02] });
  mesh(scene, new THREE.TorusGeometry(0.3, 0.018, 8, 40, Math.PI), noir, { p: [MOUSE.x, 0.14, MOUSE.z + 0.35], r: [0, Math.PI / 2, 0], s: [1.65, 0.78, 1] });

  // alabaster coffee basin
  const profile = [[0, 0.02], [0.5, 0.02], [0.52, 0.1], [0.3, 0.2], [0.26, 0.34], [0.42, 0.46], [0.72, 0.66], [0.88, 0.98], [0.93, 1.24], [0.99, 1.3], [0.95, 1.37], [0.84, 1.36], [0.76, 1.22], [0.62, 0.86], [0.34, 0.66], [0, 0.62]].map(([a, b]) => new THREE.Vector2(a, b));
  const basin = new THREE.LatheGeometry(profile, 96);
  const bp = basin.attributes.position;
  for (let i = 0; i < bp.count; i++) {
    const x = bp.getX(i), z = bp.getZ(i), y = bp.getY(i);
    const k = y > 0.45 && y < 1.2 && Math.hypot(x, z) > 0.4 ? 1 + 0.05 * Math.abs(Math.sin(Math.atan2(z, x) * 12)) : 1;
    bp.setX(i, x * k); bp.setZ(i, z * k);
  }
  basin.computeVertexNormals();
  mesh(scene, basin, alabaster, { p: [MUG.x, 0.02, MUG.z] });
  mesh(scene, new THREE.TorusGeometry(0.975, 0.032, 10, 80), gold, { p: [MUG.x, 1.34, MUG.z], r: [Math.PI / 2, 0, 0] });
  mesh(scene, new THREE.TorusGeometry(0.45, 0.04, 10, 60), gold, { p: [MUG.x, 0.47, MUG.z], r: [Math.PI / 2, 0, 0] });
  for (const a of [0, Math.PI]) {
    mesh(scene, tube([V(0.9, 1.2, 0), V(1.28, 1.34, 0), V(1.34, 0.98, 0), V(1.08, 0.74, 0), V(0.78, 0.76, 0)], 0.055, 40, 10), gold, { p: [MUG.x, 0.02, MUG.z], r: [0, a, 0] });
  }
  liquid(scene, { x: MUG.x, y: 1.17, z: MUG.z, r: 0.75 });
  steam(scene, { x: MUG.x, y: 1.25, z: MUG.z, color: '#ffe9cf', k: 1.0, height: 3.2, width: 1.1, opacity: 0.38, count: 5, seed: 33 });

  // the lamp, now a gilded obelisk
  const ox = LAMP.base.x - 0.2, oz = LAMP.base.z - 0.2;
  for (const [s, y, m] of [[2.2, 0.13, noir], [1.8, 0.38, gold], [1.45, 0.65, white]]) mesh(scene, roundedBox(s, 0.26, s, 0.05), m, { p: [ox, y, oz] });
  mesh(scene, new THREE.CylinderGeometry(0.38, 0.66, 6.2, 4), gold, { p: [ox, 3.88, oz], r: [0, Math.PI / 4, 0] });
  for (const y of [1.4, 2.8, 4.2, 5.6]) {
    const half = (0.66 - 0.28 * ((y - 0.78) / 6.2)) / Math.SQRT2;
    mesh(scene, roundedBox(half * 2 + 0.14, 0.12, half * 2 + 0.14, 0.03), noir, { p: [ox, y, oz] });
    for (let i = 0; i < 5; i++) {
      mesh(scene, new THREE.TorusGeometry(0.085, 0.022, 6, i % 2 ? 4 : 14), goldSoft, { p: [ox - half * 0.0, y + 0.28 + i * 0.2, oz + half - 0.004 * i], cast: false });
    }
  }
  mesh(scene, new THREE.ConeGeometry(0.39, 0.75, 4), new THREE.MeshStandardMaterial({ color: col('#ffd27a'), metalness: 1, roughness: 0.18, emissive: col('#ff9d2e'), emissiveIntensity: 1.6 }), { p: [ox, 7.35, oz], r: [0, Math.PI / 4, 0], cast: false });
  mesh(scene, new THREE.TorusGeometry(0.62, 0.035, 8, 72), new THREE.MeshBasicMaterial({ color: col('#ffcb70', 4) }), { p: [ox, 7.4, oz], r: [Math.PI / 2, 0, 0], cast: false });
  for (let i = 0; i < 24; i++) {
    const a = (i / 24) * PI2;
    const m = mesh(scene, new THREE.ConeGeometry(0.035, i % 2 ? 0.5 : 0.95, 5), gold, { p: [ox + Math.cos(a) * 0.95, 7.4 + Math.sin(a) * 0.95, oz], cast: false });
    m.rotation.z = a - Math.PI / 2;
  }

  // stone tomes, golden quills, a laurel in an urn, an open tablet
  let by = 0;
  for (const [w, h, d, m, rot] of [[2.5, 0.42, 1.8, noir, 0.12], [2.3, 0.3, 1.7, warm, -0.1], [2.05, 0.36, 1.55, white, 0.04]]) {
    mesh(scene, roundedBox(w, h, d, 0.05), m, { p: [-7.35, by + h / 2, 3.0], r: [0, rot, 0] });
    mesh(scene, roundedBox(w * 0.16, h + 0.02, d + 0.02, 0.02), gold, { p: [-7.35 - w * 0.28, by + h / 2, 3.0], r: [0, rot, 0] });
    by += h;
  }
  for (const s of [-1, 1]) {
    mesh(scene, roundedBox(1.15, 0.2, 2.6, 0.08), white, { p: [-4.95 + s * 0.58, 0.1, 3.55 - s * 0.12], r: [0, 0.2, s * 0.06] });
    for (let i = 0; i < 12; i++) mesh(scene, roundedBox(0.75 - (i % 3) * 0.1, 0.012, 0.045, 0.004), goldSoft, { p: [-4.95 + s * 0.57 + (i - 6) * 0.036, 0.215, 2.62 + i * 0.16 - s * 0.12], r: [0, 0.2, 0], cast: false });
  }
  mesh(scene, new THREE.LatheGeometry([[0, 0], [0.38, 0], [0.4, 0.07], [0.14, 0.16], [0.12, 0.3], [0.4, 0.55], [0.48, 1.0], [0.52, 1.04], [0.46, 1.05], [0.4, 0.95]].map(([a, b]) => new THREE.Vector2(a, b)), 48), gold, { p: [6.75, 0, 3.4] });
  for (let i = 0; i < 4; i++) {
    const a = i * 1.7;
    const tip = V(6.75 + Math.cos(a) * 0.65, 2.5, 3.4 + Math.sin(a) * 0.5);
    mesh(scene, tube([V(6.75, 0.7, 3.4), V(6.75 + Math.cos(a) * 0.25, 1.6, 3.4 + Math.sin(a) * 0.2), tip], 0.025, 20, 6), gold);
    const q = new THREE.Quaternion().setFromUnitVectors(V(0, 0, 1), V(Math.cos(a) * 0.45, 1, Math.sin(a) * 0.4).normalize());
    mesh(scene, leafGeo(1.0, 0.34, 0.1), new THREE.MeshStandardMaterial({ color: col('#f6efe0'), roughness: 0.6, side: THREE.DoubleSide }), { p: [6.75 + Math.cos(a) * 0.33, 1.55, 3.4 + Math.sin(a) * 0.26] }).quaternion.copy(q);
  }
  mesh(scene, new THREE.LatheGeometry([[0, 0], [0.55, 0], [0.4, 0.2], [0.5, 0.45], [0.85, 0.95], [0.8, 1.15], [0.9, 1.22], [0.7, 1.25]].map(([a, b]) => new THREE.Vector2(a, b)), 48), white, { p: [6.6, 0, -0.9] });
  mesh(scene, new THREE.TorusGeometry(0.86, 0.04, 10, 60), gold, { p: [6.6, 1.2, -0.9], r: [Math.PI / 2, 0, 0] });
  const laurel = [];
  for (let i = 0; i < 150; i++) {
    const a = R() * PI2, u = R(), rad = (0.25 + 0.9 * Math.sin(u * Math.PI * 0.85)) * (0.5 + R() * 0.5);
    const q = new THREE.Quaternion().setFromEuler(new THREE.Euler(-0.5 - R() * 0.8, a, (R() - 0.5) * 1.2, 'YXZ'));
    laurel.push({ p: V(6.6 + Math.sin(a) * rad, 1.3 + u * 2.4, -0.9 + Math.cos(a) * rad), q, s: 0.4 + R() * 0.25 });
  }
  instanced(scene, leafGeo(1.0, 0.42, 0.2), new THREE.MeshStandardMaterial({ color: col('#e0a83e'), metalness: 0.95, roughness: 0.34, side: THREE.DoubleSide }), laurel, { cast: true });

  // statues of light: gilded spheres on pedestals flanking the room
  for (const x of [-13.5, 13.5]) {
    mesh(scene, roundedBox(2.4, 5, 2.4, 0.15), warm, { p: [x, DESK.floor + 2.5, -2.5] });
    mesh(scene, roundedBox(2.8, 0.4, 2.8, 0.1), gold, { p: [x, DESK.floor + 5.2, -2.5] });
    mesh(scene, new THREE.TorusKnotGeometry(0.95, 0.26, 160, 20, 2, 3), gold, { p: [x, DESK.floor + 6.9, -2.5] });
  }

  // sun and shafts of light
  scene.add(new THREE.HemisphereLight(col('#9fc0ff'), col('#a5764a'), 0.75));
  const sun = new THREE.DirectionalLight(col('#ffe0ae'), 2.6);
  sun.position.set(11, 17, 9);
  scene.add(shadowLight(sun, 4096, 18));
  const back1 = new THREE.DirectionalLight(col('#ffb060'), 0.45);
  back1.position.set(-14, 5, -9);
  scene.add(back1);
  const crown = new THREE.PointLight(col('#ffae4a'), 70, 20, 2);
  crown.position.set(ox, 7.4, oz + 0.9);
  scene.add(crown);

  const shaft = additive(new THREE.ShaderMaterial({
    side: THREE.DoubleSide,
    uniforms: { uTime: clock },
    vertexShader: `varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0); }`,
    fragmentShader: `varying vec2 vUv; uniform float uTime; ${NOISE}
      void main(){ float ph = uTime/45.0*6.2831853;
        float n = vnoise(vec3(vUv.x*9.0, cos(ph*3.0)*1.5, sin(ph*3.0)*1.5));
        float a = smoothstep(0.0,0.45,vUv.x)*smoothstep(1.0,0.55,vUv.x)*smoothstep(0.0,0.5,vUv.y)*smoothstep(1.0,0.6,vUv.y);
        gl_FragColor = vec4(1.0, 0.72, 0.38, a*n*n*0.16); }`,
  }));
  for (const [x, z, w, s] of [[-14, -7, 5, 0.5], [-7.5, -7.5, 3, 0.55], [14, -7, 6, 0.45], [20, -6, 3, 0.5]]) {
    mesh(scene, new THREE.PlaneGeometry(w, 30), shaft, { p: [x, 6, z], r: [0, 0, -s], cast: false, receive: false });
  }
  motes(scene, { count: 340, center: [0, 5, 2], box: [28, 14, 12], color: '#ffd08a', k: 1.4, size: 0.04, drift: 0.55, seed: 51 });

  return { scene, screen, exposure: 0.86, fallback: '#ffc46a' };
}
