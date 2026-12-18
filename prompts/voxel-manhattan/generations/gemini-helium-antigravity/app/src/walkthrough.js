// Guided 7-Chapter Cinematic Walkthrough Director:
// Classic Minecraft -> Rise Over Hudson -> Manhattan Aerial -> Downtown & Bridge ->
// Grand Central Interior -> Working Underground Subway -> Live "How It Works" Cutaway & Shader Lab!
import * as THREE from '../vendor/three.module.js';

export const WALKTHROUGH_DURATION = 114; // seconds

export const CHAPTERS = [
  {
    id: 'minecraft',
    t0: 0, t1: 14,
    title: '1 · Classic Minecraft',
    caption: 'Starts right on a sunlit voxel meadow: oak & birch trees, wildflowers, ore cliff, waterfall cave, grazing mobs, and a cozy starter cottage.',
    tod: 'golden',
  },
  {
    id: 'rise',
    t0: 14, t1: 28,
    title: '2 · Rise Over the Hudson',
    caption: 'Climbing above the treetops unveils the shimmering Hudson River and all of voxel Manhattan stretching from One WTC to Central Park.',
    tod: 'golden',
  },
  {
    id: 'manhattan',
    t0: 28, t1: 42,
    title: '3 · Midtown & Central Park',
    caption: 'Gliding across the skyline past the Empire State Building, Chrysler sunburst crown, Billionaires’ Row, The Lake, Bow Bridge, and Bethesda Terrace.',
    tod: 'noon',
  },
  {
    id: 'downtown',
    t0: 42, t1: 56,
    title: '4 · Times Sq, FiDi & Bridge',
    caption: 'Sweeping past glowing Times Square billboards, the Flatiron wedge, One World Trade Center, the 9/11 Reflecting Pools, and Brooklyn Bridge arches.',
    tod: 'golden',
  },
  {
    id: 'grandcentral',
    t0: 56, t1: 71,
    title: '5 · Grand Central Terminal',
    caption: 'Entering the Beaux-Arts concourse: golden sunbeams pierce triple arched windows onto Botticino marble beneath the celestial zodiac vault and opal clock.',
    tod: 'golden',
  },
  {
    id: 'subway',
    t0: 71, t1: 86,
    title: '6 · Working Subway System',
    caption: 'Descending directly to Grand Central–42 St platform as a 4/5/6 stainless train sweeps in with real dynamic headlights lighting the dark tiled tunnel.',
    tod: 'blue',
  },
  {
    id: 'how',
    t0: 86, t1: 114,
    title: '7 · How It Works',
    caption: 'Live architectural breakdown: 16³ Minecraft chunk grid, X-ray subway cutaway revealing all 5 live trains, PBR shader layer sweep, and day-to-night cycle.',
    tod: 'dynamic',
  },
];

// Camera keyframes [time, posX, posY, posZ, lookX, lookY, lookZ]
const KEYFRAMES = [
  // Ch 1: Classic Minecraft valley overlook & cottage
  [0,   47, 30.0, 193,   38, 26.5, 205],
  [5,   49, 28.5, 212,   39, 26.5, 204],
  [10,  31, 28.0, 216,   41, 26.0, 204],
  [14,  51, 31.0, 206,   46, 26.0, 204],

  // Ch 2: Dramatic ascent & full New York skyline reveal!
  [19,  56, 46, 214,    150, 32, 200],
  [24,  72, 68, 232,    172, 40, 198],
  [28,  92, 86, 260,    175, 42, 188],

  // Ch 3: Midtown, Empire State, Chrysler & Central Park aerial sweep
  [33, 130, 82, 224,    174, 58, 186],
  [37, 216, 76, 152,    172, 28,  98],
  [42, 198, 42, 118,    170, 20,  94],

  // Ch 4: Times Square -> One WTC -> Brooklyn Bridge!
  [46, 145, 36, 174,    144, 30, 144],
  [50, 112, 66, 286,    152, 54, 282],
  [53, 194, 54, 320,    256, 28, 278],
  [56, 256, 33, 292,    260, 27, 276],

  // Ch 5: Grand Central Terminal exterior -> soaring INSIDE Main Concourse!
  [60, 204, 31, 214,    204, 28, 188],
  [64, 204, 22.5, 194,  204, 24, 175],
  [68, 193, 25.5, 183,  206, 23.5, 174],
  [71, 214, 21.5, 184,  212, 13, 178],

  // Ch 6: Underground Grand Central-42 St platform & chasing moving tunnel train!
  [75, 213.8, 8.8, 183,  208.5, 7.6, 172],
  [80, 209.2, 8.6, 166,  209.0, 7.5, 186],
  [86, 184,   9.0, 176.5, 158,  7.6, 176.5],

  // Ch 7: Pull up into live X-Ray Cutaway + Chunk Grid + Shader Pass Lab + Time-of-Day Finale!
  [92,  248, 92, 236,   174, 20, 180],
  [98,  238, 112, 258,  174, 22, 184],
  [105, 102, 106, 284,  174, 34, 186],
  [114,  88,  92, 298,  174, 42, 188],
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
    for (const c of CHAPTERS) {
      if (t >= c.t0 && t < c.t1) return c;
    }
    return CHAPTERS[CHAPTERS.length - 1];
  }

  evaluate(t) {
    const u = this.sampleSegmentU(t);
    const pos = this.posCurve.getPoint(u);
    const look = this.lookCurve.getPoint(u);
    const ch = this.getChapter(t);

    // Choreography overrides for Chapter 7 ("How It Works") live visualization!
    let cutaway = 0;
    let showChunks = false;
    let showSubwayOverlay = false;
    let debugMode = 0;
    let todValue = 0.24; // Golden Hour default
    let subLabel = '';

    if (ch.id === 'manhattan') {
      todValue = 0.42; // Crisp sunlit sky over Central Park
    } else if (ch.id === 'downtown') {
      const p = (t - ch.t0) / (ch.t1 - ch.t0);
      todValue = 0.42 - p * 0.22; // warms toward golden hour at WTC & Brooklyn Bridge
    } else if (ch.id === 'grandcentral') {
      todValue = 0.16; // low dramatic golden sun rays slanting into concourse!
    } else if (ch.id === 'subway') {
      todValue = 0.85; // moody blue hour outside!
    } else if (ch.id === 'how') {
      const lt = t - ch.t0; // 0..28
      if (lt < 7) {
        showChunks = true;
        cutaway = 0.25;
        showSubwayOverlay = true;
        todValue = 0.35;
        subLabel = 'Stage A · 16³ Minecraft Chunks & Face-Culled AO Meshing';
      } else if (lt < 15) {
        cutaway = 0.94;
        showSubwayOverlay = true;
        todValue = 0.72;
        subLabel = 'Stage B · X-Ray Cutaway — Live 4/5/6, A/C/E & S-Shuttle Trains';
      } else if (lt < 22) {
        const sub = (lt - 15) / 7;
        debugMode = sub < 0.25 ? 1 : sub < 0.5 ? 2 : sub < 0.75 ? 3 : 4;
        todValue = 0.26;
        subLabel = debugMode === 1 ? 'Stage C · Shader Pass 1/4: Raw Procedural Albedo Atlas'
          : debugMode === 2 ? 'Stage C · Shader Pass 2/4: Baked AO + Sky/Block Lightmap'
            : debugMode === 3 ? 'Stage C · Shader Pass 3/4: Sobel Beveled Normal Map'
              : 'Stage C · Shader Pass 4/4: Roughness · Metalness · Cavity AO';
      } else {
        const p = (lt - 22) / 6;
        todValue = 0.14 + p * 0.82; // Dramatic Golden -> Blue Hour -> Midnight City Lights!
        subLabel = 'Stage D · Full HDR PBR + Vogel PCF Shadows + Night Lighting Sweep';
      }
    }

    return { pos, look, chapter: ch, cutaway, showChunks, showSubwayOverlay, debugMode, todValue, subLabel };
  }
}
