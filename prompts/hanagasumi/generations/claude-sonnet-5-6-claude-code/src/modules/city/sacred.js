// Holy places: the torii tunnel up the mountain, the shrine on its shoulder, the temple compound with its gate,
// hall, bell tower and raked gravel garden, and the small shrines out on the floating islets.
import { N, S, D, DC, scaleColor, FACE } from './mesher.js';
import { ALL, FRONT, BACK } from './roofs.js';

export function createSacred({ ctx, THREE, kit, atlas, roofs, props, spots, pools, M, layout, rng, root, buildings, pagodas }) {
  const mat = kit.mat, uv = atlas.uv;
  const fp = ctx.footprints;
  const H = (x, z) => layout.heightAt(x, z);
  const { sign, glowQuad } = buildings;
  const RED = 0xffffff;

  const ico = new THREE.IcosahedronGeometry(1, 2);
  /** A weathered boulder: a subdivided icosahedron pushed about by a few broad waves. */
  function rock(F, x, y, z, rx, ry, rz, color, seed, m = mat.stone, o = {}) {
    const g = ico.clone();
    const p = g.attributes.position;
    for (let i = 0; i < p.count; i++) {
      const px = p.getX(i), py = p.getY(i), pz = p.getZ(i);
      const k = 1 + 0.2 * Math.sin(px * 2.3 + seed) * Math.sin(py * 2.9 + seed * 1.7) + 0.13 * Math.sin(pz * 4.1 + seed * 0.6 + px * 2) + 0.07 * Math.sin((px + py - pz) * 7 + seed);
      p.setXYZ(i, px * rx * k, Math.max(-0.62, py * k) * ry, pz * rz * k);
    }
    g.computeVertexNormals();
    const uvs = g.attributes.uv;
    for (let i = 0; i < p.count; i++) uvs.setXY(i, p.getX(i) + p.getZ(i), p.getY(i));
    F.geo(m, g, x, y, z, color, o);
    g.dispose();
  }

  // ---------- torii ----------
  /** A vermilion gate facing local +z, posts at +-w/2. */
  function torii(F, w, h, { detail = false, name = null } = {}) {
    const r = w * 0.055;
    const red = mat.lacquer, black = mat.lacquerBlack;
    for (const s of [1, -1]) {
      F.cyl(red, (s * w) / 2, -0.15, 0, r, r * 0.86, h + 0.12, detail ? 12 : 7, RED, { capTop: false });
      F.cyl(black, (s * w) / 2, -0.18, 0, r * 1.45, r * 1.25, h * 0.1 + 0.18, detail ? 12 : 7, 0xffffff, DC);
      F.box(mat.stone, (s * w) / 2, -0.3, 0, r * 4, 0.34, r * 4, 0xc8c2b4, DC);
    }
    F.box(red, 0, h * 0.73, 0, w * 1.2, h * 0.07, r * 1.1, RED, { grain: true });
    F.box(red, 0, h * 0.8, 0, r * 1.3, h * 0.16, r * 0.8, RED, DC);
    const curve = (y, half) => [-1, -0.62, -0.22, 0.22, 0.62, 1].map((k) => [k * half, y + Math.pow(Math.abs(k), 3) * h * 0.075, 0]);
    F.tube(red, curve(h * 0.985, w * 0.74), r * 1.05, h * 0.035, 4, RED, { phase: Math.PI / 4, caps: true });
    F.tube(black, curve(h * 1.06, w * 0.81), r * 1.5, h * 0.036, 4, 0xffffff, { phase: Math.PI / 4, caps: true });
    if (name) {
      F.box(black, 0, h * 0.795, r * 0.7, w * 0.17, h * 0.17, 0.07, 0xffffff, { cast: false });
      sign(F, name, 'kanban', w * 0.14, h * 0.15, 0, h * 0.88, r * 0.7 + 0.05);
    }
  }

  const PRAYERS = ['商売繁盛', '家内安全', '五穀豊穣', '心願成就', '奉納'];

  function toriiPath(rnd) {
    const P = layout.toriiPath;
    const seg = [];
    let total = 0;
    for (let i = 0; i + 1 < P.length; i++) { const l = Math.hypot(P[i + 1][0] - P[i][0], P[i + 1][2] - P[i][2]); seg.push({ a: P[i], b: P[i + 1], s: total, l }); total += l; }
    const at = (s) => {
      const g = seg.find((q) => s <= q.s + q.l) || seg[seg.length - 1];
      const k = Math.max(0, Math.min(1, (s - g.s) / g.l));
      const x = g.a[0] + (g.b[0] - g.a[0]) * k, y = g.a[1] + (g.b[1] - g.a[1]) * k, z = g.a[2] + (g.b[2] - g.a[2]) * k;
      return { x, y, z, yaw: Math.atan2(g.b[0] - g.a[0], g.b[2] - g.a[2]) };
    };
    // smooth the heading so gates don't jump at the corners
    const yawAt = (s) => { const a = at(Math.max(0, s - 2.5)), b = at(Math.min(total, s + 2.5)); return Math.atan2(b.x - a.x, b.z - a.z); };

    // stone steps the whole way
    for (let s = 0; s < total; s += 0.62) {
      const p = at(s), yaw = yawAt(s);
      const F = M.frame(p.x, p.y, p.z, yaw);
      F.box(mat.stone, 0, -0.34, 0, 2.5, 0.43, 0.66, rnd.pick([0xd8d2c4, 0xc4beb0, 0xe0dacd]), { cast: false });
      for (const side of [1, -1]) if (rnd.chance(0.5)) F.blob(mat.moss, side * rnd.float(1.25, 1.7), 0, 0, 0.3, 0.14, 0.34, 0x3c5c26, D, 0.6, s * 7);
    }
    // the great gate at the foot
    const f0 = at(0.4);
    torii(M.frame(f0.x, f0.y, f0.z, yawAt(0.4) + Math.PI), 5.6, 6.2, { detail: true, name: '稲荷' });
    // then close ranks all the way up
    let i = 0;
    for (let s = 4.2; s < total - 2.5; s += 1.36) {
      const p = at(s), yaw = yawAt(s) + Math.PI;
      // small gaps let the light in and keep it from reading as a tube
      if (i % 23 === 21 || i % 23 === 22) { i++; continue; }
      const F = M.frame(p.x, p.y, p.z, yaw);
      const jit = rnd.float(0.94, 1.08);
      torii(F, 2.95 * jit, 3.15 * jit);
      if (i % 2 === 0) sign(F, rnd.pick(PRAYERS), 'ink', 0.2, 1.3, (rnd.sign() * 2.95 * jit) / 2, 1.55, -0.17 * jit - 0.004, Math.PI);
      fp.add({ x: p.x, z: p.z, r: 2.2 }, 'prop');
      i++;
    }
    // lanterns beside the steps
    for (let s = 9; s < total - 6; s += 13.5) {
      const p = at(s), yaw = yawAt(s);
      const F = M.frame(p.x, p.y, p.z, yaw);
      for (const side of [1, -1]) {
        if (rnd.chance(0.25)) continue;
        const gx = p.x + side * 2.3 * Math.cos(yaw), gz = p.z - side * 2.3 * Math.sin(yaw);
        const G = M.frame(gx, H(gx, gz), gz, yaw);
        for (const q of kit.arch.stoneLantern({ h: 1.7 })) G.geo(q.mat, q.geo, 0, 0, 0, 0xffffff, { cast: !q.fine });
        fp.add({ x: gx, z: gz, r: 0.6 }, 'prop');
      }
      pools.push({ x: p.x, y: p.y, z: p.z, r: 3.0, color: 0xffa050 });
    }
    // climbers
    const walkPts = [];
    for (let s = 0; s <= total; s += 3) { const p = at(s); walkPts.push([p.x, p.y + 0.1, p.z]); }
    spots.add({ type: 'walk', path: walkPts, loop: false, width: 1.3 });
    spots.add({ type: 'walk', path: walkPts.slice(0, 14).reverse(), loop: false, width: 1.3 });
    spots.add({ type: 'walk', path: walkPts.slice(-16), loop: false, width: 1.3 });
    const top = at(total - 0.6);
    torii(M.frame(top.x, top.y, top.z, yawAt(total - 0.6) + Math.PI), 4.4, 4.8, { detail: true });
  }

  // ---------- shared shrine furniture ----------
  function komainu(F, x, y, z, s, m = mat.stone, tint = 0xd4cec0) {
    // guardian lion-dog on a plinth, facing +z
    F.box(mat.stone, x, y, z, 0.95, 0.25, 1.15, 0xc8c2b4, DC);
    F.box(mat.stone, x, y + 0.25, z, 0.72, 0.62, 0.9, 0xd8d2c4, DC);
    const b = y + 0.87;
    F.blob(m, x, b + 0.3, z - 0.12, 0.28, 0.3, 0.36, tint, DC);
    F.blob(m, x, b + 0.52, z + 0.14, 0.23, 0.36, 0.22, tint, DC);
    F.blob(m, x, b + 0.92, z + 0.24, 0.25, 0.23, 0.24, tint, DC);
    F.blob(m, x, b + 0.84, z + 0.45, 0.14, 0.1, 0.12, tint, D);
    for (const e of [1, -1]) {
      F.blob(m, x + e * 0.17, b + 1.12, z + 0.2, 0.07, 0.1, 0.06, tint, D);
      F.box(m, x + e * 0.15, b, z + 0.3, 0.13, 0.5, 0.14, tint, D);
      F.blob(m, x + e * 0.17, b + 0.08, z + 0.42, 0.11, 0.08, 0.14, tint, D);
      F.blob(mat.lacquerBlack, x + e * 0.09, b + 0.98, z + 0.46, 0.035, 0.03, 0.02, 0xffffff, D);
    }
    for (let i = 0; i < 7; i++) F.blob(m, x + Math.sin(i * 0.9 - 2.7) * 0.25, b + 0.72 + Math.cos(i * 0.9 - 2.7) * 0.16, z + 0.14, 0.11, 0.11, 0.11, scaleColor(tint, 0.88), D, 0.4, i * s);
    F.blob(m, x, b + 0.55, z - 0.5, 0.13, 0.3, 0.1, tint, D, 0.3, s);
  }

  function fox(F, x, y, z, yaw) {
    const G = F.sub(x, y, z, yaw);
    G.box(mat.stone, 0, 0, 0, 0.45, 0.5, 0.5, 0xc8c2b4, DC);
    const w = 0xf2ece0;
    G.blob(mat.plaster, 0, 0.72, -0.05, 0.16, 0.24, 0.18, w, DC);
    G.blob(mat.plaster, 0, 1.06, 0.07, 0.12, 0.13, 0.12, w, D);
    G.blob(mat.plaster, 0, 1.03, 0.2, 0.055, 0.05, 0.09, w, D);
    for (const e of [1, -1]) { G.tri(mat.plaster, [e * 0.04, 1.14, 0.08], [e * 0.13, 1.14, 0.06], [e * 0.1, 1.33, 0.05], w, D); G.tri(mat.plaster, [e * 0.13, 1.14, 0.06], [e * 0.04, 1.14, 0.08], [e * 0.1, 1.33, 0.05], w, D); }
    G.blob(mat.plaster, 0.08, 0.85, -0.28, 0.09, 0.27, 0.09, w, D, 0.3, 3);
    G.box(mat.cloth, 0, 0.78, 0.12, 0.22, 0.17, 0.05, 0xd02818, D);
  }

  /** Sacred straw rope between two points with zigzag paper streamers. */
  function shimenawa(F, a, b, thick, sag, n = 4) {
    const pts = [];
    for (let i = 0; i <= 10; i++) { const k = i / 10; pts.push([a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k - 4 * sag * k * (1 - k), a[2] + (b[2] - a[2]) * k]); }
    F.tube(mat.thatch, pts, (t) => thick * (0.45 + Math.sin(Math.PI * t) * 0.75), (t) => thick * (0.45 + Math.sin(Math.PI * t) * 0.75), 6, 0xf0d8a0);
    for (let i = 0; i < n; i++) {
      const k = (i + 0.5) / n;
      const x = a[0] + (b[0] - a[0]) * k, y = a[1] + (b[1] - a[1]) * k - 4 * sag * k * (1 - k) - thick, z = a[2] + (b[2] - a[2]) * k + thick * 0.8;
      const w = thick * 1.1, h = thick * 1.5;
      for (let j = 0; j < 4; j++) {
        const off = (j % 2 ? 1 : -1) * w * 0.35;
        F.quad(mat.cloth, [x + off - w / 2, y - (j + 1) * h, z], [x + off + w / 2, y - (j + 1) * h, z], [x + off + w / 2, y - j * h, z], [x + off - w / 2, y - j * h, z], 0xfbf7ee, S);
        F.quad(mat.cloth, [x + off + w / 2, y - (j + 1) * h, z], [x + off - w / 2, y - (j + 1) * h, z], [x + off - w / 2, y - j * h, z], [x + off + w / 2, y - j * h, z], 0xfbf7ee, S);
      }
    }
  }

  function emaRack(F, x, y, z, yaw, rnd) {
    const G = F.sub(x, y, z, yaw);
    for (const s of [1, -1]) G.box(mat.woodDark, s * 1.3, 0, 0, 0.12, 2.0, 0.12, 0xffffff, DC);
    for (const hy of [0.7, 1.15, 1.6]) {
      G.box(mat.woodDark, 0, hy + 0.17, 0, 2.6, 0.05, 0.06, 0xffffff, D);
      for (let i = 0; i < 9; i++) {
        const px = -1.12 + i * 0.28 + rnd.float(-0.04, 0.04), col = rnd.pick([0xe8c890, 0xd8b070, 0xf0d8a8]);
        const zz = rnd.float(0.03, 0.08);
        G.box(mat.woodLight, px, hy - 0.08, zz, 0.23, 0.18, 0.025, col, D);
        G.tri(mat.woodLight, [px - 0.115, hy + 0.1, zz + 0.013], [px + 0.115, hy + 0.1, zz + 0.013], [px, hy + 0.17, zz + 0.013], col, D);
        G.blob(mat.lacquer, px, hy, zz + 0.016, 0.035, 0.035, 0.004, 0xffffff, D);
      }
    }
    roofs.roof(G, { type: 'gable', w: 3.0, d: 0.9, y: 2.02, rise: 0.3, lift: 0.08, caps: FRONT | BACK, finial: 'none', tileMat: mat.copperRoof, ns: 3, nu: 2 });
    fp.add({ x: G.x, z: G.z, r: 1.6 }, 'prop');
  }

  function omikuji(F, x, y, z, yaw, rnd) {
    const G = F.sub(x, y, z, yaw);
    for (const s of [1, -1]) G.box(mat.woodDark, s * 1.1, 0, 0, 0.1, 1.45, 0.1, 0xffffff, DC);
    for (const hy of [0.6, 0.92, 1.25]) {
      G.beam(mat.thatch, [-1.1, hy, 0], [1.1, hy, 0], 0.02, 0.02, 0xd8c090, D);
      for (let i = 0; i < 24; i++) {
        const px = -1.02 + i * 0.088 + rnd.float(-0.02, 0.02);
        const G2 = G.sub(px, hy, 0, rnd.float(-0.9, 0.9));
        G2.box(mat.plaster, 0, -0.07, 0, 0.035, 0.13, 0.035, rnd.chance(0.14) ? 0xf0a0a8 : 0xfaf6ec, D);
      }
    }
    fp.add({ x: G.x, z: G.z, r: 1.3 }, 'prop');
  }

  function temizuya(F, x, y, z, yaw) {
    const G = F.sub(x, y, z, yaw);
    G.box(mat.stone, 0, -0.1, 0, 3.0, 0.22, 2.4, 0xc8c2b4, { cast: false });
    for (const sx of [1, -1]) for (const sz of [1, -1]) G.box(mat.wood, sx * 1.2, 0.1, sz * 0.85, 0.16, 2.2, 0.16, 0x9a6a50, DC);
    G.box(mat.stone, 0, 0.12, 0, 1.7, 0.66, 0.95, 0xbab4a6, DC);
    G.box(mat.lacquerBlack, 0, 0.74, 0, 1.45, 0.05, 0.72, 0x506878, { cast: false });
    for (let i = 0; i < 4; i++) G.beam(mat.woodLight, [-0.55 + i * 0.36, 0.84, -0.4], [-0.45 + i * 0.36, 0.84, 0.3], 0.03, 0.03, 0xe0c890, D);
    G.tube(mat.bronze, [[0.7, 0.8, -0.3], [0.75, 1.2, -0.2], [0.62, 1.22, -0.05], [0.55, 1.0, 0.0]], 0.05, 0.05, 6, 0x90b0a0, DC);
    roofs.roof(G, { type: 'irimoya', w: 3.8, d: 3.1, y: 2.3, rise: 1.05, lift: 0.3, tileMat: mat.copperRoof, ribs: ALL, caps: ALL, raft: ALL, woodMat: mat.lacquer, finial: 'oni', ns: 5, nu: 3 });
    fp.add({ x: G.x, z: G.z, r: 2.2 }, 'building');
  }

  // ---------- the shrine ----------
  function shrine(rnd) {
    const C = layout.SHRINE, y = C.y;
    const F = M.frame(C.x, y, C.z, C.yaw);
    // the hall sits at the back of the shoulder
    const B = F.sub(0, 0, -7);
    B.box(mat.stoneWall, 0, -0.5, 0, 16.5, 1.3, 11.5, 0xffffff);
    B.box(mat.stone, 0, 0.72, 0, 16.8, 0.18, 11.8, 0xd8d2c4);
    B.box(mat.wood, 0, 1.25, 0, 14.6, 0.22, 9.8, 0xc09070);
    for (let x = -6.8; x <= 6.81; x += 3.4) for (const z of [-4.5, 4.5]) B.box(mat.lacquer, x, 0.85, z, 0.3, 0.45, 0.3, RED, DC);
    const bw = 11.6, bd = 6.6, h = 3.7, base = 1.45;
    B.box(mat.plaster, 0, base, -0.6, bw - 0.1, h, bd - 0.1, 0xf6f0e2);
    for (let s = 0; s < 4; s++) {
      const G = B.sub(0, 0, -0.6, (s * Math.PI) / 2);
      const hw = (s % 2 ? bd : bw) / 2, hd = (s % 2 ? bw : bd) / 2;
      const n = s % 2 ? 2 : 5;
      for (let i = 0; i <= n; i++) G.cyl(mat.lacquer, -hw + (i * hw * 2) / n, base, hd, 0.19, 0.17, h, 9, RED, { capTop: false });
      for (const hy of [base, base + h * 0.72, base + h - 0.26]) G.box(mat.lacquer, 0, hy, hd + 0.04, hw * 2 + 0.55, 0.24, 0.22, RED, { cast: false, grain: true });
      for (let i = 0; i < n; i++) {
        const cx = -hw + ((i + 0.5) * hw * 2) / n;
        if (s === 0 && i >= 1 && i <= 3) pagodas.doors(G, cx, base + 0.25, hd - 0.04, (hw * 2) / n - 0.6, h * 0.62, i === 2 ? 0xffd8a0 : 0xc89870);
        else pagodas.renji(G, cx, base + 0.95, hd - 0.02, (hw * 2) / n - 0.8, 1.35, 0x9a7458);
      }
      const K = G.sub(0, base + h, hd);
      for (let i = 0; i <= n; i++) pagodas.bracket(K, -hw + (i * hw * 2) / n, 0.55, false);
    }
    roofs.roof(B.sub(0, 0, -0.6), {
      type: 'irimoya', w: 16.6, d: 11.6, y: base + h + 0.72, rise: 4.2, lift: 1.15, curve: 0.66, thick: 0.3, gableAt: 0.5, tileMat: mat.copperRoof, ribs: ALL, caps: ALL, raft: ALL, raftLen: 2.1, raftMat: mat.lacquer, raftW: 0.13, raftH: 0.15, endMat: mat.gold, endColor: 0xd8b060, woodMat: mat.lacquer, woodColor: 0xc8b0b0, hafuMat: mat.lacquer, hafuColor: RED, gegyoMat: mat.gold, gegyoColor: 0xe8c068, gableMat: mat.lacquer, gableColor: 0xc09090, finial: 'none', ns: 14, nu: 6,
    });
    // chigi and katsuogi crowning the ridge
    const ry = base + h + 0.72 + 4.2 + 0.28;
    for (const s of [1, -1]) {
      const x = s * 5.2;
      for (const k of [1, -1]) {
        B.beam(mat.lacquerBlack, [x, ry - 0.3, -0.6 - k * 0.75], [x, ry + 1.75, -0.6 + k * 0.95], 0.16, 0.26, 0xffffff, {});
        B.box(mat.gold, x, ry + 1.62, -0.6 + k * 0.9, 0.2, 0.2, 0.3, 0xe0b860, DC);
      }
    }
    for (let i = 0; i < 6; i++) {
      const x = -3.6 + i * 1.44;
      B.tube(mat.woodDark, [[x, ry + 0.34, -1.55], [x, ry + 0.34, -0.6], [x, ry + 0.34, 0.35]], 0.19, 0.19, 8, 0xd8a880, { caps: true });
      for (const z of [-1.57, 0.37]) B.blob(mat.gold, x, ry + 0.34, z, 0.15, 0.15, 0.05, 0xe0b860, S);
    }
    // porch roof reaching out over the steps
    for (const s of [1, -1]) {
      B.cyl(mat.lacquer, s * 3.5, 0.8, 6.3, 0.24, 0.2, 4.0, 12, RED);
      B.box(mat.gold, s * 3.5, 0.8, 6.3, 0.55, 0.22, 0.55, 0xc8a050, DC);
      B.beam(mat.lacquer, [s * 3.5, 4.45, 6.3], [s * 3.5, 5.1, 2.6], 0.24, 0.32, RED, {});
    }
    B.box(mat.lacquer, 0, 4.55, 6.3, 7.9, 0.36, 0.34, RED, { grain: true });
    const porch = B.sub(0, 0, 2.7);
    roofs.lean(porch, { w: 9.4, depth: 4.9, y: 4.85, rise: 1.9, lift: 0.45, thick: 0.22, tileMat: mat.copperRoof, ribs: true, caps: true, raft: true, woodMat: mat.lacquer, woodColor: 0xc8b0b0, ns: 9 });
    shimenawa(B, [-3.45, 4.35, 6.52], [3.45, 4.35, 6.52], 0.24, 0.32, 4);
    sign(B, '桜神社', 'kanban', 2.2, 0.8, 0, 5.0, 6.52);
    // steps, offering box and the bell rope
    for (let i = 0; i < 6; i++) B.box(mat.wood, 0, 0, 4.95 + (5 - i) * 0.36, 4.6, ((i + 1) / 6) * 1.46, 0.4, 0xc8a080, { cast: false });
    B.box(mat.woodDark, 0, 1.47, 4.45, 1.8, 0.75, 0.7, 0xc89878, DC);
    for (let i = 0; i < 9; i++) B.box(mat.lacquerBlack, -0.8 + i * 0.2, 2.21, 4.45, 0.09, 0.02, 0.62, 0xffffff, D);
    B.blob(mat.gold, 0, 3.95, 5.2, 0.27, 0.25, 0.27, 0xe0b860, DC);
    for (const [c, dx] of [[0xd02818, -0.07], [0xf6f0e0, 0.07]]) B.tube(mat.cloth, [[dx, 3.75, 5.2], [dx * 1.5, 2.9, 5.22], [dx, 2.1, 5.2]], 0.055, 0.055, 5, c, S);
    for (const s of [1, -1]) {
      props.lantern(B, s * 2.4, 2.9, 6.55, 0.36, 0.86, 'lanWhiteGoshin', { seg: 12 });
      komainu(F, s * 4.4, 0, 2.6, s);
      props.komodaru(B, s * 6.6, 0.9, 4.4, 0, 0, 1);
      props.komodaru(B, s * 6.6, 1.6, 4.4, 2, 0, 1);
      props.komodaru(B, s * 5.7, 0.9, 4.4, 1, 0, 1);
    }
    // the courtyard
    for (let z = -0.6; z < 17; z += 0.8) for (let k = -2; k <= 2; k++) F.box(mat.paving, k * 0.78, -0.06, z, 0.74, 0.1, 0.76, rnd.pick([0xffffff, 0xe8e2d8, 0xd8d2c8]), { cast: false });
    temizuya(F, 10.6, 0, 6.5, -Math.PI / 2);
    emaRack(F, -11.5, 0, 5.5, Math.PI / 2, rnd);
    emaRack(F, -11.5, 0, 1.6, Math.PI / 2, rnd);
    omikuji(F, -7.4, 0, 10.6, 2.4, rnd);
    for (const [x, z] of [[3.6, 8.5], [-3.6, 8.5], [3.6, 13.5], [-3.6, 13.5]]) {
      for (const q of kit.arch.stoneLantern({ h: 2.1 })) F.geo(q.mat, q.geo, x, 0, z, 0xffffff, { cast: !q.fine });
      fp.add({ x: C.x + x, z: C.z + z, r: 0.6 }, 'prop');
    }
    pools.push({ x: C.x, y, z: C.z + 2, r: 6, color: 0xffb060 });
    // fox shrine at the side, behind its own run of little gates
    const fx = -13.2, fz = -6;
    const K = F.sub(fx, 0, fz, 0.55);
    K.box(mat.stoneWall, 0, -0.2, 0, 3.2, 0.75, 2.8, 0xffffff, DC);
    K.box(mat.wood, 0, 0.55, -0.2, 1.6, 1.25, 1.2, 0xa87860, DC);
    pagodas.doors(K, 0, 0.66, 0.42, 0.9, 0.95, 0xffc080);
    roofs.roof(K.sub(0, 0, -0.2), { type: 'gable', ridge: 'z', w: 2.5, d: 2.3, y: 1.85, rise: 0.8, lift: 0.2, tileMat: mat.copperRoof, caps: ALL, ribs: ALL, woodMat: mat.lacquer, finial: 'oni', ns: 3 });
    fox(K, -1.1, 0.55, 0.9, 0.3);
    fox(K, 1.1, 0.55, 0.9, -0.3);
    for (let i = 0; i < 6; i++) torii(K.sub(0, 0, 2.2 + i * 0.75), 1.6, 1.9);
    fp.add({ x: K.x, z: K.z, r: 4 }, 'building');
    // the sacred boulder wrapped in rope
    rock(F, 12.8, 1.0, -5.5, 2.0, 1.6, 1.7, 0xa8a498, 5);
    rock(F, 12.5, 2.62, -5.6, 1.15, 0.36, 1.0, 0x6a8c3a, 9, mat.plain, DC);
    // the rope goes right round the stone
    const girth = Array.from({ length: 25 }, (_, i) => { const a = (i / 24) * Math.PI * 2; return [12.8 + Math.sin(a) * 2.32, 1.3 + Math.sin(a * 2) * 0.08, -5.5 + Math.cos(a) * 1.98]; });
    F.tube(mat.thatch, girth, 0.15, 0.15, 6, 0xf0d8a0);
    shimenawa(F, [11.6, 1.28, -3.56], [14.0, 1.28, -3.56], 0.11, 0.05, 3);
    fp.add({ x: C.x, z: C.z - 7, w: 18, d: 14 }, 'building');
    fp.add({ x: C.x, z: C.z + 8, w: 9, d: 18 }, 'building');
    fp.add({ x: C.x + 12.8, z: C.z - 5.5, r: 2.5 }, 'prop');

    const w = (x, yy, z) => [C.x + x, y + yy, C.z + z];
    spots.add({ type: 'pray', position: w(0, 0, 0.6), yaw: Math.PI });
    spots.add({ type: 'pray', position: w(-1.3, 0, 1.3), yaw: Math.PI + 0.1 });
    spots.add({ type: 'pray', position: w(1.4, 0, 2.2), yaw: Math.PI - 0.12 });
    spots.add({ type: 'pray', position: w(-10.3, 0, 5.4), yaw: -Math.PI / 2 });
    spots.add({ type: 'pray', position: w(9.0, 0, 6.5), yaw: Math.PI / 2 });
    spots.add({ type: 'sweep', position: w(6.5, 0, 0.5), yaw: -0.6 });
    spots.add({ type: 'sweep', position: w(-6, 0, 7), yaw: 2.3 });
    spots.add({ type: 'vendor', position: w(-9.5, 0, 9.5), yaw: 2.2, miko: true });
    spots.add({ type: 'sit', position: w(5.6, 1.47, -2.6), yaw: 0, pose: 'sit' });
    spots.add({ type: 'cat', position: w(-6.4, 1.47, -2.7), yaw: 0.8 });
    spots.add({ type: 'walk', path: [w(0, 0.1, 17), w(0.6, 0.1, 9), w(-5, 0.1, 6), w(-9, 0.1, 9), w(-6, 0.1, 13), w(-1, 0.1, 15)], loop: true, width: 1.4 });
  }

  // ---------- temple compound ----------
  function wall(x0, z0, x1, z1, y) {
    const len = Math.hypot(x1 - x0, z1 - z0);
    const yaw = Math.atan2(x1 - x0, z1 - z0) - Math.PI / 2;
    const F = M.frame((x0 + x1) / 2, y, (z0 + z1) / 2, yaw);
    F.box(mat.stoneWall, 0, -0.3, 0, len, 0.7, 0.72, 0xffffff);
    F.box(mat.plaster, 0, 0.4, 0, len, 1.6, 0.5, 0xe8d4a8);
    for (const hy of [0.85, 1.22, 1.59]) F.box(mat.plaster, 0, hy, 0, len + 0.02, 0.07, 0.53, 0xfaf6ec, { fine: true, cast: false });
    for (let x = -len / 2; x <= len / 2 + 0.01; x += len / Math.max(1, Math.round(len / 4))) F.box(mat.woodDark, x, 0.4, 0, 0.16, 1.62, 0.56, 0xffffff, DC);
    roofs.roof(F, { type: 'gable', w: len + 0.15, d: 1.3, y: 2.02, rise: 0.44, lift: 0.04, thick: 0.1, ribs: FRONT | BACK, caps: FRONT | BACK, finial: 'none', ridgeScale: 0.6, ns: Math.max(2, Math.ceil(len / 4)), nu: 2 });
    for (let k = 0; k < Math.ceil(len / 3); k++) { const t = (k + 0.5) / Math.ceil(len / 3); fp.add({ x: x0 + (x1 - x0) * t, z: z0 + (z1 - z0) * t, r: 1.1 }, 'building'); }
  }

  function sanmon(x, z, y) {
    const F = M.frame(x, y, z, 0);
    F.box(mat.stone, 0, -0.35, 0, 12.4, 0.55, 6.6, 0xc8c2b4, { cast: false });
    for (const px of [-5, -2.2, 2.2, 5]) for (const pz of [-2, 0, 2]) {
      F.cyl(mat.lacquer, px, 0.2, pz, 0.3, 0.27, 4.6, 12, RED, { capTop: false, cast: pz !== 0 });
      F.cyl(mat.stone, px, 0.2, pz, 0.46, 0.4, 0.22, 10, 0xc8c2b4, DC);
    }
    for (const s of [1, -1]) {
      F.box(mat.plaster, s * 3.6, 0.2, 0, 2.5, 4.4, 0.24, 0xf2ecdc);
      pagodas.renji(F, s * 3.6, 1.5, 0.14, 1.8, 2.0, 0x705040);
      pagodas.renji(F.sub(0, 0, 0, Math.PI), -s * 3.6, 1.5, 0.14, 1.8, 2.0, 0x705040);
      F.box(mat.lacquer, s * 3.6, 0.95, 0, 2.6, 0.24, 0.44, RED, { grain: true });
    }
    for (const pz of [-2, 2]) F.box(mat.lacquer, 0, 4.35, pz, 10.7, 0.42, 0.36, RED, { grain: true });
    for (let s = 0; s < 4; s++) {
      const G = F.sub(0, 4.8, 0, (s * Math.PI) / 2);
      const hw = s % 2 ? 2 : 5, hd = s % 2 ? 5 : 2;
      for (const c of s % 2 ? [-2, 0, 2] : [-5, -2.2, 2.2, 5]) pagodas.bracket(G.sub(0, 0, hd), c, 0.75, false);
      G.box(mat.plaster, 0, 0, hd - 0.12, hw * 2, 1.05, 0.14, 0xe8dcc0, { cast: false });
    }
    roofs.roof(F, { type: 'skirt', w: 14.2, d: 8.2, inner: [9.4, 3.9], y: 5.72, rise: 1.05, lift: 0.6, ribs: ALL, caps: ALL, raft: ALL, raftLen: 1.6, raftMat: mat.lacquer, woodMat: mat.lacquer, woodColor: 0xc0a8a8, endMat: mat.gold, endColor: 0xd8b060, ns: 9 });
    const u = 6.75;
    F.box(mat.wood, 0, u - 0.1, 0, 10.6, 0.18, 4.8, 0xb08868);
    F.box(mat.plaster, 0, u, 0, 9.2, 2.6, 3.3, 0xf2ecdc);
    for (let s = 0; s < 4; s++) {
      const G = F.sub(0, u, 0, (s * Math.PI) / 2);
      const hw = (s % 2 ? 3.3 : 9.2) / 2, hd = (s % 2 ? 9.2 : 3.3) / 2, n = s % 2 ? 1 : 3;
      for (let i = 0; i <= n; i++) G.cyl(mat.lacquer, -hw + (i * hw * 2) / n, 0, hd, 0.18, 0.17, 2.6, 8, RED, { capTop: false, cast: false });
      for (const hy of [0.1, 2.3]) G.box(mat.lacquer, 0, hy, hd + 0.04, hw * 2 + 0.45, 0.22, 0.2, RED, { cast: false, grain: true });
      for (let i = 0; i < n; i++) pagodas.renji(G, -hw + ((i + 0.5) * hw * 2) / n, 0.75, hd, (hw * 2) / n - 0.8, 1.2, i % 2 ? 0xc89868 : 0x906850);
      const hw2 = (s % 2 ? 4.8 : 10.6) / 2 - 0.1, hd2 = (s % 2 ? 10.6 : 4.8) / 2 - 0.1;
      for (const hy of [0.9, 0.55]) G.box(mat.lacquer, 0, hy, hd2, hw2 * 2 + 0.3, 0.09, 0.1, RED, { cast: false, grain: true });
      const m = Math.round((hw2 * 2) / 0.9);
      for (let j = 0; j <= m; j++) G.box(mat.lacquer, -hw2 + (j * hw2 * 2) / m, 0.08, hd2, 0.12, 0.88, 0.12, RED, { fine: true, cast: false });
      for (let c = 0; c <= n; c++) pagodas.bracket(G.sub(0, 2.6, hd), -hw + (c * hw * 2) / n, 0.6, false);
    }
    roofs.roof(F, { type: 'irimoya', w: 13.4, d: 8.0, y: u + 3.35, rise: 2.9, lift: 0.85, curve: 0.64, ribs: ALL, caps: ALL, raft: ALL, raftLen: 1.6, raftMat: mat.lacquer, woodMat: mat.lacquer, woodColor: 0xc0a8a8, endMat: mat.gold, endColor: 0xd8b060, gegyoMat: mat.gold, gegyoColor: 0xe0b860, finial: 'shachi', finialMat: mat.roofRidge, ns: 10, nu: 5 });
    sign(F, '桜雲山', 'kanban', 1.7, 0.78, 0, u + 2.3, 1.9);
    // the great lantern in the middle of the passage
    props.lantern(F, 0, 1.9, 0, 1.15, 2.35, 'lanMatsuri', { seg: 20, sway: 0.05, cord: 0.5 });
    F.cyl(mat.lacquerBlack, 0, 4.2, 0, 0.72, 0.68, 0.24, 18, 0xffffff, DC);
    F.cyl(mat.gold, 0, 1.66, 0, 0.7, 0.66, 0.2, 18, 0xc8a050, DC);
    for (const s of [1, -1]) props.lantern(F, s * 3.6, 2.6, 2.55, 0.33, 0.8, 'lanWhiteGoshin');
    fp.add({ x, z, w: 13, d: 8 }, 'building');
    pools.push({ x, y, z: z + 2, r: 6, color: 0xff9860 });
    pools.push({ x, y, z: z - 2, r: 5, color: 0xff9860 });
  }

  function hall() {
    const C = layout.TEMPLE.hall, y = layout.TEMPLE.y;
    const F = M.frame(C.x, y, C.z, C.yaw);
    const w = C.w, d = C.d;
    F.box(mat.stoneWall, 0, -0.4, 0, w + 2.4, 1.0, d + 2.4, 0xffffff);
    F.box(mat.stone, 0, 0.55, 0, w + 2.6, 0.18, d + 2.6, 0xd8d2c4);
    for (let x = -w / 2; x <= w / 2 + 0.01; x += w / 8) for (const z of [-d / 2, d / 2]) F.box(mat.woodDark, x, 0.7, z, 0.26, 0.6, 0.26, 0xffffff, DC);
    F.box(mat.wood, 0, 1.28, 0, w + 0.6, 0.2, d + 0.6, 0xb89070);
    const bw = w - 4.4, bd = d - 4.2, base = 1.48, h = 4.3;
    F.box(mat.plaster, 0, base, -0.5, bw - 0.1, h, bd - 0.1, 0xf4eedf);
    for (let s = 0; s < 4; s++) {
      const G = F.sub(0, 0, -0.5, (s * Math.PI) / 2);
      const hw = (s % 2 ? bd : bw) / 2, hd = (s % 2 ? bw : bd) / 2, n = s % 2 ? 3 : 7;
      for (let i = 0; i <= n; i++) G.cyl(mat.lacquer, -hw + (i * hw * 2) / n, base, hd, 0.24, 0.22, h, 10, RED, { capTop: false });
      for (const hy of [base, base + h * 0.74, base + h - 0.3]) G.box(mat.lacquer, 0, hy, hd + 0.05, hw * 2 + 0.7, 0.28, 0.26, RED, { cast: false, grain: true });
      for (let i = 0; i < n; i++) {
        const cx = -hw + ((i + 0.5) * hw * 2) / n, ow = (hw * 2) / n - 0.55;
        if (s === 0 && i >= 2 && i <= 4) pagodas.doors(G, cx, base + 0.25, hd - 0.04, ow, h * 0.66, i === 3 ? 0xffdca8 : 0xd0a070);
        else if (s === 0) { glowQuad(G, cx - ow / 2, cx + ow / 2, base + 0.35, base + h * 0.72, hd - 0.02, i % 2 ? 'win0' : 'win5', 0xd8b898); for (let k = 0; k <= 7; k++) G.box(mat.lacquer, cx - ow / 2 + (k * ow) / 7, base + 0.35, hd + 0.01, 0.05, h * 0.72 - 0.35, 0.05, RED, D); for (let k = 1; k < 5; k++) G.box(mat.lacquer, cx, base + 0.35 + k * 0.56, hd + 0.015, ow, 0.05, 0.05, RED, D); }
        else pagodas.renji(G, cx, base + 1.1, hd - 0.02, ow - 0.4, 1.6, 0x8a6448);
      }
      for (let i = 0; i <= n; i++) pagodas.bracket(G.sub(0, base + h, hd), -hw + (i * hw * 2) / n, 0.68, s === 0);
      G.box(mat.plaster, 0, base + h, hd - 0.08, hw * 2, 1.0, 0.12, 0xe8dcc0, { cast: false });
      // veranda rail
      const vw = (s % 2 ? d + 0.6 : w + 0.6) / 2 - 0.15, vd = (s % 2 ? w + 0.6 : d + 0.6) / 2 - 0.15;
      const V = F.sub(0, 1.48, 0, (s * Math.PI) / 2);
      for (const [a, b] of s === 0 ? [[-vw, -3.1], [3.1, vw]] : [[-vw, vw]]) {
        for (const hy of [0.78, 0.45]) V.box(mat.lacquer, (a + b) / 2, hy, vd, b - a + 0.2, 0.08, 0.09, RED, { cast: false, grain: true });
        const m = Math.max(1, Math.round((b - a) / 1.3));
        for (let j = 0; j <= m; j++) { V.box(mat.lacquer, a + (j * (b - a)) / m, 0, vd, 0.11, 0.86, 0.11, RED, { fine: true, cast: false }); }
        for (const e of [a, b]) V.blob(mat.gold, e, 0.98, vd, 0.1, 0.14, 0.1, 0xd8a850, D);
      }
    }
    roofs.roof(F.sub(0, 0, -0.5), {
      type: 'irimoya', w: w + 2.6, d: d + 2.8, y: base + h + 1.0, rise: 6.2, lift: 1.5, curve: 0.68, thick: 0.36, gableAt: 0.52, ribs: ALL, caps: ALL, raft: ALL, raftLen: 2.6, raftSpacing: 0.55, raftMat: mat.lacquer, raftW: 0.14, raftH: 0.17, endMat: mat.gold, endColor: 0xd8b060, woodMat: mat.lacquer, woodColor: 0xbca4a4, hafuMat: mat.lacquerBlack, gegyoMat: mat.gold, gegyoColor: 0xe8c068, finial: 'shachi', ridgeScale: 1.3, ns: 16, nu: 7, tileColor: [0.82, 0.86, 0.95],
    });
    // entrance porch and steps
    for (const s of [1, -1]) {
      F.box(mat.lacquer, s * 3.0, 0.55, d / 2 + 2.3, 0.34, 4.6, 0.34, RED);
      F.beam(mat.lacquer, [s * 3.0, 4.9, d / 2 + 2.3], [s * 3.0, 6.0, d / 2 - 1.8], 0.24, 0.3, RED, { cast: false });
    }
    F.box(mat.lacquer, 0, 5.0, d / 2 + 2.3, 6.9, 0.36, 0.32, RED, { grain: true });
    roofs.lean(F.sub(0, 0, d / 2 - 1.2), { w: 8.6, depth: 4.6, y: 5.35, rise: 1.6, lift: 0.5, thick: 0.2, ribs: true, caps: true, raft: true, woodMat: mat.lacquer, woodColor: 0xbca4a4, ns: 9, tileColor: [0.82, 0.86, 0.95] });
    for (let i = 0; i < 8; i++) F.box(mat.stone, 0, 0, d / 2 + 0.55 + (7 - i) * 0.33, 5.6, ((i + 1) / 8) * 1.48, 0.36, i % 2 ? 0xd4cec0 : 0xc6c0b2, { cast: false });
    for (const s of [1, -1]) props.lantern(F, s * 2.0, 3.55, d / 2 + 2.45, 0.4, 0.95, 'lanWhiteGoshin', { seg: 12 });
    sign(F, '大雄殿', 'kanban', 2.4, 0.85, 0, 5.05, d / 2 - 2.15);
    fp.add({ x: C.x, z: C.z, w: w + 4, d: d + 5 }, 'building');
    pools.push({ x: C.x, y, z: C.z + d / 2 + 4.5, r: 5.5, color: 0xffb070 });
    // incense burner under its own little roof
    const bz = d / 2 + 7.4;
    F.cyl(mat.stone, 0, 0, bz, 1.1, 1.0, 0.3, 12, 0xc8c2b4, DC);
    for (const [sx, sz] of [[1, 1], [1, -1], [-1, 1], [-1, -1]]) F.box(mat.bronze, sx * 0.45, 0.3, bz + sz * 0.45, 0.2, 0.45, 0.2, 0xa8c0b0, DC);
    F.lathe(mat.bronze, 0, 0.7, bz, [[0.45, 0], [0.82, 0.18], [0.9, 0.55], [0.72, 0.82], [0.86, 0.95], [0.66, 0.95]], 16, 0xb0c8b8, DC);
    F.cyl(mat.sand, 0, 1.52, bz, 0.68, 0.68, 0.06, 16, 0xb8b0a0, D);
    for (let i = 0; i < 14; i++) F.box(mat.woodDark, Math.sin(i * 2.4) * 0.4 * ((i % 5) / 5 + 0.2), 1.55, bz + Math.cos(i * 2.4) * 0.4 * ((i % 5) / 5 + 0.2), 0.02, 0.32, 0.02, 0xc8a878, D);
    fp.add({ x: C.x, z: C.z + bz, r: 1.4 }, 'prop');

    const wz = (x, yy, z) => [C.x + x, y + yy, C.z + z];
    spots.add({ type: 'pray', position: wz(0, 0, bz + 1.7), yaw: Math.PI });
    spots.add({ type: 'pray', position: wz(-1.5, 0, bz + 1.1), yaw: Math.PI - 0.5 });
    spots.add({ type: 'pray', position: wz(1.6, 0, bz + 1.4), yaw: Math.PI + 0.5 });
    spots.add({ type: 'pray', position: wz(0.6, 1.48, d / 2 - 0.3), yaw: Math.PI });
    spots.add({ type: 'sit', position: wz(-8, 1.48, d / 2 - 0.1), yaw: 0, pose: 'sit' });
    spots.add({ type: 'sit', position: wz(-7, 1.48, d / 2 - 0.1), yaw: -0.3, pose: 'sit' });
    spots.add({ type: 'tea', position: wz(8, 1.48, d / 2 - 0.1), yaw: 0, pose: 'sit' });
    spots.add({ type: 'cat', position: wz(10.4, 1.48, d / 2 - 0.2), yaw: -0.6 });
    spots.add({ type: 'sweep', position: wz(5.5, 0, d / 2 + 6), yaw: -0.8 });
  }

  function bellTower(x, z, y) {
    const F = M.frame(x, y, z, 0);
    F.box(mat.stoneWall, 0, -0.3, 0, 6.6, 1.5, 6.6, 0xffffff);
    F.box(mat.stone, 0, 1.18, 0, 6.8, 0.18, 6.8, 0xd8d2c4);
    for (let i = 0; i < 6; i++) F.box(mat.stone, 3.5 + (5 - i) * 0.32, 0, 0, 0.34, ((i + 1) / 6) * 1.36, 1.7, 0xd0cabc, { cast: false });
    for (const [sx, sz] of [[1, 1], [1, -1], [-1, 1], [-1, -1]]) F.beam(mat.lacquer, [sx * 2.3, 1.35, sz * 2.3], [sx * 1.95, 5.1, sz * 1.95], 0.34, 0.34, RED, {});
    for (const hy of [2.5, 4.7]) for (let s = 0; s < 4; s++) F.sub(0, 0, 0, (s * Math.PI) / 2).box(mat.lacquer, 0, hy, hy < 3 ? 2.16 : 1.98, hy < 3 ? 4.3 : 4.3, 0.2, 0.2, RED, { cast: false, grain: true });
    for (let s = 0; s < 4; s++) { const G = F.sub(0, 4.95, 0, (s * Math.PI) / 2); for (const c of [-1.95, 0, 1.95]) pagodas.bracket(G.sub(0, 0, 1.95), c, 0.55, false); }
    roofs.roof(F, { type: 'irimoya', w: 7.4, d: 6.8, y: 5.75, rise: 2.3, lift: 0.7, curve: 0.66, ribs: ALL, caps: ALL, raft: ALL, raftLen: 1.4, raftMat: mat.lacquer, woodMat: mat.lacquer, woodColor: 0xc0a8a8, gegyoMat: mat.gold, gegyoColor: 0xe0b860, finial: 'oni' });
    F.box(mat.lacquerBlack, 0, 4.5, 0, 0.14, 0.5, 0.14, 0xffffff, D);
    F.lathe(mat.bronze, 0, 2.3, 0, [[0.92, 0], [0.86, 0.12], [0.82, 0.5], [0.78, 1.45], [0.62, 1.95], [0.32, 2.2], [0.001, 2.24]], 18, 0x90b0a0);
    for (const hy of [0.42, 0.55, 1.5]) ring(F, 2.3 + hy, 0.81, 0.028, mat.bronze, 0x70907f);
    for (let i = 0; i < 24; i++) { const a = (i / 24) * Math.PI * 2; for (const hy of [1.68, 1.84]) F.blob(mat.bronze, Math.sin(a) * 0.72, 2.3 + hy, Math.cos(a) * 0.72, 0.04, 0.04, 0.04, 0xb8d0c0, D); }
    // striking log slung on ropes
    F.tube(mat.wood, [[1.05, 3.0, 0], [1.9, 3.0, 0], [2.75, 3.0, 0]], 0.14, 0.14, 8, 0xb08060, { caps: true });
    for (const lx of [1.3, 2.5]) F.beam(mat.thatch, [lx, 3.1, 0], [lx, 4.8, 0], 0.03, 0.03, 0xd8c090, D);
    fp.add({ x, z, w: 10, d: 8 }, 'building');
    spots.add({ type: 'pray', position: [x + 3.0, y + 1.36, z + 0.9], yaw: -Math.PI / 2 - 0.3 });
  }
  function ring(F, y, r, t, m, color) {
    const pts = [];
    for (let i = 0; i <= 14; i++) { const a = (i / 14) * Math.PI * 2; pts.push([Math.sin(a) * r, y, Math.cos(a) * r]); }
    F.tube(m, pts, t, t, 4, color, D);
  }

  /** Raked gravel: a painted height field turned into colour and normal maps. */
  function gravelGarden(rnd) {
    const G = layout.TEMPLE.gravel, y = layout.TEMPLE.y;
    const w = G.x1 - G.x0, d = G.z1 - G.z0, cx = (G.x0 + G.x1) / 2, cz = (G.z0 + G.z1) / 2;
    const rocks = [[-9.5, -4.6, 1.5], [-6.6, -2.6, 0.75], [4.2, 3.8, 1.25], [6.6, 5.6, 0.6], [8.6, -5.2, 0.95], [-2.2, 6.4, 0.55]];
    const W = 1024, Hh = 768, sx = W / w, sz = Hh / d;
    const grain = new Float32Array(W * Hh);
    for (let i = 0; i < grain.length; i++) grain[i] = rnd();
    const height = new Float32Array(W * Hh);
    for (let j = 0; j < Hh; j++) for (let i = 0; i < W; i++) {
      const x = i / sx - w / 2, z = j / sz - d / 2;
      let near = 1e9;
      for (const [rx, rz, r] of rocks) near = Math.min(near, Math.hypot(x - rx, z - rz) - r);
      // rings close to the stones, long straight furrows elsewhere
      const t = near < 1.7 ? near / 0.3 : (z + Math.sin(x * 0.34) * 0.22) / 0.3;
      height[j * W + i] = Math.pow(0.5 + 0.5 * Math.cos(t * Math.PI * 2), 0.7);
    }
    const make = (fill) => {
      const c = document.createElement('canvas');
      c.width = W; c.height = Hh;
      const g = c.getContext('2d'), img = g.createImageData(W, Hh);
      for (let j = 0; j < Hh; j++) for (let i = 0; i < W; i++) { const [r, gg, b] = fill(i, j); const o = (j * W + i) * 4; img.data[o] = r; img.data[o + 1] = gg; img.data[o + 2] = b; img.data[o + 3] = 255; }
      g.putImageData(img, 0, 0);
      const t = new THREE.CanvasTexture(c);
      t.anisotropy = 8;
      return t;
    };
    const color = make((i, j) => { const k = j * W + i; const v = 170 + height[k] * 58 + (grain[k] - 0.5) * 46; return [v, v * 0.96, v * 0.88]; });
    color.colorSpace = THREE.SRGBColorSpace;
    const at = (i, j) => height[Math.max(0, Math.min(Hh - 1, j)) * W + Math.max(0, Math.min(W - 1, i))];
    const normal = make((i, j) => {
      const dx = (at(i + 1, j) - at(i - 1, j)) * 3.2, dy = (at(i, j + 1) - at(i, j - 1)) * 3.2;
      const l = Math.hypot(dx, dy, 1);
      return [(-dx / l) * 127 + 128, (dy / l) * 127 + 128, (1 / l) * 127 + 128];
    });
    const m = new THREE.MeshStandardMaterial({ map: color, normalMap: normal, roughness: 0.96 });
    m.name = 'city-raked-gravel';
    const geo = new THREE.PlaneGeometry(w, d);
    geo.rotateX(-Math.PI / 2);
    const mesh = new THREE.Mesh(geo, m);
    mesh.position.set(cx, y + 0.07, cz);
    mesh.receiveShadow = true;
    mesh.name = 'city-raked-gravel';
    root.add(mesh);
    const F = M.frame(cx, y, cz, 0);
    for (let s = 0; s < 4; s++) {
      const E = F.sub(0, 0, 0, (s * Math.PI) / 2);
      const hw = (s % 2 ? d : w) / 2, hd = (s % 2 ? w : d) / 2;
      for (let x = -hw; x < hw - 0.1; x += 1.6) E.box(mat.stone, x + 0.8, -0.05, hd + 0.2, 1.56, 0.24, 0.4, rnd.pick([0xc8c2b4, 0xb8b2a4, 0xd4cec0]), { cast: false });
    }
    let seed = 1;
    for (const [rx, rz, r] of rocks) {
      rock(F, rx, r * 0.42, rz, r * 0.8, r * 0.82, r * 0.68, 0x9a968a, seed++, mat.stone, DC);
      rock(F, rx + r * 0.62, r * 0.18, rz + r * 0.34, r * 0.42, r * 0.38, r * 0.42, 0x85827a, seed++, mat.stone, DC);
      rock(F, rx - r * 0.1, 0.03, rz + r * 0.1, r * 1.1, 0.16, r * 0.98, 0x5a8a34, seed++, mat.plain, D);
    }
    fp.add({ x: cx, z: cz, w: w + 1, d: d + 1 }, 'prop');
    spots.add({ type: 'sweep', position: [G.x0 + 8, y + 0.07, G.z1 - 4], yaw: 1.3, rake: true });
  }

  function temple(rnd) {
    const T = layout.TEMPLE, R = T.rect, y = T.y;
    const gx = T.gate.x, gz = R.z1 - 0.6;
    wall(R.x0 + 0.6, gz, gx - 6.4, gz, y);
    wall(gx + 6.4, gz, R.x1 - 0.6, gz, y);
    wall(R.x1 - 0.6, gz, R.x1 - 0.6, R.z0 + 0.6, y);
    wall(R.x1 - 0.6, R.z0 + 0.6, R.x0 + 0.6, R.z0 + 0.6, y);
    wall(R.x0 + 0.6, R.z0 + 0.6, R.x0 + 0.6, gz, y);
    sanmon(gx, gz - 1.0, y);
    hall();
    bellTower(-124, -103, y);
    gravelGarden(rng('gravel'));
    // stepping stones from the gate up to the hall
    const way = [[-95, -64], [-91.5, -72], [-91.5, -86], [-95, -93.5], [-102, -95]];
    const F = M.frame(-95, y, -80, 0);
    for (let i = 0; i + 1 < way.length; i++) {
      const [ax, az] = way[i], [bx, bz] = way[i + 1];
      const len = Math.hypot(bx - ax, bz - az);
      for (let s = 0; s < len; s += 0.72) {
        const x = ax + ((bx - ax) * s) / len, z = az + ((bz - az) * s) / len;
        for (const k of [-0.55, 0.05, 0.62]) F.box(mat.stone, x + 95 + k + rnd.float(-0.05, 0.05), -0.05, z + 80, rnd.float(0.46, 0.56), 0.11, rnd.float(0.58, 0.68), rnd.pick([0xcac4b6, 0xbab4a6, 0xd6d0c2]), { cast: false });
      }
    }
    for (const [x, z] of [[-89, -66], [-89, -77], [-89, -88], [-98, -64], [-112, -96], [-92, -98], [-80, -92], [-60, -86], [-112, -64], [-124, -66]]) {
      const L = M.frame(x, y, z, 0);
      for (const q of kit.arch.stoneLantern({ h: 1.9 })) L.geo(q.mat, q.geo, 0, 0, 0, 0xffffff, { cast: !q.fine });
      fp.add({ x, z, r: 0.6 }, 'prop');
    }
    pools.push({ x: -89, y, z: -77, r: 3, color: 0xffa860 });
    temizuya(M.frame(-84, y, -97, 0), 0, 0, 0, -0.6);
    emaRack(M.frame(-118, y, -88, 0), 0, 0, -8, 0, rnd);
    spots.add({ type: 'walk', path: [[-95, y + 0.1, -56], [-95, y + 0.1, -66], [-91.5, y + 0.1, -73], [-91.5, y + 0.1, -87], [-95, y + 0.1, -94], [-102, y + 0.1, -96]], loop: false, width: 1.3 });
    spots.add({ type: 'walk', path: [[-92, y, -97], [-82, y, -90], [-64, y, -92], [-60, y, -99], [-70, y, -96], [-84, y, -101]], loop: true, width: 1.2 });
    // the forecourt: a tea stall and pilgrims
    for (const [x, z, yaw, col] of [[-103, -54.5, 0.2, 0xc22a18], [-86.5, -54, -0.25, 0xd8701c]]) {
      const P = M.frame(x, H(x, z), z, yaw);
      // the forecourt slopes: each tea stall stands on a level stone footing
      P.box(mat.stoneWall, 0.1, -1.9, -0.2, 5.1, 1.9, 2.2, 0xd8d0c4);
      P.box(mat.stone, 0.1, -0.05, -0.2, 5.3, 0.08, 2.4, 0xcfc8bd);
      props.bench(P, 0, 0, 0, 2.0, 0, true);
      props.parasol(P, 1.35, 0, -0.45, col, 1.05);
      spots.add({ type: 'tea', position: P.world(-0.45, 0.46, 0), yaw, pose: 'sit' });
      spots.add({ type: 'sit', position: P.world(0.45, 0.46, 0), yaw: yaw - 0.25, pose: 'sit' });
      spots.add({ type: 'vendor', position: P.world(-1.6, 0.04, -0.5), yaw: yaw + 0.6 });
      props.nobori(P, -2.5, 0, -0.9, col === 0xc22a18 ? 0 : 3, 0, 3.4);
      props.andon(P, 2.6, 0, 0.3, 1.2);
      for (const bx of [-0.8, 0.1, 0.75]) { P.cyl(mat.plaster, bx, 0.49, 0.12, 0.045, 0.06, 0.09, 7, 0xe8f0e0, D); P.blob(mat.plain, bx + 0.16, 0.5, -0.08, 0.07, 0.035, 0.07, 0xe89ab0, D); }
      P.blob(mat.bronze, -0.15, 0.56, -0.1, 0.11, 0.09, 0.11, 0x708878, D);
      fp.add({ x, z, r: 2 }, 'prop');
    }
  }

  // ---------- islets ----------
  function azumaya(F, r = 2.6) {
    F.cyl(mat.stone, 0, -0.4, 0, r + 0.5, r + 0.35, 0.9, 8, 0xc8c2b4);
    for (let i = 0; i < 6; i++) {
      const a = (i / 6) * Math.PI * 2;
      F.cyl(mat.lacquer, Math.sin(a) * r, 0.45, Math.cos(a) * r, 0.14, 0.13, 2.9, 8, RED, { capTop: false });
      const b = ((i + 1) / 6) * Math.PI * 2;
      F.beam(mat.lacquer, [Math.sin(a) * r, 3.2, Math.cos(a) * r], [Math.sin(b) * r, 3.2, Math.cos(b) * r], 0.14, 0.24, RED, { cast: false });
      if (i % 2) { F.beam(mat.wood, [Math.sin(a) * r * 0.92, 0.95, Math.cos(a) * r * 0.92], [Math.sin(b) * r * 0.92, 0.95, Math.cos(b) * r * 0.92], 0.45, 0.1, 0xc09070, {}); F.beam(mat.lacquer, [Math.sin(a) * r, 1.35, Math.cos(a) * r], [Math.sin(b) * r, 1.35, Math.cos(b) * r], 0.08, 0.09, RED, { cast: false }); }
      props.lantern(F, Math.sin(a + 0.52) * (r * 0.92), 2.45, Math.cos(a + 0.52) * (r * 0.92), 0.17, 0.42, i % 2 ? 'lanSakura' : 'lanWhite');
    }
    roofs.roof(F, { type: 'pyramid', w: r * 2 + 2.2, d: r * 2 + 2.2, y: 3.45, rise: 2.0, lift: 0.6, tileMat: mat.copperRoof, ribs: ALL, caps: ALL, raft: ALL, woodMat: mat.lacquer, woodColor: 0xc0a8a8, ns: 8, nu: 5 });
    F.blob(mat.gold, 0, 6.15, 0, 0.24, 0.32, 0.24, 0xe0b860, DC);
  }

  function isletSites() {
    // [torii, pavilion, lanterns] per islet, seated on the ground there
    const site = (x, z, yaw) => M.frame(x, H(x, z), z, yaw);
    const lamps = (list) => { for (const [x, z] of list) { const F = site(x, z, 0); for (const q of kit.arch.stoneLantern({ h: 1.8 })) F.geo(q.mat, q.geo, 0, 0, 0, 0xffffff, { cast: !q.fine }); fp.add({ x, z, r: 0.6 }, 'prop'); pools.push({ x, y: H(x, z), z, r: 2.2, color: 0xffa860 }); } };
    // east: gate at the bridge head, pavilion looking back at the city
    torii(site(351, -44.2, -Math.PI / 2), 4.4, 4.6, { detail: true, name: '弁天' });
    azumaya(site(371, -27, 0.3));
    fp.add({ x: 371, z: -27, r: 7.5 }, 'building'); // wider than the roof so tree crowns stay off it
    lamps([[356, -40], [356, -49], [366, -41], [366, -51], [375, -40], [377, -53]]);
    spots.add({ type: 'sit', position: [371 - 1.9, H(371, -27) + 1.05, -27 - 1.0], yaw: -2.0, pose: 'sit' });
    spots.add({ type: 'tea', position: [371 + 1.9, H(371, -27) + 1.05, -27 - 1.0], yaw: 2.0, pose: 'sit' });
    spots.add({ type: 'pray', position: [384, H(384, -40), -40], yaw: Math.PI });
    spots.add({ type: 'walk', path: [[352, H(352, -44), -44], [362, H(362, -45), -45], [373, H(373, -46), -46], [377, H(377, -36), -36], [372, H(372, -31), -31]], loop: false, width: 1.4 });
    // west: a little worship hall
    torii(site(-358, 36, Math.PI / 2), 4.0, 4.2, { detail: true, name: '龍神' });
    // set back and to one side: nature plants a great sakura on each islet's centre, which frames the hall
    const F = site(-392, 20, 1.13);
    F.box(mat.stoneWall, 0, -0.5, 0, 9, 1.3, 8, 0xffffff);
    F.box(mat.wood, 0, 0.8, -0.6, 6.2, 3.1, 4.4, 0xa88068);
    for (const x of [-3.1, -1.05, 1.05, 3.1]) F.box(mat.lacquer, x, 0.8, 1.62, 0.26, 3.1, 0.26, RED);
    for (const x of [-2.05, 0, 2.05]) pagodas.doors(F, x, 0.95, 1.62, 1.55, 2.2, x ? 0xc89870 : 0xffd8a0);
    roofs.roof(F.sub(0, 0, -0.4), { type: 'irimoya', w: 9.4, d: 7.6, y: 3.95, rise: 2.7, lift: 0.85, tileMat: mat.copperRoof, ribs: ALL, caps: ALL, raft: ALL, woodMat: mat.lacquer, woodColor: 0xc0a8a8, finial: 'shachi', gegyoMat: mat.gold, gegyoColor: 0xe0b860 });
    for (let i = 0; i < 4; i++) F.box(mat.stone, 0, 0, 4.15 + (3 - i) * 0.32, 3.0, ((i + 1) / 4) * 0.8, 0.34, 0xd0cabc, { cast: false });
    shimenawa(F, [-1.1, 3.5, 1.9], [1.1, 3.5, 1.9], 0.14, 0.14, 3);
    for (const s of [1, -1]) fox(F, s * 3.6, 0.8, 2.9, -s * 0.2);
    fp.add({ x: -392, z: 20, r: 10 }, 'building');
    lamps([[-364, 40], [-364, 31], [-374, 34], [-372, 26]]);
    spots.add({ type: 'pray', position: [-386.1, H(-386.1, 22.8), 22.8], yaw: -2.01 });
    spots.add({ type: 'walk', path: [[-356, H(-356, 36), 36], [-368, H(-368, 32), 32], [-377, H(-377, 28), 28], [-384.5, H(-384.5, 23.5), 23.5]], loop: false, width: 1.4 });
    // northeast: gate and pavilion high on the far rock
    const yawN = Math.atan2(246 - 262, -272 - -300);
    torii(site(249, -277, yawN), 4.0, 4.2, { detail: true, name: '天狗' });
    azumaya(site(275, -295, yawN), 3.0);
    fp.add({ x: 275, z: -295, r: 8.5 }, 'building');
    lamps([[251, -283], [257, -279], [256, -292], [263, -288]]);
    spots.add({ type: 'sit', position: [273, H(275, -295) + 1.05, -293.5], yaw: yawN, pose: 'sit' });
  }

  function build() {
    toriiPath(rng('torii'));
    shrine(rng('shrine'));
    temple(rng('temple'));
    isletSites();
  }

  return { build, torii, shimenawa, komainu, fox };
}
