// Face-Culled Voxel Chunk Mesher with Per-Vertex Smooth Minecraft AO, Sky/Block Light Interpolation,
// Surface vs Underground Layer Separation (for Live X-Ray Subway Cutaway!), and Custom Shapes.
import * as THREE from '../vendor/three.module.js';
import { WORLD_X, WORLD_Y, WORLD_Z, CHUNK_SIZE } from './config.js';
import { B, BLOCKS, ATLAS_COLS, isOpaque } from './blocks.js';

const REGION_SIZE = 32; // Batch into 32x32 XZ regions for low draw calls + fast edits!
const REG_X = Math.ceil(WORLD_X / REGION_SIZE);
const REG_Z = Math.ceil(WORLD_Z / REGION_SIZE);

// Standard 6 cube faces with outward normal, 4 CCW vertex positions, and UV coords
const FACES = [
  // +Y (top)
  {
    dir: [0, 1, 0], tileSlot: 0,
    verts: [[0, 1, 1], [1, 1, 1], [1, 1, 0], [0, 1, 0]],
    uvs: [[0, 1], [1, 1], [1, 0], [0, 0]],
    aoAxes: [[1, 0, 0], [0, 0, 1]],
  },
  // -Y (bottom)
  {
    dir: [0, -1, 0], tileSlot: 2,
    verts: [[0, 0, 0], [1, 0, 0], [1, 0, 1], [0, 0, 1]],
    uvs: [[0, 1], [1, 1], [1, 0], [0, 0]],
    aoAxes: [[1, 0, 0], [0, 0, 1]],
  },
  // +X (east)
  {
    dir: [1, 0, 0], tileSlot: 1,
    verts: [[1, 0, 1], [1, 0, 0], [1, 1, 0], [1, 1, 1]],
    uvs: [[0, 1], [1, 1], [1, 0], [0, 0]],
    aoAxes: [[0, 1, 0], [0, 0, 1]],
  },
  // -X (west)
  {
    dir: [-1, 0, 0], tileSlot: 1,
    verts: [[0, 0, 0], [0, 0, 1], [0, 1, 1], [0, 1, 0]],
    uvs: [[0, 1], [1, 1], [1, 0], [0, 0]],
    aoAxes: [[0, 1, 0], [0, 0, 1]],
  },
  // +Z (south)
  {
    dir: [0, 0, 1], tileSlot: 1,
    verts: [[0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]],
    uvs: [[0, 1], [1, 1], [1, 0], [0, 0]],
    aoAxes: [[1, 0, 0], [0, 1, 0]],
  },
  // -Z (north)
  {
    dir: [0, 0, -1], tileSlot: 1,
    verts: [[1, 0, 0], [0, 0, 0], [0, 1, 0], [1, 1, 0]],
    uvs: [[0, 1], [1, 1], [1, 0], [0, 0]],
    aoAxes: [[1, 0, 0], [0, 1, 0]],
  },
];

function makeBucket() {
  return {
    pos: [],
    norm: [],
    tile: [],
    luv: [],
    ao: [],
    sky: [],
    blk: [],
    meta: [],
    idx: [],
  };
}

function makeWaterBucket() {
  return { pos: [], shore: [], idx: [] };
}

function pushQuad(b, p0, p1, p2, p3, nx, ny, nz, tx, ty, uvs, aos, skies, blks, wind, wet) {
  const base = b.pos.length / 3;
  b.pos.push(...p0, ...p1, ...p2, ...p3);
  for (let i = 0; i < 4; i++) {
    b.norm.push(nx, ny, nz);
    b.tile.push(tx, ty);
    b.luv.push(uvs[i][0], uvs[i][1]);
    b.ao.push(aos[i]);
    b.sky.push(skies[i]);
    b.blk.push(blks[i]);
    b.meta.push(wind, wet);
  }
  // Anisotropy fix: flip quad diagonal when opposite AO differs!
  if (aos[0] + aos[2] > aos[1] + aos[3]) {
    b.idx.push(base, base + 1, base + 2, base, base + 2, base + 3);
  } else {
    b.idx.push(base + 1, base + 2, base + 3, base + 1, base + 3, base);
  }
}

function pushBox(b, x, y, z, w, h, d, tx, ty, sky, blk, wind = 0, wet = 0) {
  const x0 = x + (1 - w) * 0.5, x1 = x0 + w;
  const z0 = z + (1 - d) * 0.5, z1 = z0 + d;
  const y0 = y, y1 = y + h;
  const uvs = [[0, 1], [1, 1], [1, 0], [0, 0]];
  const ones = [0.95, 0.95, 0.95, 0.95];
  const ss = [sky, sky, sky, sky];
  const bb = [blk, blk, blk, blk];
  pushQuad(b, [x0, y1, z1], [x1, y1, z1], [x1, y1, z0], [x0, y1, z0], 0, 1, 0, tx, ty, uvs, ones, ss, bb, wind, wet);
  pushQuad(b, [x0, y0, z0], [x1, y0, z0], [x1, y0, z1], [x0, y0, z1], 0, -1, 0, tx, ty, uvs, ones, ss, bb, wind, wet);
  pushQuad(b, [x1, y0, z1], [x1, y0, z0], [x1, y1, z0], [x1, y1, z1], 1, 0, 0, tx, ty, uvs, ones, ss, bb, wind, wet);
  pushQuad(b, [x0, y0, z0], [x0, y0, z1], [x0, y1, z1], [x0, y1, z0], -1, 0, 0, tx, ty, uvs, ones, ss, bb, wind, wet);
  pushQuad(b, [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1], 0, 0, 1, tx, ty, uvs, ones, ss, bb, wind, wet);
  pushQuad(b, [x1, y0, z0], [x0, y0, z0], [x0, y1, z0], [x1, y1, z0], 0, 0, -1, tx, ty, uvs, ones, ss, bb, wind, wet);
}

function finalizeGeo(b) {
  if (b.idx.length === 0) return null;
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(b.pos, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(b.norm, 3));
  g.setAttribute('aTile', new THREE.Float32BufferAttribute(b.tile, 2));
  g.setAttribute('aLocalUV', new THREE.Float32BufferAttribute(b.luv, 2));
  g.setAttribute('aAO', new THREE.Float32BufferAttribute(b.ao, 1));
  g.setAttribute('aSky', new THREE.Float32BufferAttribute(b.sky, 1));
  g.setAttribute('aBlock', new THREE.Float32BufferAttribute(b.blk, 1));
  g.setAttribute('aMeta', new THREE.Float32BufferAttribute(b.meta, 2));
  g.setIndex(b.idx);
  g.computeBoundingSphere();
  return g;
}

function finalizeWaterGeo(w) {
  if (w.idx.length === 0) return null;
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(w.pos, 3));
  g.setAttribute('aShore', new THREE.Float32BufferAttribute(w.shore, 1));
  g.setIndex(w.idx);
  g.computeBoundingSphere();
  return g;
}

function aoCurve(side1, side2, corner) {
  if (side1 && side2) return 0.34;
  return [1.0, 0.78, 0.56, 0.34][side1 + side2 + corner];
}

export class WorldMesher {
  constructor(world, mats) {
    this.world = world;
    this.mats = mats; // { opaque, cutout, translucent, underground, water }
    this.group = new THREE.Group();
    this.regionMeshes = new Map(); // key "rx,rz" -> { meshes: [], stats }
    this.stats = {
      activeChunks: 0,
      rawSolidBlocks: 0,
      renderedFaces: 0,
      triangles: 0,
    };
  }

  buildAll() {
    this.stats = { activeChunks: 0, rawSolidBlocks: 0, renderedFaces: 0, triangles: 0 };
    // Count active 16x16x16 Minecraft chunks for the "How It Works" readout!
    const cxCount = Math.ceil(WORLD_X / CHUNK_SIZE);
    const cyCount = Math.ceil(WORLD_Y / CHUNK_SIZE);
    const czCount = Math.ceil(WORLD_Z / CHUNK_SIZE);
    let active = 0;
    for (let cy = 0; cy < cyCount; cy++) {
      for (let cz = 0; cz < czCount; cz++) {
        for (let cx = 0; cx < cxCount; cx++) {
          let found = false;
          const x0 = cx * CHUNK_SIZE, y0 = cy * CHUNK_SIZE, z0 = cz * CHUNK_SIZE;
          for (let y = y0; y < Math.min(WORLD_Y, y0 + CHUNK_SIZE) && !found; y += 2) {
            for (let z = z0; z < Math.min(WORLD_Z, z0 + CHUNK_SIZE) && !found; z += 2) {
              for (let x = x0; x < Math.min(WORLD_X, x0 + CHUNK_SIZE); x += 2) {
                if (this.world.get(x, y, z) !== B.AIR) { found = true; break; }
              }
            }
          }
          if (found) active++;
        }
      }
    }
    this.stats.activeChunks = active;

    for (let rz = 0; rz < REG_Z; rz++) {
      for (let rx = 0; rx < REG_X; rx++) {
        this.rebuildRegion(rx, rz);
      }
    }
  }

  rebuildAtWorld(x, y, z) {
    const rx = Math.floor(x / REGION_SIZE);
    const rz = Math.floor(z / REGION_SIZE);
    this.rebuildRegion(rx, rz);
    if (x % REGION_SIZE === 0 && rx > 0) this.rebuildRegion(rx - 1, rz);
    if (x % REGION_SIZE === REGION_SIZE - 1 && rx < REG_X - 1) this.rebuildRegion(rx + 1, rz);
    if (z % REGION_SIZE === 0 && rz > 0) this.rebuildRegion(rx, rz - 1);
    if (z % REGION_SIZE === REGION_SIZE - 1 && rz < REG_Z - 1) this.rebuildRegion(rx, rz + 1);
  }

  rebuildRegion(rx, rz) {
    const key = `${rx},${rz}`;
    const prev = this.regionMeshes.get(key);
    if (prev) {
      for (const m of prev.meshes) {
        this.group.remove(m);
        m.geometry.dispose();
      }
      this.stats.rawSolidBlocks -= prev.raw;
      this.stats.renderedFaces -= prev.faces;
      this.stats.triangles -= prev.tris;
    }

    const x0 = rx * REGION_SIZE;
    const z0 = rz * REGION_SIZE;
    const x1 = Math.min(WORLD_X, x0 + REGION_SIZE);
    const z1 = Math.min(WORLD_Z, z0 + REGION_SIZE);

    const bOpaque = makeBucket();
    const bCutout = makeBucket();
    const bTrans = makeBucket();
    const bUnder = makeBucket();
    const bWater = makeWaterBucket();

    const w = this.world;
    let rawCount = 0;

    for (let y = 0; y < WORLD_Y; y++) {
      for (let z = z0; z < z1; z++) {
        for (let x = x0; x < x1; x++) {
          const id = w.get(x, y, z);
          if (id === B.AIR) continue;
          const info = BLOCKS[id];
          if (!info || info.render === 'none') continue;
          rawCount++;

          // Water custom animated shader bucket!
          if (id === B.WATER) {
            const topId = w.get(x, y + 1, z);
            if (topId !== B.WATER) {
              // Compute shoreline proximity (1 right next to dock/sand/curb/bank!)
              let nearLand = 0;
              for (let dz = -2; dz <= 2; dz++) {
                for (let dx = -2; dx <= 2; dx++) {
                  if (dx === 0 && dz === 0) continue;
                  const nb = w.get(x + dx, y, z + dz);
                  if (nb !== B.WATER && nb !== B.AIR) {
                    const dist = Math.hypot(dx, dz);
                    nearLand = Math.max(nearLand, dist < 1.2 ? 1.0 : dist < 2.2 ? 0.55 : 0.25);
                  }
                }
              }
              const base = bWater.pos.length / 3;
              bWater.pos.push(x, y + 1, z + 1, x + 1, y + 1, z + 1, x + 1, y + 1, z, x, y + 1, z);
              bWater.shore.push(nearLand, nearLand, nearLand, nearLand);
              bWater.idx.push(base, base + 1, base + 2, base, base + 2, base + 3);
            }
            // Waterfall side sheets (visible on vertical drop in Minecraft valley!)
            for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
              const nb = w.get(x + dx, y, z + dz);
              if (nb === B.AIR) {
                const base = bWater.pos.length / 3;
                const fx = dx > 0 ? x + 1 : x;
                const fz = dz > 0 ? z + 1 : z;
                if (dx !== 0) {
                  bWater.pos.push(fx, y, z, fx, y, z + 1, fx, y + 1, z + 1, fx, y + 1, z);
                } else {
                  bWater.pos.push(x, y, fz, x + 1, y, fz, x + 1, y + 1, fz, x, y + 1, fz);
                }
                bWater.shore.push(0.9, 0.9, 0.95, 0.95);
                bWater.idx.push(base, base + 1, base + 2, base, base + 2, base + 3);
                bWater.idx.push(base, base + 2, base + 1, base, base + 3, base + 2);
              }
            }
            continue;
          }

          // Underground subway layer stays SOLID in X-Ray Cutaway mode!
          const isUnder = y <= 13 && (x >= 104 && x <= 246 && z >= 20 && z <= 318);
          const lv = w.light[(y * WORLD_Z + z) * WORLD_X + x];
          const mySky = (lv >> 4) / 15;
          const myBlk = Math.max(lv & 0x0f, info.light || 0) / 15;

          const tileDef = info.tiles[1];
          const tx = tileDef % ATLAS_COLS;
          const ty = Math.floor(tileDef / ATLAS_COLS);

          // Special non-cube shapes!
          if (info.shape === 'cross') {
            const b = isUnder ? bUnder : bCutout;
            const uvs = [[0, 1], [1, 1], [1, 0], [0, 0]];
            const ones = [0.95, 0.95, 0.95, 0.95];
            const ss = [mySky, mySky, mySky, mySky];
            const bb = [myBlk, myBlk, myBlk, myBlk];
            pushQuad(b, [x + 0.14, y, z + 0.14], [x + 0.86, y, z + 0.86], [x + 0.86, y + 0.95, z + 0.86], [x + 0.14, y + 0.95, z + 0.14], 0.7, 0.5, -0.7, tx, ty, uvs, ones, ss, bb, info.wind, 0);
            pushQuad(b, [x + 0.86, y, z + 0.14], [x + 0.14, y, z + 0.86], [x + 0.14, y + 0.95, z + 0.86], [x + 0.86, y + 0.95, z + 0.14], 0.7, 0.5, 0.7, tx, ty, uvs, ones, ss, bb, info.wind, 0);
            continue;
          }
          if (info.shape === 'rail') {
            const b = isUnder ? bUnder : bOpaque;
            const uvs = [[0, 1], [1, 1], [1, 0], [0, 0]];
            const ones = [0.92, 0.92, 0.92, 0.92];
            pushQuad(b, [x, y + 0.08, z + 1], [x + 1, y + 0.08, z + 1], [x + 1, y + 0.08, z], [x, y + 0.08, z], 0, 1, 0, tx, ty, uvs, ones, [mySky, mySky, mySky, mySky], [myBlk, myBlk, myBlk, myBlk], 0, 0);
            continue;
          }
          if (info.shape === 'lamp') {
            const b = isUnder ? bUnder : bOpaque;
            pushBox(b, x, y, z, 0.44, 0.58, 0.44, tx, ty, mySky, Math.max(myBlk, 0.95));
            continue;
          }
          if (info.shape === 'torch') {
            const b = isUnder ? bUnder : bOpaque;
            pushBox(b, x, y, z, 0.18, 0.62, 0.18, tx, ty, mySky, Math.max(myBlk, 0.95));
            continue;
          }
          if (info.shape === 'cable') {
            const b = bOpaque;
            pushBox(b, x, y, z, 0.28, 0.92, 0.28, tx, ty, mySky, myBlk);
            continue;
          }
          if (info.shape === 'slab') {
            const b = isUnder ? bUnder : bOpaque;
            pushBox(b, x, y, z, 0.92, 0.48, 0.92, tx, ty, mySky, myBlk);
            continue;
          }

          // Standard face-culled cube!
          const target = isUnder ? bUnder : (info.render === 'cutout' ? bCutout : info.render === 'translucent' ? bTrans : bOpaque);
          const wet = info.wettable ? 1.0 : 0.0;

          for (let f = 0; f < 6; f++) {
            const face = FACES[f];
            const nx = x + face.dir[0];
            const ny = y + face.dir[1];
            const nz = z + face.dir[2];
            const nbId = w.get(nx, ny, nz);

            // Cull hidden interior faces between opaque blocks (or identical glass blocks)
            if (info.render === 'opaque') {
              if (isOpaque(nbId)) continue;
            } else if (info.render === 'translucent') {
              if (nbId === id || isOpaque(nbId)) continue;
            } else if (info.render === 'cutout') {
              if (nbId === id && id !== B.OAK_LEAVES && id !== B.AUTUMN_LEAVES && id !== B.CHERRY_LEAVES) continue;
              if (isOpaque(nbId)) continue;
            }

            const fTile = info.tiles[face.tileSlot];
            const ftx = fTile % ATLAS_COLS;
            const fty = Math.floor(fTile / ATLAS_COLS);

            // Neighbor light sample (at air cell adjacent to face!)
            let nSky = 1.0, nBlk = 0.0;
            if (nx >= 0 && nx < WORLD_X && ny >= 0 && ny < WORLD_Y && nz >= 0 && nz < WORLD_Z) {
              const nlv = w.light[(ny * WORLD_Z + nz) * WORLD_X + nx];
              nSky = (nlv >> 4) / 15;
              nBlk = (nlv & 0x0f) / 15;
            }
            const baseBlk = Math.max(nBlk, (info.light || 0) / 15);

            // Compute smooth per-vertex Minecraft AO & light interpolation!
            const aos = [1, 1, 1, 1];
            const skies = [nSky, nSky, nSky, nSky];
            const blks = [baseBlk, baseBlk, baseBlk, baseBlk];

            if (info.ao) {
              const [a1, a2] = face.aoAxes;
              for (let vi = 0; vi < 4; vi++) {
                const v = face.verts[vi];
                const s1 = a1[0] ? (v[0] ? 1 : -1) : a1[1] ? (v[1] ? 1 : -1) : (v[2] ? 1 : -1);
                const s2 = a2[0] ? (v[0] ? 1 : -1) : a2[1] ? (v[1] ? 1 : -1) : (v[2] ? 1 : -1);
                const p1x = nx + a1[0] * s1, p1y = ny + a1[1] * s1, p1z = nz + a1[2] * s1;
                const p2x = nx + a2[0] * s2, p2y = ny + a2[1] * s2, p2z = nz + a2[2] * s2;
                const pcx = nx + a1[0] * s1 + a2[0] * s2;
                const pcy = ny + a1[1] * s1 + a2[1] * s2;
                const pcz = nz + a1[2] * s1 + a2[2] * s2;
                const o1 = isOpaque(w.get(p1x, p1y, p1z)) ? 1 : 0;
                const o2 = isOpaque(w.get(p2x, p2y, p2z)) ? 1 : 0;
                const oc = isOpaque(w.get(pcx, pcy, pcz)) ? 1 : 0;
                aos[vi] = aoCurve(o1, o2, oc);

                // Smoothly average light from non-opaque neighbors
                let sSum = nSky, bSum = baseBlk, cnt = 1;
                for (const [ox, oy, oz, isO] of [[p1x, p1y, p1z, o1], [p2x, p2y, p2z, o2], [pcx, pcy, pcz, oc]]) {
                  if (!isO && ox >= 0 && ox < WORLD_X && oy >= 0 && oy < WORLD_Y && oz >= 0 && oz < WORLD_Z) {
                    const olv = w.light[(oy * WORLD_Z + oz) * WORLD_X + ox];
                    sSum += (olv >> 4) / 15;
                    bSum += (olv & 0x0f) / 15;
                    cnt++;
                  }
                }
                skies[vi] = sSum / cnt;
                blks[vi] = Math.max(baseBlk, bSum / cnt);
              }
            }

            const p0 = [x + face.verts[0][0], y + face.verts[0][1], z + face.verts[0][2]];
            const p1 = [x + face.verts[1][0], y + face.verts[1][1], z + face.verts[1][2]];
            const p2 = [x + face.verts[2][0], y + face.verts[2][1], z + face.verts[2][2]];
            const p3 = [x + face.verts[3][0], y + face.verts[3][1], z + face.verts[3][2]];
            pushQuad(target, p0, p1, p2, p3, face.dir[0], face.dir[1], face.dir[2], ftx, fty, face.uvs, aos, skies, blks, info.wind, wet);
          }
        }
      }
    }

    const meshes = [];
    let faces = 0;
    let tris = 0;
    for (const [bucket, mat, order, cast] of [
      [bOpaque, this.mats.opaque, 0, true],
      [bCutout, this.mats.cutout, 1, true],
      [bUnder, this.mats.underground, 0, false],
      [bTrans, this.mats.translucent, 3, false],
    ]) {
      const geo = finalizeGeo(bucket);
      if (!geo) continue;
      const m = new THREE.Mesh(geo, mat);
      m.renderOrder = order;
      m.frustumCulled = true;
      m.userData.castShadow = cast;
      m.userData.isUnderground = mat === this.mats.underground;
      this.group.add(m);
      meshes.push(m);
      faces += bucket.idx.length / 6;
      tris += bucket.idx.length / 3;
    }

    const wGeo = finalizeWaterGeo(bWater);
    if (wGeo) {
      const wm = new THREE.Mesh(wGeo, this.mats.water);
      wm.renderOrder = 2;
      wm.userData.castShadow = false;
      wm.userData.isWater = true;
      this.group.add(wm);
      meshes.push(wm);
      faces += bWater.idx.length / 6;
      tris += bWater.idx.length / 3;
    }

    this.regionMeshes.set(key, { meshes, raw: rawCount, faces, tris });
    this.stats.rawSolidBlocks += rawCount;
    this.stats.renderedFaces += faces;
    this.stats.triangles += tris;
  }
}
