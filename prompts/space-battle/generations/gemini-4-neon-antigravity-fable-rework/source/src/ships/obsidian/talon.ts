/**
 * Talon — Obsidian Armada elite interceptor.
 *
 * A tuning fork of black glass: two long knife-edged blade prongs run forward in parallel from a
 * compact gunmetal engine block, with a clear gap between them for most of the ship's length.
 * Each prong is a faceted hexagonal-section blade (black outside, dark red inner bevels, a red
 * glowing strip along its inner edge) ending in twin cannon barrels. A low armoured pod with a
 * wrap-around slit visor sits on the block at the junction; short swept fins fan out from the
 * block corners like fletching. In combat mode the prongs flex slightly apart.
 *
 * Built in stud space (1 stud = 0.25 world units). Each prong is its own assembler on a pivot at
 * its root so it can flex; everything else is one assembler.
 */
import * as THREE from 'three';
import {
  BrickAssembler,
  checkBoxesConnectivity,
  type BrickPlacementOpts,
  type DetailLevel,
} from '../../bricks/BrickBuilder';
import { getBrickMaterial } from '../../bricks/BrickMaterials';
import type { ShipAnimationState, ShipModelHandle } from '../../types';

const STUD_SCALE = 0.25;
/** Plate height in studs. */
const PLATE = 0.4;

type Pt = readonly [number, number];
type V3 = readonly [number, number, number];

/** A local placement frame: origin in studs, orientation, and an X mirror for port/starboard. */
interface Frame {
  o: THREE.Vector3;
  q: THREE.Quaternion;
  m: 1 | -1;
}

const _v = new THREE.Vector3();
const _q = new THREE.Quaternion();
const _e = new THREE.Euler();

function eulerOf(q: THREE.Quaternion): [number, number, number] {
  _e.setFromQuaternion(q, 'YXZ');
  const r = (n: number) => (Math.abs(n) < 1e-9 ? 0 : n);
  return [r(_e.x), r(_e.y), r(_e.z)];
}

/** Frame-local (lx studs, ly plates, lz studs) to assembler coords (gx studs, gy plates, gz studs). */
function fPos(f: Frame, lx: number, lyPlates: number, lz: number): [number, number, number] {
  _v.set(lx * f.m, lyPlates * PLATE, lz).applyQuaternion(f.q).add(f.o);
  return [_v.x, _v.y / PLATE, _v.z];
}

function fRot(f: Frame, local?: THREE.Quaternion): [number, number, number] {
  _q.copy(f.q);
  if (local) _q.multiply(local);
  return eulerOf(_q);
}

/** Extruded convex polygon plate lying in the frame's XZ plane. */
function poly(
  asm: BrickAssembler,
  f: Frame,
  lyPlates: number,
  pts: readonly Pt[],
  hPlates: number,
  opts: BrickPlacementOpts,
): void {
  const [gx, gy, gz] = fPos(f, 0, lyPlates, 0);
  asm.addPolygonPlate(gx, gy, gz, pts.map(([x, z]) => [x * f.m, z] as const), hPlates, { ...opts, rot: fRot(f) });
}

/** Plate / tile axis-aligned in the frame. */
function plateIn(
  asm: BrickAssembler,
  f: Frame,
  lx: number,
  lyPlates: number,
  lz: number,
  w: number,
  d: number,
  hPlates: number,
  opts: BrickPlacementOpts,
): void {
  const [gx, gy, gz] = fPos(f, lx, lyPlates, lz);
  asm.addBrick(gx, gy, gz, w, d, hPlates, { ...opts, rot: fRot(f) });
}

/** Frame lying in the plane A-B-C: origin A, local X along A->B, local +Y facing `outside`. */
function facetFrame(a: V3, b: V3, c: V3, outside: V3): Frame {
  const A = new THREE.Vector3(...a);
  const X = new THREE.Vector3(...b).sub(A).normalize();
  const N = new THREE.Vector3(...b).sub(A).cross(new THREE.Vector3(...c).sub(A)).normalize();
  if (N.dot(new THREE.Vector3(...outside).sub(A)) < 0) N.negate();
  const Z = X.clone().cross(N);
  const q = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(X, N, Z));
  return { o: A, q, m: 1 };
}

/** In-plane (x, z) coordinates of a point on a facet frame. */
function onFacet(ff: Frame, p: V3): Pt {
  const d = new THREE.Vector3(...p).sub(ff.o).applyQuaternion(ff.q.clone().invert());
  return [d.x, d.z];
}

/**
 * Planar convex facet through 3D corner points (studs). The plate's outer face lies on the plane
 * and it extrudes `hPlates` inward (away from `outside`). `lift` raises it off the plane (studs).
 */
function facet(
  asm: BrickAssembler,
  pts: readonly V3[],
  outside: V3,
  hPlates: number,
  opts: BrickPlacementOpts,
  lift = 0,
): void {
  const ff = facetFrame(pts[0], pts[1], pts[2], outside);
  const [gx, gy, gz] = fPos(ff, 0, (lift - hPlates * PLATE) / PLATE, 0);
  asm.addPolygonPlate(gx, gy, gz, pts.map((p) => onFacet(ff, p)), hPlates, { ...opts, rot: fRot(ff) });
}

/** Round bar between two points (studs). */
function barBetween(asm: BrickAssembler, a: V3, b: V3, r: number, opts: BrickPlacementOpts, segments?: number): void {
  const A = new THREE.Vector3(...a);
  const dir = new THREE.Vector3(...b).sub(A);
  const len = dir.length();
  const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir.normalize());
  asm.addCylinder(A.x, A.y / PLATE, A.z, r, r, len / PLATE, { ...opts, rot: eulerOf(q), segments, studs: false });
}

function lerp3(a: V3, b: V3, t: number): V3 {
  return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
}

function centroid(pts: readonly V3[]): V3 {
  let x = 0;
  let y = 0;
  let z = 0;
  for (const p of pts) {
    x += p[0];
    y += p[1];
    z += p[2];
  }
  return [x / pts.length, y / pts.length, z / pts.length];
}

// ---------------------------------------------------------------------------------------------
// Layout (studs; nose toward -Z)
// ---------------------------------------------------------------------------------------------
/** Inner face of each prong (gap between prongs = 2 * X_IN studs = 2.5 world units). */
const X_IN = 5.0;
const Z_ROOT = 12.0;
const Z_TIP = -19.0;
/** Prong cross-section scale at the tip (uniform, about the inner edge line). */
const TIP_K = 0.5;
/** Prong hexagon cross-section (s = outward from the inner face, y = up), studs. */
const SEC: readonly Pt[] = [
  [0, 1.0],
  [1.6, 3.0],
  [3.2, 1.2],
  [3.2, -1.2],
  [1.6, -3.0],
  [0, -1.0],
];
const BARREL_DY = 0.62;
const BARREL_TIP_Z = -24.6;

const BLOCK_HW = 8.4;
const BLOCK_HH = 3.1;
const BLOCK_CH = 1.4;
const BLOCK_Z0 = 10.0;
const BLOCK_Z1 = 23.0;

const STRIP_BASE = 1.45;
const EMBER_BASE = 1.5;
const ENGINE_BASE = 2.8;
const FLEX_MAX = THREE.MathUtils.degToRad(2.2);

export function buildTalon(detail: DetailLevel): ShipModelHandle {
  const hero = detail === 'hero';
  const studSegments = hero ? 12 : 6;
  const asm = new BrickAssembler({ studScale: STUD_SCALE, detail, seed: 5113, studSegments });

  const stripMat = getBrickMaterial('TRANS_RED', { emissive: STRIP_BASE, unique: true });
  const emberMat = getBrickMaterial('TRANS_ORANGE', { emissive: EMBER_BASE, unique: true });
  const engineMat = getBrickMaterial('TRANS_ORANGE', { emissive: ENGINE_BASE, unique: true });
  const STRIP: BrickPlacementOpts = { color: 'TRANS_RED', materialOverride: stripMat, materialKey: 'talon_strip', studs: false };
  const EMBER: BrickPlacementOpts = { color: 'TRANS_ORANGE', materialOverride: emberMat, materialKey: 'talon_ember', studs: false };
  const BLACK: BrickPlacementOpts = { color: 'BLACK', studs: false };
  const DBG: BrickPlacementOpts = { color: 'DARK_BLUISH_GRAY', studs: false };
  const RED: BrickPlacementOpts = { color: 'DARK_RED', studs: false };
  const GUN: BrickPlacementOpts = { color: 'GUNMETAL', studs: false };
  const VISOR: BrickPlacementOpts = { color: 'TRANS_ORANGE', emissive: 2.4, studs: false };

  // =============================================================================================
  // 1. Engine block: octagonal-section gunmetal body
  // =============================================================================================
  const oct: Pt[] = [
    [-BLOCK_HW + BLOCK_CH, -BLOCK_HH],
    [BLOCK_HW - BLOCK_CH, -BLOCK_HH],
    [BLOCK_HW, -BLOCK_HH + BLOCK_CH],
    [BLOCK_HW, BLOCK_HH - BLOCK_CH],
    [BLOCK_HW - BLOCK_CH, BLOCK_HH],
    [-BLOCK_HW + BLOCK_CH, BLOCK_HH],
    [-BLOCK_HW, BLOCK_HH - BLOCK_CH],
    [-BLOCK_HW, -BLOCK_HH + BLOCK_CH],
  ];
  // Extrude along +Z: rotate local +Y to +Z (local z maps to -y, so negate the section's y).
  asm.addPolygonPlate(
    0,
    0,
    BLOCK_Z0,
    oct.map(([x, y]) => [x, -y] as const),
    (BLOCK_Z1 - BLOCK_Z0) / PLATE,
    { ...GUN, rot: [Math.PI / 2, 0, 0] },
  );
  const topY = BLOCK_HH / PLATE; // block top in plates
  const botY = -BLOCK_HH / PLATE;

  // Top armour: black plates with a red centre stripe and two ember lines, gunmetal rims showing.
  asm.addTile(-3.6, topY, 17.0, 4.8, 11.0, BLACK);
  asm.addTile(3.6, topY, 17.0, 4.8, 11.0, BLACK);
  asm.addTile(0, topY, 19.6, 2.0, 5.8, RED);
  for (const m of [1, -1] as const) {
    asm.addTile(m * 6.3, topY, 17.0, 0.34, 10.4, EMBER, 0.8);
  }
  // Gray trims along the octagon's long edges outline the block in profile.
  for (const [x, y] of oct) {
    const r = Math.abs(y) > BLOCK_HH - 0.01 ? 0.2 : 0.22;
    barBetween(asm, [x * 0.995, y * 0.99, BLOCK_Z0 + 0.3], [x * 0.995, y * 0.99, BLOCK_Z1 - 0.3], r, DBG, hero ? 8 : 4);
  }
  if (hero) {
    for (const m of [1, -1] as const) {
      // Studded plates at the rear of the top armour, side vents and a red side plate.
      asm.addPlate(m * 3.6, topY + 1, 20.8, 4, 2, { color: 'DARK_BLUISH_GRAY' });
      asm.addPlate(m * 4.6, topY + 1, 13.4, 2, 2, { color: 'BLACK' });
      asm.addGrille(m * (BLOCK_HW + 0.02), 0, 18.0, 3.0, 2.0, { color: 'DARK_BLUISH_GRAY', rot: [0, 0, -m * Math.PI / 2] });
      asm.addGrille(m * (BLOCK_HW + 0.02), 0, 14.6, 3.0, 2.0, { color: 'DARK_BLUISH_GRAY', rot: [0, 0, -m * Math.PI / 2] });
      asm.addBrick(m * (BLOCK_HW + 0.2), -0.5 / PLATE, 21.4, 0.4, 2.2, 1.0 / PLATE * 1, RED);
      // Belly vents.
      asm.addGrille(m * 3.6, botY - 1, 13.6, 3.0, 2.4, { color: 'GUNMETAL', rot: [Math.PI, 0, 0] });
    }
  }
  // Belly armour + keel grille.
  asm.addBrick(-3.6, botY - 1, 16.6, 4.8, 11.4, 1, BLACK);
  asm.addBrick(3.6, botY - 1, 16.6, 4.8, 11.4, 1, BLACK);
  asm.addBrick(0, botY - 1, 17.0, 2.2, 10.0, 1, RED);

  // Rear: twin nozzles with a red splitter vane between them.
  const nozX = 3.8;
  for (const m of [1, -1] as const) {
    asm.addEngineNozzle(m * nozX, 0, BLOCK_Z1 - 0.4, 2.35, 2.0, 7.5, {
      outerColor: 'BLACK',
      coreColor: 'TRANS_ORANGE',
      coreMaterialOverride: engineMat,
      coreMaterialKey: 'talon_engine',
      ribs: 2,
      segments: hero ? 18 : 10,
    });
  }
  asm.addBrick(0, -5.5, BLOCK_Z1 + 1.0, 0.8, 2.4, 11, RED);
  // Gray collars where the nozzles leave the block.
  for (const m of [1, -1] as const) {
    asm.addBar(m * nozX, 0, BLOCK_Z1 + 0.1, 0.5, 2.6, { color: 'DARK_BLUISH_GRAY', segments: hero ? 18 : 10 });
  }

  // Front face between the prongs: missile ports below the pod.
  const portY = -1.3 / PLATE;
  for (const m of [1, -1] as const) {
    asm.addBar(m * 2.4, portY, BLOCK_Z0 - 0.4, 1.0, 0.75, { color: 'DARK_RED', segments: hero ? 12 : 8 });
    asm.addBar(m * 2.4, portY, BLOCK_Z0 - 0.95, 0.2, 0.52, { color: 'BLACK', segments: hero ? 12 : 8 });
  }
  asm.addTile(0, -3.5 / PLATE, BLOCK_Z0 - 0.2, 7.0, 0.6, DBG, 2);

  // =============================================================================================
  // 2. Armoured cockpit pod with a wrap-around slit visor
  // =============================================================================================
  const podZ = 9.8; // centre
  asm.addTaperedWedge(0, topY, podZ, 6.6, 3.2, 3.0, 2.0, 12.0, { color: 'BLACK', yFrontOffsetPlates: -1.0 });
  // Slit visor: a thin glowing layer across the front of the pod only, with a black spacer of the
  // same thickness behind it. Both follow the sloped top of the lower wedge (rises 2 plates over
  // 12 studs from z = 3.8).
  const podTopAt = (z: number) => topY + 1 + (2 * (z - 3.8)) / 12;
  const visZ0 = 4.4;
  const visZ1 = 9.0;
  const spZ1 = 15.3;
  asm.addTaperedWedge(0, podTopAt(visZ1), (visZ0 + visZ1) / 2, 3.5, 3.05, 0.5, 0.5, visZ1 - visZ0, {
    ...VISOR,
    yFrontOffsetPlates: podTopAt(visZ0) - podTopAt(visZ1),
  });
  asm.addTaperedWedge(0, podTopAt(spZ1), (visZ1 + spZ1) / 2, 5.4, 3.4, 0.5, 0.5, spZ1 - visZ1, {
    color: 'BLACK',
    yFrontOffsetPlates: podTopAt(visZ1) - podTopAt(spZ1),
  });
  asm.addTaperedWedge(0, topY + 3.5, podZ + 0.4, 5.8, 2.3, 3.4, 1.0, 10.0, { color: 'GUNMETAL', yFrontOffsetPlates: -1.8 });
  // Red brow ridge and a gray dorsal spine on the pod.
  asm.addTaperedWedge(0, topY + 6.5, podZ + 1.6, 1.2, 0.8, 1.0, 0.6, 7.0, { color: 'DARK_RED', yFrontOffsetPlates: -1.4 });
  // Small intakes on the pod flanks.
  for (const m of [1, -1] as const) {
    asm.addTurbineIntake(m * 3.4, topY + 2.8, 14.2, 0.62, 0.72, 3.4 / PLATE, {
      outerColor: 'GUNMETAL',
      rot: [0, 0, 0],
      segments: hero ? 12 : 6,
    });
  }
  if (hero) {
    asm.addPlate(0, topY, podZ + 7.4, 4, 2, { color: 'GUNMETAL' });
    asm.addGrille(-2.2, topY + 3.5, podZ + 6.2, 1.2, 2.0, { color: 'DARK_BLUISH_GRAY' });
    asm.addGrille(2.2, topY + 3.5, podZ + 6.2, 1.2, 2.0, { color: 'DARK_BLUISH_GRAY' });
  }

  // =============================================================================================
  // 3. Fletching fins at the block corners (X pattern, swept back)
  // =============================================================================================
  const finAng = THREE.MathUtils.degToRad(35);
  for (const sx of [1, -1] as const) {
    for (const sy of [1, -1] as const) {
      // Frame: origin on the corner chamfer, local +X radially outward, local +Y = fin normal.
      const ox = sx * (BLOCK_HW - BLOCK_CH * 0.5);
      const oy = sy * (BLOCK_HH - BLOCK_CH * 0.5);
      const radial = new THREE.Vector3(sx * Math.cos(finAng), sy * Math.sin(finAng), 0);
      const normal = new THREE.Vector3(-radial.y, radial.x, 0);
      const q = new THREE.Quaternion().setFromRotationMatrix(
        new THREE.Matrix4().makeBasis(radial, normal, radial.clone().cross(normal)),
      );
      const f: Frame = { o: new THREE.Vector3(ox, oy, 0), q, m: 1 };
      const finPts: Pt[] = [
        [-0.6, 13.6],
        [6.8, 19.6],
        [6.8, 24.2],
        [-0.6, 22.8],
      ];
      poly(asm, f, -0.5, finPts, 1, BLACK);
      // Red leading edge and gray tip cap.
      poly(asm, f, -0.55, [[0.2, 14.0], [6.2, 18.9], [6.2, 19.9], [0.2, 15.4]], 1.1, RED);
      poly(asm, f, -0.6, [[6.0, 19.3], [7.2, 19.5], [7.2, 24.4], [6.0, 24.1]], 1.2, DBG);
      // Gray trailing edge so the thin fin keeps an outline against space.
      poly(asm, f, -0.55, [[-0.2, 22.2], [6.0, 23.5], [6.0, 24.1], [-0.2, 22.9]], 1.1, DBG);
      if (hero) {
        plateIn(asm, f, 2.6, 0.5, 20.0, 1, 2, 1, { color: 'BLACK' });
      }
    }
  }

  // =============================================================================================
  // 4. Prongs. Hero: each prong is its own assembler on a pivot so it can flex. AI: prongs go into
  //    the main assembler (AI clones never run updateAnimation), roughly halving draw calls.
  // =============================================================================================
  const prongPivots: THREE.Group[] = [];
  const prongBoxes: THREE.Box3[] = [];
  const muzzleBase: { side: 1 | -1; pos: THREE.Vector3 }[] = [];
  const pivotZ = Z_ROOT - 1.5;

  for (const side of [1, -1] as const) {
    const pa = hero ? new BrickAssembler({ studScale: STUD_SCALE, detail, seed: 5200 + side, studSegments }) : asm;
    const sec = (i: number, z: number): V3 => {
      const t = (Z_ROOT - z) / (Z_ROOT - Z_TIP);
      const k = 1 - (1 - TIP_K) * t;
      const [s, y] = SEC[i];
      return [side * (X_IN + s * k), y * k, z];
    };
    const axis = (z: number): V3 => {
      const t = (Z_ROOT - z) / (Z_ROOT - Z_TIP);
      const k = 1 - (1 - TIP_K) * t;
      return [side * (X_IN + 1.6 * k), 0, z];
    };
    const faceColor: BrickPlacementOpts[] = [RED, BLACK, BLACK, BLACK, RED, BLACK];
    for (let i = 0; i < SEC.length; i++) {
      const j = (i + 1) % SEC.length;
      const pts = [sec(i, Z_ROOT), sec(j, Z_ROOT), sec(j, Z_TIP), sec(i, Z_TIP)];
      const c = centroid(pts);
      const ax = axis(c[2]);
      const out: V3 = [c[0] * 2 - ax[0], c[1] * 2 - ax[1], c[2]];
      facet(pa, pts, out, 1.5, faceColor[i]);
    }
    // Segmented gunmetal armour plates on the outer face (catch the light in profile).
    const segs: [number, number][] = [
      [Z_ROOT - 2.0, 3.4],
      [2.8, -5.6],
      [-6.2, -13.4],
      [-14.0, Z_TIP + 0.5],
    ];
    const outerOut = (z: number): V3 => [side * 40, 0, z];
    for (let si = 0; si < segs.length; si++) {
      const [za, zb] = segs[si];
      const pts: V3[] = [
        lerp3(sec(2, za), sec(3, za), 0.1),
        lerp3(sec(2, zb), sec(3, zb), 0.1),
        lerp3(sec(2, zb), sec(3, zb), 0.9),
        lerp3(sec(2, za), sec(3, za), 0.9),
      ];
      // The root plate is dark red armour; the rest are gunmetal.
      facet(pa, pts, outerOut((za + zb) / 2), 1, si === 0 ? RED : GUN, PLATE);
    }
    // Knife edges: gray bars along the top and bottom ridges.
    barBetween(pa, sec(1, Z_ROOT - 0.5), sec(1, Z_TIP + 0.1), 0.16, DBG, hero ? 8 : 5);
    barBetween(pa, sec(4, Z_ROOT - 0.5), sec(4, Z_TIP + 0.1), 0.16, DBG, hero ? 8 : 5);
    // Glowing red strip along the inner edge.
    {
      const zA = Z_ROOT - 2.5;
      const zB = Z_TIP + 0.6;
      const h = 0.24;
      const xs = side * X_IN;
      facet(
        pa,
        [
          [xs, -h, zA],
          [xs, h, zA],
          [xs, h, zB],
          [xs, -h, zB],
        ],
        [0, 0, (zA + zB) / 2],
        0.5,
        STRIP,
        0.05,
      );
    }
    // Front cap and muzzle housing.
    const capPts = SEC.map((_, i) => sec(i, Z_TIP));
    facet(pa, capPts, [side * (X_IN + 0.8), 0, Z_TIP - 5], 1.5, GUN);
    const hx = side * (X_IN + 0.8 * TIP_K * 2);
    pa.addTaperedWedge(hx, -1.25 / PLATE, Z_TIP - 0.8, 1.5, 1.2, 2.5 / PLATE, 2.2 / PLATE, 1.8, {
      color: 'GUNMETAL',
      yFrontOffsetPlates: 0.15 / PLATE,
    });
    // Twin barrels.
    for (const dy of [BARREL_DY, -BARREL_DY]) {
      const yP = dy / PLATE;
      const len = Z_TIP - 1.6 - BARREL_TIP_Z;
      pa.addBar(hx, yP, BARREL_TIP_Z + len / 2, len, 0.26, { color: 'DARK_BLUISH_GRAY', segments: hero ? 10 : 6 });
      pa.addBar(hx, yP, BARREL_TIP_Z + 0.4, 0.8, 0.36, { color: 'GUNMETAL', segments: hero ? 10 : 6 });
      if (hero) {
        pa.addBar(hx, yP, Z_TIP - 2.4, 0.3, 0.34, { color: 'DARK_RED', segments: 10 });
      }
      muzzleBase.push({ side, pos: pa.toLocalPos(hx, yP, BARREL_TIP_Z - 0.2) });
    }
    if (hero) {
      // Studded plates along the upper outer bevel near the root.
      const bf = facetFrame(sec(1, Z_ROOT), sec(1, Z_TIP), sec(2, Z_ROOT), [side * 30, 30, 0]);
      for (const zc of [6.0, -2.0]) {
        const [bx, bz] = onFacet(bf, lerp3(sec(1, zc), sec(2, zc), 0.5));
        plateIn(pa, bf, bx, 0, bz, 4, 1, 1, { color: 'BLACK' });
      }
      // Cooling sleeves on the barrels.
      for (const dy of [BARREL_DY, -BARREL_DY]) {
        for (let i = 0; i < 3; i++) {
          pa.addBar(hx, dy / PLATE, BARREL_TIP_Z + 1.3 + i * 0.5, 0.2, 0.33, { color: 'GUNMETAL', segments: 10 });
        }
      }
      // Greebles on the outer face: a studded plate and a vent.
      const p0 = sec(2, Z_ROOT);
      const p1 = sec(2, Z_TIP);
      const p2 = sec(3, Z_TIP);
      const outF: V3 = [side * 40, 0, 0];
      const ff = facetFrame(p0, p1, p2, outF);
      const [ax1, az1] = onFacet(ff, lerp3(lerp3(sec(2, 4), sec(3, 4), 0.5), sec(2, 4), 0));
      plateIn(pa, ff, ax1 + 1.0, 1, az1 - 0.6, 3, 1, 1, { color: 'BLACK' });
      const [ax2, az2] = onFacet(ff, lerp3(sec(2, -9), sec(3, -9), 0.5));
      const [gx, gy, gz] = fPos(ff, ax2, 1, az2);
      pa.addGrille(gx, gy, gz, 2.4, 0.9, { color: 'DARK_BLUISH_GRAY', rot: fRot(ff) });
    }

    if (!hero) continue;
    const pb = pa.build(`TalonProng_${side > 0 ? 'R' : 'L'}`);
    const pivot = new THREE.Group();
    pivot.name = `TalonProngPivot_${side > 0 ? 'R' : 'L'}`;
    const pivotPos = pa.toLocalPos(side * (X_IN + 1.6), 0, pivotZ);
    pivot.position.copy(pivotPos);
    pb.group.position.copy(pivotPos).negate();
    pivot.add(pb.group);
    prongPivots.push(pivot);
    prongBoxes.push(...pa.getPartBoxes());
  }

  // =============================================================================================
  // Build + handle
  // =============================================================================================
  const built = asm.build('BrickTalon');
  const root = built.group;
  for (const p of prongPivots) root.add(p);

  const conn = checkBoxesConnectivity([...asm.getPartBoxes(), ...prongBoxes], 0.28 * STUD_SCALE);
  if (!conn.connected) {
    console.warn(`[Talon] connectivity: ${conn.detachedCount} detached parts in ${conn.componentCount} groups`);
  }

  root.updateMatrixWorld(true);
  const box = new THREE.Box3().setFromObject(root);
  const sphere = box.getBoundingSphere(new THREE.Sphere());
  const boundingRadius = Number((sphere.radius + sphere.center.length()).toFixed(2));

  const muzzles = muzzleBase.map((m) => m.pos.clone());
  const pivotOf = (side: 1 | -1) => prongPivots[side > 0 ? 0 : 1];
  let flex = 0;

  return {
    id: 'talon',
    root,
    muzzles,
    torpedoMuzzles: [asm.toLocalPos(-2.4, portY, BLOCK_Z0 - 1.4), asm.toLocalPos(2.4, portY, BLOCK_Z0 - 1.4)],
    engineMeshes: built.engineMeshes,
    cockpitOffset: asm.toLocalPos(0, topY + 2.4, 8.8),
    boundingRadius,
    brickColors: [0x1b2128, 0x3e4042, 0x720e0f, 0x6c6e68],
    updateAnimation: (dt: number, time: number, state?: ShipAnimationState) => {
      const throttle = state?.throttle ?? 0.55;
      const boost = state?.boosting ? 1.5 : 1.0;
      const flicker = 1.0 + Math.sin(time * 19.0) * 0.05;
      (engineMat as THREE.MeshStandardMaterial).emissiveIntensity =
        ENGINE_BASE * (0.72 + throttle * 0.5) * boost * flicker;
      // Prongs ease apart in combat mode, and back together otherwise.
      const target = state?.combatMode ? 1 : 0;
      flex += (target - flex) * Math.min(1, dt * 4.0);
      if (prongPivots.length === 2) {
        for (const side of [1, -1] as const) {
          pivotOf(side).rotation.y = -side * FLEX_MAX * flex;
        }
      }
      // Keep the muzzles on the barrel tips while flexed.
      for (let i = 0; i < muzzleBase.length && prongPivots.length === 2; i++) {
        const mb = muzzleBase[i];
        const pv = pivotOf(mb.side);
        muzzles[i].copy(mb.pos).sub(pv.position).applyAxisAngle(new THREE.Vector3(0, 1, 0), pv.rotation.y).add(pv.position);
      }
      // Strips pulse; the stronger the flex, the hotter they run.
      const pulse = 0.5 + 0.5 * Math.sin(time * 2.1);
      (stripMat as THREE.MeshStandardMaterial).emissiveIntensity = STRIP_BASE * (0.55 + 0.45 * pulse + 0.35 * flex);
      (emberMat as THREE.MeshStandardMaterial).emissiveIntensity =
        EMBER_BASE * (0.5 + 0.5 * (0.5 + 0.5 * Math.sin(time * 2.1 - 1.3)));
    },
    dispose: () => {
      root.traverse((o) => {
        if (o instanceof THREE.Mesh) o.geometry.dispose();
      });
      stripMat.dispose();
      emberMat.dispose();
      engineMat.dispose();
    },
  };
}
