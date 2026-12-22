// The castle: curved dry-stone base, a five tier keep with copper roofs, triangular and undulating gables and
// gold shachi, white plaster walls with loopholes round the platform, corner turrets and a gatehouse.
import { N, S, D, DC, scaleColor, FACE } from './mesher.js';
import { ALL, FRONT, BACK } from './roofs.js';

export function createCastle({ ctx, kit, atlas, roofs, props, spots, pools, M, layout, rng, pagodas }) {
  const mat = kit.mat, uv = atlas.uv;
  const C = layout.CASTLE, P = C.platform, y0 = C.y;
  const fp = ctx.footprints;
  const WHITE = 0xf6f1e4;
  const COPPER = [1, 1.02, 1.05];

  /** Battered base with the concave curve of real ishigaki, big quoin stones at the corners. */
  function stoneBase(F, w, d, h, batter, rnd) {
    const off = (t) => batter * Math.pow(1 - t, 2.1);
    for (let s = 0; s < 4; s++) {
      const G = F.sub(0, 0, 0, (s * Math.PI) / 2);
      const hw = (s % 2 ? d : w) / 2, hd = (s % 2 ? w : d) / 2;
      const rows = [];
      for (let j = 0; j <= 8; j++) {
        const t = j / 8, o = off(t);
        const row = [];
        for (let i = 0; i <= 8; i++) {
          const a = (i / 8) * 2 - 1;
          row.push([a * (hw + o), t * h, hd + o, a * (hw + o), t * h * 1.08]);
        }
        rows.push(row);
      }
      G.grid(mat.stoneWall, rows, 0xf2ece2);
      // alternating long and short corner stones, dressed flush to the batter so they read as part of the wall
      const offL = (t) => { const k = Math.min(7, Math.floor(t * 8)); return off(k / 8) + (off((k + 1) / 8) - off(k / 8)) * (t * 8 - k); };
      const n = Math.floor(h / 0.56);
      for (let j = 0; j < n; j++) {
        const y0 = (j / n) * h + 0.02, y1 = ((j + 1) / n) * h - 0.02;
        const z0 = hd + offL(y0 / h) + 0.035, z1 = hd + offL(y1 / h) + 0.035;
        const x0 = hw + offL(y0 / h) + 0.035, x1 = hw + offL(y1 / h) + 0.035;
        for (const end of [1, -1]) {
          const len = (j % 2 === 0) === (end > 0) ? 0.95 : 1.75;
          const col = rnd.pick([0xc8c0b0, 0xbab2a2, 0xd4ccbc]);
          const inner = x1 - len;
          const A = [end * (end > 0 ? inner : x0), y0, z0], B = [end * (end > 0 ? x0 : inner), y0, z0];
          const Cq = [end * (end > 0 ? x1 : inner), y1, z1], Dq = [end * (end > 0 ? inner : x1), y1, z1];
          G.quad(mat.stone, A, B, Cq, Dq, col, { cast: false });
          G.quad(mat.stone, Dq, Cq, [Cq[0], y1, z1 - 0.12], [Dq[0], y1, z1 - 0.12], col, { cast: false }); // its ledge
        }
      }
    }
    F.box(mat.stone, 0, h - 0.12, 0, w + 0.35, 0.28, d + 0.35, 0xd8d0c2);
  }

  /** Barred window on the +z face of frame G. */
  function keepWindow(G, x, y, z, w, h, lit) {
    G.quad(lit ? atlas.glow : mat.lacquerBlack, [x - w / 2, y, z + 0.015], [x + w / 2, y, z + 0.015], [x + w / 2, y + h, z + 0.015], [x - w / 2, y + h, z + 0.015], lit ? 0xffc890 : 0x302828, { cast: false, uv: lit ? uv.glowDim : undefined });
    const n = Math.max(2, Math.round(w / 0.26));
    for (let i = 1; i < n; i++) G.box(mat.plaster, x - w / 2 + (i * w) / n, y, z + 0.05, 0.085, h, 0.07, WHITE, { fine: true, cast: false, faces: FACE.px | FACE.nx | FACE.pz });
    G.box(mat.woodDark, x, y - 0.1, z + 0.08, w + 0.22, 0.11, 0.17, 0xffffff, { cast: false, grain: true });
    G.box(mat.woodDark, x, y + h, z + 0.08, w + 0.22, 0.11, 0.17, 0xffffff, { cast: false, grain: true });
    for (const s of [1, -1]) G.box(mat.woodDark, x + s * (w / 2 + 0.05), y, z + 0.06, 0.1, h, 0.12, 0xffffff, { cast: false });
  }

  /** One storey: black boarded dado, white plaster above, barred windows and loopholes. */
  function storey(F, w, d, y, h, rnd, { dado = 0.42, windows = true } = {}) {
    F.box(mat.plaster, 0, y, 0, w, h, d, WHITE);
    const dh = h * dado;
    F.box(mat.wood, 0, y, 0, w + 0.14, dh, d + 0.14, 0x3c3438);
    for (let s = 0; s < 4; s++) {
      const G = F.sub(0, y, 0, (s * Math.PI) / 2);
      const hw = (s % 2 ? d : w) / 2, hd = (s % 2 ? w : d) / 2;
      const nb = Math.round((hw * 2) / 0.75);
      for (let i = 0; i <= nb; i++) G.box(mat.woodDark, -hw + (i * hw * 2) / nb, 0, hd + 0.08, 0.09, dh, 0.06, 0xffffff, { fine: true, cast: false, faces: FACE.px | FACE.nx | FACE.pz });
      G.box(mat.woodDark, 0, dh, hd + 0.06, hw * 2 + 0.26, 0.14, 0.14, 0xffffff, { cast: false, grain: true });
      G.box(mat.woodDark, 0, h - 0.4, hd + 0.03, hw * 2 + 0.12, 0.1, 0.07, 0xffffff, { cast: false, grain: true });
      if (windows) {
        const nw = Math.max(2, Math.floor((hw * 2 - 1.6) / 3.1));
        for (let i = 0; i < nw; i++) {
          const x = -hw + ((i + 0.5) * hw * 2) / nw;
          keepWindow(G, x, dh + 0.42, hd, 1.25, Math.max(0.8, h - dh - 1.1), rnd.chance(0.28));
        }
      }
      // loopholes in the dado
      for (let x = -hw + 1.1; x < hw - 0.8; x += 2.3) {
        const G2 = G.sub(x, dh * 0.5, hd + 0.085);
        G2.box(mat.plaster, 0, -0.17, 0, 0.3, 0.34, 0.04, WHITE, D);
        G2.box(mat.lacquerBlack, 0, -0.11, 0.022, 0.16, 0.22, 0.01, 0x181414, D);
      }
    }
  }

  /** Triangular dormer gable riding on the front slope of a skirt roof. */
  function chidori(G, x, eave, roofHalf, innerHalf, rise, gw) {
    const front = roofHalf - 0.75, back = innerHalf - 0.6;
    const u = (roofHalf - front) / Math.max(0.5, roofHalf - innerHalf);
    const ys = eave + rise * (0.45 * u + 0.55 * Math.pow(u, 2.4)) + 0.28;
    roofs.roof(G.sub(x, 0, (front + back) / 2), { type: 'gable', ridge: 'z', w: gw, d: front - back, y: ys, rise: gw * 0.4, lift: 0.22, tileMat: mat.copperRoof, tileColor: COPPER, caps: 4 | 8, ribs: 4 | 8, woodMat: mat.plaster, woodColor: WHITE, hafuMat: mat.lacquerBlack, gegyoMat: mat.gold, gegyoColor: 0xe0b860, finial: 'oni', ns: 3, nu: 3 });
    G.blob(mat.gold, x, ys + gw * 0.13, front - 0.22, gw * 0.055, gw * 0.055, 0.05, 0xe8c068, S);
  }

  /** The undulating gable: a bell-curved eave carried out from the wall. */
  function karahafu(G, y, zIn, zOut, W, H) {
    const curve = (s) => H * Math.exp(-s * s * 7.5) + H * 0.3 * Math.pow(Math.abs(s), 3.5);
    const n = 24;
    const rows = [], under = [];
    for (let j = 0; j <= 3; j++) {
      const k = j / 3, z = zOut + (zIn - zOut) * k;
      const row = [], low = [];
      for (let i = 0; i <= n; i++) {
        const s = (i / n) * 2 - 1, x = (s * W) / 2;
        const yy = y + curve(s) + k * k * 0.5;
        row.push([x, yy, z, x, k * (zOut - zIn)]);
        low.push([x, yy - 0.22, z, x, k * (zOut - zIn)]);
      }
      rows.push(row);
      under.push(low);
    }
    G.grid(mat.copperRoof, rows, COPPER);
    G.grid(mat.plaster, under, WHITE, N, true);
    G.grid(mat.lacquerBlack, [under[0], rows[0]], 0x8a7a70);
    // barge board and filled gable face set back under the curve
    const pts = rows[0].map((p) => [p[0], p[1] - 0.34, zOut - 0.14]);
    G.tube(mat.lacquerBlack, pts, 0.09, 0.15, 4, 0x9a8878, { cast: false });
    G.tube(mat.gold, pts.map((p) => [p[0], p[1] - 0.17, p[2] + 0.02]), 0.04, 0.05, 4, 0xd8a850, S);
    for (let i = 0; i < n; i++) {
      const a = pts[i], b = pts[i + 1];
      G.quad(mat.plaster, [a[0], y - 0.3, zOut - 0.5], [b[0], y - 0.3, zOut - 0.5], [b[0], b[1], zOut - 0.5], [a[0], a[1], zOut - 0.5], WHITE, S);
    }
    G.tube(mat.roofRidge, rows.map((r) => [r[n / 2][0], r[n / 2][1] + 0.1, r[n / 2][2]]), 0.12, 0.16, 5, 0xffffff);
    roofs.oni(G, 0, y + curve(0) + 0.02, zOut + 0.02, 0, 0.8, 0xffffff);
    for (let i = 0; i <= n; i += 1) G.blob(mat.copperRoof, rows[0][i][0], rows[0][i][1] + 0.02, zOut + 0.02, 0.085, 0.085, 0.06, 0x9ab0a8, D);
    const c = y + curve(0) - 0.75;
    for (const [dx, dy, r] of [[0, 0, 0.3], [-0.34, -0.14, 0.16], [0.34, -0.14, 0.16], [0, -0.38, 0.14]]) G.blob(mat.gold, dx, c + dy, zOut - 0.08, r, r, 0.07, 0xe0b860, S);
  }

  function keep(rnd) {
    const F = M.frame(C.x, y0, C.z, C.yaw);
    const baseH = 6;
    stoneBase(F, C.w + 1.6, C.d + 1.4, baseH, 3.3, rnd);
    const tiers = [
      { w: 24.6, d: 20.4, h: 4.6 },
      { w: 20.2, d: 16.6, h: 3.9 },
      { w: 16.0, d: 13.0, h: 3.6 },
      { w: 12.4, d: 10.0, h: 3.4 },
      { w: 9.2, d: 7.4, h: 3.9 },
    ];
    let y = baseH;
    tiers.forEach((t, i) => {
      storey(F, t.w, t.d, y, t.h, rnd, { dado: i === 0 ? 0.55 : i === 4 ? 0.3 : 0.38 });
      const eave = y + t.h - 0.1;
      const next = tiers[i + 1];
      if (next) {
        const over = 2.1 - i * 0.14;
        const rise = 1.95 - i * 0.1;
        const rw = t.w + over * 2, rd = t.d + over * 2;
        roofs.roof(F, {
          type: 'skirt', w: rw, d: rd, inner: [next.w + 0.2, next.d + 0.2], y: eave, rise, lift: 0.85 - i * 0.07, curve: 0.55, thick: 0.3,
          tileMat: mat.copperRoof, tileColor: COPPER, ribs: ALL, caps: ALL, raft: ALL, raftLen: over * 0.95, raftSpacing: 0.55, raftMat: mat.plaster, raftColor: WHITE, raftW: 0.16, raftH: 0.16, endMat: mat.gold, endColor: 0xd8b060,
          woodMat: mat.plaster, woodColor: WHITE, ridgeScale: 1.15, ns: 10, nu: 5,
        });
        // deep white cornice under the eaves
        F.box(mat.plaster, 0, eave - 0.6, 0, t.w + 0.55, 0.42, t.d + 0.55, WHITE, { cast: false, faces: FACE.all });
        F.box(mat.plaster, 0, eave - 0.3, 0, t.w + 1.0, 0.3, t.d + 1.0, WHITE, { cast: false, faces: FACE.all });
        // gold fittings at the corners
        for (const [sx, sz] of [[1, 1], [1, -1], [-1, 1], [-1, -1]]) {
          F.blob(mat.gold, sx * (rw / 2 + 0.3), eave + 0.55, sz * (rd / 2 + 0.3), 0.17, 0.17, 0.17, 0xe8c068, S);
          pagodas.bell(F, sx * (rw / 2 + 0.22), eave + 0.45, sz * (rd / 2 + 0.22), 1.3);
        }
        const rz = rd / 2, iz = next.d / 2, rx = rw / 2, ix = next.w / 2;
        if (i === 0) {
          for (const x of [-6.2, 6.2]) { chidori(F, x, eave, rz, iz, rise, 7.0); chidori(F.sub(0, 0, 0, Math.PI), x, eave, rz, iz, rise, 7.0); }
          chidori(F.sub(0, 0, 0, Math.PI / 2), 0, eave, rx, ix, rise, 7.6);
          chidori(F.sub(0, 0, 0, -Math.PI / 2), 0, eave, rx, ix, rise, 7.6);
        } else if (i === 1) {
          karahafu(F, eave + 0.12, iz - 0.2, rz + 0.55, 9.6, 2.0);
          chidori(F.sub(0, 0, 0, Math.PI), 0, eave, rz, iz, rise, 7.2);
        } else if (i === 2) {
          chidori(F, 0, eave, rz, iz, rise, 6.4);
          chidori(F.sub(0, 0, 0, Math.PI), 0, eave, rz, iz, rise, 6.4);
        } else {
          chidori(F.sub(0, 0, 0, Math.PI / 2), 0, eave, rx, ix, rise, 4.4);
          chidori(F.sub(0, 0, 0, -Math.PI / 2), 0, eave, rx, ix, rise, 4.4);
        }
        y = eave + rise - 0.15;
      } else {
        // lookout gallery and the crowning roof
        F.box(mat.wood, 0, y - 0.02, 0, t.w + 2.0, 0.2, t.d + 2.0, 0xa87860, { faces: FACE.all });
        for (let s = 0; s < 4; s++) {
          const G = F.sub(0, y + 0.18, 0, (s * Math.PI) / 2);
          const hw = (s % 2 ? t.d : t.w) / 2 + 0.95, hd = (s % 2 ? t.w : t.d) / 2 + 0.95;
          for (const [hy, th] of [[0.92, 0.12], [0.55, 0.08], [0.12, 0.1]]) G.box(mat.lacquer, 0, hy, hd, hw * 2 + 0.3, th, th, 0xffffff, { cast: false, grain: true });
          const n = Math.round((hw * 2) / 1.2);
          for (let j = 0; j <= n; j++) G.box(mat.lacquer, -hw + (j * hw * 2) / n, 0, hd, 0.13, 0.96, 0.13, 0xffffff, { fine: true, cast: false });
          for (const sx of [-hw, hw]) G.blob(mat.gold, sx, 1.14, hd, 0.12, 0.16, 0.12, 0xe0b860, D);
        }
        F.box(mat.plaster, 0, eave - 0.45, 0, t.w + 0.6, 0.45, t.d + 0.6, WHITE, { cast: false });
        F.box(mat.gold, 0, eave - 0.55, 0, t.w + 0.3, 0.1, t.d + 0.3, 0xd8a850, S);
        roofs.roof(F, {
          type: 'irimoya', w: t.w + 4.2, d: t.d + 4.2, y: eave, rise: 4.0, lift: 1.0, curve: 0.6, thick: 0.3, gableAt: 0.5,
          tileMat: mat.copperRoof, tileColor: COPPER, ribs: ALL, caps: ALL, raft: ALL, raftLen: 1.9, raftSpacing: 0.55, raftMat: mat.plaster, raftColor: WHITE, raftW: 0.16, raftH: 0.16, endMat: mat.gold, endColor: 0xd8b060,
          woodMat: mat.plaster, woodColor: WHITE, hafuMat: mat.lacquerBlack, gegyoMat: mat.gold, gegyoColor: 0xe8c068, finial: 'shachi', ridgeScale: 1.35, ns: 12, nu: 6,
        });
        for (const [sx, sz] of [[1, 1], [1, -1], [-1, 1], [-1, -1]]) pagodas.bell(F, sx * (t.w / 2 + 2.35), eave + 0.55, sz * (t.d / 2 + 2.35), 1.3);
      }
    });
    // entrance on the south face of the base: stair and iron studded door
    const hd = (C.d + 1.4) / 2;
    const steps = 22;
    for (let i = 0; i < steps; i++) F.box(mat.stone, -5, 0, hd + 0.4 + (steps - 1 - i) * 0.3, 3.6, ((i + 1) / steps) * baseH, 0.34, i % 2 ? 0xd4cec2 : 0xc8c2b6, { cast: false });
    for (const s of [1, -1]) F.beam(mat.stone, [-5 + s * 1.95, 0.35, hd + 0.4 + steps * 0.3], [-5 + s * 1.95, baseH + 0.35, hd + 0.3], 0.4, 0.4, 0xbcb6aa, {});
    pagodas.doors(F, -5, baseH, C.d / 2 + 0.02, 3.0, 2.7, 0xffc890);
    for (const s of [1, -1]) props.lantern(F, -5 + s * 2.1, baseH + 1.5, C.d / 2 + 0.55, 0.3, 0.72, 'lanRed');
    fp.add({ x: C.x, z: C.z, w: C.w + 10, d: C.d + 10 }, 'building');
    fp.add({ x: C.x - 5, z: C.z + hd + 4, w: 5, d: 8 }, 'building');
    pools.push({ x: C.x - 5, y: y0, z: C.z + hd + 8, r: 4, color: 0xffb880 });
  }

  /** Plaster wall with stone footing, tiled cap and loopholes; outer face is local +z. */
  function dobei(x0, z0, x1, z1, y, { banners = false } = {}) {
    const len = Math.hypot(x1 - x0, z1 - z0);
    if (len < 0.5) return;
    const yaw = Math.atan2(x1 - x0, z1 - z0) - Math.PI / 2;
    const F = M.frame((x0 + x1) / 2, y, (z0 + z1) / 2, yaw);
    F.box(mat.stoneWall, 0, -0.3, 0, len, 0.95, 0.8, 0xffffff);
    F.box(mat.plaster, 0, 0.65, 0, len, 1.75, 0.46, WHITE);
    F.box(mat.woodDark, 0, 2.02, 0, len + 0.02, 0.14, 0.52, 0xffffff, { cast: false, grain: true });
    roofs.roof(F, { type: 'gable', w: len + 0.1, d: 1.35, y: 2.4, rise: 0.46, lift: 0.02, thick: 0.1, ribs: FRONT | BACK, caps: FRONT | BACK, finial: 'none', noRidge: false, ridgeScale: 0.62, gableAt: 0, ns: Math.max(2, Math.ceil(len / 4)), nu: 2, gableColor: WHITE });
    let i = 0;
    for (let x = -len / 2 + 1.2; x < len / 2 - 0.8; x += 2.1) {
      const G = F.sub(x, 1.35, 0.235);
      const kind = i++ % 3;
      if (kind === 0) G.box(mat.lacquerBlack, 0, -0.16, 0, 0.18, 0.32, 0.02, 0x141010, D);
      else if (kind === 1) G.tri(mat.lacquerBlack, [-0.15, -0.12, 0.012], [0.15, -0.12, 0.012], [0, 0.16, 0.012], 0x141010, D);
      else for (let k = 0; k < 8; k++) { const a = (k / 8) * Math.PI * 2, b = ((k + 1) / 8) * Math.PI * 2; G.tri(mat.lacquerBlack, [0, 0, 0.012], [Math.cos(a) * 0.14, Math.sin(a) * 0.14, 0.012], [Math.cos(b) * 0.14, Math.sin(b) * 0.14, 0.012], 0x141010, D); }
    }
    if (banners) for (let x = -len / 2 + 3; x < len / 2 - 1; x += 7) props.nobori(F, x - 0.36, 0, -0.9, Math.round(Math.abs(x)) % 8, 0, 5.6);
    const n = Math.ceil(len / 3);
    for (let k = 0; k < n; k++) {
      const t = (k + 0.5) / n;
      fp.add({ x: x0 + (x1 - x0) * t, z: z0 + (z1 - z0) * t, r: 1.2 }, 'building');
    }
  }

  /** Two tier corner turret. */
  function yagura(x, z, rnd) {
    const F = M.frame(x, y0, z, 0);
    stoneBase(F, 7.4, 7.4, 1.7, 0.7, rnd);
    storey(F, 6.8, 6.8, 1.7, 3.3, rnd, { dado: 0.45 });
    roofs.roof(F, { type: 'skirt', w: 9.4, d: 9.4, inner: [4.9, 4.9], y: 4.9, rise: 1.15, lift: 0.45, tileMat: mat.copperRoof, tileColor: COPPER, ribs: ALL, caps: ALL, raft: ALL, raftLen: 1.2, raftMat: mat.plaster, raftColor: WHITE, woodMat: mat.plaster, woodColor: WHITE });
    storey(F, 4.7, 4.7, 5.95, 2.7, rnd, { dado: 0.3 });
    roofs.roof(F, { type: 'irimoya', w: 7.0, d: 6.4, y: 8.55, rise: 2.0, lift: 0.5, tileMat: mat.copperRoof, tileColor: COPPER, ribs: ALL, caps: ALL, raft: ALL, woodMat: mat.plaster, woodColor: WHITE, hafuMat: mat.lacquerBlack, gegyoMat: mat.gold, gegyoColor: 0xe0b860, finial: 'shachi' });
    fp.add({ x, z, w: 9, d: 9 }, 'building');
  }

  /** Gatehouse with its doors thrown open at the head of the castle stair. */
  function gate() {
    const x = 160, z = -68.4;
    const F = M.frame(x, y0, z, 0);
    for (const s of [1, -1]) {
      F.box(mat.stoneWall, s * 4.6, 0, 0, 2.8, 2.3, 3.4, 0xffffff);
      F.box(mat.stone, s * 4.6, 2.2, 0, 3.0, 0.22, 3.6, 0xd8d0c2);
      F.box(mat.woodDark, s * 3.0, 0, 1.3, 0.55, 3.9, 0.55, 0xffffff);
      F.box(mat.woodDark, s * 3.0, 0, -1.3, 0.45, 3.9, 0.45, 0xffffff);
      F.box(mat.stone, s * 3.0, 0, 1.3, 0.75, 0.22, 0.75, 0xc8c2b6, DC);
      const G = F.sub(s * 2.72, 0, 1.3, s * 1.75);
      G.box(mat.woodDark, -s * 1.3, 0.12, 0, 2.55, 3.35, 0.16, 0xd8b8a0);
      for (let j = 0; j < 3; j++) { G.box(mat.lacquerBlack, -s * 1.3, 0.5 + j * 1.15, 0.0, 2.57, 0.14, 0.2, 0x807870, { cast: false }); for (let i = 0; i < 6; i++) G.blob(mat.gold, -s * (0.3 + i * 0.4), 0.57 + j * 1.15, 0.11 * s, 0.05, 0.05, 0.04, 0xd8a850, D); }
      props.lantern(F, s * 3.0, 1.75, 1.95, 0.33, 0.78, 'lanRed');
      fp.add({ x: x + s * 4.4, z, w: 3.4, d: 4 }, 'building');
    }
    F.box(mat.woodDark, 0, 3.55, 1.3, 7.0, 0.55, 0.62, 0xffffff, { grain: true });
    F.box(mat.wood, 0, 3.9, 0, 12.2, 0.3, 3.9, 0x8a6a58, { faces: FACE.all });
    for (let i = -4; i <= 4; i++) F.box(mat.woodDark, i * 1.2, 3.74, 0, 0.18, 0.18, 3.8, 0xffffff, { fine: true, cast: false, faces: FACE.ny | FACE.px | FACE.nx, grain: true });
    storey(F, 11.6, 3.4, 4.2, 2.6, rng('gate'), { dado: 0.35 });
    roofs.roof(F, { type: 'irimoya', w: 14.4, d: 6.2, y: 6.75, rise: 2.1, lift: 0.65, tileMat: mat.copperRoof, tileColor: COPPER, ribs: ALL, caps: ALL, raft: ALL, woodMat: mat.plaster, woodColor: WHITE, hafuMat: mat.lacquerBlack, gegyoMat: mat.gold, gegyoColor: 0xe0b860, finial: 'shachi' });
    pools.push({ x, y: y0, z: z + 2, r: 4.5, color: 0xffb070 });
    spots.add({ type: 'carry', position: [x - 1.6, y0, z - 3.4], yaw: 0 });
  }

  function grounds(rnd) {
    // stone paved way from the gate to the keep stair, lined with lanterns
    const way = [[160, -70.5], [160, -73], [163.5, -74.2], [167, -74.6]];
    const F = M.frame(160, y0, -72, 0);
    for (let i = 0; i + 1 < way.length; i++) {
      const a = way[i], b = way[i + 1];
      const len = Math.hypot(b[0] - a[0], b[1] - a[1]);
      for (let s = 0; s < len; s += 0.75) {
        const x = a[0] + ((b[0] - a[0]) * s) / len, z = a[1] + ((b[1] - a[1]) * s) / len;
        for (let k = -2; k <= 2; k++) F.box(mat.paving, x - 160 + k * 0.72, -0.05, z + 72, 0.68, 0.09, 0.7, rnd.pick([0xffffff, 0xe8e4dc, 0xd8d4cc]), { cast: false });
      }
    }
    for (const [x, z] of [[155, -72], [155, -79], [155, -88], [155, -97], [190, -72], [190, -83], [190, -95], [172, -106], [184, -66], [196, -66]]) {
      const G = M.frame(x, y0, z, 0);
      for (const p of kit.arch.stoneLantern({ h: 2.0 })) G.geo(p.mat, p.geo, 0, 0, 0, 0xffffff, { cast: !p.fine });
      fp.add({ x, z, r: 0.6 }, 'prop');
    }
    pools.push({ x: 155, y: y0, z: -79, r: 3, color: 0xffa860 });
    pools.push({ x: 190, y: y0, z: -83, r: 3, color: 0xffa860 });
  }

  function build() {
    const rnd = rng('castle');
    keep(rnd);
    const x0 = P.x0 + 1.2, x1 = P.x1 - 1.2, z0 = P.z0 + 1.2, z1 = P.z1 - 1.2;
    // south (split at the stair), east, north, west; outer face turned outwards
    dobei(x0 + 7, z1, 156.3, z1, y0, { banners: true });
    dobei(163.7, z1, x1 - 7, z1, y0, { banners: true });
    dobei(x1, z1 - 7, x1, z0 + 7, y0);
    dobei(x1 - 7, z0, x0 + 7, z0, y0);
    dobei(x0, z0 + 7, x0, z1 - 7, y0);
    // the stair cut is flanked by short walls
    dobei(156.3, -67.2, 156.3, z1 - 0.2, y0);
    dobei(163.7, z1 - 0.2, 163.7, -67.2, y0);
    for (const [x, z] of [[x0 + 3.4, z1 - 3.4], [x1 - 3.4, z1 - 3.4], [x0 + 3.4, z0 + 3.4], [x1 - 3.4, z0 + 3.4]]) yagura(x, z, rnd);
    gate();
    grounds(rnd);

    spots.add({ type: 'walk', path: [[148, y0, -66], [155, y0, -73], [151, y0, -90], [152, y0, -106], [172, y0, -108], [193, y0, -105], [195, y0, -86], [193, y0, -68], [180, y0, -65], [168, y0, -68], [164, y0, -73]], loop: true, width: 1.6 });
    spots.add({ type: 'walk', path: [[152, 8, -47], [159, 8, -51.5], [160, 13, -59], [160, y0, -66], [160, y0, -73]], loop: false, width: 3.4 });
    for (const [x, z, yaw] of [[157, -71.5, 0.4], [163.2, -71.5, -0.4], [160, -46, Math.PI]]) spots.add({ type: 'vendor', position: [x, x === 160 ? 8 : y0, z], yaw, guard: true });
    for (const [x, z, yaw] of [[170, -68, 0.5], [186, -70, -2.1], [150, -96, 1.8]]) spots.add({ type: 'sweep', position: [x, y0, z], yaw });
    spots.add({ type: 'cat', position: [x0 + 13, y0 + 2.86, z1], yaw: 1.2 }); // on the wall's ridge
  }

  return { build, dobei, stoneBase };
}
