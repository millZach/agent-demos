// The far ocean. Three tiles of wind waves are summed by a Fourier transform every frame and laid over a curved sea;
// near the god a second, slower layer obeys the wave equation and is pushed by the simulated water that falls into it.
import { COMMON } from './sim.js';
export const TILES = [640, 118, 21.7], NF = 256, WN = 512, WC = 2;

/** Where a body stands in the sea. girth: middle x, z, half its width where the sea meets it, how far the water climbs; girthK: how far it is turned (cos, sin), how much wider than deep it is, foam. */
const WAIST = /* wgsl */`
fn waist(p: vec2f) -> vec2f { let d = p - U.girth.xy; let q = vec2f(d.x * U.girthK.x - d.y * U.girthK.y, (d.x * U.girthK.y + d.y * U.girthK.x) * U.girthK.z); return vec2f(length(q) / U.girth.z - 1., atan2(q.y, q.x)); }
`;
/** Reading the sea. Needs wav, wak (textures) and wrap, lin (samplers) bound. */
export const SEA = WAIST + /* wgsl */`
const TL = vec3f(${TILES.map(v => v.toFixed(2)).join(',')});
fn pat(p: vec2f) -> vec2f { return p * U.seaAt.z + U.seaAt.xy; }
fn seaBase(p: vec2f) -> f32 { let q = p - vec2f(256.); return U.seaY - dot(q, q) * U.seaR; }
fn wuv(p: vec2f) -> vec2f { return (p - vec2f(256.)) / ${WN * WC}. + .5; }
fn wakeAt(p: vec2f) -> vec4f { let u = wuv(p); if (any(u < vec2f(.002)) || any(u > vec2f(.998))) { return vec4f(0.); } return textureSampleLevel(wak, lin, u, 0.); }
// uneven tongues of water that wind themselves up to the waist
fn collar(p: vec2f) -> f32 { if (U.girth.w <= 0.) { return 0.; } let w = waist(p); if (w.x > 1.8) { return 0.; } let u = max(w.x, 0.); let a = w.y + u * 1.3 + U.time * .11; return U.girth.w * exp(-u * 4.2) * (1. + .24 * sin(a * 5. + .6 * sin(U.time * .5)) + .17 * sin(a * 8. - U.time * .42 + 1.3) + .10 * sin(a * 13. + U.time * .7) + .055 * sin(a * 23. - U.time * 1.9 + 2. * sin(a * 4.))); }
// the foam where it touches the body, and in lines down its folds
fn hem(p: vec2f) -> f32 { if (U.girth.w <= 0. || U.girthK.w <= 0.) { return 0.; } let w = waist(p); if (w.x > 1.6) { return 0.; } let u = max(w.x, 0.); let a = w.y + u * 1.3 + U.time * .11; let s = .5 + .5 * sin(a * 11. + 2.2 * sin(a * 3. + U.time * .3)); return U.girthK.w * (1.05 * exp(-u * 17.) + exp(-u * 3.6) * (.16 + .50 * s * s) + .40 * exp(-u * 1.5) * (1. - s)); }
fn front(p: vec2f) -> f32 { return edge_(p) + collar(p) + select(0., U.heave.w * exp(-dot(p - U.heave.xy, p - U.heave.xy) / (U.heave.z * U.heave.z)), U.heave.w > 0.); }
fn edge_(p: vec2f) -> f32 { if (U.seaEdge <= 0.) { return 0.; } let d = (U.seaEdge - distance(p, U.seaC.xy)) / U.seaC.z; return U.seaC.w * exp(-(d - .8) * (d - .8) * .7) * smoothstep(0., .5, d); }
fn mel(a: f32, b: f32, k: f32) -> f32 { let h = max(k - abs(a - b), 0.) / k; return min(a, b) - h * h * k * .25; }
// a place in the wave's own terms: how far from the middle of the barrel, where round it, the barrel's mean radius, the wave's height
fn roll(x: vec3f, D: vec4f) -> vec4f { let p = vec2f(x.z - D.z, x.y - U.seaY) / D.x; let E = hollow(x.x); let r = E[1]; let k = E[2]; let e = p - E[0]; let q = vec2f(e.x * k.x + e.y * k.y, e.y * k.x - e.x * k.y) / r; var al = atan2(q.y, q.x); if (al < -2.) { al += 6.2831853; } return vec4f(length(q), al, (r.x + r.y) * .5, D.x); }
// the body of the great wave, the sea itself, behind the simulated skin of its face and over the barrel: how far a point is outside it
fn back(x: vec3f) -> f32 { let H = U.swell.y; if (H <= 2.) { return 1e3; } let out = max(max(abs(x.x - 256.) - 1500., x.y - U.seaY - H * 1.1), x.z - U.swellB.w - H * 1.2 - 12.); if (out > 0.) { return out + 1.; }
  let D = crestAt(x.x); if (D.x < 2.) { return max(x.y - U.seaY, 1.) + 1.; } let p = vec2f(x.z - D.z, x.y - U.seaY) / D.x; let E = hollow(x.x); let r = E[1]; let k = E[2]; let e = p - E[0]; let q = vec2f(e.x * k.x + e.y * k.y, e.y * k.x - e.x * k.y) / r; let rm = (r.x + r.y) * .5; let g = 1. + D.w * .92 / (D.x * rm);
  let rho = length(q); let inn = (g - rho) * min(r.x, r.y) * D.x; var d = max((p.y - rise(p.x, D.y)) * .74 * D.x + 1.2, (p.x - E[0].x) * D.x);
  // inside the hollow, and far from the roof over it, the angle does not matter
  if (inn >= d || D.y <= .02 || (rho - g - .15) * rm >= d / D.x + .09) { return max(d, inn); }
  var al = atan2(q.y, q.x); if (al < -2.) { al += 6.2831853; } let a = al - E[3].x; d = mel(d, max(rho - g - mix(.035, .15, smoothstep(.1, 1.9, a)), (.30 - a) * rho) * rm * D.x, .09 * D.x);
  return max(d, inn); }
// how high the back stands above the calm sea, for whatever is behind the crest
fn ridge(p: vec2f) -> f32 { if (U.swell.y <= 2. || abs(p.x - 256.) >= 1500.) { return 0.; } let D = crestAt(p.x); let s = (p.y - D.z) / max(D.x, 1.); if (D.x < 2. || s > 0.) { return 0.; } return max(rise(s, D.y) * D.x - 1.2, 0.); }
fn seaUp(p: vec2f) -> f32 { let q = pat(p); return seaBase(p) + front(p) + (textureSampleLevel(wav, wrap, q / TL.x, 0, 0.).x + textureSampleLevel(wav, wrap, q / TL.y, 1, 0.).x) * U.seaAmp + wakeAt(p).x; }
// the canyon the god opens: a long gap with round ends; negative inside
fn gapMid(h: f32) -> f32 { return U.gapB.w * (17. * sin(h * .0185 + .9) + 7. * sin(h * .047 + 2.3) + 2.2 * sin(h * .131 + .7)); }
fn gapHalf(h: f32, y: f32) -> f32 { return U.gapA.w * (1. - .5 * smoothstep(U.gapB.z * .45, U.gapB.z, abs(h))) * (1. + U.gapB.w * (.20 * sin(h * .031 + 1.7) + .13 * sin(h * .083 + .4) + .06 * sin(h * .21 + 2.6) + .07 * sin(y * .07 + h * .05))); }
fn gap(x: vec3f) -> f32 { if (U.gapA.w <= 0.) { return 1e3; } let d = x.xz - U.gapA.xy; let a = U.gapB.xy; let h0 = dot(d, a); let h = clamp(h0, -U.gapB.z, U.gapB.z); return length(vec2f(dot(d, vec2f(-a.y, a.x)) - gapMid(h), h0 - h)) - max(gapHalf(h, x.y), .01); }
fn seaF(x: vec3f) -> f32 { return min(x.y - seaUp(x.xz), back(x)); }
fn seaTop(p: vec2f) -> f32 { return max(seaUp(p), seaBase(p) + ridge(p)); }
fn seaBody(x: vec3f) -> f32 { return max(seaF(x), -gap(x)); }
`;
export class Sea {
  constructor(gpu, sim) {
    this.gpu = gpu; this.sim = sim; const g = gpu, C = COMMON(sim.maxB), N = NF, k = this.k = {};
    g.buffer('spec', N * N * 3 * 16, 'array<vec4f>'); g.buffer('wsig', N * N * 3 * 32, 'array<vec4f>'); g.texture('wav', { size: [N, N], format: 'rgba16float', layers: 3 });
    g.texture('wak', { size: [WN, WN], format: 'rgba16float' }); g.texture('wak2', { size: [WN, WN], format: 'rgba16float' }); g.buffer('wsrc', WN * WN * 12, 'array<atomic<i32>>');
    const HEAD = /* wgsl */`const TL = vec3f(${TILES.join(',')}); const N = ${N}u; fn freq(i: vec2u, c: u32) -> vec2f { let n = vec2f(vec2i(i) - select(vec2i(0), vec2i(${N}), i >= vec2u(${N / 2}u))); return n * 6.2831853 / TL[c]; }\n`;
    k.init = g.kernel('spectrum', ['spec:rw'], C + HEAD + /* wgsl */`
fn amp(k: vec2f, c: u32) -> f32 { let l = length(k); let lo = array<f32, 3>(.02, .30, 1.7)[c]; let hi = array<f32, 3>(.30, 1.7, 30.)[c]; if (l < lo || l >= hi) { return 0.; } let w = normalize(U.wind.xy); let kp = U.wind.z; let d = dot(k / l, w); let dk = 6.2831853 / TL[c]; let s = exp(-1.25 * kp * kp / (l * l)) / (l * l * l * l) * (.12 + .88 * d * d) * select(.35, 1., d > 0.) * exp(-l * l * .0009); return sqrt(s) * dk * U.wind.w; }
fn gauss(r: vec3f) -> vec2f { let a = sqrt(-2. * log(max(r.x, 1e-6))); return a * vec2f(cos(6.2831853 * r.y), sin(6.2831853 * r.y)); }
@compute @workgroup_size(8, 8) fn main(@builtin(global_invocation_id) g: vec3u) { let c = g.z; let i = g.xy; let m = (N - i) & vec2u(N - 1u); let a = gauss(h3(vec3u(i, 11u + c))) * amp(freq(i, c), c); let b = gauss(h3(vec3u(m, 11u + c))) * amp(freq(m, c), c); spec[(c * N + i.y) * N + i.x] = vec4f(a, b.x, -b.y) * .7071; }`);
    // four complex signals per frequency: height, sideways pull, slopes and stretch
    const FFT = (stage) => /* wgsl */`
var<workgroup> A: array<vec4f, 256>; var<workgroup> B: array<vec4f, 256>;
fn cm(a: vec2f, b: vec2f) -> vec2f { return vec2f(a.x * b.x - a.y * b.y, a.x * b.y + a.y * b.x); }
fn cm2(a: vec4f, b: vec2f) -> vec4f { return vec4f(cm(a.xy, b), cm(a.zw, b)); }
fn im(a: vec4f) -> vec4f { return vec4f(-a.y, a.x, -a.w, a.z); }
fn rad4(x: array<vec4f, 4>, i: u32, p: u32) -> array<vec4f, 4> { let kk = i & (p - 1u); let th = 6.2831853 * f32(kk) / f32(4u * p); let w1 = vec2f(cos(th), sin(th)); let w2 = cm(w1, w1); let w3 = cm(w2, w1); let a = x[0]; let b = cm2(x[1], w1); let c = cm2(x[2], w2); let d = cm2(x[3], w3); let s0 = a + c; let s1 = a - c; let s2 = b + d; let s3 = im(b - d); return array<vec4f, 4>(s0 + s2, s1 + s3, s0 - s2, s1 - s3); }
@compute @workgroup_size(64) fn main(@builtin(workgroup_id) w: vec3u, @builtin(local_invocation_index) li: u32) { let c = w.y; let line = w.x;
  for (var j = 0u; j < 4u; j++) { let n = li + 64u * j; ${stage === 0 ? /* wgsl */`let i = vec2u(n, line); let S = spec[(c * N + i.y) * N + i.x]; let k = freq(i, c); let l = max(length(k), 1e-4); let ph = sqrt(l * U.wave.x) * U.wave.y; let e = vec2f(cos(ph), sin(ph)); let h = cm(S.xy, e) + cm(S.zw, vec2f(e.x, -e.y)); let ih = vec2f(-h.y, h.x); let u = k / l;
    let dx = ih * u.x; let dz = ih * u.y; let hx = ih * k.x; let hz = ih * k.y; let xx = -h * k.x * u.x; let zz = -h * k.y * u.y; let xz = -h * k.x * u.y; A[n] = vec4f(h + vec2f(-dx.y, dx.x), dz + vec2f(-hx.y, hx.x)); B[n] = vec4f(hz + vec2f(-xx.y, xx.x), zz + vec2f(-xz.y, xz.x));` : /* wgsl */`let o = ((c * N + n) * N + line) * 2u; A[n] = wsig[o]; B[n] = wsig[o + 1u];`} }
  workgroupBarrier(); var p = 1u; for (var s = 0u; s < 4u; s++) { var x: array<vec4f, 4>; var y: array<vec4f, 4>; for (var j = 0u; j < 4u; j++) { x[j] = A[li + 64u * j]; y[j] = B[li + 64u * j]; } let X = rad4(x, li, p); let Y = rad4(y, li, p); workgroupBarrier(); let o = ((li - (li & (p - 1u))) << 2u) + (li & (p - 1u)); for (var j = 0u; j < 4u; j++) { A[o + j * p] = X[j]; B[o + j * p] = Y[j]; } workgroupBarrier(); p *= 4u; }
  for (var j = 0u; j < 4u; j++) { let n = li + 64u * j; let o = ${stage === 0 ? '((c * N + line) * N + n) * 2u' : '((c * N + n) * N + line) * 2u'}; wsig[o] = A[n]; wsig[o + 1u] = B[n]; } }`;
    k.f0 = g.kernel('fft', ['spec', 'wsig:rw'], C + HEAD + FFT(0)); k.f1 = g.kernel('fft', ['wsig:rw'], C + HEAD + FFT(1));
    k.lay = g.kernel('lay', ['wsig', 'wav:s'], C + HEAD + /* wgsl */`
fn at(c: u32, i: vec2i, o: u32) -> vec4f { let j = vec2u(i & vec2i(${N - 1})); return wsig[((c * N + j.y) * N + j.x) * 2u + o]; }
fn mixAt(c: u32, p: vec2f, o: u32) -> vec4f { let i = floor(p); let f = p - i; let k = vec2i(i); return mix(mix(at(c, k, o), at(c, k + vec2i(1, 0), o), f.x), mix(at(c, k + vec2i(0, 1), o), at(c, k + vec2i(1, 1), o), f.x), f.y); }
@compute @workgroup_size(8, 8) fn main(@builtin(global_invocation_id) g: vec3u) { let c = g.z; let s = f32(N) / TL[c]; let x = vec2f(g.xy); var q = x; for (var k = 0; k < 3; k++) { let D = mixAt(c, q, 0u); q = x - U.wave.z * vec2f(D.y, D.z) * s; } let a = mixAt(c, q, 0u); let b = mixAt(c, q, 1u); let jx = 1. + U.wave.z * b.y; let jz = 1. + U.wave.z * b.z; let jac = jx * jz - U.wave.z * U.wave.z * b.w * b.w;
  textureStore(wav, g.xy, g.z, vec4f(a.x, a.w / max(jx, .25), b.x / max(jz, .25), jac)); }`);
    // when a scene goes on at another size and place, the foam and the rings on the near sea go with it
    k.move = g.kernel('wake move', ['wak:t', 'lin:p', 'wak2:s'], C + /* wgsl */`
@compute @workgroup_size(8, 8) fn main(@builtin(global_invocation_id) g: vec3u) { let p = (vec2f(g.xy) + .5 - ${WN / 2}.) * ${WC}. + 256.; let q = p * U.warp2.z + U.warp2.xy; let u = (q - vec2f(256.)) / ${WN * WC}. + .5; var c = vec4f(0.); if (all(u > vec2f(.002)) && all(u < vec2f(.998))) { c = textureSampleLevel(wak, lin, u, 0.); } textureStore(wak2, g.xy, vec4f(c.xy / U.warp2.z, c.zw)); }`);
    // the near sea answers what falls into it
    k.wake = g.kernel('wake', ['wak:t', 'wsrc:rw', 'wak2:s'], C + WAIST + /* wgsl */`
fn at(i: vec2i) -> vec4f { return textureLoad(wak, clamp(i, vec2i(0), vec2i(${WN - 1})), 0); }
@compute @workgroup_size(8, 8) fn main(@builtin(global_invocation_id) g: vec3u) { let i = vec2i(g.xy); let o = (g.y * ${WN}u + g.x) * 3u; let add = f32(atomicExchange(&wsrc[o], 0)) / 1024.; let push = f32(atomicExchange(&wsrc[o + 1u], 0)) / 1024.; let fo = f32(atomicExchange(&wsrc[o + 2u], 0)) / 1024.;
  let c = at(i); let l = at(i + vec2i(-1, 0)); let r = at(i + vec2i(1, 0)); let d = at(i + vec2i(0, -1)); let u = at(i + vec2i(0, 1)); let dd = at(i + vec2i(-1, -1)) + at(i + vec2i(1, -1)) + at(i + vec2i(-1, 1)) + at(i + vec2i(1, 1)); let lap = (4. * (l + r + d + u) + dd - 20. * c) / ${6 * WC * WC}.;
  let e = min(vec2f(g.xy), vec2f(${WN}.) - vec2f(g.xy)); let edge = 1. - smoothstep(0., 40., min(e.x, e.y)); var ring = 0.; var lace = 0.; if (U.girth.w > 0.) { let w = waist((vec2f(g.xy) + .5 - ${WN / 2}.) * ${WC}. + 256.); let k = exp(-(w.x - .20) * (w.x - .20) * 9.) * U.girthK.w; ring = k * 34. * sin(w.y * 5. + U.time * 4.3) * sin(w.y * 9. - U.time * 6.1); lace = k * .22; } var v = c.y + (U.wave.w * U.wave.w * lap.x + lap.y * 3. + ring) * U.dt + clamp(push, -3., 3.) * select(smoothstep(-4.5, -.5, c.x), smoothstep(14., 6., c.x), push > 0.); v *= exp(-U.dt * (.28 + 6. * edge)); var h = c.x + v * U.dt + add; h = clamp(h * exp(-U.dt * (.05 + 5. * edge)), -6., 22.); v = clamp(v, -60., 60.);
  let grad = vec2f(r.x - l.x, u.x - d.x); let steep = smoothstep(.55, 1.6, length(grad) / ${2 * WC}.); let from_ = at(i - vec2i(round(normalize(grad + 1e-5) * 0.))); var f = mix(from_.z, (l.z + r.z + d.z + u.z) * .25, .06); f = f * exp(-U.dt * U.seaFoam.y) + fo * U.seaFoam.x + (steep * 1.5 + lace) * U.dt; textureStore(wak2, g.xy, vec4f(h, v, clamp(f, 0., 2.), 0.)); }`);
  }
  /** Choose the wind: heading (degrees), length of the main swell in cells, and root-mean-square wave height in cells. */
  gust(heading, length, rms) {
    const key = [heading, length, rms].join(); if (key === this.key) { this.gpu.U.set('wind', this.w); return; } this.key = key;
    const kp = 2 * Math.PI / length, wx = Math.cos(heading * Math.PI / 180), wz = Math.sin(heading * Math.PI / 180), lo = [.02, .30, 1.7], hi = [.30, 1.7, 30]; let v = 0;
    TILES.forEach((L, c) => { const dk = 2 * Math.PI / L; for (let y = 0; y < NF; y++) for (let x = 0; x < NF; x++) { const kx = (x < NF / 2 ? x : x - NF) * dk, kz = (y < NF / 2 ? y : y - NF) * dk, l = Math.hypot(kx, kz); if (l < lo[c] || l >= hi[c]) continue; const d = (kx * wx + kz * wz) / l; v += Math.exp(-1.25 * kp * kp / (l * l)) / l ** 4 * (.12 + .88 * d * d) * (d > 0 ? 1 : .35) * Math.exp(-l * l * .0009) * dk * dk; } });
    this.gpu.U.set('wind', this.w = [wx, wz, kp, rms / Math.sqrt(2 * v)]); this.stale = true;
  }
  still() { const z = new Uint16Array(WN * WN * 4); for (const n of ['wak', 'wak2']) this.gpu.device.queue.writeTexture({ texture: this.gpu.res[n].texture }, z, { bytesPerRow: WN * 8 }, [WN, WN]); }
  run(dt) {
    const g = this.gpu, k = this.k, N = NF; g.pass('sea', () => { if (this.stale !== false) { g.run(k.init, N / 8, N / 8, 3); this.stale = false; } if (this.moved) { g.run(k.move, WN / 8, WN / 8); g.swap('wak', 'wak2'); this.moved = false; } g.run(k.f0, N, 3); g.run(k.f1, N, 3); g.run(k.lay, N / 8, N / 8, 3); if (dt > 0) g.run(k.wake, WN / 8, WN / 8); }); if (dt > 0) g.swap('wak', 'wak2');
  }
}
