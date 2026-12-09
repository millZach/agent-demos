/**
 * Revenant: the Obsidian Armada ace's command fighter.
 *
 * A vertical blade: an armoured hexagonal fuselage carrying one tall swept dorsal blade and a
 * matching ventral blade, each tipped with a heavy cannon pod. Two engine nacelles hug the
 * fuselage flanks, and a third engine fills the tail. The slit visor sits at the centre of the
 * cross. MAGENTA trim and pulsing TRANS_PINK glow lines mark it as the ace's ship.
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

/** Fuselage hexagon (x, y), clockwise seen from the nose, starting at the top-right. */
const FUSE_HEX: ReadonlyArray<readonly [number, number]> = [
  [1.2, 2.5],
  [3.0, 1.2],
  [3.0, -1.2],
  [1.2, -2.5],
  [-1.2, -2.5],
  [-3.0, -1.2],
  [-3.0, 1.2],
  [-1.2, 2.5],
];
const FUSE_Z0 = -12; // nose/body joint
const FUSE_Z1 = 19; // body/tail joint
const NOSE_Z = -26;

/** Nacelle hexagon relative to the nacelle axis. */
const NAC_HEX: ReadonlyArray<readonly [number, number]> = [
  [1.3, 2.2],
  [2.6, 0.9],
  [2.6, -0.9],
  [1.3, -2.2],
  [-1.3, -2.2],
  [-2.6, -0.9],
  [-2.6, 0.9],
  [-1.3, 2.2],
];
const NAC_X = 6.0;
const NAC_Z0 = -3;
const NAC_Z1 = 18;
const NAC_NOSE_Z = -6.8;

// Blade planform in (y, z), dorsal; the ventral blade mirrors it in Y.
// Straight swept leading edge; the trailing edge is a concave, sickle-like polyline.
const BLADE_ROOT_Y = 2.5;
const BLADE_MID_Y = 7.5;
const HINGE_Y = 12.5;
const BLADE_TIP_Y = 17.6;
const POD_Y = 18.5;
const LE_ROOT_Z = -7;
const LE_TIP_Z = 4.5;
const LE_K = (LE_TIP_Z - LE_ROOT_Z) / (BLADE_TIP_Y - BLADE_ROOT_Y);
const LE_PERP = Math.sqrt(1 + LE_K * LE_K);
const TE_PTS: ReadonlyArray<readonly [number, number]> = [
  [BLADE_ROOT_Y, 16.5],
  [BLADE_MID_Y, 10.6],
  [HINGE_Y, 10.0],
  [BLADE_TIP_Y, 13.2],
];
const leZ = (y: number): number => LE_ROOT_Z + (y - BLADE_ROOT_Y) * LE_K;
function teZ(y: number): number {
  for (let i = 0; i < TE_PTS.length - 1; i++) {
    const [y0, z0] = TE_PTS[i];
    const [y1, z1] = TE_PTS[i + 1];
    if (y <= y1 || i === TE_PTS.length - 2) return z0 + ((y - y0) / (y1 - y0)) * (z1 - z0);
  }
  return TE_PTS[TE_PTS.length - 1][1];
}
/** Bevel ridge line (front bevel meets the flat face) and rear-bevel start line. */
const ridgeZ = (y: number): number => leZ(y) + 0.3 * (teZ(y) - leZ(y));
const rearZ = (y: number): number => teZ(y) - 1.5;

const KNIFE_HALF = 0.2; // half thickness at the leading edge
const FACE_OUT = 1.05; // outer surface of the flat DARK_RED face
const TE_HALF = 0.55; // half thickness at the trailing edge
const CORE_HALF = 0.5;

/** Maps a design-space point into an assembler's space (Y mirror + pivot offset). */
interface Frame {
  sy: 1 | -1;
  oy: number;
}
const fp = (f: Frame, x: number, y: number, z: number): V3 => [x, f.sy * y - f.oy, z];
const fd = (f: Frame, x: number, y: number, z: number): V3 => [x, f.sy * y, z];

// ---------------------------------------------------------------------------
// Builder
// ---------------------------------------------------------------------------

export function buildRevenant(detail: DetailLevel): ShipModelHandle {
  const hero = detail === 'hero';
  const asm = new BrickAssembler({ studScale: S, detail, seed: 7101 });

  const engineMat = getBrickMaterial('TRANS_ORANGE', { emissive: 2.6, unique: true });
  const glowMat = getBrickMaterial('TRANS_PINK', { emissive: 1.9, unique: true });
  const uniqueMats = [engineMat, glowMat];

  const BLK: BrickPlacementOpts = { color: 'BLACK', studs: false };
  const GUN: BrickPlacementOpts = { color: 'GUNMETAL', studs: false };
  const DRED: BrickPlacementOpts = { color: 'DARK_RED', studs: false };
  const DBG: BrickPlacementOpts = { color: 'DARK_BLUISH_GRAY', studs: false };
  const MAG: BrickPlacementOpts = { color: 'MAGENTA', studs: false };
  const GLOW: BrickPlacementOpts = { color: 'TRANS_PINK', materialOverride: glowMat, materialKey: 'revenant_glow', studs: false };
  const segs = hero ? 14 : 8;

  // ===================== Fuselage =====================
  boxR(asm, -3, 3, -1.2, 1.2, FUSE_Z0, FUSE_Z1, BLK);
  boxR(asm, -1.2, 1.2, 1.2, 2.5, FUSE_Z0, FUSE_Z1, BLK);
  boxR(asm, -1.2, 1.2, -2.5, -1.2, FUSE_Z0, FUSE_Z1, BLK);

  // Chamfer armour panels along the body (upper pair DARK_RED/GUNMETAL, lower pair GUNMETAL)
  const panelZ: Array<[number, number]> = hero
    ? [
        [FUSE_Z0, -6.1],
        [-5.9, 3.9],
        [4.1, 11.9],
        [12.1, FUSE_Z1],
      ]
    : [[FUSE_Z0, FUSE_Z1]];
  for (const sx of [-1, 1] as const) {
    for (const sy of [-1, 1] as const) {
      const a: V3 = [sx * 1.2, sy * 2.5, 0];
      const b: V3 = [sx * 3.0, sy * 1.2, 0];
      panelZ.forEach(([z0, z1], i) => {
        const col = sy > 0 ? (i % 2 === 0 ? GUN : DRED) : i === 1 ? DRED : GUN;
        facet(
          asm,
          [
            [a[0], a[1], z0],
            [b[0], b[1], z0],
            [b[0], b[1], z1],
            [a[0], a[1], z1],
          ],
          0.4,
          [sx, sy, 0],
          hero ? col : sy > 0 ? DRED : GUN,
        );
      });
    }
  }

  // Nose: faceted pyramid to a short vertical knife edge, split into a dark rear and metal beak.
  const tipTop: V3 = [0, 0.55, NOSE_Z];
  const tipBot: V3 = [0, -0.55, NOSE_Z];
  const BEAK_T = 0.55; // fraction of nose length where the metal beak begins
  const hex3 = (i: number, z: number): V3 => [FUSE_HEX[i][0], FUSE_HEX[i][1], z];
  const tipFor = (i: number): V3 => (FUSE_HEX[i][1] > 0 ? tipTop : tipBot);
  const noseCol = [DRED, GUN, DRED, BLK, DRED, GUN, DRED, BLK];
  for (let i = 0; i < 8; i++) {
    const j = (i + 1) % 8;
    const A = hex3(i, FUSE_Z0);
    const B = hex3(j, FUSE_Z0);
    const tA = tipFor(i);
    const tB = tipFor(j);
    const mA = lerp3(A, tA, BEAK_T);
    const mB = lerp3(B, tB, BEAK_T);
    const mid: V3 = [(A[0] + B[0]) * 0.5, (A[1] + B[1]) * 0.5, 0];
    const out: V3 = [mid[0], mid[1], -1.5];
    facet(asm, [A, B, mB, mA], 0.4, out, noseCol[i]);
    const front: V3[] = tA === tB ? [mA, mB, tA] : [mA, mB, tB, tA];
    facet(asm, front, 0.4, out, i % 2 === 1 ? DBG : GUN);
  }
  // Nose interior fill so the facets are tied together
  boxR(asm, -1.2, 1.2, -1.0, 1.0, FUSE_Z0 - 6, FUSE_Z0, BLK);

  // Slit visor: a glowing band across the top and upper chamfers of the nose, just ahead of the body.
  {
    const t0 = 0.05;
    const t1 = 0.12;
    for (const i of [6, 7, 0]) {
      const j = (i + 1) % 8;
      const A = hex3(i, FUSE_Z0);
      const B = hex3(j, FUSE_Z0);
      const tA = tipFor(i);
      const tB = tipFor(j);
      const mid: V3 = [(A[0] + B[0]) * 0.5, (A[1] + B[1]) * 0.5, 0];
      const lift = (p: V3): V3 => [p[0] + mid[0] * 0.05, p[1] + mid[1] * 0.05, p[2]];
      facet(
        asm,
        [lift(lerp3(A, tA, t0)), lift(lerp3(B, tB, t0)), lift(lerp3(B, tB, t1)), lift(lerp3(A, tA, t1))],
        0.35,
        [mid[0], mid[1], -1],
        GLOW,
      );
    }
    // Visor brow (gunmetal) just behind the slit
    facet(
      asm,
      [
        [-1.25, 2.62, FUSE_Z0 + 0.2],
        [1.25, 2.62, FUSE_Z0 + 0.2],
        [1.25, 2.62, FUSE_Z0 + 1.6],
        [-1.25, 2.62, FUSE_Z0 + 1.6],
      ],
      0.3,
      [0, 1, 0],
      MAG,
    );
  }

  // Tail taper and the fuselage engine
  {
    const tailZ = FUSE_Z1 + 2.5;
    const k = 0.62;
    for (let i = 0; i < 8; i++) {
      const j = (i + 1) % 8;
      const A = hex3(i, FUSE_Z1);
      const B = hex3(j, FUSE_Z1);
      const A2: V3 = [A[0] * k, A[1] * k, tailZ];
      const B2: V3 = [B[0] * k, B[1] * k, tailZ];
      const mid: V3 = [(A[0] + B[0]) * 0.5, (A[1] + B[1]) * 0.5, 0.8];
      facet(asm, [A, B, B2, A2], 0.4, mid, GUN);
    }
    boxR(asm, -1.6, 1.6, -1.4, 1.4, FUSE_Z1, tailZ, BLK);
    asm.addEngineNozzle(0, 0, tailZ - 0.2, 1.7, 1.45, 4.4 / P, {
      outerColor: 'GUNMETAL',
      coreColor: 'TRANS_ORANGE',
      coreMaterialOverride: engineMat,
      coreMaterialKey: 'revenant_engine',
      coreEmissive: 2.6,
      ribs: 2,
      segments: segs,
    });
  }

  // Flank details ahead of the nacelles
  for (const sx of [-1, 1] as const) {
    boxR(asm, sx * 2.95, sx * 3.2, -1.0, 1.0, FUSE_Z0 + 0.4, NAC_Z0, DBG);
    if (hero) {
      asm.addGrille(sx * 3.2, 0, -7.2, 1.6, 3.2, { color: 'GUNMETAL', rot: [0, 0, -sx * Math.PI * 0.5] });
    }
    // Torpedo tubes in the nose flanks
    rod(asm, [sx * 2.15, 0, -15.2], [sx * 2.15, 0, -11.2], 0.55, 0.55, { ...GUN, segments: hero ? 12 : 8 });
    rod(asm, [sx * 2.15, 0, -15.3], [sx * 2.15, 0, -15.15], 0.4, 0.4, { ...BLK, segments: hero ? 12 : 8 });
    if (hero) rod(asm, [sx * 2.15, 0, -14.6], [sx * 2.15, 0, -14.1], 0.66, 0.66, { ...MAG, segments: 12 });
  }

  // Chin cannon pair
  for (const sx of [-1, 1] as const) {
    const cx = sx * 2.1;
    boxR(asm, cx - 0.7, cx + 0.7, -3.4, -1.6, -13, -5, GUN);
    asm.addTaperedWedge(cx, -3.4 / P, -14.5, 1.4, 0.8, 1.8 / P, 1.0 / P, 3, { color: 'GUNMETAL', yFrontOffsetPlates: 0.3 / P });
    rod(asm, [cx, -2.75, -15.5], [cx, -2.75, -27.2], 0.3, 0.3, { ...GUN, segments: hero ? 10 : 6 });
    rod(asm, [cx, -2.75, -27.4], [cx, -2.75, -25.8], 0.46, 0.46, { ...DBG, segments: hero ? 10 : 6 });
    if (hero) {
      rod(asm, [cx, -2.75, -18], [cx, -2.75, -17.2], 0.42, 0.42, { ...MAG, segments: 10 });
      boxR(asm, cx - 0.72, cx + 0.72, -3.0, -2.4, -12, -6, DBG);
    }
  }

  // ===================== Nacelles =====================
  for (const sx of [-1, 1] as const) {
    const xc = sx * NAC_X;
    const nh = (i: number, z: number): V3 => [xc + NAC_HEX[i][0], NAC_HEX[i][1], z];
    boxR(asm, xc - 2.6, xc + 2.6, -0.9, 0.9, NAC_Z0, NAC_Z1, BLK);
    boxR(asm, xc - 1.3, xc + 1.3, 0.9, 2.2, NAC_Z0, NAC_Z1, BLK);
    boxR(asm, xc - 1.3, xc + 1.3, -2.2, -0.9, NAC_Z0, NAC_Z1, BLK);
    // pylon into the fuselage
    boxR(asm, sx * 2.9, sx * 3.5, -0.9, 0.9, NAC_Z0 + 1, NAC_Z1 - 1, GUN);

    const nz: Array<[number, number]> = hero
      ? [
          [NAC_Z0, 6.9],
          [7.1, NAC_Z1],
        ]
      : [[NAC_Z0, NAC_Z1]];
    // chamfers: index pairs (0->1) upper outer, (3->4)... map by hex edges
    for (let i = 0; i < 8; i++) {
      const j = (i + 1) % 8;
      const isChamfer = i === 0 || i === 2 || i === 4 || i === 6;
      if (!isChamfer) continue;
      const midx = (NAC_HEX[i][0] + NAC_HEX[j][0]) * 0.5;
      const midy = (NAC_HEX[i][1] + NAC_HEX[j][1]) * 0.5;
      const outer = midx * sx > 0 || sx * midx > 0;
      nz.forEach(([z0, z1], k) => {
        const upper = midy > 0;
        const col = upper && (sx * midx > 0) ? (k === 0 ? DRED : GUN) : upper ? GUN : k === 1 ? DRED : GUN;
        facet(asm, [nh(i, z0), nh(j, z0), nh(j, z1), nh(i, z1)], 0.4, [midx, midy, 0], outer ? col : GUN);
      });
    }

    // Nacelle nose: faceted spear point
    const nTipTop: V3 = [xc + sx * 1.1, 0.5, NAC_NOSE_Z];
    const nTipBot: V3 = [xc + sx * 1.1, -0.5, NAC_NOSE_Z];
    for (let i = 0; i < 8; i++) {
      const j = (i + 1) % 8;
      const A = nh(i, NAC_Z0);
      const B = nh(j, NAC_Z0);
      const tA = NAC_HEX[i][1] > 0 ? nTipTop : nTipBot;
      const tB = NAC_HEX[j][1] > 0 ? nTipTop : nTipBot;
      const mid: V3 = [(NAC_HEX[i][0] + NAC_HEX[j][0]) * 0.5, (NAC_HEX[i][1] + NAC_HEX[j][1]) * 0.5, -1.2];
      const col = i === 0 || i === 4 ? DBG : i === 1 || i === 2 || i === 3 ? (sx > 0 ? GUN : DRED) : sx > 0 ? DRED : GUN;
      facet(asm, tA === tB ? [A, B, tA] : [A, B, tB, tA], 0.4, mid, col);
    }
    boxR(asm, xc - 1.0 + sx * 0.4, xc + 1.0 + sx * 0.4, -0.7, 0.7, NAC_NOSE_Z + 2.2, NAC_Z0, BLK);

    // Outer flank: edge tiles framing a glow line
    const xo = xc + sx * 2.6;
    boxR(asm, xo, xo + sx * 0.22, 0.25, 0.85, NAC_Z0 + 0.5, NAC_Z1 - 0.5, DBG);
    boxR(asm, xo, xo + sx * 0.22, -0.85, -0.25, NAC_Z0 + 0.5, NAC_Z1 - 0.5, DBG);
    boxR(asm, xo, xo + sx * 0.14, -0.15, 0.15, NAC_Z0 + 1.5, NAC_Z1 - 2, GLOW);

    // Top deck
    if (hero) {
      asm.addPlate(xc, 2.2 / P, 7.5, 2, 8, { color: 'DARK_BLUISH_GRAY' });
      asm.addTile(xc, 2.2 / P, 0.8, 2, 3, { color: 'GUNMETAL' });
      asm.addGrille(xc, 2.2 / P, 14.5, 2, 3, { color: 'GUNMETAL' });
      asm.addTile(xc, -2.2 / P - 1, 7.5, 2, 6, { color: 'DARK_BLUISH_GRAY' });
      asm.addTile(xc, 2.2 / P, -1.6, 2, 0.6, { color: 'MAGENTA' });
    } else {
      boxR(asm, xc - 1, xc + 1, 2.2, 2.6, 3.5, 11.5, DBG);
    }

    // Engine
    asm.addEngineNozzle(xc, 0, NAC_Z1 - 0.2, 2.0, 1.7, 4.6 / P, {
      outerColor: 'GUNMETAL',
      coreColor: 'TRANS_ORANGE',
      coreMaterialOverride: engineMat,
      coreMaterialKey: 'revenant_engine',
      coreEmissive: 2.6,
      ribs: 2,
      segments: segs,
    });
  }

  // ===================== Blades =====================
  /** One spanwise section of a blade between y0 and y1 (design space, dorsal), built into `a`. */
  const bladeSection = (a: BrickAssembler, f: Frame, y0: number, y1: number, isTip: boolean): void => {
    const L0 = leZ(y0);
    const L1 = leZ(y1);
    const R0 = ridgeZ(y0);
    const R1 = ridgeZ(y1);
    const B0 = rearZ(y0);
    const B1 = rearZ(y1);
    const T0 = teZ(y0);
    const T1 = teZ(y1);
    // Core slab behind the bevels
    const c0 = L0 + (R0 - L0) * 0.6;
    const c1 = L1 + (R1 - L1) * 0.6;
    facet(
      a,
      [fp(f, CORE_HALF, y0, c0), fp(f, CORE_HALF, y0, T0 - 0.3), fp(f, CORE_HALF, y1, T1 - 0.3), fp(f, CORE_HALF, y1, c1)],
      CORE_HALF * 2,
      [1, 0, 0],
      BLK,
    );
    for (const sx of [-1, 1] as const) {
      const out: V3 = [sx, 0, 0];
      // Front bevel (gunmetal) from the knife edge up to the ridge: two planar triangles
      const k0 = fp(f, sx * KNIFE_HALF, y0, L0);
      const k1 = fp(f, sx * KNIFE_HALF, y1, L1);
      const r0 = fp(f, sx * FACE_OUT, y0, R0);
      const r1 = fp(f, sx * FACE_OUT, y1, R1);
      const m0 = lerp3(k0, r0, 0.4);
      const m1 = lerp3(k1, r1, 0.4);
      facet(a, [k0, m0, m1], 0.3, [sx, 0, -0.4], DBG);
      facet(a, [k0, m1, k1], 0.3, [sx, 0, -0.4], DBG);
      facet(a, [m0, r0, r1], 0.35, [sx, 0, -0.4], GUN);
      facet(a, [m0, r1, m1], 0.35, [sx, 0, -0.4], GUN);
      // Flat DARK_RED face, split into panels on the hero model
      const ya = y0 + (y0 <= BLADE_ROOT_Y + 0.01 ? 0.8 : 0.2);
      const yb = y1 - 0.2;
      const zr = (y: number): number => ridgeZ(y) + 0.22;
      const zb = (y: number): number => rearZ(y) - 0.15;
      const zu = (y: number, u: number): number => zr(y) + (zb(y) - zr(y)) * u;
      const splits: Array<[number, number]> = hero && !isTip ? [[0, 0.55], [0.6, 1]] : [[0, 1]];
      for (const [u0, u1] of splits) {
        facet(
          a,
          [
            fp(f, sx * FACE_OUT, ya, zu(ya, u0)),
            fp(f, sx * FACE_OUT, ya, zu(ya, u1)),
            fp(f, sx * FACE_OUT, yb, zu(yb, u1)),
            fp(f, sx * FACE_OUT, yb, zu(yb, u0)),
          ],
          FACE_OUT - CORE_HALF,
          out,
          DRED,
        );
      }
      // Rear bevel (black) down to the trailing edge
      const b0 = fp(f, sx * FACE_OUT, y0, B0);
      const b1 = fp(f, sx * FACE_OUT, y1, B1);
      const t0 = fp(f, sx * TE_HALF, y0, T0);
      const t1 = fp(f, sx * TE_HALF, y1, T1);
      facet(a, [b0, t0, t1], 0.35, [sx, 0, 0.4], BLK);
      facet(a, [b0, t1, b1], 0.35, [sx, 0, 0.4], BLK);
    }
    // Light knife-edge strip so the leading edge reads against space
    const perpLE = fd(f, 0, -LE_K, 1);
    strip(a, fp(f, 0, y0, L0 + 0.2 * LE_PERP), fp(f, 0, y1, L1 + 0.2 * LE_PERP), KNIFE_HALF * 2 + 0.22, 0.5, perpLE, DBG);
    // Pulsing glow line along the bevel ridge
    const kR = (R1 - R0) / (y1 - y0);
    const gy0 = y0 + (y0 <= BLADE_ROOT_Y + 0.01 ? 1.0 : 0.15);
    const gy1 = y1 - (isTip ? 0.6 : 0.15);
    strip(
      a,
      fp(f, 0, gy0, ridgeZ(gy0) + 0.05),
      fp(f, 0, gy1, ridgeZ(gy1) + 0.05),
      FACE_OUT * 2 + 0.1,
      0.24,
      fd(f, 0, -kR, 1),
      GLOW,
    );
    // Magenta trailing-edge trim
    const kT = (T1 - T0) / (y1 - y0);
    const perpT = Math.sqrt(1 + kT * kT);
    strip(
      a,
      fp(f, 0, y0, T0 - 0.42 * perpT),
      fp(f, 0, y1, T1 - 0.42 * perpT),
      TE_HALF * 2 + 0.36,
      0.84,
      fd(f, 0, -kT, 1),
      MAG,
    );
  };

  const tipParts = (a: BrickAssembler, f: Frame): void => {
    bladeSection(a, f, HINGE_Y, BLADE_TIP_Y, true);
    // Cannon pod across the blade tip
    const z0 = LE_TIP_Z - 1.5;
    const z1 = teZ(BLADE_TIP_Y) + 0.5;
    rod(a, fp(f, 0, POD_Y, z1), fp(f, 0, POD_Y, z0), 1.25, 1.25, { ...BLK, segments: 8 });
    rod(a, fp(f, 0, POD_Y, z1 + 1.6), fp(f, 0, POD_Y, z1), 0.55, 1.25, { ...GUN, segments: 8 });
    rod(a, fp(f, 0, POD_Y, z0), fp(f, 0, POD_Y, z0 - 1.8), 1.25, 0.6, { ...GUN, segments: 8 });
    rod(a, fp(f, 0, POD_Y, z0 - 1.6), fp(f, 0, POD_Y, -7.4), 0.34, 0.34, { ...GUN, segments: hero ? 10 : 6 });
    rod(a, fp(f, 0, POD_Y, -7.6), fp(f, 0, POD_Y, -6.0), 0.5, 0.5, { ...DBG, segments: hero ? 10 : 6 });
    rod(a, fp(f, 0, POD_Y, 6.6), fp(f, 0, POD_Y, 5.4), 1.34, 1.34, { ...MAG, segments: 8 });
    rod(a, fp(f, 0, POD_Y, 11.0), fp(f, 0, POD_Y, 9.8), 1.34, 1.34, { ...DRED, segments: 8 });
    if (hero) {
      rod(a, fp(f, 0, POD_Y, -3.2), fp(f, 0, POD_Y, -2.6), 0.46, 0.46, { ...MAG, segments: 10 });
      rod(a, fp(f, 0, POD_Y, z1 + 1.75), fp(f, 0, POD_Y, z1 + 1.55), 0.42, 0.42, { ...GLOW, segments: 10 });
    }
  };

  const tipPivots: THREE.Group[] = [];
  const subBoxes: THREE.Box3[] = [];
  const subGroups: THREE.Group[] = [];
  for (const sy of [1, -1] as const) {
    const f: Frame = { sy, oy: 0 };
    bladeSection(asm, f, BLADE_ROOT_Y, BLADE_MID_Y, false);
    bladeSection(asm, f, BLADE_MID_Y, HINGE_Y, false);
    // Root rail and hinge knuckle
    boxR(asm, -1.35, 1.35, sy * 2.4, sy * 3.3, leZ(3.3) + 1.2, teZ(3.3) - 1.0, GUN);
    rod(asm, fp(f, 0, HINGE_Y, leZ(HINGE_Y) + 1.4), fp(f, 0, HINGE_Y, teZ(HINGE_Y) - 1.0), 0.72, 0.72, {
      ...GUN,
      segments: hero ? 12 : 8,
    });
    if (hero) {
      // Studs-out armour bricks on the blade root faces
      for (const sx of [-1, 1] as const) {
        asm.addBrick(sx * FACE_OUT, (sy * 5.0) / P, 3.6, 2, 5, 1, {
          color: 'DARK_BLUISH_GRAY',
          rot: [0, 0, -sx * Math.PI * 0.5],
        });
        asm.addBrick(sx * FACE_OUT, (sy * 9.6) / P, 4.0, 1, 3, 1, {
          color: 'BLACK',
          rot: [0, 0, -sx * Math.PI * 0.5],
        });
        // Ace chevrons pointing forward
        for (const dz of [0, 1.1]) {
          const ax = sx * (FACE_OUT + 0.06);
          strip(asm, fp(f, ax, 7.6, 7.2 + dz), fp(f, ax, 6.4, 8.4 + dz), 0.16, 0.36, fd(f, 0, 1, 1), MAG);
          strip(asm, fp(f, ax, 7.6, 7.2 + dz), fp(f, ax, 8.8, 8.4 + dz), 0.16, 0.36, fd(f, 0, 1, -1), MAG);
        }
      }
    }
    // Root fillet: a low faceted ridge that grows forward out of the blade's leading edge
    for (const sx of [-1, 1] as const) {
      facet(
        asm,
        [fp(f, 0, 2.55, -10.2), fp(f, sx * 1.2, 2.45, -2.0), fp(f, 0, 4.4, leZ(4.4) + 0.2)],
        0.35,
        fd(f, sx, 1, -0.3),
        GUN,
      );
    }

    if (hero) {
      const tipAsm = new BrickAssembler({ studScale: S, detail, seed: 7150 + sy });
      tipParts(tipAsm, { sy, oy: sy * HINGE_Y });
      const built = tipAsm.build(`RevenantBladeTip_${sy > 0 ? 'D' : 'V'}`);
      const pivot = new THREE.Group();
      pivot.name = `RevenantBladeTipPivot_${sy > 0 ? 'D' : 'V'}`;
      pivot.position.set(0, sy * HINGE_Y * S, 0);
      pivot.add(built.group);
      pivot.updateMatrix();
      subBoxes.push(...tipAsm.getPartBoxes(pivot.matrix));
      tipPivots.push(pivot);
      subGroups.push(built.group);
    } else {
      tipParts(asm, f);
    }
  }

  const built = asm.build('BrickRevenant');
  for (const p of tipPivots) built.group.add(p);

  const report = checkBoxesConnectivity([...asm.getPartBoxes(), ...subBoxes], 0.28 * S);
  if (!report.connected) {
    console.warn(
      `[Revenant:${detail}] ${report.detachedCount} detached parts in ${report.componentCount} components`,
      report.detachedBoxes
        .slice(0, 6)
        .map((b) => {
          const c = b.getCenter(new THREE.Vector3()).divideScalar(S);
          return `(${c.x.toFixed(1)},${c.y.toFixed(1)},${c.z.toFixed(1)})`;
        })
        .join(' '),
    );
  }

  const glowBase = 1.9;
  return {
    id: 'revenant',
    root: built.group,
    muzzles: [
      new THREE.Vector3(0, POD_Y * S, -7.6 * S),
      new THREE.Vector3(0, -POD_Y * S, -7.6 * S),
      new THREE.Vector3(-2.1 * S, -2.75 * S, -27.4 * S),
      new THREE.Vector3(2.1 * S, -2.75 * S, -27.4 * S),
    ],
    torpedoMuzzles: [new THREE.Vector3(-2.15 * S, 0, -15.4 * S), new THREE.Vector3(2.15 * S, 0, -15.4 * S)],
    engineMeshes: built.engineMeshes,
    cockpitOffset: new THREE.Vector3(0, 1.2 * S, -13.5 * S),
    boundingRadius: boundingRadiusOf(built.group),
    // Area-weighted hull colours for shatter debris (the assembler's ranking counts parts, not area)
    brickColors: (['BLACK', 'DARK_RED', 'GUNMETAL', 'DARK_BLUISH_GRAY', 'MAGENTA'] as BrickColorName[]).map(getBrickHex),
    updateAnimation: (_dt, time, state) => {
      modulateEngines(built.engineMeshes, 2.6, time, state);
      const pulse = 0.62 + 0.38 * Math.sin(time * 2.6);
      (glowMat as THREE.MeshStandardMaterial).emissiveIntensity = glowBase * (0.7 + 0.6 * pulse);
      const bank = THREE.MathUtils.clamp(state?.bankAngle ?? 0, -1.2, 1.2);
      const flex = bank * 0.075 + Math.sin(time * 1.7) * 0.008;
      for (const p of tipPivots) p.rotation.z = flex;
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
