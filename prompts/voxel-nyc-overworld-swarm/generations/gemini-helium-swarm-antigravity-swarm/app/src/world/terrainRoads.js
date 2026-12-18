import {
  WORLD_X,
  WORLD_Y,
  WORLD_Z,
  WORLD_MIN_X,
  WORLD_MIN_Z,
  GRID_X,
  GRID_CHUNKS_X,
  WATER_LEVEL,
  ROAD_Y,
  GROUND_Y,
  BLOCK,
  AVENUES,
  STREETS,
  BROOKLYN_ROADS,
} from '../core/contracts.js';

const CENTRAL_PARK = { x0: 128, x1: 255, z0: 25, z1: 223 };
const LIBERTY_CX = 32;
const LIBERTY_CZ = 532;
const LIBERTY_RADIUS = 14.2;

// Exact integer index for expanded Y-innermost VoxelStore layout:
// ((z - WORLD_MIN_Z) * GRID_X + (x - WORLD_MIN_X)) * WORLD_Y + y
function colBase(x, z) {
  return ((z - WORLD_MIN_Z) * GRID_X + (x - WORLD_MIN_X)) * WORLD_Y;
}

function fastHash2D(x, z) {
  let n = Math.imul(x, 374761393) + Math.imul(z, 668265263);
  n = Math.imul(n ^ (n >>> 13), 1274126177);
  return ((n ^ (n >>> 16)) >>> 0) / 4294967295;
}

function clamp(v, lo, hi) {
  return v < lo ? lo : v > hi ? hi : v;
}

// Manhattan island horizontal span [xMin, xMax] inclusive at a given z, or null if open harbor.
function getManhattanSpan(z) {
  if (z < 0 || z > 556) return null;
  if (z <= 495) return [64, 319];
  // Graceful superellipse taper into Battery Park tip (~130..250 at z=554)
  // Keeps Staten Island Ferry (x=216..248, z=534..548) and 540..544 St solidly on land.
  const t = clamp((z - 495) / 60, 0, 1);
  const k = Math.pow(t, 2.2);
  let xMin = Math.round(64 + 66 * k);
  let xMax = Math.round(319 - 69 * k);
  if (z === 555) {
    xMin = 138;
    xMax = 242;
  } else if (z === 556) {
    xMin = 152;
    xMax = 228;
  }
  return xMin <= xMax ? [xMin, xMax] : null;
}

// Brooklyn western shoreline xMin at a given z (always <= 388 so Ave 390..395 stays inland).
function getBrooklynMinX(z) {
  if (z < 0 || z > 560) return WORLD_X;
  const wave =
    Math.sin(z * 0.017) * 1.4 +
    Math.sin(z * 0.043 + 1.1) * 0.8 +
    Math.cos(z * 0.009) * 0.6;
  let xMin = 384 + Math.round(wave);
  // Keep Brooklyn Heights Promenade edge crisp and straight along z=478..540
  if (z >= 478 && z <= 540) {
    xMin = 384;
  }
  // Gentle rounding at southern harbor edge
  if (z > 548) {
    const t = (z - 548) / 12;
    xMin += Math.round(t * t * 6);
  }
  return clamp(xMin, 382, 388);
}

// Slightly organic Liberty Island radius at angle (cx=32, cz=532)
function getLibertyRadiusAt(dx, dz) {
  const angle = Math.atan2(dz, dx);
  return (
    LIBERTY_RADIUS +
    Math.sin(angle * 3.0 + 0.5) * 0.65 +
    Math.cos(angle * 5.0 - 0.8) * 0.45
  );
}

// Helper to normalize road definitions from contracts.js regardless of minor key variations
function getRange(entry) {
  if (Array.isArray(entry)) {
    return { start: entry[0], end: entry[1], skipPark: false, name: '' };
  }
  const start = entry.start ?? entry.x0 ?? entry.z0 ?? entry.min ?? 0;
  const end = entry.end ?? entry.x1 ?? entry.z1 ?? entry.max ?? start;
  return {
    start,
    end,
    skipPark: Boolean(entry.skipPark),
    name: entry.name || '',
  };
}

function isInManhattan(x, z, manhattanMin, manhattanMax) {
  const mn = manhattanMin[z];
  return mn >= 0 && x >= mn && x <= manhattanMax[z];
}

function isInCentralPark(x, z) {
  return (
    x >= CENTRAL_PARK.x0 &&
    x <= CENTRAL_PARK.x1 &&
    z >= CENTRAL_PARK.z0 &&
    z <= CENTRAL_PARK.z1
  );
}

function setFast(blocks, x, y, z, id) {
  if (x < 0 || x >= WORLD_X || y < 0 || y >= WORLD_Y || z < 0 || z >= WORLD_Z) return;
  blocks[((z - WORLD_MIN_Z) * GRID_X + (x - WORLD_MIN_X)) * WORLD_Y + y] = id;
}

function getFast(blocks, x, y, z) {
  if (x < 0 || x >= WORLD_X || y < 0 || y >= WORLD_Y || z < 0 || z >= WORLD_Z) return 0;
  return blocks[((z - WORLD_MIN_Z) * GRID_X + (x - WORLD_MIN_X)) * WORLD_Y + y];
}

function buildWoodenPier(store, blocks, x0, x1, z0, z1, isWestFacing) {
  const minX = Math.min(x0, x1);
  const maxX = Math.max(x0, x1);
  const minZ = Math.min(z0, z1);
  const maxZ = Math.max(z0, z1);

  for (let z = minZ; z <= maxZ; z++) {
    for (let x = minX; x <= maxX; x++) {
      // Deck planks at y = ROAD_Y (13), clear above
      setFast(blocks, x, ROAD_Y, z, BLOCK.WOOD_PLANKS);
      setFast(blocks, x, GROUND_Y, z, BLOCK.AIR);

      // Edge stringer trim & low bollards on outer corners
      const isEdgeZ = z === minZ || z === maxZ;
      const onPilingX = (x - minX) % 4 === 0 || x === maxX;
      if (isEdgeZ && onPilingX) {
        // Drive timber/steel pilings down to the riverbed
        for (let y = 1; y < ROAD_Y; y++) {
          const cur = getFast(blocks, x, y, z);
          if (cur === BLOCK.WATER || cur === BLOCK.AIR) {
            setFast(blocks, x, y, z, BLOCK.CONCRETE_DARK);
          }
        }
        // Mooring bollard cap sticking up above deck
        if ((x - minX) % 8 === 0 || x === maxX) {
          setFast(blocks, x, GROUND_Y, z, BLOCK.STEEL_DARK);
        }
      }
    }
  }

  // Twin pier tip lamps
  const tipX = isWestFacing ? minX : maxX;
  setFast(blocks, tipX, GROUND_Y, minZ, BLOCK.STEEL_DARK);
  setFast(blocks, tipX, GROUND_Y + 1, minZ, BLOCK.STEEL_DARK);
  setFast(blocks, tipX, GROUND_Y + 2, minZ, BLOCK.LAMP_GLOW);

  setFast(blocks, tipX, GROUND_Y, maxZ, BLOCK.STEEL_DARK);
  setFast(blocks, tipX, GROUND_Y + 1, maxZ, BLOCK.STEEL_DARK);
  setFast(blocks, tipX, GROUND_Y + 2, maxZ, BLOCK.LAMP_GLOW);

  store.addLight({
    x: tipX + 0.5,
    y: GROUND_Y + 2.5,
    z: (minZ + maxZ) * 0.5 + 0.5,
    r: 1.0,
    g: 0.78,
    b: 0.42,
    intensity: 0.9,
    radius: 18,
    flicker: 0.04,
    police: false,
  });
}

function placeStreetlamp(blocks, x, z, armDx, armDz) {
  if (getFast(blocks, x, GROUND_Y, z) !== BLOCK.SIDEWALK) return false;
  // Steel pole from y=15 to y=20, overhang arm at y=21, glowing bulb at y=20
  for (let y = GROUND_Y + 1; y <= 20; y++) {
    setFast(blocks, x, y, z, BLOCK.STEEL_DARK);
  }
  setFast(blocks, x, 21, z, BLOCK.STEEL_DARK);
  setFast(blocks, x + armDx, 21, z + armDz, BLOCK.STEEL_DARK);
  setFast(blocks, x + armDx, 20, z + armDz, BLOCK.LAMP_GLOW);
  return true;
}

function placeTrafficLight(blocks, x, z, armDx, armDz, greenLit) {
  if (getFast(blocks, x, GROUND_Y, z) !== BLOCK.SIDEWALK) return;
  for (let y = GROUND_Y + 1; y <= 19; y++) {
    setFast(blocks, x, y, z, BLOCK.TRAFFIC_LIGHT_POLE);
  }
  setFast(blocks, x, 20, z, BLOCK.STEEL_DARK);
  // Overhanging signal arm pointing into the intersection
  for (let step = 1; step <= 2; step++) {
    setFast(blocks, x + armDx * step, 20, z + armDz * step, BLOCK.STEEL_DARK);
  }
  setFast(
    blocks,
    x + armDx * 2,
    19,
    z + armDz * 2,
    greenLit ? BLOCK.NEON_GREEN : BLOCK.NEON_RED
  );
  setFast(
    blocks,
    x + armDx * 1,
    19,
    z + armDz * 1,
    greenLit ? BLOCK.NEON_RED : BLOCK.NEON_GREEN
  );
}

function buildSubwayEntrance(store, blocks, x, z, dirX, dirZ) {
  // Compact 3-wide x 5-long stair kiosk facing direction (dirX, dirZ)
  // dir = (0, 1) opens toward +Z; (-1, 0) opens toward -X, etc.
  const perpX = dirZ;
  const perpZ = -dirX;

  // Verify entrance is on solid land and does not overwrite asphalt roads
  for (let s = 0; s < 5; s++) {
    for (let w = -1; w <= 1; w++) {
      const tx = x + dirX * s + perpX * w;
      const tz = z + dirZ * s + perpZ * w;
      const g = getFast(blocks, tx, GROUND_Y, tz);
      if (g !== BLOCK.SIDEWALK && g !== BLOCK.GRASS) return false;
    }
  }

  for (let s = 0; s < 5; s++) {
    for (let w = -1; w <= 1; w++) {
      const tx = x + dirX * s + perpX * w;
      const tz = z + dirZ * s + perpZ * w;
      const isCenter = w === 0;
      if (isCenter && s <= 3) {
        // Descending stair cutout from y=14 down to y=11
        const floorY = GROUND_Y - s;
        for (let y = floorY + 1; y <= GROUND_Y; y++) {
          setFast(blocks, tx, y, tz, BLOCK.AIR);
        }
        setFast(blocks, tx, floorY, tz, BLOCK.CONCRETE_DARK);
        if (s >= 1) {
          setFast(blocks, tx, floorY - 1, tz, BLOCK.SUBWAY_TILE);
        }
      } else {
        // Tiled curb / parapet side walls & back rail
        setFast(blocks, tx, GROUND_Y, tz, BLOCK.SIDEWALK);
        if (s >= 1 || !isCenter) {
          setFast(blocks, tx, GROUND_Y + 1, tz, BLOCK.STEEL_DARK);
        }
        if (s === 4) {
          setFast(blocks, tx, GROUND_Y + 1, tz, BLOCK.STEEL_DARK);
        }
        // Line inner tunnel walls below ground with SUBWAY_TILE
        if (!isCenter && s <= 3) {
          for (let y = GROUND_Y - 3; y < GROUND_Y; y++) {
            setFast(blocks, tx, y, tz, BLOCK.SUBWAY_TILE);
          }
        }
      }
    }
  }

  // Twin front entrance posts topped with glowing green NYC subway globes
  for (const w of [-1, 1]) {
    const px = x + perpX * w;
    const pz = z + perpZ * w;
    for (let y = GROUND_Y + 1; y <= GROUND_Y + 3; y++) {
      setFast(blocks, px, y, pz, BLOCK.STEEL_DARK);
    }
    setFast(blocks, px, GROUND_Y + 4, pz, BLOCK.NEON_GREEN);
  }
  // Overhead lintel crossbar
  setFast(blocks, x, GROUND_Y + 3, z, BLOCK.STEEL_DARK);

  store.addLight({
    x: x + 0.5,
    y: GROUND_Y + 4.5,
    z: z + 0.5,
    r: 0.25,
    g: 1.0,
    b: 0.45,
    intensity: 1.1,
    radius: 14,
    flicker: 0.0,
    police: false,
  });
  return true;
}

export function buildTerrainAndRoads(store) {
  const blocks = store.blocks;

  // Precompute island shoreline lookup tables (ultra fast!)
  const manhattanMin = new Int16Array(WORLD_Z).fill(-1);
  const manhattanMax = new Int16Array(WORLD_Z).fill(-1);
  const bkMin = new Int16Array(WORLD_Z).fill(WORLD_X);

  for (let z = 0; z < WORLD_Z; z++) {
    const span = getManhattanSpan(z);
    if (span) {
      manhattanMin[z] = span[0];
      manhattanMax[z] = span[1];
    }
    bkMin[z] = getBrooklynMinX(z);
  }

  // -------------------------------------------------------------------------
  // 1. BASE TERRAIN, RIVERBEDS, OCEAN FLOOR, MANHATTAN, BROOKLYN, LIBERTY ISLAND
  // -------------------------------------------------------------------------
  for (let z = 0; z < WORLD_Z; z++) {
    const mMin = manhattanMin[z];
    const mMax = manhattanMax[z];
    const bMin = bkMin[z];
    const dzLib = z - LIBERTY_CZ;

    for (let x = 0; x < WORLD_X; x++) {
      const base = colBase(x, z);

      // Solid bedrock foundation at y=0..1
      blocks[base] = BLOCK.BEDROCK_STONE;
      blocks[base + 1] = BLOCK.BEDROCK_STONE;

      const onManhattan = mMin >= 0 && x >= mMin && x <= mMax;
      const onBrooklyn = bMin < WORLD_X && x >= bMin;

      // Check Liberty Island proximity
      const dxLib = x - LIBERTY_CX;
      const libDistSq = dxLib * dxLib + dzLib * dzLib;
      let onLiberty = false;
      let libDist = 999;
      let libEdgeR = LIBERTY_RADIUS;
      if (libDistSq < 676) {
        // within radius 26
        libDist = Math.sqrt(libDistSq);
        libEdgeR = getLibertyRadiusAt(dxLib, dzLib);
        onLiberty = libDist <= libEdgeR;
      }

      if (onManhattan) {
        const edgeDist = Math.min(
          x - mMin,
          mMax - x,
          z <= 556 ? 556 - z : 0
        );
        const isSeawall = edgeDist <= 1 && z <= 556 && (edgeDist === 0 || z > 495);

        for (let y = 2; y <= 10; y++) blocks[base + y] = BLOCK.BEDROCK_STONE;
        blocks[base + 11] = isSeawall ? BLOCK.GRANITE : BLOCK.DIRT;
        blocks[base + 12] = isSeawall ? BLOCK.GRANITE : BLOCK.DIRT;
        blocks[base + 13] = isSeawall ? BLOCK.GRANITE : BLOCK.DIRT;

        if (isSeawall) {
          blocks[base + GROUND_Y] = BLOCK.GRANITE;
        } else if (isInCentralPark(x, z)) {
          blocks[base + GROUND_Y] = BLOCK.GRASS;
        } else {
          blocks[base + GROUND_Y] = BLOCK.SIDEWALK;
        }
      } else if (onBrooklyn) {
        const isSeawall = x - bMin === 0 || (z > 548 && x - bMin <= 1);
        for (let y = 2; y <= 10; y++) blocks[base + y] = BLOCK.BEDROCK_STONE;
        blocks[base + 11] = isSeawall ? BLOCK.GRANITE : BLOCK.DIRT;
        blocks[base + 12] = isSeawall ? BLOCK.GRANITE : BLOCK.DIRT;
        blocks[base + 13] = isSeawall ? BLOCK.GRANITE : BLOCK.DIRT;
        blocks[base + GROUND_Y] = isSeawall ? BLOCK.GRANITE : BLOCK.SIDEWALK;
      } else if (onLiberty) {
        const isRim = libDist >= libEdgeR - 1.8;
        for (let y = 2; y <= 10; y++) blocks[base + y] = BLOCK.BEDROCK_STONE;
        if (isRim) {
          blocks[base + 11] = BLOCK.GRANITE;
          blocks[base + 12] = BLOCK.GRANITE;
          blocks[base + 13] = BLOCK.GRANITE;
          blocks[base + GROUND_Y] = BLOCK.GRANITE;
        } else {
          blocks[base + 11] = BLOCK.DIRT;
          blocks[base + 12] = BLOCK.DIRT;
          blocks[base + 13] = BLOCK.DIRT;
          // Flat granite/sidewalk pad for Fort Wood star base, grassy park ring around it
          blocks[base + GROUND_Y] = libDist <= 9.5 ? BLOCK.SIDEWALK : BLOCK.GRASS;
        }
      } else {
        // Riverbeds & Harbor floor (y = 2..11), shallowing along every seawall & Liberty Island
        // Compute approximate shoreline proximity for turquoise caustic shallows
        let shoreDist = 24;
        if (mMin >= 0) {
          if (x < mMin) shoreDist = Math.min(shoreDist, mMin - x);
          else if (x > mMax) shoreDist = Math.min(shoreDist, x - mMax);
        }
        if (z > 544 && z <= 575 && mMin < 0 && x >= 120 && x <= 260) {
          shoreDist = Math.min(shoreDist, z - 555);
        }
        if (bMin < WORLD_X && x < bMin) {
          shoreDist = Math.min(shoreDist, bMin - x);
        }
        if (libDist < 26) {
          shoreDist = Math.min(shoreDist, Math.max(0, libDist - libEdgeR));
        }

        // Smooth undulating riverbed elevation via fast trig waves + micro-hash
        const wave =
          Math.sin(x * 0.085 + z * 0.04) * 1.4 +
          Math.cos(z * 0.075 - x * 0.03) * 1.2 +
          Math.sin((x + z) * 0.16) * 0.65;
        const micro = (fastHash2D(x, z) - 0.5) * 0.9;

        let bedY = Math.round(4.6 + wave + micro);
        // Slightly shallower in East River and southern harbor shoals
        if (x >= 320 && x <= 383) {
          bedY = Math.round(5.4 + wave * 0.9 + micro);
        }
        // Shallow up smoothly within 13 voxels of any seawall or Liberty Island
        if (shoreDist < 13) {
          const s = 1 - shoreDist / 13;
          const shelfY = 8.4 + s * 2.8 + micro * 0.5;
          bedY = Math.max(bedY, Math.round(shelfY));
        }
        bedY = clamp(bedY, 2, 11);

        // Bedrock below bed surface
        for (let y = 2; y < bedY; y++) {
          blocks[base + y] = BLOCK.BEDROCK_STONE;
        }
        // Surface bed material: sand in shallows, mixed sand/gravel mid-channel
        let bedMat = BLOCK.SAND;
        if (bedY <= 3) {
          bedMat = fastHash2D(x + 17, z + 31) > 0.35 ? BLOCK.GRAVEL : BLOCK.BEDROCK_STONE;
        } else if (bedY <= 7) {
          bedMat =
            Math.sin(x * 0.13 - z * 0.11) + fastHash2D(x, z + 9) * 0.5 > 0.15
              ? BLOCK.SAND
              : BLOCK.GRAVEL;
        }
        blocks[base + bedY] = bedMat;

        // Fill water up to WATER_LEVEL (12)
        for (let y = bedY + 1; y <= WATER_LEVEL; y++) {
          blocks[base + y] = BLOCK.WATER;
        }
      }
    }
  }

  // Subtle Manhattan southern Battery Park granite seawall rounding on exposed edge
  for (let z = 496; z <= 556; z++) {
    const mMin = manhattanMin[z];
    const mMax = manhattanMax[z];
    if (mMin < 0) continue;
    for (let x = mMin; x <= Math.min(mMax, mMin + 1); x++) {
      setFast(blocks, x, GROUND_Y, z, BLOCK.GRANITE);
    }
    for (let x = Math.max(mMin, mMax - 1); x <= mMax; x++) {
      setFast(blocks, x, GROUND_Y, z, BLOCK.GRANITE);
    }
  }

  // Brooklyn Heights Promenade retaining wall & crisp low parapet (x=386..390, z=478..540)
  for (let z = 478; z <= 540; z++) {
    const bMin = bkMin[z];
    for (let x = bMin; x <= 386; x++) {
      setFast(blocks, x, GROUND_Y, z, BLOCK.GRANITE);
    }
    // Granite promenade railing edge at x=386, keeping breaks near cross streets
    const isBreak =
      (z >= 495 && z <= 501) || (z >= 527 && z <= 533);
    if (!isBreak) {
      setFast(blocks, 386, GROUND_Y + 1, z, z % 6 === 0 ? BLOCK.GRANITE : BLOCK.STEEL_DARK);
    }
  }

  // -------------------------------------------------------------------------
  // 2. WATERFRONT WOODEN PIERS & LIBERTY FERRY DOCK
  // -------------------------------------------------------------------------
  // Hudson River piers (x=46..64)
  for (const pz of [90, 180, 290, 360, 440]) {
    buildWoodenPier(store, blocks, 46, 64, pz, pz + 6, true);
  }
  // East River Manhattan piers (avoiding bridges at 268..278, 412..424, 456..472)
  for (const pz of [340, 490, 520]) {
    const shore = manhattanMax[pz + 3];
    if (shore >= 250) {
      buildWoodenPier(store, blocks, shore, shore + 15, pz, pz + 6, false);
    }
  }
  // Brooklyn DUMBO piers (x=368..shore)
  for (const pz of [430, 476]) {
    const shore = bkMin[pz + 3];
    buildWoodenPier(store, blocks, 368, shore, pz, pz + 6, true);
  }
  // Liberty Island east ferry dock (x=44..52, z=530..534)
  buildWoodenPier(store, blocks, 44, 52, 530, 534, false);

  // -------------------------------------------------------------------------
  // 3. MANHATTAN & BROOKLYN STREET GRID (y=13 ASPHALT, y=14 AIR => 1-voxel curbs!)
  // -------------------------------------------------------------------------
  const mAvenues = AVENUES.map(getRange);
  const mStreets = STREETS.map(getRange);
  const bAvenues = (BROOKLYN_ROADS.avenues || []).map(getRange);
  const bStreets = (BROOKLYN_ROADS.streets || []).map(getRange);

  const isManhattanAve = (x, z) => {
    for (let i = 0; i < mAvenues.length; i++) {
      const a = mAvenues[i];
      if (x >= a.start && x <= a.end) {
        if (a.skipPark && z >= CENTRAL_PARK.z0 && z <= CENTRAL_PARK.z1) return false;
        return true;
      }
    }
    return false;
  };

  const isManhattanStreet = (z) => {
    for (let i = 0; i < mStreets.length; i++) {
      const s = mStreets[i];
      if (z >= s.start && z <= s.end) return true;
    }
    return false;
  };

  // Carve Manhattan Avenues & paint yellow center dividers
  for (let i = 0; i < mAvenues.length; i++) {
    const av = mAvenues[i];
    const width = av.end - av.start + 1;
    const midL = av.start + Math.floor((width - 1) / 2);
    const midR = width >= 5 ? midL + 1 : midL;

    for (let z = 0; z < WORLD_Z; z++) {
      if (av.skipPark && z >= CENTRAL_PARK.z0 && z <= CENTRAL_PARK.z1) continue;
      const mMin = manhattanMin[z];
      const mMax = manhattanMax[z];
      if (mMin < 0) continue;

      const onCross = isManhattanStreet(z);
      for (let x = av.start; x <= av.end; x++) {
        // Keep 1-voxel granite seawall edge intact along southern taper
        if (x <= mMin + 1 && z > 495) continue;
        if (x >= mMax - 1 && z > 495) continue;
        if (x < mMin || x > mMax) continue;
        // Never carve past waterfront seawall
        if (x === mMin || x === mMax) continue;

        let mat = BLOCK.ASPHALT;
        if (!onCross && (x === midL || x === midR)) {
          mat = BLOCK.ASPHALT_LINE_YELLOW;
        }
        setFast(blocks, x, ROAD_Y, z, mat);
        setFast(blocks, x, GROUND_Y, z, BLOCK.AIR);
      }
    }
  }

  // Carve Manhattan Cross Streets & paint dashed yellow center lines
  for (let i = 0; i < mStreets.length; i++) {
    const st = mStreets[i];
    const midZ = st.start + Math.floor((st.end - st.start) / 2);
    const wide = st.end - st.start + 1 >= 5;

    for (let z = st.start; z <= st.end; z++) {
      const mMin = manhattanMin[z];
      const mMax = manhattanMax[z];
      if (mMin < 0) continue;

      for (let x = mMin + 1; x < mMax; x++) {
        if (z > 495 && (x <= mMin + 1 || x >= mMax - 1)) continue;
        if (isInCentralPark(x, z)) continue;

        const onAve = isManhattanAve(x, z);
        if (onAve) {
          // Clear avenue yellow line inside intersection box for crisp asphalt
          setFast(blocks, x, ROAD_Y, z, BLOCK.ASPHALT);
          setFast(blocks, x, GROUND_Y, z, BLOCK.AIR);
          continue;
        }

        let mat = BLOCK.ASPHALT;
        if (wide && z === midZ && (x % 4 < 2)) {
          mat = BLOCK.ASPHALT_LINE_YELLOW;
        }
        setFast(blocks, x, ROAD_Y, z, mat);
        setFast(blocks, x, GROUND_Y, z, BLOCK.AIR);
      }
    }
  }

  // Paint crisp white crosswalk zebra stripes around every Manhattan intersection
  for (let ai = 0; ai < mAvenues.length; ai++) {
    const av = mAvenues[ai];
    for (let si = 0; si < mStreets.length; si++) {
      const st = mStreets[si];
      const cz = Math.floor((st.start + st.end) * 0.5);
      const cx = Math.floor((av.start + av.end) * 0.5);
      if (av.skipPark && cz >= CENTRAL_PARK.z0 && cz <= CENTRAL_PARK.z1) continue;
      if (!isInManhattan(cx, cz, manhattanMin, manhattanMax)) continue;

      // Crosswalks on N & S edges of the intersection (across the avenue)
      for (const zEdge of [st.start - 1, st.end + 1]) {
        if (zEdge < 0 || zEdge >= WORLD_Z) continue;
        if (av.skipPark && zEdge >= CENTRAL_PARK.z0 && zEdge <= CENTRAL_PARK.z1) continue;
        for (let x = av.start; x <= av.end; x++) {
          if (getFast(blocks, x, ROAD_Y, zEdge) === BLOCK.ASPHALT ||
              getFast(blocks, x, ROAD_Y, zEdge) === BLOCK.ASPHALT_LINE_YELLOW) {
            if ((x - av.start) % 2 === 0) {
              setFast(blocks, x, ROAD_Y, zEdge, BLOCK.ASPHALT_LINE_WHITE);
            } else {
              setFast(blocks, x, ROAD_Y, zEdge, BLOCK.ASPHALT);
            }
          }
        }
      }
      // Crosswalks on W & E edges of the intersection (across the cross street)
      for (const xEdge of [av.start - 1, av.end + 1]) {
        if (xEdge < 0 || xEdge >= WORLD_X) continue;
        if (isInCentralPark(xEdge, cz)) continue;
        for (let z = st.start; z <= st.end; z++) {
          if (getFast(blocks, xEdge, ROAD_Y, z) === BLOCK.ASPHALT ||
              getFast(blocks, xEdge, ROAD_Y, z) === BLOCK.ASPHALT_LINE_YELLOW) {
            if ((z - st.start) % 2 === 0) {
              setFast(blocks, xEdge, ROAD_Y, z, BLOCK.ASPHALT_LINE_WHITE);
            } else {
              setFast(blocks, xEdge, ROAD_Y, z, BLOCK.ASPHALT);
            }
          }
        }
      }
    }
  }

  // Brooklyn Roads (authentic COBBLESTONE in DUMBO z=390..480, x=388..418!)
  const isDumboCobble = (x, z) => x >= 388 && x <= 418 && z >= 390 && z <= 480;

  const isBkAve = (x) => {
    for (let i = 0; i < bAvenues.length; i++) {
      if (x >= bAvenues[i].start && x <= bAvenues[i].end) return true;
    }
    return false;
  };
  const isBkStreet = (z) => {
    for (let i = 0; i < bStreets.length; i++) {
      if (z >= bStreets[i].start && z <= bStreets[i].end) return true;
    }
    return false;
  };

  for (let i = 0; i < bAvenues.length; i++) {
    const av = bAvenues[i];
    const width = av.end - av.start + 1;
    const midL = av.start + Math.floor((width - 1) / 2);
    const midR = width >= 5 ? midL + 1 : midL;

    for (let z = 0; z <= 558; z++) {
      const bMin = bkMin[z];
      if (bMin >= WORLD_X) continue;
      const onCross = isBkStreet(z);
      for (let x = av.start; x <= av.end; x++) {
        if (x <= bMin) continue;
        let mat = isDumboCobble(x, z) ? BLOCK.COBBLESTONE : BLOCK.ASPHALT;
        if (!onCross && !isDumboCobble(x, z) && (x === midL || x === midR)) {
          mat = BLOCK.ASPHALT_LINE_YELLOW;
        }
        setFast(blocks, x, ROAD_Y, z, mat);
        setFast(blocks, x, GROUND_Y, z, BLOCK.AIR);
      }
    }
  }

  for (let i = 0; i < bStreets.length; i++) {
    const st = bStreets[i];
    const midZ = st.start + Math.floor((st.end - st.start) / 2);
    for (let z = st.start; z <= st.end; z++) {
      const bMin = bkMin[z];
      if (bMin >= WORLD_X) continue;
      for (let x = bMin + 1; x < WORLD_X; x++) {
        const cobble = isDumboCobble(x, z);
        let mat = cobble ? BLOCK.COBBLESTONE : BLOCK.ASPHALT;
        if (!cobble && !isBkAve(x) && z === midZ && (x % 4 < 2)) {
          mat = BLOCK.ASPHALT_LINE_YELLOW;
        }
        setFast(blocks, x, ROAD_Y, z, mat);
        setFast(blocks, x, GROUND_Y, z, BLOCK.AIR);
      }
    }
  }

  // Brooklyn crosswalks (outside DUMBO cobble streets where crisp stripes belong)
  for (let ai = 0; ai < bAvenues.length; ai++) {
    const av = bAvenues[ai];
    for (let si = 0; si < bStreets.length; si++) {
      const st = bStreets[si];
      for (const zEdge of [st.start - 1, st.end + 1]) {
        if (zEdge < 0 || zEdge > 558) continue;
        for (let x = av.start; x <= av.end; x++) {
          if (isDumboCobble(x, zEdge)) continue;
          const cur = getFast(blocks, x, ROAD_Y, zEdge);
          if (cur === BLOCK.ASPHALT || cur === BLOCK.ASPHALT_LINE_YELLOW) {
            setFast(
              blocks,
              x,
              ROAD_Y,
              zEdge,
              (x - av.start) % 2 === 0 ? BLOCK.ASPHALT_LINE_WHITE : BLOCK.ASPHALT
            );
          }
        }
      }
    }
  }

  // -------------------------------------------------------------------------
  // 4. UNDERGROUND MANHATTAN SUBWAY TUNNEL (y = 5..10 under Broadway x=190..195)
  // -------------------------------------------------------------------------
  for (let z = 8; z <= 536; z++) {
    if (!isInManhattan(192, z, manhattanMin, manhattanMax)) continue;
    const isPillar = z % 12 === 0;
    const isTie = z % 3 === 0;
    const isLight = z % 14 === 0;

    // Walls at x=189 and x=196
    for (let y = 5; y <= 10; y++) {
      const wallMat = isPillar ? BLOCK.STEEL_DARK : BLOCK.SUBWAY_TILE;
      setFast(blocks, 189, y, z, wallMat);
      setFast(blocks, 196, y, z, wallMat);
    }
    // Floor at y=5 with twin rails and ties, ceiling at y=10 with track lights
    for (let x = 190; x <= 195; x++) {
      let floorMat = BLOCK.CONCRETE_DARK;
      if (x === 191 || x === 194) floorMat = BLOCK.STEEL_DARK;
      else if (isTie && (x === 190 || x === 192 || x === 193 || x === 195)) floorMat = BLOCK.WOOD_PLANKS;
      setFast(blocks, x, 5, z, floorMat);

      for (let y = 6; y <= 9; y++) {
        setFast(blocks, x, y, z, BLOCK.AIR);
      }
      const ceilMat = isLight && (x === 192 || x === 193) ? BLOCK.LAMP_GLOW : BLOCK.CONCRETE_DARK;
      setFast(blocks, x, 10, z, ceilMat);
    }
  }

  // -------------------------------------------------------------------------
  // 5. NYC MANHOLE STEAM VENTS (~45 vents along major Manhattan avenues)
  // -------------------------------------------------------------------------
  let ventCount = 0;
  const ventSpecs = [
    // Broadway / 7th (Midtown + FiDi)
    { x: 191, zs: [236, 248, 268, 278, 298, 308, 334, 344, 366, 376, 400, 434, 472, 496, 524] },
    // 5th Ave (Midtown + Downtown)
    { x: 257, zs: [236, 248, 268, 280, 300, 312, 334, 346, 368, 398, 432, 472, 498] },
    // 6th Ave (Midtown + SoHo)
    { x: 159, zs: [238, 270, 300, 332, 368, 402, 434, 472] },
    // Park / Lex Ave
    { x: 287, zs: [240, 272, 302, 336, 370, 404, 436] },
    // 8th Ave / CPW
    { x: 123, zs: [242, 276, 306, 340, 372, 404] },
  ];
  for (const spec of ventSpecs) {
    for (const z of spec.zs) {
      if (ventCount >= 46) break;
      if (isManhattanStreet(z)) continue;
      if (!isInManhattan(spec.x, z, manhattanMin, manhattanMax)) continue;
      if (getFast(blocks, spec.x, ROAD_Y, z) !== BLOCK.ASPHALT) continue;
      setFast(blocks, spec.x, ROAD_Y, z, BLOCK.STEAM_VENT);
      store.addSteamVent(spec.x + 0.5, GROUND_Y, z + 0.5);
      ventCount++;
    }
  }

  // -------------------------------------------------------------------------
  // 6. NYC STREETLAMPS (every ~20 blocks along Manhattan & Brooklyn avenues)
  // -------------------------------------------------------------------------
  const lampAveIndices = [1, 2, 3, 4, 5, 6]; // 10th, 8th, 6th, Broadway, 5th, Park/Lex
  for (const idx of lampAveIndices) {
    if (idx >= mAvenues.length) continue;
    const av = mAvenues[idx];
    for (let z = 34; z <= 534; z += 22) {
      if (av.skipPark && z >= CENTRAL_PARK.z0 - 2 && z <= CENTRAL_PARK.z1 + 2) continue;
      if (isManhattanStreet(z) || isManhattanStreet(z - 1) || isManhattanStreet(z + 1)) continue;
      // Alternate sides cleanly
      const leftSide = ((z / 22) | 0) % 2 === 0;
      const lx = leftSide ? av.start - 1 : av.end + 1;
      const armDx = leftSide ? 1 : -1;
      if (isInCentralPark(lx, z)) continue;
      placeStreetlamp(blocks, lx, z, armDx, 0);
    }
  }
  // Extra scenic lamps along 42nd St (Manhattanhenge corridor)
  for (let x = 78; x <= 306; x += 22) {
    if (isManhattanAve(x, 290)) continue;
    placeStreetlamp(blocks, x, 287, 0, 1);
    placeStreetlamp(blocks, x + 10, 293, 0, -1);
  }
  // Brooklyn Avenue streetlamps
  for (const av of bAvenues) {
    for (let z = 78; z <= 522; z += 24) {
      if (isBkStreet(z) || isBkStreet(z - 1) || isBkStreet(z + 1)) continue;
      const leftSide = ((z / 24) | 0) % 2 === 0;
      const lx = leftSide ? av.start - 1 : av.end + 1;
      const armDx = leftSide ? 1 : -1;
      // Keep DUMBO Manhattan Bridge view corridor clean at z=414..422
      if (z >= 412 && z <= 424) continue;
      placeStreetlamp(blocks, lx, z, armDx, 0);
    }
  }

  // -------------------------------------------------------------------------
  // 7. TRAFFIC LIGHTS AT MAJOR MANHATTAN INTERSECTIONS
  // -------------------------------------------------------------------------
  const majorStreetStarts = new Set([224, 256, 288, 320, 352, 416, 480, 512]);
  for (let ai = 1; ai < mAvenues.length - 1; ai++) {
    const av = mAvenues[ai];
    for (let si = 0; si < mStreets.length; si++) {
      const st = mStreets[si];
      if (!majorStreetStarts.has(st.start)) continue;
      if (av.skipPark && st.start < CENTRAL_PARK.z1) continue;
      const green = (ai + si) % 2 === 0;
      // Place pair on opposite curb corners pointing over the road lanes
      placeTrafficLight(blocks, av.start - 1, st.start - 1, 1, 0, green);
      placeTrafficLight(blocks, av.end + 1, st.end + 1, -1, 0, !green);
    }
  }

  // -------------------------------------------------------------------------
  // 8. SUBWAY ENTRANCE STAIRCASES WITH GLOWING GREEN GLOBES
  // -------------------------------------------------------------------------
  // Placed cleanly on sidewalk edges clear of roads and landmark footprints
  const subwaySites = [
    { x: 197, z: 285, dx: 0, dz: -1 }, // Times Square (Broadway & 42nd)
    { x: 283, z: 285, dx: 0, dz: -1 }, // Grand Central (Park/Lex & 42nd)
    { x: 197, z: 508, dx: 0, dz: -1 }, // Wall St (Broadway & Wall)
    { x: 120, z: 230, dx: -1, dz: 0 }, // Central Park South / Columbus Circle edge
    { x: 263, z: 230, dx: 1, dz: 0 },  // 5th Ave & Central Park South
    { x: 397, z: 458, dx: 0, dz: -1 }, // Brooklyn DUMBO / Bridge Park
    { x: 425, z: 390, dx: 1, dz: 0 },  // Brooklyn Fulton/Downtown
  ];
  let subwayBuilt = 0;
  for (const s of subwaySites) {
    if (buildSubwayEntrance(store, blocks, s.x, s.z, s.dx, s.dz)) subwayBuilt++;
  }

  // -------------------------------------------------------------------------
  // 9. WARM DYNAMIC STREETLAMP & INTERSECTION LIGHTS
  // -------------------------------------------------------------------------
  const keyLights = [
    // Manhattanhenge 42nd St corridor
    { x: 125, y: 20, z: 290, r: 1.0, g: 0.72, b: 0.35, intensity: 1.1, radius: 24, flicker: 0.02 },
    { x: 161, y: 20, z: 290, r: 1.0, g: 0.72, b: 0.35, intensity: 1.1, radius: 24, flicker: 0.02 },
    { x: 193, y: 21, z: 290, r: 1.0, g: 0.80, b: 0.45, intensity: 1.3, radius: 28, flicker: 0.04 },
    { x: 259, y: 20, z: 290, r: 1.0, g: 0.72, b: 0.35, intensity: 1.1, radius: 24, flicker: 0.02 },
    { x: 289, y: 20, z: 290, r: 1.0, g: 0.72, b: 0.35, intensity: 1.1, radius: 24, flicker: 0.02 },
    // Times Square corner warm/neon blend
    { x: 189, y: 21, z: 266, r: 1.0, g: 0.65, b: 0.85, intensity: 1.2, radius: 26, flicker: 0.05 },
    // Central Park South & West corners
    { x: 125, y: 20, z: 226, r: 1.0, g: 0.76, b: 0.40, intensity: 1.0, radius: 24, flicker: 0.0 },
    { x: 259, y: 20, z: 226, r: 1.0, g: 0.76, b: 0.40, intensity: 1.0, radius: 24, flicker: 0.0 },
    // Brooklyn Bridge ramp approaches
    { x: 314, y: 20, z: 464, r: 1.0, g: 0.76, b: 0.38, intensity: 1.15, radius: 26, flicker: 0.02 },
    { x: 392, y: 20, z: 464, r: 1.0, g: 0.76, b: 0.38, intensity: 1.15, radius: 26, flicker: 0.02 },
    // DUMBO & Brooklyn intersections
    { x: 392, y: 20, z: 418, r: 1.0, g: 0.74, b: 0.36, intensity: 1.0, radius: 22, flicker: 0.03 },
    { x: 420, y: 20, z: 354, r: 1.0, g: 0.70, b: 0.32, intensity: 0.95, radius: 22, flicker: 0.04 },
    { x: 420, y: 20, z: 498, r: 1.0, g: 0.70, b: 0.32, intensity: 0.95, radius: 22, flicker: 0.04 },
  ];
  for (const l of keyLights) {
    store.addLight({ ...l, police: false });
  }

  // Update chunkMaxY across the NYC core within the expanded grid
  if (store.chunkMaxY) {
    const chunkMaxY = store.chunkMaxY;
    for (let z = 0; z < WORLD_Z; z++) {
      const czOffset = ((z - WORLD_MIN_Z) >> 4) * GRID_CHUNKS_X;
      for (let x = 0; x < WORLD_X; x++) {
        const ci = czOffset + ((x - WORLD_MIN_X) >> 4);
        const base = colBase(x, z);
        let maxY = chunkMaxY[ci];
        for (let y = 22; y > maxY; y--) {
          if (blocks[base + y] !== BLOCK.AIR) {
            maxY = y;
            break;
          }
        }
        chunkMaxY[ci] = maxY;
      }
    }
  }
  if (typeof store.markAllDirty === 'function') {
    store.markAllDirty();
  }
  return { steamVents: ventCount, subwayEntrances: subwayBuilt };
}
