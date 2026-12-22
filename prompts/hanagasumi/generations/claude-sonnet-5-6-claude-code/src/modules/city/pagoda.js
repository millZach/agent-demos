// Pagodas: stone base, lacquered posts and tie beams, stacked bracket sets, balconies with railings, deep tiled
// eaves with rafters, bronze wind bells that swing, and a gilded sorin spire.
import { N, S, D, DC, scaleColor, FACE } from './mesher.js';
import { FRONT, ALL } from './roofs.js';

export function createPagodas({ kit, atlas, roofs, props, spots, pools, bellMat }) {
  const mat = kit.mat, uv = atlas.uv;

  function bell(F, x, y, z, k) {
    // hung from (x,y,z); everything below the hook sways
    const h = 0.34 * k;
    F.box(mat.lacquerBlack, x, y - 0.2 * k, z, 0.025 * k, 0.2 * k, 0.025 * k, 0xffffff, D);
    F.lathe(bellMat, x, y - 0.2 * k - h, z, [[0.17 * k, 0], [0.135 * k, h * 0.14], [0.125 * k, h * 0.66], [0.075 * k, h * 0.94], [0.001, h]], 8, 0xffffff, { cast: false, fine: true, swayFn: (py) => 0.09 * (1 - py / h) });
    F.quad(bellMat, [x - 0.07 * k, y - 0.2 * k - h - 0.3 * k, z], [x + 0.07 * k, y - 0.2 * k - h - 0.3 * k, z], [x + 0.07 * k, y - 0.2 * k - h - 0.1 * k, z], [x - 0.07 * k, y - 0.2 * k - h - 0.1 * k, z], 0xffe0a0, { fine: true, cast: false, sway: [0.17, 0.17, 0.12, 0.12] });
    F.quad(bellMat, [x + 0.07 * k, y - 0.2 * k - h - 0.3 * k, z], [x - 0.07 * k, y - 0.2 * k - h - 0.3 * k, z], [x - 0.07 * k, y - 0.2 * k - h - 0.1 * k, z], [x + 0.07 * k, y - 0.2 * k - h - 0.1 * k, z], 0xffe0a0, { fine: true, cast: false, sway: [0.17, 0.17, 0.12, 0.12] });
  }

  function ring(F, y, r, t, m, color, o) {
    const pts = [];
    for (let i = 0; i <= 16; i++) { const a = (i / 16) * Math.PI * 2; pts.push([Math.sin(a) * r, y, Math.cos(a) * r]); }
    F.tube(m, pts, t, t, 5, color, o);
  }

  /** Gilded finial: square base, inverted bowl, lotus, nine rings, water flame, jewel. */
  function sorin(F, y, h, k) {
    const gold = mat.gold, br = mat.bronze;
    F.box(br, 0, y, 0, 1.5 * k, 0.55 * k, 1.5 * k, 0xffe0b0, DC);
    F.box(gold, 0, y + 0.55 * k, 0, 1.75 * k, 0.12 * k, 1.75 * k, 0xc8a060, DC);
    F.lathe(br, 0, y + 0.67 * k, 0, [[0.72 * k, 0], [0.66 * k, 0.28 * k], [0.45 * k, 0.55 * k], [0.14 * k, 0.66 * k]], 14, 0xffe0b0, DC);
    F.lathe(gold, 0, y + 1.3 * k, 0, [[0.2 * k, 0], [0.55 * k, 0.12 * k], [0.95 * k, 0.45 * k], [0.82 * k, 0.45 * k], [0.18 * k, 0.3 * k]], 12, 0xc8a060, DC);
    F.cyl(br, 0, y + 1.2 * k, 0, 0.17 * k, 0.1 * k, h - 1.6 * k, 8, 0xffe0b0, DC);
    const ringStart = y + 2.2 * k, ringSpan = h * 0.52;
    for (let i = 0; i < 9; i++) {
      const ry = ringStart + (i / 8) * ringSpan, r = (0.92 - i * 0.033) * k;
      ring(F, ry, r, 0.085 * k, i % 2 ? gold : br, i % 2 ? 0xc8a060 : 0xffe0b0, DC);
      for (let s = 0; s < 4; s++) {
        const a = (s * Math.PI) / 2;
        F.beam(br, [0, ry, 0], [Math.sin(a) * r, ry, Math.cos(a) * r], 0.05 * k, 0.05 * k, 0xffe0b0, { fine: true, cast: false, ends: false });
        if (i % 2 === 0) F.blob(gold, Math.sin(a + 0.78) * r, ry - 0.2 * k, Math.cos(a + 0.78) * r, 0.07 * k, 0.11 * k, 0.07 * k, 0xffd890, D);
      }
    }
    // suien: openwork flames in four directions
    const fy = ringStart + ringSpan + 0.5 * k;
    for (let s = 0; s < 4; s++) {
      const G = F.sub(0, 0, 0, (s * Math.PI) / 2 + Math.PI / 4);
      const shape = [[0.1, 0], [0.55, 0.18], [0.9, 0.1], [0.62, 0.52], [0.98, 0.72], [0.55, 0.85], [0.72, 1.3], [0.3, 1.12], [0.3, 1.75], [0.1, 1.35]].map(([a, b]) => [a * k * 1.05, fy + b * k * 1.15]);
      for (let i = 1; i + 1 < shape.length; i++) {
        G.tri(gold, [shape[0][0], shape[0][1], 0], [shape[i][0], shape[i][1], 0], [shape[i + 1][0], shape[i + 1][1], 0], 0xe8b860, DC);
        G.tri(gold, [shape[0][0], shape[0][1], 0], [shape[i + 1][0], shape[i + 1][1], 0], [shape[i][0], shape[i][1], 0], 0xe8b860, DC);
      }
    }
    F.blob(gold, 0, fy + 2.35 * k, 0, 0.34 * k, 0.3 * k, 0.34 * k, 0xffd890, DC);
    F.lathe(gold, 0, fy + 2.75 * k, 0, [[0.05 * k, 0], [0.32 * k, 0.22 * k], [0.22 * k, 0.55 * k], [0.001, 0.95 * k]], 10, 0xffd890, DC);
    return fy + 3.7 * k;
  }

  /** Lattice window with a warm glow behind (renji-mado). Facing +z of F. */
  function renji(F, x, y, z, w, h, glow) {
    F.quad(atlas.glow, [x - w / 2, y, z], [x + w / 2, y, z], [x + w / 2, y + h, z], [x - w / 2, y + h, z], glow, { cast: false, uv: uv.glowDim });
    const n = Math.round(w / 0.17);
    for (let i = 0; i <= n; i++) F.box(mat.plain, x - w / 2 + (i * w) / n, y, z + 0.03, 0.06, h, 0.06, 0x2f6a52, { fine: true, cast: false, faces: FACE.px | FACE.nx | FACE.pz });
    for (const [dy, th] of [[-0.12, 0.13], [h, 0.13]]) F.box(mat.lacquer, x, y + dy, z + 0.05, w + 0.24, th, 0.12, 0xffffff, { cast: false, grain: true });
    for (const s of [1, -1]) F.box(mat.lacquer, x + s * (w / 2 + 0.07), y - 0.1, z + 0.05, 0.13, h + 0.2, 0.12, 0xffffff, { cast: false });
  }

  function doors(F, x, y, z, w, h, lit) {
    F.quad(atlas.glow, [x - w / 2, y, z + 0.005], [x + w / 2, y, z + 0.005], [x + w / 2, y + h, z + 0.005], [x - w / 2, y + h, z + 0.005], lit, { cast: false, uv: uv.glowWarm });
    for (const s of [1, -1]) {
      // leaves stand slightly ajar so lamplight shows down the middle
      const G = F.sub(x + s * (w / 2), 0, z + 0.04, s * 0.2);
      G.box(mat.lacquer, -s * w * 0.23, y, 0, w * 0.46, h, 0.09, 0xd8c0c0, { cast: false });
      for (let j = 0; j < 3; j++) for (let i = 0; i < 3; i++) G.blob(mat.gold, -s * w * (0.08 + i * 0.15), y + h * (0.18 + j * 0.3), 0.06, 0.045, 0.045, 0.03, 0xffd890, D);
    }
    F.box(mat.lacquer, x, y + h, z + 0.06, w + 0.4, 0.22, 0.18, 0xffffff, { cast: false, grain: true });
    for (const s of [1, -1]) F.box(mat.lacquer, x + s * (w / 2 + 0.12), y, z + 0.06, 0.18, h, 0.16, 0xffffff, { cast: false });
  }

  /** Bracket set over a column head; G faces outward, origin on the wall face at column-head height. */
  function bracket(G, x, k, detail) {
    const red = mat.lacquer, pale = mat.plaster;
    const block = (bx, by, bz, s = 1) => G.box(red, bx, by, bz, 0.36 * k * s, 0.24 * k * s, 0.36 * k * s, 0xffffff, detail ? { cast: false } : { fine: true, cast: false });
    block(x, 0, 0.02, 1.4);
    G.box(red, x, 0.33 * k, 0.02, 1.5 * k, 0.2 * k, 0.22 * k, 0xffffff, { fine: false, cast: false });
    G.box(red, x, 0.33 * k, 0.4 * k, 0.22 * k, 0.2 * k, 0.95 * k, 0xffffff, { cast: false });
    for (const dx of [-0.6, 0, 0.6]) block(x + dx * k, 0.53 * k, 0.02, 0.8);
    block(x, 0.53 * k, 0.8 * k, 0.9);
    G.box(red, x, 0.74 * k, 0.8 * k, 1.35 * k, 0.18 * k, 0.2 * k, 0xffffff, { cast: false });
    if (detail) for (const dx of [-0.54, 0, 0.54]) block(x + dx * k, 0.92 * k, 0.8 * k, 0.72);
    // tail rafter dipping out under the eave
    G.beam(red, [x, 1.3 * k, 0], [x, 0.93 * k, 1.75 * k], 0.19 * k, 0.21 * k, 0xffffff, { cast: false });
    G.box(pale, x, 0.83 * k, 1.77 * k, 0.2 * k, 0.2 * k, 0.02, 0xf0e2c0, D);
    if (detail) block(x, 1.0 * k, 1.5 * k, 0.75);
  }

  function railing(F, half, y, k, gap = 0) {
    const red = mat.lacquer;
    for (let s = 0; s < 4; s++) {
      const G = F.sub(0, y, 0, (s * Math.PI) / 2);
      const z = half;
      const segs = gap && s === 0 ? [[-half, -gap / 2], [gap / 2, half]] : [[-half, half]];
      for (const [a, b] of segs) {
        const len = b - a;
        for (const [hy, th, ext] of [[0.82 * k, 0.11 * k, 0.28 * k], [0.52 * k, 0.07 * k, 0], [0.14 * k, 0.09 * k, 0]]) {
          G.box(red, (a + b) / 2, hy, z, len + ext * 2, th, th * 1.1, 0xffffff, { cast: false, grain: true });
        }
        const n = Math.max(1, Math.round(len / (1.25 * k)));
        for (let i = 0; i <= n; i++) {
          const x = a + (len * i) / n;
          G.box(red, x, 0, z, 0.13 * k, 0.84 * k, 0.13 * k, 0xffffff, { fine: true, cast: false });
          if (i === 0 || i === n) {
            G.box(red, x, 0, z, 0.19 * k, 1.0 * k, 0.19 * k, 0xffffff, { cast: false });
            G.lathe(mat.gold, x, 1.0 * k, z, [[0.12 * k, 0], [0.08 * k, 0.06 * k], [0.13 * k, 0.15 * k], [0.1 * k, 0.24 * k], [0.001, 0.34 * k]], 8, 0xd8a850, D);
          }
        }
        const m = Math.round(len / (0.42 * k));
        for (let i = 0; i < m; i++) G.box(red, a + ((i + 0.5) * len) / m, 0.16 * k, z, 0.05 * k, 0.37 * k, 0.04 * k, 0xffffff, { fine: true, cast: false, faces: FACE.sides });
      }
    }
  }

  /**
   * F at the centre of the pagoda's ground. size = lowest eave width, height = top of spire, tiers = 3 or 5.
   * detail true on the landmark.
   */
  function pagoda(F, { size, height, tiers, detail = false, grand = false }) {
    const k = size / 17.6;
    // vertical layout, then stretched to the asked height
    const raw = [];
    let y = 1.1 * k;
    for (let i = 0; i < tiers; i++) {
      const bh = (i === 0 ? 4.9 : 3.3) * k;
      raw.push({ yb: y, bh, eave: y + bh + 1.35 * k });
      y = y + bh + 1.35 * k + 1.65 * k;
    }
    const topEave = raw[tiers - 1].eave;
    const topRise = 4.2 * k;
    const sorinH = Math.min(height * 0.27, 14 * k + 1);
    const stretch = (height - sorinH - topRise - 0.2) / topEave;
    const lv = raw.map((t) => ({ yb: t.yb * stretch, bh: t.bh * stretch, eave: t.eave * stretch }));
    const shrink = (i) => 1 - (i / (tiers - 1 || 1)) * 0.27;

    // stone base with steps to the south
    const base = size * 0.74;
    F.box(mat.stone, 0, -0.2, 0, base + 0.8, 0.45, base + 0.8, 0xc8c2b8);
    F.box(mat.stoneWall, 0, 0.2, 0, base, lv[0].yb - 0.4, base, 0xffffff);
    F.box(mat.stone, 0, lv[0].yb - 0.22, 0, base + 0.5, 0.26, base + 0.5, 0xd8d2c6);
    const steps = Math.round(lv[0].yb / 0.2);
    for (let i = 0; i < steps; i++) F.box(mat.stone, 0, 0, base / 2 + 0.15 + (steps - i) * 0.3, size * 0.24, ((i + 1) / steps) * lv[0].yb, 0.34, 0xd0cabe, { cast: false });
    for (const s of [1, -1]) F.beam(mat.stone, [s * size * 0.135, 0.3, base / 2 + 0.3 * steps + 0.5], [s * size * 0.135, lv[0].yb + 0.12, base / 2 + 0.2], 0.34 * k, 0.24, 0xc0baae, {});
    railing(F, base / 2 + 0.05, lv[0].yb + 0.02, Math.max(0.75, k), size * 0.25);

    for (let i = 0; i < tiers; i++) {
      const t = lv[i];
      const bw = size * 0.47 * shrink(i), ew = size * (1 - (i / (tiers - 1 || 1)) * 0.24);
      const half = bw / 2;
      const next = i + 1 < tiers ? size * 0.47 * shrink(i + 1) : 0;
      const red = mat.lacquer;
      F.box(mat.plaster, 0, t.yb, 0, bw - 0.14, t.bh + 1.9 * k * stretch, bw - 0.14, 0xf2ecdc);
      // columns and tie beams
      const cr = 0.27 * k * (1 - i * 0.04);
      const cols = [-half, -half / 3, half / 3, half];
      for (let s = 0; s < 4; s++) {
        const G = F.sub(0, t.yb, 0, (s * Math.PI) / 2);
        for (let c = 0; c < 3; c++) G.cyl(red, cols[c], 0, half, cr * 1.06, cr * 0.94, t.bh, detail ? 10 : 7, 0xffffff, { cast: false, capTop: false });
        for (const [hy, th] of [[0, 0.3 * k], [t.bh * 0.74, 0.22 * k], [t.bh - 0.26 * k, 0.3 * k]]) G.box(red, 0, hy, half + cr * 0.25, bw + cr * 3, th, cr * 1.2, 0xffffff, { cast: false, grain: true });
        const bay = (half * 2) / 3;
        const front = s === 0;
        const doorH = t.bh * (i === 0 ? 0.68 : 0.7);
        doors(G, 0, 0.3 * k, half - 0.04, bay * 0.66, doorH - 0.2 * k, i === 0 && front ? 0xffd8a8 : front || s === 1 || s === 3 ? 0x9a7050 : 0x604838);
        for (const sx of [-1, 1]) renji(G, sx * bay, t.bh * 0.24, half - 0.03, bay * 0.56, t.bh * 0.44, rndGlow(i, s, sx));
        // bracket sets and the purlins they carry
        const bk = Math.max(0.42, 0.92 * k);
        const H = G.sub(0, t.bh, half);
        for (let c = 0; c < 4; c++) bracket(H, cols[c], bk, detail && (s === 0 || s === 1 || s === 3));
        if (detail) for (const c of [-half * 0.66, 0, half * 0.66]) { H.box(red, c, 0.12, -0.02, 0.2 * bk, 0.4 * bk, 0.12, 0xffffff, D); H.box(red, c, 0.52 * bk, -0.02, 0.5 * bk, 0.18 * bk, 0.18, 0xffffff, D); }
        H.box(mat.plaster, 0, 0.02, -0.06, bw, 1.4 * bk, 0.1, 0xe8dcc0, { cast: false });
        H.box(red, 0, 1.04 * bk, 0.02, bw + 0.3, 0.2 * bk, 0.2 * bk, 0xffffff, { cast: false, grain: true });
        H.box(red, 0, 1.11 * bk, 0.82 * bk, bw + 2.0 * bk, 0.21 * bk, 0.23 * bk, 0xffffff, { cast: false, grain: true });
        H.box(red, 0, 1.2 * bk, 1.5 * bk, bw + 3.4 * bk, 0.18 * bk, 0.2 * bk, 0xffffff, { cast: false, grain: true });
      }
      // corner brackets on the diagonals
      for (let s = 0; s < 4; s++) {
        const G = F.sub(0, t.yb + t.bh, 0, (s * Math.PI) / 2 + Math.PI / 4);
        const d = half * Math.SQRT2, bk = Math.max(0.42, 0.92 * k);
        G.box(red, 0, 0.33 * bk, d + 0.55 * bk, 0.24 * bk, 0.2 * bk, 1.6 * bk, 0xffffff, { cast: false });
        G.box(red, 0, 0.74 * bk, d + 1.05 * bk, 0.24 * bk, 0.2 * bk, 2.2 * bk, 0xffffff, { cast: false });
        G.beam(red, [0, 1.45 * bk, d], [0, 0.9 * bk, d + 2.5 * bk], 0.24 * bk, 0.26 * bk, 0xffffff, { cast: false });
      }
      // the roof
      const rise = i + 1 < tiers ? 2.15 * k * stretch : topRise;
      const lift = size * 0.052;
      const over = (ew - bw) / 2;
      const info = roofs.roof(F, {
        type: i + 1 < tiers ? 'skirt' : 'pyramid', w: ew, d: ew, inner: [next + 0.4, next + 0.4], y: t.eave, rise, lift, curve: 0.62,
        ribs: detail || size > 8.6 ? ALL : FRONT | 4 | 8, caps: ALL, raft: ALL, raftLen: over * 0.92, raftSpacing: detail ? 0.46 : 0.55, raftMat: mat.lacquer, raftW: 0.1 * Math.max(0.7, k), raftH: 0.12 * Math.max(0.7, k), raftColor: 0xffffff, endMat: mat.gold, endColor: 0xd8b060,
        woodMat: mat.lacquer, woodColor: 0xb8a8a8, thick: 0.28 * Math.max(0.55, k), ns: detail ? 14 : 8, nu: detail ? 6 : 4, ridgeScale: 1.1, noRidge: true, tileColor: [0.82, 0.86, 0.95],
      });
      // second row of rafters, set back and lower
      if (detail) for (let s = 0; s < 4; s++) {
        const G = F.sub(0, 0, 0, (s * Math.PI) / 2);
        const n = Math.floor((bw + over * 0.9) / 0.46);
        for (let j = 0; j <= n; j++) {
          const x = (j - n / 2) * 0.46;
          const zOut = ew / 2 - over * 0.42;
          G.beam(mat.lacquer, [x, t.eave - 0.5, zOut], [x, t.eave - 0.05, half + 0.2], 0.09, 0.11, 0xffffff, { fine: true, cast: false, faces: 'open', ends: false });
          G.quad(mat.gold, [x - 0.05, t.eave - 0.56, zOut + 0.004], [x + 0.05, t.eave - 0.56, zOut + 0.004], [x + 0.05, t.eave - 0.44, zOut + 0.004], [x - 0.05, t.eave - 0.44, zOut + 0.004], 0xc89848, D);
        }
      }
      // square seat where the next storey rises out of the roof
      if (next) F.box(mat.roofRidge, 0, t.eave + rise - 0.1, 0, next + 0.75, 0.3, next + 0.75, 0xffffff, { cast: false });
      // wind bells at the four upswept corners
      const out = ew / 2 + lift * 0.34;
      for (const [sx, sz] of [[1, 1], [1, -1], [-1, 1], [-1, -1]]) {
        bell(F, sx * out, t.eave + lift - 0.3 * k, sz * out, Math.max(0.8, 1.5 * k));
        F.blob(mat.gold, sx * out, t.eave + lift - 0.16, sz * out, 0.09 * k, 0.09 * k, 0.09 * k, 0xd8a850, D);
      }
      // balcony round the storey above
      if (i + 1 < tiers) {
        const u = lv[i + 1];
        const bh2 = size * 0.47 * shrink(i + 1) / 2 + 0.95 * k;
        const fy = u.yb - 0.12;
        F.box(mat.wood, 0, fy - 0.14, 0, bh2 * 2 + 0.2, 0.18, bh2 * 2 + 0.2, 0xc09878, { cast: true });
        F.box(mat.lacquer, 0, fy - 0.4, 0, bh2 * 2 - 0.5, 0.28, bh2 * 2 - 0.5, 0xffffff, { cast: false });
        for (let s = 0; s < 4; s++) {
          const G = F.sub(0, fy - 0.42, 0, (s * Math.PI) / 2);
          for (let j = 0; j <= 6; j++) G.box(mat.lacquer, -bh2 + 0.35 + (j * (bh2 * 2 - 0.7)) / 6, 0, bh2 - 0.12, 0.17 * k, 0.28, 0.4 * k, 0xffffff, D);
        }
        railing(F, bh2, fy + 0.04, Math.max(0.6, k * 0.95));
      }
    }
    // spire and the chains that tie it to the top eaves
    const t = lv[tiers - 1];
    const sy = t.eave + topRise - 0.45;
    const top = sorin(F, sy, height - sy, Math.max(0.55, k));
    const lift = size * 0.052, ew = size * 0.76, out = ew / 2 + lift * 0.34;
    const hookY = sy + (height - sy) * 0.55;
    for (const [sx, sz] of [[1, 1], [1, -1], [-1, 1], [-1, -1]]) {
      const a = [0, hookY, 0], b = [sx * out * 0.93, t.eave + lift * 0.9, sz * out * 0.93];
      const pts = [];
      for (let j = 0; j <= 10; j++) { const s = j / 10; pts.push([a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s - Math.sin(Math.PI * s) * 1.6 * k, a[2] + (b[2] - a[2]) * s]); }
      F.tube(mat.lacquerBlack, pts, 0.028, 0.028, 4, 0x807060, { fine: true, cast: false });
      for (let j = 2; j < 10; j += 2) bell(F, pts[j][0], pts[j][1], pts[j][2], 0.75 * k + 0.1);
    }
    // ground-floor lanterns and a name board
    const bw0 = size * 0.47 / 2;
    for (const s of [1, -1]) props.lantern(F, s * bw0 * 0.62, lv[0].yb + lv[0].bh * 0.42, bw0 + 0.75, 0.42 * k + 0.08, 1.05 * k + 0.2, 'lanWhiteGoshin', { seg: 12 });
    return top;
  }

  const rndGlow = (i, s, sx) => [0xd8a878, 0xffd0a0, 0x906848, 0xc89068][(i * 7 + s * 3 + (sx > 0 ? 1 : 0)) % 4];

  return { pagoda, bell, sorin, renji, doors, railing, bracket };
}
