// The lamp, drawn as an assembly: base cut open on its ballast, the shade drawn back off the
// filament along its own axis, pivot knobs pulled out, and the part numbers that match the list.
import * as THREE from 'three';
import { V, col, additive, clock, DUR, PI2 } from '../common.js';
import { LAMP } from '../layout.js';
import { lathe, coil } from '../kit.js';
import { Draft, S, st, C } from './ink.js';
import { shadow } from './paint.js';
import { lathed, piped, spring, screw, poseQuat } from './wire.js';

const mm = (u) => String(Math.round(u * 100));
const BASE = [[0, 0.01], [0.98, 0.01], [1.0, 0.05], [0.99, 0.11], [0.93, 0.15], [0.86, 0.16], [0.82, 0.2], [0.66, 0.235], [0.34, 0.26], [0.2, 0.3], [0.17, 0.4], [0, 0.4]];
const SHADE = [[0.985, -1.17], [0.975, -1.1], [0.93, -1.03], [0.7, -0.68], [0.5, -0.42], [0.35, -0.24], [0.3, -0.1], [0.3, 0.06], [0.26, 0.1], [0.24, 0.22], [0.17, 0.27], [0.07, 0.29], [0, 0.29]];
const BULB = [[0.001, -0.28], [0.09, -0.28], [0.13, -0.38], [0.24, -0.56], [0.25, -0.68], [0.2, -0.8], [0.1, -0.87], [0.001, -0.89]];
const BALLAST = [[0.1, 0.03], [0.82, 0.03], [0.82, 0.11], [0.7, 0.14], [0.1, 0.14]];

export function buildLamp({ scene, ink, solids }) {
  const { base, elbow, head, aim } = LAMP;
  const B = V(base.x, 0, base.z);
  const root = V(base.x, 0.36, base.z);
  const side = V(0, 0, 1);
  const aimDir = aim.clone().sub(head).normalize();
  const back = aimDir.clone().negate();

  // ---- base, a quarter cut away toward the viewer --------------------------------------
  const D2R = Math.PI / 180;
  const sweep = (profile, phi0, len, seg = 56) => new THREE.LatheGeometry(profile.map(([r, y]) => new THREE.Vector2(r, y)), seg, phi0, len);
  solids.add('raised', sweep(BASE, 45 * D2R, 270 * D2R), { p: B, outline: 'med' });
  solids.add('dark', sweep(BALLAST, 0, PI2, 56), { p: B, outline: null });
  lathed(ink, BASE, { p: B }, { rings: [1, 2, 4, 6, 7, 9], meridians: 9, from: 135, to: 405, ring: S.med });
  lathed(ink, BASE, { p: B }, { rings: [2, 7], meridians: 0, ring: st(S.phantom, { c: C.cobalt }) });
  ink.ring(V(base.x, 0.212, base.z), V(0, 1, 0), 0.76, S.thin);
  for (const a of [45, 135]) {
    const u = V(Math.cos(a * D2R), 0, Math.sin(a * D2R));
    const f = ink.on(B, u, V(0, 1, 0));
    const section = BASE.slice(0, BASE.length);
    solids.add('cut', new THREE.ShapeGeometry(new THREE.Shape(section.map(([r, y]) => new THREE.Vector2(r, y)))), { matrix: new THREE.Matrix4().makeBasis(u, V(0, 1, 0), u.clone().cross(V(0, 1, 0))).setPosition(B), outline: null });
    f.path(section, S.heavy, true);
    f.hatch([section, BALLAST], 45, 0.055, st(S.hair, { c: C.amber }));
    f.path(BALLAST, S.gold, true);
    f.hatch(BALLAST, -45, 0.032, st(S.hair, { c: C.gold }));
  }
  screw(ink, V(base.x - 0.5, 0.23, base.z - 0.35), V(0, 1, 0), 0.06);
  for (const [r, y] of [[0.13, 0.26], [0.13, 0.36], [0.08, 0.375]]) ink.ring(V(base.x + 0.4, y, base.z - 0.3), V(0, 1, 0), r, S.thin);
  shadow(scene, base.x, 0.005, base.z, 2.0, 2.0, { round: 1.0, soft: 0.45 });

  // ---- arms, springs and pivots ----------------------------------------------------------
  const cyl = (a, b, r, kind = 'raised', outline = 'fine') => {
    const dir = b.clone().sub(a);
    solids.add(kind, new THREE.CylinderGeometry(r, r, dir.length(), 10), { p: a.clone().lerp(b, 0.5), q: poseQuat(dir), outline });
  };
  for (const [a, b] of [[root, elbow], [elbow, head]]) {
    const dir = b.clone().sub(a).normalize();
    const out = dir.clone().cross(side).normalize();
    for (const dz of [-0.14, 0.14]) {
      const p = a.clone().addScaledVector(side, dz), q = b.clone().addScaledVector(side, dz);
      cyl(p, q, 0.045);
      for (const o of [-0.045, 0.045]) ink.seg(p.clone().addScaledVector(out, o), q.clone().addScaledVector(out, o), S.med);
      ink.seg(p, q, S.centre);
      const from = a.clone().lerp(b, 0.1).addScaledVector(side, dz), to = a.clone().lerp(b, 0.56).addScaledVector(side, dz);
      const s0 = from.clone().addScaledVector(out, 0.17), s1 = to.clone().addScaledVector(out, 0.17);
      spring(ink, [s0, s0.clone().lerp(s1, 0.5), s1], 0.047, 38, S.thin, 10);
      ink.seg(from, s0, S.thin);
      ink.seg(to, s1, S.thin);
      ink.ring(s0, side, 0.022, S.gold, 0, 360, 8);
      ink.ring(s1, side, 0.022, S.gold, 0, 360, 8);
    }
    for (const k of [0.1, 0.56, 0.9]) {
      const p = a.clone().lerp(b, k);
      cyl(p.clone().addScaledVector(side, -0.17), p.clone().addScaledVector(side, 0.17), 0.028);
      for (const dz of [-0.14, 0.14]) ink.ring(p.clone().addScaledVector(side, dz), dir, 0.062, S.thin, 0, 360, 14);
    }
  }
  const knob = (at, r, depth) => {
    solids.add('gold', lathe([[0, -depth / 2], [r * 0.92, -depth / 2], [r, -depth * 0.3], [r, depth * 0.3], [r * 0.92, depth / 2], [0, depth / 2]], 28), { p: at, q: poseQuat(side), outline: 'gold' });
    ink.ring(at.clone().addScaledVector(side, depth / 2), side, r * 0.55, S.dim);
    ink.ring(at.clone().addScaledVector(side, depth / 2), side, r * 0.2, S.dim, 0, 360, 6);
    const n = Math.round(r * 190);
    for (let i = 0; i < n; i++) {
      const a = (i / n) * PI2, x = Math.cos(a) * (r + 0.004), y = Math.sin(a) * (r + 0.004);
      ink.seg(at.clone().add(V(x, y, -depth * 0.32)), at.clone().add(V(x, y, depth * 0.32)), S.ext);
    }
  };
  [root, elbow, head].forEach((p, i) => {
    cyl(p.clone().addScaledVector(side, -0.23), p.clone().addScaledVector(side, 0.23), 0.07, 'body', 'med');
    ink.ring(p.clone().addScaledVector(side, 0.23), side, 0.2, S.heavy);
    ink.ring(p.clone().addScaledVector(side, 0.23), side, 0.075, S.gold);
    ink.ring(p.clone().addScaledVector(side, -0.23), side, 0.2, S.med);
    const pull = i === 0 ? 0.56 : 0.88;
    // knob, washer and nut drawn out along the pivot axis
    knob(p.clone().addScaledVector(side, pull), 0.15, 0.11);
    for (const r of [0.12, 0.062]) ink.ring(p.clone().addScaledVector(side, pull * 0.6), side, r, S.med);
    knob(p.clone().addScaledVector(side, -0.55), 0.11, 0.08);
    ink.seg(p.clone().addScaledVector(side, -0.75), p.clone().addScaledVector(side, pull + 0.2), S.centre);
  });

  // braided flex, with the Bezier it was set out from
  const flex = [head.clone().add(V(-0.12, 0.2, 0)), head.clone().lerp(elbow, 0.3).add(V(-0.3, 0.18, 0.05)), head.clone().lerp(elbow, 0.75).add(V(-0.25, 0.14, 0)), elbow.clone().add(V(-0.33, 0.05, 0)), elbow.clone().lerp(root, 0.5).add(V(-0.24, 0, -0.05)), V(base.x - 0.35, 0.5, base.z - 0.2), V(base.x - 0.75, 0.08, base.z - 0.7), V(base.x - 0.9, 0.04, -2.4), V(base.x - 0.9, -0.6, -2.75)];
  piped(ink, flex, 0.032, { sides: 2, rings: 28, s: S.thin, ring: S.hair, segs: 84 });

  const pl = ink.on(V(0, 0, base.z + 0.5), V(1, 0, 0), V(0, 1, 0));
  const k = [[base.x - 0.12, 0.55], [base.x - 1.05, 1.6], [elbow.x - 0.55, 2.7], [elbow.x - 0.25, elbow.y]];
  pl.handles(...k, 0.09, st(S.thin, { c: C.gold }));

  // ---- the shade, drawn back along its axis ----------------------------------------------
  const q = poseQuat(aimDir.clone().negate());
  const pulled = head.clone().addScaledVector(back, 1.42);
  solids.add('body', new THREE.LatheGeometry(SHADE.map(([r, y]) => new THREE.Vector2(r, y)), 56), { p: pulled, q, outline: 'heavy' });
  lathed(ink, SHADE, { p: pulled, q }, { rings: [0, 1, 2, 4, 6, 7, 9], meridians: 20, ring: S.med, gen: S.thin });
  ink.ring(pulled.clone().addScaledVector(aimDir, 1.155), aimDir, 0.975, S.heavy);
  for (let i = 0; i < 18; i++) {
    const a = (i / 18) * PI2;
    const at = (y) => V(Math.sin(a) * 0.304, y, Math.cos(a) * 0.304).applyQuaternion(q).add(pulled);
    ink.seg(at(-0.05), at(0.05), st(S.gold, { w: 0.03 }));
  }
  // where it belongs when assembled
  lathed(ink, SHADE, { p: head, q }, { rings: [0, 6], meridians: 4, ring: st(S.phantom, { fade: 1 }), gen: st(S.phantom, { fade: 1 }) });
  ink.seg(head.clone().addScaledVector(back, 2.2), head.clone().addScaledVector(aimDir, 1.45), st(S.centre, { fade: 1 }));

  // holder and filament lamp, left on the arm
  lathed(ink, [[0.11, -0.07], [0.11, -0.29]], { p: head, q }, { rings: [0, 1], meridians: 12, ring: S.gold, gen: S.dim });
  lathed(ink, [[0.17, 0.05], [0.17, -0.07]], { p: head, q }, { rings: [0, 1], meridians: 6, ring: S.med });
  lathed(ink, BULB, { p: head, q }, { rings: [1, 2, 3, 4, 5, 6], meridians: 10, ring: st(S.thin, { c: C.sky }), gen: st(S.thin, { c: C.sky }) });
  const loc = (x, y, z = 0) => V(x, y, z).applyQuaternion(q).add(head);
  spring(ink, [loc(-0.1, -0.72), loc(-0.04, -0.58, 0.03), loc(0.04, -0.58, -0.03), loc(0.1, -0.72)], 0.026, 16, st(S.gold, { c: C.hot }), 12);
  for (const x of [-0.1, 0.1]) ink.seg(loc(x, -0.72), loc(x * 0.4, -0.3), S.dim);

  // construction rays of the light it throws, and its warmth in the air
  const pool = (a) => V(aim.x + Math.cos(a) * 2.55, 0.012, aim.z + Math.sin(a) * 1.8);
  const ray = st(S.ext, { c: C.amber.clone().multiplyScalar(0.55), dash: 2, ds: 1.4, fade: 1, w: 0.004, min: 0.7, max: 1.0 });
  for (let i = 0; i < 6; i++) {
    const a = (i / 6) * PI2 + 0.3;
    const from = loc(Math.cos(a) * 0.24, -0.68, Math.sin(a) * 0.24);
    ink.seg(from, from.clone().lerp(pool(a), 0.99), ray);
  }
  // the pool of light, set out on the desk where the rays land
  ink.poly(Array.from({ length: 97 }, (_, i) => pool((i / 96) * PI2)), st(S.phantom, { c: C.amber, fade: 1 }));
  glow(scene, loc(0, -0.65));

  // ---- dimensions and part numbers -------------------------------------------------------
  ink.dim(V(base.x - 1.0, 0, base.z), V(base.x - 1.0, head.y, base.z), V(-1.15, 0, 0), `H ${mm(head.y)}`, 0.24);
  ink.dim(root.clone(), elbow.clone(), V(-0.52, -0.1, 0), mm(root.distanceTo(elbow)), 0.17);
  ink.dim(elbow.clone(), head.clone(), V(-0.42, 0.38, 0), mm(elbow.distanceTo(head)), 0.17);
  ink.dim(V(base.x - 1.0, 0.02, base.z + 1.05), V(base.x + 1.0, 0.02, base.z + 1.05), V(0, 0, 0.42), 'Ø200', 0.17);
  angle(ink, elbow, root, head, 0.8);

  const f = ink.on(V(0, 0, base.z + 0.9));
  f.balloon(base.x + 1.22, 1.42, '5', base.x + 0.55, 0.22, 0.2, { fade: 1 });
  f.balloon(elbow.x - 1.15, 2.2, '6', elbow.x + 0.02, 2.35, 0.2);
  f.balloon(pulled.x - 1.35, pulled.y + 0.25, '7', pulled.x - 0.5, pulled.y - 0.1, 0.2);
  const bulb = loc(0, -0.7);
  f.balloon(bulb.x - 0.2, bulb.y - 1.05, '8', bulb.x - 0.06, bulb.y - 0.2, 0.2, { fade: 1 });
  ink.on(V(pulled.x, pulled.y, pulled.z + 0.9)).leader(0.25, 0.62, 0.85, 1.12, 'SHADE, SPUN BRASS', 0.16, { sub: 'Ø197 × 146 · WITHDRAWN' });
  f.text('FILAMENT 2700 K', bulb.x + 0.12, bulb.y - 1.42, 0.095, { align: 'c', c: C.gold, s: st(S.text, { fade: 1 }) });
}

// angular dimension between the two arms, struck in their own plane
function angle(ink, c, a, b, r) {
  const u = a.clone().sub(c).normalize();
  const w = b.clone().sub(c).normalize();
  const total = u.angleTo(w);
  const v = w.clone().addScaledVector(u, -w.dot(u)).normalize();
  const pts = Array.from({ length: 33 }, (_, i) => {
    const t = (total * i) / 32;
    return c.clone().addScaledVector(u, Math.cos(t) * r).addScaledVector(v, Math.sin(t) * r);
  });
  ink.poly(pts, S.dim);
  const plane = ink.on(c.clone().add(V(0, 0, 0.02)));
  for (const [p, q] of [[pts[0], pts[2]], [pts[32], pts[30]]]) {
    plane.head(p.x - c.x, p.y - c.y, (Math.atan2(p.y - q.y, p.x - q.x) * 180) / Math.PI, 0.15);
  }
  const m = pts[16].clone().sub(c).multiplyScalar(1.32);
  plane.text(`${Math.round((total * 180) / Math.PI)}°`, m.x + 0.12, m.y - 0.08, 0.17, { align: 'c', c: C.pale });
}

// a small warm bloom at the filament
function glow(scene, p) {
  const mat = additive(new THREE.ShaderMaterial({
    uniforms: { uTime: clock },
    vertexShader: `varying vec2 vUv; void main(){ vUv = uv;
      vec4 mv = modelViewMatrix * vec4(0.0,0.0,0.0,1.0); mv.xy += position.xy; gl_Position = projectionMatrix * mv; }`,
    fragmentShader: `varying vec2 vUv; uniform float uTime;
      void main(){ float d = length(vUv - 0.5)*2.0;
        float k = 0.9 + 0.1*sin(uTime/${DUR.toFixed(1)}*6.2831853*60.0);
        float a = pow(max(0.0, 1.0 - d), 3.0)*0.55*k;
        gl_FragColor = vec4(vec3(1.0, 0.45, 0.12), a); }`,
  }));
  const m = new THREE.Mesh(new THREE.PlaneGeometry(2.4, 2.4), mat);
  m.position.copy(p);
  m.renderOrder = 6;
  scene.add(m);
}
