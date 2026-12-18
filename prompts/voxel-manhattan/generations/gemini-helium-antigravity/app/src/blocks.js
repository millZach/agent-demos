// Voxel Block Registry & Tile Atlas Index Mapping (16 x 8 atlas = 128 slots)

export const ATLAS_COLS = 16;
export const ATLAS_ROWS = 8;
export const TILE_PX = 64;

// Tile indices into 16x8 atlas
export const T = {
  GRASS_TOP: 0,
  GRASS_SIDE: 1,
  DIRT: 2,
  STONE: 3,
  COBBLESTONE: 4,
  STONE_BRICK: 5,
  DEEPSLATE: 6,
  BEDROCK: 7,
  SAND: 8,
  GRAVEL: 9,
  OAK_LOG_SIDE: 10,
  OAK_LOG_TOP: 11,
  OAK_PLANKS: 12,
  BIRCH_LOG_SIDE: 13,
  OAK_LEAVES: 14,
  AUTUMN_LEAVES: 15,

  CHERRY_LEAVES: 16,
  BIRCH_LEAVES: 17,
  SPRUCE_LEAVES: 18,
  COAL_ORE: 19,
  IRON_ORE: 20,
  DIAMOND_ORE: 21,
  GOLD_ORE: 22,
  WHEAT: 23,
  FARMLAND: 24,
  TALL_GRASS: 25,
  FLOWER_POPPY: 26,
  FLOWER_DANDELION: 27,
  FLOWER_TULIP: 28,
  GLASS_CLEAR: 29,
  WATER: 30,
  SNOW: 31,

  ASPHALT: 32,
  ASPHALT_LINE: 33,
  CROSSWALK: 34,
  SIDEWALK: 35,
  CURB_GRANITE: 36,
  PARK_PATH: 37,
  PARK_BENCH: 38,
  BASALT: 39,
  PREWAR_BRICK: 40,
  BROWNSTONE: 41,
  TERRACOTTA_CREAM: 42,
  TERRACOTTA_OCHRE: 43,
  LIMESTONE: 44,
  LIMESTONE_FLUTED: 45,
  GRANITE_ARCH: 46,
  SOHO_CAST_IRON: 47,

  GLASS_CURTAIN_BLUE: 48,
  GLASS_CURTAIN_TEAL: 49,
  GLASS_CURTAIN_SLATE: 50,
  GLASS_CURTAIN_BRONZE: 51,
  GLASS_WTC: 52,
  EMPIRE_FACADE: 53,
  CHRYSLER_STEEL: 54,
  CHRYSLER_WINDOW: 55,
  MARBLE_FLOOR: 56,
  MARBLE_WALL: 57,
  GC_VAULT_TEAL: 58,
  GC_CLOCK_FACE: 59,
  BRASS: 60,
  COPPER_PATINA: 61,
  ROOF_TAR: 62,
  STEEL_BEAM: 63,

  APT_WINDOW_RED: 64,
  APT_WINDOW_BROWN: 65,
  APT_WINDOW_CREAM: 66,
  APT_WINDOW_DARK: 67,
  SHOP_FRONT: 68,
  NEON_CYAN: 69,
  NEON_MAGENTA: 70,
  NEON_GOLD: 71,
  NEON_RED: 72,
  NEON_BLUE: 73,
  NEON_WHITE: 74,
  FLAG_STRIPE: 75,
  GLOWSTONE: 76,
  LANTERN: 77,
  TORCH: 78,
  SEA_LANTERN: 79,

  SUBWAY_TILE: 80,
  SUBWAY_TILE_GREEN: 81,
  SUBWAY_TILE_BLUE: 82,
  SUBWAY_TILE_GRAY: 83,
  SUBWAY_CONCRETE: 84,
  SUBWAY_CEIL: 85,
  PLATFORM_EDGE: 86,
  RAIL_TRACK: 87,
  RAIL_BED: 88,
  SUBWAY_LIGHT: 89,
  SIGNAL_GREEN: 90,
  SIGNAL_RED: 91,
  SIGNAL_AMBER: 92,
  SUBWAY_MAP: 93,
  TURNSTILE: 94,
  GC_DEPARTURE: 95,

  GC_ARCH_WINDOW: 96,
  BRIDGE_CABLE: 97,
  BRIDGE_BLUE: 98,
  WOOD_DARK: 99,
  QUARTZ: 100,
  OBS_DARK: 101,
  CAMPFIRE: 102,
  MORTAR_DARK: 103,
  WATER_TOWER_WOOD: 104,
  FLAG_RED: 105,
  WINDOW_OFFICE_LIT: 106,
  WINDOW_WARM_LIT: 107,
  STATUE_COPPER: 108,
  MARBLE_CHECKER: 109,
  GOLD_TRIM: 110,
  ROOF_GREEN_GARDEN: 111,

  GLASS_CURTAIN_SILVER: 112,
  OFFICE_MULLION: 113,
  TICKET_BOOTH: 114,
  ESCALATOR_STEP: 115,
  SUBWAY_GRATE: 116,
  WHITE_ARCH: 117,
  BLUE_GLASS_FIN: 118,
  BRICK_DARK: 119,
};

// Block IDs (0..127 fit in Uint8Array)
export const B = {
  AIR: 0,
  GRASS: 1,
  DIRT: 2,
  STONE: 3,
  COBBLESTONE: 4,
  STONE_BRICK: 5,
  DEEPSLATE: 6,
  BEDROCK: 7,
  SAND: 8,
  GRAVEL: 9,
  OAK_LOG: 10,
  OAK_PLANKS: 11,
  BIRCH_LOG: 12,
  OAK_LEAVES: 13,
  AUTUMN_LEAVES: 14,
  CHERRY_LEAVES: 15,
  BIRCH_LEAVES: 16,
  SPRUCE_LEAVES: 17,
  COAL_ORE: 18,
  IRON_ORE: 19,
  DIAMOND_ORE: 20,
  GOLD_ORE: 21,
  WHEAT: 22,
  FARMLAND: 23,
  TALL_GRASS: 24,
  POPPY: 25,
  DANDELION: 26,
  TULIP: 27,
  GLASS: 28,
  WATER: 29,
  SNOW: 30,

  ASPHALT: 31,
  ASPHALT_LINE: 32,
  CROSSWALK: 33,
  SIDEWALK: 34,
  CURB: 35,
  PARK_PATH: 36,
  BASALT: 37,
  PREWAR_BRICK: 38,
  BROWNSTONE: 39,
  TERRACOTTA_CREAM: 40,
  TERRACOTTA_OCHRE: 41,
  LIMESTONE: 42,
  LIMESTONE_FLUTED: 43,
  GRANITE_ARCH: 44,
  SOHO_IRON: 45,

  GLASS_BLUE: 46,
  GLASS_TEAL: 47,
  GLASS_SLATE: 48,
  GLASS_BRONZE: 49,
  GLASS_WTC: 50,
  GLASS_SILVER: 51,
  EMPIRE_WALL: 52,
  CHRYSLER_STEEL: 53,
  CHRYSLER_WIN: 54,
  MARBLE_FLOOR: 55,
  MARBLE_WALL: 56,
  GC_VAULT: 57,
  GC_CLOCK: 58,
  BRASS: 59,
  COPPER_PATINA: 60,
  ROOF_TAR: 61,
  STEEL_BEAM: 62,

  APT_RED: 63,
  APT_BROWN: 64,
  APT_CREAM: 65,
  APT_DARK: 66,
  SHOP_FRONT: 67,
  NEON_CYAN: 68,
  NEON_MAGENTA: 69,
  NEON_GOLD: 70,
  NEON_RED: 71,
  NEON_BLUE: 72,
  NEON_WHITE: 73,
  GLOWSTONE: 74,
  LANTERN: 75,
  TORCH: 76,
  SEA_LANTERN: 77,

  SUBWAY_TILE: 78,
  SUBWAY_TILE_GREEN: 79,
  SUBWAY_TILE_BLUE: 80,
  SUBWAY_TILE_GRAY: 81,
  SUBWAY_CONCRETE: 82,
  SUBWAY_CEIL: 83,
  PLATFORM_EDGE: 84,
  RAIL_TRACK: 85,
  RAIL_BED: 86,
  SUBWAY_LIGHT: 87,
  SIGNAL_GREEN: 88,
  SIGNAL_RED: 89,
  SIGNAL_AMBER: 90,
  SUBWAY_MAP: 91,
  TURNSTILE: 92,
  GC_DEPARTURE: 93,
  GC_WINDOW: 94,

  BRIDGE_CABLE: 95,
  BRIDGE_BLUE: 96,
  WOOD_DARK: 97,
  QUARTZ: 98,
  OBS_DARK: 99,
  CAMPFIRE: 100,
  WATER_TOWER: 101,
  OFFICE_LIT: 102,
  WARM_LIT: 103,
  STATUE_COPPER: 104,
  MARBLE_CHECKER: 105,
  GOLD_TRIM: 106,
  PARK_BENCH: 107,
  STREET_LAMP: 108,
  PARK_LAMP: 109,
  WHITE_ARCH: 110,
  BRICK_DARK: 111,
  SUBWAY_GRATE: 112,
  TICKET_BOOTH: 113,
  ROOF_GARDEN: 114,
  FLAG_RED: 115,
};

function def(name, tiles, opts = {}) {
  const top = Array.isArray(tiles) ? tiles[0] : tiles;
  const side = Array.isArray(tiles) ? tiles[1] : tiles;
  const bot = Array.isArray(tiles) ? (tiles[2] ?? tiles[1]) : tiles;
  return {
    name,
    tiles: [top, side, bot], // [top, side, bottom]
    opaque: opts.opaque ?? true,
    solid: opts.solid ?? true,
    render: opts.render ?? 'opaque', // opaque | cutout | translucent | water
    shape: opts.shape ?? 'cube', // cube | cross | rail | lamp | slab | torch | cable
    light: opts.light ?? 0, // 0..15 block-light emission
    lightColor: opts.lightColor ?? 0, // 0 warm, 1 cool/cyan, 2 red, 3 green
    wind: opts.wind ?? 0,
    roughBoost: opts.roughBoost ?? 0,
    wettable: opts.wettable ?? false,
    ao: opts.ao ?? true,
  };
}

export const BLOCKS = [];
BLOCKS[B.AIR] = def('Air', 0, { opaque: false, solid: false, render: 'none', ao: false });
BLOCKS[B.GRASS] = def('Grass', [T.GRASS_TOP, T.GRASS_SIDE, T.DIRT], { wettable: false });
BLOCKS[B.DIRT] = def('Dirt', T.DIRT);
BLOCKS[B.STONE] = def('Stone', T.STONE);
BLOCKS[B.COBBLESTONE] = def('Cobblestone', T.COBBLESTONE);
BLOCKS[B.STONE_BRICK] = def('Stone Brick', T.STONE_BRICK);
BLOCKS[B.DEEPSLATE] = def('Deepslate', T.DEEPSLATE);
BLOCKS[B.BEDROCK] = def('Bedrock', T.BEDROCK);
BLOCKS[B.SAND] = def('Sand', T.SAND);
BLOCKS[B.GRAVEL] = def('Gravel', T.GRAVEL);
BLOCKS[B.OAK_LOG] = def('Oak Log', [T.OAK_LOG_TOP, T.OAK_LOG_SIDE, T.OAK_LOG_TOP]);
BLOCKS[B.OAK_PLANKS] = def('Oak Planks', T.OAK_PLANKS);
BLOCKS[B.BIRCH_LOG] = def('Birch Log', [T.OAK_LOG_TOP, T.BIRCH_LOG_SIDE, T.OAK_LOG_TOP]);
BLOCKS[B.OAK_LEAVES] = def('Oak Leaves', T.OAK_LEAVES, { opaque: false, render: 'cutout', wind: 0.7 });
BLOCKS[B.AUTUMN_LEAVES] = def('Autumn Maple', T.AUTUMN_LEAVES, { opaque: false, render: 'cutout', wind: 0.7 });
BLOCKS[B.CHERRY_LEAVES] = def('Cherry Blossom', T.CHERRY_LEAVES, { opaque: false, render: 'cutout', wind: 0.8 });
BLOCKS[B.BIRCH_LEAVES] = def('Birch Leaves', T.BIRCH_LEAVES, { opaque: false, render: 'cutout', wind: 0.7 });
BLOCKS[B.SPRUCE_LEAVES] = def('Spruce Leaves', T.SPRUCE_LEAVES, { opaque: false, render: 'cutout', wind: 0.45 });
BLOCKS[B.COAL_ORE] = def('Coal Ore', T.COAL_ORE);
BLOCKS[B.IRON_ORE] = def('Iron Ore', T.IRON_ORE);
BLOCKS[B.DIAMOND_ORE] = def('Diamond Ore', T.DIAMOND_ORE, { light: 5, lightColor: 1 });
BLOCKS[B.GOLD_ORE] = def('Gold Ore', T.GOLD_ORE);
BLOCKS[B.WHEAT] = def('Wheat', T.WHEAT, { opaque: false, solid: false, render: 'cutout', shape: 'cross', wind: 1.0, ao: false });
BLOCKS[B.FARMLAND] = def('Farmland', [T.FARMLAND, T.DIRT, T.DIRT]);
BLOCKS[B.TALL_GRASS] = def('Tall Grass', T.TALL_GRASS, { opaque: false, solid: false, render: 'cutout', shape: 'cross', wind: 1.0, ao: false });
BLOCKS[B.POPPY] = def('Poppy', T.FLOWER_POPPY, { opaque: false, solid: false, render: 'cutout', shape: 'cross', wind: 0.9, ao: false });
BLOCKS[B.DANDELION] = def('Dandelion', T.FLOWER_DANDELION, { opaque: false, solid: false, render: 'cutout', shape: 'cross', wind: 0.9, ao: false });
BLOCKS[B.TULIP] = def('Tulip', T.FLOWER_TULIP, { opaque: false, solid: false, render: 'cutout', shape: 'cross', wind: 0.9, ao: false });
BLOCKS[B.GLASS] = def('Glass', T.GLASS_CLEAR, { opaque: false, render: 'translucent', ao: false });
BLOCKS[B.WATER] = def('Water', T.WATER, { opaque: false, solid: false, render: 'water', ao: false });
BLOCKS[B.SNOW] = def('Snow', T.SNOW);

BLOCKS[B.ASPHALT] = def('Asphalt', T.ASPHALT, { wettable: true });
BLOCKS[B.ASPHALT_LINE] = def('Road Line', T.ASPHALT_LINE, { wettable: true });
BLOCKS[B.CROSSWALK] = def('Crosswalk', T.CROSSWALK, { wettable: true });
BLOCKS[B.SIDEWALK] = def('Sidewalk', T.SIDEWALK, { wettable: true });
BLOCKS[B.CURB] = def('Granite Curb', T.CURB_GRANITE, { wettable: true });
BLOCKS[B.PARK_PATH] = def('Park Path', T.PARK_PATH, { wettable: true });
BLOCKS[B.BASALT] = def('Memorial Basalt', T.BASALT, { wettable: true });
BLOCKS[B.PREWAR_BRICK] = def('Prewar Brick', T.PREWAR_BRICK);
BLOCKS[B.BROWNSTONE] = def('Brownstone', T.BROWNSTONE);
BLOCKS[B.TERRACOTTA_CREAM] = def('Terracotta Cream', T.TERRACOTTA_CREAM);
BLOCKS[B.TERRACOTTA_OCHRE] = def('Terracotta Ochre', T.TERRACOTTA_OCHRE);
BLOCKS[B.LIMESTONE] = def('Limestone', T.LIMESTONE);
BLOCKS[B.LIMESTONE_FLUTED] = def('Fluted Limestone', T.LIMESTONE_FLUTED);
BLOCKS[B.GRANITE_ARCH] = def('Granite Arch', T.GRANITE_ARCH);
BLOCKS[B.SOHO_IRON] = def('SoHo Cast Iron', T.SOHO_CAST_IRON);

BLOCKS[B.GLASS_BLUE] = def('Blue Curtain Glass', T.GLASS_CURTAIN_BLUE, { opaque: true });
BLOCKS[B.GLASS_TEAL] = def('Teal Curtain Glass', T.GLASS_CURTAIN_TEAL, { opaque: true });
BLOCKS[B.GLASS_SLATE] = def('Slate Curtain Glass', T.GLASS_CURTAIN_SLATE, { opaque: true });
BLOCKS[B.GLASS_BRONZE] = def('Bronze Curtain Glass', T.GLASS_CURTAIN_BRONZE, { opaque: true });
BLOCKS[B.GLASS_WTC] = def('WTC Faceted Glass', T.GLASS_WTC, { opaque: true });
BLOCKS[B.GLASS_SILVER] = def('Silver Curtain Glass', T.GLASS_CURTAIN_SILVER, { opaque: true });
BLOCKS[B.EMPIRE_WALL] = def('Empire Limestone', T.EMPIRE_FACADE, { opaque: true });
BLOCKS[B.CHRYSLER_STEEL] = def('Chrysler Steel', T.CHRYSLER_STEEL, { opaque: true });
BLOCKS[B.CHRYSLER_WIN] = def('Chrysler Crown Win', T.CHRYSLER_WINDOW, { light: 12, lightColor: 0 });
BLOCKS[B.MARBLE_FLOOR] = def('Botticino Marble', T.MARBLE_FLOOR, { wettable: true });
BLOCKS[B.MARBLE_WALL] = def('Marble Wall', T.MARBLE_WALL);
BLOCKS[B.GC_VAULT] = def('Celestial Vault', T.GC_VAULT_TEAL, { light: 6, lightColor: 1 });
BLOCKS[B.GC_CLOCK] = def('Opal Clock', T.GC_CLOCK_FACE, { light: 14, lightColor: 0 });
BLOCKS[B.BRASS] = def('Brass', T.BRASS);
BLOCKS[B.COPPER_PATINA] = def('Copper Patina', T.COPPER_PATINA);
BLOCKS[B.ROOF_TAR] = def('Tar Roof', T.ROOF_TAR, { wettable: true });
BLOCKS[B.STEEL_BEAM] = def('Steel Beam', T.STEEL_BEAM);

BLOCKS[B.APT_RED] = def('Red Brick Apts', T.APT_WINDOW_RED);
BLOCKS[B.APT_BROWN] = def('Brownstone Apts', T.APT_WINDOW_BROWN);
BLOCKS[B.APT_CREAM] = def('Limestone Apts', T.APT_WINDOW_CREAM);
BLOCKS[B.APT_DARK] = def('Dark Loft Apts', T.APT_WINDOW_DARK);
BLOCKS[B.SHOP_FRONT] = def('Storefront', T.SHOP_FRONT, { light: 9, lightColor: 0 });
BLOCKS[B.NEON_CYAN] = def('Neon Cyan', T.NEON_CYAN, { light: 14, lightColor: 1 });
BLOCKS[B.NEON_MAGENTA] = def('Neon Magenta', T.NEON_MAGENTA, { light: 14, lightColor: 2 });
BLOCKS[B.NEON_GOLD] = def('Neon Gold', T.NEON_GOLD, { light: 14, lightColor: 0 });
BLOCKS[B.NEON_RED] = def('Neon Red', T.NEON_RED, { light: 13, lightColor: 2 });
BLOCKS[B.NEON_BLUE] = def('Neon Blue', T.NEON_BLUE, { light: 13, lightColor: 1 });
BLOCKS[B.NEON_WHITE] = def('LED Billboard', T.NEON_WHITE, { light: 15, lightColor: 0 });
BLOCKS[B.GLOWSTONE] = def('Glowstone', T.GLOWSTONE, { light: 15, lightColor: 0 });
BLOCKS[B.LANTERN] = def('Lantern', T.LANTERN, { opaque: false, shape: 'lamp', light: 15, lightColor: 0, ao: false });
BLOCKS[B.TORCH] = def('Torch', T.TORCH, { opaque: false, solid: false, shape: 'torch', light: 14, lightColor: 0, ao: false });
BLOCKS[B.SEA_LANTERN] = def('Sea Lantern', T.SEA_LANTERN, { light: 14, lightColor: 1 });

BLOCKS[B.SUBWAY_TILE] = def('Subway Ceramic Tile', T.SUBWAY_TILE);
BLOCKS[B.SUBWAY_TILE_GREEN] = def('4/5/6 Green Stripe', T.SUBWAY_TILE_GREEN);
BLOCKS[B.SUBWAY_TILE_BLUE] = def('A/C/E Blue Stripe', T.SUBWAY_TILE_BLUE);
BLOCKS[B.SUBWAY_TILE_GRAY] = def('S Shuttle Stripe', T.SUBWAY_TILE_GRAY);
BLOCKS[B.SUBWAY_CONCRETE] = def('Tunnel Concrete', T.SUBWAY_CONCRETE);
BLOCKS[B.SUBWAY_CEIL] = def('Tunnel Ceiling', T.SUBWAY_CEIL);
BLOCKS[B.PLATFORM_EDGE] = def('Platform Tactile', [T.PLATFORM_EDGE, T.SUBWAY_CONCRETE, T.SUBWAY_CONCRETE]);
BLOCKS[B.RAIL_TRACK] = def('Subway Rail', T.RAIL_TRACK, { opaque: false, solid: false, shape: 'rail', ao: false });
BLOCKS[B.RAIL_BED] = def('Track Ballast', T.RAIL_BED);
BLOCKS[B.SUBWAY_LIGHT] = def('Platform Light', T.SUBWAY_LIGHT, { light: 15, lightColor: 0 });
BLOCKS[B.SIGNAL_GREEN] = def('Signal Green', T.SIGNAL_GREEN, { light: 10, lightColor: 3 });
BLOCKS[B.SIGNAL_RED] = def('Signal Red', T.SIGNAL_RED, { light: 10, lightColor: 2 });
BLOCKS[B.SIGNAL_AMBER] = def('Signal Amber', T.SIGNAL_AMBER, { light: 10, lightColor: 0 });
BLOCKS[B.SUBWAY_MAP] = def('Subway Map', T.SUBWAY_MAP);
BLOCKS[B.TURNSTILE] = def('Turnstile', T.TURNSTILE, { opaque: false, shape: 'slab' });
BLOCKS[B.GC_DEPARTURE] = def('Departure Board', T.GC_DEPARTURE, { light: 10, lightColor: 0 });
BLOCKS[B.GC_WINDOW] = def('Grand Central Arch Glass', T.GC_ARCH_WINDOW, { opaque: false, render: 'translucent', light: 7, lightColor: 0, ao: false });

BLOCKS[B.BRIDGE_CABLE] = def('Suspension Cable', T.BRIDGE_CABLE, { opaque: false, shape: 'cable', ao: false });
BLOCKS[B.BRIDGE_BLUE] = def('Manhattan Bridge Steel', T.BRIDGE_BLUE);
BLOCKS[B.WOOD_DARK] = def('Dark Timber', T.WOOD_DARK);
BLOCKS[B.QUARTZ] = def('Quartz', T.QUARTZ);
BLOCKS[B.OBS_DARK] = def('Dark Obsidian', T.OBS_DARK);
BLOCKS[B.CAMPFIRE] = def('Campfire', T.CAMPFIRE, { opaque: false, solid: false, shape: 'torch', light: 15, lightColor: 0, ao: false });
BLOCKS[B.WATER_TOWER] = def('Water Tower Cedar', T.WATER_TOWER_WOOD);
BLOCKS[B.OFFICE_LIT] = def('Lit Office Glass', T.WINDOW_OFFICE_LIT, { light: 10, lightColor: 0 });
BLOCKS[B.WARM_LIT] = def('Lit Warm Glass', T.WINDOW_WARM_LIT, { light: 11, lightColor: 0 });
BLOCKS[B.STATUE_COPPER] = def('Statue Verdigris', T.STATUE_COPPER);
BLOCKS[B.MARBLE_CHECKER] = def('Checker Marble', T.MARBLE_CHECKER, { wettable: true });
BLOCKS[B.GOLD_TRIM] = def('Gold Trim', T.GOLD_TRIM, { light: 6, lightColor: 0 });
BLOCKS[B.PARK_BENCH] = def('Park Bench', T.PARK_BENCH, { opaque: false, shape: 'slab' });
BLOCKS[B.STREET_LAMP] = def('Street Lamp', T.LANTERN, { opaque: false, solid: false, shape: 'lamp', light: 15, lightColor: 0, ao: false });
BLOCKS[B.PARK_LAMP] = def('Park Lamp', T.LANTERN, { opaque: false, solid: false, shape: 'lamp', light: 14, lightColor: 0, ao: false });
BLOCKS[B.WHITE_ARCH] = def('White Marble Arch', T.WHITE_ARCH);
BLOCKS[B.BRICK_DARK] = def('Dark Brick', T.BRICK_DARK);
BLOCKS[B.SUBWAY_GRATE] = def('Subway Grate', T.SUBWAY_GRATE, { opaque: false, render: 'cutout' });
BLOCKS[B.TICKET_BOOTH] = def('Ticket Booth', T.TICKET_BOOTH, { light: 8, lightColor: 0 });
BLOCKS[B.ROOF_GARDEN] = def('Roof Garden', [T.ROOF_GREEN_GARDEN, T.SIDEWALK, T.SIDEWALK]);
BLOCKS[B.FLAG_RED] = def('Red Banner', T.FLAG_RED);

export const HOTBAR_BLOCKS = [
  B.GRASS,
  B.COBBLESTONE,
  B.OAK_PLANKS,
  B.LIMESTONE,
  B.PREWAR_BRICK,
  B.GLASS_BLUE,
  B.MARBLE_FLOOR,
  B.GLOWSTONE,
  B.NEON_GOLD,
];

export function isOpaque(id) {
  return id > 0 && BLOCKS[id] ? BLOCKS[id].opaque : false;
}

export function isSolid(id) {
  return id > 0 && BLOCKS[id] ? BLOCKS[id].solid : false;
}

export function getLightEmit(id) {
  return id > 0 && BLOCKS[id] ? BLOCKS[id].light : 0;
}
