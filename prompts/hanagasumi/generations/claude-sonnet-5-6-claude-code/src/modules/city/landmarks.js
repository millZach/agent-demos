// What breaks up the sea of roofs: tall lamp-lit towers with a roof at every floor, and walled gardens with
// pale gravel, a blossom tree, a pine or a red maple and a rug for viewing them. Each takes over one town lot.
import { S, D, FACE, scaleColor } from './mesher.js';
import { ALL } from './roofs.js';
import { GLAZE, HOT, LAMP } from './building.js';

export function createLandmarks({ kit, atlas, roofs, props, spots, pools, buildings }) {
  const mat = kit.mat, uv = atlas.uv;
  const { glowQuad } = buildings;
  const CORNERS = [[1, 1], [1, -1], [-1, 1], [-1, -1]];

  // ---------- towers ----------
  /** spec: { tiers, glaze, wall }. y = 0 at street level, front = +z. */
  function tower(F, lot, rnd, spec) {
    const g = GLAZE[spec.glaze];
    const W = Math.min(lot.w - 1.4, 8.2), Dp = Math.min(lot.d - 2.0, 8.0);
    F.box(mat.stone, 0, -1.7, 0, W + 0.6, 2.2, Dp + 0.6, 0xffffff, { cast: false });
    const heights = [3.3, 2.85, 2.65, 2.55, 2.5].slice(0, spec.tiers);
    let y = 0.5;
    heights.forEach((h, i) => {
      const w = W - i * 0.8, d = Dp - i * 0.8, top = i === heights.length - 1;
      F.box(mat.plaster, 0, y, 0, w, h, d, spec.wall, { faces: FACE.sides });
      for (const [sx, sz] of CORNERS) F.box(mat.lacquer, (sx * w) / 2, y, (sz * d) / 2, 0.22, h, 0.22, 0xffffff, { faces: FACE.sides });
      if (i > 0) F.box(mat.wood, 0, y - 0.04, 0, w + 1.2, 0.14, d + 1.2, 0x9a6048, { faces: FACE.all });
      for (let s = 0; s < 4; s++) {
        const G = F.sub(0, y, 0, (s * Math.PI) / 2);
        const half = (s % 2 ? d : w) / 2, out = (s % 2 ? w : d) / 2, a = half - 0.45;
        const n = Math.max(2, Math.round((a * 2) / 1.3));
        const sill = i === 0 ? 1.0 : 0.72;
        for (let k = 0; k < n; k++) glowQuad(G, -a + (k * 2 * a) / n, -a + ((k + 1) * 2 * a) / n, sill, h - 0.5, out + 0.02, rnd.pick(['win0', 'win1', 'win3', 'win6', 'win2']), rnd.chance(0.65) ? HOT : 0xffffff);
        for (let k = 0; k <= n; k++) G.box(mat.woodDark, -a + (k * 2 * a) / n, sill, out + 0.045, 0.09, h - 0.5 - sill, 0.06, 0xffffff, { cast: false, faces: FACE.px | FACE.nx | FACE.pz });
        G.box(mat.woodDark, 0, sill - 0.08, out + 0.05, a * 2 + 0.2, 0.09, 0.09, 0xffffff, { cast: false, grain: true });
        if (i > 0) {
          G.box(mat.lacquer, 0, 0.7, out + 0.55, half * 2 + 1.2, 0.09, 0.09, 0xffffff, { cast: false });
          const m = Math.max(3, Math.round(half * 1.6));
          for (let k = 0; k <= m; k++) G.box(mat.lacquer, -half - 0.55 + (k * (half * 2 + 1.1)) / m, 0.08, out + 0.55, 0.09, 0.66, 0.09, 0xffffff, D);
        }
      }
      const eave = y + h - 0.05;
      if (!top) {
        roofs.roof(F, { type: 'skirt', w: w + 2.3, d: d + 2.3, inner: [w - 0.6, d - 0.6], y: eave, rise: 0.95, lift: 0.5, thick: 0.14, ns: 5, nu: 3, caps: ALL, raft: i === 0 ? 1 : 0, tileColor: g.tile, ridgeColor: g.ridge, ridgeScale: 0.85, finial: 'oni', woodMat: mat.lacquer, woodColor: 0xc8b0b0 });
        for (const [sx, sz] of CORNERS) props.lantern(F, sx * (w / 2 + 1.0), eave - 0.72, sz * (d / 2 + 1.0), 0.27, 0.62, 'lanRed', { tint: LAMP, seg: 6, cord: 0.14 });
        y = eave + 0.95 - 0.12;
      } else {
        roofs.roof(F, { type: 'irimoya', w: w + 2.8, d: d + 2.8, y: eave, rise: 2.9, lift: 0.85, thick: 0.18, ns: 7, nu: 4, caps: ALL, tileColor: g.tile, ridgeColor: g.ridge, ridgeScale: 1.1, finial: 'shachi', woodMat: mat.lacquer, woodColor: 0xc8b0b0, gegyoMat: mat.gold, gegyoColor: 0xe8c068 });
        // a string of three big lanterns drops from each corner of the crown
        for (const [sx, sz] of CORNERS) for (let k = 0; k < 3; k++) props.lantern(F, sx * (w / 2 + 1.25), eave - 0.75 - k * 0.78, sz * (d / 2 + 1.25), 0.3, 0.66, k % 2 ? 'lanWhite' : 'lanRed', { tint: LAMP, seg: 6, cord: 0.12, sway: 0.03 * (k + 1) });
      }
    });
    // front door with its curtain, and banners either side
    const hz = Dp / 2;
    glowQuad(F, -1.0, 1.0, 0.5, 2.75, hz + 0.06, 'glowWarm', [1.5, 1.2, 0.9]);
    props.noren(F, 0, 2.75, hz + 0.16, 2.3, 0.8, rnd.pick([1, 2, 4]), 4);
    F.box(mat.stone, 0, 0, hz + 0.45, 2.6, 0.5, 0.6, 0xffffff, { cast: false });
    for (const s of [1, -1]) props.nobori(F, s * (W / 2 + 0.05) - 0.36, 0, hz + 0.75, rnd.int(0, 7), 0, 5.4);
    const p = F.world(0, 0, hz + 1.6);
    pools.push({ x: p[0], y: p[1], z: p[2], r: 3.2, color: 0xffd0a0 });
    spots.add({ type: 'shop', position: F.world(0.8, 0, hz + 1.5), yaw: F.yaw + Math.PI });
    spots.add({ type: 'vendor', position: F.world(-1.6, 0, hz + 0.9), yaw: F.yaw });
  }

  // ---------- gardens ----------
  /** Loose petals or leaves: small diamonds scattered through a crown. */
  function crown(F, x, y, z, rx, ry, rz, n, size, colors, rnd) {
    for (let i = 0; i < n; i++) {
      let px, py, pz;
      do { px = rnd.float(-1, 1); py = rnd.float(-1, 1); pz = rnd.float(-1, 1); } while (px * px + py * py + pz * pz > 1);
      const c = [x + px * rx, y + py * ry, z + pz * rz];
      const a = rnd.float(0, Math.PI), b = rnd.float(-1.1, 0.5), r = size * rnd.float(0.7, 1.35);
      const u = [Math.cos(a) * r, 0, Math.sin(a) * r], v = [-Math.sin(a) * Math.sin(b) * r, Math.cos(b) * r, Math.cos(a) * Math.sin(b) * r];
      const col = rnd.pick(colors);
      F.quad(atlas.cloth, [c[0] - u[0], c[1] - u[1], c[2] - u[2]], [c[0] - v[0], c[1] - v[1], c[2] - v[2]], [c[0] + u[0], c[1] + u[1], c[2] + u[2]], [c[0] + v[0], c[1] + v[1], c[2] + v[2]], col, { cast: true, uv: uv.white, sway: [0.03, 0.02, 0.03, 0.05] });
    }
  }
  const BLOSSOM = [0xffc4d6, 0xfaa8c4, 0xffdbe6, 0xf590b4];
  const MAPLE = [0xd83818, 0xe86020, 0xb82014, 0xf08828];
  const BARK = [0.75, 0.66, 0.62];
  const PINE = [0x3c6426, 0x4a7430, 0x2e5220];

  function tree(F, x, z, rnd, kind) {
    if (kind === 'pine') {
      F.tube(mat.woodDark, [[x, 0, z], [x + 0.35, 1.3, z], [x - 0.15, 2.5, z + 0.1], [x + 0.2, 3.5, z]], (t) => 0.24 - 0.17 * t, (t) => 0.24 - 0.17 * t, 6, BARK);
      for (const [dx, hy, dz, r] of [[0.9, 1.9, 0.2, 1.25], [-1.1, 2.6, -0.2, 1.15], [0.6, 3.1, -0.5, 1.0], [0.1, 3.75, 0.1, 1.05]]) {
        F.beam(mat.woodDark, [x + dx * 0.15, hy - 0.25, z + dz * 0.15], [x + dx, hy, z + dz], 0.09, 0.09, BARK, { ends: false });
        F.blob(mat.plaster, x + dx, hy + 0.1, z + dz, r * 0.72, r * 0.2, r * 0.66, 0x24401a, {}, 0.45, rnd.int(0, 99));
        crown(F, x + dx, hy + 0.18, z + dz, r, r * 0.32, r * 0.9, 85, 0.14, PINE, rnd);
      }
      return;
    }
    const red = kind === 'maple';
    const k = red ? 0.82 : 1;
    F.tube(mat.woodDark, [[x, 0, z], [x + 0.22, 1.2 * k, z], [x - 0.1, 2.3 * k, z + 0.15]], (t) => (0.28 - 0.14 * t) * k, (t) => (0.28 - 0.14 * t) * k, 6, BARK);
    for (const [dx, dy, dz] of [[1.5, 3.5, 0.4], [-1.4, 3.7, -0.3], [0.2, 4.2, 1.1], [-0.1, 4.0, -1.3]]) F.tube(mat.woodDark, [[x - 0.1, 2.2 * k, z + 0.15], [x + dx * 0.55, dy * 0.8 * k, z + dz * 0.55], [x + dx, dy * k, z + dz]], (t) => 0.11 - 0.08 * t, (t) => 0.11 - 0.08 * t, 4, BARK);
    const cols = red ? MAPLE : BLOSSOM;
    crown(F, x, 3.7 * k, z, 2.4 * k, 1.35 * k, 2.4 * k, 330, 0.17, cols, rnd);
    for (const [dx, dy, dz] of [[1.6, 3.4, 0.4], [-1.5, 3.7, -0.4], [0.2, 4.4, 0.9]]) crown(F, x + dx * k, dy * k, z + dz * k, 1.1, 0.8, 1.1, 75, 0.16, cols, rnd);
  }

  function garden(F, lot, rnd, spec) {
    const hw = (lot.w - 0.3) / 2, hd = (lot.d - 0.3) / 2, g = GLAZE[spec.glaze];
    F.box(mat.stone, 0, -1.7, 0, hw * 2, 1.73, hd * 2, 0xc8c2b4, { cast: false });
    F.quad(mat.stone, [-hw + 0.2, 0.05, hd - 0.2], [hw - 0.2, 0.05, hd - 0.2], [hw - 0.2, 0.05, -hd + 0.2], [-hw + 0.2, 0.05, -hd + 0.2], [1.5, 1.45, 1.32], S);
    // tiled garden wall on three sides, a little roofed gate on the street
    const wall = (x, z, len, yaw) => {
      const G = F.sub(x, 0, z, yaw);
      G.box(mat.plaster, 0, 0, 0, len, 1.45, 0.24, 0xf6f1e4);
      G.box(mat.roofTile, 0, 1.45, 0, len + 0.1, 0.17, 0.5, g.tile, { cast: false });
      G.box(mat.roofRidge, 0, 1.62, 0, len + 0.1, 0.1, 0.15, g.ridge, { cast: false });
    };
    wall(0, -hd + 0.12, hw * 2, 0);
    for (const s of [1, -1]) wall(s * (hw - 0.12), 0, hd * 2 - 0.5, Math.PI / 2);
    for (const s of [1, -1]) wall(s * (hw + 1.1) / 2, hd - 0.12, hw - 1.1, 0);
    for (const s of [1, -1]) F.box(mat.woodDark, s * 1.1, 0, hd - 0.12, 0.2, 2.35, 0.2, 0xffffff);
    roofs.roof(F.sub(0, 0, hd - 0.12), { type: 'gable', w: 3.1, d: 1.2, y: 2.3, rise: 0.55, lift: 0.14, thick: 0.1, ns: 3, nu: 2, finial: 'oni', ridgeScale: 0.7, tileColor: g.tile, ridgeColor: g.ridge, gableColor: 0xf0e8d8 });
    for (let i = 0; i < 5; i++) F.blob(mat.stone, rnd.float(-0.2, 0.2), 0.07, hd - 0.9 - i * 0.62, 0.3, 0.06, 0.24, 0xc8c4b8, D, 0.4, i);

    const s = rnd.sign();
    tree(F, s * (hw - 2.4), -hd + 2.5, rnd, spec.tree);
    // moss mounds and clipped azaleas round the edges
    for (let i = 0; i < 7; i++) {
      const x = rnd.float(-hw + 0.9, hw - 0.9), z = -hd + rnd.float(0.7, 1.4), r = rnd.float(0.35, 0.75);
      const col = rnd.pick([0x4c7a2a, 0x3c6422, 0x6a9238, 0xd86090]);
      F.blob(mat.plaster, x, r * 0.35, z, r * 0.7, r * 0.45, r * 0.6, scaleColor(col, 0.6), {}, 0.35, rnd.int(0, 99));
      crown(F, x, r * 0.45, z, r, r * 0.6, r * 0.85, 36, 0.12, [col, col, scaleColor(col, 1.35)], rnd);
    }
    // a small pond ringed with stones
    const px = -s * (hw - 2.1), pz = -hd + 2.8, pr = Math.min(1.35, hw - 1.6);
    F.cyl(mat.lacquerBlack, px, 0.04, pz, pr, pr, 0.05, 10, [2.2, 5.5, 7], S);
    for (let i = 0; i < 9; i++) { const a = (i / 9) * Math.PI * 2; F.blob(mat.stone, px + Math.cos(a) * pr, 0.1, pz + Math.sin(a) * pr, 0.28, 0.2, 0.26, 0xb8b4a8, S, 0.5, i * 3); }
    for (const p of kit.arch.stoneLantern({ h: 1.5 })) F.sub(-s * (hw - 0.9), 0, 0.9).geo(p.mat, p.geo, 0, 0, 0, 0xffffff, { cast: !p.fine });

    // the rug under the tree, with its boxes and bottles
    const mx = s * (hw - 2.3), mz = Math.min(hd - 2.0, 1.0);
    F.quad(atlas.print, [mx - 1.3, 0.1, mz + 1.0], [mx + 1.3, 0.1, mz + 1.0], [mx + 1.3, 0.1, mz - 1.0], [mx - 1.3, 0.1, mz - 1.0], 0xffffff, { cast: false, uv: uv.felt });
    for (const [dx, dz] of [[0, 0], [0.35, -0.15], [-0.3, 0.2]]) F.box(mat.lacquer, mx + dx, 0.1, mz + dz, 0.26, 0.12, 0.26, 0xffffff, D);
    const seats = [[-0.85, 0.1, Math.PI / 2], [0.85, 0, -Math.PI / 2], [0.05, -0.75, 0], [-0.1, 0.7, Math.PI]].map(([dx, dz, yaw]) => [...F.world(mx + dx, 0.1, mz + dz), F.yaw + yaw]);
    spots.add({ type: 'picnic', position: F.world(mx, 0.1, mz), yaw: F.yaw, seats });
    const q = F.world(-s * (hw - 0.9), 0, 0.9);
    pools.push({ x: q[0], y: q[1], z: q[2], r: 2.0, color: 0xffc890 });
  }

  return { tower, garden };
}
