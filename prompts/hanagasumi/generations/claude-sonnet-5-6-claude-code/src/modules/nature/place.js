// Species set-up and where every tree stands: avenues, canals, lake shore, lawns, the torii path,
// gardens, city pockets, meadow groves, the rim, the islets, the bamboo grove and the mountain forest.
import * as THREE from 'three';
import { sakuraTree, weepingTree, pineTree, mapleTree, forestTree, bambooCulm } from './trees.js';
import { turfCaps } from './underside.js';

const DEEP = [0.86, 0.66, 0.78], LIGHT = [1.05, 1.02, 1.0];

export function createSpecies(grove, mats) {
  const bloom = { wood: mats.bark, leaf: mats.blossom, dist: [52, 140] };
  const sk = (seed, o) => sakuraTree(seed, {
    trunkH: 2.3, trunkR: 0.36, limbs: 5, limbLen: 3.7, secLen: 1.9, elev: [0.32, 0.9], droop: 0.45, leader: 2.5,
    fill: 34, rects: ['blossomA', 'blossomB', 'blossomA'], sprays: [0, 0, 1], cardSize: [0.68, 0.98], perAnchor: [4, 6], deep: DEEP, light: LIGHT, ...o,
  });
  grove.register('yoshinoA', sk(3, {}), bloom);
  grove.register('yoshinoB', sk(11, { trunkH: 2.7, limbs: 4, limbLen: 4.1, elev: [0.45, 1.0], leader: 3.0, rects: ['blossomA', 'blossomA', 'blossomB'], sprays: [0, 1, 1] }), bloom);
  grove.register('yama', sk(23, { trunkH: 3.0, trunkR: 0.3, limbs: 4, limbLen: 3.4, secLen: 1.8, elev: [0.6, 1.15], droop: 0.2, leader: 3.4, rects: ['yama', 'yama', 'blossomC'], edgeRect: 'yama', sprays: [3, 3, 1], fill: 22, deep: [0.9, 0.76, 0.82], cardSize: [0.7, 0.95] }), bloom);
  grove.register('yae', sk(37, { trunkH: 1.9, limbs: 5, limbLen: 3.0, secLen: 1.6, elev: [0.35, 0.85], leader: 1.8, rects: ['yae', 'yae', 'blossomB'], sprays: [2, 2, 0], fill: 28, deep: [0.88, 0.62, 0.76], cardSize: [0.64, 0.9] }), bloom);

  const wk = (seed, o) => weepingTree(seed, {
    trunkH: 3.3, trunkR: 0.44, limbs: 6, reach: 3.6, rise: 2.3, strands: 230, maxLen: 5.6, clear: [0.7, 2.4], width: 0.62, sway: 0.34,
    strip: 'weep', rects: ['blossomA', 'blossomB'], sprays: [0, 0, 1], cardSize: 0.82, capCards: 6, deep: DEEP, light: LIGHT, ...o,
  });
  grove.register('shidareA', wk(5, {}), bloom);
  grove.register('shidareB', wk(17, { trunkH: 2.7, limbs: 5, reach: 3.0, rise: 1.9, strands: 180, maxLen: 4.4, deep: [0.88, 0.6, 0.72], light: [1.03, 0.9, 0.93] }), bloom);
  grove.register('willow', weepingTree(29, {
    trunkH: 2.8, trunkR: 0.34, limbs: 6, reach: 2.6, rise: 2.2, strands: 170, maxLen: 5.2, clear: [0.5, 1.8], width: 0.42, sway: 0.46,
    strip: 'willow', rects: ['broad'], cardSize: 0.75, capCards: 4, deep: [0.45, 0.62, 0.36], light: [0.74, 0.94, 0.44],
  }), { wood: mats.bark, leaf: mats.leaf, dist: [50, 130] });

  const pine = { wood: mats.barkPine, leaf: mats.leaf, dist: [46, 125] };
  grove.register('pineA', pineTree(2, { height: 7.5, trunkR: 0.34, bend: 0.8, lean: 0.4, spread: 1.0, tint: [0.86, 1.0, 0.92] }), pine);
  grove.register('pineB', pineTree(9, { height: 6.2, trunkR: 0.3, bend: 1.0, lean: 2.2, spread: 1.05, tint: [0.92, 1.02, 0.84] }), pine);
  grove.register('pineC', pineTree(14, { height: 4.2, trunkR: 0.24, bend: 0.9, lean: 0.7, spread: 0.82, tint: [0.95, 1.08, 0.86] }), pine);

  const maple = { wood: mats.bark, leaf: mats.leaf, dist: [40, 110] };
  grove.register('mapleRed', mapleTree(4, { height: 3.6, tint: [0.56, 0.055, 0.045] }), maple);
  grove.register('mapleOrange', mapleTree(8, { height: 3.2, tint: [0.72, 0.19, 0.035] }), maple);
  grove.register('mapleGreen', mapleTree(15, { height: 3.4, tint: [0.3, 0.46, 0.07] }), maple);

  // forest canopy for the slopes
  const forestLeaf = { wood: mats.barkPine, leaf: mats.leaf, dist: [95] };
  grove.register('fBroad', forestTree(1, { rect: 'broad', crownY: 3.0, rx: 3.1, ry: 2.7, trunkR: 0.15, cards: 42, size: 1.75, tint: [0.42, 0.56, 0.14] }), forestLeaf);
  grove.register('fFresh', forestTree(2, { rect: 'broad', crownY: 2.7, rx: 2.8, ry: 2.7, trunkR: 0.13, cards: 38, size: 1.7, tint: [0.68, 0.72, 0.18] }), forestLeaf);
  grove.register('fDark', forestTree(3, { rect: 'broad', crownY: 3.3, rx: 3.2, ry: 3.1, trunkR: 0.16, cards: 44, size: 1.85, tint: [0.2, 0.34, 0.16] }), forestLeaf);
  grove.register('fCedar', forestTree(4, { rect: 'cedar', cone: true, crownY: 4.6, rx: 2.9, ry: 4.4, trunkR: 0.17, tint: [0.13, 0.27, 0.17] }), forestLeaf);
  grove.register('fSakura', forestTree(5, { rect: 'blossomA', crownY: 2.9, rx: 3.0, ry: 2.5, trunkR: 0.14, cards: 54, size: 1.3, tint: [1.0, 0.94, 0.98] }), { wood: mats.bark, leaf: mats.blossom, dist: [95] });

  const bamboo = { wood: mats.culm, leaf: mats.leaf, dist: [62] };
  grove.register('bambooA', bambooCulm(1, { height: 12.5, tint: [0.86, 1.02, 0.6] }), bamboo);
  grove.register('bambooB', bambooCulm(2, { height: 10.5, tint: [0.94, 1.05, 0.55] }), bamboo);
  grove.register('bambooC', bambooCulm(3, { height: 14, tint: [0.72, 0.92, 0.6] }), bamboo);
}

/** Polyline sampled every `step` metres: [{x, z, tx, tz, s}]. */
function walkLine(pts, step) {
  const out = [];
  let carried = 0, s = 0;
  for (let i = 0; i + 1 < pts.length; i++) {
    const a = pts[i], b = pts[i + 1];
    const ax = a[0], az = a[a.length === 3 ? 2 : 1], bx = b[0], bz = b[b.length === 3 ? 2 : 1];
    const len = Math.hypot(bx - ax, bz - az);
    if (len < 1e-4) continue;
    const tx = (bx - ax) / len, tz = (bz - az) / len;
    let d = carried;
    for (; d < len; d += step) out.push({ x: ax + tx * d, z: az + tz * d, tx, tz, s: s + d });
    carried = d - len;
    s += len;
  }
  return out;
}

const PALE = [[1, 1, 1], [1.05, 1.04, 1.02], [1.02, 0.9, 0.93], [1.0, 0.85, 0.89], [1.06, 0.99, 0.97], [0.97, 0.94, 0.98]];
// a whole knot of trees shares one of these, from near white to deep rose
const TINTS = [[1.16, 1.2, 1.15], [1.14, 1.16, 1.12], [1.05, 1.02, 1.0], [1.02, 0.9, 0.94], [1.0, 0.82, 0.89], [0.99, 0.8, 0.87]];

export function plantAll(ctx, grove) {
  const { layout, footprints, rng, kit } = ctx;
  const r = rng('planting');
  const blossoms = []; // every broad cherry: petals, carpets, spots
  const pines = [];

  const groundAt = (x, z) => layout.heightAt(x, z);
  const steep = (x, z, d = 1.3) => {
    const h = groundAt(x, z);
    return Math.max(Math.abs(groundAt(x + d, z) - h), Math.abs(groundAt(x - d, z) - h), Math.abs(groundAt(x, z + d) - h), Math.abs(groundAt(x, z - d) - h));
  };
  const landOk = (x, z, edge = 2) => {
    if (!layout.isLand(x, z)) return false;
    const rd = layout.rimDistance(x, z);
    return !(rd > -0.6 && rd < edge);
  };

  /** Try to plant one tree. opts: clear (free radius), spacing (to other trees), ignore, slope, scale. */
  function plant(kind, x, z, { scale = 1, clear = 0.7, spacing = 3.6, ignore = ['road', 'plaza'], slope = 1.3, sink = 0.12, color, yaw, record = true, force = false } = {}) {
    if (!force) {
      // nothing crowds the ancient tree
      if (Math.hypot(x - layout.GIANT_SAKURA.x, z - layout.GIANT_SAKURA.z) < 34) return null;
      if (!landOk(x, z) || steep(x, z) > slope) return null;
      if (footprints.blocked(x, z, clear, { ignore })) return null;
      if (spacing && footprints.blocked(x, z, spacing, { only: ['tree'] })) return null;
      if (layout.waterAt(x, z, 0.35)) return null;
    }
    const y = groundAt(x, z) - sink;
    const item = grove.add(kind, { x, y, z, yaw: yaw ?? r.float(0, 6.28), scale, color: color ?? (/yoshino|yama|yae|shidare|fSakura/.test(kind) ? r.pick(PALE) : [r.float(0.88, 1.1), r.float(0.9, 1.1), r.float(0.9, 1.08)]) });
    footprints.add({ x, z, r: 0.45 * scale }, 'tree');
    if (record && /yoshino|yama|yae|shidare/.test(kind)) blossoms.push({ x, y: y + sink, z, scale, kind, radius: item.reach, height: grove.kinds.get(kind).species.height * scale });
    if (/pine/.test(kind)) pines.push({ x, y, z, scale });
    return item;
  }

  const broad = () => r.pick(['yoshinoA', 'yoshinoB', 'yoshinoA', 'yoshinoB', 'yama', 'yae']);

  // ----- 1. the planned lines: canals, avenue, lake shore, temple road, village road, quay willows -----
  for (const line of layout.plantLines) {
    const pts = layout.smoothPath(line.pts, line.spacing);
    pts.forEach(([x0, z0], i) => {
      const x = x0 + r.float(-0.7, 0.7), z = z0 + r.float(-0.7, 0.7);
      if (line.kind === 'willow') { plant('willow', x, z, { scale: r.float(0.85, 1.1), clear: 0.5 }); return; }
      let kind = r.pick(['yoshinoA', 'yoshinoB']), scale = r.float(0.7, 1.3);
      if (r.chance(0.13)) return;
      if (/canal/.test(line.name)) { kind = r.pick(['yoshinoA', 'yoshinoB', 'shidareB', 'yoshinoA']); scale = r.float(0.72, 0.95); }
      if (line.name === 'avenue') { kind = i % 5 === 2 ? 'yae' : r.pick(['yoshinoA', 'yoshinoB']); scale = r.float(0.74, 0.88); }
      if (line.name === 'lake-shore') {
        // the shore billows: thick stands, then a gap that lets the water through
        const swell = kit.noise.noise2(x / 19 + 2.7, z / 19);
        if (swell < -0.2 && x < -8) return; // no gaps by the quay, where the stalls go
        kind = r.pick(['yoshinoA', 'yoshinoB', 'shidareA', 'yoshinoB', 'yama']);
        scale = Math.max(0.62, 1.0 + swell * 0.75) * r.float(0.82, 1.2);
        if (swell > 0.16) plant(r.pick(['yoshinoA', 'yae', 'yama']), x + r.float(-4.5, 4.5), z + r.float(-4.5, 4.5), { scale: scale * r.float(0.55, 0.75), clear: 0.55, spacing: 1.8 });
      }
      if (line.name === 'temple') { kind = r.pick(['yoshinoA', 'yae', 'shidareB']); }
      if (line.name === 'village') { kind = r.pick(['yama', 'yoshinoA', 'yoshinoB']); scale = r.float(0.8, 1.1); }
      plant(kind, x, z, { scale, clear: 0.55, spacing: 3 });
    });
  }

  // ----- 2. feature trees: hand-placed so the named views and gardens have something to look at -----
  const features = [
    // pagoda court corners
    ['shidareA', 57, -47, 1.05], ['shidareB', 99, -47, 0.9], ['shidareA', 56.5, -89, 0.95], ['yoshinoB', 100, -88, 1.0],
    // temple garden and koi pond
    ['shidareA', -122, -66, 1.25], ['shidareB', -60, -118, 1.05], ['yae', -62, -66, 1.0], ['yoshinoA', -86, -74, 0.9], ['shidareB', -59, -84, 0.95],
    // tea house
    ['shidareA', -138, -52, 1.0], ['yoshinoB', -161, -66, 1.05],
    // market plaza corners
    ['yoshinoA', 113, 41.5, 0.8], ['yae', 146.5, 41.5, 0.8], ['shidareB', 113, 69.5, 0.7], ['yoshinoB', 146.5, 69.5, 0.8],
    // foot of the torii path
    ['shidareA', -2, -84, 1.1], ['yoshinoB', -20, -74, 1.0],
    // harbour and lake ends
    ['shidareA', -8, 146, 1.2], ['yoshinoA', 12, 150, 1.0], ['shidareB', -152, 34, 1.05], ['shidareA', -44, 8, 1.1],
  ];
  for (const [kind, x, z, scale] of features) plant(kind, x, z, { scale, clear: 0.5, spacing: 2 });

  // ----- 3. hanami lawns: stands of blossom round each, open between them -----
  for (const lawn of layout.HANAMI_LAWNS) {
    const n = Math.round(lawn.r * 0.62);
    const stands = 3 + r.int(0, 1), a0 = r.float(0, 6.28);
    for (let i = 0; i < n; i++) {
      const s = i % stands;
      const a = a0 + (s / stands) * 6.283 + r.float(-0.42, 0.42), d = lawn.r * r.float(0.84, 1.24);
      const tall = i < stands;
      plant(i % 4 === 1 ? 'shidareA' : broad(), lawn.x + Math.cos(a) * d, lawn.z + Math.sin(a) * d, { scale: tall ? r.float(1.2, 1.45) : r.float(0.62, 1.05), spacing: tall ? 3.4 : 2.4, color: r.pick(TINTS) });
    }
    plant('yoshinoB', lawn.x + r.float(-3, 3), lawn.z + r.float(-3, 3), { scale: 1.3, spacing: 6 });
  }

  // ----- 4. torii path and shrine grounds -----
  for (const p of walkLine(layout.toriiPath, 6.4)) {
    for (const side of [1, -1]) {
      if (r.chance(0.3)) continue;
      const off = side * r.float(4.6, 7.4);
      const x = p.x - p.tz * off + r.float(-1, 1), z = p.z + p.tx * off + r.float(-1, 1);
      plant(r.chance(0.2) ? 'shidareB' : r.pick(['yama', 'yoshinoA', 'yae', 'yoshinoB']), x, z, { scale: r.float(0.68, 0.95), slope: 2.6, spacing: 3.6, sink: 0.45 });
    }
  }
  {
    const s = layout.SHRINE;
    for (let i = 0; i < 16; i++) {
      const a = (i / 16) * 6.283 + r.float(-0.15, 0.15), d = s.r * r.float(0.84, 1.18);
      const x = s.x + Math.cos(a) * d, z = s.z + Math.sin(a) * d;
      if (Math.sin(a) > 0.75) continue; // keep the approach open
      plant(i % 3 === 0 ? 'shidareA' : i % 5 === 1 ? 'pineA' : r.pick(['yoshinoA', 'yama', 'yae']), x, z, { scale: r.float(0.8, 1.1), slope: 2.4, ignore: ['road'], sink: 0.35 });
    }
  }

  // ----- 5. the slopes behind the ancient tree and the southern meadows: groves -----
  const groves = [
    [-160, 196, 30, 14], [-136, 232, 30, 12], [-58, 252, 28, 12], [-20, 214, 28, 14], [-178, 150, 12, 5], [-128, 168, 24, 9],
    [-30, 186, 20, 9], [2, 252, 24, 10], [70, 236, 34, 16], [118, 206, 26, 10], [150, 214, 30, 13], [196, 202, 24, 9],
    [88, 268, 20, 7], [-102, 262, 22, 8], [-206, 196, 24, 9], [258, 128, 16, 6], [262, 62, 14, 5], [-262, 58, 8, 3],
    [-128, 24, 26, 10], [-118, -6, 22, 8], [-60, -10, 26, 10], [-20, 4, 16, 6], [-30, -52, 18, 6], [0, -36, 16, 5],
    [-120, -44, 18, 6], [-272, -76, 20, 8], [-150, -98, 24, 9], [-190, -112, 16, 6], [252, -112, 30, 12], [116, -128, 24, 10], [224, -132, 22, 8],
  ];
  // each grove is one or two tight stands, a tall tree at the heart and young ones at the fringe,
  // with open turf between them; a stand keeps to one family: white hill cherry, deep double, or pale
  for (const [cx, cz, rad, n] of groves) {
    const knots = Math.max(1, Math.round(n / 8));
    let left = n;
    const a0 = r.float(0, 6.28);
    for (let k = 0; k < knots; k++) {
      const a = a0 + (k / knots) * 6.283 + r.float(-0.5, 0.5), d = rad * (knots === 1 ? r.float(0, 0.3) : r.float(0.45, 0.95));
      const kx = cx + Math.cos(a) * d, kz = cz + Math.sin(a) * d;
      const family = r.pick(['white', 'pale', 'pale', 'pale', 'deep', 'deep']), weeping = r.chance(0.18);
      const tint = family === 'white' ? TINTS[0] : family === 'deep' ? TINTS[5] : r.pick([TINTS[2], TINTS[3], TINTS[4]]);
      const stand = family === 'white' ? ['yama', 'yama', 'yoshinoB'] : family === 'deep' ? ['yae', 'yae', 'yoshinoA'] : ['yoshinoA', 'yoshinoB'];
      const count = Math.round(left / (knots - k));
      left -= count;
      let placed = 0;
      for (let i = 0; i < count * 7 && placed < count; i++) {
        const b = r.float(0, 6.28), e = (1 + Math.sqrt(placed) * 2.5) * Math.sqrt(r()) + (placed ? 2.1 : 0);
        const x = kx + Math.cos(b) * e, z = kz + Math.sin(b) * e;
        if (Math.hypot(x - layout.GIANT_SAKURA.x, z - layout.GIANT_SAKURA.z) < 37) continue;
        const roll = r();
        const kind = weeping && placed % 3 === 1 ? (roll < 0.6 ? 'shidareA' : 'shidareB') : roll < 0.07 ? r.pick(['pineA', 'pineC']) : r.pick(stand);
        const scale = placed === 0 ? r.float(1.3, 1.7) : r.float(0.55, 1.12) * (1 - 0.2 * Math.min(1, e / 12)) + 0.06;
        const color = /pine/.test(kind) ? undefined : tint.map((c) => c * r.float(0.95, 1.05));
        if (plant(kind, x, z, { scale, spacing: 1.9, ignore: [], clear: 1.2, color })) placed++;
      }
    }
  }

  // ----- 6. city pockets: every gap between the houses gets something green or pink -----
  let pockets = 0;
  for (let i = 0; i < 9000 && pockets < 150; i++) {
    const x = r.float(14, 292), z = r.float(-118, 208);
    if (!layout.pointInPolygon(x, z, layout.CITY_ZONE)) continue;
    const roll = r();
    const kind = roll < 0.5 ? r.pick(['yoshinoA', 'yae', 'yoshinoB', 'yama']) : roll < 0.62 ? 'shidareB' : roll < 0.74 ? 'pineC' : roll < 0.84 ? r.pick(['mapleRed', 'mapleGreen', 'mapleOrange']) : r.pick(['yae', 'yoshinoA']);
    if (plant(kind, x, z, { scale: r.float(0.56, 0.82), clear: 1.7, spacing: 6.5, ignore: [], slope: 0.5 })) pockets++;
  }

  // ----- 7. village yards and the western fields -----
  let yards = 0;
  for (let i = 0; i < 2500 && yards < 60; i++) {
    const x = r.float(-286, -148), z = r.float(-100, 70);
    if (!layout.pointInPolygon(x, z, layout.VILLAGE_ZONE)) continue;
    const roll = r();
    const kind = roll < 0.5 ? r.pick(['yama', 'yoshinoA', 'yoshinoB']) : roll < 0.62 ? 'shidareB' : roll < 0.72 ? 'mapleGreen' : roll < 0.9 ? r.pick(['pineA', 'pineC']) : 'yae';
    if (plant(kind, x, z, { scale: r.float(0.7, 1.05), clear: 2.4, spacing: 7, ignore: [] })) yards++;
  }

  // ----- 8. garden pines and maples -----
  const garden = [
    ['pineB', -128, -96, 1.0], ['pineC', -90, -66, 1.0], ['pineA', -130, -118, 1.1], ['pineC', -84, -92, 0.8], ['pineB', -58, -98, 0.9], ['pineA', -120, -124, 1.0],
    ['pineC', -63, -79, 0.75], ['mapleRed', -82, -80, 0.9], ['mapleOrange', -64, -90, 0.8], ['mapleGreen', -78, -62, 0.9], ['mapleRed', -112, -64, 1.0], ['mapleRed', -52, -72, 1.0],
    ['mapleRed', -74, -188, 1.1], ['mapleOrange', -40, -196, 1.0], ['mapleRed', -58, -202, 1.2], ['mapleRed', -144, -68, 0.9], ['mapleOrange', -163, -48, 0.85],
    ['pineA', 138, -55, 1.1], ['pineB', 207, -56, 1.2], ['pineA', 209, -90, 1.0], ['pineB', 136, -92, 1.0], ['pineA', 207, -114, 1.2], ['pineC', 178, -50, 0.9], ['pineC', 143, -53, 0.9],
    ['pineB', 58, -100, 1.0], ['pineA', 100, -104, 1.1], ['pineB', -16, -92, 0.9], ['pineA', -244, -108, 1.1], ['pineB', -228, -128, 1.0], ['pineC', -250, -124, 1.0],
  ];
  for (const [kind, x, z, scale] of garden) plant(kind, x, z, { scale, clear: 0.6, spacing: 2, ignore: ['road', 'plaza'], slope: 2.4 });
  for (let i = 0; i < 34; i++) {
    const a = (i / 34) * 6.283;
    const x = 172 + Math.cos(a) * r.float(36, 46), z = -86 + Math.sin(a) * r.float(32, 40);
    plant(r.chance(0.55) ? r.pick(['yoshinoA', 'yoshinoB', 'yae']) : r.pick(['pineA', 'pineC', 'mapleGreen']), x, z, { scale: r.float(0.75, 1.1), slope: 1.6, clear: 1, spacing: 4.5, ignore: [] });
  }

  // ----- 9. willows beside the river and the village stream -----
  for (const river of layout.rivers) {
    if (river.name === 'outflow') continue;
    for (const p of walkLine(river.pts.map((q) => [q[0], q[1]]), 15)) {
      if (p.z < -108) continue;
      const side = r.sign(), off = side * r.float(7, 9);
      const x = p.x - p.tz * off, z = p.z + p.tx * off;
      plant(river.name === 'river' && r.chance(0.35) ? 'shidareB' : 'willow', x, z, { scale: r.float(0.75, 1.0), spacing: 4 });
    }
  }
  // the outflow to the waterfall is lined with cherries
  for (const p of walkLine(layout.rivers[1].pts.map((q) => [q[0], q[1]]), 10)) {
    for (const side of [1, -1]) {
      if (r.chance(0.4)) continue;
      const off = side * r.float(8.5, 12);
      plant(r.pick(['yoshinoA', 'shidareA', 'yoshinoB', 'pineB']), p.x - p.tz * off, p.z + p.tx * off, { scale: r.float(0.8, 1.15), spacing: 5, ignore: ['road'] });
    }
  }

  // ----- 10. the rim: leaning pines and weeping cherries over the edge -----
  {
    const ring = layout.smoothPath(layout.outline, 13, true);
    for (let i = 0; i < ring.length; i++) {
      const [ox, oz] = ring[i];
      const l = Math.hypot(ox, oz);
      const inward = r.float(4.5, 9);
      const x = ox - (ox / l) * inward + r.float(-2, 2), z = oz - (oz / l) * inward + r.float(-2, 2);
      const roll = r();
      if (roll < 0.34) plant(r.pick(['pineB', 'pineA', 'pineB']), x, z, { scale: r.float(0.7, 1.15), spacing: 4, yaw: Math.atan2(oz / l, -ox / l) + r.float(-0.4, 0.4), slope: 2.4, ignore: [] });
      else if (roll < 0.5) plant(r.pick(['shidareA', 'yama', 'yoshinoA']), x, z, { scale: r.float(0.7, 1.05), spacing: 5, slope: 2.4, ignore: [] });
    }
  }

  // the rock headlands the terrain stands off the rim: wind-bent pines, cherries and low scrub,
  // set on the points of their grass caps so nothing floats
  for (const cap of turfCaps(ctx.scene)) {
    // only what stands proud of the island's edge can be seen; the outer ring shows best
    const out = (q) => layout.rimDistance(q.x, q.z) < -1.5;
    const outer = cap.outer.filter(out), inner = cap.inner.filter(out);
    const taken = [];
    const stand = (from, kind, gap, scale, color, lean) => {
      for (let k = 0; k < 16 && from.length; k++) {
        const q = r.pick(from);
        if (taken.some((t) => Math.hypot(q.x - t.x, q.z - t.z) < gap)) continue;
        taken.push(q);
        const l = Math.hypot(q.x, q.z) || 1;
        const yaw = lean ? Math.atan2(q.z / l, -q.x / l) + r.float(-0.4, 0.4) : r.float(0, 6.28);
        // seen from far off, a small dark crown breaks into black flecks: none stands by a waterfall, the rest are lifted
        const green = /^(pine|fDark|fFresh)/.test(kind);
        if (green && layout.falls.some((f) => Math.hypot(q.x - f.x, q.z - f.z) < 65)) return;
        grove.add(kind, { x: q.x, y: q.y - 0.25, z: q.z, yaw, scale, color: green ? color.map((c) => c * 1.7) : color });
        return;
      }
    };
    if (cap.big || r.chance(0.45)) stand(inner.length ? inner : outer, r.pick(['shidareB', 'yama', 'yoshinoA']), 4, cap.big ? r.float(0.95, 1.35) : r.float(0.7, 0.95), r.pick(TINTS), false);
    for (let k = cap.big ? r.int(4, 6) : r.int(1, 2); k > 0; k--) stand(outer, r.pick(['pineB', 'pineB', 'pineA', 'pineC']), 3.4, r.float(0.7, 1.2), [r.float(0.88, 1.08), r.float(0.92, 1.1), r.float(0.9, 1.05)], true);
    for (let k = cap.big ? 7 : 3; k > 0; k--) stand(k % 2 ? outer : inner, r.pick(['fFresh', 'fDark']), 2, r.float(0.32, 0.6), [1, 1, 1], false);
  }

  // ----- 11. the islets -----
  for (const it of layout.ISLETS) {
    if (it.far) continue;
    const pagoda = it.name === 'east';
    if (!pagoda) plant(it.name === 'west' || it.name === 'south' ? 'shidareA' : 'yoshinoB', it.x + r.float(-3, 3), it.z + r.float(-3, 3), { scale: it.r > 28 ? 1.45 : 1.0, force: true });
    const n = Math.round(it.r * 0.42);
    for (let i = 0; i < n * 3; i++) {
      const a = r.float(0, 6.28), d = it.r * r.float(0.42, 0.78);
      const x = it.x + Math.cos(a) * d, z = it.z + Math.sin(a) * d;
      const roll = r();
      plant(roll < 0.35 ? broad() : roll < 0.5 ? 'shidareB' : roll < 0.8 ? r.pick(['pineA', 'pineB', 'pineC']) : 'fFresh', x, z, { scale: r.float(0.7, 1.0), spacing: 6, slope: 2.5, ignore: ['road'] });
    }
  }

  // the far islets get a fringe of forest so they don't read as bare rock
  for (const it of layout.ISLETS) {
    if (!it.far) continue;
    for (let i = 0; i < 46; i++) {
      const a = r.float(0, 6.28), d = it.r * 0.82 * Math.sqrt(r());
      const kind = i % 4 === 0 ? 'fSakura' : r.pick(['fBroad', 'fCedar', 'fDark', 'fFresh']);
      grove.add(kind, { x: it.x + Math.cos(a) * d, y: it.y - 0.6, z: it.z + Math.sin(a) * d, yaw: r.float(0, 6.28), scale: r.float(1.4, 2.6), color: kind === 'fSakura' ? r.pick(PALE) : [1, 1, 1] });
    }
  }

  // ----- 12. bamboo grove with a winding path through it -----
  const bambooPath = [[-160, -112], [-176, -126], [-190, -141], [-208, -140], [-222, -128], [-234, -120]];
  {
    const g = layout.BAMBOO_GROVE;
    const pathDist = (x, z) => Math.min(...bambooPath.slice(1).map((b, i) => layout.segDist(x, z, bambooPath[i][0], bambooPath[i][1], b[0], b[1]).d));
    const step = 2.15;
    for (let gz = -g.r; gz <= g.r; gz += step) {
      for (let gx = -g.r; gx <= g.r; gx += step) {
        const x = g.x + gx + r.float(-0.9, 0.9), z = g.z + gz + r.float(-0.9, 0.9);
        const d = Math.hypot(x - g.x, z - g.z);
        if (d > g.r * (0.92 + 0.14 * kit.noise.noise2(x / 9, z / 9)) || !landOk(x, z, 3)) continue;
        if (pathDist(x, z) < 2.1) continue;
        if (footprints.blocked(x, z, 0.5, { ignore: ['tree'] }) || footprints.blocked(x, z, 0.4, { only: ['tree'] })) continue;
        // tall and short stands, sunlit and shaded, so the grove billows instead of reading as a crop
        const swell = kit.noise.noise2(x / 13 + 7.3, z / 13), shade = kit.noise.noise2(x / 9, z / 9 + 4.1);
        const rim = Math.max(0, d / g.r - 0.6);
        const tone = shade > 0.18 ? [1.45, 1.2, 0.8] : shade < -0.18 ? [0.55, 0.7, 0.9] : [1, 1, 1];
        grove.add(r.pick(['bambooA', 'bambooB', 'bambooC']), { x, y: groundAt(x, z) - 0.1, z, yaw: r.float(0, 6.28), scale: Math.max(0.55, 0.98 + swell * 0.55 - rim * 0.7) * r.float(0.86, 1.14), color: [tone[0] * r.float(0.9, 1.1), tone[1], tone[2] * r.float(0.9, 1.1)] });
      }
    }
    footprints.add({ x: g.x, z: g.z, r: g.r * 0.9 }, 'tree');
  }

  // ----- 13. forest: the mountain, the back of the island and the western edge -----
  {
    const step = 3.95;
    const s = layout.SHRINE;
    const path = layout.toriiPath;
    const nearTorii = (x, z) => path.some((p) => (p[0] - x) ** 2 + (p[2] - z) ** 2 < 42);
    const { noise2 } = kit.noise;
    for (let gz = -298; gz <= 40; gz += step) {
      for (let gx = -292; gx <= 290; gx += step) {
        const x = gx + r.float(-1.7, 1.7), z = gz + r.float(-1.7, 1.7);
        if (!landOk(x, z, 2.5)) continue;
        const mh = layout.mountainHeight(x, z);
        const back = z < -128 || (x < -246 && z < 30) || (x > 244 && z < -70) || (x < -150 && z < -170);
        if (mh < 5 && !back) continue;
        if (layout.pointInPolygon(x, z, layout.CITY_ZONE) || Math.hypot(x - s.x, z - s.z) < s.r + 3) continue;
        if (mh < 5 && noise2(x / 31, z / 31) < -0.06) continue;
        const slope = layout.slopeAt(x, z);
        if (slope > 0.72) continue;
        // rock outcrops show through, more on the steep and high faces
        if (noise2(x / 21 + 4.1, z / 21) > 0.56 - slope * 0.42 - Math.max(0, mh - 90) * 0.005) continue;
        if (footprints.blocked(x, z, 1.3, { ignore: ['tree'] }) || footprints.blocked(x, z, 1.6, { only: ['tree'] }) || nearTorii(x, z)) continue;
        const h = groundAt(x, z);
        const pink = noise2(x / 27 - 9, z / 27 + 3), dark = noise2(x / 38 + 11, z / 38);
        let kind;
        if (pink > 0.3) kind = 'fSakura';
        else if (h > 66 && r.chance(0.55)) kind = r.pick(['fCedar', 'pineA', 'pineC']);
        else if (dark > 0.14) kind = r.chance(0.75) ? 'fCedar' : 'fDark';
        else kind = r.pick(['fBroad', 'fFresh', 'fBroad', 'fDark', 'fCedar']);
        const scale = r.float(0.72, 1.18) * (1 - Math.max(0, h - 80) * 0.0055);
        grove.add(kind, { x, y: h - 0.35 - slope * 2.3, z, yaw: r.float(0, 6.28), scale, color: kind === 'fSakura' ? r.pick(PALE) : [r.float(0.85, 1.14), r.float(0.9, 1.12), r.float(0.85, 1.1)] });
      }
    }
  }

  return { blossoms, pines, bambooPath };
}
