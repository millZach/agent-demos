// bg.js — night chip-fab city: sky, parallax layers, racks, floor, signs, arena stage.
(function (G) {
  'use strict';
  const hex = G.hex;
  const BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]];
  G.BAYER = BAYER;

  function Raster(w, h) {
    this.w = w; this.h = h; this.c = G.makeCanvas(w, h); this.ctx = this.c.getContext('2d');
    this.img = this.ctx.createImageData(w, h); this.d = this.img.data;
  }
  Raster.prototype.px = function (x, y, col) {
    x |= 0; y |= 0; if (x < 0 || y < 0 || x >= this.w || y >= this.h) return;
    const i = (y * this.w + x) * 4; this.d[i] = col[0]; this.d[i + 1] = col[1]; this.d[i + 2] = col[2]; this.d[i + 3] = 255;
  };
  Raster.prototype.get = function (x, y) { const i = (y * this.w + x) * 4; return this.d[i + 3]; };
  Raster.prototype.rect = function (x, y, w, h, col) { for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) this.px(x + i, y + j, col); };
  Raster.prototype.dither = function (x, y, w, h, colA, colB, amt) { // amt 0..1 of colB
    for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) {
      const X = x + i, Y = y + j; this.px(X, Y, (BAYER[Y & 3][X & 3] + 0.5) / 16 < amt ? colB : colA);
    }
  };
  Raster.prototype.done = function () { this.ctx.putImageData(this.img, 0, 0); return this.c; };
  G.Raster = Raster;

  const C = {
    sky: ['#06071a', '#0a0c24', '#10122f', '#16163c', '#1e1a49', '#2a1f57', '#3a2462', '#4f2a6a'].map(hex),
    far: hex('#2c2358'), farHi: hex('#3a2f6c'), farWin: hex('#463a80'), warm: hex('#e9bd6c'), warm2: hex('#a0789a'),
    mid: hex('#1c1940'), midHi: hex('#2e2a62'), midLo: hex('#141232'), lav: hex('#9a7cff'), lav2: hex('#5e4cc0'),
    near: hex('#100f2a'), nearHi: hex('#1d1c46'), nearLo: hex('#0a0a1e'),
    cat: hex('#090a1e'), catHi: hex('#10122c'), catLight: hex('#8a6a3a'),
    red: hex('#ff3b4f'),
  };

  function buildSky(noMoon) {
    const r = new Raster(360, 450), n = C.sky.length;
    for (let y = 0; y < 450; y++) {
      const u = Math.min(1, y / 400) * (n - 1), i = Math.floor(u), f = u - i;
      for (let x = 0; x < 360; x++) {
        const c = (BAYER[y & 3][x & 3] + 0.5) / 16 < f ? C.sky[Math.min(n - 1, i + 1)] : C.sky[i];
        r.px(x, y, c);
      }
    }
    const rng = new G.RNG(7);
    for (let k = 0; k < 90; k++) {
      const x = rng.int(0, 359), y = rng.int(0, 230), b = rng.next();
      const col = hex(b > 0.85 ? '#ffffff' : b > 0.5 ? '#9fa8e8' : '#5a5f9e');
      r.px(x, y, col);
      if (b > 0.93) { const c2 = hex('#7f88d0'); r.px(x - 1, y, c2); r.px(x + 1, y, c2); r.px(x, y - 1, c2); r.px(x, y + 1, c2); }
    }
    // moon
    if (!noMoon) {
    const mx = 58, my = 112, mr = 21;
    for (let y = -mr - 1; y <= mr + 1; y++) for (let x = -mr - 1; x <= mr + 1; x++) {
      const d = Math.sqrt((x + 0.5) ** 2 + (y + 0.5) ** 2);
      if (d <= mr) {
        const shade = ((x + 0.5) * -0.6 + (y + 0.5) * -0.5) / mr; // lit from top-left
        let col = shade > 0.35 ? '#f4f0ff' : shade > -0.1 ? '#d9d2f2' : shade > -0.45 ? '#b3a8d8' : '#8a7fb8';
        r.px(mx + x, my + y, hex(col));
      } else if (d <= mr + 3 && (BAYER[(my + y) & 3][(mx + x) & 3] < 5 - (d - mr) * 1.5)) r.px(mx + x, my + y, hex('#3a3170'));
    }
    for (const [cx, cy, cr] of [[-6, -4, 4], [7, 5, 3], [-2, 9, 2.5], [9, -8, 2]]) {
      for (let y = -cr; y <= cr; y++) for (let x = -cr; x <= cr; x++) if (x * x + y * y <= cr * cr) r.px(mx + cx + x, my + cy + y, hex(y < 0 && x < 0 ? '#a69bd0' : '#c4bbe6'));
    }
    }
    return r.done();
  }

  function buildFar(width) { // distant skyline, factor 0.12
    const H = 450, r = new Raster(width, H), rng = new G.RNG(11);
    let x = 0;
    while (x < width) {
      const w = rng.int(14, 38), h = rng.int(60, 150), top = 396 - h;
      r.rect(x, top, w, H - top, C.far);
      r.rect(x, top, w, 1, C.farHi);
      for (let wy = top + 4; wy < 380; wy += 5) for (let wx = x + 2; wx < x + w - 2; wx += 4) {
        const v = rng.next();
        if (v < 0.05) r.rect(wx, wy, 2, 2, C.warm2); else if (v < 0.22) r.rect(wx, wy, 2, 2, C.farWin);
      }
      if (rng.next() < 0.35) { const ax = x + (w >> 1); r.rect(ax, top - 10, 1, 10, C.farHi); r.rect(ax - 1, top - 11, 3, 2, C.red); }
      x += w + rng.int(-4, 2);
    }
    return r.done();
  }

  function coolingTower(r, cx, base, h, w) {
    for (let y = 0; y < h; y++) {
      const u = y / h; // 0 bottom .. 1 top
      const hw = Math.round(w * (0.55 + 0.45 * Math.pow((u - 0.68) / 0.68, 2)) * (u > 0.68 ? 0.82 + 0.18 * (1 - (u - 0.68) / 0.32) : 1));
      const Y = base - y;
      for (let x = -hw; x <= hw; x++) {
        const s = x / hw;
        let col = s < -0.55 ? C.midHi : s < 0.25 ? C.mid : C.midLo;
        if (s > -0.55 && s < -0.35 && (BAYER[Y & 3][(cx + x) & 3] < 8)) col = C.midHi;
        r.px(cx + x, Y, col);
      }
      if (y === h - 1) for (let x = -hw; x <= hw; x++) r.px(cx + x, Y, hex('#3a3e88'));
    }
    // ring bands
    for (const fy of [0.18, 0.2]) for (let x = -w; x <= w; x++) if (r.get(cx + x, base - Math.round(h * fy)) && (x & 1)) r.px(cx + x, base - Math.round(h * fy), C.midLo);
    // aviation light
    r.rect(cx - 1, base - h - 1, 2, 2, C.red);
  }

  function buildMid(width, towers) { // fab towers + cooling towers, factor 0.3
    const H = 450, r = new Raster(width, H), rng = new G.RNG(23);
    let x = 10;
    while (x < width) {
      const kind = rng.next();
      if (kind < 0.33) {
        const w = rng.int(26, 34), h = rng.int(120, 170);
        coolingTower(r, x + w, 396, h, w);
        towers.push({ x: x + w, y: 396 - h, w: w });
        x += w * 2 + rng.int(6, 20);
      } else {
        const w = rng.int(40, 70), h = rng.int(90, 180), top = 396 - h;
        r.rect(x, top, w, H - top, C.mid);
        r.rect(x, top, 2, H - top, C.midHi);
        r.rect(x + w - 3, top, 3, H - top, C.midLo);
        r.rect(x, top, w, 2, C.midHi);
        // cleanroom glass bands (lavender) with mullions
        for (let by = top + 10; by < 370; by += rng.int(14, 22)) {
          const lit = rng.next() < 0.7;
          for (let bx = x + 4; bx < x + w - 5; bx++) {
            const c = !lit ? C.midLo : ((bx - x) % 6 === 0 ? C.lav2 : C.lav);
            r.px(bx, by, c); r.px(bx, by + 1, lit ? C.lav2 : C.midLo);
          }
        }
        // rooftop stacks
        if (rng.next() < 0.6) { const sx = x + rng.int(6, w - 12); r.rect(sx, top - 16, 6, 16, C.mid); r.rect(sx, top - 16, 1, 16, C.midHi); r.rect(sx, top - 17, 6, 1, C.midHi); }
        x += w + rng.int(4, 16);
      }
    }
    return r.done();
  }

  // near layer with neon. factor 0.55. palette by region: google-ish in drone stretch, green near arena
  function buildNear(width, arenaStart) {
    const H = 450, r = new Raster(width, H), rng = new G.RNG(31);
    const GOO = ['#4285f4', '#ea4335', '#fbbc05', '#34a853'].map(hex), NV = hex('#76b900'), NV2 = hex('#3f6a00');
    let x = 0, k = 0;
    while (x < width) {
      const w = rng.int(50, 90), h = rng.int(70, 120), top = 396 - h;
      r.rect(x, top, w, H - top, C.near);
      r.rect(x, top, w, 2, C.nearHi); r.rect(x, top, 2, H - top, C.nearHi); r.rect(x + w - 2, top, 2, H - top, C.nearLo);
      // windows grid
      for (let wy = top + 8; wy < 380; wy += 9) for (let wx = x + 6; wx < x + w - 8; wx += 8) {
        const v = rng.next();
        if (v < 0.06) r.rect(wx, wy, 4, 3, C.warm); else if (v < 0.22) r.rect(wx, wy, 4, 3, hex('#1f2252'));
      }
      // neon strip / sign
      const inArena = x > arenaStart - 40;
      if (rng.next() < 0.8) {
        const sy = top + rng.int(10, 30), sw = w - 16;
        if (inArena) {
          for (let i = 0; i < sw; i++) { r.px(x + 8 + i, sy, NV); r.px(x + 8 + i, sy + 1, NV2); }
        } else {
          for (let i = 0; i < sw; i++) { const c = GOO[Math.floor(i / Math.max(1, sw / 4)) % 4]; r.px(x + 8 + i, sy, c); r.px(x + 8 + i, sy + 1, c.map(v => v * 0.45)); }
        }
      }
      x += w + rng.int(10, 30); k++;
    }
    return r.done();
  }

  function buildCatwalk(width) { // girders + pipes, factor 0.8
    const H = 450, r = new Raster(width, H);
    const y0 = 262;
    // pipes
    for (const [py, ph, col, hi] of [[336, 6, '#141634', '#2b2f66'], [346, 4, '#181a3c', '#30357a']]) {
      for (let x = 0; x < width; x++) { r.rect(x, py, 1, ph, hex(col)); r.px(x, py, hex(hi)); }
      for (let x = 20; x < width; x += 96) { r.rect(x, py - 1, 4, ph + 2, hex('#2b2f66')); }
    }
    // catwalk deck with truss
    for (let x = 0; x < width; x++) { r.px(x, y0, C.catHi); r.px(x, y0 + 1, C.cat); r.px(x, y0 + 2, C.cat); r.px(x, y0 + 12, C.cat); r.px(x, y0 + 13, C.catHi); }
    for (let x = 0; x < width; x += 16) {
      for (let i = 0; i < 10; i++) { r.px(x + i * 1.6, y0 + 3 + i, C.cat); r.px(x + 16 - i * 1.6, y0 + 3 + i, C.cat); }
      r.rect(x, y0, 1, 14, C.cat);
    }
    // railing
    for (let x = 0; x < width; x++) r.px(x, y0 - 10, C.cat);
    for (let x = 0; x < width; x += 8) r.rect(x, y0 - 10, 1, 10, C.cat);
    // support columns
    for (let x = 60; x < width; x += 180) { r.rect(x, y0 + 14, 6, 420 - y0 - 14, C.cat); r.rect(x, y0 + 14, 1, 420 - y0 - 14, C.catHi); }
    // lamps
    for (let x = 30; x < width; x += 90) { r.rect(x, y0 - 13, 3, 2, C.catLight); }
    return r.done();
  }

  // server rack canvas (w x h). Front faces the viewer.
  function buildRack(w, h, seed) {
    const r = new Raster(w, h), rng = new G.RNG(seed);
    const steel = hex('#1c2036'), steelHi = hex('#3a4170'), steelTop = hex('#6870a8'), steelLo = hex('#0d0f1c'), bez = hex('#121526'), vent = hex('#262b48');
    r.rect(0, 0, w, h, steel);
    r.rect(0, 0, w, 1, steelTop); r.rect(0, 1, w, 1, steelHi); r.rect(0, 0, 1, h, steelHi); r.rect(w - 1, 0, 1, h, steelLo); r.rect(0, h - 2, w, 2, steelLo);
    r.rect(1, 2, w - 2, 1, steelLo);
    const leds = [];
    for (let y = 5; y < h - 6; y += 8) {
      r.rect(3, y, w - 6, 6, bez);
      r.rect(3, y, w - 6, 1, vent);
      // vent slots
      for (let x = 6; x < w - 14; x += 3) r.rect(x, y + 2, 2, 3, vent);
      const n = 2 + (rng.next() < 0.5 ? 1 : 0);
      for (let i = 0; i < n; i++) leds.push({ x: w - 10 + i * 3, y: y + 2, ph: rng.int(0, 99), col: rng.pick(['g', 'g', 'b', 'a']) });
    }
    return { c: r.done(), leds: leds };
  }

  // floor: drawn from GROUND-6. A deck surface band (feet stand mid-band), then a lit front face.
  function buildFloorTile(green) {
    const W = 32, H = 50, r = new Raster(W, H);
    const lip = hex('#9aa2e0'), top0 = hex('#3a4174'), top1 = hex('#2c3260'), top2 = hex('#232850'), seam = hex('#171a38');
    // deck surface (rows 0..11): perspective plates, lighter at the back edge
    for (let y = 0; y < 12; y++) for (let x = 0; x < W; x++) {
      let c = y < 3 ? top0 : y < 8 ? top1 : top2;
      if (y === 5 || y === 10) c = seam;
      if ((x === 0 || x === 16) && y > 0) c = seam;
      r.px(x, y, c);
    }
    for (let x = 0; x < W; x += 2) r.px(x, 1, hex('#4a5290'));
    // front lip
    for (let x = 0; x < W; x++) { r.px(x, 12, lip); r.px(x, 13, hex('#5a62a0')); }
    // front face: hazard stripe band, then vents with a glow
    for (let y = 14; y < 20; y++) for (let x = 0; x < W; x++) r.px(x, y, ((x + y) % 8) < 4 ? hex('#c89a1a') : hex('#1a1622'));
    for (let x = 0; x < W; x++) r.px(x, 20, hex('#0c0d1c'));
    for (let y = 21; y < H; y++) for (let x = 0; x < W; x++) r.px(x, y, hex(y < 23 ? '#262b52' : '#181b38'));
    // vent with glowing slats
    const gl = green ? ['#76b900', '#3f6a00'] : ['#2fd0ff', '#14708c'];
    r.rect(4, 26, 24, 12, hex('#0a0b18'));
    for (let y = 28; y < 37; y += 3) { r.rect(5, y, 22, 1, hex(gl[0])); r.rect(5, y + 1, 22, 1, hex(gl[1])); }
    r.px(2, 24, hex('#6a72b0')); r.px(29, 24, hex('#6a72b0')); r.px(2, 44, hex('#6a72b0')); r.px(29, 44, hex('#6a72b0'));
    r.rect(0, 47, W, 3, hex('#0c0d1e'));
    return r.done();
  }

  // billboards
  function buildSign(kind) {
    const W = kind === 'gemini' ? 200 : 170, H = kind === 'gemini' ? 64 : 62;
    const c = G.makeCanvas(W, H + 240), ctx = c.getContext("2d");
    const r = new Raster(W, H + 240);
    const GOO = ['#4285f4', '#ea4335', '#fbbc05', '#34a853'].map(hex);
    // poles
    for (const px of [24, W - 30]) { r.rect(px, H, 6, 240, hex("#141632")); r.rect(px, H, 1, 240, hex("#2a2f62")); }
    // frame
    r.rect(0, 0, W, H, hex('#0b0c1c'));
    for (let x = 0; x < W; x++) for (const y of [0, 1, H - 2, H - 1]) r.px(x, y, kind === 'gemini' ? GOO[Math.floor(x / (W / 4))] : hex(x % 8 < 4 ? '#ffd23a' : '#1a1a1a'));
    for (let y = 0; y < H; y++) for (const x of [0, 1, W - 2, W - 1]) r.px(x, y, kind === 'gemini' ? GOO[Math.floor(y / (H / 4)) % 4] : hex(y % 8 < 4 ? '#ffd23a' : '#1a1a1a'));
    r.rect(3, 3, W - 6, H - 6, hex('#141836'));
    for (let y = 3; y < H - 3; y += 2) for (let x = 3; x < W - 3; x++) r.px(x, y, hex('#11142e'));
    ctx.drawImage(r.done(), 0, 0);
    if (kind === 'gemini') {
      G.drawText(ctx, 'GEMINI 4 CARBON', W / 2, 9, { font: 'b', fill: ['#ffffff', '#d6e4ff', '#8fb4ff'], outline: '#0b0c1c', shadow: '#1d3a8a' }, 'c');
      G.drawText(ctx, '$2 / $10', W / 2, 30, { font: 'b', fill: ['#fff6c8', '#fbbc05'], outline: '#0b0c1c' }, 'c');
      G.drawText(ctx, 'PER MILLION TOKENS', W / 2, 50, { font: 's', fill: ['#c9d6ff'], outline: '#0b0c1c' }, 'c');
    } else {
      G.drawText(ctx, 'PRICE DOUBLES', W / 2, 10, { font: 'b', fill: ['#ffffff', '#ffd0c8', '#ff6a50'], outline: '#0b0c1c', shadow: '#5a0a10' }, 'c');
      G.drawText(ctx, 'NOV 30', W / 2, 33, { font: 'b', fill: ['#fff6c8', '#ffd23a', '#ff9a1a'], outline: '#0b0c1c', shadow: '#5a2a00' }, 'c');
    }
    return c;
  }

  // keynote stage for the arena: LED wall + truss, Nvidia-ish green
  function buildStage() {
    const W = 360, H = G.LEVEL.GROUND, r = new Raster(W, H);
    const tr = hex('#2a2e48'), trHi = hex('#5a628e'), trLo = hex('#141626');
    const sx0 = 96, sx1 = 352, sy0 = 136, sy1 = 388;
    // truss pillars
    for (const px of [sx0 - 14, sx1 + 2]) {
      r.rect(px, sy0 - 20, 10, H - sy0 + 20, trLo);
      for (let y = sy0 - 20; y < H; y++) { r.px(px, y, trHi); r.px(px + 9, y, tr); if ((y % 10) < 9) { r.px(px + 1 + ((y % 10) * 8 / 9 | 0), y, tr); r.px(px + 8 - ((y % 10) * 8 / 9 | 0), y, tr); } }
    }
    // top truss
    for (let x = sx0 - 14; x < sx1 + 12; x++) { r.px(x, sy0 - 20, trHi); r.px(x, sy0 - 11, tr); for (let y = sy0 - 19; y < sy0 - 11; y++) if (((x + y) % 9) === 0 || ((x - y) % 9) === 0) r.px(x, y, tr); }
    // LED wall: green gradient with grid + chip-die motif
    for (let y = sy0; y < sy1; y++) for (let x = sx0; x < sx1; x++) {
      const u = (y - sy0) / (sy1 - sy0), vx = Math.abs((x - (sx0 + sx1) / 2) / ((sx1 - sx0) / 2));
      const glow = (1 - u * 0.75) * (1 - vx * 0.5);
      const pal = ['#071405', '#0b2208', '#12360a', '#1c4f0c', '#2a6a0e', '#3d8a10'];
      let lvl = glow * (pal.length - 0.01) + ((BAYER[y & 3][x & 3] + 0.5) / 16 - 0.5);
      lvl = Math.max(0, Math.min(pal.length - 1, Math.floor(lvl)));
      let col = pal[lvl];
      if ((x - sx0) % 16 === 0 || (y - sy0) % 16 === 0) col = pal[Math.max(0, lvl - 1)];
      r.px(x, y, hex(col));
    }
    // die pattern: concentric squares in centre of the wall
    const cx = (sx0 + sx1) >> 1, cy = 214;
    for (const s of [30, 46, 62]) for (let i = -s; i <= s; i++) {
      if ((i & 3) !== 0) { r.px(cx + i, cy - s, hex('#4fa012')); r.px(cx + i, cy + s, hex('#2f6e0c')); r.px(cx - s, cy + i, hex('#4fa012')); r.px(cx + s, cy + i, hex('#2f6e0c')); }
    }
    for (let i = -16; i <= 16; i += 4) for (let j = -16; j <= 16; j += 4) r.rect(cx + i - 1, cy + j - 1, 3, 3, hex(((i + j) / 4) & 1 ? '#76b900' : '#5a9a08'));
    // frame
    for (let x = sx0 - 2; x < sx1 + 2; x++) { r.px(x, sy0 - 2, trHi); r.px(x, sy0 - 1, trLo); r.px(x, sy1, trLo); r.px(x, sy1 + 1, tr); }
    // stage riser
    r.rect(60, 388, 300, H - 388, hex('#121424'));
    for (let x = 60; x < 360; x++) { r.px(x, 388, hex('#76b900')); r.px(x, 389, hex('#3f6a00')); }
    for (let x = 64; x < 360; x += 12) r.rect(x, 396, 6, 2, hex('#1e2340'));
    return r.done();
  }

  // looming silhouette for the intro (big leather jacket figure), drawn at native res
  // looming silhouette for the intro: the boss sprite, EPX-upscaled 2x into a dark silhouette with green rim light
  function buildLoom() {
    const src = G.jensenPix('idle0'), M = G.BOSS_MAT, w = src.w, h = src.h;
    let cls = [];
    for (let y = 0; y < h; y++) { const row = []; for (let x = 0; x < w; x++) {
      const m = src.m[y * w + x];
      const t = src.t[y * w + x];
      row.push(m < 0 ? 0 : m === M.TEETH ? 2 : (m >= M.HA && m <= M.HBASE) ? (t >= 4 ? 6 : 3) : m === M.EYEW ? 4 : m === M.MOUTH ? 5 : m === M.COLL ? 8 : ((m === M.JKT || m === M.JKTA) && t >= 3) ? 7 : 1);
    } cls.push(row); }
    const epx = (rows) => {
      const H = rows.length, W = rows[0].length, out = [];
      for (let y = 0; y < H * 2; y++) out.push(new Array(W * 2).fill(0));
      const g = (x, y) => (x < 0 || y < 0 || x >= W || y >= H) ? 0 : rows[y][x];
      for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
        const P = g(x, y), A = g(x, y - 1), B = g(x + 1, y), C2 = g(x - 1, y), D = g(x, y + 1);
        let p1 = P, p2 = P, p3 = P, p4 = P;
        if (C2 === A && C2 !== D && A !== B) p1 = A;
        if (A === B && A !== C2 && B !== D) p2 = B;
        if (D === C2 && D !== B && C2 !== A) p3 = C2;
        if (B === D && B !== A && D !== C2) p4 = D;
        out[y * 2][x * 2] = p1; out[y * 2][x * 2 + 1] = p2; out[y * 2 + 1][x * 2] = p3; out[y * 2 + 1][x * 2 + 1] = p4;
      }
      return out;
    };
    cls = epx(cls);
    const W = w * 2, H = h * 2, r = new Raster(W, H);
    const get = (x, y) => (x < 0 || y < 0 || x >= W || y >= H) ? 0 : cls[y][x];
    const body = hex('#07070f'), hair = hex('#10101e'), hairHi = hex('#24243e'), teeth = hex('#e8e8f4'), rim = hex('#76b900'), rim2 = hex('#2f5a0a'), eye = hex('#1c1c30'), mouth = hex('#3a0c14'), sheen = hex('#1c1c34'), collar = hex('#14142a'), collarEdge = hex('#2c4a14');
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
      const c = cls[y][x];
      if (c === 0) {
        if (get(x, y + 1) || get(x + 1, y) || get(x - 1, y) || get(x, y - 1)) r.px(x, y, body); // outline
        continue;
      }
      let col = c === 2 ? teeth : c === 3 ? hair : c === 6 ? hairHi : c === 4 ? eye : c === 5 ? mouth : c === 7 ? sheen : c === 8 ? collar : body;
      // collar edges: a green-tinted line where the lapel meets the jacket, so the leather collar reads
      if (c === 8 && (get(x + 1, y) === 1 || get(x - 1, y) === 1 || get(x, y + 1) === 1 || get(x + 1, y) === 7 || get(x - 1, y) === 7)) col = collarEdge;
      if ((c === 1 || c === 7) && (get(x, y - 1) === 8 || get(x - 1, y) === 8 || get(x + 1, y) === 8)) col = collarEdge;
      // rim light from the stage glow: pixels near the top / right edge of the silhouette
      if (c !== 2 && c !== 5) {
        const e1 = !get(x, y - 2) || !get(x + 2, y) || !get(x - 2, y);
        const e2 = !get(x, y - 4) || !get(x + 4, y) || !get(x - 4, y);
        if (e1) col = rim; else if (e2) col = rim2;
      }
      r.px(x, y, col);
    }
    return r.done();
  }

  G.buildBackground = function () {
    const L = G.LEVEL, f = { far: 0.12, mid: 0.3, near: 0.55, cat: 0.8 };
    const wFor = k => Math.ceil(360 + (L.WORLD_W - 360) * f[k]) + 40;
    const towers = [];
    const bg = {
      f: f, sky: buildSky(), skyNoMoon: buildSky(true), far: buildFar(wFor('far')), mid: buildMid(wFor('mid'), towers), towers: towers,
      near: buildNear(wFor('near'), (L.AX) * f.near), cat: buildCatwalk(wFor('cat')),
      floor: buildFloorTile(false), floorG: buildFloorTile(true), racks: L.racks.map((rk, i) => buildRack(rk.w, rk.h, 100 + i)),
      signs: L.signs.map(s => buildSign(s.kind)), stage: buildStage(), loom: buildLoom(),
    };
    return bg;
  };

  // steam plumes over cooling towers (deterministic from frame)
  function drawSteam(ctx, bg, ox, frame) {
    const cols = ['#3a3d78', '#4c4f8e', '#62659f'];
    for (let ti = 0; ti < bg.towers.length; ti++) {
      const t = bg.towers[ti], sx = t.x - ox;
      if (sx < -80 || sx > 440) continue;
      for (let k = 0; k < 7; k++) {
        const period = 240, age = (frame + k * period / 7 + ti * 37) % period;
        const rad = 5 + age * 0.07, y = t.y - 2 - age * 0.32, x = sx + age * 0.14 + Math.sin((age + ti * 20) * 0.04) * 3;
        const fade = 1 - age / period;
        const ci = age < 60 ? 2 : age < 150 ? 1 : 0;
        ctx.fillStyle = cols[ci];
        const R = Math.ceil(rad);
        for (let j = -R; j <= R; j++) for (let i = -R; i <= R; i++) {
          if (i * i + j * j > rad * rad) continue;
          const X = Math.round(x) + i, Y = Math.round(y) + j;
          if ((G.BAYER[Y & 3][X & 3] + 0.5) / 16 < fade * 0.9) ctx.fillRect(X, Y, 1, 1);
        }
      }
    }
  }

  // draw everything behind the actors. cam = {x, y(shake)}
  G.drawBackground = function (ctx, bg, camX, frame, opts) {
    opts = opts || {};
    const sy = opts.shakeY || 0, sx = opts.shakeX || 0;
    ctx.drawImage(bg.sky, 0, 0);
    if (opts.loom) ctx.drawImage(bg.loom, Math.round(opts.loom.x), Math.round(opts.loom.y));
    const lay = (img, k) => ctx.drawImage(img, -Math.floor(camX * bg.f[k]) + sx, sy);
    lay(bg.far, 'far');
    lay(bg.mid, 'mid');
    drawSteam(ctx, bg, Math.floor(camX * bg.f.mid) - sx, frame);
    lay(bg.near, 'near');
    lay(bg.cat, 'cat');
  };
  G.drawWorldBack = function (ctx, bg, camX, frame, opts) {
    const L = G.LEVEL, ox = Math.round(camX) - (opts.shakeX || 0), oy = opts.shakeY || 0;
    // arena stage
    if (L.AX - ox < 360) ctx.drawImage(bg.stage, L.AX - ox, oy);
    L.signs.forEach((s, i) => { const x = s.x - ox; if (x > -220 && x < 380) ctx.drawImage(bg.signs[i], x, s.y + oy); });
  };
  G.drawRacks = function (ctx, bg, camX, frame, opts) {
    const L = G.LEVEL, ox = Math.round(camX) - (opts.shakeX || 0), oy = opts.shakeY || 0;
    const LED = { g: '#59ff7a', b: '#4aa8ff', a: '#ffb43a' };
    L.racks.forEach((rk, i) => {
      if (rk.gate) return;
      const x = rk.x - ox, y = L.GROUND - rk.h + oy;
      if (x < -rk.w || x > 360) return;
      const R = bg.racks[i];
      ctx.drawImage(R.c, x, y);
      for (const l of R.leds) {
        const on = ((Math.floor((frame + l.ph * 7) / 10) * 2654435761) >>> 0) % 7 > 1;
        ctx.fillStyle = on ? LED[l.col] : '#1d2238';
        ctx.fillRect(x + l.x, y + l.y, 2, 2);
      }
    });
  };
  G.drawFloor = function (ctx, bg, camX, frame, opts) {
    const L = G.LEVEL, ox = Math.round(camX) - (opts.shakeX || 0), oy = opts.shakeY || 0;
    const start = -(((ox % 32) + 32) % 32);
    for (let x = start; x < 360 + 32; x += 32) {
      const wx = x + ox;
      ctx.drawImage(wx >= L.AX - 16 ? bg.floorG : bg.floor, x, L.GROUND - 6 + oy);
    }
  };
})(typeof window !== 'undefined' ? window.G : global.G);
