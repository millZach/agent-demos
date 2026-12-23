// The water. A sparse FLIP/APIC liquid solver: particles carry the water, a staggered grid that exists only
// where there is water makes it incompressible, and every shape in the film is a force field, never a mesh.
export const VB = [64, 40, 64], DOM = VB.map(v => v * 8), NVB = VB[0] * VB[1] * VB[2];
export const FREE = 0, BODY = 1, SHAPE = 2, FLOW = 3;

export const COMMON = maxB => /* wgsl */`
const VB = vec3i(${VB}); const DOM = vec3f(${DOM.map(v => v + '.').join(',')}); const MAXB = ${maxB}u;
fn bidx(b: vec3i) -> i32 { if (any(b < vec3i(0)) || any(b >= VB)) { return -1; } return b.x + VB.x * (b.y + VB.y * b.z); }
fn bpos(i: u32) -> vec3i { let k = i32(i); return vec3i(k % VB.x, (k / VB.x) % VB.y, k / (VB.x * VB.y)); }
fn loc(c: vec3i) -> u32 { return u32(c.x & 7) | (u32(c.y & 7) << 3u) | (u32(c.z & 7) << 6u); }
fn lpos(l: u32) -> vec3i { return vec3i(i32(l & 7u), i32((l >> 3u) & 7u), i32(l >> 6u)); }
fn h3(p: vec3u) -> vec3f { var v = p * 1664525u + 1013904223u; v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y; v ^= v >> vec3u(16u); v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y; return vec3f(v >> vec3u(8u)) / 16777216.; }
fn qrot(q: vec4f, v: vec3f) -> vec3f { return v + 2. * cross(q.xyz, cross(q.xyz, v) + q.w * v); }
fn qinv(q: vec4f, v: vec3f) -> vec3f { return qrot(vec4f(-q.xyz, q.w), v); }
fn sat(x: f32) -> f32 { return clamp(x, 0., 1.); }
// the great wave at a place along its crest: height, curl, where the crest is (worked out once a frame, see crests())
fn crestAt(x: f32) -> vec4f { let u = clamp(x / 8., 0., 63.99); let i = u32(u); var r = mix(U.crests[i], U.crests[i + 1u], fract(u)); let d = max(abs(x - 256.) - 256., 0.); if (d > 0.) { r = vec4f(r.x * exp(-d * d / 540000.), 0., r.z - d * .12 - d * d * .00024, 0.); } let q = abs(x - U.swellC.z); if (q < U.swellC.y + 26. && U.swellC.y > 0.) { r.x *= mix(1., smoothstep(U.swellC.y - 40., U.swellC.y + 12., q + 8. * sin(x * .21 + 1.) + 5. * sin(x * .47 + U.swellC.y * .06)), min(U.swellC.y / 16., 1.)); } return r; }
// its hollow there: centre, radii, lean of an ellipse, in units of the height, and the angle at which the lip ends (see barrels())
fn hollow(x: f32) -> array<vec2f, 4> { let u = clamp(x / 8., 0., 63.99); let i = u32(u) * 2u; let a = mix(U.barrel[i], U.barrel[i + 2u], fract(u)); let b = mix(U.barrel[i + 1u], U.barrel[i + 3u], fract(u)); return array<vec2f, 4>(a.xy, a.zw, b.xy, b.zw); }
// the long slope behind the crest
fn rise(s: f32, c: f32) -> f32 { let m = min(s - .34 * c, 0.) / .95; return exp(-m * m); }
// where water pours over the rim of the canyon: h along it, sd which side
fn fallsAt(h: f32, sd: f32) -> f32 { let K = max(U.falls.z, 1.); let u = (h / (U.gapB.z * 1.96) + .5) * K; let k = clamp(floor(u), 0., K - 1.); let e = h3(vec3u(u32(k), u32(sd + 2.), 41u)); return 1. - smoothstep(.72, 1.10, abs(u - k - .5 - (e.x - .5) * .5) / (.21 + .18 * e.y)); }
// mountains and basins of the planet, by direction
fn bump(d: vec3f) -> f32 { var s = 0.; var a = .5; var p = d * 2.7; for (var i = 0; i < 4; i++) { s += a * (sin(p.x + 1.7 * sin(p.y)) * cos(p.z + 1.3 * sin(p.x))); p = p.yzx * 2.03 + vec3f(1.7, 9.2, 3.1); a *= .5; } return s; }
// divergence-free swirl: three octaves of sheared sines
fn swirl(p: vec3f, t: f32) -> vec3f {
  let a = p * 1. + vec3f(.31 * t, -.22 * t, .17 * t); let b = p.zxy * 2.13 + vec3f(-.41 * t, .29 * t, .37 * t); let c = p.yzx * 4.31 + vec3f(.5 * t, .61 * t, -.43 * t);
  return vec3f(sin(a.z) + cos(a.y), sin(a.x) + cos(a.z), sin(a.y) + cos(a.x)) + .5 * vec3f(sin(b.x) + cos(b.z), sin(b.y) + cos(b.x), sin(b.z) + cos(b.y)).yzx + .28 * vec3f(sin(c.y) + cos(c.x), sin(c.z) + cos(c.y), sin(c.x) + cos(c.z)).zxy;
}
`;
// neighbour lookups; needs `nbr` bound
export const NBR = /* wgsl */`
fn nbs(q: u32, l: vec3i) -> u32 { let o = vec3i(l.x >> 3u, l.y >> 3u, l.z >> 3u); let i = loc(l); if (all(o == vec3i(0))) { return q * 512u + i; } return nbr[q * 27u + u32((o.x + 1) + 3 * (o.y + 1) + 9 * (o.z + 1))] * 512u + i; }
fn cellAt(q: u32, b0: vec3i, c: vec3i) -> u32 { return nbs(q, c - b0 * 8); }
`;
const SOLID = /* wgsl */`
fn solid(x: vec3f) -> f32 { var d = x.y - U.floorY; if (U.ball.w > 0.) { let r = x - U.ball.xyz; let l = max(length(r), .01); d = min(d, l - U.ball.w - U.ballBump * bump(r / l)); } if (U.seaIn > 0. && x.y < U.seaY + 30. + U.swell.y * 1.2) { d = min(d, seaBody(x) + 1.2); } return d; }
`;
export const PRIM = /* wgsl */`
struct Prim { a: vec4f, b: vec4f, q: vec4f, va: vec4f, vb: vec4f, e: vec4f }
struct Zone { p: vec4f, d: vec4f, e: vec4f, k: vec4f }
struct Rule { k: vec4f, p: vec4f, q: vec4f }
`;
/** Height, curl, crest z and thickness of the simulated skin along the great wave. A: middle, height, half length, curl; B: where it breaks, how fast the
    curl dies out sideways, bow, crest z; as long as it is not curled over, its peak is rounder and its edge wavers; C: thickness, width and middle of the tear (cut out in crestAt()), height of the shoulders (0..1) */
export function crests(A, B, C) { const o = new Float32Array(65 * 4), cl = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), sm = (x, a, b) => { const u = cl((x - a) / (b - a)); return u * u * (3 - 2 * u); }, wild = 1 - sm(A[3], .5, .76), R = 45 + 75 * wild; for (let i = 0; i < 65; i++) { const x = i * 8, au = Math.min(Math.abs(x - A[0]) / A[2], 1), end = 1 - sm(au, .66, .98); let h = A[1] * (C[3] + (1 - C[3]) * Math.pow(Math.max(1 - Math.pow(au, 2.2), 0), 1.1)) * (1 + .030 * Math.sin(x * .043 + 1) + .012 * Math.sin(x * .11) + wild * (.022 * Math.sin(x * .067 + 4) + .012 * Math.sin(x * .152 + 2))), c = cl(A[3] - (Math.hypot(x - B[0], R) - R) / B[1]); c += wild * Math.min(c / .15, 1) * (.036 * Math.sin(x * .055 + .5) + .018 * Math.sin(x * .118 + 3)); o.set([h, c * end, B[3] + (7 * Math.sin(x * .019 + .6) + 2.5 * Math.sin(x * .061)) * h * .01 - B[2] * Math.pow(Math.abs(x - A[0]) / A[2], 2), C[0] * end], i * 4); } return o; }
/** The hollow under the lip for each of those places, from their curl: centre, radii, cosine and sine of its lean, angle of the lip's end. */
export function barrels(T) { const o = new Float32Array(65 * 8); for (let i = 0; i < 65; i++) { const c = T[i * 4 + 1], u = 1 - Math.pow(Math.max(1 - c, 0), 4.5), th = .42 * c + .12 * u, m = (a, b) => a + (b - a) * u; o.set([m(1.05, .50), m(1, .475), m(1.05, .60), m(.99, .425), Math.cos(th), Math.sin(th), 3.3 - 3.75 * Math.pow(Math.max(c, 0), .9), 0], i * 8); } return o; }
import { SEA } from './sea.js'; import { SHARES } from './homes.js';
const S = 32768, DEAD = 15, O2 = 1025, O3 = O2 + 64 * 257, KR = O3 + 2048 * 65;
// where a particle's share of a form is right now
export const HOME = /* wgsl */`
fn homeP(list: u32, i0: u32, seed: u32) -> Prim { return prims[i0 + (u32(homes[list * ${SHARES}u + seed].w) & 511u)]; }
fn homeV(list: u32, i0: u32, seed: u32, h: vec3f) -> vec3f { let H = homes[list * ${SHARES}u + seed]; let P = prims[i0 + (u32(H.w) & 511u)]; if (P.vb.w < .5 || P.vb.w > 6.5) { return mix(P.va.xyz, P.vb.xyz, sat(H.x)); } return P.va.xyz + cross(P.vb.xyz, h - P.a.xyz); }
fn homeAt(list: u32, i0: u32, seed: u32) -> vec3f { let H = homes[list * ${SHARES}u + seed]; let w = u32(H.w); let P = prims[i0 + (w & 511u)]; let k = u32(P.vb.w);
  if (k == 0u) { let ax = P.b.xyz - P.a.xyz; let l = max(length(ax), 1e-3); let u = ax / l; var r = vec3f(0.); r[w >> 9u] = 1.; let e1 = normalize(cross(u, r) + vec3f(1e-6, 0., 0.)); let e2 = cross(u, e1); return P.a.xyz + ax * H.x + (e1 * H.y + e2 * H.z) * mix(P.a.w, P.b.w, sat(H.x)); }
  return P.a.xyz + qrot(P.q, H.xyz * select(P.b.xyz, vec3f(P.a.w), k == 3u)); }
`;

export class Sim {
  constructor(gpu, { maxN = 1 << 20, maxB = 6144, forms }) {
    this.gpu = gpu; this.maxN = maxN; this.maxB = maxB; this.n = 0; this.iters = 7; this.sortEvery = 8; this.tick = 0; const g = gpu, C = COMMON(maxB) + PRIM, cells = maxB * 512, IND = GPUBufferUsage.INDIRECT;
    for (const s of ['pos', 'pos2', 'vel', 'vel2']) g.buffer(s, maxN * 16, 'array<vec4f>');
    for (const s of ['aff', 'aff2']) g.buffer(s, maxN * 20, 'array<u32>');
    g.buffer('mark', NVB * 4, 'array<atomic<u32>>'); g.buffer('map', NVB * 4, 'array<u32>'); g.buffer('map0', NVB * 4, 'array<u32>'); g.buffer('list', maxB * 4, 'array<u32>'); g.buffer('nbr', maxB * 27 * 4, 'array<u32>');
    g.buffer('ctr', 64, 'array<atomic<u32>>'); g.buffer('args', 128, 'array<u32>', IND);
    g.buffer('acc', cells * 24, 'array<i32>'); g.buffer('gvel', cells * 12, 'array<f32>'); g.buffer('gold', cells * 12, 'array<f32>'); g.buffer('prs', cells * 4, 'array<f32>'); g.buffer('prs0', cells * 4, 'array<f32>'); g.buffer('rhs', cells * 4, 'array<f32>'); g.buffer('msk', cells * 4, 'array<u32>'); g.buffer('cell', cells * 4, 'array<u32>');
    g.buffer('tgt', cells * 32, 'array<vec4f>');
    g.buffer('prims', 512 * 96, 'array<Prim>'); g.buffer('zones', 16 * 64, 'array<Zone>'); g.buffer('rules', 16 * 48, 'array<Rule>');
    g.buffer('cnt', cells * 4, 'array<atomic<u32>>'); g.buffer('off', cells * 4, 'array<u32>'); g.buffer('tot', maxB * 4, 'array<u32>'); g.buffer('blk', 1024, 'array<u32>'); g.buffer('stat', 64, 'array<atomic<u32>>'); g.buffer('homes', SHARES * 32, 'array<vec4f>'); g.buffer('krh', KR * 4, 'array<atomic<u32>>');
    const K = this.k = {};

    const MARK = /* wgsl */`
fn markAt(x: vec3f) { let b = vec3i(floor(x / 8.)); let mi = bidx(b); if (mi < 0) { return; }
  let c = atomicLoad(&mark[mi]); if ((c & 0xffffu) < U.thin + 4u) { atomicAdd(&mark[mi], 1u); return; }
  let f = x - vec3f(b) * 8.; let s = vec3i(f >= vec3f(6.5)) - vec3i(f < vec3f(1.5)); if (all(s == vec3i(0))) { return; }
  for (var k = 1; k < 8; k++) { let m = vec3i(k & 1, (k >> 1u) & 1, k >> 2u); if (any((m == vec3i(1)) & (s == vec3i(0)))) { continue; } let ni = bidx(b + m * s); if (ni < 0) { continue; } if ((atomicLoad(&mark[ni]) & 0x10000u) == 0u) { atomicOr(&mark[ni], 0x10000u); } } }
`;
    K.mark = g.kernel('mark', ['pos', 'mark:rw'], C + MARK + `@compute @workgroup_size(64) fn main(@builtin(global_invocation_id) g: vec3u) { if (g.x < U.n) { markAt(pos[g.x].xyz); } }`);
    // new water, from nothing
    K.emit = g.kernel('emit', ['pos:rw', 'vel:rw', 'aff:rw', 'mark:rw'], C + MARK + /* wgsl */`
@compute @workgroup_size(64) fn main(@builtin(global_invocation_id) g: vec3u) { if (g.x >= U.emitN) { return; } let i = U.n - U.emitN + g.x; let r = h3(vec3u(i, U.frame, 77u)); let r2 = h3(vec3u(i, U.frame, 191u));
  let ct = r.x * 2. - 1.; let st = sqrt(max(0., 1. - ct * ct)); let ph = r.y * 6.28318; let dir = vec3f(st * cos(ph), ct, st * sin(ph)); let x = U.emitA.xyz + dir * U.emitA.w * pow(r.z, .3333);
  pos[i] = vec4f(x, U.emitC.y); vel[i] = vec4f(U.emitB.xyz + dir * U.emitB.w * .15, f32(u32(U.emitC.x) + (u32(r2.x * 65535.) << 4u))); for (var k = 0u; k < 5u; k++) { aff[i * 5u + k] = 0u; } markAt(x); }`);
    // which bricks exist this frame
    K.alloc = g.kernel('alloc', ['mark:rw', 'map:rw', 'list:rw', 'ctr:rw'], C + /* wgsl */`
fn near2(c: vec3f, a: vec4f, b: vec3f) -> bool { let e = b - a.xyz; return distance(c, a.xyz + e * sat(dot(c - a.xyz, e) / max(dot(e, e), 1.))) < a.w; }
fn held(i: u32) -> bool { if (U.handR.w <= 0. && U.handL.w <= 0.) { return false; } let c = vec3f(bpos(i)) * 8. + 4.; return (U.handR.w > 0. && (distance(c, U.graspR.xyz) < U.graspR.w + 4. || near2(c, U.elbowR, U.graspR.xyz))) || (U.handL.w > 0. && (distance(c, U.graspL.xyz) < U.graspL.w + 4. || near2(c, U.elbowL, U.graspL.xyz))); }
fn wept(i: u32) -> bool { return U.weep > 0. && near2(vec3f(bpos(i)) * 8. + 4., vec4f(U.tear.xyz, U.tear.w + 9.), U.tail.xyz); }
@compute @workgroup_size(64) fn main(@builtin(global_invocation_id) g: vec3u) { let i = g.x; if (i >= ${NVB}u) { return; } let m = atomicLoad(&mark[i]); atomicStore(&mark[i], 0u); var k = 0u; if (m >= U.thin || (m > 2u && held(i)) || wept(i)) { k = atomicAdd(&ctr[0], 1u) + 1u; if (k >= MAXB) { k = 0u; } else { list[k] = i; } } map[i] = k; }`);
    K.args = g.kernel('args', ['ctr:rw', 'args:rw', 'stat:rw'], C + /* wgsl */`
@compute @workgroup_size(1) fn main() { let n = min(atomicLoad(&ctr[0]), MAXB - 1u); atomicStore(&stat[0], atomicLoad(&ctr[0])); atomicStore(&ctr[0], 0u); for (var i = 1u; i < 9u; i++) { atomicStore(&stat[i], 0u); } args[0] = n * 2u; args[1] = 1u; args[2] = 1u; args[3] = 0u; args[4] = n; args[5] = 1u; args[6] = 1u; args[7] = n; args[8] = n + 1u; args[9] = 1u; args[10] = 1u; args[12] = (n + 1u) * 2u; args[13] = 1u; args[14] = 1u; args[16] = n; args[17] = 8u; args[18] = 1u; }`);
    K.nbrs = g.kernel('nbrs', ['list', 'map', 'nbr:rw'], C + /* wgsl */`
@compute @workgroup_size(27) fn main(@builtin(workgroup_id) w: vec3u, @builtin(local_invocation_index) k: u32) { let q = w.x + 1u; let b = bpos(list[q]); let d = vec3i(i32(k % 3u), i32((k / 3u) % 3u), i32(k / 9u)) - 1; let i = bidx(b + d); var r = 0u; if (i >= 0) { r = map[i]; } nbr[q * 27u + k] = r; }`);
    // empty the grid, and carry last frame's pressure over as the first guess
    K.clear = g.kernel('clear', ['list', 'map0', 'acc:rw', 'prs:rw', 'prs0'], C + /* wgsl */`
@compute @workgroup_size(256) fn main(@builtin(global_invocation_id) g: vec3u) { let i = g.x + 512u; let q = i / 512u; let l = i % 512u; for (var a = 0u; a < 3u; a++) { let k = ((q * 3u + a) * 512u + l) * 2u; acc[k] = 0; acc[k + 1u] = 0; } prs[i] = prs0[map0[list[q]] * 512u + l] * .96; }`);
    // what the god's body and the sculptures ask of each cell: velocity and signed distance
    const forCells = (first, count, base, slot) => /* wgsl */`
fn quiver(x: vec3f, phi: f32) -> f32 { let g = U.flowDir.xyz; let y = x * U.skin.y; let s = y - g * dot(y, g) * (1. - U.skin.w) - g * U.skin.z * U.skin.y * U.time; return (sin(s.x + 1.7 * sin(s.y * .63 + s.z)) + sin(s.z * 1.13 + 1.4 * sin(s.x * .71 - s.y * .8) + 2.) + .6 * sin(s.y * 1.9 + 1.2 * sin(s.x * 1.7 + s.z * 1.3))) * .38; }
var<workgroup> inn: atomic<u32>; var<workgroup> pick: array<atomic<u32>, 8>; var<workgroup> dmin: atomic<i32>;
@compute @workgroup_size(8, 8, 8) fn main(@builtin(workgroup_id) w: vec3u, @builtin(local_invocation_id) l: vec3u, @builtin(local_invocation_index) li: u32) {
  let q = w.x + 1u; let b = vec3f(bpos(list[q])) * 8.; let n = ${count}; let c = b + 4.; if (li == 0u) { atomicStore(&dmin, 2147483647); }
  workgroupBarrier(); if (li < n && prims[${first} + li].e.w < .5) { atomicMin(&dmin, i32(clamp(primSdf(prims[${first} + li], c).w, -4e3, 4e3) * 256.)); }
  workgroupBarrier(); let near = f32(atomicLoad(&dmin)) / 256.; if (li < n && near < 44.) { let P = prims[${first} + li]; if (P.e.w < .5 && primSdf(P, c).w < near + 14.5 + 2. * P.va.w) { atomicOr(&pick[li >> 5u], 1u << (li & 31u)); } }
  workgroupBarrier(); let x = b + vec3f(l) + .5; var r = vec4f(0., 0., 0., select(1e3, min(near, 1e3), near >= 44.)); var rad = 0.;
  if (near < 44.) { for (var k = 0u; k < 8u; k++) { var m = atomicLoad(&pick[k]); while (m != 0u) { let i = firstTrailingBit(m); m &= m - 1u; let P = prims[${first} + k * 32u + i]; let s = primSdf(P, x); if (s.w < r.w) { rad = select(min(P.b.x, min(P.b.y, P.b.z)), max(P.a.w, P.b.w), P.vb.w < .5); if (P.vb.w > 2.5) { rad = select(0., 4.2, P.vb.w < 3.5 || P.vb.w > 6.5); } } r = merge(r, s, P.va.w); } } }
  if (U.skin.x > 0. && abs(r.w) < 9.) { r.w += quiver(x, r.w) * U.skin.x * smoothstep(3., 10., rad); }
  tgt[q * 512u + li + ${base}] = r; if (r.w < -${slot === 1 ? 'U.bodyK.z' : 'U.shapeK.z'}) { atomicAdd(&inn, 1u); } workgroupBarrier(); if (li == 0u) { atomicAdd(&stat[${slot}], atomicLoad(&inn)); } }`;
    K.formA = g.kernel('formA', ['list', 'prims', 'tgt:rw', 'stat:rw'], C + forms + forCells('0u', 'U.nA', '0u', 1));
    K.formB = g.kernel('formB', ['list', 'prims', 'tgt:rw', 'stat:rw'], C + forms + forCells('U.nA', 'U.nB', 'MAXB * 512u', 2));

    // forces on every particle, then its mass and momentum onto the grid
    const sampleTgt = (b, base) => /* wgsl */`
fn at_${b}(q: u32, b0: vec3i, x: vec3f, grad: ptr<function, vec3f>) -> vec4f { let g = x - .5; let i0 = floor(g); let f = g - i0; let c0 = vec3i(i0) - b0 * 8; var s = vec4f(0.); var d = vec3f(0.); var tw = 0.;
  for (var k = 0; k < 8; k++) { let o = vec3i(k & 1, (k >> 1u) & 1, k >> 2u); let id = nbs(q, c0 + o); if (id < 512u) { continue; } let oo = vec3f(o); let w = mix(1. - f, f, oo); let t = tgt[id + ${base}]; let ww = w.x * w.y * w.z; s += t * ww; tw += ww; let sg = oo * 2. - 1.; d += t.w * vec3f(sg.x * w.y * w.z, w.x * sg.y * w.z, w.x * w.y * sg.z); }
  *grad = d; return s / max(tw, 1e-4); }`;
    K.p2g = g.kernel('p2g', ['pos:rw', 'vel:rw', 'aff', 'map', 'nbr', 'acc:rw@array<atomic<i32>>', 'tgt', 'prims', 'zones', 'rules', 'homes'], C + forms + NBR + HOME + sampleTgt('tgtA', '0u') + sampleTgt('tgtB', 'MAXB * 512u') + /* wgsl */`
// fly home: straight in, bent round the upright axis, with a little weather on the way
fn travel(v: vec3f, x: vec3f, h: vec3f, K: vec4f) -> vec3f { let d = h - x; let l = length(d); let u = d / max(l, .1); let s = min(l * U.fly.x + U.fly.y * smoothstep(1.5, 14., l), K.y); let side = vec3f(u.z, 0., -u.x) * U.fly.z * sat(l / 60.); let w = normalize(u + side) * s + swirl(x * .035, U.time * .5) * min(l * .10, U.fly.w); return mix(v, w, 1. - exp(-K.w * .45 * U.step)); }
// settle into a shape: move with it, fall to its skin, stream along it
fn settle(v: vec3f, x: vec3f, t: vec4f, n: vec3f, K: vec4f, F: vec4f, go: vec3f, g: vec3f) -> vec3f {
  let phi = t.w + K.z; let out = clamp(phi * K.x, 0., K.y); let skin = exp(-phi * phi * .12);
  var want = t.xyz - n * out; let tang = g - n * dot(g, n); want += tang * F.x * skin - g * F.y * (1. - skin) * step(phi, 0.) + swirl(x * F.w, U.time * .9) * F.z * (.35 + .65 * skin);
  want += go; let rate = K.w * mix(mix(.35, 1., skin), .45, sat(phi * .05)); return mix(v, want, 1. - exp(-rate * U.step)); }
fn whirl(x: vec3f) -> vec3f { let d = x - U.well.xyz; let r = normalize(vec3f(d.x, 0., d.z) + vec3f(1e-4)); return normalize(vec3f(-r.z, 0., r.x) - r * U.flowB.w); }
fn fall(r: f32) -> f32 { let s = sat(1. - r * r); return s * s; }
fn free(x: vec3f, v0: vec3f, role: u32, rnd: f32) -> vec3f {
  var a = U.grav; var v = v0; if (U.well.w != 0.) { let d = x - U.well.xyz; let r = length(d); a -= d / max(r, .01) * U.well.w * min(r / U.wellR, 1.) * select(1., pow(U.wellR / r, U.shapeC.w), r > U.wellR); }
  if (U.beads.y > 0. && role == 0u) { let X = (x - U.well.xyz) / U.beads.x + .5; let i0 = floor(X); var best = 1e9; var bc = X; for (var k = 0; k < 27; k++) { let j = i0 + vec3f(vec3i(k % 3, (k / 3) % 3, k / 9) - 1); let c = j + .5 + (h3(vec3u(vec3i(j) + 512)) - .5) * U.beads.z; let d = distance(X, c); if (d < best) { best = d; bc = c; } } let c = U.well.xyz + (bc - .5) * U.beads.x; let to = (c - x) * 5.; let l = length(to); v = mix(v, (c - U.well.xyz) * U.beads.w + to * min(1., 60. / max(l, .01)), 1. - exp(-U.beads.y * U.step)); }
  for (var i = 0u; i < U.nZones; i++) { let Z = zones[i]; let mask = u32(Z.k.y); if ((mask & (1u << role)) == 0u) { continue; } let d = x - Z.p.xyz; let R = Z.p.w; let s = Z.d.w;
    switch u32(Z.k.x) {
      case 1u: { let r = length(d); a += d / max(r, .01) * s * fall(r / R); }
      case 2u: { let along = dot(d, Z.d.xyz); let r = length(d - Z.d.xyz * along * Z.e.w); a += Z.d.xyz * s * fall(r / R); }
      case 3u: { let ax = Z.d.xyz; let h = dot(d, ax); let rv = d - ax * h; let r = length(rv); let rh = rv / max(r, .5); let th = cross(ax, rh); let vt = s * pow(max(r, Z.e.w) / R, Z.e.x); let w = fall(r / (R * Z.k.z)) * fall(h / max(Z.k.w, 1.)); let want = th * vt + rh * Z.e.y - ax * h * Z.e.z; v = mix(v, want, (1. - exp(-U.step * 2.2)) * w); }
      case 4u: { let h = dot(d, Z.d.xyz); let u = h / R; let w = exp(-u * u) * fall(length(d - Z.d.xyz * h) / Z.e.w) ; a += Z.d.xyz * select(-1., 1., h > 0.) * s * w * smoothstep(Z.e.x, Z.e.y, x.y); }
      case 5u: { let r = length(d); v = mix(v, Z.e.xyz, (1. - exp(-U.step * s)) * fall(r / R)); }
      case 6u: { a += swirl(x * Z.e.x, U.time * Z.e.y) * s * fall(length(d) / R); }
      default: {} } }
  if (U.user.w > 0.) { let d = x - U.user.xyz; let w = exp(-dot(d, d) / (U.user.w * U.user.w)); v = mix(v, U.userV.xyz, w * U.userV.w); }
  return (v + a * U.step) * exp(-U.drag * U.step); }
fn inside(k: u32, x: vec3f, p: vec4f, q: vec4f, rnd: f32, A: f32, B: f32) -> bool { switch k { case 0u: { return true; } case 1u: { return distance(x, p.xyz) < p.w; } case 2u: { return all(abs(x - p.xyz) < q.xyz); } case 3u: { return x.y < p.y; } case 4u: { return x.y > p.y; } case 5u: { return length(x.xz - p.xz) < p.w && abs(x.y - p.y) < q.y; } case 6u: { return A < p.x && A > p.y; } case 7u: { return B < p.x && B > p.y; } case 8u: { return rnd >= p.x && rnd < p.y; } case 9u: { return A > p.x && rnd >= p.y && rnd < p.z; } case 10u: { return B > p.x && rnd >= p.y && rnd < p.z; } case 11u: { return distance(x, p.xyz) > p.w; } case 12u: { return h3(vec3u(u32(rnd * 65536.), 71u, 5u)).x < p.x; } default: { return false; } } }
@compute @workgroup_size(64) fn main(@builtin(global_invocation_id) gi: vec3u) {
  let i = gi.x; if (i >= U.n) { return; } var x = pos[i].xyz; let V = vel[i]; let m = u32(V.w); var role = m & 15u; if (role > 12u) { return; } var seed = (m >> 4u) & 65535u; let rnd = f32(seed) / 65536.; var v = V.xyz;
  let b0 = vec3i(floor(x / 8.)); let mi = bidx(b0); var q = 0u; if (mi >= 0) { q = map[mi]; }
  var nA = vec3f(0.); var nB = vec3f(0.); var tA = vec4f(0., 0., 0., 1e3); var tB = tA;
  if (q > 0u && U.nA > 0u && (role == 1u || U.nRules > 0u)) { tA = at_tgtA(q, b0, x, &nA); }
  if (q > 0u && U.nB > 0u && (role == 2u || U.nRules > 0u || (U.aer.y > 0. && role == 0u))) { tB = at_tgtB(q, b0, x, &nB); }
  for (var r = 0u; r < U.nRules; r++) { let R = rules[r]; if (role != u32(R.k.x)) { continue; } let roll = h3(vec3u(seed + i, U.frame, 7u + r)); if (roll.x < R.k.w * U.step && inside(u32(R.k.z), x, R.p, R.q, rnd, tA.w, tB.w)) { role = u32(R.k.y); if (R.q.w > 0.) { seed = min(u32(R.q.z + R.q.w * roll.y), 65535u); } break; } }
  if (U.drip.x > 0. && (role == 1u || role == 2u)) { let T = select(tB, tA, role == 1u); let N = normalize(select(nB, nA, role == 1u) + vec3f(0., 1e-4, 0.)); if (T.w > -2.2 && T.w < 4. && dot(N, normalize(U.grav + vec3f(0., -1e-4, 0.))) > .25) { let w = swirl(vec3f(x.x, x.y * .25, x.z) * U.drip.y, U.time * .22); let hp = homeP(role - 1u, select(0u, U.nA, role == 2u), seed); let thick = select(min(hp.b.x, min(hp.b.y, hp.b.z)), max(hp.a.w, hp.b.w), hp.vb.w < .5 || hp.vb.w > 2.5); let g = smoothstep(U.drip.z, U.drip.z + .55, w.x * .5 + w.z * .5) * smoothstep(3.6, 5.5, thick) * select(1., 0., (hp.vb.w > 2.5 && hp.vb.w < 3.5) || distance(x, U.headAt.xyz) < U.headAt.w * 1.6); if (h3(vec3u(seed + i, U.frame, 71u)).y < 1. - exp(-U.step * U.drip.x * g)) { role = 0u; } } }
  var cls = 0u; if (role == 1u || role == 2u) { let B = role == 2u; let i0 = select(0u, U.nA, B); let H = homeAt(role - 1u, i0, seed); let T = select(tA, tB, B); let N0 = select(nA, nB, B); let K = select(U.bodyK, U.shapeK, B); let F0 = select(U.bodyF, U.shapeF, B); let hr = homeP(role - 1u, i0, seed);
    if (hr.e.w > 1.5) { let A = hr.a.xyz; let E = hr.b.xyz; let C = hr.q.xyz; var s = 0.; var bd = 1e12; for (var k = 0; k < 9; k++) { let u = f32(k) / 8.; let p = mix(mix(A, C, u), mix(C, E, u), u); let dd = dot(x - p, x - p); if (dd < bd) { bd = dd; s = u; } } var p = A; var t = E - A; for (var k = 0; k < 2; k++) { p = mix(mix(A, C, s), mix(C, E, s), s); t = 2. * mix(C - A, E - C, s); s = clamp(s + dot(x - p, t) / max(dot(t, t), 1.), -.05, 1.05); } p = mix(mix(A, C, s), mix(C, E, s), s); let tl = max(length(t), 1.); t /= tl;
      let e = h3(vec3u(seed, 3u, 9u)); let g = h3(vec3u(seed + i, U.frame, 57u)); let off = x - p - t * dot(x - p, t); let o2 = length(off); let rr = mix(hr.a.w, hr.b.w, sat(s)) * (.15 + .85 * sqrt(e.x)); let sp = hr.e.x * (.55 + .9 * sat(s)); if (s > .985 || bd > tl * tl * 2.) { if (s > .985 && g.x < hr.e.y) { role = 1u; seed = u32(g.y * 65535.9); } else if (s > .985) { x = A + (g - .5) * hr.a.w * 1.6; pos[i] = vec4f(x, .2); v = t * sp * .4; } else { v = travel(v, x, A, K); } } else { let want = t * sp + cross(t, off) / max(o2, .3) * hr.q.w * min(o2, hr.a.w) + off * (rr / max(o2, .05) - 1.) * 5. + swirl(x * .11, U.time) * 2.; v = mix(v, want, 1. - exp(-6. * U.step)); } }
    else if (hr.e.w > .5) { let ax = hr.b.xyz - hr.a.xyz; let L = length(ax); let u = ax / L; let s = dot(x - hr.a.xyz, u) / L; let off = x - hr.a.xyz - ax * s; let hm = homes[(role - 1u) * ${SHARES}u + seed]; let o2 = length(off); cls = 3u;
      if (s > 1. || (s < -.1 && s > -1.5 && o2 < L)) { let e = h3(vec3u(seed + i, U.frame, 57u)); x = hr.a.xyz + ax * e.x * .12 + (e - .5) * hr.a.w * 2.; pos[i] = vec4f(x, .3); v = u * L * .4; } else if (o2 > L * .5 || abs(s) > 2.) { v = travel(v, x, hr.a.xyz, K); } else { let want = u * L * (.42 + .20 * s) + (hr.va.xyz + hr.vb.xyz) * .5 - off * (1. - (hr.a.w * (1. - .85 * sat(s)) * (.25 + .75 * rnd)) / max(o2, .05)) * 5.; v = mix(v, want, 1. - exp(-7. * U.step)); } }
    else if (T.w > U.homeK.x) { v = travel(v, x, H, K); } else { let N = N0 / max(length(N0), .2); let d = H - x; let l = length(d); let hp = homeP(role - 1u, i0, seed); let thick = select(min(hp.b.x, min(hp.b.y, hp.b.z)), max(hp.a.w, hp.b.w), hp.vb.w < .5 || hp.vb.w > 2.5); var F = F0; F.x *= smoothstep(4.4, 9.5, thick); F.z *= smoothstep(2., 7., thick); if (hp.vb.w > 2.5 && hp.vb.w < 3.5) { F.x *= .16; F.z *= .5; } let near = mix(.2, 1., smoothstep(3., 9., thick));
      v = settle(v, x, T, N, K, F, d / max(l, 1.) * select(U.homeK.y, U.homeK.z, B) * smoothstep(U.homeK.w * near, U.homeK.w * near * 4., l), select(U.flowDir.xyz, select(U.flowB.xyz, whirl(x), U.flowB.w > 0.), B));
      let out = T.w + K.z; if (B && U.vessel.y > 1.5 && out > -1.2 && dot(T.xyz, N) > 20.) { role = 0u; v = T.xyz; } else if (out > 0. && out < 5. && select(U.vessel.x, U.vessel.y, B) > 0.) { x -= N * min(out * .5, .8); pos[i] = vec4f(x, pos[i].w); } if (out > 1.2 && out < 6.) { cls = 1u; } if (out < .35) { cls = 2u; } } } else { v = free(x, v, role, rnd); }
  if (role == 1u || role == 2u) { if (U.user.w > 0.) { let d = x - U.user.xyz; v = mix(v, U.userV.xyz, exp(-dot(d, d) / (U.user.w * U.user.w)) * U.userV.w); } }
  if (U.aer.y > 0. && (role == 0u || role == 2u) && tB.w > U.aer.x) { let a = pos[i].w; pos[i].w = a + (1. - a) * (1. - exp(-U.step * U.aer.y)); }
  let sp = length(v); if (sp > 220.) { v *= 220. / sp; }
  vel[i] = vec4f(v, f32(role | (seed << 4u) | (cls << 20u))); if (q == 0u) { return; }
  let j = i * 5u; let e0 = unpack2x16float(aff[j]); let e1 = unpack2x16float(aff[j + 1u]); let e2 = unpack2x16float(aff[j + 2u]); let e3 = unpack2x16float(aff[j + 3u]); let e4 = unpack2x16float(aff[j + 4u]);
  let A = array<vec3f, 3>(vec3f(e0, e1.x), vec3f(e1.y, e2), vec3f(e3, e4.x)); let lx = x - vec3f(b0) * 8.;
  for (var a = 0u; a < 3u; a++) { var fo = vec3f(.5); fo[a] = 0.; let g = lx - fo; let i0 = floor(g); let f = g - i0; let c0 = vec3i(i0);
    for (var k = 0; k < 8; k++) { let o = vec3i(k & 1, (k >> 1u) & 1, k >> 2u); let oo = vec3f(o); let w3 = mix(1. - f, f, oo); let w = w3.x * w3.y * w3.z; let id = nbs(q, c0 + o); if (id < 512u) { continue; }
      let t = (((id >> 9u) * 3u + a) * 512u + (id & 511u)) * 2u; atomicAdd(&acc[t], i32(w * (v[a] + dot(A[a], oo - f)) * ${S}.)); atomicAdd(&acc[t + 1u], i32(w * ${S}.)); } } }`);

    // momentum / mass, cell types
    K.norm = g.kernel('norm', ['acc', 'nbr', 'list', 'gvel:rw', 'gold:rw', 'cell:rw', 'wav:t', 'wak:t', 'wrap:p', 'lin:p'], C + NBR + SEA + SOLID + /* wgsl */`
fn ai(id: u32, a: u32) -> u32 { return (((id >> 9u) * 3u + a) * 512u + (id & 511u)) * 2u; }
var<workgroup> side: f32;
@compute @workgroup_size(256) fn main(@builtin(global_invocation_id) g: vec3u, @builtin(local_invocation_index) li: u32) { let i = g.x + 512u; let q = i / 512u; let l = lpos(i % 512u); var rho = 0.; let b = bpos(list[q]) * 8; let x = vec3f(b + l) + .5; if (li == 0u) { side = solid(vec3f(b) + vec3f(4., 4., select(2., 6., l.z > 3))); }
  let sd = workgroupUniformLoad(&side); let edge = abs(sd) < 11.; var s0 = sd < 0.; if (edge) { s0 = solid(x) < 0.; } var fl = 0u;
  for (var a = 0u; a < 3u; a++) { let t = ai(i, a); let w = f32(acc[t + 1u]) / ${S}.; var v = 0.; if (w > 1e-3) { v = f32(acc[t]) / ${S}. / w; fl |= 4u << a; } var d = vec3i(0); d[a] = 1; let up = nbs(q, l + d); rho += w; if (up >= 512u) { rho += f32(acc[ai(up, a) + 1u]) / ${S}.; }
    var s1 = s0; if (edge && !s0) { s1 = solid(x - vec3f(d)) < 0.; } if (s1) { v = 0.; fl |= 32u << a; } let o = (q * 3u + a) * 512u + (i & 511u); gvel[o] = v; gold[o] = v; }
  rho /= 6.; var ty = 0u; if (s0) { ty = 2u; } else if (rho > .16 * U.rest) { ty = 1u; } cell[i] = ty | fl | (min(u32(rho * 256.), 0xffffu) << 16u); }`);
    // surface tension: curvature of the smoothed water amount, felt as a pull on the skin
    const RHO = /* wgsl */`fn rho(id: u32) -> f32 { return min(f32(cell[id] >> 16u) / 256. / U.rest, 1.15); }`;
    K.curv = g.kernel('curv', ['cell', 'nbr', 'rhs:rw'], C + NBR + RHO + /* wgsl */`
fn nrm(q: u32, l: vec3i) -> vec3f { let d = vec3f(rho(nbs(q, l + vec3i(1, 0, 0))) - rho(nbs(q, l - vec3i(1, 0, 0))), rho(nbs(q, l + vec3i(0, 1, 0))) - rho(nbs(q, l - vec3i(0, 1, 0))), rho(nbs(q, l + vec3i(0, 0, 1))) - rho(nbs(q, l - vec3i(0, 0, 1)))); return d / max(length(d), .12); }
@compute @workgroup_size(256) fn main(@builtin(global_invocation_id) g: vec3u) { if (U.tension <= 0.) { return; } let i = g.x + 512u; let q = i / 512u; let l = lpos(i % 512u); if (any(l < vec3i(0))) { return; }
  let r = rho(i); var k = 0.; if (r > .02 && r < 1.12) { k = -.5 * (inB(q, l, 0) + inB(q, l, 1) + inB(q, l, 2)); } rhs[i] = clamp(k, -1.2, 1.2); }
fn inB(q: u32, l: vec3i, a: i32) -> f32 { var d = vec3i(0); d[a] = 1; return nrmA(q, l + d)[a] - nrmA(q, l - d)[a]; }
fn nrmA(q: u32, l: vec3i) -> vec3f { let o = vec3i(l.x >> 3u, l.y >> 3u, l.z >> 3u); if (all(o == vec3i(0))) { return nrm(q, l); } let q2 = nbr[q * 27u + u32((o.x + 1) + 3 * (o.y + 1) + 9 * (o.z + 1))]; if (q2 == 0u) { return vec3f(0.); } return nrm(q2, l - o * 8); }`);
    K.pull = g.kernel('pull', ['cell', 'nbr', 'rhs', 'gvel:rw'], C + NBR + RHO + /* wgsl */`
@compute @workgroup_size(256) fn main(@builtin(global_invocation_id) g: vec3u) { if (U.tension <= 0.) { return; } let i = g.x + 512u; let q = i / 512u; let l = lpos(i % 512u); for (var a = 0u; a < 3u; a++) { var d = vec3i(0); d[a] = 1; let dn = nbs(q, l - d); if (dn < 512u) { continue; } if ((cell[i] & (4u << a)) == 0u) { continue; } let k = .5 * (rhs[i] + rhs[dn]); let o = (q * 3u + a) * 512u + (i & 511u); gvel[o] += clamp(U.tension * k * (rho(i) - rho(dn)) * U.step, -8., 8.); } }`);
    // turbulence and thickness: small eddies the grid would smear out are spun up again (vorticity confinement), and
    // neighbouring water drags on itself (viscosity)
    const OM = /* wgsl */`fn V(q: u32, l: vec3i, a: u32) -> f32 { let id = nbs(q, l); if (id < 512u) { return 0.; } return gvel[((id >> 9u) * 3u + a) * 512u + (id & 511u)]; }
fn om(q: u32, l: vec3i) -> vec3f { let u = V(q, l, 0u); let v = V(q, l, 1u); let w = V(q, l, 2u); let x = vec3i(1, 0, 0); let y = vec3i(0, 1, 0); let z = vec3i(0, 0, 1); return vec3f((w - V(q, l - y, 2u)) - (v - V(q, l - z, 1u)), (u - V(q, l - z, 0u)) - (w - V(q, l - x, 2u)), (v - V(q, l - x, 1u)) - (u - V(q, l - y, 0u))); }`;
    K.curl = g.kernel('curl', ['cell', 'nbr', 'gvel', 'rhs:rw'], C + NBR + OM + /* wgsl */`
@compute @workgroup_size(256) fn main(@builtin(global_invocation_id) g: vec3u) { let i = g.x + 512u; rhs[i] = 0.; if ((cell[i] & 3u) == 1u) { rhs[i] = min(length(om(i / 512u, lpos(i % 512u))), 400.); } }`);
    K.eddy = g.kernel('eddy', ['cell', 'nbr', 'rhs', 'gvel:rw'], C + NBR + OM + /* wgsl */`
fn R(q: u32, l: vec3i) -> f32 { let id = nbs(q, l); if (id < 512u) { return 0.; } return rhs[id]; }
@compute @workgroup_size(256) fn main(@builtin(global_invocation_id) g: vec3u) { let i = g.x + 512u; if ((cell[i] & 3u) != 1u) { return; } let q = i / 512u; let l = lpos(i % 512u); var f = vec3f(0.); var lap = vec3f(0.);
  if (U.vort > 0.) { let d = vec3f(R(q, l + vec3i(1, 0, 0)) - R(q, l - vec3i(1, 0, 0)), R(q, l + vec3i(0, 1, 0)) - R(q, l - vec3i(0, 1, 0)), R(q, l + vec3i(0, 0, 1)) - R(q, l - vec3i(0, 0, 1))); f = clamp(cross(d / (length(d) + 2.), om(q, l)) * U.vort * U.step, vec3f(-7.), vec3f(7.)); }
  if (U.visc > 0.) { for (var a = 0u; a < 3u; a++) { let v = V(q, l, a); for (var k = 0; k < 6; k++) { var d = vec3i(0); d[k >> 1u] = 1 - 2 * (k & 1); let id = nbs(q, l + d); if (id >= 512u && (cell[id] & (4u << a)) != 0u) { lap[a] += gvel[((id >> 9u) * 3u + a) * 512u + (id & 511u)] - v; } } } lap *= min(U.visc * U.step, .15); }
  for (var a = 0u; a < 3u; a++) { if ((cell[i] & (4u << a)) != 0u && (cell[i] & (32u << a)) == 0u) { gvel[(q * 3u + a) * 512u + (i & 511u)] += f[a] + lap[a]; } } }`);
    // the vessel: where a form is full, its skin is a wall that moves with it. Inside, the water is as incompressible as in a
    // closed bottle, so it can stream and swirl but cannot sag; outside, falling water strikes the skin and runs off it.
    K.wall = g.kernel('wall', ['cell:rw', 'tgt', 'nbr', 'list', 'gvel:rw', 'gold:rw'], C + NBR + /* wgsl */`
fn side(id: u32) -> u32 { if (id < 512u) { return 0u; } if (U.vessel.x > 0. && tgt[id].w < .35 - U.bodyK.z) { return 1u; } if (U.vessel.y > 0. && tgt[id + MAXB * 512u].w < .35 - U.shapeK.z) { return 2u; } return 0u; }
@compute @workgroup_size(256) fn main(@builtin(global_invocation_id) g: vec3u) { let i = g.x + 512u; let q = i / 512u; let l = lpos(i % 512u); let s = side(i); var fl = 0u;
  if (s != 0u) { fl = 256u; if ((cell[i] & 3u) == 0u) { var c = 0; for (var k = 0; k < 6; k++) { var d = vec3i(0); d[k >> 1u] = 1 - 2 * (k & 1); let n = nbs(q, l + d); if (side(n) != s || (cell[n] & 3u) != 0u) { c++; } } if (c >= 3) { fl |= 1u; } } }
  for (var a = 0u; a < 3u; a++) { if ((cell[i] & (32u << a)) != 0u) { continue; } var d = vec3i(0); d[a] = 1; let dn = nbs(q, l - d); let s1 = side(dn); if (s == s1) { continue; } let up = s > s1; let w = max(s, s1); let c = select(dn, i, up); if (f32(cell[c] >> 16u) / 256. < U.vessel.z * U.rest) { continue; }
    if (a == 1u && up && U.drip.x > 0. && U.vessel.w > 0.) { let x = vec3f(bpos(list[q]) * 8 + l) + .5; let n = swirl(vec3f(x.x, x.y * .25, x.z) * U.drip.y, U.time * .22); if (n.x * .5 + n.z * .5 > U.drip.z + .15 && distance(x, U.headAt.xyz) > U.headAt.w * 1.6) { continue; } }
    let b = select(0u, MAXB * 512u, w == 2u); var v = tgt[c + b][a]; if (w == 2u && U.vessel.y > 1.5 && v * select(1., -1., up) > 22.) { continue; } let o = (q * 3u + a) * 512u + (i & 511u); gvel[o] = v; gold[o] = v; fl |= 32u << a; }
  if (fl != 0u) { cell[i] |= fl; } }`);
    // how much each cell wants to swell or shrink, and what surrounds it
    K.div = g.kernel('div', ['gvel', 'cell', 'nbr', 'rhs:rw', 'msk:rw'], C + NBR + /* wgsl */`
fn vi(id: u32, a: u32) -> f32 { return gvel[((id >> 9u) * 3u + a) * 512u + (id & 511u)]; }
@compute @workgroup_size(256) fn main(@builtin(global_invocation_id) g: vec3u) { let i = g.x + 512u; let q = i / 512u; let l = lpos(i % 512u); let c = cell[i]; if ((c & 3u) != 1u) { msk[i] = 0u; rhs[i] = 0.; return; }
  var m = 1u; var dv = 0.; var full = true; for (var a = 0u; a < 3u; a++) { var d = vec3i(0); d[a] = 1; let up = nbs(q, l + d); let dn = nbs(q, l - d); dv += vi(up, a) - vi(i, a); let wu = up >= 512u && (cell[up] & (32u << a)) != 0u; let wd = (c & (32u << a)) != 0u; if (wu) { m |= 2u << (a * 2u); } if (wd) { m |= 4u << (a * 2u); } full = full && (wu || (up >= 512u && (cell[up] & 3u) != 0u)) && (wd || (dn >= 512u && (cell[dn] & 3u) != 0u)); }
  let e = f32(c >> 16u) / 256. / U.rest - 1.; var s = 0.; if (e > 0.) { s = min(e, 1.5) * U.stiff; } else if (full || (c & 256u) != 0u) { s = max(e, -.6) * U.stiff * .5; } rhs[i] = dv - s; msk[i] = m; }`);
    // pressure: red-black relaxation done brick by brick in fast shared memory, bricks themselves in two colours
    for (const color of [0, 1]) K['prs' + color] = g.kernel('pressure', ['list', 'nbr', 'rhs', 'msk', 'prs:rw'], C + /* wgsl */`
override COLOR: i32; var<workgroup> P: array<f32, 1000>; var<workgroup> R: array<f32, 512>; var<workgroup> M: array<u32, 512>;
fn hi(p: vec3i) -> u32 { return u32((p.x + 1) + 10 * ((p.y + 1) + 10 * (p.z + 1))); }
@compute @workgroup_size(8, 8, 8) fn main(@builtin(workgroup_id) w: vec3u, @builtin(local_invocation_id) lu: vec3u, @builtin(local_invocation_index) li: u32) {
  let q = w.x + 1u; let b = bpos(list[q]); if (((b.x + b.y + b.z) & 1) != COLOR) { return; } let l = vec3i(lu); let id = q * 512u + li; P[hi(l)] = prs[id]; R[li] = rhs[id]; let m = msk[id]; M[li] = m;
  if (li < 384u) { let f = li / 64u; let u = i32(li % 8u); let v = i32((li / 8u) % 8u); var h: vec3i; var o: vec3i; let far = select(-1, 8, (f & 1u) == 1u); let s = select(-1, 1, (f & 1u) == 1u); switch f / 2u { case 0u: { h = vec3i(far, u, v); o = vec3i(s, 0, 0); } case 1u: { h = vec3i(u, far, v); o = vec3i(0, s, 0); } default: { h = vec3i(u, v, far); o = vec3i(0, 0, s); } } let nq = nbr[q * 27u + u32((o.x + 1) + 3 * (o.y + 1) + 9 * (o.z + 1))]; P[hi(h)] = select(0., prs[nq * 512u + loc(h)], nq > 0u); }
  let par = u32((l.x + l.y + l.z) & 1); let h = hi(l); let on = (m & 1u) == 1u; let sm = m >> 1u; let ns = countOneBits(sm & 63u); let inv = 1. / max(1., 6.004 - f32(ns)); workgroupBarrier();
  for (var it = 0u; it < 8u; it++) { if (on && par == (it & 1u)) { let c = P[h]; let s = select(P[h + 1u], 0., (sm & 1u) != 0u) + select(P[h - 1u], 0., (sm & 2u) != 0u) + select(P[h + 10u], 0., (sm & 4u) != 0u) + select(P[h - 10u], 0., (sm & 8u) != 0u) + select(P[h + 100u], 0., (sm & 16u) != 0u) + select(P[h - 100u], 0., (sm & 32u) != 0u); P[h] = c + 1.55 * ((s - R[li]) * inv - c); } workgroupBarrier(); }
  prs[id] = select(0., P[h], on); }`, { constants: { COLOR: color } });
    K.proj = g.kernel('proj', ['prs', 'cell', 'nbr', 'gvel:rw', 'msk:rw'], C + NBR + /* wgsl */`
@compute @workgroup_size(256) fn main(@builtin(global_invocation_id) g: vec3u) { let i = g.x + 512u; let q = i / 512u; let l = lpos(i % 512u); let c = cell[i]; let t = c & 3u; var m = msk[i]; for (var a = 0u; a < 3u; a++) { var d = vec3i(0); d[a] = 1; let dn = nbs(q, l - d); var td = 0u; if (dn >= 512u) { td = cell[dn] & 3u; } if ((c & (32u << a)) != 0u) { m |= 256u << a; continue; } if (t == 1u || td == 1u) { var pd = 0.; if (dn >= 512u) { pd = prs[dn]; } let o = (q * 3u + a) * 512u + (i & 511u); gvel[o] -= clamp(prs[i] - pd, -160., 160.) * (1. - U.loose); m |= 256u << a; } } msk[i] = m; }`);
    // carry the water's motion two cells out into the air
    for (const k of [0, 1]) K['ext' + k] = g.kernel('extend', ['nbr', 'gvel:rw', 'msk:rw'], C + NBR + /* wgsl */`
override SRC: u32; override DST: u32;
@compute @workgroup_size(256) fn main(@builtin(global_invocation_id) g: vec3u) { let i = g.x + 512u; let q = i / 512u; let l = lpos(i % 512u); var m = msk[i]; for (var a = 0u; a < 3u; a++) { if (((m >> (8u + a)) & 1u) != 0u || (SRC > 1u && ((m >> (11u + a)) & 1u) != 0u)) { continue; } var s = 0.; var n = 0.;
    for (var k = 0; k < 6; k++) { var d = vec3i(0); d[k >> 1u] = 1 - 2 * (k & 1); let id = nbs(q, l + d); if (id < 512u) { continue; } let mm = msk[id]; if (((mm >> (8u + a)) & 1u) != 0u || (SRC > 1u && ((mm >> (11u + a)) & 1u) != 0u)) { s += gvel[((id >> 9u) * 3u + a) * 512u + (id & 511u)]; n += 1.; } }
    if (n > 0.) { gvel[(q * 3u + a) * 512u + (i & 511u)] = s / n; m |= DST << a; } } msk[i] = m; }`, { constants: k ? { SRC: 2, DST: 1 << 14 } : { SRC: 1, DST: 1 << 11 } });

    // back to the particles: new velocity, its gradients, foam, the move itself, and a mark for next frame's bricks
    K.g2p = g.kernel('g2p', ['pos:rw', 'vel:rw', 'aff:rw', 'map', 'nbr', 'gvel', 'gold', 'cell', 'mark:rw', 'wav:t', 'wak:t', 'wrap:p', 'lin:p'], C + NBR + SEA + SOLID + MARK + /* wgsl */`
@compute @workgroup_size(64) fn main(@builtin(global_invocation_id) gi: vec3u) {
  let i = gi.x; if (i >= U.n) { return; } var x = pos[i].xyz; var air = pos[i].w; let V = vel[i]; var v = V.xyz; let role = u32(V.w) & 15u; if (role > 12u) { return; } let b0 = vec3i(floor(x / 8.)); let mi = bidx(b0); var q = 0u; if (mi >= 0) { q = map[mi]; }
  let dt = U.step; var mv = v; let j = i * 5u; var solo = true;
  if (q > 0u) { let lx = x - vec3f(b0) * 8.; var pic = vec3f(0.); var dl = vec3f(0.); var A: array<vec3f, 3>;
    for (var a = 0u; a < 3u; a++) { var fo = vec3f(.5); fo[a] = 0.; let g = lx - fo; let i0 = floor(g); let f = g - i0; let c0 = vec3i(i0); var gr = vec3f(0.); var tw = 0.;
      for (var k = 0; k < 8; k++) { let o = vec3i(k & 1, (k >> 1u) & 1, k >> 2u); let oo = vec3f(o); let w3 = mix(1. - f, f, oo); let w = w3.x * w3.y * w3.z; let id = nbs(q, c0 + o); if (id < 512u) { continue; } let t = ((id >> 9u) * 3u + a) * 512u + (id & 511u); let vn = gvel[t]; tw += w; pic[a] += w * vn; dl[a] += w * (vn - gold[t]); let sg = oo * 2. - 1.; gr += vn * vec3f(sg.x * w3.y * w3.z, w3.x * sg.y * w3.z, w3.x * w3.y * sg.z); }
      let it = 1. / max(tw, .05); pic[a] *= it; dl[a] *= it; A[a] = select(vec3f(0.), gr, tw > .98); }
    let c = cell[q * 512u + loc(vec3i(floor(lx)))]; let r = f32(c >> 16u) / 256. / U.rest; let hold = smoothstep(.04, .2, r) * select(1., .12, ((u32(V.w) >> 20u) & 1u) == 1u); let fl = select(U.flip, U.flipB, role == 1u || role == 2u);
    let nv = mix(pic, v + dl, fl); let s = vec3f(A[0].y + A[1].x, A[1].z + A[2].y, A[2].x + A[0].z); let strain = sqrt(dot(s, s) + 2. * (A[0].x * A[0].x + A[1].y * A[1].y + A[2].z * A[2].z)); let hit = length(dl) / max(dt, 1e-4);
    let open = 1. - smoothstep(.75, 1.05, r); let make = smoothstep(U.foamGen.x, U.foamGen.y, strain) * (.25 + .75 * open) + smoothstep(260., 900., hit) * .6; air = clamp(air + dt * (make * select(1., .3, role == 1u) * U.foamGen.z * (1. - air * .6) - air * U.foamGen.w * mix(1., .55, open)), 0., 1.);
    v = mix(v, nv, hold); let g = vec3f(dot(A[0], pic), dot(A[1], pic), dot(A[2], pic)); mv = mix(v, mix(pic, v, .06) + .5 * dt * g, hold); solo = hold < .5;
    let lim = .45 / max(dt, 1e-4); let k = min(1., lim / max(strain, 1e-3)) * hold; aff[j] = pack2x16float(A[0].xy * k); aff[j + 1u] = pack2x16float(vec2f(A[0].z, A[1].x) * k); aff[j + 2u] = pack2x16float(A[1].yz * k); aff[j + 3u] = pack2x16float(A[2].xy * k); aff[j + 4u] = pack2x16float(vec2f(A[2].z * k, r));
    if (role == 1u && U.vein.x > 0.) { let w = swirl(x * U.vein.y, U.time * .25); let th = 1. - sat(abs(w.x * .6 + w.y * .4) * U.vein.z); air = clamp(air + dt * (U.vein.x * th * th * open * (1. - air) - air * U.vein.w), 0., 1.); }
    if (role == 2u && U.spiral.w > 0.) { let d = x.xz - vec2f(256.); let rr = max(length(d), 2.); let l = log(rr / U.spiral.z); let a = atan2(d.x, -d.y) - U.spiral.x + U.spiral.y * max(l, 0.); let s = .50 * sin(a * 21. + 2.2 * sin(l * 2.1 + 3. * sin(a * 2.))) + .34 * sin(a * 49. + 2.6 * sin(l * 3.7 + a * 5.)) + .26 * sin(a * 98. + 3. * sin(l * 5.3 + a * 9.)) * smoothstep(50., 110., rr); air = clamp(air + dt * (U.spiral.w * smoothstep(.40, .84, s) * (1. - air) - air * .9), 0., 1.); }
    if (role == 1u) { air = max(air, U.lens.y); }
  } else { air = max(air, min(1., air + dt * 1.5)); aff[j] = 0u; aff[j + 1u] = 0u; aff[j + 2u] = 0u; aff[j + 3u] = 0u; aff[j + 4u] = 0u; }
  x += mv * dt; let sd = solid(x); if (sd < .1) { let e = .3; let n = normalize(vec3f(solid(x + vec3f(e, 0., 0.)) - sd, solid(x + vec3f(0., e, 0.)) - sd, solid(x + vec3f(0., 0., e)) - sd) + vec3f(0., 1e-5, 0.)); x += n * min(.1 - sd, 1.6); let vn = dot(v, n); if (vn < 0.) { v -= n * vn; } }
  if (any(x != x) || any(v != v)) { x = U.heart.xyz; v = vec3f(0.); }
  pos[i] = vec4f(x, air); vel[i] = vec4f(v, V.w); markAt(x); }`);

    K.sense = g.kernel('sense', ['prims', 'stat:rw', 'wav:t', 'wak:t', 'wrap:p', 'lin:p'], C + forms + SEA + /* wgsl */`
var<workgroup> a: atomic<u32>; var<workgroup> b: atomic<u32>;
@compute @workgroup_size(4, 4, 4) fn main(@builtin(global_invocation_id) g: vec3u, @builtin(local_invocation_index) li: u32) { let x = (vec3f(g) + h3(vec3u(g.x + 64u * g.y + 4096u * g.z, U.frame, 5u))) * 8.; let dry = U.seaIn <= 0. || gap(x) < -1. || (x.y > seaBase(x.xz) && back(x) > 0.); var r = vec4f(0., 0., 0., 1e3); for (var i = 0u; i < U.nA; i++) { if (prims[i].e.w > .5) { continue; } r = merge(r, primSdf(prims[i], x), prims[i].va.w); } if (dry && r.w < .35 - U.bodyK.z) { atomicAdd(&a, 1u); } r = vec4f(0., 0., 0., 1e3); for (var i = U.nA; i < U.nA + U.nB; i++) { r = merge(r, primSdf(prims[i], x), prims[i].va.w); } if (dry && r.w < .35 - U.shapeK.z) { atomicAdd(&b, 1u); } workgroupBarrier(); if (li == 0u) { atomicAdd(&stat[3], atomicLoad(&a)); atomicAdd(&stat[4], atomicLoad(&b)); } }`);
    K.census = g.kernel('census', ['vel', 'stat:rw'], C + /* wgsl */`
var<workgroup> c: array<atomic<u32>, 4>;
@compute @workgroup_size(256) fn main(@builtin(global_invocation_id) g: vec3u, @builtin(local_invocation_index) li: u32) { if (g.x < U.n) { let m = u32(vel[g.x].w); let r = m & 15u; atomicAdd(&c[select(select(0u, select(3u, r, (m & 0x200000u) != 0u), r == 1u || r == 2u), 3u, r > 12u)], 1u); } workgroupBarrier(); if (li < 4u) { atomicAdd(&stat[5u + li], atomicLoad(&c[li])); } }`);
    // birth and death: water that falls into the sea joins it, and waiting water can be born again elsewhere
    K.fate = g.kernel('fate', ['pos:rw', 'vel:rw', 'mark:rw', 'wsrc:rw', 'prims', 'homes', 'map', 'cell', 'wav:t', 'wak:t', 'wrap:p', 'lin:p'], C + forms + SEA + HOME + MARK + /* wgsl */`
fn tell(p: vec2f, a: f32, b: f32, c: f32) { let u = vec2i(floor(wuv(p) * 512.)); if (any(u < vec2i(0)) || any(u >= vec2i(512))) { return; } let o = u32(u.y * 512 + u.x) * 3u; if (a != 0.) { atomicAdd(&wsrc[o], i32(a * 1024.)); } atomicAdd(&wsrc[o + 1u], i32(b * 1024.)); atomicAdd(&wsrc[o + 2u], i32(c * 1024.)); }
fn fullAt(y: vec3f) -> f32 { let mi = bidx(vec3i(floor(y / 8.))); if (mi < 0) { return 0.; } let q = map[mi]; if (q == 0u) { return 0.; } return f32(cell[q * 512u + loc(vec3i(floor(y)))] >> 16u) / 256. / U.rest; }
@compute @workgroup_size(64) fn main(@builtin(global_invocation_id) gi: vec3u) { let i = gi.x; if (i >= U.n) { return; } let P = pos[i]; let V = vel[i]; let m = u32(V.w); let role = m & 15u; let r = h3(vec3u(i, U.frame, 401u)); let x = P.xyz;
  if (role == 15u) { var a = 0.; for (var s = 0u; s < U.nSpawn; s++) { let A = U.spawn[s * 4u]; let B = U.spawn[s * 4u + 1u]; let G = U.spawn[s * 4u + 2u]; let D = U.spawn[s * 4u + 3u]; a += D.x * U.step; if (r.x >= a) { continue; } let e = h3(vec3u(i, U.frame, 733u)); let f = h3(vec3u(i, U.frame, 977u)); var y = A.xyz; var v = G.xyz + (f - .5) * 2. * G.w;
      switch u32(B.w) { case 0u: { let ct = e.x * 2. - 1.; let st = sqrt(1. - ct * ct); let ph = e.y * 6.28318; y += vec3f(st * cos(ph), ct, st * sin(ph)) * A.w * pow(e.z, .333); } case 1u: { let ph = e.x * 6.28318; let q = vec2f(cos(ph), sin(ph)); let rr = A.w + (e.y - .5) * 2. * B.x; y += vec3f(q.x * rr, (e.z - .5) * 2. * B.y, q.y * rr); v += vec3f(-q.y, 0., q.x) * D.w + vec3f(q.x, 0., q.y) * B.z; } case 2u: { y += (e - .5) * 2. * B.xyz; } case 4u: { let a = U.gapB.xy; let sd = select(-1., 1., e.y > .5); var u = e.x; if (D.w > 0. && f.z < .95) { let k = floor(e.x * D.w); let q = h3(vec3u(u32(k), u32(sd + 2.), 41u)); u = (k + .5 + (q.x - .5) * .5 + (fract(e.x * D.w) - .5) * 2. * (.21 + .18 * q.y)) / D.w; } let h = (u - .5) * 2. * U.gapB.z * .98; let nn = vec2f(-a.y, a.x) * sd; let q = U.gapA.xy + a * h + nn * (sd * gapMid(h) + gapHalf(h, y.y) - 1.5 - e.z * B.x); y = vec3f(q.x, y.y + (f.x - .5) * 2. * B.y, q.y); v += vec3f(-nn.x, 0., -nn.y) * B.z; } case 5u: { let ns = max(1., floor(length(B.xyz) / max(D.w, 2.))); let k = floor(e.x * ns); let u = select((k + .5 + (e.y - .5) * .34 + .34 * sin(U.time * .8 + k * 2.4)) / ns, e.x, f.z < .30); y += B.xyz * u + vec3f(f.x - .5, -e.z, f.y - .5) * A.w; } default: { let ph = e.x * 6.28318; y += vec3f(cos(ph), 0., sin(ph)) * A.w * sqrt(e.y) + vec3f(0., (e.z - .5) * 2. * B.y, 0.); } }
      if (U.seaIn > 0. && u32(B.w) != 1u && u32(B.w) < 4u && B.y < 0.) { y.y = seaUp(y.xz) - e.z * 2.; } pos[i] = vec4f(y, D.z); vel[i] = vec4f(v, f32(u32(D.y) | (m & 0xffff0u))); markAt(y); return; } return; }
  // the great wave is fed where it is thin and bled where it is too full; no drop has a fixed place in it
  if (U.needPad > 0. && (role == 13u || role == 15u)) { vel[i].w = f32(14u | (m & 0xffff0u)); return; }
  if (U.need > 0. && (role == 14u || role == 2u)) { let e = h3(vec3u(i, U.frame, 733u)); var y = x; var F = vec4f(0.); if (role == 14u) { if (r.x >= U.need * U.step) { return; } var q = e; for (var k = 0; k < 4; k++) { y = U.needLo + q * U.needSz; F = primSdf(prims[U.nA], y); if (F.w < -.9) { break; } q = fract(q.yzx * 7.31 + vec3f(.37, .61, .13) * f32(k + 1)); } } else { F = primSdf(prims[U.nA], x); } let b = vec3i(floor(y / 8.)); let mi = bidx(b); var dn = 0.; if (mi >= 0) { let q = map[mi]; if (q > 0u) { dn = f32(cell[q * 512u + loc(vec3i(floor(y)))] >> 16u) / 256. / U.rest; } }
    if (role == 14u) { if (F.w < -.9 && (U.seaIn <= 0. || seaF(y) > -1.) && dn < .82) { pos[i] = vec4f(y, 0.); vel[i] = vec4f(F.xyz, f32(2u | (m & 0xffff0u))); markAt(y); } return; }
    if ((dn > 1.3 && F.w < -3. && r.y < .06) || (U.seaIn > 0. && seaF(x) < -3.)) { pos[i] = vec4f(-4000., -4000., -4000., 0.); vel[i] = vec4f(0., 0., 0., f32(14u | (m & 0xffff0u))); return; } if (F.w > 7.) { vel[i].w = f32(m & 0xffff0u); } return; }
  // a form mends itself: water waiting out of sight is born again wherever the form has run thin, and leaves where it is crowded
  let ml = select(0u, 1u, role == 14u || role == 2u); let mr = select(U.mend.x, U.mend.y, ml == 1u);
  if (mr > 0. && (role == 13u || role == 14u || role == 1u || role == 2u)) { let e = h3(vec3u(i, U.frame, 919u));
    if (role > 12u) { if (e.x < mr * U.step) { let i0 = ml * U.nA; let sd = u32(e.y * 65535.9); let H = homeAt(ml, i0, sd); if (homeP(ml, i0, sd).e.w < .5 && fullAt(H) < .8 && (U.seaIn <= 0. || H.y > seaTop(H.xz) + 1. || gap(H) < -2.)) { pos[i] = vec4f(H + r - .5, 0.); vel[i] = vec4f(homeV(ml, i0, sd, H), f32((ml + 1u) | (sd << 4u) | 0x200000u)); markAt(H); return; } } }
    else if (e.x < .06 && (m & 0x200000u) != 0u && fullAt(x) > 1.4) { pos[i] = vec4f(-4000., -4000., -4000., 0.); vel[i] = vec4f(0., 0., 0., f32((13u + ml) | (m & 0xffff0u))); return; } }
  // the body and the sculptures are lent by the sea: water wells up where its place has surfaced, and sinks back when that place goes under
  if (U.rise.x != 0. && (role == 13u || role == 14u || role == 1u || role == 2u)) { let l = select(0u, 1u, role == 14u || role == 2u); let i0 = l * U.nA; let seed = (m >> 4u) & 65535u; let H = homeAt(l, i0, seed); let s = seaTop(H.xz); let e = h3(vec3u(i, U.frame, 733u)) - .5;
    if (role > 12u) { if (!(U.rise.x < 0. && role == 13u) && (H.y > s + .5 || gap(H) < -2.) && r.x < 1. - exp(-U.step * abs(U.rise.x)) && fullAt(H) < 1.05) { let y = vec3f(H.x + e.x * 2.4, min(H.y, select(s + 1.5 + U.rise.y * (e.y + .5), 1e4, gap(H) < -2.)), H.z + e.z * 2.4); pos[i] = vec4f(y, U.rise.w); vel[i] = vec4f(homeV(l, i0, seed, H) + vec3f(0., U.rise.z, 0.), f32((l + 1u) | (seed << 4u))); tell(y.xz, 0., .06 / U.rest, .004); markAt(y); } return; }
    let s1 = seaTop(x.xz); if (H.y < s - 1.5 && x.y < s1 + 3. && gap(H) > 0. && gap(x) > -1.) { let hit = sat((length(V.xyz) - 25.) / 90.); tell(x.xz, 0., V.y * .05 / U.rest, hit * .05 + .004); if (V.y < -20. && r.y < U.sink.x * hit) { let a = r.z * 6.2831853; let up = -V.y * (.35 + .9 * (e.x + .5)) * U.sink.y; vel[i] = vec4f(V.x * .4 + cos(a) * U.sink.z * hit * (e.z + .6), up, V.z * .4 + sin(a) * U.sink.z * hit * (e.z + .6), f32(seed << 4u)); pos[i] = vec4f(x.x, max(x.y, s1 + 1.5), x.z, .8); } else { pos[i] = vec4f(-4000., -4000., -4000., 0.); vel[i] = vec4f(0., 0., 0., f32((13u + l) | (seed << 4u))); } return; } }
  var dead = (role == 0u && U.fade > 0. && r.z < 1. - exp(-U.step * U.fade)) || x.y < U.kill.x || distance(x, vec3f(256., 160., 256.)) > U.kill.z || (U.maw.w > 0. && r.z < .3 && distance(x, U.maw.xyz) < U.maw.w) || (U.maw.w < 0. && role == 0u && r.z < .3 * smoothstep(1., .6, distance(x, U.maw.xyz) / -U.maw.w) && fullAt(x) > .3);
  if (U.seaIn > 0. && x.y < U.seaY + 40. + U.swell.y * 1.2) { let d = seaF(x); if (d < 3. && d > -8. && gap(x) > .5) { let vol = 1. / (4. * U.rest); let hit = sat((length(V.xyz) - 8.) / 60.); if (role == 0u) { if (d < 2. && r.y < 1. - exp(-U.step * U.kill.y)) { dead = true; tell(x.xz, vol * U.kill.w, V.y * vol * .30, hit * .09 + .012); } } else { tell(x.xz, 0., V.y * vol * .02, hit * .010 + select(0., .0015, r.z < .035)); } } }
  if (dead && role == 0u) { pos[i] = vec4f(-4000., -4000., -4000., 0.); vel[i] = vec4f(0., 0., 0., f32(select(15u, select(13u, 14u, U.sink.w > 0.), f32((m >> 4u) & 63u) < abs(U.sink.w) * 64.) | (m & 0xffff0u))); } }`);

    // hand out the shares of a form: three sorted cuts (height, side, depth), each turned into a running total
    const CDF = /* wgsl */`
fn cdf(o: u32, n: u32, t: f32) -> f32 { let x = clamp(t, 0., .99999) * f32(n); let b = u32(x); return mix(f32(atomicLoad(&krh[o + b])), f32(atomicLoad(&krh[o + b + 1u])), fract(x)) / max(f32(atomicLoad(&krh[o + n])), 1.); }
fn put(x: vec3f) -> vec3f { return (x - U.krLo) / U.krSz; }
fn slab(p: vec3f) -> u32 { return min(u32(cdf(0u, 1024u, p.y) * 64.), 63u); } fn col(p: vec3f, s: u32) -> u32 { return min(u32(cdf(${O2}u + s * 257u, 256u, p.x) * 32.), 31u); } fn row(p: vec3f, s: u32, c: u32) -> u32 { return min(u32(cdf(${O3}u + (s * 32u + c) * 65u, 64u, p.z) * 32.), 31u); }
fn bin(t: f32, n: u32) -> u32 { return u32(clamp(t, 0., .99999) * f32(n)); }
`;
    K.k0 = g.kernel('carry', ['krh:rw'], `@compute @workgroup_size(64) fn main(@builtin(global_invocation_id) g: vec3u) { if (g.x < ${KR}u) { atomicStore(&krh[g.x], 0u); } }`);
    ['krh[bin(p.y, 1024u)]', `krh[${O2}u + s * 257u + bin(p.x, 256u)]`, `krh[${O3}u + (s * 32u + c) * 65u + bin(p.z, 64u)]`].forEach((at, i) => K['kc' + i] = g.kernel('carry', ['pos', 'vel', 'krh:rw'], C + CDF + `@compute @workgroup_size(64) fn main(@builtin(global_invocation_id) g: vec3u) { if (g.x >= U.n || ((U.krRole >> (u32(vel[g.x].w) & 15u)) & 1u) == 0u) { return; } let p = put(pos[g.x].xyz); ${i ? 'let s = slab(p);' : ''} ${i > 1 ? 'let c = col(p, s);' : ''} atomicAdd(&${at}, 1u); }`));
    [[0, 1024], [O2, 256], [O3, 64]].forEach(([o, n], i) => K['kp' + i] = g.kernel('carry', ['krh:rw'], `@compute @workgroup_size(1) fn main(@builtin(workgroup_id) w: vec3u) { let o = ${o}u + w.x * ${n + 1}u; var a = 0u; for (var k = 0u; k <= ${n}u; k++) { let v = atomicLoad(&krh[o + k]); atomicStore(&krh[o + k], a); a += v; } }`));
    K.kw = g.kernel('carry', ['pos', 'vel:rw', 'krh:rw'], C + CDF + `@compute @workgroup_size(64) fn main(@builtin(global_invocation_id) g: vec3u) { if (g.x >= U.n) { return; } let r = u32(vel[g.x].w) & 15u; if (((U.krRole >> r) & 1u) == 0u) { return; } let p = put(pos[g.x].xyz); let s = slab(p); let c = col(p, s); vel[g.x].w = f32(r | ((s * 1024u + c * 32u + row(p, s, c)) << 4u)); }`);
    // fill a form with still water at once, straight from its shares
    K.pour = g.kernel('pour', ['pos:rw', 'vel:rw', 'aff:rw', 'prims', 'homes'], C + HOME + /* wgsl */`@compute @workgroup_size(64) fn main(@builtin(global_invocation_id) g: vec3u) { let i = g.x; if (i >= U.n) { return; } let l = u32(U.pour.x); let r = h3(vec3u(i, 3u, 77u)); let seed = i & 65535u; if (l == 7u) { if (f32(i) < U.pour.y) { return; } if (h3(vec3u(i, 9u, 5u)).y > U.pourK) { pos[i] = vec4f(-4000., -4000., -4000., 0.); vel[i] = vec4f(0., 0., 0., f32(14u | (seed << 4u))); return; } let c = r.x * 2. - 1.; let w = sqrt(max(0., 1. - c * c)); let a = r.y * 6.2831853; let u = vec3f(w * cos(a), c, w * sin(a)); let q = U.pourC.x; let d = pow(mix(q * q * q, U.pourB.w * U.pourB.w * U.pourB.w, r.z), .3333333); let y = U.pourB.xyz + u * d; pos[i] = vec4f(y, U.pour.z); vel[i] = vec4f(cross(vec3f(0., U.pourC.y, 0.), u * d) + u * min(U.pourC.z * (d / U.pourB.w) * exp(U.pourC.w * (.55 * bump(u * 1.5 + 3.) + bump(u * 3.7 + 7.))), 230.), f32(u32(U.pour.w) | (seed << 4u))); for (var k = 0u; k < 5u; k++) { aff[i * 5u + k] = 0u; } return; } if (l > 1u) { let j = f32(i); if (j < U.pour.y) { return; } pos[i] = vec4f(-4000., -4000., -4000., 0.); vel[i] = vec4f(0., 0., 0., f32(select(select(15u, 14u, j < U.pour.w), 13u, j < U.pour.z) | (seed << 4u))); return; } let ct = r.x * 2. - 1.; let st = sqrt(max(0., 1. - ct * ct)); let ph = r.y * 6.2831853; let e = vec3f(st * cos(ph), ct, st * sin(ph)) * pow(r.z, .3333) * U.pour.y; pos[i] = vec4f(homeAt(l, select(0u, U.nA, l == 1u), seed) + e, U.pour.z); vel[i] = vec4f(0., 0., 0., f32(u32(U.pour.w) | (seed << 4u))); for (var k = 0u; k < 5u; k++) { aff[i * 5u + k] = 0u; } }`);

    // now and then, put particles back in memory order (it keeps the grid passes fast)
    K.cz = g.kernel('sort', ['cnt:rw'], `@compute @workgroup_size(256) fn main(@builtin(global_invocation_id) g: vec3u) { atomicStore(&cnt[g.x], 0u); }`);
    const KEY = `fn key(i: u32, x: vec3f) -> u32 { let b = vec3i(floor(x / 8.)); let mi = bidx(b); var q = 0u; if (mi >= 0) { q = map[mi]; } if (q == 0u) { return i & 511u; } return q * 512u + loc(vec3i(floor(x))); }`;
    K.sc = g.kernel('sort', ['pos', 'map', 'cnt:rw'], C + KEY + `@compute @workgroup_size(64) fn main(@builtin(global_invocation_id) g: vec3u) { if (g.x < U.n) { atomicAdd(&cnt[key(g.x, pos[g.x].xyz)], 1u); } }`);
    K.sb = g.kernel('sort', ['cnt:rw', 'off:rw', 'tot:rw'], /* wgsl */`
var<workgroup> s: array<u32, 64>; var<workgroup> t: array<u32, 64>;
@compute @workgroup_size(64) fn main(@builtin(workgroup_id) w: vec3u, @builtin(local_invocation_index) li: u32) { let b = (w.x * 512u) + li * 8u; var a = 0u; var v: array<u32, 8>; for (var k = 0u; k < 8u; k++) { v[k] = a; a += atomicLoad(&cnt[b + k]); atomicStore(&cnt[b + k], 0u); } s[li] = a; workgroupBarrier(); var p = 0u; for (var k = 0u; k < li; k++) { p += s[k]; } for (var k = 0u; k < 8u; k++) { off[b + k] = p + v[k]; } if (li == 63u) { tot[w.x] = p + a; } }`);
    K.s1 = g.kernel('sort', ['tot', 'blk:rw', 'args'], `@compute @workgroup_size(64) fn main(@builtin(global_invocation_id) g: vec3u) { if (g.x >= 256u) { return; } var a = 0u; let n = args[7] + 1u; for (var k = g.x * 64u; k < min(n, g.x * 64u + 64u); k++) { a += tot[k]; } blk[g.x] = a; }`);
    K.s2 = g.kernel('sort', ['blk:rw'], `@compute @workgroup_size(1) fn main() { var a = 0u; for (var k = 0u; k < 256u; k++) { let v = blk[k]; blk[k] = a; a += v; } }`);
    K.s3 = g.kernel('sort', ['tot:rw', 'blk', 'args'], `@compute @workgroup_size(64) fn main(@builtin(global_invocation_id) g: vec3u) { if (g.x >= 256u) { return; } var a = blk[g.x]; let n = args[7] + 1u; for (var k = g.x * 64u; k < min(n, g.x * 64u + 64u); k++) { let v = tot[k]; tot[k] = a; a += v; } }`);
    K.sm = g.kernel('sort', ['pos', 'vel', 'aff', 'pos2:rw', 'vel2:rw', 'aff2:rw', 'map', 'cnt:rw', 'off', 'tot'], C + KEY + /* wgsl */`
@compute @workgroup_size(64) fn main(@builtin(global_invocation_id) g: vec3u) { let i = g.x; if (i >= U.n) { return; } let p = pos[i]; let k = key(i, p.xyz); let d = tot[k / 512u] + off[k] + atomicAdd(&cnt[k], 1u); if (d >= U.n) { return; } pos2[d] = p; vel2[d] = vel[i]; for (var j = 0u; j < 5u; j++) { aff2[d * 5u + j] = aff[i * 5u + j]; } }`);
  }

  /** Put water somewhere. p: Float32Array xyzw (w = foam), v: Float32Array xyz + role code. */
  seed(p, v) { const n = p.length / 4; if (n > this.maxN) throw new Error('too much water'); this.n = n; this.gpu.write('pos', p); this.gpu.write('vel', v); { const a = new Uint32Array(n * 5); for (let i = 4; i < a.length; i += 5) a[i] = 0x3c000000; this.gpu.write('aff', a); /* nobody is a lonely drop before the first step has looked */ } this.gpu.write('mark', new Uint32Array(NVB)); this.gpu.write('map', new Uint32Array(NVB)); this.fresh = true; }
  groups() { return Math.ceil(this.n / 64); }
  /** Fill list 0 (body) or 1 (shape) with n particles at rest. Its prims and homes must be on the GPU already. */
  pour(n, role, list = 0, foam = 0) { this.n = n; this.gpu.U.set('pour', [list, 1.15, foam, role]); this.poured = true; this.gpu.write('mark', new Uint32Array(NVB)); this.gpu.write('map', new Uint32Array(NVB)); this.fresh = true; }
  /** Hold water back, out of sight: a for the body and b for the sculptures wait until their places rise out of the sea,
      the rest waits to be born by a spring. The first `from` particles are left alone. */
  park(a, b = 0, rest = 0, from = 0) { this.n = from + a + b + rest; this.gpu.U.set('pour', [9, from, from + a, from + a + b]); this.poured = true; this.gpu.write('mark', new Uint32Array(NVB)); this.gpu.write('map', new Uint32Array(NVB)); this.fresh = true; }
  /** Wrap water round a ball: [x, y, z, inner radius, outer radius], n particles after the first `from`, turning at `spin`, flying out at `out`, more or less so by exp(`rough`). `keep`: the share that is there now; the rest waits for a sculpture. */
  shell([x, y, z, r0, r1], from, n, spin = 0, role = 0, foam = 0, out = 0, rough = 0, keep = 1) { this.n = from + n; this.gpu.U.assign({ pour: [7, from, foam, role], pourB: [x, y, z, r1], pourC: [r0, spin, out, rough], pourK: keep }); this.poured = true; this.gpu.write('mark', new Uint32Array(NVB)); this.gpu.write('map', new Uint32Array(NVB)); this.fresh = true; }
  /** Give the loose water its shares of a form. roles: which particles take part; lo, size: a box around them. */
  carry(roles, lo, size) { this.gpu.U.assign({ krLo: lo, krSz: size, krRole: roles.reduce((a, r) => a | 1 << r, 0) }); this.moving = true; }

  /** Work out which bricks exist for the water as it stands. Runs before drawing. */
  prepare() {
    const g = this.gpu, k = this.k; g.swap('map', 'map0'); g.swap('prs', 'prs0');
    g.pass('bricks', () => {
      if (this.poured) { g.run(k.pour, this.groups()); this.poured = false; }
      if (this.fresh) { g.run(k.mark, this.groups()); this.fresh = false; }
      if (this.emitN || !this.tried) { this.tried = true; g.run(k.emit, Math.max(1, Math.ceil((this.emitN || 0) / 64))); } // once without any water, before it is needed
      g.run(k.alloc, NVB / 64); g.run(k.args, 1); g.indirect(k.nbrs, 'args', 16);
    });
    if (this.tick % this.sortEvery === 0 && this.n) {
      g.pass('sort', () => { g.indirect(k.cz, 'args', 48); g.run(k.sc, this.groups()); g.indirect(k.sb, 'args', 32); g.run(k.s1, 4); g.run(k.s2, 1); g.run(k.s3, 4); g.run(k.sm, this.groups()); });
      g.swap('pos', 'pos2'); g.swap('vel', 'vel2'); g.swap('aff', 'aff2');
    }
    this.tick++;
  }
  /** Physics without a picture, to let freshly poured water settle. */
  settle(dt, opts) { const g = this.gpu; g.U.assign({ dt, step: dt, n: this.n, emitN: 0 }); g.U.upload(); g.begin(); this.prepare(); this.step(opts); g.end(); }
  /** One step of physics. */
  step({ body = false, shape = false, tension = false, fate = false, eddy = false } = {}) {
    const g = this.gpu, k = this.k; if (this.moving) { this.moving = false; g.pass('carry', () => { g.run(k.k0, KR / 64); g.run(k.kc0, this.groups()); g.run(k.kp0, 1); g.run(k.kc1, this.groups()); g.run(k.kp1, 64); g.run(k.kc2, this.groups()); g.run(k.kp2, 2048); g.run(k.kw, this.groups()); }); }
    g.pass('clear', () => g.indirect(k.clear, 'args', 0));
    if (body || shape) g.pass('forms', () => { if (body) g.indirect(k.formA, 'args', 16); if (shape) g.indirect(k.formB, 'args', 16); });
    g.pass('p2g', () => g.run(k.p2g, this.groups()));
    g.pass('grid', () => { g.indirect(k.norm, 'args', 0); if (tension) { g.indirect(k.curv, 'args', 0); g.indirect(k.pull, 'args', 0); } if (eddy) { g.indirect(k.curl, 'args', 0); g.indirect(k.eddy, 'args', 0); } if (body || shape) g.indirect(k.wall, 'args', 0); g.indirect(k.div, 'args', 0); });
    g.pass('pressure', () => { for (let i = 0; i < this.iters; i++) { g.indirect(k.prs0, 'args', 16); g.indirect(k.prs1, 'args', 16); } });
    g.pass('grid', () => { g.indirect(k.proj, 'args', 0); g.indirect(k.ext0, 'args', 0); g.indirect(k.ext1, 'args', 0); });
    g.pass('g2p', () => g.run(k.g2p, this.groups())); if (fate) g.pass('fate', () => g.run(k.fate, this.groups())); if (this.tick % 5 === 0 && (body || shape)) { g.pass('sense', () => { g.run(k.census, Math.ceil(this.n / 256)); g.run(k.sense, 16, 10, 16); }); this.ask = true; }
  }
}
