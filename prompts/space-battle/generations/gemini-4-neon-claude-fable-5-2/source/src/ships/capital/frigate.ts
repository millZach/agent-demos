/**
 * Aurora Frigate: the hero fleet's escort (~148u long).
 *
 * Silhouette: a trimaran. A slim central hull with a long pointed prow, two shorter outrigger
 * hulls set back on swept pylons, a tall thin swept sensor sail mid-ship with blinking lights, a
 * forward dorsal command blister, teal emitter collars on the outriggers, one engine per hull.
 */
import * as THREE from 'three';
import { BRICK_PLATE_HEIGHT } from '../../bricks/BrickPalette';
import { getBrickMaterial } from '../../bricks/BrickMaterials';
import { BrickAssembler, checkBoxesConnectivity } from '../../bricks/BrickBuilder';
import type { BrickPlacementOpts } from '../../bricks/BrickBuilder';
import type { CapitalShipHandle, SubsystemHandle, SubsystemKind } from '../../types';

/** World units per stud. */
const S = 1.5;
/** World units per plate. */
const PH = BRICK_PLATE_HEIGHT * S;
const HALF_PI = Math.PI / 2;
const TAU = Math.PI * 2;

type O = BrickPlacementOpts;
type TileO = O & { tileW?: number; tileD?: number; studRatio?: number; accentColor?: O['color']; accentRatio?: number };

/** World-unit wrapper over BrickAssembler. x/z are part centres, y is the part base. */
class Kit {
  constructor(readonly asm: BrickAssembler) {}

  box(x: number, y: number, z: number, w: number, d: number, h: number, o: O): void {
    this.asm.addBrick(x / S, y / PH, z / S, w / S, d / S, h / PH, o);
  }
  tile(x: number, y: number, z: number, w: number, d: number, h: number, o: O): void {
    this.asm.addBrick(x / S, y / PH, z / S, w / S, d / S, h / PH, { ...o, studs: false });
  }
  panel(x: number, y: number, z: number, w: number, d: number, h: number, o: TileO): void {
    this.asm.addTiledPanel(x / S, y / PH, z / S, w / S, d / S, h / PH, o);
  }
  slope(x: number, y: number, z: number, w: number, d: number, h: number, o: O & { inverted?: boolean; crestStuds?: number }): void {
    this.asm.addSlope(x / S, y / PH, z / S, w / S, d / S, h / PH, { matte: false, studs: false, ...o });
  }
  curve(x: number, y: number, z: number, w: number, d: number, h: number, o: O & { inverted?: boolean; segments?: number }): void {
    this.asm.addCurvedSlope(x / S, y / PH, z / S, w / S, d / S, h / PH, o);
  }
  wedge(x: number, y: number, z: number, wB: number, wF: number, hB: number, hF: number, d: number, o: O & { yFront?: number }): void {
    this.asm.addTaperedWedge(x / S, y / PH, z / S, wB / S, wF / S, hB / PH, hF / PH, d / S, {
      ...o,
      yFrontOffsetPlates: (o.yFront ?? 0) / PH,
    });
  }
  cyl(x: number, y: number, z: number, rb: number, rt: number, h: number, o: O & { segments?: number }): void {
    this.asm.addCylinder(x / S, y / PH, z / S, rb / S, rt / S, h / PH, { studs: false, ...o });
  }
  /** Cylinder on the Z axis: base at zBack (radius rBack), running forward (-Z) by len to radius rFront. */
  cylZ(x: number, y: number, zBack: number, len: number, rBack: number, rFront: number, o: O & { segments?: number }): void {
    this.cyl(x, y, zBack, rBack, rFront, len, { ...o, rot: [-HALF_PI, 0, 0] });
  }
  dome(x: number, y: number, z: number, r: number, h: number, o: O & { segments?: number; rings?: number }): void {
    this.asm.addDome(x / S, y / PH, z / S, r / S, h / S, o);
  }
  dish(x: number, y: number, z: number, r: number, depth: number, o: O & { segments?: number }): void {
    this.asm.addDish(x / S, y / PH, z / S, r / S, depth / S, o);
  }
  bar(x: number, y: number, z: number, len: number, r: number, o: O & { axis?: 'x' | 'y' | 'z'; segments?: number }): void {
    this.asm.addBar(x / S, y / PH, z / S, len / S, r / S, o);
  }
  poly(x: number, y: number, z: number, pts: ReadonlyArray<readonly [number, number]>, h: number, o: O): void {
    this.asm.addPolygonPlate(x / S, y / PH, z / S, pts.map(([px, pz]) => [px / S, pz / S] as const), h / PH, o);
  }
  nozzle(x: number, y: number, z: number, rIn: number, rExit: number, len: number, o: Parameters<BrickAssembler['addEngineNozzle']>[6]): void {
    this.asm.addEngineNozzle(x / S, y / PH, z / S, rIn / S, rExit / S, len / PH, o);
  }
  grille(x: number, y: number, z: number, w: number, d: number, o: O): void {
    this.asm.addGrille(x / S, y / PH, z / S, w / S, d / S, o);
  }
  stud(x: number, y: number, z: number, o: O & { radius?: number }): void {
    this.asm.addSingleStud(x / S, y / PH, z / S, o);
  }
  /**
   * Block standing radially in the XY plane at angle `theta`: base at radius r0, top at r1,
   * chord `w` (tangential), axial depth `d` centred on z.
   */
  radial(theta: number, r0: number, r1: number, z: number, w: number, d: number, o: O): void {
    const x = Math.cos(theta) * r0;
    const y = Math.sin(theta) * r0;
    this.asm.addBrick(x / S, y / PH, z / S, w / S, d / S, (r1 - r0) / PH, { studs: false, ...o, rot: [0, 0, theta - HALF_PI] });
  }
}

function makeSubsystem(
  asm: BrickAssembler,
  o: {
    id: string;
    name: string;
    kind: SubsystemKind;
    parentId: string;
    localPos: THREE.Vector3;
    radius: number;
    hp: number;
    muzzleOffset?: THREE.Vector3;
    beaconMaterial?: THREE.MeshStandardMaterial | THREE.MeshPhysicalMaterial;
  },
): SubsystemHandle {
  const built = asm.build(`Sub_${o.id}`);
  built.group.position.copy(o.localPos);
  return {
    id: o.id,
    name: o.name,
    kind: o.kind,
    faction: 'light',
    parentId: o.parentId,
    mesh: built.group,
    localPosition: o.localPos.clone(),
    worldPosition: o.localPos.clone(),
    radius: o.radius,
    hp: o.hp,
    maxHp: o.hp,
    destroyed: false,
    brickColors: built.brickColors,
    muzzleOffset: o.muzzleOffset?.clone(),
    beaconMaterial: o.beaconMaterial,
  };
}


// ---------------------------------------------------------------------------------------------
// Palette shorthands
// ---------------------------------------------------------------------------------------------
const WHT: O = { color: 'WHITE' };
const LBG: O = { color: 'LIGHT_BLUISH_GRAY' };
const DBG: O = { color: 'DARK_BLUISH_GRAY' };
const TRQ: O = { color: 'DARK_TURQUOISE' };
const ORG: O = { color: 'BRIGHT_LIGHT_ORANGE' };
const GUN: O = { color: 'GUNMETAL' };

// Central hull: octagon W x H (chamfer C) centred at y = HY.
const HW = 14;
const HH = 13;
const HC = 3.5;
const HY = -3;
const Z_BOW_TIP = -74;
const Z_HULL_FWD = -44;
const Z_HULL_AFT = 60;

// Outrigger hulls.
const OX = 32;
const OW = 8;
const OH = 9;
const OC = 2.2;
const OY = -3;
const Z_OUT_TIP = -22;
const Z_OUT_FWD = -6;
const Z_OUT_AFT = 56;

const HULL_TOP = HY + HH / 2;
const OUT_TOP = OY + OH / 2;

export function buildFrigate(id: string, name: string): CapitalShipHandle {
  const asm = new BrickAssembler({ studScale: S, detail: 'hero', seed: 5501, studSegments: 6 });
  const k = new Kit(asm);

  const uniqueMats: THREE.Material[] = [];
  const glowMat = getBrickMaterial('TRANS_LIGHT_BLUE', { emissive: 1.6, unique: true }) as THREE.MeshStandardMaterial;
  const engineMat = getBrickMaterial('TRANS_LIGHT_BLUE', { emissive: 2.9, unique: true }) as THREE.MeshStandardMaterial;
  const sailMat = getBrickMaterial('TRANS_LIGHT_BLUE', { emissive: 2.6, unique: true }) as THREE.MeshStandardMaterial;
  sailMat.emissive.set('#9FF4FF');
  uniqueMats.push(glowMat, engineMat, sailMat);
  const GLOW: O = { color: 'TRANS_LIGHT_BLUE', materialOverride: glowMat, materialKey: 'aur_frg_glow', studs: false };
  const BLINK: O = { color: 'TRANS_LIGHT_BLUE', materialOverride: sailMat, materialKey: 'aur_frg_blink', studs: false };

  /** Octagonal hull section centred on (x, yc) between z0 and z1. */
  const octSection = (
    x: number, yc: number, z0: number, z1: number, W: number, H: number, c: number, top: O, side: O, belly: O = LBG,
  ): void => {
    const len = z1 - z0;
    const zc = (z0 + z1) / 2;
    const y0 = yc - H / 2 + c;
    const y1 = yc + H / 2 - c;
    k.box(x, y0, zc, W, len, y1 - y0, { ...side, studs: false });
    k.box(x, y1, zc, W - 2 * c, len, c, { ...top, studs: false });
    k.box(x, yc - H / 2, zc, W - 2 * c, len, c, { ...belly, studs: false });
    for (const s of [-1, 1] as const) {
      const rot: [number, number, number] = [0, -s * HALF_PI, 0];
      k.slope(x + s * (W / 2 - c / 2), y1, zc, len, c, c, { ...top, rot, crestStuds: 0.02 });
      k.slope(x + s * (W / 2 - c / 2), y0 - c, zc, len, c, c, { ...belly, rot, crestStuds: 0.02, inverted: true });
    }
  };

  /** Pointed prow: upper wedge slopes down, lower wedge rakes up, meeting at a tip. */
  const prow = (x: number, yc: number, zBack: number, zTip: number, W: number, H: number, top: O, belly: O): void => {
    const d = zBack - zTip;
    const zc = (zBack + zTip) / 2;
    const hHalf = H / 2;
    const tipH = Math.max(0.5, H * 0.07);
    k.wedge(x, yc, zc, W, W * 0.09, hHalf, tipH, d, { ...top, yFront: -tipH * 0.4 });
    k.wedge(x, yc - hHalf, zc, W, W * 0.09, hHalf, tipH, d, { ...belly, yFront: hHalf - tipH * 0.6 });
  };

  // ===========================================================================================
  // CENTRAL HULL
  // ===========================================================================================
  for (let z = Z_HULL_FWD; z < Z_HULL_AFT - 0.01; z += 8) {
    const z1 = Math.min(Z_HULL_AFT, z + 8);
    const band = Math.round((z - Z_HULL_FWD) / 8) % 4 === 3;
    octSection(0, HY, z, z1, HW, HH, HC, WHT, band ? TRQ : LBG);
  }
  prow(0, HY, Z_HULL_FWD + 0.5, Z_BOW_TIP, HW, HH, WHT, LBG);
  // Collar where the prow meets the hull, orange bow chevrons, nose tip.
  octSection(0, HY, Z_HULL_FWD - 1, Z_HULL_FWD + 1.4, HW + 1, HH + 1, HC + 0.3, TRQ, TRQ, TRQ);
  for (const s of [-1, 1] as const) {
    k.wedge(s * 3.4, HULL_TOP - 0.2, Z_HULL_FWD - 8, 3.2, 1.2, 0.6, 0.4, 10, { ...ORG, yFront: -1.8 });
  }
  k.wedge(0, HY - 0.9, Z_BOW_TIP + 3, 2.6, 0.6, 1.6, 0.6, 6, { ...ORG, yFront: 0.4 });
  // Prow layering: raised dorsal ridge following the upper slope, windows behind the collar.
  {
    const prowLen = Z_HULL_FWD + 0.5 - Z_BOW_TIP;
    const tipH = Math.max(0.5, HH * 0.07);
    const drop = HH / 2 - (tipH - tipH * 0.4);
    const ridgeLen = 26;
    k.wedge(0, HULL_TOP - 0.1, Z_HULL_FWD + 0.5 - ridgeLen / 2, 3.0, 0.7, 0.9, 0.5, ridgeLen, {
      ...LBG,
      yFront: -(drop * ridgeLen) / prowLen,
    });
    k.wedge(0, HULL_TOP + 0.7, Z_HULL_FWD - 6.5, 1.2, 0.4, 0.3, 0.2, 13, { ...TRQ, yFront: -(drop * 13) / prowLen });
    for (const sd of [-1, 1] as const) {
      for (const wz of [-48, -51.5, -55]) {
        const t = (Z_HULL_FWD + 0.5 - wz) / prowLen;
        const halfW = (HW / 2) * (1 - t * 0.91);
        k.box(sd * (halfW - 0.05), HY + 0.6, wz, 0.3, 2.2, 0.7, { ...GLOW, rot: [0, sd * Math.atan2(HW * 0.455, prowLen), 0] });
      }
    }
  }
  // Dorsal tiles + spine stripe
  k.panel(0, HULL_TOP, 8, HW - 2 * HC - 0.6, 96, 0.6, { ...WHT, tileW: 2, tileD: 3, studRatio: 0.28, accentColor: 'LIGHT_BLUISH_GRAY', accentRatio: 0.25 });
  k.tile(0, HULL_TOP + 0.6, -14, 1.4, 34, 0.3, TRQ);
  k.tile(0, HULL_TOP + 0.6, 46, 1.4, 20, 0.3, TRQ);
  // Flank window ribbons, turquoise stripe and name-band
  for (const s of [-1, 1] as const) {
    for (let z = Z_HULL_FWD + 3; z < Z_HULL_AFT - 6; z += 4) {
      k.tile(s * (HW / 2 + 0.15), HY + 1.0, z + 2, 0.3, 2.4, 0.8, GLOW);
    }
    k.tile(s * (HW / 2 + 0.15), HY - 1.2, 6, 0.3, 96, 1.0, TRQ);
    k.tile(s * (HW / 2 + 0.15), HY - 1.2, -34, 0.3, 8, 1.0, ORG);
    for (const gz of [-6, 22, 44]) k.grille(s * (HW / 2 - HC / 2 - 0.2), HULL_TOP - 1.3, gz, 1.6, 5, DBG);
  }
  // Ventral keel strip + sensor blister
  for (let z = Z_HULL_FWD + 4; z < Z_HULL_AFT - 4; z += 6) {
    k.box(0, HY - HH / 2 - 0.9, z + 3, 3.4, 5.4, 0.9, { ...DBG, studs: false });
  }
  k.dome(0, HY - HH / 2 - 0.9, 14, 2.6, 1.8, { ...WHT, rot: [Math.PI, 0, 0], segments: 14, rings: 4 });

  // ===========================================================================================
  // OUTRIGGER HULLS + SWEPT PYLONS + STABILISERS
  // ===========================================================================================
  for (const s of [-1, 1] as const) {
    const ox = s * OX;
    for (let z = Z_OUT_FWD; z < Z_OUT_AFT - 0.01; z += 8) {
      const z1 = Math.min(Z_OUT_AFT, z + 8);
      const band = Math.round((z - Z_OUT_FWD) / 8) % 4 === 1;
      octSection(ox, OY, z, z1, OW, OH, OC, WHT, band ? TRQ : LBG);
    }
    prow(ox, OY, Z_OUT_FWD + 0.4, Z_OUT_TIP, OW, OH, WHT, LBG);
    k.wedge(ox, OUT_TOP - 0.3, Z_OUT_FWD - 4, 2.4, 0.8, 0.5, 0.3, 6, { ...ORG, yFront: -1.8 });
    k.tile(ox, OUT_TOP, 26, OW - 2 * OC - 0.4, 56, 0.4, WHT);
    k.tile(ox, OUT_TOP + 0.4, 26, 1.0, 50, 0.25, TRQ);
    // Outboard porthole row and stripe
    for (let z = Z_OUT_FWD + 2; z < Z_OUT_AFT - 6; z += 4) {
      k.tile(ox + s * (OW / 2 + 0.15), OY + 0.6, z + 2, 0.3, 2.0, 0.7, GLOW);
    }
    k.tile(ox + s * (OW / 2 + 0.15), OY - 1.4, 26, 0.3, 58, 0.9, TRQ);

    // Swept pylon (leading edge sweeps back from root to tip).
    const rootX = s * (HW / 2 - 0.5);
    const tipX = s * (OX - OW / 2 + 0.5);
    const rootZ = -2;
    const sweep = 15;
    const chordRoot = 21;
    const chordTip = 16;
    const pyY = OY - 1.4;
    const pyT = 2.8;
    k.poly(0, pyY, 0, [
      [rootX, rootZ],
      [tipX, rootZ + sweep],
      [tipX, rootZ + sweep + chordTip],
      [rootX, rootZ + chordRoot],
    ], pyT, WHT);
    // Surface strips laid along the sweep: turquoise leading edge, grey spar, white panels.
    const ex = tipX - rootX;
    const eLen = Math.hypot(ex, sweep);
    const ang = Math.atan2(ex, sweep);
    const nx = (-s * sweep) / eLen;
    const nz = (s * ex) / eLen;
    const along = (t: number, off: number): [number, number] => [rootX + ex * t + nx * off, rootZ + sweep * t + nz * off];
    const top = pyY + pyT;
    const strip = (off: number, w: number, h: number, o: O): void => {
      const [mx, mz] = along(0.5, off);
      k.box(mx, top, mz, w, eLen - 3, h, { ...o, studs: false, rot: [0, ang, 0] });
    };
    strip(1.2, 1.6, 0.3, TRQ);
    strip(4.6, 4.0, 0.5, LBG);
    strip(9.6, 4.6, 0.3, WHT);
    for (const t of [0.22, 0.44, 0.66]) {
      const [lx, lz] = along(t, 12.6);
      k.stud(lx, top, lz, { ...GLOW, radius: 0.34 });
    }
    // Underside: dark ventral spar.
    {
      const [mx, mz] = along(0.5, 6.5);
      k.box(mx, pyY - 0.8, mz, 3.0, eLen - 4, 0.8, { ...DBG, studs: false, rot: [0, ang, 0] });
    }
    // Underside strut tying pylon to hull for strength
    k.box(s * (HW / 2 + 3), -6.4, 14, 6, 10, 1.8, { ...DBG, studs: false });

    // Outboard stabiliser fin at the stern
    const fx0 = s * (OX + OW / 2 - 0.4);
    const fx1 = s * 40;
    k.poly(0, OY - 0.6, 0, [[fx0, 38], [fx1, 48], [fx1, 54], [fx0, 55]], 1.2, WHT);
    k.tile(s * 39.2, OY + 0.6, 51, 1.4, 5.6, 0.25, TRQ);
    k.tile((fx0 + fx1) / 2, OY + 0.6, 53.6, 3.6, 1.4, 0.25, ORG);
  }

  // ===========================================================================================
  // DORSAL SENSOR SAIL (tall, thin, swept) with blinking sensor lights
  // ===========================================================================================
  {
    const T = 1.8;
    const SH = 20;
    const zL0 = 4;
    const zL1 = 17;
    const zT1 = 22.5;
    const zT0 = 27;
    const lead = (h: number): number => zL0 + ((zL1 - zL0) * h) / SH;
    const trail = (h: number): number => zT0 + ((zT1 - zT0) * h) / SH;
    k.poly(T / 2, HULL_TOP, 0, [[0, zL0], [SH, zL1], [SH, zT1], [0, zT0]], T, { ...WHT, rot: [0, 0, HALF_PI] });
    // Base fairing
    k.box(0, HULL_TOP, (zL0 + zT0) / 2 + 1, 4.2, zT0 - zL0 + 2, 1.4, { ...LBG, studs: false });
    k.slope(0, HULL_TOP, zL0 - 1.5, 4.2, 3, 1.4, { ...LBG, crestStuds: 0.2 });
    // Flank bands: turquoise, then an orange ID band higher up; sensor grille low down.
    const band = (h: number, hgt: number, o: O, inset = 0.6): void => {
      const z0 = lead(h + hgt) + inset;
      const z1 = trail(h + hgt) - inset;
      for (const sd of [-1, 1] as const) {
        k.box(sd * (T / 2 + 0.12), HULL_TOP + h, (z0 + z1) / 2, 0.24, z1 - z0, hgt, { ...o, studs: false });
      }
    };
    band(6.2, 1.4, TRQ);
    band(12.6, 0.7, ORG, 1.0);
    band(1.6, 2.2, DBG, 2.4);
    // Leading-edge light chain and top-edge beacons (blink)
    for (const t of [0.22, 0.42, 0.62, 0.82]) {
      const h = SH * t;
      k.box(0, HULL_TOP + h - 0.3, lead(h) + 0.4, T + 0.36, 0.9, 0.6, BLINK);
    }
    k.box(0, HULL_TOP + SH, zL1 + 1.0, T + 0.36, 1.8, 0.5, BLINK);
    k.box(0, HULL_TOP + SH, zT1 - 0.9, T + 0.36, 1.6, 0.5, BLINK);
    k.tile(0, HULL_TOP + SH, (zL1 + zT1) / 2, T, zT1 - zL1 - 3.6, 0.5, LBG);
    // Short masts + sensor dish atop the sail
    k.bar(-0.3, HULL_TOP + SH + 0.5 + 0.6, zL1 + 2.6, 1.2, 0.2, { ...LBG, axis: 'y' });
    k.bar(0.3, HULL_TOP + SH + 0.5 + 0.4, zT1 - 2.6, 0.8, 0.2, { ...LBG, axis: 'y' });
    k.stud(-0.3, HULL_TOP + SH + 1.7, zL1 + 2.6, { ...BLINK, radius: 0.36 });
    k.dish(0, HULL_TOP + SH + 0.5, (zL1 + zT1) / 2, 1.3, 0.4, { ...WHT, rot: [0.5, 0, 0], segments: 12 });
  }

  // ===========================================================================================
  // ENGINES: one per hull
  // ===========================================================================================
  octSection(0, HY, Z_HULL_AFT - 6, Z_HULL_AFT, HW + 1.2, HH + 1.2, HC + 0.3, WHT, WHT, LBG);
  k.tile(HW / 2 + 0.75, HY - 0.8, Z_HULL_AFT - 3, 0.3, 4.6, 1.6, TRQ);
  k.tile(-HW / 2 - 0.75, HY - 0.8, Z_HULL_AFT - 3, 0.3, 4.6, 1.6, TRQ);
  const engCommon = {
    outerColor: 'WHITE' as const,
    coreColor: 'TRANS_LIGHT_BLUE' as const,
    coreMaterialOverride: engineMat,
    coreMaterialKey: 'aur_frg_engine',
    ribs: 2,
    segments: 16,
  };
  k.cylZ(0, HY, Z_HULL_AFT + 1.2, 1.4, 5.8, 5.8, { ...LBG, segments: 16 });
  k.cylZ(0, HY, Z_HULL_AFT + 0.1, 0.6, 6.2, 6.2, { ...TRQ, segments: 16 });
  k.nozzle(0, HY, Z_HULL_AFT + 0.6, 4.2, 5.0, 74 - Z_HULL_AFT - 0.6, engCommon);
  for (const s of [-1, 1] as const) {
    octSection(s * OX, OY, Z_OUT_AFT - 5, Z_OUT_AFT, OW + 1, OH + 1, OC + 0.3, WHT, WHT, LBG);
    k.cylZ(s * OX, OY, Z_OUT_AFT + 1.0, 1.2, 4.0, 4.0, { ...LBG, segments: 14 });
    k.cylZ(s * OX, OY, Z_OUT_AFT + 0.1, 0.5, 4.4, 4.4, { ...TRQ, segments: 14 });
    k.nozzle(s * OX, OY, Z_OUT_AFT + 0.5, 2.9, 3.5, 10, engCommon);
  }

  // ===========================================================================================
  // Assemble hull + subsystems
  // ===========================================================================================
  const built = asm.build('AuroraFrigate');
  const root = built.group;
  const subsystems: SubsystemHandle[] = [];
  const turretMuzzles: THREE.Vector3[] = [];
  const subBoxes: THREE.Box3[] = [];
  const addSub = (sAsm: BrickAssembler, sub: SubsystemHandle): void => {
    root.add(sub.mesh);
    subsystems.push(sub);
    sub.mesh.updateMatrix();
    subBoxes.push(...sAsm.getPartBoxes(sub.mesh.matrix));
  };

  // --- Bridge: forward dorsal blister ---
  {
    const bridgeMat = getBrickMaterial('TRANS_LIGHT_BLUE', { emissive: 1.9, unique: true }) as THREE.MeshStandardMaterial;
    uniqueMats.push(bridgeMat);
    const BWIN: O = { color: 'TRANS_LIGHT_BLUE', materialOverride: bridgeMat, materialKey: 'aur_frg_bridge', studs: false };
    const bAsm = new BrickAssembler({ studScale: S, detail: 'hero', seed: 5510, studSegments: 6 });
    const b = new Kit(bAsm);
    b.box(0, 0, 0, 7.4, 15, 0.9, { ...LBG, studs: false });
    b.box(0, 0.9, 1.5, 6.6, 9, 2.6, { ...WHT, studs: false });
    b.curve(0, 0.9, -4.6, 6.6, 3.4, 2.6, { ...WHT, segments: 5 });
    b.slope(0, 0.9, 7.2, 6.6, 3.0, 2.6, { ...LBG, rot: [0, Math.PI, 0], crestStuds: 0.2 });
    b.tile(0, 2.0, -5.6, 5.2, 0.4, 0.9, BWIN);
    for (const s of [-1, 1] as const) {
      b.tile(s * 3.4, 2.0, 0.4, 0.3, 7, 0.9, BWIN);
      b.tile(s * 3.4, 1.2, 0.4, 0.3, 7, 0.4, TRQ);
    }
    b.dome(0, 3.5, 1.2, 2.6, 1.7, { ...WHT, segments: 16, rings: 4 });
    b.cyl(0, 3.5 + 1.6, 1.2, 0.9, 0.7, 0.4, { ...BWIN, segments: 10 });
    b.tile(0, 3.5, 4.6, 4.8, 1.0, 0.3, ORG);
    b.bar(1.6, 3.5 + 2.2, 4.4, 4.4, 0.18, { ...LBG, axis: 'y' });
    const sub = makeSubsystem(bAsm, {
      id: `${id}_bridge`,
      name: `${name} Command Blister`,
      kind: 'bridge',
      parentId: id,
      localPos: new THREE.Vector3(0, HULL_TOP, -26),
      radius: 9,
      hp: 460,
      beaconMaterial: bridgeMat,
    });
    addSub(bAsm, sub);
  }

  // --- Shield emitter rings: collars round each outrigger's forward section ---
  ([-1, 1] as const).forEach((s, idx) => {
    const tealMat = getBrickMaterial('MEDIUM_AZURE', { emissive: 1.8, unique: true }) as THREE.MeshStandardMaterial;
    tealMat.color.set('#1FB5A4');
    tealMat.emissive.set('#20E8C4');
    uniqueMats.push(tealMat);
    const TEAL: O = { color: 'MEDIUM_AZURE', materialOverride: tealMat, materialKey: `aur_frg_teal_${idx}`, studs: false };
    const yOff = 7.6;
    const cAsm = new BrickAssembler({ studScale: S, detail: 'hero', seed: 5520 + idx, studSegments: 6 });
    const N = 16;
    const chord = (r: number): number => 2 * r * Math.sin(Math.PI / N) + 0.25;
    const put = (th: number, r0: number, r1: number, w: number, d: number, dz: number, o: O): void => {
      cAsm.addBrick(
        (Math.cos(th) * r0) / S,
        (Math.sin(th) * r0 - yOff) / PH,
        dz / S,
        w / S,
        d / S,
        (r1 - r0) / PH,
        { studs: false, ...o, rot: [0, 0, th - HALF_PI] },
      );
    };
    for (let i = 0; i < N; i++) {
      const th = (i / N) * TAU + Math.PI / N;
      put(th, 4.4, 5.6, chord(5.6), 4.6, 0, DBG);
      put(th, 5.6, 7.0, chord(7.0), 2.2, 0, TEAL);
      for (const fz of [-1.75, 1.75]) put(th, 5.4, 7.6, chord(7.6), 1.3, fz, i % 4 === 1 && fz < 0 ? ORG : WHT);
    }
    for (const th of [HALF_PI, s > 0 ? 0 : Math.PI]) {
      put(th, 7.2, 8.8, 1.4, 1.4, 0, LBG);
      put(th, 8.8, 9.6, 1.0, 1.0, 0, TEAL);
    }
    const sub = makeSubsystem(cAsm, {
      id: `${id}_shield_${idx}`,
      name: `${name} Shield Emitter #${idx + 1}`,
      kind: 'shield_dome',
      parentId: id,
      localPos: new THREE.Vector3(s * OX, OY + yOff, 6),
      radius: 9,
      hp: 300,
      beaconMaterial: tealMat,
    });
    addSub(cAsm, sub);
  });

  // --- Turrets ---
  const turretSpots: Array<[number, number, number, boolean]> = [
    [0, HULL_TOP, -38, false],
    [0, HY - HH / 2, -34, true],
    [-OX, OUT_TOP, 40, false],
    [OX, OUT_TOP, 40, false],
    [-4.2, HULL_TOP, 44, false],
    [4.2, HULL_TOP, 44, false],
  ];
  turretSpots.forEach(([tx, ty, tz, flip], idx) => {
    const tAsm = new BrickAssembler({ studScale: S, detail: 'hero', seed: 5530 + idx, studSegments: 6 });
    const t = new Kit(tAsm);
    t.cyl(0, 0, 0, 2.3, 2.1, 0.9, { ...WHT, segments: 12 });
    t.cyl(0, 0.75, 0, 2.35, 2.35, 0.3, { ...GUN, segments: 12 });
    t.dome(0, 1.05, 0.3, 1.9, 1.7, { ...WHT, segments: 12, rings: 4 });
    t.box(0, 1.2, -1.1, 2.4, 1.6, 1.2, { ...WHT, studs: false });
    t.bar(-0.6, 1.7, -3.2, 4.6, 0.26, { ...GUN, axis: 'z' });
    t.bar(0.6, 1.7, -3.2, 4.6, 0.26, { ...GUN, axis: 'z' });
    const localPos = new THREE.Vector3(tx, ty, tz);
    const muzzleOff = new THREE.Vector3(0, flip ? -1.7 : 1.7, -5.6);
    const sub = makeSubsystem(tAsm, {
      id: `${id}_turret_${idx}`,
      name: `${name} Laser Battery #${idx + 1}`,
      kind: 'turret',
      parentId: id,
      localPos,
      radius: 5,
      hp: 220,
      muzzleOffset: muzzleOff,
    });
    if (flip) sub.mesh.rotation.z = Math.PI;
    addSub(tAsm, sub);
    turretMuzzles.push(localPos.clone().add(muzzleOff));
  });

  // ===========================================================================================
  // Connectivity, bounds, handle
  // ===========================================================================================
  const allBoxes = [...asm.getPartBoxes(), ...subBoxes];
  const report = checkBoxesConnectivity(allBoxes, 0.3 * S);
  root.userData.brickPartCount = report.totalParts;
  root.userData.brickConnectivity = report;
  if (!report.connected) {
    console.warn(
      `[aurora-frigate] ${report.detachedCount} detached part(s) across ${report.componentCount} components`,
      report.detachedBoxes
        .slice(0, 6)
        .map((bx) => bx.getCenter(new THREE.Vector3()).toArray().map((n) => n.toFixed(1)).join(',')),
    );
  }

  root.updateMatrixWorld(true);
  const bounds = new THREE.Box3().setFromObject(root);
  const halfExtents = new THREE.Vector3(
    Math.max(Math.abs(bounds.min.x), Math.abs(bounds.max.x)),
    Math.max(Math.abs(bounds.min.y), Math.abs(bounds.max.y)),
    Math.max(Math.abs(bounds.min.z), Math.abs(bounds.max.z)),
  );

  return {
    id,
    name,
    type: 'frigate',
    faction: 'light',
    root,
    subsystems,
    turretMuzzles,
    engineMeshes: built.engineMeshes,
    halfExtents,
    boundingRadius: Math.ceil(halfExtents.length()),
    hp: 2000,
    maxHp: 2000,
    shields: 1200,
    maxShields: 1200,
    destroyed: false,
    brickColors: built.brickColors,
    updateAnimation: (_dt, time) => {
      engineMat.emissiveIntensity = 2.7 + Math.sin(time * 5.0) * 0.35;
      // Sensor sail strobe: two quick flashes every 1.6 s over a dim idle glow.
      const ph = (time % 1.6) / 1.6;
      const flash = ph < 0.06 || (ph > 0.14 && ph < 0.2);
      sailMat.emissiveIntensity = flash ? 3.4 : 0.35;
      glowMat.emissiveIntensity = 1.5 + Math.sin(time * 1.1) * 0.1;
      for (const s of subsystems) {
        if (!s.destroyed && s.beaconMaterial) {
          s.beaconMaterial.emissiveIntensity = 1.7 + Math.sin(time * 3.4 + s.localPosition.x * 0.2) * 0.35;
        }
      }
    },
    dispose: () => {
      root.traverse((o) => {
        if (o instanceof THREE.Mesh) o.geometry.dispose();
      });
      for (const m of uniqueMats) m.dispose();
    },
  };
}
