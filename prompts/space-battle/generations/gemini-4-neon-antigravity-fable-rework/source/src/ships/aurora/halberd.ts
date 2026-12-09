import * as THREE from 'three';
import { BrickAssembler, checkBoxesConnectivity, type DetailLevel } from '../../bricks/BrickBuilder';
import { getBrickMaterial } from '../../bricks/BrickMaterials';
import { getBrickHex, type BrickColorName } from '../../bricks/BrickPalette';
import type { ShipAnimationState, ShipModelHandle } from '../../types';

// Halberd: Aurora siege fighter. A box-wing: two long straight wings stacked one above the other,
// joined at the tips by thin, short endplates, so the front view is a wide flat rectangle frame.
// A fuselage pod hangs in the middle on four struts; a heavy cannon sits at each corner.
// Grid: x/z in studs, y in plates (1 plate = 0.4 stud). -Z is the nose.

const STUD = 0.25;
const PLATE = 0.4;

type Asm = BrickAssembler;

/** Wing centre heights (plates) and plan. */
const WING_Y = 22;
const WING_TIP = 25;
const CANNON_X = 25.5;
/** Cannon barrel recoil travel at fireRecoil = 1 (studs). */
const RECOIL_STUDS = 1.4;

function modulateEngines(meshes: THREE.Mesh[], base: number, time: number, state?: ShipAnimationState): void {
  const throttle = state?.throttle ?? 0.55;
  const boost = state?.boosting ? 1.55 : 1.0;
  const pulse = 1.0 + Math.sin(time * 14) * 0.05;
  const intensity = base * (0.72 + throttle * 0.5) * boost * pulse;
  for (const mesh of meshes) {
    const mat = mesh.material;
    if (mat instanceof THREE.MeshStandardMaterial) mat.emissiveIntensity = intensity;
  }
}

function honestRadius(root: THREE.Object3D, extra = 0): number {
  root.updateMatrixWorld(true);
  const v = new THREE.Vector3();
  let r2 = 0;
  root.traverse((o) => {
    const m = o as THREE.Mesh;
    if (!m.isMesh) return;
    const pos = m.geometry.attributes.position;
    for (let i = 0; i < pos.count; i++) {
      v.fromBufferAttribute(pos, i).applyMatrix4(m.matrixWorld);
      r2 = Math.max(r2, v.lengthSq());
    }
  });
  return Math.sqrt(r2) + extra;
}

/**
 * Straight strut brick from (x0, y0Pl) to (x1, y1Pl) in the XY plane, `thick` studs across and
 * `chord` studs deep, centred on gz.
 */
function addStrut(
  asm: Asm,
  x0: number,
  y0Pl: number,
  x1: number,
  y1Pl: number,
  gz: number,
  thick: number,
  chord: number,
  color: BrickColorName,
): void {
  const vx = x1 - x0;
  const vy = (y1Pl - y0Pl) * PLATE;
  const len = Math.hypot(vx, vy);
  asm.addBrick(x0, y0Pl, gz, thick, chord, len / PLATE, {
    color,
    studs: false,
    rot: [0, 0, -Math.atan2(vx, vy)],
  });
}

/** One straight wing centred at height yc (plates): white spans with medium-azure bands. */
function buildWing(asm: Asm, yc: number, hero: boolean): void {
  // Span segments [x0, x1, colour].
  const segs: [number, number, BrickColorName][] = [
    [-WING_TIP, -18.5, 'WHITE'],
    [-18.5, -16.5, 'MEDIUM_AZURE'],
    [-16.5, -8.5, 'WHITE'],
    [-8.5, -6.5, 'MEDIUM_AZURE'],
    [-6.5, 6.5, 'WHITE'],
    [6.5, 8.5, 'MEDIUM_AZURE'],
    [8.5, 16.5, 'WHITE'],
    [16.5, 18.5, 'MEDIUM_AZURE'],
    [18.5, WING_TIP, 'WHITE'],
  ];
  for (const [x0, x1, color] of segs) {
    const w = x1 - x0;
    const cx = (x0 + x1) / 2;
    if (color === 'WHITE') {
      asm.addTiledPanel(cx, yc - 1.5, -1.5, w, 9, 3, {
        color,
        tileW: w > 8 ? 4 : w / 2,
        tileD: 3,
        studRatio: hero ? 0.22 : 0,
        accentColor: 'LIGHT_BLUISH_GRAY',
        accentRatio: 0.12,
      });
    } else {
      asm.addBrick(cx, yc - 1.5, -1.5, w, 9, 3, { color, studs: false });
    }
    // Pointed leading edge from a slope over an inverted slope.
    asm.addSlope(cx, yc, -7, w, 2, 1.5, { color, crestStuds: 0.4 });
    asm.addInvSlope(cx, yc - 1.5, -7, w, 2, 1.5, { color, crestStuds: 0.4 });
    // Thin trailing-edge flap.
    asm.addTile(cx, yc - 0.5, 4, w - 0.3, 2, { color: color === 'WHITE' ? 'LIGHT_BLUISH_GRAY' : color });
  }
  if (hero) {
    // Flap hinge line and orange walkway marks near the struts.
    asm.addTile(0, yc + 1.5, 2.6, WING_TIP * 2 - 4, 0.4, { color: 'DARK_BLUISH_GRAY' }, 0.4);
    for (const sx of [-1, 1] as const) {
      asm.addTile(sx * 11, yc + 1.5, -4.2, 3, 0.6, { color: 'ORANGE' }, 0.4);
    }
  }
}

/** All four cannon barrels in one assembler so they recoil together. `oz` offsets z. */
function buildBarrels(t: Asm, oz: number, hero: boolean): void {
  for (const sx of [-1, 1] as const) {
    for (const sy of [-1, 1] as const) {
      const x = sx * CANNON_X;
      const y = sy * WING_Y;
      t.addBar(x, y, oz - 11, 4, 1.05, { color: 'DARK_BLUISH_GRAY', segments: hero ? 14 : 8 });
      t.addBar(x, y, oz - 18.25, 10.5, 0.62, { color: 'DARK_BLUISH_GRAY', segments: hero ? 12 : 8 });
      t.addBar(x, y, oz - 24.4, 1.8, 0.86, { color: 'FLAT_SILVER', segments: hero ? 12 : 8 });
      t.addBar(x, y, oz - 23.2, 0.5, 0.92, { color: 'ORANGE', segments: hero ? 12 : 8 });
      if (hero) {
        for (const z of [-14.5, -16.5, -18.5]) {
          t.addBar(x, y, oz + z, 0.35, 0.74, { color: 'LIGHT_BLUISH_GRAY', segments: 12 });
        }
        t.addBar(x, y, oz - 25.45, 0.3, 0.5, { color: 'GUNMETAL', segments: 10 });
      }
    }
  }
}

export function buildHalberd(detail: DetailLevel): ShipModelHandle {
  const hero = detail === 'hero';
  const asm = new BrickAssembler({ studScale: STUD, detail, seed: 5101 });
  const engineMat = getBrickMaterial('TRANS_LIGHT_BLUE', { emissive: 2.6, unique: hero });

  // ------------------------------------------------------------------ Box wing
  buildWing(asm, WING_Y, hero);
  buildWing(asm, -WING_Y, hero);

  for (const sx of [-1, 1] as const) {
    // Thin, short endplate joining the wing tips, with an orange leading strip.
    asm.addBrick(sx * WING_TIP, -18, -1, 0.8, 3.2, 36, { color: 'LIGHT_BLUISH_GRAY', studs: false });
    asm.addBar(sx * WING_TIP, 0, -2.75, 14.4, 0.42, { color: 'ORANGE', axis: 'y', segments: hero ? 10 : 6 });

    // Corner cannon housings.
    for (const sy of [-1, 1] as const) {
      const x = sx * CANNON_X;
      const y0 = sy * WING_Y - 4.5;
      asm.addBrick(x, y0, -3, 3.4, 12, 9, { color: 'DARK_BLUISH_GRAY', studs: false });
      asm.addTaperedWedge(x, y0 + 1, 4.5, 3.4, 2, 7, 4, 3, {
        color: 'DARK_BLUISH_GRAY',
        rot: [0, Math.PI, 0],
        yFrontOffsetPlates: 1.5,
      });
      // Orange collar at the muzzle end of the housing and a white cap strip.
      asm.addBrick(x, y0 - 0.3, -8.6, 3.7, 0.8, 9.6, { color: 'ORANGE', studs: false });
      asm.addTile(x, sy > 0 ? y0 + 9 : y0 - 1, -2.5, 2.6, 8, { color: 'WHITE' });
      if (hero) {
        asm.addGrille(x, sy > 0 ? y0 + 10 : y0 - 1, 1.5, 2, 2, { color: 'GUNMETAL', rot: sy > 0 ? undefined : [Math.PI, 0, 0] });
        asm.addBrick(x + sx * 1.75, y0 + 3, -3, 0.15, 7, 3, { color: 'MEDIUM_AZURE', studs: false });
      }
    }
  }

  // ------------------------------------------------------------------ Struts (pod to wings)
  for (const sx of [-1, 1] as const) {
    for (const sy of [-1, 1] as const) {
      addStrut(asm, sx * 3, sy * 6, sx * 10, sy * (WING_Y - 0.5), -2, 1.2, 6, 'LIGHT_BLUISH_GRAY');
      addStrut(asm, sx * 3, sy * 6, sx * 10, sy * (WING_Y - 0.5), -5.1, 1.3, 0.6, 'ORANGE');
    }
  }

  // ------------------------------------------------------------------ Fuselage pod
  asm.addBrick(0, -11, 3, 9, 30, 8, { color: 'LIGHT_BLUISH_GRAY', studs: false });
  asm.addBrick(0, -3, 3, 9, 30, 10, { color: 'WHITE', studs: false });
  asm.addTile(0, 7, -9, 7, 6, { color: 'WHITE' }, 2);
  asm.addTiledPanel(0, 7, 6, 7, 24, 2, {
    color: 'WHITE',
    tileW: 3.5,
    tileD: 3,
    studRatio: hero ? 0.3 : 0,
    accentColor: 'LIGHT_BLUISH_GRAY',
    accentRatio: 0.15,
  });
  asm.addTile(0, 9, 7, 2, 18, { color: 'MEDIUM_AZURE' });
  for (const sx of [-1, 1] as const) {
    asm.addCurvedSlope(sx * 4, 7, 3, 30, 1, 2, { color: 'WHITE', rot: [0, -sx * Math.PI * 0.5, 0] });
    asm.addCurvedSlope(sx * 4, -12, 3, 28, 1, 1, { color: 'LIGHT_BLUISH_GRAY', inverted: true, rot: [0, -sx * Math.PI * 0.5, 0] });
    asm.addBrick(sx * 4.55, -2.2, 4, 0.12, 22, 1.6, { color: 'MEDIUM_AZURE', studs: false });
    asm.addBrick(sx * 4.55, -5.4, 12, 0.12, 6, 1.2, { color: 'ORANGE', studs: false });
  }
  asm.addTile(0, -12, 3, 7, 28, { color: 'LIGHT_BLUISH_GRAY' });

  // Flank sponsons at the strut roots break up the box: grey with an azure stripe.
  for (const sx of [-1, 1] as const) {
    const fx = sx * 5.1;
    asm.addBrick(fx, -4, 2, 1.4, 14, 7, { color: 'LIGHT_BLUISH_GRAY', studs: false });
    asm.addTaperedWedge(fx, -4, -7.5, 1.4, 0.6, 7, 4, 5, { color: 'LIGHT_BLUISH_GRAY', yFrontOffsetPlates: 1.5 });
    asm.addTaperedWedge(fx, -4, 11.5, 1.4, 0.6, 7, 4, 5, {
      color: 'LIGHT_BLUISH_GRAY',
      rot: [0, Math.PI, 0],
      yFrontOffsetPlates: 1.5,
    });
    asm.addBrick(fx + sx * 0.72, -1.2, 2, 0.12, 12, 1.4, { color: 'MEDIUM_AZURE', studs: false });
    if (hero) {
      asm.addGrille(fx + sx * 0.7, -3.4, 6.5, 1.4, 3, { color: 'DARK_BLUISH_GRAY', rot: [0, 0, -sx * Math.PI * 0.5] });
      for (let k = 0; k < 3; k++) {
        asm.addBrick(fx + sx * 0.75, 1.2, -3 + k * 1.4, 0.12, 0.8, 1, { color: 'DARK_BLUISH_GRAY', studs: false });
      }
    }
  }
  // Ventral keel fin with an orange tip.
  asm.addPolygonPlate(0.45, -12, 0, [[0, 4], [0, 16], [-2.4, 17], [-2.4, 10.5]], 2.25, {
    color: 'DARK_BLUISH_GRAY',
    rot: [0, 0, Math.PI / 2],
  });
  asm.addPolygonPlate(0.45, -12, 0, [[-2.4, 10.5], [-2.4, 17], [-3.1, 17.3], [-3.1, 12.4]], 2.25, {
    color: 'ORANGE',
    rot: [0, 0, Math.PI / 2],
  });
  // Sensor dome behind the canopy.
  asm.addDome(0, 9, -3.5, 1.1, 0.9, { color: 'WHITE', segments: hero ? 14 : 8, rings: hero ? 4 : 3 });

  // Nose: white upper, grey chin, orange tip.
  asm.addTaperedWedge(0, -3, -17, 9, 3, 12, 3.5, 10, { color: 'WHITE', yFrontOffsetPlates: 1 });
  asm.addTaperedWedge(0, -11, -17, 9, 3, 8, 2, 10, { color: 'LIGHT_BLUISH_GRAY', yFrontOffsetPlates: 7 });
  asm.addTaperedWedge(0, -4, -22.75, 3, 1.2, 5.5, 2, 1.5, { color: 'ORANGE', yFrontOffsetPlates: 1.6 });
  asm.addFramedCanopy(0, 9, -10, 6, 3.8, 5, 1, 6, {
    frameColor: 'WHITE',
    glassColor: 'TRANS_LIGHT_BLUE',
    pilotColor: 'ORANGE',
  });

  // Torpedo tubes in the chin.
  for (const sx of [-1, 1] as const) {
    asm.addBar(sx * 3.1, -7, -12.4, 4, 1.05, { color: 'DARK_BLUISH_GRAY', segments: hero ? 14 : 8 });
    asm.addBar(sx * 3.1, -7, -14.45, 0.2, 0.75, { color: 'BLACK', segments: hero ? 12 : 8 });
    asm.addBar(sx * 3.1, -7, -13.9, 0.4, 1.15, { color: 'ORANGE', segments: hero ? 14 : 8 });
  }

  // Engine block and two engines.
  asm.addBrick(0, -10, 20, 10, 4, 18, { color: 'DARK_BLUISH_GRAY', studs: false });
  asm.addBrick(0, -10.4, 18.3, 10.4, 0.6, 18.8, { color: 'ORANGE', studs: false });
  asm.addSlope(0, 8, 20, 10, 4, 2, { color: 'WHITE', rot: [0, Math.PI, 0] });
  for (const sx of [-1, 1] as const) {
    asm.addEngineNozzle(sx * 2.25, -1, 22, 2.1, 1.85, 7.5, {
      outerColor: 'LIGHT_BLUISH_GRAY',
      coreColor: 'TRANS_LIGHT_BLUE',
      coreMaterialOverride: engineMat,
      coreMaterialKey: 'halberd_glow',
      ribs: 2,
    });
  }
  if (hero) {
    asm.addGrille(0, 9, 14, 4, 3, { color: 'DARK_BLUISH_GRAY' });
    for (const sx of [-1, 1] as const) {
      asm.addGrille(sx * 4.5, -1, 15.5, 1.6, 3, { color: 'DARK_BLUISH_GRAY', rot: [0, 0, -sx * Math.PI * 0.5] });
    }
    asm.addSingleStud(0, 9.4, -2, { color: 'ORANGE', radius: 0.35 });
  }

  // ------------------------------------------------------------------ Recoiling barrels
  let barrelAsm: BrickAssembler | null = null;
  if (hero) {
    barrelAsm = new BrickAssembler({ studScale: STUD, detail, seed: 5102 });
    buildBarrels(barrelAsm, 0, hero);
  } else {
    buildBarrels(asm, 0, hero);
  }

  const built = asm.build('BrickHalberd');
  const root = built.group;
  const allBoxes = asm.getPartBoxes();
  let barrels: THREE.Group | null = null;
  if (barrelAsm) {
    const bb = barrelAsm.build('HalberdBarrels');
    barrels = bb.group;
    root.add(barrels);
    barrels.updateMatrix();
    allBoxes.push(...barrelAsm.getPartBoxes(barrels.matrix));
  }

  const report = checkBoxesConnectivity(allBoxes, 0.28 * STUD);
  root.userData.brickPartCount = report.totalParts;
  root.userData.brickConnectivity = report;
  if (!report.connected) {
    console.warn(`[halberd] ${report.detachedCount} detached part(s) across ${report.componentCount} components`);
  }

  const uniqueMats = hero ? [engineMat] : [];
  let recoil = 0;
  const muzzle = (sx: number, sy: number) => asm.toLocalPos(sx * CANNON_X, sy * WING_Y, -25.7);

  return {
    id: 'halberd',
    root,
    muzzles: [muzzle(-1, 1), muzzle(1, 1), muzzle(-1, -1), muzzle(1, -1)],
    torpedoMuzzles: [asm.toLocalPos(-3.1, -7, -14.7), asm.toLocalPos(3.1, -7, -14.7)],
    engineMeshes: built.engineMeshes,
    cockpitOffset: asm.toLocalPos(0, 12, -10.4),
    boundingRadius: honestRadius(root),
    // Dominant hull colours by area (part counts over-weight small stripes and greebles).
    brickColors: (['WHITE', 'MEDIUM_AZURE', 'DARK_BLUISH_GRAY', 'ORANGE', 'LIGHT_BLUISH_GRAY'] as BrickColorName[]).map(getBrickHex),
    updateAnimation: (dt, time, state) => {
      if (barrels) {
        const target = Math.min(1, Math.max(0, state?.fireRecoil ?? 0));
        // Snap back on a shot, ease forward again.
        recoil = target > recoil ? target : recoil + (target - recoil) * Math.min(1, dt * 9);
        barrels.position.z = recoil * RECOIL_STUDS * STUD;
      }
      modulateEngines(built.engineMeshes, 2.6, time, state);
    },
    dispose: () => {
      root.traverse((o) => {
        if (o instanceof THREE.Mesh) o.geometry.dispose();
      });
      for (const m of uniqueMats) m.dispose();
    },
  };
}
