// Master Voxel World, Shadow & Instanced Entity PBR Shaders
// Pure WebGL2 GLSL 300 es — MRT outputs on WORLD & ENTITY:
//   location 0: fragColor     (HDR scene radiance)
//   location 1: fragOcclusion (black occlusion mask for crisp volumetric god rays)

export const WORLD_VERT = `#version 300 es
precision highp float;

layout(location = 0) in vec3 aPos;
layout(location = 1) in vec2 aUV;
layout(location = 2) in vec2 aFaceLayer; // x: faceIndex (0..5), y: texLayer (0..194)
layout(location = 3) in vec4 aLight;     // x: ao, y: skyLight, z: blockLight, w: materialFlag (0=solid, 1=foliage, 2=glass, 3=emissive)

uniform mat4 uViewProj;
uniform mat4 uLightViewProj;
uniform float uTime;

out vec3 vWorldPos;
out vec2 vUV;
flat out float vFaceIndex;
flat out float vTexLayer;
out float vAO;
out float vSkyLight;
out float vBlockLight;
flat out float vMatFlag;
out vec4 vLightSpacePos;

void main() {
    vec3 pos = aPos;
    float matFlag = aLight.w;

    // Gentle living breeze sway for foliage leaves (Central Park, street trees, cherry blossoms)
    if (matFlag > 0.5 && matFlag < 1.5) {
        float phase = pos.x * 0.43 + pos.z * 0.37 + pos.y * 0.21;
        float gust = 0.65 + 0.35 * sin(uTime * 0.45 + pos.x * 0.06 - pos.z * 0.05);
        pos.x += (sin(uTime * 1.65 + phase) * 0.048 + sin(uTime * 3.3 + phase * 2.1) * 0.018) * gust;
        pos.z += (cos(uTime * 1.38 + phase * 1.15) * 0.042 + cos(uTime * 2.9 + phase * 1.7) * 0.015) * gust;
        pos.y += sin(uTime * 2.2 + phase * 0.9) * 0.014 * gust;
    }

    vWorldPos = pos;
    vUV = aUV;
    vFaceIndex = aFaceLayer.x;
    vTexLayer = aFaceLayer.y;
    vAO = clamp(aLight.x, 0.0, 1.0);
    vSkyLight = clamp(aLight.y, 0.0, 1.0);
    vBlockLight = clamp(aLight.z, 0.0, 1.0);
    vMatFlag = matFlag;
    vLightSpacePos = uLightViewProj * vec4(pos, 1.0);

    gl_Position = uViewProj * vec4(pos, 1.0);
}
`;

export const WORLD_FRAG = `#version 300 es
precision highp float;
precision highp int;
precision highp sampler2D;
precision highp sampler2DArray;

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
uniform float uEmissiveBoost;

uniform sampler2DArray uAlbedoArray;
uniform sampler2DArray uNormalArray;
uniform sampler2DArray uPbrArray;
uniform sampler2D uShadowMap;

uniform vec4 uPointLightPosRad[32];
uniform vec4 uPointLightColInt[32];
uniform int uPointLightCount;

in vec3 vWorldPos;
in vec2 vUV;
flat in float vFaceIndex;
flat in float vTexLayer;
in float vAO;
in float vSkyLight;
in float vBlockLight;
flat in float vMatFlag;
in vec4 vLightSpacePos;

layout(location = 0) out vec4 fragColor;
layout(location = 1) out vec4 fragOcclusion;

const float PI = 3.14159265359;

const vec2 POISSON_16[16] = vec2[16](
    vec2(-0.94201624, -0.39906216),
    vec2( 0.94558609, -0.76890725),
    vec2(-0.09418410, -0.92938870),
    vec2( 0.34495938,  0.29387760),
    vec2(-0.91588581,  0.45771432),
    vec2(-0.81544232, -0.87912464),
    vec2(-0.38277543,  0.27676845),
    vec2( 0.97484398,  0.75648379),
    vec2( 0.44323325, -0.97511554),
    vec2( 0.53742981, -0.47373420),
    vec2(-0.26496911, -0.41893023),
    vec2( 0.79197514,  0.19090188),
    vec2(-0.24188840,  0.99706507),
    vec2(-0.81409955,  0.91437590),
    vec2( 0.19984126,  0.78641367),
    vec2( 0.14383161, -0.14100790)
);

float hash21(vec2 p) {
    p = fract(p * vec2(123.34, 456.21));
    p += dot(p, p + 45.32);
    return fract(p.x * p.y);
}

float noise2(vec2 p) {
    vec2 i = floor(p);
    vec2 f = fract(p);
    vec2 u = f * f * (3.0 - 2.0 * f);
    return mix(
        mix(hash21(i), hash21(i + vec2(1.0, 0.0)), u.x),
        mix(hash21(i + vec2(0.0, 1.0)), hash21(i + vec2(1.0, 1.0)), u.x),
        u.y
    );
}

float interleavedGradientNoise(vec2 px) {
    return fract(52.9829189 * fract(dot(px, vec2(0.06711056, 0.00583715))));
}

vec3 getFaceNormal(int faceIdx) {
    if (faceIdx == 0) return vec3( 1.0,  0.0,  0.0);
    if (faceIdx == 1) return vec3(-1.0,  0.0,  0.0);
    if (faceIdx == 2) return vec3( 0.0,  1.0,  0.0);
    if (faceIdx == 3) return vec3( 0.0, -1.0,  0.0);
    if (faceIdx == 4) return vec3( 0.0,  0.0,  1.0);
    return vec3(0.0, 0.0, -1.0);
}

void getFallbackTB(int faceIdx, out vec3 T, out vec3 B) {
    if (faceIdx == 0) { T = vec3(0.0, 0.0, -1.0); B = vec3(0.0, 1.0, 0.0); return; }
    if (faceIdx == 1) { T = vec3(0.0, 0.0,  1.0); B = vec3(0.0, 1.0, 0.0); return; }
    if (faceIdx == 2) { T = vec3(1.0, 0.0,  0.0); B = vec3(0.0, 0.0, -1.0); return; }
    if (faceIdx == 3) { T = vec3(1.0, 0.0,  0.0); B = vec3(0.0, 0.0,  1.0); return; }
    if (faceIdx == 4) { T = vec3(1.0, 0.0,  0.0); B = vec3(0.0, 1.0,  0.0); return; }
    T = vec3(-1.0, 0.0, 0.0); B = vec3(0.0, 1.0, 0.0);
}

mat3 computeFaceTBN(vec3 worldPos, vec2 uv, int faceIdx, vec3 Ng) {
    vec3 dp1 = dFdx(worldPos);
    vec3 dp2 = dFdy(worldPos);
    vec2 duv1 = dFdx(uv);
    vec2 duv2 = dFdy(uv);

    float det = duv1.x * duv2.y - duv1.y * duv2.x;
    vec3 T;
    vec3 B;
    if (abs(det) > 1e-7) {
        float invDet = 1.0 / det;
        T = (dp1 * duv2.y - dp2 * duv1.y) * invDet;
        T = T - Ng * dot(Ng, T);
        if (dot(T, T) > 1e-8) {
            T = normalize(T);
            B = (dp2 * duv1.x - dp1 * duv2.x) * invDet;
            B = B - Ng * dot(Ng, B);
            B = dot(B, B) > 1e-8 ? normalize(B) : cross(Ng, T);
        } else {
            getFallbackTB(faceIdx, T, B);
        }
    } else {
        getFallbackTB(faceIdx, T, B);
    }
    return mat3(T, B, Ng);
}

// Cook-Torrance microfacet BRDF
float distributionGGX(float NdotH, float roughness) {
    float a = roughness * roughness;
    float a2 = a * a;
    float denom = NdotH * NdotH * (a2 - 1.0) + 1.0;
    return a2 / max(PI * denom * denom, 0.0001);
}

float geometrySchlickGGX(float NdotV, float roughness) {
    float r = roughness + 1.0;
    float k = (r * r) * 0.125;
    return NdotV / max(NdotV * (1.0 - k) + k, 0.0001);
}

float geometrySmith(float NdotV, float NdotL, float roughness) {
    return geometrySchlickGGX(NdotV, roughness) * geometrySchlickGGX(NdotL, roughness);
}

vec3 fresnelSchlick(float cosTheta, vec3 F0) {
    return F0 + (vec3(1.0) - F0) * pow(max(1.0 - cosTheta, 0.0001), 5.0);
}

vec3 fresnelSchlickRoughness(float cosTheta, vec3 F0, float roughness) {
    return F0 + (max(vec3(1.0 - roughness), F0) - F0) * pow(max(1.0 - cosTheta, 0.0001), 5.0);
}

float computeShadowPCF(vec3 Ng, vec3 sunDir, bool isFoliage) {
    vec3 proj = vLightSpacePos.xyz / max(vLightSpacePos.w, 0.0001);
    proj = proj * 0.5 + 0.5;

    // Outside shadow frustum: gently trust skylight instead of hard cutoff
    float edgeDist = max(abs(proj.x - 0.5), abs(proj.y - 0.5));
    if (edgeDist > 0.495 || proj.z > 1.0 || proj.z < 0.0) {
        return mix(0.25, 1.0, vSkyLight);
    }

    float nDotL = clamp(dot(Ng, sunDir), 0.0, 1.0);
    float bias = max(0.0006, 0.0029 * (1.0 - nDotL));
    if (isFoliage) {
        bias = max(bias, 0.0026);
    }

    vec2 texelSize = 1.0 / vec2(textureSize(uShadowMap, 0));
    float angle = interleavedGradientNoise(gl_FragCoord.xy) * 6.2831853;
    float s = sin(angle);
    float c = cos(angle);
    mat2 rot = mat2(c, -s, s, c);

    // Soft silky penumbra radius widens subtly at low grazing sunrise
    float spread = mix(2.35, 1.55, clamp(sunDir.y * 2.5, 0.0, 1.0));
    float visibility = 0.0;
    for (int i = 0; i < 16; i++) {
        vec2 offset = (rot * POISSON_16[i]) * texelSize * spread;
        float depth = texture(uShadowMap, proj.xy + offset).r;
        visibility += (proj.z - bias <= depth) ? 1.0 : 0.0;
    }
    visibility /= 16.0;

    // Graceful fade out near shadow map perimeter
    float edgeFade = smoothstep(0.43, 0.495, edgeDist);
    return mix(visibility, mix(0.25, 1.0, vSkyLight), edgeFade);
}

// Analytical sunrise/day/night sky + skyline silhouette environment reflection for glass & metal
vec3 evalEnvironmentReflection(vec3 R, vec3 sunDir, float golden, float night, float roughness, bool isGlass) {
    float rY = R.y;
    float absY = max(rY, 0.0);
    float sunDot = max(dot(R, sunDir), 0.0);
    float sunUp = smoothstep(-0.08, 0.06, sunDir.y);

    vec3 zenithCol = mix(uSkyZenith, vec3(0.025, 0.06, 0.26), golden * 0.68);
    vec3 horizonCol = mix(uSkyHorizon, vec3(1.68, 0.66, 0.22), golden * 0.64);
    float hCurve = pow(1.0 - clamp(absY, 0.0, 1.0), 3.0);
    vec3 env = mix(zenithCol, horizonCol, hCurve);

    // Rose-coral mid-sky sunrise reflection band
    float midGlow = exp(-pow((absY - 0.15) / 0.14, 2.0));
    env += vec3(1.18, 0.34, 0.24) * midGlow * golden * 0.62;

    // Reflected solar glint & Mie aureole blurred smoothly by surface roughness
    float glintPow = mix(220.0, 8.0, roughness * roughness);
    float aureole = pow(max(sunDot, 0.0001), 12.0) * 0.65 * (0.45 + 0.55 * golden);
    float disc = pow(max(sunDot, 0.0001), glintPow) * mix(7.5, 0.85, roughness);
    vec3 sunTint = mix(uSunColor, vec3(1.0, 0.74, 0.36), golden * 0.5);
    env += sunTint * (aureole + disc) * sunUp * (1.0 - night * 0.92);

    // Mirrored Manhattan skyline band & warm glittering distant windows on skyscraper glass!
    if (isGlass && rY > -0.22 && rY < 0.24) {
        float az = atan(R.z, R.x);
        float towerH = 0.04 + 0.14 * hash21(vec2(floor(az * 14.0), 3.7));
        float inTower = 1.0 - smoothstep(towerH - 0.02, towerH + 0.02, rY);
        vec3 citySil = mix(vec3(0.08, 0.10, 0.18), vec3(0.24, 0.14, 0.18), golden * 0.7);
        // Subtle reflected warm/cool skyscraper window twinkles
        vec2 wCell = vec2(az * 110.0, rY * 140.0);
        float winHash = hash21(floor(wCell));
        float winOn = step(0.84 - night * 0.22, winHash) * smoothstep(-0.18, 0.0, -rY + towerH);
        vec3 winGlow = mix(vec3(1.6, 0.95, 0.42), vec3(0.55, 0.88, 1.35), step(0.95, winHash));
        citySil += winGlow * winOn * mix(0.35, 1.25, night);
        env = mix(env, citySil, inTower * 0.52 * smoothstep(-0.22, -0.02, rY));
    }

    // Ground bounce tint for downward-facing glass/metal reflections
    if (rY < 0.0) {
        vec3 streetBounce = mix(vec3(0.16, 0.13, 0.12), vec3(0.38, 0.22, 0.14), golden * 0.7);
        streetBounce = mix(streetBounce, vec3(0.05, 0.05, 0.09), night * 0.78);
        env = mix(env, streetBounce, (1.0 - smoothstep(-0.35, 0.0, rY)) * 0.78);
    }

    return env;
}

void main() {
    int faceIdx = int(floor(vFaceIndex + 0.5));
    int matFlag = int(floor(vMatFlag + 0.5));
    bool isFoliage = (matFlag == 1);
    bool isGlass = (matFlag == 2);
    bool isEmissiveFlag = (matFlag == 3);

    vec3 texCoord = vec3(vUV, vTexLayer);
    vec4 rawAlbedo = texture(uAlbedoArray, texCoord);

    if (isFoliage && rawAlbedo.a < 0.45) {
        discard;
    }
    if (rawAlbedo.a < 0.02) {
        discard;
    }

    vec4 normalSample = texture(uNormalArray, texCoord);
    vec4 pbrSample = texture(uPbrArray, texCoord);

    // sRGB -> linear
    vec3 albedo = pow(max(rawAlbedo.rgb, vec3(0.0)), vec3(2.2));
    float roughness = clamp(pbrSample.r, 0.04, 1.0);
    float metallic = clamp(pbrSample.g, 0.0, 1.0);
    float emissive = clamp(pbrSample.b, 0.0, 1.0);
    float wetness = clamp(pbrSample.a, 0.0, 1.0);

    vec3 Ng = getFaceNormal(faceIdx);
    mat3 tbn = computeFaceTBN(vWorldPos, vUV, faceIdx, Ng);

    vec3 toCam = uCamPos - vWorldPos;
    float dist = length(toCam);
    vec3 V = dist > 0.0001 ? toCam / dist : vec3(0.0, 1.0, 0.0);

    // Fade micro-normal bump slightly at extreme distance to prevent pixel shimmer
    float normalFade = 1.0 - smoothstep(95.0, 260.0, dist);
    vec3 tangentN = normalSample.xyz * 2.0 - 1.0;
    tangentN.xy *= mix(0.32, 1.0, normalFade);
    vec3 N = normalize(tbn * tangentN);

    // Soften foliage cube shading so Central Park canopies read as lush volumetric crowns
    if (isFoliage) {
        N = normalize(mix(N, vec3(0.0, 1.0, 0.0), 0.34));
        roughness = max(roughness, 0.62);
    }

    float detailAO = mix(0.76, 1.0, normalSample.a);

    // Subtle organic wet puddle sheen on Manhattan asphalt & Brooklyn cobblestones
    float puddleNoise = noise2(vWorldPos.xz * 0.11) * 0.65 + noise2(vWorldPos.xz * 0.29 + 4.3) * 0.35;
    float puddleMask = 0.0;
    if (faceIdx == 2 && wetness > 0.06) {
        puddleMask = smoothstep(0.46, 0.72, puddleNoise) * wetness;
        roughness = mix(roughness, 0.08, puddleMask * 0.85);
        albedo *= mix(1.0, 0.76, puddleMask * 0.55); // darkened wet stone/asphalt
    }

    // Mirror-grade curtain-wall glass defaults
    if (isGlass) {
        roughness = min(roughness, 0.16);
        metallic = max(metallic, 0.36);
    }

    vec3 sunDir = normalize(uSunDir);
    float sunElev = sunDir.y;
    float night = clamp(uNightFactor, 0.0, 1.0);
    float golden = (1.0 - smoothstep(0.18, 0.58, sunElev))
                 * smoothstep(-0.18, 0.04, sunElev);
    float sunVisible = smoothstep(-0.06, 0.06, sunElev) * (1.0 - night * 0.92);

    float NdotV = max(dot(N, V), 0.001);
    float NdotL = max(dot(N, sunDir), 0.0);

    vec3 F0 = mix(vec3(isGlass ? 0.06 : 0.04), albedo, metallic);

    // --- 1. Direct Sunlight with 16-tap Rotated Poisson-Disc Soft Shadows ---
    float shadow = 0.0;
    vec3 directSun = vec3(0.0);
    if (sunVisible > 0.005) {
        shadow = computeShadowPCF(Ng, sunDir, isFoliage);
        vec3 sunRad = mix(uSunColor, vec3(1.0, 0.66, 0.26), golden * 0.48) * max(uSunIntensity, 0.0) * sunVisible;

        if (NdotL > 0.001) {
            vec3 H = normalize(V + sunDir);
            float NdotH = max(dot(N, H), 0.0);
            float HdotV = max(dot(H, V), 0.0);

            float D = distributionGGX(NdotH, roughness);
            float G = geometrySmith(NdotV, NdotL, roughness);
            vec3 F = fresnelSchlick(HdotV, F0);
            vec3 kD = (vec3(1.0) - F) * (1.0 - metallic);

            vec3 spec = (D * G * F) / max(4.0 * NdotV * NdotL, 0.001);
            // Keep specular glint from turning noisy-hot on extreme grazing facets
            spec = min(spec, vec3(14.0));
            directSun += (kD * albedo / PI + spec) * sunRad * NdotL * shadow;
        }

        // Luminous foliage subsurface back-scattering (sun glowing through Central Park leaves!)
        if (isFoliage) {
            float wrapDiff = clamp((dot(N, sunDir) + 0.45) / 1.45, 0.0, 1.0);
            float backScatter = pow(clamp(dot(V, -sunDir), 0.0, 1.0), 2.8);
            float sssShadow = mix(0.28, 1.0, shadow);
            vec3 sssTint = mix(albedo * vec3(1.25, 1.35, 0.45), vec3(1.05, 0.72, 0.25), golden * 0.48);
            directSun += sssTint * sunRad * (backScatter * 0.85 + wrapDiff * 0.16) * sssShadow * 0.68;
        }
    }

    // --- 2. Hemisphere Sky + Warm Urban Ground Bounce GI (Warm vs Cool contrast!) ---
    float ao = mix(0.26, 1.0, pow(max(vAO, 0.001), 1.35)) * detailAO;
    float skyFactor = mix(0.16, 1.0, pow(max(vSkyLight, 0.001), 1.45));

    vec3 sunHorizDir = normalize(vec3(sunDir.x, 0.0, sunDir.z) + vec2(1e-4, 0.0).xyx);
    float eastBias = clamp(dot(N, sunHorizDir) * 0.5 + 0.5, 0.0, 1.0);
    float skyUp = N.y * 0.5 + 0.5;

    vec3 coolSkyFill = mix(uSkyZenith, vec3(0.18, 0.29, 0.62), 0.35 + golden * 0.42);
    vec3 warmSkyFill = mix(uSkyHorizon, vec3(1.28, 0.56, 0.24), golden * 0.66);
    vec3 skyIrradiance = mix(coolSkyFill, warmSkyFill, eastBias * (0.45 + 0.45 * golden));

    vec3 groundBounce = mix(vec3(0.18, 0.15, 0.13), vec3(0.42, 0.24, 0.14), golden * 0.65);
    groundBounce = mix(groundBounce, vec3(0.05, 0.06, 0.12), night * 0.78);

    float hemiStrength = mix(0.72, 0.28, night);
    vec3 hemiIrr = mix(groundBounce, skyIrradiance, skyUp) * hemiStrength;
    // Slight night-time moonlight & ambient city bounce so Manhattan silhouettes stay readable
    hemiIrr += vec3(0.09, 0.12, 0.24) * night * (0.45 + 0.55 * skyUp);

    vec3 ambientDiffuse = albedo * (1.0 - metallic * 0.85) * hemiIrr * ao * skyFactor;

    // --- 3. Environment Reflection (Skyscraper Curtain-Wall Glass, Metal & Wet Streets) ---
    vec3 R = reflect(-V, N);
    float envStrength = clamp(metallic * 0.92 + (isGlass ? 0.88 : 0.0) + puddleMask * 0.72 + (1.0 - roughness) * 0.28, 0.0, 1.0);
    vec3 envColor = evalEnvironmentReflection(R, sunDir, golden, night, roughness, isGlass);
    vec3 F_env = fresnelSchlickRoughness(NdotV, F0, roughness);
    vec3 envRefl = envColor * F_env * envStrength * mix(0.22, 1.0, skyFactor) * mix(0.55, 1.0, ao);

    // --- 4. Warm Voxel Blocklight (Streetlamps, Windows, Neon, Torch spill!) ---
    float bl = pow(max(vBlockLight, 0.0), 1.75);
    float blBoost = mix(0.68, 1.55, max(night, golden * 0.52));
    vec3 warmBlockCol = vec3(1.52, 0.84, 0.36);
    vec3 blockLit = albedo * warmBlockCol * bl * blBoost * mix(0.65, 1.0, ao);

    // --- 5. Dynamic Point Lights (Car headlights, Flashing NYPD red/blue, Neon, Torch) ---
    vec3 dynamicLit = vec3(0.0);
    for (int i = 0; i < 32; i++) {
        if (i >= uPointLightCount) break;
        vec4 lp = uPointLightPosRad[i];
        vec4 lc = uPointLightColInt[i];
        vec3 toL = lp.xyz - vWorldPos;
        float rad = max(lp.w, 0.01);
        float d2 = dot(toL, toL);
        if (d2 >= rad * rad) continue;

        float d = sqrt(max(d2, 0.0001));
        vec3 L = toL / d;
        float ndl = max(dot(N, L), 0.0);
        if (ndl <= 0.001 && !isFoliage) continue;

        float window = clamp(1.0 - d / rad, 0.0, 1.0);
        float atten = (window * window) / (1.0 + 0.08 * d2);
        vec3 lightRad = lc.rgb * lc.a * atten;

        float diffTerm = isFoliage ? max(dot(N, L) * 0.6 + 0.4, 0.0) : ndl;
        vec3 H = normalize(V + L);
        float ndh = max(dot(N, H), 0.0);
        float hdv = max(dot(H, V), 0.0);
        float D = distributionGGX(ndh, roughness);
        float G = geometrySmith(NdotV, max(ndl, 0.05), roughness);
        vec3 F = fresnelSchlick(hdv, F0);
        vec3 spec = min((D * G * F) / max(4.0 * NdotV * max(ndl, 0.05), 0.01), vec3(8.0));

        // Wet cobblestones & glass catch neon/NYPD sirens gorgeously!
        float specScale = 1.0 + puddleMask * 1.45;
        dynamicLit += ((vec3(1.0) - F) * (1.0 - metallic) * albedo / PI + spec * specScale) * lightRad * diffTerm;
    }

    // --- 6. HDR Emissive Glow (Times Square LEDs, Lit Windows, Lamps, Torch) ---
    float emisVal = emissive;
    if (isEmissiveFlag && emisVal < 0.25) {
        emisVal = 0.85;
    }
    float emisBoost = (uEmissiveBoost > 0.001) ? uEmissiveBoost : mix(1.3, 2.35, max(night, golden * 0.35));
    float dayScale = mix(1.0, 0.72, smoothstep(0.28, 0.65, sunElev) * (1.0 - night));
    vec3 emissiveGlow = albedo * emisVal * emisBoost * dayScale * 2.25;

    vec3 color = directSun + ambientDiffuse + envRefl + blockLit + dynamicLit + emissiveGlow;

    // --- 7. Golden Aerial Perspective Fog + Mie Sun In-Scattering ---
    vec3 viewDir = dist > 0.0001 ? -V : vec3(0.0, 0.0, 1.0);
    float fogFactor = 1.0 - exp(-pow(dist * max(uFogDensity, 0.0), 1.38));
    // Gentle low-altitude valley mist pooling softly around rivers & Central Park avenues
    float heightMist = exp(-max(vWorldPos.y - 10.0, 0.0) * 0.016);
    fogFactor = clamp(fogFactor * (0.58 + 0.48 * heightMist), 0.0, 0.92);

    float fogSunDot = pow(max(dot(viewDir, sunDir), 0.0001), 4.5);
    vec3 fogBase = mix(uFogColor, vec3(0.38, 0.31, 0.52), golden * 0.48 * (1.0 - fogSunDot));
    vec3 fogGold = mix(uSunColor, vec3(1.85, 0.76, 0.24), golden * 0.72) * (0.80 + 0.55 * sunVisible);
    vec3 fogFinal = mix(fogBase, fogGold, fogSunDot * (0.62 + 0.34 * golden) * sunVisible);
    fogFinal = mix(fogFinal, vec3(0.035, 0.050, 0.110), night * 0.82);

    color = mix(color, fogFinal, fogFactor);

    // Alpha handling for translucent clear glass vs opaque blocks
    float outAlpha = 1.0;
    if (isGlass && rawAlbedo.a < 0.98) {
        float glassFres = fresnelSchlick(NdotV, vec3(0.08)).r;
        outAlpha = clamp(mix(rawAlbedo.a, 0.92, glassFres), 0.22, 0.96);
    }

    fragColor = vec4(max(color, vec3(0.0)), outAlpha);
    // Solid geometry outputs black to location 1 so volumetric god rays are sharply occluded!
    fragOcclusion = vec4(0.0, 0.0, 0.0, outAlpha);
}
`;

export const SHADOW_VERT = `#version 300 es
precision highp float;

layout(location = 0) in vec3 aPos;
layout(location = 1) in vec2 aUV;
layout(location = 2) in vec2 aFaceLayer;
layout(location = 3) in vec4 aLight;

uniform mat4 uLightViewProj;
uniform float uTime;

out vec2 vUV;
flat out float vTexLayer;
flat out float vMatFlag;

void main() {
    vec3 pos = aPos;
    float matFlag = aLight.w;

    // Match wind sway so Central Park dappled leaf shadows gently dance in the breeze!
    if (matFlag > 0.5 && matFlag < 1.5) {
        float phase = pos.x * 0.43 + pos.z * 0.37 + pos.y * 0.21;
        float gust = 0.65 + 0.35 * sin(uTime * 0.45 + pos.x * 0.06 - pos.z * 0.05);
        pos.x += (sin(uTime * 1.65 + phase) * 0.048 + sin(uTime * 3.3 + phase * 2.1) * 0.018) * gust;
        pos.z += (cos(uTime * 1.38 + phase * 1.15) * 0.042 + cos(uTime * 2.9 + phase * 1.7) * 0.015) * gust;
        pos.y += sin(uTime * 2.2 + phase * 0.9) * 0.014 * gust;
    }

    vUV = aUV;
    vTexLayer = aFaceLayer.y;
    vMatFlag = matFlag;
    gl_Position = uLightViewProj * vec4(pos, 1.0);
}
`;

export const SHADOW_FRAG = `#version 300 es
precision highp float;
precision highp int;
precision highp sampler2DArray;

uniform sampler2DArray uAlbedoArray;

in vec2 vUV;
flat in float vTexLayer;
flat in float vMatFlag;

void main() {
    int matFlag = int(floor(vMatFlag + 0.5));
    if (matFlag == 1) {
        float alpha = texture(uAlbedoArray, vec3(vUV, vTexLayer)).a;
        if (alpha < 0.45) {
            discard;
        }
    }
}
`;

export const ENTITY_VERT = `#version 300 es
precision highp float;

// Unit cube attributes (centered at origin [-0.5..0.5])
layout(location = 0) in vec3 aPos;
layout(location = 1) in vec3 aNormal;

// Instanced attributes matching renderer.js InstanceBatch 12-float stride byte-for-byte:
// [x, y, z,  sx, sy, sz,  rotY,  r, g, b, emissive,  roughness]
layout(location = 2) in vec3 aInstPos;        // offset 0
layout(location = 3) in vec3 aInstScale;      // offset 12
layout(location = 4) in float aInstRotY;      // offset 24
layout(location = 5) in vec4 aInstColorEmis;  // offset 28 (rgb = color, a = emissive)
layout(location = 6) in float aInstRough;     // offset 44

uniform mat4 uViewProj;
uniform mat4 uLightViewProj;

out vec3 vWorldPos;
out vec3 vNormal;
out vec3 vColor;
out float vEmissive;
out float vRoughness;
out vec4 vLightSpacePos;

void main() {
    float c = cos(aInstRotY);
    float s = sin(aInstRotY);

    vec3 scaled = aPos * aInstScale;
    vec3 rotated = vec3(
        scaled.x * c + scaled.z * s,
        scaled.y,
        -scaled.x * s + scaled.z * c
    );
    vec3 worldPos = rotated + aInstPos;

    // Inverse-transpose normal for non-uniformly scaled rotated voxel boxes
    vec3 invScale = 1.0 / max(aInstScale, vec3(0.001));
    vec3 sn = aNormal * invScale;
    vec3 worldN = normalize(vec3(
        sn.x * c + sn.z * s,
        sn.y,
        -sn.x * s + sn.z * c
    ));

    vWorldPos = worldPos;
    vNormal = worldN;
    vColor = aInstColorEmis.rgb;
    vEmissive = aInstColorEmis.a;
    vRoughness = clamp(aInstRough, 0.05, 1.0);
    vLightSpacePos = uLightViewProj * vec4(worldPos, 1.0);

    gl_Position = uViewProj * vec4(worldPos, 1.0);
}
`;

export const ENTITY_FRAG = `#version 300 es
precision highp float;
precision highp int;
precision highp sampler2D;

uniform vec3 uCamPos;
uniform vec3 uSunDir;
uniform vec3 uSunColor;
uniform float uSunIntensity;
uniform vec3 uSkyZenith;
uniform vec3 uSkyHorizon;
uniform vec3 uFogColor;
uniform float uFogDensity;
uniform float uNightFactor;
uniform float uEmissiveBoost;

uniform sampler2D uShadowMap;
uniform vec4 uPointLightPosRad[32];
uniform vec4 uPointLightColInt[32];
uniform int uPointLightCount;

in vec3 vWorldPos;
in vec3 vNormal;
in vec3 vColor;
in float vEmissive;
in float vRoughness;
in vec4 vLightSpacePos;

layout(location = 0) out vec4 fragColor;
layout(location = 1) out vec4 fragOcclusion;

const float PI = 3.14159265359;

const vec2 POISSON_8[8] = vec2[8](
    vec2(-0.7071,  0.7071),
    vec2( 0.7071,  0.7071),
    vec2(-0.7071, -0.7071),
    vec2( 0.7071, -0.7071),
    vec2( 0.0,     1.0),
    vec2( 0.0,    -1.0),
    vec2(-1.0,     0.0),
    vec2( 1.0,     0.0)
);

float interleavedGradientNoise(vec2 px) {
    return fract(52.9829189 * fract(dot(px, vec2(0.06711056, 0.00583715))));
}

float distributionGGX(float NdotH, float roughness) {
    float a = roughness * roughness;
    float a2 = a * a;
    float denom = NdotH * NdotH * (a2 - 1.0) + 1.0;
    return a2 / max(PI * denom * denom, 0.0001);
}

vec3 fresnelSchlick(float cosTheta, vec3 F0) {
    return F0 + (vec3(1.0) - F0) * pow(max(1.0 - cosTheta, 0.0001), 5.0);
}

float computeShadowFast(vec3 N, vec3 sunDir) {
    vec3 proj = vLightSpacePos.xyz / max(vLightSpacePos.w, 0.0001);
    proj = proj * 0.5 + 0.5;
    float edgeDist = max(abs(proj.x - 0.5), abs(proj.y - 0.5));
    if (edgeDist > 0.495 || proj.z > 1.0 || proj.z < 0.0) return 0.78;

    float bias = max(0.0008, 0.003 * (1.0 - clamp(dot(N, sunDir), 0.0, 1.0)));
    vec2 texelSize = 1.0 / vec2(textureSize(uShadowMap, 0));
    float angle = interleavedGradientNoise(gl_FragCoord.xy) * 6.2831853;
    mat2 rot = mat2(cos(angle), -sin(angle), sin(angle), cos(angle));

    float vis = 0.0;
    for (int i = 0; i < 8; i++) {
        float depth = texture(uShadowMap, proj.xy + (rot * POISSON_8[i]) * texelSize * 1.75).r;
        vis += (proj.z - bias <= depth) ? 1.0 : 0.0;
    }
    return mix(vis * 0.125, 0.78, smoothstep(0.43, 0.495, edgeDist));
}

void main() {
    vec3 N = normalize(vNormal);
    vec3 toCam = uCamPos - vWorldPos;
    float dist = length(toCam);
    vec3 V = dist > 0.0001 ? toCam / dist : vec3(0.0, 1.0, 0.0);

    vec3 albedo = pow(max(vColor, vec3(0.0)), vec3(2.2));
    float roughness = vRoughness;
    // Glossy low-roughness paint (cabs, cruisers, limos) gets crisp car clearcoat reflections!
    float metallic = (1.0 - smoothstep(0.12, 0.45, roughness)) * 0.52;
    vec3 F0 = mix(vec3(0.045), albedo, metallic);

    vec3 sunDir = normalize(uSunDir);
    float night = clamp(uNightFactor, 0.0, 1.0);
    float golden = (1.0 - smoothstep(0.18, 0.58, sunDir.y))
                 * smoothstep(-0.18, 0.04, sunDir.y);
    float sunVisible = smoothstep(-0.06, 0.06, sunDir.y) * (1.0 - night * 0.92);

    float NdotV = max(dot(N, V), 0.001);
    float NdotL = max(dot(N, sunDir), 0.0);

    // Direct sun PBR + soft shadow
    vec3 color = vec3(0.0);
    if (sunVisible > 0.005 && NdotL > 0.001) {
        float shadow = computeShadowFast(N, sunDir);
        vec3 sunRad = mix(uSunColor, vec3(1.0, 0.66, 0.26), golden * 0.48) * max(uSunIntensity, 0.0) * sunVisible;
        vec3 H = normalize(V + sunDir);
        float D = distributionGGX(max(dot(N, H), 0.0), roughness);
        vec3 F = fresnelSchlick(max(dot(H, V), 0.0), F0);
        vec3 spec = min(D * F * 0.35, vec3(10.0));
        color += ((vec3(1.0) - F) * (1.0 - metallic) * albedo / PI + spec) * sunRad * NdotL * shadow;
    }

    // Hemisphere ambient sky + warm bounce
    float skyUp = N.y * 0.5 + 0.5;
    vec3 skyFill = mix(uSkyZenith, uSkyHorizon, 0.55 + 0.3 * golden);
    vec3 gndBounce = mix(vec3(0.18, 0.14, 0.12), vec3(0.42, 0.24, 0.14), golden * 0.6);
    gndBounce = mix(gndBounce, vec3(0.06, 0.07, 0.13), night * 0.78);
    vec3 hemi = mix(gndBounce, skyFill, skyUp) * mix(0.75, 0.32, night) + vec3(0.10, 0.13, 0.24) * night;
    color += albedo * (1.0 - metallic * 0.6) * hemi;

    // Sky reflection sheen on shiny cabs, buses, NYPD cruisers & windows
    if (roughness < 0.55) {
        vec3 R = reflect(-V, N);
        float h = pow(1.0 - clamp(max(R.y, 0.0), 0.0, 1.0), 2.0);
        vec3 envCol = mix(uSkyZenith, mix(uSkyHorizon, vec3(1.5, 0.80, 0.38), golden * 0.55), h);
        envCol += uSunColor * pow(max(dot(R, sunDir), 0.0001), mix(48.0, 8.0, roughness)) * sunVisible * 1.6;
        vec3 F = fresnelSchlick(NdotV, F0);
        color += envCol * F * (1.0 - roughness) * 0.85;
    }

    // Dynamic point lights (flashing NYPD sirens, headlights, streetlamps, alley lamps!)
    for (int i = 0; i < 32; i++) {
        if (i >= uPointLightCount) break;
        vec4 lp = uPointLightPosRad[i];
        vec4 lc = uPointLightColInt[i];
        vec3 toL = lp.xyz - vWorldPos;
        float rad = max(lp.w, 0.01);
        float d2 = dot(toL, toL);
        if (d2 >= rad * rad) continue;
        float d = sqrt(max(d2, 0.0001));
        vec3 L = toL / d;
        float ndl = max(dot(N, L), 0.0);
        if (ndl <= 0.001) continue;
        float window = clamp(1.0 - d / rad, 0.0, 1.0);
        float atten = (window * window) / (1.0 + 0.08 * d2);
        color += albedo * lc.rgb * lc.a * atten * ndl * 0.72;
    }

    // HDR Emissive (headlights, taillights, NYPD lightbars, taxi roofs, camera flashes, sparks)
    if (vEmissive > 0.001) {
        float emisBoost = (uEmissiveBoost > 0.001) ? uEmissiveBoost : mix(1.35, 2.25, night);
        color += albedo * vEmissive * emisBoost * 2.4;
    }

    // Aerial perspective fog matching worldShaders
    vec3 viewDir = dist > 0.0001 ? -V : vec3(0.0, 0.0, 1.0);
    float fogFactor = 1.0 - exp(-pow(dist * max(uFogDensity, 0.0), 1.38));
    float heightMist = exp(-max(vWorldPos.y - 10.0, 0.0) * 0.014);
    fogFactor = clamp(fogFactor * (0.72 + 0.58 * heightMist), 0.0, 0.94);

    float fogSunDot = pow(max(dot(viewDir, sunDir), 0.0001), 5.0);
    vec3 fogBase = mix(uFogColor, vec3(0.58, 0.44, 0.58), golden * 0.36 * (1.0 - fogSunDot));
    vec3 fogGold = mix(uSunColor, vec3(1.58, 0.86, 0.38), golden * 0.65) * (0.75 + 0.55 * sunVisible);
    vec3 fogFinal = mix(fogBase, fogGold, fogSunDot * (0.55 + 0.35 * golden) * sunVisible);
    fogFinal = mix(fogFinal, vec3(0.04, 0.055, 0.115), night * 0.82);

    color = mix(color, fogFinal, fogFactor);

    fragColor = vec4(max(color, vec3(0.0)), 1.0);
    fragOcclusion = vec4(0.0, 0.0, 0.0, 1.0);
}
`;
