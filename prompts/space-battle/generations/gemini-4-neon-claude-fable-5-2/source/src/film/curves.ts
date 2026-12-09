import * as THREE from 'three';

/**
 * Smooth, analytic motion for the film. Everything here is a pure function of time, so a path
 * evaluated at any sub-frame instant gives the same answer on every run: no integration state,
 * no frame-rate dependence, and continuous velocity AND acceleration (C2), which is what makes
 * camera and ship motion read as smooth rather than "keyframed".
 */

export const clamp01 = (x: number): number => (x < 0 ? 0 : x > 1 ? 1 : x);
export const lerp = (a: number, b: number, t: number): number => a + (b - a) * t;
export const smooth = (x: number): number => {
  const t = clamp01(x);
  return t * t * (3 - 2 * t);
};
export const smoother = (x: number): number => {
  const t = clamp01(x);
  return t * t * t * (t * (t * 6 - 15) + 10);
};
export const ramp = (t: number, a: number, b: number): number => smoother((t - a) / (b - a));
export const easeOutCubic = (x: number): number => 1 - Math.pow(1 - clamp01(x), 3);
export const easeOutExpo = (x: number): number => (x >= 1 ? 1 : 1 - Math.pow(2, -10 * clamp01(x)));
export const easeInCubic = (x: number): number => Math.pow(clamp01(x), 3);

/** A bump that rises over `attack` seconds from t0, holds, and falls over `release` before t1. */
export function window01(t: number, t0: number, t1: number, attack: number, release: number): number {
  if (t <= t0 || t >= t1) return 0;
  return Math.min(smoother((t - t0) / attack), smoother((t1 - t) / release));
}

/**
 * Natural cubic spline through (t_i, v_i): C2 continuous, exact at the knots.
 * `clampEnds` zeroes the end slopes, giving an eased start and stop.
 */
export class Spline1 {
  private readonly t: number[];
  private readonly v: number[];
  private readonly m: number[]; // second derivatives

  constructor(knots: ReadonlyArray<readonly [number, number]>, private readonly clampEnds = false) {
    const n = knots.length;
    this.t = knots.map((k) => k[0]);
    this.v = knots.map((k) => k[1]);
    this.m = new Array<number>(n).fill(0);
    if (n < 3 && !clampEnds) return;
    if (n < 2) return;
    // Tridiagonal solve for second derivatives.
    const a = new Array<number>(n).fill(0);
    const b = new Array<number>(n).fill(0);
    const c = new Array<number>(n).fill(0);
    const d = new Array<number>(n).fill(0);
    for (let i = 1; i < n - 1; i++) {
      const h0 = this.t[i] - this.t[i - 1];
      const h1 = this.t[i + 1] - this.t[i];
      a[i] = h0;
      b[i] = 2 * (h0 + h1);
      c[i] = h1;
      d[i] = 6 * ((this.v[i + 1] - this.v[i]) / h1 - (this.v[i] - this.v[i - 1]) / h0);
    }
    if (clampEnds) {
      const h0 = this.t[1] - this.t[0];
      b[0] = 2 * h0;
      c[0] = h0;
      d[0] = 6 * ((this.v[1] - this.v[0]) / h0);
      const hn = this.t[n - 1] - this.t[n - 2];
      a[n - 1] = hn;
      b[n - 1] = 2 * hn;
      d[n - 1] = 6 * (-(this.v[n - 1] - this.v[n - 2]) / hn);
    } else {
      b[0] = 1;
      b[n - 1] = 1;
    }
    for (let i = 1; i < n; i++) {
      const w = a[i] / b[i - 1];
      b[i] -= w * c[i - 1];
      d[i] -= w * d[i - 1];
    }
    this.m[n - 1] = d[n - 1] / b[n - 1];
    for (let i = n - 2; i >= 0; i--) this.m[i] = (d[i] - c[i] * this.m[i + 1]) / b[i];
  }

  private seg(time: number): number {
    const n = this.t.length;
    if (time <= this.t[0]) return 0;
    if (time >= this.t[n - 1]) return n - 2;
    let lo = 0;
    let hi = n - 1;
    while (hi - lo > 1) {
      const mid = (lo + hi) >> 1;
      if (this.t[mid] <= time) lo = mid;
      else hi = mid;
    }
    return lo;
  }

  /** Value. Outside the knot range the curve continues along its end tangent. */
  at(time: number): number {
    const n = this.t.length;
    if (n === 1) return this.v[0];
    if (time < this.t[0]) return this.v[0] + this.slope(this.t[0]) * (time - this.t[0]);
    if (time > this.t[n - 1]) return this.v[n - 1] + this.slope(this.t[n - 1]) * (time - this.t[n - 1]);
    const i = this.seg(time);
    const h = this.t[i + 1] - this.t[i];
    const A = (this.t[i + 1] - time) / h;
    const B = (time - this.t[i]) / h;
    return (
      A * this.v[i] +
      B * this.v[i + 1] +
      ((A * A * A - A) * this.m[i] + (B * B * B - B) * this.m[i + 1]) * (h * h) / 6
    );
  }

  slope(time: number): number {
    const n = this.t.length;
    if (n === 1) return 0;
    const tc = Math.min(this.t[n - 1], Math.max(this.t[0], time));
    const i = this.seg(tc);
    const h = this.t[i + 1] - this.t[i];
    const A = (this.t[i + 1] - tc) / h;
    const B = (tc - this.t[i]) / h;
    return (
      (this.v[i + 1] - this.v[i]) / h -
      ((3 * A * A - 1) * this.m[i] * h) / 6 +
      ((3 * B * B - 1) * this.m[i + 1] * h) / 6
    );
  }

  accel(time: number): number {
    const n = this.t.length;
    if (n === 1 || time < this.t[0] || time > this.t[n - 1]) return 0;
    const i = this.seg(time);
    const h = this.t[i + 1] - this.t[i];
    const A = (this.t[i + 1] - time) / h;
    const B = (time - this.t[i]) / h;
    return A * this.m[i] + B * this.m[i + 1];
  }

  get start(): number {
    return this.t[0];
  }

  get end(): number {
    return this.t[this.t.length - 1];
  }
}

export type Knot3 = readonly [t: number, x: number, y: number, z: number];

/** C2 path through timed 3D points. */
export class Path3 {
  private readonly sx: Spline1;
  private readonly sy: Spline1;
  private readonly sz: Spline1;

  constructor(knots: ReadonlyArray<Knot3>, clampEnds = false) {
    this.sx = new Spline1(knots.map((k) => [k[0], k[1]] as const), clampEnds);
    this.sy = new Spline1(knots.map((k) => [k[0], k[2]] as const), clampEnds);
    this.sz = new Spline1(knots.map((k) => [k[0], k[3]] as const), clampEnds);
  }

  pos(t: number, out: THREE.Vector3): THREE.Vector3 {
    return out.set(this.sx.at(t), this.sy.at(t), this.sz.at(t));
  }

  vel(t: number, out: THREE.Vector3): THREE.Vector3 {
    return out.set(this.sx.slope(t), this.sy.slope(t), this.sz.slope(t));
  }

  acc(t: number, out: THREE.Vector3): THREE.Vector3 {
    return out.set(this.sx.accel(t), this.sy.accel(t), this.sz.accel(t));
  }

  get start(): number {
    return this.sx.start;
  }

  get end(): number {
    return this.sx.end;
  }

  /**
   * Bake any position function into a C2 path by sampling it every `step` seconds. This is how
   * composite motion (a base course plus a weave, a camera offset riding a ship) stays smooth.
   */
  static sample(fn: (t: number, out: THREE.Vector3) => THREE.Vector3, t0: number, t1: number, step = 0.25): Path3 {
    const knots: Knot3[] = [];
    const v = new THREE.Vector3();
    const n = Math.max(2, Math.round((t1 - t0) / step));
    for (let i = 0; i <= n; i++) {
      const t = t0 + ((t1 - t0) * i) / n;
      fn(t, v);
      knots.push([t, v.x, v.y, v.z]);
    }
    return new Path3(knots);
  }
}

// ---------------------------------------------------------------------------------------------
// Band-limited noise: sums of incommensurate sines. Smooth at every scale, so "handheld" drift
// and explosion shake never produce the frame-to-frame jitter that white noise does.
// ---------------------------------------------------------------------------------------------

const TAU = Math.PI * 2;

/** Smooth pseudo-random signal in about [-1, 1], dominant frequency ~`hz`. */
export function drift(t: number, hz: number, seed: number): number {
  const p = seed * 12.9898;
  return (
    0.5 * Math.sin(TAU * hz * t + p) +
    0.3 * Math.sin(TAU * hz * 1.618 * t + p * 1.7 + 1.3) +
    0.2 * Math.sin(TAU * hz * 2.414 * t + p * 2.3 + 4.1)
  );
}

/** Decaying shake envelope: starts at 1 at t0, smooth onset over a few ms, exponential tail. */
export function shakeEnvelope(t: number, t0: number, decay: number): number {
  const dt = t - t0;
  if (dt <= 0) return 0;
  return (1 - Math.exp(-dt * 90)) * Math.exp(-dt / decay);
}

const _f = new THREE.Vector3();
const _a = new THREE.Vector3();
const _up = new THREE.Vector3();
const _right = new THREE.Vector3();
const _m = new THREE.Matrix4();

/**
 * Orientation of a craft flying along `path` at time `t`: nose along velocity, banked into turns.
 * The bank is the "apparent gravity" of a coordinated turn (world up plus the lateral part of the
 * acceleration), so it is smooth wherever the path is C2.
 */
export function flightQuaternion(
  path: Path3,
  t: number,
  bankGain: number,
  extraRoll: number,
  out: THREE.Quaternion,
  refUp?: THREE.Vector3
): THREE.Quaternion {
  path.vel(t, _f);
  const speed = _f.length();
  if (speed < 1e-6) _f.set(0, 0, -1);
  else _f.multiplyScalar(1 / speed);
  path.acc(t, _a);
  // Lateral acceleration only.
  _a.addScaledVector(_f, -_a.dot(_f));
  _up.copy(refUp ?? THREE.Object3D.DEFAULT_UP).addScaledVector(_a, bankGain);
  _up.addScaledVector(_f, -_up.dot(_f));
  if (_up.lengthSq() < 1e-8) _up.set(0, 1, 0).addScaledVector(_f, -_f.y);
  _up.normalize();
  _right.crossVectors(_f, _up).normalize();
  // Model space: -Z is the nose, +X starboard, +Y up.
  _m.makeBasis(_right, _up, _f.clone().negate());
  out.setFromRotationMatrix(_m);
  if (extraRoll !== 0) {
    const q = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, -1), extraRoll);
    out.multiply(q);
  }
  return out;
}
