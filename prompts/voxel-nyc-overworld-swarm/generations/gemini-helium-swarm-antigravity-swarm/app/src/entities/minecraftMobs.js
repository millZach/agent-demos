/**
 * minecraftMobs.js — Classic Minecraft Overworld Mobs, Villagers, Torch Embers & Campfire Smoke
 *
 * Brings the surrounding Minecraft Overworld biomes to life around Voxel NYC:
 *   - 30 Minecraft Sheep (white, cream, light grey, warm brown, + 3 rare iconic PINK sheep!)
 *   - 20 Minecraft Cows (brown with white dairy patches, grey horns, pale snout)
 *   - 18 Minecraft Pigs (bright pink, protruding 3D rectangular snout, dark nostrils)
 *   - 16 Minecraft Chickens (crisp white, fluttering wings, yellow beak, red wattle, pecking)
 *   - 12 Minecraft Villagers (tall head, big rectangular nose, unibrow, folded arms, iconic robes)
 *   - Classic glowing torch ember sparks & rising blocky campfire smoke puffs
 *
 * Uses zero-allocation per-frame updates and emits boxes directly into InstanceBatch.
 */

import { WATER_LEVEL, GROUND_Y, BLOCK } from '../core/contracts.js';
import { mulberry32 } from '../core/voxelStore.js';

const TWO_PI = Math.PI * 2;
const MIN_WALKABLE_Y = WATER_LEVEL + 1; // Water occupies y <= 12; dry land starts >= 13

// Default biome fallback zones matching buildMinecraftOverworld() layout
const DEFAULT_ZONES = Object.freeze({
  village: Object.freeze({ x0: -110, x1: -24, z0: 250, z1: 370 }),
  westHills: Object.freeze({ x0: -130, x1: -30, z0: 80, z1: 240 }),
  eastForest: Object.freeze({ x0: 462, x1: 540, z0: 260, z1: 460 }),
  northTaiga: Object.freeze({ x0: 100, x1: 340, z0: -70, z1: -15 }),
});

// Classic Minecraft sheep wool palettes
const SHEEP_WHITE = Object.freeze([0.93, 0.93, 0.91]);
const SHEEP_CREAM = Object.freeze([0.91, 0.86, 0.75]);
const SHEEP_GREY = Object.freeze([0.66, 0.67, 0.69]);
const SHEEP_BROWN = Object.freeze([0.46, 0.31, 0.21]);
const SHEEP_PINK = Object.freeze([0.95, 0.54, 0.73]); // Rare iconic pink Minecraft sheep!
const SHEEP_SKIN = Object.freeze([0.84, 0.70, 0.60]);
const SHEEP_MUZZLE = Object.freeze([0.74, 0.56, 0.49]);

// Classic Minecraft cow palette
const COW_HIDE = Object.freeze([0.29, 0.19, 0.13]);
const COW_PATCH = Object.freeze([0.86, 0.84, 0.80]);
const COW_SNOUT = Object.freeze([0.70, 0.64, 0.61]);
const COW_HORN = Object.freeze([0.70, 0.69, 0.66]);
const COW_UDDER = Object.freeze([0.92, 0.66, 0.72]);

// Classic Minecraft pig palette
const PIG_BODY = Object.freeze([0.94, 0.59, 0.63]);
const PIG_BODY_ALT = Object.freeze([0.91, 0.54, 0.58]);
const PIG_SNOUT = Object.freeze([0.96, 0.47, 0.54]);
const PIG_NOSTRIL = Object.freeze([0.42, 0.18, 0.21]);

// Classic Minecraft chicken palette
const CHICK_WHITE = Object.freeze([0.96, 0.96, 0.95]);
const CHICK_WING = Object.freeze([0.90, 0.90, 0.88]);
const CHICK_BEAK = Object.freeze([0.95, 0.77, 0.13]);
const CHICK_WATTLE = Object.freeze([0.88, 0.12, 0.12]);
const CHICK_LEG = Object.freeze([0.86, 0.66, 0.16]);

// Classic Minecraft villager palettes
const VILLAGER_SKIN = Object.freeze([0.76, 0.55, 0.41]);
const VILLAGER_NOSE = Object.freeze([0.69, 0.47, 0.34]);
const VILLAGER_BROW = Object.freeze([0.22, 0.14, 0.09]);
const VILLAGER_EYE_GREEN = Object.freeze([0.19, 0.60, 0.26]);

const VILLAGER_ROLES = Object.freeze([
  // Farmer (brown robe + straw sun hat)
  Object.freeze({
    robe: Object.freeze([0.45, 0.29, 0.17]),
    trim: Object.freeze([0.34, 0.21, 0.12]),
    accent: Object.freeze([0.62, 0.48, 0.28]),
    hat: 'straw',
  }),
  // Emerald Plains / Cleric
  Object.freeze({
    robe: Object.freeze([0.14, 0.50, 0.27]),
    trim: Object.freeze([0.10, 0.36, 0.19]),
    accent: Object.freeze([0.24, 0.82, 0.44]),
    hat: 'none',
  }),
  // Librarian (crisp white robe + red sash & hat)
  Object.freeze({
    robe: Object.freeze([0.89, 0.87, 0.82]),
    trim: Object.freeze([0.74, 0.71, 0.66]),
    accent: Object.freeze([0.74, 0.16, 0.16]),
    hat: 'librarian',
  }),
  // Armorer / Blacksmith (charcoal + brown apron)
  Object.freeze({
    robe: Object.freeze([0.25, 0.24, 0.24]),
    trim: Object.freeze([0.46, 0.30, 0.19]),
    accent: Object.freeze([0.62, 0.62, 0.64]),
    hat: 'none',
  }),
  // Butcher / Merchant (deep rust robe + white apron)
  Object.freeze({
    robe: Object.freeze([0.58, 0.24, 0.18]),
    trim: Object.freeze([0.90, 0.88, 0.84]),
    accent: Object.freeze([0.86, 0.68, 0.20]),
    hat: 'band',
  }),
]);

function clamp(v, lo, hi) {
  return v < lo ? lo : v > hi ? hi : v;
}

function wrapAngle(a) {
  while (a > Math.PI) a -= TWO_PI;
  while (a < -Math.PI) a += TWO_PI;
  return a;
}

function lerpAngle(a, b, t) {
  return a + wrapAngle(b - a) * t;
}

/**
 * Push a box in local mob space (+Z = forward, +X = right, +Y = up).
 * Matches ENTITY_VERT rotation identically:
 *   wx = ox + lx * c + lz * s
 *   wz = oz - lx * s + lz * c
 */
function pushLocal(batch, ox, oy, oz, c, s, rotY, lx, ly, lz, sx, sy, sz, col, emissive = 0, roughness = 0.82) {
  const wx = ox + lx * c + lz * s;
  const wz = oz - lx * s + lz * c;
  batch.pushBox(wx, oy + ly, wz, sx, sy, sz, rotY, col[0], col[1], col[2], emissive, roughness);
}

function pushLocalRGB(batch, ox, oy, oz, c, s, rotY, lx, ly, lz, sx, sy, sz, r, g, b, emissive = 0, roughness = 0.82) {
  const wx = ox + lx * c + lz * s;
  const wz = oz - lx * s + lz * c;
  batch.pushBox(wx, oy + ly, wz, sx, sy, sz, rotY, r, g, b, emissive, roughness);
}

function normalizePoint(p, fallbackY = GROUND_Y + 1) {
  if (!p) return null;
  if (Array.isArray(p) && p.length >= 2) {
    if (p.length >= 3 && Number.isFinite(p[0]) && Number.isFinite(p[1]) && Number.isFinite(p[2])) {
      return { x: p[0], y: p[1], z: p[2] };
    }
    if (Number.isFinite(p[0]) && Number.isFinite(p[1])) {
      return { x: p[0], y: fallbackY, z: p[1] };
    }
    return null;
  }
  if (typeof p === 'object' && Number.isFinite(p.x) && Number.isFinite(p.z)) {
    return { x: p.x, y: Number.isFinite(p.y) ? p.y : fallbackY, z: p.z };
  }
  return null;
}

function normalizeRect(rect, fallback) {
  if (!rect) return fallback;
  if (Number.isFinite(rect.x0) && Number.isFinite(rect.x1) && Number.isFinite(rect.z0) && Number.isFinite(rect.z1)) {
    return {
      x0: Math.min(rect.x0, rect.x1),
      x1: Math.max(rect.x0, rect.x1),
      z0: Math.min(rect.z0, rect.z1),
      z1: Math.max(rect.z0, rect.z1),
    };
  }
  if (Number.isFinite(rect.minX) && Number.isFinite(rect.maxX) && Number.isFinite(rect.minZ) && Number.isFinite(rect.maxZ)) {
    return {
      x0: Math.min(rect.minX, rect.maxX),
      x1: Math.max(rect.minX, rect.maxX),
      z0: Math.min(rect.minZ, rect.maxZ),
      z1: Math.max(rect.minZ, rect.maxZ),
    };
  }
  if (Number.isFinite(rect.x) && Number.isFinite(rect.z) && Number.isFinite(rect.radius)) {
    const r = Math.max(4, rect.radius);
    return { x0: rect.x - r, x1: rect.x + r, z0: rect.z - r, z1: rect.z + r };
  }
  return fallback;
}

function buildSkipSets() {
  const skipCanopy = new Set([
    BLOCK.AIR,
    BLOCK.WATER,
    BLOCK.OAK_LEAVES,
    BLOCK.AUTUMN_LEAVES_GOLD,
    BLOCK.AUTUMN_LEAVES_RED,
    BLOCK.CHERRY_LEAVES,
    BLOCK.PINE_LEAVES,
    BLOCK.WILLOW_LEAVES,
    BLOCK.TORCH_FLAME,
    BLOCK.LAMP_GLOW,
    BLOCK.TRAFFIC_LIGHT_POLE,
  ]);
  const avoidStandOn = new Set([
    BLOCK.AIR,
    BLOCK.WATER,
    BLOCK.OAK_LOG,
    BLOCK.BIRCH_LOG,
    BLOCK.WOOD_PLANKS,
    BLOCK.GLASS_SKY,
    BLOCK.GLASS_DARK,
    BLOCK.GLASS_GOLD,
    BLOCK.GLASS_CLEAR,
    BLOCK.TORCH_FLAME,
    BLOCK.LAMP_GLOW,
  ]);

  // Safely include expanded Minecraft block IDs (65..76) if present in contracts.js
  if (BLOCK.TORCH_POST !== undefined) {
    skipCanopy.add(BLOCK.TORCH_POST);
    avoidStandOn.add(BLOCK.TORCH_POST);
  }
  if (BLOCK.CRAFTING_TABLE !== undefined) avoidStandOn.add(BLOCK.CRAFTING_TABLE);
  if (BLOCK.FURNACE !== undefined) avoidStandOn.add(BLOCK.FURNACE);
  if (BLOCK.HAY_BALE !== undefined) avoidStandOn.add(BLOCK.HAY_BALE);
  if (BLOCK.WHEAT_CROP !== undefined) {
    skipCanopy.add(BLOCK.WHEAT_CROP);
  }
  if (BLOCK.MUSHROOM_RED !== undefined) {
    skipCanopy.add(BLOCK.MUSHROOM_RED);
    avoidStandOn.add(BLOCK.MUSHROOM_RED);
  }
  return { skipCanopy, avoidStandOn };
}

export class MinecraftMobSystem {
  constructor(store) {
    this.store = store || null;
    this.rng = mulberry32(19980517);
    this.time = 0;

    const sets = buildSkipSets();
    this._skipCanopy = sets.skipCanopy;
    this._avoidStandOn = sets.avoidStandOn;
    this._torchBlockId = BLOCK.TORCH_POST !== undefined ? BLOCK.TORCH_POST : -1;
    this._wheatBlockId = BLOCK.WHEAT_CROP !== undefined ? BLOCK.WHEAT_CROP : -1;
    this._farmlandBlockId = BLOCK.FARMLAND !== undefined ? BLOCK.FARMLAND : -1;

    this.zones = this._resolveZones();
    this.farmAnchors = [];
    this.pathAnchors = [];
    this.torches = [];
    this.campfires = [];

    this._resolveLandmarksAndProps();

    // Mob pools
    this.sheep = [];     // 30 (incl. 3 rare pink sheep!)
    this.cows = [];      // 20
    this.pigs = [];      // 18
    this.chickens = [];  // 16
    this.villagers = []; // 12
    this.allMobs = [];   // flat list for fast update

    this._spawnAllMobs();

    // Ambient torch embers & blocky campfire smoke
    this.embers = this._initEmbers();
    this.smokePuffs = this._initSmokePuffs();
  }

  _resolveZones() {
    const mc = this.store?.landmarks?.minecraft || {};
    const village = normalizeRect(mc.villageBounds || mc.village, DEFAULT_ZONES.village);
    const westHills = normalizeRect(mc.westHillsBounds || mc.westHills, DEFAULT_ZONES.westHills);
    const eastForest = normalizeRect(mc.eastForestBounds || mc.eastForest, DEFAULT_ZONES.eastForest);
    const northTaiga = normalizeRect(mc.northTaigaBounds || mc.northTaiga, DEFAULT_ZONES.northTaiga);
    return { village, westHills, eastForest, northTaiga };
  }

  _resolveLandmarksAndProps() {
    const mc = this.store?.landmarks?.minecraft || {};

    // Village center fallback
    const villageCenter = normalizePoint(mc.villageCenter) || {
      x: (this.zones.village.x0 + this.zones.village.x1) * 0.5,
      y: GROUND_Y + 1,
      z: (this.zones.village.z0 + this.zones.village.z1) * 0.5,
    };
    this.villageCenter = villageCenter;

    // Collect wheat farm anchors if provided
    const rawFarms = mc.wheatFarms || mc.farms || [];
    if (Array.isArray(rawFarms)) {
      for (let i = 0; i < rawFarms.length; i++) {
        const f = rawFarms[i];
        const pt = normalizePoint(f);
        if (pt) {
          this.farmAnchors.push(pt);
        } else {
          const r = normalizeRect(f, null);
          if (r) {
            this.farmAnchors.push({ x: (r.x0 + r.x1) * 0.5, y: GROUND_Y + 1, z: (r.z0 + r.z1) * 0.5 });
          }
        }
      }
    }

    // Collect path / cabin / house anchors for villagers
    const rawPaths = mc.paths || mc.cottages || mc.houses || mc.villagePOIs || [];
    if (Array.isArray(rawPaths)) {
      for (let i = 0; i < rawPaths.length; i++) {
        const pt = normalizePoint(rawPaths[i]);
        if (pt) this.pathAnchors.push(pt);
      }
    }
    const cabin = normalizePoint(mc.cabin || mc.survivalCabin);
    if (cabin) this.pathAnchors.push(cabin);

    // Collect campfire anchors
    const rawCampfires = mc.campfires || (mc.campfire ? [mc.campfire] : []);
    if (Array.isArray(rawCampfires)) {
      for (let i = 0; i < rawCampfires.length; i++) {
        const pt = normalizePoint(rawCampfires[i]);
        if (pt) this.campfires.push(pt);
      }
    }

    // Collect torch anchors
    const rawTorches = mc.torches || [];
    if (Array.isArray(rawTorches)) {
      for (let i = 0; i < rawTorches.length && this.torches.length < 48; i++) {
        const pt = normalizePoint(rawTorches[i]);
        if (pt) this.torches.push(pt);
      }
    }

    // Fast bounded scan in the West Bank village region if torches/farms weren't fully populated
    if (this.store && (this.torches.length < 8 || this.farmAnchors.length === 0)) {
      const v = this.zones.village;
      const minX = Math.floor(v.x0 - 8);
      const maxX = Math.floor(v.x1 + 8);
      const minZ = Math.floor(v.z0 - 8);
      const maxZ = Math.floor(v.z1 + 8);
      const foundFarms = [];

      for (let z = minZ; z <= maxZ; z += 1) {
        for (let x = minX; x <= maxX; x += 1) {
          if (!this.store.inBounds(x, GROUND_Y, z)) continue;
          const topY = this.store.getHighestSolidY(x, z);
          if (topY < MIN_WALKABLE_Y) continue;
          const topId = this.store.get(x, topY, z);

          if (
            this.torches.length < 40 &&
            (topId === this._torchBlockId || topId === BLOCK.TORCH_FLAME)
          ) {
            this.torches.push({ x: x + 0.5, y: topY + 0.95, z: z + 0.5 });
          } else if (
            this.torches.length < 40 &&
            (this.store.get(x, topY + 1, z) === BLOCK.TORCH_FLAME ||
             (this._torchBlockId >= 0 && this.store.get(x, topY + 1, z) === this._torchBlockId))
          ) {
            this.torches.push({ x: x + 0.5, y: topY + 1.85, z: z + 0.5 });
          }

          if (
            this.farmAnchors.length === 0 &&
            (topId === this._wheatBlockId || topId === this._farmlandBlockId) &&
            (x % 4 === 0 && z % 4 === 0) &&
            foundFarms.length < 18
          ) {
            foundFarms.push({ x: x + 0.5, y: topY + 1, z: z + 0.5 });
          }
        }
      }

      if (this.farmAnchors.length === 0 && foundFarms.length > 0) {
        this.farmAnchors = foundFarms;
      }
    }

    // Also add torches from the survival cabin / west hills if cabin exists
    if (this.torches.length === 0) {
      const vc = this.villageCenter;
      const fallbackOffsets = [
        [-18, -14], [-8, -18], [6, -12], [14, -4],
        [-22, 4], [-10, 8], [2, 10], [16, 12],
        [-14, 22], [0, 24], [10, 20], [-28, -4],
      ];
      for (let i = 0; i < fallbackOffsets.length; i++) {
        const tx = vc.x + fallbackOffsets[i][0];
        const tz = vc.z + fallbackOffsets[i][1];
        const gy = this._getWalkableGroundY(tx, tz, false);
        if (gy !== null) {
          this.torches.push({ x: tx + 0.5, y: gy + 1.0, z: tz + 0.5 });
        }
      }
    }

    // Ensure cozy survival campfires emit smoke right from real campfire flame blocks
    if (this.campfires.length === 0) {
      const exactCampfires = [
        // Hilltop survival cabin deck campfire in minecraftOverworld.js (-44, 28, 332)
        cabin ? { x: cabin.x + 2, y: cabin.y + 1, z: cabin.z + 7 } : null,
        { x: -44, y: 28, z: 332 },
        // Mountain-base campfire north of Central Park
        { x: 154, y: 22, z: -24 },
      ].filter(Boolean);

      for (let i = 0; i < exactCampfires.length; i++) {
        const cf = exactCampfires[i];
        const ix = Math.floor(cf.x);
        const iz = Math.floor(cf.z);
        const baseY = Math.floor(cf.y);
        for (let dy = -2; dy <= 2; dy++) {
          const iy = baseY + dy;
          if (this.store && this.store.inBounds(ix, iy, iz) && this.store.get(ix, iy, iz) === BLOCK.TORCH_FLAME) {
            const dup = this.campfires.some((c) => Math.abs(c.x - (ix + 0.5)) < 1 && Math.abs(c.z - (iz + 0.5)) < 1);
            if (!dup) this.campfires.push({ x: ix + 0.5, y: iy + 0.4, z: iz + 0.5 });
            break;
          }
        }
      }

      if (this.campfires.length === 0) {
        const candidateSpots = [
          { x: -64, z: 318 },
          { x: -72, z: 292 },
          { x: this.villageCenter.x + 8, z: this.villageCenter.z - 6 },
        ];
        for (let i = 0; i < candidateSpots.length; i++) {
          const s = candidateSpots[i];
          const gy = this._getWalkableGroundY(s.x, s.z, false);
          if (gy !== null) {
            this.campfires.push({ x: Math.floor(s.x) + 0.5, y: gy, z: Math.floor(s.z) + 0.5 });
            break;
          }
        }
      }
    }

    // Farm fallback near village center if none detected
    if (this.farmAnchors.length === 0) {
      const vc = this.villageCenter;
      this.farmAnchors.push(
        { x: vc.x - 10, y: GROUND_Y + 1, z: vc.z + 10 },
        { x: vc.x + 8, y: GROUND_Y + 1, z: vc.z + 14 },
        { x: vc.x - 14, y: GROUND_Y + 1, z: vc.z - 8 },
      );
    }

    // Path anchor fallback for villagers
    if (this.pathAnchors.length === 0) {
      const vc = this.villageCenter;
      this.pathAnchors.push(
        { x: vc.x, y: GROUND_Y + 1, z: vc.z },
        { x: vc.x - 14, y: GROUND_Y + 1, z: vc.z + 6 },
        { x: vc.x + 12, y: GROUND_Y + 1, z: vc.z + 4 },
        { x: vc.x - 6, y: GROUND_Y + 1, z: vc.z - 14 },
        { x: vc.x + 10, y: GROUND_Y + 1, z: vc.z - 12 },
      );
    }
  }

  /**
   * Snap (x, z) cleanly to solid non-water, non-foliage walkable terrain.
   * Scans down past leaves, wheat crops, torches, and giant mushroom caps so mobs
   * ALWAYS stand on grass/dirt/gravel/sand/stone/farmland — never on treetops or water.
   */
  _getWalkableGroundY(x, z, requireHeadroom = true) {
    const store = this.store;
    if (!store) return GROUND_Y + 1;

    const ix = Math.floor(x);
    const iz = Math.floor(z);
    if (!store.inBounds(ix, MIN_WALKABLE_Y, iz)) return null;

    let y = store.getHighestSolidY(ix, iz);
    if (y < MIN_WALKABLE_Y) return null;

    // Scan down past tree canopy, leaves, mushroom caps, crops, and torches
    const skip = this._skipCanopy;
    let steps = 0;
    while (y >= MIN_WALKABLE_Y && steps < 48) {
      const id = store.get(ix, y, iz);
      if (!skip.has(id)) break;
      y--;
      steps++;
    }
    if (y < MIN_WALKABLE_Y) return null;

    const groundId = store.get(ix, y, iz);
    if (this._avoidStandOn.has(groundId)) return null;
    // Reject elevated cobblestone roofs/chimneys/watchtowers (keep low village cobblestone paths walkable)
    if (groundId === BLOCK.COBBLESTONE && y > 22) return null;

    // Reject cottage/cabin roofs or overhangs with hollow interior air beneath them
    if (y >= GROUND_Y + 3) {
      if (
        store.get(ix, y - 2, iz) === BLOCK.AIR ||
        store.get(ix, y - 3, iz) === BLOCK.AIR ||
        store.get(ix, y - 4, iz) === BLOCK.AIR
      ) {
        return null;
      }
    }

    // Reject submerged cells (shoreline water right on top or at same Y)
    const above1 = store.get(ix, y + 1, iz);
    if (above1 === BLOCK.WATER) return null;

    if (requireHeadroom) {
      // Ensure 2 blocks of clear space above ground (allow wheat/air/torch flame not solid walls)
      if (above1 !== BLOCK.AIR && !skip.has(above1)) return null;
      const above2 = store.get(ix, y + 2, iz);
      if (above2 !== BLOCK.AIR && !skip.has(above2)) return null;
    }

    return y + 1;
  }

  _findSpawnSpot(zone, maxTries = 64, avoidSteep = true) {
    const rng = this.rng;
    for (let t = 0; t < maxTries; t++) {
      const x = zone.x0 + rng() * (zone.x1 - zone.x0);
      const z = zone.z0 + rng() * (zone.z1 - zone.z0);
      const gy = this._getWalkableGroundY(x, z, true);
      if (gy === null) continue;

      if (avoidSteep) {
        const g1 = this._getWalkableGroundY(x + 1.5, z, false);
        const g2 = this._getWalkableGroundY(x - 1.5, z, false);
        const g3 = this._getWalkableGroundY(x, z + 1.5, false);
        const g4 = this._getWalkableGroundY(x, z - 1.5, false);
        if (
          g1 === null || g2 === null || g3 === null || g4 === null ||
          Math.abs(g1 - gy) > 2 || Math.abs(g2 - gy) > 2 ||
          Math.abs(g3 - gy) > 2 || Math.abs(g4 - gy) > 2
        ) {
          continue;
        }
      }

      return { x, y: gy, z };
    }

    // Relaxed fallback without steep check
    for (let t = 0; t < 40; t++) {
      const x = zone.x0 + rng() * (zone.x1 - zone.x0);
      const z = zone.z0 + rng() * (zone.z1 - zone.z0);
      const gy = this._getWalkableGroundY(x, z, true);
      if (gy !== null) return { x, y: gy, z };
    }
    return null;
  }

  _findSpawnNear(anchor, radius, maxTries = 40) {
    const rng = this.rng;
    for (let t = 0; t < maxTries; t++) {
      const ang = rng() * TWO_PI;
      const dist = rng() * radius;
      const x = anchor.x + Math.cos(ang) * dist;
      const z = anchor.z + Math.sin(ang) * dist;
      const gy = this._getWalkableGroundY(x, z, true);
      if (gy !== null) return { x, y: gy, z };
    }
    return null;
  }

  _createMob(kind, pos, zone, homeRadius, extra = {}) {
    const rng = this.rng;
    const yaw = rng() * TWO_PI - Math.PI;
    const mob = {
      kind,
      x: pos.x,
      y: pos.y,
      targetY: pos.y,
      z: pos.z,
      homeX: pos.x,
      homeZ: pos.z,
      homeRadius,
      zone,
      rotY: yaw,
      targetYaw: yaw,
      speed: extra.speed ?? 1.0,
      walkPhase: rng() * TWO_PI,
      idlePhase: rng() * TWO_PI,
      state: rng() < 0.45 ? 'idle' : 'walk',
      stateTimer: 1.0 + rng() * 4.0,
      actionTimer: rng() * 6.0, // grazing / pecking / flutter
      actionActive: false,
      actionBlend: 0,
      hopHeight: 0,
      wingFlap: 0,
      lastGroundX: pos.x,
      lastGroundZ: pos.z,
      scale: extra.scale ?? 1.0,
      wool: extra.wool || SHEEP_WHITE,
      bodyColor: extra.bodyColor || PIG_BODY,
      patchSeed: extra.patchSeed ?? Math.floor(rng() * 3),
      roleIdx: extra.roleIdx ?? 0,
    };
    this.allMobs.push(mob);
    return mob;
  }

  _spawnAllMobs() {
    const rng = this.rng;
    const { village, westHills, eastForest, northTaiga } = this.zones;

    // 1. Classic Minecraft Sheep (30 total — incl. 3 rare iconic PINK sheep!)
    const sheepWoolList = [
      // First 3 are our iconic rare pink Minecraft sheep right in the West Bank village meadow!
      { color: SHEEP_PINK, zone: village, nearHero: true },
      { color: SHEEP_PINK, zone: village, nearHero: true },
      { color: SHEEP_PINK, zone: westHills, nearHero: false },
      // Classic wool distribution across all Overworld biomes
      ...Array.from({ length: 15 }, (_, i) => ({
        color: SHEEP_WHITE,
        zone: i < 6 ? village : i < 10 ? westHills : i < 13 ? eastForest : northTaiga,
      })),
      ...Array.from({ length: 6 }, (_, i) => ({
        color: SHEEP_CREAM,
        zone: i < 2 ? village : i < 4 ? westHills : i < 5 ? eastForest : northTaiga,
      })),
      ...Array.from({ length: 3 }, (_, i) => ({
        color: SHEEP_GREY,
        zone: i === 0 ? village : i === 1 ? westHills : northTaiga,
      })),
      ...Array.from({ length: 3 }, (_, i) => ({
        color: SHEEP_BROWN,
        zone: i === 0 ? village : i === 1 ? eastForest : westHills,
      })),
    ];

    for (let i = 0; i < sheepWoolList.length; i++) {
      const cfg = sheepWoolList[i];
      let pos = null;
      if (cfg.nearHero) {
        pos = this._findSpawnNear(
          { x: this.villageCenter.x + (i === 0 ? 10 : -8), z: this.villageCenter.z + (i === 0 ? 4 : -6) },
          14,
          40
        );
      }
      if (!pos) pos = this._findSpawnSpot(cfg.zone);
      if (!pos) pos = this._findSpawnSpot(village);
      if (!pos) continue;

      const s = this._createMob('sheep', pos, cfg.zone, 16 + rng() * 10, {
        speed: 0.72 + rng() * 0.35,
        wool: cfg.color,
        scale: 0.96 + rng() * 0.14,
      });
      this.sheep.push(s);
    }

    // 2. Classic Minecraft Cows (20 total)
    for (let i = 0; i < 20; i++) {
      const zone = i < 7 ? village : i < 12 ? westHills : i < 16 ? eastForest : northTaiga;
      const pos = this._findSpawnSpot(zone) || this._findSpawnSpot(village);
      if (!pos) continue;

      const c = this._createMob('cow', pos, zone, 15 + rng() * 10, {
        speed: 0.62 + rng() * 0.28,
        scale: 0.96 + rng() * 0.14,
        patchSeed: i % 3,
      });
      this.cows.push(c);
    }

    // 3. Classic Minecraft Pigs (18 total)
    for (let i = 0; i < 18; i++) {
      const zone = i < 8 ? village : i < 12 ? westHills : i < 15 ? eastForest : northTaiga;
      const pos = this._findSpawnSpot(zone) || this._findSpawnSpot(village);
      if (!pos) continue;

      const p = this._createMob('pig', pos, zone, 13 + rng() * 9, {
        speed: 0.78 + rng() * 0.38,
        bodyColor: i % 3 === 0 ? PIG_BODY_ALT : PIG_BODY,
        scale: 0.94 + rng() * 0.14,
      });
      this.pigs.push(p);
    }

    // 4. Classic Minecraft Chickens (16 total — clustered around village wheat farms!)
    for (let i = 0; i < 16; i++) {
      let pos = null;
      let homeRadius = 9 + rng() * 6;
      let zone = village;
      if (i < 11 && this.farmAnchors.length > 0) {
        const farm = this.farmAnchors[i % this.farmAnchors.length];
        pos = this._findSpawnNear(farm, 9, 40);
      } else {
        zone = i < 14 ? village : eastForest;
        pos = this._findSpawnSpot(zone);
        homeRadius = 11 + rng() * 6;
      }
      if (!pos) pos = this._findSpawnSpot(village);
      if (!pos) continue;

      const ch = this._createMob('chicken', pos, zone, homeRadius, {
        speed: 0.95 + rng() * 0.45,
        scale: 0.94 + rng() * 0.14,
      });
      this.chickens.push(ch);
    }

    // 5. Classic Minecraft Villagers (12 total — strolling village paths & wheat farms!)
    for (let i = 0; i < 12; i++) {
      const anchor = this.pathAnchors[i % this.pathAnchors.length];
      let pos = this._findSpawnNear(anchor, 8, 40);
      if (!pos) pos = this._findSpawnSpot(village);
      if (!pos) continue;

      const v = this._createMob('villager', pos, village, 16 + rng() * 8, {
        speed: 0.88 + rng() * 0.35,
        roleIdx: i % VILLAGER_ROLES.length,
        scale: 0.98 + rng() * 0.08,
      });
      this.villagers.push(v);
    }
  }

  _initEmbers() {
    const rng = this.rng;
    const embers = [];

    // Warm floating ember sparks above village torches
    const torchCount = this.torches.length;
    if (torchCount > 0) {
      const sparksPerTorch = torchCount > 20 ? 2 : 3;
      for (let i = 0; i < torchCount; i++) {
        const t = this.torches[i];
        for (let s = 0; s < sparksPerTorch; s++) {
          embers.push({
            ox: t.x,
            oy: t.y,
            oz: t.z,
            phase: rng() * TWO_PI,
            lifeOffset: rng(),
            speed: 0.45 + rng() * 0.45,
            rise: 1.4 + rng() * 1.4,
            sway: 0.12 + rng() * 0.16,
            size: 0.075 + rng() * 0.045,
            warmShift: rng(),
          });
        }
      }
    }

    // Extra lively red-orange sparks rising from campfires
    for (let i = 0; i < this.campfires.length; i++) {
      const cf = this.campfires[i];
      for (let s = 0; s < 10; s++) {
        embers.push({
          ox: cf.x + (rng() - 0.5) * 0.45,
          oy: cf.y + 0.35,
          oz: cf.z + (rng() - 0.5) * 0.45,
          phase: rng() * TWO_PI,
          lifeOffset: rng(),
          speed: 0.55 + rng() * 0.55,
          rise: 3.2 + rng() * 2.8,
          sway: 0.25 + rng() * 0.35,
          size: 0.09 + rng() * 0.05,
          warmShift: rng() * 0.6,
        });
      }
    }

    return embers;
  }

  _initSmokePuffs() {
    const rng = this.rng;
    const puffs = [];
    for (let i = 0; i < this.campfires.length; i++) {
      const cf = this.campfires[i];
      for (let p = 0; p < 14; p++) {
        puffs.push({
          ox: cf.x,
          oy: cf.y + 0.65,
          oz: cf.z,
          lifeOffset: p / 14 + rng() * 0.05,
          speed: 0.16 + rng() * 0.06,
          rise: 13.0 + rng() * 3.5,
          driftX: 1.8 + rng() * 1.1,
          driftZ: -0.9 + rng() * 0.9,
          baseSize: 0.46 + rng() * 0.24,
          phase: rng() * TWO_PI,
          tone: 0.58 + rng() * 0.16,
        });
      }
    }
    return puffs;
  }

  _pickNewTargetYaw(mob) {
    const dxHome = mob.homeX - mob.x;
    const dzHome = mob.homeZ - mob.z;
    const dist2 = dxHome * dxHome + dzHome * dzHome;
    if (dist2 > mob.homeRadius * mob.homeRadius) {
      // Gently wander back toward home pasture/path
      const toward = Math.atan2(dxHome, dzHome);
      return wrapAngle(toward + (this.rng() - 0.5) * 0.9);
    }
    return wrapAngle(mob.rotY + (this.rng() - 0.5) * 2.4);
  }

  update(dt, time) {
    if (!Number.isFinite(dt) || dt < 0) dt = 0;
    if (dt > 0.1) dt = 0.1;
    this.time = Number.isFinite(time) ? time : this.time + dt;

    const mobs = this.allMobs;
    const rng = this.rng;

    for (let i = 0; i < mobs.length; i++) {
      const m = mobs[i];
      m.stateTimer -= dt;
      m.actionTimer -= dt;

      if (m.stateTimer <= 0) {
        if (m.state === 'walk') {
          m.state = 'idle';
          m.stateTimer = 1.6 + rng() * 3.8;
          // Higher chance to graze/peck right when stopping
          if (m.kind === 'sheep' || m.kind === 'cow' || m.kind === 'chicken') {
            m.actionActive = rng() < 0.72;
            m.actionTimer = 1.5 + rng() * 2.6;
          }
        } else {
          m.state = 'walk';
          m.stateTimer = 2.0 + rng() * 4.5;
          m.targetYaw = this._pickNewTargetYaw(m);
          m.actionActive = false;
        }
      }

      // Trigger occasional grazing / pecking / wing-flutter bursts
      if (m.actionTimer <= 0) {
        if (m.state === 'idle' && (m.kind === 'sheep' || m.kind === 'cow' || m.kind === 'chicken')) {
          m.actionActive = !m.actionActive;
          m.actionTimer = m.actionActive ? (1.4 + rng() * 2.4) : (1.8 + rng() * 3.0);
        } else if (m.kind === 'chicken' && m.state === 'walk') {
          m.actionActive = rng() < 0.35;
          m.actionTimer = 0.6 + rng() * 1.4;
        } else {
          m.actionActive = false;
          m.actionTimer = 1.5 + rng() * 2.5;
        }
      }

      // Blend grazing / pecking pose smoothly
      const targetBlend = m.actionActive ? 1.0 : 0.0;
      m.actionBlend += (targetBlend - m.actionBlend) * Math.min(1, dt * 6.0);

      // Gentle turning
      m.rotY = lerpAngle(m.rotY, m.targetYaw, Math.min(1, dt * 3.2));

      if (m.state === 'walk') {
        const moveStep = m.speed * dt;
        const nx = m.x + Math.sin(m.rotY) * moveStep;
        const nz = m.z + Math.cos(m.rotY) * moveStep;

        // Check ground only when entering a new voxel column
        const crossedCell = Math.floor(nx) !== Math.floor(m.lastGroundX) || Math.floor(nz) !== Math.floor(m.lastGroundZ);
        if (crossedCell) {
          const nextY = this._getWalkableGroundY(nx, nz, true);
          const insideZone =
            nx >= m.zone.x0 && nx <= m.zone.x1 &&
            nz >= m.zone.z0 && nz <= m.zone.z1;

          if (nextY !== null && insideZone && Math.abs(nextY - m.targetY) <= 1.35) {
            m.x = nx;
            m.z = nz;
            m.targetY = nextY;
            m.lastGroundX = nx;
            m.lastGroundZ = nz;
          } else {
            // Obstacle, water, cliff, or biome edge — turn back calmly!
            m.targetYaw = this._pickNewTargetYaw(m);
            m.rotY = lerpAngle(m.rotY, m.targetYaw, Math.min(1, dt * 6.0));
            m.state = 'idle';
            m.stateTimer = 0.8 + rng() * 1.6;
          }
        } else {
          m.x = nx;
          m.z = nz;
        }

        // Classic bouncy Minecraft walking phase
        const strideFreq = m.kind === 'chicken' ? 11.5 : m.kind === 'pig' ? 8.0 : m.kind === 'villager' ? 5.6 : 6.2;
        m.walkPhase += dt * strideFreq * (0.75 + m.speed * 0.35);
      } else {
        // Gentle idle breathing / head turn
        m.walkPhase *= Math.max(0, 1 - dt * 6.0);
        if (rng() < dt * 0.35) {
          m.targetYaw = wrapAngle(m.rotY + (rng() - 0.5) * 0.85);
        }
      }

      // Smooth vertical step-up (Minecraft 1-block climb hop)
      const dy = m.targetY - m.y;
      if (Math.abs(dy) > 0.002) {
        m.y += dy * Math.min(1, dt * 9.0);
      } else {
        m.y = m.targetY;
      }

      // Chicken happy wing flutter
      if (m.kind === 'chicken') {
        const flutter = m.state === 'walk' && m.actionActive ? 1 : (Math.abs(dy) > 0.08 ? 1 : 0);
        m.wingFlap += ((flutter ? 1 : 0) - m.wingFlap) * Math.min(1, dt * 10);
      }
    }
  }

  getCount() {
    return this.allMobs.length;
  }

  render(batch) {
    if (!batch) return;
    const t = this.time;

    // 1. Sheep
    for (let i = 0; i < this.sheep.length; i++) {
      this._renderSheep(batch, this.sheep[i], t);
    }

    // 2. Cows
    for (let i = 0; i < this.cows.length; i++) {
      this._renderCow(batch, this.cows[i], t);
    }

    // 3. Pigs
    for (let i = 0; i < this.pigs.length; i++) {
      this._renderPig(batch, this.pigs[i], t);
    }

    // 4. Chickens
    for (let i = 0; i < this.chickens.length; i++) {
      this._renderChicken(batch, this.chickens[i], t);
    }

    // 5. Villagers
    for (let i = 0; i < this.villagers.length; i++) {
      this._renderVillager(batch, this.villagers[i], t);
    }

    // 6. Torch embers & campfire smoke
    this._renderEmbers(batch, t);
    this._renderSmoke(batch, t);
  }

  _renderSheep(batch, m, t) {
    const x = m.x;
    const y = m.y;
    const z = m.z;
    const ry = m.rotY;
    const c = Math.cos(ry);
    const s = Math.sin(ry);
    const sc = m.scale;
    const wool = m.wool;
    const walking = m.state === 'walk' ? 1.0 : 0.0;
    const swing = Math.sin(m.walkPhase) * 0.14 * walking;
    const bob = Math.abs(Math.sin(m.walkPhase)) * 0.03 * walking + Math.sin(t * 2.1 + m.idlePhase) * 0.01;

    // 4 stubby walking legs (sheared cream lower + wool cuff upper)
    const lx = 0.25 * sc;
    const lzF = 0.37 * sc;
    const lzB = -0.37 * sc;
    const legH = 0.44 * sc;
    const legW = 0.22 * sc;

    pushLocal(batch, x, y, z, c, s, ry, -lx, legH * 0.5, lzF + swing, legW, legH, legW, SHEEP_SKIN, 0, 0.88);
    pushLocal(batch, x, y, z, c, s, ry, lx, legH * 0.5, lzF - swing, legW, legH, legW, SHEEP_SKIN, 0, 0.88);
    pushLocal(batch, x, y, z, c, s, ry, -lx, legH * 0.5, lzB - swing, legW, legH, legW, SHEEP_SKIN, 0, 0.88);
    pushLocal(batch, x, y, z, c, s, ry, lx, legH * 0.5, lzB + swing, legW, legH, legW, SHEEP_SKIN, 0, 0.88);

    // Wool leg cuffs
    pushLocal(batch, x, y, z, c, s, ry, -lx, 0.50 * sc, lzF + swing * 0.6, 0.26 * sc, 0.18 * sc, 0.26 * sc, wool, 0, 0.94);
    pushLocal(batch, x, y, z, c, s, ry, lx, 0.50 * sc, lzF - swing * 0.6, 0.26 * sc, 0.18 * sc, 0.26 * sc, wool, 0, 0.94);
    pushLocal(batch, x, y, z, c, s, ry, -lx, 0.50 * sc, lzB - swing * 0.6, 0.26 * sc, 0.18 * sc, 0.26 * sc, wool, 0, 0.94);
    pushLocal(batch, x, y, z, c, s, ry, lx, 0.50 * sc, lzB + swing * 0.6, 0.26 * sc, 0.18 * sc, 0.26 * sc, wool, 0, 0.94);

    // Chunky blocky Minecraft wool body
    pushLocal(batch, x, y + bob, z, c, s, ry, 0, 0.86 * sc, 0, 0.94 * sc, 0.72 * sc, 1.24 * sc, wool, 0, 0.96);

    // Grazing head dip + grass-munching bob
    const graze = m.actionBlend;
    const munch = graze * Math.sin(t * 11.0 + m.idlePhase) * 0.045;
    const headY = (1.10 - graze * 0.46) * sc + munch + bob * 0.6;
    const headZ = (0.72 + graze * 0.16) * sc;

    // Head base (skin face)
    pushLocal(batch, x, y, z, c, s, ry, 0, headY, headZ, 0.52 * sc, 0.50 * sc, 0.58 * sc, SHEEP_SKIN, 0, 0.84);
    // Fluffy wool crown wrapped around top & back of head
    pushLocal(batch, x, y, z, c, s, ry, 0, headY + 0.14 * sc, headZ - 0.10 * sc, 0.58 * sc, 0.30 * sc, 0.48 * sc, wool, 0, 0.95);
    // Darker sheep muzzle/nose
    pushLocal(batch, x, y, z, c, s, ry, 0, headY - 0.13 * sc, headZ + 0.285 * sc, 0.26 * sc, 0.13 * sc, 0.04 * sc, SHEEP_MUZZLE, 0, 0.86);
    // Iconic derpy outward-looking Minecraft sheep eyes (white + black pixel)
    const eyeY = headY + 0.04 * sc;
    const eyeZ = headZ + 0.295 * sc;
    pushLocalRGB(batch, x, y, z, c, s, ry, -0.155 * sc, eyeY, eyeZ, 0.11 * sc, 0.09 * sc, 0.03 * sc, 0.96, 0.96, 0.96, 0, 0.5);
    pushLocalRGB(batch, x, y, z, c, s, ry, 0.155 * sc, eyeY, eyeZ, 0.11 * sc, 0.09 * sc, 0.03 * sc, 0.96, 0.96, 0.96, 0, 0.5);
    pushLocalRGB(batch, x, y, z, c, s, ry, -0.18 * sc, eyeY, eyeZ + 0.008 * sc, 0.055 * sc, 0.09 * sc, 0.03 * sc, 0.08, 0.08, 0.10, 0, 0.4);
    pushLocalRGB(batch, x, y, z, c, s, ry, 0.18 * sc, eyeY, eyeZ + 0.008 * sc, 0.055 * sc, 0.09 * sc, 0.03 * sc, 0.08, 0.08, 0.10, 0, 0.4);
  }

  _renderCow(batch, m, t) {
    const x = m.x;
    const y = m.y;
    const z = m.z;
    const ry = m.rotY;
    const c = Math.cos(ry);
    const s = Math.sin(ry);
    const sc = m.scale;
    const walking = m.state === 'walk' ? 1.0 : 0.0;
    const swing = Math.sin(m.walkPhase) * 0.15 * walking;
    const bob = Math.abs(Math.sin(m.walkPhase)) * 0.025 * walking + Math.sin(t * 1.8 + m.idlePhase) * 0.008;

    // 4 sturdy legs
    const lx = 0.27 * sc;
    const lzF = 0.44 * sc;
    const lzB = -0.44 * sc;
    const legH = 0.64 * sc;
    const legW = 0.24 * sc;

    pushLocal(batch, x, y, z, c, s, ry, -lx, legH * 0.5, lzF + swing, legW, legH, legW, COW_HIDE, 0, 0.88);
    pushLocal(batch, x, y, z, c, s, ry, lx, legH * 0.5, lzF - swing, legW, legH, legW, COW_HIDE, 0, 0.88);
    pushLocal(batch, x, y, z, c, s, ry, -lx, legH * 0.5, lzB - swing, legW, legH, legW, COW_HIDE, 0, 0.88);
    pushLocal(batch, x, y, z, c, s, ry, lx, legH * 0.5, lzB + swing, legW, legH, legW, COW_HIDE, 0, 0.88);

    // Main brown cow torso
    pushLocal(batch, x, y + bob, z, c, s, ry, 0, 0.98 * sc, 0, 0.90 * sc, 0.74 * sc, 1.38 * sc, COW_HIDE, 0, 0.86);

    // Iconic white dairy patches (varied by patchSeed)
    if (m.patchSeed === 0) {
      pushLocal(batch, x, y + bob, z, c, s, ry, 0.21 * sc, 1.15 * sc, 0.22 * sc, 0.52 * sc, 0.44 * sc, 0.52 * sc, COW_PATCH, 0, 0.88);
      pushLocal(batch, x, y + bob, z, c, s, ry, -0.26 * sc, 0.94 * sc, -0.28 * sc, 0.42 * sc, 0.40 * sc, 0.48 * sc, COW_PATCH, 0, 0.88);
    } else if (m.patchSeed === 1) {
      pushLocal(batch, x, y + bob, z, c, s, ry, -0.18 * sc, 1.16 * sc, 0.06 * sc, 0.58 * sc, 0.42 * sc, 0.56 * sc, COW_PATCH, 0, 0.88);
      pushLocal(batch, x, y + bob, z, c, s, ry, 0.24 * sc, 0.92 * sc, -0.36 * sc, 0.44 * sc, 0.36 * sc, 0.42 * sc, COW_PATCH, 0, 0.88);
    } else {
      pushLocal(batch, x, y + bob, z, c, s, ry, 0.06 * sc, 1.18 * sc, -0.22 * sc, 0.62 * sc, 0.38 * sc, 0.52 * sc, COW_PATCH, 0, 0.88);
      pushLocal(batch, x, y + bob, z, c, s, ry, -0.24 * sc, 0.92 * sc, 0.32 * sc, 0.44 * sc, 0.38 * sc, 0.42 * sc, COW_PATCH, 0, 0.88);
    }

    // Pink udder underneath rear
    pushLocal(batch, x, y + bob, z, c, s, ry, 0, 0.58 * sc, -0.32 * sc, 0.30 * sc, 0.11 * sc, 0.36 * sc, COW_UDDER, 0, 0.82);

    // Grazing head dip
    const graze = m.actionBlend;
    const headY = (1.22 - graze * 0.44) * sc + bob * 0.5;
    const headZ = (0.84 + graze * 0.12) * sc;

    // Head block
    pushLocal(batch, x, y, z, c, s, ry, 0, headY, headZ, 0.58 * sc, 0.54 * sc, 0.44 * sc, COW_HIDE, 0, 0.85);
    // Tiny grey cow horns
    pushLocal(batch, x, y, z, c, s, ry, -0.29 * sc, headY + 0.31 * sc, headZ - 0.04 * sc, 0.09 * sc, 0.18 * sc, 0.09 * sc, COW_HORN, 0, 0.72);
    pushLocal(batch, x, y, z, c, s, ry, 0.29 * sc, headY + 0.31 * sc, headZ - 0.04 * sc, 0.09 * sc, 0.18 * sc, 0.09 * sc, COW_HORN, 0, 0.72);
    // Pale snout/muzzle
    pushLocal(batch, x, y, z, c, s, ry, 0, headY - 0.13 * sc, headZ + 0.23 * sc, 0.38 * sc, 0.20 * sc, 0.08 * sc, COW_SNOUT, 0, 0.84);
    // Eyes
    const eyeY = headY + 0.05 * sc;
    const eyeZ = headZ + 0.225 * sc;
    pushLocalRGB(batch, x, y, z, c, s, ry, -0.19 * sc, eyeY, eyeZ, 0.09 * sc, 0.09 * sc, 0.03 * sc, 0.08, 0.08, 0.10, 0, 0.4);
    pushLocalRGB(batch, x, y, z, c, s, ry, 0.19 * sc, eyeY, eyeZ, 0.09 * sc, 0.09 * sc, 0.03 * sc, 0.08, 0.08, 0.10, 0, 0.4);
    pushLocalRGB(batch, x, y, z, c, s, ry, -0.155 * sc, eyeY, eyeZ + 0.005 * sc, 0.04 * sc, 0.09 * sc, 0.03 * sc, 0.94, 0.94, 0.96, 0, 0.45);
    pushLocalRGB(batch, x, y, z, c, s, ry, 0.155 * sc, eyeY, eyeZ + 0.005 * sc, 0.04 * sc, 0.09 * sc, 0.03 * sc, 0.94, 0.94, 0.96, 0, 0.45);
  }

  _renderPig(batch, m, t) {
    const x = m.x;
    const y = m.y;
    const z = m.z;
    const ry = m.rotY;
    const c = Math.cos(ry);
    const s = Math.sin(ry);
    const sc = m.scale;
    const body = m.bodyColor;
    const walking = m.state === 'walk' ? 1.0 : 0.0;
    const swing = Math.sin(m.walkPhase) * 0.13 * walking;
    const bob = Math.abs(Math.sin(m.walkPhase)) * 0.03 * walking + Math.sin(t * 2.5 + m.idlePhase) * 0.008;

    // 4 stubby pink legs
    const lx = 0.24 * sc;
    const lzF = 0.34 * sc;
    const lzB = -0.34 * sc;
    const legH = 0.36 * sc;
    const legW = 0.22 * sc;

    pushLocal(batch, x, y, z, c, s, ry, -lx, legH * 0.5, lzF + swing, legW, legH, legW, body, 0, 0.80);
    pushLocal(batch, x, y, z, c, s, ry, lx, legH * 0.5, lzF - swing, legW, legH, legW, body, 0, 0.80);
    pushLocal(batch, x, y, z, c, s, ry, -lx, legH * 0.5, lzB - swing, legW, legH, legW, body, 0, 0.80);
    pushLocal(batch, x, y, z, c, s, ry, lx, legH * 0.5, lzB + swing, legW, legH, legW, body, 0, 0.80);

    // Chubby bright-pink body
    pushLocal(batch, x, y + bob, z, c, s, ry, 0, 0.66 * sc, 0, 0.82 * sc, 0.62 * sc, 1.12 * sc, body, 0, 0.78);
    // Tiny curly tail nub
    pushLocal(batch, x, y + bob, z, c, s, ry, 0, 0.74 * sc, -0.59 * sc, 0.14 * sc, 0.14 * sc, 0.10 * sc, PIG_SNOUT, 0, 0.80);

    // Head
    const headY = 0.84 * sc + bob * 0.8;
    const headZ = 0.68 * sc;
    pushLocal(batch, x, y, z, c, s, ry, 0, headY, headZ, 0.58 * sc, 0.54 * sc, 0.54 * sc, body, 0, 0.78);

    // Iconic protruding 3D rectangular Minecraft pig snout + dark nostrils!
    const snoutZ = headZ + 0.33 * sc;
    const snoutY = headY - 0.10 * sc;
    pushLocal(batch, x, y, z, c, s, ry, 0, snoutY, snoutZ, 0.30 * sc, 0.21 * sc, 0.14 * sc, PIG_SNOUT, 0, 0.76);
    pushLocal(batch, x, y, z, c, s, ry, -0.08 * sc, snoutY + 0.01 * sc, snoutZ + 0.075 * sc, 0.06 * sc, 0.065 * sc, 0.03 * sc, PIG_NOSTRIL, 0, 0.65);
    pushLocal(batch, x, y, z, c, s, ry, 0.08 * sc, snoutY + 0.01 * sc, snoutZ + 0.075 * sc, 0.06 * sc, 0.065 * sc, 0.03 * sc, PIG_NOSTRIL, 0, 0.65);

    // Classic side-set Minecraft pig eyes (white inner + dark outer pixel)
    const eyeY = headY + 0.04 * sc;
    const eyeZ = headZ + 0.275 * sc;
    pushLocalRGB(batch, x, y, z, c, s, ry, -0.175 * sc, eyeY, eyeZ, 0.055 * sc, 0.08 * sc, 0.03 * sc, 0.96, 0.96, 0.96, 0, 0.45);
    pushLocalRGB(batch, x, y, z, c, s, ry, 0.175 * sc, eyeY, eyeZ, 0.055 * sc, 0.08 * sc, 0.03 * sc, 0.96, 0.96, 0.96, 0, 0.45);
    pushLocalRGB(batch, x, y, z, c, s, ry, -0.225 * sc, eyeY, eyeZ + 0.004 * sc, 0.065 * sc, 0.08 * sc, 0.03 * sc, 0.09, 0.09, 0.11, 0, 0.4);
    pushLocalRGB(batch, x, y, z, c, s, ry, 0.225 * sc, eyeY, eyeZ + 0.004 * sc, 0.065 * sc, 0.08 * sc, 0.03 * sc, 0.09, 0.09, 0.11, 0, 0.4);
  }

  _renderChicken(batch, m, t) {
    const x = m.x;
    const y = m.y;
    const z = m.z;
    const ry = m.rotY;
    const c = Math.cos(ry);
    const s = Math.sin(ry);
    const sc = m.scale;
    const walking = m.state === 'walk' ? 1.0 : 0.0;
    const swing = Math.sin(m.walkPhase) * 0.09 * walking;
    const bob = Math.abs(Math.sin(m.walkPhase)) * 0.04 * walking + Math.sin(t * 3.4 + m.idlePhase) * 0.012;

    // Two thin yellow legs + little feet
    pushLocal(batch, x, y, z, c, s, ry, -0.10 * sc, 0.17 * sc, swing, 0.06 * sc, 0.34 * sc, 0.06 * sc, CHICK_LEG, 0, 0.72);
    pushLocal(batch, x, y, z, c, s, ry, 0.10 * sc, 0.17 * sc, -swing, 0.06 * sc, 0.34 * sc, 0.06 * sc, CHICK_LEG, 0, 0.72);
    pushLocal(batch, x, y, z, c, s, ry, -0.10 * sc, 0.03 * sc, swing + 0.05 * sc, 0.12 * sc, 0.05 * sc, 0.16 * sc, CHICK_LEG, 0, 0.72);
    pushLocal(batch, x, y, z, c, s, ry, 0.10 * sc, 0.03 * sc, -swing + 0.05 * sc, 0.12 * sc, 0.05 * sc, 0.16 * sc, CHICK_LEG, 0, 0.72);

    // Crisp white blocky body
    pushLocal(batch, x, y + bob, z, c, s, ry, 0, 0.50 * sc, 0, 0.40 * sc, 0.36 * sc, 0.52 * sc, CHICK_WHITE, 0, 0.85);

    // Fluttering stubby wings
    const flapOsc = Math.abs(Math.sin(t * 18.0 + m.idlePhase)) * m.wingFlap;
    const wingOut = (0.24 + flapOsc * 0.08) * sc;
    const wingUp = (0.52 + flapOsc * 0.12) * sc;
    pushLocal(batch, x, y + bob, z, c, s, ry, -wingOut, wingUp, 0, 0.08 * sc, 0.26 * sc, 0.38 * sc, CHICK_WING, 0, 0.86);
    pushLocal(batch, x, y + bob, z, c, s, ry, wingOut, wingUp, 0, 0.08 * sc, 0.26 * sc, 0.38 * sc, CHICK_WING, 0, 0.86);

    // Lively pecking head dip
    const peck = m.actionBlend * (0.5 + 0.5 * Math.sin(t * 14.0 + m.idlePhase));
    const headY = (0.74 - peck * 0.24) * sc + bob;
    const headZ = (0.28 + peck * 0.12) * sc;

    // White blocky head
    pushLocal(batch, x, y, z, c, s, ry, 0, headY, headZ, 0.30 * sc, 0.34 * sc, 0.26 * sc, CHICK_WHITE, 0, 0.84);
    // Iconic bright yellow beak
    pushLocal(batch, x, y, z, c, s, ry, 0, headY - 0.02 * sc, headZ + 0.19 * sc, 0.20 * sc, 0.10 * sc, 0.16 * sc, CHICK_BEAK, 0, 0.65);
    // Iconic bright-red wattle under chin!
    pushLocal(batch, x, y, z, c, s, ry, 0, headY - 0.13 * sc, headZ + 0.15 * sc, 0.12 * sc, 0.13 * sc, 0.10 * sc, CHICK_WATTLE, 0, 0.72);
    // Dark pixel eyes
    pushLocalRGB(batch, x, y, z, c, s, ry, -0.10 * sc, headY + 0.06 * sc, headZ + 0.135 * sc, 0.055 * sc, 0.055 * sc, 0.03 * sc, 0.07, 0.07, 0.09, 0, 0.38);
    pushLocalRGB(batch, x, y, z, c, s, ry, 0.10 * sc, headY + 0.06 * sc, headZ + 0.135 * sc, 0.055 * sc, 0.055 * sc, 0.03 * sc, 0.07, 0.07, 0.09, 0, 0.38);
  }

  _renderVillager(batch, m, t) {
    const x = m.x;
    const y = m.y;
    const z = m.z;
    const ry = m.rotY;
    const c = Math.cos(ry);
    const s = Math.sin(ry);
    const sc = m.scale;
    const role = VILLAGER_ROLES[m.roleIdx % VILLAGER_ROLES.length];
    const walking = m.state === 'walk' ? 1.0 : 0.0;
    const swing = Math.sin(m.walkPhase) * 0.12 * walking;
    const bob = Math.abs(Math.sin(m.walkPhase)) * 0.025 * walking + Math.sin(t * 2.0 + m.idlePhase) * 0.006;

    // Subtle stepping boots beneath long robe
    pushLocalRGB(batch, x, y, z, c, s, ry, -0.13 * sc, 0.09 * sc, swing, 0.21 * sc, 0.18 * sc, 0.22 * sc, 0.20, 0.14, 0.10, 0, 0.84);
    pushLocalRGB(batch, x, y, z, c, s, ry, 0.13 * sc, 0.09 * sc, -swing, 0.21 * sc, 0.18 * sc, 0.22 * sc, 0.20, 0.14, 0.10, 0, 0.84);

    // Lower long Minecraft villager robe
    pushLocal(batch, x, y + bob, z, c, s, ry, 0, 0.44 * sc, 0, 0.56 * sc, 0.68 * sc, 0.36 * sc, role.robe, 0, 0.86);
    // Upper torso tunic
    pushLocal(batch, x, y + bob, z, c, s, ry, 0, 1.02 * sc, 0, 0.58 * sc, 0.58 * sc, 0.38 * sc, role.robe, 0, 0.86);
    // Trim / belt / apron accent
    pushLocal(batch, x, y + bob, z, c, s, ry, 0, 0.72 * sc, 0.02 * sc, 0.60 * sc, 0.12 * sc, 0.40 * sc, role.trim, 0, 0.84);

    // Iconic folded arms in front!
    pushLocal(batch, x, y + bob, z, c, s, ry, -0.34 * sc, 1.06 * sc, 0.10 * sc, 0.20 * sc, 0.42 * sc, 0.22 * sc, role.robe, 0, 0.85);
    pushLocal(batch, x, y + bob, z, c, s, ry, 0.34 * sc, 1.06 * sc, 0.10 * sc, 0.20 * sc, 0.42 * sc, 0.22 * sc, role.robe, 0, 0.85);
    pushLocal(batch, x, y + bob, z, c, s, ry, 0, 0.96 * sc, 0.24 * sc, 0.66 * sc, 0.20 * sc, 0.22 * sc, role.trim, 0, 0.84);
    // Tiny emerald/belt charm or sash
    pushLocal(batch, x, y + bob, z, c, s, ry, 0.10 * sc, 0.70 * sc, 0.22 * sc, 0.10 * sc, 0.14 * sc, 0.05 * sc, role.accent, 0, 0.55);

    // Iconic TALL blocky Minecraft villager head
    const headY = 1.66 * sc + bob;
    pushLocal(batch, x, y, z, c, s, ry, 0, headY, 0, 0.54 * sc, 0.68 * sc, 0.54 * sc, VILLAGER_SKIN, 0, 0.78);

    // Iconic BIG protruding rectangular villager nose!
    pushLocal(batch, x, y, z, c, s, ry, 0, headY - 0.14 * sc, 0.34 * sc, 0.14 * sc, 0.28 * sc, 0.18 * sc, VILLAGER_NOSE, 0, 0.76);

    // Iconic dark unibrow accent!
    pushLocal(batch, x, y, z, c, s, ry, 0, headY + 0.09 * sc, 0.28 * sc, 0.42 * sc, 0.065 * sc, 0.04 * sc, VILLAGER_BROW, 0, 0.88);

    // Emerald villager eyes
    pushLocalRGB(batch, x, y, z, c, s, ry, -0.14 * sc, headY + 0.01 * sc, 0.278 * sc, 0.10 * sc, 0.09 * sc, 0.03 * sc, 0.96, 0.96, 0.96, 0, 0.45);
    pushLocalRGB(batch, x, y, z, c, s, ry, 0.14 * sc, headY + 0.01 * sc, 0.278 * sc, 0.10 * sc, 0.09 * sc, 0.03 * sc, 0.96, 0.96, 0.96, 0, 0.45);
    pushLocal(batch, x, y, z, c, s, ry, -0.14 * sc, headY + 0.01 * sc, 0.286 * sc, 0.06 * sc, 0.08 * sc, 0.03 * sc, VILLAGER_EYE_GREEN, 0, 0.40);
    pushLocal(batch, x, y, z, c, s, ry, 0.14 * sc, headY + 0.01 * sc, 0.286 * sc, 0.06 * sc, 0.08 * sc, 0.03 * sc, VILLAGER_EYE_GREEN, 0, 0.40);

    // Profession headgear for extra silhouette pop
    if (role.hat === 'straw') {
      // Classic Minecraft farmer straw sunhat!
      pushLocalRGB(batch, x, y, z, c, s, ry, 0, headY + 0.24 * sc, 0, 0.84 * sc, 0.07 * sc, 0.84 * sc, 0.86, 0.72, 0.34, 0, 0.90);
      pushLocalRGB(batch, x, y, z, c, s, ry, 0, headY + 0.34 * sc, 0, 0.56 * sc, 0.18 * sc, 0.56 * sc, 0.82, 0.67, 0.30, 0, 0.90);
    } else if (role.hat === 'librarian') {
      pushLocalRGB(batch, x, y, z, c, s, ry, 0, headY + 0.32 * sc, 0, 0.58 * sc, 0.14 * sc, 0.58 * sc, 0.74, 0.18, 0.18, 0, 0.82);
    } else if (role.hat === 'band') {
      pushLocal(batch, x, y, z, c, s, ry, 0, headY + 0.24 * sc, 0, 0.56 * sc, 0.09 * sc, 0.56 * sc, role.accent, 0, 0.65);
    }
  }

  _renderEmbers(batch, t) {
    const embers = this.embers;
    for (let i = 0; i < embers.length; i++) {
      const e = embers[i];
      const u = (t * e.speed + e.lifeOffset) % 1.0;
      const py = e.oy + u * e.rise;
      const px = e.ox + Math.sin(t * 2.4 + e.phase + u * 4.5) * e.sway;
      const pz = e.oz + Math.cos(t * 1.9 + e.phase + u * 3.8) * e.sway;
      const fade = Math.sin(u * Math.PI);
      const sz = e.size * (0.45 + fade * 0.75);
      const r = 1.0;
      const g = 0.42 + (1.0 - u) * 0.40 + e.warmShift * 0.14;
      const b = 0.06 + (1.0 - u) * 0.16;
      const emissive = 1.8 + fade * 1.6;
      batch.pushBox(px, py, pz, sz, sz, sz, t * 1.2 + e.phase, r, g, b, emissive, 0.35);
    }
  }

  _renderSmoke(batch, t) {
    const puffs = this.smokePuffs;
    for (let i = 0; i < puffs.length; i++) {
      const p = puffs[i];
      const u = (t * p.speed + p.lifeOffset) % 1.0;
      const py = p.oy + u * p.rise;
      const wobbleX = Math.sin(t * 1.1 + p.phase + u * 3.2) * 0.28 * u;
      const wobbleZ = Math.cos(t * 0.9 + p.phase + u * 2.7) * 0.25 * u;
      const px = p.ox + p.driftX * u * u + wobbleX;
      const pz = p.oz + p.driftZ * u * u + wobbleZ;
      const fade = u < 0.12 ? u / 0.12 : (u > 0.78 ? Math.max(0, (1.0 - u) / 0.22) : 1.0);
      const sz = p.baseSize * (0.65 + u * 1.55) * (0.35 + fade * 0.65);
      if (sz < 0.08) continue;
      // Soft warm sunrise-tinted blocky smoke grey
      const shade = p.tone + u * 0.16;
      batch.pushBox(px, py, pz, sz, sz * 0.85, sz, u * 0.6 + p.phase, shade, shade * 0.97, shade * 0.94, 0, 0.96);
    }
  }
}
