// Reality 2: the same room as a luminous cobalt-and-gold engineering drawing.
import * as THREE from 'three';
import {
  V, col, rng, mesh, roundedBox, canvasTexture, backdrop, makeEnv, additive, motes, clock, bend, tube, leafGeo, PI2, DUR, NOISE,
} from '../common.js';
import { SCREEN, DESK, KB, KEYS, MUG, LAMP, MOUSE, screenZ } from '../layout.js';
import { LineBatch } from '../lines.js';
import { makePortal } from '../portal.js';

const COBALT = col('#2f78ff', 1.5), SKY = col('#8fd4ff', 1.35), DEEP = col('#1c4fd0', 1.0), GOLD = col('#ffbc45', 1.55), PALE = col('#ffe6ac', 1.2);

export function build(renderer) {
  const scene = new THREE.Scene();
  const R = rng(202);
  scene.environment = makeEnv(renderer, '#020818', [[[0, 8, 10], [10, 4], '#3a7bff', 1.5]]);
  backdrop(scene, `
    float h = d.y;
    c = mix(vec3(0.0015,0.006,0.028), vec3(0.004,0.022,0.085), exp(-pow(h*2.4, 2.0)));
    c += vec3(0.0,0.012,0.04)*pow(fbm(d*3.0), 3.0);
    c += vec3(0.25,0.45,0.9)*pow(vnoise(d*190.0), 28.0)*0.6;`);

  // solid sapphire fills hide the lines behind them, so the drawing stays readable
  const fill = new THREE.ShaderMaterial({
    side: THREE.DoubleSide,
    polygonOffset: true, polygonOffsetFactor: 2, polygonOffsetUnits: 2,
    vertexShader: `varying vec3 vN, vP, vW;
      void main(){ vec4 w = vec4(position,1.0);
        #ifdef USE_INSTANCING
        w = instanceMatrix * w;
        #endif
        vW = (modelMatrix*w).xyz; vec4 mv = viewMatrix * vec4(vW,1.0); vP = mv.xyz; vN = normalMatrix * normal; gl_Position = projectionMatrix * mv; }`,
    fragmentShader: `varying vec3 vN, vP, vW;
      void main(){ float f = pow(1.0 - abs(dot(normalize(vN), normalize(-vP))), 2.0);
        float hatch = step(0.9, fract((vW.x + vW.y + vW.z)*5.0)) * (1.0 - smoothstep(0.15, 0.5, fwidth((vW.x+vW.y+vW.z)*5.0)));
        vec3 c = vec3(0.002,0.01,0.042) + vec3(0.01,0.09,0.38)*f + vec3(0.004,0.025,0.1)*hatch;
        gl_FragColor = vec4(c, 1.0); }`,
  });
  const solid = (geo, opts) => mesh(scene, geo, fill, { cast: false, receive: false, ...opts });

  // drafting grids on the floor and back wall
  const gridMat = (axis, k) => additive(new THREE.ShaderMaterial({
    side: THREE.DoubleSide,
    uniforms: { uTime: clock, uK: { value: k } },
    vertexShader: `varying vec3 vW; void main(){ vec4 w = modelMatrix*vec4(position,1.0); vW = w.xyz; gl_Position = projectionMatrix*viewMatrix*w; }`,
    fragmentShader: `varying vec3 vW; uniform float uTime, uK;
      float grid(vec2 p, float s){ vec2 q = p/s; vec2 w = fwidth(q); vec2 g = abs(fract(q-0.5)-0.5)/max(w, vec2(1e-4));
        return (1.0 - min(min(g.x,g.y), 1.0)) * (1.0 - smoothstep(0.25, 0.6, max(w.x,w.y))); }
      void main(){ vec2 p = ${axis === 'xz' ? 'vW.xz' : 'vW.xy'};
        float a = grid(p, 1.0)*0.13 + grid(p, 5.0)*0.55;
        float r = length(p - vec2(0.0, ${axis === 'xz' ? '2.0' : '3.4'}));
        float ph = fract(r*0.045 - uTime*9.0/${DUR.toFixed(1)});
        a *= exp(-r/46.0) * (1.0 + 2.2*pow(max(0.0, 1.0-abs(ph-0.5)*7.0), 2.0));
        gl_FragColor = vec4(vec3(0.05,0.24,1.0)*uK, a); }`,
  }));
  mesh(scene, new THREE.PlaneGeometry(220, 220), gridMat('xz', 1.0), { p: [0, DESK.floor, 30], r: [-Math.PI / 2, 0, 0], cast: false });
  mesh(scene, new THREE.PlaneGeometry(220, 120), gridMat('xy', 0.7), { p: [0, 40, -5.5], cast: false });

  const L = new LineBatch();
  const dw = DESK.x1 - DESK.x0, dd = DESK.z1 - DESK.z0, dz = (DESK.z0 + DESK.z1) / 2;

  // desk
  solid(new THREE.BoxGeometry(dw - 0.02, DESK.thick - 0.02, dd - 0.02), { p: [0, -DESK.thick / 2, dz] });
  L.box(V(0, -DESK.thick / 2, dz), [dw, DESK.thick, dd], SKY, 0.035);
  for (const m of [0.28, 0.36]) {
    L.poly([V(DESK.x0 + m, 0.005, DESK.z0 + m), V(DESK.x1 - m, 0.005, DESK.z0 + m), V(DESK.x1 - m, 0.005, DESK.z1 - m), V(DESK.x0 + m, 0.005, DESK.z1 - m)], DEEP, 0.012, true);
  }
  L.box(V(0, -0.92, 1.3), [16.2, 0.75, 6.8], COBALT, 0.022);
  for (const x of [-8.1, 8.1]) {
    for (const z of [-1.8, 4.5]) {
      for (const y of [-0.55, -2.5, -4.5, -6.5, -8]) L.circle(V(x, y, z), 0.2 + 0.14 * (y + 8) / 7.45, DEEP, 0.015);
      for (let i = 0; i < 6; i++) {
        const a = (i / 6) * PI2;
        L.seg(V(x + Math.cos(a) * 0.34, -0.55, z + Math.sin(a) * 0.34), V(x + Math.cos(a) * 0.2, -8, z + Math.sin(a) * 0.2), COBALT, 0.015);
      }
    }
  }

  // monitor
  const screen = makePortal(scene, '#58a6ff');
  const hw = SCREEN.w / 2, hh = SCREEN.h / 2, cy = SCREEN.cy;
  const rectPts = (m, z) => {
    const pts = [];
    const W = hw + m, H = hh + m;
    for (let i = 0; i <= 40; i++) { const x = -W + (2 * W * i) / 40; pts.push(V(x, cy + H, screenZ(x) + z)); }
    for (let i = 40; i >= 0; i--) { const x = -W + (2 * W * i) / 40; pts.push(V(x, cy - H, screenZ(x) + z)); }
    return pts;
  };
  L.poly(rectPts(0.0, 0.015), SKY, 0.02, true);
  L.poly(rectPts(0.17, 0.1), COBALT, 0.03, true);
  L.poly(rectPts(0.24, -0.26), DEEP, 0.015, true);
  for (const x of [-hw - 0.17, hw + 0.17]) for (const y of [cy - hh - 0.17, cy + hh + 0.17]) L.seg(V(x, y, screenZ(x) + 0.1), V(x * 1.01, y, screenZ(x) - 0.26), COBALT, 0.015);
  // frame fill with an opening for the glass
  for (const [w, h, x, y] of [[SCREEN.w + 0.3, 0.14, 0, cy + hh + 0.09], [SCREEN.w + 0.3, 0.14, 0, cy - hh - 0.09], [0.14, SCREEN.h + 0.04, -hw - 0.09, cy], [0.14, SCREEN.h + 0.04, hw + 0.09, cy]]) {
    const g = roundedBox(w, h, 0.2, 0.02, 1, w > 1 ? 30 : 1);
    g.translate(x, y, -0.07);
    solid(bend(g));
  }
  solid(new THREE.BoxGeometry(0.72, 2.55, 0.2), { p: [0, 1.45, -0.62] });
  L.box(V(0, 1.45, -0.62), [0.75, 2.6, 0.22], COBALT, 0.018);
  solid(new THREE.BoxGeometry(3.08, 0.12, 1.68), { p: [0, 0.07, -0.65] });
  L.box(V(0, 0.07, -0.65), [3.1, 0.14, 1.7], SKY, 0.018);
  for (const x of [-0.37, 0.37]) L.seg(V(x, 0.15, -0.5), V(-x, 2.7, -0.5), DEEP, 0.008);

  // keyboard
  solid(new THREE.BoxGeometry(KB.w + 0.12, KB.caseTop - 0.02, KB.d + 0.12), { p: [KB.cx, KB.caseTop / 2, KB.cz] });
  L.box(V(KB.cx, KB.caseTop / 2, KB.cz), [KB.w + 0.14, KB.caseTop, KB.d + 0.14], SKY, 0.016);
  const lifted = new Set(['Q', 'H', 'Enter', 'Esc', 'M', '8', 'T']);
  const outline = (batch, k, y0, y1, color) => {
    const rect = (w, d, y) => [V(k.x - w / 2, y, k.z - d / 2), V(k.x + w / 2, y, k.z - d / 2), V(k.x + w / 2, y, k.z + d / 2), V(k.x - w / 2, y, k.z + d / 2)];
    const lo = rect(k.w, k.d, y0), hi = rect(k.w - 0.05, k.d - 0.06, y1);
    batch.poly(hi, color, 0.009, true);
    batch.poly(lo, DEEP, 0.007, true);
    for (let i = 0; i < 4; i++) batch.seg(lo[i], hi[i], DEEP, 0.006);
  };
  const keyText = [];
  for (const k of KEYS) {
    const up = lifted.has(k.label);
    if (!up) {
      solid(new THREE.BoxGeometry(k.w - 0.07, 0.15, k.d - 0.07), { p: [k.x, KB.caseTop + 0.08, k.z] });
      outline(L, k, KB.caseTop + 0.005, KB.caseTop + 0.2, COBALT);
      keyText.push(k);
    } else {
      L.poly([V(k.x - k.w / 2, KB.caseTop + 0.01, k.z - k.d / 2), V(k.x + k.w / 2, KB.caseTop + 0.01, k.z - k.d / 2), V(k.x + k.w / 2, KB.caseTop + 0.01, k.z + k.d / 2), V(k.x - k.w / 2, KB.caseTop + 0.01, k.z + k.d / 2)], GOLD, 0.008, true);
    }
  }
  // keycaps lifted out and turning
  const floating = [];
  KEYS.filter((k) => lifted.has(k.label)).forEach((k, i) => {
    const g = new THREE.Group();
    g.position.set(k.x, 0.95 + 0.25 * (i % 3), k.z);
    scene.add(g);
    const b = new LineBatch();
    outline(b, { ...k, x: 0, z: 0 }, -0.1, 0.1, GOLD);
    b.seg(V(-k.w / 2, 0.1, -k.d / 2), V(k.w / 2, 0.1, k.d / 2), PALE, 0.004);
    b.seg(V(k.w / 2, 0.1, -k.d / 2), V(-k.w / 2, 0.1, k.d / 2), PALE, 0.004);
    b.build(g, { wave: 0, maxPx: 3 });
    L.seg(V(k.x, KB.caseTop + 0.02, k.z), V(k.x, g.position.y - 0.12, k.z), GOLD.clone().multiplyScalar(0.45), 0.004);
    floating.push({ g, y: g.position.y, i });
  });

  // text
  const text = (str, p, { h = 0.32, color = '#ffd27a', k = 1.5, ry = 0, rx = 0, rz = 0, weight = 500 } = {}) => {
    const px = 96;
    const probe = document.createElement('canvas').getContext('2d');
    probe.font = `${weight} ${px}px Consolas, "Courier New", monospace`;
    const w = Math.ceil(probe.measureText(str).width) + 24;
    const tex = canvasTexture(w, 128, (g) => {
      g.font = `${weight} ${px}px Consolas, "Courier New", monospace`;
      g.textBaseline = 'middle'; g.fillStyle = color; g.fillText(str, 12, 66);
    });
    const mat = additive(new THREE.MeshBasicMaterial({ map: tex, color: new THREE.Color(k, k, k), side: THREE.DoubleSide }));
    const m = mesh(scene, new THREE.PlaneGeometry((h * w) / 128, h), mat, { p, r: [rx, ry, rz], cast: false });
    m.renderOrder = 4;
    return m;
  };
  for (const k of keyText) {
    if (k.label) text(k.label, [k.x, KB.caseTop + 0.205, k.z], { h: k.label.length > 1 ? 0.11 : 0.19, color: '#bfe2ff', rx: -Math.PI / 2, k: 1.1 });
  }

  const arrow = (from, to, color) => {
    const dir = to.clone().sub(from).normalize();
    const side = new THREE.Vector3().crossVectors(dir, V(0.001, 0, 1)).normalize();
    for (const s of [1, -1]) L.seg(from, from.clone().addScaledVector(dir, 0.22).addScaledVector(side, 0.07 * s), color, 0.014);
  };
  // dimension line between a and b, pushed out by off
  const dim = (a, b, off, label, h = 0.34) => {
    const A = a.clone().add(off), B = b.clone().add(off);
    L.seg(a, A.clone().addScaledVector(off, 0.15), GOLD.clone().multiplyScalar(0.5), 0.008);
    L.seg(b, B.clone().addScaledVector(off, 0.15), GOLD.clone().multiplyScalar(0.5), 0.008);
    L.seg(A, B, GOLD, 0.014);
    arrow(A, B, GOLD);
    arrow(B, A, GOLD);
    const mid = A.clone().add(B).multiplyScalar(0.5).addScaledVector(off.clone().normalize(), h * 0.75);
    const vertical = Math.abs(b.y - a.y) > Math.abs(b.x - a.x) && Math.abs(b.y - a.y) > Math.abs(b.z - a.z);
    text(label, mid.toArray(), { h, rz: vertical ? Math.PI / 2 : 0 });
  };
  dim(V(DESK.x0, 0, DESK.z1), V(DESK.x1, 0, DESK.z1), V(0, -1.5, 0.35), '1800.0', 0.5);
  dim(V(-hw, cy + hh, screenZ(hw)), V(hw, cy + hh, screenZ(hw)), V(0, 0.75, 0), 'W 800.0  16:9', 0.36);
  dim(V(hw, cy - hh, screenZ(hw)), V(hw, cy + hh, screenZ(hw)), V(0.85, 0, 0), '450.0', 0.34);
  dim(V(MUG.x - MUG.r, MUG.h, MUG.z), V(MUG.x + MUG.r, MUG.h, MUG.z), V(0, 0.75, 0), 'Ø124', 0.27);
  dim(V(KB.cx - KB.w / 2, 0.05, KB.cz + KB.d / 2), V(KB.cx + KB.w / 2, 0.05, KB.cz + KB.d / 2), V(0, 0, 0.75), '625.0', 0.3);
  dim(V(LAMP.base.x - 1, 0, LAMP.base.z), V(LAMP.base.x - 1, LAMP.head.y, LAMP.base.z), V(-0.9, 0, 0), 'H 535', 0.36);
  dim(V(DESK.x1, 0, DESK.z0), V(DESK.x1, 0, DESK.z1), V(0.8, 0, 0), '800', 0.42);

  // mug: rings, meridians, handle
  solid(new THREE.CylinderGeometry(MUG.r - 0.015, MUG.r - 0.03, MUG.h - 0.04, 48), { p: [MUG.x, 0.06 + MUG.h / 2, MUG.z] });
  for (const y of [0.07, 0.3, 0.75, 1.2, 1.42]) L.circle(V(MUG.x, y, MUG.z), MUG.r, y > 1.3 || y < 0.1 ? SKY : DEEP, y > 1.3 || y < 0.1 ? 0.02 : 0.009);
  L.circle(V(MUG.x, 1.43, MUG.z), 0.535, COBALT, 0.012);
  for (let i = 0; i < 12; i++) {
    const a = (i / 12) * PI2;
    L.seg(V(MUG.x + Math.cos(a) * MUG.r, 0.07, MUG.z + Math.sin(a) * MUG.r), V(MUG.x + Math.cos(a) * MUG.r, 1.42, MUG.z + Math.sin(a) * MUG.r), DEEP, 0.007);
  }
  const hnd = new THREE.CatmullRomCurve3([V(0.58, 1.16, 0), V(0.98, 1.11, 0), V(1.1, 0.78, 0), V(0.92, 0.44, 0), V(0.58, 0.38, 0)].map((p) => p.add(V(MUG.x, 0, MUG.z))));
  for (const o of [-0.09, 0.09]) L.poly(hnd.getPoints(30).map((p) => p.clone().add(V(0, 0, o))), COBALT, 0.012);
  L.circle(V(MUG.x, 0.02, MUG.z), 0.9, COBALT, 0.012);
  // steam drawn as two turning helices
  const helix = new THREE.Group();
  helix.position.set(MUG.x, 1.45, MUG.z);
  scene.add(helix);
  const hb = new LineBatch();
  for (const ph of [0, Math.PI]) {
    const pts = [];
    for (let i = 0; i <= 90; i++) { const u = i / 90, a = u * 11 + ph; pts.push(V(Math.cos(a) * (0.1 + u * 0.32), u * 2.3, Math.sin(a) * (0.1 + u * 0.32))); }
    hb.poly(pts, ph ? PALE : SKY, 0.009);
  }
  hb.build(helix, { wave: 0, maxPx: 2.5, glow: 0.8 });

  // lamp with Bézier handles
  const rod = (a, b) => {
    for (const z of [-0.14, 0.14]) {
      for (const o of [-0.055, 0.055]) L.seg(a.clone().add(V(o, 0, z)), b.clone().add(V(o, 0, z)), COBALT, 0.012);
    }
  };
  const root = V(LAMP.base.x, 0.2, LAMP.base.z);
  rod(root, LAMP.elbow); rod(LAMP.elbow, LAMP.head);
  for (const p of [root, LAMP.elbow, LAMP.head]) { L.circle(p, 0.22, SKY, 0.018, 'z', 32); L.circle(p, 0.07, GOLD, 0.012, 'z', 16); }
  for (const y of [0.02, 0.2]) L.circle(V(LAMP.base.x, y, LAMP.base.z), y > 0.1 ? 0.85 : 0.98, SKY, 0.018);
  const aim = LAMP.aim.clone().sub(LAMP.head).normalize();
  const sq = new THREE.Quaternion().setFromUnitVectors(V(0, -1, 0), aim);
  const shadeRings = [[0.2, 0.2], [0.34, -0.22], [0.62, -0.6], [0.95, -1.15]].map(([r, y]) => {
    const pts = [];
    for (let i = 0; i < 40; i++) { const a = (i / 40) * PI2; pts.push(V(Math.cos(a) * r, y, Math.sin(a) * r).applyQuaternion(sq).add(LAMP.head)); }
    L.poly(pts, y < -1 ? SKY : COBALT, y < -1 ? 0.022 : 0.01, true);
    return pts;
  });
  for (let i = 0; i < 40; i += 5) L.poly(shadeRings.map((r) => r[i]), DEEP, 0.01);
  const cone = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.93, 1.35, 40, 1, true), fill);
  cone.quaternion.copy(sq);
  cone.position.copy(LAMP.head).addScaledVector(aim, 0.48);
  scene.add(cone);
  // light cone as dashed construction rays
  for (let i = 0; i < 8; i++) {
    const a = (i / 8) * PI2;
    const rim = V(Math.cos(a) * 0.95, -1.15, Math.sin(a) * 0.95).applyQuaternion(sq).add(LAMP.head);
    const end = V(LAMP.aim.x + Math.cos(a) * 3.2, 0.01, LAMP.aim.z + Math.sin(a) * 2.2);
    for (let d = 0; d < 0.3; d += 0.07) L.seg(rim.clone().lerp(end, d), rim.clone().lerp(end, d + 0.035), GOLD.clone().multiplyScalar(0.3), 0.006);
  }
  L.circle(V(LAMP.aim.x, 0.01, LAMP.aim.z), 1.4, GOLD.clone().multiplyScalar(0.4), 0.006);
  const handle = (p, d) => {
    const a = p.clone().add(d), b = p.clone().sub(d);
    L.seg(a, b, GOLD, 0.009);
    L.box(p, [0.11, 0.11, 0.11], PALE, 0.012);
    L.circle(a, 0.055, GOLD, 0.012, 'z', 14);
    L.circle(b, 0.055, GOLD, 0.012, 'z', 14);
  };
  const arm = new THREE.CatmullRomCurve3([root, LAMP.elbow, LAMP.head]);
  L.poly(arm.getPoints(60).map((p) => p.clone().add(V(0, 0, 0.5))), GOLD.clone().multiplyScalar(0.55), 0.007);
  for (const u of [0, 0.5, 1]) handle(arm.getPoint(u).add(V(0, 0, 0.5)), arm.getTangent(u).multiplyScalar(0.8));
  handle(V(MUG.x + MUG.r + 0.02, 0.75, MUG.z + 0.5), V(0, 0.55, 0));
  handle(V(-hw - 0.17, cy + hh + 0.17, screenZ(hw) + 0.2), V(0.7, 0, 0));
  handle(V(hw + 0.17, cy - hh - 0.17, screenZ(hw) + 0.2), V(0, 0.6, 0));

  // mouse, mat, notebook, books, cup, plant
  const mz = MOUSE.z + 0.35;
  L.box(V(MOUSE.x, 0.025, mz), [1.5, 0.05, 2.0], DEEP, 0.01);
  for (let i = -4; i <= 4; i++) {
    const t = i / 4.6, r = Math.sqrt(1 - t * t);
    const pts = [];
    for (let j = 0; j <= 20; j++) { const a = (j / 20) * Math.PI; pts.push(V(MOUSE.x + Math.cos(a) * 0.34 * r, 0.08 + Math.sin(a) * 0.21 * r, mz + t * 0.51)); }
    L.poly(pts, i % 2 ? DEEP : COBALT, 0.008);
  }
  const q = (a) => new THREE.Quaternion().setFromAxisAngle(V(0, 1, 0), a);
  L.box(V(-4.95, 0.07, 3.55), [2.15, 0.14, 2.7], SKY, 0.012, q(0.2));
  for (let i = -5; i <= 5; i++) {
    const a = V(-0.9, 0.15, i * 0.2).applyQuaternion(q(0.2)).add(V(-4.95, 0, 3.55)), b = V(0.9, 0.15, i * 0.2).applyQuaternion(q(0.2)).add(V(-4.95, 0, 3.55));
    L.seg(a, b, DEEP, 0.005);
  }
  let by = 0;
  for (const [w, h, d, rot] of [[2.5, 0.42, 1.8, 0.12], [2.3, 0.3, 1.7, -0.1], [2.05, 0.36, 1.55, 0.04]]) {
    solid(new THREE.BoxGeometry(w - 0.02, h - 0.02, d - 0.02), { p: [-7.35, by + h / 2, 3.0], r: [0, rot, 0] });
    L.box(V(-7.35, by + h / 2, 3.0), [w, h, d], COBALT, 0.014, q(rot));
    by += h;
  }
  for (const y of [0.01, 0.95]) L.circle(V(6.75, y, 3.4), y > 0.5 ? 0.46 : 0.4, COBALT, 0.014);
  for (let i = 0; i < 6; i++) {
    const a = i * 1.1;
    L.seg(V(6.75 + Math.cos(a) * 0.12, 0.1, 3.4 + Math.sin(a) * 0.12), V(6.75 + Math.cos(a) * 0.45, 1.8, 3.4 + Math.sin(a) * 0.45), SKY, 0.012);
  }
  for (const y of [0.02, 1.15]) L.circle(V(6.6, y, -0.9), y > 0.5 ? 0.75 : 0.55, COBALT, 0.018);
  for (let i = 0; i < 14; i++) {
    const a = i * 2.4, h = 1.7 + R() * 1.9;
    const base = V(6.6, 1.15, -0.9), tip = V(6.6 + Math.sin(a) * (0.6 + R()), h, -0.9 + Math.cos(a) * 0.8);
    const mid = base.clone().lerp(tip, 0.55).add(V(0, 0.35, 0));
    const side = V(Math.cos(a), 0, -Math.sin(a)).multiplyScalar(0.28);
    const curve = (s) => new THREE.QuadraticBezierCurve3(base.clone().lerp(mid, 0.6), mid.clone().addScaledVector(side, s), tip).getPoints(14);
    L.poly(curve(1), COBALT, 0.01); L.poly(curve(-1), COBALT, 0.01); L.poly(curve(0), DEEP, 0.007);
  }

  // room drawn on the back wall: window, shelves, books
  const wz = -5.4;
  for (const m of [0, 0.35]) L.poly([V(9 - m, 1.95 - m, wz), V(18 + m, 1.95 - m, wz), V(18 + m, 12.45 + m, wz), V(9 - m, 12.45 + m, wz)], COBALT, 0.04, true);
  L.seg(V(13.5, 1.95, wz), V(13.5, 12.45, wz), DEEP, 0.03);
  L.seg(V(9, 7.9, wz), V(18, 7.9, wz), DEEP, 0.03);
  L.circle(V(15.7, 10.2, wz), 0.6, GOLD, 0.03, 'z');
  for (const [x0, x1, y] of [[-21, -9.5, 3.2], [-21, -9.5, 7.4], [-21, -9.5, 11.6], [20, 30, 3.2], [20, 30, 7.4]]) {
    L.box(V((x0 + x1) / 2, y, -4.6), [x1 - x0, 0.3, 1.7], COBALT, 0.03);
    let x = x0 + 0.3;
    while (x < x1 - 0.6) {
      const w = 0.25 + R() * 0.4, h = 1.6 + R() * 1.5;
      if (R() > 0.12) L.poly([V(x, y + 0.16, -4.1), V(x + w, y + 0.16, -4.1), V(x + w, y + 0.16 + h, -4.1), V(x, y + 0.16 + h, -4.1)], R() < 0.12 ? GOLD : DEEP, 0.02, true);
      x += w + 0.04;
    }
  }
  for (const [x, y, w, h] of [[-6.4, 9.3, 3, 3.8], [6.1, 8.6, 2.6, 3.2], [-1.2, 12.5, 4.4, 3]]) {
    L.poly([V(x - w / 2, y - h / 2, wz), V(x + w / 2, y - h / 2, wz), V(x + w / 2, y + h / 2, wz), V(x - w / 2, y + h / 2, wz)], SKY, 0.03, true);
    L.seg(V(x - w / 2, y - h / 2, wz), V(x + w / 2, y + h / 2, wz), DEEP, 0.015);
    L.seg(V(x + w / 2, y - h / 2, wz), V(x - w / 2, y + h / 2, wz), DEEP, 0.015);
    L.circle(V(x, y, wz), Math.min(w, h) * 0.32, GOLD, 0.015, 'z');
  }

  // callouts with leaders
  const call = (from, to, str, h = 0.27) => {
    L.seg(from, to, PALE.clone().multiplyScalar(0.6), 0.007);
    L.seg(to, to.clone().add(V(to.x < from.x ? -0.35 : 0.35, 0, 0)), PALE.clone().multiplyScalar(0.6), 0.007);
    L.circle(from, 0.05, GOLD, 0.012, 'z', 12);
    const w = str.length * h * 0.43;
    text(str, to.clone().add(V((to.x < from.x ? -1 : 1) * (0.45 + w / 2), 0, 0)).toArray(), { h, color: '#cfe8ff', k: 1.25 });
  };
  call(V(MUG.x + 0.45, 0.9, MUG.z + 0.45), V(6.3, 2.5, 2.6), 'R62 FILLET');
  call(V(-5.15, 5.35, 1.2), V(-3.9, 7.1, 1), 'LUMEN 2700K');
  call(V(1.2, 0.5, 3.1), V(2.3, 1.6, 4.2), 'KEY 19.05', 0.2);
  call(V(-3.9, 5.65, 0.2), V(-3.2, 7.0, 0), 'SCREEN → SECTION A-A');
  call(V(0, 0.2, -0.65), V(-2.4, 0.9, 0.6), 'STAND Ø0', 0.2);
  text('REV C · SCALE 1:5 · SHEET ∞/∞', [5.2, 7.6, -1.2], { h: 0.34 });
  text('NEXT SHEET INSIDE GLASS', [0, 0.62, 0.5], { h: 0.17, color: '#9ed0ff' });
  for (let i = 0; i < 8; i++) text(String(i + 1), [-14 + i * 4, DESK.floor + 0.03, 9], { h: 0.9, rx: -Math.PI / 2, color: '#6fb0ff', k: 1 });
  for (let i = 0; i < 6; i++) text('ABCDEF'[i], [-14.5, -4 + i * 3.6, wz], { h: 0.8, color: '#6fb0ff', k: 1 });
  // construction circles and angle arcs around the screen
  for (const r of [5.2, 6.4]) L.circle(V(0, cy, -1.4), r, DEEP.clone().multiplyScalar(0.55), 0.012, 'z', 120);
  for (let i = 0; i < 72; i++) {
    const a = (i / 72) * PI2, r1 = i % 6 ? 6.52 : 6.75;
    L.seg(V(Math.cos(a) * 6.4, cy + Math.sin(a) * 6.4, -1.4), V(Math.cos(a) * r1, cy + Math.sin(a) * r1, -1.4), DEEP, 0.012);
  }
  L.circle(LAMP.elbow, 0.75, GOLD, 0.01, 'z', 32, 0.0, 1.75);
  text('112°', [LAMP.elbow.x + 1.15, LAMP.elbow.y + 0.35, LAMP.elbow.z], { h: 0.25 });

  L.build(scene, { wave: 1, cycles: 30, maxPx: 3.6 });

  motes(scene, { count: 260, center: [0, 5, 2], box: [30, 14, 14], color: '#5fa8ff', k: 1.2, size: 0.05, drift: 0.4, seed: 41 });
  motes(scene, { count: 70, center: [0, 5, 2], box: [26, 12, 12], color: '#ffc255', k: 1.5, size: 0.06, drift: 0.5, seed: 42 });

  const update = (t) => {
    const ph = (t / DUR) * PI2;
    for (const f of floating) {
      f.g.rotation.set(0.35 * Math.sin(ph * 5 + f.i), ph * (3 + (f.i % 3)) + f.i, 0.25 * Math.cos(ph * 4 + f.i));
      f.g.position.y = f.y + 0.14 * Math.sin(ph * 9 + f.i * 1.7);
    }
    helix.rotation.y = -ph * 11;
  };
  return { scene, screen, exposure: 1.05, fallback: '#58a6ff', update };
}
