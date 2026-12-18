// Tightly-paced 58-second Cinematic Walkthrough (strictly under 60s!):
// Pure Minecraft Landscape -> Hudson Skyline Reveal -> Manhattan & Central Park ->
// Downtown, Bridges & Ring Traffic -> Grand Central Concourse -> Working Subway & X-Ray Finale!
import * as THREE from '../vendor/three.module.js';

export const WALKTHROUGH_DURATION = 58; // seconds (<= 60s!)

export const CHAPTERS = [
  {
    id: 'minecraft',
    t0: 0, t1: 9,
    title: '1 · Minecraft Wilderness',
    caption: 'Pure voxel landscape: terraced emerald hills, oak/birch/spruce forest, waterfall grotto, wildflowers, and river valley.',
    tod: 'golden',
  },
  {
    id: 'reveal',
    t0: 9, t1: 18,
    title: '2 · Full Manhattan Reveal',
    caption: 'Soaring east over the Palisades ridge reveals the Hudson River, looping traffic highway, and the expanded 192×424 Manhattan skyline.',
    tod: 'golden',
  },
  {
    id: 'park',
    t0: 18, t1: 28,
    title: '3 · Midtown & Central Park',
    caption: 'Sweeping past Empire State, Chrysler sunburst crown, and Billionaires’ Row across Central Park’s Reservoir, Lake, and Bow Bridge.',
    tod: 'noon',
  },
  {
    id: 'downtown',
    t0: 28, t1: 38,
    title: '4 · Times Sq, FiDi & Bridges',
    caption: 'Gliding through Times Square neon, past One WTC, 9/11 Reflecting Pools, continuous ring-road traffic, and all three East River bridges.',
    tod: 'golden',
  },
  {
    id: 'grandcentral',
    t0: 38, t1: 46,
    title: '5 · Grand Central Terminal',
    caption: 'Flying straight through the Beaux-Arts portal into Botticino marble, golden sunbeams, four-faced opal clock, and celestial teal vault.',
    tod: 'golden',
  },
  {
    id: 'subway',
    t0: 46, t1: 58,
    title: '6 · Working Subway & Cutaway',
    caption: 'Platform view of a 4/5/6 train gliding through open tunnel portals, then pulling up into X-Ray cutaway showing all 3 lines & 7 live trains.',
    tod: 'blue',
  },
];

// Camera keyframes [time, posX, posY, posZ, lookX, lookY, lookZ]
const KEYFRAMES = [
  // Ch 1 (0-9s): Pure sweeping Minecraft wilderness landscape (waterfall cliff, forest, river valley — NO house focus!)
  [0,   98, 42, 296,    36, 28, 266],
  [4.5, 78, 39, 248,    38, 28, 268],
  [9,   68, 52, 274,   112, 36, 268],

  // Ch 2 (9-18s): Dramatic ascent over Hudson unveiling massive Manhattan!
  [13.5, 86, 78, 312,   228, 48, 278],
  [18,  104, 108, 392,  234, 52, 266],

  // Ch 3 (18-28s): Empire State, Chrysler & sweeping Central Park!
  [23,  274, 98, 212,   228, 34, 148],
  [28,  260, 56, 176,   226, 22, 114],

  // Ch 4 (28-38s): Times Sq neon -> One WTC & Pools -> Brooklyn Bridge!
  [31.5, 188, 34, 264,  188, 32, 224],
  [35,  122, 86, 434,   200, 62, 396],
  [38,  346, 52, 438,   356, 30, 386],

  // Ch 5 (38-46s): Clear aerial turn over FDR -> down open 42nd St corridor (Z=286) -> straight THROUGH Grand Central center arch!
  [39.4, 322, 54, 322,   272, 26, 284],
  [40.8, 272, 23.0, 288,  272, 22.8, 266],
  [42.2, 272, 22.0, 279,  272, 23.0, 262],
  [44.4, 260, 25.0, 274,  272, 23.8, 262],
  [46.0, 257, 25.5, 272,  274, 23.5, 262],

  // Ch 6 (46-58s): Underground Grand Central-42 St train arrival -> X-Ray Cutaway & Night Finale!
  [49.5, 278.5, 9.2, 272, 274.5, 7.6, 250],
  [52.5, 342, 118, 360,   234, 16, 264],
  [55.5, 336, 128, 392,   234, 22, 260],
  [58,   112, 116, 428,   234, 48, 268],
];

export class WalkthroughDirector {
  constructor() {
    this.time = 0;
    this.playing = true;
    const posPts = KEYFRAMES.map((k) => new THREE.Vector3(k[1], k[2], k[3]));
    const lookPts = KEYFRAMES.map((k) => new THREE.Vector3(k[4], k[5], k[6]));
    this.posCurve = new THREE.CatmullRomCurve3(posPts, false, 'catmullrom', 0.45);
    this.lookCurve = new THREE.CatmullRomCurve3(lookPts, false, 'catmullrom', 0.45);
    this.keyTimes = KEYFRAMES.map((k) => k[0]);
  }

  sampleSegmentU(t) {
    const clamped = Math.max(0, Math.min(WALKTHROUGH_DURATION, t));
    const n = this.keyTimes.length - 1;
    if (clamped <= 0) return 0;
    if (clamped >= WALKTHROUGH_DURATION) return 1;
    for (let i = 0; i < n; i++) {
      const a = this.keyTimes[i];
      const b = this.keyTimes[i + 1];
      if (clamped >= a && clamped <= b) {
        const local = (clamped - a) / (b - a);
        const eased = local * local * (3 - 2 * local);
        return (i + eased) / n;
      }
    }
    return 1;
  }

  getChapter(t) {
    for (const c of CHAPTERS) if (t >= c.t0 && t < c.t1) return c;
    return CHAPTERS[CHAPTERS.length - 1];
  }

  evaluate(t) {
    const u = this.sampleSegmentU(t);
    const pos = this.posCurve.getPoint(u);
    const look = this.lookCurve.getPoint(u);
    const ch = this.getChapter(t);

    let cutaway = 0;
    let showChunks = false;
    let showSubwayOverlay = false;
    let debugMode = 0;
    let todValue = 0.22;
    let subLabel = '';

    if (ch.id === 'park') todValue = 0.44;
    else if (ch.id === 'downtown') todValue = 0.20 + (t - ch.t0) * 0.01;
    else if (ch.id === 'grandcentral') todValue = 0.16;
    else if (ch.id === 'subway') {
      const lt = t - ch.t0; // 0..12
      if (lt < 4.5) {
        todValue = 0.85;
        subLabel = 'Grand Central–42 St · Open Bore Tunnel & Live 4/5/6 Train';
      } else if (lt < 9) {
        cutaway = 0.94;
        showSubwayOverlay = true;
        showChunks = lt < 6.8;
        todValue = 0.72;
        subLabel = 'X-Ray Cutaway · All 3 Lines, 10 Stations & 7 Live Trains';
      } else {
        cutaway = Math.max(0, 0.94 * (1 - (lt - 9) / 2.2));
        showSubwayOverlay = false;
        todValue = 0.93;
        subLabel = 'Midnight Manhattan Finale · Looping Ring Highway & Skyline';
      }
    }

    return { pos, look, chapter: ch, cutaway, showChunks, showSubwayOverlay, debugMode, todValue, subLabel };
  }
}
