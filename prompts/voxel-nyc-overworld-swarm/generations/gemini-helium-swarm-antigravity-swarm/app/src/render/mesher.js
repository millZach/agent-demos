import {
    WORLD_Y,
    WORLD_MIN_X,
    WORLD_MIN_Z,
    GRID_X,
    GRID_Z,
    CHUNK_SIZE,
    GRID_CHUNKS_X,
    GRID_CHUNKS_Z,
    WATER_LEVEL,
    BLOCK,
    BLOCK_PROPS,
} from '../core/contracts.js';

const STRIDE_Y = 1;
const STRIDE_X = WORLD_Y;
const STRIDE_Z = GRID_X * WORLD_Y;
const WORLD_VOLUME = GRID_X * WORLD_Y * GRID_Z;

const AO_CURVE = new Float32Array([1.0, 0.79, 0.58, 0.32]);
const INV_15 = 1.0 / 15.0;
const WATER_TOP_OFFSET = 0.85;
const WATER_MAX_MERGE = 4; // Cap greedy span so vertex wave displacement stays smooth across chunk edges

// 11 floats = 44 bytes per opaque/foliage/glass vertex
// loc 0: vec3 aPos       [0,1,2]
// loc 1: vec2 aUV        [3,4]
// loc 2: vec2 aFaceLayer [5,6] (faceIndex 0..5, texLayer = blockId * 3 + faceGroup)
// loc 3: vec4 aLight     [7,8,9,10] (ao, skyLight, blockLight, materialFlag)
const WORLD_STRIDE_FLOATS = 11;
const WORLD_STRIDE_BYTES = WORLD_STRIDE_FLOATS * 4;

// 6 floats = 24 bytes per water vertex
// loc 0: vec3 aPos       [0,1,2]
// loc 1: vec3 aWaterData [3,4,5] (waterDepth 0..12, shoreFactor 0..1, skyLight 0..1)
const WATER_STRIDE_FLOATS = 6;
const WATER_STRIDE_BYTES = WATER_STRIDE_FLOATS * 4;

const FACE_GROUP_TOP = 0;    // +Y
const FACE_GROUP_SIDE = 1;   // +X, -X, +Z, -Z
const FACE_GROUP_BOTTOM = 2; // -Y

const MAX_BLOCK_ID = 256;
const SIDE_FACE_INDICES = [0, 1, 4, 5];

// Reusable growable typed-array builders to eliminate GC churn across 1008 chunks
class FloatBuilder {
    constructor(initialFloats = 16384) {
        this.data = new Float32Array(initialFloats);
        this.length = 0;
    }

    reset() {
        this.length = 0;
    }

    ensure(extra) {
        const needed = this.length + extra;
        if (needed <= this.data.length) return;
        let nextCap = this.data.length * 2;
        while (nextCap < needed) nextCap *= 2;
        const next = new Float32Array(nextCap);
        next.set(this.data.subarray(0, this.length));
        this.data = next;
    }

    pushWorldVertex(x, y, z, u, v, faceIdx, texLayer, ao, sky, blk, flag) {
        const o = this.length;
        const d = this.data;
        d[o] = x;
        d[o + 1] = y;
        d[o + 2] = z;
        d[o + 3] = u;
        d[o + 4] = v;
        d[o + 5] = faceIdx;
        d[o + 6] = texLayer;
        d[o + 7] = ao;
        d[o + 8] = sky;
        d[o + 9] = blk;
        d[o + 10] = flag;
        this.length = o + 11;
    }

    pushWaterVertex(x, y, z, depth, shore, sky) {
        const o = this.length;
        const d = this.data;
        d[o] = x;
        d[o + 1] = y;
        d[o + 2] = z;
        d[o + 3] = depth;
        d[o + 4] = shore;
        d[o + 5] = sky;
        this.length = o + 6;
    }

    view() {
        return this.data.subarray(0, this.length);
    }
}

class Uint32Builder {
    constructor(initialInts = 16384) {
        this.data = new Uint32Array(initialInts);
        this.length = 0;
    }

    reset() {
        this.length = 0;
    }

    ensure(extra) {
        const needed = this.length + extra;
        if (needed <= this.data.length) return;
        let nextCap = this.data.length * 2;
        while (nextCap < needed) nextCap *= 2;
        const next = new Uint32Array(nextCap);
        next.set(this.data.subarray(0, this.length));
        this.data = next;
    }

    pushQuadIndices(base, flipDiagonal) {
        this.ensure(6);
        const o = this.length;
        const d = this.data;
        if (flipDiagonal) {
            d[o] = base;
            d[o + 1] = base + 1;
            d[o + 2] = base + 2;
            d[o + 3] = base;
            d[o + 4] = base + 2;
            d[o + 5] = base + 3;
        } else {
            d[o] = base + 1;
            d[o + 1] = base + 2;
            d[o + 2] = base + 3;
            d[o + 3] = base + 1;
            d[o + 4] = base + 3;
            d[o + 5] = base;
        }
        this.length = o + 6;
    }

    view() {
        return this.data.subarray(0, this.length);
    }
}

// Fast lookup tables derived once from BLOCK_PROPS
function buildBlockTables() {
    const isSolid = new Uint8Array(MAX_BLOCK_ID);
    const isWater = new Uint8Array(MAX_BLOCK_ID);
    const isFoliage = new Uint8Array(MAX_BLOCK_ID);
    const isClearGlass = new Uint8Array(MAX_BLOCK_ID);
    const isOpaque = new Uint8Array(MAX_BLOCK_ID);     // Blocks neighbor solid faces completely
    const isAO = new Uint8Array(MAX_BLOCK_ID);         // Contributes vertex AO
    const isSkyBlock = new Uint8Array(MAX_BLOCK_ID);   // Blocks downward skylight completely
    const lightLevel = new Uint8Array(MAX_BLOCK_ID);
    const matFlag = new Uint8Array(MAX_BLOCK_ID);      // 0=solid, 1=foliage, 2=reflectiveGlass, 3=emissive

    const airId = BLOCK?.AIR ?? 0;
    const count = BLOCK_PROPS ? BLOCK_PROPS.length : 0;

    for (let id = 0; id < count && id < MAX_BLOCK_ID; id++) {
        if (id === airId) continue;
        const p = BLOCK_PROPS[id];
        if (!p) continue;

        const solid = p.solid ? 1 : 0;
        const water = p.water ? 1 : 0;
        const foliage = p.foliage ? 1 : 0;
        const glass = p.glass ? 1 : 0;
        const emissive = p.emissive ? 1 : 0;

        isSolid[id] = solid;
        isWater[id] = water;
        isFoliage[id] = foliage;
        isClearGlass[id] = (glass && p.transparent) ? 1 : 0;

        // Solid reflective skyscraper curtain walls (GLASS_SKY/DARK/GOLD) are opaque occluders;
        // foliage and clear glass let adjacent faces stay visible.
        isOpaque[id] = (solid && !foliage && !isClearGlass[id]) ? 1 : 0;
        isAO[id] = (solid && !isClearGlass[id] && !water) ? 1 : 0;
        isSkyBlock[id] = (solid && !foliage && !isClearGlass[id]) ? 1 : 0;
        lightLevel[id] = p.lightLevel ? Math.min(15, p.lightLevel | 0) : 0;

        if (foliage) matFlag[id] = 1;
        else if (emissive) matFlag[id] = 3;
        else if (glass) matFlag[id] = 2;
        else matFlag[id] = 0;
    }

    return {
        isSolid,
        isWater,
        isFoliage,
        isClearGlass,
        isOpaque,
        isAO,
        isSkyBlock,
        lightLevel,
        matFlag,
    };
}

// Neighbor offsets for 6 cardinal directions
const DX = [1, -1, 0, 0, 0, 0];
const DY = [0, 0, 1, -1, 0, 0];
const DZ = [0, 0, 0, 0, 1, -1];

// 6 face definitions using positive slice axes (d=normal axis, s/t=tangent slice axes)
// Axis encoding: 0=X, 1=Y, 2=Z
const FACES = [
    { idx: 0, group: FACE_GROUP_SIDE,   dAxis: 0, sAxis: 2, tAxis: 1, dDir:  1 }, // +X
    { idx: 1, group: FACE_GROUP_SIDE,   dAxis: 0, sAxis: 2, tAxis: 1, dDir: -1 }, // -X
    { idx: 2, group: FACE_GROUP_TOP,    dAxis: 1, sAxis: 0, tAxis: 2, dDir:  1 }, // +Y
    { idx: 3, group: FACE_GROUP_BOTTOM, dAxis: 1, sAxis: 0, tAxis: 2, dDir: -1 }, // -Y
    { idx: 4, group: FACE_GROUP_SIDE,   dAxis: 2, sAxis: 0, tAxis: 1, dDir:  1 }, // +Z
    { idx: 5, group: FACE_GROUP_SIDE,   dAxis: 2, sAxis: 0, tAxis: 1, dDir: -1 }, // -Z
];

// Pack a single 25-bit greedy key (always > 0 because blockId >= 1)
// bits  0..6 : blockId (7)
// bits  7..14: aoPacked (c00 | c10<<2 | c11<<4 | c01<<6) (8)
// bits 15..18: sky (4)
// bits 19..22: block (4)
// bits 23..24: matFlag (2)
function packKey(blockId, aoPacked, sky, blk, flag) {
    return (blockId & 0x7F)
        | ((aoPacked & 0xFF) << 7)
        | ((sky & 0x0F) << 15)
        | ((blk & 0x0F) << 19)
        | ((flag & 0x03) << 23);
}

// Pack a water face greedy key (always > 0 because depth >= 1)
// bits 0..3 : depth (1..12)
// bits 4..5 : shoreState (0=0.0, 1=0.5, 2=1.0)
// bits 6..9 : sky (0..15)
function packWaterKey(depth, shoreState, sky) {
    return (depth & 0x0F) | ((shoreState & 0x03) << 4) | ((sky & 0x0F) << 6);
}

// Ring queue for fast zero-allocation BFS lighting passes
class IntRingQueue {
    constructor(powerOfTwo = 20) {
        const cap = 1 << powerOfTwo;
        this.mask = cap - 1;
        this.data = new Int32Array(cap);
        this.head = 0;
        this.tail = 0;
    }

    reset() {
        this.head = 0;
        this.tail = 0;
    }

    push(val) {
        const nextTail = (this.tail + 1) & this.mask;
        if (nextTail === this.head) return false;
        this.data[this.tail] = val;
        this.tail = nextTail;
        return true;
    }

    pop() {
        const val = this.data[this.head];
        this.head = (this.head + 1) & this.mask;
        return val;
    }

    get empty() {
        return this.head === this.tail;
    }
}

export class ChunkMeshManager {
    constructor(gl, store) {
        this.gl = gl;
        this.store = store;
        this.tables = buildBlockTables();

        // Compact world lighting array: high nibble = sky (0..15), low nibble = block (0..15)
        this.light = new Uint8Array(WORLD_VOLUME);
        this.lightingReady = false;

        // Chunk storage indexed by gcz * GRID_CHUNKS_X + gcx
        this.totalChunks = GRID_CHUNKS_X * GRID_CHUNKS_Z;
        this.chunks = new Array(this.totalChunks).fill(null);
        this.builtCount = 0;

        // Reusable meshing buffers
        this._opaqueVerts = new FloatBuilder(32768);
        this._opaqueIdx = new Uint32Builder(16384);
        this._glassVerts = new FloatBuilder(8192);
        this._glassIdx = new Uint32Builder(4096);
        this._waterVerts = new FloatBuilder(8192);
        this._waterIdx = new Uint32Builder(4096);

        // Greedy 2D mask (max slice size is 16 x 144 = 2304 cells)
        this._mask = new Int32Array(CHUNK_SIZE * WORLD_Y);

        // Cached stats
        this.opaqueTris = 0;
        this.glassTris = 0;
        this.waterTris = 0;
    }

    _getBlockFast(blocks, x, y, z) {
        if (x < 0 || x >= GRID_X || y < 0 || y >= WORLD_Y || z < 0 || z >= GRID_Z) {
            return 0;
        }
        return blocks[(z * GRID_X + x) * WORLD_Y + y];
    }

    _getLightFast(x, y, z) {
        if (x < 0 || x >= GRID_X || z < 0 || z >= GRID_Z) return 0xF0;
        if (y >= WORLD_Y) return 0xF0;
        if (y < 0) return 0x00;
        return this.light[(z * GRID_X + x) * WORLD_Y + y];
    }

    _getChunkTopY(cx, cz) {
        const maxYArr = this.store.chunkMaxY;
        if (!maxYArr) return WORLD_Y - 1;
        let top = WATER_LEVEL + 2;
        const czMin = Math.max(0, cz - 1);
        const czMax = Math.min(GRID_CHUNKS_Z - 1, cz + 1);
        const cxMin = Math.max(0, cx - 1);
        const cxMax = Math.min(GRID_CHUNKS_X - 1, cx + 1);
        for (let nz = czMin; nz <= czMax; nz++) {
            const row = nz * GRID_CHUNKS_X;
            for (let nx = cxMin; nx <= cxMax; nx++) {
                const m = maxYArr[row + nx];
                if (m > top) top = m;
            }
        }
        return Math.min(WORLD_Y - 1, top + 1);
    }

    _isChunkRegionEmpty(cx, cz) {
        const maxYArr = this.store.chunkMaxY;
        if (!maxYArr) return false;
        const czMin = Math.max(0, cz - 1);
        const czMax = Math.min(GRID_CHUNKS_Z - 1, cz + 1);
        const cxMin = Math.max(0, cx - 1);
        const cxMax = Math.min(GRID_CHUNKS_X - 1, cx + 1);
        for (let nz = czMin; nz <= czMax; nz++) {
            const row = nz * GRID_CHUNKS_X;
            for (let nx = cxMin; nx <= cxMax; nx++) {
                if (maxYArr[row + nx] > 0) return false;
            }
        }
        return true;
    }

    /**
     * Fast full-world skylight + blocklight prepass (grid coordinates 0..GRID_X-1, 0..GRID_Z-1):
     * 1. Top-down Y-innermost column scan for skylight (decays through leaves/water).
     * 2. Seeded BFS horizontal/vertical skylight spread under bridges, overhangs & caves (decay 2).
     * 3. Bounded BFS blocklight propagation from exposed emissive blocks (decay 2 -> radius ~7).
     */
    computeLighting() {
        const t0 = performance.now();
        const blocks = this.store.blocks;
        const light = this.light;
        const maxYArr = this.store.chunkMaxY;
        const { isWater, isFoliage, isSkyBlock, isOpaque, lightLevel } = this.tables;

        light.fill(0);

        const skyQueue = new IntRingQueue(21); // 2M entries (~8 MB temp)
        const blkQueue = new IntRingQueue(21); // 2M entries (~8 MB temp)

        // Pass 1: Top-down column skylight scan + collect exposed emissive blocklight seeds
        for (let z = 0; z < GRID_Z; z++) {
            const cz = z >> 4;
            const czRow = cz * GRID_CHUNKS_X;
            const zOff = z * STRIDE_Z;

            for (let x = 0; x < GRID_X; x++) {
                const cx = x >> 4;
                const colBase = zOff + x * STRIDE_X;
                const rawMax = maxYArr ? maxYArr[czRow + cx] : (WORLD_Y - 1);
                if (rawMax === 0) {
                    // Empty sky column — single fast memset
                    light.fill(0xF0, colBase, colBase + WORLD_Y);
                    continue;
                }
                const topY = Math.min(WORLD_Y - 1, Math.max(WATER_LEVEL + 1, rawMax + 1));

                // Open sky above chunkMaxY — native memset
                if (topY + 1 < WORLD_Y) {
                    light.fill(0xF0, colBase + topY + 1, colBase + WORLD_Y);
                }

                let sky = 15;
                for (let y = topY; y >= 0; y--) {
                    const idx = colBase + y;
                    const id = blocks[idx];

                    if (id === 0) {
                        light[idx] = sky << 4;
                        continue;
                    }

                    const emissive = lightLevel[id];
                    if (emissive > 0) {
                        // Seed blocklight for this emissive block; check if adjacent voxel lets light escape
                        light[idx] = (isSkyBlock[id] ? 0 : (sky << 4)) | emissive;
                        if (isSkyBlock[id]) sky = 0;
                        if (
                            (x > 0 && !isOpaque[blocks[idx - STRIDE_X]]) ||
                            (x + 1 < GRID_X && !isOpaque[blocks[idx + STRIDE_X]]) ||
                            (z > 0 && !isOpaque[blocks[idx - STRIDE_Z]]) ||
                            (z + 1 < GRID_Z && !isOpaque[blocks[idx + STRIDE_Z]]) ||
                            (y > 0 && !isOpaque[blocks[idx - 1]]) ||
                            (y + 1 < WORLD_Y && !isOpaque[blocks[idx + 1]])
                        ) {
                            blkQueue.push(idx);
                        }
                        continue;
                    }

                    if (isSkyBlock[id]) {
                        sky = 0;
                        light[idx] = 0;
                    } else if (isFoliage[id]) {
                        sky = sky > 0 ? sky - 1 : 0;
                        light[idx] = sky << 4;
                    } else if (isWater[id]) {
                        light[idx] = sky << 4;
                        sky = sky > 2 ? sky - 1 : 2;
                    } else {
                        // Clear glass / transparent non-water
                        light[idx] = sky << 4;
                    }
                }
            }
        }

        // Pass 2: Seed skylight boundary voxels under bridges, arches, overhangs, caves & canopies
        for (let z = 0; z < GRID_Z; z++) {
            const cz = z >> 4;
            const czRow = cz * GRID_CHUNKS_X;
            const zOff = z * STRIDE_Z;
            const hasZm = z > 0;
            const hasZp = z + 1 < GRID_Z;

            for (let x = 0; x < GRID_X; x++) {
                const cx = x >> 4;
                const colBase = zOff + x * STRIDE_X;
                const rawMax = maxYArr ? maxYArr[czRow + cx] : (WORLD_Y - 1);
                if (rawMax === 0) continue;
                const topY = Math.min(WORLD_Y - 1, Math.max(WATER_LEVEL + 1, rawMax));
                const hasXm = x > 0;
                const hasXp = x + 1 < GRID_X;

                for (let y = 1; y <= topY; y++) {
                    const idx = colBase + y;
                    if (isSkyBlock[blocks[idx]]) continue;
                    const s = light[idx] >> 4;
                    if (s < 3) continue;
                    const nextS = s - 2;

                    if (
                        (hasXm && !isSkyBlock[blocks[idx - STRIDE_X]] && (light[idx - STRIDE_X] >> 4) < nextS) ||
                        (hasXp && !isSkyBlock[blocks[idx + STRIDE_X]] && (light[idx + STRIDE_X] >> 4) < nextS) ||
                        (hasZm && !isSkyBlock[blocks[idx - STRIDE_Z]] && (light[idx - STRIDE_Z] >> 4) < nextS) ||
                        (hasZp && !isSkyBlock[blocks[idx + STRIDE_Z]] && (light[idx + STRIDE_Z] >> 4) < nextS) ||
                        (!isSkyBlock[blocks[idx - 1]] && (light[idx - 1] >> 4) < nextS)
                    ) {
                        skyQueue.push(idx);
                    }
                }
            }
        }

        // Propagate skylight horizontally & under overhangs (decay = 2 per block)
        while (!skyQueue.empty) {
            const idx = skyQueue.pop();
            const lv = light[idx];
            const s = lv >> 4;
            if (s <= 2) continue;
            const nextS = s - 2;

            const y = idx % WORLD_Y;
            const xz = (idx - y) / WORLD_Y;
            const x = xz % GRID_X;
            const z = (xz - x) / GRID_X;

            if (x > 0) {
                const n = idx - STRIDE_X;
                if (!isSkyBlock[blocks[n]] && (light[n] >> 4) < nextS) {
                    light[n] = (nextS << 4) | (light[n] & 0x0F);
                    skyQueue.push(n);
                }
            }
            if (x + 1 < GRID_X) {
                const n = idx + STRIDE_X;
                if (!isSkyBlock[blocks[n]] && (light[n] >> 4) < nextS) {
                    light[n] = (nextS << 4) | (light[n] & 0x0F);
                    skyQueue.push(n);
                }
            }
            if (z > 0) {
                const n = idx - STRIDE_Z;
                if (!isSkyBlock[blocks[n]] && (light[n] >> 4) < nextS) {
                    light[n] = (nextS << 4) | (light[n] & 0x0F);
                    skyQueue.push(n);
                }
            }
            if (z + 1 < GRID_Z) {
                const n = idx + STRIDE_Z;
                if (!isSkyBlock[blocks[n]] && (light[n] >> 4) < nextS) {
                    light[n] = (nextS << 4) | (light[n] & 0x0F);
                    skyQueue.push(n);
                }
            }
            if (y > 0) {
                const n = idx - 1;
                if (!isSkyBlock[blocks[n]] && (light[n] >> 4) < nextS) {
                    light[n] = (nextS << 4) | (light[n] & 0x0F);
                    skyQueue.push(n);
                }
            }
            if (y + 1 < WORLD_Y) {
                const n = idx + 1;
                if (!isSkyBlock[blocks[n]] && (light[n] >> 4) < nextS) {
                    light[n] = (nextS << 4) | (light[n] & 0x0F);
                    skyQueue.push(n);
                }
            }
        }

        // Pass 3: Bounded BFS blocklight propagation (decay = 2 per block -> radius ~7)
        while (!blkQueue.empty) {
            const idx = blkQueue.pop();
            const b = light[idx] & 0x0F;
            if (b <= 2) continue;
            const nextB = b - 2;

            const y = idx % WORLD_Y;
            const xz = (idx - y) / WORLD_Y;
            const x = xz % GRID_X;
            const z = (xz - x) / GRID_X;

            if (x > 0) {
                const n = idx - STRIDE_X;
                if (!isOpaque[blocks[n]] && (light[n] & 0x0F) < nextB) {
                    light[n] = (light[n] & 0xF0) | nextB;
                    blkQueue.push(n);
                }
            }
            if (x + 1 < GRID_X) {
                const n = idx + STRIDE_X;
                if (!isOpaque[blocks[n]] && (light[n] & 0x0F) < nextB) {
                    light[n] = (light[n] & 0xF0) | nextB;
                    blkQueue.push(n);
                }
            }
            if (z > 0) {
                const n = idx - STRIDE_Z;
                if (!isOpaque[blocks[n]] && (light[n] & 0x0F) < nextB) {
                    light[n] = (light[n] & 0xF0) | nextB;
                    blkQueue.push(n);
                }
            }
            if (z + 1 < GRID_Z) {
                const n = idx + STRIDE_Z;
                if (!isOpaque[blocks[n]] && (light[n] & 0x0F) < nextB) {
                    light[n] = (light[n] & 0xF0) | nextB;
                    blkQueue.push(n);
                }
            }
            if (y > 0) {
                const n = idx - 1;
                if (!isOpaque[blocks[n]] && (light[n] & 0x0F) < nextB) {
                    light[n] = (light[n] & 0xF0) | nextB;
                    blkQueue.push(n);
                }
            }
            if (y + 1 < WORLD_Y) {
                const n = idx + 1;
                if (!isOpaque[blocks[n]] && (light[n] & 0x0F) < nextB) {
                    light[n] = (light[n] & 0xF0) | nextB;
                    blkQueue.push(n);
                }
            }
        }

        this.lightingReady = true;
        return performance.now() - t0;
    }

    /**
     * Fast local lighting refresh around a modified chunk (used during live block editing).
     */
    recomputeLocalLighting(cx, cz) {
        const blocks = this.store.blocks;
        const light = this.light;
        const { isWater, isFoliage, isSkyBlock, isOpaque, lightLevel } = this.tables;

        const pad = 8;
        const x0 = Math.max(0, cx * CHUNK_SIZE - pad);
        const x1 = Math.min(GRID_X - 1, (cx + 1) * CHUNK_SIZE - 1 + pad);
        const z0 = Math.max(0, cz * CHUNK_SIZE - pad);
        const z1 = Math.min(GRID_Z - 1, (cz + 1) * CHUNK_SIZE - 1 + pad);

        const skyQueue = new IntRingQueue(18);
        const blkQueue = new IntRingQueue(18);

        for (let z = z0; z <= z1; z++) {
            const zOff = z * STRIDE_Z;
            for (let x = x0; x <= x1; x++) {
                const colBase = zOff + x * STRIDE_X;
                let sky = 15;
                for (let y = WORLD_Y - 1; y >= 0; y--) {
                    const idx = colBase + y;
                    const id = blocks[idx];
                    const em = lightLevel[id];
                    if (isSkyBlock[id]) {
                        sky = 0;
                        light[idx] = em;
                    } else if (isFoliage[id]) {
                        sky = sky > 0 ? sky - 1 : 0;
                        light[idx] = (sky << 4) | em;
                    } else if (isWater[id]) {
                        light[idx] = (sky << 4) | em;
                        sky = sky > 2 ? sky - 1 : 2;
                    } else {
                        light[idx] = (sky << 4) | em;
                    }
                    if (em > 0) blkQueue.push(idx);
                }
            }
        }

        // Seed skylight from boundary and interior transitions
        for (let z = z0; z <= z1; z++) {
            const zOff = z * STRIDE_Z;
            for (let x = x0; x <= x1; x++) {
                const colBase = zOff + x * STRIDE_X;
                for (let y = 1; y < WORLD_Y; y++) {
                    const idx = colBase + y;
                    if (isSkyBlock[blocks[idx]]) continue;
                    const s = light[idx] >> 4;
                    if (s < 3) continue;
                    const ns = s - 2;
                    if (
                        (x > x0 && !isSkyBlock[blocks[idx - STRIDE_X]] && (light[idx - STRIDE_X] >> 4) < ns) ||
                        (x < x1 && !isSkyBlock[blocks[idx + STRIDE_X]] && (light[idx + STRIDE_X] >> 4) < ns) ||
                        (z > z0 && !isSkyBlock[blocks[idx - STRIDE_Z]] && (light[idx - STRIDE_Z] >> 4) < ns) ||
                        (z < z1 && !isSkyBlock[blocks[idx + STRIDE_Z]] && (light[idx + STRIDE_Z] >> 4) < ns) ||
                        (!isSkyBlock[blocks[idx - 1]] && (light[idx - 1] >> 4) < ns)
                    ) {
                        skyQueue.push(idx);
                    }
                }
            }
        }

        while (!skyQueue.empty) {
            const idx = skyQueue.pop();
            const s = light[idx] >> 4;
            if (s <= 2) continue;
            const ns = s - 2;
            const y = idx % WORLD_Y;
            const xz = (idx - y) / WORLD_Y;
            const x = xz % GRID_X;
            const z = (xz - x) / GRID_X;

            if (x > x0) {
                const n = idx - STRIDE_X;
                if (!isSkyBlock[blocks[n]] && (light[n] >> 4) < ns) { light[n] = (ns << 4) | (light[n] & 0x0F); skyQueue.push(n); }
            }
            if (x < x1) {
                const n = idx + STRIDE_X;
                if (!isSkyBlock[blocks[n]] && (light[n] >> 4) < ns) { light[n] = (ns << 4) | (light[n] & 0x0F); skyQueue.push(n); }
            }
            if (z > z0) {
                const n = idx - STRIDE_Z;
                if (!isSkyBlock[blocks[n]] && (light[n] >> 4) < ns) { light[n] = (ns << 4) | (light[n] & 0x0F); skyQueue.push(n); }
            }
            if (z < z1) {
                const n = idx + STRIDE_Z;
                if (!isSkyBlock[blocks[n]] && (light[n] >> 4) < ns) { light[n] = (ns << 4) | (light[n] & 0x0F); skyQueue.push(n); }
            }
            if (y > 0) {
                const n = idx - 1;
                if (!isSkyBlock[blocks[n]] && (light[n] >> 4) < ns) { light[n] = (ns << 4) | (light[n] & 0x0F); skyQueue.push(n); }
            }
            if (y + 1 < WORLD_Y) {
                const n = idx + 1;
                if (!isSkyBlock[blocks[n]] && (light[n] >> 4) < ns) { light[n] = (ns << 4) | (light[n] & 0x0F); skyQueue.push(n); }
            }
        }

        while (!blkQueue.empty) {
            const idx = blkQueue.pop();
            const b = light[idx] & 0x0F;
            if (b <= 2) continue;
            const nb = b - 2;
            const y = idx % WORLD_Y;
            const xz = (idx - y) / WORLD_Y;
            const x = xz % GRID_X;
            const z = (xz - x) / GRID_X;

            if (x > x0) {
                const n = idx - STRIDE_X;
                if (!isOpaque[blocks[n]] && (light[n] & 0x0F) < nb) { light[n] = (light[n] & 0xF0) | nb; blkQueue.push(n); }
            }
            if (x < x1) {
                const n = idx + STRIDE_X;
                if (!isOpaque[blocks[n]] && (light[n] & 0x0F) < nb) { light[n] = (light[n] & 0xF0) | nb; blkQueue.push(n); }
            }
            if (z > z0) {
                const n = idx - STRIDE_Z;
                if (!isOpaque[blocks[n]] && (light[n] & 0x0F) < nb) { light[n] = (light[n] & 0xF0) | nb; blkQueue.push(n); }
            }
            if (z < z1) {
                const n = idx + STRIDE_Z;
                if (!isOpaque[blocks[n]] && (light[n] & 0x0F) < nb) { light[n] = (light[n] & 0xF0) | nb; blkQueue.push(n); }
            }
            if (y > 0) {
                const n = idx - 1;
                if (!isOpaque[blocks[n]] && (light[n] & 0x0F) < nb) { light[n] = (light[n] & 0xF0) | nb; blkQueue.push(n); }
            }
            if (y + 1 < WORLD_Y) {
                const n = idx + 1;
                if (!isOpaque[blocks[n]] && (light[n] & 0x0F) < nb) { light[n] = (light[n] & 0xF0) | nb; blkQueue.push(n); }
            }
        }
    }

    _hasExposedSide(blocks, isOpaque, isFoliage, x, y, z) {
        for (let i = 0; i < 6; i++) {
            const nx = x + DX[i];
            const ny = y + DY[i];
            const nz = z + DZ[i];
            const nid = this._getBlockFast(blocks, nx, ny, nz);
            if (!isOpaque[nid] && !isFoliage[nid]) return true;
        }
        return false;
    }

    // Compute 4-corner AO states (0..3) at cell (dAir, s, t) looking from normal dDir
    // Returns packed 8-bit integer: c00 | (c10 << 2) | (c11 << 4) | (c01 << 6)
    _computeAO(blocks, isAO, dAxis, sAxis, tAxis, dAir, s, t) {
        let wx, wy, wz, sStride, tStride, sMax, tMax, dMax;
        if (dAxis === 0) {
            // d=X, s=Z, t=Y
            wx = dAir; wz = s; wy = t;
            dMax = GRID_X; sMax = GRID_Z; tMax = WORLD_Y;
            sStride = STRIDE_Z; tStride = STRIDE_Y;
        } else if (dAxis === 1) {
            // d=Y, s=X, t=Z
            wy = dAir; wx = s; wz = t;
            dMax = WORLD_Y; sMax = GRID_X; tMax = GRID_Z;
            sStride = STRIDE_X; tStride = STRIDE_Z;
        } else {
            // d=Z, s=X, t=Y
            wz = dAir; wx = s; wy = t;
            dMax = GRID_Z; sMax = GRID_X; tMax = WORLD_Y;
            sStride = STRIDE_X; tStride = STRIDE_Y;
        }

        if (dAir < 0 || dAir >= dMax) return 0; // All corners open (AO state 0 = 1.0)

        const base = (wz * GRID_X + wx) * WORLD_Y + wy;
        const hasS0 = s > 0;
        const hasS1 = s + 1 < sMax;
        const hasT0 = t > 0;
        const hasT1 = t + 1 < tMax;

        const sm = hasS0 ? isAO[blocks[base - sStride]] : 0;
        const sp = hasS1 ? isAO[blocks[base + sStride]] : 0;
        const tm = hasT0 ? isAO[blocks[base - tStride]] : 0;
        const tp = hasT1 ? isAO[blocks[base + tStride]] : 0;

        const smtm = (hasS0 && hasT0) ? isAO[blocks[base - sStride - tStride]] : 0;
        const sptm = (hasS1 && hasT0) ? isAO[blocks[base + sStride - tStride]] : 0;
        const sptp = (hasS1 && hasT1) ? isAO[blocks[base + sStride + tStride]] : 0;
        const smtp = (hasS0 && hasT1) ? isAO[blocks[base - sStride + tStride]] : 0;

        const c00 = (sm && tm) ? 3 : (sm + tm + smtm);
        const c10 = (sp && tm) ? 3 : (sp + tm + sptm);
        const c11 = (sp && tp) ? 3 : (sp + tp + sptp);
        const c01 = (sm && tp) ? 3 : (sm + tp + smtp);

        return c00 | (c10 << 2) | (c11 << 4) | (c01 << 6);
    }

    _emitWorldQuad(builder, idxBuilder, face, dPlane, s0, t0, w, h, key, bounds) {
        const blockId = key & 0x7F;
        const aoPacked = (key >> 7) & 0xFF;
        const sky = ((key >> 15) & 0x0F) * INV_15;
        const blk = ((key >> 19) & 0x0F) * INV_15;
        const flag = (key >> 23) & 0x03;

        const a00 = AO_CURVE[aoPacked & 3];
        const a10 = AO_CURVE[(aoPacked >> 2) & 3];
        const a11 = AO_CURVE[(aoPacked >> 4) & 3];
        const a01 = AO_CURVE[(aoPacked >> 6) & 3];

        const faceIdx = face.idx;
        const texLayer = blockId * 3 + face.group;
        const base = builder.length / WORLD_STRIDE_FLOATS;
        builder.ensure(WORLD_STRIDE_FLOATS * 4);

        const s1 = s0 + w;
        const t1 = t0 + h;
        let ao0, ao1, ao2, ao3;

        switch (faceIdx) {
            case 0: { // +X (d=X, s=Z, t=Y)
                const x = dPlane + WORLD_MIN_X;
                const z0 = s0 + WORLD_MIN_Z;
                const z1 = s1 + WORLD_MIN_Z;
                builder.pushWorldVertex(x, t0, z1, 0, 0, faceIdx, texLayer, a10, sky, blk, flag);
                builder.pushWorldVertex(x, t0, z0, w, 0, faceIdx, texLayer, a00, sky, blk, flag);
                builder.pushWorldVertex(x, t1, z0, w, h, faceIdx, texLayer, a01, sky, blk, flag);
                builder.pushWorldVertex(x, t1, z1, 0, h, faceIdx, texLayer, a11, sky, blk, flag);
                ao0 = a10; ao1 = a00; ao2 = a01; ao3 = a11;
                if (x < bounds.minX) bounds.minX = x;
                if (x > bounds.maxX) bounds.maxX = x;
                if (t0 < bounds.minY) bounds.minY = t0;
                if (t1 > bounds.maxY) bounds.maxY = t1;
                if (z0 < bounds.minZ) bounds.minZ = z0;
                if (z1 > bounds.maxZ) bounds.maxZ = z1;
                break;
            }
            case 1: { // -X (d=X, s=Z, t=Y)
                const x = dPlane + WORLD_MIN_X;
                const z0 = s0 + WORLD_MIN_Z;
                const z1 = s1 + WORLD_MIN_Z;
                builder.pushWorldVertex(x, t0, z0, 0, 0, faceIdx, texLayer, a00, sky, blk, flag);
                builder.pushWorldVertex(x, t0, z1, w, 0, faceIdx, texLayer, a10, sky, blk, flag);
                builder.pushWorldVertex(x, t1, z1, w, h, faceIdx, texLayer, a11, sky, blk, flag);
                builder.pushWorldVertex(x, t1, z0, 0, h, faceIdx, texLayer, a01, sky, blk, flag);
                ao0 = a00; ao1 = a10; ao2 = a11; ao3 = a01;
                if (x < bounds.minX) bounds.minX = x;
                if (x > bounds.maxX) bounds.maxX = x;
                if (t0 < bounds.minY) bounds.minY = t0;
                if (t1 > bounds.maxY) bounds.maxY = t1;
                if (z0 < bounds.minZ) bounds.minZ = z0;
                if (z1 > bounds.maxZ) bounds.maxZ = z1;
                break;
            }
            case 2: { // +Y (d=Y, s=X, t=Z)
                const x0 = s0 + WORLD_MIN_X;
                const x1 = s1 + WORLD_MIN_X;
                const z0 = t0 + WORLD_MIN_Z;
                const z1 = t1 + WORLD_MIN_Z;
                builder.pushWorldVertex(x0, dPlane, z1, 0, 0, faceIdx, texLayer, a01, sky, blk, flag);
                builder.pushWorldVertex(x1, dPlane, z1, w, 0, faceIdx, texLayer, a11, sky, blk, flag);
                builder.pushWorldVertex(x1, dPlane, z0, w, h, faceIdx, texLayer, a10, sky, blk, flag);
                builder.pushWorldVertex(x0, dPlane, z0, 0, h, faceIdx, texLayer, a00, sky, blk, flag);
                ao0 = a01; ao1 = a11; ao2 = a10; ao3 = a00;
                if (x0 < bounds.minX) bounds.minX = x0;
                if (x1 > bounds.maxX) bounds.maxX = x1;
                if (dPlane < bounds.minY) bounds.minY = dPlane;
                if (dPlane > bounds.maxY) bounds.maxY = dPlane;
                if (z0 < bounds.minZ) bounds.minZ = z0;
                if (z1 > bounds.maxZ) bounds.maxZ = z1;
                break;
            }
            case 3: { // -Y (d=Y, s=X, t=Z)
                const x0 = s0 + WORLD_MIN_X;
                const x1 = s1 + WORLD_MIN_X;
                const z0 = t0 + WORLD_MIN_Z;
                const z1 = t1 + WORLD_MIN_Z;
                builder.pushWorldVertex(x0, dPlane, z0, 0, 0, faceIdx, texLayer, a00, sky, blk, flag);
                builder.pushWorldVertex(x1, dPlane, z0, w, 0, faceIdx, texLayer, a10, sky, blk, flag);
                builder.pushWorldVertex(x1, dPlane, z1, w, h, faceIdx, texLayer, a11, sky, blk, flag);
                builder.pushWorldVertex(x0, dPlane, z1, 0, h, faceIdx, texLayer, a01, sky, blk, flag);
                ao0 = a00; ao1 = a10; ao2 = a11; ao3 = a01;
                if (x0 < bounds.minX) bounds.minX = x0;
                if (x1 > bounds.maxX) bounds.maxX = x1;
                if (dPlane < bounds.minY) bounds.minY = dPlane;
                if (dPlane > bounds.maxY) bounds.maxY = dPlane;
                if (z0 < bounds.minZ) bounds.minZ = z0;
                if (z1 > bounds.maxZ) bounds.maxZ = z1;
                break;
            }
            case 4: { // +Z (d=Z, s=X, t=Y)
                const x0 = s0 + WORLD_MIN_X;
                const x1 = s1 + WORLD_MIN_X;
                const z = dPlane + WORLD_MIN_Z;
                builder.pushWorldVertex(x0, t0, z, 0, 0, faceIdx, texLayer, a00, sky, blk, flag);
                builder.pushWorldVertex(x1, t0, z, w, 0, faceIdx, texLayer, a10, sky, blk, flag);
                builder.pushWorldVertex(x1, t1, z, w, h, faceIdx, texLayer, a11, sky, blk, flag);
                builder.pushWorldVertex(x0, t1, z, 0, h, faceIdx, texLayer, a01, sky, blk, flag);
                ao0 = a00; ao1 = a10; ao2 = a11; ao3 = a01;
                if (x0 < bounds.minX) bounds.minX = x0;
                if (x1 > bounds.maxX) bounds.maxX = x1;
                if (t0 < bounds.minY) bounds.minY = t0;
                if (t1 > bounds.maxY) bounds.maxY = t1;
                if (z < bounds.minZ) bounds.minZ = z;
                if (z > bounds.maxZ) bounds.maxZ = z;
                break;
            }
            case 5: // -Z (d=Z, s=X, t=Y)
            default: {
                const x0 = s0 + WORLD_MIN_X;
                const x1 = s1 + WORLD_MIN_X;
                const z = dPlane + WORLD_MIN_Z;
                builder.pushWorldVertex(x1, t0, z, 0, 0, faceIdx, texLayer, a10, sky, blk, flag);
                builder.pushWorldVertex(x0, t0, z, w, 0, faceIdx, texLayer, a00, sky, blk, flag);
                builder.pushWorldVertex(x0, t1, z, w, h, faceIdx, texLayer, a01, sky, blk, flag);
                builder.pushWorldVertex(x1, t1, z, 0, h, faceIdx, texLayer, a11, sky, blk, flag);
                ao0 = a10; ao1 = a00; ao2 = a01; ao3 = a11;
                if (x0 < bounds.minX) bounds.minX = x0;
                if (x1 > bounds.maxX) bounds.maxX = x1;
                if (t0 < bounds.minY) bounds.minY = t0;
                if (t1 > bounds.maxY) bounds.maxY = t1;
                if (z < bounds.minZ) bounds.minZ = z;
                if (z > bounds.maxZ) bounds.maxZ = z;
                break;
            }
        }

        // Flip diagonal to eliminate AO anisotropy
        idxBuilder.pushQuadIndices(base, (ao0 + ao2) > (ao1 + ao3));
    }

    _greedyMeshPass(blocks, mask, passType, face, startX, startZ, topY, bounds, builder, idxBuilder) {
        const { isWater, isFoliage, isClearGlass, isOpaque, isAO, lightLevel, matFlag } = this.tables;
        const { dAxis, sAxis, tAxis, dDir } = face;

        const dStart = dAxis === 0 ? startX : (dAxis === 1 ? 0 : startZ);
        const dLen   = dAxis === 1 ? (topY + 1) : CHUNK_SIZE;
        const sStart = sAxis === 0 ? startX : (sAxis === 1 ? 0 : startZ);
        const sLen   = sAxis === 1 ? (topY + 1) : CHUNK_SIZE;
        const tStart = tAxis === 0 ? startX : (tAxis === 1 ? 0 : startZ);
        const tLen   = tAxis === 1 ? (topY + 1) : CHUNK_SIZE;

        const dMax = dAxis === 0 ? GRID_X : (dAxis === 1 ? WORLD_Y : GRID_Z);

        // Skip bottom face of world at y = 0
        const minD = (dAxis === 1 && dDir < 0) ? 1 : 0;

        for (let ld = minD; ld < dLen; ld++) {
            const wd = dStart + ld;
            const dAir = wd + dDir;
            const dAirInBounds = dAir >= 0 && dAir < dMax;
            let anyFace = false;

            // Fill 2D slice mask
            for (let lt = 0; lt < tLen; lt++) {
                const wt = tStart + lt;
                const rowOff = lt * sLen;

                for (let ls = 0; ls < sLen; ls++) {
                    const ws = sStart + ls;
                    let x, y, z;
                    if (dAxis === 0) { x = wd; z = ws; y = wt; }
                    else if (dAxis === 1) { y = wd; x = ws; z = wt; }
                    else { z = wd; x = ws; y = wt; }
                    const id = blocks[(z * GRID_X + x) * WORLD_Y + y];

                    let visible = false;
                    if (passType === 0) {
                        // Opaque + reflective curtain walls + foliage
                        if (id !== 0 && !isWater[id] && !isClearGlass[id]) {
                            const nx = x + DX[face.idx];
                            const ny = y + DY[face.idx];
                            const nz = z + DZ[face.idx];
                            const nid = this._getBlockFast(blocks, nx, ny, nz);

                            if (!isOpaque[nid]) {
                                if (isFoliage[id] && isFoliage[nid]) {
                                    // Lush Fancy foliage: keep species boundaries & outer-shell back layer, cull deep core
                                    if (id !== nid || this._hasExposedSide(blocks, isOpaque, isFoliage, nx, ny, nz)) {
                                        visible = true;
                                    }
                                } else {
                                    visible = true;
                                }
                            }
                        }
                    } else {
                        // Clear translucent glass pass
                        if (isClearGlass[id]) {
                            const nx = x + DX[face.idx];
                            const ny = y + DY[face.idx];
                            const nz = z + DZ[face.idx];
                            const nid = this._getBlockFast(blocks, nx, ny, nz);
                            if (nid !== id && !isOpaque[nid]) {
                                visible = true;
                            }
                        }
                    }

                    if (!visible) {
                        mask[rowOff + ls] = 0;
                        continue;
                    }

                    const lightByte = dAirInBounds
                        ? this._getLightFast(x + DX[face.idx], y + DY[face.idx], z + DZ[face.idx])
                        : 0xF0;
                    let sky = lightByte >> 4;
                    let blk = lightByte & 0x0F;

                    // Keep emissive fixtures self-illuminated while respecting low-level diamond ore glow
                    const flag = matFlag[id];
                    if (flag === 3) {
                        const selfB = Math.min(15, lightLevel[id] + 2);
                        if (blk < selfB) blk = selfB;
                    }
                    if (passType === 0 && isFoliage[id] && sky < 3) {
                        // Soft ambient fill inside dense tree crowns
                        const selfLight = this.light[(z * GRID_X + x) * WORLD_Y + y];
                        const selfSky = selfLight >> 4;
                        if (selfSky > sky) sky = selfSky;
                    }

                    const aoPacked = passType === 0
                        ? this._computeAO(blocks, isAO, dAxis, sAxis, tAxis, dAir, ws, wt)
                        : 0;

                    mask[rowOff + ls] = packKey(id, aoPacked, sky, blk, flag);
                    anyFace = true;
                }
            }

            if (!anyFace) continue;

            const dPlane = wd + (dDir > 0 ? 1 : 0);

            // Greedy rectangle extraction preserving 100% exact smooth AO interpolation!
            for (let lt = 0; lt < tLen; lt++) {
                const rowOff = lt * sLen;
                let ls = 0;
                while (ls < sLen) {
                    const key = mask[rowOff + ls];
                    if (key === 0) {
                        ls++;
                        continue;
                    }

                    const aoPacked = (key >> 7) & 0xFF;
                    const c00 = aoPacked & 3;
                    const c10 = (aoPacked >> 2) & 3;
                    const c11 = (aoPacked >> 4) & 3;
                    const c01 = (aoPacked >> 6) & 3;

                    // Only merge along s when AO has no gradient along s (exact interpolation)
                    let w = 1;
                    if (c00 === c10 && c01 === c11) {
                        while (ls + w < sLen && mask[rowOff + ls + w] === key) {
                            w++;
                        }
                    }

                    // Only merge along t when AO has no gradient along t (exact interpolation)
                    let h = 1;
                    if (c00 === c01 && c10 === c11) {
                        outer: while (lt + h < tLen) {
                            const nextRowOff = (lt + h) * sLen;
                            for (let k = 0; k < w; k++) {
                                if (mask[nextRowOff + ls + k] !== key) break outer;
                            }
                            h++;
                        }
                    }

                    // Clear consumed rectangle in mask
                    for (let dt = 0; dt < h; dt++) {
                        const rOff = (lt + dt) * sLen;
                        for (let ds = 0; ds < w; ds++) {
                            mask[rOff + ls + ds] = 0;
                        }
                    }

                    this._emitWorldQuad(builder, idxBuilder, face, dPlane, sStart + ls, tStart + lt, w, h, key, bounds);
                    ls += w;
                }
            }
        }
    }

    _computeWaterDepth(blocks, isWater, x, y, z) {
        let depth = 1;
        for (let d = 1; d < 12; d++) {
            const ny = y - d;
            if (ny < 0) break;
            if (!isWater[blocks[(z * GRID_X + x) * WORLD_Y + ny]]) break;
            depth++;
        }
        return depth;
    }

    _computeShoreState(blocks, isSolid, isWater, x, y, z) {
        // Check 1-block horizontal ring (8 neighbors) at y and y+1 for land/pier/piling contact
        for (let dz = -1; dz <= 1; dz++) {
            const nz = z + dz;
            if (nz < 0 || nz >= GRID_Z) continue;
            for (let dx = -1; dx <= 1; dx++) {
                if (dx === 0 && dz === 0) continue;
                const nx = x + dx;
                if (nx < 0 || nx >= GRID_X) continue;
                const id0 = blocks[(nz * GRID_X + nx) * WORLD_Y + y];
                const id1 = (y + 1 < WORLD_Y) ? blocks[(nz * GRID_X + nx) * WORLD_Y + (y + 1)] : 0;
                if ((isSolid[id0] && !isWater[id0]) || (isSolid[id1] && !isWater[id1])) {
                    return 2; // 1.0
                }
            }
        }
        // Check 2-block ring for feathered foam falloff around seawalls & bridge piers
        for (let dz = -2; dz <= 2; dz++) {
            const nz = z + dz;
            if (nz < 0 || nz >= GRID_Z) continue;
            for (let dx = -2; dx <= 2; dx++) {
                if (Math.abs(dx) <= 1 && Math.abs(dz) <= 1) continue;
                const nx = x + dx;
                if (nx < 0 || nx >= GRID_X) continue;
                const id0 = blocks[(nz * GRID_X + nx) * WORLD_Y + y];
                if (isSolid[id0] && !isWater[id0]) {
                    return 1; // 0.5
                }
            }
        }
        return 0; // 0.0
    }

    _buildWaterMesh(blocks, mask, startX, startZ, topY, bounds, vBuilder, idxBuilder) {
        const { isWater, isOpaque, isSolid } = this.tables;
        const maxWaterY = Math.min(topY, WORLD_Y - 1);

        // Scan horizontal water slices (fast exit when slice has no water)
        for (let wy = 1; wy <= maxWaterY; wy++) {
            let anyWater = false;

            for (let lz = 0; lz < CHUNK_SIZE; lz++) {
                const wz = startZ + lz;
                const rowOff = lz * CHUNK_SIZE;

                for (let lx = 0; lx < CHUNK_SIZE; lx++) {
                    const wx = startX + lx;
                    const idx = (wz * GRID_X + wx) * WORLD_Y + wy;
                    const id = blocks[idx];

                    if (!isWater[id]) {
                        mask[rowOff + lx] = 0;
                        continue;
                    }

                    // Emit exposed top surface (rivers at y = WATER_LEVEL, fountains/waterfalls at elevated y!)
                    const above = (wy + 1 < WORLD_Y) ? blocks[idx + 1] : 0;
                    if (!isWater[above] && !isOpaque[above]) {
                        const depth = this._computeWaterDepth(blocks, isWater, wx, wy, wz);
                        const shoreState = this._computeShoreState(blocks, isSolid, isWater, wx, wy, wz);
                        const sky = ((wy + 1 < WORLD_Y) ? this.light[idx + 1] : 0xF0) >> 4;
                        mask[rowOff + lx] = packWaterKey(depth, shoreState, sky);
                        anyWater = true;
                    } else {
                        mask[rowOff + lx] = 0;
                    }

                    // Emit waterfall/fountain side faces when adjacent voxel is open AIR
                    const topYf = wy + WATER_TOP_OFFSET;
                    for (let f = 0; f < 4; f++) {
                        const fIdx = SIDE_FACE_INDICES[f];
                        const nx = wx + DX[fIdx];
                        const nz = wz + DZ[fIdx];
                        if (nx < 0 || nx >= GRID_X || nz < 0 || nz >= GRID_Z) continue;
                        const nid = blocks[(nz * GRID_X + nx) * WORLD_Y + wy];
                        if (nid !== 0) continue; // Only against open AIR

                        const sky = (this.light[(nz * GRID_X + nx) * WORLD_Y + wy] >> 4) * INV_15;
                        const worldX = wx + WORLD_MIN_X;
                        const worldZ = wz + WORLD_MIN_Z;
                        const base = vBuilder.length / WATER_STRIDE_FLOATS;
                        vBuilder.ensure(WATER_STRIDE_FLOATS * 4);
                        if (fIdx === 0) { // +X
                            const px = worldX + 1;
                            vBuilder.pushWaterVertex(px, wy, worldZ + 1, 0.6, 0.35, sky);
                            vBuilder.pushWaterVertex(px, wy, worldZ,     0.6, 0.35, sky);
                            vBuilder.pushWaterVertex(px, topYf, worldZ,  0.6, 0.35, sky);
                            vBuilder.pushWaterVertex(px, topYf, worldZ + 1, 0.6, 0.35, sky);
                        } else if (fIdx === 1) { // -X
                            const px = worldX;
                            vBuilder.pushWaterVertex(px, wy, worldZ,     0.6, 0.35, sky);
                            vBuilder.pushWaterVertex(px, wy, worldZ + 1, 0.6, 0.35, sky);
                            vBuilder.pushWaterVertex(px, topYf, worldZ + 1, 0.6, 0.35, sky);
                            vBuilder.pushWaterVertex(px, topYf, worldZ,  0.6, 0.35, sky);
                        } else if (fIdx === 4) { // +Z
                            const pz = worldZ + 1;
                            vBuilder.pushWaterVertex(worldX, wy, pz,     0.6, 0.35, sky);
                            vBuilder.pushWaterVertex(worldX + 1, wy, pz, 0.6, 0.35, sky);
                            vBuilder.pushWaterVertex(worldX + 1, topYf, pz, 0.6, 0.35, sky);
                            vBuilder.pushWaterVertex(worldX, topYf, pz,  0.6, 0.35, sky);
                        } else { // -Z
                            const pz = worldZ;
                            vBuilder.pushWaterVertex(worldX + 1, wy, pz, 0.6, 0.35, sky);
                            vBuilder.pushWaterVertex(worldX, wy, pz,     0.6, 0.35, sky);
                            vBuilder.pushWaterVertex(worldX, topYf, pz,  0.6, 0.35, sky);
                            vBuilder.pushWaterVertex(worldX + 1, topYf, pz, 0.6, 0.35, sky);
                        }
                        idxBuilder.pushQuadIndices(base, true);
                        if (worldX < bounds.minX) bounds.minX = worldX;
                        if (worldX + 1 > bounds.maxX) bounds.maxX = worldX + 1;
                        if (wy < bounds.minY) bounds.minY = wy;
                        if (topYf > bounds.maxY) bounds.maxY = topYf;
                        if (worldZ < bounds.minZ) bounds.minZ = worldZ;
                        if (worldZ + 1 > bounds.maxZ) bounds.maxZ = worldZ + 1;
                    }
                }
            }

            if (!anyWater) continue;

            const surfaceY = wy + WATER_TOP_OFFSET;
            for (let lz = 0; lz < CHUNK_SIZE; lz++) {
                const rowOff = lz * CHUNK_SIZE;
                let lx = 0;
                while (lx < CHUNK_SIZE) {
                    const key = mask[rowOff + lx];
                    if (key === 0) {
                        lx++;
                        continue;
                    }

                    let w = 1;
                    while (lx + w < CHUNK_SIZE && w < WATER_MAX_MERGE && mask[rowOff + lx + w] === key) {
                        w++;
                    }
                    let h = 1;
                    outer: while (lz + h < CHUNK_SIZE && h < WATER_MAX_MERGE) {
                        const nextRow = (lz + h) * CHUNK_SIZE;
                        for (let k = 0; k < w; k++) {
                            if (mask[nextRow + lx + k] !== key) break outer;
                        }
                        h++;
                    }

                    for (let dz = 0; dz < h; dz++) {
                        const rOff = (lz + dz) * CHUNK_SIZE;
                        for (let dx = 0; dx < w; dx++) {
                            mask[rOff + lx + dx] = 0;
                        }
                    }

                    const depth = key & 0x0F;
                    const shoreState = (key >> 4) & 0x03;
                    const shore = shoreState === 2 ? 1.0 : (shoreState === 1 ? 0.5 : 0.0);
                    const sky = ((key >> 6) & 0x0F) * INV_15;

                    const x0 = startX + lx + WORLD_MIN_X;
                    const x1 = x0 + w;
                    const z0 = startZ + lz + WORLD_MIN_Z;
                    const z1 = z0 + h;

                    const base = vBuilder.length / WATER_STRIDE_FLOATS;
                    vBuilder.ensure(WATER_STRIDE_FLOATS * 4);
                    // +Y CCW winding: (+X) x (-Z) = +Y
                    vBuilder.pushWaterVertex(x0, surfaceY, z1, depth, shore, sky);
                    vBuilder.pushWaterVertex(x1, surfaceY, z1, depth, shore, sky);
                    vBuilder.pushWaterVertex(x1, surfaceY, z0, depth, shore, sky);
                    vBuilder.pushWaterVertex(x0, surfaceY, z0, depth, shore, sky);
                    idxBuilder.pushQuadIndices(base, true);

                    if (x0 < bounds.minX) bounds.minX = x0;
                    if (x1 > bounds.maxX) bounds.maxX = x1;
                    if (surfaceY < bounds.minY) bounds.minY = surfaceY;
                    if (surfaceY + 0.3 > bounds.maxY) bounds.maxY = surfaceY + 0.3;
                    if (z0 < bounds.minZ) bounds.minZ = z0;
                    if (z1 > bounds.maxZ) bounds.maxZ = z1;

                    lx += w;
                }
            }
        }
    }

    _uploadWorldBuffer(verts, indices) {
        if (indices.length === 0) return null;
        const gl = this.gl;
        const vao = gl.createVertexArray();
        const vbo = gl.createBuffer();
        const ibo = gl.createBuffer();

        gl.bindVertexArray(vao);

        gl.bindBuffer(gl.ARRAY_BUFFER, vbo);
        gl.bufferData(gl.ARRAY_BUFFER, verts.view(), gl.STATIC_DRAW);

        // loc 0: vec3 aPos
        gl.enableVertexAttribArray(0);
        gl.vertexAttribPointer(0, 3, gl.FLOAT, false, WORLD_STRIDE_BYTES, 0);
        // loc 1: vec2 aUV
        gl.enableVertexAttribArray(1);
        gl.vertexAttribPointer(1, 2, gl.FLOAT, false, WORLD_STRIDE_BYTES, 12);
        // loc 2: vec2 aFaceLayer (faceIndex, texLayer)
        gl.enableVertexAttribArray(2);
        gl.vertexAttribPointer(2, 2, gl.FLOAT, false, WORLD_STRIDE_BYTES, 20);
        // loc 3: vec4 aLight (ao, skyLight, blockLight, materialFlag)
        gl.enableVertexAttribArray(3);
        gl.vertexAttribPointer(3, 4, gl.FLOAT, false, WORLD_STRIDE_BYTES, 28);

        gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ibo);
        gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, indices.view(), gl.STATIC_DRAW);

        gl.bindVertexArray(null);

        return {
            vao,
            vbo,
            ibo,
            indexCount: indices.length,
            vertexCount: verts.length / WORLD_STRIDE_FLOATS,
        };
    }

    _uploadWaterBuffer(verts, indices) {
        if (indices.length === 0) return null;
        const gl = this.gl;
        const vao = gl.createVertexArray();
        const vbo = gl.createBuffer();
        const ibo = gl.createBuffer();

        gl.bindVertexArray(vao);

        gl.bindBuffer(gl.ARRAY_BUFFER, vbo);
        gl.bufferData(gl.ARRAY_BUFFER, verts.view(), gl.STATIC_DRAW);

        // loc 0: vec3 aPos
        gl.enableVertexAttribArray(0);
        gl.vertexAttribPointer(0, 3, gl.FLOAT, false, WATER_STRIDE_BYTES, 0);
        // loc 1: vec3 aWaterData (waterDepth, shoreFactor, skyLight)
        gl.enableVertexAttribArray(1);
        gl.vertexAttribPointer(1, 3, gl.FLOAT, false, WATER_STRIDE_BYTES, 12);

        gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ibo);
        gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, indices.view(), gl.STATIC_DRAW);

        gl.bindVertexArray(null);

        return {
            vao,
            vbo,
            ibo,
            indexCount: indices.length,
            vertexCount: verts.length / WATER_STRIDE_FLOATS,
        };
    }

    _freeMeshSlot(slot) {
        if (!slot) return;
        const gl = this.gl;
        if (slot.vao) gl.deleteVertexArray(slot.vao);
        if (slot.vbo) gl.deleteBuffer(slot.vbo);
        if (slot.ibo) gl.deleteBuffer(slot.ibo);
    }

    _freeChunk(chunk) {
        if (!chunk) return;
        if (chunk.opaque) {
            this.opaqueTris -= chunk.opaque.indexCount / 3;
            this._freeMeshSlot(chunk.opaque);
        }
        if (chunk.glass) {
            this.glassTris -= chunk.glass.indexCount / 3;
            this._freeMeshSlot(chunk.glass);
        }
        if (chunk.water) {
            this.waterTris -= chunk.water.indexCount / 3;
            this._freeMeshSlot(chunk.water);
        }
    }

    /**
     * Build or rebuild GPU meshes for grid chunk (cx, cz) in [0..GRID_CHUNKS_X-1, 0..GRID_CHUNKS_Z-1].
     */
    buildChunk(cx, cz) {
        if (cx < 0 || cx >= GRID_CHUNKS_X || cz < 0 || cz >= GRID_CHUNKS_Z) return null;
        if (!this.lightingReady) this.computeLighting();

        const key = cz * GRID_CHUNKS_X + cx;
        const prev = this.chunks[key];
        if (prev) {
            this._freeChunk(prev);
        } else {
            this.builtCount++;
        }

        const startX = cx * CHUNK_SIZE;
        const startZ = cz * CHUNK_SIZE;
        const wx0 = WORLD_MIN_X + startX;
        const wz0 = WORLD_MIN_Z + startZ;

        // Fast skip for pure-air chunks (surrounding 3x3 chunkMaxY all zero)
        if (this._isChunkRegionEmpty(cx, cz)) {
            const emptyChunk = {
                cx,
                cz,
                key,
                opaque: null,
                glass: null,
                water: null,
                bounds: {
                    minX: wx0,
                    minY: 0,
                    minZ: wz0,
                    maxX: wx0 + CHUNK_SIZE,
                    maxY: 0,
                    maxZ: wz0 + CHUNK_SIZE,
                    cx: wx0 + CHUNK_SIZE * 0.5,
                    cy: 0,
                    cz: wz0 + CHUNK_SIZE * 0.5,
                },
                distSq: 0,
                built: true,
            };
            this.chunks[key] = emptyChunk;
            return emptyChunk;
        }

        const blocks = this.store.blocks;
        const topY = this._getChunkTopY(cx, cz);

        const oV = this._opaqueVerts; oV.reset();
        const oI = this._opaqueIdx;   oI.reset();
        const gV = this._glassVerts;  gV.reset();
        const gI = this._glassIdx;    gI.reset();
        const wV = this._waterVerts;  wV.reset();
        const wI = this._waterIdx;    wI.reset();
        const mask = this._mask;

        const bounds = {
            minX: Infinity, minY: Infinity, minZ: Infinity,
            maxX: -Infinity, maxY: -Infinity, maxZ: -Infinity,
            cx: wx0 + CHUNK_SIZE * 0.5,
            cy: 0,
            cz: wz0 + CHUNK_SIZE * 0.5,
        };

        // Pass 0: opaque/foliage/reflective curtain walls, Pass 1: translucent clear glass
        for (let f = 0; f < 6; f++) {
            this._greedyMeshPass(blocks, mask, 0, FACES[f], startX, startZ, topY, bounds, oV, oI);
            this._greedyMeshPass(blocks, mask, 1, FACES[f], startX, startZ, topY, bounds, gV, gI);
        }

        // Water surface pass (river + ocean + elevated fountains/waterfalls)
        this._buildWaterMesh(blocks, mask, startX, startZ, topY, bounds, wV, wI);

        const opaque = this._uploadWorldBuffer(oV, oI);
        const glass = this._uploadWorldBuffer(gV, gI);
        const water = this._uploadWaterBuffer(wV, wI);

        if (opaque) this.opaqueTris += opaque.indexCount / 3;
        if (glass) this.glassTris += glass.indexCount / 3;
        if (water) this.waterTris += water.indexCount / 3;

        if (bounds.minX === Infinity) {
            bounds.minX = wx0;
            bounds.maxX = wx0 + CHUNK_SIZE;
            bounds.minY = 0;
            bounds.maxY = 0;
            bounds.minZ = wz0;
            bounds.maxZ = wz0 + CHUNK_SIZE;
            bounds.cy = 0;
        } else {
            // Pad Y slightly for wind-swaying foliage & vertex water wave displacement
            bounds.minY = Math.max(0, bounds.minY - 0.5);
            bounds.maxY = Math.min(WORLD_Y + 1, bounds.maxY + 0.5);
            bounds.cx = (bounds.minX + bounds.maxX) * 0.5;
            bounds.cy = (bounds.minY + bounds.maxY) * 0.5;
            bounds.cz = (bounds.minZ + bounds.maxZ) * 0.5;
        }

        const chunk = {
            cx,
            cz,
            key,
            opaque,
            glass,
            water,
            bounds,
            distSq: 0,
            built: true,
        };
        this.chunks[key] = chunk;
        return chunk;
    }

    /**
     * Build all chunks synchronously (optional onProgress(done, total) callback).
     */
    buildAllChunks(onProgress) {
        if (!this.lightingReady) this.computeLighting();
        let done = 0;
        for (let cz = 0; cz < GRID_CHUNKS_Z; cz++) {
            for (let cx = 0; cx < GRID_CHUNKS_X; cx++) {
                this.buildChunk(cx, cz);
                done++;
                if (onProgress && (done % 64 === 0 || done === this.totalChunks)) {
                    onProgress(done, this.totalChunks);
                }
            }
        }
        if (this.store.dirtyChunks) this.store.dirtyChunks.clear();
        return this.totalChunks;
    }

    /**
     * Build up to maxChunks unbuilt chunks ordered nearest to world-space camera.
     * Supports (maxChunks, camX, camZ) or (maxChunks, camPosArrayOrObj).
     */
    buildBatch(maxChunks = 24, camX = WORLD_MIN_X + GRID_X * 0.5, camZ = WORLD_MIN_Z + GRID_Z * 0.5) {
        if (!this.lightingReady) this.computeLighting();
        let refX = camX;
        let refZ = camZ;
        if (camX !== null && typeof camX === 'object') {
            refX = camX[0] !== undefined ? camX[0] : camX.x;
            refZ = camX[2] !== undefined ? camX[2] : camX.z;
        }
        const pending = [];
        for (let cz = 0; cz < GRID_CHUNKS_Z; cz++) {
            const centerZ = WORLD_MIN_Z + cz * CHUNK_SIZE + CHUNK_SIZE * 0.5;
            const dz = centerZ - refZ;
            for (let cx = 0; cx < GRID_CHUNKS_X; cx++) {
                const key = cz * GRID_CHUNKS_X + cx;
                if (this.chunks[key]) continue;
                const centerX = WORLD_MIN_X + cx * CHUNK_SIZE + CHUNK_SIZE * 0.5;
                const dx = centerX - refX;
                pending.push({ cx, cz, d2: dx * dx + dz * dz });
            }
        }
        pending.sort((a, b) => a.d2 - b.d2);
        const count = Math.min(maxChunks, pending.length);
        for (let i = 0; i < count; i++) {
            this.buildChunk(pending[i].cx, pending[i].cz);
        }
        return {
            built: count,
            remaining: pending.length - count,
            total: this.totalChunks,
        };
    }

    /**
     * Rebuild up to maxPerFrame dirty chunks after live block edits.
     */
    rebuildDirtyChunks(maxPerFrame = 4) {
        const dirty = this.store.dirtyChunks;
        if (!dirty || dirty.size === 0) return 0;

        let count = 0;
        const toProcess = [];
        for (const key of dirty) {
            toProcess.push(key);
            if (toProcess.length >= maxPerFrame) break;
        }

        for (let i = 0; i < toProcess.length; i++) {
            const key = toProcess[i];
            dirty.delete(key);
            const cx = key % GRID_CHUNKS_X;
            const cz = (key - cx) / GRID_CHUNKS_X;
            if (this.lightingReady) {
                this.recomputeLocalLighting(cx, cz);
            }
            this.buildChunk(cx, cz);
            // Also refresh immediate neighbor chunk boundaries if edited on chunk edge
            count++;
        }
        return count;
    }

    _aabbInFrustum(bounds, planes, planeFormat) {
        const { minX, minY, minZ, maxX, maxY, maxZ } = bounds;
        if (planeFormat === 1) {
            // Flat Float32Array(24) [nx, ny, nz, d, ...]
            for (let i = 0; i < 24; i += 4) {
                const nx = planes[i], ny = planes[i + 1], nz = planes[i + 2], d = planes[i + 3];
                const px = nx >= 0 ? maxX : minX;
                const py = ny >= 0 ? maxY : minY;
                const pz = nz >= 0 ? maxZ : minZ;
                if (nx * px + ny * py + nz * pz + d < 0) return false;
            }
            return true;
        }

        for (let i = 0; i < planes.length; i++) {
            const p = planes[i];
            const nx = p[0] !== undefined ? p[0] : p.x;
            const ny = p[1] !== undefined ? p[1] : p.y;
            const nz = p[2] !== undefined ? p[2] : p.z;
            const d  = p[3] !== undefined ? p[3] : p.w;
            const px = nx >= 0 ? maxX : minX;
            const py = ny >= 0 ? maxY : minY;
            const pz = nz >= 0 ? maxZ : minZ;
            if (nx * px + ny * py + nz * pz + d < 0) return false;
        }
        return true;
    }

    /**
     * Returns visible chunks passing frustum culling & optional maxDist,
     * sorted FRONT-TO-BACK (iterate forward for opaque, backward for glass & water!).
     * Accepts either (frustumPlanes, camPosVec3OrObj, maxDist) or (frustumPlanes, camX, camZ, maxDist).
     */
    getVisibleChunks(frustumPlanes, camX = null, camZ = null, maxDist = Infinity) {
        let refX = null;
        let refZ = null;
        let distLimit = maxDist;
        if (camX !== null && typeof camX === 'object') {
            refX = camX[0] !== undefined ? camX[0] : camX.x;
            refZ = camX[2] !== undefined ? camX[2] : camX.z;
            if (typeof camZ === 'number') distLimit = camZ;
        } else if (typeof camX === 'number' && typeof camZ === 'number') {
            refX = camX;
            refZ = camZ;
        }

        const visible = [];
        const hasFrustum = frustumPlanes && frustumPlanes.length > 0;
        const planeFormat = (hasFrustum && typeof frustumPlanes[0] === 'number' && frustumPlanes.length >= 24) ? 1 : 0;
        const hasCam = refX !== null && refZ !== null && Number.isFinite(refX) && Number.isFinite(refZ);
        const maxDistSq = distLimit < Infinity ? distLimit * distLimit : Infinity;

        for (let i = 0; i < this.totalChunks; i++) {
            const chunk = this.chunks[i];
            if (!chunk) continue;
            if (!chunk.opaque && !chunk.glass && !chunk.water) continue;

            const b = chunk.bounds;
            if (hasCam) {
                const dx = b.cx - refX;
                const dz = b.cz - refZ;
                const d2 = dx * dx + dz * dz;
                if (d2 > maxDistSq) continue;
                chunk.distSq = d2;
            } else {
                chunk.distSq = 0;
            }

            if (hasFrustum && !this._aabbInFrustum(b, frustumPlanes, planeFormat)) {
                continue;
            }
            visible.push(chunk);
        }

        if (hasCam) {
            visible.sort((a, b) => a.distSq - b.distSq);
        }
        return visible;
    }

    getChunksBackToFront(visibleChunks) {
        return visibleChunks.slice().reverse();
    }

    getStats() {
        return {
            builtChunks: this.builtCount,
            totalChunks: this.totalChunks,
            opaqueTris: Math.round(this.opaqueTris),
            glassTris: Math.round(this.glassTris),
            waterTris: Math.round(this.waterTris),
            totalTris: Math.round(this.opaqueTris + this.glassTris + this.waterTris),
        };
    }

    dispose() {
        for (let i = 0; i < this.totalChunks; i++) {
            if (this.chunks[i]) {
                this._freeChunk(this.chunks[i]);
                this.chunks[i] = null;
            }
        }
        this.builtCount = 0;
        this.opaqueTris = 0;
        this.glassTris = 0;
        this.waterTris = 0;
        this.light = null;
        this.lightingReady = false;
    }
}
