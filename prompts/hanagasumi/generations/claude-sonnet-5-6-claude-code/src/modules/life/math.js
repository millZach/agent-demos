// Small allocation-free helpers. Matrices are 3x4 row-major: [r00 r01 r02 tx, r10 r11 r12 ty, r20 r21 r22 tz].

export const TAU = Math.PI * 2;
export const clamp = (x, a = 0, b = 1) => (x < a ? a : x > b ? b : x);
export const mix = (a, b, t) => a + (b - a) * t;
export const smooth = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
export const ease = (t) => t * t * (3 - 2 * t);
export const frac = (x) => x - Math.floor(x);
/** 0..1 bump that rises over [a,b] and falls over [c,d]. */
export const pulse = (x, a, b, c, d) => smooth(a, b, x) * (1 - smooth(c, d, x));
export const hash = (n) => { const s = Math.imul(n | 0, 0x2c1b3c6d) ^ 0x5bd1e995; const t = Math.imul(s ^ (s >>> 15), 0x297a2d39); return ((t ^ (t >>> 15)) >>> 0) / 4294967296; };
/** Smooth 1D noise in -1..1. */
export function noise1(x, seed = 0) {
  const i = Math.floor(x), f = x - i;
  const a = hash(i * 7919 + seed), b = hash((i + 1) * 7919 + seed);
  return (a + (b - a) * ease(f)) * 2 - 1;
}

export const mat = () => new Float64Array(12);

export function mul(a, b, out) {
  const a0 = a[0], a1 = a[1], a2 = a[2], a3 = a[3], a4 = a[4], a5 = a[5], a6 = a[6], a7 = a[7], a8 = a[8], a9 = a[9], a10 = a[10], a11 = a[11];
  const b0 = b[0], b1 = b[1], b2 = b[2], b3 = b[3], b4 = b[4], b5 = b[5], b6 = b[6], b7 = b[7], b8 = b[8], b9 = b[9], b10 = b[10], b11 = b[11];
  out[0] = a0 * b0 + a1 * b4 + a2 * b8; out[1] = a0 * b1 + a1 * b5 + a2 * b9; out[2] = a0 * b2 + a1 * b6 + a2 * b10; out[3] = a0 * b3 + a1 * b7 + a2 * b11 + a3;
  out[4] = a4 * b0 + a5 * b4 + a6 * b8; out[5] = a4 * b1 + a5 * b5 + a6 * b9; out[6] = a4 * b2 + a5 * b6 + a6 * b10; out[7] = a4 * b3 + a5 * b7 + a6 * b11 + a7;
  out[8] = a8 * b0 + a9 * b4 + a10 * b8; out[9] = a8 * b1 + a9 * b5 + a10 * b9; out[10] = a8 * b2 + a9 * b6 + a10 * b10; out[11] = a8 * b3 + a9 * b7 + a10 * b11 + a11;
  return out;
}

/** translate * Ry(yaw) * Rx(pitch) * Rz(roll) * scale(s). Positive pitch leans +Y toward +Z. */
export function trs(out, tx, ty, tz, yaw = 0, pitch = 0, roll = 0, sx = 1, sy = sx, sz = sx) {
  const cy = Math.cos(yaw), sny = Math.sin(yaw), cp = Math.cos(pitch), sp = Math.sin(pitch), cr = Math.cos(roll), sr = Math.sin(roll);
  out[0] = (cy * cr + sny * sp * sr) * sx; out[1] = (-cy * sr + sny * sp * cr) * sy; out[2] = sny * cp * sz; out[3] = tx;
  out[4] = cp * sr * sx; out[5] = cp * cr * sy; out[6] = -sp * sz; out[7] = ty;
  out[8] = (-sny * cr + cy * sp * sr) * sx; out[9] = (sny * sr + cy * sp * cr) * sy; out[10] = cy * cp * sz; out[11] = tz;
  return out;
}

/** Matrix from basis columns X,Y,Z and origin. */
export function basis(out, X, Y, Z, O) {
  out[0] = X[0]; out[1] = Y[0]; out[2] = Z[0]; out[3] = O[0];
  out[4] = X[1]; out[5] = Y[1]; out[6] = Z[1]; out[7] = O[1];
  out[8] = X[2]; out[9] = Y[2]; out[10] = Z[2]; out[11] = O[2];
  return out;
}

/** Transform a point. out may be any array of length >= 3. */
export function apply(m, x, y, z, out = [0, 0, 0]) {
  out[0] = m[0] * x + m[1] * y + m[2] * z + m[3];
  out[1] = m[4] * x + m[5] * y + m[6] * z + m[7];
  out[2] = m[8] * x + m[9] * y + m[10] * z + m[11];
  return out;
}
export function applyDir(m, x, y, z, out = [0, 0, 0]) {
  out[0] = m[0] * x + m[1] * y + m[2] * z;
  out[1] = m[4] * x + m[5] * y + m[6] * z;
  out[2] = m[8] * x + m[9] * y + m[10] * z;
  return out;
}

export const set3 = (v, x, y, z) => { v[0] = x; v[1] = y; v[2] = z; return v; };
export function normalize(v) {
  const l = Math.hypot(v[0], v[1], v[2]) || 1;
  v[0] /= l; v[1] /= l; v[2] /= l;
  return v;
}
export function cross(a, b, out) {
  const x = a[1] * b[2] - a[2] * b[1], y = a[2] * b[0] - a[0] * b[2], z = a[0] * b[1] - a[1] * b[0];
  out[0] = x; out[1] = y; out[2] = z;
  return out;
}
