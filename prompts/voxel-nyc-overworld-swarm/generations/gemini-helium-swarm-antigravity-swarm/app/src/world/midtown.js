import { GROUND_Y, BLOCK, AVENUES, STREETS } from '../core/contracts.js';
import { mulberry32 } from '../core/voxelStore.js';

const MIN_X = 64;
const MAX_X = 319;
const MIN_Z = 229;
const MAX_Z = 383;
const MAX_Y = 143;

function clamp(v, lo, hi) {
  return v < lo ? lo : v > hi ? hi : v;
}

function isInRangeList(val, list, minKey, maxKey, pad = 0) {
  if (!Array.isArray(list)) return false;
  for (let i = 0; i < list.length; i++) {
    const item = list[i];
    if (!item) continue;
    const lo = item[minKey] ?? item.x0 ?? item.z0 ?? item.start;
    const hi = item[maxKey] ?? item.x1 ?? item.z1 ?? item.end;
    if (typeof lo === 'number' && typeof hi === 'number') {
      if (val >= lo - pad && val <= hi + pad) return true;
    }
  }
  return false;
}

function isRoadX(x, pad = 0) {
  return isInRangeList(x, AVENUES, 'x0', 'x1', pad);
}

function isRoadZ(z, pad = 0) {
  return isInRangeList(z, STREETS, 'z0', 'z1', pad);
}

function isRoadXZ(x, z, pad = 0) {
  return isRoadX(x, pad) || isRoadZ(z, pad);
}

function safeSet(store, x, y, z, id) {
  if (x < MIN_X || x > MAX_X || z < MIN_Z || z > MAX_Z || y < 0 || y > MAX_Y) return;
  store.set(x, y, z, id);
}

function safeFillBox(store, x0, y0, z0, x1, y1, z1, id) {
  const ax0 = Math.max(MIN_X, Math.min(x0, x1));
  const ax1 = Math.min(MAX_X, Math.max(x0, x1));
  const az0 = Math.max(MIN_Z, Math.min(z0, z1));
  const az1 = Math.min(MAX_Z, Math.max(z0, z1));
  const ay0 = Math.max(0, Math.min(y0, y1));
  const ay1 = Math.min(MAX_Y, Math.max(y0, y1));
  if (ax0 > ax1 || az0 > az1 || ay0 > ay1) return;
  store.fillBox(ax0, ay0, az0, ax1, ay1, az1, id);
}

function safeFillHollowBox(store, x0, y0, z0, x1, y1, z1, wallId, floorId = wallId, roofId = wallId) {
  const ax0 = Math.max(MIN_X, Math.min(x0, x1));
  const ax1 = Math.min(MAX_X, Math.max(x0, x1));
  const az0 = Math.max(MIN_Z, Math.min(z0, z1));
  const az1 = Math.min(MAX_Z, Math.max(z0, z1));
  const ay0 = Math.max(0, Math.min(y0, y1));
  const ay1 = Math.min(MAX_Y, Math.max(y0, y1));
  if (ax0 > ax1 || az0 > az1 || ay0 > ay1) return;
  store.fillHollowBox(ax0, ay0, az0, ax1, ay1, az1, wallId, floorId, roofId);
}

function safeAddLight(store, x, y, z, r, g, b, intensity, radius, flicker = 0) {
  if (typeof store.addLight === 'function') {
    store.addLight({ x, y, z, r, g, b, intensity, radius, flicker, police: false });
  }
}

function pickWindow(rng, litProb = 0.35, warmRatio = 0.72) {
  if (rng() < litProb) {
    return rng() < warmRatio ? BLOCK.WINDOW_LIT_WARM : BLOCK.WINDOW_LIT_COOL;
  }
  return BLOCK.WINDOW_DARK;
}

function clearAndPave(store, x0, z0, x1, z1, blockId = BLOCK.SIDEWALK) {
  safeFillBox(store, x0, GROUND_Y, z0, x1, GROUND_Y, z1, blockId);
  safeFillBox(store, x0, GROUND_Y + 1, z0, x1, GROUND_Y + 10, z1, BLOCK.AIR);
}

function addStreetLamp(store, x, z, height = 5) {
  if (isRoadXZ(x, z)) return;
  for (let y = GROUND_Y + 1; y < GROUND_Y + height; y++) {
    safeSet(store, x, y, z, BLOCK.STEEL_DARK);
  }
  safeSet(store, x, GROUND_Y + height, z, BLOCK.LAMP_GLOW);
}

function addTree(store, cx, cz, rng, leafId = null, height = 4) {
  if (isRoadXZ(cx, cz)) return;
  const leafPalette = [
    BLOCK.OAK_LEAVES,
    BLOCK.OAK_LEAVES,
    BLOCK.AUTUMN_LEAVES_GOLD,
    BLOCK.AUTUMN_LEAVES_RED,
    BLOCK.CHERRY_LEAVES,
    BLOCK.PINE_LEAVES,
  ];
  const leaves = leafId ?? leafPalette[Math.floor(rng() * leafPalette.length)];
  const trunk = leaves === BLOCK.CHERRY_LEAVES ? BLOCK.BIRCH_LOG : BLOCK.OAK_LOG;
  for (let y = GROUND_Y + 1; y <= GROUND_Y + height; y++) {
    safeSet(store, cx, y, cz, trunk);
  }
  const topY = GROUND_Y + height;
  for (let dy = -1; dy <= 2; dy++) {
    const rad = dy === 2 ? 1 : dy === 1 ? 2 : 2;
    for (let dx = -rad; dx <= rad; dx++) {
      for (let dz = -rad; dz <= rad; dz++) {
        const dist = Math.abs(dx) + Math.abs(dz);
        if (dy === 2 && dist > 1) continue;
        if (dy === 1 && Math.abs(dx) === 2 && Math.abs(dz) === 2) continue;
        if (dy === -1 && Math.abs(dx) === 2 && Math.abs(dz) === 2) continue;
        if (dx === 0 && dz === 0 && dy <= 0) continue;
        if (rng() < 0.08 && dist >= 2) continue;
        const tx = cx + dx;
        const tz = cz + dz;
        if (tx >= MIN_X && tx <= MAX_X && tz >= MIN_Z && tz <= MAX_Z && !isRoadXZ(tx, tz)) {
          store.setIfAir(tx, topY + dy, tz, leaves);
        }
      }
    }
  }
}

function addWaterTower(store, cx, y0, cz) {
  // 4 steel legs
  safeFillBox(store, cx - 1, y0, cz - 1, cx - 1, y0 + 2, cz - 1, BLOCK.STEEL_DARK);
  safeFillBox(store, cx + 1, y0, cz - 1, cx + 1, y0 + 2, cz - 1, BLOCK.STEEL_DARK);
  safeFillBox(store, cx - 1, y0, cz + 1, cx - 1, y0 + 2, cz + 1, BLOCK.STEEL_DARK);
  safeFillBox(store, cx + 1, y0, cz + 1, cx + 1, y0 + 2, cz + 1, BLOCK.STEEL_DARK);
  // wooden barrel tank
  safeFillBox(store, cx - 1, y0 + 3, cz - 1, cx + 1, y0 + 5, cz + 1, BLOCK.WOOD_PLANKS);
  safeSet(store, cx, y0 + 4, cz, BLOCK.WOOD_PLANKS);
  // iron bands on edges
  for (const dz of [-1, 1]) {
    for (const dx of [-1, 1]) {
      safeSet(store, cx + dx, y0 + 3, cz + dz, BLOCK.STEEL_DARK);
    }
  }
  // conical roof
  safeFillBox(store, cx - 1, y0 + 6, cz - 1, cx + 1, y0 + 6, cz + 1, BLOCK.CONCRETE_DARK);
  safeSet(store, cx, y0 + 7, cz, BLOCK.CONCRETE_DARK);
  safeSet(store, cx, y0 + 8, cz, BLOCK.STEEL_DARK);
}

function addRooftopDetails(store, x0, z0, x1, z1, roofY, rng, allowHelipad = false) {
  const w = x1 - x0 + 1;
  const d = z1 - z0 + 1;
  if (w < 6 || d < 6 || roofY + 6 > MAX_Y) return;

  // Parapet rim
  for (let x = x0; x <= x1; x++) {
    safeSet(store, x, roofY + 1, z0, BLOCK.CONCRETE_DARK);
    safeSet(store, x, roofY + 1, z1, BLOCK.CONCRETE_DARK);
  }
  for (let z = z0; z <= z1; z++) {
    safeSet(store, x0, roofY + 1, z, BLOCK.CONCRETE_DARK);
    safeSet(store, x1, roofY + 1, z, BLOCK.CONCRETE_DARK);
  }

  if (allowHelipad && w >= 10 && d >= 10 && rng() < 0.35) {
    const cx = Math.floor((x0 + x1) / 2);
    const cz = Math.floor((z0 + z1) / 2);
    safeFillBox(store, cx - 3, roofY, cz - 3, cx + 3, roofY, cz + 3, BLOCK.CONCRETE_DARK);
    safeFillBox(store, cx - 3, roofY, cz - 3, cx + 3, roofY, cz - 3, BLOCK.NEON_GOLD);
    safeFillBox(store, cx - 3, roofY, cz + 3, cx + 3, roofY, cz + 3, BLOCK.NEON_GOLD);
    safeFillBox(store, cx - 3, roofY, cz - 3, cx - 3, roofY, cz + 3, BLOCK.NEON_GOLD);
    safeFillBox(store, cx + 3, roofY, cz - 3, cx + 3, roofY, cz + 3, BLOCK.NEON_GOLD);
    // Crisp white H
    safeFillBox(store, cx - 1, roofY, cz - 2, cx - 1, roofY, cz + 2, BLOCK.NEON_WHITE);
    safeFillBox(store, cx + 1, roofY, cz - 2, cx + 1, roofY, cz + 2, BLOCK.NEON_WHITE);
    safeSet(store, cx, roofY, cz, BLOCK.NEON_WHITE);
    safeSet(store, cx - 3, roofY + 1, cz - 3, BLOCK.NEON_RED);
    safeSet(store, cx + 3, roofY + 1, cz - 3, BLOCK.NEON_RED);
    safeSet(store, cx - 3, roofY + 1, cz + 3, BLOCK.NEON_RED);
    safeSet(store, cx + 3, roofY + 1, cz + 3, BLOCK.NEON_RED);
    return;
  }

  // Mechanical bulkhead
  const bx0 = x0 + 2;
  const bz0 = z0 + 2;
  const bx1 = Math.min(x1 - 2, bx0 + Math.max(3, Math.floor(w * 0.4)));
  const bz1 = Math.min(z1 - 2, bz0 + Math.max(3, Math.floor(d * 0.4)));
  const bh = 2 + Math.floor(rng() * 3);
  safeFillBox(store, bx0, roofY + 1, bz0, bx1, roofY + bh, bz1, BLOCK.CONCRETE_LIGHT);
  safeFillBox(store, bx0, roofY + bh, bz0, bx1, roofY + bh, bz1, BLOCK.CONCRETE_DARK);

  // HVAC units
  if (w >= 9 && d >= 9) {
    safeFillBox(store, x1 - 4, roofY + 1, z1 - 4, x1 - 2, roofY + 2, z1 - 2, BLOCK.STEEL_DARK);
    safeSet(store, x1 - 3, roofY + 2, z1 - 3, BLOCK.STEEL_BRIGHT);
  }

  // Classic NYC wooden water tower
  if (w >= 8 && d >= 8 && roofY + 9 <= MAX_Y && rng() < 0.45) {
    addWaterTower(store, x1 - 3, roofY + 1, z0 + 3);
  }

  // Antenna / mast
  if (rng() < 0.45 && roofY + 12 <= MAX_Y) {
    const ax = Math.floor((x0 + x1) / 2);
    const az = Math.floor((z0 + z1) / 2);
    const ah = 5 + Math.floor(rng() * 6);
    safeFillBox(store, ax, roofY + bh + 1, az, ax, roofY + bh + ah, az, BLOCK.STEEL_BRIGHT);
    safeSet(store, ax, roofY + bh + ah + 1, az, rng() < 0.7 ? BLOCK.NEON_RED : BLOCK.NEON_WHITE);
  }
}

// =========================================================================
// 1. EMPIRE STATE BUILDING (x = 200..226, z = 326..350, height y = 136!)
// =========================================================================
function buildEmpireStateBuilding(store) {
  const rng = mulberry32(19310501);
  const cx = 213;
  const cz = 338;

  // Granite sidewalk podium base
  safeFillBox(store, 198, GROUND_Y, 325, 227, GROUND_Y, 351, BLOCK.GRANITE);

  const fillArtDecoTier = (x0, z0, x1, z1, y0, y1, notchCorners, windowLitProb, spandrelId = BLOCK.LIMESTONE) => {
    for (let y = y0; y <= y1; y++) {
      const isBand = y === y0 || y === y1 || ((y - y0) % 4 === 0);
      for (let x = x0; x <= x1; x++) {
        for (let z = z0; z <= z1; z++) {
          const onEdge = x === x0 || x === x1 || z === z0 || z === z1;
          if (!onEdge) continue;
          const dxCorner = Math.min(x - x0, x1 - x);
          const dzCorner = Math.min(z - z0, z1 - z);
          if (notchCorners && dxCorner === 0 && dzCorner === 0) continue;

          // Recessed notch interior wall
          const inNotchAdj = notchCorners && ((dxCorner === 1 && dzCorner === 0) || (dxCorner === 0 && dzCorner === 1));
          const isCorner = dxCorner <= 1 && dzCorner <= 1;

          if (isCorner || inNotchAdj) {
            safeSet(store, x, y, z, isBand ? BLOCK.GRANITE : BLOCK.LIMESTONE);
            continue;
          }

          const along = (z === z0 || z === z1) ? (x - x0) : (z - z0);
          const isPier = along % 2 === 0;
          if (isPier) {
            // Iconic vertical limestone piers with bright aluminum strips
            safeSet(store, x, y, z, (along % 4 === 0 && y > 22) ? BLOCK.STEEL_BRIGHT : BLOCK.LIMESTONE);
          } else if (isBand) {
            safeSet(store, x, y, z, spandrelId);
          } else {
            safeSet(store, x, y, z, pickWindow(rng, windowLitProb, 0.78));
          }
        }
      }
      // Solid interior floors & dark core to seal gaps from notched corners
      if (y === y0 || y === y1) {
        safeFillBox(store, x0 + 1, y, z0 + 1, x1 - 1, y, z1 - 1, BLOCK.LIMESTONE);
      } else if (notchCorners) {
        // Fill notched corner diagonal wall
        for (const [nx, nz] of [[x0 + 1, z0 + 1], [x1 - 1, z0 + 1], [x0 + 1, z1 - 1], [x1 - 1, z1 - 1]]) {
          safeSet(store, nx, y, nz, BLOCK.LIMESTONE);
        }
      }
    }
    // Seal solid box slightly inset so zero daylight leaks
    safeFillBox(store, x0 + 2, y0, z0 + 2, x1 - 2, y1, z1 - 2, BLOCK.CONCRETE_DARK);
  };

  // Grand 5-story limestone podium (x = 200..226, z = 326..350, y = 14..21)
  fillArtDecoTier(200, 326, 226, 350, GROUND_Y + 1, 22, false, 0.45, BLOCK.GRANITE);
  // Warm gold Art Deco entrance portals on 34th St (north), 5th Ave (east), & south
  for (let x = 210; x <= 216; x++) {
    safeFillBox(store, x, 15, 326, x, 19, 326, x === 210 || x === 216 ? BLOCK.GOLD_METAL : BLOCK.WINDOW_LIT_WARM);
    safeFillBox(store, x, 15, 350, x, 19, 350, x === 210 || x === 216 ? BLOCK.GOLD_METAL : BLOCK.WINDOW_LIT_WARM);
  }
  for (let z = 335; z <= 341; z++) {
    safeFillBox(store, 226, 15, z, 226, 19, z, z === 335 || z === 341 ? BLOCK.GOLD_METAL : BLOCK.WINDOW_LIT_WARM);
    safeFillBox(store, 200, 15, z, 200, 19, z, z === 335 || z === 341 ? BLOCK.GOLD_METAL : BLOCK.WINDOW_LIT_WARM);
  }
  // Ornate podium parapet & golden trim
  safeFillBox(store, 200, 22, 326, 226, 22, 350, BLOCK.LIMESTONE);
  safeFillBox(store, 201, 23, 327, 225, 23, 349, BLOCK.GRANITE);

  // Setback Tier 1: y = 24..42
  fillArtDecoTier(202, 328, 224, 348, 24, 42, true, 0.40, BLOCK.LIMESTONE);
  // Flanking side wings for authentic ESB silhouette (slightly wider E-W)
  fillArtDecoTier(201, 333, 225, 343, 24, 52, false, 0.36, BLOCK.LIMESTONE);

  // Setback Tier 2: y = 43..72
  fillArtDecoTier(204, 330, 222, 346, 43, 72, true, 0.38, BLOCK.LIMESTONE);
  // Central vertical fluted ribbon bands rising up N/S/E/W faces
  for (let y = 24; y <= 92; y++) {
    safeSet(store, cx - 2, y, 330, BLOCK.STEEL_BRIGHT);
    safeSet(store, cx + 2, y, 330, BLOCK.STEEL_BRIGHT);
    safeSet(store, cx - 2, y, 346, BLOCK.STEEL_BRIGHT);
    safeSet(store, cx + 2, y, 346, BLOCK.STEEL_BRIGHT);
  }

  // Setback Tier 3: y = 73..92
  fillArtDecoTier(206, 332, 220, 344, 73, 92, true, 0.42, BLOCK.STEEL_BRIGHT);

  // Setback Tier 4 (86th Floor Observation Deck Shoulder): y = 93..108
  fillArtDecoTier(208, 334, 218, 342, 93, 106, true, 0.50, BLOCK.LIMESTONE);

  // Glowing 86th Floor Observation Deck wrap-around (y = 107..109)
  safeFillBox(store, 208, 107, 334, 218, 107, 342, BLOCK.LIMESTONE);
  for (let x = 209; x <= 217; x++) {
    for (let z = 335; z <= 341; z++) {
      const edge = x === 209 || x === 217 || z === 335 || z === 341;
      if (edge) {
        safeSet(store, x, 108, z, (x + z) % 2 === 0 ? BLOCK.WINDOW_LIT_COOL : BLOCK.GLASS_CLEAR);
        safeSet(store, x, 109, z, BLOCK.NEON_GOLD);
      } else {
        safeSet(store, x, 108, z, BLOCK.LIMESTONE);
      }
    }
  }
  // Golden corner floodlight accents around observation terrace
  for (const [fx, fz] of [[208, 334], [218, 334], [208, 342], [218, 342]]) {
    safeSet(store, fx, 108, fz, BLOCK.NEON_WHITE);
  }

  // Iconic Art Deco Mooring Mast (y = 110..122)
  for (let y = 110; y <= 122; y++) {
    const r = y < 115 ? 3 : y < 119 ? 2 : 1;
    const isLightBand = y === 112 || y === 116 || y === 120;
    for (let dx = -r; dx <= r; dx++) {
      for (let dz = -r; dz <= r; dz++) {
        if (Math.abs(dx) === r && Math.abs(dz) === r && r >= 2) continue;
        const onRim = Math.abs(dx) === r || Math.abs(dz) === r;
        let mat = BLOCK.STEEL_BRIGHT;
        if (onRim) {
          if (isLightBand) {
            mat = y === 116 ? BLOCK.NEON_GOLD : BLOCK.WINDOW_LIT_COOL;
          } else if (dx === 0 || dz === 0) {
            mat = BLOCK.STEEL_BRIGHT;
          } else {
            mat = BLOCK.WINDOW_LIT_WARM;
          }
        }
        safeSet(store, cx + dx, y, cz + dz, mat);
      }
    }
  }
  // Golden mast crown collar
  safeFillBox(store, cx - 1, 122, cz - 1, cx + 1, 122, cz + 1, BLOCK.NEON_GOLD);

  // Gleaming Needle Spire (y = 123..135) + Aviation Beacon (y = 136)
  for (let y = 123; y <= 134; y++) {
    safeSet(store, cx, y, cz, BLOCK.STEEL_BRIGHT);
    if (y === 126 || y === 130) {
      safeSet(store, cx - 1, y, cz, BLOCK.STEEL_BRIGHT);
      safeSet(store, cx + 1, y, cz, BLOCK.STEEL_BRIGHT);
      safeSet(store, cx, y, cz - 1, BLOCK.STEEL_BRIGHT);
      safeSet(store, cx, y, cz + 1, BLOCK.STEEL_BRIGHT);
    }
  }
  safeSet(store, cx, 134, cz, BLOCK.NEON_WHITE);
  safeSet(store, cx, 135, cz, BLOCK.NEON_RED);
  safeSet(store, cx, 136, cz, BLOCK.NEON_RED);

  // Dramatic Empire State Crown Lights
  safeAddLight(store, cx, 114, cz, 1.0, 0.85, 0.52, 2.2, 34);
  safeAddLight(store, cx, 108, cz - 6, 0.72, 0.88, 1.0, 1.4, 24);
  safeAddLight(store, cx, 135, cz, 1.0, 0.18, 0.15, 2.0, 26, 0.35);
  safeAddLight(store, cx, 19, 324, 1.0, 0.82, 0.45, 1.4, 18);

  // Sidewalk lamp posts along 34th St & 5th Ave
  for (const lx of [203, 213, 223]) addStreetLamp(store, lx, 325, 4);
  for (const lz of [330, 338, 346]) addStreetLamp(store, 227, lz, 4);

  store.landmarks.midtown.empireState = { x: cx, y: 136, z: cz, baseY: 14 };
}

// =========================================================================
// 2. CHRYSLER BUILDING (x = 264..284, z = 294..316, height y = 126!)
// =========================================================================
function buildChryslerBuilding(store) {
  const rng = mulberry32(19300527);
  const cx = 274;
  const cz = 305;

  safeFillBox(store, 263, GROUND_Y, 293, 285, GROUND_Y, 317, BLOCK.GRANITE);

  // Sleek Art Deco Podium (y = 15..24)
  for (let y = GROUND_Y + 1; y <= 24; y++) {
    for (let x = 264; x <= 284; x++) {
      for (let z = 294; z <= 316; z++) {
        const edge = x === 264 || x === 284 || z === 294 || z === 316;
        if (!edge) continue;
        const along = (z === 294 || z === 316) ? (x - 264) : (z - 294);
        if (y <= 19 && along >= 8 && along <= 12) {
          // Dramatic Art Deco triangular gold-framed lobby portal
          safeSet(store, x, y, z, (along === 8 || along === 12 || y === 19) ? BLOCK.GOLD_METAL : BLOCK.WINDOW_LIT_WARM);
        } else if (y === 24 || y === 20) {
          safeSet(store, x, y, z, BLOCK.CONCRETE_DARK);
        } else if (along % 2 === 0) {
          safeSet(store, x, y, z, y < 18 ? BLOCK.GRANITE : BLOCK.LIMESTONE);
        } else {
          safeSet(store, x, y, z, pickWindow(rng, 0.38, 0.8));
        }
      }
    }
    safeFillBox(store, 265, y, 295, 283, y, 315, BLOCK.CONCRETE_DARK);
  }

  // Lower stepped white-brick & dark-stripe shaft (y = 25..50)
  const buildChryslerShaft = (x0, z0, x1, z1, y0, y1, litProb) => {
    for (let y = y0; y <= y1; y++) {
      for (let x = x0; x <= x1; x++) {
        for (let z = z0; z <= z1; z++) {
          const edge = x === x0 || x === x1 || z === z0 || z === z1;
          if (!edge) continue;
          const dxC = Math.min(x - x0, x1 - x);
          const dzC = Math.min(z - z0, z1 - z);
          // Crisp dark granite Art Deco corner bands
          if (dxC <= 1 && dzC <= 1) {
            safeSet(store, x, y, z, (y % 2 === 0) ? BLOCK.CONCRETE_DARK : BLOCK.LIMESTONE);
            continue;
          }
          const along = (z === z0 || z === z1) ? (x - x0) : (z - z0);
          if (along % 2 === 0) {
            safeSet(store, x, y, z, BLOCK.CONCRETE_LIGHT);
          } else {
            safeSet(store, x, y, z, pickWindow(rng, litProb, 0.78));
          }
        }
      }
      safeFillBox(store, x0 + 1, y, z0 + 1, x1 - 1, y, z1 - 1, BLOCK.CONCRETE_DARK);
    }
  };

  buildChryslerShaft(266, 296, 282, 314, 25, 48, 0.36);

  // Iconic Chrysler Eagle / Hubcap Corner Gargoyle Accents at y = 49
  for (const [ex, ez] of [[265, 295], [283, 295], [265, 315], [283, 315]]) {
    const sx = ex < cx ? -1 : 1;
    const sz = ez < cz ? -1 : 1;
    safeSet(store, ex, 48, ez, BLOCK.STEEL_BRIGHT);
    safeSet(store, ex + sx, 49, ez + sz, BLOCK.STEEL_BRIGHT);
    safeSet(store, ex, 49, ez, BLOCK.STEEL_BRIGHT);
  }

  // Main upper Art Deco shaft (y = 49..84)
  buildChryslerShaft(268, 298, 280, 312, 49, 84, 0.40);
  // Subtle Art Deco black-and-white chevron trim collar at y = 68 & 84
  for (let x = 268; x <= 280; x++) {
    for (const z of [298, 312]) {
      safeSet(store, x, 68, z, (x % 2 === 0) ? BLOCK.CONCRETE_DARK : BLOCK.STEEL_BRIGHT);
      safeSet(store, x, 84, z, BLOCK.STEEL_BRIGHT);
    }
  }
  for (let z = 298; z <= 312; z++) {
    for (const x of [268, 280]) {
      safeSet(store, x, 68, z, (z % 2 === 0) ? BLOCK.CONCRETE_DARK : BLOCK.STEEL_BRIGHT);
      safeSet(store, x, 84, z, BLOCK.STEEL_BRIGHT);
    }
  }
  // Upper corner eagle fins at y = 78
  for (const [ex, ez] of [[267, 297], [281, 297], [267, 313], [281, 313]]) {
    const sx = ex < cx ? -1 : 1;
    const sz = ez < cz ? -1 : 1;
    safeSet(store, ex, 77, ez, BLOCK.STEEL_BRIGHT);
    safeSet(store, ex + sx, 78, ez + sz, BLOCK.STEEL_BRIGHT);
  }

  // WORLD-FAMOUS GLEAMING STAINLESS-STEEL TERRACED SUNBURST CROWN (y = 85..112)
  const crownTiers = [
    { y0: 85, y1: 90, r: 6 },
    { y0: 91, y1: 96, r: 5 },
    { y0: 97, y1: 101, r: 4 },
    { y0: 102, y1: 106, r: 3 },
    { y0: 107, y1: 110, r: 2 },
    { y0: 111, y1: 112, r: 1 },
  ];

  for (let t = 0; t < crownTiers.length; t++) {
    const { y0, y1, r } = crownTiers[t];
    const h = y1 - y0 + 1;
    for (let y = y0; y <= y1; y++) {
      const frac = (y - y0) / Math.max(1, h - 1);
      // Curved arch taper on top row of each tier
      const archInset = frac > 0.78 && r >= 3 ? 1 : 0;
      const curR = r - archInset;
      for (let dx = -curR; dx <= curR; dx++) {
        for (let dz = -curR; dz <= curR; dz++) {
          const isCorner = Math.abs(dx) === curR && Math.abs(dz) === curR && curR >= 2;
          if (isCorner) continue;
          const onOuter = Math.abs(dx) === curR || Math.abs(dz) === curR;
          if (!onOuter) {
            safeSet(store, cx + dx, y, cz + dz, BLOCK.STEEL_BRIGHT);
            continue;
          }
          // Signature radiating triangular sunburst glowing windows!
          const along = Math.abs(dx) === curR ? Math.abs(dz) : Math.abs(dx);
          const isSunWindow = y > y0 && y < y1 && along <= curR - 1 && ((along + (y - y0)) % 2 === 0);
          if (isSunWindow) {
            safeSet(store, cx + dx, y, cz + dz, (y === y0 + 1 || along === 0) ? BLOCK.NEON_WHITE : BLOCK.WINDOW_LIT_WARM);
          } else {
            safeSet(store, cx + dx, y, cz + dz, BLOCK.STEEL_BRIGHT);
          }
        }
      }
    }
  }

  // Razor-sharp gleaming needle spire (y = 113..126)
  for (let y = 113; y <= 125; y++) {
    safeSet(store, cx, y, cz, BLOCK.STEEL_BRIGHT);
  }
  safeSet(store, cx, 126, cz, BLOCK.NEON_WHITE);

  // Gleaming Chrysler sunrise/night crown lights
  safeAddLight(store, cx, 98, cz - 7, 1.0, 0.94, 0.80, 2.2, 32);
  safeAddLight(store, cx, 98, cz + 7, 1.0, 0.94, 0.80, 1.8, 28);
  safeAddLight(store, cx, 125, cz, 1.0, 0.96, 0.90, 1.8, 24);
  safeAddLight(store, cx, 19, 293, 1.0, 0.85, 0.50, 1.3, 16);

  store.landmarks.midtown.chrysler = { x: cx, y: 126, z: cz, baseY: 14 };
}

// =========================================================================
// 3. TIMES SQUARE: One Times Square, TKTS Red Steps & Neon Wall Canyon
// =========================================================================
function paintBillboardPattern(store, x, y0, z, width, height, axis, facingSign, style, rng) {
  // Bold, coherent rectangular LED screen panels with dark steel bezels (no 1x1 checkerboard confetti!)
  // axis = 'x' means billboard lies along X (facing +/-Z); 'z' means along Z (facing +/-X)
  void rng;

  // Crisp 7x6 pixel-art heart bitmap (centered inside screen)
  const heart = [
    '0110110',
    '1111111',
    '1111111',
    '0111110',
    '0011100',
    '0001000',
  ];

  // Bold 13x5 "NYC" pixel font bitmap
  const nycText = [
    '1001010100111',
    '1101010101000',
    '1011001001000',
    '1001001001000',
    '1001001000111',
  ];

  // Keep text reading left-to-right from viewer side:
  // South face (+Z, looking -Z): +X is viewer-right -> normal
  // North face (-Z, looking +Z): +X is viewer-left -> mirror
  // West face (-X, looking +X): +Z is viewer-right -> normal
  // East face (+X, looking -X): +Z is viewer-left -> mirror
  const mirrorU = (axis === 'x' && facingSign < 0) || (axis === 'z' && facingSign > 0);

  for (let u = 0; u < width; u++) {
    for (let v = 0; v < height; v++) {
      const border = u === 0 || u === width - 1 || v === 0 || v === height - 1;
      let col = BLOCK.STEEL_DARK;

      if (!border) {
        const uu = u - 1;
        const vv = v - 1;
        const iw = Math.max(1, width - 2);
        const ih = Math.max(1, height - 2);
        const innerFrame = uu === 0 || uu === iw - 1 || vv === 0 || vv === ih - 1;
        const yf = ih > 1 ? vv / (ih - 1) : 0.5;
        const xf = iw > 1 ? uu / (iw - 1) : 0.5;

        switch (style % 6) {
          case 0: {
            // Bold solid CYAN LED screen with crisp WHITE "NYC" glyph (or solid white band if narrow)
            col = innerFrame ? BLOCK.NEON_WHITE : BLOCK.NEON_CYAN;
            if (iw >= 13 && ih >= 7) {
              const ox = Math.floor((iw - 13) / 2);
              const oy = Math.floor((ih - 5) / 2);
              const rawTx = uu - ox;
              const tx = mirrorU ? (12 - rawTx) : rawTx;
              const ty = 4 - (vv - oy);
              if (rawTx >= 0 && rawTx < 13 && ty >= 0 && ty < 5 && nycText[ty][tx] === '1') {
                col = BLOCK.NEON_WHITE;
              } else {
                col = BLOCK.NEON_CYAN;
              }
            } else if (vv === Math.floor(ih / 2) || vv === Math.floor(ih / 2) - 1) {
              col = BLOCK.NEON_WHITE;
            }
            break;
          }
          case 1: {
            // Classic solid RED Broadway marquee screen with bold GOLD inner frame & white center band
            if (innerFrame) {
              col = BLOCK.NEON_GOLD;
            } else if (vv === Math.floor(ih / 2) || (ih >= 8 && vv === Math.floor(ih / 2) - 1)) {
              col = BLOCK.NEON_WHITE;
            } else if (vv === 1 || vv === ih - 2) {
              col = BLOCK.NEON_GOLD;
            } else {
              col = BLOCK.NEON_RED;
            }
            break;
          }
          case 2: {
            // Iconic solid WHITE screen with bold crisp RED pixel heart!
            col = BLOCK.NEON_WHITE;
            if (iw >= 7 && ih >= 6) {
              const ox = Math.floor((iw - 7) / 2);
              const oy = Math.floor((ih - 6) / 2);
              const hx = uu - ox;
              const hy = 5 - (vv - oy);
              if (hx >= 0 && hx < 7 && hy >= 0 && hy < 6 && heart[hy][hx] === '1') {
                col = BLOCK.NEON_RED;
              }
            } else if (Math.abs(xf - 0.5) < 0.25 && Math.abs(yf - 0.5) < 0.28) {
              col = BLOCK.NEON_RED;
            }
            break;
          }
          case 3: {
            // Ultra-bold modern split color-block screen (MAGENTA top / WHITE band / CYAN bottom)
            if (yf > 0.56) col = BLOCK.NEON_MAGENTA;
            else if (yf > 0.42) col = BLOCK.NEON_WHITE;
            else col = BLOCK.NEON_CYAN;
            break;
          }
          case 4: {
            // Sleek dark NASDAQ-style board with solid ascending NEON_GREEN & NEON_GOLD bars
            col = BLOCK.CONCRETE_DARK;
            if (vv === ih - 1) {
              col = BLOCK.NEON_WHITE;
            } else if (vv === 0) {
              col = BLOCK.NEON_GOLD;
            } else {
              const barIdx = Math.floor(uu / 2);
              const barH = Math.max(2, Math.floor(((barIdx % 4) + 1) / 4 * (ih - 2)));
              if (vv >= 1 && vv <= barH && uu % 2 === 0) {
                col = barIdx % 2 === 0 ? BLOCK.NEON_GREEN : BLOCK.NEON_CYAN;
              }
            }
            break;
          }
          default: {
            // Cohesive retro-modern sunset horizon screen (MAGENTA -> RED -> GOLD -> glowing WHITE sun)
            if (yf > 0.72) col = BLOCK.NEON_MAGENTA;
            else if (yf > 0.45) col = BLOCK.NEON_RED;
            else col = BLOCK.NEON_GOLD;
            const dSun = Math.hypot((xf - 0.5) * 1.4, yf - 0.42);
            if (dSun < 0.26) col = BLOCK.NEON_WHITE;
            break;
          }
        }
      }
      const bx = axis === 'x' ? x + u : x;
      const bz = axis === 'z' ? z + u : z;
      safeSet(store, bx, y0 + v, bz, col);
    }
  }
}

function buildTimesSquare(store) {
  const rng = mulberry32(42470001);

  // --- ONE TIMES SQUARE (wedge tower x = 166..184, z = 294..312, height y = 70 + Ball y = 84) ---
  safeFillBox(store, 165, GROUND_Y, 293, 187, GROUND_Y, 318, BLOCK.GRANITE);

  for (let y = GROUND_Y + 1; y <= 68; y++) {
    // Iconic narrow bow pointing North toward 42nd St / TKTS
    const northHalfWidth = y < 48 ? 6 : 5;
    const southHalfWidth = y < 48 ? 9 : 7;
    const zEnd = y < 48 ? 312 : 309;
    const zStart = 294;
    for (let z = zStart; z <= zEnd; z++) {
      const t = (z - zStart) / Math.max(1, zEnd - zStart);
      const halfW = Math.round(northHalfWidth + (southHalfWidth - northHalfWidth) * t);
      const lx = 175 - halfW;
      const rx = 175 + halfW;
      safeFillBox(store, lx, y, z, rx, y, z, BLOCK.CONCRETE_DARK);
    }
  }

  // Wrap bold, coherent multi-story LED billboards on ALL 4 SIDES of One Times Square!
  const panels = [
    { y0: 19, h: 9, northStyle: 1, southStyle: 0, sideA: BLOCK.NEON_CYAN, sideB: BLOCK.NEON_WHITE },
    { y0: 29, h: 10, northStyle: 2, southStyle: 3, sideA: BLOCK.NEON_MAGENTA, sideB: BLOCK.NEON_GOLD },
    { y0: 40, h: 9, northStyle: 0, southStyle: 5, sideA: BLOCK.NEON_RED, sideB: BLOCK.NEON_GOLD },
    { y0: 50, h: 9, northStyle: 3, southStyle: 2, sideA: BLOCK.NEON_CYAN, sideB: BLOCK.NEON_MAGENTA },
    { y0: 60, h: 8, northStyle: 5, southStyle: 1, sideA: BLOCK.NEON_GOLD, sideB: BLOCK.NEON_WHITE },
  ];
  for (const p of panels) {
    const isLower = p.y0 < 48;
    const northW = isLower ? 13 : 11;
    const northX = 175 - Math.floor(northW / 2);
    paintBillboardPattern(store, northX, p.y0, 294, northW, p.h, 'x', -1, p.northStyle, rng);

    // SOUTH face (facing Broadway/7th camera!) — NO blank dark concrete slab!
    const southZ = isLower ? 312 : 309;
    const southW = isLower ? 19 : 15;
    const southX = 175 - Math.floor(southW / 2);
    paintBillboardPattern(store, southX, p.y0, southZ, southW, p.h, 'x', 1, p.southStyle, rng);

    // Full-length coherent East & West wedge side wraps (solid bold color-block screens w/ dark bezels!)
    const zEnd = isLower ? 312 : 309;
    const nHW = isLower ? 6 : 5;
    const sHW = isLower ? 9 : 7;
    for (let z = 295; z < zEnd; z++) {
      const t = (z - 294) / Math.max(1, zEnd - 294);
      const halfW = Math.round(nHW + (sHW - nHW) * t);
      // Split each side cleanly into 2 bold rectangular screens along Z separated by a dark bezel
      const midZ = Math.floor((295 + zEnd) / 2);
      const isZBezel = z === 295 || z === zEnd - 1 || z === midZ;
      for (let v = 0; v < p.h; v++) {
        const isYBezel = v === 0 || v === p.h - 1;
        let colW = BLOCK.STEEL_DARK;
        let colE = BLOCK.STEEL_DARK;
        if (!isZBezel && !isYBezel) {
          const isStripe = v === Math.floor(p.h / 2);
          colW = z < midZ ? (isStripe ? BLOCK.NEON_WHITE : p.sideA) : (isStripe ? BLOCK.NEON_WHITE : p.sideB);
          colE = z < midZ ? (isStripe ? BLOCK.NEON_WHITE : p.sideB) : (isStripe ? BLOCK.NEON_WHITE : p.sideA);
        }
        safeSet(store, 175 - halfW, p.y0 + v, z, colW);
        safeSet(store, 175 + halfW, p.y0 + v, z, colE);
      }
    }
  }
  // Iconic glowing news ticker ribbon wrapping ALL 4 lower sides at y = 17..18!
  for (let x = 168; x <= 182; x++) {
    safeSet(store, x, 17, 294, BLOCK.NEON_GOLD);
    safeSet(store, x, 18, 294, x % 4 === 0 ? BLOCK.NEON_WHITE : BLOCK.NEON_RED);
  }
  for (let x = 166; x <= 184; x++) {
    safeSet(store, x, 17, 312, BLOCK.NEON_GOLD);
    safeSet(store, x, 18, 312, x % 4 === 0 ? BLOCK.NEON_WHITE : BLOCK.NEON_RED);
  }
  for (let z = 295; z <= 311; z++) {
    const t = (z - 294) / 18;
    const halfW = Math.round(6 + 3 * t);
    safeSet(store, 175 - halfW, 17, z, BLOCK.NEON_GOLD);
    safeSet(store, 175 + halfW, 17, z, BLOCK.NEON_GOLD);
    safeSet(store, 175 - halfW, 18, z, z % 4 === 0 ? BLOCK.NEON_WHITE : BLOCK.NEON_RED);
    safeSet(store, 175 + halfW, 18, z, z % 4 === 0 ? BLOCK.NEON_WHITE : BLOCK.NEON_RED);
  }
  // Ground-floor glowing storefront on North & South faces
  safeFillBox(store, 170, 15, 294, 180, 16, 294, BLOCK.WINDOW_LIT_WARM);
  safeFillBox(store, 169, 15, 294, 169, 18, 294, BLOCK.NEON_CYAN);
  safeFillBox(store, 181, 15, 294, 181, 18, 294, BLOCK.NEON_CYAN);
  safeFillBox(store, 169, 15, 312, 181, 16, 312, BLOCK.WINDOW_LIT_WARM);
  safeFillBox(store, 168, 15, 312, 168, 18, 312, BLOCK.NEON_RED);
  safeFillBox(store, 182, 15, 312, 182, 18, 312, BLOCK.NEON_RED);

  // Iconic New Year's Ball Mast & Glowing Ball (y = 69..84)
  safeFillBox(store, 173, 69, 297, 177, 70, 301, BLOCK.STEEL_BRIGHT);
  for (let y = 71; y <= 82; y++) {
    safeSet(store, 175, y, 299, BLOCK.STEEL_BRIGHT);
  }
  // Multi-faceted glowing ball at (175, 79, 299)
  const ballColors = [BLOCK.NEON_WHITE, BLOCK.NEON_CYAN, BLOCK.NEON_MAGENTA, BLOCK.NEON_GOLD];
  for (let dx = -2; dx <= 2; dx++) {
    for (let dy = -2; dy <= 2; dy++) {
      for (let dz = -2; dz <= 2; dz++) {
        if (dx * dx + dy * dy + dz * dz <= 5) {
          const ci = Math.abs(dx * 3 + dy * 5 + dz * 7) % ballColors.length;
          safeSet(store, 175 + dx, 79 + dy, 299 + dz, ballColors[ci]);
        }
      }
    }
  }
  safeSet(store, 175, 84, 299, BLOCK.NEON_WHITE);

  // --- TKTS GLOWING RED GLASS STEPS (x = 168..184, z = 264..278) ---
  clearAndPave(store, 165, 262, 187, 286, BLOCK.GRANITE);
  // Subtle crisp plaza checkerboard inlay south of TKTS (toward 42nd St)
  for (let x = 166; x <= 186; x++) {
    for (let z = 279; z <= 286; z++) {
      if ((x + z) % 4 === 0) safeSet(store, x, GROUND_Y, z, BLOCK.CONCRETE_LIGHT);
      else if ((x + z) % 4 === 2) safeSet(store, x, GROUND_Y, z, BLOCK.CONCRETE_DARK);
    }
  }
  // Red cantilevered illuminated glass steps ascending from z = 278 (low, facing south onto TS plaza) to z = 264 (high back!)
  for (let z = 264; z <= 278; z++) {
    const stepH = Math.round(1 + ((278 - z) / 14) * 9); // y = 15..24
    const topY = GROUND_Y + stepH;
    for (let x = 168; x <= 184; x++) {
      const isEdge = x === 168 || x === 184;
      // Glowing red understructure & riser
      if (isEdge) {
        safeFillBox(store, x, GROUND_Y + 1, z, x, topY, z, BLOCK.NEON_RED);
        safeSet(store, x, topY + 1, z, BLOCK.GLASS_CLEAR);
      } else {
        // Hollow crisp ticket booth cavity beneath the rear overhang (z = 264..268)
        if (z <= 269 && x >= 170 && x <= 182) {
          safeSet(store, x, topY, z, BLOCK.RED_STAIRS);
          safeSet(store, x, topY - 1, z, BLOCK.NEON_RED);
          if (z === 264) {
            safeFillBox(store, x, GROUND_Y + 1, z, x, topY - 2, z, x % 2 === 0 ? BLOCK.WINDOW_LIT_COOL : BLOCK.NEON_WHITE);
          }
        } else {
          safeFillBox(store, x, GROUND_Y + 1, z, x, topY - 1, z, BLOCK.NEON_RED);
          safeSet(store, x, topY, z, BLOCK.RED_STAIRS);
        }
      }
    }
  }
  // Glowing red neon rear "TKTS" overhang edge bar
  safeFillBox(store, 168, GROUND_Y + 10, 264, 184, GROUND_Y + 10, 264, BLOCK.NEON_WHITE);
  safeFillBox(store, 169, GROUND_Y + 11, 264, 183, GROUND_Y + 11, 264, BLOCK.NEON_RED);
  // Crisp Duffy Square glowing plaza seating cubes
  for (const bx of [169, 173, 179, 183]) {
    safeSet(store, bx, GROUND_Y + 1, 282, BLOCK.CONCRETE_LIGHT);
    safeSet(store, bx, GROUND_Y + 1, 283, BLOCK.NEON_RED);
  }
  // Sleek pedestrian plaza lights flanking TKTS
  addStreetLamp(store, 166, 279, 6);
  addStreetLamp(store, 186, 279, 6);
  addStreetLamp(store, 166, 285, 6);
  addStreetLamp(store, 186, 285, 6);

  // --- SURROUNDING BROADWAY NEON SKYSCRAPERS & THEATERS ---
  // West of 6th Ave, North of 42nd (x = 132..156, z = 262..286) — billboards face EAST into TS!
  buildCurtainWallTower(store, 132, 262, 155, 285, 64, BLOCK.GLASS_DARK, BLOCK.STEEL_DARK, rng, { litProb: 0.42 });
  paintBillboardPattern(store, 155, 18, 264, 11, 11, 'z', 1, 0, rng);
  paintBillboardPattern(store, 155, 30, 264, 11, 12, 'z', 1, 3, rng);
  paintBillboardPattern(store, 155, 18, 275, 10, 10, 'z', 1, 1, rng);
  paintBillboardPattern(store, 155, 29, 275, 10, 11, 'z', 1, 2, rng);
  // Broadway Theater Marquee on ground floor facing east
  safeFillBox(store, 156, 17, 265, 156, 17, 282, BLOCK.AWNING_RED);
  safeFillBox(store, 156, 18, 265, 156, 18, 282, BLOCK.NEON_GOLD);
  safeFillBox(store, 155, 15, 266, 155, 16, 281, BLOCK.WINDOW_LIT_WARM);

  // West of 6th Ave, South of 42nd (x = 132..155, z = 294..318) — billboards face EAST & NORTH (42nd St!)
  buildCurtainWallTower(store, 132, 294, 155, 317, 72, BLOCK.GLASS_SKY, BLOCK.STEEL_DARK, rng, { litProb: 0.4 });
  paintBillboardPattern(store, 155, 18, 295, 11, 11, 'z', 1, 5, rng);
  paintBillboardPattern(store, 155, 30, 295, 11, 13, 'z', 1, 4, rng);
  paintBillboardPattern(store, 155, 18, 306, 10, 11, 'z', 1, 2, rng);
  paintBillboardPattern(store, 136, 19, 294, 16, 11, 'x', -1, 0, rng);
  safeFillBox(store, 156, 17, 296, 156, 17, 312, BLOCK.AWNING_RED);
  safeFillBox(store, 156, 18, 296, 156, 18, 312, BLOCK.NEON_GOLD);

  // East of Broadway/7th (x = 197..221, z = 294..316) — ONE VANDERBILT inspired tapered supertall!
  // Plus blazing Broadway billboards wrapped on its West face (facing Times Square!)
  buildOneVanderbilt(store, 197, 294, 221, 316, rng);
  paintBillboardPattern(store, 197, 18, 295, 11, 11, 'z', -1, 3, rng);
  paintBillboardPattern(store, 197, 30, 295, 11, 12, 'z', -1, 0, rng);
  paintBillboardPattern(store, 197, 18, 306, 10, 11, 'z', -1, 1, rng);
  paintBillboardPattern(store, 197, 30, 306, 10, 12, 'z', -1, 5, rng);

  // Neon wash lights for Times Square (vibrant electric ambiance!)
  safeAddLight(store, 175, 24, 286, 1.0, 0.25, 0.85, 2.5, 36);
  safeAddLight(store, 162, 26, 294, 0.2, 0.92, 1.0, 2.4, 34);
  safeAddLight(store, 188, 26, 298, 1.0, 0.82, 0.22, 2.3, 34);
  safeAddLight(store, 176, 19, 272, 1.0, 0.16, 0.18, 2.4, 26); // TKTS red glow
  safeAddLight(store, 175, 79, 299, 0.95, 0.92, 1.0, 2.6, 30); // NYE Ball glow
  safeAddLight(store, 159, 22, 275, 1.0, 0.45, 0.9, 2.0, 28);
  safeAddLight(store, 159, 22, 304, 0.25, 1.0, 0.65, 1.9, 28);
  safeAddLight(store, 175, 28, 316, 0.35, 0.88, 1.0, 2.1, 30); // South face neon glow!

  store.landmarks.midtown.timesSquare = { x: 175, y: 20, z: 288 };
  store.landmarks.midtown.oneTimesSquare = { x: 175, y: 79, z: 299 };
  store.landmarks.midtown.tkts = { x: 176, y: 18, z: 272 };
}

function buildOneVanderbilt(store, x0, z0, x1, z1, rng) {
  // Dramatic Midtown East tapered glass supertall right between Times Square & Grand Central!
  const tiers = [
    { y0: GROUND_Y + 1, y1: 38, inset: 0 },
    { y0: 39, y1: 62, inset: 1 },
    { y0: 63, y1: 82, inset: 2 },
    { y0: 83, y1: 96, inset: 4 },
    { y0: 97, y1: 104, inset: 6 },
  ];
  for (const t of tiers) {
    const tx0 = x0 + t.inset;
    const tx1 = x1 - t.inset;
    const tz0 = z0 + t.inset;
    const tz1 = z1 - t.inset;
    for (let y = t.y0; y <= t.y1; y++) {
      const isDiagBand = y === t.y1;
      for (let x = tx0; x <= tx1; x++) {
        for (let z = tz0; z <= tz1; z++) {
          const edge = x === tx0 || x === tx1 || z === tz0 || z === tz1;
          if (!edge) continue;
          const isCorner = (x === tx0 || x === tx1) && (z === tz0 || z === tz1);
          if (isCorner || isDiagBand) {
            safeSet(store, x, y, z, BLOCK.LIMESTONE);
          } else {
            const along = (z === tz0 || z === tz1) ? (x - tx0) : (z - tz0);
            if (along % 3 === 0) {
              safeSet(store, x, y, z, BLOCK.STEEL_BRIGHT);
            } else {
              safeSet(store, x, y, z, rng() < 0.34 ? pickWindow(rng, 1, 0.55) : BLOCK.GLASS_SKY);
            }
          }
        }
      }
      safeFillBox(store, tx0 + 1, y, tz0 + 1, tx1 - 1, y, tz1 - 1, BLOCK.CONCRETE_DARK);
    }
  }
  const cx = Math.floor((x0 + x1) / 2);
  const cz = Math.floor((z0 + z1) / 2);
  for (let y = 105; y <= 113; y++) {
    safeSet(store, cx, y, cz, BLOCK.STEEL_BRIGHT);
  }
  safeSet(store, cx, 114, cz, BLOCK.NEON_WHITE);
  safeAddLight(store, cx, 102, cz, 0.85, 0.94, 1.0, 1.5, 22);
}

// =========================================================================
// 4. GRAND CENTRAL TERMINAL (x = 224..254, z = 294..316)
//    Beaux-Arts limestone facade, 3 colossal arched windows, golden Tiffany
//    clock crest, walkable vaulted Grand Concourse with starry ceiling!
// =========================================================================
function buildGrandCentralTerminal(store) {
  const x0 = 224;
  const x1 = 254;
  const z0 = 294;
  const z1 = 316;
  const cx = 239;
  const cz = 305;
  const roofBase = 36;

  // Checkerboard gleaming marble concourse floor (walking surface y = 15.0)
  for (let x = x0; x <= x1; x++) {
    for (let z = z0; z <= z1; z++) {
      const checker = (Math.floor(x / 2) + Math.floor(z / 2)) % 2 === 0;
      safeSet(store, x, GROUND_Y, z, checker ? BLOCK.MARBLE : BLOCK.SANDSTONE);
    }
  }
  // Clear entire walkable interior hall completely open!
  safeFillBox(store, x0 + 1, GROUND_Y + 1, z0 + 1, x1 - 1, roofBase - 1, z1 - 1, BLOCK.AIR);

  // Build massive limestone exterior walls
  for (let y = GROUND_Y + 1; y <= roofBase; y++) {
    for (let x = x0; x <= x1; x++) {
      safeSet(store, x, y, z0, y <= 17 ? BLOCK.GRANITE : BLOCK.LIMESTONE);
      safeSet(store, x, y, z1, y <= 17 ? BLOCK.GRANITE : BLOCK.LIMESTONE);
    }
    for (let z = z0; z <= z1; z++) {
      safeSet(store, x0, y, z, y <= 17 ? BLOCK.GRANITE : BLOCK.LIMESTONE);
      safeSet(store, x1, y, z, y <= 17 ? BLOCK.GRANITE : BLOCK.LIMESTONE);
    }
  }

  // Paired Beaux-Arts fluted limestone pilasters along North (42nd St) & South facades
  const pilasterXs = [225, 226, 233, 234, 244, 245, 252, 253];
  for (const px of pilasterXs) {
    safeFillBox(store, px, 18, z0 - 1, px, roofBase - 2, z0 - 1, BLOCK.LIMESTONE);
    safeFillBox(store, px, 18, z1 + 1, px, roofBase - 2, z1 + 1, BLOCK.LIMESTONE);
  }
  // Overhanging Beaux-Arts cornice
  safeFillBox(store, x0 - 1, roofBase - 1, z0 - 1, x1 + 1, roofBase, z0, BLOCK.LIMESTONE);
  safeFillBox(store, x0 - 1, roofBase - 1, z1, x1 + 1, roofBase, z1 + 1, BLOCK.LIMESTONE);
  safeFillBox(store, x0 - 1, roofBase - 1, z0, x0, roofBase, z1, BLOCK.LIMESTONE);
  safeFillBox(store, x1, roofBase - 1, z0, x1 + 1, roofBase, z1, BLOCK.LIMESTONE);

  // Carve 3 COLOSSAL ARCHED WINDOWS on BOTH North (42nd St!) & South facades
  const archCenters = [230, 239, 248];
  for (const ax of archCenters) {
    for (const fz of [z0, z1]) {
      for (let dx = -2; dx <= 2; dx++) {
        for (let y = 19; y <= 33; y++) {
          let inside = true;
          if (y > 30) {
            const dy = y - 30;
            inside = (dx * dx) + (dy * dy * 0.9) <= 5.5;
          }
          if (!inside) continue;
          // Crisp mullion lattice so windows look truly colossal & Beaux-Arts!
          const isMullion = dx === 0 || y === 23 || y === 27;
          safeSet(store, ax + dx, y, fz, isMullion ? BLOCK.STEEL_DARK : BLOCK.GLASS_CLEAR);
        }
      }
      // Golden arched window rim glow trim
      for (let dx = -3; dx <= 3; dx++) {
        safeSet(store, ax + dx, 18, fz, BLOCK.GRANITE);
      }
    }
    // Wide open walkable arched portals below each window!
    for (let dx = -1; dx <= 1; dx++) {
      safeFillBox(store, ax + dx, GROUND_Y + 1, z0, ax + dx, 18, z0, BLOCK.AIR);
      safeFillBox(store, ax + dx, GROUND_Y + 1, z1, ax + dx, 18, z1, BLOCK.AIR);
    }
  }
  // Open East/West side arch portals too so pedestrians & sun shafts flow right through!
  for (const fx of [x0, x1]) {
    for (const az of [300, 305, 310]) {
      for (let dz = -1; dz <= 1; dz++) {
        safeFillBox(store, fx, GROUND_Y + 1, az + dz, fx, 19, az + dz, BLOCK.AIR);
      }
      for (let dz = -2; dz <= 2; dz++) {
        for (let y = 22; y <= 32; y++) {
          if (y > 29 && dz * dz + (y - 29) * (y - 29) > 5) continue;
          safeSet(store, fx, y, az + dz, dz === 0 || y === 26 ? BLOCK.STEEL_DARK : BLOCK.GLASS_CLEAR);
        }
      }
    }
  }

  // Iconic Circular GOLD_METAL Tiffany Clock Crest on 42nd St (z0 - 1) & South (z1 + 1)
  for (const [fz, outDir] of [[z0, -1], [z1, 1]]) {
    for (let dx = -4; dx <= 4; dx++) {
      for (let dy = -3; dy <= 4; dy++) {
        const d2 = dx * dx + dy * dy;
        const y = 37 + dy;
        if (d2 <= 14 && d2 > 6) {
          safeSet(store, cx + dx, y, fz + outDir, BLOCK.GOLD_METAL);
          safeSet(store, cx + dx, y, fz, BLOCK.LIMESTONE);
        } else if (d2 <= 6) {
          const isHand = (dx === 0 && dy >= 0 && dy <= 1) || (dy === 0 && dx >= 0 && dx <= 1);
          safeSet(store, cx + dx, y, fz + outDir, isHand ? BLOCK.STEEL_DARK : BLOCK.NEON_WHITE);
          safeSet(store, cx + dx, y, fz, BLOCK.GOLD_METAL);
        }
      }
    }
    // Sculptural flanking limestone crown pedestal
    safeFillBox(store, cx - 6, 36, fz + outDir, cx - 5, 39, fz + outDir, BLOCK.MARBLE);
    safeFillBox(store, cx + 5, 36, fz + outDir, cx + 6, 39, fz + outDir, BLOCK.MARBLE);
    safeSet(store, cx, 42, fz + outDir, BLOCK.GOLD_METAL);
  }

  // Iconic Verdigris COPPER_PATINA Hipped Beaux-Arts Roof & Vaulted Starry Cerulean Ceiling!
  for (let step = 0; step <= 6; step++) {
    const ry = roofBase + step;
    const rx0 = x0 + step;
    const rx1 = x1 - step;
    const rz0 = z0 + step;
    const rz1 = z1 - step;
    if (rx0 > rx1 || rz0 > rz1) break;
    // Exterior copper patina shell
    for (let x = rx0; x <= rx1; x++) {
      safeSet(store, x, ry, rz0, BLOCK.COPPER_PATINA);
      safeSet(store, x, ry, rz1, BLOCK.COPPER_PATINA);
    }
    for (let z = rz0; z <= rz1; z++) {
      safeSet(store, rx0, ry, z, BLOCK.COPPER_PATINA);
      safeSet(store, rx1, ry, z, BLOCK.COPPER_PATINA);
    }
    // Interior vaulted starry cerulean ceiling!
    if (step === 6) {
      safeFillBox(store, rx0, ry, rz0, rx1, ry, rz1, BLOCK.COPPER_PATINA);
      for (let x = rx0; x <= rx1; x++) {
        for (let z = rz0; z <= rz1; z++) {
          const isStar = ((x * 13 + z * 29) % 17 === 0);
          safeSet(store, x, ry - 1, z, isStar ? BLOCK.NEON_GOLD : BLOCK.COURT_BLUE);
        }
      }
    } else if (step >= 1) {
      // Curved barrel vault interior face
      for (let x = rx0 + 1; x <= rx1 - 1; x++) {
        const isStarA = ((x * 7 + (rz0 + 1) * 19) % 19 === 0);
        const isStarB = ((x * 11 + (rz1 - 1) * 23) % 19 === 0);
        safeSet(store, x, ry - 1, rz0 + 1, isStarA ? BLOCK.NEON_WHITE : BLOCK.STEEL_BLUE);
        safeSet(store, x, ry - 1, rz1 - 1, isStarB ? BLOCK.NEON_GOLD : BLOCK.STEEL_BLUE);
      }
      for (let z = rz0 + 1; z <= rz1 - 1; z++) {
        const isStarC = (((rx0 + 1) * 13 + z * 17) % 19 === 0);
        const isStarD = (((rx1 - 1) * 11 + z * 29) % 19 === 0);
        safeSet(store, rx0 + 1, ry - 1, z, isStarC ? BLOCK.NEON_GOLD : BLOCK.STEEL_BLUE);
        safeSet(store, rx1 - 1, ry - 1, z, isStarD ? BLOCK.NEON_WHITE : BLOCK.STEEL_BLUE);
      }
    }
  }
  // Golden ridge cresting along roof peak
  safeFillBox(store, x0 + 6, roofBase + 7, cz, x1 - 6, roofBase + 7, cz, BLOCK.GOLD_METAL);

  // Iconic Golden 4-Faced Central Information Kiosk Clock inside Grand Concourse!
  for (let dx = -2; dx <= 2; dx++) {
    for (let dz = -2; dz <= 2; dz++) {
      if (Math.abs(dx) === 2 && Math.abs(dz) === 2) continue;
      safeSet(store, cx + dx, GROUND_Y + 1, cz + dz, BLOCK.MARBLE);
      if (Math.abs(dx) <= 1 && Math.abs(dz) <= 1) {
        safeSet(store, cx + dx, GROUND_Y + 2, cz + dz, BLOCK.GOLD_METAL);
      }
    }
  }
  safeFillBox(store, cx, GROUND_Y + 3, cz, cx, GROUND_Y + 5, cz, BLOCK.GOLD_METAL);
  safeSet(store, cx, GROUND_Y + 6, cz, BLOCK.NEON_GOLD);
  safeSet(store, cx - 1, GROUND_Y + 5, cz, BLOCK.NEON_WHITE);
  safeSet(store, cx + 1, GROUND_Y + 5, cz, BLOCK.NEON_WHITE);
  safeSet(store, cx, GROUND_Y + 5, cz - 1, BLOCK.NEON_WHITE);
  safeSet(store, cx, GROUND_Y + 5, cz + 1, BLOCK.NEON_WHITE);

  // Warm Golden Interior Concourse Chandeliers + Exterior 42nd St Floodlights
  safeAddLight(store, cx, 26, cz, 1.0, 0.84, 0.48, 2.8, 30);
  safeAddLight(store, 230, 22, cz, 1.0, 0.80, 0.42, 1.8, 22);
  safeAddLight(store, 248, 22, cz, 1.0, 0.80, 0.42, 1.8, 22);
  safeAddLight(store, cx, 32, z0 - 4, 1.0, 0.88, 0.56, 1.8, 24);
  safeAddLight(store, cx, 20, z0 - 3, 1.0, 0.82, 0.48, 1.5, 18);

  store.landmarks.midtown.grandCentral = { x: cx, y: 20, z: cz, facadeZ: z0 };
}

// =========================================================================
// 5. ROCKEFELLER CENTER & 30 ROCK (x = 200..224, z = 262..286, y = 104)
//    + Sunken Rockefeller Plaza (x = 226..252, z = 266..284)
// =========================================================================
function buildRockefellerCenter(store) {
  const rng = mulberry32(19330501);

  // --- 30 ROCK: Iconic slender stepped Art Deco limestone slab ---
  safeFillBox(store, 198, GROUND_Y, 261, 225, GROUND_Y, 287, BLOCK.GRANITE);

  const rockTiers = [
    { x0: 200, x1: 224, z0: 262, z1: 286, y0: GROUND_Y + 1, y1: 24 },
    { x0: 202, x1: 222, z0: 265, z1: 283, y0: 25, y1: 48 },
    { x0: 204, x1: 220, z0: 267, z1: 281, y0: 49, y1: 72 },
    { x0: 206, x1: 218, z0: 268, z1: 280, y0: 73, y1: 92 },
    { x0: 208, x1: 216, z0: 269, z1: 279, y0: 93, y1: 100 },
  ];

  for (const t of rockTiers) {
    for (let y = t.y0; y <= t.y1; y++) {
      for (let x = t.x0; x <= t.x1; x++) {
        for (let z = t.z0; z <= t.z1; z++) {
          const edge = x === t.x0 || x === t.x1 || z === t.z0 || z === t.z1;
          if (!edge) continue;
          const along = (z === t.z0 || z === t.z1) ? (x - t.x0) : (z - t.z0);
          if (y === t.y1) {
            safeSet(store, x, y, z, BLOCK.LIMESTONE);
          } else if (along % 2 === 0) {
            safeSet(store, x, y, z, BLOCK.LIMESTONE);
          } else {
            safeSet(store, x, y, z, pickWindow(rng, 0.36, 0.72));
          }
        }
      }
      safeFillBox(store, t.x0 + 1, y, t.z0 + 1, t.x1 - 1, y, t.z1 - 1, BLOCK.CONCRETE_DARK);
    }
  }
  // Top of the Rock glass observation deck crown (y = 101..104)
  for (let x = 208; x <= 216; x++) {
    for (let z = 269; z <= 279; z++) {
      const edge = x === 208 || x === 216 || z === 269 || z === 279;
      if (edge) {
        safeSet(store, x, 101, z, BLOCK.GLASS_CLEAR);
        safeSet(store, x, 102, z, BLOCK.NEON_WHITE);
      } else {
        safeSet(store, x, 101, z, BLOCK.LIMESTONE);
      }
    }
  }
  safeFillBox(store, 210, 102, 271, 214, 103, 277, BLOCK.WINDOW_LIT_COOL);
  safeFillBox(store, 210, 104, 271, 214, 104, 277, BLOCK.NEON_GOLD);

  // --- SUNKEN ROCKEFELLER PLAZA (x = 226..252, z = 266..284) ---
  clearAndPave(store, 225, 262, 254, 286, BLOCK.GRANITE);

  // Sunken ice rink / skating terrace (x = 229..245, z = 269..281, floor at y = 12!)
  for (let x = 229; x <= 245; x++) {
    for (let z = 269; z <= 281; z++) {
      const dist = Math.hypot(x - 237, z - 275);
      // Icy shimmering blue-white surface
      const iceBlock = dist < 3.2 ? BLOCK.CONCRETE_LIGHT : ((x + z) % 2 === 0 ? BLOCK.GLASS_SKY : BLOCK.CONCRETE_LIGHT);
      safeSet(store, x, 12, z, iceBlock);
      safeSet(store, x, 13, z, BLOCK.AIR);
      safeSet(store, x, 14, z, BLOCK.AIR);
    }
  }
  // Crisp marble coping rim around the sunken rink
  for (let x = 228; x <= 246; x++) {
    safeSet(store, x, 14, 268, BLOCK.LIMESTONE);
    safeSet(store, x, 14, 282, BLOCK.LIMESTONE);
    safeSet(store, x, 13, 268, BLOCK.MARBLE);
    safeSet(store, x, 13, 282, BLOCK.MARBLE);
  }
  for (let z = 268; z <= 282; z++) {
    safeSet(store, 228, 14, z, BLOCK.LIMESTONE);
    safeSet(store, 246, 14, z, BLOCK.LIMESTONE);
    safeSet(store, 228, 13, z, BLOCK.MARBLE);
    safeSet(store, 246, 13, z, BLOCK.MARBLE);
  }
  // Stepped entry stair on the south rim
  safeFillBox(store, 236, 13, 281, 238, 13, 282, BLOCK.MARBLE);

  // Gleaming GOLDEN PROMETHEUS STATUE overlooking the rink!
  safeFillBox(store, 228, 13, 273, 230, 15, 277, BLOCK.GRANITE);
  // Fountain basin sheen
  safeFillBox(store, 229, 14, 274, 229, 14, 276, BLOCK.GLASS_SKY);
  // Golden halo ring (x = 228, centered z = 275, y = 18)
  for (let dz = -2; dz <= 2; dz++) {
    for (let dy = -2; dy <= 2; dy++) {
      const d = Math.hypot(dz, dy);
      if (d >= 1.7 && d <= 2.45) {
        safeSet(store, 228, 18 + dy, 275 + dz, BLOCK.GOLD_METAL);
      }
    }
  }
  // Prometheus leaping golden figure
  safeFillBox(store, 229, 16, 275, 229, 18, 275, BLOCK.GOLD_METAL);
  safeSet(store, 229, 19, 274, BLOCK.GOLD_METAL);
  safeSet(store, 229, 18, 276, BLOCK.GOLD_METAL);
  safeSet(store, 230, 17, 275, BLOCK.NEON_GOLD); // glowing flame torch!

  // Channel Gardens leading east toward 5th Ave (x = 247..253)
  for (const gz of [270, 280]) {
    safeFillBox(store, 247, 14, gz, 253, 14, gz + 1, BLOCK.GRASS_FLOWER);
    safeSet(store, 249, 15, gz, BLOCK.OAK_LEAVES);
    safeSet(store, 251, 15, gz + 1, BLOCK.CHERRY_LEAVES);
  }
  // Cafe umbrellas flanking plaza
  for (const [ux, uz, col] of [[248, 265, BLOCK.AWNING_RED], [251, 265, BLOCK.AWNING_GREEN], [248, 285, BLOCK.AWNING_GREEN], [251, 285, BLOCK.AWNING_RED]]) {
    safeSet(store, ux, 15, uz, BLOCK.STEEL_DARK);
    safeSet(store, ux, 16, uz, col);
  }

  // Colorful crisp international flags ringing the sunken plaza!
  const flagCols = [
    BLOCK.NEON_RED, BLOCK.NEON_CYAN, BLOCK.NEON_GOLD, BLOCK.NEON_GREEN,
    BLOCK.NEON_WHITE, BLOCK.NEON_MAGENTA, BLOCK.STEEL_BLUE,
  ];
  let fi = 0;
  for (let fx = 230; fx <= 244; fx += 3) {
    for (const fz of [266, 284]) {
      safeFillBox(store, fx, 15, fz, fx, 20, fz, BLOCK.STEEL_BRIGHT);
      const fc = flagCols[fi++ % flagCols.length];
      safeSet(store, fx + 1, 20, fz, fc);
      safeSet(store, fx + 1, 19, fz, fc);
      safeSet(store, fx + 2, 20, fz, fc);
    }
  }

  safeAddLight(store, 237, 19, 275, 1.0, 0.90, 0.65, 2.2, 26);
  safeAddLight(store, 230, 19, 275, 1.0, 0.80, 0.25, 2.0, 20);
  safeAddLight(store, 212, 104, 274, 1.0, 0.94, 0.78, 2.0, 28);

  store.landmarks.midtown.rockefeller = { x: 212, y: 104, z: 274 };
  store.landmarks.midtown.rockefellerPlaza = { x: 237, y: 15, z: 275 };
}

// =========================================================================
// 6. BILLIONAIRES' ROW / CENTRAL PARK SOUTH (z = 229..254)
//    The Plaza Hotel, 432 Park Avenue, Central Park Tower / One57, Steinway
// =========================================================================
function buildPlazaHotel(store) {
  const rng = mulberry32(19071001);
  const x0 = 228;
  const x1 = 254;
  const z0 = 229;
  const z1 = 252;

  clearAndPave(store, x0, z0, x1, z1, BLOCK.MARBLE);

  // Grand rusticated granite podium + creamy marble upper French chateau
  for (let y = GROUND_Y + 1; y <= 39; y++) {
    const isBase = y <= 19;
    const isBelt = y === 20 || y === 30 || y === 39;
    for (let x = x0; x <= x1; x++) {
      for (let z = z0; z <= z1; z++) {
        const edge = x === x0 || x === x1 || z === z0 || z === z1;
        if (!edge) continue;
        // Recessed Central Park South court U-notch on west side for silhouette richness
        const along = (z === z0 || z === z1) ? (x - x0) : (z - z0);
        if (isBelt) {
          safeSet(store, x, y, z, BLOCK.LIMESTONE);
        } else if (isBase) {
          safeSet(store, x, y, z, along % 3 === 0 ? BLOCK.WINDOW_LIT_WARM : BLOCK.GRANITE);
        } else if (along % 2 === 0) {
          safeSet(store, x, y, z, BLOCK.MARBLE);
        } else {
          safeSet(store, x, y, z, pickWindow(rng, 0.44, 0.85));
        }
      }
    }
    safeFillBox(store, x0 + 1, y, z0 + 1, x1 - 1, y, z1 - 1, BLOCK.CONCRETE_DARK);
  }
  // Grand golden canopy entrances on Central Park South (north) & 5th Ave (east)
  safeFillBox(store, 238, 17, z0 - 1, 244, 17, z0 - 1, BLOCK.GOLD_METAL);
  safeFillBox(store, 239, 15, z0, 243, 16, z0, BLOCK.WINDOW_LIT_WARM);
  safeFillBox(store, x1 + 1, 17, 238, x1 + 1, 17, 243, BLOCK.GOLD_METAL);
  safeFillBox(store, x1, 15, 239, x1, 16, 242, BLOCK.WINDOW_LIT_WARM);

  // Iconic Steep Verdigris COPPER_PATINA Mansard Roof (y = 40..49) with marble dormers!
  for (let step = 0; step <= 6; step++) {
    const ry = 40 + step;
    const rx0 = x0 + Math.floor(step * 0.7);
    const rx1 = x1 - Math.floor(step * 0.7);
    const rz0 = z0 + Math.floor(step * 0.7);
    const rz1 = z1 - Math.floor(step * 0.7);
    for (let x = rx0; x <= rx1; x++) {
      const isDormer = step >= 1 && step <= 3 && ((x - rx0) % 5 === 2);
      safeSet(store, x, ry, rz0, isDormer ? BLOCK.MARBLE : BLOCK.COPPER_PATINA);
      safeSet(store, x, ry, rz1, isDormer ? BLOCK.MARBLE : BLOCK.COPPER_PATINA);
      if (isDormer && step === 2) {
        safeSet(store, x, ry, rz0, BLOCK.WINDOW_LIT_WARM);
        safeSet(store, x, ry, rz1, BLOCK.WINDOW_LIT_WARM);
      }
    }
    for (let z = rz0; z <= rz1; z++) {
      const isDormer = step >= 1 && step <= 3 && ((z - rz0) % 5 === 2);
      safeSet(store, rx0, ry, z, isDormer ? BLOCK.MARBLE : BLOCK.COPPER_PATINA);
      safeSet(store, rx1, ry, z, isDormer ? BLOCK.MARBLE : BLOCK.COPPER_PATINA);
      if (isDormer && step === 2) {
        safeSet(store, rx0, ry, z, BLOCK.WINDOW_LIT_WARM);
        safeSet(store, rx1, ry, z, BLOCK.WINDOW_LIT_WARM);
      }
    }
    safeFillBox(store, rx0 + 1, ry, rz0 + 1, rx1 - 1, ry, rz1 - 1, BLOCK.COPPER_PATINA);
  }
  // Chateau corner turret pinnacles!
  for (const [tx, tz] of [[x0 + 1, z0 + 1], [x1 - 1, z0 + 1], [x0 + 1, z1 - 1], [x1 - 1, z1 - 1]]) {
    safeFillBox(store, tx - 1, 40, tz - 1, tx + 1, 46, tz + 1, BLOCK.COPPER_PATINA);
    safeFillBox(store, tx, 47, tz, tx, 51, tz, BLOCK.COPPER_PATINA);
    safeSet(store, tx, 52, tz, BLOCK.GOLD_METAL);
  }

  safeAddLight(store, 241, 18, z0 - 2, 1.0, 0.85, 0.50, 1.6, 20);
  safeAddLight(store, x1 + 2, 18, 240, 1.0, 0.85, 0.50, 1.5, 20);
  store.landmarks.midtown.plazaHotel = { x: 241, y: 46, z: 240 };
}

function build432ParkAve(store) {
  const rng = mulberry32(43200001);
  const x0 = 265;
  const x1 = 277;
  const z0 = 233;
  const z1 = 245;
  const topY = 128;

  safeFillBox(store, 263, GROUND_Y, 231, 279, GROUND_Y, 247, BLOCK.GRANITE);

  // Iconic ultra-slender crisp CONCRETE_LIGHT square-grid pencil tower (exact 4x4 2x2 windows!) with open wind floors
  for (let y = GROUND_Y + 1; y <= topY; y++) {
    const isWindFloor = (y >= 36 && y <= 38) || (y >= 63 && y <= 65) || (y >= 90 && y <= 92) || (y >= 114 && y <= 116);
    const isSpandrel = (y - GROUND_Y) % 3 === 0 || y === topY;
    for (let x = x0; x <= x1; x++) {
      for (let z = z0; z <= z1; z++) {
        const edge = x === x0 || x === x1 || z === z0 || z === z1;
        if (!edge) {
          if (isWindFloor && y !== 36 && y !== 63 && y !== 90 && y !== 114) {
            // Keep open wind floor sunlit & see-through around a slender core!
            const inCore = x >= 269 && x <= 273 && z >= 237 && z <= 241;
            safeSet(store, x, y, z, inCore ? BLOCK.CONCRETE_DARK : BLOCK.AIR);
          } else if (isSpandrel || y === GROUND_Y + 1) {
            safeSet(store, x, y, z, BLOCK.CONCRETE_DARK);
          }
          continue;
        }
        const along = (z === z0 || z === z1) ? (x - x0) : (z - z0);
        const isMullion = along % 3 === 0;
        if (isMullion || isSpandrel) {
          safeSet(store, x, y, z, BLOCK.CONCRETE_LIGHT);
        } else if (isWindFloor) {
          safeSet(store, x, y, z, BLOCK.AIR);
        } else {
          // Giant square minimalist windows!
          const wChoice = rng() < 0.36 ? pickWindow(rng, 1.0, 0.72) : BLOCK.GLASS_DARK;
          safeSet(store, x, y, z, wChoice);
        }
      }
    }
  }
  // Subtle illuminated crown rim
  safeFillBox(store, x0, topY, z0, x1, topY, z0, BLOCK.NEON_WHITE);
  safeFillBox(store, x0, topY, z1, x1, topY, z1, BLOCK.NEON_WHITE);
  safeFillBox(store, x0, topY, z0, x0, topY, z1, BLOCK.NEON_WHITE);
  safeFillBox(store, x1, topY, z0, x1, topY, z1, BLOCK.NEON_WHITE);
  safeAddLight(store, 271, 126, 239, 0.96, 0.95, 1.0, 1.6, 26);

  store.landmarks.midtown.park432 = { x: 271, y: topY, z: 239 };
}

function buildCentralParkTower(store) {
  const rng = mulberry32(15700001);
  // Glistening cantilevered blue-silver & gold supertall (x = 166..186, z = 230..252, y = 132!)
  safeFillBox(store, 165, GROUND_Y, 229, 187, GROUND_Y, 253, BLOCK.GRANITE);

  for (let y = GROUND_Y + 1; y <= 132; y++) {
    // Bold signature east cantilever starting at y = 58!
    const cantEast = y >= 58 ? 2 : 0;
    const tx0 = y > 110 ? 168 : 166;
    const tx1 = Math.min(188, (y > 118 ? 184 : 186) + cantEast);
    const tz0 = y > 118 ? 232 : 230;
    const tz1 = y > 100 ? 248 : 252;

    const isMech = y === 42 || y === 57 || y === 84 || y === 108;
    for (let x = tx0; x <= tx1; x++) {
      for (let z = tz0; z <= tz1; z++) {
        const edge = x === tx0 || x === tx1 || z === tz0 || z === tz1;
        if (!edge) continue;
        const along = (z === tz0 || z === tz1) ? (x - tx0) : (z - tz0);
        if (isMech) {
          safeSet(store, x, y, z, BLOCK.STEEL_DARK);
        } else if (x === tx0 && y >= 58 && y % 6 === 0) {
          safeSet(store, x, y, z, BLOCK.STEEL_BRIGHT);
        } else if (along % 4 === 0) {
          safeSet(store, x, y, z, BLOCK.STEEL_BRIGHT);
        } else {
          const isGoldRibbon = ((along + Math.floor(y / 3)) % 7 === 0);
          const baseGlass = isGoldRibbon ? BLOCK.GLASS_GOLD : BLOCK.GLASS_SKY;
          safeSet(store, x, y, z, rng() < 0.30 ? pickWindow(rng, 1.0, 0.55) : baseGlass);
        }
      }
    }
    safeFillBox(store, tx0 + 1, y, tz0 + 1, tx1 - 1, y, tz1 - 1, BLOCK.CONCRETE_DARK);
    // Glowing silver cantilever underside LED strip
    if (y === 58) {
      safeFillBox(store, 187, y, tz0, tx1, y, tz1, BLOCK.NEON_WHITE);
    }
  }
  // Radiant stepped crown light strip
  safeFillBox(store, 169, 132, 232, 184, 132, 232, BLOCK.NEON_CYAN);
  safeFillBox(store, 169, 132, 248, 184, 132, 248, BLOCK.NEON_WHITE);
  safeAddLight(store, 177, 130, 240, 0.72, 0.90, 1.0, 1.9, 28);

  store.landmarks.midtown.centralParkTower = { x: 176, y: 132, z: 241 };
}

function buildSteinwayTower(store) {
  const rng = mulberry32(11105700);
  // 111 West 57th-inspired ultra-slender feathered terracotta/gold tower on CP South!
  const x0 = 204;
  const x1 = 216;
  const z0 = 232;
  const z1 = 248;
  for (let y = GROUND_Y + 1; y <= 118; y++) {
    const stepBack = Math.max(0, Math.floor((y - 54) / 8));
    const curZ1 = Math.max(z0 + 4, z1 - stepBack);
    for (let x = x0; x <= x1; x++) {
      for (let z = z0; z <= curZ1; z++) {
        const edge = x === x0 || x === x1 || z === z0 || z === curZ1;
        if (!edge) continue;
        if (z === z0 || z === curZ1) {
          // Pure glass north/south park view walls
          safeSet(store, x, y, z, rng() < 0.34 ? pickWindow(rng, 1.0, 0.75) : BLOCK.GLASS_GOLD);
        } else {
          // Iconic terracotta & bronze vertical fluted sides
          safeSet(store, x, y, z, (y + z) % 2 === 0 ? BLOCK.TERRACOTTA : BLOCK.GOLD_METAL);
        }
      }
    }
    safeFillBox(store, x0 + 1, y, z0 + 1, x1 - 1, y, curZ1 - 1, BLOCK.CONCRETE_DARK);
  }
  safeSet(store, 210, 119, 234, BLOCK.NEON_GOLD);
}

// =========================================================================
// 7. FLATIRON BUILDING (x = 200..220, z = 358..381, height y = 58)
//    + Lush Madison Square Park beside it (x = 226..253, z = 359..380)
// =========================================================================
function buildFlatironBuilding(store) {
  const rng = mulberry32(19020001);
  safeFillBox(store, 199, GROUND_Y, 357, 222, GROUND_Y, 382, BLOCK.GRANITE);

  // Sharp triangular wedge pointing NORTH (z = 358) and flaring SOUTH (z = 381)!
  const zNorth = 358;
  const zSouth = 381;
  const topY = 58;
  for (let y = GROUND_Y + 1; y <= topY; y++) {
    const isRusticated = y <= 20;
    const isCornice = y === 55 || y === 56 || y === 21 || y === 48;
    const cornicePad = y === 56 ? 1 : 0;

    for (let z = zNorth - cornicePad; z <= zSouth + cornicePad; z++) {
      const t = clamp((z - zNorth) / (zSouth - zNorth), 0, 1);
      // Narrow rounded prow (halfW = 1) flaring to full base (halfW = 10)
      const halfW = Math.round(1 + t * 9) + cornicePad;
      const lx = Math.max(199, 210 - halfW);
      const rx = Math.min(221, 210 + halfW);

      for (let x = lx; x <= rx; x++) {
        const onOuter = x === lx || x === rx || z === zNorth - cornicePad || z === zSouth + cornicePad;
        if (!onOuter) {
          if (y === topY) safeSet(store, x, y, z, BLOCK.TERRACOTTA);
          continue;
        }
        if (isCornice) {
          safeSet(store, x, y, z, y === 56 ? BLOCK.LIMESTONE : BLOCK.TERRACOTTA);
        } else if (isRusticated) {
          safeSet(store, x, y, z, ((x + z) % 2 === 0) ? BLOCK.LIMESTONE : BLOCK.WINDOW_LIT_WARM);
        } else {
          // Rhythmic vertical terracotta & limestone piers with warm Beaux-Arts windows
          const isPier = (z % 2 === 0) && (x === lx || x === rx) || ((x % 2 === 0) && (z === zSouth));
          if (isPier || z === zNorth) {
            safeSet(store, x, y, z, (y % 3 === 0) ? BLOCK.LIMESTONE : BLOCK.TERRACOTTA);
          } else {
            safeSet(store, x, y, z, pickWindow(rng, 0.38, 0.85));
          }
        }
      }
      if (y === GROUND_Y + 1 || y === topY - 1) {
        safeFillBox(store, lx + 1, y, z, rx - 1, y, z, BLOCK.CONCRETE_DARK);
      }
    }
  }
  // Ornate parapet crest
  safeSet(store, 210, topY + 1, zNorth, BLOCK.LIMESTONE);
  safeAddLight(store, 210, 20, zNorth - 2, 1.0, 0.82, 0.48, 1.5, 18);

  // Tiny lush Madison Square Park immediately east of Flatiron!
  clearAndPave(store, 226, 358, 253, 381, BLOCK.GRASS);
  safeFillBox(store, 226, GROUND_Y, 358, 253, GROUND_Y, 358, BLOCK.SIDEWALK);
  safeFillBox(store, 226, GROUND_Y, 381, 253, GROUND_Y, 381, BLOCK.SIDEWALK);
  safeFillBox(store, 226, GROUND_Y, 358, 226, GROUND_Y, 381, BLOCK.SIDEWALK);
  safeFillBox(store, 253, GROUND_Y, 358, 253, GROUND_Y, 381, BLOCK.SIDEWALK);
  // Cross park paths + central fountain
  safeFillBox(store, 238, GROUND_Y, 359, 240, GROUND_Y, 380, BLOCK.SIDEWALK);
  safeFillBox(store, 227, GROUND_Y, 369, 252, GROUND_Y, 371, BLOCK.SIDEWALK);
  safeFillBox(store, 237, GROUND_Y, 368, 241, GROUND_Y, 372, BLOCK.MARBLE);
  safeFillBox(store, 238, GROUND_Y, 369, 240, GROUND_Y, 371, BLOCK.GLASS_SKY);
  safeSet(store, 239, GROUND_Y + 1, 370, BLOCK.NEON_WHITE);
  // Trees & lamps
  addTree(store, 231, 363, rng, BLOCK.OAK_LEAVES, 4);
  addTree(store, 247, 363, rng, BLOCK.AUTUMN_LEAVES_GOLD, 4);
  addTree(store, 231, 376, rng, BLOCK.CHERRY_LEAVES, 4);
  addTree(store, 247, 376, rng, BLOCK.OAK_LEAVES, 4);
  addStreetLamp(store, 236, 367, 4);
  addStreetLamp(store, 242, 373, 4);

  store.landmarks.midtown.flatiron = { x: 210, y: topY, z: 368 };
}

// =========================================================================
// 8. HUDSON YARDS & THE VESSEL (x = 76..94, z = 294..350)
//    Note: keeps 34th St (z = 320..324) completely clear!
// =========================================================================
function buildHudsonYardsAndVessel(store) {
  const rng = mulberry32(20190315);

  // --- North Block: 30 Hudson Yards with The Edge cantilevered sky deck! ---
  const x0 = 76;
  const x1 = 94;
  const z0 = 294;
  const z1 = 318;
  safeFillBox(store, 75, GROUND_Y, 293, 95, GROUND_Y, 319, BLOCK.GRANITE);

  for (let y = GROUND_Y + 1; y <= 108; y++) {
    // Dramatic slanted east/north glass profile
    const leanWest = y > 60 ? Math.floor((y - 60) / 14) : 0;
    const tx0 = x0 + (y > 88 ? 2 : 0);
    const tx1 = Math.max(tx0 + 6, x1 - leanWest);
    const tz0 = z0 + (y > 76 ? 2 : 0);
    const tz1 = z1 - (y > 82 ? 3 : 0);
    for (let x = tx0; x <= tx1; x++) {
      for (let z = tz0; z <= tz1; z++) {
        const edge = x === tx0 || x === tx1 || z === tz0 || z === tz1;
        if (!edge) continue;
        const along = (z === tz0 || z === tz1) ? (x - tx0) : (z - tz0);
        if (along % 4 === 0 || y === 108) {
          safeSet(store, x, y, z, BLOCK.STEEL_DARK);
        } else {
          const glass = (y + x + z) % 5 === 0 ? BLOCK.GLASS_GOLD : BLOCK.GLASS_SKY;
          safeSet(store, x, y, z, rng() < 0.30 ? pickWindow(rng, 1.0, 0.58) : glass);
        }
      }
    }
    safeFillBox(store, tx0 + 1, y, tz0 + 1, tx1 - 1, y, tz1 - 1, BLOCK.CONCRETE_DARK);
  }
  // Dramatic Cantilevered "THE EDGE" Triangular Sky Deck jutting East at y = 84!
  for (let dx = 1; dx <= 6; dx++) {
    const halfD = Math.max(0, 4 - Math.floor(dx * 0.65));
    for (let dz = -halfD; dz <= halfD; dz++) {
      const ex = 91 + dx;
      const ez = 306 + dz;
      const isTip = Math.abs(dz) === halfD || dx === 6;
      safeSet(store, ex, 83, ez, BLOCK.STEEL_BRIGHT);
      safeSet(store, ex, 84, ez, isTip ? BLOCK.NEON_WHITE : BLOCK.GLASS_CLEAR);
      if (isTip) safeSet(store, ex, 85, ez, BLOCK.GLASS_CLEAR);
    }
  }
  safeAddLight(store, 95, 85, 306, 0.85, 0.94, 1.0, 1.5, 22);

  // --- South Block: THE VESSEL Copper-Bronze Honeycomb Sculpture Plaza ---
  clearAndPave(store, 75, 326, 95, 350, BLOCK.GRANITE);
  // Subtle geometric plaza borders & birch trees
  for (const [tx, tz] of [[77, 328], [93, 328], [77, 348], [93, 348]]) {
    addTree(store, tx, tz, rng, BLOCK.CHERRY_LEAVES, 4);
  }
  // Reflecting pool strips around Vessel base
  safeFillBox(store, 79, GROUND_Y, 330, 91, GROUND_Y, 330, BLOCK.GLASS_SKY);
  safeFillBox(store, 79, GROUND_Y, 346, 91, GROUND_Y, 346, BLOCK.GLASS_SKY);

  // THE VESSEL: flared copper-bronze honeycomb sculpture (cx = 85, cz = 338, y = 15..38)
  const vcx = 85;
  const vcz = 338;
  for (let y = GROUND_Y + 1; y <= GROUND_Y + 24; y++) {
    const t = (y - GROUND_Y) / 24;
    // Iconic flared wine-glass silhouette: base r = 3.5 -> rim r = 7.6
    const outerR = 3.4 + Math.pow(t, 0.85) * 4.2;
    const innerR = outerR - 1.15;
    for (let dx = -9; dx <= 9; dx++) {
      for (let dz = -9; dz <= 9; dz++) {
        const d = Math.hypot(dx, dz);
        if (d <= outerR && d >= innerR) {
          // Crisp open diagrid honeycomb staircase cutouts!
          const angle = Math.atan2(dz, dx);
          const angIdx = Math.round(((angle + Math.PI) / (Math.PI * 2)) * 20);
          const diagA = (angIdx + y) % 4 === 0;
          const diagB = (angIdx - y + 40) % 4 === 0;
          const isRim = y === GROUND_Y + 24 || y === GROUND_Y + 1 || y === GROUND_Y + 12;
          if (diagA || diagB || isRim) {
            const mat = (diagA && diagB) || y === GROUND_Y + 24 ? BLOCK.GOLD_METAL : BLOCK.TERRACOTTA;
            safeSet(store, vcx + dx, y, vcz + dz, mat);
          }
        }
      }
    }
  }
  // Subtle warm bronze uplights inside & around The Vessel
  safeAddLight(store, vcx, 20, vcz, 1.0, 0.72, 0.35, 2.0, 22);
  safeAddLight(store, vcx, 38, vcz, 1.0, 0.80, 0.42, 1.5, 20);

  store.landmarks.midtown.hudsonYards = { x: 85, y: 108, z: 306 };
  store.landmarks.midtown.vessel = { x: vcx, y: 28, z: vcz };
}

// =========================================================================
// 9. DENSE VARIED MIDTOWN SKYSCRAPER FILL BUILDERS
// =========================================================================
function buildCurtainWallTower(store, x0, z0, x1, z1, height, glassId, mullionId, rng, opts = {}) {
  const litProb = opts.litProb ?? 0.34;
  const topY = Math.min(MAX_Y - 10, GROUND_Y + height);
  const w = x1 - x0 + 1;
  const d = z1 - z0 + 1;
  const hasSetback = height >= 48 && w >= 10 && d >= 10 && rng() < 0.65;
  const setbackY = Math.floor(GROUND_Y + height * (0.58 + rng() * 0.16));

  safeFillBox(store, x0, GROUND_Y, z0, x1, GROUND_Y, z1, BLOCK.GRANITE);

  for (let y = GROUND_Y + 1; y <= topY; y++) {
    const inset = (hasSetback && y >= setbackY) ? (w >= 14 ? 2 : 1) : 0;
    const tx0 = x0 + inset;
    const tx1 = x1 - inset;
    const tz0 = z0 + inset;
    const tz1 = z1 - inset;
    const isLobby = y <= GROUND_Y + 3;
    const isMech = height >= 40 && (y === GROUND_Y + Math.floor(height * 0.5) || y === topY);

    for (let x = tx0; x <= tx1; x++) {
      for (let z = tz0; z <= tz1; z++) {
        const edge = x === tx0 || x === tx1 || z === tz0 || z === tz1;
        if (!edge) continue;
        const along = (z === tz0 || z === tz1) ? (x - tx0) : (z - tz0);
        if (isLobby) {
          safeSet(store, x, y, z, along % 3 === 0 ? mullionId : BLOCK.WINDOW_LIT_WARM);
        } else if (isMech) {
          safeSet(store, x, y, z, BLOCK.STEEL_DARK);
        } else if (along === 0 || along === (z === tz0 || z === tz1 ? tx1 - tx0 : tz1 - tz0) || along % 3 === 0) {
          safeSet(store, x, y, z, mullionId);
        } else {
          safeSet(store, x, y, z, rng() < litProb ? pickWindow(rng, 1.0, 0.60) : glassId);
        }
      }
    }
    safeFillBox(store, tx0 + 1, y, tz0 + 1, tx1 - 1, y, tz1 - 1, BLOCK.CONCRETE_DARK);
  }
  const finalInset = hasSetback ? (w >= 14 ? 2 : 1) : 0;
  // Subtle illuminated skyline top rim on select modern towers
  if (height >= 55 && rng() < 0.45) {
    const crownCols = [BLOCK.NEON_WHITE, BLOCK.NEON_CYAN, BLOCK.NEON_GOLD];
    const cc = crownCols[Math.floor(rng() * crownCols.length)];
    for (let x = x0 + finalInset; x <= x1 - finalInset; x++) {
      safeSet(store, x, topY, z0 + finalInset, cc);
      safeSet(store, x, topY, z1 - finalInset, cc);
    }
  }
  addRooftopDetails(store, x0 + finalInset, z0 + finalInset, x1 - finalInset, z1 - finalInset, topY, rng, height >= 52);
}

function buildMasonryTower(store, x0, z0, x1, z1, height, wallId, trimId, rng) {
  const topY = Math.min(MAX_Y - 10, GROUND_Y + height);
  const w = x1 - x0 + 1;
  const d = z1 - z0 + 1;
  const setback1Y = GROUND_Y + Math.floor(height * 0.55);
  const setback2Y = GROUND_Y + Math.floor(height * 0.80);
  const hasSteps = height >= 42 && w >= 10 && d >= 10;

  safeFillBox(store, x0, GROUND_Y, z0, x1, GROUND_Y, z1, BLOCK.SIDEWALK);

  for (let y = GROUND_Y + 1; y <= topY; y++) {
    let inset = 0;
    if (hasSteps) {
      if (y >= setback2Y && w >= 12 && d >= 12) inset = 2;
      else if (y >= setback1Y) inset = 1;
    }
    const tx0 = x0 + inset;
    const tx1 = x1 - inset;
    const tz0 = z0 + inset;
    const tz1 = z1 - inset;
    const isStorefront = y <= GROUND_Y + 2;
    const isBelt = y === GROUND_Y + 3 || y === topY || (hasSteps && (y === setback1Y - 1 || y === setback2Y - 1));

    for (let x = tx0; x <= tx1; x++) {
      for (let z = tz0; z <= tz1; z++) {
        const edge = x === tx0 || x === tx1 || z === tz0 || z === tz1;
        if (!edge) continue;
        const along = (z === tz0 || z === tz1) ? (x - tx0) : (z - tz0);
        if (isStorefront) {
          safeSet(store, x, y, z, along % 2 === 0 ? trimId : BLOCK.WINDOW_LIT_WARM);
        } else if (isBelt) {
          safeSet(store, x, y, z, trimId);
        } else if (along % 2 === 0) {
          safeSet(store, x, y, z, wallId);
        } else {
          safeSet(store, x, y, z, pickWindow(rng, 0.36, 0.82));
        }
      }
    }
    safeFillBox(store, tx0 + 1, y, tz0 + 1, tx1 - 1, y, tz1 - 1, BLOCK.CONCRETE_DARK);
  }

  // Occasional ground-floor NYC cafe/deli awnings
  if (rng() < 0.55) {
    const awning = rng() < 0.5 ? BLOCK.AWNING_RED : BLOCK.AWNING_GREEN;
    safeFillBox(store, x0 + 2, GROUND_Y + 3, z0 - 1, Math.min(x1 - 2, x0 + 6), GROUND_Y + 3, z0 - 1, awning);
  }
  const fi = hasSteps ? (w >= 12 && d >= 12 ? 2 : 1) : 0;
  addRooftopDetails(store, x0 + fi, z0 + fi, x1 - fi, z1 - fi, topY, rng, false);
}

function fillMidtownBlock(store, x0, z0, x1, z1, rng, styleBias = 'mixed') {
  // Never encroach on any avenue or cross street
  const bx0 = Math.max(MIN_X, x0);
  const bx1 = Math.min(MAX_X, x1);
  const bz0 = Math.max(MIN_Z, z0);
  const bz1 = Math.min(MAX_Z, z1);
  const w = bx1 - bx0 + 1;
  const d = bz1 - bz0 + 1;
  if (w < 6 || d < 6) return;

  // Decide 1 grand tower or 2 complementary buildings along X
  const splitTwo = w >= 20 && rng() < 0.68;
  const lots = splitTwo
    ? [
        [bx0, bz0, bx0 + Math.floor(w / 2) - 2, bz1],
        [bx0 + Math.floor(w / 2) + 1, bz0, bx1, bz1],
      ]
    : [[bx0, bz0, bx1, bz1]];

  const glassPalettes = [
    [BLOCK.GLASS_SKY, BLOCK.STEEL_BRIGHT],
    [BLOCK.GLASS_DARK, BLOCK.STEEL_DARK],
    [BLOCK.GLASS_GOLD, BLOCK.STEEL_DARK],
    [BLOCK.GLASS_SKY, BLOCK.STEEL_DARK],
  ];
  const masonryPalettes = [
    [BLOCK.LIMESTONE, BLOCK.GRANITE],
    [BLOCK.TERRACOTTA, BLOCK.LIMESTONE],
    [BLOCK.RED_BRICK, BLOCK.LIMESTONE],
    [BLOCK.BROWNSTONE, BLOCK.SANDSTONE],
    [BLOCK.CONCRETE_LIGHT, BLOCK.CONCRETE_DARK],
  ];

  for (const [lx0, lz0, lx1, lz1] of lots) {
    // Safety verification against roads
    let hitRoad = false;
    for (let x = lx0; x <= lx1 && !hitRoad; x++) {
      if (isRoadX(x)) hitRoad = true;
    }
    for (let z = lz0; z <= lz1 && !hitRoad; z++) {
      if (isRoadZ(z)) hitRoad = true;
    }
    if (hitRoad) continue;

    // Slight variety in height — taller near 42nd/57th core, slightly lower toward far west/south
    const distFromCore = Math.hypot((lx0 + lx1) * 0.5 - 210, (lz0 + lz1) * 0.5 - 295);
    const coreBonus = Math.max(0, 26 - distFromCore * 0.22);
    const height = Math.round(clamp(26 + coreBonus + rng() * 44, 25, 92));

    const useGlass = styleBias === 'glass'
      ? rng() < 0.8
      : styleBias === 'masonry'
        ? rng() < 0.25
        : rng() < 0.52;

    if (useGlass) {
      const [g, m] = glassPalettes[Math.floor(rng() * glassPalettes.length)];
      buildCurtainWallTower(store, lx0, lz0, lx1, lz1, height, g, m, rng);
    } else {
      const [wa, tr] = masonryPalettes[Math.floor(rng() * masonryPalettes.length)];
      buildMasonryTower(store, lx0, lz0, lx1, lz1, height, wa, tr, rng);
    }
  }

  // Crisp street lamps & occasional street trees flanking block edges (never overhanging roads)
  addStreetLamp(store, bx0, bz0 - 1, 4);
  addStreetLamp(store, bx1, bz1 + 1, 4);
  if (rng() < 0.4 && !isRoadXZ(bx0, bz1 + 1)) {
    addTree(store, bx0 + 2, bz1 + 1, rng, null, 3);
  }
}

// =========================================================================
// MAIN EXPORT
// =========================================================================
export function buildMidtown(store) {
  const rng = mulberry32(20260420);
  store.landmarks = store.landmarks || {};
  store.landmarks.midtown = store.landmarks.midtown || {};

  // ---- Build All Iconic Midtown Hero Landmarks FIRST ----
  buildEmpireStateBuilding(store);
  buildChryslerBuilding(store);
  buildTimesSquare(store);
  buildGrandCentralTerminal(store);
  buildRockefellerCenter(store);
  buildPlazaHotel(store);
  build432ParkAve(store);
  buildCentralParkTower(store);
  buildSteinwayTower(store);
  buildFlatironBuilding(store);
  buildHudsonYardsAndVessel(store);

  // ---- Dense Varied Midtown Skyscraper Fill on Every Remaining Block ----
  // Row 1: Billionaires' Row / Central Park South (z = 230..253)
  fillMidtownBlock(store, 76, 231, 94, 253, rng, 'glass');
  fillMidtownBlock(store, 104, 231, 119, 253, rng, 'mixed');
  fillMidtownBlock(store, 130, 231, 155, 253, rng, 'glass');
  // (166..186 occupied by Central Park Tower, 204..216 by Steinway, 228..254 by Plaza Hotel, 264..278 by 432 Park Ave)
  fillMidtownBlock(store, 294, 231, 309, 253, rng, 'glass');

  // Row 2: Midtown North / 42nd–57th (z = 262..286)
  fillMidtownBlock(store, 76, 263, 94, 285, rng, 'glass');
  fillMidtownBlock(store, 104, 263, 119, 285, rng, 'masonry');
  // (130..155 covered by Times Square west neon tower, 166..187 by TKTS, 200..224 by 30 Rock, 226..252 by sunken Plaza)
  fillMidtownBlock(store, 264, 263, 283, 285, rng, 'glass');
  fillMidtownBlock(store, 294, 263, 309, 285, rng, 'mixed');

  // Row 3: Midtown Central / 34th–42nd (z = 294..318)
  // (76..94 occupied by 30 Hudson Yards, 130..155 by TS south neon tower, 166..184 by One Times Square,
  //  197..221 by One Vanderbilt + TS east neon wall, 224..254 by Grand Central, 264..284 by Chrysler!)
  fillMidtownBlock(store, 104, 295, 119, 317, rng, 'masonry');
  fillMidtownBlock(store, 294, 295, 309, 317, rng, 'glass');

  // Row 4: Midtown South / Herald & Empire State (z = 326..350)
  // (76..94 occupied by The Vessel plaza, 200..226 by Empire State Building!)
  fillMidtownBlock(store, 104, 327, 119, 349, rng, 'masonry');
  fillMidtownBlock(store, 130, 327, 155, 349, rng, 'mixed');
  fillMidtownBlock(store, 166, 327, 187, 349, rng, 'masonry');
  fillMidtownBlock(store, 230, 327, 253, 349, rng, 'mixed');
  fillMidtownBlock(store, 264, 327, 283, 349, rng, 'glass');
  fillMidtownBlock(store, 294, 327, 309, 349, rng, 'masonry');

  // Row 5: Flatiron / Chelsea / Gramercy (z = 358..381)
  // (200..220 occupied by Flatiron, 226..253 by Madison Square Park!)
  fillMidtownBlock(store, 76, 359, 94, 380, rng, 'masonry');
  fillMidtownBlock(store, 104, 359, 119, 380, rng, 'masonry');
  fillMidtownBlock(store, 130, 359, 155, 380, rng, 'masonry');
  fillMidtownBlock(store, 166, 359, 187, 380, rng, 'mixed');
  fillMidtownBlock(store, 264, 359, 283, 380, rng, 'masonry');
  fillMidtownBlock(store, 294, 359, 309, 380, rng, 'mixed');

  // ---- Guarantee Manhattanhenge 42nd St & Major Corridors Have Crisp Warm Street Lamps ----
  for (let x = 84; x <= 304; x += 24) {
    if (!isRoadX(x)) {
      addStreetLamp(store, x, 287, 4);
      addStreetLamp(store, x, 293, 4);
    }
  }
  // Register a couple of warm golden canyon bounce lights along 42nd St for sunrise/night drama
  safeAddLight(store, 240, 20, 290, 1.0, 0.78, 0.42, 1.6, 26);
  safeAddLight(store, 274, 20, 290, 1.0, 0.76, 0.40, 1.6, 26);
}
