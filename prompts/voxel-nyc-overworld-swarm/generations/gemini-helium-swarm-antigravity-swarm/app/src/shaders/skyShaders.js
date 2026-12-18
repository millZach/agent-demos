// Atmospheric Scattering Sky Dome & Volumetric Voxel Cumulus Cloud Shaders
// Pure WebGL2 GLSL 300 es — MRT outputs:
//   location 0: fragColor     (HDR scene radiance)
//   location 1: fragOcclusion (sun disc + tight Mie halo / cloud dimming for god rays)

export const SKY_VERT = `#version 300 es
precision highp float;

uniform vec3 uCamRight;
uniform vec3 uCamUp;
uniform vec3 uCamForward;
uniform float uTanHalfFov;
uniform float uAspect;

out vec3 vRayDir;

void main() {
    // Oversized fullscreen triangle (gl_VertexID 0, 1, 2) — zero VBO required.
    vec2 pos;
    if (gl_VertexID == 0) {
        pos = vec2(-1.0, -1.0);
    } else if (gl_VertexID == 1) {
        pos = vec2(3.0, -1.0);
    } else {
        pos = vec2(-1.0, 3.0);
    }

    gl_Position = vec4(pos, 0.9999, 1.0);
    vRayDir = uCamForward
        + uCamRight * (pos.x * uAspect * uTanHalfFov)
        + uCamUp * (pos.y * uTanHalfFov);
}
`;

export const SKY_FRAG = `#version 300 es
precision highp float;

uniform vec3 uSunDir;
uniform vec3 uSunColor;
uniform float uSunIntensity;
uniform vec3 uSkyZenith;
uniform vec3 uSkyHorizon;
uniform float uTime;
uniform float uNightFactor;
uniform float uCloudDensity;

in vec3 vRayDir;

layout(location = 0) out vec4 fragColor;
layout(location = 1) out vec4 fragOcclusion;

float hash21(vec2 p) {
    p = fract(p * vec2(123.34, 456.21));
    p += dot(p, p + 45.32);
    return fract(p.x * p.y);
}

float hash31(vec3 p) {
    p = fract(p * vec3(0.1031, 0.1030, 0.0973));
    p += dot(p, p.yxz + 33.33);
    return fract((p.x + p.y) * p.z);
}

float noise2(vec2 p) {
    vec2 i = floor(p);
    vec2 f = fract(p);
    vec2 u = f * f * (3.0 - 2.0 * f);
    float a = hash21(i);
    float b = hash21(i + vec2(1.0, 0.0));
    float c = hash21(i + vec2(0.0, 1.0));
    float d = hash21(i + vec2(1.0, 1.0));
    return mix(mix(a, b, u.x), mix(c, d, u.x), u.y);
}

float fbmCirrus(vec2 p) {
    float v = 0.0;
    float amp = 0.52;
    mat2 rot = mat2(0.84, 0.54, -0.54, 0.84);
    for (int i = 0; i < 5; i++) {
        v += amp * noise2(p);
        p = rot * p * 2.07 + vec2(13.7, 7.1);
        amp *= 0.50;
    }
    return v;
}

float henyeyGreenstein(float cosTheta, float g) {
    float g2 = g * g;
    float denom = max(1.0 + g2 - 2.0 * g * cosTheta, 0.0005);
    return (1.0 - g2) / (4.0 * 3.14159265 * pow(denom, 1.5));
}

void main() {
    vec3 dir = normalize(vRayDir);
    vec3 sunDir = normalize(uSunDir);
    vec3 moonDir = -sunDir;

    float y = dir.y;
    float absY = max(y, 0.0);
    float sunDot = dot(dir, sunDir);
    float sunDotClamped = max(sunDot, 0.0);
    float moonDot = max(dot(dir, moonDir), 0.0);
    float sunElev = sunDir.y;

    float night = clamp(uNightFactor, 0.0, 1.0);
    // Golden hour peaks around sunrise/sunset (elev 0.0..0.28)
    float golden = (1.0 - smoothstep(0.18, 0.58, sunElev))
                 * smoothstep(-0.18, 0.04, sunElev);
    float twilight = smoothstep(-0.22, -0.02, sunElev)
                   * (1.0 - smoothstep(0.02, 0.24, sunElev));
    float dayFactor = smoothstep(0.12, 0.50, sunElev);
    float sunVisibleUp = smoothstep(-0.08, 0.05, sunElev);

    // Horizon azimuth alignment toward and opposite the sun
    vec2 dirXZ = normalize(dir.xz + vec2(1e-5, 0.0));
    vec2 sunXZ = normalize(sunDir.xz + vec2(1e-5, 0.0));
    float azAlign = max(dot(dirXZ, sunXZ), 0.0);
    float azAnti = max(-dot(dirXZ, sunXZ), 0.0);

    // Physically-inspired multi-band sunrise Rayleigh/Mie sky gradient
    // Keep upper sky deeply saturated sapphire-indigo so ACES never washes it out to pale beige!
    float hCurve = pow(1.0 - clamp(absY, 0.0, 1.0), 3.65);
    float midBand = exp(-pow((absY - 0.16) / 0.135, 2.0));
    float lowBand = exp(-pow(absY / 0.072, 2.0));
    float ultraLow = exp(-pow(absY / 0.028, 2.0));

    // Base driven by renderer uniforms so time-of-day stays coherent
    vec3 baseZenith = uSkyZenith;
    vec3 baseHorizon = uSkyHorizon;

    // Deep saturated twilight sapphire -> royal magenta-violet -> fiery coral -> molten amber-gold
    vec3 sunriseZenith = vec3(0.022, 0.052, 0.245);
    vec3 sunriseMidViolet = vec3(0.42, 0.13, 0.36);
    vec3 sunriseCoral = vec3(1.24, 0.30, 0.17);
    vec3 sunriseGoldHorizon = vec3(2.38, 0.72, 0.14);

    // Azimuth-dependent horizon: blazing amber-gold toward the sun, cool sapphire-rose opposite
    vec3 sunSideHorizon = mix(baseHorizon, vec3(1.52, 0.56, 0.19), golden * 0.72);
    vec3 antiSideHorizon = mix(baseHorizon, vec3(0.32, 0.30, 0.54), golden * 0.65);
    vec3 horizonCol = mix(antiSideHorizon, sunSideHorizon, pow(azAlign, 0.85));
    vec3 zenithCol = mix(baseZenith, sunriseZenith, golden * 0.78);

    vec3 sky = mix(zenithCol, horizonCol, hCurve);

    // Mid-sky rose-violet & fiery coral-salmon atmospheric bloom
    sky += sunriseMidViolet * midBand * golden * 0.56 * (0.48 + 0.52 * azAlign);
    sky += sunriseCoral * lowBand * golden * (0.18 + 0.82 * pow(azAlign, 1.5)) * 0.92;

    // Molten liquid amber-gold eruption right along the sunward horizon
    vec3 effectiveSunCol = mix(uSunColor, vec3(1.0, 0.64, 0.20), golden * 0.62);
    float sunIntensitySafe = max(uSunIntensity, 0.35);
    sky += sunriseGoldHorizon * ultraLow * golden * pow(azAlign, 2.2) * (0.55 + 0.45 * sunVisibleUp);

    // Anti-solar "Belt of Venus" dusky rose band above cool Earth shadow (western sky at sunrise)
    float beltBand = exp(-pow((absY - 0.10) / 0.062, 2.0));
    float earthShadow = 1.0 - smoothstep(0.0, 0.088, absY);
    vec3 beltPink = vec3(0.68, 0.23, 0.38) * (0.35 + 0.65 * golden);
    vec3 earthIndigo = vec3(0.055, 0.092, 0.245);
    sky = mix(sky, earthIndigo, earthShadow * azAnti * (golden * 0.58 + twilight * 0.42));
    sky += beltPink * beltBand * azAnti * (golden * 0.52 + twilight * 0.32);

    // Broad warm pre-dawn / twilight horizon rim
    sky += vec3(1.12, 0.28, 0.12) * exp(-absY * 14.0) * twilight * (0.20 + 0.80 * pow(azAlign, 2.0)) * 0.78;

    // Multi-lobe forward Mie scattering aureole around the rising sun (rich amber-orange, never washed cream)
    float hgBroad = henyeyGreenstein(sunDot, 0.66);
    float mie8 = pow(max(sunDotClamped, 0.0001), 8.0);
    float mie32 = pow(max(sunDotClamped, 0.0001), 36.0);
    float mie64 = pow(max(sunDotClamped, 0.0001), 80.0);
    float mie320 = pow(max(sunDotClamped, 0.0001), 240.0);

    vec3 mieCol = mix(vec3(1.0, 0.82, 0.54), vec3(1.32, 0.42, 0.08), golden * 0.78);
    float miePower = (0.42 + 0.92 * golden + 0.24 * dayFactor) * sunVisibleUp;
    sky += mieCol * (hgBroad * 0.48 + mie8 * 0.46) * miePower * (0.55 + 0.30 * sunIntensitySafe * 0.25);
    sky += mix(effectiveSunCol, vec3(1.95, 0.82, 0.18), 0.58) * (mie32 * 0.68 + mie64 * 1.15) * miePower;
    sky += vec3(2.85, 1.85, 0.76) * mie320 * (1.20 + 1.05 * golden) * sunVisibleUp;

    // Crisp HDR solar disc with gentle limb softening (unmistakable radiant centerpiece!)
    float discHorizonMask = smoothstep(-0.045, 0.012, y);
    float sunDiscOuter = smoothstep(0.99835, 0.99925, sunDot);
    float sunDiscCore = smoothstep(0.99908, 0.99962, sunDot);
    vec3 sunDiscColor = mix(vec3(1.0, 0.62, 0.20), vec3(1.0, 0.95, 0.78), sunDiscCore);
    float sunDiscGain = mix(14.0, 23.0, golden) * sunVisibleUp * (1.0 - night * 0.86);
    sky += sunDiscColor * (sunDiscOuter * 0.52 + sunDiscCore * 0.95) * sunDiscGain * discHorizonMask;

    // Subtle poetic moon disc at night / pre-dawn
    float moonMask = smoothstep(0.0, 0.05, y) * smoothstep(0.15, 0.68, night);
    float moonDisc = smoothstep(0.99915, 0.99945, moonDot);
    float moonGlow = pow(max(moonDot, 0.0001), 64.0) * 0.28 + pow(max(moonDot, 0.0001), 8.0) * 0.06;
    float moonCrater = 0.82 + 0.18 * noise2(dir.xy * 65.0 + dir.z * 40.0);
    sky += vec3(0.68, 0.80, 1.0) * moonGlow * moonMask;
    sky += vec3(0.92, 0.95, 1.05) * moonDisc * moonCrater * 2.2 * moonMask;

    // Twinkling starfield + whisper of Milky Way fading in smoothly at night / deep dawn
    float starVis = clamp(night * 1.15 + twilight * 0.45 + golden * 0.18, 0.0, 1.0);
    starVis *= smoothstep(0.03, 0.32, y);
    // Hide stars right next to the blazing sun
    starVis *= (1.0 - smoothstep(0.55, 0.96, sunDot) * sunVisibleUp);
    if (starVis > 0.01) {
        vec3 sDir = dir * 210.0;
        vec3 cell = floor(sDir);
        vec3 f = fract(sDir) - 0.5;
        float rnd = hash31(cell);
        if (rnd > 0.986) {
            vec3 jitter = vec3(
                hash31(cell + 17.3),
                hash31(cell + 43.1),
                hash31(cell + 91.7)
            ) - 0.5;
            float d = length(f - jitter * 0.55);
            float twinkle = 0.68 + 0.32 * sin(uTime * (2.2 + rnd * 4.5) + rnd * 91.0);
            float b = (1.0 - smoothstep(0.02, 0.22, d)) * pow((rnd - 0.986) / 0.014, 1.8) * twinkle;
            vec3 starTint = mix(vec3(0.75, 0.85, 1.0), vec3(1.0, 0.91, 0.78), hash31(cell + 7.9));
            sky += starTint * b * starVis * 1.9;
        }
        // Subtle diagonal Milky Way dust glow at dark night
        float mwBand = exp(-pow(dot(dir, normalize(vec3(0.42, 0.55, -0.72))) * 3.8, 2.0));
        float mwNoise = fbmCirrus(dir.xz / (absY + 0.35) * 2.2 + vec2(3.1, -1.7));
        sky += vec3(0.08, 0.11, 0.22) * mwBand * smoothstep(0.32, 0.85, mwNoise) * night * 0.55 * smoothstep(0.05, 0.35, y);
    }

    // High-altitude wispy procedural cirrus clouds painted in burning salmon-coral-gold
    float cirrusAlpha = 0.0;
    float cirrusFade = smoothstep(0.055, 0.24, y) * (1.0 - smoothstep(0.92, 1.0, y) * 0.15);
    float cirrusDensityScale = mix(0.55, 1.15, clamp(uCloudDensity, 0.0, 1.6));
    if (cirrusFade > 0.005 && uCloudDensity > 0.01) {
        vec2 cUV = dir.xz / (absY + 0.24);
        vec2 drift = vec2(uTime * 0.010, uTime * 0.004);
        // Fine wind-swept mare's-tail filaments (crisp, never smeared grey)
        vec2 warp = vec2(
            fbmCirrus(cUV * 0.85 + drift * 0.7),
            fbmCirrus(cUV * 0.85 + vec2(5.2, 1.3) - drift * 0.5)
        );
        float c1 = fbmCirrus(cUV * vec2(1.25, 2.35) + warp * 0.65 + drift);
        float c2 = fbmCirrus(cUV * vec2(2.65, 1.30) - warp * 0.42 + drift * 1.35);
        float wisps = c1 * 0.66 + c2 * 0.34;
        cirrusAlpha = smoothstep(0.56, 0.84, wisps) * cirrusFade * 0.48 * cirrusDensityScale;
        cirrusAlpha = clamp(cirrusAlpha, 0.0, 0.54);

        // Luminous coral-rose-gold filaments glowing vividly against deep twilight sapphire
        float fwdCirrus = pow(max(sunDotClamped, 0.0001), 2.8);
        float coreCirrus = pow(max(sunDotClamped, 0.0001), 14.0);
        vec3 cirrusLitDay = vec3(1.12, 1.09, 1.05);
        vec3 cirrusLitSunrise = mix(vec3(0.92, 0.28, 0.34), vec3(2.05, 0.76, 0.24), fwdCirrus * 0.82 + 0.18);
        cirrusLitSunrise += vec3(1.85, 0.96, 0.38) * coreCirrus * 0.85;
        vec3 cirrusLitNight = vec3(0.06, 0.09, 0.18) + vec3(0.18, 0.25, 0.42) * moonGlow * 2.0;

        vec3 cirrusColor = mix(cirrusLitDay, cirrusLitSunrise, golden * 0.96 + twilight * 0.55);
        cirrusColor = mix(cirrusColor, cirrusLitNight, night * 0.88);
        float thickShade = smoothstep(0.58, 0.88, wisps);
        cirrusColor *= mix(1.18, 0.74, thickShade * (1.0 - fwdCirrus * 0.60));

        sky = mix(sky, cirrusColor, cirrusAlpha);
    }

    // Tight glowing amber atmospheric mist band along the horizon (zero beige wash!)
    float mistBand = exp(-abs(y) * 26.0);
    vec3 mistSun = mix(uSkyHorizon, vec3(1.82, 0.66, 0.20), golden * 0.72);
    vec3 mistAnti = mix(uSkyHorizon, vec3(0.46, 0.28, 0.46), golden * 0.68);
    vec3 mistTint = mix(mistAnti, mistSun, pow(azAlign, 1.1));
    mistTint = mix(mistTint, vec3(0.05, 0.07, 0.15), night * 0.78);
    sky = mix(sky, mistTint, mistBand * (0.24 + 0.22 * golden));

    // Soft below-horizon mirror fill so gaps/edges never turn black
    if (y < 0.0) {
        vec3 underColor = mix(mistTint * 0.68, vec3(0.03, 0.04, 0.095), night * 0.75);
        sky = mix(sky, underColor, 1.0 - smoothstep(-0.26, 0.0, y));
    }

    // MRT Attachment 1: Pure sun disc + rich tight golden Mie halo for breathtaking god rays
    float occHorizon = smoothstep(-0.08, 0.022, y);
    float occSunTight = pow(max(sunDotClamped, 0.0001), 52.0) * 1.95;
    float occSunMid = pow(max(sunDotClamped, 0.0001), 10.0) * 0.68;
    float occCirrusAtten = 1.0 - cirrusAlpha * 0.22;
    float occAmt = (sunDiscOuter * 4.6 + sunDiscCore * 6.4 + occSunTight + occSunMid)
                 * occHorizon * occCirrusAtten * sunVisibleUp * (1.0 - night * 0.96);

    vec3 occTint = mix(vec3(1.0, 0.84, 0.56), vec3(1.18, 0.62, 0.20), golden * 0.72);
    vec3 occColor = occTint * occAmt;

    fragColor = vec4(max(sky, vec3(0.0)), 1.0);
    fragOcclusion = vec4(max(occColor, vec3(0.0)), 1.0);
}
`;

export const CLOUDS_VERT = `#version 300 es
precision highp float;

layout(location = 0) in vec3 aPos;

uniform mat4 uViewProj;

out vec3 vWorldPos;

void main() {
    vWorldPos = aPos;
    gl_Position = uViewProj * vec4(aPos, 1.0);
}
`;

export const CLOUDS_FRAG = `#version 300 es
precision highp float;

uniform vec3 uCamPos;
uniform vec3 uSunDir;
uniform vec3 uSunColor;
uniform vec3 uSkyZenith;
uniform vec3 uSkyHorizon;
uniform float uTime;
uniform float uCloudDensity;
uniform float uNightFactor;

in vec3 vWorldPos;

layout(location = 0) out vec4 fragColor;
layout(location = 1) out vec4 fragOcclusion;

float hash21(vec2 p) {
    p = fract(p * vec2(127.1, 311.7));
    p += dot(p, p + 34.5);
    return fract(p.x * p.y);
}

float vnoise(vec2 p) {
    vec2 i = floor(p);
    vec2 f = fract(p);
    vec2 u = f * f * (3.0 - 2.0 * f);
    return mix(
        mix(hash21(i), hash21(i + vec2(1.0, 0.0)), u.x),
        mix(hash21(i + vec2(0.0, 1.0)), hash21(i + vec2(1.0, 1.0)), u.x),
        u.y
    );
}

float cloudCoverage(vec2 xz) {
    // Broad drifting cumulus banks + playful smaller scattered puffs
    vec2 p = xz * 0.0052;
    float base = vnoise(p) * 0.58 + vnoise(p * 2.15 + vec2(7.3, -4.1)) * 0.28 + vnoise(p * 4.2 - vec2(2.7, 9.5)) * 0.14;
    return base;
}

// Minecraft-styled voxel cloud height profile in [0..1] inside a 20-unit voxel block grid
float sampleVoxelCloud(vec3 p, vec2 wind, float densityCtrl, out float voxelHeight) {
    vec2 shifted = p.xz + wind;
    const float cellSize = 20.0;
    vec2 cellCenter = (floor(shifted / cellSize) + 0.5) * cellSize;
    float cov = cloudCoverage(cellCenter);
    float threshold = mix(0.62, 0.38, clamp(densityCtrl * 0.62, 0.0, 1.0));
    float strength = smoothstep(threshold, threshold + 0.14, cov);
    if (strength <= 0.001) {
        voxelHeight = 0.0;
        return 0.0;
    }

    // Crisp stepped iconic Minecraft cumulus height (1, 2, or 3 layers thick!)
    float layers = strength > 0.66 ? 1.0 : (strength > 0.32 ? 0.68 : 0.40);
    voxelHeight = layers;

    float localY = (p.y - 134.0) / 11.5; // cloud slab y = 134..145.5
    if (localY < 0.0 || localY > layers) {
        return 0.0;
    }

    // Crisp beveled edge on voxel block borders
    vec2 cellFrac = abs(fract(shifted / cellSize) - 0.5);
    float edgeMask = 1.0 - smoothstep(0.47, 0.50, max(cellFrac.x, cellFrac.y)) * 0.08;
    return clamp(strength * 1.18, 0.0, 1.0) * edgeMask;
}

void main() {
    if (uCloudDensity <= 0.005) {
        discard;
    }

    vec3 rayVec = vWorldPos - uCamPos;
    float rayLen = length(rayVec);
    if (rayLen < 0.001) discard;
    vec3 rayDir = rayVec / rayLen;

    // Intersect ray with voxel cloud deck slab [134.0, 145.0]
    if (abs(rayDir.y) < 0.015) discard;
    float t0 = (134.0 - uCamPos.y) / rayDir.y;
    float t1 = (145.0 - uCamPos.y) / rayDir.y;
    float tNear = max(min(t0, t1), 0.0);
    float tFar = max(t0, t1);
    if (tFar <= 0.0 || tNear > 1250.0) discard;

    // Clamp max march segment so grazing rays stay super fast & silky
    tFar = min(tFar, tNear + 180.0);

    vec3 sunDir = normalize(uSunDir);
    float sunElev = sunDir.y;
    float sunDot = max(dot(rayDir, sunDir), 0.0);
    float night = clamp(uNightFactor, 0.0, 1.0);
    float golden = (1.0 - smoothstep(0.18, 0.58, sunElev))
                 * smoothstep(-0.18, 0.04, sunElev);
    float sunVisible = smoothstep(-0.08, 0.06, sunElev);

    vec2 wind = vec2(uTime * 1.65, uTime * 0.52);

    const int STEPS = 16;
    float dt = (tFar - tNear) / float(STEPS);
    float jitter = hash21(gl_FragCoord.xy) * dt;

    float accumAlpha = 0.0;
    vec3 accumColor = vec3(0.0);
    float firstHitDist = tFar;
    bool hitAny = false;

    // Forward Mie silver-gold lining phase
    float silverPhase = pow(max(sunDot, 0.0001), 6.0) * 0.95
                      + pow(max(sunDot, 0.0001), 22.0) * 1.55;

    for (int i = 0; i < STEPS; i++) {
        float t = tNear + (float(i) + 0.35) * dt + jitter * 0.30;
        vec3 p = uCamPos + rayDir * t;

        float voxH = 0.0;
        float dens = sampleVoxelCloud(p, wind, uCloudDensity, voxH);
        if (dens <= 0.001) continue;

        if (!hitAny) {
            firstHitDist = t;
            hitAny = true;
        }

        // Approximate voxel face normal (crisp underside vs vertical side wall vs sunlit top)
        float eps = 1.4;
        float hDummy = 0.0;
        float dPX = sampleVoxelCloud(p + vec3(eps, 0.0, 0.0), wind, uCloudDensity, hDummy);
        float dNX = sampleVoxelCloud(p - vec3(eps, 0.0, 0.0), wind, uCloudDensity, hDummy);
        float dPZ = sampleVoxelCloud(p + vec3(0.0, 0.0, eps), wind, uCloudDensity, hDummy);
        float dNZ = sampleVoxelCloud(p - vec3(0.0, 0.0, eps), wind, uCloudDensity, hDummy);
        float dPY = sampleVoxelCloud(p + vec3(0.0, 1.3, 0.0), wind, uCloudDensity, hDummy);
        float dNY = sampleVoxelCloud(p - vec3(0.0, 1.3, 0.0), wind, uCloudDensity, hDummy);
        vec3 normal = normalize(vec3(dNX - dPX, dNY - dPY, dNZ - dPZ) + vec3(0.0, -0.18, 0.0));

        // 3-step self-shadowing march toward the sun
        float shadowDens = 0.0;
        for (int s = 1; s <= 3; s++) {
            vec3 sp = p + sunDir * (float(s) * 10.5);
            if (sp.y <= 146.0 && sp.y >= 133.5) {
                shadowDens += sampleVoxelCloud(sp, wind, uCloudDensity, hDummy);
            }
        }
        float sunTrans = exp(-shadowDens * 1.28);

        float relY = clamp((p.y - 134.0) / 11.5, 0.0, 1.0);
        float nDotL = clamp(dot(normal, sunDir) * 0.5 + 0.5, 0.0, 1.0);
        float undersideGlow = clamp((-normal.y) * 0.5 + 0.5, 0.0, 1.0) * (1.0 - relY * 0.58);

        // Crisp high-contrast Makoto Shinkai / BSL palette (zero muddy grey!)
        vec3 sunRimDay = vec3(1.24, 1.20, 1.15);
        vec3 shadeDay = vec3(0.36, 0.48, 0.74);

        vec3 sunRimSunrise = mix(vec3(1.85, 0.50, 0.22), vec3(2.45, 1.08, 0.28), sunTrans * 0.72 + clamp(silverPhase * 0.22, 0.0, 0.28));
        vec3 bellySunrise = mix(vec3(1.32, 0.36, 0.26), vec3(2.15, 0.68, 0.18), clamp(sunDot * 1.25 + 0.12, 0.0, 1.0));
        vec3 shadeSunrise = vec3(0.14, 0.10, 0.27);

        vec3 litNight = vec3(0.10, 0.13, 0.25);
        vec3 shadeNight = vec3(0.025, 0.036, 0.085);

        vec3 dayCol = mix(shadeDay, sunRimDay, clamp(nDotL * sunTrans * 0.92 + relY * 0.38, 0.0, 1.0));
        vec3 riseCol = mix(shadeSunrise, bellySunrise, undersideGlow * 0.85 * sunVisible);
        riseCol = mix(riseCol, sunRimSunrise, clamp((nDotL * sunTrans * 0.82 + silverPhase * 0.48) * sunVisible, 0.0, 1.0));
        // Burning spun-gold silver lining on backlit cumulus rims
        riseCol += vec3(2.15, 0.96, 0.30) * silverPhase * exp(-dens * 1.15) * sunVisible * 0.68;

        vec3 nightCol = mix(shadeNight, litNight, clamp(relY * 0.48 + 0.28, 0.0, 1.0));

        vec3 sampleCol = mix(dayCol, riseCol, golden * 0.96);
        sampleCol = mix(sampleCol, nightCol, night * 0.88);

        // Sculpted solid-feeling Minecraft cumulus puffs
        float stepAlpha = clamp(dens * 0.88 * (dt / 10.0), 0.0, 0.96);
        stepAlpha = clamp(stepAlpha * (1.28 + 0.35 * relY), 0.0, 0.96);

        accumColor += (1.0 - accumAlpha) * sampleCol * stepAlpha;
        accumAlpha += (1.0 - accumAlpha) * stepAlpha;
        if (accumAlpha > 0.97) break;
    }

    if (accumAlpha < 0.008) discard;

    // Gentle distance alpha fade so clouds stay crisp over Manhattan & dissolve cleanly far out
    float horizDist = length((uCamPos + rayDir * firstHitDist).xz - uCamPos.xz);
    float distFade = 1.0 - smoothstep(420.0, 1180.0, horizDist);
    float steepFade = smoothstep(0.015, 0.075, abs(rayDir.y));
    float finalAlpha = clamp(accumAlpha * distFade * steepFade * 0.95, 0.0, 0.95);
    if (finalAlpha < 0.008) discard;

    vec3 finalCol = accumColor / max(accumAlpha, 0.001);
    // Keep sunrise color rich instead of washing distant clouds into beige haze
    vec3 horizonGlow = mix(uSkyHorizon, vec3(1.55, 0.56, 0.20), golden * 0.62);
    horizonGlow = mix(horizonGlow, vec3(0.04, 0.06, 0.13), night * 0.84);
    finalCol = mix(horizonGlow, finalCol, mix(0.68, 1.0, distFade));

    // MRT Attachment 1: Thick clouds occlude sun disc cleanly; thin sunlit rims transmit a whisper of god-rays
    float rimTransmit = (1.0 - finalAlpha) * pow(max(sunDot, 0.0001), 10.0) * 0.35 * sunVisible * (1.0 - night);
    vec3 occTint = mix(vec3(1.0, 0.82, 0.52), uSunColor, 0.4);

    fragColor = vec4(max(finalCol, vec3(0.0)), finalAlpha);
    fragOcclusion = vec4(occTint * rimTransmit, finalAlpha);
}
`;
