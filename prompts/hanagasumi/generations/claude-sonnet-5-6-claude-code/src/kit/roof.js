// Curved Japanese roofs. Local space: centred on the footprint, eaves at y = 0, x = along the ridge, +z = front.
import * as THREE from 'three';
import { Builder, tube, ensure } from './geo.js';

const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const lerp = (a, b, t) => a + (b - a) * t;

export function createRoof(mat) {
  /**
   * kit.roof.make(opts) -> { parts:[{geo, mat, fine?}], ridgeY, eaveY:0 }
   * type: 'irimoya' (hip-and-gable) | 'gable' | 'hip' | 'pyramid' | 'skirt' (eave ring round an upper storey) | 'poly' (n-sided)
   * w, d       outer eave size in metres (include the overhang)
   * rise       eave to ridge height (default from size)
   * inner      [iw, id] top opening for 'skirt'
   * sides, radius, innerRadius   for 'poly' (also gives a pagoda tier when innerRadius > 0)
   * lift       corner upsweep in metres; curve 0..1 concavity; thickness eave depth
   * detail     0 plain surfaces, 1 ridges, 2 ridges + tile ribs + rafters (ribs/rafters are 'fine', culled far away)
   * ornament   'oni' | 'shachi' (castle) | 'none'
   * mats       {tile, ridge, wood, plaster, gold}
   */
  function make(o = {}) {
    let { type = 'irimoya', w = 10, d = 8, rise, lift, curve = 0.5, thickness, detail = 2, inner = null,
      sides = 4, radius = 5, innerRadius = 0, ornament = 'oni', gableAt = 0.48, ribSpacing = 0.44, mats = {} } = o;
    const M = {
      tile: mats.tile || mat.roofTile, ridge: mats.ridge || mat.roofRidge, wood: mats.wood || mat.woodDark,
      plaster: mats.plaster || mat.plaster, gold: mats.gold || mat.gold,
    };
    // hip-like roofs want the long side along x
    let turned = false;
    if ((type === 'hip' || type === 'irimoya') && d > w) { [w, d] = [d, w]; turned = true; }
    const size = type === 'poly' ? radius * 1.6 : Math.min(w, d);
    rise ??= size * (type === 'skirt' ? 0.16 : 0.34);
    lift ??= clamp(size * 0.055, 0.12, 0.95);
    thickness ??= clamp(size * 0.022, 0.1, 0.34);
    const s0 = clamp(size / 8.5, 0.65, 1.9);
    const profile = (u) => rise * ((1 - curve) * u + curve * Math.pow(u, 2.4));

    const tile = new Builder(), under = new Builder(), edge = new Builder(), ribs = new Builder(), rafters = new Builder(), caps = new Builder(), plaster = new Builder();
    const ridgeGeos = [], goldGeos = [], woodGeos = [];

    // ---- faces ----
    const faces = [];
    const rectFace = (nx, nz, Rn, rn, half, uMin, uMax, corner) => faces.push({ n: [nx, nz], t: [nz, -nx], Rn, rn, half, uMin, uMax, corner });
    let ridgeLen = 0, gk = 0;
    if (type === 'poly') {
      const k = Math.cos(Math.PI / sides), s = Math.sin(Math.PI / sides);
      for (let i = 0; i < sides; i++) {
        const a = (i / sides) * Math.PI * 2;
        rectFace(Math.sin(a), Math.cos(a), radius * k, innerRadius * k, (u) => lerp(radius, innerRadius, u) * s, 0, 1, true);
      }
    } else if (type === 'gable') {
      for (const z of [1, -1]) rectFace(0, z, d / 2, 0, () => w / 2, 0, 1, true);
      ridgeLen = w;
    } else if (type === 'irimoya') {
      gk = gableAt;
      const run = d / 2;
      for (const z of [1, -1]) rectFace(0, z, d / 2, 0, (u) => w / 2 - Math.min(u, gk) * run, 0, 1, true);
      for (const x of [1, -1]) rectFace(x, 0, w / 2, w / 2 - run, (u) => (d / 2) * (1 - u), 0, gk, true);
      ridgeLen = w - 2 * gk * run;
    } else {
      const [iw, id] = type === 'skirt' ? inner || [w * 0.6, d * 0.6] : type === 'hip' ? [Math.max(0, w - d), 0] : [0, 0];
      for (const z of [1, -1]) rectFace(0, z, d / 2, id / 2, (u) => lerp(w / 2, iw / 2, u), 0, 1, true);
      for (const x of [1, -1]) rectFace(x, 0, w / 2, iw / 2, (u) => lerp(d / 2, id / 2, u), 0, 1, true);
      ridgeLen = type === 'hip' ? iw : 0;
    }

    const flare = lift * 0.55;
    /** point of face f at s in [0,1] across and u in [0,1] up the slope */
    const point = (f, s, u) => {
      const a = s * 2 - 1, h = f.half(u);
      const run = lerp(f.Rn, f.rn, u);
      let x = f.n[0] * run + f.t[0] * a * h;
      let z = f.n[1] * run + f.t[1] * a * h;
      let y = profile(u);
      if (f.corner) {
        const c = Math.pow(Math.abs(a), 4) * (1 - u) * (1 - u);
        y += lift * c;
        const out = flare * Math.pow(Math.abs(a), 6) * (1 - u) * (1 - u);
        x += (f.n[0] + f.t[0] * Math.sign(a)) * out * 0.7;
        z += (f.n[1] + f.t[1] * Math.sign(a)) * out * 0.7;
      }
      return [x, y, z];
    };
    const slopeLength = (f) => Math.hypot(f.Rn - f.rn, rise) || 1;
    /** largest u at which offset a (metres across) still lies on the face */
    const reach = (f, a) => {
      if (f.half(f.uMax) >= a) return f.uMax;
      let lo = f.uMin, hi = f.uMax;
      for (let i = 0; i < 12; i++) { const m = (lo + hi) / 2; if (f.half(m) >= a) lo = m; else hi = m; }
      return lo;
    };

    for (const f of faces) {
      const h0 = f.half(f.uMin);
      const ns = clamp(Math.ceil((h0 * 2) / (detail ? 1.1 : 2.4)), 4, 26);
      const nu = detail ? 7 : 3;
      const us = [];
      for (let j = 0; j <= nu; j++) us.push(lerp(f.uMin, f.uMax, j / nu));
      if (gk && f.uMax > gk) { us.push(gk); us.sort((a, b) => a - b); }
      const sl = slopeLength(f);
      const rows = us.map((u) => {
        const row = [];
        for (let i = 0; i <= ns; i++) {
          const k = i / ns, s = lerp(k, 0.5 - 0.5 * Math.cos(Math.PI * k), 0.55);
          const p = point(f, s, u);
          row.push([p[0], p[1], p[2], (s * 2 - 1) * f.half(u), u * sl]);
        }
        return row;
      });
      tile.grid(rows);
      const low = rows.map((r) => r.map((p) => [p[0], p[1] - thickness, p[2], p[3], p[4]]));
      under.grid(low, true);
      edge.grid([low[0], rows[0]]);
      // verge of a gable roof: close the sides
      if (type === 'gable' || (type === 'irimoya' && f.n[1] !== 0)) {
        const from = type === 'gable' ? 0 : us.indexOf(gk);
        for (const i of [0, ns]) {
          const top = rows.slice(from).map((r) => r[i]), bot = low.slice(from).map((r) => r[i]);
          const map = (p, k) => [p[0], p[1], p[2], k * 0.5, p[1]];
          edge.grid([bot.map(map), top.map(map)], i === 0);
        }
      }

      if (detail >= 2) {
        // cover-tile ribs running up the slope, with round end tiles at the eave
        const count = Math.floor((h0 * 2 - 0.3) / ribSpacing);
        const r = 0.072;
        for (let k = 0; k <= count; k++) {
          const a = (k - count / 2) * ribSpacing;
          const top = reach(f, Math.abs(a) + 0.08);
          if (top - f.uMin < 0.07) continue;
          const rows2 = [];
          const segs = top - f.uMin > 0.5 ? 6 : 3;
          for (let j = 0; j <= segs; j++) {
            const u = lerp(f.uMin, top, j / segs);
            const p = point(f, clamp((a / f.half(u) + 1) / 2, 0, 1), u);
            const row = [];
            for (let m = 0; m <= 3; m++) {
              const phi = (m / 3) * Math.PI;
              row.push([p[0] + f.t[0] * Math.cos(phi) * r, p[1] + 0.012 + Math.sin(phi) * r * 0.95, p[2] + f.t[1] * Math.cos(phi) * r, a + m * 0.07, u * sl]);
            }
            rows2.push(row);
          }
          ribs.grid(rows2, true);
          if (f.uMin === 0) {
            const p = point(f, clamp((a / h0 + 1) / 2, 0, 1), 0);
            const cx = p[0] + f.n[0] * 0.02, cz = p[2] + f.n[1] * 0.02, cy = p[1] + 0.02;
            const c = caps.vert(cx, cy, cz, 0, 0);
            const ring = [];
            for (let m = 0; m < 7; m++) {
              const phi = (m / 7) * Math.PI * 2;
              ring.push(caps.vert(cx + f.t[0] * Math.cos(phi) * r * 1.18, cy + Math.sin(phi) * r * 1.18, cz + f.t[1] * Math.cos(phi) * r * 1.18, Math.cos(phi) * r, Math.sin(phi) * r));
            }
            for (let m = 0; m < 7; m++) caps.tri(c, ring[m], ring[(m + 1) % 7]);
          }
        }
        // rafters under the eave
        if (f.uMin === 0) {
          const n2 = Math.floor((h0 * 2 - 0.4) / 0.46);
          for (let k = 0; k <= n2; k++) {
            const a = (k - n2 / 2) * 0.46;
            const top = Math.min(0.34, reach(f, Math.abs(a) + 0.06));
            if (top < 0.06) continue;
            const pts = [0.012, top / 2, top].map((u) => point(f, clamp((a / f.half(u) + 1) / 2, 0, 1), u));
            const hw = 0.045, hh = 0.1;
            for (const [ox, oy, ox2, oy2, flip] of [[-hw, -hh, hw, -hh, false], [hw, -hh, hw, 0, false], [-hw, 0, -hw, -hh, false]]) {
              rafters.grid([
                pts.map((p, i) => [p[0] + f.t[0] * ox, p[1] - thickness + oy, p[2] + f.t[1] * ox, i * 0.5, 0]),
                pts.map((p, i) => [p[0] + f.t[0] * ox2, p[1] - thickness + oy2, p[2] + f.t[1] * ox2, i * 0.5, 0.1]),
              ], flip);
            }
            const p = pts[0];
            const q = [[-hw, -hh], [hw, -hh], [hw, 0], [-hw, 0]].map(([ox, oy]) => rafters.vert(p[0] + f.t[0] * ox, p[1] - thickness + oy, p[2] + f.t[1] * ox, ox, oy));
            rafters.quad(q[0], q[1], q[2], q[3]);
          }
        }
      }
    }

    // ---- ridges ----
    const onigawara = (x, y, z, yaw, k) => {
      const s = new THREE.Shape();
      s.moveTo(-0.34, 0); s.lineTo(0.34, 0); s.quadraticCurveTo(0.46, 0.12, 0.3, 0.2);
      s.quadraticCurveTo(0.34, 0.48, 0.12, 0.56); s.quadraticCurveTo(0.05, 0.7, 0, 0.72);
      s.quadraticCurveTo(-0.05, 0.7, -0.12, 0.56); s.quadraticCurveTo(-0.34, 0.48, -0.3, 0.2);
      s.quadraticCurveTo(-0.46, 0.12, -0.34, 0);
      const g = new THREE.ExtrudeGeometry(s, { depth: 0.16, bevelEnabled: false, curveSegments: 3 });
      g.translate(0, 0, -0.08);
      g.scale(k, k, k);
      g.rotateY(yaw);
      g.translate(x, y, z);
      return ensure(g);
    };
    if (detail >= 1) {
      if (ridgeLen > 0.3) {
        const pts = [], cap = [];
        for (let i = 0; i <= 10; i++) {
          const k = i / 5 - 1, x = (ridgeLen / 2) * k;
          const y = rise + 0.07 * s0 + Math.pow(Math.abs(k), 6) * 0.22 * s0;
          pts.push([x, y, 0]); cap.push([x, y + 0.2 * s0, 0]);
        }
        ridgeGeos.push(tube(pts, 0.17 * s0, 0.22 * s0, 6));
        ridgeGeos.push(tube(cap, 0.1 * s0, 0.09 * s0, 6));
        for (const dir of [1, -1]) {
          const ex = dir * (ridgeLen / 2 + 0.06), ey = rise + 0.1 * s0;
          if (ornament === 'oni') ridgeGeos.push(onigawara(ex, ey, 0, (dir * Math.PI) / 2, 0.95 * s0));
          if (ornament === 'shachi') {
            const tail = [];
            for (let i = 0; i <= 8; i++) {
              const k = i / 8;
              tail.push([ex - dir * (0.55 * Math.sin(k * 2.2)) * s0, ey + 0.2 * s0 + k * 1.35 * s0, 0]);
            }
            goldGeos.push(tube(tail, (k) => (0.24 - 0.17 * k) * s0, (k) => (0.3 - 0.2 * k) * s0, 7));
            const tip = tail[8];
            for (const side of [1, -1]) goldGeos.push(tube([tip, [tip[0] + dir * 0.18 * s0, tip[1] + 0.32 * s0, side * 0.22 * s0]], (k) => 0.09 * s0 * (1 - k) + 0.01, 0.03 * s0, 5));
          }
        }
      }
      // hip ridges down the corners
      if (type !== 'gable') {
        for (const f of faces) {
          const uTop = type === 'irimoya' ? gk : 1;
          const pts = [];
          for (let j = 0; j <= 8; j++) {
            const u = lerp(uTop, 0, j / 8);
            const p = point(f, 1, u);
            pts.push([p[0], p[1] + 0.07 * s0, p[2]]);
          }
          const a = pts[pts.length - 2], b = pts[pts.length - 1];
          pts.push([b[0] + (b[0] - a[0]) * 0.45, b[1] + 0.12 * s0, b[2] + (b[2] - a[2]) * 0.45]);
          ridgeGeos.push(tube(pts, 0.1 * s0, 0.12 * s0, 5));
          if (ornament !== 'none') {
            const tip = pts[pts.length - 2];
            const yaw = Math.atan2(tip[0] - a[0], tip[2] - a[2]);
            ridgeGeos.push(onigawara(tip[0], tip[1] - 0.04, tip[2], yaw, 0.52 * s0));
          }
        }
      }
      // gable verges
      if (type === 'gable' || type === 'irimoya') {
        for (const f of faces) {
          if (f.n[1] === 0) continue;
          for (const s of [0.015, 0.985]) {
            const pts = [];
            for (let j = 0; j <= 7; j++) {
              const p = point(f, s, lerp(1, gk, j / 7));
              pts.push([p[0], p[1] + 0.07 * s0, p[2]]);
            }
            ridgeGeos.push(tube(pts, 0.1 * s0, 0.11 * s0, 5));
            woodGeos.push(tube(pts.map((p) => [p[0], p[1] - 0.07 * s0 - thickness - 0.11 * s0, p[2]]), 0.06, 0.15 * s0, 4));
          }
        }
      }
    }

    // ---- gable walls ----
    if (type === 'gable' || type === 'irimoya') {
      const gx = type === 'gable' ? w / 2 - clamp(w * 0.055, 0.25, 0.7) : ridgeLen / 2 - clamp(w * 0.04, 0.2, 0.5);
      const pts = [];
      const n = 7;
      for (let j = 0; j <= n; j++) {
        const u = lerp(gk, 1, j / n);
        pts.push([(d / 2) * (1 - u) * (type === 'gable' ? 0.93 : 0.96), profile(u) - thickness * 0.6]);
      }
      const base = type === 'gable' ? -thickness : profile(gk) - thickness;
      pts[0][1] = base;
      for (const dir of [1, -1]) {
        for (let j = 0; j < n; j++) {
          const [z0, y0] = pts[j], [z1, y1] = pts[j + 1];
          const a = plaster.vert(dir * gx, y0, dir * z0, -z0, y0), b = plaster.vert(dir * gx, y0, -dir * z0, z0, y0);
          const c = plaster.vert(dir * gx, y1, -dir * z1, z1, y1), e = plaster.vert(dir * gx, y1, dir * z1, -z1, y1);
          plaster.quad(a, b, c, e);
        }
        const ex = dir * (gx + 0.04);
        woodGeos.push(tube([[ex, base + 0.08, -pts[0][0]], [ex, base + 0.08, pts[0][0]]], 0.07, 0.09, 4));
        woodGeos.push(tube([[ex, base, 0], [ex, rise - thickness, 0]], 0.07, 0.07, 4));
        const mid = lerp(base, rise, 0.45), mz = pts[0][0] * 0.5;
        woodGeos.push(tube([[ex, mid, -mz], [ex, mid, mz]], 0.05, 0.07, 4));
        // gegyo pendant under the apex
        const g = onigawara(0, 0, 0, Math.PI / 2, 0.55 * s0);
        g.rotateX(Math.PI);
        g.translate(dir * (gx + 0.2), rise - thickness - 0.08, 0);
        woodGeos.push(g);
      }
    }

    const parts = [];
    const push = (geo, m, fine) => parts.push({ geo, mat: m, fine });
    const built = (b, m, fine) => { if (!b.empty) push(b.build(), m, fine); };
    built(tile, M.tile);
    built(under, M.wood);
    built(edge, M.wood);
    built(ribs, M.tile, true);
    built(caps, M.ridge, true);
    built(rafters, M.wood, true);
    built(plaster, M.plaster);
    for (const g of ridgeGeos) push(g, M.ridge);
    for (const g of goldGeos) push(g, M.gold);
    for (const g of woodGeos) push(g, M.wood);
    if (turned) for (const p of parts) p.geo.rotateY(Math.PI / 2);
    return { parts, ridgeY: rise, eaveY: 0, lift };
  }

  return { make };
}
