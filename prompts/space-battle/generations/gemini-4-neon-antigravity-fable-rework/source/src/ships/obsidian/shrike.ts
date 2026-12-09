/**
 * Shrike — Obsidian Armada swarm fighter.
 *
 * A thin kite-shaped shard of volcanic glass: sharp nose, widest just aft of mid-length, a
 * V-notched tail with a single ember engine sitting in the notch. The outer wing panels cant
 * down so the front view is a shallow inverted V. A faceted kite-pyramid spine ridge carries a
 * glowing chevron slit visor; ember cracks run along the wing facets and pulse slowly.
 *
 * Built in stud space (1 stud = 0.25 world units). Flat panels are layered polygon plates placed
 * in a local frame (body or canted outer wing) so facets, rims and ember seams line up; the
 * ridge and keel are true planar facets built from their corner points.
 */
import * as THREE from 'three';
import { BrickAssembler, type BrickPlacementOpts, type DetailLevel } from '../../bricks/BrickBuilder';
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

function makeFrame(ox: number, oyPlates: number, oz: number, q: THREE.Quaternion, m: 1 | -1): Frame {
  return { o: new THREE.Vector3(ox, oyPlates * PLATE, oz), q: q.clone(), m };
}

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
  asm.addPolygonPlate(
    gx,
    gy,
    gz,
    pts.map(([x, z]) => [x * f.m, z] as const),
    hPlates,
    { ...opts, rot: fRot(f) },
  );
}

/** Plate / tile axis-aligned in the frame, optionally yawed inside the frame plane. */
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
  yaw = 0,
): void {
  const [gx, gy, gz] = fPos(f, lx, lyPlates, lz);
  const local = yaw !== 0 ? new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), yaw * f.m) : undefined;
  asm.addBrick(gx, gy, gz, w, d, hPlates, { ...opts, rot: fRot(f, local) });
}

/** Row of edge tiles along segment a->b in a frame (tiles sit inboard of the edge line). */
function tileRow(
  asm: BrickAssembler,
  f: Frame,
  a: Pt,
  b: Pt,
  lyPlates: number,
  tileLen: number,
  width: number,
  inboard: number,
  opts: BrickPlacementOpts,
): void {
  const dx = b[0] - a[0];
  const dz = b[1] - a[1];
  const len = Math.hypot(dx, dz);
  const n = Math.max(1, Math.round(len / tileLen));
  const step = len / n;
  const ux = dx / len;
  const uz = dz / len;
  // Inboard normal (left of a->b in x/z).
  const nx = -uz * inboard;
  const nz = ux * inboard;
  const yaw = Math.atan2(dx, dz);
  for (let i = 0; i < n; i++) {
    const t = (i + 0.5) * step;
    plateIn(asm, f, a[0] + ux * t + nx, lyPlates, a[1] + uz * t + nz, width, step - 0.12, 1, opts, yaw);
  }
}

/** Quad around segment a->b, full width w0 at a and w1 at b. */
function strip(a: Pt, b: Pt, w0: number, w1 = w0): Pt[] {
  const da = b[0] - a[0];
  const db = b[1] - a[1];
  const len = Math.hypot(da, db) || 1;
  const na = -db / len;
  const nb = da / len;
  const h0 = Math.max(0.03, w0 * 0.5);
  const h1 = Math.max(0.03, w1 * 0.5);
  return [
    [a[0] + na * h0, a[1] + nb * h0],
    [b[0] + na * h1, b[1] + nb * h1],
    [b[0] - na * h1, b[1] - nb * h1],
    [a[0] - na * h0, a[1] - nb * h0],
  ];
}

/** Inset a convex polygon; `d` is one distance or one per edge (edge i = pts[i] -> pts[i+1]). */
function inset(pts: readonly Pt[], d: number | readonly number[]): Pt[] {
  const n = pts.length;
  let area = 0;
  for (let i = 0; i < n; i++) {
    const [a0, b0] = pts[i];
    const [a1, b1] = pts[(i + 1) % n];
    area += a0 * b1 - a1 * b0;
  }
  const s = area >= 0 ? 1 : -1;
  const lines: { pa: number; pb: number; ea: number; eb: number }[] = [];
  for (let i = 0; i < n; i++) {
    const [a0, b0] = pts[i];
    const [a1, b1] = pts[(i + 1) % n];
    const ea = a1 - a0;
    const eb = b1 - b0;
    const len = Math.hypot(ea, eb) || 1;
    const di = typeof d === 'number' ? d : d[i];
    lines.push({ pa: a0 + ((s * -eb) / len) * di, pb: b0 + ((s * ea) / len) * di, ea, eb });
  }
  const out: Pt[] = [];
  for (let i = 0; i < n; i++) {
    const l0 = lines[(i - 1 + n) % n];
    const l1 = lines[i];
    const den = l0.ea * l1.eb - l0.eb * l1.ea;
    if (Math.abs(den) < 1e-9) {
      out.push([l1.pa, l1.pb]);
      continue;
    }
    const t = ((l1.pa - l0.pa) * l1.eb - (l1.pb - l0.pb) * l1.ea) / den;
    out.push([l0.pa + t * l0.ea, l0.pb + t * l0.eb]);
  }
  return out;
}

function lerp3(a: V3, b: V3, t: number): V3 {
  return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
}

/**
 * Planar convex facet through 3D corner points (studs, y in studs). The plate's outer face lies on
 * the plane; it extrudes `hPlates` inward (away from `outside`, a point the facet faces toward).
 * `lift` raises the plate off the plane along the normal (studs) for trims laid on a facet.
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

/** Round bar between two points (studs, y in studs). */
function barBetween(asm: BrickAssembler, a: V3, b: V3, r: number, opts: BrickPlacementOpts, segments?: number): void {
  const A = new THREE.Vector3(...a);
  const dir = new THREE.Vector3(...b).sub(A);
  const len = dir.length();
  const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir.normalize());
  asm.addCylinder(A.x, A.y / PLATE, A.z, r, r, len / PLATE, { ...opts, rot: eulerOf(q), segments, studs: false });
}

// ---------------------------------------------------------------------------------------------
// Planform (studs, top view, nose toward -Z)
// ---------------------------------------------------------------------------------------------
const NOSE: Pt = [0, -19];
const TIP_X = 21.9;
const TIP_Z = 3.4;
const HINGE_X = 5.5;
const PRONG: Pt = [5.0, 19.0];
const NOTCH: Pt = [0, 10.4];
const CANT = THREE.MathUtils.degToRad(21);
/** Vertical offset of the body plane (plates) so the model is centred on the origin. */
const Y0 = 3.2;

const zLE = (x: number) => NOSE[1] + (x * (TIP_Z - NOSE[1])) / TIP_X;
const zTE = (x: number) => TIP_Z + ((TIP_X - x) * (PRONG[1] - TIP_Z)) / (TIP_X - PRONG[0]);
const H_LE = zLE(HINGE_X);
const H_TE = zTE(HINGE_X);
const PANEL_L = (TIP_X - HINGE_X) / Math.cos(CANT);
/** Leading / trailing edge z along the canted panel (u = distance from hinge in the panel plane). */
const uLE = (u: number) => H_LE + (u * (TIP_Z - H_LE)) / PANEL_L;
const uTE = (u: number) => H_TE + (u * (TIP_Z - H_TE)) / PANEL_L;

const EMBER_BASE = 1.35;
const ENGINE_BASE = 2.7;

export function buildShrike(detail: DetailLevel): ShipModelHandle {
  const hero = detail === 'hero';
  const asm = new BrickAssembler({
    studScale: STUD_SCALE,
    detail,
    seed: 4207,
    studSegments: hero ? 12 : 6,
  });

  // Unique glow materials so the pulse never leaks into other ships sharing the cache.
  const emberMatA = getBrickMaterial('TRANS_ORANGE', { emissive: EMBER_BASE, unique: true });
  const emberMatB = getBrickMaterial('TRANS_ORANGE', { emissive: EMBER_BASE, unique: true });
  const engineMat = getBrickMaterial('TRANS_ORANGE', { emissive: ENGINE_BASE, unique: true });
  const emberA: BrickPlacementOpts = {
    color: 'TRANS_ORANGE',
    materialOverride: emberMatA,
    materialKey: 'shrike_ember_a',
    studs: false,
  };
  const emberB: BrickPlacementOpts = {
    color: 'TRANS_ORANGE',
    materialOverride: emberMatB,
    materialKey: 'shrike_ember_b',
    studs: false,
  };

  const BLACK: BrickPlacementOpts = { color: 'BLACK', studs: false };
  const DBG: BrickPlacementOpts = { color: 'DARK_BLUISH_GRAY', studs: false };
  const RED: BrickPlacementOpts = { color: 'DARK_RED', studs: false };
  const VISOR: BrickPlacementOpts = { color: 'TRANS_ORANGE', emissive: 2.6, studs: false };

  const ident = new THREE.Quaternion();
  const zAxis = new THREE.Vector3(0, 0, 1);
  const bandBack = 2.7;
  const emberH = 0.55;

  // =============================================================================================
  // 1. Body (flat centre of the kite), both halves
  // =============================================================================================
  const bodyHalf: Pt[] = [NOSE, [HINGE_X, H_LE], [HINGE_X, H_TE], PRONG, NOTCH];
  const bodyBand: Pt[] = [NOSE, [HINGE_X, H_LE], [HINGE_X, H_LE + bandBack], [0, NOSE[1] + 2.5]];
  const bodyTop: Pt[] = [[0, NOSE[1] + 2.5], [HINGE_X, H_LE + bandBack], [HINGE_X, H_TE], PRONG, NOTCH];

  for (const m of [1, -1] as const) {
    const f = makeFrame(0, Y0, 0, ident, m);
    // Core: dark bluish gray, shows as the lighter rim on trailing edges top and bottom.
    poly(asm, f, 0, bodyHalf, 1, DBG);
    // Red leading-edge chevron armour at the nose.
    poly(asm, f, 1, inset(bodyBand, [0, 0.15, 0.05, 0]), 1, RED);
    // Black top facet with rims exposed at the trailing edge and notch.
    poly(asm, f, 1, inset(bodyTop, [0.05, 0.35, 0.7, 0.6, 0]), 1, BLACK);
    // Belly: the gray core stays visible as a wide border; a black inner plate sits inside it.
    poly(asm, f, -1, inset(bodyHalf, [1.4, 0.9, 0.2, 1.3, 0]), 1, BLACK);
    // Dashed ember line along the wing hinge.
    const h0 = H_LE + bandBack + 0.3;
    const h1 = H_TE - 0.8;
    for (const [t0, t1] of [[0, 0.3], [0.34, 0.64], [0.68, 1]] as const) {
      const za = h0 + (h1 - h0) * t0;
      const zb = h0 + (h1 - h0) * t1;
      poly(asm, f, 1.0, strip([HINGE_X - 0.18, za], [HINGE_X - 0.18, zb], hero ? 0.24 : 0.4), emberH, emberA);
    }

    if (hero) {
      // Exposed-stud armour patches by the tail, mid-body grilles.
      plateIn(asm, f, 3.1, 2, 12.6, 2, 5, 1, { color: 'DARK_BLUISH_GRAY' });
      plateIn(asm, f, 3.6, 2, 6.6, 2, 3, 1, { color: 'BLACK' });
      plateIn(asm, f, 4.4, 2, -6.4, 1, 3, 1, { color: 'BLACK' });
      const [gx, gy, gz] = fPos(f, 3.6, 2, 2.0);
      asm.addGrille(gx, gy, gz, 1.6, 3.2, { color: 'GUNMETAL' });
      // Belly vents.
      const [vx, vy, vz] = fPos(f, 3.4, -1.0, 4.0);
      asm.addGrille(vx, vy, vz, 1.6, 4.0, { color: 'GUNMETAL', rot: [Math.PI, 0, 0] });
      // Trailing edge tiles on the prong.
      tileRow(asm, f, [HINGE_X - 0.1, H_TE - 4.2], [PRONG[0] - 0.05, PRONG[1] - 0.45], 1, 2, 0.8, 0.45, DBG);
    }
  }

  // =============================================================================================
  // 2. Canted outer wing panels (triangles from the hinge out to the tip)
  // =============================================================================================
  for (const side of [1, -1] as const) {
    const q = new THREE.Quaternion().setFromAxisAngle(zAxis, -side * CANT);
    const f = makeFrame(side * HINGE_X, Y0, 0, q, side);
    const R0: Pt = [0, H_LE];
    const T: Pt = [PANEL_L, TIP_Z];
    const R3: Pt = [0, H_TE];

    // Core triangle (gray rim). Underneath, a wide gray border frames a black inner plate so the
    // wing still reads against space from below.
    poly(asm, f, 0, [R0, T, R3], 1, DBG);
    poly(asm, f, -1, inset([[0, H_LE + 1.2], [PANEL_L - 3.2, TIP_Z], [0, H_TE - 1.2]], [1.5, 1.7, 0.4]), 1, BLACK);

    // Cut-glass top: three planar facets (front bevel, raised table, rear bevel) meeting at the
    // tip, with ember cracks along the two creases. Each facet catches light at its own angle.
    const W = (u: number, ly: number, z: number): V3 => {
      const [x, y, zz] = fPos(f, u, ly, z);
      return [x, y * PLATE, zz];
    };
    const TH = 2.2; // crease height above the core top (plates)
    const S1z = -2.0;
    const S2z = 8.4;
    const R0w = W(0, 1, H_LE);
    const Tw = W(PANEL_L - 0.4, 1, TIP_Z);
    const R3w = W(0, 1, H_TE);
    const S1w = W(0, 1 + TH, S1z);
    const S2w = W(0, 1 + TH, S2z);
    const up = (u: number, z: number): V3 => W(u, 40, z);
    const plane = (o: V3, pa: V3, pb: V3) => (a: number, b: number): V3 => [
      o[0] + a * (pa[0] - o[0]) + b * (pb[0] - o[0]),
      o[1] + a * (pa[1] - o[1]) + b * (pb[1] - o[1]),
      o[2] + a * (pa[2] - o[2]) + b * (pb[2] - o[2]),
    ];
    const P = plane(R0w, Tw, S1w);
    const Q = plane(S1w, Tw, S2w);
    const R = plane(R3w, Tw, S2w);
    const upF = up(5, -6);
    const upT = up(5, 3);
    const upR = up(5, 12);

    // Front bevel: red leading-edge armour tapering to the tip, black glass behind it.
    facet(asm, [P(0, 0), Tw, P(0, 0.3)], upF, 1, RED);
    facet(asm, [P(0, 0.32), Tw, P(0, 0.95)], upF, 1, BLACK);
    // Table facet with a stepped armour plate near the root.
    facet(asm, [Q(0, 0.05), Tw, Q(0, 0.95)], upT, 1, BLACK);
    facet(asm, [Q(0, 0.22), Q(0.48, 0.12), Q(0.48, 0.4), Q(0, 0.78)], upT, 1, BLACK, PLATE);
    // Rear bevel: inset from the trailing edge so the gray core shows as an outline.
    const teF = hero ? 0.17 : 0.12;
    facet(asm, [R(0, teF), Tw, R(0, 0.95)], upR, 1, BLACK);
    // Ember cracks along the creases.
    const er = hero ? 0.11 : 0.22;
    barBetween(asm, lerp3(S1w, Tw, 0.03), lerp3(S1w, Tw, 0.93), er, emberB, hero ? 6 : 4);
    barBetween(asm, lerp3(S2w, Tw, 0.03), lerp3(S2w, Tw, 0.93), er, emberB, hero ? 6 : 4);
    // Root end cap closes the raised facets where they meet the body.
    facet(
      asm,
      [W(0, 0, H_LE + 0.2), W(0, 1, H_LE + 0.2), W(0, 1 + TH, S1z), W(0, 1 + TH, S2z), W(0, 1, H_TE - 0.2), W(0, 0, H_TE - 0.2)],
      W(-5, 1, 3),
      1,
      BLACK,
    );
    const bU = PANEL_L - 2.0;

    // Gunmetal wingtip claw.
    poly(
      asm,
      f,
      0.4,
      [[PANEL_L - 2.8, uLE(PANEL_L - 2.8) + 0.25], [PANEL_L + 0.5, TIP_Z], [PANEL_L - 2.8, uTE(PANEL_L - 2.8) - 0.25]],
      1.2,
      DBG,
    );

    if (hero) {
      // Dark gray trailing-edge tiles: a crisp lighter outline on the dark wing.
      tileRow(asm, f, [0.3, H_TE - 0.05], [bU - 0.6, uTE(bU - 0.6)], 1, 2.2, 0.85, 0.6, DBG);
      // Studded plates and a grille seated on the facets.
      const rf = facetFrame(R3w, Tw, S2w, upR);
      const [rx, rz] = onFacet(rf, R(0.12, 0.55));
      plateIn(asm, rf, rx, 0, rz, 4, 2, 1, { color: 'DARK_BLUISH_GRAY' });
      const [gx2, gz2] = onFacet(rf, R(0.4, 0.42));
      const [gx, gy, gz] = fPos(rf, gx2, 0, gz2);
      asm.addGrille(gx, gy, gz, 2.6, 1.2, { color: 'GUNMETAL', rot: fRot(rf) });
      const pf = facetFrame(R0w, Tw, S1w, upF);
      const [px, pz] = onFacet(pf, P(0.1, 0.62));
      plateIn(asm, pf, px, 0, pz, 3, 1, 1, { color: 'BLACK' });
      const qf = facetFrame(S1w, Tw, S2w, upT);
      const [qx, qz] = onFacet(qf, Q(0.08, 0.5));
      plateIn(asm, qf, qx, 1, qz, 2, 2, 1, { color: 'BLACK' });
      const [hx, hy, hz] = fPos(f, 4.0, -1.0, 7.0);
      asm.addGrille(hx, hy, hz, 1.4, 3.0, { color: 'GUNMETAL', rot: fRot(f, new THREE.Quaternion().setFromAxisAngle(zAxis, Math.PI)) });
    }
  }

  // =============================================================================================
  // 3. Faceted kite-pyramid spine ridge with chevron slit visor
  // =============================================================================================
  const top = Y0 + 2; // body top surface (plates)
  const yT = top * PLATE; // in studs
  const RF: V3 = [0, yT, -16.2];
  const RS: V3 = [3.9, yT, -1.0];
  const RSL: V3 = [-3.9, yT, -1.0];
  const RP: V3 = [0, yT + 4.3, -2.6];
  const RB: V3 = [0, yT + 1.7, 9.6];
  const inside: V3 = [0, yT - 2, -1];
  const outsideOf = (a: V3, b: V3, c: V3): V3 => {
    const cx = (a[0] + b[0] + c[0]) / 3;
    const cy = (a[1] + b[1] + c[1]) / 3;
    const cz = (a[2] + b[2] + c[2]) / 3;
    return [cx * 2 - inside[0], cy * 2 - inside[1], cz * 2 - inside[2]];
  };
  const ridgeFacets: [V3, V3, V3, BrickPlacementOpts][] = [
    [RF, RS, RP, BLACK],
    [RF, RSL, RP, BLACK],
    [RS, RB, RP, BLACK],
    [RSL, RB, RP, BLACK],
  ];
  for (const [a, b, c, o] of ridgeFacets) {
    facet(asm, [a, b, c], outsideOf(a, b, c), 2.5, o);
  }
  // Gray crest edges so the ridge reads as a crisp spine from above and in profile.
  barBetween(asm, lerp3(RF, RP, 0.06), RP, 0.22, DBG, hero ? 8 : 5);
  barBetween(asm, RP, lerp3(RP, RB, 0.96), 0.22, DBG, hero ? 8 : 5);
  // Gray trims along the ridge's front base edges outline the pyramid against the dark body.
  for (const s of [RS, RSL]) {
    barBetween(asm, lerp3(RF, s, 0.05), lerp3(RF, s, 0.97), 0.18, DBG, hero ? 8 : 5);
  }
  // Red armour on the rear facets (lower half).
  for (const s of [RS, RSL]) {
    const p0 = lerp3(s, RB, 0.08);
    const p1 = lerp3(s, RB, 0.7);
    const p2 = lerp3(lerp3(RP, RB, 0.7), p1, 0.45);
    const p3 = lerp3(lerp3(s, RP, 0.45), p0, 0.15);
    facet(asm, [p0, p1, p2, p3], outsideOf(s, RB, RP), 0.6, RED, 0.12);
    if (hero) {
      // Small vent seated on the rear facet above the red armour.
      const ff = facetFrame(s, RB, RP, outsideOf(s, RB, RP));
      const [vx, vz] = onFacet(ff, lerp3(lerp3(s, RP, 0.62), lerp3(RB, RP, 0.62), 0.3));
      const [gx, gy, gz] = fPos(ff, vx, 0, vz);
      asm.addGrille(gx, gy, gz, 2.4, 1.0, { color: 'DARK_BLUISH_GRAY', rot: fRot(ff) });
    }
  }
  // Chevron slit visor across the two front facets just below the peak.
  for (const s of [RS, RSL]) {
    const a = lerp3(RF, RP, 0.66);
    const b = lerp3(lerp3(s, RP, 0.66), a, 0.08);
    const a2 = lerp3(RF, RP, 0.62);
    const b2 = lerp3(lerp3(s, RP, 0.62), a2, 0.08);
    facet(asm, [a, b, b2, a2], outsideOf(RF, s, RP), 0.5, VISOR, 0.06);
  }

  // =============================================================================================
  // 4. Ventral keel (smaller inverted kite pyramid) with the missile port in its prow
  // =============================================================================================
  const yB = (Y0 - 1) * PLATE; // belly bottom (studs)
  const KF: V3 = [0, yB, -12.5];
  const KS: V3 = [2.5, yB, -3.0];
  const KSL: V3 = [-2.5, yB, -3.0];
  const KP: V3 = [0, yB - 2.1, -4.2];
  const KB: V3 = [0, yB, 8.0];
  const kInside: V3 = [0, yB + 2, -3];
  const kOut = (a: V3, b: V3, c: V3): V3 => {
    const cx = (a[0] + b[0] + c[0]) / 3;
    const cy = (a[1] + b[1] + c[1]) / 3;
    const cz = (a[2] + b[2] + c[2]) / 3;
    return [cx * 2 - kInside[0], cy * 2 - kInside[1], cz * 2 - kInside[2]];
  };
  for (const [a, b, c] of [
    [KF, KS, KP],
    [KF, KSL, KP],
    [KS, KB, KP],
    [KSL, KB, KP],
  ] as const) {
    facet(asm, [a, b, c], kOut(a, b, c), 2.0, DBG);
  }
  barBetween(asm, KP, lerp3(KP, KB, 0.94), 0.2, RED, hero ? 8 : 5);
  barBetween(asm, lerp3(KF, KP, 0.1), KP, 0.2, RED, hero ? 8 : 5);
  // Missile port: red collar + black bore facing forward from the keel prow.
  const portY = (yB - 1.0) / PLATE;
  asm.addBar(0, portY, -9.0, 2.6, 0.62, { color: 'DARK_RED', segments: hero ? 12 : 8 });
  asm.addBar(0, portY, -10.35, 0.3, 0.42, { color: 'BLACK', segments: hero ? 12 : 8 });
  if (hero) {
    // Ordnance rails along the keel flanks.
    for (const m of [1, -1] as const) {
      asm.addBar(m * 1.5, (yB - 0.35) / PLATE, 1.5, 6.0, 0.22, { color: 'GUNMETAL', segments: 8 });
      asm.addBar(m * 1.5, (yB - 0.35) / PLATE, -1.7, 0.5, 0.34, { color: 'DARK_RED', segments: 8 });
    }
  }

  // =============================================================================================
  // 5. Engine in the tail notch (cowl rises out of the ridge)
  // =============================================================================================
  const engY = Y0 + 2.6;
  asm.addTaperedWedge(0, Y0 - 1.0, 9.6, 5.0, 3.0, 8.2, 6.0, 5.0, { color: 'GUNMETAL', yFrontOffsetPlates: 1.0 });
  asm.addEngineNozzle(0, engY, 11.6, 2.1, 1.75, 6.0, {
    outerColor: 'BLACK',
    coreColor: 'TRANS_ORANGE',
    coreMaterialOverride: engineMat,
    coreMaterialKey: 'shrike_engine',
    ribs: 3,
    segments: hero ? 20 : 10,
  });
  // Red heat ring at the cowl joint.
  asm.addBar(0, engY, 12.0, 0.5, 2.25, { color: 'DARK_RED', segments: hero ? 16 : 8 });
  if (hero) {
    asm.addGrille(0, Y0 + 7.2, 10.2, 2.0, 1.6, { color: 'DARK_BLUISH_GRAY' });
    asm.addPlate(0, Y0 + 7.2, 8.4, 2, 2, { color: 'GUNMETAL' });
  }

  // =============================================================================================
  // 6. Twin cannons under the leading edges near the centre
  // =============================================================================================
  const cannonX = 3.5;
  const cannonY = Y0 - 2.2;
  for (const m of [1, -1] as const) {
    asm.addTaperedWedge(m * cannonX, Y0 - 3.2, -11.4, 1.9, 1.3, 2.3, 1.7, 6.4, { color: 'GUNMETAL', yFrontOffsetPlates: 0.3 });
    asm.addBar(m * cannonX, cannonY, -16.4, 4.2, 0.3, { color: 'DARK_BLUISH_GRAY', segments: hero ? 12 : 6 });
    asm.addBar(m * cannonX, cannonY, -18.3, 1.0, 0.42, { color: 'GUNMETAL', segments: hero ? 12 : 6 });
    if (hero) {
      // Red cooling collar, slotted sleeve and a feed housing behind the barrel.
      asm.addBar(m * cannonX, cannonY, -15.0, 0.4, 0.44, { color: 'DARK_RED', segments: 12 });
      for (let i = 0; i < 3; i++) {
        asm.addBar(m * cannonX, cannonY, -17.4 + i * 0.55, 0.22, 0.38, { color: 'GUNMETAL', segments: 12 });
      }
      asm.addGrille(m * cannonX, Y0 - 3.2, -9.6, 1.2, 1.6, { color: 'DARK_BLUISH_GRAY', rot: [Math.PI, 0, 0] });
    }
  }

  // =============================================================================================
  // Build + handle
  // =============================================================================================
  const conn = asm.checkConnectivity();
  if (!conn.connected) {
    console.warn(`[Shrike] connectivity: ${conn.detachedCount} detached parts in ${conn.componentCount} groups`);
  }
  const built = asm.build('BrickShrike');
  const root = built.group;
  root.updateMatrixWorld(true);
  const box = new THREE.Box3().setFromObject(root);
  const sphere = box.getBoundingSphere(new THREE.Sphere());
  const boundingRadius = Number((sphere.radius + sphere.center.length()).toFixed(2));

  return {
    id: 'shrike',
    root,
    muzzles: [asm.toLocalPos(-cannonX, cannonY, -18.8), asm.toLocalPos(cannonX, cannonY, -18.8)],
    torpedoMuzzles: [asm.toLocalPos(0, portY, -10.6)],
    engineMeshes: built.engineMeshes,
    cockpitOffset: asm.toLocalPos(0, top + 6.5, -6.5),
    boundingRadius,
    brickColors: [0x1b2128, 0x6c6e68, 0x720e0f, 0x3e4042],
    updateAnimation: (_dt: number, time: number, state?: ShipAnimationState) => {
      const throttle = state?.throttle ?? 0.55;
      const boost = state?.boosting ? 1.5 : 1.0;
      const flicker = 1.0 + Math.sin(time * 17.0) * 0.05;
      (engineMat as THREE.MeshStandardMaterial).emissiveIntensity =
        ENGINE_BASE * (0.72 + throttle * 0.5) * boost * flicker;
      // Slow ember pulse; the wing seams trail the hinge lines so the glow seems to flow outward.
      const a = 0.5 + 0.5 * Math.sin(time * 1.35);
      const b = 0.5 + 0.5 * Math.sin(time * 1.35 - 1.1);
      (emberMatA as THREE.MeshStandardMaterial).emissiveIntensity = EMBER_BASE * (0.4 + 0.8 * a);
      (emberMatB as THREE.MeshStandardMaterial).emissiveIntensity = EMBER_BASE * (0.4 + 0.8 * b);
    },
    dispose: () => {
      root.traverse((o) => {
        if (o instanceof THREE.Mesh) o.geometry.dispose();
      });
      emberMatA.dispose();
      emberMatB.dispose();
      engineMat.dispose();
    },
  };
}
