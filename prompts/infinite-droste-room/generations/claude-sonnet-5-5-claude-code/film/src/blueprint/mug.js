// The mug, cut away to a quarter section: glazed wall hatched, coffee ruled as liquid, the
// handle set out with its Bezier handles, and the heat drawn as a flow diagram.
import * as THREE from 'three';
import { V, rng, PI2, DUR } from '../common.js';
import { MUG } from '../layout.js';
import { Ink, S, st, C } from './ink.js';
import { shadow } from './paint.js';
import { lathed, piped, poseQuat } from './wire.js';

// walnut's thrown profile, brought to the layout's Ø124 x 135
const RAW = [[0.001, 0.015], [0.45, 0.015], [0.55, 0.025], [0.6, 0.07], [0.628, 0.18], [0.632, 0.7], [0.634, 1.24], [0.636, 1.305], [0.622, 1.348], [0.597, 1.368], [0.57, 1.358], [0.556, 1.32], [0.55, 1.1], [0.545, 0.34], [0.49, 0.22], [0.001, 0.2]];
const PROFILE = RAW.map(([r, y]) => [(r * MUG.r) / 0.636, (y * MUG.h) / 1.368]);
const D2R = Math.PI / 180;
const CUT0 = 80, CUT1 = 172; // the quarter removed, facing the camera

export function buildMug({ scene, ink, solids }) {
  const O = V(MUG.x, 0.08, MUG.z);
  const phi0 = (90 - CUT0) * D2R, len = (360 - (CUT1 - CUT0)) * D2R;
  const shell = (profile) => new THREE.LatheGeometry(profile.map(([r, y]) => new THREE.Vector2(r, y)), 56, phi0, len);

  solids.add('raised', shell(PROFILE), { p: O, outline: 'heavy' });
  lathed(ink, PROFILE, { p: O }, { rings: [2, 3, 7, 9, 11], meridians: 11, from: CUT1, to: CUT0 + 360, ring: S.med, gen: S.thin, phase: 0.06 });
  lathed(ink, PROFILE, { p: O }, { rings: [3, 7, 9], meridians: 0, from: CUT0, to: CUT1, ring: st(S.phantom, { c: C.cobalt }) });

  const coffeeY = (1.26 * MUG.h) / 1.368, inner = (0.548 * MUG.r) / 0.636;
  solids.add('cut', new THREE.RingGeometry(0.001, inner, 56, 1, (CUT1 + 0) * D2R, len).rotateX(Math.PI / 2), { p: [O.x, O.y + coffeeY, O.z], outline: null });
  for (const r of [0.14, 0.27, 0.4, inner - 0.02]) ink.ring(V(O.x, O.y + coffeeY + 0.003, O.z), V(0, 1, 0), r, r > 0.5 ? S.gold : st(S.ext, {}), 0, 360);

  // the two section faces
  const liquid = [[0.001, PROFILE[15][1]], [PROFILE[14][0], PROFILE[14][1]], [inner, PROFILE[13][1]], [inner, coffeeY], [0.001, coffeeY]];
  for (const a of [CUT0, CUT1]) {
    const u = V(Math.cos(a * D2R), 0, Math.sin(a * D2R));
    const n = u.clone().cross(V(0, 1, 0));
    const m = new THREE.Matrix4().makeBasis(u, V(0, 1, 0), n).setPosition(O);
    solids.add('gold', new THREE.ShapeGeometry(new THREE.Shape(PROFILE.map(([r, y]) => new THREE.Vector2(r, y)))), { matrix: m, outline: null });
    solids.add('dark', new THREE.ShapeGeometry(new THREE.Shape(liquid.map(([r, y]) => new THREE.Vector2(r, y)))), { matrix: m, outline: null });
    const f = ink.on(O, u, V(0, 1, 0));
    f.path(PROFILE, S.heavy, true);
    f.hatch(PROFILE, 45, 0.036, st(S.hair, { c: C.gold, w: 0.007 }));
    for (let y = PROFILE[15][1] + 0.07; y < coffeeY - 0.02; y += 0.085) f.line(0.02, y, inner - 0.03, y, st(S.ext, { dash: 1, ds: 0.8 }));
    f.line(0.001, coffeeY, inner, coffeeY, S.gold);
  }
  ink.seg(V(O.x, -0.2, O.z), V(O.x, O.y + MUG.h + 0.45, O.z), S.centre);

  // handle: swept section, and the Bezier it was drawn with
  const H = [V(0.6, 1.12, 0), V(0.92, 1.12, 0), V(1.09, 0.9, 0), V(1.04, 0.56, 0), V(0.86, 0.34, 0), V(0.6, 0.33, 0)].map((p) => p.add(O));
  const radius = (u) => 0.078 + 0.035 * Math.pow(Math.abs(u * 2 - 1), 6);
  const curve = new THREE.CatmullRomCurve3(H);
  const tubeGeo = new THREE.TubeGeometry(curve, 32, 0.08, 10, false);
  const tp = tubeGeo.attributes.position, tn = tubeGeo.attributes.normal;
  for (let i = 0; i < tp.count; i++) {
    const z = tp.getZ(i) - O.z;
    tp.setZ(i, O.z + z * 1.3);
    tn.setZ(i, tn.getZ(i) / 1.3);
  }
  solids.add('raised', tubeGeo, { outline: 'heavy' });
  for (const o of [-0.1, 0.1]) piped(ink, H.map((p) => p.clone().add(V(0, 0, o * 0.4))), radius, { sides: 2, rings: o > 0 ? 7 : 0, s: S.thin, segs: 40 });
  const face = ink.on(V(O.x, O.y, O.z + 0.13));
  face.handles([0.59, 1.12], [1.28, 1.26], [1.3, 0.34], [0.59, 0.33], 0.075, st(S.thin, { c: C.gold }));

  coaster(ink, solids);
  spoon(ink, solids);
  shadow(scene, MUG.x, 0.004, MUG.z, 1.84, 1.84, { round: 0.92, soft: 0.35 });

  // dimensions
  const top = O.y + MUG.h;
  ink.dim(V(MUG.x - MUG.r, top, MUG.z), V(MUG.x + MUG.r, top, MUG.z), V(0, 0.55, 0), 'Ø124', 0.17);
  ink.dim(V(MUG.x + MUG.r, O.y, MUG.z), V(MUG.x + MUG.r, top, MUG.z), V(0.95, 0, 0), '135', 0.17);
  const f = ink.on(V(MUG.x, O.y, MUG.z + 0.64));
  f.balloon(1.75, 1.72, '9', 0.72, 1.3, 0.18);
  // wall and coaster, noted flat on the desk in front of the mug
  const r = ink.on(V(MUG.x, 0.02, MUG.z), V(1, 0, 0), V(0, 0, -1));
  r.leader(0.2, -0.86, 0.34, -1.45, 'WALL 8', 0.12, { sub: 'STONEWARE' });
  ink.on(V(MUG.x, top + 1.05, MUG.z)).text('SECTION C–C', 0, 0, 0.17, { align: 'c', c: C.white })
    .line(-0.62, -0.07, 0.62, -0.07, S.gold).text('SCALE 1:1', 0, -0.22, 0.095, { align: 'c', c: C.sky });

  return heat(scene, ink, top);
}

function coaster(ink, solids) {
  solids.add('wood', new THREE.CylinderGeometry(0.92, 0.9, 0.08, 56), { p: [MUG.x, 0.04, MUG.z], outline: 'med' });
  for (const [r, y, s] of [[0.92, 0.082, S.med], [0.9, 0.004, S.thin], [0.86, 0.083, S.hair], [0.78, 0.083, S.hair]]) ink.ring(V(MUG.x, y, MUG.z), V(0, 1, 0), r, s);
  for (let i = 0; i < 96; i++) {
    const a = (i / 96) * PI2, b = a + 0.035;
    ink.seg(V(MUG.x + Math.cos(a) * 0.902, 0.006, MUG.z + Math.sin(a) * 0.902), V(MUG.x + Math.cos(b) * 0.92, 0.078, MUG.z + Math.sin(b) * 0.92), S.hair);
  }
}

function spoon(ink, solids) {
  const q = new THREE.Quaternion().setFromAxisAngle(V(0, 1, 0), -0.62);
  const o = V(MUG.x + 0.72, 0.105, MUG.z + 0.62);
  const at = (x, y, z) => V(x, y, z).applyQuaternion(q).add(o);
  const bowl = new THREE.SphereGeometry(0.17, 24, 10, 0, PI2, Math.PI / 2, Math.PI / 2);
  solids.add('raised', bowl, { p: at(0, 0.055, 0), q, s: [0.72, 0.4, 1], outline: 'fine' });
  for (const [r, y] of [[1, 0.056], [0.7, 0.012]]) {
    ink.poly(Array.from({ length: 33 }, (_, i) => at(Math.cos((i / 32) * PI2) * 0.122 * r, y, Math.sin((i / 32) * PI2) * 0.17 * r)), r === 1 ? S.med : S.thin);
  }
  piped(ink, [at(0, 0.05, -0.15), at(0, 0.045, -0.3), at(0, 0.014, -0.55), at(0, 0.014, -0.98)], (u) => 0.016 + 0.024 * u * u, { sides: 2, rings: 4, s: S.thin, segs: 24 });
}

// streamlines of the rising heat, slowly turning, with the drift marked by arrowheads
function heat(scene, ink, top) {
  const g = new THREE.Group();
  g.position.set(MUG.x, top, MUG.z);
  scene.add(g);
  const pen = new Ink();
  const R = rng(19);
  for (let k = 0; k < 7; k++) {
    const ph = (k / 7) * PI2, r0 = 0.08 + R() * 0.2, rise = 1.5 + R() * 0.9;
    const pts = Array.from({ length: 49 }, (_, i) => {
      const u = i / 48, a = ph + u * (2.6 + R() * 0.001) * (k % 2 ? 1 : -1);
      const r = r0 + u * u * 0.34 + Math.sin(u * 7 + ph) * 0.04;
      return V(Math.cos(a) * r, 0.04 + u * rise, Math.sin(a) * r);
    });
    for (let i = 0; i < 48; i++) {
      const u = i / 48;
      pen.seg(pts[i], pts[i + 1], st(S.thin, { c: (k % 3 ? C.sky : C.pale).clone().multiplyScalar((1 - u) * 0.85 + 0.08), wave: 0 }), 0);
    }
    const tip = pts[32], d = pts[34].clone().sub(pts[30]).normalize();
    const side = d.clone().cross(V(0, 0, 1)).normalize();
    for (const s of [-1, 1]) pen.seg(tip, tip.clone().addScaledVector(d, -0.09).addScaledVector(side, 0.035 * s), st(S.thin, { c: C.sky, wave: 0 }));
  }
  pen.build(g);
  const f = ink.on(V(MUG.x + 0.55, top + 0.95, MUG.z));
  f.leader(-0.1, 0, 0.45, 0.42, 'COFFEE 85 °C', 0.12, { sub: 'AT 02:14' });
  return (t) => {
    const ph = (t / DUR) * PI2;
    g.rotation.y = -ph * 7;
    g.scale.set(1, 1 + 0.05 * Math.sin(ph * 13), 1);
  };
}
