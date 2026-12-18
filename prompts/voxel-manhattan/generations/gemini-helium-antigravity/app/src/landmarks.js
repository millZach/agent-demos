// Iconic Manhattan Landmarks, Skyscrapers, Bridges, Statue of Liberty & Full Working Underground Subway
import {
  WORLD_X, WORLD_Z, STREET_Y, SIDEWALK_Y, WATER_Y,
  SUBWAY_FLOOR_Y, SUBWAY_CEIL_Y, LANDMARKS, SUBWAY,
  MANHATTAN_X0, MANHATTAN_X1, AVENUES_X, STREETS_Z,
} from './config.js';
import { B } from './blocks.js';
import { hash2i } from './noise.js';

// Check if lot intersects reserved hero footprint
function rectOverlap(x0, z0, x1, z1, r) {
  return x0 <= r.x1 && x1 >= r.x0 && z0 <= r.z1 && z1 >= r.z0;
}

const RESERVED = [
  { x0: 136, z0: 28, x1: 214, z1: 124 }, // Central Park
  { x0: 184, z0: 156, x1: 223, z1: 194 }, // Grand Central
  { x0: 224, z0: 158, x1: 240, z1: 176 }, // Chrysler
  { x0: 160, z0: 186, x1: 184, z1: 210 }, // Empire State
  { x0: 130, z0: 132, x1: 158, z1: 170 }, // Times Square
  { x0: 160, z0: 134, x1: 186, z1: 160 }, // Rockefeller
  { x0: 154, z0: 218, x1: 172, z1: 238 }, // Flatiron
  { x0: 148, z0: 236, x1: 178, z1: 260 }, // Washington Square
  { x0: 132, z0: 268, x1: 164, z1: 306 }, // One WTC + Pools + Oculus
  { x0: 174, z0: 286, x1: 192, z1: 304 }, // NYSE
  { x0: 126, z0: 304, x1: 216, z1: 320 }, // Battery Park
];

export function buildCitySkyline(world, rng) {
  // Partition Manhattan blocks between avenues and crosstown streets!
  for (let ai = 0; ai < AVENUES_X.length - 1; ai++) {
    const bx0 = AVENUES_X[ai] + 4;
    const bx1 = AVENUES_X[ai + 1] - 4;
    if (bx1 - bx0 < 8) continue;

    // North side (Upper East & Upper West flanking Central Park!)
    for (let z = 30; z < 124; z += 14) {
      const bz0 = z;
      const bz1 = Math.min(122, z + 11);
      if (rectOverlap(bx0, bz0, bx1, bz1, RESERVED[0])) continue;
      if (!world.getManhattanMask(bx0, bz0) || !world.getManhattanMask(bx1, bz1)) continue;
      const mat = rng() < 0.45 ? B.APT_RED : rng() < 0.72 ? B.APT_BROWN : B.APT_CREAM;
      const h = 16 + Math.floor(rng() * 18);
      buildTower(world, bx0, bz0, bx1, bz1, h, mat, B.TERRACOTTA_CREAM, 'prewar', rng);
    }

    // Billionaires' Row slender supertalls hugging Central Park South (Z=124..132)
    if (bx0 >= 134 && bx1 <= 206) {
      const h = 68 + Math.floor(rng() * 28);
      buildTower(world, bx0 + 2, 124, bx1 - 2, 130, h, B.GLASS_SILVER, B.GLASS_BLUE, 'modern', rng);
    }

    // Midtown, SoHo, Village, FiDi city blocks!
    for (let si = 0; si < STREETS_Z.length - 1; si++) {
      const bz0 = STREETS_Z[si] + 4;
      const bz1 = STREETS_Z[si + 1] - 4;
      if (bz1 - bz0 < 8) continue;

      // Subdivide each block into 1 or 2 varied buildings for authentic NYC density!
      const splits = rng() < 0.58 && (bx1 - bx0 >= 12) ? [[bx0, Math.floor((bx0 + bx1) / 2) - 1], [Math.floor((bx0 + bx1) / 2) + 1, bx1]] : [[bx0, bx1]];
      for (const [lx0, lx1] of splits) {
        if (!world.getManhattanMask(lx0, bz0) || !world.getManhattanMask(lx1, bz1)) continue;
        if (RESERVED.some((r) => rectOverlap(lx0, bz0, lx1, bz1, r))) continue;
        if (world.isRoad(Math.floor((lx0 + lx1) / 2), Math.floor((bz0 + bz1) / 2))) continue;

        const isMidtown = bz0 < 210;
        const isFiDi = bz0 >= 258;
        const isSoHo = bz0 >= 210 && bz0 < 258;
        let h, style, wall, trim;
        if (isMidtown) {
          h = 26 + Math.floor(rng() * 44);
          style = rng() < 0.55 ? 'modern' : 'artdeco';
          wall = [B.GLASS_BLUE, B.GLASS_TEAL, B.GLASS_SLATE, B.GLASS_BRONZE, B.GLASS_SILVER, B.LIMESTONE, B.TERRACOTTA_CREAM][Math.floor(rng() * 7)];
          trim = style === 'modern' ? B.STEEL_BEAM : B.LIMESTONE_FLUTED;
        } else if (isFiDi) {
          h = 34 + Math.floor(rng() * 48);
          style = rng() < 0.5 ? 'modern' : 'artdeco';
          wall = [B.GLASS_SLATE, B.GLASS_BLUE, B.GLASS_BRONZE, B.LIMESTONE, B.TERRACOTTA_OCHRE, B.GLASS_SILVER][Math.floor(rng() * 6)];
          trim = B.GRANITE_ARCH;
        } else if (isSoHo) {
          h = 11 + Math.floor(rng() * 14);
          style = 'prewar';
          wall = [B.SOHO_IRON, B.PREWAR_BRICK, B.BROWNSTONE, B.APT_RED, B.TERRACOTTA_OCHRE][Math.floor(rng() * 5)];
          trim = B.BRICK_DARK;
        } else {
          h = 14 + Math.floor(rng() * 16);
          style = 'prewar';
          wall = B.APT_BROWN;
          trim = B.BROWNSTONE;
        }
        buildTower(world, lx0, bz0, lx1, bz1, h, wall, trim, style, rng);
      }
    }
  }
}

function buildTower(world, x0, z0, x1, z1, height, wall, trim, style, rng) {
  const baseY = SIDEWALK_Y + 1;
  // Ground-floor illuminated storefronts!
  world.fill(x0, baseY, z0, x1, baseY + 2, z1, B.SHOP_FRONT);
  world.fill(x0 + 1, baseY, z0 + 1, x1 - 1, baseY + 2, z1 - 1, B.AIR);

  const setback1 = Math.floor(height * 0.58);
  const setback2 = Math.floor(height * 0.82);

  // Main shaft
  const tier1Top = style === 'prewar' ? height : setback1;
  world.fill(x0, baseY + 3, z0, x1, baseY + tier1Top, z1, wall);
  // Hollow core? Keep interior solid-ish or cornice trim for clean culling
  // Vertical corner pilasters / Art Deco ribs
  for (const cx of [x0, x1]) {
    for (const cz of [z0, z1]) {
      world.fill(cx, baseY, cz, cx, baseY + tier1Top, cz, trim);
    }
  }
  // Cornice lip
  world.boxShell(x0, baseY + tier1Top, z0, x1, baseY + tier1Top, z1, trim);

  let topY = baseY + tier1Top;
  let tx0 = x0, tz0 = z0, tx1 = x1, tz1 = z1;

  if (style !== 'prewar' && x1 - x0 >= 6 && z1 - z0 >= 6) {
    tx0 = x0 + 1; tz0 = z0 + 1; tx1 = x1 - 1; tz1 = z1 - 1;
    world.fill(tx0, topY + 1, tz0, tx1, baseY + setback2, tz1, wall);
    topY = baseY + setback2;
    if (tx1 - tx0 >= 4 && tz1 - tz0 >= 4) {
      tx0 += 1; tz0 += 1; tx1 -= 1; tz1 -= 1;
      world.fill(tx0, topY + 1, tz0, tx1, baseY + height, tz1, wall);
      topY = baseY + height;
      world.boxShell(tx0, topY, tz0, tx1, topY, tz1, style === 'artdeco' ? B.COPPER_PATINA : trim);
    }
  }

  // Roof deck details: tar membrane, green rooftop garden, cedar water tower, HVAC or spire!
  world.fill(tx0, topY, tz0, tx1, topY, tz1, rng() < 0.22 ? B.ROOF_GARDEN : B.ROOF_TAR);
  const mx = Math.floor((tx0 + tx1) / 2);
  const mz = Math.floor((tz0 + tz1) / 2);
  if (style === 'prewar' && rng() < 0.55) {
    // Classic NYC wooden rooftop water tower!
    world.set(mx - 1, topY + 1, mz - 1, B.STEEL_BEAM);
    world.set(mx + 1, topY + 1, mz + 1, B.STEEL_BEAM);
    world.fill(mx - 1, topY + 2, mz - 1, mx + 1, topY + 4, mz + 1, B.WATER_TOWER);
    world.set(mx, topY + 5, mz, B.WOOD_DARK);
  } else if (style === 'modern' && rng() < 0.45 && height > 44) {
    // Crown lighting + mast beacon
    world.boxShell(tx0, topY + 1, tz0, tx1, topY + 1, tz1, B.OFFICE_LIT);
    world.fill(mx, topY + 1, mz, mx, topY + 8, mz, B.STEEL_BEAM);
    world.set(mx, topY + 9, mz, rng() < 0.5 ? B.NEON_RED : B.NEON_CYAN);
  } else if (style === 'artdeco' && rng() < 0.5) {
    world.fill(mx - 1, topY + 1, mz - 1, mx + 1, topY + 4, mz + 1, B.LIMESTONE_FLUTED);
    world.fill(mx, topY + 5, mz, mx, topY + 10, mz, B.BRASS);
    world.set(mx, topY + 11, mz, B.NEON_GOLD);
  } else if (tx1 - tx0 >= 3 && tz1 - tz0 >= 3) {
    world.fill(mx, topY + 1, mz, mx + 1, topY + 2, mz + 1, B.STEEL_BEAM);
  }

  // Scatter subtle glowing lit skyscraper windows at upper levels
  for (let y = baseY + 5; y < topY - 2; y += 3) {
    if (hash2i(x0, y, z0) > 0.72) {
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
  buildBrooklynAndManhattanBridges(world);
  buildStatueOfLiberty(world);
  buildSubwaySystem(world);
}

// =====================================================================
// HERO LANDMARK 1: GRAND CENTRAL TERMINAL (Full Interior & Subway Link!)
// =====================================================================
function buildGrandCentral(world) {
  const { x0, x1, z0, z1, floorY, ceilY } = LANDMARKS.grandCentral; // 186..222, 158..192, 18..38
  const midX = Math.floor((x0 + x1) / 2); // 204
  const midZ = Math.floor((z0 + z1) / 2); // 175

  // 1. Solid marble foundation + grand Botticino floor
  world.fill(x0, SIDEWALK_Y, z0, x1, floorY - 1, z1, B.MARBLE_WALL);
  world.fill(x0, floorY, z0, x1, ceilY + 4, z1, B.AIR);
  world.fill(x0, floorY - 1, z0, x1, floorY - 1, z1, B.MARBLE_FLOOR);
  // Subtle checkerboard marble border around Main Concourse!
  for (let x = x0 + 2; x <= x1 - 2; x++) {
    world.set(x, floorY - 1, z0 + 3, B.MARBLE_CHECKER);
    world.set(x, floorY - 1, z1 - 3, B.MARBLE_CHECKER);
  }

  // 2. Monumental Beaux-Arts Indiana Limestone Exterior Walls
  world.boxShell(x0, floorY, z0, x1, floorY + 13, z1, B.LIMESTONE);
  // Fluted pilasters lining south (42nd St) & north facades
  for (let x = x0 + 1; x <= x1 - 1; x += 6) {
    world.fill(x, floorY, z1, x, floorY + 13, z1, B.LIMESTONE_FLUTED);
    world.fill(x + 1, floorY, z1, x + 1, floorY + 13, z1, B.LIMESTONE_FLUTED);
    world.fill(x, floorY, z0, x, floorY + 13, z0, B.LIMESTONE_FLUTED);
  }
  // Copper patina Mansard roof cornice + exterior crest clock pediment facing Park Ave South!
  world.boxShell(x0 - 1, floorY + 14, z0 - 1, x1 + 1, floorY + 14, z1 + 1, B.BRASS);
  world.boxShell(x0, floorY + 15, z0, x1, floorY + 16, z1, B.COPPER_PATINA);
  // Sculptural pediment + iconic south-facing Tiffany Clock!
  world.fill(midX - 5, floorY + 14, z1, midX + 5, floorY + 18, z1 + 1, B.LIMESTONE_FLUTED);
  world.fill(midX - 3, floorY + 19, z1, midX + 3, floorY + 20, z1 + 1, B.LIMESTONE);
  world.fill(midX - 1, floorY + 15, z1 + 1, midX + 1, floorY + 17, z1 + 1, B.GC_CLOCK);
  world.set(midX, floorY + 21, z1 + 1, B.GOLD_TRIM);

  // 3. Dramatic Barrel-Vaulted Turquoise Celestial Ceiling with Golden Zodiac Lines!
  for (let x = x0; x <= x1; x++) {
    const t = (x - midX) / ((x1 - x0) / 2);
    const vy = floorY + 13 + Math.round(Math.sqrt(Math.max(0, 1 - t * t)) * 9);
    for (let z = z0; z <= z1; z++) {
      world.set(x, vy, z, (z % 8 === 0) ? B.GOLD_TRIM : B.GC_VAULT);
      world.set(x, vy + 1, z, B.COPPER_PATINA);
    }
  }
  // End tympanum marble fill under barrel vault
  for (let x = x0 + 1; x < x1; x++) {
    const t = (x - midX) / ((x1 - x0) / 2);
    const vy = floorY + 13 + Math.round(Math.sqrt(Math.max(0, 1 - t * t)) * 9);
    for (let y = floorY + 13; y < vy; y++) {
      world.set(x, y, z0, B.MARBLE_WALL);
      world.set(x, y, z1, B.MARBLE_WALL);
    }
  }

  // 4. SOARING TRIPLE ARCHED WINDOWS (East & West walls — letting golden sunbeams slash inside!)
  for (const wx of [x0, x1]) {
    for (const wz of [z0 + 8, midZ, z1 - 8]) {
      world.fill(wx, floorY + 3, wz - 3, wx, floorY + 11, wz + 3, B.GC_WINDOW);
      world.fill(wx, floorY + 12, wz - 2, wx, floorY + 12, wz + 2, B.GC_WINDOW);
      world.fill(wx, floorY + 13, wz - 1, wx, floorY + 13, wz + 1, B.GC_WINDOW);
    }
  }
  // Grand triple arched public entranceways along 42nd St South (so camera flies straight INSIDE!)
  for (const ex of [midX - 10, midX, midX + 10]) {
    world.fill(ex - 2, floorY, z1, ex + 2, floorY + 7, z1, B.AIR);
    world.fill(ex - 1, floorY + 8, z1, ex + 1, floorY + 8, z1, B.AIR);
    // Warm entrance vestibule glow
    world.set(ex - 2, floorY + 6, z1 - 1, B.LANTERN);
    world.set(ex + 2, floorY + 6, z1 - 1, B.LANTERN);
  }
  // Also open north exit doors!
  world.fill(midX - 3, floorY, z0, midX + 3, floorY + 6, z0, B.AIR);
  // Broad entry steps down to 42nd St sidewalk
  world.fill(midX - 13, floorY - 1, z1 + 1, midX + 13, floorY - 1, z1 + 2, B.MARBLE_FLOOR);

  // 5. Centerpiece Brass Information Booth & Iconic Four-Faced Opal Clock!
  world.fill(midX - 2, floorY, midZ - 2, midX + 2, floorY, midZ + 2, B.BRASS);
  world.set(midX - 2, floorY, midZ - 2, B.AIR);
  world.set(midX + 2, floorY, midZ - 2, B.AIR);
  world.set(midX - 2, floorY, midZ + 2, B.AIR);
  world.set(midX + 2, floorY, midZ + 2, B.AIR);
  world.fill(midX - 1, floorY + 1, midZ - 1, midX + 1, floorY + 1, midZ + 1, B.TICKET_BOOTH);
  world.fill(midX, floorY + 2, midZ, midX, floorY + 3, midZ, B.BRASS);
  world.set(midX, floorY + 4, midZ, B.GC_CLOCK);
  world.set(midX, floorY + 5, midZ, B.GOLD_TRIM);

  // 6. Grand Overhanging East/West Balconies & Sweeping Marble Staircases!
  world.fill(x0 + 1, floorY + 5, z0 + 1, x0 + 4, floorY + 5, z1 - 1, B.MARBLE_FLOOR);
  world.fill(x1 - 4, floorY + 5, z0 + 1, x1 - 1, floorY + 5, z1 - 1, B.MARBLE_FLOOR);
  world.fill(x0 + 4, floorY + 6, z0 + 1, x0 + 4, floorY + 6, z1 - 1, B.BRASS);
  world.fill(x1 - 4, floorY + 6, z0 + 1, x1 - 4, floorY + 6, z1 - 1, B.BRASS);
  for (let s = 0; s < 5; s++) {
    world.fill(x0 + 5 + s, floorY + 4 - s, midZ - 2, x0 + 5 + s, floorY + 4 - s, midZ + 2, B.MARBLE_FLOOR);
    world.fill(x1 - 5 - s, floorY + 4 - s, midZ - 2, x1 - 5 - s, floorY + 4 - s, midZ + 2, B.MARBLE_FLOOR);
  }
  // Glowing departure boards & ticket booths along North wall!
  world.fill(midX - 7, floorY + 2, z0 + 1, midX - 3, floorY + 4, z0 + 1, B.GC_DEPARTURE);
  world.fill(midX + 3, floorY + 2, z0 + 1, midX + 7, floorY + 4, z0 + 1, B.GC_DEPARTURE);
  for (let x = x0 + 6; x <= x1 - 6; x += 4) {
    if (Math.abs(x - midX) > 4) {
      world.fill(x, floorY, z0 + 1, x + 2, floorY + 1, z0 + 1, B.TICKET_BOOTH);
    }
  }

  // 7. Sparkling Brass Chandeliers suspended beneath the Celestial Vault!
  for (const cz of [z0 + 8, midZ, z1 - 8]) {
    for (const cx of [x0 + 7, x1 - 7]) {
      world.fill(cx, floorY + 10, cz, cx, floorY + 17, cz, B.BRASS);
      world.set(cx, floorY + 9, cz, B.GLOWSTONE);
      world.set(cx - 1, floorY + 10, cz, B.LANTERN);
      world.set(cx + 1, floorY + 10, cz, B.LANTERN);
      world.set(cx, floorY + 10, cz - 1, B.LANTERN);
      world.set(cx, floorY + 10, cz + 1, B.LANTERN);
    }
  }
  // Warm interior rim sconces
  for (let z = z0 + 4; z <= z1 - 4; z += 6) {
    world.set(x0 + 2, floorY + 4, z, B.GLOWSTONE);
    world.set(x1 - 2, floorY + 4, z, B.GLOWSTONE);
  }

  // 8. DIRECT SUBWAY ACCESS STAIRWELL inside Grand Central descending down to Grand Central–42 St platform!
  // Stairs descend from X=208, Z=186 (Y=18) northward/downward right onto the Green 4/5/6 platform at X=214, Y=6!
  world.fill(212, SUBWAY_FLOOR_Y + 1, 181, 217, floorY, 189, B.AIR);
  world.boxShell(211, SUBWAY_FLOOR_Y, 180, 218, floorY, 190, B.SUBWAY_TILE_GREEN);
  world.fill(212, floorY - 1, 181, 217, floorY - 1, 189, B.AIR);
  // Staircase treads sloping smoothly down from floorY (18) to platform (6)
  for (let s = 0; s < 12; s++) {
    const sy = floorY - 1 - s;
    const sz = 188 - Math.floor(s * 0.65);
    world.fill(213, sy, sz, 216, sy, sz, B.MARBLE_FLOOR);
  }
  // Warm brass railing & glowing "SUBWAY 4/5/6" sign header at stairwell mouth!
  world.fill(212, floorY, 189, 217, floorY + 1, 189, B.AIR);
  world.fill(212, floorY + 2, 189, 217, floorY + 2, 189, B.SIGNAL_GREEN);
  world.set(212, floorY + 1, 189, B.BRASS);
  world.set(217, floorY + 1, 189, B.BRASS);
}

// =====================================================================
// HERO LANDMARK 2: CHRYSLER BUILDING (7-Tier Sunburst Stainless Crown!)
// =====================================================================
function buildChrysler(world) {
  const cx = LANDMARKS.chrysler.x;
  const cz = LANDMARKS.chrysler.z;
  const y0 = SIDEWALK_Y + 1;

  // Base podium
  world.fill(cx - 6, y0, cz - 6, cx + 6, y0 + 22, cz + 6, B.APT_CREAM);
  world.boxShell(cx - 6, y0 + 22, cz - 6, cx + 6, y0 + 22, cz + 6, B.LIMESTONE_FLUTED);
  // Setback shaft
  world.fill(cx - 5, y0 + 23, cz - 5, cx + 5, y0 + 52, cz + 5, B.LIMESTONE);
  world.fill(cx - 4, y0 + 23, cz - 5, cx - 4, y0 + 52, cz + 5, B.APT_DARK);
  world.fill(cx + 4, y0 + 23, cz - 5, cx + 4, y0 + 52, cz + 5, B.APT_DARK);
  world.fill(cx - 5, y0 + 23, cz - 4, cx + 5, y0 + 52, cz - 4, B.APT_DARK);
  world.fill(cx - 5, y0 + 23, cz + 4, cx + 5, y0 + 52, cz + 4, B.APT_DARK);
  // Corner Art Deco eagle gargoyles
  for (const dx of [-5, 5]) for (const dz of [-5, 5]) world.set(cx + dx, y0 + 53, cz + dz, B.CHRYSLER_STEEL);

  // Iconic 7-tiered sunburst stainless-steel terraced crown!
  const tiers = [
    { r: 4, h: 4 }, { r: 4, h: 3 }, { r: 3, h: 4 },
    { r: 3, h: 3 }, { r: 2, h: 4 }, { r: 2, h: 3 }, { r: 1, h: 5 },
  ];
  let cy = y0 + 53;
  for (let i = 0; i < tiers.length; i++) {
    const { r, h } = tiers[i];
    world.fill(cx - r, cy, cz - r, cx + r, cy + h - 1, cz + r, B.CHRYSLER_STEEL);
    // Glowing iconic triangular sunburst windows around every tier!
    for (let d = -r + 1; d <= r - 1; d++) {
      world.set(cx + d, cy + Math.floor(h / 2), cz - r, B.CHRYSLER_WIN);
      world.set(cx + d, cy + Math.floor(h / 2), cz + r, B.CHRYSLER_WIN);
      world.set(cx - r, cy + Math.floor(h / 2), cz + d, B.CHRYSLER_WIN);
      world.set(cx + r, cy + Math.floor(h / 2), cz + d, B.CHRYSLER_WIN);
    }
    cy += h;
  }
  // Piercing needle spire!
  world.fill(cx, cy, cz, cx, cy + 16, cz, B.CHRYSLER_STEEL);
  world.set(cx, cy + 17, cz, B.NEON_WHITE);
}

// =====================================================================
// HERO LANDMARK 3: EMPIRE STATE BUILDING (Y=128 Art Deco Icon!)
// =====================================================================
function buildEmpireState(world) {
  const cx = LANDMARKS.empireState.x;
  const cz = LANDMARKS.empireState.z;
  const y0 = SIDEWALK_Y + 1;

  // Massive Art Deco base podium
  world.fill(cx - 10, y0, cz - 8, cx + 10, y0 + 10, cz + 8, B.LIMESTONE_FLUTED);
  world.fill(cx - 9, y0 + 11, cz - 7, cx + 9, y0 + 18, cz + 7, B.EMPIRE_WALL);
  // First major setback
  world.fill(cx - 7, y0 + 19, cz - 6, cx + 7, y0 + 62, cz + 6, B.EMPIRE_WALL);
  // Vertical limestone ribs
  for (const dx of [-7, 0, 7]) {
    world.fill(cx + dx, y0 + 19, cz - 6, cx + dx, y0 + 64, cz - 6, B.LIMESTONE);
    world.fill(cx + dx, y0 + 19, cz + 6, cx + dx, y0 + 64, cz + 6, B.LIMESTONE);
  }
  // Upper stepped crown tiers
  world.fill(cx - 5, y0 + 63, cz - 4, cx + 5, y0 + 76, cz + 4, B.EMPIRE_WALL);
  world.fill(cx - 4, y0 + 77, cz - 3, cx + 4, y0 + 84, cz + 3, B.LIMESTONE_FLUTED);
  // Signature illuminated floodlight observation band!
  world.boxShell(cx - 4, y0 + 83, cz - 3, cx + 4, y0 + 83, cz + 3, B.NEON_WHITE);
  world.fill(cx - 3, y0 + 85, cz - 3, cx + 3, y0 + 91, cz + 3, B.CHRYSLER_STEEL);
  world.boxShell(cx - 3, y0 + 90, cz - 3, cx + 3, y0 + 90, cz + 3, B.NEON_GOLD);
  world.fill(cx - 2, y0 + 92, cz - 2, cx + 2, y0 + 97, cz + 2, B.CHRYSLER_STEEL);
  // Mooring mast antenna soaring to ~Y=130!
  world.fill(cx - 1, y0 + 98, cz - 1, cx + 1, y0 + 100, cz + 1, B.CHRYSLER_STEEL);
  world.fill(cx, y0 + 101, cz, cx, y0 + 112, cz, B.STEEL_BEAM);
  world.set(cx, y0 + 109, cz, B.NEON_WHITE);
  world.set(cx, y0 + 113, cz, B.NEON_RED);
}

// =====================================================================
// HERO LANDMARK 4: TIMES SQUARE (Neon Billboard Canyon + TKTS Stairs!)
// =====================================================================
function buildTimesSquare(world, rng) {
  const neons = [B.NEON_CYAN, B.NEON_MAGENTA, B.NEON_GOLD, B.NEON_RED, B.NEON_BLUE, B.NEON_WHITE];
  const towers = [
    [130, 134, 136, 146, 38],
    [150, 134, 158, 148, 44],
    [130, 154, 136, 168, 34],
    [150, 154, 158, 166, 40],
  ];
  for (const [x0, z0, x1, z1, h] of towers) {
    world.fill(x0, SIDEWALK_Y + 1, z0, x1, SIDEWALK_Y + h, z1, B.GLASS_SLATE);
    // Cover plaza-facing walls in vibrant glowing LED billboards!
    const faceX = x0 < 142 ? x1 : x0;
    for (let y = SIDEWALK_Y + 3; y <= SIDEWALK_Y + 22; y += 3) {
      const col = neons[Math.floor(rng() * neons.length)];
      world.fill(faceX, y, z0 + 1, faceX, y + 2, z1 - 1, col);
      const col2 = neons[Math.floor(rng() * neons.length)];
      world.fill(x0 + 1, y, z1, x1 - 1, y + 2, z1, col2);
    }
  }
  // Iconic glowing Red Glass TKTS Stairs at north triangle of Times Square!
  for (let s = 0; s < 6; s++) {
    world.fill(142, SIDEWALK_Y + s, 136 + s, 146, SIDEWALK_Y + s, 136 + s, B.NEON_RED);
  }
  // One Times Square ball-drop spire at south tip
  world.fill(143, SIDEWALK_Y + 1, 166, 146, SIDEWALK_Y + 26, 169, B.APT_DARK);
  for (let y = SIDEWALK_Y + 4; y <= SIDEWALK_Y + 24; y += 3) {
    world.fill(143, y, 166, 146, y + 1, 166, neons[(y >> 1) % neons.length]);
    world.fill(143, y, 169, 146, y + 1, 169, neons[(y + 2) % neons.length]);
  }
  world.fill(144, SIDEWALK_Y + 27, 167, 144, SIDEWALK_Y + 33, 167, B.STEEL_BEAM);
  world.set(144, SIDEWALK_Y + 34, 167, B.NEON_WHITE);
}

// =====================================================================
// HERO LANDMARK 5: ROCKEFELLER CENTER (30 Rock + Sunken Skating Plaza!)
// =====================================================================
function buildRockefeller(world) {
  const cx = 172, cz = 144;
  const y0 = SIDEWALK_Y + 1;
  world.fill(cx - 8, y0, cz - 5, cx + 8, y0 + 54, cz + 5, B.LIMESTONE_FLUTED);
  world.fill(cx - 8, y0 + 18, cz - 4, cx + 8, y0 + 44, cz + 4, B.APT_CREAM);
  world.fill(cx - 8, y0 + 36, cz - 2, cx + 8, y0 + 58, cz + 2, B.LIMESTONE);
  world.boxShell(cx - 8, y0 + 58, cz - 2, cx + 8, y0 + 58, cz + 2, B.OFFICE_LIT);
  // Sunken Plaza Ice Rink / Pool & Golden Prometheus Statue!
  world.fill(164, SIDEWALK_Y, 151, 180, SIDEWALK_Y, 157, B.GLASS_SILVER);
  world.set(172, SIDEWALK_Y + 1, 152, B.GOLD_TRIM);
  world.set(172, SIDEWALK_Y + 2, 152, B.GOLD_TRIM);
  for (let x = 165; x <= 179; x += 3) {
    world.fill(x, SIDEWALK_Y + 1, 150, x, SIDEWALK_Y + 4, 150, B.STEEL_BEAM);
    world.set(x, SIDEWALK_Y + 4, 151, B.FLAG_RED);
  }
}

// =====================================================================
// HERO LANDMARK 6: FLATIRON BUILDING (Iconic Triangular Terracotta Wedge!)
// =====================================================================
function buildFlatiron(world) {
  const y0 = SIDEWALK_Y + 1;
  for (let dz = 0; dz <= 16; dz++) {
    const z = 220 + dz;
    const halfW = Math.max(0, Math.round((dz / 16) * 5.2));
    world.fill(162 - halfW, y0, z, 162 + halfW, y0 + 26, z, B.TERRACOTTA_CREAM);
    if (dz % 2 === 0 && halfW > 0) {
      world.fill(162 - halfW, y0 + 26, z, 162 + halfW, y0 + 27, z, B.LIMESTONE_FLUTED);
    }
  }
  world.fill(162, y0, 220, 162, y0 + 27, 220, B.LIMESTONE_FLUTED);
}

// =====================================================================
// HERO LANDMARK 7: WASHINGTON SQUARE PARK & TRIUMPHAL ARCH
// =====================================================================
function buildWashingtonSquare(world) {
  const { x0, x1, z0, z1 } = LANDMARKS.washingtonSq;
  world.fill(x0, SIDEWALK_Y, z0, x1, SIDEWALK_Y, z1, B.GRASS);
  world.fill(x0 + 4, SIDEWALK_Y, z0 + 3, x1 - 4, SIDEWALK_Y, z1 - 3, B.SIDEWALK);
  // Central Fountain
  const fx = Math.floor((x0 + x1) / 2);
  const fz = Math.floor((z0 + z1) / 2) + 2;
  world.fill(fx - 3, SIDEWALK_Y, fz - 3, fx + 3, SIDEWALK_Y, fz + 3, B.WATER);
  world.boxShell(fx - 4, SIDEWALK_Y + 1, fz - 4, fx + 4, SIDEWALK_Y + 1, fz + 4, B.QUARTZ);
  world.set(fx, SIDEWALK_Y + 1, fz, B.WHITE_ARCH);
  world.set(fx, SIDEWALK_Y + 2, fz, B.SEA_LANTERN);
  // Iconic White Marble Washington Square Arch (North entrance!)
  const az = z0 + 2;
  world.fill(fx - 5, SIDEWALK_Y + 1, az - 1, fx - 3, SIDEWALK_Y + 10, az + 1, B.WHITE_ARCH);
  world.fill(fx + 3, SIDEWALK_Y + 1, az - 1, fx + 5, SIDEWALK_Y + 10, az + 1, B.WHITE_ARCH);
  world.fill(fx - 5, SIDEWALK_Y + 9, az - 1, fx + 5, SIDEWALK_Y + 12, az + 1, B.WHITE_ARCH);
  world.fill(fx - 2, SIDEWALK_Y + 1, az - 1, fx + 2, SIDEWALK_Y + 8, az + 1, B.AIR);
  world.boxShell(fx - 5, SIDEWALK_Y + 12, az - 1, fx + 5, SIDEWALK_Y + 12, az + 1, B.QUARTZ);
}

// =====================================================================
// HERO LANDMARK 8: ONE WORLD TRADE CENTER (Y=142!), 9/11 POOLS & OCULUS
// =====================================================================
function buildOneWTCAndMemorial(world, rng) {
  const cx = LANDMARKS.oneWTC.x;
  const cz = LANDMARKS.oneWTC.z;
  const y0 = SIDEWALK_Y + 1;

  // Monumental cubic titanium-glass podium
  world.fill(cx - 8, y0, cz - 8, cx + 8, y0 + 18, cz + 8, B.GLASS_SILVER);
  world.boxShell(cx - 8, y0, cz - 8, cx + 8, y0 + 18, cz + 8, B.CHRYSLER_STEEL);

  // Iconic chamfered tapering octagonal/triangular glass facets rising to Y=120!
  for (let dy = 19; dy <= 98; dy++) {
    const t = (dy - 19) / 79;
    const rad = 8 - t * 2.4;
    const cut = 1.45 - Math.abs(t - 0.5) * 0.5;
    for (let dz = -8; dz <= 8; dz++) {
      for (let dx = -8; dx <= 8; dx++) {
        // Taper & chamfer corners for unmistakable One WTC prism silhouette!
        if (Math.abs(dx) <= rad && Math.abs(dz) <= rad && Math.abs(dx) + Math.abs(dz) <= rad * cut) {
          world.set(cx + dx, y0 + dy, cz + dz, B.GLASS_WTC);
        }
      }
    }
  }
  // Glowing communication ring collar + soaring needle spire reaching Y=142!
  world.boxShell(cx - 4, y0 + 99, cz - 4, cx + 4, y0 + 99, cz + 4, B.CHRYSLER_STEEL);
  world.boxShell(cx - 3, y0 + 100, cz - 3, cx + 3, y0 + 100, cz + 3, B.NEON_WHITE);
  world.fill(cx - 1, y0 + 101, cz - 1, cx + 1, y0 + 105, cz + 1, B.CHRYSLER_STEEL);
  world.fill(cx, y0 + 106, cz, cx, y0 + 125, cz, B.CHRYSLER_STEEL);
  world.set(cx, y0 + 125, cz, B.NEON_CYAN);
  world.set(cx, y0 + 124, cz, B.NEON_WHITE);

  // 9/11 Memorial Twin Reflecting Pools (South of One WTC)
  for (const [px, pz] of [[144, 297], [156, 297]]) {
    world.fill(px - 4, SIDEWALK_Y - 3, pz - 4, px + 4, SIDEWALK_Y, pz + 4, B.BASALT);
    world.fill(px - 3, SIDEWALK_Y - 2, pz - 3, px + 3, SIDEWALK_Y - 1, pz + 3, B.WATER);
    world.fill(px - 1, SIDEWALK_Y - 3, pz - 1, px + 1, SIDEWALK_Y - 2, pz + 1, B.OBS_DARK);
    world.boxShell(px - 4, SIDEWALK_Y, pz - 4, px + 4, SIDEWALK_Y, pz + 4, B.BASALT);
  }
  for (const tx of [136, 150, 162]) {
    if (world.get(tx, SIDEWALK_Y + 1, 294) === B.AIR) world.placeTree(tx, SIDEWALK_Y + 1, 294, 'oak', rng);
  }

  // Oculus subtle sculpted white ribbed wings east of One WTC
  const ox = 158, oz = 282;
  for (let i = -5; i <= 5; i++) {
    const h = Math.round(9 - Math.abs(i) * 0.9);
    for (let s = 0; s <= h; s++) {
      world.set(ox + i, y0 + s, oz - Math.round(s * 0.35), B.WHITE_ARCH);
      world.set(ox + i, y0 + s, oz + Math.round(s * 0.35), B.WHITE_ARCH);
    }
    world.set(ox + i, y0 + 1, oz, B.OFFICE_LIT);
  }
}

// =====================================================================
// HERO LANDMARK 9: NEW YORK STOCK EXCHANGE (Classical Temple Portico)
// =====================================================================
function buildNYSE(world) {
  const cx = LANDMARKS.nyse.x, cz = LANDMARKS.nyse.z;
  const y0 = SIDEWALK_Y + 1;
  world.fill(cx - 6, y0, cz - 5, cx + 6, y0 + 14, cz + 5, B.LIMESTONE);
  for (let x = cx - 5; x <= cx + 5; x += 2) {
    world.fill(x, y0, cz + 6, x, y0 + 10, cz + 6, B.LIMESTONE_FLUTED);
  }
  // Triangular pediment
  for (let r = 0; r <= 4; r++) {
    world.fill(cx - 5 + r, y0 + 11 + r, cz + 5, cx + 5 - r, y0 + 11 + r, cz + 6, B.WHITE_ARCH);
  }
  world.set(cx, y0 + 12, cz + 6, B.GOLD_TRIM);
}

// =====================================================================
// EAST RIVER BRIDGES: BROOKLYN BRIDGE & MANHATTAN BRIDGE!
// =====================================================================
function buildBrooklynAndManhattanBridges(world) {
  // Brooklyn Bridge (iconic twin Gothic stone-arch towers + catenary cables!)
  const bz = LANDMARKS.brooklynBridge.z;
  const bx0 = 236, bx1 = 285;
  const deckY = 23;
  // Approach ramps + timber promenade deck
  world.fill(bx0, deckY, bz - 4, bx1, deckY, bz + 4, B.ASPHALT);
  world.fill(bx0, deckY + 1, bz - 1, bx1, deckY + 1, bz + 1, B.OAK_PLANKS); // elevated wood walkway!
  world.fill(bx0, deckY - 1, bz - 4, bx1, deckY - 1, bz + 4, B.STEEL_BEAM);
  // Twin Gothic Stone Towers
  const towers = [248, 272];
  for (const tx of towers) {
    world.fill(tx - 1, 8, bz - 5, tx + 1, deckY + 24, bz + 5, B.GRANITE_ARCH);
    // Double pointed Gothic arches punched cleanly through!
    for (const az of [bz - 2, bz + 2]) {
      world.fill(tx - 1, deckY + 2, az - 1, tx + 1, deckY + 16, az + 1, B.AIR);
      world.set(tx - 1, deckY + 17, az, B.AIR);
      world.set(tx, deckY + 17, az, B.AIR);
      world.set(tx + 1, deckY + 17, az, B.AIR);
    }
    // Crown cornice
    world.fill(tx - 1, deckY + 25, bz - 5, tx + 1, deckY + 25, bz + 5, B.LIMESTONE);
  }
  // Parabolic Catenary Suspension Cables + Glowing Necklace Lights!
  let prevCableY = deckY + 1;
  for (let x = bx0; x <= bx1; x++) {
    let cableY;
    if (x <= towers[0]) cableY = Math.round(deckY + 1 + ((x - bx0) / (towers[0] - bx0)) ** 1.45 * 22);
    else if (x >= towers[1]) cableY = Math.round(deckY + 1 + ((bx1 - x) / (bx1 - towers[1])) ** 1.45 * 22);
    else {
      const u = (x - (towers[0] + towers[1]) / 2) / ((towers[1] - towers[0]) / 2);
      cableY = Math.round(deckY + 3 + u * u * 20);
    }
    const yLo = Math.min(prevCableY, cableY);
    const yHi = Math.max(prevCableY, cableY);
    for (const cz2 of [bz - 4, bz + 4]) {
      world.fill(x, yLo, cz2, x, yHi, cz2, B.STEEL_BEAM);
      if (x % 3 === 0) {
        world.fill(x, deckY + 1, cz2, x, cableY - 1, cz2, B.BRIDGE_CABLE);
      }
      if (x % 4 === 0 && cableY > deckY + 2) {
        world.set(x, cableY + 1, cz2, B.LANTERN); // golden necklace lights!
      }
    }
    prevCableY = cableY;
  }

  // Manhattan Steel Suspension Bridge (distinctive blue steel!)
  const mz = LANDMARKS.manhattanBridge.z;
  const mx0 = 238, mx1 = 285;
  world.fill(mx0, 22, mz - 3, mx1, 22, mz + 3, B.ASPHALT);
  world.fill(mx0, 21, mz - 3, mx1, 21, mz + 3, B.BRIDGE_BLUE);
  for (const tx of [250, 273]) {
    world.fill(tx - 1, 8, mz - 4, tx + 1, 44, mz + 4, B.BRIDGE_BLUE);
    world.fill(tx - 1, 23, mz - 2, tx + 1, 38, mz + 2, B.AIR);
    world.set(tx, 45, mz - 3, B.NEON_WHITE);
    world.set(tx, 45, mz + 3, B.NEON_WHITE);
  }
  for (let x = mx0; x <= mx1; x++) {
    let cy;
    if (x <= 250) cy = Math.round(23 + ((x - mx0) / (250 - mx0)) ** 1.35 * 20);
    else if (x >= 273) cy = Math.round(23 + ((mx1 - x) / (mx1 - 273)) ** 1.35 * 20);
    else {
      const u = (x - 261.5) / 11.5;
      cy = Math.round(24 + u * u * 19);
    }
    for (const cz2 of [mz - 3, mz + 3]) {
      world.set(x, cy, cz2, B.BRIDGE_BLUE);
      if (x % 4 === 0) world.fill(x, 23, cz2, x, cy - 1, cz2, B.STEEL_BEAM);
    }
  }
}

// =====================================================================
// HARBOR SILHOUETTE: STATUE OF LIBERTY (Liberty Island!)
// =====================================================================
function buildStatueOfLiberty(world) {
  const cx = LANDMARKS.statueOfLiberty.x;
  const cz = LANDMARKS.statueOfLiberty.z;
  // Rocky islet
  for (let dz = -10; dz <= 10; dz++) {
    for (let dx = -10; dx <= 10; dx++) {
      const d = Math.hypot(dx, dz);
      if (d < 9.5) {
        world.fill(cx + dx, 4, cz + dz, cx + dx, 15, cz + dz, d < 7.5 ? B.GRASS : B.CURB);
      }
    }
  }
  // Star fort stone pedestal
  world.fill(cx - 4, 16, cz - 4, cx + 4, 24, cz + 4, B.GRANITE_ARCH);
  world.fill(cx - 3, 25, cz - 3, cx + 3, 28, cz + 3, B.LIMESTONE);
  // Lady Liberty verdigris copper silhouette raising torch!
  world.fill(cx - 2, 29, cz - 2, cx + 2, 36, cz + 2, B.STATUE_COPPER);
  world.fill(cx - 1, 37, cz - 1, cx + 1, 41, cz + 1, B.STATUE_COPPER);
  world.set(cx, 42, cz, B.STATUE_COPPER); // head
  world.fill(cx - 2, 43, cz, cx + 2, 43, cz, B.STATUE_COPPER); // crown spikes
  world.set(cx + 2, 39, cz, B.STATUE_COPPER); // raised arm
  world.set(cx + 2, 40, cz, B.STATUE_COPPER);
  world.set(cx + 3, 41, cz, B.STATUE_COPPER);
  world.fill(cx + 3, 42, cz, cx + 3, 44, cz, B.STATUE_COPPER);
  world.set(cx + 3, 45, cz, B.GOLD_TRIM);
  world.set(cx + 3, 46, cz, B.GLOWSTONE); // glowing Liberty torch beacon!
}

// =====================================================================
// FULL WORKING UNDERGROUND SUBWAY SYSTEM (Dual Lines + 42nd St S-Shuttle!)
// =====================================================================
function buildSubwaySystem(world) {
  const fY = SUBWAY_FLOOR_Y; // 5
  const cY = SUBWAY_CEIL_Y;  // 12

  // Helper: carve twin-track NS tunnel with ballast, rails, third rail, center steel columns, concrete vault & signals
  function carveNSTunnel(centerX, z0, z1, stripeTile) {
    for (let z = z0; z <= z1; z++) {
      // Tunnel envelope
      world.fill(centerX - 4, fY, z, centerX + 4, cY, z, B.SUBWAY_CONCRETE);
      world.fill(centerX - 3, fY + 1, z, centerX + 3, cY - 1, z, B.AIR);
      // Track ballast + dual rails!
      world.fill(centerX - 3, fY, z, centerX - 1, fY, z, B.RAIL_BED);
      world.fill(centerX + 1, fY, z, centerX + 3, fY, z, B.RAIL_BED);
      world.set(centerX - 2, fY + 1, z, B.RAIL_TRACK);
      world.set(centerX + 2, fY + 1, z, B.RAIL_TRACK);
      // Center steel divider beams every 5 blocks
      if (z % 5 === 0) {
        world.fill(centerX, fY + 1, z, centerX, cY - 1, z, B.STEEL_BEAM);
      }
      // Subtle tunnel guide lights & green/red block signals!
      if (z % 18 === 0) {
        world.set(centerX - 3, cY - 1, z, B.SUBWAY_LIGHT);
        world.set(centerX + 3, cY - 1, z, B.SUBWAY_LIGHT);
      }
      if (z % 34 === 0) {
        world.set(centerX, fY + 4, z, (z % 68 === 0) ? B.SIGNAL_GREEN : B.SIGNAL_AMBER);
      }
      // Side ceramic wall accent strip near stations
      world.set(centerX - 4, fY + 4, z, stripeTile);
      world.set(centerX + 4, fY + 4, z, stripeTile);
    }
    // End bumper walls with glowing red signal stops
    for (const ez of [z0, z1]) {
      world.fill(centerX - 3, fY + 1, ez, centerX + 3, cY - 1, ez, B.SUBWAY_CONCRETE);
      world.set(centerX - 2, fY + 3, ez === z0 ? ez + 1 : ez - 1, B.SIGNAL_RED);
      world.set(centerX + 2, fY + 3, ez === z0 ? ez + 1 : ez - 1, B.SIGNAL_RED);
    }
  }

  // Carve Green Line (4/5/6 East Side / Lexington / Grand Central) & Blue Line (A/C/E Broadway / Times Sq / WTC)
  carveNSTunnel(208, SUBWAY.greenZ0, SUBWAY.greenZ1, B.SUBWAY_TILE_GREEN);
  carveNSTunnel(140, SUBWAY.blueZ0, SUBWAY.blueZ1, B.SUBWAY_TILE_BLUE);

  // Carve 42nd Street S-Shuttle Crosstown Tunnel physically linking Times Sq <-> Grand Central!
  const sz = SUBWAY.shuttleZ; // 176
  for (let x = 144; x <= 204; x++) {
    world.fill(x, fY, sz - 3, x, cY, sz + 3, B.SUBWAY_CONCRETE);
    world.fill(x, fY + 1, sz - 2, x, cY - 1, sz + 2, B.AIR);
    world.fill(x, fY, sz - 1, x, fY, sz + 1, B.RAIL_BED);
    world.set(x, fY + 1, sz, B.RAIL_TRACK);
    world.set(x, fY + 4, sz - 3, B.SUBWAY_TILE_GRAY);
    world.set(x, fY + 4, sz + 3, B.SUBWAY_TILE_GRAY);
    if (x % 12 === 0) {
      world.set(x, cY - 1, sz - 1, B.SUBWAY_LIGHT);
      world.set(x, cY - 1, sz + 1, B.SUBWAY_LIGHT);
    }
  }

  // Carve ALL 8 Full Tiled Subway Stations with Platforms, Tactile Edges, Fluorescent Strips, Maps, Turnstiles & Street Stairwells!
  for (const st of SUBWAY.stations) {
    const isGreen = st.line === '4/5/6';
    const tileStripe = isGreen ? B.SUBWAY_TILE_GREEN : B.SUBWAY_TILE_BLUE;
    const z0 = st.z - 12;
    const z1 = st.z + 12;
    const px = st.x;

    // Wide station cavern (side platforms 5 voxels wide on BOTH sides!)
    world.fill(px - 10, fY, z0 - 1, px + 10, cY + 1, z1 + 1, B.SUBWAY_TILE);
    world.fill(px - 9, fY + 1, z0, px + 9, cY, z1, B.AIR);

    // Track bed stays open down the center!
    world.fill(px - 3, fY, z0, px - 1, fY, z1, B.RAIL_BED);
    world.fill(px + 1, fY, z0, px + 3, fY, z1, B.RAIL_BED);
    for (let z = z0; z <= z1; z++) {
      world.set(px - 2, fY + 1, z, B.RAIL_TRACK);
      world.set(px + 2, fY + 1, z, B.RAIL_TRACK);
      // Colored line mosaic band along tiled walls!
      world.set(px - 10, fY + 4, z, tileStripe);
      world.set(px + 10, fY + 4, z, tileStripe);
      world.set(px - 10, fY + 5, z, tileStripe);
      world.set(px + 10, fY + 5, z, tileStripe);
      // Side platforms at Y=fY+1 with iconic bright yellow tactile edges!
      world.fill(px - 9, fY + 1, z, px - 5, fY + 1, z, B.SIDEWALK);
      world.set(px - 4, fY + 1, z, B.PLATFORM_EDGE);
      world.fill(px + 5, fY + 1, z, px + 9, fY + 1, z, B.SIDEWALK);
      world.set(px + 4, fY + 1, z, B.PLATFORM_EDGE);
      // Steel platform support columns & warm fluorescent light strips!
      if (z % 6 === 0) {
        world.fill(px - 6, fY + 2, z, px - 6, cY, z, B.STEEL_BEAM);
        world.fill(px + 6, fY + 2, z, px + 6, cY, z, B.STEEL_BEAM);
        world.fill(px, fY + 1, z, px, cY, z, B.STEEL_BEAM);
      }
      if (z % 4 === 0) {
        world.set(px - 6, cY, z, B.SUBWAY_LIGHT);
        world.set(px + 6, cY, z, B.SUBWAY_LIGHT);
      }
      // Subway maps & benches along platform walls!
      if (z === st.z - 4 || z === st.z + 4) {
        world.set(px - 9, fY + 3, z, B.SUBWAY_MAP);
        world.set(px + 9, fY + 3, z, B.SUBWAY_MAP);
        world.set(px - 8, fY + 2, z + 1, B.PARK_BENCH);
        world.set(px + 8, fY + 2, z - 1, B.PARK_BENCH);
      }
    }
    // Turnstile row along east platform entry
    for (let z = st.z - 2; z <= st.z + 2; z += 2) {
      world.set(px + 7, fY + 2, z, B.TURNSTILE);
    }

    // Open connection door from Grand Central stairwell right onto platform!
    if (st.gcLink) {
      world.fill(px + 9, fY + 2, 180, px + 11, cY - 1, 186, B.AIR);
    } else {
      // Street-level green-globe Subway Entrance Kiosk + stairs descending down!
      const ex = px - 9;
      const ez = st.z;
      if (world.getManhattanMask(ex, ez)) {
        world.fill(ex - 1, fY + 2, ez - 2, ex + 1, SIDEWALK_Y + 2, ez + 4, B.AIR);
        world.boxShell(ex - 2, fY + 2, ez - 3, ex + 2, SIDEWALK_Y, ez + 5, B.SUBWAY_TILE);
        for (let s = 0; s < 10; s++) {
          world.fill(ex - 1, SIDEWALK_Y - s, ez + 3 - Math.floor(s * 0.6), ex + 1, SIDEWALK_Y - s, ez + 3 - Math.floor(s * 0.6), B.SIDEWALK);
        }
        // Classic NYC cast-iron subway entrance globe posts!
        world.fill(ex - 2, SIDEWALK_Y + 1, ez + 5, ex - 2, SIDEWALK_Y + 3, ez + 5, B.STEEL_BEAM);
        world.fill(ex + 2, SIDEWALK_Y + 1, ez + 5, ex + 2, SIDEWALK_Y + 3, ez + 5, B.STEEL_BEAM);
        world.set(ex - 2, SIDEWALK_Y + 4, ez + 5, isGreen ? B.SIGNAL_GREEN : B.NEON_BLUE);
        world.set(ex + 2, SIDEWALK_Y + 4, ez + 5, isGreen ? B.SIGNAL_GREEN : B.NEON_BLUE);
      }
    }
  }
}
