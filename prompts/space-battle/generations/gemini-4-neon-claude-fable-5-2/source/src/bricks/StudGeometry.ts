import * as THREE from 'three';
import {
  BRICK_BEVEL,
  BRICK_PLATE_HEIGHT,
  BRICK_SEAM,
  BRICK_STUD_CHAMFER,
  BRICK_STUD_HEIGHT,
  BRICK_STUD_RADIUS,
} from './BrickPalette';

/**
 * Raw geometry accumulator used by primitives and BrickAssembler so
 * hundreds of bricks, curved slopes, canopies, nozzles, and studs merge
 * into a handful of draw calls with guaranteed consistent attributes.
 */
export class GeometryBuffer {
  readonly positions: number[] = [];
  readonly normals: number[] = [];
  readonly uvs: number[] = [];
  readonly colors: number[] = [];

  pushTri(
    ax: number, ay: number, az: number,
    bx: number, by: number, bz: number,
    cx: number, cy: number, cz: number,
    r: number, g: number, b: number,
    u0 = 0, v0 = 0, u1 = 1, v1 = 0, u2 = 1, v2 = 1,
    nax?: number, nay?: number, naz?: number,
    nbx?: number, nby?: number, nbz?: number,
    ncx?: number, ncy?: number, ncz?: number,
  ): void {
    let fnx = 0;
    let fny = 1;
    let fnz = 0;
    if (nax === undefined) {
      const e1x = bx - ax;
      const e1y = by - ay;
      const e1z = bz - az;
      const e2x = cx - ax;
      const e2y = cy - ay;
      const e2z = cz - az;
      fnx = e1y * e2z - e1z * e2y;
      fny = e1z * e2x - e1x * e2z;
      fnz = e1x * e2y - e1y * e2x;
      const len = Math.hypot(fnx, fny, fnz) || 1;
      fnx /= len;
      fny /= len;
      fnz /= len;
    }

    this.positions.push(ax, ay, az, bx, by, bz, cx, cy, cz);
    this.normals.push(
      nax ?? fnx, nay ?? fny, naz ?? fnz,
      nbx ?? fnx, nby ?? fny, nbz ?? fnz,
      ncx ?? fnx, ncy ?? fny, ncz ?? fnz,
    );
    this.uvs.push(u0, v0, u1, v1, u2, v2);
    this.colors.push(r, g, b, r, g, b, r, g, b);
  }

  pushQuad(
    ax: number, ay: number, az: number,
    bx: number, by: number, bz: number,
    cx: number, cy: number, cz: number,
    dx: number, dy: number, dz: number,
    r: number, g: number, b: number,
    u0 = 0, v0 = 0, u1 = 1, v1 = 0, u2 = 1, v2 = 1, u3 = 0, v3 = 1,
  ): void {
    this.pushTri(ax, ay, az, bx, by, bz, cx, cy, cz, r, g, b, u0, v0, u1, v1, u2, v2);
    this.pushTri(ax, ay, az, cx, cy, cz, dx, dy, dz, r, g, b, u0, v0, u2, v2, u3, v3);
  }

  /**
   * Push a quad with baked vertical contact-shadow vertex AO gradient:
   * bottom edge (a, b) receives `botShade`, top edge (c, d) receives `topShade`.
   */
  pushGradQuad(
    ax: number, ay: number, az: number,
    bx: number, by: number, bz: number,
    cx: number, cy: number, cz: number,
    dx: number, dy: number, dz: number,
    botShade: number,
    topShade: number,
    u0 = 0, v0 = 0, u1 = 1, v1 = 0, u2 = 1, v2 = 1, u3 = 0, v3 = 1,
  ): void {
    const e1x = bx - ax, e1y = by - ay, e1z = bz - az;
    const e2x = cx - ax, e2y = cy - ay, e2z = cz - az;
    let fnx = e1y * e2z - e1z * e2y;
    let fny = e1z * e2x - e1x * e2z;
    let fnz = e1x * e2y - e1y * e2x;
    const len = Math.hypot(fnx, fny, fnz) || 1;
    fnx /= len; fny /= len; fnz /= len;

    // Triangle 1: a (bot), b (bot), c (top)
    this.positions.push(ax, ay, az, bx, by, bz, cx, cy, cz);
    this.normals.push(fnx, fny, fnz, fnx, fny, fnz, fnx, fny, fnz);
    this.uvs.push(u0, v0, u1, v1, u2, v2);
    this.colors.push(botShade, botShade, botShade, botShade, botShade, botShade, topShade, topShade, topShade);

    // Triangle 2: a (bot), c (top), d (top)
    this.positions.push(ax, ay, az, cx, cy, cz, dx, dy, dz);
    this.normals.push(fnx, fny, fnz, fnx, fny, fnz, fnx, fny, fnz);
    this.uvs.push(u0, v0, u2, v2, u3, v3);
    this.colors.push(botShade, botShade, botShade, topShade, topShade, topShade, topShade, topShade, topShade);
  }

  /** Transform and append another GeometryBuffer into this buffer. */
  appendTransformed(src: GeometryBuffer, matrix: THREE.Matrix4, tint = 1.0): void {
    const e = matrix.elements;
    const nMat = new THREE.Matrix3().getNormalMatrix(matrix);
    const ne = nMat.elements;
    const p = src.positions;
    const n = src.normals;
    const u = src.uvs;
    const c = src.colors;

    for (let i = 0; i < p.length; i += 3) {
      const x = p[i];
      const y = p[i + 1];
      const z = p[i + 2];
      this.positions.push(
        e[0] * x + e[4] * y + e[8] * z + e[12],
        e[1] * x + e[5] * y + e[9] * z + e[13],
        e[2] * x + e[6] * y + e[10] * z + e[14],
      );

      const nx = n[i];
      const ny = n[i + 1];
      const nz = n[i + 2];
      const tnx = ne[0] * nx + ne[3] * ny + ne[6] * nz;
      const tny = ne[1] * nx + ne[4] * ny + ne[7] * nz;
      const tnz = ne[2] * nx + ne[5] * ny + ne[8] * nz;
      const len = Math.hypot(tnx, tny, tnz) || 1;
      this.normals.push(tnx / len, tny / len, tnz / len);

      this.colors.push(
        Math.min(1, c[i] * tint),
        Math.min(1, c[i + 1] * tint),
        Math.min(1, c[i + 2] * tint),
      );
    }
    for (let i = 0; i < u.length; i++) {
      this.uvs.push(u[i]);
    }
  }

  /** Compute local-space axis-aligned bounding box of all vertices currently in buffer. */
  computeLocalBox(target = new THREE.Box3()): THREE.Box3 {
    target.makeEmpty();
    const p = this.positions;
    for (let i = 0; i < p.length; i += 3) {
      const x = p[i], y = p[i + 1], z = p[i + 2];
      if (x < target.min.x) target.min.x = x;
      if (y < target.min.y) target.min.y = y;
      if (z < target.min.z) target.min.z = z;
      if (x > target.max.x) target.max.x = x;
      if (y > target.max.y) target.max.y = y;
      if (z > target.max.z) target.max.z = z;
    }
    return target;
  }

  toBufferGeometry(includeVertexColors = true): THREE.BufferGeometry {
    const geom = new THREE.BufferGeometry();
    geom.setAttribute('position', new THREE.Float32BufferAttribute(this.positions, 3));
    geom.setAttribute('normal', new THREE.Float32BufferAttribute(this.normals, 3));
    geom.setAttribute('uv', new THREE.Float32BufferAttribute(this.uvs, 2));
    if (includeVertexColors) {
      geom.setAttribute('color', new THREE.Float32BufferAttribute(this.colors, 3));
    }
    geom.computeBoundingSphere();
    geom.computeBoundingBox();
    return geom;
  }
}

/**
 * Append a chamfered cylindrical molded stud centered at (cx, yBase, cz), extending +Y.
 */
export function appendStud(
  buf: GeometryBuffer,
  cx: number,
  yBase: number,
  cz: number,
  segments = 8,
  tint = 1.0,
  radius = BRICK_STUD_RADIUS,
  height = BRICK_STUD_HEIGHT,
  chamfer = BRICK_STUD_CHAMFER,
): void {
  const y0 = yBase - 0.004;
  const yMid = yBase + Math.max(height - chamfer, height * 0.65);
  const yTop = yBase + height;
  const rTop = Math.max(radius - chamfer, radius * 0.72);
  // Baked physical contact-shadow vertex AO: crisp dark crevice ring around stud base (0.70)
  // ramping smoothly to bright plastic specular rim (0.98) and crown cap (1.03)!
  const baseAO = tint * 0.70;
  const midAO = tint * 0.97;
  const topTint = Math.min(1, tint * 1.03);

  for (let i = 0; i < segments; i++) {
    const a0 = (i / segments) * Math.PI * 2;
    const a1 = ((i + 1) / segments) * Math.PI * 2;
    const c0 = Math.cos(a0);
    const s0 = -Math.sin(a0);
    const c1 = Math.cos(a1);
    const s1 = -Math.sin(a1);

    const x0 = cx + radius * c0;
    const z0 = cz + radius * s0;
    const x1 = cx + radius * c1;
    const z1 = cz + radius * s1;

    const tx0 = cx + rTop * c0;
    const tz0 = cz + rTop * s0;
    const tx1 = cx + rTop * c1;
    const tz1 = cz + rTop * s1;

    // Cylinder wall with baked base-crevice AO gradient
    buf.positions.push(x0, y0, z0, x1, y0, z1, x1, yMid, z1);
    buf.normals.push(c0, 0, s0, c1, 0, s1, c1, 0, s1);
    buf.uvs.push(i / segments, 0, (i + 1) / segments, 0, (i + 1) / segments, 0.75);
    buf.colors.push(baseAO, baseAO, baseAO, baseAO, baseAO, baseAO, midAO, midAO, midAO);

    buf.positions.push(x0, y0, z0, x1, yMid, z1, x0, yMid, z0);
    buf.normals.push(c0, 0, s0, c1, 0, s1, c0, 0, s0);
    buf.uvs.push(i / segments, 0, (i + 1) / segments, 0.75, i / segments, 0.75);
    buf.colors.push(baseAO, baseAO, baseAO, midAO, midAO, midAO, midAO, midAO, midAO);

    const chN = 0.7071;
    buf.pushTri(
      x0, yMid, z0, x1, yMid, z1, tx1, yTop, tz1,
      topTint, topTint, topTint,
      0, 0, 1, 0, 1, 1,
      c0 * chN, chN, s0 * chN, c1 * chN, chN, s1 * chN, c1 * chN, chN, s1 * chN,
    );
    buf.pushTri(
      x0, yMid, z0, tx1, yTop, tz1, tx0, yTop, tz0,
      topTint, topTint, topTint,
      0, 0, 1, 1, 0, 1,
      c0 * chN, chN, s0 * chN, c1 * chN, chN, s1 * chN, c0 * chN, chN, s0 * chN,
    );

    buf.pushTri(
      cx, yTop, cz, tx0, yTop, tz0, tx1, yTop, tz1,
      topTint, topTint, topTint,
      0.5, 0.5, 0.5 + 0.5 * c0, 0.5 + 0.5 * s0, 0.5 + 0.5 * c1, 0.5 + 0.5 * s1,
      0, 1, 0, 0, 1, 0, 0, 1, 0,
    );
  }
}

/**
 * Append an axis-aligned brick/plate/tile body centered on X/Z, y in [0, h].
 * When `bevelTop` is true, adds a crisp brick top rim chamfer catching specular highlights.
 */
export function appendBrickBox(
  buf: GeometryBuffer,
  wStuds: number,
  dStuds: number,
  hUnits: number,
  tint = 1.0,
  bevelTop = true,
  seam = BRICK_SEAM,
): void {
  const hx = Math.max(0.05, wStuds * 0.5 - seam);
  const hz = Math.max(0.05, dStuds * 0.5 - seam);
  const y0 = 0;
  const y1 = hUnits;
  const bev = bevelTop ? Math.min(BRICK_BEVEL, hx * 0.25, hz * 0.25, hUnits * 0.22) : 0;
  const ySide = y1 - bev;
  const tx = hx - bev;
  const tz = hz - bev;

  // Baked vertical contact-shadow AO: crisp dark seam along bottom brick joint (0.78 -> 0.96)
  const sideBotAO = tint * 0.78;
  const sideTopAO = tint * 0.96;
  const botTint = tint * 0.76;
  const topTint = Math.min(1, tint * 1.02);

  buf.pushQuad(-hx, y0, -hz, hx, y0, -hz, hx, y0, hz, -hx, y0, hz, botTint, botTint, botTint);
  buf.pushGradQuad(-hx, y0, hz, hx, y0, hz, hx, ySide, hz, -hx, ySide, hz, sideBotAO, sideTopAO);
  buf.pushGradQuad(hx, y0, -hz, -hx, y0, -hz, -hx, ySide, -hz, hx, ySide, -hz, sideBotAO, sideTopAO);
  buf.pushGradQuad(hx, y0, hz, hx, y0, -hz, hx, ySide, -hz, hx, ySide, hz, sideBotAO, sideTopAO);
  buf.pushGradQuad(-hx, y0, -hz, -hx, y0, hz, -hx, ySide, hz, -hx, ySide, -hz, sideBotAO, sideTopAO);
  buf.pushQuad(-tx, y1, tz, tx, y1, tz, tx, y1, -tz, -tx, y1, -tz, topTint, topTint, topTint);

  if (bev > 0) {
    const bTint = Math.min(1, tint * 1.04);
    buf.pushQuad(-hx, ySide, hz, hx, ySide, hz, tx, y1, tz, -tx, y1, tz, bTint, bTint, bTint);
    buf.pushQuad(hx, ySide, -hz, -hx, ySide, -hz, -tx, y1, -tz, tx, y1, -tz, bTint, bTint, bTint);
    buf.pushQuad(hx, ySide, hz, hx, ySide, -hz, tx, y1, -tz, tx, y1, tz, bTint, bTint, bTint);
    buf.pushQuad(-hx, ySide, -hz, -hx, ySide, hz, -tx, y1, tz, -tx, y1, -tz, bTint, bTint, bTint);
  }
}

/**
 * Append a classic brick sloped brick descending toward -Z (or inverted belly slope).
 */
export function appendSlope(
  buf: GeometryBuffer,
  wStuds: number,
  dStuds: number,
  hUnits: number,
  inverted = false,
  tint = 1.0,
  crestStuds = 1.0,
): void {
  const hx = Math.max(0.05, wStuds * 0.5 - BRICK_SEAM);
  const hz = Math.max(0.05, dStuds * 0.5 - BRICK_SEAM);
  const lipH = Math.min(hUnits * 0.28, BRICK_PLATE_HEIGHT * 0.55);
  const crestZ = hz - Math.min(crestStuds, dStuds * 0.55);

  const sideTint = tint * 0.92;
  const slopeTint = tint * 0.99;
  const topTint = Math.min(1, tint * 1.02);
  const botTint = tint * 0.84;

  if (!inverted) {
    buf.pushQuad(-hx, 0, -hz, hx, 0, -hz, hx, 0, hz, -hx, 0, hz, botTint, botTint, botTint);
    buf.pushQuad(-hx, 0, hz, hx, 0, hz, hx, hUnits, hz, -hx, hUnits, hz, sideTint, sideTint, sideTint);
    buf.pushQuad(hx, 0, -hz, -hx, 0, -hz, -hx, lipH, -hz, hx, lipH, -hz, sideTint, sideTint, sideTint);
    buf.pushQuad(-hx, hUnits, hz, hx, hUnits, hz, hx, hUnits, crestZ, -hx, hUnits, crestZ, topTint, topTint, topTint);
    buf.pushQuad(-hx, hUnits, crestZ, hx, hUnits, crestZ, hx, lipH, -hz, -hx, lipH, -hz, slopeTint, slopeTint, slopeTint);

    buf.pushQuad(hx, 0, hz, hx, 0, crestZ, hx, hUnits, crestZ, hx, hUnits, hz, sideTint, sideTint, sideTint);
    buf.pushQuad(hx, 0, crestZ, hx, 0, -hz, hx, lipH, -hz, hx, hUnits, crestZ, sideTint, sideTint, sideTint);

    buf.pushQuad(-hx, 0, crestZ, -hx, 0, hz, -hx, hUnits, hz, -hx, hUnits, crestZ, sideTint, sideTint, sideTint);
    buf.pushQuad(-hx, 0, -hz, -hx, 0, crestZ, -hx, hUnits, crestZ, -hx, lipH, -hz, sideTint, sideTint, sideTint);
  } else {
    const lipY = hUnits - lipH;
    buf.pushQuad(-hx, hUnits, hz, hx, hUnits, hz, hx, hUnits, -hz, -hx, hUnits, -hz, topTint, topTint, topTint);
    buf.pushQuad(-hx, 0, hz, hx, 0, hz, hx, hUnits, hz, -hx, hUnits, hz, sideTint, sideTint, sideTint);
    buf.pushQuad(hx, lipY, -hz, -hx, lipY, -hz, -hx, hUnits, -hz, hx, hUnits, -hz, sideTint, sideTint, sideTint);
    buf.pushQuad(-hx, 0, crestZ, hx, 0, crestZ, hx, 0, hz, -hx, 0, hz, botTint, botTint, botTint);
    buf.pushQuad(-hx, lipY, -hz, hx, lipY, -hz, hx, 0, crestZ, -hx, 0, crestZ, slopeTint, slopeTint, slopeTint);

    buf.pushQuad(hx, 0, hz, hx, 0, crestZ, hx, hUnits, crestZ, hx, hUnits, hz, sideTint, sideTint, sideTint);
    buf.pushQuad(hx, 0, crestZ, hx, lipY, -hz, hx, hUnits, -hz, hx, hUnits, crestZ, sideTint, sideTint, sideTint);

    buf.pushQuad(-hx, 0, crestZ, -hx, 0, hz, -hx, hUnits, hz, -hx, hUnits, crestZ, sideTint, sideTint, sideTint);
    buf.pushQuad(-hx, lipY, -hz, -hx, 0, crestZ, -hx, hUnits, crestZ, -hx, hUnits, -hz, sideTint, sideTint, sideTint);
  }
}

/**
 * UCS Primitive #1: Authentic brick Curved Bow/Slope Brick (e.g. 1x2, 2x4, 4x6 curved wedge).
 * Smooth convex circular/quadratic arch from full height at +Z down to a crisp 1-plate lip at -Z.
 * Set `inverted = true` for curved hull underbellies, Stinger skirt underside, and Carrier hulls!
 */
export function appendCurvedSlope(
  buf: GeometryBuffer,
  wStuds: number,
  dStuds: number,
  hUnits: number,
  segments = 6,
  tint = 1.0,
  inverted = false,
): void {
  const hx = Math.max(0.05, wStuds * 0.5 - BRICK_SEAM);
  const hz = Math.max(0.05, dStuds * 0.5 - BRICK_SEAM);
  const lipH = Math.min(hUnits * 0.25, BRICK_PLATE_HEIGHT * 0.72);
  const sideTint = tint * 0.93;
  const topTint = Math.min(1, tint * 1.02);
  const botTint = tint * 0.85;

  // Profile along t in [0..1] where t=0 is back (+hz) at full height, t=1 is front (-hz) at lipH
  const zs: number[] = [];
  const ys: number[] = [];
  for (let i = 0; i <= segments; i++) {
    const t = i / segments;
    const z = hz - t * (hz * 2);
    // Authentic brick bow curve: horizontal tangent at back (+hz), smoothly curving down to front lip
    const arch = Math.sqrt(Math.max(0, 1 - t * t));
    const y = lipH + (hUnits - lipH) * arch;
    zs.push(z);
    ys.push(y);
  }

  if (!inverted) {
    // Bottom (-Y)
    buf.pushQuad(-hx, 0, -hz, hx, 0, -hz, hx, 0, hz, -hx, 0, hz, botTint, botTint, botTint);
    // Back (+Z)
    buf.pushQuad(-hx, 0, hz, hx, 0, hz, hx, hUnits, hz, -hx, hUnits, hz, sideTint, sideTint, sideTint);
    // Front lip (-Z)
    buf.pushQuad(hx, 0, -hz, -hx, 0, -hz, -hx, lipH, -hz, hx, lipH, -hz, sideTint, sideTint, sideTint);

    for (let i = 0; i < segments; i++) {
      const z0 = zs[i], y0 = ys[i];
      const z1 = zs[i + 1], y1 = ys[i + 1];
      const v0 = i / segments;
      const v1 = (i + 1) / segments;

      // Smooth tangent normals along the curve for authentic glossy brick curved-slope highlights
      const dz0 = i === 0 ? -1 : zs[Math.min(segments, i + 1)] - zs[Math.max(0, i - 1)];
      const dy0 = i === 0 ? 0 : ys[Math.min(segments, i + 1)] - ys[Math.max(0, i - 1)];
      const len0 = Math.hypot(dz0, dy0) || 1;
      // Normal perpendicular to (0, dy, dz) pointing outward (+Y, -Z): (0, -dz, dy)
      const ny0 = -dz0 / len0, nz0 = dy0 / len0;

      const dz1 = i + 1 === segments ? zs[segments] - zs[segments - 1] : zs[i + 2] - zs[i];
      const dy1 = i + 1 === segments ? ys[segments] - ys[segments - 1] : ys[i + 2] - ys[i];
      const len1 = Math.hypot(dz1, dy1) || 1;
      const ny1 = -dz1 / len1, nz1 = dy1 / len1;

      // Top curved surface (faces +Y / -Z)
      buf.pushTri(
        -hx, y0, z0, hx, y0, z0, hx, y1, z1,
        topTint, topTint, topTint,
        0, v0, 1, v0, 1, v1,
        0, ny0, nz0, 0, ny0, nz0, 0, ny1, nz1,
      );
      buf.pushTri(
        -hx, y0, z0, hx, y1, z1, -hx, y1, z1,
        topTint, topTint, topTint,
        0, v0, 1, v1, 0, v1,
        0, ny0, nz0, 0, ny1, nz1, 0, ny1, nz1,
      );

      // Right side wall (+X)
      buf.pushQuad(hx, 0, z0, hx, 0, z1, hx, y1, z1, hx, y0, z0, sideTint, sideTint, sideTint);
      // Left side wall (-X)
      buf.pushQuad(-hx, 0, z1, -hx, 0, z0, -hx, y0, z0, -hx, y1, z1, sideTint, sideTint, sideTint);
    }
  } else {
    // Inverted curved slope: flat top at y=hUnits, curved underside rising toward -Z!
    const invYs = ys.map((y) => hUnits - y);
    buf.pushQuad(-hx, hUnits, hz, hx, hUnits, hz, hx, hUnits, -hz, -hx, hUnits, -hz, topTint, topTint, topTint);
    buf.pushQuad(-hx, 0, hz, hx, 0, hz, hx, hUnits, hz, -hx, hUnits, hz, sideTint, sideTint, sideTint);
    buf.pushQuad(hx, hUnits - lipH, -hz, -hx, hUnits - lipH, -hz, -hx, hUnits, -hz, hx, hUnits, -hz, sideTint, sideTint, sideTint);

    for (let i = 0; i < segments; i++) {
      const z0 = zs[i], y0 = invYs[i];
      const z1 = zs[i + 1], y1 = invYs[i + 1];
      // Curved underside (faces -Y / -Z)
      buf.pushQuad(-hx, y1, z1, hx, y1, z1, hx, y0, z0, -hx, y0, z0, botTint, botTint, botTint);
      // Right side wall (+X)
      buf.pushQuad(hx, y0, z0, hx, y1, z1, hx, hUnits, z1, hx, hUnits, z0, sideTint, sideTint, sideTint);
      // Left side wall (-X)
      buf.pushQuad(-hx, y1, z1, -hx, y0, z0, -hx, hUnits, z0, -hx, hUnits, z1, sideTint, sideTint, sideTint);
    }
  }
}

/**
 * UCS Primitive #2: Multi-Axis Tapered brick Wedge Prism.
 * Tapers cleanly in BOTH width (`wBack -> wFront`) AND height (`hBack -> hFront`) along Z,
 * with optional vertical nose droop/rise (`yFrontOffset`). Ideal for Kestrel, Dart, Anvil,
 * Halberd airfoil blades, and Stinger's sloping tapered fuselage!
 */
export function appendTaperedWedge(
  buf: GeometryBuffer,
  wBack: number,
  wFront: number,
  hBack: number,
  hFront: number,
  dStuds: number,
  yFrontOffset = 0,
  tint = 1.0,
): void {
  const bx = Math.max(0.05, wBack * 0.5 - BRICK_SEAM);
  const fx = Math.max(0.04, wFront * 0.5 - BRICK_SEAM);
  const hz = Math.max(0.05, dStuds * 0.5 - BRICK_SEAM);

  const by0 = 0;
  const by1 = Math.max(0.05, hBack);
  const fy0 = yFrontOffset;
  const fy1 = yFrontOffset + Math.max(0.04, hFront);

  const topTint = Math.min(1, tint * 1.02);
  const sideTint = tint * 0.93;
  const botTint = tint * 0.85;

  // Top face (+Y): back-left, back-right, front-right, front-left
  buf.pushQuad(-bx, by1, hz, bx, by1, hz, fx, fy1, -hz, -fx, fy1, -hz, topTint, topTint, topTint);
  // Bottom face (-Y)
  buf.pushQuad(-fx, fy0, -hz, fx, fy0, -hz, bx, by0, hz, -bx, by0, hz, botTint, botTint, botTint);
  // Back (+Z)
  buf.pushQuad(-bx, by0, hz, bx, by0, hz, bx, by1, hz, -bx, by1, hz, sideTint, sideTint, sideTint);
  // Front (-Z)
  buf.pushQuad(fx, fy0, -hz, -fx, fy0, -hz, -fx, fy1, -hz, fx, fy1, -hz, sideTint, sideTint, sideTint);
  // Right (+X)
  buf.pushQuad(bx, by0, hz, fx, fy0, -hz, fx, fy1, -hz, bx, by1, hz, sideTint, sideTint, sideTint);
  // Left (-X)
  buf.pushQuad(-fx, fy0, -hz, -bx, by0, hz, -bx, by1, hz, -fx, fy1, -hz, sideTint, sideTint, sideTint);
}

/**
 * UCS Primitive #3: Recessed Ribbed brick Engine Nozzle Bell + Deeply Inset Emissive Core.
 * Builds outer ribbed cowling, dark recessed inner throat, and an emissive core tucked cleanly
 * INSIDE the nozzle bell (extending along +Z rear exhaust from z=0 back to z=+lengthUnits).
 * Eliminates floating detached engine balls mathematically!
 */
export function appendEngineNozzle(
  outerBuf: GeometryBuffer,
  innerDarkBuf: GeometryBuffer,
  coreBuf: GeometryBuffer,
  rOuter: number,
  rExit: number,
  lengthUnits: number,
  ribs = 2,
  segments = 14,
  tint = 1.0,
): void {
  const wallT = Math.max(0.10, rExit * 0.16);
  const rInnerExit = Math.max(0.08, rExit - wallT);
  const zCore = lengthUnits * 0.62; // Recessed cleanly INSIDE the bell!
  const rCore = rInnerExit * 0.88;

  // Outer nozzle shell (along +Z: build along +Y then rotate +90° around X so local +Y -> +Z!)
  const mRot = new THREE.Matrix4().makeRotationX(Math.PI * 0.5);

  const tmpOuter = new GeometryBuffer();
  appendCylinder(tmpOuter, rOuter, rExit, lengthUnits, segments, tint, false, true);
  // Add crisp exterior cooling collar ribs along the cowling
  for (let i = 0; i < ribs; i++) {
    const t = (i + 0.35) / Math.max(1, ribs);
    const yRib = t * lengthUnits * 0.72;
    const rAt = rOuter + (rExit - rOuter) * (yRib / lengthUnits);
    const ribBuf = new GeometryBuffer();
    appendCylinder(ribBuf, rAt + 0.08, rAt + 0.08, Math.min(0.28, lengthUnits * 0.12), segments, tint * 0.94, true, true);
    tmpOuter.appendTransformed(ribBuf, new THREE.Matrix4().makeTranslation(0, yRib, 0), 1.0);
  }
  outerBuf.appendTransformed(tmpOuter, mRot, 1.0);

  // Thick rear nozzle rim ring + recessed dark inner throat cone
  const tmpDark = new GeometryBuffer();
  for (let i = 0; i < segments; i++) {
    const a0 = (i / segments) * Math.PI * 2;
    const a1 = ((i + 1) / segments) * Math.PI * 2;
    const c0 = Math.cos(a0), s0 = -Math.sin(a0);
    const c1 = Math.cos(a1), s1 = -Math.sin(a1);

    // Flat exit lip annulus at z = lengthUnits (local y = lengthUnits before mRot)
    tmpDark.pushQuad(
      rInnerExit * c0, lengthUnits, rInnerExit * s0,
      rExit * c0, lengthUnits, rExit * s0,
      rExit * c1, lengthUnits, rExit * s1,
      rInnerExit * c1, lengthUnits, rInnerExit * s1,
      0.85, 0.85, 0.85,
    );
    // Inward-facing dark recessed throat wall from exit lip down to recessed core depth
    tmpDark.pushQuad(
      rInnerExit * c1, lengthUnits, rInnerExit * s1,
      rCore * c1, zCore, rCore * s1,
      rCore * c0, zCore, rCore * s0,
      rInnerExit * c0, lengthUnits, rInnerExit * s0,
      0.55, 0.55, 0.55,
    );
  }
  innerDarkBuf.appendTransformed(tmpDark, mRot, 1.0);

  // Recessed glowing emissive inner thruster cone tucked safely inside the nozzle throat!
  const tmpCore = new GeometryBuffer();
  const zTip = Math.min(lengthUnits * 0.86, zCore + lengthUnits * 0.20);
  for (let i = 0; i < segments; i++) {
    const a0 = (i / segments) * Math.PI * 2;
    const a1 = ((i + 1) / segments) * Math.PI * 2;
    const c0 = Math.cos(a0), s0 = -Math.sin(a0);
    const c1 = Math.cos(a1), s1 = -Math.sin(a1);

    tmpCore.pushTri(
      0, zTip, 0,
      rCore * c0, zCore, rCore * s0,
      rCore * c1, zCore, rCore * s1,
      1.0, 1.0, 1.0,
      0.5, 0.5, 0.5 + 0.5 * c0, 0.5 + 0.5 * s0, 0.5 + 0.5 * c1, 0.5 + 0.5 * s1,
    );
  }
  coreBuf.appendTransformed(tmpCore, mRot, 1.0);
}

/**
 * UCS Primitive #3b: Deeply Recessed Cylindrical brick Turbine Air Intake (facing -Z forward!).
 * Builds a tapered outer intake lip collar, a real hollow deeply recessed shadowed turbine bore,
 * an internal compressor hub cone, and radial 3D compressor fan vane reliefs (ZERO flat front discs!).
 */
export function appendTurbineIntake(
  outerBuf: GeometryBuffer,
  boreDarkBuf: GeometryBuffer,
  vaneBuf: GeometryBuffer,
  rRear: number,
  rFront: number,
  lengthUnits: number,
  vaneCount = 6,
  segments = 16,
  tint = 1.0,
): void {
  const wallT = Math.max(0.11, rFront * 0.16);
  const rInnerFront = Math.max(0.10, rFront - wallT);
  const rInnerBack = rInnerFront * 0.84;
  const yBoreBack = lengthUnits * 0.20;

  // Map local +Y (0..lengthUnits) to forward -Z (0..-lengthUnits) via -90° X rotation
  const mRot = new THREE.Matrix4().makeRotationX(-Math.PI * 0.5);

  // 1. Tapered outer intake housing + chamfered front lip collar (open front!)
  const tmpOuter = new GeometryBuffer();
  appendCylinder(tmpOuter, rRear, rFront, lengthUnits, segments, tint, false, true);
  // Subtle front bevel collar ring around intake mouth
  const lipRing = new GeometryBuffer();
  appendCylinder(lipRing, rFront + 0.05, rFront * 0.98, Math.min(0.28, lengthUnits * 0.16), segments, tint * 0.95, false, false);
  tmpOuter.appendTransformed(lipRing, new THREE.Matrix4().makeTranslation(0, lengthUnits * 0.84, 0), 1.0);
  outerBuf.appendTransformed(tmpOuter, mRot, 1.0);

  // 2. Front lip annulus + deeply recessed dark cylindrical bore wall + dark inner backplate
  const tmpDark = new GeometryBuffer();
  for (let i = 0; i < segments; i++) {
    const a0 = (i / segments) * Math.PI * 2;
    const a1 = ((i + 1) / segments) * Math.PI * 2;
    const c0 = Math.cos(a0), s0 = -Math.sin(a0);
    const c1 = Math.cos(a1), s1 = -Math.sin(a1);

    // Front lip annulus facing +Y (-> -Z forward after mRot)
    tmpDark.pushQuad(
      rInnerFront * c0, lengthUnits, rInnerFront * s0,
      rFront * c0, lengthUnits, rFront * s0,
      rFront * c1, lengthUnits, rFront * s1,
      rInnerFront * c1, lengthUnits, rInnerFront * s1,
      0.78, 0.78, 0.78,
    );
    // Inward-facing recessed dark cylindrical bore wall (deep shadow gradient 0.55 -> 0.22!)
    tmpDark.pushGradQuad(
      rInnerFront * c1, lengthUnits, rInnerFront * s1,
      rInnerBack * c1, yBoreBack, rInnerBack * s1,
      rInnerBack * c0, yBoreBack, rInnerBack * s0,
      rInnerFront * c0, lengthUnits, rInnerFront * s0,
      0.55, 0.22, 0.22, 0.55,
    );
    // Deep recessed dark backplate disc closing the rear of the hollow turbine bore
    tmpDark.pushTri(
      0, yBoreBack, 0,
      rInnerBack * c0, yBoreBack, rInnerBack * s0,
      rInnerBack * c1, yBoreBack, rInnerBack * s1,
      0.24, 0.24, 0.24,
    );
  }
  boreDarkBuf.appendTransformed(tmpDark, mRot, 1.0);

  // 3. Recessed central compressor spinner cone + radial 3D compressor fan vane reliefs!
  const tmpVanes = new GeometryBuffer();
  const hubBuf = new GeometryBuffer();
  const hubH = lengthUnits * 0.56;
  appendCylinder(hubBuf, rInnerBack * 0.32, rInnerBack * 0.08, hubH, Math.min(10, segments), 0.84, true, false);
  tmpVanes.appendTransformed(hubBuf, new THREE.Matrix4().makeTranslation(0, yBoreBack, 0), 1.0);

  if (vaneCount > 0) {
    const bladeLen = rInnerBack * 0.72;
    const bladeThick = Math.max(0.06, rInnerBack * 0.09);
    const bladeDepth = lengthUnits * 0.30;
    for (let v = 0; v < vaneCount; v++) {
      const a = (v / vaneCount) * Math.PI * 2;
      const bladeBuf = new GeometryBuffer();
      appendBrickBox(bladeBuf, bladeLen, bladeThick, bladeDepth, 0.74, false, 0.0);
      const bm = new THREE.Matrix4()
        .makeTranslation(0, yBoreBack + lengthUnits * 0.08, 0)
        .multiply(new THREE.Matrix4().makeRotationY(a))
        .multiply(new THREE.Matrix4().makeTranslation(rInnerBack * 0.56, 0, 0));
      tmpVanes.appendTransformed(bladeBuf, bm, 1.0);
    }
  }
  vaneBuf.appendTransformed(tmpVanes, mRot, 1.0);
}

/**
 * UCS Primitive #4: Authentic 3D Framed Multi-Pane brick Fighter Cockpit Canopy.
 * Generates faceted tinted glass planes wrapped by crisp 3D opaque brick structural mullions
 * (front A-pillars, rear B-pillars, upper roof rail, bottom sill, and optional cross-bar)
 * facing forward toward -Z!
 */
export function appendFramedCanopy(
  glassBuf: GeometryBuffer,
  frameBuf: GeometryBuffer,
  wBack: number,
  wFront: number,
  hBack: number,
  hFront: number,
  dStuds: number,
  frameThick = 0.24,
  tint = 1.0,
): void {
  const bx = Math.max(0.3, wBack * 0.5);
  const fx = Math.max(0.25, wFront * 0.5);
  const hz = Math.max(0.4, dStuds * 0.5);
  // Roof apex sits slightly forward of the back wall for classic Space Battle bubble/faceted silhouette
  const roofZBack = hz * 0.72;
  const roofZFront = -hz * 0.12;
  const rxBack = bx * 0.68;
  const rxFront = fx * 0.74;

  // --- Glass Panes (slightly inset 0.04 from outer mullion frame) ---
  const inset = 0.04;
  // Front sloped windshield pane
  glassBuf.pushQuad(
    -(rxFront - inset), hBack, roofZFront,
    (rxFront - inset), hBack, roofZFront,
    (fx - inset), hFront, -hz + inset,
    -(fx - inset), hFront, -hz + inset,
    tint, tint, tint,
    0, 0, 1, 0, 1, 1, 0, 1,
  );
  // Top roof glass pane
  glassBuf.pushQuad(
    -(rxBack - inset), hBack, roofZBack,
    (rxBack - inset), hBack, roofZBack,
    (rxFront - inset), hBack, roofZFront,
    -(rxFront - inset), hBack, roofZFront,
    tint, tint, tint,
    0, 0, 1, 0, 1, 1, 0, 1,
  );
  // Right angled side glass pane (+X)
  glassBuf.pushQuad(
    bx - inset, 0, hz - inset,
    fx - inset, hFront, -hz + inset,
    rxFront - inset, hBack, roofZFront,
    rxBack - inset, hBack, roofZBack,
    tint * 0.96, tint * 0.96, tint * 0.96,
    0, 0, 1, 0, 1, 1, 0, 1,
  );
  // Left angled side glass pane (-X)
  glassBuf.pushQuad(
    -(fx - inset), hFront, -hz + inset,
    -(bx - inset), 0, hz - inset,
    -(rxBack - inset), hBack, roofZBack,
    -(rxFront - inset), hBack, roofZFront,
    tint * 0.96, tint * 0.96, tint * 0.96,
    0, 0, 1, 0, 1, 1, 0, 1,
  );
  // Rear sloped bulkhead (opaque frame color)
  frameBuf.pushQuad(
    -bx, 0, hz, bx, 0, hz, rxBack, hBack, roofZBack, -rxBack, hBack, roofZBack,
    tint * 0.94, tint * 0.94, tint * 0.94,
  );
  // Solid bottom floor plate so canopy seals cleanly to the hull
  frameBuf.pushQuad(
    -fx, 0, -hz, fx, 0, -hz, bx, 0, hz, -bx, 0, hz,
    tint * 0.85, tint * 0.85, tint * 0.85,
  );

  // --- Helper to add a crisp 3D opaque brick strut between two 3D points ---
  const addStrut = (
    ax: number, ay: number, az: number,
    bxp: number, byp: number, bzp: number,
    r = frameThick * 0.5,
  ) => {
    const dx = bxp - ax, dy = byp - ay, dz = bzp - az;
    const len = Math.hypot(dx, dy, dz);
    if (len < 0.02) return;
    const dir = new THREE.Vector3(dx, dy, dz).divideScalar(len);
    const quat = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir);
    const mid = new THREE.Vector3((ax + bxp) * 0.5, (ay + byp) * 0.5, (az + bzp) * 0.5);
    const m = new THREE.Matrix4().compose(mid, quat, new THREE.Vector3(1, 1, 1));
    const sBuf = new GeometryBuffer();
    appendBrickBox(sBuf, r * 2, r * 2, len + r * 0.8, tint, false, 0);
    sBuf.positions.forEach((_, idx) => {
      if (idx % 3 === 1) sBuf.positions[idx] -= (len + r * 0.8) * 0.5;
    });
    frameBuf.appendTransformed(sBuf, m, 1.0);
  };

  // Front A-pillars (left & right)
  addStrut(-fx, hFront, -hz, -rxFront, hBack, roofZFront);
  addStrut(fx, hFront, -hz, rxFront, hBack, roofZFront);
  // Roof front brow & rear arch
  addStrut(-rxFront, hBack, roofZFront, rxFront, hBack, roofZFront);
  addStrut(-rxBack, hBack, roofZBack, rxBack, hBack, roofZBack);
  // Roof longitudinal rails
  addStrut(-rxFront, hBack, roofZFront, -rxBack, hBack, roofZBack);
  addStrut(rxFront, hBack, roofZFront, rxBack, hBack, roofZBack);
  // Rear B-pillars
  addStrut(-bx, 0, hz, -rxBack, hBack, roofZBack);
  addStrut(bx, 0, hz, rxBack, hBack, roofZBack);
  // Bottom perimeter sill rails
  addStrut(-fx, hFront, -hz, fx, hFront, -hz);
  addStrut(-bx, 0, hz, -fx, hFront, -hz);
  addStrut(bx, 0, hz, fx, hFront, -hz);
}

/**
 * Append a triangular/trapezoidal brick wedge plate tapering toward -Z.
 */
export function appendWedgePlate(
  buf: GeometryBuffer,
  wStuds: number,
  dStuds: number,
  hUnits: number,
  side: 'L' | 'R' | 'SYM',
  cutW = 1.0,
  tint = 1.0,
): void {
  const hx = Math.max(0.05, wStuds * 0.5 - BRICK_SEAM);
  const hz = Math.max(0.05, dStuds * 0.5 - BRICK_SEAM);
  const cw = Math.min(wStuds, Math.max(0.15, cutW));

  let fxL = -hx;
  let fxR = hx;
  if (side === 'L') {
    fxL = hx - cw;
  } else if (side === 'R') {
    fxR = -hx + cw;
  } else {
    const halfCut = Math.max(0.06, cw * 0.5 - BRICK_SEAM);
    fxL = -halfCut;
    fxR = halfCut;
  }

  appendPolygonPrism(
    buf,
    [
      [-hx, hz],
      [hx, hz],
      [fxR, -hz],
      [fxL, -hz],
    ],
    hUnits,
    tint,
  );
}

/**
 * Extrude any convex 2D polygon in XZ from `y=0` to `y=hUnits`.
 */
export function appendPolygonPrism(
  buf: GeometryBuffer,
  ptsXZ: ReadonlyArray<readonly [number, number]>,
  hUnits: number,
  tint = 1.0,
): void {
  const n = ptsXZ.length;
  if (n < 3) return;

  let area2 = 0;
  for (let i = 0; i < n; i++) {
    const [x0, z0] = ptsXZ[i];
    const [x1, z1] = ptsXZ[(i + 1) % n];
    area2 += x0 * (-z1) - x1 * (-z0);
  }
  const pts = area2 >= 0 ? ptsXZ : [...ptsXZ].reverse();

  let cx = 0;
  let cz = 0;
  let minX = Infinity;
  let maxX = -Infinity;
  let minZ = Infinity;
  let maxZ = -Infinity;
  for (const [x, z] of pts) {
    cx += x;
    cz += z;
    if (x < minX) minX = x;
    if (x > maxX) maxX = x;
    if (z < minZ) minZ = z;
    if (z > maxZ) maxZ = z;
  }
  cx /= n;
  cz /= n;
  const spanX = Math.max(0.01, maxX - minX);
  const spanZ = Math.max(0.01, maxZ - minZ);

  const topTint = Math.min(1, tint * 1.02);
  const botTint = tint * 0.94;
  const sideBotAO = tint * 0.80;
  const sideTopAO = tint * 0.96;

  for (let i = 0; i < n; i++) {
    const [x0, z0] = pts[i];
    const [x1, z1] = pts[(i + 1) % n];

    buf.pushTri(
      cx, hUnits, cz,
      x0, hUnits, z0,
      x1, hUnits, z1,
      topTint, topTint, topTint,
      (cx - minX) / spanX, (cz - minZ) / spanZ,
      (x0 - minX) / spanX, (z0 - minZ) / spanZ,
      (x1 - minX) / spanX, (z1 - minZ) / spanZ,
      0, 1, 0, 0, 1, 0, 0, 1, 0,
    );
    // Clean matching UVs on bottom face too so double-sided Shrike solar panels texture crisply on BOTH sides!
    buf.pushTri(
      cx, 0, cz,
      x1, 0, z1,
      x0, 0, z0,
      botTint, botTint, botTint,
      (cx - minX) / spanX, (cz - minZ) / spanZ,
      (x1 - minX) / spanX, (z1 - minZ) / spanZ,
      (x0 - minX) / spanX, (z0 - minZ) / spanZ,
      0, -1, 0, 0, -1, 0, 0, -1, 0,
    );
    buf.pushGradQuad(
      x0, 0, z0,
      x1, 0, z1,
      x1, hUnits, z1,
      x0, hUnits, z0,
      sideBotAO,
      sideTopAO,
    );
  }
}

/**
 * Append a cylinder or tapered cone (y in [0, hUnits], centered on X/Z).
 */
export function appendCylinder(
  buf: GeometryBuffer,
  rBottom: number,
  rTop: number,
  hUnits: number,
  segments = 16,
  tint = 1.0,
  capTop = true,
  capBottom = true,
): void {
  const sideTint = tint * 0.96;
  const topTint = Math.min(1, tint * 1.02);
  const botTint = tint * 0.86;
  const dr = rBottom - rTop;
  const slopeLen = Math.hypot(hUnits, dr) || 1;
  const ny = dr / slopeLen;
  const nr = hUnits / slopeLen;

  for (let i = 0; i < segments; i++) {
    const a0 = (i / segments) * Math.PI * 2;
    const a1 = ((i + 1) / segments) * Math.PI * 2;
    const c0 = Math.cos(a0);
    const s0 = -Math.sin(a0);
    const c1 = Math.cos(a1);
    const s1 = -Math.sin(a1);

    const bx0 = rBottom * c0, bz0 = rBottom * s0;
    const bx1 = rBottom * c1, bz1 = rBottom * s1;
    const tx0 = rTop * c0, tz0 = rTop * s0;
    const tx1 = rTop * c1, tz1 = rTop * s1;

    const u0 = i / segments;
    const u1 = (i + 1) / segments;

    buf.pushTri(
      bx0, 0, bz0, bx1, 0, bz1, tx1, hUnits, tz1,
      sideTint, sideTint, sideTint,
      u0, 0, u1, 0, u1, 1,
      c0 * nr, ny, s0 * nr, c1 * nr, ny, s1 * nr, c1 * nr, ny, s1 * nr,
    );
    if (rTop > 0.001) {
      buf.pushTri(
        bx0, 0, bz0, tx1, hUnits, tz1, tx0, hUnits, tz0,
        sideTint, sideTint, sideTint,
        u0, 0, u1, 1, u0, 1,
        c0 * nr, ny, s0 * nr, c1 * nr, ny, s1 * nr, c0 * nr, ny, s0 * nr,
      );
    }

    if (capTop && rTop > 0.001) {
      buf.pushTri(
        0, hUnits, 0, tx0, hUnits, tz0, tx1, hUnits, tz1,
        topTint, topTint, topTint,
        0.5, 0.5, 0.5 + 0.48 * c0, 0.5 + 0.48 * s0, 0.5 + 0.48 * c1, 0.5 + 0.48 * s1,
        0, 1, 0, 0, 1, 0, 0, 1, 0,
      );
    }
    if (capBottom && rBottom > 0.001) {
      buf.pushTri(
        0, 0, 0, bx1, 0, bz1, bx0, 0, bz0,
        botTint, botTint, botTint,
        0.5, 0.5, 0.5 + 0.48 * c1, 0.5 + 0.48 * s1, 0.5 + 0.48 * c0, 0.5 + 0.48 * s0,
        0, -1, 0, 0, -1, 0, 0, -1, 0,
      );
    }
  }
}

/**
 * Append a hemisphere/dome (y in [0, height], base radius `radius`).
 */
export function appendDome(
  buf: GeometryBuffer,
  radius: number,
  height: number,
  radialSegments = 16,
  rings = 6,
  tint = 1.0,
  fullSphere = false,
): void {
  const startPhi = fullSphere ? -Math.PI * 0.5 : 0;
  const endPhi = Math.PI * 0.5;
  const totalRings = fullSphere ? rings * 2 : rings;

  for (let r = 0; r < totalRings; r++) {
    const phi0 = startPhi + (r / totalRings) * (endPhi - startPhi);
    const phi1 = startPhi + ((r + 1) / totalRings) * (endPhi - startPhi);
    const y0 = Math.sin(phi0) * height;
    const y1 = Math.sin(phi1) * height;
    const rad0 = Math.cos(phi0) * radius;
    const rad1 = Math.cos(phi1) * radius;
    const v0 = 1 - r / totalRings;
    const v1 = 1 - (r + 1) / totalRings;

    for (let i = 0; i < radialSegments; i++) {
      const a0 = (i / radialSegments) * Math.PI * 2;
      const a1 = ((i + 1) / radialSegments) * Math.PI * 2;
      const c0 = Math.cos(a0), s0 = -Math.sin(a0);
      const c1 = Math.cos(a1), s1 = -Math.sin(a1);
      const u0 = i / radialSegments;
      const u1 = (i + 1) / radialSegments;

      const p00x = rad0 * c0, p00z = rad0 * s0;
      const p10x = rad0 * c1, p10z = rad0 * s1;
      const p11x = rad1 * c1, p11z = rad1 * s1;
      const p01x = rad1 * c0, p01z = rad1 * s0;

      const n00x = Math.cos(phi0) * c0, n00y = Math.sin(phi0), n00z = Math.cos(phi0) * s0;
      const n10x = Math.cos(phi0) * c1, n10y = Math.sin(phi0), n10z = Math.cos(phi0) * s1;
      const n11x = Math.cos(phi1) * c1, n11y = Math.sin(phi1), n11z = Math.cos(phi1) * s1;
      const n01x = Math.cos(phi1) * c0, n01y = Math.sin(phi1), n01z = Math.cos(phi1) * s0;

      if (rad0 > 0.0005) {
        buf.pushTri(
          p00x, y0, p00z, p10x, y0, p10z, p11x, y1, p11z,
          tint, tint, tint,
          u0, v0, u1, v0, u1, v1,
          n00x, n00y, n00z, n10x, n10y, n10z, n11x, n11y, n11z,
        );
      }
      if (rad1 > 0.0005) {
        buf.pushTri(
          p00x, y0, p00z, p11x, y1, p11z, p01x, y1, p01z,
          tint, tint, tint,
          u0, v0, u1, v1, u0, v1,
          n00x, n00y, n00z, n11x, n11y, n11z, n01x, n01y, n01z,
        );
      }
    }
  }
}

/**
 * Append a shallow parabolic brick radar dish (outer radius `radius`, depth `depth`, concave facing +Y).
 */
export function appendDish(
  buf: GeometryBuffer,
  radius: number,
  depth: number,
  segments = 16,
  tint = 1.0,
): void {
  const rMid = radius * 0.55;
  const rHub = radius * 0.22;
  const yMid = depth * 0.38;
  const yRim = depth;
  const wallT = Math.max(0.08, depth * 0.22);

  for (let i = 0; i < segments; i++) {
    const a0 = (i / segments) * Math.PI * 2;
    const a1 = ((i + 1) / segments) * Math.PI * 2;
    const c0 = Math.cos(a0), s0 = -Math.sin(a0);
    const c1 = Math.cos(a1), s1 = -Math.sin(a1);

    buf.pushTri(
      0, wallT, 0,
      rHub * c0, wallT, rHub * s0,
      rHub * c1, wallT, rHub * s1,
      tint * 0.96, tint * 0.96, tint * 0.96,
    );
    buf.pushQuad(
      rHub * c0, wallT, rHub * s0,
      rMid * c0, yMid, rMid * s0,
      rMid * c1, yMid, rMid * s1,
      rHub * c1, wallT, rHub * s1,
      tint, tint, tint,
    );
    buf.pushQuad(
      rMid * c0, yMid, rMid * s0,
      radius * c0, yRim, radius * s0,
      radius * c1, yRim, radius * s1,
      rMid * c1, yMid, rMid * s1,
      tint * 1.02, tint * 1.02, tint * 1.02,
    );

    buf.pushTri(
      0, 0, 0,
      rMid * c1, Math.max(0, yMid - wallT), rMid * s1,
      rMid * c0, Math.max(0, yMid - wallT), rMid * s0,
      tint * 0.88, tint * 0.88, tint * 0.88,
    );
    buf.pushQuad(
      rMid * c1, Math.max(0, yMid - wallT), rMid * s1,
      radius * c1, Math.max(0, yRim - wallT), radius * s1,
      radius * c0, Math.max(0, yRim - wallT), radius * s0,
      rMid * c0, Math.max(0, yMid - wallT), rMid * s0,
      tint * 0.90, tint * 0.90, tint * 0.90,
    );

    buf.pushQuad(
      radius * c0, Math.max(0, yRim - wallT), radius * s0,
      radius * c1, Math.max(0, yRim - wallT), radius * s1,
      radius * c1, yRim, radius * s1,
      radius * c0, yRim, radius * s0,
      tint * 0.96, tint * 0.96, tint * 0.96,
    );
  }
}

// ---------------------------------------------------------------------------
// Standalone Lightweight Brick Geometries for Explosion Particle Pools
// ---------------------------------------------------------------------------

export type ExplosionBrickKind =
  | '1x1'
  | '1x2'
  | '2x2'
  | 'plate_1x2'
  | 'stud_1x1'
  | 'cone_1x1';

const explosionGeomCache = new Map<ExplosionBrickKind, THREE.BufferGeometry>();

/**
 * Build (and cache) a lightweight, unmistakable 3D studded brick geometry
 * centered at `(0, 0, 0)` for `BrickExplosionSystem`'s instanced debris particles.
 */
export function buildBrickGeometry(kind: ExplosionBrickKind = '1x2'): THREE.BufferGeometry {
  const cached = explosionGeomCache.get(kind);
  if (cached) return cached;

  const buf = new GeometryBuffer();

  if (kind === 'stud_1x1') {
    appendCylinder(buf, 0.48, 0.48, BRICK_PLATE_HEIGHT, 10, 1.0, true, true);
    appendStud(buf, 0, BRICK_PLATE_HEIGHT, 0, 8, 1.0);
  } else if (kind === 'cone_1x1') {
    appendCylinder(buf, 0.46, 0.16, 1.15, 10, 1.0, true, true);
    appendStud(buf, 0, 1.15, 0, 8, 1.0, 0.22, 0.16, 0.03);
  } else {
    const w = kind === '2x2' || kind === '1x2' || kind === 'plate_1x2' ? 2 : 1;
    const d = kind === '2x2' ? 2 : 1;
    const h = kind === 'plate_1x2' ? BRICK_PLATE_HEIGHT : BRICK_PLATE_HEIGHT * 3;
    appendBrickBox(buf, w, d, h, 1.0, false);
    for (let ix = 0; ix < w; ix++) {
      for (let iz = 0; iz < d; iz++) {
        const cx = ix - (w - 1) * 0.5;
        const cz = iz - (d - 1) * 0.5;
        appendStud(buf, cx, h, cz, 7, 1.0);
      }
    }
  }

  const geom = buf.toBufferGeometry(false);
  geom.center();
  explosionGeomCache.set(kind, geom);
  return geom;
}
