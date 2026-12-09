/**
 * Stinger: the Obsidian Armada mine-layer gunboat.
 *
 * A flat, low raider hull with a wedge bow and a slit-visor cockpit. From the stern a segmented
 * tail boom rises and arches forward over the hull like a scorpion's tail, ending above the
 * cockpit in one heavy twin-barrel cannon. Engine outriggers sit at the rear corners, and a
 * rear-facing mine dispenser with a visible stack of Rift Mines sits at the base of the tail.
 *
 * All layout numbers below are in studs (1 stud = 0.25 world units). Y up, -Z is the nose.
 */
import * as THREE from 'three';
import {
  BrickAssembler,
  checkBoxesConnectivity,
  type BrickPlacementOpts,
  type DetailLevel,
} from '../../bricks/BrickBuilder';
import { getBrickMaterial } from '../../bricks/BrickMaterials';
import { getBrickHex, type BrickColorName } from '../../bricks/BrickPalette';
import type { ShipAnimationState, ShipModelHandle } from '../../types';

const S = 0.25; // world units per stud
const P = 0.4; // plate height in studs

type V3 = readonly [number, number, number];
type Rot = [number, number, number];

// ---------------------------------------------------------------------------
// Geometry helpers (stud coordinates)
// ---------------------------------------------------------------------------

const _m4 = new THREE.Matrix4();
const _eu = new THREE.Euler();

function vec(p: V3): THREE.Vector3 {
  return new THREE.Vector3(p[0], p[1], p[2]);
}

function eulerFromBasis(x: THREE.Vector3, y: THREE.Vector3, z: THREE.Vector3): Rot {
  _m4.makeBasis(x, y, z);
  _eu.setFromRotationMatrix(_m4, 'YXZ');
  return [_eu.x, _eu.y, _eu.z];
}

/** Axis-aligned box from coordinate ranges. */
function boxR(
  a: BrickAssembler,
  x0: number,
  x1: number,
  y0: number,
  y1: number,
  z0: number,
  z1: number,
  opts: BrickPlacementOpts,
): void {
  const lo = Math.min(y0, y1);
  a.addBrick(
    (x0 + x1) * 0.5,
    lo / P,
    (z0 + z1) * 0.5,
    Math.abs(x1 - x0),
    Math.abs(z1 - z0),
    Math.abs(y1 - y0) / P,
    { studs: false, ...opts },
  );
}

/**
 * Planar convex facet through the given points (outer surface exactly on the points), extruded
 * `thick` studs inward (away from the `out` hint direction).
 */
function facet(a: BrickAssembler, pts: readonly V3[], thick: number, out: V3, opts: BrickPlacementOpts): void {
  const p = pts.map(vec);
  const c = new THREE.Vector3();
  for (const q of p) c.add(q);
  c.divideScalar(p.length);
  // Newell normal (robust for quads)
  const n = new THREE.Vector3();
  for (let i = 0; i < p.length; i++) {
    const cur = p[i];
    const nxt = p[(i + 1) % p.length];
    n.x += (cur.y - nxt.y) * (cur.z + nxt.z);
    n.y += (cur.z - nxt.z) * (cur.x + nxt.x);
    n.z += (cur.x - nxt.x) * (cur.y + nxt.y);
  }
  n.normalize();
  if (n.dot(vec(out)) < 0) n.negate();
  const u = new THREE.Vector3().subVectors(p[1], p[0]);
  u.addScaledVector(n, -u.dot(n)).normalize();
  const w = new THREE.Vector3().crossVectors(u, n);
  const local = p.map((q) => {
    const d = q.clone().sub(c);
    return [d.dot(u), d.dot(w)] as const;
  });
  const o = c.clone().addScaledVector(n, -thick);
  a.addPolygonPlate(o.x, o.y / P, o.z, local, thick / P, { ...opts, rot: eulerFromBasis(u, n, w) });
}

/** Rectangular strip whose centreline runs from p0 to p1; `h` measured along `up`, `w` across. */
function strip(
  a: BrickAssembler,
  p0: V3,
  p1: V3,
  w: number,
  h: number,
  up: V3,
  opts: BrickPlacementOpts,
): void {
  const A = vec(p0);
  const B = vec(p1);
  const dir = new THREE.Vector3().subVectors(B, A);
  const len = dir.length();
  dir.normalize();
  const y = vec(up);
  y.addScaledVector(dir, -y.dot(dir)).normalize();
  const x = new THREE.Vector3().crossVectors(y, dir);
  const mid = A.clone().add(B).multiplyScalar(0.5).addScaledVector(y, -h * 0.5);
  a.addBrick(mid.x, mid.y / P, mid.z, w, len, h / P, { studs: false, ...opts, rot: eulerFromBasis(x, y, dir) });
}

/** Cylinder / cone from p0 (radius r0) to p1 (radius r1). */
function rod(
  a: BrickAssembler,
  p0: V3,
  p1: V3,
  r0: number,
  r1: number,
  opts: BrickPlacementOpts & { segments?: number },
): void {
  const A = vec(p0);
  const B = vec(p1);
  const dir = new THREE.Vector3().subVectors(B, A);
  const len = dir.length();
  dir.normalize();
  const ref = Math.abs(dir.y) < 0.9 ? new THREE.Vector3(0, 1, 0) : new THREE.Vector3(1, 0, 0);
  const x = new THREE.Vector3().crossVectors(ref, dir).normalize();
  const z = new THREE.Vector3().crossVectors(x, dir);
  a.addCylinder(A.x, A.y / P, A.z, r0, r1, len / P, { studs: false, ...opts, rot: eulerFromBasis(x, dir, z) });
}

function lerp3(a: V3, b: V3, t: number): V3 {
  return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
}

function modulateEngines(meshes: THREE.Mesh[], base: number, time: number, state?: ShipAnimationState): void {
  const throttle = state?.throttle ?? 0.55;
  const boost = state?.boosting ? 1.55 : 1.0;
  const pulse = 1.0 + Math.sin(time * 18) * 0.05;
  const intensity = base * (0.76 + throttle * 0.52) * boost * pulse;
  for (const mesh of meshes) {
    const mat = mesh.material;
    if (mat instanceof THREE.MeshStandardMaterial) mat.emissiveIntensity = intensity;
  }
}

function boundingRadiusOf(root: THREE.Object3D): number {
  root.updateMatrixWorld(true);
  const box = new THREE.Box3().setFromObject(root);
  if (box.isEmpty()) return 7;
  const sphere = box.getBoundingSphere(new THREE.Sphere());
  return Number((sphere.radius + sphere.center.length()).toFixed(2));
}

// ---------------------------------------------------------------------------
// Layout (studs)
// ---------------------------------------------------------------------------

/** Hull knife-edge outline at y = 0, clockwise from the bow. */
const EDGE: ReadonlyArray<readonly [number, number]> = [
  [0, -28],
  [7, -13],
  [11, 3],
  [11, 17],
  [8, 23],
  [-8, 23],
  [-11, 17],
  [-11, 3],
  [-7, -13],
];
/** Raised deck outline (y = DECK_Y). */
const DECK: ReadonlyArray<readonly [number, number]> = [
  [0, -22],
  [4.2, -12],
  [7.2, 3],
  [7.2, 16.5],
  [5.2, 21],
  [-5.2, 21],
  [-7.2, 16.5],
  [-7.2, 3],
  [-4.2, -12],
];
/** Belly outline (y = BELLY_Y). */
const BELLY: ReadonlyArray<readonly [number, number]> = [
  [0, -21],
  [4.0, -11],
  [7.6, 3],
  [7.6, 16.5],
  [5.4, 21],
  [-5.4, 21],
  [-7.6, 16.5],
  [-7.6, 3],
  [-4.0, -11],
];
const DECK_Y = 2.6;
const BELLY_Y = -2.4;

/** Tail spine control points (y, z) from the base at the stern, arching forward over the hull. */
const SPINE: ReadonlyArray<readonly [number, number]> = [
  [2.4, 16.0],
  [7.0, 18.2],
  [11.6, 18.4],
  [15.6, 16.4],
  [18.8, 13.0],
  [21.0, 8.6],
  [22.1, 3.6],
  [22.0, -1.4],
  [21.0, -6.2],
];
const SEG_W: ReadonlyArray<number> = [4.0, 3.8, 3.5, 3.2, 2.9, 2.7, 2.5, 2.4];
const SEG_H: ReadonlyArray<number> = [3.8, 3.5, 3.2, 3.0, 2.8, 2.6, 2.4, 2.3];

const POD_X = 15;
const POD_R = 2.3;
const POD_Z0 = 5.5;
const POD_Z1 = 23.5;

const MINE_Z = 20.2;

/** Studs the whole model is lowered so its bounds are centred on the origin. */
const CENTRE_DROP = 10.4;

// ---------------------------------------------------------------------------
// Builder
// ---------------------------------------------------------------------------

export function buildStinger(detail: DetailLevel): ShipModelHandle {
  const hero = detail === 'hero';
  const asm = new BrickAssembler({ studScale: S, detail, seed: 7301 });

  const engineMat = getBrickMaterial('TRANS_ORANGE', { emissive: 2.6, unique: true });
  const emberMat = getBrickMaterial('TRANS_ORANGE', { emissive: 1.8, unique: true });
  const uniqueMats = [engineMat, emberMat];

  const BLK: BrickPlacementOpts = { color: 'BLACK', studs: false };
  const GUN: BrickPlacementOpts = { color: 'GUNMETAL', studs: false };
  const DRED: BrickPlacementOpts = { color: 'DARK_RED', studs: false };
  const DBG: BrickPlacementOpts = { color: 'DARK_BLUISH_GRAY', studs: false };
  const HAZ: BrickPlacementOpts = { color: 'DARK_ORANGE', studs: false };
  const EMBER: BrickPlacementOpts = { color: 'TRANS_ORANGE', materialOverride: emberMat, materialKey: 'stinger_ember', studs: false };
  const segs = hero ? 14 : 8;

  /** Facet quad between two outline loops (split into triangles when twisted). */
  const loopBand = (
    a: BrickAssembler,
    p: ReadonlyArray<readonly [number, number]>,
    py: number,
    q: ReadonlyArray<readonly [number, number]>,
    qy: number,
    i: number,
    thick: number,
    outY: number,
    opts: BrickPlacementOpts,
  ): void => {
    const n = p.length;
    const j = (i + 1) % n;
    const A: V3 = [p[i][0], py, p[i][1]];
    const B: V3 = [p[j][0], py, p[j][1]];
    const C: V3 = [q[j][0], qy, q[j][1]];
    const D: V3 = [q[i][0], qy, q[i][1]];
    const out: V3 = [(A[0] + B[0]) * 0.5, outY, (A[2] + B[2]) * 0.5 + 2];
    const va = vec(A);
    const nrm = new THREE.Vector3().subVectors(vec(B), va).cross(new THREE.Vector3().subVectors(vec(C), va));
    const planar = nrm.lengthSq() > 1e-6 && Math.abs(nrm.normalize().dot(new THREE.Vector3().subVectors(vec(D), va))) < 0.04;
    if (planar) facet(a, [A, B, C, D], thick, out, opts);
    else {
      if (vec(A).distanceTo(vec(B)) > 0.01) facet(a, [A, B, C], thick, out, opts);
      if (vec(C).distanceTo(vec(D)) > 0.01) facet(a, [A, C, D], thick, out, opts);
    }
  };

  // ===================== Hull =====================
  // Two-tone bevel: black inner slope, DARK_BLUISH_GRAY edge band so the knife edge reads
  const MID_T = 0.5;
  const MID: Array<readonly [number, number]> = DECK.map(([x, z], i) => [x + (EDGE[i][0] - x) * MID_T, z + (EDGE[i][1] - z) * MID_T] as const);
  const MID_Y = DECK_Y * (1 - MID_T);
  for (let i = 0; i < EDGE.length; i++) {
    const stern = i === 4;
    loopBand(asm, DECK, DECK_Y, MID, MID_Y, i, 0.6, 6, stern ? GUN : BLK);
    loopBand(asm, MID, MID_Y, EDGE, 0, i, 0.6, 6, stern ? GUN : DBG);
    loopBand(asm, EDGE, 0, BELLY, BELLY_Y, i, 0.6, -6, BLK);
  }
  facet(asm, DECK.map(([x, z]) => [x, DECK_Y, z] as const), 0.8, [0, 1, 0], BLK);
  facet(asm, BELLY.map(([x, z]) => [x, BELLY_Y, z] as const), 0.8, [0, -1, 0], BLK);
  boxR(asm, -6.5, 6.5, -1.6, 1.8, -6, 19, BLK); // interior spar ties the hull together
  boxR(asm, -2.5, 2.5, -1.4, 1.6, -18, -6, BLK);

  // Ember lines along the knife edges
  for (const sx of [-1, 1] as const) {
    strip(asm, [sx * 7.4, 0, -12.1], [sx * 10.9, 0, 2.6], 0.28, 0.28, [0, 1, 0], EMBER);
    if (hero) strip(asm, [sx * 11.0, 0, 3.6], [sx * 11.0, 0, 16.4], 0.28, 0.28, [0, 1, 0], EMBER);
  }

  // Deck armour: DARK_RED plates, DBG tiles and studded patches
  if (hero) {
    asm.addPlate(0, DECK_Y / P, -3.5, 6, 6, { color: 'DARK_BLUISH_GRAY', studStep: 1 });
    asm.addTile(0, DECK_Y / P, 3.5, 6, 4, { color: 'BLACK' });
    asm.addGrille(-3.6, DECK_Y / P, 9.5, 3, 4, { color: 'GUNMETAL' });
    asm.addGrille(3.6, DECK_Y / P, 9.5, 3, 4, { color: 'GUNMETAL' });
    asm.addTile(0, DECK_Y / P, 9.5, 2, 4, { color: 'DARK_RED' });
    for (const sx of [-1, 1] as const) {
      asm.addTile(sx * 5.6, DECK_Y / P, -1.0, 2, 6, { color: 'DARK_RED' });
      asm.addPlate(sx * 5.8, DECK_Y / P, 7.5, 2, 3, { color: 'DARK_BLUISH_GRAY' });
      asm.addPlate(sx * 2.6, DECK_Y / P, -9.0, 1, 3, { color: 'DARK_BLUISH_GRAY' });
      asm.addPlate(sx * 4.6, DECK_Y / P, 13.5, 1, 4, { color: 'DARK_BLUISH_GRAY' });
    }
  } else {
    boxR(asm, -3, 3, DECK_Y, DECK_Y + 0.4, -6.5, -0.5, DBG);
    for (const sx of [-1, 1] as const) boxR(asm, sx * 4.6, sx * 6.6, DECK_Y, DECK_Y + 0.4, -4, 2, DRED);
  }
  // Belly plates
  boxR(asm, -3.5, 3.5, BELLY_Y - 0.4, BELLY_Y, -8, 6, GUN);
  if (hero) {
    for (const sx of [-1, 1] as const) boxR(asm, sx * 4.2, sx * 6.4, BELLY_Y - 0.4, BELLY_Y, 0, 14, DBG);
  }

  // ===================== Cockpit (slit visor at the bow) =====================
  {
    const yb = DECK_Y - 0.4;
    const fl: V3 = [-1.9, yb, -18.5];
    const fr: V3 = [1.9, yb, -18.5];
    const rl: V3 = [-3.8, yb, -7.5];
    const rr: V3 = [3.8, yb, -7.5];
    const tfl: V3 = [-1.5, 5.3, -15.2];
    const tfr: V3 = [1.5, 5.3, -15.2];
    const trl: V3 = [-2.6, 5.8, -8.4];
    const trr: V3 = [2.6, 5.8, -8.4];
    facet(asm, [fl, fr, tfr, tfl], 0.5, [0, 0.6, -1], BLK);
    facet(asm, [tfl, tfr, trr, trl], 0.5, [0, 1, 0], BLK);
    facet(asm, [fr, rr, trr, tfr], 0.5, [1, 0.4, 0], GUN);
    facet(asm, [rl, fl, tfl, trl], 0.5, [-1, 0.4, 0], GUN);
    facet(asm, [rl, rr, trr, trl], 0.5, [0, 0.2, 1], BLK);
    boxR(asm, -1.8, 1.8, DECK_Y - 0.5, 5.0, -15.0, -8.5, BLK);
    // Heavy brow over the visor
    facet(asm, [[-1.9, 5.45, -15.6], [1.9, 5.45, -15.6], [2.8, 5.95, -12.4], [-2.8, 5.95, -12.4]], 0.5, [0, 1, -0.3], DRED);
    // Slit visor across the front face
    const s0 = lerp3(fl, tfl, 0.6);
    const s1 = lerp3(fr, tfr, 0.6);
    const s2 = lerp3(fr, tfr, 0.84);
    const s3 = lerp3(fl, tfl, 0.84);
    const lift = (p: V3): V3 => [p[0], p[1] + 0.05, p[2] - 0.08];
    facet(asm, [lift(s0), lift(s1), lift(s2), lift(s3)], 0.3, [0, 0.6, -1], EMBER);
    // DBG cheek plates so the cockpit outline reads
    for (const sx of [-1, 1] as const) {
      const c0 = lerp3(sx > 0 ? fr : fl, sx > 0 ? rr : rl, 0.15);
      const c1 = lerp3(sx > 0 ? fr : fl, sx > 0 ? rr : rl, 0.85);
      const d0 = lerp3(sx > 0 ? tfr : tfl, sx > 0 ? trr : trl, 0.15);
      const d1 = lerp3(sx > 0 ? tfr : tfl, sx > 0 ? trr : trl, 0.85);
      const off = (p: V3): V3 => [p[0] + sx * 0.08, p[1], p[2]];
      facet(asm, [off(lerp3(c0, d0, 0.15)), off(lerp3(c1, d1, 0.15)), off(lerp3(c1, d1, 0.5)), off(lerp3(c0, d0, 0.5))], 0.3, [sx, 0.4, 0], DBG);
    }
    if (hero) strip(asm, [0, 5.95, -8.6], [0, 5.55, -12.6], 0.5, 0.25, [0, 1, 0.07], GUN);
  }

  // ===================== Engine outriggers =====================
  for (const sx of [-1, 1] as const) {
    const px = sx * POD_X;
    rod(asm, [px, 0, POD_Z0], [px, 0, POD_Z1], POD_R, POD_R, { ...BLK, segments: 8 });
    rod(asm, [px, 0, POD_Z0], [px, 0, POD_Z0 - 5.5], POD_R, 0.35, { ...DBG, segments: 8 });
    rod(asm, [px, 0, POD_Z0 + 2.2], [px, 0, POD_Z0 + 1.2], POD_R + 0.12, POD_R + 0.12, { ...DRED, segments: 8 });
    rod(asm, [px, 0, POD_Z1 - 3.0], [px, 0, POD_Z1 - 4.4], POD_R + 0.12, POD_R + 0.12, { ...GUN, segments: 8 });
    // pylon / wing stub at the knife-edge plane
    facet(
      asm,
      [
        [sx * 10.6, 0.45, 3.5],
        [sx * 10.6, 0.45, 17.5],
        [sx * (POD_X - 1.2), 0.45, 19.5],
        [sx * (POD_X - 1.2), 0.45, 8.5],
      ],
      0.9,
      [0, 1, 0],
      DBG,
    );
    // pod spine: a dark red armour ridge and an ember line along the outer flank
    strip(asm, [px, POD_R - 0.1, POD_Z0 + 3], [px, POD_R - 0.1, POD_Z1 - 1], 1.4, 0.5, [0, 1, 0], DRED);
    strip(asm, [px + sx * (POD_R - 0.05), 0, POD_Z0 + 3.5], [px + sx * (POD_R - 0.05), 0, POD_Z1 - 5], 0.24, 0.3, [sx, 0, 0], EMBER);
    if (hero) {
      asm.addGrille(px, (POD_R + 0.3) / P, POD_Z1 - 6.5, 1, 3, { color: 'GUNMETAL' });
      asm.addPlate(px, (POD_R + 0.3) / P, POD_Z0 + 6.0, 1, 4, { color: 'DARK_BLUISH_GRAY' });
      asm.addPlate(px - sx * 1.6, -0.2 / P, POD_Z0 + 9.0, 1, 6, { color: 'DARK_BLUISH_GRAY', rot: [0, 0, sx * Math.PI * 0.5] });
      // small downward fin under each pod
      facet(
        asm,
        [
          [px, -POD_R + 0.3, POD_Z1 - 7],
          [px, -POD_R + 0.3, POD_Z1 - 1],
          [px, -POD_R - 2.2, POD_Z1 - 0.5],
        ],
        0.5,
        [sx, 0, 0],
        DRED,
      );
    }
    asm.addEngineNozzle(px, 0, POD_Z1 - 0.2, 2.0, 1.75, 3.6 / P, {
      outerColor: 'GUNMETAL',
      coreColor: 'TRANS_ORANGE',
      coreMaterialOverride: engineMat,
      coreMaterialKey: 'stinger_engine',
      coreEmissive: 2.6,
      ribs: 2,
      segments: segs,
    });
  }

  // ===================== Mine dispenser (tail base, rear-facing) =====================
  {
    // Housing that carries the tail base
    boxR(asm, -4.0, 4.0, DECK_Y - 0.4, 5.6, 13.4, 17.6, BLK);
    // faceted glacis in front of the tail base
    facet(asm, [[-4.6, DECK_Y - 0.2, 10.4], [4.6, DECK_Y - 0.2, 10.4], [4.0, 5.6, 13.4], [-4.0, 5.6, 13.4]], 0.6, [0, 1, -1], DBG);
    for (const sx of [-1, 1] as const) {
      facet(asm, [[sx * 4.6, DECK_Y - 0.2, 10.4], [sx * 4.0, 5.6, 13.4], [sx * 4.0, 5.6, 17.6], [sx * 5.0, DECK_Y - 0.2, 17.6]], 0.6, [sx, 0.5, 0], GUN);
    }
    if (hero) {
      asm.addGrille(0, 5.6 / P, 15.5, 3, 2, { color: 'GUNMETAL' });
      strip(asm, [-4.25, 4.1, 13.6], [-4.25, 4.1, 17.4], 0.2, 0.3, [0, 1, 0], HAZ);
      strip(asm, [4.25, 4.1, 13.6], [4.25, 4.1, 17.4], 0.2, 0.3, [0, 1, 0], HAZ);
    }
    // Open magazine frame behind it with a stack of Rift Mines
    const fx = 2.9;
    for (const sx of [-1, 1] as const) {
      for (const z of [MINE_Z - 2.2, MINE_Z + 2.2]) {
        boxR(asm, sx * fx - 0.35, sx * fx + 0.35, DECK_Y - 0.4, 8.0, z - 0.35, z + 0.35, GUN);
      }
      boxR(asm, sx * fx - 0.4, sx * fx + 0.4, 7.6, 8.3, MINE_Z - 2.6, MINE_Z + 2.6, GUN);
      if (hero) {
        for (let k = 0; k < 4; k++) {
          const y0 = DECK_Y + 0.6 + k * 1.3;
          boxR(asm, sx * (fx + 0.36), sx * (fx + 0.5), y0, y0 + 0.6, MINE_Z - 1.85, MINE_Z + 1.85, k % 2 === 0 ? HAZ : BLK);
        }
      }
    }
    boxR(asm, -3.3, 3.3, 7.6, 8.3, MINE_Z - 2.6, MINE_Z - 1.8, GUN);
    boxR(asm, -3.3, 3.3, 7.6, 8.3, MINE_Z + 1.8, MINE_Z + 2.6, GUN);
    for (let k = 0; k < 4; k++) {
      const y0 = DECK_Y + 0.15 + k * 1.3;
      asm.addCylinder(0, y0 / P, MINE_Z, 1.75, 1.75, 0.85 / P, { color: 'DARK_RED', studs: false, segments: hero ? 12 : 8 });
      asm.addCylinder(0, (y0 + 0.85) / P, MINE_Z, 1.2, 1.2, 0.3 / P, { color: 'BLACK', studs: false, segments: hero ? 12 : 8 });
      if (hero) asm.addCylinder(0, (y0 + 0.3) / P, MINE_Z, 1.82, 1.82, 0.25 / P, { ...EMBER, segments: 12 });
    }
    // Rear chute with hazard striping
    boxR(asm, -3.6, 3.6, -1.9, 2.0, 21.5, 23.6, BLK);
    boxR(asm, -2.4, 2.4, -1.1, 1.3, 23.5, 23.75, GUN);
    if (hero) {
      for (let k = 0; k < 8; k++) {
        const x0 = -3.6 + k * 0.9;
        boxR(asm, x0 + 0.03, x0 + 0.87, 1.4, 2.0, 23.5, 23.85, k % 2 === 0 ? HAZ : BLK);
        boxR(asm, x0 + 0.03, x0 + 0.87, -1.9, -1.3, 23.5, 23.85, k % 2 === 0 ? BLK : HAZ);
      }
    } else {
      boxR(asm, -3.6, 3.6, 1.4, 2.0, 23.5, 23.8, HAZ);
      boxR(asm, -3.6, 3.6, -1.9, -1.3, 23.5, 23.8, HAZ);
    }
    asm.addCylinder(0, -0.6 / P, 23.4, 0.9, 0.9, 0.3 / P, { ...EMBER, rot: [Math.PI * 0.5, 0, 0], segments: hero ? 12 : 8 });
  }

  // ===================== Scorpion tail =====================
  const BASE: V3 = [0, SPINE[0][0], SPINE[0][1]];
  const TIP: V3 = [0, SPINE[SPINE.length - 1][0], SPINE[SPINE.length - 1][1]];
  const HEAD_DIR = new THREE.Vector3(0, -0.12, -1).normalize();

  /** Tail segments in assembler space (offset subtracted). */
  const tailParts = (a: BrickAssembler, o: V3): void => {
    const sp = (y: number, z: number): V3 => [-o[0], y - o[1], z - o[2]];
    for (let i = 0; i < SPINE.length - 1; i++) {
      const [y0, z0] = SPINE[i];
      const [y1, z1] = SPINE[i + 1];
      const dz = z1 - z0;
      const dy = y1 - y0;
      const len = Math.hypot(dz, dy);
      const uz = dz / len;
      const uy = dy / len;
      const nz = uy; // outward normal (away from the arch centre)
      const ny = -uz;
      const w = SEG_W[i];
      const h = SEG_H[i];
      const g = 0.32; // gap for the joint
      const a0 = sp(y0 + uy * g, z0 + uz * g);
      const a1 = sp(y1 - uy * g, z1 - uz * g);
      const up: V3 = [0, ny, nz];
      // armoured segment body
      strip(a, a0, a1, w, h, up, BLK);
      // DARK_RED dorsal armour plate
      const lift = h * 0.5 + 0.18;
      const b0: V3 = [a0[0], a0[1] + ny * lift, a0[2] + nz * lift];
      const b1: V3 = [a1[0], a1[1] + ny * lift, a1[2] + nz * lift];
      strip(a, lerp3(b0, b1, -0.05), lerp3(b1, b0, -0.02), w + 0.5, 0.5, up, DRED);
      // dorsal spike: a faceted fin raked back along the segment
      const sBase0 = lerp3(b0, b1, 0.12);
      const sBase1 = lerp3(b0, b1, 0.78);
      const spikeLen = 1.1 + h * 0.28;
      const sTip: V3 = [
        sBase0[0],
        sBase0[1] + ny * spikeLen - uy * 0.9,
        sBase0[2] + nz * spikeLen - uz * 0.9,
      ];
      const sb0: V3 = [sBase0[0], sBase0[1] + ny * 0.2, sBase0[2] + nz * 0.2];
      const sb1: V3 = [sBase1[0], sBase1[1] + ny * 0.2, sBase1[2] + nz * 0.2];
      facet(a, [[0.3, sb0[1], sb0[2]], [0.3, sb1[1], sb1[2]], [0.3, sTip[1], sTip[2]]], 0.6, [1, 0, 0], i % 2 === 0 ? DBG : DRED);
      // DBG flank plates so each segment reads against space
      for (const sx of [-1, 1] as const) {
        const c0: V3 = [sx * (w * 0.5 + 0.1), a0[1], a0[2]];
        const c1: V3 = [sx * (w * 0.5 + 0.1), a1[1], a1[2]];
        strip(a, lerp3(c0, c1, 0.1), lerp3(c1, c0, 0.1), 0.3, h * 0.55, up, DBG);
      }
      // joint knuckle at the segment start
      const jw = w + 0.3;
      const jr = h * 0.36;
      const j0 = sp(y0, z0);
      rod(a, [-jw * 0.5, j0[1], j0[2]], [jw * 0.5, j0[1], j0[2]], jr, jr, { ...GUN, segments: hero ? 10 : 6 });
      if (hero && i % 2 === 1) {
        rod(a, [-jw * 0.5 - 0.05, j0[1], j0[2]], [-jw * 0.5 + 0.35, j0[1], j0[2]], jr + 0.12, jr + 0.12, { ...HAZ, segments: 10 });
        rod(a, [jw * 0.5 - 0.35, j0[1], j0[2]], [jw * 0.5 + 0.05, j0[1], j0[2]], jr + 0.12, jr + 0.12, { ...HAZ, segments: 10 });
      }
      if (hero && i >= 2) {
        // ember vent on the underside of each segment
        const v0: V3 = [0, a0[1] - ny * (h * 0.5 + 0.02), a0[2] - nz * (h * 0.5 + 0.02)];
        const v1: V3 = [0, a1[1] - ny * (h * 0.5 + 0.02), a1[2] - nz * (h * 0.5 + 0.02)];
        strip(a, lerp3(v0, v1, 0.25), lerp3(v1, v0, 0.25), w * 0.45, 0.2, up, EMBER);
      }
    }
  };

  /** Heavy twin-barrel cannon head (assembler space with offset o; built pointing along HEAD_DIR). */
  const headParts = (a: BrickAssembler, o: V3): void => {
    const hp = (along: number, x = 0, yOff = 0): V3 => [
      x - o[0],
      TIP[1] + HEAD_DIR.y * along + yOff - o[1],
      TIP[2] + HEAD_DIR.z * along - o[2],
    ];
    const r = 2.2;
    rod(a, hp(-0.8), hp(1.2), 1.4, r, { ...GUN, segments: 8 });
    rod(a, hp(1.2), hp(7.0), r, r, { ...BLK, segments: 8 });
    rod(a, hp(7.0), hp(8.8), r, 1.3, { ...GUN, segments: 8 });
    rod(a, hp(2.4), hp(3.7), r + 0.14, r + 0.14, { ...DRED, segments: 8 });
    rod(a, hp(5.0), hp(5.7), r + 0.14, r + 0.14, { ...HAZ, segments: 8 });
    // armour cowl over the top of the head, with a raked crest blade
    strip(a, hp(0.6, 0, r - 0.1), hp(7.6, 0, r - 0.3), 2.8, 0.7, [0, 1, -0.1], DRED);
    {
      const c0 = hp(1.2, 0.3, r + 0.5);
      const c1 = hp(6.0, 0.3, r + 0.45);
      const ct = hp(0.0, 0.3, r + 2.0);
      facet(a, [c0, c1, ct], 0.6, [1, 0, 0], DBG);
    }
    // side armour cheeks (faceted)
    for (const sx of [-1, 1] as const) {
      facet(
        a,
        [hp(1.6, sx * (r + 0.2), 0.9), hp(6.8, sx * (r + 0.2), 0.7), hp(6.8, sx * (r + 0.2), -0.9), hp(1.6, sx * (r + 0.2), -1.2)],
        0.5,
        [sx, 0, 0],
        GUN,
      );
    }
    // underslung barb (the scorpion's sting)
    facet(a, [hp(4.0, 0.35, -r + 0.2), hp(7.6, 0.35, -r + 0.4), hp(8.6, 0.35, -r - 1.5)], 0.7, [1, 0, 0], DRED);
    // twin barrels side by side
    for (const bx of [-0.75, 0.75]) {
      rod(a, hp(8.4, bx), hp(15.6, bx), 0.45, 0.45, { ...GUN, segments: hero ? 10 : 6 });
      rod(a, hp(14.2, bx), hp(15.9, bx), 0.62, 0.62, { ...DBG, segments: hero ? 10 : 6 });
      if (hero) {
        rod(a, hp(10.6, bx), hp(11.2, bx), 0.6, 0.6, { ...BLK, segments: 10 });
        rod(a, hp(12.2, bx), hp(12.6, bx), 0.58, 0.58, { ...HAZ, segments: 10 });
      }
    }
    // charging coils glowing on the flanks
    for (const sx of [-1, 1] as const) {
      const c0 = hp(2.2, sx * (r + 0.45), 0);
      const c1 = hp(6.4, sx * (r + 0.45), 0);
      strip(a, c0, c1, 0.3, 0.45, [0, 1, 0], EMBER);
    }
  };

  const pivots: { tail?: THREE.Group; head?: THREE.Group } = {};
  const subBoxes: THREE.Box3[] = [];
  const subGroups: THREE.Group[] = [];
  if (hero) {
    const tAsm = new BrickAssembler({ studScale: S, detail, seed: 7350 });
    tailParts(tAsm, BASE);
    const tb = tAsm.build('StingerTail');
    const tailPivot = new THREE.Group();
    tailPivot.name = 'StingerTailPivot';
    tailPivot.position.set(BASE[0] * S, BASE[1] * S, BASE[2] * S);
    tailPivot.add(tb.group);

    const hAsm = new BrickAssembler({ studScale: S, detail, seed: 7360 });
    headParts(hAsm, TIP);
    const hb = hAsm.build('StingerHead');
    const headPivot = new THREE.Group();
    headPivot.name = 'StingerHeadPivot';
    headPivot.position.set((TIP[0] - BASE[0]) * S, (TIP[1] - BASE[1]) * S, (TIP[2] - BASE[2]) * S);
    headPivot.add(hb.group);
    tailPivot.add(headPivot);

    tailPivot.updateMatrix();
    headPivot.updateMatrix();
    subBoxes.push(...tAsm.getPartBoxes(tailPivot.matrix));
    subBoxes.push(...hAsm.getPartBoxes(tailPivot.matrix.clone().multiply(headPivot.matrix)));
    pivots.tail = tailPivot;
    pivots.head = headPivot;
    subGroups.push(tb.group, hb.group);
  } else {
    tailParts(asm, [0, 0, 0]);
    headParts(asm, [0, 0, 0]);
  }

  const built = asm.build('BrickStinger');
  if (pivots.tail) built.group.add(pivots.tail);
  // The tall tail lifts the visual centre well above the hull; drop the model so the root origin
  // sits at the centre of its bounds (the game rotates ships about the root).
  const dy = -CENTRE_DROP * S;
  built.group.position.y = dy;
  const root = new THREE.Group();
  root.name = 'BrickStingerRoot';
  root.add(built.group);

  const report = checkBoxesConnectivity([...asm.getPartBoxes(), ...subBoxes], 0.28 * S);
  if (!report.connected) {
    console.warn(
      `[Stinger:${detail}] ${report.detachedCount} detached parts in ${report.componentCount} components`,
      report.detachedBoxes
        .slice(0, 6)
        .map((b) => {
          const c = b.getCenter(new THREE.Vector3()).divideScalar(S);
          return `(${c.x.toFixed(1)},${c.y.toFixed(1)},${c.z.toFixed(1)})`;
        })
        .join(' '),
    );
  }

  const muzzleAlong = 16.0;
  const muzzleAt = (bx: number): THREE.Vector3 =>
    new THREE.Vector3(bx * S, (TIP[1] + HEAD_DIR.y * muzzleAlong) * S + dy, (TIP[2] + HEAD_DIR.z * muzzleAlong) * S);
  const headRest = pivots.head ? pivots.head.position.clone() : new THREE.Vector3();
  let recoil = 0;
  const emberBase = 1.8;
  return {
    id: 'stinger',
    root,
    muzzles: [muzzleAt(-0.7), muzzleAt(0.7)],
    torpedoMuzzles: [new THREE.Vector3(0, -0.6 * S + dy, 24.0 * S)],
    engineMeshes: built.engineMeshes,
    cockpitOffset: new THREE.Vector3(0, 4.0 * S + dy, -12.0 * S),
    boundingRadius: boundingRadiusOf(root),
    // Area-weighted hull colours for shatter debris (the assembler's ranking counts parts, not area)
    brickColors: (['BLACK', 'DARK_BLUISH_GRAY', 'DARK_RED', 'GUNMETAL', 'DARK_ORANGE'] as BrickColorName[]).map(getBrickHex),
    updateAnimation: (dt, time, state) => {
      modulateEngines(built.engineMeshes, 2.6, time, state);
      (emberMat as THREE.MeshStandardMaterial).emissiveIntensity = emberBase * (0.8 + 0.2 * Math.sin(time * 1.9));
      // Recoil kicks in instantly and settles back smoothly
      const kick = THREE.MathUtils.clamp(state?.fireRecoil ?? 0, 0, 1);
      recoil = Math.max(kick, recoil - Math.min(1, dt * 5) * recoil);
      if (pivots.tail) {
        const bank = THREE.MathUtils.clamp(state?.bankAngle ?? 0, -1.2, 1.2);
        pivots.tail.rotation.y = Math.sin(time * 0.85) * 0.045 - bank * 0.05;
        pivots.tail.rotation.z = Math.sin(time * 0.85 + 0.7) * 0.025 + bank * 0.03;
        pivots.tail.rotation.x = recoil * 0.035;
      }
      if (pivots.head) {
        pivots.head.position.copy(headRest).addScaledVector(HEAD_DIR, -recoil * 0.9 * S);
      }
    },
    dispose: () => {
      built.group.traverse((o) => {
        if (o instanceof THREE.Mesh) o.geometry.dispose();
      });
      for (const g of subGroups) g.clear();
      for (const m of uniqueMats) m.dispose();
    },
  };
}
