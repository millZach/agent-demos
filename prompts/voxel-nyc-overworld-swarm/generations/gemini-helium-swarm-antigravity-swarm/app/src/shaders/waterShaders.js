// Pure WebGL2 (GLSL 300 es) ultra water shaders for Voxel NYC.
// Implements multi-octave Gerstner/exp-sine swells + rotated capillary FBM normals,
// Beer-Lambert depth absorption, dual-layer golden underwater caustics, true Schlick Fresnel,
// dual-lobe Cook-Torrance GGX sun glitter path, procedural sunrise sky + shimmering skyline
// & city-light reflections, dynamic point-light specular ribbons, organic shoreline foam,
// rotated PCF directional shadows, and golden aerial perspective fog.

export const WATER_VERT = `#version 300 es
precision highp float;
precision highp int;

layout(location = 0) in vec3 aPos;
layout(location = 1) in vec3 aWaterData; // x = waterDepth (0..12), y = shoreFactor (0..1), z = skyLight (0..1)

uniform mat4 uViewProj;
uniform mat4 uLightViewProj;
uniform float uTime;

out vec3 vWorldPos;
out vec3 vBasePos;
out vec3 vWaterData;
out vec4 vLightSpacePos;

float swellWave(vec2 p, vec2 dir, float k, float speed, float t) {
  float ph = dot(p, dir) * k + t * speed;
  return exp(sin(ph) - 1.0) - 0.3679;
}

void main() {
  vBasePos = aPos;
  vWaterData = aWaterData;

  float depth = clamp(aWaterData.x, 0.0, 24.0);
  float shore = clamp(aWaterData.y, 0.0, 1.0);
  float isFountain = smoothstep(13.2, 14.3, aPos.y);

  // Continuous world-space macro undulation keeps chunk seams watertight;
  // gentle amplitude preserves crisp contact against piers, seawalls, and greedy boundaries.
  float amp = mix(0.030, 0.011, isFountain) * mix(1.0, 0.55, shore) * mix(0.65, 1.0, smoothstep(0.4, 3.5, depth));
  vec2 p = aPos.xz;
  float h = 0.0;
  h += swellWave(p, normalize(vec2( 0.24,  0.97)), 0.27, 1.15, uTime) * 0.52;
  h += swellWave(p, normalize(vec2(-0.81,  0.58)), 0.46, 1.48, uTime) * 0.30;
  h += swellWave(p, normalize(vec2( 0.91, -0.41)), 0.89, 1.92, uTime) * 0.18;

  vec3 displaced = aPos;
  displaced.y += h * amp;

  vWorldPos = displaced;
  vLightSpacePos = uLightViewProj * vec4(displaced, 1.0);
  gl_Position = uViewProj * vec4(displaced, 1.0);
}
`;

export const WATER_FRAG = `#version 300 es
precision highp float;
precision highp int;

in vec3 vWorldPos;
in vec3 vBasePos;
in vec3 vWaterData;
in vec4 vLightSpacePos;

uniform mat4 uViewProj;
uniform mat4 uLightViewProj;
uniform vec3 uCamPos;
uniform float uTime;
uniform vec3 uSunDir;
uniform vec3 uSunColor;
uniform float uSunIntensity;
uniform vec3 uSkyZenith;
uniform vec3 uSkyHorizon;
uniform vec3 uFogColor;
uniform float uFogDensity;
uniform float uNightFactor;
uniform sampler2D uShadowMap;
uniform float uWaterQuality;
uniform vec4 uPointLightPosRad[32];
uniform vec4 uPointLightColInt[32];
uniform int uPointLightCount;

layout(location = 0) out vec4 fragColor;
layout(location = 1) out vec4 fragOcclusion;

const float PI = 3.14159265359;
const mat2 ROT_OCT = mat2(0.80, -0.60, 0.60, 0.80);

// ---------------------------------------------------------------------------
// Fast artifact-free hashes & smooth value noise
// ---------------------------------------------------------------------------
float hash21(vec2 p) {
  p = fract(p * vec2(123.34, 456.21));
  p += dot(p, p + 45.32);
  return fract(p.x * p.y);
}

float hash11(float p) {
  p = fract(p * 0.1031);
  p *= p + 33.33;
  p *= p + p;
  return fract(p);
}

// Smooth value noise returning vec3(value, dN/dx, dN/dy) analytically (zero finite-diff seam).
vec3 valueNoiseD(vec2 p) {
  vec2 i = floor(p);
  vec2 f = fract(p);

  vec2 u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
  vec2 du = 30.0 * f * f * (f * (f - 2.0) + 1.0);

  float a = hash21(i + vec2(0.0, 0.0));
  float b = hash21(i + vec2(1.0, 0.0));
  float c = hash21(i + vec2(0.0, 1.0));
  float d = hash21(i + vec2(1.0, 1.0));

  float k0 = a;
  float k1 = b - a;
  float k2 = c - a;
  float k3 = a - b - c + d;

  float val = k0 + k1 * u.x + k2 * u.y + k3 * u.x * u.y;
  vec2 grad = du * vec2(k1 + k3 * u.y, k2 + k3 * u.x);
  return vec3(val, grad);
}

float fbm2(vec2 p) {
  float v = 0.0;
  float a = 0.5;
  for (int i = 0; i < 3; i++) {
    v += a * valueNoiseD(p).x;
    p = ROT_OCT * p * 2.07 + vec2(11.7, 7.3);
    a *= 0.5;
  }
  return v;
}

// ---------------------------------------------------------------------------
// Analytical multi-octave directional wave height & gradient (dh/dx, dh/dz)
// ---------------------------------------------------------------------------
void addExpWave(vec2 p, vec2 dir, float k, float speed, float amp, float t, inout float hSum, inout vec2 grad) {
  float ph = dot(p, dir) * k + t * speed;
  float w = exp(sin(ph) - 1.0);
  float dw = w * cos(ph) * k * amp;
  hSum += (w - 0.3679) * amp;
  grad += dir * dw;
}

// Returns vec3(dh/dx, dh/dz, normalizedWaveCrest)
vec3 sampleWaveGradient(vec2 worldXZ, float t, float calmScale, float distAtten, float quality) {
  float hSum = 0.0;
  vec2 grad = vec2(0.0);

  // Subtle organic domain warp breaks any periodic interference across wide rivers
  vec2 warp = vec2(
    valueNoiseD(worldXZ * 0.048 + vec2(t * 0.06, -t * 0.04)).x - 0.5,
    valueNoiseD(worldXZ * 0.052 + vec2(-t * 0.05, t * 0.07) + vec2(17.3, 9.1)).x - 0.5
  ) * 1.45;
  vec2 wp = worldXZ + warp;

  // River current gently drifts South-North alongside harbor wind chop
  float swellAmp = mix(0.32, 1.0, calmScale);

  // Octave 1 & 2: macro harbor swells
  addExpWave(wp, normalize(vec2( 0.24,  0.97)), 0.27, 1.15, 0.210 * swellAmp, t, hSum, grad);
  addExpWave(wp, normalize(vec2(-0.81,  0.58)), 0.46, 1.48, 0.125 * swellAmp, t, hSum, grad);

  // Octave 3 & 4: medium river chop (non-orthogonal irrational directions)
  addExpWave(wp, normalize(vec2( 0.91, -0.41)), 0.89, 1.92, 0.068 * mix(0.45, 1.0, calmScale), t, hSum, grad);
  addExpWave(wp, normalize(vec2(-0.37, -0.93)), 1.48, 2.38, 0.036 * mix(0.55, 1.0, calmScale), t, hSum, grad);

  // Octave 5 & 6: crisp wind wavelets (distance-attenuated to prevent far shimmer)
  float waveletFade = mix(0.28, 1.0, distAtten);
  addExpWave(wp, normalize(vec2( 0.67,  0.74)), 2.65, 3.05, 0.0175 * waveletFade, t, hSum, grad);
  addExpWave(wp, normalize(vec2(-0.96, -0.28)), 4.55, 3.75, 0.0085 * waveletFade, t, hSum, grad);

  // Rotated analytical capillary FBM ripple octaves for silky organic close-up sparkle
  float capAmp = mix(0.35, 1.0, calmScale) * distAtten;
  vec2 cp1 = ROT_OCT * (worldXZ * 0.72 + vec2(t * 0.28, -t * 0.19));
  vec3 n1 = valueNoiseD(cp1);
  grad += (transpose(ROT_OCT) * n1.yz) * (0.095 * capAmp);

  if (quality > 0.70) {
    vec2 cp2 = ROT_OCT * (cp1 * 2.13 + vec2(-t * 0.43, t * 0.37) + vec2(5.4, 13.8));
    vec3 n2 = valueNoiseD(cp2);
    mat2 rot2 = ROT_OCT * ROT_OCT;
    grad += (transpose(rot2) * n2.yz) * (0.068 * capAmp);
  }

  if (quality > 1.20) {
    vec2 cp3 = ROT_OCT * (worldXZ * 3.15 + vec2(t * 0.71, t * 0.52) + vec2(21.1, 3.7));
    vec3 n3 = valueNoiseD(cp3);
    grad += (transpose(ROT_OCT) * n3.yz) * (0.042 * capAmp * distAtten);
  }

  // Clamp max slope gently so reflections stay physically plausible and never flip inward
  float gLen = length(grad);
  if (gLen > 0.62) {
    grad *= 0.62 / gLen;
  }

  float crest = smoothstep(0.06, 0.24, hSum);
  return vec3(grad, crest);
}

// ---------------------------------------------------------------------------
// Dual-layer golden Voronoi-free warped harmonic caustic filaments
// ---------------------------------------------------------------------------
float causticLayer(vec2 p, float t) {
  vec2 uv = p;
  float v = 0.0;
  float amp = 0.62;
  for (int i = 0; i < 2; i++) {
    vec2 q = uv + vec2(
      sin(uv.y * 1.37 + t * 1.25) * 0.55 + cos(uv.x * 0.89 - t * 0.92) * 0.35,
      cos(uv.x * 1.43 - t * 1.18) * 0.55 + sin(uv.y * 0.97 + t * 0.84) * 0.35
    );
    float s1 = abs(sin(q.x * 1.85 + cos(q.y * 1.42 + t * 0.7)));
    float s2 = abs(sin(q.y * 1.92 - cos(q.x * 1.31 - t * 0.63)));
    float ridgeBase = clamp(1.0 - min(s1, s2), 0.0, 1.0);
    float r2 = ridgeBase * ridgeBase;
    float ridge = r2 * r2 * ridgeBase;
    v += ridge * amp;
    uv = ROT_OCT * uv * 1.63 + vec2(3.7, -2.9);
    amp *= 0.58;
  }
  return v;
}

float sampleCaustics(vec2 floorXZ, float t, float quality) {
  float cA = causticLayer(floorXZ * 0.78 + vec2(t * 0.14, -t * 0.09), t);
  if (quality <= 0.70) {
    return cA;
  }
  float cB = causticLayer(ROT_OCT * (floorXZ * 1.04 + vec2(-t * 0.11, t * 0.16)) + vec2(12.3, 6.1), t * 1.13 + 3.1);
  return mix(cA, max(cA, cB * 0.92), 0.65) + min(cA, cB) * 0.45;
}

// ---------------------------------------------------------------------------
// Rotated PCF directional shadows (smoothly fades outside shadow frustum)
// ---------------------------------------------------------------------------
const vec2 POISSON[12] = vec2[12](
  vec2(-0.326, -0.406), vec2(-0.840, -0.074), vec2(-0.696,  0.457),
  vec2(-0.203,  0.621), vec2( 0.962, -0.195), vec2( 0.473, -0.480),
  vec2( 0.519,  0.767), vec2( 0.185, -0.893), vec2( 0.507,  0.064),
  vec2( 0.896,  0.412), vec2(-0.322, -0.933), vec2(-0.792, -0.598)
);

float sampleShadow(vec4 lightSpacePos, float NdotL, float quality) {
  vec3 proj = lightSpacePos.xyz / max(lightSpacePos.w, 1e-5);
  proj = proj * 0.5 + 0.5;

  if (proj.z <= 0.0 || proj.z >= 1.0) return 1.0;

  // Softly fade shadow toward frustum edges so no hard rectangle cuts across East/Hudson River
  vec2 edgeDist = min(proj.xy, 1.0 - proj.xy);
  float edgeFade = smoothstep(0.0, 0.07, min(edgeDist.x, edgeDist.y));
  if (edgeFade <= 0.001) return 1.0;

  vec2 texel = 1.0 / vec2(textureSize(uShadowMap, 0));
  float bias = max(0.00055, 0.0020 * (1.0 - clamp(NdotL, 0.0, 1.0)));

  // Per-pixel rotation angle using interleaved gradient noise to eliminate banding
  float ang = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))) * 2.0 * PI;
  float cs = cos(ang);
  float sn = sin(ang);
  mat2 rot = mat2(cs, -sn, sn, cs);

  float radius = 2.15;
  int taps = quality < 0.70 ? 4 : (quality > 1.20 ? 12 : 8);
  float lit = 0.0;
  for (int i = 0; i < 12; i++) {
    if (i >= taps) break;
    vec2 offs = (rot * POISSON[i]) * texel * radius;
    float d = textureLod(uShadowMap, clamp(proj.xy + offs, 0.001, 0.999), 0.0).r;
    lit += (proj.z - bias <= d) ? 1.0 : 0.0;
  }
  lit /= float(taps);
  return mix(1.0, lit, edgeFade);
}

// ---------------------------------------------------------------------------
// Cook-Torrance microfacet GGX specular helper
// ---------------------------------------------------------------------------
float D_GGX(float NdotH, float rough) {
  float a = rough * rough;
  float a2 = a * a;
  float d = (NdotH * NdotH) * (a2 - 1.0) + 1.0;
  return a2 / max(PI * d * d, 1e-6);
}

float G_SmithSchlick(float NdotV, float NdotL, float rough) {
  float k = (rough + 1.0);
  k = (k * k) * 0.125;
  float g1 = NdotV / max(NdotV * (1.0 - k) + k, 1e-5);
  float g2 = NdotL / max(NdotL * (1.0 - k) + k, 1e-5);
  return g1 * g2;
}

vec3 fresnelSchlick(float cosTheta, vec3 F0) {
  float fc = clamp(1.0 - cosTheta, 0.0, 1.0);
  float fc2 = fc * fc;
  return F0 + (1.0 - F0) * (fc2 * fc2 * fc);
}

// ---------------------------------------------------------------------------
// Analytic sunrise sky dome + reflected wispy clouds + shimmering skyline lights
// ---------------------------------------------------------------------------
vec3 evalSkyReflection(vec3 dir, vec3 sunDir, vec3 sunCol, float sunVis, float t) {
  vec3 rd = normalize(vec3(dir.x, max(dir.y, -0.02), dir.z));
  float elev = clamp(rd.y, 0.0, 1.0);

  // Smooth horizon-to-zenith atmospheric gradient matching skyShaders.js palette
  float horizonBlend = pow(max(1.0 - elev, 1e-5), 2.35);
  vec3 baseSky = mix(uSkyZenith, uSkyHorizon, horizonBlend);

  // Warm rose-coral mid-sky bloom during sunrise/sunset twilight
  float lowSun = smoothstep(-0.08, 0.22, sunDir.y) * (1.0 - smoothstep(0.32, 0.65, sunDir.y));
  float roseOff = (elev - 0.14) / 0.16;
  float roseBand = exp(-(roseOff * roseOff)) * lowSun;
  baseSky += vec3(0.45, 0.16, 0.14) * roseBand * (1.0 - uNightFactor * 0.65);

  // Forward Mie scattering aureole & crisp reflected solar disc
  float sunDot = max(dot(rd, sunDir), 0.0);
  float sdSafe = max(sunDot, 1e-5);
  float sd2 = sunDot * sunDot;
  float mieWide = sd2 * sd2 * sunDot * 0.42;
  float mieMid = pow(sdSafe, 28.0) * 1.15;
  float mieTight = pow(sdSafe, 160.0) * 2.2;
  float sunDisc = smoothstep(0.9986, 0.9996, sunDot) * 5.2;
  baseSky += sunCol * (mieWide + mieMid + mieTight + sunDisc) * sunVis * clamp(uSunIntensity * 0.42, 0.35, 1.9);

  // Delicate drifting high-altitude cirrus streaks tinted blazing peach-gold at sunrise
  if (rd.y > 0.03) {
    vec2 cloudUV = (rd.xz / (rd.y + 0.14)) * 1.25 + vec2(t * 0.018, -t * 0.008);
    float c1 = fbm2(cloudUV);
    float c2 = fbm2(cloudUV * 2.15 + vec2(4.2, -3.1) + t * 0.012);
    float cloudMask = smoothstep(0.46, 0.80, c1 * 0.68 + c2 * 0.32) * smoothstep(0.03, 0.22, rd.y) * (1.0 - smoothstep(0.55, 0.95, rd.y));
    vec3 cloudLit = mix(vec3(0.88, 0.84, 0.90), sunCol * 1.65 + vec3(0.28, 0.10, 0.12), 0.65 * lowSun + 0.35 * sd2);
    cloudLit = mix(cloudLit, vec3(0.10, 0.13, 0.24), uNightFactor * 0.85);
    baseSky = mix(baseSky, cloudLit, cloudMask * 0.58 * mix(1.0, 0.32, uNightFactor));
  }

  return max(baseSky, vec3(0.0));
}

// Shimmering vertical bands of Manhattan/Brooklyn skyscraper silhouettes & dancing window lights
vec3 applySkylineReflection(vec3 skyCol, vec3 reflDir, vec2 worldXZ, float waveGradX, float isFountain, float depth, float t) {
  float openWater = smoothstep(1.3, 4.2, depth) * (1.0 - isFountain);
  if (openWater <= 0.005 || reflDir.y > 0.42) return skyCol;

  // Azimuth around the water horizon with wave-ripple vertical streaking
  float angle = atan(reflDir.x, reflDir.z);
  float shimmer = waveGradX * 0.16;

  // Two parallax skyline layers (tall downtown/midtown spires + waterfront mid-rise)
  float colCoord1 = (angle + shimmer * 0.25) * 44.0 + floor(worldXZ.y * 0.008) * 0.3;
  float id1 = floor(colCoord1);
  float localX1 = fract(colCoord1);
  float h1 = (0.045 + 0.21 * pow(max(hash11(id1 * 13.7 + 1.1), 1e-5), 1.65)) * (0.65 + 0.55 * sin(angle * 3.0 + 0.8));
  float inBldg1 = step(0.08, localX1) * step(localX1, 0.92) * (1.0 - smoothstep(h1 - 0.006, h1 + 0.018, max(reflDir.y, 0.0)));

  float colCoord2 = (angle - shimmer * 0.18) * 76.0 + 19.4;
  float id2 = floor(colCoord2);
  float localX2 = fract(colCoord2);
  float h2 = 0.03 + 0.115 * hash11(id2 * 29.3 + 5.7);
  float inBldg2 = step(0.06, localX2) * step(localX2, 0.94) * (1.0 - smoothstep(h2 - 0.005, h2 + 0.012, max(reflDir.y, 0.0)));

  float silMask = max(inBldg1 * 0.72, inBldg2 * 0.55) * (1.0 - smoothstep(0.0, 0.42, max(reflDir.y, 0.0)));
  if (silMask <= 0.002) return skyCol;

  // Soft twilight/sunrise silhouette darkening (kept luminous, never muddy black)
  vec3 bldgTint = mix(uSkyZenith * 0.22 + vec3(0.02, 0.03, 0.07), vec3(0.015, 0.022, 0.055), uNightFactor);
  // Subtle golden rim-kiss along tops facing sunrise azimuth
  vec2 reflXZ = length(reflDir.xz) > 1e-4 ? normalize(reflDir.xz) : vec2(1.0, 0.0);
  vec2 sunXZ = length(uSunDir.xz) > 1e-4 ? normalize(uSunDir.xz) : vec2(1.0, 0.0);
  float sunAzimuth = max(dot(reflXZ, sunXZ), 0.0);
  bldgTint += uSunColor * (sunAzimuth * sunAzimuth * sunAzimuth) * 0.14 * (1.0 - uNightFactor * 0.75);

  float silStrength = mix(0.28, 0.62, uNightFactor) * openWater;
  vec3 res = mix(skyCol, bldgTint, silMask * silStrength);

  // Dancing warm golden apartment windows + cool office towers + subtle neon ribbons
  float winVisibility = mix(0.32, 1.0, clamp(smoothstep(0.05, 0.75, uNightFactor) + 0.35 * (1.0 - smoothstep(0.05, 0.35, uSunDir.y)), 0.0, 1.0));
  float bandY = floor((max(reflDir.y, 0.0) + sin(t * 2.1 + id1) * 0.004) * 145.0);
  float winHash = hash21(vec2(id1, bandY));
  float winOn = step(0.68, winHash) * smoothstep(0.18, 0.42, localX1) * (1.0 - smoothstep(0.58, 0.82, localX1));
  float ripplePulse = 0.62 + 0.38 * sin(t * 3.8 + worldXZ.y * 0.65 + id1 * 2.3 + waveGradX * 14.0);

  vec3 warmWin = vec3(1.00, 0.72, 0.34);
  vec3 coolWin = vec3(0.64, 0.86, 1.00);
  vec3 neonWin = (fract(id1 * 0.37) > 0.5) ? vec3(1.0, 0.28, 0.55) : vec3(0.22, 0.92, 1.0);
  vec3 lightHue = mix(warmWin, coolWin, step(0.76, hash11(id1 * 7.9 + bandY * 0.13)));
  lightHue = mix(lightHue, neonWin, step(0.94, hash11(id1 * 19.1 + bandY * 0.29)) * 0.9);

  float verticalStreak = exp(-max(reflDir.y, 0.0) * 5.6);
  float winGlow = winOn * inBldg1 * ripplePulse * verticalStreak * winVisibility * openWater;
  res += lightHue * winGlow * mix(0.55, 2.35, uNightFactor);

  return res;
}

void main() {
  vec3 toCam = uCamPos - vWorldPos;
  float dist = length(toCam);
  vec3 V = dist > 1e-5 ? (toCam / dist) : vec3(0.0, 1.0, 0.0);

  vec3 sunDir = length(uSunDir) > 1e-5 ? normalize(uSunDir) : normalize(vec3(0.95, 0.18, 0.22));
  float sunVis = smoothstep(-0.03, 0.07, sunDir.y);
  float quality = clamp(uWaterQuality <= 0.0 ? 1.0 : uWaterQuality, 0.5, 1.5);

  float depth = clamp(vWaterData.x, 0.0, 16.0);
  float shore = clamp(vWaterData.y, 0.0, 1.0);
  float skyLight = clamp(vWaterData.z, 0.08, 1.0);
  float isFountain = smoothstep(13.2, 14.3, vBasePos.y);

  // Detect vertical side faces (e.g. Bethesda Fountain spill curtains) via screen-space derivatives
  vec3 geoCross = cross(dFdx(vWorldPos), dFdy(vWorldPos));
  float geoLen = length(geoCross);
  float geoUpAbs = geoLen > 1e-6 ? abs(geoCross.y / geoLen) : 1.0;
  float isVertical = 1.0 - smoothstep(0.28, 0.58, geoUpAbs);

  // Calmness factor: Central Park ponds & fountains stay serene glassy mirrors; deep rivers chop
  float calmScale = smoothstep(0.6, 5.2, depth) * (1.0 - isFountain * 0.78);
  float distAtten = 1.0 / (1.0 + dist * 0.011 + dist * dist * 0.000035);

  // 1. Multi-octave animated wave normal field
  vec3 wg = sampleWaveGradient(vWorldPos.xz, uTime, calmScale, distAtten, quality);
  vec3 N = normalize(vec3(-wg.x, 1.0, -wg.y));
  if (isVertical > 0.01) {
    // Cascading water sheet ripples on fountain walls
    vec3 sideN = normalize(vec3(sin(vWorldPos.x * 5.0 + uTime * 3.0) * 0.18, 0.35, cos(vWorldPos.z * 5.0 + uTime * 3.0) * 0.18));
    N = normalize(mix(N, sideN, isVertical));
  }

  float NdotV = max(dot(N, V), 0.001);
  float NdotL = max(dot(N, sunDir), 0.0);
  float macroNdotV = max(V.y, 0.08);

  // 2. Directional soft PCF shadow (Brooklyn Bridge towers, cables, One WTC, Central Park trees)
  float shadow = sampleShadow(vLightSpacePos, max(sunDir.y, 0.0), quality);
  float sunLit = shadow * sunVis;

  // 3. Beer-Lambert depth-based crystal absorption & jewel subsurface scattering
  float opticalDepth = depth * mix(1.0, 1.85, pow(max(1.0 - clamp(macroNdotV, 0.0, 1.0), 1e-5), 1.45));
  vec3 sigma = mix(vec3(0.56, 0.19, 0.12), vec3(0.42, 0.13, 0.08), isFountain);
  vec3 transmittance = exp(-sigma * opticalDepth);

  // Shallow turquoise-emerald vs deep sapphire-teal river volume via physical Beer-Lambert transmittance
  vec3 shallowTint = mix(vec3(0.06, 0.44, 0.46), vec3(0.10, 0.58, 0.54), isFountain);
  vec3 deepTint = vec3(0.008, 0.044, 0.102);
  vec3 waterTint = mix(deepTint, shallowTint, transmittance);

  // Ambient sky + sunrise directional volume illumination
  vec3 ambientLight = mix(uSkyZenith, uSkyHorizon, 0.48) * mix(0.62, 0.14, uNightFactor) * skyLight;
  vec3 sunVolume = uSunColor * uSunIntensity * mix(0.10, 0.24, sunLit) * skyLight;
  vec3 bodyColor = waterTint * (ambientLight * 1.15 + sunVolume * 0.90);

  // Internal backlit jade-gold subsurface wave-crest glow when facing sunrise
  vec3 sssDir = normalize(sunDir + N * 0.42);
  float sss = pow(max(dot(-V, sssDir), 1e-5), 3.4) * (0.35 + 0.65 * wg.z);
  vec3 sssColor = mix(vec3(0.05, 0.48, 0.42), vec3(0.55, 0.62, 0.32), 0.35);
  bodyColor += sssColor * uSunColor * uSunIntensity * sss * sunLit * 0.48 * (1.0 - uNightFactor * 0.8);

  // 4. Dual-layer golden underwater caustics shining on shallow beds & Central Park pools
  float causticFade = exp(-depth * 0.34) * smoothstep(0.05, 0.35, depth) * mix(0.28, 1.0, skyLight);
  vec2 refractOff = (sunDir.xz / max(sunDir.y, 0.24)) * depth * 0.36 + N.xz * depth * 0.32;
  float caust = sampleCaustics(vWorldPos.xz + refractOff, uTime, quality);
  vec3 causticCol = mix(vec3(0.32, 0.92, 0.88), uSunColor * 1.25 + vec3(0.28, 0.24, 0.06), 0.58) * (0.45 + 0.55 * transmittance);
  bodyColor += causticCol * caust * causticFade * (0.35 + 1.05 * sunLit) * max(uSunIntensity * 0.36, 0.22) * (1.0 - uNightFactor * 0.88);

  // 5. True Schlick Fresnel (F0 = 0.02, enhanced at grazing sunrise azimuth)
  float goldenHour = smoothstep(-0.04, 0.14, sunDir.y) * (1.0 - smoothstep(0.24, 0.52, sunDir.y));
  float fresnelRaw = fresnelSchlick(NdotV, vec3(0.02)).x;
  vec2 viewFwdXZ = length(V.xz) > 1e-4 ? normalize(-V.xz) : vec2(1.0, 0.0);
  vec2 sunDirXZ = length(sunDir.xz) > 1e-4 ? normalize(sunDir.xz) : vec2(1.0, 0.0);
  float sunAzimuthAlign = max(dot(viewFwdXZ, sunDirXZ), 0.0);
  float fresnel = clamp(fresnelRaw * mix(1.0, 1.48, pow(max(sunAzimuthAlign, 1e-5), 1.45) * mix(0.55, 1.0, goldenHour) * (1.0 - uNightFactor * 0.35)), 0.02, 0.96);
  // Subtle baseline reflection shimmer so flat top-down views & night rivers still gleam richly
  fresnel = max(fresnel, mix(0.085, 0.16, uNightFactor) * skyLight);

  // 6. Procedural sunrise sky + wispy clouds + shimmering Manhattan/Brooklyn skyline reflections
  vec3 R = reflect(-V, N);
  R.y = max(R.y, 0.0);
  vec3 skyRefl = evalSkyReflection(R, sunDir, uSunColor, mix(0.25, 1.0, shadow) * sunVis, uTime);
  skyRefl *= mix(vec3(1.0), vec3(1.16, 1.04, 0.92), goldenHour * 0.72);
  skyRefl = applySkylineReflection(skyRefl, R, vWorldPos.xz, wg.x, isFountain, depth, uTime);
  skyRefl *= mix(0.32, 1.0, skyLight);

  // Combine refracted jewel water body with Fresnel mirror reflection
  vec3 col = mix(bodyColor, skyRefl, fresnel);

  // 7. Blazing Dual-Lobe Cook-Torrance GGX Sun Glitter Path (diamond glints + molten sheen)
  vec3 H = normalize(V + sunDir);
  float NdotH = max(dot(N, H), 0.0);
  float VdotH = max(dot(V, H), 0.0);

  if (NdotL > 0.0 && sunLit > 0.001) {
    // Lobe 1: razor-sharp sparkling diamond glints across tiny wave facets
    float r1 = mix(0.046, 0.028, distAtten);
    float d1 = D_GGX(NdotH, r1);
    float g1 = G_SmithSchlick(NdotV, NdotL, r1);
    vec3 f1 = fresnelSchlick(VdotH, vec3(0.02));
    vec3 specSharp = (d1 * g1 * f1) / max(4.0 * NdotV * NdotL, 0.001);

    // Lobe 2: lush soft golden molten-satin highway across the river
    float r2 = 0.215;
    float d2 = D_GGX(NdotH, r2);
    float g2 = G_SmithSchlick(NdotV, NdotL, r2);
    vec3 specBroad = (d2 * g2 * f1) / max(4.0 * NdotV * NdotL, 0.001);

    vec3 sunRad = uSunColor * uSunIntensity * sunLit * skyLight;
    vec3 broadTint = mix(vec3(1.0), vec3(1.08, 0.94, 0.76), goldenHour);
    vec3 glitter = min(specSharp * NdotL, vec3(16.0)) * mix(0.75, 1.18, goldenHour)
                 + min(specBroad * NdotL, vec3(5.8)) * mix(0.95, 1.55, goldenHour) * broadTint;
    col += sunRad * glitter * (1.0 - isVertical * 0.5);
  }

  // 8. Dynamic point lights (bridge lamps, ferries, Times Square/Brooklyn waterfront glow, NYPD cruisers)
  for (int i = 0; i < 32; i++) {
    if (i >= uPointLightCount) break;
    vec3 lPos = uPointLightPosRad[i].xyz;
    float lRad = max(uPointLightPosRad[i].w, 0.5);
    vec3 lCol = uPointLightColInt[i].rgb;
    float lInt = uPointLightColInt[i].a;

    vec3 toL = lPos - vWorldPos;
    float d2 = dot(toL, toL);
    if (d2 > lRad * lRad) continue;
    float d = sqrt(max(d2, 1e-4));
    vec3 L = toL / d;

    float winT = clamp(1.0 - d / lRad, 0.0, 1.0);
    float win = winT * winT;
    float atten = (win / (1.0 + d2 * 0.085)) * lInt;
    float pNdotL = max(dot(N, L), 0.0);

    // Diffuse soft bounce onto shallow water & foam
    col += waterTint * lCol * atten * pNdotL * 0.35;

    // Shimmering vertical GGX reflection ribbons across waves
    if (pNdotL > 0.0) {
      vec3 pH = normalize(V + L);
      float pNdotH = max(dot(N, pH), 0.0);
      float ps1 = D_GGX(pNdotH, 0.095) * mix(0.36, 0.54, uNightFactor);
      float ps2 = D_GGX(pNdotH, 0.28) * mix(0.28, 0.42, uNightFactor);
      col += lCol * min(atten * (ps1 + ps2) * pNdotL, 7.5);
    }
  }

  // 9. Crisp animated organic shoreline contact foam + subtle open-water whitecaps
  float shoreBase = max(shore, 1.0 - smoothstep(0.05, 1.15, depth));
  float foamNoise1 = fbm2(vWorldPos.xz * 1.15 + vec2(uTime * 0.22, -uTime * 0.17));
  float foamNoise2 = fbm2(ROT_OCT * (vWorldPos.xz * 2.35 + vec2(-uTime * 0.31, uTime * 0.26)) + vec2(8.4, 2.7));
  float lace = smoothstep(0.32, 0.72, foamNoise1 * 0.62 + foamNoise2 * 0.38);

  // Rhythmic lapping waves hugging seawalls, Brooklyn Bridge piers, Liberty Island & Bow Bridge
  float lapWave = sin(shoreBase * 12.0 - uTime * 2.25 + foamNoise1 * 5.0) * 0.5 + 0.5;
  float lapRibbon = smoothstep(0.55, 0.90, lapWave * shoreBase) * lace * 0.72;
  float contactRim = smoothstep(0.52, 0.95, shoreBase) * smoothstep(0.24, 0.62, foamNoise1 * 0.5 + foamNoise2 * 0.5 + shoreBase * 0.38);
  float whitecap = smoothstep(0.68, 0.95, wg.z) * smoothstep(3.2, 7.0, depth) * lace * 0.20 * (1.0 - isFountain);
  float waterfallFoam = isVertical * smoothstep(0.25, 0.75, fbm2(vec2(vWorldPos.x * 2.2 + vWorldPos.z * 2.2, vWorldPos.y * 1.6 + uTime * 3.4)));

  float foamMask = clamp(max(max(contactRim, lapRibbon), max(whitecap, waterfallFoam * 0.85)), 0.0, 1.0);
  vec3 foamLit = ambientLight * 1.25 + uSunColor * uSunIntensity * sunLit * 0.42 + vec3(0.05, 0.07, 0.09) * (1.0 - uNightFactor * 0.8);
  vec3 foamCol = vec3(0.95, 0.96, 0.98) * foamLit * mix(1.0, 0.52, uNightFactor);
  col = mix(col, foamCol, foamMask * 0.86);

  // 10. Physically-motivated alpha: crystal-clear over shallow pools, opaque mirror at depth/grazing
  float baseAlpha = 1.0 - exp(-opticalDepth * 0.62);
  float alpha = clamp(mix(mix(0.38, 0.95, baseAlpha), 0.98, fresnel * 0.78 + foamMask * 0.85), 0.34, 0.98);
  alpha = mix(alpha, max(alpha, 0.48), isFountain * 0.35);
  alpha = max(alpha, isVertical * (0.58 + waterfallFoam * 0.34));

  // 11. Golden aerial perspective fog with Mie forward sun in-scattering
  float fogAmt = clamp(1.0 - exp(-pow(max(dist * max(uFogDensity, 0.0001), 1e-6), 1.38)), 0.0, 1.0);
  float fs = max(dot(-V, sunDir), 0.0);
  float fs2 = fs * fs;
  float fogSunScatter = (fs2 * fs2) * sunVis * (1.0 - uNightFactor * 0.7);
  vec3 finalFogColor = uFogColor + uSunColor * fogSunScatter * 0.45 * clamp(uSunIntensity * 0.35, 0.2, 1.2);

  // Seamless infinite-ocean fade near expanded Minecraft Overworld bounds [-160..608, -160..736]
  float edgeDist = min(min(vWorldPos.x + 160.0, 608.0 - vWorldPos.x), min(vWorldPos.z + 160.0, 736.0 - vWorldPos.z));
  float edgeFade = (1.0 - smoothstep(0.0, 18.0, edgeDist)) * (1.0 - isFountain);
  vec3 horizonSkyCol = mix(finalFogColor, evalSkyReflection(vec3(viewFwdXZ.x, 0.008, viewFwdXZ.y), sunDir, uSunColor, sunVis, uTime), 0.52);
  col = mix(col, finalFogColor, fogAmt);
  col = mix(col, horizonSkyCol, edgeFade * edgeFade * (3.0 - 2.0 * edgeFade));
  alpha = mix(alpha, 1.0, smoothstep(0.0, 0.85, edgeFade) * 0.96);

  // Guard HDR half-float buffer against NaN/Inf bloom explosions
  col = clamp(col, vec3(0.0), vec3(24.0));
  fragColor = vec4(col, alpha);

  // Keep god-ray occlusion buffer clean so sky rays stay crisp between skyscrapers & bridge cables
  fragOcclusion = vec4(0.0);
}
`;
