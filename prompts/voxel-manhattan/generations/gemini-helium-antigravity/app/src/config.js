// Shared world dimensions and landmark coordinates for Voxel Manhattan

export const WORLD_X = 288; // West (0) -> East (287)
export const WORLD_Y = 160; // Bedrock (0) -> Sky/Spires (159)
export const WORLD_Z = 352; // North (0) -> South (351)
export const CHUNK_SIZE = 16;

export const WATER_Y = 13;    // River & harbor surface level
export const STREET_Y = 16;   // Manhattan asphalt level
export const SIDEWALK_Y = 17; // Raised sidewalk curb level
export const SUBWAY_FLOOR_Y = 5;
export const SUBWAY_CEIL_Y = 12;

// Key geographic bounds
export const MANHATTAN_X0 = 104;
export const MANHATTAN_X1 = 246;
export const MANHATTAN_Z0 = 20;
export const MANHATTAN_Z1 = 318;

// Landmarks (center / bounds) used across world builder, subway, entities, walkthrough
export const LANDMARKS = {
  minecraftValley: { x: 42, y: 26, z: 212, cottageX: 38, cottageZ: 204, dockX: 74, dockZ: 210 },
  centralPark: { x0: 138, x1: 212, z0: 30, z1: 122 },
  timesSquare: { x0: 132, x1: 156, z0: 134, z1: 168 },
  rockefeller: { x0: 162, x1: 184, z0: 136, z1: 158 },
  grandCentral: { x0: 186, x1: 222, z0: 158, z1: 192, floorY: 18, ceilY: 38 },
  chrysler: { x: 230, z: 166 },
  empireState: { x: 170, z: 198 },
  flatiron: { x: 162, z: 228 },
  washingtonSq: { x0: 150, x1: 176, z0: 238, z1: 258 },
  oneWTC: { x: 144, z: 282 },
  memorialPools: { x: 144, z: 298 },
  nyse: { x: 182, z: 294 },
  brooklynBridge: { z: 278, x0: 236, x1: 286 },
  manhattanBridge: { z: 236, x0: 238, x1: 286 },
  statueOfLiberty: { x: 52, z: 326 },
};

// Subway network definition
export const SUBWAY = {
  greenXNorth: 206, // northbound track center
  greenXSouth: 210, // southbound track center
  greenZ0: 66,
  greenZ1: 302,
  blueXNorth: 138,
  blueXSouth: 142,
  blueZ0: 98,
  blueZ1: 296,
  shuttleZ: 176, // 42nd St S-Shuttle crosstown link (Times Sq <-> Grand Central)
  shuttleX0: 146,
  shuttleX1: 202,
  stations: [
    { id: 'green-86', line: '4/5/6', color: '#00933C', name: '86th St · Central Park East', x: 208, z: 80, dir: 'ns' },
    { id: 'green-gc', line: '4/5/6', color: '#00933C', name: 'Grand Central–42 St', x: 208, z: 176, dir: 'ns', gcLink: true },
    { id: 'green-14', line: '4/5/6', color: '#00933C', name: '14th St · Union Square', x: 208, z: 228, dir: 'ns' },
    { id: 'green-wall', line: '4/5/6', color: '#00933C', name: 'Wall St · Fulton St', x: 208, z: 288, dir: 'ns' },
    { id: 'blue-cpw', line: 'A/C/E', color: '#2850AD', name: '59th St · Columbus Circle', x: 140, z: 112, dir: 'ns' },
    { id: 'blue-ts', line: 'A/C/E', color: '#2850AD', name: 'Times Sq–42 St', x: 140, z: 174, dir: 'ns' },
    { id: 'blue-w4', line: 'A/C/E', color: '#2850AD', name: 'W 4th St · Washington Sq', x: 140, z: 244, dir: 'ns' },
    { id: 'blue-wtc', line: 'A/C/E', color: '#2850AD', name: 'World Trade Center', x: 140, z: 284, dir: 'ns' },
  ],
};

// Manhattan avenue X positions (road centers, ~5 voxels wide)
export const AVENUES_X = [118, 140, 162, 184, 208, 232];
// Crosstown street Z positions (road centers, ~4-5 voxels wide)
export const STREETS_Z = [132, 152, 174, 196, 218, 240, 262, 284, 304];

export function voxIndex(x, y, z) {
  return (y * WORLD_Z + z) * WORLD_X + x;
}

export function inBounds(x, y, z) {
  return x >= 0 && x < WORLD_X && y >= 0 && y < WORLD_Y && z >= 0 && z < WORLD_Z;
}
