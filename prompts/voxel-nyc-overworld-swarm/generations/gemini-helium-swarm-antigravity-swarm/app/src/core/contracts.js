/**
 * Shared world contracts, constants, block registry, road grid, districts,
 * narrative anchor points, and curated camera presets for Voxel NYC.
 *
 * Coordinate convention:
 *   East  = +X (sunrise rises over Brooklyn / East River)
 *   South = +Z
 *   Up    = +Y
 *   Voxel (x, y, z) spans [x, x+1] x [y, y+1] x [z, z+1].
 *   Road asphalt sits at y = 13 (top surface 14.0, vehicle wheels at 14.0).
 *   Sidewalks/parks sit at y = 14 (top surface 15.0, pedestrians at 15.0).
 *   Water occupies y <= 12 (water surface rendered at 12.85).
 */

export const WORLD_X = 448;
export const WORLD_Y = 144;
export const WORLD_Z = 576;

export const WORLD_MIN_X = -160;
export const WORLD_MAX_X = 608;
export const WORLD_MIN_Z = -160;
export const WORLD_MAX_Z = 736;
export const GRID_X = 768;
export const GRID_Z = 896;
export const GRID_CHUNKS_X = 48;
export const GRID_CHUNKS_Z = 56;

export const CHUNK_SIZE = 16;
export const CHUNKS_X = 28;
export const CHUNKS_Z = 36;

export const WATER_LEVEL = 12;
export const WATER_SURFACE_Y = 12.85;
export const ROAD_Y = 13;
export const ROAD_SURFACE_Y = 14.0;
export const GROUND_Y = 14;
export const GROUND_SURFACE_Y = 15.0;

export const BLOCK = Object.freeze({
  AIR: 0,
  WATER: 1,
  GRASS: 2,
  GRASS_FLOWER: 3,
  DIRT: 4,
  SAND: 5,
  GRAVEL: 6,
  BEDROCK_STONE: 7,
  ASPHALT: 8,
  ASPHALT_LINE_YELLOW: 9,
  ASPHALT_LINE_WHITE: 10,
  SIDEWALK: 11,
  COBBLESTONE: 12,
  OAK_LOG: 13,
  BIRCH_LOG: 14,
  OAK_LEAVES: 15,
  AUTUMN_LEAVES_GOLD: 16,
  AUTUMN_LEAVES_RED: 17,
  CHERRY_LEAVES: 18,
  PINE_LEAVES: 19,
  WILLOW_LEAVES: 20,
  LIMESTONE: 21,
  GRANITE: 22,
  MARBLE: 23,
  SANDSTONE: 24,
  RED_BRICK: 25,
  BROWNSTONE: 26,
  TERRACOTTA: 27,
  CONCRETE_LIGHT: 28,
  CONCRETE_DARK: 29,
  STEEL_DARK: 30,
  STEEL_BLUE: 31,
  STEEL_BRIGHT: 32,
  COPPER_PATINA: 33,
  GOLD_METAL: 34,
  WOOD_PLANKS: 35,
  GLASS_SKY: 36,
  GLASS_DARK: 37,
  GLASS_GOLD: 38,
  GLASS_CLEAR: 39,
  WINDOW_LIT_WARM: 40,
  WINDOW_LIT_COOL: 41,
  WINDOW_DARK: 42,
  LAMP_GLOW: 43,
  TORCH_FLAME: 44,
  NEON_RED: 45,
  NEON_CYAN: 46,
  NEON_MAGENTA: 47,
  NEON_GOLD: 48,
  NEON_GREEN: 49,
  NEON_WHITE: 50,
  GRAFFITI_1: 51,
  GRAFFITI_2: 52,
  AWNING_RED: 53,
  AWNING_GREEN: 54,
  SUBWAY_TILE: 55,
  DUMPSTER_GREEN: 56,
  BRIDGE_STONE: 57,
  BRIDGE_CABLE: 58,
  RED_STAIRS: 59,
  PICNIC_CLOTH: 60,
  COURT_BLUE: 61,
  COURT_RED: 62,
  STEAM_VENT: 63,
  TRAFFIC_LIGHT_POLE: 64,
  SNOW_BLOCK: 65,
  STONE_ORE_COAL: 66,
  STONE_ORE_IRON: 67,
  STONE_ORE_GOLD: 68,
  STONE_ORE_DIAMOND: 69,
  WHEAT_CROP: 70,
  FARMLAND: 71,
  CRAFTING_TABLE: 72,
  FURNACE: 73,
  TORCH_POST: 74,
  MUSHROOM_RED: 75,
  HAY_BALE: 76,
});

export const BLOCK_COUNT = 77;

function makeProp(name, color, overrides = {}) {
  return Object.freeze({
    name,
    solid: true,
    transparent: false,
    water: false,
    foliage: false,
    glass: false,
    emissive: false,
    lightLevel: 0,
    roughness: 0.78,
    metallic: 0.0,
    specular: 0.25,
    color: Object.freeze(color),
    ...overrides,
  });
}

export const BLOCK_PROPS = Object.freeze([
  /*  0 */ makeProp('AIR', [0.0, 0.0, 0.0], { solid: false, transparent: true, roughness: 1.0, specular: 0.0 }),
  /*  1 */ makeProp('WATER', [0.06, 0.24, 0.36], { solid: false, transparent: true, water: true, roughness: 0.06, specular: 0.88 }),
  /*  2 */ makeProp('GRASS', [0.24, 0.48, 0.16], { roughness: 0.90, specular: 0.12 }),
  /*  3 */ makeProp('GRASS_FLOWER', [0.29, 0.52, 0.19], { roughness: 0.88, specular: 0.14 }),
  /*  4 */ makeProp('DIRT', [0.38, 0.27, 0.18], { roughness: 0.95, specular: 0.08 }),
  /*  5 */ makeProp('SAND', [0.78, 0.72, 0.52], { roughness: 0.92, specular: 0.10 }),
  /*  6 */ makeProp('GRAVEL', [0.50, 0.48, 0.45], { roughness: 0.90, specular: 0.14 }),
  /*  7 */ makeProp('BEDROCK_STONE', [0.34, 0.34, 0.36], { roughness: 0.86, specular: 0.18 }),
  /*  8 */ makeProp('ASPHALT', [0.16, 0.17, 0.19], { roughness: 0.80, specular: 0.28 }),
  /*  9 */ makeProp('ASPHALT_LINE_YELLOW', [0.85, 0.66, 0.12], { roughness: 0.72, specular: 0.26 }),
  /* 10 */ makeProp('ASPHALT_LINE_WHITE', [0.84, 0.84, 0.82], { roughness: 0.72, specular: 0.26 }),
  /* 11 */ makeProp('SIDEWALK', [0.63, 0.62, 0.59], { roughness: 0.82, specular: 0.20 }),
  /* 12 */ makeProp('COBBLESTONE', [0.42, 0.40, 0.39], { roughness: 0.70, specular: 0.32 }),
  /* 13 */ makeProp('OAK_LOG', [0.34, 0.23, 0.14], { roughness: 0.90, specular: 0.10 }),
  /* 14 */ makeProp('BIRCH_LOG', [0.79, 0.76, 0.71], { roughness: 0.84, specular: 0.14 }),
  /* 15 */ makeProp('OAK_LEAVES', [0.18, 0.42, 0.14], { foliage: true, roughness: 0.82, specular: 0.15 }),
  /* 16 */ makeProp('AUTUMN_LEAVES_GOLD', [0.86, 0.62, 0.12], { foliage: true, roughness: 0.80, specular: 0.16 }),
  /* 17 */ makeProp('AUTUMN_LEAVES_RED', [0.74, 0.18, 0.11], { foliage: true, roughness: 0.80, specular: 0.16 }),
  /* 18 */ makeProp('CHERRY_LEAVES', [0.92, 0.62, 0.72], { foliage: true, roughness: 0.78, specular: 0.18 }),
  /* 19 */ makeProp('PINE_LEAVES', [0.10, 0.28, 0.15], { foliage: true, roughness: 0.86, specular: 0.12 }),
  /* 20 */ makeProp('WILLOW_LEAVES', [0.31, 0.52, 0.21], { foliage: true, roughness: 0.80, specular: 0.16 }),
  /* 21 */ makeProp('LIMESTONE', [0.78, 0.75, 0.68], { roughness: 0.72, specular: 0.24 }),
  /* 22 */ makeProp('GRANITE', [0.52, 0.50, 0.49], { roughness: 0.58, specular: 0.36 }),
  /* 23 */ makeProp('MARBLE', [0.87, 0.85, 0.81], { roughness: 0.36, specular: 0.54 }),
  /* 24 */ makeProp('SANDSTONE', [0.72, 0.61, 0.47], { roughness: 0.82, specular: 0.18 }),
  /* 25 */ makeProp('RED_BRICK', [0.56, 0.23, 0.17], { roughness: 0.84, specular: 0.16 }),
  /* 26 */ makeProp('BROWNSTONE', [0.44, 0.26, 0.20], { roughness: 0.82, specular: 0.18 }),
  /* 27 */ makeProp('TERRACOTTA', [0.76, 0.58, 0.48], { roughness: 0.74, specular: 0.22 }),
  /* 28 */ makeProp('CONCRETE_LIGHT', [0.72, 0.71, 0.68], { roughness: 0.80, specular: 0.20 }),
  /* 29 */ makeProp('CONCRETE_DARK', [0.42, 0.42, 0.44], { roughness: 0.84, specular: 0.18 }),
  /* 30 */ makeProp('STEEL_DARK', [0.17, 0.19, 0.22], { roughness: 0.34, metallic: 0.82, specular: 0.76 }),
  /* 31 */ makeProp('STEEL_BLUE', [0.25, 0.34, 0.46], { roughness: 0.28, metallic: 0.85, specular: 0.82 }),
  /* 32 */ makeProp('STEEL_BRIGHT', [0.80, 0.83, 0.86], { roughness: 0.20, metallic: 0.94, specular: 0.92 }),
  /* 33 */ makeProp('COPPER_PATINA', [0.32, 0.64, 0.56], { roughness: 0.42, metallic: 0.45, specular: 0.52 }),
  /* 34 */ makeProp('GOLD_METAL', [0.92, 0.72, 0.22], { roughness: 0.18, metallic: 0.96, specular: 1.00 }),
  /* 35 */ makeProp('WOOD_PLANKS', [0.52, 0.36, 0.22], { roughness: 0.84, specular: 0.15 }),
  /* 36 */ makeProp('GLASS_SKY', [0.36, 0.58, 0.76], { glass: true, roughness: 0.05, metallic: 0.62, specular: 0.98 }),
  /* 37 */ makeProp('GLASS_DARK', [0.14, 0.19, 0.26], { glass: true, roughness: 0.06, metallic: 0.68, specular: 0.96 }),
  /* 38 */ makeProp('GLASS_GOLD', [0.76, 0.60, 0.30], { glass: true, roughness: 0.06, metallic: 0.72, specular: 0.98 }),
  /* 39 */ makeProp('GLASS_CLEAR', [0.78, 0.89, 0.95], { transparent: true, glass: true, roughness: 0.04, metallic: 0.12, specular: 0.92 }),
  /* 40 */ makeProp('WINDOW_LIT_WARM', [1.00, 0.82, 0.48], { glass: true, emissive: true, lightLevel: 10, roughness: 0.12, specular: 0.75 }),
  /* 41 */ makeProp('WINDOW_LIT_COOL', [0.74, 0.90, 1.00], { glass: true, emissive: true, lightLevel: 9, roughness: 0.12, specular: 0.75 }),
  /* 42 */ makeProp('WINDOW_DARK', [0.11, 0.14, 0.19], { glass: true, roughness: 0.10, metallic: 0.40, specular: 0.86 }),
  /* 43 */ makeProp('LAMP_GLOW', [1.00, 0.90, 0.62], { emissive: true, lightLevel: 15, roughness: 0.18, specular: 0.65 }),
  /* 44 */ makeProp('TORCH_FLAME', [1.00, 0.58, 0.14], { emissive: true, lightLevel: 14, roughness: 0.25, specular: 0.20 }),
  /* 45 */ makeProp('NEON_RED', [1.00, 0.16, 0.22], { emissive: true, lightLevel: 12, roughness: 0.18, specular: 0.60 }),
  /* 46 */ makeProp('NEON_CYAN', [0.12, 0.94, 1.00], { emissive: true, lightLevel: 13, roughness: 0.18, specular: 0.60 }),
  /* 47 */ makeProp('NEON_MAGENTA', [1.00, 0.18, 0.86], { emissive: true, lightLevel: 12, roughness: 0.18, specular: 0.60 }),
  /* 48 */ makeProp('NEON_GOLD', [1.00, 0.82, 0.14], { emissive: true, lightLevel: 13, roughness: 0.18, specular: 0.60 }),
  /* 49 */ makeProp('NEON_GREEN', [0.18, 1.00, 0.38], { emissive: true, lightLevel: 11, roughness: 0.18, specular: 0.60 }),
  /* 50 */ makeProp('NEON_WHITE', [0.97, 0.98, 1.00], { emissive: true, lightLevel: 14, roughness: 0.16, specular: 0.65 }),
  /* 51 */ makeProp('GRAFFITI_1', [0.78, 0.26, 0.42], { roughness: 0.78, specular: 0.22 }),
  /* 52 */ makeProp('GRAFFITI_2', [0.22, 0.66, 0.72], { roughness: 0.78, specular: 0.22 }),
  /* 53 */ makeProp('AWNING_RED', [0.74, 0.16, 0.14], { roughness: 0.88, specular: 0.12 }),
  /* 54 */ makeProp('AWNING_GREEN', [0.14, 0.48, 0.24], { roughness: 0.88, specular: 0.12 }),
  /* 55 */ makeProp('SUBWAY_TILE', [0.85, 0.86, 0.82], { roughness: 0.26, specular: 0.72 }),
  /* 56 */ makeProp('DUMPSTER_GREEN', [0.16, 0.34, 0.22], { roughness: 0.48, metallic: 0.35, specular: 0.44 }),
  /* 57 */ makeProp('BRIDGE_STONE', [0.62, 0.57, 0.50], { roughness: 0.76, specular: 0.22 }),
  /* 58 */ makeProp('BRIDGE_CABLE', [0.38, 0.40, 0.43], { roughness: 0.32, metallic: 0.82, specular: 0.78 }),
  /* 59 */ makeProp('RED_STAIRS', [0.78, 0.10, 0.14], { roughness: 0.18, specular: 0.82 }),
  /* 60 */ makeProp('PICNIC_CLOTH', [0.86, 0.32, 0.30], { roughness: 0.92, specular: 0.08 }),
  /* 61 */ makeProp('COURT_BLUE', [0.18, 0.39, 0.64], { roughness: 0.74, specular: 0.20 }),
  /* 62 */ makeProp('COURT_RED', [0.68, 0.25, 0.22], { roughness: 0.74, specular: 0.20 }),
  /* 63 */ makeProp('STEAM_VENT', [0.30, 0.31, 0.33], { roughness: 0.46, metallic: 0.65, specular: 0.62 }),
  /* 64 */ makeProp('TRAFFIC_LIGHT_POLE', [0.20, 0.23, 0.22], { roughness: 0.35, metallic: 0.72, specular: 0.66 }),
  /* 65 */ makeProp('SNOW_BLOCK', [0.95, 0.97, 0.99], { roughness: 0.88, specular: 0.16 }),
  /* 66 */ makeProp('STONE_ORE_COAL', [0.24, 0.24, 0.26], { roughness: 0.86, specular: 0.18 }),
  /* 67 */ makeProp('STONE_ORE_IRON', [0.58, 0.49, 0.43], { roughness: 0.62, metallic: 0.30, specular: 0.36 }),
  /* 68 */ makeProp('STONE_ORE_GOLD', [0.74, 0.60, 0.22], { roughness: 0.38, metallic: 0.58, specular: 0.68 }),
  /* 69 */ makeProp('STONE_ORE_DIAMOND', [0.28, 0.84, 0.88], { emissive: true, lightLevel: 4, roughness: 0.22, metallic: 0.45, specular: 0.86 }),
  /* 70 */ makeProp('WHEAT_CROP', [0.84, 0.70, 0.20], { foliage: true, roughness: 0.86, specular: 0.12 }),
  /* 71 */ makeProp('FARMLAND', [0.30, 0.19, 0.11], { roughness: 0.92, specular: 0.14 }),
  /* 72 */ makeProp('CRAFTING_TABLE', [0.58, 0.39, 0.20], { roughness: 0.84, specular: 0.16 }),
  /* 73 */ makeProp('FURNACE', [0.44, 0.42, 0.41], { emissive: true, lightLevel: 10, roughness: 0.76, specular: 0.22 }),
  /* 74 */ makeProp('TORCH_POST', [0.98, 0.76, 0.26], { emissive: true, lightLevel: 14, roughness: 0.32, specular: 0.30 }),
  /* 75 */ makeProp('MUSHROOM_RED', [0.76, 0.16, 0.14], { roughness: 0.74, specular: 0.20 }),
  /* 76 */ makeProp('HAY_BALE', [0.80, 0.64, 0.16], { roughness: 0.92, specular: 0.10 }),
]);

function makeAvenue(name, x0, x1, skipPark = false) {
  return Object.freeze({
    name,
    x0,
    x1,
    center: (x0 + x1 + 1) * 0.5,
    width: x1 - x0 + 1,
    skipPark,
  });
}

function makeStreet(name, z0, z1) {
  return Object.freeze({
    name,
    z0,
    z1,
    center: (z0 + z1 + 1) * 0.5,
    width: z1 - z0 + 1,
  });
}

export const AVENUES = Object.freeze([
  makeAvenue('West Side Hwy', 68, 73),
  makeAvenue('10th Ave', 96, 101),
  makeAvenue('8th Ave / CPW', 122, 127),
  makeAvenue('6th Ave', 158, 163, true),
  makeAvenue('Broadway / 7th Ave', 190, 195, true),
  makeAvenue('5th Ave', 256, 261),
  makeAvenue('Park / Lex Ave', 286, 291),
  makeAvenue('FDR Drive', 312, 317),
]);

export const STREETS = Object.freeze([
  makeStreet('110th St', 20, 24),
  makeStreet('59th St', 224, 228),
  makeStreet('50th St', 256, 260),
  makeStreet('42nd St', 288, 292),
  makeStreet('34th St', 320, 324),
  makeStreet('23rd St', 352, 356),
  makeStreet('14th St', 384, 388),
  makeStreet('Houston St', 416, 420),
  makeStreet('Canal St', 448, 452),
  makeStreet('Brooklyn Bridge Corridor', 462, 466),
  makeStreet('Fulton St', 480, 484),
  makeStreet('Wall St', 512, 516),
  makeStreet('Battery St', 540, 544),
]);

export const BROOKLYN_ROADS = Object.freeze({
  avenues: Object.freeze([
    makeAvenue('Front / Washington St', 390, 395),
    makeAvenue('Jay / Flatbush Ave', 418, 423),
  ]),
  streets: Object.freeze([
    makeStreet('North 6th St', 64, 68),
    makeStreet('Grand St', 128, 132),
    makeStreet('Broadway (Bklyn)', 192, 196),
    makeStreet('Flushing Ave', 256, 260),
    makeStreet('Nassau St', 270, 275),
    makeStreet('Myrtle Ave', 320, 324),
    makeStreet('DeKalb Ave', 352, 356),
    makeStreet('Fulton St (Bklyn)', 384, 388),
    makeStreet('Sands St', 416, 420),
    makeStreet('Tillary / Bridge Plaza', 462, 466),
    makeStreet('Atlantic Ave', 496, 500),
    makeStreet('Joralemon / Court St', 528, 532),
  ]),
});

export const DISTRICTS = Object.freeze({
  HUDSON: Object.freeze({ name: 'Hudson River', x0: 0, z0: 0, x1: 65, z1: 575 }),
  MANHATTAN: Object.freeze({ name: 'Manhattan', x0: 66, z0: 14, x1: 319, z1: 552 }),
  CENTRAL_PARK: Object.freeze({ name: 'Central Park', x0: 128, z0: 25, x1: 255, z1: 223 }),
  UPTOWN_WEST: Object.freeze({ name: 'Upper West Side', x0: 68, z0: 20, x1: 127, z1: 228 }),
  UPTOWN_EAST: Object.freeze({ name: 'Upper East Side', x0: 256, z0: 20, x1: 317, z1: 228 }),
  MIDTOWN: Object.freeze({ name: 'Midtown Manhattan', x0: 68, z0: 229, x1: 317, z1: 388 }),
  TIMES_SQUARE: Object.freeze({ name: 'Times Square', x0: 164, z0: 262, x1: 224, z1: 318 }),
  DOWNTOWN: Object.freeze({ name: 'Lower Manhattan', x0: 72, z0: 389, x1: 315, z1: 550 }),
  EAST_RIVER: Object.freeze({ name: 'East River', x0: 320, z0: 0, x1: 381, z1: 575 }),
  BROOKLYN: Object.freeze({ name: 'Brooklyn', x0: 382, z0: 16, x1: 447, z1: 560 }),
  LIBERTY_ISLAND: Object.freeze({ name: 'Liberty Island', x0: 20, z0: 506, x1: 58, z1: 544 }),
});

/**
 * Shared alley/stoop/under-el anchor coordinates used by both Brooklyn geometry
 * and animated crowd vignettes. Every spot lies strictly between road corridors.
 */
export const BROOKLYN_MUGGING_SPOTS = Object.freeze([
  Object.freeze({
    id: 'bk-under-el-north',
    name: 'Under-El Cut',
    x: 407,
    y: GROUND_Y + 1,
    z: 298,
    facing: Object.freeze([-1, 0]),
    kind: 'under-el',
  }),
  Object.freeze({
    id: 'bk-myrtle-alley',
    name: 'Myrtle Brick Alley',
    x: 432,
    y: GROUND_Y + 1,
    z: 338,
    facing: Object.freeze([0, -1]),
    kind: 'alley',
  }),
  Object.freeze({
    id: 'bk-dekalb-stoop',
    name: 'DeKalb Brownstone Stoop',
    x: 406,
    y: GROUND_Y + 1,
    z: 372,
    facing: Object.freeze([1, 0]),
    kind: 'stoop',
  }),
  Object.freeze({
    id: 'bk-dumbo-alley',
    name: 'DUMBO Alley',
    x: 408,
    y: GROUND_Y + 1,
    z: 438,
    facing: Object.freeze([-1, 0]),
    kind: 'alley',
  }),
  Object.freeze({
    id: 'bk-bridge-underpass',
    name: 'Bridge Underpass',
    x: 434,
    y: GROUND_Y + 1,
    z: 484,
    facing: Object.freeze([0, 1]),
    kind: 'under-el',
  }),
  Object.freeze({
    id: 'bk-atlantic-stoop',
    name: 'Atlantic Stoop Corner',
    x: 406,
    y: GROUND_Y + 1,
    z: 512,
    facing: Object.freeze([1, 0]),
    kind: 'stoop',
  }),
]);

function inRect(x, z, rect) {
  return x >= rect.x0 && x <= rect.x1 && z >= rect.z0 && z <= rect.z1;
}

export function getDistrictName(x, z) {
  if (z >= WORLD_Z) {
    return 'MINECRAFT OCEAN ARCHIPELAGO';
  }
  if (z < 0) {
    return 'MINECRAFT EXTREME HILLS';
  }
  if (x < 0) {
    if (x >= -24 && z >= 496) {
      return 'NEW YORK HARBOR';
    }
    if (z < 100) {
      return 'MINECRAFT EXTREME HILLS';
    }
    if (z >= 100 && z < 245) {
      return 'MINECRAFT CLIFFS & ORE CAVE';
    }
    return 'MINECRAFT VILLAGE — WEST PLAINS';
  }
  if (x >= WORLD_X) {
    return 'MINECRAFT BIRCH FOREST';
  }
  if (inRect(x, z, DISTRICTS.LIBERTY_ISLAND)) {
    return 'LIBERTY ISLAND — STATUE OF LIBERTY';
  }
  if ((x >= 312 && x <= 390 && z >= 430 && z <= 476) || (x >= 286 && x <= 336 && z >= 522 && z <= 546)) {
    return 'BROOKLYN BRIDGE';
  }
  if (inRect(x, z, DISTRICTS.CENTRAL_PARK)) {
    if (x >= 158 && x <= 204 && z >= 124 && z <= 166) {
      return 'CENTRAL PARK — BOW BRIDGE';
    }
    if (x >= 205 && x <= 240 && z >= 116 && z <= 150) {
      return 'CENTRAL PARK — BETHESDA TERRACE';
    }
    if (z >= 52 && z <= 104) {
      return 'CENTRAL PARK — RESERVOIR';
    }
    return 'CENTRAL PARK';
  }
  if (inRect(x, z, DISTRICTS.TIMES_SQUARE)) {
    return 'MIDTOWN — TIMES SQUARE';
  }
  if (inRect(x, z, DISTRICTS.UPTOWN_WEST)) {
    return 'UPPER WEST SIDE';
  }
  if (inRect(x, z, DISTRICTS.UPTOWN_EAST)) {
    return 'UPPER EAST SIDE';
  }
  if (inRect(x, z, DISTRICTS.MIDTOWN)) {
    if (x >= 196 && x <= 255 && z >= 310 && z <= 342) {
      return 'MIDTOWN — EMPIRE STATE';
    }
    if (x >= 256) {
      return 'MIDTOWN EAST';
    }
    if (x < 164) {
      return 'MIDTOWN WEST';
    }
    return 'MIDTOWN MANHATTAN';
  }
  if (inRect(x, z, DISTRICTS.DOWNTOWN)) {
    if (z >= 475) {
      return 'DOWNTOWN — FINANCIAL DISTRICT';
    }
    if (x >= 96 && x <= 175 && z >= 420 && z <= 474) {
      return 'DOWNTOWN — WORLD TRADE CENTER';
    }
    return 'LOWER MANHATTAN';
  }
  if (inRect(x, z, DISTRICTS.BROOKLYN)) {
    for (let i = 0; i < BROOKLYN_MUGGING_SPOTS.length; i++) {
      const spot = BROOKLYN_MUGGING_SPOTS[i];
      const dx = x - spot.x;
      const dz = z - spot.z;
      if (dx * dx + dz * dz <= 14 * 14) {
        return spot.id === 'bk-dumbo-alley' ? 'BROOKLYN — DUMBO ALLEY' : 'BROOKLYN — ALLEYWAY';
      }
    }
    if (x <= 414 && z >= 418 && z <= 492) {
      return 'BROOKLYN — DUMBO';
    }
    if (x <= 418 && z > 492) {
      return 'BROOKLYN HEIGHTS';
    }
    if (x <= 398) {
      return 'BROOKLYN — WATERFRONT';
    }
    return 'BROOKLYN';
  }
  if (inRect(x, z, DISTRICTS.EAST_RIVER)) {
    return 'EAST RIVER';
  }
  if (inRect(x, z, DISTRICTS.HUDSON)) {
    return z >= 496 ? 'NEW YORK HARBOR' : 'HUDSON RIVER';
  }
  if (inRect(x, z, DISTRICTS.MANHATTAN)) {
    return 'MANHATTAN';
  }
  return 'NEW YORK HARBOR';
}

export const CAMERA_PRESETS = Object.freeze([
  Object.freeze({
    id: 'sunrise-bridge',
    name: 'Sunrise Bridge',
    pos: Object.freeze([326, 40, 536]),
    target: Object.freeze([358, 37, 464]),
    timeOfDay: 6.10,
    description: 'Dawn breaking behind the Gothic towers and steel cables of Brooklyn Bridge.',
  }),
  Object.freeze({
    id: 'central-park',
    name: 'Central Park',
    pos: Object.freeze([232, 56, 232]),
    target: Object.freeze([192, 22, 120]),
    timeOfDay: 7.4,
    description: 'Autumn canopy, lakes, and bridges framed by the flanking avenues of Manhattan.',
  }),
  Object.freeze({
    id: 'brooklyn-mugging',
    name: 'Brooklyn Alley',
    pos: Object.freeze([414, 18.5, 449]),
    target: Object.freeze([408, 16.5, 438]),
    timeOfDay: 22.4,
    description: 'Late-night confrontation beneath sodium lamps in a gritty DUMBO alley.',
  }),
  Object.freeze({
    id: 'manhattanhenge',
    name: 'Manhattanhenge',
    pos: Object.freeze([272, 24, 290]),
    target: Object.freeze([120, 26, 290]),
    timeOfDay: 18.02,
    description: 'Setting sun locked precisely down the 42nd Street skyscraper canyon.',
  }),
  Object.freeze({
    id: 'times-square',
    name: 'Times Square',
    pos: Object.freeze([193, 26, 336]),
    target: Object.freeze([182, 28, 274]),
    timeOfDay: 21.8,
    description: 'Towering neon canyons and glowing ruby steps at the crossroads of Broadway.',
  }),
  Object.freeze({
    id: 'downtown-wtc',
    name: 'Downtown WTC',
    pos: Object.freeze([20, 74, 550]),
    target: Object.freeze([148, 76, 466]),
    timeOfDay: 6.35,
    description: 'Lower Manhattan glass towers and One WTC climbing over New York Harbor.',
  }),
  Object.freeze({
    id: 'statue-liberty',
    name: 'Statue of Liberty',
    pos: Object.freeze([-6, 38, 568]),
    target: Object.freeze([52, 50, 518]),
    timeOfDay: 6.20,
    description: 'Copper patina and torch flame glowing across the morning harbor.',
  }),
  Object.freeze({
    id: 'bethesda',
    name: 'Bethesda Terrace',
    pos: Object.freeze([222, 23, 160]),
    target: Object.freeze([210, 19, 185]),
    timeOfDay: 16.2,
    description: 'Warm limestone arcade looking out over the fountain, lake, and Bow Bridge.',
  }),
  Object.freeze({
    id: 'dumbo-frame',
    name: 'DUMBO Frame',
    pos: Object.freeze([408, 20, 466]),
    target: Object.freeze([338, 34, 464]),
    timeOfDay: 18.8,
    description: 'Classic cobblestone canyon framing the bridge tower above the East River.',
  }),
  Object.freeze({
    id: 'empire-panorama',
    name: 'Empire Panorama',
    pos: Object.freeze([272, 92, 368]),
    target: Object.freeze([198, 46, 292]),
    timeOfDay: 17.2,
    description: 'Golden-hour aerial sweep past the Empire State Building toward Midtown.',
  }),
  Object.freeze({
    id: 'night-skyline',
    name: 'Night Skyline',
    pos: Object.freeze([374, 56, 392]),
    target: Object.freeze([215, 68, 328]),
    timeOfDay: 22.8,
    description: 'Illuminated towers and neon glow mirrored across the dark East River.',
  }),
  Object.freeze({
    id: 'minecraft-reveal',
    name: 'MC Overworld',
    pos: Object.freeze([-58, 38, 314]),
    target: Object.freeze([190, 44, 322]),
    timeOfDay: 6.18,
    description: 'From the sunlit Minecraft survival village and plains across the Hudson to Manhattan.',
  }),
  Object.freeze({
    id: 'minecraft-village',
    name: 'MC Village',
    pos: Object.freeze([-102, 30, 344]),
    target: Object.freeze([-42, 22, 308]),
    timeOfDay: 6.45,
    description: 'Cozy Minecraft cottages, wheat farms, sheep, and waterfall cave overlooking the skyline.',
  }),
]);
