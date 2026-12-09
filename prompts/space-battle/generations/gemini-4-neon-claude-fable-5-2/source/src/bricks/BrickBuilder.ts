import * as THREE from 'three';
import {
  BRICK_PLATE_HEIGHT,
  BRICK_STUD_HEIGHT,
  BRICK_STUD_RADIUS,
  BrickColorName,
  getBrickHex,
  isSolidColor,
} from './BrickPalette';
import { getBrickMaterial } from './BrickMaterials';
import {
  GeometryBuffer,
  appendBrickBox,
  appendCurvedSlope,
  appendCylinder,
  appendDish,
  appendDome,
  appendEngineNozzle,
  appendTurbineIntake,
  appendFramedCanopy,
  appendPolygonPrism,
  appendSlope,
  appendStud,
  appendTaperedWedge,
  appendWedgePlate,
  buildBrickGeometry,
} from './StudGeometry';

export { buildBrickGeometry };
export type { ExplosionBrickKind } from './StudGeometry';

export type DetailLevel = 'hero' | 'ai';

export interface BrickPlacementOpts {
  color: BrickColorName;
  matte?: boolean;
  emissive?: number;
  /** Override material (e.g. printed Shrike viewport, Marlin canopy, solar panel, or unique engine mat). */
  materialOverride?: THREE.Material;
  /** Material bucket tag when using materialOverride (defaults to material.uuid). */
  materialKey?: string;
  /** Whether to generate molded top studs (default true for bricks/plates/wedges, false for tiles/grilles). */
  studs?: boolean;
  /** Rotation in radians [rx, ry, rz] applied around the placement center. */
  rot?: [number, number, number];
  /** Override stud density sampling (1 = every stud, 2 = every 2nd). */
  studStep?: number;
  /** Mark this bucket as an engine glow mesh so build() returns it in `engineMeshes`. */
  isEngine?: boolean;
  /** Skip automatic occlusion culling for studs on this brick. */
  forceStuds?: boolean;
}

export interface AssemblerOptions {
  /** World units per 1 stud (e.g., 0.25 for fighters, 2.2 for capital ships). */
  studScale: number;
  detail: DetailLevel;
  /** Deterministic RNG seed for subtle ±3% brick batch tint variation per brick. */
  seed?: number;
  /** Radial segments on molded studs. */
  studSegments?: number;
}

export interface ConnectivityReport {
  connected: boolean;
  totalParts: number;
  componentCount: number;
  detachedCount: number;
  detachedBoxes: THREE.Box3[];
}

interface PendingStud {
  matKey: string;
  mat: THREE.Material;
  isEngine: boolean;
  gx: number;
  gyTopPlates: number;
  gz: number;
  tint: number;
  matrix: THREE.Matrix4 | null;
  force: boolean;
  radius: number;
  height: number;
}

interface MaterialBucket {
  material: THREE.Material;
  buffer: GeometryBuffer;
  isEngine: boolean;
}

/**
 * Check whether a set of world/local-space part bounding boxes form a single physically
 * connected brick model (zero floating detached parts!).
 */
export function checkBoxesConnectivity(
  boxes: readonly THREE.Box3[],
  tolerance = 0.12,
): ConnectivityReport {
  const n = boxes.length;
  if (n <= 1) {
    return {
      connected: true,
      totalParts: n,
      componentCount: n,
      detachedCount: 0,
      detachedBoxes: [],
    };
  }

  const inflated = boxes.map((b) => b.clone().expandByScalar(tolerance));
  const visited = new Uint8Array(n);
  const components: number[][] = [];

  for (let i = 0; i < n; i++) {
    if (visited[i]) continue;
    const comp: number[] = [];
    const queue: number[] = [i];
    visited[i] = 1;
    while (queue.length > 0) {
      const cur = queue.pop()!;
      comp.push(cur);
      const curBox = inflated[cur];
      for (let j = 0; j < n; j++) {
        if (!visited[j] && curBox.intersectsBox(inflated[j])) {
          visited[j] = 1;
          queue.push(j);
        }
      }
    }
    components.push(comp);
  }

  // Largest component is the main hull; everything outside it is detached!
  components.sort((a, b) => b.length - a.length);
  const detachedBoxes: THREE.Box3[] = [];
  for (let c = 1; c < components.length; c++) {
    for (const idx of components[c]) {
      detachedBoxes.push(boxes[idx].clone());
    }
  }

  return {
    connected: components.length <= 1,
    totalParts: n,
    componentCount: components.length,
    detachedCount: detachedBoxes.length,
    detachedBoxes,
  };
}

/**
 * Procedural UCS brick assembler with automatic stud occlusion culling,
 * per-material geometry batching, full UCS primitive suite, and part-connectivity tracking.
 *
 * Coordinate System (Three.js Y-up, -Z forward, +X starboard):
 *   - `gx`: stud X center (1 unit = 1 stud)
 *   - `gyPlates`: vertical bottom height in plates (1 plate = 0.4 studs, 1 brick = 3 plates)
 *   - `gz`: stud Z center (-Z = ship nose/forward, +Z = rear/engines)
 */
export class BrickAssembler {
  readonly studScale: number;
  readonly detail: DetailLevel;
  readonly studSegments: number;

  private readonly buckets = new Map<string, MaterialBucket>();
  private readonly occupiedBottoms = new Set<string>();
  private readonly pendingStuds: PendingStud[] = [];
  private readonly colorWeights = new Map<number, number>();
  private readonly partBoxes: THREE.Box3[] = [];
  private rngState: number;

  private readonly tmpMat = new THREE.Matrix4();
  private readonly tmpPos = new THREE.Vector3();
  private readonly tmpQuat = new THREE.Quaternion();
  private readonly tmpEuler = new THREE.Euler();
  private readonly tmpScale = new THREE.Vector3(1, 1, 1);

  constructor(opts: AssemblerOptions) {
    this.studScale = opts.studScale;
    this.detail = opts.detail;
    this.studSegments = opts.studSegments ?? (opts.detail === 'hero' ? 9 : 6);
    this.rngState = (opts.seed ?? 1337) >>> 0;
  }

  private nextTint(): number {
    let t = (this.rngState += 0x6d2b79f5);
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    const r = ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    return 0.968 + r * 0.064;
  }

  private recordPartBox(localBuf: GeometryBuffer, matrix: THREE.Matrix4): void {
    const localBox = localBuf.computeLocalBox();
    if (!localBox.isEmpty()) {
      localBox.applyMatrix4(matrix);
      this.partBoxes.push(localBox);
    }
  }

  /** Return all placed part bounding boxes (optionally transformed by a sub-pivot matrix). */
  getPartBoxes(transform?: THREE.Matrix4): THREE.Box3[] {
    if (!transform) return this.partBoxes.map((b) => b.clone());
    return this.partBoxes.map((b) => b.clone().applyMatrix4(transform));
  }

  /** Total brick part placements recorded in this assembler. */
  getPartCount(): number {
    return this.partBoxes.length;
  }

  /** Verify all parts in this assembler form a single connected component (zero floating parts). */
  checkConnectivity(toleranceStuds = 0.28): ConnectivityReport {
    return checkBoxesConnectivity(this.partBoxes, toleranceStuds * this.studScale);
  }

  private resolveBucket(opts: BrickPlacementOpts): { key: string; bucket: MaterialBucket } {
    let mat: THREE.Material;
    let key: string;
    if (opts.materialOverride) {
      mat = opts.materialOverride;
      key = opts.materialKey ?? `custom_${mat.uuid}`;
    } else {
      const m = opts.matte ? '1' : '0';
      const e = (opts.emissive ?? 0).toFixed(2);
      key = `${opts.color}|m${m}|e${e}`;
      mat = getBrickMaterial(opts.color, {
        matte: opts.matte,
        emissive: opts.emissive,
      });
    }
    if (opts.isEngine) {
      key += '|eng';
    }

    let bucket = this.buckets.get(key);
    if (!bucket) {
      bucket = {
        material: mat,
        buffer: new GeometryBuffer(),
        isEngine: Boolean(opts.isEngine),
      };
      this.buckets.set(key, bucket);
    }

    if (isSolidColor(opts.color) && !opts.isEngine) {
      const hex = getBrickHex(opts.color);
      this.colorWeights.set(hex, (this.colorWeights.get(hex) ?? 0) + 1);
    }

    return { key, bucket };
  }

  private makeMatrix(
    gx: number,
    gyPlates: number,
    gz: number,
    rot?: [number, number, number],
  ): THREE.Matrix4 {
    this.tmpPos.set(gx * this.studScale, gyPlates * BRICK_PLATE_HEIGHT * this.studScale, gz * this.studScale);
    if (rot) {
      this.tmpEuler.set(rot[0], rot[1], rot[2], 'YXZ');
      this.tmpQuat.setFromEuler(this.tmpEuler);
    } else {
      this.tmpQuat.identity();
    }
    this.tmpScale.set(this.studScale, this.studScale, this.studScale);
    return this.tmpMat.compose(this.tmpPos, this.tmpQuat, this.tmpScale).clone();
  }

  private cellKey(ix: number, iyPlates: number, iz: number): string {
    return `${ix},${iyPlates},${iz}`;
  }

  private markOccupiedBottom(gx: number, gyPlates: number, gz: number, w: number, d: number): void {
    const yKey = Math.round(gyPlates * 2);
    const x0 = Math.round(gx - (w - 1) * 0.5);
    const z0 = Math.round(gz - (d - 1) * 0.5);
    for (let ix = 0; ix < Math.round(w); ix++) {
      for (let iz = 0; iz < Math.round(d); iz++) {
        this.occupiedBottoms.add(this.cellKey(x0 + ix, yKey, z0 + iz));
      }
    }
  }

  private isStudOccluded(gx: number, gyTopPlates: number, gz: number): boolean {
    const yKey = Math.round(gyTopPlates * 2);
    const ix = Math.round(gx);
    const iz = Math.round(gz);
    return this.occupiedBottoms.has(this.cellKey(ix, yKey, iz));
  }

  private queueStudsGrid(
    key: string,
    mat: THREE.Material,
    isEngine: boolean,
    gx: number,
    gyPlates: number,
    gz: number,
    w: number,
    d: number,
    hPlates: number,
    tint: number,
    rot?: [number, number, number],
    studStep = 1,
    force = false,
  ): void {
    const effectiveStep = this.detail === 'ai' ? Math.max(studStep, 2) : studStep;
    const nw = Math.max(1, Math.floor(w));
    const nd = Math.max(1, Math.floor(d));
    const hasRot = Boolean(rot && (rot[0] !== 0 || rot[1] !== 0 || rot[2] !== 0));
    const mat4 = hasRot ? this.makeMatrix(gx, gyPlates, gz, rot) : null;

    for (let ix = 0; ix < nw; ix += effectiveStep) {
      for (let iz = 0; iz < nd; iz += effectiveStep) {
        const lx = ix - (nw - 1) * 0.5;
        const lz = iz - (nd - 1) * 0.5;
        if (mat4) {
          this.pendingStuds.push({
            matKey: key,
            mat,
            isEngine,
            gx: lx,
            gyTopPlates: hPlates,
            gz: lz,
            tint,
            matrix: mat4,
            force: true,
            radius: BRICK_STUD_RADIUS,
            height: BRICK_STUD_HEIGHT,
          });
        } else {
          this.pendingStuds.push({
            matKey: key,
            mat,
            isEngine,
            gx: gx + lx,
            gyTopPlates: gyPlates + hPlates,
            gz: gz + lz,
            tint,
            matrix: null,
            force,
            radius: BRICK_STUD_RADIUS,
            height: BRICK_STUD_HEIGHT,
          });
        }
      }
    }
  }

  /**
   * Place a standard brick (`hPlates = 3` default) or plate (`hPlates = 1` or `2`).
   */
  addBrick(
    gx: number,
    gyPlates: number,
    gz: number,
    w: number,
    d: number,
    hPlates: number,
    opts: BrickPlacementOpts,
  ): this {
    const { key, bucket } = this.resolveBucket(opts);
    const tint = this.nextTint();
    const local = new GeometryBuffer();
    const bevel = this.detail === 'hero';
    appendBrickBox(local, w, d, hPlates * BRICK_PLATE_HEIGHT, 1.0, bevel);

    const m = this.makeMatrix(gx, gyPlates, gz, opts.rot);
    bucket.buffer.appendTransformed(local, m, tint);
    this.recordPartBox(local, m);

    const isAxisAligned = !opts.rot || (opts.rot[0] === 0 && opts.rot[1] === 0 && opts.rot[2] === 0);
    if (isAxisAligned) {
      this.markOccupiedBottom(gx, gyPlates, gz, w, d);
    }

    if (opts.studs !== false) {
      this.queueStudsGrid(
        key,
        bucket.material,
        bucket.isEngine,
        gx,
        gyPlates,
        gz,
        w,
        d,
        hPlates,
        tint,
        opts.rot,
        opts.studStep ?? 1,
        Boolean(opts.forceStuds),
      );
    }
    return this;
  }

  /** Shorthand for a 1-plate-tall studded plate. */
  addPlate(
    gx: number,
    gyPlates: number,
    gz: number,
    w: number,
    d: number,
    opts: BrickPlacementOpts,
  ): this {
    return this.addBrick(gx, gyPlates, gz, w, d, 1, opts);
  }

  /** Shorthand for a smooth studless brick tile (default 1 plate tall). */
  addTile(
    gx: number,
    gyPlates: number,
    gz: number,
    w: number,
    d: number,
    opts: BrickPlacementOpts,
    hPlates = 1,
  ): this {
    return this.addBrick(gx, gyPlates, gz, w, d, hPlates, { ...opts, studs: false });
  }

  /**
   * Subdivide a wider region into authentic real-size UCS brick tiles & studded plates
   * (max 4x4 per tile so no visible face ever looks like a giant unseamed slab!).
   * Defaults to ~65% smooth tiles + ~35% crisp stud patches.
   */
  addTiledPanel(
    gx: number,
    gyPlates: number,
    gz: number,
    w: number,
    d: number,
    hPlates: number,
    opts: BrickPlacementOpts & {
      tileW?: number;
      tileD?: number;
      studRatio?: number;
      accentColor?: BrickColorName;
      accentRatio?: number;
    },
  ): this {
    const tw = Math.max(1, opts.tileW ?? 2);
    const td = Math.max(1, opts.tileD ?? 4);
    const studRatio = opts.studRatio ?? 0.32;
    const accentRatio = opts.accentRatio ?? 0.0;

    if (this.detail === 'ai') {
      return this.addBrick(gx, gyPlates, gz, w, d, hPlates, {
        ...opts,
        studs: studRatio > 0.2,
        studStep: 2,
      });
    }

    const nx = Math.max(1, Math.round(w / tw));
    const nz = Math.max(1, Math.round(d / td));
    const stepX = w / nx;
    const stepZ = d / nz;

    const parentMat = this.makeMatrix(gx, gyPlates, gz, opts.rot);
    const baseColor = opts.color;

    for (let ix = 0; ix < nx; ix++) {
      for (let iz = 0; iz < nz; iz++) {
        const lx = -w * 0.5 + (ix + 0.5) * stepX;
        const lz = -d * 0.5 + (iz + 0.5) * stepZ;
        const hash = ((ix * 73 + iz * 151 + Math.round(gx * 7 + gz * 11)) & 255) / 255;
        const isStudded = hash < studRatio;
        const col =
          opts.accentColor && hash > 1 - accentRatio ? opts.accentColor : baseColor;

        const cellOpts: BrickPlacementOpts = {
          ...opts,
          color: col,
          studs: isStudded,
        };
        const { key, bucket } = this.resolveBucket(cellOpts);
        const tint = this.nextTint();
        const local = new GeometryBuffer();
        appendBrickBox(local, stepX, stepZ, hPlates * BRICK_PLATE_HEIGHT, 1.0, true);

        const cellMat = parentMat.clone().multiply(new THREE.Matrix4().makeTranslation(lx, 0, lz));
        bucket.buffer.appendTransformed(local, cellMat, tint);
        this.recordPartBox(local, cellMat);

        if (isStudded) {
          const nw = Math.max(1, Math.floor(stepX));
          const nd = Math.max(1, Math.floor(stepZ));
          for (let sx = 0; sx < nw; sx++) {
            for (let sz = 0; sz < nd; sz++) {
              this.pendingStuds.push({
                matKey: key,
                mat: bucket.material,
                isEngine: bucket.isEngine,
                gx: sx - (nw - 1) * 0.5,
                gyTopPlates: hPlates,
                gz: sz - (nd - 1) * 0.5,
                tint,
                matrix: cellMat,
                force: true,
                radius: BRICK_STUD_RADIUS,
                height: BRICK_STUD_HEIGHT,
              });
            }
          }
        }
      }
    }
    return this;
  }

  /** Classic ribbed brick 1×2 / w×d radiator grille tile for mechanical greebles & vents! */
  addGrille(
    gx: number,
    gyPlates: number,
    gz: number,
    w: number,
    d: number,
    opts: BrickPlacementOpts,
  ): this {
    this.addTile(gx, gyPlates, gz, w, d, opts, 0.55);
    if (this.detail === 'hero') {
      const slats = Math.max(2, Math.min(6, Math.round(d * 2.5)));
      const { bucket } = this.resolveBucket(opts);
      const tint = this.nextTint() * 0.94;
      const local = new GeometryBuffer();
      const slatD = (d * 0.55) / slats;
      for (let i = 0; i < slats; i++) {
        const zOff = -d * 0.42 + ((i + 0.5) / slats) * (d * 0.84);
        const slatBuf = new GeometryBuffer();
        appendBrickBox(slatBuf, w * 0.88, slatD, 0.45 * BRICK_PLATE_HEIGHT, 1.0, false, 0.005);
        const sm = new THREE.Matrix4().makeTranslation(0, 0.55 * BRICK_PLATE_HEIGHT, zOff);
        local.appendTransformed(slatBuf, sm, 1.0);
      }
      const m = this.makeMatrix(gx, gyPlates, gz, opts.rot);
      bucket.buffer.appendTransformed(local, m, tint);
    }
    return this;
  }

  /** Place a classic brick slope brick descending toward -Z (or inverted belly slope). */
  addSlope(
    gx: number,
    gyPlates: number,
    gz: number,
    w: number,
    d: number,
    hPlates: number,
    opts: BrickPlacementOpts & { inverted?: boolean; crestStuds?: number },
  ): this {
    const slopeOpts: BrickPlacementOpts = {
      ...opts,
      matte: opts.matte ?? true,
    };
    const { key, bucket } = this.resolveBucket(slopeOpts);
    const tint = this.nextTint();
    const local = new GeometryBuffer();
    const crest = opts.crestStuds ?? Math.min(1, d * 0.45);
    appendSlope(local, w, d, hPlates * BRICK_PLATE_HEIGHT, Boolean(opts.inverted), 1.0, crest);

    const m = this.makeMatrix(gx, gyPlates, gz, opts.rot);
    bucket.buffer.appendTransformed(local, m, tint);
    this.recordPartBox(local, m);

    if (!opts.rot && !opts.inverted) {
      this.markOccupiedBottom(gx, gyPlates, gz, w, d);
    }

    if (opts.studs === true) {
      const nw = Math.max(1, Math.floor(w));
      const zStud = opts.inverted ? 0 : d * 0.5 - 0.5;
      for (let ix = 0; ix < nw; ix++) {
        this.pendingStuds.push({
          matKey: key,
          mat: bucket.material,
          isEngine: bucket.isEngine,
          gx: ix - (nw - 1) * 0.5,
          gyTopPlates: hPlates,
          gz: zStud,
          tint,
          matrix: m,
          force: true,
          radius: BRICK_STUD_RADIUS,
          height: BRICK_STUD_HEIGHT,
        });
      }
    }
    return this;
  }

  /** Shorthand for an inverted belly brick slope rising toward -Z. */
  addInvSlope(
    gx: number,
    gyPlates: number,
    gz: number,
    w: number,
    d: number,
    hPlates: number,
    opts: BrickPlacementOpts & { crestStuds?: number },
  ): this {
    return this.addSlope(gx, gyPlates, gz, w, d, hPlates, { ...opts, inverted: true });
  }

  /**
   * UCS Primitive #1: Place a smooth curved brick bow/slope brick curving cleanly toward -Z
   * (or `inverted: true` for smooth curved underbellies!).
   */
  addCurvedSlope(
    gx: number,
    gyPlates: number,
    gz: number,
    w: number,
    d: number,
    hPlates: number,
    opts: BrickPlacementOpts & { inverted?: boolean; segments?: number },
  ): this {
    const { bucket } = this.resolveBucket(opts);
    const tint = this.nextTint();
    const segs = opts.segments ?? (this.detail === 'hero' ? 6 : 3);
    const local = new GeometryBuffer();
    appendCurvedSlope(
      local,
      w,
      d,
      hPlates * BRICK_PLATE_HEIGHT,
      segs,
      1.0,
      Boolean(opts.inverted),
    );
    const m = this.makeMatrix(gx, gyPlates, gz, opts.rot);
    bucket.buffer.appendTransformed(local, m, tint);
    this.recordPartBox(local, m);
    return this;
  }

  /**
   * UCS Primitive #2: Place a multi-axis tapered brick nose/wing/hull prism tapering simultaneously
   * in BOTH width (`wBack -> wFront`) AND height (`hBackPlates -> hFrontPlates`) toward -Z.
   */
  addTaperedWedge(
    gx: number,
    gyPlates: number,
    gz: number,
    wBack: number,
    wFront: number,
    hBackPlates: number,
    hFrontPlates: number,
    d: number,
    opts: BrickPlacementOpts & { yFrontOffsetPlates?: number },
  ): this {
    const { bucket } = this.resolveBucket(opts);
    const tint = this.nextTint();
    const local = new GeometryBuffer();
    appendTaperedWedge(
      local,
      wBack,
      wFront,
      hBackPlates * BRICK_PLATE_HEIGHT,
      hFrontPlates * BRICK_PLATE_HEIGHT,
      d,
      (opts.yFrontOffsetPlates ?? 0) * BRICK_PLATE_HEIGHT,
      1.0,
    );
    const m = this.makeMatrix(gx, gyPlates, gz, opts.rot);
    bucket.buffer.appendTransformed(local, m, tint);
    this.recordPartBox(local, m);
    return this;
  }

  /**
   * UCS Primitive #3: Place an integrated ribbed brick engine nozzle bell with dark recessed inner
   * throat AND deeply inset glowing core (facing +Z rear exhaust by default).
   */
  addEngineNozzle(
    gx: number,
    gyPlates: number,
    gz: number,
    rOuter: number,
    rExit: number,
    lengthPlates: number,
    opts: {
      outerColor?: BrickColorName;
      outerMaterialOverride?: THREE.Material;
      outerMaterialKey?: string;
      coreColor: BrickColorName;
      coreMaterialOverride?: THREE.Material;
      coreMaterialKey?: string;
      coreEmissive?: number;
      ribs?: number;
      segments?: number;
      rot?: [number, number, number];
    },
  ): this {
    const outerOpts: BrickPlacementOpts = {
      color: opts.outerColor ?? 'DARK_BLUISH_GRAY',
      materialOverride: opts.outerMaterialOverride,
      materialKey: opts.outerMaterialKey,
      studs: false,
    };
    const darkOpts: BrickPlacementOpts = {
      color: 'GUNMETAL',
      materialOverride: opts.outerMaterialOverride,
      materialKey: opts.outerMaterialKey,
      studs: false,
    };
    const coreOpts: BrickPlacementOpts = {
      color: opts.coreColor,
      emissive: opts.coreEmissive ?? 2.4,
      materialOverride: opts.coreMaterialOverride,
      materialKey: opts.coreMaterialKey,
      isEngine: true,
      studs: false,
    };

    const { bucket: outerB } = this.resolveBucket(outerOpts);
    const { bucket: darkB } = this.resolveBucket(darkOpts);
    const { bucket: coreB } = this.resolveBucket(coreOpts);

    const localOuter = new GeometryBuffer();
    const localDark = new GeometryBuffer();
    const localCore = new GeometryBuffer();
    const segs = opts.segments ?? (this.detail === 'hero' ? 14 : 8);
    appendEngineNozzle(
      localOuter,
      localDark,
      localCore,
      rOuter,
      rExit,
      lengthPlates * BRICK_PLATE_HEIGHT,
      this.detail === 'hero' ? (opts.ribs ?? 2) : 0,
      segs,
      1.0,
    );

    const m = this.makeMatrix(gx, gyPlates, gz, opts.rot);
    const tint = this.nextTint();
    outerB.buffer.appendTransformed(localOuter, m, tint);
    darkB.buffer.appendTransformed(localDark, m, 0.92);
    coreB.buffer.appendTransformed(localCore, m, 1.0);
    this.recordPartBox(localOuter, m);
    return this;
  }

  /**
   * UCS Primitive #3b: Deeply recessed hollow cylindrical brick turbine air intake facing -Z forward
   * (tapered lip collar, dark recessed turbine bore, internal spinner cone & radial compressor vanes).
   */
  addTurbineIntake(
    gx: number,
    gyPlates: number,
    gz: number,
    rRear: number,
    rFront: number,
    lengthPlates: number,
    opts: {
      outerColor?: BrickColorName;
      boreColor?: BrickColorName;
      vaneColor?: BrickColorName;
      vanes?: number;
      segments?: number;
      rot?: [number, number, number];
    } = {},
  ): this {
    const outerB = this.resolveBucket({
      color: opts.outerColor ?? 'DARK_BLUISH_GRAY',
      studs: false,
    }).bucket;
    const boreB = this.resolveBucket({
      color: opts.boreColor ?? 'BLACK',
      studs: false,
    }).bucket;
    const vaneB = this.resolveBucket({
      color: opts.vaneColor ?? 'GUNMETAL',
      studs: false,
    }).bucket;

    const localOuter = new GeometryBuffer();
    const localBore = new GeometryBuffer();
    const localVane = new GeometryBuffer();
    const segs = opts.segments ?? (this.detail === 'hero' ? 16 : 8);
    const vanes = this.detail === 'hero' ? (opts.vanes ?? 6) : 0;
    appendTurbineIntake(
      localOuter,
      localBore,
      localVane,
      rRear,
      rFront,
      lengthPlates * BRICK_PLATE_HEIGHT,
      vanes,
      segs,
      1.0,
    );

    const m = this.makeMatrix(gx, gyPlates, gz, opts.rot);
    const tint = this.nextTint();
    outerB.buffer.appendTransformed(localOuter, m, tint);
    boreB.buffer.appendTransformed(localBore, m, 0.88);
    vaneB.buffer.appendTransformed(localVane, m, 0.94);
    this.recordPartBox(localOuter, m);
    return this;
  }

  /**
   * UCS Primitive #4: Place a 3D multi-pane framed brick fighter canopy facing -Z with raised
   * opaque structural mullions + optional visible dark interior, pilot helmet, and console stud!
   */
  addFramedCanopy(
    gx: number,
    gyPlates: number,
    gz: number,
    wBack: number,
    wFront: number,
    hBackPlates: number,
    hFrontPlates: number,
    d: number,
    opts: {
      frameColor: BrickColorName;
      glassColor?: BrickColorName;
      glassMaterialOverride?: THREE.Material;
      glassMaterialKey?: string;
      frameThick?: number;
      rot?: [number, number, number];
      interior?: boolean;
      pilotColor?: BrickColorName;
    },
  ): this {
    const glassOpts: BrickPlacementOpts = {
      color: opts.glassColor ?? 'TRANS_BLACK',
      materialOverride: opts.glassMaterialOverride,
      materialKey: opts.glassMaterialKey,
      studs: false,
    };
    const frameOpts: BrickPlacementOpts = {
      color: opts.frameColor,
      studs: false,
    };
    const { bucket: glassB } = this.resolveBucket(glassOpts);
    const { bucket: frameB } = this.resolveBucket(frameOpts);

    const localGlass = new GeometryBuffer();
    const localFrame = new GeometryBuffer();
    appendFramedCanopy(
      localGlass,
      localFrame,
      wBack,
      wFront,
      hBackPlates * BRICK_PLATE_HEIGHT,
      hFrontPlates * BRICK_PLATE_HEIGHT,
      d,
      opts.frameThick ?? 0.24,
      1.0,
    );

    const m = this.makeMatrix(gx, gyPlates, gz, opts.rot);
    const tint = this.nextTint();
    glassB.buffer.appendTransformed(localGlass, m, 1.0);
    frameB.buffer.appendTransformed(localFrame, m, tint);
    this.recordPartBox(localFrame, m);

    if (opts.interior !== false && this.detail === 'hero') {
      // Visible dark cockpit seat + pilot helmet + glowing HUD console stud inside the canopy!
      this.addBrick(gx, gyPlates + 0.4, gz + d * 0.16, Math.min(1.6, wBack * 0.45), 1.0, Math.max(1.5, hBackPlates * 0.45), {
        color: 'DARK_BLUISH_GRAY',
        rot: opts.rot,
        studs: false,
      });
      this.addDome(gx, gyPlates + hBackPlates * 0.48, gz + d * 0.12, Math.min(0.65, wBack * 0.20), Math.min(0.65, wBack * 0.20), {
        color: opts.pilotColor ?? 'ORANGE',
        rot: opts.rot,
        segments: 8,
        rings: 4,
      });
      this.addSingleStud(gx, gyPlates + 0.8, gz - d * 0.24, {
        color: 'TRANS_LIGHT_BLUE',
        emissive: 1.4,
        rot: opts.rot,
        radius: 0.22,
      });
    }
    return this;
  }

  /** Place a triangular/trapezoidal brick wedge plate tapering toward -Z. */
  addWedge(
    gx: number,
    gyPlates: number,
    gz: number,
    w: number,
    d: number,
    hPlates: number,
    side: 'L' | 'R' | 'SYM',
    opts: BrickPlacementOpts & { cutW?: number },
  ): this {
    const { key, bucket } = this.resolveBucket(opts);
    const tint = this.nextTint();
    const local = new GeometryBuffer();
    const cutW = opts.cutW ?? 1.0;
    appendWedgePlate(local, w, d, hPlates * BRICK_PLATE_HEIGHT, side, cutW, 1.0);

    const m = this.makeMatrix(gx, gyPlates, gz, opts.rot);
    bucket.buffer.appendTransformed(local, m, tint);
    this.recordPartBox(local, m);

    if (opts.studs !== false) {
      const step = this.detail === 'ai' ? Math.max(opts.studStep ?? 1, 2) : (opts.studStep ?? 1);
      const nw = Math.max(1, Math.floor(w));
      const nd = Math.max(1, Math.floor(d));
      for (let iz = 0; iz < nd; iz += step) {
        const lz = iz - (nd - 1) * 0.5;
        const t = Math.max(0, Math.min(1, (d * 0.5 - lz) / Math.max(0.5, d)));
        let minX = -w * 0.5;
        let maxX = w * 0.5;
        if (side === 'L') {
          minX = -w * 0.5 + t * (w - cutW);
        } else if (side === 'R') {
          maxX = w * 0.5 - t * (w - cutW);
        } else {
          const halfW = (w * (1 - t) + cutW * t) * 0.5;
          minX = -halfW;
          maxX = halfW;
        }
        for (let ix = 0; ix < nw; ix += step) {
          const lx = ix - (nw - 1) * 0.5;
          if (lx >= minX + 0.32 && lx <= maxX - 0.32) {
            this.pendingStuds.push({
              matKey: key,
              mat: bucket.material,
              isEngine: bucket.isEngine,
              gx: lx,
              gyTopPlates: hPlates,
              gz: lz,
              tint,
              matrix: m,
              force: true,
              radius: BRICK_STUD_RADIUS,
              height: BRICK_STUD_HEIGHT,
            });
          }
        }
      }
    }
    return this;
  }

  /** Place a custom extruded 2D polygon plate in XZ. */
  addPolygonPlate(
    gx: number,
    gyPlates: number,
    gz: number,
    ptsXZ: ReadonlyArray<readonly [number, number]>,
    hPlates: number,
    opts: BrickPlacementOpts,
  ): this {
    const { bucket } = this.resolveBucket(opts);
    const tint = this.nextTint();
    const local = new GeometryBuffer();
    appendPolygonPrism(local, ptsXZ, hPlates * BRICK_PLATE_HEIGHT, 1.0);
    const m = this.makeMatrix(gx, gyPlates, gz, opts.rot);
    bucket.buffer.appendTransformed(local, m, tint);
    this.recordPartBox(local, m);
    return this;
  }

  /** Place a cylindrical brick round brick/plate/cone (aligned along +Y before `rot`). */
  addCylinder(
    gx: number,
    gyPlates: number,
    gz: number,
    rBottom: number,
    rTop: number,
    hPlates: number,
    opts: BrickPlacementOpts & { segments?: number; centerStud?: boolean; ringStuds?: number },
  ): this {
    const { key, bucket } = this.resolveBucket(opts);
    const tint = this.nextTint();
    const segs = opts.segments ?? (this.detail === 'hero' ? 16 : 10);
    const local = new GeometryBuffer();
    appendCylinder(local, rBottom, rTop, hPlates * BRICK_PLATE_HEIGHT, segs, 1.0, true, true);
    const m = this.makeMatrix(gx, gyPlates, gz, opts.rot);
    bucket.buffer.appendTransformed(local, m, tint);
    this.recordPartBox(local, m);

    if (opts.centerStud && rTop >= 0.35) {
      this.pendingStuds.push({
        matKey: key,
        mat: bucket.material,
        isEngine: bucket.isEngine,
        gx: 0,
        gyTopPlates: hPlates,
        gz: 0,
        tint,
        matrix: m,
        force: true,
        radius: BRICK_STUD_RADIUS,
        height: BRICK_STUD_HEIGHT,
      });
    }
    if (opts.ringStuds && opts.ringStuds > 0 && rTop >= 1.0) {
      const ringR = rTop - 0.52;
      const count = this.detail === 'ai' ? Math.max(4, Math.floor(opts.ringStuds / 2)) : opts.ringStuds;
      for (let i = 0; i < count; i++) {
        const a = (i / count) * Math.PI * 2;
        this.pendingStuds.push({
          matKey: key,
          mat: bucket.material,
          isEngine: bucket.isEngine,
          gx: Math.cos(a) * ringR,
          gyTopPlates: hPlates,
          gz: Math.sin(a) * ringR,
          tint,
          matrix: m,
          force: true,
          radius: BRICK_STUD_RADIUS,
          height: BRICK_STUD_HEIGHT,
        });
      }
    }
    return this;
  }

  /** Place a brick dome or sphere. */
  addDome(
    gx: number,
    gyPlates: number,
    gz: number,
    radius: number,
    heightStuds: number,
    opts: BrickPlacementOpts & { segments?: number; rings?: number; fullSphere?: boolean },
  ): this {
    const { bucket } = this.resolveBucket(opts);
    const tint = this.nextTint();
    const segs = opts.segments ?? (this.detail === 'hero' ? 18 : 10);
    const rings = opts.rings ?? (this.detail === 'hero' ? 7 : 4);
    const local = new GeometryBuffer();
    appendDome(local, radius, heightStuds, segs, rings, 1.0, Boolean(opts.fullSphere));
    const m = this.makeMatrix(gx, gyPlates, gz, opts.rot);
    bucket.buffer.appendTransformed(local, m, tint);
    this.recordPartBox(local, m);
    return this;
  }

  /** Place a parabolic brick radar dish (concave face pointing +Y before `rot`). */
  addDish(
    gx: number,
    gyPlates: number,
    gz: number,
    radius: number,
    depthStuds: number,
    opts: BrickPlacementOpts & { segments?: number },
  ): this {
    const { bucket } = this.resolveBucket(opts);
    const tint = this.nextTint();
    const segs = opts.segments ?? (this.detail === 'hero' ? 18 : 10);
    const local = new GeometryBuffer();
    appendDish(local, radius, depthStuds, segs, 1.0);
    const m = this.makeMatrix(gx, gyPlates, gz, opts.rot);
    bucket.buffer.appendTransformed(local, m, tint);
    this.recordPartBox(local, m);
    return this;
  }

  /** Place a brick cannon barrel / structural bar extending along `axis` ('x' | 'y' | 'z'). */
  addBar(
    gx: number,
    gyPlates: number,
    gz: number,
    lengthStuds: number,
    radiusStuds: number,
    opts: BrickPlacementOpts & { axis?: 'x' | 'y' | 'z'; segments?: number },
  ): this {
    const axis = opts.axis ?? 'z';
    let rot: [number, number, number] = opts.rot ? [...opts.rot] : [0, 0, 0];
    let ox = gx;
    let oy = gyPlates;
    let oz = gz;

    if (axis === 'z') {
      rot = [rot[0] - Math.PI * 0.5, rot[1], rot[2]];
      oz += lengthStuds * 0.5;
    } else if (axis === 'x') {
      rot = [rot[0], rot[1], rot[2] - Math.PI * 0.5];
      ox -= lengthStuds * 0.5;
    } else {
      oy -= (lengthStuds * 0.5) / BRICK_PLATE_HEIGHT;
    }

    return this.addCylinder(
      ox,
      oy,
      oz,
      radiusStuds,
      radiusStuds,
      lengthStuds / BRICK_PLATE_HEIGHT,
      {
        ...opts,
        rot,
        segments: opts.segments ?? (this.detail === 'hero' ? 10 : 6),
        studs: false,
      },
    );
  }

  /** Place a single explicit raised stud. */
  addSingleStud(
    gx: number,
    gyPlates: number,
    gz: number,
    opts: BrickPlacementOpts & { radius?: number; height?: number },
  ): this {
    const { key, bucket } = this.resolveBucket(opts);
    const tint = this.nextTint();
    const hasRot = Boolean(opts.rot && (opts.rot[0] !== 0 || opts.rot[1] !== 0 || opts.rot[2] !== 0));
    const mat4 = hasRot ? this.makeMatrix(gx, gyPlates, gz, opts.rot) : null;
    this.pendingStuds.push({
      matKey: key,
      mat: bucket.material,
      isEngine: bucket.isEngine,
      gx: mat4 ? 0 : gx,
      gyTopPlates: mat4 ? 0 : gyPlates,
      gz: mat4 ? 0 : gz,
      tint,
      matrix: mat4,
      force: true,
      radius: opts.radius ?? BRICK_STUD_RADIUS,
      height: opts.height ?? BRICK_STUD_HEIGHT,
    });
    return this;
  }

  /** Convert stud/plate coordinates to exact local Three.js world vector. */
  toLocalPos(gx: number, gyPlates: number, gz: number): THREE.Vector3 {
    return new THREE.Vector3(
      gx * this.studScale,
      gyPlates * BRICK_PLATE_HEIGHT * this.studScale,
      gz * this.studScale,
    );
  }

  /** Return top solid brick hex colors used in this model (for brick-shatter explosion debris). */
  getBrickColors(fallback: number[] = [0xa0a5a9, 0x6c6e68]): number[] {
    const sorted = [...this.colorWeights.entries()]
      .sort((a, b) => b[1] - a[1])
      .map(([hex]) => hex);
    return sorted.length > 0 ? sorted.slice(0, 6) : fallback;
  }

  /**
   * Flush all non-occluded studs and compile all accumulated brick geometry into a compact
   * `THREE.Group` with one merged `THREE.Mesh` per unique material.
   */
  build(name = 'BrickModel'): {
    group: THREE.Group;
    engineMeshes: THREE.Mesh[];
    brickColors: number[];
  } {
    for (const s of this.pendingStuds) {
      if (!s.force && !s.matrix && this.isStudOccluded(s.gx, s.gyTopPlates, s.gz)) {
        continue;
      }
      const bucket = this.buckets.get(s.matKey);
      if (!bucket) continue;

      if (s.matrix) {
        const local = new GeometryBuffer();
        appendStud(
          local,
          s.gx,
          s.gyTopPlates * BRICK_PLATE_HEIGHT,
          s.gz,
          this.studSegments,
          1.0,
          s.radius,
          s.height,
        );
        bucket.buffer.appendTransformed(local, s.matrix, s.tint);
      } else {
        appendStud(
          bucket.buffer,
          s.gx * this.studScale,
          s.gyTopPlates * BRICK_PLATE_HEIGHT * this.studScale,
          s.gz * this.studScale,
          this.studSegments,
          s.tint,
          s.radius * this.studScale,
          s.height * this.studScale,
          0.042 * this.studScale,
        );
      }
    }

    const group = new THREE.Group();
    group.name = name;
    const engineMeshes: THREE.Mesh[] = [];

    for (const [key, bucket] of this.buckets) {
      if (bucket.buffer.positions.length === 0) continue;
      const geom = bucket.buffer.toBufferGeometry(true);
      const mesh = new THREE.Mesh(geom, bucket.material);
      mesh.name = `${name}_${key}`;
      mesh.castShadow = !bucket.isEngine;
      mesh.receiveShadow = !bucket.isEngine;
      group.add(mesh);
      if (bucket.isEngine) {
        engineMeshes.push(mesh);
      }
    }

    return {
      group,
      engineMeshes,
      brickColors: this.getBrickColors(),
    };
  }
}
