/**
 * Obsidian Dreadnought: the Armada's flagship-class capital ship.
 *
 * A twin-hull catamaran in the shard style. Two long parallel blade hulls with forward-raked
 * knife prows are tied together by three cross-links (forward gun bridge, mid-ship citadel,
 * aft engine block). A spinal siege cannon runs down the gap between the hulls and glows ember
 * at the muzzle. A narrow faceted command tower rises from the citadel.
 *
 * Built entirely from brick primitives at studScale 2.5, so 1 stud = 2.5 world units and
 * 1 plate = exactly 1 world unit. All layout numbers below are world units.
 */
import * as THREE from 'three';
import { BrickAssembler, type BrickPlacementOpts } from '../../bricks/BrickBuilder';
import type { BrickColorName } from '../../bricks/BrickPalette';
import { getBrickMaterial } from '../../bricks/BrickMaterials';
import type { CapitalShipHandle, SubsystemHandle, SubsystemKind } from '../../types';

const S = 2.5; // world units per stud (1 plate = 1 world unit)
const YO = -20; // vertical shift so the whole ship (keel to spire) is centred in its collision box

type XZ = readonly [number, number];
type Extra = Omit<Partial<BrickPlacementOpts>, 'color'>;

/** Thin wrapper that lets the layout below be written in world units. */
class WorldAsm {
  constructor(
    readonly a: BrickAssembler,
    readonly yo: number,
  ) {}

  private o(color: BrickColorName, extra?: Extra): BrickPlacementOpts {
    return { color, studs: false, matte: false, ...extra };
  }

  /** Box: centred on x/z, bottom at y. */
  box(x: number, y: number, z: number, w: number, d: number, h: number, c: BrickColorName, e?: Extra): void {
    this.a.addBrick(x / S, y + this.yo, z / S, w / S, d / S, h, this.o(c, e));
  }

  /** Studded plate/brick. */
  studded(x: number, y: number, z: number, w: number, d: number, h: number, c: BrickColorName, e?: Extra): void {
    this.a.addBrick(x / S, y + this.yo, z / S, w / S, d / S, h, this.o(c, { studs: true, ...e }));
  }

  /** Extruded convex polygon (points relative to x/z), bottom at y. */
  poly(x: number, y: number, z: number, pts: readonly XZ[], h: number, c: BrickColorName, e?: Extra): void {
    this.a.addPolygonPlate(
      x / S,
      y + this.yo,
      z / S,
      pts.map(([px, pz]) => [px / S, pz / S] as const),
      h,
      this.o(c, e),
    );
  }

  /**
   * Side-profile plate: a convex polygon drawn in the YZ plane as [heightAboveY, z] pairs,
   * extruded `t` thick across X and centred on x. Used for keel blades, stems and fins.
   */
  profile(x: number, y: number, z: number, pts: readonly XZ[], t: number, c: BrickColorName, e?: Extra): void {
    this.a.addPolygonPlate(
      (x + t / 2) / S,
      y + this.yo,
      z / S,
      pts.map(([ph, pz]) => [ph / S, pz / S] as const),
      t,
      { ...this.o(c, e), rot: [0, 0, Math.PI * 0.5] },
    );
  }

  /** Slope brick, high side toward +Z before rotation. */
  slope(
    x: number, y: number, z: number, w: number, d: number, h: number, c: BrickColorName,
    e?: Extra & { crestStuds?: number; inverted?: boolean },
  ): void {
    this.a.addSlope(x / S, y + this.yo, z / S, w / S, d / S, h, { ...this.o(c, e), crestStuds: e?.crestStuds ?? 0.12 });
  }

  /** Tapered wedge pointing toward -Z, bottom at y. */
  taper(
    x: number, y: number, z: number, wBack: number, wFront: number, hBack: number, hFront: number, d: number,
    c: BrickColorName, e?: Extra & { yFront?: number },
  ): void {
    this.a.addTaperedWedge(x / S, y + this.yo, z / S, wBack / S, wFront / S, hBack, hFront, d / S, {
      ...this.o(c, e),
      yFrontOffsetPlates: e?.yFront ?? 0,
    });
  }

  /** Bar along Z from z0 to z1, axis at height y. */
  barZ(x: number, y: number, z0: number, z1: number, r: number, c: BrickColorName, e?: Extra & { segments?: number }): void {
    const len = Math.abs(z1 - z0);
    this.a.addBar(x / S, y + this.yo, (z0 + z1) / 2 / S, len / S, r / S, { ...this.o(c, e), axis: 'z', segments: e?.segments });
  }

  /** Bar along X from x0 to x1, axis at height y. */
  barX(x0: number, x1: number, y: number, z: number, r: number, c: BrickColorName, e?: Extra & { segments?: number }): void {
    const len = Math.abs(x1 - x0);
    this.a.addBar((x0 + x1) / 2 / S, y + this.yo, z / S, len / S, r / S, { ...this.o(c, e), axis: 'x', segments: e?.segments });
  }

  /** Vertical mast standing on yBase. */
  mast(x: number, yBase: number, z: number, len: number, r: number, c: BrickColorName, e?: Extra & { segments?: number }): void {
    this.a.addBar(x / S, yBase + len / 2 + this.yo, z / S, len / S, r / S, { ...this.o(c, e), axis: 'y', segments: e?.segments ?? 6 });
  }

  /** Vertical cylinder/cone with base at yBase. */
  cyl(
    x: number, yBase: number, z: number, rb: number, rt: number, h: number, c: BrickColorName,
    e?: Extra & { segments?: number },
  ): void {
    this.a.addCylinder(x / S, yBase + this.yo, z / S, rb / S, rt / S, h, { ...this.o(c, e), segments: e?.segments });
  }

  /** Cylinder/cone lying along Z: starts at z0 and runs toward +Z (dir 1) or -Z (dir -1). */
  cylZ(
    x: number, y: number, z0: number, rStart: number, rEnd: number, len: number, dir: 1 | -1, c: BrickColorName,
    e?: Extra & { segments?: number },
  ): void {
    this.a.addCylinder(x / S, y + this.yo, z0 / S, rStart / S, rEnd / S, len, {
      ...this.o(c, e),
      rot: [dir * Math.PI * 0.5, 0, 0],
      segments: e?.segments,
    });
  }

  /** Ribbed grille tile, bottom at y. */
  grille(x: number, y: number, z: number, w: number, d: number, c: BrickColorName, e?: Extra): void {
    this.a.addGrille(x / S, y + this.yo, z / S, w / S, d / S, this.o(c, e));
  }

  /** Engine bell running from z0 toward +Z. */
  nozzle(
    x: number, y: number, z0: number, rOut: number, rExit: number, len: number,
    opts: { outer: BrickColorName; core: THREE.Material; coreKey: string; segments?: number; ribs?: number },
  ): void {
    this.a.addEngineNozzle(x / S, y + this.yo, z0 / S, rOut / S, rExit / S, len, {
      outerColor: opts.outer,
      coreColor: 'TRANS_ORANGE',
      coreMaterialOverride: opts.core,
      coreMaterialKey: opts.coreKey,
      segments: opts.segments ?? 14,
      ribs: opts.ribs ?? 2,
    });
  }
}

/** Quad sliver hugging the edge p0 -> p1 of a convex outline, `t` thick toward `inside`. */
function edgeSliver(p0: XZ, p1: XZ, t: number, inside: XZ): XZ[] {
  const dx = p1[0] - p0[0];
  const dz = p1[1] - p0[1];
  const len = Math.hypot(dx, dz) || 1;
  let nx = dz / len;
  let nz = -dx / len;
  if ((inside[0] - p0[0]) * nx + (inside[1] - p0[1]) * nz < 0) {
    nx = -nx;
    nz = -nz;
  }
  return [p0, p1, [p1[0] + nx * t, p1[1] + nz * t], [p0[0] + nx * t, p0[1] + nz * t]];
}

/** Elongated hexagon pointed fore and aft (a shard footprint). */
function shardHex(w: number, front: number, back: number, frontShoulder = 0.35, backShoulder = 0.5): XZ[] {
  return [
    [0, -front],
    [w, -front * frontShoulder],
    [w, back * backShoulder],
    [0, back],
    [-w, back * backShoulder],
    [-w, -front * frontShoulder],
  ];
}

/** Regular hexagon with a point toward -Z. */
function hexagon(r: number): XZ[] {
  const pts: XZ[] = [];
  for (let i = 0; i < 6; i++) {
    const a = (i / 6) * Math.PI * 2;
    pts.push([Math.sin(a) * r, -Math.cos(a) * r]);
  }
  return pts;
}

function makeSubsystem(
  asm: BrickAssembler,
  opts: {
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
  const built = asm.build(`Sub_${opts.id}`);
  built.group.position.copy(opts.localPos);
  const conn = asm.checkConnectivity();
  if (!conn.connected) {
    console.warn(`[dreadnought] subsystem ${opts.id} has ${conn.detachedCount} detached parts`);
  }
  return {
    id: opts.id,
    name: opts.name,
    kind: opts.kind,
    faction: 'dark',
    parentId: opts.parentId,
    mesh: built.group,
    localPosition: opts.localPos.clone(),
    worldPosition: opts.localPos.clone(),
    radius: opts.radius,
    hp: opts.hp,
    maxHp: opts.hp,
    destroyed: false,
    brickColors: built.brickColors,
    muzzleOffset: opts.muzzleOffset?.clone(),
    beaconMaterial: opts.beaconMaterial,
  };
}

interface HullLayer {
  y0: number;
  h: number;
  hw: number;
  tip: number;
  sh: number;
  color: BrickColorName;
}

const HULL_X = 52.5; // hull centreline |x|; hulls are 45 wide, leaving a 60 gap
const Z_STERN = 140;

export function buildDreadnought(id: string, name: string): CapitalShipHandle {
  const asm = new BrickAssembler({ studScale: S, detail: 'hero', seed: 4401, studSegments: 6 });
  const W = new WorldAsm(asm, YO);

  // ---- Unique animated materials --------------------------------------------------------
  const engineMat = getBrickMaterial('TRANS_ORANGE', { emissive: 2.6, unique: true }) as THREE.MeshStandardMaterial;
  const muzzleMat = getBrickMaterial('TRANS_ORANGE', { emissive: 1.5, unique: true }) as THREE.MeshStandardMaterial;
  const winMats = [0, 1, 2].map(
    () => getBrickMaterial('TRANS_ORANGE', { emissive: 1.4, unique: true }) as THREE.MeshStandardMaterial,
  );
  const uniqueMats: THREE.Material[] = [engineMat, muzzleMat, ...winMats];
  const win = (k: number): Extra => ({ materialOverride: winMats[k % 3], materialKey: `dn_win_${k % 3}` });
  const muzzle: Extra = { materialOverride: muzzleMat, materialKey: 'dn_muzzle' };

  /** Ember window row along both faces of a chevron front running from (±a, zs) to (0, zt). */
  const chevronRow = (
    cx0: number, a: number, zs: number, zt: number, y: number, tStep: number, k: number, tMax = 1,
  ): void => {
    const len = Math.hypot(a, zs - zt);
    const rotY = Math.atan2(zs - zt, a);
    for (const q of [-1, 1] as const) {
      const nx = (q * (zs - zt)) / len;
      const nz = -a / len;
      for (let t = tStep; t < Math.min(tMax, 1 - tStep * 0.5); t += tStep) {
        const x = cx0 + q * a * (1 - t) + nx * 0.15;
        const z = zs + (zt - zs) * t + nz * 0.15;
        W.box(x, y, z, 1.3, 0.5, 0.9, 'TRANS_ORANGE', { ...win(k), rot: [0, -q * rotY, 0] });
      }
    }
  };

  // ---- 1. Twin blade hulls ----------------------------------------------------------------
  const hullLayers: HullLayer[] = [
    { y0: -25, h: 4, hw: 8, tip: -100, sh: -40, color: 'DARK_BLUISH_GRAY' }, // 0 keel strip
    { y0: -21, h: 6, hw: 14, tip: -107, sh: -48, color: 'BLACK' }, // 1
    { y0: -15, h: 7, hw: 19.5, tip: -114, sh: -56, color: 'BLACK' }, // 2
    { y0: -8, h: 7, hw: 22.5, tip: -121, sh: -62, color: 'BLACK' }, // 3 lower chine belt
    { y0: -1, h: 2.5, hw: 20.5, tip: -123, sh: -63, color: 'BLACK' }, // 4 trench core
    { y0: 1.5, h: 6.5, hw: 22.5, tip: -127, sh: -64, color: 'BLACK' }, // 5 upper chine belt
    { y0: 8, h: 6, hw: 19, tip: -134, sh: -68, color: 'BLACK' }, // 6
    { y0: 14, h: 5, hw: 15, tip: -141, sh: -72, color: 'DARK_BLUISH_GRAY' }, // 7
    { y0: 19, h: 4, hw: 11, tip: -148, sh: -76, color: 'DARK_BLUISH_GRAY' }, // 8 dorsal deck
  ];
  const sternFor = (i: number): number => (i === 0 ? 134 : Z_STERN);
  const SEG = 24;
  const Y_DECK = 23;
  const T1H = 9; // dorsal terrace heights
  const T2H = 4;
  const T3H = 3;
  // Belt bays: window groups of 10 with a rib in every 11th slot
  const WIN_Z0 = -54;
  const WIN_STEP = 2.6;
  const ribZs: number[] = [];
  for (let n = 10; WIN_Z0 + n * WIN_STEP < 132; n += 11) ribZs.push(WIN_Z0 + n * WIN_STEP);

  for (const side of [-1, 1] as const) {
    const cx = side * HULL_X;
    hullLayers.forEach((L, i) => {
      const zEnd = sternFor(i);
      // Prow piece (a stacked wedge plate)
      W.poly(cx, L.y0, 0, [[-L.hw, L.sh], [L.hw, L.sh], [0.6, L.tip], [-0.6, L.tip]], L.h, L.color);
      // Parallel run split into staggered brick-bond segments with real seams
      let z = L.sh;
      let first = true;
      while (z < zEnd - 0.5) {
        const len = Math.min(first && i % 2 === 1 ? SEG * 0.5 : SEG, zEnd - z);
        W.box(cx, L.y0, z + len / 2 + 0.1, L.hw * 2, len - 0.2, L.h, L.color);
        z += len;
        first = false;
      }
    });

    // Raked stem blade: fills the stacked prow steps with one clean forward-leaning knife line.
    W.profile(cx, -25, 0, [[0, -100], [48, -148], [48, -139], [0, -91]], 2.6, 'BLACK');
    W.profile(cx, -25, 0, [[0, -100.6], [48, -148.6], [48, -146.4], [0, -98.4]], 1.4, 'LIGHT_BLUISH_GRAY');

    // Ventral keel: two stacked shard blades, deepest under mid-ship.
    W.profile(cx, -25, 0, [[0, -86], [0, 130], [-4, 120], [-6.5, 76], [-6.5, 0], [-3.5, -54]], 10, 'BLACK');
    W.profile(cx, -25, 0, [[0, -44], [0, 108], [-6, 96], [-10.5, 56], [-10.5, 18], [-7, -16]], 4.6, 'DARK_BLUISH_GRAY');

    // Faceted shoulders: slopes on the upper steps, inverted slopes under the belly.
    const steps: { lower: number; upper: number; inv: boolean; color: BrickColorName; inset: number }[] = [
      { lower: 5, upper: 6, inv: false, color: 'BLACK', inset: 1.3 },
      { lower: 6, upper: 7, inv: false, color: 'DARK_BLUISH_GRAY', inset: 0 },
      { lower: 3, upper: 2, inv: true, color: 'BLACK', inset: 1.2 },
      { lower: 2, upper: 1, inv: true, color: 'BLACK', inset: 0 },
      { lower: 1, upper: 0, inv: true, color: 'DARK_BLUISH_GRAY', inset: 0 },
    ];
    for (const st of steps) {
      const A = hullLayers[st.lower];
      const B = hullLayers[st.upper];
      const a = A.hw - st.inset;
      const b = B.hw;
      const zStart = Math.max(A.sh, B.sh) + 1;
      const zEnd = Math.min(sternFor(st.lower), sternFor(st.upper));
      for (const q of [-1, 1] as const) {
        let z = zStart;
        while (z < zEnd - 1) {
          const len = Math.min(20, zEnd - z);
          const xC = cx + q * (a + b) / 2;
          if (!st.inv) {
            W.slope(xC, A.y0 + A.h, z + len / 2, len - 0.2, a - b, B.h, st.color, { rot: [0, -q * Math.PI * 0.5, 0] });
          } else {
            W.slope(xC, B.y0, z + len / 2, len - 0.2, a - b, B.h, st.color, {
              rot: [0, -q * Math.PI * 0.5, 0],
              inverted: true,
            });
          }
          z += len;
        }
      }
    }

    // Light grey edge plating: the ledges left beside the shoulder and belly facets, plus prow edges.
    {
      const U = hullLayers[5];
      const Lo = hullLayers[3];
      for (const q of [-1, 1] as const) {
        let z = U.sh + 1;
        while (z < Z_STERN - 1) {
          const len = Math.min(16, Z_STERN - z);
          W.box(cx + q * (U.hw - 0.65), U.y0 + U.h, z + len / 2, 1.3, len - 0.25, 0.6, 'LIGHT_BLUISH_GRAY');
          W.box(cx + q * (Lo.hw - 0.6), Lo.y0 - 0.6, z + len / 2, 1.2, len - 0.25, 0.6, 'DARK_BLUISH_GRAY');
          z += len;
        }
      }
      for (const li of [5, 8]) {
        const P = hullLayers[li];
        for (const q of [-1, 1] as const) {
          const p0: XZ = [q * P.hw, P.sh];
          const p1: XZ = [q * 0.6, P.tip];
          W.poly(cx, P.y0 + P.h, 0, edgeSliver(p0, p1, 1.3, [0, P.sh]), 0.6, 'LIGHT_BLUISH_GRAY');
        }
      }
    }

    // Prow faces: window rows, a red trench line and dark underside edge slivers.
    {
      const U = hullLayers[5];
      const Lo = hullLayers[3];
      const T = hullLayers[4];
      chevronRow(cx, U.hw, U.sh, U.tip, 4.2, 0.028, 0, 0.62);
      chevronRow(cx, Lo.hw, Lo.sh, Lo.tip, -5.2, 0.03, 1, 0.55);
      for (const q of [-1, 1] as const) {
        const p0: XZ = [q * T.hw, T.sh];
        const p1: XZ = [q * (T.hw + (0.6 - T.hw) * 0.7), T.sh + (T.tip - T.sh) * 0.7];
        W.poly(cx, T.y0, 0, edgeSliver(p0, p1, -0.9, [0, T.sh]), T.h, 'DARK_RED');
        for (const li of [3, 2]) {
          const P = hullLayers[li];
          W.poly(cx, P.y0 - 0.6, 0, edgeSliver([q * P.hw, P.sh], [q * 0.6, P.tip], 1.2, [0, P.sh]), 0.6, 'DARK_BLUISH_GRAY');
        }
      }
    }

    // Recessed DARK_RED trench along the belt, both faces.
    {
      const T = hullLayers[4];
      for (const q of [-1, 1] as const) {
        let z = T.sh + 2;
        while (z < Z_STERN - 1) {
          const len = Math.min(18, Z_STERN - z);
          W.box(cx + q * (T.hw + 0.45), T.y0, z + len / 2, 0.9, len - 0.4, T.h, 'DARK_RED');
          z += len;
        }
      }
    }

    // Window ribbons above and below the trench on both faces, in bays split by armour ribs.
    for (const q of [-1, 1] as const) {
      const xFace = cx + q * 22.5;
      const hidden = (z: number): boolean =>
        q === -side && ((z > -62 && z < -35) || (z > -10 && z < 60) || z > 90);
      for (const [yRow, phase] of [[4.2, 0], [-5.2, 1]] as const) {
        let n = 0;
        for (let z = WIN_Z0; z < 132; z += WIN_STEP, n++) {
          if (n % 11 === 10 || hidden(z)) continue;
          W.box(xFace, yRow, z, 0.5, 1.3, 0.9, 'TRANS_ORANGE', win(Math.floor(n / 11) + phase));
        }
      }
      for (const zr of ribZs) {
        if (hidden(zr)) continue;
        W.box(xFace + q * 0.2, -8, zr, 1.2, 1.6, 16, 'DARK_BLUISH_GRAY');
      }
      // per-bay armour plates and vent boxes
      for (let b = 0; b < ribZs.length; b++) {
        const z0 = b === 0 ? WIN_Z0 - 2 : ribZs[b - 1];
        const zm = (z0 + ribZs[b]) / 2;
        if (hidden(zm)) continue;
        W.box(xFace + q * 0.15, 5.8, zm + (b % 2 === 0 ? -3 : 3), 0.8, 12 + (b % 3) * 3, 1.6, 'DARK_BLUISH_GRAY');
        W.box(xFace + q * 0.2, -7.7, zm - 7, 0.9, 3.2, 1.6, 'GUNMETAL');
        W.box(xFace + q * 0.2, -7.7, zm + 4 + (b % 2) * 3, 0.9, 5, 1.2, 'GUNMETAL');
      }
    }

    // Dorsal deck: red-lined spine ridge with stud patches and edge plating.
    {
      const D = hullLayers[8];
      W.poly(cx, Y_DECK, 0, [[-7.2, -84], [7.2, -84], [0.5, -126], [-0.5, -126]], 0.8, 'DARK_RED');
      W.box(cx, Y_DECK, 26, 14.4, 220, 0.8, 'DARK_RED');
      W.poly(cx, Y_DECK + 0.8, 0, [[-6, -84], [6, -84], [0.5, -128], [-0.5, -128]], 2.7, 'BLACK');
      let z = -84;
      while (z < 136) {
        const len = Math.min(22, 136 - z);
        W.box(cx, Y_DECK + 0.8, z + len / 2 + 0.1, 12, len - 0.2, 2.7, 'BLACK');
        z += len;
      }
      W.mast(cx, Y_DECK + 4.5, -116, 6, 0.3, 'GUNMETAL');
      W.mast(cx - 1.4, Y_DECK + 4.5, -112, 3.5, 0.35, 'GUNMETAL');
      for (const zp of [-104, -76, 126]) {
        W.studded(cx, Y_DECK + 3.5, zp, 7.5, zp < -90 ? 7.5 : 10, 1, 'DARK_BLUISH_GRAY');
      }
      for (const q of [-1, 1] as const) {
        let ze = D.sh + 1;
        while (ze < Z_STERN - 1) {
          const len = Math.min(14, Z_STERN - ze);
          W.box(cx + q * (D.hw - 0.6), Y_DECK, ze + len / 2, 1.2, len - 0.25, 0.6, 'LIGHT_BLUISH_GRAY');
          ze += len;
        }
        for (const zg of [-64, -36, 112, 130]) {
          W.grille(cx + q * 8.6, Y_DECK, zg, 2.2, 6, 'DARK_BLUISH_GRAY');
        }
        for (const [zv, lv] of [[-92, 5], [-80, 3], [-50, 4]] as const) {
          W.box(cx + q * 7.9, Y_DECK, zv, 1.6, lv, 1.4, 'GUNMETAL');
        }
        W.box(cx + q * 6.4, Y_DECK + 3.5, -96, 0.8, 18, 0.6, 'DARK_RED');
      }
    }

    // Stepped armour citadel on each hull deck (three terraces with chevron fronts).
    {
      const t1: XZ[] = [[-10.4, 104], [10.4, 104], [10.4, -16], [0, -32], [-10.4, -16]];
      const t2: XZ[] = [[-7.6, 94], [7.6, 94], [7.6, -2], [0, -14], [-7.6, -2]];
      const t3: XZ[] = [[-4.6, 82], [4.6, 82], [4.6, 8], [0, 0], [-4.6, 8]];
      W.poly(cx, Y_DECK, 0, t1, T1H, 'BLACK');
      W.poly(cx, Y_DECK + T1H, 0, t2, T2H, 'DARK_BLUISH_GRAY');
      W.poly(cx, Y_DECK + T1H + T2H, 0, t3, T3H, 'BLACK');
      for (const q of [-1, 1] as const) {
        W.poly(cx, Y_DECK + T1H, 0, edgeSliver([q * 10.4, -16], [0, -32], 1.3, [0, 0]), 0.6, 'LIGHT_BLUISH_GRAY');
        W.poly(cx, Y_DECK + T1H + T2H, 0, edgeSliver([q * 7.6, -2], [0, -14], 1.2, [0, 20]), 0.5, 'LIGHT_BLUISH_GRAY');
        // terrace side faces: red trench line and an ember window ribbon
        W.box(cx + q * 10.55, Y_DECK + 1.2, 44, 0.5, 116, 1.2, 'DARK_RED');
        let n = 0;
        for (let z = -12; z < 102; z += 2.6, n++) {
          if (n % 9 === 8) continue;
          W.box(cx + q * 10.45, Y_DECK + 3.8, z, 0.5, 1.3, 0.9, 'TRANS_ORANGE', win(Math.floor(n / 9) + 2));
          W.box(cx + q * 10.45, Y_DECK + 6.6, z, 0.5, 1.3, 0.9, 'TRANS_ORANGE', win(Math.floor(n / 9) + 1));
        }
      }
      chevronRow(cx, 10.4, -16, -32, Y_DECK + 3.8, 0.15, 0);
      chevronRow(cx, 10.4, -16, -32, Y_DECK + 6.6, 0.15, 1);
      // terrace top plating: light edge strips on the first step, stud strips on the second
      for (const q of [-1, 1] as const) {
        for (let z = -14; z < 102; z += 15) {
          W.box(cx + q * 9.75, Y_DECK + T1H, z + 7, 1.3, 14.6, 0.6, 'LIGHT_BLUISH_GRAY');
        }
        for (const zs of [10, 40, 66]) {
          W.studded(cx + q * 6.1, Y_DECK + T1H + T2H, zs, 2.5, 10, 1, 'DARK_BLUISH_GRAY');
        }
        W.box(cx + q * 8.9, Y_DECK + T1H, 30, 1.4, 4, 1.6, 'GUNMETAL');
        W.box(cx + q * 8.9, Y_DECK + T1H, 58, 1.4, 6, 1.2, 'GUNMETAL');
      }
      // aft terrace stud field and antenna cluster
      W.studded(cx, Y_DECK + T1H + T2H, 88, 10, 10, 1, 'DARK_BLUISH_GRAY');
      W.mast(cx - 3, Y_DECK + T1H + T2H + T3H, 72, 9, 0.35, 'GUNMETAL');
      W.mast(cx + 1.5, Y_DECK + T1H + T2H + T3H, 76, 14, 0.3, 'GUNMETAL');
      W.mast(cx + 3.2, Y_DECK + T1H + T2H + T3H, 70, 6, 0.4, 'GUNMETAL');
    }

    // Outer flank sponsons that carry the flank turrets.
    for (const zs of [-20, 55]) {
      const xo = cx + side * 22.5;
      W.poly(xo, -7, zs, [[0, -10], [side * 9.5, -7], [side * 13, 0], [side * 9.5, 7.5], [0, 10]], 13, 'BLACK');
      W.poly(xo, 6, zs, [[0, -7.5], [side * 8.5, -5.5], [side * 11.5, 0], [side * 8.5, 6], [0, 8]], 1, 'DARK_BLUISH_GRAY');
      W.poly(xo, -8.2, zs, [[0, -8], [side * 8, -5.5], [side * 10.5, 0], [side * 8, 6], [0, 8]], 1.2, 'DARK_BLUISH_GRAY');
      W.poly(xo, -1.5, zs, edgeSliver([side * 9.5, -7], [side * 13, 0], -0.6, [0, 0]), 2, 'DARK_RED');
      W.poly(xo, -1.5, zs, edgeSliver([side * 13, 0], [side * 9.5, 7.5], -0.6, [0, 0]), 2, 'DARK_RED');
    }

    // Stern: engine frame plate and the nozzle cluster (2 large + 5 small per hull).
    W.box(cx, -18, Z_STERN + 0.6, 38, 1.2, 30, 'DARK_BLUISH_GRAY');
    // stern face trim: light edge on the frame, red trench return and vent grilles above
    W.box(cx, 12.2, Z_STERN + 1.3, 38, 0.6, 0.8, 'LIGHT_BLUISH_GRAY');
    W.box(cx, -1, Z_STERN + 1.3, 41, 0.5, 2.5, 'DARK_RED');
    for (const dx of [-5.5, 5.5]) {
      W.grille(cx + dx, 17.5, Z_STERN - 0.4, 6, 2.4, 'DARK_BLUISH_GRAY', { rot: [Math.PI * 0.5, 0, 0] });
    }
    for (const dx of [-10, 10]) {
      W.nozzle(cx + dx, -1, Z_STERN - 6, 8.2, 7.6, 15, { outer: 'DARK_BLUISH_GRAY', core: engineMat, coreKey: 'dn_engine', segments: 16 });
    }
    for (const dx of [-11, 0, 11]) {
      W.nozzle(cx + dx, 12, Z_STERN - 3, 3.2, 2.9, 9, { outer: 'DARK_BLUISH_GRAY', core: engineMat, coreKey: 'dn_engine', segments: 10, ribs: 1 });
    }
    for (const dx of [-6.5, 6.5]) {
      W.nozzle(cx + dx, -15, Z_STERN - 3, 3.0, 2.7, 8, { outer: 'DARK_BLUISH_GRAY', core: engineMat, coreKey: 'dn_engine', segments: 10, ribs: 1 });
    }
  }

  // ---- 2. Forward gun bridge ----------------------------------------------------------------
  {
    const core: XZ[] = [[-31.5, -37], [31.5, -37], [31.5, -52], [0, -63], [-31.5, -52]];
    W.poly(0, -12, 0, [[-26, -39], [26, -39], [26, -50], [0, -59], [-26, -50]], 2.5, 'DARK_BLUISH_GRAY');
    W.poly(0, -9.5, 0, core, 15.5, 'BLACK');
    W.poly(0, 6, 0, [[-27, -39], [27, -39], [27, -51], [0, -60.5], [-27, -51]], 4, 'DARK_BLUISH_GRAY');
    W.poly(0, 10, 0, [[-20, -41], [20, -41], [20, -50], [0, -57], [-20, -50]], 1.5, 'BLACK');
    for (const q of [-1, 1] as const) {
      W.poly(0, 6, 0, edgeSliver([q * 31.5, -52], [0, -63], 1.4, [0, -45]), 0.6, 'LIGHT_BLUISH_GRAY');
    }
    chevronRow(0, 31.5, -52, -63, 2.5, 0.07, 1);
    chevronRow(0, 31.5, -52, -63, -1.5, 0.07, 2);
  }

  // ---- 3. Mid-ship citadel ---------------------------------------------------------------
  {
    W.poly(0, -17, 0, [[-26, 54], [26, 54], [26, -2], [0, -16], [-26, -2]], 7, 'DARK_BLUISH_GRAY');
    W.poly(0, -10, 0, [[-31.5, 58], [31.5, 58], [31.5, -6], [0, -24], [-31.5, -6]], 26, 'BLACK');
    W.poly(0, 16, 0, [[-42, 56], [42, 56], [42, -1], [0, -19], [-42, -1]], 6, 'BLACK');
    W.poly(0, 22, 0, [[-30, 52], [30, 52], [30, 4], [0, -10], [-30, 4]], 5, 'DARK_BLUISH_GRAY');
    W.poly(0, 27, 0, [[-20, 48], [20, 48], [20, 12], [0, 2], [-20, 12]], 4, 'BLACK');
    for (const q of [-1, 1] as const) {
      W.poly(0, 16, 0, edgeSliver([q * 31.5, -6], [0, -24], 1.4, [0, 20]), 0.6, 'LIGHT_BLUISH_GRAY');
      W.poly(0, 22, 0, edgeSliver([q * 42, -1], [0, -19], 1.4, [0, 20]), 0.6, 'LIGHT_BLUISH_GRAY');
      W.poly(0, 27, 0, edgeSliver([q * 30, 4], [0, -10], 1.4, [0, 20]), 0.6, 'LIGHT_BLUISH_GRAY');
      W.poly(0, 31, 0, edgeSliver([q * 20, 12], [0, 2], 1.2, [0, 20]), 0.5, 'LIGHT_BLUISH_GRAY');
      // Antenna clusters on the top terrace corners
      W.mast(q * 16, 31, 44.5, 10, 0.35, 'GUNMETAL');
      W.mast(q * 18, 31, 46.5, 6, 0.4, 'GUNMETAL');
      W.mast(q * 13.5, 31, 46.5, 14, 0.3, 'GUNMETAL');
      // flanking shard pylons beside the command tower
      W.poly(q * 13, 31, 35, shardHex(2.6, 7, 5), 9, 'BLACK');
      W.poly(q * 13, 40, 34.6, shardHex(1.9, 5.6, 4), 3, 'DARK_BLUISH_GRAY');
      W.cyl(q * 13, 43, 34.8, 1.6, 0, 6, 'BLACK', { segments: 5 });
      // Grilles on the terrace
      W.grille(q * 24, 27, 30, 4, 10, 'DARK_BLUISH_GRAY');
      // red trench band across the chevron front
      W.poly(0, 3.6, 0, edgeSliver([q * 31.5, -6], [0, -24], -0.8, [0, 20]), 1.4, 'DARK_RED');
    }
    chevronRow(0, 31.5, -6, -24, 7, 0.065, 2);
    chevronRow(0, 31.5, -6, -24, 0.5, 0.065, 0);
    chevronRow(0, 42, -1, -19, 18.5, 0.06, 1);
  }

  // ---- 4. Aft engine block -----------------------------------------------------------------
  {
    W.poly(0, -16, 0, [[-31.5, 141], [31.5, 141], [31.5, 98], [0, 90], [-31.5, 98]], 32, 'BLACK');
    W.box(0, -20, 118, 52, 40, 4, 'DARK_BLUISH_GRAY');
    W.poly(0, 16, 0, [[-44, 139], [44, 139], [44, 100], [0, 94], [-44, 100]], 5, 'BLACK');
    W.box(0, 21, 120, 46, 30, 3, 'DARK_BLUISH_GRAY');
    for (const q of [-1, 1] as const) {
      W.poly(0, 21, 0, edgeSliver([q * 44, 100], [0, 94], 1.4, [0, 120]), 0.6, 'LIGHT_BLUISH_GRAY');
      W.grille(q * 12, 24, 125, 10, 12, 'DARK_BLUISH_GRAY');
      W.mast(q * 20, 24, 128, 7, 0.4, 'GUNMETAL');
    }
    // Rear reactor vent: glowing slats behind gunmetal louvres
    W.box(0, -12, Z_STERN + 0.8, 44, 1.2, 24, 'GUNMETAL');
    for (const y of [-8, -2, 4]) {
      W.box(0, y, Z_STERN + 1.4, 34, 0.8, 2.2, 'TRANS_ORANGE', { materialOverride: engineMat, materialKey: 'dn_engine', isEngine: true });
      W.box(0, y + 2.4, Z_STERN + 1.8, 36, 1.2, 1.4, 'DARK_BLUISH_GRAY');
    }
  }

  // ---- 5. Spinal siege cannon ----------------------------------------------------------------
  {
    const CY = -2;
    // main barrel from the muzzle brake back into the citadel
    W.barZ(0, CY, -112, -8, 6, 'GUNMETAL', { segments: 8 });
    // coil rings
    for (let z = -104, i = 0; z < -64; z += 8, i++) {
      W.barZ(0, CY, z, z + 2.4, 7.3, i % 2 === 0 ? 'BLACK' : 'DARK_RED', { segments: 8 });
    }
    // collars where it passes the gun bridge and citadel
    W.barZ(0, CY, -65.5, -61.5, 8.4, 'DARK_BLUISH_GRAY', { segments: 8 });
    W.barZ(0, CY, -38, -34, 8.4, 'DARK_BLUISH_GRAY', { segments: 8 });
    W.barZ(0, CY, -27, -22, 8.8, 'DARK_BLUISH_GRAY', { segments: 8 });
    // muzzle brake
    // muzzle brake: a hollow octagonal ring of plates with the ember core recessed inside
    {
      const rIn = 4.6;
      const rOut = 8.8;
      const face = 2 * rOut * Math.tan(Math.PI / 8);
      for (let k = 0; k < 8; k++) {
        const phi = (k / 8) * Math.PI * 2 + Math.PI / 8;
        W.box(Math.cos(phi) * rIn, CY + Math.sin(phi) * rIn, -118, face, 13, rOut - rIn, 'DARK_BLUISH_GRAY', {
          rot: [0, 0, phi - Math.PI / 2],
        });
        // radial vent slot on the muzzle face
        W.box(Math.cos(phi) * 5.6, CY + Math.sin(phi) * 5.6, -124.6, 1.1, 0.5, 2.3, 'BLACK', {
          rot: [0, 0, phi - Math.PI / 2],
        });
      }
      // hollow DARK_RED band and slotted vents around the brake
      const bandFace = 2 * 9.7 * Math.tan(Math.PI / 8);
      for (let k = 0; k < 8; k++) {
        const phi = (k / 8) * Math.PI * 2 + Math.PI / 8;
        W.box(Math.cos(phi) * 8.6, CY + Math.sin(phi) * 8.6, -121, bandFace, 2.2, 1.1, 'DARK_RED', {
          rot: [0, 0, phi - Math.PI / 2],
        });
        W.box(Math.cos(phi) * 8.6, CY + Math.sin(phi) * 8.6, -115.5, 2.2, 4.5, 0.5, 'TRANS_ORANGE', {
          ...muzzle,
          rot: [0, 0, phi - Math.PI / 2],
        });
      }
      W.barZ(0, CY, -111.5, -109, 9.4, 'DARK_RED', { segments: 8 });
      W.barZ(0, CY, -120, -111.5, 4.7, 'BLACK', { segments: 8 });
      W.cylZ(0, CY, -120, 4.5, 4.5, 0.6, -1, 'TRANS_ORANGE', { ...muzzle, segments: 16 });
      W.cylZ(0, CY, -120.6, 2.9, 2.9, 0.5, -1, 'GUNMETAL', { segments: 8 });
      W.cylZ(0, CY, -121.1, 2.0, 0.5, 2.2, -1, 'TRANS_ORANGE', { ...muzzle, segments: 8 });
    }
    // aft accelerator section between the citadel and engine block
    W.barZ(0, CY, 56, 94, 8, 'BLACK', { segments: 8 });
    for (let z = 61; z < 90; z += 7) {
      W.barZ(0, CY, z, z + 1.6, 8.7, 'TRANS_ORANGE', { ...muzzle, segments: 8 });
      W.barZ(0, CY, z + 1.6, z + 3.4, 9.2, 'GUNMETAL', { segments: 8 });
    }
  }

  // ---- Build the hull ---------------------------------------------------------------------
  const conn = asm.checkConnectivity();
  if (!conn.connected) {
    console.warn(`[dreadnought] hull has ${conn.detachedCount} detached parts in ${conn.componentCount} components`);
  }
  const built = asm.build(`Dreadnought_${id}`);
  const root = built.group;

  const subsystems: SubsystemHandle[] = [];
  const turretMuzzles: THREE.Vector3[] = [];

  // ---- Command tower (bridge) --------------------------------------------------------------
  {
    const slitMat = getBrickMaterial('TRANS_ORANGE', { emissive: 1.9, unique: true }) as THREE.MeshStandardMaterial;
    uniqueMats.push(slitMat);
    const bAsm = new BrickAssembler({ studScale: S, detail: 'hero', seed: 4410, studSegments: 6 });
    const CEN = 20; // tower visual centre above its base
    const B = new WorldAsm(bAsm, -CEN);
    const tiers: { y: number; h: number; hex: XZ[]; dz: number; c: BrickColorName; edge: boolean }[] = [
      { y: 0, h: 2.5, hex: shardHex(10, 18, 15), dz: 0, c: 'BLACK', edge: true },
      { y: 2.5, h: 10, hex: shardHex(7, 15.5, 12.5), dz: 0, c: 'DARK_BLUISH_GRAY', edge: true },
      { y: 12.5, h: 9, hex: shardHex(5.8, 15, 10.5), dz: -0.9, c: 'BLACK', edge: true },
      { y: 21.5, h: 8, hex: shardHex(4.8, 14.4, 8.8), dz: -1.8, c: 'DARK_BLUISH_GRAY', edge: true },
      { y: 29.5, h: 1.5, hex: shardHex(4.0, 13.2, 7.8), dz: -2.2, c: 'BLACK', edge: false },
      { y: 31, h: 3.5, hex: shardHex(5.2, 15.2, 9.0), dz: -2.4, c: 'BLACK', edge: true },
      { y: 34.5, h: 1.2, hex: shardHex(3.8, 11.5, 6.8), dz: -2.4, c: 'DARK_BLUISH_GRAY', edge: false },
    ];
    for (const t of tiers) {
      B.poly(0, t.y, t.dz, t.hex, t.h, t.c);
      if (t.edge) {
        // light lines up the two front facets at the top of each tier
        B.poly(0, t.y + t.h, t.dz, edgeSliver(t.hex[5], t.hex[0], 0.9, [0, 0]), 0.5, 'LIGHT_BLUISH_GRAY');
        B.poly(0, t.y + t.h, t.dz, edgeSliver(t.hex[0], t.hex[1], 0.9, [0, 0]), 0.5, 'LIGHT_BLUISH_GRAY');
      }
    }
    // the glowing slit wraps the two front facets under the crown's brow
    const f = shardHex(4.7, 14.1, 8.3);
    for (const [p0, p1] of [[f[5], f[0]], [f[0], f[1]]] as const) {
      B.poly(0, 29.65, -2.2, edgeSliver(p0, p1, 0.9, [0, 0]), 1.2, 'TRANS_ORANGE', { materialOverride: slitMat, materialKey: 'dn_slit' });
    }
    // vertical knife edge down the tower front
    B.profile(0, 2.5, 0, [[0, -15.9], [27, -16.8], [27, -15.9], [0, -15.0]], 1.0, 'LIGHT_BLUISH_GRAY');
    // spire and antenna cluster
    B.cyl(0, 35.7, 0, 2.6, 0, 9, 'BLACK', { segments: 6 });
    B.mast(-2.0, 35.7, 3.4, 7, 0.3, 'GUNMETAL');
    B.mast(2.1, 35.7, 4.0, 9, 0.25, 'GUNMETAL');
    B.mast(0, 35.7, 5.2, 4.5, 0.4, 'GUNMETAL');
    B.barX(-3.2, 3.2, 41, 4.0, 0.22, 'GUNMETAL');
    const localPos = new THREE.Vector3(0, 31 + YO + CEN, 30);
    const sub = makeSubsystem(bAsm, {
      id: `${id}_bridge`,
      name: `${name} Command Tower`,
      kind: 'bridge',
      parentId: id,
      localPos,
      radius: 22,
      hp: 900,
      beaconMaterial: slitMat,
    });
    root.add(sub.mesh);
    subsystems.push(sub);
  }

  // ---- Shield emitter arrays ----------------------------------------------------------------
  for (const [idx, side] of ([-1, 1] as const).entries()) {
    const crystalMat = getBrickMaterial('TRANS_RED', { emissive: 1.25, unique: true }) as THREE.MeshStandardMaterial;
    uniqueMats.push(crystalMat);
    const dAsm = new BrickAssembler({ studScale: S, detail: 'hero', seed: 4420 + idx, studSegments: 6 });
    const D = new WorldAsm(dAsm, 0);
    const glow: Extra = { materialOverride: crystalMat, materialKey: 'dn_crystal' };
    D.poly(0, 0, 0, hexagon(8.6), 2.6, 'BLACK');
    D.poly(0, 2.6, 0, hexagon(7.0), 1.4, 'DARK_BLUISH_GRAY');
    D.poly(0, 4.0, 0, hexagon(4.6), 1.0, 'BLACK');
    for (const [px, pz] of hexagon(7.6)) {
      D.cyl(px, 2.6, pz, 0.8, 0.12, 4.2, 'DARK_BLUISH_GRAY', { segments: 4 });
    }
    for (const [px, pz] of hexagon(5.6)) {
      D.box(px, 4.0, pz, 0.9, 0.9, 0.8, 'TRANS_RED', glow);
    }
    // crystal cluster: hexagonal columns with pyramid tips
    D.cyl(0, 5.0, 0, 1.9, 1.9, 4.2, 'TRANS_RED', { ...glow, segments: 6 });
    D.cyl(0, 9.2, 0, 1.9, 0, 2.6, 'TRANS_RED', { ...glow, segments: 6 });
    for (let k = 0; k < 3; k++) {
      const a = (k / 3) * Math.PI * 2 + 0.5;
      const dx = Math.sin(a);
      const dz = -Math.cos(a);
      const tilt: [number, number, number] = [dz * 0.38, 0, -dx * 0.38];
      D.cyl(dx * 1.9, 4.6, dz * 1.9, 1.05, 1.05, 2.6, 'TRANS_RED', { ...glow, segments: 6, rot: tilt });
      D.cyl(dx * (1.9 + 2.6 * 0.37), 4.6 + 2.6 * 0.93, dz * (1.9 + 2.6 * 0.37), 1.05, 0, 1.5, 'TRANS_ORANGE', {
        ...glow,
        segments: 6,
        rot: tilt,
      });
    }
    const localPos = new THREE.Vector3(side * HULL_X, 23 + 13 + YO, 20);
    const sub = makeSubsystem(dAsm, {
      id: `${id}_shield_${idx === 0 ? 'port' : 'stbd'}`,
      name: `${name} ${idx === 0 ? 'Port' : 'Starboard'} Shield Array`,
      kind: 'shield_dome',
      parentId: id,
      localPos,
      radius: 12,
      hp: 550,
      beaconMaterial: crystalMat,
    });
    root.add(sub.mesh);
    subsystems.push(sub);
  }

  // ---- Turrets ------------------------------------------------------------------------------
  const turretSpots: [number, number, number][] = [
    [-13, 11.5, -48],
    [13, 11.5, -48],
    [-HULL_X, 26.5, -52],
    [HULL_X, 26.5, -52],
    [-HULL_X, 26.5, 118],
    [HULL_X, 26.5, 118],
    [-HULL_X - 31.5, 7, -20],
    [HULL_X + 31.5, 7, -20],
    [-HULL_X - 31.5, 7, 55],
    [HULL_X + 31.5, 7, 55],
    [-15, 24, 108],
    [15, 24, 108],
  ];
  turretSpots.forEach(([tx, ty, tz], idx) => {
    const tAsm = new BrickAssembler({ studScale: S, detail: 'hero', seed: 4430 + idx, studSegments: 6 });
    const T = new WorldAsm(tAsm, 0);
    T.poly(0, 0, 0, hexagon(5.2), 1.6, 'GUNMETAL');
    T.taper(0, 1.6, 0.6, 8.6, 4.8, 4.2, 2.2, 10.5, 'DARK_BLUISH_GRAY');
    T.box(0, 1.6, 5.6, 7.2, 1.8, 3.6, 'GUNMETAL');
    for (const bx of [-1.5, 1.5]) {
      T.barZ(bx, 3.3, -16, -2, 0.6, 'GUNMETAL', { segments: 8 });
      T.barZ(bx, 3.3, -6.5, -3, 0.95, 'DARK_BLUISH_GRAY', { segments: 8 });
    }
    T.mast(-2.6, 5.4, 3.5, 3.5, 0.25, 'GUNMETAL');
    const localPos = new THREE.Vector3(tx, ty + YO, tz);
    const muzzleOff = new THREE.Vector3(0, 3.3, -16);
    const sub = makeSubsystem(tAsm, {
      id: `${id}_turret_${idx}`,
      name: `${name} Battery #${idx + 1}`,
      kind: 'turret',
      parentId: id,
      localPos,
      radius: 9,
      hp: 340,
      muzzleOffset: muzzleOff,
    });
    root.add(sub.mesh);
    subsystems.push(sub);
    turretMuzzles.push(localPos.clone().add(muzzleOff));
  });

  // ---- Honest bounds -----------------------------------------------------------------------
  root.updateMatrixWorld(true);
  const box = new THREE.Box3().setFromObject(root);
  const halfExtents = new THREE.Vector3(
    Math.max(Math.abs(box.min.x), Math.abs(box.max.x)),
    Math.max(Math.abs(box.min.y), Math.abs(box.max.y)),
    Math.max(Math.abs(box.min.z), Math.abs(box.max.z)),
  );
  const boundingRadius = halfExtents.length();

  return {
    id,
    name,
    type: 'dreadnought',
    faction: 'dark',
    root,
    subsystems,
    turretMuzzles,
    engineMeshes: built.engineMeshes,
    halfExtents,
    boundingRadius,
    hp: 4200,
    maxHp: 4200,
    shields: 1800,
    maxShields: 1800,
    destroyed: false,
    brickColors: built.brickColors,
    updateAnimation: (_dt, time) => {
      engineMat.emissiveIntensity = 2.6 + Math.sin(time * 3.1) * 0.22;
      for (let i = 0; i < winMats.length; i++) {
        winMats[i].emissiveIntensity =
          1.35 + Math.sin(time * 1.7 + i * 2.09) * 0.16 + Math.sin(time * 6.3 + i * 1.3) * 0.05;
      }
      const p = 0.5 + 0.5 * Math.sin(time * 2.2);
      muzzleMat.emissiveIntensity = 1.25 + p * p * 1.1;
      for (const s of subsystems) {
        if (!s.destroyed && s.beaconMaterial) {
          const base = s.kind === 'bridge' ? 1.9 : 1.25;
          s.beaconMaterial.emissiveIntensity = base * (1 + Math.sin(time * 2.6 + s.localPosition.x * 0.05) * 0.16);
        }
      }
    },
    dispose: () => {
      root.traverse((obj) => {
        if (obj instanceof THREE.Mesh) obj.geometry.dispose();
      });
      for (const m of uniqueMats) m.dispose();
    },
  };
}
