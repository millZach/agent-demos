// Procedural 16x8 PBR Voxel Texture Atlas (64x64 per tile -> 1024x512 RGBA)
// Outputs: albedoMap, normalMap, ormMap (R=Roughness, G=Metalness, B=Height/AO), emissiveMap
import * as THREE from '../vendor/three.module.js';
import { ATLAS_COLS, ATLAS_ROWS, TILE_PX, T } from './blocks.js';
import { clamp, hash2i } from './noise.js';

function makeBuf(w, h) {
  return new Uint8ClampedArray(w * h * 4);
}

function rgb(hex) {
  return [(hex >> 16) & 255, (hex >> 8) & 255, hex & 255];
}

function mix3(a, b, t) {
  return [
    clamp(a[0] + (b[0] - a[0]) * t, 0, 255),
    clamp(a[1] + (b[1] - a[1]) * t, 0, 255),
    clamp(a[2] + (b[2] - a[2]) * t, 0, 255),
  ];
}

// Per-tile painterly + crisp voxel micro-detail synthesizer
// Each tile generator writes RGBA albedo, height (0..1), rough (0..1), metal (0..1), emissive [r,g,b]
export function generateVoxelAtlas() {
  const W = ATLAS_COLS * TILE_PX;
  const H = ATLAS_ROWS * TILE_PX;
  const albedo = makeBuf(W, H);
  const orm = makeBuf(W, H);
  const emissive = makeBuf(W, H);
  const heightField = new Float32Array(W * H);

  function setPx(tx, ty, lx, ly, r, g, b, a = 255, h = 0.5, rough = 0.78, metal = 0.0, er = 0, eg = 0, eb = 0) {
    const px = tx * TILE_PX + lx;
    const py = ty * TILE_PX + ly;
    const i = (py * W + px) * 4;
    albedo[i] = clamp(Math.round(r), 0, 255);
    albedo[i + 1] = clamp(Math.round(g), 0, 255);
    albedo[i + 2] = clamp(Math.round(b), 0, 255);
    albedo[i + 3] = clamp(Math.round(a), 0, 255);

    orm[i] = clamp(Math.round(rough * 255), 0, 255);
    orm[i + 1] = clamp(Math.round(metal * 255), 0, 255);
    orm[i + 2] = clamp(Math.round(h * 255), 0, 255);
    orm[i + 3] = 255;

    emissive[i] = clamp(Math.round(er), 0, 255);
    emissive[i + 1] = clamp(Math.round(eg), 0, 255);
    emissive[i + 2] = clamp(Math.round(eb), 0, 255);
    emissive[i + 3] = 255;

    heightField[py * W + px] = h;
  }

  function tileCoord(idx) {
    return [idx % ATLAS_COLS, Math.floor(idx / ATLAS_COLS)];
  }

  // Subtle chamfer edge bevel factor so every voxel catches sunlight on edges!
  function edgeBevel(x, y, s = 2.2) {
    const d = Math.min(x, y, TILE_PX - 1 - x, TILE_PX - 1 - y);
    return d < s ? (d / s) * 0.14 - 0.14 : 0;
  }

  function fillTile(idx, fn) {
    const [tx, ty] = tileCoord(idx);
    for (let y = 0; y < TILE_PX; y++) {
      for (let x = 0; x < TILE_PX; x++) {
        // Quantized 16x16 Minecraft-ish texel coordinate + fine 64x64 micro grain
        const px = Math.floor(x / 4);
        const py = Math.floor(y / 4);
        const n1 = hash2i(px + idx * 31, py + idx * 17, 101);
        const n2 = hash2i(x + idx * 53, y + idx * 29, 777);
        const out = fn(x, y, px, py, n1, n2);
        const bev = out.noBevel ? 0 : edgeBevel(x, y, out.bevel ?? 2.0);
        setPx(
          tx, ty, x, y,
          out.c[0] + bev * 32,
          out.c[1] + bev * 32,
          out.c[2] + bev * 32,
          out.a ?? 255,
          clamp((out.h ?? 0.5) + bev, 0, 1),
          out.r ?? 0.78,
          out.m ?? 0.0,
          out.e ? out.e[0] : 0,
          out.e ? out.e[1] : 0,
          out.e ? out.e[2] : 0
        );
      }
    }
  }

  // Helper for crisp window facade tiles (NYC skyscrapers & apartments)
  function windowFacade(idx, baseHex, mullionHex, glassHex, litChance, warmLit, cols, rows, bevelAmt = 1.6) {
    const base = rgb(baseHex);
    const mull = rgb(mullionHex);
    const glass = rgb(glassHex);
    fillTile(idx, (x, y, px, py, n1, n2) => {
      const cw = TILE_PX / cols;
      const ch = TILE_PX / rows;
      const cx = Math.floor(x / cw);
      const cy = Math.floor(y / ch);
      const fx = (x % cw) / cw;
      const fy = (y % ch) / ch;
      const borderX = fx < 0.16 || fx > 0.84;
      const borderY = fy < 0.18 || fy > 0.80;
      const isWin = !borderX && !borderY;
      const cellRand = hash2i(cx + idx * 13, cy + idx * 7, 303);
      const micro = (n2 - 0.5) * 14;
      if (isWin) {
        const isLit = cellRand < litChance * 0.52;
        // Subtle vertical gradient inside window (sky reflection + blinds)
        const blind = fy < 0.34 ? 0.14 : 0;
        const grad = (1 - fy) * 0.22 + (n2 - 0.5) * 0.06;
        let c = mix3(glass, [156, 186, 214], grad + blind);
        if (fy > 0.55 && fx < 0.5) c = mix3(c, [14, 20, 30], 0.32); // dark room silhouette
        let e = null;
        if (isLit) {
          const wCol = warmLit ? mix3([255, 194, 110], [255, 224, 158], (cellRand * 4) % 1) : mix3([182, 218, 255], [255, 216, 150], (cellRand * 5) % 1);
          c = mix3(c, wCol, 0.32);
          e = [wCol[0] * 0.72, wCol[1] * 0.64, wCol[2] * 0.48];
        }
        return { c, h: 0.28, r: 0.08, m: 0.35, e, bevel: 0.6 };
      }
      const isSill = fy >= 0.80 && fy < 0.90 && !borderX;
      const col = isSill ? mix3(base, [245, 240, 230], 0.22) : (borderX && (fx < 0.07 || fx > 0.93) ? mull : base);
      return {
        c: [col[0] + micro, col[1] + micro, col[2] + micro],
        h: isSill ? 0.84 : 0.72 + (n1 - 0.5) * 0.1,
        r: isSill ? 0.62 : 0.74,
        m: 0.05,
        bevel: bevelAmt,
      };
    });
  }

  // Helper for curtain-wall glass skyscrapers
  function curtainWall(idx, tintHex, frameHex, litChance, diagonalSheen = false) {
    const tint = rgb(tintHex);
    const frame = rgb(frameHex);
    fillTile(idx, (x, y, px, py, n1, n2) => {
      const cw = 16;
      const ch = 16;
      const cx = Math.floor(x / cw);
      const cy = Math.floor(y / ch);
      const lx = x % cw;
      const ly = y % ch;
      const isFrame = lx === 0 || ly === 0 || ly === 1 || lx === 15;
      if (isFrame) {
        return { c: frame, h: 0.82, r: 0.28, m: 0.82, bevel: 0.6 };
      }
      const cell = hash2i(cx + idx * 19, cy + idx * 11, 511);
      const diag = diagonalSheen ? Math.sin((x + y) * 0.10) * 0.14 : 0;
      const floorBand = ly > 10 ? -0.22 : 0;
      let c = mix3(tint, [168, 204, 236], clamp(0.14 + (1 - ly / ch) * 0.20 + diag + (cell - 0.5) * 0.12, 0, 0.72));
      c = [c[0] + floorBand * 65 + (n2 - 0.5) * 5, c[1] + floorBand * 65 + (n2 - 0.5) * 5, c[2] + floorBand * 48 + (n2 - 0.5) * 5];
      let e = null;
      if (ly >= 3 && ly <= 9 && cell < litChance * 0.48) {
        const w = cell < litChance * 0.30 ? [255, 212, 138] : [174, 214, 250];
        c = mix3(c, w, 0.28);
        e = [w[0] * 0.68, w[1] * 0.62, w[2] * 0.48];
      }
      return { c, h: 0.42, r: 0.06, m: 0.58, e, noBevel: true };
    });
  }

  // Helper for lush leaves with cutout holes
  function leavesTile(idx, darkHex, midHex, lightHex, petalHex = null) {
    const dark = rgb(darkHex);
    const mid = rgb(midHex);
    const light = rgb(lightHex);
    const petal = petalHex ? rgb(petalHex) : null;
    fillTile(idx, (x, y, px, py, n1, n2) => {
      const cluster = hash2i(Math.floor(x / 8) + idx * 11, Math.floor(y / 8) + idx * 19, 88);
      const v = n1 * 0.65 + cluster * 0.35;
      if (v < 0.21) return { c: dark, a: 0, h: 0.1, r: 0.9, noBevel: true };
      let c = v < 0.55 ? mix3(dark, mid, (v - 0.21) / 0.34) : mix3(mid, light, (v - 0.55) / 0.45);
      if (petal && n1 > 0.79) c = mix3(c, petal, 0.85);
      const micro = (n2 - 0.5) * 20;
      return { c: [c[0] + micro, c[1] + micro, c[2] + micro], a: 255, h: 0.35 + v * 0.55, r: 0.72, noBevel: true };
    });
  }

  // Helper for cross flora (tall grass, flowers, wheat)
  function crossFloraTile(idx, kind) {
    fillTile(idx, (x, y, px, py, n1, n2) => {
      const fx = x / TILE_PX;
      const fy = y / TILE_PX; // 0 top .. 1 bottom
      const dx = Math.abs(fx - 0.5);
      if (kind === 'grass') {
        const blade = Math.sin((x + idx * 3) * 0.42) * 0.5 + 0.5;
        const hBlade = 0.22 + hash2i(Math.floor(x / 4), 1, 77) * 0.55;
        if (1 - fy < hBlade && blade > 0.35) {
          const c = mix3([56, 114, 38], [134, 188, 66], 1 - fy + (n2 - 0.5) * 0.15);
          return { c, a: 255, h: 0.6, r: 0.72, noBevel: true };
        }
        return { c: [0, 0, 0], a: 0, noBevel: true };
      }
      if (kind === 'wheat') {
        const stalk = x % 8;
        if (stalk >= 2 && stalk <= 5 && fy > 0.12) {
          const grain = fy < 0.46;
          const c = grain ? mix3([214, 178, 62], [248, 218, 102], n1) : mix3([128, 146, 52], [186, 170, 62], 1 - fy);
          return { c, a: 255, h: 0.65, r: 0.75, noBevel: true };
        }
        return { c: [0, 0, 0], a: 0, noBevel: true };
      }
      // flowers
      const stem = dx < 0.045 && fy > 0.36;
      const leaf = fy > 0.62 && fy < 0.80 && Math.abs(fx - (fy > 0.7 ? 0.38 : 0.62)) < 0.09;
      const dist = Math.hypot((fx - 0.5) * 1.1, fy - 0.29);
      const isHead = dist < (kind === 'dandelion' ? 0.16 : 0.145) + (n1 - 0.5) * 0.03;
      if (isHead) {
        const fc =
          kind === 'poppy' ? mix3([195, 24, 24], [248, 72, 48], 1 - dist * 4)
            : kind === 'dandelion' ? mix3([232, 184, 18], [255, 242, 92], 1 - dist * 4)
              : mix3([218, 86, 148], [255, 176, 208], 1 - dist * 4);
        return { c: dist < 0.04 && kind === 'poppy' ? [38, 26, 22] : fc, a: 255, h: 0.8, r: 0.6, noBevel: true };
      }
      if (stem || leaf) {
        return { c: mix3([48, 104, 34], [94, 152, 54], 1 - fy), a: 255, h: 0.55, r: 0.72, noBevel: true };
      }
      return { c: [0, 0, 0], a: 0, noBevel: true };
    });
  }

  // ---- NATURAL MINECRAFT BLOCKS ----
  fillTile(T.GRASS_TOP, (x, y, px, py, n1, n2) => {
    const blade = hash2i(Math.floor(x / 2), Math.floor(y / 2), 19);
    const c = mix3([74, 134, 48], [116, 174, 62], n1 * 0.65 + blade * 0.35);
    const micro = (n2 - 0.5) * 16;
    return { c: [c[0] + micro, c[1] + micro, c[2] + micro * 0.5], h: 0.48 + blade * 0.28, r: 0.84, bevel: 1.5 };
  });

  fillTile(T.DIRT, (x, y, px, py, n1, n2) => {
    const pebble = n1 > 0.86 ? 26 : 0;
    const c = mix3([98, 68, 44], [136, 98, 64], n1 * 0.75 + n2 * 0.25);
    return { c: [c[0] + pebble, c[1] + pebble, c[2] + pebble * 0.8], h: 0.35 + n1 * 0.42, r: 0.92 };
  });

  fillTile(T.GRASS_SIDE, (x, y, px, py, n1, n2) => {
    const drip = 10 + Math.floor(hash2i(px, 3, 44) * 12);
    if (y < drip) {
      const c = mix3([72, 132, 46], [118, 176, 62], n1 * 0.7 + (1 - y / drip) * 0.3);
      return { c, h: 0.72 + (n2 - 0.5) * 0.14, r: 0.84 };
    }
    const c = mix3([96, 66, 42], [134, 96, 62], n1 * 0.7 + n2 * 0.3);
    const aoLip = y < drip + 4 ? -18 : 0;
    return { c: [c[0] + aoLip, c[1] + aoLip, c[2] + aoLip], h: 0.4 + n1 * 0.28, r: 0.92 };
  });

  fillTile(T.STONE, (x, y, px, py, n1, n2) => {
    const stratum = Math.sin(y * 0.18 + n1 * 1.4) * 8;
    const c = mix3([112, 115, 120], [148, 152, 156], n1 * 0.6 + n2 * 0.4);
    return { c: [c[0] + stratum, c[1] + stratum, c[2] + stratum], h: 0.45 + n1 * 0.35, r: 0.85 };
  });

  fillTile(T.COBBLESTONE, (x, y, px, py, n1, n2) => {
    const row = Math.floor(y / 16);
    const off = (row % 2) * 11;
    const bx = (x + off) % 21;
    const by = y % 16;
    const mortar = bx < 2 || by < 2;
    if (mortar) return { c: [64, 66, 70], h: 0.18, r: 0.96, bevel: 0.8 };
    const stoneId = hash2i(Math.floor((x + off) / 21), row, 222);
    const c = mix3([104, 106, 112], [164, 166, 170], stoneId * 0.7 + n2 * 0.3);
    return { c, h: 0.68 + stoneId * 0.22 + (n2 - 0.5) * 0.08, r: 0.80, bevel: 1.5 };
  });

  fillTile(T.STONE_BRICK, (x, y, px, py, n1, n2) => {
    const row = Math.floor(y / 16);
    const off = (row % 2) * 16;
    const bx = (x + off) % 32;
    const by = y % 16;
    if (bx < 2 || by < 2) return { c: [76, 78, 82], h: 0.22, r: 0.95 };
    const s = hash2i(Math.floor((x + off) / 32), row, 91);
    const c = mix3([126, 128, 132], [168, 170, 172], s * 0.6 + n2 * 0.4);
    return { c, h: 0.72 + (n2 - 0.5) * 0.12, r: 0.76 };
  });

  fillTile(T.DEEPSLATE, (x, y, px, py, n1, n2) => {
    const streak = Math.sin(y * 0.32 + Math.floor(x / 8) * 1.1) * 10;
    const c = mix3([48, 52, 60], [82, 86, 96], n1 * 0.55 + n2 * 0.45);
    return { c: [c[0] + streak, c[1] + streak, c[2] + streak], h: 0.4 + n1 * 0.4, r: 0.82 };
  });

  fillTile(T.BEDROCK, (x, y, px, py, n1, n2) => {
    const c = mix3([22, 24, 28], [76, 78, 84], n1 * 0.8 + n2 * 0.2);
    return { c, h: 0.2 + n1 * 0.7, r: 0.95 };
  });

  fillTile(T.SAND, (x, y, px, py, n1, n2) => {
    const ripple = Math.sin(y * 0.28 + x * 0.08) * 8;
    const c = mix3([206, 186, 136], [234, 218, 170], n2 * 0.65 + n1 * 0.35);
    return { c: [c[0] + ripple, c[1] + ripple, c[2] + ripple * 0.7], h: 0.48 + ripple * 0.015, r: 0.92 };
  });

  fillTile(T.GRAVEL, (x, y, px, py, n1, n2) => {
    const c = mix3([102, 98, 96], [164, 158, 154], n1 * 0.6 + n2 * 0.4);
    return { c, h: 0.3 + n1 * 0.55, r: 0.94 };
  });

  fillTile(T.OAK_LOG_SIDE, (x, y, px, py, n1, n2) => {
    const bark = Math.sin(x * 0.55 + n1 * 2.2) * 0.5 + 0.5;
    const c = mix3([74, 52, 32], [122, 90, 56], bark * 0.75 + n2 * 0.25);
    return { c, h: 0.28 + bark * 0.62, r: 0.92 };
  });

  fillTile(T.OAK_LOG_TOP, (x, y, px, py, n1, n2) => {
    const d = Math.hypot(x - 31.5, y - 31.5);
    if (d > 26) return { c: mix3([68, 48, 28], [108, 78, 48], n1), h: 0.78, r: 0.92 };
    const ring = Math.sin(d * 1.15) * 0.5 + 0.5;
    return { c: mix3([136, 102, 62], [192, 154, 100], ring * 0.7 + n2 * 0.3), h: 0.5 + ring * 0.16, r: 0.80 };
  });

  fillTile(T.OAK_PLANKS, (x, y, px, py, n1, n2) => {
    const row = Math.floor(y / 16);
    const pyL = y % 16;
    const seam = pyL === 0 || (x + row * 21) % 64 === 0;
    if (seam) return { c: [84, 58, 32], h: 0.2, r: 0.88 };
    const plank = hash2i(row, 4, 71);
    const grain = Math.sin(x * 0.18 + plank * 10 + n2 * 0.6) * 0.5 + 0.5;
    const c = mix3([142, 102, 58], [192, 146, 90], plank * 0.5 + grain * 0.4 + n2 * 0.1);
    return { c, h: 0.64 + grain * 0.14, r: 0.68 };
  });

  fillTile(T.BIRCH_LOG_SIDE, (x, y, px, py, n1, n2) => {
    const mark = hash2i(Math.floor(x / 6), Math.floor(y / 4), 131);
    const isDark = mark > 0.84 && x % 14 > 2;
    const c = isDark ? [48, 46, 44] : mix3([214, 210, 200], [242, 238, 228], n2 * 0.6 + n1 * 0.4);
    return { c, h: isDark ? 0.25 : 0.68, r: 0.85 };
  });

  leavesTile(T.OAK_LEAVES, 0x264e1e, 0x42842e, 0x74b848);
  leavesTile(T.AUTUMN_LEAVES, 0x8a2812, 0xd4621a, 0xf2b42e);
  leavesTile(T.CHERRY_LEAVES, 0xc85884, 0xeb92b6, 0xffd6e6, 0xfff0f6);
  leavesTile(T.BIRCH_LEAVES, 0x426c22, 0x7ea838, 0xc4d452);
  leavesTile(T.SPRUCE_LEAVES, 0x1a3826, 0x2c563a, 0x4a7a52);

  function oreTile(idx, speckHex, emissiveSpeck = false) {
    const sp = rgb(speckHex);
    fillTile(idx, (x, y, px, py, n1, n2) => {
      const oreHit = n1 > 0.78 && x > 6 && x < 58 && y > 6 && y < 58;
      if (oreHit) {
        return {
          c: mix3(sp, [255, 255, 255], n2 * 0.35),
          h: 0.88,
          r: emissiveSpeck ? 0.16 : 0.35,
          m: emissiveSpeck ? 0.5 : 0.85,
          e: emissiveSpeck ? [sp[0] * 0.75, sp[1] * 0.85, sp[2] * 0.9] : null,
        };
      }
      const c = mix3([112, 115, 120], [148, 152, 156], n1 * 0.6 + n2 * 0.4);
      return { c, h: 0.45 + n1 * 0.25, r: 0.86 };
    });
  }
  oreTile(T.COAL_ORE, 0x1e2024, false);
  oreTile(T.IRON_ORE, 0xd8b292, false);
  oreTile(T.DIAMOND_ORE, 0x4ef0e8, true);
  oreTile(T.GOLD_ORE, 0xf2c848, false);

  fillTile(T.FARMLAND, (x, y, px, py, n1, n2) => {
    const furrow = Math.sin(y * 0.55) * 0.5 + 0.5;
    return { c: mix3([68, 44, 24], [116, 78, 46], furrow * 0.75 + n2 * 0.25), h: 0.2 + furrow * 0.65, r: 0.92 };
  });

  crossFloraTile(T.WHEAT, 'wheat');
  crossFloraTile(T.TALL_GRASS, 'grass');
  crossFloraTile(T.FLOWER_POPPY, 'poppy');
  crossFloraTile(T.FLOWER_DANDELION, 'dandelion');
  crossFloraTile(T.FLOWER_TULIP, 'tulip');

  fillTile(T.GLASS_CLEAR, (x, y) => {
    const edge = x < 3 || y < 3 || x > 60 || y > 60;
    const streak = Math.abs((x + y) - 42) < 4 || Math.abs((x + y) - 70) < 3;
    if (edge) return { c: [210, 228, 242], a: 215, h: 0.7, r: 0.14, m: 0.4, noBevel: true };
    if (streak) return { c: [240, 250, 255], a: 120, h: 0.5, r: 0.05, m: 0.2, noBevel: true };
    return { c: [170, 212, 238], a: 72, h: 0.5, r: 0.05, m: 0.15, noBevel: true };
  });

  fillTile(T.WATER, (x, y, px, py, n1) => ({ c: [46, 128, 178], a: 185, h: 0.5 + n1 * 0.1, r: 0.04, noBevel: true }));

  fillTile(T.SNOW, (x, y, px, py, n1, n2) => {
    const c = mix3([226, 234, 244], [250, 252, 255], n1 * 0.5 + n2 * 0.5);
    return { c, h: 0.52 + n2 * 0.15, r: 0.65 };
  });

  // ---- URBAN ROADS, SIDEWALKS, PARK ----
  fillTile(T.ASPHALT, (x, y, px, py, n1, n2) => {
    const grit = (n2 - 0.5) * 20;
    const puddle = Math.sin(x * 0.09 + 1.2) * Math.cos(y * 0.08 + 0.5) > 0.58;
    const c = mix3([46, 48, 54], [66, 68, 74], n1 * 0.6 + n2 * 0.4);
    return { c: [c[0] + grit - (puddle ? 10 : 0), c[1] + grit - (puddle ? 10 : 0), c[2] + grit - (puddle ? 6 : 0)], h: puddle ? 0.32 : 0.52 + n2 * 0.16, r: puddle ? 0.10 : 0.84 };
  });

  fillTile(T.ASPHALT_LINE, (x, y, px, py, n1, n2) => {
    const stripe = (x >= 26 && x <= 29) || (x >= 34 && x <= 37);
    if (stripe) return { c: mix3([224, 182, 46], [244, 206, 72], n2), h: 0.62, r: 0.52 };
    const c = mix3([46, 48, 54], [66, 68, 74], n1 * 0.5 + n2 * 0.5);
    return { c, h: 0.5, r: 0.82 };
  });

  fillTile(T.CROSSWALK, (x, y, px, py, n1, n2) => {
    const bar = (x % 16) >= 3 && (x % 16) <= 12 && y >= 8 && y <= 55;
    if (bar) return { c: mix3([216, 218, 220], [238, 240, 242], n2), h: 0.60, r: 0.55 };
    return { c: mix3([46, 48, 54], [66, 68, 74], n1 * 0.5 + n2 * 0.5), h: 0.5, r: 0.84 };
  });

  fillTile(T.SIDEWALK, (x, y, px, py, n1, n2) => {
    const seam = x % 32 === 0 || y % 32 === 0;
    if (seam) return { c: [120, 120, 118], h: 0.25, r: 0.92 };
    const c = mix3([168, 168, 164], [198, 196, 190], n1 * 0.4 + n2 * 0.6);
    return { c, h: 0.62 + (n2 - 0.5) * 0.1, r: 0.72, bevel: 1.2 };
  });

  fillTile(T.CURB_GRANITE, (x, y, px, py, n1, n2) => {
    const c = mix3([136, 134, 130], [176, 174, 168], n1 * 0.55 + n2 * 0.45);
    return { c, h: 0.7 + n2 * 0.1, r: 0.64, bevel: 2.2 };
  });

  fillTile(T.PARK_PATH, (x, y, px, py, n1, n2) => {
    const brick = Math.floor(y / 12);
    const bx = (x + (brick % 2) * 8) % 16;
    const by = y % 12;
    if (bx < 1 || by < 1) return { c: [96, 86, 78], h: 0.28, r: 0.9 };
    const c = mix3([142, 130, 118], [174, 162, 148], n1 * 0.5 + n2 * 0.5);
    return { c, h: 0.6 + n1 * 0.16, r: 0.80 };
  });

  fillTile(T.BASALT, (x, y, px, py, n1, n2) => {
    const c = mix3([30, 34, 40], [50, 56, 64], n1 * 0.5 + n2 * 0.5);
    return { c, h: 0.56, r: 0.22, m: 0.12 };
  });

  // ---- MANHATTAN MASONRY & ART DECO ----
  function masonryBrick(idx, aHex, bHex, mortarHex) {
    const a = rgb(aHex);
    const b = rgb(bHex);
    const m = rgb(mortarHex);
    fillTile(idx, (x, y, px, py, n1, n2) => {
      const row = Math.floor(y / 8);
      const bx = (x + (row % 2) * 8) % 16;
      const by = y % 8;
      if (bx === 0 || by === 0) return { c: m, h: 0.22, r: 0.94, bevel: 0.8 };
      const id = hash2i(Math.floor((x + (row % 2) * 8) / 16) + idx * 5, row, 41);
      const c = mix3(a, b, id * 0.72 + n2 * 0.28);
      return { c, h: 0.68 + id * 0.16, r: 0.80, bevel: 1.0 };
    });
  }
  masonryBrick(T.PREWAR_BRICK, 0x7e4232, 0xa85842, 0xc6baa8);
  masonryBrick(T.BROWNSTONE, 0x5c3e32, 0x7c5444, 0x463026);
  masonryBrick(T.BRICK_DARK, 0x442a24, 0x623c34, 0x78685c);

  fillTile(T.TERRACOTTA_CREAM, (x, y, px, py, n1, n2) => {
    const seam = y % 16 === 0 || x % 32 === 0;
    if (seam) return { c: [176, 162, 138], h: 0.34, r: 0.85 };
    return { c: mix3([214, 198, 168], [236, 222, 194], n1 * 0.45 + n2 * 0.55), h: 0.72, r: 0.68 };
  });

  fillTile(T.TERRACOTTA_OCHRE, (x, y, px, py, n1, n2) => {
    const seam = y % 16 === 0 || x % 32 === 0;
    if (seam) return { c: [148, 114, 72], h: 0.34, r: 0.85 };
    return { c: mix3([192, 150, 96], [218, 178, 118], n1 * 0.45 + n2 * 0.55), h: 0.72, r: 0.70 };
  });

  fillTile(T.LIMESTONE, (x, y, px, py, n1, n2) => {
    const seam = y % 16 === 0 || (x + Math.floor(y / 16) * 16) % 32 === 0;
    if (seam) return { c: [164, 156, 140], h: 0.32, r: 0.86 };
    return { c: mix3([206, 198, 180], [228, 220, 202], n1 * 0.4 + n2 * 0.6), h: 0.72 + (n2 - 0.5) * 0.08, r: 0.66, bevel: 1.8 };
  });

  fillTile(T.LIMESTONE_FLUTED, (x, y, px, py, n1, n2) => {
    const flute = Math.sin(x * Math.PI / 4) * 0.5 + 0.5;
    const c = mix3([182, 174, 156], [230, 222, 204], flute * 0.75 + n2 * 0.25);
    return { c, h: 0.38 + flute * 0.48, r: 0.60 };
  });

  fillTile(T.GRANITE_ARCH, (x, y, px, py, n1, n2) => {
    const seam = y % 16 === 0 || (x + Math.floor(y / 16) * 16) % 32 === 0;
    if (seam) return { c: [98, 92, 84], h: 0.26, r: 0.9 };
    const c = mix3([142, 134, 122], [176, 166, 150], n1 * 0.5 + n2 * 0.5);
    return { c, h: 0.74, r: 0.76, bevel: 2.0 };
  });

  fillTile(T.SOHO_CAST_IRON, (x, y, px, py, n1, n2) => {
    const col = x % 16 < 3 || y % 32 < 4;
    if (col) return { c: mix3([202, 196, 186], [224, 218, 208], n2), h: 0.85, r: 0.45, m: 0.35 };
    return { c: mix3([58, 66, 76], [88, 98, 112], n2), h: 0.30, r: 0.14, m: 0.4 };
  });

  // ---- SKYSCRAPER CURTAIN WALLS & HERO MATERIALS ----
  curtainWall(T.GLASS_CURTAIN_BLUE, 0x3b6fa0, 0x8ea4b8, 0.28, true);
  curtainWall(T.GLASS_CURTAIN_TEAL, 0x2d7b82, 0x98aeb2, 0.26, true);
  curtainWall(T.GLASS_CURTAIN_SLATE, 0x384658, 0x7a8494, 0.32, false);
  curtainWall(T.GLASS_CURTAIN_BRONZE, 0x5c4632, 0xa89274, 0.30, false);
  curtainWall(T.GLASS_CURTAIN_SILVER, 0x8ea4b8, 0xd4dfe8, 0.24, true);

  fillTile(T.GLASS_WTC, (x, y, px, py, n1, n2) => {
    const facet = ((x + y) % 32 < 16) ? 0.15 : -0.05;
    const isBand = y % 16 === 0 || x % 16 === 0;
    if (isBand) return { c: [192, 214, 232], h: 0.72, r: 0.18, m: 0.90, noBevel: true };
    const lit = hash2i(Math.floor(x / 16), Math.floor(y / 16), 999) < 0.22 && (y % 16) >= 4 && (y % 16) <= 11;
    let c = mix3([96, 152, 206], [194, 226, 250], clamp(0.32 + facet + (1 - y / TILE_PX) * 0.35 + (n2 - 0.5) * 0.08, 0, 1));
    const e = lit ? [210, 232, 255] : null;
    return { c, h: 0.48, r: 0.04, m: 0.72, e, noBevel: true };
  });

  fillTile(T.EMPIRE_FACADE, (x, y, px, py, n1, n2) => {
    const pier = (x % 16) < 4 || (x % 16) > 13;
    const spandrel = (y % 16) < 4;
    if (pier) return { c: mix3([198, 190, 174], [220, 212, 196], n2), h: 0.86, r: 0.64 };
    if (spandrel) return { c: [76, 82, 92], h: 0.54, r: 0.35, m: 0.65 };
    const lit = hash2i(Math.floor(x / 16), Math.floor(y / 16), 661) < 0.18;
    const c = lit ? [232, 198, 134] : [48, 60, 76];
    return { c, h: 0.30, r: 0.09, m: 0.42, e: lit ? [196, 162, 102] : null };
  });

  fillTile(T.CHRYSLER_STEEL, (x, y, px, py, n1, n2) => {
    const rib = Math.sin(x * 0.7) * 0.08 + Math.sin(y * 0.35) * 0.05;
    const c = mix3([196, 202, 212], [244, 248, 255], clamp(0.5 + rib + (n2 - 0.5) * 0.1, 0, 1));
    return { c, h: 0.66 + rib, r: 0.10, m: 0.96, bevel: 1.0 };
  });

  fillTile(T.CHRYSLER_WINDOW, (x, y) => {
    const tri = Math.abs(x - 32) < (64 - y) * 0.42 && y > 8 && y < 56;
    if (tri) return { c: [255, 246, 214], h: 0.25, r: 0.05, m: 0.2, e: [255, 232, 170] };
    return { c: [224, 230, 240], h: 0.78, r: 0.12, m: 0.95 };
  });

  // Grand Central hero materials
  fillTile(T.MARBLE_FLOOR, (x, y, px, py, n1, n2) => {
    const vein = Math.pow(Math.abs(Math.sin((x * 0.09 + y * 0.07) + Math.sin(x * 0.05) * 2.2)), 8);
    const seam = x % 32 === 0 || y % 32 === 0;
    if (seam) return { c: [176, 162, 138], h: 0.36, r: 0.35 };
    const c = mix3([224, 212, 188], [186, 168, 136], vein * 0.7 + n2 * 0.15);
    return { c, h: 0.65, r: 0.14, m: 0.04, bevel: 1.0 };
  });

  fillTile(T.MARBLE_WALL, (x, y, px, py, n1, n2) => {
    const seam = y % 16 === 0 || x % 32 === 0;
    if (seam) return { c: [164, 150, 128], h: 0.35, r: 0.45 };
    const c = mix3([214, 200, 172], [234, 222, 196], n1 * 0.4 + n2 * 0.3);
    return { c, h: 0.70, r: 0.28, bevel: 1.4 };
  });

  fillTile(T.MARBLE_CHECKER, (x, y, px, py, n1, n2) => {
    const even = ((Math.floor(x / 16) + Math.floor(y / 16)) % 2) === 0;
    const c = even ? mix3([228, 222, 208], [244, 238, 226], n2) : mix3([54, 58, 62], [78, 82, 86], n2);
    return { c, h: 0.65, r: 0.12 };
  });

  // Iconic Grand Central Celestial Teal Ceiling Vault with golden constellation arcs!
  fillTile(T.GC_VAULT_TEAL, (x, y, px, py, n1, n2) => {
    const bg = mix3([14, 78, 86], [26, 114, 118], n1 * 0.5 + n2 * 0.5);
    const arc = Math.abs(Math.sin(x * 0.095 + y * 0.06)) < 0.045 || Math.abs(y - 32 - Math.sin(x * 0.12) * 14) < 1.1;
    const star = hash2i(x, y, 777) > 0.986;
    if (star) return { c: [255, 224, 118], h: 0.7, r: 0.2, m: 0.8, e: [240, 200, 96], noBevel: true };
    if (arc) return { c: [212, 174, 78], h: 0.6, r: 0.28, m: 0.75, e: [105, 82, 34], noBevel: true };
    return { c: bg, h: 0.5, r: 0.55, noBevel: true };
  });

  fillTile(T.GC_CLOCK_FACE, (x, y) => {
    const dx = x - 32;
    const dy = y - 32;
    const d = Math.hypot(dx, dy);
    if (d > 27) return { c: [198, 156, 64], h: 0.85, r: 0.20, m: 0.94, e: [80, 60, 20] };
    const hand1 = Math.abs(dx * 0.8 - dy * 0.6) < 2.2 && d < 18 && dy < 4;
    const hand2 = Math.abs(dx * 0.3 + dy * 0.95) < 2.0 && d < 22 && dx > -2;
    const tick = Math.abs(d - 22) < 2.5 && (Math.abs(Math.sin(Math.atan2(dy, dx) * 6)) > 0.92);
    if (hand1 || hand2 || tick) return { c: [24, 22, 18], h: 0.6, r: 0.35 };
    return { c: [255, 240, 198], h: 0.5, r: 0.14, e: [255, 226, 162] };
  });

  fillTile(T.BRASS, (x, y, px, py, n1, n2) => {
    const brush = Math.sin(x * 0.9) * 8;
    const c = mix3([178, 136, 52], [234, 196, 98], n2 * 0.6 + n1 * 0.4);
    return { c: [c[0] + brush, c[1] + brush, c[2] + brush * 0.5], h: 0.68, r: 0.18, m: 0.94 };
  });

  fillTile(T.GOLD_TRIM, (x, y, px, py, n1, n2) => {
    const c = mix3([216, 174, 58], [255, 224, 114], n2 * 0.5 + n1 * 0.5);
    return { c, h: 0.72, r: 0.14, m: 0.96, e: [120, 92, 24] };
  });

  fillTile(T.COPPER_PATINA, (x, y, px, py, n1, n2) => {
    const seam = x % 16 === 0;
    const c = mix3([74, 146, 128], [116, 182, 162], n1 * 0.6 + n2 * 0.4);
    return { c: seam ? mix3(c, [42, 88, 76], 0.5) : c, h: seam ? 0.85 : 0.6, r: 0.46, m: 0.52 };
  });

  fillTile(T.STATUE_COPPER, (x, y, px, py, n1, n2) => {
    const c = mix3([82, 162, 142], [134, 206, 184], n1 * 0.5 + n2 * 0.5);
    return { c, h: 0.66, r: 0.42, m: 0.58 };
  });

  fillTile(T.ROOF_TAR, (x, y, px, py, n1, n2) => {
    const c = mix3([48, 50, 54], [74, 76, 82], n1 * 0.5 + n2 * 0.5);
    return { c, h: 0.48 + n2 * 0.18, r: 0.90 };
  });

  fillTile(T.STEEL_BEAM, (x, y, px, py, n1, n2) => {
    const rivet = (x % 16 === 4 || x % 16 === 12) && (y % 16 === 4 || y % 16 === 12);
    const flange = x < 6 || x > 57;
    const c = mix3([58, 64, 74], [94, 102, 114], flange ? 0.75 : n2 * 0.45);
    return { c: rivet ? [128, 134, 146] : c, h: rivet ? 0.95 : flange ? 0.82 : 0.42, r: 0.36, m: 0.88 };
  });

  // ---- APARTMENT & NEON TILES ----
  windowFacade(T.APT_WINDOW_RED, 0x8a4636, 0x56322a, 0x2c3c4e, 0.40, true, 4, 4);
  windowFacade(T.APT_WINDOW_BROWN, 0x624436, 0x422e24, 0x283644, 0.38, true, 4, 4);
  windowFacade(T.APT_WINDOW_CREAM, 0xc8bca2, 0x9c9078, 0x364a5c, 0.35, true, 4, 4);
  windowFacade(T.APT_WINDOW_DARK, 0x363a42, 0x24262c, 0x28384a, 0.42, true, 4, 4);

  fillTile(T.SHOP_FRONT, (x, y) => {
    if (y < 14) return { c: [28, 32, 38], h: 0.84, r: 0.42, e: x > 6 && x < 58 && y > 3 && y < 11 ? [255, 198, 110] : null };
    if (y < 18) return { c: [176, 54, 42], h: 0.9, r: 0.65 };
    const frame = x % 32 < 3 || y > 56;
    if (frame) return { c: [44, 42, 38], h: 0.78, r: 0.45, m: 0.5 };
    return { c: [255, 224, 168], h: 0.25, r: 0.08, m: 0.15, e: [232, 184, 112] };
  });

  function neonTile(idx, hex, stripe = true) {
    const col = rgb(hex);
    fillTile(idx, (x, y) => {
      const border = x < 3 || y < 3 || x > 60 || y > 60;
      if (border) return { c: [28, 30, 36], h: 0.82, r: 0.4, m: 0.6 };
      const bar = stripe && ((y % 12 < 3) || (x > 10 && x < 54 && y > 18 && y < 30 && x % 8 < 5));
      const c = bar ? mix3(col, [255, 255, 255], 0.55) : mix3(col, [20, 24, 34], 0.28);
      return { c, h: 0.55, r: 0.18, e: bar ? [255, 255, 255].map((v, i) => col[i] * 1.1 + v * 0.25) : col };
    });
  }
  neonTile(T.NEON_CYAN, 0x0cb8d4);
  neonTile(T.NEON_MAGENTA, 0xd41c8e);
  neonTile(T.NEON_GOLD, 0xd99a1e);
  neonTile(T.NEON_RED, 0xd42230);
  neonTile(T.NEON_BLUE, 0x2458d4);
  neonTile(T.NEON_WHITE, 0xcfd4de);

  fillTile(T.GLOWSTONE, (x, y, px, py, n1, n2) => {
    const v = hash2i(px, py, 505);
    const c = mix3([196, 146, 52], [255, 246, 198], v * 0.7 + n2 * 0.3);
    return { c, h: 0.4 + v * 0.45, r: 0.3, e: [c[0], c[1] * 0.92, c[2] * 0.78] };
  });

  fillTile(T.LANTERN, (x, y) => {
    const cage = x < 10 || x > 54 || y < 10 || y > 54;
    if (cage) return { c: [38, 40, 44], h: 0.85, r: 0.35, m: 0.9 };
    return { c: [255, 224, 142], h: 0.45, r: 0.15, e: [255, 206, 118] };
  });

  fillTile(T.TORCH, (x, y) => {
    if (y < 22) return { c: [255, 212, 92], h: 0.5, r: 0.2, e: [255, 192, 72] };
    return { c: [116, 80, 46], h: 0.65, r: 0.85 };
  });

  fillTile(T.SEA_LANTERN, (x, y, px, py, n1) => {
    const frame = x < 6 || y < 6 || x > 57 || y > 57;
    const c = frame ? [134, 178, 176] : mix3([178, 242, 238], [236, 255, 255], n1);
    return { c, h: frame ? 0.78 : 0.45, r: 0.18, e: frame ? [40, 90, 90] : [178, 242, 244] };
  });

  // ---- SUBWAY SYSTEM TILES ----
  function subwayTile(idx, stripeHex) {
    const st = stripeHex ? rgb(stripeHex) : null;
    fillTile(idx, (x, y, px, py, n1, n2) => {
      const isBand = st && y >= 18 && y <= 34;
      const row = Math.floor(y / 8);
      const bx = (x + (row % 2) * 8) % 16;
      const by = y % 8;
      if (bx === 0 || by === 0) return { c: [132, 134, 130], h: 0.28, r: 0.82, bevel: 0.5 };
      if (isBand) {
        const trim = y === 18 || y === 34;
        const c = trim ? [242, 244, 242] : mix3(st, [255, 255, 255], n2 * 0.12);
        return { c, h: 0.72, r: 0.16 };
      }
      const c = mix3([214, 212, 200], [236, 234, 224], n2 * 0.5 + n1 * 0.3);
      return { c, h: 0.70, r: 0.18 };
    });
  }
  subwayTile(T.SUBWAY_TILE, null);
  subwayTile(T.SUBWAY_TILE_GREEN, 0x00933c);
  subwayTile(T.SUBWAY_TILE_BLUE, 0x2850ad);
  subwayTile(T.SUBWAY_TILE_GRAY, 0x7b8186);

  fillTile(T.SUBWAY_CONCRETE, (x, y, px, py, n1, n2) => {
    const grime = clamp(y / TILE_PX, 0, 1) * 0.22;
    const c = mix3([84, 86, 88], [118, 120, 122], n1 * 0.5 + n2 * 0.5 - grime);
    return { c, h: 0.45 + n1 * 0.28, r: 0.88 };
  });

  fillTile(T.SUBWAY_CEIL, (x, y, px, py, n1, n2) => {
    const rib = x % 16 < 3;
    const c = rib ? [46, 48, 52] : mix3([66, 68, 72], [86, 88, 92], n2);
    return { c, h: rib ? 0.85 : 0.4, r: 0.85 };
  });

  fillTile(T.PLATFORM_EDGE, (x, y, px, py, n1, n2) => {
    if (y > 42) {
      const bump = (x % 8 >= 2 && x % 8 <= 5) && (y % 8 >= 2 && y % 8 <= 5);
      return { c: bump ? [252, 212, 32] : [218, 174, 18], h: bump ? 0.9 : 0.62, r: 0.48 };
    }
    const c = mix3([136, 134, 128], [158, 156, 150], n2 * 0.5 + n1 * 0.5);
    return { c, h: 0.58, r: 0.62 };
  });

  fillTile(T.RAIL_BED, (x, y, px, py, n1, n2) => {
    const tie = y % 16 >= 5 && y % 16 <= 10;
    if (tie) return { c: mix3([68, 48, 32], [94, 68, 46], n2), h: 0.72, r: 0.9 };
    const c = mix3([58, 54, 52], [98, 94, 90], n1 * 0.6 + n2 * 0.4);
    return { c, h: 0.35 + n1 * 0.3, r: 0.94 };
  });

  fillTile(T.RAIL_TRACK, (x, y, px, py, n1, n2) => {
    const rail = (x >= 10 && x <= 14) || (x >= 49 && x <= 53);
    const thirdRail = x >= 58 && x <= 61;
    const tie = y % 16 >= 4 && y % 16 <= 11;
    if (rail) return { c: [188, 194, 206], h: 0.95, r: 0.22, m: 0.94 };
    if (thirdRail) return { c: [198, 158, 54], h: 0.85, r: 0.42, m: 0.75 };
    if (tie) return { c: [76, 54, 36], h: 0.66, r: 0.9 };
    return { c: mix3([52, 48, 46], [88, 84, 80], n1 * 0.7 + n2 * 0.3), h: 0.25, r: 0.95 };
  });

  fillTile(T.SUBWAY_LIGHT, (x, y) => {
    const tube = y > 16 && y < 48 && x > 4 && x < 60;
    if (tube) return { c: [255, 248, 228], h: 0.4, r: 0.1, e: [255, 244, 212] };
    return { c: [64, 66, 72], h: 0.8, r: 0.45, m: 0.7 };
  });

  function signalTile(idx, hex) {
    const col = rgb(hex);
    fillTile(idx, (x, y) => {
      const d = Math.hypot(x - 32, y - 32);
      if (d < 18) return { c: col, h: 0.5, r: 0.12, e: col };
      return { c: [26, 28, 32], h: 0.85, r: 0.45, m: 0.7 };
    });
  }
  signalTile(T.SIGNAL_GREEN, 0x22ff78);
  signalTile(T.SIGNAL_RED, 0xff2838);
  signalTile(T.SIGNAL_AMBER, 0xffba24);

  fillTile(T.SUBWAY_MAP, (x, y) => {
    const border = x < 4 || y < 4 || x > 59 || y > 59;
    if (border) return { c: [28, 32, 38], h: 0.85, r: 0.4 };
    const green = Math.abs(x - 42) < 3;
    const blue = Math.abs(x - 22) < 3;
    const gray = Math.abs(y - 30) < 3 && x >= 22 && x <= 42;
    if (green) return { c: [0, 160, 68], h: 0.55, r: 0.3, e: [0, 90, 38] };
    if (blue) return { c: [42, 96, 210], h: 0.55, r: 0.3, e: [22, 50, 120] };
    if (gray) return { c: [120, 128, 134], h: 0.55, r: 0.3, e: [60, 66, 70] };
    return { c: [232, 232, 224], h: 0.5, r: 0.35 };
  });

  fillTile(T.TURNSTILE, (x, y) => {
    const arm = y > 24 && y < 38;
    return { c: arm ? [188, 194, 200] : [132, 136, 142], h: 0.76, r: 0.24, m: 0.9 };
  });

  fillTile(T.GC_DEPARTURE, (x, y, px, py) => {
    if (x < 4 || y < 4 || x > 59 || y > 59) return { c: [168, 132, 56], h: 0.85, r: 0.28, m: 0.88 };
    const line = (y % 10) >= 3 && (y % 10) <= 6;
    const char = line && (x % 5 >= 1 && x % 5 <= 3) && hash2i(px, py, 912) > 0.25;
    if (char) return { c: [255, 214, 102], h: 0.5, r: 0.2, e: [238, 186, 62] };
    return { c: [18, 20, 24], h: 0.45, r: 0.35 };
  });

  fillTile(T.GC_ARCH_WINDOW, (x, y) => {
    const mullion = (x % 16) < 3 || (y % 16) < 3;
    if (mullion) return { c: [42, 36, 28], a: 255, h: 0.86, r: 0.32, m: 0.88, noBevel: true };
    return { c: [255, 228, 174], a: 145, h: 0.45, r: 0.08, e: [215, 176, 108], noBevel: true };
  });

  // ---- BRIDGES, PROPS & MISC ----
  fillTile(T.BRIDGE_CABLE, (x, y, px, py, n2) => ({ c: mix3([158, 154, 146], [192, 188, 180], n2), h: 0.72, r: 0.4, m: 0.72 }));
  fillTile(T.BRIDGE_BLUE, (x, y, px, py, n1, n2) => {
    const rivet = x % 16 === 2 && y % 16 === 2;
    return { c: rivet ? [134, 178, 224] : mix3([74, 122, 172], [108, 156, 206], n2 * 0.5 + n1 * 0.5), h: rivet ? 0.9 : 0.68, r: 0.36, m: 0.76 };
  });
  fillTile(T.WOOD_DARK, (x, y, px, py, n1, n2) => {
    const grain = Math.sin(x * 0.3 + n2) * 0.5 + 0.5;
    return { c: mix3([68, 44, 28], [102, 68, 44], grain * 0.7 + n1 * 0.3), h: 0.6, r: 0.78 };
  });
  fillTile(T.QUARTZ, (x, y, px, py, n1, n2) => ({ c: mix3([226, 222, 214], [248, 246, 240], n2), h: 0.68, r: 0.25 }));
  fillTile(T.OBS_DARK, (x, y, px, py, n1, n2) => ({ c: mix3([20, 18, 28], [44, 38, 56], n1 * 0.7 + n2 * 0.3), h: 0.65, r: 0.16, m: 0.2 }));
  fillTile(T.CAMPFIRE, (x, y) => ({ c: [255, 168, 42], h: 0.5, r: 0.2, e: [255, 148, 32] }));
  fillTile(T.WATER_TOWER, (x, y, px, py, n1, n2) => {
    const hoop = y === 18 || y === 42 || y === 56;
    if (hoop) return { c: [48, 46, 44], h: 0.85, r: 0.5, m: 0.8 };
    const stave = x % 8 === 0;
    return { c: stave ? [88, 60, 40] : mix3([136, 94, 60], [166, 118, 78], n2), h: stave ? 0.3 : 0.68, r: 0.88 };
  });

  fillTile(T.WINDOW_OFFICE_LIT, (x, y) => {
    const frame = x < 4 || y < 4 || x > 59 || y > 59;
    if (frame) return { c: [64, 72, 82], h: 0.8, r: 0.35, m: 0.7 };
    return { c: [255, 242, 206], h: 0.35, r: 0.08, e: [255, 232, 178] };
  });
  fillTile(T.WINDOW_WARM_LIT, (x, y) => {
    const frame = x < 4 || y < 4 || x > 59 || y > 59;
    if (frame) return { c: [72, 56, 42], h: 0.8, r: 0.4 };
    return { c: [255, 212, 134], h: 0.35, r: 0.1, e: [255, 198, 108] };
  });
  fillTile(T.PARK_BENCH, (x, y) => ({ c: y % 12 < 3 ? [46, 48, 52] : [126, 86, 48], h: 0.7, r: 0.76 }));
  fillTile(T.WHITE_ARCH, (x, y, px, py, n1, n2) => ({ c: mix3([224, 218, 206], [244, 240, 230], n2 * 0.6 + n1 * 0.4), h: 0.74, r: 0.48, bevel: 1.8 }));
  fillTile(T.SUBWAY_GRATE, (x, y) => {
    const bar = x % 8 < 3 || y % 16 < 2;
    return bar ? { c: [64, 68, 74], a: 255, h: 0.82, r: 0.45, m: 0.85, noBevel: true } : { c: [10, 12, 14], a: 40, noBevel: true };
  });
  fillTile(T.TICKET_BOOTH, (x, y) => ({ c: y < 22 ? [246, 224, 170] : [124, 88, 46], h: 0.68, r: 0.35, e: y < 22 ? [190, 154, 86] : null }));
  fillTile(T.ROOF_GREEN_GARDEN, (x, y, px, py, n1, n2) => ({ c: mix3([62, 118, 46], [104, 162, 60], n1 * 0.6 + n2 * 0.4), h: 0.56, r: 0.84 }));
  fillTile(T.FLAG_RED, (x, y) => ({ c: [204, 38, 42], h: 0.6, r: 0.72 }));

  // Generate tangent-space normal map from heightField using Sobel gradient (wrapped safely within each tile!)
  const normal = makeBuf(W, H);
  const strength = 2.6;
  for (let ty = 0; ty < ATLAS_ROWS; ty++) {
    for (let tx = 0; tx < ATLAS_COLS; tx++) {
      for (let ly = 0; ly < TILE_PX; ly++) {
        for (let lx = 0; lx < TILE_PX; lx++) {
          const xL = tx * TILE_PX + Math.max(0, lx - 1);
          const xR = tx * TILE_PX + Math.min(TILE_PX - 1, lx + 1);
          const yU = ty * TILE_PX + Math.max(0, ly - 1);
          const yD = ty * TILE_PX + Math.min(TILE_PX - 1, ly + 1);
          const dx = (heightField[ty * TILE_PX * W + ly * W + xR] - heightField[ty * TILE_PX * W + ly * W + xL]) * strength;
          const dy = (heightField[yD * W + tx * TILE_PX + lx] - heightField[yU * W + tx * TILE_PX + lx]) * strength;
          let nx = -dx;
          let ny = dy;
          let nz = 1.0;
          const inv = 1 / Math.hypot(nx, ny, nz);
          nx *= inv; ny *= inv; nz *= inv;
          const i = ((ty * TILE_PX + ly) * W + (tx * TILE_PX + lx)) * 4;
          normal[i] = Math.round((nx * 0.5 + 0.5) * 255);
          normal[i + 1] = Math.round((ny * 0.5 + 0.5) * 255);
          normal[i + 2] = Math.round((nz * 0.5 + 0.5) * 255);
          normal[i + 3] = 255;
        }
      }
    }
  }

  function makeTex(buf, isSRGB = false) {
    const tex = new THREE.DataTexture(buf, W, H, THREE.RGBAFormat);
    tex.flipY = false; // IMPORTANT: top-left tile 0 = UV (0,0)
    tex.colorSpace = isSRGB ? THREE.SRGBColorSpace : THREE.NoColorSpace;
    tex.magFilter = THREE.LinearFilter;
    tex.minFilter = THREE.LinearMipmapLinearFilter;
    tex.generateMipmaps = true;
    tex.wrapS = THREE.ClampToEdgeWrapping;
    tex.wrapT = THREE.ClampToEdgeWrapping;
    tex.anisotropy = 8;
    tex.needsUpdate = true;
    return tex;
  }

  return {
    albedoMap: makeTex(albedo, true),
    normalMap: makeTex(normal, false),
    ormMap: makeTex(orm, false),
    emissiveMap: makeTex(emissive, true),
    width: W,
    height: H,
  };
}
