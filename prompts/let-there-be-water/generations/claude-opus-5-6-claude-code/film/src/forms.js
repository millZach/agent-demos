// Shapes the water can be told to fall into. Each is a signed distance with a velocity; nothing here is ever drawn.
import { HEAD } from './skull.js';
export const FORMS = /* wgsl */`
// k: how softly two shapes run into each other; below zero they are parts of one limb: nothing swells, only the motion is shared
fn merge(r: vec4f, s: vec4f, k0: f32) -> vec4f { let k = abs(k0); if (k < 1e-3) { return select(r, s, s.w < r.w); } let h = clamp(.5 + .5 * (r.w - s.w) / k, 0., 1.); return vec4f(mix(r.xyz, s.xyz, h), select(mix(r.w, s.w, h) - k * h * (1. - h), min(r.w, s.w), k0 < 0.)); }
fn sEll(p: vec3f, r: vec3f) -> f32 { let k0 = length(p / r); let k1 = length(p / (r * r)); return k0 * (k0 - 1.) / max(k1, 1e-5); }
fn sBox(p: vec3f, b: vec3f, r: f32) -> f32 { let q = abs(p) - b + r; return length(max(q, vec3f(0.))) + min(max(q.x, max(q.y, q.z)), 0.) - r; }
fn sCone(p: vec3f, a: vec3f, b: vec3f, ra: f32, rb: f32) -> f32 { let ba = b - a; let h = sat(dot(p - a, ba) / dot(ba, ba)); return length(p - a - ba * h) - mix(ra, rb, h); }
fn su(a: f32, b: f32, k: f32) -> f32 { let h = max(k - abs(a - b), 0.) / k; return min(a, b) - h * h * k * .25; }
fn ss(a: f32, b: f32, k: f32) -> f32 { let h = max(k - abs(a + b), 0.) / k; return max(a, -b) + h * h * k * .25; }
${HEAD}
// a breaking wave that travels towards +z. Its barrel is a leaning ellipse; water runs up the hollow face, over the top and out along
// the lip, so the form carries its own current. Only the face and the lip are held here: the sea itself forms the back.
// a: middle, sea level, crest, height; b: half length, where it breaks, curl, fall-off; q: bow, tear, middle of the tear, thickness; e: lip angle, seed, speed
fn sWave(P: Prim, x: vec3f) -> vec4f {
  let D = crestAt(x.x); let h = max(D.x, 1.); let c = D.y; if (D.x < 3. || D.w < 1.) { return vec4f(P.va.xyz, 60.); }
  let p = vec2f(x.z - D.z, x.y - P.a.y) / h; let E = hollow(x.x); let C = E[0]; let r = E[1]; let k = E[2]; let e = p - C; let q = vec2f(e.x * k.x + e.y * k.y, e.y * k.x - e.x * k.y) / r; let rho = length(q); var al = atan2(q.y, q.x); if (al < -2.) { al += 6.2831853; }
  let ph = mix(3.3, P.e.x, pow(c, .9)) + (.10 * sin(x.x * .13 + P.e.y) + .07 * sin(x.x * .31 + 2.)) * c; let rm = (r.x + r.y) * .5; let tau = mix(max(D.w, 5.5 * smoothstep(1.1, 3., D.w)), D.w, smoothstep(.15, .55, al - ph)) / (h * rm); let lip = max((rho - 1. - tau) * rm, (ph - al) * rho * rm);
  let yb = rise(p.x, c); let body = max(max((p.y - yb) * .78, p.x - C.x), (rho - 1.) * rm - D.w / h); let d = max(su(lip, body, .10), (1. - rho) * min(r.x, r.y)) * h;
  let w = P.e.z * exp(-2.2 * max(rho - 1., 0.)) * smoothstep(0., .25, c + .15); let f = vec2f(q.y * r.x, -q.x * r.y) * w; var g = vec2f(f.x * k.x - f.y * k.y, f.x * k.y + f.y * k.x) * h; let m = min(p.x - .34 * c, 0.); let nb = normalize(vec2f(2.216 * m * yb, 1.)); g -= nb * max(dot(g, nb), 0.) * smoothstep(-12. / h, -2. / h, p.y - yb) * (1. - smoothstep(.8, .45, abs(al - ph)) * smoothstep(.45, .7, c)); return vec4f(P.va.xyz + vec3f(0., g.y, g.x), d); }
// a whirl of seven arms round the upright axis, its middle drawn down into a funnel
// a: centre, reach; b: winding, turn, depth of the funnel; q: edge of the hole, half width and half thickness of an arm, radius of the closed sheet; e: current, turning, winding
const RA = array<f32, 7>(.08, .92, 1.85, 2.70, 3.66, 4.50, 5.42); const RL = array<f32, 7>(1., .80, .95, .72, .98, .84, .90);
fn sWhirl(P: Prim, x: vec3f) -> vec4f {
  let p = x - P.a.xyz; let r = max(length(p.xz), .5); let R = P.a.w; let r0 = P.q.x; let up = max(p.y - 24., -p.y - P.b.z - 24.); if (up > 8. || r > R + 14.) { return vec4f(0., 0., 0., max(up, r - R - 6.)); }
  let lr = log(max(r, r0) / r0); let th = atan2(p.x, -p.z); let a = th - P.b.y + P.b.x * lr; let pitch = sqrt(1. + P.b.x * P.b.x); let fe = exp(-max(r - r0, 0.) / 30.); let dy = P.b.z / 30. * fe;
  let y0 = -P.b.z * fe + 5. * sin(th * 2. + U.time * .5) * r / R + 1.6 * sin(lr * 7. + U.time * 2.2); let yy = (p.y - y0) / sqrt(1. + dy * dy); var d = 1e3;
  for (var i = 0; i < 7; i++) { var da = a - RA[i]; da -= 6.2831853 * round(da / 6.2831853); if (abs(da) > 1.4) { continue; } let len = R * mix(1., RL[i], .5); let f = r / len; let off = da * r / pitch; let knot = 1. + .16 * sin(lr * 12. + U.time * 2.8 + f32(i) * 2.4) + .08 * sin(lr * 27. + U.time * 4.1 + f32(i) * 5.1); let end = 1. - .8 * f * f * f * f; let k = clamp(r / 95., .24, 1.28) * end * knot; let h = P.q.z * (.62 + .40 * sin(3.1416 * min(f, 1.))) * end * knot; let w = P.q.y * k;
    let u = clamp(off / w, -1.2, 1.2); let e = vec2f(off / w, (yy - 5.5 * max(u + .15, 0.) * max(u + .15, 0.) * smoothstep(38., 100., r) * end) / h); let k0 = length(e); d = su(d, max(k0 * (k0 - 1.) / max(length(vec2f(e.x / w, e.y / h)), 1e-5), (f - 1.) * len * .6), 3.); }
  d = su(d, max(abs(yy) - P.q.z * .95 * (1. - smoothstep(.5, 1., r / P.q.w)) - .2, r - P.q.w), 4.); d = max(d, r0 - r);
  let S = P.e.x * (1. + 1.4 * exp(-r / 45.)); let vr = -S / pitch; let vt = r * (P.e.y - P.e.z * lr) + S * P.b.x / pitch; return vec4f((vec3f(p.x, 0., p.z) * vr + vec3f(-p.z, 0., p.x) * vt) / r + vec3f(0., vr * dy, 0.), d); }
fn primSdf(P: Prim, x: vec3f) -> vec4f {
  let p = x - P.a.xyz;
  switch u32(P.vb.w) {
    case 0u: { let ba = P.b.xyz - P.a.xyz; let h = sat(dot(p, ba) / max(dot(ba, ba), 1e-4)); return vec4f(mix(P.va.xyz, P.vb.xyz, h), length(p - ba * h) - mix(P.a.w, P.b.w, h)); }
    case 1u: { return vec4f(P.va.xyz + cross(P.vb.xyz, p), sEll(qinv(P.q, p), P.b.xyz)); }
    case 2u: { return vec4f(P.va.xyz + cross(P.vb.xyz, p), sBox(qinv(P.q, p), P.b.xyz, P.a.w)); }
    case 3u: { return vec4f(P.va.xyz + cross(P.vb.xyz, p), sHead(qinv(P.q, p) / P.a.w) * P.a.w); }
    case 4u: { let q = qinv(P.q, p); let k = P.a.w; let g = dot(sin(q * k), cos(q.yzx * k)); return vec4f(P.va.xyz + cross(P.vb.xyz, p), max((abs(g) - P.b.w) / (k * 1.45), length(q) - P.b.x)); }
    case 5u: { return sWave(P, x); }
    case 6u: { return sWhirl(P, x); }
    default: { return vec4f(0., 0., 0., 1e3); }
  }
}
`;

import { Vector3 as V3, Quaternion as Q, Matrix4 } from 'three/webgpu';
/** A list of primitives that remembers last frame, so every shape also knows how fast it is moving. */
export class PrimList {
  constructor() { this.f = new Float32Array(256 * 24); this.old = new Float32Array(256 * 24); this.n = 0; this.was = -1; }
  start(dt) { [this.f, this.old] = [this.old, this.f]; this.was = this.n; this.n = 0; this.dt = dt; }
  put(kind, a, ra, b, rb, q, k) {
    const i = this.n++ * 24, f = this.f, o = this.old; if (this.n > 255) throw new Error('too many primitives'); f[i] = a.x; f[i + 1] = a.y; f[i + 2] = a.z; f[i + 3] = ra; f[i + 4] = b.x; f[i + 5] = b.y; f[i + 6] = b.z; f[i + 7] = rb; f[i + 8] = q?.x ?? 0; f[i + 9] = q?.y ?? 0; f[i + 10] = q?.z ?? 0; f[i + 11] = q?.w ?? 1; f[i + 15] = k; f[i + 19] = kind; f.fill(0, i + 12, i + 15); f.fill(0, i + 16, i + 19); f.fill(0, i + 20, i + 24);
    if (this.dt > 0 && this.was >= this.n && o[i + 19] === kind) { const c = v => Math.max(-90, Math.min(90, v / this.dt)); for (let j = 0; j < 3; j++) f[i + 12 + j] = c(f[i + j] - o[i + j]);
      if (kind === 0) for (let j = 0; j < 3; j++) f[i + 16 + j] = c(f[i + 4 + j] - o[i + 4 + j]); else if (kind < 5) { const [ax, ay, az, aw] = f.subarray(i + 8, i + 12); let [bx, by, bz, bw] = o.subarray(i + 8, i + 12); if (ax * bx + ay * by + az * bz + aw * bw < 0) { bx = -bx; by = -by; bz = -bz; bw = -bw; } const w = v => Math.max(-3, Math.min(3, 2 * v / this.dt)); f[i + 16] = w(-aw * bx + ax * bw - ay * bz + az * by); f[i + 17] = w(-aw * by + ax * bz + ay * bw - az * bx); f[i + 18] = w(-aw * bz - ax * by + ay * bx + az * bw); } }
  }
  cone(a, ra, b, rb, k = 0) { this.put(0, a, ra, b, rb, null, k); }
  /** A ray of loose drops streaming from a to b; it holds no water together. */
  ray(a, ra, b, rb) { this.put(0, a, ra, b, rb, null, 0); this.f[(this.n - 1) * 24 + 23] = 1; }
  /** A river from a to b bent towards c: radius ra to rb, twisting as it runs at `speed`. join: how much of what arrives becomes part of the body. */
  river(a, ra, b, rb, c, { speed = 40, twist = 3, join = .3 } = {}) { this.put(0, a, ra, b, rb, { x: c.x, y: c.y, z: c.z, w: twist }, 0); this.f.set([speed, join, 0, 2], (this.n - 1) * 24 + 20); }
  ell(c, r, q, k = 0) { this.put(1, c, 0, r, 0, q, k); }
  box(c, h, q, round, k = 0) { this.put(2, c, round, h, 0, q, k); }
  /** R: radius of the ball it is cut from, f: waves per cell, th: half thickness (0..1.5) */
  gyroid(c, R, q, f = .11, th = .55, k = 0) { this.put(4, c, f, { x: R, y: R, z: R }, th, q, k); }
  /** A breaking wave: at (middle, sea level, crest), H high, curl 0..1.6, lip: where its edge ends in radians (3.3 up, 0 ahead, -.6 down), run: speed of its current, shell: thickness of the simulated face, tear: width of a gap torn in it */
  wave({ at, H, wide = 200, peak = 256, curl = 0, fall = 240, bow = 18, lip = -.5, seed = 0, run = 1.3, shell = 13, tear = 0, tearX = 256 }) { this.put(5, at, H, { x: wide, y: peak, z: curl }, fall, { x: bow, y: tear, z: tearX, w: shell }, 0); this.f.set([lip, seed, run, 0], (this.n - 1) * 24 + 20); }
  /** Seven arms wound round a funnel. turnV, windV: how fast turn and wind are changing. */
  whirl({ at, R = 204, wind = 1.7, turn = 0, dip = 46, r0 = 24, w = 21, h = 5, sheet = 74, flow = 26, turnV = 0, windV = 0 }) { this.put(6, at, R, { x: wind, y: turn, z: dip }, 0, { x: r0, y: w, z: h, w: sheet }, 0); const i = (this.n - 1) * 24; this.f.fill(0, i + 12, i + 15); this.f.set([flow, turnV, windV, 0], i + 20); }
  head(c, scale, q, k = 0) { this.put(3, c, scale, c, 0, q, k); }
  data() { return this.f.subarray(0, this.n * 24); }
}
