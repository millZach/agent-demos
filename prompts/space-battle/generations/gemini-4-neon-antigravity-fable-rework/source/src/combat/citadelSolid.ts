import * as THREE from 'three';
import type { CitadelShape } from '../types';

/**
 * The one solid test for the Citadel, shared by flight collision, shots, AI avoidance and aiming.
 *
 * The station is two stepped square pyramids standing base to base along Y. Between them is the
 * seam, an open gap |y| < seamHalfHeight that holds the reactor core, crossed by square pylons
 * that join the two halves. Everything here reads from `CitadelShape`, so it scales with the model.
 *
 * Coordinates are station-local: subtract the station root's world position. The battle never
 * rotates or scales the root (size lives in `CitadelShape`), so a plain translation is enough.
 *
 * Solids are inflated by `margin` as boxes (square corners), which is slightly conservative at
 * corners and makes every push-out normal axis-aligned.
 */

/** Height of the station's numbers in the model's own reference build (radius 420). */
const REFERENCE_APEX = 420;
/** Surface detail (greebles, rails, curbs, face details) stands up to about this far off the hull planes. */
const REFERENCE_RELIEF = 6;
/** Nudge past a candidate exit before re-testing it, so a point on the boundary counts as free. */
const EXIT_EPSILON = 1e-3;

/** How far surface detail stands proud of the `CitadelShape` planes at this station's size. */
export function citadelSurfaceRelief(shape: CitadelShape): number {
  return (REFERENCE_RELIEF * shape.apexHeight) / REFERENCE_APEX;
}

export interface CitadelSolidResult {
  /** True when the point is inside the solid inflated by the margin. */
  inside: boolean;
  /** Distance to move along `normal` to reach free space; 0 when outside. */
  depth: number;
  /** Unit push-out direction (station-local, axis-aligned); zero when outside. */
  normal: THREE.Vector3;
  /** Nearest free point found: the input point moved `depth` along `normal`. */
  exit: THREE.Vector3;
}

export function createCitadelSolidResult(): CitadelSolidResult {
  return { inside: false, depth: 0, normal: new THREE.Vector3(), exit: new THREE.Vector3() };
}

/**
 * Whether a station-local point lies inside solid Citadel (a pyramid step of either half, or a
 * pylon) inflated by `margin`. The seam gap and the space outside are free.
 *
 * Pylons stand inside the base footprint (they join the two halves), so anything wider than the
 * largest step is free.
 */
export function isInsideCitadelSolid(
  shape: CitadelShape,
  x: number,
  y: number,
  z: number,
  margin: number
): boolean {
  const r = Math.max(Math.abs(x), Math.abs(z));
  if (r > shape.baseHalfWidth + margin) return false;
  const ay = Math.abs(y);
  const steps = shape.steps;
  for (let i = 0; i < steps.length; i++) {
    const s = steps[i];
    if (ay >= s.yMin - margin && ay <= s.yMax + margin && r <= s.halfWidth + margin) return true;
  }
  if (ay <= shape.seamHalfHeight + margin) {
    const pylons = shape.pylons;
    for (let i = 0; i < pylons.length; i++) {
      const p = pylons[i];
      const hw = p.halfWidth + margin;
      if (Math.abs(x - p.x) <= hw && Math.abs(z - p.z) <= hw) return true;
    }
  }
  return false;
}

/**
 * Inside test plus the nearest way out. Candidates are: sideways out of the pyramid at the same
 * height, up (or down) over the steps, into the seam, out of each pylon face, and finally past the
 * base footprint (always free). The shortest candidate whose exit point is free wins.
 *
 * Pure apart from writing into `out`, which callers pass in to avoid per-frame allocation.
 */
export function queryCitadelSolid(
  shape: CitadelShape,
  x: number,
  y: number,
  z: number,
  margin: number,
  out: CitadelSolidResult = createCitadelSolidResult()
): CitadelSolidResult {
  out.inside = false;
  out.depth = 0;
  out.normal.set(0, 0, 0);
  out.exit.set(x, y, z);
  if (!isInsideCitadelSolid(shape, x, y, z, margin)) return out;
  out.inside = true;

  const ax = Math.abs(x);
  const az = Math.abs(z);
  const ay = Math.abs(y);
  const r = Math.max(ax, az);
  const sy = y >= 0 ? 1 : -1;
  const steps = shape.steps;

  // Horizontal escape runs along the dominant axis of the square footprint.
  const latX = ax >= az;
  const latSign = latX ? (x >= 0 ? 1 : -1) : z >= 0 ? 1 : -1;
  const lnx = latX ? latSign : 0;
  const lnz = latX ? 0 : latSign;

  let best = Infinity;
  let nx = 0;
  let ny = 0;
  let nz = 0;
  const tryExit = (d: number, cx: number, cy: number, cz: number): void => {
    if (d < 0 || d >= best) return;
    const k = d + EXIT_EPSILON;
    if (isInsideCitadelSolid(shape, x + cx * k, y + cy * k, z + cz * k, margin)) return;
    best = d;
    nx = cx;
    ny = cy;
    nz = cz;
  };

  // 1. Sideways out of the pyramid at this height (the widest step covering it).
  let covering = -Infinity;
  for (let i = 0; i < steps.length; i++) {
    const s = steps[i];
    if (ay >= s.yMin - margin && ay <= s.yMax + margin) covering = Math.max(covering, s.halfWidth + margin);
  }
  if (covering >= r) tryExit(covering - r, lnx, 0, lnz);

  // 2. Away from the seam, over every step that still covers this footprint radius.
  let top = ay;
  let grew = true;
  while (grew) {
    grew = false;
    for (let i = 0; i < steps.length; i++) {
      const s = steps[i];
      if (r <= s.halfWidth + margin && s.yMin - margin <= top && s.yMax + margin > top) {
        top = s.yMax + margin;
        grew = true;
      }
    }
  }
  if (top > ay) tryExit(top - ay, 0, sy, 0);

  // 3. Toward the seam, if the inflated gap is still open.
  let seamFloor = Infinity;
  for (let i = 0; i < steps.length; i++) seamFloor = Math.min(seamFloor, steps[i].yMin - margin);
  if (seamFloor > 0 && ay > seamFloor) tryExit(ay - seamFloor, 0, -sy, 0);

  // 4. Out of any pylon face.
  if (ay <= shape.seamHalfHeight + margin) {
    const pylons = shape.pylons;
    for (let i = 0; i < pylons.length; i++) {
      const p = pylons[i];
      const hw = p.halfWidth + margin;
      if (Math.abs(x - p.x) > hw || Math.abs(z - p.z) > hw) continue;
      tryExit(p.x + hw - x, 1, 0, 0);
      tryExit(x - (p.x - hw), -1, 0, 0);
      tryExit(p.z + hw - z, 0, 0, 1);
      tryExit(z - (p.z - hw), 0, 0, -1);
    }
  }

  // 5. Past the base footprint: free at any height.
  if (!Number.isFinite(best)) {
    best = Math.max(0, shape.baseHalfWidth + margin - r) + EXIT_EPSILON;
    nx = lnx;
    ny = 0;
    nz = lnz;
  }

  out.depth = best;
  out.normal.set(nx, ny, nz);
  out.exit.set(x + nx * best, y + ny * best, z + nz * best);
  return out;
}

/**
 * First point where the station-local segment a->b enters the solid inflated by `margin`, as a
 * fraction t in [0, 1] along it (0 when `a` is already inside), or -1 when it stays clear.
 * Samples about every two-thirds of the surface relief, then bisects to the boundary.
 */
export function citadelSegmentEntry(
  shape: CitadelShape,
  ax: number,
  ay: number,
  az: number,
  bx: number,
  by: number,
  bz: number,
  margin: number
): number {
  const reach = shape.baseHalfWidth + margin;
  let top = 0;
  for (let i = 0; i < shape.steps.length; i++) top = Math.max(top, shape.steps[i].yMax);
  top += margin;
  if (
    Math.min(ax, bx) > reach ||
    Math.max(ax, bx) < -reach ||
    Math.min(az, bz) > reach ||
    Math.max(az, bz) < -reach ||
    Math.min(ay, by) > top ||
    Math.max(ay, by) < -top
  ) {
    return -1;
  }
  if (isInsideCitadelSolid(shape, ax, ay, az, margin)) return 0;

  const dx = bx - ax;
  const dy = by - ay;
  const dz = bz - az;
  const len = Math.sqrt(dx * dx + dy * dy + dz * dz);
  const stepLen = Math.max(0.5, citadelSurfaceRelief(shape) * 0.66);
  const n = Math.max(1, Math.ceil(len / stepLen));
  let t0 = 0;
  for (let k = 1; k <= n; k++) {
    const t1 = k / n;
    if (isInsideCitadelSolid(shape, ax + dx * t1, ay + dy * t1, az + dz * t1, margin)) {
      let lo = t0;
      let hi = t1;
      for (let it = 0; it < 10; it++) {
        const mid = (lo + hi) * 0.5;
        if (isInsideCitadelSolid(shape, ax + dx * mid, ay + dy * mid, az + dz * mid, margin)) hi = mid;
        else lo = mid;
      }
      return hi;
    }
    t0 = t1;
  }
  return -1;
}

/** Half-width of the solid square cross-section at station-local height y (0 in the seam or above the top step). */
export function citadelHalfWidthAt(shape: CitadelShape, y: number): number {
  const ay = Math.abs(y);
  let hw = 0;
  for (let i = 0; i < shape.steps.length; i++) {
    const s = shape.steps[i];
    if (ay >= s.yMin && ay <= s.yMax) hw = Math.max(hw, s.halfWidth);
  }
  return hw;
}
