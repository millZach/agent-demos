// Reality 4: a bioluminescent greenhouse at night, grown over the same desk.
import * as THREE from 'three';
import {
  V, col, rng, mesh, roundedBox, curvedFrame, tube, leafGeo, instanced, backdrop, makeEnv, shadowLight,
  steam, motes, liquid, procMaterial, bend, additive, clock, PI2,
} from '../common.js';
import { SCREEN, DESK, KB, KEYS, MUG, LAMP, MOUSE, screenZ } from '../layout.js';
import { makePortal } from '../portal.js';
import { keyLegends } from '../props.js';

const CRACKS = /* glsl */ `
vec2 h22(vec2 p){ return fract(sin(vec2(dot(p,vec2(127.1,311.7)), dot(p,vec2(269.5,183.3))))*43758.5453); }
float cracks(vec2 p){ vec2 i = floor(p), f = fract(p); float d1 = 8.0, d2 = 8.0;
  for (int y=-1;y<=1;y++) for (int x=-1;x<=1;x++) { vec2 g = vec2(x,y); float d = length(g + h22(i+g) - f);
    if (d < d1) { d2 = d1; d1 = d; } else if (d < d2) d2 = d; }
  return d2 - d1; }
`;

export const vineMat = (key, base = '#123d22', glow = '#2affc8', k = 1.0) => procMaterial({ color: col(base), roughness: 0.5 }, {
  key,
  body: `float n = fbm(vW*5.0);
    float line = pow(1.0 - abs(sin(dot(vW, vec3(2.3,3.1,1.7)) + n*7.0)), 14.0);
    float pulse = pow(0.5 + 0.5*sin(dot(vW, vec3(0.8,1.1,0.9)) - uTime/45.0*6.2831853*18.0), 4.0);
    diffuseColor.rgb *= 0.6 + 0.9*n;
    pEmit = vec3(${col(glow).toArray().map((v) => v.toFixed(4))}) * line * (0.25 + 2.2*pulse) * ${k.toFixed(2)};
    pHeight = n*0.02*aa(vW.x*5.0);`,
});

export function build(renderer) {
  const scene = new THREE.Scene();
  const R = rng(404);
  const rr = (a, b) => a + R() * (b - a);
  scene.environment = makeEnv(renderer, '#04100f', [
    [[8, 10, -6], [5, 5], '#a8d8ff', 3.5],
    [[-10, 3, 6], [8, 8], '#17a07a', 1.0],
    [[0, 5, 12], [14, 4], '#2a1c48', 1.2],
    [[-6, 8, 2], [3, 3], '#ffc860', 3.0],
  ]);
  scene.environmentIntensity = 0.8;
  backdrop(scene, `
    float h = d.y;
    c = mix(vec3(0.004,0.02,0.022), vec3(0.003,0.008,0.028), smoothstep(0.0,0.5,h));
    c += vec3(0.01,0.085,0.06)*pow(fbm(d*2.4 + 2.0), 3.0)*1.6*exp(-pow(h*2.0,2.0));
    c += vec3(0.5,0.65,0.8)*pow(vnoise(d*160.0), 30.0)*smoothstep(-0.05,0.2,h);
    vec3 moon = normalize(vec3(0.32,0.2,-0.9));
    float m = max(dot(d,moon),0.0);
    c += vec3(0.9,1.0,1.1)*smoothstep(0.99935,0.99955,m)*(0.8+0.5*fbm(d*90.0)) + vec3(0.06,0.14,0.2)*pow(m,60.0);
    float jungle = fbm(vec3(atan(d.x,d.z)*9.0, h*14.0, 1.0));
    c = mix(c, vec3(0.002,0.012,0.009), smoothstep(0.02,-0.06, h - (jungle-0.5)*0.35));`);

  // surfaces
  const mossWood = procMaterial({ color: col('#ffffff'), roughness: 0.5, clearcoat: 0.6, clearcoatRoughness: 0.2 }, {
    key: 'mosswood', physical: true, pars: CRACKS,
    body: `vec3 q = vW;
      float warp = fbm(vec3(q.x*0.25, q.z*0.6, q.y));
      float g = fbm(vec3(q.x*0.8 + warp*3.0, q.z*7.0 + warp*9.0, q.y*7.0));
      vec3 wood = mix(vec3(0.006,0.007,0.006), vec3(0.055,0.032,0.018), g);
      float moss = smoothstep(0.47, 0.6, fbm(q*0.85 + 4.0) + (fbm(q*4.0)-0.5)*0.35);
      float tuft = fbm(q*17.0);
      vec3 green = mix(vec3(0.006,0.04,0.012), vec3(0.09,0.25,0.03), tuft*tuft*1.6);
      diffuseColor.rgb = mix(wood, green, moss);
      float cr = cracks(q.xz*0.75 + warp*1.5);
      float seam = (1.0 - smoothstep(0.0, 0.045, cr)) * (1.0 - moss);
      pEmit = vec3(0.05,0.75,0.6) * seam * (0.25 + 0.9*pow(0.5+0.5*sin(length(q.xz)*1.4 - uTime/45.0*6.2831853*12.0), 3.0));
      diffuseColor.rgb *= 1.0 - seam*0.8;
      pRough = mix(0.22 + 0.2*g, 0.95, moss);
      pHeight = moss*tuft*0.09*aa(q.x*17.0) - seam*0.02;`,
  });
  const soil = procMaterial({ color: col('#ffffff'), roughness: 0.6 }, {
    key: 'soil', pars: CRACKS,
    body: `float n = fbm(vW*0.9), fine = fbm(vW*6.0);
      float cr = cracks(vW.xz*0.38 + fbm(vW*0.5)*1.4);
      float moss = smoothstep(0.45,0.65, fbm(vW*0.35 + 9.0));
      diffuseColor.rgb = mix(vec3(0.012,0.014,0.016)*(0.5+n*1.4), vec3(0.01,0.055,0.018)*(0.4+fine*1.6), moss);
      float seam = 1.0 - smoothstep(0.0, 0.06, cr);
      pEmit = vec3(0.01,0.34,0.3) * seam * (1.0-moss) * (0.35 + pow(0.5+0.5*sin(length(vW.xz)*0.7 - uTime/45.0*6.2831853*9.0), 5.0)*2.0);
      pRough = mix(0.18 + 0.5*n, 0.95, moss);
      pHeight = (fine*0.06 + moss*0.1)*aa(vW.x*6.0) - seam*0.05;`,
  });
  const stone = procMaterial({ color: col('#ffffff'), roughness: 0.3, clearcoat: 1, clearcoatRoughness: 0.15 }, {
    key: 'wetstone', physical: true,
    body: `float n = fbm(vW*3.0), s = fbm(vW*13.0);
      float moss = smoothstep(0.55,0.68, fbm(vW*1.9+2.0));
      diffuseColor.rgb = mix(vec3(0.014,0.022,0.024)*(0.4+n*1.8), vec3(0.015,0.07,0.02)*(0.5+s), moss);
      pRough = mix(0.2+0.3*n, 0.9, moss);
      pHeight = (s*0.025 + n*0.02)*aa(vW.x*13.0);`,
  });
  const iron = new THREE.MeshStandardMaterial({ color: col('#10201d'), metalness: 0.85, roughness: 0.42 });
  const vine = vineMat('vine');
  const vine2 = vineMat('vine-bright', '#0f5a3a', '#58ffd8', 1.5);
  const stem = vineMat('stem', '#16331c', '#9dff6a', 0.45);
  const leafMat = new THREE.MeshStandardMaterial({ color: col('#ffffff'), roughness: 0.42, side: THREE.DoubleSide, emissive: col('#043a24'), emissiveIntensity: 0.9 });
  const crystal = new THREE.MeshPhysicalMaterial({ color: col('#bfefff'), roughness: 0.06, metalness: 0.15, transparent: true, opacity: 0.62, emissive: col('#2aa8ff'), emissiveIntensity: 0.55, flatShading: true, clearcoat: 1 });
  const crystalPink = crystal.clone();
  crystalPink.color = col('#ffd4f4'); crystalPink.emissive = col('#d63aa8');
  // petals are shaded from throat to tip and glow in their own colour
  const petalMat = (key, glow) => {
    const m = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.42, side: THREE.DoubleSide, emissive: col('#ffffff'), emissiveIntensity: glow });
    m.onBeforeCompile = (sh) => {
      sh.fragmentShader = sh.fragmentShader.replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance *= vColor.rgb;');
    };
    m.customProgramCacheKey = () => key;
    return m;
  };
  const petal = petalMat('petal-violet', 0.26);
  const petalGold = petalMat('petal-lantern', 0.7);
  const shadeGeo = (g, throat, mid, tip) => {
    const uv = g.attributes.uv, c = new Float32Array(uv.count * 3), out = new THREE.Color();
    const A = col(throat), B = col(mid), C = col(tip);
    for (let i = 0; i < uv.count; i++) {
      const u = uv.getX(i), v = uv.getY(i);
      if (u < 0.42) out.copy(A).lerp(B, u / 0.42);
      else out.copy(B).lerp(C, (u - 0.42) / 0.58);
      const vein = 0.72 + 0.28 * Math.abs(Math.cos(v * Math.PI * 4));
      out.multiplyScalar(v === 0.5 ? 1.15 : vein);
      c.set([out.r, out.g, out.b], i * 3);
    }
    g.setAttribute('color', new THREE.BufferAttribute(c, 3));
    return g;
  };
  const glowBall = (k, c) => new THREE.MeshBasicMaterial({ color: col(c, k) });
  const budCyan = glowBall(3.2, '#58ffe0'), budGold = glowBall(4.5, '#ffd26a'), budPink = glowBall(3, '#ff6ad0');
  const sphere = new THREE.SphereGeometry(1, 14, 10);

  const leaves = [], bigLeaves = [], buds = { cyan: [], gold: [], pink: [] };
  const greenTone = () => col(['#1f8a4a', '#2bb673', '#0f6a50', '#58b83a', '#128a7a'][Math.floor(R() * 5)], rr(0.55, 1.25));
  const addLeaf = (p, dir, s, list = leaves) => {
    const q = new THREE.Quaternion().setFromUnitVectors(V(0, 0, 1), dir.clone().normalize());
    q.multiply(new THREE.Quaternion().setFromAxisAngle(V(0, 0, 1), rr(-0.6, 0.6)));
    list.push({ p: p.clone(), q, s, c: greenTone() });
  };
  const growVine = (pts, r0, mat, { leavesEvery = 0.07, leafSize = 0.32, segs = 90, up = 0.35 } = {}) => {
    const curve = new THREE.CatmullRomCurve3(pts);
    mesh(scene, tube(curve, (u) => r0 * (1 - u * 0.75), segs, 7), mat, { cast: false });
    if (leavesEvery) {
      for (let u = 0.08; u < 0.99; u += leavesEvery * rr(0.6, 1.5)) {
        const p = curve.getPointAt(u), t = curve.getTangentAt(u);
        const side = new THREE.Vector3().crossVectors(t, V(0, 1, 0.01)).normalize().multiplyScalar(R() < 0.5 ? 1 : -1);
        side.y += rr(0, up) * 2;
        addLeaf(p, side, leafSize * rr(0.6, 1.4));
      }
    }
    return curve;
  };

  // desk, floor
  const dw = DESK.x1 - DESK.x0, dd = DESK.z1 - DESK.z0, dz = (DESK.z0 + DESK.z1) / 2;
  mesh(scene, roundedBox(dw, DESK.thick, dd, 0.22, 5), mossWood, { p: [0, -DESK.thick / 2, dz] });
  mesh(scene, roundedBox(16.2, 0.8, 6.8, 0.25, 4), stone, { p: [0, -0.95, 1.3] });
  for (const x of [-8, 8]) {
    for (const z of [-1.7, 4.4]) {
      mesh(scene, tube([V(x, -0.5, z), V(x + 0.25, -2.5, z - 0.15), V(x - 0.2, -5, z + 0.2), V(x + 0.1, -8, z)], (u) => 0.34 + 0.18 * u * u, 40, 10), mossWood);
      for (let k = 0; k < 2; k++) {
        const pts = [];
        for (let i = 0; i <= 14; i++) { const u = i / 14, a = u * 11 + k * Math.PI; pts.push(V(x + Math.cos(a) * 0.45, -8 + u * 7.6, z + Math.sin(a) * 0.45)); }
        growVine(pts, 0.1, vine, { leavesEvery: 0.09, leafSize: 0.5 });
      }
    }
  }
  mesh(scene, new THREE.PlaneGeometry(240, 240), soil, { p: [0, DESK.floor, 40], r: [-Math.PI / 2, 0, 0], cast: false });

  // moss tufts on the desk
  const blades = [];
  for (let i = 0; i < 5200; i++) {
    const x = rr(DESK.x0 + 0.1, DESK.x1 - 0.1), z = rr(DESK.z0 + 0.1, DESK.z1 - 0.05);
    if (Math.abs(x - KB.cx) < 3.4 && Math.abs(z - KB.cz) < 1.4) continue;
    if (Math.sin(x * 1.3) + Math.cos(z * 1.9 + x * 0.6) < 0.45) continue;
    blades.push({ p: V(x, 0.05, z), s: [rr(0.6, 1.4), rr(0.5, 1.8), rr(0.6, 1.4)], r: [rr(-0.5, 0.5), rr(0, PI2), rr(-0.5, 0.5)], c: col('#2f8a2c', rr(0.35, 1.5)) });
  }
  instanced(scene, new THREE.ConeGeometry(0.025, 0.16, 4), new THREE.MeshStandardMaterial({ roughness: 0.8, emissive: col('#062c0c') }), blades);

  // creeping vines across the desk
  for (let v = 0; v < 22; v++) {
    const pts = [];
    const side = v % 2 ? 1 : -1;
    let x = side * rr(5.8, 9.2), z = rr(-2.4, 5.2), a = Math.atan2(rr(-1, 1), -side);
    for (let i = 0; i < 8; i++) {
      pts.push(V(x, 0.05 + 0.1 * R(), z));
      a += rr(-0.8, 0.8);
      x += Math.cos(a) * 0.55; z += Math.sin(a) * 0.55;
      if (Math.abs(x - KB.cx) < 3.3 && Math.abs(z - KB.cz) < 1.3) z = z > KB.cz ? KB.cz + 1.5 : KB.cz - 1.4;
      z = Math.min(DESK.z1 - 0.1, Math.max(DESK.z0 + 0.1, z));
    }
    growVine(pts, rr(0.045, 0.1), v % 3 ? vine : vine2, { leavesEvery: 0.08, leafSize: 0.38 });
  }
  // vines spilling over the front edge
  for (let i = 0; i < 16; i++) {
    const x = -8.6 + i * 1.15 + rr(-0.4, 0.4), len = rr(1.0, 3.6);
    growVine([V(x, 0.08, DESK.z1 - 0.7), V(x + rr(-0.2, 0.2), 0.04, DESK.z1 + 0.1), V(x + rr(-0.3, 0.3), -len * 0.5, DESK.z1 + 0.25), V(x + rr(-0.5, 0.5), -len, DESK.z1 + 0.15)], 0.05, vine, { leavesEvery: 0.12, leafSize: 0.34, segs: 40, up: 0 });
    buds.cyan.push({ p: V(x, -len - 0.05, DESK.z1 + 0.18), s: rr(0.035, 0.07) });
  }

  // monitor woven out of vines
  const screen = makePortal(scene, '#2affc8');
  curvedFrame(scene, stone, { t: 0.14, d: 0.3, z: -0.1, r: 0.05 });
  const back = roundedBox(SCREEN.w + 0.3, SCREEN.h + 0.3, 0.14, 0.05, 2, 40);
  back.translate(0, SCREEN.cy, -0.29);
  mesh(scene, bend(back), stone);
  const hw = SCREEN.w / 2, hh = SCREEN.h / 2, cy = SCREEN.cy;
  const rectAt = (u, m) => {
    const W = 2 * (hw + m), H = 2 * (hh + m), P = 2 * (W + H);
    let d = (((u % 1) + 1) % 1) * P;
    if (d < W) return [-W / 2 + d, cy - H / 2, 0, -1];
    d -= W;
    if (d < H) return [W / 2, cy - H / 2 + d, 1, 0];
    d -= H;
    if (d < W) return [W / 2 - d, cy + H / 2, 0, 1];
    d -= W;
    return [-W / 2, cy + H / 2 - d, -1, 0];
  };
  for (let s = 0; s < 4; s++) {
    const pts = [];
    for (let i = 0; i <= 150; i++) {
      const u = i / 150, a = u * PI2 * 17 + s * 1.57;
      const [x, y, nx, ny] = rectAt(u + s * 0.011, 0.25);
      const o = Math.cos(a) * 0.23;
      pts.push(V(x + nx * o, y + ny * o, screenZ(x) + 0.02 + Math.sin(a) * 0.25));
    }
    mesh(scene, tube(pts, 0.095 + 0.028 * (s % 2), 600, 8), s % 2 ? vine2 : vine, { cast: false });
  }
  for (let i = 0; i < 240; i++) {
    const u = i / 240 + rr(-0.003, 0.003);
    const [x, y, nx, ny] = rectAt(u, 0.46);
    addLeaf(V(x, y, screenZ(x) + rr(-0.15, 0.12)), V(nx + rr(-0.7, 0.7), ny + rr(-0.7, 0.7), rr(-0.2, 0.55)), rr(0.28, 0.6));
  }
  // hanging tendrils below the top edge, outside the glass
  for (let i = 0; i < 14; i++) {
    const side = i % 2 ? 1 : -1, x = side * (hw + rr(0.35, 0.9)), y = cy + hh + rr(0, 0.4), len = rr(0.8, 2.8);
    growVine([V(x, y, 0.1), V(x + side * 0.15, y - len * 0.5, 0.2), V(x - side * 0.05, y - len, 0.12)], 0.025, vine2, { leavesEvery: 0.16, leafSize: 0.22, segs: 30, up: 0 });
    buds.cyan.push({ p: V(x - side * 0.05, y - len - 0.05, 0.12), s: rr(0.035, 0.065) });
  }
  const cluster = (p, n, size, mat) => {
    for (let i = 0; i < n; i++) {
      const dir = V(rr(-1, 1), rr(-0.4, 1), rr(-0.2, 1)).normalize();
      const len = size * rr(0.6, 1.35);
      const m = mesh(scene, new THREE.OctahedronGeometry(1), mat, { p: p.clone().addScaledVector(dir, len * 0.7), s: [len * 0.2, len, len * 0.2], cast: false });
      m.quaternion.setFromUnitVectors(V(0, 1, 0), dir);
    }
  };
  const orchid = (p, size, face = V(0, 0.2, 1), mat = petal) => {
    const g = new THREE.Group();
    g.position.copy(p);
    g.quaternion.setFromUnitVectors(V(0, 0, 1), face.clone().normalize());
    scene.add(g);
    const gold = mat === petalGold;
    const hues = gold ? ['#ff7a10', '#ffb43c', '#fff0b8'] : ['#ffd27a', '#8a1fb8', '#e3b8ff'];
    const part = (angle, len, wide, lift, curl, h, z = 0) => {
      const dir = V(Math.cos(angle), Math.sin(angle), lift).normalize();
      const x = V(0, 0, 1).cross(dir).normalize();
      const y = dir.clone().cross(x).normalize();
      const m = mesh(g, shadeGeo(leafGeo(size * len, size * wide, curl, 12), ...h), mat, { p: [0, 0, z], cast: false });
      m.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, y, dir));
    };
    for (const a of [90, 214, 326]) part((a * Math.PI) / 180, 1.05, 0.42, 0.18, 0.22, hues);
    for (const a of [18, 162]) part((a * Math.PI) / 180, 0.95, 0.82, 0.34, 0.3, hues, size * 0.04);
    part(-Math.PI / 2, 0.72, 0.62, 0.8, 0.55, gold ? hues : ['#ffe08a', '#e0248a', '#ff7ad0'], size * 0.08);
    mesh(g, sphere, budGold, { p: [0, -size * 0.03, size * 0.2], s: size * 0.085, cast: false });
    for (const s of [-1, 1]) mesh(g, sphere, budCyan, { p: [s * size * 0.07, size * 0.08, size * 0.24], s: size * 0.035, cast: false });
  };
  for (const [sx, sy] of [[-1, 1], [1, 1], [1, -1], [-1, -1]]) {
    const p = V(sx * (hw + 0.4), cy + sy * (hh + 0.3), screenZ(hw) + 0.1);
    if (sy > 0 === sx > 0) { orchid(p, 0.75); orchid(p.clone().add(V(-sx * 0.8, 0.12, -0.05)), 0.42); }
    else cluster(p, 9, 0.55, sx > 0 ? crystalPink : crystal);
  }
  mesh(scene, tube([V(0, 0.1, -0.9), V(0.25, 0.5, -0.65), V(-0.15, 0.9, -0.6), V(0, 1.2, -0.45)], 0.24, 30, 12), mossWood);
  for (let k = 0; k < 3; k++) {
    const pts = [];
    for (let i = 0; i <= 12; i++) { const u = i / 12, a = u * 9 + k * 2.1; pts.push(V(Math.cos(a) * (0.42 - u * 0.12), 0.05 + u * 1.15, -0.62 + Math.sin(a) * 0.36)); }
    growVine(pts, 0.07, vine2, { leavesEvery: 0.14, leafSize: 0.34, segs: 40 });
  }

  // keyboard of wet river stones with glowing glyphs
  mesh(scene, roundedBox(KB.w + 0.2, KB.caseTop, KB.d + 0.2, 0.09), mossWood, { p: [KB.cx, KB.caseTop / 2, KB.cz] });
  mesh(scene, new THREE.PlaneGeometry(KB.w - 0.1, KB.d - 0.1), glowBall(0.55, '#12c9a0'), { p: [KB.cx, KB.caseTop + 0.003, KB.cz], r: [-Math.PI / 2, 0, 0], cast: false });
  const caps = new Map();
  for (const k of KEYS) {
    const id = k.w.toFixed(3);
    if (!caps.has(id)) caps.set(id, roundedBox(k.w - 0.01, 0.19, k.d - 0.01, 0.09, 4));
    mesh(scene, caps.get(id), stone, { p: [k.x, KB.caseTop + 0.12, k.z] });
  }
  keyLegends(scene, new THREE.MeshBasicMaterial({ color: col('#6dffe0', 2.0) }), KB.caseTop + 0.22);
  for (let i = 0; i < 26; i++) {
    const k = KEYS[Math.floor(R() * KEYS.length)];
    const sx = k.x + (R() < 0.5 ? -1 : 1) * k.w * 0.45, h = rr(0.22, 0.62);
    const tip = V(sx + rr(-0.18, 0.18), KB.caseTop + 0.2 + h, k.z + rr(-0.15, 0.15));
    mesh(scene, tube([V(sx, KB.caseTop, k.z), V(sx + rr(-0.08, 0.08), KB.caseTop + h * 0.7, k.z), tip], (u) => 0.018 * (1 - u * 0.6), 14, 5), stem, { cast: false });
    buds[['cyan', 'gold', 'pink'][i % 3]].push({ p: tip, s: rr(0.028, 0.052) });
    addLeaf(V(sx, KB.caseTop + 0.2, k.z), V(rr(-1, 1), 0.5, rr(-1, 1)), rr(0.14, 0.24));
  }
  for (let i = 0; i < 9; i++) {
    const z0 = KB.cz + rr(-1.0, 1.0);
    const pts = [];
    for (let j = 0; j <= 9; j++) pts.push(V(KB.cx - 3.3 + j * 0.73, KB.caseTop + 0.06 + (j % 2) * 0.16 * R(), z0 + Math.sin(j * 1.7 + i) * 0.24));
    growVine(pts, 0.026, vine2, { leavesEvery: 0.2, leafSize: 0.16, segs: 60 });
  }

  // seed-pod mouse
  mesh(scene, new THREE.SphereGeometry(0.5, 28, 18), stone, { p: [MOUSE.x, 0.13, MOUSE.z + 0.35], s: [0.68, 0.45, 1.02] });
  for (const a of [-0.5, 0, 0.5]) {
    mesh(scene, tube([V(a * 0.1, 0.16, 0.52), V(a * 0.55, 0.42, 0.1), V(a * 0.3, 0.3, -0.38), V(0, 0.2, -0.52)], 0.022, 30, 6), vine2, { p: [MOUSE.x, 0, MOUSE.z + 0.35], cast: false });
  }

  // crystal chalice of glowing nectar
  const profile = [[0, 0.02], [0.52, 0.02], [0.2, 0.14], [0.14, 0.34], [0.55, 0.56], [0.68, 0.9], [0.66, 1.33], [0.61, 1.34], [0.6, 0.94], [0.45, 0.66], [0, 0.6]].map(([a, b]) => new THREE.Vector2(a, b));
  mesh(scene, new THREE.LatheGeometry(profile, 8), crystal, { p: [MUG.x, 0.04, MUG.z] });
  liquid(scene, { x: MUG.x, y: 1.14, z: MUG.z, r: 0.56, a: '#0a5a48', b: '#8affd8', glow: 1.8 });
  steam(scene, { x: MUG.x, y: 1.22, z: MUG.z, color: '#5affd0', k: 1.4, height: 2.8, width: 0.85, opacity: 0.36, count: 4, seed: 44 });
  cluster(V(MUG.x + 0.75, 0.05, MUG.z - 0.35), 7, 0.42, crystal);
  cluster(V(-3.6, 0.0, -1.5), 8, 0.6, crystalPink);
  cluster(V(3.3, 0.0, -1.7), 9, 0.7, crystal);

  // mossy stones where the books were, a lily pad for the notebook
  let by = 0;
  for (const [w, h, d, rot] of [[2.5, 0.46, 1.9, 0.12], [2.1, 0.36, 1.6, -0.3], [1.5, 0.4, 1.3, 0.3]]) {
    mesh(scene, roundedBox(w, h, d, 0.2, 4), stone, { p: [-7.35, by + h / 2, 3.0], r: [0, rot, 0] });
    by += h - 0.02;
  }
  orchid(V(-7.2, by + 0.12, 3.0), 0.7, V(0.2, 1, 0.5));
  mesh(scene, new THREE.CylinderGeometry(1.35, 1.35, 0.05, 40, 1, false, 0.3, PI2 - 0.55), new THREE.MeshStandardMaterial({ color: col('#0e5a30'), roughness: 0.3, emissive: col('#04301c') }), { p: [-4.95, 0.07, 3.6], s: [0.85, 1, 1] });
  for (let i = 0; i < 11; i++) {
    const a = 0.5 + i * 0.52;
    mesh(scene, tube([V(-4.95, 0.1, 3.6), V(-4.95 + Math.sin(a) * 0.62, 0.11, 3.6 + Math.cos(a) * 0.68), V(-4.95 + Math.sin(a) * 1.08, 0.1, 3.6 + Math.cos(a) * 1.26)], (u) => 0.022 * (1 - u * 0.8), 14, 5), vine2, { cast: false });
  }
  orchid(V(-4.7, 0.2, 3.5), 0.5, V(0.1, 1, 0.35), petalGold);

  // glowing reeds and a great blossom where the plant stood
  for (let i = 0; i < 18; i++) {
    const a = R() * PI2, h = rr(0.9, 2.1);
    const tip = V(6.75 + Math.cos(a) * rr(0.1, 0.55), h, 3.4 + Math.sin(a) * rr(0.1, 0.45));
    mesh(scene, tube([V(6.75, 0, 3.4), V(6.75 + Math.cos(a) * 0.12, h * 0.6, 3.4 + Math.sin(a) * 0.1), tip], 0.018, 14, 5), stem, { cast: false });
    buds[i % 4 ? 'cyan' : 'gold'].push({ p: tip, s: rr(0.04, 0.085) });
  }
  growVine([V(6.6, 0, -0.9), V(6.9, 1.2, -1), V(6.2, 2.1, -0.7), V(6.5, 3.0, -0.6)], 0.16, stem, { leavesEvery: 0.1, leafSize: 0.9 });
  orchid(V(6.5, 3.1, -0.55), 1.2, V(-0.25, 0.2, 1));
  orchid(V(7.9, 1.5, 0.3), 0.8, V(-0.4, 0.5, 1));

  // the lamp is a giant lantern flower
  growVine([V(LAMP.base.x, 0, LAMP.base.z), V(LAMP.base.x - 0.7, 2.2, 0.35), V(LAMP.elbow.x, 4.6, 0.3), V(-6.0, 6.3, 0.75), V(LAMP.head.x, 5.95, 0.95)], 0.3, stem, { leavesEvery: 0.07, leafSize: 0.75, segs: 90 });
  for (let k = 0; k < 2; k++) {
    const pts = [];
    for (let i = 0; i <= 14; i++) { const u = i / 14, a = u * 13 + k * Math.PI; pts.push(V(LAMP.base.x - 0.65 * Math.sin(u * 2.6) + Math.cos(a) * 0.36, u * 4.8, 0.4 + Math.sin(a) * 0.36)); }
    growVine(pts, 0.06, vine2, { leavesEvery: 0, segs: 90 });
  }
  const head = V(LAMP.head.x, 5.9, 0.95);
  for (let i = 0; i < 8; i++) {
    const a = (i / 8) * PI2;
    const g = leafGeo(1.7, 1.0, 0.1, 14);
    const p = g.attributes.position;
    for (let j = 0; j < p.count; j++) {
      const u = Math.max(0, p.getZ(j)) / 1.7;
      const radial = 0.16 + 0.62 * Math.sin(u * 1.7) + 0.35 * Math.pow(u, 5);
      const x = p.getX(j);
      p.setXYZ(j, Math.cos(a) * radial - Math.sin(a) * x * 0.8, -u * 1.45 + 0.1 * Math.pow(u, 4), Math.sin(a) * radial + Math.cos(a) * x * 0.8);
    }
    g.computeVertexNormals();
    mesh(scene, shadeGeo(g, '#ff7a10', '#ffb43c', '#fff0b8'), petalGold, { p: head, cast: false });
  }
  mesh(scene, sphere, glowBall(7, '#ffe0a0'), { p: [head.x, head.y - 0.75, head.z], s: 0.25, cast: false });
  for (let i = 0; i < 6; i++) {
    const a = (i / 6) * PI2;
    const tip = V(head.x + Math.cos(a) * 0.4, head.y - 1.85 - (i % 2) * 0.25, head.z + Math.sin(a) * 0.4);
    mesh(scene, tube([V(head.x, head.y - 0.6, head.z), V(head.x + Math.cos(a) * 0.15, head.y - 1.2, head.z + Math.sin(a) * 0.15), tip], 0.014, 16, 5), stem, { cast: false });
    buds.gold.push({ p: tip, s: 0.055 });
  }

  // iron and glass vault
  for (const z of [-9, -16, -25]) {
    for (const [r, th] of [[17, 0.24], [15.6, 0.1]]) mesh(scene, new THREE.TorusGeometry(r, th, 10, 120, Math.PI), iron, { p: [0, DESK.floor + 8, z] });
    for (const x of [-17, -15.6, 15.6, 17]) mesh(scene, new THREE.CylinderGeometry(0.14, 0.14, 8, 8), iron, { p: [x, DESK.floor + 4, z] });
    for (let i = 1; i < 16; i++) {
      const a = (i / 16) * Math.PI;
      const m = mesh(scene, new THREE.CylinderGeometry(0.05, 0.05, 1.4, 6), iron, { p: [Math.cos(a) * 16.3, DESK.floor + 8 + Math.sin(a) * 16.3, z], cast: false });
      m.rotation.z = a - Math.PI / 2;
    }
  }
  for (let i = 0; i <= 8; i++) {
    const a = (i / 8) * Math.PI;
    mesh(scene, new THREE.CylinderGeometry(0.09, 0.09, 17, 6), iron, { p: [Math.cos(a) * 17, DESK.floor + 8 + Math.sin(a) * 17, -17], r: [Math.PI / 2, 0, 0], cast: false });
  }
  for (let x = -12; x <= 12; x += 4) mesh(scene, new THREE.CylinderGeometry(0.07, 0.07, 28, 6), iron, { p: [x, 6, -25], cast: false });
  for (let y = -2; y <= 18; y += 5) mesh(scene, new THREE.CylinderGeometry(0.07, 0.07, 34, 6), iron, { p: [0, y, -25], r: [0, 0, Math.PI / 2], cast: false });

  // jungle bank behind the desk and along the sides
  for (let i = 0; i < 900; i++) {
    const x = rr(-24, 24), z = Math.abs(x) < 9.5 ? rr(-8.5, -3.2) : rr(-8.5, 4);
    const h = Math.abs(x) < 6 ? rr(0, 3.5) : rr(0, 9);
    const base = V(x, DESK.floor + h, z);
    addLeaf(base, V(rr(-1, 1), rr(-0.1, 1), rr(-0.2, 1)), rr(1.0, 2.8), bigLeaves);
    if (i % 17 === 0) buds[['cyan', 'pink', 'gold'][i % 3]].push({ p: base.clone().add(V(0, rr(0.5, 2), 0.5)), s: rr(0.07, 0.16) });
  }
  for (const [x, y, z, s] of [[-11, 1.5, -3.5, 1.7], [11.5, 2.5, -3.8, 2.0], [-13.5, 7, -6, 1.5], [14, -1, 1, 1.4], [9.6, 6.8, -4.5, 1.2]]) orchid(V(x, y, z), s, V(-x * 0.05, 0.2, 1), x > 10 ? petalGold : petal);

  // fern fronds arching overhead
  const pinnae = [];
  const frond = (a, b, c, size) => {
    const curve = new THREE.QuadraticBezierCurve3(a, b, c);
    mesh(scene, tube(curve, (u) => 0.11 * (1 - u * 0.85), 50, 7), stem, { cast: false });
    for (let u = 0.06; u < 0.98; u += 0.028) {
      const p = curve.getPoint(u), t = curve.getTangent(u);
      const side = new THREE.Vector3().crossVectors(t, V(0, 1, 0.2)).normalize();
      for (const s of [-1, 1]) {
        const dir = side.clone().multiplyScalar(s).addScaledVector(t, 0.55).add(V(0, -0.25, 0));
        addLeaf(p, dir, size * (1 - u * 0.65) * rr(0.85, 1.15), pinnae);
      }
    }
    buds.cyan.push({ p: c.clone(), s: 0.08 });
  };
  frond(V(-13, 0, 0), V(-10, 14, 3), V(-2.6, 9.2, 4.5), 2.0);
  frond(V(13, 0, -1), V(11, 13, 2), V(3.2, 8.4, 4), 1.9);
  frond(V(-12, -3, 5), V(-11, 9, 6), V(-6.8, 7.2, 6.5), 1.5);
  frond(V(12, -3, 5), V(11.5, 10, 6), V(6.8, 6.9, 7), 1.6);
  frond(V(-14, 4, -5), V(-7, 16, -3), V(1.5, 11.5, -1), 1.9);
  frond(V(14, 3, -6), V(9, 15, -4), V(4, 10.5, -3), 1.7);

  // two low fronds near the camera path: the dive passes underneath them
  frond(V(-13, 1.5, 7.5), V(-8.5, 9.6, 8.2), V(-0.8, 7.0, 7.4), 1.35);
  frond(V(13, 3.5, 6.5), V(7.5, 10.4, 7), V(1.6, 7.5, 6.2), 1.2);

  instanced(scene, leafGeo(1.0, 0.55, 0.22), leafMat, leaves, { cast: true });
  instanced(scene, leafGeo(1.0, 0.24, 0.14), leafMat, pinnae);
  instanced(scene, leafGeo(1.0, 0.5, 0.25), new THREE.MeshStandardMaterial({ roughness: 0.5, side: THREE.DoubleSide, color: col('#5a6a66') }), bigLeaves);
  instanced(scene, sphere, budCyan, buds.cyan);
  instanced(scene, sphere, budGold, buds.gold);
  instanced(scene, sphere, budPink, buds.pink);

  // light: moon, lantern, and the glow of living things
  scene.add(new THREE.HemisphereLight(col('#2a6a8a'), col('#06180e'), 1.0));
  const moon = new THREE.DirectionalLight(col('#9fd0ff'), 1.7);
  moon.position.set(9, 15, 4);
  scene.add(shadowLight(moon, 4096, 17));
  const rim = new THREE.DirectionalLight(col('#7a5cff'), 0.8);
  rim.position.set(-12, 6, -8);
  scene.add(rim);
  const lantern = new THREE.SpotLight(col('#ffbe5a'), 300, 36, 1.15, 0.8, 2);
  lantern.position.set(head.x, head.y - 1.0, head.z + 0.2);
  lantern.target.position.set(-2.2, 0, 2.8);
  scene.add(shadowLight(lantern), lantern.target);
  for (const [c, i, p] of [['#ffb04a', 26, [head.x, head.y - 1.3, head.z + 0.5]], ['#1affc0', 9, [0, 1.1, 3.2]], ['#2ad8ff', 16, [5.4, 2.2, 2.6]], ['#b45aff', 30, [6.4, 3.8, 1.2]], ['#18d8a0', 14, [-1, 2, 0.8]]]) {
    const l = new THREE.PointLight(col(c), i, 16, 2);
    l.position.set(...p);
    scene.add(l);
  }

  motes(scene, { count: 420, center: [0, 4.5, 1], box: [28, 12, 14], color: '#ffc94a', k: 3.0, size: 0.09, drift: 0.75, seed: 61 });
  motes(scene, { count: 240, center: [0, 3, 2], box: [20, 7, 9], color: '#4affd8', k: 1.6, size: 0.04, drift: 0.45, seed: 62 });

  return { scene, screen, exposure: 1.12, fallback: '#2affc8' };
}
