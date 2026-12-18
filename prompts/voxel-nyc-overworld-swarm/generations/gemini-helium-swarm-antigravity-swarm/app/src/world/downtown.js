import { GROUND_Y, WATER_LEVEL, BLOCK, AVENUES, STREETS } from '../core/contracts.js';
import { mulberry32 } from '../core/voxelStore.js';

const MAX_Y = 143;

// Brooklyn Bridge & Manhattan Bridge approach clearances (east edge of Manhattan)
const BROOKLYN_BRIDGE_CLEAR = { x0: 302, x1: 319, z0: 455, z1: 473 };
const MANHATTAN_BRIDGE_CLEAR = { x0: 308, x1: 319, z0: 411, z1: 425 };

// ─────────────────────────────────────────────────────────────────────────────
// Safety & geometry helpers
// ─────────────────────────────────────────────────────────────────────────────

function clampY(y) {
  return Math.max(0, Math.min(MAX_Y, y | 0));
}

function isOnLand(store, x, z) {
  const ix = x | 0;
  const iz = z | 0;
  if (!store.inBounds(ix, GROUND_Y, iz)) return false;
  const g = store.get(ix, GROUND_Y, iz);
  return g !== BLOCK.WATER && g !== BLOCK.AIR;
}

function isDrySupport(store, x, z) {
  const ix = x | 0;
  const iz = z | 0;
  if (!store.inBounds(ix, GROUND_Y, iz)) return false;
  const g = store.get(ix, GROUND_Y, iz);
  if (g === BLOCK.WATER || g === BLOCK.AIR) return false;
  const under = store.get(ix, WATER_LEVEL, iz);
  return under !== BLOCK.WATER && under !== BLOCK.AIR;
}

function allOnLand(store, x0, z0, x1, z1) {
  for (let z = z0; z <= z1; z++) {
    for (let x = x0; x <= x1; x++) {
      if (!isOnLand(store, x, z)) return false;
    }
  }
  return true;
}

function overlapsRect(ax0, az0, ax1, az1, bx0, bz0, bx1, bz1) {
  return ax0 <= bx1 && ax1 >= bx0 && az0 <= bz1 && az1 >= bz0;
}

function isRoadXZ(x, z) {
  for (let i = 0; i < AVENUES.length; i++) {
    const a = AVENUES[i];
    if (x >= a.x0 && x <= a.x1) return true;
  }
  for (let i = 0; i < STREETS.length; i++) {
    const s = STREETS[i];
    if (z >= s.z0 && z <= s.z1) return true;
  }
  return false;
}

function safeSet(store, x, y, z, id) {
  const ix = x | 0;
  const iy = y | 0;
  const iz = z | 0;
  if (iy < 0 || iy > MAX_Y) return;
  if (store.inBounds(ix, iy, iz)) store.set(ix, iy, iz, id);
}

function safeFill(store, x0, y0, z0, x1, y1, z1, id) {
  store.fillBox(x0 | 0, clampY(y0), z0 | 0, x1 | 0, clampY(y1), z1 | 0, id);
}

function fillLandSurface(store, x0, z0, x1, z1, blockId) {
  for (let z = z0; z <= z1; z++) {
    for (let x = x0; x <= x1; x++) {
      if (isOnLand(store, x, z) && !isRoadXZ(x, z)) {
        safeSet(store, x, GROUND_Y, z, blockId);
      }
    }
  }
}

function addFoundationDownToBed(store, x0, z0, x1, z1, id = BLOCK.GRANITE) {
  for (let z = z0; z <= z1; z++) {
    for (let x = x0; x <= x1; x++) {
      if (!store.inBounds(x, GROUND_Y, z) || isRoadXZ(x, z)) continue;
      // Only build stone pilings underneath cells actually sitting over water
      if (store.get(x, WATER_LEVEL, z) !== BLOCK.WATER && store.get(x, GROUND_Y, z) !== BLOCK.AIR) continue;
      for (let y = GROUND_Y; y >= 5; y--) {
        const cur = store.get(x, y, z);
        if (cur === BLOCK.AIR || cur === BLOCK.WATER) {
          safeSet(store, x, y, z, id);
        } else if (y < WATER_LEVEL - 1) {
          break;
        }
      }
    }
  }
}

function lerp(a, b, t) {
  return a + (b - a) * t;
}

// ─────────────────────────────────────────────────────────────────────────────
// Botanical & street furniture helpers
// ─────────────────────────────────────────────────────────────────────────────

function plantTree(store, x, z, baseY, style, rng) {
  if (!store.inBounds(x, baseY + 1, z)) return;
  let logId = BLOCK.OAK_LOG;
  let leafId = BLOCK.OAK_LEAVES;
  let h = 4 + Math.floor(rng() * 3);

  if (style === 'cherry') {
    leafId = BLOCK.CHERRY_LEAVES;
    h = 4 + Math.floor(rng() * 2);
  } else if (style === 'gold') {
    leafId = BLOCK.AUTUMN_LEAVES_GOLD;
    h = 5 + Math.floor(rng() * 2);
  } else if (style === 'red') {
    leafId = BLOCK.AUTUMN_LEAVES_RED;
    h = 4 + Math.floor(rng() * 2);
  } else if (style === 'birch') {
    logId = BLOCK.BIRCH_LOG;
    leafId = BLOCK.OAK_LEAVES;
    h = 5 + Math.floor(rng() * 2);
  } else if (style === 'willow') {
    leafId = BLOCK.WILLOW_LEAVES;
    h = 5 + Math.floor(rng() * 2);
  }

  for (let i = 1; i <= h; i++) {
    safeSet(store, x, baseY + i, z, logId);
  }

  const topY = baseY + h;
  const r = style === 'willow' ? 2.5 : 2.1 + rng() * 0.6;
  for (let dy = -1; dy <= 2; dy++) {
    const rad = dy === 2 ? r * 0.52 : dy === 1 ? r * 0.85 : r;
    const ir = Math.ceil(rad);
    for (let dz = -ir; dz <= ir; dz++) {
      for (let dx = -ir; dx <= ir; dx++) {
        const d2 = dx * dx + dz * dz + dy * dy * 0.9;
        if (d2 <= rad * rad + (rng() * 0.45 - 0.15)) {
          const lx = x + dx;
          const ly = topY + dy;
          const lz = z + dz;
          if (store.inBounds(lx, ly, lz) && store.get(lx, ly, lz) === BLOCK.AIR) {
            safeSet(store, lx, ly, lz, leafId);
          }
        }
      }
    }
  }

  if (style === 'willow') {
    for (let dz = -2; dz <= 2; dz++) {
      for (let dx = -2; dx <= 2; dx++) {
        if (Math.abs(dx) === 2 || Math.abs(dz) === 2) {
          if (rng() > 0.35) {
            const drop = 1 + Math.floor(rng() * 3);
            for (let k = 1; k <= drop; k++) {
              const ly = topY - k;
              if (ly > baseY + 1 && store.get(x + dx, ly, z + dz) === BLOCK.AIR) {
                safeSet(store, x + dx, ly, z + dz, leafId);
              }
            }
          }
        }
      }
    }
  }
}

function placeLampPost(store, x, z, baseY = GROUND_Y, height = 4) {
  if (!store.inBounds(x, baseY + height + 1, z)) return;
  for (let i = 1; i <= height; i++) {
    safeSet(store, x, baseY + i, z, BLOCK.STEEL_DARK);
  }
  safeSet(store, x, baseY + height + 1, z, BLOCK.LAMP_GLOW);
}

function placeWaterTower(store, cx, y0, cz) {
  // 4 steel legs
  safeFill(store, cx - 1, y0, cz - 1, cx - 1, y0 + 2, cz - 1, BLOCK.STEEL_DARK);
  safeFill(store, cx + 1, y0, cz - 1, cx + 1, y0 + 2, cz - 1, BLOCK.STEEL_DARK);
  safeFill(store, cx - 1, y0, cz + 1, cx - 1, y0 + 2, cz + 1, BLOCK.STEEL_DARK);
  safeFill(store, cx + 1, y0, cz + 1, cx + 1, y0 + 2, cz + 1, BLOCK.STEEL_DARK);
  // Cedar tank
  safeFill(store, cx - 1, y0 + 3, cz - 1, cx + 1, y0 + 5, cz + 1, BLOCK.WOOD_PLANKS);
  // Iron hoops accents on corners
  safeSet(store, cx, y0 + 6, cz, BLOCK.CONCRETE_DARK);
  safeFill(store, cx - 1, y0 + 6, cz, cx + 1, y0 + 6, cz, BLOCK.CONCRETE_DARK);
  safeFill(store, cx, y0 + 6, cz - 1, cx, y0 + 6, cz + 1, BLOCK.CONCRETE_DARK);
  safeSet(store, cx, y0 + 7, cz, BLOCK.STEEL_DARK);
}

function addFireEscape(store, x, z, dxOut, dzOut, yStart, yEnd) {
  for (let y = yStart; y <= yEnd; y += 4) {
    // Horizontal landing balcony
    if (dxOut !== 0) {
      for (let dz = -1; dz <= 1; dz++) {
        safeSet(store, x + dxOut, y, z + dz, BLOCK.STEEL_DARK);
      }
      // Diagonal stair bar up to next landing
      if (y + 4 <= yEnd) {
        safeSet(store, x + dxOut, y + 1, z - 1, BLOCK.STEEL_DARK);
        safeSet(store, x + dxOut, y + 2, z, BLOCK.STEEL_DARK);
        safeSet(store, x + dxOut, y + 3, z + 1, BLOCK.STEEL_DARK);
      }
    } else {
      for (let dx = -1; dx <= 1; dx++) {
        safeSet(store, x + dx, y, z + dzOut, BLOCK.STEEL_DARK);
      }
      if (y + 4 <= yEnd) {
        safeSet(store, x - 1, y + 1, z + dzOut, BLOCK.STEEL_DARK);
        safeSet(store, x, y + 2, z + dzOut, BLOCK.STEEL_DARK);
        safeSet(store, x + 1, y + 3, z + dzOut, BLOCK.STEEL_DARK);
      }
    }
  }
}

// ─────────────────────────────────────────────────────────────────────────────
// LANDMARK 1: ONE WORLD TRADE CENTER / FREEDOM TOWER (x=129..156, z=454..478, y->140)
// ─────────────────────────────────────────────────────────────────────────────

function buildOneWTC(store, rng) {
  const x0 = 129, x1 = 156, z0 = 454, z1 = 478;
  const cx = 142.5;
  const cz = 466.0;

  // Granite plaza apron around base
  fillLandSurface(store, 128, 453, 157, 479, BLOCK.GRANITE);

  // Fortified square podium (y = 15..28) with crisp vertical silver-glass fins
  for (let y = 15; y <= 28; y++) {
    const isBand = y === 19 || y === 24 || y === 28;
    for (let z = z0; z <= z1; z++) {
      for (let x = x0; x <= x1; x++) {
        const onEdgeX = x === x0 || x === x1;
        const onEdgeZ = z === z0 || z === z1;
        const onEdge = onEdgeX || onEdgeZ;
        if (!onEdge && y < 28) continue;

        // Keep street corridor z=462..466 gracefully vaulted as a grand lobby portal (y=14..19)
        if (z >= 462 && z <= 466 && y <= 19) {
          if (y === 19 && (x === x0 || x === x1)) {
            safeSet(store, x, y, z, BLOCK.STEEL_BRIGHT);
          } else {
            safeSet(store, x, y, z, BLOCK.AIR);
          }
          continue;
        }

        if (y === 28 && !onEdge) {
          safeSet(store, x, y, z, BLOCK.CONCRETE_DARK);
          continue;
        }

        const isCorner = Math.abs(x - cx) > 12 && Math.abs(z - cz) > 10.5;
        if (isCorner || isBand) {
          safeSet(store, x, y, z, BLOCK.STEEL_BRIGHT);
        } else if (y === 15) {
          safeSet(store, x, y, z, BLOCK.GRANITE);
        } else {
          const coord = onEdgeX ? z : x;
          if (coord % 2 === 0) {
            safeSet(store, x, y, z, BLOCK.GLASS_DARK);
          } else {
            safeSet(store, x, y, z, y >= 21 && y <= 23 && rng() < 0.45 ? BLOCK.GLASS_SKY : BLOCK.GRANITE);
          }
        }
      }
    }
  }

  // Interior lobby floor & subtle core piers outside road portal
  safeFill(store, 134, 15, 456, 151, 27, 460, BLOCK.CONCRETE_DARK);
  safeFill(store, 134, 15, 468, 151, 27, 476, BLOCK.CONCRETE_DARK);
  // Warm glass portal ceiling glow
  for (let x = x0 + 1; x < x1; x += 3) {
    safeSet(store, x, 20, 464, BLOCK.WINDOW_LIT_WARM);
  }

  // Transition parapet collar (y = 29)
  safeFill(store, x0, 29, z0, x1, 29, z1, BLOCK.STEEL_BRIGHT);
  safeFill(store, x0 + 2, 29, z0 + 2, x1 - 2, 29, z1 - 2, BLOCK.CONCRETE_LIGHT);

  // Iconic 8 alternating tapered triangular chamfered facets (y = 30..117)
  // Exact convex intersection of an axis-aligned square (half-size a(t))
  // and a 45-degree rotated square (half-size b(t)):
  //   t = 0.0 -> Manhattan-aligned square
  //   t = 0.5 -> crisp regular octagon
  //   t = 1.0 -> 45-degree rotated square
  const yStart = 30;
  const yEnd = 117;
  const SQRT2_INV = 0.70710678;

  for (let y = yStart; y <= yEnd; y++) {
    const t = (y - yStart) / (yEnd - yStart);
    const a = lerp(12.8, 12.2, t);
    const b = lerp(18.2, 8.4, t);
    const isFloorLine = y % 6 === 0;
    const isObsDeck = y >= 104 && y <= 107;
    const isObsGlow = y === 106;
    const isMechBand = y === 64 || y === 65 || y === 112;

    const minX = Math.floor(cx - a - 1);
    const maxX = Math.ceil(cx + a + 1);
    const minZ = Math.floor(cz - a - 1);
    const maxZ = Math.ceil(cz + a + 1);

    for (let z = minZ; z <= maxZ; z++) {
      const dz = z - cz;
      const adz = Math.abs(dz);
      for (let x = minX; x <= maxX; x++) {
        const dx = x - cx;
        const adx = Math.abs(dx);
        const dAxis = Math.max(adx, adz);
        const dDiag = (adx + adz) * SQRT2_INV;

        const inside = dAxis <= a && dDiag <= b;
        if (!inside) continue;

        const distAxis = a - dAxis;
        const distDiag = b - dDiag;
        const isShell = distAxis < 1.05 || distDiag < 1.05 || y === yEnd;
        if (!isShell) continue;

        // Crisp steel mullions right along the 8 triangular facet seam edges!
        const isRidgeSeam = Math.abs(distAxis - distDiag) < 0.78;
        if (isRidgeSeam) {
          safeSet(store, x, y, z, BLOCK.STEEL_BRIGHT);
          continue;
        }

        if (y === yEnd) {
          safeSet(store, x, y, z, BLOCK.CONCRETE_LIGHT);
          continue;
        }

        if (isObsDeck) {
          if (isObsGlow) {
            safeSet(store, x, y, z, (x + z) % 3 === 0 ? BLOCK.NEON_CYAN : BLOCK.WINDOW_LIT_COOL);
          } else {
            safeSet(store, x, y, z, BLOCK.GLASS_CLEAR);
          }
          continue;
        }

        if (isMechBand) {
          safeSet(store, x, y, z, BLOCK.STEEL_DARK);
          continue;
        }

        // Shade every angled facet with distinct glass tone so sunrise hits every triangle differently!
        const onDiagFacet = distDiag < distAxis;
        let blockId;

        if (onDiagFacet) {
          // 4 diagonal triangular facets pointing UPWARD
          if (dx >= 0 && dz >= 0) {
            // SE facet catches blaze of golden sunrise!
            blockId = isFloorLine ? BLOCK.GLASS_SKY : BLOCK.GLASS_GOLD;
          } else if (dx >= 0 && dz < 0) {
            // NE facet reflects shimmering pale-gold sunrise sky!
            blockId = (y + x) % 5 === 0 ? BLOCK.GLASS_GOLD : BLOCK.GLASS_SKY;
          } else if (dx < 0 && dz >= 0) {
            // SW facet cool cerulean sky
            blockId = isFloorLine ? BLOCK.GLASS_DARK : BLOCK.GLASS_SKY;
          } else {
            // NW facet deep cool twilight reflection
            blockId = (y + z) % 4 === 0 ? BLOCK.GLASS_SKY : BLOCK.GLASS_DARK;
          }
        } else {
          // 4 cardinal triangular facets pointing DOWNWARD
          if (adx > adz) {
            if (dx > 0) {
              // East face bathed in golden sunrise
              blockId = isFloorLine ? BLOCK.GLASS_DARK : (rng() < 0.14 ? BLOCK.WINDOW_LIT_WARM : BLOCK.GLASS_GOLD);
            } else {
              // West face cool mirror blue
              blockId = isFloorLine ? BLOCK.STEEL_BLUE : (rng() < 0.14 ? BLOCK.WINDOW_LIT_COOL : BLOCK.GLASS_SKY);
            }
          } else {
            if (dz > 0) {
              // South face crisp sky mirror
              blockId = isFloorLine ? BLOCK.STEEL_BLUE : (rng() < 0.12 ? BLOCK.WINDOW_LIT_WARM : BLOCK.GLASS_SKY);
            } else {
              // North face rich crisp glass
              blockId = isFloorLine ? BLOCK.GLASS_DARK : (rng() < 0.12 ? BLOCK.WINDOW_LIT_COOL : BLOCK.GLASS_SKY);
            }
          }
        }

        // Occasional warm/cool interior office glow visible inside curtain wall
        if (!isFloorLine && rng() < 0.085) {
          blockId = rng() < 0.55 ? BLOCK.WINDOW_LIT_WARM : BLOCK.WINDOW_LIT_COOL;
        }

        safeSet(store, x, y, z, blockId);
      }
    }
  }

  // Roof cap & crisp parapet rim (y = 117..118)
  const rcx = Math.round(cx);
  const rcz = Math.round(cz);
  for (let dz = -9; dz <= 9; dz++) {
    for (let dx = -9; dx <= 9; dx++) {
      const adx = Math.abs(dx);
      const adz = Math.abs(dz);
      if ((adx + adz) * SQRT2_INV <= 8.5) {
        safeSet(store, rcx + dx, 118, rcz + dz, BLOCK.CONCRETE_LIGHT);
        if ((adx + adz) * SQRT2_INV >= 7.2) {
          safeSet(store, rcx + dx, 118, rcz + dz, BLOCK.STEEL_BRIGHT);
        }
      }
    }
  }

  // White communications ring (y = 118..122)
  for (let y = 118; y <= 122; y++) {
    const rOuter = y === 120 ? 5.6 : 5.0;
    const rInner = y === 120 ? 3.8 : 3.2;
    for (let dz = -6; dz <= 6; dz++) {
      for (let dx = -6; dx <= 6; dx++) {
        const d = Math.hypot(dx, dz);
        if (d <= rOuter && d >= rInner) {
          safeSet(store, rcx + dx, y, rcz + dz, y === 121 ? BLOCK.NEON_WHITE : BLOCK.CONCRETE_LIGHT);
        }
      }
    }
  }

  // Base collar around spire
  store.fillCylinder(rcx, 119, rcz, 2.2, 4, BLOCK.STEEL_BRIGHT, false);

  // Towering spire reaching y = 140 (STEEL_BRIGHT + NEON_WHITE + NEON_CYAN beacon)
  for (let y = 123; y <= 140; y++) {
    if (y <= 127) {
      safeFill(store, rcx - 1, y, rcz - 1, rcx + 1, y, rcz + 1, BLOCK.STEEL_BRIGHT);
      safeSet(store, rcx, y, rcz, BLOCK.NEON_WHITE);
    } else if (y <= 133) {
      safeSet(store, rcx, y, rcz, y === 130 ? BLOCK.NEON_CYAN : BLOCK.STEEL_BRIGHT);
      if (y === 129 || y === 132) {
        safeSet(store, rcx - 1, y, rcz, BLOCK.STEEL_BRIGHT);
        safeSet(store, rcx + 1, y, rcz, BLOCK.STEEL_BRIGHT);
        safeSet(store, rcx, y, rcz - 1, BLOCK.STEEL_BRIGHT);
        safeSet(store, rcx, y, rcz + 1, BLOCK.STEEL_BRIGHT);
      }
    } else if (y <= 138) {
      safeSet(store, rcx, y, rcz, y === 136 ? BLOCK.NEON_CYAN : BLOCK.NEON_WHITE);
    } else if (y === 139) {
      safeSet(store, rcx, y, rcz, BLOCK.NEON_CYAN);
    } else {
      safeSet(store, rcx, y, rcz, BLOCK.NEON_WHITE);
    }
  }

  // Dynamic lights for One WTC
  store.addLight({ x: rcx, y: 141, z: rcz, r: 0.65, g: 0.92, b: 1.0, intensity: 4.2, radius: 36, flicker: 0.12 });
  store.addLight({ x: rcx, y: 121, z: rcz, r: 0.9, g: 0.96, b: 1.0, intensity: 2.6, radius: 22, flicker: 0.0 });
  store.addLight({ x: rcx + 10, y: 106, z: rcz, r: 0.55, g: 0.85, b: 1.0, intensity: 2.2, radius: 24, flicker: 0.0 });
  store.addLight({ x: rcx + 13, y: 20, z: rcz, r: 1.0, g: 0.82, b: 0.55, intensity: 1.8, radius: 18, flicker: 0.0 });
}

// ─────────────────────────────────────────────────────────────────────────────
// LANDMARK 2: 9/11 MEMORIAL REFLECTING POOLS & OAK GROVE (x=130..156, z=486..510)
// ─────────────────────────────────────────────────────────────────────────────

function buildMemorialPools(store, rng) {
  // Serene stone memorial plaza
  fillLandSurface(store, 128, 485, 157, 511, BLOCK.SIDEWALK);

  const pools = [
    { x0: 132, z0: 493, x1: 141, z1: 502 },
    { x0: 145, z0: 493, x1: 154, z1: 502 },
  ];

  for (const p of pools) {
    // Low bronze-granite engraved parapet rim
    for (let z = p.z0 - 1; z <= p.z1 + 1; z++) {
      for (let x = p.x0 - 1; x <= p.x1 + 1; x++) {
        const edge = x === p.x0 - 1 || x === p.x1 + 1 || z === p.z0 - 1 || z === p.z1 + 1;
        if (edge) {
          safeSet(store, x, 14, z, BLOCK.GRANITE);
          safeSet(store, x, 15, z, BLOCK.CONCRETE_DARK);
        }
      }
    }

    // Recessed waterfall walls & central dark void
    for (let z = p.z0; z <= p.z1; z++) {
      for (let x = p.x0; x <= p.x1; x++) {
        const distEdge = Math.min(x - p.x0, p.x1 - x, z - p.z0, p.z1 - z);
        if (distEdge === 0) {
          // Top waterfall weir spilling down recessed granite walls
          safeSet(store, x, 14, z, BLOCK.WATER);
          safeSet(store, x, 13, z, BLOCK.WATER);
          safeSet(store, x, 12, z, BLOCK.WATER);
          safeSet(store, x, 11, z, BLOCK.GRANITE);
        } else if (distEdge === 1) {
          // Shallow outer basin with smooth water reflection
          safeSet(store, x, 14, z, BLOCK.AIR);
          safeSet(store, x, 13, z, BLOCK.AIR);
          safeSet(store, x, 12, z, BLOCK.WATER);
          safeSet(store, x, 11, z, BLOCK.WATER);
          safeSet(store, x, 10, z, BLOCK.CONCRETE_DARK);
        } else if (distEdge === 2) {
          // Inner void rim ledge
          safeSet(store, x, 14, z, BLOCK.AIR);
          safeSet(store, x, 13, z, BLOCK.AIR);
          safeSet(store, x, 12, z, BLOCK.WATER);
          safeSet(store, x, 11, z, BLOCK.WATER);
          safeSet(store, x, 10, z, BLOCK.GRANITE);
        } else {
          // Deep solemn black central void
          safeSet(store, x, 14, z, BLOCK.AIR);
          safeSet(store, x, 13, z, BLOCK.AIR);
          safeSet(store, x, 12, z, BLOCK.WATER);
          safeSet(store, x, 11, z, BLOCK.AIR);
          safeSet(store, x, 10, z, BLOCK.BEDROCK_STONE);
          safeSet(store, x, 9, z, BLOCK.BEDROCK_STONE);
        }
      }
    }

    // Subtle warm memorial corner lights
    safeSet(store, p.x0 - 1, 15, p.z0 - 1, BLOCK.LAMP_GLOW);
    safeSet(store, p.x1 + 1, 15, p.z0 - 1, BLOCK.LAMP_GLOW);
    safeSet(store, p.x0 - 1, 15, p.z1 + 1, BLOCK.LAMP_GLOW);
    safeSet(store, p.x1 + 1, 15, p.z1 + 1, BLOCK.LAMP_GLOW);
  }

  // Serene oak grove framing the twin pools
  const treeCoords = [
    [131, 488], [137, 488], [143, 488], [149, 488], [155, 488],
    [131, 507], [137, 507], [143, 507], [149, 507], [155, 507],
    [143, 497],
  ];
  for (const [tx, tz] of treeCoords) {
    safeSet(store, tx, GROUND_Y, tz, BLOCK.GRASS);
    plantTree(store, tx, tz, GROUND_Y, 'oak', rng);
  }

  // Quiet wooden memorial benches
  safeFill(store, 134, 15, 505, 138, 15, 505, BLOCK.WOOD_PLANKS);
  safeFill(store, 147, 15, 505, 151, 15, 505, BLOCK.WOOD_PLANKS);
  safeFill(store, 134, 15, 490, 138, 15, 490, BLOCK.WOOD_PLANKS);
  safeFill(store, 147, 15, 490, 151, 15, 490, BLOCK.WOOD_PLANKS);

  store.addLight({ x: 136.5, y: 16.5, z: 497.5, r: 1.0, g: 0.85, b: 0.62, intensity: 1.6, radius: 18, flicker: 0.0 });
  store.addLight({ x: 149.5, y: 16.5, z: 497.5, r: 1.0, g: 0.85, b: 0.62, intensity: 1.6, radius: 18, flicker: 0.0 });
}

// ─────────────────────────────────────────────────────────────────────────────
// LANDMARK 3: OCULUS TRANSPORTATION HUB (x=165..188, z=486..508)
// ─────────────────────────────────────────────────────────────────────────────

function buildOculus(store) {
  const cx = 176.5;
  const cz = 497.0;

  // White marble oval plaza
  for (let z = 486; z <= 508; z++) {
    for (let x = 165; x <= 188; x++) {
      const nx = (x - cx) / 11.8;
      const nz = (z - cz) / 11.0;
      if (nx * nx + nz * nz <= 1.08) {
        safeSet(store, x, GROUND_Y, z, BLOCK.MARBLE);
      }
    }
  }

  // Central luminous atrium floor
  for (let z = 493; z <= 501; z++) {
    for (let x = 168; x <= 185; x++) {
      safeSet(store, x, 14, z, BLOCK.MARBLE);
      if ((x + z) % 2 === 0 && z >= 496 && z <= 498) {
        safeSet(store, x, 14, z, BLOCK.WINDOW_LIT_WARM);
      }
    }
  }

  // Sculptural ribbed winged arches soaring skyward along x = 166..187
  for (let x = 166; x <= 187; x++) {
    const u = (x - cx) / 10.8; // -1..1 along dove length
    const envelope = Math.max(0.08, 1 - u * u);
    const isRib = (x - 166) % 2 === 0;
    const ribHeight = 5 + envelope * 15; // reaches y ~ 34 at center!
    const wingSpan = 3.5 + envelope * 7.8; // reaches z = 486..508

    // Glowing skylight spine down center ridge (z = 497)
    const spineY = Math.round(16 + ribHeight * 0.62);
    safeSet(store, x, spineY, 497, isRib ? BLOCK.CONCRETE_LIGHT : BLOCK.NEON_WHITE);
    if (envelope > 0.25) {
      safeSet(store, x, spineY, 496, BLOCK.GLASS_CLEAR);
      safeSet(store, x, spineY, 498, BLOCK.GLASS_CLEAR);
    }

    if (isRib) {
      // Sweeping winged ribs curving UP and OUTWARD from the spine
      for (const side of [-1, 1]) {
        const steps = 14;
        for (let i = 0; i <= steps; i++) {
          const s = i / steps; // 0 = base hull, 1 = soaring wingtip!
          // Inner curved dome rib enclosing the bright white concourse
          const dzDome = side * (s * (wingSpan * 0.62));
          const yDome = 15 + Math.cos(s * Math.PI * 0.5) * (ribHeight * 0.68);
          safeSet(store, x, Math.round(yDome), Math.round(cz + dzDome), BLOCK.MARBLE);

          // Outer soaring feathered dove wing spine flaring outward
          const dzWing = side * (2.6 + s * (wingSpan - 2.4));
          const yWing = 17 + s * (ribHeight * 0.92) + Math.sin(s * Math.PI) * 1.6;
          safeSet(store, x, Math.round(yWing), Math.round(cz + dzWing), BLOCK.CONCRETE_LIGHT);
          if (s > 0.45 && s < 0.95) {
            safeSet(store, x, Math.round(yWing) - 1, Math.round(cz + dzWing), BLOCK.MARBLE);
          }
        }
      }
    } else if (envelope > 0.22) {
      // Delicate glass curtain between the ribs
      for (const side of [-1, 1]) {
        const steps = 8;
        for (let i = 1; i < steps; i++) {
          const s = i / steps;
          const dzDome = side * (s * (wingSpan * 0.60));
          const yDome = 15 + Math.cos(s * Math.PI * 0.5) * (ribHeight * 0.66);
          safeSet(store, x, Math.round(yDome), Math.round(cz + dzDome), BLOCK.GLASS_CLEAR);
        }
      }
    }
  }

  // Grand bright entrance archways at East/West prow tips
  safeFill(store, 166, 15, 495, 167, 19, 499, BLOCK.AIR);
  safeFill(store, 186, 15, 495, 187, 19, 499, BLOCK.AIR);
  safeFill(store, 166, 15, 495, 166, 18, 495, BLOCK.MARBLE);
  safeFill(store, 166, 15, 499, 166, 18, 499, BLOCK.MARBLE);
  safeFill(store, 187, 15, 495, 187, 18, 495, BLOCK.MARBLE);
  safeFill(store, 187, 15, 499, 187, 18, 499, BLOCK.MARBLE);

  store.addLight({ x: cx, y: 21, z: cz, r: 0.95, g: 0.97, b: 1.0, intensity: 2.5, radius: 22, flicker: 0.0 });
}

// ─────────────────────────────────────────────────────────────────────────────
// LANDMARK 4: WALL STREET, NYSE, 40 WALL, WOOLWORTH, TRINITY & CHARGING BULL
// ─────────────────────────────────────────────────────────────────────────────

function buildNYSE(store) {
  const x0 = 200, x1 = 226, z0 = 490, z1 = 510;
  fillLandSurface(store, 198, 488, 228, 511, BLOCK.GRANITE);

  // Classical stepped marble podium
  safeFill(store, x0, 15, z0, x1, 16, z1, BLOCK.MARBLE);
  safeFill(store, x0 + 1, 17, z0 + 1, x1 - 1, 17, z1 - 1, BLOCK.MARBLE);

  // Main temple hall behind portico
  store.fillHollowBox(x0 + 1, 18, z0 + 1, x1 - 1, 32, z1 - 4, BLOCK.MARBLE, BLOCK.MARBLE, BLOCK.CONCRETE_LIGHT);
  // Subtle recessed classical arched bays on the back portico wall (z = 506)
  for (let x = x0 + 3; x <= x1 - 3; x += 4) {
    safeFill(store, x, 19, z1 - 4, x + 2, 28, z1 - 4, BLOCK.GLASS_DARK);
    safeFill(store, x + 1, 20, z1 - 4, x + 1, 26, z1 - 4, BLOCK.WINDOW_LIT_WARM);
  }
  // Ornate side windows
  for (let z = z0 + 3; z <= z1 - 6; z += 4) {
    safeFill(store, x0 + 1, 20, z, x0 + 1, 28, z + 1, BLOCK.WINDOW_LIT_WARM);
    safeFill(store, x1 - 1, 20, z, x1 - 1, 28, z + 1, BLOCK.WINDOW_LIT_WARM);
  }

  // Grand bronze-framed main doors
  safeFill(store, 211, 18, z1 - 4, 215, 22, z1 - 4, BLOCK.CONCRETE_DARK);
  safeFill(store, 212, 18, z1 - 4, 214, 21, z1 - 4, BLOCK.WINDOW_LIT_WARM);

  // 6 towering fluted Greek-Revival marble columns along South Wall Street facade
  const colXs = [203, 207, 211, 215, 219, 223];
  for (const cx of colXs) {
    safeFill(store, cx, 18, 509, cx, 30, 509, BLOCK.MARBLE);
    safeFill(store, cx, 18, 508, cx, 30, 508, BLOCK.LIMESTONE);
    // Column base & Corinthian capital
    safeFill(store, cx - 1, 18, 509, cx + 1, 18, 509, BLOCK.LIMESTONE);
    safeFill(store, cx - 1, 31, 509, cx + 1, 31, 509, BLOCK.MARBLE);
  }

  // Vertical US/NYSE banners hanging between outer columns
  const bannerCols = [205, 209, 217, 221];
  for (let i = 0; i < bannerCols.length; i++) {
    const bx = bannerCols[i];
    safeFill(store, bx, 21, 509, bx, 29, 509, i % 2 === 0 ? BLOCK.AWNING_RED : BLOCK.STEEL_BLUE);
    safeSet(store, bx, 25, 509, BLOCK.MARBLE);
    safeSet(store, bx, 29, 509, BLOCK.GOLD_METAL);
  }
  // Central Wall St gold crest banner
  safeFill(store, 213, 22, 509, 213, 29, 509, BLOCK.STEEL_BLUE);
  safeSet(store, 213, 26, 509, BLOCK.NEON_GOLD);

  // Entablature frieze
  safeFill(store, x0, 31, z1 - 3, x1, 32, z1, BLOCK.MARBLE);
  safeFill(store, x0 + 1, 32, z1, x1 - 1, 32, z1, BLOCK.GOLD_METAL);

  // Sculpted triangular marble pediment facing Wall Street
  for (let i = 0; i <= 5; i++) {
    const py = 33 + i;
    const inset = i * 2 + (i > 2 ? 1 : 0);
    if (x0 + inset > x1 - inset) break;
    safeFill(store, x0 + inset, py, z1 - 3, x1 - inset, py, z1, BLOCK.MARBLE);
    // Tympanum recessed sculpture relief
    if (x0 + inset + 2 <= x1 - inset - 2 && i < 4) {
      safeFill(store, x0 + inset + 2, py, z1, x1 - inset - 2, py, z1, i % 2 === 0 ? BLOCK.LIMESTONE : BLOCK.GOLD_METAL);
    }
    // Crisp pitched roof edge behind pediment
    safeFill(store, x0 + inset, py, z0 + 1, x1 - inset, py, z1 - 4, BLOCK.CONCRETE_LIGHT);
  }

  // Subtle skylight atop hall
  safeFill(store, 208, 38, 495, 218, 38, 503, BLOCK.GLASS_SKY);

  // Warm facade uplights
  store.addLight({ x: 207, y: 20, z: 511, r: 1.0, g: 0.84, b: 0.56, intensity: 2.0, radius: 18, flicker: 0.0 });
  store.addLight({ x: 219, y: 20, z: 511, r: 1.0, g: 0.84, b: 0.56, intensity: 2.0, radius: 18, flicker: 0.0 });
}

function build40WallStreet(store, rng) {
  const x0 = 229, x1 = 252, z0 = 488, z1 = 510;
  const cx = 240.5, cz = 499.0;

  // Grand limestone/granite base & shaft (y = 15..68)
  const tiers = [
    { inset: 0, y0: 15, y1: 30, wall: BLOCK.GRANITE },
    { inset: 2, y0: 31, y1: 52, wall: BLOCK.LIMESTONE },
    { inset: 4, y0: 53, y1: 68, wall: BLOCK.CONCRETE_LIGHT },
    { inset: 6, y0: 69, y1: 79, wall: BLOCK.LIMESTONE },
  ];

  for (const tier of tiers) {
    const tx0 = x0 + tier.inset;
    const tx1 = x1 - tier.inset;
    const tz0 = z0 + tier.inset;
    const tz1 = z1 - tier.inset;
    for (let y = tier.y0; y <= tier.y1; y++) {
      const isBand = y === tier.y0 || y === tier.y1;
      for (let z = tz0; z <= tz1; z++) {
        for (let x = tx0; x <= tx1; x++) {
          const onEdge = x === tx0 || x === tx1 || z === tz0 || z === tz1;
          if (!onEdge && y !== tier.y1) continue;
          if (y === tier.y1 && !onEdge) {
            safeSet(store, x, y, z, BLOCK.CONCRETE_DARK);
            continue;
          }
          const isCorner = (x === tx0 || x === tx1) && (z === tz0 || z === tz1);
          const coord = (x === tx0 || x === tx1) ? z : x;
          if (isCorner || isBand || coord % 2 === 0) {
            safeSet(store, x, y, z, tier.wall);
          } else {
            safeSet(store, x, y, z, rng() < 0.34 ? BLOCK.WINDOW_LIT_WARM : BLOCK.WINDOW_DARK);
          }
        }
      }
    }
  }

  // Iconic steep turquoise COPPER_PATINA pyramidal roof (y = 80..94)
  for (let i = 0; i <= 14; i++) {
    const y = 80 + i;
    const hw = Math.max(0.5, 5.8 - i * 0.40);
    const px0 = Math.round(cx - hw);
    const px1 = Math.round(cx + hw);
    const pz0 = Math.round(cz - hw);
    const pz1 = Math.round(cz + hw);
    for (let z = pz0; z <= pz1; z++) {
      for (let x = px0; x <= px1; x++) {
        const edge = x === px0 || x === px1 || z === pz0 || z === pz1;
        if (!edge && i < 13) continue;
        const corner = (x === px0 || x === px1) && (z === pz0 || z === pz1);
        if (corner && i % 2 === 0) {
          safeSet(store, x, y, z, BLOCK.GOLD_METAL);
        } else if ((i === 3 || i === 7) && (x === Math.round(cx) || z === Math.round(cz))) {
          safeSet(store, x, y, z, BLOCK.WINDOW_LIT_WARM);
        } else {
          safeSet(store, x, y, z, BLOCK.COPPER_PATINA);
        }
      }
    }
  }

  // Sleek needle pinnacle reaching y = 98
  const rcx = Math.round(cx), rcz = Math.round(cz);
  safeSet(store, rcx, 95, rcz, BLOCK.GOLD_METAL);
  safeSet(store, rcx, 96, rcz, BLOCK.STEEL_BRIGHT);
  safeSet(store, rcx, 97, rcz, BLOCK.STEEL_BRIGHT);
  safeSet(store, rcx, 98, rcz, BLOCK.NEON_GOLD);
  store.addLight({ x: rcx, y: 92, z: rcz, r: 0.45, g: 0.92, b: 0.78, intensity: 2.0, radius: 20, flicker: 0.0 });
}

function buildWoolworth(store, rng) {
  const x0 = 228, x1 = 252, z0 = 454, z1 = 478;
  fillLandSurface(store, 227, 453, 253, 479, BLOCK.SIDEWALK);

  // Ornate neo-Gothic U-base (y = 15..52) with clean vaulted passage arcade at z = 462..466, y = 14..19
  for (let y = 15; y <= 52; y++) {
    const isBand = y === 15 || y === 21 || y === 36 || y === 52;
    for (let z = z0; z <= z1; z++) {
      for (let x = x0; x <= x1; x++) {
        const edge = x === x0 || x === x1 || z === z0 || z === z1;
        if (!edge && y < 52) continue;
        // Vaulted arcade pass-through along Brooklyn Bridge approach street
        if (z >= 462 && z <= 466 && y <= 19) {
          if (y === 19 && (x === x0 || x === x1)) {
            safeSet(store, x, y, z, BLOCK.TERRACOTTA);
          } else {
            safeSet(store, x, y, z, BLOCK.AIR);
          }
          continue;
        }
        if (y === 52 && !edge) {
          safeSet(store, x, y, z, BLOCK.CONCRETE_LIGHT);
          continue;
        }
        const coord = (x === x0 || x === x1) ? z : x;
        const corner = (x === x0 || x === x1) && (z === z0 || z === z1);
        if (corner || isBand || coord % 2 === 0) {
          safeSet(store, x, y, z, (coord % 4 === 0 && !isBand) ? BLOCK.TERRACOTTA : BLOCK.LIMESTONE);
        } else {
          safeSet(store, x, y, z, rng() < 0.32 ? BLOCK.WINDOW_LIT_WARM : BLOCK.WINDOW_DARK);
        }
      }
    }
  }

  // Central gothic tower shaft (x = 234..246, z = 460..472, y = 53..86)
  const tx0 = 234, tx1 = 246, tz0 = 460, tz1 = 472;
  for (let y = 53; y <= 86; y++) {
    const isBand = y === 68 || y === 82 || y === 86;
    for (let z = tz0; z <= tz1; z++) {
      for (let x = tx0; x <= tx1; x++) {
        const edge = x === tx0 || x === tx1 || z === tz0 || z === tz1;
        if (!edge && y < 86) continue;
        if (y === 86 && !edge) {
          safeSet(store, x, y, z, BLOCK.TERRACOTTA);
          continue;
        }
        const coord = (x === tx0 || x === tx1) ? z : x;
        const corner = (x === tx0 || x === tx1) && (z === tz0 || z === tz1);
        if (corner || isBand || coord % 2 === 0) {
          safeSet(store, x, y, z, corner ? BLOCK.LIMESTONE : BLOCK.TERRACOTTA);
        } else {
          safeSet(store, x, y, z, rng() < 0.38 ? BLOCK.WINDOW_LIT_WARM : BLOCK.WINDOW_DARK);
        }
      }
    }
  }

  // Iconic 4 corner bartizan Gothic turrets
  const turretCorners = [
    [tx0, tz0], [tx1, tz0], [tx0, tz1], [tx1, tz1],
  ];
  for (const [cx, cz] of turretCorners) {
    safeFill(store, cx, 85, cz, cx, 90, cz, BLOCK.LIMESTONE);
    safeSet(store, cx, 91, cz, BLOCK.COPPER_PATINA);
    safeSet(store, cx, 92, cz, BLOCK.GOLD_METAL);
  }

  // Soaring Gothic terracotta + copper spire crown (y = 87..106)
  for (let i = 0; i <= 15; i++) {
    const y = 87 + i;
    const hw = Math.max(0.4, 5.2 - i * 0.33);
    const px0 = Math.round(240 - hw);
    const px1 = Math.round(240 + hw);
    const pz0 = Math.round(466 - hw);
    const pz1 = Math.round(466 + hw);
    for (let z = pz0; z <= pz1; z++) {
      for (let x = px0; x <= px1; x++) {
        const edge = x === px0 || x === px1 || z === pz0 || z === pz1;
        if (!edge && i < 14) continue;
        const block = i % 3 === 0 ? BLOCK.COPPER_PATINA : (i > 10 ? BLOCK.GOLD_METAL : BLOCK.TERRACOTTA);
        safeSet(store, x, y, z, block);
      }
    }
  }

  // Finial beacon reaching y = 106
  safeFill(store, 240, 103, 466, 240, 105, 466, BLOCK.GOLD_METAL);
  safeSet(store, 240, 106, 466, BLOCK.NEON_GOLD);
  store.addLight({ x: 240, y: 100, z: 466, r: 1.0, g: 0.85, b: 0.50, intensity: 2.3, radius: 22, flicker: 0.0 });
}

function buildTrinityChurch(store, rng) {
  const x0 = 166, x1 = 186, z0 = 518, z1 = 536;

  // Historic churchyard lawn with wrought-iron border
  for (let z = z0; z <= z1; z++) {
    for (let x = x0; x <= x1; x++) {
      if (!isOnLand(store, x, z)) continue;
      const border = x === x0 || x === x1 || z === z0 || z === z1;
      safeSet(store, x, GROUND_Y, z, border ? BLOCK.GRANITE : BLOCK.GRASS);
      if (border && !((x === 176 || x === 177) && z === z1)) {
        safeSet(store, x, GROUND_Y + 1, z, (x + z) % 3 === 0 ? BLOCK.GRANITE : BLOCK.STEEL_DARK);
      }
    }
  }

  // Churchyard path & historic oak trees + gravestones
  safeFill(store, 175, GROUND_Y, 533, 178, GROUND_Y, 536, BLOCK.COBBLESTONE);
  plantTree(store, 169, 522, GROUND_Y, 'oak', rng);
  plantTree(store, 183, 522, GROUND_Y, 'oak', rng);
  plantTree(store, 169, 532, GROUND_Y, 'gold', rng);
  safeSet(store, 170, 15, 526, BLOCK.CONCRETE_LIGHT);
  safeSet(store, 183, 15, 528, BLOCK.CONCRETE_LIGHT);
  safeSet(store, 182, 15, 532, BLOCK.CONCRETE_LIGHT);

  // Dark brownstone Gothic Revival nave (x=172..181, z=519..532, y=15..25)
  store.fillHollowBox(172, 15, 519, 181, 25, 532, BLOCK.BROWNSTONE, BLOCK.GRANITE, BLOCK.CONCRETE_DARK);
  // Buttresses & pointed lancet stained-glass windows along sides
  for (let z = 521; z <= 530; z += 3) {
    safeFill(store, 171, 15, z, 171, 24, z, BLOCK.BROWNSTONE);
    safeFill(store, 182, 15, z, 182, 24, z, BLOCK.BROWNSTONE);
    if (z + 1 <= 530) {
      safeFill(store, 172, 17, z + 1, 172, 22, z + 1, BLOCK.GLASS_GOLD);
      safeFill(store, 181, 17, z + 1, 181, 22, z + 1, BLOCK.GLASS_GOLD);
      safeSet(store, 172, 19, z + 1, BLOCK.WINDOW_LIT_WARM);
      safeSet(store, 181, 19, z + 1, BLOCK.WINDOW_LIT_WARM);
    }
  }
  // North chancel glowing rose/lancet window
  safeFill(store, 175, 18, 519, 178, 23, 519, BLOCK.GLASS_SKY);
  safeFill(store, 176, 19, 519, 177, 22, 519, BLOCK.WINDOW_LIT_WARM);

  // Pitched dark slate gable roof
  for (let i = 0; i <= 4; i++) {
    safeFill(store, 172 + i, 26 + i, 519, 181 - i, 26 + i, 532, i === 4 ? BLOCK.CONCRETE_DARK : BLOCK.BROWNSTONE);
    if (i < 4) {
      safeFill(store, 172 + i, 26 + i, 520, 172 + i, 26 + i, 531, BLOCK.CONCRETE_DARK);
      safeFill(store, 181 - i, 26 + i, 520, 181 - i, 26 + i, 531, BLOCK.CONCRETE_DARK);
    }
  }

  // Slender soaring Gothic bell tower & spire (x=174..179, z=529..534, y=15..64)
  store.fillHollowBox(174, 15, 529, 179, 39, 534, BLOCK.BROWNSTONE, BLOCK.GRANITE, BLOCK.BROWNSTONE);
  // Pointed front portal facing South
  safeFill(store, 176, 15, 534, 177, 19, 534, BLOCK.AIR);
  safeFill(store, 176, 15, 533, 177, 19, 533, BLOCK.WINDOW_LIT_WARM);
  // Belfry lancet openings
  for (let y = 31; y <= 36; y++) {
    safeFill(store, 176, y, 529, 177, y, 529, BLOCK.AIR);
    safeFill(store, 176, y, 534, 177, y, 534, BLOCK.AIR);
    safeFill(store, 174, y, 531, 174, y, 532, BLOCK.AIR);
    safeFill(store, 179, y, 531, 179, y, 532, BLOCK.AIR);
  }
  // 4 Gothic corner pinnacles
  for (const [px, pz] of [[174, 529], [179, 529], [174, 534], [179, 534]]) {
    safeFill(store, px, 40, pz, px, 44, pz, BLOCK.BROWNSTONE);
    safeSet(store, px, 45, pz, BLOCK.CONCRETE_DARK);
  }
  // Tapered Gothic needle spire (y = 40..61)
  for (let y = 40; y <= 61; y++) {
    const t = (y - 40) / 21;
    const hw = Math.max(0.2, 2.5 * (1 - t));
    const px0 = Math.round(176.5 - hw);
    const px1 = Math.round(176.5 + hw);
    const pz0 = Math.round(531.5 - hw);
    const pz1 = Math.round(531.5 + hw);
    safeFill(store, px0, y, pz0, px1, y, pz1, y % 4 === 0 ? BLOCK.CONCRETE_DARK : BLOCK.BROWNSTONE);
  }
  // Golden cross finial
  safeFill(store, 176, 61, 531, 176, 64, 531, BLOCK.GOLD_METAL);
  safeFill(store, 175, 63, 531, 177, 63, 531, BLOCK.GOLD_METAL);
}

function buildChargingBull(store) {
  // Bowling Green manicured granite plaza right alongside Broadway (clear of road 190..195!)
  const px0 = 196, pz0 = 522, px1 = 205, pz1 = 532;
  fillLandSurface(store, px0, pz0, px1, pz1, BLOCK.GRANITE);
  // Subtle rounded cobblestone center ring
  safeFill(store, 197, GROUND_Y, 524, 203, GROUND_Y, 530, BLOCK.COBBLESTONE);
  // Stone pedestal low curb
  safeFill(store, 197, 15, 525, 202, 15, 529, BLOCK.GRANITE);

  // Iconic chunky golden-bronze Charging Bull facing West toward Broadway (-X)!
  // Hindquarters & back legs (x = 201..202)
  safeSet(store, 202, 16, 526, BLOCK.GOLD_METAL);
  safeSet(store, 202, 16, 528, BLOCK.GOLD_METAL);
  safeFill(store, 201, 17, 526, 202, 18, 528, BLOCK.GOLD_METAL);
  // Whipping tail
  safeSet(store, 203, 18, 527, BLOCK.GOLD_METAL);
  safeSet(store, 203, 19, 526, BLOCK.GOLD_METAL);

  // Broad charging barrel torso (x = 199..201)
  safeFill(store, 199, 17, 526, 201, 19, 528, BLOCK.GOLD_METAL);
  // Muscular arched shoulders & hump
  safeFill(store, 198, 17, 526, 199, 20, 528, BLOCK.GOLD_METAL);
  // Front planted hooves
  safeSet(store, 198, 16, 526, BLOCK.GOLD_METAL);
  safeSet(store, 198, 16, 528, BLOCK.GOLD_METAL);

  // Lowered charging head & bright curved horns!
  safeFill(store, 197, 17, 526, 197, 19, 528, BLOCK.GOLD_METAL);
  safeSet(store, 196, 17, 527, BLOCK.GOLD_METAL); // snout
  safeSet(store, 197, 19, 525, BLOCK.STEEL_BRIGHT); // left horn
  safeSet(store, 196, 20, 525, BLOCK.GOLD_METAL);
  safeSet(store, 197, 19, 529, BLOCK.STEEL_BRIGHT); // right horn
  safeSet(store, 196, 20, 529, BLOCK.GOLD_METAL);

  // Warm plaza spotlight accenting the bronze bull
  placeLampPost(store, 204, 523, GROUND_Y, 3);
  store.addLight({ x: 199, y: 19, z: 527, r: 1.0, g: 0.86, b: 0.48, intensity: 1.8, radius: 14, flicker: 0.0 });
}

// ─────────────────────────────────────────────────────────────────────────────
// LANDMARK 5: WASHINGTON SQUARE PARK, SOHO CAST-IRON & CHINATOWN
// ─────────────────────────────────────────────────────────────────────────────

function buildWashingtonSquarePark(store, rng) {
  const x0 = 166, x1 = 188, z0 = 392, z1 = 414;
  const cx = 177, cz = 407;

  // Lush park base
  for (let z = z0; z <= z1; z++) {
    for (let x = x0; x <= x1; x++) {
      const onCross = Math.abs(x - cx) <= 2 || Math.abs(z - cz) <= 2;
      const border = x === x0 || x === x1 || z === z0 || z === z1;
      if (onCross || border) {
        safeSet(store, x, GROUND_Y, z, BLOCK.SIDEWALK);
      } else {
        safeSet(store, x, GROUND_Y, z, rng() < 0.14 ? BLOCK.GRASS_FLOWER : BLOCK.GRASS);
      }
    }
  }

  // Iconic Washington Square Marble Arch (straddling north entrance x=172..182, z=394..398)
  for (let z = 394; z <= 398; z++) {
    for (let x = 172; x <= 182; x++) {
      const isLeftPier = x <= 174;
      const isRightPier = x >= 180;
      const isOpening = x >= 175 && x <= 179;

      // Ground to arch spring (y = 15..23)
      for (let y = 15; y <= 23; y++) {
        if (isLeftPier || isRightPier) {
          safeSet(store, x, y, z, (y === 15 || y === 23) ? BLOCK.LIMESTONE : BLOCK.MARBLE);
        } else if (isOpening) {
          safeSet(store, x, y, z, BLOCK.AIR);
        }
      }
      // Vaulted semicircular arch (y = 24..27)
      for (let y = 24; y <= 27; y++) {
        const dx = x - 177;
        const dy = y - 23;
        const r = Math.hypot(dx, dy);
        if (r >= 2.75) {
          safeSet(store, x, y, z, BLOCK.MARBLE);
        } else {
          safeSet(store, x, y, z, BLOCK.AIR);
        }
      }
      // Classical entablature & attic cornice (y = 28..32)
      safeSet(store, x, 28, z, BLOCK.LIMESTONE);
      safeSet(store, x, 29, z, BLOCK.MARBLE);
      safeSet(store, x, 30, z, z === 394 || z === 398 ? BLOCK.LIMESTONE : BLOCK.MARBLE);
      safeSet(store, x, 31, z, BLOCK.MARBLE);
      if (z === 395 || z === 397 || (x === 173 || x === 181)) {
        safeSet(store, x, 32, z, BLOCK.MARBLE);
      }
    }
  }
  // Sculpted pilaster relief on north/south arch faces
  for (const px of [173, 181]) {
    safeFill(store, px, 16, 394, px, 22, 394, BLOCK.LIMESTONE);
    safeFill(store, px, 16, 398, px, 22, 398, BLOCK.LIMESTONE);
  }
  // Arch glow lamps
  safeSet(store, 174, 17, 399, BLOCK.LAMP_GLOW);
  safeSet(store, 180, 17, 399, BLOCK.LAMP_GLOW);
  store.addLight({ x: 177, y: 24, z: 396, r: 1.0, g: 0.88, b: 0.64, intensity: 1.8, radius: 18, flicker: 0.0 });

  // Circular fountain centered at (177, 407)
  for (let dz = -4; dz <= 4; dz++) {
    for (let dx = -4; dx <= 4; dx++) {
      const d = Math.hypot(dx, dz);
      const fx = cx + dx;
      const fz = cz + dz;
      if (d <= 4.3 && d >= 3.2) {
        safeSet(store, fx, 14, fz, BLOCK.GRANITE);
        safeSet(store, fx, 15, fz, BLOCK.MARBLE);
      } else if (d < 3.2) {
        safeSet(store, fx, 13, fz, BLOCK.COBBLESTONE);
        safeSet(store, fx, 14, fz, BLOCK.WATER);
        safeSet(store, fx, 15, fz, BLOCK.AIR);
      }
    }
  }
  // Central fountain jet spout
  safeSet(store, cx, 14, cz, BLOCK.GRANITE);
  safeSet(store, cx, 15, cz, BLOCK.GRANITE);
  safeSet(store, cx, 16, cz, BLOCK.WATER);
  safeSet(store, cx, 17, cz, BLOCK.WATER);

  // Lush park trees framing the four quadrants
  plantTree(store, 169, 401, GROUND_Y, 'oak', rng);
  plantTree(store, 185, 401, GROUND_Y, 'gold', rng);
  plantTree(store, 169, 411, GROUND_Y, 'cherry', rng);
  plantTree(store, 185, 411, GROUND_Y, 'oak', rng);
  plantTree(store, 169, 395, GROUND_Y, 'birch', rng);
  plantTree(store, 185, 395, GROUND_Y, 'cherry', rng);

  // Park benches & warm plaza lamps
  placeLampPost(store, 172, 404, GROUND_Y, 3);
  placeLampPost(store, 182, 404, GROUND_Y, 3);
  placeLampPost(store, 172, 411, GROUND_Y, 3);
  placeLampPost(store, 182, 411, GROUND_Y, 3);
  safeFill(store, 173, 15, 402, 175, 15, 402, BLOCK.WOOD_PLANKS);
  safeFill(store, 179, 15, 402, 181, 15, 402, BLOCK.WOOD_PLANKS);
}

function buildSohoLoft(store, x0, z0, x1, z1, height, wallId, rng) {
  if (!allOnLand(store, x0, z0, x1, z1)) return;
  const topY = Math.min(MAX_Y - 8, GROUND_Y + height);
  const awningId = rng() < 0.5 ? BLOCK.AWNING_RED : BLOCK.AWNING_GREEN;
  const corniceId = wallId === BLOCK.RED_BRICK ? BLOCK.LIMESTONE : BLOCK.GRANITE;

  for (let y = 15; y <= topY; y++) {
    const isGround = y <= 18;
    const isCornice = y === topY || (y % 4 === 0 && y > 18);
    for (let z = z0; z <= z1; z++) {
      for (let x = x0; x <= x1; x++) {
        const edgeX = x === x0 || x === x1;
        const edgeZ = z === z0 || z === z1;
        const edge = edgeX || edgeZ;
        if (!edge && y < topY) continue;
        if (y === topY && !edge) {
          safeSet(store, x, y, z, BLOCK.CONCRETE_DARK);
          continue;
        }
        const corner = edgeX && edgeZ;
        const coord = edgeX ? z : x;
        if (isGround) {
          if (y === 18) {
            safeSet(store, x, y, z, corniceId);
          } else if (corner || coord % 3 === 0) {
            safeSet(store, x, y, z, BLOCK.STEEL_DARK);
          } else {
            safeSet(store, x, y, z, y === 17 ? BLOCK.GLASS_CLEAR : BLOCK.WINDOW_LIT_WARM);
          }
        } else if (corner || isCornice || coord % 2 === 0) {
          safeSet(store, x, y, z, y === topY ? corniceId : wallId);
        } else {
          safeSet(store, x, y, z, rng() < 0.34 ? BLOCK.WINDOW_LIT_WARM : BLOCK.WINDOW_DARK);
        }
      }
    }
  }

  // Boutique striped awning on South & North storefront edges
  if (x1 - x0 >= 4) {
    for (let x = x0 + 1; x <= x1 - 1; x++) {
      if (store.inBounds(x, 18, z1 + 1) && store.get(x, 18, z1 + 1) === BLOCK.AIR) {
        safeSet(store, x, 18, z1 + 1, x % 2 === 0 ? awningId : BLOCK.MARBLE);
      }
    }
  }

  // Iconic external dark-iron fire escape
  const midX = Math.floor((x0 + x1) * 0.5);
  if (topY >= 26 && x1 - x0 >= 5) {
    addFireEscape(store, midX, z1, 0, 1, 19, topY - 3);
  }

  // Occasional rooftop cedar water tower
  if (x1 - x0 >= 6 && z1 - z0 >= 6 && rng() < 0.45) {
    placeWaterTower(store, x0 + 3, topY + 1, z0 + 3);
  }
}

function buildSohoDistrict(store, rng) {
  const palette = [BLOCK.CONCRETE_LIGHT, BLOCK.LIMESTONE, BLOCK.TERRACOTTA, BLOCK.RED_BRICK];
  // Block B_X1 (102..121) and B_X2 (128..157) across z=389..415 and z=421..447
  // plus B_X3 (164..189) at z=421..447
  const zones = [
    { x0: 102, z0: 389, x1: 121, z1: 415 },
    { x0: 102, z0: 421, x1: 121, z1: 447 },
    { x0: 128, z0: 389, x1: 157, z1: 415 },
    { x0: 128, z0: 421, x1: 157, z1: 447 },
    { x0: 164, z0: 421, x1: 189, z1: 447 },
  ];

  for (const zn of zones) {
    // Subdivide smoothly into boutique cast-iron lots (9..11 wide)
    let x = zn.x0;
    while (x <= zn.x1 - 5) {
      const w = Math.min(zn.x1 - x + 1, 8 + Math.floor(rng() * 4));
      const bx1 = x + w - 1;
      // Two deep rows leaving narrow atmospheric rear courtyard
      const midZ = Math.floor((zn.z0 + zn.z1) * 0.5);
      const h1 = 18 + Math.floor(rng() * 14);
      const h2 = 20 + Math.floor(rng() * 14);
      buildSohoLoft(store, x, zn.z0, bx1, midZ - 1, h1, palette[Math.floor(rng() * palette.length)], rng);
      buildSohoLoft(store, x, midZ + 1, bx1, zn.z1, h2, palette[Math.floor(rng() * palette.length)], rng);
      x += w + 1;
    }
  }
}

function buildChinatown(store, rng) {
  const palette = [BLOCK.RED_BRICK, BLOCK.TERRACOTTA, BLOCK.SANDSTONE];

  // Chinatown main blocks: x=196..255 and x=262..285, z=421..447
  // Leave a vibrant pedestrian lantern lane at x=225..229 straight through!
  const zones = [
    { x0: 196, z0: 421, x1: 224, z1: 447 },
    { x0: 230, z0: 421, x1: 255, z1: 447 },
    { x0: 262, z0: 421, x1: 285, z1: 447 },
  ];

  for (const zn of zones) {
    let x = zn.x0;
    while (x <= zn.x1 - 5) {
      const w = Math.min(zn.x1 - x + 1, 7 + Math.floor(rng() * 3));
      const bx1 = x + w - 1;
      const midZ = Math.floor((zn.z0 + zn.z1) * 0.5);

      for (const [z0, z1] of [[zn.z0, midZ - 1], [midZ + 1, zn.z1]]) {
        const topY = GROUND_Y + 13 + Math.floor(rng() * 11);
        const wallId = palette[Math.floor(rng() * palette.length)];
        for (let y = 15; y <= topY; y++) {
          for (let z = z0; z <= z1; z++) {
            for (let xx = x; xx <= bx1; xx++) {
              const edge = xx === x || xx === bx1 || z === z0 || z === z1;
              if (!edge && y < topY) continue;
              if (y === topY && !edge) {
                safeSet(store, xx, y, z, BLOCK.CONCRETE_DARK);
                continue;
              }
              const coord = (xx === x || xx === bx1) ? z : xx;
              if (y <= 18) {
                if (y === 18) {
                  safeSet(store, xx, y, z, rng() < 0.5 ? BLOCK.NEON_RED : BLOCK.NEON_GOLD);
                } else {
                  safeSet(store, xx, y, z, coord % 3 === 0 ? BLOCK.STEEL_DARK : BLOCK.WINDOW_LIT_WARM);
                }
              } else if (y === topY) {
                safeSet(store, xx, y, z, BLOCK.COPPER_PATINA);
              } else if (coord % 2 === 0 || y % 3 === 0) {
                safeSet(store, xx, y, z, wallId);
              } else {
                safeSet(store, xx, y, z, rng() < 0.44 ? BLOCK.WINDOW_LIT_WARM : BLOCK.WINDOW_DARK);
              }
            }
          }
        }
        // Bright red/gold Chinatown awnings along street facades
        for (let xx = x + 1; xx <= bx1 - 1; xx++) {
          if (store.get(xx, 18, z1 + 1) === BLOCK.AIR && z1 === zn.z1) {
            safeSet(store, xx, 18, z1 + 1, BLOCK.AWNING_RED);
          }
          if (store.get(xx, 18, z0 - 1) === BLOCK.AIR && z0 === zn.z0) {
            safeSet(store, xx, 18, z0 - 1, BLOCK.AWNING_RED);
          }
        }
        // Glowing vertical neon sign blade sticking out into the street!
        const signX = x + 1;
        const signZ = z1 === zn.z1 ? z1 + 1 : z0 - 1;
        const signCol = rng() < 0.5 ? BLOCK.NEON_RED : BLOCK.NEON_GOLD;
        for (let sy = 20; sy <= Math.min(topY - 2, 26); sy++) {
          safeSet(store, signX, sy, signZ, sy % 3 === 0 ? BLOCK.NEON_GOLD : signCol);
        }
      }
      x += w + 1;
    }
  }

  // Cobblestone pedestrian lantern alley (x = 225..229, z = 421..447)
  fillLandSurface(store, 225, 421, 229, 447, BLOCK.COBBLESTONE);

  // Ornate Chinatown Paifang Gate at z = 422
  safeFill(store, 225, 15, 422, 225, 22, 422, BLOCK.NEON_RED);
  safeFill(store, 229, 15, 422, 229, 22, 422, BLOCK.NEON_RED);
  safeFill(store, 224, 21, 422, 230, 22, 422, BLOCK.GOLD_METAL);
  safeFill(store, 223, 23, 422, 231, 23, 422, BLOCK.COPPER_PATINA);
  safeSet(store, 223, 24, 422, BLOCK.COPPER_PATINA);
  safeSet(store, 231, 24, 422, BLOCK.COPPER_PATINA);
  safeFill(store, 226, 24, 422, 228, 24, 422, BLOCK.GOLD_METAL);

  // Glowing red paper lanterns strung across pedestrian lane (y = 22)
  for (let lz = 425; lz <= 445; lz += 4) {
    safeFill(store, 224, 23, lz, 230, 23, lz, BLOCK.STEEL_DARK);
    safeSet(store, 226, 22, lz, BLOCK.NEON_RED);
    safeSet(store, 227, 22, lz, BLOCK.NEON_GOLD);
    safeSet(store, 228, 22, lz, BLOCK.NEON_RED);
  }

  // Lantern strings spanning across the cross streets z = 416..420 & z = 448..452!
  const crossLanternXs = [204, 216, 228, 240, 252, 268, 280];
  for (const lx of crossLanternXs) {
    for (let z = 416; z <= 420; z++) {
      safeSet(store, lx, 23, z, BLOCK.STEEL_DARK);
    }
    safeSet(store, lx, 22, 417, BLOCK.NEON_RED);
    safeSet(store, lx, 22, 418, BLOCK.NEON_GOLD);
    safeSet(store, lx, 22, 419, BLOCK.NEON_RED);

    if (lx <= 252) {
      for (let z = 448; z <= 452; z++) {
        safeSet(store, lx, 23, z, BLOCK.STEEL_DARK);
      }
      safeSet(store, lx, 22, 449, BLOCK.NEON_RED);
      safeSet(store, lx, 22, 450, BLOCK.NEON_GOLD);
      safeSet(store, lx, 22, 451, BLOCK.NEON_RED);
    }
  }

  // Warm crimson-amber lantern dynamic lights
  store.addLight({ x: 227, y: 22, z: 428, r: 1.0, g: 0.36, b: 0.20, intensity: 2.4, radius: 18, flicker: 0.16 });
  store.addLight({ x: 227, y: 22, z: 440, r: 1.0, g: 0.36, b: 0.20, intensity: 2.4, radius: 18, flicker: 0.16 });
  store.addLight({ x: 216, y: 22, z: 418, r: 1.0, g: 0.42, b: 0.22, intensity: 2.2, radius: 18, flicker: 0.16 });
  store.addLight({ x: 240, y: 22, z: 450, r: 1.0, g: 0.42, b: 0.22, intensity: 2.2, radius: 18, flicker: 0.16 });
  store.addLight({ x: 274, y: 22, z: 418, r: 1.0, g: 0.40, b: 0.22, intensity: 2.0, radius: 18, flicker: 0.16 });
}

// ─────────────────────────────────────────────────────────────────────────────
// LANDMARK 6: BATTERY PARK & STATEN ISLAND FERRY TERMINAL
// ─────────────────────────────────────────────────────────────────────────────

function buildBatteryParkAndFerry(store, rng) {
  // Staten Island Ferry Terminal (x = 216..248, z = 534..548)
  const fx0 = 216, fx1 = 248, fz0 = 534, fz1 = 548;
  // Ensure rock-solid foundation pilings along waterfront so nothing floats in harbor
  addFoundationDownToBed(store, fx0, fz0, fx1, fz1, BLOCK.GRANITE);

  for (let y = 15; y <= 26; y++) {
    for (let z = fz0; z <= fz1; z++) {
      for (let x = fx0; x <= fx1; x++) {
        const edge = x === fx0 || x === fx1 || z === fz0 || z === fz1;
        if (!edge && y < 25) continue;
        // Clear street arcade at z = 540..544 on lower floor
        if (z >= 540 && z <= 544 && y <= 18) {
          if (y === 18 && (x === fx0 || x === fx1)) {
            safeSet(store, x, y, z, BLOCK.STEEL_BRIGHT);
          } else {
            safeSet(store, x, y, z, BLOCK.AIR);
          }
          continue;
        }
        if (y === 25) {
          safeSet(store, x, y, z, BLOCK.STEEL_BRIGHT);
        } else if (y === 26) {
          // Curved soaring green-patina & silver roof wings
          const wing = Math.abs(x - 232) > 9;
          safeSet(store, x, y, z, wing ? BLOCK.COPPER_PATINA : BLOCK.STEEL_BRIGHT);
        } else if (y === 23) {
          safeSet(store, x, y, z, z === fz1 ? BLOCK.NEON_GOLD : BLOCK.STEEL_BRIGHT);
        } else if (y === 15) {
          safeSet(store, x, y, z, BLOCK.GRANITE);
        } else {
          const mullion = (x - fx0) % 3 === 0 || (z - fz0) % 3 === 0;
          safeSet(store, x, y, z, mullion ? BLOCK.STEEL_DARK : (rng() < 0.4 ? BLOCK.WINDOW_LIT_WARM : BLOCK.GLASS_SKY));
        }
      }
    }
  }
  // Harborfront ferry observation overhang canopy facing Liberty!
  safeFill(store, 218, 22, 549, 246, 22, 550, BLOCK.STEEL_BRIGHT);
  safeFill(store, 220, 14, 549, 244, 14, 550, BLOCK.WOOD_PLANKS);
  store.addLight({ x: 232, y: 21, z: 549, r: 1.0, g: 0.88, b: 0.52, intensity: 2.3, radius: 24, flicker: 0.0 });

  // Battery Park lush landscaped lawns & curved harbor promenade
  for (let z = 528; z <= 556; z++) {
    for (let x = 84; x <= 290; x++) {
      // Skip roads, Trinity churchyard, Charging Bull plaza, Ferry Terminal
      if (isRoadXZ(x, z)) continue;
      if (x >= 166 && x <= 186 && z >= 518 && z <= 536) continue;
      if (x >= 196 && x <= 205 && z >= 522 && z <= 532) continue;
      if (x >= 216 && x <= 248 && z >= 534 && z <= 548) continue;
      if (!isOnLand(store, x, z)) continue;
      // Avoid overwriting buildings placed north of z = 532
      if (z <= 532 && store.get(x, 15, z) !== BLOCK.AIR) continue;

      // Waterfront cobblestone promenade within 3 blocks of water
      const nearWater =
        !isOnLand(store, x, z + 3) ||
        !isOnLand(store, x - 3, z) ||
        !isOnLand(store, x + 3, z);

      if (nearWater) {
        safeSet(store, x, GROUND_Y, z, BLOCK.COBBLESTONE);
      } else {
        const isPath = (x % 18 === 0 || z === 538 || z === 548);
        safeSet(store, x, GROUND_Y, z, isPath ? BLOCK.SIDEWALK : (rng() < 0.14 ? BLOCK.GRASS_FLOWER : BLOCK.GRASS));
      }
    }
  }

  // Park groves & harbor lamps — keeping wide unobstructed sightlines toward Lady Liberty (x=32, z=532)!
  for (let z = 533; z <= 552; z += 7) {
    for (let x = 118; x <= 268; x += 9) {
      if (x >= 214 && x <= 250 && z >= 533 && z <= 550) continue;
      if (isRoadXZ(x, z)) continue;
      if (!isDrySupport(store, x, z)) continue;
      if (store.get(x, GROUND_Y, z) !== BLOCK.GRASS && store.get(x, GROUND_Y, z) !== BLOCK.GRASS_FLOWER) continue;
      if (rng() < 0.62) {
        const styles = ['oak', 'oak', 'cherry', 'gold', 'willow'];
        plantTree(store, x, z, GROUND_Y, styles[Math.floor(rng() * styles.length)], rng);
      } else if (rng() < 0.45) {
        placeLampPost(store, x, z, GROUND_Y, 3);
      }
    }
  }

  // Harborfront benches looking out at Statue of Liberty
  for (let x = 148; x <= 206; x += 12) {
    if (isDrySupport(store, x, 549) && !isRoadXZ(x, 549) && store.get(x, 15, 549) === BLOCK.AIR) {
      safeFill(store, x, 15, 549, x + 2, 15, 549, BLOCK.WOOD_PLANKS);
      placeLampPost(store, x + 4, 549, GROUND_Y, 3);
    }
  }
}

// ─────────────────────────────────────────────────────────────────────────────
// LANDMARK 7: THE STATUE OF LIBERTY (cx=32, cz=532, Liberty Island!)
// ─────────────────────────────────────────────────────────────────────────────

function buildStatueOfLiberty(store) {
  const cx = 32;
  const cz = 532;

  // Ensure solid island seabed bedrock under entire Fort Wood star footprint
  for (let dz = -15; dz <= 15; dz++) {
    for (let dx = -15; dx <= 15; dx++) {
      const x = cx + dx;
      const z = cz + dz;
      const theta = Math.atan2(dz, dx);
      const sector = ((theta * 11) / (Math.PI * 2) + 11) % 1;
      const spike = 1 - Math.abs(sector * 2 - 1);
      const starR = 9.8 + 4.2 * spike;
      const d = Math.hypot(dx, dz);

      if (d <= starR + 0.5) {
        // Solid stone foundation reaching down into the harbor bed so zero tips float
        for (let y = 10; y <= 14; y++) {
          const cur = store.get(x, y, z);
          if (cur === BLOCK.AIR || cur === BLOCK.WATER) {
            safeSet(store, x, y, z, y >= 13 ? BLOCK.GRANITE : BLOCK.BEDROCK_STONE);
          }
        }
      }
    }
  }

  // 11-point Star-Shaped Fort Wood Fortress (y = 15..22)
  for (let dz = -15; dz <= 15; dz++) {
    for (let dx = -15; dx <= 15; dx++) {
      const x = cx + dx;
      const z = cz + dz;
      const theta = Math.atan2(dz, dx);
      const sector = ((theta * 11) / (Math.PI * 2) + 11) % 1;
      const spike = 1 - Math.abs(sector * 2 - 1);
      const starR = 9.6 + 4.0 * spike;
      const d = Math.hypot(dx, dz);

      if (d <= starR) {
        const isWall = d >= starR - 1.7;
        for (let y = 15; y <= 22; y++) {
          if (y === 22) {
            safeSet(store, x, y, z, isWall ? BLOCK.GRANITE : BLOCK.GRASS);
          } else if (isWall) {
            const embrasure = y === 19 && (dx + dz) % 4 === 0 && d > starR - 0.8;
            safeSet(store, x, y, z, embrasure ? BLOCK.CONCRETE_DARK : BLOCK.GRANITE);
          } else {
            safeSet(store, x, y, z, BLOCK.GRANITE);
          }
        }
        // Subtle parapet crenellation rim
        if (d >= starR - 0.95 && (Math.floor(theta * 11) % 2 === 0 || spike > 0.72)) {
          safeSet(store, x, 23, z, BLOCK.GRANITE);
        }
      }
    }
  }

  // East ferry approach walkway meeting wooden ferry dock (x=44..52, y=13) cleanly
  safeFill(store, cx + 10, 14, cz - 1, cx + 11, 14, cz + 1, BLOCK.GRANITE);
  safeFill(store, cx + 11, 15, cz - 1, cx + 11, 17, cz + 1, BLOCK.AIR);

  // Tiered Classical Limestone/Granite Pedestal (y = 22..38)
  // Plinth base (y = 22..25)
  safeFill(store, cx - 6, 22, cz - 6, cx + 6, 23, cz + 6, BLOCK.GRANITE);
  safeFill(store, cx - 5, 24, cz - 5, cx + 5, 25, cz + 5, BLOCK.LIMESTONE);
  // Warm bronze entrance doorway facing East (+X)
  safeFill(store, cx + 5, 23, cz - 1, cx + 6, 25, cz + 1, BLOCK.CONCRETE_DARK);
  safeSet(store, cx + 5, 24, cz, BLOCK.GOLD_METAL);

  // Main pedestal shaft (y = 26..34)
  for (let y = 26; y <= 34; y++) {
    const hw = 4;
    for (let dz = -hw; dz <= hw; dz++) {
      for (let dx = -hw; dx <= hw; dx++) {
        const edgeX = Math.abs(dx) === hw;
        const edgeZ = Math.abs(dz) === hw;
        const corner = edgeX && edgeZ;
        if (y === 30) {
          safeSet(store, cx + dx, y, cz + dz, BLOCK.GRANITE);
        } else if (y >= 32 && y <= 33 && !corner && (edgeX || edgeZ)) {
          // Recessed classical observation colonnade niches
          const niche = edgeX ? (Math.abs(dz) % 2 === 1) : (Math.abs(dx) % 2 === 1);
          safeSet(store, cx + dx, y, cz + dz, niche ? BLOCK.CONCRETE_DARK : BLOCK.MARBLE);
        } else {
          safeSet(store, cx + dx, y, cz + dz, corner ? BLOCK.MARBLE : BLOCK.LIMESTONE);
        }
      }
    }
  }

  // Bold projecting classical observation balcony & parapet (y = 35..37)
  safeFill(store, cx - 5, 35, cz - 5, cx + 5, 35, cz + 5, BLOCK.MARBLE);
  safeFill(store, cx - 5, 36, cz - 5, cx + 5, 36, cz + 5, BLOCK.LIMESTONE);
  for (let dz = -5; dz <= 5; dz++) {
    for (let dx = -5; dx <= 5; dx++) {
      if (Math.abs(dx) === 5 || Math.abs(dz) === 5) {
        safeSet(store, cx + dx, 37, cz + dz, BLOCK.MARBLE);
      }
    }
  }
  // Verdigris statue plinth block (y = 37..38)
  safeFill(store, cx - 3, 37, cz - 3, cx + 3, 38, cz + 3, BLOCK.GRANITE);
  // Broken shackle chain hint around base of feet
  safeSet(store, cx + 3, 39, cz + 2, BLOCK.STEEL_DARK);
  safeSet(store, cx + 3, 39, cz - 2, BLOCK.STEEL_DARK);

  // ── 32-BLOCK-TALL VERDIGRIS COPPER_PATINA LADY LIBERTY (y = 38..70) ────────
  // Facing East (+X) toward New York Harbor & Manhattan:
  //   Forward  = +X
  //   Right    = +Z (raised soaring TORCH arm!)
  //   Left     = -Z (cradled Independence TABLET!)
  const patina = BLOCK.COPPER_PATINA;

  // Flowing classical draped robe skirt (y = 39..51)
  for (let y = 39; y <= 51; y++) {
    const t = (y - 39) / 12;
    const rx = lerp(3.4, 2.3, t);
    const rz = lerp(4.1, 2.8, t);
    const strideX = y <= 46 ? (1 - t) * 0.6 : 0; // slight forward heroic step!

    for (let dz = -5; dz <= 5; dz++) {
      for (let dx = -4; dx <= 4; dx++) {
        const nx = (dx - strideX) / rx;
        const nz = dz / rz;
        let dist = nx * nx + nz * nz;
        // Sculpt real vertical robe drapery folds around perimeter!
        const angle = Math.atan2(dz, dx);
        const fold = Math.sin(angle * 7 + y * 0.14) * 0.10;
        if (dist <= 1.0 + fold) {
          safeSet(store, cx + dx, y, cz + dz, patina);
        }
      }
    }
  }

  // Draped torso, waist belt & broad classical shoulders (y = 52..58)
  for (let y = 52; y <= 58; y++) {
    const t = (y - 52) / 6;
    const rx = lerp(2.1, 2.4, t);
    const rz = lerp(2.6, 3.5, Math.sin(t * Math.PI * 0.65));
    for (let dz = -4; dz <= 4; dz++) {
      for (let dx = -3; dx <= 3; dx++) {
        const nx = dx / rx;
        const nz = dz / rz;
        if (nx * nx + nz * nz <= 1.05) {
          safeSet(store, cx + dx, y, cz + dz, patina);
        }
      }
    }
  }
  // Diagonal toga sash fold draped across chest (+X side)
  for (let i = 0; i <= 4; i++) {
    safeSet(store, cx + 2, 53 + i, cz - 2 + i, patina);
  }

  // Left arm cradling the iconic Tabula Ansata (Declaration tablet, z = -4..-2)
  store.drawLine3D(cx, 57, cz - 3, cx + 2, 53, cz - 4, patina, 2);
  store.drawLine3D(cx + 2, 53, cz - 4, cx + 3, 55, cz - 3, patina, 1);
  // Crisp angled tablet slab
  for (let ty = 52; ty <= 57; ty++) {
    for (let tx = 1; tx <= 3; tx++) {
      safeSet(store, cx + tx, ty, cz - 4, ty === 52 || ty === 57 ? BLOCK.GOLD_METAL : patina);
    }
  }
  safeSet(store, cx + 2, 54, cz - 4, BLOCK.LIMESTONE);
  safeSet(store, cx + 2, 55, cz - 4, BLOCK.LIMESTONE);

  // Sculpted neck (y = 59..60)
  for (let y = 59; y <= 60; y++) {
    safeFill(store, cx - 1, y, cz - 1, cx + 1, y, cz + 1, patina);
  }

  // Classical sculpted head (y = 61..64) facing +X
  safeFill(store, cx - 1, 61, cz - 1, cx + 2, 64, cz + 1, patina);
  // Forehead, defined nose bridge & classical chin profile on +X
  safeSet(store, cx + 2, 63, cz, patina);
  safeSet(store, cx + 3, 62, cz, patina); // nose
  safeSet(store, cx + 2, 61, cz, patina); // chin
  // Sculpted classical hair bun gathered at back (-X)
  safeFill(store, cx - 2, 61, cz - 1, cx - 2, 63, cz + 1, patina);
  safeSet(store, cx - 3, 62, cz, patina);

  // Iconic 7-Spike Rayed Crown diadem (y = 64..68, dramatic silhouette against the sunrise!)
  safeFill(store, cx, 64, cz - 2, cx + 2, 65, cz + 2, patina);
  safeSet(store, cx + 1, 65, cz - 2, BLOCK.GLASS_SKY);
  safeSet(store, cx + 1, 65, cz + 2, BLOCK.GLASS_SKY);
  const crownRays = [
    [0, 68, 0],     // top center spike
    [0, 67, -2],    // upper-left
    [0, 67, 2],     // upper-right
    [1, 66, -4],    // mid-left
    [1, 66, 4],     // mid-right
    [1, 65, -5],    // lower-left
    [1, 65, 5],     // lower-right
  ];
  for (const [rx, ry, rz] of crownRays) {
    store.drawLine3D(cx + 1, 64, cz + Math.sign(rz), cx + rx, ry, cz + rz, patina, 1);
  }

  // Raised right arm soaring gracefully upward holding the TORCH (z = +3..+5, y = 57..68)
  store.drawLine3D(cx, 57, cz + 3, cx + 1, 62, cz + 4, patina, 2);
  store.drawLine3D(cx + 1, 62, cz + 4, cx + 2, 67, cz + 4, patina, 1);
  // Clenched fist & bronze torch handle
  safeSet(store, cx + 2, 67, cz + 4, patina);
  safeFill(store, cx + 2, 68, cz + 4, cx + 2, 69, cz + 4, BLOCK.GOLD_METAL);

  // Iconic blazing GOLD_METAL Torch Gallery & Emissive TORCH_FLAME (y = 69..73)
  safeFill(store, cx + 1, 69, cz + 3, cx + 3, 69, cz + 5, BLOCK.GOLD_METAL);
  safeFill(store, cx + 1, 70, cz + 3, cx + 3, 70, cz + 5, BLOCK.TORCH_FLAME);
  safeFill(store, cx + 1, 71, cz + 4, cx + 3, 71, cz + 4, BLOCK.TORCH_FLAME);
  safeFill(store, cx + 2, 71, cz + 3, cx + 2, 71, cz + 5, BLOCK.TORCH_FLAME);
  safeSet(store, cx + 2, 72, cz + 4, BLOCK.TORCH_FLAME);
  safeSet(store, cx + 2, 73, cz + 4, BLOCK.TORCH_FLAME);

  // Blazing dynamic golden torch light + pedestal floodlights
  store.addLight({ x: cx + 2, y: 72, z: cz + 4, r: 1.0, g: 0.76, b: 0.32, intensity: 4.5, radius: 38, flicker: 0.26 });
  store.addLight({ x: cx + 5, y: 27, z: cz + 5, r: 1.0, g: 0.88, b: 0.62, intensity: 2.2, radius: 22, flicker: 0.0 });
  store.addLight({ x: cx + 5, y: 27, z: cz - 5, r: 1.0, g: 0.88, b: 0.62, intensity: 2.2, radius: 22, flicker: 0.0 });
}

// ─────────────────────────────────────────────────────────────────────────────
// LANDMARK 8: DENSE FINANCIAL DISTRICT SKYLINE FILL & NEIGHBORHOOD CONTEXT
// ─────────────────────────────────────────────────────────────────────────────

function buildSkyscraper(store, x0, z0, x1, z1, height, style, rng) {
  if (x1 - x0 < 5 || z1 - z0 < 5) return;
  if (!allOnLand(store, x0, z0, x1, z1)) return;
  if (overlapsRect(x0, z0, x1, z1, BROOKLYN_BRIDGE_CLEAR.x0, BROOKLYN_BRIDGE_CLEAR.z0, BROOKLYN_BRIDGE_CLEAR.x1, BROOKLYN_BRIDGE_CLEAR.z1)) return;
  if (overlapsRect(x0, z0, x1, z1, MANHATTAN_BRIDGE_CLEAR.x0, MANHATTAN_BRIDGE_CLEAR.z0, MANHATTAN_BRIDGE_CLEAR.x1, MANHATTAN_BRIDGE_CLEAR.z1)) return;

  const topY = Math.min(MAX_Y - 12, GROUND_Y + height);
  let wallId = BLOCK.GLASS_SKY;
  let trimId = BLOCK.STEEL_BRIGHT;
  let baseId = BLOCK.GRANITE;

  if (style === 'glass_gold') {
    wallId = BLOCK.GLASS_GOLD;
    trimId = BLOCK.STEEL_DARK;
    baseId = BLOCK.GRANITE;
  } else if (style === 'glass_dark') {
    wallId = BLOCK.GLASS_DARK;
    trimId = BLOCK.STEEL_BLUE;
    baseId = BLOCK.CONCRETE_DARK;
  } else if (style === 'limestone') {
    wallId = BLOCK.LIMESTONE;
    trimId = BLOCK.CONCRETE_LIGHT;
    baseId = BLOCK.GRANITE;
  } else if (style === 'terracotta') {
    wallId = BLOCK.TERRACOTTA;
    trimId = BLOCK.LIMESTONE;
    baseId = BLOCK.BROWNSTONE;
  } else if (style === 'granite') {
    wallId = BLOCK.GRANITE;
    trimId = BLOCK.CONCRETE_LIGHT;
    baseId = BLOCK.CONCRETE_DARK;
  } else if (style === 'red_brick') {
    wallId = BLOCK.RED_BRICK;
    trimId = BLOCK.LIMESTONE;
    baseId = BLOCK.GRANITE;
  }

  const isGlass = wallId === BLOCK.GLASS_SKY || wallId === BLOCK.GLASS_DARK || wallId === BLOCK.GLASS_GOLD;
  const setback1 = height >= 42 ? GROUND_Y + Math.floor(height * 0.58) : topY + 1;
  const setback2 = height >= 68 ? GROUND_Y + Math.floor(height * 0.80) : topY + 1;

  for (let y = 15; y <= topY; y++) {
    let inset = 0;
    if (y >= setback2 && x1 - x0 >= 10 && z1 - z0 >= 10) inset = 2;
    else if (y >= setback1 && x1 - x0 >= 8 && z1 - z0 >= 8) inset = 1;

    const bx0 = x0 + inset;
    const bx1 = x1 - inset;
    const bz0 = z0 + inset;
    const bz1 = z1 - inset;
    const isBand = y === 19 || y === setback1 || y === setback2 || y === topY || (isGlass && y % 6 === 0);

    for (let z = bz0; z <= bz1; z++) {
      for (let x = bx0; x <= bx1; x++) {
        const edgeX = x === bx0 || x === bx1;
        const edgeZ = z === bz0 || z === bz1;
        const edge = edgeX || edgeZ;
        if (!edge && y < topY && y !== setback1 && y !== setback2) continue;

        if ((y === topY || y === setback1 || y === setback2) && !edge) {
          safeSet(store, x, y, z, BLOCK.CONCRETE_DARK);
          continue;
        }

        const corner = edgeX && edgeZ;
        const coord = edgeX ? z : x;

        if (y <= 18) {
          // Ground-floor grand lobby glazing
          if (corner || coord % 3 === 0) {
            safeSet(store, x, y, z, baseId);
          } else {
            safeSet(store, x, y, z, y === 18 ? trimId : (rng() < 0.55 ? BLOCK.WINDOW_LIT_WARM : BLOCK.GLASS_DARK));
          }
        } else if (corner || isBand) {
          safeSet(store, x, y, z, isGlass ? trimId : (y === topY ? trimId : wallId));
        } else if (isGlass) {
          if (coord % 4 === 0) {
            safeSet(store, x, y, z, trimId);
          } else if (rng() < 0.24) {
            safeSet(store, x, y, z, rng() < 0.52 ? BLOCK.WINDOW_LIT_WARM : BLOCK.WINDOW_LIT_COOL);
          } else {
            safeSet(store, x, y, z, wallId);
          }
        } else {
          if (coord % 2 === 0 || y % 2 === 1) {
            safeSet(store, x, y, z, wallId);
          } else {
            safeSet(store, x, y, z, rng() < 0.34 ? BLOCK.WINDOW_LIT_WARM : BLOCK.WINDOW_DARK);
          }
        }
      }
    }
  }

  // Rooftop mechanical penthouse + spire/water tower details
  const rcx = Math.floor((x0 + x1) * 0.5);
  const rcz = Math.floor((z0 + z1) * 0.5);
  if (height >= 45) {
    safeFill(store, rcx - 2, topY + 1, rcz - 2, rcx + 2, topY + 3, rcz + 2, BLOCK.CONCRETE_LIGHT);
    if (height >= 64) {
      for (let sy = topY + 4; sy <= Math.min(MAX_Y - 1, topY + 9); sy++) {
        safeSet(store, rcx, sy, rcz, sy === topY + 9 ? BLOCK.NEON_RED : BLOCK.STEEL_BRIGHT);
      }
    }
  } else if (rng() < 0.5) {
    placeWaterTower(store, rcx, topY + 1, rcz);
  }
}

function fillDistrictGrid(store, rng) {
  const fidiStyles = ['glass_sky', 'glass_gold', 'glass_dark', 'limestone', 'granite', 'terracotta'];
  const lowStyles = ['red_brick', 'terracotta', 'limestone', 'granite'];

  // Explicit non-overlapping parcels carefully avoiding ALL avenues, streets, bridge approaches & landmarks
  const parcels = [
    // Financial District towering core (35..95 tall!)
    { x0: 102, z0: 453, x1: 121, z1: 461, minH: 50, maxH: 78, styles: ['glass_sky', 'glass_dark'] },
    { x0: 102, z0: 467, x1: 121, z1: 479, minH: 54, maxH: 82, styles: ['glass_sky', 'glass_gold'] },
    { x0: 102, z0: 485, x1: 121, z1: 511, minH: 56, maxH: 86, styles: fidiStyles },
    { x0: 128, z0: 517, x1: 157, z1: 530, minH: 34, maxH: 56, styles: ['glass_sky', 'limestone', 'granite'] },

    { x0: 164, z0: 453, x1: 189, z1: 461, minH: 48, maxH: 74, styles: fidiStyles },
    { x0: 164, z0: 467, x1: 189, z1: 479, minH: 52, maxH: 80, styles: ['glass_sky', 'glass_gold', 'limestone'] },

    // Broad FiDi parcels west of Woolworth & around Wall Street canyon
    { x0: 196, z0: 453, x1: 224, z1: 461, minH: 42, maxH: 72, styles: fidiStyles },
    { x0: 196, z0: 467, x1: 224, z1: 479, minH: 48, maxH: 78, styles: ['glass_gold', 'glass_sky', 'terracotta'] },
    { x0: 207, z0: 517, x1: 229, z1: 532, minH: 58, maxH: 88, styles: ['glass_sky', 'limestone', 'granite'] },
    { x0: 232, z0: 517, x1: 255, z1: 532, minH: 60, maxH: 92, styles: ['glass_gold', 'glass_dark', 'glass_sky'] },

    // East FiDi towering waterfront canyon (x=262..285)
    { x0: 262, z0: 453, x1: 285, z1: 461, minH: 52, maxH: 84, styles: fidiStyles },
    { x0: 262, z0: 467, x1: 285, z1: 479, minH: 56, maxH: 88, styles: ['glass_gold', 'glass_sky'] },
    { x0: 262, z0: 485, x1: 285, z1: 511, minH: 62, maxH: 95, styles: ['glass_sky', 'glass_gold', 'glass_dark'] },
    { x0: 262, z0: 517, x1: 285, z1: 531, minH: 44, maxH: 72, styles: ['glass_sky', 'limestone'] },

    // Seaport & Two Bridges (x=292..311, strictly avoiding bridge approaches!)
    { x0: 292, z0: 389, x1: 311, z1: 410, minH: 22, maxH: 38, styles: lowStyles },
    { x0: 292, z0: 426, x1: 311, z1: 447, minH: 24, maxH: 42, styles: lowStyles },
    { x0: 292, z0: 485, x1: 311, z1: 511, minH: 34, maxH: 62, styles: ['red_brick', 'glass_sky', 'limestone'] },

    // Hudson River West Side waterfront towers (x=74..95)
    { x0: 74, z0: 389, x1: 95, z1: 415, minH: 24, maxH: 42, styles: ['red_brick', 'glass_sky', 'limestone'] },
    { x0: 74, z0: 421, x1: 95, z1: 447, minH: 26, maxH: 46, styles: ['glass_sky', 'terracotta', 'red_brick'] },
    { x0: 74, z0: 453, x1: 95, z1: 461, minH: 30, maxH: 50, styles: ['glass_sky', 'glass_dark'] },
    { x0: 74, z0: 467, x1: 95, z1: 479, minH: 32, maxH: 54, styles: ['glass_sky', 'glass_gold'] },
    { x0: 74, z0: 485, x1: 95, z1: 511, minH: 36, maxH: 60, styles: ['glass_sky', 'limestone', 'glass_dark'] },

    // Greenwich Village / East Village north of Chinatown (z=389..415)
    { x0: 196, z0: 389, x1: 224, z1: 415, minH: 20, maxH: 34, styles: lowStyles },
    { x0: 227, z0: 389, x1: 255, z1: 415, minH: 18, maxH: 32, styles: lowStyles },
    { x0: 262, z0: 389, x1: 285, z1: 415, minH: 20, maxH: 36, styles: lowStyles },
  ];

  for (const p of parcels) {
    const width = p.x1 - p.x0 + 1;
    const depth = p.z1 - p.z0 + 1;
    // Subdivide large parcels into 2x2 or 2x1 dramatic clustered towers
    const cols = width >= 22 ? 2 : 1;
    const rows = depth >= 20 ? 2 : 1;
    const cw = Math.floor((width - (cols - 1) * 2) / cols);
    const cd = Math.floor((depth - (rows - 1) * 2) / rows);

    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++) {
        const bx0 = p.x0 + c * (cw + 2);
        const bz0 = p.z0 + r * (cd + 2);
        const bx1 = c === cols - 1 ? p.x1 : bx0 + cw - 1;
        const bz1 = r === rows - 1 ? p.z1 : bz0 + cd - 1;
        const h = p.minH + Math.floor(rng() * (p.maxH - p.minH + 1));
        const style = p.styles[Math.floor(rng() * p.styles.length)];
        buildSkyscraper(store, bx0, bz0, bx1, bz1, h, style, rng);
      }
    }
  }
}

// ─────────────────────────────────────────────────────────────────────────────
// PUBLIC ENTRY POINT
// ─────────────────────────────────────────────────────────────────────────────

export function buildDowntown(store) {
  const rng = mulberry32(20260615);

  // Build dense neighborhood & skyline fill FIRST, then carve/place signature hero landmarks
  fillDistrictGrid(store, rng);

  // Signature SoHo, Greenwich Village & Chinatown
  buildSohoDistrict(store, rng);
  buildWashingtonSquarePark(store, rng);
  buildChinatown(store, rng);

  // Signature Financial District & WTC Complex
  buildOneWTC(store, rng);
  buildMemorialPools(store, rng);
  buildOculus(store);
  buildNYSE(store);
  build40WallStreet(store, rng);
  buildWoolworth(store, rng);
  buildTrinityChurch(store, rng);
  buildChargingBull(store);

  // Battery Park Harborfront & Staten Island Ferry Terminal
  buildBatteryParkAndFerry(store, rng);

  // Liberty Island & The Statue of Liberty
  buildStatueOfLiberty(store);

  // Register exact landmark metadata for cameras, telemetry & verification
  store.landmarks.downtown = {
    oneWTC: { x: 143, y: 140, z: 466 },
    memorialPools: { x: 143, y: 15, z: 497.5 },
    oculus: { x: 176.5, y: 24, z: 497 },
    nyse: { x: 213, y: 28, z: 509 },
    wallStreet40: { x: 241, y: 98, z: 499 },
    woolworth: { x: 240, y: 106, z: 466 },
    trinityChurch: { x: 176.5, y: 64, z: 531.5 },
    chargingBull: { x: 199, y: 19, z: 527 },
    washingtonSquareArch: { x: 177, y: 28, z: 396 },
    washingtonSquareFountain: { x: 177, y: 16, z: 407 },
    chinatownGate: { x: 227, y: 22, z: 422 },
    ferryTerminal: { x: 232, y: 22, z: 541 },
    statueOfLiberty: { x: 32, y: 56, z: 532 },
    statueTorch: { x: 34.5, y: 71.5, z: 536.5 },
    libertyTorch: { x: 34.5, y: 71.5, z: 536.5 },
  };
}
