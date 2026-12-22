// Thick thatched roofs (gassho gables or hip-and-gable), with ridge bundle, crossed logs, rafters and a ragged straw fringe.
import { CB, WOOD } from './lib.js';
import { noise2, fbm2, clamp, mix } from '../../kit/noise.js';

/**
 * F sits at eave height; ridge along local x. w, d are outer eave sizes. hip = 0 gives a steep gable,
 * otherwise the fraction of the rise below which the ends are hipped. Returns the profile so walls can fit under it.
 */
export function thatchRoof(lib, F, r, o) {
  const { w, d, rise = d * 0.62, hip = 0, thick = 0.62, tint = [1, 1, 1], moss = 0.6, seed = 1, chigi = true, rafters = true, fringe = true, ridge = true } = o;
  const run = d * 0.42;
  const hz = (u) => (d / 2) * (1 - u) + 0.24 * u + 0.17 * Math.sin(Math.PI * u);
  const hx = (u) => (hip > 0 ? w / 2 - Math.min(u, hip) * run : w / 2);
  const yOf = (u) => rise * u;
  const ny = (x, z) => fbm2(x * 0.8 + seed, z * 0.8, 3) * 0.14 + noise2(x * 3.4, z * 3.4 + seed) * 0.032;
  const lift = hip > 0 ? 0.26 : 0.1;
  const slope = Math.hypot(rise, d / 2);

  const shade = (x, y, z, u, back, k = 1) => {
    const patch = fbm2(x * 0.45 + seed * 3.1, z * 0.45 + y * 0.35, 3);
    const streak = noise2(x * 5.3 + seed, y * 0.7 + z * 0.7);
    const m = clamp((fbm2(x * 0.34 - seed, z * 0.5 + y * 0.3 + seed, 3) - 0.04) * 3.6) * moss * (back ? 1 : 0.3) * (1 - u * 0.75);
    const v = (1 + patch * 0.55 + streak * 0.16) * k * (0.86 + 0.26 * u);
    return [mix(tint[0], 0.5, m) * v, mix(tint[1], 0.98, m) * v, mix(tint[2], 0.42, m) * v];
  };
  const cut = (x, z, k = 1) => { const v = (1.05 + noise2(x * 9 + seed, z * 9) * 0.45) * k; return [tint[0] * 1.45 * v, tint[1] * 1.28 * v, tint[2] * 0.95 * v]; };

  const nu = 11;
  const us = Array.from({ length: nu + 1 }, (_, j) => j / nu);
  if (hip > 0) { us.push(hip); us.sort((a, b) => a - b); }

  const roof = new CB();
  const sides = hip > 0 ? [1, -1] : [];
  const drop = thick * 0.78;

  // long slopes, their undersides and the thick eave lip
  const ns = Math.max(10, Math.round(w / 0.44));
  for (const s of [1, -1]) {
    const outer = us.map((u) => Array.from({ length: ns + 1 }, (_, i) => {
      const a = (i / ns) * 2 - 1, x = a * hx(u), z = s * hz(u);
      const y = yOf(u) + ny(x, z) + lift * Math.pow(Math.abs(a), 6) * (1 - u) ** 2;
      return [x, y, z, x, u * slope, shade(x, y, z, u, s < 0)];
    }));
    roof.grid(outer, s < 0);
    const inner = us.map((u) => Array.from({ length: ns + 1 }, (_, i) => {
      const a = (i / ns) * 2 - 1, x = a * hx(u), z = s * Math.max(0.04, hz(u) - 0.26);
      return [x, yOf(u) - drop + ny(x, s * hz(u)) + lift * Math.pow(Math.abs(a), 6) * (1 - u) ** 2, z, x, u * slope, [0.42 * tint[0], 0.34 * tint[1], 0.3 * tint[2]]];
    }));
    roof.grid(inner, s > 0);
    const lip = [[0, 0.1], [-0.3, 0.11], [-0.72, 0.02], [-0.78, -0.26]].map(([dy, dz], k) => Array.from({ length: ns + 1 }, (_, i) => {
      const a = (i / ns) * 2 - 1, x = a * hx(0), z = s * (hz(0) + (k ? dz : 0));
      const y = ny(x, s * hz(0)) + lift * Math.pow(Math.abs(a), 6) + dy * thick;
      return [x, y, z, x, dy * thick, k === 0 ? shade(x, y, z, 0, s < 0) : k === 3 ? cut(x, z, 0.55) : cut(x, z + k)];
    }));
    roof.grid(lip, s > 0);
  }

  // hipped ends
  if (hip > 0) {
    const low = us.filter((u) => u <= hip + 1e-6);
    const nz = Math.max(8, Math.round(d / 0.44));
    for (const s of sides) {
      const row = (u, dx, dy, colour) => Array.from({ length: nz + 1 }, (_, i) => {
        const a = (i / nz) * 2 - 1, x = s * (hx(u) + dx), z = -s * a * Math.max(0.04, hz(u) + (dx < -0.2 ? dx : 0));
        const y = yOf(u) + ny(s * hx(u), -s * a * hz(u)) + lift * Math.pow(Math.abs(a), 6) * (1 - u) ** 2 + dy;
        return [x, y, z, z, u * slope + dy, colour(x, y, z, u)];
      });
      roof.grid(low.map((u) => row(u, 0, 0, (x, y, z) => shade(x, y, z, u, false))));
      roof.grid(low.map((u) => row(u, -0.26, -drop, () => [0.42 * tint[0], 0.34 * tint[1], 0.3 * tint[2]])), true);
      roof.grid([
        row(0, 0, 0, (x, y, z) => shade(x, y, z, 0, false)),
        row(0, 0.11, -0.3 * thick, (x, y, z) => cut(z, x)),
        row(0, 0.02, -0.72 * thick, (x, y, z) => cut(z, x + 1)),
        row(0, -0.26, -0.78 * thick, (x, y, z) => cut(z, x, 0.55)),
      ], true);
      // ledge under the small upper gable
      roof.grid([row(hip, 0, 0, (x, y, z) => shade(x, y, z, hip, false)), row(hip, -0.55, -0.05, (x, y, z) => shade(x, y, z, hip, false, 0.7))]);
    }
  }

  // cut thatch along the gable verges
  const gx = hip > 0 ? hx(hip) : w / 2;
  const upper = us.filter((u) => u >= hip - 1e-6);
  const line = [...upper.map((u) => [u, 1]), ...upper.slice().reverse().map((u) => [u, -1])];
  for (const s of [1, -1]) {
    const O = [], M = [], I = [];
    let len = 0, prev = null;
    for (const [u, side] of line) {
      const z = side * hz(u), zi = side * Math.max(0.04, hz(u) - 0.26);
      const y = yOf(u) + ny(s * gx, z) + (u < 0.02 ? lift : 0);
      const yi = y - drop;
      if (prev) len += Math.hypot(y - prev[0], z - prev[1]);
      prev = [y, z];
      O.push([s * gx, y, z, len, 0, shade(s * gx, y, z, u, side < 0)]);
      M.push([s * (gx + 0.12), (y + yi) / 2, (z + zi) / 2, len, 0.3, cut(z * 2, y * 2)]);
      I.push([s * (gx - 0.02), yi, zi, len, 0.65, cut(z * 2 + 3, y * 2, 0.6)]);
    }
    roof.grid([O, M, I], s > 0);
  }

  // ridge bundle
  const L = gx + 0.24;
  if (ridge) {
    const section = [[-0.8, -0.55], [-0.6, -0.12], [-0.34, 0.24], [0, 0.4], [0.34, 0.24], [0.6, -0.12], [0.8, -0.55]];
    const nx = Math.max(6, Math.round((L * 2) / 0.5));
    let v = 0;
    const rows = section.map(([z, dy], j) => {
      if (j) v += Math.hypot(z - section[j - 1][0], dy - section[j - 1][1]);
      return Array.from({ length: nx + 1 }, (_, i) => {
        const x = -L + (i / nx) * L * 2;
        const y = rise + dy + ny(x * 1.7, z * 2) * 0.8;
        const k = 0.68 + noise2(x * 2.6, z * 3 + seed) * 0.2;
        return [x, y, z, x, v, [tint[0] * k, tint[1] * k * 0.9, tint[2] * k * 0.82]];
      });
    });
    roof.grid(rows, true);
    for (const s of [1, -1]) {
      const c = roof.vert(s * L, rise - 0.12, 0, 0, 0, cut(1, s, 0.75));
      const ids = section.map(([z, dy]) => roof.vert(s * L, rise + dy, z, z, dy, cut(z * 7, dy * 7, 0.8)));
      for (let j = 0; j + 1 < ids.length; j++) if (s > 0) roof.tri(c, ids[j], ids[j + 1]); else roof.tri(c, ids[j + 1], ids[j]);
    }
  }
  F.add(roof.build(), lib.mat.thatch);

  if (ridge) {
    const { mat, geo } = lib;
    for (const [z, dy] of [[-0.6, -0.065], [0.6, -0.065], [0, 0.42]]) F.rod([-L - 0.16, rise + dy, z], [L + 0.16, rise + dy, z], 0.075, mat.wood, { color: WOOD.old });
    if (!chigi) for (let x = -L + 0.5; x < L - 0.3; x += 1.5) {
      // straw ties that lash the ridge poles down
      for (const s of [1, -1]) F.rod([x, rise - 0.3, s * 0.74], [x, rise + 0.52, 0], 0.055, mat.wood, { color: WOOD.dark });
    }
    if (chigi) {
      const n = Math.max(2, Math.round((L * 2 - 0.8) / 1.35));
      for (let i = 0; i <= n; i++) {
        const x = -L + 0.4 + (i / n) * (L * 2 - 0.8);
        for (const s of [1, -1]) F.rod([x + s * 0.05, rise - 0.44, -s * 0.86], [x + s * 0.05, rise + 0.92, s * 0.34], 0.062, mat.wood, { color: WOOD.dark });
        F.add(geo.box(0.2, 0.16, 0.22), mat.plain, { x, y: rise + 0.44, z: 0, color: [0.3, 0.2, 0.09], fine: true });
      }
    }
  }

  if (rafters) {
    for (const s of [1, -1]) for (let x = -hx(0) + 0.3; x < hx(0) - 0.2; x += 0.62) {
      const zo = hz(0) - 0.34, zi = d / 2 - 1.55;
      const uAt = (z) => clamp(1 - (z + 0.26) / (d / 2));
      F.rod([x, yOf(uAt(zo)) - drop - 0.04, s * zo], [x, yOf(uAt(zi)) - drop - 0.04, s * zi], 0.055, lib.mat.wood, { color: WOOD.old, fine: true, cast: false, sides: 5 });
    }
  }

  if (fringe) {
    const straw = new CB();
    const tuft = (px, py, pz, ax, az, ox, oz, len, col) => {
      // a thin hanging blade: (ax,az) runs along the eave, (ox,oz) points outward
      const hw = 0.022;
      const a = straw.vert(px - ax * hw, py, pz - az * hw, 0, 0, col);
      const b = straw.vert(px + ox * r.float(-0.02, 0.06), py - len, pz + oz * r.float(-0.02, 0.06), 0, 0, col);
      const c = straw.vert(px + ax * hw, py, pz + az * hw, 0, 0, col);
      straw.tri(a, b, c);
    };
    const colour = () => { const k = r.float(0.65, 1.35); return [0.5 * k * tint[0], 0.34 * k * tint[1], 0.13 * k * tint[2]]; };
    for (const s of [1, -1]) for (const [dy, dz, l0, l1, step] of [[-0.66, 0.05, 0.07, 0.2, 0.075], [-0.25, 0.11, 0.05, 0.13, 0.11]]) {
      for (let x = -hx(0); x <= hx(0); x += step) {
        const a = x / hx(0), z = s * (hz(0) + dz + r.float(-0.015, 0.015));
        tuft(x, ny(x, s * hz(0)) + lift * Math.pow(Math.abs(a), 6) + dy * thick + r.float(-0.02, 0.03), z, s, 0, 0, s, r.float(l0, l1), colour());
      }
    }
    for (const s of sides) for (let z = -hz(0); z <= hz(0); z += 0.08) {
      const a = z / hz(0);
      tuft(s * (hx(0) + 0.05), ny(s * hx(0), z) + lift * Math.pow(Math.abs(a), 6) - 0.66 * thick, z, 0, -s, s, 0, r.float(0.07, 0.2), colour());
    }
    F.add(straw.build(), lib.straw, { cast: false, fine: true });
  }

  return { hz, hx, yOf, ny, gx, L, drop, rise, thick };
}
