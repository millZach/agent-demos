/**
 * Authentic Minecraft Overworld surrounding Voxel NYC (x in [0, 448), z in [0, 576)).
 * Builds four seamless Minecraft biomes across x in [-160, 608), z in [-160, 736):
 *   1. West Bank: Plains, oak/birch forest, classic Survival Village (11 cottages,
 *      Hilltop Survival Cabin & deck, wheat farms, hay bales, well, animal pens, dock),
 *      cliffside stepped waterfall, turquoise pond & torch-lit diamond ore cave.
 *   2. North: Extreme Hills jagged snow-capped peaks (up to y=106), natural stone
 *      arch overhang, taiga spruce forest & two fjord waterfalls.
 *   3. East of Brooklyn: Sunrise forest hills (oak/birch/cherry), low golden saddle
 *      valley at z=432..508 preserving Brooklyn Bridge sunrise rays, Giant Red
 *      Mushroom Grove & wooden survival watchtower.
 *   4. South NY Harbor: Continuous Minecraft ocean, 8 sandy/wooded/sea-stack islands
 *      & red-brick/cobble lighthouse keeping Liberty/WTC sightlines 100% clear.
 */

import {
  WORLD_X,
  WORLD_Y,
  WORLD_Z,
  WORLD_MIN_X,
  WORLD_MAX_X,
  WORLD_MIN_Z,
  WORLD_MAX_Z,
  WATER_LEVEL,
  GROUND_Y,
  BLOCK,
} from '../core/contracts.js';
import { mulberry32, fbm2D, valueNoise2D } from '../core/voxelStore.js';

const GRID_X = WORLD_MAX_X - WORLD_MIN_X;
const GRID_Z = WORLD_MAX_Z - WORLD_MIN_Z;
const GRID_CHUNKS_X = GRID_X >> 4;
const GRID_CHUNKS_Z = GRID_Z >> 4;

const COARSE_STEP = 4;
const COARSE_W = Math.floor(GRID_X / COARSE_STEP) + 1;
const COARSE_H = Math.floor(GRID_Z / COARSE_STEP) + 1;

function clamp(v, lo, hi) {
  return v < lo ? lo : v > hi ? hi : v;
}

function lerp(a, b, t) {
  return a + (b - a) * t;
}

function smoothstep(edge0, edge1, x) {
  const t = clamp((x - edge0) / (edge1 - edge0), 0, 1);
  return t * t * (3 - 2 * t);
}

function fastHash2D(x, z, seed = 0) {
  let h = Math.imul(x | 0, 374761393);
  h = (h + Math.imul(z | 0, 668265263)) | 0;
  h = (h + Math.imul(seed | 0, 1442695041)) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
}

function fastHash3D(x, y, z, seed = 0) {
  let h = Math.imul(x | 0, 374761393);
  h = (h + Math.imul(y | 0, 1274126177)) | 0;
  h = (h + Math.imul(z | 0, 668265263)) | 0;
  h = (h + Math.imul(seed | 0, 1442695041)) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
}

function isInsideNYC(x, z) {
  return x >= 0 && x < WORLD_X && z >= 0 && z < WORLD_Z;
}

function isProtectedLiberty(x, z) {
  return x >= 14 && x <= 52 && z >= 514 && z <= 552;
}

function isProtectedBridge(x, z) {
  return x >= 306 && x <= 398 && z >= 450 && z <= 478;
}

// South harbor islands (carefully clear of Statue of Liberty [-16..115, 515..650] & WTC rays)
const OCEAN_ISLANDS = [
  { x: 178, z: 636, r: 17, h: 16.6, biome: 'lighthouse' },
  { x: -88, z: 642, r: 15, h: 16.8, biome: 'oak' },
  { x: 64, z: 684, r: 14, h: 17.2, biome: 'pine' },
  { x: 276, z: 668, r: 19, h: 18.0, biome: 'mixed' },
  { x: 368, z: 628, r: 12, h: 27.5, biome: 'seastack' },
  { x: 444, z: 656, r: 16, h: 17.4, biome: 'birch' },
  { x: 122, z: 702, r: 11, h: 15.2, biome: 'sandbar' },
  { x: 534, z: 646, r: 15, h: 18.6, biome: 'pine' },
];

// North Extreme Hills dramatic mountain peaks
const NORTH_PEAKS = [
  { x: -74, z: -106, rx: 66, rz: 58, h: 92, name: 'West Fjord Peak' },
  { x: 86, z: -112, rx: 68, rz: 54, h: 103, name: 'Uptown Crag' },
  { x: 196, z: -124, rx: 78, rz: 60, h: 106, name: 'Central Grand Peak' },
  { x: 348, z: -110, rx: 66, rz: 54, h: 96, name: 'East River Spire' },
  { x: 506, z: -104, rx: 74, rz: 58, h: 88, name: 'Taiga Massif' },
];

function createFastWriter(store) {
  const blocks = store.blocks;
  const chunkMaxY = store.chunkMaxY;

  function setRaw(x, y, z, id) {
    const ix = x | 0;
    const iy = y | 0;
    const iz = z | 0;
    if (
      ix < WORLD_MIN_X || ix >= WORLD_MAX_X ||
      iy < 0 || iy >= WORLD_Y ||
      iz < WORLD_MIN_Z || iz >= WORLD_MAX_Z
    ) {
      return;
    }
    const val = id & 0xff;
    if (isInsideNYC(ix, iz)) {
      // Only blend outer river edges where existing block is AIR or WATER
      if (ix > 4 && ix < WORLD_X - 4 && iz > 4 && iz < WORLD_Z - 4) return;
      if (isProtectedLiberty(ix, iz) || isProtectedBridge(ix, iz)) return;
      const gx = ix - WORLD_MIN_X;
      const gz = iz - WORLD_MIN_Z;
      const idx = (gz * GRID_X + gx) * WORLD_Y + iy;
      const cur = blocks[idx];
      if (cur !== BLOCK.AIR && cur !== BLOCK.WATER) return;
      blocks[idx] = val;
      if (val !== BLOCK.AIR) {
        const cIdx = (gz >> 4) * GRID_CHUNKS_X + (gx >> 4);
        if (iy > chunkMaxY[cIdx]) chunkMaxY[cIdx] = iy;
      }
      return;
    }
    const gx = ix - WORLD_MIN_X;
    const gz = iz - WORLD_MIN_Z;
    blocks[(gz * GRID_X + gx) * WORLD_Y + iy] = val;
    if (val !== BLOCK.AIR) {
      const cIdx = (gz >> 4) * GRID_CHUNKS_X + (gx >> 4);
      if (iy > chunkMaxY[cIdx]) chunkMaxY[cIdx] = iy;
    }
  }

  function setOuter(x, y, z, id) {
    const ix = x | 0;
    const iy = y | 0;
    const iz = z | 0;
    if (
      ix < WORLD_MIN_X || ix >= WORLD_MAX_X ||
      iy < 0 || iy >= WORLD_Y ||
      iz < WORLD_MIN_Z || iz >= WORLD_MAX_Z
    ) {
      return;
    }
    if (isInsideNYC(ix, iz)) return;
    const gx = ix - WORLD_MIN_X;
    const gz = iz - WORLD_MIN_Z;
    blocks[(gz * GRID_X + gx) * WORLD_Y + iy] = id & 0xff;
    if (id !== BLOCK.AIR) {
      const cIdx = (gz >> 4) * GRID_CHUNKS_X + (gx >> 4);
      if (iy > chunkMaxY[cIdx]) chunkMaxY[cIdx] = iy;
    }
  }

  function getRaw(x, y, z) {
    const ix = x | 0;
    const iy = y | 0;
    const iz = z | 0;
    if (
      ix < WORLD_MIN_X || ix >= WORLD_MAX_X ||
      iy < 0 || iy >= WORLD_Y ||
      iz < WORLD_MIN_Z || iz >= WORLD_MAX_Z
    ) {
      return BLOCK.AIR;
    }
    const gx = ix - WORLD_MIN_X;
    const gz = iz - WORLD_MIN_Z;
    return blocks[(gz * GRID_X + gx) * WORLD_Y + iy];
  }

  function setIfAir(x, y, z, id) {
    const ix = x | 0;
    const iy = y | 0;
    const iz = z | 0;
    if (isInsideNYC(ix, iz)) return;
    if (
      ix < WORLD_MIN_X || ix >= WORLD_MAX_X ||
      iy < 0 || iy >= WORLD_Y ||
      iz < WORLD_MIN_Z || iz >= WORLD_MAX_Z
    ) {
      return;
    }
    const gx = ix - WORLD_MIN_X;
    const gz = iz - WORLD_MIN_Z;
    const idx = (gz * GRID_X + gx) * WORLD_Y + iy;
    if (blocks[idx] !== BLOCK.AIR) return;
    blocks[idx] = id & 0xff;
    if (id !== BLOCK.AIR) {
      const cIdx = (gz >> 4) * GRID_CHUNKS_X + (gx >> 4);
      if (iy > chunkMaxY[cIdx]) chunkMaxY[cIdx] = iy;
    }
  }

  function fillBox(x0, y0, z0, x1, y1, z1, id, allowShoreBlend = false) {
    const minX = Math.max(WORLD_MIN_X, Math.min(x0 | 0, x1 | 0));
    const maxX = Math.min(WORLD_MAX_X - 1, Math.max(x0 | 0, x1 | 0));
    const minY = Math.max(0, Math.min(y0 | 0, y1 | 0));
    const maxY = Math.min(WORLD_Y - 1, Math.max(y0 | 0, y1 | 0));
    const minZ = Math.max(WORLD_MIN_Z, Math.min(z0 | 0, z1 | 0));
    const maxZ = Math.min(WORLD_MAX_Z - 1, Math.max(z0 | 0, z1 | 0));
    const val = id & 0xff;

    for (let z = minZ; z <= maxZ; z++) {
      const gz = z - WORLD_MIN_Z;
      const zRow = gz * GRID_X;
      const cRow = (gz >> 4) * GRID_CHUNKS_X;
      for (let x = minX; x <= maxX; x++) {
        if (isInsideNYC(x, z)) {
          if (!allowShoreBlend) continue;
          if (x > 4 && x < WORLD_X - 4 && z > 4 && z < WORLD_Z - 4) continue;
          if (isProtectedLiberty(x, z) || isProtectedBridge(x, z)) continue;
          const gx = x - WORLD_MIN_X;
          const colBase = (zRow + gx) * WORLD_Y;
          for (let y = minY; y <= maxY; y++) {
            const cur = blocks[colBase + y];
            if (cur === BLOCK.AIR || cur === BLOCK.WATER) {
              blocks[colBase + y] = val;
            }
          }
          if (val !== BLOCK.AIR) {
            const cIdx = cRow + (gx >> 4);
            if (maxY > chunkMaxY[cIdx]) chunkMaxY[cIdx] = maxY;
          }
          continue;
        }
        const gx = x - WORLD_MIN_X;
        const colBase = (zRow + gx) * WORLD_Y;
        blocks.fill(val, colBase + minY, colBase + maxY + 1);
        if (val !== BLOCK.AIR) {
          const cIdx = cRow + (gx >> 4);
          if (maxY > chunkMaxY[cIdx]) chunkMaxY[cIdx] = maxY;
        }
      }
    }
  }

  return { setRaw, setOuter, getRaw, setIfAir, fillBox, blocks, chunkMaxY };
}

function buildNoiseField() {
  const macro = new Float32Array(COARSE_W * COARSE_H);
  const ridge = new Float32Array(COARSE_W * COARSE_H);
  const detail = new Float32Array(COARSE_W * COARSE_H);

  for (let gz = 0; gz < COARSE_H; gz++) {
    const wz = WORLD_MIN_Z + gz * COARSE_STEP;
    const row = gz * COARSE_W;
    for (let gx = 0; gx < COARSE_W; gx++) {
      const wx = WORLD_MIN_X + gx * COARSE_STEP;
      macro[row + gx] = fbm2D(wx * 0.0095, wz * 0.0095, 3, 4109);
      const r0 = 1.0 - Math.abs(valueNoise2D(wx * 0.017, wz * 0.017, 9203) * 2.0 - 1.0);
      const r1 = 1.0 - Math.abs(valueNoise2D(wx * 0.036, wz * 0.036, 7717) * 2.0 - 1.0);
      ridge[row + gx] = r0 * 0.72 + r1 * 0.28;
      detail[row + gx] = valueNoise2D(wx * 0.042, wz * 0.042, 5501);
    }
  }

  function sample(arr, wx, wz) {
    const fx = clamp((wx - WORLD_MIN_X) / COARSE_STEP, 0, COARSE_W - 1.001);
    const fz = clamp((wz - WORLD_MIN_Z) / COARSE_STEP, 0, COARSE_H - 1.001);
    const x0 = fx | 0;
    const z0 = fz | 0;
    const tx = fx - x0;
    const tz = fz - z0;
    const r0 = z0 * COARSE_W;
    const r1 = r0 + COARSE_W;
    const a = arr[r0 + x0] + (arr[r0 + x0 + 1] - arr[r0 + x0]) * tx;
    const b = arr[r1 + x0] + (arr[r1 + x0 + 1] - arr[r1 + x0]) * tx;
    return a + (b - a) * tz;
  }

  return {
    macro: (x, z) => sample(macro, x, z),
    ridge: (x, z) => sample(ridge, x, z),
    detail: (x, z) => sample(detail, x, z),
  };
}

function computeHeight(x, z, noise) {
  const nMacro = noise.macro(x, z);
  const nRidge = noise.ridge(x, z);
  const nDetail = noise.detail(x, z);

  // Base ocean floor for outer NY Harbor & river mouths
  let h = 4.2 + nMacro * 4.5 + (nDetail - 0.5) * 1.8;

  // --- 1. WEST BANK (x < 0): Plains, Village, Waterfall Cliff ---
  if (x < 0) {
    const shoreWave = Math.sin(z * 0.015) * 5.0 + Math.cos(z * 0.037 + 0.8) * 3.0 + (nDetail - 0.5) * 4.5;
    // Push west shore gracefully back toward ocean south of z=535
    const southCurve = z > 525 ? smoothstep(525, 650, z) * 95.0 : 0.0;
    const shoreX = -18 + shoreWave - southCurve;
    const inland = shoreX - x;

    if (inland > -14) {
      const bankRise = smoothstep(-10, 8, inland);
      const hills = smoothstep(8, 125, inland);
      const westPlain = 13.0 + bankRise * (3.2 + nDetail * 2.4) + hills * (12.0 + nMacro * 18.0 + nRidge * 8.0);
      h = Math.max(h, westPlain);
    }

    // West shore shallows easing smoothly into Hudson riverbed
    if (x > shoreX && z < 560) {
      const dist = x - shoreX;
      const shelf = lerp(11.6, 5.4 + nDetail * 2.2, smoothstep(0, 18, dist));
      h = Math.max(h, shelf);
    }

    // Keep 42nd St Manhattanhenge sightline (z=276..312) gently low & flat!
    if (z >= 270 && z <= 318) {
      const zBand = (1 - smoothstep(10, 22, Math.abs(z - 294))) * smoothstep(-4, -22, x);
      const cap = 17.5 + smoothstep(-95, -160, x) * 5.0;
      if (h > cap) h = lerp(h, cap, zBand * 0.96);
    }

    // Flat terraced Minecraft Village meadow (x=-116..-22, z=250..370)
    const vMaskX = smoothstep(-126, -108, x) * (1 - smoothstep(-28, -14, x));
    const vMaskZ = smoothstep(240, 256, z) * (1 - smoothstep(362, 378, z));
    const vMask = vMaskX * vMaskZ;
    if (vMask > 0.001) {
      // Slightly sloping meadow from y=20 west to y=15 near Hudson dock
      const dockSlope = smoothstep(-46, -22, x);
      const targetV = lerp(19.0 + (nDetail - 0.5) * 1.4, 14.8, dockSlope);
      h = lerp(h, targetV, vMask * 0.94);
    }

    // Hilltop knoll for Player Survival Cabin & Lookout Deck (x=-58..-34, z=313..338)
    const kx = (x - (-46)) / 15.0;
    const kz = (z - 325) / 14.0;
    const kd = kx * kx + kz * kz;
    if (kd < 1.65) {
      const kMask = smoothstep(1.65, 0.42, kd);
      h = lerp(h, 25.0, kMask);
    }

    // Dramatic West Bank Cliff for stepped waterfall & diamond ore cave (x=-138..-80, z=110..212)
    if (x >= -155 && x <= -55 && z >= 96 && z <= 225) {
      const cxMask = smoothstep(-152, -124, x) * (1 - smoothstep(-90, -76, x));
      const czMask = smoothstep(98, 126, z) * (1 - smoothstep(196, 222, z));
      const cliffMask = cxMask * czMask;
      const cliffH = 58.0 + (nRidge - 0.4) * 10.0 + (nMacro - 0.5) * 6.0;
      h = Math.max(h, lerp(16, cliffH, cliffMask));

      // Keep mountain pond basin clear in front of waterfall (x=-80..-46, z=134..176)
      const px = (x - (-64)) / 17.5;
      const pz = (z - 155) / 21.0;
      const pd = px * px + pz * pz;
      if (pd < 1.25) {
        const pondMask = smoothstep(1.25, 0.45, pd);
        h = lerp(h, 11.4 + nDetail * 1.2, pondMask);
      }
      // Shallow stream valley connecting pond east to Hudson River
      if (x >= -50 && x <= -12 && Math.abs(z - (155 + Math.sin(x * 0.14) * 4)) < 5.5) {
        const sDist = Math.abs(z - (155 + Math.sin(x * 0.14) * 4));
        const sMask = smoothstep(5.5, 1.5, sDist);
        h = lerp(h, 10.6, sMask);
      }
    }
  }

  // --- 2. EAST OF BROOKLYN (x >= 448): Forest hills, sunrise saddle & eastern ridges ---
  if (x >= WORLD_X) {
    const dx = x - WORLD_X;
    // South taper to ocean past z=560
    const southFade = z > 548 ? 1 - smoothstep(548, 632, z) : 1.0;
    const edgeEase = smoothstep(0, 18, dx);
    const ridgeRise = smoothstep(22, 152, dx);
    let eastH = 14.0 + edgeEase * (3.5 + nDetail * 2.5) + ridgeRise * (30.0 + nMacro * 24.0 + nRidge * 18.0);
    // Keep very close Brooklyn transition cleanly at y=14..16
    if (dx < 8) {
      eastH = lerp(14.0, eastH, dx / 8);
    }
    if (southFade < 1.0) {
      eastH = lerp(4.5 + nMacro * 4.0, eastH, southFade);
    }

    // Gentle Giant Mushroom Grove clearing (x=490..550, z=184..284)
    const mx = (x - 519) / 36.0;
    const mz = (z - 234) / 52.0;
    const md = mx * mx + mz * mz;
    if (md < 1.2) {
      eastH = lerp(eastH, 23.0 + nDetail * 5.0, smoothstep(1.2, 0.35, md) * 0.72);
    }

    // Level overlook plateau for East Hilltop Wooden Watchtower (x=478..496, z=338..356)
    const wx = (x - 487) / 14.0;
    const wz = (z - 347) / 14.0;
    const wd = wx * wx + wz * wz;
    if (wd < 1.4) {
      eastH = lerp(eastH, 32.0, smoothstep(1.4, 0.35, wd));
    }

    // CRITICAL: Keep z=432..508 low golden valley saddle so sunrise shines straight
    // through Brooklyn Bridge Gothic arches at timeOfDay = 6.10!
    if (z >= 412 && z <= 528) {
      const sBand = 1 - smoothstep(28, 56, Math.abs(z - 468));
      const saddleMax = 17.0 + smoothstep(45, 160, dx) * 11.5;
      if (eastH > saddleMax) {
        eastH = lerp(eastH, saddleMax, sBand * 0.98);
      }
    }

    h = Math.max(h, eastH);
  }

  // --- 3. NORTH OF MANHATTAN (z < 0): Extreme Hills Snow-Capped Mountains & Fjords ---
  if (z < 0) {
    const northDist = -z;
    // Keep Hudson (x=0..63) and East River (x=320..383) open fjord water into the foothills!
    const inHudsonFjord = x >= -8 && x <= 68 && z >= -52;
    const inEastFjord = x >= 316 && x <= 390 && z >= -48;
    const northRamp = smoothstep(4, 108, northDist);

    // Base alpine terrain climbing behind Manhattan (x=64..319) & Brooklyn (x=384..447)
    let mountainH = 14.0 + northRamp * (36.0 + nMacro * 24.0 + nRidge * 28.0);
    if (x >= 60 && x <= 324 && z >= -26) {
      // Gentle taiga shoreline apron north of Manhattan
      const manRamp = smoothstep(0, 26, northDist);
      mountainH = lerp(14.2 + nDetail * 1.5, mountainH, manRamp * 0.65);
    }

    // Stamp 5 dramatic jagged Minecraft Extreme Hills peaks
    for (let i = 0; i < NORTH_PEAKS.length; i++) {
      const p = NORTH_PEAKS[i];
      const dx = (x - p.x) / p.rx;
      const dz = (z - p.z) / p.rz;
      const d = Math.sqrt(dx * dx + dz * dz);
      if (d < 1.35) {
        const shape = Math.pow(1 - clamp(d / 1.35, 0, 1), 1.42);
        const jagged = shape * (p.h - 14.0) * (0.76 + 0.36 * nRidge);
        mountainH = Math.max(mountainH, 14.0 + jagged);
      }
    }

    // Carve scenic Hudson & East River mountain fjords
    if (inHudsonFjord) {
      const fx = Math.abs(x - 30) / 36;
      const fz = smoothstep(-52, -24, z);
      const fjordCut = (1 - smoothstep(0.55, 1.0, fx)) * fz;
      mountainH = lerp(mountainH, 5.2 + nDetail * 2.5, fjordCut);
    }
    if (inEastFjord) {
      const fx = Math.abs(x - 352) / 35;
      const fz = smoothstep(-48, -22, z);
      const fjordCut = (1 - smoothstep(0.55, 1.0, fx)) * fz;
      mountainH = lerp(mountainH, 5.8 + nDetail * 2.5, fjordCut);
    }

    if (x >= 0 && x < WORLD_X) {
      h = Math.max(h, mountainH);
    } else {
      // Blend smoothly with West Bank / East Hills corners
      h = Math.max(h, mountainH);
    }
  }

  // --- 4. SOUTH NY HARBOR (z >= 576): Open Ocean & 8 Minecraft Islands ---
  if (z >= WORLD_Z - 6) {
    // Softly blend edge behind Manhattan/Brooklyn seawalls into water
    for (let i = 0; i < OCEAN_ISLANDS.length; i++) {
      const isl = OCEAN_ISLANDS[i];
      const dx = x - isl.x;
      const dz = z - isl.z;
      const distSq = dx * dx + dz * dz;
      const outerR = isl.r + 12;
      if (distSq < outerR * outerR) {
        const dist = Math.sqrt(distSq);
        const ang = Math.atan2(dz, dx);
        const wobble = Math.sin(ang * 3 + i * 1.7) * 1.8 + Math.cos(ang * 5 - i) * 1.1;
        const effR = isl.r + wobble;
        if (dist < effR + 10) {
          const rise = 1 - smoothstep(effR * 0.25, effR + 9, dist);
          let islH = 4.5 + rise * (isl.h - 4.5);
          if (isl.biome === 'seastack' && dist < effR * 0.65) {
            islH = lerp(12.5, isl.h + (nRidge - 0.5) * 6.0, smoothstep(effR * 0.68, effR * 0.2, dist));
          } else if (isl.biome === 'lighthouse' && dist < effR * 0.55) {
            islH = lerp(islH, 16.0, smoothstep(effR * 0.58, effR * 0.35, dist));
          } else {
            islH += (nDetail - 0.5) * 1.8 * rise;
          }
          h = Math.max(h, islH);
        }
      }
    }
  }

  return clamp(Math.round(h), 2, 108);
}

function buildMinecraftTree(w, x, baseY, z, type, rng) {
  if (isInsideNYC(x, z)) return;
  if (baseY <= WATER_LEVEL || baseY >= 96) return;

  if (type === 'pine') {
    const trunkH = 6 + ((rng() * 4) | 0);
    for (let y = baseY; y < baseY + trunkH; y++) {
      w.setOuter(x, y, z, BLOCK.OAK_LOG);
    }
    const topY = baseY + trunkH;
    w.setIfAir(x, topY, z, BLOCK.PINE_LEAVES);
    w.setIfAir(x, topY + 1, z, BLOCK.PINE_LEAVES);
    // Crisp tiered Minecraft spruce cone rings
    for (let layer = 0; layer < 5; layer++) {
      const ly = topY - 1 - layer;
      if (ly <= baseY + 1) break;
      const rad = layer % 2 === 0 ? (layer < 2 ? 1 : 2) : (layer < 3 ? 2 : 3);
      for (let dz = -rad; dz <= rad; dz++) {
        for (let dx = -rad; dx <= rad; dx++) {
          if (Math.abs(dx) === rad && Math.abs(dz) === rad && rad >= 2) continue;
          if (dx === 0 && dz === 0 && ly < topY) continue;
          w.setIfAir(x + dx, ly, z + dz, BLOCK.PINE_LEAVES);
        }
      }
    }
    // Snow dusting on high-altitude alpine spruce trees
    if (baseY >= 56) {
      w.setIfAir(x, topY + 2, z, BLOCK.SNOW_BLOCK);
      for (let dz = -1; dz <= 1; dz++) {
        for (let dx = -1; dx <= 1; dx++) {
          if (Math.abs(dx) + Math.abs(dz) <= 1) {
            w.setIfAir(x + dx, topY, z + dz, BLOCK.SNOW_BLOCK);
          }
        }
      }
    }
    return;
  }

  const logId = type === 'birch' || type === 'cherry' ? BLOCK.BIRCH_LOG : BLOCK.OAK_LOG;
  let leafId = BLOCK.OAK_LEAVES;
  if (type === 'cherry') leafId = BLOCK.CHERRY_LEAVES;
  else if (type === 'gold') leafId = BLOCK.AUTUMN_LEAVES_GOLD;
  else if (type === 'red') leafId = BLOCK.AUTUMN_LEAVES_RED;
  else if (type === 'birch') leafId = rng() > 0.35 ? BLOCK.OAK_LEAVES : BLOCK.AUTUMN_LEAVES_GOLD;

  const trunkH = 4 + ((rng() * 3) | 0);
  for (let y = baseY; y < baseY + trunkH; y++) {
    w.setOuter(x, y, z, logId);
  }
  const cy = baseY + trunkH - 1;
  // Iconic Minecraft oak/birch 5x5 lower layers + 3x3 crown!
  for (let dy = 0; dy <= 3; dy++) {
    const rad = dy <= 1 ? 2 : 1;
    for (let dz = -rad; dz <= rad; dz++) {
      for (let dx = -rad; dx <= rad; dx++) {
        const isCorner = Math.abs(dx) === rad && Math.abs(dz) === rad;
        if (isCorner && (dy === 3 || (dy === 1 && rng() < 0.45) || (dy === 0 && rng() < 0.25) || (dy === 2 && rng() < 0.35))) {
          continue;
        }
        w.setIfAir(x + dx, cy + dy, z + dz, leafId);
      }
    }
  }
}

function buildGiantMushroom(w, x, baseY, z, height, capRadius) {
  // White birch-like stalk rising from forest floor
  for (let y = baseY; y < baseY + height; y++) {
    w.setOuter(x, y, z, BLOCK.BIRCH_LOG);
  }
  const topY = baseY + height;
  // Iconic domed Minecraft giant red mushroom cap with spotted MUSHROOM_RED texture!
  if (capRadius === 2) {
    // Inner gill underside
    for (let dz = -1; dz <= 1; dz++) {
      for (let dx = -1; dx <= 1; dx++) {
        w.setOuter(x + dx, topY - 1, z + dz, BLOCK.BIRCH_LOG);
      }
    }
    // Lower skirt
    for (let dz = -2; dz <= 2; dz++) {
      for (let dx = -2; dx <= 2; dx++) {
        if (Math.abs(dx) === 2 && Math.abs(dz) === 2) continue;
        if (Math.abs(dx) === 2 || Math.abs(dz) === 2) {
          w.setOuter(x + dx, topY - 2, z + dz, BLOCK.MUSHROOM_RED);
          w.setOuter(x + dx, topY - 1, z + dz, BLOCK.MUSHROOM_RED);
        }
      }
    }
    // Dome top
    w.fillBox(x - 1, topY, z - 1, x + 1, topY, z + 1, BLOCK.MUSHROOM_RED);
    w.fillBox(x - 2, topY - 1, z - 2, x + 2, topY - 1, z + 2, BLOCK.MUSHROOM_RED);
    w.setOuter(x - 2, topY - 1, z - 2, BLOCK.AIR);
    w.setOuter(x + 2, topY - 1, z - 2, BLOCK.AIR);
    w.setOuter(x - 2, topY - 1, z + 2, BLOCK.AIR);
    w.setOuter(x + 2, topY - 1, z + 2, BLOCK.AIR);
  } else {
    // Large 7x7 giant mushroom dome
    w.fillBox(x - 2, topY - 2, z - 2, x + 2, topY - 1, z + 2, BLOCK.BIRCH_LOG);
    for (let dz = -3; dz <= 3; dz++) {
      for (let dx = -3; dx <= 3; dx++) {
        const ax = Math.abs(dx);
        const az = Math.abs(dz);
        if (ax === 3 && az === 3) continue;
        if (ax === 3 || az === 3) {
          w.setOuter(x + dx, topY - 2, z + dz, BLOCK.MUSHROOM_RED);
          w.setOuter(x + dx, topY - 1, z + dz, BLOCK.MUSHROOM_RED);
        }
      }
    }
    w.fillBox(x - 2, topY, z - 2, x + 2, topY, z + 2, BLOCK.MUSHROOM_RED);
    w.setOuter(x - 2, topY, z - 2, BLOCK.AIR);
    w.setOuter(x + 2, topY, z - 2, BLOCK.AIR);
    w.setOuter(x - 2, topY, z + 2, BLOCK.AIR);
    w.setOuter(x + 2, topY, z + 2, BLOCK.AIR);
    w.fillBox(x - 1, topY + 1, z - 1, x + 1, topY + 1, z + 1, BLOCK.MUSHROOM_RED);
  }
}

function buildCottage(w, store, x0, z0, sx, sz, baseY, doorSide, style = 'oak') {
  const x1 = x0 + sx - 1;
  const z1 = z0 + sz - 1;
  const wallH = style === 'tower' ? 11 : 4;
  const roofBlock = style === 'blacksmith' ? BLOCK.COBBLESTONE : BLOCK.WOOD_PLANKS;
  const wallBlock = style === 'church' || style === 'blacksmith' ? BLOCK.COBBLESTONE : BLOCK.WOOD_PLANKS;
  const pillarBlock = style === 'birch' ? BLOCK.BIRCH_LOG : BLOCK.OAK_LOG;

  // Solid foundation anchored down into terrain so zero cottages float
  w.fillBox(x0, baseY - 4, z0, x1, baseY, z1, BLOCK.COBBLESTONE);
  // Clear interior & immediate air above
  w.fillBox(x0 + 1, baseY + 1, z0 + 1, x1 - 1, baseY + wallH + 4, z1 - 1, BLOCK.AIR);

  // Interior floor
  w.fillBox(x0 + 1, baseY, z0 + 1, x1 - 1, baseY, z1 - 1, style === 'blacksmith' ? BLOCK.COBBLESTONE : BLOCK.WOOD_PLANKS);

  // Walls
  for (let y = baseY + 1; y <= baseY + wallH; y++) {
    w.fillBox(x0, y, z0, x1, y, z0, wallBlock);
    w.fillBox(x0, y, z1, x1, y, z1, wallBlock);
    w.fillBox(x0, y, z0, x0, y, z1, wallBlock);
    w.fillBox(x1, y, z0, x1, y, z1, wallBlock);

    // Classic Minecraft log corner pillars
    w.setOuter(x0, y, z0, pillarBlock);
    w.setOuter(x1, y, z0, pillarBlock);
    w.setOuter(x0, y, z1, pillarBlock);
    w.setOuter(x1, y, z1, pillarBlock);
  }

  // Ground-course cobblestone skirt on oak cottages
  if (style !== 'church' && style !== 'blacksmith') {
    for (let x = x0; x <= x1; x++) {
      if (x !== x0 && x !== x1) {
        w.setOuter(x, baseY + 1, z0, BLOCK.COBBLESTONE);
        w.setOuter(x, baseY + 1, z1, BLOCK.COBBLESTONE);
      }
    }
    for (let z = z0; z <= z1; z++) {
      if (z !== z0 && z !== z1) {
        w.setOuter(x0, baseY + 1, z, BLOCK.COBBLESTONE);
        w.setOuter(x1, baseY + 1, z, BLOCK.COBBLESTONE);
      }
    }
  }

  // Recessed clear glass windows
  const midX = (x0 + x1) >> 1;
  const midZ = (z0 + z1) >> 1;
  if (sx >= 6) {
    for (let x = x0 + 2; x <= x1 - 2; x += 2) {
      w.setOuter(x, baseY + 2, z0, BLOCK.GLASS_CLEAR);
      w.setOuter(x, baseY + 2, z1, BLOCK.GLASS_CLEAR);
    }
  } else {
    w.setOuter(midX, baseY + 2, z0, BLOCK.GLASS_CLEAR);
    w.setOuter(midX, baseY + 2, z1, BLOCK.GLASS_CLEAR);
  }
  if (sz >= 6) {
    for (let z = z0 + 2; z <= z1 - 2; z += 2) {
      w.setOuter(x0, baseY + 2, z, BLOCK.GLASS_CLEAR);
      w.setOuter(x1, baseY + 2, z, BLOCK.GLASS_CLEAR);
    }
  } else {
    w.setOuter(x0, baseY + 2, midZ, BLOCK.GLASS_CLEAR);
    w.setOuter(x1, baseY + 2, midZ, BLOCK.GLASS_CLEAR);
  }

  // Doorway + flanking TORCH_POST lanterns
  let dx = midX;
  let dz = z1;
  let ox = 0;
  let oz = 1;
  if (doorSide === 'north') { dx = midX; dz = z0; ox = 0; oz = -1; }
  else if (doorSide === 'east') { dx = x1; dz = midZ; ox = 1; oz = 0; }
  else if (doorSide === 'west') { dx = x0; dz = midZ; ox = -1; oz = 0; }
  w.setOuter(dx, baseY + 1, dz, BLOCK.AIR);
  w.setOuter(dx, baseY + 2, dz, BLOCK.AIR);
  w.setOuter(dx + ox, baseY, dz + oz, BLOCK.COBBLESTONE);
  // Torch posts flanking doorway
  const px = oz !== 0 ? 1 : 0;
  const pz = ox !== 0 ? 1 : 0;
  w.setOuter(dx + ox + px, baseY + 2, dz + oz + pz, BLOCK.TORCH_POST);
  w.setOuter(dx + ox - px, baseY + 2, dz + oz - pz, BLOCK.TORCH_POST);

  // Warm interior props & lighting
  w.setOuter(midX, baseY + wallH - 1, midZ, BLOCK.LAMP_GLOW);
  w.setOuter(x0 + 1, baseY + 1, z0 + 1, BLOCK.CRAFTING_TABLE);
  w.setOuter(x1 - 1, baseY + 1, z0 + 1, BLOCK.FURNACE);

  // Pitched stepped gable roof OR classic Minecraft village church tower crown
  if (style === 'church') {
    // Battlemented bell tower top
    w.fillBox(x0, baseY + wallH + 1, z0, x1, baseY + wallH + 1, z1, BLOCK.COBBLESTONE);
    w.fillBox(x0 + 1, baseY + wallH + 1, z0 + 1, x1 - 1, baseY + wallH + 1, z1 - 1, BLOCK.WOOD_PLANKS);
    for (let x = x0; x <= x1; x += 2) {
      w.setOuter(x, baseY + wallH + 2, z0, BLOCK.COBBLESTONE);
      w.setOuter(x, baseY + wallH + 2, z1, BLOCK.COBBLESTONE);
    }
    w.setOuter(x0, baseY + wallH + 2, z0 + 2, BLOCK.TORCH_POST);
    w.setOuter(x1, baseY + wallH + 2, z1 - 2, BLOCK.TORCH_POST);
    // Warm glowing upper sanctuary windows
    w.setOuter(midX, baseY + wallH - 2, z0, BLOCK.WINDOW_LIT_WARM);
    w.setOuter(midX, baseY + wallH - 2, z1, BLOCK.WINDOW_LIT_WARM);
    w.setOuter(x0, baseY + wallH - 2, midZ, BLOCK.WINDOW_LIT_WARM);
    w.setOuter(x1, baseY + wallH - 2, midZ, BLOCK.WINDOW_LIT_WARM);
  } else {
    // Stepped gable pitched roof with 1-block overhang
    const ridgeAlongX = sx >= sz;
    const span = ridgeAlongX ? sz : sx;
    const steps = Math.ceil((span + 2) * 0.5);
    for (let s = 0; s < steps; s++) {
      const ry = baseY + wallH + s;
      if (ridgeAlongX) {
        const rz0 = z0 - 1 + s;
        const rz1 = z1 + 1 - s;
        if (rz0 > rz1) break;
        w.fillBox(x0 - 1, ry, rz0, x1 + 1, ry, rz0, s === 0 ? BLOCK.COBBLESTONE : roofBlock);
        w.fillBox(x0 - 1, ry, rz1, x1 + 1, ry, rz1, s === 0 ? BLOCK.COBBLESTONE : roofBlock);
        if (rz0 + 1 <= rz1 - 1 && s > 0) {
          w.fillBox(x0, ry, rz0 + 1, x0, ry, rz1 - 1, wallBlock);
          w.fillBox(x1, ry, rz0 + 1, x1, ry, rz1 - 1, wallBlock);
        }
      } else {
        const rx0 = x0 - 1 + s;
        const rx1 = x1 + 1 - s;
        if (rx0 > rx1) break;
        w.fillBox(rx0, ry, z0 - 1, rx0, ry, z1 + 1, s === 0 ? BLOCK.COBBLESTONE : roofBlock);
        w.fillBox(rx1, ry, z0 - 1, rx1, ry, z1 + 1, s === 0 ? BLOCK.COBBLESTONE : roofBlock);
        if (rx0 + 1 <= rx1 - 1 && s > 0) {
          w.fillBox(rx0 + 1, ry, z0, rx1 - 1, ry, z0, wallBlock);
          w.fillBox(rx0 + 1, ry, z1, rx1 - 1, ry, z1, wallBlock);
        }
      }
    }
    if (style === 'blacksmith') {
      // Iconic outdoor lava-less forge porch + glowing furnace + chimney
      w.fillBox(x1 + 1, baseY, z0, x1 + 3, baseY, z1, BLOCK.COBBLESTONE);
      w.setOuter(x1 + 3, baseY + 1, z0, BLOCK.OAK_LOG);
      w.setOuter(x1 + 3, baseY + 2, z0, BLOCK.OAK_LOG);
      w.setOuter(x1 + 3, baseY + 1, z1, BLOCK.OAK_LOG);
      w.setOuter(x1 + 3, baseY + 2, z1, BLOCK.OAK_LOG);
      w.fillBox(x1 + 1, baseY + 3, z0, x1 + 3, baseY + 3, z1, BLOCK.COBBLESTONE);
      w.setOuter(x1 + 1, baseY + 1, midZ, BLOCK.FURNACE);
      w.setOuter(x1 + 1, baseY + 2, midZ, BLOCK.TORCH_FLAME);
      w.fillBox(x0 + 1, baseY + 1, z0 + 1, x0 + 2, baseY + wallH + 4, z0 + 2, BLOCK.COBBLESTONE);
      w.setOuter(x0 + 1, baseY + wallH + 5, z0 + 1, BLOCK.COBBLESTONE);
    }
  }

  store.addLight({
    x: dx + ox * 1.4 + 0.5,
    y: baseY + 2.5,
    z: dz + oz * 1.4 + 0.5,
    r: 1.0,
    g: 0.72,
    b: 0.34,
    intensity: 1.25,
    radius: 16,
    flicker: 0.14,
  });
}

function buildWheatFarm(w, x0, z0, sx, sz, baseY) {
  const x1 = x0 + sx - 1;
  const z1 = z0 + sz - 1;
  // Solid dirt pad underneath
  w.fillBox(x0, baseY - 3, z0, x1, baseY - 1, z1, BLOCK.DIRT);
  w.fillBox(x0, baseY + 1, z0, x1, baseY + 4, z1, BLOCK.AIR);

  const waterX = (x0 + x1) >> 1;
  for (let z = z0; z <= z1; z++) {
    for (let x = x0; x <= x1; x++) {
      const isBorder = x === x0 || x === x1 || z === z0 || z === z1;
      if (isBorder) {
        w.setOuter(x, baseY, z, BLOCK.OAK_LOG);
        w.setOuter(x, baseY + 1, z, BLOCK.AIR);
      } else if (x === waterX) {
        w.setOuter(x, baseY, z, BLOCK.WATER);
      } else {
        w.setOuter(x, baseY, z, BLOCK.FARMLAND);
        w.setOuter(x, baseY + 1, z, BLOCK.WHEAT_CROP);
      }
    }
  }
  // Corner wooden posts topped with glowing Minecraft torches
  for (const [cx, cz] of [[x0, z0], [x1, z0], [x0, z1], [x1, z1]]) {
    w.setOuter(cx, baseY + 1, cz, BLOCK.OAK_LOG);
    w.setOuter(cx, baseY + 2, cz, BLOCK.TORCH_POST);
  }
}

function buildAnimalPen(w, x0, z0, sx, sz, baseY) {
  const x1 = x0 + sx - 1;
  const z1 = z0 + sz - 1;
  w.fillBox(x0, baseY - 2, z0, x1, baseY - 1, z1, BLOCK.DIRT);
  w.fillBox(x0, baseY, z0, x1, baseY, z1, BLOCK.GRASS);
  w.fillBox(x0, baseY + 1, z0, x1, baseY + 3, z1, BLOCK.AIR);
  const gateX = (x0 + x1) >> 1;
  for (let x = x0; x <= x1; x++) {
    w.setOuter(x, baseY + 1, z0, BLOCK.WOOD_PLANKS);
    if (x !== gateX) w.setOuter(x, baseY + 1, z1, BLOCK.WOOD_PLANKS);
  }
  for (let z = z0; z <= z1; z++) {
    w.setOuter(x0, baseY + 1, z, BLOCK.WOOD_PLANKS);
    w.setOuter(x1, baseY + 1, z, BLOCK.WOOD_PLANKS);
  }
  w.setOuter(x0, baseY + 2, z0, BLOCK.TORCH_POST);
  w.setOuter(x1, baseY + 2, z0, BLOCK.TORCH_POST);
  w.setOuter(x0 + 2, baseY, z0 + 2, BLOCK.WATER);
  w.setOuter(x1 - 2, baseY + 1, z0 + 2, BLOCK.HAY_BALE);
  w.setOuter(x1 - 2, baseY + 1, z0 + 3, BLOCK.HAY_BALE);
}

function buildSurvivalCabinAndDeck(w, store) {
  // Terraced grass knoll is at y=25 around x=-54..-36, z=316..334
  const floorY = 26;
  const x0 = -54;
  const x1 = -41;
  const z0 = 316;
  const z1 = 327;

  // Cobblestone foundation anchored securely down into hilltop
  w.fillBox(x0, 21, z0, x1, 25, z1, BLOCK.COBBLESTONE);
  w.fillBox(x0 + 1, floorY, z0 + 1, x1 - 1, floorY, z1 - 1, BLOCK.WOOD_PLANKS);
  // Clear cabin interior + lookout deck view volume so zero leaves/rocks obstruct Manhattan
  w.fillBox(x0 - 2, floorY + 1, z0 - 2, -32, 40, 338, BLOCK.AIR);

  // Cabin walls (floorY+1..floorY+4 = 27..30)
  for (let y = floorY + 1; y <= floorY + 4; y++) {
    w.fillBox(x0, y, z0, x1, y, z0, BLOCK.WOOD_PLANKS);
    w.fillBox(x0, y, z1, x1, y, z1, BLOCK.WOOD_PLANKS);
    w.fillBox(x0, y, z0, x0, y, z1, BLOCK.WOOD_PLANKS);
    w.fillBox(x1, y, z0, x1, y, z1, BLOCK.WOOD_PLANKS);
    // Chunky oak log corner pillars
    w.setOuter(x0, y, z0, BLOCK.OAK_LOG);
    w.setOuter(x1, y, z0, BLOCK.OAK_LOG);
    w.setOuter(x0, y, z1, BLOCK.OAK_LOG);
    w.setOuter(x1, y, z1, BLOCK.OAK_LOG);
  }
  // Panoramic east glass bay window looking straight across Hudson at Manhattan!
  w.fillBox(x1, floorY + 2, z0 + 2, x1, floorY + 3, z1 - 2, BLOCK.GLASS_CLEAR);
  // Side & south windows + door leading onto open deck (z1=327)
  w.fillBox(x0 + 3, floorY + 2, z0, x0 + 6, floorY + 2, z0, BLOCK.GLASS_CLEAR);
  w.fillBox(x0 + 2, floorY + 2, z1, x0 + 4, floorY + 2, z1, BLOCK.GLASS_CLEAR);
  w.fillBox(x0 + 8, floorY + 2, z1, x0 + 10, floorY + 2, z1, BLOCK.GLASS_CLEAR);
  w.setOuter(x0 + 6, floorY + 1, z1, BLOCK.AIR);
  w.setOuter(x0 + 6, floorY + 2, z1, BLOCK.AIR);

  // Iconic visible crafting table, glowing furnace & warm interior ceiling glow
  w.setOuter(x0 + 2, floorY + 1, z0 + 1, BLOCK.CRAFTING_TABLE);
  w.setOuter(x0 + 3, floorY + 1, z0 + 1, BLOCK.FURNACE);
  w.setOuter(x0 + 6, floorY + 4, z0 + 5, BLOCK.LAMP_GLOW);

  // Pitched oak & cobblestone overhang roof (peaks cleanly at y=34!)
  for (let s = 0; s < 5; s++) {
    const ry = floorY + 4 + s;
    const rz0 = z0 - 1 + s;
    const rz1 = z1 + 1 - s;
    if (rz0 > rz1) break;
    w.fillBox(x0 - 1, ry, rz0, x1 + 1, ry, rz0, s === 0 ? BLOCK.COBBLESTONE : BLOCK.WOOD_PLANKS);
    w.fillBox(x0 - 1, ry, rz1, x1 + 1, ry, rz1, s === 0 ? BLOCK.COBBLESTONE : BLOCK.WOOD_PLANKS);
    if (rz0 + 1 <= rz1 - 1 && s > 0) {
      w.fillBox(x0, ry, rz0 + 1, x0, ry, rz1 - 1, BLOCK.WOOD_PLANKS);
      w.fillBox(x1, ry, rz0 + 1, x1, ry, rz1 - 1, BLOCK.WOOD_PLANKS);
    }
  }
  // Chimney peeking up near NW corner
  w.fillBox(x0 + 1, floorY + 1, z0 + 1, x0 + 1, 34, z0 + 1, BLOCK.COBBLESTONE);

  // Open Panoramic Wooden Lookout Deck (x=-54..-36, z=328..334 AND east balcony x=-40..-36, z=316..327)
  w.fillBox(-54, floorY, 328, -36, floorY, 334, BLOCK.WOOD_PLANKS);
  w.fillBox(-40, floorY, 316, -36, floorY, 327, BLOCK.WOOD_PLANKS);
  // Sturdy oak stilt posts down into the hillside
  for (const [px, pz] of [
    [-54, 334], [-48, 334], [-42, 334], [-36, 334],
    [-36, 328], [-36, 322], [-36, 316],
  ]) {
    for (let y = 16; y < floorY; y++) {
      w.setOuter(px, y, pz, BLOCK.OAK_LOG);
    }
  }
  // Low wooden porch fence rail (leaves panoramic sightline 100% open!)
  for (let x = -54; x <= -36; x++) {
    if (x % 2 === 0 || x === -36 || x === -54) w.setOuter(x, floorY + 1, 334, BLOCK.WOOD_PLANKS);
  }
  for (let z = 316; z <= 334; z++) {
    if (z % 2 === 0 || z === 316 || z === 334) w.setOuter(-36, floorY + 1, z, BLOCK.WOOD_PLANKS);
  }
  // Signature outdoor crafting table, glowing furnace & cozy campfire torch cluster right on the deck!
  w.setOuter(-40, floorY + 1, 331, BLOCK.CRAFTING_TABLE);
  w.setOuter(-39, floorY + 1, 331, BLOCK.FURNACE);
  w.setOuter(-38, floorY + 1, 332, BLOCK.HAY_BALE);
  w.setOuter(-44, floorY + 1, 332, BLOCK.COBBLESTONE);
  w.setOuter(-44, floorY + 2, 332, BLOCK.TORCH_FLAME);

  // Corner torch posts glowing across the Manhattan panorama
  for (const [tx, tz] of [[-54, 334], [-36, 334], [-36, 325], [-36, 316], [-48, 328]]) {
    w.setOuter(tx, floorY + 1, tz, BLOCK.OAK_LOG);
    w.setOuter(tx, floorY + 2, tz, BLOCK.TORCH_POST);
  }

  // Cobblestone & plank steps descending north toward the village square
  for (let i = 0; i < 7; i++) {
    const sy = 25 - i;
    const sz = 315 - i;
    w.fillBox(-47, sy - 2, sz, -44, sy, sz, BLOCK.COBBLESTONE);
    w.fillBox(-47, sy + 1, sz, -44, sy + 4, sz, BLOCK.AIR);
  }

  store.addLight({ x: -36.5, y: floorY + 2.8, z: 331.5, r: 1.0, g: 0.72, b: 0.30, intensity: 2.0, radius: 22, flicker: 0.16 });
  store.addLight({ x: -43.5, y: floorY + 2.8, z: 332.5, r: 1.0, g: 0.56, b: 0.22, intensity: 1.8, radius: 18, flicker: 0.22 });
  store.addLight({ x: -47.5, y: floorY + 2.6, z: 320.5, r: 1.0, g: 0.76, b: 0.38, intensity: 1.5, radius: 16, flicker: 0.10 });
}

function buildWestVillage(w, store, surfaceY, rng) {
  const sampleY = (x, z) => {
    const gx = clamp(x - WORLD_MIN_X, 0, GRID_X - 1);
    const gz = clamp(z - WORLD_MIN_Z, 0, GRID_Z - 1);
    return surfaceY[gz * GRID_X + gx] || 19;
  };

  // --- Gravel & Dirt Village Paths ---
  const paintPath = (x0, z0, x1, z1, halfW = 1) => {
    const steps = Math.max(Math.abs(x1 - x0), Math.abs(z1 - z0));
    for (let i = 0; i <= steps; i++) {
      const t = steps > 0 ? i / steps : 0;
      const px = Math.round(lerp(x0, x1, t));
      const pz = Math.round(lerp(z0, z1, t));
      for (let dz = -halfW; dz <= halfW; dz++) {
        for (let dx = -halfW; dx <= halfW; dx++) {
          const tx = px + dx;
          const tz = pz + dz;
          const sy = sampleY(tx, tz);
          if (sy <= WATER_LEVEL + 1) continue;
          const mat = rng() < 0.72 ? BLOCK.GRAVEL : rng() < 0.85 ? BLOCK.DIRT : BLOCK.COBBLESTONE;
          w.setOuter(tx, sy, tz, mat);
          w.setOuter(tx, sy + 1, tz, BLOCK.AIR);
        }
      }
    }
  };

  // Main spine running straight east from village center to Hudson wooden dock
  paintPath(-108, 306, -22, 306, 1);
  // Cross road along north cottages & south cottages (curving nicely around Survival Knoll)
  paintPath(-62, 272, -62, 352, 1);
  paintPath(-98, 274, -28, 274, 1);
  paintPath(-96, 342, -40, 342, 1);
  paintPath(-84, 306, -84, 342, 1);

  // --- Classic Village Cobblestone Well at (-62, 296) ---
  const wy = Math.max(18, sampleY(-62, 296));
  w.fillBox(-65, wy - 5, 293, -59, wy, 299, BLOCK.COBBLESTONE);
  w.fillBox(-63, wy - 5, 295, -61, wy, 297, BLOCK.WATER);
  w.fillBox(-65, wy + 1, 293, -59, wy + 1, 299, BLOCK.COBBLESTONE);
  w.fillBox(-63, wy + 1, 295, -61, wy + 1, 297, BLOCK.AIR);
  w.fillBox(-64, wy + 1, 294, -60, wy + 1, 298, BLOCK.AIR);
  for (const [px, pz] of [[-64, 294], [-60, 294], [-64, 298], [-60, 298]]) {
    w.setOuter(px, wy + 1, pz, BLOCK.OAK_LOG);
    w.setOuter(px, wy + 2, pz, BLOCK.OAK_LOG);
    w.setOuter(px, wy + 3, pz, BLOCK.OAK_LOG);
  }
  w.fillBox(-65, wy + 4, 293, -59, wy + 4, 299, BLOCK.WOOD_PLANKS);
  w.fillBox(-64, wy + 5, 294, -60, wy + 5, 298, BLOCK.COBBLESTONE);
  w.setOuter(-64, wy + 3, 293, BLOCK.TORCH_POST);
  w.setOuter(-60, wy + 3, 299, BLOCK.TORCH_POST);
  store.addLight({ x: -62, y: wy + 3.4, z: 296, r: 1.0, g: 0.78, b: 0.42, intensity: 1.6, radius: 18, flicker: 0.10 });

  // --- 3 Classic Minecraft Wheat Farms (placed in central meadow, keeping 42nd St sightline open!) ---
  buildWheatFarm(w, -88, 282, 19, 10, sampleY(-78, 287));
  buildWheatFarm(w, -54, 282, 19, 10, sampleY(-44, 287));
  buildWheatFarm(w, -88, 295, 17, 8, sampleY(-79, 299));

  // Decorative stacked HAY_BALE pyramids near the farms & cottages
  const hayClusters = [
    [-58, 294, 3], [-92, 293, 2], [-70, 296, 2], [-96, 279, 2], [-34, 290, 2], [-64, 344, 2],
  ];
  for (const [hx, hz, hCount] of hayClusters) {
    const hy = sampleY(hx, hz);
    w.setOuter(hx, hy + 1, hz, BLOCK.HAY_BALE);
    w.setOuter(hx + 1, hy + 1, hz, BLOCK.HAY_BALE);
    w.setOuter(hx, hy + 1, hz + 1, BLOCK.HAY_BALE);
    w.setOuter(hx + 1, hy + 1, hz + 1, BLOCK.HAY_BALE);
    if (hCount >= 2) {
      w.setOuter(hx, hy + 2, hz, BLOCK.HAY_BALE);
      w.setOuter(hx + 1, hy + 2, hz, BLOCK.HAY_BALE);
    }
    if (hCount >= 3) {
      w.setOuter(hx, hy + 2, hz + 1, BLOCK.HAY_BALE);
      w.setOuter(hx, hy + 3, hz, BLOCK.HAY_BALE);
    }
  }

  // --- 2 Oak-Fence Animal Pens (for sheep/cows/pigs!) ---
  buildAnimalPen(w, -54, 294, 14, 9, sampleY(-47, 298));
  buildAnimalPen(w, -104, 292, 12, 10, sampleY(-98, 297));

  // --- 10 Classic Minecraft Plains Cottages ---
  // North row (strictly north of z=280 so Manhattanhenge stays crystal clear!)
  buildCottage(w, store, -96, 260, 10, 9, sampleY(-91, 264), 'south', 'blacksmith');
  buildCottage(w, store, -78, 261, 9, 8, sampleY(-74, 265), 'south', 'birch');
  buildCottage(w, store, -60, 259, 9, 9, sampleY(-56, 263), 'south', 'oak');
  buildCottage(w, store, -43, 258, 7, 7, sampleY(-40, 261), 'west', 'church');
  buildCottage(w, store, -33, 269, 8, 7, sampleY(-29, 272), 'west', 'oak');

  // South & flanking row (keeping camera [-102,30,344]->[-42,22,308] sightline completely open!)
  buildCottage(w, store, -108, 316, 8, 8, sampleY(-104, 320), 'east', 'oak');
  buildCottage(w, store, -91, 313, 8, 7, sampleY(-87, 316), 'south', 'birch');
  buildCottage(w, store, -86, 349, 9, 8, sampleY(-82, 353), 'north', 'oak');
  buildCottage(w, store, -68, 347, 9, 8, sampleY(-64, 351), 'north', 'birch');
  buildCottage(w, store, -46, 345, 9, 8, sampleY(-42, 349), 'north', 'oak');

  // Streetlamp torch posts lining the main village path to the dock
  for (const lx of [-56, -44, -32]) {
    const sy = sampleY(lx, 303);
    w.setOuter(lx, sy + 1, 303, BLOCK.OAK_LOG);
    w.setOuter(lx, sy + 2, 303, BLOCK.OAK_LOG);
    w.setOuter(lx, sy + 3, 303, BLOCK.TORCH_POST);
  }

  // --- Player Survival Hilltop Cabin & Lookout Deck ---
  buildSurvivalCabinAndDeck(w, store);

  // --- Rustic Wooden Minecraft Dock extending into the Hudson (x=-26..0, z=304..309) ---
  const dockY = GROUND_Y;
  for (let z = 304; z <= 309; z++) {
    for (let x = -26; x <= 0; x++) {
      w.fillBox(x, dockY, z, x, dockY, z, BLOCK.WOOD_PLANKS, true);
      w.fillBox(x, dockY + 1, z, x, dockY + 3, z, BLOCK.AIR, true);
      if ((z === 304 || z === 309) && (x % 5 === 0 || x === 0 || x === -26)) {
        for (let y = 3; y < dockY; y++) {
          w.setRaw(x, y, z, BLOCK.OAK_LOG);
        }
        w.setRaw(x, dockY + 1, z, BLOCK.OAK_LOG);
      }
    }
  }
  // Twin dock tip torch lanterns
  w.setRaw(0, dockY + 2, 304, BLOCK.TORCH_POST);
  w.setRaw(0, dockY + 2, 309, BLOCK.TORCH_POST);
  store.addLight({ x: -1, y: dockY + 2.8, z: 306.5, r: 1.0, g: 0.72, b: 0.32, intensity: 1.6, radius: 18, flicker: 0.14 });
}

function buildWaterfallCliffAndOreCave(w, store) {
  // Dramatic stepped waterfall tumbling down sheer mossy stone cliff into turquoise mountain pond!
  // Cliff ridge: x=-126..-84, z=120..196 (y ~ 56..62), Pond: x=-80..-48, z=134..176
  for (let z = 148; z <= 156; z++) {
    // Upper river channel cutting back onto cliff top
    w.fillBox(-106, 56, z, -86, 58, z, BLOCK.WATER);
    w.fillBox(-106, 59, z, -86, 65, z, BLOCK.AIR);
    // Dramatic 3-step cascading waterfall curtain plunging to y=14!
    for (let y = 13; y <= 58; y++) {
      const fx = y >= 43 ? -85 : y >= 28 ? -83 : -80;
      w.setOuter(fx, y, z, BLOCK.WATER);
      w.setOuter(fx - 1, y, z, BLOCK.WATER);
      // Clear air in front so waterfall curtain sparkles visibly in sunlight
      for (let ax = fx + 1; ax <= fx + 4; ax++) {
        if (y > WATER_LEVEL) w.setOuter(ax, y, z, BLOCK.AIR);
      }
    }
  }
  // Mossy rock ledges framing the waterfall plunge
  for (let y = 13; y <= 59; y++) {
    const fx = y >= 43 ? -85 : y >= 28 ? -83 : -80;
    w.setOuter(fx, y, 147, BLOCK.COBBLESTONE);
    w.setOuter(fx, y, 157, BLOCK.COBBLESTONE);
    w.setOuter(fx - 1, y, 147, BLOCK.BEDROCK_STONE);
    w.setOuter(fx - 1, y, 157, BLOCK.BEDROCK_STONE);
  }
  // Fill turquoise mountain pond & winding outflow stream to Hudson River
  for (let z = 134; z <= 176; z++) {
    for (let x = -81; x <= -48; x++) {
      const px = (x - (-64)) / 17.5;
      const pz = (z - 155) / 21.0;
      const d = px * px + pz * pz;
      if (d <= 0.98) {
        const bedY = d < 0.45 ? 10 : d < 0.78 ? 11 : 12;
        w.fillBox(x, bedY, z, x, bedY, z, d < 0.55 ? BLOCK.SAND : BLOCK.GRAVEL);
        w.fillBox(x, bedY + 1, z, x, WATER_LEVEL, z, BLOCK.WATER);
        w.fillBox(x, WATER_LEVEL + 1, z, x, 24, z, BLOCK.AIR);
      }
    }
  }
  for (let x = -50; x <= -12; x++) {
    const cz = Math.round(155 + Math.sin(x * 0.14) * 4);
    for (let dz = -2; dz <= 2; dz++) {
      w.setOuter(x, 10, cz + dz, BLOCK.SAND);
      w.fillBox(x, 11, cz + dz, x, WATER_LEVEL, cz + dz, BLOCK.WATER);
      w.fillBox(x, WATER_LEVEL + 1, cz + dz, x, 22, cz + dz, BLOCK.AIR);
    }
  }

  // --- Carved Dark Minecraft Cave Mouth & Exposed Diamond/Gold/Iron/Coal Ores! ---
  // Mouth opens East-Southeast right beside the waterfall at x=-82..-74, z=172..188, y=17..30
  for (let x = -114; x <= -72; x++) {
    const depth = (-72 - x) / 42;
    const zCenter = 180 + Math.sin(depth * Math.PI * 1.4) * 3.5;
    const radZ = 7.4 - depth * 2.2;
    const radY = 6.2 - depth * 1.8;
    const yCenter = 23.0 - depth * 3.0;
    for (let z = Math.floor(zCenter - radZ); z <= Math.ceil(zCenter + radZ); z++) {
      for (let y = Math.floor(yCenter - radY); y <= Math.ceil(yCenter + radY); y++) {
        const dz = (z - zCenter) / radZ;
        const dy = (y - yCenter) / radY;
        const r2 = dz * dz + dy * dy;
        if (r2 <= 0.92) {
          w.setOuter(x, y, z, BLOCK.AIR);
        } else if (r2 <= 1.28 && x <= -76) {
          // Ensure solid stone cave arch & walls
          const existing = w.getRaw(x, y, z);
          if (existing === BLOCK.AIR || existing === BLOCK.DIRT || existing === BLOCK.GRASS) {
            w.setOuter(x, y, z, fastHash3D(x, y, z, 31) > 0.35 ? BLOCK.BEDROCK_STONE : BLOCK.COBBLESTONE);
          }
        }
      }
    }
    // Flat walkable stone floor with subtle ore flecks
    const fy = Math.floor(yCenter - radY) + 1;
    for (let z = Math.floor(zCenter - radZ * 0.72); z <= Math.ceil(zCenter + radZ * 0.72); z++) {
      w.setOuter(x, fy - 1, z, BLOCK.BEDROCK_STONE);
    }
  }

  // Embed bold, unmistakable Minecraft ore veins right inside the visible cave arch & walls!
  const ores = [
    // Diamond clusters (glowing cyan!) right on the visible lip & inner walls
    { x: -80, y: 20, z: 174, id: BLOCK.STONE_ORE_DIAMOND },
    { x: -81, y: 21, z: 174, id: BLOCK.STONE_ORE_DIAMOND },
    { x: -84, y: 22, z: 173, id: BLOCK.STONE_ORE_DIAMOND },
    { x: -84, y: 23, z: 173, id: BLOCK.STONE_ORE_DIAMOND },
    { x: -88, y: 20, z: 186, id: BLOCK.STONE_ORE_DIAMOND },
    { x: -89, y: 20, z: 186, id: BLOCK.STONE_ORE_DIAMOND },
    { x: -94, y: 22, z: 177, id: BLOCK.STONE_ORE_DIAMOND },
    { x: -77, y: 21, z: 173, id: BLOCK.STONE_ORE_DIAMOND },
    { x: -82, y: 26, z: 173, id: BLOCK.STONE_ORE_DIAMOND },
    { x: -79, y: 23, z: 187, id: BLOCK.STONE_ORE_DIAMOND },
    // Cliff face ores visible right from Hudson & village!
    { x: -84, y: 31, z: 145, id: BLOCK.STONE_ORE_DIAMOND },
    { x: -85, y: 32, z: 145, id: BLOCK.STONE_ORE_IRON },
    { x: -85, y: 36, z: 159, id: BLOCK.STONE_ORE_GOLD },
    { x: -86, y: 44, z: 144, id: BLOCK.STONE_ORE_COAL },
    { x: -86, y: 48, z: 160, id: BLOCK.STONE_ORE_COAL },
    // Gold ore veins
    { x: -79, y: 24, z: 186, id: BLOCK.STONE_ORE_GOLD },
    { x: -80, y: 25, z: 186, id: BLOCK.STONE_ORE_GOLD },
    { x: -86, y: 26, z: 182, id: BLOCK.STONE_ORE_GOLD },
    { x: -92, y: 21, z: 185, id: BLOCK.STONE_ORE_GOLD },
    { x: -78, y: 27, z: 183, id: BLOCK.STONE_ORE_GOLD },
    // Iron ore veins
    { x: -78, y: 19, z: 186, id: BLOCK.STONE_ORE_IRON },
    { x: -79, y: 20, z: 187, id: BLOCK.STONE_ORE_IRON },
    { x: -83, y: 27, z: 178, id: BLOCK.STONE_ORE_IRON },
    { x: -85, y: 28, z: 180, id: BLOCK.STONE_ORE_IRON },
    { x: -81, y: 28, z: 182, id: BLOCK.STONE_ORE_IRON },
    // Coal ore clusters
    { x: -78, y: 23, z: 173, id: BLOCK.STONE_ORE_COAL },
    { x: -79, y: 24, z: 173, id: BLOCK.STONE_ORE_COAL },
    { x: -82, y: 28, z: 176, id: BLOCK.STONE_ORE_COAL },
    { x: -87, y: 24, z: 187, id: BLOCK.STONE_ORE_COAL },
    { x: -80, y: 27, z: 175, id: BLOCK.STONE_ORE_COAL },
  ];
  for (const o of ores) {
    w.setOuter(o.x, o.y, o.z, o.id);
    w.setOuter(o.x + 1, o.y, o.z, o.id);
  }

  // Flickering cave entrance & interior torches + cyan diamond glow!
  for (const [tx, ty, tz] of [
    [-77, 19, 175], [-77, 19, 185], [-86, 19, 177], [-86, 19, 184], [-96, 18, 181],
  ]) {
    w.setOuter(tx, ty - 1, tz, BLOCK.COBBLESTONE);
    w.setOuter(tx, ty, tz, BLOCK.TORCH_POST);
  }
  store.addLight({ x: -77, y: 20, z: 180, r: 1.0, g: 0.64, b: 0.24, intensity: 1.8, radius: 22, flicker: 0.20 });
  store.addLight({ x: -88, y: 20, z: 180, r: 0.22, g: 0.90, b: 1.0, intensity: 1.2, radius: 14, flicker: 0.08 });
}

function buildNorthArchAndWaterfalls(w, store, rng) {
  // Dramatic iconic Minecraft Natural Stone Arch / Floating Overhang north of Central Park!
  // Spans x=128..184, z=-88..-64 with open sky arch carved cleanly underneath (y=28..56)
  // so glowing sky & clouds silhouette vividly right through the arch from Central Park!
  for (let x = 132; x <= 180; x++) {
    const t = (x - 156) / 24;
    const archH = Math.max(0, 1 - t * t);
    const openTop = Math.round(32 + archH * 24);
    for (let z = -104; z <= -48; z++) {
      w.fillBox(x, 28, z, x, openTop, z, BLOCK.AIR);
    }
  }
  for (let x = 128; x <= 184; x++) {
    const t = (x - 156) / 28;
    const archCurve = 1 - t * t;
    const zCenter = -76 + Math.sin(t * 2.2) * 3.5;
    const halfThickZ = 6.5 + (1 - archCurve) * 4.5;
    const botY = Math.round(34 + archCurve * 24);
    const topY = Math.round(62 + archCurve * 14 + Math.cos(x * 0.21) * 2.0);
    for (let z = Math.floor(zCenter - halfThickZ); z <= Math.ceil(zCenter + halfThickZ); z++) {
      const dz = Math.abs(z - zCenter) / halfThickZ;
      if (dz > 1) continue;
      const localBot = Math.round(botY + dz * dz * 3.0);
      const localTop = Math.round(topY - dz * dz * 2.2);
      for (let y = localBot; y <= localTop; y++) {
        let mat = BLOCK.BEDROCK_STONE;
        if (y === localTop) mat = localTop >= 65 ? BLOCK.SNOW_BLOCK : BLOCK.GRASS;
        else if (y >= localTop - 2) mat = BLOCK.DIRT;
        else if (fastHash3D(x, y, z, 91) < 0.06) mat = BLOCK.COBBLESTONE;
        w.setOuter(x, y, z, mat);
      }
    }
    // Anchor end pillars down into mountainside
    if (Math.abs(t) > 0.78) {
      for (let z = Math.floor(zCenter - halfThickZ); z <= Math.ceil(zCenter + halfThickZ); z++) {
        for (let y = 18; y < botY; y++) {
          w.setOuter(x, y, z, BLOCK.BEDROCK_STONE);
        }
      }
    }
  }
  // Two iconic lone spruce trees perched right on top of the natural stone arch!
  buildMinecraftTree(w, 148, 76, -75, 'pine', rng);
  buildMinecraftTree(w, 166, 75, -77, 'pine', rng);

  // Two cascading snow-fed waterfalls plunging into the Hudson & East River fjords!
  const buildMountainFall = (x0, x1, zStart, topY) => {
    for (let x = x0; x <= x1; x++) {
      w.fillBox(x, topY, zStart - 12, x, topY, zStart, BLOCK.WATER);
      w.fillBox(x, topY + 1, zStart - 12, x, topY + 5, zStart, BLOCK.AIR);
      for (let y = WATER_LEVEL; y <= topY; y++) {
        const dropZ = zStart + Math.floor((topY - y) * 0.22);
        w.setOuter(x, y, dropZ, BLOCK.WATER);
        w.setOuter(x, y, dropZ + 1, BLOCK.WATER);
        // Carve clear plunge pool air in front of the cascade
        for (let az = dropZ + 2; az <= dropZ + 5; az++) {
          if (y > WATER_LEVEL) w.setOuter(x, y, az, BLOCK.AIR);
        }
      }
    }
  };
  // Waterfall A plunging into the Hudson River fjord
  buildMountainFall(28, 35, -56, 70);
  // Waterfall B plunging into the East River fjord
  buildMountainFall(346, 353, -54, 68);

  // Small scenic mountain-base campfire & ore pocket north of Central Park
  w.setOuter(154, 21, -24, BLOCK.COBBLESTONE);
  w.setOuter(154, 22, -24, BLOCK.TORCH_FLAME);
  w.setOuter(152, 22, -23, BLOCK.STONE_ORE_DIAMOND);
  w.setOuter(156, 22, -25, BLOCK.STONE_ORE_GOLD);
  store.addLight({ x: 154, y: 23, z: -24, r: 1.0, g: 0.62, b: 0.24, intensity: 1.5, radius: 18, flicker: 0.18 });
}

function buildEastWatchtowerAndMushrooms(w, store, surfaceY, rng) {
  const sampleY = (x, z) => {
    const gx = clamp(x - WORLD_MIN_X, 0, GRID_X - 1);
    const gz = clamp(z - WORLD_MIN_Z, 0, GRID_Z - 1);
    return surfaceY[gz * GRID_X + gx] || 24;
  };

  // --- Whimsical Giant Red Mushroom Grove (x=492..546, z=190..278) ---
  const shrooms = [
    [504, 204, 7, 3], [520, 212, 8, 3], [536, 206, 6, 2],
    [498, 226, 6, 2], [516, 232, 9, 3], [534, 228, 7, 3],
    [506, 248, 7, 3], [526, 252, 6, 2], [542, 244, 8, 3],
    [514, 268, 6, 2], [532, 266, 7, 2], [496, 262, 5, 2],
  ];
  for (const [mx, mz, mh, mr] of shrooms) {
    const by = sampleY(mx, mz);
    if (by > WATER_LEVEL + 1) {
      buildGiantMushroom(w, mx, by + 1, mz, mh, mr);
    }
  }

  // --- Rustic East Hilltop Wooden Survival Watchtower (x=482..492, z=342..352) ---
  const tx0 = 482;
  const tx1 = 492;
  const tz0 = 342;
  const tz1 = 352;
  const baseY = 32;
  const deckY = 48;

  // Cobblestone foundation pedestal anchored deep into hilltop
  w.fillBox(tx0, baseY - 6, tz0, tx1, baseY, tz1, BLOCK.COBBLESTONE);
  w.fillBox(tx0 - 1, baseY + 1, tz0 - 1, tx1 + 1, deckY + 10, tz1 + 1, BLOCK.AIR);

  // 4 towering oak log corner legs + diagonal bracing bands
  for (const [px, pz] of [[tx0 + 1, tz0 + 1], [tx1 - 1, tz0 + 1], [tx0 + 1, tz1 - 1], [tx1 - 1, tz1 - 1]]) {
    w.fillBox(px, baseY + 1, pz, px, deckY, pz, BLOCK.OAK_LOG);
  }
  for (const by of [baseY + 5, baseY + 10, deckY - 1]) {
    w.fillBox(tx0 + 1, by, tz0 + 1, tx1 - 1, by, tz0 + 1, BLOCK.WOOD_PLANKS);
    w.fillBox(tx0 + 1, by, tz1 - 1, tx1 - 1, by, tz1 - 1, BLOCK.WOOD_PLANKS);
    w.fillBox(tx0 + 1, by, tz0 + 1, tx0 + 1, by, tz1 - 1, BLOCK.WOOD_PLANKS);
    w.fillBox(tx1 - 1, by, tz0 + 1, tx1 - 1, by, tz1 - 1, BLOCK.WOOD_PLANKS);
  }
  // Overhanging wooden lookout platform & corner railing posts
  w.fillBox(tx0, deckY, tz0, tx1, deckY, tz1, BLOCK.WOOD_PLANKS);
  for (let x = tx0; x <= tx1; x += 2) {
    w.setOuter(x, deckY + 1, tz0, BLOCK.WOOD_PLANKS);
    w.setOuter(x, deckY + 1, tz1, BLOCK.WOOD_PLANKS);
  }
  for (let z = tz0; z <= tz1; z += 2) {
    w.setOuter(tx0, deckY + 1, z, BLOCK.WOOD_PLANKS);
    w.setOuter(tx1, deckY + 1, z, BLOCK.WOOD_PLANKS);
  }
  // Roof corner support columns + stepped pyramid roof
  for (const [px, pz] of [[tx0, tz0], [tx1, tz0], [tx0, tz1], [tx1, tz1]]) {
    w.fillBox(px, deckY + 1, pz, px, deckY + 4, pz, BLOCK.OAK_LOG);
    w.setOuter(px, deckY + 2, pz, BLOCK.TORCH_POST);
  }
  for (let s = 0; s <= 4; s++) {
    const ry = deckY + 5 + s;
    w.fillBox(tx0 + s, ry, tz0 + s, tx1 - s, ry, tz1 - s, s === 0 ? BLOCK.COBBLESTONE : BLOCK.WOOD_PLANKS);
  }
  // Glowing lookout beacon + crafting table & furnace on watchtower deck
  w.setOuter(487, deckY + 1, 347, BLOCK.COBBLESTONE);
  w.setOuter(487, deckY + 2, 347, BLOCK.LAMP_GLOW);
  w.setOuter(484, deckY + 1, 345, BLOCK.CRAFTING_TABLE);
  w.setOuter(489, deckY + 1, 345, BLOCK.FURNACE);
  store.addLight({ x: 487.5, y: deckY + 3.0, z: 347.5, r: 1.0, g: 0.72, b: 0.30, intensity: 2.2, radius: 28, flicker: 0.14 });
  void rng;
}

function buildSouthArchipelagoDetails(w, store, surfaceY, rng) {
  const sampleY = (x, z) => {
    const gx = clamp(x - WORLD_MIN_X, 0, GRID_X - 1);
    const gz = clamp(z - WORLD_MIN_Z, 0, GRID_Z - 1);
    return surfaceY[gz * GRID_X + gx] || 12;
  };

  // Classic Minecraft Cobblestone & Red-Brick Striped Lighthouse on Island #0 (178, 636)
  const lx = 178;
  const lz = 636;
  const baseY = 16;
  for (let y = baseY - 2; y <= baseY + 20; y++) {
    const rel = y - baseY;
    const rad = rel < 6 ? 4 : rel < 13 ? 3 : 2;
    const stripeMat = rel <= 2 ? BLOCK.COBBLESTONE : ((Math.floor(rel / 4) % 2 === 0) ? BLOCK.RED_BRICK : BLOCK.MARBLE);
    for (let dz = -rad; dz <= rad; dz++) {
      for (let dx = -rad; dx <= rad; dx++) {
        if (dx * dx + dz * dz <= rad * rad + 0.6) {
          w.setOuter(lx + dx, y, lz + dz, stripeMat);
        }
      }
    }
  }
  // Glowing glass lantern room & cobblestone dome cap
  const lanY = baseY + 21;
  for (let y = lanY; y <= lanY + 2; y++) {
    for (let dz = -2; dz <= 2; dz++) {
      for (let dx = -2; dx <= 2; dx++) {
        if (Math.abs(dx) === 2 && Math.abs(dz) === 2) continue;
        if (dx * dx + dz * dz <= 2) {
          w.setOuter(lx + dx, y, lz + dz, BLOCK.LAMP_GLOW);
        } else {
          w.setOuter(lx + dx, y, lz + dz, BLOCK.GLASS_CLEAR);
        }
      }
    }
  }
  w.fillBox(lx - 2, lanY + 3, lz - 2, lx + 2, lanY + 3, lz + 2, BLOCK.COBBLESTONE);
  w.fillBox(lx - 1, lanY + 4, lz - 1, lx + 1, lanY + 4, lz + 1, BLOCK.RED_BRICK);
  w.setOuter(lx, lanY + 5, lz, BLOCK.TORCH_POST);
  // Small wooden pier jutting north from lighthouse island toward Battery Park
  for (let z = 620; z <= 630; z++) {
    w.fillBox(lx - 1, GROUND_Y, z, lx + 1, GROUND_Y, z, BLOCK.WOOD_PLANKS);
    if (z % 4 === 0) {
      for (let y = 5; y < GROUND_Y; y++) {
        w.setOuter(lx - 1, y, z, BLOCK.OAK_LOG);
        w.setOuter(lx + 1, y, z, BLOCK.OAK_LOG);
      }
    }
  }
  w.setOuter(lx - 1, GROUND_Y + 1, 620, BLOCK.TORCH_POST);
  w.setOuter(lx + 1, GROUND_Y + 1, 620, BLOCK.TORCH_POST);
  store.addLight({ x: lx + 0.5, y: lanY + 1.5, z: lz + 0.5, r: 1.0, g: 0.88, b: 0.56, intensity: 3.0, radius: 36, flicker: 0.05 });

  // Trees & campfire touches on every sandy island
  for (let i = 0; i < OCEAN_ISLANDS.length; i++) {
    const isl = OCEAN_ISLANDS[i];
    if (isl.biome === 'sandbar') {
      const sy = sampleY(isl.x, isl.z);
      if (sy > WATER_LEVEL) buildMinecraftTree(w, isl.x, sy + 1, isl.z, 'oak', rng);
      continue;
    }
    const treeCount = isl.biome === 'lighthouse' ? 3 : isl.biome === 'seastack' ? 1 : isl.biome === 'mixed' ? 7 : 5;
    for (let t = 0; t < treeCount; t++) {
      const ang = (t / treeCount) * Math.PI * 2 + rng() * 0.6;
      const dist = isl.biome === 'seastack' ? 0 : (isl.biome === 'lighthouse' ? 8 + rng() * 4 : 3 + rng() * (isl.r * 0.55));
      const tx = Math.round(isl.x + Math.cos(ang) * dist);
      const tz = Math.round(isl.z + Math.sin(ang) * dist);
      const sy = sampleY(tx, tz);
      if (sy <= WATER_LEVEL + 1) continue;
      let kind = 'oak';
      if (isl.biome === 'pine' || isl.biome === 'seastack') kind = 'pine';
      else if (isl.biome === 'birch') kind = 'birch';
      else if (isl.biome === 'mixed') kind = t % 3 === 0 ? 'cherry' : t % 2 === 0 ? 'birch' : 'oak';
      buildMinecraftTree(w, tx, sy + 1, tz, kind, rng);
    }
    if (isl.biome === 'mixed' || isl.biome === 'birch' || isl.biome === 'pine') {
      const cy = sampleY(isl.x, isl.z);
      if (cy > WATER_LEVEL) {
        w.setOuter(isl.x, cy + 1, isl.z, BLOCK.COBBLESTONE);
        w.setOuter(isl.x, cy + 2, isl.z, BLOCK.TORCH_POST);
      }
    }
  }
}

export function buildMinecraftOverworld(store) {
  const rng = mulberry32(421977);
  const w = createFastWriter(store);
  const prevTrackDirty = store.trackDirty;
  store.trackDirty = false;

  const noise = buildNoiseField();
  const surfaceY = new Int16Array(GRID_X * GRID_Z);

  // -------------------------------------------------------------------------
  // 1. BULK TERRAIN, STRATA, SNOW CAPS, SANDY BEACHES & OCEAN FLOOR
  // -------------------------------------------------------------------------
  for (let z = WORLD_MIN_Z; z < WORLD_MAX_Z; z++) {
    const gz = z - WORLD_MIN_Z;
    const zRow = gz * GRID_X;
    const cRow = (gz >> 4) * GRID_CHUNKS_X;

    for (let x = WORLD_MIN_X; x < WORLD_MAX_X; x++) {
      // Strictly skip NYC core during bulk terrain generation
      if (isInsideNYC(x, z)) continue;

      const gx = x - WORLD_MIN_X;
      const h = computeHeight(x, z, noise);
      surfaceY[zRow + gx] = h;

      const colBase = (zRow + gx) * WORLD_Y;
      const cIdx = cRow + (gx >> 4);
      const maxFilled = Math.max(h, WATER_LEVEL);
      if (maxFilled > w.chunkMaxY[cIdx]) w.chunkMaxY[cIdx] = maxFilled;

      const isBedrock = true;
      void isBedrock;
      w.blocks[colBase] = BLOCK.BEDROCK_STONE;
      w.blocks[colBase + 1] = BLOCK.BEDROCK_STONE;

      const nMicro = fastHash2D(x, z, 709);
      const nPatch = fastHash2D(x >> 2, z >> 2, 1301);

      if (h <= WATER_LEVEL) {
        // Underwater riverbed / seabed strata
        if (h > 2) w.blocks.fill(BLOCK.BEDROCK_STONE, colBase + 2, colBase + h);
        let bedMat = BLOCK.SAND;
        if (h <= 4) bedMat = nMicro > 0.35 ? BLOCK.GRAVEL : BLOCK.BEDROCK_STONE;
        else if (h <= 7 && nPatch > 0.55) bedMat = BLOCK.GRAVEL;
        w.blocks[colBase + h] = bedMat;
        if (h < WATER_LEVEL) w.blocks.fill(BLOCK.WATER, colBase + h + 1, colBase + WATER_LEVEL + 1);
      } else {
        // Dry land — compute approximate local slope for authentic exposed stone cliffs!
        const prevH = gx > 0 && !isInsideNYC(x - 1, z) ? surfaceY[zRow + gx - 1] : h;
        const upH = gz > 0 && !isInsideNYC(x, z - 1) ? surfaceY[(gz - 1) * GRID_X + gx] : h;
        const slope = Math.max(Math.abs(h - prevH), Math.abs(h - upH));

        const snowLine = 64 + Math.round((nPatch - 0.5) * 4);
        const isBeach = h <= WATER_LEVEL + 2 && z > -40;
        const isSteepCliff = slope >= 3 || (z < -42 && slope >= 2 && h >= 44) || (x < -80 && x > -126 && z > 110 && z < 208 && slope >= 2);
        const isAlpineRock = h >= 58 && !isBeach;

        // Fill rock core
        const dirtTop = h;
        const rockTop = isSteepCliff ? h : Math.max(2, h - (isAlpineRock ? 1 : 3));
        if (rockTop > 2) {
          w.blocks.fill(BLOCK.BEDROCK_STONE, colBase + 2, colBase + rockTop);
        }

        // Sub-surface dirt / cobblestone strata
        if (isSteepCliff) {
          for (let y = rockTop; y < dirtTop; y++) {
            w.blocks[colBase + y] = fastHash3D(x, y, z, 23) > 0.65 ? BLOCK.COBBLESTONE : BLOCK.BEDROCK_STONE;
          }
        } else {
          const subMat = isBeach ? BLOCK.SAND : BLOCK.DIRT;
          if (dirtTop > rockTop) {
            w.blocks.fill(subMat, colBase + rockTop, colBase + dirtTop);
          }
        }

        // Surface block
        let topMat = BLOCK.GRASS;
        if (h >= snowLine) {
          topMat = BLOCK.SNOW_BLOCK;
        } else if (isBeach) {
          topMat = nPatch > 0.80 && h <= WATER_LEVEL + 1 ? BLOCK.GRAVEL : BLOCK.SAND;
        } else if (isSteepCliff) {
          topMat = nMicro > 0.72 ? BLOCK.COBBLESTONE : BLOCK.BEDROCK_STONE;
        } else if (nMicro > 0.86) {
          topMat = BLOCK.GRASS_FLOWER;
        }
        w.blocks[colBase + h] = topMat;

        // Sprinkle occasional visible Minecraft ores on exposed sheer mountain faces!
        if (isSteepCliff && h >= 18 && h <= 62 && nMicro < 0.04) {
          w.blocks[colBase + h] = h < 28 ? BLOCK.STONE_ORE_DIAMOND
            : h < 38 ? BLOCK.STONE_ORE_GOLD
            : h < 50 ? BLOCK.STONE_ORE_IRON
            : BLOCK.STONE_ORE_COAL;
        }
      }
    }
  }

  // Blend outer NYC river water edges seamlessly (x=0..4, x=444..447, z=0..4, z=572..575)
  for (let z = 0; z < WORLD_Z; z++) {
    for (let x = 0; x < 4; x++) {
      w.setRaw(x, WATER_LEVEL, z, BLOCK.WATER);
    }
    for (let x = WORLD_X - 4; x < WORLD_X; x++) {
      w.setRaw(x, WATER_LEVEL, z, BLOCK.WATER);
    }
  }
  for (let x = 0; x < WORLD_X; x++) {
    for (let z = 0; z < 4; z++) {
      w.setRaw(x, WATER_LEVEL, z, BLOCK.WATER);
    }
    for (let z = WORLD_Z - 4; z < WORLD_Z; z++) {
      w.setRaw(x, WATER_LEVEL, z, BLOCK.WATER);
    }
  }

  // -------------------------------------------------------------------------
  // 2. SIGNATURE MINECRAFT LANDMARKS & STRUCTURES
  // -------------------------------------------------------------------------
  buildWaterfallCliffAndOreCave(w, store);
  buildNorthArchAndWaterfalls(w, store, rng);
  buildWestVillage(w, store, surfaceY, rng);
  buildEastWatchtowerAndMushrooms(w, store, surfaceY, rng);
  buildSouthArchipelagoDetails(w, store, surfaceY, rng);

  // -------------------------------------------------------------------------
  // 3. FORESTS & TAIGA BIOME TREES (Respecting EVERY Critical Sightline!)
  // -------------------------------------------------------------------------
  const sampleY = (x, z) => {
    const gx = clamp(x - WORLD_MIN_X, 0, GRID_X - 1);
    const gz = clamp(z - WORLD_MIN_Z, 0, GRID_Z - 1);
    return surfaceY[gz * GRID_X + gx] || 0;
  };

  // West Bank oak, birch & northern spruce forest
  for (let z = -20; z < 565; z += 7) {
    for (let x = -154; x < -14; x += 7) {
      const tx = x + ((rng() * 5) | 0) - 2;
      const tz = z + ((rng() * 5) | 0) - 2;
      // Exclude Village clearing & Survival Cabin panorama & 42nd St Manhattanhenge!
      if (tx >= -118 && tx <= -16 && tz >= 250 && tz <= 372) continue;
      if (tx >= -160 && tz >= 278 && tz <= 312) continue;
      // Exclude Waterfall pond & cave mouth view corridor
      if (tx >= -96 && tx <= -38 && tz >= 132 && tz <= 194) continue;
      const sy = sampleY(tx, tz);
      if (sy <= WATER_LEVEL + 2 || sy >= 56) continue;
      if (w.getRaw(tx, sy, tz) !== BLOCK.GRASS && w.getRaw(tx, sy, tz) !== BLOCK.GRASS_FLOWER) continue;
      const density = tz < 80 ? 0.56 : 0.42;
      if (rng() > density) continue;
      const kind = tz < 40 ? 'pine' : rng() < 0.28 ? 'birch' : rng() < 0.08 ? 'gold' : 'oak';
      buildMinecraftTree(w, tx, sy + 1, tz, kind, rng);
    }
  }

  // North Extreme Hills Taiga / Spruce Forest
  for (let z = -132; z < -6; z += 7) {
    for (let x = -152; x < 596; x += 7) {
      const tx = x + ((rng() * 5) | 0) - 2;
      const tz = z + ((rng() * 5) | 0) - 2;
      if (tx >= 146 && tx <= 162 && tz >= -30 && tz <= -16) continue;
      const sy = sampleY(tx, tz);
      if (sy <= WATER_LEVEL + 1 || sy >= 63) continue;
      const top = w.getRaw(tx, sy, tz);
      if (top !== BLOCK.GRASS && top !== BLOCK.GRASS_FLOWER && top !== BLOCK.SNOW_BLOCK) continue;
      if (rng() > 0.52) continue;
      buildMinecraftTree(w, tx, sy + 1, tz, rng() < 0.85 ? 'pine' : 'birch', rng);
    }
  }

  // East of Brooklyn Sunrise Oak / Birch / Cherry Forest Hills
  for (let z = 0; z < 565; z += 7) {
    for (let x = 456; x < 598; x += 7) {
      const tx = x + ((rng() * 5) | 0) - 2;
      const tz = z + ((rng() * 5) | 0) - 2;
      // CRITICAL: Keep sunrise valley behind Brooklyn Bridge (z=438..500) 100% open sky!
      if (tz >= 434 && tz <= 504) continue;
      // Exclude Giant Red Mushroom Grove & East Watchtower deck
      if (tx >= 488 && tx <= 550 && tz >= 188 && tz <= 280) continue;
      if (tx >= 474 && tx <= 500 && tz >= 334 && tz <= 360) continue;
      const sy = sampleY(tx, tz);
      if (sy <= WATER_LEVEL + 2 || sy >= 64) continue;
      const top = w.getRaw(tx, sy, tz);
      if (top !== BLOCK.GRASS && top !== BLOCK.GRASS_FLOWER) continue;
      if (rng() > 0.50) continue;
      const r = rng();
      const kind = tz < 90 && r < 0.45 ? 'pine' : r < 0.20 ? 'cherry' : r < 0.44 ? 'birch' : r < 0.54 ? 'gold' : r < 0.60 ? 'red' : 'oak';
      buildMinecraftTree(w, tx, sy + 1, tz, kind, rng);
    }
  }

  // -------------------------------------------------------------------------
  // 4. REGISTER LANDMARKS & RESTORE DIRTY TRACKING
  // -------------------------------------------------------------------------
  store.landmarks.minecraft = {
    villageCenter: { x: -62, y: 19, z: 296 },
    survivalCabin: { x: -46, y: 27, z: 325, deckX: -39, deckY: 27, deckZ: 330 },
    waterfall: { x: -83, y: 38, z: 152, pondX: -66, pondY: 14, pondZ: 155, caveX: -78, caveY: 20, caveZ: 180 },
    eastOverlook: { x: 487, y: 49, z: 347 },
    giantMushrooms: { x: 518, y: 26, z: 234 },
    lighthouse: { x: 178, y: 38, z: 636 },
    dock: { x: -12, y: 15, z: 306 },
    northPeaks: NORTH_PEAKS.map((p) => ({ x: p.x, y: p.h, z: p.z, name: p.name })),
    mobSpawnZones: [
      { x0: -108, z0: 256, x1: -26, z1: 364, biome: 'village', weight: 3.2 },
      { x0: -52, z0: 295, x1: -41, z1: 302, biome: 'pen-east', weight: 1.4 },
      { x0: -103, z0: 293, x1: -93, z1: 301, biome: 'pen-west', weight: 1.2 },
      { x0: -88, z0: 280, x1: -36, z1: 306, biome: 'farms', weight: 1.6 },
      { x0: -136, z0: 44, x1: -36, z1: 238, biome: 'west-hills', weight: 1.5 },
      { x0: -136, z0: 382, x1: -28, z1: 528, biome: 'west-plains', weight: 1.2 },
      { x0: 462, z0: 120, x1: 546, z1: 418, biome: 'east-forest', weight: 1.8 },
      { x0: 84, z0: -64, x1: 308, z1: -14, biome: 'north-taiga', weight: 1.4 },
    ],
  };

  store.trackDirty = prevTrackDirty;
  if (prevTrackDirty) {
    // Mark all outer chunks (and 1-chunk shoreline collar) dirty
    for (let gcz = 0; gcz < GRID_CHUNKS_Z; gcz++) {
      const wz0 = WORLD_MIN_Z + (gcz << 4);
      const wz1 = wz0 + 15;
      for (let gcx = 0; gcx < GRID_CHUNKS_X; gcx++) {
        const wx0 = WORLD_MIN_X + (gcx << 4);
        const wx1 = wx0 + 15;
        const innerStrict = wx0 >= 16 && wx1 < WORLD_X - 16 && wz0 >= 16 && wz1 < WORLD_Z - 16;
        if (!innerStrict) {
          store.dirtyChunks.add(gcz * GRID_CHUNKS_X + gcx);
        }
      }
    }
  }
}
