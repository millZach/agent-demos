/**
 * crowds.js — Living NYC Pedestrians, Central Park Life, Streetball & 6 Live Brooklyn Mugging Vignettes
 *
 * Renders ~264+ articulated Minecraft-style voxel humans, trotting dogs, fluttering dollar bills,
 * camera flashes, NYPD flashlight beams, and floating alert beacons into the shared InstanceBatch.
 */

import { GROUND_Y, AVENUES, STREETS, BROOKLYN_MUGGING_SPOTS } from '../core/contracts.js';
import { mulberry32 } from '../core/voxelStore.js';

// Fallback Brooklyn mugging anchor points if contract array is shorter
const DEFAULT_MUGGING_SPOTS = [
  { x: 406, y: GROUND_Y + 1, z: 338, name: 'BROOKLYN ALLEY HOLD-UP!', subtext: 'Hands up! Briefcase & cash dropped', kind: 'mugging' },
  { x: 406, y: GROUND_Y + 1, z: 372, name: 'PURSE-SNATCH FOOT CHASE!', subtext: 'NYPD in hot pursuit', kind: 'mugging' },
  { x: 404, y: GROUND_Y + 1, z: 438, name: 'STOOP SHAKEDOWN!', subtext: 'Tourist cornered in DUMBO alley', kind: 'mugging' },
  { x: 426, y: GROUND_Y + 1, z: 484, name: 'UNDER-EL AMBUSH!', subtext: 'Shady duo beneath the subway trestle', kind: 'mugging' },
  { x: 408, y: GROUND_Y + 1, z: 512, name: 'BODEGA WATCH-SNATCH!', subtext: 'Scuffle outside the 24HR Deli', kind: 'mugging' },
  { x: 408, y: GROUND_Y + 1, z: 298, name: 'WAREHOUSE HUSTLE!', subtext: 'Confrontation near Williamsburg', kind: 'mugging' },
];

const SKIN_TONES = [
  [0.95, 0.78, 0.65],
  [0.88, 0.68, 0.52],
  [0.72, 0.50, 0.36],
  [0.52, 0.35, 0.24],
  [0.38, 0.24, 0.16],
  [0.96, 0.83, 0.72],
];

const HAIR_COLORS = [
  [0.12, 0.09, 0.07],
  [0.28, 0.18, 0.10],
  [0.55, 0.38, 0.16],
  [0.82, 0.66, 0.32],
  [0.45, 0.17, 0.10],
  [0.62, 0.62, 0.64],
  [0.18, 0.18, 0.22],
];

const SUIT_COLORS = [
  [0.11, 0.16, 0.27], // Navy
  [0.16, 0.17, 0.20], // Charcoal
  [0.24, 0.25, 0.28], // Slate
  [0.28, 0.22, 0.18], // Espresso
  [0.72, 0.64, 0.50], // Trench khaki
];

const CASUAL_TOPS = [
  [0.86, 0.20, 0.22], // Crimson
  [0.18, 0.52, 0.86], // Cobalt
  [0.96, 0.76, 0.18], //Taxi gold
  [0.22, 0.68, 0.44], // Emerald
  [0.84, 0.34, 0.64], // Magenta
  [0.92, 0.48, 0.16], // Orange
  [0.48, 0.34, 0.78], // Violet
  [0.16, 0.72, 0.76], // Teal
  [0.92, 0.90, 0.86], // Cream
  [0.18, 0.20, 0.24], // Jet hoodie
  [0.44, 0.50, 0.30], // Olive
  [0.88, 0.60, 0.68], // Blush pink
];

const PANTS_COLORS = [
  [0.14, 0.18, 0.28], // Dark jeans
  [0.24, 0.36, 0.54], // Blue denim
  [0.16, 0.16, 0.18], // Black slacks
  [0.38, 0.34, 0.28], // Khaki
  [0.28, 0.28, 0.30], // Grey
  [0.36, 0.22, 0.18], // Brown corduroy
];

const BAG_COLORS = [
  [0.88, 0.16, 0.22],
  [0.96, 0.74, 0.16],
  [0.18, 0.66, 0.84],
  [0.86, 0.38, 0.66],
  [0.24, 0.72, 0.42],
];

const HAT_COLORS = [
  [0.86, 0.16, 0.18],
  [0.14, 0.22, 0.46],
  [0.15, 0.15, 0.17],
  [0.94, 0.78, 0.24],
  [0.88, 0.86, 0.80],
  [0.26, 0.50, 0.32],
];

function pick(arr, rng) {
  return arr[Math.floor(rng() * arr.length)];
}

/**
 * Push a box in a person's local coordinate frame (+Z = forward, +X = right, +Y = up).
 * Uses standard right-handed Y rotation (matches mat2(c, s, -s, c) or (c, -s, s, c) in shaders).
 */
function pushLocal(batch, ox, oy, oz, lx, ly, lz, sx, sy, sz, rotY, r, g, b, emissive = 0, roughness = 0.68) {
  const c = Math.cos(rotY);
  const s = Math.sin(rotY);
  const wx = ox + lx * c + lz * s;
  const wz = oz - lx * s + lz * c;
  batch.pushBox(wx, oy + ly, wz, sx, sy, sz, rotY, r, g, b, emissive, roughness);
}

/**
 * Resolve an avenue or street road span into { x0, x1, center } or { z0, z1, center }.
 */
function getSpan(entry, isAvenue) {
  if (!entry) return null;
  if (typeof entry.x0 === 'number' && typeof entry.x1 === 'number') {
    return { a: entry.x0, b: entry.x1, center: entry.center ?? (entry.x0 + entry.x1) * 0.5, skipPark: !!entry.skipPark };
  }
  if (typeof entry.z0 === 'number' && typeof entry.z1 === 'number') {
    return { a: entry.z0, b: entry.z1, center: entry.center ?? (entry.z0 + entry.z1) * 0.5, skipPark: !!entry.skipPark };
  }
  if (typeof entry.start === 'number' && typeof entry.end === 'number') {
    return { a: entry.start, b: entry.end, center: (entry.start + entry.end) * 0.5, skipPark: !!entry.skipPark };
  }
  if (Array.isArray(entry) && entry.length >= 2) {
    return { a: entry[0], b: entry[1], center: (entry[0] + entry[1]) * 0.5, skipPark: false };
  }
  if (isAvenue && typeof entry.x === 'number') {
    const w = entry.width ?? 6;
    return { a: entry.x - w * 0.5, b: entry.x + w * 0.5, center: entry.x, skipPark: !!entry.skipPark };
  }
  if (!isAvenue && typeof entry.z === 'number') {
    const w = entry.width ?? 5;
    return { a: entry.z - w * 0.5, b: entry.z + w * 0.5, center: entry.z, skipPark: !!entry.skipPark };
  }
  return null;
}

/**
 * Check whether (x, z) falls inside Central Park bounds.
 */
function isInCentralPark(x, z) {
  return x >= 128 && x <= 255 && z >= 25 && z <= 223;
}

/**
 * Exact Brooklyn Bridge promenade surface height (matches brooklyn.js).
 * Wood planks block sits at dy + 2, so pedestrian feet rest at dy + 3.
 */
function brooklynBridgePromenadeY(x) {
  const t = (x - 351) / 45;
  return Math.round(13 + 13 * Math.max(0, 1 - t * t)) + 3;
}

export class CrowdSystem {
  constructor(store) {
    this.store = store;
    this.rng = mulberry32(20261218);

    // Normalized mugging spot anchors (shared with brooklyn.js)
    this.muggingSpots = this._initMuggingSpots();
    this._heroSpot = this.muggingSpots.find((s) => s.id === 'bk-dumbo-alley') || this.muggingSpots[0];
    this._chaseSpot = this.muggingSpots.find((s) => s.id === 'bk-dekalb-stoop') || this.muggingSpots[1] || this.muggingSpots[0];

    // Population groups
    this.commuters = [];
    this.timesSquare = [];
    this.bridgeWalkers = [];
    this.parkJoggers = [];
    this.parkStrollers = [];
    this.parkLoungers = [];
    this.dogs = [];
    this.streetballPlayers = [];
    this.brooklynLocals = [];

    // Dynamic transient effects
    this.cameraFlashes = []; // { x, y, z, timer, cooldown, activeTimer }
    this.streetballState = { x: 406.5, y: 15.5, z: 213, fromIdx: 0, toIdx: 3, t: 0 };
    this.annotations = [];

    // Reusable per-frame ground cache for fast lookups
    this._buildPopulations();
    this._buildAnnotations();
  }

  _initMuggingSpots() {
    const labelMap = {
      'bk-dumbo-alley': { text: 'BROOKLYN ALLEY HOLD-UP!', subtext: 'Hands up! Briefcase & cash dropped' },
      'bk-dekalb-stoop': { text: 'PURSE-SNATCH FOOT CHASE!', subtext: 'NYPD in hot pursuit down alley' },
      'bk-myrtle-alley': { text: 'MYRTLE ALLEY SHAKEDOWN!', subtext: 'Tourist cornered by leather-jacket duo' },
      'bk-bridge-underpass': { text: 'UNDER-EL AMBUSH!', subtext: 'Shady duo beneath the subway trestle' },
      'bk-atlantic-stoop': { text: 'BODEGA WATCH-SNATCH!', subtext: 'Scuffle outside the 24HR Deli' },
      'bk-under-el-north': { text: 'WAREHOUSE HUSTLE!', subtext: 'Confrontation near Williamsburg' },
    };
    const spots = [];
    const src = Array.isArray(BROOKLYN_MUGGING_SPOTS) && BROOKLYN_MUGGING_SPOTS.length > 0
      ? BROOKLYN_MUGGING_SPOTS
      : DEFAULT_MUGGING_SPOTS;

    for (let i = 0; i < src.length; i++) {
      const s = src[i];
      const def = DEFAULT_MUGGING_SPOTS[i % DEFAULT_MUGGING_SPOTS.length];
      const id = s.id ?? `mugging-${i}`;
      const mapped = labelMap[id];
      const x = typeof s.x === 'number' ? s.x : def.x;
      const z = typeof s.z === 'number' ? s.z : def.z;
      const y = typeof s.y === 'number' ? Math.max(GROUND_Y + 1, s.y) : GROUND_Y + 1;
      spots.push({
        id,
        x,
        y,
        z,
        facing: Array.isArray(s.facing) ? s.facing : [-1, 0],
        name: mapped ? mapped.text : (s.name || def.name),
        subtext: mapped ? mapped.subtext : (s.subtext || def.subtext),
        kind: 'mugging',
      });
    }
    return spots;
  }

  _makePersonStyle(role, rng) {
    const skin = pick(SKIN_TONES, rng);
    const hair = pick(HAIR_COLORS, rng);
    let top = pick(CASUAL_TOPS, rng);
    let pants = pick(PANTS_COLORS, rng);
    let tie = null;
    let hat = null;
    let hatColor = null;
    let prop = null;
    let propColor = null;
    let mask = false;
    let sunglasses = false;
    let badge = false;
    let emissiveAccent = 0;

    if (role === 'suit') {
      top = pick(SUIT_COLORS, rng);
      pants = [top[0] * 0.85, top[1] * 0.85, top[2] * 0.85];
      if (rng() < 0.72) tie = rng() < 0.55 ? [0.82, 0.14, 0.16] : [0.18, 0.44, 0.78];
      if (rng() < 0.48) {
        prop = 'briefcase';
        propColor = rng() < 0.5 ? [0.24, 0.14, 0.09] : [0.14, 0.14, 0.16];
      } else if (rng() < 0.45) {
        prop = 'coffee';
      } else if (rng() < 0.2) {
        prop = 'umbrella';
        propColor = pick([[0.12, 0.12, 0.16], [0.76, 0.18, 0.22], [0.18, 0.36, 0.66]], rng);
      }
      if (rng() < 0.16) {
        hat = 'fedora';
        hatColor = [0.18, 0.18, 0.20];
      }
    } else if (role === 'tourist') {
      top = pick(CASUAL_TOPS, rng);
      if (rng() < 0.6) {
        prop = 'camera';
      } else if (rng() < 0.65) {
        prop = 'bag';
        propColor = pick(BAG_COLORS, rng);
      }
      if (rng() < 0.55) {
        hat = rng() < 0.5 ? 'cap' : 'sunhat';
        hatColor = pick(HAT_COLORS, rng);
      }
      if (rng() < 0.35) sunglasses = true;
    } else if (role === 'jogger') {
      top = pick([[0.94, 0.28, 0.42], [0.20, 0.78, 0.88], [0.96, 0.82, 0.16], [0.30, 0.88, 0.48], [0.95, 0.50, 0.14], [0.92, 0.92, 0.95]], rng);
      pants = [0.14, 0.15, 0.18];
      if (rng() < 0.45) {
        hat = 'cap';
        hatColor = [0.92, 0.92, 0.95];
      }
    } else if (role === 'performer-liberty') {
      top = [0.36, 0.72, 0.62];
      pants = [0.30, 0.64, 0.54];
      hat = 'crown';
      hatColor = [0.42, 0.78, 0.66];
      prop = 'torch';
      emissiveAccent = 0.2;
    } else if (role === 'performer-gold') {
      top = [0.94, 0.76, 0.20];
      pants = [0.84, 0.66, 0.16];
      hat = 'fedora';
      hatColor = [0.98, 0.84, 0.26];
      emissiveAccent = 0.35;
    } else {
      if (rng() < 0.32) {
        prop = rng() < 0.5 ? 'bag' : 'coffee';
        propColor = pick(BAG_COLORS, rng);
      }
      if (rng() < 0.28) {
        hat = rng() < 0.65 ? 'cap' : 'beanie';
        hatColor = pick(HAT_COLORS, rng);
      }
    }

    return { skin, hair, top, pants, tie, hat, hatColor, prop, propColor, mask, sunglasses, badge, emissiveAccent };
  }

  _buildPopulations() {
    const rng = this.rng;

    // 1. TIMES SQUARE THRONG (~65 people) — sidewalks, plaza islands & TKTS steps
    // Keep strictly outside roadways: 6th (158..163), Broadway (190..195), 42nd (288..292), 45th (256..260), 39th (320..324)
    const tsZones = [
      { x0: 165, x1: 188, z0: 263, z1: 286, weight: 22 }, // TKTS plaza & north Times Sq
      { x0: 197, x1: 204, z0: 263, z1: 316, weight: 12 }, // East Broadway sidewalk
      { x0: 150, x1: 156, z0: 263, z1: 316, weight: 12 }, // West 6th/7th sidewalk
      { x0: 165, x1: 188, z0: 294, z1: 317, weight: 19 }, // One Times Square pedestrian apron
    ];
    let tsCount = 0;
    for (const z of tsZones) {
      for (let i = 0; i < z.weight; i++) {
        const px = z.x0 + rng() * (z.x1 - z.x0);
        const pz = z.z0 + rng() * (z.z1 - z.z0);
        const isPerformer = tsCount === 5 || tsCount === 18;
        const isStationary = isPerformer || rng() < 0.48;
        const role = tsCount === 5 ? 'performer-liberty' : tsCount === 18 ? 'performer-gold' : (rng() < 0.55 ? 'tourist' : (rng() < 0.4 ? 'suit' : 'casual'));
        const style = this._makePersonStyle(role, rng);
        const person = {
          x: px,
          z: pz,
          homeX: px,
          homeZ: pz,
          yaw: rng() * Math.PI * 2,
          speed: isStationary ? 0 : (1.1 + rng() * 1.4),
          walkAxis: rng() < 0.5 ? 'z' : 'x',
          minC: rng() < 0.5 ? z.z0 : z.x0,
          maxC: rng() < 0.5 ? z.z1 : z.x1,
          dir: rng() < 0.5 ? 1 : -1,
          phase: rng() * Math.PI * 2,
          stationary: isStationary,
          isPerformer,
          style,
          // Periodic photo flash for camera-toting tourists
          hasFlash: style.prop === 'camera' && rng() < 0.72,
          flashCooldown: 1.5 + rng() * 5.0,
          flashTimer: 0,
        };
        if (person.walkAxis === 'z') {
          person.minC = z.z0;
          person.maxC = z.z1;
        } else {
          person.minC = z.x0;
          person.maxC = z.x1;
        }
        this.timesSquare.push(person);
        tsCount++;
      }
    }

    // 2. MIDTOWN & FIDI WALL STREET COMMUTERS (~66 people)
    // Walk cleanly on sidewalks flanking avenues & major cross streets (y = 15.0)
    const aveSpans = (Array.isArray(AVENUES) ? AVENUES : []).map(a => getSpan(a, true)).filter(Boolean);
    const stSpans = (Array.isArray(STREETS) ? STREETS : []).map(s => getSpan(s, false)).filter(Boolean);

    const fallbackAves = [
      { a: 122, b: 127, center: 124.5, skipPark: false },
      { a: 158, b: 163, center: 160.5, skipPark: true },
      { a: 190, b: 195, center: 192.5, skipPark: true },
      { a: 256, b: 261, center: 258.5, skipPark: false },
      { a: 286, b: 291, center: 288.5, skipPark: false },
    ];
    const usedAves = aveSpans.length >= 3 ? aveSpans : fallbackAves;

    // 44 Avenue commuters (skip inside Central Park if skipPark, and clamp to Manhattan island)
    for (let i = 0; i < 44; i++) {
      const ave = usedAves[i % usedAves.length];
      const side = rng() < 0.5 ? -1 : 1;
      const sx = side < 0 ? ave.a - 1.15 : ave.b + 1.15;
      let sz = 232 + rng() * 290;
      if (ave.skipPark && sz < 229) sz = 232;
      // Avoid waterfront edge on south taper
      if (sz > 515 && (sx < 110 || sx > 265)) sz = 360 + rng() * 140;

      const role = sz > 445 ? 'suit' : (rng() < 0.62 ? 'suit' : 'casual');
      this.commuters.push({
        axis: 'z',
        fixed: sx,
        pos: sz,
        minP: ave.skipPark ? 230 : 28,
        maxP: sz > 490 ? 520 : 495,
        dir: side > 0 ? -1 : 1,
        speed: 1.8 + rng() * 1.4,
        phase: rng() * Math.PI * 2,
        style: this._makePersonStyle(role, rng),
        hasDog: i % 15 === 0,
      });
    }

    // 22 Cross-street commuters (42nd St Manhattanhenge, 34th St, Wall St, Canal St)
    const keyStreets = stSpans.filter(s => s.center >= 250 && s.center <= 520);
    const usedStreets = keyStreets.length > 0 ? keyStreets : [
      { a: 288, b: 292, center: 290 },
      { a: 320, b: 324, center: 322 },
      { a: 352, b: 356, center: 354 },
      { a: 480, b: 484, center: 482 },
      { a: 512, b: 516, center: 514 },
    ];
    for (let i = 0; i < 22; i++) {
      const st = usedStreets[i % usedStreets.length];
      const side = rng() < 0.5 ? -1 : 1;
      const sz = side < 0 ? st.a - 1.15 : st.b + 1.15;
      const minX = sz > 500 ? 140 : 104;
      const maxX = sz > 500 ? 250 : 306;
      const sx = minX + rng() * (maxX - minX);
      const role = sz > 475 ? 'suit' : (rng() < 0.55 ? 'suit' : 'tourist');
      this.commuters.push({
        axis: 'x',
        fixed: sz,
        pos: sx,
        minP: minX,
        maxP: maxX,
        dir: side > 0 ? 1 : -1,
        speed: 1.6 + rng() * 1.5,
        phase: rng() * Math.PI * 2,
        style: this._makePersonStyle(role, rng),
        hasDog: false,
      });
    }

    // 3. BROOKLYN BRIDGE PROMENADE WALKERS (~26 people)
    // Elevated wooden central boardwalk z = 463..465 inside carved Gothic tower portals
    for (let i = 0; i < 26; i++) {
      const isJogger = i % 4 === 0;
      const dir = i % 2 === 0 ? 1 : -1;
      const zLane = dir > 0 ? (464.55 + (rng() - 0.5) * 0.5) : (463.45 + (rng() - 0.5) * 0.5);
      const role = isJogger ? 'jogger' : (rng() < 0.65 ? 'tourist' : 'casual');
      this.bridgeWalkers.push({
        x: 310 + rng() * 82,
        z: zLane,
        minX: 309,
        maxX: 393,
        dir,
        speed: isJogger ? (2.8 + rng() * 1.1) : (0.9 + rng() * 0.9),
        phase: rng() * Math.PI * 2,
        isJogger,
        pausesToLook: !isJogger && rng() < 0.25,
        style: this._makePersonStyle(role, rng),
      });
    }

    // 4. CENTRAL PARK LIFE (~66 people + trotting dogs!)
    // 4a. 18 Reservoir Joggers looping smoothly around the gravel bank path (reservoirSDF rx=43, rz=24.5)
    for (let i = 0; i < 18; i++) {
      const angle = (i / 18) * Math.PI * 2 + rng() * 0.2;
      const dir = i % 5 === 0 ? -1 : 1;
      this.parkJoggers.push({
        cx: 192,
        cz: 70,
        rx: 46.8 + (rng() - 0.5) * 1.4,
        rz: 27.6 + (rng() - 0.5) * 1.2,
        angle,
        angularSpeed: dir * (0.045 + rng() * 0.025),
        phase: rng() * Math.PI * 2,
        style: this._makePersonStyle('jogger', rng),
      });
    }

    // 4b. 18 Park Strollers & Dog Walkers around Bow Bridge, Bethesda Terrace, Gapstow & Mall
    const strollLoops = [
      { type: 'line', x0: 189, z0: 150, x1: 195, z1: 173 }, // Bow Bridge
      { type: 'oval', cx: 210, cz: 184, rx: 10.5, rz: 6.5 }, // Bethesda Terrace
      { type: 'line', x0: 172, z0: 177, x1: 230, z1: 177 }, // Lake south esplanade
      { type: 'oval', cx: 229, cz: 208, rx: 14, rz: 7 },     // Gapstow / The Pond
      { type: 'line', x0: 150, z0: 145, x1: 185, z1: 145 }, // Great Lawn south path
      { type: 'line', x0: 182, z0: 120, x1: 182, z1: 148 }, // Belvedere approach
    ];
    for (let i = 0; i < 18; i++) {
      const loop = strollLoops[i % strollLoops.length];
      const hasDog = i < 6;
      this.parkStrollers.push({
        loop,
        t: rng(),
        dir: i % 2 === 0 ? 1 : -1,
        speed: loop.type === 'oval' ? (0.04 + rng() * 0.03) : (0.03 + rng() * 0.028),
        offset: (rng() - 0.5) * 2.2,
        phase: rng() * Math.PI * 2,
        style: this._makePersonStyle(rng() < 0.4 ? 'tourist' : 'casual', rng),
        hasDog,
        dogColor: pick([[0.76, 0.56, 0.30], [0.88, 0.82, 0.72], [0.36, 0.24, 0.16], [0.18, 0.18, 0.20], [0.84, 0.44, 0.20]], rng),
      });
    }

    // 4c. 16 Sheep Meadow & Great Lawn Picnickers / Sunbathers
    const meadowSpots = [
      // Sheep Meadow
      { x: 152, z: 186 }, { x: 153.5, z: 187.2 }, { x: 162, z: 192 }, { x: 163.6, z: 191.5 },
      { x: 147, z: 195 }, { x: 168, z: 184 }, { x: 171, z: 197 }, { x: 157, z: 198 },
      // Great Lawn
      { x: 148, z: 128 }, { x: 149.4, z: 129.1 }, { x: 160, z: 134 }, { x: 161.5, z: 133 },
      { x: 156, z: 122 }, { x: 168, z: 138 }, { x: 144, z: 139 }, { x: 164, z: 126 },
    ];
    for (let i = 0; i < meadowSpots.length; i++) {
      const m = meadowSpots[i];
      this.parkLoungers.push({
        x: m.x,
        z: m.z,
        yaw: rng() * Math.PI * 2,
        phase: rng() * Math.PI * 2,
        pose: i % 3 === 0 ? 'seated' : (i % 3 === 1 ? 'stretch' : 'chat'),
        style: this._makePersonStyle(i % 4 === 0 ? 'jogger' : 'casual', rng),
      });
    }

    // 4d. 8 Dog-walking locals on CPW / 5th Ave park edges
    for (let i = 0; i < 8; i++) {
      const onWest = i % 2 === 0;
      const sx = onWest ? 129.5 : 253.5;
      const sz = 42 + i * 21;
      const hasDog = true;
      this.parkStrollers.push({
        loop: { type: 'line', x0: sx, z0: Math.max(30, sz - 18), x1: sx, z1: Math.min(218, sz + 18) },
        t: rng(),
        dir: i % 2 === 0 ? 1 : -1,
        speed: 0.045 + rng() * 0.02,
        offset: 0,
        phase: rng() * Math.PI * 2,
        style: this._makePersonStyle('casual', rng),
        hasDog,
        dogColor: pick([[0.82, 0.62, 0.34], [0.22, 0.18, 0.14], [0.92, 0.88, 0.82], [0.64, 0.34, 0.18]], rng),
      });
    }

    // 4e. 6 Brooklyn Streetball Players (x = 397..416, z = 200..226)
    const courtAnchors = [
      { x: 403.5, z: 208, team: 0, yaw: 0.4 },
      { x: 409.5, z: 210, team: 0, yaw: -0.5 },
      { x: 406.0, z: 217, team: 0, yaw: Math.PI },
      { x: 404.5, z: 211, team: 1, yaw: Math.PI - 0.3 },
      { x: 408.8, z: 212.5, team: 1, yaw: Math.PI + 0.4 },
      { x: 406.8, z: 219.5, team: 1, yaw: 0.1 },
    ];
    for (let i = 0; i < courtAnchors.length; i++) {
      const a = courtAnchors[i];
      const st = this._makePersonStyle('jogger', rng);
      st.top = a.team === 0 ? [0.90, 0.22, 0.18] : [0.16, 0.48, 0.88]; // Red vs Blue jerseys
      st.pants = a.team === 0 ? [0.14, 0.14, 0.16] : [0.90, 0.90, 0.94];
      this.streetballPlayers.push({
        homeX: a.x,
        homeZ: a.z,
        x: a.x,
        z: a.z,
        yaw: a.yaw,
        team: a.team,
        phase: i * 1.15,
        style: st,
      });
    }

    // 5. BROOKLYN NEIGHBORHOOD LOCALS (~20 people: stoop-sitters, bodega shoppers, DUMBO photographers)
    const bkLocalSpecs = [
      // DUMBO Washington St photographers framing Manhattan Bridge
      { x: 398, z: 418, yaw: -Math.PI * 0.5, role: 'tourist', stationary: true },
      { x: 401, z: 419.5, yaw: -Math.PI * 0.5, role: 'tourist', stationary: true },
      { x: 392, z: 417, yaw: -Math.PI * 0.48, role: 'tourist', stationary: true },
      // Stoop sitters along Brooklyn Heights brownstones
      { x: 397.2, z: 310, yaw: -Math.PI * 0.5, role: 'casual', seated: true },
      { x: 397.2, z: 326, yaw: -Math.PI * 0.5, role: 'casual', seated: true },
      { x: 397.2, z: 358, yaw: -Math.PI * 0.5, role: 'casual', seated: true },
      { x: 397.2, z: 396, yaw: -Math.PI * 0.5, role: 'casual', seated: true },
      { x: 397.2, z: 502, yaw: -Math.PI * 0.5, role: 'casual', seated: true },
      // Sidewalk walkers & bodega shoppers
      { x: 388.5, z: 444, minZ: 422, maxZ: 460, role: 'casual', axis: 'z' },
      { x: 388.5, z: 486, minZ: 468, maxZ: 518, role: 'tourist', axis: 'z' },
      { x: 396.5, z: 278, minZ: 262, maxZ: 315, role: 'casual', axis: 'z' },
      { x: 396.5, z: 348, minZ: 326, maxZ: 380, role: 'casual', axis: 'z' },
      { x: 396.5, z: 408, minZ: 388, maxZ: 414, role: 'suit', axis: 'z' },
      { x: 416.5, z: 318, minZ: 276, maxZ: 348, role: 'casual', axis: 'z' },
      { x: 416.5, z: 368, minZ: 356, maxZ: 412, role: 'casual', axis: 'z' },
      { x: 416.5, z: 448, minZ: 422, maxZ: 460, role: 'casual', axis: 'z' },
      { x: 424.5, z: 440, minZ: 422, maxZ: 460, role: 'casual', axis: 'z' },
      { x: 424.5, z: 510, minZ: 472, maxZ: 526, role: 'casual', axis: 'z' },
      { x: 402, z: 472, minZ: 468, maxZ: 494, role: 'tourist', axis: 'z' },
      { x: 405, z: 245, minZ: 198, maxZ: 254, role: 'jogger', axis: 'z' },
    ];
    for (let i = 0; i < bkLocalSpecs.length; i++) {
      const s = bkLocalSpecs[i];
      this.brooklynLocals.push({
        ...s,
        dir: i % 2 === 0 ? 1 : -1,
        speed: s.stationary || s.seated ? 0 : (1.1 + rng() * 0.9),
        phase: rng() * Math.PI * 2,
        style: this._makePersonStyle(s.role, rng),
      });
    }
  }

  _buildAnnotations() {
    this.annotations = this.muggingSpots.map((s) => ({
      pos: [s.x, s.y + 3.6, s.z],
      text: s.name,
      subtext: s.subtext,
      kind: 'mugging',
    }));
    // Add bonus living NYC callout for the Brooklyn Streetball court
    this.annotations.push({
      pos: [406.5, 19.2, 213],
      text: 'BROOKLYN STREETBALL 3v3',
      subtext: 'Pickup run in Williamsburg',
      kind: 'event',
    });
  }

  /**
   * Smart ground-height resolver:
   * - Manhattan & Brooklyn sidewalks sit cleanly at GROUND_Y + 1 = 15.0 (ignores overhangs/trestles/lamps!)
   * - Central Park scans up continuously from GROUND_Y so joggers walk on hills without snapping onto tree tops!
   */
  _getGroundY(x, z) {
    if (isInCentralPark(x, z)) {
      const ix = Math.round(x);
      const iz = Math.round(z);
      // Special arch scan over Bow Bridge so strollers stand cleanly ON the arched bridge deck
      if (ix >= 188 && ix <= 196 && iz >= 153 && iz <= 170) {
        for (let y = 21; y >= GROUND_Y; y--) {
          const b = this.store ? this.store.get(ix, y, iz) : 0;
          if (b !== 0 && b !== 1) return y + 1;
        }
      }
      let y = GROUND_Y;
      // Walk up contiguous ground columns (max hill height ~25) without snapping onto tree canopies
      while (y < 26 && this.store && this.store.get(ix, y, iz) !== 0) {
        y++;
      }
      return Math.max(GROUND_Y + 1, y);
    }
    return GROUND_Y + 1;
  }

  getCount() {
    const muggingHumans = 21; // 4 + 3 + 4 + 3 + 4 + 3 across the 6 scenes
    return (
      muggingHumans +
      this.timesSquare.length +
      this.commuters.length +
      this.bridgeWalkers.length +
      this.parkJoggers.length +
      this.parkStrollers.length +
      this.parkLoungers.length +
      this.streetballPlayers.length +
      this.brooklynLocals.length
    );
  }

  getWorldAnnotations() {
    return this.annotations;
  }

  update(dt, time, dynamicLightsOut) {
    this._time = time || 0;
    const step = Math.min(Math.max(dt || 0.016, 0), 0.05);

    // Update Times Square crowds & periodic bright camera flashes
    for (let i = 0; i < this.timesSquare.length; i++) {
      const p = this.timesSquare[i];
      if (!p.stationary) {
        if (p.walkAxis === 'z') {
          p.z += p.dir * p.speed * step;
          if (p.z > p.maxC) { p.z = p.maxC; p.dir = -1; }
          if (p.z < p.minC) { p.z = p.minC; p.dir = 1; }
          p.yaw = p.dir > 0 ? 0 : Math.PI;
        } else {
          p.x += p.dir * p.speed * step;
          if (p.x > p.maxC) { p.x = p.maxC; p.dir = -1; }
          if (p.x < p.minC) { p.x = p.minC; p.dir = 1; }
          p.yaw = p.dir > 0 ? Math.PI * 0.5 : -Math.PI * 0.5;
        }
      }
      if (p.hasFlash) {
        p.flashCooldown -= step;
        if (p.flashCooldown <= 0) {
          p.flashTimer = 0.14;
          p.flashCooldown = 2.6 + ((i * 1.73 + time) % 4.5);
        }
        if (p.flashTimer > 0) {
          p.flashTimer = Math.max(0, p.flashTimer - step);
          if (dynamicLightsOut && p.flashTimer > 0.04) {
            dynamicLightsOut.push({
              x: p.x + Math.sin(p.yaw) * 0.6,
              y: GROUND_Y + 2.3,
              z: p.z + Math.cos(p.yaw) * 0.6,
              r: 0.96,
              g: 0.97,
              b: 1.0,
              intensity: 3.2 * (p.flashTimer / 0.14),
              radius: 10.0,
            });
          }
        }
      }
    }

    // Update Midtown & FiDi commuters
    for (let i = 0; i < this.commuters.length; i++) {
      const p = this.commuters[i];
      p.pos += p.dir * p.speed * step;
      if (p.pos > p.maxP) { p.pos = p.maxP; p.dir = -1; }
      if (p.pos < p.minP) { p.pos = p.minP; p.dir = 1; }
    }

    // Update Brooklyn Bridge promenade walkers
    for (let i = 0; i < this.bridgeWalkers.length; i++) {
      const p = this.bridgeWalkers[i];
      const pausing = p.pausesToLook && Math.sin(time * 0.45 + p.phase) > 0.72;
      if (!pausing) {
        p.x += p.dir * p.speed * step;
        if (p.x > p.maxX) { p.x = p.maxX; p.dir = -1; }
        if (p.x < p.minX) { p.x = p.minX; p.dir = 1; }
      }
    }

    // Update Central Park Reservoir joggers
    for (let i = 0; i < this.parkJoggers.length; i++) {
      const j = this.parkJoggers[i];
      j.angle += j.angularSpeed * step;
    }

    // Update Central Park strollers & dog walkers
    for (let i = 0; i < this.parkStrollers.length; i++) {
      const s = this.parkStrollers[i];
      if (s.loop.type === 'oval') {
        s.t = (s.t + s.dir * s.speed * step + 1) % 1;
      } else {
        s.t += s.dir * s.speed * step;
        if (s.t > 1) { s.t = 1; s.dir = -1; }
        if (s.t < 0) { s.t = 0; s.dir = 1; }
      }
    }

    // Update Brooklyn neighborhood locals
    for (let i = 0; i < this.brooklynLocals.length; i++) {
      const b = this.brooklynLocals[i];
      if (b.axis === 'z' && b.speed > 0) {
        b.z += b.dir * b.speed * step;
        if (b.z > b.maxZ) { b.z = b.maxZ; b.dir = -1; }
        if (b.z < b.minZ) { b.z = b.minZ; b.dir = 1; }
        b.yaw = b.dir > 0 ? 0 : Math.PI;
      }
    }

    // Update Brooklyn Streetball bouncing pass game
    const sb = this.streetballState;
    sb.t += step * 1.15;
    if (sb.t >= 1) {
      sb.t -= 1;
      sb.fromIdx = sb.toIdx;
      sb.toIdx = (sb.toIdx + 1 + Math.floor(Math.abs(Math.sin(time * 7.3)) * 3)) % this.streetballPlayers.length;
    }

    // Push subtle dramatic dynamic lights for hero Brooklyn mugging & pursuing officer flashlight
    if (dynamicLightsOut) {
      const hero = this._heroSpot;
      if (hero) {
        const pulse = 0.88 + 0.12 * Math.sin(time * 5.0);
        dynamicLightsOut.push({
          x: hero.x,
          y: hero.y + 3.6,
          z: hero.z + 1.2,
          r: 1.0,
          g: 0.66,
          b: 0.28,
          intensity: 2.6 * pulse,
          radius: 16.0,
        });
      }
      const chase = this._chaseSpot;
      if (chase) {
        const xSweep = Math.sin(time * 1.25) * 3.8;
        dynamicLightsOut.push({
          x: chase.x + xSweep,
          y: chase.y + 1.6,
          z: chase.z + 0.2,
          r: 0.85,
          g: 0.92,
          b: 1.0,
          intensity: 2.0,
          radius: 12.0,
        });
      }
    }
  }

  /**
   * Draw an articulated Minecraft-style voxel human.
   * Feet rest cleanly at `feetY`. Local +Z is forward.
   */
  _drawPerson(batch, x, feetY, z, yaw, style, anim) {
    const bob = anim.bob || 0;
    const fy = feetY + bob;
    const swing = anim.swing || 0;
    const seated = !!anim.seated;

    const sk = style.skin;
    const hr = style.hair;
    const tp = style.top;
    const pt = style.pants;

    // Legs (two segments feel crisp; seated kicks legs forward)
    if (seated) {
      pushLocal(batch, x, fy, z, -0.13, 0.34, 0.14, 0.21, 0.22, 0.56, yaw, pt[0], pt[1], pt[2], 0, 0.8);
      pushLocal(batch, x, fy, z, 0.13, 0.34, 0.14, 0.21, 0.22, 0.56, yaw, pt[0], pt[1], pt[2], 0, 0.8);
      // Shoes
      pushLocal(batch, x, fy, z, -0.13, 0.16, 0.42, 0.21, 0.18, 0.24, yaw, 0.12, 0.11, 0.11, 0, 0.72);
      pushLocal(batch, x, fy, z, 0.13, 0.16, 0.42, 0.21, 0.18, 0.24, yaw, 0.12, 0.11, 0.11, 0, 0.72);
    } else {
      const lOff = Math.sin(swing) * 0.19;
      const rOff = -lOff;
      const lLift = Math.max(0, Math.abs(lOff) * 0.28);
      const rLift = Math.max(0, Math.abs(rOff) * 0.28);
      pushLocal(batch, x, fy, z, -0.13, 0.36 + lLift, lOff, 0.21, 0.66, 0.21, yaw, pt[0], pt[1], pt[2], 0, 0.8);
      pushLocal(batch, x, fy, z, 0.13, 0.36 + rLift, rOff, 0.21, 0.66, 0.21, yaw, pt[0], pt[1], pt[2], 0, 0.8);
      // Dark shoes
      pushLocal(batch, x, fy, z, -0.13, 0.08 + lLift, lOff + 0.03, 0.22, 0.14, 0.26, yaw, 0.10, 0.10, 0.12, 0, 0.68);
      pushLocal(batch, x, fy, z, 0.13, 0.08 + rLift, rOff + 0.03, 0.22, 0.14, 0.26, yaw, 0.10, 0.10, 0.12, 0, 0.68);
    }

    const bodyShiftY = seated ? -0.30 : 0;

    // Torso
    pushLocal(batch, x, fy + bodyShiftY, z, 0, 1.01, 0, 0.50, 0.64, 0.28, yaw, tp[0], tp[1], tp[2], style.emissiveAccent || 0, 0.74);

    // Optional suit tie or police gold badge
    if (style.tie) {
      pushLocal(batch, x, fy + bodyShiftY, z, 0, 1.13, 0.145, 0.14, 0.38, 0.04, yaw, 0.94, 0.94, 0.96, 0, 0.7);
      pushLocal(batch, x, fy + bodyShiftY, z, 0, 1.02, 0.16, 0.07, 0.34, 0.03, yaw, style.tie[0], style.tie[1], style.tie[2], 0, 0.6);
    }
    if (style.badge) {
      pushLocal(batch, x, fy + bodyShiftY, z, 0.12, 1.14, 0.155, 0.09, 0.09, 0.03, yaw, 0.98, 0.80, 0.22, 0.5, 0.25);
    }

    // Arms (supports normal swing, handsUp panic, lungeForward, waving)
    const armMode = anim.armMode || 'walk';
    if (armMode === 'handsUp') {
      const shake = anim.shake || 0;
      // Upper & forearms reaching high above head in iconic Minecraft surrender!
      pushLocal(batch, x, fy + bodyShiftY, z, -0.35 + shake, 1.48, 0.05, 0.18, 0.44, 0.18, yaw, tp[0], tp[1], tp[2], 0, 0.74);
      pushLocal(batch, x, fy + bodyShiftY, z, -0.37 + shake, 1.78, 0.07, 0.17, 0.24, 0.17, yaw, sk[0], sk[1], sk[2], 0, 0.65);
      pushLocal(batch, x, fy + bodyShiftY, z, 0.35 - shake, 1.48, 0.05, 0.18, 0.44, 0.18, yaw, tp[0], tp[1], tp[2], 0, 0.74);
      pushLocal(batch, x, fy + bodyShiftY, z, 0.37 - shake, 1.78, 0.07, 0.17, 0.24, 0.17, yaw, sk[0], sk[1], sk[2], 0, 0.65);
    } else if (armMode === 'lunge') {
      const thrust = anim.thrust || 0;
      // Left arm bent guarding back, right arm thrust forward brandishing crowbar!
      pushLocal(batch, x, fy + bodyShiftY, z, -0.34, 1.05, 0.04, 0.18, 0.52, 0.18, yaw, tp[0], tp[1], tp[2], 0, 0.75);
      pushLocal(batch, x, fy + bodyShiftY, z, 0.34, 1.24, 0.28 + thrust, 0.18, 0.18, 0.58, yaw, tp[0], tp[1], tp[2], 0, 0.75);
      pushLocal(batch, x, fy + bodyShiftY, z, 0.34, 1.24, 0.58 + thrust, 0.17, 0.17, 0.17, yaw, sk[0], sk[1], sk[2], 0, 0.65);
    } else if (armMode === 'wave') {
      const wave = Math.sin((this._time || 0) * 11 + (anim.waveOffset || 0)) * 0.14;
      pushLocal(batch, x, fy + bodyShiftY, z, -0.35 + wave, 1.44, 0.10, 0.18, 0.52, 0.18, yaw, tp[0], tp[1], tp[2], 0, 0.74);
      pushLocal(batch, x, fy + bodyShiftY, z, 0.35 - wave, 1.38, 0.16, 0.18, 0.52, 0.18, yaw, tp[0], tp[1], tp[2], 0, 0.74);
    } else if (armMode === 'flashlight') {
      pushLocal(batch, x, fy + bodyShiftY, z, -0.35, 1.04, -Math.sin(swing) * 0.16, 0.18, 0.54, 0.18, yaw, tp[0], tp[1], tp[2], 0, 0.72);
      pushLocal(batch, x, fy + bodyShiftY, z, 0.35, 1.20, 0.28, 0.18, 0.18, 0.52, yaw, tp[0], tp[1], tp[2], 0, 0.72);
      pushLocal(batch, x, fy + bodyShiftY, z, 0.35, 1.20, 0.54, 0.15, 0.15, 0.16, yaw, sk[0], sk[1], sk[2], 0, 0.65);
    } else {
      const aL = -Math.sin(swing) * 0.18;
      const aR = -aL;
      pushLocal(batch, x, fy + bodyShiftY, z, -0.35, 1.02, aL, 0.18, 0.54, 0.18, yaw, tp[0], tp[1], tp[2], style.emissiveAccent || 0, 0.74);
      pushLocal(batch, x, fy + bodyShiftY, z, -0.35, 0.72, aL, 0.16, 0.14, 0.16, yaw, sk[0], sk[1], sk[2], 0, 0.65);
      pushLocal(batch, x, fy + bodyShiftY, z, 0.35, 1.02, aR, 0.18, 0.54, 0.18, yaw, tp[0], tp[1], tp[2], style.emissiveAccent || 0, 0.74);
      pushLocal(batch, x, fy + bodyShiftY, z, 0.35, 0.72, aR, 0.16, 0.14, 0.16, yaw, sk[0], sk[1], sk[2], 0, 0.65);
    }

    // Head
    const headY = fy + bodyShiftY + 1.57;
    pushLocal(batch, x, headY, z, 0, 0, 0, 0.46, 0.46, 0.46, yaw, sk[0], sk[1], sk[2], 0, 0.64);

    // Crisp Minecraft eyes facing +Z
    if (style.sunglasses) {
      pushLocal(batch, x, headY, z, 0, 0.04, 0.238, 0.38, 0.10, 0.03, yaw, 0.06, 0.06, 0.08, 0, 0.15);
    } else {
      pushLocal(batch, x, headY, z, -0.10, 0.04, 0.236, 0.07, 0.07, 0.03, yaw, 0.10, 0.10, 0.14, 0, 0.4);
      pushLocal(batch, x, headY, z, 0.10, 0.04, 0.236, 0.07, 0.07, 0.03, yaw, 0.10, 0.10, 0.14, 0, 0.4);
    }

    // Optional red bandana / black ski mask for muggers
    if (style.mask === 'bandana') {
      pushLocal(batch, x, headY, z, 0, -0.12, 0.14, 0.47, 0.20, 0.23, yaw, 0.86, 0.12, 0.14, 0.15, 0.75);
    } else if (style.mask === 'ski') {
      pushLocal(batch, x, headY, z, 0, -0.02, 0.01, 0.48, 0.44, 0.48, yaw, 0.08, 0.08, 0.10, 0, 0.85);
      // Eye cutout slit
      pushLocal(batch, x, headY, z, 0, 0.05, 0.242, 0.30, 0.09, 0.03, yaw, sk[0], sk[1], sk[2], 0, 0.65);
    }

    // Hair or hat
    if (style.hat === 'beanie') {
      const hc = style.hatColor || [0.14, 0.14, 0.16];
      pushLocal(batch, x, headY, z, 0, 0.21, 0, 0.50, 0.18, 0.50, yaw, hc[0], hc[1], hc[2], 0, 0.88);
    } else if (style.hat === 'cap') {
      const hc = style.hatColor || [0.85, 0.16, 0.16];
      pushLocal(batch, x, headY, z, 0, 0.21, 0, 0.49, 0.14, 0.49, yaw, hc[0], hc[1], hc[2], 0, 0.76);
      pushLocal(batch, x, headY, z, 0, 0.16, 0.28, 0.42, 0.05, 0.20, yaw, hc[0] * 0.9, hc[1] * 0.9, hc[2] * 0.9, 0, 0.76);
    } else if (style.hat === 'police') {
      pushLocal(batch, x, headY, z, 0, 0.21, 0, 0.52, 0.16, 0.52, yaw, 0.09, 0.15, 0.32, 0, 0.65);
      pushLocal(batch, x, headY, z, 0, 0.15, 0.27, 0.46, 0.05, 0.18, yaw, 0.06, 0.06, 0.08, 0, 0.25);
      pushLocal(batch, x, headY, z, 0, 0.22, 0.265, 0.10, 0.09, 0.04, yaw, 0.98, 0.80, 0.22, 0.6, 0.2);
    } else if (style.hat === 'fedora' || style.hat === 'sunhat') {
      const hc = style.hatColor || [0.22, 0.20, 0.18];
      pushLocal(batch, x, headY, z, 0, 0.18, 0, 0.68, 0.06, 0.68, yaw, hc[0], hc[1], hc[2], 0, 0.72);
      pushLocal(batch, x, headY, z, 0, 0.26, 0, 0.46, 0.15, 0.46, yaw, hc[0], hc[1], hc[2], 0, 0.72);
    } else if (style.hat === 'crown') {
      const hc = style.hatColor || [0.42, 0.78, 0.66];
      pushLocal(batch, x, headY, z, 0, 0.28, 0, 0.54, 0.12, 0.54, yaw, hc[0], hc[1], hc[2], 0.2, 0.5);
      pushLocal(batch, x, headY, z, -0.22, 0.38, 0.15, 0.08, 0.22, 0.08, yaw, hc[0], hc[1], hc[2], 0.2, 0.5);
      pushLocal(batch, x, headY, z, 0, 0.42, 0.18, 0.08, 0.28, 0.08, yaw, hc[0], hc[1], hc[2], 0.2, 0.5);
      pushLocal(batch, x, headY, z, 0.22, 0.38, 0.15, 0.08, 0.22, 0.08, yaw, hc[0], hc[1], hc[2], 0.2, 0.5);
    } else if (style.mask !== 'ski') {
      pushLocal(batch, x, headY, z, 0, 0.21, -0.02, 0.49, 0.13, 0.49, yaw, hr[0], hr[1], hr[2], 0, 0.85);
      pushLocal(batch, x, headY, z, 0, 0.04, -0.24, 0.46, 0.34, 0.06, yaw, hr[0], hr[1], hr[2], 0, 0.85);
    }

    // Held props
    if (style.prop === 'briefcase') {
      const pc = style.propColor || [0.22, 0.13, 0.08];
      pushLocal(batch, x, fy + bodyShiftY, z, 0.40, 0.46, -Math.sin(swing) * 0.16, 0.14, 0.38, 0.52, yaw, pc[0], pc[1], pc[2], 0, 0.55);
    } else if (style.prop === 'coffee') {
      pushLocal(batch, x, fy + bodyShiftY, z, 0.38, 0.78, Math.sin(swing) * 0.12 + 0.12, 0.13, 0.22, 0.13, yaw, 0.94, 0.92, 0.88, 0, 0.5);
      pushLocal(batch, x, fy + bodyShiftY, z, 0.38, 0.91, Math.sin(swing) * 0.12 + 0.12, 0.14, 0.04, 0.14, yaw, 0.16, 0.16, 0.18, 0, 0.4);
    } else if (style.prop === 'bag') {
      const pc = style.propColor || [0.88, 0.20, 0.24];
      pushLocal(batch, x, fy + bodyShiftY, z, 0.42, 0.52, -Math.sin(swing) * 0.14, 0.16, 0.38, 0.34, yaw, pc[0], pc[1], pc[2], 0, 0.65);
    } else if (style.prop === 'purse') {
      pushLocal(batch, x, fy + bodyShiftY, z, 0.42, 0.82, 0.18, 0.18, 0.30, 0.34, yaw, 0.94, 0.10, 0.26, 0.35, 0.35);
      pushLocal(batch, x, fy + bodyShiftY, z, 0.42, 0.90, 0.35, 0.08, 0.08, 0.04, yaw, 0.98, 0.82, 0.20, 0.6, 0.2);
    } else if (style.prop === 'crowbar') {
      const thrust = anim.thrust || 0;
      pushLocal(batch, x, fy + bodyShiftY, z, 0.34, 1.24, 0.88 + thrust, 0.08, 0.08, 0.72, yaw, 0.72, 0.75, 0.80, 0.2, 0.22);
      pushLocal(batch, x, fy + bodyShiftY, z, 0.34, 1.38, 1.20 + thrust, 0.08, 0.28, 0.09, yaw, 0.88, 0.18, 0.16, 0.15, 0.3);
    } else if (style.prop === 'camera') {
      pushLocal(batch, x, fy + bodyShiftY, z, 0.0, 1.32, 0.32, 0.24, 0.17, 0.18, yaw, 0.12, 0.12, 0.14, 0, 0.35);
      pushLocal(batch, x, fy + bodyShiftY, z, 0.0, 1.32, 0.42, 0.11, 0.11, 0.06, yaw, 0.30, 0.34, 0.40, 0, 0.12);
    } else if (style.prop === 'umbrella') {
      const pc = style.propColor || [0.14, 0.14, 0.18];
      pushLocal(batch, x, fy + bodyShiftY, z, 0.35, 1.55, 0.05, 0.05, 1.45, 0.05, yaw, 0.22, 0.22, 0.25, 0, 0.4);
      pushLocal(batch, x, fy + bodyShiftY, z, 0.16, 2.26, 0.05, 1.28, 0.16, 1.28, yaw, pc[0], pc[1], pc[2], 0, 0.55);
    } else if (style.prop === 'flashlight') {
      pushLocal(batch, x, fy + bodyShiftY, z, 0.35, 1.20, 0.72, 0.11, 0.11, 0.34, yaw, 0.16, 0.16, 0.18, 0, 0.3);
      // Glowing light beam cone approximation
      pushLocal(batch, x, fy + bodyShiftY, z, 0.35, 1.18, 1.50, 0.32, 0.32, 1.22, yaw, 1.0, 0.96, 0.78, 2.6, 0.2);
    } else if (style.prop === 'torch') {
      pushLocal(batch, x, fy + bodyShiftY, z, 0.36, 1.56, 0.22, 0.10, 0.55, 0.10, yaw, 0.88, 0.70, 0.22, 0.2, 0.3);
      pushLocal(batch, x, fy + bodyShiftY, z, 0.36, 1.92, 0.22, 0.20, 0.24, 0.20, yaw, 1.0, 0.72, 0.16, 3.8, 0.2);
    }
  }

  /**
   * Draw a cute articulated Minecraft voxel dog trotting beside its owner.
   */
  _drawDog(batch, x, feetY, z, yaw, color, time, phase) {
    const bob = Math.abs(Math.sin(time * 9 + phase)) * 0.08;
    const wag = Math.sin(time * 16 + phase) * 0.10;
    const c = color;
    // Body
    pushLocal(batch, x, feetY + bob, z, 0, 0.38, 0, 0.30, 0.26, 0.62, yaw, c[0], c[1], c[2], 0, 0.82);
    // Head + snout + ears
    pushLocal(batch, x, feetY + bob, z, 0, 0.52, 0.34, 0.28, 0.26, 0.26, yaw, c[0], c[1], c[2], 0, 0.82);
    pushLocal(batch, x, feetY + bob, z, 0, 0.46, 0.50, 0.14, 0.12, 0.14, yaw, c[0] * 0.85, c[1] * 0.85, c[2] * 0.85, 0, 0.8);
    pushLocal(batch, x, feetY + bob, z, -0.10, 0.67, 0.32, 0.08, 0.12, 0.08, yaw, c[0] * 0.7, c[1] * 0.7, c[2] * 0.7, 0, 0.85);
    pushLocal(batch, x, feetY + bob, z, 0.10, 0.67, 0.32, 0.08, 0.12, 0.08, yaw, c[0] * 0.7, c[1] * 0.7, c[2] * 0.7, 0, 0.85);
    // Collar (bright red)
    pushLocal(batch, x, feetY + bob, z, 0, 0.44, 0.22, 0.32, 0.07, 0.08, yaw, 0.90, 0.16, 0.18, 0, 0.6);
    // Wagging tail
    pushLocal(batch, x, feetY + bob, z, wag, 0.48, -0.38, 0.08, 0.22, 0.08, yaw, c[0] * 0.9, c[1] * 0.9, c[2] * 0.9, 0, 0.85);
    // 4 tiny trotting legs
    const ls = Math.sin(time * 9 + phase) * 0.09;
    pushLocal(batch, x, feetY, z, -0.10, 0.14, 0.20 + ls, 0.09, 0.28, 0.09, yaw, c[0] * 0.75, c[1] * 0.75, c[2] * 0.75, 0, 0.82);
    pushLocal(batch, x, feetY, z, 0.10, 0.14, 0.20 - ls, 0.09, 0.28, 0.09, yaw, c[0] * 0.75, c[1] * 0.75, c[2] * 0.75, 0, 0.82);
    pushLocal(batch, x, feetY, z, -0.10, 0.14, -0.20 - ls, 0.09, 0.28, 0.09, yaw, c[0] * 0.75, c[1] * 0.75, c[2] * 0.75, 0, 0.82);
    pushLocal(batch, x, feetY, z, 0.10, 0.14, -0.20 + ls, 0.09, 0.28, 0.09, yaw, c[0] * 0.75, c[1] * 0.75, c[2] * 0.75, 0, 0.82);
  }

  /**
   * Floating glowing voxel exclamation mark `!` above Brooklyn mugging scenes so chaos pops!
   */
  _drawAlertMarker(batch, x, y, z, time, phase, colorR = 1.0, colorG = 0.22, colorB = 0.14) {
    const bob = Math.sin(time * 4.5 + phase) * 0.22;
    const rot = time * 1.4 + phase;
    // Outer soft gold backing bar for silhouette contrast
    batch.pushBox(x, y + 0.62 + bob, z, 0.30, 0.92, 0.30, rot, colorR, colorG, colorB, 3.8, 0.2);
    batch.pushBox(x, y + 0.0 + bob, z, 0.30, 0.30, 0.30, rot, 1.0, 0.82, 0.18, 3.8, 0.2);
  }

  /**
   * Render all 6 iconic live-animated Brooklyn Mugging Vignettes!
   * Anchored directly to BROOKLYN_MUGGING_SPOTS by id so the "brooklyn-mugging" camera
   * preset frames our hero DUMBO alley hold-up cleanly and every chase runs along its
   * East-West alley corridor with zero wall collisions!
   */
  _renderBrooklynMuggings(batch, time) {
    const byId = {};
    for (let i = 0; i < this.muggingSpots.length; i++) {
      byId[this.muggingSpots[i].id] = this.muggingSpots[i];
    }

    // ── SCENE 0 (HERO): Classic DUMBO Alley Hold-Up (bk-dumbo-alley, x=408, z=438) ──
    // Camera preset "brooklyn-mugging" looks from [414, 18.5, 449] straight at [408, 16.5, 438]!
    const sHero = byId['bk-dumbo-alley'] || this.muggingSpots[0];
    if (sHero) {
      const y = sHero.y;
      const lunge = Math.max(0, Math.sin(time * 3.8)) * 0.26;
      const panicShake = Math.sin(time * 26) * 0.055;
      const panicHop = Math.abs(Math.sin(time * 6.5)) * 0.11;

      // Hooded Brooklyn Mugger lunging East->West toward victim (crisp 3/4 profile to camera!)
      this._drawPerson(
        batch,
        sHero.x + 1.45 - lunge,
        y,
        sHero.z + 0.15,
        -Math.PI * 0.5,
        {
          skin: [0.76, 0.54, 0.40],
          hair: [0.10, 0.10, 0.10],
          top: [0.16, 0.17, 0.20], // charcoal hoodie
          pants: [0.12, 0.14, 0.18],
          hat: 'beanie',
          hatColor: [0.09, 0.09, 0.11],
          mask: 'bandana',
          prop: 'crowbar',
        },
        { armMode: 'lunge', thrust: lunge, swing: time * 4, bob: lunge * 0.18 }
      );

      // Panicked Manhattan Businessman with both arms raised high 🙌 shaking in terror!
      this._drawPerson(
        batch,
        sHero.x - 1.35,
        y,
        sHero.z + 0.15,
        Math.PI * 0.5,
        {
          skin: [0.95, 0.78, 0.65],
          hair: [0.28, 0.18, 0.10],
          top: [0.10, 0.18, 0.38], // crisp navy suit
          pants: [0.09, 0.14, 0.30],
          tie: [0.94, 0.14, 0.14], // bright red tie
        },
        { armMode: 'handsUp', shake: panicShake, bob: panicHop }
      );

      // Spilled Open Leather Briefcase on the cobblestone alley floor right in front!
      batch.pushBox(sHero.x - 0.15, y + 0.10, sHero.z + 1.15, 0.78, 0.16, 0.54, 0.32, 0.36, 0.19, 0.09, 0, 0.52);
      batch.pushBox(sHero.x - 0.15, y + 0.30, sHero.z + 1.40, 0.76, 0.36, 0.08, 0.32, 0.26, 0.13, 0.07, 0, 0.52);
      // Spilled crisp white legal papers
      batch.pushBox(sHero.x + 0.45, y + 0.03, sHero.z + 1.05, 0.34, 0.03, 0.44, 0.85, 0.96, 0.95, 0.90, 0.15, 0.8);
      batch.pushBox(sHero.x - 0.85, y + 0.03, sHero.z + 1.38, 0.32, 0.03, 0.42, -0.5, 0.96, 0.95, 0.90, 0.15, 0.8);

      // 8 Animated fluttering bright-green voxel dollar bills (emissive = 0.55)!
      for (let i = 0; i < 8; i++) {
        const t = (time * 0.85 + i * 0.42) % 3.2;
        const angle = i * 1.12 + time * 2.1;
        const rad = 0.35 + t * 0.55;
        const bx = sHero.x - 0.1 + Math.cos(angle) * rad;
        const bz = sHero.z + 0.85 + Math.sin(angle) * rad * 0.65;
        const by = y + 0.25 + Math.sin(t * 1.6) * 1.45 + (i % 3) * 0.24;
        batch.pushBox(bx, by, bz, 0.38, 0.04, 0.20, angle * 1.8, 0.18, 0.92, 0.32, 0.58, 0.48);
      }

      // Accomplice Lookout peeking nervously near the west brick corner (clear of streetlamp at x=406,z=434!)
      const peek = Math.sin(time * 1.6) * 0.65;
      this._drawPerson(
        batch,
        sHero.x - 4.4 + peek,
        y,
        sHero.z - 1.3,
        Math.sin(time * 2.2) > 0 ? Math.PI * 0.72 : -Math.PI * 0.52,
        {
          skin: [0.62, 0.42, 0.28],
          hair: [0.10, 0.10, 0.10],
          top: [0.22, 0.26, 0.20], // dark puffer vest
          pants: [0.18, 0.22, 0.32],
          hat: 'cap',
          hatColor: [0.88, 0.16, 0.18],
        },
        { swing: time * 3.5, bob: Math.abs(Math.sin(time * 3.5)) * 0.04 }
      );

      // Floating glowing exclamation mark `!` right above the hold-up!
      this._drawAlertMarker(batch, sHero.x, y + 3.1, sHero.z + 0.15, time, 0.0, 1.0, 0.18, 0.14);
    }

    // ── SCENE 1: Purse-Snatcher Foot Chase (bk-dekalb-stoop, x=406, z=372 — runs E-W inside alley!) ──
    const sChase = byId['bk-dekalb-stoop'] || this.muggingSpots[1];
    if (sChase) {
      const y = sChase.y;
      const sweep = Math.sin(time * 1.25);
      const dir = Math.cos(time * 1.25) >= 0 ? 1 : -1;
      const yaw = dir > 0 ? Math.PI * 0.5 : -Math.PI * 0.5;
      const baseX = sChase.x + sweep * 3.8; // Stays cleanly inside x=400..414!

      // Masked purse snatcher clutching bright crimson handbag!
      this._drawPerson(
        batch,
        baseX + dir * 2.4,
        y,
        sChase.z + 0.25,
        yaw,
        {
          skin: [0.74, 0.54, 0.40],
          hair: [0.08, 0.08, 0.10],
          top: [0.10, 0.10, 0.12], // black tracksuit
          pants: [0.10, 0.10, 0.14],
          mask: 'ski',
          prop: 'purse',
        },
        { swing: time * 14, bob: Math.abs(Math.sin(time * 14)) * 0.15 }
      );

      // Furious victim waving arms wildly in chase!
      this._drawPerson(
        batch,
        baseX - dir * 0.3,
        y,
        sChase.z - 0.15,
        yaw,
        {
          skin: [0.94, 0.76, 0.64],
          hair: [0.58, 0.36, 0.16],
          top: [0.16, 0.72, 0.76], // bright teal coat
          pants: [0.22, 0.24, 0.30],
        },
        { armMode: 'wave', waveOffset: 0.4, swing: time * 12.5, bob: Math.abs(Math.sin(time * 12.5)) * 0.12 }
      );

      // Sprinting NYPD Officer with peaked cap, gold badge & glowing flashlight beam!
      this._drawPerson(
        batch,
        baseX - dir * 3.0,
        y,
        sChase.z + 0.2,
        yaw,
        {
          skin: [0.82, 0.62, 0.48],
          hair: [0.18, 0.14, 0.10],
          top: [0.09, 0.16, 0.34], // NYPD navy uniform
          pants: [0.08, 0.13, 0.26],
          hat: 'police',
          badge: true,
          prop: 'flashlight',
        },
        { armMode: 'flashlight', swing: time * 13.5, bob: Math.abs(Math.sin(time * 13.5)) * 0.13 }
      );

      this._drawAlertMarker(batch, baseX, y + 3.1, sChase.z, time, 1.3, 0.16, 0.56, 1.0);
    }

    // ── SCENE 2: Myrtle Brick Alley Shakedown (bk-myrtle-alley, x=432, z=338) ──
    const s2 = byId['bk-myrtle-alley'] || this.muggingSpots[2];
    if (s2) {
      const y = s2.y;
      const sway = Math.sin(time * 3.2) * 0.14;
      this._drawPerson(batch, s2.x - 1.2 + sway, y, s2.z + 0.65, Math.PI * 0.72, {
        skin: [0.80, 0.58, 0.44], hair: [0.12, 0.10, 0.08],
        top: [0.14, 0.11, 0.10], pants: [0.16, 0.18, 0.24],
        hat: 'beanie', hatColor: [0.80, 0.14, 0.16], prop: 'crowbar',
      }, { armMode: 'lunge', thrust: sway * 0.8, bob: Math.abs(sway) * 0.3 });
      this._drawPerson(batch, s2.x + 1.2, y, s2.z + 0.6, -Math.PI * 0.72, {
        skin: [0.58, 0.38, 0.26], hair: [0.08, 0.08, 0.08],
        top: [0.18, 0.14, 0.12], pants: [0.12, 0.12, 0.15], sunglasses: true,
      }, { armMode: 'wave', waveOffset: 1.5, bob: 0.04 });
      this._drawPerson(batch, s2.x, y, s2.z - 0.9, 0.0, {
        skin: [0.96, 0.82, 0.70], hair: [0.82, 0.64, 0.28],
        top: [0.96, 0.64, 0.16], pants: [0.76, 0.72, 0.58],
        hat: 'sunhat', hatColor: [0.92, 0.86, 0.68], prop: 'camera',
      }, { armMode: 'handsUp', shake: Math.sin(time * 20) * 0.04, bob: Math.abs(Math.sin(time * 5.2)) * 0.08 });
      // Startled bystander hurrying East along the open alley!
      const esc = (time * 1.4) % 4.5;
      this._drawPerson(batch, s2.x + 2.5 + esc * 0.9, y, s2.z - 0.3, Math.PI * 0.5, {
        skin: [0.86, 0.66, 0.50], hair: [0.24, 0.16, 0.10],
        top: [0.42, 0.50, 0.30], pants: [0.22, 0.22, 0.26], prop: 'bag', propColor: [0.88, 0.24, 0.32],
      }, { swing: time * 9, bob: Math.abs(Math.sin(time * 9)) * 0.08 });

      this._drawAlertMarker(batch, s2.x, y + 3.0, s2.z, time, 2.1, 1.0, 0.62, 0.12);
    }

    // ── SCENE 3: Under-El Subway Mugger Ambush (bk-bridge-underpass, x=434, z=484) ──
    const s3 = byId['bk-bridge-underpass'] || this.muggingSpots[3];
    if (s3) {
      const y = s3.y;
      this._drawPerson(batch, s3.x - 1.1, y, s3.z + 0.5, Math.PI * 0.6, {
        skin: [0.68, 0.46, 0.32], hair: [0.10, 0.10, 0.12],
        top: [0.14, 0.16, 0.20], pants: [0.12, 0.12, 0.14], mask: 'bandana',
      }, { armMode: 'lunge', thrust: Math.sin(time * 3.1) * 0.16 });
      this._drawPerson(batch, s3.x + 1.1, y, s3.z + 0.4, -Math.PI * 0.6, {
        skin: [0.88, 0.68, 0.52], hair: [0.18, 0.14, 0.10],
        top: [0.24, 0.22, 0.20], pants: [0.16, 0.16, 0.20], hat: 'fedora', hatColor: [0.16, 0.16, 0.18],
      }, { swing: time * 3 });
      this._drawPerson(batch, s3.x, y, s3.z - 0.85, 0.0, {
        skin: [0.95, 0.78, 0.65], hair: [0.28, 0.18, 0.10],
        top: [0.22, 0.24, 0.28], pants: [0.18, 0.20, 0.24], tie: [0.88, 0.68, 0.16], prop: 'briefcase',
      }, { armMode: 'handsUp', shake: Math.sin(time * 22) * 0.04 });

      const sparkCycle = time % 3.8;
      if (sparkCycle < 0.75) {
        for (let k = 0; k < 5; k++) {
          const st = sparkCycle + k * 0.06;
          batch.pushBox(
            s3.x + Math.sin(k * 2.4 + time * 12) * 1.4,
            y + 7.4 - st * 8.2,
            s3.z + Math.cos(k * 1.9 + time * 9) * 1.1,
            0.14, 0.14, 0.14, time * 5,
            1.0, 0.86, 0.28, 4.2, 0.1
          );
        }
      }
      this._drawAlertMarker(batch, s3.x, y + 3.1, s3.z, time, 3.0, 1.0, 0.22, 0.16);
    }

    // ── SCENE 4: Bodega Corner Watch-Snatch (bk-atlantic-stoop, x=406, z=512) ──
    const s4 = byId['bk-atlantic-stoop'] || this.muggingSpots[4];
    if (s4) {
      const y = s4.y;
      const lunge = Math.abs(Math.sin(time * 4.4)) * 0.35;
      this._drawPerson(batch, s4.x - 1.1 + lunge, y, s4.z, Math.PI * 0.5, {
        skin: [0.56, 0.36, 0.24], hair: [0.09, 0.09, 0.10],
        top: [0.76, 0.14, 0.24], pants: [0.12, 0.12, 0.14], hat: 'cap', hatColor: [0.12, 0.12, 0.14],
      }, { armMode: 'lunge', thrust: lunge });
      this._drawPerson(batch, s4.x + 1.0, y, s4.z, -Math.PI * 0.5, {
        skin: [0.92, 0.72, 0.58], hair: [0.46, 0.28, 0.14],
        top: [0.90, 0.88, 0.84], pants: [0.22, 0.28, 0.42],
      }, { armMode: 'handsUp', shake: Math.sin(time * 24) * 0.045 });
      batch.pushBox(s4.x - 0.1, y + 1.4 + Math.sin(time * 9) * 0.15, s4.z + 0.15, 0.16, 0.16, 0.16, time * 4, 1.0, 0.86, 0.20, 2.8, 0.15);
      this._drawPerson(batch, s4.x + 0.1, y, s4.z - 2.1, 0.0, {
        skin: [0.78, 0.56, 0.40], hair: [0.10, 0.08, 0.08],
        top: [0.18, 0.62, 0.34], pants: [0.18, 0.18, 0.20], // green deli apron!
      }, { armMode: 'wave', waveOffset: 2.2 });
      batch.pushBox(s4.x + 0.6, y + 0.10, s4.z + 0.9, 0.16, 0.20, 0.16, 0.4, 0.98, 0.44, 0.12, 0.2, 0.35);
      batch.pushBox(s4.x + 0.95, y + 0.08, s4.z + 1.15, 0.20, 0.14, 0.16, 1.2, 0.20, 0.86, 0.36, 0.2, 0.35);

      this._drawAlertMarker(batch, s4.x, y + 3.0, s4.z, time, 4.1, 1.0, 0.18, 0.22);
    }

    // ── SCENE 5: North Williamsburg Warehouse Hustle (bk-under-el-north, x=407, z=298) ──
    const s5 = byId['bk-under-el-north'] || this.muggingSpots[5];
    if (s5) {
      const y = s5.y;
      this._drawPerson(batch, s5.x - 1.0, y, s5.z, Math.PI * 0.5, {
        skin: [0.66, 0.44, 0.30], hair: [0.12, 0.10, 0.10],
        top: [0.78, 0.16, 0.18], pants: [0.14, 0.18, 0.28], hat: 'beanie', hatColor: [0.92, 0.78, 0.22],
      }, { armMode: 'lunge', thrust: Math.sin(time * 3.6) * 0.14 });
      this._drawPerson(batch, s5.x + 1.0, y, s5.z, -Math.PI * 0.5, {
        skin: [0.92, 0.74, 0.58], hair: [0.22, 0.14, 0.08],
        top: [0.24, 0.44, 0.76], pants: [0.28, 0.26, 0.22], prop: 'bag', propColor: [0.64, 0.46, 0.24],
      }, { armMode: 'handsUp', shake: Math.sin(time * 18) * 0.03 });
      const pace = Math.sin(time * 1.6) * 2.0;
      this._drawPerson(batch, s5.x + pace, y, s5.z + 1.8, Math.cos(time * 1.6) > 0 ? Math.PI * 0.5 : -Math.PI * 0.5, {
        skin: [0.78, 0.58, 0.44], hair: [0.10, 0.10, 0.12],
        top: [0.16, 0.18, 0.22], pants: [0.12, 0.12, 0.16], sunglasses: true,
      }, { swing: time * 7, bob: Math.abs(Math.sin(time * 7)) * 0.06 });

      this._drawAlertMarker(batch, s5.x, y + 3.0, s5.z, time, 5.2, 1.0, 0.68, 0.14);
    }
  }

  render(batch) {
    const time = this._time || 0;

    // 1. Render all 6 iconic live Brooklyn mugging vignettes!
    this._renderBrooklynMuggings(batch, time);

    // 2. Times Square throng + camera flash bursts
    for (let i = 0; i < this.timesSquare.length; i++) {
      const p = this.timesSquare[i];
      const swing = p.stationary ? 0 : (time * p.speed * 4.2 + p.phase);
      const bob = p.isPerformer
        ? Math.abs(Math.sin(time * 6.0 + p.phase)) * 0.14
        : (p.stationary ? 0 : Math.abs(Math.sin(swing)) * 0.06);
      const armMode = p.isPerformer ? 'wave' : (p.stationary ? 'walk' : 'walk');
      const yaw = p.isPerformer ? (p.yaw + Math.sin(time * 1.8 + p.phase) * 0.9) : p.yaw;

      this._drawPerson(batch, p.x, GROUND_Y + 1, p.z, yaw, p.style, {
        swing,
        bob,
        armMode,
        waveOffset: p.phase,
      });

      // Crisp bright white camera flash pulse!
      if (p.flashTimer > 0.02) {
        const fx = p.x + Math.sin(yaw) * 0.55;
        const fz = p.z + Math.cos(yaw) * 0.55;
        batch.pushBox(fx, GROUND_Y + 2.34, fz, 0.42, 0.42, 0.42, time * 8, 1.0, 0.98, 0.92, 6.5, 0.1);
      }
    }

    // 3. Midtown & FiDi Wall Street commuters
    for (let i = 0; i < this.commuters.length; i++) {
      const p = this.commuters[i];
      const x = p.axis === 'z' ? p.fixed : p.pos;
      const z = p.axis === 'z' ? p.pos : p.fixed;
      const yaw = p.axis === 'z'
        ? (p.dir > 0 ? 0 : Math.PI)
        : (p.dir > 0 ? Math.PI * 0.5 : -Math.PI * 0.5);
      const swing = time * p.speed * 4.2 + p.phase;
      this._drawPerson(batch, x, GROUND_Y + 1, z, yaw, p.style, {
        swing,
        bob: Math.abs(Math.sin(swing)) * 0.07,
      });
    }

    // 4. Brooklyn Bridge promenade walkers
    for (let i = 0; i < this.bridgeWalkers.length; i++) {
      const p = this.bridgeWalkers[i];
      const pausing = p.pausesToLook && Math.sin(time * 0.45 + p.phase) > 0.72;
      const yaw = pausing ? Math.PI : (p.dir > 0 ? Math.PI * 0.5 : -Math.PI * 0.5);
      const swing = pausing ? 0 : (time * p.speed * (p.isJogger ? 4.8 : 3.8) + p.phase);
      const by = brooklynBridgePromenadeY(p.x);
      this._drawPerson(batch, p.x, by, p.z, yaw, p.style, {
        swing,
        bob: pausing ? 0 : Math.abs(Math.sin(swing)) * (p.isJogger ? 0.12 : 0.05),
      });
    }

    // 5. Central Park Reservoir joggers
    for (let i = 0; i < this.parkJoggers.length; i++) {
      const j = this.parkJoggers[i];
      const x = j.cx + Math.cos(j.angle) * j.rx;
      const z = j.cz + Math.sin(j.angle) * j.rz;
      const tx = -Math.sin(j.angle) * j.rx * Math.sign(j.angularSpeed);
      const tz = Math.cos(j.angle) * j.rz * Math.sign(j.angularSpeed);
      const yaw = Math.atan2(tx, tz);
      const fy = this._getGroundY(x, z);
      const swing = time * 10.5 + j.phase;
      this._drawPerson(batch, x, fy, z, yaw, j.style, {
        swing,
        bob: Math.abs(Math.sin(swing)) * 0.11,
      });
    }

    // 6. Central Park strollers & dog walkers (with tiny trotting voxel dogs!)
    for (let i = 0; i < this.parkStrollers.length; i++) {
      const s = this.parkStrollers[i];
      let x = 190, z = 160, yaw = 0;
      if (s.loop.type === 'oval') {
        const a = s.t * Math.PI * 2;
        x = s.loop.cx + Math.cos(a) * s.loop.rx;
        z = s.loop.cz + Math.sin(a) * s.loop.rz;
        yaw = Math.atan2(-Math.sin(a) * s.loop.rx * s.dir, Math.cos(a) * s.loop.rz * s.dir);
      } else {
        x = s.loop.x0 + (s.loop.x1 - s.loop.x0) * s.t + s.offset * 0.4;
        z = s.loop.z0 + (s.loop.z1 - s.loop.z0) * s.t;
        yaw = Math.atan2((s.loop.x1 - s.loop.x0) * s.dir, (s.loop.z1 - s.loop.z0) * s.dir);
      }
      const fy = this._getGroundY(x, z);
      const swing = time * 5.2 + s.phase;
      this._drawPerson(batch, x, fy, z, yaw, s.style, {
        swing,
        bob: Math.abs(Math.sin(swing)) * 0.05,
      });
      if (s.hasDog) {
        const dx = x + Math.sin(yaw) * 1.15 + Math.cos(yaw) * 0.55;
        const dz = z + Math.cos(yaw) * 1.15 - Math.sin(yaw) * 0.55;
        this._drawDog(batch, dx, this._getGroundY(dx, dz), dz, yaw, s.dogColor, time, s.phase);
      }
    }

    // 7. Central Park Sheep Meadow & Great Lawn picnickers/sunbathers
    for (let i = 0; i < this.parkLoungers.length; i++) {
      const m = this.parkLoungers[i];
      const fy = this._getGroundY(m.x, m.z);
      this._drawPerson(batch, m.x, fy, m.z, m.yaw, m.style, {
        seated: m.pose === 'seated',
        armMode: m.pose === 'stretch' ? 'wave' : 'walk',
        waveOffset: m.phase,
        bob: m.pose === 'chat' ? Math.sin(time * 2.4 + m.phase) * 0.02 : 0,
      });
    }

    // 8. Brooklyn Streetball 3v3 pickup game + arcing orange basketball!
    for (let i = 0; i < this.streetballPlayers.length; i++) {
      const p = this.streetballPlayers[i];
      const dx = Math.sin(time * 2.4 + p.phase) * 1.1;
      const dz = Math.cos(time * 1.9 + p.phase) * 1.1;
      p.x = p.homeX + dx;
      p.z = p.homeZ + dz;
      const hop = Math.max(0, Math.sin(time * 5.2 + p.phase)) * 0.22;
      this._drawPerson(batch, p.x, GROUND_Y + 1, p.z, p.yaw + Math.sin(time * 1.4 + p.phase) * 0.5, p.style, {
        swing: time * 9 + p.phase,
        bob: hop,
        armMode: i === this.streetballState.toIdx ? 'handsUp' : 'walk',
      });
    }
    const sb = this.streetballState;
    const pA = this.streetballPlayers[sb.fromIdx];
    const pB = this.streetballPlayers[sb.toIdx];
    if (pA && pB) {
      const bt = sb.t;
      const bx = pA.x + (pB.x - pA.x) * bt;
      const bz = pA.z + (pB.z - pA.z) * bt;
      const by = GROUND_Y + 2.3 + Math.sin(bt * Math.PI) * 1.95;
      batch.pushBox(bx, by, bz, 0.34, 0.34, 0.34, time * 7, 0.96, 0.42, 0.08, 0.25, 0.45);
    }

    // 9. Brooklyn neighborhood locals (stoop-sitters, bodega shoppers, DUMBO photographers)
    for (let i = 0; i < this.brooklynLocals.length; i++) {
      const b = this.brooklynLocals[i];
      const fy = b.seated ? GROUND_Y + 1.85 : GROUND_Y + 1;
      const swing = b.speed > 0 ? (time * b.speed * 4.2 + b.phase) : 0;
      this._drawPerson(batch, b.x, fy, b.z, b.yaw, b.style, {
        seated: !!b.seated,
        swing,
        bob: b.speed > 0 ? Math.abs(Math.sin(swing)) * 0.05 : 0,
      });
    }
  }
}
