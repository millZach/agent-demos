// Shared GLSL chunks: noise, the chrono field, and the analytic starlight
// environment that every crystal reflects and refracts.
import { MAXP } from './chrono.js';

export const NOISE = /* glsl */ `
float hash11(float p){ p = fract(p * 0.1031); p *= p + 33.33; p *= p + p; return fract(p); }
float hash13(vec3 p){ p = fract(p * 0.1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
vec3 hash33(vec3 p){ p = fract(p * vec3(0.1031, 0.1030, 0.0973)); p += dot(p, p.yxz + 33.33); return fract((p.xxy + p.yxx) * p.zyx); }
float vnoise(vec3 x){
  vec3 i = floor(x), f = fract(x);
  f = f * f * (3.0 - 2.0 * f);
  return mix(mix(mix(hash13(i), hash13(i + vec3(1,0,0)), f.x), mix(hash13(i + vec3(0,1,0)), hash13(i + vec3(1,1,0)), f.x), f.y),
             mix(mix(hash13(i + vec3(0,0,1)), hash13(i + vec3(1,0,1)), f.x), mix(hash13(i + vec3(0,1,1)), hash13(i + vec3(1,1,1)), f.x), f.y), f.z);
}
float fbm3(vec3 p){ return 0.571 * vnoise(p) + 0.286 * vnoise(p * 2.03 + 7.1) + 0.143 * vnoise(p * 4.01 + 3.7); }
vec3 spectrum(float x){ return 0.5 + 0.5 * cos(6.2831853 * (x + vec3(0.0, 0.67, 0.33))); }
vec3 plasmaRamp(float h){
  vec3 c = mix(vec3(0.05, 0.0, 0.09), vec3(0.75, 0.04, 0.12), smoothstep(0.0, 0.3, h));
  c = mix(c, vec3(1.0, 0.30, 0.02), smoothstep(0.3, 0.62, h));
  c = mix(c, vec3(1.0, 0.72, 0.22), smoothstep(0.62, 0.92, h));
  return mix(c, vec3(1.0, 0.96, 0.82), smoothstep(0.92, 1.25, h));
}
`;

export const CHRONO = /* glsl */ `
#define MAXP ${MAXP}
uniform float uTime;
uniform vec4 uPulseO[MAXP];          // origin.xyz, launch time
uniform vec4 uPulseS[MAXP];          // speed, live seconds, decel seconds, strength
uniform float uPulseRadius[MAXP];    // front radius at uTime
uniform float uPulseThickness[MAXP]; // depth of the fully live shell
uniform int uPulseCount;

struct Chrono { float live; float lam; float front; float refreeze; };

float pulseLambda(float age, float full, float dec){
  if (age < 0.25) { float x = age * 4.0; return 0.25 * (x * x * x - 0.5 * x * x * x * x); }
  float l = 0.125 + min(age, full) - 0.25;
  if (age > full) { float u = min((age - full) / dec, 1.0); l += dec * (u - u * u * u + 0.5 * u * u * u * u); }
  return l;
}

Chrono chronoAt(vec3 p){
  Chrono c = Chrono(0.0, 0.0, 0.0, 0.0);
  for (int i = 0; i < MAXP; i++) {
    if (i >= uPulseCount) break;
    vec4 o = uPulseO[i];
    vec4 s = uPulseS[i];
    float d = distance(p, o.xyz);
    float R = uPulseRadius[i];
    float age = uTime - o.w - d / s.x;
    if (age > 0.0) {
      float w = smoothstep(0.0, 0.25, age) * (1.0 - smoothstep(s.y, s.y + s.z, age));
      c.live = max(c.live, w * s.w);
      c.lam += pulseLambda(age, s.y, s.z) * s.w;
    }
    if (R > 0.0) {
      float reach = (1.0 - smoothstep(260.0, 480.0, R)) * s.w;
      float dr = d - R;
      float width = dr > 0.0 ? 1.4 : 5.5;
      c.front += exp(-(dr * dr) / (width * width)) * reach;
      float back = d - (R - uPulseThickness[i]);
      c.refreeze += exp(-(back * back) / 30.0) * reach;
    }
  }
  return c;
}
`;

export const ENV = /* glsl */ `
// Dark velvet sky seen by the crystals: low base, a few intense pin lights.
vec3 envLight(vec3 d){
  float up = d.y * 0.5 + 0.5;
  vec3 c = mix(vec3(0.0022, 0.0025, 0.009), vec3(0.006, 0.010, 0.032), up);
  c += vec3(0.015, 0.085, 0.16) * pow(max(dot(d, vec3(-0.80, 0.36, -0.48)), 0.0), 5.0);
  c += vec3(0.10, 0.018, 0.14) * pow(max(dot(d, vec3(0.85, 0.18, 0.49)), 0.0), 6.0);
  c += vec3(0.55, 0.29, 0.07) * pow(max(dot(d, vec3(0.0, 0.12, -0.993)), 0.0), 26.0);
  float band = max(0.0, 1.0 - abs(d.y - 0.52) * 8.0);
  c += vec3(0.20, 0.36, 0.70) * band * band * smoothstep(0.35, 0.95, abs(sin(d.x * 7.0 + d.z * 5.0)));
  float band2 = max(0.0, 1.0 - abs(d.y + 0.28) * 11.0);
  c += vec3(0.30, 0.10, 0.45) * band2 * band2 * smoothstep(0.4, 0.95, abs(sin(d.x * 5.0 - d.z * 8.0)));
  c += vec3(7.0, 6.4, 5.4) * pow(max(dot(d, vec3(0.37, 0.76, 0.53)), 0.0), 700.0);
  c += vec3(1.2, 4.2, 6.0) * pow(max(dot(d, vec3(-0.69, 0.55, 0.47)), 0.0), 420.0);
  c += vec3(6.0, 2.2, 4.8) * pow(max(dot(d, vec3(0.74, 0.31, -0.60)), 0.0), 420.0);
  c += vec3(5.0, 3.4, 0.9) * pow(max(dot(d, vec3(-0.35, 0.14, -0.93)), 0.0), 520.0);
  c += vec3(1.0, 5.0, 2.6) * pow(max(dot(d, vec3(-0.94, -0.12, -0.32)), 0.0), 380.0);
  c += vec3(2.0, 2.8, 6.0) * pow(max(dot(d, vec3(0.20, -0.62, 0.76)), 0.0), 380.0);
  return c;
}
`;
