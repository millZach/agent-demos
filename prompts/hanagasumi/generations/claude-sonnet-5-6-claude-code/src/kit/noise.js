// CPU gradient noise (deterministic). noise2/noise3 return roughly -1..1; fbm and ridged build on them.
import { makeRng } from './rng.js';

const P = new Uint8Array(512);
{
  const r = makeRng('noise-permutation');
  const t = Array.from({ length: 256 }, (_, i) => i);
  for (let i = 255; i > 0; i--) { const j = r.int(0, i); [t[i], t[j]] = [t[j], t[i]]; }
  for (let i = 0; i < 512; i++) P[i] = t[i & 255];
}
const fade = (t) => t * t * t * (t * (t * 6 - 15) + 10);
const lerp = (a, b, t) => a + (b - a) * t;
const grad = (h, x, y, z) => {
  const k = h & 15, u = k < 8 ? x : y, v = k < 4 ? y : k === 12 || k === 14 ? x : z;
  return ((k & 1) ? -u : u) + ((k & 2) ? -v : v);
};

export function noise3(x, y, z) {
  const X = Math.floor(x) & 255, Y = Math.floor(y) & 255, Z = Math.floor(z) & 255;
  x -= Math.floor(x); y -= Math.floor(y); z -= Math.floor(z);
  const u = fade(x), v = fade(y), w = fade(z);
  const A = P[X] + Y, AA = P[A] + Z, AB = P[A + 1] + Z, B = P[X + 1] + Y, BA = P[B] + Z, BB = P[B + 1] + Z;
  return lerp(
    lerp(lerp(grad(P[AA], x, y, z), grad(P[BA], x - 1, y, z), u), lerp(grad(P[AB], x, y - 1, z), grad(P[BB], x - 1, y - 1, z), u), v),
    lerp(lerp(grad(P[AA + 1], x, y, z - 1), grad(P[BA + 1], x - 1, y, z - 1), u), lerp(grad(P[AB + 1], x, y - 1, z - 1), grad(P[BB + 1], x - 1, y - 1, z - 1), u), v),
    w,
  );
}
export const noise2 = (x, y) => noise3(x, y, 0.37);

export function fbm2(x, y, octaves = 4, gain = 0.5) {
  let s = 0, a = 0.5, f = 1;
  for (let i = 0; i < octaves; i++) { s += a * noise2(x * f + i * 17.3, y * f - i * 9.1); f *= 2.03; a *= gain; }
  return s;
}
export function fbm3(x, y, z, octaves = 4, gain = 0.5) {
  let s = 0, a = 0.5, f = 1;
  for (let i = 0; i < octaves; i++) { s += a * noise3(x * f, y * f, z * f); f *= 2.03; a *= gain; }
  return s;
}
export function ridged2(x, y, octaves = 4) {
  let s = 0, a = 0.5, f = 1;
  for (let i = 0; i < octaves; i++) { const n = 1 - Math.abs(noise2(x * f + i * 5.2, y * f + i * 1.7)); s += a * n * n; f *= 2.1; a *= 0.5; }
  return s;
}
export const clamp = (v, a = 0, b = 1) => (v < a ? a : v > b ? b : v);
export const smoothstep = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
export const mix = lerp;

/** GLSL value noise with an exact integer hash. Do not use fract(sin(dot())) lattices: on NVIDIA they break into hard squares. */
export const GLSL_NOISE = /* glsl */ `
#ifndef KIT_NOISE
#define KIT_NOISE
float kitHash(vec2 p){ uvec2 q=uvec2(ivec2(p)+32768); uint h=(q.x*1597334677u)^(q.y*3812015801u); h*=2654435761u; h^=h>>15; return float(h)*(1.0/4294967295.0); }
float kitNoise(vec2 p){ vec2 i=floor(p), f=p-i; f=f*f*(3.0-2.0*f);
  return mix(mix(kitHash(i),kitHash(i+vec2(1.0,0.0)),f.x), mix(kitHash(i+vec2(0.0,1.0)),kitHash(i+vec2(1.0,1.0)),f.x), f.y); }
#endif
`;
