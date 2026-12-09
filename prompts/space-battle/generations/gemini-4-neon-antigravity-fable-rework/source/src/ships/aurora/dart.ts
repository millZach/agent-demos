import * as THREE from 'three';
import { BrickAssembler, checkBoxesConnectivity, type DetailLevel } from '../../bricks/BrickBuilder';
import { getBrickMaterial } from '../../bricks/BrickMaterials';
import { getBrickHex, type BrickColorName } from '../../bricks/BrickPalette';
import type { ShipAnimationState, ShipModelHandle } from '../../types';

// Dart: Aurora interceptor. A catamaran of two needle booms joined at the rear third by a short
// bridge wing, carrying a small cockpit pod and one oversized ring thruster on the centreline.
// Grid: x/z in studs, y in plates (1 plate = 0.4 stud). -Z is the nose.

const STUD = 0.25;
const PLATE = 0.4;
const TAU = Math.PI * 2;

type Asm = BrickAssembler;
type ColorPick = BrickColorName | ((i: number) => BrickColorName);

/**
 * Closed polygonal ring around the Z axis, one trapezoid prism per segment, extruded from
 * zBack forward to zFront. Centre (cx studs, cyPl plates).
 */
function addRing(
  asm: Asm,
  cx: number,
  cyPl: number,
  zFront: number,
  zBack: number,
  rIn: number,
  rOut: number,
  n: number,
  color: ColorPick,
  phase = 0,
  seam = 0.03,
): void {
  const hPl = (zBack - zFront) / PLATE;
  const gIn = seam / rIn;
  const gOut = seam / rOut;
  for (let i = 0; i < n; i++) {
    const a0 = phase + (i / n) * TAU;
    const a1 = phase + ((i + 1) / n) * TAU;
    const pts: [number, number][] = [
      [rIn * Math.cos(a0 + gIn), rIn * Math.sin(a0 + gIn)],
      [rOut * Math.cos(a0 + gOut), rOut * Math.sin(a0 + gOut)],
      [rOut * Math.cos(a1 - gOut), rOut * Math.sin(a1 - gOut)],
      [rIn * Math.cos(a1 - gIn), rIn * Math.sin(a1 - gIn)],
    ];
    asm.addPolygonPlate(cx, cyPl, zBack, pts, hPl, {
      color: typeof color === 'function' ? color(i) : color,
      rot: [-Math.PI / 2, 0, 0],
    });
  }
}

/** Flat radial spoke (vane) in the XY plane between radii r1..r2 at angle a. */
function addSpoke(
  asm: Asm,
  cx: number,
  cyPl: number,
  zFront: number,
  zBack: number,
  r1: number,
  r2: number,
  a: number,
  halfW: number,
  color: BrickColorName,
): void {
  const ux = Math.cos(a);
  const uy = Math.sin(a);
  const nx = -uy * halfW;
  const ny = ux * halfW;
  const pts: [number, number][] = [
    [r1 * ux - nx, r1 * uy - ny],
    [r2 * ux - nx, r2 * uy - ny],
    [r2 * ux + nx, r2 * uy + ny],
    [r1 * ux + nx, r1 * uy + ny],
  ];
  asm.addPolygonPlate(cx, cyPl, zBack, pts, (zBack - zFront) / PLATE, {
    color,
    rot: [-Math.PI / 2, 0, 0],
  });
}

/**
 * Fin from a side profile (u = studs out from the root line, z = absolute stud z), leaning
 * `lean` radians from vertical toward +X. Thickness is centred on the root point.
 */
function addFin(
  asm: Asm,
  gx: number,
  gyPl: number,
  pts: [number, number][],
  thickPl: number,
  lean: number,
  color: BrickColorName,
): void {
  const t = thickPl * PLATE * 0.5;
  asm.addPolygonPlate(gx + Math.cos(lean) * t, gyPl - (Math.sin(lean) * t) / PLATE, 0, pts, thickPl, {
    color,
    rot: [0, 0, Math.PI / 2 - lean],
  });
}

function modulateEngines(meshes: THREE.Mesh[], base: number, time: number, state?: ShipAnimationState): void {
  const throttle = state?.throttle ?? 0.55;
  const boost = state?.boosting ? 1.5 : 1.0;
  const pulse = 1.0 + Math.sin(time * 15) * 0.05;
  const intensity = base * (0.72 + throttle * 0.5) * boost * pulse;
  for (const mesh of meshes) {
    const mat = mesh.material;
    if (mat instanceof THREE.MeshStandardMaterial) mat.emissiveIntensity = intensity;
  }
}

/** Largest vertex distance from the model origin (honest bounding sphere about the origin). */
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

// Ring thruster geometry (shared by hull and spinner).
const RING_Z_FRONT = 6.6;
const RING_Z_BACK = 12.4;
const RING_R_IN = 4.9;
const RING_R_OUT = 6.3;
const SPIN_Z = 11.2;

/** Spinning inner ring: alternating band, rotor blades and spinner cone. `oz` offsets z. */
function buildSpinner(t: Asm, oz: number, hero: boolean): void {
  addRing(t, 0, 0, oz - 1.0, oz + 0.9, 4.05, 4.72, hero ? 16 : 10, (i) => (i % 2 ? 'ORANGE' : 'WHITE'));
  const blades = hero ? 9 : 6;
  for (let i = 0; i < blades; i++) {
    addSpoke(t, 0, 0, oz - 0.7, oz + 0.15, 1.1, 4.2, (i / blades) * TAU + 0.2, 0.36, 'DARK_BLUISH_GRAY');
  }
  t.addCylinder(0, 0, oz - 1.2, 1.5, 0.6, 3.6 / PLATE, {
    color: 'LIGHT_BLUISH_GRAY',
    rot: [Math.PI / 2, 0, 0],
    segments: hero ? 16 : 10,
    studs: false,
  });
  t.addCylinder(0, 0, oz + 2.4, 0.6, 0.12, 1.4, {
    color: 'ORANGE',
    rot: [Math.PI / 2, 0, 0],
    segments: hero ? 12 : 8,
    studs: false,
  });
}

export function buildDart(detail: DetailLevel): ShipModelHandle {
  const hero = detail === 'hero';
  const asm = new BrickAssembler({ studScale: STUD, detail, seed: 3101 });
  const engineMat = getBrickMaterial('TRANS_LIGHT_BLUE', { emissive: 2.6, unique: hero });
  const glow = {
    color: 'TRANS_LIGHT_BLUE' as const,
    materialOverride: engineMat,
    materialKey: 'dart_glow',
    isEngine: true,
    studs: false,
  };
  const ringN = hero ? 24 : 12;

  // ------------------------------------------------------------------ Booms
  for (const sx of [-1, 1] as const) {
    const bx = sx * 12.5;
    // Hull core (gz -9..17) with a narrower grey keel and rounded white shoulders.
    asm.addBrick(bx, -2, 4, 3, 26, 4, { color: 'WHITE', studs: false });
    asm.addTile(bx, -3, 4, 2, 26, { color: 'LIGHT_BLUISH_GRAY' });
    asm.addCurvedSlope(bx + sx, 2, 1.5, 21, 1, 2, { color: 'WHITE', rot: [0, -sx * Math.PI * 0.5, 0] });
    asm.addCurvedSlope(bx - sx, 2, 1.5, 21, 1, 2, { color: 'WHITE', rot: [0, sx * Math.PI * 0.5, 0] });
    // Orange racing stripe down the spine of the boom.
    asm.addTile(bx, 2, 1.5, 1, 21, { color: 'ORANGE' }, 2);
    // Rear engine deck: exposed studs, a vent and a raised spine block.
    asm.addPlate(bx, 2, 14.5, 3, 5, { color: 'LIGHT_BLUISH_GRAY' });
    asm.addBrick(bx, 3, 13, 1, 2, 2, { color: 'ORANGE', studs: false });
    if (hero) asm.addGrille(bx, 3, 16, 2, 1.6, { color: 'DARK_BLUISH_GRAY' });

    // Needle prow: white taper, orange stripe riding the slope, orange tip.
    asm.addTaperedWedge(bx, -3, -12, 3, 1.7, 6.4, 3.4, 6, { color: 'WHITE', yFrontOffsetPlates: 1.9 });
    asm.addTaperedWedge(bx, 3.4, -12, 1, 0.7, 0.6, 0.6, 6, { color: 'ORANGE', yFrontOffsetPlates: -1.1 });
    asm.addTaperedWedge(bx, -1.1, -16.5, 1.7, 0.8, 3.4, 1.6, 3, { color: 'ORANGE', yFrontOffsetPlates: 0.9 });
    asm.addInvSlope(bx, -4, -7.5, 2, 3, 1, { color: 'LIGHT_BLUISH_GRAY' });

    // Nose cannon.
    asm.addBar(bx, 0.6, -17.7, 1.6, 0.46, { color: 'DARK_BLUISH_GRAY' });
    asm.addBar(bx, 0.6, -19.8, 3.2, 0.28, { color: 'GUNMETAL' });
    asm.addBar(bx, 0.6, -21.3, 0.6, 0.38, { color: 'FLAT_SILVER' });

    // Tail taper + trim exhaust.
    asm.addTaperedWedge(bx, -3, 18, 3, 2.4, 7, 5.6, 2, {
      color: 'WHITE',
      rot: [0, Math.PI, 0],
      yFrontOffsetPlates: 0.7,
    });
    asm.addEngineNozzle(bx, 0.5, 19, 1.05, 0.9, 4, {
      outerColor: 'LIGHT_BLUISH_GRAY',
      coreColor: 'TRANS_LIGHT_BLUE',
      coreMaterialOverride: engineMat,
      coreMaterialKey: 'dart_glow',
      ribs: 1,
    });

    // Turquoise side band on the outboard flank.
    asm.addBrick(bx + sx * 1.53, -1.4, 3, 0.16, 18, 2.2, { color: 'DARK_TURQUOISE', studs: false });

    // Outward-canted winglet with an orange tip.
    const lean = sx * 0.52;
    const rootX = bx + sx * 1.05;
    addFin(asm, rootX, 3.2, [[0, 13], [0, 19.8], [4.6, 20.41], [4.6, 16.83]], 0.8, lean, 'WHITE');
    addFin(asm, rootX, 3.2, [[4.6, 16.83], [4.6, 20.41], [6, 20.6], [6, 18]], 0.8, lean, 'ORANGE');

    // Turquoise collar where the needle prow meets the boom.
    asm.addBrick(bx, -3.3, -8.6, 3.3, 0.8, 7.6, { color: 'DARK_TURQUOISE', studs: false });

    if (hero) {
      // Belly scoop, side vents and sensor studs.
      asm.addBrick(bx, -4, -3.5, 1.6, 4, 1, { color: 'DARK_BLUISH_GRAY', studs: false });
      asm.addGrille(bx, -4, 13, 1.6, 3, { color: 'DARK_BLUISH_GRAY' });
      asm.addBrick(bx + sx * 1.53, -1.0, 15.2, 0.2, 2.4, 1.4, { color: 'ORANGE', studs: false });
      for (let k = 0; k < 3; k++) {
        asm.addBrick(bx + sx * 1.56, 0.6, -5.4 + k * 1.2, 0.18, 0.7, 0.9, { color: 'DARK_BLUISH_GRAY', studs: false });
      }
      asm.addPlate(bx, -4, 8, 2, 4, { color: 'LIGHT_BLUISH_GRAY', studs: false });
      asm.addSingleStud(bx, 4.6, -7.2, { color: 'TRANS_LIGHT_BLUE', radius: 0.26 });
    }
  }

  // ------------------------------------------------------------------ Bridge wing (two panels flanking the ring)
  for (const sx of [-1, 1] as const) {
    const px = sx * 8.3;
    asm.addTiledPanel(px, -1, 10, 5.8, 10, 2, {
      color: 'WHITE',
      tileW: 2,
      tileD: 2.5,
      studRatio: hero ? 0.45 : 0.1,
      accentColor: 'LIGHT_BLUISH_GRAY',
      accentRatio: 0.22,
    });
    asm.addCurvedSlope(px, -1, 4, 5.8, 2, 2, { color: 'WHITE' });
    asm.addTile(sx * 10.0, 1, 9.6, 1, 7.6, { color: 'DARK_TURQUOISE' });
    // Root fillet blending the panel into the ring housing and the boom.
    asm.addSlope(sx * 6.4, 1, 9.6, 1.6, 5.4, 2, { color: 'DARK_TURQUOISE', rot: [0, -sx * Math.PI * 0.5, 0] });
    asm.addInvSlope(sx * 6.4, -3, 9.6, 1.6, 5.4, 2, { color: 'DARK_TURQUOISE', rot: [0, -sx * Math.PI * 0.5, 0] });
    asm.addBrick(sx * 10.7, -1, 4.6, 1, 2.6, 2, { color: 'ORANGE', studs: false });
    asm.addTile(px, -1, 15.6, 5.8, 1.2, { color: 'LIGHT_BLUISH_GRAY' });
    asm.addTile(px, 1, 13.7, 5.8, 0.6, { color: 'ORANGE' });

    // Missile port under the bridge.
    asm.addBar(px, -2.6, 7, 7, 0.8, { color: 'LIGHT_BLUISH_GRAY' });
    asm.addBar(px, -2.6, 3.4, 0.4, 0.58, { color: 'BLACK' });
    asm.addCylinder(px, -2.6, 3.5, 0.42, 0.06, 2.2, {
      color: 'ORANGE',
      rot: [-Math.PI / 2, 0, 0],
      segments: hero ? 10 : 6,
      studs: false,
    });
    if (hero) {
      asm.addBrick(px, -3.9, 9.5, 0.4, 3, 0.8, { color: 'DARK_BLUISH_GRAY', studs: false });
    }
  }

  // ------------------------------------------------------------------ Cockpit pod
  asm.addBrick(0, -3, 2, 4.4, 12, 6, { color: 'WHITE', studs: false });
  asm.addBrick(0, -4.2, 2.5, 3.4, 11, 1.2, { color: 'LIGHT_BLUISH_GRAY', studs: false });
  asm.addTaperedWedge(0, -3, -8.5, 4.4, 1.0, 6, 2, 9, { color: 'WHITE', yFrontOffsetPlates: 1.4 });
  asm.addTaperedWedge(0, -4.2, -7.5, 3.4, 1.0, 1.2, 0.8, 7, {
    color: 'LIGHT_BLUISH_GRAY',
    yFrontOffsetPlates: 1.9,
  });
  asm.addTaperedWedge(0, -1.6, -13.5, 1.0, 0.4, 2, 0.8, 1, { color: 'ORANGE', yFrontOffsetPlates: 0.4 });
  for (const sx of [-1, 1] as const) {
    asm.addBrick(sx * 2.25, -1.6, 3, 0.14, 7, 2.6, { color: 'DARK_TURQUOISE', studs: false });
    // Chine strake along the lower flank, tapering toward the nose.
    asm.addPolygonPlate(0, -2.2, 0, [[sx * 2.1, -9], [sx * 2.1, 6], [sx * 3.0, 6], [sx * 3.0, -2.5]], 0.6, {
      color: 'LIGHT_BLUISH_GRAY',
    });
  }
  asm.addFramedCanopy(0, 3, -1.6, 3.8, 2.4, 4.4, 0.8, 7, {
    frameColor: 'WHITE',
    glassColor: 'TRANS_LIGHT_BLUE',
    pilotColor: 'ORANGE',
  });
  asm.addCurvedSlope(0, 3, 4.6, 3.4, 5, 3, { color: 'DARK_TURQUOISE', rot: [0, Math.PI, 0] });
  // Hub axle running back into the ring.
  asm.addBar(0, 0, 9, 3.6, 1.9, { color: 'DARK_BLUISH_GRAY', segments: hero ? 16 : 10 });

  // ------------------------------------------------------------------ Oversized ring thruster
  addRing(asm, 0, 0, RING_Z_FRONT, RING_Z_BACK, RING_R_IN, RING_R_OUT, ringN, 'DARK_TURQUOISE');
  addRing(asm, 0, 0, 6.0, 6.8, 4.75, 6.5, ringN, 'WHITE');
  addRing(asm, 0, 0, 12.2, 13.0, 4.8, 6.45, ringN, 'LIGHT_BLUISH_GRAY');
  addRing(asm, 0, 0, 9.2, 9.8, 6.2, 6.42, ringN, 'ORANGE');
  // Dark duct liner so the glowing core reads as recessed.
  addRing(asm, 0, 0, 6.9, 12.3, 4.55, 4.92, ringN, 'DARK_BLUISH_GRAY');
  // Front stator vanes (static) and the glowing core disc behind them.
  const stators = hero ? 8 : 6;
  for (let i = 0; i < stators; i++) {
    addSpoke(asm, 0, 0, 7.2, 7.9, 1.8, 5.0, (i / stators) * TAU + Math.PI / stators, 0.3, 'DARK_BLUISH_GRAY');
  }
  asm.addCylinder(0, 0, 9.6, 4.6, 4.6, 1.25, {
    ...glow,
    rot: [Math.PI / 2, 0, 0],
    segments: hero ? 28 : 14,
  });
  if (hero) {
    // Two rows of studs around the housing, skipping where the bridge panels join.
    const flat = RING_R_OUT * Math.cos(Math.PI / ringN);
    for (let k = 0; k < ringN; k++) {
      const a = ((k + 0.5) / ringN) * TAU;
      if (Math.abs(Math.sin(a)) < 0.45) continue;
      for (const z of [7.8, 11.2]) {
        asm.addSingleStud(flat * Math.cos(a), (flat * Math.sin(a)) / PLATE, z, {
          color: 'DARK_TURQUOISE',
          rot: [0, 0, a - Math.PI / 2],
        });
      }
    }
    // Belly fairing under the ring.
    asm.addBrick(0, -17.2, 9.6, 2, 4, 1.4, { color: 'LIGHT_BLUISH_GRAY', studs: false });
  }

  // Spinning inner ring: its own pivot on the hero; baked into the hull for AI swarms.
  let spinPivot: THREE.Group | null = null;
  let spinAsm: BrickAssembler | null = null;
  if (hero) {
    spinAsm = new BrickAssembler({ studScale: STUD, detail, seed: 3102 });
    buildSpinner(spinAsm, 0, hero);
  } else {
    buildSpinner(asm, SPIN_Z, hero);
  }

  const built = asm.build('BrickDart');
  const root = built.group;
  const allBoxes = asm.getPartBoxes();
  if (spinAsm) {
    const sb = spinAsm.build('DartSpinner');
    spinPivot = sb.group;
    spinPivot.position.copy(asm.toLocalPos(0, 0, SPIN_Z));
    root.add(spinPivot);
    spinPivot.updateMatrix();
    allBoxes.push(...spinAsm.getPartBoxes(spinPivot.matrix));
  }

  const report = checkBoxesConnectivity(allBoxes, 0.28 * STUD);
  root.userData.brickPartCount = report.totalParts;
  root.userData.brickConnectivity = report;
  if (!report.connected) {
    console.warn(`[dart] ${report.detachedCount} detached part(s) across ${report.componentCount} components`);
  }

  const uniqueMats = hero ? [engineMat] : [];
  let spin = 0;

  return {
    id: 'dart',
    root,
    muzzles: [asm.toLocalPos(-12.5, 0.6, -21.7), asm.toLocalPos(12.5, 0.6, -21.7)],
    torpedoMuzzles: [asm.toLocalPos(-8.3, -2.6, 2.6), asm.toLocalPos(8.3, -2.6, 2.6)],
    engineMeshes: built.engineMeshes,
    cockpitOffset: asm.toLocalPos(0, 5.4, -2.2),
    boundingRadius: honestRadius(root),
    // Dominant hull colours by area (part counts over-weight small stripes and greebles).
    brickColors: (['WHITE', 'DARK_TURQUOISE', 'ORANGE', 'LIGHT_BLUISH_GRAY'] as BrickColorName[]).map(getBrickHex),
    updateAnimation: (dt, time, state) => {
      if (spinPivot) {
        const throttle = state?.throttle ?? 0.55;
        spin += dt * (3.0 + throttle * 9.0) * (state?.boosting ? 1.6 : 1.0);
        spinPivot.rotation.z = spin;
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
