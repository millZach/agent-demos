/**
 * Marlin: Aurora Fleet heavy gunship.
 *
 * A manta-ray lifting body: one broad blended wing-body with a single smooth leading-edge arc
 * that comes to a rounded point at the nose, a terraced centreline hump carrying a raised bubble
 * cockpit and a sweeping dorsal twin-barrel turret, two heavy underwing cannon pods, three round
 * engine nozzles, and twin tail booms joined by a stabiliser bar. Brick-built at fighter scale.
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

type Pt = readonly [number, number];

// ---------------------------------------------------------------------------
// Planform: one leading-edge arc from wingtip to wingtip with a rounded apex at the nose
// (power curve, exponent > 1 so the apex is smooth), slightly concave trailing edges back to
// the boom roots, and a short rear centre edge between the engines.
// ---------------------------------------------------------------------------
const SPAN_X = 34;
const NOSE_Z = -30;
const TIP_Z = 2;
const LE_P = 1.7;
const leZ = (x: number): number => NOSE_Z + (TIP_Z - NOSE_Z) * Math.pow(Math.min(1, Math.abs(x) / SPAN_X), LE_P);
/** Unit normal pointing into the planform from the starboard leading edge at span x. */
const leInward = (x: number): Pt => {
  const dz = ((TIP_Z - NOSE_Z) * LE_P) / SPAN_X * Math.pow(Math.max(1e-4, x / SPAN_X), LE_P - 1);
  const l = Math.hypot(1, dz);
  return [-dz / l, 1 / l];
};
const TE_PTS: Pt[] = [
  [34, 2],
  [27, 4.2],
  [20, 7.0],
  [13.5, 10.6],
  [9.0, 13.6],
  [3.0, 15.2],
];

function outline(samples: number): Pt[] {
  const right: Pt[] = [];
  for (let i = 0; i <= samples; i++) {
    const x = SPAN_X * Math.pow(i / samples, 1.25);
    right.push([x, leZ(x)]);
  }
  for (const p of TE_PTS.slice(1)) right.push(p);
  const left: Pt[] = [];
  for (let i = right.length - 1; i >= 1; i--) left.push([-right[i][0], right[i][1]]);
  return [...right, ...left];
}

function segDist(px: number, pz: number, a: Pt, b: Pt): number {
  const dx = b[0] - a[0];
  const dz = b[1] - a[1];
  const l2 = dx * dx + dz * dz || 1;
  const t = Math.max(0, Math.min(1, ((px - a[0]) * dx + (pz - a[1]) * dz) / l2));
  return Math.hypot(px - (a[0] + dx * t), pz - (a[1] + dz * t));
}

interface HumpSpec {
  a: number;
  front: number;
  back: number;
  zc: number;
  h: number;
}

/**
 * Smooth thickness field over the planform: wing thickness rises from zero at the outline
 * (eased, so the leading edge reads rounded) and a centreline hump blends into it.
 * Terraces are contour slices of this field, so the hump flows into the wings.
 */
class BodyField {
  readonly poly: Pt[];
  private readonly centre: Pt = [0, -6];

  constructor(samples: number) {
    this.poly = outline(samples);
  }

  dist(x: number, z: number): number {
    let d = Infinity;
    const n = this.poly.length;
    for (let i = 0; i < n; i++) d = Math.min(d, segDist(x, z, this.poly[i], this.poly[(i + 1) % n]));
    return d;
  }

  static hump(x: number, z: number, h: HumpSpec): number {
    const b = z < h.zc ? h.front : h.back;
    const q = 1 - (x / h.a) ** 2 - ((z - h.zc) / b) ** 2;
    return q > 0 ? h.h * Math.pow(q, 0.55) : 0;
  }

  thickness(x: number, z: number, wingH: number, wingD: number, hump: HumpSpec): number {
    const u = Math.min(1, this.dist(x, z) / wingD);
    return wingH * (1 - (1 - u) * (1 - u)) + BodyField.hump(x, z, hump);
  }

  private rayMax(dx: number, dz: number): number {
    const [cx, cz] = this.centre;
    let best = 60;
    const n = this.poly.length;
    for (let i = 0; i < n; i++) {
      const a = this.poly[i];
      const b = this.poly[(i + 1) % n];
      const ex = b[0] - a[0];
      const ez = b[1] - a[1];
      const den = dx * ez - dz * ex;
      if (Math.abs(den) < 1e-9) continue;
      const r = ((a[0] - cx) * ez - (a[1] - cz) * ex) / den;
      const s = ((a[0] - cx) * dz - (a[1] - cz) * dx) / den;
      if (r > 0 && s >= 0 && s <= 1) best = Math.min(best, r);
    }
    return best;
  }

  /** Closed contour where f >= level, sampled on symmetric rays from the centre; null if empty. */
  contour(level: number, rays: number, f: (x: number, z: number) => number): Pt[] | null {
    const [cx, cz] = this.centre;
    if (f(cx, cz) < level) return null;
    const pts: Pt[] = [];
    for (let i = 0; i < rays; i++) {
      const th = ((i + 0.5) / rays) * Math.PI * 2;
      const dx = Math.sin(th);
      const dz = -Math.cos(th);
      const rMax = this.rayMax(dx, dz);
      let lo = 0;
      let hi = rMax;
      if (f(cx + dx * hi, cz + dz * hi) >= level) {
        lo = hi;
      } else {
        for (let it = 0; it < 22; it++) {
          const mid = (lo + hi) * 0.5;
          if (f(cx + dx * mid, cz + dz * mid) >= level) lo = mid;
          else hi = mid;
        }
      }
      pts.push([cx + dx * lo, cz + dz * lo]);
    }
    return pts;
  }
}

function modulateEngines(meshes: THREE.Mesh[], base: number, time: number, state?: ShipAnimationState): void {
  const throttle = state?.throttle ?? 0.55;
  const boost = state?.boosting ? 1.5 : 1.0;
  const pulse = 1.0 + Math.sin(time * 15) * 0.05;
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
  const mid = A.clone().add(B).multiplyScalar(0.5).sub(new THREE.Vector3(0, t / 2, 0).applyQuaternion(q));
  asm.addBrick(mid.x, mid.y / PH, mid.z, t, len + t * 0.5, t / PH, { ...opts, studs: false, rot: [e.x, e.y, e.z] });
}

// ---------------------------------------------------------------------------
// Builder
// ---------------------------------------------------------------------------
export function buildMarlin(detail: DetailLevel): ShipModelHandle {
  const hero = detail === 'hero';
  const asm = new BrickAssembler({ studScale: STUD, detail, seed: 5151 });
  const engineMat = getBrickMaterial('TRANS_LIGHT_BLUE', { emissive: 2.5, unique: hero });
  const segs = (h: number, a: number): number => (hero ? h : a);

  const WHITE: BrickPlacementOpts = { color: 'WHITE', studs: false };
  const LBG: BrickPlacementOpts = { color: 'LIGHT_BLUISH_GRAY', studs: false };
  const DBG: BrickPlacementOpts = { color: 'DARK_BLUISH_GRAY', studs: false };
  const AZURE: BrickPlacementOpts = { color: 'MEDIUM_AZURE', studs: false };
  const ORANGE: BrickPlacementOpts = { color: 'BRIGHT_LIGHT_ORANGE', studs: false };
  const GUN: BrickPlacementOpts = { color: 'GUNMETAL', studs: false };
  const SILVER: BrickPlacementOpts = { color: hero ? 'FLAT_SILVER' : 'LIGHT_BLUISH_GRAY', studs: false };
  const GLASS: BrickPlacementOpts = { color: 'TRANS_LIGHT_BLUE', studs: false };

  const poly = (pts: Pt[], y: number, h: number, opts: BrickPlacementOpts): void => {
    asm.addPolygonPlate(0, y, 0, pts, h, opts);
  };
  const mirrorX = (pts: Pt[]): Pt[] => pts.map(([x, z]) => [-x, z] as const);

  // ===== Wing-body: a 2-plate core on the full planform, then contour terraces of one smooth
  // thickness field above (wings + hump) and below (belly + keel). =====
  const field = new BodyField(hero ? 26 : 14);
  const RAYS = hero ? 72 : 26;
  const HUMP: HumpSpec = { a: 10.5, front: 21, back: 22, zc: -6, h: 10 };
  const KEEL: HumpSpec = { a: 8, front: 17, back: 12, zc: -6, h: 6 };
  const topT = (x: number, z: number): number => field.thickness(x, z, 3, 10, HUMP);
  const botT = (x: number, z: number): number => field.thickness(x, z, 2, 8, KEEL);
  // Terraces above the core: [bottom plate, height]. The wing terraces are 1 plate at both detail
  // levels so colour blocking matches; the AI hump uses 2-plate steps.
  const topTerraces: Array<[number, number]> = [];
  for (let y = 1; y < 4; y++) topTerraces.push([y, 1]);
  for (let y = 4; y < 17; y += hero ? 1 : 2) topTerraces.push([y, hero ? 1 : 2]);
  const levelOf = (y0: number, h: number): number => y0 - 1 + h * 0.5;
  /** Height (plates) of the terraced upper surface at (x, z). */
  const topAt = (x: number, z: number): number => {
    const t = topT(x, z);
    let top = 1;
    for (const [y0, h] of topTerraces) if (t >= levelOf(y0, h)) top = y0 + h;
    return top;
  };
  const BSTEP = hero ? 1 : 2;
  const botAt = (x: number, z: number): number => {
    const t = botT(x, z) / BSTEP;
    return t < 0.5 ? -1 : -1 - BSTEP * (Math.floor(t - 0.5) + 1);
  };

  poly(field.poly, -1, 2, LBG);
  for (const [y0, h] of topTerraces) {
    const c = field.contour(levelOf(y0, h), RAYS, topT);
    if (!c) break;
    const color: BrickColorName = y0 === 4 ? 'MEDIUM_AZURE' : y0 === 3 ? 'LIGHT_BLUISH_GRAY' : 'WHITE';
    poly(c, y0, h, { color, studs: false });
  }
  for (let k = 0; ; k++) {
    const level = (k + 0.5) * BSTEP;
    const c = field.contour(level, RAYS, botT);
    if (!c) break;
    const y1 = -1 - k * BSTEP;
    const color: BrickColorName = level < 2.6 ? 'WHITE' : 'LIGHT_BLUISH_GRAY';
    poly(c, y1 - BSTEP, BSTEP, { color, studs: false });
  }

  // Orange nose cap: the outline ahead of z = -28.2, pushed out slightly so it wraps the core.
  {
    const capZ = -28.2;
    const push = (p: Pt): Pt => {
      const n = leInward(Math.abs(p[0]));
      return [p[0] - Math.sign(p[0] || 1) * n[0] * 0.07 * (p[0] === 0 ? 0 : 1), p[1] - n[1] * 0.07];
    };
    const xc = SPAN_X * Math.pow((capZ - NOSE_Z) / (TIP_Z - NOSE_Z), 1 / LE_P);
    const right = field.poly.filter(([x, z]) => z < capZ && x >= 0).map(push);
    const left = field.poly.filter(([x, z]) => z < capZ && x < 0).map(push);
    poly([...right, [xc + 0.07, capZ], [-xc - 0.07, capZ], ...left], -1.08, 2.16, ORANGE);
  }

  // Azure leading-edge panels following the arc, inlaid on the terrace two steps in.
  const panelX = hero ? [9.5, 14.0, 18.5, 23.0, 27.0, 30.6] : [9.5, 18.5, 27.0, 30.6];
  const panelY = 3;
  for (let i = 0; i < panelX.length - 1; i++) {
    const x0 = panelX[i] + 0.15;
    const x1 = panelX[i + 1] - 0.15;
    const n0 = leInward(x0);
    const n1 = leInward(x1);
    const d1 = 3.3;
    const d2 = i === panelX.length - 2 ? 4.6 : 5.5;
    const q: Pt[] = [
      [x0 + n0[0] * d1, leZ(x0) + n0[1] * d1],
      [x1 + n1[0] * d1, leZ(x1) + n1[1] * d1],
      [x1 + n1[0] * d2, leZ(x1) + n1[1] * d2],
      [x0 + n0[0] * d2, leZ(x0) + n0[1] * d2],
    ];
    poly(q, panelY, 0.5, AZURE);
    poly(mirrorX(q), panelY, 0.5, AZURE);
  }
  // Orange wingtips (inlaid over the outer terraces).
  {
    const xa = 31.2;
    const na = leInward(xa);
    const teDir: Pt = [-7 / Math.hypot(7, 2.2), 2.2 / Math.hypot(7, 2.2)];
    const tip: Pt[] = [
      [xa + na[0] * 0.25, leZ(xa) + na[1] * 0.25],
      [33.6, 2.0],
      [34 + teDir[0] * 4.6, 2 + teDir[1] * 4.6 - 0.25],
    ];
    poly(tip, 1, 1.6, ORANGE);
    poly(mirrorX(tip), 1, 1.6, ORANGE);
  }

  // Missile ports in the keel front.
  const portY = -4.4;
  const portZ = -19.6;
  for (const side of [-1, 1] as const) {
    asm.addTurbineIntake(side * 2.4, portY, portZ, 0.62, 0.6, 3.2, {
      outerColor: 'DARK_BLUISH_GRAY',
      boreColor: 'BLACK',
      vaneColor: 'GUNMETAL',
      vanes: 0,
      segments: segs(12, 8),
    });
  }

  // ===== Raised bubble cockpit =====
  const ckZ = -13.0;
  const ckR = 2.6;
  const ckBase = topAt(0, ckZ);
  const ckY = ckBase + 0.5;
  asm.addCylinder(0, ckBase - 1.0, ckZ, ckR + 0.3, ckR + 0.2, 1.5, { ...WHITE, segments: segs(24, 12) });
  asm.addDome(0, ckY, ckZ, ckR, 2.2, { ...GLASS, segments: segs(24, 12), rings: segs(8, 4) });
  // Frame: longitudinal and transverse arches.
  const archN = hero ? 6 : 3;
  for (let i = 0; i < archN; i++) {
    const a0 = (i / archN) * Math.PI;
    const a1 = ((i + 1) / archN) * Math.PI;
    const r = ckR + 0.05;
    const h = 2.2 + 0.05;
    strut(asm, [0, ckY + (Math.sin(a0) * h) / PH, ckZ - Math.cos(a0) * r], [0, ckY + (Math.sin(a1) * h) / PH, ckZ - Math.cos(a1) * r], 0.26, WHITE);
    if (hero) {
      strut(asm, [-Math.cos(a0) * r, ckY + (Math.sin(a0) * h) / PH, ckZ + 0.6], [-Math.cos(a1) * r, ckY + (Math.sin(a1) * h) / PH, ckZ + 0.6], 0.22, WHITE);
    }
  }
  if (hero) {
    asm.addBrick(0, ckY, ckZ + 0.9, 1.4, 0.7, 4, DBG);
    asm.addDome(0, ckY + 1.6, ckZ + 0.1, 0.62, 0.64, { ...WHITE, fullSphere: true, segments: 10, rings: 4 });
    asm.addBrick(0, ckY, ckZ - 1.4, 2.4, 0.8, 1.6, { color: 'BLACK', studs: false });
  }

  // ===== Turret base =====
  const turZ = -1.5;
  const turBase = topAt(0, turZ);
  asm.addCylinder(0, turBase - 0.6, turZ, 2.6, 2.4, 1.8, { ...LBG, segments: segs(20, 10) });

  // ===== Engine housing under the tail of the body ridge, three separate round nozzles =====
  asm.addBrick(0, -3, 13.6, 12.4, 6.0, 8, DBG);
  if (hero) {
    asm.addGrille(-3.6, 5, 14.6, 3.6, 2.4, { color: 'LIGHT_BLUISH_GRAY' });
    asm.addGrille(3.6, 5, 14.6, 3.6, 2.4, { color: 'LIGHT_BLUISH_GRAY' });
  }
  const nozX = [-4.2, 0, 4.2];
  for (const x of nozX) {
    asm.addCylinder(x, 1.5, 16.6, 1.95, 1.95, 1.2 / PH, { ...LBG, rot: [-HALF_PI, 0, 0], segments: segs(18, 10) });
    asm.addEngineNozzle(x, 1.5, 16.4, 1.72, 1.5, 8.0, {
      outerColor: 'DARK_BLUISH_GRAY',
      coreColor: 'TRANS_LIGHT_BLUE',
      coreMaterialOverride: engineMat,
      coreMaterialKey: 'marlin_engine',
      coreEmissive: 2.5,
      ribs: 2,
      segments: segs(18, 10),
    });
  }

  // ===== Twin tail booms, twin fins and the stabiliser bar =====
  const BOOM_X = 9.0;
  const BOOM_Y = 1.5;
  const BOOM_R = 1.15;
  const finRot: [number, number, number] = [0, 0, HALF_PI];
  for (const side of [-1, 1] as const) {
    const bx = side * BOOM_X;
    asm.addCylinder(bx, BOOM_Y, 29.0, BOOM_R, BOOM_R, (29.0 - 6.0) / PH, { ...WHITE, rot: [-HALF_PI, 0, 0], segments: segs(16, 8) });
    asm.addCylinder(bx, BOOM_Y, 6.0, BOOM_R, 0.6, 2.0 / PH, { ...WHITE, rot: [-HALF_PI, 0, 0], segments: segs(16, 8) });
    asm.addCylinder(bx, BOOM_Y, 18.0, BOOM_R + 0.06, BOOM_R + 0.06, 0.6 / PH, { ...AZURE, rot: [-HALF_PI, 0, 0], segments: segs(16, 8) });
    asm.addCylinder(bx, BOOM_Y, 29.0, BOOM_R, 0.7, 1.4 / PH, { ...DBG, rot: [HALF_PI, 0, 0], segments: segs(16, 8) });
    // Dorsal fin (vertical polygon) and small ventral fin.
    const FIN_H = 10.5;
    const finLE = (u: number): number => 21.0 + u * (5.8 / FIN_H);
    const finTE = (u: number): number => 29.6 - u * (0.6 / FIN_H);
    const finT = 2;
    const finY = BOOM_Y + BOOM_R / PH - 0.5;
    const fin = (pts: Pt[], y: number, t: number, opts: BrickPlacementOpts): void => {
      asm.addPolygonPlate(bx + (t * PH) / 2, y, 0, pts, t, { ...opts, rot: finRot });
    };
    fin(
      [
        [0, finLE(0) + 1.2],
        [FIN_H, finLE(FIN_H) + 1.0],
        [FIN_H, finTE(FIN_H)],
        [0, finTE(0)],
      ],
      finY,
      finT,
      WHITE,
    );
    fin(
      [
        [0, finLE(0)],
        [FIN_H, finLE(FIN_H)],
        [FIN_H, finLE(FIN_H) + 1.0],
        [0, finLE(0) + 1.2],
      ],
      finY,
      finT,
      AZURE,
    );
    const tipU = 8.8;
    fin(
      [
        [0, finLE(tipU) + 0.05],
        [FIN_H - tipU, finLE(FIN_H) + 0.05],
        [FIN_H - tipU, finTE(FIN_H) - 0.05],
        [0, finTE(tipU) - 0.05],
      ],
      finY + tipU / PH,
      finT + 0.3,
      ORANGE,
    );
    if (hero) {
      fin(
        [
          [0.6, finLE(0.6) + 2.2],
          [4.2, finLE(4.2) + 2.0],
          [4.2, finTE(4.2) - 0.6],
          [0.6, finTE(0.6) - 0.6],
        ],
        finY,
        finT + 0.3,
        LBG,
      );
    }
    fin(
      [
        [0, 23.6],
        [-2.8, 26.6],
        [-2.8, 28.6],
        [0, 29.3],
      ],
      BOOM_Y - BOOM_R / PH + 0.5,
      finT,
      WHITE,
    );
  }
  // Stabiliser bar between the boom ends.
  poly(
    [
      [-BOOM_X - 1.6, 26.6],
      [BOOM_X + 1.6, 26.6],
      [BOOM_X + 1.6, 29.0],
      [-BOOM_X - 1.6, 29.0],
    ],
    BOOM_Y - 1,
    2,
    WHITE,
  );
  poly(
    [
      [-BOOM_X + 1.4, 26.9],
      [BOOM_X - 1.4, 26.9],
      [BOOM_X - 1.4, 28.0],
      [-BOOM_X + 1.4, 28.0],
    ],
    BOOM_Y + 1,
    0.5,
    AZURE,
  );

  // ===== Heavy underwing cannon pods =====
  const POD_X = 17.0;
  const POD_R = 1.5;
  const pylonTop = botAt(POD_X, -3.0);
  const podTop = Math.min(pylonTop - 2.6, -6.0);
  const podY = podTop - POD_R / PH;
  const muzzles: THREE.Vector3[] = [];
  for (const side of [-1, 1] as const) {
    const px = side * POD_X;
    asm.addBrick(px, podTop - 0.3, -3.0, 1.2, 6.4, pylonTop - podTop + 0.6, DBG); // pylon
    const cz = (zBack: number, rB: number, rT: number, len: number, opts: BrickPlacementOpts, fwd = true): void => {
      asm.addCylinder(px, podY, zBack, rB, rT, len / PH, { ...opts, rot: [fwd ? -HALF_PI : HALF_PI, 0, 0], segments: segs(18, 10) });
    };
    cz(5.0, POD_R, POD_R, 14.0, WHITE); // body 5 -> -9
    cz(-9.0, POD_R, 0.7, 2.0, DBG); // nose
    cz(5.0, POD_R - 0.05, 0.8, 1.6, LBG, false); // tail
    cz(-6.6, POD_R + 0.07, POD_R + 0.07, 0.8, ORANGE);
    cz(1.2, POD_R + 0.06, POD_R + 0.06, 0.5, LBG);
    cz(3.4, POD_R + 0.06, POD_R + 0.06, 0.5, LBG);
    cz(-10.6, 0.5, 0.5, 6.4, GUN); // barrel
    cz(-10.6, 0.68, 0.62, 1.6, DBG); // barrel collar
    cz(-16.0, 0.78, 0.78, 1.6, DBG); // muzzle brake
    cz(-17.6, 0.6, 0.6, 0.5, SILVER);
    muzzles.push(asm.toLocalPos(px, podY, -18.2));
  }

  // ===== Surface detail =====
  if (hero) {
    /** Place a greeble only where the terrace under its whole footprint is flat. */
    const flatAt = (x: number, z: number, w: number, d: number): number | null => {
      const h = topAt(x, z);
      for (const [dx, dz] of [
        [-1, -1],
        [1, -1],
        [-1, 1],
        [1, 1],
      ]) {
        if (topAt(x + (dx * w) / 2, z + (dz * d) / 2) !== h) return null;
      }
      return h;
    };
    type Kind = 'studs' | 'tile' | 'grille';
    const greebles: Array<[number, number, number, number, Kind, BrickColorName]> = [
      [13.5, -9.0, 2, 4, 'studs', 'LIGHT_BLUISH_GRAY'],
      [16.5, -4.8, 3, 2, 'tile', 'WHITE'],
      [21.0, -6.0, 2, 3, 'grille', 'DARK_BLUISH_GRAY'],
      [24.2, -2.0, 2, 2, 'studs', 'WHITE'],
      [18.8, -0.4, 4, 1, 'tile', 'DARK_BLUISH_GRAY'],
      [17.0, -12.0, 3, 1, 'tile', 'WHITE'],
      [12.6, -2.8, 1, 3, 'grille', 'DARK_BLUISH_GRAY'],
      [22.4, 1.6, 2, 2, 'tile', 'WHITE'],
      [15.0, 3.6, 2, 2, 'grille', 'DARK_BLUISH_GRAY'],
      [19.6, 3.4, 2, 1, 'studs', 'DARK_BLUISH_GRAY'],
      [11.8, 4.8, 2, 2, 'studs', 'LIGHT_BLUISH_GRAY'],
    ];
    for (const side of [-1, 1] as const) {
      for (const [x, z, w, d, kind, color] of greebles) {
        const h = flatAt(side * x, z, w, d);
        if (h === null) continue;
        if (kind === 'studs') asm.addPlate(side * x, h, z, w, d, { color });
        else if (kind === 'grille') asm.addGrille(side * x, h, z, w, d, { color });
        else asm.addTile(side * x, h, z, w, d, { color, studs: false }, 0.6);
      }
      // Flank vents on the body ridge beside the turret.
      asm.addGrille(side * 3.6, topAt(side * 3.6, 1.0), 1.0, 1.4, 2.0, { color: 'DARK_BLUISH_GRAY' });
    }
  }

  const built = asm.build('BrickMarlin');
  const model = built.group;
  const allBoxes = asm.getPartBoxes();
  const engineMeshes: THREE.Mesh[] = [...built.engineMeshes];

  // ===== Dorsal twin-barrel turret (animated sweep) =====
  const tAsm = new BrickAssembler({ studScale: STUD, detail, seed: 5152 });
  tAsm.addCylinder(0, 0, 0, 2.5, 2.4, 1.5, { ...DBG, segments: segs(22, 10) });
  tAsm.addBrick(0, 1.5, 0.6, 4.2, 3.6, 3.5, WHITE);
  tAsm.addCurvedSlope(0, 1.5, -1.9, 4.2, 1.4, 3.5, WHITE);
  tAsm.addSlope(0, 5.0, 1.6, 3.0, 1.6, 1.5, { ...LBG, matte: false });
  tAsm.addTile(0, 5.0, -0.3, 3.0, 2.2, ORANGE);
  if (hero) {
        tAsm.addBrick(0, 5.0, 2.6, 1.2, 0.8, 2, DBG);
    tAsm.addSingleStud(0, 7.0, 2.6, { color: 'LIGHT_BLUISH_GRAY' });
  }
  for (const side of [-1, 1] as const) {
    tAsm.addCylinder(side * 1.0, 3.2, -1.8, 0.55, 0.5, 1.8 / PH, { ...DBG, rot: [-HALF_PI, 0, 0], segments: segs(12, 8) });
    tAsm.addCylinder(side * 1.0, 3.2, -2.8, 0.3, 0.3, 5.0 / PH, { ...GUN, rot: [-HALF_PI, 0, 0], segments: segs(10, 6) });
    tAsm.addCylinder(side * 1.0, 3.2, -7.0, 0.4, 0.4, 0.8 / PH, { ...DBG, rot: [-HALF_PI, 0, 0], segments: segs(10, 6) });
  }
  const tBuilt = tAsm.build('BrickMarlinTurret');
  const turret = new THREE.Group();
  turret.name = 'MarlinTurret';
  turret.position.copy(asm.toLocalPos(0, turBase + 1.2, turZ));
  turret.add(tBuilt.group);
  model.add(turret);
  turret.updateMatrix();
  allBoxes.push(...tAsm.getPartBoxes(turret.matrix));

  const root = new THREE.Group();
  root.name = 'Marlin';
  root.add(model);

  const report = checkBoxesConnectivity(allBoxes, 0.28 * STUD);
  root.userData.brickConnectivity = report;
  if (!report.connected) {
    console.warn(`[marlin] ${report.detachedCount} detached part(s) across ${report.componentCount} components`);
  }

  const torpedoMuzzles = [-1, 1].map((side) => asm.toLocalPos(side * 2.4, portY, portZ - 1.4));
  const boundingRadius = measureRadius(root) * 1.02;
  let sweep = 0;

  return {
    id: 'marlin',
    root,
    muzzles,
    torpedoMuzzles,
    engineMeshes,
    cockpitOffset: asm.toLocalPos(0, ckY + 2.6, ckZ),
    boundingRadius,
    brickColors: (['WHITE', 'LIGHT_BLUISH_GRAY', 'MEDIUM_AZURE', 'DARK_BLUISH_GRAY', 'BRIGHT_LIGHT_ORANGE'] as const).map(getBrickHex),
    updateAnimation: (dt, time, state) => {
      const target = Math.sin(time * 0.4) * 0.75;
      sweep += (target - sweep) * Math.min(1, dt * 3);
      turret.rotation.y = sweep;
      modulateEngines(engineMeshes, 2.5, time, state);
    },
    dispose: () => {
      root.traverse((o) => {
        if (o instanceof THREE.Mesh) o.geometry.dispose();
      });
      if (hero) engineMat.dispose();
    },
  };
}
