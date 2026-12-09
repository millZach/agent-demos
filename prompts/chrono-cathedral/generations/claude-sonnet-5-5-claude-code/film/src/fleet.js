// The ancient ambush, entombed mid-manoeuvre. A fighter's path is an analytic
// loop, so its pose and its wake follow directly from how much motion-time the
// chrono field has given the spot where it froze.
import * as THREE from 'three';
import { vec, CrystalBuilder } from './geom.js';
import { C } from './cathedral.js';
import { chronoAt, setPulses } from './chrono.js';
import { sampleCamera, blocksTheRose } from './camera.js';
import { DURATION } from './timeline.js';
import { makeRng } from './rng.js';

const PI = Math.PI;

function shipGeometry(variant, hue) {
  const b = new CrystalBuilder(makeRng(900 + variant * 31 + Math.round(hue[0] * 97 + hue[2] * 13)));
  const Z = vec(0, 0, 1), Y = vec(0, 1, 0), X = vec(1, 0, 0);
  b.gem(vec(0, 0, 0.4), Z, 7.2, 0.68, C.diamond, { sides: 6, belly: 0.36, kind: 1 });
  b.gem(vec(0, 0.5, 0.9), Z, 2.4, 0.32, C.gold, { sides: 6, belly: 0.5, kind: 1 });
  for (const s of [-1, 1]) {
    if (variant === 0) {
      b.plate([vec(s * 0.4, 0, 1.3), vec(s * 3.7, -0.35, -1.9), vec(s * 3.4, -0.35, -2.5), vec(s * 0.4, 0, -1.7)], 0.16, Y, hue);
      b.plate([vec(s * 0.3, 0, 3.0), vec(s * 1.5, 0, 1.6), vec(s * 0.3, 0, 1.8)], 0.1, Y, hue);
      b.gem(vec(s * 3.55, -0.35, -1.0), Z, 3.4, 0.13, hue, { sides: 4, kind: 1 });
    } else {
      b.plate([vec(s * 0.4, 0, -0.4), vec(s * 3.4, 0.55, 1.4), vec(s * 3.6, 0.55, 0.4), vec(s * 0.4, 0, -2.1)], 0.18, Y, hue);
      b.plate([vec(s * 0.4, -0.1, -1.0), vec(s * 2.4, -0.9, -2.8), vec(s * 0.4, -0.1, -2.2)], 0.12, Y, hue);
      b.gem(vec(s * 3.5, 0.55, 1.6), Z, 3.0, 0.15, hue, { sides: 4, kind: 1, belly: 0.3 });
    }
    b.plate([vec(s * 0.35, 0.2, -0.7), vec(s * 1.05, 1.65, -2.7), vec(s * 0.35, 0.2, -2.3)], 0.1, X, hue);
    b.sweep([vec(s * 0.62, -0.05, -1.4), vec(s * 0.62, -0.05, -2.3), vec(s * 0.62, -0.05, -3.0)], (t) => 0.34 + 0.06 * t, C.sapphire, { sides: 6, kind: 1, tip: 0.2 });
  }
  return b.build();
}

function trailGeometry(segments = 96, sides = 5) {
  const tube = [], hash = [], rng = makeRng(77);
  for (let i = 0; i < segments; i++) {
    const u0 = i / segments, u1 = (i + 1) / segments;
    for (let k = 0; k < sides; k++) {
      const a0 = (k / sides) * PI * 2, a1 = ((k + 1) / sides) * PI * 2, mid = (a0 + a1) / 2;
      const h = rng();
      for (const [u, a, e] of [[u0, a0, 0], [u0, a1, 1], [u1, a1, 1], [u0, a0, 0], [u1, a1, 1], [u1, a0, 0]]) {
        tube.push(u, a, mid, e);
        hash.push(h);
      }
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(new Float32Array((tube.length / 4) * 3), 3));
  g.setAttribute('aTube', new THREE.Float32BufferAttribute(tube, 4));
  g.setAttribute('aHash', new THREE.Float32BufferAttribute(hash, 1));
  return g;
}

function ribbonGeometry(segments = 96) {
  const data = [], index = [];
  let base = 0;
  for (const strand of [-1, 0, 1]) {
    for (let i = 0; i <= segments; i++) {
      for (const side of [-1, 1]) data.push(i / segments, side, strand);
      if (i > 0) {
        const b = base + (i - 1) * 2;
        index.push(b, b + 1, b + 2, b + 1, b + 3, b + 2);
      }
    }
    base += (segments + 1) * 2;
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(new Float32Array((data.length / 3) * 3), 3));
  g.setAttribute('aTrail', new THREE.Float32BufferAttribute(data, 3));
  g.setIndex(index);
  return g;
}

function specs() {
  const rng = makeRng(4242);
  const list = [];
  const add = (at, D, U, V, omega, phase, o = {}) =>
    list.push({ at, D, U, V, omega, phase, rate: 1, len: 2.4, scale: 1, variant: 0, color: C.cyan, ...o });
  // The squadron beside us at the opening: roars past, freezes mid-turn.
  add([-9.5, 12.5, 22], [1.0, 0.6, -21], [3.6, 0, 0], [0, 2.6, 0], 1.35, 0.5, { color: C.cyan, len: 1.9, scale: 0.95 });
  add([10, 10, 18], [-0.8, 0.9, -22], [-3.6, 0, 0], [0, 2.4, 0], 1.25, 0.9, { color: C.emerald, len: 1.9, scale: 0.95 });
  add([-13.5, 20, 4], [1.2, 0.4, -20], [4.5, 0, 0], [0, 3.0, 0], 1.1, 0.2, { color: C.cyan, len: 2.1 });
  add([13.5, 18.5, -3], [-1.0, 0.6, -20], [-4.5, 0, 0], [0, 3.2, 0], 1.2, 1.3, { color: C.emerald, len: 2.1 });
  add([-3.5, 27, -14], [0.6, 0.2, -19], [3.0, 0, 0], [0, 3.8, 0], 1.0, 2.0, { color: C.sapphire, len: 2.3, scale: 1.1, variant: 1 });
  // Already ablaze down the aisle at t = 0.
  add([-8, 21, -36], [1.5, 0.8, -15], [5, 0, 0], [0, 4, 0], 1.5, 0.3, { color: C.amber, len: 2.6, scale: 1.15, variant: 1 });
  add([9, 29, -56], [-1.4, -0.4, -14], [-6, 0, 0], [0, 4, 0], 1.4, 1.1, { color: C.magenta, len: 2.8, scale: 1.2 });
  // Crossing the aisle just inside the opening front: ignition on frame zero.
  add([-7, 17, -13], [15, 1.4, -6], [0, 0, 4], [0, 4.5, 0], 1.5, 0.4, { color: C.amber, len: 3.2, scale: 1.2, variant: 1, flame: 2.6 });
  add([8, 24, -22], [-16, -0.8, -5], [0, 0, 4], [0, 4.5, 0], 1.4, 2.2, { color: C.magenta, len: 3.2, scale: 1.2, flame: 2.4 });
  // Loitering high in the nave.
  for (let i = 0; i < 9; i++) {
    const s = i % 2 ? 1 : -1;
    add([s * rng.range(5, 14), rng.range(31, 55), -62 - i * 17], [-s * rng.range(1, 4), rng.range(-1, 1.5), -rng.range(5, 9)],
      [0, 0, rng.range(6, 9)], [s * 5, -rng.range(4, 6), 0], rng.range(1.1, 1.6), rng.range(0, 6.28),
      { color: rng.pick([C.cyan, C.emerald, C.amber, C.crimson]), len: rng.range(2.4, 3.4), variant: i % 3 === 0 ? 1 : 0 });
  }
  // The Frozen Dogfight Gallery: looping wakes that read as flying buttresses.
  const gallery = [
    [31, 27, -105], [53, 15, -111], [50, 31, -119], [30, 13, -121], [55, 25, -135], [29, 30, -141], [48, 39, -150],
    [34, 17, -157], [53, 16, -162], [34, 39, -101], [57, 27, -95], [47, 14, -172], [53, 40, -164], [26, 11, -109],
  ];
  gallery.forEach((at, i) => {
    const heading = vec(i % 2 ? 0.35 : -0.35, rng.range(-0.12, 0.2), i % 3 === 0 ? 1 : -1).normalize();
    const R = rng.range(5.5, 8.5);
    const side = vec(0, 1, 0).cross(heading).normalize();
    const lift = vec(0, -1, 0).addScaledVector(side, rng.range(-0.9, 0.9)).normalize().multiplyScalar(R);
    add(at, heading.clone().multiplyScalar(rng.range(5, 8)).toArray(), heading.clone().multiplyScalar(R * 0.85).toArray(), lift.toArray(),
      rng.range(1.35, 1.8), rng.range(-0.4, 1.6),
      { color: i % 2 ? (i % 4 === 1 ? C.amber : C.crimson) : (i % 4 === 0 ? C.cyan : C.emerald), len: rng.range(2.3, 3.3), variant: i % 2, scale: rng.range(0.95, 1.25) });
  });
  // Choir squadrons, circling the Rose Window until the Great Pulse frees them.
  for (let i = 0; i < 18; i++) {
    const a = (i / 18) * PI * 2 + 0.2;
    const r = rng.range(17, 29);
    const at = [Math.cos(a) * r, 43 + Math.sin(a) * r * 0.85, -rng.range(237, 281)];
    const tang = vec(-Math.sin(a), Math.cos(a) * 0.85, rng.range(-0.1, 0.25)).normalize();
    const radial = vec(Math.cos(a), Math.sin(a), 0);
    const R = rng.range(4.5, 7.5);
    add(at, tang.clone().multiplyScalar(rng.range(5.5, 8)).toArray(), tang.clone().multiplyScalar(R * 0.8).toArray(),
      radial.clone().multiplyScalar(R * 0.7).add(vec(0, 0, R * 0.5)).toArray(), rng.range(1.2, 1.6), rng.range(0, 6.28),
      { color: [C.cyan, C.gold, C.emerald, C.magenta][i % 4], len: rng.range(2.4, 3.4), variant: i % 2, scale: rng.range(0.9, 1.15) });
  }
  return keepOutOfTheLens(list);
}

// A ship's whole flight is known in advance, so move any spawn whose path would
// ever come close to the camera. Deterministic: no runtime steering.
function keepOutOfTheLens(list) {
  setPulses(0, []);
  const eyes = [];
  for (let t = 0; t <= DURATION; t += 0.2) eyes.push([t, sampleCamera(t).pos]);
  const nearest = (spec, at) => {
    let best = Infinity;
    for (const [t, eye] of eyes) {
      const s = chronoAt(at[0], at[1], at[2], t).lam * spec.rate;
      const a = spec.omega * s + spec.phase;
      const p = [0, 1, 2].map((i) => at[i] + spec.D[i] * s
        + spec.U[i] * (Math.sin(a) - Math.sin(spec.phase)) + spec.V[i] * (Math.cos(a) - Math.cos(spec.phase)));
      best = Math.min(best, Math.hypot(p[0] - eye[0], p[1] - eye[1], p[2] - eye[2]));
      if (t >= 17 && t <= 24 && blocksTheRose(p[0], p[1], p[2])) best = 0;
    }
    return best;
  };
  const nudges = [[0, 0, 0]];
  for (const r of [7, 12, 18]) nudges.push([0, r, 0], [r, 0, 0], [-r, 0, 0], [0, -r * 0.6, 0], [0, 0, r], [0, 0, -r], [r, r, 0], [-r, r, 0]);
  for (const spec of list) {
    const clear = 10.5 * Math.max(spec.scale, 1);
    const base = spec.at;
    for (const n of nudges) {
      spec.at = [base[0] + n[0], base[1] + n[1], base[2] + n[2]];
      if (nearest(spec, spec.at) >= clear) break;
    }
  }
  return list;
}

export function buildFleet(materials) {
  const geoCache = new Map();
  const tube = trailGeometry();
  const ribbon = ribbonGeometry();
  const ships = specs().map((spec) => {
    const key = `${spec.variant}:${spec.color.join()}`;
    if (!geoCache.has(key)) geoCache.set(key, shipGeometry(spec.variant, spec.color));
    const D = vec(...spec.D), U = vec(...spec.U), W = vec(...spec.V);
    const A = vec(...spec.at).addScaledVector(U, -Math.sin(spec.phase)).addScaledVector(W, -Math.cos(spec.phase));
    const uniforms = {
      uA: { value: A }, uD: { value: D }, uU: { value: U }, uW: { value: W },
      uOmega: { value: new THREE.Vector2(spec.omega, spec.phase) },
      uSpan: { value: new THREE.Vector2(-spec.len, 0) },
      uRadius: { value: 0.4 * spec.scale * (spec.flame || 1) },
      uColor: { value: new THREE.Color(...spec.color) },
      uWing: { value: 2.9 * spec.scale },
    };
    spec.scale *= 1.4;
    const mesh = new THREE.Mesh(geoCache.get(key));
    mesh.scale.setScalar(spec.scale);
    const trail = new THREE.Mesh(tube, materials.trail(uniforms));
    const wake = new THREE.Mesh(ribbon, materials.trailLine(uniforms));
    trail.frustumCulled = wake.frustumCulled = false;
    return { spec, A, D, U, W, uniforms, mesh, trail, wake };
  });

  // Engine flares for every ship, two apiece, in one point cloud.
  const glow = new THREE.BufferGeometry();
  const n = ships.length * 2;
  for (const [name, size] of [['position', 3], ['iColor', 3], ['iSize', 1]]) {
    glow.setAttribute(name, new THREE.BufferAttribute(new Float32Array(n * size), size).setUsage(THREE.DynamicDrawUsage));
  }
  const glowPoints = new THREE.Points(glow, materials.glow);
  glowPoints.frustumCulled = false;
  return { ships, glowPoints };
}

const m = new THREE.Matrix4();
const right = new THREE.Vector3(), up = new THREE.Vector3(), fwd = new THREE.Vector3(), acc = new THREE.Vector3(), pos = new THREE.Vector3();

export function poseFleet(fleet, t) {
  const g = fleet.glowPoints.geometry;
  const gp = g.attributes.position, gc = g.attributes.iColor, gs = g.attributes.iSize;
  fleet.ships.forEach((ship, i) => {
    const { spec, A, D, U, W } = ship;
    const { live, lam } = chronoAt(spec.at[0], spec.at[1], spec.at[2], t);
    const s = lam * spec.rate;
    const a = spec.omega * s + spec.phase;
    const sin = Math.sin(a), cos = Math.cos(a);
    pos.copy(A).addScaledVector(D, s).addScaledVector(U, sin).addScaledVector(W, cos);
    fwd.copy(D).addScaledVector(U, cos * spec.omega).addScaledVector(W, -sin * spec.omega);
    const speed = fwd.length();
    fwd.divideScalar(speed);
    acc.set(0, 0, 0).addScaledVector(U, -sin * spec.omega ** 2).addScaledVector(W, -cos * spec.omega ** 2);
    up.set(0, 1, 0).addScaledVector(acc, 0.12);
    up.addScaledVector(fwd, -up.dot(fwd)).normalize();
    right.crossVectors(up, fwd).normalize();
    up.crossVectors(fwd, right);
    m.makeBasis(right, up, fwd);
    ship.mesh.position.copy(pos);
    ship.mesh.quaternion.setFromRotationMatrix(m);
    ship.mesh.updateMatrixWorld(true);
    // the wake ends just behind the engines
    const head = s - (2.8 * spec.scale) / speed;
    ship.uniforms.uSpan.value.set(head - spec.len, head);
    for (let k = 0; k < 2; k++) {
      const j = i * 2 + k;
      pos.set((k ? 0.62 : -0.62), -0.05, -3.4).applyMatrix4(ship.mesh.matrixWorld);
      gp.setXYZ(j, pos.x, pos.y, pos.z);
      const gain = 0.28 + 1.25 * live;
      gc.setXYZ(j, (spec.color[0] * 0.9 + 0.08 + live * 0.5) * gain, (spec.color[1] * 0.9 + 0.06 + live * 0.22) * gain, (spec.color[2] * 0.9 + 0.05) * gain);
      gs.setX(j, (1.1 + 1.7 * live) * spec.scale);
    }
  });
  gp.needsUpdate = gc.needsUpdate = gs.needsUpdate = true;
}
