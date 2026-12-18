// Manhattan V2: Massive Twin-Peak Skyline, 3 East River Bridges, Expanded Grand Central
// and 100% COLLISION-FREE Open-Portal Underground Subway System!
import {
  SIDEWALK_Y, SUBWAY_FLOOR_Y, SUBWAY_CEIL_Y, LANDMARKS, SUBWAY,
  AVENUES_X, STREETS_Z,
} from './config.js';
import { B } from './blocks.js';
import { hash2i } from './noise.js';

function rectOverlap(x0, z0, x1, z1, r) {
  return x0 <= r.x1 && x1 >= r.x0 && z0 <= r.z1 && z1 >= r.z0;
}

const RESERVED = [
  { x0: 184, z0: 48,  x1: 284, z1: 186 }, // Central Park
  { x0: 168, z0: 216, x1: 208, z1: 260 }, // Times Square
  { x0: 214, z0: 216, x1: 250, z1: 258 }, // Rockefeller
  { x0: 248, z0: 242, x1: 296, z1: 284 }, // Grand Central Terminal
  { x0: 296, z0: 240, x1: 316, z1: 260 }, // Chrysler
  { x0: 210, z0: 260, x1: 240, z1: 288 }, // Empire State
  { x0: 200, z0: 310, x1: 224, z1: 336 }, // Flatiron
  { x0: 192, z0: 338, x1: 230, z1: 370 }, // Washington Square
  { x0: 174, z0: 384, x1: 212, z1: 430 }, // One WTC + Pools + Oculus
  { x0: 234, z0: 404, x1: 254, z1: 424 }, // NYSE
  { x0: 140, z0: 432, x1: 326, z1: 454 }, // South Ring Road & Battery Park
];

export function buildCitySkyline(world, rng) {
  // Dense authentic Manhattan grid: 8 avenues x 11 crosstown streets = ~80+ city blocks, ~200+ sculpted towers!
  for (let ai = 0; ai < AVENUES_X.length - 1; ai++) {
    const bx0 = AVENUES_X[ai] + 4;
    const bx1 = AVENUES_X[ai + 1] - 4;
    if (bx1 - bx0 < 8) continue;

    // Upper West & Upper East Side flanking Central Park (Z = 46..182)
    for (let z = 46; z < 182; z += 18) {
      const bz0 = z;
      const bz1 = Math.min(180, z + 14);
      if (rectOverlap(bx0, bz0, bx1, bz1, RESERVED[0])) continue;
      if (!world.getManhattanMask(bx0, bz0) || !world.getManhattanMask(bx1, bz1)) continue;
      const mat = rng() < 0.44 ? B.APT_RED : rng() < 0.72 ? B.APT_BROWN : B.APT_CREAM;
      const h = 18 + Math.floor(rng() * 24);
      buildHollowTower(world, bx0, bz0, bx1, bz1, h, mat, B.TERRACOTTA_CREAM, 'prewar', rng);
    }

    // Billionaires' Row slender supertalls hugging Central Park South (Z=194..210)
    if (bx0 >= 184 && bx1 <= 290) {
      const h = 76 + Math.floor(rng() * 44);
      buildHollowTower(world, bx0 + 2, 194, bx1 - 2, 208, h, rng() > 0.4 ? B.GLASS_SILVER : B.GLASS_BLUE, B.CHRYSLER_STEEL, 'modern', rng);
    }

    // Midtown, Chelsea/SoHo/Village & Financial District city blocks!
    for (let si = 1; si < STREETS_Z.length - 1; si++) {
      const bz0 = STREETS_Z[si] + 4;
      const bz1 = STREETS_Z[si + 1] - 4;
      if (bz1 - bz0 < 8) continue;

      const splits = rng() < 0.56 && (bx1 - bx0 >= 14)
        ? [[bx0, Math.floor((bx0 + bx1) / 2) - 1], [Math.floor((bx0 + bx1) / 2) + 1, bx1]]
        : [[bx0, bx1]];

      for (const [lx0, lx1] of splits) {
        if (!world.getManhattanMask(lx0, bz0) || !world.getManhattanMask(lx1, bz1)) continue;
        if (RESERVED.some((r) => rectOverlap(lx0, bz0, lx1, bz1, r))) continue;
        // Double-check NO road voxel overlaps this lot!
        let hitsRoad = false;
        for (let z = bz0; z <= bz1 && !hitsRoad; z += 4) {
          for (let x = lx0; x <= lx1; x += 4) {
            if (world.isRoad(x, z)) { hitsRoad = true; break; }
          }
        }
        if (hitsRoad) continue;

        const isMidtown = bz0 < 300;
        const isFiDi = bz0 >= 364;
        const isVillage = bz0 >= 300 && bz0 < 364;
        let h, style, wall, trim;
        if (isMidtown) {
          h = 34 + Math.floor(rng() * 58);
          style = rng() < 0.58 ? 'modern' : 'artdeco';
          wall = [B.GLASS_BLUE, B.GLASS_TEAL, B.GLASS_SLATE, B.GLASS_BRONZE, B.GLASS_SILVER, B.EMPIRE_WALL, B.APT_CREAM][Math.floor(rng() * 7)];
          trim = style === 'modern' ? B.STEEL_BEAM : B.LIMESTONE_FLUTED;
        } else if (isFiDi) {
          h = 44 + Math.floor(rng() * 62);
          style = rng() < 0.58 ? 'modern' : 'artdeco';
          wall = [B.GLASS_SLATE, B.GLASS_BLUE, B.GLASS_BRONZE, B.EMPIRE_WALL, B.APT_CREAM, B.GLASS_SILVER][Math.floor(rng() * 6)];
          trim = B.GRANITE_ARCH;
        } else if (isVillage) {
          h = 12 + Math.floor(rng() * 18); // Authentic mid-rise valley between Midtown & Downtown peaks!
          style = 'prewar';
          wall = [B.SOHO_IRON, B.APT_RED, B.APT_BROWN, B.APT_CREAM, B.APT_DARK][Math.floor(rng() * 5)];
          trim = B.BRICK_DARK;
        } else {
          h = 16 + Math.floor(rng() * 20);
          style = 'prewar';
          wall = B.APT_BROWN;
          trim = B.BROWNSTONE;
        }
        buildHollowTower(world, lx0, bz0, lx1, bz1, h, wall, trim, style, rng);
      }
    }
  }
}

// Hollow shell skyscrapers: identical exterior + FASTER generation & half the RAM/voxel count!
function buildHollowTower(world, x0, z0, x1, z1, height, wall, trim, style, rng) {
  const baseY = SIDEWALK_Y + 1;
  world.boxShell(x0, baseY, z0, x1, baseY + 2, z1, B.SHOP_FRONT);

  const setback1 = Math.floor(height * 0.56);
  const setback2 = Math.floor(height * 0.80);
  const tier1Top = style === 'prewar' ? height : setback1;

  world.boxShell(x0, baseY + 3, z0, x1, baseY + tier1Top, z1, wall);
  for (const cx of [x0, x1]) for (const cz of [z0, z1]) world.fill(cx, baseY, cz, cx, baseY + tier1Top, cz, trim);
  world.boxShell(x0, baseY + tier1Top, z0, x1, baseY + tier1Top, z1, trim);
  world.fill(x0, baseY + tier1Top, z0, x1, baseY + tier1Top, z1, B.ROOF_TAR);

  let topY = baseY + tier1Top;
  let tx0 = x0, tz0 = z0, tx1 = x1, tz1 = z1;

  if (style !== 'prewar' && x1 - x0 >= 6 && z1 - z0 >= 6) {
    tx0 = x0 + 1; tz0 = z0 + 1; tx1 = x1 - 1; tz1 = z1 - 1;
    world.boxShell(tx0, topY + 1, tz0, tx1, baseY + setback2, tz1, wall);
    topY = baseY + setback2;
    world.fill(tx0, topY, tz0, tx1, topY, tz1, B.ROOF_TAR);
    if (tx1 - tx0 >= 4 && tz1 - tz0 >= 4) {
      tx0 += 1; tz0 += 1; tx1 -= 1; tz1 -= 1;
      world.boxShell(tx0, topY + 1, tz0, tx1, baseY + height, tz1, wall);
      topY = baseY + height;
      world.boxShell(tx0, topY, tz0, tx1, topY, tz1, style === 'artdeco' ? B.COPPER_PATINA : trim);
    }
  }

  world.fill(tx0, topY, tz0, tx1, topY, tz1, rng() < 0.22 ? B.ROOF_GARDEN : B.ROOF_TAR);
  world.boxShell(tx0, topY + 1, tz0, tx1, topY + 1, tz1, trim);

  const mx = Math.floor((tx0 + tx1) / 2);
  const mz = Math.floor((tz0 + tz1) / 2);
  if (style === 'prewar' && rng() < 0.55) {
    world.set(mx - 1, topY + 1, mz - 1, B.STEEL_BEAM);
    world.set(mx + 1, topY + 1, mz + 1, B.STEEL_BEAM);
    world.fill(mx - 1, topY + 2, mz - 1, mx + 1, topY + 4, mz + 1, B.WATER_TOWER);
    world.set(mx, topY + 5, mz, B.WOOD_DARK);
  } else if (style === 'modern' && rng() < 0.48 && height > 52) {
    world.boxShell(tx0, topY + 1, tz0, tx1, topY + 1, tz1, B.OFFICE_LIT);
    world.fill(mx, topY + 1, mz, mx, topY + 10, mz, B.STEEL_BEAM);
    world.set(mx, topY + 11, mz, rng() < 0.5 ? B.NEON_RED : B.NEON_CYAN);
  } else if (style === 'artdeco' && rng() < 0.55) {
    world.fill(mx - 1, topY + 1, mz - 1, mx + 1, topY + 5, mz + 1, B.LIMESTONE_FLUTED);
    world.fill(mx, topY + 6, mz, mx, topY + 12, mz, B.BRASS);
    world.set(mx, topY + 13, mz, B.NEON_GOLD);
  } else if (tx1 - tx0 >= 3 && tz1 - tz0 >= 3) {
    world.fill(mx, topY + 1, mz, mx + 1, topY + 2, mz + 1, B.STEEL_BEAM);
  }

  for (let y = baseY + 5; y < topY - 2; y += 4) {
    if (hash2i(x0, y, z0) > 0.78) {
      const wx = x0 + 1 + Math.floor(hash2i(y, x1, z0) * Math.max(1, x1 - x0 - 1));
      if (world.get(wx, y, z0) === wall) world.set(wx, y, z0, rng() > 0.45 ? B.OFFICE_LIT : B.WARM_LIT);
      if (world.get(wx, y, z1) === wall) world.set(wx, y, z1, rng() > 0.45 ? B.OFFICE_LIT : B.WARM_LIT);
    }
  }
}

export function buildLandmarksAndSubway(world, rng) {
  buildGrandCentral(world);
  buildChrysler(world);
  buildEmpireState(world);
  buildTimesSquare(world, rng);
  buildRockefeller(world);
  buildFlatiron(world);
  buildWashingtonSquare(world);
  buildOneWTCAndMemorial(world, rng);
  buildNYSE(world);
  buildEastRiverBridges(world);
  buildStatueOfLiberty(world);
  buildSubwaySystem(world); // Built cleanly last with GUARANTEED open continuous tunnel bores!
}

function buildGrandCentral(world) {
  const { x0, x1, z0, z1, floorY, ceilY } = LANDMARKS.grandCentral; // 250..294, 244..282
  const midX = Math.floor((x0 + x1) / 2); // 272
  const midZ = Math.floor((z0 + z1) / 2); // 263

  world.fill(x0, SIDEWALK_Y, z0, x1, floorY - 1, z1, B.MARBLE_WALL);
  world.fill(x0, floorY, z0, x1, ceilY + 5, z1, B.AIR);
  world.fill(x0, floorY - 1, z0, x1, floorY - 1, z1, B.MARBLE_FLOOR);
  for (let x = x0 + 2; x <= x1 - 2; x++) {
    world.set(x, floorY - 1, z0 + 3, B.MARBLE_CHECKER);
    world.set(x, floorY - 1, z1 - 3, B.MARBLE_CHECKER);
  }

  world.boxShell(x0, floorY, z0, x1, floorY + 14, z1, B.LIMESTONE);
  for (let x = x0 + 1; x <= x1 - 1; x += 6) {
    world.fill(x, floorY, z1, x, floorY + 14, z1, B.LIMESTONE_FLUTED);
    world.fill(x + 1, floorY, z1, x + 1, floorY + 14, z1, B.LIMESTONE_FLUTED);
    world.fill(x, floorY, z0, x, floorY + 14, z0, B.LIMESTONE_FLUTED);
  }
  world.boxShell(x0 - 1, floorY + 15, z0 - 1, x1 + 1, floorY + 15, z1 + 1, B.BRASS);
  world.boxShell(x0, floorY + 16, z0, x1, floorY + 17, z1, B.COPPER_PATINA);
  world.fill(midX - 5, floorY + 15, z1, midX + 5, floorY + 19, z1 + 1, B.LIMESTONE_FLUTED);
  world.fill(midX - 3, floorY + 20, z1, midX + 3, floorY + 21, z1 + 1, B.LIMESTONE);
  world.fill(midX - 1, floorY + 16, z1 + 1, midX + 1, floorY + 18, z1 + 1, B.GC_CLOCK);
  world.set(midX, floorY + 22, z1 + 1, B.GOLD_TRIM);

  // Turquoise Celestial Barrel Vault with Golden Zodiac Arcs!
  for (let x = x0; x <= x1; x++) {
    const t = (x - midX) / ((x1 - x0) / 2);
    const vy = floorY + 14 + Math.round(Math.sqrt(Math.max(0, 1 - t * t)) * 10);
    for (let z = z0; z <= z1; z++) {
      world.set(x, vy, z, (z % 8 === 0) ? B.GOLD_TRIM : B.GC_VAULT);
      world.set(x, vy + 1, z, B.COPPER_PATINA);
    }
  }
  for (let x = x0 + 1; x < x1; x++) {
    const t = (x - midX) / ((x1 - x0) / 2);
    const vy = floorY + 14 + Math.round(Math.sqrt(Math.max(0, 1 - t * t)) * 10);
    for (let y = floorY + 14; y < vy; y++) {
      world.set(x, y, z0, B.MARBLE_WALL);
      world.set(x, y, z1, B.MARBLE_WALL);
    }
  }

  // Triple Arched Windows on East & West Walls
  for (const wx of [x0, x1]) {
    for (const wz of [z0 + 9, midZ, z1 - 9]) {
      world.fill(wx, floorY + 3, wz - 3, wx, floorY + 12, wz + 3, B.GC_WINDOW);
      world.fill(wx, floorY + 13, wz - 2, wx, floorY + 13, wz + 2, B.GC_WINDOW);
      world.fill(wx, floorY + 14, wz - 1, wx, floorY + 14, wz + 1, B.GC_WINDOW);
    }
  }
  // Monumental triple south arch portals (camera flies straight in!)
  for (const ex of [midX - 11, midX, midX + 11]) {
    world.fill(ex - 3, floorY, z1, ex + 3, floorY + 8, z1, B.AIR);
    world.fill(ex - 2, floorY + 9, z1, ex + 2, floorY + 9, z1, B.AIR);
    world.set(ex - 3, floorY + 7, z1 - 1, B.LANTERN);
    world.set(ex + 3, floorY + 7, z1 - 1, B.LANTERN);
  }
  world.fill(midX - 4, floorY, z0, midX + 4, floorY + 7, z0, B.AIR);
  world.fill(midX - 14, floorY - 1, z1 + 1, midX + 14, floorY - 1, z1 + 2, B.MARBLE_FLOOR);

  // Brass Information Booth & Iconic Four-Faced Opal Clock
  world.fill(midX - 2, floorY, midZ - 2, midX + 2, floorY, midZ + 2, B.BRASS);
  world.set(midX - 2, floorY, midZ - 2, B.AIR); world.set(midX + 2, floorY, midZ - 2, B.AIR);
  world.set(midX - 2, floorY, midZ + 2, B.AIR); world.set(midX + 2, floorY, midZ + 2, B.AIR);
  world.fill(midX - 1, floorY + 1, midZ - 1, midX + 1, floorY + 1, midZ + 1, B.TICKET_BOOTH);
  world.fill(midX, floorY + 2, midZ, midX, floorY + 3, midZ, B.BRASS);
  world.set(midX, floorY + 4, midZ, B.GC_CLOCK);
  world.set(midX, floorY + 5, midZ, B.GOLD_TRIM);

  // Balconies & Marble Staircases
  world.fill(x0 + 1, floorY + 5, z0 + 1, x0 + 5, floorY + 5, z1 - 1, B.MARBLE_FLOOR);
  world.fill(x1 - 5, floorY + 5, z0 + 1, x1 - 1, floorY + 5, z1 - 1, B.MARBLE_FLOOR);
  world.fill(x0 + 5, floorY + 6, z0 + 1, x0 + 5, floorY + 6, z1 - 1, B.BRASS);
  world.fill(x1 - 5, floorY + 6, z0 + 1, x1 - 5, floorY + 6, z1 - 1, B.BRASS);
  for (let s = 0; s < 5; s++) {
    world.fill(x0 + 6 + s, floorY + 4 - s, midZ - 2, x0 + 6 + s, floorY + 4 - s, midZ + 2, B.MARBLE_FLOOR);
    world.fill(x1 - 6 - s, floorY + 4 - s, midZ - 2, x1 - 6 - s, floorY + 4 - s, midZ + 2, B.MARBLE_FLOOR);
  }
  world.fill(midX - 8, floorY + 2, z0 + 1, midX - 4, floorY + 4, z0 + 1, B.GC_DEPARTURE);
  world.fill(midX + 4, floorY + 2, z0 + 1, midX + 8, floorY + 4, z0 + 1, B.GC_DEPARTURE);

  // Brass Chandeliers
  for (const cz of [z0 + 9, midZ, z1 - 9]) {
    for (const cx of [x0 + 9, x1 - 9]) {
      world.fill(cx, floorY + 10, cz, cx, floorY + 18, cz, B.BRASS);
      world.set(cx, floorY + 9, cz, B.GLOWSTONE);
      world.set(cx - 1, floorY + 10, cz, B.LANTERN);
      world.set(cx + 1, floorY + 10, cz, B.LANTERN);
      world.set(cx, floorY + 10, cz - 1, B.LANTERN);
      world.set(cx, floorY + 10, cz + 1, B.LANTERN);
    }
  }

  // Grand Subway Descent Stairwell down into Grand Central–42 St (east platform X=278..284!)
  world.fill(278, SUBWAY_FLOOR_Y + 1, 268, 284, floorY, 276, B.AIR);
  world.boxShell(277, SUBWAY_FLOOR_Y, 267, 285, floorY, 277, B.SUBWAY_TILE_GREEN);
  world.fill(278, floorY - 1, 268, 284, floorY - 1, 276, B.AIR);
  for (let s = 0; s < 12; s++) {
    world.fill(279, floorY - 1 - s, 275 - Math.floor(s * 0.62), 283, floorY - 1 - s, 275 - Math.floor(s * 0.62), B.MARBLE_FLOOR);
  }
  world.fill(278, floorY, 276, 284, floorY + 1, 276, B.AIR);
  world.fill(278, floorY + 2, 276, 284, floorY + 2, 276, B.SIGNAL_GREEN);
}

function buildChrysler(world) {
  // Strictly clear of Lexington Ave (304 -> road 302..306) and FDR (322 -> 320..324)!
  const cx = 313, cz = 250, y0 = SIDEWALK_Y + 1;
  world.boxShell(cx - 5, y0, cz - 7, cx + 5, y0 + 28, cz + 7, B.APT_CREAM);
  world.boxShell(cx - 5, y0 + 28, cz - 7, cx + 5, y0 + 28, cz + 7, B.LIMESTONE_FLUTED);
  world.boxShell(cx - 4, y0 + 29, cz - 5, cx + 4, y0 + 66, cz + 5, B.LIMESTONE);
  for (const dx of [-4, 4]) for (const dz of [-5, 5]) world.set(cx + dx, y0 + 67, cz + dz, B.CHRYSLER_STEEL);
  const tiers = [{ r: 4, h: 5 }, { r: 3, h: 5 }, { r: 3, h: 4 }, { r: 2, h: 5 }, { r: 2, h: 4 }, { r: 1, h: 6 }];
  let cy = y0 + 67;
  for (const { r, h } of tiers) {
    world.fill(cx - r, cy, cz - r, cx + r, cy + h - 1, cz + r, B.CHRYSLER_STEEL);
    for (let d = -r + 1; d <= r - 1; d++) {
      world.set(cx + d, cy + Math.floor(h / 2), cz - r, B.CHRYSLER_WIN);
      world.set(cx + d, cy + Math.floor(h / 2), cz + r, B.CHRYSLER_WIN);
      world.set(cx - r, cy + Math.floor(h / 2), cz + d, B.CHRYSLER_WIN);
      world.set(cx + r, cy + Math.floor(h / 2), cz + d, B.CHRYSLER_WIN);
    }
    cy += h;
  }
  world.fill(cx, cy, cz, cx, cy + 18, cz, B.CHRYSLER_STEEL);
  world.set(cx, cy + 19, cz, B.NEON_WHITE);
}

function buildEmpireState(world) {
  const cx = LANDMARKS.empireState.x, cz = LANDMARKS.empireState.z, y0 = SIDEWALK_Y + 1;
  world.boxShell(cx - 11, y0, cz - 9, cx + 11, y0 + 12, cz + 9, B.LIMESTONE_FLUTED);
  world.boxShell(cx - 9, y0 + 13, cz - 8, cx + 9, y0 + 24, cz + 8, B.EMPIRE_WALL);
  world.boxShell(cx - 7, y0 + 25, cz - 6, cx + 7, y0 + 78, cz + 6, B.EMPIRE_WALL);
  for (const dx of [-7, 0, 7]) {
    world.fill(cx + dx, y0 + 25, cz - 6, cx + dx, y0 + 80, cz - 6, B.LIMESTONE);
    world.fill(cx + dx, y0 + 25, cz + 6, cx + dx, y0 + 80, cz + 6, B.LIMESTONE);
  }
  world.boxShell(cx - 5, y0 + 79, cz - 4, cx + 5, y0 + 96, cz + 4, B.EMPIRE_WALL);
  world.boxShell(cx - 4, y0 + 97, cz - 3, cx + 4, y0 + 106, cz + 3, B.LIMESTONE_FLUTED);
  world.boxShell(cx - 4, y0 + 105, cz - 3, cx + 4, y0 + 105, cz + 3, B.NEON_WHITE);
  world.fill(cx - 3, y0 + 107, cz - 3, cx + 3, y0 + 114, cz + 3, B.CHRYSLER_STEEL);
  world.boxShell(cx - 3, y0 + 113, cz - 3, cx + 3, y0 + 113, cz + 3, B.NEON_GOLD);
  world.fill(cx - 2, y0 + 115, cz - 2, cx + 2, y0 + 121, cz + 2, B.CHRYSLER_STEEL);
  world.fill(cx, y0 + 122, cz, cx, y0 + 136, cz, B.STEEL_BEAM);
  world.set(cx, y0 + 133, cz, B.NEON_WHITE);
  world.set(cx, y0 + 137, cz, B.NEON_RED);
}

function buildTimesSquare(world, rng) {
  const neons = [B.NEON_CYAN, B.NEON_MAGENTA, B.NEON_GOLD, B.NEON_RED, B.NEON_BLUE, B.NEON_WHITE];
  const towers = [
    [172, 220, 180, 232, 46],
    [196, 220, 206, 234, 52],
    [172, 242, 180, 256, 42],
    [196, 242, 206, 256, 48],
  ];
  for (const [x0, z0, x1, z1, h] of towers) {
    world.boxShell(x0, SIDEWALK_Y + 1, z0, x1, SIDEWALK_Y + h, z1, B.GLASS_SLATE);
    const faceX = x0 < 188 ? x1 : x0;
    for (let y = SIDEWALK_Y + 3; y <= SIDEWALK_Y + 26; y += 3) {
      world.fill(faceX, y, z0 + 1, faceX, y + 2, z1 - 1, neons[Math.floor(rng() * neons.length)]);
      world.fill(x0 + 1, y, z1, x1 - 1, y + 2, z1, neons[Math.floor(rng() * neons.length)]);
    }
  }
  for (let s = 0; s < 6; s++) world.fill(186, SIDEWALK_Y + s, 222 + s, 190, SIDEWALK_Y + s, 222 + s, B.NEON_RED);
}

function buildRockefeller(world) {
  // Strictly inside block 216..232 (between Ave 212 & Ave 236, north of 262!)
  const cx = 224, cz = 226, y0 = SIDEWALK_Y + 1;
  world.boxShell(cx - 7, y0, cz - 7, cx + 7, y0 + 62, cz + 7, B.LIMESTONE_FLUTED);
  world.boxShell(cx - 7, y0 + 20, cz - 5, cx + 7, y0 + 50, cz + 5, B.APT_CREAM);
  world.boxShell(cx - 7, y0 + 42, cz - 3, cx + 7, y0 + 68, cz + 3, B.LIMESTONE);
  world.boxShell(cx - 7, y0 + 68, cz - 3, cx + 7, y0 + 68, cz + 3, B.OFFICE_LIT);
  world.fill(217, SIDEWALK_Y, 242, 231, SIDEWALK_Y, 250, B.GLASS_SILVER);
  world.set(224, SIDEWALK_Y + 1, 244, B.GOLD_TRIM);
  world.set(224, SIDEWALK_Y + 2, 244, B.GOLD_TRIM);
}

function buildFlatiron(world) {
  const y0 = SIDEWALK_Y + 1;
  // Wedge sits cleanly on block 216..228? Wait: centered between 212 (210..214) & 236 (234..238) -> x=224!
  for (let dz = 0; dz <= 14; dz++) {
    const z = 315 + dz;
    const hw = Math.max(0, Math.round((dz / 14) * 5.2));
    world.fill(224 - hw, y0, z, 224 + hw, y0 + 32, z, B.TERRACOTTA_CREAM);
    if (dz % 2 === 0 && hw > 0) world.fill(224 - hw, y0 + 32, z, 224 + hw, y0 + 33, z, B.LIMESTONE_FLUTED);
  }
}

function buildWashingtonSquare(world) {
  const { x0, x1, z0, z1 } = LANDMARKS.washingtonSq;
  world.fill(x0, SIDEWALK_Y, z0, x1, SIDEWALK_Y, z1, B.GRASS);
  world.fill(x0 + 5, SIDEWALK_Y, z0 + 4, x1 - 5, SIDEWALK_Y, z1 - 4, B.SIDEWALK);
  const fx = Math.floor((x0 + x1) / 2), fz = Math.floor((z0 + z1) / 2) + 2;
  world.fill(fx - 4, SIDEWALK_Y, fz - 4, fx + 4, SIDEWALK_Y, fz + 4, B.WATER);
  world.boxShell(fx - 5, SIDEWALK_Y + 1, fz - 5, fx + 5, SIDEWALK_Y + 1, fz + 5, B.QUARTZ);
  world.set(fx, SIDEWALK_Y + 1, fz, B.WHITE_ARCH);
  world.set(fx, SIDEWALK_Y + 2, fz, B.SEA_LANTERN);
  const az = z0 + 2;
  world.fill(fx - 5, SIDEWALK_Y + 1, az - 1, fx - 3, SIDEWALK_Y + 11, az + 1, B.WHITE_ARCH);
  world.fill(fx + 3, SIDEWALK_Y + 1, az - 1, fx + 5, SIDEWALK_Y + 11, az + 1, B.WHITE_ARCH);
  world.fill(fx - 5, SIDEWALK_Y + 10, az - 1, fx + 5, SIDEWALK_Y + 13, az + 1, B.WHITE_ARCH);
  world.fill(fx - 2, SIDEWALK_Y + 1, az - 1, fx + 2, SIDEWALK_Y + 9, az + 1, B.AIR);
}

function buildOneWTCAndMemorial(world, rng) {
  const cx = LANDMARKS.oneWTC.x, cz = LANDMARKS.oneWTC.z, y0 = SIDEWALK_Y + 1;
  world.boxShell(cx - 9, y0, cz - 9, cx + 9, y0 + 22, cz + 9, B.GLASS_SILVER);
  world.boxShell(cx - 9, y0, cz - 9, cx + 9, y0 + 22, cz + 9, B.CHRYSLER_STEEL);
  for (let dy = 23; dy <= 118; dy++) {
    const t = (dy - 23) / 95;
    const rad = 9 - t * 2.8;
    const cut = 1.45 - Math.abs(t - 0.5) * 0.5;
    for (let dz = -9; dz <= 9; dz++) {
      for (let dx = -9; dx <= 9; dx++) {
        if (Math.abs(dx) <= rad && Math.abs(dz) <= rad && Math.abs(dx) + Math.abs(dz) <= rad * cut) {
          if (Math.abs(dx) > rad - 1.2 || Math.abs(dz) > rad - 1.2 || Math.abs(dx) + Math.abs(dz) > rad * cut - 1.3) {
            world.set(cx + dx, y0 + dy, cz + dz, B.GLASS_WTC);
          }
        }
      }
    }
  }
  world.boxShell(cx - 4, y0 + 119, cz - 4, cx + 4, y0 + 119, cz + 4, B.CHRYSLER_STEEL);
  world.boxShell(cx - 3, y0 + 120, cz - 3, cx + 3, y0 + 120, cz + 3, B.NEON_WHITE);
  world.fill(cx, y0 + 121, cz, cx, y0 + 148, cz, B.CHRYSLER_STEEL);
  world.set(cx, y0 + 148, cz, B.NEON_CYAN);

  // 9/11 Memorial Twin Reflecting Pools
  for (const [px, pz] of [[186, 418], [202, 418]]) {
    world.fill(px - 5, SIDEWALK_Y - 3, pz - 5, px + 5, SIDEWALK_Y, pz + 5, B.BASALT);
    world.fill(px - 4, SIDEWALK_Y - 2, pz - 4, px + 4, SIDEWALK_Y - 1, pz + 4, B.WATER);
    world.boxShell(px - 5, SIDEWALK_Y, pz - 5, px + 5, SIDEWALK_Y, pz + 5, B.BASALT);
  }
  for (const tx of [177, 194, 210]) {
    if (world.get(tx, SIDEWALK_Y + 1, 414) === B.AIR) world.placeTree(tx, SIDEWALK_Y + 1, 414, 'oak', rng);
  }

  // Oculus white ribbed wings
  const ox = 204, oz = 400;
  for (let i = -6; i <= 6; i++) {
    const h = Math.round(10 - Math.abs(i) * 0.9);
    for (let s = 0; s <= h; s++) {
      world.set(ox + i, y0 + s, oz - Math.round(s * 0.35), B.WHITE_ARCH);
      world.set(ox + i, y0 + s, oz + Math.round(s * 0.35), B.WHITE_ARCH);
    }
    world.set(ox + i, y0 + 1, oz, B.OFFICE_LIT);
  }
}

function buildNYSE(world) {
  const cx = LANDMARKS.nyse.x, cz = LANDMARKS.nyse.z, y0 = SIDEWALK_Y + 1;
  world.boxShell(cx - 7, y0, cz - 6, cx + 7, y0 + 16, cz + 6, B.LIMESTONE);
  for (let x = cx - 6; x <= cx + 6; x += 2) world.fill(x, y0, cz + 7, x, y0 + 11, cz + 7, B.LIMESTONE_FLUTED);
  for (let r = 0; r <= 5; r++) world.fill(cx - 6 + r, y0 + 12 + r, cz + 6, cx + 6 - r, y0 + 12 + r, cz + 7, B.WHITE_ARCH);
  world.set(cx, y0 + 13, cz + 7, B.GOLD_TRIM);
}

function buildEastRiverBridges(world) {
  // 1. Brooklyn Bridge (Gothic Granite Arches + Continuous Catenary Cables + Necklace Lights!)
  const buildSuspension = (bz, x0, x1, t1, t2, deckY, mat, cableMat, necklace) => {
    world.fill(x0, deckY, bz - 4, x1, deckY, bz + 4, B.ASPHALT);
    world.fill(x0, deckY - 1, bz - 4, x1, deckY - 1, bz + 4, mat === B.BRIDGE_BLUE ? B.BRIDGE_BLUE : B.STEEL_BEAM);
    if (necklace) world.fill(x0, deckY + 1, bz - 1, x1, deckY + 1, bz + 1, B.OAK_PLANKS);
    for (const tx of [t1, t2]) {
      world.fill(tx - 1, 8, bz - 5, tx + 1, deckY + 26, bz + 5, mat);
      for (const az of [bz - 2, bz + 2]) {
        world.fill(tx - 1, deckY + 2, az - 1, tx + 1, deckY + 18, az + 1, B.AIR);
        world.fill(tx - 1, deckY + 19, az, tx + 1, deckY + 19, az, B.AIR);
      }
      world.fill(tx - 1, deckY + 27, bz - 5, tx + 1, deckY + 27, bz + 5, mat === B.GRANITE_ARCH ? B.LIMESTONE : mat);
    }
    let prev = deckY + 1;
    for (let x = x0; x <= x1; x++) {
      let cy;
      if (x <= t1) cy = Math.round(deckY + 1 + ((x - x0) / (t1 - x0)) ** 1.45 * 24);
      else if (x >= t2) cy = Math.round(deckY + 1 + ((x1 - x) / (x1 - t2)) ** 1.45 * 24);
      else {
        const u = (x - (t1 + t2) / 2) / ((t2 - t1) / 2);
        cy = Math.round(deckY + 3 + u * u * 22);
      }
      for (const cz2 of [bz - 4, bz + 4]) {
        world.fill(x, Math.min(prev, cy), cz2, x, Math.max(prev, cy), cz2, cableMat);
        if (x % 4 === 0) world.fill(x, deckY + 1, cz2, x, cy - 1, cz2, B.BRIDGE_CABLE);
        if (necklace && x % 4 === 0 && cy > deckY + 2) world.set(x, cy + 1, cz2, B.LANTERN);
      }
      prev = cy;
    }
  };

  // Brooklyn Bridge (elevated gracefully at Y=23 above river traffic!)
  buildSuspension(LANDMARKS.brooklynBridge.z, 322, 392, 338, 372, 23, B.GRANITE_ARCH, B.STEEL_BEAM, true);
  // Manhattan Bridge (blue steel!)
  buildSuspension(LANDMARKS.manhattanBridge.z, 322, 392, 340, 370, 22, B.BRIDGE_BLUE, B.BRIDGE_BLUE, false);
  // Williamsburg Bridge (north Midtown steel span!)
  buildSuspension(LANDMARKS.williamsburgBridge.z, 322, 392, 340, 372, 22, B.STEEL_BEAM, B.BRIDGE_CABLE, true);
}

function buildStatueOfLiberty(world) {
  const cx = LANDMARKS.statueOfLiberty.x, cz = LANDMARKS.statueOfLiberty.z;
  for (let dz = -11; dz <= 11; dz++) {
    for (let dx = -11; dx <= 11; dx++) {
      const d = Math.hypot(dx, dz);
      if (d < 10.5) world.fill(cx + dx, 4, cz + dz, cx + dx, 15, cz + dz, d < 8.5 ? B.GRASS : B.CURB);
    }
  }
  world.fill(cx - 4, 16, cz - 4, cx + 4, 25, cz + 4, B.GRANITE_ARCH);
  world.fill(cx - 3, 26, cz - 3, cx + 3, 29, cz + 3, B.LIMESTONE);
  world.fill(cx - 2, 30, cz - 2, cx + 2, 38, cz + 2, B.STATUE_COPPER);
  world.fill(cx - 1, 39, cz - 1, cx + 1, 43, cz + 1, B.STATUE_COPPER);
  world.set(cx, 44, cz, B.STATUE_COPPER);
  world.fill(cx - 2, 45, cz, cx + 2, 45, cz, B.STATUE_COPPER);
  world.fill(cx + 3, 41, cz, cx + 3, 46, cz, B.STATUE_COPPER);
  world.set(cx + 3, 47, cz, B.GOLD_TRIM);
  world.set(cx + 3, 48, cz, B.GLOWSTONE);
}

// =====================================================================
// 100% OPEN, ZERO-CLIPPING UNDERGROUND SUBWAY SYSTEM (10 Stations, 3 Lines!)
// Order strictly: 1) Build station envelopes -> 2) Re-carve continuous OPEN track bores through ALL stations!
// =====================================================================
function buildSubwaySystem(world) {
  const fY = SUBWAY_FLOOR_Y; // 5
  const cY = SUBWAY_CEIL_Y;  // 12

  // Step 1: Build station shells, side platforms, ceramic line stripes, maps, benches, turnstiles & kiosks FIRST!
  for (const st of SUBWAY.stations) {
    const isGreen = st.line === '4/5/6';
    const tileStripe = isGreen ? B.SUBWAY_TILE_GREEN : B.SUBWAY_TILE_BLUE;
    const px = st.x;
    const z0 = st.z - 16;
    const z1 = st.z + 16;

    // Wide tiled station box
    world.fill(px - 11, fY, z0 - 1, px + 11, cY + 1, z1 + 1, B.SUBWAY_TILE);
    world.fill(px - 10, fY + 1, z0, px + 10, cY, z1, B.AIR);

    for (let z = z0; z <= z1; z++) {
      // Mosaic line stripe bands along east & west tiled walls
      world.set(px - 11, fY + 4, z, tileStripe);
      world.set(px + 11, fY + 4, z, tileStripe);
      world.set(px - 11, fY + 5, z, tileStripe);
      world.set(px + 11, fY + 5, z, tileStripe);

      // Side platforms safely CLEAR of track envelope (tracks occupy px-5 .. px+5!)
      // West platform: px-10 .. px-6 (tactile edge at px-5? NO: keep tactile edge at px-5, track car left edge at px-3.55 -> 1.45 gap? Wait: let's check!)
      // Green tracks at 269.5 (268.45..270.55) and 274.5 (273.45..275.55), centerX=272!
      // So tracks occupy [px-4 .. px+4], leaving [px-10 .. px-5] & [px+5 .. px+10] WIDE OPEN for platforms!
      world.fill(px - 10, fY + 1, z, px - 6, fY + 1, z, B.SIDEWALK);
      world.set(px - 5, fY + 1, z, B.PLATFORM_EDGE);
      world.fill(px + 6, fY + 1, z, px + 10, fY + 1, z, B.SIDEWALK);
      world.set(px + 5, fY + 1, z, B.PLATFORM_EDGE);

      // Platform columns placed cleanly back on platform (NEVER inside track!)
      if (z % 8 === 0) {
        world.fill(px - 7, fY + 2, z, px - 7, cY, z, B.STEEL_BEAM);
        world.fill(px + 7, fY + 2, z, px + 7, cY, z, B.STEEL_BEAM);
      }
      if (z % 5 === 0) {
        world.set(px - 7, cY, z, B.SUBWAY_LIGHT);
        world.set(px + 7, cY, z, B.SUBWAY_LIGHT);
        world.set(px - 2, cY, z, B.SUBWAY_LIGHT);
        world.set(px + 2, cY, z, B.SUBWAY_LIGHT);
      }
      if (z === st.z - 6 || z === st.z + 6) {
        world.set(px - 10, fY + 3, z, B.SUBWAY_MAP);
        world.set(px + 10, fY + 3, z, B.SUBWAY_MAP);
        world.set(px - 9, fY + 2, z + 1, B.PARK_BENCH);
        world.set(px + 9, fY + 2, z - 1, B.PARK_BENCH);
      }
    }
    for (let z = st.z - 3; z <= st.z + 3; z += 3) world.set(px + 8, fY + 2, z, B.TURNSTILE);

    if (st.gcLink) {
      // Wide open doorway connecting Grand Central marble stairs right onto east platform!
      world.fill(px + 6, fY + 2, 267, px + 12, cY - 1, 275, B.AIR);
    } else if (!world.isRoad(px - 9, st.z)) {
      const ex = px - 9, ez = st.z;
      world.fill(ex - 1, fY + 2, ez - 2, ex + 1, SIDEWALK_Y + 2, ez + 4, B.AIR);
      world.boxShell(ex - 2, fY + 2, ez - 3, ex + 2, SIDEWALK_Y, ez + 5, B.SUBWAY_TILE);
      for (let s = 0; s < 10; s++) world.fill(ex - 1, SIDEWALK_Y - s, ez + 3 - Math.floor(s * 0.6), ex + 1, SIDEWALK_Y - s, ez + 3 - Math.floor(s * 0.6), B.SIDEWALK);
      world.fill(ex - 2, SIDEWALK_Y + 1, ez + 5, ex - 2, SIDEWALK_Y + 3, ez + 5, B.STEEL_BEAM);
      world.fill(ex + 2, SIDEWALK_Y + 1, ez + 5, ex + 2, SIDEWALK_Y + 3, ez + 5, B.STEEL_BEAM);
      world.set(ex - 2, SIDEWALK_Y + 4, ez + 5, isGreen ? B.SIGNAL_GREEN : B.NEON_BLUE);
      world.set(ex + 2, SIDEWALK_Y + 4, ez + 5, isGreen ? B.SIGNAL_GREEN : B.NEON_BLUE);
    }
  }

  // Step 2: Carve UNBROKEN CONTINUOUS NS TUNNEL BORES right through every station end-wall!
  // Zero walls ever cross tracks from z0 to z1!
  function carveContinuousNSBore(cx, z0, z1, stripeTile) {
    // Concrete outer casing ONLY where there isn't a wide station cavern already!
    const isInsideStation = (z) => SUBWAY.stations.some((s) => s.x === cx && z >= s.z - 16 && z <= s.z + 16);

    for (let z = z0; z <= z1; z++) {
      if (!isInsideStation(z)) {
        world.fill(cx - 5, fY, z, cx + 5, cY, z, B.SUBWAY_CONCRETE);
        world.set(cx - 5, fY + 4, z, stripeTile);
        world.set(cx + 5, fY + 4, z, stripeTile);
      }
      // GUARANTEE 100% OPEN CLEAR AIR ENVELOPE FOR BOTH TRAINS!
      // Northbound lane [cx-4 .. cx-1] (train at cx-2.5), Southbound lane [cx+1 .. cx+4] (train at cx+2.5)
      world.fill(cx - 4, fY + 1, z, cx + 4, cY - 1, z, B.AIR);
      world.fill(cx - 4, fY, z, cx - 1, fY, z, B.RAIL_BED);
      world.fill(cx + 1, fY, z, cx + 4, fY, z, B.RAIL_BED);
      world.set(cx - 3, fY + 1, z, B.RAIL_TRACK);
      world.set(cx + 2, fY + 1, z, B.RAIL_TRACK);
      // Median steel beam at x=cx ONLY (strictly 1 block wide between cx-1 and cx+1, zero train overlap!)
      if (z % 6 === 0) {
        world.fill(cx, fY + 1, z, cx, cY - 1, z, B.STEEL_BEAM);
      }
      // Keep tunnel ceiling solid concrete/lights above track
      if (!isInsideStation(z)) {
        world.fill(cx - 4, cY, z, cx + 4, cY, z, B.SUBWAY_CEIL);
      }
      if (z % 16 === 0) {
        world.set(cx - 3, cY - 1, z, B.SUBWAY_LIGHT);
        world.set(cx + 3, cY - 1, z, B.SUBWAY_LIGHT);
      }
      if (z % 36 === 0 && !isInsideStation(z)) {
        world.set(cx, fY + 4, z, (z % 72 === 0) ? B.SIGNAL_GREEN : B.SIGNAL_AMBER);
      }
    }
    // End bumper walls OUTSIDE open bore [z0-1] & [z1+1]
    for (const ez of [z0 - 1, z1 + 1]) {
      world.fill(cx - 5, fY, ez, cx + 5, cY, ez, B.SUBWAY_CONCRETE);
      const sigZ = ez < z0 ? z0 : z1;
      world.set(cx - 3, fY + 3, sigZ, B.SIGNAL_RED);
      world.set(cx + 2, fY + 3, sigZ, B.SIGNAL_RED);
    }
  }

  carveContinuousNSBore(SUBWAY.greenCenterX, SUBWAY.greenZ0, SUBWAY.greenZ1, B.SUBWAY_TILE_GREEN);
  carveContinuousNSBore(SUBWAY.blueCenterX, SUBWAY.blueZ0, SUBWAY.blueZ1, B.SUBWAY_TILE_BLUE);

  // Step 3: Carve DEDICATED 42nd St S-Shuttle Crosstown Chamber (X = 197..263, Z = 260..265)
  // Completely separate from NS track bores (Blue ends east at 193, Green begins west at 267 -> 4-block solid divider wall!)
  const sz = Math.floor(SUBWAY.shuttleZ); // 262
  for (let x = SUBWAY.shuttleX0; x <= SUBWAY.shuttleX1; x++) {
    world.fill(x, fY, sz - 3, x, cY, sz + 3, B.SUBWAY_CONCRETE);
    world.fill(x, fY + 1, sz - 2, x, cY - 1, sz + 2, B.AIR);
    world.fill(x, fY, sz - 1, x, fY, sz + 1, B.RAIL_BED);
    world.set(x, fY + 1, sz, B.RAIL_TRACK);
    world.set(x, fY + 4, sz - 3, B.SUBWAY_TILE_GRAY);
    world.set(x, fY + 4, sz + 3, B.SUBWAY_TILE_GRAY);
    if (x % 10 === 0) {
      world.set(x, cY - 1, sz - 1, B.SUBWAY_LIGHT);
      world.set(x, cY - 1, sz + 1, B.SUBWAY_LIGHT);
    }
  }
  // End bumpers right outside shuttleX0/shuttleX1
  world.fill(SUBWAY.shuttleX0 - 1, fY, sz - 3, SUBWAY.shuttleX0 - 1, cY, sz + 3, B.SUBWAY_CONCRETE);
  world.fill(SUBWAY.shuttleX1 + 1, fY, sz - 3, SUBWAY.shuttleX1 + 1, cY, sz + 3, B.SUBWAY_CONCRETE);
  world.set(SUBWAY.shuttleX0, fY + 3, sz, B.SIGNAL_RED);
  world.set(SUBWAY.shuttleX1, fY + 3, sz, B.SIGNAL_RED);
}
