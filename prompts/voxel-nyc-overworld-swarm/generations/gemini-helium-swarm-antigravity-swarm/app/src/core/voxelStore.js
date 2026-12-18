/**
 * High-performance Y-innermost flat Uint8Array voxel storage, chunk dirty
 * tracking, geometric carving/stamping helpers, and deterministic PRNG/noise.
 * Zero external dependencies.
 */

import {
  WORLD_Y,
  WORLD_MIN_X,
  WORLD_MAX_X,
  WORLD_MIN_Z,
  WORLD_MAX_Z,
  GRID_X,
  GRID_Z,
  GRID_CHUNKS_X,
  GRID_CHUNKS_Z,
  BLOCK,
  BLOCK_PROPS,
} from './contracts.js';

export class VoxelStore {
  constructor() {
    this.blocks = new Uint8Array(GRID_X * WORLD_Y * GRID_Z);
    this.chunkMaxY = new Uint8Array(GRID_CHUNKS_X * GRID_CHUNKS_Z);
    this.dirtyChunks = new Set();
    this.trackDirty = true;
    this.dynamicLights = [];
    this.steamVents = [];
    this.landmarks = {};
  }

  inBounds(x, y, z) {
    const ix = Math.floor(x);
    const iy = Math.floor(y);
    const iz = Math.floor(z);
    return (
      ix >= WORLD_MIN_X && ix < WORLD_MAX_X &&
      iy >= 0 && iy < WORLD_Y &&
      iz >= WORLD_MIN_Z && iz < WORLD_MAX_Z
    );
  }

  get(x, y, z) {
    const ix = Math.floor(x);
    const iy = Math.floor(y);
    const iz = Math.floor(z);
    if (
      ix < WORLD_MIN_X || ix >= WORLD_MAX_X ||
      iy < 0 || iy >= WORLD_Y ||
      iz < WORLD_MIN_Z || iz >= WORLD_MAX_Z
    ) {
      return BLOCK.AIR;
    }
    const gx = ix - WORLD_MIN_X;
    const gz = iz - WORLD_MIN_Z;
    return this.blocks[(gz * GRID_X + gx) * WORLD_Y + iy];
  }

  set(x, y, z, id) {
    const ix = Math.floor(x);
    const iy = Math.floor(y);
    const iz = Math.floor(z);
    if (
      ix < WORLD_MIN_X || ix >= WORLD_MAX_X ||
      iy < 0 || iy >= WORLD_Y ||
      iz < WORLD_MIN_Z || iz >= WORLD_MAX_Z
    ) {
      return false;
    }
    const gx = ix - WORLD_MIN_X;
    const gz = iz - WORLD_MIN_Z;
    const idx = (gz * GRID_X + gx) * WORLD_Y + iy;
    const val = id & 0xff;
    if (this.blocks[idx] === val) {
      return false;
    }
    this.blocks[idx] = val;

    const gcx = gx >> 4;
    const gcz = gz >> 4;
    const cIdx = gcz * GRID_CHUNKS_X + gcx;
    if (val !== BLOCK.AIR && iy > this.chunkMaxY[cIdx]) {
      this.chunkMaxY[cIdx] = iy;
    }

    if (this.trackDirty) {
      this.dirtyChunks.add(cIdx);
      const lx = gx & 15;
      const lz = gz & 15;
      if (lx === 0 && gcx > 0) this.dirtyChunks.add(cIdx - 1);
      else if (lx === 15 && gcx + 1 < GRID_CHUNKS_X) this.dirtyChunks.add(cIdx + 1);
      if (lz === 0 && gcz > 0) this.dirtyChunks.add(cIdx - GRID_CHUNKS_X);
      else if (lz === 15 && gcz + 1 < GRID_CHUNKS_Z) this.dirtyChunks.add(cIdx + GRID_CHUNKS_X);
    }
    return true;
  }

  setIfAir(x, y, z, id) {
    const ix = Math.floor(x);
    const iy = Math.floor(y);
    const iz = Math.floor(z);
    if (
      ix < WORLD_MIN_X || ix >= WORLD_MAX_X ||
      iy < 0 || iy >= WORLD_Y ||
      iz < WORLD_MIN_Z || iz >= WORLD_MAX_Z
    ) {
      return false;
    }
    const gx = ix - WORLD_MIN_X;
    const gz = iz - WORLD_MIN_Z;
    const idx = (gz * GRID_X + gx) * WORLD_Y + iy;
    if (this.blocks[idx] !== BLOCK.AIR) {
      return false;
    }
    return this.set(ix, iy, iz, id);
  }

  fillBox(x0, y0, z0, x1, y1, z1, id) {
    let minX = Math.floor(Math.min(x0, x1));
    let maxX = Math.floor(Math.max(x0, x1));
    let minY = Math.floor(Math.min(y0, y1));
    let maxY = Math.floor(Math.max(y0, y1));
    let minZ = Math.floor(Math.min(z0, z1));
    let maxZ = Math.floor(Math.max(z0, z1));

    if (
      maxX < WORLD_MIN_X || minX >= WORLD_MAX_X ||
      maxY < 0 || minY >= WORLD_Y ||
      maxZ < WORLD_MIN_Z || minZ >= WORLD_MAX_Z
    ) {
      return;
    }
    if (minX < WORLD_MIN_X) minX = WORLD_MIN_X;
    if (maxX >= WORLD_MAX_X) maxX = WORLD_MAX_X - 1;
    if (minY < 0) minY = 0;
    if (maxY >= WORLD_Y) maxY = WORLD_Y - 1;
    if (minZ < WORLD_MIN_Z) minZ = WORLD_MIN_Z;
    if (maxZ >= WORLD_MAX_Z) maxZ = WORLD_MAX_Z - 1;

    const gxMin = minX - WORLD_MIN_X;
    const gxMax = maxX - WORLD_MIN_X;
    const gzMin = minZ - WORLD_MIN_Z;
    const gzMax = maxZ - WORLD_MIN_Z;

    const val = id & 0xff;
    const blocks = this.blocks;
    const chunkMaxY = this.chunkMaxY;

    for (let gz = gzMin; gz <= gzMax; gz++) {
      const zBase = gz * GRID_X;
      const czOffset = (gz >> 4) * GRID_CHUNKS_X;
      for (let gx = gxMin; gx <= gxMax; gx++) {
        const colBase = (zBase + gx) * WORLD_Y;
        blocks.fill(val, colBase + minY, colBase + maxY + 1);
        if (val !== BLOCK.AIR) {
          const cIdx = czOffset + (gx >> 4);
          if (maxY > chunkMaxY[cIdx]) {
            chunkMaxY[cIdx] = maxY;
          }
        }
      }
    }

    if (this.trackDirty) {
      const cMinX = Math.max(0, (gxMin - 1) >> 4);
      const cMaxX = Math.min(GRID_CHUNKS_X - 1, (gxMax + 1) >> 4);
      const cMinZ = Math.max(0, (gzMin - 1) >> 4);
      const cMaxZ = Math.min(GRID_CHUNKS_Z - 1, (gzMax + 1) >> 4);
      for (let gcz = cMinZ; gcz <= cMaxZ; gcz++) {
        const row = gcz * GRID_CHUNKS_X;
        for (let gcx = cMinX; gcx <= cMaxX; gcx++) {
          this.dirtyChunks.add(row + gcx);
        }
      }
    }
  }

  fillHollowBox(x0, y0, z0, x1, y1, z1, wallId, floorId = wallId, roofId = wallId) {
    const minX = Math.floor(Math.min(x0, x1));
    const maxX = Math.floor(Math.max(x0, x1));
    const minY = Math.floor(Math.min(y0, y1));
    const maxY = Math.floor(Math.max(y0, y1));
    const minZ = Math.floor(Math.min(z0, z1));
    const maxZ = Math.floor(Math.max(z0, z1));

    // Floor slab
    this.fillBox(minX, minY, minZ, maxX, minY, maxZ, floorId);
    if (maxY === minY) return;

    // Roof slab
    this.fillBox(minX, maxY, minZ, maxX, maxY, maxZ, roofId);
    if (maxY - minY < 2) return;

    // Four perimeter walls spanning between floor and roof
    const wMinY = minY + 1;
    const wMaxY = maxY - 1;
    this.fillBox(minX, wMinY, minZ, maxX, wMaxY, minZ, wallId);
    if (maxZ > minZ) {
      this.fillBox(minX, wMinY, maxZ, maxX, wMaxY, maxZ, wallId);
    }
    if (maxZ - minZ >= 2) {
      this.fillBox(minX, wMinY, minZ + 1, minX, wMaxY, maxZ - 1, wallId);
      if (maxX > minX) {
        this.fillBox(maxX, wMinY, minZ + 1, maxX, wMaxY, maxZ - 1, wallId);
      }
    }
  }

  fillCylinder(cx, y0, cz, radius, height, id, hollow = false) {
    const h = Math.floor(height);
    if (h <= 0 || radius < 0) return;

    const r = Math.max(0, radius);
    const rCeil = Math.ceil(r);
    const r2 = r * r + 0.001;
    const innerR = Math.max(0, r - 1.0);
    const innerR2 = hollow ? innerR * innerR : -1;

    const baseX = Math.floor(cx);
    const baseY = Math.floor(y0);
    const baseZ = Math.floor(cz);
    const maxY = Math.min(WORLD_Y - 1, baseY + h - 1);
    const minY = Math.max(0, baseY);
    if (minY > maxY) return;

    for (let dz = -rCeil; dz <= rCeil; dz++) {
      const z = baseZ + dz;
      if (z < WORLD_MIN_Z || z >= WORLD_MAX_Z) continue;
      for (let dx = -rCeil; dx <= rCeil; dx++) {
        const x = baseX + dx;
        if (x < WORLD_MIN_X || x >= WORLD_MAX_X) continue;
        const dist2 = dx * dx + dz * dz;
        if (dist2 > r2) continue;
        if (hollow && dist2 < innerR2) continue;
        this.fillBox(x, minY, z, x, maxY, z, id);
      }
    }
  }

  drawLine3D(x0, y0, z0, x1, y1, z1, id, thickness = 1) {
    const dx = x1 - x0;
    const dy = y1 - y0;
    const dz = z1 - z0;
    const steps = Math.max(1, Math.ceil(Math.max(Math.abs(dx), Math.abs(dy), Math.abs(dz))));
    const t = Math.max(1, Math.round(thickness));
    const rLow = -Math.floor((t - 1) / 2);
    const rHigh = Math.ceil((t - 1) / 2);
    const radius2 = (t * 0.5) * (t * 0.5) + 0.25;

    for (let i = 0; i <= steps; i++) {
      const f = i / steps;
      const px = Math.round(x0 + dx * f);
      const py = Math.round(y0 + dy * f);
      const pz = Math.round(z0 + dz * f);
      if (t === 1) {
        this.set(px, py, pz, id);
      } else if (t === 2) {
        this.fillBox(px + rLow, py + rLow, pz + rLow, px + rHigh, py + rHigh, pz + rHigh, id);
      } else {
        for (let oy = rLow; oy <= rHigh; oy++) {
          for (let oz = rLow; oz <= rHigh; oz++) {
            for (let ox = rLow; ox <= rHigh; ox++) {
              if (ox * ox + oy * oy + oz * oz <= radius2) {
                this.set(px + ox, py + oy, pz + oz, id);
              }
            }
          }
        }
      }
    }
  }

  /**
   * Builds a semicircular arch rising upward from y0.
   * axis = 'x': spans horizontally along X (XY plane), extruded `depth` voxels along Z.
   * axis = 'z': spans horizontally along Z (ZY plane), extruded `depth` voxels along X.
   */
  fillArch(cx, y0, cz, radius, thickness, depth, axis, id) {
    const rOut = Math.max(1, radius);
    const thick = Math.max(1, thickness);
    const rIn = Math.max(0, rOut - thick);
    const rOut2 = rOut * rOut + 0.001;
    const rIn2 = rIn * rIn;
    const rCeil = Math.ceil(rOut);
    const dHalfLow = -Math.floor((Math.max(1, Math.round(depth)) - 1) / 2);
    const dHalfHigh = Math.ceil((Math.max(1, Math.round(depth)) - 1) / 2);
    const baseX = Math.floor(cx);
    const baseY = Math.floor(y0);
    const baseZ = Math.floor(cz);
    const alongZ = axis === 'z' || axis === 'Z';

    for (let dy = 0; dy <= rCeil; dy++) {
      const y = baseY + dy;
      if (y < 0 || y >= WORLD_Y) continue;
      for (let du = -rCeil; du <= rCeil; du++) {
        const dist2 = du * du + dy * dy;
        if (dist2 > rOut2 || dist2 < rIn2) continue;
        if (alongZ) {
          this.fillBox(baseX + dHalfLow, y, baseZ + du, baseX + dHalfHigh, y, baseZ + du, id);
        } else {
          this.fillBox(baseX + du, y, baseZ + dHalfLow, baseX + du, y, baseZ + dHalfHigh, id);
        }
      }
    }
  }

  getHighestSolidY(x, z) {
    const ix = Math.floor(x);
    const iz = Math.floor(z);
    if (ix < WORLD_MIN_X || ix >= WORLD_MAX_X || iz < WORLD_MIN_Z || iz >= WORLD_MAX_Z) {
      return -1;
    }
    const gx = ix - WORLD_MIN_X;
    const gz = iz - WORLD_MIN_Z;
    const cIdx = (gz >> 4) * GRID_CHUNKS_X + (gx >> 4);
    const startY = Math.min(WORLD_Y - 1, this.chunkMaxY[cIdx]);
    const colBase = (gz * GRID_X + gx) * WORLD_Y;
    const blocks = this.blocks;
    for (let y = startY; y >= 0; y--) {
      const id = blocks[colBase + y];
      if (id !== BLOCK.AIR && BLOCK_PROPS[id]?.solid) {
        return y;
      }
    }
    return -1;
  }

  addLight(light) {
    if (!light) return null;
    const entry = {
      x: light.x ?? 0,
      y: light.y ?? 0,
      z: light.z ?? 0,
      r: light.r ?? 1.0,
      g: light.g ?? 0.9,
      b: light.b ?? 0.7,
      intensity: light.intensity ?? 1.0,
      radius: light.radius ?? 14.0,
      flicker: light.flicker ?? 0.0,
      police: Boolean(light.police),
    };
    this.dynamicLights.push(entry);
    return entry;
  }

  addSteamVent(x, y, z) {
    const vent = { x, y, z };
    this.steamVents.push(vent);
    return vent;
  }

  getChunkIndex(cx, cz) {
    return cz * GRID_CHUNKS_X + cx;
  }

  markChunkDirty(cx, cz) {
    if (cx < 0 || cx >= GRID_CHUNKS_X || cz < 0 || cz >= GRID_CHUNKS_Z) return;
    this.dirtyChunks.add(cz * GRID_CHUNKS_X + cx);
  }

  markAllDirty() {
    const total = GRID_CHUNKS_X * GRID_CHUNKS_Z;
    for (let i = 0; i < total; i++) {
      this.dirtyChunks.add(i);
    }
  }
}

export function mulberry32(seed = 1337) {
  let a = seed >>> 0;
  return function next() {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export function hash2D(x, z, seed = 0) {
  let h = Math.imul(Math.floor(x), 374761393);
  h = (h + Math.imul(Math.floor(z), 668265263)) | 0;
  h = (h + Math.imul(seed | 0, 1442695041)) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
}

export function valueNoise2D(x, z, seed = 0) {
  const x0 = Math.floor(x);
  const z0 = Math.floor(z);
  const fx = x - x0;
  const fz = z - z0;
  const ux = fx * fx * (3 - 2 * fx);
  const uz = fz * fz * (3 - 2 * fz);

  const n00 = hash2D(x0, z0, seed);
  const n10 = hash2D(x0 + 1, z0, seed);
  const n01 = hash2D(x0, z0 + 1, seed);
  const n11 = hash2D(x0 + 1, z0 + 1, seed);

  const nx0 = n00 + (n10 - n00) * ux;
  const nx1 = n01 + (n11 - n01) * ux;
  return nx0 + (nx1 - nx0) * uz;
}

export function fbm2D(x, z, octaves = 4, seed = 0) {
  let value = 0;
  let amplitude = 0.5;
  let frequency = 1.0;
  let norm = 0;
  const count = Math.max(1, Math.floor(octaves));

  for (let i = 0; i < count; i++) {
    value += valueNoise2D(x * frequency, z * frequency, seed + i * 1013) * amplitude;
    norm += amplitude;
    amplitude *= 0.5;
    frequency *= 2.02;
  }
  return value / norm;
}
