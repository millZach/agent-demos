import { GROUND_Y, WATER_LEVEL, BLOCK } from '../core/contracts.js';
import { mulberry32, fbm2D } from '../core/voxelStore.js';

// Strict Central Park bounds inside CPW (122..127), 5th Ave (256..261),
// 110th St (20..24), and Central Park South (224..228).
const PX0 = 128;
const PX1 = 255;
const PZ0 = 25;
const PZ1 = 223;
const PW = PX1 - PX0 + 1; // 128
const PD = PZ1 - PZ0 + 1; // 199

const FLAG_NONE = 0;
const FLAG_WATER = 1;
const FLAG_ROAD = 2;
const FLAG_PATH = 4;
const FLAG_STRUCT = 8;
const FLAG_LAWN_OPEN = 16;
const FLAG_TREE_PAD = 32;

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

function distToSegment(px, pz, ax, az, bx, bz) {
  const abx = bx - ax;
  const abz = bz - az;
  const lenSq = abx * abx + abz * abz;
  const t = lenSq > 1e-6 ? clamp(((px - ax) * abx + (pz - az) * abz) / lenSq, 0, 1) : 0;
  const dx = px - (ax + abx * t);
  const dz = pz - (az + abz * t);
  return Math.sqrt(dx * dx + dz * dz);
}

function distToPolyline(px, pz, pts) {
  let best = Infinity;
  for (let i = 0; i < pts.length - 1; i++) {
    const d = distToSegment(px, pz, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1]);
    if (d < best) best = d;
  }
  return best;
}

function distToClosedPolyline(px, pz, pts) {
  let best = Infinity;
  const n = pts.length;
  for (let i = 0; i < n; i++) {
    const a = pts[i];
    const b = pts[(i + 1) % n];
    const d = distToSegment(px, pz, a[0], a[1], b[0], b[1]);
    if (d < best) best = d;
  }
  return best;
}

function inPark(x, z) {
  return x >= PX0 && x <= PX1 && z >= PZ0 && z <= PZ1;
}

export function buildCentralPark(store) {
  const rng = mulberry32(20260719);

  const heightMap = new Int16Array(PW * PD);
  const bedMap = new Int16Array(PW * PD);
  const flags = new Uint8Array(PW * PD);
  const topBlock = new Uint8Array(PW * PD);
  const rockMask = new Uint8Array(PW * PD);

  const idx = (x, z) => (z - PZ0) * PW + (x - PX0);
  const setFlag = (x, z, f) => {
    if (inPark(x, z)) flags[idx(x, z)] |= f;
  };
  const hasFlag = (x, z, f) => (inPark(x, z) ? (flags[idx(x, z)] & f) !== 0 : false);
  const getH = (x, z) => {
    if (!inPark(x, z)) return GROUND_Y;
    return heightMap[idx(x, z)];
  };
  const setH = (x, z, h) => {
    if (inPark(x, z)) heightMap[idx(x, z)] = h;
  };
  const safeSet = (x, y, z, id) => {
    if (inPark(x, z) && y >= 1 && y < 140) store.set(x, y, z, id);
  };
  const safeSetIfAir = (x, y, z, id) => {
    if (inPark(x, z) && y >= 1 && y < 140) store.setIfAir(x, y, z, id);
  };
  const safeFillBox = (x0, y0, z0, x1, y1, z1, id) => {
    const ax0 = clamp(Math.floor(Math.min(x0, x1)), PX0, PX1);
    const ax1 = clamp(Math.floor(Math.max(x0, x1)), PX0, PX1);
    const az0 = clamp(Math.floor(Math.min(z0, z1)), PZ0, PZ1);
    const az1 = clamp(Math.floor(Math.max(z0, z1)), PZ0, PZ1);
    const ay0 = Math.max(1, Math.floor(Math.min(y0, y1)));
    const ay1 = Math.min(139, Math.floor(Math.max(y0, y1)));
    store.fillBox(ax0, ay0, az0, ax1, ay1, az1, id);
  };
  const clearColumnAbove = (x, z, yFrom, yTo = 48) => {
    if (!inPark(x, z)) return;
    const lo = Math.max(1, Math.floor(yFrom));
    const hi = Math.min(139, Math.floor(yTo));
    for (let y = lo; y <= hi; y++) {
      store.set(x, y, z, BLOCK.AIR);
    }
  };

  // Scenic Park Loop Drive (closed organic loop inside the perimeter walls)
  const loopDrivePts = [
    [136, 40], [150, 34], [176, 33], [204, 33], [228, 35], [244, 42],
    [247, 62], [247, 88], [246, 114], [245, 138], [246, 162], [247, 188],
    [244, 212], [234, 217], [216, 218], [194, 216], [172, 215], [148, 215],
    [137, 208], [135, 188], [135, 162], [136, 136], [135, 108], [135, 76], [135, 54],
  ];

  // Cross-park winding pedestrian paths (connecting landmarks smoothly)
  const pathRoutes = [
    // West side entrance into Great Lawn & Ramble
    [[128, 135], [136, 135], [144, 135], [158, 136], [178, 138], [196, 136], [222, 136], [245, 138], [255, 135]],
    // North Great Lawn -> Belvedere -> Turtle Pond -> East Drive
    [[160, 115], [164, 108], [174, 109], [181, 111]],
    [[193, 125], [208, 126], [228, 123], [245, 114]],
    // North of Sheep Meadow -> Bow Bridge -> Boathouse -> East Drive
    [[128, 181], [135, 181], [142, 174], [162, 174], [182, 173], [192, 169]],
    [[192, 153], [192, 146], [185, 139], [178, 138]],
    [[192, 153], [205, 146], [222, 146], [235, 154], [246, 162]],
    // Bethesda West & East approach paths
    [[182, 173], [194, 177]],
    [[226, 177], [238, 172], [246, 168]],
    [[226, 193], [237, 192], [247, 188]],
    [[194, 193], [182, 193], [168, 177]],
    // Mall South -> CPS entrance & Gapstow Bridge
    [[210, 196], [210, 218], [210, 223]],
    [[214, 206], [222, 206], [227, 206]],
    [[231, 206], [240, 206], [244, 212], [243, 223]],
    // South Sheep Meadow -> Columbus Circle SW & 6th Ave gates
    [[139, 223], [139, 212], [146, 206], [162, 208], [163, 223]],
    // North Park entrances -> Reservoir & Harlem Meer
    [[143, 25], [143, 36], [148, 43]],
    [[192, 25], [192, 33], [192, 43]],
    [[237, 25], [237, 36]],
    [[128, 45], [135, 45], [144, 48]],
    [[255, 45], [247, 45], [239, 48]],
    [[128, 97], [135, 97], [145, 95]],
    [[255, 97], [247, 97], [239, 95]],
    [[255, 171], [246, 171]],
    [[255, 209], [244, 209]],
    [[128, 211], [137, 211]],
    // Reservoir South -> Great Lawn & Belvedere
    [[162, 99], [162, 114]],
    [[208, 99], [208, 103]],
  ];

  // Helper: organic oval water signed distance (< 0 inside water)
  function reservoirSDF(x, z) {
    const cx = 192;
    const cz = 70;
    const nx = (x - cx) / 43.0;
    const nz = (z - cz) / 24.5;
    const wobble = (fbm2D(x * 0.045, z * 0.045, 3, 101) - 0.5) * 0.16;
    const notch = (x > 168 && x < 212 && z < 50) ? smoothstep(50, 44, z) * 0.07 : 0;
    return Math.sqrt(nx * nx + nz * nz) - (1.0 + wobble - notch);
  }

  function turtlePondSDF(x, z) {
    const cx = 211;
    const cz = 113.5;
    const dx = x - cx;
    const dz = z - cz;
    const rx = dx * 0.96 - dz * 0.18;
    const rz = dx * 0.18 + dz * 0.96;
    const wobble = (fbm2D(x * 0.08, z * 0.08, 2, 202) - 0.5) * 0.22;
    return Math.sqrt((rx / 15.5) ** 2 + (rz / 8.5) ** 2) - (1.0 + wobble);
  }

  function lakeSDF(x, z) {
    // Winding multi-lobe lake: West Bay, Bow Bridge Narrows, East Bay (kissing Bethesda at z=173..175)
    const w = (fbm2D(x * 0.065, z * 0.065, 3, 303) - 0.5) * 0.18;
    const dWest = Math.sqrt(((x - 168) / 15.5) ** 2 + ((z - 160.5) / 10.5) ** 2) - 1.0;
    const dNarrow = Math.sqrt(((x - 192) / 14.5) ** 2 + ((z - 161.0) / 5.4) ** 2) - 1.0;
    const dEast = Math.sqrt(((x - 214) / 19.5) ** 2 + ((z - 162.5) / 10.6) ** 2) - 1.0;
    const dBethesdaCove = Math.sqrt(((x - 210) / 14.5) ** 2 + ((z - 169.5) / 5.5) ** 2) - 1.0;
    const dSouthArm = Math.sqrt(((x - 178) / 9.0) ** 2 + ((z - 167.5) / 6.0) ** 2) - 1.0;
    return Math.min(dWest, dNarrow, dEast, dBethesdaCove, dSouthArm) + w * 0.55;
  }

  function pondSDF(x, z) {
    // Southeast Gapstow Pond (kept east of The Mall x=204..215!)
    const w = (fbm2D(x * 0.08, z * 0.08, 2, 404) - 0.5) * 0.18;
    const dW = Math.sqrt(((x - 223.5) / 6.8) ** 2 + ((z - 208.5) / 7.5) ** 2) - 1.0;
    const dNeck = Math.sqrt(((x - 229.0) / 5.2) ** 2 + ((z - 208.0) / 4.2) ** 2) - 1.0;
    const dE = Math.sqrt(((x - 237.5) / 7.5) ** 2 + ((z - 208.0) / 8.0) ** 2) - 1.0;
    return Math.min(dW, dNeck, dE) + w * 0.45;
  }

  function meerSDF(x, z) {
    // Miniature NE Harlem Meer lagoon inside the loop road
    const w = (fbm2D(x * 0.09, z * 0.09, 2, 505) - 0.5) * 0.16;
    return Math.sqrt(((x - 231) / 8.5) ** 2 + ((z - 33) / 4.2) ** 2) - (1.0 + w);
  }

  // Wooded islets inside The Lake and Turtle Pond
  function isIslet(x, z) {
    const dLakeW = Math.hypot((x - 163) / 3.4, (z - 159) / 2.7);
    const dLakeE = Math.hypot((x - 224) / 2.8, (z - 156) / 2.3);
    const dTurtle = Math.hypot((x - 216) / 2.6, (z - 114) / 2.0);
    return dLakeW < 1.0 || dLakeE < 1.0 || dTurtle < 1.0;
  }

  // ---------------------------------------------------------------------------
  // 1. Compute base rolling terrain heightfield, outcrops, water masks & zones
  // ---------------------------------------------------------------------------
  for (let z = PZ0; z <= PZ1; z++) {
    for (let x = PX0; x <= PX1; x++) {
      const i = idx(x, z);

      // Gentle rolling glacial terrain using fbm2D
      const n1 = fbm2D(x * 0.025, z * 0.025, 4, 711);
      const n2 = fbm2D(x * 0.06, z * 0.06, 2, 733);
      let h = GROUND_Y + Math.round(n1 * 3.8 + n2 * 1.4 - 0.8);
      h = clamp(h, GROUND_Y, 19);

      // Smoothly taper height down to GROUND_Y along perimeter wall for flush entrances
      const edgeDist = Math.min(x - PX0, PX1 - x, z - PZ0, PZ1 - z);
      if (edgeDist < 6) {
        const t = smoothstep(1, 6, edgeDist);
        h = Math.round(lerp(GROUND_Y, h, t));
      }

      // North Woods rolling hills (z=26..40)
      if (z < 40 && x < 216) {
        const nw = smoothstep(40, 29, z) * smoothstep(218, 198, x);
        h = Math.round(lerp(h, GROUND_Y + 2 + n1 * 3.5, nw * 0.65));
      }

      // Ramble / East woodland ridge (between Reservoir/Turtle Pond & The Lake)
      if (x >= 178 && x <= 240 && z >= 124 && z <= 148) {
        const rm = smoothstep(124, 134, z) * smoothstep(148, 138, z);
        h = Math.round(lerp(h, GROUND_Y + 1 + n1 * 3.0, rm * 0.55));
      }

      // Keep The Great Lawn (x=140..176, z=114..148) open & gently sunlit
      if (x >= 140 && x <= 176 && z >= 114 && z <= 148) {
        const gMask = smoothstep(140, 146, x) * smoothstep(176, 170, x) *
                      smoothstep(114, 120, z) * smoothstep(148, 142, z);
        h = Math.round(lerp(h, GROUND_Y + (n2 > 0.68 ? 1 : 0), gMask));
        if (gMask > 0.3) flags[i] |= FLAG_LAWN_OPEN;
      }

      // Keep Sheep Meadow (x=139..182, z=178..206) open & sun-drenched
      if (x >= 139 && x <= 182 && z >= 178 && z <= 206) {
        const sMask = smoothstep(139, 146, x) * smoothstep(182, 175, x) *
                      smoothstep(178, 184, z) * smoothstep(206, 200, z);
        h = Math.round(lerp(h, GROUND_Y + (n2 > 0.72 ? 1 : 0), sMask));
        if (sMask > 0.3) flags[i] |= FLAG_LAWN_OPEN;
      }

      // Exposed Glacial Bedrock Outcrop #1: Vista Rock (Belvedere Castle pedestal)
      const dVista = Math.hypot((x - 186) / 11.5, (z - 111) / 9.0);
      if (dVista < 1.15) {
        const rockNoise = fbm2D(x * 0.14, z * 0.14, 2, 811) * 2.2;
        const elev = Math.round(lerp(GROUND_Y, 23.5 + rockNoise, smoothstep(1.15, 0.35, dVista)));
        if (elev > h) h = elev;
        if (dVista < 0.92 && h >= GROUND_Y + 2) rockMask[i] = 1;
      }
      // Flat crowned plateau specifically under Belvedere Castle footprint
      if (x >= 179 && x <= 193 && z >= 105 && z <= 116) {
        h = Math.max(h, 23);
        if (x >= 180 && x <= 191 && z >= 106 && z <= 114) h = 23;
        rockMask[i] = 1;
      }

      // Exposed Glacial Bedrock Outcrop #2: Umpire Rock (SW corner)
      const dUmpire = Math.hypot((x - 150) / 8.5, (z - 208.5) / 5.5);
      if (dUmpire < 1.05) {
        const rN = fbm2D(x * 0.17, z * 0.17, 2, 823) * 1.8;
        const elev = Math.round(lerp(GROUND_Y, 20.5 + rN, smoothstep(1.05, 0.25, dUmpire)));
        if (elev > h) h = elev;
        if (dUmpire < 0.85) {
          rockMask[i] = 1;
          flags[i] |= FLAG_STRUCT;
        }
      }

      // Minor scenic bedrock ledges (Rat Rock & Lake north shore rock)
      const dLedge1 = Math.hypot((x - 166) / 6.0, (z - 148) / 3.0);
      const dLedge2 = Math.hypot((x - 204) / 4.2, (z - 148) / 3.2);
      const dLedge3 = Math.hypot((x - 241) / 4.5, (z - 196) / 3.8);
      if (dLedge1 < 0.95 || dLedge2 < 0.92 || dLedge3 < 0.95) {
        h = Math.max(h, GROUND_Y + 2 + (n2 > 0.5 ? 1 : 0));
        rockMask[i] = 1;
      }

      // Flatten Bethesda Terrace & Plaza area so architecture sits crisply
      if (x >= 194 && x <= 226 && z >= 174 && z <= 196) {
        h = z >= 189 ? 19 : GROUND_Y;
        flags[i] |= FLAG_STRUCT;
      }

      // Flatten The Mall promenade
      if (x >= 204 && x <= 216 && z >= 196 && z <= 219) {
        h = z <= 199 ? Math.round(lerp(19, GROUND_Y, (z - 196) / 3)) : GROUND_Y;
        flags[i] |= FLAG_PATH;
      }

      // Keep Loop Drive grade smooth
      const dLoop = distToClosedPolyline(x, z, loopDrivePts);
      if (dLoop < 4.5) {
        h = Math.round(lerp(GROUND_Y, h, smoothstep(2.4, 4.5, dLoop)));
      }
      if (dLoop <= 2.2) {
        h = GROUND_Y;
        flags[i] |= FLAG_ROAD;
      }

      // Check water basins
      const sdRes = reservoirSDF(x, z);
      const sdTur = turtlePondSDF(x, z);
      const sdLak = lakeSDF(x, z);
      const sdPon = pondSDF(x, z);
      const sdMee = meerSDF(x, z);

      let waterSDF = Math.min(sdRes, sdTur, sdLak, sdPon, sdMee);
      const insideIslet = isIslet(x, z) && (sdLak < 0 || sdTur < 0);

      if (waterSDF < 0 && !insideIslet && !(x >= 194 && x <= 226 && z >= 174 && z <= 196)) {
        flags[i] |= FLAG_WATER;
        // Shallow sandy/gravel shelf sloping down for luminous sunrise caustics!
        const depthT = clamp(-waterSDF * 4.2, 0, 1);
        const deepTarget = sdRes < 0 ? 7 : sdLak < 0 ? 8 : 9;
        const bedH = Math.round(lerp(11, deepTarget, depthT));
        bedMap[i] = clamp(bedH, 7, 11);
        h = GROUND_Y; // surrounding shore baseline
      } else if (waterSDF < 0.14 && !insideIslet) {
        // Gentle banked shoreline right around water bodies
        h = Math.min(h, GROUND_Y + (waterSDF > 0.08 ? 1 : 0));
      }

      if (insideIslet) {
        h = GROUND_Y;
        flags[i] &= ~FLAG_WATER;
      }

      // Assign surface material default
      if (rockMask[i]) {
        topBlock[i] = BLOCK.BEDROCK_STONE;
      } else {
        const flowerNoise = fbm2D(x * 0.23, z * 0.23, 2, 919);
        topBlock[i] = flowerNoise > 0.63 ? BLOCK.GRASS_FLOWER : BLOCK.GRASS;
      }

      heightMap[i] = h;
    }
  }

  // Ensure Reservoir bank jogging loop ring is smooth & clear
  for (let z = 39; z <= 100; z++) {
    for (let x = 140; x <= 244; x++) {
      const sd = reservoirSDF(x, z);
      if (sd >= 0 && sd < 0.12) {
        const i = idx(x, z);
        heightMap[i] = GROUND_Y;
        flags[i] &= ~FLAG_WATER;
        flags[i] |= FLAG_PATH;
        topBlock[i] = BLOCK.GRAVEL;
      }
    }
  }

  // Stamp pedestrian footpaths onto flags + topBlock (keep above water handled later by bridges)
  for (const route of pathRoutes) {
    let minX = PX1, maxX = PX0, minZ = PZ1, maxZ = PZ0;
    for (const [px, pz] of route) {
      if (px < minX) minX = px;
      if (px > maxX) maxX = px;
      if (pz < minZ) minZ = pz;
      if (pz > maxZ) maxZ = pz;
    }
    minX = clamp(Math.floor(minX - 3), PX0, PX1);
    maxX = clamp(Math.ceil(maxX + 3), PX0, PX1);
    minZ = clamp(Math.floor(minZ - 3), PZ0, PZ1);
    maxZ = clamp(Math.ceil(maxZ + 3), PZ0, PZ1);
    for (let z = minZ; z <= maxZ; z++) {
      for (let x = minX; x <= maxX; x++) {
        const d = distToPolyline(x, z, route);
        if (d <= 1.25) {
          const i = idx(x, z);
          if (!(flags[i] & FLAG_WATER) && !(flags[i] & FLAG_STRUCT)) {
            flags[i] |= FLAG_PATH;
            if (!(flags[i] & FLAG_ROAD)) {
              topBlock[i] = (x >= 204 && x <= 216 && z >= 196) ? BLOCK.COBBLESTONE : BLOCK.GRAVEL;
            }
          }
        }
      }
    }
  }

  // Transverse Road carved cleanly at z = 99..102 between Reservoir and Vista Rock/Turtle Pond
  for (let z = 99; z <= 102; z++) {
    for (let x = PX0; x <= PX1; x++) {
      const i = idx(x, z);
      flags[i] |= FLAG_ROAD;
      flags[i] &= ~FLAG_WATER;
      heightMap[i] = GROUND_Y;
    }
  }

  // ---------------------------------------------------------------------------
  // 2. Write sculpted terrain, riverbeds, water, loop drive & footpaths
  // ---------------------------------------------------------------------------
  for (let z = PZ0; z <= PZ1; z++) {
    for (let x = PX0; x <= PX1; x++) {
      const i = idx(x, z);
      const isWater = (flags[i] & FLAG_WATER) !== 0;

      if (isWater) {
        const bed = bedMap[i];
        // Clear any leftover terrain above water
        clearColumnAbove(x, z, bed + 1, 28);
        // Sculpt sandy/gravel sloping basin bed
        store.fillBox(x, 1, z, x, Math.max(1, bed - 2), z, BLOCK.BEDROCK_STONE);
        if (bed > 2) store.fillBox(x, Math.max(1, bed - 1), z, x, bed - 1, z, BLOCK.DIRT);
        const bedMat = (bed >= 10 || (x + z) % 5 === 0) ? BLOCK.SAND : BLOCK.GRAVEL;
        store.set(x, bed, z, bedMat);
        // Fill shimmering water up to WATER_LEVEL (12, top rendered at 12.85)
        for (let y = bed + 1; y <= WATER_LEVEL; y++) {
          store.set(x, y, z, BLOCK.WATER);
        }
      } else {
        const h = heightMap[i];
        clearColumnAbove(x, z, h + 1, 40);
        // Solid earth underneath (avoid wiping deep bedrock)
        const baseY = Math.min(h - 2, WATER_LEVEL);
        if (baseY >= 1) {
          store.fillBox(x, 1, z, x, baseY, z, BLOCK.BEDROCK_STONE);
        }
        const rock = rockMask[i] === 1;
        if (rock) {
          store.fillBox(x, Math.max(1, h - 3), z, x, h, z, BLOCK.BEDROCK_STONE);
          // Sprinkle subtle granite texture speckles on glacial outcrops
          if ((hashTiny(x, z) & 7) === 0) store.set(x, h, z, BLOCK.GRANITE);
        } else {
          store.fillBox(x, Math.max(1, h - 2), z, x, h - 1, z, BLOCK.DIRT);
          store.set(x, h, z, topBlock[i]);
        }

        // Paint Loop Drive asphalt with crisp white dashed center line
        if (flags[i] & FLAG_ROAD) {
          // Transverse Road sits sunken at y = 13 (asphalt top 14.0) with retaining walls!
          if (z >= 99 && z <= 102) {
            store.set(x, 13, z, (z === 100 || z === 101) && (x % 6 < 3) ? BLOCK.ASPHALT_LINE_YELLOW : BLOCK.ASPHALT);
            store.set(x, 14, z, BLOCK.AIR);
            if (z === 99 || z === 102) {
              // Subtle stone shoulder curb where not meeting open loop road
              if (x > 138 && x < 244 && (z === 99 || z === 102)) {
                const wallZ = z === 99 ? 98 : 103;
                if (inPark(x, wallZ) && !hasFlag(x, wallZ, FLAG_WATER)) {
                  store.set(x, 14, wallZ, BLOCK.BRIDGE_STONE);
                  store.set(x, 15, wallZ, BLOCK.BRIDGE_STONE);
                }
              }
            }
          } else {
            // Scenic Park Loop Drive flush at y = GROUND_Y (14)
            const dLoop = distToClosedPolyline(x, z, loopDrivePts);
            if (dLoop < 0.55 && ((x + z) % 5 < 2)) {
              store.set(x, GROUND_Y, z, BLOCK.ASPHALT_LINE_WHITE);
            } else {
              store.set(x, GROUND_Y, z, BLOCK.ASPHALT);
            }
            if (dLoop >= 1.85 && dLoop <= 2.3) {
              store.set(x, GROUND_Y, z, BLOCK.GRAVEL);
            }
          }
        }
      }
    }
  }

  // Two charming stone footbridge overpasses across the sunken Transverse Road
  for (const bx0 of [159, 205]) {
    const bx1 = bx0 + 5;
    for (let x = bx0; x <= bx1; x++) {
      for (let z = 98; z <= 103; z++) {
        safeSet(x, 15, z, BLOCK.COBBLESTONE);
        clearColumnAbove(x, z, 16, 20);
      }
      safeSet(x, 16, 98, BLOCK.BRIDGE_STONE);
      safeSet(x, 16, 103, BLOCK.BRIDGE_STONE);
      // Side walls
      safeSet(x, 15, 98, BLOCK.BRIDGE_STONE);
      safeSet(x, 15, 103, BLOCK.BRIDGE_STONE);
      if (x === bx0 || x === bx1) {
        safeSet(x, 16, 98, BLOCK.GRANITE);
        safeSet(x, 17, 98, BLOCK.GRANITE);
        safeSet(x, 16, 103, BLOCK.GRANITE);
        safeSet(x, 17, 103, BLOCK.GRANITE);
        safeSet(x, 18, 98, BLOCK.LAMP_GLOW);
        safeSet(x, 18, 103, BLOCK.LAMP_GLOW);
      }
      // Arch underside framing
      if (x === bx0 || x === bx1) {
        safeSet(x, 14, 99, BLOCK.BRIDGE_STONE);
        safeSet(x, 14, 102, BLOCK.BRIDGE_STONE);
      }
    }
    for (let x = bx0; x <= bx1; x++) {
      for (let z = 98; z <= 103; z++) setFlag(x, z, FLAG_STRUCT);
    }
  }

  // Subtle stone/sandstone rip-rap embankment right along Reservoir water edge
  for (let z = 41; z <= 98; z++) {
    for (let x = 142; x <= 242; x++) {
      const i = idx(x, z);
      if (!(flags[i] & FLAG_WATER)) {
        const adjWater =
          hasFlag(x - 1, z, FLAG_WATER) ||
          hasFlag(x + 1, z, FLAG_WATER) ||
          hasFlag(x, z - 1, FLAG_WATER) ||
          hasFlag(x, z + 1, FLAG_WATER);
        if (adjWater && reservoirSDF(x, z) < 0.08) {
          store.set(x, 13, z, BLOCK.GRANITE);
          store.set(x, 14, z, BLOCK.COBBLESTONE);
          // Delicate Reservoir perimeter fence posts
          if ((x + z) % 3 === 0) {
            store.set(x, 15, z, BLOCK.STEEL_DARK);
          }
          // Periodic warm jogging-loop lamps
          if ((x + z * 2) % 23 === 0) {
            store.set(x, 15, z, BLOCK.STEEL_DARK);
            store.set(x, 16, z, BLOCK.STEEL_DARK);
            store.set(x, 17, z, BLOCK.STEEL_DARK);
            store.set(x, 18, z, BLOCK.LAMP_GLOW);
          }
        }
      }
    }
  }

  // Reservoir North & South Historic Gatehouses (charming granite turret pump houses)
  buildGatehouse(192, 46);
  buildGatehouse(192, 94);

  function buildGatehouse(cx, cz) {
    safeFillBox(cx - 2, 13, cz - 2, cx + 2, 14, cz + 2, BLOCK.GRANITE);
    store.fillHollowBox(cx - 2, 15, cz - 2, cx + 2, 18, cz + 2, BLOCK.LIMESTONE, BLOCK.GRANITE, BLOCK.BRIDGE_STONE);
    // Corner rusticated pilasters
    for (const dx of [-2, 2]) {
      for (const dz of [-2, 2]) {
        safeFillBox(cx + dx, 15, cz + dz, cx + dx, 19, cz + dz, BLOCK.GRANITE);
      }
    }
    // Arched glowing windows
    safeSet(cx, 16, cz - 2, BLOCK.WINDOW_LIT_WARM);
    safeSet(cx, 16, cz + 2, BLOCK.WINDOW_LIT_WARM);
    safeSet(cx - 2, 16, cz, BLOCK.WINDOW_LIT_WARM);
    safeSet(cx + 2, 16, cz, BLOCK.WINDOW_LIT_WARM);
    // Copper patina pitched roof cap
    safeFillBox(cx - 2, 19, cz - 2, cx + 2, 19, cz + 2, BLOCK.COPPER_PATINA);
    safeFillBox(cx - 1, 20, cz - 1, cx + 1, 20, cz + 1, BLOCK.COPPER_PATINA);
    safeSet(cx, 21, cz, BLOCK.GOLD_METAL);
    for (let x = cx - 3; x <= cx + 3; x++) {
      for (let z = cz - 3; z <= cz + 3; z++) setFlag(x, z, FLAG_STRUCT);
    }
  }

  // ---------------------------------------------------------------------------
  // 3. Perimeter Low Stone Park Wall & Grand Entrances (all 4 sides)
  // ---------------------------------------------------------------------------
  const southGates = [[136, 142], [160, 166], [205, 215], [240, 246]];
  const northGates = [[140, 146], [188, 196], [234, 240]];
  const westGates = [[42, 48], [94, 104], [132, 138], [178, 184], [208, 214]];
  const eastGates = [[42, 48], [94, 104], [132, 138], [168, 174], [206, 212]];

  const inRanges = (v, ranges) => ranges.some(([a, b]) => v >= a && v <= b);

  // North & South Walls
  for (let x = PX0; x <= PX1; x++) {
    // North (z = PZ0)
    if (!inRanges(x, northGates)) {
      const h = getH(x, PZ0);
      safeSet(x, h, PZ0, BLOCK.GRANITE);
      safeSet(x, h + 1, PZ0, BLOCK.SANDSTONE);
      safeSet(x, h + 2, PZ0, (x % 8 === 0) ? BLOCK.GRANITE : BLOCK.AIR);
    } else {
      safeSet(x, GROUND_Y, PZ0, BLOCK.COBBLESTONE);
      clearColumnAbove(x, PZ0, GROUND_Y + 1, 22);
    }
    // South (z = PZ1)
    if (!inRanges(x, southGates)) {
      const h = getH(x, PZ1);
      safeSet(x, h, PZ1, BLOCK.GRANITE);
      safeSet(x, h + 1, PZ1, BLOCK.SANDSTONE);
      safeSet(x, h + 2, PZ1, (x % 8 === 0) ? BLOCK.GRANITE : BLOCK.AIR);
    } else {
      safeSet(x, GROUND_Y, PZ1, BLOCK.COBBLESTONE);
      clearColumnAbove(x, PZ1, GROUND_Y + 1, 22);
    }
  }

  // West & East Walls
  for (let z = PZ0; z <= PZ1; z++) {
    if (!inRanges(z, westGates)) {
      const h = getH(PX0, z);
      safeSet(PX0, h, z, BLOCK.GRANITE);
      safeSet(PX0, h + 1, z, BLOCK.SANDSTONE);
      safeSet(PX0, h + 2, z, (z % 8 === 0) ? BLOCK.GRANITE : BLOCK.AIR);
    } else {
      safeSet(PX0, GROUND_Y, z, BLOCK.COBBLESTONE);
      clearColumnAbove(PX0, z, GROUND_Y + 1, 22);
    }
    if (!inRanges(z, eastGates)) {
      const h = getH(PX1, z);
      safeSet(PX1, h, z, BLOCK.GRANITE);
      safeSet(PX1, h + 1, z, BLOCK.SANDSTONE);
      safeSet(PX1, h + 2, z, (z % 8 === 0) ? BLOCK.GRANITE : BLOCK.AIR);
    } else {
      safeSet(PX1, GROUND_Y, z, BLOCK.COBBLESTONE);
      clearColumnAbove(PX1, z, GROUND_Y + 1, 22);
    }
  }

  // Grand entrance stone piers & glowing vintage lanterns
  const buildGatePier = (x, z, tall = false) => {
    const topY = tall ? GROUND_Y + 5 : GROUND_Y + 4;
    safeFillBox(x, GROUND_Y, z, x, topY, z, BLOCK.GRANITE);
    safeSet(x, GROUND_Y + 1, z, BLOCK.SANDSTONE);
    safeSet(x, GROUND_Y + 2, z, BLOCK.SANDSTONE);
    safeSet(x, topY, z, BLOCK.LIMESTONE);
    safeSet(x, topY + 1, z, BLOCK.LAMP_GLOW);
    setFlag(x, z, FLAG_STRUCT);
  };
  for (const [a, b] of southGates) {
    const isMain = a === 205;
    buildGatePier(a - 1, PZ1, isMain);
    buildGatePier(b + 1, PZ1, isMain);
  }
  for (const [a, b] of northGates) {
    buildGatePier(a - 1, PZ0, a === 188);
    buildGatePier(b + 1, PZ0, a === 188);
  }
  for (const [a, b] of westGates) {
    buildGatePier(PX0, a - 1, a === 178);
    buildGatePier(PX0, b + 1, a === 178);
  }
  for (const [a, b] of eastGates) {
    buildGatePier(PX1, a - 1, a === 168);
    buildGatePier(PX1, b + 1, a === 168);
  }

  // ---------------------------------------------------------------------------
  // 4. Belvedere Castle on Vista Rock (x = 178..194, z = 104..118)
  // ---------------------------------------------------------------------------
  buildBelvedereCastle();

  function buildBelvedereCastle() {
    // Flag footprint & clear sky around castle
    for (let x = 178; x <= 195; x++) {
      for (let z = 104; z <= 118; z++) {
        setFlag(x, z, FLAG_STRUCT);
      }
    }

    // Dramatic stone cliff reinforcement facing Turtle Pond (east side)
    for (let z = 106; z <= 116; z++) {
      for (let x = 191; x <= 195; x++) {
        if (!hasFlag(x, z, FLAG_WATER)) {
          const top = x <= 192 ? 23 : x === 193 ? 20 : 17;
          safeFillBox(x, WATER_LEVEL, z, x, top, z, BLOCK.BEDROCK_STONE);
          if ((x + z) % 3 === 0) safeSet(x, top, z, BLOCK.GRANITE);
        }
      }
    }

    // Observation terrace overlooking Turtle Pond (y = 23)
    safeFillBox(180, 22, 106, 193, 23, 115, BLOCK.GRANITE);
    safeFillBox(180, 23, 106, 193, 23, 115, BLOCK.COBBLESTONE);
    // Crenellated stone parapet around terrace edge
    for (let z = 106; z <= 115; z++) {
      safeSet(193, 24, z, BLOCK.LIMESTONE);
      if (z % 2 === 0) safeSet(193, 25, z, BLOCK.LIMESTONE);
    }
    for (let x = 180; x <= 193; x++) {
      safeSet(x, 24, 106, BLOCK.LIMESTONE);
      safeSet(x, 24, 115, BLOCK.LIMESTONE);
      if (x % 2 === 0) {
        safeSet(x, 25, 106, BLOCK.LIMESTONE);
        safeSet(x, 25, 115, BLOCK.LIMESTONE);
      }
    }
    // Glowing terrace corner lanterns
    safeSet(193, 25, 106, BLOCK.LAMP_GLOW);
    safeSet(193, 25, 115, BLOCK.LAMP_GLOW);

    // Main Gothic fortress hall (x = 182..189, z = 107..113, y = 24..30)
    store.fillHollowBox(182, 24, 107, 189, 30, 113, BLOCK.LIMESTONE, BLOCK.GRANITE, BLOCK.GRANITE);
    // Subtle granite ashlar quoins & base plinth
    for (const dx of [182, 189]) {
      for (const dz of [107, 113]) {
        safeFillBox(dx, 24, dz, dx, 30, dz, BLOCK.GRANITE);
      }
    }
    // Arched Gothic warm-lit windows facing Turtle Pond & South/North
    for (const wx of [184, 187]) {
      safeSet(wx, 26, 107, BLOCK.WINDOW_LIT_WARM);
      safeSet(wx, 27, 107, BLOCK.GLASS_DARK);
      safeSet(wx, 26, 113, BLOCK.WINDOW_LIT_WARM);
      safeSet(wx, 27, 113, BLOCK.GLASS_DARK);
    }
    for (const wz of [109, 111]) {
      safeSet(189, 26, wz, BLOCK.WINDOW_LIT_WARM);
      safeSet(189, 27, wz, BLOCK.WINDOW_LIT_WARM);
      safeSet(182, 26, wz, BLOCK.WINDOW_LIT_WARM);
      safeSet(182, 27, wz, BLOCK.GLASS_DARK);
    }
    // Main roof crenellations
    for (let x = 182; x <= 189; x++) {
      safeSet(x, 31, 107, BLOCK.LIMESTONE);
      safeSet(x, 31, 113, BLOCK.LIMESTONE);
      if (x % 2 === 0) {
        safeSet(x, 32, 107, BLOCK.GRANITE);
        safeSet(x, 32, 113, BLOCK.GRANITE);
      }
    }
    for (let z = 107; z <= 113; z++) {
      safeSet(182, 31, z, BLOCK.LIMESTONE);
      safeSet(189, 31, z, BLOCK.LIMESTONE);
    }
    // Pitched slate-grey crest inside battlements
    safeFillBox(183, 31, 108, 188, 31, 112, BLOCK.CONCRETE_DARK);
    safeFillBox(184, 32, 109, 187, 32, 111, BLOCK.COPPER_PATINA);

    // Grand Corner Watchtower Turret (x = 180..184, z = 106..110, soaring to y = 39!)
    store.fillHollowBox(180, 24, 106, 184, 37, 110, BLOCK.LIMESTONE, BLOCK.GRANITE, BLOCK.CONCRETE_DARK);
    // Corner buttresses
    for (const tx of [180, 184]) {
      for (const tz of [106, 110]) {
        safeFillBox(tx, 24, tz, tx, 38, tz, BLOCK.GRANITE);
      }
    }
    // Warm lookout lantern windows near apex
    safeSet(182, 34, 106, BLOCK.WINDOW_LIT_WARM);
    safeSet(182, 35, 106, BLOCK.WINDOW_LIT_WARM);
    safeSet(182, 34, 110, BLOCK.WINDOW_LIT_WARM);
    safeSet(182, 35, 110, BLOCK.WINDOW_LIT_WARM);
    safeSet(180, 34, 108, BLOCK.WINDOW_LIT_WARM);
    safeSet(184, 34, 108, BLOCK.WINDOW_LIT_WARM);
    safeSet(184, 35, 108, BLOCK.WINDOW_LIT_WARM);
    // Mid-height slit windows
    safeSet(180, 29, 108, BLOCK.GLASS_DARK);
    safeSet(182, 29, 106, BLOCK.GLASS_DARK);
    // Corbeled overhanging battlement crown (y = 37..39)
    safeFillBox(179, 37, 105, 185, 37, 111, BLOCK.GRANITE);
    for (let x = 179; x <= 185; x++) {
      safeSet(x, 38, 105, BLOCK.LIMESTONE);
      safeSet(x, 38, 111, BLOCK.LIMESTONE);
      if (x % 2 === 1) {
        safeSet(x, 39, 105, BLOCK.LIMESTONE);
        safeSet(x, 39, 111, BLOCK.LIMESTONE);
      }
    }
    for (let z = 105; z <= 111; z++) {
      safeSet(179, 38, z, BLOCK.LIMESTONE);
      safeSet(185, 38, z, BLOCK.LIMESTONE);
      if (z % 2 === 1) {
        safeSet(179, 39, z, BLOCK.LIMESTONE);
        safeSet(185, 39, z, BLOCK.LIMESTONE);
      }
    }
    // Conical copper-patina finial spire + flagstaff
    safeFillBox(181, 38, 107, 183, 38, 109, BLOCK.COPPER_PATINA);
    safeSet(182, 39, 108, BLOCK.COPPER_PATINA);
    safeFillBox(182, 40, 108, 182, 43, 108, BLOCK.STEEL_DARK);
    safeSet(182, 44, 108, BLOCK.GOLD_METAL);
    safeSet(183, 42, 108, BLOCK.AWNING_RED);
    safeSet(184, 42, 108, BLOCK.AWNING_RED);

    // Secondary East Loggia Turret (x = 188..191, z = 111..114, y = 24..34)
    store.fillHollowBox(188, 24, 111, 191, 33, 114, BLOCK.LIMESTONE, BLOCK.GRANITE, BLOCK.COPPER_PATINA);
    safeSet(191, 29, 112, BLOCK.WINDOW_LIT_WARM);
    safeSet(191, 29, 113, BLOCK.WINDOW_LIT_WARM);
    safeSet(189, 29, 114, BLOCK.WINDOW_LIT_WARM);
    for (let x = 188; x <= 191; x++) {
      safeSet(x, 34, 111, BLOCK.GRANITE);
      safeSet(x, 34, 114, BLOCK.GRANITE);
    }
    safeSet(191, 34, 112, BLOCK.LAMP_GLOW);
    safeSet(190, 35, 112, BLOCK.COPPER_PATINA);
    safeSet(190, 36, 112, BLOCK.GOLD_METAL);

    // Grand castle stone stair descending west down Vista Rock
    for (let step = 0; step < 9; step++) {
      const sx = 179 - step;
      const sy = 23 - step;
      if (sy < GROUND_Y) break;
      safeFillBox(sx, GROUND_Y, 110, sx, sy, 112, BLOCK.GRANITE);
      safeSet(sx, sy, 111, BLOCK.COBBLESTONE);
      safeSet(sx, sy + 1, 110, BLOCK.BRIDGE_STONE);
      safeSet(sx, sy + 1, 112, BLOCK.BRIDGE_STONE);
      clearColumnAbove(sx, 111, sy + 1, sy + 4);
    }

    // Small timber Turtle Pond viewing deck on east shore
    safeFillBox(224, GROUND_Y, 110, 228, GROUND_Y, 116, BLOCK.WOOD_PLANKS);
    safeFillBox(223, WATER_LEVEL - 1, 111, 223, GROUND_Y, 111, BLOCK.OAK_LOG);
    safeFillBox(223, WATER_LEVEL - 1, 115, 223, GROUND_Y, 115, BLOCK.OAK_LOG);
    safeSet(224, GROUND_Y + 1, 110, BLOCK.LAMP_GLOW);
    safeSet(224, GROUND_Y + 1, 116, BLOCK.LAMP_GLOW);
  }

  // ---------------------------------------------------------------------------
  // 5. Bow Bridge (Iconic pale-stone & cast-iron arch over The Lake!)
  // ---------------------------------------------------------------------------
  buildBowBridge();

  function buildBowBridge() {
    const cx = 192;
    const z0 = 153;
    const z1 = 169;
    const span = z1 - z0;

    for (let z = z0; z <= z1; z++) {
      const t = (z - z0) / span; // 0..1
      const arch = Math.sin(t * Math.PI); // 0..1..0
      const deckY = Math.round(GROUND_Y + arch * 3.4); // rises gracefully from 14 -> 17!

      for (let x = cx - 3; x <= cx + 3; x++) {
        setFlag(x, z, FLAG_STRUCT);
        // Clear space above bridge deck
        clearColumnAbove(x, z, deckY + 1, deckY + 8);
        // Clear water headroom below arch over the channel
        if (z >= z0 + 2 && z <= z1 - 2) {
          for (let y = WATER_LEVEL + 1; y < deckY - 1; y++) {
            safeSet(x, y, z, BLOCK.AIR);
          }
        }
        // Deck surface (warm pale sandstone walkway with cobble edge)
        const isEdge = x === cx - 3 || x === cx + 3;
        safeSet(x, deckY, z, isEdge ? BLOCK.LIMESTONE : (z % 2 === 0 ? BLOCK.MARBLE : BLOCK.SANDSTONE));
        // Graceful arch underside rib
        if (isEdge) {
          safeSet(x, deckY - 1, z, BLOCK.LIMESTONE);
          // Delicate dark iron/marble balustrade railing
          safeSet(x, deckY + 1, z, (z % 2 === 0) ? BLOCK.MARBLE : BLOCK.STEEL_DARK);
        } else if (deckY > GROUND_Y) {
          safeSet(x, deckY - 1, z, BLOCK.BRIDGE_STONE);
        }
      }

      // Abutment piers anchoring into both shores
      if (z === z0 || z === z1) {
        for (const px of [cx - 3, cx + 3]) {
          safeFillBox(px, WATER_LEVEL, z, px, deckY + 2, z, BLOCK.LIMESTONE);
          safeSet(px, deckY + 3, z, BLOCK.LAMP_GLOW);
        }
      }
      // Mid-span decorative twin cast-iron globe lamps
      if (z === 161) {
        safeSet(cx - 3, deckY + 2, z, BLOCK.STEEL_DARK);
        safeSet(cx - 3, deckY + 3, z, BLOCK.LAMP_GLOW);
        safeSet(cx + 3, deckY + 2, z, BLOCK.STEEL_DARK);
        safeSet(cx + 3, deckY + 3, z, BLOCK.LAMP_GLOW);
      }
    }
    // Bridge bank stone aprons connecting smoothly to footpaths
    safeFillBox(cx - 2, GROUND_Y, z0 - 1, cx + 2, GROUND_Y, z0 - 1, BLOCK.COBBLESTONE);
    safeFillBox(cx - 2, GROUND_Y, z1 + 1, cx + 2, GROUND_Y, z1 + 1, BLOCK.COBBLESTONE);
  }

  // Loeb Boathouse waterfront pavilion & moored rowboats on east Lake shore
  buildBoathouseAndBoats();

  function buildBoathouseAndBoats() {
    const bx0 = 230;
    const bx1 = 237;
    const bz0 = 158;
    const bz1 = 166;
    for (let x = bx0 - 2; x <= bx1 + 1; x++) {
      for (let z = bz0 - 1; z <= bz1 + 1; z++) setFlag(x, z, FLAG_STRUCT);
    }
    // Timber dock overhanging water edge
    safeFillBox(bx0 - 2, GROUND_Y, bz0, bx1, GROUND_Y, bz1, BLOCK.WOOD_PLANKS);
    for (const pz of [bz0, bz0 + 4, bz1]) {
      safeFillBox(bx0 - 2, WATER_LEVEL - 2, pz, bx0 - 2, GROUND_Y, pz, BLOCK.OAK_LOG);
    }
    // Charming green-awning pavilion behind dock
    store.fillHollowBox(bx0 + 2, GROUND_Y + 1, bz0 + 1, bx1, GROUND_Y + 4, bz1 - 1, BLOCK.WOOD_PLANKS, BLOCK.WOOD_PLANKS, BLOCK.COPPER_PATINA);
    safeFillBox(bx0 + 2, GROUND_Y + 5, bz0 + 1, bx1, GROUND_Y + 5, bz1 - 1, BLOCK.COPPER_PATINA);
    // Warm waterfront windows & striped awning overhang
    for (let z = bz0 + 2; z <= bz1 - 2; z++) {
      safeSet(bx0 + 2, GROUND_Y + 2, z, BLOCK.WINDOW_LIT_WARM);
      safeSet(bx0 + 1, GROUND_Y + 3, z, z % 2 === 0 ? BLOCK.AWNING_GREEN : BLOCK.MARBLE);
    }
    safeSet(bx0 - 2, GROUND_Y + 1, bz0, BLOCK.LAMP_GLOW);
    safeSet(bx0 - 2, GROUND_Y + 1, bz1, BLOCK.LAMP_GLOW);

    // Classic wooden rowboats floating gently on The Lake!
    const boats = [
      [178, 160, 0],
      [205, 161, 1],
      [219, 167, 0],
      [226, 163, 1],
    ];
    for (const [bx, bz, dir] of boats) {
      if (dir === 0) {
        safeFillBox(bx - 1, WATER_LEVEL + 1, bz, bx + 1, WATER_LEVEL + 1, bz, BLOCK.WOOD_PLANKS);
        safeSet(bx, WATER_LEVEL + 1, bz, BLOCK.AWNING_RED);
      } else {
        safeFillBox(bx, WATER_LEVEL + 1, bz - 1, bx, WATER_LEVEL + 1, bz + 1, BLOCK.WOOD_PLANKS);
        safeSet(bx, WATER_LEVEL + 1, bz, BLOCK.AWNING_GREEN);
      }
      setFlag(bx, bz, FLAG_STRUCT);
    }
  }

  // ---------------------------------------------------------------------------
  // 6. Bethesda Terrace, Grand Staircases & Angel of the Waters Fountain
  // ---------------------------------------------------------------------------
  buildBethesdaTerrace();

  function buildBethesdaTerrace() {
    const cx = 210;
    const x0 = 194;
    const x1 = 226;
    const zPlaza0 = 174;
    const zPlaza1 = 186;
    const zUpper0 = 189;
    const zUpper1 = 196;

    // Lower waterfront esplanade (checkered sandstone & marble at y = 14)
    for (let x = x0; x <= x1; x++) {
      for (let z = zPlaza0; z <= zPlaza1; z++) {
        setFlag(x, z, FLAG_STRUCT);
        clearColumnAbove(x, z, GROUND_Y + 1, 34);
        safeFillBox(x, WATER_LEVEL - 1, z, x, GROUND_Y - 1, z, BLOCK.SANDSTONE);
        const pattern = ((x + z) % 2 === 0) ? BLOCK.SANDSTONE : BLOCK.MARBLE;
        const border = x === x0 || x === x1 || z === zPlaza0;
        safeSet(x, GROUND_Y, z, border ? BLOCK.LIMESTONE : pattern);
      }
    }

    // Lakefront stone balustrade parapet along z = zPlaza0 (with central lakeside viewing steps!)
    for (let x = x0; x <= x1; x++) {
      safeFillBox(x, WATER_LEVEL - 2, zPlaza0 - 1, x, GROUND_Y, zPlaza0 - 1, BLOCK.SANDSTONE);
      if (Math.abs(x - cx) <= 4) {
        // Gentle waterfront rim overlooking water
        safeSet(x, GROUND_Y, zPlaza0 - 1, BLOCK.MARBLE);
      } else {
        safeSet(x, GROUND_Y + 1, zPlaza0, BLOCK.SANDSTONE);
        if (x % 4 === 0) {
          safeSet(x, GROUND_Y + 1, zPlaza0, BLOCK.LIMESTONE);
          safeSet(x, GROUND_Y + 2, zPlaza0, BLOCK.LIMESTONE);
        }
      }
    }
    // Grand lakefront lamp urns
    for (const lx of [195, 204, 216, 225]) {
      safeSet(lx, GROUND_Y + 2, zPlaza0, BLOCK.SANDSTONE);
      safeSet(lx, GROUND_Y + 3, zPlaza0, BLOCK.LAMP_GLOW);
    }

    // Centerpiece Bethesda Fountain (centered at cx=210, cz=180)
    const fcz = 180;
    for (let x = cx - 5; x <= cx + 5; x++) {
      for (let z = fcz - 5; z <= fcz + 5; z++) {
        const d = Math.hypot(x - cx, z - fcz);
        if (d <= 4.7 && d >= 3.6) {
          // Carved octagonal marble fountain rim
          safeSet(x, GROUND_Y + 1, z, BLOCK.MARBLE);
        } else if (d < 3.6) {
          // Turquoise sparkling basin water
          safeSet(x, GROUND_Y, z, BLOCK.SUBWAY_TILE);
          safeSet(x, GROUND_Y + 1, z, BLOCK.WATER);
        }
      }
    }
    // Central sculpted pedestal & tiered catch basin
    safeFillBox(cx - 1, GROUND_Y + 1, fcz - 1, cx + 1, GROUND_Y + 2, fcz + 1, BLOCK.SANDSTONE);
    safeSet(cx, GROUND_Y + 3, fcz, BLOCK.MARBLE);
    safeFillBox(cx - 2, GROUND_Y + 4, fcz - 2, cx + 2, GROUND_Y + 4, fcz + 2, BLOCK.MARBLE);
    // Corner cutouts for graceful octagonal catch basin
    safeSet(cx - 2, GROUND_Y + 4, fcz - 2, BLOCK.AIR);
    safeSet(cx + 2, GROUND_Y + 4, fcz - 2, BLOCK.AIR);
    safeSet(cx - 2, GROUND_Y + 4, fcz + 2, BLOCK.AIR);
    safeSet(cx + 2, GROUND_Y + 4, fcz + 2, BLOCK.AIR);
    // Water jets & cascades tumbling into lower basin
    safeSet(cx, GROUND_Y + 5, fcz, BLOCK.WATER);
    safeSet(cx - 1, GROUND_Y + 4, fcz, BLOCK.WATER);
    safeSet(cx + 1, GROUND_Y + 4, fcz, BLOCK.WATER);
    safeSet(cx, GROUND_Y + 4, fcz - 1, BLOCK.WATER);
    safeSet(cx, GROUND_Y + 4, fcz + 1, BLOCK.WATER);
    safeSet(cx - 2, GROUND_Y + 3, fcz, BLOCK.WATER);
    safeSet(cx + 2, GROUND_Y + 3, fcz, BLOCK.WATER);
    safeSet(cx, GROUND_Y + 3, fcz - 2, BLOCK.WATER);
    safeSet(cx, GROUND_Y + 3, fcz + 2, BLOCK.WATER);
    // Golden-Bronze "Angel of the Waters" voxel statue at the apex!
    safeSet(cx, GROUND_Y + 5, fcz, BLOCK.GOLD_METAL);
    safeSet(cx, GROUND_Y + 6, fcz, BLOCK.GOLD_METAL);
    safeSet(cx, GROUND_Y + 7, fcz, BLOCK.GOLD_METAL);
    safeSet(cx, GROUND_Y + 8, fcz, BLOCK.GOLD_METAL); // torso & raised head
    // Outstretched gilded angel wings!
    safeSet(cx - 1, GROUND_Y + 7, fcz, BLOCK.GOLD_METAL);
    safeSet(cx + 1, GROUND_Y + 7, fcz, BLOCK.GOLD_METAL);
    safeSet(cx - 2, GROUND_Y + 8, fcz, BLOCK.GOLD_METAL);
    safeSet(cx + 2, GROUND_Y + 8, fcz, BLOCK.GOLD_METAL);
    safeSet(cx - 3, GROUND_Y + 9, fcz, BLOCK.GOLD_METAL);
    safeSet(cx + 3, GROUND_Y + 9, fcz, BLOCK.GOLD_METAL);
    // Subtle sunlit halo glow accent behind head
    safeSet(cx, GROUND_Y + 9, fcz, BLOCK.LAMP_GLOW);

    // Monumental Upper Promenade Terrace (y = 19) & Arcaded Underpass Tunnel
    for (let x = x0; x <= x1; x++) {
      for (let z = 187; z <= zUpper1; z++) {
        setFlag(x, z, FLAG_STRUCT);
        clearColumnAbove(x, z, 20, 34);
        // Upper terrace deck
        safeSet(x, 19, z, ((x + z) % 2 === 0) ? BLOCK.SANDSTONE : BLOCK.MARBLE);
        // Retaining front wall overlooking fountain (with open arcade arches in middle!)
        const inArcade = x >= 203 && x <= 217 && z >= 187 && z <= 193;
        if (!inArcade) {
          safeFillBox(x, GROUND_Y, z, x, 18, z, BLOCK.SANDSTONE);
        }
      }
    }

    // Hollow Arcaded Terrace Tunnel (3 grand bays facing Bethesda Fountain!)
    for (let x = 203; x <= 217; x++) {
      for (let z = 187; z <= 193; z++) {
        safeFillBox(x, GROUND_Y + 1, z, x, 18, z, BLOCK.AIR);
        safeSet(x, GROUND_Y, z, BLOCK.MARBLE);
        // Ornate warm glowing vaulted ceiling (Minton tile tribute!)
        safeSet(x, 19, z, (x % 4 === 0 || z === 190) ? BLOCK.TERRACOTTA : BLOCK.SANDSTONE);
      }
    }
    // Arcade pillars separating 3 grand arches (x=203, 207, 213, 217)
    for (const px of [203, 207, 213, 217]) {
      safeFillBox(px, GROUND_Y + 1, 187, px, 18, 187, BLOCK.SANDSTONE);
      safeFillBox(px, GROUND_Y + 1, 193, px, 18, 193, BLOCK.SANDSTONE);
      safeSet(px, GROUND_Y + 1, 187, BLOCK.GRANITE);
      safeSet(px, 18, 187, BLOCK.MARBLE);
    }
    // Warm hanging lanterns inside the vaulted arcade
    for (const lx of [205, 210, 215]) {
      safeSet(lx, 18, 190, BLOCK.LAMP_GLOW);
      safeSet(lx, 17, 187, BLOCK.LAMP_GLOW);
    }
    // Back arcade recessed warm lit panels
    for (let x = 204; x <= 216; x++) {
      safeSet(x, GROUND_Y + 1, 194, BLOCK.SANDSTONE);
      safeSet(x, GROUND_Y + 2, 194, (x % 3 === 0) ? BLOCK.TERRACOTTA : BLOCK.SANDSTONE);
      safeSet(x, GROUND_Y + 3, 194, BLOCK.SANDSTONE);
    }

    // Upper Terrace overlooking balustrade (y = 20)
    for (let x = x0; x <= x1; x++) {
      if ((x >= 196 && x <= 201) || (x >= 219 && x <= 224)) continue; // stair openings
      safeSet(x, 20, 187, BLOCK.SANDSTONE);
      if (x % 5 === 0) {
        safeSet(x, 21, 187, BLOCK.LIMESTONE);
        safeSet(x, 22, 187, BLOCK.LAMP_GLOW);
      }
    }

    // Twin Grand Symmetrical Staircases (West: 196..201, East: 219..224)
    const stairSets = [[196, 201], [219, 224]];
    for (const [sx0, sx1] of stairSets) {
      for (let step = 0; step <= 5; step++) {
        const z = 186 + step; // z=186 (y=14) climbs up to z=191 (y=19)
        const sy = GROUND_Y + step;
        for (let x = sx0; x <= sx1; x++) {
          safeFillBox(x, GROUND_Y, z, x, sy, z, BLOCK.SANDSTONE);
          safeSet(x, sy, z, BLOCK.MARBLE);
          clearColumnAbove(x, z, sy + 1, 24);
        }
        // Flanking sculpted sandstone balustrades
        safeSet(sx0 - 1, sy + 1, z, BLOCK.LIMESTONE);
        safeSet(sx1 + 1, sy + 1, z, BLOCK.LIMESTONE);
      }
      safeSet(sx0 - 1, GROUND_Y + 2, 186, BLOCK.LAMP_GLOW);
      safeSet(sx1 + 1, GROUND_Y + 2, 186, BLOCK.LAMP_GLOW);
    }

    // Monumental south steps down from Upper Terrace onto The Mall
    for (let step = 0; step <= 4; step++) {
      const z = zUpper1 + step;
      const sy = 19 - step;
      for (let x = 205; x <= 215; x++) {
        safeFillBox(x, GROUND_Y, z, x, sy, z, BLOCK.SANDSTONE);
        safeSet(x, sy, z, BLOCK.COBBLESTONE);
        clearColumnAbove(x, z, sy + 1, 24);
      }
    }
  }

  // ---------------------------------------------------------------------------
  // 7. Gapstow Bridge over The Pond (SE corner facing Midtown skyline!)
  // ---------------------------------------------------------------------------
  buildGapstowBridge();

  function buildGapstowBridge() {
    const cx = 229;
    const z0 = 202;
    const z1 = 214;
    const span = z1 - z0;

    for (let z = z0; z <= z1; z++) {
      const t = (z - z0) / span;
      const arch = Math.sin(t * Math.PI);
      const deckY = Math.round(GROUND_Y + arch * 3.0);
      for (let x = cx - 2; x <= cx + 2; x++) {
        setFlag(x, z, FLAG_STRUCT);
        clearColumnAbove(x, z, deckY + 1, deckY + 6);
        if (z >= z0 + 2 && z <= z1 - 2) {
          for (let y = WATER_LEVEL + 1; y < deckY - 1; y++) {
            safeSet(x, y, z, BLOCK.AIR);
          }
        }
        const edge = x === cx - 2 || x === cx + 2;
        safeSet(x, deckY, z, BLOCK.COBBLESTONE);
        if (edge) {
          safeSet(x, deckY - 1, z, BLOCK.BRIDGE_STONE);
          safeSet(x, deckY + 1, z, BLOCK.BRIDGE_STONE);
          if (z === z0 + 1 || z === z1 - 1) {
            safeSet(x, deckY + 2, z, BLOCK.LAMP_GLOW);
          }
        } else if (deckY > GROUND_Y) {
          safeSet(x, deckY - 1, z, BLOCK.BRIDGE_STONE);
        }
      }
    }
    // Draped green ivy / autumn leaf accents clinging to rustic bridge stone sides
    for (const [ix, iy, iz, leaf] of [
      [cx - 3, 15, 206, BLOCK.AUTUMN_LEAVES_RED],
      [cx - 3, 16, 207, BLOCK.OAK_LEAVES],
      [cx + 3, 15, 208, BLOCK.AUTUMN_LEAVES_GOLD],
      [cx + 3, 16, 209, BLOCK.OAK_LEAVES],
    ]) {
      safeSet(ix, iy, iz, leaf);
    }
  }

  // ---------------------------------------------------------------------------
  // 8. Great Lawn Baseball Diamonds, Picnic Blankets, Benches & Park Lamps
  // ---------------------------------------------------------------------------
  // Two subtle iconic sandy baseball infield diamonds on the Great Lawn
  buildBaseballDiamond(153, 127);
  buildBaseballDiamond(168, 127);

  function buildBaseballDiamond(cx, cz) {
    for (let x = cx - 4; x <= cx + 4; x++) {
      for (let z = cz - 4; z <= cz + 4; z++) {
        const manh = Math.abs(x - cx) + Math.abs(z - cz);
        if (manh >= 2 && manh <= 4) {
          const h = getH(x, z);
          safeSet(x, h, z, BLOCK.SAND);
          setFlag(x, z, FLAG_LAWN_OPEN);
        }
        // Subtle white home/first/second/third bases
        if ((x === cx && z === cz + 3) || (x === cx + 3 && z === cz) ||
            (x === cx && z === cz - 3) || (x === cx - 3 && z === cz)) {
          safeSet(x, getH(x, z), z, BLOCK.MARBLE);
        }
      }
    }
  }

  // Scatter vibrant checkered picnic blankets across Sheep Meadow & Great Lawn
  const picnicSpots = [
    // Sheep Meadow (sun-drenched southern expanse)
    [146, 184], [154, 188], [163, 183], [171, 189], [149, 196], [158, 199],
    [167, 195], [175, 198], [153, 192], [161, 190], [170, 201], [143, 191],
    // Great Lawn
    [147, 137], [156, 141], [165, 138], [172, 142], [152, 145], [162, 145],
    [145, 118], [168, 118],
  ];
  for (const [px, pz] of picnicSpots) {
    if (hasFlag(px, pz, FLAG_WATER | FLAG_ROAD | FLAG_STRUCT)) continue;
    const h = getH(px, pz);
    safeSet(px, h + 1, pz, BLOCK.PICNIC_CLOTH);
    safeSet(px + 1, h + 1, pz, BLOCK.PICNIC_CLOTH);
    safeSet(px, h + 1, pz + 1, BLOCK.PICNIC_CLOTH);
    safeSet(px + 1, h + 1, pz + 1, BLOCK.PICNIC_CLOTH);
    setFlag(px, pz, FLAG_TREE_PAD);
    setFlag(px + 1, pz + 1, FLAG_TREE_PAD);
  }

  // Classic wooden park benches along The Mall, Bethesda, Lake, Pond & Lawns
  const placeBench = (x, z) => {
    if (!inPark(x, z) || hasFlag(x, z, FLAG_WATER | FLAG_ROAD)) return;
    const h = getH(x, z);
    safeSet(x, h + 1, z, BLOCK.WOOD_PLANKS);
    safeSet(x + 1, h + 1, z, BLOCK.WOOD_PLANKS);
    setFlag(x, z, FLAG_TREE_PAD);
    setFlag(x + 1, z, FLAG_TREE_PAD);
  };
  for (let z = 200; z <= 216; z += 4) {
    placeBench(205, z);
    placeBench(214, z);
  }
  const extraBenches = [
    [146, 174], [156, 174], [166, 174], [176, 173],
    [197, 176], [222, 176], [198, 184], [221, 184],
    [220, 200], [238, 200], [238, 216], [160, 148],
    [172, 148], [148, 205], [166, 206], [176, 184],
    [206, 126], [220, 125], [170, 99], [216, 99],
  ];
  for (const [bx, bz] of extraBenches) placeBench(bx, bz);

  // Vintage glowing park lamps along Loop Drive, Mall & scenic junctions
  const placeLamp = (x, z) => {
    if (!inPark(x, z) || hasFlag(x, z, FLAG_WATER)) return;
    const h = getH(x, z);
    safeSet(x, h + 1, z, BLOCK.STEEL_DARK);
    safeSet(x, h + 2, z, BLOCK.STEEL_DARK);
    safeSet(x, h + 3, z, BLOCK.STEEL_DARK);
    safeSet(x, h + 4, z, BLOCK.LAMP_GLOW);
    setFlag(x, z, FLAG_TREE_PAD);
  };
  // Along The Mall
  for (let z = 199; z <= 217; z += 6) {
    placeLamp(204, z);
    placeLamp(216, z);
  }
  // Around the Park Loop Drive outer shoulder
  for (let i = 0; i < loopDrivePts.length; i++) {
    const [lx, lz] = loopDrivePts[i];
    placeLamp(Math.round(lx + (lx < 192 ? -3 : 3)), Math.round(lz));
  }

  // ---------------------------------------------------------------------------
  // 9. Rich Multi-Species Voxel Forest (~240+ custom sculpted branching trees!)
  // ---------------------------------------------------------------------------
  let treeCount = 0;
  const placedTrees = [];

  function canPlaceTree(x, z, minDist = 4.2, allowLawnEdge = false) {
    if (x < PX0 + 3 || x > PX1 - 3 || z < PZ0 + 3 || z > PZ1 - 3) return false;
    const f = flags[idx(x, z)];
    if (f & (FLAG_WATER | FLAG_ROAD | FLAG_PATH | FLAG_STRUCT | FLAG_TREE_PAD)) return false;
    if (!allowLawnEdge && (f & FLAG_LAWN_OPEN)) return false;
    // Check 1-block neighbor clearance from water/road/struct for clean trunks
    for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
      const nf = flags[idx(x + dx, z + dz)];
      if (nf & (FLAG_ROAD | FLAG_STRUCT)) return false;
    }
    const minSq = minDist * minDist;
    for (let i = 0; i < placedTrees.length; i++) {
      const t = placedTrees[i];
      const dx = x - t[0];
      const dz = z - t[1];
      if (dx * dx + dz * dz < minSq) return false;
    }
    return true;
  }

  function plantLeaf(x, y, z, leafId, chance = 1.0) {
    if (!inPark(x, z) || y < WATER_LEVEL + 1 || y >= 136) return;
    if (chance < 1.0 && rng() > chance) return;
    safeSetIfAir(x, y, z, leafId);
  }

  // Species 0: Oak (broad, organic multi-branching crown)
  // Species 1: Weeping Willow (draping feathery tendrils near water!)
  // Species 2: Golden Autumn Maple
  // Species 3: Crimson Autumn Maple
  // Species 4: Pink Cherry Blossom
  // Species 5: White Birch (slender airy crown)
  // Species 6: Tall Pine / Evergreen
  function buildTree(tx, tz, species, scale = 1.0) {
    const baseY = getH(tx, tz) + 1;
    placedTrees.push([tx, tz]);
    treeCount++;

    if (species === 1) {
      // Weeping Willow
      const trunkH = Math.round(5 * scale + rng() * 2);
      safeFillBox(tx, baseY, tz, tx, baseY + trunkH, tz, BLOCK.OAK_LOG);
      const topY = baseY + trunkH;
      const r = 3 + (rng() > 0.45 ? 1 : 0);
      // Organic crown dome
      for (let dy = -1; dy <= 2; dy++) {
        const rad = dy === 2 ? r - 1 : r;
        for (let dx = -rad; dx <= rad; dx++) {
          for (let dz = -rad; dz <= rad; dz++) {
            const d = Math.hypot(dx, dz);
            if (d <= rad + 0.25 && !(Math.abs(dx) === rad && Math.abs(dz) === rad)) {
              plantLeaf(tx + dx, topY + dy, tz + dz, BLOCK.WILLOW_LEAVES, dy === 2 ? 0.85 : 0.95);
            }
          }
        }
      }
      // Graceful hanging willow curtains cascading downward!
      for (let dx = -r; dx <= r; dx++) {
        for (let dz = -r; dz <= r; dz++) {
          const d = Math.hypot(dx, dz);
          if (d >= r - 0.85 && d <= r + 0.2 && rng() > 0.25) {
            const drop = 3 + Math.floor(rng() * 4);
            for (let k = 1; k <= drop; k++) {
              const ly = topY - 1 - k;
              if (ly <= WATER_LEVEL) break;
              plantLeaf(tx + dx, ly, tz + dz, BLOCK.WILLOW_LEAVES, 0.92);
            }
          }
        }
      }
      return;
    }

    if (species === 6) {
      // Tall Tiered Pine / Conifer
      const trunkH = Math.round((8 + rng() * 4) * scale);
      safeFillBox(tx, baseY, tz, tx, baseY + trunkH, tz, BLOCK.OAK_LOG);
      for (let layer = 0; layer < 4; layer++) {
        const ly = baseY + trunkH - 1 - layer * 2;
        const rad = 1 + Math.min(3, Math.floor((layer + 1) * 0.9));
        for (let dx = -rad; dx <= rad; dx++) {
          for (let dz = -rad; dz <= rad; dz++) {
            const d = Math.abs(dx) + Math.abs(dz);
            if (d <= rad + (layer > 1 ? 0 : 1)) {
              plantLeaf(tx + dx, ly, tz + dz, BLOCK.PINE_LEAVES, 0.95);
            }
          }
        }
        const upperRad = Math.max(1, rad - 1);
        for (let dx = -upperRad; dx <= upperRad; dx++) {
          for (let dz = -upperRad; dz <= upperRad; dz++) {
            if (Math.abs(dx) + Math.abs(dz) <= upperRad) {
              plantLeaf(tx + dx, ly + 1, tz + dz, BLOCK.PINE_LEAVES, 0.9);
            }
          }
        }
      }
      plantLeaf(tx, baseY + trunkH + 1, tz, BLOCK.PINE_LEAVES, 1.0);
      plantLeaf(tx, baseY + trunkH + 2, tz, BLOCK.PINE_LEAVES, 0.9);
      return;
    }

    if (species === 5) {
      // Slender White Birch (graceful twin/single stem with airy leaves)
      const trunkH = Math.round((6 + rng() * 3) * scale);
      safeFillBox(tx, baseY, tz, tx, baseY + trunkH, tz, BLOCK.BIRCH_LOG);
      const topY = baseY + trunkH;
      const leaf = rng() > 0.35 ? BLOCK.OAK_LEAVES : BLOCK.AUTUMN_LEAVES_GOLD;
      for (let dy = -1; dy <= 2; dy++) {
        const rad = dy === -1 || dy === 2 ? 1.8 : 2.5;
        for (let dx = -2; dx <= 2; dx++) {
          for (let dz = -2; dz <= 2; dz++) {
            const d = Math.hypot(dx, dz);
            if (d <= rad) plantLeaf(tx + dx, topY + dy, tz + dz, leaf, d > rad - 0.6 ? 0.72 : 0.95);
          }
        }
      }
      return;
    }

    // Broad branching crowns: Oak (0), Golden Maple (2), Crimson Maple (3), Cherry Blossom (4)
    const leafMap = {
      0: BLOCK.OAK_LEAVES,
      2: BLOCK.AUTUMN_LEAVES_GOLD,
      3: BLOCK.AUTUMN_LEAVES_RED,
      4: BLOCK.CHERRY_LEAVES,
    };
    const logId = species === 4 && rng() > 0.5 ? BLOCK.BIRCH_LOG : BLOCK.OAK_LOG;
    const leafId = leafMap[species];
    const trunkH = Math.round((species === 4 ? 4.2 : 5.5 + rng() * 2.8) * scale);
    safeFillBox(tx, baseY, tz, tx, baseY + trunkH, tz, logId);

    // Subtle organic leaning branch arms for mature oaks/elms/maples
    const bCount = 2 + (rng() > 0.5 ? 1 : 0);
    const branchTips = [[tx, baseY + trunkH + 1, tz]];
    for (let b = 0; b < bCount; b++) {
      const ang = rng() * Math.PI * 2;
      const len = 1.6 + rng() * 1.4;
      const bx = tx + Math.round(Math.cos(ang) * len);
      const bz = tz + Math.round(Math.sin(ang) * len);
      const by = baseY + trunkH - 1 + Math.round(rng() * 1.8);
      if (inPark(bx, bz)) {
        safeSetIfAir(Math.round((tx + bx) * 0.5), baseY + trunkH - 1, Math.round((tz + bz) * 0.5), logId);
        branchTips.push([bx, by, bz]);
      }
    }

    const rBase = (species === 4 ? 2.5 : species === 0 ? 2.8 : 2.6) * scale;
    for (const [cx, cy, cz] of branchTips) {
      const rad = Math.max(2, Math.round(rBase * (0.85 + rng() * 0.25)));
      for (let dy = -1; dy <= 2; dy++) {
        const yRad = dy === 2 ? rad - 1.0 : dy === -1 ? rad - 0.5 : rad;
        for (let dx = -rad; dx <= rad; dx++) {
          for (let dz = -rad; dz <= rad; dz++) {
            const d = Math.hypot(dx, dz);
            if (d <= yRad + 0.15) {
              const fringe = d > yRad - 0.55;
              plantLeaf(cx + dx, cy + dy, cz + dz, leafId, fringe ? 0.68 : 0.94);
            }
          }
        }
      }
    }
  }

  // A. Iconic Mall Arching American Elm Colonnade (flanking x=204..216, z=198..217)
  for (let z = 199; z <= 217; z += 4) {
    if (canPlaceTree(202, z, 2.8, true)) buildTree(202, z, 0, 1.15);
    if (canPlaceTree(217, z, 2.8, true)) buildTree(217, z, z % 8 === 3 ? 2 : 0, 1.1);
  }

  // B. Reservoir Cherry Blossom & Golden Willow Shoreline Ring
  for (let a = 0; a < 48; a++) {
    const ang = (a / 48) * Math.PI * 2;
    const rx = Math.round(192 + Math.cos(ang) * 46.8);
    const rz = Math.round(70 + Math.sin(ang) * 26.8);
    if (canPlaceTree(rx, rz, 4.2, true)) {
      const sp = a % 3 === 0 ? 4 : a % 4 === 0 ? 1 : a % 5 === 0 ? 2 : 4;
      buildTree(rx, rz, sp, 0.95 + rng() * 0.25);
    }
  }

  // C. The Pond Autumn Crimson & Gold Maple Amphitheater (SE corner!)
  for (let a = 0; a < 28; a++) {
    const ang = (a / 28) * Math.PI * 2;
    const px = Math.round(230 + Math.cos(ang) * 16.5);
    const pz = Math.round(208 + Math.sin(ang) * 10.5);
    if (canPlaceTree(px, pz, 3.6, true)) {
      const sp = a % 3 === 0 ? 3 : a % 3 === 1 ? 2 : 1;
      buildTree(px, pz, sp, 0.95 + rng() * 0.2);
    }
  }

  // D. Weeping Willows draping gracefully around The Lake & Turtle Pond
  const willowSpots = [
    [152, 160], [156, 151], [174, 150], [182, 153], [198, 153],
    [226, 151], [158, 171], [180, 172], [231, 170],
    [203, 121], [220, 121], [225, 108], [202, 105],
    // Wooded islet feature trees!
    [163, 159], [224, 156], [216, 114],
  ];
  for (const [wx, wz] of willowSpots) {
    if (canPlaceTree(wx, wz, 3.6, true)) {
      buildTree(wx, wz, wx === 163 ? 5 : 1, 0.9 + rng() * 0.25);
    }
  }

  // E. Lush Forest Zones (North Woods, The Ramble, Perimeter Groves, East/West Frames)
  const scatterForest = (x0, z0, x1, z1, attempts, minSpacing, speciesPicker) => {
    for (let k = 0; k < attempts; k++) {
      const tx = x0 + Math.floor(rng() * (x1 - x0 + 1));
      const tz = z0 + Math.floor(rng() * (z1 - z0 + 1));
      if (canPlaceTree(tx, tz, minSpacing, false)) {
        buildTree(tx, tz, speciesPicker(tx, tz), 0.85 + rng() * 0.35);
      }
    }
  };

  // North Woods (lush mixed oaks, pines, birches & autumn maples)
  scatterForest(PX0 + 3, PZ0 + 3, PX1 - 3, 41, 420, 4.2, () => {
    const r = rng();
    return r < 0.30 ? 0 : r < 0.55 ? 6 : r < 0.72 ? 5 : r < 0.86 ? 2 : 3;
  });

  // Flanking East & West Reservoir greenbelts (with gaps for morning sunrise rays!)
  scatterForest(PX0 + 3, 42, 146, 97, 220, 4.4, () => (rng() < 0.45 ? 0 : rng() < 0.70 ? 4 : rng() < 0.85 ? 5 : 2));
  scatterForest(236, 42, PX1 - 3, 97, 200, 4.6, () => (rng() < 0.40 ? 4 : rng() < 0.72 ? 0 : 2));

  // The Ramble (between Transverse Road/Turtle Pond & The Lake)
  scatterForest(PX0 + 3, 104, PX1 - 3, 152, 520, 4.3, (tx, tz) => {
    const r = rng();
    if (tx > 218 && tz > 130) return r < 0.45 ? 2 : r < 0.75 ? 3 : 0; // fiery sunrise East canopy
    if (r < 0.36) return 0;
    if (r < 0.54) return 2;
    if (r < 0.68) return 3;
    if (r < 0.80) return 5;
    if (r < 0.90) return 6;
    return 4;
  });

  // South Central Park framing groves (around Sheep Meadow, Bethesda, Pond & CPS)
  scatterForest(PX0 + 3, 154, PX1 - 3, PZ1 - 3, 460, 4.4, (tx, tz) => {
    const r = rng();
    if (tx > 215 && tz > 194) return r < 0.5 ? 3 : 2; // golden-crimson Pond border
    return r < 0.38 ? 0 : r < 0.56 ? 2 : r < 0.72 ? 4 : r < 0.84 ? 3 : r < 0.92 ? 5 : 6;
  });

  // Gentle perimeter green corridor accent trees just inside stone walls
  scatterForest(PX0 + 3, PZ0 + 3, PX0 + 9, PZ1 - 3, 140, 4.2, () => {
    const r = rng();
    return r < 0.42 ? 0 : r < 0.66 ? 2 : r < 0.84 ? 4 : 5;
  });
  scatterForest(PX1 - 9, PZ0 + 3, PX1 - 3, PZ1 - 3, 140, 4.2, () => {
    const r = rng();
    return r < 0.40 ? 0 : r < 0.62 ? 2 : r < 0.80 ? 3 : 4;
  });

  // ---------------------------------------------------------------------------
  // 10. Register Scenic Dynamic Park Lights & Landmark Metadata
  // ---------------------------------------------------------------------------
  store.addLight({ x: 210, y: 24, z: 180, r: 1.0, g: 0.78, b: 0.42, intensity: 1.6, radius: 22, flicker: true });
  store.addLight({ x: 210, y: 18, z: 190, r: 1.0, g: 0.72, b: 0.35, intensity: 1.3, radius: 18, flicker: false });
  store.addLight({ x: 192, y: 21, z: 161, r: 1.0, g: 0.80, b: 0.45, intensity: 1.4, radius: 20, flicker: false });
  store.addLight({ x: 182, y: 36, z: 108, r: 1.0, g: 0.74, b: 0.38, intensity: 1.5, radius: 24, flicker: true });
  store.addLight({ x: 193, y: 26, z: 111, r: 1.0, g: 0.78, b: 0.42, intensity: 1.2, radius: 18, flicker: false });
  store.addLight({ x: 229, y: 19, z: 208, r: 1.0, g: 0.76, b: 0.40, intensity: 1.3, radius: 18, flicker: false });
  store.addLight({ x: 210, y: 19, z: 211, r: 1.0, g: 0.78, b: 0.44, intensity: 1.2, radius: 20, flicker: false });

  store.landmarks.centralPark = {
    bounds: { x0: PX0, x1: PX1, z0: PZ0, z1: PZ1 },
    center: [192, 16, 128],
    reservoir: [192, 13, 70],
    belvedere: [185, 30, 110],
    turtlePond: [211, 13, 114],
    greatLawn: [158, 15, 132],
    sheepMeadow: [160, 15, 192],
    lake: [192, 13, 161],
    bowBridge: [192, 18, 161],
    boathouse: [233, 16, 162],
    bethesda: [210, 16, 184],
    bethesdaFountain: [210, 22, 180],
    mall: [210, 15, 208],
    pond: [230, 13, 208],
    gapstowBridge: [229, 17, 208],
    umpireRock: [150, 21, 209],
    treeCount,
  };
}

function hashTiny(x, z) {
  let n = Math.imul(x, 374761393) + Math.imul(z, 668265263);
  n = (n ^ (n >>> 13)) >>> 0;
  n = Math.imul(n, 1274126177) >>> 0;
  return n ^ (n >>> 16);
}
