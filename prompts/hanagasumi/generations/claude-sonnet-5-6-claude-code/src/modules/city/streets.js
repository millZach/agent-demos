// The festival city: lantern strings, banners, stalls, the market with its taiko tower, carp streamers,
// a fire watch tower, canal-side lamps and the small yards behind the houses.
import { N, S, D, DC, scaleColor, FACE } from './mesher.js';
import { FRONT } from './roofs.js';

export function createStreets({ ctx, THREE, kit, atlas, roofs, props, spots, pools, M, layout, rng, root, buildings }) {
  const mat = kit.mat, uv = atlas.uv;
  const H = (x, z) => layout.heightAt(x, z);
  const fp = ctx.footprints;
  const pinwheels = [];
  const { sign, glowQuad } = buildings;

  // ---------- lantern strings ----------
  function lanternString(a, b, n, skins, sag = 0.65, poles = true) {
    const F = M.frame(a[0], a[1], a[2], 0, M.cellOf((a[0] + b[0]) / 2, (a[2] + b[2]) / 2));
    const d = [b[0] - a[0], b[1] - a[1], b[2] - a[2]];
    const at = (k) => [d[0] * k, d[1] * k - 4 * sag * k * (1 - k), d[2] * k];
    const rope = [];
    for (let i = 0; i <= 10; i++) rope.push(at(i / 10));
    F.tube(mat.lacquerBlack, rope, 0.018, 0.018, 3, 0x9a8870, { cast: false });
    // lanterns face along the street (perpendicular to the string)
    const facing = Math.atan2(d[0], d[2]) + Math.PI / 2;
    for (let i = 0; i < n; i++) {
      const p = at((i + 0.5) / n);
      const G = F.sub(p[0], p[1] - 0.52, p[2], facing);
      props.lantern(G, 0, 0, 0, 0.17, 0.4, skins[i % skins.length], { sway: 0.06, cord: 0.1, seg: 7 });
    }
    if (poles) for (const [p, q] of [[a, [0, 0, 0]], [b, d]]) {
      const gy = H(p[0], p[2]);
      F.cyl(mat.woodDark, q[0], gy - a[1], q[2], 0.085, 0.065, p[1] - gy + 0.28, 7, 0xffffff, DC);
      F.blob(mat.bronze, q[0], p[1] - a[1] + 0.34, q[2], 0.09, 0.1, 0.09, 0xd8c090, D);
      fp.add({ x: p[0], z: p[2], r: 0.25 }, 'prop');
    }
    const m = at(0.5);
    const gx = a[0] + m[0], gz = a[2] + m[2];
    pools.push({ x: gx, y: H(gx, gz), z: gz, r: 3.4, color: 0xffb080 });
  }

  function festivalStrings(rnd) {
    const FEST = [['lanFest', 'lanRed'], ['lanRed'], ['lanWhite', 'lanRed', 'lanRed'], ['lanFest', 'lanMatsuri', 'lanRed', 'lanMatsuri'], ['lanAmber', 'lanRed']];
    // grand street, both terraces
    for (const z of [-82, -70, -58, -47, -36, -9, 1.5, 26, 40, 52, 60, 90, 102, 114, 126, 138, 147, 160, 172, 182]) {
      const y = H(108, z) + 5.75;
      const skew = rnd.float(-1.2, 1.2);
      lanternString([103.35, y, z - skew], [112.65, y, z + skew], 9, rnd.pick(FEST));
    }
    // the avenue gets high crossings between the sakura, at the market end
    for (const x of [46, 72, 98, 124, 176, 202, 228, 254]) {
      const y = H(x, 74) + 6.6;
      lanternString([x, y, 68.9], [x + rnd.float(-1, 1), y, 79.1], 10, ['lanSakura', 'lanWhite', 'lanRed'], 0.8);
    }
    // north and south streets
    for (let x = 48; x < 270; x += 17) {
      if (Math.abs(x - 150) < 10 || Math.abs(x - 108) < 7) continue;
      if (x > 58 && x < 80) continue;
      const y = H(x, 34) + 5.4;
      lanternString([x, y, 30.6], [x + rnd.float(-1.2, 1.2), y, 37.4], 7, rnd.pick(FEST), 0.45);
    }
    for (let x = 90; x < 232; x += 21) {
      if (Math.abs(x - 108) < 7 || Math.abs(x - 175) < 9) continue;
      const y = H(x, 150) + 5.2;
      lanternString([x, y, 147], [x + rnd.float(-1, 1), y, 153], 6, rnd.pick(FEST), 0.4);
    }
    for (const x of [62, 94, 122]) lanternString([x, H(x, -44) + 5.4, -47.3], [x + 1, H(x, -44) + 5.4, -40.7], 7, ['lanRed', 'lanWhite'], 0.45);
  }

  // ---------- banners ----------
  function banners(rnd) {
    const put = (x, z, yaw, i) => {
      if (fp.blocked(x, z, 0.2, { only: ['prop', 'water'] })) return;
      const F = M.frame(x, H(x, z), z, yaw);
      props.nobori(F, -0.36, 0, 0, i, 0, rnd.float(3.3, 3.9));
      fp.add({ x, z, r: 0.3 }, 'prop');
    };
    let i = 0;
    for (const z of [-76, -52, -40, 20, 32.5, 48, 62, 84, 96, 108, 120, 132, 142, 156, 166]) put(104 - 0.15, z + rnd.float(-1, 1), rnd.float(-0.25, 0.25), i++);
    for (const z of [-64, -32, 24, 44, 70, 94, 118, 144, 178]) put(112 + 0.2, z + rnd.float(-1, 1), rnd.float(-0.25, 0.25), i += 3);
    for (let x = 26.5; x < 262; x += 13) {
      if (Math.abs(x - 150) < 12 || Math.abs(x - 108) < 8) continue;
      if (rnd.chance(0.65)) put(x, 74 - 4.55, Math.PI / 2 + rnd.float(-0.2, 0.2), i++);
      if (rnd.chance(0.5)) put(x + 4, 74 + 4.55, -Math.PI / 2 + rnd.float(-0.2, 0.2), i += 2);
    }
  }

  // ---------- stalls ----------
  const STALLS = {
    veg: { name: '八百屋', awn: 'awnGreen', goods: 'produce' },
    pot: { name: '陶器', awn: 'awnBlue', goods: 'jars' },
    sweet: { name: '団子', awn: 'awnRed', goods: 'sweets' },
    fan: { name: '扇', awn: 'awnBrown', goods: 'fans' },
    cloth: { name: '呉服', awn: 'awnBlue', goods: 'cloth' },
    fish: { name: '魚', awn: 'awnBlue', goods: 'fish' },
    mask: { name: 'お面', awn: 'awnRed', goods: 'masks' },
    toy: { name: '風車', awn: 'awnGreen', goods: 'toys' },
    soba: { name: 'そば', awn: 'awnBrown', goods: 'bowls' },
    umbrella: { name: '傘', awn: 'awnRed', goods: 'umbrellas' },
  };

  function fishTray(F, x, y, z, rnd) {
    F.box(mat.wood, x, y, z, 0.7, 0.07, 0.5, 0xc8a880, D);
    for (let i = 0; i < 5; i++) {
      const fx = x - 0.24 + (i % 3) * 0.24, fz = z - 0.1 + Math.floor(i / 3) * 0.2;
      F.blob(mat.plain, fx, y + 0.1, fz, 0.05, 0.035, 0.14, rnd.pick([0x8a98a8, 0xc86048, 0x6a7a90, 0xd8d0c0]), D);
      F.tri(mat.plain, [fx, y + 0.1, fz - 0.12], [fx - 0.06, y + 0.11, fz - 0.2], [fx + 0.06, y + 0.11, fz - 0.2], 0x586878, D);
    }
  }
  function mask(F, x, y, z, i) {
    const base = [0xf2ece0, 0xc02818, 0xf2ece0, 0x2a2a30][i % 4];
    F.blob(mat.plain, x, y, z, 0.13, 0.15, 0.06, base, D);
    for (const s of [1, -1]) {
      F.blob(mat.plain, x + s * 0.045, y + 0.03, z + 0.058, 0.022, 0.012, 0.012, i % 4 === 3 ? 0xe8c040 : 0x18120e, D);
      F.blob(mat.plain, x + s * 0.09, y + 0.14, z + 0.01, 0.028, 0.06, 0.02, i % 2 ? 0xf2ece0 : 0xc02818, D);
    }
    F.blob(mat.plain, x, y - 0.055, z + 0.055, 0.035, 0.015, 0.012, 0xc02818, D);
  }

  function stall(x, z, yaw, kind, rnd, { vendor = true } = {}) {
    const s = STALLS[kind];
    const y = H(x, z);
    const F = M.frame(x, y, z, yaw);
    const w = 2.6;
    F.box(mat.woodLight, 0, 0.8, 0.05, w, 0.08, 0.95, 0xb89060, DC);
    const r = uv[s.awn];
    F.quad(atlas.cloth, [-w / 2, 0.12, 0.5], [w / 2, 0.12, 0.5], [w / 2, 0.8, 0.5], [-w / 2, 0.8, 0.5], 0xffffff, { cast: false, uv: r, sway: [0.03, 0.03, 0, 0] });
    for (const sx of [1, -1]) {
      F.box(mat.wood, sx * (w / 2 - 0.05), 0, 0.05, 0.08, 0.8, 0.9, 0xa08060, DC);
      F.box(mat.woodDark, sx * (w / 2 + 0.06), 0, 0.55, 0.09, 2.22, 0.09, 0xffffff, DC);
      F.box(mat.woodDark, sx * (w / 2 + 0.06), 0, -0.6, 0.09, 2.62, 0.09, 0xffffff, DC);
      F.beam(mat.woodDark, [sx * (w / 2 + 0.06), 2.6, -0.6], [sx * (w / 2 + 0.06), 2.2, 0.55], 0.06, 0.06, 0xffffff, D);
    }
    // awning: two slopes of striped cloth and a scalloped valance
    const x0 = -w / 2 - 0.3, x1 = w / 2 + 0.3;
    F.quad(atlas.cloth, [x0, 2.2, 0.9], [x1, 2.2, 0.9], [x1, 2.68, -0.2], [x0, 2.68, -0.2], 0xffffff, { cast: true, uv: r });
    F.quad(atlas.cloth, [x1, 2.48, -0.9], [x0, 2.48, -0.9], [x0, 2.68, -0.2], [x1, 2.68, -0.2], 0xffffff, { cast: true, uv: r });
    const n = 9, du = r[2] - r[0];
    for (let i = 0; i < n; i++) {
      const a = x0 + ((x1 - x0) * i) / n, b = x0 + ((x1 - x0) * (i + 1)) / n;
      const u = [r[0] + du * (i / n), r[1], r[0] + du * ((i + 1) / n), r[1] + (r[3] - r[1]) * 0.25];
      F.quad(atlas.cloth, [a + 0.01, 1.98 + (i % 2) * 0.03, 0.91], [b - 0.01, 1.98 + (i % 2) * 0.03, 0.91], [b - 0.01, 2.2, 0.9], [a + 0.01, 2.2, 0.9], i % 2 ? 0xffffff : 0xd8d0c8, { cast: false, uv: u, sway: [0.05, 0.05, 0, 0] });
    }
    sign(F, s.name, 'kanbanLight', 1.0, 0.45, 0, 2.52, 0.62, 0, false);
    for (const sx of [1, -1]) props.lantern(F, sx * (w / 2 + 0.02), 1.55, 0.72, 0.13, 0.32, rnd.pick(['lanRed', 'lanWhite', 'lanDango', 'lanMatsuri']), { sway: 0.04 });
    // goods
    if (s.goods === 'fish') for (let i = 0; i < 3; i++) fishTray(F, -0.82 + i * 0.82, 0.88, 0.15, rnd);
    else if (s.goods === 'masks') {
      F.box(mat.woodDark, 0, 0.88, -0.3, w - 0.3, 1.05, 0.05, 0xffffff, DC);
      for (let j = 0; j < 3; j++) for (let i = 0; i < 6; i++) mask(F, -0.95 + i * 0.38, 1.1 + j * 0.32, -0.22, i + j * 3 + rnd.int(0, 3));
      props.goods(F, 0, 0.88, 0.18, 'boxes', w - 0.6, rnd);
    } else if (s.goods === 'toys') {
      F.cyl(mat.plain, -0.5, 0.88, 0, 0.17, 0.13, 0.75, 8, 0xc8a860, DC);
      for (let i = 0; i < 9; i++) {
        const a = -1.2 + (i % 5) * 0.55, hh = 1.2 + (i % 3) * 0.22;
        const px = -0.5 + Math.sin(a) * 0.45, py = hh + 0.2, pz = 0.22;
        F.beam(mat.woodLight, [-0.5, 1.35, 0], [px, py, pz], 0.014, 0.014, 0xd8c090, D);
        const p = F.world(px, py, pz + 0.04);
        pinwheels.push({ x: p[0], y: p[1], z: p[2], yaw, color: [0xd83020, 0xf0c030, 0x3070c0, 0xe870a0, 0x40a060][i % 5], speed: 2.4 + (i % 4) * 0.7, phase: i * 1.7 });
      }
      props.goods(F, 0.6, 0.88, 0.12, 'sweets', 1.0, rnd);
    } else if (s.goods === 'umbrellas') {
      for (let i = 0; i < 4; i++) {
        const cx = -0.9 + i * 0.6, col = [0xc82818, 0x2a4478, 0xd8a028, 0x8a2a50][i];
        const G = F.sub(cx, 0, -0.1);
        const cy = 1.35 + (i % 2) * 0.28;
        for (let k = 0; k < 12; k++) {
          const a0 = (k / 12) * Math.PI * 2, a1 = ((k + 1) / 12) * Math.PI * 2;
          G.tri(mat.plain, [0, cy, 0.22], [Math.cos(a0) * 0.42, cy + Math.sin(a0) * 0.42, 0], [Math.cos(a1) * 0.42, cy + Math.sin(a1) * 0.42, 0], k % 2 ? col : scaleColor(col, 0.75), D);
        }
        G.beam(mat.woodLight, [0, 0.88, -0.1], [0, cy, 0.2], 0.03, 0.03, 0xc8a870, D);
      }
    } else {
      props.goods(F, 0, 0.88, 0.22, s.goods, w - 0.3, rnd);
      props.goods(F, 0, 0.88, -0.16, s.goods === 'sweets' ? 'jars' : s.goods, w - 0.4, rnd);
    }
    if (kind === 'soba' || kind === 'sweet') {
      F.cyl(mat.stone, 0.85, 0.88, -0.2, 0.2, 0.22, 0.24, 9, 0x9a9088, DC);
      F.cyl(mat.bronze, 0.85, 1.12, -0.2, 0.16, 0.19, 0.12, 9, 0xa8a098, D);
      F.quad(atlas.glow, [0.72, 0.94, -0.0], [0.98, 0.94, -0.0], [0.98, 1.06, -0.0], [0.72, 1.06, -0.0], 0xffa060, { cast: false, uv: uv.glowWarm });
    }
    // stock behind
    if (rnd.chance(0.6)) props.crate(F, rnd.float(-0.9, 0.9), 0, -1.25, 0.55, rnd.float(-0.4, 0.4));
    if (rnd.chance(0.5)) props.barrel(F, -w / 2 - 0.45, 0, -0.4, 0.28, 0.68);
    if (rnd.chance(0.4)) props.basket(F, w / 2 + 0.42, 0, 0.35, rnd.pick(props.PRODUCE), rnd.int(0, 99));
    fp.add({ x, z, w: 3.4, d: 2.3, yaw }, 'prop');
    if (vendor) spots.add({ type: 'vendor', position: F.world(rnd.float(-0.5, 0.5), 0, -0.85), yaw });
    spots.add({ type: 'shop', position: F.world(rnd.float(-0.8, -0.1), 0, 1.3), yaw: yaw + Math.PI });
    if (rnd.chance(0.55)) spots.add({ type: 'shop', position: F.world(rnd.float(0.3, 0.9), 0, 1.45), yaw: yaw + Math.PI + 0.25 });
    pools.push({ x: F.world(0, 0, 1)[0], y, z: F.world(0, 0, 1)[2], r: 2.2, color: 0xffb878 });
  }

  // ---------- taiko tower at the heart of the market ----------
  function taiko(x, y, z, k = 1) {
    const F = M.frame(x, y, z, 0);
    const h = 2.5, half = 2.4;
    for (const [sx, sz] of [[1, 1], [1, -1], [-1, 1], [-1, -1]]) {
      F.box(mat.woodDark, sx * (half - 0.15), 0, sz * (half - 0.15), 0.24, h, 0.24, 0xffffff);
      F.box(mat.lacquer, sx * (half - 0.25), h, sz * (half - 0.25), 0.16, 3.1, 0.16, 0xffffff, { cast: false });
    }
    F.box(mat.wood, 0, h - 0.1, 0, half * 2 + 0.3, 0.2, half * 2 + 0.3, 0xc8a080);
    // red and white curtain round the foot
    for (let s = 0; s < 4; s++) {
      const G = F.sub(0, 0, 0, (s * Math.PI) / 2);
      G.quad(atlas.cloth, [-half, 0.45, half + 0.06], [half, 0.45, half + 0.06], [half, h - 0.1, half + 0.06], [-half, h - 0.1, half + 0.06], 0xffffff, { cast: true, uv: uv.kouhaku, sway: [0.06, 0.06, 0, 0] });
      // rail
      for (const ry of [0.9, 0.55]) G.box(mat.lacquer, 0, h + ry, half, half * 2 + 0.3, 0.08, 0.09, 0xffffff, { cast: false, grain: true });
      for (let i = 0; i <= 4; i++) G.box(mat.lacquer, -half + (i * half) / 2, h + 0.1, half, 0.1, 0.9, 0.1, 0xffffff, { cast: false });
      for (let i = 0; i < 7; i++) props.lantern(G, -half + 0.35 + i * ((half * 2 - 0.7) / 6), h - 0.62, half + 0.22, 0.17, 0.4, i % 2 ? 'lanFest' : 'lanMatsuri', { sway: 0.03, seg: 8 });
    }
    // the great drum on its stand
    const dy = h + 1.3;
    const R = 0.68;
    F.tube(mat.lacquer, [[-0.7, dy, 0], [-0.38, dy, 0], [0, dy, 0], [0.38, dy, 0], [0.7, dy, 0]], (t) => R * (0.86 + Math.sin(Math.PI * t) * 0.14), (t) => R * (0.86 + Math.sin(Math.PI * t) * 0.14), 16, 0xb08878, DC);
    for (const s of [1, -1]) {
      const G = F.sub(s * 0.71, dy, 0, (s * Math.PI) / 2);
      const hr = R * 0.86;
      for (let i = 0; i < 20; i++) {
        const a0 = (i / 20) * Math.PI * 2, a1 = ((i + 1) / 20) * Math.PI * 2;
        G.tri(mat.plain, [0, 0, 0.005], [Math.cos(a0) * hr, Math.sin(a0) * hr, 0], [Math.cos(a1) * hr, Math.sin(a1) * hr, 0], 0xe8dcc0, DC);
        G.blob(mat.lacquerBlack, Math.cos(a0) * (hr + 0.02), Math.sin(a0) * (hr + 0.02), 0, 0.035, 0.035, 0.035, 0xffffff, D);
      }
      // mitsudomoe on the skin
      for (let i = 0; i < 3; i++) { const a = (i / 3) * Math.PI * 2; G.blob(mat.lacquerBlack, Math.cos(a) * 0.15, Math.sin(a) * 0.15, 0.012, 0.12, 0.12, 0.008, 0xffffff, D); }
    }
    for (const s of [1, -1]) for (const sz of [1, -1]) F.beam(mat.woodDark, [s * 0.45, h + 0.1, sz * 0.65], [s * 0.45, h + 1.0, -sz * 0.12], 0.13, 0.13, 0xffffff, DC);
    roofs.roof(F, { type: 'pyramid', w: half * 2 + 1.3, d: half * 2 + 1.3, y: h + 3.05, rise: 1.25, lift: 0.32, tileColor: [0.9, 0.9, 1], caps: 15, raft: 15, woodMat: mat.lacquer, woodColor: 0xc8b0b0, finial: 'oni', ns: 6 });
    F.cyl(mat.gold, 0, h + 4.25, 0, 0.14, 0.05, 0.5, 8, 0xd8a850, DC);
    // steps
    const steps = 10;
    for (let i = 0; i < steps; i++) F.box(mat.wood, half + 0.25 + (steps - 1 - i) * 0.27, (i * h) / steps, 1.3, 0.3, 0.08, 1.1, 0xb89878, DC);
    for (const s of [1, -1]) F.beam(mat.woodDark, [half + 0.3 + steps * 0.27, 0.06, 1.3 + s * 0.58], [half + 0.15, h, 1.3 + s * 0.58], 0.07, 0.18, 0xffffff, DC);
    fp.add({ x, z, w: 6.4, d: 5.4 }, 'prop');
    spots.add({ type: 'drum', position: [x - 1.55, y + h + 0.1, z], yaw: Math.PI / 2 });
    spots.add({ type: 'drum', position: [x + 1.55, y + h + 0.1, z], yaw: -Math.PI / 2 });
    pools.push({ x, y, z, r: 7, color: 0xffa870 });
    return { top: y + h + 4.1 };
  }

  function market(rnd) {
    const P = layout.PLAZAS.find((p) => p.name === 'market');
    const cx = (P.x0 + P.x1) / 2, cz = (P.z0 + P.z1) / 2, y = H(cx, cz);
    const t = taiko(cx - 0.3, y, cz);
    // strings from the tower to poles at the corners
    for (const [px, pz] of [[P.x0 + 0.6, P.z0 + 0.6], [P.x1 - 0.6, P.z0 + 0.6], [P.x0 + 0.6, P.z1 - 0.6], [P.x1 - 0.6, P.z1 - 0.6]]) {
      lanternString([cx - 0.3, t.top, cz], [px, y + 4.6, pz], 13, ['lanRed', 'lanWhite', 'lanFest'], 0.9, false);
      const F = M.frame(px, y, pz, 0);
      F.cyl(mat.lacquer, 0, 0, 0, 0.1, 0.08, 4.75, 8, 0xffffff, DC);
      F.blob(mat.gold, 0, 4.85, 0, 0.13, 0.15, 0.13, 0xd8a850, D);
      fp.add({ x: px, z: pz, r: 0.3 }, 'prop');
    }
    const row = (kinds, x0, z0, dx, dz, yaw) => kinds.forEach((k, i) => stall(x0 + dx * i, z0 + dz * i, yaw, k, rnd));
    row(['veg', 'fish', 'pot', 'sweet'], P.x0 + 5, P.z0 + 1.9, 6.4, 0, 0);
    row(['mask', 'toy', 'soba', 'umbrella'], P.x0 + 5, P.z1 - 1.9, 6.4, 0, Math.PI);
    row(['cloth', 'fan', 'sweet'], P.x1 - 1.9, P.z0 + 7.5, 0, 5.2, -Math.PI / 2);
    // shoppers circle the tower and a dance ring
    const ring = [];
    for (let i = 0; i <= 24; i++) { const a = (i / 24) * Math.PI * 2; ring.push([cx - 0.3 + Math.cos(a) * 5.4, y, cz + Math.sin(a) * 5.4]); }
    spots.add({ type: 'walk', path: ring, loop: true, width: 1.2, dance: true });
    spots.add({ type: 'walk', path: [[109, y, cz - 4], [119, y, cz - 6], [130, y, cz - 7.2], [137, y, cz - 4], [137.5, y, cz + 4], [128, y, cz + 7.4], [118, y, cz + 6], [109, y, cz + 2]], loop: true, width: 2.2 });
    for (const [px, pz, a] of [[P.x0 + 2, cz - 3, 1.2], [P.x0 + 2.6, cz - 2.2, -2], [cx + 6, cz + 2, 0.4], [cx - 7, cz + 5.5, 2.4]]) spots.add({ type: 'shop', position: [px, y, pz], yaw: a });
    spots.add({ type: 'carry', position: [P.x0 + 3, y, cz + 8], yaw: Math.PI / 2 });
    spots.add({ type: 'cat', position: [P.x0 + 5.6, y, P.z0 + 1.2], yaw: 1 });
  }

  // ---------- food carts and stalls in the gaps along the streets ----------
  function streetStalls(rnd) {
    const list = [
      [103.2, 63.5, Math.PI / 2, 'soba'], [103.2, 58.4, Math.PI / 2, 'toy'], [113.0, 88, -Math.PI / 2, 'sweet'],
      [137, 29.2, 0, 'veg'], [142, 29.2, 0, 'fan'], [86, 29.2, 0, 'sweet'],
      [160.5, 38.8, Math.PI, 'fish'], [20, 80.8, Math.PI, 'mask'], [33, 80.8, Math.PI, 'pot'],
      [96, -39.6, Math.PI, 'sweet'], [70, -39.6, Math.PI, 'soba'],
    ];
    for (const [x, z, yaw, k] of list) {
      if (fp.blocked(x, z, 0.9, { only: ['lot', 'water', 'prop'] })) continue;
      stall(x, z, yaw, k, rnd);
    }
  }

  // ---------- carp streamers ----------
  function koinobori(x, z, k = 1) {
    const y = H(x, z);
    const windYaw = Math.atan2(0.34, 0.94); // local +x streams down the wind
    const F = M.frame(x, y, z, windYaw);
    const h = 12.5 * k;
    F.cyl(mat.woodDark, 0, 0, 0, 0.13 * k, 0.07 * k, h, 8, 0xc8a878, DC);
    F.blob(mat.gold, 0, h + 0.2, 0, 0.2 * k, 0.2 * k, 0.2 * k, 0xffd070, DC);
    for (let a = 0; a < 6; a++) F.box(mat.gold, Math.cos((a / 6) * Math.PI * 2) * 0.28 * k, h + 0.18, Math.sin((a / 6) * Math.PI * 2) * 0.28 * k, 0.05, 0.05, 0.05, 0xffd070, D);
    const carp = [[0x22222a, 0xd8b060, 3.6], [0xc02818, 0xf4ecd8, 3.0], [0x2a58a8, 0xe8e0d0, 2.5], [0xe0701c, 0xf4ecd8, 2.0]];
    let top = h - 0.7 * k;
    const r = uv.white;
    for (const [body, belly, len0] of carp) {
      const len = len0 * k, rad = len * 0.13;
      const segs = 8, sides = 10;
      const ringAt = (i) => {
        const t = i / segs;
        const rr = rad * (t < 0.15 ? 0.75 + t * 1.8 : 1.02 - Math.pow((t - 0.15) / 0.85, 1.6) * 0.62);
        const cy = top - rad - t * t * len * 0.26 + Math.sin(t * 5.5) * 0.11 * t * k;
        const cz = Math.sin(t * 7) * 0.14 * t * k;
        const out = [];
        for (let s = 0; s <= sides; s++) {
          const a = (s / sides) * Math.PI * 2;
          out.push([0.1 + t * len, cy + Math.sin(a) * rr, cz + Math.cos(a) * rr * 0.62]);
        }
        return out;
      };
      const rings = [];
      for (let i = 0; i <= segs; i++) rings.push(ringAt(i));
      for (let i = 0; i < segs; i++) for (let s = 0; s < sides; s++) {
        const a = (s / sides) * Math.PI * 2;
        const col = i === 0 ? 0xf4ecd8 : Math.sin(a) < -0.45 ? belly : (i + s) % 2 ? body : scaleColor(body, 1.35);
        const w0 = 0.18 * Math.pow(i / segs, 1.3), w1 = 0.18 * Math.pow((i + 1) / segs, 1.3);
        F.quad(atlas.cloth, rings[i][s], rings[i + 1][s], rings[i + 1][s + 1], rings[i][s + 1], col, { cast: true, uv: r, sway: [w0, w1, w1, w0] });
      }
      // tail and eye
      const e = rings[segs];
      const end = e[0];
      for (const up of [1, -1]) F.quad(atlas.cloth, [end[0] - 0.05, (e[3][1] + e[8][1]) / 2, e[3][2]], [end[0] + len * 0.2, (e[3][1] + e[8][1]) / 2 + up * rad * 0.95, e[3][2]], [end[0] + len * 0.1, (e[3][1] + e[8][1]) / 2 + up * rad * 0.1, e[3][2]], [end[0] - 0.05, (e[3][1] + e[8][1]) / 2, e[3][2]], body, { cast: false, uv: r, sway: [0.19, 0.24, 0.22, 0.19] });
      for (const s of [1, -1]) {
        const c = rings[1][0];
        const cy = (rings[1][3][1] + rings[1][8][1]) / 2;
        F.blob(mat.plain, c[0], cy + rad * 0.34, s * rad * 0.66, rad * 0.24, rad * 0.24, rad * 0.08, 0xf4f0e8, D);
        F.blob(mat.plain, c[0] - 0.02, cy + rad * 0.34, s * rad * 0.73, rad * 0.12, rad * 0.12, rad * 0.05, 0x101014, D);
      }
      F.box(mat.woodDark, 0.06, top - rad, 0, 0.12, 0.02, 0.02, 0xffffff, D);
      top -= rad * 2 + 0.55 * k;
    }
    fp.add({ x, z, r: 0.6 }, 'prop');
  }

  // ---------- hinomi: the fire watch tower ----------
  function fireTower(x, z, hgt = 12) {
    const y = H(x, z);
    const F = M.frame(x, y, z, 0);
    const b = 1.5, t = 0.8;
    const at = (k, sx, sz) => [sx * (b + (t - b) * k), k * hgt, sz * (b + (t - b) * k)];
    const corners = [[1, 1], [-1, 1], [-1, -1], [1, -1]];
    for (const [sx, sz] of corners) F.beam(mat.woodDark, at(0, sx, sz), at(1, sx, sz), 0.2, 0.2, 0xffffff, {});
    for (let j = 0; j < 4; j++) {
      const k0 = j / 4, k1 = (j + 1) / 4;
      for (let s = 0; s < 4; s++) {
        const [ax, az] = corners[s], [bx, bz] = corners[(s + 1) % 4];
        F.beam(mat.woodDark, at(k1, ax, az), at(k1, bx, bz), 0.1, 0.14, 0xffffff, { cast: false });
        F.beam(mat.woodDark, at(k0, ax, az), at(k1, bx, bz), 0.07, 0.07, 0xd8c0b0, { fine: true, cast: false, ends: false });
        F.beam(mat.woodDark, at(k0, bx, bz), at(k1, ax, az), 0.07, 0.07, 0xd8c0b0, { fine: true, cast: false, ends: false });
      }
    }
    props.ladder(F, 0, 0, 2.3, 0, hgt, 0.95, 0.5);
    F.box(mat.wood, 0, hgt, 0, 2.4, 0.14, 2.4, 0xb89878);
    for (let s = 0; s < 4; s++) {
      const G = F.sub(0, 0, 0, (s * Math.PI) / 2);
      G.box(mat.woodDark, 0, hgt + 0.95, 1.15, 2.45, 0.09, 0.09, 0xffffff, { cast: false, grain: true });
      for (let i = 0; i <= 5; i++) G.box(mat.woodDark, -1.15 + i * 0.46, hgt + 0.14, 1.15, 0.07, 0.82, 0.07, 0xffffff, D);
    }
    for (const [sx, sz] of corners) F.box(mat.woodDark, sx * 0.95, hgt + 0.1, sz * 0.95, 0.12, 2.1, 0.12, 0xffffff, DC);
    roofs.roof(F, { type: 'pyramid', w: 3.0, d: 3.0, y: hgt + 2.2, rise: 0.9, lift: 0.18, caps: 15, raft: 15, finial: 'oni', ns: 4 });
    F.lathe(mat.bronze, 0, hgt + 1.35, 0, [[0.34, 0], [0.28, 0.12], [0.26, 0.45], [0.16, 0.62], [0.001, 0.66]], 10, 0xc8b890, DC);
    F.box(mat.lacquerBlack, 0, hgt + 2.0, 0, 0.05, 0.3, 0.05, 0xffffff, D);
    props.lantern(F, 0.9, hgt + 1.45, 1.25, 0.2, 0.48, 'lanRed');
    sign(F, '火の見', 'kanban', 1.2, 0.45, 0, hgt + 0.55, 1.22);
    fp.add({ x, z, w: 3.6, d: 4.2 }, 'prop');
    spots.add({ type: 'cat', position: [x + 0.8, y + hgt + 0.14, z - 0.8], yaw: 2 });
  }

  // ---------- canal lamps and posts ----------
  function canalsides(rnd) {
    for (const c of layout.canals) {
      const pts = layout.smoothPath(c.pts, 2.6);
      for (const side of [1, -1]) {
        let prev = null;
        for (let i = 1; i < pts.length - 1; i++) {
          const a = pts[i - 1], b = pts[i + 1], p = pts[i];
          const l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
          const o = side * (c.width / 2 + 0.72);
          const x = p[0] - ((b[1] - a[1]) / l) * o, z = p[1] + ((b[0] - a[0]) / l) * o;
          const onBridge = layout.bridges.some((br) => layout.segDist(x, z, br.a[0], br.a[2], br.b[0], br.b[2]).d < br.width / 2 + 0.9);
          const clear = !onBridge && layout.rimDistance(x, z) > 2.5 && !layout.waterAt(x, z, 0.1) && !fp.blocked(x, z, 0.15, { only: ['lot', 'prop'] });
          if (!clear) { prev = null; continue; }
          const y = H(x, z);
          if (Math.abs(y - 2.6) > 0.6) { prev = null; continue; }
          const F = M.frame(x, y, z, 0);
          F.box(mat.stone, 0, 0, 0, 0.18, 0.62, 0.18, 0xd8d0c4, DC);
          F.blob(mat.stone, 0, 0.66, 0, 0.13, 0.09, 0.13, 0xd8d0c4, D);
          if (prev && Math.hypot(prev[0] - x, prev[2] - z) < 3.6) {
            const dx = prev[0] - x, dy = prev[1] - y, dz = prev[2] - z;
            F.beam(mat.woodDark, [0, 0.5, 0], [dx, dy + 0.5, dz], 0.07, 0.09, 0xd8a890, { fine: true, cast: false, ends: false });
          }
          prev = [x, y, z];
          if (i % 7 === 3) {
            const yaw = Math.atan2(b[0] - a[0], b[1] - a[1]) + (side > 0 ? -1 : 1) * Math.PI / 2;
            props.andon(F.sub(0, 0, 0, yaw), 0, 0.6, 0, 1.0);
            pools.push({ x, y, z, r: 1.7, color: 0xffc890 });
          }
        }
      }
    }
  }

  // ---------- quayside cargo ----------
  function quayside(rnd) {
    for (let z = 54; z < 130; z += 6.3) {
      if ([64, 86, 104].some((p) => Math.abs(z - p) < 3.6)) continue;
      const x = 8.1;
      const F = M.frame(x, H(x, z) > 1.5 ? H(x, z) : 2.6, z, Math.PI / 2);
      const kind = rnd.int(0, 5);
      if (kind === 0) { for (let i = 0; i < 4; i++) props.sack(F, (i % 2) * 0.62 - 0.4, Math.floor(i / 2) * 0.34, rnd.float(-0.1, 0.1), rnd.float(-0.2, 0.2)); }
      else if (kind === 1) props.taruStack(F, 0, 0, 0, rnd.float(-0.2, 0.2), 3, rnd.int(0, 3));
      else if (kind === 2) { props.crate(F, -0.5, 0, 0, 0.75, rnd.float(-0.3, 0.3)); props.crate(F, 0.3, 0, 0.1, 0.62, rnd.float(-0.3, 0.3)); props.crate(F, -0.15, 0.55, 0.02, 0.55, rnd.float(-0.5, 0.5)); }
      else if (kind === 3) { for (let i = 0; i < 3; i++) props.barrel(F, -0.65 + i * 0.66, 0, rnd.float(-0.15, 0.15), 0.3, 0.75); }
      else if (kind === 4) props.cart(F, 0, 0, 0, Math.PI / 2 + rnd.float(-0.2, 0.2), rnd.int(0, 2));
      else { // fishing nets drying on a frame
        for (const s of [1, -1]) F.cyl(mat.woodDark, s * 1.1, 0, 0, 0.05, 0.04, 1.9, 5, 0xffffff, DC);
        F.beam(mat.woodLight, [-1.2, 1.82, 0], [1.2, 1.82, 0], 0.05, 0.05, 0xc0a880, DC);
        for (let i = 0; i <= 14; i++) {
          const x0 = -1.05 + i * 0.15;
          F.beam(mat.plain, [x0, 1.82, 0], [x0 + 0.34, 0.35, 0.28], 0.012, 0.012, 0x6a5a40, D);
          F.beam(mat.plain, [x0, 1.82, 0], [x0 - 0.34, 0.35, 0.28], 0.012, 0.012, 0x6a5a40, D);
        }
        for (let i = 0; i < 6; i++) F.blob(mat.woodLight, -0.9 + i * 0.36, 0.36, 0.29, 0.06, 0.04, 0.04, 0xa88a60, D);
      }
      fp.add({ x, z, r: 1.3 }, 'prop');
      if (rnd.chance(0.35)) spots.add({ type: 'carry', position: [10.4, 2.6, z + 1.6], yaw: rnd.chance(0.5) ? 0 : Math.PI });
      if (rnd.chance(0.3)) spots.add({ type: 'cat', position: [x + 0.2, 3.35, z + 0.4], yaw: rnd.float(0, 6) });
    }
    for (const [z, kind] of [[60.5, 'fish'], [79, 'soba'], [95.5, 'fish'], [124, 'veg']]) {
      if (!fp.blocked(15.6, z, 1.0, { only: ['lot', 'water', 'prop'] })) stall(15.6, z, -Math.PI / 2, kind, rnd);
    }
    for (let z = 58; z < 128; z += 14) {
      const F = M.frame(7.3, 2.6, z, -Math.PI / 2);
      props.andon(F, 0, 0, 0, 1.55);
      pools.push({ x: 8, y: 2.6, z, r: 2.4, color: 0xffc890 });
    }
  }

  // ---------- back yards ----------
  function shed(F, rnd, lantern) {
    const w = rnd.float(2.4, 3.4), d = rnd.float(2.0, 2.6), h = rnd.float(2.1, 2.5);
    F.box(mat.wood, 0, -0.3, 0, w, h + 0.3, d, rnd.pick([0xb89880, 0x8a6a58, 0xffffff]));
    for (const sx of [1, -1]) for (const sz of [1, -1]) F.box(mat.woodDark, (sx * w) / 2, 0, (sz * d) / 2, 0.14, h, 0.14, 0xffffff, DC);
    F.box(mat.woodDark, -w * 0.18, 0, d / 2 + 0.02, 0.95, 1.85, 0.04, 0xffffff, D);
    glowQuad(F, w * 0.1, w * 0.38, 0.95, 1.55, d / 2 + 0.015, rnd.pick(['win0', 'win6']), 0xc8a888);
    roofs.roof(F, { type: 'gable', ridge: rnd.chance(0.5) ? 'x' : 'z', w: w + 0.8, d: d + 0.8, y: h, rise: 0.8, lift: 0.12, caps: FRONT, finial: 'none', gableMat: mat.wood, gableColor: 0xa08068, tileColor: rnd.pick([[1, 1, 1], [1.15, 1, 0.85], [0.8, 0.82, 0.9]]), ns: 3, nu: 2 });
    if (lantern) props.lantern(F, w * 0.42, 1.45, d / 2 + 0.3, 0.14, 0.32, 'lanRed');
  }
  function garden(F, rnd) {
    F.box(mat.soil, 0, -0.1, 0, 2.8, 0.2, 2.6, 0xffffff, DC);
    for (let j = 0; j < 4; j++) for (let i = 0; i < 5; i++) F.blob(mat.plain, -1.05 + i * 0.52, 0.18, -0.9 + j * 0.6, 0.17, 0.13 + (j % 2) * 0.12, 0.17, rnd.pick([0x6a9a38, 0x8ab848, 0x4a7a30]), D, 0.5, i * 7 + j);
    for (let i = 0; i < 6; i++) F.box(mat.woodLight, -1.3 + i * 0.52, 0, 0.9, 0.025, 0.95, 0.025, 0xc0a868, D);
    props.fence(F, -1.6, -1.5, 1.6, -1.5, 0, 0.7, 0);
  }

  function backyards(rnd) {
    const lines = layout.plantLines.map((p) => p.pts);
    const nearTreeLine = (x, z) => lines.some((pts) => { for (let i = 0; i + 1 < pts.length; i++) if (layout.segDist(x, z, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1]).d < 2.6) return true; return false; });
    let count = 0, k = 0;
    for (let gz = -110; gz <= 206; gz += 5.2) {
      for (let gx = 14; gx <= 292; gx += 5.2) {
        const x = gx + rnd.float(-1.3, 1.3), z = gz + rnd.float(-1.3, 1.3);
        const roll = rnd(), pick = rnd(), yawJ = rnd.float(-0.12, 0.12);
        if (!layout.pointInPolygon(x, z, layout.CITY_ZONE) || layout.rimDistance(x, z) < 7) continue;
        if (fp.blocked(x, z, 2.15)) continue;
        if (nearTreeLine(x, z)) continue;
        if (layout.HANAMI_LAWNS.some((l) => Math.hypot(x - l.x, z - l.z) < l.r + 1)) continue;
        const y = H(x, z);
        if (Math.max(Math.abs(H(x + 2, z) - y), Math.abs(H(x - 2, z) - y), Math.abs(H(x, z + 2) - y), Math.abs(H(x, z - 2) - y)) > 0.45) continue;
        if (roll > 0.66) continue; // leave room for trees
        // turn to face the nearest street, square with the houses
        const near = layout.roadDistance(x, z);
        const yaw = (near.edge < 40 ? Math.round(rnd.float(0, 3.99)) : 0) * (Math.PI / 2) + yawJ;
        const F = M.frame(x, y, z, yaw);
        k++;
        if (pick < 0.3) { shed(F, rnd, rnd.chance(0.4)); if (rnd.chance(0.5)) props.firewood(F, 0, 0, 1.55, 1.3, 4); }
        else if (pick < 0.46) { props.laundry(F, -1.7, 0, 1.7, 0.2, 0, rnd); props.bucket(F, -1.2, 0, 0.6, 0.26, 0.22); if (rnd.chance(0.5)) props.basket(F, 1.1, 0, 0.7, 0xe8e0d0, k); }
        else if (pick < 0.57) { garden(F, rnd); if (rnd.chance(0.3)) spots.add({ type: 'carry', position: F.world(0, 0, 1.75), yaw: yaw + Math.PI }); }
        else if (pick < 0.66) { for (let i = 0; i < rnd.int(2, 5); i++) props.barrel(F, rnd.float(-1.2, 1.2), 0, rnd.float(-1, 1), rnd.float(0.26, 0.38), rnd.float(0.6, 0.85)); props.crate(F, rnd.float(-1, 1), 0, rnd.float(0.8, 1.4), 0.6, rnd.float(0, 1)); }
        else if (pick < 0.72) { props.well(F, 0, 0, 0, 0); if (rnd.chance(0.5)) spots.add({ type: 'carry', position: F.world(0, 0, 1.6), yaw: yaw + Math.PI }); }
        else if (pick < 0.8) { props.fence(F, -1.8, -1.2, 1.8, -1.2, 0, 1.35, rnd.int(0, 1)); for (let i = 0; i < 4; i++) props.potPlant(F, -1.2 + i * 0.8, 0, -0.75, rnd.int(0, 999), rnd.float(0.9, 1.5)); if (rnd.chance(0.5)) props.bench(F, 0, 0, 0.2, 1.5, 0, false); }
        else if (pick < 0.85) { props.jizo(F, 0, 0, 0, 0); if (rnd.chance(0.6)) spots.add({ type: 'pray', position: F.world(0, 0, 1.15), yaw: yaw + Math.PI }); }
        else if (pick < 0.93) { props.cart(F, 0, 0, 0, rnd.float(-0.4, 0.4), rnd.int(0, 2)); props.sack(F, 1.3, 0, 0.3, 0.5); props.sack(F, 1.45, 0.3, 0.1, 1.2); }
        else { props.bench(F, -0.5, 0, 0, 1.7, 0, true); props.parasol(F, 0.9, 0, -0.2, rnd.pick([0xc22a18, 0xd8701c]), 0.9); spots.add({ type: 'tea', position: F.world(-0.9, 0.46, 0), yaw, pose: 'sit' }); spots.add({ type: 'sit', position: F.world(-0.1, 0.46, 0), yaw: yaw - 0.3, pose: 'sit' }); }
        if (rnd.chance(0.07)) spots.add({ type: 'cat', position: F.world(rnd.float(-1.5, 1.5), 0, 1.8), yaw: rnd.float(0, 6) });
        if (rnd.chance(0.09)) spots.add({ type: 'sweep', position: F.world(rnd.float(-1, 1), 0, 2.0), yaw: rnd.float(0, 6) });
        fp.add({ x, z, r: 2.0 }, 'prop');
        count++;
      }
    }
    return count;
  }

  // ---------- roadside shrine and carpenters' yard ----------
  function roadShrine(x, z, yaw) {
    const F = M.frame(x, H(x, z), z, yaw);
    for (const [dz, s] of [[1.7, 1], [0.7, 0.9]]) {
      for (const p of kit.arch.torii({ width: 1.9 * s, height: 2.3 * s })) F.geo(p.mat, p.geo, 0, 0, dz, 0xffffff, { cast: true });
    }
    F.box(mat.stone, 0, 0, -0.9, 2.2, 0.5, 1.6, 0xd8d0c4);
    F.box(mat.wood, 0, 0.5, -1.1, 1.2, 1.1, 0.8, 0x9a6a50, DC);
    glowQuad(F, -0.35, 0.35, 0.62, 1.3, -0.69, 'win1', 0xd8b090);
    roofs.roof(F.sub(0, 0, -1.05), { type: 'gable', w: 2.0, d: 1.7, y: 1.62, rise: 0.6, lift: 0.14, caps: FRONT, finial: 'oni', woodMat: mat.lacquer, tileMat: mat.copperRoof });
    for (const s of [1, -1]) {
      props.lantern(F, s * 0.82, 0.9, -0.35, 0.14, 0.34, 'lanWhiteGoshin');
      F.box(mat.stone, s * 1.25, 0, 0.1, 0.45, 0.6, 0.45, 0xd8d0c4, DC);
      F.blob(mat.stone, s * 1.25, 0.82, 0.1, 0.17, 0.24, 0.22, 0xc8c4b8, DC);
      F.blob(mat.stone, s * 1.25, 1.08, 0.22, 0.12, 0.12, 0.14, 0xc8c4b8, D);
      F.box(mat.cloth, s * 1.25, 0.82, 0.27, 0.2, 0.14, 0.12, 0xc0281a, D);
    }
    fp.add({ x, z, r: 2.5 }, 'prop');
    spots.add({ type: 'pray', position: F.world(0, 0, 2.6), yaw: yaw + Math.PI });
    pools.push({ x: F.world(0, 0, 0.6)[0], y: H(x, z), z: F.world(0, 0, 0.6)[2], r: 2.6, color: 0xffb070 });
  }

  function carpentry(x, z, yaw, rnd) {
    const F = M.frame(x, H(x, z), z, yaw);
    // a half raised timber frame
    for (const sx of [-2.2, 0, 2.2]) for (const sz of [-3.6, -1.4]) F.box(mat.woodLight, sx, 0, sz, 0.16, 2.6, 0.16, 0xd0a878, DC);
    for (const sz of [-3.6, -1.4]) F.box(mat.woodLight, 0, 2.6, sz, 4.8, 0.18, 0.18, 0xd0a878, { cast: true, grain: true });
    for (const sx of [-2.2, 0, 2.2]) F.box(mat.woodLight, sx, 2.78, -2.5, 0.14, 0.14, 2.6, 0xd0a878, DC);
    F.beam(mat.woodLight, [-2.2, 3.55, -2.5], [2.2, 3.55, -2.5], 0.16, 0.16, 0xd0a878, DC);
    for (const sx of [-2.2, 0, 2.2]) F.box(mat.woodLight, sx, 2.78, -2.5, 0.12, 0.8, 0.12, 0xd0a878, D);
    for (let i = 0; i < 12; i++) F.box(mat.woodLight, 2.9 + (i % 4) * 0.26, Math.floor(i / 4) * 0.17, 0.2, 0.2, 0.13, 3.4, 0xc89c68, DC);
    for (const sx of [-1.6, 0.1]) {
      F.box(mat.woodDark, sx, 0.55, 0.4, 0.12, 0.12, 1.1, 0xffffff, D);
      for (const s of [1, -1]) F.beam(mat.woodDark, [sx + s * 0.25, 0, 0.4], [sx, 0.6, 0.4], 0.08, 0.08, 0xffffff, D);
    }
    F.box(mat.woodLight, -0.75, 0.67, 0.55, 2.6, 0.12, 0.22, 0xe0b880, DC);
    for (let i = 0; i < 36; i++) F.blob(mat.plain, rnd.float(-2.2, 0.8), 0.03, rnd.float(-0.1, 1.3), 0.08, 0.03, 0.06, 0xe8c890, D, 0.8, i);
    props.ladder(F, -2.6, 0, 0.2, -2.3, 2.7, -1.3);
    props.crate(F, 1.6, 0, 1.4, 0.6, 0.4);
    sign(F, '大工', 'kanbanLight', 1.1, 0.5, 0, 2.3, -1.3);
    fp.add({ x, z, w: 8, d: 6, yaw }, 'prop');
    spots.add({ type: 'woodwork', position: F.world(-0.75, 0, 1.15), yaw: yaw + Math.PI });
    spots.add({ type: 'woodwork', position: F.world(-2.3, 0, 0.55), yaw: yaw + Math.PI / 2 });
    spots.add({ type: 'woodwork', position: F.world(2.2, 0, 1.4), yaw: yaw - 2.6 });
    spots.add({ type: 'carry', position: F.world(3.6, 0, 2.4), yaw: yaw - 1.6 });
  }

  function buildAll() {
    const rnd = rng('streets');
    festivalStrings(rnd);
    market(rng('market'));
    streetStalls(rng('stalls'));
    roadShrine(97.6, 76.5 - 11, Math.PI / 2);
    fireTower(98.2, 81.6 + 0.2, 12.5);
    // no third tower in the upper town: it would cut across the grand pagoda
    if (!fp.blocked(198, 52, 1.6, { only: ['lot', 'road', 'water'] })) fireTower(198, 52, 11);
    for (const [x, z, k] of [[113.6, 70, 1], [66, 92, 0.85], [164, 128, 0.95], [236, 60, 0.8], [96, 190, 0.85], [150, -30, 0.9]]) {
      if (!fp.blocked(x, z, 0.4, { only: ['lot', 'road', 'water'] })) koinobori(x, z, k);
    }
    for (const [x, z, yaw] of [[74, 95.5, 0], [221, 95.5, 0], [161, 57, 0]]) if (!fp.blocked(x, z, 2.5, { only: ['lot', 'water', 'prop'] })) carpentry(x, z, yaw, rnd);
    banners(rng('banners'));
    canalsides(rng('canals'));
    quayside(rng('quay'));
    const yards = backyards(rng('yards'));
    return { yards };
  }

  /** Paper pinwheels on the toy stalls: one instanced mesh, spun as a function of time. */
  function buildPinwheels() {
    if (!pinwheels.length) return;
    const pos = [], col = [];
    for (let i = 0; i < 4; i++) {
      const a = (i / 4) * Math.PI * 2, b = a + Math.PI / 2;
      const shade = i % 2 ? 1 : 0.7;
      pos.push(0, 0, 0, Math.cos(a) * 0.15, Math.sin(a) * 0.15, 0.015, Math.cos(b) * 0.075, Math.sin(b) * 0.075, 0);
      for (let k = 0; k < 3; k++) col.push(shade, shade, shade);
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
    g.computeVertexNormals();
    const m = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.8, side: THREE.DoubleSide });
    m.name = 'city-pinwheel';
    const mesh = new THREE.InstancedMesh(g, m, pinwheels.length);
    mesh.castShadow = false;
    mesh.userData.farShadow = false;
    const c = new THREE.Color();
    const q = new THREE.Quaternion(), e = new THREE.Euler(), p = new THREE.Vector3(), s = new THREE.Vector3(1, 1, 1), mm = new THREE.Matrix4();
    pinwheels.forEach((w, i) => mesh.setColorAt(i, c.set(w.color)));
    const update = (t) => {
      pinwheels.forEach((w, i) => {
        q.setFromEuler(e.set(0, w.yaw, t * w.speed + w.phase, 'YXZ'));
        mesh.setMatrixAt(i, mm.compose(p.set(w.x, w.y, w.z), q, s));
      });
      mesh.instanceMatrix.needsUpdate = true;
    };
    update(0);
    mesh.computeBoundingSphere();
    kit.lod.register(mesh, 120);
    root.add(mesh);
    ctx.onUpdate(update);
  }

  return { buildAll, buildPinwheels, lanternString, stall, koinobori };
}
