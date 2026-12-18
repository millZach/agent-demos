// Shared world dimensions and landmark coordinates for Voxel Manhattan V2 (Expanded Scale!)

export const WORLD_X = 416; // West (0) -> East (415)
export const WORLD_Y = 176; // Bedrock (0) -> Spire Sky (175)
export const WORLD_Z = 512; // North (0) -> South (511)
export const CHUNK_SIZE = 16;

export const WATER_Y = 13;    // River & harbor surface level
export const STREET_Y = 16;   // Manhattan asphalt level
export const SIDEWALK_Y = 17; // Raised sidewalk curb level
export const SUBWAY_FLOOR_Y = 5;
export const SUBWAY_CEIL_Y = 12;

// Key geographic bounds (~2.3x larger Manhattan footprint than V1!)
export const MANHATTAN_X0 = 136;
export const MANHATTAN_X1 = 330;
export const MANHATTAN_Z0 = 28;
export const MANHATTAN_Z1 = 452;

// Perimeter highway ring coordinates (completely clear, unbroken closed loop!)
export const RING_ROAD = {
  westX: 144,   // West Side Highway (Hudson Riverfront)
  eastX: 322,   // FDR Drive (East Riverfront)
  northZ: 40,   // Harlem River Drive north curve
  southZ: 434,  // Battery Park Underpass/Seawall curve
};

// Manhattan avenue X positions (road centers, 5 voxels wide: ax-2 .. ax+2)
export const AVENUES_X = [144, 166, 188, 212, 236, 260, 284, 304, 322];
// Crosstown street Z positions (road centers, 5 voxels wide: sz-2 .. sz+2)
export const STREETS_Z = [40, 190, 214, 238, 262, 286, 310, 334, 358, 382, 406, 434];

// Landmarks (center / bounds)
export const LANDMARKS = {
  minecraftWilds: { cx: 56, cz: 266 },
  centralPark: { x0: 186, x1: 282, z0: 50, z1: 184 },
  timesSquare: { x0: 170, x1: 206, z0: 218, z1: 258 },
  rockefeller: { x0: 216, x1: 248, z0: 218, z1: 256 },
  grandCentral: { x0: 250, x1: 294, z0: 244, z1: 282, floorY: 18, ceilY: 39 },
  chrysler: { x: 306, z: 250 },
  empireState: { x: 224, z: 274 },
  flatiron: { x: 212, z: 322 },
  washingtonSq: { x0: 194, x1: 228, z0: 340, z1: 368 },
  oneWTC: { x: 188, z: 400 },
  memorialPools: { x: 188, z: 418 },
  nyse: { x: 244, z: 414 },
  brooklynBridge: { z: 392, x0: 322, x1: 396 },
  manhattanBridge: { z: 344, x0: 322, x1: 396 },
  williamsburgBridge: { z: 224, x0: 322, x1: 396 },
  statueOfLiberty: { x: 74, z: 462 },
};

// Subway network definition (strictly clear tracks, open arched station portals & terminus yards!)
export const SUBWAY = {
  // Green Line 4/5/6 (East Side / Lexington / Grand Central)
  // Tunnel open from Z=44..444 (bumper walls at 43 & 445). 4-car train halfLen=15.5 -> safe pos 62..426!
  greenCenterX: 272,
  greenXNorth: 269.5, // northbound track center (car width 2.1 -> 268.45..270.55)
  greenXSouth: 274.5, // southbound track center (car width 2.1 -> 273.45..275.55)
  greenZ0: 44,
  greenZ1: 444,
  greenSafeMin: 64,
  greenSafeMax: 424,

  // Blue Line A/C/E (West Side / 8th Ave / Times Sq / WTC)
  blueCenterX: 188,
  blueXNorth: 185.5,
  blueXSouth: 190.5,
  blueZ0: 66,
  blueZ1: 442,
  blueSafeMin: 86,
  blueSafeMax: 422,

  // 42nd St S-Shuttle Crosstown Link (dedicated SEPARATE lower/offset pocket clear of NS tracks!)
  // Runs East-West cleanly between Blue East Wall (195) and Green West Wall (265)
  // 2-car shuttle halfLen=7.5 -> safe pos 208..252! Open cavern X=197..263!
  shuttleZ: 262.5,
  shuttleX0: 197,
  shuttleX1: 263,
  shuttleSafeMin: 208,
  shuttleSafeMax: 252,

  stations: [
    { id: 'green-110', line: '4/5/6', color: '#00933C', name: '110th St · North Park', x: 272, z: 76, dir: 'ns' },
    { id: 'green-86',  line: '4/5/6', color: '#00933C', name: '86th St · Upper East', x: 272, z: 146, dir: 'ns' },
    { id: 'green-gc',  line: '4/5/6', color: '#00933C', name: 'Grand Central–42 St', x: 272, z: 262, dir: 'ns', gcLink: true },
    { id: 'green-14',  line: '4/5/6', color: '#00933C', name: '14th St · Union Square', x: 272, z: 334, dir: 'ns' },
    { id: 'green-wall',line: '4/5/6', color: '#00933C', name: 'Wall St · Fulton St', x: 272, z: 408, dir: 'ns' },

    { id: 'blue-110',  line: 'A/C/E', color: '#2850AD', name: '110th St · Cathedral Pkwy', x: 188, z: 98, dir: 'ns' },
    { id: 'blue-cpw',  line: 'A/C/E', color: '#2850AD', name: '59th St · Columbus Circle', x: 188, z: 180, dir: 'ns' },
    { id: 'blue-ts',   line: 'A/C/E', color: '#2850AD', name: 'Times Sq–42 St', x: 188, z: 262, dir: 'ns' },
    { id: 'blue-w4',   line: 'A/C/E', color: '#2850AD', name: 'W 4th St · Washington Sq', x: 188, z: 350, dir: 'ns' },
    { id: 'blue-wtc',  line: 'A/C/E', color: '#2850AD', name: 'World Trade Center', x: 188, z: 408, dir: 'ns' },
  ],
};

export function voxIndex(x, y, z) {
  return (y * WORLD_Z + z) * WORLD_X + x;
}

export function inBounds(x, y, z) {
  return x >= 0 && x < WORLD_X && y >= 0 && y < WORLD_Y && z >= 0 && z < WORLD_Z;
}
