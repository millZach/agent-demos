/**
 * UltraRenderer — Pure WebGL2 Multi-Pass HDR Rendering Pipeline
 * for Voxel Minecraft New York City.
 *
 * Passes:
 *   1. Directional Shadow Map (2048x2048 depth texture, texel-snapped)
 *   2. HDR Main Scene MRT FBO (Color RGBA16F + Sun Occlusion RGBA16F + Depth24)
 *      2a. Atmospheric Sky Dome + Voxel Cumulus Cloud Layer
 *      2b. Opaque & Foliage Voxel Chunks (frustum-culled front-to-back)
 *      2c. Instanced Dynamic Entities (single draw call up to 36,000 boxes)
 *      2d. Water Pass (back-to-front, blended, Beer-Lambert depth + shadows)
 *      2e. Translucent Clear Glass Chunks + Hover Block Wireframe
 *   3. Half-Res Volumetric Crepuscular God Rays
 *   4. Multi-Level HDR Bloom (Quarter-Res + Eighth-Res Separable Ping-Pong)
 *   5. Final Composite (ACES Filmic + Lens Flare + Vignette + Dither)
 */

import { WORLD_X, WORLD_Y, WORLD_Z, WATER_LEVEL } from '../core/contracts.js';
import { createVoxelTextureAtlases } from './textures.js';
import {
  WORLD_VERT, WORLD_FRAG,
  SHADOW_VERT, SHADOW_FRAG,
  ENTITY_VERT, ENTITY_FRAG,
} from '../shaders/worldShaders.js';
import {
  SKY_VERT, SKY_FRAG,
  CLOUDS_VERT, CLOUDS_FRAG,
} from '../shaders/skyShaders.js';
import { WATER_VERT, WATER_FRAG } from '../shaders/waterShaders.js';
import {
  GODRAYS_VERT, GODRAYS_FRAG,
  BLOOM_EXTRACT_FRAG, BLOOM_BLUR_FRAG,
  COMPOSITE_FRAG,
} from '../shaders/postShaders.js';

const SHADOW_SIZE = 2048;
const MAX_POINT_LIGHTS = 32;
const DEFAULT_MAX_BOXES = 36000;
const BOX_STRIDE_FLOATS = 12; // x,y,z, sx,sy,sz, rotY, r,g,b, emissive, roughness

// ---------------------------------------------------------------------------
// Minimal Zero-Dependency Linear Math (Column-Major 4x4 Matrices)
// ---------------------------------------------------------------------------

export const mat4 = {
  create() {
    const out = new Float32Array(16);
    out[0] = 1; out[5] = 1; out[10] = 1; out[15] = 1;
    return out;
  },

  identity(out) {
    out.fill(0);
    out[0] = 1; out[5] = 1; out[10] = 1; out[15] = 1;
    return out;
  },

  perspective(out, fovyRad, aspect, near, far) {
    const f = 1.0 / Math.tan(fovyRad * 0.5);
    const nf = 1.0 / (near - far);
    out.fill(0);
    out[0] = f / Math.max(aspect, 0.001);
    out[5] = f;
    out[10] = (far + near) * nf;
    out[11] = -1.0;
    out[14] = (2.0 * far * near) * nf;
    return out;
  },

  ortho(out, left, right, bottom, top, near, far) {
    const lr = 1.0 / (left - right);
    const bt = 1.0 / (bottom - top);
    const nf = 1.0 / (near - far);
    out.fill(0);
    out[0] = -2.0 * lr;
    out[5] = -2.0 * bt;
    out[10] = 2.0 * nf;
    out[12] = (left + right) * lr;
    out[13] = (top + bottom) * bt;
    out[14] = (far + near) * nf;
    out[15] = 1.0;
    return out;
  },

  lookAt(out, eyeX, eyeY, eyeZ, centerX, centerY, centerZ, upX, upY, upZ) {
    let zx = eyeX - centerX;
    let zy = eyeY - centerY;
    let zz = eyeZ - centerZ;
    let len = Math.hypot(zx, zy, zz);
    if (len < 1e-6) {
      zz = 1.0;
    } else {
      zx /= len; zy /= len; zz /= len;
    }

    let xx = upY * zz - upZ * zy;
    let xy = upZ * zx - upX * zz;
    let xz = upX * zy - upY * zx;
    len = Math.hypot(xx, xy, xz);
    if (len < 1e-6) {
      // Degenerate up vector fallback
      xx = 1; xy = 0; xz = 0;
    } else {
      xx /= len; xy /= len; xz /= len;
    }

    const yx = zy * xz - zz * xy;
    const yy = zz * xx - zx * xz;
    const yz = zx * xy - zy * xx;

    out[0] = xx;  out[1] = yx;  out[2] = zx;  out[3] = 0;
    out[4] = xy;  out[5] = yy;  out[6] = zy;  out[7] = 0;
    out[8] = xz;  out[9] = yz;  out[10] = zz; out[11] = 0;
    out[12] = -(xx * eyeX + xy * eyeY + xz * eyeZ);
    out[13] = -(yx * eyeX + yy * eyeY + yz * eyeZ);
    out[14] = -(zx * eyeX + zy * eyeY + zz * eyeZ);
    out[15] = 1;
    return out;
  },

  multiply(out, a, b) {
    const a00 = a[0], a01 = a[1], a02 = a[2], a03 = a[3];
    const a10 = a[4], a11 = a[5], a12 = a[6], a13 = a[7];
    const a20 = a[8], a21 = a[9], a22 = a[10], a23 = a[11];
    const a30 = a[12], a31 = a[13], a32 = a[14], a33 = a[15];

    for (let col = 0; col < 4; col++) {
      const i = col * 4;
      const b0 = b[i], b1 = b[i + 1], b2 = b[i + 2], b3 = b[i + 3];
      out[i]     = b0 * a00 + b1 * a10 + b2 * a20 + b3 * a30;
      out[i + 1] = b0 * a01 + b1 * a11 + b2 * a21 + b3 * a31;
      out[i + 2] = b0 * a02 + b1 * a12 + b2 * a22 + b3 * a32;
      out[i + 3] = b0 * a03 + b1 * a13 + b2 * a23 + b3 * a33;
    }
    return out;
  },

  invert(out, m) {
    const a00 = m[0], a01 = m[1], a02 = m[2], a03 = m[3];
    const a10 = m[4], a11 = m[5], a12 = m[6], a13 = m[7];
    const a20 = m[8], a21 = m[9], a22 = m[10], a23 = m[11];
    const a30 = m[12], a31 = m[13], a32 = m[14], a33 = m[15];

    const b00 = a00 * a11 - a01 * a10;
    const b01 = a00 * a12 - a02 * a10;
    const b02 = a00 * a13 - a03 * a10;
    const b03 = a01 * a12 - a02 * a11;
    const b04 = a01 * a13 - a03 * a11;
    const b05 = a02 * a13 - a03 * a12;
    const b06 = a20 * a31 - a21 * a30;
    const b07 = a20 * a32 - a22 * a30;
    const b08 = a20 * a33 - a23 * a30;
    const b09 = a21 * a32 - a22 * a31;
    const b10 = a21 * a33 - a23 * a31;
    const b11 = a22 * a33 - a23 * a32;

    let det = b00 * b11 - b01 * b10 + b02 * b09 + b03 * b08 - b04 * b07 + b05 * b06;
    if (Math.abs(det) < 1e-12) return null;
    det = 1.0 / det;

    out[0] = (a11 * b11 - a12 * b10 + a13 * b09) * det;
    out[1] = (a02 * b10 - a01 * b11 - a03 * b09) * det;
    out[2] = (a31 * b05 - a32 * b04 + a33 * b03) * det;
    out[3] = (a22 * b04 - a21 * b05 - a23 * b03) * det;
    out[4] = (a12 * b08 - a10 * b11 - a13 * b07) * det;
    out[5] = (a00 * b11 - a02 * b08 + a03 * b07) * det;
    out[6] = (a32 * b02 - a30 * b05 - a33 * b01) * det;
    out[7] = (a20 * b05 - a22 * b02 + a23 * b01) * det;
    out[8] = (a10 * b10 - a11 * b08 + a13 * b06) * det;
    out[9] = (a01 * b08 - a00 * b10 - a03 * b06) * det;
    out[10] = (a30 * b04 - a31 * b02 + a33 * b00) * det;
    out[11] = (a21 * b02 - a20 * b04 - a23 * b00) * det;
    out[12] = (a11 * b07 - a10 * b09 - a12 * b06) * det;
    out[13] = (a00 * b09 - a01 * b07 + a02 * b06) * det;
    out[14] = (a31 * b01 - a30 * b03 - a32 * b00) * det;
    out[15] = (a20 * b03 - a21 * b01 + a22 * b00) * det;
    return out;
  },

  extractFrustumPlanes(m, outPlanes) {
    // Returns 6 inward-facing normalized planes [nx, ny, nz, d]
    const planes = outPlanes || [
      [0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0],
      [0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0],
    ];
    const setPlane = (p, a, b, c, d) => {
      const inv = 1.0 / (Math.hypot(a, b, c) || 1.0);
      p[0] = a * inv; p[1] = b * inv; p[2] = c * inv; p[3] = d * inv;
    };
    setPlane(planes[0], m[3] + m[0], m[7] + m[4], m[11] + m[8],  m[15] + m[12]); // Left
    setPlane(planes[1], m[3] - m[0], m[7] - m[4], m[11] - m[8],  m[15] - m[12]); // Right
    setPlane(planes[2], m[3] + m[1], m[7] + m[5], m[11] + m[9],  m[15] + m[13]); // Bottom
    setPlane(planes[3], m[3] - m[1], m[7] - m[5], m[11] - m[9],  m[15] - m[13]); // Top
    setPlane(planes[4], m[3] + m[2], m[7] + m[6], m[11] + m[10], m[15] + m[14]); // Near
    setPlane(planes[5], m[3] - m[2], m[7] - m[6], m[11] - m[10], m[15] - m[14]); // Far
    return planes;
  },
};

function clamp(v, lo, hi) {
  return v < lo ? lo : v > hi ? hi : v;
}

function smoothstep(edge0, edge1, x) {
  const t = clamp((x - edge0) / (edge1 - edge0), 0, 1);
  return t * t * (3 - 2 * t);
}

function lerp(a, b, t) {
  return a + (b - a) * t;
}

function lerp3(out, a, b, t) {
  out[0] = a[0] + (b[0] - a[0]) * t;
  out[1] = a[1] + (b[1] - a[1]) * t;
  out[2] = a[2] + (b[2] - a[2]) * t;
  return out;
}

function normalize3(x, y, z) {
  const l = Math.hypot(x, y, z) || 1;
  return [x / l, y / l, z / l];
}

// ---------------------------------------------------------------------------
// Dynamic Time-of-Day & Atmospheric Sun Physics
// ---------------------------------------------------------------------------

export function getSunState(timeOfDay = 6.15) {
  const t = ((timeOfDay % 24) + 24) % 24;

  // Daylight window tuned so t=6.15 puts the rising sun ~9.4° above East-Southeast
  // right over Brooklyn / East River for dramatic Manhattanhenge god rays!
  const sunrise = 5.35;
  const sunset = 18.65;
  const dayLen = sunset - sunrise;

  let sunDir;
  if (t >= sunrise && t <= sunset) {
    const u = (t - sunrise) / dayLen;
    const theta = u * Math.PI;
    const ex = Math.cos(theta);                 // +1 East -> -1 West
    const ey = Math.sin(theta) * 0.90;          // Arc height
    const ez = Math.sin(theta) * 0.28;          // Dead East/West at sunrise & sunset for Manhattanhenge!
    sunDir = normalize3(ex, ey, ez);
  } else {
    // Smooth night arc below the horizon
    const nightPos = t > sunset ? t - sunset : (t + 24) - sunset;
    const u = nightPos / (24 - dayLen);
    const theta = u * Math.PI;
    const ex = -Math.cos(theta);
    const ey = -Math.sin(theta) * 0.72;
    const ez = 0.22;
    sunDir = normalize3(ex, ey, ez);
  }

  const elev = sunDir[1]; // sin(elevation)
  const nightFactor = smoothstep(0.28, -0.10, elev);
  const goldenFactor = Math.exp(-Math.pow((elev - 0.14) / 0.19, 2.0)) * smoothstep(-0.14, 0.01, elev);
  const twilightFactor = Math.exp(-Math.pow((elev + 0.01) / 0.13, 2.0));
  const dayFactor = smoothstep(-0.04, 0.36, elev);

  // Moonlight vector (gentle opposite-side sky fill so nights remain sculptural)
  const moonDir = normalize3(-0.48, 0.68, 0.55);
  const isNight = elev < 0.02;
  const lightDir = elev > 0.03 ? sunDir : moonDir;

  // Color keystops (saturated linear HDR RGB for tear-jerking golden-rose-indigo sunrise!)
  const nightZenith = [0.008, 0.018, 0.062];
  const twilightZenith = [0.036, 0.056, 0.220];
  const sunriseZenith = [0.042, 0.095, 0.345];
  const noonZenith = [0.110, 0.335, 0.800];

  const nightHorizon = [0.030, 0.046, 0.115];
  const twilightHorizon = [0.560, 0.205, 0.240];
  const sunriseHorizon = [1.480, 0.580, 0.215];
  const noonHorizon = [0.520, 0.740, 0.960];

  const nightFog = [0.025, 0.040, 0.095];
  const sunriseFog = [0.760, 0.380, 0.220];
  const noonFog = [0.580, 0.745, 0.910];

  const nightAmbient = [0.048, 0.068, 0.140];
  const sunriseAmbient = [0.220, 0.205, 0.305];
  const noonAmbient = [0.385, 0.475, 0.610];

  const horizonSun = [1.00, 0.30, 0.08];
  const goldenSun = [1.00, 0.56, 0.20];
  const noonSun = [1.00, 0.95, 0.87];
  const moonCol = [0.46, 0.60, 0.90];

  const skyZenithColor = [0, 0, 0];
  const skyHorizonColor = [0, 0, 0];
  const fogColor = [0, 0, 0];
  const ambientColor = [0, 0, 0];
  const sunColor = [0, 0, 0];

  // Blend night -> noon base
  lerp3(skyZenithColor, nightZenith, noonZenith, dayFactor);
  lerp3(skyHorizonColor, nightHorizon, noonHorizon, dayFactor);
  lerp3(fogColor, nightFog, noonFog, dayFactor);
  lerp3(ambientColor, nightAmbient, noonAmbient, dayFactor);

  // Layer twilight indigo-rose
  lerp3(skyZenithColor, skyZenithColor, twilightZenith, twilightFactor * 0.90);
  lerp3(skyHorizonColor, skyHorizonColor, twilightHorizon, twilightFactor * 0.90);

  // Layer rich golden-apricot sunrise / sunset bloom
  lerp3(skyZenithColor, skyZenithColor, sunriseZenith, goldenFactor * 0.88);
  lerp3(skyHorizonColor, skyHorizonColor, sunriseHorizon, goldenFactor * 0.96);
  lerp3(fogColor, fogColor, sunriseFog, goldenFactor * 0.88);
  lerp3(ambientColor, ambientColor, sunriseAmbient, goldenFactor * 0.90);

  if (elev > 0.0) {
    const noonBlend = smoothstep(0.08, 0.46, elev);
    lerp3(sunColor, horizonSun, goldenSun, smoothstep(0.0, 0.14, elev));
    lerp3(sunColor, sunColor, noonSun, noonBlend);
  } else {
    lerp3(sunColor, moonCol, horizonSun, smoothstep(-0.08, 0.0, elev));
  }

  const sunRiseFade = smoothstep(-0.03, 0.09, elev);
  const sunIntensity = isNight
    ? lerp(0.55, 0.42, smoothstep(0.02, -0.20, elev))
    : lerp(2.5, 4.4, smoothstep(0.04, 0.45, elev)) * (0.76 + 0.24 * sunRiseFade) + goldenFactor * 1.85;

  // Keep windows, neon, streetlamps, and torch vividly warm at sunrise & electric at night
  const emissiveBoost = 1.15 + nightFactor * 1.65 + goldenFactor * 0.55;

  return {
    timeOfDay: t,
    sunDir,
    moonDir,
    lightDir,
    isNight,
    sunElevation: Math.asin(clamp(elev, -1, 1)) * (180 / Math.PI),
    sunColor,
    sunIntensity,
    skyZenithColor,
    skyHorizonColor,
    fogColor,
    ambientColor,
    nightFactor,
    goldenFactor,
    emissiveBoost,
  };
}

// ---------------------------------------------------------------------------
// InstanceBatch — Single-Draw-Call Instanced Voxel Box Renderer
// ---------------------------------------------------------------------------

export class InstanceBatch {
  constructor(maxBoxes = DEFAULT_MAX_BOXES) {
    this.maxBoxes = maxBoxes;
    this.data = new Float32Array(maxBoxes * BOX_STRIDE_FLOATS);
    this.count = 0;
  }

  reset() {
    this.count = 0;
  }

  pushBox(x, y, z, sx, sy, sz, rotY = 0, r = 1, g = 1, b = 1, emissive = 0, roughness = 0.65) {
    if (this.count >= this.maxBoxes) return false;
    const o = this.count * BOX_STRIDE_FLOATS;
    const d = this.data;
    d[o]      = x;
    d[o + 1]  = y;
    d[o + 2]  = z;
    d[o + 3]  = sx;
    d[o + 4]  = sy;
    d[o + 5]  = sz;
    d[o + 6]  = rotY;
    d[o + 7]  = r;
    d[o + 8]  = g;
    d[o + 9]  = b;
    d[o + 10] = emissive;
    d[o + 11] = roughness;
    this.count++;
    return true;
  }

  get subarray() {
    return this.data.subarray(0, this.count * BOX_STRIDE_FLOATS);
  }
}

// ---------------------------------------------------------------------------
// Internal Tiny Shaders (Entity Shadow Pass + Selection Wireframe)
// ---------------------------------------------------------------------------

const ENTITY_SHADOW_VERT = `#version 300 es
precision highp float;

layout(location = 0) in vec3 aPos;
layout(location = 2) in vec3 aInstPos;
layout(location = 3) in vec3 aInstScale;
layout(location = 4) in float aInstRotY;

uniform mat4 uLightViewProj;

void main() {
  vec3 p = aPos * aInstScale;
  float c = cos(aInstRotY);
  float s = sin(aInstRotY);
  vec3 rotated = vec3(p.x * c + p.z * s, p.y, -p.x * s + p.z * c);
  gl_Position = uLightViewProj * vec4(rotated + aInstPos, 1.0);
}
`;

const ENTITY_SHADOW_FRAG = `#version 300 es
precision highp float;
void main() {}
`;

const HIGHLIGHT_VERT = `#version 300 es
precision highp float;
layout(location = 0) in vec3 aPos;
uniform mat4 uViewProj;
uniform vec3 uBlockPos;
void main() {
  vec3 p = (aPos - 0.5) * 1.016 + 0.5 + uBlockPos;
  gl_Position = uViewProj * vec4(p, 1.0);
}
`;

const HIGHLIGHT_FRAG = `#version 300 es
precision highp float;
uniform vec4 uColor;
layout(location = 0) out vec4 fragColor;
void main() {
  fragColor = uColor;
}
`;

// ---------------------------------------------------------------------------
// Procedural Geometry Builders
// ---------------------------------------------------------------------------

function buildUnitCubeData() {
  // Unit cube [-0.5, +0.5]^3, 36 vertices (pos[3] + normal[3]), CCW outward faces
  const faces = [
    // +X
    { n: [1, 0, 0],  v: [[0.5,-0.5,-0.5], [0.5, 0.5,-0.5], [0.5, 0.5, 0.5], [0.5,-0.5, 0.5]] },
    // -X
    { n: [-1, 0, 0], v: [[-0.5,-0.5, 0.5], [-0.5, 0.5, 0.5], [-0.5, 0.5,-0.5], [-0.5,-0.5,-0.5]] },
    // +Y
    { n: [0, 1, 0],  v: [[-0.5, 0.5,-0.5], [-0.5, 0.5, 0.5], [0.5, 0.5, 0.5], [0.5, 0.5,-0.5]] },
    // -Y
    { n: [0, -1, 0], v: [[-0.5,-0.5, 0.5], [-0.5,-0.5,-0.5], [0.5,-0.5,-0.5], [0.5,-0.5, 0.5]] },
    // +Z
    { n: [0, 0, 1],  v: [[-0.5,-0.5, 0.5], [0.5,-0.5, 0.5], [0.5, 0.5, 0.5], [-0.5, 0.5, 0.5]] },
    // -Z
    { n: [0, 0, -1], v: [[0.5,-0.5,-0.5], [-0.5,-0.5,-0.5], [-0.5, 0.5,-0.5], [0.5, 0.5,-0.5]] },
  ];
  const out = new Float32Array(36 * 6);
  let k = 0;
  for (const f of faces) {
    const idx = [0, 1, 2, 0, 2, 3];
    for (const i of idx) {
      out[k++] = f.v[i][0];
      out[k++] = f.v[i][1];
      out[k++] = f.v[i][2];
      out[k++] = f.n[0];
      out[k++] = f.n[1];
      out[k++] = f.n[2];
    }
  }
  return out;
}

function buildWireCubeData() {
  const e = [
    [0,0,0],[1,0,0], [1,0,0],[1,0,1], [1,0,1],[0,0,1], [0,0,1],[0,0,0],
    [0,1,0],[1,1,0], [1,1,0],[1,1,1], [1,1,1],[0,1,1], [0,1,1],[0,1,0],
    [0,0,0],[0,1,0], [1,0,0],[1,1,0], [1,0,1],[1,1,1], [0,0,1],[0,1,1],
  ];
  const out = new Float32Array(e.length * 3);
  for (let i = 0; i < e.length; i++) {
    out[i * 3]     = e[i][0];
    out[i * 3 + 1] = e[i][1];
    out[i * 3 + 2] = e[i][2];
  }
  return out;
}

function buildCloudPlaneMesh() {
  // Giant horizontal sky quad at y = 138 spanning well past the expanded Minecraft Overworld horizon
  const y = 138.0;
  const minX = -1100.0;
  const maxX = WORLD_X + 1100.0;
  const minZ = -1100.0;
  const maxZ = WORLD_Z + 1100.0;
  const data = new Float32Array([
    minX, y, minZ,
    maxX, y, minZ,
    maxX, y, maxZ,
    minX, y, minZ,
    maxX, y, maxZ,
    minX, y, maxZ,
  ]);
  return { data, vertexCount: 6 };
}

// ---------------------------------------------------------------------------
// Shader & Framebuffer Helpers
// ---------------------------------------------------------------------------

function formatShaderLog(source, log) {
  const lines = source.split('\n');
  const numbered = lines
    .map((line, i) => `${String(i + 1).padStart(4, ' ')}: ${line}`)
    .join('\n');
  return `${log}\n--- Source ---\n${numbered}`;
}

function compileShader(gl, type, source, label) {
  const shader = gl.createShader(type);
  gl.shaderSource(shader, source);
  gl.compileShader(shader);
  if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) {
    const log = gl.getShaderInfoLog(shader) || 'Unknown shader compile error';
    const stage = type === gl.VERTEX_SHADER ? 'VERT' : 'FRAG';
    console.error(`[UltraRenderer] ${label} (${stage}) compile failed:\n${formatShaderLog(source, log)}`);
    gl.deleteShader(shader);
    throw new Error(`${label} ${stage} compile failed: ${log}`);
  }
  return shader;
}

function createProgram(gl, vertSrc, fragSrc, label, uniformNames = []) {
  const vs = compileShader(gl, gl.VERTEX_SHADER, vertSrc, label);
  const fs = compileShader(gl, gl.FRAGMENT_SHADER, fragSrc, label);
  const program = gl.createProgram();
  gl.attachShader(program, vs);
  gl.attachShader(program, fs);
  gl.linkProgram(program);
  gl.deleteShader(vs);
  gl.deleteShader(fs);

  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
    const log = gl.getProgramInfoLog(program) || 'Unknown program link error';
    console.error(`[UltraRenderer] ${label} link failed:\n${log}`);
    gl.deleteProgram(program);
    throw new Error(`${label} link failed: ${log}`);
  }

  const uniforms = {};
  for (const name of uniformNames) {
    uniforms[name] = gl.getUniformLocation(program, name);
  }
  return { program, uniforms, label };
}

function createColorTex(gl, width, height, internalFormat, format, type) {
  const tex = gl.createTexture();
  gl.bindTexture(gl.TEXTURE_2D, tex);
  gl.texImage2D(gl.TEXTURE_2D, 0, internalFormat, width, height, 0, format, type, null);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  return tex;
}

function createDepthTex(gl, width, height) {
  const tex = gl.createTexture();
  gl.bindTexture(gl.TEXTURE_2D, tex);
  gl.texImage2D(
    gl.TEXTURE_2D, 0, gl.DEPTH_COMPONENT24,
    width, height, 0, gl.DEPTH_COMPONENT, gl.UNSIGNED_INT, null
  );
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_COMPARE_MODE, gl.NONE);
  return tex;
}

// ---------------------------------------------------------------------------
// UltraRenderer
// ---------------------------------------------------------------------------

export class UltraRenderer {
  constructor(gl, options = {}) {
    this.gl = gl;
    this.webglError = null;
    this.ready = false;

    this.settings = {
      timeOfDay: 6.15,        // Iconic golden sunrise!
      godRaysIntensity: 1.05,
      bloomIntensity: 0.44,
      fogDensity: 0.00105,    // Softened so NYC skyline & snow-capped Minecraft peaks both shine!
      waterQuality: 1.0,
      cloudDensity: 0.88,
      renderDistance: 580,    // Full cross-Hudson & mountain-ring visibility
      autoCycleSun: false,
      exposure: 1.08,
      ...options.settings,
    };

    this.width = 0;
    this.height = 0;

    // Reusable scratch matrices & vectors (zero GC per frame)
    this._view = mat4.create();
    this._proj = mat4.create();
    this._viewProj = mat4.create();
    this._lightView = mat4.create();
    this._lightProj = mat4.create();
    this._lightViewProj = mat4.create();
    this._frustumPlanes = [
      [0,0,0,0],[0,0,0,0],[0,0,0,0],[0,0,0,0],[0,0,0,0],[0,0,0,0],
    ];
    this._lightPosRad = new Float32Array(MAX_POINT_LIGHTS * 4);
    this._lightColInt = new Float32Array(MAX_POINT_LIGHTS * 4);
    this._scoredLights = [];

    this._stats = {
      drawCalls: 0,
      triangles: 0,
      chunksRendered: 0,
      entityBoxes: 0,
      activeLights: 0,
      hdrEnabled: false,
      webglError: null,
    };

    // Detect HDR render target support safely (RGBA16F is natively linear-filterable in WebGL2)
    this.extColorFloat = gl.getExtension('EXT_color_buffer_float');
    this.extColorHalfFloat = gl.getExtension('EXT_color_buffer_half_float');
    gl.getExtension('OES_texture_float_linear');
    this.useHDR = Boolean(this.extColorFloat || this.extColorHalfFloat);
    this.colorInternalFormat = this.useHDR ? gl.RGBA16F : gl.RGBA8;
    this.colorType = this.useHDR ? gl.HALF_FLOAT : gl.UNSIGNED_BYTE;
    this._stats.hdrEnabled = this.useHDR;

    // Resources initialized in setup
    this.programs = {};
    this.textures = null;
    this.shadowFbo = null;
    this.shadowDepthTex = null;
    this.sceneFbo = null;
    this.sceneColorTex = null;
    this.sceneOccTex = null;
    this.sceneDepthTex = null;
    this.godRaysFbo = null;
    this.godRaysTex = null;
    this.bloomQ = [null, null];
    this.bloomE = [null, null];
    this.emptyVao = null;
    this.entityVao = null;
    this.entityCubeVbo = null;
    this.entityInstVbo = null;
    this.entityInstCapacity = 0;
    this.cloudVao = null;
    this.cloudVbo = null;
    this.cloudVertexCount = 0;
    this.highlightVao = null;
    this.highlightVbo = null;

    try {
      this._initTextures();
      this._initPrograms();
      this._initGeometry();
      this._initShadowMap();
      const w = gl.drawingBufferWidth || 1280;
      const h = gl.drawingBufferHeight || 720;
      this.resize(w, h);
      this.ready = true;
    } catch (err) {
      this.webglError = String(err && err.message ? err.message : err);
      this._stats.webglError = this.webglError;
      console.error('[UltraRenderer] Initialization failed:', err);
    }
  }

  _initTextures() {
    this.textures = createVoxelTextureAtlases(this.gl);
  }

  _initPrograms() {
    const gl = this.gl;

    const worldUniforms = [
      'uViewProj', 'uLightViewProj', 'uCamPos', 'uTime',
      'uSunDir', 'uSunColor', 'uSunIntensity',
      'uSkyZenith', 'uSkyHorizon', 'uAmbientColor',
      'uFogColor', 'uFogDensity', 'uNightFactor',
      'uEmissiveBoost', 'uIsGlassPass',
      'uAlbedoArray', 'uNormalArray', 'uPbrArray',
      'uShadowMap', 'uShadowTexelSize',
      'uPointLightPosRad', 'uPointLightColInt', 'uPointLightCount',
    ];
    this.programs.world = createProgram(gl, WORLD_VERT, WORLD_FRAG, 'WORLD', worldUniforms);

    this.programs.shadow = createProgram(gl, SHADOW_VERT, SHADOW_FRAG, 'SHADOW', [
      'uLightViewProj', 'uTime', 'uAlbedoArray',
    ]);

    this.programs.entityShadow = createProgram(gl, ENTITY_SHADOW_VERT, ENTITY_SHADOW_FRAG, 'ENTITY_SHADOW', [
      'uLightViewProj',
    ]);

    this.programs.entity = createProgram(gl, ENTITY_VERT, ENTITY_FRAG, 'ENTITY', [
      'uViewProj', 'uLightViewProj', 'uCamPos', 'uTime',
      'uSunDir', 'uSunColor', 'uSunIntensity',
      'uSkyZenith', 'uSkyHorizon', 'uAmbientColor',
      'uFogColor', 'uFogDensity', 'uNightFactor', 'uEmissiveBoost',
      'uShadowMap', 'uShadowTexelSize',
      'uPointLightPosRad', 'uPointLightColInt', 'uPointLightCount',
    ]);

    this.programs.sky = createProgram(gl, SKY_VERT, SKY_FRAG, 'SKY', [
      'uCamRight', 'uCamUp', 'uCamForward', 'uTanHalfFov', 'uAspect',
      'uCamPos', 'uSunDir', 'uSunColor', 'uSunIntensity',
      'uSkyZenith', 'uSkyHorizon', 'uFogColor',
      'uTime', 'uNightFactor', 'uCloudDensity',
    ]);

    this.programs.clouds = createProgram(gl, CLOUDS_VERT, CLOUDS_FRAG, 'CLOUDS', [
      'uViewProj', 'uCamPos', 'uSunDir', 'uSunColor',
      'uSkyZenith', 'uSkyHorizon', 'uTime', 'uCloudDensity', 'uNightFactor',
    ]);

    this.programs.water = createProgram(gl, WATER_VERT, WATER_FRAG, 'WATER', [
      'uViewProj', 'uLightViewProj', 'uCamPos', 'uTime',
      'uSunDir', 'uSunColor', 'uSunIntensity',
      'uSkyZenith', 'uSkyHorizon', 'uFogColor', 'uFogDensity', 'uNightFactor',
      'uShadowMap', 'uShadowTexelSize', 'uWaterQuality',
      'uPointLightPosRad', 'uPointLightColInt', 'uPointLightCount',
    ]);

    this.programs.godRays = createProgram(gl, GODRAYS_VERT, GODRAYS_FRAG, 'GODRAYS', [
      'uOcclusionTex', 'uSunScreenPos', 'uSunColor', 'uIntensity', 'uSunVisibility',
    ]);

    this.programs.bloomExtract = createProgram(gl, GODRAYS_VERT, BLOOM_EXTRACT_FRAG, 'BLOOM_EXTRACT', [
      'uSceneTex', 'uThreshold', 'uKnee',
    ]);

    this.programs.bloomBlur = createProgram(gl, GODRAYS_VERT, BLOOM_BLUR_FRAG, 'BLOOM_BLUR', [
      'uInputTex', 'uTexelSize', 'uDirection',
    ]);

    this.programs.composite = createProgram(gl, GODRAYS_VERT, COMPOSITE_FRAG, 'COMPOSITE', [
      'uSceneTex', 'uBloomTex', 'uGodRaysTex',
      'uBloomIntensity', 'uGodRaysIntensity', 'uExposure',
      'uSunScreenPos', 'uSunVisibility', 'uSunColor', 'uTime', 'uNightFactor',
    ]);

    this.programs.highlight = createProgram(gl, HIGHLIGHT_VERT, HIGHLIGHT_FRAG, 'HIGHLIGHT', [
      'uViewProj', 'uBlockPos', 'uColor',
    ]);

    // Bind static texture unit slots once
    const bindSampler = (prog, name, unit) => {
      const loc = prog.uniforms[name];
      if (loc !== null && loc !== undefined) {
        gl.useProgram(prog.program);
        gl.uniform1i(loc, unit);
      }
    };
    bindSampler(this.programs.world, 'uAlbedoArray', 0);
    bindSampler(this.programs.world, 'uNormalArray', 1);
    bindSampler(this.programs.world, 'uPbrArray', 2);
    bindSampler(this.programs.world, 'uShadowMap', 3);
    bindSampler(this.programs.shadow, 'uAlbedoArray', 0);
    bindSampler(this.programs.entity, 'uShadowMap', 3);
    bindSampler(this.programs.water, 'uShadowMap', 3);
    bindSampler(this.programs.godRays, 'uOcclusionTex', 0);
    bindSampler(this.programs.bloomExtract, 'uSceneTex', 0);
    bindSampler(this.programs.bloomBlur, 'uInputTex', 0);
    bindSampler(this.programs.composite, 'uSceneTex', 0);
    bindSampler(this.programs.composite, 'uBloomTex', 1);
    bindSampler(this.programs.composite, 'uGodRaysTex', 2);
    gl.useProgram(null);
  }

  _initGeometry() {
    const gl = this.gl;

    // Empty VAO for gl_VertexID fullscreen triangles
    this.emptyVao = gl.createVertexArray();

    // Unit cube geometry
    const cubeData = buildUnitCubeData();
    this.entityCubeVbo = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, this.entityCubeVbo);
    gl.bufferData(gl.ARRAY_BUFFER, cubeData, gl.STATIC_DRAW);

    // Instanced entity VAO (locations 0..5)
    this.entityInstCapacity = DEFAULT_MAX_BOXES;
    this.entityInstVbo = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, this.entityInstVbo);
    gl.bufferData(gl.ARRAY_BUFFER, this.entityInstCapacity * BOX_STRIDE_FLOATS * 4, gl.DYNAMIC_DRAW);

    this.entityVao = gl.createVertexArray();
    gl.bindVertexArray(this.entityVao);

    gl.bindBuffer(gl.ARRAY_BUFFER, this.entityCubeVbo);
    gl.enableVertexAttribArray(0); // aPos
    gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 24, 0);
    gl.enableVertexAttribArray(1); // aNormal
    gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 24, 12);

    const stride = BOX_STRIDE_FLOATS * 4;
    gl.bindBuffer(gl.ARRAY_BUFFER, this.entityInstVbo);
    gl.enableVertexAttribArray(2); // aInstPos (vec3 @ offset 0)
    gl.vertexAttribPointer(2, 3, gl.FLOAT, false, stride, 0);
    gl.vertexAttribDivisor(2, 1);

    gl.enableVertexAttribArray(3); // aInstScale (vec3 @ offset 12)
    gl.vertexAttribPointer(3, 3, gl.FLOAT, false, stride, 12);
    gl.vertexAttribDivisor(3, 1);

    gl.enableVertexAttribArray(4); // aInstRotY (float @ offset 24)
    gl.vertexAttribPointer(4, 1, gl.FLOAT, false, stride, 24);
    gl.vertexAttribDivisor(4, 1);

    gl.enableVertexAttribArray(5); // aInstColorEmis (vec4 @ offset 28)
    gl.vertexAttribPointer(5, 4, gl.FLOAT, false, stride, 28);
    gl.vertexAttribDivisor(5, 1);

    gl.enableVertexAttribArray(6); // aInstRough (float @ offset 44)
    gl.vertexAttribPointer(6, 1, gl.FLOAT, false, stride, 44);
    gl.vertexAttribDivisor(6, 1);

    gl.bindVertexArray(null);

    // Cloud Horizon Plane Mesh (loc 0 vec3 aPos)
    const cloudMesh = buildCloudPlaneMesh();
    this.cloudVertexCount = cloudMesh.vertexCount;
    this.cloudVao = gl.createVertexArray();
    this.cloudVbo = gl.createBuffer();
    gl.bindVertexArray(this.cloudVao);
    gl.bindBuffer(gl.ARRAY_BUFFER, this.cloudVbo);
    gl.bufferData(gl.ARRAY_BUFFER, cloudMesh.data, gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0); // aPos
    gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 12, 0);
    gl.bindVertexArray(null);

    // Wireframe block selection cube
    const wireData = buildWireCubeData();
    this.highlightVao = gl.createVertexArray();
    this.highlightVbo = gl.createBuffer();
    gl.bindVertexArray(this.highlightVao);
    gl.bindBuffer(gl.ARRAY_BUFFER, this.highlightVbo);
    gl.bufferData(gl.ARRAY_BUFFER, wireData, gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0);
    gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 12, 0);
    gl.bindVertexArray(null);
    gl.bindBuffer(gl.ARRAY_BUFFER, null);
  }

  _initShadowMap() {
    const gl = this.gl;
    this.shadowFbo = gl.createFramebuffer();
    this.shadowDepthTex = createDepthTex(gl, SHADOW_SIZE, SHADOW_SIZE);

    gl.bindFramebuffer(gl.FRAMEBUFFER, this.shadowFbo);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, this.shadowDepthTex, 0);
    gl.drawBuffers([gl.NONE]);
    gl.readBuffer(gl.NONE);

    const status = gl.checkFramebufferStatus(gl.FRAMEBUFFER);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.bindTexture(gl.TEXTURE_2D, null);
    if (status !== gl.FRAMEBUFFER_COMPLETE) {
      throw new Error(`Shadow FBO incomplete: 0x${status.toString(16)}`);
    }
  }

  _destroyScreenFbos() {
    const gl = this.gl;
    const delFbo = (fbo) => { if (fbo) gl.deleteFramebuffer(fbo); };
    const delTex = (tex) => { if (tex) gl.deleteTexture(tex); };

    delFbo(this.sceneFbo);
    delTex(this.sceneColorTex);
    delTex(this.sceneOccTex);
    delTex(this.sceneDepthTex);
    this.sceneFbo = this.sceneColorTex = this.sceneOccTex = this.sceneDepthTex = null;

    delFbo(this.godRaysFbo);
    delTex(this.godRaysTex);
    this.godRaysFbo = this.godRaysTex = null;

    for (let i = 0; i < 2; i++) {
      if (this.bloomQ[i]) { delFbo(this.bloomQ[i].fbo); delTex(this.bloomQ[i].tex); this.bloomQ[i] = null; }
      if (this.bloomE[i]) { delFbo(this.bloomE[i].fbo); delTex(this.bloomE[i].tex); this.bloomE[i] = null; }
    }
  }

  _buildSingleTarget(w, h, internalFormat, type) {
    const gl = this.gl;
    const tex = createColorTex(gl, w, h, internalFormat, gl.RGBA, type);
    const fbo = gl.createFramebuffer();
    gl.bindFramebuffer(gl.FRAMEBUFFER, fbo);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tex, 0);
    gl.drawBuffers([gl.COLOR_ATTACHMENT0]);
    const status = gl.checkFramebufferStatus(gl.FRAMEBUFFER);
    return { fbo, tex, w, h, status };
  }

  _allocateScreenFbos(w, h, internalFormat, type) {
    const gl = this.gl;

    // Pass 2: Main Scene MRT FBO
    this.sceneFbo = gl.createFramebuffer();
    this.sceneColorTex = createColorTex(gl, w, h, internalFormat, gl.RGBA, type);
    this.sceneOccTex = createColorTex(gl, w, h, internalFormat, gl.RGBA, type);
    this.sceneDepthTex = createDepthTex(gl, w, h);

    gl.bindFramebuffer(gl.FRAMEBUFFER, this.sceneFbo);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, this.sceneColorTex, 0);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT1, gl.TEXTURE_2D, this.sceneOccTex, 0);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, this.sceneDepthTex, 0);
    gl.drawBuffers([gl.COLOR_ATTACHMENT0, gl.COLOR_ATTACHMENT1]);
    let status = gl.checkFramebufferStatus(gl.FRAMEBUFFER);
    if (status !== gl.FRAMEBUFFER_COMPLETE) {
      gl.bindFramebuffer(gl.FRAMEBUFFER, null);
      return false;
    }

    // Pass 3: Half-Res God Rays FBO
    const hw = Math.max(1, Math.ceil(w / 2));
    const hh = Math.max(1, Math.ceil(h / 2));
    const gr = this._buildSingleTarget(hw, hh, internalFormat, type);
    this.godRaysFbo = gr.fbo;
    this.godRaysTex = gr.tex;
    this.godRaysW = hw;
    this.godRaysH = hh;
    if (gr.status !== gl.FRAMEBUFFER_COMPLETE) {
      gl.bindFramebuffer(gl.FRAMEBUFFER, null);
      return false;
    }

    // Pass 4: Quarter-Res + Eighth-Res Bloom Ping-Pong
    const qw = Math.max(1, Math.ceil(w / 4));
    const qh = Math.max(1, Math.ceil(h / 4));
    const ew = Math.max(1, Math.ceil(w / 8));
    const eh = Math.max(1, Math.ceil(h / 8));
    for (let i = 0; i < 2; i++) {
      this.bloomQ[i] = this._buildSingleTarget(qw, qh, internalFormat, type);
      this.bloomE[i] = this._buildSingleTarget(ew, eh, internalFormat, type);
      if (
        this.bloomQ[i].status !== gl.FRAMEBUFFER_COMPLETE ||
        this.bloomE[i].status !== gl.FRAMEBUFFER_COMPLETE
      ) {
        gl.bindFramebuffer(gl.FRAMEBUFFER, null);
        return false;
      }
    }

    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.bindTexture(gl.TEXTURE_2D, null);
    return true;
  }

  resize(width, height) {
    const w = Math.max(1, Math.floor(width || 1));
    const h = Math.max(1, Math.floor(height || 1));
    if (w === this.width && h === this.height && this.sceneFbo) return;

    this.width = w;
    this.height = h;
    this._destroyScreenFbos();

    let ok = this._allocateScreenFbos(w, h, this.colorInternalFormat, this.colorType);
    if (!ok && this.useHDR) {
      console.warn('[UltraRenderer] RGBA16F FBO incomplete; falling back gracefully to RGBA8.');
      this._destroyScreenFbos();
      this.useHDR = false;
      this.colorInternalFormat = this.gl.RGBA8;
      this.colorType = this.gl.UNSIGNED_BYTE;
      this._stats.hdrEnabled = false;
      ok = this._allocateScreenFbos(w, h, this.colorInternalFormat, this.colorType);
    }
    if (!ok) {
      throw new Error('Failed to allocate WebGL2 screen framebuffers.');
    }
  }

  setSettings(partial = {}) {
    Object.assign(this.settings, partial);
    if (partial.timeOfDay !== undefined) {
      this.settings.timeOfDay = ((Number(partial.timeOfDay) % 24) + 24) % 24;
    }
  }

  getSunState(timeOfDay = this.settings.timeOfDay) {
    return getSunState(timeOfDay);
  }

  getStats() {
    return { ...this._stats };
  }

  _normalizeCamera(cam) {
    const pos = cam.pos || [356, 48, 430];
    const fov = cam.fov !== undefined ? cam.fov : (58 * Math.PI / 180);
    const aspect = cam.aspect || (this.width / Math.max(1, this.height));
    const near = cam.near !== undefined ? cam.near : 0.4;
    const far = cam.far !== undefined ? cam.far : 1150.0;

    let forward = cam.forward;
    let right = cam.right;
    let up = cam.up;

    if (!forward || !right || !up) {
      const target = cam.target || [195, 34, 345];
      forward = normalize3(target[0] - pos[0], target[1] - pos[1], target[2] - pos[2]);
      // World up (0,1,0) cross fallback if looking straight up/down
      const refUp = Math.abs(forward[1]) > 0.99 ? [0, 0, -1] : [0, 1, 0];
      right = normalize3(
        forward[1] * refUp[2] - forward[2] * refUp[1],
        forward[2] * refUp[0] - forward[0] * refUp[2],
        forward[0] * refUp[1] - forward[1] * refUp[0]
      );
      up = normalize3(
        right[1] * forward[2] - right[2] * forward[1],
        right[2] * forward[0] - right[0] * forward[2],
        right[0] * forward[1] - right[1] * forward[0]
      );
    }

    const view = cam.view || mat4.lookAt(
      this._view,
      pos[0], pos[1], pos[2],
      pos[0] + forward[0], pos[1] + forward[1], pos[2] + forward[2],
      up[0], up[1], up[2]
    );
    const proj = cam.proj || mat4.perspective(this._proj, fov, aspect, near, far);
    const viewProj = cam.viewProj || mat4.multiply(this._viewProj, proj, view);

    return { pos, forward, right, up, fov, aspect, near, far, view, proj, viewProj };
  }

  _updateShadowMatrix(camPos, camForward, sunDir) {
    const frustumSize = 240.0;
    const half = frustumSize * 0.5;
    const texelWorld = frustumSize / SHADOW_SIZE;

    // Anchor tightly ahead of camera across the expanded Minecraft Overworld + NYC bounds
    let ax = clamp(camPos[0] + camForward[0] * 78, -180, WORLD_X + 180);
    let ay = clamp(camPos[1] * 0.35 + 16, 12, 68);
    let az = clamp(camPos[2] + camForward[2] * 78, -180, WORLD_Z + 180);

    // Build light basis (Y-up unless near zenith)
    const up = Math.abs(sunDir[1]) > 0.96 ? [0, 0, 1] : [0, 1, 0];
    const dist = 260.0;
    mat4.lookAt(
      this._lightView,
      ax + sunDir[0] * dist,
      ay + sunDir[1] * dist,
      az + sunDir[2] * dist,
      ax, ay, az,
      up[0], up[1], up[2]
    );
    mat4.ortho(this._lightProj, -half, half, -half, half, 10.0, 560.0);

    // Texel-snap light translation in light clip space to stop shadow swimming
    const m = this._lightView;
    const tx = m[0] * ax + m[4] * ay + m[8] * az + m[12];
    const ty = m[1] * ax + m[5] * ay + m[9] * az + m[13];
    const snapX = Math.round(tx / texelWorld) * texelWorld - tx;
    const snapY = Math.round(ty / texelWorld) * texelWorld - ty;
    m[12] += snapX;
    m[13] += snapY;

    mat4.multiply(this._lightViewProj, this._lightProj, this._lightView);
    return this._lightViewProj;
  }

  _collectPointLights(camPos, store, extraLights, time) {
    const scored = this._scoredLights;
    scored.length = 0;

    const pushSource = (arr) => {
      if (!arr) return;
      for (let i = 0; i < arr.length; i++) {
        const l = arr[i];
        if (!l) continue;
        const dx = l.x - camPos[0];
        const dy = l.y - camPos[1];
        const dz = l.z - camPos[2];
        const distSq = dx * dx + dy * dy + dz * dz;
        const rad = l.radius || 14.0;
        if (distSq > (rad + 220) * (rad + 220)) continue;
        // Favor nearby bright lights & NYPD flashing police strobes
        const priority = distSq - (l.police ? 1800 : 0) - (l.intensity || 1) * 90;
        scored.push({ l, priority });
      }
    };

    if (store && store.dynamicLights) pushSource(store.dynamicLights);
    if (extraLights) pushSource(extraLights);

    if (scored.length > MAX_POINT_LIGHTS) {
      scored.sort((a, b) => a.priority - b.priority);
    }

    const count = Math.min(MAX_POINT_LIGHTS, scored.length);
    const posRad = this._lightPosRad;
    const colInt = this._lightColInt;

    for (let i = 0; i < count; i++) {
      const l = scored[i].l;
      let r = l.r !== undefined ? l.r : 1.0;
      let g = l.g !== undefined ? l.g : 0.72;
      let b = l.b !== undefined ? l.b : 0.38;
      let intensity = l.intensity !== undefined ? l.intensity : 2.0;
      const radius = l.radius !== undefined ? l.radius : 14.0;

      if (l.flicker) {
        const f = Number(l.flicker);
        const phase = l.x * 0.73 + l.z * 1.19;
        intensity *= 1.0 + f * (
          0.55 * Math.sin(time * 7.3 + phase) +
          0.35 * Math.sin(time * 13.7 + phase * 1.7) +
          0.10 * Math.sin(time * 29.1 + phase * 0.4)
        );
      }

      if (l.police === 'red') {
        const strobe = Math.pow(0.5 + 0.5 * Math.sin(time * 13.0), 4.0);
        r = 1.0; g = 0.08; b = 0.12;
        intensity *= 0.25 + 1.85 * strobe;
      } else if (l.police === 'blue') {
        const strobe = Math.pow(0.5 + 0.5 * Math.sin(time * 13.0 + Math.PI), 4.0);
        r = 0.10; g = 0.36; b = 1.0;
        intensity *= 0.25 + 1.85 * strobe;
      } else if (l.police === true) {
        const cycle = Math.sin(time * 10.5 + (l.x + l.z) * 0.1);
        if (cycle >= 0) {
          r = 1.0; g = 0.08; b = 0.10;
        } else {
          r = 0.08; g = 0.35; b = 1.0;
        }
        intensity *= 0.65 + 1.25 * Math.pow(Math.abs(cycle), 2.0);
      }

      const o = i * 4;
      posRad[o]     = l.x;
      posRad[o + 1] = l.y;
      posRad[o + 2] = l.z;
      posRad[o + 3] = radius;
      colInt[o]     = r;
      colInt[o + 1] = g;
      colInt[o + 2] = b;
      colInt[o + 3] = Math.max(0, intensity);
    }

    // Clear remaining tail slots cleanly
    for (let i = count; i < MAX_POINT_LIGHTS; i++) {
      const o = i * 4;
      posRad[o] = posRad[o + 1] = posRad[o + 2] = posRad[o + 3] = 0;
      colInt[o] = colInt[o + 1] = colInt[o + 2] = colInt[o + 3] = 0;
    }

    this._stats.activeLights = count;
    return count;
  }

  _uploadPointLights(u) {
    const gl = this.gl;
    if (u.uPointLightPosRad) gl.uniform4fv(u.uPointLightPosRad, this._lightPosRad);
    if (u.uPointLightColInt) gl.uniform4fv(u.uPointLightColInt, this._lightColInt);
    if (u.uPointLightCount) gl.uniform1i(u.uPointLightCount, this._stats.activeLights);
  }

  _uploadEntityBuffer(entityBatch) {
    if (!entityBatch || entityBatch.count <= 0) return 0;
    const gl = this.gl;
    const count = Math.min(entityBatch.count, DEFAULT_MAX_BOXES);

    gl.bindBuffer(gl.ARRAY_BUFFER, this.entityInstVbo);
    if (count > this.entityInstCapacity) {
      this.entityInstCapacity = count;
      gl.bufferData(gl.ARRAY_BUFFER, this.entityInstCapacity * BOX_STRIDE_FLOATS * 4, gl.DYNAMIC_DRAW);
    }
    gl.bufferSubData(gl.ARRAY_BUFFER, 0, entityBatch.data.subarray(0, count * BOX_STRIDE_FLOATS));
    gl.bindBuffer(gl.ARRAY_BUFFER, null);
    return count;
  }

  renderEntities(entityBatch, countOverride = null) {
    const gl = this.gl;
    const count = countOverride !== null ? countOverride : this._uploadEntityBuffer(entityBatch);
    if (count <= 0) return 0;

    gl.bindVertexArray(this.entityVao);
    gl.drawArraysInstanced(gl.TRIANGLES, 0, 36, count);
    this._stats.drawCalls++;
    this._stats.triangles += count * 12;
    this._stats.entityBoxes = count;
    return count;
  }

  _drawChunkPass(chunks, layerKey, reverse = false) {
    const gl = this.gl;
    let drawn = 0;
    const start = reverse ? chunks.length - 1 : 0;
    const end = reverse ? -1 : chunks.length;
    const step = reverse ? -1 : 1;

    for (let i = start; i !== end; i += step) {
      const ch = chunks[i];
      const mesh = ch && ch[layerKey];
      if (!mesh || !mesh.vao || !mesh.indexCount) continue;
      gl.bindVertexArray(mesh.vao);
      gl.drawElements(gl.TRIANGLES, mesh.indexCount, mesh.indexType || gl.UNSIGNED_INT, 0);
      this._stats.drawCalls++;
      this._stats.triangles += (mesh.indexCount / 3) | 0;
      drawn++;
    }
    return drawn;
  }

  _computeSunScreenState(cam, sunDir) {
    const vp = cam.viewProj;
    // Project directional point at far distance along sunDir relative to camera
    const wx = cam.pos[0] + sunDir[0] * 1000.0;
    const wy = cam.pos[1] + sunDir[1] * 1000.0;
    const wz = cam.pos[2] + sunDir[2] * 1000.0;
    const cx = vp[0] * wx + vp[4] * wy + vp[8] * wz + vp[12];
    const cy = vp[1] * wx + vp[5] * wy + vp[9] * wz + vp[13];
    const cw = vp[3] * wx + vp[7] * wy + vp[11] * wz + vp[15];

    const dotFwd =
      cam.forward[0] * sunDir[0] +
      cam.forward[1] * sunDir[1] +
      cam.forward[2] * sunDir[2];

    if (cw <= 0.001 || dotFwd <= 0.02) {
      return { uvX: 0.5, uvY: 0.5, visibility: 0.0 };
    }

    const ndcX = cx / cw;
    const ndcY = cy / cw;
    const uvX = ndcX * 0.5 + 0.5;
    const uvY = ndcY * 0.5 + 0.5;

    const dx = Math.max(0, Math.abs(ndcX) - 1.0);
    const dy = Math.max(0, Math.abs(ndcY) - 1.0);
    const offEdge = Math.hypot(dx, dy);

    const horizonVis = smoothstep(-0.04, 0.07, sunDir[1]);
    const forwardVis = smoothstep(0.02, 0.35, dotFwd);
    const edgeVis = 1.0 - smoothstep(0.0, 0.65, offEdge);
    const visibility = horizonVis * forwardVis * edgeVis;

    return { uvX, uvY, visibility };
  }

  _filterByDistance(chunks, camPos) {
    const maxDist = this.settings.renderDistance || 560;
    const maxDistSq = maxDist * maxDist;
    const out = [];
    for (let i = 0; i < chunks.length; i++) {
      const ch = chunks[i];
      if (!ch) continue;
      if (ch.bounds) {
        const cx = (ch.bounds.minX + ch.bounds.maxX) * 0.5;
        const cz = (ch.bounds.minZ + ch.bounds.maxZ) * 0.5;
        const dx = cx - camPos[0];
        const dz = cz - camPos[2];
        if (dx * dx + dz * dz > maxDistSq) continue;
      } else if (ch.wx0 !== undefined && ch.wz0 !== undefined) {
        const dx = (ch.wx0 + 8) - camPos[0];
        const dz = (ch.wz0 + 8) - camPos[2];
        if (dx * dx + dz * dz > maxDistSq) continue;
      } else if (ch.cx !== undefined && ch.cz !== undefined) {
        const dx = (ch.cx * 16 + 8) - camPos[0];
        const dz = (ch.cz * 16 + 8) - camPos[2];
        if (dx * dx + dz * dz > maxDistSq) continue;
      }
      out.push(ch);
    }
    return out;
  }

  renderFrame({
    camera,
    time = 0,
    dt = 0,
    chunkManager = null,
    store = null,
    entityBatch = null,
    extraLights = null,
    hoverBlock = null,
  }) {
    if (!this.ready) return;
    const gl = this.gl;

    // Auto-cycle time of day smoothly if requested
    if (this.settings.autoCycleSun && dt > 0) {
      this.settings.timeOfDay = (this.settings.timeOfDay + dt * 0.28) % 24;
    }

    // Ensure FBO size tracks drawing buffer
    const dbW = gl.drawingBufferWidth || this.width || 1280;
    const dbH = gl.drawingBufferHeight || this.height || 720;
    if (dbW !== this.width || dbH !== this.height) {
      this.resize(dbW, dbH);
    }

    // Reset per-frame telemetry
    this._stats.drawCalls = 0;
    this._stats.triangles = 0;
    this._stats.chunksRendered = 0;
    this._stats.entityBoxes = 0;

    const cam = this._normalizeCamera(camera);
    const sun = this.getSunState(this.settings.timeOfDay);
    const lightVP = this._updateShadowMatrix(cam.pos, cam.forward, sun.lightDir);
    const lightCount = this._collectPointLights(cam.pos, store, extraLights, time);
    const sunScreen = this._computeSunScreenState(cam, sun.sunDir);
    const tanHalfFov = Math.tan(cam.fov * 0.5);
    const shadowTexel = 1.0 / SHADOW_SIZE;

    // Frustum culling & chunk visibility
    mat4.extractFrustumPlanes(cam.viewProj, this._frustumPlanes);
    let visibleChunks = [];
    if (chunkManager && typeof chunkManager.getVisibleChunks === 'function') {
      const res = chunkManager.getVisibleChunks(this._frustumPlanes, cam.pos);
      visibleChunks = Array.isArray(res) ? res : (res && res.opaque) ? res.opaque : [];
      visibleChunks = this._filterByDistance(visibleChunks, cam.pos);
    }

    // Gather shadow casters (visible chunks + nearby chunks behind camera aren't lost at sunrise angles)
    let shadowChunks = visibleChunks;
    if (chunkManager && typeof chunkManager.getVisibleChunks === 'function') {
      const lp = mat4.extractFrustumPlanes(lightVP);
      const res = chunkManager.getVisibleChunks(lp, cam.pos);
      shadowChunks = Array.isArray(res) ? res : (res && res.opaque) ? res.opaque : visibleChunks;
    }

    // Upload dynamic entity boxes once for both shadow & color passes
    const entityCount = this._uploadEntityBuffer(entityBatch);

    // -----------------------------------------------------------------------
    // PASS 1: Directional Shadow Map (2048x2048)
    // -----------------------------------------------------------------------
    gl.bindFramebuffer(gl.FRAMEBUFFER, this.shadowFbo);
    gl.viewport(0, 0, SHADOW_SIZE, SHADOW_SIZE);
    gl.colorMask(false, false, false, false);
    gl.depthMask(true);
    gl.enable(gl.DEPTH_TEST);
    gl.depthFunc(gl.LEQUAL);
    gl.disable(gl.BLEND);
    gl.enable(gl.CULL_FACE);
    gl.cullFace(gl.BACK);
    gl.enable(gl.POLYGON_OFFSET_FILL);
    gl.polygonOffset(2.0, 4.0);
    gl.clear(gl.DEPTH_BUFFER_BIT);

    {
      const p = this.programs.shadow;
      gl.useProgram(p.program);
      if (p.uniforms.uLightViewProj) gl.uniformMatrix4fv(p.uniforms.uLightViewProj, false, lightVP);
      if (p.uniforms.uTime) gl.uniform1f(p.uniforms.uTime, time);
      gl.activeTexture(gl.TEXTURE0);
      gl.bindTexture(gl.TEXTURE_2D_ARRAY, this.textures.albedoArray);
      this._drawChunkPass(shadowChunks, 'opaque', false);
    }

    if (entityCount > 0) {
      const p = this.programs.entityShadow;
      gl.useProgram(p.program);
      if (p.uniforms.uLightViewProj) gl.uniformMatrix4fv(p.uniforms.uLightViewProj, false, lightVP);
      gl.bindVertexArray(this.entityVao);
      gl.drawArraysInstanced(gl.TRIANGLES, 0, 36, entityCount);
      this._stats.drawCalls++;
      this._stats.triangles += entityCount * 12;
    }

    gl.disable(gl.POLYGON_OFFSET_FILL);
    gl.colorMask(true, true, true, true);

    // -----------------------------------------------------------------------
    // PASS 2: HDR Main Scene FBO (Color + God-Ray Occlusion MRT)
    // -----------------------------------------------------------------------
    gl.bindFramebuffer(gl.FRAMEBUFFER, this.sceneFbo);
    gl.viewport(0, 0, this.width, this.height);
    gl.drawBuffers([gl.COLOR_ATTACHMENT0, gl.COLOR_ATTACHMENT1]);
    gl.clearBufferfv(gl.COLOR, 0, [sun.skyHorizonColor[0], sun.skyHorizonColor[1], sun.skyHorizonColor[2], 1.0]);
    gl.clearBufferfv(gl.COLOR, 1, [0.0, 0.0, 0.0, 1.0]);
    gl.clear(gl.DEPTH_BUFFER_BIT);

    // 2a. Atmospheric Scattering Sky Dome (depth off)
    gl.disable(gl.DEPTH_TEST);
    gl.depthMask(false);
    gl.disable(gl.CULL_FACE);
    gl.disable(gl.BLEND);
    {
      const p = this.programs.sky;
      const u = p.uniforms;
      gl.useProgram(p.program);
      if (u.uCamRight) gl.uniform3fv(u.uCamRight, cam.right);
      if (u.uCamUp) gl.uniform3fv(u.uCamUp, cam.up);
      if (u.uCamForward) gl.uniform3fv(u.uCamForward, cam.forward);
      if (u.uTanHalfFov) gl.uniform1f(u.uTanHalfFov, tanHalfFov);
      if (u.uAspect) gl.uniform1f(u.uAspect, cam.aspect);
      if (u.uCamPos) gl.uniform3fv(u.uCamPos, cam.pos);
      if (u.uSunDir) gl.uniform3fv(u.uSunDir, sun.sunDir);
      if (u.uSunColor) gl.uniform3fv(u.uSunColor, sun.sunColor);
      if (u.uSunIntensity) gl.uniform1f(u.uSunIntensity, sun.sunIntensity);
      if (u.uSkyZenith) gl.uniform3fv(u.uSkyZenith, sun.skyZenithColor);
      if (u.uSkyHorizon) gl.uniform3fv(u.uSkyHorizon, sun.skyHorizonColor);
      if (u.uFogColor) gl.uniform3fv(u.uFogColor, sun.fogColor);
      if (u.uTime) gl.uniform1f(u.uTime, time);
      if (u.uNightFactor) gl.uniform1f(u.uNightFactor, sun.nightFactor);
      if (u.uCloudDensity) gl.uniform1f(u.uCloudDensity, this.settings.cloudDensity);

      gl.bindVertexArray(this.emptyVao);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
      this._stats.drawCalls++;
      this._stats.triangles++;
    }

    // 2a-ii. Lit Voxel Cumulus Cloud Layer (two-sided horizontal plane at y=138)
    if (this.settings.cloudDensity > 0.02 && this.cloudVertexCount > 0) {
      gl.enable(gl.DEPTH_TEST);
      gl.depthMask(false);
      gl.disable(gl.CULL_FACE);
      gl.enable(gl.BLEND);
      gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);

      const p = this.programs.clouds;
      const u = p.uniforms;
      gl.useProgram(p.program);
      if (u.uViewProj) gl.uniformMatrix4fv(u.uViewProj, false, cam.viewProj);
      if (u.uCamPos) gl.uniform3fv(u.uCamPos, cam.pos);
      if (u.uSunDir) gl.uniform3fv(u.uSunDir, sun.sunDir);
      if (u.uSunColor) gl.uniform3fv(u.uSunColor, sun.sunColor);
      if (u.uSkyZenith) gl.uniform3fv(u.uSkyZenith, sun.skyZenithColor);
      if (u.uSkyHorizon) gl.uniform3fv(u.uSkyHorizon, sun.skyHorizonColor);
      if (u.uTime) gl.uniform1f(u.uTime, time);
      if (u.uCloudDensity) gl.uniform1f(u.uCloudDensity, this.settings.cloudDensity);
      if (u.uNightFactor) gl.uniform1f(u.uNightFactor, sun.nightFactor);

      gl.bindVertexArray(this.cloudVao);
      gl.drawArrays(gl.TRIANGLES, 0, this.cloudVertexCount);
      this._stats.drawCalls++;
      this._stats.triangles += (this.cloudVertexCount / 3) | 0;
    }

    // Bind PBR Texture Arrays + Shadow Map for world/entity/water passes
    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(gl.TEXTURE_2D_ARRAY, this.textures.albedoArray);
    gl.activeTexture(gl.TEXTURE1);
    gl.bindTexture(gl.TEXTURE_2D_ARRAY, this.textures.normalArray);
    gl.activeTexture(gl.TEXTURE2);
    gl.bindTexture(gl.TEXTURE_2D_ARRAY, this.textures.pbrArray);
    gl.activeTexture(gl.TEXTURE3);
    gl.bindTexture(gl.TEXTURE_2D, this.shadowDepthTex);

    // 2b. Opaque & Foliage Voxel Chunks (front-to-back)
    gl.enable(gl.DEPTH_TEST);
    gl.depthFunc(gl.LEQUAL);
    gl.depthMask(true);
    gl.disable(gl.BLEND);
    gl.enable(gl.CULL_FACE);
    gl.cullFace(gl.BACK);
    {
      const p = this.programs.world;
      const u = p.uniforms;
      gl.useProgram(p.program);
      if (u.uViewProj) gl.uniformMatrix4fv(u.uViewProj, false, cam.viewProj);
      if (u.uLightViewProj) gl.uniformMatrix4fv(u.uLightViewProj, false, lightVP);
      if (u.uCamPos) gl.uniform3fv(u.uCamPos, cam.pos);
      if (u.uTime) gl.uniform1f(u.uTime, time);
      if (u.uSunDir) gl.uniform3fv(u.uSunDir, sun.sunDir);
      if (u.uSunColor) gl.uniform3fv(u.uSunColor, sun.sunColor);
      if (u.uSunIntensity) gl.uniform1f(u.uSunIntensity, sun.sunIntensity);
      if (u.uSkyZenith) gl.uniform3fv(u.uSkyZenith, sun.skyZenithColor);
      if (u.uSkyHorizon) gl.uniform3fv(u.uSkyHorizon, sun.skyHorizonColor);
      if (u.uAmbientColor) gl.uniform3fv(u.uAmbientColor, sun.ambientColor);
      if (u.uFogColor) gl.uniform3fv(u.uFogColor, sun.fogColor);
      if (u.uFogDensity) gl.uniform1f(u.uFogDensity, this.settings.fogDensity);
      if (u.uNightFactor) gl.uniform1f(u.uNightFactor, sun.nightFactor);
      if (u.uEmissiveBoost) gl.uniform1f(u.uEmissiveBoost, sun.emissiveBoost);
      if (u.uIsGlassPass) gl.uniform1f(u.uIsGlassPass, 0.0);
      if (u.uShadowTexelSize) gl.uniform2f(u.uShadowTexelSize, shadowTexel, shadowTexel);
      this._uploadPointLights(u);

      this._stats.chunksRendered = this._drawChunkPass(visibleChunks, 'opaque', false);
    }

    // 2c. Instanced Dynamic Entities (single draw call)
    if (entityCount > 0) {
      const p = this.programs.entity;
      const u = p.uniforms;
      gl.useProgram(p.program);
      if (u.uViewProj) gl.uniformMatrix4fv(u.uViewProj, false, cam.viewProj);
      if (u.uLightViewProj) gl.uniformMatrix4fv(u.uLightViewProj, false, lightVP);
      if (u.uCamPos) gl.uniform3fv(u.uCamPos, cam.pos);
      if (u.uTime) gl.uniform1f(u.uTime, time);
      if (u.uSunDir) gl.uniform3fv(u.uSunDir, sun.sunDir);
      if (u.uSunColor) gl.uniform3fv(u.uSunColor, sun.sunColor);
      if (u.uSunIntensity) gl.uniform1f(u.uSunIntensity, sun.sunIntensity);
      if (u.uSkyZenith) gl.uniform3fv(u.uSkyZenith, sun.skyZenithColor);
      if (u.uSkyHorizon) gl.uniform3fv(u.uSkyHorizon, sun.skyHorizonColor);
      if (u.uAmbientColor) gl.uniform3fv(u.uAmbientColor, sun.ambientColor);
      if (u.uFogColor) gl.uniform3fv(u.uFogColor, sun.fogColor);
      if (u.uFogDensity) gl.uniform1f(u.uFogDensity, this.settings.fogDensity);
      if (u.uNightFactor) gl.uniform1f(u.uNightFactor, sun.nightFactor);
      if (u.uEmissiveBoost) gl.uniform1f(u.uEmissiveBoost, sun.emissiveBoost);
      if (u.uShadowTexelSize) gl.uniform2f(u.uShadowTexelSize, shadowTexel, shadowTexel);
      this._uploadPointLights(u);

      this.renderEntities(entityBatch, entityCount);
    }

    // 2d. Breathtaking Water Pass (back-to-front, blended)
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
    gl.depthMask(false);
    gl.disable(gl.CULL_FACE);
    {
      const p = this.programs.water;
      const u = p.uniforms;
      gl.useProgram(p.program);
      if (u.uViewProj) gl.uniformMatrix4fv(u.uViewProj, false, cam.viewProj);
      if (u.uLightViewProj) gl.uniformMatrix4fv(u.uLightViewProj, false, lightVP);
      if (u.uCamPos) gl.uniform3fv(u.uCamPos, cam.pos);
      if (u.uTime) gl.uniform1f(u.uTime, time);
      if (u.uSunDir) gl.uniform3fv(u.uSunDir, sun.sunDir);
      if (u.uSunColor) gl.uniform3fv(u.uSunColor, sun.sunColor);
      if (u.uSunIntensity) gl.uniform1f(u.uSunIntensity, sun.sunIntensity);
      if (u.uSkyZenith) gl.uniform3fv(u.uSkyZenith, sun.skyZenithColor);
      if (u.uSkyHorizon) gl.uniform3fv(u.uSkyHorizon, sun.skyHorizonColor);
      if (u.uFogColor) gl.uniform3fv(u.uFogColor, sun.fogColor);
      if (u.uFogDensity) gl.uniform1f(u.uFogDensity, this.settings.fogDensity);
      if (u.uNightFactor) gl.uniform1f(u.uNightFactor, sun.nightFactor);
      if (u.uEmissiveBoost) gl.uniform1f(u.uEmissiveBoost, sun.emissiveBoost);
      if (u.uShadowTexelSize) gl.uniform2f(u.uShadowTexelSize, shadowTexel, shadowTexel);
      if (u.uWaterQuality) gl.uniform1f(u.uWaterQuality, this.settings.waterQuality);
      this._uploadPointLights(u);

      this._drawChunkPass(visibleChunks, 'water', true);
    }

    // 2e. Translucent Clear Glass Chunks (back-to-front)
    {
      const p = this.programs.world;
      const u = p.uniforms;
      gl.useProgram(p.program);
      if (u.uIsGlassPass) gl.uniform1f(u.uIsGlassPass, 1.0);
      this._drawChunkPass(visibleChunks, 'glass', true);
      if (u.uIsGlassPass) gl.uniform1f(u.uIsGlassPass, 0.0);
    }

    // 2e-ii. Wireframe Block Selection Highlight (color buffer only so god-rays stay crisp)
    if (hoverBlock && hoverBlock.x !== undefined) {
      gl.drawBuffers([gl.COLOR_ATTACHMENT0, gl.NONE]);
      const p = this.programs.highlight;
      gl.useProgram(p.program);
      if (p.uniforms.uViewProj) gl.uniformMatrix4fv(p.uniforms.uViewProj, false, cam.viewProj);
      if (p.uniforms.uBlockPos) gl.uniform3f(p.uniforms.uBlockPos, hoverBlock.x, hoverBlock.y, hoverBlock.z);
      const pulse = 0.72 + 0.25 * Math.sin(time * 5.0);
      if (p.uniforms.uColor) gl.uniform4f(p.uniforms.uColor, 1.0, 0.90, 0.58, pulse);
      gl.bindVertexArray(this.highlightVao);
      gl.drawArrays(gl.LINES, 0, 24);
      this._stats.drawCalls++;
    }

    gl.bindVertexArray(this.emptyVao);
    gl.disable(gl.BLEND);
    gl.disable(gl.DEPTH_TEST);
    gl.disable(gl.CULL_FACE);

    // -----------------------------------------------------------------------
    // PASS 3: Half-Res Volumetric Crepuscular God Rays
    // -----------------------------------------------------------------------
    gl.bindFramebuffer(gl.FRAMEBUFFER, this.godRaysFbo);
    gl.drawBuffers([gl.COLOR_ATTACHMENT0]);
    gl.viewport(0, 0, this.godRaysW, this.godRaysH);
    {
      const p = this.programs.godRays;
      const u = p.uniforms;
      gl.useProgram(p.program);
      gl.activeTexture(gl.TEXTURE0);
      gl.bindTexture(gl.TEXTURE_2D, this.sceneOccTex);
      if (u.uSunScreenPos) gl.uniform2f(u.uSunScreenPos, sunScreen.uvX, sunScreen.uvY);
      if (u.uSunColor) gl.uniform3fv(u.uSunColor, sun.sunColor);
      if (u.uIntensity) gl.uniform1f(u.uIntensity, this.settings.godRaysIntensity);
      if (u.uSunVisibility) gl.uniform1f(u.uSunVisibility, sunScreen.visibility);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
      this._stats.drawCalls++;
      this._stats.triangles++;
    }

    // -----------------------------------------------------------------------
    // PASS 4: Multi-Level HDR Bloom (Quarter-Res + Eighth-Res Ping-Pong)
    // -----------------------------------------------------------------------
    // 4a. Extract bright highlights -> Quarter[0]
    const q0 = this.bloomQ[0], q1 = this.bloomQ[1];
    const e0 = this.bloomE[0], e1 = this.bloomE[1];

    gl.bindFramebuffer(gl.FRAMEBUFFER, q0.fbo);
    gl.viewport(0, 0, q0.w, q0.h);
    {
      const p = this.programs.bloomExtract;
      gl.useProgram(p.program);
      gl.activeTexture(gl.TEXTURE0);
      gl.bindTexture(gl.TEXTURE_2D, this.sceneColorTex);
      if (p.uniforms.uThreshold) gl.uniform1f(p.uniforms.uThreshold, this.useHDR ? 1.05 : 0.72);
      if (p.uniforms.uKnee) gl.uniform1f(p.uniforms.uKnee, 0.50);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
      this._stats.drawCalls++;
      this._stats.triangles++;
    }

    // 4b. Separable Gaussian Blur Helper
    const blurPass = (srcTex, dst, dirX, dirY) => {
      const p = this.programs.bloomBlur;
      gl.bindFramebuffer(gl.FRAMEBUFFER, dst.fbo);
      gl.viewport(0, 0, dst.w, dst.h);
      gl.useProgram(p.program);
      gl.activeTexture(gl.TEXTURE0);
      gl.bindTexture(gl.TEXTURE_2D, srcTex);
      if (p.uniforms.uTexelSize) gl.uniform2f(p.uniforms.uTexelSize, 1.0 / dst.w, 1.0 / dst.h);
      if (p.uniforms.uDirection) gl.uniform2f(p.uniforms.uDirection, dirX, dirY);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
      this._stats.drawCalls++;
      this._stats.triangles++;
    };

    // Quarter-res horizontal & vertical blur
    blurPass(q0.tex, q1, 1.0, 0.0);
    blurPass(q1.tex, q0, 0.0, 1.0);
    // Downsample & wide eighth-res blur ping-pong (silky halation!)
    blurPass(q0.tex, e0, 1.0, 0.0);
    blurPass(e0.tex, e1, 0.0, 1.0);
    blurPass(e1.tex, e0, 1.25, 0.0);
    blurPass(e0.tex, e1, 0.0, 1.25);

    // -----------------------------------------------------------------------
    // PASS 5: Final ACES Filmic Composite to Screen
    // -----------------------------------------------------------------------
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.viewport(0, 0, this.width, this.height);
    {
      const p = this.programs.composite;
      const u = p.uniforms;
      gl.useProgram(p.program);

      gl.activeTexture(gl.TEXTURE0);
      gl.bindTexture(gl.TEXTURE_2D, this.sceneColorTex);
      gl.activeTexture(gl.TEXTURE1);
      gl.bindTexture(gl.TEXTURE_2D, e1.tex);
      gl.activeTexture(gl.TEXTURE2);
      gl.bindTexture(gl.TEXTURE_2D, this.godRaysTex);

      if (u.uBloomIntensity) gl.uniform1f(u.uBloomIntensity, this.settings.bloomIntensity);
      if (u.uGodRaysIntensity) gl.uniform1f(u.uGodRaysIntensity, this.settings.godRaysIntensity);
      if (u.uExposure) gl.uniform1f(u.uExposure, this.settings.exposure);
      if (u.uSunScreenPos) gl.uniform2f(u.uSunScreenPos, sunScreen.uvX, sunScreen.uvY);
      if (u.uSunVisibility) gl.uniform1f(u.uSunVisibility, sunScreen.visibility);
      if (u.uSunColor) gl.uniform3fv(u.uSunColor, sun.sunColor);
      if (u.uTime) gl.uniform1f(u.uTime, time);
      if (u.uNightFactor) gl.uniform1f(u.uNightFactor, sun.nightFactor);

      gl.drawArrays(gl.TRIANGLES, 0, 3);
      this._stats.drawCalls++;
      this._stats.triangles++;
    }

    // Tidy GL state
    gl.bindVertexArray(null);
    gl.activeTexture(gl.TEXTURE0);
    gl.useProgram(null);
  }

  dispose() {
    const gl = this.gl;
    this._destroyScreenFbos();

    if (this.shadowFbo) gl.deleteFramebuffer(this.shadowFbo);
    if (this.shadowDepthTex) gl.deleteTexture(this.shadowDepthTex);
    this.shadowFbo = this.shadowDepthTex = null;

    if (this.textures) {
      if (this.textures.albedoArray) gl.deleteTexture(this.textures.albedoArray);
      if (this.textures.normalArray) gl.deleteTexture(this.textures.normalArray);
      if (this.textures.pbrArray) gl.deleteTexture(this.textures.pbrArray);
      this.textures = null;
    }

    for (const key of Object.keys(this.programs)) {
      const p = this.programs[key];
      if (p && p.program) gl.deleteProgram(p.program);
    }
    this.programs = {};

    const delBuf = (b) => { if (b) gl.deleteBuffer(b); };
    const delVao = (v) => { if (v) gl.deleteVertexArray(v); };

    delVao(this.emptyVao);
    delVao(this.entityVao);
    delBuf(this.entityCubeVbo);
    delBuf(this.entityInstVbo);
    delVao(this.cloudVao);
    delBuf(this.cloudVbo);
    delVao(this.highlightVao);
    delBuf(this.highlightVbo);

    this.ready = false;
  }
}

export { WATER_LEVEL };
