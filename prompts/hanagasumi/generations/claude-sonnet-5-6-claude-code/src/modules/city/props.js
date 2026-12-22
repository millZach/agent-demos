// Street furniture, goods and lanterns. Everything is drawn into a Frame (mesher.js).
import { N, S, D, DC, scaleColor, FACE } from './mesher.js';

export function createProps(kit, atlas) {
  const mat = kit.mat, uv = atlas.uv;

  // ---------- lanterns ----------
  const lanProfile = [[0.5, 0], [0.84, 0.09], [0.99, 0.3], [1, 0.52], [0.97, 0.74], [0.82, 0.91], [0.5, 1]];
  const lanSmall = [[0.5, 0], [0.9, 0.14], [1, 0.5], [0.9, 0.86], [0.5, 1]]; // enough for the thousands of small ones
  /** Paper lantern; (x,y,z) is its bottom. skin = atlas name. */
  function lantern(F, x, y, z, r = 0.2, h = 0.46, skin = 'lanRed', { sway = 0.035, tint = 0xffffff, cord = 0.14, seg = 7 } = {}) {
    F.lathe(atlas.lantern, x, y, z, (seg > 8 ? lanProfile : lanSmall).map(([a, b]) => [a * r, b * h]), seg, tint, { cast: false, uv: uv[skin], swayFn: (py) => sway * (1 - py / h) });
    F.cyl(mat.lacquerBlack, x, y + h - 0.005, z, r * 0.56, r * 0.5, h * 0.09, 5, 0xffffff, D);
    F.cyl(mat.lacquerBlack, x, y - h * 0.07, z, r * 0.46, r * 0.56, h * 0.08, 5, 0xffffff, { fine: true, cast: false, capTop: false });
    if (cord) F.box(mat.lacquerBlack, x, y + h * 1.08, z, 0.015, cord, 0.015, 0xffffff, { fine: true, cast: false, faces: FACE.sides });
  }

  /** Standing paper andon on a post: the glowing box by a doorway. */
  function andon(F, x, y, z, h = 1.15, name = null) {
    F.box(mat.woodDark, x, y, z, 0.34, 0.08, 0.34, 0xffffff, DC);
    F.box(mat.woodDark, x, y + 0.08, z, 0.08, h - 0.55, 0.08, 0xffffff, D);
    const by = y + h - 0.47;
    for (const [dx, dz] of [[1, 1], [1, -1], [-1, 1], [-1, -1]]) F.box(mat.woodDark, x + dx * 0.16, by, z + dz * 0.16, 0.035, 0.5, 0.035, 0xffffff, D);
    const c = 0.155;
    const r = uv.glowWarm;
    F.quad(atlas.glow, [x - c, by + 0.04, z + c], [x + c, by + 0.04, z + c], [x + c, by + 0.45, z + c], [x - c, by + 0.45, z + c], 0xffe6c0, { cast: false, uv: r });
    F.quad(atlas.glow, [x + c, by + 0.04, z - c], [x - c, by + 0.04, z - c], [x - c, by + 0.45, z - c], [x + c, by + 0.45, z - c], 0xffe6c0, { cast: false, uv: r });
    F.quad(atlas.glow, [x + c, by + 0.04, z + c], [x + c, by + 0.04, z - c], [x + c, by + 0.45, z - c], [x + c, by + 0.45, z + c], 0xffe6c0, { cast: false, uv: r });
    F.quad(atlas.glow, [x - c, by + 0.04, z - c], [x - c, by + 0.04, z + c], [x - c, by + 0.45, z + c], [x - c, by + 0.45, z - c], 0xffe6c0, { cast: false, uv: r });
    F.box(mat.woodDark, x, by + 0.48, z, 0.44, 0.06, 0.44, 0xffffff, D);
  }

  // ---------- barrels, crates, goods ----------
  function barrel(F, x, y, z, r = 0.34, h = 0.8, tint = 0xffffff, lid = true) {
    F.lathe(mat.wood, x, y, z, [[r * 0.85, 0], [r, h * 0.3], [r * 1.02, h * 0.6], [r * 0.88, h]], 9, tint, S);
    if (lid) F.cyl(mat.woodLight, x, y + h - 0.06, z, r * 0.86, r * 0.86, 0.05, 9, 0xddccb0, D);
    for (const [k, rr] of [[0.14, 0.93], [0.84, 0.96]]) F.cyl(mat.lacquerBlack, x, y + h * k, z, r * rr + 0.012, r * rr + 0.012, 0.05, 9, 0x8a7060, { fine: true, cast: false, capTop: false });
  }
  /** Sake barrel wrapped in printed straw matting. */
  function komodaru(F, x, y, z, i = 0, yaw = 0, k = 1) {
    const G = F.sub(x, y, z, yaw);
    const r = uv[`taru${i % 4}`];
    G.lathe(atlas.print, 0, 0, 0, [[0.29 * k, 0], [0.335 * k, 0.1 * k], [0.335 * k, 0.5 * k], [0.29 * k, 0.6 * k]], 9, 0xffffff, { cast: false, uv: r });
    G.cyl(mat.woodLight, 0, 0.58 * k, 0, 0.29 * k, 0.29 * k, 0.03, 9, 0xd9c49a, D);
    G.cyl(mat.lacquerBlack, 0, 0.14 * k, 0, 0.34 * k, 0.34 * k, 0.025, 9, 0x8a6a40, { fine: true, cast: false, capTop: false });
    G.cyl(mat.lacquerBlack, 0, 0.44 * k, 0, 0.34 * k, 0.34 * k, 0.025, 9, 0x8a6a40, { fine: true, cast: false, capTop: false });
  }
  /** A pyramid of komodaru on a low stand (brewery frontage). */
  function taruStack(F, x, y, z, yaw, rows = 3, rnd = 0) {
    const G = F.sub(x, y, z, yaw);
    G.box(mat.woodDark, 0, 0, 0, rows * 0.7 + 0.2, 0.16, 0.66, 0xffffff, S);
    for (let j = 0; j < rows; j++) for (let i = 0; i < rows - j; i++) komodaru(G, (i - (rows - j - 1) / 2) * 0.68, 0.16 + j * 0.6, 0, i + j + rnd);
  }
  function rainTub(F, x, y, z, buckets = 3) {
    barrel(F, x, y, z, 0.42, 0.78, 0xb89a80);
    const offs = [[-0.19, 0], [0.19, 0], [0, 0.001]];
    for (let i = 0; i < buckets; i++) bucket(F, x + offs[i][0], y + 0.8 + (i === 2 ? 0.25 : 0), z + offs[i][1]);
  }
  function bucket(F, x, y, z, r = 0.16, h = 0.24) {
    F.cyl(mat.wood, x, y, z, r * 0.85, r, h, 8, 0xd0b090, D);
    F.cyl(mat.lacquerBlack, x, y + h * 0.7, z, r * 0.98, r * 1.0, 0.03, 8, 0x80705c, { fine: true, cast: false, capTop: false });
    F.box(mat.woodDark, x, y + h - 0.02, z, r * 2, 0.04, 0.03, 0xffffff, D);
  }
  function crate(F, x, y, z, s = 0.6, yaw = 0, tint = 0xc9b08c) {
    const G = F.sub(x, y, z, yaw);
    G.box(mat.woodLight, 0, 0, 0, s, s * 0.72, s * 0.8, tint, DC);
    for (const zz of [1, -1]) for (const yy of [0.06, s * 0.72 - 0.1]) G.box(mat.wood, 0, yy, zz * s * 0.4, s + 0.04, 0.06, 0.03, 0x9a7a5a, D);
    for (const xx of [1, -1]) G.box(mat.wood, xx * s * 0.5, 0, 0, 0.05, s * 0.74, s * 0.82, 0x9a7a5a, D);
  }
  const PRODUCE = [0xd8581c, 0x3f7a2a, 0xe8e0d0, 0x8a2030, 0xd8b020, 0x6a3a7a, 0xc02818, 0x7aa030];
  function produce(F, x, y, z, r, color, n, seed, spread = 0.22) {
    for (let i = 0; i < n; i++) {
      const a = i * 2.39996 + seed, d = Math.sqrt(i / n) * spread;
      F.blob(mat.plain, x + Math.cos(a) * d, y + r * 0.75 + (i < 3 ? r * 0.8 : 0), z + Math.sin(a) * d * 0.8, r, r * 0.9, r, color, D);
    }
  }
  function basket(F, x, y, z, color, seed = 0, r = 0.28) {
    F.cyl(mat.woodLight, x, y, z, r * 0.72, r, 0.2, 9, 0xa88a58, D);
    F.cyl(mat.woodDark, x, y + 0.19, z, r * 1.04, r * 1.04, 0.035, 9, 0xc0a070, { fine: true, cast: false, capTop: false });
    produce(F, x, y + 0.14, z, r * 0.27, color, 8, seed, r * 0.66);
  }
  function sack(F, x, y, z, yaw = 0, tint = 0xd8c49a) {
    const G = F.sub(x, y, z, yaw);
    G.blob(mat.plain, 0, 0.19, 0, 0.42, 0.21, 0.27, tint, DC);
    G.box(mat.woodDark, -0.16, 0.02, 0, 0.035, 0.36, 0.5, 0xc09a60, D);
    G.box(mat.woodDark, 0.16, 0.02, 0, 0.035, 0.36, 0.5, 0xc09a60, D);
  }
  const JARS = [0x6a3b22, 0x2c4a58, 0xd8d0ba, 0x3a2a20, 0x7a8a6a, 0x8a3020];
  function jar(F, x, y, z, k, color) {
    F.lathe(mat.plain, x, y, z, [[0.07 * k, 0], [0.15 * k, 0.09 * k], [0.14 * k, 0.22 * k], [0.06 * k, 0.29 * k], [0.08 * k, 0.33 * k]], 7, color, D);
  }
  function boltStack(F, x, y, z, seed) {
    for (let j = 0; j < 3; j++) for (let i = 0; i < 4 - j; i++) {
      const col = PRODUCE[(seed + i * 3 + j * 5) % PRODUCE.length];
      F.tube(mat.plain, [[x + (i - (3 - j) / 2) * 0.17, y + 0.08 + j * 0.14, z - 0.25], [x + (i - (3 - j) / 2) * 0.17, y + 0.08 + j * 0.14, z + 0.25]], 0.078, 0.078, 6, col, { fine: true, cast: false, caps: true });
    }
  }
  function fans(F, x, y, z, seed) {
    for (let i = 0; i < 4; i++) {
      const cx = x + (i - 1.5) * 0.36, col = PRODUCE[(seed + i * 2) % PRODUCE.length];
      const pts = [];
      for (let k = 0; k <= 6; k++) { const a = -1.15 + (k / 6) * 2.3; pts.push([cx + Math.sin(a) * 0.2, y + 0.06 + Math.cos(a) * 0.22, z]); }
      for (let k = 0; k < 6; k++) F.tri(mat.plain, [cx, y, z], pts[k + 1], pts[k], k % 2 ? col : scaleColor(col, 1.25), D);
    }
  }
  /** Goods laid out on a stand. type: jars | bowls | sweets | cloth | sacks | fans | boxes | produce */
  function goods(F, x, y, z, type, width, rnd) {
    const n = Math.max(2, Math.floor(width / 0.45));
    for (let i = 0; i < n; i++) {
      const gx = x - width / 2 + (i + 0.5) * (width / n);
      const s = rnd.int(0, 999);
      if (type === 'jars') jar(F, gx, y, z + rnd.float(-0.08, 0.08), rnd.float(0.8, 1.35), JARS[s % JARS.length]);
      else if (type === 'bowls') { for (let k = 0; k < 2; k++) F.cyl(mat.plain, gx, y + k * 0.07, z, 0.07, 0.14, 0.07, 8, JARS[(s + k) % JARS.length], D); }
      else if (type === 'sweets') { F.box(mat.lacquerBlack, gx, y, z, 0.36, 0.05, 0.3, 0xffffff, D); for (let k = 0; k < 6; k++) F.blob(mat.plain, gx - 0.11 + (k % 3) * 0.11, y + 0.09, z - 0.06 + Math.floor(k / 3) * 0.12, 0.05, 0.045, 0.05, [0xf0b8c0, 0xf4ead8, 0x8ab060][k % 3], D); }
      else if (type === 'cloth') boltStack(F, gx, y - 0.02, z, s);
      else if (type === 'sacks') sack(F, gx, y, z, 1.5708, s % 2 ? 0xd8c49a : 0xc4ac84);
      else if (type === 'fans') { if (i % 2 === 0) fans(F, gx, y + 0.02, z, s); }
      else if (type === 'boxes') { for (let k = 0; k < 1 + (s % 3); k++) F.box(k % 2 ? mat.lacquer : mat.woodLight, gx, y + k * 0.1, z, 0.32, 0.095, 0.26, 0xffffff, D); }
      else basket(F, gx, y, z, PRODUCE[s % PRODUCE.length], s, 0.2);
    }
  }

  // ---------- seats and shade ----------
  function bench(F, x, y, z, w = 1.6, yaw = 0, felt = true) {
    const G = F.sub(x, y, z, yaw);
    for (const xx of [-w / 2 + 0.1, w / 2 - 0.1]) for (const zz of [-0.18, 0.18]) G.box(mat.woodDark, xx, 0, zz, 0.07, 0.38, 0.07, 0xffffff, D);
    G.box(mat.wood, 0, 0.38, 0, w, 0.07, 0.56, 0xc8a888, DC);
    if (felt) {
      const r = uv.felt;
      G.quad(atlas.cloth, [-w / 2 + 0.03, 0.458, 0.29], [w / 2 - 0.03, 0.458, 0.29], [w / 2 - 0.03, 0.458, -0.27], [-w / 2 + 0.03, 0.458, -0.27], 0xffffff, { cast: false, uv: r });
      G.quad(atlas.cloth, [-w / 2 + 0.03, 0.25, 0.3], [w / 2 - 0.03, 0.25, 0.3], [w / 2 - 0.03, 0.458, 0.29], [-w / 2 + 0.03, 0.458, 0.29], 0xffffff, { cast: false, uv: r });
    }
  }
  /** Big red paper parasol (nodate gasa) with bamboo ribs. */
  function parasol(F, x, y, z, color = 0xc22a18, k = 1) {
    F.cyl(mat.woodDark, x, y, z, 0.035, 0.03, 2.35 * k, 6, 0xffffff, DC);
    const prof = [[1.35 * k, 1.96 * k], [0.98 * k, 2.17 * k], [0.5 * k, 2.35 * k], [0.04, 2.45 * k]];
    const r = uv.white;
    const seg = 14;
    for (let i = 0; i < seg; i++) {
      const a0 = (i / seg) * Math.PI * 2, a1 = ((i + 1) / seg) * Math.PI * 2;
      for (let j = 0; j + 1 < prof.length; j++) {
        const [r0, y0] = prof[j], [r1, y1] = prof[j + 1];
        F.quad(atlas.cloth, [x + Math.sin(a0) * r0, y + y0, z + Math.cos(a0) * r0], [x + Math.sin(a1) * r0, y + y0, z + Math.cos(a1) * r0], [x + Math.sin(a1) * r1, y + y1, z + Math.cos(a1) * r1], [x + Math.sin(a0) * r1, y + y1, z + Math.cos(a0) * r1], i % 2 ? color : scaleColor(color, 0.86), { uv: r });
      }
      F.beam(mat.woodLight, [x, y + 2.02 * k, z], [x + Math.sin(a0) * 1.3 * k, y + 1.955 * k, z + Math.cos(a0) * 1.3 * k], 0.022, 0.022, 0xd0b888, { fine: true, cast: false, ends: false });
    }
    F.cyl(mat.lacquerBlack, x, y + 2.43 * k, z, 0.07, 0.05, 0.1, 6, 0xffffff, D);
  }

  // ---------- plants and ornaments ----------
  function potPlant(F, x, y, z, seed, k = 1) {
    F.cyl(mat.plain, x, y, z, 0.13 * k, 0.19 * k, 0.26 * k, 8, [0x7a4028, 0x3a4a60, 0x5a5048, 0x8a6a48][seed % 4], D);
    const green = [0x3a5a20, 0x2f4a1c, 0x56702a][seed % 3];
    F.blob(mat.moss, x, y + 0.42 * k, z, 0.24 * k, 0.2 * k, 0.24 * k, green, D, 0.5, seed);
    F.blob(mat.moss, x + 0.1 * k, y + 0.56 * k, z - 0.04 * k, 0.15 * k, 0.13 * k, 0.15 * k, green, D, 0.5, seed + 3);
    if (seed % 5 < 2) for (let i = 0; i < 5; i++) { const a = i * 2.4 + seed; F.blob(mat.plain, x + Math.cos(a) * 0.18 * k, y + (0.45 + (i % 3) * 0.08) * k, z + Math.sin(a) * 0.18 * k, 0.05, 0.05, 0.05, seed % 2 ? 0xf2a8b8 : 0xf6f0e0, D); }
  }
  function sugidama(F, x, y, z) {
    F.blob(mat.moss, x, y, z, 0.36, 0.36, 0.36, 0x7a6a30, DC, 0.35, 7);
    F.blob(mat.moss, x, y, z, 0.3, 0.37, 0.3, 0x6a5a28, D, 0.6, 11);
    F.box(mat.woodDark, x, y + 0.34, z, 0.03, 0.3, 0.03, 0xffffff, D);
  }
  function firewood(F, x, y, z, w = 1.2, rows = 4) {
    for (let j = 0; j < rows; j++) for (let i = 0; i < Math.floor(w / 0.17); i++) {
      const px = x - w / 2 + 0.09 + i * 0.17 + (j % 2) * 0.06, py = y + 0.08 + j * 0.15;
      F.tube(mat.bark, [[px, py, z - 0.22], [px, py, z + 0.22]], 0.075, 0.075, 5, 0xffffff, D);
      F.quad(mat.woodLight, [px - 0.05, py - 0.05, z + 0.222], [px + 0.05, py - 0.05, z + 0.222], [px + 0.05, py + 0.05, z + 0.222], [px - 0.05, py + 0.05, z + 0.222], 0xdcc090, D);
    }
  }
  /** Two-wheeled handcart (daihachi guruma). */
  function cart(F, x, y, z, yaw, load = 0) {
    const G = F.sub(x, y, z, yaw);
    G.box(mat.wood, 0, 0.56, 0, 1.0, 0.08, 1.9, 0xb89878, DC);
    for (const s of [1, -1]) {
      G.beam(mat.woodDark, [s * 0.44, 0.58, -0.9], [s * 0.3, 0.7, 1.9], 0.07, 0.07, 0xffffff, DC);
      const cx = s * 0.62, R = 0.56;
      let prev = null;
      for (let i = 0; i <= 14; i++) {
        const a = (i / 14) * Math.PI * 2, p = [cx, R + Math.sin(a) * R, Math.cos(a) * R];
        if (prev) G.beam(mat.woodDark, prev, p, 0.08, 0.075, 0xffffff, { fine: true, cast: true, ends: false });
        if (i % 2 === 0 && i < 14) G.beam(mat.wood, [cx, R, 0], p, 0.04, 0.045, 0x8a6a50, { fine: true, cast: false, ends: false });
        prev = p;
      }
      G.blob(mat.lacquerBlack, cx + s * 0.04, R, 0, 0.09, 0.1, 0.1, 0x807060, D);
    }
    G.box(mat.woodDark, 0, 0.5, 0, 1.3, 0.09, 0.09, 0xffffff, D);
    if (load === 0) for (const [a, b] of [[-0.25, -0.5], [0.25, -0.5], [0, 0.05]]) sack(G, a, 0.64 + (a === 0 ? 0.3 : 0), b, 1.5708);
    else if (load === 1) for (const [a, b] of [[-0.23, -0.5], [0.23, -0.45], [-0.2, 0.2], [0.22, 0.25]]) komodaru(G, a, 0.64, b, (a > 0) + 1, 0, 0.8);
    else for (let i = 0; i < 6; i++) G.tube(mat.woodLight, [[-0.35 + (i % 3) * 0.3, 0.73 + Math.floor(i / 3) * 0.2, -1.2], [-0.35 + (i % 3) * 0.3, 0.73 + Math.floor(i / 3) * 0.2, 0.9]], 0.11, 0.11, 6, 0xd8bc90, { fine: true, cast: true, caps: true });
  }
  /** Washing on a bamboo pole between two forked posts, stirring in the wind. */
  function laundry(F, x0, z0, x1, z1, y, rnd) {
    for (const [x, z] of [[x0, z0], [x1, z1]]) F.cyl(mat.woodDark, x, y, z, 0.05, 0.04, 1.95, 5, 0xffffff, DC);
    F.beam(mat.woodLight, [x0, y + 1.85, z0], [x1, y + 1.85, z1], 0.05, 0.05, 0xb8c080, DC);
    const len = Math.hypot(x1 - x0, z1 - z0);
    const tx = (x1 - x0) / len, tz = (z1 - z0) / len;
    const COLS = [0x8fa4c8, 0xe8e4da, 0x9a3428, 0x2c3c64, 0xc89a40, 0x6a7a5a, 0xd8a0a8];
    let s = 0.2;
    const r = uv.white;
    while (s < len - 0.5) {
      const w = rnd.float(0.45, 0.95), h = rnd.float(0.5, 1.05);
      if (s + w > len - 0.1) break;
      const col = rnd.pick(COLS);
      const a = [x0 + tx * s, z0 + tz * s], b = [x0 + tx * (s + w), z0 + tz * (s + w)];
      const top = y + 1.84;
      F.quad(atlas.cloth, [a[0], top - h, a[1]], [b[0], top - h, b[1]], [b[0], top, b[1]], [a[0], top, a[1]], col, { cast: true, uv: r, sway: [0.1, 0.1, 0, 0] });
      if (rnd.chance(0.4)) { // sleeves make it a robe
        for (const [p, q] of [[[a[0] - tx * 0.2, a[1] - tz * 0.2], a], [b, [b[0] + tx * 0.2, b[1] + tz * 0.2]]]) F.quad(atlas.cloth, [p[0], top - 0.36, p[1]], [q[0], top - 0.36, q[1]], [q[0], top - 0.02, q[1]], [p[0], top - 0.02, p[1]], scaleColor(col, 0.9), { cast: false, uv: r, sway: [0.05, 0.05, 0, 0] });
      }
      s += w + rnd.float(0.08, 0.3);
    }
  }
  function ladder(F, x0, y0, z0, x1, y1, z1, w = 0.4) {
    const dx = x1 - x0, dz = z1 - z0, l = Math.hypot(dx, dz) || 1;
    const sx = (-dz / l) * w / 2, sz = (dx / l) * w / 2;
    for (const s of [1, -1]) F.beam(mat.woodLight, [x0 + sx * s, y0, z0 + sz * s], [x1 + sx * s, y1, z1 + sz * s], 0.05, 0.06, 0xc8b080, DC);
    const n = Math.floor((y1 - y0) / 0.32);
    for (let i = 1; i < n; i++) { const k = i / n; F.beam(mat.woodLight, [x0 + dx * k + sx, y0 + (y1 - y0) * k, z0 + dz * k + sz], [x0 + dx * k - sx, y0 + (y1 - y0) * k, z0 + dz * k - sz], 0.035, 0.035, 0xc8b080, D); }
  }
  function broom(F, x, y, z, yaw = 0) {
    const G = F.sub(x, y, z, yaw);
    G.beam(mat.woodLight, [0, 0.3, 0], [0, 1.45, -0.18], 0.035, 0.035, 0xc0a878, D);
    G.cyl(mat.plain, 0, 0, 0.03, 0.17, 0.05, 0.36, 7, 0x9a7a40, D);
  }
  /** Small roadside jizo shrine with red bib and offerings. */
  function jizo(F, x, y, z, yaw = 0) {
    const G = F.sub(x, y, z, yaw);
    G.box(mat.stone, 0, 0, 0, 1.0, 0.22, 0.8, 0xffffff, DC);
    G.lathe(mat.stone, 0, 0.22, -0.05, [[0.17, 0], [0.19, 0.2], [0.13, 0.46], [0.09, 0.52]], 8, 0xd8d4cc, DC);
    G.blob(mat.stone, 0, 0.87, -0.05, 0.15, 0.16, 0.15, 0xd8d4cc, DC);
    G.lathe(mat.cloth, 0, 0.55, -0.045, [[0.175, 0], [0.11, 0.17]], 8, 0xc0281a, D);
    for (const s of [1, -1]) G.box(mat.woodDark, s * 0.44, 0.22, -0.3, 0.07, 1.0, 0.07, 0xffffff, D);
    G.box(mat.woodDark, 0, 1.2, -0.3, 1.0, 0.07, 0.08, 0xffffff, D);
    G.quad(mat.roofTile, [-0.62, 1.2, 0.32], [0.62, 1.2, 0.32], [0.62, 1.46, -0.28], [-0.62, 1.46, -0.28], 0xffffff, DC);
    G.quad(mat.roofTile, [0.62, 1.2, -0.62], [-0.62, 1.2, -0.62], [-0.62, 1.46, -0.28], [0.62, 1.46, -0.28], 0xffffff, DC);
    G.box(mat.roofRidge, 0, 1.43, -0.28, 1.3, 0.09, 0.12, 0xffffff, D);
    for (const s of [1, -1]) { jar(G, s * 0.3, 0.22, 0.2, 0.55, 0xd8d0ba); G.blob(mat.plain, s * 0.3, 0.45, 0.2, 0.08, 0.07, 0.08, 0xf2a8b8, D); }
    jar(G, 0, 0.22, 0.25, 0.4, 0x6a3b22);
  }
  /** Well with a roof and a hanging bucket. */
  function well(F, x, y, z, yaw = 0) {
    const G = F.sub(x, y, z, yaw);
    for (const s of [1, -1]) {
      G.box(mat.woodDark, s * 0.62, 0.62, 0, 0.1, 0.1, 1.2, 0xffffff, DC);
      G.box(mat.woodDark, 0, 0.62, s * 0.62, 1.3, 0.1, 0.1, 0xffffff, DC);
      G.box(mat.woodDark, s * 0.62, 0, s * 0.62, 0.09, 0.66, 0.09, 0xffffff, DC);
      G.box(mat.woodDark, s * 0.62, 0, -s * 0.62, 0.09, 0.66, 0.09, 0xffffff, DC);
      G.box(mat.woodLight, s * 0.6, 0, 0, 0.05, 0.62, 1.14, 0xb09060, DC);
      G.box(mat.woodLight, 0, 0, s * 0.6, 1.14, 0.62, 0.05, 0xb09060, DC);
      G.box(mat.woodDark, s * 0.75, 0.6, 0, 0.12, 1.7, 0.12, 0xffffff, DC);
    }
    G.box(mat.woodDark, 0, 2.15, 0, 1.7, 0.1, 0.1, 0xffffff, DC);
    G.quad(mat.roofTile, [-1.0, 2.2, 0.75], [1.0, 2.2, 0.75], [1.0, 2.66, 0], [-1.0, 2.66, 0], 0xffffff, DC);
    G.quad(mat.roofTile, [1.0, 2.2, -0.75], [-1.0, 2.2, -0.75], [-1.0, 2.66, 0], [1.0, 2.66, 0], 0xffffff, DC);
    G.box(mat.roofRidge, 0, 2.62, 0, 2.1, 0.12, 0.16, 0xffffff, DC);
    G.box(mat.woodDark, 0.15, 1.1, 0, 0.012, 1.06, 0.012, 0xd8c090, D);
    bucket(G, 0.15, 0.86, 0, 0.14, 0.22);
    bucket(G, -0.4, 0.72, 0.62);
  }
  /** Bamboo or plank fence from (x0,z0) to (x1,z1). */
  function fence(F, x0, z0, x1, z1, y, h = 1.25, style = 0) {
    const len = Math.hypot(x1 - x0, z1 - z0);
    const n = Math.max(1, Math.round(len / 1.5));
    const tx = (x1 - x0) / len, tz = (z1 - z0) / len;
    for (let i = 0; i <= n; i++) { const k = (i / n) * len; F.box(mat.woodDark, x0 + tx * k, y, z0 + tz * k, 0.11, h + 0.1, 0.11, 0xffffff, DC); }
    for (const hy of [h * 0.25, h * 0.85]) F.beam(mat.woodDark, [x0, y + hy, z0], [x1, y + hy, z1], 0.06, 0.08, 0xffffff, DC);
    const step = style === 0 ? 0.11 : 0.19;
    const m = Math.floor(len / step);
    for (let i = 0; i < m; i++) {
      const k = (i + 0.5) * step;
      F.box(style === 0 ? mat.woodLight : mat.wood, x0 + tx * k, y + 0.04, z0 + tz * k, style === 0 ? 0.06 : 0.17, h - (style === 0 ? (i % 2) * 0.05 : 0), 0.035, style === 0 ? (i % 3 ? 0xb8a060 : 0x9a8448) : 0x9a806a, { fine: true, cast: false, faces: FACE.sides });
    }
  }
  /** Vertical nobori banner on a bamboo pole. */
  function nobori(F, x, y, z, i, yaw = 0, h = 3.6) {
    const G = F.sub(x, y, z, yaw);
    G.cyl(mat.woodDark, 0, 0, 0, 0.045, 0.035, h, 5, 0xc8b080, DC);
    G.beam(mat.woodDark, [0, h - 0.08, 0], [0.72, h - 0.08, 0], 0.035, 0.035, 0xc8b080, DC);
    const top = h - 0.12, bh = Math.min(2.5, h - 0.9), r = uv[`ban${i % 8}`];
    const du = r[2] - r[0], dv = r[3] - r[1];
    for (let j = 0; j < 4; j++) {
      const y0 = top - ((j + 1) / 4) * bh, y1 = top - (j / 4) * bh;
      const s0 = 0.13 * ((j + 1) / 4) ** 1.5, s1 = 0.13 * (j / 4) ** 1.5;
      const cell = [r[0], r[1] + dv * (1 - (j + 1) / 4), r[0] + du, r[1] + dv * (1 - j / 4)];
      // two skins a finger apart so the lettering reads the right way round from either side of the street
      G.quad(atlas.cloth, [0.05, y0, 0.011], [0.68, y0, 0.011], [0.68, y1, 0.011], [0.05, y1, 0.011], 0xffffff, { cast: true, uv: cell, sway: [s0, s0 * 1.2, s1 * 1.2, s1] });
      G.quad(atlas.cloth, [0.68, y0, -0.011], [0.05, y0, -0.011], [0.05, y1, -0.011], [0.68, y1, -0.011], 0xffffff, { cast: false, uv: cell, sway: [s0 * 1.2, s0, s1, s1 * 1.2] });
    }
    G.box(mat.stone, 0, 0, 0, 0.3, 0.18, 0.3, 0xffffff, D);
  }
  /** Noren: split curtain hanging from y downward, facing +z of F. design = 0..7. Wide runs repeat the panel. */
  function noren(F, x, y, z, w, h, design, strips = 4) {
    const panels = Math.max(1, Math.round(w / (h * 2.3)));
    const pw = w / panels;
    for (let p = 0; p < panels; p++) {
      const r = uv[`nor${(panels > 2 && p % 2 ? 0 : design) % 8}`];
      const du = r[2] - r[0], dv = r[3] - r[1];
      const n = Math.max(2, Math.round(strips / panels) || 3), sw = pw / n, left = x - w / 2 + p * pw;
      for (let s = 0; s < n; s++) {
        const x0 = left + s * sw + 0.012, x1 = left + (s + 1) * sw - 0.012;
        const ph = s * 2.1 + p * 1.3;
        for (let j = 0; j < 3; j++) {
          const k0 = j / 3, k1 = (j + 1) / 3;
          const b0 = Math.sin(ph + k1 * 2) * 0.03 * k1, t0 = Math.sin(ph + k0 * 2) * 0.03 * k0;
          const a0 = 0.11 * k1 * k1, a1 = 0.11 * k0 * k0;
          F.quad(atlas.cloth, [x0, y - k1 * h, z + b0], [x1, y - k1 * h, z - b0 * 0.6], [x1, y - k0 * h, z - t0 * 0.6], [x0, y - k0 * h, z + t0], 0xffffff, { cast: false, uv: [r[0] + du * (s / n), r[1] + dv * (1 - k1), r[0] + du * ((s + 1) / n), r[1] + dv * (1 - k0)], sway: [a0, a0, a1, a1] });
        }
      }
    }
    F.beam(mat.woodDark, [x - w / 2 - 0.08, y + 0.02, z], [x + w / 2 + 0.08, y + 0.02, z], 0.035, 0.035, 0xb89878, D);
  }

  return {
    lantern, andon, barrel, komodaru, taruStack, rainTub, bucket, crate, produce, basket, sack, jar, goods, boltStack, fans,
    bench, parasol, potPlant, sugidama, firewood, cart, laundry, ladder, broom, jizo, well, fence, nobori, noren, PRODUCE, JARS,
  };
}
