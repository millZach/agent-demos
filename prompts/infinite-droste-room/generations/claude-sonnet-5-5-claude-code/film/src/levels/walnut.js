// Reality 1: warm late-night studio in walnut and brass.
import * as THREE from 'three';
import {
  V, col, rng, mesh, roundedBox, curvedFrame, tube, leafGeo, instanced, canvasTexture, backdrop,
  makeEnv, shadowLight, steam, motes, liquid, procMaterial, bend,
} from '../common.js';
import { SCREEN, DESK, KB, KEYS, MUG, LAMP, MOUSE } from '../layout.js';
import { makePortal } from '../portal.js';
import { keyLegends } from '../props.js';

export const walnutMaterial = (key, scale = 1, tint = '#ffffff', physical = true) => procMaterial(
  physical ? { color: col(tint), roughness: 0.4, clearcoat: 0.55, clearcoatRoughness: 0.28 } : { color: col(tint), roughness: 0.45 },
  {
    key,
    physical,
    body: `
    vec3 q = vW * ${scale.toFixed(3)};
    float warp = fbm(vec3(q.x*0.22, q.z*0.55, q.y*0.55));
    float figure = fbm(vec3(q.x*0.55 + 7.0, q.z*1.6, q.y*1.6));
    float rings = fract((q.z*1.25 + q.y*0.9) + warp*4.2);
    float late = smoothstep(0.0, 0.18, rings) * smoothstep(0.75, 0.3, rings);
    float f1 = q.z*34.0 + warp*70.0;
    float fine = mix(0.5, vnoise(vec3(q.x*2.2, f1, q.y*34.0)), aa(f1));
    float f2 = q.z*95.0 + warp*180.0;
    float pores = smoothstep(0.7, 0.85, vnoise(vec3(q.x*13.0, f2, q.y*95.0))) * aa(f2);
    vec3 dark = vec3(0.026, 0.011, 0.005), mid = vec3(0.10, 0.042, 0.016), lite = vec3(0.25, 0.115, 0.042);
    vec3 w = mix(mid, dark, late*0.85);
    w = mix(w, lite, smoothstep(0.5, 0.78, figure) * 0.75);
    w *= 0.72 + 0.56*fine;
    w *= 1.0 - 0.45*pores;
    diffuseColor.rgb *= w;
    pRough = 0.34 + 0.22*fine + 0.2*pores;
    pHeight = (fine*0.004 - pores*0.004) / ${scale.toFixed(3)};`,
  },
);

export function build(renderer) {
  const scene = new THREE.Scene();
  const R = rng(101);
  scene.environment = makeEnv(renderer, '#0a0709', [
    [[-8, 9, 7], [9, 7], '#ffbf80', 2.6],
    [[12, 5, -2], [5, 9], '#6f93ff', 1.3],
    [[0, 14, 2], [12, 8], '#5a4030', 1.0],
    [[1, 3, 12], [16, 3], '#3a2c22', 1.0],
  ]);
  scene.environmentIntensity = 0.55;
  backdrop(scene, `
    c = mix(vec3(0.012,0.007,0.008), vec3(0.03,0.022,0.035), smoothstep(-0.4,0.5,d.y));
    c += vec3(0.05,0.022,0.008) * exp(-pow(d.y*5.0, 2.0));
    c += vec3(0.05,0.04,0.03) * pow(vnoise(d*11.0), 5.0);`);

  const wood = walnutMaterial('wood-desk', 1);
  const woodDark = walnutMaterial('wood-dark', 0.8, '#8a7a74', false);
  const brass = procMaterial({ color: col('#d9a653'), metalness: 1, roughness: 0.27 }, {
    key: 'brass',
    body: `float s = vnoise(vec3(vW.x*3.0, vW.y*90.0, vW.z*3.0));
      float t = fbm(vW*2.3);
      diffuseColor.rgb *= 0.82 + 0.3*t;
      pRough = 0.2 + 0.18*mix(0.5, s, aa(vW.y*90.0)) + 0.12*t;`,
  });
  const brassShell = new THREE.MeshStandardMaterial({ color: col('#d9a653'), metalness: 1, roughness: 0.3, side: THREE.DoubleSide });
  const dark = new THREE.MeshStandardMaterial({ color: col('#17181c'), metalness: 0.75, roughness: 0.34 });
  const alu = new THREE.MeshStandardMaterial({ color: col('#3a3c42'), metalness: 0.9, roughness: 0.36 });
  const ceramic = new THREE.MeshPhysicalMaterial({ color: col('#e8dcc4'), roughness: 0.18, clearcoat: 1, clearcoatRoughness: 0.08 });

  // desk
  mesh(scene, roundedBox(DESK.x1 - DESK.x0, DESK.thick, DESK.z1 - DESK.z0, 0.14, 4), wood, { p: [0, -DESK.thick / 2, (DESK.z0 + DESK.z1) / 2] });
  mesh(scene, roundedBox(16.2, 0.75, 6.8, 0.08), woodDark, { p: [0, -0.92, 1.3] });
  for (const x of [-5.2, 5.2]) {
    mesh(scene, new THREE.CylinderGeometry(0.1, 0.1, 1.2, 16), brass, { p: [x, -0.92, 4.8], r: [0, 0, Math.PI / 2] });
  }
  for (const x of [-8.1, 8.1]) {
    for (const z of [-1.8, 4.5]) {
      mesh(scene, new THREE.CylinderGeometry(0.34, 0.2, 6.9, 24), woodDark, { p: [x, -4, z] });
      mesh(scene, new THREE.CylinderGeometry(0.22, 0.24, 0.55, 24), brass, { p: [x, -7.72, z] });
    }
  }

  // room
  const floor = procMaterial({ color: col('#ffffff'), roughness: 0.5 }, {
    key: 'floorboards',
    body: `float plank = floor(vW.x/2.2);
      float off = h31(vec3(plank, 3.0, 1.0))*17.0;
      float seg = floor((vW.z+off)/14.0);
      float tone = h31(vec3(plank, seg, 5.0));
      float g = fbm(vec3(vW.x*2.4, vW.z*0.18 + tone*20.0, 1.0));
      vec3 w = mix(vec3(0.022,0.012,0.007), vec3(0.075,0.036,0.017), g*1.2*(0.55+tone*0.8));
      float gap = smoothstep(0.012, 0.0, abs(fract(vW.x/2.2)-0.0)) + smoothstep(0.003,0.0,abs(fract((vW.z+off)/14.0)));
      diffuseColor.rgb = w*(1.0 - clamp(gap,0.0,1.0)*0.8);
      pRough = 0.38 + 0.25*g;`,
  });
  mesh(scene, new THREE.PlaneGeometry(220, 220), floor, { p: [0, DESK.floor, 40], r: [-Math.PI / 2, 0, 0], cast: false });
  const rug = procMaterial({ color: col('#ffffff'), roughness: 0.95 }, {
    key: 'rug',
    body: `vec2 q = vW.xz - vec2(0.0, 5.0);
      float b = max(abs(q.x)/13.0, abs(q.y)/9.0);
      vec3 base = vec3(0.06,0.012,0.012);
      float orn = step(0.5, fract(q.x*0.5 + abs(fract(q.y*0.5)-0.5)*2.0));
      if (b > 0.82) base = mix(vec3(0.16,0.09,0.035), vec3(0.025,0.03,0.07), orn);
      if (b > 0.93 || (b > 0.78 && b < 0.82)) base = vec3(0.2,0.13,0.06);
      float med = abs(fract(length(q*vec2(1.0,1.4))*0.45)-0.5);
      if (b < 0.78 && med < 0.08) base = vec3(0.12,0.06,0.025);
      diffuseColor.rgb = base * (0.75 + 0.5*mix(0.5, vnoise(vec3(q*22.0, 0.0)), aa(q.x*22.0)));`,
  });
  mesh(scene, new THREE.PlaneGeometry(26, 18), rug, { p: [0, DESK.floor + 0.04, 5], r: [-Math.PI / 2, 0, 0], cast: false });
  const plaster = procMaterial({ color: col('#27303f'), roughness: 0.92 }, {
    key: 'plaster',
    body: `float n = fbm(vW*0.7), g = vnoise(vW*14.0);
      diffuseColor.rgb *= 0.75 + 0.5*n;
      float panel = abs(fract(vW.x/5.5)-0.5);
      float low = step(vW.y, -1.2);
      diffuseColor.rgb *= mix(1.0, 0.55 + 0.2*step(0.06,panel), low);
      pHeight = (g*0.01)*aa(vW.x*14.0);`,
  });
  mesh(scene, new THREE.PlaneGeometry(220, 120), plaster, { p: [0, 40, -5.5], cast: false });
  mesh(scene, roundedBox(220, 0.35, 0.3, 0.05), woodDark, { p: [0, -1.1, -5.35], cast: false });

  // window onto the night city
  const city = new THREE.ShaderMaterial({
    vertexShader: `varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0); }`,
    fragmentShader: `varying vec2 vUv;
      float h(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7)))*43758.5453); }
      void main(){
        vec3 c = mix(vec3(0.045,0.04,0.09), vec3(0.006,0.01,0.03), smoothstep(0.2,0.9,vUv.y));
        for (int l=0; l<3; l++) {
          float fl = float(l);
          float x = vUv.x*(9.0+fl*4.0) + fl*3.7;
          float height = 0.18 + 0.3*h(vec2(floor(x), fl)) - fl*0.05;
          if (vUv.y < height) {
            c = vec3(0.006,0.007,0.014)*(1.0+fl*0.5);
            vec2 w = vec2(fract(x)*4.0, vUv.y*(55.0+fl*20.0));
            float lit = step(0.72, h(floor(w) + floor(x)*13.0 + fl*31.0));
            float box = step(0.25,fract(w.x))*step(0.35,fract(w.y));
            c += mix(vec3(1.0,0.62,0.25), vec3(0.45,0.7,1.0), step(0.8,h(floor(w).yx+fl)))*lit*box*0.7;
          }
        }
        vec2 s = vUv*vec2(60.0,70.0); float st = step(0.985, h(floor(s))) * step(length(fract(s)-0.5), 0.18) * step(0.55, vUv.y);
        c += st*0.8;
        vec2 m = (vUv - vec2(0.74,0.8))*vec2(1.0,1.15);
        c += vec3(0.9,0.93,1.0)*smoothstep(0.062,0.055,length(m)) + vec3(0.12,0.16,0.28)*exp(-length(m)*9.0);
        gl_FragColor = vec4(c, 1.0); }`,
  });
  mesh(scene, new THREE.PlaneGeometry(9, 10.5), city, { p: [13.5, 7.2, -5.42], cast: false, receive: false });
  for (const [x, y, w, h] of [[13.5, 12.55, 9.6, 0.35], [13.5, 1.85, 9.9, 0.45], [8.85, 7.2, 0.35, 10.9], [18.15, 7.2, 0.35, 10.9], [13.5, 7.2, 0.16, 10.5], [13.5, 7.9, 9, 0.16]]) {
    mesh(scene, roundedBox(w, h, 0.3, 0.05), woodDark, { p: [x, y, -5.3], cast: false });
  }

  // shelves and books
  const bookCols = ['#6b1f1a', '#1d3b57', '#8a6a2a', '#243f2d', '#3a2440', '#b7a387', '#7a3b1c', '#12161f'];
  const books = [];
  for (const [x0, x1, y] of [[-21, -9.5, 3.2], [-21, -9.5, 7.4], [-21, -9.5, 11.6], [20, 30, 3.2], [20, 30, 7.4]]) {
    mesh(scene, roundedBox(x1 - x0, 0.3, 1.7, 0.05), wood, { p: [(x0 + x1) / 2, y, -4.6] });
    let x = x0 + 0.3;
    while (x < x1 - 0.6) {
      const w = 0.22 + R() * 0.35, h = 1.6 + R() * 1.5;
      if (R() < 0.07) { x += 0.9; continue; }
      const lean = R() < 0.06 ? 0.18 : 0;
      books.push({ p: V(x + w / 2, y + 0.15 + h / 2, -4.5 - R() * 0.2), s: [w, h, 1.1 + R() * 0.2], r: [0, 0, lean], c: col(bookCols[Math.floor(R() * bookCols.length)]) });
      x += w + 0.015;
    }
  }
  const unit = roundedBox(1, 1, 1, 0.04, 2);
  instanced(scene, unit, new THREE.MeshStandardMaterial({ roughness: 0.6 }), books);
  instanced(scene, unit, brass, books.flatMap((b) => [0.27, -0.3].map((k) => ({ p: V(b.p.x, b.p.y + b.s[1] * k, b.p.z + b.s[2] / 2 + 0.005), s: [b.s[0] * 0.86, 0.045, 0.012], r: b.r }))));

  // framed prints
  const art = (seed, a, b) => canvasTexture(256, 320, (g, w, h) => {
    const r = rng(seed);
    g.fillStyle = a; g.fillRect(0, 0, w, h);
    for (let i = 0; i < 26; i++) {
      g.strokeStyle = b; g.globalAlpha = 0.15 + r() * 0.5; g.lineWidth = 1 + r() * 4;
      g.beginPath(); g.arc(w / 2, h * 0.6, 12 + i * 6, Math.PI * (1 + r() * 0.2), Math.PI * (2 - r() * 0.2)); g.stroke();
    }
    g.globalAlpha = 1; g.fillStyle = '#e8b36a'; g.beginPath(); g.arc(w / 2, h * 0.34, 34, 0, 7); g.fill();
  });
  for (const [x, y, w, h, seed, a, b] of [[-6.4, 9.3, 3, 3.8, 5, '#16233b', '#e6d3ac'], [6.1, 8.6, 2.6, 3.2, 9, '#3b1a16', '#f0c98a'], [-1.2, 12.5, 4.4, 3, 12, '#10302c', '#d8c79a']]) {
    mesh(scene, roundedBox(w + 0.35, h + 0.35, 0.2, 0.05), brass, { p: [x, y, -5.38] });
    mesh(scene, new THREE.PlaneGeometry(w, h), new THREE.MeshStandardMaterial({ map: art(seed, a, b), roughness: 0.7 }), { p: [x, y, -5.26], cast: false });
  }

  // monitor
  const screen = makePortal(scene, '#3a82ff');
  curvedFrame(scene, dark, { t: 0.17, d: 0.34, z: -0.07 });
  curvedFrame(scene, alu, { t: 0.035, d: 0.38, z: -0.09, grow: 0.17, r: 0.015 });
  const back = roundedBox(SCREEN.w + 0.3, SCREEN.h + 0.3, 0.14, 0.05, 2, 40);
  back.translate(0, SCREEN.cy, -0.27);
  mesh(scene, bend(back), dark);
  mesh(scene, roundedBox(0.75, 2.6, 0.22, 0.08), alu, { p: [0, 1.45, -0.62] });
  mesh(scene, roundedBox(3.1, 0.14, 1.7, 0.06), alu, { p: [0, 0.07, -0.65] });
  mesh(scene, new THREE.SphereGeometry(0.035, 12, 8), new THREE.MeshBasicMaterial({ color: col('#58a6ff', 4) }), { p: [0, SCREEN.cy - SCREEN.h / 2 - 0.09, 0.11], cast: false });

  // keyboard
  mesh(scene, roundedBox(KB.w + 0.14, KB.caseTop, KB.d + 0.14, 0.07), dark, { p: [KB.cx, KB.caseTop / 2, KB.cz] });
  mesh(scene, roundedBox(KB.w + 0.2, 0.05, KB.d + 0.2, 0.02), brass, { p: [KB.cx, 0.07, KB.cz] });
  mesh(scene, new THREE.PlaneGeometry(KB.w - 0.12, KB.d - 0.12), new THREE.MeshBasicMaterial({ color: col('#ff8a2a', 1.15) }),
    { p: [KB.cx, KB.caseTop + 0.002, KB.cz], r: [-Math.PI / 2, 0, 0], cast: false });
  const capGeo = new Map();
  const capFor = (w, d) => {
    const k = w.toFixed(3);
    if (!capGeo.has(k)) {
      const g = roundedBox(w, 0.19, d, 0.055, 3);
      const p = g.attributes.position;
      for (let i = 0; i < p.count; i++) if (p.getY(i) > 0) p.setXYZ(i, p.getX(i) * (1 - 0.045 / w), p.getY(i), p.getZ(i) * (1 - 0.06 / d));
      g.computeVertexNormals();
      capGeo.set(k, g);
    }
    return capGeo.get(k);
  };
  const cap = new THREE.MeshStandardMaterial({ color: col('#26252a'), roughness: 0.55, metalness: 0.15 });
  const accent = new THREE.MeshStandardMaterial({ color: col('#8c5a25'), roughness: 0.42, metalness: 0.5 });
  KEYS.forEach((k) => {
    mesh(scene, capFor(k.w, k.d), ['Esc', 'Enter', '←'].includes(k.label) ? accent : cap, { p: [k.x, KB.caseTop + 0.13, k.z] });
  });
  keyLegends(scene, new THREE.MeshBasicMaterial({ color: col('#ffc27a', 1.7) }), KB.caseTop + 0.2265);

  // mouse and mat
  mesh(scene, roundedBox(1.5, 0.05, 2.0, 0.02), new THREE.MeshStandardMaterial({ color: col('#14100e'), roughness: 0.85 }), { p: [MOUSE.x, 0.025, MOUSE.z + 0.35] });
  mesh(scene, new THREE.SphereGeometry(0.5, 32, 20), dark, { p: [MOUSE.x, 0.12, MOUSE.z + 0.35], s: [0.68, 0.42, 1.02] });
  mesh(scene, roundedBox(0.05, 0.05, 0.22, 0.025), brass, { p: [MOUSE.x, 0.33, MOUSE.z + 0.08] });

  // mug of coffee
  const profile = [[0, 0.02], [0.5, 0.02], [0.59, 0.07], [0.62, 0.22], [0.62, 1.28], [0.605, 1.35], [0.575, 1.36], [0.55, 1.32], [0.535, 0.3], [0.45, 0.22], [0, 0.22]].map(([a, b]) => new THREE.Vector2(a, b));
  mesh(scene, new THREE.LatheGeometry(profile, 64), ceramic, { p: [MUG.x, 0.06, MUG.z] });
  mesh(scene, tube([V(0.58, 1.1, 0), V(0.98, 1.05, 0), V(1.08, 0.72, 0), V(0.92, 0.38, 0), V(0.58, 0.32, 0)], 0.095, 40, 12), ceramic, { p: [MUG.x, 0.06, MUG.z] });
  mesh(scene, new THREE.CylinderGeometry(0.9, 0.9, 0.06, 48), woodDark, { p: [MUG.x, 0.03, MUG.z] });
  liquid(scene, { x: MUG.x, y: 1.28, z: MUG.z, r: 0.54 });
  steam(scene, { x: MUG.x, y: 1.32, z: MUG.z, color: '#e9ddd2', k: 0.85, height: 2.9, width: 0.75, opacity: 0.4, count: 4, seed: 21 });

  // desk lamp
  const L = LAMP;
  mesh(scene, new THREE.CylinderGeometry(0.85, 0.98, 0.2, 48), brass, { p: [L.base.x, 0.1, L.base.z] });
  mesh(scene, new THREE.TorusGeometry(0.62, 0.035, 10, 48), brass, { p: [L.base.x, 0.21, L.base.z], r: [Math.PI / 2, 0, 0] });
  const rod = (a, b, r) => {
    const m = mesh(scene, new THREE.CylinderGeometry(r, r, a.distanceTo(b), 16), brass, { p: a.clone().lerp(b, 0.5) });
    m.quaternion.setFromUnitVectors(V(0, 1, 0), b.clone().sub(a).normalize());
  };
  const root = V(L.base.x, 0.2, L.base.z);
  for (const dz of [-0.14, 0.14]) {
    rod(root.clone().add(V(0, 0, dz)), L.elbow.clone().add(V(0, 0, dz)), 0.065);
    rod(L.elbow.clone().add(V(0, 0, dz)), L.head.clone().add(V(0, 0, dz)), 0.065);
  }
  for (const p of [root, L.elbow, L.head]) {
    mesh(scene, new THREE.CylinderGeometry(0.17, 0.17, 0.48, 24), brass, { p, r: [Math.PI / 2, 0, 0] });
    mesh(scene, new THREE.SphereGeometry(0.075, 16, 12), dark, { p: p.clone().add(V(0, 0, 0.26)) });
  }
  const aimDir = L.aim.clone().sub(L.head).normalize();
  const shade = new THREE.Group();
  shade.position.copy(L.head);
  shade.quaternion.setFromUnitVectors(V(0, -1, 0), aimDir);
  scene.add(shade);
  const prof = (pts) => new THREE.LatheGeometry(pts.map(([a, b]) => new THREE.Vector2(a, b)), 56);
  mesh(shade, prof([[0.95, -1.15], [0.9, -1.05], [0.62, -0.6], [0.34, -0.22], [0.24, 0.05], [0.16, 0.2], [0, 0.22]]), brassShell, { cast: false });
  mesh(shade, prof([[0, 0.12], [0.18, 0.1], [0.32, -0.25], [0.59, -0.6], [0.88, -1.08], [0.93, -1.14]]),
    new THREE.MeshBasicMaterial({ color: col('#ffb25c', 2.2), side: THREE.BackSide }), { cast: false });
  mesh(shade, new THREE.SphereGeometry(0.27, 24, 16), new THREE.MeshBasicMaterial({ color: col('#ffdcae', 9) }), { p: [0, -0.62, 0], cast: false });
  mesh(shade, new THREE.TorusGeometry(0.945, 0.025, 8, 64), brass, { p: [0, -1.15, 0], r: [Math.PI / 2, 0, 0], cast: false });

  // notebook, pen, stacked books, pencil cup
  const paper = canvasTexture(512, 640, (g, w, h) => {
    const r = rng(7);
    g.fillStyle = '#e9dfc8'; g.fillRect(0, 0, w, h);
    g.strokeStyle = '#b9ad93'; g.lineWidth = 2;
    for (let y = 60; y < h; y += 34) { g.beginPath(); g.moveTo(30, y); g.lineTo(w - 30, y); g.stroke(); }
    g.strokeStyle = '#2b3550'; g.lineWidth = 2.5;
    for (let y = 55; y < 330; y += 34) {
      g.beginPath(); let x = 40; g.moveTo(x, y);
      const end = 200 + r() * 260;
      while (x < end) { g.quadraticCurveTo(x + 5, y - 6 - r() * 12, x + 11, y - r() * 5); x += 11 + (r() < 0.14 ? 14 : 0); g.moveTo(x, y - r() * 4); }
      g.stroke();
    }
    g.strokeRect(80, 380, 260, 160); g.strokeRect(120, 410, 180, 100); g.strokeRect(160, 440, 100, 55); g.strokeRect(190, 455, 50, 28);
    g.beginPath(); g.moveTo(80, 380); g.lineTo(190, 455); g.moveTo(340, 540); g.lineTo(240, 483); g.stroke();
  });
  mesh(scene, roundedBox(2.15, 0.14, 2.7, 0.03), new THREE.MeshStandardMaterial({ color: col('#3a1d12'), roughness: 0.5 }), { p: [-4.95, 0.07, 3.55], r: [0, 0.2, 0] });
  mesh(scene, new THREE.PlaneGeometry(1.95, 2.5), new THREE.MeshStandardMaterial({ map: paper, roughness: 0.85 }), { p: [-4.95, 0.146, 3.55], r: [-Math.PI / 2, 0, 0.2], cast: false });
  mesh(scene, new THREE.CylinderGeometry(0.06, 0.06, 1.9, 16), dark, { p: [-4.25, 0.21, 3.75], r: [Math.PI / 2, 0, -0.35] });
  mesh(scene, new THREE.CylinderGeometry(0.067, 0.067, 0.5, 16), brass, { p: [-3.99, 0.21, 3.04], r: [Math.PI / 2, 0, -0.35] });
  let by = 0;
  for (const [w, h, d, c, rot] of [[2.5, 0.42, 1.8, '#1d3b57', 0.12], [2.3, 0.3, 1.7, '#7a3b1c', -0.1], [2.05, 0.36, 1.55, '#243f2d', 0.04]]) {
    mesh(scene, roundedBox(w, h, d, 0.04), new THREE.MeshStandardMaterial({ color: col(c), roughness: 0.55 }), { p: [-7.35, by + h / 2, 3.0], r: [0, rot, 0] });
    mesh(scene, roundedBox(w - 0.1, h - 0.1, 0.06, 0.02), new THREE.MeshStandardMaterial({ color: col('#d9cdb0'), roughness: 0.8 }), { p: [-7.35 + Math.sin(rot) * d / 2, by + h / 2, 3.0 + Math.cos(rot) * d / 2], r: [0, rot, 0] });
    by += h;
  }
  mesh(scene, new THREE.CylinderGeometry(0.46, 0.4, 0.95, 32, 1, true), new THREE.MeshStandardMaterial({ color: col('#2f2018'), metalness: 0.3, roughness: 0.4, side: THREE.DoubleSide }), { p: [6.75, 0.48, 3.4] });
  for (let i = 0; i < 6; i++) {
    const a = i * 1.1;
    mesh(scene, new THREE.CylinderGeometry(0.05, 0.05, 1.7, 8), new THREE.MeshStandardMaterial({ color: col(['#c9923a', '#8d2f22', '#2d5b73', '#d6c9a8'][i % 4]), roughness: 0.5 }),
      { p: [6.75 + Math.cos(a) * 0.17, 0.95, 3.4 + Math.sin(a) * 0.17], r: [Math.sin(a) * 0.17, 0, -Math.cos(a) * 0.17] });
  }

  // potted plant
  const potP = V(6.6, 0, -0.9);
  mesh(scene, new THREE.CylinderGeometry(0.75, 0.55, 1.15, 40), new THREE.MeshStandardMaterial({ color: col('#8a4a2c'), roughness: 0.75 }), { p: [potP.x, 0.58, potP.z] });
  const leaves = [];
  for (let i = 0; i < 70; i++) {
    const a = R() * Math.PI * 2, h = 1.1 + R() * 2.4;
    const q = new THREE.Quaternion().setFromEuler(new THREE.Euler(-0.2 - R() * 0.9, a, (R() - 0.5) * 0.8, 'YXZ'));
    leaves.push({ p: V(potP.x + Math.sin(a) * R() * 0.45, h, potP.z + Math.cos(a) * R() * 0.45), q, s: 0.55 + R() * 0.55, c: col('#2c5a34', 0.6 + R() * 0.8) });
  }
  instanced(scene, leafGeo(1.1, 0.62, 0.25), new THREE.MeshStandardMaterial({ roughness: 0.55, side: THREE.DoubleSide }), leaves, { cast: true });
  for (let i = 0; i < 9; i++) {
    const a = i * 0.7;
    mesh(scene, tube([V(potP.x, 1.05, potP.z), V(potP.x + Math.sin(a) * 0.25, 2, potP.z + Math.cos(a) * 0.25), V(potP.x + Math.sin(a) * 0.6, 2.4 + (i % 3) * 0.45, potP.z + Math.cos(a) * 0.6)], 0.025, 16, 5),
      new THREE.MeshStandardMaterial({ color: col('#31462a'), roughness: 0.7 }));
  }

  // light
  scene.add(new THREE.HemisphereLight(col('#33406a'), col('#2a160c'), 0.75));
  const key = new THREE.SpotLight(col('#ffa95a'), 330, 40, 1.05, 0.75, 2);
  key.position.copy(L.head).addScaledVector(aimDir, 0.75);
  key.target.position.copy(L.aim);
  scene.add(shadowLight(key), key.target);
  const lampFill = new THREE.PointLight(col('#ff9a4a'), 26, 22, 2);
  lampFill.position.copy(L.head).addScaledVector(aimDir, 1.4);
  scene.add(lampFill);
  const rim = new THREE.DirectionalLight(col('#6f8fff'), 0.9);
  rim.position.set(14, 11, -3);
  scene.add(shadowLight(rim, 2048, 13));
  const fill = new THREE.DirectionalLight(col('#ffd2a6'), 0.55);
  fill.position.set(5, 8, 14);
  scene.add(fill);
  const spill = new THREE.PointLight(col('#2f6bff'), 14, 14, 2);
  spill.position.set(0.3, 2.6, 1.6);
  scene.add(spill);
  const shelfLight = new THREE.PointLight(col('#ff9c52'), 55, 18, 2);
  shelfLight.position.set(-13, 10, -2);
  scene.add(shelfLight);

  // floor lamp and picture lights, so the return to this room reads as warm gold from far off
  const shadeGlow = new THREE.MeshBasicMaterial({ color: col('#ffb461', 2.6), side: THREE.DoubleSide });
  for (const [x, z] of [[-24.5, -2.5], [24, -1.5]]) {
    mesh(scene, new THREE.CylinderGeometry(0.11, 0.11, 14, 10), brass, { p: [x, -1, z], cast: false });
    mesh(scene, new THREE.CylinderGeometry(1.0, 1.7, 2.1, 40, 1, true), shadeGlow, { p: [x, 6.6, z], cast: false });
    const l = new THREE.PointLight(col('#ffa24d'), 260, 34, 2);
    l.position.set(x, 6.4, z + 0.5);
    scene.add(l);
  }
  for (const [x, y] of [[-6.4, 11.6], [6.1, 10.6], [-1.2, 14.4]]) {
    mesh(scene, roundedBox(1.7, 0.2, 0.4, 0.08), brass, { p: [x, y, -4.95], cast: false });
    mesh(scene, roundedBox(1.5, 0.06, 0.22, 0.02), shadeGlow, { p: [x, y - 0.12, -4.93], cast: false });
    const l = new THREE.PointLight(col('#ffb766'), 16, 11, 2);
    l.position.set(x, y - 0.3, -4.2);
    scene.add(l);
  }
  const bounce = new THREE.PointLight(col('#ff9d55'), 190, 46, 2);
  bounce.position.set(-3, 15, 5);
  scene.add(bounce);

  motes(scene, { count: 260, center: [-3.5, 3, 1.5], box: [6, 5, 4], color: '#ffb468', k: 0.5, size: 0.025, drift: 0.35, seed: 31 });

  return { scene, screen, exposure: 1.08, fallback: '#3a82ff' };
}
