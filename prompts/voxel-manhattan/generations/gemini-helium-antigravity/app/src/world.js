// Voxel World V2: Expansive Classic Minecraft Wilderness + Massive Manhattan Island + Ring Highway
import {
  WORLD_X, WORLD_Y, WORLD_Z, WATER_Y, STREET_Y, SIDEWALK_Y,
  MANHATTAN_X0, MANHATTAN_X1, MANHATTAN_Z0, MANHATTAN_Z1,
  RING_ROAD, AVENUES_X, STREETS_Z, LANDMARKS, inBounds,
} from './config.js';
import { B } from './blocks.js';
import { fbm2, hash2i, mulberry32, smoothstep } from './noise.js';
import { buildLandmarksAndSubway, buildCitySkyline } from './landmarks.js';

export class VoxelWorld {
  constructor() {
    this.data = new Uint8Array(WORLD_X * WORLD_Y * WORLD_Z);
    this.light = new Uint8Array(WORLD_X * WORLD_Y * WORLD_Z);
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
    const h = species === 'spruce' ? 8 + Math.floor(rng() * 5)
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
      const layerR = dy === 2 ? 1 : r;
      for (let dz = -layerR; dz <= layerR; dz++) {
        for (let dx = -layerR; dx <= layerR; dx++) {
          const dist = Math.hypot(dx, dz, dy * 1.15);
          if (dist <= layerR + 0.55 + rng() * 0.25) {
            if (Math.abs(dx) === layerR && Math.abs(dz) === layerR && dy === 2) continue;
            this.setIfAir(cx + dx, crownY + dy, cz + dz, leaf);
          }
        }
      }
    }
  }

  getManhattanMask(x, z) {
    // Broad solid seawall island ensuring Ring Highway (144..322, 40..434) sits safely INSIDE Manhattan!
    const curveW = Math.sin(z * 0.012) * 2.2;
    const curveE = Math.sin(z * 0.011 + 1.0) * 2.2;
    const southTaper = z > 436 ? smoothstep(436, 456, z) : 0;
    const northTaper = z < 36 ? smoothstep(36, 22, z) : 0;
    const xMin = MANHATTAN_X0 + curveW + (southTaper + northTaper) * 14;
    const xMax = MANHATTAN_X1 + curveE - (southTaper + northTaper) * 14;
    return x >= xMin && x <= xMax && z >= MANHATTAN_Z0 && z <= MANHATTAN_Z1;
  }

  isRoad(x, z) {
    const cp = LANDMARKS.centralPark;
    const insidePark = z >= cp.z0 && z <= cp.z1 && x >= cp.x0 && x <= cp.x1;
    // Unbroken Perimeter Ring Highway (NEVER blocked!)
    if ((Math.abs(x - RING_ROAD.westX) <= 2 || Math.abs(x - RING_ROAD.eastX) <= 2) && z >= RING_ROAD.northZ - 2 && z <= RING_ROAD.southZ + 2) return true;
    if ((Math.abs(z - RING_ROAD.northZ) <= 2 || Math.abs(z - RING_ROAD.southZ) <= 2) && x >= RING_ROAD.westX - 2 && x <= RING_ROAD.eastX + 2) return true;
    if (insidePark) return false;
    for (const ax of AVENUES_X) {
      if (Math.abs(x - ax) <= 2 && z >= RING_ROAD.northZ && z <= RING_ROAD.southZ) return true;
    }
    for (const sz of STREETS_Z) {
      if (Math.abs(z - sz) <= 2 && x >= RING_ROAD.westX && x <= RING_ROAD.eastX) return true;
    }
    return false;
  }

  build() {
    const rng = mulberry32(20261219);

    // 1. Base seabed, bedrock, harbor water
    for (let z = 0; z < WORLD_Z; z++) {
      for (let x = 0; x < WORLD_X; x++) {
        this.set(x, 0, z, B.BEDROCK);
        const bed = 3 + Math.floor(fbm2(x * 0.032, z * 0.032, 3, 11) * 4);
        for (let y = 1; y < bed; y++) this.set(x, y, z, y < 3 ? B.DEEPSLATE : B.STONE);
        this.set(x, bed, z, rng() > 0.35 ? B.SAND : B.GRAVEL);
        for (let y = bed + 1; y <= WATER_Y; y++) this.set(x, y, z, B.WATER);
        this.heightMap[z * WORLD_X + x] = bed;
      }
    }

    // 2. Expansive Classic Minecraft Wilderness (NO house focus — pure lush voxel landscape!)
    this.buildMinecraftWilderness(rng);

    // 3. Brooklyn / DUMBO waterfront & skyline across East River (X = 368..415)
    for (let z = 140; z < 458; z++) {
      const edge = 368 + Math.round(Math.sin(z * 0.018) * 3);
      for (let x = edge; x < WORLD_X; x++) {
        for (let y = 1; y <= STREET_Y; y++) {
          this.set(x, y, z, y === STREET_Y ? (x === edge + 4 || x === edge + 5 || x === edge + 6 ? B.ASPHALT : B.SIDEWALK) : (y < 12 ? B.STONE : B.DIRT));
        }
        if (x === edge) {
          for (let y = 10; y <= SIDEWALK_Y; y++) this.set(x, y, z, B.CURB);
        }
      }
    }
    // Brooklyn avenues & varied DUMBO brick/glass buildings
    for (let z = 160; z < 448; z += 18) {
      if (Math.abs(z - LANDMARKS.brooklynBridge.z) < 12 || Math.abs(z - LANDMARKS.manhattanBridge.z) < 12 || Math.abs(z - LANDMARKS.williamsburgBridge.z) < 12) continue;
      const h = 16 + Math.floor(hash2i(390, z, 71) * 38);
      const mat = [B.APT_RED, B.APT_BROWN, B.PREWAR_BRICK, B.GLASS_SLATE, B.GLASS_BLUE][Math.floor(hash2i(385, z, 33) * 5)];
      this.fill(382, SIDEWALK_Y + 1, z, WORLD_X - 2, SIDEWALK_Y + h, Math.min(448, z + 14), mat);
      this.fill(382, SIDEWALK_Y + h, z, WORLD_X - 2, SIDEWALK_Y + h, Math.min(448, z + 14), B.ROOF_TAR);
    }

    // 4. Massive Manhattan Island Slab, Seawalls, Ring Highway & Street Grid!
    for (let z = 0; z < WORLD_Z; z++) {
      for (let x = 128; x < 342; x++) {
        if (!this.getManhattanMask(x, z)) continue;
        for (let y = 1; y <= STREET_Y; y++) {
          this.set(x, y, z, y < 4 ? B.DEEPSLATE : (y < 14 ? B.STONE : B.DIRT));
        }
        const onEdge = !this.getManhattanMask(x - 1, z) || !this.getManhattanMask(x + 1, z)
          || !this.getManhattanMask(x, z - 1) || !this.getManhattanMask(x, z + 1);
        if (onEdge) {
          for (let y = 11; y <= SIDEWALK_Y; y++) this.set(x, y, z, B.CURB);
          this.heightMap[z * WORLD_X + x] = SIDEWALK_Y;
          continue;
        }
        if (this.isRoad(x, z)) {
          const isAv = AVENUES_X.some((ax) => x === ax);
          const isSt = STREETS_Z.some((sz) => z === sz);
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

    // 5. Waterfront Piers jutting into the Hudson River
    for (const pz of [170, 224, 276, 330, 384]) {
      this.fill(118, 14, pz, 138, 14, pz + 4, B.OAK_PLANKS);
      for (let x = 119; x <= 135; x += 5) {
        this.fill(x, 6, pz, x, 13, pz, B.WOOD_DARK);
        this.fill(x, 6, pz + 4, x, 13, pz + 4, B.WOOD_DARK);
      }
      this.set(119, 15, pz + 2, B.STREET_LAMP);
      this.set(129, 15, pz, B.PARK_LAMP);
      this.set(129, 15, pz + 4, B.PARK_LAMP);
    }

    // 6. Expanded Central Park Oasis
    this.buildCentralPark(rng);

    // 7. Battery Park green tip (south of south ring road!)
    for (let z = 437; z <= 450; z++) {
      for (let x = 152; x <= 312; x++) {
        if (this.getManhattanMask(x, z)) {
          this.set(x, SIDEWALK_Y, z, rng() > 0.25 ? B.GRASS : B.PARK_PATH);
          if (rng() < 0.04) this.placeTree(x, SIDEWALK_Y + 1, z, rng() > 0.35 ? 'oak' : 'cherry', rng);
        }
      }
    }

    // 8. Build Manhattan Skyscrapers, Landmarks, 3 East River Bridges & ZERO-CLIPPING Working Subway!
    buildCitySkyline(this, rng);
    buildLandmarksAndSubway(this, rng);

    // 9. Streetlights placed STRICTLY on sidewalks outside ALL roads, bridges, parks & landmarks!
    for (const ax of AVENUES_X) {
      for (let z = 48; z < 430; z += 24) {
        if (z >= LANDMARKS.centralPark.z0 - 2 && z <= LANDMARKS.centralPark.z1 + 2 && ax >= LANDMARKS.centralPark.x0 - 2 && ax <= LANDMARKS.centralPark.x1 + 2) continue;
        for (const ox of [ax - 3, ax + 3]) {
          if (this.isRoad(ox, z)) continue;
          if (!this.getManhattanMask(ox, z)) continue;
          if (ox >= 248 && ox <= 296 && z >= 242 && z <= 284) continue; // skip Grand Central!
          if (this.get(ox, SIDEWALK_Y + 1, z) === B.AIR && this.get(ox, SIDEWALK_Y, z) === B.SIDEWALK) {
            this.fill(ox, SIDEWALK_Y + 1, z, ox, SIDEWALK_Y + 3, z, B.STEEL_BEAM);
            this.set(ox, SIDEWALK_Y + 4, z, B.STREET_LAMP);
          }
        }
      }
    }
  }

  buildMinecraftWilderness(rng) {
    // Sweeping classic Minecraft biome peninsula (West side, X: 4..104, Z: 150..396)
    // Pure dramatic voxel landscape: terraced emerald hills, alpine cliff, waterfall cave, forest, wildflowers, lake & stream!
    const cx = 52, cz = 268;
    for (let z = 148; z <= 398; z++) {
      for (let x = 4; x <= 106; x++) {
        const dx = (x - cx) / 50;
        const dz = (z - cz) / 118;
        const radial = Math.hypot(dx, dz);
        const edgeN = (fbm2(x * 0.04, z * 0.04, 3, 21) - 0.5) * 0.35;
        const land = 1.0 - smoothstep(0.68, 1.04, radial + edgeN);
        if (land <= 0.01) continue;

        const hills = fbm2(x * 0.036, z * 0.036, 4, 42) * 24;
        const ridge = Math.pow(smoothstep(48, 14, x), 1.35) * 22 * (1 - smoothstep(0.6, 1.0, Math.abs(dz)));
        const topY = Math.round(WATER_Y - 1 + land * (10 + hills + ridge));

        for (let y = 1; y <= topY; y++) {
          let blk = B.STONE;
          if (y === topY) blk = topY <= WATER_Y + 1 ? B.SAND : (topY > 46 ? B.STONE : B.GRASS);
          else if (y >= topY - 3 && topY > WATER_Y + 1 && topY <= 45) blk = B.DIRT;
          else if (y < 4) blk = B.DEEPSLATE;
          else if (y < topY - 2) {
            const oh = hash2i(x * 7 + y, z * 13 + y, 888);
            if (oh > 0.972 && y < 24) blk = B.DIAMOND_ORE;
            else if (oh > 0.945 && y < 28) blk = B.GOLD_ORE;
            else if (oh > 0.905) blk = B.IRON_ORE;
            else if (oh > 0.855) blk = B.COAL_ORE;
          }
          this.set(x, y, z, blk);
        }
        for (let y = topY + 1; y <= WATER_Y; y++) this.set(x, y, z, B.WATER);
        this.heightMap[z * WORLD_X + x] = topY;
      }
    }

    // Lush emerald pond & cascading Minecraft waterfall tumbling down the cliff face!
    const wfX = 34, wfZ = 266;
    for (let y = 14; y <= 40; y++) {
      this.fill(wfX, y, wfZ, wfX + 1, y, wfZ + 2, B.WATER);
    }
    // Natural rocky cave grotto behind the waterfall with ore seams & subtle warm glow
    this.fill(wfX - 6, 22, wfZ - 3, wfX - 1, 27, wfZ + 5, B.AIR);
    this.set(wfX - 5, 24, wfZ + 1, B.DIAMOND_ORE);
    this.set(wfX - 4, 25, wfZ + 3, B.GOLD_ORE);
    this.set(wfX - 4, 22, wfZ - 2, B.TORCH);
    this.set(wfX - 4, 22, wfZ + 4, B.TORCH);

    // Winding river valley stream running from waterfall base out to Hudson River
    for (let x = wfX + 2; x <= 104; x++) {
      const bz = Math.round(wfZ + Math.sin(x * 0.085) * 9);
      for (let dz = -2; dz <= 2; dz++) {
        const gh = this.heightMap[(bz + dz) * WORLD_X + x];
        const wy = WATER_Y;
        for (let y = wy + 1; y <= gh + 4; y++) this.set(x, y, bz + dz, B.AIR);
        this.set(x, wy - 1, bz + dz, B.SAND);
        this.set(x, wy, bz + dz, B.WATER);
      }
    }

    // Dense scenic multi-biome forest: Oak, Birch, Spruce & Autumn edges
    for (let i = 0; i < 240; i++) {
      const tx = 14 + Math.floor(rng() * 82);
      const tz = 166 + Math.floor(rng() * 212);
      const gy = this.heightMap[tz * WORLD_X + tx];
      if (gy > WATER_Y + 2 && gy < 45 && this.get(tx, gy, tz) === B.GRASS) {
        const r = rng();
        const sp = tx < 42 && r < 0.45 ? 'spruce' : r < 0.25 ? 'birch' : r < 0.14 ? 'autumn' : 'oak';
        this.placeTree(tx, gy + 1, tz, sp, rng);
      }
    }
    // Carpet of swaying tall grass & wildflowers across sunny meadows!
    for (let z = 164; z < 386; z++) {
      for (let x = 14; x < 98; x++) {
        const gy = this.heightMap[z * WORLD_X + x];
        if (gy > WATER_Y + 2 && gy < 45 && this.get(x, gy, z) === B.GRASS && this.get(x, gy + 1, z) === B.AIR) {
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
    for (let z = z0; z <= z1; z++) {
      for (let x = x0; x <= x1; x++) {
        const roll = Math.round(fbm2(x * 0.06, z * 0.06, 2, 303) * 2.4);
        const top = SIDEWALK_Y + (x <= x0 + 3 || x >= x1 - 3 || z <= z0 + 3 || z >= z1 - 3 ? 0 : roll);
        this.fill(x, STREET_Y + 1, z, x, top, z, B.DIRT);
        this.set(x, top, z, B.GRASS);
        this.heightMap[z * WORLD_X + x] = top;
        if (x === x0 || x === x1 || z === z0 || z === z1) this.set(x, SIDEWALK_Y + 1, z, B.STONE_BRICK);
      }
    }

    // Jacqueline Kennedy Onassis Reservoir (North)
    for (let z = 62; z <= 98; z++) {
      for (let x = 200; x <= 268; x++) {
        const d = Math.hypot((x - 234) / 34, (z - 80) / 18);
        if (d < 0.92) {
          this.fill(x, SIDEWALK_Y - 2, z, x, SIDEWALK_Y + 4, z, B.AIR);
          this.set(x, SIDEWALK_Y - 2, z, B.SAND);
          this.fill(x, SIDEWALK_Y - 1, z, x, SIDEWALK_Y, z, B.WATER);
          this.heightMap[z * WORLD_X + x] = SIDEWALK_Y;
        } else if (d < 1.04) this.set(x, SIDEWALK_Y, z, B.PARK_PATH);
      }
    }

    // The Lake (South-Central!)
    for (let z = 128; z <= 162; z++) {
      for (let x = 198; x <= 262; x++) {
        const w = fbm2(x * 0.07, z * 0.07, 2, 777) * 0.25;
        const d = Math.hypot((x - 230) / 28, (z - 145) / 14) + w - 0.12;
        if (d < 0.88) {
          this.fill(x, SIDEWALK_Y - 2, z, x, SIDEWALK_Y + 5, z, B.AIR);
          this.set(x, SIDEWALK_Y - 2, z, B.SAND);
          this.fill(x, SIDEWALK_Y - 1, z, x, SIDEWALK_Y, z, B.WATER);
          this.heightMap[z * WORLD_X + x] = SIDEWALK_Y;
        } else if (d < 1.02) this.set(x, SIDEWALK_Y, z, B.SAND);
      }
    }

    // Iconic Arched Bow Bridge crossing The Lake!
    for (let x = 220; x <= 240; x++) {
      const t = (x - 230) / 10;
      const by = SIDEWALK_Y + 1 + Math.round((1 - t * t) * 2.8);
      this.fill(x, by, 143, x, by, 147, B.QUARTZ);
      this.set(x, by + 1, 143, B.WHITE_ARCH);
      this.set(x, by + 1, 147, B.WHITE_ARCH);
    }

    // Bethesda Terrace & Angel Fountain
    this.fill(224, SIDEWALK_Y, 164, 246, SIDEWALK_Y, 178, B.LIMESTONE);
    this.fill(231, SIDEWALK_Y, 168, 239, SIDEWALK_Y, 174, B.WATER);
    this.boxShell(230, SIDEWALK_Y + 1, 167, 240, SIDEWALK_Y + 1, 175, B.QUARTZ);
    this.fill(235, SIDEWALK_Y + 1, 171, 235, SIDEWALK_Y + 3, 171, B.QUARTZ);
    this.set(235, SIDEWALK_Y + 4, 171, B.GOLD_TRIM);

    // Park promenades + vintage lamps & benches
    for (let z = z0 + 2; z < z1 - 1; z++) {
      const p1 = Math.round(196 + Math.sin(z * 0.06) * 4);
      const p2 = Math.round(270 + Math.cos(z * 0.05) * 4);
      for (const px of [p1, p2]) {
        const py = this.heightMap[z * WORLD_X + px];
        this.fill(px - 1, py, z, px + 1, py, z, B.PARK_PATH);
        if (z % 18 === 0) {
          this.set(px + 2, py + 1, z, B.PARK_LAMP);
          this.set(px - 2, py + 1, z + 6, B.PARK_BENCH);
        }
      }
    }

    // Lush Multi-Species Forest (320+ trees!)
    for (let i = 0; i < 320; i++) {
      const tx = x0 + 3 + Math.floor(rng() * (x1 - x0 - 6));
      const tz = z0 + 3 + Math.floor(rng() * (z1 - z0 - 6));
      if (tx > 214 && tx < 252 && tz > 102 && tz < 122) continue; // Great Lawn!
      if (this.get(tx, SIDEWALK_Y, tz) === B.WATER || this.get(tx, SIDEWALK_Y, tz) === B.PARK_PATH || this.get(tx, SIDEWALK_Y, tz) === B.LIMESTONE) continue;
      const gy = this.heightMap[tz * WORLD_X + tx];
      if (this.get(tx, gy, tz) !== B.GRASS) continue;
      const r = rng();
      const sp = tz > 158 && r < 0.34 ? 'cherry' : r < 0.28 ? 'autumn' : r < 0.50 ? 'birch' : r < 0.62 ? 'spruce' : 'oak';
      this.placeTree(tx, gy + 1, tz, sp, rng);
    }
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
