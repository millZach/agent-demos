// Temporal upsampling. Every frame is traced at a lower resolution with a shifted grid, and the frames are gathered at
// full resolution. Water makes that hard: its substance streams along a surface that itself stands still. So for each
// traced pixel a first pass tries both motions against the last picture and keeps the one that explains it.
import { COMMON, PRIM } from './sim.js';
export class Taa {
  constructor(gpu, sim, [w, h]) {
    this.gpu = gpu; const g = gpu, C = COMMON(sim.maxB) + PRIM; g.texture('hist2', { size: [w, h], format: 'rgba16float' }); g.texture('aim', { size: [w, h], format: 'rgba16float' });
    const ENC = /* wgsl */`
fn enc(c: vec3f) -> vec3f { let t = c / (1. + max(c.r, max(c.g, c.b))); return vec3f(.25 * t.r + .5 * t.g + .25 * t.b, .5 * t.r - .5 * t.b, -.25 * t.r + .5 * t.g - .25 * t.b); }
fn dec(y: vec3f) -> vec3f { let t = y.x - y.z; let c = max(vec3f(t + y.y, y.x + y.z, t - y.y), vec3f(0.)); return c / max(1. - max(c.r, max(c.g, c.b)), .0008); }
fn whole(c: vec3f) -> vec3f { return select(c, vec3f(0.), (bitcast<vec3u>(c) & vec3u(0x7f800000u)) == vec3u(0x7f800000u)); }
fn was(p: vec3f) -> vec3f { let c = U.prevViewProj * vec4f(p, 1.); return vec3f(c.xy / max(c.w, 1e-3) * vec2f(.5, -.5) + .5, c.w); }
`;
    this.a = g.kernel('aim', ['hdr:t', 'dep:t', 'mov:t', 'hist:t', 'lin:p', 'aim:s', 'map0', 'gvel'], C + ENC + /* wgsl */`
fn flow(p: vec3f) -> vec3f { let b = floor(p / 8.); let i = bidx(vec3i(b)); if (i < 0) { return vec3f(0.); } let q = map0[i]; if (q == 0u) { return vec3f(0.); } let l = loc(vec3i(floor(p))); return vec3f(gvel[(q * 3u) * 512u + l], gvel[(q * 3u + 1u) * 512u + l], gvel[(q * 3u + 2u) * 512u + l]); }
@compute @workgroup_size(8, 8) fn main(@builtin(global_invocation_id) g: vec3u) { if (any(vec2f(g.xy) >= U.res)) { return; } let uv = (vec2f(g.xy) + .5 + U.jitter) / U.res; let ndc = uv * 2. - 1.; let rd = normalize(U.camFwd + U.camRight * ndc.x * U.tanHalf * U.aspect - U.camUp * ndc.y * U.tanHalf); let dp = textureLoad(dep, g.xy, 0).r; let wp = U.camPos + rd * min(dp, 20000.);
  let m0 = was(wp); let vn = textureLoad(mov, g.xy, 0); var fuzz = 0.; if (U.gapA.w > 0. || U.lace > 0.) { for (var y = -1; y < 2; y++) { for (var x = -1; x < 2; x++) { if (textureLoad(mov, clamp(vec2i(g.xy) + vec2i(x, y), vec2i(0), vec2i(U.res) - 1), 0).w < -.5) { fuzz = 1.; } } } } if (dp > 9e5) { textureStore(aim, g.xy, vec4f(m0.xy - uv, fuzz, 0.)); return; } if (vn.w < .5) { textureStore(aim, g.xy, vec4f(was(wp - vn.xyz * U.ago).xy - uv, fuzz, 0.)); return; }
  if (U.post2.y > .5) { textureStore(aim, g.xy, vec4f(m0.xy - uv, 0., 0.)); return; }
  let vf = flow(wp + rd * .6); let sc = U.out / vec2f(textureDimensions(hist)); let mx = vec2i(U.res) - 1; var c: array<vec3f, 5>; let O = array<vec2i, 5>(vec2i(0), vec2i(1, 0), vec2i(-1, 0), vec2i(0, 1), vec2i(0, -1)); for (var k = 0; k < 5; k++) { c[k] = enc(textureLoad(hdr, clamp(vec2i(g.xy) + O[k], vec2i(0), mx), 0).rgb); }
  var best = 1e9; var m = vec2f(0.); for (var j = 0; j < 3; j++) { let v = mix(vn.xyz, vf, f32(j) * .5); let d = was(wp - v * U.ago).xy - uv; var e = f32(j) * .004; for (var k = 0; k < 5; k++) { let h = enc(textureSampleLevel(hist, lin, (uv + d + vec2f(O[k]) / U.res) * sc, 0.).rgb); e += dot(abs(h - c[k]), vec3f(1., .7, .7)); } if (e < best) { best = e; m = d; } } textureStore(aim, g.xy, vec4f(m, 0., 0.)); }`);
    this.k = g.kernel('taa', ['hdr:t', 'dep:t', 'aim:t', 'hist:t', 'lin:p', 'hist2:s'], C + ENC + /* wgsl */`
fn past(uv: vec2f) -> vec3f { let sz = U.out; let p = uv * sz; let c = floor(p - .5) + .5; let f = p - c; let w0 = f * (-.5 + f * (1. - .5 * f)); let w1 = 1. + f * f * (-2.5 + 1.5 * f); let w2 = f * (.5 + f * (2. - 1.5 * f)); let w3 = f * f * (-.5 + .5 * f); let w12 = w1 + w2; let t = vec2f(textureDimensions(hist)); let a = (c - 1.) / t; let b = (c + w2 / w12) / t; let d = (c + 2.) / t;
  let r = textureSampleLevel(hist, lin, vec2f(b.x, a.y), 0.).rgb * (w12.x * w0.y) + textureSampleLevel(hist, lin, vec2f(a.x, b.y), 0.).rgb * (w0.x * w12.y) + textureSampleLevel(hist, lin, b, 0.).rgb * (w12.x * w12.y) + textureSampleLevel(hist, lin, vec2f(d.x, b.y), 0.).rgb * (w3.x * w12.y) + textureSampleLevel(hist, lin, vec2f(b.x, d.y), 0.).rgb * (w12.x * w3.y); return max(r / (w12.x * w0.y + w0.x * w12.y + w12.x * w12.y + w3.x * w12.y + w12.x * w3.y), vec3f(0.)); }
@compute @workgroup_size(8, 8) fn main(@builtin(global_invocation_id) g: vec3u) {
  if (any(vec2f(g.xy) >= U.out)) { return; } let uv = (vec2f(g.xy) + .5) / U.out; let sp = uv * U.res - .5 - U.jitter; let c0 = vec2i(round(sp)); let mxp = vec2i(U.res) - 1;
  var m1 = vec3f(0.); var m2 = vec3f(0.); var acc = vec3f(0.); var wt = 0.; var sft = vec3f(0.); var ws = 0.; var dn = 1e9; var dx = 0.; var at = clamp(c0, vec2i(0), mxp); var lo = vec3f(1e9); var hi = vec3f(-1e9); let k = max(U.res.x / U.out.x, .5);
  for (var y = -1; y < 2; y++) { for (var x = -1; x < 2; x++) { let q = clamp(c0 + vec2i(x, y), vec2i(0), mxp); let c = enc(textureLoad(hdr, q, 0).rgb); let d = vec2f(c0 + vec2i(x, y)) - sp; let l2 = dot(d, d); let w = exp(-l2 / (k * k) * 1.9); acc += c * w; wt += w; let u = exp(-l2 * 1.25); sft += c * u; ws += u; m1 += c; m2 += c * c; let z = textureLoad(dep, q, 0).r; if (z < dn) { dn = z; at = q; } dx = max(dx, min(z, 2e4)); if (abs(x) + abs(y) < 2) { lo = min(lo, c); hi = max(hi, c); } } }
  let cur = acc / max(wt, 1e-4); sft /= ws; m1 /= 9.; let sd = sqrt(max(m2 / 9. - m1 * m1, vec3f(0.))); if (dx - dn < 2. + dn * .015) { at = clamp(c0, vec2i(0), mxp); }
  // a running average: h.a counts how much light a pixel has gathered since it was last uncovered. fuzz: white water with random, frayed edges, which needs a softer hand
  let puv = uv + textureLoad(aim, at, 0).xy; let sc = U.out / vec2f(textureDimensions(hist)); var n = textureSampleLevel(hist, lin, puv * sc, 0.).a; let out = any(puv < vec2f(0.)) || any(puv > vec2f(1.)) || U.frame == 0u || U.post2.x > 0.; if (out) { n = 0.; }
  let h = enc(past(puv)); let fuzz = sat(textureSampleLevel(aim, lin, (clamp(sp, vec2f(0.), vec2f(mxp)) + .5) / vec2f(textureDimensions(aim)), 0.).z); let soft = select(fuzz, 0., U.post2.z > 1.); let r1 = 1.4 + 1.2 * fuzz; let l = max(m1 - sd * r1, lo - sd * (.35 + fuzz)); let u = min(m1 + sd * r1, hi + sd * (.35 + fuzz)); let hc = clamp(h, min(l, cur), max(u, cur)); let off = length((h - hc) / (sd + .012)); n *= 1. - .75 * smoothstep(.15, 1.6, off); let w = min(wt, 1.); let a = select(w / (min(n, 9.) + w), 1., out || n < .01);
  // post2.y: how much of the last picture stays, whatever the new one shows
  let keep = select(U.post2.y, 0., out); let r = whole(dec(mix(mix(hc, mix(cur, mix(sft, m1, soft), max(clamp(1.15 - n * .55, 0., 1.), soft)), a), h, keep))); textureStore(hist2, g.xy, vec4f(r, mix(min(n, 9.) + w, 2., keep))); }`);
  }
  run(w, h) { const g = this.gpu; g.pass('taa', () => { g.run(this.a, Math.ceil(w / 8), Math.ceil(h / 8)); g.run(this.k, Math.ceil(w / 8), Math.ceil(h / 8)); }); g.swap('hist', 'hist2'); }
}
