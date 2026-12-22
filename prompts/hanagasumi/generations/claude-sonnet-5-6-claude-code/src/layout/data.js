// Hand-authored plan of the floating island. Metres. +X east, +Z south, +Y up. Lake level is y = 0.
// yaw convention: object.rotation.y = yaw, the front of a thing is its local +Z, so yaw 0 faces south
// and the facing vector is (sin yaw, 0, cos yaw).

export const OUTLINE_CONTROL = [
  [0, -300], [110, -285], [215, -225], [285, -130], [300, -20], [292, 90], [235, 175], [150, 262], [40, 300],
  [-70, 292], [-170, 250], [-255, 165], [-300, 50], [-292, -70], [-230, -185], [-125, -265],
];

export const MOUNTAIN_PEAKS = [
  // [cx, cz, rx, rz, height]
  [14, -222, 165, 128, 134],
  [-92, -238, 82, 70, 70],
  [108, -242, 74, 66, 60],
];

export const LAKE = {
  name: 'lake', level: 0,
  control: [[-150, 40], [-140, 18], [-110, 8], [-70, 14], [-35, 22], [-6, 36], [6, 56], [6, 92], [6, 126], [-12, 138], [-45, 143], [-80, 150], [-120, 135], [-148, 105], [-159, 70]],
};

// Flowing water: [x, z, surfaceY, width]
export const RIVERS = [
  // the mountain stream: flat pools joined by short drops (see layout.cascades)
  { name: 'river', pts: [[20, -172, 50, 3.2], [23, -163, 49.5, 4.5], [24, -160, 40, 4], [30, -151, 35, 5], [31, -148, 30, 4.5], [37, -141, 27, 6], [36, -138, 22, 5], [31, -131, 19.8, 6.5], [30, -128, 17, 5.5], [31, -121, 14.8, 7], [33, -118, 12, 6], [36, -110, 8.4, 7.5], [35, -95, 7.2, 7], [33, -68, 5.6, 8], [31, -44, 4.6, 8.5], [29, -26, 4.2, 9], [28, -19, 1.2, 10], [27, -6, 0.8, 11], [18, 20, 0.35, 13], [4, 40, 0.05, 15], [-6, 48, 0, 16]] },
  { name: 'outflow', pts: [[-45, 136, 0, 14], [-30, 168, -0.15, 10], [6, 206, -0.35, 10], [30, 246, -0.7, 10], [43, 302, -1.1, 11]] },
  // the stream falls with the mountainside, then runs level across the meadow (its surface must stay near the
  // ground, or the bank pass raises a dike to hold it)
  { name: 'village-stream', bank: 16, pts: [[-92, -196, 34, 2.5], [-99, -190, 25.5, 2.5], [-105, -183, 16.5, 3], [-112, -177, 11, 3], [-118, -170, 7.8, 3], [-130, -157, 7.2, 3], [-148, -138, 7.0, 3], [-172, -96, 6.8, 3.5], [-184, -56, 6.6, 4], [-184, -32, 5.8, 4], [-182, -8, 4.8, 4], [-178, 12, 3.8, 4], [-168, 34, 2.4, 4], [-155, 50, 0.6, 4.5], [-143, 60, 0, 5]] },
];

// City canals: flat water, stone walls.
export const CANALS = [
  { name: 'canal-east', width: 8, level: 0.3, pts: [[22, 12], [60, 10], [100, 11], [170, 14], [240, 17], [304, 20]] },
  { name: 'canal-south', width: 6, level: 0.3, pts: [[150, 13], [151, 55], [156, 100], [168, 140], [196, 168], [238, 182]] },
  { name: 'canal-harbour', width: 7, level: 0.25, pts: [[4, 112], [30, 114], [52, 118], [70, 132], [76, 164], [60, 190], [32, 206], [14, 214]] },
];

export const PONDS = [{ name: 'koi-pond', x: -72, z: -76, r: 9.5, level: 7.55 }];

// kind: avenue | street (city, paved) | path (dirt / stepping stones). Roads get bridges automatically where they cross water.
export const ROADS = [
  { name: 'sakura-dori', kind: 'avenue', width: 10, pts: [[12, 74], [268, 74]] },
  { name: 'quay', kind: 'street', width: 8, pts: [[13, 50], [13, 142]] },
  { name: 'north-street', kind: 'street', width: 7, pts: [[30, 34], [274, 34]] },
  { name: 'canal-side', kind: 'street', width: 6, pts: [[42, -4], [276, -2]] },
  { name: 'south-street', kind: 'street', width: 6, pts: [[62, 150], [236, 150]] },
  { name: 'upper-street', kind: 'street', width: 7, pts: [[46, -44], [134, -44]] },
  { name: 'east-upper', kind: 'street', width: 6, pts: [[186, -44], [266, -44]] },
  { name: 'west-street', kind: 'street', width: 6, pts: [[55, -78], [55, 100]] },
  { name: 'grand-street', kind: 'street', width: 9, pts: [[108, -90], [108, 186]] },
  { name: 'east-street', kind: 'street', width: 6, pts: [[186, -44], [186, 168]] },
  { name: 'rim-street', kind: 'street', width: 6, pts: [[232, -44], [232, 124]] },
  { name: 'promenade', kind: 'street', width: 4, pts: [[44, -76], [43, -44], [41, -12], [35, 14], [24, 37], [16, 50]] },
  { name: 'castle-approach', kind: 'street', width: 6, pts: [[134, -44], [150, -44], [159, -52], [160, -66]] },
  { name: 'village-road', kind: 'path', width: 3.2, pts: [[44, -16], [34, -16], [16, -19], [-20, -26], [-70, -32], [-120, -28], [-160, -14], [-190, -6], [-214, 4], [-232, 24], [-232, 52]] },
  { name: 'lake-path', kind: 'path', width: 2.8, pts: [[-120, -28], [-150, -2], [-166, 30], [-171, 60], [-170, 92], [-160, 126], [-140, 156], [-112, 181], [-94, 190], [-70, 183], [-40, 169], [-14, 160], [20, 157], [45, 150], [64, 150]] },
  { name: 'paddy-path', kind: 'path', width: 2, pts: [[-171, 60], [-200, 56], [-232, 52]] },
  { name: 'mill-path', kind: 'path', width: 2, pts: [[-190, -6], [-179, -30], [-167, -46], [-150, -50]] },
  { name: 'temple-road', kind: 'path', width: 3.5, pts: [[-20, -26], [-44, -46], [-72, -56], [-95, -60], [-95, -70]] },
  { name: 'shrine-approach', kind: 'path', width: 3.5, pts: [[44, -44], [30, -55], [14, -66], [-10, -78]] },
];

// Torii path up the mountain to the shrine; heights are linear in arc length from the foot to SHRINE.y.
export const TORII_PATH = [[-10, -78], [-26, -90], [-44, -99], [-58, -113], [-52, -129], [-36, -139], [-34, -153], [-48, -162], [-54, -170]];

export const SHRINE = { x: -56, z: -184, y: 48, r: 20, yaw: 0 };
export const CASTLE = { x: 172, z: -86, y: 18, w: 26, d: 22, yaw: 0, platform: { x0: 140, x1: 204, z0: -112, z1: -58 } };
export const TEMPLE = {
  y: 8, rect: { x0: -132, x1: -54, z0: -124, z1: -60 },
  hall: { x: -102, z: -108, w: 24, d: 14, yaw: 0 },
  gravel: { x0: -126, x1: -94, z0: -92, z1: -68 },
  gate: { x: -95, z: -61, yaw: 0 },
};
export const GRAND_PAGODA = { x: 78, z: -68, y: 9.2, size: 18, height: 50, yaw: 0, platform: { x0: 61, x1: 95, z0: -85, z1: -51 } };
export const SMALL_PAGODAS = [
  { name: 'temple', x: -68, z: -106, size: 9, height: 24, tiers: 3 },
  { name: 'islet', x: 384, z: -47, size: 8, height: 22, tiers: 3 },
  { name: 'knoll', x: -238, z: -116, size: 9, height: 24, tiers: 3 },
];
export const GIANT_SAKURA = { x: -96, z: 207, mound: 6, moundRadius: 20, canopyRadius: 28, height: 30 };

export const VILLAGE_HOUSES = [
  // [x, z, yaw, width, depth]
  [-212, -24, 0, 11, 8], [-236, -12, 0.6, 10, 7.5], [-214, 24, Math.PI, 12, 8], [-246, 38, Math.PI / 2, 10, 8], [-199, 44, Math.PI, 9, 7],
  [-210, -62, 0.3, 10, 7], [-246, -44, 0.9, 9, 7], [-160, -26, -0.2, 9, 7], [-222, -92, 0.4, 9, 7],
];
export const TEA_HOUSE = { x: -150, z: -58, yaw: 0.35, w: 10, d: 7 };
export const WATER_WHEEL = { x: -188, z: -31, yaw: Math.PI / 2, radius: 3.2 };
export const WELL = { x: -222, z: 8 };
export const FIELDS = [
  { x: -215, z: -46, w: 16, d: 10, yaw: 0 }, { x: -247, z: 6, w: 12, d: 18, yaw: 0.1 },
  { x: -200, z: 30, w: 10, d: 9, yaw: -0.1 }, { x: -206, z: -6, w: 14, d: 7, yaw: 0.15 }, { x: -232, z: -68, w: 12, d: 12, yaw: 0.5 },
];
// Rice terraces descending east toward the lake.
export const PADDY_REGION = { x0: -264, x1: -179, z0: 66, z1: 178, band: 12.5, top: 12.6, drop: 1.6, segment: 30 };
export const BAMBOO_GROVE = { x: -206, z: -150, r: 46 };
export const HANAMI_LAWNS = [{ x: 206, z: 112, r: 15 }, { x: -82, z: 224, r: 20 }, { x: -128, z: 168, r: 14 }, { x: 128, z: 182, r: 13 }];

export const PLAZAS = [
  { name: 'market', x0: 115, x1: 144, z0: 43, z1: 68 },
  { name: 'temple-front', x0: -106, x1: -84, z0: -60, z1: -50 },
  { name: 'pagoda-court', x0: 61, x1: 100, z0: -86, z1: -50 },
  { name: 'harbour', x0: 6, x1: 18, z0: 50, z1: 132 },
  { name: 'bridge-gate', x0: 260, x1: 292, z0: -52, z1: -28 },
];

export const HARBOUR = {
  quayX: 6, z0: 52, z1: 130, deckY: 0.9,
  piers: [{ z: 64, x0: 6, x1: -24, width: 3 }, { z: 86, x0: 6, x1: -32, width: 3.4 }, { z: 104, x0: 6, x1: -20, width: 3 }],
};

export const CITY_ZONE = [[9, 48], [30, 30], [39, 0], [42, -40], [40, -92], [140, -100], [215, -118], [262, -98], [288, -42], [296, 40], [278, 130], [238, 172], [200, 192], [132, 208], [76, 212], [40, 192], [9, 148]];
export const VILLAGE_ZONE = [[-268, -100], [-200, -96], [-152, -68], [-148, 0], [-160, 40], [-176, 62], [-176, 180], [-240, 176], [-276, 100], [-286, 20], [-282, -50]];

export const ISLETS = [
  { name: 'east', x: 382, z: -46, y: 5, r: 38, seed: 3 },
  { name: 'west', x: -386, z: 36, y: -3, r: 34, seed: 7 },
  { name: 'northeast', x: 262, z: -300, y: 30, r: 31, seed: 11 },
  { name: 'south', x: 128, z: 392, y: -34, r: 24, seed: 13 },
  { name: 'northwest', x: -272, z: -300, y: 46, r: 30, seed: 17 },
  { name: 'southwest', x: -352, z: 268, y: -46, r: 17, seed: 19 },
  // far silhouettes that fade into the haze
  { name: 'far-1', x: -980, z: -420, y: 40, r: 80, seed: 23, far: true },
  { name: 'far-2', x: -620, z: -900, y: 120, r: 55, seed: 29, far: true },
  { name: 'far-3', x: 520, z: -980, y: 20, r: 95, seed: 31, far: true },
  { name: 'far-4', x: 1100, z: -240, y: 90, r: 60, seed: 37, far: true },
  { name: 'far-5', x: -1060, z: 420, y: -30, r: 70, seed: 41, far: true },
];

export const ISLET_BRIDGES = [
  { islet: 'east', type: 'arched', width: 4.5, from: [297, -40], to: [347, -44] },
  { islet: 'west', type: 'rope', width: 2.2, from: [-298, 36], to: [-354, 36] },
  { islet: 'northeast', type: 'rope', width: 2.2, from: [218, -221], to: [246, -272] },
];
