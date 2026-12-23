// Turns the particles into a surface that light can be traced through: a density atlas (1.5 voxels per grid cell,
// only where there is water), a skip map for empty space, and a coarse volume that knows how much water the sun has crossed.
import { COMMON, PRIM, VB, NVB } from './sim.js'; import { SEA } from './sea.js'; import { HAND, TEAR } from './hand.js';
export const RV = 12, SLOT = 16, SX = 32, SY = 16;
export const ATLAS = maxB => [SX * SLOT, SY * SLOT, Math.ceil(maxB / (SX * SY)) * SLOT];
export const LV = VB.map(v => v * 2);
export const SOFT = maxB => [64 * 8, 16 * 8, Math.ceil(maxB / 1024) * 8];

/** Sampling functions for anything that wants to read the water. Needs atlas, soft, volB, lin and bvh bound. */
export const READ = maxB => /* wgsl */`
const ATL = vec3f(${ATLAS(maxB).map(v => v + '.').join(',')});
fn slot(q: u32) -> vec3f { return vec3f(f32(q % ${SX}u), f32((q / ${SX}u) % ${SY}u), f32(q / ${SX * SY}u)) * ${SLOT}. + 2.; }
fn wet(p: vec3f) -> vec2f { let b = floor(p / 8.); let i = bidx(vec3i(b)); if (i < 0) { return vec2f(0.); } let w = bvh[i]; let q = w & 0xffffu; if (q == 0u) { return vec2f(0.); } return textureSampleLevel(atlas, lin, (slot(q) + (p - b * 8.) * 1.5) / ATL, 0.).rg; }
// which way the skin faces, and how much air the water has in it there
fn grad(p: vec3f) -> vec4f { let b = floor(p / 8.); let i = bidx(vec3i(b)); if (i < 0) { return vec4f(0., 1., 0., 0.); } let q = bvh[i] & 0xffffu; if (q == 0u) { return vec4f(0., 1., 0., 0.); } let c = slot(q) + (p - b * 8.) * 1.5; let e = 1.35; var g = vec3f(0.); var m = vec2f(0.);
  for (var a = 0; a < 3; a++) { var o = vec3f(0.); o[a] = e; let u = textureSampleLevel(atlas, lin, (c + o) / ATL, 0.).rg; let v = textureSampleLevel(atlas, lin, (c - o) / ATL, 0.).rg; g[a] = v.x - u.x; m += u + v; } return vec4f(g / max(length(g), 1e-5), m.y / max(m.x, .05)); }
const SFT = vec3f(${SOFT(maxB).map(v => v + '.').join(',')});
fn calm(p: vec3f, f4: vec4f) -> vec3f { let n = f4.xyz; if (U.calm <= 0.) { return n; } let b = floor(p / 8.); let i = bidx(vec3i(b)); if (i < 0) { return n; } let q = bvh[i] & 0xffffu; if (q == 0u) { return n; } let c = vec3f(f32(q % 64u), f32((q / 64u) % 16u), f32(q / 1024u)) * 8. + 2. + (p - b * 8.) * .5;
  let t = c - .5; let f = fract(t); let k = floor(t); let w0 = (1. - f) * (1. - f) * (1. - f) / 6.; let w3 = f * f * f / 6.; let w1 = 2. / 3. - .5 * f * f * (2. - f); let w2 = 1. - w0 - w1 - w3; let g0 = w0 + w1; let g1 = w2 + w3; let a = k - .5 + w1 / g0; let e = k + 1.5 + w3 / g1; var g = vec4f(0.);
  for (var j = 0; j < 8; j++) { let o = vec3f(vec3i(j & 1, (j >> 1u) & 1, j >> 2u)); let w = mix(g0, g1, o); g += w.x * w.y * w.z * textureSampleLevel(soft, lin, mix(a, e, o) / SFT, 0.); }
  let l = length(g.xyz); let m = -g.xyz / max(l, 1e-5); let k2 = smoothstep(mix(.72, -.1, U.still), mix(.93, .5, U.still), dot(m, n)) * smoothstep(.02, .06, l) * U.calm * (1. - .9 * min(U.lace, 1.) * smoothstep(.25, .7, f4.w)); return normalize(mix(n, m, k2)); }
// the water's own velocity, smoothed over two cells
fn flowAt(p: vec3f) -> vec3f { let b = floor(p / 8.); let i = bidx(vec3i(b)); if (i < 0) { return vec3f(0.); } let q = bvh[i] & 0xffffu; if (q == 0u) { return vec3f(0.); } let c = vec3f(f32(q % 64u), f32((q / 64u) % 16u), f32(q / 1024u)) * 8. + 2. + (p - b * 8.) * .5; return textureSampleLevel(flowt, lin, c / SFT, 0.).xyz; }
// ripples finer than the grid: noise carried by that velocity and drawn out along it, two overlapping copies taking turns
fn micro(p: vec3f, foot: f32) -> vec4f { let v = flowAt(p); let sp = length(v); let u = v / max(sp, 1.); let L = U.streak.x * sat(sp * .045) / U.rippleScale; let P = .8; let f1 = 1. / (1. + pow(foot * U.rippleScale * .45, 2.)); let f2 = 1. / (1. + pow(foot * U.rippleScale * 1.6, 2.)); var s = vec4f(0.); for (var k = 0; k < 2; k++) { let ph = fract(U.time / P + .5 * f32(k) + .13); let w = 1. - abs(2. * ph - 1.); let q0 = p - v * (ph - .5) * P + f32(k) * 23.7;
    for (var i = -2; i < 3; i++) { let q = q0 + u * f32(i) * L; let a = textureSampleLevel(nz, wrap, q * U.rippleScale / 64., 0.); let b = textureSampleLevel(nz, wrap, q.zxy * U.rippleScale * 3.7 / 64. + .37, 0.); s += w * (.30 - .05 * f32(i * i)) * (a * f1 + vec4f(b.yzx, b.w) * .6 * f2); } } return s * (1. + .8 * sat(sp * .045)); }
fn lit(p: vec3f) -> vec4f { return textureSampleLevel(volB, lin, p / DOM, 0.); }
// next crossing of the water's surface along a ray, or -1. Empty space is passed over in long strides, then brick by brick,
// then by eighths of a brick; only where there is a surface nearby is the water itself looked at. q: which brick a point on a border
// belongs to is decided by the way the ray is going, or a ray that runs almost along the border is rounded back onto it for ever
fn march(ro: vec3f, rd0: vec3f, t0: f32, tmax: f32, ins: bool) -> f32 {
  let rd = select(rd0, vec3f(1e-5), abs(rd0) < vec3f(1e-5)); let inv = 1. / rd; let a = -ro * inv; let c = (DOM - ro) * inv; let mn = min(a, c); let mx = max(a, c); var t = max(t0, max(mn.x, max(mn.y, mn.z)) + 2e-3); let te = min(tmax, min(mx.x, min(mx.y, mx.z)) - 2e-3); let up = step(vec3f(0.), rd); let du = rd * 1.5 / ATL;
  var tx = -1.; var tb = 0.; var u0 = vec3f(0.); var pv = 0.; var known = false;
  for (var s = 0; s < 300; s++) {
    if (t >= tx) { if (t >= te) { break; } let p = ro + rd * t; let q = p + (up - .5) * 4e-3; let b = floor(q / 8.); let bi = bidx(vec3i(b)); if (bi < 0) { break; } let w = bvh[bi]; let st = (w >> 16u) & 3u;
      if (st == 0u) { if (ins) { return t; } let d = f32((w >> 20u) & 15u) - 1.; let e = ((b + up + (up * 2. - 1.) * max(d, 0.)) * 8. - ro) * inv; t = min(e.x, min(e.y, e.z)) + 2e-3; known = false; continue; }
      if (st == 2u) { if (!ins) { return t; } let e = ((b + up) * 8. - ro) * inv; t = min(e.x, min(e.y, e.z)) + 2e-3; known = false; continue; }
      let o = clamp(floor((q - b * 8.) * .25), vec3f(0.), vec3f(1.)); let e = (b * 8. + (o + up) * 4. - ro) * inv; let tn = max(min(e.x, min(e.y, e.z)), t) + 2e-3;
      if (((w >> (24u + u32(o.x + 2. * o.y + 4. * o.z))) & 1u) == 0u) { if (ins) { return t; } t = tn; known = false; continue; }
      u0 = (slot(w & 0xffffu) + (p - b * 8.) * 1.5) / ATL; tb = t; tx = min(tn, te); if (!known) { pv = textureSampleLevel(atlas, lin, u0, 0.).r - U.iso; if ((pv > 0.) != ins) { return t; } known = true; } }
    let h = max(min(.42 + 1.1 * abs(pv), tx - t), 1e-3); let v = textureSampleLevel(atlas, lin, u0 + du * (t + h - tb), 0.).r - U.iso;
    if ((v > 0.) != ins) { var lo = t; var hi = t + h; var a0 = pv; var b0 = v; for (var r = 0; r < 2; r++) { let m = lo + (hi - lo) * clamp(a0 / (a0 - b0), .08, .92); let f = textureSampleLevel(atlas, lin, u0 + du * (m - tb), 0.).r - U.iso; if ((f > 0.) == ins) { lo = m; a0 = f; } else { hi = m; b0 = f; } } return lo + (hi - lo) * clamp(a0 / (a0 - b0), 0., 1.); }
    pv = v; t += h; }
  return -1.; }
`;

export class Surface {
  constructor(gpu, sim) {
    this.gpu = gpu; this.sim = sim; this.blur = 2; this.soften = 1; const g = gpu, B = sim.maxB, C = COMMON(B) + PRIM, k = this.k = {}, N = RV ** 3;
    const fmt = g.device.features.has('texture-formats-tier1') ? 'rg16float' : 'rgba16float'; this.fmt = fmt;
    if (!g.res.nz) g.texture('nz', { size: [64, 64, 64], format: 'rgba16float', dim: '3d' }); g.buffer('raw', B * N * 4, 'array<atomic<u32>>'); g.buffer('den', B * N * 4, 'array<u32>'); g.buffer('den2', B * N * 4, 'array<u32>'); g.buffer('bmm', B * 8 * 4, 'array<u32>'); g.buffer('bvh', NVB * 4, 'array<u32>'); g.buffer('bvh1', NVB * 4, 'array<u32>');
    g.texture('atlas', { size: ATLAS(B), format: fmt, dim: '3d' }); g.texture('soft', { size: SOFT(B), format: 'rgba16float', dim: '3d' }); g.buffer('sf', B * 64 * 4, 'array<f32>'); g.buffer('sf2', B * 64 * 4, 'array<f32>'); g.texture('flowt', { size: SOFT(B), format: 'rgba16float', dim: '3d' }); g.texture('volA', { size: LV, format: 'rgba16float', dim: '3d' }); g.texture('volB', { size: LV, format: 'rgba16float', dim: '3d' });
    const RID = /* wgsl */`fn rid(q: u32, v: vec3i) -> u32 { let o = vec3i(v >= vec3i(${RV})) - vec3i(v < vec3i(0)); let l = v - o * ${RV}; var n = q; if (any(o != vec3i(0))) { n = nbr[q * 27u + u32((o.x + 1) + 3 * (o.y + 1) + 9 * (o.z + 1))]; } return n * ${N}u + u32(l.x + ${RV} * (l.y + ${RV} * l.z)); }\n`;
    k.wipe = g.kernel('wipe', ['raw:rw'], `@compute @workgroup_size(256) fn main(@builtin(workgroup_id) w: vec3u, @builtin(local_invocation_index) li: u32) { for (var i = li; i < ${N}u; i += 256u) { atomicStore(&raw[(w.x + 1u) * ${N}u + i], 0u); } }`);
    k.splat = g.kernel('splat', ['pos', 'vel', 'map', 'nbr', 'raw:rw'], C + RID + /* wgsl */`
@compute @workgroup_size(64) fn main(@builtin(global_invocation_id) gi: vec3u) { let i = gi.x; if (i >= U.n) { return; } let P = pos[i]; if (((u32(vel[i].w) >> 20u) & 3u) == 3u) { return; } let b = floor(P.xyz / 8.); let mi = bidx(vec3i(b)); if (mi < 0) { return; } let q = map[mi]; if (q == 0u) { return; }
  let g = (P.xyz - b * 8.) * 1.5; let i0 = floor(g); let f = g - i0 - .5; let w0 = .5 * (.5 - f) * (.5 - f); let w1 = .75 - f * f; let w2 = .5 * (.5 + f) * (.5 + f); let c = vec3i(i0); let air = P.w; let edge = any(c < vec3i(1)) || any(c > vec3i(${RV - 2}));
  for (var z = -1; z < 2; z++) { let wz = select(select(w2.z, w1.z, z == 0), w0.z, z < 0); for (var y = -1; y < 2; y++) { let wy = wz * select(select(w2.y, w1.y, y == 0), w0.y, y < 0); for (var x = -1; x < 2; x++) { let w = wy * select(select(w2.x, w1.x, x == 0), w0.x, x < 0) * 2048.; if (w < .5) { continue; }
    let v = c + vec3i(x, y, z); var id: u32; if (edge) { id = rid(q, v); if (id < ${N}u) { continue; } } else { id = q * ${N}u + u32(v.x + ${RV} * (v.y + ${RV} * v.z)); } atomicAdd(&raw[id], (u32(w) << 16u) | u32(w * air)); } } } }`);
    // smooth it brick by brick in shared memory: one pass is a [1 2 1] filter along each axis
    for (const [n, src, dst] of [['blur0', 'raw', 'den'], ['blur1', 'den', 'den2'], ['blur2', 'den2', 'den']]) k[n] = g.kernel('blur', [`src=${src}@array<u32>`, 'nbr', `dst=${dst}:rw`], C + RID + /* wgsl */`
var<workgroup> A: array<u32, 2744>; var<workgroup> Z: array<u32, 2744>;
fn ix(x: u32, y: u32, z: u32) -> u32 { return x + 14u * (y + 14u * z); }
fn tri(a: u32, b: u32, c: u32) -> u32 { return pack2x16float(.25 * unpack2x16float(a) + .5 * unpack2x16float(b) + .25 * unpack2x16float(c)); }
@compute @workgroup_size(14, 14, 4) fn main(@builtin(workgroup_id) w: vec3u, @builtin(local_invocation_id) l: vec3u) { let q = w.x + 1u; let x = l.x; let y = l.y;
  for (var z = l.z; z < 14u; z += 4u) { let i = rid(q, vec3i(i32(x), i32(y), i32(z)) - 1); var v = 0u; if (i >= ${N}u) { v = src[i]; ${src === 'raw' ? `v = pack2x16float(vec2f(f32(v >> 16u), f32(v & 0xffffu)) / (2048. * U.rest * ${(8 / RV) ** 3}));` : ''} } A[ix(x, y, z)] = v; }
  workgroupBarrier(); if (x > 0u && x < 13u) { for (var z = l.z; z < 14u; z += 4u) { Z[ix(x, y, z)] = tri(A[ix(x - 1u, y, z)], A[ix(x, y, z)], A[ix(x + 1u, y, z)]); } }
  workgroupBarrier(); if (x > 0u && x < 13u && y > 0u && y < 13u) { for (var z = l.z; z < 14u; z += 4u) { A[ix(x, y, z)] = tri(Z[ix(x, y - 1u, z)], Z[ix(x, y, z)], Z[ix(x, y + 1u, z)]); } }
  workgroupBarrier(); if (x > 0u && x < 13u && y > 0u && y < 13u) { for (var z = l.z; z < 13u; z += 4u) { if (z == 0u) { continue; } dst[q * ${N}u + (x - 1u) + ${RV}u * ((y - 1u) + ${RV}u * (z - 1u))] = tri(A[ix(x, y, z - 1u)], A[ix(x, y, z)], A[ix(x, y, z + 1u)]); } } }`);
    for (const [n, d] of [['carve0', 'den'], ['carve1', 'den2']]) k[n] = g.kernel('carve', ['list', 'prims', `den=${d}:rw`], C + HAND + /* wgsl */`
fn reach1(x: vec3f, h: vec4f, s: vec4f, o: vec2f) -> vec2f { let e = distance(x, s.xyz) / s.w; if (e > 1.) { return o; } let d = handAt(h, x).w; return vec2f(min(o.x, d), max(o.y, h.w * smoothstep(U.neat.x, U.neat.y, d) * smoothstep(1., .52, e))); }
@compute @workgroup_size(256) fn main(@builtin(workgroup_id) w: vec3u, @builtin(local_invocation_index) li: u32) { let q = w.x + 1u; let b = vec3f(bpos(list[q])) * 8.; let near = vec2<bool>(U.handR.w > 0. && distance(b + 4., U.graspR.xyz) < U.graspR.w + 7.5, U.handL.w > 0. && distance(b + 4., U.graspL.xyz) < U.graspL.w + 7.5); if (!any(near)) { return; }
  for (var i = li; i < ${N}u; i += 256u) { let j = q * ${N}u + i; let o = unpack2x16float(den[j]); if (o.x < .012 && U.whole <= 0.) { continue; } let x = b + (vec3f(f32(i % ${RV}u), f32((i / ${RV}u) % ${RV}u), f32(i / ${RV * RV}u)) + .5) / 1.5; var m = vec2f(1e3, 0.); if (near.x) { m = reach1(x, U.handR, U.graspR, m); } if (near.y) { m = reach1(x, U.handL, U.graspL, m); } if (m.y <= 0.) { continue; } let r = mix(o.x, clamp(U.iso - m.x * .34, 0., 1.05), m.y * max(smoothstep(.02, .14, o.x), U.whole * smoothstep(2.4, 1.2, m.x))); den[j] = pack2x16float(vec2f(r, min(o.y, r))); } }`);
    // on the cheek the tear and the skin run into each other; once it has let go there is nothing round it but itself
    for (const [n, d] of [['weep0', 'den'], ['weep1', 'den2']]) k[n] = g.kernel('weep', ['list', `den=${d}:rw`], C + TEAR + /* wgsl */`
@compute @workgroup_size(256) fn main(@builtin(workgroup_id) w: vec3u, @builtin(local_invocation_index) li: u32) { let q = w.x + 1u; let b = vec3f(bpos(list[q])) * 8.; if (tearAt(b + 4.).w > 14.) { return; }
  for (var i = li; i < ${N}u; i += 256u) { let j = q * ${N}u + i; let d = tearAt(b + (vec3f(f32(i % ${RV}u), f32((i / ${RV}u) % ${RV}u), f32(i / ${RV * RV}u)) + .5) / 1.5).w; if (d > 6.) { continue; } let o = unpack2x16float(den[j]); var r = o.x; if (U.weep > 1.5) { r = mix(o.x, clamp(U.iso - d * .34, 0., 1.05), smoothstep(6., 4., d)); } else if (d < 3.) { let f = clamp((U.iso - o.x) / .34, -3., 4.); let h = max(1.2 - abs(f - d), 0.) / 1.2; r = max(o.x, clamp(U.iso - (min(f, d) - h * h * .30) * .34, 0., 1.05)); } den[j] = pack2x16float(vec2f(r, min(o.y, r))); } }`);
    for (const [n, src] of [['resolve0', 'den'], ['resolve1', 'den2']]) k[n] = g.kernel('resolve', [`src=${src}`, 'nbr', 'atlas:s', 'bmm:rw', 'list', 'flowt:t', 'nz:t', 'lin:p', 'wrap:p'], C + RID + /* wgsl */`
fn torn(q: u32, t: vec3f) -> f32 { let x = (t - 1.5) / 1.5; let p = vec3f(bpos(list[q])) * 8. + x; let c = vec3f(f32(q % 64u), f32((q / 64u) % 16u), f32(q / 1024u)) * 8. + 2. + x * .5; let v = textureSampleLevel(flowt, lin, c / vec3f(${SOFT(B).map(v => v + '.').join(',')}), 0.).xyz; let P = .7; var s = 0.;
  for (var k = 0; k < 2; k++) { let ph = fract(U.time / P + .5 * f32(k)); let y = p - v * (ph - .5) * P + f32(k) * 19.3; s += (1. - abs(2. * ph - 1.)) * textureSampleLevel(nz, wrap, y * 2.1 / 64., 0.).w; } return s; }
var<workgroup> hi: atomic<i32>; var<workgroup> lo: atomic<i32>;
@compute @workgroup_size(8, 8, 8) fn main(@builtin(workgroup_id) w: vec3u, @builtin(local_invocation_id) l: vec3u, @builtin(local_invocation_index) li: u32) { let q = w.x + 1u; let oc = w.y; let t = l + vec3u(oc & 1u, (oc >> 1u) & 1u, oc >> 2u) * 8u; let i = rid(q, vec3i(t) - 2);
  if (li == 0u) { atomicStore(&hi, 0); atomicStore(&lo, 1000000); } workgroupBarrier(); var c = vec2f(0.); if (i >= ${N}u) { c = unpack2x16float(src[i]); }
  if (U.lace > 0. && c.x > .10 && c.x < 1.6 && c.y > c.x * .22) { let air = smoothstep(.22, .75, c.y / c.x); let s = abs(torn(q, vec3f(t))); let hole = smoothstep(.05, .34, s); c = vec2f(max(c.x - air * U.lace * hole * .55, c.x * .25), c.y * mix(1., 1.45 - .95 * hole, air * U.lace)); }
  textureStore(atlas, vec3u(q % ${SX}u, (q / ${SX}u) % ${SY}u, q / ${SX * SY}u) * ${SLOT}u + t, vec4f(c, 0., 0.)); let ci = i32(min(c.x, 8.) * 4096.); atomicMax(&hi, ci); atomicMin(&lo, ci); workgroupBarrier();
  if (li == 0u) { bmm[q * 8u + oc] = pack2x16unorm(vec2f(f32(atomicLoad(&lo)), f32(atomicLoad(&hi))) / 32768.); } }`);
    // a second, coarse and heavily smoothed copy that only answers "which way does calm water face?"
    const SID = `fn sid(q: u32, v: vec3i) -> u32 { let o = vec3i(v >= vec3i(4)) - vec3i(v < vec3i(0)); let l = v - o * 4; var n = q; if (any(o != vec3i(0))) { n = nbr[q * 27u + u32((o.x + 1) + 3 * (o.y + 1) + 9 * (o.z + 1))]; } return n * 64u + u32(l.x + 4 * (l.y + 4 * l.z)); }\n`;
    for (const [n, src] of [['half0', 'den'], ['half1', 'den2']]) k[n] = g.kernel('half', [`src=${src}`, 'sf:rw'], C + /* wgsl */`
@compute @workgroup_size(64) fn main(@builtin(workgroup_id) w: vec3u, @builtin(local_invocation_index) i: u32) { let q = w.x + 1u; let o = vec3u(i & 3u, (i >> 2u) & 3u, i >> 4u) * 3u; var s = 0.; for (var k = 0u; k < 27u; k++) { let v = o + vec3u(k % 3u, (k / 3u) % 3u, k / 9u); s += min(unpack2x16float(src[q * ${N}u + v.x + ${RV}u * (v.y + ${RV}u * v.z)]).x, 1.1); } sf[q * 64u + i] = s / 27.; }`);
    for (const [n, a, b] of [['soft0', 'sf', 'sf2'], ['soft1', 'sf2', 'sf']]) k[n] = g.kernel('soften', [`src=${a}`, 'nbr', `dst=${b}:rw`], C + SID + /* wgsl */`
var<workgroup> A: array<f32, 512>; var<workgroup> Z: array<f32, 512>;
fn w5(k: u32) -> f32 { return array<f32, 5>(.0625, .25, .375, .25, .0625)[k]; }
@compute @workgroup_size(8, 8, 8) fn main(@builtin(workgroup_id) w: vec3u, @builtin(local_invocation_id) l: vec3u, @builtin(local_invocation_index) i: u32) { let q = w.x + 1u; let j = sid(q, vec3i(l) - 2); A[i] = select(0., src[j], j >= 64u); let ok = (l >= vec3u(2u)) & (l < vec3u(6u));
  workgroupBarrier(); if (ok.x) { var s = 0.; for (var k = 0u; k < 5u; k++) { s += w5(k) * A[i + k - 2u]; } Z[i] = s; } workgroupBarrier(); if (ok.x && ok.y) { var s = 0.; for (var k = 0u; k < 5u; k++) { s += w5(k) * Z[i + 8u * k - 16u]; } A[i] = s; } workgroupBarrier(); if (all(ok)) { var s = 0.; for (var k = 0u; k < 5u; k++) { s += w5(k) * A[i + 64u * k - 128u]; } let c = l - 2u; dst[q * 64u + c.x + 4u * (c.y + 4u * c.z)] = s; } }`);
    k.softw = g.kernel('softw', ['sf', 'nbr', 'soft:s'], C + SID + /* wgsl */`
fn at(q: u32, v: vec3i) -> f32 { let j = sid(q, v); return select(0., sf[j], j >= 64u); }
@compute @workgroup_size(8, 8, 8) fn main(@builtin(workgroup_id) w: vec3u, @builtin(local_invocation_id) l: vec3u) { let q = w.x + 1u; let v = vec3i(l) - 2; let g = vec3f(at(q, v + vec3i(1, 0, 0)) - at(q, v - vec3i(1, 0, 0)), at(q, v + vec3i(0, 1, 0)) - at(q, v - vec3i(0, 1, 0)), at(q, v + vec3i(0, 0, 1)) - at(q, v - vec3i(0, 0, 1))); textureStore(soft, vec3u(q % 64u, (q / 64u) % 16u, q / 1024u) * 8u + l, vec4f(g, at(q, v))); }`);
    // the speeds were worked out in the last step, when the bricks still had their old numbers (map0). A brick that was not there yet borrows from its neighbours
    k.flow = g.kernel('flow', ['gvel', 'list', 'map0', 'flowt:s'], C + /* wgsl */`
fn vel(c: vec3i) -> vec4f { let i = bidx(vec3i(c.x >> 3u, c.y >> 3u, c.z >> 3u)); if (i < 0) { return vec4f(0.); } let b = map0[i] * 3u; if (b == 0u) { return vec4f(0.); } let l = loc(c); return vec4f(gvel[b * 512u + l], gvel[(b + 1u) * 512u + l], gvel[(b + 2u) * 512u + l], 1.); }
@compute @workgroup_size(8, 8, 8) fn main(@builtin(workgroup_id) w: vec3u, @builtin(local_invocation_id) l: vec3u) { let q = w.x + 1u; let c = bpos(list[q]) * 8 + (vec3i(l) - 2) * 2; let v = vel(c) + vel(c + 1) + vel(c + vec3i(1, 0, 0)) + vel(c + vec3i(0, 1, 1)); textureStore(flowt, vec3u(q % 64u, (q / 64u) % 16u, q / 1024u) * 8u + l, vec4f(v.xyz / max(v.w, 1.), 0.)); }`);
    k.info = g.kernel('info', ['map', 'bmm', 'bvh:rw'], C + /* wgsl */`
@compute @workgroup_size(64) fn main(@builtin(global_invocation_id) g: vec3u) { let i = g.x; if (i >= ${NVB}u) { return; } let q = map[i]; if (q == 0u) { bvh[i] = 15u << 20u; return; } var a = vec2f(9., 0.); var hi: array<f32, 8>; for (var k = 0u; k < 8u; k++) { let m = unpack2x16unorm(bmm[q * 8u + k]) * 8.; hi[k] = m.y; a = vec2f(min(a.x, m.x), max(a.y, m.y)); }
  var full = 0u; for (var k = 0u; k < 8u; k++) { if (hi[k] >= U.iso * .985 || max(hi[k ^ 1u], max(hi[k ^ 2u], hi[k ^ 4u])) > U.iso * 1.9) { full |= 1u << k; } }
  var st = 1u; if (a.y < U.iso * .985) { st = 0u; } else if (a.x > U.iso * 1.015) { st = 2u; } bvh[i] = q | (st << 16u) | (select(0u, 15u, st == 0u) << 20u) | (full << 24u); }`);
    for (const [n, a, b, ax] of [['dx', 'bvh', 'bvh1', 0], ['dy', 'bvh1', 'bvh', 1], ['dz', 'bvh', 'bvh1', 2]]) k[n] = g.kernel('reach', [`src=${a}`, `dst=${b}:rw`], C + /* wgsl */`
@compute @workgroup_size(64) fn main(@builtin(global_invocation_id) g: vec3u) { let i = g.x; if (i >= ${NVB}u) { return; } let w = src[i]; let b = bpos(i); var d = (w >> 20u) & 15u; for (var k = 1; k < 9; k++) { if (u32(k) >= d) { break; } for (var s = -1; s < 2; s += 2) { var o = b; o[${ax}] += k * s; let j = bidx(o); if (j >= 0) { d = min(d, max(u32(k), (src[j] >> 20u) & 15u)); } } } ${ax === 2 ? 'd = min(d, 9u); ' : ''}dst[i] = (w & 0xff0fffffu) | (d << 20u); }`);
    // how much water there is, coarsely, and how much of it lies between here and the sun
    k.coarse = g.kernel('coarse', ['raw@array<u32>', 'map', 'volA:s'], C + /* wgsl */`
@compute @workgroup_size(4, 4, 4) fn main(@builtin(global_invocation_id) g: vec3u) { let b = vec3i(g >> vec3u(1u)); let i = bidx(b); var s = 0.; var f = 0.; if (i >= 0) { let q = map[i]; if (q > 0u) { let o = (g & vec3u(1u)) * ${RV / 2}u; for (var z = 0u; z < ${RV / 2}u; z++) { for (var y = 0u; y < ${RV / 2}u; y++) { for (var x = 0u; x < ${RV / 2}u; x++) { let r = raw[q * ${N}u + (x + o.x) + ${RV}u * ((y + o.y) + ${RV}u * (z + o.z))]; s += f32(r >> 16u); f += f32(r & 0xffffu); } } } } } let k = 1. / (${(RV / 2) ** 3}. * 2048. * U.rest * ${(8 / RV) ** 3}); textureStore(volA, g, vec4f(min(s * k, 1.2), min(f * k, 1.2), 0., 0.)); }`);
    k.shade = g.kernel('shade', ['volA:t', 'lin:p', 'volB:s', 'wav:t', 'wak:t', 'wrap:p'], C + SEA + /* wgsl */`
@compute @workgroup_size(4, 4, 4) fn main(@builtin(global_invocation_id) g: vec3u) { let p = (vec3f(g) + .5) * 4.; var od = 0.; var h = 3.; var t = 2.; for (var k = 0; k < 18; k++) { let x = p + U.sunDir * (t + h * .5); od += textureSampleLevel(volA, lin, x / DOM, 0.).r * h; if (U.swell.y > 0. && U.seaIn > 0.) { od += h * smoothstep(3., -3., back(x)); } t += h; h *= 1.16; }
  var oe = 0.; if (U.ember.w > 0.) { let d = U.ember.xyz - p; for (var k = 0; k < 8; k++) { oe += textureSampleLevel(volA, lin, (p + d * (f32(k) + .5) / 8.) / DOM, 0.).r; } oe *= length(d) / 8.; }
  var ao = 0.; for (var k = 0; k < 6; k++) { ao += textureSampleLevel(volA, lin, (p + vec3f(0., 5. + f32(k) * 9., 0.)) / DOM, 0.).r; } var nb = textureSampleLevel(volA, lin, p / DOM, 0.).r * .28; for (var k = 0; k < 6; k++) { var o = vec3f(0.); o[k >> 1u] = 5.5 * f32(1 - 2 * (k & 1)); nb += .12 * textureSampleLevel(volA, lin, (p + o) / DOM, 0.).r; } textureStore(volB, g, vec4f(od, oe, ao * 9., nb)); }`);
  }
  build() {
    const g = this.gpu, k = this.k;
    g.pass('splat', () => { g.indirect(k.wipe, 'args', 16); g.run(k.splat, this.sim.groups()); });
    g.pass('atlas', () => { g.indirect(k.blur0, 'args', 16); for (let i = 1; i < this.blur; i++) g.indirect(i & 1 ? k.blur1 : k.blur2, 'args', 16); if (g.U.f[g.U.at.handR.i + 3] > 0 || g.U.f[g.U.at.handL.i + 3] > 0) g.indirect(this.blur & 1 ? k.carve0 : k.carve1, 'args', 16); if (g.U.f[g.U.at.weep.i] > 0) g.indirect(this.blur & 1 ? k.weep0 : k.weep1, 'args', 16); g.indirect(k.flow, 'args', 16); g.indirect(this.blur & 1 ? k.resolve0 : k.resolve1, 'args', 64); g.indirect(this.blur & 1 ? k.half0 : k.half1, 'args', 16); for (let i = 0; i < this.soften; i++) { g.indirect(k.soft0, 'args', 16); g.indirect(k.soft1, 'args', 16); } g.indirect(k.softw, 'args', 16); for (const n of ['info', 'dx', 'dy', 'dz']) g.run(k[n], NVB / 64); });
    g.pass('light', () => { g.run(k.coarse, LV[0] / 4, LV[1] / 4, LV[2] / 4); g.run(k.shade, LV[0] / 4, LV[1] / 4, LV[2] / 4); });
  }
}
