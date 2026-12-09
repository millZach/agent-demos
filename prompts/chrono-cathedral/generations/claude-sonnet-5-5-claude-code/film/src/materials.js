// Every material in the film. Pass A holds the light *behind* glass (sky,
// filaments, panes, back facets); pass B draws the front facets, which refract
// pass A with a different offset per colour channel.
import * as THREE from 'three';
import { NOISE, CHRONO, ENV } from './glsl.js';
import { chronoUniforms } from './chrono.js';

export const viewUniforms = {
  uBack: { value: null },
  uRes: { value: new THREE.Vector2(1, 1) },
  uFog: { value: 0.0036 },
  uPixelWorld: { value: 0.001 },
  uGlint: { value: -400 }, // position of the final sweep across the Rose Window
  uFar: { value: 0 },      // 0 inside the nave, 1 on the exterior pullback
};

const shared = () => ({ ...chronoUniforms, ...viewUniforms });

const VARYINGS = /* glsl */ `
varying vec3 vWorld;
varying vec3 vNormal;
varying vec3 vTan;
varying vec2 vEdge;
varying vec3 vColor;
varying vec4 vInfo; // facet hash, kind, radius, emission
`;

const EDGE_FN = /* glsl */ `
// Razor-thin line along facet edges, faded out once facets get sub-pixel.
float facetEdge(out float thin){
  float fw = max(fwidth(vEdge.x), 1e-4);
  float e = min(vEdge.x, 1.0 - vEdge.x);
  thin = clamp(0.16 / fw, 0.0, 1.0);
  return 1.0 - smoothstep(fw * 0.35, fw * 1.45, e);
}
`;

/* ---------------------------------------------------------------- vertex --- */

const SOLID_VERT = /* glsl */ `
attribute vec3 aTan;
attribute vec2 aEdge;
attribute vec3 aColor;
attribute vec4 aInfo;
${VARYINGS}
${NOISE}
${CHRONO}
void main(){
  vec3 p = (modelMatrix * vec4(position, 1.0)).xyz;
  vec3 n = normalize(mat3(modelMatrix) * normal);
  Chrono c = chronoAt(p);
  if (c.live > 0.001 && aInfo.y < 0.5) {
    // Molten glass: facets lift off and shiver, then seat themselves again.
    float h = aInfo.x;
    float size = min(aInfo.z, 1.1);
    p += n * c.live * size * (0.18 + 1.7 * h * h * h);
    p += vec3(sin(c.lam * 7.0 + h * 40.0), cos(c.lam * 6.0 + h * 31.0), sin(c.lam * 5.0 + h * 17.0)) * c.live * 0.30 * size;
  }
  vWorld = p;
  vNormal = n;
  vTan = normalize(mat3(modelMatrix) * aTan);
  vEdge = aEdge;
  vColor = aColor;
  vInfo = aInfo;
  gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0);
}
`;

const SHARD_VERT = /* glsl */ `
attribute vec3 aTan;
attribute vec2 aEdge;
attribute vec3 iAnchor;
attribute vec3 iAxis;
attribute vec3 iVel;
attribute vec3 iColor;
attribute vec4 iParams; // length, radius, seed, mode
attribute vec4 aInfo;
uniform float uGrow;
${VARYINGS}
${NOISE}
${CHRONO}
vec3 spin(vec3 v, vec3 k, float a){ return v * cos(a) + cross(k, v) * sin(a) + k * dot(k, v) * (1.0 - cos(a)); }
void main(){
  float len = iParams.x, rad = iParams.y, seed = iParams.z, mode = iParams.w;
  Chrono c = chronoAt(iAnchor);
  float k = 1.0 - exp(-c.lam * 0.42);
  vec3 swirl = vec3(sin(seed * 61.0 + c.lam * 2.1) - sin(seed * 61.0),
                    sin(seed * 37.0 + c.lam * 1.7) - sin(seed * 37.0),
                    sin(seed * 23.0 + c.lam * 2.6) - sin(seed * 23.0));
  float speed = length(iVel);
  vec3 centre = iAnchor + iVel * k + swirl * speed * 0.09;
  vec3 axis = normalize(iAxis);
  if (mode < 0.5) {
    axis = spin(axis, normalize(hash33(vec3(seed * 91.0)) - 0.5), c.lam * (seed * 6.0 - 3.0));
  } else if (speed > 0.001) {
    axis = normalize(mix(axis, iVel / speed, smoothstep(0.0, 0.75, k) * (mode > 2.5 ? 0.0 : 0.8)));
  }
  if (mode > 0.5 && mode < 1.5) len *= 0.6 + 1.0 * k;   // crockets grow with each waking
  if (mode > 1.5 && mode < 2.5) len *= 1.0 + 0.7 * k;
  len *= 1.0 + c.live * (mode > 2.5 ? 0.8 : 1.5);       // streak while in motion
  rad *= 1.0 - c.live * 0.3;
  len *= uGrow;
  rad *= step(0.001, uGrow);
  float lens = smoothstep(5.0, 18.0, distance(centre, cameraPosition)); // nothing flies into the lens
  len *= lens;
  rad *= max(lens, 0.001);
  centre.y *= uGrow;
  vec3 side = normalize(cross(axis, abs(axis.y) < 0.9 ? vec3(0.0, 1.0, 0.0) : vec3(1.0, 0.0, 0.0)));
  vec3 fwd = cross(side, axis);
  vec3 p = centre + side * position.x * rad + axis * position.y * len + fwd * position.z * rad;
  vec3 n = normalize(side * normal.x / rad + axis * normal.y / len + fwd * normal.z / rad);
  vWorld = p;
  vNormal = n;
  vTan = axis;
  vEdge = vec2(aEdge.x, aEdge.y * len);
  vColor = iColor;
  vInfo = vec4(fract(aInfo.x + seed * 7.31), mode > 2.5 ? 3.0 : 2.0, rad, mode > 2.5 ? 1.0 : 0.0);
  gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0);
}
`;

export const PATH_FN = /* glsl */ `
uniform vec3 uA, uD, uU, uW;
uniform vec2 uOmega;   // angular rate, phase
uniform vec2 uSpan;    // tail s, head s
uniform float uRadius;
uniform vec3 uColor;
vec3 pathAt(float s){ float a = uOmega.x * s + uOmega.y; return uA + uD * s + uU * sin(a) + uW * cos(a); }
vec3 pathDir(float s){ float a = uOmega.x * s + uOmega.y; return normalize(uD + (uU * cos(a) - uW * sin(a)) * uOmega.x); }
`;

const TRAIL_VERT = /* glsl */ `
attribute vec4 aTube; // u along, corner angle, facet angle, facet edge
attribute float aHash;
${VARYINGS}
${PATH_FN}
void main(){
  float u = aTube.x;
  float s = mix(uSpan.x, uSpan.y, u);
  vec3 t = pathDir(s);
  vec3 b = normalize(cross(t, vec3(0.0, 1.0, 0.0)));
  vec3 cr = cross(t, b);
  float twist = u * 7.0;
  float r = uRadius * (0.06 + 0.94 * pow(u, 0.6));
  vec3 p = pathAt(s) + (b * cos(aTube.y + twist) + cr * sin(aTube.y + twist)) * r;
  vWorld = p;
  vNormal = b * cos(aTube.z + twist) + cr * sin(aTube.z + twist);
  vTan = t;
  vEdge = vec2(aTube.w, s * 18.0);
  vColor = uColor;
  vInfo = vec4(aHash, 2.0, r * 2.0, 0.0);
  gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0);
}
`;

/* -------------------------------------------------------------- fragment --- */

const CRYSTAL_FRAG = /* glsl */ `
uniform sampler2D uBack;
uniform vec2 uRes;
uniform float uFog;
uniform float uGlint;
uniform float uFar;
${VARYINGS}
${NOISE}
${CHRONO}
${ENV}
${EDGE_FN}
layout(location = 0) out highp vec4 fragColor;
void main(){
  vec3 toEye = cameraPosition - vWorld;
  float dist = length(toEye);
  vec3 V = toEye / dist;
  vec3 N = normalize(vNormal);
  if (dot(N, V) < 0.0) N = -N;
  float hash = vInfo.x, kind = vInfo.y, radius = vInfo.z;
  vec3 jit = hash33(vec3(hash * 113.0, floor(vEdge.y * 0.42), hash * 7.0)) - 0.5;
  vec3 Nf = normalize(N + jit * 0.46);
  if (dot(Nf, V) < 0.04) Nf = normalize(Nf + V * (0.04 - dot(Nf, V)) * 2.0);
  float NdV = clamp(dot(Nf, V), 0.0, 1.0);
  Chrono ch = chronoAt(vWorld);
  vec3 I = -V;
  vec3 R = reflect(I, Nf);
  float F = 0.07 + 0.93 * pow(1.0 - NdV, 5.0);
  float thin;
  float edge = facetEdge(thin);

  // Screen-space refraction, one index of refraction per channel.
  vec3 vn = normalize(mat3(viewMatrix) * Nf);
  float k = clamp(1.8 / dist, 0.003, 0.055) * clamp(radius, 0.4, 2.0);
  vec2 uv = gl_FragCoord.xy / uRes;
  vec2 off = vn.xy * k * (1.25 - NdV * 0.7) * vec2(uRes.y / uRes.x, 1.0);
  vec3 trans = vec3(texture(uBack, uv - off * 0.70).r, texture(uBack, uv - off).g, texture(uBack, uv - off * 1.36).b);

  // Diamond fire: light turned back by the far facet, split by wavelength.
  vec3 Nb = normalize(jit * 2.1 + V * 0.55);
  vec3 dr = reflect(refract(I, Nf, 1.0 / 2.34), Nb);
  vec3 dg = reflect(refract(I, Nf, 1.0 / 2.44), Nb);
  vec3 db = reflect(refract(I, Nf, 1.0 / 2.58), Nb);
  vec3 fire = vec3(envLight(dr).r, envLight(dg).g, envLight(db).b);

  vec3 tint = mix(vec3(1.0), vColor * 1.5 + 0.1, 0.55);
  vec3 col = trans * tint * (1.0 - F) * 0.95
           + fire * mix(vec3(1.0), vColor + 0.3, 0.45) * 0.62
           + envLight(R) * (F * 1.5 + 0.07);

  // Coloured light held inside the solid; the caustic web sits behind the
  // surface, so it slides as the eye moves even though time is stopped.
  vec3 q = vWorld - V * radius * 2.2;
  float c1 = sin(q.x * 2.1 + sin(q.y * 1.6) * 2.0) + sin(q.y * 2.7 + sin(q.z * 1.2) * 2.0) + sin(q.z * 1.9 + sin(q.x * 2.5) * 2.0);
  float caustic = pow(clamp(1.0 - abs(c1) * 0.6, 0.0, 1.0), 5.0);
  col += vColor * (0.014 + 0.34 * caustic + 0.055 * NdV * NdV * NdV) * (0.45 + 1.1 * hash);
  col += spectrum(NdV * 2.1 + hash + dot(R, vec3(0.3, 0.5, 0.2))) * pow(1.0 - NdV, 3.0) * 0.14;

  // Anisotropic glints running along each strut.
  vec3 T = normalize(vTan);
  vec3 H1 = normalize(vec3(0.37, 0.76, 0.53) + V);
  vec3 H2 = normalize(vec3(-0.69, 0.30, -0.35) + V);
  float t1 = dot(T, H1), t2 = dot(T, H2);
  col += vec3(1.5, 1.38, 1.2) * pow(max(0.0, 1.0 - t1 * t1), 260.0) * pow(max(dot(Nf, H1), 0.0), 14.0);
  col += vec3(0.4, 1.0, 1.5) * pow(max(0.0, 1.0 - t2 * t2), 200.0) * pow(max(dot(Nf, H2), 0.0), 10.0);

  // Prismatic facet edges.
  vec3 edgeCol = mix(vColor + 0.15, spectrum(hash * 1.7 + vEdge.y * 0.04 + dot(V, N) * 0.8), 0.6);
  col += edgeCol * edge * thin * (0.22 + 0.7 * pow(1.0 - NdV, 2.0) + 0.55 * step(0.82, hash));

  if (kind > 0.5 && kind < 1.5) col = col * 0.8 + vColor * (0.10 + 0.55 * pow(1.0 - NdV, 2.0)) + (vColor + 0.25) * edge * thin * 1.2;
  col = mix(col, col * (0.35 + vColor * 0.9), uFar * 0.75) + vColor * uFar * (0.02 + 0.12 * caustic + 0.16 * edge);
  if (kind > 2.5) col += vColor * (0.9 + 1.4 * pow(NdV, 3.0));

  // Golden chrono-front, with rainbow caustics thrown across the facets.
  vec3 gold = vec3(1.0, 0.60, 0.15);
  col += gold * ch.front * (0.10 + 1.3 * caustic + edge * thin * 1.7 + 0.6 * pow(1.0 - NdV, 2.0));
  col += spectrum(dot(vWorld, vec3(0.09, 0.13, 0.06))) * ch.front * (caustic * 1.4 + edge * thin * 0.5);
  col += spectrum(vWorld.y * 0.07 - vWorld.z * 0.035) * ch.refreeze * (edge * thin * 1.1 + caustic * 0.8) * 0.75;

  if (vWorld.z < -282.0) {
    float g = vWorld.x * 0.82 + (vWorld.y - 46.0) * 0.57 - uGlint;
    col += spectrum(g * 0.07) * exp(-g * g / 20.0) * (edge * thin * 3.0 + caustic * 2.2 + 0.18);
  }

  if (ch.live > 0.003) {
    // Incandescent veins flow while live; cell by cell they facet back.
    // noise squeezed along the strut, so fire streams down each rib
    vec3 f0 = vWorld * 0.85 - T * (dot(vWorld, T) * 0.68 + ch.lam * 3.2);
    float f = fbm3(f0 + 1.3 * fbm3(f0 * 1.7 - ch.lam));
    float molten = smoothstep(-0.05, 0.05, ch.live * 1.12 - hash13(floor(vWorld * 1.2) + floor(hash * 5.0)));
    float vein = smoothstep(0.43, 0.66, f);
    vec3 hot = plasmaRamp(ch.live * (0.12 + 1.08 * f)) * (0.45 + 2.5 * f * f * f);
    hot = mix(hot, hot.bgr * 0.7 + vColor * 0.4, step(0.72, hash) * 0.75);
    float amount = molten * (0.06 + 0.84 * vein) * (kind > 0.5 && kind < 1.5 ? 0.25 : 1.0);
    col = mix(col, hot, amount);
    col += vec3(1.1, 0.48, 0.08) * edge * thin * ch.live * 0.55;
  }

  float fog = exp(-dist * uFog);
  col = col * fog + vec3(0.0018, 0.0032, 0.012) * (1.0 - fog);
  fragColor = vec4(col, 1.0);
}
`;

// Far facets, added behind the glass so ribs are visible through one another.
const BACK_FRAG = /* glsl */ `
${VARYINGS}
${NOISE}
${CHRONO}
${ENV}
${EDGE_FN}
layout(location = 0) out highp vec4 fragColor;
void main(){
  vec3 toEye = cameraPosition - vWorld;
  float dist = length(toEye);
  vec3 V = toEye / dist;
  vec3 N = normalize(vNormal);
  if (dot(N, V) < 0.0) N = -N;
  float thin;
  float edge = facetEdge(thin);
  Chrono ch = chronoAt(vWorld);
  vec3 col = envLight(reflect(-V, N)) * 0.055 + vColor * 0.004;
  col += mix(vColor, spectrum(vInfo.x * 2.0), 0.45) * edge * thin * 0.07;
  col += vec3(1.0, 0.6, 0.15) * ch.front * edge * thin * 0.35;
  col += vec3(1.0, 0.30, 0.03) * ch.live * 0.012;
  fragColor = vec4(col * exp(-dist * 0.013), 1.0);
}
`;

const OBSIDIAN_FRAG = /* glsl */ `
uniform float uFog;
${VARYINGS}
${NOISE}
${CHRONO}
${ENV}
${EDGE_FN}
layout(location = 0) out highp vec4 fragColor;
void main(){
  vec3 toEye = cameraPosition - vWorld;
  float dist = length(toEye);
  vec3 V = toEye / dist;
  vec3 N = normalize(vNormal);
  if (dot(N, V) < 0.0) N = -N;
  vec3 jit = hash33(vec3(vInfo.x * 113.0, floor(vEdge.y * 0.2), 3.0)) - 0.5;
  N = normalize(N + jit * 0.22);
  float NdV = clamp(dot(N, V), 0.0, 1.0);
  float F = 0.045 + 0.955 * pow(1.0 - NdV, 5.0);
  float thin;
  float edge = facetEdge(thin);
  Chrono ch = chronoAt(vWorld);
  vec3 R = reflect(-V, N);
  vec3 col = vec3(0.0016, 0.0019, 0.0055) + envLight(R) * (F * 2.2 + 0.4);
  col += mix(vec3(0.24, 0.14, 0.85), spectrum(vInfo.x + vEdge.y * 0.03), 0.5) * edge * thin * 0.7;
  // diamond inclusions that flash as the eye moves past
  vec3 cell = floor(vWorld * 1.1);
  float spark = pow(max(dot(normalize(hash33(cell) - 0.5), R), 0.0), 40.0) * step(0.78, hash13(cell + 3.0));
  col += mix(vec3(0.8, 0.9, 1.0), spectrum(hash13(cell)), 0.5) * spark * 1.8;
  col += vec3(0.10, 0.07, 0.42) * pow(1.0 - NdV, 3.0);
  // veins of light trapped inside the glass-black stone, seen with parallax
  vec3 deep = vWorld - V * 2.5;
  float vf = fbm3(deep * vec3(0.55, 0.16, 0.55));
  col += mix(vec3(0.20, 0.08, 0.9), vec3(0.05, 0.55, 0.9), fbm3(deep * 0.07)) * pow(1.0 - abs(vf - 0.5) * 2.0, 22.0) * 0.26;
  col += vec3(1.0, 0.6, 0.15) * ch.front * (0.12 + edge * thin * 2.0);
  if (ch.live > 0.003) {
    float f = fbm3(vWorld * vec3(0.5, 0.09, 0.5) + vec3(0.0, -ch.lam * 0.8, 0.0));
    float crack = pow(1.0 - abs(f - 0.5) * 2.0, 60.0);
    col += plasmaRamp(ch.live * 0.45) * crack * 0.9 * ch.live;
  }
  float fog = exp(-dist * uFog);
  col = col * fog + vec3(0.0018, 0.0032, 0.012) * (1.0 - fog);
  fragColor = vec4(col, 1.0);
}
`;

/* ------------------------------------------------------------- filaments --- */

const LINE_BODY = /* glsl */ `
uniform float uPixelWorld;
uniform float uMirror;
uniform float uFar;
varying vec3 vColor;
varying vec4 vLine;  // side, arclength, intensity, fog
varying vec4 vState; // live, motion, front, refreeze
void emitLine(vec3 wp, vec3 wt, float side, float s, float width, float inten, vec3 color, float blaze){
  Chrono c = chronoAt(wp);
  width *= 1.0 + blaze * c.live * 2.2;
  inten *= 1.0 + blaze * c.live * 2.6;
  if (uMirror > 0.5) { wp.y = -wp.y; wt.y = -wt.y; }
  vec4 mv = viewMatrix * vec4(wp, 1.0);
  vec3 tv = mat3(viewMatrix) * wt;
  vec3 across = cross(tv, normalize(mv.xyz));
  float al = length(across);
  across = al > 1e-5 ? across / al : vec3(1.0, 0.0, 0.0);
  float depth = max(-mv.z, 0.5);
  float want = width * (1.0 + c.live * 0.5);
  float w = max(want, depth * uPixelWorld * 1.5);
  mv.xyz += across * side * w;
  float fade = smoothstep(1.2, 9.0, depth) * mix(exp(-depth * 0.0042), 0.82, uFar);
  // a reflection only exists under the floor
  if (uMirror > 0.5) fade *= wp.y > 0.0 ? 0.0 : 0.13 * exp(wp.y * 0.12);
  vColor = color;
  vLine = vec4(side, s, inten * mix(1.0, want / w, 0.55), fade);
  vState = vec4(c.live, c.lam, c.front, c.refreeze);
  gl_Position = projectionMatrix * mv;
}
`;

const LINE_VERT = /* glsl */ `
attribute vec3 aTan;
attribute vec4 aData;
attribute vec3 aColor;
${NOISE}
${CHRONO}
${LINE_BODY}
void main(){
  vec3 wp = (modelMatrix * vec4(position, 1.0)).xyz;
  vec3 wt = normalize(mat3(modelMatrix) * aTan);
  emitLine(wp, wt, aData.x, aData.y, aData.z, aData.w, aColor, 0.0);
}
`;

const TRAIL_LINE_VERT = /* glsl */ `
attribute vec3 aTrail; // u along, side, strand
${NOISE}
${CHRONO}
${PATH_FN}
${LINE_BODY}
uniform float uWing;
void main(){
  float u = aTrail.x;
  float s = mix(uSpan.x, uSpan.y, u);
  vec3 t = pathDir(s);
  vec3 b = normalize(cross(t, vec3(0.0, 1.0, 0.0)));
  vec3 p = pathAt(s) + b * aTrail.z * uWing;
  float width = (abs(aTrail.z) < 0.5 ? uRadius * 0.34 : uRadius * 0.14) * (0.2 + 0.8 * u);
  emitLine(p, t, aTrail.y, s * 18.0, width, (0.12 + 0.95 * u * u), uColor, 1.0);
}
`;

const LINE_FRAG = /* glsl */ `
${NOISE}
varying vec3 vColor;
varying vec4 vLine;
varying vec4 vState;
layout(location = 0) out highp vec4 fragColor;
void main(){
  float x = vLine.x;
  float prof = exp(-x * x * 7.0) + 0.16 * exp(-x * x * 1.6) * (1.0 - x * x);
  // Frozen photon packets hang in place until a pulse lets them travel again.
  float packet = pow(0.5 + 0.5 * cos(vLine.y * 0.85 - vState.y * 24.0), 14.0);
  vec3 col = vColor * (0.34 + 1.7 * packet);
  col += vec3(1.0, 0.62, 0.16) * vState.z * 1.7;
  col += spectrum(vLine.y * 0.04) * vState.w * 0.9;
  col = mix(col, plasmaRamp(vState.x * (0.40 + 0.55 * packet)) * (0.55 + 2.0 * packet), vState.x * 0.85);
  fragColor = vec4(col * prof * vLine.z * vLine.w, 1.0);
}
`;

/* -------------------------------------------------------- panes and disc --- */

const PANE_VERT = /* glsl */ `
attribute vec3 aLocal;
attribute vec3 aColor;
varying vec3 vWorld;
varying vec3 vColor;
varying vec3 vLocal;
void main(){
  vec4 wp = modelMatrix * vec4(position, 1.0);
  vWorld = wp.xyz;
  vColor = aColor;
  vLocal = aLocal;
  gl_Position = projectionMatrix * viewMatrix * wp;
}
`;

const PANE_FRAG = /* glsl */ `
${NOISE}
${CHRONO}
varying vec3 vWorld;
varying vec3 vColor;
varying vec3 vLocal;
layout(location = 0) out highp vec4 fragColor;
void main(){
  Chrono ch = chronoAt(vWorld);
  vec2 p = vLocal.xy * 0.62;
  if (ch.lam > 0.0) p += vec2(fbm3(vec3(p * 0.7, ch.lam * 1.4)), fbm3(vec3(p.yx * 0.7, ch.lam * 1.1 + 4.0))) * ch.live * 1.6;
  vec2 i = floor(p), f = fract(p);
  float d1 = 9.0, d2 = 9.0, id = 0.0;
  for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) {
    vec2 g = vec2(float(x), float(y));
    vec3 h = hash33(vec3(i + g, 5.0));
    vec2 r = g + h.xy - f;
    float d = dot(r, r);
    if (d < d1) { d2 = d1; d1 = d; id = h.z; } else if (d < d2) { d2 = d; }
  }
  float seam = sqrt(d2) - sqrt(d1);
  float lead = smoothstep(0.02, 0.10, seam);
  float glint = 1.0 - smoothstep(0.0, 0.05, seam);
  float glow = 0.10 + 0.9 * id * id * id;
  vec3 col = mix(vColor, vColor.gbr, step(0.86, id) * 0.5) * glow * lead * (0.6 + 0.8 * (1.0 - sqrt(d1)));
  col += spectrum(id + seam * 3.0) * glint * 0.10;
  col += vec3(1.0, 0.62, 0.16) * ch.front * (0.5 + glint);
  col = mix(col, plasmaRamp(ch.live * (0.2 + 0.8 * id)) * (0.12 + 0.8 * id * id) * lead, ch.live * 0.8);
  float dist = length(cameraPosition - vWorld);
  fragColor = vec4(col * vLocal.z * exp(-dist * 0.0016), 1.0);
}
`;

const DISC_FRAG = /* glsl */ `
${NOISE}
${CHRONO}
varying vec3 vWorld;
uniform vec3 uCentre;
uniform float uChurn;
uniform float uGlint;
uniform float uFar;
layout(location = 0) out highp vec4 fragColor;
void main(){
  vec2 p = vWorld.xy - uCentre.xy;
  float r = length(p), a = atan(p.y, p.x);
  if (r > 52.0) discard;
  Chrono ch = chronoAt(vWorld);
  float churn = uChurn;
  float w = fbm3(vec3(p * 0.11, churn * 0.9));
  float rr = r + (w - 0.5) * (4.0 + 12.0 * ch.live);
  float aa = a + (fbm3(vec3(p * 0.07 + 9.0, churn * 0.6)) - 0.5) * (0.25 + 1.2 * ch.live) + churn * 0.05;
  vec3 amber = vec3(1.0, 0.45, 0.05), sapphire = vec3(0.05, 0.20, 1.0), uvio = vec3(0.45, 0.07, 1.0);
  vec3 col = amber * (1.0 - smoothstep(10.0, 15.0, rr));
  col += sapphire * smoothstep(10.0, 15.0, rr) * (1.0 - smoothstep(21.0, 26.0, rr));
  col += uvio * smoothstep(21.0, 26.0, rr) * (1.0 - smoothstep(32.0, 38.0, rr));
  float petal = pow(abs(cos(aa * 6.0 + sin(rr * 0.33) * 0.7)), 0.6) * 0.55
              + pow(abs(cos(aa * 12.0 - rr * 0.12)), 5.0) * 0.8;
  float ring = pow(0.5 + 0.5 * cos(rr * 1.25), 6.0);
  float vein = pow(1.0 - abs(fbm3(vec3(cos(aa) * 9.0, sin(aa) * 9.0, rr * 0.10 - churn)) - 0.5) * 2.0, 9.0);
  col *= 0.05 + 0.20 * petal + 0.20 * ring + 0.55 * vein;
  col += vec3(1.0, 0.78, 0.42) * (exp(-r * r / 22.0) * 3.2 + exp(-r * r / 150.0) * 0.35);
  col += mix(uvio, vec3(1.0, 0.3, 0.5), w) * smoothstep(34.0, 39.0, rr) * (1.0 - smoothstep(40.0, 52.0, r)) * vein * 0.5;
  col += vec3(1.0, 0.65, 0.18) * ch.front * 1.2;
  col = mix(col, plasmaRamp(w * 1.25) * (0.05 + 1.6 * vein * w + 0.28 * ring), ch.live * 0.65);
  // The final slow prismatic glint that crosses the window.
  float g = (p.x * 0.82 + p.y * 0.57) - uGlint;
  col += spectrum(g * 0.07) * exp(-g * g / 22.0) * (1.0 - smoothstep(34.0, 40.0, r)) * (0.5 + 2.2 * (petal * vein + ring * 0.4));
  fragColor = vec4(col * (1.0 + 1.4 * uFar) * exp(-length(cameraPosition - vWorld) * 0.0007), 1.0);
}
`;

/* ----------------------------------------------------------- front shell --- */

const SHELL_VERT = /* glsl */ `
varying vec3 vWorld;
varying vec3 vDir;
void main(){
  vDir = normalize(position);
  vec4 wp = modelMatrix * vec4(position, 1.0);
  vWorld = wp.xyz;
  gl_Position = projectionMatrix * viewMatrix * wp;
}
`;

const SHELL_FRAG = /* glsl */ `
${NOISE}
uniform float uRadiusNow;
uniform float uStrength;
uniform vec3 uCentre;
uniform vec3 uAxis;
varying vec3 vWorld;
varying vec3 vDir;
layout(location = 0) out highp vec4 fragColor;
void main(){
  vec3 V = normalize(cameraPosition - vWorld);
  float rim = pow(1.0 - abs(dot(V, vDir)), 3.0);
  vec3 side = normalize(cross(uAxis, vec3(0.0, 1.0, 0.0)));
  vec3 up = cross(side, uAxis);
  float theta = acos(clamp(dot(vDir, uAxis), -1.0, 1.0)) * uRadiusNow; // arc distance from the leading pole
  float phi = atan(dot(vDir, up), dot(vDir, side));
  float n = fbm3(vDir * 22.0);
  float rings = pow(0.5 + 0.5 * cos(theta * 0.62 + n * 3.0), 18.0);
  float fine = pow(0.5 + 0.5 * cos(theta * 2.4 - n * 5.0), 30.0);
  float rays = pow(0.5 + 0.5 * cos(phi * 48.0 + n * 7.0), 24.0) * smoothstep(6.0, 30.0, theta);
  float web = pow(1.0 - abs(fbm3(vDir * uRadiusNow * 0.11) - 0.5) * 2.0, 16.0);
  float lead = exp(-theta * theta / 4200.0);
  float body = 0.008 + rim * 0.34 + (rings * 0.15 + fine * 0.05 + rays * 0.05 + web * 0.20) * (0.28 + lead);
  float near = smoothstep(1.0, 16.0, abs(length(cameraPosition - uCentre) - uRadiusNow));
  vec3 col = mix(vec3(1.0, 0.52, 0.09), vec3(1.0, 0.87, 0.55), rings) * body;
  col += spectrum(theta * 0.045) * fine * 0.07 * lead;
  fragColor = vec4(col * uStrength * (0.25 + 0.75 * near), 1.0);
}
`;

const RING_FRAG = /* glsl */ `
${NOISE}
uniform float uStrength;
varying vec3 vWorld;
varying vec3 vDir;
layout(location = 0) out highp vec4 fragColor;
void main(){
  vec3 V = normalize(cameraPosition - vWorld);
  float n = vnoise(vWorld * 0.35);
  vec3 col = mix(vec3(1.0, 0.50, 0.07), vec3(1.0, 0.90, 0.62), n * n) * (0.45 + 1.7 * n * n * n);
  float near = smoothstep(3.0, 18.0, length(cameraPosition - vWorld));
  fragColor = vec4(col * uStrength * near, 1.0);
}
`;

// A single six-point prismatic flare that crosses the Rose Window at the end.
const FLARE_VERT = /* glsl */ `
uniform float uSize;
void main(){
  gl_PointSize = uSize;
  gl_Position = projectionMatrix * viewMatrix * modelMatrix * vec4(position, 1.0);
}
`;

const FLARE_FRAG = /* glsl */ `
${NOISE}
uniform float uStrength;
layout(location = 0) out highp vec4 fragColor;
void main(){
  vec2 p = gl_PointCoord * 2.0 - 1.0;
  float r = length(p);
  if (r > 1.0) discard;
  float rays = 0.0;
  for (int i = 0; i < 3; i++) {
    float a = 0.26 + float(i) * 1.0472;
    float across = abs(p.x * sin(a) - p.y * cos(a));
    rays += exp(-across * 90.0) * pow(1.0 - r, 1.6) * (i == 0 ? 1.0 : 0.55);
  }
  float halo = exp(-pow((r - 0.30) * 16.0, 2.0)) * 0.12;
  vec3 col = vec3(1.0, 0.97, 0.9) * (exp(-r * r * 120.0) * 5.0 + rays * 2.2) + spectrum(r * 3.0) * (halo + rays * 0.7);
  fragColor = vec4(col * uStrength, 1.0);
}
`;

/* ---------------------------------------------------------------- embers --- */

const EMBER_VERT = /* glsl */ `
attribute vec3 iVel;
attribute vec3 iColor;
attribute float iSeed;
uniform float uPixelWorld;
${NOISE}
${CHRONO}
varying vec3 vColor;
varying float vSpark;
void main(){
  Chrono c = chronoAt(position);
  float k = 1.0 - exp(-c.lam * 0.5);
  vec3 swirl = vec3(sin(iSeed * 91.0 + c.lam * 3.1) - sin(iSeed * 91.0),
                    sin(iSeed * 53.0 + c.lam * 2.3) - sin(iSeed * 53.0),
                    sin(iSeed * 17.0 + c.lam * 3.7) - sin(iSeed * 17.0));
  vec3 p = position + iVel * k + swirl * 1.1;
  vec4 mv = viewMatrix * vec4(p, 1.0);
  float depth = max(-mv.z, 0.5);
  float world = 0.036 + 0.15 * c.live * (0.3 + iSeed);
  float px = world / (depth * uPixelWorld);
  gl_PointSize = clamp(px * 2.0, 1.5, 18.0);
  float rare = step(0.93, iSeed);
  vec3 still = mix(iColor, vec3(1.0), 0.15) * (0.07 + 0.8 * rare);
  vec3 hot = plasmaRamp(c.live * (0.3 + 0.8 * iSeed)) * 1.5;
  vColor = mix(still, hot, c.live) + vec3(1.0, 0.65, 0.18) * c.front * 2.0;
  vColor *= clamp(px * px, 0.06, 1.0) * exp(-depth * 0.006) * smoothstep(1.0, 6.0, depth);
  vSpark = rare * (1.0 - c.live);
  gl_Position = projectionMatrix * mv;
}
`;

const EMBER_FRAG = /* glsl */ `
varying vec3 vColor;
varying float vSpark;
layout(location = 0) out highp vec4 fragColor;
void main(){
  vec2 p = gl_PointCoord * 2.0 - 1.0;
  float d = dot(p, p);
  if (d > 1.0) discard;
  float core = exp(-d * 5.0);
  float cross_ = (exp(-abs(p.x) * 14.0) + exp(-abs(p.y) * 14.0)) * (1.0 - d) * vSpark;
  fragColor = vec4(vColor * (core + cross_ * 0.5), 1.0);
}
`;

const GLOW_VERT = /* glsl */ `
attribute vec3 iColor;
attribute float iSize;
uniform float uPixelWorld;
varying vec3 vColor;
void main(){
  vec4 mv = viewMatrix * vec4(position, 1.0);
  float depth = max(-mv.z, 0.5);
  gl_PointSize = clamp(iSize / (depth * uPixelWorld), 0.0, 90.0);
  vColor = iColor * smoothstep(1.0, 8.0, depth);
  gl_Position = projectionMatrix * mv;
}
`;

const GLOW_FRAG = /* glsl */ `
varying vec3 vColor;
layout(location = 0) out highp vec4 fragColor;
void main(){
  vec2 p = gl_PointCoord * 2.0 - 1.0;
  float d = dot(p, p);
  if (d > 1.0) discard;
  fragColor = vec4(vColor * (exp(-d * 11.0) + 0.16 * exp(-d * 2.5)) * (1.0 - d), 1.0);
}
`;

/* ------------------------------------------------------------------- sky --- */

const SKY_VERT = /* glsl */ `
uniform mat4 uInvViewProj;
varying vec3 vRay;
void main(){
  vec4 far = uInvViewProj * vec4(position.xy, 1.0, 1.0);
  vRay = far.xyz / far.w - cameraPosition;
  gl_Position = vec4(position.xy, 0.0, 1.0);
}
`;

const SKY_FRAG = /* glsl */ `
${NOISE}
varying vec3 vRay;
layout(location = 0) out highp vec4 fragColor;
// Stars are fixed in direction space: time is stopped, so nothing twinkles.
vec3 stars(vec3 d, float scale, float density, float gain){
  vec3 q = d * scale;
  vec3 cell = floor(q);
  vec3 h = hash33(cell);
  if (h.x > density) return vec3(0.0);
  vec3 star = normalize(cell + 0.2 + 0.6 * hash33(cell + 17.0));
  float px = max(length(fwidth(d)), 1e-5);
  float dist = length(d - star) / px;
  float b = pow(h.y, 6.0) * gain + gain * 0.04;
  vec3 tint = mix(vec3(0.6, 0.75, 1.0), vec3(1.0, 0.82, 0.6), h.z * h.z);
  return tint * b * exp(-dist * dist * 1.5);
}
void main(){
  vec3 d = normalize(vRay);
  vec3 col = mix(vec3(0.0011, 0.0015, 0.0056), vec3(0.0025, 0.0044, 0.0140), d.y * 0.5 + 0.5);
  col += vec3(0.034, 0.018, 0.006) * pow(max(dot(d, vec3(0.0, 0.12, -0.993)), 0.0), 14.0);
  vec3 q = d * 2.6;
  float warp = fbm3(q + fbm3(q * 1.8));
  float cloud = smoothstep(0.42, 0.86, fbm3(q * 1.3 + warp * 2.2 + 11.0));
  float lane = exp(-pow((d.y * 1.5 + d.x * 0.55 - 0.28 + (warp - 0.5)), 2.0) * 5.0);
  col += mix(vec3(0.012, 0.007, 0.038), vec3(0.004, 0.026, 0.042), warp) * cloud * (0.30 + 1.2 * lane);
  col += vec3(0.034, 0.009, 0.030) * pow(cloud * lane, 2.0) * smoothstep(0.5, 0.9, fbm3(q * 3.1));
  col += stars(d, 260.0, 0.045, 0.7);
  col += stars(d, 110.0, 0.035, 1.8);
  col += stars(d, 42.0, 0.022, 5.0);
  col += stars(d, 520.0, 0.07, 0.35) * (0.2 + 2.0 * lane);
  fragColor = vec4(col, 1.0);
}
`;

/* -------------------------------------------------------------- builders --- */

const make = (vertexShader, fragmentShader, extra = {}, uniforms = {}) =>
  new THREE.ShaderMaterial({
    glslVersion: THREE.GLSL3,
    vertexShader,
    fragmentShader,
    uniforms: { ...shared(), ...uniforms },
    ...extra,
  });

const additive = { blending: THREE.AdditiveBlending, depthWrite: false };

export function createMaterials() {
  const front = { side: THREE.FrontSide };
  const back = { side: THREE.BackSide, ...additive, depthTest: true };
  return {
    solidFront: make(SOLID_VERT, CRYSTAL_FRAG, front),
    solidBack: make(SOLID_VERT, BACK_FRAG, back),
    shardFront: make(SHARD_VERT, CRYSTAL_FRAG, { side: THREE.DoubleSide }, { uGrow: { value: 1 } }),
    shardBack: make(SHARD_VERT, BACK_FRAG, back, { uGrow: { value: 1 } }),
    keelFront: make(SHARD_VERT, CRYSTAL_FRAG, { side: THREE.DoubleSide }, { uGrow: { value: 0 } }),
    keelBack: make(SHARD_VERT, BACK_FRAG, back, { uGrow: { value: 0 } }),
    obsidian: make(SOLID_VERT, OBSIDIAN_FRAG, { side: THREE.FrontSide }),
    obsidianDepth: make(SOLID_VERT, OBSIDIAN_FRAG, { side: THREE.FrontSide }),
    line: make(LINE_VERT, LINE_FRAG, { ...additive, side: THREE.DoubleSide }, { uMirror: { value: 0 } }),
    lineMirror: make(LINE_VERT, LINE_FRAG, { ...additive, side: THREE.DoubleSide }, { uMirror: { value: 1 } }),
    pane: make(PANE_VERT, PANE_FRAG, { ...additive, side: THREE.DoubleSide }),
    disc: make(PANE_VERT.replace('attribute vec3 aLocal;\nattribute vec3 aColor;', 'const vec3 aLocal = vec3(0.0);\nconst vec3 aColor = vec3(0.0);'),
      DISC_FRAG, { ...additive, side: THREE.DoubleSide },
      { uCentre: { value: new THREE.Vector3() }, uChurn: { value: 0 } }),
    ember: make(EMBER_VERT, EMBER_FRAG, { ...additive }),
    glow: make(GLOW_VERT, GLOW_FRAG, { ...additive }),
    sky: make(SKY_VERT, SKY_FRAG, { depthTest: false, depthWrite: false }, { uInvViewProj: { value: new THREE.Matrix4() } }),
    shell: () => make(SHELL_VERT, SHELL_FRAG, { ...additive, side: THREE.DoubleSide }, {
      uRadiusNow: { value: 1 }, uStrength: { value: 1 },
      uCentre: { value: new THREE.Vector3() }, uAxis: { value: new THREE.Vector3(0, 0, 1) },
    }),
    ring: () => make(SHELL_VERT, RING_FRAG, { ...additive, side: THREE.DoubleSide }, { uStrength: { value: 1 } }),
    flare: make(FLARE_VERT, FLARE_FRAG, { ...additive, depthTest: false }, { uStrength: { value: 0 }, uSize: { value: 1 } }),
    trail: (pathUniforms) => make(TRAIL_VERT, CRYSTAL_FRAG, { side: THREE.DoubleSide }, pathUniforms),
    trailLine: (pathUniforms) => make(TRAIL_LINE_VERT, LINE_FRAG, { ...additive, side: THREE.DoubleSide },
      { ...pathUniforms, uMirror: { value: 0 } }),
  };
}
