// core.js — namespace, seeded RNG, colour helpers, pixel painter, pixel font.
// Works in the browser (window.G) and in node (global.G) for the parts that do not touch canvas.
(function (G) {
  'use strict';

  // ---------- seeded RNG (mulberry32) ----------
  function RNG(seed) { this.s = seed >>> 0; }
  RNG.prototype.next = function () {
    let t = (this.s = (this.s + 0x6D2B79F5) >>> 0);
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
  RNG.prototype.range = function (a, b) { return a + (b - a) * this.next(); };
  RNG.prototype.int = function (a, b) { return a + Math.floor((b - a + 1) * this.next()); };
  RNG.prototype.pick = function (arr) { return arr[Math.floor(this.next() * arr.length)]; };
  G.RNG = RNG;

  // ---------- colour helpers ----------
  function hex(h) { const n = parseInt(h.slice(1), 16); return [(n >> 16) & 255, (n >> 8) & 255, n & 255]; }
  G.hex = hex;

  // ---------- pixel painter ----------
  // Each pixel holds a material id (-1 empty) and a tone index into that material's ramp.
  function Pix(w, h) {
    this.w = w; this.h = h;
    this.m = new Int16Array(w * h).fill(-1);
    this.t = new Int8Array(w * h);
    this.lock = null; // optional: only paint where material is in this set
    this.ox = 0; this.oy = 0; // drawing offset applied by set/get helpers
  }
  Pix.prototype.set = function (x, y, m, t) {
    x = (x | 0) + this.ox; y = (y | 0) + this.oy;
    if (x < 0 || y < 0 || x >= this.w || y >= this.h) return;
    const i = y * this.w + x;
    if (this.lock && !this.lock.has(this.m[i])) return;
    this.m[i] = m; this.t[i] = t;
  };
  Pix.prototype.getM = function (x, y) {
    x += this.ox; y += this.oy;
    if (x < 0 || y < 0 || x >= this.w || y >= this.h) return -1;
    return this.m[y * this.w + x];
  };
  Pix.prototype.getT = function (x, y) { x += this.ox; y += this.oy; if (x < 0 || y < 0 || x >= this.w || y >= this.h) return 0; return this.t[y * this.w + x]; };
  Pix.prototype.setT = function (x, y, t) {
    x = (x | 0) + this.ox; y = (y | 0) + this.oy;
    if (x < 0 || y < 0 || x >= this.w || y >= this.h) return;
    const i = y * this.w + x; if (this.m[i] < 0) return;
    if (this.lock && !this.lock.has(this.m[i])) return;
    this.t[i] = t;
  };
  Pix.prototype.rect = function (x, y, w, h, m, t) {
    for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) this.set(x + i, y + j, m, t);
  };
  Pix.prototype.poly = function (pts, m, t) {
    let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
    for (const p of pts) { x0 = Math.min(x0, p[0]); y0 = Math.min(y0, p[1]); x1 = Math.max(x1, p[0]); y1 = Math.max(y1, p[1]); }
    x0 = Math.floor(x0); y0 = Math.floor(y0); x1 = Math.ceil(x1); y1 = Math.ceil(y1);
    for (let y = y0; y <= y1; y++) {
      const cy = y + 0.5;
      for (let x = x0; x <= x1; x++) {
        const cx = x + 0.5; let inside = false;
        for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) {
          const xi = pts[i][0], yi = pts[i][1], xj = pts[j][0], yj = pts[j][1];
          if ((yi > cy) !== (yj > cy) && cx < (xj - xi) * (cy - yi) / (yj - yi) + xi) inside = !inside;
        }
        if (inside) this.set(x, y, m, t);
      }
    }
  };
  Pix.prototype.ellipse = function (cx, cy, rx, ry, m, t) {
    for (let y = Math.floor(cy - ry - 1); y <= Math.ceil(cy + ry + 1); y++)
      for (let x = Math.floor(cx - rx - 1); x <= Math.ceil(cx + rx + 1); x++) {
        const dx = (x + 0.5 - cx) / rx, dy = (y + 0.5 - cy) / ry;
        if (dx * dx + dy * dy <= 1) this.set(x, y, m, t);
      }
  };
  Pix.prototype.line = function (x0, y0, x1, y1, m, t) {
    x0 = Math.round(x0); y0 = Math.round(y0); x1 = Math.round(x1); y1 = Math.round(y1);
    const dx = Math.abs(x1 - x0), dy = -Math.abs(y1 - y0), sx = x0 < x1 ? 1 : -1, sy = y0 < y1 ? 1 : -1;
    let err = dx + dy;
    for (;;) {
      this.set(x0, y0, m, t);
      if (x0 === x1 && y0 === y1) break;
      const e2 = 2 * err;
      if (e2 >= dy) { err += dy; x0 += sx; }
      if (e2 <= dx) { err += dx; y0 += sy; }
    }
  };
  Pix.prototype.toneLine = function (x0, y0, x1, y1, t) { // recolour existing pixels along a line
    x0 = Math.round(x0); y0 = Math.round(y0); x1 = Math.round(x1); y1 = Math.round(y1);
    const dx = Math.abs(x1 - x0), dy = -Math.abs(y1 - y0), sx = x0 < x1 ? 1 : -1, sy = y0 < y1 ? 1 : -1;
    let err = dx + dy;
    for (;;) {
      this.setT(x0, y0, t);
      if (x0 === x1 && y0 === y1) break;
      const e2 = 2 * err;
      if (e2 >= dy) { err += dy; x0 += sx; }
      if (e2 <= dx) { err += dx; y0 += sy; }
    }
  };
  // thick segment with round caps
  Pix.prototype.capsule = function (x0, y0, x1, y1, r, m, t, r1) {
    if (r1 === undefined) r1 = r;
    const minx = Math.floor(Math.min(x0, x1) - Math.max(r, r1) - 1), maxx = Math.ceil(Math.max(x0, x1) + Math.max(r, r1) + 1);
    const miny = Math.floor(Math.min(y0, y1) - Math.max(r, r1) - 1), maxy = Math.ceil(Math.max(y0, y1) + Math.max(r, r1) + 1);
    const vx = x1 - x0, vy = y1 - y0, L2 = vx * vx + vy * vy || 1;
    for (let y = miny; y <= maxy; y++) for (let x = minx; x <= maxx; x++) {
      const px = x + 0.5 - x0, py = y + 0.5 - y0;
      let u = (px * vx + py * vy) / L2; u = u < 0 ? 0 : u > 1 ? 1 : u;
      const ddx = px - u * vx, ddy = py - u * vy, rr = r + (r1 - r) * u;
      if (ddx * ddx + ddy * ddy <= rr * rr) this.set(x, y, m, t);
    }
  };
  // rim shading: light from top-left. opts.mats = set of materials to shade (default all)
  // hl: highlight band width, sh: shadow band width
  Pix.prototype.shade = function (a, b, c) { const ox = this.ox, oy = this.oy; this.ox = 0; this.oy = 0; const r = this._shade(a, b, c); this.ox = ox; this.oy = oy; return r; };
  Pix.prototype._shade = function (opts) {
    opts = opts || {};
    const hl = opts.hl == null ? 1 : opts.hl, sh = opts.sh == null ? 1 : opts.sh;
    const mats = opts.mats, maxT = opts.maxT || {}, w = this.w, h = this.h;
    const src = this.m, nt = new Int8Array(this.t);
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
      const i = y * w + x, m = src[i];
      if (m < 0 || (mats && !mats.has(m))) continue;
      let lit = false, dark = false;
      for (let k = 1; k <= hl; k++) if (this.getM(x, y - k) !== m || this.getM(x - k, y) !== m) { lit = true; break; }
      for (let k = 1; k <= sh; k++) if (this.getM(x, y + k) !== m || this.getM(x + k, y) !== m) { dark = true; break; }
      if (lit && !dark) nt[i] = Math.min(this.t[i] + 1, maxT[m] != null ? maxT[m] : 9);
      else if (dark && !lit) nt[i] = Math.max(this.t[i] - 1, 0);
    }
    this.t = nt;
  };
  // outline empty pixels touching filled ones. olMat: material used for outline, olT tone.
  Pix.prototype.outline = function (a, b, c) { const ox = this.ox, oy = this.oy; this.ox = 0; this.oy = 0; const r = this._outline(a, b, c); this.ox = ox; this.oy = oy; return r; };
  Pix.prototype._outline = function (olMat, olT, diag) {
    const w = this.w, h = this.h, add = [];
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
      if (this.m[y * w + x] >= 0) continue;
      let n = this.getM(x - 1, y) >= 0 || this.getM(x + 1, y) >= 0 || this.getM(x, y - 1) >= 0 || this.getM(x, y + 1) >= 0;
      if (!n && diag) n = this.getM(x - 1, y - 1) >= 0 || this.getM(x + 1, y - 1) >= 0 || this.getM(x - 1, y + 1) >= 0 || this.getM(x + 1, y + 1) >= 0;
      if (n) add.push(x, y);
    }
    for (let k = 0; k < add.length; k += 2) { const i = add[k + 1] * w + add[k]; this.m[i] = olMat; this.t[i] = olT; }
  };
  // remove isolated single pixels of a tone that differ from all 4 neighbours' tones (stray-pixel cleanup)
  Pix.prototype.cleanup = function (a, b, c) { const ox = this.ox, oy = this.oy; this.ox = 0; this.oy = 0; const r = this._cleanup(a, b, c); this.ox = ox; this.oy = oy; return r; };
  Pix.prototype._cleanup = function () {
    const w = this.w, h = this.h, nt = new Int8Array(this.t);
    for (let y = 1; y < h - 1; y++) for (let x = 1; x < w - 1; x++) {
      const i = y * w + x, m = this.m[i]; if (m < 0) continue;
      const t = this.t[i]; let same = 0, cnt = {}, best = t, bc = 0;
      const nb = [i - 1, i + 1, i - w, i + w];
      let ok = true;
      for (const j of nb) {
        if (this.m[j] !== m) { ok = false; break; }
        if (this.t[j] === t) same++;
        cnt[this.t[j]] = (cnt[this.t[j]] || 0) + 1;
        if (cnt[this.t[j]] > bc) { bc = cnt[this.t[j]]; best = this.t[j]; }
      }
      if (ok && same === 0 && bc >= 3) nt[i] = best;
    }
    this.t = nt;
  };
  Pix.prototype.flipX = function () {
    const p = new Pix(this.w, this.h);
    for (let y = 0; y < this.h; y++) for (let x = 0; x < this.w; x++) {
      const i = y * this.w + x, j = y * this.w + (this.w - 1 - x);
      p.m[j] = this.m[i]; p.t[j] = this.t[i];
    }
    return p;
  };
  // ramps: array indexed by material -> array of hex colours (dark..light)
  Pix.prototype.toCanvas = function (ramps, flash) {
    const c = G.makeCanvas(this.w, this.h), ctx = c.getContext('2d');
    const img = ctx.createImageData(this.w, this.h), d = img.data;
    const cache = ramps.map(r => r ? r.map(hex) : null);
    for (let i = 0; i < this.w * this.h; i++) {
      const m = this.m[i]; if (m < 0) continue;
      const r = cache[m]; if (!r) continue;
      const col = flash ? flash : r[Math.max(0, Math.min(r.length - 1, this.t[i]))];
      d[i * 4] = col[0]; d[i * 4 + 1] = col[1]; d[i * 4 + 2] = col[2]; d[i * 4 + 3] = 255;
    }
    ctx.putImageData(img, 0, 0);
    return c;
  };
  G.Pix = Pix;

  G.makeCanvas = function (w, h) {
    if (typeof document !== 'undefined') { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; }
    return { width: w, height: h, getContext: () => null };
  };

  // ---------- pixel font (5x7 base, proportional) ----------
  const GLYPHS = {
    'A': ['.###.', '#...#', '#...#', '#####', '#...#', '#...#', '#...#'],
    'B': ['####.', '#...#', '#...#', '####.', '#...#', '#...#', '####.'],
    'C': ['.###.', '#...#', '#....', '#....', '#....', '#...#', '.###.'],
    'D': ['####.', '#...#', '#...#', '#...#', '#...#', '#...#', '####.'],
    'E': ['#####', '#....', '#....', '####.', '#....', '#....', '#####'],
    'F': ['#####', '#....', '#....', '####.', '#....', '#....', '#....'],
    'G': ['.###.', '#...#', '#....', '#.###', '#...#', '#...#', '.####'],
    'H': ['#...#', '#...#', '#...#', '#####', '#...#', '#...#', '#...#'],
    'I': ['###', '.#.', '.#.', '.#.', '.#.', '.#.', '###'],
    'J': ['..###', '...#.', '...#.', '...#.', '#..#.', '#..#.', '.##..'],
    'K': ['#...#', '#..#.', '#.#..', '##...', '#.#..', '#..#.', '#...#'],
    'L': ['#....', '#....', '#....', '#....', '#....', '#....', '#####'],
    'M': ['#...#', '##.##', '#.#.#', '#.#.#', '#...#', '#...#', '#...#'],
    'N': ['#...#', '#...#', '##..#', '#.#.#', '#..##', '#...#', '#...#'],
    'O': ['.###.', '#...#', '#...#', '#...#', '#...#', '#...#', '.###.'],
    'P': ['####.', '#...#', '#...#', '####.', '#....', '#....', '#....'],
    'Q': ['.###.', '#...#', '#...#', '#...#', '#.#.#', '#..#.', '.##.#'],
    'R': ['####.', '#...#', '#...#', '####.', '#.#..', '#..#.', '#...#'],
    'S': ['.###.', '#...#', '#....', '.###.', '....#', '#...#', '.###.'],
    'T': ['#####', '..#..', '..#..', '..#..', '..#..', '..#..', '..#..'],
    'U': ['#...#', '#...#', '#...#', '#...#', '#...#', '#...#', '.###.'],
    'V': ['#...#', '#...#', '#...#', '#...#', '#...#', '.#.#.', '..#..'],
    'W': ['#...#', '#...#', '#...#', '#.#.#', '#.#.#', '#.#.#', '.#.#.'],
    'X': ['#...#', '#...#', '.#.#.', '..#..', '.#.#.', '#...#', '#...#'],
    'Y': ['#...#', '#...#', '.#.#.', '..#..', '..#..', '..#..', '..#..'],
    'Z': ['#####', '....#', '...#.', '..#..', '.#...', '#....', '#####'],
    '0': ['.###.', '#...#', '#..##', '#.#.#', '##..#', '#...#', '.###.'],
    '1': ['.#.', '##.', '.#.', '.#.', '.#.', '.#.', '###'],
    '2': ['.###.', '#...#', '....#', '...#.', '..#..', '.#...', '#####'],
    '3': ['#####', '...#.', '..#..', '...#.', '....#', '#...#', '.###.'],
    '4': ['...#.', '..##.', '.#.#.', '#..#.', '#####', '...#.', '...#.'],
    '5': ['#####', '#....', '####.', '....#', '....#', '#...#', '.###.'],
    '6': ['..##.', '.#...', '#....', '####.', '#...#', '#...#', '.###.'],
    '7': ['#####', '....#', '...#.', '..#..', '.#...', '.#...', '.#...'],
    '8': ['.###.', '#...#', '#...#', '.###.', '#...#', '#...#', '.###.'],
    '9': ['.###.', '#...#', '#...#', '.####', '....#', '...#.', '.##..'],
    '$': ['..#..', '.####', '#.#..', '.###.', '..#.#', '####.', '..#..'],
    ':': ['.', '#', '#', '.', '#', '#', '.'],
    '/': ['....#', '....#', '...#.', '..#..', '.#...', '#....', '#....'],
    '(': ['..#', '.#.', '#..', '#..', '#..', '.#.', '..#'],
    ')': ['#..', '.#.', '..#', '..#', '..#', '.#.', '#..'],
    '—': ['......', '......', '......', '######', '......', '......', '......'],
    '-': ['....', '....', '....', '####', '....', '....', '....'],
    '·': ['..', '..', '##', '##', '..', '..', '..'],
    '?': ['.###.', '#...#', '....#', '...#.', '..#..', '.....', '..#..'],
    '!': ['#', '#', '#', '#', '#', '.', '#'],
    '.': ['.', '.', '.', '.', '.', '.', '#'],
    ',': ['..', '..', '..', '..', '..', '.#', '#.'],
    "'": ['#', '#', '.', '.', '.', '.', '.'],
    '+': ['.....', '..#..', '..#..', '#####', '..#..', '..#..', '.....'],
    ' ': ['...', '...', '...', '...', '...', '...', '...'],
  };
  function glyphMask(ch) {
    const g = GLYPHS[ch] || GLYPHS['?'];
    return { w: g[0].length, h: 7, rows: g.map(r => [...r].map(c => c === '#' ? 1 : 0)) };
  }
  // EPX / Scale2x on a binary mask
  function epx(rows) {
    const h = rows.length, w = rows[0].length, out = [];
    for (let y = 0; y < h * 2; y++) out.push(new Array(w * 2).fill(0));
    const g = (x, y) => (x < 0 || y < 0 || x >= w || y >= h) ? 0 : rows[y][x];
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
      const P = g(x, y), A = g(x, y - 1), B = g(x + 1, y), C = g(x - 1, y), D = g(x, y + 1);
      let p1 = P, p2 = P, p3 = P, p4 = P;
      if (C === A && C !== D && A !== B) p1 = A;
      if (A === B && A !== C && B !== D) p2 = B;
      if (D === C && D !== B && C !== A) p3 = C;
      if (B === D && B !== A && D !== C) p4 = D;
      out[y * 2][x * 2] = p1; out[y * 2][x * 2 + 1] = p2; out[y * 2 + 1][x * 2] = p3; out[y * 2 + 1][x * 2 + 1] = p4;
    }
    return out;
  }
  // Scale3x on a binary mask (clean 3x pixel-art upscale)
  function scale3x(rows) {
    const h = rows.length, w = rows[0].length, out = [];
    for (let y = 0; y < h * 3; y++) out.push(new Array(w * 3).fill(0));
    const g = (x, y) => (x < 0 || y < 0 || x >= w || y >= h) ? 0 : rows[y][x];
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
      const A = g(x - 1, y - 1), B = g(x, y - 1), C = g(x + 1, y - 1), D = g(x - 1, y), E = g(x, y), F = g(x + 1, y), Gg = g(x - 1, y + 1), H = g(x, y + 1), I = g(x + 1, y + 1);
      let e = [E, E, E, E, E, E, E, E, E];
      if (B !== H && D !== F) {
        e[0] = D === B ? D : E;
        e[1] = (D === B && E !== C) || (B === F && E !== A) ? B : E;
        e[2] = B === F ? F : E;
        e[3] = (D === B && E !== Gg) || (D === H && E !== A) ? D : E;
        e[5] = (B === F && E !== I) || (H === F && E !== C) ? F : E;
        e[6] = D === H ? D : E;
        e[7] = (D === H && E !== I) || (H === F && E !== Gg) ? H : E;
        e[8] = H === F ? F : E;
      }
      for (let k = 0; k < 9; k++) out[y * 3 + Math.floor(k / 3)][x * 3 + (k % 3)] = e[k];
    }
    return out;
  }
  const FONT = { s: {}, b: {}, x: {}, m: {} };
  for (const ch in GLYPHS) {
    const g = glyphMask(ch);
    FONT.s[ch] = g;
    const big = epx(g.rows);
    // embolden the big font: OR with a copy shifted right by 1 (stems become 3px, reads at phone size)
    const bw = big[0].length + 1, bold = big.map(r => { const o = new Array(bw).fill(0); for (let x = 0; x < r.length; x++) if (r[x]) { o[x] = 1; o[x + 1] = 1; } return o; });
    FONT.b[ch] = { w: bw, h: 14, rows: bold };
    const m3 = scale3x(g.rows), mw = m3[0].length + 1;
    FONT.m[ch] = { w: mw, h: 21, rows: m3.map(r => { const o = new Array(mw).fill(0); for (let x = 0; x < r.length; x++) if (r[x]) { o[x] = 1; o[x + 1] = 1; } return o; }) };
    const xl = epx(big), xw = xl[0].length + 2;
    FONT.x[ch] = { w: xw, h: 28, rows: xl.map(r => { const o = new Array(xw).fill(0); for (let x = 0; x < r.length; x++) if (r[x]) { o[x] = 1; o[x + 1] = 1; o[x + 2] = 1; } return o; }) };
  }
  G.FONT = FONT;
  G.textWidth = function (str, font) {
    const f = FONT[font || 's'], sp = (font === 'x' || font === 'm') ? 2 : 1;
    let w = 0; for (const ch of str) w += (f[ch] || f['?']).w + sp; return Math.max(0, w - sp);
  };

  // render text to a canvas. style: {font, fill:[colours top..bottom], outline, shadow}
  const textCache = new Map();
  G.textCanvas = function (str, style) {
    const key = str + '|' + JSON.stringify(style);
    if (textCache.has(key)) return textCache.get(key);
    const font = style.font || 's', f = FONT[font];
    const tw = G.textWidth(str, font), th = f['A'].h;
    const pad = font === 'x' ? 4 : font === 'm' ? 3 : 2, W = tw + pad * 2 + 1, H = th + pad * 2 + 2;
    const mask = new Uint8Array(W * H);
    let cx = pad;
    for (const ch of str) {
      const g = f[ch] || f['?'];
      for (let y = 0; y < g.h; y++) for (let x = 0; x < g.w; x++) if (g.rows[y][x]) mask[(y + pad) * W + cx + x] = 1;
      cx += g.w + ((font === 'x' || font === 'm') ? 2 : 1);
    }
    const c = G.makeCanvas(W, H), ctx = c.getContext('2d');
    const img = ctx.createImageData(W, H), d = img.data;
    const put = (i, col) => { d[i * 4] = col[0]; d[i * 4 + 1] = col[1]; d[i * 4 + 2] = col[2]; d[i * 4 + 3] = 255; };
    const fill = (style.fill || ['#ffffff']).map(hex);
    const ol = style.outline ? hex(style.outline) : null, sh = style.shadow ? hex(style.shadow) : null;
    const has = (x, y) => x >= 0 && y >= 0 && x < W && y < H && mask[y * W + x];
    if (sh) for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
      // shadow = outline-dilated mask shifted down 1 (and right 1 for big)
      const ox = font === 'x' ? 2 : (font === 'b' || font === 'm') ? 1 : 0, oy = font === 'x' ? 3 : font === 'm' ? 2 : font === 'b' ? 2 : 1;
      const sx = x - ox, sy = y - oy;
      let on = has(sx, sy);
      if (!on && ol) on = has(sx - 1, sy) || has(sx + 1, sy) || has(sx, sy - 1) || has(sx, sy + 1) || (font === 'x' && (has(sx - 2, sy) || has(sx + 2, sy) || has(sx, sy - 2) || has(sx, sy + 2) || has(sx - 1, sy - 1) || has(sx + 1, sy + 1) || has(sx + 1, sy - 1) || has(sx - 1, sy + 1)));
      if (on) put(y * W + x, sh);
    }
    if (ol) for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
      if (has(x, y)) continue;
      const n1 = has(x - 1, y) || has(x + 1, y) || has(x, y - 1) || has(x, y + 1) || ((font === 'b' || font === 'x' || font === 'm') && (has(x - 1, y - 1) || has(x + 1, y - 1) || has(x - 1, y + 1) || has(x + 1, y + 1)));
      const n2 = font === 'x' && (has(x - 2, y) || has(x + 2, y) || has(x, y - 2) || has(x, y + 2) || has(x - 2, y - 1) || has(x + 2, y + 1) || has(x - 1, y - 2) || has(x + 1, y + 2) || has(x + 2, y - 1) || has(x - 2, y + 1) || has(x + 1, y - 2) || has(x - 1, y + 2));
      if (n1 || n2) put(y * W + x, ol);
    }
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) if (has(x, y)) {
      const ry = y - pad, band = Math.min(fill.length - 1, Math.floor(ry * fill.length / th));
      put(y * W + x, fill[Math.max(0, band)]);
    }
    ctx.putImageData(img, 0, 0);
    c.pad = pad;
    textCache.set(key, c);
    return c;
  };
  // draw text; x,y = top-left of glyph box (align: 'l','c','r')
  G.drawText = function (ctx, str, x, y, style, align) {
    const c = G.textCanvas(str, style);
    let dx = x - c.pad;
    if (align === 'c') dx = Math.round(x - (c.width - c.pad * 2 - 1) / 2) - c.pad;
    else if (align === 'r') dx = x - (c.width - c.pad * 2 - 1) - c.pad;
    ctx.drawImage(c, Math.round(dx), Math.round(y - c.pad));
  };
})(typeof window !== 'undefined' ? (window.G = window.G || {}) : (global.G = global.G || {}));
