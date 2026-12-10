// The keyboard the camera races across: every cap with its true taper and dish, its legend,
// the switch cut-outs under the keys that have been drawn out of it, and those keys turning above.
import * as THREE from 'three';
import { V, roundedBox, additive, clock, PI2, DUR } from '../common.js';
import { KB, KEYS } from '../layout.js';
import { slab, roundRect } from '../kit.js';
import { Ink, Draft, S, st, C } from './ink.js';
import { Solids, shadow } from './paint.js';
import { spring, screw, piped } from './wire.js';

const CAP_H = 0.2, DISH = 0.022, TOP = KB.caseTop + 0.23;
const SUB = { 1: '!', 2: '@', 3: '#', 4: '$', 5: '%', 6: '^', 7: '&', 8: '*', 9: '(', 0: ')', '-': '_', '=': '+', '[': '{', ']': '}', '\\': '|', ';': ':', "'": '"', ',': '<', '.': '>', '/': '?' };
const LIFTED = ['Esc', '8', 'Q', 'T', 'H', 'M', 'Enter'];
const GOLDEN = ['Esc', 'Enter'];

const capCache = new Map();
function capGeometry(kw, kd) {
  const id = kw.toFixed(3);
  if (!capCache.has(id)) {
    const g = roundedBox(kw, CAP_H, kd, 0.045, 3, 6);
    const p = g.attributes.position;
    for (let i = 0; i < p.count; i++) {
      let x = p.getX(i), y = p.getY(i), z = p.getZ(i);
      const rise = Math.max(0, (y + CAP_H / 2) / CAP_H);
      x *= 1 - (0.062 / kw) * rise;
      z *= 1 - (0.075 / kd) * rise;
      if (y > CAP_H * 0.2) y -= DISH * Math.max(0, 1 - (x / (kw / 2 - 0.03)) ** 2) * ((y / (CAP_H / 2)) ** 3);
      p.setXYZ(i, x, y, z);
    }
    g.computeVertexNormals();
    capCache.set(id, g);
  }
  return capCache.get(id);
}

// the edges and legend of one cap, centred on (cx, cz) with its base at y0
function drawCap(ink, k, cx, cz, y0, { edge = S.med, soft = S.thin, legend = C.white } = {}) {
  const y1 = y0 + CAP_H;
  const ring = (w, d, y) => Draft.rrectPts(cx, cz, w, d, 0.045, 3).map(([x, z]) => V(x, y, z));
  const tw = k.w - 0.062, td = k.d - 0.075;
  ink.poly(ring(tw, td, y1 + 0.002), edge, true);
  ink.poly(ring(tw - 0.035, td - 0.035, y1 + 0.001), st(soft, { c: C.deep }), true);
  ink.poly(ring(k.w, k.d, y0 + 0.03), soft, true);
  for (const sx of [-1, 1]) {
    for (const sz of [-1, 1]) ink.seg(V(cx + sx * (k.w / 2 - 0.013), y0 + 0.03, cz + sz * (k.d / 2 - 0.013)), V(cx + sx * (tw / 2 - 0.013), y1, cz + sz * (td / 2 - 0.013)), soft);
  }
  const half = k.w / 2 - 0.061;
  for (const sz of [-0.34, 0.37]) {
    ink.poly(Array.from({ length: 9 }, (_, i) => {
      const x = -half + (2 * half * i) / 8;
      return V(cx + x, y1 + 0.003 - DISH * (1 - (x / half) ** 2), cz + sz * td);
    }), S.hair);
  }
  const f = ink.on(V(cx, y1 + 0.006, cz), V(1, 0, 0), V(0, 0, -1));
  const label = k.label.toUpperCase();
  if (SUB[k.label]) {
    f.text(SUB[k.label], -0.05, 0.022, 0.062, { align: 'c', c: C.sky });
    f.text(label, -0.05, -0.095, 0.078, { align: 'c', c: legend });
  } else if (label.length > 1) {
    f.text(label, 0, -0.03, 0.058, { align: 'c', c: legend, track: 1.1 });
  } else if (label) {
    f.text(label, 0, -0.055, 0.105, { align: 'c', c: legend });
  }
}

function switchSocket(ink, k) {
  const y = KB.caseTop + 0.005, gold = st(S.dim, {});
  ink.box(V(k.x, y + 0.04, k.z), [0.29, 0.08, 0.29], gold);
  ink.box(V(k.x, y + 0.105, k.z), [0.19, 0.05, 0.19], S.thin);
  for (const [w, d] of [[0.1, 0.028], [0.028, 0.1]]) ink.box(V(k.x, y + 0.155, k.z), [w, 0.055, d], st(S.gold, {}));
  for (const sx of [-1, 1]) ink.ring(V(k.x + sx * 0.12, y + 0.081, k.z), V(0, 1, 0), 0.018, S.thin, 0, 360, 8);
}

// the light the board spills onto the walnut, with a slow swell running across it
function underglow(scene, w, d) {
  const mat = additive(new THREE.ShaderMaterial({
    uniforms: { uTime: clock, uHalf: { value: new THREE.Vector2(w / 2, d / 2) } },
    vertexShader: 'varying vec2 vP; void main(){ vP = position.xy; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: `varying vec2 vP; uniform float uTime; uniform vec2 uHalf;
      void main(){ vec2 q = abs(vP) - uHalf + 0.16;
        float r = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - 0.16;
        float fall = exp(-max(r, 0.0)*7.0) * smoothstep(-0.12, 0.02, r);
        float swell = pow(0.5 + 0.5*sin(vP.x*1.5 - uTime*6.2831853*27.0/${DUR.toFixed(1)}), 4.0);
        vec3 c = mix(vec3(0.03, 0.17, 0.85), vec3(1.0, 0.42, 0.07), swell);
        gl_FragColor = vec4(c, fall * (0.32 + 0.3*swell)); }`,
  }));
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w + 1.2, d + 1.2), mat);
  m.rotation.x = -Math.PI / 2;
  m.position.set(KB.cx, 0.007, KB.cz);
  m.renderOrder = 2;
  scene.add(m);
}

export function buildKeyboard({ scene, ink, solids, M }) {
  const w = KB.w + 0.34, d = KB.d + 0.34;
  const flat = (g) => g.rotateX(-Math.PI / 2);

  // case: floor slab and the raised rim round the key well
  solids.add('body', flat(slab(roundRect(w, d, 0.16), KB.caseTop, 0.035)), { p: [KB.cx, KB.caseTop / 2, KB.cz], outline: 'heavy' });
  const rim = new THREE.Shape(roundRect(w, d, 0.16).map(([x, y]) => new THREE.Vector2(x, y)));
  rim.holes.push(new THREE.Path(roundRect(KB.w + 0.04, KB.d + 0.04, 0.05).reverse().map(([x, y]) => new THREE.Vector2(x, y))));
  const frame = new THREE.ExtrudeGeometry(rim, { depth: 0.08, bevelEnabled: true, bevelThickness: 0.025, bevelSize: 0.025, bevelOffset: -0.025, bevelSegments: 2 });
  solids.add('raised', flat(frame), { p: [KB.cx, KB.caseTop + 0.005, KB.cz], outline: null });
  const loop = (ww, dd, r, y, s) => ink.poly(Draft.rrectPts(KB.cx, KB.cz, ww, dd, r, 5).map(([x, z]) => V(x, y, z)), s, true);
  loop(w, d, 0.16, KB.caseTop + 0.108, S.heavy);
  loop(w - 0.07, d - 0.07, 0.13, KB.caseTop + 0.11, S.hair);
  loop(w, d, 0.16, KB.caseTop - 0.02, S.med);
  loop(w, d, 0.16, 0.03, S.med);
  loop(KB.w + 0.05, KB.d + 0.05, 0.05, KB.caseTop + 0.108, S.med);
  loop(KB.w + 0.02, KB.d + 0.02, 0.04, KB.caseTop + 0.012, st(S.gold, {})); // underglow strip
  for (const sx of [-1, 1]) {
    for (const sz of [-1, 1]) screw(ink, V(KB.cx + sx * (w / 2 - 0.085), KB.caseTop + 0.114, KB.cz + sz * (d / 2 - 0.085)), V(0, 1, 0), 0.04);
  }

  // caps
  const lifted = [];
  KEYS.forEach((k) => {
    if (LIFTED.includes(k.label)) {
      lifted.push(k);
      switchSocket(ink, k);
      return;
    }
    solids.add(GOLDEN.includes(k.label) ? 'gold' : 'body', capGeometry(k.w, k.d), { p: [k.x, KB.caseTop + 0.13, k.z], outline: 'fine' });
    drawCap(ink, k, k.x, k.z, KB.caseTop + 0.03);
    if (k.units > 1.9) {
      // hidden detail: switch and stabiliser stems under the long keys
      const f = ink.on(V(k.x, TOP + 0.006, k.z), V(1, 0, 0), V(0, 0, -1));
      const arm = k.w / 2 - 0.2;
      for (const x of [-arm, arm]) f.circle(x, 0, 0.065, st(S.hidden, { ds: 0.4 })).cross(x, 0, 0.09, S.hair);
      if (k.units > 5) for (const y of [-0.09, 0.09]) f.line(-arm, y, arm, y, st(S.hidden, { ds: 0.6 }));
    }
  });

  // row and column references, as on a switch matrix drawing
  const left = KB.cx - w / 2, back = KB.cz - d / 2;
  const p = ink.on(V(0, 0.012, 0), V(1, 0, 0), V(0, 0, -1));
  for (let r = 0; r < 5; r++) {
    const z = KB.cz + (r - 2) * KB.u;
    p.line(left - 0.34, -z, left - 0.06, -z, S.centre).text(`R${r + 1}`, left - 0.38, -z - 0.04, 0.08, { align: 'r', c: C.gold });
  }
  for (let c = 0; c <= 15; c++) {
    const x = KB.cx - (15 * KB.u) / 2 + c * KB.u;
    p.line(x, -(back - 0.06), x, -(back - (c % 5 ? 0.14 : 0.22)), S.ext);
    if (c % 5 === 0) p.text(`${c}U`, x, -(back - 0.34), 0.08, { align: 'c', c: C.gold });
  }

  // dimensions: overall size and key pitch
  const front = KB.cz + d / 2;
  const x0 = KB.cx - KB.w / 2, x1 = KB.cx + KB.w / 2;
  ink.dim(V(x0, 0.02, front), V(x1, 0.02, front), V(0, 0, 0.45), '625', 0.17);
  ink.dim(V(KB.cx + w / 2, 0.02, KB.cz - KB.d / 2), V(KB.cx + w / 2, 0.02, KB.cz + KB.d / 2), V(0.32, 0, 0), '225', 0.13);
  const za = KEYS.find((k) => k.label === 'Z'), xa = KEYS.find((k) => k.label === 'X');
  ink.dim(V(za.x, TOP + 0.01, za.z), V(xa.x, TOP + 0.01, xa.z), V(0, 0.26, 0), 'PITCH 40.0', 0.075);

  // the coiled lead and its connector
  const rear = KB.cz - d / 2, px = KB.cx - 1.3;
  for (const [z, r] of [[rear, 0.075], [rear - 0.1, 0.085], [rear - 0.28, 0.085], [rear - 0.34, 0.055]]) ink.ring(V(px, 0.12, z), V(0, 0, 1), r, S.thin);
  for (const [a, b] of [[0.085, 0], [-0.085, 0], [0, 0.085], [0, -0.085]]) ink.seg(V(px + a, 0.12 + b, rear), V(px + a, 0.12 + b, rear - 0.28), S.thin);
  spring(ink, [V(px, 0.12, rear - 0.34), V(px - 0.35, 0.1, rear - 0.6), V(px - 0.1, 0.1, rear - 0.9), V(px + 0.45, 0.1, rear - 0.95)], 0.07, 17, S.thin);
  piped(ink, [V(px + 0.45, 0.1, rear - 0.95), V(px + 1.1, 0.04, rear - 1.35), V(0.5, 0.04, -1.4), V(0.9, 0.04, -2.3), V(0.95, -0.4, -2.75)], 0.03, { sides: 2, rings: 0, s: S.thin });
  ink.on(V(px - 0.1, 0.13, rear - 0.78), V(1, 0, 0), V(0, 1, 0)).leader(0, 0, 0.34, 0.58, 'USB-C LEAD', 0.085, { sub: 'COILED, 17 TURNS' });

  shadow(scene, KB.cx, 0.004, KB.cz + 0.05, w, d, { round: 0.16, soft: 0.35 });
  underglow(scene, w, d);

  // ---- keys drawn out of the board ------------------------------------------------------
  const floating = lifted.map((k, i) => {
    const g = new THREE.Group();
    const y = k.label === 'Enter' ? 0.66 : 0.98 + 0.2 * (i % 3);
    g.position.set(k.x, y, k.z);
    scene.add(g);
    const local = new Solids(M);
    local.add(GOLDEN.includes(k.label) ? 'gold' : 'raised', capGeometry(k.w, k.d), { outline: 'gold' });
    local.build(g);
    const pen = new Ink();
    drawCap(pen, k, 0, 0, -CAP_H / 2, { edge: S.gold, soft: st(S.thin, { c: C.gold }), legend: C.pale });
    // the stem that grips the switch
    for (const [a, b] of [[0.075, 0.024], [0.024, 0.075]]) pen.box(V(0, -0.16, 0), [a, 0.11, b], S.dim);
    pen.ring(V(0, -0.11, 0), V(0, 1, 0), 0.075, S.thin);
    pen.build(g);
    // a centre line down to its switch, and a ring turning with it
    ink.seg(V(k.x, KB.caseTop + 0.2, k.z), V(k.x, y - 0.24, k.z), S.centre);
    ink.ring(V(k.x, KB.caseTop + 0.19, k.z), V(0, 1, 0), k.d * 0.55, st(S.ext, { dash: 1, ds: 0.5 }));
    return { g, y, i };
  });

  return (t) => {
    const ph = (t / DUR) * PI2;
    for (const f of floating) {
      f.g.rotation.set(0.3 * Math.sin(ph * 5 + f.i), ph * (3 + (f.i % 3)) + f.i, 0.22 * Math.cos(ph * 4 + f.i));
      f.g.position.y = f.y + 0.07 * Math.sin(ph * 9 + f.i * 1.7);
    }
  };
}
