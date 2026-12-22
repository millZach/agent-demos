// The 330 town lots: machiya, merchant shops, teahouses, inns, houses and kura storehouses.
// Local frame of a lot: origin at its centre on the ground, front = +z.
import { N, S, D, DC, scaleColor, FACE } from './mesher.js';
import { FRONT, BACK, LEFT, RIGHT } from './roofs.js';

const PLASTER = [0xe9ddc2, 0xf2eee4, 0xdcb67c, 0xb8684c, 0xc3c4bb, 0xcbc7a4, 0xe4cfae, 0xa9b3b8];
const SIDING = [0xffffff, 0xb89880, 0x8a6a58, 0xd8b090, 0x706058];
const TIMBER = [0xffffff, 0xffd0b8, 0xa8a8b0, 0xe8c8a0];
// Roof glazes: tints on the dark slate tile texture (colours are half floats, so they may pass 1), each with the
// tone of its ridge mouldings. From across the sky these are what tell one house from the next.
export const GLAZE = {
  slate: { tile: [1.1, 1.1, 1.12], ridge: [1.2, 1.2, 1.18] },
  char: { tile: [0.55, 0.55, 0.6], ridge: [2.7, 2.6, 2.4] },
  ash: { tile: [2.0, 1.92, 1.85], ridge: [1.6, 1.55, 1.5] },
  silver: { tile: [3.3, 3.1, 2.75], ridge: [2.9, 2.75, 2.5] },
  brown: { tile: [2.9, 1.55, 0.75], ridge: [1.3, 0.95, 0.72] },
  ochre: { tile: [3.8, 2.4, 0.95], ridge: [1.2, 0.85, 0.55] },
  terra: { tile: [3.9, 1.3, 0.62], ridge: [2.5, 2.3, 2.0] },
  red: { tile: [4.1, 0.78, 0.46], ridge: [0.75, 0.62, 0.6] },
  jade: { tile: [1.0, 2.4, 1.75], ridge: [1.5, 1.7, 1.35] },
  indigo: { tile: [0.7, 1.05, 2.1], ridge: [2.4, 2.4, 2.4] },
};
const COMMON = ['slate', 'slate', 'slate', 'char', 'char', 'ash', 'ash', 'ash', 'silver', 'silver', 'silver', 'silver', 'brown', 'brown', 'ochre', 'terra', 'red', 'jade', 'indigo'];
const QUARTER = ['terra', 'jade', 'silver', 'brown', 'ochre', 'red', 'silver', 'terra', 'ash', 'jade', 'char', 'silver'];
/** Each block of town favours one glaze, so colour gathers into patches the eye can read from far off. */
export function glazeFor(x, z, rnd) {
  const i = Math.floor((x + 9) / 31), j = Math.floor((z + 4) / 27);
  return GLAZE[rnd.chance(0.5) ? QUARTER[(((i * 73856093) ^ (j * 19349663)) >>> 0) % QUARTER.length] : rnd.pick(COMMON)];
}
const HOT = [2.1, 1.75, 1.3];   // a window with the lamp right behind it
const LAMP = [1.45, 1.25, 1.1]; // eave lanterns, bright enough to read across town

export const SHOPS = [
  { name: '茶屋', lan: 'lanCha', nor: 1, goods: 'sweets', style: 'tea' },
  { name: '酒', lan: 'lanSake', nor: 2, goods: 'jars', sake: true },
  { name: '蕎麦', lan: 'lanSoba', nor: 7, goods: 'bowls' },
  { name: '団子', lan: 'lanDango', nor: 5, goods: 'sweets', style: 'tea' },
  { name: '呉服', lan: 'lanFuku', nor: 3, goods: 'cloth' },
  { name: '米', lan: 'lanWhite', nor: 0, goods: 'sacks' },
  { name: '薬', lan: 'lanFuku', nor: 0, goods: 'jars' },
  { name: '扇', lan: 'lanRed', nor: 4, goods: 'fans' },
  { name: '陶器', lan: 'lanWhite', nor: 0, goods: 'jars' },
  { name: '染物', lan: 'lanRed', nor: 4, goods: 'cloth' },
  { name: '豆腐', lan: 'lanWhite', nor: 7, goods: 'boxes' },
  { name: '寿司', lan: 'lanUo', nor: 0, goods: 'boxes' },
  { name: 'うなぎ', lan: 'lanUnagi', nor: 1, goods: 'bowls' },
  { name: '甘味処', lan: 'lanKou', nor: 5, goods: 'sweets', style: 'tea' },
  { name: '香', lan: 'lanSakura', nor: 3, goods: 'jars' },
  { name: '花', lan: 'lanSakura', nor: 4, goods: 'produce' },
  { name: '八百屋', lan: 'lanRed', nor: 5, goods: 'produce' },
  { name: '味噌', lan: 'lanWhite', nor: 2, goods: 'jars', sake: true },
  { name: '櫻屋', lan: 'lanSakura', nor: 1, goods: 'sweets' },
  { name: '鶴亀', lan: 'lanRed', nor: 0, goods: 'boxes' },
  { name: '月見', lan: 'lanAmber', nor: 3, goods: 'jars' },
  { name: '藤乃', lan: 'lanSakura', nor: 3, goods: 'cloth' },
  { name: '松風', lan: 'lanAmber', nor: 5, goods: 'fans' },
  { name: '筆墨', lan: 'lanWhite', nor: 0, goods: 'boxes' },
  { name: '和菓子', lan: 'lanKou', nor: 1, goods: 'sweets' },
  { name: '湯', lan: 'lanAmber', nor: 2, goods: 'boxes' },
];

export function createBuildings({ kit, atlas, roofs, props, spots, pools }) {
  const mat = kit.mat, uv = atlas.uv;
  const signCache = new Map();
  const litMap = new Map([[mat.plain, atlas.lit], [mat.woodLight, atlas.lit], [mat.wood, atlas.lit], [mat.lacquer, atlas.lit]]);
  function sign(F, text, style, w, h, x, y, z, yaw = 0, glow = false) {
    const key = `${text}|${style}|${w}|${h}|${glow}`;
    let s = signCache.get(key);
    if (!s) signCache.set(key, (s = kit.signs.plane({ text, style, w, h, glow })));
    F.geo(s.mat, s.geo, x, y, z, 0xffffff, { cast: false }, yaw);
  }

  /** A lit panel facing +z, spanning x0..x1, y0..y1 at depth z. */
  const glowQuad = (F, x0, x1, y0, y1, z, win, tint = 0xffffff, o = {}) =>
    F.quad(atlas.glow, [x0, y0, z], [x1, y0, z], [x1, y1, z], [x0, y1, z], tint, { cast: false, uv: uv[win], ...o });

  /** Vertical slats (koshi) with rails. */
  function slats(F, x0, x1, y0, y1, z, spacing, color, bar = 0.045) {
    const n = Math.max(1, Math.round((x1 - x0) / spacing));
    for (let i = 0; i <= n; i++) F.box(mat.woodDark, x0 + ((x1 - x0) * i) / n, y0, z, bar, y1 - y0, bar * 1.2, color, { fine: true, cast: false, faces: (i * 2 < n ? FACE.px : FACE.nx) | FACE.pz });
    for (const k of [0.02, 0.5, 0.97]) F.box(mat.woodDark, (x0 + x1) / 2, y0 + (y1 - y0) * k - 0.025, z - 0.005, x1 - x0, 0.055, bar, color, { fine: true, cast: false, faces: FACE.pz | FACE.py | FACE.ny, grain: true });
  }

  /** A row of lit shoji panels split by frames. */
  function shojiRow(F, x0, x1, y0, y1, z, rnd, wins = ['win0', 'win1', 'win2', 'win3', 'win5', 'win6', 'win0', 'win1'], timber = 0xffffff) {
    const n = Math.max(1, Math.round((x1 - x0) / 1.1));
    const w = (x1 - x0) / n;
    for (let i = 0; i < n; i++) glowQuad(F, x0 + i * w, x0 + (i + 1) * w, y0, y1, z, rnd.pick(wins), rnd.chance(0.2) ? 0xd8b898 : rnd.chance(0.4) ? HOT : 0xffffff);
    for (let i = 0; i <= n; i++) F.box(mat.woodDark, x0 + i * w, y0, z + 0.03, 0.07, y1 - y0, 0.06, timber, { fine: false, cast: false, faces: FACE.px | FACE.nx | FACE.pz });
    F.box(mat.woodDark, (x0 + x1) / 2, y0 - 0.06, z + 0.03, x1 - x0 + 0.07, 0.07, 0.09, timber, { cast: false, grain: true });
    F.box(mat.woodDark, (x0 + x1) / 2, y1, z + 0.03, x1 - x0 + 0.07, 0.07, 0.09, timber, { cast: false, grain: true });
  }

  // ---------- shared pieces ----------
  /** Exposed timber on a plain wall facing +z, `len` wide: rails at the sills, studs between, namako tiles below. */
  function framing(G, B, len, z, namako) {
    const flat = (mt, x0, x1, y0, y1, dz, col, o = S) => G.quad(mt, [x0, y0, dz], [x1, y0, dz], [x1, y1, dz], [x0, y1, dz], col, o);
    const half = len / 2;
    for (let f = 1; f < B.floors; f++) flat(mat.woodDark, -half, half, B.h0 + (f - 1) * B.hu + 0.68, B.h0 + (f - 1) * B.hu + 0.8, z, B.timber);
    flat(mat.woodDark, -half, half, B.H - 0.5, B.H - 0.36, z, B.timber);
    const base = namako ? 1.55 : 0.3;
    const n = Math.max(2, Math.round(len / 1.75));
    for (let i = 1; i < n; i++) { const x = -half + (i * len) / n; flat(mat.woodDark, x - 0.055, x + 0.055, base, B.H - 0.1, z + 0.003, B.timber); }
    if (namako) {
      const m = Math.max(1, Math.round(len / 1.25)), w = len / m;
      for (let i = 0; i < m; i++) flat(atlas.print, -half + i * w, -half + (i + 1) * w, 0.3, 1.5, z + 0.004, 0xffffff, { cast: false, uv: uv.namako });
      flat(mat.plaster, -half, half, 1.5, 1.62, z + 0.006, 0xf2eee4);
    } else if (B.wall === 'plaster') flat(mat.woodDark, -half, half, 1.36, 1.47, z, B.timber);
  }

  function walls(F, B) {
    const { bw, zf, zb, H, wall, wallColor, h0 } = B;
    const side = (mt, col, y0, y1) => {
      const x = bw / 2;
      F.quad(mt, [-x, y0, zb], [-x, y0, zf], [-x, y1, zf], [-x, y1, zb], col, { grain: false });
      F.quad(mt, [x, y0, zf], [x, y0, zb], [x, y1, zb], [x, y1, zf], col);
      F.quad(mt, [x, y0, zb], [-x, y0, zb], [-x, y1, zb], [x, y1, zb], col);
    };
    if (wall === 'wainscot') {
      side(mat.wood, B.sidingColor, 0.3, 1.45);
      side(mat.plaster, wallColor, 1.45, H);
    } else side(wall === 'wood' ? mat.wood : mat.plaster, wall === 'wood' ? B.sidingColor : wallColor, 0.3, H);
    // timber frame on the sides
    for (const s of [1, -1]) {
      const x = (s * bw) / 2;
      for (const z of [zf, zb]) F.box(mat.woodDark, x, 0.2, z, 0.18, H - 0.2, 0.18, B.timber, { faces: FACE.sides });
      const mid = (zf + zb) / 2;
      F.box(mat.woodDark, x, h0 - 0.12, mid, 0.09, 0.2, zf - zb, B.timber, { fine: false, cast: false, grain: true });
      if (B.floors > 1) F.box(mat.woodDark, x, H - 0.16, mid, 0.09, 0.16, zf - zb, B.timber, { cast: false, grain: true });
      if (wall === 'wood') {
        const n = Math.floor((zf - zb) / 0.55);
        for (let i = 1; i < n; i++) F.box(mat.woodDark, x + s * 0.02, 0.3, zb + (i * (zf - zb)) / n, 0.035, H - 0.3, 0.06, B.timber, { fine: true, cast: false, faces: s > 0 ? FACE.px : FACE.nx });
      } else if (wall === 'wainscot') {
        F.box(mat.woodDark, x, 1.42, mid, 0.08, 0.1, zf - zb, B.timber, { fine: true, cast: false, grain: true });
      }
    }
    if (wall !== 'wood') {
      const namako = wall === 'plaster' && B.namako;
      for (const s of [1, -1]) framing(F.sub((s * bw) / 2, 0, (zf + zb) / 2, (s * Math.PI) / 2), B, zf - zb, 0.018, namako);
      framing(F.sub(0, 0, zb, Math.PI), B, bw, 0.018, namako);
    } else {
      for (let f = 1; f < B.floors; f++) framing(F.sub(0, 0, zb, Math.PI), B, bw, 0.018, false);
    }
  }

  /** A small framed shoji window on the +z face of frame G. */
  function plainWindow(G, B, x, y, w, rnd) {
    glowQuad(G, x - w / 2, x + w / 2, y, y + 0.85, 0.014, rnd.pick(['win0', 'win6', 'win1', 'win3']), rnd.chance(0.3) ? 0x9a8270 : rnd.chance(0.55) ? HOT : 0xffffff);
    for (let i = 0; i <= 3; i++) G.box(mat.woodDark, x - w / 2 + (i * w) / 3, y, 0.05, 0.045, 0.85, 0.03, B.timber, { fine: true, cast: false, faces: FACE.pz });
    G.box(mat.woodDark, x, y - 0.07, 0.06, w + 0.14, 0.08, 0.1, B.timber, { fine: true, cast: false });
    G.box(mat.woodDark, x, y + 0.85, 0.08, w + 0.24, 0.07, 0.16, B.timber, { fine: true, cast: false });
  }

  /** Creeper climbing a wall that faces +z, from the ground at x0. */
  function creeper(G, x0, spread, height, rnd) {
    for (let i = 0; i < 30; i++) {
      const t = rnd(), y = 0.3 + t * t * height, x = x0 + rnd.float(-spread, spread) * (1 - t * 0.6), r = rnd.float(0.13, 0.27);
      const z = 0.028 + rnd() * 0.012;
      G.quad(mat.moss, [x - r, y, z], [x, y - r, z], [x + r, y, z], [x, y + r, z], rnd.pick([0x4a6a26, 0x62863a, 0x35521c]), D);
    }
  }
  /** What piles up along a blank wall that faces +z: casks, crates, stacked wood, a climbing plant. */
  function wallFoot(G, span, rnd, p) {
    if (!rnd.chance(p)) return;
    const x = rnd.float(-span, span), roll = rnd();
    if (roll < 0.22) { props.barrel(G, x, 0, 0.42, 0.34, 0.8, 0xc8a890); if (rnd.chance(0.5)) props.barrel(G, x + 0.75, 0, 0.4, 0.28, 0.66, 0xb89880); }
    else if (roll < 0.42) { props.crate(G, x, 0, 0.34, 0.6, rnd.float(-0.2, 0.2)); props.crate(G, x + 0.66, 0, 0.32, 0.5, rnd.float(-0.3, 0.3)); props.crate(G, x + 0.2, 0.46, 0.34, 0.45, rnd.float(-0.4, 0.4)); }
    else if (roll < 0.55) props.firewood(G, x, 0, 0.26, 1.2, 3);
    else creeper(G, x, rnd.float(0.6, 1.2), rnd.float(1.8, 3.6), rnd);
  }
  /** A tiled pent eave along a wall that faces +z, `len` wide, its top at the wall at height y. */
  function pentEave(G, B, len, y, out = 0.42) {
    const h = len / 2;
    G.quad(mat.roofTile, [-h, y, out], [h, y, out], [h, y + 0.26, 0], [-h, y + 0.26, 0], B.tile);
    G.quad(mat.woodDark, [h, y - 0.06, out], [-h, y - 0.06, out], [-h, y + 0.2, 0], [h, y + 0.2, 0], B.timber, { cast: false });
    G.box(mat.woodDark, 0, y - 0.07, out, len, 0.09, 0.05, B.timber, { cast: false, grain: true });
    G.box(mat.roofRidge, 0, y + 0.22, 0.03, len, 0.09, 0.1, B.ridge, { cast: false });
  }

  /** Windows, little pent eaves and a drain pipe on a side wall (s = +1 right, -1 left). */
  function sideDressing(F, B, s, rnd) {
    const x = (s * B.bw) / 2 + s * 0.03;
    const depth = B.zf - B.zb;
    for (let f = 0; f < B.floors; f++) {
      const n = depth > 6.2 ? 2 : 1;
      for (let k = 0; k < n; k++) {
        if (!rnd.chance(f === 0 ? 0.45 : 0.78)) continue;
        const y = (f === 0 ? 1.2 : B.h0 + (f - 1) * B.hu + 0.82), w = rnd.float(0.7, 1.3);
        const z = B.zb + (depth * (k + rnd.float(0.3, 0.7))) / n;
        plainWindow(F.sub(x, 0, z, (s * Math.PI) / 2), B, 0, y, w, rnd);
      }
    }
    const G = F.sub((s * B.bw) / 2, 0, (B.zf + B.zb) / 2, (s * Math.PI) / 2);
    for (let f = 1; f < B.floors; f++) if (rnd.chance(f === 1 ? 0.75 : 0.55)) pentEave(G, B, depth - 0.4, B.h0 + (f - 1) * B.hu - 0.14, 0.38);
    wallFoot(G, depth * 0.3, rnd, 0.3);
    if (rnd.chance(0.3)) F.tube(mat.bronze, [[x + s * 0.05, B.H - 0.2, B.zf - 0.3], [x + s * 0.09, 1.4, B.zf - 0.3], [x + s * 0.12, 0.3, B.zf - 0.3]], 0.05, 0.05, 5, 0xc0c8b0, D);
  }

  // ---------- ground floor fronts ----------
  function openShop(F, B, shop, rnd, tea) {
    const { bw, zf, h0 } = B;
    const back = zf - 2.25, inner = bw - 0.3, top = h0 - 0.2;
    const G = F.swapped(litMap);
    G.box(mat.wood, 0, 0.26, (zf + back) / 2, inner, 0.18, zf - back, 0x5a3820, { cast: false });
    // the matting under the lamps holds a warm pool of light
    F.quad(atlas.glow, [-inner * 0.46, 0.446, zf - 0.12], [inner * 0.46, 0.446, zf - 0.12], [inner * 0.46, 0.446, back + 0.1], [-inner * 0.46, 0.446, back + 0.1], [0.62, 0.46, 0.3], { cast: false, uv: uv.wallWarm });
    // back and side walls glow warmly
    F.quad(atlas.glow, [-inner / 2, 0.44, back], [inner / 2, 0.44, back], [inner / 2, top, back], [-inner / 2, top, back], [1.9, 1.6, 1.25], { cast: false, uv: uv.wallWarm });
    glowQuad(F, -inner * 0.4, inner * 0.4, 0.95, top - 0.35, back + 0.03, 'win7', [2.1, 1.8, 1.45]);
    for (const s of [1, -1]) {
      const x = (s * inner) / 2;
      if (s < 0) F.quad(atlas.glow, [x, 0.44, zf], [x, 0.44, back], [x, top, back], [x, top, zf], [1.15, 0.9, 0.66], { cast: false, uv: uv.wallWarm });
      else F.quad(atlas.glow, [x, 0.44, back], [x, 0.44, zf], [x, top, zf], [x, top, back], [1.15, 0.9, 0.66], { cast: false, uv: uv.wallWarm });
    }
    // the ceiling catches the lamps: bright over the shelves, dim at the street
    F.quad(atlas.glow, [-inner / 2, top, back], [inner / 2, top, back], [inner / 2, top, back + 0.9], [-inner / 2, top, back + 0.9], [1.1, 0.85, 0.6], { cast: false, uv: uv.glowWarm });
    F.quad(mat.woodDark, [-inner / 2, top, back + 0.9], [inner / 2, top, back + 0.9], [inner / 2, top, zf], [-inner / 2, top, zf], 0x8a7060, { cast: false });
    // counter with stock on it
    const cw = bw * rnd.float(0.42, 0.56), cs = rnd.sign(), cx = (cs * (bw - cw - 0.5)) / 2;
    G.box(mat.woodLight, cx, 0.44, zf - 1.15, cw, 0.5, 0.42, 0x8a5a32, { cast: false });
    G.box(mat.woodLight, cx, 0.94, zf - 1.15, cw + 0.08, 0.05, 0.5, 0x3a2414, { fine: true, cast: false });
    props.goods(G, cx, 0.99, zf - 1.15, shop.goods, cw - 0.1, rnd);
    props.lantern(F, -cx * 0.8, h0 - 1.0, zf - 0.9, 0.2, 0.46, 'lanWhite', { sway: 0.015, tint: [1.9, 1.6, 1.25] });
    props.lantern(F, cx * 0.55, h0 - 0.95, zf - 1.55, 0.18, 0.42, 'lanAmber', { sway: 0.012, tint: [1.8, 1.5, 1.2] });
    // lamplight lying on the shop floor and spilling over the step
    for (const [z, y, r] of [[zf - 1.0, 0.4, 1.5], [zf + 0.85, 0, 2.3]]) { const q = F.world(0, y, z); pools.push({ x: q[0], y: q[1], z: q[2], r, color: 0xffd8b0 }); }
    // strings of dried goods under the beam
    if (rnd.chance(0.5)) for (let i = 0; i < 7; i++) {
      const x = -inner / 2 + 0.3 + (i * (inner - 0.6)) / 6;
      F.box(mat.woodDark, x, top - 0.45, zf - 0.55, 0.012, 0.45, 0.012, 0xd8c090, D);
      G.blob(mat.plain, x, top - 0.52, zf - 0.55, 0.07, 0.12, 0.07, rnd.pick([0xc86a20, 0x8a5a30, 0xd8b868, 0xa03820]), D);
    }
    // sliding lattice half-closed on the far side
    const lx = -cs * (bw / 2 - 0.12), lw = bw * 0.2;
    slats(F, Math.min(lx, lx + cs * lw), Math.max(lx, lx + cs * lw), 0.46, 2.3, zf - 0.07, 0.11, B.timber, 0.035);
    // posts
    for (const x of [-bw / 2 + 0.08, bw / 2 - 0.08, -cs * (bw / 2 - 0.12 - lw)]) F.box(mat.woodDark, x, 0.3, zf, 0.15, h0 - 0.3, 0.15, B.timber);
    F.box(mat.woodDark, 0, 2.36, zf, bw, 0.14, 0.12, B.timber, { grain: true });
    // latticed transom
    if (h0 - 2.5 > 0.3) {
      glowQuad(F, -bw / 2 + 0.15, bw / 2 - 0.15, 2.5, h0 - 0.2, zf - 0.08, 'glowDim');
      slats(F, -bw / 2 + 0.15, bw / 2 - 0.15, 2.5, h0 - 0.2, zf - 0.03, 0.22, B.timber, 0.03);
    }
    // stepped display out front
    const dw = bw * 0.44, dx = cs * (bw / 2 - dw / 2 - 0.2);
    if (!tea) {
      F.box(mat.woodDark, dx, 0.0, zf + 0.34, dw, 0.34, 0.34, B.timber, { cast: true });
      F.box(mat.woodDark, dx, 0.0, zf + 0.06, dw, 0.56, 0.26, B.timber, { cast: true });
      props.goods(G, dx, 0.34, zf + 0.34, shop.goods, dw - 0.06, rnd);
      props.goods(G, dx, 0.56, zf + 0.07, rnd.chance(0.5) ? shop.goods : 'jars', dw - 0.1, rnd);
    }
    const v = F.world(cx, 0.44, zf - 1.75);
    spots.add({ type: 'vendor', position: v, yaw: F.yaw });
    if (rnd.chance(0.75)) spots.add({ type: 'shop', position: F.world(tea ? 0 : -dx * 0.6, 0, zf + (tea ? 0.5 : 1.15)), yaw: F.yaw + Math.PI });
  }

  function koshiFront(F, B, rnd) {
    const { bw, zf, h0 } = B;
    const doorSide = rnd.sign(), dw = 1.45, dx = (doorSide * (bw - dw - 0.3)) / 2;
    const a = doorSide > 0 ? -bw / 2 + 0.12 : dx + dw / 2 + 0.14, b = doorSide > 0 ? dx - dw / 2 - 0.14 : bw / 2 - 0.12;
    const red = rnd.chance(0.35) ? 0xffb8a0 : B.timber;
    // wall behind
    F.quad(mat.wood, [-bw / 2, 0.3, zf - 0.14], [bw / 2, 0.3, zf - 0.14], [bw / 2, h0, zf - 0.14], [-bw / 2, h0, zf - 0.14], 0x8a6a50);
    shojiRow(F, a + 0.05, b - 0.05, 0.72, 2.24, zf - 0.11, rnd, undefined, red);
    slats(F, a, b, 0.66, 2.34, zf + 0.04, rnd.pick([0.12, 0.15, 0.19]), red);
    F.box(mat.wood, (a + b) / 2, 0.3, zf + 0.02, b - a, 0.38, 0.1, B.sidingColor, { cast: false, grain: true });
    // door
    glowQuad(F, dx - dw / 2, dx + dw / 2, 0.4, 2.3, zf - 0.09, rnd.pick(['win0', 'win1', 'win3']));
    slats(F, dx - dw / 2, dx + dw / 2, 0.36, 2.32, zf - 0.02, 0.24, B.timber, 0.035);
    for (const x of [dx - dw / 2 - 0.08, dx, dx + dw / 2 + 0.08]) F.box(mat.woodDark, x, 0.3, zf + 0.02, x === dx ? 0.07 : 0.14, 2.05, x === dx ? 0.08 : 0.15, B.timber);
    F.box(mat.woodDark, 0, 2.36, zf + 0.03, bw, 0.15, 0.14, B.timber, { grain: true });
    F.box(mat.stone, dx, 0.0, zf + 0.3, dw + 0.2, 0.3, 0.45, 0xffffff, { cast: false });
    // transom of small slats
    if (h0 - 2.5 > 0.28) {
      glowQuad(F, -bw / 2 + 0.2, bw / 2 - 0.2, 2.52, h0 - 0.16, zf - 0.1, 'glowDim', 0xd0a890);
      slats(F, -bw / 2 + 0.2, bw / 2 - 0.2, 2.52, h0 - 0.16, zf - 0.02, 0.2, B.timber, 0.03);
    }
    // inu-yarai: curved bamboo skirt guarding the wall
    if (rnd.chance(0.5)) {
      const n = Math.floor((b - a) / 0.16);
      for (let i = 0; i <= n; i++) {
        const x = a + (i * (b - a)) / n;
        F.beam(mat.woodLight, [x, 0.02, zf + 0.5], [x, 0.4, zf + 0.34], 0.04, 0.025, 0xc8a868, { fine: true, cast: false, ends: false });
        F.beam(mat.woodLight, [x, 0.4, zf + 0.34], [x, 0.62, zf + 0.08], 0.04, 0.025, 0xc8a868, { fine: true, cast: false, ends: false });
      }
      F.beam(mat.woodDark, [a, 0.4, zf + 0.36], [b, 0.4, zf + 0.36], 0.04, 0.05, 0xffffff, D);
    } else if (rnd.chance(0.5)) props.bench(F, (a + b) / 2, 0, zf + 0.38, Math.min(1.9, b - a - 0.2), 0, rnd.chance(0.4));
    B.doorX = dx; B.doorW = dw;
  }

  function shojiFront(F, B, rnd) {
    const { bw, zf, h0 } = B;
    F.quad(mat.wood, [-bw / 2, 0.3, zf - 0.14], [bw / 2, 0.3, zf - 0.14], [bw / 2, h0, zf - 0.14], [-bw / 2, h0, zf - 0.14], B.sidingColor);
    shojiRow(F, -bw / 2 + 0.3, bw / 2 - 0.3, 0.55, 2.28, zf - 0.06, rnd);
    F.box(mat.wood, 0, 0.22, zf + 0.22, bw - 0.2, 0.14, 0.55, 0xc8a080, { cast: false, grain: true });
    for (let i = 0; i <= 3; i++) F.box(mat.stone, -bw / 2 + 0.35 + (i * (bw - 0.7)) / 3, 0, zf + 0.35, 0.22, 0.22, 0.22, 0xffffff, D);
    F.box(mat.woodDark, 0, 2.38, zf + 0.02, bw, 0.14, 0.13, B.timber, { grain: true });
    if (rnd.chance(0.6)) spots.add({ type: 'sit', position: F.world(rnd.float(-bw * 0.3, bw * 0.3), 0.36, zf + 0.3), yaw: F.yaw, pose: 'sit' });
    B.doorX = 0; B.doorW = 1.4;
  }

  function doorFront(F, B, rnd) {
    const { bw, zf, h0 } = B;
    const col = B.wall === 'wood' ? B.sidingColor : B.wallColor;
    F.quad(B.wall === 'wood' ? mat.wood : mat.plaster, [-bw / 2, 0.3, zf - 0.02], [bw / 2, 0.3, zf - 0.02], [bw / 2, h0, zf - 0.02], [-bw / 2, h0, zf - 0.02], col);
    const dx = rnd.float(-0.6, 0.6), dw = 1.7;
    for (const s of [1, -1]) {
      for (let i = 0; i < 4; i++) F.box(mat.wood, dx + s * (0.11 + i * 0.205), 0.32, zf + 0.01, 0.19, 1.95, 0.05, i % 2 ? 0x8a6450 : 0xa07860, { cast: false });
      for (const y of [0.6, 1.3, 1.98]) F.box(mat.lacquerBlack, dx + s * 0.43, y, zf + 0.05, 0.82, 0.07, 0.015, 0x9a9088, D);
      F.blob(mat.bronze, dx + s * 0.13, 1.15, zf + 0.08, 0.055, 0.055, 0.03, 0xffd8a0, D);
    }
    for (const x of [dx - dw / 2 - 0.06, dx + dw / 2 + 0.06]) F.box(mat.woodDark, x, 0.3, zf + 0.03, 0.16, 2.1, 0.14, B.timber);
    F.box(mat.woodDark, dx, 2.3, zf + 0.04, dw + 0.4, 0.2, 0.18, B.timber, { grain: true });
    F.box(mat.stone, dx, 0.0, zf + 0.25, dw + 0.3, 0.3, 0.42, 0xffffff, { cast: false });
    for (const s of [1, -1]) {
      const wx = dx + s * (dw / 2 + 0.9);
      if (Math.abs(wx) > bw / 2 - 0.6) continue;
      glowQuad(F, wx - 0.45, wx + 0.45, 1.15, 2.05, zf + 0.0, rnd.pick(['win6', 'win0']), 0xc8b0a0);
      slats(F, wx - 0.45, wx + 0.45, 1.15, 2.05, zf + 0.05, 0.13, B.timber);
      F.box(mat.woodDark, wx, 2.05, zf + 0.09, 1.1, 0.08, 0.2, B.timber, { fine: true });
      F.box(mat.woodDark, wx, 1.07, zf + 0.06, 1.05, 0.08, 0.14, B.timber, { fine: true });
    }
    B.doorX = dx; B.doorW = dw;
  }

  // ---------- upper floors ----------
  function upperWallQuad(F, B, y0, y1, z, mt = mat.plaster, col = B.wallColor) {
    F.quad(mt, [-B.bw / 2, y0, z], [B.bw / 2, y0, z], [B.bw / 2, y1, z], [-B.bw / 2, y1, z], col);
  }
  function upper(F, B, f, style, rnd) {
    const { bw, zf, hu, h0 } = B;
    const y = h0 + (f - 1) * hu, top = y + hu;
    const z = zf - 0.02;
    const wmt = B.wall === 'wood' ? mat.wood : mat.plaster, wcol = B.wall === 'wood' ? B.sidingColor : B.wallColor;
    F.box(mat.woodDark, 0, y - 0.1, zf, bw + 0.12, 0.2, 0.16, B.timber, { grain: true });
    F.box(mat.woodDark, 0, top - 0.14, zf - 0.02, bw + 0.06, 0.15, 0.14, B.timber, { grain: true });
    for (const s of [1, -1]) F.box(mat.woodDark, (s * bw) / 2, y, zf, 0.17, hu, 0.17, B.timber);

    if (style === 'balcony') {
      upperWallQuad(F, B, y, top, z - 0.1, mat.wood, 0x907060);
      shojiRow(F, -bw / 2 + 0.25, bw / 2 - 0.25, y + 0.16, y + hu - 0.45, z - 0.06, rnd, undefined, B.timber);
      const out = 0.72;
      F.box(mat.wood, 0, y - 0.06, zf + out / 2, bw + 0.2, 0.11, out, 0xa88870, { grain: true });
      for (let i = 0; i <= 4; i++) F.beam(mat.woodDark, [-bw / 2 + 0.2 + (i * (bw - 0.4)) / 4, y - 0.42, zf], [-bw / 2 + 0.2 + (i * (bw - 0.4)) / 4, y - 0.08, zf + out - 0.08], 0.09, 0.11, B.timber, { fine: true, cast: false, ends: false });
      const rc = rnd.chance(0.3) ? mat.lacquer : mat.woodDark;
      const n = Math.max(2, Math.round(bw / 1.3));
      for (let i = 0; i <= n; i++) F.box(rc, -bw / 2 - 0.05 + (i * (bw + 0.1)) / n, y + 0.05, zf + out - 0.05, 0.08, 0.95, 0.08, 0xffffff, { cast: false, faces: FACE.noBottom });
      for (const ry of [0.95, 0.62]) F.box(rc, 0, y + ry, zf + out - 0.05, bw + 0.3, 0.06, 0.07, 0xffffff, { cast: ry > 0.9, grain: true });
      for (const s of [1, -1]) {
        for (const ry of [0.95, 0.62]) F.box(rc, s * (bw / 2 + 0.06), y + ry, zf + out / 2 - 0.03, 0.06, 0.055, out, 0xffffff, { fine: true, cast: false, grain: true });
      }
      const m = Math.floor(bw / 0.24);
      for (let i = 0; i < m; i++) F.box(rc, -bw / 2 + 0.12 + i * 0.24, y + 0.05, zf + out - 0.05, 0.04, 0.58, 0.035, 0xffffff, { fine: true, cast: false, faces: FACE.sides });
      const roll = rnd();
      if (roll < 0.25) { // a futon airing over the rail
        const fx = rnd.float(-bw * 0.25, bw * 0.25), col = rnd.pick([0xb03428, 0x2c4a7a, 0xe0d8c8, 0x7a8a50]);
        F.quad(atlas.cloth, [fx - 0.55, y + 0.3, zf + out + 0.03], [fx + 0.55, y + 0.3, zf + out + 0.03], [fx + 0.55, y + 1.02, zf + out + 0.02], [fx - 0.55, y + 1.02, zf + out + 0.02], col, { uv: uv.white, cast: false, sway: [0.02, 0.02, 0, 0] });
        F.quad(atlas.cloth, [fx - 0.55, y + 1.02, zf + out + 0.02], [fx + 0.55, y + 1.02, zf + out + 0.02], [fx + 0.55, y + 1.02, zf + out - 0.16], [fx - 0.55, y + 1.02, zf + out - 0.16], col, { uv: uv.white, cast: false });
      } else if (roll < 0.55) {
        props.potPlant(F, rnd.float(-bw * 0.35, bw * 0.35), y + 0.05, zf + 0.35, rnd.int(0, 99), 0.85);
      }
      if (rnd.chance(0.45)) spots.add({ type: 'sit', position: F.world(rnd.float(-bw * 0.3, bw * 0.3), y + 0.06, zf + 0.34), yaw: F.yaw, pose: 'sit', balcony: true });
      if (rnd.chance(0.5)) for (const s of [1, -1]) props.lantern(F, s * (bw / 2 - 0.3), y + hu - 0.75, zf + 0.45, 0.16, 0.38, B.lan, {});
    } else if (style === 'mushiko') {
      upperWallQuad(F, B, y, top, z, wmt, wcol);
      const nWin = bw > 7.5 ? 2 : 1;
      for (let i = 0; i < nWin; i++) {
        const cx = nWin === 1 ? 0 : (i - 0.5) * bw * 0.48, w = Math.min(2.5, bw * (nWin === 1 ? 0.55 : 0.34));
        const y0 = y + 0.72, y1 = y + Math.min(hu - 0.5, 1.75);
        glowQuad(F, cx - w / 2, cx + w / 2, y0, y1, z + 0.006, 'glowWarm', rnd.chance(0.3) ? 0x604838 : 0xc09070);
        const n = Math.round(w / 0.24);
        for (let k = 0; k <= n; k++) F.box(mat.plaster, cx - w / 2 + (k * w) / n, y0, z + 0.07, 0.1, y1 - y0, 0.09, scaleColor(B.wallColor, 0.95), { fine: true, cast: true, faces: FACE.px | FACE.nx | FACE.pz });
        for (const [yy, hh] of [[y0 - 0.14, 0.14], [y1, 0.14]]) F.box(mat.plaster, cx, yy, z + 0.08, w + 0.36, hh, 0.14, scaleColor(B.wallColor, 1.0), { cast: false });
        for (const s of [1, -1]) F.box(mat.plaster, cx + s * (w / 2 + 0.11), y0 - 0.05, z + 0.08, 0.16, y1 - y0 + 0.1, 0.13, B.wallColor, { fine: true, cast: false });
      }
    } else if (style === 'round') {
      upperWallQuad(F, B, y, top, z, wmt, wcol);
      const cx = rnd.pick([-1, 0, 1]) * bw * 0.22, cy = y + hu * 0.5, R = 0.68;
      const r = uv[rnd.pick(['win0', 'win1', 'win3', 'win5'])];
      const bk = F.bucket(atlas.glow, { cast: false });
      const c = F.v(bk, cx, cy, z + 0.008, 0, 0, 1, (r[0] + r[2]) / 2, (r[1] + r[3]) / 2, [1, 1, 1]);
      const ring = [];
      for (let i = 0; i < 18; i++) {
        const a = (i / 18) * Math.PI * 2;
        ring.push(F.v(bk, cx + Math.cos(a) * R, cy + Math.sin(a) * R, z + 0.008, 0, 0, 1, (r[0] + r[2]) / 2 + Math.cos(a) * (r[2] - r[0]) * 0.46, (r[1] + r[3]) / 2 + Math.sin(a) * (r[3] - r[1]) * 0.46, [1, 1, 1]));
      }
      for (let i = 0; i < 18; i++) bk.tri(c, ring[i], ring[(i + 1) % 18]);
      const pts = [];
      for (let i = 0; i <= 18; i++) { const a = (i / 18) * Math.PI * 2; pts.push([cx + Math.cos(a) * R, cy + Math.sin(a) * R, z + 0.06]); }
      F.tube(mat.woodDark, pts, 0.075, 0.075, 4, B.timber, { cast: true });
      for (const k of [-0.22, 0.22]) F.box(mat.woodDark, cx + k, cy - R * 0.92, z + 0.04, 0.035, R * 1.84, 0.035, B.timber, D);
      // a narrow lattice window beside it
      const wx = cx > 0 ? -bw * 0.24 : bw * 0.24;
      glowQuad(F, wx - 0.6, wx + 0.6, y + 0.7, y + 1.7, z + 0.008, 'win6', 0xd8c0a8);
      slats(F, wx - 0.6, wx + 0.6, y + 0.7, y + 1.7, z + 0.05, 0.12, B.timber);
    } else if (style === 'shutters') {
      upperWallQuad(F, B, y, top, z, wmt, wcol);
      const n = bw > 8 ? 3 : 2;
      for (let i = 0; i < n; i++) {
        const cx = -bw / 2 + (bw * (i + 0.5)) / n, w = Math.min(1.2, bw / n - 0.7);
        const y0 = y + 0.66, y1 = y + Math.min(hu - 0.45, 1.85);
        glowQuad(F, cx - w / 2, cx + w / 2, y0, y1, z + 0.006, rnd.pick(['win0', 'win2', 'win3', 'win6']));
        F.box(mat.woodDark, cx, y0 - 0.08, z + 0.08, w + 0.2, 0.08, 0.18, B.timber, { cast: false });
        F.box(mat.woodDark, cx, y1, z + 0.05, w + 0.2, 0.1, 0.12, B.timber, { cast: false });
        for (const s of [1, -1]) {
          F.box(mat.woodDark, cx + s * (w / 2 + 0.04), y0, z + 0.04, 0.08, y1 - y0, 0.08, B.timber, { cast: false, faces: FACE.sides });
          if (rnd.chance(0.55)) { const G = F.sub(cx + s * (w / 2 + 0.08), 0, z + 0.06, s * -0.5); G.box(mat.wood, s * w * 0.22, y0, 0.03, w * 0.44, y1 - y0, 0.045, B.sidingColor, { fine: true }); }
        }
        F.box(mat.woodDark, cx, y0, z + 0.035, 0.05, y1 - y0, 0.04, B.timber, D);
      }
    } else { // lattice
      upperWallQuad(F, B, y, top, z - 0.06, wmt, wcol);
      const w = bw - rnd.float(0.9, 2.0), y0 = y + 0.52, y1 = y + Math.min(hu - 0.42, 1.95);
      shojiRow(F, -w / 2, w / 2, y0, y1, z - 0.035, rnd, undefined, B.timber);
      slats(F, -w / 2, w / 2, y0, y1, z + 0.07, rnd.pick([0.13, 0.17, 0.22]), B.timber, 0.038);
      F.box(mat.woodDark, 0, y0 - 0.14, z + 0.1, w + 0.3, 0.11, 0.22, B.timber, { grain: true });
      F.box(mat.woodDark, 0, y1 + 0.03, z + 0.08, w + 0.24, 0.1, 0.18, B.timber, { grain: true });
      if (rnd.chance(0.35)) for (const s of [1, -1]) props.potPlant(F, s * (w / 2 - 0.3), y0 - 0.03, z + 0.16, rnd.int(0, 99), 0.5);
    }
  }

  /** A small lamp-lit room riding the ridge under its own bright little roof. y = 0 at the ridge. */
  function lookout(L, rnd) {
    const g = rnd.pick([GLAZE.jade, GLAZE.red, GLAZE.silver, GLAZE.terra, GLAZE.ochre]);
    L.box(mat.plaster, 0, -1.5, 0, 2.3, 3.0, 2.3, rnd.pick([0xf2eee4, 0xd8c098, 0xb03a22]));
    L.box(mat.wood, 0, 0.3, 0, 2.75, 0.12, 2.75, 0x8a5038);
    for (let s = 0; s < 4; s++) {
      const F = L.sub(0, 0, 0, (s * Math.PI) / 2);
      glowQuad(F, -0.82, 0.82, 0.55, 1.3, 1.162, rnd.pick(['win0', 'win1', 'win3']), HOT);
      for (const x of [-0.84, 0, 0.84]) F.box(mat.woodDark, x, 0.5, 1.18, 0.07, 0.86, 0.05, 0xffffff, { fine: true, cast: false, faces: FACE.px | FACE.nx | FACE.pz });
      F.box(mat.lacquer, 0, 0.72, 1.34, 2.72, 0.07, 0.07, 0xffffff, { cast: false });
    }
    roofs.roof(L, { type: 'pyramid', w: 3.5, d: 3.5, y: 1.45, rise: 1.25, lift: 0.3, thick: 0.1, ns: 4, nu: 3, finial: 'oni', tileColor: g.tile, ridgeColor: g.ridge, ridgeScale: 0.75, woodMat: mat.lacquer, woodColor: 0xc8b0b0 });
  }

  // ---------- the top roof ----------
  function topRoof(F, B, rnd, hero) {
    const { bw, zf, zb, H } = B;
    const ov = rnd.float(0.55, 0.8);
    const G = F.sub(0, 0, (zf + zb) / 2);
    const dd = zf - zb;
    const r = rnd();
    let type = r < 0.56 ? 'irimoya' : r < 0.84 ? 'gable' : 'hip';
    let ridge = 'x';
    if (rnd.chance(type === 'gable' ? 0.5 : 0.22)) ridge = 'z';
    const w = bw + ov * 2 - (ridge === 'z' ? 0.2 : 0), d = dd + ov * 2 - 0.1;
    const span = ridge === 'x' ? d : w;
    const main = ridge === 'x' ? FRONT : LEFT | RIGHT;
    const info = roofs.roof(G, {
      type, ridge, w, d, y: H, rise: span * rnd.float(0.25, 0.4), tileColor: B.tile, ridgeColor: B.ridge, woodColor: B.timber,
      ribs: hero ? main : 0, caps: hero ? FRONT | LEFT | RIGHT : main, raft: hero ? FRONT | LEFT | RIGHT : FRONT,
      finial: rnd.chance(0.75) ? 'oni' : 'none', gableColor: B.wall === 'wood' ? 0xe6dccb : B.wallColor,
    });
    // things that break the roofline: a lamp-lit lookout, a smoke louvre, a drying deck
    const roll = rnd();
    const at2 = (along, across, y) => (ridge === 'x' ? [along, y, across] : [across, y, along]);
    const half = info.ridgeLen / 2;
    if (roll < 0.11 && B.floors > 1 && half > 0.9) {
      const k = rnd.float(-1, 1) * Math.max(0, half - 1.5);
      const [px, , pz] = at2(k, 0, 0);
      lookout(G.sub(px, info.ridgeY, pz), rnd);
    } else if (roll < 0.25 && half > 1.2) {
      const [px, , pz] = at2(rnd.float(-0.5, 0.5) * half, 0, 0);
      const L = G.sub(px, info.ridgeY, pz, ridge === 'x' ? 0 : Math.PI / 2);
      L.box(mat.woodDark, 0, -0.25, 0, 1.7, 0.75, 0.75, B.timber);
      for (const s of [1, -1]) L.quad(atlas.glow, [-0.65 * s, 0.14, 0.381 * s], [0.65 * s, 0.14, 0.381 * s], [0.65 * s, 0.4, 0.381 * s], [-0.65 * s, 0.4, 0.381 * s], HOT, { cast: false, uv: uv.glowDim });
      roofs.roof(L, { type: 'gable', w: 2.2, d: 1.4, y: 0.52, rise: 0.42, lift: 0.1, thick: 0.08, ns: 2, nu: 2, finial: 'none', tileColor: B.tile, ridgeColor: B.ridge, ridgeScale: 0.6, woodColor: B.timber, gableColor: B.wallColor });
    } else if (roll < 0.34 && ridge === 'x' && B.floors > 1) {
      // monohoshi: a timber deck stood off the back or front slope, hung with washing
      const s = rnd.sign(), z = s * d * 0.2, y = H + (info.ridgeY - H) * 0.82;
      const dw = Math.min(3.4, w * 0.45), x = rnd.float(-0.18, 0.18) * w;
      G.box(mat.wood, x, y, z, dw, 0.1, 1.7, 0xb08868, { faces: FACE.all });
      for (const sx of [1, -1]) for (const sz of [1, -1]) G.box(mat.woodDark, x + sx * (dw / 2 - 0.08), H + 0.1, z + sz * 0.75, 0.09, y - H - 0.1, 0.09, B.timber, { cast: false });
      for (const sz of [1, -1]) G.box(mat.woodDark, x, y + 0.6, z + sz * 0.83, dw, 0.06, 0.06, B.timber, { cast: false });
      props.laundry(G, x - dw / 2 + 0.12, z, x + dw / 2 - 0.12, z, y - 0.1, rnd);
    }

    // top plate under the rafters
    F.box(mat.woodDark, 0, H - 0.06, (zf + zb) / 2, bw + 0.2, 0.2, dd + 0.2, B.timber, { cast: false });
    if (rnd.chance(0.14)) {
      // on the ridge itself: hips and pyramids have a short one, or none
      const reach = Math.max(0, info.ridgeLen / 2 - 0.3);
      const at = ridge === 'x' ? rnd.float(-1.2, 1.2) : rnd.float(-1, 1);
      const s = Math.max(-reach, Math.min(reach, at));
      spots.add({ type: 'cat', position: G.world(ridge === 'x' ? s : 0, info.ridgeY + 0.3, ridge === 'x' ? 0 : s), yaw: rnd.float(0, 6.28) });
    }
    return info;
  }

  // ---------- kura storehouse ----------
  function kura(F, lot, rnd, hero, glaze) {
    const W = lot.w / 2, Dd = lot.d / 2;
    const bw = lot.w - rnd.float(0.5, 0.9), zf = Dd - rnd.float(0.45, 0.8), zb = -Dd + rnd.float(0.2, 0.5), dd = zf - zb;
    const H = lot.floors > 1 ? rnd.float(5.0, 5.8) : rnd.float(3.3, 3.9);
    const black = rnd.chance(0.3);
    const wc = black ? 0x55555c : rnd.pick([0xf2eee4, 0xeae2d0, 0xf0e8da]);
    const mid = (zf + zb) / 2;
    F.box(mat.stone, 0, -1.7, mid, bw + 0.3, 2.1, dd + 0.3, 0xffffff);
    F.box(mat.plaster, 0, 0.4, mid, bw, H - 0.4, dd, wc);
    // namako kabe: diamond tiles round the base
    const nh = rnd.float(1.15, 1.5);
    const band = (G, len, off) => {
      const n = Math.max(1, Math.round(len / nh));
      const w = len / n;
      for (let i = 0; i < n; i++) G.quad(atlas.print, [-len / 2 + i * w, 0.4, off], [-len / 2 + (i + 1) * w, 0.4, off], [-len / 2 + (i + 1) * w, 0.4 + nh, off], [-len / 2 + i * w, 0.4 + nh, off], 0xffffff, { cast: false, uv: uv.namako });
      G.box(mat.plaster, 0, 0.4 + nh, off + 0.04, len + 0.12, 0.13, 0.1, 0xf2eee4, { cast: false });
    };
    band(F.sub(0, 0, zf, 0), bw, 0.012);
    band(F.sub(bw / 2, 0, mid, Math.PI / 2), dd, 0.012);
    band(F.sub(-bw / 2, 0, mid, -Math.PI / 2), dd, 0.012);
    // thick door with iron studs
    const dx = rnd.float(-bw * 0.18, bw * 0.18);
    F.box(mat.plaster, dx, 0.4, zf + 0.08, 2.0, 2.25, 0.16, black ? 0x3c3c42 : 0xf5f1e8);
    F.box(mat.lacquerBlack, dx, 0.45, zf + 0.17, 1.45, 1.95, 0.05, 0xc0b0a8, { cast: false });
    for (const s of [1, -1]) for (let i = 0; i < 4; i++) F.blob(mat.bronze, dx + s * 0.45, 0.75 + i * 0.45, zf + 0.21, 0.04, 0.04, 0.025, 0xd8c8a0, D);
    F.box(mat.lacquerBlack, dx, 0.45, zf + 0.205, 0.05, 1.95, 0.02, 0xffffff, D);
    F.box(mat.stone, dx, 0, zf + 0.34, 2.2, 0.42, 0.45, 0xffffff, { cast: false });
    // hood over the door
    const hood = F.sub(dx, 0, zf + 0.02, 0);
    roofs.lean(hood, { w: 2.7, depth: 0.85, y: 2.7, rise: 0.36, tileColor: glaze.tile, ridgeColor: glaze.ridge, caps: hero, raft: hero });
    // high shuttered windows
    if (lot.floors > 1) for (const s of [1, -1]) {
      const x = s * bw * 0.24, y = H - 1.55;
      F.box(mat.plaster, x, y - 0.12, zf + 0.06, 1.15, 1.05, 0.12, black ? 0x3c3c42 : 0xfaf6ee);
      glowQuad(F, x - 0.34, x + 0.34, y + 0.06, y + 0.74, zf + 0.125, 'glowWarm', 0x8a6850);
      for (let i = -1; i <= 1; i++) F.box(mat.lacquerBlack, x + i * 0.18, y + 0.06, zf + 0.15, 0.045, 0.68, 0.03, 0xffffff, D);
      for (const t of [1, -1]) { const G = F.sub(x + t * 0.52, 0, zf + 0.12, t * -0.75); G.box(mat.plaster, t * 0.22, y - 0.02, 0.04, 0.44, 0.86, 0.09, black ? 0x50505a : 0xe8e2d4, { fine: true }); G.box(mat.lacquerBlack, t * 0.22, y + 0.06, 0.09, 0.34, 0.7, 0.015, 0x9a9090, D); }
    }
    // stepped plaster cornice and a gable roof
    for (let i = 0; i < 2; i++) F.box(mat.plaster, 0, H - 0.3 + i * 0.16, mid, bw + 0.14 + i * 0.16, 0.17, dd + 0.14 + i * 0.16, wc, { cast: false });
    const ridge = rnd.chance(0.55) ? 'z' : 'x';
    const G = F.sub(0, 0, mid);
    const w = bw + 0.8, d = dd + 0.8;
    roofs.roof(G, { type: 'gable', ridge, w, d, y: H + 0.05, rise: (ridge === 'x' ? d : w) * 0.27, lift: 0.12, curve: 0.35, thick: 0.24, tileColor: glaze.tile, ridgeColor: glaze.ridge, woodMat: mat.plaster, woodColor: wc, caps: hero ? 15 : FRONT, ribs: hero ? (ridge === 'x' ? FRONT : LEFT | RIGHT) : 0, gableColor: wc, gegyoColor: black ? 0xffffff : 0x50403a, hafuMat: mat.plaster, hafuColor: wc });
    if (ridge === 'z') {
      F.quad(atlas.print, [-0.42, H + 0.35, zf + 0.2], [0.42, H + 0.35, zf + 0.2], [0.42, H + 1.19, zf + 0.2], [-0.42, H + 1.19, zf + 0.2], 0xffffff, { cast: false, uv: uv.crest });
    }
    if (rnd.chance(0.7)) props.rainTub(F, (bw / 2 - 0.55) * rnd.sign(), 0, zf + 0.5, 3);
    for (let i = 0; i < rnd.int(0, 3); i++) props.crate(F, (bw / 2 - 0.5 - i * 0.62) * (dx > 0 ? -1 : 1), 0, zf + 0.38, rnd.float(0.45, 0.6), rnd.float(-0.2, 0.2));
  }

  // ---------- house with a fenced front garden ----------
  function house(F, lot, B, rnd, hero) {
    const Dd = lot.d / 2;
    shojiFront(F, B, rnd);
    for (let f = 1; f < B.floors; f++) upper(F, B, f, rnd.pick(['shutters', 'mushiko', 'balcony', 'round']), rnd);
    const gx = rnd.float(-B.bw * 0.25, B.bw * 0.25), fz = Dd - 0.12;
    if (Dd - B.zf > 1.2) {
      const W = B.bw / 2 + 0.2, style = rnd.int(0, 1);
      props.fence(F, -W, fz, gx - 0.65, fz, 0, 1.15, style);
      props.fence(F, gx + 0.65, fz, W, fz, 0, 1.15, style);
      for (const s of [1, -1]) F.box(mat.woodDark, gx + s * 0.66, 0, fz, 0.16, 2.2, 0.16, B.timber);
      roofs.roof(F.sub(gx, 0, fz), { type: 'gable', w: 1.9, d: 0.9, y: 2.18, rise: 0.36, lift: 0.08, tileColor: B.tile, ridgeColor: B.ridge, caps: hero ? 3 : 1, finial: 'none', woodColor: B.timber, gableMat: mat.wood, gableColor: 0x9a7a60 });
      for (let i = 0; i < 3; i++) F.blob(mat.stone, gx + rnd.float(-0.12, 0.12), 0.03, fz - 0.35 - i * 0.45, 0.24, 0.06, 0.2, 0xd0ccc0, D, 0.4, i);
      for (let i = 0; i < rnd.int(2, 5); i++) props.potPlant(F, rnd.float(-W + 0.4, W - 0.4), 0, B.zf + 0.75, rnd.int(0, 99), rnd.float(0.8, 1.3));
      if (rnd.chance(0.5)) F.blob(mat.moss, rnd.sign() * (W - 0.8), 0.35, fz - 0.65, 0.55, 0.42, 0.5, 0x3a5a22, DC, 0.5, rnd.int(0, 99));
    }
    topRoof(F, B, rnd, hero);
    sideDressing(F, B, 1, rnd);
    sideDressing(F, B, -1, rnd);
  }

  // ---------- one lot ----------
  function lot(F, l, rnd, info) {
    const { hero, shop } = info;
    if (l.kind === 'kura') return kura(F, l, rnd, hero, info.glaze);
    const Dd = l.d / 2;
    const floors = l.floors + (info.raise ? 1 : 0);
    const isHouse = l.kind === 'house';
    const bw = l.w - rnd.float(0.25, 0.5);
    const zf = Dd - (isHouse ? rnd.float(1.6, 2.2) : rnd.float(0.55, 0.9));
    const zb = Math.max(-Dd + 0.15, zf - (l.d - rnd.float(0.6, 1.1)));
    const h0 = rnd.float(2.92, 3.14), hu = rnd.float(2.38, 2.66);
    const inn = l.kind === 'inn';
    const wall = rnd.chance(0.46) ? 'plaster' : rnd.chance(0.55) ? 'wainscot' : 'wood';
    const B = {
      bw, zf, zb, h0, hu, floors, H: h0 + (floors - 1) * hu + 0.05, wall,
      wallColor: info.wallColor, sidingColor: rnd.pick(SIDING), timber: rnd.pick(TIMBER), tile: info.glaze.tile, ridge: info.glaze.ridge,
      lan: inn ? rnd.pick(['lanYado', 'lanRed']) : shop ? shop.lan : rnd.pick(['lanRed', 'lanWhite', 'lanFest', 'lanAmber']),
      namako: (l.seed * 73) % 20 < 9,
    };
    // the plinth runs well below the ground line, so no gap opens where the street falls away to a canal
    F.box(mat.stone, 0, -1.7, (zf + zb) / 2, bw + 0.24, 2.02, zf - zb + 0.24, 0xffffff, { cast: false });
    walls(F, B);
    if (isHouse) return house(F, l, B, rnd, hero);

    // ground floor
    let ground;
    if (shop) ground = shop.style === 'tea' && rnd.chance(0.7) ? 'tea' : rnd.chance(hero ? 0.85 : 0.6) ? 'open' : 'koshi';
    else if (inn) ground = 'koshi';
    else ground = rnd.pick(['koshi', 'koshi', 'koshi', 'shoji', 'door']);
    if (ground === 'open' || ground === 'tea') openShop(F, B, shop, rnd, ground === 'tea');
    else if (ground === 'koshi') koshiFront(F, B, rnd);
    else if (ground === 'shoji') shojiFront(F, B, rnd);
    else doorFront(F, B, rnd);

    // upper floors
    const upStyle = inn ? 'balcony' : rnd.pick(['lattice', 'lattice', 'mushiko', 'balcony', 'balcony', 'shutters', 'round']);
    for (let f = 1; f < floors; f++) {
      upper(F, B, f, f > 1 && rnd.chance(0.5) ? rnd.pick(['balcony', 'lattice']) : upStyle, rnd);
      if (f > 1) roofs.lean(F.sub(0, 0, zf), { w: bw + 0.4, depth: 0.65, y: h0 + (f - 1) * hu - 0.28, rise: 0.3, tileColor: B.tile, ridgeColor: B.ridge, caps: hero, raft: hero, woodColor: B.timber });
    }

    // the lower eave (hisashi) over the front
    const depth = Math.min(Dd + 0.45 - zf, rnd.float(0.95, 1.4));
    const eaveY = h0 - rnd.float(0.26, 0.36), rise = rnd.float(0.34, 0.48);
    roofs.lean(F.sub(0, 0, zf), { w: bw + rnd.float(0.2, 0.5), depth, y: eaveY, rise, tileColor: B.tile, ridgeColor: B.ridge, caps: true, raft: hero || rnd.chance(0.5), ribs: hero, woodColor: B.timber });
    for (const s of [1, -1]) F.beam(mat.woodDark, [s * (bw / 2 - 0.1), eaveY - 0.45, zf], [s * (bw / 2 - 0.1), eaveY - 0.08, zf + depth * 0.7], 0.1, 0.12, B.timber, { fine: true, cast: false, ends: false });
    if (rnd.chance(0.1)) spots.add({ type: 'cat', position: F.world(rnd.float(-bw * 0.35, bw * 0.35), eaveY + rise * 0.45 + 0.05, zf + depth * 0.45), yaw: F.yaw + rnd.float(-1, 1) });

    // udatsu: little fire walls between neighbours
    if (floors > 1 && rnd.chance(hero ? 0.32 : 0.18)) for (const s of [1, -1]) {
      const x = s * (bw / 2 + 0.06);
      F.box(mat.plaster, x, eaveY - 0.1, zf + 0.34, 0.2, 1.35, 0.72, 0xf0ebdf);
      for (const t of [1, -1]) F.quad(mat.roofTile, t > 0 ? [x + 0.24, eaveY + 1.24, zf + 0.78] : [x - 0.24, eaveY + 1.24, zf - 0.06], t > 0 ? [x + 0.24, eaveY + 1.24, zf - 0.06] : [x - 0.24, eaveY + 1.24, zf + 0.78], t > 0 ? [x, eaveY + 1.44, zf - 0.06] : [x, eaveY + 1.44, zf + 0.78], t > 0 ? [x, eaveY + 1.44, zf + 0.78] : [x, eaveY + 1.44, zf - 0.06], B.tile);
      F.box(mat.roofRidge, x, eaveY + 1.4, zf + 0.36, 0.12, 0.12, 0.92, B.ridge, { cast: false });
    }

    // noren
    const lowY = eaveY - 0.14;
    if (shop || inn || rnd.chance(0.35)) {
      const design = inn ? 6 : shop ? shop.nor : rnd.pick([0, 4, 0, 3]);
      const nz = zf + 0.16, nh = rnd.float(0.55, 0.9);
      if (ground === 'open' || ground === 'tea') {
        const w = bw * rnd.float(0.55, 0.9);
        // short over an open shop front, so the keeper's face shows under it
        props.noren(F, rnd.float(-1, 1) * (bw - w) * 0.4, Math.min(2.42, lowY), nz, w, Math.min(nh * 0.85, 0.46), design, Math.max(3, Math.round(w / 0.8)));
      } else props.noren(F, B.doorX || 0, Math.min(2.36, lowY), nz, (B.doorW || 1.4) + 0.25, nh * 1.15, design, rnd.pick([2, 3, 4]));
    }

    // lanterns under the eave
    const lz = zf + depth - 0.2;
    if (inn) {
      const n = Math.max(3, Math.floor(bw / 1.25));
      for (let i = 0; i < n; i++) props.lantern(F, -bw / 2 + 0.45 + (i * (bw - 0.9)) / (n - 1), eaveY - 0.66, lz, 0.17, 0.4, B.lan, { tint: LAMP });
      for (let f = 1; f < floors; f++) for (let i = 0; i < 4; i++) props.lantern(F, -bw / 2 + 0.4 + (i * (bw - 0.8)) / 3, h0 + f * hu - 0.72, zf + 0.62, 0.22, 0.5, 'lanRed', { tint: LAMP, seg: 6, cord: 0.2 });
    } else {
      const roll = rnd();
      const big = shop && roll < 0.35;
      if (big) props.lantern(F, rnd.sign() * (bw / 2 - 0.42), eaveY - 1.08, lz, 0.34, 0.82, B.lan, { seg: 12, tint: LAMP });
      else if (shop || roll < 0.55) for (const s of roll < 0.3 || shop ? [1, -1] : [rnd.sign()]) props.lantern(F, s * (bw / 2 - 0.34), eaveY - 0.72, lz, 0.19, 0.45, B.lan, { tint: LAMP });
    }

    // signs
    if (shop || inn) {
      const name = inn ? '旅籠' : shop.name;
      const chars = [...name].length;
      const r = rnd();
      if (r < 0.5 && floors >= 1) { // board standing on the eave with its own little roof
        const sw = Math.min(bw * 0.5, 0.55 * chars + 0.7), sy = eaveY + rise * 0.55 + 0.34, sz = zf + depth * 0.42;
        const sx = rnd.float(-0.2, 0.2) * bw;
        F.box(mat.woodDark, sx, sy - 0.34, sz - 0.05, sw + 0.16, 0.7, 0.09, B.timber);
        sign(F, name, rnd.pick(['kanban', 'kanbanLight', 'kanban']), Math.round(sw * 2) / 2, 0.55, sx, sy + 0.01, sz + 0.004);
        F.quad(mat.woodDark, [sx - sw / 2 - 0.2, sy + 0.38, sz + 0.2], [sx + sw / 2 + 0.2, sy + 0.38, sz + 0.2], [sx + sw / 2 + 0.2, sy + 0.5, sz - 0.1], [sx - sw / 2 - 0.2, sy + 0.5, sz - 0.1], 0xffffff, { cast: false });
        F.quad(mat.woodDark, [sx + sw / 2 + 0.2, sy + 0.38, sz - 0.4], [sx - sw / 2 - 0.2, sy + 0.38, sz - 0.4], [sx - sw / 2 - 0.2, sy + 0.5, sz - 0.1], [sx + sw / 2 + 0.2, sy + 0.5, sz - 0.1], 0xffffff, { cast: false });
      }
      if (r > 0.3 || floors === 1) { // hanging sign that reads down the street
        const s = rnd.sign(), x = s * (bw / 2 - 0.12), hh = Math.max(0.9, Math.min(1.5, chars * 0.5 + 0.2));
        const top = Math.min(eaveY + rise + 1.5, floors > 1 ? h0 + 1.75 : eaveY - 0.1), by = floors > 1 ? top - hh - 0.12 : eaveY - 0.14 - hh;
        const zz = floors > 1 ? zf + 0.72 : zf + depth + 0.02;
        F.beam(mat.woodDark, [x, by + hh + 0.08, zf], [x, by + hh + 0.08, zz + 0.32], 0.06, 0.07, B.timber, { cast: false });
        F.box(mat.woodDark, x, by, zz, 0.07, hh, 0.56, B.timber);
        const st = rnd.pick(['kanban', 'kanbanLight', 'inkLight', 'banner']);
        const style = st === 'inkLight' ? 'bannerRed' : st;
        sign(F, name, style, 0.5, Math.round(hh * 4) / 4 - 0.1, x + 0.041, by + hh / 2, zz, Math.PI / 2, true);
        sign(F, name, style, 0.5, Math.round(hh * 4) / 4 - 0.1, x - 0.041, by + hh / 2, zz, -Math.PI / 2, true);
      }
    }

    // street clutter at the foot of the front
    const pz = zf + 0.36;
    if (shop && shop.sake) {
      props.taruStack(F, -(bw / 2 - 1.1) * (rnd.sign() || 1), 0, zf + 0.42, 0, 3, rnd.int(0, 3));
      props.sugidama(F, rnd.float(-1, 1), eaveY - 0.6, zf + depth - 0.25);
    }
    if (ground === 'tea') {
      const s = rnd.sign();
      props.bench(F, s * bw * 0.22, 0, zf + 0.75, 1.7, 0, true);
      if (rnd.chance(0.65)) props.parasol(F, s * (bw * 0.22 + 1.05), 0, zf + 0.62, rnd.pick([0xc22a18, 0xc22a18, 0x8a1a40, 0xd8701c]), 0.92);
      spots.add({ type: 'sit', position: F.world(s * bw * 0.22 - 0.4, 0.46, zf + 0.75), yaw: F.yaw, pose: 'sit' });
      spots.add({ type: 'tea', position: F.world(s * bw * 0.22 + 0.4, 0.46, zf + 0.75), yaw: F.yaw, pose: 'sit' });
      props.jar(F, s * bw * 0.22, 0.46, zf + 0.75, 0.55, 0x3a2a20);
    } else if (ground !== 'open') {
      const clutter = rnd();
      const sx = (rnd.sign() || 1) * (bw / 2 - 0.5);
      if (clutter < 0.14) props.rainTub(F, sx, 0, pz + 0.1, 3);
      else if (clutter < 0.26) { for (let i = 0; i < 3; i++) props.potPlant(F, sx - i * 0.34 * Math.sign(sx), 0, pz, rnd.int(0, 999), rnd.float(0.75, 1.25)); }
      else if (clutter < 0.34) { props.crate(F, sx, 0, pz, 0.55, rnd.float(-0.2, 0.2)); props.crate(F, sx, 0.4, pz, 0.45, rnd.float(-0.3, 0.3)); }
      else if (clutter < 0.42) props.andon(F, sx, 0, zf + 0.55, 1.2);
      else if (clutter < 0.48) props.broom(F, sx, 0, zf + 0.24, 0);
      else if (clutter < 0.54) props.firewood(F, sx - Math.sign(sx) * 0.4, 0, zf + 0.28, 1.1, 4);
    }
    if (rnd.chance(shop ? 0.22 : 0.1)) spots.add({ type: 'sweep', position: F.world(rnd.float(-bw * 0.3, bw * 0.3), 0, zf + 1.05), yaw: F.yaw + rnd.float(-0.8, 0.8) });
    if (shop || inn || rnd.chance(0.25)) {
      const p = F.world(rnd.float(-1, 1), 0, zf + 0.9);
      pools.push({ x: p[0], y: p[1], z: p[2], r: rnd.float(1.6, 2.6), color: rnd.pick([0xffffff, 0xffd8b0, 0xffc090]) });
    }

    topRoof(F, B, rnd, hero);
    sideDressing(F, B, 1, rnd);
    sideDressing(F, B, -1, rnd);
    // back wall: door, windows on every floor, pent eaves, a balcony with washing, clutter: seen from the alleys and above
    const G = F.sub(0, 0, zb, Math.PI);
    const BK = F.sub(0, 0, zb - 0.02, Math.PI);
    if (rnd.chance(0.75)) BK.box(mat.wood, rnd.float(-1, 1), 0.3, 0.02, 0.95, 1.95, 0.05, 0x8a6a50, D);
    for (let f = 1; f < B.floors; f++) {
      const y = B.h0 + (f - 1) * B.hu + 0.82;
      const n = bw > 6.5 ? 2 : 1;
      for (let k = 0; k < n; k++) if (rnd.chance(0.9)) plainWindow(BK, B, -bw / 2 + (bw * (k + 0.5)) / n + rnd.float(-0.4, 0.4), y, rnd.float(0.9, 1.5), rnd);
    }
    if (rnd.chance(0.6)) plainWindow(BK, B, rnd.sign() * bw * 0.3, 1.25, rnd.float(0.7, 1.1), rnd);
    const balcony = B.floors > 1 && rnd.chance(0.3);
    for (let f = 1; f < B.floors; f++) if (!(balcony && f === 1) && rnd.chance(f === 1 ? 0.8 : 0.55)) pentEave(G, B, bw - 0.3, B.h0 + (f - 1) * B.hu - 0.14);
    if (balcony) {
      const y = B.h0 + 0.02, w = Math.min(bw - 0.6, rnd.float(2.8, 4.4)), x = rnd.float(-1, 1) * (bw - w) * 0.45;
      G.box(mat.wood, x, y - 0.12, 0.33, w, 0.12, 0.66, 0x9a7a60, { faces: FACE.all, grain: true });
      for (const e of [1, -1]) {
        G.box(mat.woodDark, x + e * (w / 2 - 0.05), y, 0.62, 0.08, 0.9, 0.08, B.timber, { cast: false });
        G.beam(mat.woodDark, [x + e * (w / 2 - 0.2), y - 0.7, 0.02], [x + e * (w / 2 - 0.2), y - 0.12, 0.55], 0.08, 0.1, B.timber, { fine: true, cast: false, ends: false });
      }
      G.box(mat.woodDark, x, y + 0.78, 0.62, w, 0.09, 0.08, B.timber, { cast: false, grain: true });
      props.laundry(G, x - w / 2 + 0.15, 0.48, x + w / 2 - 0.15, 0.48, y - 0.3, rnd);
    }
    wallFoot(G, bw * 0.3, rnd, 0.45);
  }

  return { lot, sign, glowQuad, slats, shojiRow };
}

export { PLASTER, SIDING, TIMBER, HOT, LAMP };
