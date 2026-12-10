// The real things on the drawing: brass, steel and amber acrylic drafting instruments and
// rolled prints, lit and reflective, so the luminous lines have something solid to lie against.
import * as THREE from 'three';
import { V, col, rng, mesh, roundedBox, canvasTexture, PI2, DUR } from '../common.js';
import { lathe, slab, roundRect } from '../kit.js';
import { Ink, Draft, S, st, C } from './ink.js';
import { shadow } from './paint.js';
import { strokeText } from './font.js';
import { poseQuat, gearPts } from './wire.js';

const Y = V(0, 1, 0);
const flat = (g) => g.rotateX(-Math.PI / 2);

const solidRod = (parent, a, b, r0, r1, mat, sides = 20) => {
  const d = b.clone().sub(a);
  const m = mesh(parent, new THREE.CylinderGeometry(r1, r0, d.length(), sides), mat, { p: a.clone().lerp(b, 0.5), cast: false, receive: false });
  m.quaternion.copy(poseQuat(d));
  return m;
};

export function buildInstruments(ctx) {
  const compass = compassSet(ctx);
  setSquare(ctx);
  protractor(ctx);
  scaleRule(ctx);
  mechanicalPencil(ctx);
  rolls(ctx);
  inkBottle(ctx);
  eraserShield(ctx);
  pins(ctx);
  return compass;
}

// a bow compass walking its circle: needle leg planted, pencil leg drawing, arc left behind
function compassSet({ scene, ink, M }) {
  const centre = V(-7.12, 0, 4.55), R = 0.62;
  const { brass, steel, lacquer, graphite } = M.real;
  const g = new THREE.Group();
  g.position.copy(centre);
  scene.add(g);
  const apex = V(R / 2, 1.62, 0), needle = V(0, 0.01, 0), lead = V(R, 0.01, 0);
  for (const [foot, tip] of [[needle, steel], [lead, graphite]]) {
    const dir = apex.clone().sub(foot).normalize();
    const knee = foot.clone().addScaledVector(dir, 0.62), ankle = foot.clone().addScaledVector(dir, 0.18);
    solidRod(g, apex, knee, 0.055, 0.062, brass);
    solidRod(g, knee, ankle, 0.034, 0.05, brass);
    solidRod(g, ankle, foot, 0.006, 0.026, tip);
    mesh(g, new THREE.SphereGeometry(0.075, 20, 14), brass, { p: knee });
    for (const k of [0.3, 0.34, 0.38]) {
      const ring = mesh(g, new THREE.TorusGeometry(0.05, 0.008, 8, 24), steel, { p: foot.clone().addScaledVector(dir, k) });
      ring.quaternion.setFromUnitVectors(V(0, 0, 1), dir);
    }
  }
  // hinge, handle and the threaded spreader with its thumb wheel
  mesh(g, new THREE.CylinderGeometry(0.13, 0.13, 0.16, 32), brass, { p: apex, r: [Math.PI / 2, 0, 0] });
  mesh(g, new THREE.CylinderGeometry(0.045, 0.045, 0.2, 20), steel, { p: apex, r: [Math.PI / 2, 0, 0] });
  solidRod(g, apex.clone().add(V(0, 0.1, 0)), apex.clone().add(V(0, 0.42, 0)), 0.045, 0.05, lacquer);
  mesh(g, new THREE.SphereGeometry(0.058, 20, 14), brass, { p: apex.clone().add(V(0, 0.44, 0)) });
  for (let i = 0; i < 7; i++) mesh(g, new THREE.TorusGeometry(0.052, 0.006, 6, 24), brass, { p: apex.clone().add(V(0, 0.17 + i * 0.032, 0)), r: [Math.PI / 2, 0, 0] });
  const at = (u, f) => f.clone().lerp(apex, u);
  solidRod(g, at(0.5, needle), at(0.5, lead), 0.012, 0.012, steel, 10);
  const wheel = mesh(g, new THREE.CylinderGeometry(0.07, 0.07, 0.07, 28), brass, { p: at(0.5, needle).lerp(at(0.5, lead), 0.5), r: [0, 0, Math.PI / 2] });
  for (let i = 0; i < 24; i++) {
    const a = (i / 24) * PI2;
    mesh(wheel, new THREE.BoxGeometry(0.012, 0.074, 0.012), brass, { p: [Math.cos(a) * 0.07, 0, Math.sin(a) * 0.07], cast: false });
  }
  const guide = ink.on(V(centre.x, 0.012, centre.z), V(1, 0, 0), V(0, 0, -1));
  guide.circle(0, 0, R, st(S.hidden, { c: C.cobalt })).cross(0, 0, R + 0.18).circle(0, 0, 0.05, S.dim, 12);
  guide.text('R62', -R * 0.38, R * 0.42, 0.1, { c: C.pale });
  shadow(scene, centre.x, 0.004, centre.z, 0.16, 0.16, { round: 0.08, soft: 0.25 });

  // the arc it has just drawn, brightest at the lead and fading round behind it
  const arc = new THREE.Group();
  arc.position.set(centre.x, 0.016, centre.z);
  scene.add(arc);
  const pen = new Ink(), N = 36;
  const on = (a) => V(Math.cos(a) * R, 0, -Math.sin(a) * R);
  for (let i = 0; i < N; i++) {
    const k = 0.12 + 0.88 * ((i + 1) / N) ** 2;
    pen.poly([0, 0.5, 1].map((u) => on(((i + u) / N) * PI2)), st(S.gold, { c: C.gold.clone().multiplyScalar(k), wave: 0 }));
  }
  pen.build(arc);
  return (t) => {
    const a = (((t / DUR) * 9) % 1) * PI2; // nine whole turns per loop
    g.rotation.y = a;
    arc.rotation.y = a;
  };
}

// 45-degree set square in amber acrylic with engraved edges
function setSquare({ scene, ink, M }) {
  const o = V(7.25, 0, 4.85), ry = -0.12;
  const outer = [[0, 0], [1.7, 0], [0, 1.7]];
  const shape = new THREE.Shape(outer.map(([x, y]) => new THREE.Vector2(x, y)));
  shape.holes.push(new THREE.Path([[0.34, 0.34], [0.34, 0.82], [0.82, 0.34]].map(([x, y]) => new THREE.Vector2(x, y))));
  const g = new THREE.ExtrudeGeometry(shape, { depth: 0.04, bevelEnabled: true, bevelThickness: 0.008, bevelSize: 0.008, bevelOffset: -0.008, bevelSegments: 2 });
  mesh(scene, flat(g), M.real.amber, { p: [o.x, 0.012, o.z], r: [0, ry, 0], cast: false });
  const q = new THREE.Quaternion().setFromAxisAngle(Y, ry);
  const d = ink.on(V(o.x, 0.064, o.z), V(1, 0, 0).applyQuaternion(q), V(0, 0, -1).applyQuaternion(q));
  d.path(outer, st(S.gold, {}), true).path([[0.34, 0.34], [0.34, 0.82], [0.82, 0.34]], S.dim, true);
  for (let i = 1; i <= 29; i++) {
    const x = 0.1 + i * 0.05, l = i % 10 === 0 ? 0.12 : i % 5 === 0 ? 0.09 : 0.055;
    if (x < 1.52) d.line(x, 0.015, x, 0.015 + l, S.engrave).line(0.015, x, 0.015 + l, x, S.engrave);
    if (i % 5 === 0 && i < 27) d.text(String(i / 5), x, 0.17, 0.07, { align: 'c', c: C.pale });
  }
  d.text('45°', 1.12, 0.27, 0.085, { c: C.pale }).arc(1.7, 0, 0.4, 135, 180, S.ext);
  shadow(scene, o.x + 0.65, 0.003, o.z - 0.5, 1.0, 0.7, { ry: 0.6, round: 0.3, soft: 0.35, dark: 0.35 });
}

function protractor({ scene, ink, M }) {
  const o = V(-8.05, 0, 1.72), R = 0.76;
  const shape = new THREE.Shape();
  shape.moveTo(-R, -0.08);
  shape.lineTo(R, -0.08);
  shape.lineTo(R, 0);
  shape.absarc(0, 0, R, 0, Math.PI, false);
  shape.lineTo(-R, -0.08);
  const hole = new THREE.Path();
  hole.moveTo(-0.32, 0.1);
  hole.lineTo(0.32, 0.1);
  hole.absarc(0, 0.1, 0.32, 0, Math.PI, false);
  shape.holes.push(hole);
  mesh(scene, flat(new THREE.ExtrudeGeometry(shape, { depth: 0.03, bevelEnabled: false, curveSegments: 48 })), M.real.amber, { p: [o.x, 0.012, o.z], cast: false });
  const d = ink.on(V(o.x, 0.047, o.z), V(1, 0, 0), V(0, 0, -1));
  d.arc(0, 0, R, 0, 180, S.gold).line(-R, -0.08, R, -0.08, S.gold).arc(0, 0.1, 0.32, 0, 180, S.dim).line(-0.32, 0.1, 0.32, 0.1, S.dim);
  d.cross(0, 0, 0.1, S.dim);
  for (let a = 0; a <= 180; a += 2) {
    const r = a % 10 === 0 ? 0.13 : 0.07, x = Math.cos((a * Math.PI) / 180), y = Math.sin((a * Math.PI) / 180);
    d.line(x * (R - 0.02), y * (R - 0.02), x * (R - 0.02 - r), y * (R - 0.02 - r), a % 10 === 0 ? S.dim : S.ext);
    if (a % 30 === 0) d.text(String(a), x * 0.68, y * 0.68 - 0.025, 0.055, { align: 'c', c: C.pale });
  }
}

// a triangular scale rule lying along the front of the desk
function scaleRule({ scene, ink, M }) {
  const x0 = -0.85, x1 = 2.45, z = 4.83, L = x1 - x0, s = 0.17;
  const h = s * 0.866;
  const tri = new THREE.Shape([new THREE.Vector2(-s / 2, 0), new THREE.Vector2(s / 2, 0), new THREE.Vector2(0, h)]);
  const g = new THREE.ExtrudeGeometry(tri, { depth: L, bevelEnabled: true, bevelThickness: 0.006, bevelSize: 0.006, bevelOffset: -0.006, bevelSegments: 2 });
  g.rotateY(Math.PI / 2);
  mesh(scene, g, M.real.brass, { p: [x0, 0.006, z], cast: false });
  // graduations on the face that looks up and toward the viewer
  const v = V(0, h, -s / 2).normalize();
  const d = ink.on(V(x0, 0.016, z + s / 2 + 0.004), V(1, 0, 0), v);
  for (let i = 0; i <= 160; i++) {
    const x = 0.05 + i * 0.02;
    if (x > L - 0.04) break;
    const len = i % 10 === 0 ? 0.075 : i % 5 === 0 ? 0.055 : 0.035;
    d.line(x, 0.19 - len, x, 0.19, S.engrave);
    if (i % 20 === 0) d.text(String(i / 2), x, 0.04, 0.062, { align: 'c', c: S.engrave.c, s: S.engrave });
  }
  d.text('1:5', L - 0.2, 0.05, 0.062, { align: 'c', c: S.engrave.c, s: S.engrave });
  for (const y of [0.002, 0.192]) d.line(0, y, L, y, st(S.thin, { c: C.pale }));
  shadow(scene, (x0 + x1) / 2, 0.003, z, L, s, { round: 0.05, soft: 0.12 });
}

function mechanicalPencil({ scene, M }) {
  const a = V(-2.3, 0.075, 5.08), b = V(-1.08, 0.075, 4.62);
  const d = b.clone().sub(a).normalize();
  const g = new THREE.Group();
  g.position.copy(a);
  g.quaternion.copy(poseQuat(d));
  scene.add(g);
  const L = a.distanceTo(b);
  const { lacquer, brass, steel, graphite } = M.real;
  mesh(g, lathe([[0.001, 0], [0.04, 0.005], [0.052, 0.05], [0.055, 0.12], [0.055, L * 0.62], [0.001, L * 0.62]], 24), lacquer);
  for (let i = 0; i < 18; i++) mesh(g, new THREE.TorusGeometry(0.056, 0.0075, 6, 24), steel, { p: [0, L * 0.62 + i * 0.018, 0], r: [Math.PI / 2, 0, 0] });
  mesh(g, lathe([[0.058, L * 0.62 + 0.32], [0.056, L - 0.18], [0.02, L - 0.05], [0.012, L - 0.04], [0.012, L + 0.05], [0.001, L + 0.05]], 24), brass);
  mesh(g, new THREE.CylinderGeometry(0.005, 0.005, 0.07, 6), graphite, { p: [0, L + 0.08, 0] });
  mesh(g, new THREE.CylinderGeometry(0.03, 0.03, 0.1, 16), brass, { p: [0, -0.05, 0] });
  mesh(g, roundedBox(0.026, 0.42, 0.012, 0.005), brass, { p: [0, 0.3, 0.068] });
  mesh(g, new THREE.TorusGeometry(0.058, 0.008, 8, 24), brass, { p: [0, 0.09, 0], r: [Math.PI / 2, 0, 0] });
  shadow(scene, (a.x + b.x) / 2, 0.003, (a.z + b.z) / 2, L + 0.1, 0.11, { ry: Math.atan2(-d.z, d.x), round: 0.05, soft: 0.1 });
}

// a printed blueprint, drawn once for the rolls
function printTexture(seed) {
  return canvasTexture(1024, 512, (g, w, h) => {
    const r = rng(seed);
    g.fillStyle = '#0d2c74'; g.fillRect(0, 0, w, h);
    for (let i = 0; i < 260; i++) {
      const x = r() * w, y = r() * h, rad = 10 + r() * 90;
      const grad = g.createRadialGradient(x, y, 0, x, y, rad);
      grad.addColorStop(0, r() < 0.5 ? 'rgba(80,130,230,.13)' : 'rgba(0,4,30,.2)');
      grad.addColorStop(1, 'rgba(0,0,0,0)');
      g.fillStyle = grad; g.fillRect(x - rad, y - rad, rad * 2, rad * 2);
    }
    g.strokeStyle = 'rgba(190,215,255,.16)'; g.lineWidth = 1;
    for (let x = 0; x < w; x += 32) { g.beginPath(); g.moveTo(x, 0); g.lineTo(x, h); g.stroke(); }
    for (let y = 0; y < h; y += 32) { g.beginPath(); g.moveTo(0, y); g.lineTo(w, y); g.stroke(); }
    g.lineCap = 'round'; g.lineJoin = 'round';
    const path = (pts, close) => { g.beginPath(); pts.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y))); if (close) g.closePath(); g.stroke(); };
    g.strokeStyle = '#d8e8ff';
    for (let i = 0; i < 12; i++) {
      const x = 60 + r() * (w - 200), y = 60 + r() * (h - 150);
      g.lineWidth = 2 + r() * 2;
      if (i % 3 === 0) path(gearPts(x, y, 24 + r() * 34, 12 + Math.floor(r() * 12)), true);
      else if (i % 3 === 1) { const bw = 40 + r() * 130, bh = 30 + r() * 80; path([[x, y], [x + bw, y], [x + bw, y + bh], [x, y + bh]], true); g.lineWidth = 1.2; path([[x - 20, y + bh / 2], [x + bw + 20, y + bh / 2]]); }
      else { for (const k of [1, 0.55]) { g.beginPath(); g.arc(x, y, 40 * k, 0, 7); g.stroke(); } }
    }
    g.lineWidth = 2.2;
    for (let i = 0; i < 9; i++) strokeText(['SHEET 2', 'DETAIL A', 'SCALE 1:5', 'R3650', 'DRS-002', 'SECTION A–A', 'REV C'][i % 7], 18 + r() * 12, 40 + r() * (w - 220), 40 + r() * (h - 80), (pts) => path(pts.map(([x, y]) => [x, y])));
  });
}

function rolls({ scene, ink, M }) {
  const list = [[V(-4.75, 0.23, -1.5), 0.22, 2.5, 0.42, 5], [V(-4.55, 0.18, -0.98), 0.17, 2.2, 0.55, 9], [V(-4.72, 0.55, -1.24), 0.15, 2.0, 0.34, 14], [V(8.35, 0.2, -1.05), 0.19, 2.5, 1.45, 21], [V(7.88, 0.15, -0.7), 0.14, 2.0, 1.66, 27]];
  for (const [p, r, L, ry, seed] of list) {
    const map = printTexture(seed);
    const paper = new THREE.MeshStandardMaterial({ map, roughness: 0.78, envMapIntensity: 1.6, emissive: col('#ffffff', 0.12), emissiveMap: map, side: THREE.DoubleSide });
    const q = new THREE.Quaternion().setFromAxisAngle(Y, ry);
    const u = V(1, 0, 0).applyQuaternion(q);
    const tube = new THREE.CylinderGeometry(r, r, L, 40, 1, true).rotateZ(-Math.PI / 2);
    mesh(scene, tube, paper, { p, r: [0, ry, 0], cast: false });
    for (const s of [-1, 1]) {
      const end = p.clone().addScaledVector(u, (s * L) / 2);
      const spiral = Array.from({ length: 90 }, (_, i) => {
        const a = (i / 22) * PI2, rr = r * (1 - i / 120);
        return end.clone().add(V(0, Math.sin(a) * rr, 0)).addScaledVector(V(0, 0, 1).applyQuaternion(q), Math.cos(a) * rr);
      });
      ink.poly(spiral, st(S.thin, { c: C.sky }));
    }
    const band = mesh(scene, new THREE.CylinderGeometry(r + 0.012, r + 0.012, 0.13, 40, 1, true).rotateZ(-Math.PI / 2), M.real.brassDull, { p: p.clone().addScaledVector(u, L * 0.18), r: [0, ry, 0], cast: false });
    band.material.side = THREE.DoubleSide;
    shadow(scene, p.x, 0.003, p.z, L, r * 1.8, { ry, round: r, soft: 0.22 });
  }
}

function inkBottle({ scene, ink, M }) {
  const o = [8.15, 0, 3.15];
  mesh(scene, lathe([[0.001, 0], [0.3, 0.005], [0.34, 0.05], [0.34, 0.38], [0.28, 0.46], [0.15, 0.5], [0.14, 0.58], [0.001, 0.58]], 48), M.real.lacquer, { p: o });
  mesh(scene, lathe([[0.001, 0.57], [0.17, 0.57], [0.175, 0.72], [0.15, 0.74], [0.001, 0.74]], 48), M.real.brass, { p: o });
  for (let i = 0; i < 30; i++) {
    const a = (i / 30) * PI2;
    ink.seg(V(o[0] + Math.cos(a) * 0.177, 0.59, o[2] + Math.sin(a) * 0.177), V(o[0] + Math.cos(a) * 0.177, 0.71, o[2] + Math.sin(a) * 0.177), S.ext);
  }
  const label = ink.on(V(o[0], 0.22, o[2] + 0.346));
  label.rect(-0.24, -0.11, 0.48, 0.24, S.gold).text('INDIAN INK', 0, 0.015, 0.055, { align: 'c', c: C.pale }).text('WATERPROOF', 0, -0.07, 0.04, { align: 'c', c: C.sky });
  shadow(scene, o[0], 0.003, o[2], 0.68, 0.68, { round: 0.34, soft: 0.25 });
}

// the thin steel plate draughtsmen rub out through
function eraserShield({ scene, ink, M }) {
  const o = V(7.6, 0.014, 2.8), ry = 0.35;
  mesh(scene, flat(slab(roundRect(0.86, 0.52, 0.07), 0.012, 0.003, 1)), M.real.steel, { p: o, r: [0, ry, 0], cast: false });
  const q = new THREE.Quaternion().setFromAxisAngle(Y, ry);
  const d = ink.on(V(o.x, 0.024, o.z), V(1, 0, 0).applyQuaternion(q), V(0, 0, -1).applyQuaternion(q));
  const dark = st(S.engrave, { w: 0.03, max: 4 });
  for (const x of [-0.28, -0.18, -0.08]) d.line(x, 0.07, x, 0.19, dark);
  for (const y of [-0.08, -0.17]) d.line(-0.3, y, -0.02, y, dark);
  d.circle(0.13, 0.12, 0.045, dark).circle(0.29, 0.12, 0.03, dark).arc(0.22, -0.18, 0.14, 40, 140, dark).line(0.09, -0.1, 0.35, -0.1, dark);
}

function pins({ scene, M }) {
  const dome = new THREE.SphereGeometry(0.085, 20, 10, 0, PI2, 0, Math.PI / 2).scale(1, 0.55, 1);
  for (const [x, y, z] of [[-6.2, 0.01, 4.75], [-3.65, 0.01, 2.2], [8.35, 0.01, 4.1], [5.9, 0.01, 1.7], [8.5, 0.01, 0.35]]) {
    mesh(scene, dome, M.real.brass, { p: [x, y, z] });
    mesh(scene, new THREE.TorusGeometry(0.086, 0.01, 8, 28), M.real.brass, { p: [x, y + 0.004, z], r: [Math.PI / 2, 0, 0] });
    shadow(scene, x, 0.003, z, 0.17, 0.17, { round: 0.085, soft: 0.08 });
  }
}
