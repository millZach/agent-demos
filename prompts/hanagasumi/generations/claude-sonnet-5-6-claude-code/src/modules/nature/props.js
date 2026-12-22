// Stone lanterns along the paths, hanami picnics under the blossom, benches and red parasols,
// and the places where deer graze and birds sit.
import * as THREE from 'three';

export function stoneLanterns(ctx, bambooPath) {
  const { layout, footprints, kit, root, rng, spots } = ctx;
  const r = rng('lanterns');
  const batch = new kit.Batch({ name: 'toro', cellSize: 300 });
  const pools = [];
  const tops = [];
  const parts = kit.arch.stoneLantern({ h: 1.7 });
  const small = kit.arch.stoneLantern({ h: 1.2 });

  const put = (x, z, { tall = true, yaw = 0, y = null } = {}) => {
    if (!layout.isLand(x, z) || layout.waterAt(x, z, 0.5)) return false;
    if (footprints.blocked(x, z, 0.4, { ignore: ['road', 'tree', 'plaza', 'landmark'] })) return false;
    if (footprints.blocked(x, z, 0.3, { only: ['tree'] })) return false;
    const h = y ?? layout.heightAt(x, z);
    batch.addParts(tall ? parts : small, { x, y: h - 0.04, z, yaw, color: [0.92, 0.95, 0.9][0] });
    footprints.add({ x, z, r: 0.5 }, 'prop');
    pools.push({ x, y: h, z, r: tall ? 1.7 : 1.2 });
    tops.push([x, h + (tall ? 1.72 : 1.22), z]);
    return true;
  };
  const along = (name, step, { offset = 0.75, both = false, from = -Infinity, to = Infinity, tall = true } = {}) => {
    const road = layout.roads.find((q) => q.name === name);
    let carried = step * 0.5, side = 1;
    for (let i = 0; i + 1 < road.pts.length; i++) {
      const a = road.pts[i], b = road.pts[i + 1];
      const l = Math.hypot(b[0] - a[0], b[1] - a[1]);
      if (l < 1e-3) continue;
      const tx = (b[0] - a[0]) / l, tz = (b[1] - a[1]) / l;
      let d = carried;
      for (; d < l; d += step) {
        const cx = a[0] + tx * d, cz = a[1] + tz * d;
        if (cx < from || cx > to) continue;
        const sides = both ? [1, -1] : [side];
        side = -side;
        for (const s of sides) {
          const o = s * (road.width / 2 + offset);
          put(cx - tz * o, cz + tx * o, { yaw: Math.atan2(tx, tz), tall });
        }
      }
      carried = d - l;
    }
  };
  along('temple-road', 7.5, { offset: 0.8 });
  along('shrine-approach', 7, { offset: 0.8, both: true });
  along('village-road', 11, { offset: 0.9, from: -186, to: -100 });
  along('mill-path', 8, { offset: 0.8, tall: false });
  along('lake-path', 15, { offset: 0.9, tall: false });

  // up the mountain, just outside the gates
  const tp = layout.toriiPath;
  for (let i = 4; i < tp.length - 2; i += 5) {
    const a = tp[i], b = tp[i + 1];
    const l = Math.hypot(b[0] - a[0], b[2] - a[2]) || 1;
    const tx = (b[0] - a[0]) / l, tz = (b[2] - a[2]) / l;
    const s = (i / 5) % 2 < 1 ? 1 : -1;
    put(a[0] - tz * s * 2.65, a[2] + tx * s * 2.65, { y: a[1], yaw: Math.atan2(tx, tz), tall: false });
  }
  for (let i = 0; i < 9; i++) {
    const a = (i / 9) * 6.283 + 0.25, s = layout.SHRINE;
    if (Math.sin(a) > 0.8) continue;
    put(s.x + Math.cos(a) * (s.r - 3.4), s.z + Math.sin(a) * (s.r - 3.4));
  }
  for (let i = 0; i + 1 < bambooPath.length; i++) {
    const a = bambooPath[i], b = bambooPath[i + 1];
    const l = Math.hypot(b[0] - a[0], b[1] - a[1]);
    const tx = (b[0] - a[0]) / l, tz = (b[1] - a[1]) / l;
    for (let d = 3; d < l; d += 7.5) {
      const s = r.sign();
      put(a[0] + tx * d - tz * s * 1.55, a[1] + tz * d + tx * s * 1.55, { tall: false });
    }
  }
  for (const p of layout.ponds) { put(p.x + p.r + 1.6, p.z + 3); put(p.x - 4, p.z + p.r + 1.7, { tall: false }); put(p.x - p.r - 1.5, p.z - 4); }
  // the walk up to the ancient tree
  for (const [x, z] of [[-91, 191.5], [-99.5, 192.5], [-90, 197.5], [-100.5, 198]]) put(x, z);
  batch.build(root).forEach((m) => { m.userData.farShadow = false; });
  tops.forEach((p, i) => { if (i % 7 === 3) spots.add({ type: 'perch', position: p, yaw: r.float(0, 6.28) }); });
  return pools;
}

/** Lunch boxes, sake, dango, cushions; returns geometry parts around the origin (blanket top at y 0). */
function picnicParts(kit, r, cloth, cushion) {
  const { geo, mat } = kit;
  const parts = [];
  const add = (g, m, x, y, z, color, yaw = 0, fine = true) => { geo.place(g, x, y, z, yaw); if (color !== undefined) geo.paint(g, color); parts.push({ geo: g, mat: m, fine, cast: false }); };
  add(geo.box(2.9, 0.035, 2.15), mat.cloth, 0, -0.035, 0, cloth, 0, false);
  add(geo.box(3.04, 0.02, 2.29), mat.cloth, 0, -0.04, 0, [cloth[0] * 0.35, cloth[1] * 0.35, cloth[2] * 0.35], 0, false);
  // stacked lacquer boxes, one layer open on the cloth
  for (let k = 0; k < 3; k++) {
    add(geo.box(0.26, 0.085, 0.26), mat.lacquerBlack, -0.34, k * 0.092, -0.12);
    add(geo.box(0.268, 0.008, 0.268), mat.gold, -0.34, k * 0.092 + 0.083, -0.12);
  }
  add(geo.box(0.3, 0.06, 0.3), mat.lacquer, 0.08, 0, 0.02, undefined, 0.3);
  const food = [[0.95, 0.5, 0.62], [0.96, 0.94, 0.86], [0.42, 0.62, 0.2], [0.95, 0.72, 0.12], [0.85, 0.32, 0.14]];
  for (let i = 0; i < 9; i++) add(geo.sphere(0.036, 7, 5), mat.plain, 0.08 + ((i % 3) - 1) * 0.082 + r.float(-0.01, 0.01), 0.072, 0.02 + (Math.floor(i / 3) - 1) * 0.082, r.pick(food));
  // dango on a long plate
  add(geo.box(0.34, 0.02, 0.14), mat.woodLight, 0.46, 0, -0.24, undefined, -0.4);
  for (let s = 0; s < 3; s++) {
    for (let k = 0; k < 3; k++) add(geo.sphere(0.027, 7, 5), mat.plain, 0.38 + k * 0.052 + s * 0.012, 0.046, -0.3 + s * 0.05 + k * 0.02, [food[0], food[1], food[2]][k]);
    add(geo.box(0.22, 0.006, 0.006), mat.woodLight, 0.45 + s * 0.012, 0.04, -0.282 + s * 0.05, undefined, -0.36);
  }
  // sake flask and cups
  add(geo.lathe([[0.001, 0], [0.072, 0], [0.085, 0.06], [0.07, 0.13], [0.028, 0.18], [0.026, 0.23], [0.04, 0.245], [0.001, 0.246]], 10), mat.plain, -0.02, 0, -0.38, [0.86, 0.88, 0.84]);
  for (const [x, z] of [[0.28, 0.42], [-0.48, 0.36], [0.66, 0.1], [-0.68, -0.34]]) {
    add(geo.lathe([[0.001, 0], [0.026, 0], [0.044, 0.045], [0.036, 0.046], [0.02, 0.012], [0.001, 0.012]], 9), mat.plain, x, 0, z, [0.92, 0.9, 0.84]);
    add(geo.cylinder(0.11, 0.11, 0.008, 12), mat.plain, x * 0.82, 0, z * 0.72, [0.3, 0.38, 0.55]);
  }
  // cushions round the edge
  const seats = [[-1.02, 0.55], [0.1, 0.72], [1.06, 0.34], [1.0, -0.52], [-0.18, -0.74], [-1.06, -0.42]];
  for (const [x, z] of seats) add(geo.box(0.46, 0.06, 0.46), mat.cloth, x, 0, z, cushion, r.float(-0.4, 0.4));
  return { parts, seats };
}

/** A tall red paper umbrella. */
function parasolParts(kit, r = 1.45) {
  const { geo, mat } = kit;
  const parts = [];
  const top = geo.lathe([[r, 2.06], [r * 0.78, 2.2], [r * 0.5, 2.34], [r * 0.22, 2.45], [0.03, 2.5]], 20);
  const col = top.attributes.color, p = top.attributes.position;
  for (let i = 0; i < p.count; i++) { const rr = Math.hypot(p.getX(i), p.getZ(i)) / r; const k = rr > 0.93 ? 1.25 : 1; col.setXYZ(i, 0.82 * k, 0.045 * k * (rr > 0.93 ? 6 : 1), 0.028 * k * (rr > 0.93 ? 7 : 1)); }
  parts.push({ geo: top, mat: mat.cloth });
  parts.push({ geo: geo.cylinder(0.028, 0.034, 2.5, 8), mat: mat.woodDark });
  parts.push({ geo: geo.place(geo.sphere(0.055, 8, 6), 0, 2.53, 0), mat: mat.lacquerBlack });
  for (let i = 0; i < 24; i++) {
    const a = (i / 24) * 6.283, c = Math.cos(a), s = Math.sin(a);
    parts.push({ geo: geo.tube([[c * r, 2.052, s * r], [c * r * 0.5, 2.3, s * r * 0.5], [c * 0.04, 2.47, s * 0.04]], 0.008, 0.008, 3, { caps: false }), mat: mat.woodLight, fine: true, cast: false });
    if (i % 2 === 0) parts.push({ geo: geo.tube([[c * 0.04, 1.76, s * 0.04], [c * r * 0.56, 2.27, s * r * 0.56]], 0.006, 0.006, 3, { caps: false }), mat: mat.woodDark, fine: true, cast: false });
  }
  return parts;
}

export function picnics(ctx) {
  const { layout, footprints, kit, root, rng, spots } = ctx;
  const { geo, mat } = kit;
  const r = rng('picnics');
  const batch = new kit.Batch({ name: 'hanami', cellSize: 600, fineDistance: 150 });
  const pools = [];
  const cloths = [[0.72, 0.05, 0.035], [0.72, 0.05, 0.035], [0.05, 0.11, 0.36], [0.16, 0.3, 0.12], [0.7, 0.05, 0.05], [0.42, 0.1, 0.32]];
  const cushions = [[0.14, 0.16, 0.42], [0.5, 0.09, 0.12], [0.62, 0.42, 0.14], [0.14, 0.3, 0.25]];
  let count = 0;

  const flat = (x, z, rad) => {
    const h = layout.heightAt(x, z);
    let dev = 0;
    for (let i = 0; i < 8; i++) { const a = (i / 8) * 6.283; dev = Math.max(dev, Math.abs(layout.heightAt(x + Math.cos(a) * rad, z + Math.sin(a) * rad) - h)); }
    return dev;
  };
  function picnic(x, z, { parasol = false, lamp = true } = {}) {
    if (!layout.isLand(x, z) || layout.waterAt(x, z, 2.2) || flat(x, z, 1.6) > 0.42) return false;
    if (footprints.blocked(x, z, 1.75, { ignore: [] })) return false;
    const yaw = r.float(0, 6.28);
    const c = Math.cos(yaw), s = Math.sin(yaw);
    // lay the cloth along the slope: a plane fitted to the ground under it, lifted clear of the bumps
    const under = [];
    for (const lx of [-1.5, -0.75, 0, 0.75, 1.5]) for (const lz of [-1.1, 0, 1.1]) {
      const dx = lx * c + lz * s, dz = -lx * s + lz * c;
      under.push([dx, dz, layout.heightAt(x + dx, z + dz)]);
    }
    let mean = 0, sxx = 0, sxz = 0, szz = 0, sxy = 0, szy = 0;
    for (const [, , h] of under) mean += h / under.length;
    for (const [dx, dz, h] of under) { sxx += dx * dx; sxz += dx * dz; szz += dz * dz; sxy += dx * (h - mean); szy += dz * (h - mean); }
    const det = sxx * szz - sxz * sxz;
    const gx = (sxy * szz - szy * sxz) / det, gz = (szy * sxx - sxy * sxz) / det;
    let lift = 0;
    for (const [dx, dz, h] of under) lift = Math.max(lift, h - (mean + gx * dx + gz * dz));
    const y = mean + lift + 0.075;
    const set = picnicParts(kit, r, r.pick(cloths), r.pick(cushions));
    const lie = new THREE.Matrix4().compose(new THREE.Vector3(x, y, z),
      new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), new THREE.Vector3(-gx, 1, -gz).normalize()).multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), yaw)),
      new THREE.Vector3(1, 1, 1));
    batch.addParts(set.parts, { matrix: lie });
    const seats = set.seats.map(([lx, lz]) => {
      const p = new THREE.Vector3(lx, 0.06, lz).applyMatrix4(lie);
      return [p.x, p.y, p.z, Math.atan2(x - p.x, z - p.z)];
    });
    spots.add({ type: 'picnic', position: [x, y, z], yaw, radius: 1.5, pose: 'sit', seats });
    footprints.add({ x, z, r: 1.7 }, 'prop');
    if (parasol) {
      const px = x - 1.75 * c, pz = z + 1.75 * s;
      batch.addParts(parasolParts(kit), { x: px, y: layout.heightAt(px, pz) - 0.05, z: pz, yaw: r.float(0, 6.28), pitch: r.float(-0.05, 0.05), roll: r.float(-0.05, 0.05) });
      footprints.add({ x: px, z: pz, r: 0.3 }, 'prop');
    }
    if (lamp && count % 2 === 0) {
      const px = x + 1.75 * c + 0.4 * s, pz = z - 1.75 * s + 0.4 * c, py = layout.heightAt(px, pz);
      batch.add(geo.cylinder(0.018, 0.025, 0.75, 6), mat.woodDark, { x: px, y: py, z: pz });
      batch.addParts(kit.arch.chochin({ r: 0.17, h: 0.4, body: mat.lanternWarm }), { x: px, y: py + 0.73, z: pz });
      pools.push({ x: px, y: py, z: pz, r: 1.5 });
    }
    count++;
    return true;
  }
  function scatter(cx, cz, rad, n, opts = () => ({})) {
    let done = 0;
    for (let i = 0; i < 70 && done < n; i++) {
      const a = r.float(0, 6.28), d = rad * Math.sqrt(r());
      if (picnic(cx + Math.cos(a) * d, cz + Math.sin(a) * d, opts(done))) done++;
    }
  }
  const g = layout.GIANT_SAKURA;
  scatter(g.x + 3, g.z + 15, 8, 3, (i) => ({ parasol: i === 0 }));
  scatter(g.x - 16, g.z - 3, 9, 3, (i) => ({ parasol: i === 1 }));
  scatter(g.x + 18, g.z + 2, 9, 3, (i) => ({ parasol: i === 0 }));
  scatter(g.x - 2, g.z - 19, 7, 2);
  for (const lawn of layout.HANAMI_LAWNS) scatter(lawn.x, lawn.z, lawn.r * 0.82, Math.max(3, Math.round(lawn.r / 3.4)), (i) => ({ parasol: i % 3 === 0 }));
  scatter(-30, 176, 13, 3, (i) => ({ parasol: i === 0 }));
  scatter(-160, 190, 14, 2);
  scatter(70, 232, 18, 4, (i) => ({ parasol: i === 2 }));
  scatter(150, 212, 16, 3);
  scatter(-122, 22, 14, 2, (i) => ({ parasol: i === 0 }));
  scatter(-58, -8, 14, 2);

  // benches spread with red felt, each under its umbrella, for tired climbers and tea drinkers
  const bench = (x, z, yaw) => {
    if (!layout.isLand(x, z) || layout.waterAt(x, z, 1) || footprints.blocked(x, z, 0.9, { ignore: ['road', 'plaza', 'landmark'] }) || flat(x, z, 1) > 0.4) return;
    const y = layout.heightAt(x, z);
    const c = Math.cos(yaw), s = Math.sin(yaw);
    batch.add(geo.box(1.8, 0.07, 0.62), mat.woodDark, { x, y: y + 0.36, z, yaw });
    batch.add(geo.box(1.86, 0.025, 0.66), mat.cloth, { x, y: y + 0.43, z, yaw, color: [0.75, 0.045, 0.03] });
    for (const lx of [-0.78, 0.78]) for (const lz of [-0.24, 0.24]) batch.add(geo.box(0.07, 0.38, 0.07), mat.woodDark, { x: x + lx * c + lz * s, y, z: z - lx * s + lz * c, yaw, fine: true });
    const px = x - 1.15 * c - 0.3 * s, pz = z + 1.15 * s - 0.3 * c;
    batch.addParts(parasolParts(kit, 1.3), { x: px, y: layout.heightAt(px, pz) - 0.05, z: pz, yaw });
    footprints.add({ x, z, w: 1.9, d: 0.7, yaw }, 'prop');
    spots.add({ type: 'picnic', position: [x, y + 0.455, z], yaw, radius: 0.8, pose: 'sit', bench: true, seats: [-0.5, 0.45].map((lx) => [x + lx * c, y + 0.455, z - lx * s, yaw]) });
  };
  bench(-6, -71, -0.6);
  bench(-163, -61, 1.9); // west of the tea house: its umbrella stood right in front of the door view
  bench(-160, 118, 1.5);
  bench(-86, 188.5, 0);
  bench(-64, -175, 0.4);
  bench(-30, 164, 0.1);
  bench(18, 158, 0.0);
  batch.build(root).forEach((m) => { m.userData.farShadow = false; });
  return pools;
}

export function animalSpots(ctx) {
  const { layout, footprints, spots, rng } = ctx;
  const r = rng('animals');
  const herds = [[-20, -88, 4], [-38, -76, 3], [-132, 198, 3], [-60, 232, 3], [-262, -86, 3], [-200, -112, 2], [-44, -188, 3], [-128, 30, 3], [-30, -20, 2], [96, 248, 3], [-262, 40, 2]];
  for (const [cx, cz, n] of herds) {
    let done = 0;
    for (let i = 0; i < 40 && done < n; i++) {
      const x = cx + r.float(-9, 9), z = cz + r.float(-9, 9);
      if (!layout.isLand(x, z) || layout.waterAt(x, z, 1.5) || layout.slopeAt(x, z) > 0.22 || footprints.blocked(x, z, 1, { ignore: [] })) continue;
      spots.add({ type: 'deer', position: [x, layout.heightAt(x, z), z], yaw: r.float(0, 6.28) });
      done++;
    }
  }
  const lake = layout.lake.polygon;
  for (let i = 3; i < lake.length; i += 11) {
    const [x, z] = lake[i];
    if (x > 0) continue;
    spots.add({ type: 'perch', position: [x, Math.max(0, layout.heightAt(x, z)) + 0.15, z], yaw: r.float(0, 6.28) });
  }
}
