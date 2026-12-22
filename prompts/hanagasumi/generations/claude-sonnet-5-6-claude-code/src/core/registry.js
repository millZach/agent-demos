// Shared registries modules cooperate through: occupied ground (footprints) and places for people and animals (spots).
import * as THREE from 'three';
import { segDist, pointInPolygon } from '../layout/index.js';

const CELL = 8;

export function createFootprints() {
  let grid = new Map();
  let all = [];

  function bounds(s) {
    if (s.polygon || s.pts) {
      const pts = s.polygon || s.pts, pad = s.pts ? (s.width || 1) / 2 : 0;
      const xs = pts.map((p) => p[0]), zs = pts.map((p) => p[1]);
      return [Math.min(...xs) - pad, Math.max(...xs) + pad, Math.min(...zs) - pad, Math.max(...zs) + pad];
    }
    const r = s.r ?? Math.hypot(s.w, s.d) / 2;
    return [s.x - r, s.x + r, s.z - r, s.z + r];
  }
  function touches(s, x, z, r) {
    if (s.polygon) {
      if (pointInPolygon(x, z, s.polygon)) return true;
      if (r <= 0) return false;
      for (let i = 0, j = s.polygon.length - 1; i < s.polygon.length; j = i++) if (segDist(x, z, s.polygon[j][0], s.polygon[j][1], s.polygon[i][0], s.polygon[i][1]).d < r) return true;
      return false;
    }
    if (s.pts) return segDist(x, z, s.pts[0][0], s.pts[0][1], s.pts[1][0], s.pts[1][1]).d < (s.width || 1) / 2 + r;
    if (s.r !== undefined) return Math.hypot(x - s.x, z - s.z) < s.r + r;
    const c = Math.cos(s.yaw || 0), sn = Math.sin(s.yaw || 0);
    const dx = x - s.x, dz = z - s.z;
    const lx = dx * c - dz * sn, lz = dx * sn + dz * c;
    return Math.hypot(Math.max(Math.abs(lx) - s.w / 2, 0), Math.max(Math.abs(lz) - s.d / 2, 0)) <= r;
  }
  function insert(entry) {
    const [x0, x1, z0, z1] = bounds(entry.shape);
    for (let i = Math.floor(x0 / CELL); i <= Math.floor(x1 / CELL); i++) for (let j = Math.floor(z0 / CELL); j <= Math.floor(z1 / CELL); j++) {
      const key = i * 10000 + j;
      let cell = grid.get(key);
      if (!cell) grid.set(key, (cell = []));
      cell.push(entry);
    }
  }
  const api = {
    /** shape: {x,z,r} | {x,z,w,d,yaw} | {pts:[[x,z],...], width} | {polygon:[[x,z],...]}; kind e.g. 'building','road','water','tree'. */
    add(shape, kind = 'thing', owner = 'core') {
      const shapes = shape.pts && shape.pts.length > 2 ? shape.pts.slice(1).map((p, i) => ({ pts: [shape.pts[i], p], width: shape.width })) : [shape];
      for (const s of shapes) { const e = { shape: s, kind, owner }; all.push(e); insert(e); }
    },
    /** First footprint within r of (x,z), or null. opts.ignore = ['road'] etc, opts.only = ['building']. */
    hit(x, z, r = 0.5, { ignore = null, only = null } = {}) {
      for (let i = Math.floor((x - r) / CELL); i <= Math.floor((x + r) / CELL); i++) for (let j = Math.floor((z - r) / CELL); j <= Math.floor((z + r) / CELL); j++) {
        const cell = grid.get(i * 10000 + j);
        if (!cell) continue;
        for (const e of cell) {
          if (ignore && ignore.includes(e.kind)) continue;
          if (only && !only.includes(e.kind)) continue;
          if (touches(e.shape, x, z, r)) return e;
        }
      }
      return null;
    },
    blocked(x, z, r = 0.5, opts) { return api.hit(x, z, r, opts) !== null; },
    list(kind) { return all.filter((e) => !kind || e.kind === kind); },
    removeOwner(owner) {
      all = all.filter((e) => e.owner !== owner);
      grid = new Map();
      all.forEach(insert);
    },
    /** Pre-register the plan so modules built in parallel know where roads, water and buildings will be. */
    addLayout(layout) {
      for (const r of layout.roads) api.add({ pts: r.pts, width: r.width }, 'road', 'layout');
      api.add({ pts: layout.toriiPath.map((p) => [p[0], p[2]]), width: 3.6 }, 'road', 'layout');
      for (const r of layout.rivers) for (let i = 0; i + 1 < r.pts.length; i++) api.add({ pts: [[r.pts[i][0], r.pts[i][1]], [r.pts[i + 1][0], r.pts[i + 1][1]]], width: r.pts[i][3] + 1 }, 'water', 'layout');
      for (const c of layout.canals) api.add({ pts: c.pts, width: c.width + 1.4 }, 'water', 'layout');
      api.add({ polygon: layout.lake.polygon }, 'water', 'layout');
      for (const p of layout.ponds) api.add({ x: p.x, z: p.z, r: p.r + 0.5 }, 'water', 'layout');
      for (const p of layout.paddies) api.add({ polygon: p.polygon }, 'paddy', 'layout');
      for (const l of layout.lots) api.add({ x: l.x, z: l.z, w: l.w, d: l.d, yaw: l.yaw }, 'lot', 'layout');
      for (const h of layout.villagePads) api.add({ x: h.x, z: h.z, w: h.w, d: h.d, yaw: h.yaw }, 'lot', 'layout');
      for (const f of layout.fields) api.add({ x: f.x, z: f.z, w: f.w, d: f.d, yaw: f.yaw }, 'field', 'layout');
      for (const p of layout.PLAZAS) api.add({ x: (p.x0 + p.x1) / 2, z: (p.z0 + p.z1) / 2, w: p.x1 - p.x0, d: p.z1 - p.z0 }, 'plaza', 'layout');
      const rect = (r) => api.add({ x: (r.x0 + r.x1) / 2, z: (r.z0 + r.z1) / 2, w: r.x1 - r.x0, d: r.z1 - r.z0 }, 'landmark', 'layout');
      rect(layout.CASTLE.platform);
      rect(layout.GRAND_PAGODA.platform);
      api.add({ x: layout.TEMPLE.hall.x, z: layout.TEMPLE.hall.z, w: layout.TEMPLE.hall.w, d: layout.TEMPLE.hall.d }, 'landmark', 'layout');
      rect(layout.TEMPLE.gravel);
      api.add({ x: layout.SHRINE.x, z: layout.SHRINE.z, r: layout.SHRINE.r - 3 }, 'landmark', 'layout');
      for (const p of layout.SMALL_PAGODAS) api.add({ x: p.x, z: p.z, r: p.size * 0.75 }, 'landmark', 'layout');
      api.add({ x: layout.GIANT_SAKURA.x, z: layout.GIANT_SAKURA.z, r: 6 }, 'landmark', 'layout');
      api.add({ x: layout.WATER_WHEEL.x, z: layout.WATER_WHEEL.z, r: 4 }, 'landmark', 'layout');
    },
  };
  return api;
}

export function createSpots(log = console.warn) {
  let all = [];
  const vec = (p) => (p && p.isVector3 ? p.clone() : new THREE.Vector3(...(p || [0, 0, 0])));
  return {
    /**
     * {type, position:[x,y,z]|Vector3 (feet), yaw, path:[[x,y,z]...], loop, parent:Object3D (position is then local), ...extra}
     * types: fish row vendor shop picnic walk sweep farm pray drum kite tea carry sit woodwork cat deer koi perch crane
     */
    add(spot, owner = 'core') {
      if (!spot || !spot.type || (!spot.position && !spot.path)) { log(`spots.add from ${owner}: needs type and position or path`); return null; }
      const path = spot.path ? spot.path.map(vec) : null;
      const s = { yaw: 0, parent: null, ...spot, path, position: spot.position ? vec(spot.position) : path[0].clone(), owner };
      if (!Number.isFinite(s.position.x + s.position.y + s.position.z)) { log(`spots.add from ${owner}: non-finite position for ${s.type}`); return null; }
      all.push(s);
      return s;
    },
    list(type) { return type ? all.filter((s) => s.type === type) : all.slice(); },
    counts() { return all.reduce((o, s) => ((o[s.type] = (o[s.type] || 0) + 1), o), {}); },
    removeOwner(owner) { all = all.filter((s) => s.owner !== owner); },
  };
}
