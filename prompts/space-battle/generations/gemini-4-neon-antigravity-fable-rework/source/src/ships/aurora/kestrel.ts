/**
 * Kestrel: Aurora Fleet hero interceptor.
 *
 * Slender needle-nosed fuselage, teardrop bubble canopy, forward-swept anhedral wings with
 * wingtip cannon pods, a tall swept dorsal fin with a live rudder, nose canards and two
 * tail nacelles. Built entirely from brick primitives at fighter scale (1 stud = 0.25 u).
 *
 * Axes: +Y up, -Z nose, +X starboard. Brick coordinates: x/z in studs, y in plates.
 */
import * as THREE from 'three';
import { BRICK_PLATE_HEIGHT, getBrickHex, type BrickColorName } from '../../bricks/BrickPalette';
import { getBrickMaterial } from '../../bricks/BrickMaterials';
import {
  BrickAssembler,
  checkBoxesConnectivity,
  type BrickPlacementOpts,
  type DetailLevel,
} from '../../bricks/BrickBuilder';
import type { ShipAnimationState, ShipModelHandle } from '../../types';

const STUD = 0.25;
const PH = BRICK_PLATE_HEIGHT; // studs per plate
const HALF_PI = Math.PI * 0.5;
const SHIFT_Y = -0.3; // world units

type Rot = [number, number, number];
type Pt = readonly [number, number];

// ---------------------------------------------------------------------------
// Rigid placement frame: lets a whole sub-structure (a wing) be built in its own
// local axes and land in the shared assembler as one rigid, rotated piece.
// ---------------------------------------------------------------------------
class Frame {
  private readonly origin: THREE.Vector3;
  private readonly quat: THREE.Quaternion;

  constructor(gx: number, gyPlates: number, gz: number, quat: THREE.Quaternion) {
    this.origin = new THREE.Vector3(gx, gyPlates * PH, gz);
    this.quat = quat.clone();
  }

  /** Local (studs, plates, studs) -> assembler (studs, plates, studs). */
  pos(x: number, yPlates: number, z: number): [number, number, number] {
    const v = new THREE.Vector3(x, yPlates * PH, z).applyQuaternion(this.quat).add(this.origin);
    return [v.x, v.y / PH, v.z];
  }

  rot(local?: Rot): Rot {
    const q = this.quat.clone();
    if (local) q.multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(local[0], local[1], local[2], 'YXZ')));
    const e = new THREE.Euler().setFromQuaternion(q, 'YXZ');
    return [e.x, e.y, e.z];
  }
}

// ---------------------------------------------------------------------------
// Fuselage loft: stations (z, half-width, bottom, top) joined by tapered wedges.
// ---------------------------------------------------------------------------
interface Station {
  z: number;
  hw: number;
  bot: number;
  top: number;
}

const STATIONS: Station[] = [
  { z: -27.0, hw: 0.36, bot: -1.0, top: 0.9 },
  { z: -22.0, hw: 0.95, bot: -2.2, top: 2.0 },
  { z: -17.0, hw: 1.6, bot: -3.3, top: 3.1 },
  { z: -12.0, hw: 2.3, bot: -4.5, top: 4.1 },
  { z: -6.0, hw: 2.85, bot: -5.3, top: 4.8 },
  { z: -1.0, hw: 3.0, bot: -5.6, top: 5.0 },
  { z: 16.0, hw: 3.0, bot: -5.6, top: 5.0 },
  { z: 21.0, hw: 2.8, bot: -5.2, top: 4.6 },
  { z: 24.5, hw: 2.3, bot: -4.2, top: 3.8 },
];

function stationAt(z: number): Station {
  const s = STATIONS;
  if (z <= s[0].z) return s[0];
  for (let i = 0; i < s.length - 1; i++) {
    const a = s[i];
    const b = s[i + 1];
    if (z <= b.z) {
      const t = (z - a.z) / (b.z - a.z);
      return {
        z,
        hw: a.hw + (b.hw - a.hw) * t,
        bot: a.bot + (b.bot - a.bot) * t,
        top: a.top + (b.top - a.top) * t,
      };
    }
  }
  return s[s.length - 1];
}

interface BandSpec {
  y0: number;
  y1: number;
  hw: number;
}

/** Loft a strip between zFront and zBack, split at fuselage stations so it follows the hull. */
function loft(
  asm: BrickAssembler,
  zFront: number,
  zBack: number,
  f: (s: Station) => BandSpec,
  opts: BrickPlacementOpts,
  xOff = 0,
): void {
  const cuts = [zFront, ...STATIONS.map((s) => s.z).filter((z) => z > zFront + 0.05 && z < zBack - 0.05), zBack];
  for (let i = 0; i < cuts.length - 1; i++) {
    const a = cuts[i];
    const b = cuts[i + 1];
    const F = f(stationAt(a));
    const B = f(stationAt(b));
    asm.addTaperedWedge(xOff, B.y0, (a + b) * 0.5, B.hw * 2, F.hw * 2, B.y1 - B.y0, F.y1 - F.y0, b - a, {
      ...opts,
      yFrontOffsetPlates: F.y0 - B.y0,
    });
  }
}

// ---------------------------------------------------------------------------
// Engines + misc helpers
// ---------------------------------------------------------------------------
function modulateEngines(meshes: THREE.Mesh[], base: number, time: number, state?: ShipAnimationState): void {
  const throttle = state?.throttle ?? 0.55;
  const boost = state?.boosting ? 1.5 : 1.0;
  const pulse = 1.0 + Math.sin(time * 17) * 0.05;
  const intensity = base * (0.75 + throttle * 0.5) * boost * pulse;
  for (const mesh of meshes) {
    const mat = mesh.material;
    if (mat instanceof THREE.MeshStandardMaterial) mat.emissiveIntensity = intensity;
  }
}

function measureRadius(root: THREE.Object3D): number {
  root.updateMatrixWorld(true);
  const inv = new THREE.Matrix4().copy(root.matrixWorld).invert();
  const v = new THREE.Vector3();
  let r2 = 0;
  root.traverse((o) => {
    const m = o as THREE.Mesh;
    if (!m.isMesh) return;
    const pos = m.geometry.attributes.position;
    const mtx = new THREE.Matrix4().multiplyMatrices(inv, m.matrixWorld);
    for (let i = 0; i < pos.count; i++) {
      v.fromBufferAttribute(pos, i).applyMatrix4(mtx);
      r2 = Math.max(r2, v.lengthSq());
    }
  });
  return Math.sqrt(r2);
}

const clamp = (v: number, lo: number, hi: number): number => Math.min(hi, Math.max(lo, v));

// ---------------------------------------------------------------------------
// Builder
// ---------------------------------------------------------------------------
export function buildKestrel(detail: DetailLevel): ShipModelHandle {
  const hero = detail === 'hero';
  const asm = new BrickAssembler({ studScale: STUD, detail, seed: 4242, studSegments: hero ? 12 : 6 });
  const engineMat = getBrickMaterial('TRANS_LIGHT_BLUE', { emissive: 2.6, unique: hero });

  const WHITE: BrickPlacementOpts = { color: 'WHITE', studs: false };
  const LBG: BrickPlacementOpts = { color: 'LIGHT_BLUISH_GRAY', studs: false };
  const DBG: BrickPlacementOpts = { color: 'DARK_BLUISH_GRAY', studs: false };
  const TURQ: BrickPlacementOpts = { color: 'DARK_TURQUOISE', studs: false };
  const ORANGE: BrickPlacementOpts = { color: 'ORANGE', studs: false };
  const GUN: BrickPlacementOpts = { color: 'GUNMETAL', studs: false };
  const SILVER: BrickPlacementOpts = { color: hero ? 'FLAT_SILVER' : 'LIGHT_BLUISH_GRAY', studs: false };
  const BLACK: BrickPlacementOpts = { color: 'BLACK', studs: false };
  const GLASS: BrickPlacementOpts = { color: 'TRANS_LIGHT_BLUE', studs: false };

  // ===== Fuselage: five lofted bands give a rounded, stepped cross-section =====
  const bands: Array<{ f0: number; f1: number; inset: (hw: number) => number; color: BrickColorName }> = [
    { f0: 0.0, f1: 0.17, inset: (hw) => Math.min(0.95, hw * 0.34), color: 'LIGHT_BLUISH_GRAY' },
    { f0: 0.17, f1: 0.31, inset: (hw) => Math.min(0.38, hw * 0.14), color: 'LIGHT_BLUISH_GRAY' },
    { f0: 0.31, f1: 0.69, inset: () => 0, color: 'WHITE' },
    { f0: 0.69, f1: 0.84, inset: (hw) => Math.min(0.38, hw * 0.14), color: 'WHITE' },
    { f0: 0.84, f1: 1.0, inset: (hw) => Math.min(0.95, hw * 0.34), color: 'WHITE' },
  ];
  const zNose = STATIONS[0].z;
  const zTail = STATIONS[STATIONS.length - 1].z;
  for (const b of bands) {
    loft(
      asm,
      zNose,
      zTail,
      (s) => {
        const H = s.top - s.bot;
        return { y0: s.bot + H * b.f0, y1: s.bot + H * b.f1, hw: s.hw - b.inset(s.hw) };
      },
      { color: b.color, studs: false },
    );
  }

  // Turquoise spine stripe: nose tip -> canopy, then canopy -> fin leading edge.
  const spine = (s: Station): BandSpec => ({ y0: s.top, y1: s.top + 0.45, hw: 0.55 });
  loft(asm, -26.6, -12.2, spine, TURQ);
  loft(asm, -2.6, 11.4, spine, TURQ);

  // Cheat line along the upper chine: turquoise sweep forward, a dark panel line aft.
  const chine = (s: Station): BandSpec => {
    const H = s.top - s.bot;
    const yc = s.bot + H * 0.69;
    return { y0: yc - 0.18, y1: yc + 0.18, hw: s.hw + 0.05 };
  };
  loft(asm, -24.5, -4.0, chine, TURQ);
  if (hero) loft(asm, -3.6, 22.0, chine, DBG);

  // Needle probe at the nose tip.
  const noseY = (STATIONS[0].bot + STATIONS[0].top) * 0.5;
  asm.addCylinder(0, noseY, -26.6, 0.34, 0.3, 1.2 / PH, { ...LBG, rot: [-HALF_PI, 0, 0] });
  asm.addCylinder(0, noseY, -27.4, 0.17, 0.08, 1.3 / PH, { ...SILVER, rot: [-HALF_PI, 0, 0] });

  // Tail cap between the nacelles.
  // Tail cone between the nacelles with a grey collar and a vented top.
  const tail = stationAt(zTail);
  const tailY = (tail.bot + tail.top) * 0.5;
  asm.addTaperedWedge(0, tail.bot + 1.4, zTail + 0.7, 3.6, 2.0, 5.2, 2.6, 1.6, {
    ...WHITE,
    yFrontOffsetPlates: 1.2,
    rot: [0, Math.PI, 0],
  });
  asm.addCylinder(0, tailY + 0.4, zTail + 1.3, 0.55, 0.3, 0.9 / PH, { ...DBG, rot: [HALF_PI, 0, 0], segments: hero ? 12 : 6 });
  if (hero) asm.addGrille(0, tail.top - 0.6, zTail - 1.6, 1.6, 1.6, { color: 'DARK_BLUISH_GRAY' });
  // Chin fairing with two forward torpedo tubes.
  loft(asm, -17.6, -7.0, (s) => ({ y0: s.bot - 1.7, y1: s.bot + 0.4, hw: Math.min(1.5, s.hw * 0.72) }), LBG);
  const chin = stationAt(-17.6);
  const tubeY = chin.bot - 0.75;
  for (const side of [-1, 1] as const) {
    asm.addTurbineIntake(side * 0.72, tubeY, -17.0, 0.46, 0.44, 3.0, {
      outerColor: 'DARK_BLUISH_GRAY',
      boreColor: 'BLACK',
      vaneColor: 'GUNMETAL',
      vanes: 0,
      segments: hero ? 12 : 8,
    });
  }

  // ===== Teardrop canopy =====
  const canZ = -9.6; // widest section
  const canR = 1.85;
  const canFront = 2.8;
  const canBack = 7.5;
  const canY = stationAt(canZ).top + 0.25;
  // Dark cockpit tub under the glass, tapered to stay inside the teardrop.
  const canRadius = (z: number): number => {
    if (z <= canZ) {
      const d = (canZ - z) / canFront;
      return canR * Math.sqrt(Math.max(0, 1 - d * d));
    }
    return canR + (0.32 - canR) * ((z - canZ) / canBack);
  };
  const tubZ = [-11.9, -11.0, -10.2, -9.0, -7.0, -5.0, -3.4];
  for (let i = 0; i < tubZ.length - 1; i++) {
    const a = tubZ[i];
    const b = tubZ[i + 1];
    const F = stationAt(a);
    const B = stationAt(b);
    const wF = 2 * clamp(canRadius(a) - 0.35, 0.15, 1.3);
    const wB = 2 * clamp(canRadius(b) - 0.35, 0.15, 1.3);
    asm.addTaperedWedge(0, B.top, (a + b) * 0.5, wB, wF, 0.5, 0.5, b - a, { ...BLACK, yFrontOffsetPlates: F.top - B.top });
  }
  asm.addDome(0, canY, canZ, canR, canFront, { ...GLASS, rot: [-HALF_PI, 0, 0], segments: hero ? 20 : 10, rings: hero ? 7 : 4 });
  asm.addCylinder(0, canY, canZ, canR, 0.32, canBack / PH, { ...GLASS, rot: [HALF_PI, 0, 0], segments: hero ? 20 : 10 });
  // White frame: centre rail + an arch at the widest section.
  const canopyTop = (z: number): number => {
    if (z <= canZ) {
      const d = (canZ - z) / canFront;
      return canY + (canR * Math.sqrt(Math.max(0, 1 - d * d))) / PH;
    }
    const t = (z - canZ) / canBack;
    return canY + (canR + (0.32 - canR) * t) / PH;
  };
  const railZ = [-12.1, -11.2, -10.3, canZ, -6.0, -2.6];
  for (let i = 0; i < railZ.length - 1; i++) {
    strut(asm, [0, canopyTop(railZ[i]) + 0.1, railZ[i]], [0, canopyTop(railZ[i + 1]) + 0.1, railZ[i + 1]], 0.3, WHITE);
  }
  const archN = hero ? 6 : 4;
  for (let i = 0; i < archN; i++) {
    const a0 = (i / archN) * Math.PI;
    const a1 = ((i + 1) / archN) * Math.PI;
    const r = canR + 0.06;
    strut(
      asm,
      [Math.cos(a0) * r, canY + (Math.sin(a0) * r) / PH, canZ],
      [Math.cos(a1) * r, canY + (Math.sin(a1) * r) / PH, canZ],
      0.28,
      WHITE,
    );
  }
  if (hero) {
    // Pilot: seat back + helmet + glowing console.
    asm.addBrick(0, canY + 0.2, -7.9, 1.3, 0.6, 4, DBG);
    asm.addDome(0, canY + 1.4, -8.7, 0.6, 0.62, { ...WHITE, fullSphere: true, segments: 10, rings: 4 });
    asm.addSingleStud(0, canY + 0.4, -11.2, {
      color: 'TRANS_LIGHT_BLUE',
      materialOverride: engineMat,
      materialKey: 'kestrel_engine',
      isEngine: true,
      radius: 0.22,
    });
  }

  // ===== Hull detail =====
  if (hero) {
    const top = stationAt(4).top;
    for (const side of [-1, 1] as const) {
      asm.addGrille(side * 1.3, top, -0.4, 1.0, 2.4, { color: 'DARK_BLUISH_GRAY' });
      asm.addTile(side * 1.3, top, 3.4, 1.0, 3.6, LBG);
      asm.addPlate(side * 1.3, top, 7.6, 1, 3, { color: 'LIGHT_BLUISH_GRAY' });
      // Side panels and vents on the flat mid-band.
      asm.addBrick(side * 3.06, -2.0, 1.0, 0.2, 7.0, 3, LBG);
      for (let k = 0; k < 3; k++) {
        asm.addBrick(side * 3.06, -1.6 + k * 0.9, 6.2, 0.2, 2.2, 0.5, DBG);
      }
      // Nose side sensor strip.
      asm.addBrick(side * (stationAt(-18).hw + 0.02), -0.4, -18.5, 0.16, 3.2, 0.8, DBG);
    }
    // Belly keel panels, hatches and a ventral blade antenna.
    asm.addTile(0, -5.85, -0.5, 1.8, 6, DBG, 0.25);
    asm.addTile(0, -5.85, 8.5, 1.8, 6, DBG, 0.25);
    for (const side of [-1, 1] as const) {
      asm.addTile(side * 1.55, -5.85, 3.6, 0.9, 3.0, LBG, 0.25);
      asm.addTile(side * 1.55, -5.85, 12.6, 0.9, 2.4, DBG, 0.25);
    }
    asm.addPolygonPlate(
      0.1,
      -5.85,
      0,
      [
        [0, 4.4],
        [-1.1, 5.6],
        [-1.1, 6.2],
        [0, 6.4],
      ],
      0.5,
      { ...LBG, rot: [0, 0, HALF_PI] },
    );
    // Dorsal antenna.
    asm.addCylinder(0, stationAt(9).top + 0.45, 8.4, 0.13, 0.07, 1.3 / PH, SILVER);
  }

  // ===== Engines: twin nacelles tucked against the tail =====
  const engY = -0.8;
  const engR = 1.6;
  for (const side of [-1, 1] as const) {
    const ex = side * 4.0;
    asm.addTurbineIntake(ex, engY, 9.6, engR, engR - 0.1, 4.0, {
      outerColor: 'DARK_BLUISH_GRAY',
      boreColor: 'BLACK',
      vaneColor: 'GUNMETAL',
      vanes: 7,
      segments: hero ? 20 : 10,
    });
    asm.addCylinder(ex, engY, 21.0, engR, engR, (21.0 - 9.6) / PH, { ...WHITE, rot: [-HALF_PI, 0, 0], segments: hero ? 20 : 10 });
    asm.addCylinder(ex, engY, 11.2, engR + 0.07, engR + 0.07, 0.6 / PH, { ...TURQ, rot: [-HALF_PI, 0, 0], segments: hero ? 20 : 10 });
    asm.addCylinder(ex, engY, 21.6, engR + 0.08, engR + 0.08, 1.6 / PH, { ...LBG, rot: [-HALF_PI, 0, 0], segments: hero ? 20 : 10 });
    asm.addCylinder(ex, engY, 23.2, engR - 0.05, engR + 0.02, 1.6 / PH, { ...DBG, rot: [-HALF_PI, 0, 0], segments: hero ? 20 : 10 });
    asm.addEngineNozzle(ex, engY, 23.1, engR - 0.08, engR - 0.26, 8.5, {
      outerColor: 'DARK_BLUISH_GRAY',
      coreColor: 'TRANS_LIGHT_BLUE',
      coreMaterialOverride: engineMat,
      coreMaterialKey: 'kestrel_engine',
      coreEmissive: 2.6,
      ribs: 2,
      segments: hero ? 20 : 10,
    });
    if (hero) {
      // Equipment saddle and pipe run on top of each nacelle.
      asm.addPlate(ex, engY + engR / PH - 0.3, 16.8, 1, 3, { color: 'DARK_BLUISH_GRAY' });
      asm.addPlate(ex, engY + engR / PH - 0.3, 13.0, 1, 2, { color: 'LIGHT_BLUISH_GRAY' });
      asm.addBrick(ex, engY - engR / PH - 0.25, 15.0, 0.8, 8.0, 0.5, DBG);
      asm.addBar(side * 3.05, engY + 3.1, 12.4, 8.4, 0.17, { ...LBG, axis: 'z' });
    }
  }

  // ===== Forward-swept wings with anhedral and wingtip cannon pods =====
  const SWEEP = THREE.MathUtils.degToRad(25);
  const ANHEDRAL = THREE.MathUtils.degToRad(6);
  const TIP_U = 19.6;
  const POD_U = 20.5;
  const zLE = (u: number): number => 8.0 - u * Math.tan(SWEEP);
  const zTE = (u: number): number => 19.5 - u * (14.9 / TIP_U);
  const muzzles: THREE.Vector3[] = [];

  for (const side of [-1, 1] as const) {
    const f = new Frame(side * 2.4, -1.2, 0, new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), -side * ANHEDRAL));
    const R = f.rot();
    const mirror = (pts: Pt[]): Pt[] => pts.map(([u, z]) => [side * u, z] as const);
    const poly = (pts: Pt[], y: number, h: number, opts: BrickPlacementOpts): void => {
      const [gx, gy, gz] = f.pos(0, y, 0);
      asm.addPolygonPlate(gx, gy, gz, mirror(pts), h, { ...opts, rot: R });
    };
    /** Quad spanning u0..u1 between LE offset a and LE offset b (absolute studs aft of the LE). */
    const chordBand = (u0: number, u1: number, a: number, b: number): Pt[] => [
      [u0, zLE(u0) + a],
      [u1, zLE(u1) + a],
      [u1, zLE(u1) + b],
      [u0, zLE(u0) + b],
    ];
    /** Quad spanning u0..u1 between LE offset a and TE offset c (studs ahead of the TE). */
    const toTE = (u0: number, u1: number, a: number, c: number): Pt[] => [
      [u0, zLE(u0) + a],
      [u1, zLE(u1) + a],
      [u1, zTE(u1) - c],
      [u0, zTE(u0) - c],
    ];
    const teBand = (u0: number, u1: number, c0: number, c1: number): Pt[] => [
      [u0, zTE(u0) - c0],
      [u1, zTE(u1) - c0],
      [u1, zTE(u1) - c1],
      [u0, zTE(u0) - c1],
    ];

    // Core: turquoise leading edge, white structural box, grey flaps.
    poly(chordBand(0, TIP_U, 0, 1.5), -1, 2, TURQ);
    poly(toTE(0, TIP_U, 1.5, 1.3), -1, 2, WHITE);
    poly(teBand(0, 9.6, 1.3, 0), -0.8, 1.5, LBG);
    poly(teBand(9.8, TIP_U, 1.3, 0), -0.8, 1.5, LBG);
    // Upper skin: segmented turquoise leading panels + white panels, seams between.
    const segs: Array<[number, number]> = [
      [0.6, 6.6],
      [6.8, 12.6],
      [12.8, 18.8],
    ];
    for (const [u0, u1] of segs) {
      poly(chordBand(u0, u1, 0.35, 2.6), 1, 1, TURQ);
      poly(toTE(u0, u1, 2.6, 1.7), 1, 1, WHITE);
    }
    // Control-surface hinge line just ahead of the flaps.
    poly(teBand(0.6, 18.8, 1.7, 1.3), 0.6, 0.7, DBG);
    // Raised root glove (second skin layer) that thickens the wing where it meets the nacelle.
    poly(toTE(0.6, 7.6, 3.0, 2.2), 2, 1, WHITE);
    poly(chordBand(0.6, 7.6, 0.9, 3.0), 2, 0.6, TURQ);
    poly(toTE(0, 6.6, 1.8, 2.0), -2.2, 0.6, LBG);
    // Orange chevron near the tip (two arms meeting at the front).
    {
      const uc = 15.8;
      const za = zLE(uc) + 3.0;
      const zr = zTE(uc) - 1.9;
      const s = 1.9;
      const armW = 0.9;
      poly(
        [
          [uc, za],
          [uc, za + 1.1],
          [uc - s + armW, zr + (zLE(uc - s) - zLE(uc))],
          [uc - s, zr + (zLE(uc - s) - zLE(uc))],
        ],
        2,
        0.5,
        ORANGE,
      );
      poly(
        [
          [uc, za],
          [uc + s, zr + (zLE(uc + s) - zLE(uc))],
          [uc + s - armW, zr + (zLE(uc + s) - zLE(uc))],
          [uc, za + 1.1],
        ],
        2,
        0.5,
        ORANGE,
      );
    }
    // Underside panels.
    poly(toTE(1.0, 9.0, 2.0, 1.8), -1.6, 0.6, LBG);
    poly(toTE(9.3, 17.6, 2.0, 1.8), -1.6, 0.6, LBG);

    if (hero) {
      // Exposed-stud equipment hatch near the root, and flap actuator fairings.
      const [hx, hy, hz] = f.pos(side * 5.6, 3, 13.6);
      asm.addPlate(hx, hy, hz, 2, 3, { color: 'LIGHT_BLUISH_GRAY', rot: R });
      const [h2x, h2y, h2z] = f.pos(side * 10.2, 2, zLE(10.2) + 5.0);
      asm.addPlate(h2x, h2y, h2z, 2, 2, { color: 'LIGHT_BLUISH_GRAY', rot: R });
      // Small grille vent on the glove.
      const [vx, vy, vz] = f.pos(side * 5.6, 3, zLE(5.6) + 4.4);
      asm.addGrille(vx, vy, vz, 1.4, 1.8, { color: 'DARK_BLUISH_GRAY', rot: R });
      for (const u of [5.0, 13.0]) {
        const [ax, ay, az] = f.pos(side * u, -2.4, zTE(u) - 1.0);
        asm.addTaperedWedge(ax, ay, az, 0.7, 0.3, 1.4, 0.4, 3.2, { ...DBG, rot: R });
      }
    }

    // Wing fence between the outer panels.
    if (hero) {
      const uF = 12.7;
      const zF0 = zLE(uF) + 0.4;
      const zF1 = zTE(uF) - 1.5;
      const [fx, fy, fz] = f.pos(side * uF, 2, (zF0 + zF1) * 0.5);
      asm.addBrick(fx, fy, fz, 0.22, zF1 - zF0, 1.2, { ...LBG, rot: R });
    }

    // --- Wingtip pod + long cannon barrel ---
    const px = side * POD_U;
    const cyl = (z: number, rB: number, rT: number, len: number, opts: BrickPlacementOpts, fwd = true): void => {
      const [gx, gy, gz] = f.pos(px, 0, z);
      asm.addCylinder(gx, gy, gz, rB, rT, len / PH, {
        ...opts,
        rot: f.rot([fwd ? -HALF_PI : HALF_PI, 0, 0]),
        segments: hero ? 16 : 8,
      });
    };
    const podR = 1.1;
    cyl(6.4, podR, podR, 9.8, WHITE); // body z 6.4 -> -3.4
    cyl(-3.4, podR, 0.5, 2.2, WHITE); // nose cone
    cyl(6.4, podR - 0.05, 0.5, 1.4, DBG, false); // tail cone
    cyl(-1.6, podR + 0.06, podR + 0.06, 0.7, ORANGE);
    cyl(1.6, podR + 0.05, podR + 0.05, 0.45, LBG);
    cyl(4.6, podR + 0.05, podR + 0.05, 0.45, LBG);
    cyl(-5.0, 0.5, 0.42, 3.0, DBG); // recoil sleeve
    cyl(-5.4, 0.26, 0.26, 8.8, GUN); // barrel
    cyl(-14.0, 0.38, 0.38, 1.6, SILVER); // flash hider
    if (hero) {
      cyl(-9.0, 0.34, 0.34, 0.4, DBG);
      cyl(-11.6, 0.34, 0.34, 0.4, DBG);
    }
    // Small dorsal sensor fin on the pod tail.
    {
      const finH = 1.3;
      const [gx, gy, gz] = f.pos(px + side * 0.0 + 0.1, podR / PH - 0.3, 0);
      asm.addPolygonPlate(
        gx,
        gy,
        gz,
        [
          [0, 3.2],
          [finH, 5.4],
          [finH, 6.4],
          [0, 6.6],
        ],
        0.5,
        { ...ORANGE, rot: f.rot([0, 0, HALF_PI]) },
      );
    }
    const [mx, my, mz] = f.pos(px, 0, -15.7);
    muzzles.push(asm.toLocalPos(mx, my, mz));
  }

  // ===== Dorsal fin (fixed part; polygons stood on edge with a 90 degree roll) =====
  const finBase = stationAt(16).top + 0.45;
  const FIN_H = 8.6;
  const finLE = (u: number): number => 10.5 + u * (10.0 / FIN_H);
  const HINGE_Z = 22.5;
  const finT = 2; // plates (0.8 studs)
  const finRot: Rot = [0, 0, HALF_PI];
  const finPoly = (pts: Pt[], thickPlates: number, xOff: number, opts: BrickPlacementOpts, a: BrickAssembler): void => {
    a.addPolygonPlate(xOff + (thickPlates * PH) / 2, finBase, 0, pts, thickPlates, { ...opts, rot: finRot });
  };
  finPoly(
    [
      [0, finLE(0)],
      [FIN_H, finLE(FIN_H)],
      [FIN_H, finLE(FIN_H) + 0.9],
      [0, finLE(0) + 1.1],
    ],
    finT,
    0,
    TURQ,
    asm,
  );
  finPoly(
    [
      [0, finLE(0) + 1.1],
      [FIN_H, finLE(FIN_H) + 0.9],
      [FIN_H, HINGE_Z],
      [0, HINGE_Z],
    ],
    finT,
    0,
    WHITE,
    asm,
  );
  // Decals on both faces: a slanted orange flash parallel to the leading edge, a grey root panel.
  const flash: Pt[] = [
    [3.0, finLE(3.0) + 1.5],
    [7.6, finLE(7.6) + 1.3],
    [7.6, finLE(7.6) + 2.5],
    [3.0, finLE(3.0) + 3.1],
  ];
  const rootPanel: Pt[] = [
    [0.25, finLE(0.25) + 1.6],
    [2.2, finLE(2.2) + 1.6],
    [2.2, HINGE_Z - 0.35],
    [0.25, HINGE_Z - 0.35],
  ];
  for (const side of [-1, 1] as const) {
    const off = side * ((finT * PH) / 2 + 0.06);
    finPoly(flash, 0.3, off, ORANGE, asm);
    if (hero) finPoly(rootPanel, 0.3, off, LBG, asm);
  }
  // Tip cap + dorsal ridge that carries the spine stripe up into the fin's leading edge.
  asm.addBrick(0, finBase + FIN_H / PH, (finLE(FIN_H) + HINGE_Z) * 0.5 + 0.2, 0.8, HINGE_Z - finLE(FIN_H) - 0.2, 0.6, LBG);
  asm.addTaperedWedge(0, finBase, 9.0, 0.8, 0.6, 3.2, 0.25, 6.4, TURQ);
  asm.addTaperedWedge(0, finBase, 17.6, 1.5, 1.0, 2.4, 2.4, 9.2, WHITE);

  const built = asm.build('BrickKestrel');
  const model = built.group;
  const allBoxes = asm.getPartBoxes();
  const engineMeshes: THREE.Mesh[] = [...built.engineMeshes];

  // ===== Rudder (animated) =====
  const rudAsm = new BrickAssembler({ studScale: STUD, detail, seed: 778 });
  const rudT = 1.5;
  rudAsm.addPolygonPlate(
    (rudT * PH) / 2,
    0,
    0,
    [
      [0, 0.0],
      [FIN_H, 0.0],
      [FIN_H, 2.0],
      [0, 2.7],
    ],
    rudT,
    { ...WHITE, rot: finRot },
  );
  // Orange rudder tip cap.
  rudAsm.addPolygonPlate(
    ((rudT + 0.4) * PH) / 2,
    0,
    0,
    [
      [FIN_H - 1.1, 0.0],
      [FIN_H, 0.0],
      [FIN_H, 2.0],
      [FIN_H - 1.1, 2.1],
    ],
    rudT + 0.4,
    { ...ORANGE, rot: finRot },
  );
  const rudBuilt = rudAsm.build('BrickKestrelRudder');
  const rudder = new THREE.Group();
  rudder.name = 'KestrelRudder';
  rudder.position.copy(asm.toLocalPos(0, finBase, HINGE_Z + 0.05));
  rudder.add(rudBuilt.group);
  model.add(rudder);
  rudder.updateMatrix();
  allBoxes.push(...rudAsm.getPartBoxes(rudder.matrix));

  // ===== Canards (animated, differential) =====
  const canards: Array<{ pivot: THREE.Group; side: number }> = [];
  for (const side of [-1, 1] as const) {
    const cAsm = new BrickAssembler({ studScale: STUD, detail, seed: 800 + side });
    const pts: Pt[] = [
      [side * -0.8, -2.0],
      [side * 3.4, 0.1],
      [side * 3.4, 1.1],
      [side * -0.8, 1.9],
    ];
    cAsm.addPolygonPlate(0, -0.5, 0, pts, 1, TURQ);
    cAsm.addPolygonPlate(
      0,
      0.5,
      0,
      [
        [side * 0.2, 0.0],
        [side * 2.6, 0.7],
        [side * 2.6, 1.2],
        [side * 0.2, 1.5],
      ],
      0.4,
      WHITE,
    );
    const cBuilt = cAsm.build(`BrickKestrelCanard_${side}`);
    const pivot = new THREE.Group();
    pivot.name = side < 0 ? 'KestrelCanardL' : 'KestrelCanardR';
    pivot.position.copy(asm.toLocalPos(side * 1.9, -0.2, -13.8));
    pivot.add(cBuilt.group);
    model.add(pivot);
    pivot.updateMatrix();
    allBoxes.push(...cAsm.getPartBoxes(pivot.matrix));
    canards.push({ pivot, side });
  }

  // Wrap so the bounding box centre sits closer to the origin (the tall fin lifts it).
  const shift = new THREE.Vector3(0, SHIFT_Y, 0);
  const root = new THREE.Group();
  root.name = 'Kestrel';
  model.position.copy(shift);
  root.add(model);

  const report = checkBoxesConnectivity(allBoxes, 0.28 * STUD);
  root.userData.brickConnectivity = report;
  if (!report.connected) {
    console.warn(`[kestrel] ${report.detachedCount} detached part(s) across ${report.componentCount} components`);
  }

  const torpedoMuzzles = [-1, 1].map((side) => asm.toLocalPos(side * 0.72, tubeY, -18.4).add(shift));
  for (const m of muzzles) m.add(shift);
  const boundingRadius = measureRadius(root) * 1.02;

  let rudderAngle = 0;
  let canardAngle = 0;

  return {
    id: 'kestrel',
    root,
    muzzles,
    torpedoMuzzles,
    engineMeshes,
    cockpitOffset: asm.toLocalPos(0, canY + 2.4, -8.8).add(shift),
    boundingRadius,
    brickColors: (['WHITE', 'LIGHT_BLUISH_GRAY', 'DARK_TURQUOISE', 'DARK_BLUISH_GRAY', 'ORANGE'] as const).map(getBrickHex),
    updateAnimation: (dt, time, state) => {
      const bank = state?.bankAngle ?? 0;
      const k = Math.min(1, dt * 6);
      const idle = Math.sin(time * 0.9) * 0.03;
      rudderAngle += (clamp(-bank * 0.45, -0.4, 0.4) + idle - rudderAngle) * k;
      canardAngle += (clamp(bank * 0.35, -0.3, 0.3) - canardAngle) * k;
      rudder.rotation.y = rudderAngle;
      for (const c of canards) c.pivot.rotation.x = c.side * canardAngle + idle * 0.5;
      modulateEngines(engineMeshes, 2.6, time, state);
    },
    dispose: () => {
      root.traverse((o) => {
        if (o instanceof THREE.Mesh) o.geometry.dispose();
      });
      if (hero) engineMat.dispose();
    },
  };
}

/** Thin box strut between two points (x studs, y plates, z studs). */
function strut(
  asm: BrickAssembler,
  a: [number, number, number],
  b: [number, number, number],
  t: number,
  opts: BrickPlacementOpts,
): void {
  const A = new THREE.Vector3(a[0], a[1] * PH, a[2]);
  const B = new THREE.Vector3(b[0], b[1] * PH, b[2]);
  const dir = B.clone().sub(A);
  const len = dir.length();
  if (len < 0.02) return;
  dir.divideScalar(len);
  const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 0, 1), dir);
  const e = new THREE.Euler().setFromQuaternion(q, 'YXZ');
  const hS = t; // studs
  const mid = A.clone().add(B).multiplyScalar(0.5).sub(new THREE.Vector3(0, hS / 2, 0).applyQuaternion(q));
  asm.addBrick(mid.x, mid.y / PH, mid.z, t, len + t * 0.5, hS / PH, { ...opts, studs: false, rot: [e.x, e.y, e.z] });
}
