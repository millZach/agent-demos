/**
 * Aurora Carrier: the hero fleet's flagship class (~264u long).
 *
 * Silhouette: a long slender octagonal spine with a rounded, ring-glazed observation bow; a huge
 * slowly turning habitat ring on four spokes at 40% of the length; two flat flight decks with
 * glowing open hangar mouths flanking the spine aft of the ring; a dorsal conning tower; two
 * teal emitter collars on the spine either side of the ring; a five-nozzle engine cluster.
 */
import * as THREE from 'three';
import { BRICK_PLATE_HEIGHT } from '../../bricks/BrickPalette';
import { getBrickMaterial } from '../../bricks/BrickMaterials';
import { BrickAssembler, checkBoxesConnectivity } from '../../bricks/BrickBuilder';
import type { BrickPlacementOpts } from '../../bricks/BrickBuilder';
import type { CapitalShipHandle, SubsystemHandle, SubsystemKind } from '../../types';

/** World units per stud. */
const S = 2.0;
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

// Key stations along Z (bow -Z .. stern +Z).
const Z_BOW_TIP = -132;
const Z_DOME_BASE = -106;
const Z_DRUM_BACK = -94;
const Z_NECK_FWD = -90;
const Z_RING = -26;
const Z_BODY_FWD = 8;
const Z_BODY_AFT = 92;
const Z_ENGINE_FWD = 94;
const Z_ENGINE_BACK = 120;
const Z_STERN = 132;

// Neck (slim, bow to body) and main body octagon profiles: width, height, chamfer.
const NW = 16;
const NH = 14;
const NC = 4;
const BW = 24;
const BH = 22;
const BC = 6;
const DRUM_R = 13.5;
const ENG_R = 17;

const RING_OUT = 58;
const RING_IN = 50;
const RING_DEPTH = 10;
const HUB_R = 14.6;

const DECK_X = 30;
const DECK_W = 26;
const DECK_Z0 = 10;
const DECK_Z1 = 86;
const DECK_Y0 = -12;
const DECK_Y1 = 0;

const COLLAR_Z: readonly [number, number] = [-62, -2];

export function buildCarrier(id: string, name: string): CapitalShipHandle {
  const asm = new BrickAssembler({ studScale: S, detail: 'hero', seed: 4401, studSegments: 6 });
  const k = new Kit(asm);

  const uniqueMats: THREE.Material[] = [];
  const glowMat = getBrickMaterial('TRANS_LIGHT_BLUE', { emissive: 1.6, unique: true }) as THREE.MeshStandardMaterial;
  const softMat = getBrickMaterial('TRANS_LIGHT_BLUE', { emissive: 0.75, unique: true }) as THREE.MeshStandardMaterial;
  const glassMat = getBrickMaterial('TRANS_LIGHT_BLUE', { emissive: 0.12, unique: true }) as THREE.MeshStandardMaterial;
  const engineMat = getBrickMaterial('TRANS_LIGHT_BLUE', { emissive: 3.0, unique: true }) as THREE.MeshStandardMaterial;
  uniqueMats.push(glowMat, softMat, glassMat, engineMat);
  // Deep tinted observation glass: darker body colour, glossy, faint inner glow.
  glassMat.color.set('#86BACB');
  glassMat.roughness = 0.14;
  glassMat.metalness = 0.12;
  const GLOW: O = { color: 'TRANS_LIGHT_BLUE', materialOverride: glowMat, materialKey: 'aur_car_glow', studs: false };
  const SOFT: O = { color: 'TRANS_LIGHT_BLUE', materialOverride: softMat, materialKey: 'aur_car_soft', studs: false };
  const GLASS: O = { color: 'TRANS_LIGHT_BLUE', materialOverride: glassMat, materialKey: 'aur_car_glass', studs: false };

  /** Octagonal hull section (W x H, chamfer c) centred on the Z axis between z0 and z1. */
  const octSection = (z0: number, z1: number, W: number, H: number, c: number, top: O, side: O, belly: O = LBG): void => {
    const len = z1 - z0;
    const zc = (z0 + z1) / 2;
    const y0 = -H / 2 + c;
    const y1 = H / 2 - c;
    k.box(0, y0, zc, W, len, y1 - y0, { ...side, studs: false });
    k.box(0, y1, zc, W - 2 * c, len, c, { ...top, studs: false });
    k.box(0, -H / 2, zc, W - 2 * c, len, c, { ...belly, studs: false });
    for (const s of [-1, 1] as const) {
      const rot: [number, number, number] = [0, -s * HALF_PI, 0];
      k.slope(s * (W / 2 - c / 2), y1, zc, len, c, c, { ...top, rot, crestStuds: 0.02 });
      k.slope(s * (W / 2 - c / 2), y0 - c, zc, len, c, c, { ...belly, rot, crestStuds: 0.02, inverted: true });
    }
  };

  // ===========================================================================================
  // OBSERVATION BOW: drum module + stepped glazed dome with white rib rings.
  // ===========================================================================================
  {
    const R = DRUM_R - 0.4;
    const L = Z_DOME_BASE - Z_BOW_TIP;
    const r = (t: number): number => R * Math.sqrt(Math.max(0, 1 - t * t));
    const bands: Array<[number, number, 'glass' | 'rib' | 'white']> = [
      [0.0, 0.1, 'white'],
      [0.1, 0.27, 'glass'],
      [0.27, 0.31, 'rib'],
      [0.31, 0.48, 'glass'],
      [0.48, 0.52, 'rib'],
      [0.52, 0.68, 'glass'],
      [0.68, 0.72, 'rib'],
      [0.72, 0.84, 'glass'],
    ];
    for (const [t0, t1, kind] of bands) {
      const zb = Z_DOME_BASE - t0 * L;
      const len = (t1 - t0) * L;
      const lift = kind === 'rib' ? 0.4 : 0;
      k.cylZ(0, 0, zb, len, r(t0) + lift, r(t1) + lift, { ...(kind === 'glass' ? GLASS : WHT), segments: 28 });
    }
    // Longitudinal mullions over the glass (top, sides, bottom and diagonals).
    for (let m = 0; m < 8; m++) {
      const th = (m / 8) * TAU + TAU / 16;
      for (const [t0, t1] of [[0.1, 0.27], [0.31, 0.48], [0.52, 0.68]] as const) {
        const tm = (t0 + t1) / 2;
        const rr = r(tm) - 0.2;
        k.radial(th, rr, rr + 0.6, Z_DOME_BASE - tm * L, 0.7, (t1 - t0) * L + 0.4, WHT);
      }
    }
    const capZ = Z_DOME_BASE - 0.84 * L;
    k.dome(0, 0, capZ, r(0.84) + 0.3, 0.16 * L, { ...WHT, rot: [-HALF_PI, 0, 0], segments: 28, rings: 5 });
    k.cylZ(0, 0, Z_BOW_TIP + 1.4, 1.2, 1.8, 1.1, { ...ORG, segments: 12 });

    // Drum module behind the dome: white with a turquoise band and a ring of lit portholes.
    k.cylZ(0, 0, Z_DRUM_BACK, Z_DRUM_BACK - Z_DOME_BASE + 0.4, DRUM_R, DRUM_R, { ...WHT, segments: 28 });
    k.cylZ(0, 0, Z_DRUM_BACK - 3, 3.2, DRUM_R + 0.35, DRUM_R + 0.35, { ...TRQ, segments: 28 });
    k.cylZ(0, 0, Z_DOME_BASE + 1.2, 1.2, DRUM_R + 0.35, DRUM_R + 0.35, { ...LBG, segments: 28 });
    for (let i = 0; i < 24; i++) {
      const th = (i / 24) * TAU;
      k.radial(th, DRUM_R - 0.3, DRUM_R + 0.25, Z_DRUM_BACK - 7.4, 1.6, 1.8, GLOW);
    }
    // Taper from drum to neck.
    k.cylZ(0, 0, Z_NECK_FWD + 2, 6, 10.2, DRUM_R - 0.2, { ...LBG, segments: 28 });
    // Orange ID marking blocks on the drum shoulders.
    for (const s of [-1, 1] as const) {
      k.radial(s > 0 ? 0.35 : Math.PI - 0.35, DRUM_R - 0.3, DRUM_R + 0.3, Z_DRUM_BACK - 9.6, 3.6, 2.2, ORG);
    }
  }

  // ===========================================================================================
  // NECK: slim octagon from the bow drum, through the ring hub, into the main body.
  // ===========================================================================================
  for (let z = Z_NECK_FWD; z < Z_BODY_FWD + 2; z += 10) {
    const z1 = Math.min(Z_BODY_FWD + 2, z + 10);
    const band = Math.round((z - Z_NECK_FWD) / 10) % 4 === 1;
    octSection(z, z1, NW, NH, NC, WHT, band ? TRQ : LBG);
  }
  for (const s of [-1, 1] as const) {
    for (let z = Z_NECK_FWD + 2; z < Z_BODY_FWD - 2; z += 5) {
      if (z > Z_RING - 12 && z < Z_RING + 9) continue;
      if (Math.abs(z + 2.5 - COLLAR_Z[0]) < 5 || Math.abs(z + 2.5 - COLLAR_Z[1]) < 5) continue;
      k.tile(s * (NW / 2 + 0.2), 0.8, z + 2.5, 0.4, 3.4, 1.0, GLOW);
    }
  }
  // Neck dorsal spine strip.
  for (let z = Z_NECK_FWD + 2; z < Z_BODY_FWD - 2; z += 6) {
    if (z > Z_RING - 12 && z < Z_RING + 9) continue;
    k.tile(0, NH / 2, z + 3, 3.2, 5.6, 0.6, (Math.round(z / 6) & 1) ? TRQ : LBG);
  }

  // Ring hub bearings (static); the turning hub collar lives in the ring pivot.
  k.cylZ(0, 0, Z_RING - 8, 2.4, 13.2, 13.2, { ...DBG, segments: 28 });
  k.cylZ(0, 0, Z_RING + 10.4, 2.4, 13.2, 13.2, { ...DBG, segments: 28 });
  k.cylZ(0, 0, Z_RING - 10.4, 2.0, 11.0, 11.0, { ...LBG, segments: 28 });
  k.cylZ(0, 0, Z_RING + 12.4, 2.0, 11.0, 11.0, { ...LBG, segments: 28 });

  // ===========================================================================================
  // MAIN BODY: larger octagon with a stepped forward taper.
  // ===========================================================================================
  octSection(Z_BODY_FWD - 4, Z_BODY_FWD - 2, NW + 3, NH + 3, NC + 0.5, WHT, LBG);
  octSection(Z_BODY_FWD - 2, Z_BODY_FWD, BW - 3, BH - 3, BC - 0.5, LBG, LBG);
  for (let z = Z_BODY_FWD; z < Z_BODY_AFT - 0.01; z += 12) {
    const z1 = Math.min(Z_BODY_AFT, z + 12);
    const band = Math.round((z - Z_BODY_FWD) / 12) % 4 === 0;
    octSection(z, z1, BW, BH, BC, WHT, band ? TRQ : LBG);
  }
  // Dorsal tiling + keel ridge
  for (const s of [-1, 1] as const) {
    k.panel(s * 3.8, BH / 2, 14, 4.4, 24, 0.8, { ...WHT, tileW: 2, tileD: 3, studRatio: 0.3, accentColor: 'LIGHT_BLUISH_GRAY', accentRatio: 0.25 });
    k.panel(s * 3.8, BH / 2, 72, 4.4, 36, 0.8, { ...WHT, tileW: 2, tileD: 3, studRatio: 0.3, accentColor: 'LIGHT_BLUISH_GRAY', accentRatio: 0.25 });
  }
  k.box(0, BH / 2, 46, 3, 88, 1.6, { ...LBG, studs: false });
  k.tile(0, BH / 2 + 1.6, 46, 1.6, 86, 0.4, TRQ);
  // Flank window ribbons and stripes
  for (const s of [-1, 1] as const) {
    for (let z = Z_BODY_FWD + 2; z < Z_BODY_AFT - 2; z += 5) {
      k.tile(s * (BW / 2 + 0.2), 2.4, z + 2.5, 0.4, 3.4, 1.1, GLOW);
    }
    k.tile(s * (BW / 2 + 0.2), 0.2, Z_BODY_FWD + 8, 0.4, 14, 1.2, ORG);
    for (let z = Z_BODY_FWD + 4; z < Z_BODY_AFT - 4; z += 14) {
      k.grille(s * (BW / 2 - BC - 1.5), BH / 2, z + 8, 2.6, 6, DBG);
    }
  }
  // Ventral keel: greebled spine, sensor dome, docking lights
  for (let z = Z_BODY_FWD + 4; z < Z_BODY_AFT - 4; z += 8) {
    k.box(0, -BH / 2 - 1.6, z + 4, 6, 7.2, 1.6, { ...DBG, studs: false });
    k.grille(0, -BH / 2 - 2.0, z + 4, 4, 5, LBG);
  }
  k.dome(0, -BH / 2 - 1.6, 50, 4.6, 3.6, { ...WHT, rot: [Math.PI, 0, 0], segments: 18, rings: 5 });
  k.cyl(0, -BH / 2 - 1.6 - 3.6, 50, 1.0, 0.6, 1.2, { ...GLOW, rot: [Math.PI, 0, 0], segments: 10 });

  // ===========================================================================================
  // FLIGHT DECKS: flat hangar boxes slung either side of the body, glowing mouths facing forward.
  // ===========================================================================================
  const HANGAR_BACK = DECK_Z0 + 36;
  for (const s of [-1, 1] as const) {
    const cx = s * DECK_X;
    const len = DECK_Z1 - DECK_Z0;
    const zc = (DECK_Z0 + DECK_Z1) / 2;
    const wallT = 3;
    const yIn0 = DECK_Y0 + 1.6;
    const yIn1 = DECK_Y1 - 1.6;
    const inW = DECK_W - 2 * wallT;
    k.box(cx, DECK_Y0, zc, DECK_W, len, 1.6, { ...LBG, studs: false });
    k.box(cx, yIn1, zc, DECK_W, len, 1.6, { ...WHT, studs: false });
    for (const w of [-1, 1] as const) {
      const outer = w === s;
      k.box(cx + w * (DECK_W / 2 - wallT / 2), yIn0, zc, wallT, len, yIn1 - yIn0, { ...(outer ? WHT : LBG), studs: false });
    }
    k.box(cx, yIn0, (HANGAR_BACK + DECK_Z1) / 2, inW, DECK_Z1 - HANGAR_BACK, yIn1 - yIn0, { ...LBG, studs: false });
    // Glowing interior: back wall, ceiling light bars, floor guide lines, two parked shuttles.
    k.tile(cx, yIn0 + 0.3, HANGAR_BACK - 0.3, inW - 0.4, 0.6, yIn1 - yIn0 - 0.6, SOFT);
    for (const lx of [-7, 0, 7]) {
      k.tile(cx + lx, yIn1 - 0.5, (DECK_Z0 + HANGAR_BACK) / 2, 1.4, HANGAR_BACK - DECK_Z0 - 4, 0.5, GLOW);
    }
    k.tile(cx, yIn0, (DECK_Z0 + HANGAR_BACK) / 2, inW, HANGAR_BACK - DECK_Z0, 0.3, DBG);
    for (const lx of [-3.5, 3.5]) {
      k.tile(cx + lx, yIn0 + 0.3, (DECK_Z0 + HANGAR_BACK) / 2, 0.5, HANGAR_BACK - DECK_Z0 - 2, 0.2, ORG);
    }
    for (const [px, pz] of [[-6.5, DECK_Z0 + 14], [6.5, DECK_Z0 + 24]] as const) {
      k.wedge(cx + px, yIn0 + 0.3, pz, 4.4, 1.2, 2.4, 1.0, 7, { ...WHT });
      k.tile(cx + px, yIn0 + 0.3, pz + 2.6, 7, 2.4, 0.8, LBG);
    }
    // Launch apron with orange chevrons and a sloped roof visor over the mouth.
    k.box(cx, DECK_Y0, DECK_Z0 - 3, DECK_W - 2, 6, 1.2, { ...LBG, studs: false });
    for (const lx of [-8, -4, 0, 4, 8]) {
      k.tile(cx + lx, DECK_Y0 + 1.2, DECK_Z0 - 3, 1.6, 4, 0.2, ORG);
    }
    k.slope(cx, yIn1, DECK_Z0 - 2.5, DECK_W, 5, 1.6, { ...WHT, crestStuds: 0.4 });
    k.tile(cx, DECK_Y1, DECK_Z0 + 1, DECK_W, 2, 0.4, TRQ);
    // Roof runway: dark strip, white centre dashes, edge lights; studded margins.
    k.tile(cx, DECK_Y1, zc + 3, 12, len - 10, 0.4, DBG);
    for (let z = DECK_Z0 + 8; z < DECK_Z1 - 6; z += 8) {
      k.tile(cx, DECK_Y1 + 0.4, z, 0.8, 4, 0.2, WHT);
      for (const lx of [-5.6, 5.6]) k.stud(cx + lx, DECK_Y1 + 0.4, z, { ...GLOW, radius: 0.32 });
    }
    k.panel(cx + s * 9.5, DECK_Y1, zc + 6, 6, len - 24, 0.8, { ...WHT, tileW: 3, tileD: 4, studRatio: 0.45, accentColor: 'LIGHT_BLUISH_GRAY', accentRatio: 0.3 });
    k.panel(cx - s * 9.5, DECK_Y1, zc + 6, 6, len - 24, 0.8, { ...LBG, tileW: 3, tileD: 4, studRatio: 0.45 });
    // Outer flank: turquoise band, porthole row, orange bow chevron.
    k.tile(cx + s * (DECK_W / 2 + 0.2), DECK_Y0 + 2.4, zc, 0.4, len - 4, 2.0, TRQ);
    for (let z = DECK_Z0 + 4; z < DECK_Z1 - 4; z += 4) {
      k.tile(cx + s * (DECK_W / 2 + 0.2), DECK_Y0 + 6.2, z + 2, 0.4, 2.2, 1.0, GLOW);
    }
    k.tile(cx + s * (DECK_W / 2 - 3), DECK_Y1, DECK_Z0 + 5, 4, 5, 0.4, ORG);
    // Underside plating: dark service strips and a turquoise keel line.
    for (const lx of [-7, 7]) {
      k.tile(cx + lx, DECK_Y0 - 0.4, zc + 4, 4, len - 16, 0.4, DBG);
    }
    k.tile(cx, DECK_Y0 - 0.4, zc + 4, 1.6, len - 12, 0.4, TRQ);
    for (let z = DECK_Z0 + 10; z < DECK_Z1 - 8; z += 16) {
      k.box(cx + s * 2, DECK_Y0 - 1.2, z, 3, 5, 0.8, { ...LBG, studs: false });
    }
    // Rounded tail
    k.curve(cx, DECK_Y0, DECK_Z1 + 3, DECK_W, 6, DECK_Y1 - DECK_Y0, { ...WHT, rot: [0, Math.PI, 0] });
    // Pylons tying the deck to the body
    for (const pz of [24, 52, 78]) {
      k.box(s * (BW / 2 + 2.5), -8, pz, 5.4, 8, 5, { ...DBG, studs: false });
      k.tile(s * (BW / 2 + 2.5), -3, pz, 3, 6, 0.4, ORG);
    }
  }

  // ===========================================================================================
  // ENGINE SECTION: round drum, X-pattern swept fins, five-nozzle cluster.
  // ===========================================================================================
  {
    k.cylZ(0, 0, Z_ENGINE_FWD + 4, 10, ENG_R, 13.0, { ...LBG, segments: 28 });
    k.cylZ(0, 0, Z_ENGINE_BACK, Z_ENGINE_BACK - Z_ENGINE_FWD - 4, ENG_R, ENG_R, { ...WHT, segments: 28 });
    k.cylZ(0, 0, Z_ENGINE_FWD + 12, 3, ENG_R + 0.4, ENG_R + 0.4, { ...TRQ, segments: 28 });
    k.cylZ(0, 0, Z_ENGINE_BACK - 2, 1.4, ENG_R + 0.4, ENG_R + 0.4, { ...LBG, segments: 28 });
    k.cylZ(0, 0, Z_ENGINE_BACK + 1.2, 1.2, ENG_R - 1, ENG_R - 0.6, { ...DBG, segments: 28 });
    // Panel strakes around the drum
    for (let i = 0; i < 12; i++) {
      const th = (i / 12) * TAU;
      if (i % 3 === 0) continue;
      k.radial(th, ENG_R - 0.3, ENG_R + 0.5, Z_ENGINE_BACK - 9, 2.2, 8, i % 2 ? LBG : DBG);
    }
    // Swept fins at the diagonals
    for (let q = 0; q < 4; q++) {
      const th = TAU / 8 + (q / 4) * TAU;
      k.radial(th, ENG_R - 0.5, ENG_R + 4, Z_ENGINE_BACK - 10, 1.4, 18, WHT);
      k.radial(th, ENG_R + 4, ENG_R + 8, Z_ENGINE_BACK - 8, 1.4, 13, WHT);
      k.radial(th, ENG_R + 8, ENG_R + 11, Z_ENGINE_BACK - 6, 1.4, 8, LBG);
      k.radial(th, ENG_R + 11, ENG_R + 11.8, Z_ENGINE_BACK - 6, 1.6, 8, TRQ);
      k.radial(th, ENG_R + 8.2, ENG_R + 10.6, Z_ENGINE_BACK - 2.8, 1.7, 1.4, ORG);
    }
    const nozzles: Array<[number, number, number]> = [[0, 0, 6.6]];
    for (let q = 0; q < 4; q++) {
      const th = TAU / 8 + (q / 4) * TAU;
      nozzles.push([Math.cos(th) * 10.4, Math.sin(th) * 10.4, 5.2]);
    }
    for (const [nx, ny, nr] of nozzles) {
      k.cylZ(nx, ny, Z_ENGINE_BACK + 2.6, 2.0, nr + 0.7, nr + 0.7, { ...LBG, segments: 18 });
      k.nozzle(nx, ny, Z_ENGINE_BACK + 1.8, nr * 0.84, nr, Z_STERN - Z_ENGINE_BACK - 1.8, {
        outerColor: 'WHITE',
        coreColor: 'TRANS_LIGHT_BLUE',
        coreMaterialOverride: engineMat,
        coreMaterialKey: 'aur_car_engine',
        ribs: 2,
        segments: 18,
      });
    }
    // Antenna cluster
    for (const [ax, az, al] of [[-2.4, 102, 8], [0, 106, 12], [2.4, 110, 6]] as const) {
      k.bar(ax, ENG_R - 0.4 + al / 2, az, al, 0.32, { ...LBG, axis: 'y' });
    }
  }

  // ===========================================================================================
  // HABITAT RING (turning pivot): hub collar, four spokes, segmented ring with window ribbons.
  // ===========================================================================================
  const ringAsm = new BrickAssembler({ studScale: S, detail: 'hero', seed: 4402, studSegments: 6 });
  const rk = new Kit(ringAsm);
  {
    rk.cylZ(0, 0, Z_RING + 7.6, 15.2, HUB_R, HUB_R, { ...LBG, segments: 28 });
    rk.cylZ(0, 0, Z_RING + 1.6, 3.2, HUB_R + 0.6, HUB_R + 0.6, { ...TRQ, segments: 28 });
    for (let i = 0; i < 16; i++) {
      const th = (i / 16) * TAU;
      rk.radial(th, HUB_R - 0.2, HUB_R + 0.6, Z_RING - 5, 2.2, 3, i % 2 ? WHT : DBG);
      rk.radial(th, HUB_R - 0.2, HUB_R + 0.6, Z_RING + 5, 2.2, 3, i % 2 ? WHT : DBG);
    }
    const N = 48;
    const chordOut = 2 * RING_OUT * Math.sin(Math.PI / N) + 0.25;
    const chordWin = 2 * 54 * Math.sin(Math.PI / N) * 0.62;
    const zf = Z_RING - RING_DEPTH / 2;
    const za = Z_RING + RING_DEPTH / 2;
    for (let i = 0; i < N; i++) {
      const th = (i / N) * TAU;
      const module = i % 6 === 3;
      rk.radial(th, RING_IN, RING_IN + 1.4, Z_RING, chordOut, RING_DEPTH + 0.8, LBG);
      rk.radial(th, RING_IN + 1.4, RING_OUT - 1.6, Z_RING, chordOut, RING_DEPTH, module ? LBG : WHT);
      // Outer rim: chamfered white edges either side of a turquoise running band.
      {
        const rx = Math.cos(th) * (RING_OUT - 1.6);
        const ry = Math.sin(th) * (RING_OUT - 1.6);
        const opts = { ...WHT, matte: false, studs: false, crestStuds: 0.5 / S };
        ringAsm.addSlope(rx / S, ry / PH, (Z_RING - 3.4) / S, chordOut / S, 3.2 / S, 1.6 / PH, { ...opts, rot: [0, 0, th - HALF_PI] });
        ringAsm.addSlope(rx / S, ry / PH, (Z_RING + 3.4) / S, chordOut / S, 3.2 / S, 1.6 / PH, { ...opts, rot: [0, Math.PI, HALF_PI - th] });
      }
      rk.radial(th, RING_OUT - 1.6, RING_OUT, Z_RING, chordOut, 3.6, i % 12 === 9 ? ORG : TRQ);
      for (const fz of [zf - 0.25, za + 0.25]) {
        rk.radial(th, 53.4, 55.0, fz, chordWin, 0.5, module ? TRQ : GLOW);
        rk.radial(th, RING_OUT - 1.2, RING_OUT - 0.2, fz, chordOut, 0.5, LBG);
      }
      if (module) {
        rk.radial(th, RING_OUT - 0.4, RING_OUT + 1.8, Z_RING, chordOut * 0.85, RING_DEPTH * 0.72, LBG);
        rk.radial(th, RING_OUT + 1.8, RING_OUT + 2.4, Z_RING, chordOut * 0.6, RING_DEPTH * 0.4, DBG);
        rk.radial(th, RING_OUT + 1.8, RING_OUT + 2.2, Z_RING - 2.9, chordOut * 0.7, 0.8, ORG);
      }
      // Inner (hub-facing) surface: a lit window band between two grey rails.
      if (!module && i % 12 !== 0) {
        const chordInWin = 2 * RING_IN * Math.sin(Math.PI / N) * 0.6;
        rk.radial(th, RING_IN - 0.3, RING_IN + 0.1, Z_RING, chordInWin, 2.2, GLOW);
      }
      for (const rz of [-3.4, 3.4]) {
        rk.radial(th, RING_IN - 0.4, RING_IN + 0.1, Z_RING + rz, chordOut * 0.98, 1.0, WHT);
      }
    }
    for (let sIdx = 0; sIdx < 4; sIdx++) {
      const th = TAU / 8 + (sIdx / 4) * TAU;
      rk.radial(th, HUB_R - 0.5, RING_IN + 0.5, Z_RING - 1.6, 2.4, 2.2, LBG);
      rk.radial(th, HUB_R - 0.5, RING_IN + 0.5, Z_RING + 1.6, 2.4, 2.2, LBG);
      rk.radial(th, HUB_R + 2, RING_IN - 2, Z_RING, 1.0, 1.0, GLOW);
      for (const rr of [22, 40]) rk.radial(th, rr, rr + 1.2, Z_RING, 2.8, 5.4, DBG);
      rk.radial(th, 29, 34.5, Z_RING, 5.4, 6.8, WHT);
      rk.radial(th, 30.4, 33.2, Z_RING - 3.5, 3.4, 0.4, GLOW);
      rk.radial(th, HUB_R - 0.2, HUB_R + 3, Z_RING, 5.6, 7, DBG);
      rk.radial(th, RING_IN - 3, RING_IN + 0.2, Z_RING, 5.6, 7, DBG);
    }
  }
  const ringBuilt = ringAsm.build('AuroraCarrier_HabitatRing');
  const ringPivot = new THREE.Group();
  ringPivot.name = 'AuroraCarrier_RingPivot';
  ringPivot.add(ringBuilt.group);

  // ===========================================================================================
  // Assemble hull + subsystems
  // ===========================================================================================
  const built = asm.build('AuroraCarrier');
  const root = built.group;
  root.add(ringPivot);
  const subsystems: SubsystemHandle[] = [];
  const turretMuzzles: THREE.Vector3[] = [];
  const subBoxes: THREE.Box3[] = [];
  const addSub = (sAsm: BrickAssembler, sub: SubsystemHandle): void => {
    root.add(sub.mesh);
    subsystems.push(sub);
    sub.mesh.updateMatrix();
    subBoxes.push(...sAsm.getPartBoxes(sub.mesh.matrix));
  };

  // --- Bridge: dorsal conning tower aft of the ring ---
  {
    const bridgeMat = getBrickMaterial('TRANS_LIGHT_BLUE', { emissive: 2.0, unique: true }) as THREE.MeshStandardMaterial;
    uniqueMats.push(bridgeMat);
    const BWIN: O = { color: 'TRANS_LIGHT_BLUE', materialOverride: bridgeMat, materialKey: 'aur_car_bridge', studs: false };
    const bAsm = new BrickAssembler({ studScale: S, detail: 'hero', seed: 4410, studSegments: 6 });
    const b = new Kit(bAsm);
    b.box(0, 0, 2, 14, 30, 2, { ...LBG, studs: false });
    b.box(0, 2, 3, 11, 24, 5, { ...WHT, studs: false });
    b.slope(0, 2, -11.5, 11, 5, 5, { ...WHT, crestStuds: 0.1 });
    b.box(0, 7, 4, 9.6, 20, 5, { ...WHT, studs: false });
    b.slope(0, 7, -8.5, 9.6, 5, 5, { ...WHT, crestStuds: 0.1 });
    b.box(0, 12, 5, 8.2, 16, 5, { ...LBG, studs: false });
    b.slope(0, 12, -5.5, 8.2, 5, 5, { ...LBG, crestStuds: 0.1 });
    b.box(0, 17, 5, 6, 10, 2, { ...DBG, studs: false });
    for (const s of [-1, 1] as const) {
      b.tile(s * 5.7, 3.4, 3, 0.4, 20, 1.2, TRQ);
      b.tile(s * 4.0, 13.6, 6, 0.4, 12, 0.9, GLOW);
    }
    // Bridge head
    b.box(0, 19, 4, 17, 12, 6, { ...WHT, studs: false });
    b.curve(0, 19, -3.5, 17, 3, 6, { ...WHT, segments: 4 });
    b.tile(0, 20.6, -5.2, 14.4, 0.6, 2.0, BWIN);
    for (const s of [-1, 1] as const) {
      b.tile(s * 8.7, 20.6, 3, 0.4, 10, 2.0, BWIN);
      b.tile(s * 8.7, 23.6, 4, 0.5, 11, 0.8, TRQ);
    }
    b.tile(0, 20.6, 10.2, 12, 0.4, 2.0, BWIN);
    b.box(0, 25, 4, 15, 10, 0.8, { ...LBG, studs: true, studStep: 1 });
    b.tile(0, 25.8, 0, 15, 1.6, 0.4, ORG);
    b.bar(-3.2, 25.8 + 5, 6, 10, 0.32, { ...LBG, axis: 'y' });
    b.bar(-3.2, 25.8 + 7, 6, 4, 0.22, { ...LBG, axis: 'x' });
    b.bar(3.0, 25.8 + 3, 7, 6, 0.32, { ...LBG, axis: 'y' });
    b.dish(0.5, 25.8, 4, 2.6, 0.9, { ...WHT, rot: [-0.5, 0, 0], segments: 12 });
    const sub = makeSubsystem(bAsm, {
      id: `${id}_bridge`,
      name: `${name} Conning Tower`,
      kind: 'bridge',
      parentId: id,
      localPos: new THREE.Vector3(0, BH / 2, 32),
      radius: 20,
      hp: 820,
      beaconMaterial: bridgeMat,
    });
    addSub(bAsm, sub);
  }

  // --- Shield emitter collars (teal glow) on the neck ahead of and behind the habitat ring ---
  COLLAR_Z.forEach((zPos, idx) => {
    const tealMat = getBrickMaterial('MEDIUM_AZURE', { emissive: 1.8, unique: true }) as THREE.MeshStandardMaterial;
    tealMat.color.set('#1FB5A4');
    tealMat.emissive.set('#20E8C4');
    uniqueMats.push(tealMat);
    const TEAL: O = { color: 'MEDIUM_AZURE', materialOverride: tealMat, materialKey: `aur_car_teal_${idx}`, studs: false };
    const yOff = 12;
    const cAsm = new BrickAssembler({ studScale: S, detail: 'hero', seed: 4420 + idx, studSegments: 6 });
    const N = 20;
    const chordIn = 2 * 9.8 * Math.sin(Math.PI / N) + 0.3;
    const chordMid = 2 * 12.4 * Math.sin(Math.PI / N) + 0.3;
    const chordCap = 2 * 13.4 * Math.sin(Math.PI / N) + 0.3;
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
      put(th, 8.2, 9.8, chordIn, 7.6, 0, DBG);
      put(th, 9.8, 12.4, chordMid, 3.8, 0, TEAL);
      for (const fz of [-2.9, 2.9]) {
        put(th, 9.6, 13.4, chordCap, 2.0, fz, i % 5 === 2 && fz < 0 ? ORG : WHT);
      }
    }
    for (const q of [0.25, 0.75, 1.25, 1.75]) {
      const th = q * Math.PI;
      put(th, 12.2, 15.0, 2.2, 2.2, 0, LBG);
      put(th, 15.0, 16.2, 1.5, 1.5, 0, TEAL);
    }
    const sub = makeSubsystem(cAsm, {
      id: `${id}_shield_${idx}`,
      name: `${name} Shield Emitter #${idx + 1}`,
      kind: 'shield_dome',
      parentId: id,
      localPos: new THREE.Vector3(0, yOff, zPos),
      radius: 15,
      hp: 500,
      beaconMaterial: tealMat,
    });
    addSub(cAsm, sub);
  });

  // --- Turrets: twin-barrel batteries (neck dorsal/ventral, body shoulders, deck edges) ---
  const turretSpots: Array<[number, number, number, boolean]> = [
    [0, NH / 2, -80, false],
    [0, -NH / 2, -80, true],
    [-8.6, BH / 2, 62, false],
    [8.6, BH / 2, 62, false],
    [-(DECK_X + 8), DECK_Y1, 24, false],
    [DECK_X + 8, DECK_Y1, 24, false],
    [-(DECK_X + 8), DECK_Y1, 72, false],
    [DECK_X + 8, DECK_Y1, 72, false],
  ];
  turretSpots.forEach(([tx, ty, tz, flip], idx) => {
    const tAsm = new BrickAssembler({ studScale: S, detail: 'hero', seed: 4430 + idx, studSegments: 6 });
    const t = new Kit(tAsm);
    t.cyl(0, 0, 0, 3.4, 3.2, 1.2, { ...WHT, segments: 14 });
    t.cyl(0, 1.0, 0, 3.5, 3.5, 0.4, { ...GUN, segments: 14 });
    t.dome(0, 1.4, 0.4, 2.8, 2.5, { ...WHT, segments: 14, rings: 4 });
    t.box(0, 1.6, -1.6, 3.6, 2.4, 1.8, { ...WHT, studs: false });
    t.bar(-0.9, 2.2, -4.6, 6.5, 0.36, { ...GUN, axis: 'z' });
    t.bar(0.9, 2.2, -4.6, 6.5, 0.36, { ...GUN, axis: 'z' });
    const localPos = new THREE.Vector3(tx, ty, tz);
    const muzzleOff = new THREE.Vector3(0, flip ? -2.2 : 2.2, -8.0);
    const sub = makeSubsystem(tAsm, {
      id: `${id}_turret_${idx}`,
      name: `${name} Battery #${idx + 1}`,
      kind: 'turret',
      parentId: id,
      localPos,
      radius: 7,
      hp: 320,
      muzzleOffset: muzzleOff,
    });
    if (flip) sub.mesh.rotation.z = Math.PI;
    addSub(tAsm, sub);
    turretMuzzles.push(localPos.clone().add(muzzleOff));
  });

  // ===========================================================================================
  // Connectivity, bounds, handle
  // ===========================================================================================
  ringPivot.updateMatrix();
  const allBoxes = [...asm.getPartBoxes(), ...ringAsm.getPartBoxes(ringPivot.matrix), ...subBoxes];
  const report = checkBoxesConnectivity(allBoxes, 0.3 * S);
  root.userData.brickPartCount = report.totalParts;
  root.userData.brickConnectivity = report;
  if (!report.connected) {
    console.warn(
      `[aurora-carrier] ${report.detachedCount} detached part(s) across ${report.componentCount} components`,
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
  // The ring turns, so its X/Y reach is the same in every direction.
  halfExtents.x = Math.max(halfExtents.x, RING_OUT + 2.4);
  halfExtents.y = Math.max(halfExtents.y, RING_OUT + 2.4);

  return {
    id,
    name,
    type: 'carrier',
    faction: 'light',
    root,
    subsystems,
    turretMuzzles,
    engineMeshes: built.engineMeshes,
    halfExtents,
    boundingRadius: Math.ceil(halfExtents.length()),
    hp: 3800,
    maxHp: 3800,
    shields: 2200,
    maxShields: 2200,
    destroyed: false,
    brickColors: built.brickColors,
    updateAnimation: (_dt, time) => {
      ringPivot.rotation.z = time * 0.07;
      engineMat.emissiveIntensity = 2.8 + Math.sin(time * 4.5) * 0.25;
      glowMat.emissiveIntensity = 1.55 + Math.sin(time * 1.3) * 0.12;
      for (const s of subsystems) {
        if (!s.destroyed && s.beaconMaterial) {
          s.beaconMaterial.emissiveIntensity = 1.8 + Math.sin(time * 3.2 + s.localPosition.z * 0.1) * 0.4;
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
