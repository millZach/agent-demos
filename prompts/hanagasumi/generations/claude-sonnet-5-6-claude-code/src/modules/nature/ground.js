// What covers the ground: fallen petals, mossy rocks, azaleas, ferns, reeds and irises,
// rapeseed and moss-phlox patches.
import * as THREE from 'three';
import { mergeVertices } from 'three/addons/utils/BufferGeometryUtils.js';
import { MB, V, UP, card, tube, randDir } from './geom.js';
import { rectOf } from './textures.js';
import { makeRng } from '../../kit/rng.js';

// ---------- petal carpets ----------
export function petalCarpets(ctx, mats, blossoms, giant) {
  const { layout, footprints, rng, root } = ctx;
  const r = rng('carpets');
  const cells = new Map();
  const bucket = (x, z) => {
    const key = `${Math.floor(x / 180)},${Math.floor(z / 180)}`;
    if (!cells.has(key)) cells.set(key, new MB());
    return cells.get(key);
  };
  const wet = (x, z) => !layout.isLand(x, z) || layout.waterAt(x, z, 0.05);

  // carpets reuse the terrain's own grid and diagonals, so the ground never pokes through them
  const { n: gn, heights } = layout.grid;
  const G = 1.25, O = -330;
  function patch(cx, cz, size, quadrant, yaw, color, lift) {
    const mb = bucket(cx, cz);
    const c = Math.cos(yaw), s = Math.sin(yaw);
    const streak = quadrant > 1; // streaks are marked by u above 1.5
    const u0 = streak ? 2 : 0;
    const reach = size * 0.68;
    const i0 = Math.max(0, Math.floor((cx - reach - O) / G)), i1 = Math.min(gn - 2, Math.floor((cx + reach - O) / G));
    const j0 = Math.max(0, Math.floor((cz - reach - O) / G)), j1 = Math.min(gn - 2, Math.floor((cz + reach - O) / G));
    const ids = new Map();
    const local = (x, z) => [((x - cx) * c + (z - cz) * s) / size, (-(x - cx) * s + (z - cz) * c) / size];
    const vert = (i, j) => {
      const key = j * gn + i;
      if (!ids.has(key)) {
        const x = O + i * G, z = O + j * G;
        const [lx, lz] = local(x, z);
        // petals do not lie on steep banks: the last value is how much of the patch this point keeps
        const sx = (heights[key + (i < gn - 1 ? 1 : 0)] - heights[key - (i > 0 ? 1 : 0)]) / (2 * G);
        const sz = (heights[key + (j < gn - 1 ? gn : 0)] - heights[key - (j > 0 ? gn : 0)]) / (2 * G);
        const keep = 1 - Math.min(1, Math.max(0, (Math.hypot(sx, sz) - 0.3) / 0.35));
        ids.set(key, mb.v(x, heights[key] + lift, z, 0, 1, 0, u0 + lx + 0.5, lz + 0.5, color[0], color[1], color[2], keep));
      }
      return ids.get(key);
    };
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) {
      const mx = O + (i + 0.5) * G, mz = O + (j + 0.5) * G;
      const [lx, lz] = local(mx, mz);
      const px = lx * 2, pz = lz * 2;
      const d = streak ? Math.hypot(px * 0.8, (pz + 0.35 * Math.sin(px * 3.5)) * 2.4) : Math.hypot(px, pz);
      if (d > 1.32) continue;
      const k = j * gn + i;
      const h = [heights[k], heights[k + 1], heights[k + gn + 1], heights[k + gn]];
      if (Math.min(...h) < -100 || Math.max(...h) - Math.min(...h) > 2.2 || wet(mx, mz)) continue;
      const a = vert(i, j), b = vert(i + 1, j), e = vert(i + 1, j + 1), f = vert(i, j + 1);
      mb.i.push(a, e, b, a, f, e);
    }
  }

  const tones = [[1, 1, 1], [1.05, 1.02, 1.04], [0.94, 0.86, 0.95]];
  blossoms.forEach((t, i) => {
    const R = t.radius;
    patch(t.x + 0.7, t.z - 0.25, R * 2.15, i % 2, r.float(0, 6.28), r.pick(tones), 0.035 + r.float(0, 0.02));
    // petals blown east of the tree into little drifts
    if (r.chance(0.55)) patch(t.x + R * r.float(0.8, 1.5), t.z - R * r.float(0.1, 0.6), R * r.float(1.2, 1.9), 2 + r.int(0, 1), -0.35 + r.float(-0.3, 0.3), r.pick(tones), 0.06 + r.float(0, 0.015));
  });
  // the ancient tree stands on a deep bed of them
  if (giant) {
    for (let i = 0; i < 80; i++) {
      const a = i * 2.39996, d = Math.sqrt((i + 0.5) / 80) * 33;
      patch(giant.x + Math.cos(a) * d, giant.z + Math.sin(a) * d, r.float(8, 13), r() < 0.75 ? r.int(0, 1) : r.int(2, 3), r.float(0, 6.28), r.pick(tones), 0.04 + (i % 7) * 0.006);
    }
  }
  // drifts along the streets and banks under the planted lines
  for (const line of layout.plantLines) {
    if (line.kind !== 'sakura') continue;
    for (const [x, z] of layout.smoothPath(line.pts, 6)) {
      if (r.chance(0.4)) continue;
      patch(x + r.float(-2, 2), z + r.float(-2, 2), r.float(3.5, 7), r.int(2, 3), r.float(-0.6, 0.6), r.pick(tones), 0.05 + r.float(0, 0.02));
    }
  }
  for (const mb of cells.values()) {
    if (!mb.i.length) continue;
    const mesh = new THREE.Mesh(mb.build(), mats.fallen);
    mesh.name = 'petal-carpet';
    mesh.castShadow = false;
    mesh.receiveShadow = true;
    mesh.userData.farShadow = false;
    mesh.matrixAutoUpdate = false;
    root.add(mesh);
  }
  void footprints;
}

// ---------- rocks ----------
export function boulderGeometry(seed, detail, noise, { flat = 0.7, crag = 0.42 } = {}) {
  const raw = new THREE.IcosahedronGeometry(1, detail);
  raw.deleteAttribute('normal');
  raw.deleteAttribute('uv');
  const g = mergeVertices(raw);
  const p = g.attributes.position;
  const uv = new Float32Array(p.count * 2), col = new Float32Array(p.count * 3);
  for (let i = 0; i < p.count; i++) {
    let x = p.getX(i), y = p.getY(i), z = p.getZ(i);
    const big = noise.fbm3(x * 0.9 + seed * 3.1, y * 0.9, z * 0.9, 3);
    const fine = noise.fbm3(x * 2.6, y * 2.6 + seed, z * 2.6, 3);
    const facet = Math.abs(noise.noise3(x * 1.9 - seed, y * 1.9, z * 1.9));
    const k = 1 + big * 0.75 + fine * 0.28 - facet * crag;
    x *= k; y *= k * flat; z *= k;
    if (y < -0.3) y = -0.3 + (y + 0.3) * 0.25;
    p.setXYZ(i, x, y, z);
    uv[i * 2] = x + y * 0.63; uv[i * 2 + 1] = z + y * 0.77;
    const ao = 0.55 + 0.45 * noise.smoothstep(-0.35, 0.3, y) + fine * 0.2;
    col.set([ao * 1.06, ao, ao * 0.96], i * 3);
  }
  g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  g.setAttribute('color', new THREE.BufferAttribute(col, 3));
  g.computeVertexNormals();
  return g;
}

export function placeRocks(ctx, mats) {
  const { layout, footprints, rng, root, kit } = ctx;
  const r = rng('rocks');
  const big = [[], []], small = [[], []], crags = [];
  const put = (x, z, scale, { sink = 0.25, ignore = ['road', 'tree', 'water', 'plaza'], force = false, seat = false } = {}) => {
    if (!layout.isLand(x, z)) return;
    if (!force && footprints.blocked(x, z, scale * 0.8, { ignore })) return;
    const y = layout.heightAt(x, z) - scale * sink;
    const item = { x, y, z, yaw: r.float(0, 6.28), pitch: r.float(-0.18, 0.18), roll: r.float(-0.18, 0.18), scale: [scale * r.float(0.85, 1.3), scale * r.float(0.7, 1.1), scale * r.float(0.85, 1.2)], color: [r.float(0.82, 1.12), r.float(0.84, 1.08), r.float(0.84, 1.08)] };
    if (seat || layout.slopeAt(x, z) > 0.3) {
      // an outcrop lies in the face it breaks out of, mostly buried, never a loaf stuck on the side
      const e = 2;
      const n = new V(layout.heightAt(x - e, z) - layout.heightAt(x + e, z), 2 * e, layout.heightAt(x, z - e) - layout.heightAt(x, z + e)).normalize();
      const q = new THREE.Quaternion().setFromUnitVectors(UP, n).multiply(new THREE.Quaternion().setFromAxisAngle(UP, item.yaw));
      item.matrix = new THREE.Matrix4().compose(new V(x, layout.heightAt(x, z), z).addScaledVector(n, -scale * sink), q, new V(item.scale[0], item.scale[1] * 0.8, item.scale[2]));
      crags.push(item);
      return;
    }
    (scale > 1.05 ? big : small)[r.int(0, 1)].push(item);
  };
  // the rim: broken teeth of stone
  const ring = layout.smoothPath(layout.outline, 3.4, true);
  for (const [ox, oz] of ring) {
    if (r.chance(0.42)) continue;
    const l = Math.hypot(ox, oz), d = r.float(0.6, 3.6);
    const x = ox - (ox / l) * d, z = oz - (oz / l) * d;
    if (layout.waterAt(x, z, 1.4)) continue;
    put(x, z, Math.pow(r(), 2) * 2.1 + 0.35);
  }
  // stream banks and the lake shore
  for (const river of layout.rivers) {
    for (let i = 0; i + 1 < river.pts.length; i++) {
      const a = river.pts[i], b = river.pts[i + 1];
      const dx = b[0] - a[0], dz = b[1] - a[1], l = Math.hypot(dx, dz) || 1;
      for (let k = 0; k < 2; k++) {
        const side = r.sign(), off = side * (a[3] / 2 + r.float(0.15, 1.5));
        const t = r();
        const x = a[0] + dx * t - (dz / l) * off, z = a[1] + dz * t + (dx / l) * off;
        if (footprints.blocked(x, z, 0.7, { only: ['road', 'lot', 'plaza', 'building'] })) continue;
        put(x, z, Math.pow(r(), 2.4) * 1.5 + 0.22, { force: true });
      }
    }
  }
  const lake = layout.lake.polygon;
  for (let i = 0; i < lake.length; i++) {
    const a = lake[i], b = lake[(i + 1) % lake.length];
    if (a[0] > 1 && a[1] > 44 && a[1] < 136) continue;
    const l = Math.hypot(b[0] - a[0], b[1] - a[1]);
    for (let s = 0; s < l; s += 1.7) {
      if (r.chance(0.55)) continue;
      const t = s / l;
      const x = a[0] + (b[0] - a[0]) * t + r.float(-1, 1), z = a[1] + (b[1] - a[1]) * t + r.float(-1, 1);
      if (footprints.blocked(x, z, 0.7, { only: ['road', 'building', 'prop'] })) continue;
      put(x, z, Math.pow(r(), 2.2) * 1.3 + 0.25, { force: true, sink: 0.12 });
    }
  }
  // koi pond: set stones, a few of them large
  for (const p of layout.ponds) {
    for (let i = 0; i < 30; i++) {
      const a = (i / 30) * 6.283 + r.float(-0.06, 0.06);
      const x = p.x + Math.cos(a) * (p.r + 0.35), z = p.z + Math.sin(a) * (p.r + 0.35);
      put(x, z, i % 7 === 0 ? r.float(1.1, 1.6) : r.float(0.45, 0.8), { force: true, sink: 0.2 });
    }
  }
  // beside the torii steps and on the mountain shoulders
  for (let i = 0; i < layout.toriiPath.length; i += 2) {
    const [x, , z] = layout.toriiPath[i];
    for (let k = 0; k < 2; k++) {
      const a = r.float(0, 6.28), d = r.float(3.1, 6.5);
      put(x + Math.cos(a) * d, z + Math.sin(a) * d, r.float(0.35, 1.5), { ignore: ['tree'], sink: 0.4 });
    }
  }
  for (let i = 0; i < 1500; i++) {
    const x = r.float(-190, 190), z = r.float(-298, -110);
    if (layout.mountainHeight(x, z) < 14) continue;
    const s = layout.slopeAt(x, z);
    if (s < 0.22 || s > 0.75) continue;
    // no loaves on the summit or astride a ridge, where the ground falls away under them
    const h = layout.heightAt(x, z);
    if (h > 92 || h - (layout.heightAt(x - 4, z) + layout.heightAt(x + 4, z) + layout.heightAt(x, z - 4) + layout.heightAt(x, z + 4)) / 4 > 0.5) continue;
    if (kit.noise.noise2(x / 21 + 4.1, z / 21) < 0.1) continue;
    put(x, z, Math.pow(r(), 2) * 2.6 + 0.8, { sink: 0.42, seat: true });
  }
  // stones scattered over the meadows in little families
  for (let i = 0; i < 170; i++) {
    const cx = r.float(-290, 270), cz = r.float(-140, 285);
    const zone = layout.zoneAt(cx, cz);
    if (zone !== 'meadow' && zone !== 'rim' && zone !== 'lawn') continue;
    const n = r.int(1, 4);
    for (let k = 0; k < n; k++) put(cx + r.float(-2.2, 2.2), cz + r.float(-2.2, 2.2), k === 0 ? r.float(0.6, 1.6) : r.float(0.22, 0.55), { ignore: [] });
  }
  for (const it of layout.ISLETS) {
    if (it.far) continue;
    for (let i = 0; i < it.r * 0.9; i++) {
      const a = r.float(0, 6.28), d = it.r * r.float(0.72, 0.95);
      put(it.x + Math.cos(a) * d, it.z + Math.sin(a) * d, r.float(0.3, 1.5), { force: true });
    }
  }
  kit.instances(boulderGeometry(9, 2, kit.noise, { crag: 0.68, flat: 0.62 }), mats.rock, crags, { parent: root, name: 'crags', cellSize: 260, farShadow: false });
  for (let v = 0; v < 2; v++) {
    kit.instances(boulderGeometry(v + 1, 2, kit.noise), mats.rock, big[v], { parent: root, name: 'boulders', cellSize: 260, farShadow: false });
    kit.instances(boulderGeometry(v + 5, 1, kit.noise, { crag: 0.3 }), mats.rock, small[v], { parent: root, name: 'stones', cellSize: 220, maxDistance: 190, cast: false, farShadow: false });
  }
}

// ---------- clumps of small plants ----------
function azaleaGeometry(seed, rectName, tint, count = 34) {
  const rng = makeRng(`azalea:${seed}`);
  const mb = new MB();
  const rect = rectOf(rectName);
  const pos = new V(), face = new V(), nrm = new V(), tmp = new V();
  const size = 0.56 * Math.sqrt(34 / count);
  for (let i = 0; i < count; i++) {
    const y = 1 - (i / (count - 1)) * 1.02, a = i * 2.39996, s = Math.sqrt(Math.max(0, 1 - y * y));
    pos.set(Math.cos(a) * s * 0.66, 0.08 + y * 0.56, Math.sin(a) * s * 0.66);
    nrm.set(Math.cos(a) * s, y * 1.2 + 0.25, Math.sin(a) * s).normalize();
    face.copy(nrm).add(randDir(rng, tmp).multiplyScalar(0.4));
    const k = 0.62 + 0.48 * y + rng.float(-0.06, 0.06);
    card(mb, pos, face, size, size, rect, { normal: nrm, color: [tint[0] * k, tint[1] * k, tint[2] * k], sway: 0.008, roll: rng.float(0, 6.28), seg: 1, cup: 0.3 });
  }
  return mb.build();
}

function fernGeometry(seed) {
  const rng = makeRng(`fern:${seed}`);
  const mb = new MB();
  const rect = rectOf('fern');
  const pos = new V(), face = new V(), nrm = new V();
  for (let i = 0; i < 7; i++) {
    const a = (i / 7) * 6.283 + rng.float(-0.4, 0.4), lean = rng.float(0.35, 0.95);
    const h = rng.float(0.65, 1.0);
    pos.set(Math.cos(a) * h * 0.34 * lean, h * 0.4, Math.sin(a) * h * 0.34 * lean);
    face.set(Math.cos(a) * 0.5, 0.75, Math.sin(a) * 0.5);
    nrm.set(Math.cos(a) * 0.4, 1, Math.sin(a) * 0.4).normalize();
    // stem of the frond points away from the middle of the clump
    const right = new V().crossVectors(UP, face.clone().normalize()).normalize();
    void right;
    card(mb, pos, face, h * 0.8, h, rect, { normal: nrm, color: [0.82, 1.0, 0.72], sway: 0.03, seg: 2, cup: 0.25, roll: 0 });
  }
  return mb.build();
}

function reedGeometry(seed, flowers) {
  const rng = makeRng(`reed:${seed}`);
  const mb = new MB();
  const blades = 16;
  for (let i = 0; i < blades; i++) {
    const a = rng.float(0, 6.28), d = Math.sqrt(rng()) * 0.34;
    const x = Math.cos(a) * d, z = Math.sin(a) * d;
    const h = rng.float(0.55, 1.35), bend = rng.float(0.1, 0.55), ba = a + rng.float(-0.8, 0.8), w = rng.float(0.016, 0.032);
    const px = -Math.sin(ba) * w, pz = Math.cos(ba) * w;
    let prev = null;
    for (let s = 0; s <= 3; s++) {
      const k = s / 3, taper = 1 - k * k * 0.95;
      const cx = x + Math.cos(ba) * bend * h * k * k, cy = h * k - bend * h * 0.3 * k * k * k, cz = z + Math.sin(ba) * bend * h * k * k;
      const tone = 0.55 + 0.7 * k;
      const c = [0.13 * tone, 0.24 * tone, 0.05 * tone];
      const pair = [mb.v(cx - px * taper, cy, cz - pz * taper, Math.cos(ba) * 0.3, 0.9, Math.sin(ba) * 0.3, 0, k, ...c, 0.16 * k * k), mb.v(cx + px * taper, cy, cz + pz * taper, Math.cos(ba) * 0.3, 0.9, Math.sin(ba) * 0.3, 1, k, ...c, 0.16 * k * k)];
      if (prev) mb.quad(prev[0], prev[1], pair[1], pair[0]);
      prev = pair;
    }
  }
  if (flowers) {
    for (let i = 0; i < 5; i++) {
      const x = rng.float(-0.22, 0.22), z = rng.float(-0.22, 0.22), h = rng.float(0.8, 1.15);
      tube(mb, [new V(x, 0, z), new V(x, h, z)], [0.012, 0.009], 4, { color: [0.12, 0.22, 0.05], sway: (k) => 0.14 * k, cap: false });
      const col = flowers;
      // three falls and three standards
      for (let p = 0; p < 6; p++) {
        const a = (p / 6) * 6.283, up = p % 2 ? 0.075 : -0.04, len = p % 2 ? 0.055 : 0.1;
        const tx = Math.cos(a), tz = Math.sin(a);
        const k = p % 2 ? 1.25 : 1;
        const b = mb.v(x, h, z, tx * 0.3, 1, tz * 0.3, 0, 0, col[0] * 0.6, col[1] * 0.6, col[2] * 0.6, 0.14);
        const l = mb.v(x + tx * len * 0.6 - tz * 0.035, h + up * 0.9, z + tz * len * 0.6 + tx * 0.035, tx * 0.3, 1, tz * 0.3, 0, 0, col[0] * k, col[1] * k, col[2] * k, 0.14);
        const t = mb.v(x + tx * len, h + up, z + tz * len, tx * 0.3, 1, tz * 0.3, 0, 0, col[0] * k * 1.2, col[1] * k * 1.2, col[2] * k * 1.1, 0.14);
        const rr = mb.v(x + tx * len * 0.6 + tz * 0.035, h + up * 0.9, z + tz * len * 0.6 - tx * 0.035, tx * 0.3, 1, tz * 0.3, 0, 0, col[0] * k, col[1] * k, col[2] * k, 0.14);
        mb.quad(b, rr, t, l);
      }
    }
  }
  return mb.build();
}

/** A clump of rapeseed or moss phlox: a few triangles per flower head, because there are thousands. */
function flowerClump(seed, { height, spread, heads, petal, petalSize, stems = true, leafColor }) {
  const rng = makeRng(`clump:${seed}`);
  const mb = new MB();
  for (let i = 0; i < heads; i++) {
    const a = rng.float(0, 6.28), d = Math.sqrt(rng()) * spread;
    const x = Math.cos(a) * d, z = Math.sin(a) * d;
    const h = height * rng.float(0.6, 1.1) * (stems ? 1 : 1 - (d / spread) * 0.6);
    const sway = stems ? 0.09 * h : 0.004;
    if (stems) {
      const s0 = mb.v(x - 0.01, 0, z, 0, 1, 0, 0, 0, ...leafColor.map((c) => c * 0.6), 0);
      const s1 = mb.v(x + 0.01, 0, z, 0, 1, 0, 0, 0, ...leafColor.map((c) => c * 0.6), 0);
      const s2 = mb.v(x, h, z, 0, 1, 0, 0, 0, ...leafColor, sway);
      mb.tri(s0, s1, s2);
      const la = rng.float(0, 6.28), lh = h * rng.float(0.2, 0.5);
      const l0 = mb.v(x, lh, z, 0, 1, 0, 0, 0, ...leafColor, sway * 0.4);
      const l1 = mb.v(x + Math.cos(la) * 0.16, lh + 0.06, z + Math.sin(la) * 0.16, 0, 1, 0, 0, 0, ...leafColor.map((c) => c * 1.3), sway * 0.6);
      const l2 = mb.v(x + Math.cos(la + 0.6) * 0.09, lh + 0.02, z + Math.sin(la + 0.6) * 0.09, 0, 1, 0, 0, 0, ...leafColor, sway * 0.5);
      mb.tri(l0, l1, l2);
    }
    const points = stems ? 4 : 5;
    for (let f = 0; f < (stems ? 2 : 1); f++) {
      const fx = x + (f ? rng.float(-0.07, 0.07) : 0), fz = z + (f ? rng.float(-0.07, 0.07) : 0), fy = h - f * 0.06;
      const tone = rng.float(0.82, 1.15);
      const col = petal[rng.int(0, petal.length - 1)].map((c) => c * tone);
      const c0 = mb.v(fx, fy + petalSize * 0.3, fz, 0, 1, 0, 0, 0, ...col.map((c) => c * 0.7), sway);
      const turn = rng.float(0, 6.28);
      const ring = [];
      for (let k = 0; k < points; k++) {
        const pa = turn + (k / points) * 6.283;
        ring.push(mb.v(fx + Math.cos(pa) * petalSize, fy, fz + Math.sin(pa) * petalSize, Math.cos(pa) * 0.2, 1, Math.sin(pa) * 0.2, 0, 0, ...col, sway));
      }
      for (let k = 0; k < points; k++) mb.tri(c0, ring[(k + 1) % points], ring[k]);
    }
  }
  return mb.build();
}

export function placePlants(ctx, mats, { blossoms, pines }) {
  const { layout, footprints, rng, root, kit } = ctx;
  const r = rng('plants');
  const free = (x, z, rad = 0.5, ignore = ['tree']) => layout.isLand(x, z) && !footprints.blocked(x, z, rad, { ignore }) && !(layout.rimDistance(x, z) > -0.6 && layout.rimDistance(x, z) < 1);
  const at = (x, z, scale, color, sink = 0.04) => ({ x, y: layout.heightAt(x, z) - sink, z, yaw: r.float(0, 6.28), scale, color });
  const jitter = () => [r.float(0.85, 1.15), r.float(0.88, 1.12), r.float(0.85, 1.12)];

  // undergrowth on the mountain: mostly greens, here and there a wild azalea in flower
  const under = [];
  for (let gz = -296; gz <= -96; gz += 4.4) {
    for (let gx = -200; gx <= 210; gx += 4.4) {
      const x = gx + r.float(-2, 2), z = gz + r.float(-2, 2);
      const mh = layout.mountainHeight(x, z);
      if (mh < 4 || !layout.isLand(x, z) || layout.rimDistance(x, z) < 2) continue;
      if (kit.noise.noise2(x / 17 - 6, z / 17 + 2) > 0.34 - Math.max(0, mh - 85) * 0.006) continue;
      if (layout.slopeAt(x, z) > 0.84 || footprints.blocked(x, z, 1.2, { ignore: ['tree'] })) continue;
      if (layout.toriiPath.some((p) => (p[0] - x) ** 2 + (p[2] - z) ** 2 < 20)) continue;
      const pink = kit.noise.noise2(x / 13 + 20, z / 13) > 0.42;
      const warm = kit.noise.noise2(x / 31, z / 31 + 9);
      const tone = r.float(0.8, 1.2);
      under.push({
        x, y: layout.heightAt(x, z) - 0.55 - layout.slopeAt(x, z) * 0.7, z, yaw: r.float(0, 6.28), scale: r.float(1.6, 3.4),
        color: pink ? [3.4, 0.9, 1.7] : [(0.9 + warm * 1.1) * tone, (1.05 + warm * 0.35) * tone, 0.75 * tone],
      });
    }
  }
  kit.instances(azaleaGeometry(3, 'broad', [0.3, 0.45, 0.13], 14), mats.leaf, under, { parent: root, name: 'undergrowth', cellSize: 220, cast: false, farShadow: false }).forEach(mats.dress);

  // azaleas and clipped shrubs
  const bloom = [], clipped = [];
  const shrub = (x, z, pink = 0.55) => {
    if (!free(x, z, 0.7)) return;
    (r.chance(pink) ? bloom : clipped).push(at(x, z, r.float(0.7, 1.4), jitter()));
  };
  const cluster = (cx, cz, n, rad, pink) => { for (let i = 0; i < n; i++) shrub(cx + r.float(-rad, rad), cz + r.float(-rad, rad), pink); };
  const T = layout.TEMPLE.rect;
  for (let x = T.x0 + 2; x < T.x1 - 2; x += 2.6) { if (r.chance(0.7)) shrub(x + r.float(-0.6, 0.6), T.z0 + r.float(1, 3), 0.45); if (r.chance(0.5)) shrub(x + r.float(-0.6, 0.6), T.z1 - r.float(1, 3), 0.6); }
  for (let z = T.z0 + 3; z < T.z1 - 3; z += 2.6) { if (r.chance(0.7)) shrub(T.x0 + r.float(1, 3), z, 0.5); if (r.chance(0.55)) shrub(T.x1 - r.float(1, 3), z, 0.5); }
  for (const p of layout.ponds) for (let i = 0; i < 16; i++) { const a = r.float(0, 6.28), d = p.r + r.float(1.6, 4); shrub(p.x + Math.cos(a) * d, p.z + Math.sin(a) * d, 0.55); }
  for (let i = 0; i < 26; i++) { const a = r.float(0, 6.28), s = layout.SHRINE; cluster(s.x + Math.cos(a) * (s.r - 1), s.z + Math.sin(a) * (s.r - 1), 2, 1.4, 0.5); }
  for (let i = 0; i < layout.toriiPath.length; i += 3) { const [x, , z] = layout.toriiPath[i]; const a = r.float(0, 6.28); cluster(x + Math.cos(a) * 3.8, z + Math.sin(a) * 3.8, 3, 1.3, 0.45); }
  cluster(-141, -63, 9, 6, 0.6);
  for (const pine of pines) if (r.chance(0.6)) cluster(pine.x, pine.z, r.int(1, 3), 2.2, 0.5);
  for (const h of layout.villagePads) for (let i = 0; i < 10; i++) { const a = r.float(0, 6.28), d = Math.hypot(h.w, h.d) * 0.6; shrub(h.x + Math.cos(a) * d, h.z + Math.sin(a) * d, 0.35); }
  for (let i = 0; i < 2600; i++) {
    const x = r.float(14, 292), z = r.float(-115, 208);
    if (!layout.pointInPolygon(x, z, layout.CITY_ZONE) || footprints.blocked(x, z, 1.1, { ignore: ['tree'] })) continue;
    shrub(x, z, 0.4);
    if (clipped.length + bloom.length > 900) break;
  }
  kit.instances(azaleaGeometry(1, 'azalea', [1.02, 1.0, 1.02]), mats.leaf, bloom, { parent: root, name: 'azalea', cellSize: 260, maxDistance: 200, farShadow: false }).forEach(mats.dress);
  kit.instances(azaleaGeometry(2, 'broad', [0.24, 0.38, 0.11]), mats.leaf, clipped, { parent: root, name: 'shrubs', cellSize: 260, maxDistance: 220, cast: false, farShadow: false }).forEach(mats.dress);

  // ferns in the damp and the shade
  const ferns = [];
  const fern = (x, z, s = 1) => { if (free(x, z, 0.4, ['tree', 'water'])) ferns.push(at(x, z, s * r.float(0.6, 1.25), jitter(), 0.08)); };
  for (const river of layout.rivers) {
    for (let i = 0; i + 1 < river.pts.length; i++) {
      const a = river.pts[i], b = river.pts[i + 1];
      const dx = b[0] - a[0], dz = b[1] - a[1], l = Math.hypot(dx, dz) || 1;
      for (let k = 0; k < 3; k++) {
        const off = r.sign() * (a[3] / 2 + r.float(0.8, 3.2)), t = r();
        const x = a[0] + dx * t - (dz / l) * off, z = a[1] + dz * t + (dx / l) * off;
        if (!layout.waterAt(x, z, 0.4)) fern(x, z);
      }
    }
  }
  for (const p of layout.toriiPath) for (let k = 0; k < 4; k++) { const a = r.float(0, 6.28), d = r.float(2.6, 7); fern(p[0] + Math.cos(a) * d, p[2] + Math.sin(a) * d, 0.95); }
  for (let i = 0; i < 700; i++) { const a = r.float(0, 6.28), d = 46 * Math.sqrt(r()); fern(layout.BAMBOO_GROVE.x + Math.cos(a) * d, layout.BAMBOO_GROVE.z + Math.sin(a) * d, 0.8); }
  kit.instances(fernGeometry(1), mats.leaf, ferns, { parent: root, name: 'ferns', cellSize: 180, cast: false, maxDistance: 110 }).forEach(mats.dress);

  // reeds along the water, irises in the gardens
  const reeds = [], irises = [];
  const reed = (x, z, list, s = 1) => {
    if (!layout.isLand(x, z) || footprints.blocked(x, z, 0.5, { only: ['road', 'building', 'prop', 'lot', 'plaza'] })) return;
    const w = layout.waterAt(x, z, 0);
    const y = w ? w.level - 0.12 : layout.heightAt(x, z) - 0.05;
    list.push({ x, y, z, yaw: r.float(0, 6.28), scale: s * r.float(0.7, 1.2), color: jitter() });
  };
  const lake = layout.lake.polygon;
  // where a stream meets the lake the shore line runs straight across open water: nothing grows there
  const mouth = (x, z) => layout.rivers.some((river) => river.pts.some((p, i) => {
    const q = river.pts[i + 1];
    return q && layout.segDist(x, z, p[0], p[1], q[0], q[1]).d < Math.max(p[3], q[3]) / 2 + 3.5;
  }));
  for (let i = 0; i < lake.length; i++) {
    const a = lake[i], b = lake[(i + 1) % lake.length];
    if (a[0] > -2 && a[1] > 40 && a[1] < 140) continue;
    const dx = b[0] - a[0], dz = b[1] - a[1], l = Math.hypot(dx, dz) || 1;
    for (let s = 0; s < l; s += 0.95) {
      if (kit.noise.noise2((a[0] + s) / 9, a[1] / 9) < -0.08) continue;
      const off = r.float(-1.5, 0.9);
      const x = a[0] + (dx / l) * s - (dz / l) * off, z = a[1] + (dz / l) * s + (dx / l) * off;
      if (!mouth(x, z)) reed(x, z, r.chance(0.12) ? irises : reeds);
    }
  }
  for (const river of layout.rivers) {
    for (let i = 0; i + 1 < river.pts.length; i++) {
      const a = river.pts[i], b = river.pts[i + 1];
      const dx = b[0] - a[0], dz = b[1] - a[1], l = Math.hypot(dx, dz) || 1;
      // the streams' own reeds stop short of the lake
      if (r.chance(0.35) || layout.waterAt(a[0], a[1], 5)?.type === 'lake') continue;
      const off = r.sign() * (a[3] / 2 + r.float(-0.5, 0.5));
      for (let k = 0; k < 3; k++) reed(a[0] + r.float(-1, 1) - (dz / l) * off, a[1] + r.float(-1, 1) + (dx / l) * off, reeds, 0.8);
    }
  }
  for (const p of layout.ponds) for (let i = 0; i < 40; i++) {
    const a = r.float(0, 6.28);
    if (Math.sin(a * 3) < 0.2) continue;
    reed(p.x + Math.cos(a) * (p.r - 0.5), p.z + Math.sin(a) * (p.r - 0.5), irises, 0.85);
  }
  const reedGeo = reedGeometry(1, null), irisGeo = reedGeometry(2, [0.22, 0.09, 0.62]);
  kit.instances(reedGeo, mats.stem, reeds, { parent: root, name: 'reeds', cellSize: 180, cast: false, maxDistance: 170 }).forEach(mats.dress);
  kit.instances(irisGeo, mats.stem, irises, { parent: root, name: 'irises', cellSize: 180, cast: false, maxDistance: 190 }).forEach(mats.dress);

  // fields of rapeseed, carpets of moss phlox
  const nano = [], phlox = [];
  const field = (cx, cz, rx, rz, list, step, scale) => {
    for (let z = -rz; z <= rz; z += step) for (let x = -rx; x <= rx; x += step) {
      const px = cx + x + r.float(-0.4, 0.4) * step, pz = cz + z + r.float(-0.4, 0.4) * step;
      const d = Math.hypot(x / rx, z / rz) + kit.noise.noise2(px / 7, pz / 7) * 0.45;
      if (d > 0.95 || !free(px, pz, 0.5, []) || layout.waterAt(px, pz, 0.8) || layout.slopeAt(px, pz) > 0.3) continue;
      list.push(at(px, pz, scale * r.float(0.75, 1.2) * (1.1 - d * 0.35), [r.float(0.9, 1.08), r.float(0.9, 1.08), r.float(0.9, 1.1)], 0.02));
    }
  };
  field(-92, 162, 22, 11, nano, 1.25, 1);
  field(-222, 205, 26, 16, nano, 1.3, 1);
  field(-132, 54, 14, 20, nano, 1.25, 1);
  field(34, 190, 18, 24, nano, 1.25, 1);
  field(-258, -30, 14, 22, nano, 1.25, 1);
  field(64, -102, 20, 9, nano, 1.2, 0.9);
  field(-206, 118, 6, 5, phlox, 0.86, 1);
  const g = layout.GIANT_SAKURA;
  field(g.x + 36, g.z - 8, 11, 17, phlox, 0.86, 1);
  field(g.x - 40, g.z + 12, 14, 12, phlox, 0.86, 1);
  field(-16, -66, 13, 8, phlox, 0.86, 1);
  field(-118, -130, 16, 7, phlox, 0.86, 1);
  field(62, 282, 22, 9, phlox, 0.8, 1.15);
  field(176, 222, 18, 10, phlox, 0.8, 1.1);
  const nanoGeo = flowerClump(1, { height: 0.82, spread: 0.68, heads: 12, petal: [[0.95, 0.68, 0.015], [1.0, 0.8, 0.03], [0.82, 0.56, 0.01]], petalSize: 0.08, leafColor: [0.11, 0.23, 0.04] });
  const phloxGeo = flowerClump(2, { height: 0.16, spread: 0.64, heads: 36, petal: [[0.92, 0.22, 0.42], [0.96, 0.44, 0.6], [0.95, 0.76, 0.82], [0.78, 0.1, 0.27]], petalSize: 0.103, stems: false, leafColor: [0.07, 0.15, 0.04] });
  kit.instances(nanoGeo, mats.stem, nano, { parent: root, name: 'rapeseed', cellSize: 96, cast: false, maxDistance: 140 }).forEach(mats.dress);
  kit.instances(phloxGeo, mats.stem, phlox, { parent: root, name: 'phlox', cellSize: 130, cast: false, maxDistance: 140 }).forEach(mats.dress);
  void blossoms;
}
