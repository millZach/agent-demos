import * as THREE from 'three';
import { BrickAssembler, checkBoxesConnectivity, type DetailLevel } from '../../bricks/BrickBuilder';
import { getBrickMaterial } from '../../bricks/BrickMaterials';
import { getBrickHex, type BrickColorName } from '../../bricks/BrickPalette';
import type { ShipAnimationState, ShipModelHandle } from '../../types';

// Anvil: Aurora heavy bomber. A hammerhead: a wide blunt head bar across the very front with a
// cannon at each end, a thick neck, then a broad flying-wing body with a straight trailing edge.
// From above it reads as a capital T with a wide skirt. Deep belly bomb bay, four trailing-edge
// engines, endplate fins and a sweeping dorsal turret.
// Grid: x/z in studs, y in plates (1 plate = 0.4 stud). -Z is the nose.

const STUD = 0.25;
const PLATE = 0.4;

type Asm = BrickAssembler;
type Pt = [number, number];

/** Clip a convex polygon to a <= p[axis] <= b (Sutherland-Hodgman, two planes). */
function clipAxis(poly: Pt[], axis: 0 | 1, a: number, b: number): Pt[] {
  const clip = (pts: Pt[], keep: (p: Pt) => boolean, edge: number): Pt[] => {
    const out: Pt[] = [];
    for (let i = 0; i < pts.length; i++) {
      const cur = pts[i];
      const prev = pts[(i + pts.length - 1) % pts.length];
      const inCur = keep(cur);
      const inPrev = keep(prev);
      if (inCur !== inPrev) {
        const t = (edge - prev[axis]) / (cur[axis] - prev[axis]);
        out.push([prev[0] + (cur[0] - prev[0]) * t, prev[1] + (cur[1] - prev[1]) * t]);
      }
      if (inCur) out.push(cur);
    }
    return out;
  };
  let res = clip(poly, (p) => p[axis] >= a, a);
  if (res.length >= 3) res = clip(res, (p) => p[axis] <= b, b);
  return res;
}

/**
 * Diagonal hazard-stripe band. On a horizontal surface ('xz') it runs along X over l0..l1 with
 * its short side spanning z s0..s1 ('xz-along-z' swaps the axes). On a front face ('xy') it runs
 * along X with its short side spanning y s0..s1 in studs, extruded forward from z = zFace.
 */
function addHazardBand(
  asm: Asm,
  l0: number,
  l1: number,
  s0: number,
  s1: number,
  gyPl: number,
  hPl: number,
  pitch: number,
  colors: [BrickColorName, BrickColorName],
  plane: 'xz' | 'xz-along-z' | 'xy' = 'xz',
  zFace = 0,
): void {
  const w = s1 - s0;
  const half = pitch / 2;
  let k = 0;
  for (let a = l0 - w; a < l1; a += half, k++) {
    const raw: Pt[] = [
      [a, s1],
      [a + half, s1],
      [a + half + w, s0],
      [a + w, s0],
    ];
    const poly = clipAxis(raw, 0, l0, l1);
    if (poly.length < 3) continue;
    let minL = Infinity;
    let maxL = -Infinity;
    for (const p of poly) {
      minL = Math.min(minL, p[0]);
      maxL = Math.max(maxL, p[0]);
    }
    if (maxL - minL < 0.12) continue;
    if (plane === 'xy') {
      // Vertical face: polygon in the XY plane (y in studs), extruded forward from zFace.
      asm.addPolygonPlate(0, 0, zFace, poly, hPl, { color: colors[k % 2], rot: [-Math.PI / 2, 0, 0] });
    } else {
      const pts: Pt[] = plane === 'xz-along-z' ? poly.map(([l, s]) => [s, l] as Pt) : poly;
      asm.addPolygonPlate(0, gyPl, 0, pts, hPl, { color: colors[k % 2] });
    }
  }
}

/** Fin from a side profile (u = studs up from the root, z = absolute stud z). */
function addFin(
  asm: Asm,
  gx: number,
  gyPl: number,
  pts: Pt[],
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
  const pulse = 1.0 + Math.sin(time * 13) * 0.05;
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

const TURRET_POS: [number, number, number] = [0, 6, 6];

/** Dorsal turret, built around its own pivot (offset by ox/oy/oz when baked into the hull). */
function buildTurret(t: Asm, ox: number, oy: number, oz: number, hero: boolean): void {
  const seg = hero ? 20 : 10;
  t.addCylinder(ox, oy, oz, 3.4, 3.1, 1.5, { color: 'LIGHT_BLUISH_GRAY', studs: false, segments: seg });
  t.addCylinder(ox, oy + 1.5, oz, 2.8, 2.8, 1, { color: 'DARK_BLUISH_GRAY', studs: false, segments: seg });
  t.addBrick(ox, oy + 2.5, oz + 0.7, 5.2, 4.6, 4, { color: 'WHITE', studs: false });
  t.addSlope(ox, oy + 2.5, oz - 2.5, 5.2, 1.8, 4, { color: 'WHITE' });
  t.addTile(ox, oy + 6.5, oz + 0.7, 1, 4.6, { color: 'BRIGHT_LIGHT_ORANGE' });
  t.addPlate(ox + 1.6, oy + 6.5, oz + 1.6, 2, 2, { color: 'LIGHT_BLUISH_GRAY', studs: hero });
  for (const sx of [-1, 1] as const) {
    t.addBrick(ox + sx * 2.7, oy + 3, oz + 0.5, 0.3, 4.2, 3.2, { color: 'DARK_TURQUOISE', studs: false });
    t.addBar(ox + sx * 1.1, oy + 4.8, oz - 5.2, 5.6, 0.36, { color: 'GUNMETAL' });
    t.addBar(ox + sx * 1.1, oy + 4.8, oz - 7.8, 0.8, 0.48, { color: 'FLAT_SILVER' });
    t.addBar(ox + sx * 1.1, oy + 4.8, oz - 3.1, 1.4, 0.6, { color: 'DARK_BLUISH_GRAY' });
  }
  if (hero) {
    t.addSingleStud(ox - 1.4, oy + 6.5, oz + 0.2, { color: 'TRANS_LIGHT_BLUE', radius: 0.34 });
    t.addGrille(ox, oy + 2.5, oz + 3.4, 4, 0.9, { color: 'DARK_BLUISH_GRAY' });
  }
}

export function buildAnvil(detail: DetailLevel): ShipModelHandle {
  const hero = detail === 'hero';
  const asm = new BrickAssembler({ studScale: STUD, detail, seed: 4101 });
  const engineMat = getBrickMaterial('TRANS_LIGHT_BLUE', { emissive: 2.5, unique: hero });
  const hz: [BrickColorName, BrickColorName] = ['YELLOW', 'DARK_BLUISH_GRAY'];
  const hzOrange: [BrickColorName, BrickColorName] = ['BRIGHT_LIGHT_ORANGE', 'DARK_BLUISH_GRAY'];
  const pitch = hero ? 1.6 : 2.4;

  // ------------------------------------------------------------------ Head bar (gz -22..-14)
  for (let i = 0; i < 5; i++) {
    const x = -20 + i * 10;
    asm.addBrick(x, -5, -17, 10, 6, 3, { color: 'LIGHT_BLUISH_GRAY', studs: false });
    asm.addInvSlope(x, -5, -21, 10, 2, 3, { color: 'DARK_TURQUOISE' });
    asm.addBrick(x, -2, -18, 10, 8, 4, { color: i % 2 ? 'WHITE' : 'LIGHT_BLUISH_GRAY', studs: false });
    asm.addSlope(x, 2, -21, 10, 2, 3, { color: 'WHITE' });
  }
  asm.addTiledPanel(0, 2, -17, 50, 6, 3, {
    color: 'WHITE',
    tileW: 5,
    tileD: 3,
    studRatio: hero ? 0.3 : 0,
    accentColor: 'LIGHT_BLUISH_GRAY',
    accentRatio: 0.2,
  });
  // Stepped underside so the head bar catches light from below instead of reading as a slab.
  for (const sx of [-1, 1] as const) {
    asm.addBrick(sx * 14, -6, -17.2, 16, 4, 1, { color: 'LIGHT_BLUISH_GRAY', studs: false });
    asm.addBrick(sx * 14, -6.6, -17.2, 10, 2, 0.6, { color: 'DARK_TURQUOISE', studs: false });
    if (hero) {
      asm.addGrille(sx * 7.5, -5.4, -16, 2, 2, { color: 'DARK_BLUISH_GRAY', rot: [Math.PI, 0, 0] });
      asm.addCylinder(sx * 20, -6, -18.5, 0.7, 0.7, 1.5, { color: 'WHITE', rot: [Math.PI, 0, 0], studs: false });
      asm.addDome(sx * 20, -7.5, -18.5, 0.6, 0.5, { color: 'TRANS_LIGHT_BLUE', rot: [Math.PI, 0, 0], segments: 10, rings: 3 });
    }
  }
  // Turquoise sensor panel on the front face with three blisters.
  asm.addBrick(0, -2.6, -22.15, 9, 0.3, 5.2, { color: 'DARK_TURQUOISE', studs: false });
  for (const [x, r] of [[-3, 0.85], [0, 1.1], [3, 0.85]] as const) {
    asm.addDome(x, 0, -22.3, r, r * 0.8, { color: 'TRANS_LIGHT_BLUE', rot: [-Math.PI / 2, 0, 0], segments: hero ? 14 : 8, rings: hero ? 5 : 3 });
  }
  asm.addDome(0, 5, -16.5, 1.6, 1.1, { color: 'WHITE', segments: hero ? 16 : 8, rings: hero ? 5 : 3 });
  // Hazard bands: along the head top and on the front face, inboard of each cannon housing.
  for (const sx of [-1, 1] as const) {
    const a = sx > 0 ? 17 : -25;
    addHazardBand(asm, a, a + 8, -19.8, -18, 5, 0.6, pitch, hz);
    if (hero) addHazardBand(asm, a, a + 8, -0.75, 0.75, 0, 0.3, pitch, hz, 'xy', -22);
    else asm.addBrick(a + 4, -1.9, -22.15, 8, 0.3, 3.8, { color: 'YELLOW', studs: false });
  }

  // Cannon housings at the hammer ends.
  for (const sx of [-1, 1] as const) {
    const hx = sx * 27.5;
    asm.addBrick(hx, -6.5, -18, 5, 9, 12.5, { color: 'DARK_TURQUOISE', studs: false });
    asm.addInvSlope(hx, -7.5, -18.5, 4, 8, 1, { color: 'DARK_TURQUOISE' });
    asm.addTile(hx, 6, -17.5, 5, 8, { color: 'WHITE' });
    asm.addPlate(hx, 7, -15, 3, 2, { color: 'LIGHT_BLUISH_GRAY', studs: hero });
    asm.addSlope(hx, 6, -22, 5, 1, 1, { color: 'WHITE' });
    addHazardBand(asm, hx - 2.5, hx + 2.5, -21.4, -19.8, 7, 0.5, pitch, hz);
    // Barrel: shroud, barrel, muzzle brake.
    asm.addBar(hx, -0.25, -22.9, 1.4, 1.15, { color: 'DARK_BLUISH_GRAY' });
    asm.addBar(hx, -0.25, -23.9, 1.8, 0.5, { color: 'GUNMETAL' });
    asm.addBar(hx, -0.25, -24.8, 0.5, 0.64, { color: 'FLAT_SILVER' });
    asm.addBrick(hx + sx * 2.55, -2.5, -18, 0.2, 6, 5, { color: 'YELLOW', studs: false });
    if (hero) {
      asm.addBar(hx, -0.25, -23.6, 0.3, 0.72, { color: 'BRIGHT_LIGHT_ORANGE' });
      asm.addGrille(hx, -7.6, -15, 3, 2, { color: 'DARK_BLUISH_GRAY', rot: [Math.PI, 0, 0] });
      for (let k = 0; k < 3; k++) {
        asm.addBrick(hx + sx * 2.6, -5.5, -21 + k * 1.3, 0.2, 0.8, 1.6, { color: 'DARK_BLUISH_GRAY', studs: false });
      }
    }
  }

  // ------------------------------------------------------------------ Neck (gz -14..-7)
  asm.addBrick(0, -6, -10.5, 12, 7, 11, { color: 'LIGHT_BLUISH_GRAY', studs: false });
  asm.addTile(0, 5, -10.5, 12, 7, { color: 'WHITE' });
  for (const sx of [-1, 1] as const) {
    asm.addBrick(sx * 6.05, -3, -10.5, 0.2, 5, 6, { color: 'DARK_TURQUOISE', studs: false });
  }
  asm.addFramedCanopy(0, 6, -10.5, 6, 4, 4.5, 1.5, 6, {
    frameColor: 'WHITE',
    glassColor: 'TRANS_LIGHT_BLUE',
    pilotColor: 'BRIGHT_LIGHT_ORANGE',
  });
  asm.addCurvedSlope(0, 6, -6, 6, 3, 3, { color: 'WHITE', rot: [0, Math.PI, 0] });

  // ------------------------------------------------------------------ Centre spine (gz -7..22)
  asm.addBrick(0, -6, 7.5, 14, 29, 10, { color: 'LIGHT_BLUISH_GRAY', studs: false });
  asm.addTiledPanel(0, 4, 8, 12, 28, 2, {
    color: 'WHITE',
    tileW: 4,
    tileD: 4,
    studRatio: hero ? 0.3 : 0,
    accentColor: 'LIGHT_BLUISH_GRAY',
    accentRatio: 0.18,
  });
  asm.addTile(0, 6, 15.5, 2, 13, { color: 'DARK_TURQUOISE' });
  for (const sx of [-1, 1] as const) {
    // Shoulders sloping down onto the wings.
    asm.addSlope(sx * 8, 3, 8, 26, 2, 3, { color: 'WHITE', rot: [0, -sx * Math.PI * 0.5, 0] });
  }
  // Rear face vents.
  asm.addBrick(0, -4, 22.2, 10, 0.4, 7, { color: 'DARK_BLUISH_GRAY', studs: false });
  if (hero) {
    for (let k = 0; k < 4; k++) {
      asm.addBrick(0, -3 + k * 1.6, 22.5, 8.6, 0.3, 0.6, { color: 'GUNMETAL', studs: false });
    }
  }

  // ------------------------------------------------------------------ Flying wing (each side)
  for (const sx of [-1, 1] as const) {
    const m = (pts: Pt[]): Pt[] => pts.map(([x, z]) => [x * sx, z] as Pt);
    // Leading edge (right-wing coordinates) and its inset line 1.5 studs behind it.
    const le0: Pt = [6, -7];
    const le1: Pt = [24, 12];
    const ldx = le1[0] - le0[0];
    const ldz = le1[1] - le0[1];
    const llen = Math.hypot(ldx, ldz);
    const nX = ldz / llen; // outward normal (+x, -z)
    const nZ = -ldx / llen;
    const inset = 1.5;
    const zAt = (x: number): number => le0[1] - nZ * inset + ((x - (le0[0] - nX * inset)) / ldx) * ldz;
    const tipX = 22.9;
    // Structural core, then a white top skin and a grey lower skin inset from the leading edge.
    asm.addPolygonPlate(0, -1, 0, m([le0, le1, [24, 22], [6, 22]]), 2, { color: 'LIGHT_BLUISH_GRAY' });
    asm.addPolygonPlate(0, 1, 0, m([[6, zAt(6)], [tipX, zAt(tipX)], [tipX, 21], [6, 21]]), 2, { color: 'WHITE' });
    asm.addPolygonPlate(0, -3, 0, m([[6, zAt(6)], [16, zAt(16)], [16, 21], [6, 21]]), 2, { color: 'LIGHT_BLUISH_GRAY' });
    // Leading-edge chamfers above and below, rotated to the sweep.
    const yaw = Math.atan2(-nX * sx, -nZ);
    const midX = (le0[0] + le1[0]) / 2 - nX * inset * 0.5;
    const midZ = (le0[1] + le1[1]) / 2 - nZ * inset * 0.5;
    asm.addSlope(sx * midX, 1, midZ, llen - 0.6, inset, 2, { color: 'WHITE', rot: [0, yaw, 0] });
    const lowLen = (16 - 6) / (ldx / llen);
    const lowX = 6 + (16 - 6) / 2 + nX * 0 - nX * inset * 0.5;
    const lowZ = le0[1] + (ldz * (16 - 6)) / ldx / 2 - nZ * inset * 0.5;
    asm.addInvSlope(sx * lowX, -3, lowZ, lowLen, inset, 2, { color: 'LIGHT_BLUISH_GRAY', rot: [0, yaw, 0] });
    // Turquoise panel and stud patch on the upper skin.
    asm.addPolygonPlate(0, 3, 0, m([[15, 9], [21.5, 15], [21.5, 19.5], [15, 19.5]]), 0.6, { color: 'DARK_TURQUOISE' });
    asm.addPlate(sx * 9, 3, 6, 3, 6, { color: 'LIGHT_BLUISH_GRAY', studs: hero });
    // Turquoise pinstripe tracing the leading edge, and a turquoise panel under the wing.
    asm.addPolygonPlate(0, 3, 0, m([[8, zAt(8) + 0.4], [20.5, zAt(20.5) + 0.4], [20.5, zAt(20.5) + 1.3], [8, zAt(8) + 1.3]]), 0.4, {
      color: 'DARK_TURQUOISE',
    });
    asm.addPolygonPlate(0, -3.6, 0, m([[8, zAt(8) + 1.5], [15, zAt(15) + 1.5], [15, 19], [8, 19]]), 0.6, {
      color: 'DARK_TURQUOISE',
    });
    // Trailing-edge flap strip and hazard band between the engines.
    for (const [a, b] of [[6.2, 8.5], [12.5, 17.5], [21.5, 24]]) {
      asm.addTile((sx * (a + b)) / 2, -1, 22.6, b - a, 1.2, { color: 'LIGHT_BLUISH_GRAY' });
    }
    addHazardBand(asm, sx > 0 ? 12.6 : -17.4, sx > 0 ? 17.4 : -12.6, 19.6, 20.9, 3, 0.5, pitch, hzOrange);

    // Two engines set into the trailing edge.
    for (const ex of [sx * 10.5, sx * 19.5]) {
      asm.addBar(ex, 1, 17, 10, 1.9, { color: 'WHITE', segments: hero ? 16 : 8 });
      asm.addCylinder(ex, 1, 12.05, 1.9, 0.7, 7, {
        color: 'LIGHT_BLUISH_GRAY',
        rot: [-Math.PI / 2, 0, 0],
        segments: hero ? 16 : 8,
        studs: false,
      });
      asm.addBar(ex, 1, 18.5, 0.6, 2.0, { color: 'DARK_TURQUOISE', segments: hero ? 16 : 8 });
      asm.addEngineNozzle(ex, 1, 22, 1.75, 1.5, 4.5, {
        outerColor: 'DARK_BLUISH_GRAY',
        coreColor: 'TRANS_LIGHT_BLUE',
        coreMaterialOverride: engineMat,
        coreMaterialKey: 'anvil_glow',
        ribs: 2,
      });
    }

    // Wingtip endplate fin: white with a turquoise band and an orange cap.
    const fx = sx * 24.4;
    addFin(asm, fx, -8, [[0, 15], [0, 22.6], [9.8, 23.6], [9.8, 19.4]], 2.5, 0, 'WHITE');
    addFin(asm, fx, -8, [[9.8, 19.4], [9.8, 23.6], [11.6, 23.8], [11.6, 20.2]], 2.5, 0, 'BRIGHT_LIGHT_ORANGE');
    const band: Pt[] = [[6, 17.7], [6, 23.2], [7.2, 23.33], [7.2, 18.23]];
    addFin(asm, fx + sx * 0.55, -8, band, 0.6, 0, 'DARK_TURQUOISE');
    addFin(asm, fx - sx * 0.55, -8, band, 0.6, 0, 'DARK_TURQUOISE');
  }

  // ------------------------------------------------------------------ Deep belly and bomb bay
  // Deep bulkheads fore and aft frame an open bay; the dark doors are slid up the flanks so the
  // bomb racks hang visibly below the bay walls.
  asm.addInvSlope(0, -16, -10, 13, 4, 10, { color: 'LIGHT_BLUISH_GRAY' });
  asm.addInvSlope(0, -16, 17, 13, 4, 10, { color: 'LIGHT_BLUISH_GRAY', rot: [0, Math.PI, 0] });
  asm.addBrick(0, -7, 3.5, 10, 23, 1, { color: 'BLACK', studs: false });
  for (const sx of [-1, 1] as const) {
    asm.addBrick(sx * 5.75, -13, 3.5, 1.5, 23, 7, { color: 'LIGHT_BLUISH_GRAY', studs: false });
    asm.addBrick(sx * 6.7, -12, 3.5, 0.4, 21, 7, { color: 'DARK_BLUISH_GRAY', studs: false });
    if (hero) addHazardBand(asm, -8, 15, sx * 5.75 - 0.75, sx * 5.75 + 0.75, -13.4, 0.4, pitch, hz, 'xz-along-z');
    else asm.addTile(sx * 5.75, -13.4, 3.5, 1.5, 23, { color: 'YELLOW' }, 0.4);
    if (hero) {
      for (let k = 0; k < 5; k++) {
        asm.addBrick(sx * 6.95, -9.5, -5 + k * 4.5, 0.15, 0.5, 2.5, { color: 'GUNMETAL', studs: false });
      }
    }
    // Bomb rack rail and bombs.
    const bx = sx * 2.3;
    asm.addBar(bx, -7.8, 3.5, 22, 0.35, { color: 'DARK_BLUISH_GRAY' });
    for (const bz of [-3.5, 3.5, 10.5]) {
      asm.addBrick(bx, -11, bz, 0.6, 1.4, 3.5, { color: 'GUNMETAL', studs: false });
      asm.addBar(bx, -14, bz, 5, 1.0, { color: 'DARK_BLUISH_GRAY', segments: hero ? 12 : 8 });
      asm.addCylinder(bx, -14, bz - 2.45, 1.0, 0.25, 4, {
        color: 'YELLOW',
        rot: [-Math.PI / 2, 0, 0],
        segments: hero ? 12 : 8,
        studs: false,
      });
      if (hero) {
        asm.addBar(bx, -14, bz + 2.6, 0.4, 1.05, { color: 'GUNMETAL' });
        asm.addBrick(bx, -17, bz + 2.2, 0.2, 1.2, 6, { color: 'GUNMETAL', studs: false });
        asm.addBrick(bx, -14.3, bz + 2.2, 2.4, 1.2, 0.6, { color: 'GUNMETAL', studs: false });
      }
    }
  }

  // ------------------------------------------------------------------ Dorsal turret
  let turretAsm: BrickAssembler | null = null;
  if (hero) {
    turretAsm = new BrickAssembler({ studScale: STUD, detail, seed: 4102 });
    buildTurret(turretAsm, 0, 0, 0, hero);
  } else {
    buildTurret(asm, TURRET_POS[0], TURRET_POS[1], TURRET_POS[2], hero);
  }

  const built = asm.build('BrickAnvil');
  const root = built.group;
  const allBoxes = asm.getPartBoxes();
  let turretPivot: THREE.Group | null = null;
  if (turretAsm) {
    const tb = turretAsm.build('AnvilTurret');
    turretPivot = tb.group;
    turretPivot.position.copy(asm.toLocalPos(...TURRET_POS));
    root.add(turretPivot);
    turretPivot.updateMatrix();
    allBoxes.push(...turretAsm.getPartBoxes(turretPivot.matrix));
  }

  const report = checkBoxesConnectivity(allBoxes, 0.28 * STUD);
  root.userData.brickPartCount = report.totalParts;
  root.userData.brickConnectivity = report;
  if (!report.connected) {
    console.warn(`[anvil] ${report.detachedCount} detached part(s) across ${report.componentCount} components`);
  }

  const uniqueMats = hero ? [engineMat] : [];

  return {
    id: 'anvil',
    root,
    muzzles: [asm.toLocalPos(-27.5, -0.25, -25.2), asm.toLocalPos(27.5, -0.25, -25.2)],
    torpedoMuzzles: [asm.toLocalPos(-2.3, -14, -7.8), asm.toLocalPos(2.3, -14, -7.8)],
    engineMeshes: built.engineMeshes,
    cockpitOffset: asm.toLocalPos(0, 8.6, -10.9),
    boundingRadius: honestRadius(root),
    // Dominant hull colours by area (part counts over-weight small stripes and greebles).
    brickColors: (['LIGHT_BLUISH_GRAY', 'WHITE', 'DARK_TURQUOISE', 'YELLOW', 'DARK_BLUISH_GRAY'] as BrickColorName[]).map(getBrickHex),
    updateAnimation: (_dt, time, state) => {
      if (turretPivot) turretPivot.rotation.y = Math.sin(time * 0.55) * 0.9;
      modulateEngines(built.engineMeshes, 2.5, time, state);
    },
    dispose: () => {
      root.traverse((o) => {
        if (o instanceof THREE.Mesh) o.geometry.dispose();
      });
      for (const m of uniqueMats) m.dispose();
    },
  };
}
