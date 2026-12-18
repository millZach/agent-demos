/**
 * Living NYC Traffic, Emergency Vehicles, Elevated Subway Trains & Watercraft.
 * Pure ES module — renders articulated voxel sub-parts via InstanceBatch.pushBox().
 *
 * Coordinate alignment:
 * - Road asphalt voxels sit at ROAD_Y = 13 -> road surface top is y = 14.0.
 * - Sidewalk/park voxels sit at GROUND_Y = 14 -> sidewalk surface top is y = 15.0.
 * - Water voxels fill y <= WATER_LEVEL (12) -> rendered water surface is y = 12.85.
 * - East = +X, South = +Z, Up = +Y.
 */

import {
  WATER_LEVEL,
  ROAD_Y,
  GROUND_Y,
  AVENUES,
  STREETS,
  BROOKLYN_ROADS,
  BROOKLYN_MUGGING_SPOTS,
} from '../core/contracts.js';
import { mulberry32 } from '../core/voxelStore.js';

const ROAD_TOP_Y = ROAD_Y + 1.0;        // 14.0
const SIDEWALK_TOP_Y = GROUND_Y + 1.0;  // 15.0
const WATER_SURFACE_Y = WATER_LEVEL + 0.85; // 12.85

// Right-handed Y-up yaw helper:
// yaw = 0 -> local +Z faces world +Z (South)
// yaw = PI -> local +Z faces world -Z (North)
// yaw = PI/2 -> local +Z faces world +X (East)
// yaw = -PI/2 -> local +Z faces world -X (West)
const YAW_SOUTH = 0;
const YAW_NORTH = Math.PI;
const YAW_EAST = Math.PI * 0.5;
const YAW_WEST = -Math.PI * 0.5;

const SEDAN_PALETTE = [
  [0.10, 0.11, 0.13], // gloss black
  [0.14, 0.24, 0.42], // midnight blue
  [0.68, 0.11, 0.12], // crimson sports
  [0.72, 0.74, 0.77], // metallic silver
  [0.88, 0.89, 0.90], // pearl white
  [0.15, 0.34, 0.25], // emerald hybrid
  [0.44, 0.46, 0.50], // gunmetal grey
  [0.78, 0.68, 0.52], // champagne
  [0.24, 0.16, 0.36], // deep plum
  [0.82, 0.42, 0.10], // sunset orange coupe
];

const DELIVERY_LIVERIES = [
  { body: [0.90, 0.91, 0.92], cab: [0.88, 0.89, 0.90], stripe: [0.16, 0.34, 0.72] }, // white/blue
  { body: [0.92, 0.92, 0.90], cab: [0.90, 0.90, 0.88], stripe: [0.90, 0.36, 0.08] }, // FedEx-ish orange
  { body: [0.22, 0.14, 0.09], cab: [0.20, 0.13, 0.08], stripe: [0.88, 0.68, 0.14] }, // UPS-ish brown/gold
  { body: [0.95, 0.78, 0.12], cab: [0.93, 0.76, 0.10], stripe: [0.78, 0.12, 0.12] }, // DHL-ish yellow/red
  { body: [0.22, 0.28, 0.34], cab: [0.20, 0.25, 0.31], stripe: [0.10, 0.68, 0.86] }, // slate/cyan
  { body: [0.88, 0.88, 0.86], cab: [0.86, 0.86, 0.84], stripe: [0.18, 0.58, 0.28] }, // fresh grocery
];

const CART_UMBRELLAS = [
  { a: [0.86, 0.14, 0.14], b: [0.95, 0.86, 0.16] },
  { a: [0.12, 0.38, 0.82], b: [0.94, 0.94, 0.94] },
  { a: [0.16, 0.62, 0.28], b: [0.95, 0.80, 0.14] },
];

/**
 * Normalize road entries across any contract shape ({x0,x1,center}, {min,max,center}, [a,b]).
 */
function normalizeRoad(entry, fallbackCenter = null) {
  if (typeof entry === 'number') {
    return { min: entry - 2, max: entry + 2, center: entry, skipPark: false, name: '' };
  }
  if (Array.isArray(entry)) {
    const min = entry[0];
    const max = entry[1];
    return { min, max, center: (min + max + 1) * 0.5, skipPark: false, name: '' };
  }
  const min = entry.x0 ?? entry.z0 ?? entry.min ?? entry.start ?? (entry.center - 2.5);
  const max = entry.x1 ?? entry.z1 ?? entry.max ?? entry.end ?? (entry.center + 2.5);
  const center = entry.center ?? fallbackCenter ?? (min + max + 1) * 0.5;
  return {
    min,
    max,
    center,
    skipPark: Boolean(entry.skipPark),
    name: entry.name || '',
    isBrooklyn: Boolean(entry.isBrooklyn),
    isBridge: Boolean(entry.isBridge),
  };
}

function clamp(v, lo, hi) {
  return v < lo ? lo : v > hi ? hi : v;
}

/**
 * Emit a box in vehicle-local coordinates (lx = right/width, ly = up, lz = forward/length).
 */
function addLocal(batch, vx, vy, vz, cosY, sinY, rotY, lx, ly, lz, sx, sy, sz, r, g, b, emissive = 0, roughness = 0.55) {
  const wx = vx + lx * cosY + lz * sinY;
  const wz = vz - lx * sinY + lz * cosY;
  batch.pushBox(wx, vy + ly, wz, sx, sy, sz, rotY, r, g, b, emissive, roughness);
}

/**
 * Determine traffic light state for an intersection at time t.
 * Returns true if the requested axis ('ns' or 'ew') has a red or amber stop signal.
 */
function isSignalRed(time, phaseOffset, axis) {
  const cycle = 14.0;
  const p = (time + phaseOffset) % cycle;
  if (axis === 'ns') {
    return p >= 6.8; // green 0..6.8, red/amber 6.8..14
  }
  return p < 7.6 || p >= 13.4; // green 7.6..13.4
}

export class TrafficSystem {
  constructor(store) {
    this.store = store;
    this.rng = mulberry32(20261218);

    this.time = 0;
    this.vehicles = [];      // Moving road vehicles (cabs, cruisers, buses, fire trucks, box trucks, sedans)
    this.parkedCars = [];    // Static parked curb vehicles
    this.responseUnits = []; // 6 NYPD cruisers stationed/responding right outside BROOKLYN_MUGGING_SPOTS
    this.hotDogCarts = [];   // Sidewalk NYC hot-dog carts with umbrellas
    this.trains = [];        // Multi-car MTA elevated & bridge subway trains
    this.boats = [];         // Ferries, tugboats, sailboats, Central Park rowboats

    this.lanes = [];         // Lane definitions with intersections & vehicle lists
    this.bridgeDeckY = new Float32Array(128); // x = 300..427 mapped to [0..127]
    this.manhattanBridgeDeckY = 18.0;
    this.brooklynElDeckY = 25.0;

    // Normalize road lists safely from contracts.js
    this.manhattanAvenues = (AVENUES || []).map((r) => normalizeRoad(r));
    this.manhattanStreets = (STREETS || []).map((r) => normalizeRoad(r));
    const bkRawAves = BROOKLYN_ROADS?.avenues || [];
    const bkRawStr = BROOKLYN_ROADS?.streets || [];
    this.brooklynAvenues = bkRawAves.map((r) => ({ ...normalizeRoad(r), isBrooklyn: true }));
    this.brooklynStreets = bkRawStr.map((r) => ({ ...normalizeRoad(r), isBrooklyn: true }));

    // Cache bridge & elevated deck heights from actual built voxel geometry
    this._sampleDeckHeights();

    // Build all traffic lanes, rolling stock, parked props, trains & boats
    this._buildLanes();
    this._spawnRoadFleet();
    this._spawnBrooklynResponders();
    this._spawnParkedCars();
    this._spawnHotDogCarts();
    this._spawnSubwayTrains();
    this._spawnWatercraft();
  }

  _sampleDeckHeights() {
    const store = this.store;
    // Brooklyn Bridge arch formula fallback: x = 306..396, peaks y=27 at x=351
    for (let x = 300; x <= 410; x++) {
      const idx = x - 300;
      const t = (x - 351) / 45.0;
      let y = 14.0 + 13.0 * Math.max(0, 1.0 - t * t);
      if (store && typeof store.getHighestSolidY === 'function' && x >= 306 && x <= 396) {
        // Sample the eastbound lane (z=459) and westbound lane (z=469) carefully below cable/tower height
        const syA = this._findDeckTopNear(x, 459, Math.round(y), 8);
        const syB = this._findDeckTopNear(x, 469, Math.round(y), 8);
        if (syA !== null && syB !== null) {
          y = (syA + syB) * 0.5;
        } else if (syA !== null) {
          y = syA;
        } else if (syB !== null) {
          y = syB;
        }
      }
      this.bridgeDeckY[idx] = y;
    }

    // Manhattan Bridge lower deck (z = 418.5, x = 310..396)
    if (store && typeof store.get === 'function') {
      const sampleX = 352;
      const found = this._findDeckTopNear(sampleX, 418, 24, 10);
      if (found !== null) this.manhattanBridgeDeckY = found;
      const foundEl = this._findDeckTopNear(420, 340, 24, 6);
      if (foundEl !== null) this.brooklynElDeckY = foundEl;
    }
  }

  /**
   * Scan downward from approxY + range to find the top surface of a solid deck voxel
   * (avoids hitting overhead suspension cables, lamps, or tower arches).
   */
  _findDeckTopNear(x, z, approxY, range) {
    const store = this.store;
    if (!store || typeof store.get !== 'function') return null;
    const ix = Math.round(x);
    const iz = Math.round(z);
    // Look for a solid block with at least 2 air blocks immediately above it
    let best = null;
    let bestDist = Infinity;
    for (let y = approxY - range; y <= approxY + range; y++) {
      if (y < 12 || y > 45) continue;
      const id = store.get(ix, y, iz);
      if (id !== 0 && id !== 1) {
        const a1 = store.get(ix, y + 1, iz);
        const a2 = store.get(ix, y + 2, iz);
        if (a1 === 0 && a2 === 0) {
          const d = Math.abs(y + 1 - approxY);
          if (d < bestDist) {
            bestDist = d;
            best = y + 1;
          }
        }
      }
    }
    return best;
  }

  getBrooklynBridgeY(x) {
    const fx = clamp(x, 300, 409.99) - 300;
    const i0 = Math.floor(fx);
    const frac = fx - i0;
    return this.bridgeDeckY[i0] * (1 - frac) + this.bridgeDeckY[Math.min(i0 + 1, 109)] * frac;
  }

  _isRoadSolid(x, z, y) {
    if (!this.store || typeof this.store.get !== 'function') return true;
    const id = this.store.get(Math.round(x), Math.round(y), Math.round(z));
    return id !== 0 && id !== 1;
  }

  _buildLanes() {
    const manhattanCrossZ = this.manhattanStreets.map((s) => s.center);
    const manhattanAveX = this.manhattanAvenues.map((a) => a.center);
    const brooklynCrossZ = this.brooklynStreets.map((s) => s.center);
    const brooklynAveX = this.brooklynAvenues.map((a) => a.center);

    const makeSignals = (coords, axis, roadCenter) =>
      coords.map((pos) => ({
        pos,
        axis,
        phase: Math.abs((pos * 0.13 + roadCenter * 0.07) % 14.0),
      }));

    // 1. Manhattan Avenues (N-S, right-hand traffic)
    for (const ave of this.manhattanAvenues) {
      const xSouth = ave.center - 1.5; // right side when driving +Z (South)
      const xNorth = ave.center + 1.5; // right side when driving -Z (North)
      // Central Park skips 6th Ave (158..163) & Broadway/7th (190..195) inside z=25..223
      const zMin = ave.skipPark ? 229 : 16;
      const zMax = ave.center < 110 || ave.center > 295 ? 492 : 538;
      // Only include cross streets inside lane range
      const validZ = manhattanCrossZ.filter((z) => z > zMin + 10 && z < zMax - 10);
      const isHeroAve = ave.center >= 155 && ave.center <= 265;
      const weight = isHeroAve ? 2.0 : 1.15;

      this.lanes.push({
        id: `m-ave-${ave.center}-s`,
        axis: 'z',
        dir: 1,
        fixed: xSouth,
        min: zMin,
        max: zMax,
        isBridge: false,
        isHero: isHeroAve,
        isTimesSq: ave.center >= 155 && ave.center <= 200,
        weight,
        signals: makeSignals(validZ, 'ns', ave.center),
        vehicles: [],
      });
      this.lanes.push({
        id: `m-ave-${ave.center}-n`,
        axis: 'z',
        dir: -1,
        fixed: xNorth,
        min: zMin,
        max: zMax,
        isBridge: false,
        isHero: isHeroAve,
        isTimesSq: ave.center >= 155 && ave.center <= 200,
        weight,
        signals: makeSignals(validZ, 'ns', ave.center),
        vehicles: [],
      });
    }

    // 2. Manhattan Cross Streets (E-W, right-hand traffic)
    for (const st of this.manhattanStreets) {
      // Skip far north/south edge streets or taper slightly past Battery Park
      if (st.center < 18 || st.center > 530) continue;
      let xMin = 72;
      let xMax = 313;
      if (st.center >= 505) {
        xMin = 118;
        xMax = 266;
      }
      const is42nd = Math.abs(st.center - 290) <= 4; // Manhattanhenge!
      const isTimesSq = st.center >= 256 && st.center <= 326;
      const isHero = is42nd || isTimesSq || Math.abs(st.center - 354) <= 4 || Math.abs(st.center - 464) <= 4;
      const validX = manhattanAveX.filter((x) => x > xMin + 10 && x < xMax - 10);

      // Avoid driving across the center of Central Park on CPS (224..228) is fine, all others are south/north of park
      this.lanes.push({
        id: `m-st-${st.center}-e`,
        axis: 'x',
        dir: 1,
        fixed: st.center + 1.35, // right side when driving +X (East)
        min: xMin,
        max: xMax,
        isBridge: false,
        isHero,
        isTimesSq,
        is42nd,
        weight: is42nd ? 2.4 : isTimesSq ? 1.8 : isHero ? 1.25 : 0.75,
        signals: makeSignals(validX, 'ew', st.center),
        vehicles: [],
      });
      this.lanes.push({
        id: `m-st-${st.center}-w`,
        axis: 'x',
        dir: -1,
        fixed: st.center - 1.35, // right side when driving -X (West)
        min: xMin,
        max: xMax,
        isBridge: false,
        isHero,
        isTimesSq,
        is42nd,
        weight: is42nd ? 2.4 : isTimesSq ? 1.8 : isHero ? 1.25 : 0.75,
        signals: makeSignals(validX, 'ew', st.center),
        vehicles: [],
      });
    }

    // 3. Brooklyn Bridge Hero Lanes (centered cleanly in z=457..461 and z=467..471 asphalt lanes)
    this.lanes.push({
      id: 'bk-bridge-e',
      axis: 'x',
      dir: 1,
      fixed: 459.5,
      min: 306,
      max: 396,
      isBridge: true,
      isHero: true,
      isTimesSq: false,
      weight: 3.0,
      signals: [],
      vehicles: [],
    });
    this.lanes.push({
      id: 'bk-bridge-w',
      axis: 'x',
      dir: -1,
      fixed: 469.5,
      min: 306,
      max: 396,
      isBridge: true,
      isHero: true,
      isTimesSq: false,
      weight: 3.0,
      signals: [],
      vehicles: [],
    });

    // 4. Brooklyn Avenues (N-S)
    for (const ave of this.brooklynAvenues) {
      const zMin = 68;
      const zMax = 532;
      const validZ = brooklynCrossZ.filter((z) => z > zMin + 10 && z < zMax - 10);
      this.lanes.push({
        id: `bk-ave-${ave.center}-s`,
        axis: 'z',
        dir: 1,
        fixed: ave.center - 1.45,
        min: zMin,
        max: zMax,
        isBridge: false,
        isHero: true,
        isBrooklyn: true,
        weight: 1.4,
        signals: makeSignals(validZ, 'ns', ave.center),
        vehicles: [],
      });
      this.lanes.push({
        id: `bk-ave-${ave.center}-n`,
        axis: 'z',
        dir: -1,
        fixed: ave.center + 1.45,
        min: zMin,
        max: zMax,
        isBridge: false,
        isHero: true,
        isBrooklyn: true,
        weight: 1.4,
        signals: makeSignals(validZ, 'ns', ave.center),
        vehicles: [],
      });
    }

    // 5. Brooklyn Cross Streets (short lively corridors)
    for (const st of this.brooklynStreets) {
      if (st.center === 464 || st.center === 418) continue; // bridge approach zones
      this.lanes.push({
        id: `bk-st-${st.center}-e`,
        axis: 'x',
        dir: 1,
        fixed: st.center + 1.3,
        min: 390,
        max: 444,
        isBridge: false,
        isBrooklyn: true,
        weight: 0.45,
        signals: makeSignals(brooklynAveX, 'ew', st.center),
        vehicles: [],
      });
      this.lanes.push({
        id: `bk-st-${st.center}-w`,
        axis: 'x',
        dir: -1,
        fixed: st.center - 1.3,
        min: 390,
        max: 444,
        isBridge: false,
        isBrooklyn: true,
        weight: 0.45,
        signals: makeSignals(brooklynAveX, 'ew', st.center),
        vehicles: [],
      });
    }
  }

  _spawnRoadFleet() {
    // Desired fleet composition (plus 6 static/responding Brooklyn NYPD cruisers added separately = 160 total moving + responding road vehicles!)
    const roster = [
      ...Array(68).fill('taxi'),
      ...Array(10).fill('nypd'),
      ...Array(14).fill('bus'),
      ...Array(4).fill('fire'),
      ...Array(16).fill('truck'),
      ...Array(42).fill('sedan'),
    ];

    // Shuffle roster deterministically
    for (let i = roster.length - 1; i > 0; i--) {
      const j = Math.floor(this.rng() * (i + 1));
      const tmp = roster[i];
      roster[i] = roster[j];
      roster[j] = tmp;
    }

    // Build weighted lane picker
    const totalWeight = this.lanes.reduce((acc, l) => acc + l.weight, 0);
    const pickLane = (type) => {
      // Bias hero yellow cabs onto Times Square, 42nd St & Brooklyn Bridge!
      if (type === 'taxi' && this.rng() < 0.42) {
        const heroLanes = this.lanes.filter((l) => l.isTimesSq || l.is42nd || l.isBridge);
        if (heroLanes.length > 0) return heroLanes[Math.floor(this.rng() * heroLanes.length)];
      }
      if (type === 'bus' && this.rng() < 0.75) {
        const longLanes = this.lanes.filter((l) => l.max - l.min > 120 && !l.isBridge);
        if (longLanes.length > 0) return longLanes[Math.floor(this.rng() * longLanes.length)];
      }
      if (type === 'fire' && this.rng() < 0.8) {
        const wideLanes = this.lanes.filter((l) => l.axis === 'z' && !l.isBrooklyn);
        if (wideLanes.length > 0) return wideLanes[Math.floor(this.rng() * wideLanes.length)];
      }
      let r = this.rng() * totalWeight;
      for (const l of this.lanes) {
        r -= l.weight;
        if (r <= 0) return l;
      }
      return this.lanes[0];
    };

    // Place a guaranteed showcase cluster right on Brooklyn Bridge, 42nd St Manhattanhenge & Times Square
    const guaranteed = [
      { laneId: 'bk-bridge-e', type: 'taxi', pos: 332 },
      { laneId: 'bk-bridge-e', type: 'taxi', pos: 356 },
      { laneId: 'bk-bridge-e', type: 'sedan', pos: 378 },
      { laneId: 'bk-bridge-w', type: 'taxi', pos: 344 },
      { laneId: 'bk-bridge-w', type: 'nypd', pos: 368 },
      { laneId: 'bk-bridge-w', type: 'taxi', pos: 320 },
    ];
    for (const g of guaranteed) {
      const lane = this.lanes.find((l) => l.id === g.laneId);
      if (lane) {
        this._addVehicleToLane(lane, g.type, g.pos);
        const idx = roster.indexOf(g.type);
        if (idx !== -1) roster.splice(idx, 1);
      }
    }

    // Place remaining vehicles with clean spacing so zero spawn overlaps
    for (const type of roster) {
      let placed = false;
      for (let attempt = 0; attempt < 24 && !placed; attempt++) {
        const lane = pickLane(type);
        const len = this._getVehicleLength(type);
        const span = lane.max - lane.min;
        if (span < len * 2.5) continue;
        const pos = lane.min + len + this.rng() * (span - len * 2);
        const minGap = len + 6.5;
        const collides = lane.vehicles.some((v) => Math.abs(v.pos - pos) < minGap);
        if (!collides) {
          this._addVehicleToLane(lane, type, pos);
          placed = true;
        }
      }
    }
  }

  _getVehicleLength(type) {
    switch (type) {
      case 'bus': return 9.2;
      case 'fire': return 7.6;
      case 'truck': return 6.2;
      case 'nypd': return 4.1;
      case 'taxi': return 3.9;
      default: return 3.8 + (this.rng() < 0.35 ? 0.6 : 0);
    }
  }

  _addVehicleToLane(lane, type, pos) {
    const length = this._getVehicleLength(type);
    const maxSpeed =
      type === 'bus' ? 6.2 + this.rng() * 1.4 :
      type === 'truck' ? 6.8 + this.rng() * 1.8 :
      type === 'fire' ? 9.5 + this.rng() * 2.0 :
      type === 'nypd' ? 9.2 + this.rng() * 2.4 :
      type === 'taxi' ? 8.2 + this.rng() * 2.6 :
      7.4 + this.rng() * 3.2;

    const variant =
      type === 'sedan' ? {
        color: SEDAN_PALETTE[Math.floor(this.rng() * SEDAN_PALETTE.length)],
        suv: this.rng() < 0.38,
        sport: this.rng() < 0.25,
      } : type === 'truck' ? {
        livery: DELIVERY_LIVERIES[Math.floor(this.rng() * DELIVERY_LIVERIES.length)],
      } : {};

    const v = {
      type,
      lane,
      pos,
      speed: maxSpeed * (0.7 + this.rng() * 0.3),
      maxSpeed,
      length,
      braking: false,
      sirenPhase: this.rng() * 4.0,
      hasHeadlightLight: (type === 'taxi' || type === 'bus' || type === 'fire') && (lane.isTimesSq || lane.is42nd || lane.isBridge) && this.rng() < 0.25,
      x: 0,
      y: ROAD_TOP_Y,
      z: 0,
      yaw: 0,
      variant,
    };
    this._syncVehicleTransform(v);
    lane.vehicles.push(v);
    this.vehicles.push(v);
  }

  _syncVehicleTransform(v) {
    const lane = v.lane;
    if (lane.axis === 'z') {
      v.x = lane.fixed;
      v.z = v.pos;
      v.y = ROAD_TOP_Y;
      v.yaw = lane.dir > 0 ? YAW_SOUTH : YAW_NORTH;
    } else {
      v.x = v.pos;
      v.z = lane.fixed;
      v.y = lane.isBridge ? this.getBrooklynBridgeY(v.pos) : ROAD_TOP_Y;
      v.yaw = lane.dir > 0 ? YAW_EAST : YAW_WEST;
    }
  }

  /**
   * 6 NYPD cruisers actively pulled up & responding right outside BROOKLYN_MUGGING_SPOTS!
   * Alternating red/blue sirens push real dynamic point lights onto cobblestones & brick walls.
   */
  _spawnBrooklynResponders() {
    const fallbackSpots = [
      { x: 406, z: 338 },
      { x: 406, z: 372 },
      { x: 404, z: 438 },
      { x: 426, z: 484 },
      { x: 408, z: 512 },
      { x: 408, z: 298 },
    ];
    const spots = BROOKLYN_MUGGING_SPOTS?.length ? BROOKLYN_MUGGING_SPOTS : fallbackSpots;

    for (let i = 0; i < Math.min(6, spots.length); i++) {
      const spot = spots[i];
      // Place each responding cruiser cleanly on the nearest Brooklyn avenue curb facing the alley entrance!
      // Keep well clear of elevated trestle support pillars (x=418, 423 every z % 14 === 0).
      const onElAve = spot.x > 416;
      const nearAve = onElAve ? 421.0 : 393.0;
      const curbOffset = onElAve ? (spot.x > nearAve ? 0.55 : -0.55) : (spot.x > nearAve ? 1.3 : -1.3);
      const px = nearAve + curbOffset;
      let pz = clamp(spot.z + (i % 2 === 0 ? 4.2 : -4.2), 70, 535);
      if (onElAve && Math.abs(Math.round(pz) % 14) <= 1) {
        pz += 3.5;
      }
      // Dramatic angled pull-up facing toward the mugging alley
      const angleToSpot = Math.atan2(spot.x - px, spot.z - pz);

      this.responseUnits.push({
        type: 'nypd',
        x: px,
        y: ROAD_TOP_Y,
        z: pz,
        yaw: onElAve ? angleToSpot * 0.45 : angleToSpot * 0.55,
        spotX: spot.x,
        spotZ: spot.z,
        sirenPhase: i * 0.19,
        baseX: px,
        baseZ: pz,
        braking: true,
        isResponder: true,
      });
    }
  }

  _spawnParkedCars() {
    const parkedTargets = [];
    // Manhattan cross-street curbs (away from major intersections)
    for (const st of this.manhattanStreets) {
      if (st.center < 220 || st.center > 515) continue;
      if (Math.abs(st.center - 290) <= 4) continue; // keep 42nd St Manhattanhenge wide open!
      const blocks = [
        [78, 91], [106, 118], [134, 150], [169, 184], [202, 248], [267, 281], [296, 308],
      ];
      for (const [bx0, bx1] of blocks) {
        if (this.rng() < 0.34) {
          parkedTargets.push({
            x: bx0 + 3 + this.rng() * Math.max(1, bx1 - bx0 - 6),
            z: st.center + (this.rng() < 0.5 ? 2.15 : -2.15),
            yaw: this.rng() < 0.5 ? YAW_EAST : YAW_WEST,
          });
        }
      }
    }
    // Brooklyn brownstone curb spots
    for (const st of this.brooklynStreets) {
      if (st.center === 464 || st.center === 418) continue;
      if (this.rng() < 0.65) {
        parkedTargets.push({
          x: 400 + this.rng() * 14,
          z: st.center + (this.rng() < 0.5 ? 1.9 : -1.9),
          yaw: this.rng() < 0.5 ? YAW_EAST : YAW_WEST,
        });
      }
    }

    // Limit to 26 crisp parked vehicles
    for (let i = 0; i < Math.min(26, parkedTargets.length); i++) {
      const p = parkedTargets[i];
      const isTaxi = this.rng() < 0.22;
      this.parkedCars.push({
        type: isTaxi ? 'taxi' : 'sedan',
        x: p.x,
        y: ROAD_TOP_Y,
        z: p.z,
        yaw: p.yaw,
        braking: false,
        variant: {
          color: SEDAN_PALETTE[Math.floor(this.rng() * SEDAN_PALETTE.length)],
          suv: this.rng() < 0.32,
          sport: this.rng() < 0.2,
        },
      });
    }
  }

  _spawnHotDogCarts() {
    const spots = [
      [254.0, 222.5, YAW_NORTH], // Central Park SE / Plaza entrance
      [129.5, 190.0, YAW_WEST],  // CPW / Dakota
      [193.0, 222.5, YAW_NORTH], // Central Park South center
      [254.0, 140.0, YAW_EAST],  // Museum Mile / Met steps
      [165.0, 286.0, YAW_SOUTH], // Times Square north
      [187.5, 294.5, YAW_WEST],  // Times Square center
      [198.0, 325.5, YAW_EAST],  // Empire State corner
      [254.0, 294.5, YAW_EAST],  // Grand Central corner
      [172.0, 526.0, YAW_SOUTH], // Battery Park promenade
      [212.0, 528.0, YAW_SOUTH], // Battery Park East
      [388.5, 456.0, YAW_EAST],  // Brooklyn Bridge Park / DUMBO
      [397.5, 326.0, YAW_EAST],  // Brooklyn Heights
    ];

    for (let i = 0; i < spots.length; i++) {
      const [x, z, yaw] = spots[i];
      this.hotDogCarts.push({
        x,
        y: SIDEWALK_TOP_Y,
        z,
        yaw,
        umbrella: CART_UMBRELLAS[i % CART_UMBRELLAS.length],
        bobPhase: i * 1.1,
      });
    }
  }

  _spawnSubwayTrains() {
    // 1. Manhattan Bridge lower deck train (z = 418.5, x = 310..396, rails top y = 24.0!)
    this.trains.push({
      id: 'manhattan-bridge-subway',
      axis: 'x',
      dir: 1,
      fixed: 418.5,
      y: this.manhattanBridgeDeckY,
      min: 308,
      max: 398,
      pos: 348,
      speed: 13.5,
      cars: 5,
      carLength: 7.4,
      carGap: 0.75,
      stripe: [0.06, 0.42, 0.82], // classic MTA blue bullet stripe
      lineColor: [0.96, 0.62, 0.08], // B/D/Q/N orange/gold sign
    });

    // 2. Brooklyn Elevated Trestle (rails at x=419 & 422, centerline x=421.0, top y=24.0!)
    // Space 2 gleaming 5-car trains 210 blocks apart on the same direction so they NEVER collide!
    this.trains.push({
      id: 'brooklyn-el-a',
      axis: 'z',
      dir: 1,
      fixed: 421.0,
      y: this.brooklynElDeckY,
      min: 118,
      max: 542,
      pos: 265,
      speed: 14.5,
      cars: 5,
      carLength: 7.6,
      carGap: 0.75,
      stripe: [0.88, 0.18, 0.16], // red/silver line
      lineColor: [0.96, 0.24, 0.22],
    });
    this.trains.push({
      id: 'brooklyn-el-b',
      axis: 'z',
      dir: 1,
      fixed: 421.0,
      y: this.brooklynElDeckY,
      min: 118,
      max: 542,
      pos: 475,
      speed: 14.5,
      cars: 5,
      carLength: 7.6,
      carGap: 0.75,
      stripe: [0.12, 0.62, 0.30], // green express stripe
      lineColor: [0.18, 0.82, 0.36],
    });
  }

  _spawnWatercraft() {
    // 1. Two iconic Orange Staten Island Ferries cruising between Battery Park & Liberty Island!
    this.boats.push({
      kind: 'si-ferry',
      x: 112,
      z: 554,
      x0: 56,
      z0: 536,
      x1: 162,
      z1: 562,
      t: 0.38,
      dir: 1,
      speed: 0.032,
      yaw: YAW_EAST,
      bobPhase: 0.2,
    });
    this.boats.push({
      kind: 'si-ferry',
      x: 196,
      z: 562,
      x0: 56,
      z0: 558,
      x1: 230,
      z1: 564,
      t: 0.72,
      dir: -1,
      speed: 0.026,
      yaw: YAW_WEST,
      bobPhase: 2.1,
    });

    // 2. Four NYC East River Ferries passing beneath Brooklyn, Manhattan & Queensboro Bridges!
    const erFerries = [
      { x: 344, zMin: 56, zMax: 538, pos: 488, dir: -1, speed: 6.8, phase: 0.4 },
      { x: 358, zMin: 56, zMax: 538, pos: 350, dir: 1, speed: 7.2, phase: 1.8 },
      { x: 348, zMin: 56, zMax: 538, pos: 185, dir: 1, speed: 6.5, phase: 3.1 },
      { x: 364, zMin: 56, zMax: 538, pos: 432, dir: -1, speed: 6.2, phase: 4.5 },
    ];
    for (const f of erFerries) {
      this.boats.push({
        kind: 'er-ferry',
        x: f.x,
        z: f.pos,
        zMin: f.zMin,
        zMax: f.zMax,
        dir: f.dir,
        speed: f.speed,
        yaw: f.dir > 0 ? YAW_SOUTH : YAW_NORTH,
        bobPhase: f.phase,
      });
    }

    // 3. Three red-and-black Harbor Tugboats
    const tugs = [
      { x: 38, zMin: 40, zMax: 495, pos: 290, dir: 1, speed: 4.2, phase: 0.9 },
      { x: 352, zMin: 90, zMax: 530, pos: 506, dir: -1, speed: 4.6, phase: 2.6 },
      { x: 26, zMin: 60, zMax: 505, pos: 440, dir: 1, speed: 3.9, phase: 4.0 },
    ];
    for (const tb of tugs) {
      this.boats.push({
        kind: 'tug',
        x: tb.x,
        z: tb.pos,
        zMin: tb.zMin,
        zMax: tb.zMax,
        dir: tb.dir,
        speed: tb.speed,
        yaw: tb.dir > 0 ? YAW_SOUTH : YAW_NORTH,
        bobPhase: tb.phase,
      });
    }

    // 4. Four graceful Sailboats gliding along the Hudson River & NY Harbor
    const sails = [
      { x: 18, zMin: 40, zMax: 495, pos: 180, dir: 1, speed: 3.5, phase: 0.5, accent: [0.96, 0.95, 0.90] },
      { x: 46, zMin: 40, zMax: 485, pos: 375, dir: -1, speed: 3.8, phase: 1.7, accent: [0.98, 0.90, 0.72] },
      { x: 14, zMin: 120, zMax: 545, pos: 492, dir: -1, speed: 3.4, phase: 3.3, accent: [0.92, 0.94, 0.98] },
      { x: 340, zMin: 60, zMax: 530, pos: 242, dir: -1, speed: 3.6, phase: 5.0, accent: [0.98, 0.92, 0.80] },
    ];
    for (const s of sails) {
      this.boats.push({
        kind: 'sailboat',
        x: s.x,
        z: s.pos,
        zMin: s.zMin,
        zMax: s.zMax,
        dir: s.dir,
        speed: s.speed,
        yaw: s.dir > 0 ? YAW_SOUTH : YAW_NORTH,
        bobPhase: s.phase,
        accent: s.accent,
      });
    }

    // 5. Five Wooden Rowboats drifting lazily on Central Park's Lake (clearing islets & Bow Bridge!)
    const rowboats = [
      { cx: 174, cz: 163, rx: 5.5, rz: 2.8, spd: 0.22, ph: 0.0 },
      { cx: 179, cz: 162, rx: 4.0, rz: 2.2, spd: -0.19, ph: 1.4 },
      { cx: 207, cz: 162, rx: 5.8, rz: 2.9, spd: 0.24, ph: 2.8 },
      { cx: 213, cz: 163, rx: 4.8, rz: 2.4, spd: -0.21, ph: 4.1 },
      { cx: 204, cz: 166, rx: 3.6, rz: 1.8, spd: 0.17, ph: 5.3 },
    ];
    for (const rb of rowboats) {
      this.boats.push({
        kind: 'rowboat',
        ...rb,
        x: rb.cx + rb.rx,
        z: rb.cz,
        yaw: 0,
        bobPhase: rb.ph,
      });
    }
  }

  update(dt, time, dynamicLightsOut) {
    this.time = time;
    const step = Math.min(dt, 0.05);

    // 1. Update lane-based road vehicles with right-hand traffic signals & car-following spacing
    for (const lane of this.lanes) {
      const list = lane.vehicles;
      if (list.length === 0) continue;

      // Sort front-to-back along lane direction for deterministic gap tracking
      list.sort((a, b) => (lane.dir > 0 ? b.pos - a.pos : a.pos - b.pos));

      for (let i = 0; i < list.length; i++) {
        const v = list[i];
        let targetSpeed = v.maxSpeed;
        let stopRequested = false;

        // Check car ahead in same lane
        const ahead = i === 0 ? list[list.length - 1] : list[i - 1];
        if (ahead && ahead !== v) {
          let dist = (ahead.pos - v.pos) * lane.dir;
          if (dist < 0) dist += lane.max - lane.min;
          const safeGap = (v.length + ahead.length) * 0.5 + 3.2;
          if (dist < safeGap + 6.0) {
            const factor = clamp((dist - safeGap) / 6.0, 0, 1);
            targetSpeed = Math.min(targetSpeed, ahead.speed * 0.9 + factor * v.maxSpeed * 0.35);
            if (dist <= safeGap + 0.8) {
              targetSpeed = 0;
              stopRequested = true;
            }
          }
        }

        // Check approaching red traffic lights
        if (!lane.isBridge && lane.signals.length > 0) {
          const stopDistFront = v.length * 0.5 + 2.8;
          for (let s = 0; s < lane.signals.length; s++) {
            const sig = lane.signals[s];
            const aheadDist = (sig.pos - v.pos) * lane.dir;
            if (aheadDist > stopDistFront - 0.5 && aheadDist < stopDistFront + 9.5) {
              if (isSignalRed(time, sig.phase, sig.axis)) {
                const remain = aheadDist - stopDistFront;
                if (remain <= 0.8) {
                  targetSpeed = 0;
                  stopRequested = true;
                } else {
                  const brakeCap = remain * 1.15;
                  if (brakeCap < targetSpeed) {
                    targetSpeed = brakeCap;
                    stopRequested = true;
                  }
                }
                break;
              }
            }
          }
        }

        // Smooth acceleration / braking
        const accel = targetSpeed < v.speed ? 14.0 : 6.5;
        if (v.speed < targetSpeed) {
          v.speed = Math.min(targetSpeed, v.speed + accel * step);
        } else {
          v.speed = Math.max(targetSpeed, v.speed - accel * step);
        }
        v.braking = stopRequested || v.speed < 1.2;

        // Advance and smoothly wrap/loop
        v.pos += lane.dir * v.speed * step;
        if (lane.dir > 0 && v.pos > lane.max) {
          v.pos = lane.min + (v.pos - lane.max);
        } else if (lane.dir < 0 && v.pos < lane.min) {
          v.pos = lane.max - (lane.min - v.pos);
        }
        this._syncVehicleTransform(v);
      }
    }

    // 2. Subtle pulsing rock on responding Brooklyn NYPD cruisers
    for (let i = 0; i < this.responseUnits.length; i++) {
      const u = this.responseUnits[i];
      u.x = u.baseX;
      u.z = u.baseZ;
      u.y = ROAD_TOP_Y;
    }

    // 3. Update elevated & bridge MTA subway trains
    for (const tr of this.trains) {
      tr.pos += tr.dir * tr.speed * step;
      if (tr.dir > 0 && tr.pos > tr.max) {
        tr.pos = tr.min - tr.cars * (tr.carLength + tr.carGap) * 0.5;
      } else if (tr.dir < 0 && tr.pos < tr.min) {
        tr.pos = tr.max + tr.cars * (tr.carLength + tr.carGap) * 0.5;
      }
    }

    // 4. Update watercraft
    for (const b of this.boats) {
      if (b.kind === 'si-ferry') {
        b.t += b.dir * b.speed * step;
        if (b.t >= 1) { b.t = 1; b.dir = -1; }
        if (b.t <= 0) { b.t = 0; b.dir = 1; }
        // Smooth ease near docks
        const et = b.t * b.t * (3 - 2 * b.t);
        const nx = b.x0 + (b.x1 - b.x0) * et;
        const nz = b.z0 + (b.z1 - b.z0) * et;
        const dx = (b.x1 - b.x0) * b.dir;
        const dz = (b.z1 - b.z0) * b.dir;
        b.x = nx;
        b.z = nz;
        b.yaw = Math.atan2(dx, dz);
      } else if (b.kind === 'rowboat') {
        const ang = time * b.spd + b.ph;
        const nx = b.cx + Math.cos(ang) * b.rx;
        const nz = b.cz + Math.sin(ang) * b.rz;
        const tx = -Math.sin(ang) * b.rx * b.spd;
        const tz = Math.cos(ang) * b.rz * b.spd;
        b.x = nx;
        b.z = nz;
        b.yaw = Math.atan2(tx, tz);
      } else {
        b.z += b.dir * b.speed * step;
        if (b.dir > 0 && b.z > b.zMax) b.z = b.zMin;
        if (b.dir < 0 && b.z < b.zMin) b.z = b.zMax;
        b.yaw = b.dir > 0 ? YAW_SOUTH : YAW_NORTH;
      }
    }

    // 5. Push dynamic red/blue police siren lights & hero vehicle headlights
    if (Array.isArray(dynamicLightsOut)) {
      this._pushDynamicLights(time, dynamicLightsOut);
    }
  }

  _pushDynamicLights(time, out) {
    // All 6 Brooklyn mugging response cruisers splash alternating REAL red & blue light!
    for (let i = 0; i < this.responseUnits.length; i++) {
      const u = this.responseUnits[i];
      const flashRed = Math.floor((time + u.sirenPhase) / 0.22) % 2 === 0;
      // Red strobe
      out.push({
        x: u.x - 0.55,
        y: u.y + 2.35,
        z: u.z,
        r: 1.0,
        g: 0.08,
        b: 0.06,
        intensity: flashRed ? 5.8 : 0.6,
        radius: flashRed ? 19.0 : 8.0,
        flicker: 0,
        police: true,
      });
      // Blue strobe
      out.push({
        x: u.x + 0.55,
        y: u.y + 2.35,
        z: u.z,
        r: 0.08,
        g: 0.34,
        b: 1.0,
        intensity: flashRed ? 0.6 : 5.8,
        radius: flashRed ? 8.0 : 19.0,
        flicker: 0,
        police: true,
      });
    }

    // Moving patrol NYPD cruisers (first 3) push alternating red/blue lights too
    let patrolLights = 0;
    for (let i = 0; i < this.vehicles.length && patrolLights < 3; i++) {
      const v = this.vehicles[i];
      if (v.type !== 'nypd') continue;
      patrolLights++;
      const flashRed = Math.floor((time + v.sirenPhase) / 0.22) % 2 === 0;
      out.push({
        x: v.x,
        y: v.y + 2.25,
        z: v.z,
        r: flashRed ? 1.0 : 0.08,
        g: flashRed ? 0.1 : 0.35,
        b: flashRed ? 0.08 : 1.0,
        intensity: 4.5,
        radius: 15.0,
        flicker: 0,
        police: true,
      });
    }

    // Subtle warm headlight bounce for a handful of hero vehicles on 42nd St / Brooklyn Bridge
    let heroHeadlights = 0;
    for (let i = 0; i < this.vehicles.length && heroHeadlights < 5; i++) {
      const v = this.vehicles[i];
      if (!v.hasHeadlightLight) continue;
      heroHeadlights++;
      const fwdX = Math.sin(v.yaw);
      const fwdZ = Math.cos(v.yaw);
      out.push({
        x: v.x + fwdX * (v.length * 0.5 + 1.6),
        y: v.y + 0.9,
        z: v.z + fwdZ * (v.length * 0.5 + 1.6),
        r: 1.0,
        g: 0.90,
        b: 0.68,
        intensity: 2.2,
        radius: 11.0,
        flicker: 0,
        police: false,
      });
    }
  }

  render(batch) {
    const time = this.time;

    // 1. Moving NYC road fleet
    for (let i = 0; i < this.vehicles.length; i++) {
      this._renderVehicle(batch, this.vehicles[i], time);
    }

    // 2. Responding Brooklyn NYPD cruisers (flashing intensely right beside mugging alleys!)
    for (let i = 0; i < this.responseUnits.length; i++) {
      this._renderNYPD(batch, this.responseUnits[i], time, true);
    }

    // 3. Parked cars along curbs
    for (let i = 0; i < this.parkedCars.length; i++) {
      this._renderVehicle(batch, this.parkedCars[i], time, true);
    }

    // 4. Sidewalk NYC hot-dog carts with striped umbrellas
    for (let i = 0; i < this.hotDogCarts.length; i++) {
      this._renderHotDogCart(batch, this.hotDogCarts[i]);
    }

    // 5. Elevated & Brooklyn/Manhattan Bridge MTA subway trains
    for (let i = 0; i < this.trains.length; i++) {
      this._renderTrain(batch, this.trains[i]);
    }

    // 6. Ferries, tugboats, sailboats & Central Park rowboats
    for (let i = 0; i < this.boats.length; i++) {
      this._renderBoat(batch, this.boats[i], time);
    }
  }

  /** Convenience wrapper matching alternate contract signature. */
  updateAndRender(dt, time, batch, dynamicLightsOut) {
    this.update(dt, time, dynamicLightsOut);
    this.render(batch);
  }

  _renderVehicle(batch, v, time, parked = false) {
    switch (v.type) {
      case 'taxi': this._renderTaxi(batch, v, parked); break;
      case 'nypd': this._renderNYPD(batch, v, time, false); break;
      case 'bus': this._renderBus(batch, v); break;
      case 'fire': this._renderFireTruck(batch, v, time); break;
      case 'truck': this._renderBoxTruck(batch, v); break;
      default: this._renderSedan(batch, v, parked); break;
    }
  }

  _renderWheels4(batch, x, y, z, c, s, yaw, halfW, halfL, r = 0.22) {
    const sy = r * 2;
    const sz = r * 2.1;
    const sx = 0.28;
    addLocal(batch, x, y, z, c, s, yaw, -halfW, r, halfL, sx, sy, sz, 0.08, 0.08, 0.09, 0, 0.88);
    addLocal(batch, x, y, z, c, s, yaw,  halfW, r, halfL, sx, sy, sz, 0.08, 0.08, 0.09, 0, 0.88);
    addLocal(batch, x, y, z, c, s, yaw, -halfW, r, -halfL, sx, sy, sz, 0.08, 0.08, 0.09, 0, 0.88);
    addLocal(batch, x, y, z, c, s, yaw,  halfW, r, -halfL, sx, sy, sz, 0.08, 0.08, 0.09, 0, 0.88);
  }

  _renderTaxi(batch, v, parked) {
    const { x, y, z, yaw } = v;
    const c = Math.cos(yaw), s = Math.sin(yaw);
    const tailEm = v.braking ? 4.2 : parked ? 0.6 : 2.2;
    const headEm = parked ? 0.4 : 2.6;

    // 4 tires seated exactly at y = 14.0 (center y + 0.22, height 0.44)
    this._renderWheels4(batch, x, y, z, c, s, yaw, 0.86, 1.18, 0.22);

    // Lower yellow body chassis
    addLocal(batch, x, y, z, c, s, yaw, 0, 0.66, 0, 1.76, 0.62, 3.85, 0.98, 0.78, 0.08, 0, 0.30);
    // Iconic black-and-white checkered trim strips along both sides
    addLocal(batch, x, y, z, c, s, yaw, -0.89, 0.72, 0.0, 0.04, 0.14, 2.35, 0.08, 0.08, 0.09, 0, 0.50);
    addLocal(batch, x, y, z, c, s, yaw,  0.89, 0.72, 0.0, 0.04, 0.14, 2.35, 0.08, 0.08, 0.09, 0, 0.50);
    addLocal(batch, x, y, z, c, s, yaw, -0.90, 0.72, -0.35, 0.03, 0.14, 0.42, 0.94, 0.94, 0.92, 0, 0.45);
    addLocal(batch, x, y, z, c, s, yaw,  0.90, 0.72,  0.35, 0.03, 0.14, 0.42, 0.94, 0.94, 0.92, 0, 0.45);

    // Tinted glass greenhouse
    addLocal(batch, x, y, z, c, s, yaw, 0, 1.19, -0.14, 1.56, 0.50, 2.15, 0.12, 0.16, 0.20, 0, 0.15);
    // Yellow roof
    addLocal(batch, x, y, z, c, s, yaw, 0, 1.50, -0.14, 1.54, 0.14, 1.98, 0.99, 0.80, 0.10, 0, 0.28);
    // Glowing warm roof taxi sign!
    addLocal(batch, x, y, z, c, s, yaw, 0, 1.72, -0.02, 0.68, 0.28, 0.34, 1.0, 0.84, 0.32, parked ? 0.8 : 2.8, 0.25);

    // Headlights (warm blazing white)
    addLocal(batch, x, y, z, c, s, yaw, -0.58, 0.66, 1.95, 0.34, 0.18, 0.08, 1.0, 0.95, 0.78, headEm, 0.1);
    addLocal(batch, x, y, z, c, s, yaw,  0.58, 0.66, 1.95, 0.34, 0.18, 0.08, 1.0, 0.95, 0.78, headEm, 0.1);
    // Taillights (glowing ruby, brighter on brake!)
    addLocal(batch, x, y, z, c, s, yaw, -0.58, 0.68, -1.95, 0.38, 0.18, 0.08, 1.0, 0.10, 0.08, tailEm, 0.1);
    addLocal(batch, x, y, z, c, s, yaw,  0.58, 0.68, -1.95, 0.38, 0.18, 0.08, 1.0, 0.10, 0.08, tailEm, 0.1);
  }

  _renderNYPD(batch, v, time, isResponder) {
    const { x, y, z, yaw } = v;
    const c = Math.cos(yaw), s = Math.sin(yaw);
    const flashRed = Math.floor((time + (v.sirenPhase || 0)) / 0.22) % 2 === 0;
    const redEm = flashRed ? (isResponder ? 5.8 : 4.6) : 0.25;
    const blueEm = flashRed ? 0.25 : (isResponder ? 5.8 : 4.6);

    this._renderWheels4(batch, x, y, z, c, s, yaw, 0.88, 1.24, 0.22);

    // Classic crisp NYPD white chassis + iconic royal blue side stripe
    addLocal(batch, x, y, z, c, s, yaw, 0, 0.66, 0, 1.80, 0.64, 4.05, 0.92, 0.93, 0.94, 0, 0.28);
    addLocal(batch, x, y, z, c, s, yaw, -0.91, 0.68, 0, 0.04, 0.26, 3.65, 0.08, 0.26, 0.68, 0, 0.35);
    addLocal(batch, x, y, z, c, s, yaw,  0.91, 0.68, 0, 0.04, 0.26, 3.65, 0.08, 0.26, 0.68, 0, 0.35);
    // Push bumper
    addLocal(batch, x, y, z, c, s, yaw, 0, 0.56, 2.08, 1.38, 0.38, 0.16, 0.10, 0.11, 0.13, 0, 0.45);

    // Dark cabin glass & white roof
    addLocal(batch, x, y, z, c, s, yaw, 0, 1.20, -0.14, 1.58, 0.50, 2.18, 0.11, 0.14, 0.19, 0, 0.14);
    addLocal(batch, x, y, z, c, s, yaw, 0, 1.52, -0.14, 1.56, 0.14, 2.02, 0.93, 0.94, 0.95, 0, 0.26);

    // Alternating flashing RED & BLUE roof lightbar!
    addLocal(batch, x, y, z, c, s, yaw, 0, 1.66, 0.08, 1.24, 0.10, 0.26, 0.15, 0.15, 0.18, 0, 0.4);
    addLocal(batch, x, y, z, c, s, yaw, -0.36, 1.72, 0.08, 0.52, 0.18, 0.32, 1.0, 0.10, 0.08, redEm, 0.1);
    addLocal(batch, x, y, z, c, s, yaw,  0.36, 1.72, 0.08, 0.52, 0.18, 0.32, 0.08, 0.38, 1.0, blueEm, 0.1);

    // Blazing headlights & ruby taillights
    addLocal(batch, x, y, z, c, s, yaw, -0.60, 0.66, 2.05, 0.34, 0.18, 0.08, 1.0, 0.96, 0.84, 3.0, 0.1);
    addLocal(batch, x, y, z, c, s, yaw,  0.60, 0.66, 2.05, 0.34, 0.18, 0.08, 1.0, 0.96, 0.84, 3.0, 0.1);
    addLocal(batch, x, y, z, c, s, yaw, -0.60, 0.68, -2.04, 0.38, 0.18, 0.08, 1.0, 0.10, 0.08, 2.8, 0.1);
    addLocal(batch, x, y, z, c, s, yaw,  0.60, 0.68, -2.04, 0.38, 0.18, 0.08, 1.0, 0.10, 0.08, 2.8, 0.1);
  }

  _renderBus(batch, v) {
    const { x, y, z, yaw } = v;
    const c = Math.cos(yaw), s = Math.sin(yaw);
    const tailEm = v.braking ? 4.4 : 2.2;

    // 6 heavy tires
    for (const lz of [-3.1, -1.6, 2.9]) {
      addLocal(batch, x, y, z, c, s, yaw, -1.04, 0.32, lz, 0.32, 0.64, 0.68, 0.07, 0.07, 0.08, 0, 0.9);
      addLocal(batch, x, y, z, c, s, yaw,  1.04, 0.32, lz, 0.32, 0.64, 0.68, 0.07, 0.07, 0.08, 0, 0.9);
    }

    // MTA Blue lower skirt & Crisp White upper body
    addLocal(batch, x, y, z, c, s, yaw, 0, 0.98, 0, 2.18, 1.06, 9.0, 0.08, 0.34, 0.72, 0, 0.35);
    addLocal(batch, x, y, z, c, s, yaw, 0, 2.10, 0, 2.20, 1.24, 9.05, 0.91, 0.92, 0.93, 0, 0.30);
    // Warm glowing interior passenger window strip
    addLocal(batch, x, y, z, c, s, yaw, 0, 2.02, -0.22, 2.24, 0.68, 7.6, 0.96, 0.84, 0.56, 1.25, 0.18);
    // Roof AC pods
    addLocal(batch, x, y, z, c, s, yaw, 0, 2.86, 1.5, 1.48, 0.32, 1.8, 0.78, 0.80, 0.82, 0, 0.5);
    addLocal(batch, x, y, z, c, s, yaw, 0, 2.86, -1.8, 1.48, 0.32, 1.8, 0.78, 0.80, 0.82, 0, 0.5);
    // Front windshield & glowing amber destination marquee
    addLocal(batch, x, y, z, c, s, yaw, 0, 1.86, 4.54, 1.98, 0.92, 0.08, 0.10, 0.14, 0.18, 0, 0.12);
    addLocal(batch, x, y, z, c, s, yaw, 0, 2.50, 4.55, 1.38, 0.24, 0.08, 1.0, 0.72, 0.14, 2.6, 0.15);

    // Headlights & taillights
    addLocal(batch, x, y, z, c, s, yaw, -0.78, 0.78, 4.53, 0.38, 0.20, 0.08, 1.0, 0.95, 0.78, 2.8, 0.1);
    addLocal(batch, x, y, z, c, s, yaw,  0.78, 0.78, 4.53, 0.38, 0.20, 0.08, 1.0, 0.95, 0.78, 2.8, 0.1);
    addLocal(batch, x, y, z, c, s, yaw, -0.78, 0.88, -4.53, 0.42, 0.26, 0.08, 1.0, 0.10, 0.08, tailEm, 0.1);
    addLocal(batch, x, y, z, c, s, yaw,  0.78, 0.88, -4.53, 0.42, 0.26, 0.08, 1.0, 0.10, 0.08, tailEm, 0.1);
  }

  _renderFireTruck(batch, v, time) {
    const { x, y, z, yaw } = v;
    const c = Math.cos(yaw), s = Math.sin(yaw);
    const flash = Math.floor((time + (v.sirenPhase || 0)) / 0.20) % 2 === 0;

    for (const lz of [-2.4, -1.1, 2.2]) {
      addLocal(batch, x, y, z, c, s, yaw, -1.04, 0.34, lz, 0.32, 0.68, 0.72, 0.07, 0.07, 0.08, 0, 0.9);
      addLocal(batch, x, y, z, c, s, yaw,  1.04, 0.34, lz, 0.32, 0.68, 0.72, 0.07, 0.07, 0.08, 0, 0.9);
    }
    // Blazing FDNY red body + white stripe
    addLocal(batch, x, y, z, c, s, yaw, 0, 1.24, -0.6, 2.16, 1.48, 5.6, 0.84, 0.08, 0.08, 0, 0.28);
    addLocal(batch, x, y, z, c, s, yaw, 0, 1.18, -0.6, 2.20, 0.24, 5.62, 0.95, 0.95, 0.95, 0, 0.3);
    // Cab
    addLocal(batch, x, y, z, c, s, yaw, 0, 1.42, 2.65, 2.14, 1.84, 2.05, 0.86, 0.09, 0.09, 0, 0.26);
    addLocal(batch, x, y, z, c, s, yaw, 0, 1.82, 3.68, 1.92, 0.68, 0.08, 0.10, 0.14, 0.18, 0, 0.12);
    // Chrome ladder rack
    addLocal(batch, x, y, z, c, s, yaw, 0, 2.16, -0.45, 0.92, 0.36, 5.8, 0.80, 0.83, 0.86, 0, 0.22);
    // Emergency strobe bar
    addLocal(batch, x, y, z, c, s, yaw, -0.52, 2.48, 2.85, 0.56, 0.22, 0.34, 1.0, 0.08, 0.08, flash ? 4.8 : 0.4, 0.1);
    addLocal(batch, x, y, z, c, s, yaw,  0.52, 2.48, 2.85, 0.56, 0.22, 0.34, 1.0, 0.96, 0.92, flash ? 0.4 : 4.2, 0.1);
    // Headlights & taillights
    addLocal(batch, x, y, z, c, s, yaw, -0.78, 0.78, 3.70, 0.36, 0.20, 0.08, 1.0, 0.95, 0.80, 3.0, 0.1);
    addLocal(batch, x, y, z, c, s, yaw,  0.78, 0.78, 3.70, 0.36, 0.20, 0.08, 1.0, 0.95, 0.80, 3.0, 0.1);
    addLocal(batch, x, y, z, c, s, yaw, -0.78, 0.88, -3.42, 0.40, 0.24, 0.08, 1.0, 0.10, 0.08, 2.8, 0.1);
    addLocal(batch, x, y, z, c, s, yaw,  0.78, 0.88, -3.42, 0.40, 0.24, 0.08, 1.0, 0.10, 0.08, 2.8, 0.1);
  }

  _renderBoxTruck(batch, v) {
    const { x, y, z, yaw } = v;
    const c = Math.cos(yaw), s = Math.sin(yaw);
    const liv = v.variant.livery || DELIVERY_LIVERIES[0];
    const tailEm = v.braking ? 4.2 : 2.1;

    this._renderWheels4(batch, x, y, z, c, s, yaw, 0.96, 1.92, 0.28);

    // Cargo box
    addLocal(batch, x, y, z, c, s, yaw, 0, 1.68, -0.75, 2.08, 2.26, 4.45, liv.body[0], liv.body[1], liv.body[2], 0, 0.42);
    // Side brand stripe
    addLocal(batch, x, y, z, c, s, yaw, 0, 1.72, -0.75, 2.12, 0.42, 3.6, liv.stripe[0], liv.stripe[1], liv.stripe[2], 0, 0.38);
    // Cab
    addLocal(batch, x, y, z, c, s, yaw, 0, 1.16, 2.15, 1.96, 1.48, 1.62, liv.cab[0], liv.cab[1], liv.cab[2], 0, 0.36);
    addLocal(batch, x, y, z, c, s, yaw, 0, 1.50, 2.98, 1.76, 0.56, 0.08, 0.12, 0.15, 0.19, 0, 0.15);
    // Headlights & taillights
    addLocal(batch, x, y, z, c, s, yaw, -0.70, 0.72, 2.98, 0.34, 0.18, 0.08, 1.0, 0.94, 0.76, 2.6, 0.1);
    addLocal(batch, x, y, z, c, s, yaw,  0.70, 0.72, 2.98, 0.34, 0.18, 0.08, 1.0, 0.94, 0.76, 2.6, 0.1);
    addLocal(batch, x, y, z, c, s, yaw, -0.74, 0.74, -2.99, 0.36, 0.20, 0.08, 1.0, 0.10, 0.08, tailEm, 0.1);
    addLocal(batch, x, y, z, c, s, yaw,  0.74, 0.74, -2.99, 0.36, 0.20, 0.08, 1.0, 0.10, 0.08, tailEm, 0.1);
  }

  _renderSedan(batch, v, parked) {
    const { x, y, z, yaw } = v;
    const c = Math.cos(yaw), s = Math.sin(yaw);
    const col = v.variant?.color || SEDAN_PALETTE[0];
    const suv = Boolean(v.variant?.suv);
    const sport = !suv && Boolean(v.variant?.sport);
    const len = suv ? 4.25 : 3.78;
    const bodyH = suv ? 0.78 : sport ? 0.50 : 0.60;
    const cabH = suv ? 0.62 : sport ? 0.42 : 0.48;
    const cabLen = suv ? 2.85 : sport ? 1.85 : 2.10;
    const cabZ = suv ? -0.35 : -0.15;
    const wheelR = suv ? 0.26 : 0.21;
    const tailEm = v.braking ? 4.0 : parked ? 0.35 : 2.0;
    const headEm = parked ? 0.25 : 2.4;

    this._renderWheels4(batch, x, y, z, c, s, yaw, 0.86, len * 0.31, wheelR);
    addLocal(batch, x, y, z, c, s, yaw, 0, wheelR * 1.4 + bodyH * 0.5, 0, 1.78, bodyH, len, col[0], col[1], col[2], 0, 0.25);
    addLocal(batch, x, y, z, c, s, yaw, 0, wheelR * 1.4 + bodyH + cabH * 0.5, cabZ, 1.56, cabH, cabLen, 0.11, 0.14, 0.18, 0, 0.12);
    addLocal(batch, x, y, z, c, s, yaw, 0, wheelR * 1.4 + bodyH + cabH + 0.06, cabZ, 1.54, 0.12, cabLen - 0.16, col[0], col[1], col[2], 0, 0.22);

    const hz = len * 0.5 + 0.02;
    const hy = wheelR * 1.4 + bodyH * 0.56;
    addLocal(batch, x, y, z, c, s, yaw, -0.58, hy, hz, 0.34, 0.16, 0.08, 1.0, 0.96, 0.82, headEm, 0.1);
    addLocal(batch, x, y, z, c, s, yaw,  0.58, hy, hz, 0.34, 0.16, 0.08, 1.0, 0.96, 0.82, headEm, 0.1);
    addLocal(batch, x, y, z, c, s, yaw, -0.58, hy, -hz, 0.36, 0.16, 0.08, 1.0, 0.10, 0.08, tailEm, 0.1);
    addLocal(batch, x, y, z, c, s, yaw,  0.58, hy, -hz, 0.36, 0.16, 0.08, 1.0, 0.10, 0.08, tailEm, 0.1);
  }

  _renderHotDogCart(batch, cart) {
    const { x, y, z, yaw, umbrella } = cart;
    const c = Math.cos(yaw), s = Math.sin(yaw);
    // Wheels at sidewalk top y=15.0
    addLocal(batch, x, y, z, c, s, yaw, -0.52, 0.24, -0.22, 0.14, 0.48, 0.48, 0.12, 0.12, 0.13, 0, 0.8);
    addLocal(batch, x, y, z, c, s, yaw,  0.52, 0.24, -0.22, 0.14, 0.48, 0.48, 0.12, 0.12, 0.13, 0, 0.8);
    // Stainless steel cart box + warm grill top
    addLocal(batch, x, y, z, c, s, yaw, 0, 0.68, 0, 1.04, 0.82, 1.48, 0.78, 0.81, 0.84, 0, 0.22);
    addLocal(batch, x, y, z, c, s, yaw, 0, 1.14, 0.12, 0.82, 0.12, 0.92, 0.96, 0.76, 0.38, 0.9, 0.35);
    // Umbrella pole + bright striped NYC umbrella!
    addLocal(batch, x, y, z, c, s, yaw, 0, 1.85, -0.1, 0.09, 1.65, 0.09, 0.55, 0.57, 0.60, 0, 0.4);
    addLocal(batch, x, y, z, c, s, yaw, -0.52, 2.66, -0.1, 1.06, 0.22, 2.1, umbrella.a[0], umbrella.a[1], umbrella.a[2], 0, 0.72);
    addLocal(batch, x, y, z, c, s, yaw,  0.52, 2.66, -0.1, 1.06, 0.22, 2.1, umbrella.b[0], umbrella.b[1], umbrella.b[2], 0, 0.72);
    addLocal(batch, x, y, z, c, s, yaw, 0, 2.86, -0.1, 1.32, 0.20, 1.32, umbrella.a[0], umbrella.a[1], umbrella.a[2], 0, 0.72);
  }

  _renderTrain(batch, tr) {
    const yaw = tr.axis === 'x' ? (tr.dir > 0 ? YAW_EAST : YAW_WEST) : (tr.dir > 0 ? YAW_SOUTH : YAW_NORTH);
    const c = Math.cos(yaw), s = Math.sin(yaw);
    const stride = tr.carLength + tr.carGap;

    for (let i = 0; i < tr.cars; i++) {
      const carPos = tr.pos - tr.dir * i * stride;
      // Clip cars cleanly inside track ends so they emerge smoothly from bridge approaches
      if (carPos < tr.min - 2.0 || carPos > tr.max + 2.0) continue;
      const vx = tr.axis === 'x' ? carPos : tr.fixed;
      const vz = tr.axis === 'z' ? carPos : tr.fixed;
      const vy = tr.y;

      // Dark bogie undercarriage resting on trestle/bridge rail top
      addLocal(batch, vx, vy, vz, c, s, yaw, 0, 0.34, 0, 1.92, 0.68, tr.carLength - 0.6, 0.14, 0.15, 0.17, 0, 0.75);
      // Gleaming stainless steel silver MTA car body
      addLocal(batch, vx, vy, vz, c, s, yaw, 0, 1.72, 0, 2.38, 2.24, tr.carLength, 0.76, 0.79, 0.82, 0, 0.22);
      // Classic colored subway side stripe
      addLocal(batch, vx, vy, vz, c, s, yaw, 0, 1.18, 0, 2.42, 0.30, tr.carLength + 0.02, tr.stripe[0], tr.stripe[1], tr.stripe[2], 0, 0.35);
      // Warm glowing yellow passenger windows along both sides!
      for (const lz of [-2.3, -0.78, 0.78, 2.3]) {
        addLocal(batch, vx, vy, vz, c, s, yaw, 0, 1.96, lz, 2.44, 0.76, 1.12, 1.0, 0.86, 0.50, 2.2, 0.15);
      }
      // Roof crown & AC unit
      addLocal(batch, vx, vy, vz, c, s, yaw, 0, 2.94, 0, 2.12, 0.24, tr.carLength - 0.2, 0.66, 0.69, 0.73, 0, 0.38);

      // Lead car twin headlamps + bullet sign
      if (i === 0) {
        const fz = tr.carLength * 0.5 + 0.05;
        addLocal(batch, vx, vy, vz, c, s, yaw, -0.68, 1.08, fz, 0.36, 0.28, 0.10, 1.0, 0.96, 0.80, 4.4, 0.1);
        addLocal(batch, vx, vy, vz, c, s, yaw,  0.68, 1.08, fz, 0.36, 0.28, 0.10, 1.0, 0.96, 0.80, 4.4, 0.1);
        addLocal(batch, vx, vy, vz, c, s, yaw, 0, 2.48, fz, 0.62, 0.42, 0.10, tr.lineColor[0], tr.lineColor[1], tr.lineColor[2], 3.2, 0.15);
      }
      // Tail car glowing red markers
      if (i === tr.cars - 1) {
        const rz = -tr.carLength * 0.5 - 0.05;
        addLocal(batch, vx, vy, vz, c, s, yaw, -0.68, 1.08, rz, 0.34, 0.24, 0.10, 1.0, 0.12, 0.10, 3.0, 0.1);
        addLocal(batch, vx, vy, vz, c, s, yaw,  0.68, 1.08, rz, 0.34, 0.24, 0.10, 1.0, 0.12, 0.10, 3.0, 0.1);
      }
    }
  }

  _renderBoat(batch, b, time) {
    const bob = Math.sin(time * 1.45 + b.bobPhase) * (b.kind === 'rowboat' ? 0.06 : 0.11);
    const vy = WATER_SURFACE_Y + bob;
    const c = Math.cos(b.yaw), s = Math.sin(b.yaw);

    if (b.kind === 'si-ferry') {
      // Iconic vibrant ORANGE Staten Island Ferry!
      addLocal(batch, b.x, vy, b.z, c, s, b.yaw, 0, 0.42, 0, 6.2, 1.45, 16.2, 0.92, 0.36, 0.06, 0, 0.48);
      addLocal(batch, b.x, vy, b.z, c, s, b.yaw, 0, 0.66, 0, 6.5, 0.26, 16.5, 0.95, 0.95, 0.93, 0, 0.4);
      // Lower & upper orange passenger decks with glowing warm windows
      addLocal(batch, b.x, vy, b.z, c, s, b.yaw, 0, 2.02, 0, 5.4, 1.75, 13.4, 0.94, 0.40, 0.08, 0, 0.42);
      addLocal(batch, b.x, vy, b.z, c, s, b.yaw, 0, 2.15, 0, 5.56, 0.72, 11.4, 1.0, 0.87, 0.56, 1.8, 0.18);
      addLocal(batch, b.x, vy, b.z, c, s, b.yaw, 0, 3.65, 0, 4.9, 1.50, 11.2, 0.96, 0.43, 0.10, 0, 0.40);
      addLocal(batch, b.x, vy, b.z, c, s, b.yaw, 0, 3.74, 0, 5.04, 0.64, 9.2, 1.0, 0.89, 0.60, 1.65, 0.18);
      // White pilot houses at both ends + twin navigation beacons
      addLocal(batch, b.x, vy, b.z, c, s, b.yaw, 0, 5.02, 2.4, 2.8, 1.25, 2.2, 0.94, 0.94, 0.92, 0, 0.35);
      addLocal(batch, b.x, vy, b.z, c, s, b.yaw, 0, 5.02, -2.4, 2.8, 1.25, 2.2, 0.94, 0.94, 0.92, 0, 0.35);
      addLocal(batch, b.x, vy, b.z, c, s, b.yaw, 0, 6.28, 0, 0.30, 1.6, 0.30, 0.92, 0.92, 0.92, 0, 0.35);
      addLocal(batch, b.x, vy, b.z, c, s, b.yaw, 0, 7.12, 0, 0.36, 0.36, 0.36, 1.0, 0.92, 0.58, 3.4, 0.1);
      // Delicate staggered receding voxel wake droplets (no solid white slab!)
      const wy = WATER_SURFACE_Y + 0.02;
      const wp = time * 2.2 + b.bobPhase;
      addLocal(batch, b.x, wy, b.z, c, s, b.yaw, -1.6 + Math.sin(wp) * 0.22, 0.0, -9.2, 0.95, 0.07, 1.05, 0.76, 0.88, 0.92, 0.0, 0.35);
      addLocal(batch, b.x, wy, b.z, c, s, b.yaw,  1.6 - Math.cos(wp) * 0.22, 0.0, -9.5, 0.90, 0.07, 0.95, 0.76, 0.88, 0.92, 0.0, 0.35);
      addLocal(batch, b.x, wy, b.z, c, s, b.yaw, -2.3, 0.0, -11.4, 0.68, 0.06, 0.78, 0.74, 0.86, 0.91, 0.0, 0.38);
      addLocal(batch, b.x, wy, b.z, c, s, b.yaw,  0.0 + Math.sin(wp * 0.8) * 0.25, 0.0, -11.9, 0.72, 0.06, 0.82, 0.76, 0.88, 0.92, 0.0, 0.36);
      addLocal(batch, b.x, wy, b.z, c, s, b.yaw,  2.3, 0.0, -13.1, 0.52, 0.05, 0.60, 0.72, 0.85, 0.90, 0.0, 0.40);
    } else if (b.kind === 'er-ferry') {
      // Sleek white-and-blue NYC East River Ferry catamaran
      addLocal(batch, b.x, vy, b.z, c, s, b.yaw, -1.65, 0.32, 0, 1.2, 0.95, 10.6, 0.93, 0.95, 0.97, 0, 0.32);
      addLocal(batch, b.x, vy, b.z, c, s, b.yaw,  1.65, 0.32, 0, 1.2, 0.95, 10.6, 0.93, 0.95, 0.97, 0, 0.32);
      addLocal(batch, b.x, vy, b.z, c, s, b.yaw, 0, 0.92, 0, 4.7, 0.42, 10.2, 0.08, 0.46, 0.86, 0, 0.36);
      addLocal(batch, b.x, vy, b.z, c, s, b.yaw, 0, 1.88, -0.35, 3.9, 1.48, 7.6, 0.94, 0.95, 0.97, 0, 0.28);
      addLocal(batch, b.x, vy, b.z, c, s, b.yaw, 0, 1.94, -0.35, 4.02, 0.72, 6.2, 1.0, 0.88, 0.58, 1.8, 0.16);
      addLocal(batch, b.x, vy, b.z, c, s, b.yaw, 0, 2.95, 0.4, 2.8, 0.76, 3.6, 0.08, 0.46, 0.86, 0, 0.34);
      addLocal(batch, b.x, vy, b.z, c, s, b.yaw, 0, 3.65, 0.6, 0.34, 0.34, 0.34, 1.0, 0.94, 0.68, 2.8, 0.1);
      // Small staggered receding voxel wake droplets
      const wy = WATER_SURFACE_Y + 0.02;
      const wp = time * 2.6 + b.bobPhase;
      addLocal(batch, b.x, wy, b.z, c, s, b.yaw, -1.25 + Math.sin(wp) * 0.16, 0.0, -6.2, 0.66, 0.06, 0.78, 0.76, 0.88, 0.92, 0.0, 0.35);
      addLocal(batch, b.x, wy, b.z, c, s, b.yaw,  1.25 - Math.cos(wp) * 0.16, 0.0, -6.4, 0.64, 0.06, 0.74, 0.76, 0.88, 0.92, 0.0, 0.35);
      addLocal(batch, b.x, wy, b.z, c, s, b.yaw, -0.35, 0.0, -7.8, 0.50, 0.05, 0.58, 0.74, 0.86, 0.91, 0.0, 0.38);
      addLocal(batch, b.x, wy, b.z, c, s, b.yaw,  1.65, 0.0, -8.5, 0.42, 0.05, 0.48, 0.72, 0.85, 0.90, 0.0, 0.40);
    } else if (b.kind === 'tug') {
      // Classic red-and-black harbor tugboat
      addLocal(batch, b.x, vy, b.z, c, s, b.yaw, 0, 0.38, 0, 3.4, 1.12, 7.2, 0.12, 0.12, 0.14, 0, 0.75);
      addLocal(batch, b.x, vy, b.z, c, s, b.yaw, 0, 0.96, 0, 3.1, 0.32, 6.8, 0.78, 0.14, 0.12, 0, 0.48);
      addLocal(batch, b.x, vy, b.z, c, s, b.yaw, 0, 1.72, 0.65, 2.3, 1.28, 2.8, 0.82, 0.16, 0.12, 0, 0.42);
      addLocal(batch, b.x, vy, b.z, c, s, b.yaw, 0, 2.04, 1.35, 2.38, 0.48, 1.5, 1.0, 0.86, 0.50, 1.7, 0.18);
      // Smokestack
      addLocal(batch, b.x, vy, b.z, c, s, b.yaw, 0, 2.75, -1.15, 0.92, 1.65, 0.92, 0.12, 0.12, 0.13, 0, 0.65);
      addLocal(batch, b.x, vy, b.z, c, s, b.yaw, 0, 3.25, -1.15, 0.96, 0.36, 0.96, 0.88, 0.22, 0.10, 0, 0.45);
      // Small staggered receding voxel wake droplets
      const wy = WATER_SURFACE_Y + 0.02;
      const wp = time * 2.0 + b.bobPhase;
      addLocal(batch, b.x, wy, b.z, c, s, b.yaw, -0.95 + Math.sin(wp) * 0.14, 0.0, -4.4, 0.54, 0.06, 0.62, 0.76, 0.88, 0.92, 0.0, 0.36);
      addLocal(batch, b.x, wy, b.z, c, s, b.yaw,  0.95 - Math.cos(wp) * 0.14, 0.0, -4.6, 0.50, 0.06, 0.58, 0.76, 0.88, 0.92, 0.0, 0.36);
      addLocal(batch, b.x, wy, b.z, c, s, b.yaw,  0.0, 0.0, -5.8, 0.40, 0.05, 0.46, 0.73, 0.86, 0.91, 0.0, 0.40);
    } else if (b.kind === 'sailboat') {
      const sail = b.accent || [0.96, 0.95, 0.90];
      // White hull + wooden deck
      addLocal(batch, b.x, vy, b.z, c, s, b.yaw, 0, 0.28, 0, 2.1, 0.78, 6.2, 0.95, 0.96, 0.96, 0, 0.30);
      addLocal(batch, b.x, vy, b.z, c, s, b.yaw, 0, 0.72, -0.2, 1.65, 0.28, 2.4, 0.62, 0.42, 0.24, 0, 0.68);
      // Mast + stepped billowing voxel sail catching sunrise!
      addLocal(batch, b.x, vy, b.z, c, s, b.yaw, 0, 3.7, 0.25, 0.22, 6.2, 0.22, 0.48, 0.32, 0.18, 0, 0.65);
      addLocal(batch, b.x, vy, b.z, c, s, b.yaw, 0.18, 2.4, -1.15, 0.18, 2.4, 2.6, sail[0], sail[1], sail[2], 0.16, 0.65);
      addLocal(batch, b.x, vy, b.z, c, s, b.yaw, 0.14, 4.3, -0.78, 0.16, 1.8, 1.8, sail[0], sail[1], sail[2], 0.22, 0.65);
      addLocal(batch, b.x, vy, b.z, c, s, b.yaw, 0.08, 5.7, -0.45, 0.14, 1.2, 1.0, sail[0], sail[1], sail[2], 0.26, 0.65);
    } else if (b.kind === 'rowboat') {
      // Cute wooden rowboat on Central Park's Lake!
      addLocal(batch, b.x, vy, b.z, c, s, b.yaw, 0, 0.18, 0, 1.18, 0.46, 2.85, 0.56, 0.36, 0.20, 0, 0.78);
      addLocal(batch, b.x, vy, b.z, c, s, b.yaw, 0, 0.34, 0, 0.90, 0.16, 2.25, 0.36, 0.22, 0.12, 0, 0.85);
      addLocal(batch, b.x, vy, b.z, c, s, b.yaw, 0, 0.44, 0.15, 1.12, 0.10, 0.32, 0.64, 0.42, 0.24, 0, 0.74);
      // Tiny oars resting across the sides
      const oarSwing = Math.sin(time * 2.1 + b.bobPhase) * 0.25;
      addLocal(batch, b.x, vy, b.z, c, s, b.yaw, -0.92, 0.42 + oarSwing * 0.15, -0.05, 0.95, 0.08, 0.14, 0.78, 0.58, 0.32, 0, 0.7);
      addLocal(batch, b.x, vy, b.z, c, s, b.yaw,  0.92, 0.42 - oarSwing * 0.15, -0.05, 0.95, 0.08, 0.14, 0.78, 0.58, 0.32, 0, 0.7);
    }
  }

  getCount() {
    let trainCars = 0;
    for (const tr of this.trains) trainCars += tr.cars;
    return (
      this.vehicles.length +
      this.responseUnits.length +
      this.parkedCars.length +
      this.hotDogCarts.length +
      trainCars +
      this.boats.length
    );
  }
}
