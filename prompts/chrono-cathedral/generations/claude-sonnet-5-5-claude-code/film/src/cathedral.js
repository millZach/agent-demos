// The cathedral. Gothic proportions, built out of space phenomena: every rib is
// a frozen wake with its photon core, every crocket a shard of stopped light.
import { vec, archProfile, curvePoints, lerpPoints } from './geom.js';
import { blocksTheRose } from './camera.js';

export const C = {
  diamond: [0.50, 0.70, 1.0],
  cyan: [0.04, 0.68, 1.0],
  emerald: [0.03, 0.85, 0.42],
  sapphire: [0.06, 0.18, 1.0],
  violet: [0.46, 0.09, 1.0],
  amber: [1.0, 0.42, 0.03],
  gold: [1.0, 0.68, 0.20],
  magenta: [1.0, 0.07, 0.50],
  crimson: [1.0, 0.07, 0.09],
};

const PI = Math.PI;
const NAVE_Z = Array.from({ length: 11 }, (_, i) => 44 - 22 * i); // 44 .. -176
const GALLERY_Z = [-66, -88, -110, -132, -154, -176];
const inGallery = (z) => z <= -66 && z >= -176;
const OPEN_Z = -88; // the right-hand pier omitted for the way into the gallery

export function buildCathedral(ctx) {
  const { crystal, obsidian, lines, panes, shards, keel, rng } = ctx;

  const strut = (pts, r, color, { sides = 6, core = 1, coreW = 0.3, twist = 0, builder = crystal } = {}) => {
    builder.sweep(pts, r, color, { sides, twist });
    if (core > 0) {
      const rr = typeof r === 'function' ? r(0.5) : r;
      lines.add(pts, Math.max(0.05, rr * coreW), color, core);
    }
  };
  const shard = (anchor, axis, len, rad, color, mode, speed = 3, vel) => {
    const v = vel || axis.clone().normalize().multiplyScalar(speed)
      .add(vec(...rng.unit()).multiplyScalar(speed * 0.45));
    shards.push({ anchor, axis: axis.clone().normalize(), vel: v, len, rad, color, mode, seed: rng() });
  };
  // Pointed arch standing in the x-y plane (across the nave) or y-z (along it).
  const archX = (cx, y, z, half, rise, n = 22) => archProfile(half, rise, n).map(([x, h]) => vec(cx + x, y + h, z));
  const archZ = (x, y, cz, half, rise, n = 20) => archProfile(half, rise, n).map(([dz, h]) => vec(x, y + h, cz + dz));
  // Height of a pointed arch above its springing at horizontal offset dx.
  const archH = (dx, half, rise) => {
    const cx = (rise * rise - half * half) / (2 * half);
    const r = cx + half;
    const o = Math.abs(dx) + cx;
    return Math.sqrt(Math.max(0, r * r - o * o));
  };
  const crockets = (pts, every, outFrom, color, size = 1) => {
    for (let i = 2; i < pts.length - 2; i += every) {
      const p = pts[i];
      const out = p.clone().sub(outFrom(p)).normalize();
      shard(p.clone().addScaledVector(out, 0.7 * size), out, rng.range(1.1, 2.1) * size,
        rng.range(0.14, 0.24) * size, color, 1, rng.range(1.2, 3.6));
    }
  };
  const ringPts = (centre, radius, u, v, n = 48) => curvePoints((t) =>
    centre.clone().addScaledVector(u, Math.cos(t * PI * 2) * radius).addScaledVector(v, Math.sin(t * PI * 2) * radius), n);

  const X = vec(1, 0, 0), Y = vec(0, 1, 0), Z = vec(0, 0, 1);

  /* ---------------------------------------------------------------- piers */
  const pier = (x, z, i) => {
    const side = i % 2 ? C.violet : C.cyan;
    strut(lerpPoints(vec(x, 0, z), vec(x, 40, z), 14), (t) => 1.3 - 0.25 * t, C.diamond, { twist: 0.9, core: 1.2, coreW: 0.2 });
    for (const [dx, dz] of [[-1, -1], [-1, 1], [1, -1], [1, 1]]) {
      strut(lerpPoints(vec(x + dx * 1.7, 0, z + dz * 1.7), vec(x + dx * 1.55, 40, z + dz * 1.55), 12), 0.36, side, { sides: 5, core: 0.75 });
    }
    for (const y of [19, 40]) {
      strut(ringPts(vec(x, y, z), 2.5, X, Z, 16), 0.24, C.diamond, { sides: 4, core: 0.5 });
      for (let k = 0; k < 8; k++) {
        const a = (k / 8) * PI * 2 + 0.4;
        const out = vec(Math.cos(a), 0.7, Math.sin(a)).normalize();
        shard(vec(x, y, z).addScaledVector(out, 3.2), out, rng.range(1.2, 2.2), 0.2, side, 1, 2.2);
      }
    }
    strut(lerpPoints(vec(x, 40, z), vec(x, 63, z), 8), (t) => 0.8 - 0.3 * t, C.diamond, { core: 0.8 });
    crystal.gem(vec(x, 71, z), Y, 17, 0.9, C.diamond, { belly: 0.2 });
    for (let k = 0; k < 7; k++) {
      const a = rng() * PI * 2;
      const out = vec(Math.cos(a), rng.range(0.8, 2.4), Math.sin(a)).normalize();
      crystal.gem(vec(x, 0.4, z).addScaledVector(out, rng.range(2.2, 3.4)), out, rng.range(2.5, 5.5), rng.range(0.3, 0.6), rng() < 0.5 ? side : C.sapphire);
    }
  };

  /* ----------------------------------------------------------------- nave */
  const archColors = [C.cyan, C.diamond, C.emerald, C.diamond, C.sapphire, C.violet];
  NAVE_Z.forEach((z, i) => {
    for (const x of [-20, 20]) if (!(x === 20 && z === OPEN_Z)) pier(x, z, i);
    const col = archColors[i % archColors.length];
    const outer = archX(0, 40, z, 20, 31, 26);
    strut(outer, 0.72, col, { core: 1.25, coreW: 0.26 });
    strut(archX(0, 39.6, z + 0.5, 18.4, 29, 24), 0.28, C.diamond, { sides: 4, core: 0.5 });
    strut(archX(0, 40.2, z - 0.5, 21.2, 33.4, 24), 0.2, col, { sides: 4, core: 0.5 });
    crockets(outer, 3, () => vec(0, 44, z), col);
    // cusps hanging inside the arch
    const cusp = archX(0, 39.6, z, 18.4, 29, 12);
    for (let k = 3; k < cusp.length - 3; k += 2) {
      const inward = vec(0, 50, z).sub(cusp[k]).normalize();
      crystal.gem(cusp[k].clone().addScaledVector(inward, 1.0), inward, 2.1, 0.22, C.diamond, { sides: 4 });
    }
    crystal.gem(vec(0, 71.4, z), Y, 5.5, 1.1, C.gold, { sides: 8, belly: 0.5 });
  });

  for (let i = 0; i < NAVE_Z.length - 1; i++) {
    const z = NAVE_Z[i];
    const zm = z - 11;
    // quadripartite vault: curved plasma trails crossing at the ridge
    for (const dir of [-1, 1]) {
      const rib = curvePoints((u) => vec(
        dir * (-20 + 40 * u) + Math.sin(u * PI * 2) * 0.7 * dir,
        40 + archH(-20 + 40 * u, 20, 31),
        z - 22 * u), 30);
      strut(rib, 0.36, dir > 0 ? C.emerald : C.violet, { sides: 5, core: 1 });
    }
    for (const s of [-1, 1]) {
      const tier = curvePoints((u) => vec(s * 20 * (1 - u), 40 + archH(20 * (1 - u), 20, 31), z - 11 * u), 18);
      strut(tier, 0.2, C.diamond, { sides: 4, core: 0.55 });
      const tier2 = curvePoints((u) => vec(s * 20 * (1 - u), 40 + archH(20 * (1 - u), 20, 31), z - 22 + 11 * u), 18);
      strut(tier2, 0.2, C.sapphire, { sides: 4, core: 0.55 });
    }
    crystal.gem(vec(0, 71.4, zm), Y, 3.4, 0.7, C.cyan, { sides: 8, belly: 0.5 });

    for (const s of [-1, 1]) {
      const x = s * 20;
      const tone = (i + (s > 0 ? 1 : 0)) % 2 ? C.emerald : C.cyan;
      const grand = s > 0 && (z === OPEN_Z || z - 22 === OPEN_Z);
      // arcade
      if (!grand) {
        const arcade = archZ(x, 19, zm, 11, 13);
        strut(arcade, 0.5, tone, { core: 1 });
        strut(archZ(x - s * 0.4, 19, zm, 9.4, 11, 18), 0.2, C.diamond, { sides: 4, core: 0.4 });
        crockets(arcade, 4, () => vec(x, 19, zm), tone, 0.7);
      }
      // triforium
      for (let k = 0; k < (grand ? 0 : 4); k++) {
        const cz = zm - 7.5 + 5 * k;
        strut(archZ(x, 33.4, cz, 2.3, 4.2, 8), 0.15, k % 2 ? C.violet : C.sapphire, { sides: 4, core: 0.5 });
        strut(lerpPoints(vec(x, 32.8, cz - 2.3), vec(x, 33.4, cz - 2.3), 1), 0.14, C.diamond, { sides: 4, core: 0 });
      }
      // clerestory lancet with tracery and glass
      const jamb = 8.6;
      strut([...lerpPoints(vec(x, 41, zm - jamb), vec(x, 50, zm - jamb), 4),
        ...archZ(x, 50, zm, jamb, 12, 18).slice(1),
        ...lerpPoints(vec(x, 50, zm + jamb), vec(x, 41, zm + jamb), 4).slice(1)], 0.36, tone, { sides: 5, core: 0.9 });
      for (const dz of [-4.1, 4.1]) strut(archZ(x, 49, zm + dz, 4, 5.6, 10), 0.15, C.diamond, { sides: 4, core: 0.45 });
      strut(lerpPoints(vec(x, 41, zm), vec(x, 53.5, zm), 3), 0.18, C.diamond, { sides: 4, core: 0.6 });
      strut(ringPts(vec(x, 57.2, zm), 2.7, Z, Y, 24), 0.18, C.gold, { sides: 4, core: 0.6 });
      for (let k = 0; k < 6; k++) {
        const a = (k / 6) * PI * 2;
        const out = vec(0, Math.sin(a), Math.cos(a));
        crystal.gem(vec(x, 57.2, zm).addScaledVector(out, 1.35), out, 2.4, 0.2, C.gold, { sides: 4 });
      }
      const outline = [[-jamb + 0.4, 41], [jamb - 0.4, 41], [jamb - 0.4, 50],
        ...archProfile(jamb - 0.4, 11.4, 10).slice(1, -1).reverse().map(([a, h]) => [a, 50 + h]),
        [-jamb + 0.4, 50]];
      panes.add(outline, vec(x + s * 0.15, 0, zm), Z, Y, tone, 0.17);

      // side aisle: low ribs, windows, and the outer wall
      const gal = s > 0 && inGallery(zm);
      if (!gal) {
        strut(curvePoints((u) => vec(s * (20 + 14 * u), 19 + 8 * Math.sin(u * PI * 0.85) - 6 * u, z), 12), 0.28, C.sapphire, { sides: 4, core: 0.55 });
        strut(archZ(s * 34, 8, zm, 8, 11, 14), 0.3, C.violet, { sides: 5, core: 0.7 });
        for (const dz of [-8, 8]) strut(lerpPoints(vec(s * 34, 0, zm + dz), vec(s * 34, 8, zm + dz), 3), 0.3, C.violet, { sides: 5, core: 0.6 });
        panes.add([[-7.6, 1], [7.6, 1], [7.6, 8], ...archProfile(7.6, 10.4, 8).slice(1, -1).reverse().map(([a, h]) => [a, 8 + h]), [-7.6, 8]],
          vec(s * 34.2, 0, zm), Z, Y, i % 2 ? C.sapphire : C.violet, 0.13);
      }
    }
  }
  const grandArch = archZ(20, 18, OPEN_Z, 22, 22, 36);
  strut(grandArch, 0.9, C.cyan, { core: 1.3 });
  strut(archZ(19.4, 18, OPEN_Z, 20, 20, 32), 0.35, C.diamond, { sides: 4, core: 0.7 });
  strut(archZ(20.6, 18, OPEN_Z, 23.6, 24.4, 32), 0.25, C.violet, { sides: 4, core: 0.6 });
  crockets(grandArch, 3, () => vec(20, 18, OPEN_Z), C.cyan, 0.9);

  // string courses and the ridge
  for (const s of [-1, 1]) {
    for (const [y, r, col] of [[32.7, 0.28, C.diamond], [39.8, 0.4, C.cyan], [62.5, 0.3, C.sapphire]]) {
      const runs = s > 0 && y < 35 ? [[44, -66], [-110, -176]] : [[44, -176]];
      for (const [a, b] of runs) strut(lerpPoints(vec(s * 20, y, a), vec(s * 20, y, b), 60), r, col, { sides: 4, core: 0.8 });
    }
  }
  const ridge = lerpPoints(vec(0, 71.2, 44), vec(0, 71.2, -176), 100);
  strut(ridge, 0.3, C.sapphire, { sides: 4, core: 0.6 });
  for (let k = 1; k < 100; k += 2) {
    shard(ridge[k].clone().add(vec(0, 1.2, 0)), vec(rng.range(-0.2, 0.2), 1, rng.range(-0.2, 0.2)), rng.range(1.4, 3.4), 0.18, C.diamond, 1, 3);
  }

  /* ----------------------------------------------------- flying buttresses */
  NAVE_Z.forEach((z, i) => {
    for (const s of [-1, 1]) {
      if (s > 0 && inGallery(z)) continue;
      const bez = (a, b, c) => curvePoints((u) => a.clone().multiplyScalar((1 - u) * (1 - u))
        .addScaledVector(b, 2 * u * (1 - u)).addScaledVector(c, u * u), 22);
      const hi = bez(vec(s * 20.5, 57, z), vec(s * 34, 56, z), vec(s * 42, 30, z));
      const lo = bez(vec(s * 20.5, 42, z), vec(s * 31, 40, z), vec(s * 42, 17, z));
      strut(hi, (t) => 0.3 + 0.45 * t, i % 2 ? C.cyan : C.violet, { sides: 5, core: 1 });
      strut(lo, (t) => 0.25 + 0.35 * t, C.sapphire, { sides: 5, core: 0.7 });
      lines.add(hi.map((p, k) => p.clone().add(vec(0, Math.sin(k * 0.8) * 1.1, Math.cos(k * 0.8) * 1.1))), 0.08, C.diamond, 0.7);
      strut(lerpPoints(vec(s * 43, 0, z), vec(s * 43, 34, z), 8), 0.9, C.violet, { core: 0.8 });
      crystal.gem(vec(s * 43, 43, z), Y, 20, 1.3, C.diamond, { belly: 0.15 });
      for (let k = 0; k < 4; k++) {
        const a = (k / 4) * PI * 2 + PI / 4;
        crystal.gem(vec(s * 43 + Math.cos(a) * 1.7, 36, z + Math.sin(a) * 1.7), Y, 8, 0.42, C.cyan, { belly: 0.2 });
      }
    }
  });

  /* -------------------------------------------------------------- gallery */
  GALLERY_Z.forEach((z, i) => {
    strut(lerpPoints(vec(64, 0, z), vec(64, 32, z), 10), 1.0, i % 2 ? C.sapphire : C.violet, { twist: 1.2, core: 1.1, coreW: 0.22 });
    strut(ringPts(vec(64, 32, z), 2.1, X, Z, 14), 0.2, C.diamond, { sides: 4, core: 0.5 });
    crystal.gem(vec(64, 40, z), Y, 15, 1.0, C.diamond, { belly: 0.18 });
    const arch = z === OPEN_Z ? archX(42, 40, z, 22, 16, 24) : archX(42, 32, z, 22, 22, 24);
    strut(arch, 0.55, i % 2 ? C.emerald : C.cyan, { core: 1.1 });
    if (z !== OPEN_Z) strut(archX(42, 31.6, z + 0.4, 20.4, 20, 20), 0.18, C.diamond, { sides: 4, core: 0.5 });
    crockets(arch, 3, () => vec(42, 34, z), C.cyan, 0.8);
  });
  for (let i = 0; i < GALLERY_Z.length - 1; i++) {
    const z = GALLERY_Z[i], zm = z - 11;
    for (const dir of [-1, 1]) {
      const rib = curvePoints((u) => vec(42 + dir * (-22 + 44 * u), 32 + archH(-22 + 44 * u, 22, 22), z - 22 * u), 26);
      strut(rib, 0.17, dir > 0 ? C.violet : C.sapphire, { sides: 4, core: 0.55 });
    }
    const wall = archZ(64, 18, zm, 11, 12);
    strut(wall, 0.4, C.emerald, { sides: 5, core: 0.9 });
    panes.add([[-9.6, 32], [9.6, 32], ...archProfile(9.6, 9, 8).slice(1, -1).reverse().map(([a, h]) => [a, 32 + h])],
      vec(64.4, 0, zm), Z, Y, i % 2 ? C.violet : C.emerald, 0.14);
  }
  strut(lerpPoints(vec(42, 54.2, -66), vec(42, 54.2, -176), 50), 0.24, C.diamond, { sides: 4, core: 1 });
  strut(lerpPoints(vec(64, 32.6, -66), vec(64, 32.6, -176), 50), 0.3, C.violet, { sides: 4, core: 0.8 });

  // Frozen laser volleys that interlock into razor lancet windows.
  const lancet = (centre, u, half, sill, spring, rise, color, step = 2.2) => {
    const outline = [
      ...lerpPoints(vec(-half, sill, 0), vec(-half, spring, 0), 8),
      ...archProfile(half, rise, 20).slice(1).map(([a, h]) => vec(a, spring + h, 0)),
      ...lerpPoints(vec(half, spring, 0), vec(half, sill, 0), 8).slice(1),
    ].map((p) => centre.clone().addScaledVector(u, p.x).addScaledVector(Y, p.y));
    let carry = 0;
    for (let i = 1; i < outline.length; i++) {
      const d = outline[i].clone().sub(outline[i - 1]);
      const length = d.length();
      d.normalize();
      for (; carry < length; carry += step) {
        const at = outline[i - 1].clone().addScaledVector(d, carry);
        shard(at, d, 2.6, 0.27, color, 3, 0, d.clone().multiplyScalar(2.6));
      }
      carry -= length;
    }
    lines.add(outline, 0.22, color, 1.7);
  };
  GALLERY_Z.slice(0, -1).forEach((z, i) => {
    const col = i % 2 ? C.crimson : C.emerald;
    lancet(vec(62.4, 0, z - 11), Z, 7.5, 2, 18, 11, col);
    lancet(vec(62.2, 0, z - 11), Z, 3.2, 4, 15, 6, i % 2 ? C.amber : C.cyan);
  });
  // two stand free in the air, and the camera flies through them
  lancet(vec(38, 0, -100), X, 11, 4, 22, 15, C.emerald, 2.0);
  lancet(vec(43, 0, -128), X, 12, 5, 24, 16, C.crimson, 2.0);
  lancet(vec(43, 0, -128), X, 5.5, 9, 22, 9, C.amber, 1.8);

  // looping thruster wakes that spring from pier to pier like flying buttresses
  GALLERY_Z.forEach((z, i) => {
    const from = vec(64, 12 + (i % 3) * 3, z), to = vec(21, 39, z - (i % 2 ? 12 : -4));
    const loop = curvePoints((u) => {
      const p = from.clone().lerp(to, u);
      const w = Math.min(Math.max((u - 0.3) / 0.4, 0), 1);
      const a = w * w * (3 - 2 * w) * PI * 2;
      p.x += Math.sin(a) * 5.5;
      p.y += Math.sin(u * PI) * 9 + (1 - Math.cos(a)) * 4.2;
      return p;
    }, 90);
    const col = i % 2 ? C.amber : C.cyan;
    strut(loop, (t) => 0.06 + 0.38 * t, col, { sides: 5, core: 1.3 });
    lines.add(loop.map((p) => p.clone().add(vec(0, -1.1, 0.7))), 0.07, col, 0.8);
  });

  // ships caught in the instant of destruction
  for (const [x, y, z, r, col] of [[56, 38, -104, 5, C.amber], [31, 10, -146, 4.5, C.crimson], [52, 12, -166, 6, C.amber],
    [-11, 49, -118, 4, C.magenta], [13, 58, -204, 6, C.amber], [-19, 25, -250, 5, C.gold]]) {
    const c = vec(x, y, z);
    crystal.gem(c, vec(...rng.unit()), r * 0.5, r * 0.18, C.gold, { sides: 8, belly: 0.5 });
    for (let k = 0; k < 90; k++) {
      const d = vec(...rng.unit());
      const reach = r * (0.25 + 0.75 * rng() * rng());
      shard(c.clone().addScaledVector(d, reach), d, r * rng.range(0.18, 0.6), r * rng.range(0.012, 0.04), k % 5 ? col : C.diamond, 2, 0, d.clone().multiplyScalar(rng.range(4, 11)));
    }
    for (let k = 0; k < 26; k++) {
      const d = vec(...rng.unit());
      lines.add(lerpPoints(c, c.clone().addScaledVector(d, r * rng.range(0.9, 1.9)), 8), (t) => 0.11 * (1 - t) + 0.015, col, 0.55);
    }
  }

  // Transept arms give the whole jewel a cross-shaped plan.
  for (const s of [-1, 1]) {
    const xs = [40, 54, 68, 80];
    xs.forEach((ax, i) => {
      const x = s * ax;
      const arch = archZ(x, 28, -204, 18, 30, 22);
      strut(arch, 0.55, i % 2 ? C.sapphire : C.cyan, { core: 1.2 });
      for (const z of [-186, -222]) {
        strut(lerpPoints(vec(x, 0, z), vec(x, 28, z), 8), 0.75, i % 2 ? C.violet : C.diamond, { twist: 1, core: 1 });
        crystal.gem(vec(x, 37, z), Y, 17, 0.85, C.diamond, { belly: 0.16 });
      }
      crockets(arch, 4, () => vec(x, 28, -204), C.cyan);
      const next = i ? s * xs[i - 1] : s * 22;
      for (const dir of [-1, 1]) {
        strut(curvePoints((u) => vec(next + (x - next) * u, 28 + archH(-18 + 36 * u, 18, 30), -204 + dir * (-18 + 36 * u)), 24),
          0.2, C.violet, { sides: 4, core: 0.8 });
      }
      panes.surface((u, v) => vec(next + (x - next) * v, 28 + archH(-18 + 36 * u, 18, 30), -222 + 36 * u), 14, 2, 36, 14, i % 2 ? C.violet : C.sapphire, 0.06);
    });
    strut(lerpPoints(vec(s * 22, 58.2, -204), vec(s * 80, 58.2, -204), 20), 0.3, C.gold, { sides: 4, core: 1.2 });
    const hub = vec(s * 80.4, 34, -204);
    for (const [r, col] of [[12, C.diamond], [8, C.amber], [3.4, C.gold]]) strut(ringPts(hub, r, Z, Y, 48), 0.34, col, { sides: 5, core: 1.2 });
    for (let k = 0; k < 12; k++) {
      const a = (k / 12) * PI * 2;
      const out = vec(0, Math.sin(a), Math.cos(a));
      crystal.gem(hub.clone().addScaledVector(out, 5.8), out, 4.6, 0.7, k % 2 ? C.magenta : C.sapphire, { sides: 4, belly: 0.45 });
    }
    panes.add(ringPts(vec(), 11.6, X, Y, 24).slice(0, -1).map((p) => [p.x, p.y]), hub, Z, Y, C.violet, 0.34);
  }

  // A faint stained skin over the vault: invisible weight from inside, mass from outside.
  for (let i = 0; i < NAVE_Z.length - 1; i++) {
    const z = NAVE_Z[i];
    for (const s of [-1, 1]) {
      panes.surface((u, v) => vec(s * 20 * (1 - u), 40.4 + archH(20 * (1 - u), 20, 31), z - 22 * v), 14, 2, 38, 22,
        [C.sapphire, C.violet, C.cyan, C.emerald][(i + (s > 0 ? 2 : 0)) % 4], 0.042);
    }
  }

  // The fleche: a needle of light over the crossing.
  strut(lerpPoints(vec(0, 100, -200), vec(0, 196, -200), 24), (t) => 2.4 * (1 - t) + 0.12, C.diamond, { sides: 6, twist: 3, core: 1.4 });
  for (const [x, z] of [[-22, -224], [22, -224], [-20, -176], [20, -176]]) {
    const foot = vec(x, 52, z), top = vec(0, 156, -200);
    strut(curvePoints((u) => foot.clone().lerp(top, u).add(vec(x * 0.55 * Math.sin(u * PI), 0, (z + 200) * 0.55 * Math.sin(u * PI))), 36),
      (t) => 0.55 * (1 - t) + 0.14, C.cyan, { sides: 4, core: 1.2 });
  }
  for (const y of [128, 154, 176]) strut(ringPts(vec(0, y, -200), (200 - y) * 0.13, X, Z, 32), 0.26, C.gold, { sides: 4, core: 1.3 });

  /* ------------------------------------------------------------- crossing */
  for (const s of [-1, 1]) {
    strut(lerpPoints(vec(s * 22, 0, -224), vec(s * 22, 52, -224), 16), (t) => 2.0 - 0.7 * t, C.diamond, { sides: 8, twist: 1.6, core: 1.2, coreW: 0.18 });
    for (let k = 0; k < 6; k++) {
      const a = (k / 6) * PI * 2;
      strut(lerpPoints(vec(s * 22 + Math.cos(a) * 2.8, 0, -224 + Math.sin(a) * 2.8), vec(s * 22 + Math.cos(a) * 2.2, 44, -224 + Math.sin(a) * 2.2), 10), 0.34, k % 2 ? C.cyan : C.violet, { sides: 4, core: 0.7 });
    }
    const transept = archZ(s * 21, 40, -200, 24, 30, 24);
    strut(transept, 0.7, C.sapphire, { core: 1 });
    crockets(transept, 4, () => vec(s * 21, 42, -200), C.cyan);
  }
  const lantern = vec(0, 96, -200);
  strut(ringPts(lantern, 8, X, Z, 40), 0.5, C.gold, { core: 1.4 });
  strut(ringPts(lantern.clone().add(vec(0, 6, 0)), 5, X, Z, 32), 0.28, C.diamond, { sides: 4, core: 1 });
  for (let k = 0; k < 8; k++) {
    const a = (k / 8) * PI * 2 + PI / 8;
    const top = vec(Math.cos(a) * 8, 96, -200 + Math.sin(a) * 8);
    const foot = vec(Math.sign(Math.cos(a)) * 21, 40 + (k % 2 ? 6 : 0), -200 + Math.sign(Math.sin(a)) * 24);
    const rib = curvePoints((u) => foot.clone().lerp(top, u).add(vec(0, Math.sin(u * PI) * 10, 0)), 28);
    strut(rib, 0.4, k % 2 ? C.diamond : C.emerald, { sides: 5, core: 1 });
    crystal.gem(top.clone().add(vec(0, 9, 0)), Y, 15, 0.8, C.diamond, { belly: 0.15 });
  }
  crystal.gem(vec(0, 116, -200), Y, 30, 2.2, C.gold, { sides: 8, belly: 0.25 });

  /* ---------------------------------------------------- obsidian + diamond */
  const spire = (cx, cz, base, height, hue) => {
    const rAt = (y) => base * Math.pow(Math.max(0, 1 - (y + 10) / (height + 10)), 0.72) + 0.35;
    const core = lerpPoints(vec(cx, -10, cz), vec(cx, height, cz), 44);
    obsidian.sweep(core, (t) => rAt(-10 + t * (height + 10)), [0.2, 0.15, 0.6], { sides: 8, twist: 1.1 });
    for (let k = 0; k < 8; k++) {
      const a0 = (k / 8) * PI * 2;
      const fin = curvePoints((u) => {
        const y = u * (height - 4);
        const a = a0 + u * 2.4;
        const rr = rAt(y) * 1.02 + 0.55;
        return vec(cx + Math.cos(a) * rr, y, cz + Math.sin(a) * rr);
      }, 48);
      strut(fin, (t) => 0.58 * (1 - t * 0.7), k % 2 ? hue : C.diamond, { sides: 4, core: 1.1 });
    }
    lines.add(curvePoints((u) => {
      const y = u * height;
      const a = -u * 22;
      return vec(cx + Math.cos(a) * (rAt(y) + 3.2), y, cz + Math.sin(a) * (rAt(y) + 3.2));
    }, 220), 0.09, C.gold, 0.7);
    for (const f of [0.2, 0.43, 0.64, 0.82]) {
      const y = height * f, r = rAt(y);
      strut(ringPts(vec(cx, y, cz), r + 1.5, X, Z, 32), 0.22, C.diamond, { sides: 4, core: 0.8 });
      for (let k = 0; k < 8; k++) {
        const a = (k / 8) * PI * 2 + f * 3;
        const out = vec(Math.cos(a) * 0.45, 1, Math.sin(a) * 0.45).normalize();
        crystal.gem(vec(cx + Math.cos(a) * (r + 2.2), y + 4, cz + Math.sin(a) * (r + 2.2)), out, 12 * (1 - f * 0.4), 0.7, k % 2 ? hue : C.diamond, { belly: 0.2 });
        shard(vec(cx + Math.cos(a) * (r + 3), y, cz + Math.sin(a) * (r + 3)), out, 2.4, 0.26, hue, 1, 4);
      }
    }
    crystal.gem(vec(cx, height + 17, cz), Y, 46, base * 0.34, C.diamond, { sides: 8, belly: 0.16 });
    crystal.gem(vec(cx, height + 4, cz), Y, 16, base * 0.55, hue, { sides: 6, belly: 0.45 });
  };
  spire(30, -226, 7.6, 132, C.violet);
  spire(-31, -228, 6.2, 118, C.cyan);
  for (const x of [-82, 82]) {
    spire(x, -184, 3, 66, C.violet);
    spire(x, -224, 3, 66, C.violet);
  }

  /* ------------------------------------------------------- choir + facade */
  for (const z of [-246, -270]) {
    for (const s of [-1, 1]) {
      strut(lerpPoints(vec(s * 31, 0, z), vec(s * 31, 36, z), 12), 1.2, C.diamond, { twist: 1, core: 1.1, coreW: 0.2 });
      for (const [dx, dz] of [[-1.7, 0], [1.7, 0], [0, 1.7], [0, -1.7]]) {
        strut(lerpPoints(vec(s * 31 + dx, 0, z + dz), vec(s * 31 + dx, 36, z + dz), 8), 0.3, C.violet, { sides: 4, core: 0.6 });
      }
      crystal.gem(vec(s * 31, 48, z), Y, 22, 1.1, C.diamond, { belly: 0.15 });
    }
    const a = archX(0, 36, z, 31, 47, 32);
    strut(a, 0.75, z === -246 ? C.emerald : C.sapphire, { core: 1.2 });
    crockets(a, 3, () => vec(0, 40, z), C.cyan);
  }
  for (const [z0, z1] of [[-224, -246], [-246, -270], [-270, -294]]) {
    for (const dir of [-1, 1]) {
      strut(curvePoints((u) => vec(dir * (-31 + 62 * u), 36 + archH(-31 + 62 * u, 31, 47), z0 + (z1 - z0) * u), 34),
        0.28, dir > 0 ? C.violet : C.cyan, { sides: 4, core: 0.9 });
    }
  }
  strut(lerpPoints(vec(0, 83.2, -224), vec(0, 83.2, -294), 36), 0.3, C.gold, { sides: 4, core: 1.2 });

  for (const [half, rise, r, col] of [[44, 98, 1.3, C.diamond], [40.5, 90, 0.5, C.violet], [47, 107, 0.35, C.cyan]]) {
    const g = archX(0, 12, -296, half, rise, 40);
    strut(g, r, col, { core: 1.2 });
    if (half === 44) crockets(g, 3, () => vec(0, 40, -296), C.diamond, 1.8);
    for (const s of [-1, 1]) strut(lerpPoints(vec(s * half, 0, -296), vec(s * half, 12, -296), 4), r, col, { core: 1 });
  }
  for (let k = -4; k <= 4; k++) {
    const x = k * 8.8;
    const col = [C.amber, C.sapphire, C.violet][((k % 3) + 3) % 3];
    strut(archX(x, 4.5, -294, 3.6, 5.8, 10), 0.26, C.diamond, { sides: 4, core: 0.7 });
    strut(lerpPoints(vec(x - 3.6, 0, -294), vec(x - 3.6, 4.5, -294), 2), 0.3, C.diamond, { sides: 4, core: 0.5 });
    panes.add([[-3.4, 0.4], [3.4, 0.4], [3.4, 4.5], ...archProfile(3.4, 5.4, 6).slice(1, -1).reverse().map(([a, h]) => [a, 4.5 + h]), [-3.4, 4.5]],
      vec(x, 0, -294.4), X, Y, col, 0.5);
  }
  strut(lerpPoints(vec(-47, 11, -294), vec(47, 11, -294), 30), 0.45, C.gold, { core: 1.2 });
  spire(54, -296, 6.4, 112, C.sapphire);
  spire(-54, -296, 6.4, 112, C.sapphire);

  /* ----------------------------------------------------------- west front */
  const west = archX(0, 40, 56, 23, 40, 32);
  strut(west, 0.8, C.cyan, { core: 1.2 });
  crockets(west, 3, () => vec(0, 44, 56), C.diamond, 1.3);
  strut(archX(0, 40, 56.6, 26, 46, 32), 0.3, C.violet, { sides: 4, core: 0.8 });
  spire(-36, 56, 4.6, 82, C.cyan);
  spire(36, 56, 4.6, 82, C.cyan);

  /* ------------------------------------------- floor inlay of frozen light */
  const floorLine = (pts, w, col, i) => lines.add(pts, w, col, i);
  for (const x of [-20, -9, 9, 20]) floorLine(lerpPoints(vec(x, 0.05, 56), vec(x, 0.05, -294), 160), 0.09, x === -9 || x === 9 ? C.gold : C.sapphire, 0.42);
  for (let k = 0; k <= 16; k++) floorLine(lerpPoints(vec(-20, 0.05, 44 - 22 * k), vec(20, 0.05, 44 - 22 * k), 30), 0.06, C.sapphire, 0.32);
  for (let k = 0; k < 15; k++) {
    const c = vec(0, 0.05, 33 - 22 * k);
    floorLine(ringPts(c, 6.5, X, Z, 48), 0.07, k % 2 ? C.violet : C.cyan, 0.4);
    floorLine(ringPts(c, 3.2, X, Z, 32), 0.05, C.gold, 0.35);
    for (let j = 0; j < 8; j++) {
      const a = (j / 8) * PI * 2;
      floorLine(lerpPoints(c.clone().add(vec(Math.cos(a) * 3.2, 0, Math.sin(a) * 3.2)), c.clone().add(vec(Math.cos(a) * 9, 0, Math.sin(a) * 9)), 6), 0.04, C.diamond, 0.25);
    }
  }
  for (const r of [14, 24, 38]) floorLine(ringPts(vec(0, 0.08, -200), r, X, Z, 96), 0.1, r === 24 ? C.gold : C.violet, 0.4);
  for (let k = 0; k <= 5; k++) floorLine(lerpPoints(vec(20, 0.05, -66 - 22 * k), vec(64, 0.05, -66 - 22 * k), 20), 0.06, C.violet, 0.3);

  /* -------------------------------------------- frozen plasma arcs & rings */
  for (let i = 0; i < 13; i++) {
    const z0 = 20 - i * 15 + rng.range(-5, 5);
    const s = i % 2 ? 1 : -1;
    const a = vec(s * 20, rng.range(26, 52), z0);
    const b = vec(-s * 20, rng.range(34, 62), z0 - rng.range(22, 52));
    const lift = rng.range(6, 18);
    const arc = curvePoints((u) => a.clone().lerp(b, u)
      .add(vec(Math.sin(u * PI * 2) * 4 * s, Math.sin(u * PI) * lift, 0)), 36);
    const col = i % 3 === 0 ? C.emerald : i % 3 === 1 ? C.cyan : C.sapphire;
    if (arc.some((p) => ctx.nearCamera(p, 6) || blocksTheRose(p.x, p.y, p.z))) continue; // keep the flight path open
    strut(arc, (t) => 0.04 + 0.22 * Math.sin(t * PI), col, { sides: 4, core: 0.8 });
    for (const off of [0.9, -1.2]) {
      lines.add(arc.map((p, k) => p.clone().add(vec(0, off * Math.sin((k / 36) * PI), off * 0.5))), 0.05, col, 0.6);
    }
  }
  const ringBase = vec(0, 34, -130);
  const ringSpecs = [[225, C.amber, 0.32, 0.3], [268, C.violet, -0.5, 0.22], [318, C.sapphire, 0.9, 0.09]];
  ringSpecs.forEach(([r, col, tilt, glow], i) => {
    const u = vec(Math.cos(tilt), Math.sin(tilt) * 0.4, 0).normalize();
    const v = vec(0, Math.sin(tilt * 0.6) * 0.35, 1).normalize();
    lines.add(ringPts(ringBase, r, u, v, 320), 0.34 - i * 0.04, col, glow);
    lines.add(ringPts(ringBase, r + 5, u, v, 320), 0.1, col, glow * 0.6);
  });

  /* ----------------------------------------------- debris, sparks and keel */
  let placed = 0;
  while (placed < 2600) {
    const gal = rng() < 0.2;
    const p = gal
      ? vec(rng.range(22, 62), rng.range(3, 48), rng.range(-176, -66))
      : vec(rng.range(-19, 19), rng.range(1.2, 66), rng.range(-292, 52));
    if (ctx.nearCamera(p, 4.5)) continue;
    placed++;
    const col = rng.pick([C.diamond, C.diamond, C.cyan, C.emerald, C.violet, C.amber]);
    const big = Math.pow(rng(), 6);
    shard(p, vec(...rng.unit()), 0.16 + big * 1.5, 0.045 + big * 0.2, col, 0, rng.range(3, 10));
  }
  // frozen volleys high in the vault
  for (let v = 0; v < 22; v++) {
    const s = rng.sign();
    const a = vec(s * rng.range(6, 18), rng.range(42, 62), rng.range(-270, 20));
    const d = vec(-s * rng.range(0.2, 0.7), rng.range(-0.1, 0.25), -1).normalize();
    const col = rng.pick([C.emerald, C.cyan, C.magenta]);
    for (let k = 0; k < 7; k++) {
      const at = a.clone().addScaledVector(d, k * 3.6);
      if (blocksTheRose(at.x, at.y, at.z)) continue;
      shard(at, d, 2.0, 0.11, col, 3, 0, d.clone().multiplyScalar(13));
    }
  }
  for (let i = 0; i < 2300; i++) {
    const x = rng.range(-1, 1), t = rng();
    const cz = 52 - 346 * t;
    const px = x * 38;
    const depth = 1 - Math.pow(Math.abs(x), 1.4);
    const dz = Math.max(0.12, Math.sin(PI * (0.06 + 0.88 * t)));
    const y = -2 - rng() * rng() * 66 * depth * dz;
    const long = rng.range(2, 9) * (0.35 + depth * dz);
    keel.push({
      anchor: vec(px, y - long / 2, cz + rng.range(-4, 4)),
      axis: vec(rng.range(-0.12, 0.12), -1, rng.range(-0.12, 0.12)).normalize(),
      vel: vec(0, -1.5, 0), len: long, rad: rng.range(0.12, 0.55),
      color: rng.pick([C.diamond, C.sapphire, C.violet, C.cyan]), mode: 1, seed: rng(),
    });
  }
}
