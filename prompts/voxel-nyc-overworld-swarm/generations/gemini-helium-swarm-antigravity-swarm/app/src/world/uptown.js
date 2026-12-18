/**
 * Upper West Side, Upper East Side (Museum Mile), and North-of-Park Harlem builder.
 *
 * Strict spatial ownership:
 * - Upper West Side: x = 64..121, z = 25..223
 *   - Riverside Park strip: x = 64..67
 *   - West blocks: x = 75..94
 *   - Central Park West blocks & landmarks: x = 103..120
 * - Upper East Side: x = 262..319, z = 25..223
 *   - Fifth Ave / Museum Mile blocks & landmarks: x = 263..284
 *   - Park/Lex/East blocks: x = 293..310
 *   - East waterfront strip: x = 318..319
 * - North of Central Park (Harlem / Columbia edge): z = 2..19, x = 64..310
 *
 * Never overlaps Central Park (x = 128..255, z = 25..223) or any avenue/street road.
 */

import { GROUND_Y, BLOCK, AVENUES, STREETS } from '../core/contracts.js';
import { mulberry32 } from '../core/voxelStore.js';

const BASE_Y = GROUND_Y + 1; // y = 15 (sidewalk/ground top surface is 15.0)

// Palettes for rich architectural variety
const FACADE_PALETTES = [
  { wall: BLOCK.LIMESTONE, trim: BLOCK.MARBLE, base: BLOCK.GRANITE, cornice: BLOCK.LIMESTONE, roof: BLOCK.CONCRETE_DARK, awning: BLOCK.AWNING_GREEN },
  { wall: BLOCK.TERRACOTTA, trim: BLOCK.LIMESTONE, base: BLOCK.GRANITE, cornice: BLOCK.TERRACOTTA, roof: BLOCK.CONCRETE_DARK, awning: BLOCK.AWNING_RED },
  { wall: BLOCK.RED_BRICK, trim: BLOCK.LIMESTONE, base: BLOCK.BROWNSTONE, cornice: BLOCK.LIMESTONE, roof: BLOCK.CONCRETE_DARK, awning: BLOCK.AWNING_RED },
  { wall: BLOCK.BROWNSTONE, trim: BLOCK.SANDSTONE, base: BLOCK.GRANITE, cornice: BLOCK.BROWNSTONE, roof: BLOCK.CONCRETE_DARK, awning: BLOCK.AWNING_GREEN },
  { wall: BLOCK.SANDSTONE, trim: BLOCK.LIMESTONE, base: BLOCK.GRANITE, cornice: BLOCK.SANDSTONE, roof: BLOCK.CONCRETE_DARK, awning: BLOCK.AWNING_RED },
  { wall: BLOCK.CONCRETE_LIGHT, trim: BLOCK.LIMESTONE, base: BLOCK.CONCRETE_DARK, cornice: BLOCK.MARBLE, roof: BLOCK.CONCRETE_DARK, awning: BLOCK.AWNING_GREEN },
];

const BROWNSTONE_WALLS = [
  BLOCK.BROWNSTONE,
  BLOCK.RED_BRICK,
  BLOCK.SANDSTONE,
  BLOCK.TERRACOTTA,
  BLOCK.LIMESTONE,
];

// ---------------------------------------------------------------------------
// Safety & Spatial Helpers
// ---------------------------------------------------------------------------

function makeRoadChecker() {
  const blockedX = new Uint8Array(448);
  const blockedZ = new Uint8Array(576);

  if (Array.isArray(AVENUES)) {
    for (const av of AVENUES) {
      const x0 = av.x0 ?? av.minX ?? (Array.isArray(av.range) ? av.range[0] : av.xStart ?? 0);
      const x1 = av.x1 ?? av.maxX ?? (Array.isArray(av.range) ? av.range[1] : av.xEnd ?? -1);
      for (let x = x0; x <= x1; x++) {
        if (x >= 0 && x < 448) blockedX[x] = 1;
      }
    }
  }
  if (Array.isArray(STREETS)) {
    for (const st of STREETS) {
      const z0 = st.z0 ?? st.minZ ?? (Array.isArray(st.range) ? st.range[0] : st.zStart ?? 0);
      const z1 = st.z1 ?? st.maxZ ?? (Array.isArray(st.range) ? st.range[1] : st.zEnd ?? -1);
      for (let z = z0; z <= z1; z++) {
        if (z >= 0 && z < 576) blockedZ[z] = 1;
      }
    }
  }

  return {
    isRoadX: (x) => (x >= 0 && x < 448 ? blockedX[x] === 1 : true),
    isRoadZ: (z) => (z >= 0 && z < 576 ? blockedZ[z] === 1 : true),
  };
}

let activeRoadChecker = null;

function setSafe(store, x, y, z, id) {
  if (x < 64 || x > 319 || z < 2 || z > 223) return;
  if (x >= 128 && x <= 255 && z >= 25 && z <= 223) return;
  if (activeRoadChecker && (activeRoadChecker.isRoadX(x) || activeRoadChecker.isRoadZ(z))) return;
  store.set(x, y, z, id);
}

function fillBoxSafe(store, x0, y0, z0, x1, y1, z1, id) {
  const ax0 = Math.max(64, Math.min(x0, x1));
  const ax1 = Math.min(319, Math.max(x0, x1));
  const az0 = Math.max(2, Math.min(z0, z1));
  const az1 = Math.min(223, Math.max(z0, z1));
  if (ax0 > ax1 || az0 > az1) return;
  const ay0 = Math.min(y0, y1);
  const ay1 = Math.max(y0, y1);
  for (let z = az0; z <= az1; z++) {
    if (activeRoadChecker && activeRoadChecker.isRoadZ(z)) continue;
    const inParkZ = z >= 25 && z <= 223;
    for (let x = ax0; x <= ax1; x++) {
      if (inParkZ && x >= 128 && x <= 255) continue;
      if (activeRoadChecker && activeRoadChecker.isRoadX(x)) continue;
      for (let y = ay0; y <= ay1; y++) {
        store.set(x, y, z, id);
      }
    }
  }
}

function pickWindowBlock(rng, warmProb = 0.30, coolProb = 0.06) {
  const r = rng();
  if (r < warmProb) return BLOCK.WINDOW_LIT_WARM;
  if (r < warmProb + coolProb) return BLOCK.WINDOW_LIT_COOL;
  return BLOCK.WINDOW_DARK;
}

function pickLeaf(rng, allowCherry = false) {
  const r = rng();
  if (allowCherry && r < 0.16) return BLOCK.CHERRY_LEAVES;
  if (r < 0.56) return BLOCK.OAK_LEAVES;
  if (r < 0.72) return BLOCK.AUTUMN_LEAVES_GOLD;
  if (r < 0.84) return BLOCK.AUTUMN_LEAVES_RED;
  return BLOCK.PINE_LEAVES;
}

// ---------------------------------------------------------------------------
// Organic & Rooftop Detail Helpers
// ---------------------------------------------------------------------------

function plantTree(store, cx, cz, height, leafBlock, trunkBlock = BLOCK.OAK_LOG, rng = null) {
  for (let y = BASE_Y; y < BASE_Y + height; y++) {
    setSafe(store, cx, y, cz, trunkBlock);
  }
  const crownBase = BASE_Y + Math.max(2, height - 3);
  const crownTop = BASE_Y + height + 1;
  for (let y = crownBase; y <= crownTop; y++) {
    const distFromMid = Math.abs(y - (crownBase + (crownTop - crownBase) * 0.45));
    const r = y === crownTop ? 1 : distFromMid < 1.2 ? 2 : 1;
    for (let dz = -r; dz <= r; dz++) {
      for (let dx = -r; dx <= r; dx++) {
        const manhattan = Math.abs(dx) + Math.abs(dz);
        if (r === 2 && manhattan > 3) continue;
        if (r === 1 && manhattan > 1 && (y === crownTop || (rng && rng() < 0.45))) continue;
        if (dx === 0 && dz === 0 && y < BASE_Y + height) continue;
        setSafe(store, cx + dx, y, cz + dz, leafBlock);
      }
    }
  }
}

function buildRooftopWaterTower(store, cx, y0, cz) {
  // 4 steel stilts
  const legH = 3;
  for (let y = y0; y < y0 + legH; y++) {
    setSafe(store, cx - 1, y, cz - 1, BLOCK.STEEL_DARK);
    setSafe(store, cx + 1, y, cz - 1, BLOCK.STEEL_DARK);
    setSafe(store, cx - 1, y, cz + 1, BLOCK.STEEL_DARK);
    setSafe(store, cx + 1, y, cz + 1, BLOCK.STEEL_DARK);
  }
  // Cross deck platform
  for (let dz = -1; dz <= 1; dz++) {
    for (let dx = -1; dx <= 1; dx++) {
      setSafe(store, cx + dx, y0 + legH, cz + dz, BLOCK.WOOD_PLANKS);
    }
  }
  // Wooden cedar barrel (3x3x3 with steel hoops at mid/bottom)
  const bY = y0 + legH + 1;
  for (let y = bY; y < bY + 3; y++) {
    for (let dz = -1; dz <= 1; dz++) {
      for (let dx = -1; dx <= 1; dx++) {
        setSafe(store, cx + dx, y, cz + dz, BLOCK.WOOD_PLANKS);
      }
    }
  }
  // Conical dark steel/slate cap
  for (let dz = -1; dz <= 1; dz++) {
    for (let dx = -1; dx <= 1; dx++) {
      if (Math.abs(dx) + Math.abs(dz) <= 1) {
        setSafe(store, cx + dx, bY + 3, cz + dz, BLOCK.STEEL_DARK);
      }
    }
  }
  setSafe(store, cx, bY + 4, cz, BLOCK.STEEL_DARK);
}

function buildRooftopGarden(store, x0, y0, z0, x1, z1, rng) {
  const leaf = rng() < 0.7 ? BLOCK.OAK_LEAVES : BLOCK.PINE_LEAVES;
  for (let x = x0 + 1; x <= x1 - 1; x += 2) {
    if (z0 + 1 <= z1 - 1 && rng() < 0.65) {
      setSafe(store, x, y0, z0 + 1, leaf);
      if (rng() < 0.4) setSafe(store, x, y0 + 1, z0 + 1, leaf);
    }
    if (z1 - 1 > z0 + 1 && rng() < 0.65) {
      setSafe(store, x, y0, z1 - 1, leaf);
      if (rng() < 0.4) setSafe(store, x, y0 + 1, z1 - 1, leaf);
    }
  }
  if (x1 - x0 >= 5 && z1 - z0 >= 5) {
    const cx = (x0 + x1) >> 1;
    const cz = (z0 + z1) >> 1;
    setSafe(store, cx, y0, cz, BLOCK.LAMP_GLOW);
  }
}

function buildLampPost(store, x, z) {
  setSafe(store, x, BASE_Y, z, BLOCK.STEEL_DARK);
  setSafe(store, x, BASE_Y + 1, z, BLOCK.STEEL_DARK);
  setSafe(store, x, BASE_Y + 2, z, BLOCK.STEEL_DARK);
  setSafe(store, x, BASE_Y + 3, z, BLOCK.STEEL_DARK);
  setSafe(store, x, BASE_Y + 4, z, BLOCK.LAMP_GLOW);
}

function buildBench(store, x, z, alongZ = true) {
  setSafe(store, x, BASE_Y, z, BLOCK.WOOD_PLANKS);
  if (alongZ) setSafe(store, x, BASE_Y, z + 1, BLOCK.WOOD_PLANKS);
  else setSafe(store, x + 1, BASE_Y, z, BLOCK.WOOD_PLANKS);
}

// ---------------------------------------------------------------------------
// Generic Detailed Pre-War / Luxury NYC Apartment Builder
// ---------------------------------------------------------------------------

function buildPrewarBuilding(store, x0, z0, x1, z1, height, palette, rng, opts = {}) {
  const w = x1 - x0 + 1;
  const d = z1 - z0 + 1;
  if (w < 4 || d < 4 || height < 8) return;

  const yTop = BASE_Y + height - 1;
  const baseH = Math.min(4, Math.max(3, Math.floor(height * 0.16)));
  const yBaseTop = BASE_Y + baseH - 1;
  const warmProb = opts.warmProb ?? 0.30;
  const coolProb = opts.coolProb ?? 0.06;
  const frontAxis = opts.frontAxis ?? 'x'; // 'x' faces +/-X, 'z' faces +/-Z
  const frontSide = opts.frontSide ?? 1; // +1 = east/south, -1 = west/north
  const hasAwning = opts.hasAwning ?? (rng() < 0.72);
  const awningColor = palette.awning;
  const hasWaterTower = opts.hasWaterTower ?? (w >= 7 && d >= 7 && height >= 16 && rng() < 0.78);
  const hasSetback = opts.hasSetback ?? (w >= 9 && d >= 9 && height >= 22);
  const setbackStart = hasSetback ? yTop - Math.max(5, Math.floor(height * 0.28)) : yTop + 1;

  // Solid structural shell & flat roof slab
  fillBoxSafe(store, x0, BASE_Y, z0, x1, Math.min(yTop, setbackStart - 1), z1, palette.wall);
  // Rusticated stone base
  fillBoxSafe(store, x0, BASE_Y, z0, x1, yBaseTop, z1, palette.base);
  // Belt course separating ground floor from upper stories
  fillBoxSafe(store, x0, yBaseTop + 1, z0, x1, yBaseTop + 1, z1, palette.trim);

  // Dark roof slab at main tier
  const mainRoofY = Math.min(yTop, setbackStart - 1);
  fillBoxSafe(store, x0 + 1, mainRoofY, z0 + 1, x1 - 1, mainRoofY, z1 - 1, palette.roof);

  // Cornice lip at main tier
  for (let x = x0; x <= x1; x++) {
    setSafe(store, x, mainRoofY, z0, palette.cornice);
    setSafe(store, x, mainRoofY, z1, palette.cornice);
    if (!hasSetback) {
      setSafe(store, x, mainRoofY + 1, z0, palette.trim);
      setSafe(store, x, mainRoofY + 1, z1, palette.trim);
    }
  }
  for (let z = z0; z <= z1; z++) {
    setSafe(store, x0, mainRoofY, z, palette.cornice);
    setSafe(store, x1, mainRoofY, z, palette.cornice);
    if (!hasSetback) {
      setSafe(store, x0, mainRoofY + 1, z, palette.trim);
      setSafe(store, x1, mainRoofY + 1, z, palette.trim);
    }
  }

  // Corner stone quoins (vertical trim piers for crisp silhouette & raking light)
  for (let y = BASE_Y; y <= mainRoofY; y++) {
    if (y % 2 === 0 || y <= yBaseTop) {
      setSafe(store, x0, y, z0, palette.trim);
      setSafe(store, x1, y, z0, palette.trim);
      setSafe(store, x0, y, z1, palette.trim);
      setSafe(store, x1, y, z1, palette.trim);
    }
  }

  // Periodic mid-height horizontal stone belt course on tall buildings
  if (height >= 20) {
    const midY = BASE_Y + Math.floor((mainRoofY - BASE_Y) * 0.55);
    for (let x = x0; x <= x1; x++) {
      setSafe(store, x, midY, z0, palette.trim);
      setSafe(store, x, midY, z1, palette.trim);
    }
    for (let z = z0; z <= z1; z++) {
      setSafe(store, x0, midY, z, palette.trim);
      setSafe(store, x1, midY, z, palette.trim);
    }
  }

  // Recessed window grids (every 2 blocks horizontally, every 3 blocks vertically)
  const applyWallWindows = (bx0, bz0, bx1, bz1, wy0, wy1) => {
    for (let y = wy0; y <= wy1 - 1; y++) {
      const localY = (y - wy0) % 3;
      if (localY === 2) continue; // spandrel band
      // North/South walls (z = bz0, z = bz1)
      for (let x = bx0 + 1; x <= bx1 - 1; x++) {
        if ((x - bx0) % 2 === 1) {
          const idN = pickWindowBlock(rng, warmProb, coolProb);
          const idS = pickWindowBlock(rng, warmProb, coolProb);
          setSafe(store, x, y, bz0, idN);
          setSafe(store, x, y, bz1, idS);
        }
      }
      // West/East walls (x = bx0, x = bx1)
      for (let z = bz0 + 1; z <= bz1 - 1; z++) {
        if ((z - bz0) % 2 === 1) {
          const idW = pickWindowBlock(rng, warmProb, coolProb);
          const idE = pickWindowBlock(rng, warmProb, coolProb);
          setSafe(store, bx0, y, z, idW);
          setSafe(store, bx1, y, z, idE);
        }
      }
    }
  };

  applyWallWindows(x0, z0, x1, z1, yBaseTop + 2, mainRoofY - 1);

  // Street-level storefront bays, lobby door, & striped awnings
  const lobbyZ = (z0 + z1) >> 1;
  const lobbyX = (x0 + x1) >> 1;
  if (frontAxis === 'x') {
    const fx = frontSide > 0 ? x1 : x0;
    const ax = frontSide > 0 ? x1 + 1 : x0 - 1;
    for (let z = z0 + 1; z <= z1 - 1; z++) {
      if (Math.abs(z - lobbyZ) <= 1) {
        setSafe(store, fx, BASE_Y, z, BLOCK.GLASS_DARK);
        setSafe(store, fx, BASE_Y + 1, z, z === lobbyZ ? BLOCK.WINDOW_LIT_WARM : BLOCK.GLASS_DARK);
        setSafe(store, fx, BASE_Y + 2, z, BLOCK.GOLD_METAL);
        if (hasAwning && z === lobbyZ) {
          setSafe(store, ax, BASE_Y + 2, z - 1, awningColor);
          setSafe(store, ax, BASE_Y + 2, z, awningColor);
          setSafe(store, ax, BASE_Y + 2, z + 1, awningColor);
        }
      } else if ((z - z0) % 3 === 1 || (z - z0) % 3 === 2) {
        setSafe(store, fx, BASE_Y, z, rng() < 0.65 ? BLOCK.WINDOW_LIT_WARM : BLOCK.GLASS_DARK);
        setSafe(store, fx, BASE_Y + 1, z, rng() < 0.45 ? BLOCK.WINDOW_LIT_WARM : BLOCK.GLASS_DARK);
        if (hasAwning && z > z0 + 1 && z < z1 - 1) {
          setSafe(store, ax, BASE_Y + 2, z, awningColor);
        }
      }
    }
    // Flanking warm lobby sconces
    setSafe(store, fx, BASE_Y + 1, Math.max(z0 + 1, lobbyZ - 2), BLOCK.LAMP_GLOW);
    setSafe(store, fx, BASE_Y + 1, Math.min(z1 - 1, lobbyZ + 2), BLOCK.LAMP_GLOW);
  } else {
    const fz = frontSide > 0 ? z1 : z0;
    const az = frontSide > 0 ? z1 + 1 : z0 - 1;
    for (let x = x0 + 1; x <= x1 - 1; x++) {
      if (Math.abs(x - lobbyX) <= 1) {
        setSafe(store, x, BASE_Y, fz, BLOCK.GLASS_DARK);
        setSafe(store, x, BASE_Y + 1, fz, x === lobbyX ? BLOCK.WINDOW_LIT_WARM : BLOCK.GLASS_DARK);
        setSafe(store, x, BASE_Y + 2, fz, BLOCK.GOLD_METAL);
        if (hasAwning && x === lobbyX) {
          setSafe(store, x - 1, BASE_Y + 2, az, awningColor);
          setSafe(store, x, BASE_Y + 2, az, awningColor);
          setSafe(store, x + 1, BASE_Y + 2, az, awningColor);
        }
      } else if ((x - x0) % 3 === 1 || (x - x0) % 3 === 2) {
        setSafe(store, x, BASE_Y, fz, rng() < 0.65 ? BLOCK.WINDOW_LIT_WARM : BLOCK.GLASS_DARK);
        setSafe(store, x, BASE_Y + 1, fz, rng() < 0.45 ? BLOCK.WINDOW_LIT_WARM : BLOCK.GLASS_DARK);
        if (hasAwning && x > x0 + 1 && x < x1 - 1) {
          setSafe(store, x, BASE_Y + 2, az, awningColor);
        }
      }
    }
    setSafe(store, Math.max(x0 + 1, lobbyX - 2), BASE_Y + 1, fz, BLOCK.LAMP_GLOW);
    setSafe(store, Math.min(x1 - 1, lobbyX + 2), BASE_Y + 1, fz, BLOCK.LAMP_GLOW);
  }

  // Secondary street-facing ground-floor windows on side walls
  if (d >= 6) {
    for (let z = z0 + 2; z <= z1 - 2; z += 3) {
      setSafe(store, x0, BASE_Y + 1, z, rng() < 0.35 ? BLOCK.WINDOW_LIT_WARM : BLOCK.WINDOW_DARK);
      setSafe(store, x1, BASE_Y + 1, z, rng() < 0.35 ? BLOCK.WINDOW_LIT_WARM : BLOCK.WINDOW_DARK);
    }
  }

  // Setback Penthouse Tier with greenery terrace
  let finalRoofX0 = x0, finalRoofZ0 = z0, finalRoofX1 = x1, finalRoofZ1 = z1, finalRoofY = mainRoofY;
  if (hasSetback) {
    const px0 = x0 + 2, pz0 = z0 + 2, px1 = x1 - 2, pz1 = z1 - 2;
    const py0 = mainRoofY + 1;
    fillBoxSafe(store, px0, py0, pz0, px1, yTop, pz1, palette.wall);
    fillBoxSafe(store, px0 + 1, yTop, pz0 + 1, px1 - 1, yTop, pz1 - 1, palette.roof);
    // Parapet trim around lower terrace
    for (let x = x0; x <= x1; x++) {
      setSafe(store, x, py0, z0, palette.trim);
      setSafe(store, x, py0, z1, palette.trim);
    }
    for (let z = z0; z <= z1; z++) {
      setSafe(store, x0, py0, z, palette.trim);
      setSafe(store, x1, py0, z, palette.trim);
    }
    // Penthouse cornice
    for (let x = px0; x <= px1; x++) {
      setSafe(store, x, yTop, pz0, palette.cornice);
      setSafe(store, x, yTop, pz1, palette.cornice);
    }
    for (let z = pz0; z <= pz1; z++) {
      setSafe(store, px0, yTop, z, palette.cornice);
      setSafe(store, px1, yTop, z, palette.cornice);
    }
    applyWallWindows(px0, pz0, px1, pz1, py0, yTop - 1);
    buildRooftopGarden(store, x0, py0, z0, x1, z1, rng);

    finalRoofX0 = px0; finalRoofZ0 = pz0; finalRoofX1 = px1; finalRoofZ1 = pz1; finalRoofY = yTop;
  } else if (rng() < 0.45 && w >= 6 && d >= 6) {
    buildRooftopGarden(store, x0, mainRoofY + 1, z0, x1, z1, rng);
  }

  // Rooftop mechanical bulkhead
  const rW = finalRoofX1 - finalRoofX0 + 1;
  const rD = finalRoofZ1 - finalRoofZ0 + 1;
  if (rW >= 5 && rD >= 5) {
    const bx = finalRoofX0 + 1 + Math.floor(rng() * Math.max(1, rW - 4));
    const bz = finalRoofZ0 + 1 + Math.floor(rng() * Math.max(1, rD - 4));
    fillBoxSafe(store, bx, finalRoofY + 1, bz, bx + 2, finalRoofY + 2, bz + 2, BLOCK.CONCRETE_DARK);
    setSafe(store, bx + 1, finalRoofY + 3, bz + 1, BLOCK.STEEL_DARK);
  }

  // Iconic wooden NYC rooftop water tower
  if (hasWaterTower && rW >= 5 && rD >= 5) {
    const wx = finalRoofX0 + (rng() < 0.5 ? 2 : rW - 3);
    const wz = finalRoofZ0 + (rng() < 0.5 ? 2 : rD - 3);
    buildRooftopWaterTower(store, wx, finalRoofY + 1, wz);
  }

  // Warm rooftop beacon on taller buildings
  if (height >= 30) {
    const bcx = (finalRoofX0 + finalRoofX1) >> 1;
    const bcz = (finalRoofZ0 + finalRoofZ1) >> 1;
    setSafe(store, bcx, finalRoofY + 1, bcz, BLOCK.STEEL_DARK);
    setSafe(store, bcx, finalRoofY + 2, bcz, BLOCK.STEEL_DARK);
    setSafe(store, bcx, finalRoofY + 3, bcz, BLOCK.STEEL_DARK);
    setSafe(store, bcx, finalRoofY + 4, bcz, rng() < 0.5 ? BLOCK.LAMP_GLOW : BLOCK.NEON_RED);
  }
}

// ---------------------------------------------------------------------------
// Classic Narrow Brownstone Rowhouse Builder (with stoops, bay windows, cornices)
// ---------------------------------------------------------------------------

function buildBrownstoneRow(store, x0, z0, x1, z1, alongAxis, frontSide, rng, opts = {}) {
  const houseWidth = 4;
  if (alongAxis === 'x') {
    // Row of narrow brownstones facing north/south (Z)
    for (let x = x0; x + 2 <= x1; x += houseWidth) {
      const hx1 = Math.min(x1, x + houseWidth - 1);
      const h = 10 + Math.floor(rng() * 5); // 10..14 tall
      const wall = BROWNSTONE_WALLS[Math.floor(rng() * BROWNSTONE_WALLS.length)];
      const trim = wall === BLOCK.LIMESTONE ? BLOCK.MARBLE : BLOCK.LIMESTONE;
      const yTop = BASE_Y + h - 1;
      const fz = frontSide > 0 ? z1 : z0;
      const stoopZ = frontSide > 0 ? z1 + 1 : z0 - 1;
      const stoopZ2 = frontSide > 0 ? z1 + 2 : z0 - 2;
      const hasStoop = opts.stoops !== false;

      fillBoxSafe(store, x, BASE_Y, z0, hx1, yTop, z1, wall);
      fillBoxSafe(store, x, BASE_Y, z0, hx1, BASE_Y + 2, z1, BLOCK.GRANITE);
      fillBoxSafe(store, x, yTop, z0, hx1, yTop, z1, BLOCK.CONCRETE_DARK);

      // Ornate projecting cornice
      for (let cx = x; cx <= hx1; cx++) {
        setSafe(store, cx, yTop, fz, trim);
        setSafe(store, cx, yTop + 1, fz, wall);
        setSafe(store, cx, yTop, frontSide > 0 ? z0 : z1, trim);
      }
      // Subtle rooftop chimney
      setSafe(store, x, yTop + 1, (z0 + z1) >> 1, BLOCK.RED_BRICK);
      setSafe(store, x, yTop + 2, (z0 + z1) >> 1, BLOCK.RED_BRICK);

      // Windows on front & rear facades
      for (let y = BASE_Y + 3; y <= yTop - 1; y++) {
        if ((y - (BASE_Y + 3)) % 3 === 2) continue;
        for (let cx = x + 1; cx <= hx1 - 1; cx++) {
          setSafe(store, cx, y, fz, pickWindowBlock(rng, 0.34, 0.04));
          setSafe(store, cx, y, frontSide > 0 ? z0 : z1, pickWindowBlock(rng, 0.25, 0.04));
        }
      }
      // Parlor door & warm lamp
      const dx = x + 1;
      setSafe(store, dx, BASE_Y + 1, fz, BLOCK.WOOD_PLANKS);
      setSafe(store, dx, BASE_Y + 2, fz, BLOCK.WINDOW_LIT_WARM);
      if (hx1 - x >= 2) {
        setSafe(store, hx1 - 1, BASE_Y + 1, fz, rng() < 0.5 ? BLOCK.WINDOW_LIT_WARM : BLOCK.WINDOW_DARK);
      }
      if (hasStoop) {
        setSafe(store, dx, BASE_Y + 1, stoopZ, BLOCK.GRANITE);
        setSafe(store, dx, BASE_Y, stoopZ, BLOCK.GRANITE);
        setSafe(store, dx, BASE_Y, stoopZ2, BLOCK.GRANITE);
        setSafe(store, dx + 1 <= hx1 ? dx + 1 : dx, BASE_Y, stoopZ, BLOCK.STEEL_DARK);
      }
    }
  } else {
    // Row of narrow brownstones facing east/west (X)
    for (let z = z0; z + 2 <= z1; z += houseWidth) {
      const hz1 = Math.min(z1, z + houseWidth - 1);
      const h = 11 + Math.floor(rng() * 5);
      const wall = BROWNSTONE_WALLS[Math.floor(rng() * BROWNSTONE_WALLS.length)];
      const trim = wall === BLOCK.LIMESTONE ? BLOCK.MARBLE : BLOCK.LIMESTONE;
      const yTop = BASE_Y + h - 1;
      const fx = frontSide > 0 ? x1 : x0;
      const bx = frontSide > 0 ? x0 : x1;

      fillBoxSafe(store, x0, BASE_Y, z, x1, yTop, hz1, wall);
      fillBoxSafe(store, x0, BASE_Y, z, x1, BASE_Y + 2, hz1, BLOCK.GRANITE);
      fillBoxSafe(store, x0, yTop, z, x1, yTop, hz1, BLOCK.CONCRETE_DARK);
      for (let cz = z; cz <= hz1; cz++) {
        setSafe(store, fx, yTop, cz, trim);
        setSafe(store, fx, yTop + 1, cz, wall);
        setSafe(store, bx, yTop, cz, trim);
      }
      for (let y = BASE_Y + 3; y <= yTop - 1; y++) {
        if ((y - (BASE_Y + 3)) % 3 === 2) continue;
        for (let cz = z + 1; cz <= hz1 - 1; cz++) {
          setSafe(store, fx, y, cz, pickWindowBlock(rng, 0.36, 0.04));
          setSafe(store, bx, y, cz, pickWindowBlock(rng, 0.28, 0.04));
        }
      }
      const dz = z + 1;
      setSafe(store, fx, BASE_Y + 1, dz, BLOCK.WOOD_PLANKS);
      setSafe(store, fx, BASE_Y + 2, dz, BLOCK.WINDOW_LIT_WARM);
      setSafe(store, fx, BASE_Y + 1, Math.min(hz1, dz + 1), rng() < 0.55 ? BLOCK.WINDOW_LIT_WARM : BLOCK.WINDOW_DARK);
      if (rng() < 0.5) {
        const ax = frontSide > 0 ? fx + 1 : fx - 1;
        setSafe(store, ax, BASE_Y + 2, dz, rng() < 0.5 ? BLOCK.AWNING_GREEN : BLOCK.AWNING_RED);
      }
    }
  }
}

// ---------------------------------------------------------------------------
// LANDMARK 1: The Metropolitan Museum of Art (Museum Mile, x=263..284, z=112..166)
// ---------------------------------------------------------------------------

function buildMetMuseum(store, rng) {
  const x0 = 263, x1 = 284, z0 = 112, z1 = 166;
  const plazaY = GROUND_Y; // y = 14

  // Crisp monumental marble/granite Fifth Ave plaza floor
  for (let z = z0; z <= z1; z++) {
    for (let x = x0; x <= x1; x++) {
      const checker = ((x + z) & 3) === 0;
      setSafe(store, x, plazaY, z, checker ? BLOCK.MARBLE : BLOCK.SIDEWALK);
    }
  }

  // Twin glowing front fountains flanking the grand steps (z=118..126 & z=152..160)
  const buildFountain = (fz0, fz1) => {
    const fx0 = 263, fx1 = 268;
    const fcx = (fx0 + fx1) >> 1;
    const fcz = (fz0 + fz1) >> 1;
    fillBoxSafe(store, fx0, BASE_Y, fz0, fx1, BASE_Y, fz1, BLOCK.MARBLE);
    fillBoxSafe(store, fx0 + 1, BASE_Y, fz0 + 1, fx1 - 1, BASE_Y, fz1 - 1, BLOCK.WATER);
    // Glowing underwater rim accents
    setSafe(store, fx0 + 1, plazaY, fz0 + 1, BLOCK.LAMP_GLOW);
    setSafe(store, fx1 - 1, plazaY, fz0 + 1, BLOCK.LAMP_GLOW);
    setSafe(store, fx0 + 1, plazaY, fz1 - 1, BLOCK.LAMP_GLOW);
    setSafe(store, fx1 - 1, plazaY, fz1 - 1, BLOCK.LAMP_GLOW);
    // Central sculptural marble water jet
    setSafe(store, fcx, BASE_Y, fcz, BLOCK.MARBLE);
    setSafe(store, fcx, BASE_Y + 1, fcz, BLOCK.MARBLE);
    setSafe(store, fcx, BASE_Y + 2, fcz, BLOCK.WATER);
    setSafe(store, fcx, BASE_Y + 3, fcz, BLOCK.WATER);
    setSafe(store, fcx, BASE_Y + 1, fcz - 1, BLOCK.WATER);
    setSafe(store, fcx, BASE_Y + 1, fcz + 1, BLOCK.WATER);
    setSafe(store, fcx + 1, BASE_Y + 1, fcz, BLOCK.WATER);
    setSafe(store, fcx - 1, BASE_Y + 1, fcz, BLOCK.WATER);
    setSafe(store, fcx, BASE_Y, fcz - 1, BLOCK.LAMP_GLOW);
    setSafe(store, fcx, BASE_Y, fcz + 1, BLOCK.LAMP_GLOW);

    store.addLight({
      x: fcx + 0.5,
      y: BASE_Y + 2.5,
      z: fcz + 0.5,
      r: 1.0,
      g: 0.85,
      b: 0.62,
      intensity: 1.6,
      radius: 14,
      flicker: 0.08,
      police: false,
    });
  };
  buildFountain(117, 125);
  buildFountain(153, 161);

  // Ornamental plaza trees flanking extreme North & South corners
  plantTree(store, 265, 114, 5, BLOCK.OAK_LEAVES, BLOCK.OAK_LOG, rng);
  plantTree(store, 265, 164, 5, BLOCK.OAK_LEAVES, BLOCK.OAK_LOG, rng);
  buildLampPost(store, 264, 127);
  buildLampPost(store, 264, 151);

  // Cascading grand front marble steps (x=263..266, z=128..150, climbing BASE_Y..BASE_Y+3)
  for (let step = 0; step < 4; step++) {
    const sx = 263 + step;
    fillBoxSafe(store, sx, BASE_Y, 128, 267, BASE_Y + step, 150, BLOCK.MARBLE);
  }
  // Flanking low marble cheek-walls framing the steps
  fillBoxSafe(store, 263, BASE_Y, 127, 267, BASE_Y + 1, 127, BLOCK.LIMESTONE);
  fillBoxSafe(store, 263, BASE_Y, 151, 267, BASE_Y + 1, 151, BLOCK.LIMESTONE);
  fillBoxSafe(store, 266, BASE_Y + 2, 127, 267, BASE_Y + 3, 127, BLOCK.MARBLE);
  fillBoxSafe(store, 266, BASE_Y + 2, 151, 267, BASE_Y + 3, 151, BLOCK.MARBLE);
  setSafe(store, 266, BASE_Y + 4, 127, BLOCK.LAMP_GLOW);
  setSafe(store, 266, BASE_Y + 4, 151, BLOCK.LAMP_GLOW);

  // Main monumental Beaux-Arts building mass (x=269..284, z=113..165)
  const bx0 = 269, bx1 = 284, bz0 = 113, bz1 = 165;
  const podiumTop = BASE_Y + 3; // y = 18
  const corniceY = BASE_Y + 17; // y = 32
  const roofY = BASE_Y + 18; // y = 33

  // Raised rusticated granite/limestone podium
  fillBoxSafe(store, bx0, BASE_Y, bz0, bx1, podiumTop, bz1, BLOCK.LIMESTONE);
  fillBoxSafe(store, bx0, BASE_Y, bz0, bx1, BASE_Y + 1, bz1, BLOCK.GRANITE);

  // Upper limestone main block
  fillBoxSafe(store, bx0, podiumTop + 1, bz0, bx1, corniceY, bz1, BLOCK.LIMESTONE);
  // Warm interior Great Hall recessed behind front portico arches
  fillBoxSafe(store, bx0, podiumTop + 1, 129, bx0 + 2, corniceY - 4, 149, BLOCK.WINDOW_LIT_WARM);

  // Portico landing deck extending to x=267
  fillBoxSafe(store, 267, BASE_Y, 126, bx0, podiumTop, 152, BLOCK.MARBLE);

  // Three soaring grand arched entrance bays on West facade (facing Central Park)
  const archCenters = [132, 139, 146];
  for (const acz of archCenters) {
    // Deep recessed dark/warm arched portal
    for (let z = acz - 2; z <= acz + 2; z++) {
      for (let y = podiumTop + 1; y <= podiumTop + 9; y++) {
        setSafe(store, bx0, y, z, y <= podiumTop + 6 ? BLOCK.GLASS_DARK : BLOCK.WINDOW_LIT_WARM);
        setSafe(store, bx0 + 1, y, z, BLOCK.WINDOW_LIT_WARM);
      }
    }
    // Warm golden lobby doors
    for (let z = acz - 1; z <= acz + 1; z++) {
      setSafe(store, bx0, podiumTop + 1, z, BLOCK.WINDOW_LIT_WARM);
      setSafe(store, bx0, podiumTop + 2, z, BLOCK.WINDOW_LIT_WARM);
    }
    // Crisp limestone spandrel corners above the arch curve
    setSafe(store, bx0, podiumTop + 9, acz - 2, BLOCK.LIMESTONE);
    setSafe(store, bx0, podiumTop + 9, acz + 2, BLOCK.LIMESTONE);
    // Rounded arch crown carved into limestone surround
    store.fillArch(bx0, podiumTop + 7, acz, 2, 1, 1, 'z', BLOCK.MARBLE);
    // Gold crest keystone above each arch
    setSafe(store, bx0 - 1, podiumTop + 10, acz, BLOCK.GOLD_METAL);
  }

  // Colossal Corinthian-style paired marble columns across portico (x=267..268)
  const colPairsZ = [128, 129, 135, 136, 142, 143, 149, 150];
  for (const cz of colPairsZ) {
    for (let y = podiumTop + 1; y <= corniceY - 2; y++) {
      setSafe(store, 267, y, cz, BLOCK.MARBLE);
    }
    // Column plinth base & gilded Corinthian capital
    setSafe(store, 267, podiumTop + 1, cz, BLOCK.GRANITE);
    setSafe(store, 267, corniceY - 2, cz, BLOCK.GOLD_METAL);
    setSafe(store, 267, corniceY - 1, cz, BLOCK.MARBLE);
  }

  // Iconic red & gold Met exhibition banners hung between outer columns
  for (const bz of [132, 146]) {
    for (let y = podiumTop + 6; y <= podiumTop + 10; y++) {
      setSafe(store, 267, y, bz, y === podiumTop + 10 ? BLOCK.GOLD_METAL : BLOCK.AWNING_RED);
    }
  }

  // Projecting Beaux-Arts central entablature & cornice
  fillBoxSafe(store, 266, corniceY - 1, 126, bx1, corniceY, 152, BLOCK.MARBLE);
  fillBoxSafe(store, 266, corniceY + 1, 126, bx0 + 2, corniceY + 1, 152, BLOCK.LIMESTONE);

  // Ornate central stepped triangular pediment & attic crown above the 3 arches
  for (let layer = 0; layer < 5; layer++) {
    const zMin = 127 + layer * 2;
    const zMax = 151 - layer * 2;
    const py = roofY + layer;
    fillBoxSafe(store, 267, py, zMin, bx0 + 3, py, zMax, layer === 4 ? BLOCK.MARBLE : BLOCK.LIMESTONE);
    setSafe(store, 266, py, zMin, BLOCK.MARBLE);
    setSafe(store, 266, py, zMax, BLOCK.MARBLE);
  }
  // Golden sculptural medallions along the attic frieze
  for (let mz = 131; mz <= 147; mz += 4) {
    setSafe(store, 266, roofY, mz, BLOCK.GOLD_METAL);
  }

  // North & South gallery wings with tall arched Beaux-Arts niches & pilasters
  const wings = [
    [bz0, 125],
    [153, bz1],
  ];
  for (const [wz0, wz1] of wings) {
    for (let z = wz0 + 2; z <= wz1 - 2; z += 3) {
      // Recessed tall arched window bay
      for (let y = podiumTop + 2; y <= corniceY - 4; y++) {
        setSafe(store, bx0, y, z, y % 3 === 0 ? BLOCK.WINDOW_LIT_WARM : BLOCK.GLASS_DARK);
        setSafe(store, bx0, y, z + 1, y % 3 === 0 ? BLOCK.WINDOW_LIT_WARM : BLOCK.GLASS_DARK);
      }
      // Flanking marble pilasters
      for (let y = podiumTop + 1; y <= corniceY - 1; y++) {
        setSafe(store, bx0 - 1, y, z - 1, BLOCK.MARBLE);
      }
    }
    // Wing roof cornice & stone balustrade
    fillBoxSafe(store, bx0 - 1, corniceY, wz0, bx1, corniceY, wz1, BLOCK.MARBLE);
    for (let z = wz0; z <= wz1; z += 2) {
      setSafe(store, bx0 - 1, roofY, z, BLOCK.LIMESTONE);
    }
  }

  // East facade (rear gallery walls) & North/South end walls
  for (let z = bz0 + 3; z <= bz1 - 3; z += 4) {
    for (let y = podiumTop + 2; y <= corniceY - 4; y++) {
      setSafe(store, bx1, y, z, rng() < 0.3 ? BLOCK.WINDOW_LIT_WARM : BLOCK.GLASS_DARK);
      setSafe(store, bx1, y, z + 1, rng() < 0.3 ? BLOCK.WINDOW_LIT_WARM : BLOCK.GLASS_DARK);
    }
    for (let y = podiumTop + 1; y <= corniceY - 1; y++) {
      setSafe(store, bx1, y, z - 1, BLOCK.MARBLE);
    }
  }
  for (const ez of [bz0, bz1]) {
    for (let x = bx0 + 2; x <= bx1 - 2; x += 3) {
      for (let y = podiumTop + 2; y <= corniceY - 4; y++) {
        setSafe(store, x, y, ez, rng() < 0.35 ? BLOCK.WINDOW_LIT_WARM : BLOCK.GLASS_DARK);
      }
    }
  }

  // Iconic glass skylight atrium roofs on top of the Met
  fillBoxSafe(store, bx0 + 2, corniceY + 1, bz0 + 2, bx1 - 2, corniceY + 1, bz1 - 2, BLOCK.CONCRETE_DARK);
  const skylights = [
    [117, 127],
    [131, 147],
    [151, 161],
  ];
  for (const [sz0, sz1] of skylights) {
    for (let z = sz0; z <= sz1; z++) {
      for (let x = bx0 + 4; x <= bx1 - 4; x++) {
        const isFrame = x === bx0 + 4 || x === bx1 - 4 || z === sz0 || z === sz1 || ((z - sz0) % 4 === 0);
        setSafe(store, x, corniceY + 2, z, isFrame ? BLOCK.STEEL_DARK : BLOCK.GLASS_SKY);
        if (x >= bx0 + 5 && x <= bx1 - 5 && z > sz0 && z < sz1) {
          setSafe(store, x, corniceY + 3, z, isFrame ? BLOCK.STEEL_DARK : BLOCK.GLASS_CLEAR);
          setSafe(store, x, corniceY + 1, z, BLOCK.WINDOW_LIT_WARM);
        }
      }
    }
  }

  store.addLight({
    x: 268.5,
    y: podiumTop + 5,
    z: 139.5,
    r: 1.0,
    g: 0.84,
    b: 0.58,
    intensity: 2.2,
    radius: 22,
    flicker: 0,
    police: false,
  });
}

// ---------------------------------------------------------------------------
// LANDMARK 2: Solomon R. Guggenheim Museum (x=263..284, z=78..102)
// ---------------------------------------------------------------------------

function buildGuggenheim(store, rng) {
  const x0 = 263, x1 = 284, z0 = 78, z1 = 102;
  const cx = 273, cz = 90;

  // Clean pale concrete museum plaza
  fillBoxSafe(store, x0, GROUND_Y, z0, x1, GROUND_Y, z1, BLOCK.CONCRETE_LIGHT);
  // Subtle dark marble border edge along Fifth Ave
  for (let z = z0; z <= z1; z++) {
    setSafe(store, x0, GROUND_Y, z, BLOCK.MARBLE);
  }

  // Modernist limestone/concrete Thannhauser Annex tower (north-east flank)
  fillBoxSafe(store, 277, BASE_Y, 78, 284, BASE_Y + 21, 86, BLOCK.LIMESTONE);
  fillBoxSafe(store, 278, BASE_Y + 21, 79, 283, BASE_Y + 21, 85, BLOCK.CONCRETE_DARK);
  for (let y = BASE_Y + 3; y <= BASE_Y + 19; y += 3) {
    for (let x = 278; x <= 283; x++) {
      setSafe(store, x, y, 78, BLOCK.GLASS_DARK);
      setSafe(store, x, y, 86, BLOCK.GLASS_DARK);
    }
    for (let z = 79; z <= 85; z++) {
      setSafe(store, 284, y, z, y % 6 === 0 ? BLOCK.WINDOW_LIT_WARM : BLOCK.GLASS_DARK);
    }
  }

  // Iconic ground plinth & Fifth Ave horizontal cantilevered entrance canopy
  store.fillCylinder(cx, BASE_Y, cz, 6, 3, BLOCK.MARBLE, false);
  fillBoxSafe(store, 263, BASE_Y, 86, 269, BASE_Y + 2, 95, BLOCK.GLASS_DARK);
  fillBoxSafe(store, 263, BASE_Y + 3, 85, 269, BASE_Y + 3, 96, BLOCK.CONCRETE_LIGHT);
  // Warm inviting lobby glow visible behind curved entry doors
  fillBoxSafe(store, 264, BASE_Y, 88, 267, BASE_Y + 2, 93, BLOCK.WINDOW_LIT_WARM);

  // Spiraling inverted-ziggurat stepped white cylindrical rotunda!
  // 5 expanding cantilevered white rings with dark recessed ribbon windows beneath each lip
  const tiers = [
    { y0: BASE_Y + 3, h: 3, r: 6.4 },
    { y0: BASE_Y + 6, h: 3, r: 7.3 },
    { y0: BASE_Y + 9, h: 3, r: 8.2 },
    { y0: BASE_Y + 12, h: 3, r: 9.1 },
    { y0: BASE_Y + 15, h: 3, r: 10.0 },
  ];

  for (let i = 0; i < tiers.length; i++) {
    const t = tiers[i];
    const rOuter = t.r;
    const rWin = t.r - 0.85;
    const zMin = Math.max(z0, Math.floor(cz - rOuter - 1));
    const zMax = Math.min(z1, Math.ceil(cz + rOuter + 1));
    const xMin = Math.max(x0, Math.floor(cx - rOuter - 1));
    const xMax = Math.min(x1, Math.ceil(cx + rOuter + 1));

    for (let z = zMin; z <= zMax; z++) {
      for (let x = xMin; x <= xMax; x++) {
        const dx = x - cx;
        const dz = z - cz;
        const dist = Math.hypot(dx, dz);
        const angle = Math.atan2(dz, dx); // -PI..PI for subtle spiral modulation!
        const spiralBump = (angle + Math.PI) / (2 * Math.PI) * 0.55;

        // Bottom recessed ribbon window ring
        if (dist <= rWin + spiralBump && dist >= rWin - 1.3) {
          const isLit = (Math.floor((angle + 4) * 5 + i) % 3) === 0;
          setSafe(store, x, t.y0, z, isLit ? BLOCK.WINDOW_LIT_WARM : BLOCK.GLASS_DARK);
        }
        // Solid bright white curved parapet walls above the ribbon window
        if (dist <= rOuter && dist >= rOuter - 2.0) {
          const wallMat = (i % 2 === 0) ? BLOCK.CONCRETE_LIGHT : BLOCK.MARBLE;
          for (let y = t.y0 + 1; y < t.y0 + t.h; y++) {
            setSafe(store, x, y, z, wallMat);
          }
        }
        // Inner curved gallery floor fill (leaving hollow atrium center open for skylight glow!)
        if (dist < rOuter - 2.0 && dist > 3.6) {
          setSafe(store, x, t.y0 + 1, z, BLOCK.CONCRETE_LIGHT);
        }
      }
    }
  }

  // Crowning parapet lip around the top rotunda drum
  const topY = BASE_Y + 18;
  for (let z = z0; z <= z1; z++) {
    for (let x = x0; x <= x1; x++) {
      const dist = Math.hypot(x - cx, z - cz);
      if (dist <= 10.2 && dist >= 7.6) {
        setSafe(store, x, topY, z, BLOCK.MARBLE);
        if (dist >= 9.0) setSafe(store, x, topY + 1, z, BLOCK.CONCRETE_LIGHT);
      } else if (dist < 7.6 && dist >= 6.4) {
        setSafe(store, x, topY, z, BLOCK.CONCRETE_LIGHT);
      }
    }
  }

  // Iconic sunlit ribbed dome skylight crowning the atrium!
  for (let z = cz - 7; z <= cz + 7; z++) {
    for (let x = cx - 7; x <= cx + 7; x++) {
      const dx = x - cx;
      const dz = z - cz;
      const dist = Math.hypot(dx, dz);
      if (dist > 6.8) continue;
      const domeH = Math.round(Math.sqrt(Math.max(0, 6.8 * 6.8 - dist * dist)) * 0.42);
      const angle = Math.atan2(dz, dx);
      // 12 crisp white radial concrete skylight ribs
      const rib = Math.abs(Math.sin(angle * 6)) < 0.19 || dist < 1.2;
      setSafe(store, x, topY + domeH, z, rib ? BLOCK.MARBLE : BLOCK.GLASS_SKY);
      if (dist < 5.0 && domeH > 0) {
        setSafe(store, x, topY - 1, z, BLOCK.WINDOW_LIT_WARM);
      }
    }
  }
  setSafe(store, cx, topY + 2, cz, BLOCK.LAMP_GLOW);

  // Subtle green museum-plaza corner trees
  plantTree(store, 265, 80, 5, BLOCK.OAK_LEAVES, BLOCK.BIRCH_LOG, rng);
  plantTree(store, 265, 100, 5, BLOCK.CHERRY_LEAVES, BLOCK.BIRCH_LOG, rng);
  buildLampPost(store, 264, 84);
  buildLampPost(store, 264, 97);

  store.addLight({
    x: cx + 0.5,
    y: topY + 1.5,
    z: cz + 0.5,
    r: 1.0,
    g: 0.92,
    b: 0.72,
    intensity: 1.9,
    radius: 18,
    flicker: 0,
    police: false,
  });
}

// ---------------------------------------------------------------------------
// LANDMARK 3A: The San Remo / Eldorado Twin Towers (x=103..120, z=148..172)
// ---------------------------------------------------------------------------

function buildSanRemoEldorado(store, rng) {
  const x0 = 103, x1 = 120, z0 = 148, z1 = 172;
  const baseH = 22; // y = 15..36
  const baseTop = BASE_Y + baseH - 1;

  // Grand limestone & terracotta Art Deco base overlooking Central Park (+X)
  fillBoxSafe(store, x0, BASE_Y, z0, x1, baseTop, z1, BLOCK.LIMESTONE);
  fillBoxSafe(store, x0, BASE_Y, z0, x1, BASE_Y + 4, z1, BLOCK.GRANITE);
  fillBoxSafe(store, x0, BASE_Y + 5, z0, x1, BASE_Y + 5, z1, BLOCK.TERRACOTTA);
  fillBoxSafe(store, x0 + 1, baseTop, z0 + 1, x1 - 1, baseTop, z1 - 1, BLOCK.CONCRETE_DARK);

  // Ornamental belt courses & terracotta Art Deco pilasters facing Central Park
  for (const by of [BASE_Y + 11, BASE_Y + 17, baseTop]) {
    for (let x = x0; x <= x1; x++) {
      setSafe(store, x, by, z0, BLOCK.TERRACOTTA);
      setSafe(store, x, by, z1, BLOCK.TERRACOTTA);
    }
    for (let z = z0; z <= z1; z++) {
      setSafe(store, x0, by, z, BLOCK.TERRACOTTA);
      setSafe(store, x1, by, z, BLOCK.TERRACOTTA);
    }
  }

  // Grand recessed Central Park West lobby arcade (East face x=120)
  for (let z = 157; z <= 163; z++) {
    setSafe(store, x1, BASE_Y, z, z === 160 ? BLOCK.WINDOW_LIT_WARM : BLOCK.GLASS_DARK);
    setSafe(store, x1, BASE_Y + 1, z, BLOCK.WINDOW_LIT_WARM);
    setSafe(store, x1, BASE_Y + 2, z, BLOCK.GOLD_METAL);
    setSafe(store, x1, BASE_Y + 3, z, BLOCK.WINDOW_LIT_WARM);
  }
  // Ornate entrance marquee
  fillBoxSafe(store, x1, BASE_Y + 3, 158, x1 + 1, BASE_Y + 3, 162, BLOCK.AWNING_GREEN);
  setSafe(store, x1, BASE_Y + 1, 156, BLOCK.LAMP_GLOW);
  setSafe(store, x1, BASE_Y + 1, 164, BLOCK.LAMP_GLOW);

  // Base window grid
  for (let y = BASE_Y + 6; y <= baseTop - 1; y++) {
    if ((y - (BASE_Y + 6)) % 3 === 2) continue;
    for (let z = z0 + 1; z <= z1 - 1; z++) {
      if ((z - z0) % 2 === 1) {
        setSafe(store, x1, y, z, pickWindowBlock(rng, 0.36, 0.08));
        setSafe(store, x0, y, z, pickWindowBlock(rng, 0.28, 0.06));
      }
    }
    for (let x = x0 + 1; x <= x1 - 1; x++) {
      if ((x - x0) % 2 === 1) {
        setSafe(store, x, y, z0, pickWindowBlock(rng, 0.30, 0.06));
        setSafe(store, x, y, z1, pickWindowBlock(rng, 0.30, 0.06));
      }
    }
  }

  // Rooftop garden terrace between the twin towers
  buildRooftopGarden(store, x0 + 1, baseTop + 1, 156, x1 - 1, 164, rng);

  // TWIN ICONIC TOWERS (North z=148..155, South z=165..172) soaring to height ~58 (y=73)!
  // dramatic 9-block sky gap right between them so sunrise blazes through!
  const buildTwinTower = (tz0, tz1) => {
    const tx0 = 109, tx1 = 119;
    const midTop = BASE_Y + 42; // y = 57
    const upperTop = BASE_Y + 51; // y = 66
    const tcx = (tx0 + tx1) >> 1;
    const tcz = (tz0 + tz1) >> 1;

    // Lower tower shaft
    fillBoxSafe(store, tx0, baseTop + 1, tz0, tx1, midTop, tz1, BLOCK.LIMESTONE);
    // Vertical terracotta corner accents
    for (let y = baseTop + 1; y <= midTop; y++) {
      setSafe(store, tx0, y, tz0, BLOCK.TERRACOTTA);
      setSafe(store, tx1, y, tz0, BLOCK.TERRACOTTA);
      setSafe(store, tx0, y, tz1, BLOCK.TERRACOTTA);
      setSafe(store, tx1, y, tz1, BLOCK.TERRACOTTA);
    }
    // Windows on tower shaft
    for (let y = baseTop + 2; y <= midTop - 1; y++) {
      if ((y - baseTop) % 3 === 0) continue;
      for (let z = tz0 + 1; z <= tz1 - 1; z += 2) {
        setSafe(store, tx1, y, z, pickWindowBlock(rng, 0.38, 0.08));
        setSafe(store, tx0, y, z, pickWindowBlock(rng, 0.32, 0.06));
      }
      for (let x = tx0 + 1; x <= tx1 - 1; x += 2) {
        setSafe(store, x, y, tz0, pickWindowBlock(rng, 0.34, 0.06));
        setSafe(store, x, y, tz1, pickWindowBlock(rng, 0.34, 0.06));
      }
    }

    // Setback Art Deco stepped crown tier
    fillBoxSafe(store, tx0 + 1, midTop + 1, tz0 + 1, tx1 - 1, upperTop, tz1 - 1, BLOCK.LIMESTONE);
    fillBoxSafe(store, tx0, midTop, tz0, tx1, midTop, tz1, BLOCK.MARBLE);
    for (let y = midTop + 2; y <= upperTop - 1; y += 2) {
      for (let z = tz0 + 2; z <= tz1 - 2; z++) {
        setSafe(store, tx1 - 1, y, z, BLOCK.WINDOW_LIT_WARM);
        setSafe(store, tx0 + 1, y, z, BLOCK.WINDOW_LIT_WARM);
      }
      for (let x = tx0 + 2; x <= tx1 - 2; x++) {
        setSafe(store, x, y, tz0 + 1, BLOCK.WINDOW_LIT_WARM);
        setSafe(store, x, y, tz1 - 1, BLOCK.WINDOW_LIT_WARM);
      }
    }
    fillBoxSafe(store, tx0 + 1, upperTop, tz0 + 1, tx1 - 1, upperTop, tz1 - 1, BLOCK.TERRACOTTA);

    // Classical Corinthian-style tempietto lantern cupola + oxidized copper dome + gold finial!
    const cBase = upperTop + 1;
    fillBoxSafe(store, tcx - 2, cBase, tcz - 2, tcx + 2, cBase, tcz + 2, BLOCK.MARBLE);
    // Corner marble columns & glowing inner lantern
    for (let y = cBase + 1; y <= cBase + 4; y++) {
      setSafe(store, tcx - 2, y, tcz - 2, BLOCK.MARBLE);
      setSafe(store, tcx + 2, y, tcz - 2, BLOCK.MARBLE);
      setSafe(store, tcx - 2, y, tcz + 2, BLOCK.MARBLE);
      setSafe(store, tcx + 2, y, tcz + 2, BLOCK.MARBLE);
      setSafe(store, tcx, y, tcz, BLOCK.LAMP_GLOW);
    }
    // Copper patina dome
    fillBoxSafe(store, tcx - 2, cBase + 5, tcz - 2, tcx + 2, cBase + 5, tcz + 2, BLOCK.COPPER_PATINA);
    fillBoxSafe(store, tcx - 1, cBase + 6, tcz - 1, tcx + 1, cBase + 6, tcz + 1, BLOCK.COPPER_PATINA);
    setSafe(store, tcx, cBase + 7, tcz, BLOCK.COPPER_PATINA);
    // Gilded finial spire & warm beacon
    setSafe(store, tcx, cBase + 8, tcz, BLOCK.GOLD_METAL);
    setSafe(store, tcx, cBase + 9, tcz, BLOCK.GOLD_METAL);
    setSafe(store, tcx, cBase + 10, tcz, BLOCK.LAMP_GLOW);

    store.addLight({
      x: tcx + 0.5,
      y: cBase + 3.0,
      z: tcz + 0.5,
      r: 1.0,
      g: 0.78,
      b: 0.44,
      intensity: 2.0,
      radius: 22,
      flicker: 0,
      police: false,
    });
  };

  buildTwinTower(148, 155);
  buildTwinTower(165, 172);
}

// ---------------------------------------------------------------------------
// LANDMARK 3B: The Dakota (x=103..120, z=176..196)
// ---------------------------------------------------------------------------

function buildTheDakota(store, rng) {
  const x0 = 103, x1 = 120, z0 = 176, z1 = 196;
  const h = 17; // ornate chateau height y=15..31
  const wallTop = BASE_Y + h - 1; // y = 31

  // Build hollow German Renaissance Revival chateau mass around classic inner courtyard!
  fillBoxSafe(store, x0, BASE_Y, z0, x1, wallTop, z1, BLOCK.SANDSTONE);
  // Carve inner courtyard (open to sky)
  fillBoxSafe(store, 108, BASE_Y, 182, 115, wallTop + 2, 190, BLOCK.AIR);
  fillBoxSafe(store, 108, GROUND_Y, 182, 115, GROUND_Y, 190, BLOCK.COBBLESTONE);
  // Courtyard centerpiece tiny fountain & warm sconce glow
  setSafe(store, 111, BASE_Y, 186, BLOCK.MARBLE);
  setSafe(store, 112, BASE_Y, 186, BLOCK.WATER);
  setSafe(store, 111, BASE_Y + 1, 186, BLOCK.LAMP_GLOW);

  // Ground-floor rusticated granite/terracotta plinth
  for (let z = z0; z <= z1; z++) {
    for (let x = x0; x <= x1; x++) {
      if (x >= 108 && x <= 115 && z >= 182 && z <= 190) continue;
      setSafe(store, x, BASE_Y, z, BLOCK.GRANITE);
      setSafe(store, x, BASE_Y + 1, z, BLOCK.GRANITE);
      setSafe(store, x, BASE_Y + 2, z, BLOCK.TERRACOTTA);
    }
  }

  // Ornate terracotta stringcourses
  for (const by of [BASE_Y + 7, BASE_Y + 12, wallTop]) {
    for (let x = x0; x <= x1; x++) {
      setSafe(store, x, by, z0, BLOCK.TERRACOTTA);
      setSafe(store, x, by, z1, BLOCK.TERRACOTTA);
    }
    for (let z = z0; z <= z1; z++) {
      setSafe(store, x0, by, z, BLOCK.TERRACOTTA);
      setSafe(store, x1, by, z, BLOCK.TERRACOTTA);
    }
  }

  // Iconic grand arched porte-cochère entry tunnel facing Central Park (x=115..120, z=184..188)
  fillBoxSafe(store, 115, BASE_Y, 184, 120, BASE_Y + 4, 188, BLOCK.AIR);
  fillBoxSafe(store, 115, GROUND_Y, 184, 120, GROUND_Y, 188, BLOCK.COBBLESTONE);
  store.fillArch(120, BASE_Y + 3, 186, 2, 1, 1, 'z', BLOCK.TERRACOTTA);
  setSafe(store, 120, BASE_Y + 2, 183, BLOCK.LAMP_GLOW);
  setSafe(store, 120, BASE_Y + 2, 189, BLOCK.LAMP_GLOW);

  // Exterior & interior courtyard tall framed windows
  for (let y = BASE_Y + 3; y <= wallTop - 1; y++) {
    if ((y - (BASE_Y + 3)) % 3 === 2) continue;
    for (let z = z0 + 1; z <= z1 - 1; z += 2) {
      if (!(z >= 184 && z <= 188 && y <= BASE_Y + 5)) {
        setSafe(store, x1, y, z, pickWindowBlock(rng, 0.36, 0.05));
      }
      setSafe(store, x0, y, z, pickWindowBlock(rng, 0.30, 0.05));
    }
    for (let x = x0 + 1; x <= x1 - 1; x += 2) {
      setSafe(store, x, y, z0, pickWindowBlock(rng, 0.30, 0.05));
      setSafe(store, x, y, z1, pickWindowBlock(rng, 0.30, 0.05));
    }
    // Courtyard inner windows
    for (let z = 183; z <= 189; z += 2) {
      setSafe(store, 107, y, z, pickWindowBlock(rng, 0.42, 0.04));
      setSafe(store, 116, y, z, pickWindowBlock(rng, 0.42, 0.04));
    }
  }

  // Steep iconic oxidized green-copper mansard roof (BLOCK.COPPER_PATINA)
  for (let tier = 0; tier < 4; tier++) {
    const ry = wallTop + 1 + tier;
    for (let x = x0 + tier; x <= x1 - tier; x++) {
      setSafe(store, x, ry, z0 + tier, BLOCK.COPPER_PATINA);
      setSafe(store, x, ry, z1 - tier, BLOCK.COPPER_PATINA);
    }
    for (let z = z0 + tier; z <= z1 - tier; z++) {
      setSafe(store, x0 + tier, ry, z, BLOCK.COPPER_PATINA);
      setSafe(store, x1 - tier, ry, z, BLOCK.COPPER_PATINA);
    }
    // Fill flat upper deck behind outer ring so it looks solid from above
    if (tier === 3) {
      for (let z = z0 + 3; z <= z1 - 3; z++) {
        for (let x = x0 + 3; x <= x1 - 3; x++) {
          if (x >= 108 && x <= 115 && z >= 182 && z <= 190) continue;
          setSafe(store, x, ry, z, BLOCK.CONCRETE_DARK);
        }
      }
    }
  }

  // Ornate stepped chateau gables & dormers rising along East & West rooflines!
  const buildGableZ = (gx, gcz) => {
    for (let gy = 0; gy < 5; gy++) {
      const span = Math.max(0, 2 - Math.floor(gy / 2));
      for (let z = gcz - span; z <= gcz + span; z++) {
        setSafe(store, gx, wallTop + 1 + gy, z, gy === 4 ? BLOCK.COPPER_PATINA : BLOCK.SANDSTONE);
      }
    }
    setSafe(store, gx, wallTop + 2, gcz, BLOCK.WINDOW_LIT_WARM);
    setSafe(store, gx, wallTop + 3, gcz, BLOCK.WINDOW_LIT_WARM);
    setSafe(store, gx, wallTop + 5, gcz, BLOCK.GOLD_METAL);
  };
  for (const gz of [179, 186, 193]) {
    buildGableZ(x1, gz);
    buildGableZ(x0, gz);
  }
  const buildGableX = (gcx, gz) => {
    for (let gy = 0; gy < 4; gy++) {
      const span = Math.max(0, 2 - Math.floor(gy / 2));
      for (let x = gcx - span; x <= gcx + span; x++) {
        setSafe(store, x, wallTop + 1 + gy, gz, gy === 3 ? BLOCK.COPPER_PATINA : BLOCK.SANDSTONE);
      }
    }
    setSafe(store, gcx, wallTop + 2, gz, BLOCK.WINDOW_LIT_WARM);
  };
  buildGableX(108, z0);
  buildGableX(115, z0);
  buildGableX(108, z1);
  buildGableX(115, z1);

  // Corner spire turrets in verdigris copper
  for (const [tx, tz] of [[x0, z0], [x1, z0], [x0, z1], [x1, z1]]) {
    for (let y = wallTop + 1; y <= wallTop + 7; y++) {
      setSafe(store, tx, y, tz, y <= wallTop + 3 ? BLOCK.SANDSTONE : BLOCK.COPPER_PATINA);
    }
    setSafe(store, tx, wallTop + 8, tz, BLOCK.GOLD_METAL);
  }

  // Tall Victorian sandstone brick chimneys
  for (const [cx, cz] of [[105, 182], [118, 179], [118, 193]]) {
    fillBoxSafe(store, cx, wallTop + 4, cz, cx, wallTop + 8, cz, BLOCK.SANDSTONE);
  }

  store.addLight({
    x: 119.5,
    y: BASE_Y + 2.5,
    z: 186.5,
    r: 1.0,
    g: 0.80,
    b: 0.48,
    intensity: 1.8,
    radius: 14,
    flicker: 0.05,
    police: false,
  });
}

// ---------------------------------------------------------------------------
// LANDMARK 4: American Museum of Natural History (x=103..120, z=96..136)
// ---------------------------------------------------------------------------

function buildNaturalHistoryMuseum(store, rng) {
  const x0 = 103, x1 = 120, z0 = 96, z1 = 136;

  // Welcoming stone plaza surface
  fillBoxSafe(store, x0, GROUND_Y, z0, x1, GROUND_Y, z1, BLOCK.GRANITE);

  // Main Romanesque Revival red-granite & terracotta museum mass
  const mx0 = 103, mx1 = 117, mz0 = 97, mz1 = 135;
  const wallTop = BASE_Y + 15; // y = 30
  fillBoxSafe(store, mx0, BASE_Y, mz0, mx1, wallTop, mz1, BLOCK.GRANITE);
  fillBoxSafe(store, mx0, BASE_Y, mz0, mx1, BASE_Y + 2, mz1, BLOCK.RED_BRICK);
  // Limestone belt courses
  for (const by of [BASE_Y + 3, BASE_Y + 10, wallTop]) {
    for (let z = mz0; z <= mz1; z++) {
      setSafe(store, mx0, by, z, BLOCK.LIMESTONE);
      setSafe(store, mx1, by, z, BLOCK.LIMESTONE);
    }
    for (let x = mx0; x <= mx1; x++) {
      setSafe(store, x, by, mz0, BLOCK.LIMESTONE);
      setSafe(store, x, by, mz1, BLOCK.LIMESTONE);
    }
  }

  // Grand central Teddy Roosevelt Memorial entrance pavilion (East face, z=108..124)
  const px0 = 115, px1 = 119, pz0 = 108, pz1 = 124;
  fillBoxSafe(store, px0, BASE_Y, pz0, px1, wallTop + 3, pz1, BLOCK.LIMESTONE);
  // Wide front approach steps (x=119..120)
  fillBoxSafe(store, 118, BASE_Y, pz0 + 2, 120, BASE_Y, pz1 - 2, BLOCK.MARBLE);
  fillBoxSafe(store, 118, BASE_Y + 1, pz0 + 2, 119, BASE_Y + 1, pz1 - 2, BLOCK.MARBLE);

  // Towering tripartite Romanesque arched entrance colonnade
  for (const acz of [112, 116, 120]) {
    for (let y = BASE_Y + 2; y <= BASE_Y + 11; y++) {
      setSafe(store, px1, y, acz - 1, BLOCK.GLASS_DARK);
      setSafe(store, px1, y, acz, y <= BASE_Y + 6 ? BLOCK.WINDOW_LIT_WARM : BLOCK.GLASS_DARK);
      setSafe(store, px1, y, acz + 1, BLOCK.GLASS_DARK);
      setSafe(store, px1 - 1, y, acz, BLOCK.WINDOW_LIT_WARM);
    }
    store.fillArch(px1, BASE_Y + 9, acz, 1, 1, 1, 'z', BLOCK.MARBLE);
  }
  // Ionic/limestone colossal flanking piers
  for (const cz of [109, 110, 114, 118, 122, 123]) {
    for (let y = BASE_Y + 2; y <= wallTop + 2; y++) {
      setSafe(store, px1, y, cz, BLOCK.MARBLE);
    }
  }
  // Copper-trimmed monumental pediment attic over central pavilion
  fillBoxSafe(store, px0, wallTop + 4, pz0, px1, wallTop + 4, pz1, BLOCK.COPPER_PATINA);
  fillBoxSafe(store, px0 + 1, wallTop + 5, pz0 + 2, px1 - 1, wallTop + 5, pz1 - 2, BLOCK.LIMESTONE);

  // Flanking museum wings with Romanesque arched gallery windows
  for (let z = mz0 + 2; z <= mz1 - 2; z += 3) {
    if (z >= pz0 && z <= pz1) continue;
    for (let y = BASE_Y + 5; y <= wallTop - 3; y++) {
      if (y === BASE_Y + 10) continue;
      setSafe(store, mx1, y, z, rng() < 0.35 ? BLOCK.WINDOW_LIT_WARM : BLOCK.GLASS_DARK);
      setSafe(store, mx1, y, z + 1, rng() < 0.35 ? BLOCK.WINDOW_LIT_WARM : BLOCK.GLASS_DARK);
    }
    // Red-terracotta accent arch headers
    setSafe(store, mx1, BASE_Y + 9, z, BLOCK.TERRACOTTA);
    setSafe(store, mx1, BASE_Y + 9, z + 1, BLOCK.TERRACOTTA);
  }
  // Rear (West) windows
  for (let z = mz0 + 2; z <= mz1 - 2; z += 3) {
    for (let y = BASE_Y + 5; y <= wallTop - 3; y++) {
      if (y === BASE_Y + 10) continue;
      setSafe(store, mx0, y, z, rng() < 0.25 ? BLOCK.WINDOW_LIT_WARM : BLOCK.GLASS_DARK);
    }
  }

  // Stepped verdigris copper-patina pitched roof along the museum wings
  for (let step = 0; step < 3; step++) {
    const ry = wallTop + 1 + step;
    for (let z = mz0; z <= mz1; z++) {
      setSafe(store, mx0 + step, ry, z, BLOCK.COPPER_PATINA);
      setSafe(store, mx1 - step, ry, z, BLOCK.COPPER_PATINA);
    }
    for (let x = mx0 + step; x <= mx1 - step; x++) {
      setSafe(store, x, ry, mz0 + step, BLOCK.COPPER_PATINA);
      setSafe(store, x, ry, mz1 - step, BLOCK.COPPER_PATINA);
    }
  }
  fillBoxSafe(store, mx0 + 3, wallTop + 3, mz0 + 3, mx1 - 3, wallTop + 3, mz1 - 3, BLOCK.CONCRETE_DARK);

  // Corner Romanesque round turrets capped with conical copper patina roofs!
  for (const [tx, tz] of [[mx0 + 1, mz0 + 1], [mx1 - 1, mz0 + 1], [mx0 + 1, mz1 - 1], [mx1 - 1, mz1 - 1]]) {
    store.fillCylinder(tx, BASE_Y, tz, 2, wallTop - BASE_Y + 3, BLOCK.RED_BRICK, false);
    store.fillCylinder(tx, wallTop + 3, tz, 2, 2, BLOCK.LIMESTONE, false);
    store.fillCylinder(tx, wallTop + 5, tz, 2, 2, BLOCK.COPPER_PATINA, false);
    store.fillCylinder(tx, wallTop + 7, tz, 1, 2, BLOCK.COPPER_PATINA, false);
    setSafe(store, tx, wallTop + 9, tz, BLOCK.GOLD_METAL);
  }

  // Hayden Planetarium subtle glass skylight dome on the roof behind the main hall!
  const dcx = 109, dcz = 116;
  for (let dz = -4; dz <= 4; dz++) {
    for (let dx = -4; dx <= 4; dx++) {
      const dist = Math.hypot(dx, dz);
      if (dist > 4.2) continue;
      const dh = Math.round(Math.sqrt(Math.max(0, 4.2 * 4.2 - dist * dist)) * 0.9);
      setSafe(store, dcx + dx, wallTop + 3 + dh, dcz + dz, dist > 3.2 ? BLOCK.STEEL_DARK : BLOCK.GLASS_SKY);
    }
  }

  // Plaza flank trees & glowing bronze lamps
  plantTree(store, 119, 100, 5, BLOCK.OAK_LEAVES, BLOCK.OAK_LOG, rng);
  plantTree(store, 119, 132, 5, BLOCK.AUTUMN_LEAVES_GOLD, BLOCK.OAK_LOG, rng);
  buildLampPost(store, 119, 106);
  buildLampPost(store, 119, 126);

  store.addLight({
    x: 119.5,
    y: BASE_Y + 5.5,
    z: 116.5,
    r: 1.0,
    g: 0.82,
    b: 0.56,
    intensity: 2.0,
    radius: 20,
    flicker: 0,
    police: false,
  });
}

// ---------------------------------------------------------------------------
// Beresford-style Tri-Tower CPW Pre-War (x=103..120, z=59..87)
// ---------------------------------------------------------------------------

function buildBeresfordInspired(store, rng) {
  const x0 = 103, x1 = 120, z0 = 59, z1 = 87;
  const pal = FACADE_PALETTES[1]; // terracotta + limestone
  buildPrewarBuilding(store, x0, z0, x1, z1, 24, pal, rng, {
    frontAxis: 'x',
    frontSide: 1,
    hasSetback: false,
    hasWaterTower: true,
    warmProb: 0.34,
  });
  const topY = BASE_Y + 24;
  // Iconic three octagonal corner turrets with copper patina domes overlooking Central Park!
  const turrets = [
    [117, 62],
    [117, 84],
    [106, 73],
  ];
  for (const [cx, cz] of turrets) {
    store.fillCylinder(cx, topY, cz, 2, 10, BLOCK.TERRACOTTA, false);
    for (let y = topY + 2; y <= topY + 8; y += 2) {
      setSafe(store, cx + 2, y, cz, BLOCK.WINDOW_LIT_WARM);
      setSafe(store, cx - 2, y, cz, BLOCK.WINDOW_LIT_WARM);
      setSafe(store, cx, y, cz + 2, BLOCK.WINDOW_LIT_WARM);
      setSafe(store, cx, y, cz - 2, BLOCK.WINDOW_LIT_WARM);
    }
    store.fillCylinder(cx, topY + 10, cz, 2, 2, BLOCK.COPPER_PATINA, false);
    store.fillCylinder(cx, topY + 12, cz, 1, 2, BLOCK.COPPER_PATINA, false);
    setSafe(store, cx, topY + 14, cz, BLOCK.GOLD_METAL);
    setSafe(store, cx, topY + 15, cz, BLOCK.LAMP_GLOW);
  }
}

// ---------------------------------------------------------------------------
// Generic Block Filler (varied pre-war apartments & brownstone infill)
// ---------------------------------------------------------------------------

function fillResidentialBlock(store, x0, z0, x1, z1, rng, opts = {}) {
  const minH = opts.minH ?? 14;
  const maxH = opts.maxH ?? 42;
  const frontAxis = opts.frontAxis ?? 'x';
  const frontSide = opts.frontSide ?? 1;
  const allowBrownstones = opts.allowBrownstones ?? false;

  const spanZ = z1 - z0 + 1;
  let z = z0;
  while (z <= z1) {
    const remaining = z1 - z + 1;
    let lotD;
    if (remaining < 16) lotD = remaining;
    else lotD = Math.min(remaining, 10 + Math.floor(rng() * 8));
    if (remaining - lotD < 7 && remaining - lotD > 0) lotD = remaining;

    const lz1 = z + lotD - 1;
    if (allowBrownstones && lotD >= 10 && rng() < 0.30) {
      buildBrownstoneRow(store, x0, z, x1, lz1, 'z', frontSide, rng, { stoops: false });
    } else {
      const h = minH + Math.floor(rng() * (maxH - minH + 1));
      const pal = FACADE_PALETTES[Math.floor(rng() * FACADE_PALETTES.length)];
      buildPrewarBuilding(store, x0, z, x1, lz1, h, pal, rng, {
        frontAxis,
        frontSide,
        warmProb: 0.24 + rng() * 0.10,
      });
    }
    // Leave 0..1 block breathing gap occasionally between tall buildings
    z = lz1 + (spanZ > 22 && z + lotD + 1 <= z1 && rng() < 0.35 ? 2 : 1);
  }
}

// ---------------------------------------------------------------------------
// District Builders
// ---------------------------------------------------------------------------

function buildRiversidePark(store, rng) {
  // Lush western green edge x=64..67, z=2..19 and z=25..223
  const ranges = [
    [2, 19],
    [25, 223],
  ];
  for (const [zStart, zEnd] of ranges) {
    for (let z = zStart; z <= zEnd; z++) {
      // Grass turf strip
      for (let x = 64; x <= 67; x++) {
        setSafe(store, x, GROUND_Y, z, rng() < 0.15 ? BLOCK.GRASS_FLOWER : BLOCK.GRASS);
      }
      // Stone low waterfront parapet wall along Hudson seawall edge
      if (z % 4 !== 0) {
        setSafe(store, 64, BASE_Y, z, BLOCK.GRANITE);
      } else {
        setSafe(store, 64, BASE_Y, z, BLOCK.LIMESTONE);
      }
    }
    // Cluster lush park trees, benches, and warm lamps
    let z = zStart + 2;
    while (z <= zEnd - 2) {
      const tx = 65 + (rng() < 0.55 ? 1 : 0);
      const height = 4 + Math.floor(rng() * 4);
      const trunk = rng() < 0.25 ? BLOCK.BIRCH_LOG : BLOCK.OAK_LOG;
      plantTree(store, tx, z, height, pickLeaf(rng, true), trunk, rng);
      if (rng() < 0.35 && z + 4 <= zEnd - 2) buildBench(store, 67, z + 3, true);
      if (z % 24 === 2) buildLampPost(store, 67, z + 2);
      z += 5 + Math.floor(rng() * 4);
    }
  }
}

function buildPocketPlaza(store, x0, z0, x1, z1, rng) {
  fillBoxSafe(store, x0, GROUND_Y, z0, x1, GROUND_Y, z1, BLOCK.SIDEWALK);
  const midX = (x0 + x1) >> 1;
  const midZ = (z0 + z1) >> 1;
  fillBoxSafe(store, midX - 2, GROUND_Y, midZ - 1, midX + 2, GROUND_Y, midZ + 1, BLOCK.GRASS);
  plantTree(store, x0 + 2, midZ, 5, pickLeaf(rng, true), BLOCK.OAK_LOG, rng);
  plantTree(store, x1 - 2, midZ, 5, pickLeaf(rng, true), BLOCK.BIRCH_LOG, rng);
  buildLampPost(store, midX, z0 + 1);
  buildLampPost(store, midX, z1 - 1);
  buildBench(store, midX - 1, midZ, false);
}

function buildUpperWestSide(store, rng) {
  // 1) Riverside Park waterfront strip (x=64..67)
  buildRiversidePark(store, rng);

  // 2) West Side Avenue / Amsterdam residential blocks (x=75..94)
  // Cleanly split around cross-street corridors z=56..58, 88..90, 120..122, 152..154, 184..186
  const westBlocks = [
    [26, 55, 16, 36],
    [59, 87, 18, 42],
    [91, 119, 16, 38],
    [123, 151, 20, 44],
    [155, 183, 18, 42],
    [187, 222, 22, 46],
  ];
  for (const [z0, z1, minH, maxH] of westBlocks) {
    fillResidentialBlock(store, 75, z0, 94, z1, rng, {
      minH,
      maxH,
      frontAxis: 'x',
      frontSide: 1,
      allowBrownstones: true,
    });
  }

  // 3) Central Park West Corridor (x=103..120)
  // z=26..55: Upper CPW Pre-War Luxury Apartments overlooking Harlem Meer
  fillResidentialBlock(store, 103, 26, 120, 55, rng, {
    minH: 20,
    maxH: 38,
    frontAxis: 'x',
    frontSide: 1,
  });

  // z=59..87: Beresford-inspired tri-tower CPW landmark
  buildBeresfordInspired(store, rng);

  // z=91..95: Small landscaped museum approach plaza
  buildPocketPlaza(store, 103, 91, 120, 95, rng);

  // z=96..136: LANDMARK 4 — American Museum of Natural History
  buildNaturalHistoryMuseum(store, rng);

  // z=137..147: Classic UWS brownstone row facing Central Park
  buildBrownstoneRow(store, 103, 137, 120, 147, 'z', 1, rng, { stoops: false });

  // z=148..172: LANDMARK 3A — The San Remo / Eldorado Twin Towers
  buildSanRemoEldorado(store, rng);

  // z=173..175: Open West 72nd St light corridor!

  // z=176..196: LANDMARK 3B — The Dakota
  buildTheDakota(store, rng);

  // z=197..222: CPW South pre-war limestone towers
  fillResidentialBlock(store, 103, 197, 120, 222, rng, {
    minH: 28,
    maxH: 46,
    frontAxis: 'x',
    frontSide: 1,
  });
}

function buildUpperEastSide(store, rng) {
  // 1) Fifth Avenue / Museum Mile (x=263..284) — front facades face West (-X) onto Central Park!
  // z=26..55: North Fifth Ave pre-wars & limestone residences
  fillResidentialBlock(store, 263, 26, 284, 55, rng, {
    minH: 18,
    maxH: 36,
    frontAxis: 'x',
    frontSide: -1,
  });

  // z=59..77: Carnegie Hill brick/limestone mansions & apartments
  fillResidentialBlock(store, 263, 59, 284, 77, rng, {
    minH: 14,
    maxH: 28,
    frontAxis: 'x',
    frontSide: -1,
    allowBrownstones: true,
  });

  // z=78..102: LANDMARK 2 — Solomon R. Guggenheim Museum
  buildGuggenheim(store, rng);

  // z=103..111: Museum Mile pocket plaza leading gracefully into the Met
  buildPocketPlaza(store, 263, 103, 284, 111, rng);

  // z=112..166: LANDMARK 1 — The Metropolitan Museum of Art
  buildMetMuseum(store, rng);

  // z=167..183: Museum Mile Gold Coast limestone apartments
  fillResidentialBlock(store, 263, 167, 284, 183, rng, {
    minH: 22,
    maxH: 38,
    frontAxis: 'x',
    frontSide: -1,
  });

  // z=184..186: Open East 68th St sunrise light-ray corridor!

  // z=187..222: Fifth Ave Gold Coast grand luxury towers stepping toward 59th St
  fillResidentialBlock(store, 263, 187, 284, 222, rng, {
    minH: 30,
    maxH: 46,
    frontAxis: 'x',
    frontSide: -1,
  });

  // 2) Park Ave / Lexington / York Ave blocks (x=293..310)
  // Cleanly split around ALL cross-street corridors so sunrise rays slice cleanly into Central Park!
  const eastBlocks = [
    [26, 55, 16, 34],
    [59, 87, 16, 32],
    [91, 119, 14, 30],
    [123, 151, 14, 28],
    [155, 183, 18, 34],
    [187, 222, 24, 42],
  ];
  for (const [z0, z1, minH, maxH] of eastBlocks) {
    fillResidentialBlock(store, 293, z0, 310, z1, rng, {
      minH,
      maxH,
      frontAxis: 'x',
      frontSide: -1,
      allowBrownstones: z0 <= 123,
    });
  }

  // 3) Subtle East River green promenade trees along x=318..319 (non-road strip)
  for (let z = 28; z <= 220; z += 11) {
    if (z % 22 === 6) {
      setSafe(store, 319, GROUND_Y, z, BLOCK.GRASS);
      plantTree(store, 319, z, 4 + Math.floor(rng() * 3), pickLeaf(rng, true), BLOCK.OAK_LOG, rng);
    } else {
      buildLampPost(store, 319, z);
    }
  }
}

// Columbia-style classical limestone hall with columned portico & copper dome
function buildColumbiaStyleHall(store, x0, z0, x1, z1, rng) {
  const topY = BASE_Y + 13;
  fillBoxSafe(store, x0, BASE_Y, z0, x1, topY, z1, BLOCK.LIMESTONE);
  fillBoxSafe(store, x0, BASE_Y, z0, x1, BASE_Y + 2, z1, BLOCK.GRANITE);
  fillBoxSafe(store, x0, topY, z0, x1, topY, z1, BLOCK.MARBLE);

  // Classical South colonnade portico facing Central Park North (z=z1)
  const midX = (x0 + x1) >> 1;
  for (let x = midX - 4; x <= midX + 4; x += 2) {
    for (let y = BASE_Y + 1; y <= topY - 1; y++) {
      setSafe(store, x, y, z1, BLOCK.MARBLE);
    }
  }
  fillBoxSafe(store, midX - 5, BASE_Y + 1, z1 - 1, midX + 5, BASE_Y + 8, z1 - 1, BLOCK.WINDOW_LIT_WARM);
  // Windows on wings & north facade
  for (let x = x0 + 1; x <= x1 - 1; x += 2) {
    for (let y = BASE_Y + 4; y <= topY - 2; y += 3) {
      if (Math.abs(x - midX) > 5) {
        setSafe(store, x, y, z1, pickWindowBlock(rng, 0.35, 0.05));
      }
      setSafe(store, x, y, z0, pickWindowBlock(rng, 0.25, 0.05));
    }
  }
  // Iconic copper dome crowning the rotunda
  const dcz = (z0 + z1) >> 1;
  store.fillCylinder(midX, topY + 1, dcz, 4, 2, BLOCK.LIMESTONE, false);
  for (let dz = -4; dz <= 4; dz++) {
    for (let dx = -4; dx <= 4; dx++) {
      const dist = Math.hypot(dx, dz);
      if (dist > 4.1) continue;
      const dh = Math.round(Math.sqrt(Math.max(0, 4.1 * 4.1 - dist * dist)) * 0.9);
      setSafe(store, midX + dx, topY + 3 + dh, dcz + dz, BLOCK.COPPER_PATINA);
    }
  }
  setSafe(store, midX, topY + 7, dcz, BLOCK.GOLD_METAL);
}

function buildHarlemNorthEdge(store, rng, roadChecker) {
  // Valid non-avenue x spans between z=2..19 (avoiding all avenues with 1-block sidewalks)
  const segments = [
    { x0: 75, x1: 94, kind: 'columbia' },
    { x0: 103, x1: 120, kind: 'brownstone' },
    { x0: 129, x1: 156, kind: 'brownstone' },
    { x0: 165, x1: 188, kind: 'jazz' },
    { x0: 197, x1: 254, kind: 'mixed-park-north' },
    { x0: 263, x1: 284, kind: 'brick' },
    { x0: 293, x1: 310, kind: 'brick' },
  ];

  for (const seg of segments) {
    // Double-check against actual imported avenue ranges
    let safeX0 = seg.x0;
    let safeX1 = seg.x1;
    while (safeX0 <= safeX1 && roadChecker.isRoadX(safeX0)) safeX0++;
    while (safeX1 >= safeX0 && roadChecker.isRoadX(safeX1)) safeX1--;
    if (safeX1 - safeX0 < 6) continue;

    if (seg.kind === 'columbia') {
      buildColumbiaStyleHall(store, safeX0, 4, safeX1, 17, rng);
    } else if (seg.kind === 'brownstone') {
      // Classic Harlem brownstone row with stoops facing south toward 110th St!
      buildBrownstoneRow(store, safeX0, 3, safeX1, 16, 'x', 1, rng, { stoops: true });
    } else if (seg.kind === 'jazz') {
      const pal = FACADE_PALETTES[2]; // red brick + limestone
      buildPrewarBuilding(store, safeX0, 3, safeX1, 17, 18, pal, rng, {
        frontAxis: 'z',
        frontSide: 1,
        hasSetback: false,
        hasAwning: true,
        warmProb: 0.42,
      });
      // Subtle warm vintage marquee accent (Harlem Renaissance homage!)
      const mx = (safeX0 + safeX1) >> 1;
      for (let x = mx - 3; x <= mx + 3; x++) {
        setSafe(store, x, BASE_Y + 3, 18, (x & 1) === 0 ? BLOCK.NEON_GOLD : BLOCK.NEON_RED);
      }
      store.addLight({
        x: mx + 0.5,
        y: BASE_Y + 3.0,
        z: 18.5,
        r: 1.0,
        g: 0.68,
        b: 0.34,
        intensity: 1.6,
        radius: 14,
        flicker: 0.06,
        police: false,
      });
    } else if (seg.kind === 'mixed-park-north') {
      buildBrownstoneRow(store, safeX0, 3, safeX0 + 18, 16, 'x', 1, rng, { stoops: true });
      buildColumbiaStyleHall(store, safeX0 + 20, 4, safeX0 + 36, 17, rng);
      buildPrewarBuilding(store, safeX0 + 38, 3, safeX1, 17, 22, FACADE_PALETTES[1], rng, {
        frontAxis: 'z',
        frontSide: 1,
        hasSetback: true,
      });
    } else {
      const pal = FACADE_PALETTES[Math.floor(rng() * 3) + 1];
      buildPrewarBuilding(store, safeX0, 3, safeX1, 17, 16 + Math.floor(rng() * 14), pal, rng, {
        frontAxis: 'z',
        frontSide: 1,
      });
    }
  }
}

// ---------------------------------------------------------------------------
// Public Entry Point
// ---------------------------------------------------------------------------

export function buildUptown(store) {
  const rng = mulberry32(0x1007_2026);
  const roadChecker = makeRoadChecker();
  activeRoadChecker = roadChecker;
  try {
    buildUpperWestSide(store, rng);
    buildUpperEastSide(store, rng);
    buildHarlemNorthEdge(store, rng, roadChecker);
  } finally {
    activeRoadChecker = null;
  }

  // Register iconic landmark coordinates if store.landmarks exists
  if (store.landmarks && typeof store.landmarks === 'object') {
    store.landmarks.metMuseum = { x: 274, y: BASE_Y + 12, z: 139 };
    store.landmarks.guggenheim = { x: 273, y: BASE_Y + 18, z: 90 };
    store.landmarks.sanRemo = { x: 114, y: BASE_Y + 55, z: 160 };
    store.landmarks.theDakota = { x: 112, y: BASE_Y + 16, z: 186 };
    store.landmarks.amnh = { x: 112, y: BASE_Y + 12, z: 116 };
  }
}
