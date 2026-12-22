// Curved Japanese roofs written straight into the mesher: swept-up corners, cover-tile ribs that line up with the
// painted tile texture, round end tiles, rafters under the eaves, ridge mouldings, onigawara and gable boards.
import { N, D, S, lin, scaleColor } from './mesher.js';

const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
const lerp = (a, b, t) => a + (b - a) * t;

export const FRONT = 1, BACK = 2, RIGHT = 4, LEFT = 8, ALL = 15;
const RIB = 0.3, RIB_PHASE = 0.23 * 0.3;

export function createRoofs(kit) {
  const mat = kit.mat;

  /** An extruded ridge-end tile (onigawara) centred at (x,y,z), facing local yaw. k = size. */
  function oni(F, x, y, z, yaw, k, color, m = mat.roofRidge, o = S) {
    const G = F.sub(x, y, z, yaw);
    const p = [[-0.36, 0], [0.36, 0], [0.4, 0.18], [0.24, 0.46], [0, 0.72], [-0.24, 0.46], [-0.4, 0.18]].map(([a, b]) => [a * k, b * k]);
    const d = 0.08 * k;
    for (let i = 1; i + 1 < p.length; i++) {
      G.tri(m, [p[0][0], p[0][1], d], [p[i][0], p[i][1], d], [p[i + 1][0], p[i + 1][1], d], color, o);
      G.tri(m, [p[0][0], p[0][1], -d], [p[i + 1][0], p[i + 1][1], -d], [p[i][0], p[i][1], -d], color, o);
    }
    for (let i = 0; i < p.length; i++) {
      const a = p[i], b = p[(i + 1) % p.length];
      G.quad(m, [a[0], a[1], -d], [b[0], b[1], -d], [b[0], b[1], d], [a[0], a[1], d], color, o);
    }
  }

  /** A shachihoko / shibi finial (curled fish tail) for castle and temple ridges. dir = +1 or -1 along x. */
  function shachi(F, x, y, z, dir, k, m = mat.gold) {
    const pts = [];
    for (let i = 0; i <= 8; i++) {
      const t = i / 8;
      pts.push([x - dir * (0.55 * Math.sin(t * 2.2)) * k, y + 0.15 * k + t * 1.35 * k, z]);
    }
    F.tube(m, pts, (t) => (0.24 - 0.17 * t) * k, (t) => (0.3 - 0.2 * t) * k, 6, 0xffffff, { caps: true });
    const tip = pts[8];
    for (const side of [1, -1]) F.tube(m, [tip, [tip[0] + dir * 0.2 * k, tip[1] + 0.34 * k, z + side * 0.24 * k]], (t) => 0.09 * k * (1 - t) + 0.01, 0.03 * k, 4, 0xffffff);
    F.blob(m, x + dir * 0.06 * k, y + 0.28 * k, z, 0.34 * k, 0.28 * k, 0.26 * k, 0xffffff);
  }

  /**
   * roof(F, opts). Eaves sit at local y = opts.y. w,d outer eave size. type irimoya|gable|hip|pyramid|skirt.
   * ribs/caps/raft are face bitmasks (FRONT|BACK|RIGHT|LEFT). ridge: 'x' (default) or 'z'.
   */
  function roof(F, o) {
    if (o.ridge === 'z') {
      const G = F.sub(0, 0, 0, Math.PI / 2);
      const swap = (m) => ((m & FRONT ? LEFT : 0) | (m & BACK ? RIGHT : 0) | (m & RIGHT ? FRONT : 0) | (m & LEFT ? BACK : 0));
      return roof(G, { ...o, ridge: 'x', w: o.d, d: o.w, ribs: swap(o.ribs || 0), caps: swap(o.caps || 0), raft: swap(o.raft || 0), inner: o.inner ? [o.inner[1], o.inner[0]] : undefined });
    }
    const type = o.type || 'irimoya';
    const w = o.w, d = o.d, y = o.y || 0;
    const size = Math.min(w, d);
    const rise = o.rise ?? size * (type === 'skirt' ? 0.16 : 0.32);
    const lift = o.lift ?? clamp(size * 0.058, 0.12, 0.95);
    const thick = o.thick ?? clamp(size * 0.022, 0.1, 0.34);
    const curve = o.curve ?? 0.55;
    const tileMat = o.tileMat || mat.roofTile, tile = o.tileColor ?? 0xffffff;
    const wood = o.woodMat || mat.woodDark, woodColor = o.woodColor ?? 0xffffff;
    const ridgeMat = o.ridgeMat || mat.roofRidge, ridgeColor = o.ridgeColor ?? 0xffffff;
    const ribs = o.ribs || 0, caps = o.caps || 0, raft = o.raft || 0;
    const s0 = clamp(size / 8.5, 0.62, 1.9) * (o.ridgeScale ?? 1);
    const profile = (u) => rise * ((1 - curve) * u + curve * Math.pow(u, 2.4));
    const flare = lift * 0.55;

    const faces = [];
    const face = (bit, nx, nz, Rn, rn, half, uMin, uMax) => faces.push({ bit, n: [nx, nz], t: [nz, -nx], Rn, rn, half, uMin, uMax });
    let ridgeLen = 0, gk = 0;
    if (type === 'gable') {
      face(FRONT, 0, 1, d / 2, 0, () => w / 2, 0, 1);
      face(BACK, 0, -1, d / 2, 0, () => w / 2, 0, 1);
      ridgeLen = w;
    } else if (type === 'irimoya') {
      gk = o.gableAt ?? 0.48;
      const run = d / 2;
      face(FRONT, 0, 1, d / 2, 0, (u) => w / 2 - Math.min(u, gk) * run, 0, 1);
      face(BACK, 0, -1, d / 2, 0, (u) => w / 2 - Math.min(u, gk) * run, 0, 1);
      face(RIGHT, 1, 0, w / 2, w / 2 - run, (u) => (d / 2) * (1 - u), 0, gk);
      face(LEFT, -1, 0, w / 2, w / 2 - run, (u) => (d / 2) * (1 - u), 0, gk);
      ridgeLen = w - 2 * gk * run;
    } else {
      const [iw, id] = type === 'skirt' ? o.inner : type === 'hip' ? [Math.max(0, w - d), 0] : [0, 0];
      face(FRONT, 0, 1, d / 2, id / 2, (u) => lerp(w / 2, iw / 2, u), 0, 1);
      face(BACK, 0, -1, d / 2, id / 2, (u) => lerp(w / 2, iw / 2, u), 0, 1);
      face(RIGHT, 1, 0, w / 2, iw / 2, (u) => lerp(d / 2, id / 2, u), 0, 1);
      face(LEFT, -1, 0, w / 2, iw / 2, (u) => lerp(d / 2, id / 2, u), 0, 1);
      ridgeLen = type === 'hip' ? iw : 0;
    }

    const point = (f, s, u) => {
      const a = s * 2 - 1, h = f.half(u);
      const run = lerp(f.Rn, f.rn, u);
      let x = f.n[0] * run + f.t[0] * a * h;
      let z = f.n[1] * run + f.t[1] * a * h;
      let py = profile(u);
      const k = (1 - u) * (1 - u);
      py += lift * Math.pow(Math.abs(a), 4) * k;
      const out = flare * Math.pow(Math.abs(a), 6) * k;
      x += (f.n[0] + f.t[0] * Math.sign(a)) * out * 0.7;
      z += (f.n[1] + f.t[1] * Math.sign(a)) * out * 0.7;
      return [x, y + py, z];
    };
    const reach = (f, a) => {
      if (f.half(f.uMax) >= a) return f.uMax;
      let lo = f.uMin, hi = f.uMax;
      for (let i = 0; i < 10; i++) { const m = (lo + hi) / 2; if (f.half(m) >= a) lo = m; else hi = m; }
      return lo;
    };
    const woodDim = woodColor;
    const underColor = scaleColor(woodColor, 0.85);

    for (const f of faces) {
      const h0 = f.half(f.uMin);
      const ns = o.ns ?? clamp(Math.ceil((h0 * 2) / 1.7), 4, 14);
      const nu = o.nu ?? 4;
      const us = [];
      for (let j = 0; j <= nu; j++) us.push(lerp(f.uMin, f.uMax, j / nu));
      if (gk && f.uMax > gk) { us.push(gk); us.sort((a, b) => a - b); }
      const sl = Math.hypot(f.Rn - f.rn, rise) || 1;
      const rows = us.map((u) => {
        const row = [];
        for (let i = 0; i <= ns; i++) {
          const k = i / ns, s = lerp(k, 0.5 - 0.5 * Math.cos(Math.PI * k), 0.6);
          const p = point(f, s, u);
          row.push([p[0], p[1], p[2], (s * 2 - 1) * f.half(u), u * sl]);
        }
        return row;
      });
      F.grid(tileMat, rows, tile);
      const low = rows.map((r) => r.map((p) => [p[0], p[1] - thick, p[2], p[3], p[4]]));
      F.grid(wood, low.length > 3 ? [low[0], low[low.length >> 1], low[low.length - 1]] : low, underColor, N, true);
      // eave edge
      F.grid(wood, [low[0], rows[0]], woodDim);
      if (type === 'gable' || (type === 'irimoya' && f.n[1] !== 0)) {
        const from = type === 'gable' ? 0 : us.indexOf(gk);
        for (const i of [0, ns]) {
          const top = rows.slice(from).map((r) => r[i]), bot = low.slice(from).map((r) => r[i]);
          const map = (p, k) => [p[0], p[1], p[2], k * 0.5, p[1]];
          F.grid(wood, [bot.map(map), top.map(map)], woodDim, N, i === 0);
        }
      }

      const first = Math.ceil((-h0 + 0.09 - RIB_PHASE) / RIB), last = Math.floor((h0 - 0.09 - RIB_PHASE) / RIB);
      if (ribs & f.bit) {
        const r = o.ribR ?? 0.066, step = o.ribStep ?? 1;
        const rc = scaleColor(tile, 0.96);
        for (let k = first; k <= last; k += step) {
          const a = k * RIB + RIB_PHASE;
          const top = reach(f, Math.abs(a) + 0.08);
          if (top - f.uMin < 0.07) continue;
          const segs = top - f.uMin > 0.55 ? 3 : 2;
          const rr = [];
          for (let j = 0; j <= segs; j++) {
            const u = lerp(f.uMin, top, j / segs);
            const p = point(f, clamp((a / f.half(u) + 1) / 2, 0, 1), u);
            const v = u * sl;
            rr.push([
              [p[0] + f.t[0] * r, p[1] - 0.005, p[2] + f.t[1] * r, a - 0.06, v],
              [p[0], p[1] + r * 1.05, p[2], a, v],
              [p[0] - f.t[0] * r, p[1] - 0.005, p[2] - f.t[1] * r, a + 0.06, v],
            ]);
          }
          F.grid(tileMat, rr, rc, D, true);
        }
      }
      if ((caps & f.bit) && f.uMin === 0) {
        const r = 0.08, cc = scaleColor(ridgeColor, 1.15);
        for (let k = first; k <= last; k++) {
          const a = k * RIB + RIB_PHASE;
          const p = point(f, clamp((a / h0 + 1) / 2, 0, 1), 0);
          const cx = p[0] + f.n[0] * 0.025, cz = p[2] + f.n[1] * 0.025, cy = p[1] + 0.012;
          const ring = [];
          for (let m = 0; m < 5; m++) {
            const phi = (m / 5) * Math.PI * 2 + Math.PI / 2;
            ring.push([cx + f.t[0] * Math.cos(phi) * r, cy + Math.sin(phi) * r, cz + f.t[1] * Math.cos(phi) * r]);
          }
          for (let m = 1; m < 4; m++) F.tri(ridgeMat, ring[0], ring[m], ring[m + 1], cc, D);
        }
      }
      if ((raft & f.bit) && f.uMin === 0) {
        const spacing = o.raftSpacing ?? 0.52;
        const n2 = Math.floor((h0 * 2 - 0.36) / spacing);
        const run = f.Rn - f.rn;
        const uR = clamp((o.raftLen ?? 1.0) / run, 0.05, 0.6);
        for (let k = 0; k <= n2; k++) {
          const a = (k - n2 / 2) * spacing;
          const top = Math.min(uR, reach(f, Math.abs(a) + 0.06));
          if (top < 0.05) continue;
          const p0 = point(f, clamp((a / f.half(0.012) + 1) / 2, 0, 1), 0.012);
          const p1 = point(f, clamp((a / f.half(top) + 1) / 2, 0, 1), top);
          F.beam(o.raftMat || wood, [p0[0], p0[1] - thick - 0.045, p0[2]], [p1[0], p1[1] - thick - 0.045, p1[2]], o.raftW ?? 0.085, o.raftH ?? 0.1, o.raftColor ?? woodDim, { fine: true, cast: false, faces: 'open', ends: false });
          // bright end grain at the eave
          const e = 0.05;
          F.quad(o.endMat || mat.plaster, [p0[0] - f.t[0] * e + f.n[0] * 0.006, p0[1] - thick - 0.095, p0[2] - f.t[1] * e + f.n[1] * 0.006], [p0[0] + f.t[0] * e + f.n[0] * 0.006, p0[1] - thick - 0.095, p0[2] + f.t[1] * e + f.n[1] * 0.006], [p0[0] + f.t[0] * e + f.n[0] * 0.006, p0[1] - thick + 0.0, p0[2] + f.t[1] * e + f.n[1] * 0.006], [p0[0] - f.t[0] * e + f.n[0] * 0.006, p0[1] - thick + 0.0, p0[2] - f.t[1] * e + f.n[1] * 0.006], o.endColor ?? 0xe8d8b8, D);
        }
      }
    }

    // ---- apex ornament where the hips meet at a point ----
    if ((type === 'pyramid' || (type === 'hip' && ridgeLen <= 0.3)) && o.noRidge !== true && o.finial !== 'none') {
      F.lathe(ridgeMat, 0, y + rise - 0.06, 0, [[0.34 * s0, 0], [0.22 * s0, 0.14 * s0], [0.12 * s0, 0.2 * s0], [0.24 * s0, 0.36 * s0], [0.16 * s0, 0.52 * s0], [0.001, 0.72 * s0]], 8, ridgeColor);
    }
    // ---- main ridge ----
    if (ridgeLen > 0.3 && o.noRidge !== true) {
      const n = 6;
      const secs = [];
      for (let i = 0; i <= n; i++) {
        const k = (i / n) * 2 - 1, x = (ridgeLen / 2 + 0.04) * k;
        const yy = y + rise - 0.03 + Math.pow(Math.abs(k), 5) * 0.26 * s0;
        const hw = 0.19 * s0, hh = 0.3 * s0;
        secs.push([[x, yy - 0.04, hw], [x, yy + hh, hw * 0.72], [x, yy + hh + 0.12 * s0, 0], [x, yy + hh, -hw * 0.72], [x, yy - 0.04, -hw]]);
      }
      const rows = [];
      for (let j = 0; j < 5; j++) rows.push(secs.map((s, i) => [s[j][0], s[j][1], s[j][2], i * ridgeLen / n, j * 0.25]));
      // sides and cap as separate strips so the moulding keeps crisp edges
      for (let j = 0; j < 4; j++) F.grid(ridgeMat, [rows[j], rows[j + 1]], ridgeColor);
      // a paler plaster band along the flank
      for (const sgn of [1, -1]) {
        for (let i = 0; i < n; i++) {
          const a = secs[i], b = secs[i + 1];
          const zz = 0.205 * s0 * sgn;
          const q = [[a[0][0], a[0][1] + 0.12 * s0, zz * 0.95], [b[0][0], b[0][1] + 0.12 * s0, zz * 0.95], [b[0][0], b[0][1] + 0.2 * s0, zz * 0.92], [a[0][0], a[0][1] + 0.2 * s0, zz * 0.92]];
          if (sgn > 0) F.quad(mat.plaster, q[0], q[1], q[2], q[3], 0xcfc8ba, S); else F.quad(mat.plaster, q[1], q[0], q[3], q[2], 0xcfc8ba, S);
        }
      }
      for (const dir of [1, -1]) {
        const ex = dir * (ridgeLen / 2 + 0.08), ey = secs[dir > 0 ? n : 0][0][1];
        F.box(ridgeMat, ex, ey, 0, 0.14 * s0, 0.36 * s0, 0.42 * s0, ridgeColor);
        if (o.finial === 'shachi') shachi(F, ex - dir * 0.15 * s0, ey + 0.34 * s0, 0, dir, 0.9 * s0, o.finialMat || mat.gold);
        else if (o.finial !== 'none') oni(F, ex + dir * 0.06 * s0, ey + 0.04, 0, (dir * Math.PI) / 2, 0.95 * s0, ridgeColor, ridgeMat);
      }
    }
    // ---- hip ridges ----
    if (type !== 'gable' && !o.noHips) {
      for (const f of faces) {
        if (f.n[1] === 0) continue;
        for (const s of [0, 1]) {
          const uTop = type === 'irimoya' ? gk : 1;
          const pts = [];
          for (let j = 0; j <= 3; j++) {
            const u = lerp(uTop, 0, j / 3);
            const p = point(f, s, u);
            pts.push([p[0], p[1] + 0.07 * s0, p[2]]);
          }
          const a = pts[pts.length - 2], b = pts[pts.length - 1];
          pts.push([b[0] + (b[0] - a[0]) * 0.42, b[1] + 0.13 * s0, b[2] + (b[2] - a[2]) * 0.42]);
          F.tube(ridgeMat, pts, 0.11 * s0, 0.13 * s0, 4, ridgeColor, { phase: Math.PI / 4 });
          if (o.finial !== 'none') {
            const tip = pts[pts.length - 2];
            const yaw = Math.atan2(tip[0] - a[0], tip[2] - a[2]);
            oni(F, tip[0], tip[1] - 0.06, tip[2], yaw, 0.46 * s0, ridgeColor, ridgeMat);
          }
        }
      }
    }
    // ---- verge ridges and barge boards ----
    if (type === 'gable' || type === 'irimoya') {
      for (const f of faces) {
        if (f.n[1] === 0) continue;
        for (const s of [0.018, 0.982]) {
          const pts = [];
          for (let j = 0; j <= 3; j++) {
            const p = point(f, s, lerp(1, gk, j / 3));
            pts.push([p[0], p[1] + 0.06 * s0, p[2]]);
          }
          F.tube(ridgeMat, pts, 0.11 * s0, 0.12 * s0, 4, ridgeColor, { phase: Math.PI / 4, cast: false });
          F.tube(o.hafuMat || wood, pts.map((p) => [p[0], p[1] - 0.06 * s0 - thick - 0.13 * s0, p[2]]), 0.055, 0.15 * s0, 4, o.hafuColor ?? woodDim, { phase: Math.PI / 4, cast: false });
        }
      }
      // ---- gable walls ----
      const gx = type === 'gable' ? w / 2 - clamp(w * 0.055, 0.25, 0.7) : ridgeLen / 2 - clamp(w * 0.04, 0.18, 0.5);
      const pts = [], n = 4;
      for (let j = 0; j <= n; j++) {
        const u = lerp(gk, 1, j / n);
        pts.push([(d / 2) * (1 - u) * (type === 'gable' ? 0.93 : 0.96), y + profile(u) - thick * 0.6]);
      }
      const base = y + (type === 'gable' ? -thick : profile(gk) - thick);
      pts[0][1] = base;
      const gm = o.gableMat || mat.plaster, gc = o.gableColor ?? 0xe6dccb;
      for (const dir of [1, -1]) {
        for (let j = 0; j < n; j++) {
          const [z0, y0] = pts[j], [z1, y1] = pts[j + 1];
          if (dir > 0) F.quad(gm, [gx, y0, z0], [gx, y0, -z0], [gx, y1, -z1], [gx, y1, z1], gc);
          else F.quad(gm, [-gx, y0, -z0], [-gx, y0, z0], [-gx, y1, z1], [-gx, y1, -z1], gc);
        }
        const ex = dir * (gx + 0.05), apex = y + rise - thick - 0.05;
        F.beam(wood, [ex, base + 0.08, -pts[0][0]], [ex, base + 0.08, pts[0][0]], 0.1, 0.16, woodDim);
        F.beam(wood, [ex, base, 0], [ex, apex, 0], 0.13, 0.13, woodDim);
        const mid = lerp(base, apex, 0.45), mz = pts[0][0] * 0.52;
        F.beam(wood, [ex, mid, -mz], [ex, mid, mz], 0.1, 0.12, woodDim, S);
        // gegyo pendant
        const G = F.sub(dir * (gx + 0.22), apex - 0.02, 0, (dir * Math.PI) / 2);
        const k = 0.6 * s0;
        const gp = [[0, 0], [0.28, -0.12], [0.18, -0.34], [0.06, -0.3], [0, -0.55], [-0.06, -0.3], [-0.18, -0.34], [-0.28, -0.12]].map(([a, b]) => [a * k, b * k]);
        for (let i = 1; i + 1 < gp.length; i++) G.tri(o.gegyoMat || wood, [gp[0][0], gp[0][1], 0], [gp[i + 1][0], gp[i + 1][1], 0], [gp[i][0], gp[i][1], 0], o.gegyoColor ?? woodDim, S);
      }
    }
    return { ridgeY: y + rise, lift, thick, ridgeLen };
  }

  /**
   * A lean-to eave (hisashi): wall at local z = 0 of frame G, eave line at z = depth. Width w, eave height y, rise toward the wall.
   */
  function lean(G, o) {
    const w = o.w, depth = o.depth, y = o.y, rise = o.rise ?? depth * 0.4, lift = o.lift ?? 0.1, thick = o.thick ?? 0.09;
    const tileMat = o.tileMat || mat.roofTile, tile = o.tileColor ?? 0xffffff;
    const wood = o.woodMat || mat.woodDark, woodColor = o.woodColor ?? 0xffffff;
    const hw = w / 2;
    const ns = o.ns ?? clamp(Math.ceil(w / 2.2), 3, 7), nu = 2;
    const sl = Math.hypot(depth, rise);
    const point = (a, u) => {
      // a in -1..1 across, u 0 at the eave, 1 at the wall
      const x = a * hw, z = depth * (1 - u);
      const yy = y + rise * (0.6 * u + 0.4 * u * u) + lift * Math.pow(Math.abs(a), 5) * (1 - u) * (1 - u);
      return [x, yy, z];
    };
    const rows = [];
    for (let j = 0; j <= nu; j++) {
      const row = [];
      for (let i = 0; i <= ns; i++) {
        const k = i / ns, a = lerp(k, 0.5 - 0.5 * Math.cos(Math.PI * k), 0.6) * 2 - 1;
        const p = point(a, j / nu);
        row.push([p[0], p[1], p[2], a * hw, (j / nu) * sl]);
      }
      rows.push(row);
    }
    G.grid(tileMat, rows, tile);
    const low = rows.map((r) => r.map((p) => [p[0], p[1] - thick, p[2], p[3], p[4]]));
    G.grid(wood, low, scaleColor(woodColor, 0.85), N, true);
    G.grid(wood, [low[0], rows[0]], woodColor);
    for (const i of [0, ns]) {
      const top = rows.map((r) => r[i]), bot = low.map((r) => r[i]);
      G.grid(wood, [bot, top], woodColor, N, i === 0);
    }
    const first = Math.ceil((-hw + 0.09 - RIB_PHASE) / RIB), last = Math.floor((hw - 0.09 - RIB_PHASE) / RIB);
    if (o.ribs) {
      const r = 0.062, rc = scaleColor(tile, 0.96);
      for (let k = first; k <= last; k++) {
        const a = (k * RIB + RIB_PHASE) / hw;
        const rr = [];
        for (let j = 0; j <= 2; j++) {
          const p = point(a, j / 2), v = (j / 2) * sl, x = a * hw;
          rr.push([[p[0] + r, p[1] - 0.005, p[2], x - 0.06, v], [p[0] + r * 0.5, p[1] + r * 0.95, p[2], x, v], [p[0] - r * 0.5, p[1] + r * 0.95, p[2], x, v], [p[0] - r, p[1] - 0.005, p[2], x + 0.06, v]]);
        }
        G.grid(tileMat, rr, rc, D, true);
      }
    }
    if (o.caps) {
      const r = 0.078, cc = o.ridgeColor ?? 0x8a919c;
      for (let k = first; k <= last; k++) {
        const x = k * RIB + RIB_PHASE, p = point(x / hw, 0);
        const ring = [];
        for (let m = 0; m < 5; m++) { const phi = (m / 5) * Math.PI * 2 + Math.PI / 2; ring.push([x + Math.cos(phi) * r, p[1] + 0.012 + Math.sin(phi) * r, p[2] + 0.02]); }
        for (let m = 1; m < 4; m++) G.tri(mat.roofRidge, ring[0], ring[m], ring[m + 1], cc, D);
      }
    }
    if (o.raft) {
      const n = Math.floor((w - 0.36) / 0.5);
      for (let k = 0; k <= n; k++) {
        const x = (k - n / 2) * 0.5;
        const p0 = point(x / hw, 0.02), p1 = point(x / hw, 0.92);
        G.beam(wood, [x, p0[1] - thick - 0.04, p0[2]], [x, p1[1] - thick - 0.04, p1[2]], 0.075, 0.09, woodColor, { fine: true, cast: false, faces: 'open', ends: false });
        G.quad(mat.plaster, [x - 0.042, p0[1] - thick - 0.088, p0[2] + 0.004], [x + 0.042, p0[1] - thick - 0.088, p0[2] + 0.004], [x + 0.042, p0[1] - thick + 0.004, p0[2] + 0.004], [x - 0.042, p0[1] - thick + 0.004, p0[2] + 0.004], 0xe6d6b4, D);
      }
    }
    // flashing moulding where the eave meets the wall
    G.box(mat.roofRidge, 0, y + rise - 0.02, 0.04, w, 0.14, 0.12, o.ridgeColor ?? 0xffffff);
    return { wallY: y + rise, eaveZ: depth };
  }

  return { roof, lean, oni, shachi };
}
