// The rock the island and the islets are made of: broken, terraced shells under each land mass, and the
// crags, promontories and hanging masses set into them. Every vertex carries aCav (-1 recess, +1 lip),
// which the cliff material turns into crevice shadow and lit edges, so the forms read without sunlight.
import * as THREE from 'three';
import { mergeGeometries, toCreasedNormals } from 'three/addons/utils/BufferGeometryUtils.js';
import { fbm2, fbm3, noise2, noise3, clamp, smoothstep, mix } from '../kit/noise.js';
import { makeRng } from '../kit/rng.js';

/** A turf crown over a ring of rim points: smooth, humped, to be drawn with the lawn material. */
function turfGeometry(rim, x, z, top, rough, seed) {
  const n = rim.length, fracs = [1, 0.8, 0.56, 0.3];
  let area = 0;
  for (let i = 0; i < n; i++) { const p = rim[i], q = rim[(i + 1) % n]; area += p[0] * q[2] - q[0] * p[2]; }
  const pos = [], idx = [];
  for (const f of fracs) for (let i = 0; i < n; i++) {
    const p = rim[i];
    const px = mix(x, p[0], f), pz = mix(z, p[2], f);
    pos.push(px, mix(top, p[1], f * f) + (f < 1 ? fbm2(px / 5 + seed, pz / 5, 3) * rough : 0.05), pz);
  }
  pos.push(x, top + noise2(seed, 5) * rough, z);
  const tri = (a, b, c) => (area < 0 ? idx.push(a, c, b) : idx.push(a, b, c));
  for (let j = 0; j + 1 < fracs.length; j++) for (let i = 0; i < n; i++) {
    const a = j * n + i, b = j * n + ((i + 1) % n), c = (j + 1) * n + ((i + 1) % n), d = (j + 1) * n + i;
    tri(d, c, b); tri(d, b, a);
  }
  for (let i = 0; i < n; i++) tri(fracs.length * n, (fracs.length - 1) * n + ((i + 1) % n), (fracs.length - 1) * n + i);
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setIndex(idx);
  g.computeVertexNormals();
  return g;
}

/** How flat the two triangles lie when quad abcd is cut from b to d: the cosine between their normals. */
function fold(a, b, c, d) {
  const normal = (p, q, r) => {
    const ux = q[0] - p[0], uy = q[1] - p[1], uz = q[2] - p[2], vx = r[0] - p[0], vy = r[1] - p[1], vz = r[2] - p[2];
    const x = uy * vz - uz * vy, y = uz * vx - ux * vz, z = ux * vy - uy * vx, l = Math.hypot(x, y, z) || 1;
    return [x / l, y / l, z / l];
  };
  const m = normal(a, b, d), n = normal(b, c, d);
  return -(m[0] * n[0] + m[1] * n[1] + m[2] * n[2]);
}

/** rows[k][i] = [x, y, z, cav]: a band of quads between rings k and k+1, then a fan to `bottom`.
 *  The first vertex of quad (k, i) stays rows[k][i]: the nature module reads the rings back from it. */
function shellGeometry(rows, bottom, cap = null, fair = false) {
  const levels = rows.length - 1, n = rows[0].length;
  let area = 0;
  for (let i = 0; i < n; i++) { const p = rows[0][i], q = rows[0][(i + 1) % n]; area += p[0] * q[2] - q[0] * p[2]; }
  const flip = area < 0;
  const pos = [], cav = [];
  const tri = (a, b, c) => { for (const p of flip ? [a, c, b] : [a, b, c]) { pos.push(p[0], p[1], p[2]); cav.push(p[3] || 0); } };
  for (let k = 0; k < levels; k++) for (let i = 0; i < n; i++) {
    const a = rows[k][i], b = rows[k][(i + 1) % n], c = rows[k + 1][(i + 1) % n], d = rows[k + 1][i];
    // `fair` cuts a twisted quad along the diagonal that folds it least
    if (fair && fold(a, b, c, d) < fold(b, c, d, a)) { tri(a, b, d); tri(b, c, d); } else { tri(a, b, c); tri(a, c, d); }
  }
  for (let i = 0; i < n; i++) tri(rows[levels][i], rows[levels][(i + 1) % n], bottom);
  if (cap) for (let i = 0; i < n; i++) {
    const a = rows[0][i], b = rows[0][(i + 1) % n], c = cap.ring[(i + 1) % n], d = cap.ring[i];
    tri(d, c, b); tri(d, b, a); tri(cap.top, c, d);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('aCav', new THREE.Float32BufferAttribute(cav, 1));
  g.computeVertexNormals();
  return g;
}

// ---------- terraced shells ----------
// Below the lip each tier is a steep face (its first 57%) over an undercut ledge; [face, drop] below.
const FACE = 0.57;
const tierAt = (q, face) => (q <= FACE ? (face * q) / FACE : mix(face, 1, (q - FACE) / (1 - FACE)));
const tierDrop = (q) => (q <= FACE ? (0.82 * q) / FACE : mix(0.82, 1, (q - FACE) / (1 - FACE)));
const tierCav = (q) => (q < 0.07 ? -0.55 : q <= FACE ? mix(-0.1, 0.5, clamp((q - 0.14) / (FACE - 0.14), 0, 1)) : mix(0.5, -0.4, (q - FACE) / (1 - FACE)));

/**
 * Rock hanging below a closed rim ring of [x,y,z] points around (cx,cz).
 * o: depth, cliff, levels, tiers (levels per tier), amp, seed, ribs, jag, protect(p) 0..1 (0 = keep clear),
 *    wr/wd (tier weights for radius and depth), caves [{i,k,d,ri,rk}], along {x,z,k} (stretch into a keel),
 *    neck, tip [x,z], cols (depth of the upright ribs that break up the top cliff).
 */
export function hangingShell(rim, cx, cz, o) {
  const n = rim.length, { levels, tiers, amp, seed } = o;
  const lipLevels = Math.round(levels * 0.16);
  const starts = tiers.reduce((a, t) => (a.push(a[a.length - 1] + t), a), [0]);
  const rows = [];
  const info = rim.map((p) => {
    const vary = (list, sc, amount, off) => {
      const w = list.map((v, j) => v * (1 + amount * noise2(p[0] / sc + j * 5.3 + off, p[2] / sc - j * 3.1)));
      const sum = w.reduce((a, b) => a + b, 0);
      return w.map((v) => v / sum);
    };
    const rx = p[0] - cx, rz = p[2] - cz, rl = Math.hypot(rx, rz) || 1;
    return {
      rx, rz, rl, ux: rx / rl, uz: rz / rl,
      wr: vary(o.wr, o.scale * 1.1, 0.9, seed),
      wd: vary(o.wd, o.scale * 1.6, 0.75, seed + 11),
      // some faces flare outward into a shelf whose top catches the light
      face: tiers.map((_, j) => mix(0.14, -0.55, smoothstep(0.02, 0.45, noise2(p[0] / (o.scale * 0.8) + j * 9.7, p[2] / (o.scale * 0.8) + seed)))),
      depth: o.depth * (1 + 0.3 * noise2(p[0] / (o.scale * 1.8) + 9 + seed, p[2] / (o.scale * 1.8))),
      // sharp vertical ribs with gullies between
      rib: clamp(1 - Math.abs(noise2(p[0] / (o.scale * 0.42) + 2 + seed, p[2] / (o.scale * 0.42) - 5)) * 2.6, 0, 1),
      keep: o.protect ? o.protect(p) : 1,
      col: o.cols ? clamp(1 - Math.abs(noise2(p[0] / 8.5 + seed, p[2] / 8.5)) * 2.4, 0, 1) - 0.42 : 0,
      shelf: o.cols ? smoothstep(0.02, 0.36, noise2(p[0] / 33 - 4, p[2] / 33 + seed)) : 0,
    };
  });
  for (let k = 0; k <= levels; k++) {
    const t = k / levels;
    const row = [];
    for (let i = 0; i < n; i++) {
      const p = rim[i], w = info[i];
      if (k === 0) { row.push([p[0] + w.ux * 0.2, p[1] + 0.12, p[2] + w.uz * 0.2, 0]); continue; }
      let s, y, cav = 0;
      if (k <= lipLevels) {
        const u = k / lipLevels;
        s = 1 - 0.07 * u * u;
        y = p[1] - o.cliff * u;
      } else {
        const m = k - lipLevels;
        let j = 0;
        while (j < tiers.length - 1 && m >= starts[j + 1]) j++;
        const q = clamp((m - starts[j]) / tiers[j], 0, 1);
        let cr = 0, cd = 0;
        for (let a = 0; a < j; a++) { cr += w.wr[a]; cd += w.wd[a]; }
        cr += w.wr[j] * tierAt(q, w.face[j]);
        cd += w.wd[j] * tierDrop(q);
        s = 0.93 - 0.915 * cr;
        y = p[1] - o.cliff - w.depth * cd;
        cav = k === levels ? 0 : tierCav(q);
      }
      if (o.neck) s *= 1 - o.neck * Math.exp(-(((t - 0.34) / 0.13) ** 2)) + o.neck * 0.45 * Math.exp(-(((t - 0.6) / 0.14) ** 2));
      // position before the rock is roughened
      let x = cx + w.rx * s, z = cz + w.rz * s;
      if (o.along) {
        // stretch the lower part into a blade along one axis
        const squeeze = smoothstep(0.1, 0.55, t), a = w.rx * o.along.x + w.rz * o.along.z, b = -w.rx * o.along.z + w.rz * o.along.x;
        const sa = mix(s, Math.pow(Math.max(s, 0), 0.45), squeeze), sb = mix(s, Math.pow(Math.max(s, 0), 1.5), squeeze);
        x = cx + o.along.x * a * sa - o.along.z * b * sb;
        z = cz + o.along.z * a * sa + o.along.x * b * sb;
      }
      if (o.tip) { const lean = Math.pow(t, 1.7); x += o.tip[0] * lean; z += o.tip[1] * lean; }
      const fade = smoothstep(0, 0.1, t), taper = 1 - smoothstep(0.86, 1, t);
      const bulge = fbm3(x / (amp * 2.4), y / (amp * 1.6), z / (amp * 2.4), 4);
      const ledge = fbm2(y / (amp * 0.7) + seed, (p[0] + p[2]) / (o.scale * 1.2), 3);
      let out = (bulge * amp * 1.9 + ledge * amp * 0.8 + (w.rib - 0.4) * o.ribs + noise3(x / o.jag, y / o.jag, z / o.jag) * o.jag * 0.55) * fade * taper;
      if (out > 0 && t < 0.5) out *= mix(w.keep, 1, smoothstep(0.3, 0.5, t));
      cav += (w.rib - 0.4) * 0.8 + bulge * 0.9;
      if (o.cols) {
        // upright jointing and broken shelves in the cliff just under the lawns
        const upper = 1 - smoothstep(0.2, 0.5, t), at = k - (w.col > 0 ? 3 : 4);
        const shelf = w.shelf * (at === 0 ? 1 : at === 1 ? 0.25 : 0);
        out += (w.col * o.cols * upper * smoothstep(0, 0.05, t) + shelf * o.cols * 1.3) * (w.col > 0 || shelf ? w.keep : 1);
        cav += w.col * upper * 1.1 + (at === 0 ? w.shelf * 0.5 : at === 1 ? -w.shelf * 0.6 : 0);
      }
      for (const c of o.caves || []) {
        let di = Math.abs(i - c.i); di = Math.min(di, n - di);
        if (di > c.ri * 2.5 || Math.abs(k - c.k) > c.rk * 2.5) continue;
        const g = Math.exp(-((di / c.ri) ** 2) - ((k - c.k) / c.rk) ** 2) * w.keep;
        out -= c.d * g;
        cav -= 1.5 * g;
      }
      const dx = x - cx, dz = z - cz, dl = Math.hypot(dx, dz) || 1;
      const rr = Math.max(dl * 0.25, dl + out);
      x = cx + (dx / dl) * rr; z = cz + (dz / dl) * rr;
      const sharp = Math.pow(Math.max(0, 1 - s), 0.6);
      y += fbm3(x / amp, seed, z / amp, 3) * amp * 1.1 * sharp + noise3(x / o.jag + 7, y / o.jag, z / o.jag) * o.jag * 0.28 * fade;
      row.push([x, Math.min(y, p[1] - 0.3), z, clamp(cav, -1, 1)]);
    }
    rows.push(row);
  }
  const last = rows[levels];
  const tip = o.tip || [0, 0];
  const bottom = [cx + tip[0], last.reduce((a, p) => a + p[1], 0) / n - o.depth * 0.07, cz + tip[1], 0];
  return { geometry: shellGeometry(rows, bottom), rows };
}

/**
 * A crag: an irregular broken column of rock from yTop downwards. With cap it has a bumpy top to be
 * seen (moss gathers there); without, bury the top inside a shell. `stand` makes it widen downwards. Returns { geometry, tip }.
 */
export function crag({ x, z, yTop, rx, rz = rx, len, seed, sides = 18, levels = 12, tiers = 2, yaw = 0, lean = [0, 0], cap = true, turf = false, point = 1, stand = false }) {
  const c = Math.cos(yaw), s = Math.sin(yaw);
  const size = Math.min(rx, rz);
  const rows = [];
  for (let k = 0; k <= levels; k++) {
    const t = k / levels;
    // stepped taper: faces that hold their width, then sudden undercuts
    const st = (Math.floor(t * tiers) + smoothstep(0.45, 1, (t * tiers) % 1)) / tiers;
    // hanging crags narrow downwards; standing ones are the other way up, narrow at the summit
    const drop = mix(t, t >= 1 ? 1 : st, 0.75);
    const w = stand ? 0.16 + 0.84 * Math.pow(drop, point) : Math.pow(Math.max(0, 1 - drop), point) * 0.95 + 0.05;
    const q = (t * tiers) % 1;
    const row = [];
    for (let i = 0; i < sides; i++) {
      const a = (i / sides) * Math.PI * 2;
      const rr = 1 + 0.42 * noise2(Math.cos(a) * 2.1 + seed, Math.sin(a) * 2.1 + st * 1.7);
      const lx = Math.cos(a) * rx * rr * w, lz = Math.sin(a) * rz * rr * w;
      let px = x + lx * c - lz * s + lean[0] * Math.pow(t, 1.6), pz = z + lx * s + lz * c + lean[1] * Math.pow(t, 1.6);
      let py = yTop - len * t;
      const jag = size * 0.34 * smoothstep(0, 0.15, t);
      const d = fbm3(px / (size * 0.75) + seed, py / (size * 0.55), pz / (size * 0.75), 3);
      const e = noise3(px / 4.5, py / 4.5 + seed, pz / 4.5);
      px += (Math.cos(a) * c - Math.sin(a) * s) * (d * jag * 1.8 + e * 1.3);
      pz += (Math.cos(a) * s + Math.sin(a) * c) * (d * jag * 1.8 + e * 1.3);
      py += noise3(px / 7 + 3, py / 7, pz / 7) * Math.min(3.5, size * 0.3) + noise2(a * 1.9 + seed, k * 0.7) * len * 0.035 * t;
      const cav = clamp((t === 0 ? 0.35 : q < 0.1 ? -0.5 : mix(0.45, -0.3, q)) + d * 1.2, -1, 1);
      row.push([px, py, pz, cav]);
    }
    rows.push(row);
  }
  const bottom = [x + lean[0], yTop - len * 1.08, z + lean[1], 0];
  let capping = null;
  const turfTop = turf ? turfGeometry(rows[0], x, z, yTop + Math.min(3.2, size * 0.24), Math.min(2.2, size * 0.16), seed) : null;
  if (cap && !turf) {
    const ring = rows[0].map((p, i) => [mix(x, p[0], 0.62), yTop + size * (0.1 + 0.16 * noise2(i * 0.9 + seed, 3.3)), mix(z, p[2], 0.62), 0.2]);
    capping = { ring, top: [x + noise2(seed, 1) * rx * 0.2, yTop + size * (0.2 + 0.2 * noise2(seed, 9)), z + noise2(seed, 4) * rz * 0.2, 0.3] };
  }
  // the columns are twisted: flat triangle by triangle, a low sun turns each into a chequer of diamonds
  return { geometry: toCreasedNormals(shellGeometry(rows, bottom, capping, true), 1.0), turf: turfTop, tip: bottom };
}

function addMesh(root, material, name, geometries, shadows = true) {
  if (!geometries.length) return;
  const m = new THREE.Mesh(geometries.length > 1 ? mergeGeometries(geometries) : geometries[0], material);
  m.name = name;
  m.castShadow = m.receiveShadow = shadows;
  root.add(m);
}

// ---------- the main island ----------
// Where water.falls bursts springs out of the cliff (it probes the shell there): nothing may jut out.
const SPRINGS = [[-268, 150], [-190, 236], [-58, 292], [156, 258], [262, 138], [-298, -42], [228, -214], [-222, -188]];

export function mainCrags(layout, material, lawn, root, rows, anchors) {
  const turf = [];
  const rng = makeRng('crags');
  const rim = rows[0];
  const n = rim.length;
  const clear = (x, z, pad = 0) => layout.falls.every((f) => Math.hypot(x - f.x, z - f.z) > 34 + pad)
    && SPRINGS.every(([a, b]) => Math.hypot(x - a, z - b) > 26 + pad)
    && layout.isletBridges.every((b) => Math.hypot(x - b.from[0], z - b.from[1]) > 24 + pad);
  const parts = [[], [], [], []];
  const quad = (x, z) => parts[(x > 0 ? 1 : 0) + (z > 0 ? 2 : 0)];

  // promontories standing out from the rim: they break the near-circle and give it lit faces
  let next = 0, run = 0;
  for (let i = 0; i < n; i++) {
    const p = rim[i], q = rim[(i + 1) % n];
    run += Math.hypot(q[0] - p[0], q[2] - p[2]);
    if (run < next) continue;
    const rx = rng.float(9, 24), rz = rng.float(8, 17);
    const l = Math.hypot(p[0], p[2]) || 1, ux = p[0] / l, uz = p[2] / l;
    if (!clear(p[0], p[2], rx * 0.6)) { next = run + 8; continue; }
    next = run + rng.float(34, 92);
    const out = rz * rng.float(0.15, 0.6);
    const x = p[0] + ux * out, z = p[2] + uz * out;
    const yTop = p[1] - rng.float(2.5, 11);
    const len = rng.float(26, 72) * (rng.chance(0.2) ? 1.5 : 1);
    const yaw = Math.atan2(uz, ux) + Math.PI / 2 + rng.float(-0.35, 0.35);
    const seed = rng.float(0, 99);
    const head = crag({ x, z, yTop, rx, rz, len, yaw, seed, sides: 26, levels: 12, tiers: rng.int(2, 3), lean: [-ux * rz * 0.5, -uz * rz * 0.5], point: rng.float(0.7, 1.1), turf: true });
    quad(x, z).push(head.geometry);
    turf.push(head.turf);
    // a smaller shoulder or two beside it, lower down
    for (let k = rng.int(0, 2); k > 0; k--) {
      const side = rng.float(-1, 1) * rx * 1.1, sx = x - uz * side + ux * rng.float(-4, 3), sz = z + ux * side + uz * rng.float(-4, 3);
      const sr = rng.float(5, 10);
      const shoulder = crag({ x: sx, z: sz, yTop: yTop - rng.float(8, 20), rx: sr, len: rng.float(18, 40), yaw, seed: seed + k * 7, sides: 16, levels: 8, lean: [-ux * 4, -uz * 4], turf: true });
      quad(sx, sz).push(shoulder.geometry);
      turf.push(shoulder.turf);
    }
  }

  // great masses hanging from the underside: an upside-down range of peaks instead of one smooth dish
  const below = (x, z) => {
    let best = 0, bd = 1e9;
    for (let k = 7; k < rows.length; k++) for (let i = 0; i < n; i += 3) {
      const p = rows[k][i], d = (p[0] - x) ** 2 + (p[2] - z) ** 2;
      if (d < bd) { bd = d; best = p[1]; }
    }
    return best;
  };
  const spots = [[0.3, 0.5, 46, 108], [1.0, 0.68, 34, 82], [1.55, 0.34, 52, 96], [2.2, 0.66, 30, 70], [2.75, 0.47, 42, 118], [3.45, 0.7, 36, 76], [3.9, 0.3, 30, 64], [4.45, 0.62, 48, 92], [5.15, 0.45, 34, 86], [5.75, 0.72, 28, 66], [0, 0.04, 40, 78]];
  spots.forEach(([ang, frac, radius, len], j) => {
    // the rim point nearest this bearing gives the island's width there
    let best = rim[0], bd = 9;
    for (const p of rim) { const d = Math.abs(Math.atan2(Math.sin(Math.atan2(p[2], p[0]) - ang), Math.cos(Math.atan2(p[2], p[0]) - ang))); if (d < bd) { bd = d; best = p; } }
    const x = best[0] * frac, z = best[2] * frac;
    const yTop = Math.min(below(x, z) + radius * 0.55, -26);
    const lx = best[0] * 0.05 + rng.float(-9, 9), lz = best[2] * 0.05 + rng.float(-9, 9);
    const c = crag({ x, z, yTop, rx: radius, rz: radius * rng.float(0.65, 1), len, yaw: rng.float(0, 6.28), seed: j * 13.7, sides: 30, levels: 16, tiers: 3, lean: [lx, lz], cap: false, point: rng.float(0.75, 1.05) });
    quad(x, z).push(c.geometry);
    anchors.push({ x: c.tip[0], y: c.tip[1] + 4, z: c.tip[2], nx: 0, ny: -1, nz: 0, level: 30, spire: true });
    // splinters round its shoulders
    for (let k = 0; k < 3; k++) {
      const a = rng.float(0, 6.28), d = radius * rng.float(0.7, 1.05), r = radius * rng.float(0.18, 0.34);
      const sx = x + Math.cos(a) * d, sz = z + Math.sin(a) * d;
      quad(sx, sz).push(crag({ x: sx, z: sz, yTop: Math.min(below(sx, sz) + r, -24), rx: r, len: len * rng.float(0.3, 0.55), yaw: a, seed: j * 3 + k, sides: 12, levels: 8, cap: false, lean: [Math.cos(a) * r * 0.5, Math.sin(a) * r * 0.5] }).geometry);
    }
  });
  for (const list of parts) addMesh(root, material, 'underside-crag', list);
  addMesh(root, lawn, 'underside-crag-turf', turf);
}

export function mainShell(layout, ring) {
  const rng = makeRng('caves');
  const protect = (p) => {
    let d = 1e9;
    for (const f of layout.falls) d = Math.min(d, Math.hypot(p[0] - f.x, p[2] - f.z) - 12);
    for (const [a, b] of SPRINGS) d = Math.min(d, Math.hypot(p[0] - a, p[2] - b));
    return smoothstep(12, 40, d);
  };
  const caves = Array.from({ length: 14 }, () => ({ i: rng.int(0, ring.length - 1), k: rng.int(8, 24), d: rng.float(12, 24), ri: rng.float(4, 9), rk: rng.float(1.1, 2.2) }));
  return hangingShell(ring, 0, 0, {
    depth: 158, cliff: 22, levels: 40, tiers: [7, 7, 7, 7, 6], amp: 13, seed: 1.7, scale: 76, ribs: 15, jag: 9, cols: 6,
    wr: [0.16, 0.19, 0.22, 0.23, 0.2], wd: [0.25, 0.23, 0.2, 0.18, 0.14], protect, caves,
  });
}

// ---------- islets ----------
// Lengths in units of the islet radius r. hang: [dx, dz, rx, rz, len, leanX, leanZ] buried pendants.
// peaks (no buildings on the far rocks): [dx, dz, rx, height]. rim: how many rocks stand on the edge.
const ISLETS = {
  // a long keel of blades, its ridge running north-east
  east: { depth: 0.62, along: 0.7, rim: 4, shelves: 2, hang: [[0.08, 0.07, 0.3, 0.16, 1.45, 0.05, 0.02], [0.42, 0.35, 0.24, 0.13, 0.95, 0.1, 0.08], [-0.34, -0.28, 0.26, 0.14, 1.05, -0.06, -0.05]] },
  // two hanging peaks with a cleft between
  west: { depth: 0.55, rim: 4, shelves: 2, hang: [[-0.38, 0.2, 0.4, 0.36, 1.85, -0.12, 0.08], [0.4, -0.22, 0.33, 0.3, 1.25, 0.12, -0.05], [0.1, 0.45, 0.16, 0.16, 0.7, 0.05, 0.12]] },
  // one long spire curving away to the side
  northeast: { depth: 0.6, rim: 3, shelves: 1, tip: [0.35, -0.2], hang: [[0.05, -0.05, 0.42, 0.38, 2.2, 0.85, -0.35], [-0.4, 0.2, 0.18, 0.18, 0.8, -0.1, 0.05]] },
  // a squat stack of broad slabs
  south: { depth: 0.8, rim: 5, shelves: 4, blunt: true, hang: [[-0.2, -0.15, 0.5, 0.42, 0.95, 0, 0], [0.3, 0.25, 0.36, 0.3, 0.7, 0.05, 0.03]] },
  // an hourglass: a pinched neck over a heavy belly
  northwest: { depth: 1.35, neck: 0.32, rim: 6, shelves: 1, hang: [[0.06, 0.06, 0.2, 0.2, 1.9, -0.15, 0.1]] },
  // a cluster of thin shards
  southwest: { depth: 0.7, rim: 3, shelves: 1, hang: [[-0.3, -0.2, 0.2, 0.18, 2.1, -0.25, -0.1], [0.32, -0.1, 0.17, 0.16, 1.5, 0.3, -0.12], [0, 0.34, 0.19, 0.17, 2.6, 0.05, 0.25], [0.02, -0.02, 0.24, 0.22, 1.2, 0, 0], [-0.42, 0.3, 0.12, 0.12, 0.9, -0.2, 0.15]] },
  'far-1': { depth: 0.85, peaks: [[-0.3, 0.05, 0.34, 0.62], [0.28, -0.12, 0.28, 0.4]], shelves: 2, hang: [[0.1, 0, 0.3, 0.28, 2.0, 0.2, 0.05]] },
  'far-2': { depth: 1.5, neck: 0.2, peaks: [[0.02, 0.02, 0.24, 0.95], [0.34, 0.2, 0.14, 0.42]], shelves: 1, hang: [[-0.3, 0.1, 0.18, 0.18, 1.5, -0.1, 0.1]] },
  'far-3': { depth: 0.5, along: 0.5, peaks: [[-0.45, -0.1, 0.22, 0.3]], shelves: 3, hang: [[-0.45, 0, 0.22, 0.2, 1.3, 0, 0], [0.05, 0.1, 0.18, 0.18, 1.7, 0.02, 0.03], [0.5, -0.05, 0.2, 0.18, 0.95, 0, 0]] },
  'far-4': { depth: 1.1, neck: 0.24, peaks: [[0.15, -0.2, 0.4, 0.45], [-0.3, 0.2, 0.22, 0.55]], shelves: 2, hang: [[0, 0, 0.26, 0.26, 1.35, 0.25, -0.2]] },
  'far-5': { depth: 0.65, peaks: [[0, 0, 0.45, 0.5]], shelves: 2, tip: [-0.3, 0.2], hang: [[-0.35, -0.2, 0.3, 0.26, 1.45, -0.2, -0.1], [0.3, 0.3, 0.24, 0.22, 1.05, 0.15, 0.12]] },
};
// bearings (radians) the water module pours islet falls from
const ISLET_FALLS = { east: 1.15, northeast: 1.9 };

/** The rock under one islet (and on its edge), from the rim ring of its lawn. */
export function isletRock(layout, material, root, it, rim, anchors) {
  const style = ISLETS[it.name] || ISLETS['far-5'];
  const r = it.r, far = !!it.far;
  const rng = makeRng(`islet-${it.name}`);
  const axis = { x: Math.cos(it.seed * 1.3 + 0.2), z: Math.sin(it.seed * 1.3 + 0.2) };
  const main = hangingShell(rim, it.x, it.z, {
    depth: r * style.depth, cliff: r * 0.18, levels: far ? 16 : 20, tiers: far ? [5, 5, 4] : [6, 6, 5], cols: r * 0.09, amp: r * 0.1, seed: it.seed, scale: r * 1.1,
    ribs: r * 0.17, jag: Math.max(3.5, r * 0.11), wr: style.blunt ? [0.14, 0.24, 0.62] : [0.26, 0.34, 0.4], wd: style.blunt ? [0.3, 0.42, 0.28] : [0.4, 0.34, 0.26],
    along: style.along ? axis : null, neck: style.neck, tip: style.tip ? [style.tip[0] * r, style.tip[1] * r] : null,
    caves: far ? [] : [{ i: rng.int(0, rim.length - 1), k: rng.int(5, 9), d: r * 0.18, ri: 5, rk: 1.4 }],
  });
  const mesh = new THREE.Mesh(main.geometry, material);
  mesh.name = `islet-rock:${it.name}`;
  mesh.castShadow = mesh.receiveShadow = !far;
  root.add(mesh);

  const parts = [];
  style.hang.forEach(([dx, dz, rx, rz, len, lx, lz], j) => {
    const c = crag({ x: it.x + dx * r, z: it.z + dz * r, yTop: it.y - r * 0.24, rx: rx * r, rz: rz * r, len: len * r, yaw: style.along ? Math.atan2(axis.z, axis.x) : rng.float(0, 6.28), seed: it.seed * 3 + j * 11, sides: far ? 12 : 20, levels: far ? 8 : 14, tiers: style.blunt ? 3 : 2, lean: [lx * r, lz * r], cap: false, point: style.blunt ? 0.45 : rng.float(0.75, 1.1) });
    parts.push(c.geometry);
    if (!far && j < 2) anchors.push({ x: c.tip[0], y: c.tip[1] + 3, z: c.tip[2], nx: 0, ny: -1, nz: 0, level: 18, spire: true, islet: it.name });
  });

  // keep the bridge head and the waterfall clear of anything that stands on or juts from the edge
  const busy = layout.isletBridges.filter((b) => b.islet === it.name).map((b) => Math.atan2(b.to[1] - it.z, b.to[0] - it.x));
  if (ISLET_FALLS[it.name] !== undefined) busy.push(ISLET_FALLS[it.name]);
  const free = (a) => busy.every((b) => Math.abs(Math.atan2(Math.sin(a - b), Math.cos(a - b))) > 0.55);
  const bearing = () => { for (let k = 0; k < 40; k++) { const a = rng.float(0, 6.28); if (free(a)) return a; } return busy[0] + Math.PI; };

  // rocks standing on the lawn's edge, so the skyline is not a flat plate
  for (let k = 0; k < (style.rim || 0); k++) {
    const a = bearing(), R = layout.isletRadius(it, a), rx = rng.float(0.07, 0.15) * r;
    const x = it.x + Math.cos(a) * (R - rx * 0.35), z = it.z + Math.sin(a) * (R - rx * 0.35);
    const h = rng.float(0.08, 0.26) * r;
    for (let j = 0; j < 2; j++) {
      const ox = j ? rng.float(-1, 1) * rx : 0, oz = j ? rng.float(-1, 1) * rx : 0;
      parts.push(crag({ x: x + ox, z: z + oz, yTop: it.y + h * (j ? 0.45 : 1), rx: rx * (j ? 0.7 : 1), len: h + 0.3 * r, yaw: a, seed: it.seed + k * 5 + j, sides: 10, levels: 7, stand: true, point: 0.6, lean: [Math.cos(a) * rx * 0.4, Math.sin(a) * rx * 0.4] }).geometry);
    }
  }
  // shelves jutting out below the lawn: bays and headlands in the outline
  for (let k = 0; k < (style.shelves || 0); k++) {
    const a = bearing(), R = layout.isletRadius(it, a), rx = rng.float(0.2, 0.36) * r;
    const x = it.x + Math.cos(a) * (R + rx * 0.05), z = it.z + Math.sin(a) * (R + rx * 0.05);
    parts.push(crag({ x, z, yTop: it.y - rng.float(0.07, 0.3) * r, rx, rz: rx * 0.62, len: rng.float(0.5, 0.95) * r, yaw: a + Math.PI / 2, seed: it.seed * 2 + k * 9, sides: far ? 12 : 16, levels: far ? 7 : 10, lean: [-Math.cos(a) * rx * 0.55, -Math.sin(a) * rx * 0.55] }).geometry);
  }
  // far rocks carry their own summits, so no two have the same silhouette
  for (const [dx, dz, rx, h] of style.peaks || []) {
    const x = it.x + dx * r, z = it.z + dz * r;
    parts.push(crag({ x, z, yTop: it.y + h * r, rx: rx * r, len: (h + 0.3) * r, yaw: rng.float(0, 6.28), seed: it.seed + dx * 17, sides: 16, levels: 10, tiers: 3, stand: true, point: 0.8, lean: [rng.float(-0.05, 0.05) * r, rng.float(-0.05, 0.05) * r] }).geometry);
  }
  addMesh(root, material, `underside-crag:${it.name}`, parts, !far);
  return main.rows;
}
