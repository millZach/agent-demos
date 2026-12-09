/**
 * Breaker: the Obsidian Armada fleet bomber.
 *
 * A space tortoise: a broad, humped shell of large faceted slopes, wider than it is long, ringed
 * by an overhanging armoured skirt. A low ember slit cockpit hides under a heavy brow, twin chin
 * cannons sit beneath it, four engines glow in a row under the rear skirt, and a ventral rack
 * carries striped bomb canisters. Short downward-canted fins double as landing skids.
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

/** Shell planform octagon (x, z): wider than it is long. Clockwise from the front-left. */
const PLAN: ReadonlyArray<readonly [number, number]> = [
  [-12, -22],
  [12, -22],
  [25, -9],
  [25, 8],
  [14, 21],
  [-14, 21],
  [-25, 8],
  [-25, -9],
];

interface Ring {
  k: number;
  /** Apply the skirt droop (front lower, rear raised) to this ring. */
  droop?: boolean;
  /** Optional separate X / Z scale (an elongated ring makes the carapace ridge). */
  kx?: number;
  kz?: number;
  y: number;
  dz: number;
}
/** Skirt edge height offset per plan vertex: a heavy drooping brow at the front, flared rear. */
const DROOP: ReadonlyArray<number> = [-0.9, -0.9, -0.3, 0.4, 1.0, 1.0, 0.4, -0.3];
const RIM_LO: Ring = { k: 1.0, y: -1.4, dz: 0, droop: true };
const RIM_HI: Ring = { k: 1.0, y: 0.2, dz: 0, droop: true };
const SKIRT_IN: Ring = { k: 0.9, y: 1.8, dz: 0 };
const SHELL_MID: Ring = { k: 0.66, y: 6.6, dz: 2.0 };
const SHELL_TOP: Ring = { k: 0.36, kx: 0.3, kz: 0.52, y: 10.0, dz: 4.2 };
const BELLY_TOP: Ring = { k: 0.76, y: -1.4, dz: 0 };
const BELLY_BOT: Ring = { k: 0.6, y: -4.4, dz: 0 };

const rp = (r: Ring, i: number): V3 => {
  const [x, z] = PLAN[i % 8];
  return [x * (r.kx ?? r.k), r.y + (r.droop ? DROOP[i % 8] : 0), z * (r.kz ?? r.k) + r.dz];
};

const HEAD_TIP_Z = -26.2;
const ENGINE_X = [-10.2, -3.4, 3.4, 10.2];
const ENGINE_Y = -2.8;
const ENGINE_Z = 17.2;

const CAN_X = 2.3;
const CAN_Y = -6.25;
const CAN_R = 1.15;
const CAN_Z: ReadonlyArray<number> = [-4.6, 5.4];
const CAN_HALF = 4.0;

// ---------------------------------------------------------------------------
// Builder
// ---------------------------------------------------------------------------

export function buildBreaker(detail: DetailLevel): ShipModelHandle {
  const hero = detail === 'hero';
  const asm = new BrickAssembler({ studScale: S, detail, seed: 7201 });

  const engineMat = getBrickMaterial('TRANS_ORANGE', { emissive: 2.7, unique: true });
  const emberMat = getBrickMaterial('TRANS_ORANGE', { emissive: 1.7, unique: true });
  const uniqueMats = [engineMat, emberMat];

  const BLK: BrickPlacementOpts = { color: 'BLACK', studs: false };
  const GUN: BrickPlacementOpts = { color: 'GUNMETAL', studs: false };
  const DRED: BrickPlacementOpts = { color: 'DARK_RED', studs: false };
  const DBG: BrickPlacementOpts = { color: 'DARK_BLUISH_GRAY', studs: false };
  const HAZ: BrickPlacementOpts = { color: 'DARK_ORANGE', studs: false };
  const EMBER: BrickPlacementOpts = { color: 'TRANS_ORANGE', materialOverride: emberMat, materialKey: 'breaker_ember', studs: false };
  const segs = hero ? 14 : 8;

  /** Facet band between two rings for edge i (i -> i+1). */
  const band = (lo: Ring, hi: Ring, i: number, thick: number, opts: BrickPlacementOpts, outY = 0.6): void => {
    const a = rp(lo, i);
    const b = rp(lo, i + 1);
    const c = rp(hi, i + 1);
    const d = rp(hi, i);
    const mx = (a[0] + b[0]) * 0.5;
    const mz = (a[2] + b[2]) * 0.5;
    const out: V3 = [mx, outY * 30, mz];
    const A = vec(a);
    const nrm = new THREE.Vector3().subVectors(vec(b), A).cross(new THREE.Vector3().subVectors(vec(c), A)).normalize();
    if (Math.abs(nrm.dot(new THREE.Vector3().subVectors(vec(d), A))) > 0.04) {
      facet(asm, [a, b, c], thick, out, opts);
      facet(asm, [a, c, d], thick, out, opts);
    } else {
      facet(asm, [a, b, c, d], thick, out, opts);
    }
  };
  /** Inset sub-panel of a band, offset outward (armour scute). */
  const scute = (lo: Ring, hi: Ring, i: number, inset: number, lift: number, opts: BrickPlacementOpts): void => {
    const a = vec(rp(lo, i));
    const b = vec(rp(lo, i + 1));
    const c = vec(rp(hi, i + 1));
    const d = vec(rp(hi, i));
    const n = new THREE.Vector3().subVectors(b, a).cross(new THREE.Vector3().subVectors(d, a)).normalize();
    const mid = a.clone().add(b).multiplyScalar(0.5);
    if (n.dot(new THREE.Vector3(mid.x, 15, mid.z)) < 0) n.negate();
    // inset along both directions in the plane
    const lenAB = a.distanceTo(b);
    const lenDC = d.distanceTo(c);
    const tA = inset / lenAB;
    const tD = inset / lenDC;
    const lerpV = (p: THREE.Vector3, q: THREE.Vector3, t: number): THREE.Vector3 => p.clone().lerp(q, t);
    const v = 0.16; // fraction inset across the band height
    const a2 = lerpV(lerpV(a, b, tA), lerpV(d, c, tD), v);
    const b2 = lerpV(lerpV(b, a, tA), lerpV(c, d, tD), v);
    const c2 = lerpV(lerpV(b, a, tA), lerpV(c, d, tD), 1 - v);
    const d2 = lerpV(lerpV(a, b, tA), lerpV(d, c, tD), 1 - v);
    const pts: V3[] = [a2, b2, c2, d2].map((p) => [p.x + n.x * lift, p.y + n.y * lift, p.z + n.z * lift] as const);
    facet(asm, pts, 0.4, [n.x, n.y, n.z], opts);
  };

  /** Local frame on facet band (lo -> hi, edge i) at u along the edge and v up the slope. */
  const onFacet = (lo: Ring, hi: Ring, i: number, u: number, v: number): { x: number; y: number; z: number; rot: Rot } => {
    const a = vec(rp(lo, i));
    const b = vec(rp(lo, i + 1));
    const c = vec(rp(hi, i + 1));
    const d = vec(rp(hi, i));
    const p0 = a.clone().lerp(b, u);
    const p1 = d.clone().lerp(c, u);
    const pos = p0.clone().lerp(p1, v);
    const X = new THREE.Vector3().subVectors(b, a).normalize();
    const upS = new THREE.Vector3().subVectors(p1, p0).normalize();
    const N = new THREE.Vector3().crossVectors(upS, X).normalize();
    if (N.dot(new THREE.Vector3(pos.x, 20, pos.z)) < 0) N.negate();
    const Xo = X.clone().addScaledVector(N, -X.dot(N)).normalize();
    const Z = new THREE.Vector3().crossVectors(Xo, N);
    return { x: pos.x, y: pos.y, z: pos.z, rot: eulerFromBasis(Xo, N, Z) };
  };

  // ===================== Shell =====================
  // Facet index: 0 front, 1 front-right, 2 right, 3 rear-right, 4 rear, 5 rear-left, 6 left, 7 front-left
  for (let i = 0; i < 8; i++) {
    const diag = i % 2 === 1;
    // Armoured skirt rim (light so the outline reads against space)
    band(RIM_LO, RIM_HI, i, 0.8, DBG, 0.0);
    // Skirt top, lower shell, upper shell
    band(RIM_HI, SKIRT_IN, i, 0.6, BLK);
    band(SKIRT_IN, SHELL_MID, i, 0.6, diag ? DBG : BLK);
    band(SHELL_MID, SHELL_TOP, i, 0.6, diag ? BLK : DBG);
    // Skirt underside (flat) and belly flanks
    band(BELLY_TOP, RIM_LO, i, 0.6, BLK, -1);
    band(BELLY_BOT, BELLY_TOP, i, 0.6, BLK, -0.6);
    // Armour scutes: DARK_RED on the big lower facets and the upper diagonals
    if (!diag) scute(SKIRT_IN, SHELL_MID, i, i === 2 || i === 6 ? 2.2 : 1.6, 0.05, DRED);
    if (diag) scute(SHELL_MID, SHELL_TOP, i, 1.0, 0.3, DRED);
    else if (hero) scute(SHELL_MID, SHELL_TOP, i, 1.4, 0.12, BLK);
  }
  // Brick texture on the slopes: studded marginal plates on the skirt, vents and tiles on the shell
  if (hero) {
    for (let i = 0; i < 8; i++) {
      const diag = i % 2 === 1;
      const n = i === 0 || i === 4 ? 4 : diag ? 3 : 3;
      for (let k = 0; k < n; k++) {
        const u = (k + 0.5) / n;
        const f = onFacet(RIM_HI, SKIRT_IN, i, u, 0.5);
        asm.addPlate(f.x, f.y / P, f.z, 4, 1, { color: k % 2 === 0 ? 'DARK_BLUISH_GRAY' : 'BLACK', rot: f.rot });
      }
      if (diag) {
        const sp = onFacet(SKIRT_IN, SHELL_MID, i, 0.5, 0.16);
        asm.addPlate(sp.x, sp.y / P, sp.z, 6, 1, { color: 'DARK_BLUISH_GRAY', rot: sp.rot });
        const g = onFacet(SKIRT_IN, SHELL_MID, i, 0.5, 0.45);
        asm.addGrille(g.x, g.y / P, g.z, 4, 2, { color: 'GUNMETAL', rot: g.rot });
        const t = onFacet(SKIRT_IN, SHELL_MID, i, 0.5, 0.82);
        asm.addTile(t.x, t.y / P, t.z, 3, 1, { color: 'DARK_RED', rot: t.rot });
      }
    }
    // Rear heat vents on the upper shell
    for (const u of [0.3, 0.7]) {
      const g = onFacet(SHELL_MID, SHELL_TOP, 4, u, 0.45);
      asm.addGrille(g.x, g.y / P, g.z, 3, 2, { color: 'GUNMETAL', rot: g.rot });
    }
  } else {
    for (const i of [0, 4]) {
      const f = onFacet(RIM_HI, SKIRT_IN, i, 0.5, 0.5);
      asm.addTile(f.x, f.y / P, f.z, 12, 1, { color: 'DARK_BLUISH_GRAY', rot: f.rot });
    }
  }
  // Top plateau and belly plate
  {
    const top: V3[] = [];
    const bot: V3[] = [];
    for (let i = 0; i < 8; i++) {
      top.push(rp(SHELL_TOP, i));
      bot.push(rp(BELLY_BOT, i));
    }
    facet(asm, top, 0.8, [0, 1, 0], DBG);
    facet(asm, bot, 0.8, [0, -1, 0], BLK);
    // Vertebral keel: a row of raised faceted bosses along the carapace ridge
    const boss = (cz: number, rx: number, rz: number, h: number, topC: BrickPlacementOpts, sideC: BrickPlacementOpts): void => {
      const y0 = SHELL_TOP.y;
      const y1 = y0 + h;
      const base: V3[] = [];
      const top2: V3[] = [];
      for (let j = 0; j < 6; j++) {
        const ang = (j / 6) * Math.PI * 2 + Math.PI / 6;
        const cx = Math.cos(ang);
        const sz = Math.sin(ang);
        base.push([cx * rx, y0 - 0.2, cz + sz * rz]);
        top2.push([cx * rx * 0.55, y1, cz + sz * rz * 0.62]);
      }
      for (let j = 0; j < 6; j++) {
        const jn = (j + 1) % 6;
        const mx = (base[j][0] + base[jn][0]) * 0.5;
        const mz = (base[j][2] + base[jn][2]) * 0.5 - cz;
        facet(asm, [base[j], base[jn], top2[jn], top2[j]], 0.5, [mx, 2, mz], sideC);
      }
      facet(asm, top2, 0.6, [0, 1, 0], topC);
    };
    const keelZ = SHELL_TOP.dz;
    boss(keelZ - 7.5, 4.2, 3.4, 1.0, DBG, BLK);
    boss(keelZ + 0.5, 5.2, 4.4, 1.5, DRED, BLK);
    boss(keelZ + 8.2, 4.2, 3.2, 1.0, DBG, BLK);
    // Interior bracing so the hollow shell is tied together
    boxR(asm, -14, 14, -1.4, 1.8, -12, 14, BLK);
    boxR(asm, -6, 6, 1.8, 9.6, -2, 11, BLK);
  }

  // Ember seams along the upper-shell ridges (lava cracks between scutes)
  for (const i of hero ? [1, 2, 3, 5, 6, 7] : [1, 3, 5, 7]) {
    const a = rp(SHELL_MID, i);
    const b = rp(SHELL_TOP, i);
    const mid: V3 = [a[0], 25, a[2]];
    strip(asm, lerp3(a, b, 0.08), lerp3(b, a, 0.12), 0.32, 0.32, mid, EMBER);
  }

  // Studded deck and sensor mast on the carapace ridge
  if (hero) {
    for (const sx of [-1, 1] as const) {
      asm.addPlate(sx * 5.6, SHELL_TOP.y / P, SHELL_TOP.dz + 4.6, 2, 4, { color: 'DARK_BLUISH_GRAY' });
      asm.addPlate(sx * 5.6, SHELL_TOP.y / P, SHELL_TOP.dz - 4.0, 2, 3, { color: 'DARK_BLUISH_GRAY' });
    }
    const my = SHELL_TOP.y + 1.5;
    boxR(asm, -0.8, 0.8, my - 0.2, my + 0.6, SHELL_TOP.dz - 0.6, SHELL_TOP.dz + 1.4, GUN);
    rod(asm, [-0.45, my + 0.5, SHELL_TOP.dz + 0.9], [-0.45, my + 1.0, SHELL_TOP.dz + 1.5], 0.12, 0.12, { ...GUN, segments: 6 });
    rod(asm, [0.45, my + 0.5, SHELL_TOP.dz + 0.9], [0.45, my + 0.8, SHELL_TOP.dz + 1.3], 0.12, 0.12, { ...GUN, segments: 6 });
  }

  // ===================== Cockpit head =====================
  // An armoured head pokes out from under the drooping front skirt: heavy hood (brow), ember slit,
  // faceted chin. HY drops the whole head below the brow line.
  const HY = -1.0;
  {
    const zT = HEAD_TIP_Z;
    const y = (v: number): number => v + HY;
    boxR(asm, -4.2, 4.2, y(-4.4), y(-1.4), zT + 3.2, -13, BLK);
    boxR(asm, -4.0, 4.0, y(-1.4), -1.3, -18.5, -13, BLK);
    // hood top and brow lip
    facet(asm, [[-4.8, y(-0.9), -17], [4.8, y(-0.9), -17], [4.3, y(-1.5), zT], [-4.3, y(-1.5), zT]], 0.8, [0, 1, -0.2], DRED);
    facet(asm, [[-4.3, y(-1.5), zT], [4.3, y(-1.5), zT], [4.0, y(-2.75), zT + 0.45], [-4.0, y(-2.75), zT + 0.45]], 0.7, [0, 0, -1], DBG);
    for (const sx of [-1, 1] as const) {
      facet(asm, [[sx * 4.8, y(-0.9), -17], [sx * 4.3, y(-1.5), zT], [sx * 4.0, y(-2.75), zT + 0.45], [sx * 4.4, y(-2.9), -17]], 0.6, [sx, 0, -0.2], GUN);
    }
    // recessed visor band with the ember slit
    boxR(asm, -3.8, 3.8, y(-3.55), y(-2.7), zT + 0.8, zT + 3.4, BLK);
    facet(asm, [[-3.3, y(-2.92), zT + 0.62], [3.3, y(-2.92), zT + 0.62], [3.3, y(-3.32), zT + 0.62], [-3.3, y(-3.32), zT + 0.62]], 0.3, [0, 0, -1], EMBER);
    // chin
    facet(asm, [[-4.0, y(-3.5), zT + 0.6], [4.0, y(-3.5), zT + 0.6], [4.2, y(-4.6), zT + 3.4], [-4.2, y(-4.6), zT + 3.4]], 0.6, [0, -0.6, -1], GUN);
    for (const sx of [-1, 1] as const) {
      facet(asm, [[sx * 4.0, y(-2.75), zT + 0.45], [sx * 4.0, y(-3.5), zT + 0.6], [sx * 4.2, y(-4.6), zT + 3.4], [sx * 4.4, y(-2.9), zT + 3.4]], 0.5, [sx, 0, -0.3], BLK);
    }
    if (hero) {
      // hood ridge and brow rivets
      strip(asm, [0, y(-0.85), -17.2], [0, y(-1.45), zT + 0.2], 0.7, 0.3, [0, 1, -0.1], GUN);
      for (const sx of [-1, 1] as const) {
        asm.addSingleStud(sx * 2.6, y(-1.25) / P, zT + 1.6, { color: 'GUNMETAL', rot: [-0.1, 0, 0] });
      }
    }
  }

  // Twin chin cannons flanking the head
  const GUN_Y = -3.0 + HY;
  for (const sx of [-1, 1] as const) {
    const cx = sx * 6.0;
    boxR(asm, cx - 0.9, cx + 0.9, GUN_Y - 1.6, -1.4, -20.5, -10, GUN);
    asm.addTaperedWedge(cx, (GUN_Y - 1.6) / P, -21.6, 1.8, 1.1, 3.2 / P, 1.4 / P, 2.2, { color: 'DARK_BLUISH_GRAY', yFrontOffsetPlates: 1.0 / P });
    boxR(asm, sx * 4.2, sx * 5.2, GUN_Y - 1.2, -1.6, -19.5, -14, BLK);
    rod(asm, [cx, GUN_Y, -22], [cx, GUN_Y, -28.6], 0.36, 0.36, { ...GUN, segments: hero ? 10 : 6 });
    rod(asm, [cx, GUN_Y, -29.0], [cx, GUN_Y, -27.5], 0.52, 0.52, { ...DBG, segments: hero ? 10 : 6 });
    if (hero) {
      rod(asm, [cx, GUN_Y, -25.0], [cx, GUN_Y, -24.4], 0.5, 0.5, { ...HAZ, segments: 10 });
      boxR(asm, cx - 0.95, cx + 0.95, GUN_Y - 0.4, GUN_Y + 0.4, -19.5, -11, DBG);
    }
  }

  // ===================== Engines (recessed under the rear skirt) =====================
  boxR(asm, -13.6, 13.6, -4.4, -1.4, 11.5, ENGINE_Z + 0.2, BLK);
  boxR(asm, -13.8, 13.8, -1.9, -1.3, 12, ENGINE_Z + 0.6, GUN);
  boxR(asm, -13.8, 13.8, -4.5, -3.9, 12, ENGINE_Z + 0.6, GUN);
  for (const ex of ENGINE_X) {
    asm.addEngineNozzle(ex, ENGINE_Y / P, ENGINE_Z, 1.5, 1.32, 3.0 / P, {
      outerColor: 'GUNMETAL',
      coreColor: 'TRANS_ORANGE',
      coreMaterialOverride: engineMat,
      coreMaterialKey: 'breaker_engine',
      coreEmissive: 2.7,
      ribs: 2,
      segments: segs,
    });
  }
  for (const dx of [-13.6, -6.8, 0, 6.8, 13.6]) {
    boxR(asm, dx - 0.35, dx + 0.35, -4.2, -1.5, ENGINE_Z, ENGINE_Z + 2.2, DBG);
  }

  // ===================== Skid fins =====================
  for (const sx of [-1, 1] as const) {
    const root0: V3 = [sx * 16.5, -2.6, -4.5];
    const root1: V3 = [sx * 16.5, -2.6, 5.5];
    const tip1: V3 = [sx * 26.4, -8.6, 4.2];
    const tip0: V3 = [sx * 26.4, -8.6, -0.4];
    facet(asm, [root0, root1, tip1, tip0], 0.8, [sx * 0.5, 1, 0], DRED);
    strip(asm, lerp3(root0, tip0, 0.05), tip0, 0.9, 0.7, [0, 0, -1], DBG);
    strip(asm, [tip0[0], tip0[1], tip0[2] - 0.2], [tip1[0], tip1[1], tip1[2] + 0.2], 0.9, 0.7, [sx, -0.6, 0], DBG);
    boxR(asm, sx * 14.5, sx * 17.2, -3.4, -1.4, -5.0, 6.0, GUN);
    if (hero) {
      strip(asm, lerp3(root0, root1, 0.5), lerp3(tip0, tip1, 0.5), 0.95, 0.25, [0, 0, 1], HAZ);
    }
  }

  // ===================== Ventral bomb rack =====================
  const rackY0 = -5.3;
  const rackY1 = BELLY_BOT.y;
  for (const sx of [-1, 1] as const) {
    boxR(asm, sx * 4.2, sx * 5.0, rackY0, rackY1 + 0.2, -9.5, 10.5, GUN);
    // hazard striping along the outer face of each rail
    if (hero) {
      for (let z = -9; z < 10; z += 1.0) {
        const col = Math.round(z) % 2 === 0 ? HAZ : BLK;
        boxR(asm, sx * 5.0, sx * 5.22, rackY0 + 0.15, rackY1 - 0.1, z + 0.04, z + 0.96, col);
      }
    } else {
      boxR(asm, sx * 5.0, sx * 5.18, rackY0 + 0.15, rackY1 - 0.1, -9, 10, HAZ);
    }
  }
  for (const z of [-9.5, 0.5, 10.5]) {
    boxR(asm, -5, 5, rackY0 + 0.1, rackY1, z - 0.4, z + 0.4, GUN);
  }
  // Canisters
  for (const sx of [-1, 1] as const) {
    for (const cz of CAN_Z) {
      const cx = sx * CAN_X;
      const zf = cz - CAN_HALF;
      const zb = cz + CAN_HALF;
      rod(asm, [cx, CAN_Y, zb], [cx, CAN_Y, zf + 1.2], CAN_R, CAN_R, { ...DRED, segments: hero ? 12 : 8 });
      rod(asm, [cx, CAN_Y, zf + 1.2], [cx, CAN_Y, zf - 0.4], CAN_R, 0.4, { ...GUN, segments: hero ? 12 : 8 });
      rod(asm, [cx, CAN_Y, zf + 2.4], [cx, CAN_Y, zf + 1.6], CAN_R + 0.06, CAN_R + 0.06, { ...HAZ, segments: hero ? 12 : 8 });
      if (hero) {
        rod(asm, [cx, CAN_Y, zb - 1.0], [cx, CAN_Y, zb - 1.6], CAN_R + 0.06, CAN_R + 0.06, { ...HAZ, segments: 12 });
        // tail fins
        boxR(asm, cx - 0.12, cx + 0.12, CAN_Y - CAN_R - 0.5, CAN_Y + CAN_R + 0.5, zb - 1.2, zb + 0.2, GUN);
        boxR(asm, cx - CAN_R - 0.5, cx + CAN_R + 0.5, CAN_Y - 0.12, CAN_Y + 0.12, zb - 1.2, zb + 0.2, GUN);
      }
    }
  }

  // Clamps (twitching): hero = animated sub-assemblies per side, ai = static in the main hull
  const clampPivots: THREE.Group[] = [];
  const subBoxes: THREE.Box3[] = [];
  const subGroups: THREE.Group[] = [];
  const clampParts = (a: BrickAssembler, ox: number, oy: number, sx: 1 | -1): void => {
    for (const cz of CAN_Z) {
      for (const dz of [-2.4, 2.4]) {
        const z = cz + dz;
        boxR(a, sx * CAN_X - 0.6 - ox, sx * CAN_X + 0.6 - ox, CAN_Y + CAN_R - 0.35 - oy, rackY0 + 0.3 - oy, z - 0.45, z + 0.45, GUN);
        boxR(a, sx * CAN_X + sx * 0.5 - ox, sx * CAN_X + sx * 1.45 - ox, CAN_Y - 0.2 - oy, rackY0 + 0.3 - oy, z - 0.35, z + 0.35, GUN);
        if (hero) boxR(a, sx * CAN_X - 0.62 - ox, sx * CAN_X + 0.62 - ox, rackY0 - 0.3 - oy, rackY0 - 0.05 - oy, z - 0.47, z + 0.47, HAZ);
      }
    }
  };
  for (const sx of [-1, 1] as const) {
    if (hero) {
      const ox = sx * (CAN_X + 1.0);
      const oy = rackY0 + 0.2;
      const cAsm = new BrickAssembler({ studScale: S, detail, seed: 7250 + sx });
      clampParts(cAsm, ox, oy, sx);
      const cb = cAsm.build(`BreakerClamps_${sx > 0 ? 'R' : 'L'}`);
      const pivot = new THREE.Group();
      pivot.position.set(ox * S, oy * S, 0);
      pivot.add(cb.group);
      pivot.updateMatrix();
      subBoxes.push(...cAsm.getPartBoxes(pivot.matrix));
      clampPivots.push(pivot);
      subGroups.push(cb.group);
    } else {
      clampParts(asm, 0, 0, sx);
    }
  }

  const built = asm.build('BrickBreaker');
  for (const p of clampPivots) built.group.add(p);

  const report = checkBoxesConnectivity([...asm.getPartBoxes(), ...subBoxes], 0.28 * S);
  if (!report.connected) {
    console.warn(
      `[Breaker:${detail}] ${report.detachedCount} detached parts in ${report.componentCount} components`,
      report.detachedBoxes
        .slice(0, 6)
        .map((b) => {
          const c = b.getCenter(new THREE.Vector3()).divideScalar(S);
          return `(${c.x.toFixed(1)},${c.y.toFixed(1)},${c.z.toFixed(1)})`;
        })
        .join(' '),
    );
  }

  const emberBase = 1.7;
  return {
    id: 'breaker',
    root: built.group,
    muzzles: [new THREE.Vector3(-6.0 * S, GUN_Y * S, -29.1 * S), new THREE.Vector3(6.0 * S, GUN_Y * S, -29.1 * S)],
    torpedoMuzzles: [
      new THREE.Vector3(-CAN_X * S, CAN_Y * S, (CAN_Z[0] - CAN_HALF - 0.5) * S),
      new THREE.Vector3(CAN_X * S, CAN_Y * S, (CAN_Z[0] - CAN_HALF - 0.5) * S),
    ],
    engineMeshes: built.engineMeshes,
    cockpitOffset: new THREE.Vector3(0, (-2.6 + HY) * S, (HEAD_TIP_Z + 3.0) * S),
    boundingRadius: boundingRadiusOf(built.group),
    // Area-weighted hull colours for shatter debris (the assembler's ranking counts parts, not area)
    brickColors: (['DARK_BLUISH_GRAY', 'BLACK', 'DARK_RED', 'GUNMETAL', 'DARK_ORANGE'] as BrickColorName[]).map(getBrickHex),
    updateAnimation: (_dt, time, state) => {
      // Engines flare: strong response to throttle and boost, with a slow heavy throb
      const throttle = state?.throttle ?? 0.55;
      const boost = state?.boosting ? 1.7 : 1.0;
      const throb = 1.0 + Math.sin(time * 9) * 0.06 + Math.max(0, Math.sin(time * 1.3)) ** 6 * 0.18;
      const eng = 2.7 * (0.62 + throttle * 0.75) * boost * throb;
      for (const m of built.engineMeshes) {
        const mat = m.material;
        if (mat instanceof THREE.MeshStandardMaterial) mat.emissiveIntensity = eng;
      }
      (emberMat as THREE.MeshStandardMaterial).emissiveIntensity = emberBase * (0.85 + 0.15 * Math.sin(time * 2.1));
      // Bomb clamps twitch in short nervous bursts
      clampPivots.forEach((p, i) => {
        const burst = Math.max(0, Math.sin(time * 2.7 + i * 1.9)) ** 12;
        p.rotation.z = (i === 0 ? -1 : 1) * burst * 0.07 * Math.sin(time * 41 + i);
      });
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
