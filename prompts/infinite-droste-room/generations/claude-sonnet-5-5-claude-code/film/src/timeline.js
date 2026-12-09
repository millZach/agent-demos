// Film time -> camera. One unit of tau is one reality. The camera offset from the fixed
// point F is scaled by S^tau, so the move is self-similar and the zoom can go on forever.
import * as THREE from 'three';
import { SCREEN, S, F, screenZ } from './layout.js';
import { DUR, PI2 } from './common.js';

export const BOUNDS = [0, 8.5, 17.5, 27, 36.5, 45];
export const LEVELS = 5;
const wrap = (v, m) => ((v % m) + m) % m;

// ---- speed -------------------------------------------------------------------------
const secant = (i) => 1 / (BOUNDS[wrap(i, LEVELS) + 1] - BOUNDS[wrap(i, LEVELS)]);
const slope = (i) => 2 / (1 / secant(i - 1) + 1 / secant(i));
function phi(t) {
  let i = 0;
  while (i < LEVELS - 1 && t >= BOUNDS[i + 1]) i++;
  const h = BOUNDS[i + 1] - BOUNDS[i], s = (t - BOUNDS[i]) / h, s2 = s * s, s3 = s2 * s;
  return i * (2 * s3 - 3 * s2 + 1) + h * slope(i) * (s3 - 2 * s2 + s)
    + (i + 1) * (-2 * s3 + 3 * s2) + h * slope(i + 1) * (s3 - s2);
}
// fast through each monitor, slower across each desk
const SURGE = 0.72, PEAK = 0.15;
export function tauOf(t) {
  const p = phi(wrap(t, DUR));
  return p + (SURGE / PI2) * (Math.sin(PI2 * (p - PEAK)) + Math.sin(PI2 * PEAK));
}

// ---- choreography ------------------------------------------------------------------
// u: position inside the level. d: camera offset from F. e: look target offset.
// q: focus target offset. a: aperture in pixels at 1080p. r: roll.
const K = (tau, d, e, q, a, r = 0) => ({ tau, v: [...d, ...e, ...q, a, r] });
const KEYS = [
  // walnut desk
  K(0.00, [1.7, 1.95, 11.5], [0, -0.95, 0.85], [0, -1.35, 2.1], 11),
  K(0.18, [0.8, 1.05, 11.2], [0, -0.35, 0.25], [0, -0.5, 0.9], 8, 0.02),
  K(0.37, [0.05, 0.12, 11.0], [0, 0, 0], [0, 0, 0.35], 4),
  K(0.58, [-1.9, 1.9, 11.3], [0, -0.7, 0.6], [0, -0.8, 1.0], 4, -0.025),
  K(0.80, [-3.1, 2.6, 10.9], [0, -1.35, 1.1], [0, -1.8, 1.8], 6),
  // blueprint: low race across the keys
  K(1.00, [-3.0, 1.15, 10.6], [0.2, -1.25, 1.3], [0, -2.2, 2.3], 8),
  K(1.18, [-1.3, 0.55, 10.8], [0, -0.55, 0.6], [0, -0.8, 1.2], 6, -0.03),
  K(1.37, [0, 0.12, 11.0], [0, 0, 0], [0, 0, 0.35], 3),
  K(1.58, [2.0, 1.7, 11.5], [0, -0.6, 0.5], [0, -0.8, 1.0], 4, 0.025),
  K(1.80, [3.7, 3.1, 10.8], [0.2, -1.5, 1.0], [0, -1.8, 1.8], 6),
  // marble: over the basin
  K(2.00, [4.1, 1.85, 10.2], [0.9, -1.45, 1.2], [2.2, -2.1, 2.3], 9),
  K(2.18, [2.5, 1.25, 10.4], [0.3, -0.65, 0.5], [0.8, -1.0, 1.0], 7, 0.025),
  K(2.37, [0.05, 0.12, 11.0], [0, 0, 0], [0, 0, 0.35], 3),
  K(2.58, [-1.8, 1.7, 11.5], [0, -0.6, 0.5], [0, -0.8, 1.0], 4, -0.02),
  K(2.80, [-3.3, 2.4, 10.9], [0, -1.2, 0.9], [0, -1.8, 1.6], 6),
  // greenhouse: under the fronds
  K(3.00, [-3.0, 0.85, 10.7], [0.1, -1.0, 1.1], [0, -2.0, 2.2], 10),
  K(3.18, [-1.3, 0.5, 10.8], [0, -0.45, 0.5], [0, -0.7, 1.0], 8, -0.02),
  K(3.37, [0, 0.1, 11.0], [0, 0, 0], [0, 0, 0.35], 3),
  K(3.60, [0.4, 0.8, 11.5], [0, -0.2, 0.1], [0, -0.2, 0.3], 3, 0.03),
  K(3.80, [0.25, 1.2, 11.3], [0, -0.4, 0.3], [0, -0.5, 0.6], 4),
  // prism: dead centre down the tunnel of frames
  K(4.00, [0, 1.05, 11.2], [0, -0.35, 0.2], [0, -0.5, 0.7], 5),
  K(4.18, [0, 0.45, 11.1], [0, -0.12, 0], [0, -0.1, 0.4], 4, 0.05),
  K(4.37, [0, 0.1, 11.0], [0, 0, 0], [0, 0, 0.35], 3),
  K(4.58, [1.1, 1.6, 11.3], [0, -0.5, 0.4], [0, -0.6, 0.8], 4, -0.02),
  K(4.80, [2.6, 3.1, 11.2], [0, -1.35, 1.0], [0, -1.7, 1.7], 7),
];
const N = KEYS.length;
const at = (i) => {
  const k = KEYS[wrap(i, N)];
  return { v: k.v, tau: k.tau + Math.floor(i / N) * LEVELS };
};
function sample(tau) {
  const x = wrap(tau, LEVELS);
  let i = N - 1;
  while (i > 0 && KEYS[i].tau > x) i--;
  const p0 = at(i - 1), p1 = at(i), p2 = at(i + 1), p3 = at(i + 2);
  const h = p2.tau - p1.tau, s = (x - p1.tau) / h, s2 = s * s, s3 = s2 * s;
  return p1.v.map((v1, j) => {
    const m1 = (p2.v[j] - p0.v[j]) / (p2.tau - p0.tau), m2 = (p3.v[j] - p1.v[j]) / (p3.tau - p1.tau);
    return v1 * (2 * s3 - 3 * s2 + 1) + h * m1 * (s3 - 2 * s2 + s) + p2.v[j] * (-2 * s3 + 3 * s2) + h * m2 * (s3 - s2);
  });
}

export const FOV = 40;
const target = new THREE.Vector3(), focus = new THREE.Vector3(), fwd = new THREE.Vector3();

/** Pose the camera at tau, expressed in the coordinates of reality number `level`. */
export function pose(camera, tau, level) {
  const v = sample(tau);
  const g = Math.pow(S, tau - level);
  camera.position.set(v[0], v[1], v[2]).multiplyScalar(g).add(F);
  target.set(v[3], v[4], v[5]).multiplyScalar(g).add(F);
  focus.set(v[6], v[7], v[8]).multiplyScalar(g).add(F);
  const dist = camera.position.distanceTo(target);
  camera.up.set(0, 1, 0);
  camera.lookAt(target);
  camera.rotateZ(v[10]);
  camera.fov = FOV;
  camera.aspect = 16 / 9;
  camera.near = Math.max(0.02, dist * 0.04);
  camera.far = dist * 4 + 600;
  camera.updateProjectionMatrix();
  camera.updateMatrixWorld(true);
  fwd.set(0, 0, -1).applyQuaternion(camera.quaternion);
  return { focus: Math.max(camera.near * 2, focus.sub(camera.position).dot(fwd)), aperture: Math.max(0, v[9]), dist };
}

// ---- when does the glass fill the frame? --------------------------------------------
const probe = new THREE.PerspectiveCamera();
const ray = new THREE.Vector3();
function covers(camera) {
  for (const cx of [-1, 1]) {
    for (const cy of [-1, 1]) {
      ray.set(cx, cy, 0.5).unproject(camera).sub(camera.position);
      if (ray.z >= 0) return false;
      const o = camera.position;
      let t = -o.z / ray.z;
      for (let i = 0; i < 4; i++) t = (screenZ(o.x + ray.x * t) - o.z) / ray.z;
      if (t <= 0) return false;
      if (Math.abs(o.x + ray.x * t) > SCREEN.w / 2 - 0.03) return false;
      if (Math.abs(o.y + ray.y * t - SCREEN.cy) > SCREEN.h / 2 - 0.03) return false;
    }
  }
  return true;
}
export const SWITCH = (() => {
  const out = [];
  for (let k = 0; k < LEVELS; k++) {
    let u = 0.05;
    for (; u < 0.95; u += 0.001) {
      pose(probe, k + u, k);
      if (covers(probe)) break;
    }
    out.push(k + u + 0.004);
  }
  return out;
})();
export const switchTau = (n) => SWITCH[wrap(n, LEVELS)] + Math.floor(n / LEVELS) * LEVELS;

/** Film seconds at which the camera passes into each next reality. */
export const SWITCH_TIMES = SWITCH.map((s) => {
  let lo = 0, hi = DUR;
  for (let i = 0; i < 50; i++) {
    const mid = (lo + hi) / 2;
    if (tauOf(Math.min(mid, DUR - 1e-6)) < s) lo = mid; else hi = mid;
  }
  return lo;
});

export function stateAt(t) {
  const tau = tauOf(t);
  let level = 0;
  while (level < LEVELS && tau >= SWITCH[level]) level++;
  return { tau, level };
}
