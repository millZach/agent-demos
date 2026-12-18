// Post-processing, screen-space volumetric god-rays, HDR Karis bloom,
// anamorphic sunrise lens flare, ACES Hill tone mapping & golden-hour grading.
// Pure WebGL2 (GLSL 300 es) — zero external dependencies.

export const POST_VERT = `#version 300 es
precision highp float;

out vec2 vUV;

void main() {
  vec2 pos = vec2(
    (gl_VertexID == 1) ? 3.0 : -1.0,
    (gl_VertexID == 2) ? 3.0 : -1.0
  );
  vUV = pos * 0.5 + 0.5;
  gl_Position = vec4(pos, 0.0, 1.0);
}
`;

export const GODRAYS_VERT = POST_VERT;

export const GODRAYS_FRAG = `#version 300 es
precision highp float;
precision highp sampler2D;

in vec2 vUV;
out vec4 fragColor;

uniform sampler2D uOcclusionTex;
uniform vec2 uSunScreenPos;
uniform vec3 uSunColor;
uniform float uIntensity;
uniform float uSunVisibility;

const int NUM_SAMPLES = 56;
const float DENSITY = 0.92;
const float DECAY = 0.965;
const float WEIGHT = 0.044;
const float MAX_RAY_SPAN = 1.18;

float interleavedGradientNoise(vec2 pixel) {
  return fract(52.9829189 * fract(dot(pixel, vec2(0.06711056, 0.00583715))));
}

vec3 sanitizeHDR(vec3 c) {
  c.r = (c.r >= 0.0) ? min(c.r, 48.0) : 0.0;
  c.g = (c.g >= 0.0) ? min(c.g, 48.0) : 0.0;
  c.b = (c.b >= 0.0) ? min(c.b, 48.0) : 0.0;
  return c;
}

void main() {
  float vis = clamp(uSunVisibility, 0.0, 1.0);
  if (vis <= 0.001 || uIntensity <= 0.001) {
    fragColor = vec4(0.0, 0.0, 0.0, 1.0);
    return;
  }

  // Gentle safety fade if sun drifts far outside the viewport bounds
  vec2 edgeDist = max(max(-uSunScreenPos, uSunScreenPos - 1.0), vec2(0.0));
  float offscreenFade = 1.0 - smoothstep(0.15, 0.85, max(edgeDist.x, edgeDist.y));
  if (offscreenFade <= 0.001) {
    fragColor = vec4(0.0, 0.0, 0.0, 1.0);
    return;
  }

  vec2 toSun = uSunScreenPos - vUV;
  float distToSun = length(toSun);
  vec2 marchVec = (distToSun > MAX_RAY_SPAN)
    ? (toSun / max(distToSun, 1e-5)) * MAX_RAY_SPAN
    : toSun;
  vec2 deltaUV = marchVec * (DENSITY / float(NUM_SAMPLES));

  // Interleaved Gradient Noise per-pixel jitter eliminates radial banding at half-res
  float jitter = interleavedGradientNoise(gl_FragCoord.xy);
  vec2 sampleUV = vUV + deltaUV * jitter;

  vec3 safeSunColor = max(uSunColor, vec3(0.0));
  float sunriseWarmth = clamp((safeSunColor.r - safeSunColor.b) * 1.4, 0.0, 1.0);
  vec3 liquidGold = mix(safeSunColor, vec3(1.0, 0.86, 0.56), 0.40 * sunriseWarmth);
  vec3 warmApricot = mix(safeSunColor, vec3(1.0, 0.58, 0.28), 0.48 * sunriseWarmth);

  float illuminationDecay = 1.0;
  vec3 accum = vec3(0.0);

  for (int i = 0; i < NUM_SAMPLES; i++) {
    sampleUV += deltaUV;

    // Soft border mask prevents edge-clamped sun pixels from smearing across the screen
    vec2 borderMask = smoothstep(vec2(0.0), vec2(0.012), sampleUV)
                    * (vec2(1.0) - smoothstep(vec2(0.988), vec2(1.0), sampleUV));
    float inBounds = borderMask.x * borderMask.y;

    if (inBounds > 0.001) {
      vec3 occ = sanitizeHDR(texture(uOcclusionTex, sampleUV).rgb);
      // Soft per-sample HDR roll-off keeps Manhattanhenge gaps rich without whiteout
      occ = occ / (1.0 + occ * 0.20);

      float t = float(i) / float(NUM_SAMPLES - 1);
      vec3 rayTint = mix(warmApricot, liquidGold, t);
      float occLum = dot(occ, vec3(0.299, 0.587, 0.114));
      vec3 tinted = mix(occ, rayTint * occLum, 0.58);

      accum += tinted * (illuminationDecay * WEIGHT * inBounds);
    }

    illuminationDecay *= DECAY;
  }

  float radialFalloff = mix(1.0, 0.42, smoothstep(0.0, 1.15, distToSun));
  vec3 rays = accum * radialFalloff * uIntensity * vis * offscreenFade;

  // Smooth ceiling compression preserves fine shafts while preventing sun-core clipping
  float peak = max(rays.r, max(rays.g, rays.b));
  rays = rays / (1.0 + peak * 0.22);

  fragColor = vec4(max(rays, vec3(0.0)), 1.0);
}
`;

export const BLOOM_EXTRACT_FRAG = `#version 300 es
precision highp float;
precision highp sampler2D;

in vec2 vUV;
out vec4 fragColor;

uniform sampler2D uSceneTex;
uniform float uThreshold;
uniform float uKnee;

vec3 sanitizeHDR(vec3 c) {
  c.r = (c.r >= 0.0) ? min(c.r, 48.0) : 0.0;
  c.g = (c.g >= 0.0) ? min(c.g, 48.0) : 0.0;
  c.b = (c.b >= 0.0) ? min(c.b, 48.0) : 0.0;
  return c;
}

vec3 softThreshold(vec3 color, float threshold, float knee) {
  float br = max(color.r, max(color.g, color.b));
  float rq = clamp(br - threshold + knee, 0.0, 2.0 * knee);
  rq = (rq * rq) / (4.0 * knee);
  float contrib = max(rq, br - threshold) / max(br, 1e-5);
  return min(color * contrib, vec3(12.0));
}

float karisWeight(vec3 c) {
  float luma = dot(c, vec3(0.2126, 0.7152, 0.0722));
  return 1.0 / (1.0 + luma * 0.35);
}

void main() {
  vec2 texSize = vec2(max(textureSize(uSceneTex, 0), ivec2(1)));
  vec2 texel = 1.0 / texSize;

  float threshold = max(uThreshold, 0.0);
  float knee = max(uKnee, 0.0001);

  // 5-tap Karis-averaged box filter suppresses shimmering specular water & glass fireflies
  vec3 c0 = softThreshold(sanitizeHDR(texture(uSceneTex, vUV).rgb), threshold, knee);
  vec3 c1 = softThreshold(sanitizeHDR(texture(uSceneTex, vUV + vec2(-texel.x, -texel.y)).rgb), threshold, knee);
  vec3 c2 = softThreshold(sanitizeHDR(texture(uSceneTex, vUV + vec2( texel.x, -texel.y)).rgb), threshold, knee);
  vec3 c3 = softThreshold(sanitizeHDR(texture(uSceneTex, vUV + vec2(-texel.x,  texel.y)).rgb), threshold, knee);
  vec3 c4 = softThreshold(sanitizeHDR(texture(uSceneTex, vUV + vec2( texel.x,  texel.y)).rgb), threshold, knee);

  float w0 = 0.28 * karisWeight(c0);
  float w1 = 0.18 * karisWeight(c1);
  float w2 = 0.18 * karisWeight(c2);
  float w3 = 0.18 * karisWeight(c3);
  float w4 = 0.18 * karisWeight(c4);

  float wSum = max(w0 + w1 + w2 + w3 + w4, 1e-5);
  vec3 bloom = (c0 * w0 + c1 * w1 + c2 * w2 + c3 * w3 + c4 * w4) / wSum;

  fragColor = vec4(max(bloom, vec3(0.0)), 1.0);
}
`;

export const BLOOM_BLUR_FRAG = `#version 300 es
precision highp float;
precision highp sampler2D;

in vec2 vUV;
out vec4 fragColor;

uniform sampler2D uInputTex;
uniform vec2 uTexelSize;
uniform vec2 uDirection;

// Exact 9-tap separable Gaussian (sigma = 1.75) folded into 5 bilinear hardware taps:
//   w0 = 0.230070
//   w12 = w1 + w2 = 0.315154, offset12 = 1.379942
//   w34 = w3 + w4 = 0.069812, offset34 = 3.241796
//   sum = w0 + 2 * (w12 + w34) = 1.000000
void main() {
  vec2 stepUV = uTexelSize * uDirection;

  vec3 result = texture(uInputTex, vUV).rgb * 0.230070;
  result += texture(uInputTex, vUV + stepUV * 1.379942).rgb * 0.315154;
  result += texture(uInputTex, vUV - stepUV * 1.379942).rgb * 0.315154;
  result += texture(uInputTex, vUV + stepUV * 3.241796).rgb * 0.069812;
  result += texture(uInputTex, vUV - stepUV * 3.241796).rgb * 0.069812;

  fragColor = vec4(max(result, vec3(0.0)), 1.0);
}
`;

export const COMPOSITE_FRAG = `#version 300 es
precision highp float;
precision highp sampler2D;

in vec2 vUV;
out vec4 fragColor;

uniform sampler2D uSceneTex;
uniform sampler2D uBloomTex;
uniform sampler2D uGodRaysTex;
uniform float uBloomIntensity;
uniform float uGodRaysIntensity;
uniform float uExposure;
uniform vec2 uSunScreenPos;
uniform float uSunVisibility;
uniform vec3 uSunColor;
uniform float uTime;
uniform float uNightFactor;

// Stephen Hill ACES RRT+ODT fit (sRGB -> AP1 -> filmic curve -> sRGB)
const mat3 ACES_INPUT = mat3(
  0.59719, 0.07600, 0.02840,
  0.35458, 0.90834, 0.13383,
  0.04823, 0.01566, 0.83777
);

const mat3 ACES_OUTPUT = mat3(
   1.60475, -0.10208, -0.00327,
  -0.53108,  1.10813, -0.07276,
  -0.07367, -0.00605,  1.07602
);

vec3 sanitizeHDR(vec3 c) {
  c.r = (c.r >= 0.0) ? min(c.r, 64.0) : 0.0;
  c.g = (c.g >= 0.0) ? min(c.g, 64.0) : 0.0;
  c.b = (c.b >= 0.0) ? min(c.b, 64.0) : 0.0;
  return c;
}

vec3 rrtAndOdtFit(vec3 v) {
  vec3 a = v * (v + 0.0245786) - 0.000090537;
  vec3 b = v * (0.983729 * v + 0.4329510) + 0.238081;
  return a / b;
}

vec3 acesFilm(vec3 color) {
  color = max(color, vec3(0.0));
  color = ACES_INPUT * color;
  color = rrtAndOdtFit(color);
  color = ACES_OUTPUT * color;
  return clamp(color, 0.0, 1.0);
}

float interleavedGradientNoise(vec2 pixel) {
  return fract(52.9829189 * fract(dot(pixel, vec2(0.06711056, 0.00583715))));
}

float bokehDisc(vec2 p, float radius) {
  float d = length(p) / max(radius, 1e-4);
  float body = (1.0 - smoothstep(0.12, 1.0, d)) * 0.45;
  float ringDelta = (d - 0.78) * 6.5;
  float rim = exp(-(ringDelta * ringDelta)) * 0.55;
  return clamp(body + rim, 0.0, 1.0) * (1.0 - smoothstep(0.86, 1.12, d));
}

void main() {
  vec2 sceneSize = vec2(max(textureSize(uSceneTex, 0), ivec2(1)));
  float aspect = sceneSize.x / sceneSize.y;

  vec3 scene = sanitizeHDR(texture(uSceneTex, vUV).rgb);
  vec3 bloom = sanitizeHDR(texture(uBloomTex, vUV).rgb);
  vec3 godRays = sanitizeHDR(texture(uGodRaysTex, vUV).rgb);

  vec3 color = scene
    + bloom * max(uBloomIntensity, 0.0)
    + godRays * max(uGodRaysIntensity, 0.0);

  // Subtle anamorphic golden sunrise lens flare, film halation & 2 bokeh ghosts
  float sunVis = clamp(uSunVisibility, 0.0, 1.0);
  float nightMix = clamp(uNightFactor, 0.0, 1.0);
  vec3 safeSunColor = max(uSunColor, vec3(0.0));

  if (sunVis > 0.001 && nightMix < 0.96) {
    vec2 edgeDist = max(max(-uSunScreenPos, uSunScreenPos - 1.0), vec2(0.0));
    float frameFade = 1.0 - smoothstep(0.05, 0.42, max(edgeDist.x, edgeDist.y));

    // Probe god-rays texture near the sun so opaque skyscrapers naturally occlude flares
    vec2 probeUV = clamp(uSunScreenPos, vec2(0.015), vec2(0.985));
    float occEnergy = dot(sanitizeHDR(texture(uGodRaysTex, probeUV).rgb), vec3(0.299, 0.587, 0.114));
    occEnergy += dot(sanitizeHDR(texture(uGodRaysTex, probeUV + vec2( 0.014, 0.0)).rgb), vec3(0.299, 0.587, 0.114));
    occEnergy += dot(sanitizeHDR(texture(uGodRaysTex, probeUV + vec2(-0.014, 0.0)).rgb), vec3(0.299, 0.587, 0.114));
    occEnergy += dot(sanitizeHDR(texture(uGodRaysTex, probeUV + vec2(0.0,  0.018)).rgb), vec3(0.299, 0.587, 0.114));
    occEnergy += dot(sanitizeHDR(texture(uGodRaysTex, probeUV + vec2(0.0, -0.018)).rgb), vec3(0.299, 0.587, 0.114));
    occEnergy *= 0.2;
    float occGate = smoothstep(0.015, 0.36, occEnergy);

    // Subtle organic shimmer without flicker
    float shimmer = 0.97 + 0.03 * sin(uTime * 0.7);
    float flareStrength = sunVis * frameFade * occGate * (1.0 - nightMix * 0.82) * shimmer;

    if (flareStrength > 0.001) {
      vec2 sunDelta = vUV - uSunScreenPos;
      vec2 aspectScale = vec2(aspect, 1.0);
      vec2 sunAspect = sunDelta * aspectScale;

      // 1) Delicate horizontal golden anamorphic streak (subtle Panavision cyan tip tint)
      float streakY = exp(-abs(sunDelta.y) * 68.0);
      float streakX = exp(-abs(sunDelta.x) * 3.1);
      float coreY = exp(-abs(sunDelta.y) * 210.0);
      float coreX = exp(-abs(sunDelta.x) * 1.9);
      vec3 goldTint = mix(safeSunColor, vec3(1.0, 0.86, 0.58), 0.44);
      vec3 streakTint = mix(goldTint, vec3(0.76, 0.89, 1.0), smoothstep(0.20, 0.68, abs(sunDelta.x)) * 0.22);
      vec3 anamorphic = streakTint * (streakY * streakX * 0.14 + coreY * coreX * 0.12);

      // 2) Soft warm Kodak-style halation around the solar horizon
      float sunDist2 = dot(sunAspect, sunAspect);
      vec3 halationTint = mix(safeSunColor, vec3(1.0, 0.64, 0.36), 0.38);
      vec3 halation = halationTint * exp(-sunDist2 * 5.2) * 0.075;

      // 3) Two tasteful circular warm bokeh ghosts along the sun-to-center axis
      vec2 axis = vec2(0.5) - uSunScreenPos;
      vec2 ghost1Pos = uSunScreenPos + axis * 1.38;
      vec2 ghost2Pos = uSunScreenPos + axis * 1.92;
      float g1 = bokehDisc((vUV - ghost1Pos) * aspectScale, 0.056);
      float g2 = bokehDisc((vUV - ghost2Pos) * aspectScale, 0.032);
      vec3 ghosts = mix(safeSunColor, vec3(1.0, 0.78, 0.48), 0.42) * g1 * 0.048
                  + mix(safeSunColor, vec3(1.0, 0.62, 0.56), 0.46) * g2 * 0.034;

      color += (anamorphic + halation + ghosts) * flareStrength;
    }
  }

  // Exposure & ACES Filmic Tone Mapping (Stephen Hill fit)
  float exposure = max(uExposure, 0.01);
  vec3 mapped = acesFilm(color * exposure);

  // Subtle golden-hour cinematic color grading:
  //   warm liquid-gold highlights, rich velvet sapphire shadows, punchy emerald foliage
  float lum = dot(mapped, vec3(0.2126, 0.7152, 0.0722));
  float sunriseWarmth = clamp((safeSunColor.r - safeSunColor.b) * 1.3, 0.15, 1.0);
  float goldenAmount = (1.0 - nightMix * 0.72) * sunriseWarmth;

  float shadowWeight = pow(max(1.0 - lum, 1e-5), 2.2) * 0.42;
  float highlightWeight = smoothstep(0.28, 0.92, lum) * 0.52 * goldenAmount;

  vec3 shadowTint = mix(vec3(0.955, 0.976, 1.045), vec3(0.920, 0.956, 1.075), nightMix);
  vec3 highlightTint = mix(vec3(1.0, 1.0, 1.0), vec3(1.050, 1.006, 0.930), goldenAmount);

  mapped *= mix(vec3(1.0), shadowTint, shadowWeight);
  mapped *= mix(vec3(1.0), highlightTint, highlightWeight);

  // Preserve punchy natural emerald greens for Central Park lawns and canopies
  float greenMask = smoothstep(0.0, 0.18, mapped.g - max(mapped.r, mapped.b)) * (1.0 - nightMix * 0.5);
  mapped.g *= 1.0 + greenMask * 0.085;
  mapped.b *= 1.0 - greenMask * 0.025;

  // Gentle micro-contrast S-curve + selective vibrance (avoids clipping neon)
  mapped = clamp(mapped, 0.0, 1.0);
  mapped = mix(mapped, mapped * mapped * (3.0 - 2.0 * mapped), 0.10);
  float postLum = dot(mapped, vec3(0.2126, 0.7152, 0.0722));
  float maxC = max(mapped.r, max(mapped.g, mapped.b));
  float minC = min(mapped.r, min(mapped.g, mapped.b));
  float sat = maxC - minC;
  mapped = mix(vec3(postLum), mapped, 1.0 + (1.0 - sat) * 0.14);
  mapped = clamp(mapped, 0.0, 1.0);

  // Subtle aspect-aware cinematic edge vignette
  vec2 vigUV = vUV * 2.0 - 1.0;
  vigUV.x *= mix(1.0, aspect * 0.72, 0.5);
  float vig = clamp(1.0 - dot(vigUV, vigUV) * 0.068, 0.80, 1.0);
  mapped *= vig;

  // Linear -> sRGB gamma with triangular IGN 1/255 dithering (zero sky gradient banding)
  vec3 lin = max(mapped, vec3(0.0));
  vec3 srgb = vec3(
    lin.r > 0.0 ? pow(lin.r, 1.0 / 2.2) : 0.0,
    lin.g > 0.0 ? pow(lin.g, 1.0 / 2.2) : 0.0,
    lin.b > 0.0 ? pow(lin.b, 1.0 / 2.2) : 0.0
  );
  float d1 = interleavedGradientNoise(gl_FragCoord.xy);
  float d2 = interleavedGradientNoise(gl_FragCoord.xy + vec2(17.3, 31.7));
  srgb += ((d1 + d2) - 1.0) * (1.0 / 255.0);

  fragColor = vec4(clamp(srgb, 0.0, 1.0), 1.0);
}
`;
