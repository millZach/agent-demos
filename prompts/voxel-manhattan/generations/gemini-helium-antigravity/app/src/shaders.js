// Custom GLSL WebGL2 Shader Suite for Voxel Manhattan (Ultra Edition)
// Includes: Voxel PBR + Baked AO/Light + Vogel PCF Shadows + X-Ray Cutaway + Debug Layers,
// Animated Water, Rayleigh/Mie Sky Dome, Volumetric Sunbeams, and HDR Bloom + ACES Post Pipeline.
import * as THREE from '../vendor/three.module.js';
import { ATLAS_COLS, ATLAS_ROWS, TILE_PX } from './blocks.js';

const COMMON_SHADOW_GLSL = /* glsl */ `
  uniform sampler2D uShadowMap;
  uniform mat4 uShadowMatrix;
  uniform float uShadowEnabled;
  uniform float uShadowRes;
  uniform float uShadowBias;

  float hash12(vec2 p) {
    vec3 p3 = fract(vec3(p.xyx) * 0.1031);
    p3 += dot(p3, p3.yzx + 33.33);
    return fract((p3.x + p3.y) * p3.z);
  }

  float sampleShadowVogel(vec3 worldPos, vec3 N, vec3 L) {
    float ndl = max(dot(N, L), 0.0);
    vec3 biasPos = worldPos + N * (uShadowBias * (1.0 - ndl * 0.65) + 0.12);
    vec4 sc = uShadowMatrix * vec4(biasPos, 1.0);
    vec3 proj = sc.xyz / sc.w * 0.5 + 0.5;
    float inBounds = step(0.002, proj.x) * step(proj.x, 0.998) * step(0.002, proj.y) * step(proj.y, 0.998) * step(proj.z, 0.999) * step(0.0, proj.z);
    float receiver = proj.z - 0.00075 - (1.0 - ndl) * 0.0014;
    float texel = 1.0 / uShadowRes;
    float ang = hash12(gl_FragCoord.xy) * 6.2831853;
    float ca = cos(ang);
    float sa = sin(ang);
    mat2 rot = mat2(ca, -sa, sa, ca);
    float sum = 0.0;
    float spread = 1.85 * texel;
    // 12-tap Vogel disk PCF (no early return before gradient-free sampling)
    for (int i = 0; i < 12; i++) {
      float fi = float(i) + 0.5;
      float r = sqrt(fi / 12.0) * spread;
      float theta = fi * 2.39996323;
      vec2 off = rot * vec2(cos(theta), sin(theta)) * r;
      float d = texture2D(uShadowMap, clamp(proj.xy + off, 0.0, 1.0)).r;
      sum += step(receiver, d);
    }
    return mix(1.0, sum / 12.0, inBounds * uShadowEnabled);
  }
`;

export function createVoxelMaterial(atlas, opts = {}) {
  const isCutout = opts.cutout ?? false;
  const isTranslucent = opts.translucent ?? false;
  const isUnderground = opts.underground ?? false;

  const maxPts = 6;
  const initPos = Array.from({ length: maxPts }, () => new THREE.Vector3(0, -999, 0));
  const initCol = Array.from({ length: maxPts }, () => new THREE.Vector3(0, 0, 0));
  const initRad = new Float32Array(maxPts).fill(1.0);

  return new THREE.ShaderMaterial({
    transparent: isTranslucent,
    depthWrite: !isTranslucent,
    side: isCutout ? THREE.DoubleSide : (isTranslucent ? THREE.DoubleSide : THREE.FrontSide),
    uniforms: {
      uAlbedo: { value: atlas.albedoMap },
      uNormal: { value: atlas.normalMap },
      uORM: { value: atlas.ormMap },
      uEmissive: { value: atlas.emissiveMap },
      uAtlasGrid: { value: new THREE.Vector2(ATLAS_COLS, ATLAS_ROWS) },
      uTilePad: { value: 0.55 / TILE_PX },
      uTime: { value: 0 },
      uSunDir: { value: new THREE.Vector3(0.65, 0.42, 0.62).normalize() },
      uSunColor: { value: new THREE.Color(1.0, 0.84, 0.62) },
      uSunIntensity: { value: 3.1 },
      uSkyTop: { value: new THREE.Color(0.20, 0.45, 0.86) },
      uSkyHorizon: { value: new THREE.Color(0.95, 0.72, 0.52) },
      uFogColor: { value: new THREE.Color(0.84, 0.72, 0.62) },
      uFogDensity: { value: 0.0022 },
      uNightFactor: { value: 0.0 },
      uWetness: { value: 0.45 },
      uAmbientStrength: { value: 0.42 },
      uDebugMode: { value: 0 },
      uCutaway: { value: 0.0 },
      uSliceY: { value: 999.0 },
      uIsUnderground: { value: isUnderground ? 1.0 : 0.0 },
      uShadowMap: { value: null },
      uShadowMatrix: { value: new THREE.Matrix4() },
      uShadowEnabled: { value: 0.0 },
      uShadowRes: { value: 2048.0 },
      uShadowBias: { value: 0.14 },
      uPointPos: { value: initPos },
      uPointCol: { value: initCol },
      uPointRad: { value: initRad },
    },
    vertexShader: /* glsl */ `
      attribute vec2 aTile;
      attribute vec2 aLocalUV;
      attribute float aAO;
      attribute float aSky;
      attribute float aBlock;
      attribute vec2 aMeta; // x = wind sway weight, y = wettable / flag

      uniform float uTime;
      uniform float uCutaway;
      uniform float uIsUnderground;

      varying vec3 vWorldPos;
      varying vec3 vNormal;
      varying vec2 vTile;
      varying vec2 vLocalUV;
      varying float vAO;
      varying float vSky;
      varying float vBlock;
      varying float vWettable;
      varying float vWind;
      varying float vDist;

      void main() {
        vec3 pos = position;
        float wind = aMeta.x;
        if (wind > 0.01) {
          float gust = sin(uTime * 1.45 + pos.x * 0.28 + pos.z * 0.22) * 0.09
                     + sin(uTime * 2.8 + pos.x * 0.65 - pos.z * 0.45) * 0.035;
          float sway = wind * clamp(fract(aLocalUV.y + 0.001) < 0.99 ? (1.0 - aLocalUV.y) : 1.0, 0.0, 1.0);
          pos.x += gust * (wind > 0.85 ? sway * 1.35 : 0.45 * wind);
          pos.z += gust * 0.6 * (wind > 0.85 ? sway : 0.35 * wind);
        }

        vec4 wp = modelMatrix * vec4(pos, 1.0);
        vWorldPos = wp.xyz;
        vNormal = normalize(mat3(modelMatrix) * normal);
        vTile = aTile;
        vLocalUV = aLocalUV;
        vAO = aAO;
        vSky = aSky;
        vBlock = aBlock;
        vWettable = aMeta.y;
        vWind = wind;
        vec4 vp = viewMatrix * wp;
        vDist = length(vp.xyz);
        gl_Position = projectionMatrix * vp;
      }
    `,
    fragmentShader: /* glsl */ `
      precision highp float;

      uniform sampler2D uAlbedo;
      uniform sampler2D uNormal;
      uniform sampler2D uORM;
      uniform sampler2D uEmissive;
      uniform vec2 uAtlasGrid;
      uniform float uTilePad;
      uniform float uTime;
      uniform vec3 uSunDir;
      uniform vec3 uSunColor;
      uniform float uSunIntensity;
      uniform vec3 uSkyTop;
      uniform vec3 uSkyHorizon;
      uniform vec3 uFogColor;
      uniform float uFogDensity;
      uniform float uNightFactor;
      uniform float uWetness;
      uniform float uAmbientStrength;
      uniform float uDebugMode;
      uniform float uCutaway;
      uniform float uSliceY;
      uniform float uIsUnderground;

      uniform vec3 uPointPos[6];
      uniform vec3 uPointCol[6];
      uniform float uPointRad[6];

      varying vec3 vWorldPos;
      varying vec3 vNormal;
      varying vec2 vTile;
      varying vec2 vLocalUV;
      varying float vAO;
      varying float vSky;
      varying float vBlock;
      varying float vWettable;
      varying float vWind;
      varying float vDist;

      ${COMMON_SHADOW_GLSL}

      // Compute orthonormal tangent frame for axis-aligned voxel faces
      mat3 voxelTBN(vec3 n) {
        vec3 up = abs(n.y) > 0.9 ? vec3(0.0, 0.0, 1.0) : vec3(0.0, 1.0, 0.0);
        vec3 t = normalize(cross(up, n));
        vec3 b = normalize(cross(n, t));
        return mat3(t, b, n);
      }

      // Cook-Torrance GGX helpers
      float D_GGX(float NdotH, float r) {
        float a = r * r;
        float a2 = a * a;
        float d = (NdotH * NdotH) * (a2 - 1.0) + 1.0;
        return a2 / max(3.14159265 * d * d, 0.0001);
      }

      float G_Schlick(float NdotV, float NdotL, float r) {
        float k = ((r + 1.0) * (r + 1.0)) * 0.125;
        float gv = NdotV / (NdotV * (1.0 - k) + k);
        float gl = NdotL / (NdotL * (1.0 - k) + k);
        return gv * gl;
      }

      vec3 F_Schlick(float cosT, vec3 F0) {
        return F0 + (1.0 - F0) * pow(clamp(1.0 - cosT, 0.0, 1.0), 5.0);
      }

      void main() {
        // Underground subway cutaway mode: fade surface buildings into sleek cyan blueprint glass!
        if (uIsUnderground < 0.5 && uCutaway > 0.01) {
          if (vWorldPos.y > uSliceY) discard;
          // Crisp architectural blueprint stipple/fade over expanded Manhattan footprint
          float overCity = smoothstep(134.0, 146.0, vWorldPos.x) * (1.0 - smoothstep(322.0, 334.0, vWorldPos.x))
                         * smoothstep(26.0, 42.0, vWorldPos.z) * (1.0 - smoothstep(442.0, 456.0, vWorldPos.z));
          if (overCity > 0.01) {
            float g = abs(fract(vWorldPos.x * 0.25) - 0.5);
            float gz = abs(fract(vWorldPos.z * 0.25) - 0.5);
            float gy = abs(fract(vWorldPos.y * 0.25) - 0.5);
            float wire = step(0.455, max(max(g, gz), gy));
            // Keep surface completely open above all 3 subway corridors in full cutaway
            float distGreen = abs(vWorldPos.x - 272.0);
            float distBlue = abs(vWorldPos.x - 188.0);
            float distShut = (vWorldPos.x > 186.0 && vWorldPos.x < 274.0) ? abs(vWorldPos.z - 262.5) : 99.0;
            float corridor = 1.0 - smoothstep(5.0, 19.0, min(min(distGreen, distBlue), distShut));
            float cutAlpha = uCutaway * (0.48 + corridor * 0.49);
            float bayer = fract(sin(dot(floor(gl_FragCoord.xy), vec2(12.9898, 78.233))) * 43758.5453);
            if (wire < 0.5 && bayer < cutAlpha) discard;
            if (wire > 0.5 && uCutaway > 0.35 && vWorldPos.y > 14.5) {
              vec3 edgeCol = mix(vec3(0.08, 0.58, 1.0), vec3(0.25, 0.95, 0.72), corridor);
              float pulse = 0.75 + 0.25 * sin(uTime * 2.2 - vWorldPos.y * 0.14);
              gl_FragColor = vec4(edgeCol * (0.75 + 0.7 * uCutaway) * pulse, 1.0);
              return;
            }
          }
        }

        // Exact tile-clamped atlas UV (eliminates mip bleeding completely!)
        vec2 luv = clamp(vLocalUV, vec2(uTilePad), vec2(1.0 - uTilePad));
        vec2 atlasUV = (vTile + luv) / uAtlasGrid;

        vec4 texA = texture2D(uAlbedo, atlasUV);
        ${isCutout ? 'if (texA.a < 0.42) discard;' : ''}

        vec3 albedo = texA.rgb; // already linear-converted by Three.js SRGB DataTexture!
        vec3 nTex = texture2D(uNormal, atlasUV).xyz * 2.0 - 1.0;
        vec3 orm = texture2D(uORM, atlasUV).rgb;
        vec3 emi = texture2D(uEmissive, atlasUV).rgb;

        float rough = clamp(orm.r, 0.05, 0.98);
        float metal = clamp(orm.g, 0.0, 1.0);
        float microAO = mix(0.68, 1.0, orm.b);

        // World normal with subtle tangent-space relief
        vec3 Ng = normalize(vNormal);
        mat3 tbn = voxelTBN(Ng);
        vec3 N = normalize(tbn * vec3(nTex.xy * 0.72, nTex.z));
        if (!gl_FrontFacing) N = -N;

        // Wet puddle specular sheen on Manhattan asphalt/marble surfaces
        float wetPuddle = 0.0;
        if (vWettable > 0.5 && Ng.y > 0.75) {
          float p = sin(vWorldPos.x * 0.17 + sin(vWorldPos.z * 0.11) * 1.6) * cos(vWorldPos.z * 0.14);
          wetPuddle = smoothstep(0.28, 0.72, p) * uWetness;
          rough = mix(rough, 0.07, wetPuddle);
          albedo *= mix(1.0, 0.74, wetPuddle);
        }

        // Shader Debug Inspector Modes (for live "How It Works" chapter!)
        if (uDebugMode > 0.5) {
          if (uDebugMode < 1.5) {
            gl_FragColor = vec4(albedo * 0.85, ${isTranslucent ? 'texA.a' : '1.0'});
            return;
          } else if (uDebugMode < 2.5) {
            float aoVis = pow(vAO, 1.35) * microAO;
            vec3 lightVis = vec3(
              0.08 + vSky * 0.36 + vBlock * 0.62,
              0.10 + vSky * 0.44 + vBlock * 0.34,
              0.14 + vSky * 0.62 + vBlock * 0.10
            ) * aoVis;
            gl_FragColor = vec4(lightVis, 1.0);
            return;
          } else if (uDebugMode < 3.5) {
            gl_FragColor = vec4(N * 0.45 + 0.45, 1.0);
            return;
          } else {
            gl_FragColor = vec4(rough * 0.8, metal * 0.85, microAO * 0.78, 1.0);
            return;
          }
        }

        vec3 V = normalize(cameraPosition - vWorldPos);
        vec3 L = normalize(uSunDir);
        float NdotV = max(dot(N, V), 0.001);
        float NdotL = max(dot(N, L), 0.0);

        vec3 F0 = mix(vec3(0.04), albedo, metal);

        // Soft Vogel PCF sun shadow
        float shadow = 1.0;
        if (NdotL > 0.001 && vSky > 0.08) {
          shadow = sampleShadowVogel(vWorldPos, Ng, L);
        }
        // Subtle sky-gate prevents sunlight leaking deep into solid closed subway tunnels
        float skyGate = smoothstep(0.04, 0.34, vSky);
        shadow *= skyGate;

        // Sun Cook-Torrance Direct Lighting
        vec3 H = normalize(V + L);
        float NdotH = max(dot(N, H), 0.0);
        float D = D_GGX(NdotH, rough);
        float G = G_Schlick(NdotV, NdotL, rough);
        vec3 F = F_Schlick(max(dot(H, V), 0.0), F0);
        vec3 spec = (D * G * F) / max(4.0 * NdotV * NdotL, 0.001);
        vec3 kD = (1.0 - F) * (1.0 - metal);
        vec3 sunRadiance = uSunColor * uSunIntensity * (1.0 - uNightFactor * 0.90);
        vec3 direct = (kD * albedo / 3.14159265 + spec) * sunRadiance * NdotL * shadow;

        // Leaf & flora Subsurface Scattering when backlit by the sun!
        if (vWind > 0.2) {
          float sss = pow(clamp(dot(V, -L), 0.0, 1.0), 3.0) * (0.45 + 0.55 * vSky);
          direct += albedo * uSunColor * sss * (1.15 - uNightFactor * 0.8) * (0.35 + 0.65 * shadow);
        }

        // Baked Sky Light + Hemisphere Fill (true Minecraft sky occlusion!)
        float hemi = N.y * 0.5 + 0.5;
        vec3 skyIrr = mix(uSkyHorizon * 0.62, uSkyTop, hemi);
        vec3 groundBounce = mix(vec3(0.11, 0.12, 0.10), uSunColor * 0.28, 0.5) * (1.0 - hemi);
        float aoFactor = mix(0.28, 1.0, vAO) * microAO;
        vec3 ambient = (skyIrr * (0.55 + 0.45 * vSky) + groundBounce) * albedo * (vSky * 0.88 + 0.12) * aoFactor * uAmbientStrength;

        // Warm pseudo-GI bounce from sunlit facades & grass into shadow
        float bounceWarmth = (1.0 - uNightFactor) * (1.0 - shadow) * max(0.0, -dot(N, L) * 0.5 + 0.5) * vSky;
        ambient += albedo * uSunColor * bounceWarmth * 0.09 * aoFactor;

        // Sky / Horizon specular reflection for glass curtain walls, steel & wet streets!
        vec3 R = reflect(-V, N);
        float rH = clamp(R.y * 0.5 + 0.5, 0.0, 1.0);
        vec3 envCol = mix(uSkyHorizon * (0.85 - 0.55 * uNightFactor), uSkyTop * (0.95 - 0.45 * uNightFactor), pow(rH, 0.65));
        // Subtle fake city window shimmer reflected in glassy skyscrapers
        float fakeCityRef = smoothstep(0.15, -0.05, R.y) * smoothstep(0.4, 0.8, sin(R.x * 26.0) * cos(R.z * 26.0));
        envCol += vec3(1.0, 0.78, 0.46) * fakeCityRef * (0.14 + 0.45 * uNightFactor) * (1.0 - rough);
        vec3 Fenv = F_Schlick(NdotV, F0);
        float envStrength = (1.0 - rough * rough) * (0.35 + 0.65 * vSky + 0.45 * uIsUnderground);
        vec3 iblSpec = envCol * Fenv * envStrength * mix(0.28, 1.15, max(metal, wetPuddle));

        // Baked Warm Block-Light (flood-filled torches, lanterns, chandeliers, subway fluorescent strips!)
        float bl = pow(vBlock, 1.65);
        vec3 blockTint = mix(vec3(1.0, 0.68, 0.34), vec3(1.0, 0.88, 0.66), clamp(vBlock * 1.15, 0.0, 1.0));
        if (uIsUnderground > 0.5) {
          blockTint = mix(vec3(1.0, 0.76, 0.48), vec3(0.92, 0.96, 1.0), 0.32); // crisp fluorescent/warm station glow
        }
        vec3 blockLight = albedo * blockTint * bl * (1.65 + 0.65 * uNightFactor + 0.55 * uIsUnderground) * aoFactor;
        // Subtle dark subterranean base visibility so tunnels stay moody yet readable
        if (uIsUnderground > 0.5) {
          blockLight += albedo * vec3(0.055, 0.068, 0.095) * aoFactor;
        }

        // Dynamic Real-Time Point Lights (moving subway train headlights, Grand Central warm core, cottage hearth!)
        vec3 dynLight = vec3(0.0);
        for (int i = 0; i < 6; i++) {
          vec3 toL = uPointPos[i] - vWorldPos;
          float d2 = dot(toL, toL);
          float rad = uPointRad[i];
          if (d2 < rad * rad) {
            float d = sqrt(max(d2, 0.001));
            vec3 pl = toL / d;
            float att = pow(clamp(1.0 - d / rad, 0.0, 1.0), 1.8);
            float pdiff = max(dot(N, pl), 0.0);
            vec3 ph = normalize(V + pl);
            float pspec = D_GGX(max(dot(N, ph), 0.0), max(rough, 0.14)) * 0.18;
            dynLight += (albedo * pdiff + mix(vec3(0.04), albedo, metal) * pspec) * uPointCol[i] * att;
          }
        }

        // Self-Emissive (skyscraper lit windows, Times Square neon, lamps, signals, opal clock, zodiac stars!)
        float emiBoost = mix(0.38, 1.72, uNightFactor);
        // Subtle animated skyscraper shimmer / Times Square pulse
        float neonPulse = 1.0 + 0.06 * sin(uTime * 2.8 + vWorldPos.x * 0.4 + vWorldPos.y * 0.3);
        vec3 emission = emi * emiBoost * (length(emi) > 0.5 ? neonPulse : 1.0);
        // Keep interior / underground lamps always radiant
        if (uIsUnderground > 0.5) emission = emi * 2.0;

        vec3 col = direct + ambient + iblSpec + blockLight + dynLight + emission;

        // Aerial Perspective Height Fog (skip heavy fog inside subway tunnels so stations stay crisp!)
        float heightFade = exp(-max(0.0, vWorldPos.y - 12.0) * 0.011);
        float fogAmt = 1.0 - exp(-pow(vDist * uFogDensity * mix(0.65, 1.35, heightFade), 1.35));
        if (uIsUnderground > 0.5) {
          fogAmt = 1.0 - exp(-vDist * 0.012);
          col = mix(col, vec3(0.025, 0.032, 0.048), clamp(fogAmt * 0.72, 0.0, 0.72));
        } else {
          // Slight sunlit haze toward sun direction
          float sunGlow = pow(max(dot(normalize(vWorldPos - cameraPosition), L), 0.0), 6.0);
          vec3 fogC = mix(uFogColor, uSunColor * 1.15, sunGlow * (0.48 - 0.38 * uNightFactor));
          col = mix(col, fogC, clamp(fogAmt * 0.88, 0.0, 0.88));
        }

        ${isTranslucent ? `
          float fres = pow(1.0 - NdotV, 3.0);
          float alpha = clamp(mix(texA.a, 0.92, fres * 0.75), 0.25, 0.96);
          gl_FragColor = vec4(col + envCol * fres * 0.55, alpha);
        ` : `
          gl_FragColor = vec4(col, 1.0);
        `}
      }
    `,
  });
}

export function createWaterMaterial() {
  return new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    uniforms: {
      uTime: { value: 0 },
      uSunDir: { value: new THREE.Vector3(0.65, 0.42, 0.62).normalize() },
      uSunColor: { value: new THREE.Color(1.0, 0.84, 0.62) },
      uSkyTop: { value: new THREE.Color(0.20, 0.45, 0.86) },
      uSkyHorizon: { value: new THREE.Color(0.95, 0.72, 0.52) },
      uFogColor: { value: new THREE.Color(0.84, 0.72, 0.62) },
      uFogDensity: { value: 0.0022 },
      uNightFactor: { value: 0.0 },
      uCutaway: { value: 0.0 },
      uShadowMap: { value: null },
      uShadowMatrix: { value: new THREE.Matrix4() },
      uShadowEnabled: { value: 0.0 },
      uShadowRes: { value: 2048.0 },
      uShadowBias: { value: 0.14 },
    },
    vertexShader: /* glsl */ `
      uniform float uTime;
      attribute float aShore; // 1 near shore/wall, 0 deep open water
      varying vec3 vWorldPos;
      varying float vShore;
      varying float vDist;
      void main() {
        vec3 p = position;
        float w = sin(p.x * 0.34 + uTime * 1.4) * 0.055
                + cos(p.z * 0.27 - uTime * 1.15) * 0.045
                + sin((p.x + p.z) * 0.55 + uTime * 2.1) * 0.025;
        p.y += w - 0.12;
        vec4 wp = modelMatrix * vec4(p, 1.0);
        vWorldPos = wp.xyz;
        vShore = aShore;
        vec4 vp = viewMatrix * wp;
        vDist = length(vp.xyz);
        gl_Position = projectionMatrix * vp;
      }
    `,
    fragmentShader: /* glsl */ `
      precision highp float;
      uniform float uTime;
      uniform vec3 uSunDir;
      uniform vec3 uSunColor;
      uniform vec3 uSkyTop;
      uniform vec3 uSkyHorizon;
      uniform vec3 uFogColor;
      uniform float uFogDensity;
      uniform float uNightFactor;
      uniform float uCutaway;
      varying vec3 vWorldPos;
      varying float vShore;
      varying float vDist;

      ${COMMON_SHADOW_GLSL}

      float wnoise(vec2 p) {
        vec2 i = floor(p);
        vec2 f = fract(p);
        f = f * f * (3.0 - 2.0 * f);
        float a = fract(sin(dot(i, vec2(127.1, 311.7))) * 43758.5453);
        float b = fract(sin(dot(i + vec2(1.0, 0.0), vec2(127.1, 311.7))) * 43758.5453);
        float c = fract(sin(dot(i + vec2(0.0, 1.0), vec2(127.1, 311.7))) * 43758.5453);
        float d = fract(sin(dot(i + vec2(1.0, 1.0), vec2(127.1, 311.7))) * 43758.5453);
        return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
      }

      float fbm(vec2 p) {
        float v = 0.0;
        float a = 0.5;
        for (int i = 0; i < 4; i++) {
          v += a * wnoise(p);
          p = p * 2.03 + vec2(13.1, 7.7);
          a *= 0.5;
        }
        return v;
      }

      void main() {
        vec2 uv = vWorldPos.xz;
        float e = 0.22;
        float h0 = fbm(uv * 0.42 + vec2(uTime * 0.28, -uTime * 0.16)) + 0.5 * fbm(uv * 0.95 - vec2(uTime * 0.22, uTime * 0.34));
        float hx = fbm((uv + vec2(e, 0.0)) * 0.42 + vec2(uTime * 0.28, -uTime * 0.16)) + 0.5 * fbm((uv + vec2(e, 0.0)) * 0.95 - vec2(uTime * 0.22, uTime * 0.34));
        float hz = fbm((uv + vec2(0.0, e)) * 0.42 + vec2(uTime * 0.28, -uTime * 0.16)) + 0.5 * fbm((uv + vec2(0.0, e)) * 0.95 - vec2(uTime * 0.22, uTime * 0.34));
        vec3 N = normalize(vec3((h0 - hx) * 1.4, 1.0, (h0 - hz) * 1.4));

        vec3 V = normalize(cameraPosition - vWorldPos);
        vec3 L = normalize(uSunDir);
        float NdotV = max(dot(N, V), 0.001);
        float fres = 0.03 + 0.97 * pow(1.0 - NdotV, 4.2);

        float shadow = sampleShadowVogel(vWorldPos, vec3(0.0, 1.0, 0.0), L);

        // Beer-Lambert harbor/lake water tint + shallow turquoise caustics
        vec3 deepCol = mix(vec3(0.025, 0.095, 0.165), vec3(0.015, 0.032, 0.068), uNightFactor);
        vec3 shallowCol = mix(vec3(0.075, 0.295, 0.335), vec3(0.03, 0.09, 0.12), uNightFactor);
        float caust = smoothstep(0.62, 0.92, h0) * vShore * (1.0 - uNightFactor * 0.7);
        vec3 body = mix(deepCol, shallowCol, vShore * 0.78) + vec3(0.22, 0.42, 0.40) * caust * 0.35;

        // Sky reflection + analytic glowing Manhattan skyline shimmer!
        vec3 R = reflect(-V, N);
        float rY = clamp(R.y, 0.0, 1.0);
        vec3 skyRef = mix(uSkyHorizon, uSkyTop, pow(rY, 0.55));
        // Soft broken skyline reflections rippling across Hudson & East rivers (zero harsh banding!)
        float eastDist = abs(vWorldPos.x - 330.0);
        float westDist = abs(vWorldPos.x - 136.0);
        float nearCity = exp(-min(eastDist, westDist) * 0.075) * smoothstep(34.0, 60.0, vWorldPos.z) * (1.0 - smoothstep(436.0, 456.0, vWorldPos.z));
        float brokenRef = fbm(vec2(vWorldPos.x * 0.25 + N.x * 1.4, vWorldPos.z * 0.14 + uTime * 0.12));
        float shimmer = smoothstep(0.42, 0.88, brokenRef);
        vec3 cityGlow = mix(vec3(1.0, 0.72, 0.36), vec3(0.42, 0.78, 1.0), smoothstep(0.3, 0.7, wnoise(vec2(0.0, vWorldPos.z * 0.08))));
        skyRef += cityGlow * nearCity * shimmer * (0.14 + 0.65 * uNightFactor);

        // Sparkling sun glitter path!
        vec3 H = normalize(V + L);
        float specTight = pow(max(dot(N, H), 0.0), 320.0) * 6.5;
        float specBroad = pow(max(dot(N, H), 0.0), 38.0) * 0.85;
        vec3 glitter = uSunColor * (specTight + specBroad) * shadow * (1.0 - uNightFactor * 0.9);

        // Animated shoreline foam
        float foamNoise = wnoise(uv * 2.2 + vec2(uTime * 0.8, -uTime * 0.5));
        float foam = smoothstep(0.45, 0.92, vShore + (foamNoise - 0.5) * 0.36);
        vec3 foamCol = mix(vec3(0.92, 0.96, 1.0), uSunColor * 1.1, 0.3) * (1.0 - uNightFactor * 0.65);

        vec3 col = mix(body, skyRef, clamp(fres * 0.88 + 0.1, 0.0, 0.94)) + glitter;
        col = mix(col, foamCol, foam * 0.65);

        // Aerial perspective fog
        float fogAmt = 1.0 - exp(-pow(vDist * uFogDensity, 1.35));
        col = mix(col, uFogColor, clamp(fogAmt * 0.88, 0.0, 0.88));

        float alpha = clamp(mix(0.76, 0.96, fres + vShore * 0.16 + foam * 0.2) * (1.0 - uCutaway * 0.55), 0.18, 0.98);
        gl_FragColor = vec4(col, alpha);
      }
    `,
  });
}

export function createSkyMaterial() {
  return new THREE.ShaderMaterial({
    side: THREE.BackSide,
    depthWrite: false,
    uniforms: {
      uSunDir: { value: new THREE.Vector3(0.65, 0.42, 0.62).normalize() },
      uTime: { value: 0 },
      uNightFactor: { value: 0.0 },
      uZenith: { value: new THREE.Color(0.14, 0.36, 0.78) },
      uHorizon: { value: new THREE.Color(0.98, 0.74, 0.52) },
      uSunColor: { value: new THREE.Color(1.0, 0.88, 0.65) },
    },
    vertexShader: /* glsl */ `
      varying vec3 vDir;
      void main() {
        vDir = normalize(position);
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }
    `,
    fragmentShader: /* glsl */ `
      precision highp float;
      uniform vec3 uSunDir;
      uniform float uTime;
      uniform float uNightFactor;
      uniform vec3 uZenith;
      uniform vec3 uHorizon;
      uniform vec3 uSunColor;
      varying vec3 vDir;

      float hash3(vec3 p) {
        p = fract(p * 0.3183099 + 0.1);
        p *= 17.0;
        return fract(p.x * p.y * p.z * (p.x + p.y + p.z));
      }

      void main() {
        vec3 d = normalize(vDir);
        vec3 s = normalize(uSunDir);
        float elev = clamp(d.y, 0.0, 1.0);

        // Smooth Rayleigh gradient
        vec3 sky = mix(uHorizon, uZenith, pow(elev, 0.48));
        // Below horizon dusk bounce
        if (d.y < 0.0) {
          sky = mix(uHorizon * 0.75, uZenith * 0.25, clamp(-d.y * 2.5, 0.0, 1.0));
        }

        // Mie forward scattering solar glow & crisp solar disc
        float mu = max(dot(d, s), 0.0);
        float mie = pow(mu, 10.0) * 0.45 + pow(mu, 80.0) * 0.75;
        float disc = smoothstep(0.9991, 0.99965, mu);
        sky += uSunColor * (mie * (1.0 - uNightFactor * 0.88) + disc * 4.2 * (1.0 - uNightFactor * 0.96));

        // Warm sunset belt near horizon opposite/near sun
        float belt = exp(-abs(d.y) * 5.8) * (0.35 + 0.65 * pow(mu, 2.0));
        sky += uHorizon * belt * 0.35 * (1.0 - uNightFactor * 0.7);

        // Night sky stars, Milky Way band & crisp Moon
        if (uNightFactor > 0.02 && d.y > -0.05) {
          vec3 starGrid = floor(d * 290.0);
          float h = hash3(starGrid);
          float twinkle = 0.72 + 0.28 * sin(uTime * 2.6 + h * 90.0);
          float star = smoothstep(0.9955, 0.9995, h) * twinkle * smoothstep(0.0, 0.28, d.y);
          sky += vec3(0.86, 0.92, 1.0) * star * 1.9 * uNightFactor;

          // Subtle Milky Way ribbon
          float mw = exp(-pow(d.x * 0.7 + d.z * 0.5 - d.y * 0.4, 2.0) * 14.0) * smoothstep(0.05, 0.4, d.y);
          sky += vec3(0.18, 0.26, 0.42) * mw * 0.32 * uNightFactor;

          // Moon disc opposite sun
          float mm = max(dot(d, normalize(-s + vec3(0.0, 0.5, 0.0))), 0.0);
          float moonDisc = smoothstep(0.9991, 0.9995, mm);
          sky += vec3(0.88, 0.93, 1.0) * (moonDisc * 1.8 + pow(mm, 40.0) * 0.18) * uNightFactor;
        }

        // Faint soft high cirrus wisps
        float cu = d.x / (max(d.y, 0.08)) * 1.2 + uTime * 0.008;
        float cv = d.z / (max(d.y, 0.08)) * 1.2;
        float cirrus = sin(cu * 1.7 + sin(cv * 2.3)) * cos(cv * 1.9 - cu * 0.8);
        cirrus = smoothstep(0.45, 0.95, cirrus) * smoothstep(0.06, 0.35, d.y);
        sky = mix(sky, mix(uHorizon, uSunColor, 0.4) * (1.25 - uNightFactor * 0.95), cirrus * 0.16);

        gl_FragColor = vec4(sky, 1.0);
      }
    `,
  });
}

export function createSunbeamMaterial(colorHex = 0xffdfa2, opacity = 0.14) {
  return new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    side: THREE.DoubleSide,
    uniforms: {
      uColor: { value: new THREE.Color(colorHex) },
      uOpacity: { value: opacity },
      uTime: { value: 0 },
    },
    vertexShader: /* glsl */ `
      varying vec2 vUv;
      varying vec3 vNormal;
      varying vec3 vViewDir;
      void main() {
        vUv = uv;
        vec4 wp = modelMatrix * vec4(position, 1.0);
        vNormal = normalize(mat3(modelMatrix) * normal);
        vViewDir = normalize(cameraPosition - wp.xyz);
        gl_Position = projectionMatrix * viewMatrix * wp;
      }
    `,
    fragmentShader: /* glsl */ `
      precision highp float;
      uniform vec3 uColor;
      uniform float uOpacity;
      uniform float uTime;
      varying vec2 vUv;
      varying vec3 vNormal;
      varying vec3 vViewDir;
      void main() {
        float edge = sin(vUv.x * 3.14159265);
        float along = smoothstep(0.0, 0.14, vUv.y) * smoothstep(1.0, 0.12, vUv.y);
        float streak = 0.72 + 0.28 * sin(vUv.x * 16.0 + uTime * 0.45);
        float facing = pow(abs(dot(normalize(vNormal), normalize(vViewDir))), 0.6);
        float a = edge * edge * along * streak * facing * uOpacity;
        gl_FragColor = vec4(uColor * a * 1.4, a);
      }
    `,
  });
}

// Lightweight HDR HalfFloat Multi-Pass Bloom + ACES Filmic Tone Mapping + Grade Composer
export function createPostPipeline(renderer, width, height) {
  const w = Math.max(1, width);
  const h = Math.max(1, height);

  const sceneRT = new THREE.WebGLRenderTarget(w, h, {
    type: THREE.HalfFloatType,
    minFilter: THREE.LinearFilter,
    magFilter: THREE.LinearFilter,
    depthBuffer: true,
    samples: 0,
  });

  const bloomA = new THREE.WebGLRenderTarget(Math.max(1, w >> 1), Math.max(1, h >> 1), {
    type: THREE.HalfFloatType,
    minFilter: THREE.LinearFilter,
    magFilter: THREE.LinearFilter,
    depthBuffer: false,
  });
  const bloomB = new THREE.WebGLRenderTarget(Math.max(1, w >> 1), Math.max(1, h >> 1), {
    type: THREE.HalfFloatType,
    minFilter: THREE.LinearFilter,
    magFilter: THREE.LinearFilter,
    depthBuffer: false,
  });
  const bloomC = new THREE.WebGLRenderTarget(Math.max(1, w >> 2), Math.max(1, h >> 2), {
    type: THREE.HalfFloatType,
    minFilter: THREE.LinearFilter,
    magFilter: THREE.LinearFilter,
    depthBuffer: false,
  });
  const bloomD = new THREE.WebGLRenderTarget(Math.max(1, w >> 2), Math.max(1, h >> 2), {
    type: THREE.HalfFloatType,
    minFilter: THREE.LinearFilter,
    magFilter: THREE.LinearFilter,
    depthBuffer: false,
  });

  const quadGeo = new THREE.PlaneGeometry(2, 2);
  const orthoCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);

  const brightMat = new THREE.ShaderMaterial({
    depthTest: false,
    depthWrite: false,
    uniforms: {
      uTex: { value: sceneRT.texture },
      uThreshold: { value: 0.92 },
    },
    vertexShader: /* glsl */ `varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }`,
    fragmentShader: /* glsl */ `
      precision highp float;
      uniform sampler2D uTex;
      uniform float uThreshold;
      varying vec2 vUv;
      void main() {
        vec3 c = min(texture2D(uTex, vUv).rgb, vec3(8.0));
        float lum = dot(c, vec3(0.2126, 0.7152, 0.0722));
        float soft = smoothstep(uThreshold * 0.65, uThreshold * 1.45, lum);
        gl_FragColor = vec4(c * soft, 1.0);
      }
    `,
  });

  const blurMat = new THREE.ShaderMaterial({
    depthTest: false,
    depthWrite: false,
    uniforms: {
      uTex: { value: null },
      uDir: { value: new THREE.Vector2(1 / w, 0) },
    },
    vertexShader: /* glsl */ `varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }`,
    fragmentShader: /* glsl */ `
      precision highp float;
      uniform sampler2D uTex;
      uniform vec2 uDir;
      varying vec2 vUv;
      void main() {
        vec3 sum = texture2D(uTex, vUv).rgb * 0.227027;
        sum += texture2D(uTex, vUv + uDir * 1.384615).rgb * 0.316216;
        sum += texture2D(uTex, vUv - uDir * 1.384615).rgb * 0.316216;
        sum += texture2D(uTex, vUv + uDir * 3.230769).rgb * 0.070270;
        sum += texture2D(uTex, vUv - uDir * 3.230769).rgb * 0.070270;
        gl_FragColor = vec4(sum, 1.0);
      }
    `,
  });

  const finalMat = new THREE.ShaderMaterial({
    depthTest: false,
    depthWrite: false,
    uniforms: {
      uScene: { value: sceneRT.texture },
      uBloom1: { value: bloomA.texture },
      uBloom2: { value: bloomC.texture },
      uExposure: { value: 1.05 },
      uBloomStrength: { value: 0.42 },
      uContrast: { value: 1.06 },
      uSat: { value: 1.12 },
      uTime: { value: 0 },
      uWarmth: { value: 0.04 },
    },
    vertexShader: /* glsl */ `varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }`,
    fragmentShader: /* glsl */ `
      precision highp float;
      uniform sampler2D uScene;
      uniform sampler2D uBloom1;
      uniform sampler2D uBloom2;
      uniform float uExposure;
      uniform float uBloomStrength;
      uniform float uContrast;
      uniform float uSat;
      uniform float uTime;
      uniform float uWarmth;
      varying vec2 vUv;

      vec3 aces(vec3 x) {
        const float a = 2.51;
        const float b = 0.03;
        const float c = 2.43;
        const float d = 0.59;
        const float e = 0.14;
        return clamp((x * (a * x + b)) / (x * (c * x + d) + e), 0.0, 1.0);
      }

      void main() {
        vec2 cUv = vUv - 0.5;
        float dist = length(cUv);
        // Subtle radial lens chromatic aberration near edges
        float ca = dist * dist * 0.0022;
        vec3 col;
        col.r = texture2D(uScene, vUv + cUv * ca).r;
        col.g = texture2D(uScene, vUv).g;
        col.b = texture2D(uScene, vUv - cUv * ca).b;

        vec3 bloom = texture2D(uBloom1, vUv).rgb * 0.52 + texture2D(uBloom2, vUv).rgb * 0.68;
        col += bloom * uBloomStrength;
        col *= uExposure;

        // Filmic ACES tone mapping + subtle cinematic grade
        col = aces(col);
        // Slight warm highlights / cool shadows split toning
        float lum = dot(col, vec3(0.2126, 0.7152, 0.0722));
        col += vec3(uWarmth, uWarmth * 0.25, -uWarmth * 0.6) * smoothstep(0.4, 0.9, lum);
        col += vec3(-0.015, 0.004, 0.025) * (1.0 - smoothstep(0.0, 0.45, lum));

        // Saturation & contrast
        col = mix(vec3(lum), col, uSat);
        col = clamp((col - 0.5) * uContrast + 0.5, 0.0, 1.0);

        // Soft filmic vignette
        col *= mix(1.0, 0.78, smoothstep(0.42, 0.96, dist));

        // Subtle dithering grain to kill banding in sky gradients
        float grain = (fract(sin(dot(gl_FragCoord.xy + fract(uTime) * 100.0, vec2(12.9898, 78.233))) * 43758.5453) - 0.5) * 0.008;
        col = clamp(col + grain, 0.0, 1.0);

        // Gamma output (sRGB)
        col = pow(col, vec3(1.0 / 2.2));
        gl_FragColor = vec4(col, 1.0);
      }
    `,
  });

  const quadMesh = new THREE.Mesh(quadGeo, brightMat);
  const postScene = new THREE.Scene();
  postScene.add(quadMesh);

  return {
    sceneRT,
    brightMat,
    finalMat,
    resize(nw, nh) {
      const rw = Math.max(1, nw);
      const rh = Math.max(1, nh);
      sceneRT.setSize(rw, rh);
      bloomA.setSize(Math.max(1, rw >> 1), Math.max(1, rh >> 1));
      bloomB.setSize(Math.max(1, rw >> 1), Math.max(1, rh >> 1));
      bloomC.setSize(Math.max(1, rw >> 2), Math.max(1, rh >> 2));
      bloomD.setSize(Math.max(1, rw >> 2), Math.max(1, rh >> 2));
    },
    render(scene, camera, enableBloom = true) {
      renderer.setRenderTarget(sceneRT);
      renderer.clear();
      renderer.render(scene, camera);

      if (enableBloom) {
        // Bright pass -> bloomA
        quadMesh.material = brightMat;
        brightMat.uniforms.uTex.value = sceneRT.texture;
        renderer.setRenderTarget(bloomA);
        renderer.render(postScene, orthoCam);

        // Blur half-res H/V
        quadMesh.material = blurMat;
        blurMat.uniforms.uTex.value = bloomA.texture;
        blurMat.uniforms.uDir.value.set(1.5 / Math.max(1, bloomA.width), 0);
        renderer.setRenderTarget(bloomB);
        renderer.render(postScene, orthoCam);

        blurMat.uniforms.uTex.value = bloomB.texture;
        blurMat.uniforms.uDir.value.set(0, 1.5 / Math.max(1, bloomB.height));
        renderer.setRenderTarget(bloomA);
        renderer.render(postScene, orthoCam);

        // Blur quarter-res wide bloom halo
        blurMat.uniforms.uTex.value = bloomA.texture;
        blurMat.uniforms.uDir.value.set(2.2 / Math.max(1, bloomC.width), 0);
        renderer.setRenderTarget(bloomD);
        renderer.render(postScene, orthoCam);

        blurMat.uniforms.uTex.value = bloomD.texture;
        blurMat.uniforms.uDir.value.set(0, 2.2 / Math.max(1, bloomC.height));
        renderer.setRenderTarget(bloomC);
        renderer.render(postScene, orthoCam);
      }

      quadMesh.material = finalMat;
      const savedBloom = finalMat.uniforms.uBloomStrength.value;
      if (!enableBloom) finalMat.uniforms.uBloomStrength.value = 0.0;
      renderer.setRenderTarget(null);
      renderer.render(postScene, orthoCam);
      finalMat.uniforms.uBloomStrength.value = savedBloom;
    },
  };
}
