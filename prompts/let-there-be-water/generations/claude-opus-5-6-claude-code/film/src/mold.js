// Dev only: looks at the force field's target shape directly, without any water, to sculpt and pose it.
import { COMMON, PRIM } from './sim.js'; import { FORMS } from './forms.js';
export class Mold {
  constructor(gpu, sim) { this.gpu = gpu; this.sim = sim; this.k = gpu.kernel("mold", ['prims', 'hdr:s', 'dep:s'], COMMON(sim.maxB) + PRIM + FORMS + /* wgsl */`
fn all_(x: vec3f) -> f32 { var r = vec4f(0., 0., 0., 1e3); for (var i = 0u; i < U.nA + U.nB; i++) { if (prims[i].e.w > .5) { continue; } r = merge(r, primSdf(prims[i], x), prims[i].va.w); } return r.w; }
@compute @workgroup_size(8, 8) fn main(@builtin(global_invocation_id) g: vec3u) { if (any(vec2f(g.xy) >= U.res)) { return; } let uv = (vec2f(g.xy) + .5 + U.jitter) / U.res * 2. - 1.; let rd = normalize(U.camFwd + U.camRight * uv.x * U.tanHalf * U.aspect - U.camUp * uv.y * U.tanHalf); var t = 0.; var hit = false; for (var i = 0; i < 90; i++) { let d = all_(U.camPos + rd * t); if (d < .02) { hit = true; break; } t += d * .9; if (t > 1200.) { break; } }
  var c = vec3f(.012); if (hit) { let p = U.camPos + rd * t; let e = .15; let n = normalize(vec3f(all_(p + vec3f(e, 0., 0.)) - all_(p - vec3f(e, 0., 0.)), all_(p + vec3f(0., e, 0.)) - all_(p - vec3f(0., e, 0.)), all_(p + vec3f(0., 0., e)) - all_(p - vec3f(0., 0., e)))); let k = normalize(vec3f(.5, .7, .6)); let ao = sat(all_(p + n * 4.) / 4.) * .6 + .4; c = vec3f(.55, .52, .48) * (max(dot(n, k), 0.) * .9 + .16 + .25 * pow(1. - max(dot(-rd, n), 0.), 3.) + .12 * max(-n.x, 0.)) * ao; }
  textureStore(hdr, g.xy, vec4f(c, 1.)); textureStore(dep, g.xy, vec4f(select(1e6, t, hit))); }`); }
  /** How many cells the current primitives enclose (every other cell is tested). */
  async measure() {
    const g = this.gpu; if (!this.m) { g.buffer('vol', 16, 'array<atomic<u32>>'); this.m = g.kernel('measure', ['prims', 'vol:rw'], COMMON(this.sim.maxB) + PRIM + FORMS + `@compute @workgroup_size(4, 4, 4) fn main(@builtin(global_invocation_id) g: vec3u) { let x = vec3f(g) * 2. + 1.; var r = vec4f(0., 0., 0., 1e3); for (var i = 0u; i < U.nA; i++) { r = merge(r, primSdf(prims[i], x), prims[i].va.w); } if (r.w < -U.bodyK.z) { atomicAdd(&vol[0], 1u); } }`); await g.ready(); }
    g.U.upload(); g.write('vol', new Uint32Array(4)); g.begin(); g.pass('measure', () => g.run(this.m, 64, 40, 64)); g.end(); return new Uint32Array(await g.read('vol'))[0] * 8;
  }
  run(w, h) { this.gpu.pass('mold', () => this.gpu.run(this.k, Math.ceil(w / 8), Math.ceil(h / 8))); }
}
