// VILLAGE module. Owner: village builder.
// Thatched farmhouses and their yards, tea house, bath house, mill and water wheel, festival corner,
// wayside shrine, village bridges, vegetable plots and the mirror-water rice terraces.
import * as THREE from 'three';
import { createLib, rockGeometry, logGeometry, discStone, hex, mul, WOOD, CB } from './lib.js';
import { farmhouse, kura, shed } from './houses.js';
import { woodpile, persimmons, daikonRack, basket, barrel, broom, hat, flowerpot, laundry, bambooFence, drystone, jizoRow, shrine, well, scarecrow, stepping, BAMBOO, STRAW, WHITE } from './props.js';
import { teaHouse, bathHouse, mill, festival, bench, teaTray } from './places.js';
import { terraces, plots, plantTemplates } from './fields.js';
import { createParticles } from './particles.js';
import { carpStreamers, ducks } from './accents.js';

export default async function build(ctx) {
  const { kit, layout, rng } = ctx;
  const { mat, geo } = kit;
  const r = rng('village');
  const lib = createLib(ctx);

  // ---------- instanced kinds (must exist before anything places them) ----------
  const ball = (radius) => { const g = rockGeometry(1, 0, 0).scale(radius, radius, radius); g.attributes.color.array.fill(1); return g; };
  lib.pool('stone', rockGeometry(3, 0, 0.3), mat.stone, { maxDistance: 320 });
  lib.pool('flat', discStone(11), mat.stone, { cast: false, maxDistance: 320 });
  lib.pool('boulder', rockGeometry(7, 1, 0.42), mat.rock);
  lib.pool('log', logGeometry(4), mat.wood, { maxDistance: 230 });
  lib.pool('persimmon', geo.paint(ball(0.06), hex('#f07a14')), mat.plain, { cast: false, maxDistance: 200 });
  lib.pool('daikon', geo.paint(geo.lathe([[0.001, -0.4], [0.052, -0.12], [0.001, 0.012]], 4), hex('#f1ead6')), mat.plain, { maxDistance: 200 });
  lib.pool('veg', ball(1), mat.plain, { cast: false, maxDistance: 180 });
  {
    // a flower head seen from above: a low four-sided cap
    const b = new CB();
    const top = b.vert(0, 0.022, 0), rim = [[0.048, 0], [0, 0.048], [-0.048, 0], [0, -0.048]].map(([x, z]) => b.vert(x, 0, z));
    for (let k = 0; k < 4; k++) b.tri(top, rim[(k + 1) % 4], rim[k]);
    lib.pool('bloom', b.build(), mat.plain, { cast: false, maxDistance: 150 });
  }
  {
    const b = new CB();
    for (let i = 0; i < 6; i++) {
      const a = i * 1.05, c = Math.cos(a), s = Math.sin(a), len = 0.15 + (i % 3) * 0.04, w = 0.045;
      const o = b.vert(0, 0, 0, 0, 0, [0.09, 0.18, 0.03]);
      const p = b.vert(c * len * 0.6 - s * w, len * 0.55, s * len * 0.6 + c * w, 0, 1, [0.27, 0.42, 0.08]);
      const q = b.vert(c * len * 0.6 + s * w, len * 0.55, s * len * 0.6 - c * w, 1, 1, [0.27, 0.42, 0.08]);
      const e = b.vert(c * len, len * 0.5, s * len, 1, 0, [0.34, 0.52, 0.1]);
      b.tri(o, p, q); b.tri(p, e, q);
    }
    lib.pool('leaf', b.build(new Array(b.p.length).fill(0).map((_, i) => (i % 3 === 1 ? 1 : 0))), lib.foliage, { cast: false, maxDistance: 180 });
  }
  const plants = plantTemplates(rng('village-plants'));
  const SWAY = { rice: 0.11, tuft: 0.13, nanohana: 0.09, negi: 0.05, iris: 0.07, posyGold: 0.04, posyPink: 0.04, posyWhite: 0.04 };
  const FAR = { rice: 330, seedling: 200, tuft: 210, cabbage: 260, negi: 230, greens: 230, eggplant: 250, nanohana: 320, pumpkin: 260, teabush: 320, posyGold: 230, posyPink: 230, posyWhite: 230, petal: 130, iris: 170 };
  for (const [name, g] of Object.entries(plants)) {
    const top = name === 'nanohana' || name === 'iris' ? 0.65 : name === 'negi' ? 0.5 : 0.3;
    kit.wind.weight(g, (x, y) => (SWAY[name] || 0) * Math.min(1, Math.max(0, y / top)) ** 1.5);
    lib.pool(name, g, lib.foliage, { cast: name === 'teabush' || name === 'eggplant' || name === 'pumpkin', sway: true, maxDistance: FAR[name] });
  }

  const smoke = createParticles(ctx, rng('village-smoke'));
  const steam = smoke.emit;
  const world = lib.frame(0, 0, 0, 0);
  const vec = (x, y, z) => new THREE.Vector3(x, y, z);

  // ---------- farmhouses ----------
  const LOOKS = [
    { hip: 0, thatch: [1.08, 1.0, 0.84], moss: 0.45, seed: 1, plaster: '#e9d9b8', gable: '#efe3c6', noren: '#27355e', engawa: 1 },
    { hip: 0.56, thatch: [0.9, 0.84, 0.74], moss: 0.85, seed: 2, plaster: '#d8b98c', gable: '#e3cda3', noren: '#8e3b24', engawa: -1 },
    { hip: 0, thatch: [1.0, 0.92, 0.8], moss: 0.65, seed: 3, plaster: '#eee3ca', gable: '#f1e8d2', noren: '#3d5a46', engawa: -1 },
    { hip: 0, thatch: [1.16, 1.04, 0.82], moss: 0.3, seed: 4, plaster: '#e2c99d', gable: '#ead8b2', noren: '#b4863a', engawa: 1 },
    { hip: 0.58, thatch: [0.96, 0.9, 0.82], moss: 0.75, seed: 5, plaster: '#e9d9b8', gable: '#e9d9b8', noren: '#6a3553', engawa: 1 },
    { hip: 0, thatch: [0.88, 0.83, 0.76], moss: 0.95, seed: 6, plaster: '#dcc298', gable: '#e6d3ab', noren: '#27355e', engawa: 1 },
    { hip: 0.55, thatch: [1.1, 1.0, 0.82], moss: 0.5, seed: 8, plaster: '#efe4cc', gable: '#efe4cc', noren: '#8e3b24', engawa: -1 },
    { hip: 0, thatch: [1.04, 0.96, 0.82], moss: 0.55, seed: 9, plaster: '#e9d9b8', gable: '#f0e6cc', noren: '#3d5a46', engawa: -1 },
    { hip: 0.57, thatch: [0.94, 0.87, 0.76], moss: 0.9, seed: 10, plaster: '#d9bd90', gable: '#e3cda3', noren: '#b4863a', engawa: 1 },
  ];
  const pads = layout.villagePads.slice(0, -1);
  const houses = pads.map((pad, i) => {
    const L = LOOKS[i % LOOKS.length];
    return farmhouse(lib, rng(`village-house${i}`), pad, { ...L, plaster: hex(L.plaster), gable: hex(L.gable) });
  });

  /** can a yard thing stand here (not on a road, in water or over a neighbour's house)? */
  const free = (x, z, self = -1) => {
    if (layout.roadDistance(x, z).edge < 0.45 || layout.waterAt(x, z, 0.3)) return false;
    return pads.every((p, i) => {
      if (i === self) return true;
      const c = Math.cos(p.yaw), s = Math.sin(p.yaw), dx = x - p.x, dz = z - p.z;
      return Math.abs(dx * c - dz * s) > p.w / 2 + 0.3 || Math.abs(dx * s + dz * c) > p.d / 2 + 0.3;
    });
  };
  /** split a fence line into the stretches that are free */
  const runs = (pts, self) => {
    const out = [];
    for (let e = 0; e + 1 < pts.length; e++) {
      const a = pts[e], b = pts[e + 1], len = Math.hypot(b.x - a.x, b.z - a.z), n = Math.ceil(len / 0.6);
      let start = null, last = null;
      for (let i = 0; i <= n; i++) {
        const x = a.x + ((b.x - a.x) * i) / n, z = a.z + ((b.z - a.z) * i) / n;
        if (free(x, z, self)) { if (!start) start = [x, z]; last = [x, z]; }
        else { if (start && Math.hypot(last[0] - start[0], last[1] - start[1]) > 1.2) out.push([start, last]); start = null; }
      }
      if (start && Math.hypot(last[0] - start[0], last[1] - start[1]) > 1.2) out.push([start, last]);
    }
    return out;
  };

  houses.forEach((h, i) => {
    const rr = rng(`village-yard${i}`);
    const { F, bw, bd, w, d, floorY, doorX, side, front } = h;
    const off = -side; // the side without the veranda
    const yard = (lx, lz) => { const p = F.at(lx, 0, lz); return lib.ground(p.x, p.z) - F.at(0, 0, 0).y; };

    // firewood stacked high against the blind side
    woodpile(lib, rr, F, off * (bw / 2 + 0.52), -0.35, bd * 0.68, 6, Math.PI / 2, 0, true);
    // drying food under the front eave, or on a rack in the yard
    const awayX = doorX > 0 ? [-bw / 2 + 0.25, doorX - 1.0] : [doorX + 1.0, bw / 2 - 0.25];
    if (i % 3 !== 1 && awayX[1] - awayX[0] > 0.9) persimmons(lib, rr, F, awayX[0], Math.min(awayX[1], awayX[0] + 2.6), 2.18, d / 2 - 0.55);
    if (i % 3 !== 0) {
      const lx = doorX > 0 ? -w / 2 + 1.4 : w / 2 - 1.4, lz = d / 2 + 1.25, p = F.at(lx, 0, lz);
      if (free(p.x, p.z, i)) daikonRack(lib, rr, F, lx, lz, 2.1, 0, yard(lx, lz));
    }
    // on the veranda: trays, baskets, pots
    const vz = bd / 2 + 0.55;
    const spare = [-bw / 2 + 0.55, -bw / 2 + 1.35, bw / 2 - 0.55, bw / 2 - 1.35].filter((x) => Math.abs(x - doorX) > 1.1);
    basket(lib, rr, F, spare[0], floorY, vz, i % 2 ? hex('#e8641c') : hex('#7a9b3a'), true, 0.85);
    if (spare[1] !== undefined) basket(lib, rr, F, spare[1], floorY, vz - 0.1, null, false, 0.8);
    for (let k = 0; k < 3; k++) {
      const lx = spare[2] !== undefined ? spare[2] + (k - 1) * 0.42 : bw / 2 - 0.5 - k * 0.42;
      if (Math.abs(lx - doorX) > 0.9) flowerpot(lib, rr, F, lx, yard(lx, front + 0.35), front + 0.35, rr.pick([hex('#f7c325'), hex('#f08fb0'), WHITE, hex('#d8432b')]));
    }
    // at the corners: water barrel, broom, straw hat, a basket of greens
    barrel(lib, F, off * (bw / 2 + 0.45), yard(off * (bw / 2 + 0.45), bd / 2 + 0.6), bd / 2 + 0.6);
    broom(lib, F, doorX + (doorX > 0 ? -1.15 : 1.15), floorY - 0.3, bd / 2 + 0.55, -0.3);
    hat(lib, F, off * (bw / 2 - 0.3), 1.75, bd / 2 + 0.2, 1.35);
    basket(lib, rr, F, doorX + (doorX > 0 ? 1.0 : -1.0), yard(doorX, front + 0.4), front + 0.45, hex('#5f8a2c'), false, 1.05);

    // a side yard: washing, or a kitchen patch
    const sx = side * (w / 2 + 1.5);
    const sp = F.at(sx, 0, -0.5), sa = F.at(sx, 0, -2.2), sb = F.at(sx, 0, 1.2);
    if ([sp, sa, sb].every((p) => free(p.x, p.z, i))) {
      if (i % 2 === 0) {
        laundry(lib, rr, F, sx, -0.5, 3.0, Math.PI / 2, yard(sx, -0.5));
        basket(lib, rr, F, sx - side * 0.2, yard(sx, 1.5), 1.55, WHITE);
      } else {
        for (let k = 0; k < 3; k++) for (let j = 0; j < 7; j++) {
          const lx = sx + (k - 1) * 0.55, lz = -1.8 + j * 0.45, p = F.at(lx, 0, lz);
          F.put(k === 1 ? 'negi' : 'greens', { x: lx, y: lib.ground(p.x, p.z) - F.at(0, 0, 0).y, z: lz, yaw: rr.float(0, 6), scale: rr.float(0.7, 1.05) });
        }
        for (let k = 0; k < 4; k++) F.box(0.36, 0.1, 3.2, mat.soil, sx + (k - 1.5) * 0.55, yard(sx, -0.5) - 0.06, -0.45);
      }
    }

    // fence or stone wall around the yard, open at the door
    const fz = d / 2 + 2.3, hw = w / 2 + 0.7;
    // a yard with a chopping block is wide enough on that side to hold the block and the woodcutter
    const chops = i % 4 === 1 || i === 0;
    const hwOff = chops ? Math.max(hw, bw / 2 + 2.9) : hw, hwL = off < 0 ? hwOff : hw, hwR = off > 0 ? hwOff : hw;
    const left = [F.at(-hwL, 0, -d / 2 + 0.5), F.at(-hwL, 0, fz), F.at(doorX - 1.3, 0, fz)];
    const right = [F.at(doorX + 1.3, 0, fz), F.at(hwR, 0, fz), F.at(hwR, 0, -d / 2 + 0.5)];
    for (const line of [left, right]) for (const run of runs(line, i)) { if (i % 3 === 2) drystone(lib, rr, run); else bambooFence(lib, rr, run); }

    // stepping stones from the door to the road
    const from = F.at(doorX, 0, front + 0.75);
    let best = null;
    for (const road of layout.roads) {
      if (road.kind !== 'path') continue;
      for (let k = 0; k + 1 < road.pts.length; k++) {
        const [ax, az] = road.pts[k], [bx, bz] = road.pts[k + 1];
        const t = Math.max(0, Math.min(1, ((from.x - ax) * (bx - ax) + (from.z - az) * (bz - az)) / ((bx - ax) ** 2 + (bz - az) ** 2)));
        const x = ax + (bx - ax) * t, z = az + (bz - az) * t, dist = Math.hypot(x - from.x, z - from.z);
        if (!best || dist < best.dist) best = { x, z, dist, edge: road.width / 2 };
      }
    }
    const out = F.at(doorX, 0, fz + 0.6);
    if (best && best.dist < 34) {
      const k = Math.max(0, 1 - best.edge / Math.max(best.dist, 0.1));
      const end = [from.x + (best.x - from.x) * k, from.z + (best.z - from.z) * k];
      let wet = false;
      for (let t = 0; t <= 1; t += 0.05) if (layout.waterAt(out.x + (end[0] - out.x) * t, out.z + (end[1] - out.z) * t, 0.3)) wet = true;
      if (!wet) stepping(lib, rr, [[from.x, from.z], [out.x, out.z], end]);
    } else stepping(lib, rr, [[from.x, from.z], [out.x, out.z]]);

    // people
    const yawOf = (k) => rr.float(-k, k);
    F.spot('sit', spare[3] ?? spare[0] + 0.9, floorY, front - 0.12, yawOf(0.3), { pose: 'sit' });
    if (i % 2 === 0) F.spot('sit', (spare[3] ?? spare[0] + 0.9) + 0.62, floorY, front - 0.12, yawOf(0.3), { pose: 'sit' });
    F.spot('sweep', doorX + 0.6, yard(doorX, front + 1.4), front + 1.4, yawOf(3));
    if (i % 3 === 0) F.spot('cat', spare[2] ?? 0, floorY, vz + 0.1, yawOf(3));
    if (i === 3 || i === 6) F.spot('cat', off * (bw / 2 + 0.52), 6 * 0.146 + 0.3, -0.35, yawOf(3));
    if (chops) {
      // chopping block with an axe
      const lx = off * (bw / 2 + 1.5), lz = bd / 2 - 0.4, y = yard(lx, lz);
      F.add(geo.cylinder(0.27, 0.3, 0.46, 10), mat.wood, { x: lx, y: y - 0.02, z: lz, color: WOOD.light });
      F.rod([lx, y + 0.45, lz], [lx + 0.34, y + 0.92, lz + 0.1], 0.022, mat.wood, { color: WOOD.pale });
      F.box(0.13, 0.17, 0.035, mat.plain, lx, y + 0.42, lz, { roll: -0.6, color: [0.09, 0.09, 0.1] });
      for (let k = 0; k < 6; k++) F.put('log', { x: lx + rr.float(-0.6, 0.6), y: y + 0.08, z: lz + rr.float(0.4, 0.9), yaw: rr.float(0, 6), pitch: rr.float(0, 6), scale: [0.45, 0.08, 0.08] });
      F.spot('woodwork', lx + off * 0.7, y, lz, -off * Math.PI / 2);
    }
    if (i === 1 || i === 7) {
      const t = F.sub(doorX + 2.2, 0, front + 1.5, 0), y = yard(doorX + 2.2, front + 1.5);
      const B = bench(lib, t, 0, 0, 0.2, 1.5, y);
      teaTray(lib, rr, B, -0.1, 0.446, 0);
      B.spot('tea', 0.55, 0.45, 0, 0, { pose: 'sit' });
    }
    if (i % 4 === 0) {
      teaTray(lib, rr, F, spare[1] ?? 0, floorY, vz + 0.12);
      F.spot('tea', (spare[1] ?? 0) - 0.6, floorY, front - 0.15, 0.2, { pose: 'sit' });
    }
    // chimney smoke
    if ([0, 1, 3, 5, 6, 8].includes(i)) steam(0, h.smoke.x, h.smoke.y - 0.35, h.smoke.z, 22, { size: 0.34, rise: 6.5, life: 8.5 });
  });

  // ---------- storehouse, shed ----------
  kura(lib, rng('village-kura'), -229, -33, 0.4);
  shed(lib, rng('village-shed'), -251, -23, 0.8);
  {
    const F = lib.frame(-229, lib.ground(-229, -33), -33, 0.4);
    F.spot('carry', 0, 0.2, 3.7, Math.PI);
  }

  // ---------- gathering places ----------
  teaHouse(lib, rng('village-tea'), layout.villagePads[layout.villagePads.length - 1], steam);
  const onsen = new THREE.MeshStandardMaterial({ color: new THREE.Color(0.09, 0.27, 0.24), roughness: 0.12, metalness: 0.25, envMap: ctx.scene.environment || null, envMapIntensity: 1.0 });
  onsen.name = 'village-onsen';
  bathHouse(lib, rng('village-bath'), -197, -85, 0.2, steam, onsen);
  mill(lib, rng('village-mill'), ctx, steam);
  const festivalLoop = festival(lib, rng('village-festival'), -195, 11, steam);
  shrine(lib, rng('village-shrine'), -238, 59, Math.PI / 2);
  jizoRow(lib, rng('village-jizo'), -171, -13.8, 0);
  well(lib, rng('village-well'), -223.5, 6.5, 0.3);

  // ---------- bridges and stepping stones over the village waters ----------
  const bridges = layout.bridges.filter((b) => b.kind === 'village');
  for (const b of bridges) {
    const parts = lib.arch.archedBridge(b.a, b.b, { width: b.width, waterY: b.waterLevel, rail: mat.wood, deck: mat.wood });
    world.parts(parts, {});
  }
  for (const [x, z, level, width] of [[-179.7, -74, 6.75, 3.8], [-174.1, 22, 3.18, 4.0]]) {
    const n = 7;
    for (let i = 0; i <= n; i++) {
      const px = x - width / 2 - 0.7 + ((width + 1.4) * i) / n;
      const bank = i === 0 || i === n;
      world.put('flat', { x: px, y: bank ? lib.ground(px, z) + 0.04 : level + 0.02, z: z + (i % 2 ? 0.14 : -0.14), scale: [0.38, bank ? 0.1 : 0.16, 0.34], yaw: r.float(0, 6) });
    }
    lib.claimLine([x - width / 2 - 1, z], [x + width / 2 + 1, z], 1.2);
  }

  // ---------- fields ----------
  terraces(lib, rng('village-paddy'), ctx, steam);
  plots(lib, rng('village-plots'), layout.fields);

  // ---------- carp streamers over the terraces, ducks by the mill ----------
  carpStreamers(lib, ctx, -224.6, 110, 10.4);
  {
    const level = (z) => layout.waterAt(z < -32 ? -184 : -184 + ((z + 32) / 24) * 2, z)?.level ?? 5.8;
    ducks(lib, ctx, [[-184.6, -36.1, 0.5], [-184.9, -37.2, 0.9], [-184.6, -27.2, -2.4], [-184.9, -26.0, -2.0], [-184.2, -43.2, 0.2], [-183.8, -44.4, 0.4]], level);
  }

  // ---------- a few low walls by the lanes, a roadside lantern or two ----------
  {
    const rr = rng('village-lanes');
    const walls = [[[-224, -38], [-206, -37.5]], [[-258, -7], [-257, 19]], [[-193, 36], [-187, 26]], [[-224, -55], [-222, -78]]];
    for (const line of walls) for (const run of runs(line.map(([x, z]) => vec(x, 0, z)), -1)) drystone(lib, rr, run, 0.58);
    for (const [x, z] of [[-166, -10.5], [-206.5, 5.5], [-228.5, 30], [-153.5, -46.5]]) {
      if (layout.roadDistance(x, z).edge < 0.2) continue;
      const F = lib.frame(x, lib.ground(x, z), z, 0.3);
      F.parts(lib.arch.stoneLantern({ h: 1.6 }));
      F.glow(0, 0, 0, 1.8);
      F.claim(0, 0, 0.9, 0.9, 0, 'prop');
    }
  }

  // ---------- straw ricks left from last autumn's harvest ----------
  {
    const rr = rng('village-ricks');
    const rick = geo.lathe([[0.66, 0], [0.84, 0.28], [0.86, 0.7], [0.72, 1.12], [0.46, 1.55], [0.18, 1.92], [0.07, 2.02], [0.12, 2.12], [0.001, 2.22]], 13);
    for (const [x, z, k] of [[-229, -15, 1], [-227, -17.5, 0.8], [-251, 29, 1.05], [-205, -75, 0.95], [-207.5, -76.5, 0.75], [-238, -57, 1], [-186, 46, 0.9], [-222, 48, 1.05], [-224.5, 46.5, 0.8], [-170, -36, 0.85]]) {
      if (!free(x, z)) continue;
      const F = lib.frame(x, lib.ground(x, z) - 0.05, z, rr.float(0, 6.3));
      F.add(rick, mat.thatch, { scale: [k * rr.float(0.95, 1.08), k, k], color: [1.7, 1.45, 0.95] });
      F.rod([0, 0, 0], [0.05, 2.55 * k, 0], 0.045, mat.wood, { color: WOOD.old });
      for (const [rad, h] of [[0.875, 0.5], [0.66, 1.24]]) F.add(geo.cylinder(rad, rad + 0.03, 0.06, 13, { open: true }), mat.thatch, { y: h * k, scale: k, color: [0.8, 0.6, 0.34] });
      F.claim(0, 0, 2.2 * k, 2.2 * k, 0, 'prop');
    }
  }

  // ---------- where people walk, carry, fly kites ----------
  /** height of the walking surface, following the village bridges */
  const surface = (x, z) => {
    for (const b of bridges) {
      const dx = b.b[0] - b.a[0], dz = b.b[2] - b.a[2], len2 = dx * dx + dz * dz;
      const k = ((x - b.a[0]) * dx + (z - b.a[2]) * dz) / len2;
      if (k < 0 || k > 1) continue;
      if (Math.abs((x - b.a[0]) * dz - (z - b.a[2]) * dx) / Math.sqrt(len2) > b.width / 2 + 0.4) continue;
      return b.a[1] + (b.b[1] - b.a[1]) * k + Math.sin(Math.PI * k) * Math.max(0.6, Math.sqrt(len2) * 0.09) + 0.12;
    }
    return lib.ground(x, z) + 0.02;
  };
  const along = (pts, step = 1.4) => {
    const out = [];
    for (let e = 0; e + 1 < pts.length; e++) {
      const [ax, az] = pts[e], [bx, bz] = pts[e + 1], n = Math.max(1, Math.round(Math.hypot(bx - ax, bz - az) / step));
      for (let i = 0; i < n; i++) { const x = ax + ((bx - ax) * i) / n, z = az + ((bz - az) * i) / n; out.push(vec(x, surface(x, z), z)); }
    }
    const [x, z] = pts[pts.length - 1];
    out.push(vec(x, surface(x, z), z));
    return out;
  };
  const walk = (pts, extra = {}) => ctx.spots.add({ type: 'walk', path: along(pts), loop: false, ...extra });
  walk([[-120, -28], [-160, -14], [-190, -6], [-214, 4], [-232, 24], [-232, 52]], { width: 3.2 });
  walk([[-190, -6], [-179, -30], [-167, -46], [-161, -49]], { width: 2 }); // stops short: a parasol at the door hides the tea house
  walk([[-171, 60], [-200, 56], [-232, 52]], { width: 2 });
  walk([[-150, -2], [-166, 30], [-171, 60]], { width: 2.8 });
  walk([[-212, -15], [-224, -18], [-228, -4], [-219, 2], [-205, 0]], { width: 1.4 });
  walk([[-222, -54], [-224, -42], [-219, -32], [-205, -16], [-196, -9]], { width: 1.4 });
  ctx.spots.add({ type: 'walk', path: festivalLoop.map((p) => vec(...p)), loop: true, width: 1.6, festival: true });

  const carry = (pts) => ctx.spots.add({ type: 'carry', path: along(pts, 1.2), loop: false });
  carry([[-222, 7.6], [-214, 8], [-206, 12]]);
  carry([[-224.5, 8], [-228, 18], [-232, 30], [-232, 44]]);
  carry([[-190.5, -26], [-194, -16], [-201, -5]]);
  ctx.spots.add({ type: 'carry', position: [-222.2, lib.ground(-222.2, 7.3), 7.3], yaw: -2.1, pose: 'draw' });

  for (const [x, z, yaw] of [[-190.5, 29, 1.2], [-187, 34, 1.5], [-240, 152, 1.4], [-262, -80, 1.2]]) ctx.spots.add({ type: 'kite', position: [x, lib.ground(x, z), z], yaw });

  // ---------- keep the good views open ----------
  ctx.footprints.add({ x: -195, z: 11, r: 7.8 }, 'prop'); // trodden festival ground, no grass
  // no bank boulders between the water-wheel view and the mill (village plants both banks itself)
  ctx.footprints.add({ x: -180.8, z: -37.2, r: 2.2 }, 'lot');
  ctx.footprints.add({ pts: [[-187.1, -46], [-186.9, -34.5]], width: 2 }, 'lot');
  ctx.footprints.add({ pts: [[-182, -46], [-181.8, -37]], width: 1.6 }, 'lot');
  // 'tree' claims hold the cherries back without stripping grass and flowers
  for (const [x, z, rad] of [[-195, 11, 9], [-185.5, -29, 4], [-181, -26, 3.5], [-189.5, -79, 4], [-148, -50, 4], [-232, 60, 3], [-190.5, 29, 3], [-240, 152, 3], [-262, -80, 3], [-180.6, -41.5, 3.5], [-178.2, -37.5, 3.5], [-176.8, -32.5, 3.5]]) ctx.footprints.add({ x, z, r: rad }, 'tree');

  // ---------- out ----------
  smoke.build();
  lib.flush();
}
