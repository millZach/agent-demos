import { WATER_LEVEL, GROUND_Y, WORLD_X, WORLD_Z } from '../core/contracts.js';
import { mulberry32 } from '../core/voxelStore.js';

const TWO_PI = Math.PI * 2;
const WATER_SURFACE_Y = WATER_LEVEL + 0.85; // 12.85 rendered water surface
const PARK_TOP_Y = GROUND_Y + 1.0;          // 15.0 sidewalk/park top surface

// Fallback iconic Manhattan manhole steam vents (used if store.steamVents is sparse/empty)
const FALLBACK_STEAM_VENTS = [
  // 42nd Street Manhattanhenge corridor
  [104, 14, 290], [134, 14, 290], [166, 14, 290], [188, 14, 290],
  [214, 14, 290], [238, 14, 290], [262, 14, 290], [292, 14, 290],
  // Times Square & Broadway
  [172, 14, 268], [184, 14, 276], [192, 14, 298], [178, 14, 308],
  [162, 14, 282], [192, 14, 334], [192, 14, 366],
  // Midtown Fifth / Park / Lex / 34th St
  [258, 14, 268], [258, 14, 312], [258, 14, 342], [288, 14, 304],
  [288, 14, 338], [208, 14, 322], [244, 14, 322], [228, 14, 354],
  // Flatiron / SoHo cast-iron district
  [124, 14, 398], [160, 14, 404], [142, 14, 418], [176, 14, 418],
  [124, 14, 434], [160, 14, 444], [192, 14, 428],
  // Wall St / Financial District / Chinatown
  [214, 14, 450], [258, 14, 450], [192, 14, 474], [222, 14, 482],
  [258, 14, 488], [198, 14, 514], [236, 14, 514], [162, 14, 502],
  // Central Park South / Plaza fringe
  [160, 14, 226], [226, 14, 226], [258, 14, 226],
];

// Default Brooklyn mugging alley anchors (matches contracts.js BROOKLYN_MUGGING_SPOTS)
const DEFAULT_BROOKLYN_SPOTS = [
  { x: 407, z: 298, hero: false },
  { x: 432, z: 338, hero: true },
  { x: 406, z: 372, hero: true },
  { x: 408, z: 438, hero: false },
  { x: 434, z: 484, hero: false },
  { x: 406, z: 512, hero: false },
];

function clamp01(v) {
  return v < 0 ? 0 : (v > 1 ? 1 : v);
}

function smoothstep(edge0, edge1, x) {
  const t = clamp01((x - edge0) / (edge1 - edge0));
  return t * t * (3 - 2 * t);
}

function lerp(a, b, t) {
  return a + (b - a) * t;
}

/**
 * Compute normalized atmospheric mood weights from 24h timeOfDay.
 * Peak sunrise is around 5.6..7.2 (default 6.15), sunset 17.6..19.4.
 */
function computeAtmosphereMood(timeOfDay) {
  const t = ((timeOfDay % 24) + 24) % 24;
  const sunriseDist = Math.abs(t - 6.25);
  const sunsetDist = Math.abs(t - 18.4);
  const sunriseWeight = Math.exp(-(sunriseDist * sunriseDist) / 2.2);
  const sunsetWeight = Math.exp(-(sunsetDist * sunsetDist) / 2.4);
  const golden = clamp01(sunriseWeight + sunsetWeight);

  // Smooth daylight factor (0 = deep night, 1 = bright day)
  const dawn = smoothstep(4.6, 7.2, t);
  const dusk = 1.0 - smoothstep(17.2, 20.0, t);
  const day = dawn * dusk;
  const night = clamp01(1.0 - day);

  return { t, sunrise: sunriseWeight, sunset: sunsetWeight, golden, day, night };
}

function normalizeVec3Entry(entry) {
  if (!entry) return null;
  if (Array.isArray(entry) && entry.length >= 3) {
    return { x: Number(entry[0]), y: Number(entry[1]), z: Number(entry[2]) };
  }
  if (typeof entry === 'object' && Number.isFinite(entry.x) && Number.isFinite(entry.z)) {
    return { x: entry.x, y: Number.isFinite(entry.y) ? entry.y : GROUND_Y, z: entry.z };
  }
  return null;
}

function normalizeXZEntry(entry) {
  if (!entry) return null;
  if (Array.isArray(entry) && entry.length >= 2) {
    return { x: Number(entry[0]), z: Number(entry[1]), hero: false };
  }
  if (typeof entry === 'object' && Number.isFinite(entry.x) && Number.isFinite(entry.z)) {
    return { x: entry.x, z: entry.z, hero: Boolean(entry.hero) };
  }
  return null;
}

/**
 * Atmospheric Particles, NYC Steam, Wildlife & Dynamic Environmental Effects.
 * Pure WebGL2-friendly zero-allocation per-frame emitter writing into InstanceBatch.
 */
export class ParticleWildlifeSystem {
  constructor(store) {
    this.store = store || null;
    this.rng = mulberry32(20250615);
    this.time = 0;
    this.timeOfDay = 6.15;
    this.camPos = [346, 36, 514];
    this.mood = computeAtmosphereMood(this.timeOfDay);
    this.lastRenderedCount = 0;

    // Locate dynamic hero landmarks (with exact spec fallbacks)
    this.bethesdaPos = this._resolveBethesdaPos();
    this.torchPos = this._resolveTorchPos();
    this.muggingSpots = this._resolveMuggingSpots();

    // Build all persistent simulation pools once at startup
    this.steamVents = this._initSteamVents();
    this.steamPuffs = this._initSteamPuffs(this.steamVents);
    this.dustMotes = this._initDustMotes();
    this.mistWisps = this._initMistWisps();
    this.birds = this._initBirds();
    this.petals = this._initPetalsAndLeaves();
    this.fountainDrops = this._initFountainDrops();
    this.fountainRipples = this._initFountainRipples();
    this.ducks = this._initDucks();
    this.torchFlames = this._initTorchFlames();
    this.torchEmbers = this._initTorchEmbers();
    this.alleyBills = this._initAlleyBills();
    this.alleyMoths = this._initAlleyMoths();
    this.alleyWisps = this._initAlleyWisps();

    this._precomputeEstimatedCount();
  }

  _resolveBethesdaPos() {
    const lm = this.store?.landmarks?.centralPark;
    const b = normalizeVec3Entry(lm?.bethesda || lm?.bethesdaFountain);
    if (b) {
      return { x: b.x, y: b.y > 0 ? b.y : PARK_TOP_Y, z: b.z };
    }
    return { x: 210, y: PARK_TOP_Y, z: 184 };
  }

  _resolveTorchPos() {
    const lm = this.store?.landmarks?.downtown;
    const t = normalizeVec3Entry(lm?.libertyTorch || lm?.torch);
    if (t) return { x: t.x, y: t.y, z: t.z };

    // If statue base is stored, check nearby voxels for actual TORCH_FLAME (blockId 44)
    const sol = normalizeVec3Entry(lm?.statueOfLiberty || lm?.liberty);
    const cx = sol ? Math.round(sol.x) : 32;
    const cz = sol ? Math.round(sol.z) : 532;
    if (this.store && typeof this.store.get === 'function') {
      for (let y = 64; y <= 82; y++) {
        for (let dz = -8; dz <= 8; dz++) {
          for (let dx = -8; dx <= 8; dx++) {
            const x = cx + dx;
            const z = cz + dz;
            if (this.store.get(x, y, z) === 44) {
              return { x: x + 0.5, y: y + 0.65, z: z + 0.5 };
            }
          }
        }
      }
    }
    return { x: 32.5, y: 71.5, z: 532.5 };
  }

  _resolveMuggingSpots() {
    const raw = this.store?.landmarks?.brooklyn?.muggingSpots;
    if (Array.isArray(raw) && raw.length > 0) {
      const parsed = [];
      for (let i = 0; i < raw.length; i++) {
        const p = normalizeXZEntry(raw[i]);
        if (p) {
          p.hero = p.hero || i < 2;
          parsed.push(p);
        }
      }
      if (parsed.length > 0) return parsed;
    }
    return DEFAULT_BROOKLYN_SPOTS.map((s) => ({ ...s }));
  }

  _initSteamVents() {
    const vents = [];
    const pushUnique = (x, y, z, strength) => {
      if (x < 4 || x > WORLD_X - 4 || z < 4 || z > WORLD_Z - 4) return;
      for (let i = 0; i < vents.length; i++) {
        const dx = vents[i].x - x;
        const dz = vents[i].z - z;
        if (dx * dx + dz * dz < 16) return;
      }
      vents.push({ x, y, z, strength });
    };

    const storeVents = this.store?.steamVents;
    if (Array.isArray(storeVents)) {
      for (let i = 0; i < storeVents.length && vents.length < 44; i++) {
        const v = normalizeVec3Entry(storeVents[i]);
        if (v) {
          const isIconic = (v.z > 258 && v.z < 326) || (v.z > 460 && v.z < 525);
          // terrainRoads registers manhole vents at (x+0.5, GROUND_Y=14.0, z+0.5) flush on road
          pushUnique(Math.floor(v.x) + 0.5, v.y, Math.floor(v.z) + 0.5, isIconic ? 1.15 : 0.9);
        }
      }
    }

    for (let i = 0; i < FALLBACK_STEAM_VENTS.length && vents.length < 48; i++) {
      const [vx, vy, vz] = FALLBACK_STEAM_VENTS[i];
      const isIconic = vz === 290 || (vz >= 264 && vz <= 316) || vz >= 470;
      pushUnique(vx + 0.5, vy, vz + 0.5, isIconic ? 1.2 : 0.95);
    }

    return vents;
  }

  _initSteamPuffs(vents) {
    const rng = this.rng;
    const puffs = [];
    for (let vi = 0; vi < vents.length; vi++) {
      const v = vents[vi];
      const count = v.strength > 1.05 ? 8 : 6;
      for (let i = 0; i < count; i++) {
        puffs.push({
          ventIdx: vi,
          phase: i / count + rng() * (0.5 / count),
          speed: 0.11 + rng() * 0.08,
          driftX: 1.8 + rng() * 2.4,
          driftZ: -1.4 + rng() * 2.8,
          swirlAmp: 0.35 + rng() * 0.75,
          swirlFreq: 1.1 + rng() * 1.4,
          swirlPhase: rng() * TWO_PI,
          baseSize: (0.24 + rng() * 0.14) * v.strength,
          growSize: (0.58 + rng() * 0.44) * v.strength,
          height: (5.5 + rng() * 4.5) * v.strength,
          spinSpeed: (rng() - 0.5) * 0.9,
          rot0: rng() * TWO_PI,
          tint: rng() * 0.08,
        });
      }
    }
    return puffs;
  }

  _initDustMotes() {
    const rng = this.rng;
    const motes = [];
    const addZone = (count, x0, x1, y0, y1, z0, z1, kind) => {
      for (let i = 0; i < count; i++) {
        motes.push({
          bx: lerp(x0, x1, rng()),
          by: lerp(y0, y1, rng()),
          bz: lerp(z0, z1, rng()),
          ampX: 0.6 + rng() * 2.0,
          ampY: 0.4 + rng() * 1.4,
          ampZ: 0.6 + rng() * 2.0,
          freq: 0.28 + rng() * 0.55,
          phase: rng() * TWO_PI,
          twinkleFreq: 1.5 + rng() * 2.8,
          size: 0.10 + rng() * 0.10,
          kind, // 0=park, 1=bridge, 2=manhattanhenge, 3=harbor
        });
      }
    };

    // Central Park sun-drenched meadows, Bethesda, Bow Bridge, Reservoir
    addZone(105, 132, 250, 15.8, 29.0, 42, 214, 0);
    // Brooklyn Bridge promenade & Gothic arch sunbeams
    addZone(48, 312, 392, 21.0, 48.0, 456, 472, 1);
    // Manhattanhenge cross streets (42nd St hero canyon + 34th + 23rd)
    addZone(52, 108, 314, 16.0, 42.0, 286, 295, 2);
    addZone(20, 118, 308, 16.0, 34.0, 319, 325, 2);
    addZone(16, 128, 296, 16.0, 30.0, 351, 357, 2);
    // Battery Park & East River waterfront shimmering motes
    addZone(28, 140, 336, 14.5, 24.0, 476, 548, 3);

    return motes;
  }

  _initMistWisps() {
    // Disabled: opaque instanced boxes read as flat floating slabs at close range.
    // Atmospheric morning haze is handled by volumetric fog & crepuscular god-rays.
    return [];
  }

  _initBirds() {
    const rng = this.rng;
    const birds = [];
    const spawnFlock = (count, cx, cy, cz, rx, ry, rz, speedMin, speedMax, species, fig8) => {
      for (let i = 0; i < count; i++) {
        birds.push({
          cx: cx + (rng() - 0.5) * 6,
          cy: cy + (rng() - 0.5) * 6,
          cz: cz + (rng() - 0.5) * 6,
          rx: rx * (0.72 + rng() * 0.52),
          ry: ry * (0.65 + rng() * 0.65),
          rz: rz * (0.72 + rng() * 0.52),
          omega: (speedMin + rng() * (speedMax - speedMin)) * (rng() < 0.35 ? -1 : 1),
          phase: rng() * TWO_PI,
          bobPhase: rng() * TWO_PI,
          flapFreq: (species === 'pigeon' ? 9.5 : 5.8) + rng() * 2.8,
          flapPhase: rng() * TWO_PI,
          scale: species === 'pigeon' ? 0.78 + rng() * 0.24 : 0.96 + rng() * 0.34,
          species, // 'gull' | 'pigeon'
          fig8,
          x: cx,
          y: cy,
          z: cz,
          rotY: 0,
          wingLift: 0,
          wingThick: 0.11,
          tone: rng(),
        });
      }
    };

    // 1. East River & Brooklyn Bridge Gothic towers seagulls (20 birds)
    spawnFlock(12, 352, 54, 464, 30, 6.5, 22, 0.24, 0.38, 'gull', true);
    spawnFlock(8, 352, 36, 442, 22, 4.5, 28, 0.28, 0.42, 'gull', false);

    // 2. Central Park Reservoir & Lake / Bow Bridge (16 birds)
    spawnFlock(8, 192, 30, 70, 32, 4.5, 20, 0.22, 0.34, 'gull', true);
    spawnFlock(8, 196, 24, 166, 22, 3.6, 15, 0.34, 0.52, 'pigeon', false);

    // 3. Statue of Liberty & Battery Park harbor gulls (12 birds)
    spawnFlock(12, 34, 68, 530, 18, 6.0, 18, 0.26, 0.42, 'gull', false);

    // 4. Times Square city pigeons (10 birds)
    spawnFlock(10, 180, 36, 288, 17, 4.2, 18, 0.38, 0.56, 'pigeon', true);

    return birds;
  }

  _initPetalsAndLeaves() {
    const rng = this.rng;
    const items = [];
    const spawnZone = (count, x0, x1, z0, z1, yTop, kind) => {
      for (let i = 0; i < count; i++) {
        const bx = lerp(x0, x1, rng());
        const bz = lerp(z0, z1, rng());
        items.push({
          bx,
          bz,
          yTop: yTop + rng() * 5.0,
          yBot: PARK_TOP_Y - 1.8, // stops naturally near ground/water
          y: lerp(PARK_TOP_Y, yTop + 4.0, rng()),
          fallSpeed: (kind === 'cherry' ? 0.55 : 0.72) + rng() * 0.55,
          swirlR: 0.7 + rng() * 1.4,
          swirlFreq: 1.0 + rng() * 1.5,
          phase: rng() * TWO_PI,
          driftX: 0.35 + rng() * 0.55,
          driftZ: -0.25 + rng() * 0.5,
          spin: (rng() - 0.5) * 3.8,
          rot0: rng() * TWO_PI,
          size: (kind === 'cherry' ? 0.14 : 0.18) + rng() * 0.08,
          kind, // 'cherry' | 'gold' | 'red'
          tone: rng(),
          // current sim pos
          x: bx,
          z: bz,
          rotY: 0,
        });
      }
    };

    // Cherry blossoms around Reservoir & Bow Bridge & Battery Park
    spawnZone(42, 140, 244, 40, 102, 22.5, 'cherry');
    spawnZone(22, 168, 222, 146, 178, 21.5, 'cherry');
    spawnZone(11, 166, 228, 526, 548, 20.5, 'cherry');

    // Golden & crimson autumn maple leaves around Bow Bridge, Gapstow & Bethesda
    spawnZone(20, 210, 248, 196, 220, 22.5, 'gold');
    spawnZone(18, 210, 248, 196, 220, 22.0, 'red');
    spawnZone(14, 154, 216, 148, 182, 22.0, 'gold');
    spawnZone(13, 184, 232, 172, 196, 21.5, 'red');

    return items;
  }

  _initFountainDrops() {
    const rng = this.rng;
    const drops = [];
    // Upper Angel of the Waters spray arcs (34 droplets)
    for (let i = 0; i < 34; i++) {
      drops.push({
        tier: 0,
        angle: (i / 34) * TWO_PI + (rng() - 0.5) * 0.18,
        speedH: 1.55 + rng() * 1.15,
        speedV: 3.1 + rng() * 1.35,
        life: 0.95 + rng() * 0.35,
        phase: rng(),
        size: 0.12 + rng() * 0.08,
      });
    }
    // Lower cascade rim droplets (18 droplets)
    for (let i = 0; i < 18; i++) {
      drops.push({
        tier: 1,
        angle: (i / 18) * TWO_PI + (rng() - 0.5) * 0.25,
        speedH: 1.8 + rng() * 0.95,
        speedV: 1.6 + rng() * 0.75,
        life: 0.72 + rng() * 0.25,
        phase: rng(),
        size: 0.14 + rng() * 0.07,
      });
    }
    return drops;
  }

  _initFountainRipples() {
    const ripples = [];
    for (let i = 0; i < 12; i++) {
      ripples.push({
        angle: (i / 12) * TWO_PI,
        phase: i / 12,
        speed: 0.42 + (i % 3) * 0.09,
        maxR: 3.8 + (i % 2) * 0.7,
      });
    }
    return ripples;
  }

  _initDucks() {
    const rng = this.rng;
    const ducks = [];
    const specs = [
      // Central Park Lake ducks paddling west & east of Bow Bridge
      { cx: 173, cz: 162, rx: 9.5, rz: 4.5, omega: 0.24, male: true, swan: false },
      { cx: 175, cz: 163, rx: 7.2, rz: 3.8, omega: 0.21, male: false, swan: false },
      { cx: 168, cz: 160, rx: 6.5, rz: 3.6, omega: -0.19, male: true, swan: false },
      { cx: 209, cz: 161, rx: 10.5, rz: 4.8, omega: 0.20, male: false, swan: true },
      { cx: 214, cz: 162, rx: 8.5, rz: 4.2, omega: -0.22, male: true, swan: false },
      { cx: 217, cz: 159, rx: 7.0, rz: 3.5, omega: 0.26, male: false, swan: false },
      { cx: 202, cz: 165, rx: 6.2, rz: 3.2, omega: 0.18, male: true, swan: false },
      { cx: 184, cz: 156, rx: 5.5, rz: 3.0, omega: -0.23, male: false, swan: false },
      // Central Park Pond near Gapstow Bridge
      { cx: 229, cz: 208, rx: 6.2, rz: 3.2, omega: 0.25, male: false, swan: true },
      { cx: 233, cz: 209, rx: 5.0, rz: 2.6, omega: -0.22, male: true, swan: false },
      { cx: 225, cz: 207, rx: 4.5, rz: 2.5, omega: 0.28, male: false, swan: false },
    ];
    for (let i = 0; i < specs.length; i++) {
      const s = specs[i];
      ducks.push({
        ...s,
        phase: rng() * TWO_PI,
        bobPhase: rng() * TWO_PI,
        x: s.cx,
        z: s.cz,
        rotY: 0,
      });
    }
    return ducks;
  }

  _initTorchFlames() {
    const rng = this.rng;
    const flames = [];
    // Layered flickering tongues: inner white-gold, mid gold-orange, outer ember-orange
    for (let i = 0; i < 18; i++) {
      const layer = i < 5 ? 0 : (i < 12 ? 1 : 2);
      flames.push({
        layer,
        angle: rng() * TWO_PI,
        radius: layer === 0 ? rng() * 0.22 : (layer === 1 ? 0.15 + rng() * 0.32 : 0.28 + rng() * 0.42),
        baseY: layer === 0 ? 0.2 : (layer === 1 ? 0.65 : 1.05),
        heightAmp: 0.45 + rng() * 0.65,
        flickerFreq: 6.5 + rng() * 8.0,
        phase: rng() * TWO_PI,
        sx: layer === 0 ? 0.42 + rng() * 0.18 : (layer === 1 ? 0.36 + rng() * 0.22 : 0.24 + rng() * 0.2),
        sy: layer === 0 ? 0.85 + rng() * 0.45 : (layer === 1 ? 0.72 + rng() * 0.5 : 0.55 + rng() * 0.48),
      });
    }
    return flames;
  }

  _initTorchEmbers() {
    const rng = this.rng;
    const embers = [];
    for (let i = 0; i < 28; i++) {
      const isSmoke = i >= 20;
      embers.push({
        isSmoke,
        phase: rng(),
        speed: isSmoke ? (0.14 + rng() * 0.1) : (0.34 + rng() * 0.3),
        rise: isSmoke ? (6.5 + rng() * 6.0) : (4.2 + rng() * 6.5),
        swirlR: isSmoke ? (0.7 + rng() * 1.1) : (0.45 + rng() * 1.2),
        swirlFreq: 2.2 + rng() * 3.0,
        angle0: rng() * TWO_PI,
        driftX: 1.0 + rng() * 1.6,
        driftZ: -0.6 + rng() * 1.2,
        size: isSmoke ? (0.38 + rng() * 0.28) : (0.12 + rng() * 0.10),
      });
    }
    return embers;
  }

  _initAlleyBills() {
    const rng = this.rng;
    const bills = [];
    for (let si = 0; si < this.muggingSpots.length; si++) {
      const spot = this.muggingSpots[si];
      const count = spot.hero ? 8 : 4;
      for (let i = 0; i < count; i++) {
        bills.push({
          cx: spot.x + (rng() - 0.5) * 4.8,
          cz: spot.z + (rng() - 0.5) * 4.8,
          yBase: PARK_TOP_Y + 0.55 + rng() * 1.4,
          ampY: 0.7 + rng() * 1.6,
          swirlR: 0.6 + rng() * 1.3,
          freq: 0.8 + rng() * 1.0,
          spin: (rng() - 0.5) * 4.6,
          phase: rng() * TWO_PI,
        });
      }
    }
    return bills;
  }

  _initAlleyMoths() {
    const rng = this.rng;
    const moths = [];
    for (let si = 0; si < this.muggingSpots.length; si++) {
      const spot = this.muggingSpots[si];
      const count = spot.hero ? 7 : 5;
      // Offset toward alley sodium streetlamp height
      const lampX = spot.x + 2.2;
      const lampZ = spot.z - 2.0;
      for (let i = 0; i < count; i++) {
        moths.push({
          cx: lampX,
          cy: PARK_TOP_Y + 4.3 + (rng() - 0.5) * 0.9,
          cz: lampZ,
          rx: 0.45 + rng() * 0.95,
          ry: 0.25 + rng() * 0.55,
          rz: 0.45 + rng() * 0.95,
          omega: (2.8 + rng() * 3.8) * (rng() < 0.5 ? 1 : -1),
          phase: rng() * TWO_PI,
          size: 0.08 + rng() * 0.05,
        });
      }
    }
    return moths;
  }

  _initAlleyWisps() {
    const rng = this.rng;
    const wisps = [];
    for (let si = 0; si < this.muggingSpots.length; si++) {
      const spot = this.muggingSpots[si];
      for (let i = 0; i < 3; i++) {
        wisps.push({
          bx: spot.x + (rng() - 0.5) * 5.2,
          bz: spot.z + (rng() - 0.5) * 5.2,
          phase: rng(),
          speed: 0.16 + rng() * 0.12,
          rise: 3.4 + rng() * 2.4,
          swirl: 0.35 + rng() * 0.4,
          size: 0.10 + rng() * 0.08,
          isSpark: spot.hero && i === 0,
        });
      }
    }
    return wisps;
  }

  _precomputeEstimatedCount() {
    this.lastRenderedCount =
      this.steamPuffs.length +
      this.dustMotes.length +
      this.mistWisps.length +
      this.birds.length * 3 +
      this.petals.length +
      this.fountainDrops.length +
      this.fountainRipples.length +
      this.ducks.length * 3 +
      this.torchFlames.length +
      this.torchEmbers.length +
      this.alleyBills.length +
      this.alleyMoths.length +
      this.alleyWisps.length;
  }

  update(dt, time, timeOfDay, camPos) {
    const safeDt = Number.isFinite(dt) ? Math.min(Math.max(dt, 0), 0.1) : 0.016;
    this.time = Number.isFinite(time) ? time : (this.time + safeDt);
    if (Number.isFinite(timeOfDay)) {
      this.timeOfDay = timeOfDay;
    }
    this.mood = computeAtmosphereMood(this.timeOfDay);

    if (camPos && camPos.length >= 3) {
      this.camPos[0] = camPos[0];
      this.camPos[1] = camPos[1];
      this.camPos[2] = camPos[2];
    }

    const t = this.time;

    // Update animated flocks (birds)
    for (let i = 0; i < this.birds.length; i++) {
      const b = this.birds[i];
      const a = b.phase + t * b.omega;
      const cosA = Math.cos(a);
      const sinA = Math.sin(a);
      let vx, vz;
      if (b.fig8) {
        b.x = b.cx + b.rx * sinA;
        b.z = b.cz + b.rz * Math.sin(2.0 * a) * 0.55;
        vx = b.rx * cosA * b.omega;
        vz = b.rz * Math.cos(2.0 * a) * 1.1 * b.omega;
      } else {
        b.x = b.cx + b.rx * cosA;
        b.z = b.cz + b.rz * sinA;
        vx = -b.rx * sinA * b.omega;
        vz = b.rz * cosA * b.omega;
      }
      b.y = b.cy + Math.sin(a * 1.3 + b.bobPhase) * b.ry;
      b.rotY = Math.atan2(vx, vz);

      // Gentle soaring pause on gulls during gentle banking
      const glide = b.species === 'gull' ? Math.max(0.25, 0.65 + 0.35 * Math.sin(t * 0.9 + b.flapPhase)) : 1.0;
      const flap = Math.sin(t * b.flapFreq + b.flapPhase) * glide;
      b.wingLift = flap * 0.24 * b.scale;
      b.wingThick = (0.08 + Math.abs(flap) * 0.06) * b.scale;
    }

    // Update fluttering cherry petals & autumn leaves
    for (let i = 0; i < this.petals.length; i++) {
      const p = this.petals[i];
      p.y -= p.fallSpeed * safeDt;
      if (p.y < p.yBot) {
        p.y = p.yTop;
      }
      const prog = 1.0 - clamp01((p.y - p.yBot) / (p.yTop - p.yBot));
      const ang = p.phase + t * p.swirlFreq;
      p.x = p.bx + Math.cos(ang) * p.swirlR + prog * p.driftX * 6.0;
      p.z = p.bz + Math.sin(ang * 0.9) * p.swirlR + prog * p.driftZ * 6.0;
      p.rotY = p.rot0 + t * p.spin;
    }

    // Update paddling ducks on Central Park Lake & The Pond
    for (let i = 0; i < this.ducks.length; i++) {
      const d = this.ducks[i];
      const a = d.phase + t * d.omega;
      const cosA = Math.cos(a);
      const sinA = Math.sin(a);
      d.x = d.cx + d.rx * cosA;
      d.z = d.cz + d.rz * sinA;
      const vx = -d.rx * sinA * d.omega;
      const vz = d.rz * cosA * d.omega;
      d.rotY = Math.atan2(vx, vz);
    }
  }

  render(batch) {
    if (!batch || typeof batch.pushBox !== 'function') return;

    const t = this.time;
    const { golden, day, night, sunrise } = this.mood;
    const camX = this.camPos[0];
    const camY = this.camPos[1];
    const camZ = this.camPos[2];

    let count = 0;

    // ------------------------------------------------------------------
    // 1. Iconic NYC Street Steam Plumes
    // ------------------------------------------------------------------
    const srBase = lerp(lerp(0.56, 0.88, day), 0.98, golden);
    const sgBase = lerp(lerp(0.52, 0.91, day), 0.82, golden);
    const sbBase = lerp(lerp(0.50, 0.95, day), 0.66, golden);
    const steamEmissivePeak = lerp(0.10, 0.34, golden) + night * 0.09;

    for (let i = 0; i < this.steamPuffs.length; i++) {
      const p = this.steamPuffs[i];
      const v = this.steamVents[p.ventIdx];
      const ddx = v.x - camX;
      const ddy = v.y - camY;
      const ddz = v.z - camZ;
      const distSq = ddx * ddx + ddz * ddz;
      if (distSq > 140000) continue; // > ~374 blocks
      if (distSq + ddy * ddy < 121) continue; // cull < 11 blocks so no flat cube fills lens

      const age = (p.phase + t * p.speed) % 1.0;
      const riseCurve = Math.pow(age, 0.86);
      const swayX = Math.sin(t * p.swirlFreq + p.swirlPhase + age * 3.8) * p.swirlAmp * age;
      const swayZ = Math.cos(t * (p.swirlFreq * 0.8) + p.swirlPhase + age * 3.1) * p.swirlAmp * age;

      const x = v.x + p.driftX * age * age + swayX;
      const y = v.y + 0.15 + riseCurve * p.height;
      const z = v.z + p.driftZ * age * age + swayZ;

      const nearDistSq = (x - camX) * (x - camX) + (y - camY) * (y - camY) + (z - camZ) * (z - camZ);
      const nearFade = smoothstep(10.0, 22.0, Math.sqrt(nearDistSq));
      if (nearFade <= 0.05) continue;

      // Grow gently then taper smoothly at end of life (delicate wisps, not chunky white slabs!)
      const envIn = smoothstep(0.0, 0.14, age);
      const envOut = 1.0 - smoothstep(0.55, 1.0, age);
      const size = (p.baseSize + p.growSize * Math.pow(age, 0.65)) * (0.35 + 0.65 * envIn) * (0.20 + 0.80 * envOut) * nearFade;
      if (size < 0.07) continue;

      const sy = size * lerp(0.76, 0.46, age);
      const shade = 0.84 + p.tint + (1.0 - age) * 0.10;
      const emissive = steamEmissivePeak * (0.30 + 0.70 * envOut) * (0.50 + 0.50 * age) * nearFade;

      batch.pushBox(
        x, y, z,
        size, sy, size * 0.90,
        p.rot0 + t * p.spinSpeed,
        clamp01(srBase * shade),
        clamp01(sgBase * shade),
        clamp01(sbBase * shade),
        emissive,
        0.96
      );
      count++;
    }

    // ------------------------------------------------------------------
    // 2. Golden Sunrise Sunbeam Dust Motes & Morning Mist Wisps
    // ------------------------------------------------------------------
    // Warm honey-gold at sunrise/sunset, soft sun-white midday, delicate firefly-gold at night
    const moteR = lerp(lerp(1.00, 1.00, day), 1.00, golden);
    const moteG = lerp(lerp(0.86, 0.94, day), 0.78, golden);
    const moteB = lerp(lerp(0.46, 0.74, day), 0.34, golden);
    const moteEmissiveBase = lerp(0.55, 1.65, golden) + night * 0.65;
    const moteSizeBoost = lerp(0.8, 1.25, golden);

    for (let i = 0; i < this.dustMotes.length; i++) {
      const m = this.dustMotes[i];
      const dx = m.bx - camX;
      const dy = m.by - camY;
      const dz = m.bz - camZ;
      if (dx * dx + dy * dy + dz * dz > 62500) continue; // > 250 blocks

      const a = t * m.freq + m.phase;
      const x = m.bx + Math.sin(a) * m.ampX;
      const y = m.by + Math.sin(a * 0.73 + 1.1) * m.ampY;
      const z = m.bz + Math.cos(a * 0.87) * m.ampZ;

      const twinkle = 0.52 + 0.48 * Math.sin(t * m.twinkleFreq + m.phase * 2.3);
      // At night keep Central Park motes alive as magical fireflies!
      const zoneVis = night > 0.5 ? (m.kind === 0 ? 1.0 : 0.42) : 1.0;
      const s = m.size * moteSizeBoost * (0.72 + 0.45 * twinkle) * zoneVis;
      if (s < 0.05) continue;

      const r = night > 0.5 && m.kind === 0 ? 0.92 : moteR;
      const g = night > 0.5 && m.kind === 0 ? 1.00 : moteG;
      const b = night > 0.5 && m.kind === 0 ? 0.42 : moteB;
      const em = moteEmissiveBase * (0.6 + 0.75 * twinkle);

      batch.pushBox(x, y, z, s, s, s, a * 0.4, r, g, b, em, 0.25);
      count++;
    }

    // Morning mist planks intentionally removed; atmospheric haze is rendered via volumetric fog & god-rays.

    // ------------------------------------------------------------------
    // 3. Flocks of Animated Voxel Pigeons & Seagulls (3 boxes each)
    // ------------------------------------------------------------------
    const birdSunEm = lerp(0.02, 0.22, golden);
    for (let i = 0; i < this.birds.length; i++) {
      const b = this.birds[i];
      const sc = b.scale;
      const sinR = Math.sin(b.rotY);
      const cosR = Math.cos(b.rotY);
      // Right vector perpendicular to forward (sinR, 0, cosR)
      const rightX = cosR;
      const rightZ = -sinR;
      const wingOff = 0.36 * sc;

      let br, bg, bb, wr, wg, wb;
      if (b.species === 'gull') {
        br = 0.94; bg = 0.94; bb = 0.96;
        wr = 0.80 + b.tone * 0.14; wg = 0.83 + b.tone * 0.12; wb = 0.88 + b.tone * 0.10;
      } else {
        // NYC pigeon palette: slate blue-grey with iridescent/charcoal wing variation
        br = 0.34 + b.tone * 0.14;
        bg = 0.37 + b.tone * 0.12;
        bb = 0.43 + b.tone * 0.12;
        wr = 0.24 + b.tone * 0.16;
        wg = 0.26 + b.tone * 0.14;
        wb = 0.31 + b.tone * 0.14;
      }

      // Slightly tint lit gull feathers warm at sunrise
      if (golden > 0.05) {
        const gt = golden * 0.16;
        br = lerp(br, 1.0, gt);
        bg = lerp(bg, 0.88, gt);
        bb = lerp(bb, 0.74, gt);
      }

      // Body
      batch.pushBox(b.x, b.y, b.z, 0.24 * sc, 0.18 * sc, 0.56 * sc, b.rotY, br, bg, bb, birdSunEm, 0.68);
      // Left Wing
      batch.pushBox(
        b.x - rightX * wingOff, b.y + b.wingLift, b.z - rightZ * wingOff,
        0.54 * sc, b.wingThick, 0.28 * sc,
        b.rotY + 0.08,
        wr, wg, wb, birdSunEm * 0.8, 0.72
      );
      // Right Wing
      batch.pushBox(
        b.x + rightX * wingOff, b.y + b.wingLift, b.z + rightZ * wingOff,
        0.54 * sc, b.wingThick, 0.28 * sc,
        b.rotY - 0.08,
        wr, wg, wb, birdSunEm * 0.8, 0.72
      );
      count += 3;
    }

    // ------------------------------------------------------------------
    // 4. Central Park Cherry Blossom Petals & Autumn Maple Leaves
    // ------------------------------------------------------------------
    const leafEm = lerp(0.05, 0.34, golden);
    for (let i = 0; i < this.petals.length; i++) {
      const p = this.petals[i];
      const dx = p.x - camX;
      const dz = p.z - camZ;
      if (dx * dx + dz * dz > 57600) continue; // > 240 blocks

      let r, g, b;
      if (p.kind === 'cherry') {
        r = 0.99;
        g = 0.62 + p.tone * 0.22;
        b = 0.74 + p.tone * 0.18;
      } else if (p.kind === 'gold') {
        r = 0.96;
        g = 0.62 + p.tone * 0.26;
        b = 0.12 + p.tone * 0.10;
      } else {
        r = 0.86 + p.tone * 0.12;
        g = 0.18 + p.tone * 0.18;
        b = 0.10 + p.tone * 0.08;
      }

      batch.pushBox(p.x, p.y, p.z, p.size, p.size * 0.28, p.size * 0.78, p.rotY, r, g, b, leafEm, 0.6);
      count++;
    }

    // ------------------------------------------------------------------
    // 5. Bethesda Fountain Cascading Water Spray & Swimming Ducks
    // ------------------------------------------------------------------
    const bx = this.bethesdaPos.x;
    const by = this.bethesdaPos.y;
    const bz = this.bethesdaPos.z;
    const fDistSq = (bx - camX) * (bx - camX) + (bz - camZ) * (bz - camZ);
    if (fDistSq < 78400) { // < 280 blocks
      const dropEm = lerp(0.45, 1.35, golden) + night * 0.35;
      const dr = lerp(0.76, 1.00, golden * 0.65);
      const dg = lerp(0.92, 0.94, golden * 0.45);
      const db = lerp(1.00, 0.82, golden * 0.45);

      for (let i = 0; i < this.fountainDrops.length; i++) {
        const d = this.fountainDrops[i];
        const u = (d.phase + t / d.life) % 1.0;
        const tm = u * d.life;
        const y0 = d.tier === 0 ? by + 3.8 : by + 1.5;
        const r0 = d.tier === 0 ? 0.35 : 1.15;
        const r = r0 + d.speedH * tm;
        const x = bx + Math.cos(d.angle) * r;
        const z = bz + Math.sin(d.angle) * r;
        const y = Math.max(by + 0.18, y0 + d.speedV * tm - 5.4 * tm * tm);
        const s = d.size * (0.75 + 0.45 * (1.0 - u));

        batch.pushBox(x, y, z, s, s * 1.35, s, d.angle, dr, dg, db, dropEm * (0.65 + 0.35 * (1.0 - u)), 0.15);
        count++;
      }

      // Expanding shimmering splash ripples on the basin
      for (let i = 0; i < this.fountainRipples.length; i++) {
        const rp = this.fountainRipples[i];
        const u = (rp.phase + t * rp.speed) % 1.0;
        const rad = 1.6 + u * rp.maxR;
        const ang = rp.angle + t * 0.2;
        const rx = bx + Math.cos(ang) * rad;
        const rz = bz + Math.sin(ang) * rad;
        const env = 1.0 - u;
        batch.pushBox(
          rx, by + 0.12, rz,
          0.45 * env + 0.12, 0.06, 0.18,
          ang + Math.PI * 0.5,
          0.86, 0.96, 1.0,
          dropEm * 0.55 * env,
          0.12
        );
        count++;
      }
    }

    // Swimming Voxel Ducks (Central Park Lake & Pond)
    for (let i = 0; i < this.ducks.length; i++) {
      const d = this.ducks[i];
      const bob = Math.sin(t * 2.8 + d.bobPhase) * 0.04;
      const y = WATER_SURFACE_Y + bob;
      const fx = Math.sin(d.rotY);
      const fz = Math.cos(d.rotY);

      if (d.swan) {
        // Graceful white swan
        batch.pushBox(d.x, y + 0.18, d.z, 0.52, 0.34, 0.86, d.rotY, 0.96, 0.95, 0.93, birdSunEm * 0.7, 0.55);
        batch.pushBox(d.x + fx * 0.42, y + 0.58, d.z + fz * 0.42, 0.20, 0.52, 0.22, d.rotY, 0.98, 0.97, 0.95, birdSunEm * 0.7, 0.52);
        batch.pushBox(d.x + fx * 0.58, y + 0.68, d.z + fz * 0.58, 0.12, 0.10, 0.22, d.rotY, 0.96, 0.46, 0.12, 0.05, 0.45);
      } else {
        // Cute mallard duck
        const bodyR = d.male ? 0.46 : 0.48;
        const bodyG = d.male ? 0.43 : 0.36;
        const bodyB = d.male ? 0.39 : 0.24;
        const headR = d.male ? 0.10 : 0.42;
        const headG = d.male ? 0.48 : 0.30;
        const headB = d.male ? 0.24 : 0.18;

        batch.pushBox(d.x, y + 0.14, d.z, 0.38, 0.24, 0.58, d.rotY, bodyR, bodyG, bodyB, 0.0, 0.72);
        batch.pushBox(d.x + fx * 0.24, y + 0.36, d.z + fz * 0.24, 0.24, 0.24, 0.24, d.rotY, headR, headG, headB, 0.0, 0.55);
        batch.pushBox(d.x + fx * 0.40, y + 0.32, d.z + fz * 0.40, 0.14, 0.08, 0.18, d.rotY, 0.98, 0.64, 0.10, 0.04, 0.45);
      }
      count += 3;
    }

    // ------------------------------------------------------------------
    // 6. Statue of Liberty Blazing Torch Flame & Embers
    // ------------------------------------------------------------------
    const tx = this.torchPos.x;
    const ty = this.torchPos.y;
    const tz = this.torchPos.z;
    for (let i = 0; i < this.torchFlames.length; i++) {
      const f = this.torchFlames[i];
      const pulse = 0.5 + 0.5 * Math.sin(t * f.flickerFreq + f.phase);
      const swayX = Math.sin(t * (f.flickerFreq * 0.55) + f.phase) * 0.14 * (f.layer + 1);
      const swayZ = Math.cos(t * (f.flickerFreq * 0.48) + f.phase) * 0.12 * (f.layer + 1);
      const x = tx + Math.cos(f.angle + t * 0.8) * f.radius + swayX;
      const y = ty + f.baseY + pulse * f.heightAmp;
      const z = tz + Math.sin(f.angle + t * 0.8) * f.radius + swayZ;
      const scale = 0.8 + 0.36 * pulse;

      let r, g, b, em;
      if (f.layer === 0) {
        r = 1.00; g = 0.98; b = 0.78; em = 6.2 + pulse * 1.4;
      } else if (f.layer === 1) {
        r = 1.00; g = 0.72; b = 0.16; em = 4.2 + pulse * 1.0;
      } else {
        r = 1.00; g = 0.36; b = 0.06; em = 2.9 + pulse * 0.9;
      }

      batch.pushBox(x, y, z, f.sx * scale, f.sy * scale, f.sx * scale, t * 2.2 + f.phase, r, g, b, em, 0.2);
      count++;
    }

    for (let i = 0; i < this.torchEmbers.length; i++) {
      const e = this.torchEmbers[i];
      const age = (e.phase + t * e.speed) % 1.0;
      const ang = e.angle0 + t * e.swirlFreq;
      const x = tx + Math.cos(ang) * e.swirlR * age + e.driftX * age * age;
      const y = ty + 1.0 + age * e.rise;
      const z = tz + Math.sin(ang) * e.swirlR * age + e.driftZ * age * age;
      const fade = 1.0 - smoothstep(0.55, 1.0, age);
      const s = e.size * (e.isSmoke ? (0.6 + age * 1.4) : 1.0) * (0.25 + 0.75 * fade);
      if (s < 0.05) continue;

      if (e.isSmoke) {
        batch.pushBox(
          x, y, z, s, s * 0.7, s, ang * 0.3,
          lerp(0.32, 0.74, golden), lerp(0.28, 0.56, golden), lerp(0.26, 0.42, golden),
          golden * 0.22 * fade, 0.95
        );
      } else {
        batch.pushBox(
          x, y, z, s, s * 1.3, s, ang,
          1.0, lerp(0.84, 0.32, age), 0.08,
          (4.2 - age * 2.4) * (0.4 + 0.6 * fade), 0.2
        );
      }
      count++;
    }

    // ------------------------------------------------------------------
    // 7. Brooklyn Mugging Scene Drama Sparkles (Flying Bills & Moths)
    // ------------------------------------------------------------------
    const billEm = 0.48 + night * 0.32 + golden * 0.16;
    for (let i = 0; i < this.alleyBills.length; i++) {
      const bl = this.alleyBills[i];
      const dx = bl.cx - camX;
      const dz = bl.cz - camZ;
      if (dx * dx + dz * dz > 40000) continue; // > 200 blocks

      const a = t * bl.freq + bl.phase;
      const x = bl.cx + Math.cos(a) * bl.swirlR;
      const y = bl.yBase + Math.abs(Math.sin(a * 0.85)) * bl.ampY;
      const z = bl.cz + Math.sin(a * 1.1) * bl.swirlR;
      batch.pushBox(x, y, z, 0.38, 0.04, 0.20, t * bl.spin + bl.phase, 0.22, 0.86, 0.30, billEm, 0.45);
      count++;
    }

    const mothEm = 1.4 + night * 1.2;
    for (let i = 0; i < this.alleyMoths.length; i++) {
      const mo = this.alleyMoths[i];
      const dx = mo.cx - camX;
      const dz = mo.cz - camZ;
      if (dx * dx + dz * dz > 22500) continue; // > 150 blocks

      const a = t * mo.omega + mo.phase;
      const x = mo.cx + Math.cos(a) * mo.rx;
      const y = mo.cy + Math.sin(a * 1.7 + mo.phase) * mo.ry;
      const z = mo.cz + Math.sin(a * 1.15) * mo.rz;
      batch.pushBox(x, y, z, mo.size * 1.6, mo.size * 0.7, mo.size, a, 1.0, 0.90, 0.62, mothEm, 0.4);
      count++;
    }

    for (let i = 0; i < this.alleyWisps.length; i++) {
      const aw = this.alleyWisps[i];
      const dx = aw.bx - camX;
      const dz = aw.bz - camZ;
      if (dx * dx + dz * dz > 32400) continue;

      const age = (aw.phase + t * aw.speed) % 1.0;
      const x = aw.bx + Math.sin(t * 1.8 + aw.phase * TWO_PI) * aw.swirl;
      const y = PARK_TOP_Y + 0.3 + age * aw.rise;
      const z = aw.bz + Math.cos(t * 1.5 + aw.phase * TWO_PI) * aw.swirl;
      const env = 1.0 - smoothstep(0.6, 1.0, age);
      const s = aw.size * (0.4 + 0.7 * env);
      if (aw.isSpark) {
        batch.pushBox(x, y, z, 0.12, 0.12, 0.12, t * 4.0, 1.0, 0.82, 0.32, 3.0 * env, 0.25);
      } else {
        batch.pushBox(
          x, y, z, s * 1.4, s * 0.7, s * 1.4, t * 0.5 + aw.phase,
          lerp(0.55, 0.86, golden), lerp(0.52, 0.72, golden), lerp(0.46, 0.54, golden),
          (0.18 + night * 0.2) * env, 0.92
        );
      }
      count++;
    }

    this.lastRenderedCount = count;
  }

  getCount() {
    return this.lastRenderedCount;
  }
}
