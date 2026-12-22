// The wild underside: vine curtains and wisteria off the rim, roots that have broken through the
// rock, gardens clinging to the ledges, and loose boulders that float beside the island.
import * as THREE from 'three';
import { mergeVertices, mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { MB, V, tube, card, strand, randDir, growPath, taperRadii } from './geom.js';
import { rectOf } from './textures.js';

/** Recover the ring rows of a hanging-rock mesh built by the terrain (row k, point i). */
function rowsOf(mesh, levels) {
  if (!mesh) return null;
  const p = mesh.geometry.attributes.position;
  const n = p.count / (levels * 6 + 3);
  if (!Number.isInteger(n) || n < 8) return null;
  const rows = [];
  for (let k = 0; k < levels; k++) {
    const row = [];
    for (let i = 0; i < n; i++) row.push(new V().fromBufferAttribute(p, (k * n + i) * 6));
    rows.push(row);
  }
  return rows;
}

/**
 * The grass caps of the rock headlands the terrain stands off the rim, one per connected piece of
 * 'underside-crag-turf': each is rings of n points (at 1, .8, .56, .3 of the radius) then its middle.
 */
export function turfCaps(scene) {
  const g = scene.getObjectByName('underside-crag-turf')?.geometry;
  if (!g?.index) return [];
  const p = g.attributes.position, idx = g.index;
  const par = Array.from({ length: p.count }, (_, i) => i);
  const find = (i) => { while (par[i] !== i) { par[i] = par[par[i]]; i = par[i]; } return i; };
  for (let t = 0; t < idx.count; t += 3) {
    const a = find(idx.getX(t));
    par[find(idx.getX(t + 1))] = a;
    par[find(idx.getX(t + 2))] = a;
  }
  const parts = new Map();
  for (let i = 0; i < p.count; i++) {
    const k = find(i);
    if (!parts.has(k)) parts.set(k, []);
    parts.get(k).push(i);
  }
  const caps = [];
  for (const list of parts.values()) {
    const n = (list.length - 1) / 4;
    if (!Number.isInteger(n)) continue;
    const points = list.map((i) => new V().fromBufferAttribute(p, i));
    const mid = points[points.length - 1];
    const radius = points.slice(0, n).reduce((a, q) => a + Math.hypot(q.x - mid.x, q.z - mid.z), 0) / n;
    caps.push({ x: mid.x, y: mid.y, z: mid.z, radius, big: n > 20, inner: points.slice(2 * n), outer: points.slice(n, 2 * n) });
  }
  return caps;
}

export function underside(ctx, mats, grove) {
  const { layout, scene, root, rng, kit, terrain } = ctx;
  const r = rng('underside');
  const { noise2 } = kit.noise;
  const sectors = new Map();
  const bucket = (kind, p, cx = 0, cz = 0, tag = 'main') => {
    const s = tag === 'main' ? Math.floor(((Math.atan2(p.z - cz, p.x - cx) / (Math.PI * 2)) + 0.5) * 5.999) : 0;
    const key = `${kind}|${tag}|${s}`;
    if (!sectors.has(key)) sectors.set(key, { kind, mb: new MB() });
    return sectors.get(key).mb;
  };
  const vineRect = rectOf('vine');
  const weepRect = rectOf('weep');
  const wisteria = { ...weepRect, u0: weepRect.u0 + (weepRect.u1 - weepRect.u0) * 0.2, u1: weepRect.u1 - (weepRect.u1 - weepRect.u0) * 0.2 };
  const leafRects = [rectOf('broad'), rectOf('fern'), rectOf('broad')];
  const bloomRect = rectOf('blossomA');
  const tmp = new V(), nrm = new V(), face = new V(), pos = new V();
  const nearFall = (p, pad) => layout.falls.some((f) => Math.hypot(p.x - f.x, p.z - f.z) < f.width / 2 + pad);

  // the headlands stand in front of parts of the cliff: what hangs stops on their grass
  const caps = turfCaps(scene);
  const inHeadland = (q) => caps.find((c) => q.y < c.y + 0.4 && q.y > c.y - 40 && (q.x - c.x) ** 2 + (q.z - c.z) ** 2 < c.radius * c.radius * 1.1);
  const trimmed = (pts) => {
    for (let i = 0; i < pts.length; i++) {
      const c = inHeadland(pts[i]);
      if (!c) continue;
      if (i === 0) return [];
      const a = pts[i - 1], b = pts[i];
      const land = a.y > c.y ? a.clone().lerp(b, Math.min(1, (a.y - c.y) / Math.max(1e-3, a.y - b.y))) : null;
      return land ? [...pts.slice(0, i), land] : pts.slice(0, i);
    }
    return pts;
  };

  function dress(rows, cx, cz, { tag, step, vineScale = 1, depthRows = 7, greens = 1 }) {
    const n = rows[0].length;
    const outward = (p) => new V(p.x - cx, 0, p.z - cz).normalize();
    const wrap = (i) => ((i % n) + n) % n;

    /** Points that lie on the rock under rim point i0, then swing free below it. */
    function drape(i0, k0, reach, lift) {
      const top = rows[k0][i0];
      const o = outward(top);
      const pts = [top.clone().addScaledVector(o, lift * 0.2).add(new V(0, 0.4, 0)), top.clone().addScaledVector(o, lift).add(new V(0, 0.05, 0))];
      for (let k = k0 + 1; k < rows.length - 1 && top.y - pts[pts.length - 1].y < reach; k++) {
        const q = rows[k][i0].clone().addScaledVector(o, lift);
        const last = pts[pts.length - 1];
        // where the rock cuts back under itself, hang straight
        if (Math.hypot(q.x - cx, q.z - cz) < Math.hypot(last.x - cx, last.z - cz) - 1.0) break;
        if (q.y < last.y - 0.4) pts.push(q);
      }
      while (top.y - pts[pts.length - 1].y < reach) {
        const last = pts[pts.length - 1];
        pts.push(new V(last.x + r.float(-0.25, 0.25), last.y - r.float(1.3, 2.1), last.z + r.float(-0.25, 0.25)));
      }
      return { pts: trimmed(pts), o };
    }

    function vine(i0, k0, reach, kind) {
      const top = rows[k0][i0];
      if (nearFall(top, 1.4)) return;
      const { pts, o } = drape(i0, k0, reach, r.float(0.5, 1.5));
      if (pts.length < 3) return;
      const flower = kind !== 'leaf';
      const mb = bucket(flower ? 'bloom' : 'leaf', top, cx, cz, tag);
      const tone = kind === 'wisteria' ? [r.float(0.5, 0.66), r.float(0.42, 0.55), r.float(0.95, 1.1)] : kind === 'sakura' ? [1, 0.9, 0.95] : [r.float(0.34, 0.66), r.float(0.5, 0.74), r.float(0.28, 0.46)];
      nrm.set(o.x, 0.55, o.z).normalize();
      strand(mb, pts, r.float(1.3, 2.9) * (flower ? 1.35 : 1) * vineScale, Math.atan2(o.x, -o.z) + r.float(-0.4, 0.4), flower ? wisteria : vineRect, {
        normal: nrm, taper: 0.2, colorFn: (k) => [tone[0] * (0.75 + 0.45 * k), tone[1] * (0.75 + 0.45 * k), tone[2] * (0.85 + 0.2 * k)], swayFn: (k) => 0.02 + 0.32 * k * k,
      });
      // tufts that thicken the curtain near its root
      const leafMb = bucket('leaf', top, cx, cz, tag);
      for (let j = 1; j < pts.length * 0.6; j++) {
        if (!r.chance(0.5)) continue;
        const size = r.float(0.9, 2.1) * vineScale * (1 - j / pts.length);
        face.set(o.x, 0.35, o.z).add(randDir(r, tmp).multiplyScalar(0.8));
        card(leafMb, pos.copy(pts[j]).add(tmp.set(r.float(-0.6, 0.6), r.float(-0.4, 0.4), r.float(-0.6, 0.6))), face, size, size, r.pick(leafRects), { normal: nrm, color: [r.float(0.22, 0.42), r.float(0.36, 0.54), 0.12], sway: 0.04, roll: r.float(0, 6.28), seg: 1 });
      }
    }

    // curtains off the lip, gathered in clusters with bare rock between
    for (let i = 0; i < n; i += step * 2) {
      const lush = noise2(i * 0.031, 3.1 + cx);
      if (lush < -0.34) continue;
      const count = Math.round(2 + Math.max(0, lush + 0.2) * 15);
      const centre = i + r.int(0, step);
      // flowers gather into whole curtains of wisteria or weeping cherry, never one lone thread
      const flowering = r.chance(0.14) ? (r.chance(0.65) ? 'wisteria' : 'sakura') : 'leaf';
      // a mass of foliage behind the strands, big enough to read from far off
      for (let c = 0; c < count * 0.8; c++) {
        const i0 = wrap(centre + Math.round((r() - r()) * (3 + count * 0.4)));
        const k = Math.floor(Math.pow(r(), 2.2) * Math.min(depthRows, 6));
        const at = rows[k][i0];
        if (nearFall(at, 2.5)) continue;
        const o = outward(at);
        const size = r.float(2.2, 5.6) * vineScale * (1 - k * 0.08);
        const dark = r.float(0.55, 1.05);
        nrm.set(o.x * 0.7, 0.7, o.z * 0.7).normalize();
        face.set(o.x, 0.2, o.z).add(randDir(r, tmp).multiplyScalar(0.55));
        card(bucket('leaf', at, cx, cz, tag), pos.copy(at).addScaledVector(o, r.float(0.5, 1.5)).add(tmp.set(0, r.float(-1.6, 0.4), 0)), face, size, size * r.float(1, 1.45), r.pick(leafRects), { normal: nrm, color: [0.27 * dark + r.float(0, 0.12), 0.46 * dark, 0.12 * dark], sway: 0.05, roll: r.float(-0.5, 0.5), seg: 1 });
      }
      for (let c = 0; c < count; c++) {
        const kind = r.chance(0.7) ? flowering : 'leaf';
        const spread = kind === 'leaf' ? 4 + count * 0.45 : 2.2; // flowering strands hang shoulder to shoulder
        const i0 = wrap(centre + Math.round((r() - r()) * spread));
        vine(i0, 0, kind === 'leaf' ? r.float(2.5, 9) + Math.pow(r(), 3) * depthRows * 3.6 * vineScale : r.float(3, 10) * vineScale, kind);
      }
    }

    // gardens clinging to the ledges, each trailing a few short vines
    const gardens = Math.round((n / step) * 1.6 * greens);
    for (let c = 0; c < gardens; c++) {
      const i0 = r.int(0, n - 1);
      const lip = c % 3 === 0;
      const k = lip ? 0 : r.int(1, Math.min(rows.length - 3, depthRows + 22));
      if (!lip && noise2(i0 * 0.021 + k * 0.17, k * 0.23 + cz) < -0.06) continue;
      if (nearFall(rows[k][i0], 0.6)) continue;
      const big = r.float(2.0, 5.2) * vineScale * (lip ? 0.6 : 1);
      const dark = r.float(0.6, 1.05) * (k > 10 ? 0.75 : 1);
      const bloomy = r.chance(0.05);
      for (let j = 0; j < 9; j++) {
        const at = rows[k][wrap(i0 + r.int(-2, 2))];
        const o = outward(at);
        const mb = bucket(bloomy && j % 2 ? 'bloom' : 'leaf', at, cx, cz, tag);
        pos.copy(at).addScaledVector(o, lip ? r.float(-0.5, 0.7) : r.float(0.3, 1.4)).add(tmp.set(r.float(-1, 1) * big * 0.4, lip ? r.float(0, 0.6) : r.float(-0.4, 0.7), r.float(-1, 1) * big * 0.4));
        nrm.set(o.x * 0.6, 0.9, o.z * 0.6).normalize();
        face.copy(nrm).add(randDir(r, tmp).multiplyScalar(0.8));
        const size = big * r.float(0.55, 0.9);
        const color = bloomy && j % 2 ? [1, 0.9, 0.96] : [0.3 * dark + r.float(0, 0.14), 0.5 * dark, 0.12 * dark];
        card(mb, pos, face, size, size, bloomy && j % 2 ? bloomRect : r.pick(leafRects), { normal: nrm, color, sway: 0.03, roll: r.float(0, 6.28), seg: 1 });
      }
      if (!lip && r.chance(0.7)) for (let j = 0; j < 5; j++) vine(wrap(i0 + r.int(-3, 3)), k, (r.float(2.5, 9) + Math.pow(r(), 2) * 9) * vineScale, 'leaf');
    }

    // great hanging thickets, big enough to read from the far side of the sky
    const thickets = Math.round((n / step) * 0.14 * greens);
    for (let c = 0; c < thickets; c++) {
      const i0 = r.int(0, n - 1), k = 2 + Math.floor(Math.pow(r(), 1.4) * Math.min(rows.length - 8, depthRows + 22));
      if (nearFall(rows[k][i0], 6)) continue;
      const big = r.float(4, 11) * vineScale, dark = r.float(0.5, 0.95), spread = r.int(5, 14);
      for (let j = 0; j < 22; j++) {
        const u = r() - r();
        const at = rows[k][wrap(i0 + Math.round(u * spread))];
        const o = outward(at);
        pos.copy(at).addScaledVector(o, r.float(0.8, 3)).add(tmp.set(0, r.float(-0.55, 0.22) * big * (1 - Math.abs(u)), 0));
        nrm.set(o.x * 0.7, 0.75, o.z * 0.7).normalize();
        face.set(o.x, 0.3, o.z).add(randDir(r, tmp).multiplyScalar(0.6));
        const size = big * r.float(0.55, 1) * (1 - Math.abs(u) * 0.4);
        card(bucket('leaf', at, cx, cz, tag), pos, face, size * 1.2, size, r.pick(leafRects), { normal: nrm, color: [0.28 * dark + r.float(0, 0.1), 0.48 * dark, 0.12 * dark], sway: 0.04, roll: r.float(-0.6, 0.6), seg: 1 });
      }
      for (let j = 0; j < 13; j++) vine(wrap(i0 + Math.round((r() - r()) * spread)), k, (r.float(6, 20) + Math.pow(r(), 2) * 18) * vineScale, 'leaf');
    }

    // little pines and wild cherries that have rooted in the cliff face
    const cliffTrees = Math.round((n / step) * 0.3);
    for (let c = 0; c < cliffTrees; c++) {
      const i0 = r.int(0, n - 1), k = r.int(1, Math.min(rows.length - 4, depthRows + 3));
      const at = rows[k][i0];
      if (nearFall(at, 4) || inHeadland(at)) continue;
      const o = outward(at);
      const pink = r.chance(0.4);
      grove.add(pink ? 'fSakura' : r.pick(['pineC', 'fDark', 'fFresh', 'pineC']), { x: at.x + o.x * 0.9, y: at.y - 0.5, z: at.z + o.z * 0.9, yaw: r.float(0, 6.28), scale: r.float(0.55, 1.15) * vineScale, color: pink ? [1, 0.92, 0.96] : [1.6, 1.7, 1.35] });
    }

    // roots that pour over the edge, grip the stone and end in the open air
    const clusters = Math.round((n / step) * 0.2);
    for (let c = 0; c < clusters; c++) {
      const centre = r.int(0, n - 1);
      const many = r.int(2, 5);
      for (let j = 0; j < many; j++) {
        const i0 = wrap(centre + r.int(-3, 3));
        const k0 = r.chance(0.75) ? 0 : r.int(2, Math.min(rows.length - 4, depthRows + 6));
        if (nearFall(rows[k0][i0], 1)) continue;
        const reach = r.float(4, 22) * vineScale;
        const { pts: path, o } = drape(i0, k0, reach, r.float(0.15, 0.55));
        if (path.length < 4) continue;
        // the rock rows are far apart: cut the long runs up so a root never reads as a straight rod
        const pts = [path[0]];
        for (let s = 1; s < path.length; s++) {
          const cuts = Math.max(1, Math.ceil(path[s].distanceTo(path[s - 1]) / 1.5));
          for (let u = 1; u <= cuts; u++) pts.push(path[s - 1].clone().lerp(path[s], u / cuts));
        }
        // wander sideways as it goes
        const side = new V(-o.z, 0, o.x), phase = r.float(0, 6.28), amp = r.float(0.4, 1.8);
        let run = 0;
        for (let idx = 1, prev = pts[0].clone(); idx < pts.length; idx++) {
          run += pts[idx].distanceTo(prev);
          prev.copy(pts[idx]);
          pts[idx].addScaledVector(side, (Math.sin(run * 0.6 + phase) * amp + Math.sin(run * 1.7 + phase * 2) * 0.22) * Math.min(1, run / 4));
        }
        const mb = bucket('root', rows[k0][i0], cx, cz, tag);
        const rad = r.float(0.1, 0.55) * vineScale;
        const tint = r.float(0.85, 1.2);
        const color = [0.2 * tint, 0.115 * tint, 0.062 * tint];
        // one that starts part way down the face grows out of the stone instead of starting with a blunt end
        const radii = taperRadii(rad, 0.02, pts.length, 0.7).map((v, idx) => (k0 ? v * Math.min(1, 0.15 + idx / 5) : v));
        tube(mb, pts, radii, 5, { color, gnarl: 0.22, seed: c * 7 + j });
        for (let f = 0; f < 3 && pts.length > 4; f++) {
          const a = pts[r.int(1, pts.length - 2)];
          const fork = growPath(r, a, new V(side.x * r.float(-1, 1) + o.x * 0.25, -0.9, side.z * r.float(-1, 1) + o.z * 0.25), r.float(1.5, 6) * vineScale, 5, { lift: -1.2, jitter: 0.35 });
          tube(mb, fork, taperRadii(rad * 0.35, 0.012, fork.length), 3, { color });
        }
      }
    }
  }

  const main = rowsOf(scene.getObjectByName('underside'), 40);
  if (main) dress(main, 0, 0, { tag: 'main', step: 3 });
  for (const it of layout.ISLETS) {
    if (it.far) continue;
    const rows = rowsOf(scene.getObjectByName(`islet-rock:${it.name}`), 20);
    if (rows) dress(rows, it.x, it.z, { tag: it.name, step: 2, vineScale: 0.7, depthRows: 5, greens: 0.8 });
  }
  // thin roots trailing from the stone teeth underneath
  (terrain?.anchors || []).filter((a) => a.spire).forEach((a, i) => {
    if (i % 2) return;
    const mb = bucket('root', a, 0, 0, 'main');
    for (let j = 0; j < 3; j++) {
      const s = new V(a.x + r.float(-1.5, 1.5), a.y + r.float(2, 7), a.z + r.float(-1.5, 1.5));
      const pts = growPath(r, s, new V(r.float(-0.3, 0.3), -1, r.float(-0.3, 0.3)), r.float(6, 17), 8, { jitter: 0.16 });
      tube(mb, pts, taperRadii(r.float(0.08, 0.22), 0.01, pts.length), 4, { color: [0.17, 0.1, 0.058] });
    }
  });

  // ---------- floating boulders ----------
  const rocks = [];
  for (let i = 0; i < 60 && rocks.length < 30; i++) {
    const a = r.float(0, 6.28);
    const y = r.float(-95, 8);
    const d = r.float(318, 408) - Math.max(0, -y - 25) * 0.8;
    const x = Math.cos(a) * d, z = Math.sin(a) * d;
    if (layout.ISLETS.some((it) => Math.hypot(x - it.x, z - it.z) < it.r + 22)) continue;
    if (layout.falls.some((f) => Math.hypot(x - f.x, z - f.z) < 40)) continue;
    if (rocks.some((q) => Math.hypot(x - q.x, z - q.z) < 24)) continue;
    rocks.push({ x, y, z, s: Math.pow(r(), 1.8) * 8 + 1.8 });
  }
  // the cliff bulges far out in places: move any boulder that would sit inside it out into clear air
  for (const q of rocks) {
    const touching = () => main?.some((row) => row.some((p) => p.y > q.y - q.s * 2 - 2 && p.y < q.y + q.s + 2 && Math.hypot(p.x - q.x, p.z - q.z) < q.s * 1.3 + 3));
    for (let n = 0; n < 20 && touching(); n++) { q.x *= 1.03; q.z *= 1.03; }
  }
  const stoneParts = [[], [], [], []];
  rocks.forEach((q, idx) => {
    const raw = new THREE.IcosahedronGeometry(1, q.s > 4 ? 5 : 3);
    raw.deleteAttribute('normal');
    raw.deleteAttribute('uv');
    const g = mergeVertices(raw);
    const p = g.attributes.position;
    const uv = new Float32Array(p.count * 2), col = new Float32Array(p.count * 3);
    for (let i = 0; i < p.count; i++) {
      let x = p.getX(i), y = p.getY(i), z = p.getZ(i);
      const k = 1 + kit.noise.fbm3(x * 1.4 + idx, y * 1.4, z * 1.4, 4) * 0.85 - Math.abs(kit.noise.noise3(x * 3 - idx, y * 3, z * 3)) * 0.3;
      x *= k; z *= k; y *= k;
      if (y > 0.22) y = 0.22 + (y - 0.22) * 0.18;
      else if (y < 0) { const pinch = 1 + y * 0.42; x *= pinch; z *= pinch; y *= 1.75; }
      p.setXYZ(i, q.x + x * q.s, q.y + y * q.s, q.z + z * q.s);
      uv[i * 2] = (x + y * 0.63) * q.s; uv[i * 2 + 1] = (z + y * 0.77) * q.s;
      const band = 0.82 + 0.24 * Math.sin(y * 9 + idx) + kit.noise.noise3(x * 5, y * 5, z * 5) * 0.2;
      col.set([band * 1.05, band * 0.9, band * 0.82], i * 3);
    }
    g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
    g.setAttribute('color', new THREE.BufferAttribute(col, 3));
    g.computeVertexNormals();
    stoneParts[Math.floor(((Math.atan2(q.z, q.x) / (Math.PI * 2)) + 0.5) * 3.999)].push(g);
    // each carries a little garden and trails of vine
    const top = q.y + q.s * 0.23;
    if (q.s > 3.2) grove.add(r.pick(['pineC', 'shidareB', 'pineB', 'yoshinoA', 'fFresh']), { x: q.x + r.float(-0.2, 0.2) * q.s, y: top - 0.5, z: q.z + r.float(-0.2, 0.2) * q.s, yaw: r.float(0, 6.28), scale: Math.min(1, q.s / 8) * r.float(0.75, 1.05), color: [1.6, 1.7, 1.35] });
    const mb = bucket('leaf', q, q.x, q.z, 'float');
    for (let j = 0; j < Math.round(q.s * 7); j++) {
      const a = r.float(0, 6.28), d = Math.sqrt(r()) * q.s * 0.75;
      pos.set(q.x + Math.cos(a) * d, top + r.float(-0.15, 0.35), q.z + Math.sin(a) * d);
      face.set(0, 1, 0).add(randDir(r, tmp).multiplyScalar(0.8));
      card(mb, pos, face, 1.1, 1.1, r.pick(leafRects), { normal: nrm.set(0, 1, 0), color: [r.float(0.3, 0.55), r.float(0.45, 0.65), 0.13], sway: 0.03, roll: r.float(0, 6.28), seg: 1 });
    }
    for (let j = 0; j < Math.round(q.s * 1.6); j++) {
      const a = r.float(0, 6.28);
      const s = new V(q.x + Math.cos(a) * q.s * 0.85, top, q.z + Math.sin(a) * q.s * 0.85);
      const L = r.float(0.5, 1.6) * q.s;
      const pts = [s, s.clone().add(new V(Math.cos(a) * 0.5, -L * 0.3, Math.sin(a) * 0.5)), s.clone().add(new V(Math.cos(a) * 0.55, -L * 0.65, Math.sin(a) * 0.55)), s.clone().add(new V(Math.cos(a) * 0.5, -L, Math.sin(a) * 0.5))];
      const tone = [r.float(0.55, 0.9), r.float(0.75, 1), 0.5];
      strand(mb, pts, r.float(0.8, 1.6), Math.atan2(Math.cos(a), -Math.sin(a)), vineRect, { normal: nrm.set(Math.cos(a), 0.6, Math.sin(a)).normalize(), colorFn: () => tone, swayFn: (k) => 0.3 * k * k });
    }
  });

  for (const list of stoneParts) {
    if (!list.length) continue;
    const mesh = new THREE.Mesh(mergeGeometries(list, false), mats.rock);
    mesh.name = 'floating-rock';
    mesh.castShadow = false;
    mesh.receiveShadow = true;
    mesh.matrixAutoUpdate = false;
    root.add(mesh);
  }
  for (const { kind, mb } of sectors.values()) {
    if (!mb.i.length) continue;
    const mat = kind === 'leaf' ? mats.leaf : kind === 'bloom' ? mats.blossom : mats.stem;
    const mesh = new THREE.Mesh(mb.build({ smooth: false }), mat);
    mesh.name = `underside-${kind}`;
    mesh.castShadow = false;
    mesh.receiveShadow = true;
    mesh.matrixAutoUpdate = false;
    mats.dress(mesh);
    root.add(mesh);
  }
}
