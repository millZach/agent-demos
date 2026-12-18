// Brooklyn Borough, Iconic East River Bridges & Gritty Brooklyn Alleys
// Owns East River bridges (x=306..396) and Brooklyn (x=384..447, z=4..556).

import {
  GROUND_Y,
  WATER_LEVEL,
  ROAD_Y,
  BLOCK,
  BROOKLYN_ROADS,
  BROOKLYN_MUGGING_SPOTS,
} from '../core/contracts.js';
import { mulberry32 } from '../core/voxelStore.js';

function normRange(r) {
  if (Array.isArray(r)) return [r[0], r[1]];
  if (r.x0 !== undefined) return [r.x0, r.x1];
  if (r.z0 !== undefined) return [r.z0, r.z1];
  if (r.min !== undefined) return [r.min, r.max];
  if (r.start !== undefined) return [r.start, r.end];
  return [r.from, r.to];
}

function inRanges(val, ranges, pad = 0) {
  for (let i = 0; i < ranges.length; i++) {
    const [a, b] = ranges[i];
    if (val >= a - pad && val <= b + pad) return true;
  }
  return false;
}

function getSpotCoords(spot) {
  if (Array.isArray(spot)) return { x: Math.round(spot[0]), z: Math.round(spot[2] ?? spot[1]) };
  return {
    x: Math.round(spot.x ?? 406),
    z: Math.round(spot.z ?? 338),
    id: spot.id ?? spot.name ?? '',
  };
}

// Smooth parabolic roadway height for Brooklyn Bridge (top surface 14.0 at ends -> 27.0 at x=351)
function brooklynBridgeDeckY(x) {
  const t = (x - 351) / 45;
  return Math.round(ROAD_Y + 13 * Math.max(0, 1 - t * t));
}

// Parabolic catenary helper
function catenaryY(x, x0, x1, yEnds, yMid) {
  const mid = (x0 + x1) * 0.5;
  const half = (x1 - x0) * 0.5;
  const u = (x - mid) / half;
  return yMid + (yEnds - yMid) * u * u;
}

function buildWaterTower(store, cx, baseY, cz, rng) {
  // 4 steel tripod legs
  const legOffsets = [
    [-1, -1],
    [1, -1],
    [-1, 1],
    [1, 1],
  ];
  for (const [ox, oz] of legOffsets) {
    store.fillBox(cx + ox, baseY, cz + oz, cx + ox, baseY + 3, cz + oz, BLOCK.STEEL_DARK);
  }
  // Cross bracing platform
  store.fillBox(cx - 2, baseY + 3, cz - 2, cx + 2, baseY + 3, cz + 2, BLOCK.STEEL_DARK);
  // Cylindrical wooden tank
  store.fillCylinder(cx, baseY + 4, cz, 2, 4, BLOCK.WOOD_PLANKS, false);
  // Steel barrel hoops
  for (let y = baseY + 4; y <= baseY + 7; y += 2) {
    for (let dx = -2; dx <= 2; dx++) {
      for (let dz = -2; dz <= 2; dz++) {
        const d2 = dx * dx + dz * dz;
        if (d2 >= 3 && d2 <= 5) {
          store.set(cx + dx, y, cz + dz, rng() > 0.3 ? BLOCK.STEEL_DARK : BLOCK.WOOD_PLANKS);
        }
      }
    }
  }
  // Conical roof
  store.fillCylinder(cx, baseY + 8, cz, 2, 1, BLOCK.CONCRETE_DARK, false);
  store.fillCylinder(cx, baseY + 9, cz, 1, 1, BLOCK.CONCRETE_DARK, false);
  store.set(cx, baseY + 10, cz, BLOCK.STEEL_DARK);
}

function buildTree(store, x, baseY, z, leafBlock, height, rng) {
  const trunkH = Math.max(3, height - 2);
  const logBlock = leafBlock === BLOCK.CHERRY_LEAVES ? BLOCK.BIRCH_LOG : BLOCK.OAK_LOG;
  store.fillBox(x, baseY, z, x, baseY + trunkH, z, logBlock);
  const cy = baseY + trunkH;
  const r = height >= 6 ? 2 : 1;
  for (let dy = -1; dy <= 2; dy++) {
    const rad = dy === 2 ? Math.max(1, r - 1) : r;
    for (let dx = -rad; dx <= rad; dx++) {
      for (let dz = -rad; dz <= rad; dz++) {
        const dist = Math.abs(dx) + Math.abs(dz) + Math.abs(dy) * 0.65;
        if (dist <= rad + 1.1 && (Math.abs(dx) !== rad || Math.abs(dz) !== rad || rng() > 0.45)) {
          store.setIfAir(x + dx, cy + dy, z + dz, leafBlock);
        }
      }
    }
  }
}

function buildFireEscape(store, x, z, baseY, topY, normalX, normalZ, width) {
  // Balconies every 4 blocks with thin railings and diagonal steel ladders
  for (let y = baseY + 3; y <= topY - 2; y += 4) {
    if (normalX !== 0) {
      const bx = x + normalX;
      for (let dz = 0; dz < width; dz++) {
        store.set(bx, y, z + dz, BLOCK.STEEL_DARK);
        if (dz === 0 || dz === width - 1 || dz % 2 === 0) {
          store.set(bx, y + 1, z + dz, BLOCK.STEEL_DARK);
        }
      }
      if (y + 4 <= topY - 2) {
        const lx0 = bx;
        const lz0 = z + (y % 8 === 3 ? 0 : width - 1);
        const lz1 = z + (y % 8 === 3 ? width - 1 : 0);
        store.drawLine3D(lx0, y + 1, lz0, lx0, y + 4, lz1, BLOCK.STEEL_DARK, 1);
      }
    } else {
      const bz = z + normalZ;
      for (let dx = 0; dx < width; dx++) {
        store.set(x + dx, y, bz, BLOCK.STEEL_DARK);
        if (dx === 0 || dx === width - 1 || dx % 2 === 0) {
          store.set(x + dx, y + 1, bz, BLOCK.STEEL_DARK);
        }
      }
      if (y + 4 <= topY - 2) {
        const lx0 = x + (y % 8 === 3 ? 0 : width - 1);
        const lx1 = x + (y % 8 === 3 ? width - 1 : 0);
        store.drawLine3D(lx0, y + 1, bz, lx1, y + 4, bz, BLOCK.STEEL_DARK, 1);
      }
    }
  }
}

// ---------------------------------------------------------------------------
// 1. THE BROOKLYN BRIDGE (z = 456..472, x = 306..396) — Hero Sunrise Centerpiece
// ---------------------------------------------------------------------------
function buildBrooklynBridge(store, rng) {
  const zMin = 456;
  const zMax = 472;
  const zCenter = 464;
  const towerXs = [333, 371]; // Centerlines for x=330..336 and x=368..374

  // Clear central corridor air so nothing blocks the sunrise arches or deck
  store.fillBox(306, 15, zMin - 2, 396, 74, zMax + 2, BLOCK.AIR);

  // Build granite caisson piers & monumental twin-arch Gothic stone towers
  for (let ti = 0; ti < towerXs.length; ti++) {
    const tx = towerXs[ti];
    const x0 = tx - 3;
    const x1 = tx + 3;
    const dy = brooklynBridgeDeckY(tx); // ~24

    // Submerged granite caisson pier (y = 2..19) with pointed cutwaters north & south
    store.fillBox(x0 - 1, 2, zMin - 2, x1 + 1, 12, zMax + 2, BLOCK.CONCRETE_DARK);
    store.fillBox(x0 - 1, 13, zMin - 2, x1 + 1, 19, zMax + 2, BLOCK.GRANITE);
    // Cutwater prows
    for (let step = 1; step <= 2; step++) {
      const inset = step;
      store.fillBox(x0 - 1 + inset, 2, zMin - 2 - step, x1 + 1 - inset, 12, zMin - 2 - step, BLOCK.CONCRETE_DARK);
      store.fillBox(x0 - 1 + inset, 13, zMin - 2 - step, x1 + 1 - inset, 18, zMin - 2 - step, BLOCK.GRANITE);
      store.fillBox(x0 - 1 + inset, 2, zMax + 2 + step, x1 + 1 - inset, 12, zMax + 2 + step, BLOCK.CONCRETE_DARK);
      store.fillBox(x0 - 1 + inset, 13, zMax + 2 + step, x1 + 1 - inset, 18, zMax + 2 + step, BLOCK.GRANITE);
    }

    // Main masonry base pedestal up to deck level
    store.fillBox(x0, 20, zMin - 2, x1, dy, zMax + 2, BLOCK.BRIDGE_STONE);

    // Build tower stone body from dy+1 to y=63 with clean monolithic stone & crisp belt courses
    for (let y = dy + 1; y <= 63; y++) {
      const isBelt = y === 32 || y === 46 || y === 55 || y === 59;
      const mat = isBelt ? BLOCK.LIMESTONE : BLOCK.BRIDGE_STONE;
      store.fillBox(x0, y, zMin - 2, x1, y, zMax + 2, mat);
    }

    // Projecting stepped Gothic buttresses flanking the arches (outer & central piers)
    const buttressZs = [
      [zMin - 2, zMin],
      [zCenter - 1, zCenter + 1],
      [zMax, zMax + 2],
    ];
    for (const [bz0, bz1] of buttressZs) {
      // Slightly deeper X projection on west & east faces for iconic shadow relief
      store.fillBox(x0 - 1, 20, bz0, x0 - 1, 46, bz1, BLOCK.BRIDGE_STONE);
      store.fillBox(x1 + 1, 20, bz0, x1 + 1, 46, bz1, BLOCK.BRIDGE_STONE);
      store.fillBox(x0 - 1, 47, bz0, x0 - 1, 59, bz1, BLOCK.LIMESTONE);
      store.fillBox(x1 + 1, 47, bz0, x1 + 1, 59, bz1, BLOCK.LIMESTONE);
      // Tapered cap below cornice
      store.set(x0 - 1, 47, bz0, BLOCK.GRANITE);
      store.set(x0 - 1, 47, bz1, BLOCK.GRANITE);
      store.set(x1 + 1, 47, bz0, BLOCK.GRANITE);
      store.set(x1 + 1, 47, bz1, BLOCK.GRANITE);
    }

    // Carve TWIN TALL POINTED GOTHIC CATHEDRAL ARCHES (sunrise god-rays shoot right through!)
    const archCenters = [459.5, 468.5]; // Centered over left/right roadway + flanking promenade
    const archHalfW = 2.6;
    const archSpringY = 42;
    const archPeakY = 55;
    for (const acz of archCenters) {
      for (let z = Math.floor(acz - archHalfW); z <= Math.ceil(acz + archHalfW); z++) {
        const dz = Math.abs(z - acz);
        if (dz > archHalfW) continue;
        // Classic Gothic lancet pointed arch curve
        const t = dz / archHalfW;
        const maxY = Math.round(archPeakY - (archPeakY - archSpringY) * Math.pow(t, 1.45));
        for (let y = dy + 1; y <= maxY; y++) {
          for (let x = x0 - 1; x <= x1 + 1; x++) {
            store.set(x, y, z, BLOCK.AIR);
          }
        }
        // Subtle chamfered limestone voussoir rim along the arch curve
        for (let x of [x0, x1]) {
          if (maxY + 1 <= 60) {
            store.set(x, maxY + 1, z, BLOCK.LIMESTONE);
          }
        }
      }
    }

    // Ensure roadway lanes are 100% open & wide through the tower (z=457..461 & 467..471)
    store.fillBox(x0 - 1, dy + 1, 457, x1 + 1, archSpringY, 461, BLOCK.AIR);
    store.fillBox(x0 - 1, dy + 1, 467, x1 + 1, archSpringY, 471, BLOCK.AIR);

    // Carve tall pointed central PEDESTRIAN PROMENADE PORTAL (z=463..465, y=dy+3..dy+12)
    // so promenade walkers stroll effortlessly right through the glowing Gothic center arch!
    for (let z = 463; z <= 465; z++) {
      const dz = Math.abs(z - zCenter);
      const topPortal = dy + 12 - dz * 2;
      store.fillBox(x0 - 1, dy + 3, z, x1 + 1, topPortal, z, BLOCK.AIR);
    }
    // Warm hanging portal lanterns inside the central Gothic passage
    store.set(tx, dy + 10, zCenter, BLOCK.LAMP_GLOW);
    store.addLight({ x: tx, y: dy + 9, z: zCenter, r: 1.0, g: 0.78, b: 0.42, intensity: 1.6, radius: 14, flicker: 0.0 });

    // Monumental stepped Gothic cornice crown (y = 60..66)
    store.fillBox(x0 - 1, 60, zMin - 3, x1 + 1, 61, zMax + 3, BLOCK.BRIDGE_STONE);
    // Dentil molding under cornice
    for (let z = zMin - 3; z <= zMax + 3; z += 2) {
      store.set(x0 - 1, 59, z, BLOCK.LIMESTONE);
      store.set(x1 + 1, 59, z, BLOCK.LIMESTONE);
    }
    store.fillBox(x0 - 2, 62, zMin - 3, x1 + 2, 63, zMax + 3, BLOCK.LIMESTONE);
    store.fillBox(x0 - 1, 64, zMin - 2, x1 + 1, 64, zMax + 2, BLOCK.BRIDGE_STONE);
    // Decorative crenellated parapet & gable saddles for main cables
    for (const cz of [456, 462, 466, 472]) {
      store.fillBox(x0, 65, cz - 1, x1, 66, cz + 1, BLOCK.GRANITE);
      store.set(tx, 66, cz, BLOCK.GOLD_METAL);
    }
    // Tall slender tower flagpoles with sunrise aviation beacons
    for (const fz of [zMin - 2, zMax + 2]) {
      store.fillBox(tx, 65, fz, tx, 71, fz, BLOCK.STEEL_BRIGHT);
      store.set(tx, 72, fz, BLOCK.NEON_RED);
    }
    // Tower crown golden uplights
    store.addLight({ x: tx - 3, y: 62, z: zCenter, r: 1.0, g: 0.8, b: 0.48, intensity: 1.9, radius: 22, flicker: 0.0 });
    store.addLight({ x: tx + 3, y: 62, z: zCenter, r: 1.0, g: 0.8, b: 0.48, intensity: 1.9, radius: 22, flicker: 0.0 });
    // Center arch interior sunrise glow accents
    store.addLight({ x: tx, y: 46, z: 459, r: 1.0, g: 0.72, b: 0.36, intensity: 1.5, radius: 18, flicker: 0.0 });
    store.addLight({ x: tx, y: 46, z: 469, r: 1.0, g: 0.72, b: 0.36, intensity: 1.5, radius: 18, flicker: 0.0 });
  }

  // Stone approach viaducts on Manhattan & Brooklyn ends (x=306..322 and x=382..396)
  for (let x = 306; x <= 396; x++) {
    const dy = brooklynBridgeDeckY(x);
    const inRiver = x >= 321 && x <= 383;
    const isTower = Math.abs(x - 333) <= 3 || Math.abs(x - 371) <= 3;

    // Under-deck girder truss across the river
    store.fillBox(x, dy - 1, zMin, x, dy - 1, zMax, BLOCK.STEEL_DARK);

    // Land viaduct stone piers with dramatic arched vaults underneath
    if (!inRiver && dy > GROUND_Y + 2) {
      const archMod = ((x - 306) % 7);
      for (const vz of [zMin, zCenter, zMax]) {
        if (archMod <= 1) {
          store.fillBox(x, GROUND_Y, vz - 1, x, dy - 2, vz + 1, BLOCK.BRIDGE_STONE);
        } else if (dy - 2 >= GROUND_Y + 4 && archMod === 2) {
          store.set(x, dy - 2, vz, BLOCK.BRIDGE_STONE);
        } else if (dy - 2 >= GROUND_Y + 4 && archMod === 6) {
          store.set(x, dy - 2, vz, BLOCK.BRIDGE_STONE);
        }
      }
      // Solid outer flank masonry walls for ramp approach
      if (dy >= GROUND_Y + 3 && archMod <= 2) {
        store.fillBox(x, GROUND_Y, zMin, x, dy - 1, zMin, BLOCK.BRIDGE_STONE);
        store.fillBox(x, GROUND_Y, zMax, x, dy - 1, zMax, BLOCK.BRIDGE_STONE);
      }
    }

    // Outer steel truss parapet walls
    if (!isTower) {
      store.set(x, dy, zMin, BLOCK.STEEL_DARK);
      store.set(x, dy, zMax, BLOCK.STEEL_DARK);
      if (x % 2 === 0) {
        store.set(x, dy + 1, zMin, BLOCK.STEEL_DARK);
        store.set(x, dy + 1, zMax, BLOCK.STEEL_DARK);
      }
      store.set(x, dy + 2, zMin, BLOCK.STEEL_DARK);
      store.set(x, dy + 2, zMax, BLOCK.STEEL_DARK);
    }

    // Dual asphalt roadway lanes (z=457..461 & z=467..471)
    // Keep z=459 and z=469 clean smooth asphalt so traffic drives cleanly!
    for (let z = 457; z <= 461; z++) {
      let mat = BLOCK.ASPHALT;
      if (z === 457) mat = BLOCK.ASPHALT_LINE_WHITE;
      else if (z === 461) mat = BLOCK.ASPHALT_LINE_YELLOW;
      store.set(x, dy, z, mat);
    }
    for (let z = 467; z <= 471; z++) {
      let mat = BLOCK.ASPHALT;
      if (z === 471) mat = BLOCK.ASPHALT_LINE_WHITE;
      else if (z === 467) mat = BLOCK.ASPHALT_LINE_YELLOW;
      store.set(x, dy, z, mat);
    }

    // Elevated central wooden pedestrian promenade (z=462..466, 2 blocks higher than cars!)
    store.fillBox(x, dy, 462, x, dy + 1, 466, BLOCK.STEEL_DARK);
    for (let z = 462; z <= 466; z++) {
      store.set(x, dy + 2, z, BLOCK.WOOD_PLANKS);
    }
    // Delicate open promenade railings (skip inside tower portal)
    if (!isTower && x % 2 === 0) {
      store.set(x, dy + 3, 462, BLOCK.STEEL_DARK);
      store.set(x, dy + 3, 466, BLOCK.STEEL_DARK);
    }
    // Iconic glowing vintage promenade bridge lanterns every 7 blocks
    if (!isTower && x >= 312 && x <= 390 && (x - 312) % 7 === 0) {
      store.fillBox(x, dy + 3, 462, x, dy + 5, 462, BLOCK.STEEL_DARK);
      store.set(x, dy + 6, 462, BLOCK.LAMP_GLOW);
      store.fillBox(x, dy + 3, 466, x, dy + 5, 466, BLOCK.STEEL_DARK);
      store.set(x, dy + 6, 466, BLOCK.LAMP_GLOW);
      if ((x - 312) % 14 === 0) {
        store.addLight({
          x,
          y: dy + 6,
          z: zCenter,
          r: 1.0,
          g: 0.78,
          b: 0.42,
          intensity: 1.5,
          radius: 16,
          flicker: 0.0,
        });
      }
    }
  }

  // Flanking stone anchorages (outside roadway so ramps are 100% clear!)
  const anchorConfigs = [
    [303, 309], // Manhattan side
    [393, 399], // Brooklyn side
  ];
  for (const [ax0, ax1] of anchorConfigs) {
    for (const [az0, az1] of [
      [452, 455],
      [473, 476],
    ]) {
      store.fillBox(ax0, GROUND_Y, az0, ax1, 23, az1, BLOCK.BRIDGE_STONE);
      store.fillBox(ax0, 24, az0, ax1, 24, az1, BLOCK.LIMESTONE);
      store.fillBox(ax0 + 1, 25, az0 + 1, ax1 - 1, 26, az1 - 1, BLOCK.GRANITE);
    }
  }

  // 4 Sweeping Main Catenary Suspension Cables + airy Vertical Suspenders
  const cableZs = [456, 462, 466, 472];
  for (const cz of cableZs) {
    const isOuter = cz === 456 || cz === 472;
    // Center span (x=333..371): catenary dipping from y=65 at towers to y=30 at center
    let prevX = 333;
    let prevY = 65;
    for (let x = 334; x <= 371; x++) {
      const cy = Math.round(catenaryY(x, 333, 371, 65, 30));
      store.drawLine3D(prevX, prevY, cz, x, cy, cz, BLOCK.BRIDGE_CABLE, 1);
      prevX = x;
      prevY = cy;
      // Vertical suspender cable only on outer cables, spaced every 5 blocks so sky & sunrise shine through!
      if (isOuter && x >= 338 && x <= 366 && (x - 338) % 5 === 0) {
        const dy = brooklynBridgeDeckY(x);
        for (let y = dy + 1; y < cy; y++) {
          store.setIfAir(x, y, cz, BLOCK.BRIDGE_CABLE);
        }
      }
    }

    // Manhattan side span (x=306..333): sweeps from anchorage y=24 up to tower y=65
    prevX = 306;
    prevY = 24;
    for (let x = 307; x <= 333; x++) {
      const t = (x - 306) / 27;
      const cy = Math.round(24 + 41 * Math.pow(t, 1.45));
      store.drawLine3D(prevX, prevY, cz, x, cy, cz, BLOCK.BRIDGE_CABLE, 1);
      prevX = x;
      prevY = cy;
      if (isOuter && x >= 312 && x <= 327 && (x - 312) % 5 === 0) {
        const dy = brooklynBridgeDeckY(x);
        for (let y = dy + 1; y < cy; y++) {
          store.setIfAir(x, y, cz, BLOCK.BRIDGE_CABLE);
        }
      }
    }

    // Brooklyn side span (x=371..396): sweeps from tower y=65 down to anchorage y=24
    prevX = 371;
    prevY = 65;
    for (let x = 372; x <= 396; x++) {
      const t = (396 - x) / 25;
      const cy = Math.round(24 + 41 * Math.pow(t, 1.45));
      store.drawLine3D(prevX, prevY, cz, x, cy, cz, BLOCK.BRIDGE_CABLE, 1);
      prevX = x;
      prevY = cy;
      if (isOuter && x >= 377 && x <= 390 && (x - 377) % 5 === 0) {
        const dy = brooklynBridgeDeckY(x);
        for (let y = dy + 1; y < cy; y++) {
          store.setIfAir(x, y, cz, BLOCK.BRIDGE_CABLE);
        }
      }
    }
  }

  // Brooklyn Bridge's signature airy diagonal fan stay cables (widely spaced so sunrise god-rays pour through!)
  for (const cz of [456, 472]) {
    for (const tx of towerXs) {
      const topY = 63;
      const offsets = [-21, -12, 12, 21];
      for (const off of offsets) {
        const destX = tx + off;
        if (destX < 308 || destX > 394) continue;
        // Skip diagonals crossing straight into the opposing tower
        if (Math.abs(destX - (tx === 333 ? 371 : 333)) <= 4) continue;
        const destY = brooklynBridgeDeckY(destX) + 1;
        store.drawLine3D(tx + (off > 0 ? 3 : -3), topY, cz, destX, destY, cz, BLOCK.BRIDGE_CABLE, 1);
      }
    }
  }
}

// ---------------------------------------------------------------------------
// 2. THE MANHATTAN BRIDGE (z = 412..424, x = 310..396) — Iconic STEEL_BLUE
// ---------------------------------------------------------------------------
function buildManhattanBridge(store) {
  const zMin = 412;
  const zMax = 424;
  const zMid = 418;
  const towerXs = [334, 370];

  // Ensure double-deck lane clarity
  store.fillBox(310, 15, zMin - 1, 396, 62, zMax + 1, BLOCK.AIR);

  for (const tx of towerXs) {
    // Granite caisson river piers
    store.fillBox(tx - 2, 2, zMin - 1, tx + 2, 11, zMax + 1, BLOCK.CONCRETE_DARK);
    store.fillBox(tx - 2, 12, zMin - 1, tx + 2, 17, zMax + 1, BLOCK.GRANITE);

    // Twin STEEL_BLUE legs flanking outer & inner tracks
    const legZs = [412, 413, 423, 424];
    for (const lz of legZs) {
      store.fillBox(tx - 1, 18, lz, tx + 1, 56, lz, BLOCK.STEEL_BLUE);
    }
    // Cross-bracing portal girders (leaving subway lower deck z=415..421, y=24..28 100% open!)
    for (const gy of [21, 22, 29, 30, 38, 46, 52, 53]) {
      store.fillBox(tx - 1, gy, zMin, tx + 1, gy, zMax, BLOCK.STEEL_BLUE);
    }
    // X-bracing diagonals in upper tower panels
    store.drawLine3D(tx, 31, zMin + 1, tx, 38, zMax - 1, BLOCK.STEEL_BLUE, 1);
    store.drawLine3D(tx, 31, zMax - 1, tx, 38, zMin + 1, BLOCK.STEEL_BLUE, 1);
    store.drawLine3D(tx, 39, zMin + 1, tx, 46, zMax - 1, BLOCK.STEEL_BLUE, 1);
    store.drawLine3D(tx, 39, zMax - 1, tx, 46, zMin + 1, BLOCK.STEEL_BLUE, 1);
    // Ornamental Beaux-Arts arch crown & gold/glow finials
    store.fillArch(tx, 49, zMid, 5, 1, 2, 'x', BLOCK.STEEL_BLUE);
    for (const fz of [zMin, zMax]) {
      store.fillBox(tx - 1, 55, fz - 1, tx + 1, 56, fz + 1, BLOCK.STEEL_BLUE);
      store.set(tx, 57, fz, BLOCK.GOLD_METAL);
      store.set(tx, 58, fz, BLOCK.LAMP_GLOW);
    }
    store.addLight({ x: tx, y: 55, z: zMid, r: 0.45, g: 0.72, b: 1.0, intensity: 1.5, radius: 18, flicker: 0.0 });
  }

  // Double-deck span: Lower subway deck (y=23, clear z=416..420, y=24..28!) + Upper roadway (y=29)
  for (let x = 310; x <= 396; x++) {
    const t = Math.abs(x - 352) / 44;
    const upperY = x >= 332 && x <= 372 ? 29 : Math.round(29 - (t - 0.45) * 14);
    const lowerY = 23;
    const isTower = Math.abs(x - 334) <= 1 || Math.abs(x - 370) <= 1;

    // Lower subway deck spanning x=310..396 (matches traffic.js train at z=418, y=24..27!)
    store.fillBox(x, lowerY, 415, x, lowerY, 421, BLOCK.STEEL_DARK);
    store.set(x, lowerY, 417, BLOCK.STEEL_BRIGHT);
    store.set(x, lowerY, 419, BLOCK.STEEL_BRIGHT);
    // Side trusses connecting lower & upper decks
    if (x >= 322 && x <= 382) {
      store.set(x, lowerY, zMin, BLOCK.STEEL_BLUE);
      store.set(x, lowerY, zMax, BLOCK.STEEL_BLUE);
      if (!isTower && x % 3 === 0) {
        store.fillBox(x, lowerY + 1, zMin, x, upperY - 1, zMin, BLOCK.STEEL_BLUE);
        store.fillBox(x, lowerY + 1, zMax, x, upperY - 1, zMax, BLOCK.STEEL_BLUE);
      }
    }

    // Upper roadway deck (kept high above Washington St x=384..396 for DUMBO framing!)
    const uY = Math.max(25, upperY);
    store.fillBox(x, uY, zMin, x, uY, zMax, BLOCK.STEEL_BLUE);
    for (let z = zMin + 1; z <= zMax - 1; z++) {
      store.set(x, uY, z, z === zMid ? BLOCK.ASPHALT_LINE_YELLOW : BLOCK.ASPHALT);
    }
    if (!isTower && x % 4 === 0) {
      store.set(x, uY + 1, zMin, BLOCK.STEEL_BLUE);
      store.set(x, uY + 1, zMax, BLOCK.STEEL_BLUE);
      if (x % 8 === 0) {
        store.set(x, uY + 2, zMin, BLOCK.LAMP_GLOW);
        store.set(x, uY + 2, zMax, BLOCK.LAMP_GLOW);
      }
    }
  }

  // Sweeping STEEL_BLUE / BRIDGE_CABLE suspension cables
  for (const cz of [zMin, zMax]) {
    let px = 334;
    let py = 56;
    for (let x = 335; x <= 370; x++) {
      const cy = Math.round(catenaryY(x, 334, 370, 56, 32));
      store.drawLine3D(px, py, cz, x, cy, cz, BLOCK.BRIDGE_CABLE, 1);
      px = x;
      py = cy;
      if (x % 3 === 0 && x > 335 && x < 369) {
        for (let y = 30; y < cy; y++) store.setIfAir(x, y, cz, BLOCK.BRIDGE_CABLE);
      }
    }
    // Side spans
    px = 310;
    py = 26;
    for (let x = 311; x <= 334; x++) {
      const t = (x - 310) / 24;
      const cy = Math.round(26 + 30 * Math.pow(t, 1.4));
      store.drawLine3D(px, py, cz, x, cy, cz, BLOCK.BRIDGE_CABLE, 1);
      px = x;
      py = cy;
    }
    px = 370;
    py = 56;
    for (let x = 371; x <= 396; x++) {
      const t = (396 - x) / 26;
      const cy = Math.round(26 + 30 * Math.pow(t, 1.4));
      store.drawLine3D(px, py, cz, x, cy, cz, BLOCK.BRIDGE_CABLE, 1);
      px = x;
      py = cy;
    }
  }

  // Under-deck DUMBO warm arch bounce light
  store.addLight({ x: 378, y: 24, z: zMid, r: 0.72, g: 0.85, b: 1.0, intensity: 1.3, radius: 18, flicker: 0.0 });
}

// ---------------------------------------------------------------------------
// 3. QUEENSBORO / WILLIAMSBURG CANTILEVER BRIDGE (z = 268..278, x = 310..396)
// ---------------------------------------------------------------------------
function buildQueensboroBridge(store) {
  const zMin = 268;
  const zMax = 278;
  const zMid = 273;
  const towerXs = [332, 372];

  store.fillBox(310, 15, zMin - 1, 396, 58, zMax + 1, BLOCK.AIR);

  // Granite piers & twin cantilever towers with Gothic pinnacles
  for (const tx of towerXs) {
    store.fillBox(tx - 2, 2, zMin - 1, tx + 2, 12, zMax + 1, BLOCK.CONCRETE_DARK);
    store.fillBox(tx - 2, 13, zMin - 1, tx + 2, 21, zMax + 1, BLOCK.GRANITE);
    for (const tz of [zMin, zMax]) {
      store.fillBox(tx - 1, 22, tz, tx + 1, 50, tz, BLOCK.STEEL_DARK);
      // Tapered pinnacle finial
      store.fillBox(tx, 51, tz, tx, 54, tz, BLOCK.STEEL_DARK);
      store.set(tx, 55, tz, BLOCK.GOLD_METAL);
      store.set(tx, 56, tz, BLOCK.NEON_GOLD);
    }
    // Portal cross girders
    for (const gy of [28, 35, 42, 48]) {
      store.fillBox(tx, gy, zMin, tx, gy, zMax, BLOCK.STEEL_DARK);
    }
    store.drawLine3D(tx, 29, zMin + 1, tx, 35, zMax - 1, BLOCK.STEEL_DARK, 1);
    store.drawLine3D(tx, 29, zMax - 1, tx, 35, zMin + 1, BLOCK.STEEL_DARK, 1);
    store.drawLine3D(tx, 43, zMin + 1, tx, 48, zMax - 1, BLOCK.STEEL_DARK, 1);
    store.drawLine3D(tx, 43, zMax - 1, tx, 48, zMin + 1, BLOCK.STEEL_DARK, 1);
    store.addLight({ x: tx, y: 50, z: zMid, r: 1.0, g: 0.78, b: 0.44, intensity: 1.4, radius: 18, flicker: 0.0 });
  }

  // Dramatic dipping-and-arching cantilever top chord profile
  const topChordY = (x) => {
    const d1 = Math.abs(x - 332);
    const d2 = Math.abs(x - 372);
    const d = Math.min(d1, d2);
    if (x >= 332 && x <= 372) {
      return Math.round(48 - 17 * Math.sin(((x - 332) / 40) * Math.PI));
    }
    return Math.round(Math.max(26, 48 - d * 0.95));
  };

  for (let x = 310; x <= 396; x++) {
    const dy =
      x >= 322 && x <= 384
        ? 22
        : x < 322
          ? Math.round(ROAD_Y + ((x - 310) / 12) * 9)
          : Math.round(ROAD_Y + ((396 - x) / 12) * 9);

    // Road deck
    store.fillBox(x, dy, zMin, x, dy, zMax, BLOCK.STEEL_DARK);
    for (let z = zMin + 1; z <= zMax - 1; z++) {
      store.set(x, dy, z, z === zMid ? BLOCK.ASPHALT_LINE_YELLOW : BLOCK.ASPHALT);
    }

    // Cantilevered steel truss walls
    const ty = Math.max(dy + 3, topChordY(x));
    for (const tz of [zMin, zMax]) {
      store.set(x, ty, tz, BLOCK.STEEL_DARK);
      if (x % 4 === 0) {
        store.fillBox(x, dy + 1, tz, x, ty - 1, tz, BLOCK.STEEL_DARK);
      }
      if (x % 4 === 0 && x + 4 <= 396) {
        const ny = Math.max(dy + 3, topChordY(x + 4));
        store.drawLine3D(x, dy + 1, tz, x + 4, ny - 1, tz, BLOCK.STEEL_DARK, 1);
        store.drawLine3D(x, ty - 1, tz, x + 4, dy + 1, tz, BLOCK.STEEL_DARK, 1);
      }
      // Top cross-bracing every 6 blocks
      if (x % 6 === 0 && ty >= 30 && tz === zMin) {
        store.fillBox(x, ty, zMin, x, ty, zMax, BLOCK.STEEL_DARK);
      }
      // Bridge lamps
      if (x % 8 === 0) {
        store.set(x, dy + 2, tz, BLOCK.LAMP_GLOW);
      }
    }
  }
}

// ---------------------------------------------------------------------------
// 4. DUMBO, BROOKLYN BRIDGE PARK & JANE'S CAROUSEL
// ---------------------------------------------------------------------------
function buildDumboAndPark(store, rng, aveRanges, stRanges) {
  // Brooklyn Bridge Park waterfront lawns (x=384..389, z=438..524, skipping bridge ramp)
  for (let z = 438; z <= 524; z++) {
    if (z >= 455 && z <= 473) continue; // Brooklyn Bridge landing
    if (z >= 415 && z <= 421) continue; // Washington St vista
    for (let x = 383; x <= 389; x++) {
      if (inRanges(x, aveRanges)) continue;
      if (x === 383) {
        store.set(x, GROUND_Y, z, BLOCK.WOOD_PLANKS);
      } else {
        store.set(x, GROUND_Y, z, rng() < 0.22 ? BLOCK.GRASS_FLOWER : BLOCK.GRASS);
      }
    }
  }
  // Park cherry, oak, and autumn trees framing the skyline
  const parkTrees = [
    [386, 480, BLOCK.CHERRY_LEAVES, 6],
    [387, 489, BLOCK.OAK_LEAVES, 6],
    [386, 502, BLOCK.AUTUMN_LEAVES_GOLD, 5],
    [387, 513, BLOCK.CHERRY_LEAVES, 6],
    [386, 440, BLOCK.OAK_LEAVES, 5],
    [386, 496, BLOCK.OAK_LEAVES, 5],
    [387, 521, BLOCK.AUTUMN_LEAVES_RED, 5],
  ];
  for (const [tx, tz, leaf, h] of parkTrees) {
    buildTree(store, tx, GROUND_Y + 1, tz, leaf, h, rng);
  }

  // Waterfront wooden piers jutting into East River
  const piers = [
    { z0: 486, z1: 493, x0: 371, x1: 384 },
    { z0: 516, z1: 521, x0: 373, x1: 384 },
  ];
  for (const p of piers) {
    store.fillBox(p.x0, GROUND_Y, p.z0, p.x1, GROUND_Y, p.z1, BLOCK.WOOD_PLANKS);
    for (let px = p.x0; px <= p.x1; px += 4) {
      store.fillBox(px, 4, p.z0, px, GROUND_Y - 1, p.z0, BLOCK.OAK_LOG);
      store.fillBox(px, 4, p.z1, px, GROUND_Y - 1, p.z1, BLOCK.OAK_LOG);
      store.set(px, GROUND_Y + 1, p.z0, BLOCK.STEEL_DARK);
      store.set(px, GROUND_Y + 1, p.z1, BLOCK.STEEL_DARK);
    }
    store.fillBox(p.x0, GROUND_Y + 1, p.z0, p.x0, GROUND_Y + 3, p.z0, BLOCK.STEEL_DARK);
    store.set(p.x0, GROUND_Y + 4, p.z0, BLOCK.LAMP_GLOW);
    store.fillBox(p.x0, GROUND_Y + 1, p.z1, p.x0, GROUND_Y + 3, p.z1, BLOCK.STEEL_DARK);
    store.set(p.x0, GROUND_Y + 4, p.z1, BLOCK.LAMP_GLOW);
    store.addLight({ x: p.x0 + 1, y: GROUND_Y + 4, z: Math.round((p.z0 + p.z1) / 2), r: 1.0, g: 0.78, b: 0.44, intensity: 1.2, radius: 14, flicker: 0.0 });
  }

  // JANE'S CAROUSEL — crystal GLASS_CLEAR pavilion right between the two bridges!
  const jx0 = 381;
  const jx1 = 389;
  const jz0 = 442;
  const jz1 = 450;
  // Support deck over waterfront edge
  store.fillBox(jx0, WATER_LEVEL + 1, jz0, jx1, GROUND_Y, jz1, BLOCK.GRANITE);
  for (let px of [jx0, jx1]) {
    for (let pz of [jz0, jz1]) {
      store.fillBox(px, 4, pz, px, GROUND_Y - 1, pz, BLOCK.CONCRETE_DARK);
    }
  }
  store.fillBox(jx0, GROUND_Y, jz0, jx1, GROUND_Y, jz1, BLOCK.WOOD_PLANKS);
  // Glass pavilion walls
  store.fillHollowBox(jx0, GROUND_Y + 1, jz0, jx1, GROUND_Y + 6, jz1, BLOCK.GLASS_CLEAR, BLOCK.WOOD_PLANKS, BLOCK.CONCRETE_LIGHT);
  // Crisp steel corner frames & fascia roof trim
  for (const cx of [jx0, jx1]) {
    for (const cz of [jz0, jz1]) {
      store.fillBox(cx, GROUND_Y + 1, cz, cx, GROUND_Y + 7, cz, BLOCK.STEEL_BRIGHT);
    }
  }
  store.fillBox(jx0, GROUND_Y + 7, jz0, jx1, GROUND_Y + 7, jz1, BLOCK.CONCRETE_LIGHT);
  // Warm golden glowing carousel inside!
  const jcx = Math.round((jx0 + jx1) / 2);
  const jcz = Math.round((jz0 + jz1) / 2);
  store.fillCylinder(jcx, GROUND_Y + 1, jcz, 2, 1, BLOCK.GOLD_METAL, false);
  store.fillBox(jcx, GROUND_Y + 2, jcz, jcx, GROUND_Y + 5, jcz, BLOCK.GOLD_METAL);
  store.fillCylinder(jcx, GROUND_Y + 4, jcz, 2, 1, BLOCK.RED_STAIRS, false);
  store.set(jcx - 2, GROUND_Y + 3, jcz, BLOCK.NEON_GOLD);
  store.set(jcx + 2, GROUND_Y + 3, jcz, BLOCK.NEON_GOLD);
  store.set(jcx, GROUND_Y + 3, jcz - 2, BLOCK.NEON_GOLD);
  store.set(jcx, GROUND_Y + 3, jcz + 2, BLOCK.NEON_GOLD);
  store.set(jcx, GROUND_Y + 5, jcz, BLOCK.LAMP_GLOW);
  store.set(jcx - 1, GROUND_Y + 5, jcz - 1, BLOCK.LAMP_GLOW);
  store.set(jcx + 1, GROUND_Y + 5, jcz + 1, BLOCK.LAMP_GLOW);
  store.addLight({ x: jcx, y: GROUND_Y + 4, z: jcz, r: 1.0, g: 0.78, b: 0.36, intensity: 2.4, radius: 18, flicker: 0.0 });
  store.landmarks.janesCarousel = { x: jcx, y: GROUND_Y + 3, z: jcz };

  // Iconic DUMBO red-brick warehouses flanking Washington St (z=416..420 left open!)
  // Keep eastern side of z=443..454 open so the `brooklyn-mugging` camera preset
  // ([414, 18.5, 449] -> [408, 16.5, 438]) has a crystal-clear unobstructed sightline!
  const warehouses = [
    { x0: 397, z0: 390, x1: 416, z1: 412, h: 17, wall: BLOCK.RED_BRICK, graffiti: true },
    { x0: 397, z0: 423, x1: 416, z1: 432, h: 18, wall: BLOCK.RED_BRICK, graffiti: true },
    { x0: 397, z0: 444, x1: 405, z1: 454, h: 16, wall: BLOCK.RED_BRICK, graffiti: false },
    { x0: 397, z0: 475, x1: 416, z1: 486, h: 15, wall: BLOCK.TERRACOTTA, graffiti: true },
  ];

  for (const w of warehouses) {
    // Keep out of roads & Washington St corridor
    const topY = GROUND_Y + w.h;
    store.fillHollowBox(w.x0, GROUND_Y + 1, w.z0, w.x1, topY, w.z1, w.wall, BLOCK.CONCRETE_DARK, BLOCK.CONCRETE_DARK);
    // Stone cornice & parapet
    store.fillBox(w.x0, topY, w.z0, w.x1, topY, w.z1, BLOCK.CONCRETE_DARK);
    store.fillBox(w.x0, topY + 1, w.z0, w.x1, topY + 1, w.z0, w.wall);
    store.fillBox(w.x0, topY + 1, w.z1, w.x1, topY + 1, w.z1, w.wall);
    store.fillBox(w.x0, topY + 1, w.z0, w.x0, topY + 1, w.z1, w.wall);
    store.fillBox(w.x1, topY + 1, w.z0, w.x1, topY + 1, w.z1, w.wall);

    // Arched industrial warehouse windows
    for (let y = GROUND_Y + 4; y <= topY - 2; y += 4) {
      for (let x = w.x0 + 2; x <= w.x1 - 2; x += 3) {
        const winN = rng() < 0.36 ? BLOCK.WINDOW_LIT_WARM : BLOCK.WINDOW_DARK;
        const winS = rng() < 0.36 ? BLOCK.WINDOW_LIT_WARM : BLOCK.WINDOW_DARK;
        store.fillBox(x, y, w.z0, x + 1, y + 1, w.z0, winN);
        store.fillBox(x, y, w.z1, x + 1, y + 1, w.z1, winS);
      }
      for (let z = w.z0 + 2; z <= w.z1 - 2; z += 3) {
        const winW = rng() < 0.36 ? BLOCK.WINDOW_LIT_WARM : BLOCK.WINDOW_DARK;
        const winE = rng() < 0.36 ? BLOCK.WINDOW_LIT_WARM : BLOCK.WINDOW_DARK;
        store.fillBox(w.x0, y, z, w.x0, y + 1, z + 1, winW);
        store.fillBox(w.x1, y, z, w.x1, y + 1, z + 1, winE);
      }
    }

    // Vibrant street-art graffiti panels on lower warehouse flanks
    if (w.graffiti) {
      for (let z = w.z0 + 2; z <= Math.min(w.z1 - 2, w.z0 + 6); z++) {
        store.set(w.x0, GROUND_Y + 2, z, rng() < 0.5 ? BLOCK.GRAFFITI_1 : BLOCK.GRAFFITI_2);
        store.set(w.x0, GROUND_Y + 3, z, rng() < 0.5 ? BLOCK.GRAFFITI_2 : BLOCK.GRAFFITI_1);
      }
    }

    // Classic rooftop wooden water tower + HVAC box
    buildWaterTower(store, w.x0 + 4, topY + 1, w.z0 + 4, rng);
    store.fillBox(w.x1 - 5, topY + 1, w.z1 - 4, w.x1 - 2, topY + 2, w.z1 - 2, BLOCK.CONCRETE_LIGHT);
  }

  // Ensure DUMBO Washington St cobblestone corridor (z=416..420, x=384..417) is wide open!
  store.fillBox(384, GROUND_Y + 1, 416, 417, 45, 420, BLOCK.AIR);
  for (let x = 384; x <= 417; x++) {
    for (let z = 416; z <= 420; z++) {
      store.set(x, GROUND_Y, z, BLOCK.COBBLESTONE);
    }
  }
  store.landmarks.dumboFrame = { x: 406, y: GROUND_Y + 2, z: 418 };

  // Also ensure any remaining DUMBO area doesn't get filled on roads
  void stRanges;
}

// ---------------------------------------------------------------------------
// 5. ELEVATED BROOKLYN SUBWAY TRESTLE (x = 418..423, z = 120..540)
// ---------------------------------------------------------------------------
function buildElevatedSubwayTrestle(store) {
  const x0 = 418;
  const x1 = 423;
  const trackY = 23; // Train sits at x=420.5, y=25.0 (y=24..28 100% open!)

  for (let z = 120; z <= 540; z++) {
    // Support bents every 14 blocks (keep under-el street clear!)
    if (z % 14 === 0) {
      store.fillBox(x0, GROUND_Y, z, x0, trackY - 1, z, BLOCK.STEEL_DARK);
      store.fillBox(x1, GROUND_Y, z, x1, trackY - 1, z, BLOCK.STEEL_DARK);
      // Horizontal cross-girder under deck
      store.fillBox(x0, trackY - 1, z, x1, trackY - 1, z, BLOCK.STEEL_DARK);
      // Diagonal knee braces
      store.set(x0 + 1, trackY - 2, z, BLOCK.STEEL_DARK);
      store.set(x1 - 1, trackY - 2, z, BLOCK.STEEL_DARK);
    }

    // Continuous outer steel I-beam girders
    store.set(x0, trackY - 1, z, BLOCK.STEEL_DARK);
    store.set(x1, trackY - 1, z, BLOCK.STEEL_DARK);
    store.set(x0, trackY, z, BLOCK.STEEL_DARK);
    store.set(x1, trackY, z, BLOCK.STEEL_DARK);

    // Rail bed & twin silver rails (leaving y=24..28 completely clear for train!)
    store.fillBox(x0 + 1, trackY, z, x1 - 1, trackY, z, BLOCK.CONCRETE_DARK);
    if (z % 2 === 0) {
      store.set(420, trackY, z, BLOCK.WOOD_PLANKS);
      store.set(421, trackY, z, BLOCK.WOOD_PLANKS);
    }
    store.set(419, trackY, z, BLOCK.STEEL_BRIGHT);
    store.set(422, trackY, z, BLOCK.STEEL_BRIGHT);

    // Side safety catwalk railing posts
    if (z % 4 === 0) {
      store.set(x0, trackY + 1, z, BLOCK.STEEL_DARK);
      store.set(x1, trackY + 1, z, BLOCK.STEEL_DARK);
    }
  }

  // Two Elevated Subway Station Platforms (flanking the track outside x=418..423!)
  const stations = [
    { z0: 330, z1: 344 },
    { z0: 472, z1: 486 },
  ];
  for (const s of stations) {
    for (const sideX of [417, 424]) {
      store.fillBox(sideX, trackY + 1, s.z0, sideX, trackY + 1, s.z1, BLOCK.CONCRETE_LIGHT);
      store.fillBox(sideX, trackY + 5, s.z0, sideX, trackY + 5, s.z1, BLOCK.STEEL_DARK);
      for (let z = s.z0; z <= s.z1; z += 4) {
        store.fillBox(sideX, trackY + 2, z, sideX, trackY + 4, z, BLOCK.STEEL_DARK);
        store.set(sideX, trackY + 4, z + 1 <= s.z1 ? z + 1 : z, BLOCK.LAMP_GLOW);
      }
      store.set(sideX, trackY + 3, Math.round((s.z0 + s.z1) / 2), BLOCK.NEON_GREEN);
    }
    store.addLight({
      x: 420.5,
      y: trackY + 4,
      z: Math.round((s.z0 + s.z1) / 2),
      r: 1.0,
      g: 0.88,
      b: 0.62,
      intensity: 1.5,
      radius: 16,
      flicker: 0.0,
    });
  }
}

// ---------------------------------------------------------------------------
// 6. BROOKLYN STREETBALL BASKETBALL COURT (x = 397..416, z = 200..226)
// ---------------------------------------------------------------------------
function buildStreetballCourt(store) {
  const x0 = 397;
  const x1 = 416;
  const z0 = 200;
  const z1 = 226;
  const cx = 406;
  const cz = 213;

  // Clear air
  store.fillBox(x0, GROUND_Y + 1, z0, x1, GROUND_Y + 10, z1, BLOCK.AIR);

  // Outer COURT_BLUE apron + inner COURT_RED playing surface
  for (let x = x0; x <= x1; x++) {
    for (let z = z0; z <= z1; z++) {
      const inner = x >= x0 + 2 && x <= x1 - 2 && z >= z0 + 2 && z <= z1 - 2;
      let mat = inner ? BLOCK.COURT_RED : BLOCK.COURT_BLUE;
      // Crisp white court boundary lines & half-court line
      if (
        inner &&
        (x === x0 + 2 || x === x1 - 2 || z === z0 + 2 || z === z1 - 2 || z === cz)
      ) {
        mat = BLOCK.ASPHALT_LINE_WHITE;
      }
      // Paint keys (blue)
      if (Math.abs(x - cx) <= 2 && (z <= z0 + 7 || z >= z1 - 7) && z >= z0 + 2 && z <= z1 - 2) {
        mat = Math.abs(x - cx) === 2 || z === z0 + 7 || z === z1 - 7 ? BLOCK.ASPHALT_LINE_WHITE : BLOCK.COURT_BLUE;
      }
      // Center circle
      const d2 = (x - cx) * (x - cx) + (z - cz) * (z - cz);
      if (d2 >= 7 && d2 <= 11) {
        mat = BLOCK.ASPHALT_LINE_WHITE;
      }
      store.set(x, GROUND_Y, z, mat);
    }
  }

  // Twin steel basketball hoops at north & south baselines
  for (const hz of [z0 + 2, z1 - 2]) {
    const dir = hz < cz ? 1 : -1;
    store.fillBox(cx, GROUND_Y + 1, hz - dir, cx, GROUND_Y + 5, hz - dir, BLOCK.STEEL_DARK);
    store.fillBox(cx - 1, GROUND_Y + 4, hz, cx + 1, GROUND_Y + 5, hz, BLOCK.CONCRETE_LIGHT);
    store.set(cx, GROUND_Y + 3, hz + dir, BLOCK.NEON_RED);
  }

  // Chain-link fence perimeter posts + corner floodlights
  for (let x = x0; x <= x1; x++) {
    if (x === x0 || x === x1 || (x - x0) % 4 === 0) {
      store.fillBox(x, GROUND_Y + 1, z0, x, GROUND_Y + 3, z0, BLOCK.STEEL_DARK);
      store.fillBox(x, GROUND_Y + 1, z1, x, GROUND_Y + 3, z1, BLOCK.STEEL_DARK);
    } else {
      store.set(x, GROUND_Y + 3, z0, BLOCK.STEEL_DARK);
      store.set(x, GROUND_Y + 3, z1, BLOCK.STEEL_DARK);
    }
  }
  for (let z = z0; z <= z1; z++) {
    if ((z - z0) % 4 === 0) {
      store.fillBox(x0, GROUND_Y + 1, z, x0, GROUND_Y + 3, z, BLOCK.STEEL_DARK);
      store.fillBox(x1, GROUND_Y + 1, z, x1, GROUND_Y + 3, z, BLOCK.STEEL_DARK);
    } else {
      store.set(x0, GROUND_Y + 3, z, BLOCK.STEEL_DARK);
      store.set(x1, GROUND_Y + 3, z, BLOCK.STEEL_DARK);
    }
  }
  // Corner light poles
  for (const [lx, lz] of [
    [x0, z0],
    [x1, z1],
  ]) {
    store.fillBox(lx, GROUND_Y + 1, lz, lx, GROUND_Y + 7, lz, BLOCK.STEEL_DARK);
    store.set(lx, GROUND_Y + 8, lz, BLOCK.LAMP_GLOW);
    store.addLight({ x: lx, y: GROUND_Y + 8, z: lz, r: 1.0, g: 0.9, b: 0.72, intensity: 1.4, radius: 18, flicker: 0.0 });
  }
  store.landmarks.brooklynCourt = { x: cx, y: GROUND_Y + 1, z: cz };
}

// ---------------------------------------------------------------------------
// 7. GRITTY BROOKLYN MUGGING ALLEYS & GLOWING CORNER BODEGAS
// ---------------------------------------------------------------------------
function buildMuggingAlleyAndBodega(store, spot, idx, rng) {
  const { x: sx, z: sz, id } = getSpotCoords(spot);
  const isEastSide = sx >= 425;
  const isDumboHero = id === 'bk-dumbo-alley' || (Math.abs(sx - 408) <= 3 && Math.abs(sz - 438) <= 3);

  // Carve wide open brick alley centered on spot (keep y=15..24 completely clear!)
  const ax0 = isEastSide ? 426 : 398;
  const ax1 = isEastSide ? 442 : 416;
  const az0 = Math.max(20, sz - 4);
  const az1 = Math.min(548, isDumboHero ? sz + 14 : sz + 4); // Clear brooklyn-mugging camera sightline!

  // Clear alley interior so crowds.js can stage animated muggers, victims & dollar bills cleanly!
  store.fillBox(ax0, GROUND_Y + 1, az0, ax1, GROUND_Y + 10, az1, BLOCK.AIR);

  // Gritty cobblestone / damp asphalt alley floor at GROUND_Y = 14 (pedestrians stand at 15.0!)
  for (let x = ax0; x <= ax1; x++) {
    for (let z = az0; z <= Math.min(548, sz + 4); z++) {
      store.set(x, GROUND_Y, z, rng() < 0.68 ? BLOCK.COBBLESTONE : BLOCK.ASPHALT);
    }
  }

  // Flanking tall brick / brownstone tenement walls (never blocking brooklyn-mugging camera!)
  const wallH = 14 + (idx % 3) * 2;
  const matN = idx % 2 === 0 ? BLOCK.RED_BRICK : BLOCK.BROWNSTONE;
  const matS = idx % 2 === 0 ? BLOCK.BROWNSTONE : BLOCK.RED_BRICK;

  // North alley building facade (always framed behind the action!)
  if (az0 - 4 >= 20) {
    store.fillHollowBox(ax0, GROUND_Y + 1, az0 - 4, ax1, GROUND_Y + wallH, az0 - 1, matN, BLOCK.CONCRETE_DARK, BLOCK.CONCRETE_DARK);
    for (let y = GROUND_Y + 5; y <= GROUND_Y + wallH - 2; y += 4) {
      for (let x = ax0 + 2; x <= ax1 - 2; x += 3) {
        store.set(x, y, az0 - 1, rng() < 0.42 ? BLOCK.WINDOW_LIT_WARM : BLOCK.WINDOW_DARK);
      }
    }
    buildFireEscape(store, ax0 + 2, az0 - 1, GROUND_Y + 1, GROUND_Y + wallH, 0, 1, 3);
    // Vibrant spray-paint graffiti on brick alley wall
    for (let x = ax0 + 2; x <= Math.min(ax1 - 2, ax0 + 7); x++) {
      store.set(x, GROUND_Y + 2, az0 - 1, rng() < 0.5 ? BLOCK.GRAFFITI_1 : BLOCK.GRAFFITI_2);
      store.set(x, GROUND_Y + 3, az0 - 1, rng() < 0.5 ? BLOCK.GRAFFITI_2 : BLOCK.GRAFFITI_1);
    }
  }

  // South alley building facade (skip for DUMBO hero spot so camera at [414,18.5,449] sees straight in!)
  if (!isDumboHero && sz + 8 <= 548) {
    store.fillHollowBox(ax0, GROUND_Y + 1, sz + 5, ax1, GROUND_Y + wallH - 1, sz + 8, matS, BLOCK.CONCRETE_DARK, BLOCK.CONCRETE_DARK);
    for (let y = GROUND_Y + 5; y <= GROUND_Y + wallH - 3; y += 4) {
      for (let x = ax0 + 2; x <= ax1 - 2; x += 3) {
        store.set(x, y, sz + 5, rng() < 0.35 ? BLOCK.WINDOW_LIT_WARM : BLOCK.WINDOW_DARK);
      }
    }
    buildFireEscape(store, ax1 - 5, sz + 5, GROUND_Y + 1, GROUND_Y + wallH - 1, 0, -1, 3);
    for (let x = ax1 - 6; x <= ax1 - 2; x++) {
      store.set(x, GROUND_Y + 2, sz + 5, rng() < 0.5 ? BLOCK.GRAFFITI_2 : BLOCK.GRAFFITI_1);
    }
  }

  // Dark-green steel dumpsters tucked neatly against north wall (leaves center wide open!)
  const dx = Math.min(ax1 - 2, sx + 2);
  const dz = az0;
  store.fillBox(dx, GROUND_Y + 1, dz, dx + 1, GROUND_Y + 2, dz, BLOCK.DUMPSTER_GREEN);
  store.fillBox(dx, GROUND_Y + 3, dz, dx + 1, GROUND_Y + 3, dz, BLOCK.CONCRETE_DARK);
  // Trash crate
  store.set(Math.max(ax0, sx - 3), GROUND_Y + 1, dz, BLOCK.WOOD_PLANKS);

  // Flickering warm sodium alley streetlamp + dynamic light!
  // For bk-dumbo-alley, offset lamp to the right side behind the dumpster so it frames
  // the mugger/victim silhouette instead of visually bisecting raised hands & flying cash!
  const lampX = isDumboHero ? Math.min(ax1 - 1, sx + 5) : Math.max(ax0 + 1, sx - 2);
  const lampZ = isDumboHero ? az0 : az0 + 1;
  store.fillBox(lampX, GROUND_Y + 1, lampZ, lampX, GROUND_Y + 5, lampZ, BLOCK.STEEL_DARK);
  store.set(lampX, GROUND_Y + 6, lampZ, BLOCK.LAMP_GLOW);
  store.addLight({
    x: lampX,
    y: GROUND_Y + 6,
    z: lampZ,
    r: 1.0,
    g: 0.65,
    b: 0.25,
    intensity: 2.2,
    radius: 16,
    flicker: 0.45,
  });

  // Glowing corner BROOKLYN BODEGA / 24HR DELI right at the alley entrance!
  const bx0 = isEastSide ? 426 : 398;
  const bz0 = az0 - 4;
  if (bz0 >= 22) {
    // Storefront awning (green/red striped NYC bodega!) facing the main street
    const frontX = bx0 - 1;
    for (let z = bz0; z <= az0 - 1; z++) {
      const awning = z % 2 === 0 ? BLOCK.AWNING_GREEN : BLOCK.AWNING_RED;
      store.set(frontX, GROUND_Y + 4, z, awning);
      store.set(bx0, GROUND_Y + 2, z, BLOCK.WINDOW_LIT_WARM);
      store.set(bx0, GROUND_Y + 3, z, BLOCK.WINDOW_LIT_WARM);
      store.set(bx0, GROUND_Y + 5, z, z % 2 === 0 ? BLOCK.NEON_RED : BLOCK.NEON_GOLD);
    }
    // Also put glowing bodega neon facing INTO the alley for DUMBO hero shot!
    if (isDumboHero) {
      for (let x = bx0 + 1; x <= bx0 + 5; x++) {
        store.set(x, GROUND_Y + 4, az0, x % 2 === 0 ? BLOCK.AWNING_GREEN : BLOCK.AWNING_RED);
        store.set(x, GROUND_Y + 5, az0 - 1, x % 2 === 0 ? BLOCK.NEON_RED : BLOCK.NEON_GOLD);
        store.set(x, GROUND_Y + 2, az0 - 1, BLOCK.WINDOW_LIT_WARM);
      }
    }
    store.addLight({
      x: isDumboHero ? bx0 + 3 : frontX,
      y: GROUND_Y + 4,
      z: isDumboHero ? az0 + 1 : bz0 + 2,
      r: idx % 2 === 0 ? 0.28 : 1.0,
      g: idx % 2 === 0 ? 1.0 : 0.34,
      b: idx % 2 === 0 ? 0.45 : 0.26,
      intensity: 1.8,
      radius: 14,
      flicker: idx % 3 === 1 ? 0.25 : 0.0,
    });
  }
}

// ---------------------------------------------------------------------------
// 8. BROOKLYN HEIGHTS BROWNSTONES & WILLIAMSBURG LOFTS
// ---------------------------------------------------------------------------
function buildBrownstoneRowhouse(store, x0, z0, x1, z1, h, mat, faceDir, rng) {
  const topY = GROUND_Y + h;
  store.fillHollowBox(x0, GROUND_Y + 1, z0, x1, topY, z1, mat, BLOCK.CONCRETE_DARK, BLOCK.CONCRETE_DARK);

  // Decorative projecting stone cornice
  const cornice = mat === BLOCK.BROWNSTONE ? BLOCK.LIMESTONE : BLOCK.SANDSTONE;
  store.fillBox(x0, topY, z0, x1, topY, z1, cornice);
  store.fillBox(x0, topY + 1, z0, x1, topY + 1, z1, mat);

  // Windows & raised front stone stoop
  if (faceDir === 'W' || faceDir === 'E') {
    const fx = faceDir === 'W' ? x0 : x1;
    const ox = faceDir === 'W' ? -1 : 1;
    // Raised 3-step stone stoop
    const doorZ = Math.round((z0 + z1) / 2);
    store.set(fx, GROUND_Y + 2, doorZ, BLOCK.WOOD_PLANKS);
    store.set(fx, GROUND_Y + 3, doorZ, BLOCK.WINDOW_LIT_WARM);
    if (fx + ox >= 384 && fx + ox <= 446) {
      store.set(fx + ox, GROUND_Y + 1, doorZ, BLOCK.GRANITE);
      store.set(fx + ox, GROUND_Y + 2, doorZ, BLOCK.GRANITE);
    }
    if (fx + ox * 2 >= 384 && fx + ox * 2 <= 446) {
      store.set(fx + ox * 2, GROUND_Y + 1, doorZ, BLOCK.GRANITE);
    }
    // Parlor & upper story windows
    for (let y = GROUND_Y + 5; y <= topY - 2; y += 3) {
      for (let z = z0 + 1; z <= z1 - 1; z += 2) {
        const w = rng() < 0.38 ? BLOCK.WINDOW_LIT_WARM : BLOCK.WINDOW_DARK;
        store.set(fx, y, z, w);
        store.set(fx, y + 1, z, w);
      }
    }
  } else {
    const fz = faceDir === 'N' ? z0 : z1;
    const oz = faceDir === 'N' ? -1 : 1;
    const doorX = Math.round((x0 + x1) / 2);
    store.set(doorX, GROUND_Y + 2, fz, BLOCK.WOOD_PLANKS);
    store.set(doorX, GROUND_Y + 3, fz, BLOCK.WINDOW_LIT_WARM);
    store.set(doorX, GROUND_Y + 1, fz + oz, BLOCK.GRANITE);
    store.set(doorX, GROUND_Y + 2, fz + oz, BLOCK.GRANITE);
    for (let y = GROUND_Y + 5; y <= topY - 2; y += 3) {
      for (let x = x0 + 1; x <= x1 - 1; x += 2) {
        const w = rng() < 0.38 ? BLOCK.WINDOW_LIT_WARM : BLOCK.WINDOW_DARK;
        store.set(x, y, fz, w);
        store.set(x, y + 1, fz, w);
      }
    }
  }
}

function buildWaterfrontCrane(store, x, z) {
  // Tall gantry crane towering over Williamsburg waterfront
  store.fillBox(x, GROUND_Y + 1, z, x, GROUND_Y + 16, z, BLOCK.TERRACOTTA);
  store.fillBox(x, GROUND_Y + 1, z + 3, x, GROUND_Y + 16, z + 3, BLOCK.TERRACOTTA);
  store.fillBox(x, GROUND_Y + 10, z, x, GROUND_Y + 10, z + 3, BLOCK.STEEL_DARK);
  store.fillBox(x, GROUND_Y + 16, z - 2, x, GROUND_Y + 16, z + 5, BLOCK.TERRACOTTA);
  // Boom arm angling out over East River
  store.drawLine3D(x, GROUND_Y + 16, z + 1, x - 9, GROUND_Y + 21, z + 1, BLOCK.STEEL_DARK, 1);
  store.drawLine3D(x, GROUND_Y + 16, z + 2, x - 9, GROUND_Y + 21, z + 2, BLOCK.STEEL_DARK, 1);
  store.drawLine3D(x - 9, GROUND_Y + 21, z + 1, x - 9, GROUND_Y + 12, z + 1, BLOCK.BRIDGE_CABLE, 1);
  store.set(x, GROUND_Y + 17, z + 1, BLOCK.NEON_RED);
}

function buildDistrictBuildings(store, rng, aveRanges, stRanges, alleyBoxes) {
  const isReserved = (x0, z0, x1, z1) => {
    // Keep away from roads
    for (let x = x0; x <= x1; x++) {
      if (inRanges(x, aveRanges, 0)) return true;
    }
    for (let z = z0; z <= z1; z++) {
      if (inRanges(z, stRanges, 0)) return true;
    }
    // Keep clear of bridges
    if (z1 >= 455 && z0 <= 473 && x0 <= 400) return true; // Brooklyn Bridge
    if (z1 >= 412 && z0 <= 424 && x0 <= 417) return true; // Manhattan Bridge / Washington St
    if (z1 >= 267 && z0 <= 279 && x0 <= 400) return true; // Queensboro Bridge
    // Keep clear of DUMBO park & core warehouses
    if (x0 <= 390 && z1 >= 438 && z0 <= 525) return true;
    if (x1 <= 417 && z0 >= 389 && z1 <= 488) return true;
    // Keep clear of Basketball Court
    if (x1 >= 396 && x0 <= 417 && z1 >= 199 && z0 <= 227) return true;
    // Keep clear of carved mugging alleys & flanking facades
    for (const ab of alleyBoxes) {
      if (x1 >= ab.x0 && x0 <= ab.x1 && z1 >= ab.z0 && z0 <= ab.z1) return true;
    }
    return false;
  };

  // Brooklyn Heights brownstone bands + Williamsburg lofts across x=397..416 and x=425..444
  const xBands = [
    { x0: 397, x1: 405, face: 'W' },
    { x0: 408, x1: 416, face: 'E' },
    { x0: 425, x1: 433, face: 'W' },
    { x0: 436, x1: 444, face: 'E' },
  ];

  const rowMats = [BLOCK.BROWNSTONE, BLOCK.RED_BRICK, BLOCK.TERRACOTTA];
  const loftMats = [BLOCK.RED_BRICK, BLOCK.TERRACOTTA, BLOCK.CONCRETE_LIGHT, BLOCK.CONCRETE_DARK];

  for (const band of xBands) {
    let z = 24;
    while (z < 546) {
      const isWilliamsburg = z < 265;
      const depth = isWilliamsburg ? 10 + Math.floor(rng() * 7) : 5 + Math.floor(rng() * 3);
      const z1 = Math.min(548, z + depth - 1);

      if (!isReserved(band.x0, z, band.x1, z1)) {
        if (isWilliamsburg) {
          const h = 11 + Math.floor(rng() * 12);
          const mat = loftMats[Math.floor(rng() * loftMats.length)];
          const topY = GROUND_Y + h;
          store.fillHollowBox(band.x0, GROUND_Y + 1, z, band.x1, topY, z1, mat, BLOCK.CONCRETE_DARK, BLOCK.CONCRETE_DARK);
          store.fillBox(band.x0, topY, z, band.x1, topY, z1, BLOCK.CONCRETE_DARK);
          // Factory windows
          for (let y = GROUND_Y + 4; y <= topY - 2; y += 3) {
            for (let dz = z + 1; dz <= z1 - 1; dz += 2) {
              store.set(band.x0, y, dz, rng() < 0.34 ? BLOCK.WINDOW_LIT_WARM : BLOCK.WINDOW_DARK);
              store.set(band.x1, y, dz, rng() < 0.34 ? BLOCK.WINDOW_LIT_WARM : BLOCK.WINDOW_DARK);
            }
          }
          // Ground floor corner cafe awning & graffiti
          if (rng() < 0.35) {
            const awn = rng() < 0.5 ? BLOCK.AWNING_RED : BLOCK.AWNING_GREEN;
            const ax = band.face === 'W' ? band.x0 - 1 : band.x1 + 1;
            for (let dz = z + 1; dz <= Math.min(z1 - 1, z + 4); dz++) {
              store.set(ax, GROUND_Y + 3, dz, awn);
            }
          }
          if (rng() < 0.28) {
            store.set(band.x0, GROUND_Y + 2, z + 2, rng() < 0.5 ? BLOCK.GRAFFITI_1 : BLOCK.GRAFFITI_2);
          }
          if (h >= 16 && rng() < 0.4) {
            buildWaterTower(store, Math.round((band.x0 + band.x1) / 2), topY + 1, Math.round((z + z1) / 2), rng);
          }
        } else {
          // Authentic Brooklyn Heights Brownstone rowhouse!
          const h = 12 + Math.floor(rng() * 5);
          const mat = rowMats[Math.floor(rng() * rowMats.length)];
          buildBrownstoneRowhouse(store, band.x0, z, band.x1, z1, h, mat, band.face, rng);
          if (rng() < 0.32) {
            buildFireEscape(
              store,
              band.face === 'W' ? band.x0 : band.x1,
              z + 1,
              GROUND_Y + 1,
              GROUND_Y + h,
              band.face === 'W' ? -1 : 1,
              0,
              Math.min(3, depth - 1)
            );
          }
          // Occasional backyard tree
          if (band.face === 'W' && rng() < 0.25) {
            buildTree(store, band.x1 + 1, GROUND_Y + 1, z + 2, rng() < 0.3 ? BLOCK.CHERRY_LEAVES : BLOCK.OAK_LEAVES, 5, rng);
          }
        }
        z += depth + 1;
      } else {
        z += 2;
      }
    }
  }

  // Waterfront industrial cranes in Williamsburg
  buildWaterfrontCrane(store, 386, 100);
  buildWaterfrontCrane(store, 386, 165);
}

// ---------------------------------------------------------------------------
// PUBLIC ENTRY POINT
// ---------------------------------------------------------------------------
export function buildBrooklynAndBridges(store) {
  const rng = mulberry32(0xb200c11a);
  const aveRanges = (BROOKLYN_ROADS?.avenues ?? [
    [390, 395],
    [418, 423],
  ]).map(normRange);
  const stRanges = (BROOKLYN_ROADS?.streets ?? [
    [64, 68],
    [128, 132],
    [192, 196],
    [256, 260],
    [270, 275],
    [320, 324],
    [352, 356],
    [384, 388],
    [416, 420],
    [462, 466],
    [496, 500],
    [528, 532],
  ]).map(normRange);

  // Reserve alley footprints BEFORE filling rowhouses/lofts so alleys stay crystal clear
  const spots = Array.isArray(BROOKLYN_MUGGING_SPOTS) && BROOKLYN_MUGGING_SPOTS.length > 0
    ? BROOKLYN_MUGGING_SPOTS
    : [
        { x: 406, z: 338 },
        { x: 406, z: 372 },
        { x: 404, z: 438 },
        { x: 426, z: 484 },
        { x: 408, z: 512 },
        { x: 408, z: 298 },
      ];

  const alleyBoxes = spots.map((s) => {
    const { x, z, id } = getSpotCoords(s);
    const isEastSide = x >= 425;
    const isDumboHero = id === 'bk-dumbo-alley' || (Math.abs(x - 408) <= 3 && Math.abs(z - 438) <= 3);
    return {
      x0: isEastSide ? 425 : 397,
      x1: isEastSide ? 444 : 417,
      z0: Math.max(20, z - 9),
      z1: Math.min(548, isDumboHero ? z + 15 : z + 9),
    };
  });

  // 1. Iconic East River Bridges
  buildBrooklynBridge(store, rng);
  buildManhattanBridge(store);
  buildQueensboroBridge(store);

  // 2. DUMBO, Brooklyn Bridge Park & Jane's Carousel
  buildDumboAndPark(store, rng, aveRanges, stRanges);

  // 3. Brooklyn Streetball Court
  buildStreetballCourt(store);

  // 4. Elevated Brooklyn Subway Trestle
  buildElevatedSubwayTrestle(store);

  // 5. Brooklyn Heights Brownstones & Williamsburg Industrial Lofts
  buildDistrictBuildings(store, rng, aveRanges, stRanges, alleyBoxes);

  // 6. Gritty Brooklyn Mugging Alleys & Glowing Corner Bodegas (carved last for guaranteed openness!)
  spots.forEach((spot, idx) => buildMuggingAlleyAndBodega(store, spot, idx, rng));

  // Record landmarks for HUD pins & verification
  store.landmarks = store.landmarks || {};
  store.landmarks.brooklynBridge = { x: 351, y: 29, z: 464 };
  store.landmarks.manhattanBridge = { x: 352, y: 32, z: 418 };
  store.landmarks.queensboroBridge = { x: 352, y: 26, z: 273 };
  store.landmarks.muggingHero = getSpotCoords(spots[0]);
}
