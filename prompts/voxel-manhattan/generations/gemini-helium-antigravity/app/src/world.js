// Core Voxel World storage & procedural terrain/Minecraft/Manhattan street/park generator
import {
  WORLD_X, WORLD_Y, WORLD_Z, WATER_Y, STREET_Y, SIDEWALK_Y,
  MANHATTAN_X0, MANHATTAN_X1, MANHATTAN_Z0, MANHATTAN_Z1,
  AVENUES_X, STREETS_Z, LANDMARKS, voxIndex, inBounds,
} from './config.js';
import { B } from './blocks.js';
import { fbm2, hash2i, mulberry32, smoothstep, clamp } from './noise.js';
import { buildLandmarksAndSubway, buildCitySkyline } from './landmarks.js';

export class VoxelWorld {
  constructor() {
    this.data = new Uint8Array(WORLD_X * WORLD_Y * WORLD_Z);
    this.light = new Uint8Array(WORLD_X * WORLD_Y * WORLD_Z); // high nibble = sky (0..15), low = block (0..15)
    this.heightMap = new Int16Array(WORLD_X * WORLD_Z);
  }

  get(x, y, z) {
    if (x < 0 || x >= WORLD_X || y < 0 || y >= WORLD_Y || z < 0 || z >= WORLD_Z) return B.AIR;
    return this.data[(y * WORLD_Z + z) * WORLD_X + x];
  }

  set(x, y, z, id) {
    x |= 0; y |= 0; z |= 0;
    if (!inBounds(x, y, z)) return;
    this.data[(y * WORLD_Z + z) * WORLD_X + x] = id;
  }

  setIfAir(x, y, z, id) {
    if (this.get(x, y, z) === B.AIR) this.set(x, y, z, id);
  }

  fill(x0, y0, z0, x1, y1, z1, id) {
    const ax = Math.max(0, Math.min(x0, x1) | 0);
    const bx = Math.min(WORLD_X - 1, Math.max(x0, x1) | 0);
    const ay = Math.max(0, Math.min(y0, y1) | 0);
    const by = Math.min(WORLD_Y - 1, Math.max(y0, y1) | 0);
    const az = Math.max(0, Math.min(z0, z1) | 0);
    const bz = Math.min(WORLD_Z - 1, Math.max(z0, z1) | 0);
    for (let y = ay; y <= by; y++) {
      const yOff = y * WORLD_Z;
      for (let z = az; z <= bz; z++) {
        let i = (yOff + z) * WORLD_X + ax;
        for (let x = ax; x <= bx; x++, i++) {
          this.data[i] = id;
        }
      }
    }
  }

  boxShell(x0, y0, z0, x1, y1, z1, id) {
    const ax = Math.min(x0, x1) | 0, bx = Math.max(x0, x1) | 0;
    const ay = Math.min(y0, y1) | 0, by = Math.max(y0, y1) | 0;
    const az = Math.min(z0, z1) | 0, bz = Math.max(z0, z1) | 0;
    this.fill(ax, ay, az, bx, by, az, id);
    this.fill(ax, ay, bz, bx, by, bz, id);
    this.fill(ax, ay, az, ax, by, bz, id);
    this.fill(bx, ay, az, bx, by, bz, id);
  }

  placeTree(cx, baseY, cz, species = 'oak', rng = Math.random) {
    const h = species === 'spruce' ? 7 + Math.floor(rng() * 4)
      : species === 'birch' ? 5 + Math.floor(rng() * 3)
        : 4 + Math.floor(rng() * 4);
    const log = species === 'birch' ? B.BIRCH_LOG : B.OAK_LOG;
    const leaf = species === 'autumn' ? B.AUTUMN_LEAVES
      : species === 'cherry' ? B.CHERRY_LEAVES
        : species === 'birch' ? B.BIRCH_LEAVES
          : species === 'spruce' ? B.SPRUCE_LEAVES
            : B.OAK_LEAVES;

    for (let y = 0; y < h; y++) this.set(cx, baseY + y, cz, log);

    if (species === 'spruce') {
      for (let ly = 2; ly <= h + 1; ly++) {
        const rad = Math.max(0, Math.round((h + 1 - ly) * 0.42));
        for (let dz = -rad; dz <= rad; dz++) {
          for (let dx = -rad; dx <= rad; dx++) {
            if (Math.abs(dx) + Math.abs(dz) <= rad + (ly % 2 === 0 ? 1 : 0)) {
              this.setIfAir(cx + dx, baseY + ly, cz + dz, leaf);
            }
          }
        }
      }
      return;
    }

    const crownY = baseY + h - 1;
    const r = species === 'cherry' ? 3 : 2;
    for (let dy = -1; dy <= 2; dy++) {
      const layerR = dy === 2 ? 1 : dy === 1 ? r : r + (rng() > 0.55 ? 0 : 0);
      for (let dz = -layerR; dz <= layerR; dz++) {
        for (let dx = -layerR; dx <= layerR; dx++) {
          const dist = Math.hypot(dx, dz * 1.0, dy * 1.15);
          if (dist <= layerR + 0.55 + rng() * 0.25) {
            if (Math.abs(dx) === layerR && Math.abs(dz) === layerR && dy === 2) continue;
            this.setIfAir(cx + dx, crownY + dy, cz + dz, leaf);
          }
        }
      }
    }
  }

  getManhattanMask(x, z) {
    // Taper Manhattan island cleanly toward Battery Park tip & gentle Hudson/East curves
    const northCut = 18 + Math.sin(x * 0.04) * 3;
    const southTaper = z > 272 ? smoothstep(272, 319, z) : 0;
    const curveW = Math.sin(z * 0.017) * 3.5;
    const curveE = Math.sin(z * 0.015 + 1.2) * 3.5;
    const xMin = MANHATTAN_X0 + curveW + southTaper * 14;
    const xMax = MANHATTAN_X1 + curveE - southTaper * 18;
    const zMax = MANHATTAN_Z1 - (Math.abs(x - 172) / 70) * 14;
    return x >= xMin && x <= xMax && z >= northCut && z <= zMax;
  }

  isRoad(x, z) {
    if (z >= LANDMARKS.centralPark.z0 && z <= LANDMARKS.centralPark.z1 && x >= LANDMARKS.centralPark.x0 && x <= LANDMARKS.centralPark.x1) {
      return false;
    }
    for (const ax of AVENUES_X) {
      if (Math.abs(x - ax) <= 2 && z >= 22 && z <= 310) return true;
    }
    for (const sz of STREETS_Z) {
      if (Math.abs(z - sz) <= 2 && x >= MANHATTAN_X0 + 4 && x <= MANHATTAN_X1 - 4) return true;
    }
    // Diagonal Broadway running from Columbus Circle (140,122) through Times Sq (146,155) & Flatiron (162,226) to FiDi (174,308)
    if (z >= 122 && z <= 306) {
      const bwX = 140 + ((z - 122) / 184) * 34 + Math.sin((z - 122) * 0.03) * 3;
      if (Math.abs(x - bwX) <= 2.1) return true;
    }
    return false;
  }

  build() {
    const rng = mulberry32(20261218);

    // 1. Base seabed, bedrock, harbor water
    for (let z = 0; z < WORLD_Z; z++) {
      for (let x = 0; x < WORLD_X; x++) {
        this.set(x, 0, z, B.BEDROCK);
        // Sculpt seabed height (shallow near banks, deeper in river center)
        const bed = 4 + Math.floor(fbm2(x * 0.04, z * 0.04, 3, 11) * 4);
        for (let y = 1; y < bed; y++) this.set(x, y, z, y < 3 ? B.DEEPSLATE : B.STONE);
        this.set(x, bed, z, rng() > 0.35 ? B.SAND : B.GRAVEL);
        for (let y = bed + 1; y <= WATER_Y; y++) this.set(x, y, z, B.WATER);
        this.heightMap[z * WORLD_X + x] = bed;
      }
    }

    // 2. West Side Classic Minecraft Starter Valley (Palisades Peninsula overlooking Hudson & Manhattan!)
    this.buildMinecraftValley(rng);

    // 3. Brooklyn / DUMBO far-east shoreline edge (frames East River & Bridges!)
    for (let z = 110; z < 328; z++) {
      const edge = 274 + Math.round(Math.sin(z * 0.025) * 3);
      for (let x = edge; x < WORLD_X; x++) {
        for (let y = 1; y <= STREET_Y; y++) {
          this.set(x, y, z, y === STREET_Y ? B.SIDEWALK : (y < 12 ? B.STONE : B.DIRT));
        }
        if (x === edge) {
          for (let y = 10; y <= SIDEWALK_Y; y++) this.set(x, y, z, B.CURB);
        }
      }
    }
    // Simple sculpted Brooklyn brick/glass backdrop blocks along edge
    for (let z = 140; z < 312; z += 14) {
      const h = 14 + Math.floor(hash2i(280, z, 71) * 28);
      const bx = 279 + Math.floor(hash2i(281, z, 99) * 3);
      const mat = [B.APT_RED, B.APT_BROWN, B.PREWAR_BRICK, B.GLASS_SLATE][Math.floor(hash2i(279, z, 33) * 4)];
      if (Math.abs(z - LANDMARKS.brooklynBridge.z) > 10 && Math.abs(z - LANDMARKS.manhattanBridge.z) > 10) {
        this.fill(bx, SIDEWALK_Y, z, WORLD_X - 1, SIDEWALK_Y + h, Math.min(316, z + 11), mat);
        this.fill(bx, SIDEWALK_Y + h, z, WORLD_X - 1, SIDEWALK_Y + h, Math.min(316, z + 11), B.ROOF_TAR);
      }
    }

    // 4. Manhattan Island Slab (rock foundation, seawalls, avenues, crosswalks, sidewalks)
    for (let z = 0; z < WORLD_Z; z++) {
      for (let x = 96; x < 258; x++) {
        if (!this.getManhattanMask(x, z)) continue;
        // Fill solid bedrock/stone underneath so subway tunnels can carve cleanly!
        for (let y = 1; y <= STREET_Y; y++) {
          this.set(x, y, z, y < 4 ? B.DEEPSLATE : (y < 14 ? B.STONE : B.DIRT));
        }
        // Check perimeter for granite seawall curb
        const onEdge = !this.getManhattanMask(x - 1, z) || !this.getManhattanMask(x + 1, z)
          || !this.getManhattanMask(x, z - 1) || !this.getManhattanMask(x, z + 1);
        if (onEdge) {
          for (let y = 11; y <= SIDEWALK_Y; y++) this.set(x, y, z, B.CURB);
          this.heightMap[z * WORLD_X + x] = SIDEWALK_Y;
          continue;
        }
        const road = this.isRoad(x, z);
        if (road) {
          const isAv = AVENUES_X.some((ax) => Math.abs(x - ax) === 0);
          const isSt = STREETS_Z.some((sz) => Math.abs(z - sz) === 0);
          const nearCross = AVENUES_X.some((ax) => Math.abs(x - ax) === 3) || STREETS_Z.some((sz) => Math.abs(z - sz) === 3);
          const blk = (isAv || isSt) && !(isAv && isSt) ? B.ASPHALT_LINE : (nearCross ? B.CROSSWALK : B.ASPHALT);
          this.set(x, STREET_Y, z, blk);
          this.set(x, STREET_Y + 1, z, B.AIR);
          this.heightMap[z * WORLD_X + x] = STREET_Y;
        } else {
          this.set(x, STREET_Y, z, B.STONE);
          this.set(x, SIDEWALK_Y, z, B.SIDEWALK);
          this.heightMap[z * WORLD_X + x] = SIDEWALK_Y;
        }
      }
    }

    // 5. Waterfront Piers along Hudson River (gives authentic NYC silhouette!)
    for (const pz of [146, 184, 224, 266]) {
      this.fill(88, 14, pz, 108, 14, pz + 4, B.OAK_PLANKS);
      for (let x = 89; x <= 104; x += 5) {
        this.fill(x, 6, pz, x, 13, pz, B.WOOD_DARK);
        this.fill(x, 6, pz + 4, x, 13, pz + 4, B.WOOD_DARK);
      }
      this.set(89, 15, pz + 2, B.STREET_LAMP);
      this.set(97, 15, pz, B.PARK_LAMP);
      this.set(97, 15, pz + 4, B.PARK_LAMP);
    }

    // 6. Central Park Oasis (Lake, Bow Bridge, Reservoir, Great Lawn, Bethesda Terrace, paths, multi-species trees!)
    this.buildCentralPark(rng);

    // 7. Battery Park green tip (south Manhattan)
    for (let z = 306; z <= 317; z++) {
      for (let x = 128; x <= 214; x++) {
        if (this.getManhattanMask(x, z)) {
          this.set(x, SIDEWALK_Y, z, rng() > 0.25 ? B.GRASS : B.PARK_PATH);
          if (rng() < 0.045 && !this.isRoad(x, z)) {
            this.placeTree(x, SIDEWALK_Y + 1, z, rng() > 0.35 ? 'oak' : 'cherry', rng);
          }
        }
      }
    }

    // 8. Build Manhattan Street Grid Landmarks, Skyscrapers & Full Working Underground Subway!
    buildCitySkyline(this, rng);
    buildLandmarksAndSubway(this, rng);

    // 9. Streetlights & Park Lamps lining Manhattan avenues (skip hero landmarks & interiors!)
    const isReservedLamp = (x, z) =>
      (x >= 182 && x <= 226 && z >= 154 && z <= 196) || // Grand Central
      (x >= 128 && x <= 160 && z >= 132 && z <= 170) || // Times Square
      (x >= 158 && x <= 186 && z >= 134 && z <= 160) || // Rockefeller
      (x >= 158 && x <= 186 && z >= 186 && z <= 212) || // Empire State
      (x >= 130 && x <= 166 && z >= 268 && z <= 306) || // One WTC / Pools
      (x >= 148 && x <= 178 && z >= 236 && z <= 260) || // Washington Sq
      (x >= LANDMARKS.centralPark.x0 - 2 && x <= LANDMARKS.centralPark.x1 + 2 && z >= LANDMARKS.centralPark.z0 - 2 && z <= LANDMARKS.centralPark.z1 + 2);

    for (const ax of AVENUES_X) {
      for (let z = 34; z < 306; z += 18) {
        if (!isReservedLamp(ax - 3, z) && this.get(ax - 3, SIDEWALK_Y + 1, z) === B.AIR && this.getManhattanMask(ax - 3, z)) {
          this.fill(ax - 3, SIDEWALK_Y + 1, z, ax - 3, SIDEWALK_Y + 3, z, B.STEEL_BEAM);
          this.set(ax - 3, SIDEWALK_Y + 4, z, B.STREET_LAMP);
        }
        if (!isReservedLamp(ax + 3, z + 9) && this.get(ax + 3, SIDEWALK_Y + 1, z + 9) === B.AIR && this.getManhattanMask(ax + 3, z + 9)) {
          this.fill(ax + 3, SIDEWALK_Y + 1, z + 9, ax + 3, SIDEWALK_Y + 3, z + 9, B.STEEL_BEAM);
          this.set(ax + 3, SIDEWALK_Y + 4, z + 9, B.STREET_LAMP);
        }
      }
    }
  }

  buildMinecraftValley(rng) {
    // Classic rolling Minecraft peninsula (X: 6..78, Z: 152..268) right across the Hudson!
    const cx = 42, cz = 212;
    for (let z = 148; z <= 274; z++) {
      for (let x = 4; x <= 82; x++) {
        const dx = (x - cx) / 36;
        const dz = (z - cz) / 56;
        const radial = Math.hypot(dx, dz);
        const edgeNoise = (fbm2(x * 0.06, z * 0.06, 3, 21) - 0.5) * 0.35;
        const island = 1.0 - smoothstep(0.68, 1.08, radial + edgeNoise);
        if (island <= 0.01) continue;

        const hills = fbm2(x * 0.052, z * 0.052, 4, 42) * 18;
        // Dramatic rocky cliff overlooking the west valley & behind the cottage
        const cliffBoost = smoothstep(32, 16, x) * 14 * (1 - smoothstep(0.6, 1.0, Math.abs(dz)));
        // Flatten gentle meadow terrace right around the starter cottage & farm
        const flatHouse = 1 - smoothstep(7, 17, Math.hypot(x - 38, z - 204));
        const rawH = WATER_Y - 1 + island * (11 + hills + cliffBoost);
        const topY = Math.round(rawH * (1 - flatHouse) + 23 * flatHouse);

        // Build strata + ore seams exposed on cliffs!
        for (let y = 1; y <= topY; y++) {
          let blk = B.STONE;
          if (y === topY) {
            blk = topY <= WATER_Y + 1 ? B.SAND : B.GRASS;
          } else if (y >= topY - 3 && topY > WATER_Y + 1) {
            blk = B.DIRT;
          } else if (y < 4) {
            blk = B.DEEPSLATE;
          } else if (y < topY - 2) {
            const oh = hash2i(x * 7 + y, z * 13 + y, 888);
            if (oh > 0.968 && y < 22) blk = B.DIAMOND_ORE;
            else if (oh > 0.94 && y < 26) blk = B.GOLD_ORE;
            else if (oh > 0.90) blk = B.IRON_ORE;
            else if (oh > 0.85) blk = B.COAL_ORE;
          }
          this.set(x, y, z, blk);
        }
        // Clear water above shoreline inside landmass
        for (let y = topY + 1; y <= WATER_Y; y++) this.set(x, y, z, B.WATER);
        this.heightMap[z * WORLD_X + x] = topY;
      }
    }

    // Dramatic Minecraft waterfall cascading down the west cliff into a clear meadow brook -> Hudson!
    const wfZ = 216;
    for (let y = 15; y <= 34; y++) {
      this.set(22, y, wfZ, B.WATER);
      this.set(22, y, wfZ + 1, B.WATER);
      this.set(23, y, wfZ, B.WATER);
    }
    // Small sparkling cave behind waterfall with torches & ore seams!
    this.fill(17, 22, wfZ - 3, 22, 26, wfZ + 4, B.AIR);
    this.fill(16, 21, wfZ - 4, 22, 21, wfZ + 5, B.COBBLESTONE);
    this.set(17, 23, wfZ - 1, B.DIAMOND_ORE);
    this.set(17, 24, wfZ + 2, B.GOLD_ORE);
    this.set(18, 22, wfZ - 2, B.TORCH);
    this.set(18, 22, wfZ + 3, B.TORCH);
    this.set(21, 22, wfZ - 2, B.LANTERN);

    // Brook winding from waterfall base out to Hudson River
    for (let x = 22; x <= 74; x++) {
      const bz = Math.round(wfZ + Math.sin(x * 0.14) * 3.5);
      for (let dz = -1; dz <= 1; dz++) {
        const gh = this.heightMap[(bz + dz) * WORLD_X + x];
        const wy = Math.min(20, Math.max(WATER_Y, Math.round(20 - (x - 22) * 0.13)));
        for (let y = wy + 1; y <= gh + 4; y++) this.set(x, y, bz + dz, B.AIR);
        this.set(x, wy - 1, bz + dz, B.SAND);
        this.set(x, wy, bz + dz, B.WATER);
      }
    }

    // Cozy Classic Minecraft Oak & Cobblestone Starter Cottage! (facing East toward the skyline!)
    const hx = LANDMARKS.minecraftValley.cottageX;
    const hz = LANDMARKS.minecraftValley.cottageZ;
    const hy = 24;
    this.fill(hx - 5, hy - 2, hz - 4, hx + 5, hy - 1, hz + 4, B.COBBLESTONE);
    this.fill(hx - 5, hy, hz - 4, hx + 5, hy + 4, hz + 4, B.AIR);
    this.fill(hx - 4, hy - 1, hz - 3, hx + 4, hy - 1, hz + 3, B.OAK_PLANKS);
    // Cobblestone base walls & Oak corner pillars
    this.boxShell(hx - 4, hy, hz - 3, hx + 4, hy, hz + 3, B.COBBLESTONE);
    this.boxShell(hx - 4, hy + 1, hz - 3, hx + 4, hy + 3, hz + 3, B.OAK_PLANKS);
    for (const cx2 of [hx - 4, hx + 4]) {
      for (const cz2 of [hz - 3, hz + 3]) {
        this.fill(cx2, hy, cz2, cx2, hy + 3, cz2, B.OAK_LOG);
      }
    }
    // Windows & cozy East doorway with stone steps & lantern porch!
    this.fill(hx + 4, hy, hz, hx + 4, hy + 1, hz, B.AIR); // door
    this.fill(hx - 4, hy + 1, hz - 1, hx - 4, hy + 2, hz + 1, B.GLASS);
    this.fill(hx - 1, hy + 1, hz - 3, hx + 1, hy + 2, hz - 3, B.GLASS);
    this.fill(hx - 1, hy + 1, hz + 3, hx + 1, hy + 2, hz + 3, B.GLASS);
    this.set(hx + 4, hy + 2, hz - 1, B.TORCH);
    this.set(hx + 4, hy + 2, hz + 1, B.TORCH);
    this.set(hx + 5, hy + 2, hz, B.LANTERN);
    // Interior warm glow
    this.set(hx, hy + 3, hz, B.LANTERN);
    this.set(hx - 3, hy, hz - 2, B.GLOWSTONE);
    // Pitched Dark Timber & Oak Roof + Stone Chimney!
    for (let r = 0; r <= 4; r++) {
      this.fill(hx - 5, hy + 4 + r, hz - 4 + r, hx + 5, hy + 4 + r, hz - 4 + r, r === 4 ? B.WOOD_DARK : B.WOOD_DARK);
      this.fill(hx - 5, hy + 4 + r, hz + 4 - r, hx + 5, hy + 4 + r, hz + 4 - r, B.WOOD_DARK);
      if (r < 4) {
        this.fill(hx - 4, hy + 4 + r, hz - 3 + r, hx + 4, hy + 4 + r, hz + 3 - r, B.AIR);
        this.fill(hx - 4, hy + 4 + r, hz - 3 + r, hx - 4, hy + 4 + r, hz + 3 - r, B.OAK_PLANKS);
        this.fill(hx + 4, hy + 4 + r, hz - 3 + r, hx + 4, hy + 4 + r, hz + 3 - r, B.OAK_PLANKS);
      }
    }
    // Stone brick chimney
    this.fill(hx - 3, hy, hz + 3, hx - 2, hy + 9, hz + 3, B.COBBLESTONE);
    this.set(hx - 3, hy + 10, hz + 3, B.CAMPFIRE);

    // Wheat Farm Patch next to cottage
    for (let dz = -3; dz <= 2; dz++) {
      for (let dx = -4; dx <= 4; dx++) {
        const fx = hx - 2 + dx;
        const fz = hz - 10 + dz;
        if (dx === 0) {
          this.set(fx, hy - 1, fz, B.WATER);
          this.set(fx, hy, fz, B.AIR);
        } else {
          this.set(fx, hy - 1, fz, B.FARMLAND);
          this.set(fx, hy, fz, B.WHEAT);
        }
      }
    }
    // Torch trail & wooden overlook path leading toward Hudson Dock!
    for (let x = hx + 6; x <= 74; x++) {
      const tz = Math.round(206 + Math.sin(x * 0.1) * 4);
      const gy = this.heightMap[tz * WORLD_X + x];
      if (x < 68 && gy >= WATER_Y) {
        this.set(x, gy, tz, B.GRAVEL);
        this.set(x, gy, tz + 1, B.COBBLESTONE);
        if (x % 9 === 0) this.set(x, gy + 1, tz - 1, B.TORCH);
      } else {
        // Wooden dock jutting into Hudson River!
        this.fill(x, WATER_Y + 1, 207, x, WATER_Y + 1, 211, B.OAK_PLANKS);
        if (x % 4 === 0) {
          this.fill(x, WATER_Y - 5, 207, x, WATER_Y + 2, 207, B.OAK_LOG);
          this.fill(x, WATER_Y - 5, 211, x, WATER_Y + 2, 211, B.OAK_LOG);
        }
      }
    }
    this.set(74, WATER_Y + 3, 207, B.LANTERN);
    this.set(74, WATER_Y + 3, 211, B.LANTERN);

    // Campfire ring overlooking the skyline!
    const cfx = 52, cfz = 196;
    const cfy = this.heightMap[cfz * WORLD_X + cfx];
    this.set(cfx, cfy + 1, cfz, B.CAMPFIRE);
    this.set(cfx - 1, cfy + 1, cfz, B.OAK_LOG);
    this.set(cfx + 1, cfy + 1, cfz, B.OAK_LOG);

    // Lush Minecraft Trees, Tall Grass, Poppies, Dandelions, Tulips!
    for (let i = 0; i < 64; i++) {
      const tx = 14 + Math.floor(rng() * 52);
      const tz = 162 + Math.floor(rng() * 98);
      if (Math.hypot(tx - hx, tz - hz) < 11) continue; // keep cottage meadow open
      if (Math.hypot(tx - 52, tz - 196) < 8) continue;  // keep scenic view corridor OPEN!
      if (tz >= 200 && tz <= 212 && tx > hx) continue;   // clear vista frame from cottage toward Manhattan!
      const gy = this.heightMap[tz * WORLD_X + tx];
      if (gy > WATER_Y + 2 && this.get(tx, gy, tz) === B.GRASS) {
        const sp = rng() < 0.25 ? 'birch' : rng() < 0.14 ? 'spruce' : 'oak';
        this.placeTree(tx, gy + 1, tz, sp, rng);
      }
    }
    // Wildflowers & tall grass carpet
    for (let z = 158; z < 264; z++) {
      for (let x = 14; x < 70; x++) {
        const gy = this.heightMap[z * WORLD_X + x];
        if (gy > WATER_Y + 2 && this.get(x, gy, z) === B.GRASS && this.get(x, gy + 1, z) === B.AIR) {
          const r = rng();
          if (r < 0.16) this.set(x, gy + 1, z, B.TALL_GRASS);
          else if (r < 0.185) this.set(x, gy + 1, z, B.POPPY);
          else if (r < 0.21) this.set(x, gy + 1, z, B.DANDELION);
          else if (r < 0.228) this.set(x, gy + 1, z, B.TULIP);
        }
      }
    }
  }

  buildCentralPark(rng) {
    const { x0, x1, z0, z1 } = LANDMARKS.centralPark;
    // Turf base + perimeter stone wall
    for (let z = z0; z <= z1; z++) {
      for (let x = x0; x <= x1; x++) {
        const roll = Math.round(fbm2(x * 0.08, z * 0.08, 2, 303) * 2.2);
        const top = SIDEWALK_Y + (x <= x0 + 3 || x >= x1 - 3 || z <= z0 + 3 || z >= z1 - 3 ? 0 : roll);
        this.fill(x, STREET_Y + 1, z, x, top, z, B.DIRT);
        this.set(x, top, z, B.GRASS);
        this.heightMap[z * WORLD_X + x] = top;
        if (x === x0 || x === x1 || z === z0 || z === z1) {
          this.set(x, SIDEWALK_Y + 1, z, B.STONE_BRICK);
        }
      }
    }

    // Jacqueline Kennedy Onassis Reservoir (North)
    for (let z = 38; z <= 64; z++) {
      for (let x = 152; x <= 198; x++) {
        const d = Math.hypot((x - 175) / 23, (z - 51) / 13);
        if (d < 0.92) {
          this.fill(x, SIDEWALK_Y - 2, z, x, SIDEWALK_Y + 3, z, B.AIR);
          this.set(x, SIDEWALK_Y - 2, z, B.SAND);
          this.fill(x, SIDEWALK_Y - 1, z, x, SIDEWALK_Y, z, B.WATER);
          this.heightMap[z * WORLD_X + x] = SIDEWALK_Y;
        } else if (d < 1.04) {
          this.set(x, SIDEWALK_Y, z, B.PARK_PATH);
        }
      }
    }

    // The Lake (South-Central, winding organic shape!)
    for (let z = 82; z <= 108; z++) {
      for (let x = 148; x <= 192; x++) {
        const w = fbm2(x * 0.09, z * 0.09, 2, 777) * 0.25;
        const d = Math.hypot((x - 170) / 20, (z - 95) / 10.5) + w - 0.12;
        if (d < 0.88) {
          this.fill(x, SIDEWALK_Y - 2, z, x, SIDEWALK_Y + 4, z, B.AIR);
          this.set(x, SIDEWALK_Y - 2, z, B.SAND);
          this.fill(x, SIDEWALK_Y - 1, z, x, SIDEWALK_Y, z, B.WATER);
          this.heightMap[z * WORLD_X + x] = SIDEWALK_Y;
        } else if (d < 1.02) {
          this.set(x, SIDEWALK_Y, z, B.SAND);
        }
      }
    }

    // Iconic Arched Bow Bridge crossing The Lake!
    for (let x = 162; x <= 178; x++) {
      const t = (x - 170) / 8;
      const by = SIDEWALK_Y + 1 + Math.round((1 - t * t) * 2.6);
      this.fill(x, by, 93, x, by, 97, B.QUARTZ);
      this.set(x, by + 1, 93, B.WHITE_ARCH);
      this.set(x, by + 1, 97, B.WHITE_ARCH);
    }
    this.set(162, SIDEWALK_Y + 3, 93, B.PARK_LAMP);
    this.set(178, SIDEWALK_Y + 3, 97, B.PARK_LAMP);

    // Bethesda Terrace & Angel Fountain!
    this.fill(168, SIDEWALK_Y, 108, 184, SIDEWALK_Y, 118, B.LIMESTONE);
    this.fill(173, SIDEWALK_Y, 111, 179, SIDEWALK_Y, 115, B.WATER);
    this.boxShell(172, SIDEWALK_Y + 1, 110, 180, SIDEWALK_Y + 1, 116, B.QUARTZ);
    this.fill(176, SIDEWALK_Y + 1, 113, 176, SIDEWALK_Y + 3, 113, B.QUARTZ);
    this.set(176, SIDEWALK_Y + 4, 113, B.GOLD_TRIM);

    // Winding park paths & East-West promenades
    for (let z = z0 + 1; z < z1; z++) {
      const p1 = Math.round(147 + Math.sin(z * 0.08) * 3);
      const p2 = Math.round(202 + Math.cos(z * 0.07) * 3);
      for (const px of [p1, p2]) {
        const py = this.heightMap[z * WORLD_X + px];
        this.fill(px - 1, py, z, px + 1, py, z, B.PARK_PATH);
        if (z % 14 === 0) {
          this.set(px + 2, py + 1, z, B.PARK_LAMP);
          this.set(px - 2, py + 1, z + 5, B.PARK_BENCH);
        }
      }
    }
    // Crosstown Mall walk
    for (let x = 152; x <= 198; x++) {
      const py = this.heightMap[72 * WORLD_X + x];
      this.fill(x, py, 71, x, py, 73, B.PARK_PATH);
    }

    // Lush Multi-Species Forest (Oak, Autumn Maple, Birch, Cherry Blossom, Spruce!)
    for (let i = 0; i < 165; i++) {
      const tx = x0 + 3 + Math.floor(rng() * (x1 - x0 - 6));
      const tz = z0 + 3 + Math.floor(rng() * (z1 - z0 - 6));
      // Keep open Great Lawn, Reservoir, Lake & Bethesda plaza open!
      if (tx > 158 && tx < 192 && tz > 66 && tz < 80) continue; // Great Lawn!
      if (this.get(tx, SIDEWALK_Y, tz) === B.WATER || this.get(tx, SIDEWALK_Y, tz) === B.PARK_PATH || this.get(tx, SIDEWALK_Y, tz) === B.LIMESTONE) continue;
      const gy = this.heightMap[tz * WORLD_X + tx];
      if (this.get(tx, gy, tz) !== B.GRASS) continue;
      const r = rng();
      const sp = tz > 102 && r < 0.35 ? 'cherry'
        : r < 0.28 ? 'autumn'
          : r < 0.50 ? 'birch'
            : r < 0.62 ? 'spruce'
              : 'oak';
      this.placeTree(tx, gy + 1, tz, sp, rng);
    }
    // Flowers scattered across park meadows
    for (let z = z0 + 2; z < z1 - 2; z++) {
      for (let x = x0 + 2; x < x1 - 2; x++) {
        const gy = this.heightMap[z * WORLD_X + x];
        if (this.get(x, gy, z) === B.GRASS && this.get(x, gy + 1, z) === B.AIR) {
          const r = rng();
          if (r < 0.08) this.set(x, gy + 1, z, B.TALL_GRASS);
          else if (r < 0.095) this.set(x, gy + 1, z, rng() > 0.5 ? B.POPPY : B.DANDELION);
        }
      }
    }
  }
}
