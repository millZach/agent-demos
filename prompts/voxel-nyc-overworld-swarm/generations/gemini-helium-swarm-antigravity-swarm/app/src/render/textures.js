// Procedural 16x16 PBR Voxel Texture Array Generator (WebGL2 TEXTURE_2D_ARRAY)
// Returns { albedoArray, normalArray, pbrArray, layerCount, tileSize: 16 }
// Layer index: blockId * 3 + faceGroup
//   faceGroup: 0 = top (+Y), 1 = side (±X, ±Z), 2 = bottom (-Y)
// Orientation: visual row py=0 (top of tile) is uploaded at texRow=15 (v=1.0),
//   visual row py=15 (bottom of tile) is uploaded at texRow=0 (v=0.0).
// Channels:
//   albedoArray (RGBA8): sRGB RGB (shader decodes pow(rgb, 2.2)), A = cutout/opacity
//   normalArray (RGBA8): tangent-space normal RGB ([-1,1] -> [0,255]), A = height/detail AO
//   pbrArray    (RGBA8): R = roughness, G = metallic, B = emissive, A = wetness/specularBoost

import { BLOCK, BLOCK_COUNT, BLOCK_PROPS } from '../core/contracts.js';

const TILE = 16;
const FACES_PER_BLOCK = 3; // 0: top, 1: side, 2: bottom

const FALLBACK_ID = Object.freeze({
  AIR: 0, WATER: 1, GRASS: 2, GRASS_FLOWER: 3, DIRT: 4, SAND: 5, GRAVEL: 6,
  BEDROCK_STONE: 7, ASPHALT: 8, ASPHALT_LINE_YELLOW: 9, ASPHALT_LINE_WHITE: 10,
  SIDEWALK: 11, COBBLESTONE: 12, OAK_LOG: 13, BIRCH_LOG: 14, OAK_LEAVES: 15,
  AUTUMN_LEAVES_GOLD: 16, AUTUMN_LEAVES_RED: 17, CHERRY_LEAVES: 18,
  PINE_LEAVES: 19, WILLOW_LEAVES: 20, LIMESTONE: 21, GRANITE: 22, MARBLE: 23,
  SANDSTONE: 24, RED_BRICK: 25, BROWNSTONE: 26, TERRACOTTA: 27,
  CONCRETE_LIGHT: 28, CONCRETE_DARK: 29, STEEL_DARK: 30, STEEL_BLUE: 31,
  STEEL_BRIGHT: 32, COPPER_PATINA: 33, GOLD_METAL: 34, WOOD_PLANKS: 35,
  GLASS_SKY: 36, GLASS_DARK: 37, GLASS_GOLD: 38, GLASS_CLEAR: 39,
  WINDOW_LIT_WARM: 40, WINDOW_LIT_COOL: 41, WINDOW_DARK: 42, LAMP_GLOW: 43,
  TORCH_FLAME: 44, NEON_RED: 45, NEON_CYAN: 46, NEON_MAGENTA: 47, NEON_GOLD: 48,
  NEON_GREEN: 49, NEON_WHITE: 50, GRAFFITI_1: 51, GRAFFITI_2: 52,
  AWNING_RED: 53, AWNING_GREEN: 54, SUBWAY_TILE: 55, DUMPSTER_GREEN: 56,
  BRIDGE_STONE: 57, BRIDGE_CABLE: 58, RED_STAIRS: 59, PICNIC_CLOTH: 60,
  COURT_BLUE: 61, COURT_RED: 62, STEAM_VENT: 63, TRAFFIC_LIGHT_POLE: 64,
  SNOW_BLOCK: 65, STONE_ORE_COAL: 66, STONE_ORE_IRON: 67, STONE_ORE_GOLD: 68,
  STONE_ORE_DIAMOND: 69, WHEAT_CROP: 70, FARMLAND: 71, CRAFTING_TABLE: 72,
  FURNACE: 73, TORCH_POST: 74, MUSHROOM_RED: 75, HAY_BALE: 76,
});

const B = (name) => (BLOCK && BLOCK[name] !== undefined ? BLOCK[name] : FALLBACK_ID[name]);

function clamp(v, lo, hi) {
  return v < lo ? lo : v > hi ? hi : v;
}

function clampByte(v) {
  return v < 0 ? 0 : v > 255 ? 255 : Math.round(v);
}

function lerp(a, b, t) {
  return a + (b - a) * t;
}

function mixRGB(c0, c1, t) {
  const k = clamp(t, 0, 1);
  return [
    c0[0] + (c1[0] - c0[0]) * k,
    c0[1] + (c1[1] - c0[1]) * k,
    c0[2] + (c1[2] - c0[2]) * k,
  ];
}

function scaleRGB(c, m) {
  return [c[0] * m, c[1] * m, c[2] * m];
}

function shiftRGB(c, dr, dg, db) {
  return [c[0] + dr, c[1] + dg, c[2] + db];
}

function hash2(x, y, seed) {
  let h = Math.imul(x, 374761393) ^ Math.imul(y, 668265263) ^ Math.imul(seed, 1442695041);
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  h = h ^ (h >>> 16);
  return (h >>> 0) / 4294967296;
}

function wrap(i) {
  return ((i % TILE) + TILE) % TILE;
}

// Seamless periodic value noise on a 16x16 grid
function tileNoise(x, y, period, seed) {
  const px = (x * period) / TILE;
  const py = (y * period) / TILE;
  const x0 = Math.floor(px);
  const y0 = Math.floor(py);
  const fx = px - x0;
  const fy = py - y0;
  const u = fx * fx * (3 - 2 * fx);
  const v = fy * fy * (3 - 2 * fy);
  const wx0 = ((x0 % period) + period) % period;
  const wy0 = ((y0 % period) + period) % period;
  const wx1 = (wx0 + 1) % period;
  const wy1 = (wy0 + 1) % period;
  const a = hash2(wx0, wy0, seed);
  const b = hash2(wx1, wy0, seed);
  const c = hash2(wx0, wy1, seed);
  const d = hash2(wx1, wy1, seed);
  return lerp(lerp(a, b, u), lerp(c, d, u), v);
}

function tileFbm(x, y, seed) {
  return (
    tileNoise(x, y, 2, seed) * 0.45 +
    tileNoise(x, y, 4, seed + 17) * 0.32 +
    tileNoise(x, y, 8, seed + 41) * 0.23
  );
}

class TilePainter {
  constructor() {
    const n = TILE * TILE;
    this.r = new Float32Array(n);
    this.g = new Float32Array(n);
    this.b = new Float32Array(n);
    this.a = new Float32Array(n);
    this.h = new Float32Array(n);
    this.rough = new Float32Array(n);
    this.metal = new Float32Array(n);
    this.emis = new Float32Array(n);
    this.wet = new Float32Array(n);
    this.normalStrength = 2.6;
    this.reset();
  }

  reset(defaultColor = [128, 128, 128], rough = 200, metal = 0, emis = 0, wet = 0, alpha = 255) {
    const n = TILE * TILE;
    for (let i = 0; i < n; i++) {
      this.r[i] = defaultColor[0];
      this.g[i] = defaultColor[1];
      this.b[i] = defaultColor[2];
      this.a[i] = alpha;
      this.h[i] = 0.5;
      this.rough[i] = rough;
      this.metal[i] = metal;
      this.emis[i] = emis;
      this.wet[i] = wet;
    }
    this.normalStrength = 2.6;
  }

  idx(x, y) {
    return wrap(y) * TILE + wrap(x);
  }

  set(x, y, col, opts) {
    const i = this.idx(x, y);
    if (col) {
      this.r[i] = col[0];
      this.g[i] = col[1];
      this.b[i] = col[2];
    }
    if (opts) {
      if (opts.a !== undefined) this.a[i] = opts.a;
      if (opts.h !== undefined) this.h[i] = opts.h;
      if (opts.rough !== undefined) this.rough[i] = opts.rough;
      if (opts.metal !== undefined) this.metal[i] = opts.metal;
      if (opts.emis !== undefined) this.emis[i] = opts.emis;
      if (opts.wet !== undefined) this.wet[i] = opts.wet;
    }
  }

  blend(x, y, col, t, opts) {
    const i = this.idx(x, y);
    const k = clamp(t, 0, 1);
    if (col) {
      this.r[i] = lerp(this.r[i], col[0], k);
      this.g[i] = lerp(this.g[i], col[1], k);
      this.b[i] = lerp(this.b[i], col[2], k);
    }
    if (opts) {
      if (opts.a !== undefined) this.a[i] = lerp(this.a[i], opts.a, k);
      if (opts.h !== undefined) this.h[i] = lerp(this.h[i], opts.h, k);
      if (opts.rough !== undefined) this.rough[i] = lerp(this.rough[i], opts.rough, k);
      if (opts.metal !== undefined) this.metal[i] = lerp(this.metal[i], opts.metal, k);
      if (opts.emis !== undefined) this.emis[i] = lerp(this.emis[i], opts.emis, k);
      if (opts.wet !== undefined) this.wet[i] = lerp(this.wet[i], opts.wet, k);
    }
  }

  shade(x, y, mult, dh = 0) {
    const i = this.idx(x, y);
    this.r[i] *= mult;
    this.g[i] *= mult;
    this.b[i] *= mult;
    if (dh !== 0) this.h[i] = clamp(this.h[i] + dh, 0, 1);
  }

  rect(x0, y0, w, h, col, opts) {
    for (let dy = 0; dy < h; dy++) {
      for (let dx = 0; dx < w; dx++) {
        this.set(x0 + dx, y0 + dy, col, opts);
      }
    }
  }

  each(fn) {
    for (let y = 0; y < TILE; y++) {
      for (let x = 0; x < TILE; x++) {
        fn(x, y, y * TILE + x);
      }
    }
  }

  commit(layer, albedoBuf, normalBuf, pbrBuf) {
    const layerOffset = layer * TILE * TILE * 4;
    const str = this.normalStrength;

    // Upload visual top (py=0) at texRow=15 (v=1.0), visual bottom (py=15) at texRow=0 (v=0.0)
    for (let texRow = 0; texRow < TILE; texRow++) {
      const py = TILE - 1 - texRow;
      const pyUp = wrap(py - 1);   // +v neighbor (visually above)
      const pyDn = wrap(py + 1);   // -v neighbor (visually below)

      for (let x = 0; x < TILE; x++) {
        const i = py * TILE + x;
        const out = layerOffset + (texRow * TILE + x) * 4;

        // Albedo (sRGB RGBA8)
        albedoBuf[out + 0] = clampByte(this.r[i]);
        albedoBuf[out + 1] = clampByte(this.g[i]);
        albedoBuf[out + 2] = clampByte(this.b[i]);
        albedoBuf[out + 3] = clampByte(this.a[i]);

        // Tangent-space normal via seamless central difference in (+u, +v) space
        const hL = this.h[py * TILE + wrap(x - 1)];
        const hR = this.h[py * TILE + wrap(x + 1)];
        const hD = this.h[pyDn * TILE + x];
        const hU = this.h[pyUp * TILE + x];
        const dx = (hR - hL) * str;
        const dy = (hU - hD) * str;
        let nx = -dx;
        let ny = -dy;
        let nz = 1.0;
        const invLen = 1.0 / Math.sqrt(nx * nx + ny * ny + nz * nz);
        nx *= invLen;
        ny *= invLen;
        nz *= invLen;

        normalBuf[out + 0] = clampByte((nx * 0.5 + 0.5) * 255);
        normalBuf[out + 1] = clampByte((ny * 0.5 + 0.5) * 255);
        normalBuf[out + 2] = clampByte((nz * 0.5 + 0.5) * 255);
        normalBuf[out + 3] = clampByte(this.h[i] * 255);

        // PBR (R=roughness, G=metallic, B=emissive, A=wetness/specularBoost)
        pbrBuf[out + 0] = clampByte(this.rough[i]);
        pbrBuf[out + 1] = clampByte(this.metal[i]);
        pbrBuf[out + 2] = clampByte(this.emis[i]);
        pbrBuf[out + 3] = clampByte(this.wet[i]);
      }
    }
  }
}

// ---------------------------------------------------------------------------
// Reusable Procedural Material Helpers
// ---------------------------------------------------------------------------

function paintDirt(p, seed) {
  const cDeep = [92, 60, 38];
  const cMid = [126, 86, 56];
  const cWarm = [148, 104, 68];
  const cPebble = [132, 125, 118];
  p.normalStrength = 2.6;
  p.each((x, y) => {
    const f = tileFbm(x, y, seed);
    const n = hash2(x, y, seed + 9);
    let col = f < 0.45 ? mixRGB(cDeep, cMid, f / 0.45) : mixRGB(cMid, cWarm, (f - 0.45) / 0.55);
    let h = 0.35 + f * 0.35 + (n - 0.5) * 0.14;
    if (n > 0.90) {
      col = mixRGB(cPebble, [158, 150, 140], hash2(x, y, seed + 23));
      h += 0.20;
    } else if (n < 0.12) {
      col = scaleRGB(col, 0.72);
      h -= 0.18;
    }
    p.set(x, y, col, { h: clamp(h, 0, 1), rough: 220 + n * 28, metal: 0, emis: 0, wet: 10 });
  });
}

function paintGrassTop(p, seed) {
  const cDark = [52, 108, 42];
  const cMid = [80, 150, 56];
  const cBright = [122, 186, 68];
  const cSunTip = [146, 202, 82];
  p.normalStrength = 2.8;
  p.each((x, y) => {
    const f = tileFbm(x, y, seed);
    const n = hash2(x, y, seed + 7);
    const blade = hash2(x, y >> 1, seed + 31);
    let col = mixRGB(cDark, cMid, clamp(f * 1.15, 0, 1));
    if (f > 0.58 || blade > 0.72) {
      col = mixRGB(col, cBright, 0.45 + n * 0.35);
    }
    if (n > 0.86) col = mixRGB(col, cSunTip, 0.65);
    if (n < 0.14) col = scaleRGB(col, 0.78);
    // Subtle vertical grass blade relief
    const h = 0.30 + f * 0.28 + blade * 0.24 + (n - 0.5) * 0.16;
    p.set(x, y, col, { h: clamp(h, 0, 1), rough: 198 + n * 34, metal: 0, emis: 0, wet: 18 });
  });
}

function paintGrassSide(p, seed, flowerStems = false) {
  paintDirt(p, seed + 55);
  const cShadow = [42, 86, 36];
  const cMid = [74, 142, 52];
  const cTop = [116, 182, 66];
  p.each((x, y) => {
    const fringe = 3 + Math.floor(hash2(x, 0, seed + 13) * 3.0 + tileNoise(x, 2, 4, seed + 3) * 1.5);
    if (y < fringe) {
      const n = hash2(x, y, seed + 91);
      const t = y / Math.max(1, fringe);
      let col = mixRGB(cTop, cMid, t * 0.8);
      if (y === fringe - 1) col = mixRGB(col, cShadow, 0.42);
      if (n > 0.80 && y < fringe - 1) col = mixRGB(col, [142, 200, 80], 0.55);
      p.set(x, y, col, { h: 0.72 + (1 - t) * 0.20 + (n - 0.5) * 0.08, rough: 205, wet: 16 });
    } else if (y === fringe) {
      // Cast overhang shadow onto dirt right below grass lip
      p.shade(x, y, 0.68, -0.14);
    }
  });
  if (flowerStems) {
    // Two tiny wildflowers peeking over the edge
    p.set(3, 1, [252, 214, 68], { h: 0.94, rough: 175 });
    p.set(3, 2, [242, 182, 48], { h: 0.86, rough: 180 });
    p.set(11, 1, [250, 128, 168], { h: 0.94, rough: 175 });
    p.set(12, 0, [255, 198, 218], { h: 0.96, rough: 170 });
  }
}

function paintAsphaltBase(p, seed, wetLevel = 1.0) {
  const cDark = [40, 44, 50];
  const cMid = [58, 63, 70];
  const cLight = [80, 86, 94];
  p.normalStrength = 2.0;
  p.each((x, y) => {
    const patch = tileFbm(x, y, seed);
    const speck = hash2(x, y, seed + 19);
    let col = mixRGB(cDark, cMid, clamp(patch * 1.15, 0, 1));
    if (speck > 0.88) col = mixRGB(col, cLight, 0.60);
    else if (speck < 0.14) col = scaleRGB(col, 0.78);

    // Subtle puddle / damp asphalt sheen patches for golden sunrise & neon reflection
    const puddle = clamp((tileNoise(x, y, 2, seed + 77) * 0.65 + tileNoise(x, y, 4, seed + 83) * 0.35 - 0.30) * 2.5, 0, 1) * wetLevel;
    col = scaleRGB(col, 1.0 - puddle * 0.22);
    const rough = lerp(200 + (speck - 0.5) * 24, 42, puddle * 0.85);
    const wet = lerp(38 + speck * 18, 240, puddle);
    const h = 0.45 + (speck - 0.5) * 0.26 - puddle * 0.08;
    p.set(x, y, col, { h: clamp(h, 0, 1), rough: clamp(rough, 32, 240), metal: 0, emis: 0, wet });
  });

  // Subtle weathered tar-sealed crack
  let cx = Math.floor(hash2(1, 2, seed + 44) * 10) + 3;
  for (let y = 0; y < TILE; y++) {
    if (hash2(cx, y, seed + 61) > 0.65) cx = wrap(cx + (hash2(y, cx, seed + 67) > 0.5 ? 1 : -1));
    if (y > 2 && y < 14) {
      p.blend(cx, y, [26, 28, 32], 0.55, { h: 0.16, rough: 92, wet: 135 });
    }
  }
}

function paintAsphaltSide(p, seed) {
  paintAsphaltBase(p, seed + 13, 0.4);
  for (let y = 4; y < TILE; y++) {
    for (let x = 0; x < TILE; x++) {
      const n = hash2(x, y, seed + 111);
      const col = mixRGB([96, 100, 106], [122, 126, 132], n);
      p.set(x, y, col, { h: 0.42 + n * 0.14, rough: 215, wet: 25 });
    }
  }
}

function paintLeaves(p, palette, seed, holeThreshold = 0.21, verticalStreak = false) {
  // palette: [shadow, mid, bright, accent]
  p.normalStrength = 3.2;
  p.each((x, y) => {
    const f = tileFbm(x, y, seed);
    const n = hash2(x, y, seed + 13);
    const cluster = verticalStreak
      ? tileNoise(x, y >> 1, 4, seed + 29) * 0.55 + hash2(x, Math.floor(y / 3), seed + 53) * 0.45
      : tileNoise(x, y, 4, seed + 29) * 0.5 + tileNoise(x, y, 8, seed + 37) * 0.5;
    const density = cluster * 0.65 + n * 0.35;

    let col;
    if (f < 0.30) col = mixRGB(palette[0], palette[1], f / 0.30);
    else if (f < 0.72) col = mixRGB(palette[1], palette[2], (f - 0.30) / 0.42);
    else col = mixRGB(palette[2], palette[3], (f - 0.72) / 0.28);

    if (n > 0.80) col = mixRGB(col, palette[3], 0.55);
    if (n < 0.18) col = scaleRGB(col, 0.78);

    // Keep rich leaf RGB even in alpha=0 pixels so mipmaps never bleed black halos!
    const isHole = verticalStreak
      ? density < holeThreshold + 0.05 || (y > 12 && n < 0.45)
      : density < holeThreshold;

    const h = isHole ? 0.15 : 0.42 + f * 0.32 + n * 0.22;
    p.set(x, y, col, {
      a: isHole ? 0 : 255,
      h: clamp(h, 0, 1),
      rough: 185 + n * 35,
      metal: 0,
      emis: 0,
      wet: 22,
    });
  });
}

function paintBrickWall(p, bricks, mortar, seed, mortarRough = 232, brickH = 4, bevel = 3.6) {
  // bricks: array of RGB colors
  p.normalStrength = bevel;
  p.each((x, y) => {
    const row = Math.floor(y / brickH);
    const ly = y % brickH;
    const offset = (row % 2) * 4;
    const bx = wrap(x + offset);
    const colIdx = Math.floor(bx / 8);
    const lx = bx % 8;
    const isMortar = ly === brickH - 1 || lx === 0;
    const n = hash2(x, y, seed + 5);

    if (isMortar) {
      const mCol = scaleRGB(mortar, 0.90 + n * 0.18);
      p.set(x, y, mCol, { h: 0.12 + n * 0.06, rough: mortarRough, metal: 0, emis: 0, wet: 18 });
    } else {
      const bSeed = hash2(colIdx, row, seed + 23);
      const base = bricks[Math.floor(bSeed * bricks.length) % bricks.length];
      let col = scaleRGB(base, 0.88 + n * 0.22);
      // Chiseled edge highlight (top) & shadow (bottom)
      let h = 0.72 + (n - 0.5) * 0.14;
      if (ly === 0) {
        col = scaleRGB(col, 1.07);
        h = 0.62;
      } else if (ly === brickH - 2) {
        col = scaleRGB(col, 0.90);
        h = 0.58;
      }
      if (lx === 1 || lx === 7) h -= 0.14;
      p.set(x, y, col, { h: clamp(h, 0, 1), rough: 192 + n * 34, metal: 0, emis: 0, wet: 24 });
    }
  });
}

function paintAshlarStone(p, cDark, cMid, cLight, mortarCol, seed, rowH = 8, roughBase = 175, wetBase = 32, bevel = 3.2) {
  p.normalStrength = bevel;
  p.each((x, y) => {
    const row = Math.floor(y / rowH);
    const ly = y % rowH;
    const offset = (row % 2) * 8;
    const bx = wrap(x + offset);
    const colIdx = Math.floor(bx / 16);
    const lx = bx % 16;
    const isJoint = ly === rowH - 1 || lx === 0;
    const f = tileFbm(x, y, seed);
    const n = hash2(x, y, seed + 17);
    const blockTint = 0.92 + hash2(colIdx, row, seed + 71) * 0.16;

    if (isJoint) {
      p.set(x, y, scaleRGB(mortarCol, 0.9 + n * 0.15), { h: 0.10, rough: 230, metal: 0, emis: 0, wet: wetBase * 0.6 });
    } else {
      let col = f < 0.5 ? mixRGB(cDark, cMid, f * 2) : mixRGB(cMid, cLight, (f - 0.5) * 2);
      col = scaleRGB(col, blockTint * (0.94 + n * 0.12));
      let h = 0.72 + (f - 0.5) * 0.14 + (n - 0.5) * 0.08;
      if (ly === 0 || lx === 1) { col = scaleRGB(col, 1.07); h = 0.60; }
      else if (ly === rowH - 2 || lx === 15) { col = scaleRGB(col, 0.89); h = 0.56; }
      p.set(x, y, col, { h: clamp(h, 0, 1), rough: roughBase + (n - 0.5) * 32, metal: 0, emis: 0, wet: wetBase });
    }
  });
}

function paintCurtainWall(p, glassDark, glassMid, glassLight, mullion, innerGlow, seed, metalVal = 190, roughVal = 22) {
  p.normalStrength = 2.6;
  p.each((x, y) => {
    const isMullion = x === 0 || x === 15 || y === 0 || y === 15 || x === 8;
    const isSpandrel = y >= 13;
    const n = hash2(x, y, seed + 3);
    if (isMullion) {
      const mCol = scaleRGB(mullion, 0.92 + n * 0.16);
      p.set(x, y, mCol, { h: 0.88, rough: 92, metal: 210, emis: 0, wet: 95 });
    } else if (isSpandrel) {
      const sCol = scaleRGB(mixRGB(mullion, glassDark, 0.45), 0.9 + n * 0.1);
      p.set(x, y, sCol, { h: 0.76, rough: 52, metal: 170, emis: 0, wet: 165 });
    } else {
      // Diagonal sky reflection sheen + subtle interior floor depth gradient
      const diag = ((x + (15 - y)) % 16) / 16;
      const sheen = Math.pow(clamp(1.0 - Math.abs(diag - 0.45) * 2.4, 0, 1), 2.0);
      const vert = y / 13.0;
      let col = mixRGB(glassLight, glassMid, vert * 0.75);
      col = mixRGB(col, glassDark, vert * vert * 0.55);
      // Subtle faint interior floor/blind band
      if (y === 2 || y === 3) col = mixRGB(col, glassDark, 0.25);
      else if (innerGlow && y >= 7 && y <= 11 && x >= 2 && x <= 13) {
        const roomNoise = hash2(x > 8 ? 1 : 0, 0, seed + 59);
        if (roomNoise > 0.45) col = mixRGB(col, innerGlow, 0.24 * (1 - Math.abs(x - 7.5) / 8));
      }
      col = mixRGB(col, [238, 245, 255], sheen * 0.24);
      p.set(x, y, col, {
        h: 0.42,
        rough: roughVal + (n - 0.5) * 6,
        metal: metalVal,
        emis: 0,
        wet: 245,
      });
    }
  });
}

function paintNeonMatrix(p, darkBg, midGlow, hotGlow, coreWhite, seed) {
  p.normalStrength = 2.0;
  p.each((x, y) => {
    const isFrame = x === 0 || x === 15 || y === 0 || y === 15;
    const isDot = (x & 1) === 1 && (y & 1) === 1;
    const band = Math.floor(y / 4);
    const barPattern = hash2(x >> 1, band, seed + 7);
    if (isFrame) {
      p.set(x, y, [32, 34, 42], { h: 0.86, rough: 95, metal: 185, emis: 40, wet: 120 });
    } else if (isDot) {
      let col = midGlow;
      let emis = 235;
      if (barPattern > 0.72) {
        col = coreWhite;
        emis = 255;
      } else if (barPattern > 0.35) {
        col = hotGlow;
        emis = 250;
      }
      p.set(x, y, col, { h: 0.68, rough: 35, metal: 0, emis, wet: 160 });
    } else {
      // Glowing diffusion between LED dots
      const glow = barPattern > 0.45 ? 0.68 : 0.42;
      p.set(x, y, mixRGB(darkBg, midGlow, glow), {
        h: 0.45,
        rough: 48,
        metal: 20,
        emis: Math.round(185 + glow * 65),
        wet: 125,
      });
    }
  });
}

function paintAwning(p, stripeColor, creamColor, faceGroup, seed) {
  p.normalStrength = 2.6;
  p.each((x, y) => {
    const isStripe = Math.floor(x / 2) % 2 === 0;
    const weave = ((x + y) & 1) * 0.05;
    const n = hash2(x, y, seed + 13);
    let col = isStripe ? stripeColor : creamColor;
    col = scaleRGB(col, 0.94 + weave + (n - 0.5) * 0.06);
    const ridge = isStripe ? 0.68 : 0.60;

    if (faceGroup === 1) {
      // Side valence with scalloped bottom fringe
      const scallop = y >= 13 && (x % 4 === 0 || x % 4 === 3);
      if (y >= 14 && (x % 4 === 0)) {
        // Deep shadowed fringe notch
        p.set(x, y, scaleRGB(col, 0.35), { h: 0.12, rough: 235, wet: 0 });
      } else if (scallop && y === 15) {
        p.set(x, y, scaleRGB(col, 0.42), { h: 0.18, rough: 235, wet: 0 });
      } else {
        const fold = y === 11 ? 0.80 : y === 12 ? 1.06 : 1.0;
        p.set(x, y, scaleRGB(col, fold), { h: ridge + (y === 12 ? 0.12 : 0), rough: 215, wet: 18 });
      }
    } else if (faceGroup === 2) {
      // Shadowed awning underside
      p.set(x, y, scaleRGB(col, 0.66), { h: ridge * 0.85, rough: 230, wet: 0 });
    } else {
      // Sunlit ribbed canvas top
      p.set(x, y, scaleRGB(col, 1.04), { h: ridge + 0.08, rough: 205, wet: 26 });
    }
  });
}

function paintGraffitiBrick(p, bricks, mortar, faceGroup, style, seed) {
  paintBrickWall(p, bricks, mortar, seed, 232, 4, 3.2);
  if (faceGroup !== 1) return; // Top/bottom stay raw brick

  const palette = style === 1
    ? [[20, 224, 244], [255, 68, 168], [255, 224, 48], [136, 255, 92]]
    : [[255, 118, 32], [32, 212, 198], [186, 86, 255], [255, 216, 62]];

  const spray = new Float32Array(TILE * TILE);
  const paintR = new Float32Array(TILE * TILE);
  const paintG = new Float32Array(TILE * TILE);
  const paintB = new Float32Array(TILE * TILE);

  // Paint overlapping bold wildstyle bubble blobs
  const blobs = style === 1
    ? [[3, 8, 3.2, 0], [7, 7, 3.8, 1], [11, 9, 3.3, 2], [13, 6, 2.3, 3], [5, 11, 2.1, 2]]
    : [[4, 7, 3.5, 2], [8, 8, 4.0, 0], [12, 7, 3.2, 1], [8, 4, 2.4, 3], [5, 12, 2.2, 1]];

  for (let y = 0; y < TILE; y++) {
    for (let x = 0; x < TILE; x++) {
      const i = y * TILE + x;
      let hit = false;
      let near = false;
      let chosen = palette[0];
      for (const [bx, by, rad, ci] of blobs) {
        const d = Math.hypot(x - bx, y - by);
        if (d < rad) {
          hit = true;
          chosen = palette[ci];
          // Crisp vertical highlight inside bubble
          const hi = y < by ? 1.15 : 0.90;
          paintR[i] = chosen[0] * hi;
          paintG[i] = chosen[1] * hi;
          paintB[i] = chosen[2] * hi;
          spray[i] = 0.92;
        } else if (d < rad + 1.05) {
          near = true;
        }
      }
      if (!hit && near) {
        // Bold street-art black outline!
        paintR[i] = 20;
        paintG[i] = 20;
        paintB[i] = 26;
        spray[i] = 0.88;
      }
      // Subtle spray drips
      if (!hit && y > 9 && (x === 3 || x === 7 || x === 11) && y < 14 + (x % 2)) {
        const dc = palette[(x + style) % palette.length];
        paintR[i] = dc[0];
        paintG[i] = dc[1];
        paintB[i] = dc[2];
        spray[i] = 0.78;
      }
    }
  }

  p.each((x, y, i) => {
    const t = spray[i];
    if (t > 0) {
      const n = hash2(x, y, seed + 99);
      const keepTex = 0.14 + n * 0.10;
      p.blend(x, y, [paintR[i], paintG[i], paintB[i]], t * (1 - keepTex), { rough: 155, wet: 38 });
    }
  });
}

// ---------------------------------------------------------------------------
// Minecraft Overworld Ore & Classic Block Helpers
// ---------------------------------------------------------------------------

function paintStoneOre(p, oreDark, oreMid, oreHot, oreOpts, seed) {
  // Authentic Minecraft rough cavern stone speckled with unmistakable ore clusters
  p.normalStrength = 3.0;
  p.each((x, y) => {
    const f = tileFbm(x, y, seed);
    const n = hash2(x, y, seed + 11);
    const shade = 0.80 + f * 0.30 + (n - 0.5) * 0.14;
    const base = scaleRGB([126, 128, 132], shade);
    const seam = tileNoise(x, y, 4, seed + 29) < 0.28;
    p.set(x, y, seam ? scaleRGB(base, 0.82) : base, {
      h: seam ? 0.30 : 0.44 + f * 0.16 + (n - 0.5) * 0.08,
      rough: 212 + (n - 0.5) * 24,
      metal: 0,
      emis: 0,
      wet: 18,
    });
  });

  // 4–5 crisp blocky Minecraft ore clusters per face
  const clusters = [
    [[2, 3], [3, 3], [3, 4], [4, 4]],
    [[10, 2], [11, 2], [11, 3], [12, 3], [12, 4]],
    [[6, 8], [7, 8], [7, 9], [8, 9], [6, 9]],
    [[2, 11], [3, 11], [3, 12], [2, 12]],
    [[11, 11], [12, 11], [12, 12], [13, 12]],
  ];
  const oxShift = Math.floor(hash2(seed, 3, seed + 7) * 3) - 1;
  const oyShift = Math.floor(hash2(5, seed, seed + 19) * 3) - 1;

  for (let ci = 0; ci < clusters.length; ci++) {
    const cells = clusters[ci];
    for (let pi = 0; pi < cells.length; pi++) {
      const cx = wrap(cells[pi][0] + oxShift + (ci & 1));
      const cy = wrap(cells[pi][1] + oyShift);
      // Slight dark recess lip around ore pocket for crisp tactile depth
      const n = hash2(cx, cy, seed + 47);
      let col = oreMid;
      if (pi === 0 || n > 0.78) col = oreHot;
      else if (pi === cells.length - 1 || n < 0.22) col = oreDark;
      p.set(cx, cy, col, {
        h: 0.78 + (pi === 0 ? 0.14 : 0.04),
        rough: oreOpts.rough,
        metal: oreOpts.metal,
        emis: (oreOpts.emis || 0) * (col === oreHot ? 1.0 : col === oreMid ? 0.72 : 0.38),
        wet: oreOpts.wet || 40,
      });
    }
  }
}

// ---------------------------------------------------------------------------
// Per-Block Master Painter (All 77 Blocks: 0..76, Top/Side/Bottom Distinct)
// ---------------------------------------------------------------------------

function paintBlockFace(p, id, faceGroup) {
  const prop = BLOCK_PROPS && BLOCK_PROPS[id] ? BLOCK_PROPS[id] : null;
  const fallbackCol = prop && prop.color ? prop.color : [160, 160, 160];
  p.reset(fallbackCol, 200, 0, 0, 0, 255);
  const seed = id * 131 + faceGroup * 29 + 17;

  switch (id) {
    case B('AIR'): {
      p.reset([0, 0, 0], 255, 0, 0, 0, 0);
      p.normalStrength = 0;
      return;
    }

    case B('WATER'): {
      p.normalStrength = 1.6;
      p.each((x, y) => {
        const wave = Math.sin((x + y * 0.5) * 0.78) * 0.5 + tileNoise(x, y, 4, seed) * 0.5;
        let col = mixRGB([26, 108, 178], [58, 168, 212], clamp(wave, 0, 1));
        if (wave > 0.86) col = mixRGB(col, [215, 244, 255], 0.55);
        p.set(x, y, col, { a: 165, h: 0.4 + wave * 0.25, rough: 18, metal: 0, emis: 0, wet: 255 });
      });
      return;
    }

    case B('GRASS'): {
      if (faceGroup === 0) paintGrassTop(p, seed);
      else if (faceGroup === 1) paintGrassSide(p, seed, false);
      else paintDirt(p, seed + 41);
      return;
    }

    case B('GRASS_FLOWER'): {
      if (faceGroup === 0) {
        paintGrassTop(p, seed);
        const flowers = [
          [3, 3, [255, 250, 232], [252, 200, 42]],
          [11, 5, [255, 118, 158], [255, 216, 112]],
          [6, 11, [252, 216, 56], [248, 146, 36]],
          [13, 12, [118, 188, 255], [255, 244, 158]],
          [2, 13, [242, 74, 78], [255, 224, 92]],
        ];
        for (const [fx, fy, petal, center] of flowers) {
          p.set(fx - 1, fy, petal, { h: 0.88, rough: 175 });
          p.set(fx + 1, fy, petal, { h: 0.88, rough: 175 });
          p.set(fx, fy - 1, petal, { h: 0.88, rough: 175 });
          p.set(fx, fy + 1, petal, { h: 0.88, rough: 175 });
          p.set(fx, fy, center, { h: 0.96, rough: 165 });
        }
      } else if (faceGroup === 1) {
        paintGrassSide(p, seed, true);
      } else {
        paintDirt(p, seed + 41);
      }
      return;
    }

    case B('DIRT'):
      paintDirt(p, seed);
      return;

    case B('SAND'): {
      p.normalStrength = 1.9;
      p.each((x, y) => {
        const ripple = Math.sin(y * 0.78 + tileNoise(x, y, 2, seed) * 2.2) * 0.5 + 0.5;
        const n = hash2(x, y, seed + 5);
        let col = mixRGB([206, 178, 122], [238, 218, 166], ripple * 0.7 + n * 0.3);
        const glint = n > 0.95 ? 1 : 0;
        if (glint) col = [252, 244, 216];
        p.set(x, y, col, { h: 0.40 + ripple * 0.28 + n * 0.10, rough: glint ? 90 : 215, wet: glint ? 120 : 8 });
      });
      return;
    }

    case B('GRAVEL'): {
      p.normalStrength = 3.2;
      p.each((x, y) => {
        const gx = x >> 1;
        const gy = y >> 1;
        const t = hash2(gx, gy, seed);
        const n = hash2(x, y, seed + 17);
        const c = mixRGB([96, 92, 90], [166, 158, 152], t * 0.75 + n * 0.25);
        const edge = ((x & 1) === 0 && (y & 1) === 0) ? -0.18 : 0.08;
        p.set(x, y, scaleRGB(c, edge < 0 ? 0.84 : 1.04), { h: clamp(0.45 + t * 0.32 + edge, 0, 1), rough: 215, wet: 28 });
      });
      return;
    }

    case B('BEDROCK_STONE'): {
      p.normalStrength = 3.8;
      p.each((x, y) => {
        const f = tileFbm(x, y, seed);
        const f2 = tileNoise(x, y, 8, seed + 33);
        const n = hash2(x, y, seed + 7);
        let col = mixRGB([34, 34, 38], [94, 94, 102], clamp(f * 0.8 + f2 * 0.4, 0, 1));
        let h = 0.25 + f * 0.55 + (n - 0.5) * 0.18;
        if (f < 0.28) { col = scaleRGB(col, 0.62); h = 0.08; }
        p.set(x, y, col, { h: clamp(h, 0, 1), rough: 218, wet: 34 });
      });
      return;
    }

    case B('ASPHALT'): {
      if (faceGroup === 0) paintAsphaltBase(p, seed, 1.0);
      else if (faceGroup === 1) paintAsphaltSide(p, seed);
      else paintAsphaltBase(p, seed + 19, 0.15);
      return;
    }

    case B('ASPHALT_LINE_YELLOW'): {
      if (faceGroup === 0) {
        paintAsphaltBase(p, seed, 0.85);
        // Classic NYC double-yellow center divider stripes with subtle tire wear
        for (let y = 0; y < TILE; y++) {
          for (const sx of [5, 6, 9, 10]) {
            const wear = hash2(sx, y, seed + 201);
            if (wear > 0.08) {
              const paint = mixRGB([236, 178, 30], [250, 206, 58], wear);
              p.blend(sx, y, paint, 0.86 + wear * 0.12, { h: 0.62, rough: 142, wet: 52 });
            }
          }
        }
      } else if (faceGroup === 1) paintAsphaltSide(p, seed);
      else paintAsphaltBase(p, seed + 19, 0.15);
      return;
    }

    case B('ASPHALT_LINE_WHITE'): {
      if (faceGroup === 0) {
        paintAsphaltBase(p, seed, 0.85);
        // Crisp NYC crosswalk / lane white stripe
        for (let y = 0; y < TILE; y++) {
          for (let x = 3; x <= 12; x++) {
            const wear = hash2(x, y, seed + 211);
            if (wear > 0.07) {
              const paint = mixRGB([212, 214, 216], [244, 245, 246], wear);
              p.blend(x, y, paint, 0.85 + wear * 0.12, { h: 0.62, rough: 146, wet: 48 });
            }
          }
        }
      } else if (faceGroup === 1) paintAsphaltSide(p, seed);
      else paintAsphaltBase(p, seed + 19, 0.15);
      return;
    }

    case B('SIDEWALK'): {
      if (faceGroup === 0) {
        p.normalStrength = 2.8;
        p.each((x, y) => {
          const isJoint = x === 0 || y === 0 || x === 8 || y === 8;
          const n = hash2(x, y, seed);
          const f = tileFbm(x, y, seed + 5);
          if (isJoint) {
            p.set(x, y, scaleRGB([108, 108, 106], 0.85 + n * 0.18), { h: 0.16, rough: 225, wet: 65 });
          } else {
            const damp = clamp((tileNoise(x, y, 2, seed + 41) - 0.55) * 2.2, 0, 1);
            let col = mixRGB([164, 162, 158], [198, 196, 190], f * 0.75 + n * 0.25);
            // Subtle sidewalk chamfer bevel near joints
            let h = 0.68 + (n - 0.5) * 0.10;
            if (x === 1 || y === 1 || x === 9 || y === 9) { col = scaleRGB(col, 1.05); h = 0.56; }
            else if (x === 7 || y === 7 || x === 15 || y === 15) { col = scaleRGB(col, 0.94); h = 0.54; }
            col = scaleRGB(col, 1 - damp * 0.12);
            p.set(x, y, col, { h, rough: lerp(196, 108, damp), wet: lerp(34, 145, damp) });
          }
        });
      } else if (faceGroup === 1) {
        // Curb face with bright chamfered top lip and gutter grime at bottom
        p.normalStrength = 2.6;
        p.each((x, y) => {
          const n = hash2(x, y, seed + 17);
          const grime = y > 11 ? (y - 11) / 4.0 : 0;
          let col = mixRGB([150, 148, 144], [186, 184, 178], n);
          if (y === 0) col = scaleRGB(col, 1.12);
          col = mixRGB(col, [78, 78, 74], grime * 0.55);
          p.set(x, y, col, { h: y === 0 ? 0.80 : 0.58 - grime * 0.12, rough: lerp(200, 130, grime), wet: 35 + grime * 90 });
        });
      } else {
        p.each((x, y) => {
          const n = hash2(x, y, seed + 29);
          p.set(x, y, scaleRGB([132, 130, 128], 0.92 + n * 0.14), { h: 0.45 + n * 0.1, rough: 225 });
        });
      }
      return;
    }

    case B('COBBLESTONE'): {
      // Historic DUMBO rounded granite cobbles with strong convex bevels + damp mortar sheen!
      const tones = [[104, 100, 96], [122, 114, 108], [92, 94, 102], [134, 120, 110]];
      p.normalStrength = 2.6;
      p.each((x, y) => {
        const row = Math.floor(y / 4);
        const ly = y % 4;
        const bx = wrap(x + (row % 2) * 2 + ((row * 3) & 1));
        const colIdx = Math.floor(bx / 4);
        const lx = bx % 4;
        const cx = 1.5;
        const cy = 1.5;
        const dist = Math.hypot((lx - cx) * 0.95, (ly - cy) * 1.05);
        const n = hash2(x, y, seed + 9);

        if (dist > 1.72) {
          // Damp dark recessed cobble mortar
          p.set(x, y, scaleRGB([48, 48, 52], 0.86 + n * 0.24), { h: 0.06, rough: 86, metal: 0, wet: 218 });
        } else {
          const base = tones[Math.floor(hash2(colIdx, row, seed + 31) * tones.length) % tones.length];
          const dome = clamp(1.0 - (dist / 1.85) * (dist / 1.85), 0, 1);
          const col = scaleRGB(base, 0.78 + dome * 0.34 + (n - 0.5) * 0.10);
          p.set(x, y, col, {
            h: 0.28 + dome * 0.68,
            rough: lerp(96, 152, dome * 0.8) + (n - 0.5) * 20,
            metal: 0,
            wet: lerp(200, 95, dome),
          });
        }
      });
      return;
    }

    case B('OAK_LOG'): {
      if (faceGroup === 0 || faceGroup === 2) {
        p.normalStrength = 2.4;
        p.each((x, y) => {
          const d = Math.max(Math.abs(x - 7.5), Math.abs(y - 7.5));
          const n = hash2(x, y, seed);
          if (d >= 6.4) {
            p.set(x, y, scaleRGB([84, 58, 34], 0.88 + n * 0.2), { h: 0.78, rough: 225 });
          } else {
            const ring = Math.sin(d * 2.1) * 0.5 + 0.5;
            const col = mixRGB([134, 96, 54], [186, 144, 88], ring);
            p.set(x, y, scaleRGB(col, 0.94 + n * 0.12), { h: 0.45 + ring * 0.22, rough: 195 });
          }
        });
      } else {
        p.normalStrength = 3.6;
        p.each((x, y) => {
          const ridge = tileNoise(x, y >> 1, 8, seed) * 0.7 + hash2(x, Math.floor(y / 3), seed + 13) * 0.3;
          const n = hash2(x, y, seed + 5);
          const col = mixRGB([66, 46, 28], [122, 86, 50], ridge);
          p.set(x, y, scaleRGB(col, 0.92 + n * 0.14), { h: 0.25 + ridge * 0.65, rough: 228, wet: 14 });
        });
      }
      return;
    }

    case B('BIRCH_LOG'): {
      if (faceGroup === 0 || faceGroup === 2) {
        p.normalStrength = 2.2;
        p.each((x, y) => {
          const d = Math.max(Math.abs(x - 7.5), Math.abs(y - 7.5));
          const n = hash2(x, y, seed);
          if (d >= 6.5) p.set(x, y, scaleRGB([212, 206, 194], 0.9 + n * 0.15), { h: 0.78, rough: 205 });
          else {
            const ring = Math.sin(d * 2.2) * 0.5 + 0.5;
            p.set(x, y, mixRGB([176, 148, 108], [218, 196, 152], ring), { h: 0.48 + ring * 0.18, rough: 190 });
          }
        });
      } else {
        p.normalStrength = 2.8;
        p.each((x, y) => {
          const n = hash2(x, y, seed);
          const dash = hash2(x >> 2, y, seed + 29);
          const isKnot = (dash > 0.87 && (x % 4) !== 3 && (y % 3) === 1);
          if (isKnot) {
            p.set(x, y, [56, 52, 48], { h: 0.24, rough: 230 });
          } else if (dash > 0.78 && (y % 2) === 0) {
            p.set(x, y, [132, 126, 118], { h: 0.42, rough: 210 });
          } else {
            const col = mixRGB([212, 208, 198], [240, 236, 228], n);
            p.set(x, y, col, { h: 0.68 + n * 0.12, rough: 192 });
          }
        });
      }
      return;
    }

    case B('OAK_LEAVES'): {
      const mult = faceGroup === 0 ? 1.08 : faceGroup === 2 ? 0.82 : 1.0;
      const pal = [[34, 78, 28], [58, 124, 42], [96, 166, 54], [142, 198, 72]].map((c) => scaleRGB(c, mult));
      paintLeaves(p, pal, seed, 0.37);
      return;
    }

    case B('AUTUMN_LEAVES_GOLD'): {
      const mult = faceGroup === 0 ? 1.08 : faceGroup === 2 ? 0.84 : 1.0;
      const pal = [[148, 78, 18], [212, 134, 24], [244, 186, 44], [255, 226, 98]].map((c) => scaleRGB(c, mult));
      paintLeaves(p, pal, seed, 0.36);
      return;
    }

    case B('AUTUMN_LEAVES_RED'): {
      const mult = faceGroup === 0 ? 1.08 : faceGroup === 2 ? 0.84 : 1.0;
      const pal = [[98, 22, 24], [176, 42, 32], [228, 78, 38], [252, 138, 52]].map((c) => scaleRGB(c, mult));
      paintLeaves(p, pal, seed, 0.385);
      return;
    }

    case B('CHERRY_LEAVES'): {
      const mult = faceGroup === 0 ? 1.06 : faceGroup === 2 ? 0.88 : 1.0;
      const pal = [[188, 92, 126], [234, 146, 178], [252, 196, 218], [255, 232, 242]].map((c) => scaleRGB(c, mult));
      paintLeaves(p, pal, seed, 0.37);
      return;
    }

    case B('PINE_LEAVES'): {
      const mult = faceGroup === 0 ? 1.06 : faceGroup === 2 ? 0.80 : 1.0;
      const pal = [[18, 46, 36], [30, 74, 54], [48, 108, 72], [78, 138, 90]].map((c) => scaleRGB(c, mult));
      paintLeaves(p, pal, seed, 0.365);
      return;
    }

    case B('WILLOW_LEAVES'): {
      const mult = faceGroup === 0 ? 1.06 : faceGroup === 2 ? 0.82 : 1.0;
      const pal = [[56, 86, 40], [92, 136, 58], [134, 176, 78], [168, 206, 104]].map((c) => scaleRGB(c, mult));
      paintLeaves(p, pal, seed, 0.35, faceGroup === 1);
      return;
    }

    case B('LIMESTONE'): {
      // Art Deco buff Indiana limestone ashlar (Empire State Building!)
      const rowH = faceGroup === 1 ? 8 : 16;
      paintAshlarStone(p, [196, 184, 160], [218, 206, 182], [234, 224, 202], [134, 124, 106], seed, rowH, 176, 28, 3.2);
      return;
    }

    case B('GRANITE'): {
      paintAshlarStone(p, [118, 114, 112], [146, 140, 138], [176, 168, 166], [82, 78, 78], seed, 8, 142, 48, 3.0);
      // Crystalline quartz/mica mineral speckles
      p.each((x, y) => {
        const n = hash2(x, y, seed + 77);
        if (n > 0.90) p.blend(x, y, [224, 218, 214], 0.55, { rough: 78, wet: 110 });
        else if (n < 0.08) p.blend(x, y, [52, 50, 52], 0.50, { rough: 110 });
      });
      return;
    }

    case B('MARBLE'): {
      p.normalStrength = 2.0;
      p.each((x, y) => {
        const isEdge = x === 0 || y === 0 || (faceGroup === 1 && y === 15);
        const veinWave = Math.sin((x * 0.65 + y * 0.85) + tileFbm(x, y, seed) * 5.2);
        const vein = Math.pow(clamp(1.0 - Math.abs(veinWave), 0, 1), 6.0);
        const n = hash2(x, y, seed + 13);
        let col = mixRGB([236, 234, 228], [174, 178, 186], vein * 0.65);
        if (isEdge) {
          p.set(x, y, scaleRGB(col, 0.72), { h: 0.25, rough: 120, metal: 0, wet: 90 });
        } else {
          p.set(x, y, scaleRGB(col, 0.97 + n * 0.05), { h: 0.72 - vein * 0.04, rough: 70 + n * 24, metal: 0, wet: 125 });
        }
      });
      return;
    }

    case B('SANDSTONE'): {
      if (faceGroup === 1) {
        p.normalStrength = 2.6;
        p.each((x, y) => {
          const strata = Math.sin(y * 1.15 + tileNoise(x, y, 2, seed) * 1.8) * 0.5 + 0.5;
          const n = hash2(x, y, seed + 9);
          let col = mixRGB([192, 152, 98], [234, 204, 146], strata);
          // Carved frieze band near top
          let h = 0.55 + strata * 0.22;
          if (y === 2) { col = scaleRGB(col, 0.76); h = 0.22; }
          else if (y === 1 || y === 3) { col = scaleRGB(col, 1.09); h = 0.84; }
          p.set(x, y, scaleRGB(col, 0.94 + n * 0.12), { h, rough: 196, wet: 16 });
        });
      } else {
        paintAshlarStone(p, [202, 168, 114], [222, 190, 134], [238, 212, 162], [156, 126, 82], seed, 16, 198, 14, 2.2);
      }
      return;
    }

    case B('RED_BRICK'): {
      const bricks = [
        [162, 68, 50], [148, 58, 44], [174, 78, 56], [128, 52, 42], [156, 62, 46],
      ];
      paintBrickWall(p, bricks, [176, 166, 150], seed, 232, faceGroup === 1 ? 4 : 8, 3.8);
      return;
    }

    case B('BROWNSTONE'): {
      // Iconic Upper West Side / Park Slope carved brownstone ashlar
      if (faceGroup === 1) {
        p.normalStrength = 3.6;
        p.each((x, y) => {
          const row = Math.floor(y / 8);
          const ly = y % 8;
          const isChannel = ly === 7 || x === ((row % 2) * 8);
          const f = tileFbm(x, y, seed);
          const n = hash2(x, y, seed + 23);
          if (isChannel) {
            p.set(x, y, [72, 46, 36], { h: 0.10, rough: 225, wet: 24 });
          } else {
            let col = mixRGB([112, 72, 54], [148, 98, 74], f * 0.7 + n * 0.3);
            let h = 0.72 + (f - 0.5) * 0.16;
            if (ly === 0) { col = scaleRGB(col, 1.09); h = 0.62; }
            else if (ly === 6) { col = scaleRGB(col, 0.85); h = 0.56; }
            p.set(x, y, col, { h, rough: 186 + n * 24, wet: 34 });
          }
        });
      } else {
        paintAshlarStone(p, [104, 68, 50], [134, 88, 66], [156, 106, 80], [72, 46, 36], seed, 8, 192, 26, 2.8);
      }
      return;
    }

    case B('TERRACOTTA'): {
      p.normalStrength = 3.2;
      if (faceGroup === 1) {
        // Ribbed architectural cornice terracotta tiles
        p.each((x, y) => {
          const rib = (x % 4) === 0;
          const course = y === 7 || y === 15;
          const n = hash2(x, y, seed);
          let col = mixRGB([178, 92, 58], [212, 124, 78], tileFbm(x, y, seed));
          if (course) p.set(x, y, [118, 62, 42], { h: 0.14, rough: 195, wet: 30 });
          else if (rib) p.set(x, y, scaleRGB(col, 0.80), { h: 0.28, rough: 155, wet: 52 });
          else p.set(x, y, scaleRGB(col, 1.02 + n * 0.08), { h: 0.78, rough: 118 + n * 22, wet: 76 });
        });
      } else {
        paintBrickWall(p, [[188, 102, 64], [204, 116, 72], [174, 90, 56]], [132, 74, 48], seed, 200, 8, 2.8);
      }
      return;
    }

    case B('CONCRETE_LIGHT'): {
      p.normalStrength = 2.0;
      p.each((x, y) => {
        const seam = x === 0 || y === 0;
        const hole = (x === 3 || x === 12) && (y === 3 || y === 12);
        const f = tileFbm(x, y, seed);
        const n = hash2(x, y, seed + 5);
        let col = mixRGB([176, 178, 176], [206, 208, 204], f * 0.7 + n * 0.3);
        if (seam) p.set(x, y, scaleRGB(col, 0.78), { h: 0.26, rough: 215, wet: 22 });
        else if (hole) p.set(x, y, [112, 114, 114], { h: 0.18, rough: 220, wet: 18 });
        else p.set(x, y, col, { h: 0.56 + (n - 0.5) * 0.12, rough: 196 + n * 24, wet: 24 });
      });
      return;
    }

    case B('CONCRETE_DARK'): {
      p.normalStrength = 2.6;
      p.each((x, y) => {
        const seam = x === 0 || y === 0;
        const streak = tileNoise(x, y >> 2, 8, seed + 17);
        const f = tileFbm(x, y, seed);
        const n = hash2(x, y, seed + 11);
        const dampBot = faceGroup === 1 ? clamp((y - 9) / 7, 0, 1) : 0;
        let col = mixRGB([78, 82, 86], [116, 120, 124], f * 0.65 + streak * 0.35);
        col = scaleRGB(col, 1 - dampBot * 0.24);
        if (seam) p.set(x, y, scaleRGB(col, 0.70), { h: 0.20, rough: 180, wet: 85 });
        else p.set(x, y, col, { h: 0.50 + (n - 0.5) * 0.18, rough: lerp(208, 110, dampBot), wet: lerp(28, 155, dampBot) });
      });
      return;
    }

    case B('STEEL_DARK'): {
      p.normalStrength = 3.2;
      p.each((x, y) => {
        const flange = x <= 1 || x >= 14 || y <= 1 || y >= 14;
        const rivet = (x === 1 || x === 14) && (y === 3 || y === 7 || y === 12) ||
                      (y === 1 || y === 14) && (x === 4 || x === 11);
        const diag = faceGroup === 1 && (Math.abs(x - y) <= 1 || Math.abs(x + y - 15) <= 1);
        const n = hash2(x, y, seed);
        if (rivet) p.set(x, y, [118, 126, 136], { h: 0.96, rough: 72, metal: 230, wet: 100 });
        else if (flange || diag) p.set(x, y, scaleRGB([72, 78, 86], 0.92 + n * 0.16), { h: 0.80, rough: 92, metal: 215, wet: 85 });
        else p.set(x, y, scaleRGB([48, 52, 58], 0.92 + n * 0.14), { h: 0.38, rough: 118, metal: 205, wet: 65 });
      });
      return;
    }

    case B('STEEL_BLUE'): {
      p.normalStrength = 2.0;
      p.each((x, y) => {
        const seam = x === 0 || y === 0 || y === 8;
        const brush = tileNoise(x >> 1, y, 8, seed);
        const n = hash2(x, y, seed + 5);
        let col = mixRGB([74, 102, 132], [108, 140, 174], brush * 0.7 + n * 0.3);
        if (seam) p.set(x, y, scaleRGB(col, 0.68), { h: 0.28, rough: 110, metal: 185, wet: 80 });
        else p.set(x, y, col, { h: 0.68 + brush * 0.08, rough: 74 + n * 22, metal: 198, wet: 135 });
      });
      return;
    }

    case B('STEEL_BRIGHT'): {
      // Chrysler Building gleaming stainless steel — blazes like liquid gold at sunrise!
      p.normalStrength = 2.2;
      p.each((x, y) => {
        const seam = x === 0 || y === 0;
        const flute = faceGroup === 1 ? Math.sin(x * Math.PI / 4) * 0.5 + 0.5 : tileNoise(x, y, 4, seed);
        const n = hash2(x, y, seed);
        let col = mixRGB([206, 214, 224], [244, 246, 250], flute * 0.75 + n * 0.25);
        if (seam) p.set(x, y, [146, 154, 166], { h: 0.30, rough: 64, metal: 225, wet: 195 });
        else p.set(x, y, col, { h: 0.60 + flute * 0.24, rough: 30 + n * 16, metal: 242, wet: 235 });
      });
      return;
    }

    case B('COPPER_PATINA'): {
      // Statue of Liberty oxidized verdigris seafoam-copper panels with rivets!
      p.normalStrength = 2.8;
      p.each((x, y) => {
        const seam = x === 0 || y === 0 || (faceGroup === 1 && y === 8);
        const rivet = (x === 1 || x === 14) && (y === 2 || y === 6 || y === 10 || y === 14);
        const f = tileFbm(x, y, seed);
        const streak = tileNoise(x, y >> 2, 8, seed + 23);
        const n = hash2(x, y, seed + 5);
        let col = mixRGB([56, 134, 118], [118, 202, 178], f * 0.62 + streak * 0.38);
        if (f < 0.24) col = mixRGB(col, [120, 88, 66], 0.24); // subtle bronze under-tone
        if (rivet) p.set(x, y, mixRGB(col, [186, 232, 216], 0.45), { h: 0.94, rough: 88, metal: 190, wet: 145 });
        else if (seam) p.set(x, y, scaleRGB(col, 0.58), { h: 0.16, rough: 168, metal: 120, wet: 135 });
        else p.set(x, y, scaleRGB(col, 0.94 + n * 0.12), { h: 0.58 + f * 0.22, rough: lerp(96, 154, f), metal: lerp(185, 118, f), wet: 122 });
      });
      return;
    }

    case B('GOLD_METAL'): {
      p.normalStrength = 2.4;
      p.each((x, y) => {
        const border = x === 0 || x === 15 || y === 0 || y === 15;
        const inner = x === 2 || x === 13 || y === 2 || y === 13;
        const sheen = Math.pow(clamp(1.0 - Math.abs(((x + y) / 30) - 0.45) * 2.5, 0, 1), 1.8);
        const n = hash2(x, y, seed);
        let col = mixRGB([212, 158, 38], [255, 224, 96], sheen * 0.72 + n * 0.22);
        if (border) p.set(x, y, scaleRGB([164, 114, 24], 0.95 + n * 0.1), { h: 0.34, rough: 58, metal: 235, wet: 215 });
        else if (inner) p.set(x, y, mixRGB(col, [255, 246, 186], 0.45), { h: 0.88, rough: 32, metal: 245, wet: 245 });
        else p.set(x, y, col, { h: 0.68, rough: 36 + n * 14, metal: 242, wet: 235 });
      });
      return;
    }

    case B('WOOD_PLANKS'): {
      p.normalStrength = 3.0;
      p.each((x, y) => {
        const plank = Math.floor(y / 4);
        const ly = y % 4;
        const seamX = wrap(x + plank * 6) === 0;
        const isGap = ly === 3 || seamX;
        const grain = tileNoise(x >> 2, y, 8, seed + plank * 17);
        const n = hash2(x, y, seed + 5);
        if (isGap) {
          p.set(x, y, [78, 52, 28], { h: 0.14, rough: 232, wet: 10 });
        } else {
          const plankTint = 0.90 + hash2(0, plank, seed + 41) * 0.20;
          let col = mixRGB([148, 102, 56], [194, 144, 86], grain * 0.75 + n * 0.25);
          col = scaleRGB(col, plankTint);
          if (ly === 0) col = scaleRGB(col, 1.07);
          const isNail = (wrap(x + plank * 6) === 1 || wrap(x + plank * 6) === 15) && ly === 1;
          if (isNail) p.set(x, y, [62, 58, 56], { h: 0.48, rough: 140, metal: 180 });
          else p.set(x, y, col, { h: 0.64 + grain * 0.16, rough: 178 + n * 28, wet: 26 });
        }
      });
      return;
    }

    case B('GLASS_SKY'):
      paintCurtainWall(p, [38, 76, 118], [76, 134, 186], [134, 188, 232], [44, 54, 68], [186, 212, 238], seed, 188, 20);
      return;

    case B('GLASS_DARK'):
      paintCurtainWall(p, [18, 24, 34], [34, 46, 62], [68, 84, 108], [26, 28, 32], [116, 138, 168], seed, 198, 18);
      return;

    case B('GLASS_GOLD'):
      paintCurtainWall(p, [84, 58, 32], [148, 106, 54], [218, 174, 96], [54, 42, 30], [255, 212, 128], seed, 206, 22);
      return;

    case B('GLASS_CLEAR'): {
      p.normalStrength = 1.6;
      p.each((x, y) => {
        const frame = x === 0 || x === 15 || y === 0 || y === 15;
        const glint = (x + y === 6 || x + y === 7) || (x === 3 && y === 2);
        if (frame) {
          p.set(x, y, [178, 192, 204], { a: 235, h: 0.85, rough: 72, metal: 185, wet: 180 });
        } else if (glint) {
          p.set(x, y, [242, 250, 255], { a: 155, h: 0.50, rough: 12, metal: 130, wet: 255 });
        } else {
          p.set(x, y, [196, 228, 246], { a: 84, h: 0.45, rough: 14, metal: 110, wet: 250 });
        }
      });
      return;
    }

    case B('WINDOW_LIT_WARM'): {
      if (faceGroup !== 1) {
        paintAshlarStone(p, [78, 72, 68], [98, 92, 86], [116, 108, 102], [52, 48, 46], seed, 8, 182, 28, 2.4);
        return;
      }
      p.normalStrength = 2.8;
      p.each((x, y) => {
        const isFrame = x === 0 || x === 15 || y === 0 || y === 15;
        const isSill = y === 15;
        const isMullion = y === 7 || x === 7;
        const n = hash2(x, y, seed);
        if (isSill) {
          p.set(x, y, scaleRGB([112, 104, 96], 0.94 + n * 0.12), { h: 0.96, rough: 180, wet: 35 });
        } else if (isFrame) {
          p.set(x, y, scaleRGB([54, 48, 46], 0.92 + n * 0.14), { h: 0.86, rough: 162, wet: 40 });
        } else if (isMullion) {
          p.set(x, y, [42, 34, 30], { h: 0.72, rough: 130, emis: 25, wet: 55 });
        } else {
          // Warm glowing golden apartment interior with blinds & soft curtain silhouettes!
          const distLamp = Math.hypot(x - 10.5, y - 9.5);
          const lampGlow = clamp(1.0 - distLamp / 8.5, 0, 1);
          const isCurtain = (x === 1 || x === 14) && y >= 1 && y <= 13;
          const isBlind = y === 1 || y === 2;
          let col = mixRGB([242, 162, 62], [255, 236, 154], lampGlow * 0.82 + 0.18);
          let emis = 220 + lampGlow * 35;
          if (isCurtain) {
            col = mixRGB([164, 86, 38], col, 0.42);
            emis = 135;
          } else if (isBlind) {
            col = scaleRGB(col, 0.74);
            emis = 158;
          }
          p.set(x, y, col, { h: 0.32, rough: 26, metal: 40, emis, wet: 220 });
        }
      });
      return;
    }

    case B('WINDOW_LIT_COOL'): {
      if (faceGroup !== 1) {
        paintAshlarStone(p, [58, 66, 76], [76, 86, 98], [94, 106, 120], [40, 46, 54], seed, 8, 170, 32, 2.2);
        return;
      }
      p.normalStrength = 2.6;
      p.each((x, y) => {
        const isFrame = x === 0 || x === 15 || y === 0 || y === 15;
        const isMullion = y === 8 || x === 8;
        const n = hash2(x, y, seed);
        if (isFrame) {
          p.set(x, y, scaleRGB([44, 52, 64], 0.92 + n * 0.12), { h: 0.88, rough: 96, metal: 185, wet: 95 });
        } else if (isMullion) {
          p.set(x, y, [38, 44, 54], { h: 0.72, rough: 82, metal: 185, emis: 20 });
        } else {
          // Modern Manhattan office glow with crisp ceiling fixture + partition silhouette
          const blind = (y === 1 || y === 3) && x < 12;
          const desk = y >= 12 && x >= 2 && x <= 6;
          let col = mixRGB([164, 212, 248], [236, 248, 255], clamp(1.0 - Math.abs(y - 6) / 7, 0, 1));
          let emis = 232;
          if (blind) { col = scaleRGB(col, 0.78); emis = 175; }
          if (desk) { col = mixRGB(col, [48, 72, 98], 0.60); emis = 104; }
          p.set(x, y, col, { h: 0.34, rough: 24, metal: 60, emis, wet: 230 });
        }
      });
      return;
    }

    case B('WINDOW_DARK'): {
      if (faceGroup !== 1) {
        paintAshlarStone(p, [54, 58, 66], [70, 76, 86], [86, 92, 102], [38, 42, 48], seed, 8, 178, 32, 2.2);
        return;
      }
      p.normalStrength = 2.8;
      p.each((x, y) => {
        const isFrame = x === 0 || x === 15 || y === 0 || y === 15;
        const isMullion = y === 7 || x === 8;
        if (isFrame || isMullion) {
          p.set(x, y, [40, 44, 52], { h: isFrame ? 0.88 : 0.72, rough: 112, metal: 140, wet: 80 });
        } else {
          const sheen = Math.pow(clamp(1.0 - Math.abs((x + (15 - y)) / 16 - 0.55) * 2.6, 0, 1), 2.0);
          let col = mixRGB([18, 26, 40], [42, 58, 82], y / 14);
          col = mixRGB(col, [148, 176, 212], sheen * 0.35);
          p.set(x, y, col, { h: 0.30, rough: 22, metal: 165, emis: 0, wet: 240 });
        }
      });
      return;
    }

    case B('LAMP_GLOW'): {
      p.normalStrength = 2.6;
      p.each((x, y) => {
        const rim = x === 0 || x === 15 || y === 0 || y === 15 || (faceGroup === 1 && (x === 7 && (y < 2 || y > 13)));
        const d = Math.hypot(x - 7.5, y - 7.5);
        const core = clamp(1.0 - d / 8.5, 0, 1);
        if (rim) {
          p.set(x, y, [56, 46, 38], { h: 0.90, rough: 105, metal: 195, emis: 0, wet: 90 });
        } else {
          const col = mixRGB([255, 196, 86], [255, 250, 224], core * core);
          p.set(x, y, col, { h: 0.58 + core * 0.25, rough: 32, metal: 0, emis: 255, wet: 180 });
        }
      });
      return;
    }

    case B('TORCH_FLAME'): {
      p.normalStrength = 2.0;
      p.each((x, y) => {
        const d = Math.hypot((x - 7.5) * 1.1, (y - 8.5) * 0.9);
        const n = tileNoise(x, y, 4, seed);
        const heat = clamp(1.15 - d / 7.8 + (n - 0.5) * 0.35, 0, 1);
        let col;
        if (heat > 0.72) col = mixRGB([255, 228, 86], [255, 254, 232], (heat - 0.72) / 0.28);
        else if (heat > 0.38) col = mixRGB([246, 114, 22], [255, 214, 64], (heat - 0.38) / 0.34);
        else col = mixRGB([194, 42, 16], [246, 114, 22], heat / 0.38);
        p.set(x, y, col, { h: 0.5 + heat * 0.4, rough: 40, metal: 0, emis: 255, wet: 0 });
      });
      return;
    }

    case B('NEON_RED'):
      paintNeonMatrix(p, [92, 12, 20], [236, 36, 52], [255, 92, 102], [255, 214, 216], seed);
      return;
    case B('NEON_CYAN'):
      paintNeonMatrix(p, [12, 68, 92], [24, 206, 238], [96, 242, 255], [220, 255, 255], seed);
      return;
    case B('NEON_MAGENTA'):
      paintNeonMatrix(p, [78, 12, 72], [224, 40, 206], [255, 108, 240], [255, 218, 252], seed);
      return;
    case B('NEON_GOLD'):
      paintNeonMatrix(p, [86, 56, 10], [242, 178, 30], [255, 224, 86], [255, 252, 214], seed);
      return;
    case B('NEON_GREEN'):
      paintNeonMatrix(p, [14, 72, 32], [38, 226, 98], [116, 255, 152], [224, 255, 232], seed);
      return;
    case B('NEON_WHITE'):
      paintNeonMatrix(p, [108, 118, 134], [216, 228, 244], [242, 248, 255], [255, 255, 255], seed);
      return;

    case B('GRAFFITI_1'): {
      const bricks = [[158, 70, 52], [142, 60, 44], [168, 78, 56], [126, 54, 42]];
      paintGraffitiBrick(p, bricks, [168, 158, 144], faceGroup, 1, seed);
      return;
    }

    case B('GRAFFITI_2'): {
      const bricks = [[72, 68, 74], [60, 58, 66], [84, 78, 86], [52, 50, 56]];
      paintGraffitiBrick(p, bricks, [44, 42, 46], faceGroup, 2, seed);
      return;
    }

    case B('AWNING_RED'):
      paintAwning(p, [196, 36, 40], [242, 232, 214], faceGroup, seed);
      return;

    case B('AWNING_GREEN'):
      paintAwning(p, [28, 116, 62], [242, 234, 216], faceGroup, seed);
      return;

    case B('SUBWAY_TILE'): {
      p.normalStrength = 2.6;
      p.each((x, y) => {
        const row = Math.floor(y / 4);
        const ly = y % 4;
        const bx = wrap(x + (row % 2) * 4);
        const lx = bx % 8;
        const grout = ly === 3 || lx === 0;
        const isMosaic = faceGroup === 1 && row === 1;
        const n = hash2(x, y, seed);
        if (grout) {
          p.set(x, y, [78, 82, 80], { h: 0.16, rough: 190, wet: 90 });
        } else if (isMosaic) {
          const checker = ((x + y) & 1) === 0;
          const col = checker ? [32, 108, 86] : [56, 142, 112];
          p.set(x, y, scaleRGB(col, 0.94 + n * 0.12), { h: 0.78, rough: 52, wet: 175 });
        } else {
          const col = mixRGB([214, 218, 212], [238, 240, 236], n);
          p.set(x, y, col, { h: 0.76, rough: 44 + n * 18, wet: 175 });
        }
      });
      return;
    }

    case B('DUMPSTER_GREEN'): {
      p.normalStrength = 3.2;
      if (faceGroup === 0) {
        // Heavy ribbed black plastic hinged lid
        p.each((x, y) => {
          const split = x === 7 || x === 8;
          const rib = (y % 4) === 1;
          const n = hash2(x, y, seed);
          const col = split ? [20, 22, 24] : scaleRGB(rib ? [48, 52, 56] : [36, 40, 44], 0.94 + n * 0.12);
          p.set(x, y, col, { h: split ? 0.18 : rib ? 0.80 : 0.60, rough: 142, metal: 20, wet: 55 });
        });
      } else {
        // Corrugated dark-green steel body with subtle rust near bottom rim
        p.each((x, y) => {
          const rib = (x % 4) === 1 || (x % 4) === 2;
          const rim = y <= 1 || y >= 14;
          const rust = y >= 12 && hash2(x, y, seed + 37) > 0.62;
          const n = hash2(x, y, seed);
          let col = rim ? [30, 62, 42] : rib ? [48, 96, 62] : [36, 76, 48];
          col = scaleRGB(col, 0.92 + n * 0.16);
          if (rust) col = mixRGB(col, [122, 66, 36], 0.62);
          p.set(x, y, col, { h: rim ? 0.86 : rib ? 0.78 : 0.36, rough: rust ? 210 : 124, metal: rust ? 40 : 165, wet: 48 });
        });
      }
      return;
    }

    case B('BRIDGE_STONE'): {
      // Monumental Brooklyn Bridge Neo-Gothic rusticated granite ashlar!
      p.normalStrength = 2.9;
      const rowH = 8;
      p.each((x, y) => {
        const row = Math.floor(y / rowH);
        const ly = y % rowH;
        const bx = wrap(x + (row % 2) * 8);
        const colIdx = Math.floor(bx / 16);
        const lx = bx % 16;
        const joint = ly === rowH - 1 || lx === 0;
        const pillow = Math.min(lx, 15 - lx, ly, rowH - 2 - ly);
        const f = tileFbm(x, y, seed);
        const n = hash2(x, y, seed + 13);
        const tint = 0.92 + hash2(colIdx, row, seed + 61) * 0.16;
        if (joint) {
          p.set(x, y, [78, 72, 66], { h: 0.06, rough: 235, wet: 36 });
        } else {
          let col = mixRGB([142, 134, 122], [186, 176, 160], f * 0.7 + n * 0.3);
          col = scaleRGB(col, tint * (pillow === 0 ? 0.86 : 1.02));
          const h = clamp(0.32 + Math.min(pillow, 2) * 0.28 + (n - 0.5) * 0.10, 0, 1);
          p.set(x, y, col, { h, rough: 176 + n * 28, wet: 38 });
        }
      });
      return;
    }

    case B('BRIDGE_CABLE'): {
      p.normalStrength = 3.8;
      p.each((x, y) => {
        // Tight diagonal braided steel wire strands
        const strand = Math.sin((x + y * 0.75) * 1.57) * 0.5 + 0.5;
        const n = hash2(x, y, seed);
        const col = mixRGB([112, 118, 128], [214, 220, 228], strand * 0.85 + n * 0.15);
        p.set(x, y, col, { h: 0.25 + strand * 0.70, rough: 62 + (1 - strand) * 42, metal: 232, wet: 165 });
      });
      return;
    }

    case B('RED_STAIRS'): {
      // Iconic Times Square TKTS glowing ruby-red glass steps!
      p.normalStrength = 2.6;
      p.each((x, y) => {
        const nosing = faceGroup === 1 && y <= 1;
        const seam = x === 0 || x === 15 || y === 15;
        const n = hash2(x, y, seed);
        if (nosing) {
          p.set(x, y, [224, 220, 224], { h: 0.88, rough: 58, metal: 210, emis: 40, wet: 185 });
        } else if (seam) {
          p.set(x, y, [118, 14, 22], { h: 0.25, rough: 80, metal: 60, emis: 85, wet: 150 });
        } else {
          const glow = 0.78 + Math.sin(y * 0.45) * 0.18 + n * 0.08;
          const col = mixRGB([176, 18, 28], [250, 52, 62], clamp(glow - 0.1, 0, 1));
          p.set(x, y, col, { h: 0.62, rough: 36, metal: 45, emis: 145, wet: 190 });
        }
      });
      return;
    }

    case B('PICNIC_CLOTH'): {
      // Classic Central Park red-and-white gingham picnic cloth
      p.normalStrength = 1.6;
      p.each((x, y) => {
        const gx = (x >> 2) & 1;
        const gy = (y >> 2) & 1;
        const weave = ((x + y) & 1) * 0.06;
        let col;
        if (gx === 1 && gy === 1) col = [196, 36, 44];
        else if (gx === 1 || gy === 1) col = [232, 122, 126];
        else col = [248, 240, 232];
        p.set(x, y, scaleRGB(col, 0.94 + weave), { h: 0.5 + weave * 1.4, rough: 235, wet: 0 });
      });
      return;
    }

    case B('COURT_BLUE'): {
      p.normalStrength = 1.8;
      p.each((x, y) => {
        const n = hash2(x, y, seed);
        const f = tileFbm(x, y, seed);
        const col = mixRGB([42, 96, 162], [62, 122, 192], f * 0.6 + n * 0.4);
        p.set(x, y, col, { h: 0.48 + (n - 0.5) * 0.16, rough: 176 + n * 24, wet: 28 });
      });
      return;
    }

    case B('COURT_RED'): {
      p.normalStrength = 1.8;
      p.each((x, y) => {
        const n = hash2(x, y, seed);
        const f = tileFbm(x, y, seed);
        const col = mixRGB([164, 68, 52], [192, 88, 68], f * 0.6 + n * 0.4);
        p.set(x, y, col, { h: 0.48 + (n - 0.5) * 0.16, rough: 180 + n * 24, wet: 24 });
      });
      return;
    }

    case B('STEAM_VENT'): {
      // Heavy cast-iron NYC steam grate / manhole cover with recessed dark slots!
      p.normalStrength = 2.8;
      p.each((x, y) => {
        const border = x <= 1 || x >= 14 || y <= 1 || y >= 14;
        const bolt = (x === 1 || x === 14) && (y === 1 || y === 14);
        const barX = (x % 3 === 2) || y === 7 || y === 8;
        const n = hash2(x, y, seed);
        if (bolt) {
          p.set(x, y, [132, 136, 142], { h: 0.98, rough: 82, metal: 220, wet: 155 });
        } else if (border) {
          p.set(x, y, scaleRGB([84, 86, 92], 0.9 + n * 0.18), { h: 0.86, rough: 112, metal: 205, wet: 168 });
        } else if (barX) {
          p.set(x, y, scaleRGB([72, 74, 80], 0.9 + n * 0.18), { h: 0.78, rough: 120, metal: 200, wet: 145 });
        } else {
          // Deep dark steam cavity slot (opaque so ground never leaks void)
          p.set(x, y, [16, 16, 20], { h: 0.04, rough: 225, metal: 40, wet: 95 });
        }
      });
      return;
    }

    case B('TRAFFIC_LIGHT_POLE'): {
      p.normalStrength = 2.6;
      p.each((x, y) => {
        const cyl = faceGroup === 1 ? Math.sin((x / 15) * Math.PI) : 0.65;
        const collar = faceGroup === 1 && (y === 2 || y === 13);
        const n = hash2(x, y, seed);
        let col = mixRGB([48, 52, 58], [108, 114, 122], cyl * 0.75 + n * 0.25);
        if (collar) col = scaleRGB(col, 0.76);
        p.set(x, y, col, { h: collar ? 0.90 : 0.50 + cyl * 0.25, rough: 96, metal: 215, wet: 110 });
      });
      return;
    }

    // -----------------------------------------------------------------------
    // Classic Minecraft Overworld Blocks (65..76)
    // -----------------------------------------------------------------------

    case B('SNOW_BLOCK'): {
      p.normalStrength = 2.0;
      p.each((x, y) => {
        const f = tileFbm(x, y, seed);
        const drift = faceGroup === 1 ? Math.sin(y * 0.75 + tileNoise(x, y, 2, seed) * 1.4) * 0.5 + 0.5 : f;
        const n = hash2(x, y, seed + 13);
        const tint = faceGroup === 2 ? [208, 224, 246] : [224, 236, 252];
        let col = mixRGB(tint, [252, 254, 255], clamp(drift * 0.72 + n * 0.28, 0, 1));
        const glint = n > 0.93;
        if (glint) col = [255, 255, 255];
        p.set(x, y, col, {
          h: 0.52 + drift * 0.28 + (n - 0.5) * 0.08,
          rough: glint ? 46 : 194 + n * 24,
          metal: 0,
          emis: 0,
          wet: glint ? 165 : 22,
        });
      });
      return;
    }

    case B('STONE_ORE_COAL'):
      paintStoneOre(p, [18, 18, 22], [36, 38, 44], [64, 68, 76], { rough: 175, metal: 25, wet: 34 }, seed);
      return;

    case B('STONE_ORE_IRON'):
      paintStoneOre(p, [142, 102, 74], [198, 152, 114], [234, 200, 166], { rough: 108, metal: 162, wet: 95 }, seed);
      return;

    case B('STONE_ORE_GOLD'):
      paintStoneOre(p, [176, 116, 16], [238, 178, 32], [255, 234, 112], { rough: 38, metal: 240, emis: 42, wet: 215 }, seed);
      return;

    case B('STONE_ORE_DIAMOND'):
      paintStoneOre(p, [16, 154, 182], [44, 232, 246], [214, 255, 255], { rough: 24, metal: 192, emis: 190, wet: 250 }, seed);
      return;

    case B('WHEAT_CROP'): {
      p.normalStrength = 3.2;
      if (faceGroup === 0) {
        // Lush sunlit golden wheat-head canopy from above
        p.each((x, y) => {
          const clump = hash2(x >> 1, y >> 1, seed + 5);
          const n = hash2(x, y, seed + 17);
          const isGap = ((x + y) & 3) === 0 && n < 0.45;
          if (isGap) {
            p.set(x, y, scaleRGB([112, 82, 26], 0.85 + n * 0.25), { h: 0.24, rough: 215, wet: 10 });
          } else {
            let col = mixRGB([206, 158, 34], [252, 224, 92], clamp(clump * 0.6 + n * 0.4, 0, 1));
            if (n > 0.86) col = [255, 242, 154];
            p.set(x, y, col, { h: 0.65 + clump * 0.25 + n * 0.08, rough: 176 + n * 24, wet: 18 });
          }
        });
      } else if (faceGroup === 1) {
        // Upright golden Minecraft wheat stalks rising from dark soil stems!
        // Because WHEAT_CROP is flagged foliage (wind sway + alpha cutout),
        // lacy cutout tips strictly in y=0..2 give swaying feathery grain heads
        // with warm golden RGB kept in holes so mipmaps never darken edges.
        p.each((x, y) => {
          const stalk = hash2(x, 0, seed + 23);
          const stalkH = 12 + Math.floor(stalk * 4);
          const isStalk = (x % 2 === 0) || stalk > 0.55;
          const n = hash2(x, y, seed + 41);
          const topDist = y;
          const isTipCutout = topDist <= 2 && !isStalk && topDist < 16 - stalkH + 2;
          if (!isStalk && topDist < 16 - stalkH + 5) {
            // Shadowed interior between golden wheat stalks (keep warm RGB on cutout tips!)
            p.set(
              x,
              y,
              isTipCutout ? [226, 188, 62] : scaleRGB([94, 70, 22], 0.82 + n * 0.25),
              { a: isTipCutout ? 0 : 255, h: 0.16, rough: 225, wet: 8 }
            );
          } else {
            const v = 1.0 - y / 15.0; // 0 bottom, 1 top
            let col;
            if (v < 0.28) col = mixRGB([86, 62, 28], [148, 114, 34], v / 0.28);
            else if (v < 0.72) col = mixRGB([164, 126, 32], [232, 192, 54], (v - 0.28) / 0.44);
            else col = mixRGB([232, 192, 54], [255, 238, 122], (v - 0.72) / 0.28);
            if (!isStalk) col = scaleRGB(col, 0.74);
            p.set(x, y, scaleRGB(col, 0.92 + n * 0.16), {
              h: isStalk ? 0.68 + v * 0.24 : 0.28,
              rough: 182 + n * 24,
              wet: 18,
            });
          }
        });
      } else {
        p.each((x, y) => {
          const n = hash2(x, y, seed + 9);
          p.set(x, y, scaleRGB([112, 80, 32], 0.88 + n * 0.22), { h: 0.4 + n * 0.15, rough: 225 });
        });
      }
      return;
    }

    case B('FARMLAND'): {
      if (faceGroup === 0) {
        // Classic wet furrowed Minecraft tilled soil rows!
        p.normalStrength = 3.4;
        p.each((x, y) => {
          const furrow = (y % 4) === 1;
          const crest = (y % 4) === 3;
          const n = hash2(x, y, seed + 7);
          const moist = tileNoise(x, y, 2, seed + 31);
          if (furrow) {
            p.set(x, y, scaleRGB([48, 30, 18], 0.88 + n * 0.2), { h: 0.12, rough: 74, wet: 215 });
          } else {
            let col = crest ? [104, 68, 42] : [82, 52, 32];
            col = scaleRGB(col, 0.88 + n * 0.20 - moist * 0.10);
            p.set(x, y, col, { h: crest ? 0.84 : 0.56, rough: lerp(218, 128, moist * 0.55), wet: lerp(35, 118, moist) });
          }
        });
      } else if (faceGroup === 1) {
        paintDirt(p, seed + 19);
        for (let y = 0; y < 3; y++) {
          for (let x = 0; x < TILE; x++) {
            const n = hash2(x, y, seed + 53);
            p.blend(x, y, [56, 36, 22], 0.72, { h: 0.62 + n * 0.12, rough: 120, wet: 130 });
          }
        }
      } else {
        paintDirt(p, seed + 41);
      }
      return;
    }

    case B('CRAFTING_TABLE'): {
      p.normalStrength = 2.8;
      if (faceGroup === 0) {
        // Iconic Minecraft 3x3 Crafting Table top grid!
        p.each((x, y) => {
          const border = x <= 1 || x >= 14 || y <= 1 || y >= 14;
          const gx = x - 2;
          const gy = y - 2;
          const gridLine = !border && (gx % 4 === 3 || gy % 4 === 3);
          const n = hash2(x, y, seed);
          if (border) {
            const rim = x === 0 || x === 15 || y === 0 || y === 15;
            p.set(x, y, scaleRGB(rim ? [92, 58, 30] : [132, 86, 46], 0.92 + n * 0.14), { h: rim ? 0.86 : 0.76, rough: 185 });
          } else if (gridLine) {
            p.set(x, y, [62, 38, 20], { h: 0.16, rough: 225 });
          } else {
            const cell = ((Math.floor(gx / 4) + Math.floor(gy / 4)) & 1) === 0;
            const base = cell ? [178, 128, 72] : [162, 114, 62];
            p.set(x, y, scaleRGB(base, 0.94 + n * 0.12), { h: 0.64, rough: 176, wet: 22 });
          }
        });
      } else if (faceGroup === 1) {
        // Classic oak cabinet + pixel-art hanging iron saw & hammer!
        p.each((x, y) => {
          const plank = y % 4 === 3;
          const post = x <= 1 || x >= 14;
          const topTrim = y <= 1;
          const n = hash2(x, y, seed + 13);
          if (post || topTrim) {
            p.set(x, y, scaleRGB([88, 56, 30], 0.90 + n * 0.16), { h: 0.82, rough: 196 });
          } else if (plank) {
            p.set(x, y, [104, 68, 36], { h: 0.24, rough: 218 });
          } else {
            const grain = tileNoise(x >> 2, y, 8, seed + 29);
            p.set(x, y, scaleRGB(mixRGB([148, 102, 56], [182, 130, 74], grain), 0.94 + n * 0.12), { h: 0.50, rough: 184 });
          }
        });
        // Iconic hanging iron saw (left) & hammer/pliers (right)
        p.rect(3, 4, 3, 5, [196, 202, 210], { h: 0.90, rough: 78, metal: 215, wet: 95 });
        p.set(3, 9, [132, 138, 148], { h: 0.88, rough: 82, metal: 215 });
        p.set(5, 9, [132, 138, 148], { h: 0.88, rough: 82, metal: 215 });
        p.rect(4, 2, 2, 2, [68, 42, 24], { h: 0.94, rough: 200 });
        p.rect(10, 3, 3, 2, [96, 102, 112], { h: 0.92, rough: 76, metal: 220, wet: 100 });
        p.rect(11, 5, 1, 5, [104, 62, 30], { h: 0.88, rough: 195 });
        p.rect(9, 10, 4, 3, [76, 48, 28], { h: 0.72, rough: 210 });
      } else {
        p.each((x, y) => {
          const n = hash2(x, y, seed + 21);
          p.set(x, y, scaleRGB([152, 106, 58], 0.9 + n * 0.18), { h: y % 4 === 3 ? 0.2 : 0.62, rough: 198 });
        });
      }
      return;
    }

    case B('FURNACE'): {
      p.normalStrength = 3.0;
      const paintCobbleBase = () => {
        p.each((x, y) => {
          const row = Math.floor(y / 4);
          const ly = y % 4;
          const bx = wrap(x + (row % 2) * 3);
          const lx = bx % 6;
          const joint = ly === 3 || lx === 0;
          const n = hash2(x, y, seed);
          if (joint) {
            p.set(x, y, [68, 68, 72], { h: 0.18, rough: 225, wet: 24 });
          } else {
            const bTint = 0.88 + hash2(Math.floor(bx / 6), row, seed + 17) * 0.22;
            p.set(x, y, scaleRGB([132, 130, 128], bTint * (0.94 + n * 0.12)), { h: 0.68 + (n - 0.5) * 0.12, rough: 184 });
          }
        });
      };
      paintCobbleBase();
      if (faceGroup === 0) {
        // Dark iron top chimney flue rim
        p.rect(4, 4, 8, 8, [68, 70, 74], { h: 0.84, rough: 112, metal: 180 });
        p.rect(5, 5, 6, 6, [26, 22, 22], { h: 0.14, rough: 230, emis: 40 });
      } else if (faceGroup === 1) {
        // Classic glowing Minecraft Furnace front face!
        // Dark stone bezel around upper smelting slot & lower firebox
        p.rect(3, 3, 10, 4, [48, 46, 48], { h: 0.80, rough: 190 });
        p.rect(4, 4, 8, 2, [20, 18, 20], { h: 0.12, rough: 235 });
        // Blazing lower firebox chamber
        p.rect(3, 9, 10, 5, [48, 44, 44], { h: 0.82, rough: 185 });
        for (let y = 10; y <= 13; y++) {
          for (let x = 4; x <= 11; x++) {
            const d = Math.hypot((x - 7.5) * 0.72, y - 12.6);
            const t = clamp(1.0 - d / 3.8 + (hash2(x, y, seed + 71) - 0.5) * 0.2, 0, 1);
            let col;
            if (t > 0.68) col = mixRGB([255, 220, 76], [255, 252, 212], (t - 0.68) / 0.32);
            else if (t > 0.34) col = mixRGB([242, 102, 18], [255, 206, 56], (t - 0.34) / 0.34);
            else col = mixRGB([112, 24, 12], [242, 102, 18], t / 0.34);
            p.set(x, y, col, { h: 0.18 + t * 0.2, rough: 60, emis: Math.round(165 + t * 90), wet: 40 });
          }
        }
      }
      return;
    }

    case B('TORCH_POST'): {
      p.normalStrength = 2.6;
      if (faceGroup === 0) {
        // Blazing golden-white top flame cap framed by dark oak torch rim
        p.each((x, y) => {
          const rim = x <= 1 || x >= 14 || y <= 1 || y >= 14;
          const d = Math.hypot(x - 7.5, y - 7.5);
          const heat = clamp(1.0 - d / 7.5, 0, 1);
          if (rim) {
            p.set(x, y, [56, 38, 22], { h: 0.80, rough: 195 });
          } else {
            const col = mixRGB([255, 134, 24], [255, 252, 214], heat * heat * 0.9 + 0.1);
            p.set(x, y, col, { h: 0.6 + heat * 0.32, rough: 40, emis: 255, wet: 80 });
          }
        });
      } else if (faceGroup === 1) {
        // Iconic wooden oak torch post topped by a glowing amber lantern flame!
        p.each((x, y) => {
          const isPost = x >= 6 && x <= 9;
          const isCorner = x <= 1 || x >= 14;
          const n = hash2(x, y, seed);
          if (y <= 6) {
            // Glowing fiery upper lantern crown
            const d = Math.hypot((x - 7.5) * 0.9, y - 3.6);
            const heat = clamp(1.08 - d / 6.2 + (n - 0.5) * 0.18, 0, 1);
            if (isCorner && y === 0) {
              p.set(x, y, [46, 34, 24], { h: 0.85, rough: 170, metal: 140 });
            } else {
              const col = heat > 0.62
                ? mixRGB([255, 206, 54], [255, 252, 216], (heat - 0.62) / 0.38)
                : mixRGB([214, 82, 18], [255, 194, 48], heat / 0.62);
              p.set(x, y, col, { h: 0.52 + heat * 0.35, rough: 44, emis: Math.round(185 + heat * 70), wet: 60 });
            }
          } else if (y === 7) {
            // Dark iron torch collar
            p.set(x, y, scaleRGB([52, 48, 48], 0.9 + n * 0.18), { h: 0.88, rough: 96, metal: 195, emis: 30 });
          } else if (isPost) {
            // Sturdy oak torch handle catching warm ember glow from above
            const glow = clamp(1.0 - (y - 8) / 8, 0, 1);
            const col = mixRGB([92, 60, 32], [176, 114, 52], glow * 0.6 + n * 0.2);
            p.set(x, y, col, { h: 0.78, rough: 205, emis: Math.round(glow * 55) });
          } else {
            // Dark warm-lit lantern frame backdrop so cube reads crisp & glowing
            const glow = clamp(1.0 - Math.hypot(x - 7.5, y - 6) / 10, 0, 1);
            p.set(x, y, mixRGB([54, 34, 20], [128, 72, 26], glow), { h: 0.32, rough: 190, emis: Math.round(glow * 95) });
          }
        });
      } else {
        p.each((x, y) => {
          const n = hash2(x, y, seed + 17);
          p.set(x, y, scaleRGB([72, 46, 26], 0.9 + n * 0.18), { h: 0.55, rough: 215 });
        });
      }
      return;
    }

    case B('MUSHROOM_RED'): {
      p.normalStrength = 2.4;
      if (faceGroup === 2) {
        // Cream-tan radial mushroom gill underside!
        p.each((x, y) => {
          const ang = Math.atan2(y - 7.5, x - 7.5);
          const gill = Math.sin(ang * 14.0) * 0.5 + 0.5;
          const n = hash2(x, y, seed + 5);
          const col = mixRGB([164, 134, 96], [224, 202, 166], gill * 0.8 + n * 0.2);
          p.set(x, y, col, { h: 0.25 + gill * 0.58, rough: 212, wet: 10 });
        });
      } else {
        // Vibrant classic Minecraft red mushroom cap with crisp off-white spots!
        const spots = [
          [2, 3, 2.0], [10, 2, 1.8], [6, 8, 2.2], [12, 10, 1.9], [3, 12, 1.7],
        ];
        p.each((x, y) => {
          const f = tileFbm(x, y, seed);
          const n = hash2(x, y, seed + 11);
          let isSpot = false;
          for (const [sx, sy, sr] of spots) {
            if (Math.hypot(x - sx, y - sy) < sr) { isSpot = true; break; }
          }
          if (isSpot) {
            const col = mixRGB([232, 222, 206], [255, 250, 240], n * 0.6 + 0.4);
            p.set(x, y, col, { h: 0.86, rough: 192, wet: 22 });
          } else {
            const col = mixRGB([176, 24, 26], [228, 52, 44], f * 0.65 + n * 0.35);
            p.set(x, y, col, { h: 0.56 + f * 0.14, rough: 178 + n * 24, wet: 34 });
          }
        });
      }
      return;
    }

    case B('HAY_BALE'): {
      p.normalStrength = 3.0;
      if (faceGroup === 0 || faceGroup === 2) {
        // Cross-cut golden straw end-grain bundle!
        p.each((x, y) => {
          const band = x === 3 || x === 12 || y === 3 || y === 12;
          const n = hash2(x, y, seed);
          const straw = hash2(x, y, seed + 19);
          if (band && ((x + y) & 1) === 0 && (x === 3 || x === 12)) {
            p.set(x, y, [196, 40, 36], { h: 0.88, rough: 205 });
          } else {
            const col = mixRGB([154, 114, 26], [244, 202, 68], straw * 0.78 + n * 0.22);
            p.set(x, y, col, { h: 0.34 + straw * 0.48, rough: 206, wet: 10 });
          }
        });
      } else {
        // Bundled golden wheat straw wrapped with 2 crisp bright crimson twine bands!
        p.each((x, y) => {
          const isTwine = y === 4 || y === 11;
          const straw = tileNoise(x >> 1, y, 8, seed + 7) * 0.6 + hash2(x, y, seed + 23) * 0.4;
          const n = hash2(x, y, seed + 37);
          if (isTwine) {
            const knot = x === 4 || x === 11;
            const col = knot ? [226, 56, 48] : mixRGB([164, 28, 28], [208, 46, 40], n);
            p.set(x, y, col, { h: knot ? 0.96 : 0.88, rough: 200, wet: 16 });
          } else {
            const seam = y === 3 || y === 5 || y === 10 || y === 12;
            let col = mixRGB([168, 126, 26], [242, 198, 62], straw);
            if (seam) col = scaleRGB(col, 0.78);
            p.set(x, y, col, { h: seam ? 0.36 : 0.48 + straw * 0.30, rough: 208 + n * 22, wet: 12 });
          }
        });
      }
      return;
    }

    default: {
      // Safe rich fallback for any unknown ID
      p.each((x, y) => {
        const n = hash2(x, y, seed);
        p.set(x, y, scaleRGB(fallbackCol, 0.90 + n * 0.20), { h: 0.45 + n * 0.15, rough: 200 });
      });
      return;
    }
  }
}

function uploadArrayTexture(gl, data, layerCount, anisoExt, maxAniso) {
  const tex = gl.createTexture();
  gl.bindTexture(gl.TEXTURE_2D_ARRAY, tex);
  gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
  gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);

  gl.texImage3D(
    gl.TEXTURE_2D_ARRAY,
    0,
    gl.RGBA8,
    TILE,
    TILE,
    layerCount,
    0,
    gl.RGBA,
    gl.UNSIGNED_BYTE,
    data
  );

  gl.generateMipmap(gl.TEXTURE_2D_ARRAY);
  gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MIN_FILTER, gl.NEAREST_MIPMAP_LINEAR);
  gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
  gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_WRAP_S, gl.REPEAT);
  gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_WRAP_T, gl.REPEAT);

  if (anisoExt && maxAniso > 1) {
    gl.texParameterf(gl.TEXTURE_2D_ARRAY, anisoExt.TEXTURE_MAX_ANISOTROPY_EXT, Math.min(4, maxAniso));
  }

  return tex;
}

export function createVoxelTextureAtlases(gl) {
  const count = typeof BLOCK_COUNT === 'number' && BLOCK_COUNT > 0 ? BLOCK_COUNT : 77;
  const layerCount = count * FACES_PER_BLOCK; // 77 * 3 = 231
  const totalBytes = TILE * TILE * layerCount * 4;

  const albedoData = new Uint8Array(totalBytes);
  const normalData = new Uint8Array(totalBytes);
  const pbrData = new Uint8Array(totalBytes);

  const painter = new TilePainter();

  for (let blockId = 0; blockId < count; blockId++) {
    for (let faceGroup = 0; faceGroup < FACES_PER_BLOCK; faceGroup++) {
      const layer = blockId * FACES_PER_BLOCK + faceGroup;
      paintBlockFace(painter, blockId, faceGroup);
      painter.commit(layer, albedoData, normalData, pbrData);
    }
  }

  const anisoExt =
    gl.getExtension('EXT_texture_filter_anisotropic') ||
    gl.getExtension('WEBKIT_EXT_texture_filter_anisotropic') ||
    gl.getExtension('MOZ_EXT_texture_filter_anisotropic');
  const maxAniso = anisoExt ? gl.getParameter(anisoExt.MAX_TEXTURE_MAX_ANISOTROPY_EXT) : 1;

  const albedoArray = uploadArrayTexture(gl, albedoData, layerCount, anisoExt, maxAniso);
  const normalArray = uploadArrayTexture(gl, normalData, layerCount, anisoExt, maxAniso);
  const pbrArray = uploadArrayTexture(gl, pbrData, layerCount, anisoExt, maxAniso);

  gl.bindTexture(gl.TEXTURE_2D_ARRAY, null);

  return {
    albedoArray,
    normalArray,
    pbrArray,
    layerCount,
    tileSize: TILE,
  };
}
