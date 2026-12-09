/**
 * The Citadel: the Obsidian Armada superstation and the trailer's finale set.
 *
 * Two square stepped pyramids (ziggurats) stand base to base along Y, split by an open gap, the
 * seam. Seen from afar the station is a colossal brick diamond. Four lanes run from each edge
 * midpoint to the reactor core through a colonnade of pylons; the core burns inside a ribbed cage
 * and a translucent shield, in a stepped chamber cut into both pyramid bases.
 *
 * Everything is brick-built from instanced bricks, plates, tiles, slopes, studs, round bricks and
 * glowing tiles, so the whole station costs a few dozen draw calls. Station surfaces use one shared
 * shader patch: inside the seam the sun and sky are occluded (fading in from the open edges) and
 * the reactor core lights the canyon with hot orange light.
 *
 * Station-local coordinates: Y up, the core at the origin. Every number below is for
 * radius = 420 and is scaled by radius / 420.
 */
import * as THREE from 'three';
import type { CitadelHandle, CitadelShape, SubsystemHandle } from '../../types';
import { GeometryBuffer, appendCylinder, appendDish, appendDome, appendSlope } from '../../bricks/StudGeometry';
import { getBrickHex } from '../../bricks/BrickPalette';

// ---------------------------------------------------------------------------------------------
// Dimensions (radius 420)
// ---------------------------------------------------------------------------------------------
const SEAM_H = 26;
const STEP_HW = [300, 262, 224, 186, 148, 112, 78, 48];
const STEP_Y = [26, 84, 128, 172, 215, 257, 297, 334, 368];
const CROWN = [
  { y0: 368, y1: 382, hw: 34 },
  { y0: 382, y1: 396, hw: 26 },
];
const APEX = 420;
const LANE_HW = 34;
const PYLON_OFF = 52;
const PYLON_HW = 12;
const PYLON_D = [90, 150, 210, 270];
const MEGA_XZ = 170;
const MEGA_HW = 34;
const CORE_R = 22;
const SHIELD_R = 46;
const CAGE_R = 30;
const CHAMBER_HW = 62;
const RAIL_U0 = 38;
const RAIL_U1 = 42;
const STUD_D = 1.2;
const STUD_H = 0.42;

// ---------------------------------------------------------------------------------------------
// Colours (linear, as the game's brick materials render them)
// ---------------------------------------------------------------------------------------------
const C = {
  BLACK: new THREE.Color('#1B1D22'),
  DBG: new THREE.Color('#6C6E68'),
  LBG: new THREE.Color('#A0A5A9'),
  DGRAY: new THREE.Color('#54595C'),
  RED: new THREE.Color('#8B1D1B'),
  GUN: new THREE.Color('#3E4042'),
  SILVER: new THREE.Color('#8D9196'),
  // Tints for glowing parts (they multiply the material's emissive colour).
  E_ORANGE: new THREE.Color(1, 1, 1),
  E_RED: new THREE.Color(1.0, 0.42, 0.36),
  E_GOLD: new THREE.Color(1.0, 1.8, 3.2),
};

const Q_DOWN = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), Math.PI);
const Q_YPI = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), Math.PI);
const Q_YP90 = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), Math.PI / 2);
const Q_YM90 = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), -Math.PI / 2);
const Q_XP90 = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), Math.PI / 2);
const Q_ZM90 = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), -Math.PI / 2);
/** Rotation that turns a +Z-facing part toward each face of a column: +w, +u, -w, -u. */
const FACE_ROT: Array<THREE.Quaternion | null> = [null, Q_YP90, Q_YPI, Q_YM90];

function makeRng(seed: number): () => number {
  let s = seed >>> 0;
  return () => {
    s = (s + 0x6d2b79f5) >>> 0;
    let t = s;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function clamp(v: number, lo: number, hi: number): number {
  return v < lo ? lo : v > hi ? hi : v;
}

/** Split [a, b] into equal segments of about `len`. */
function segs(a: number, b: number, len: number): Array<[number, number]> {
  const n = Math.max(1, Math.round((b - a) / len));
  const L = (b - a) / n;
  const out: Array<[number, number]> = [];
  for (let i = 0; i < n; i++) out.push([a + i * L, a + (i + 1) * L]);
  return out;
}

/** [a, b] minus the open interval (-c, c). */
function cutCentre(a: number, b: number, c: number): Array<[number, number]> {
  if (c <= 0) return [[a, b]];
  const out: Array<[number, number]> = [];
  if (Math.min(b, -c) - a > 2) out.push([a, Math.min(b, -c)]);
  if (b - Math.max(a, c) > 2) out.push([Math.max(a, c), b]);
  return out;
}

// ---------------------------------------------------------------------------------------------
// Unit prototypes (x, z in [-0.5, 0.5], y in [0, 1]) with baked contact-shadow vertex AO
// ---------------------------------------------------------------------------------------------
function boxProto(closed: boolean, bevel = 0): THREE.BufferGeometry {
  const b = new GeometryBuffer();
  const h = 0.5;
  const ys = 1 - bevel;
  const t = h - bevel;
  const lo = 0.6;
  const hi = 0.97;
  if (closed) b.pushQuad(-h, 0, -h, h, 0, -h, h, 0, h, -h, 0, h, 0.55, 0.55, 0.55);
  b.pushGradQuad(-h, 0, h, h, 0, h, h, ys, h, -h, ys, h, lo, hi);
  b.pushGradQuad(h, 0, -h, -h, 0, -h, -h, ys, -h, h, ys, -h, lo, hi);
  b.pushGradQuad(h, 0, h, h, 0, -h, h, ys, -h, h, ys, h, lo, hi);
  b.pushGradQuad(-h, 0, -h, -h, 0, h, -h, ys, h, -h, ys, -h, lo, hi);
  b.pushQuad(-t, 1, t, t, 1, t, t, 1, -t, -t, 1, -t, 1, 1, 1);
  if (bevel > 0) {
    b.pushQuad(-h, ys, h, h, ys, h, t, 1, t, -t, 1, t, 1, 1, 1);
    b.pushQuad(h, ys, -h, -h, ys, -h, -t, 1, -t, t, 1, -t, 1, 1, 1);
    b.pushQuad(h, ys, h, h, ys, -h, t, 1, -t, t, 1, t, 1, 1, 1);
    b.pushQuad(-h, ys, -h, -h, ys, h, -t, 1, t, -t, 1, -t, 1, 1, 1);
  }
  return b.toBufferGeometry(true);
}

function studProto(seg: number): THREE.BufferGeometry {
  const b = new GeometryBuffer();
  const r = 0.5;
  const lo = 0.55;
  const hi = 1.0;
  const ring: Array<[number, number]> = [];
  for (let i = 0; i < seg; i++) {
    const a = (i / seg) * Math.PI * 2;
    ring.push([Math.cos(a), -Math.sin(a)]);
  }
  for (let i = 0; i < seg; i++) {
    const [c0, s0] = ring[i];
    const [c1, s1] = ring[(i + 1) % seg];
    const x0 = r * c0, z0 = r * s0, x1 = r * c1, z1 = r * s1;
    b.positions.push(x0, -0.05, z0, x1, -0.05, z1, x1, 1, z1, x0, -0.05, z0, x1, 1, z1, x0, 1, z0);
    b.normals.push(c0, 0, s0, c1, 0, s1, c1, 0, s1, c0, 0, s0, c1, 0, s1, c0, 0, s0);
    b.uvs.push(0, 0, 1, 0, 1, 1, 0, 0, 1, 1, 0, 1);
    b.colors.push(lo, lo, lo, lo, lo, lo, hi, hi, hi, lo, lo, lo, hi, hi, hi, hi, hi, hi);
  }
  for (let i = 1; i < seg - 1; i++) {
    const [c0, s0] = ring[0];
    const [c1, s1] = ring[i];
    const [c2, s2] = ring[i + 1];
    b.pushTri(r * c0, 1, r * s0, r * c1, 1, r * s1, r * c2, 1, r * s2, 1, 1, 1, 0, 0, 1, 0, 1, 1, 0, 1, 0, 0, 1, 0, 0, 1, 0);
  }
  return b.toBufferGeometry(true);
}

function cylProto(seg: number): THREE.BufferGeometry {
  const b = new GeometryBuffer();
  appendCylinder(b, 0.5, 0.5, 1, seg, 1, true, false);
  return b.toBufferGeometry(true);
}

function slopeProto(): THREE.BufferGeometry {
  const b = new GeometryBuffer();
  appendSlope(b, 1, 1, 1, false, 1, 0.22);
  return b.toBufferGeometry(true);
}

function domeProto(): THREE.BufferGeometry {
  const b = new GeometryBuffer();
  appendDome(b, 0.5, 1, 8, 2, 1, false);
  return b.toBufferGeometry(true);
}

function quadProto(): THREE.BufferGeometry {
  const b = new GeometryBuffer();
  b.pushQuad(-0.5, 0, 0, 0.5, 0, 0, 0.5, 1, 0, -0.5, 1, 0, 1, 1, 1);
  return b.toBufferGeometry(true);
}

// ---------------------------------------------------------------------------------------------
// Materials and shader patches
// ---------------------------------------------------------------------------------------------
interface SharedUniforms {
  uTime: { value: number };
  uCK: { value: number };
  uCoreColor: { value: THREE.Color };
  uCoreI: { value: number };
  uCoreR: { value: number };
}

const STATION_DECL = /* glsl */ `
varying vec3 vStationPos;
varying vec3 vCoreView;
uniform float uTime;
uniform float uCK;
uniform vec3 uCoreColor;
uniform float uCoreI;
uniform float uCoreR;
`;

const STATION_VERT = /* glsl */ `
#include <project_vertex>
{
  vec4 cSP = vec4( transformed, 1.0 );
  #ifdef USE_INSTANCING
    cSP = instanceMatrix * cSP;
  #endif
  vStationPos = cSP.xyz;
  vCoreView = ( modelViewMatrix * vec4( 0.0, 0.0, 0.0, 1.0 ) ).xyz;
}
`;

/** Seam occlusion + reactor-core light, applied after all scene lights have accumulated. */
const STATION_LIGHT = /* glsl */ `
{
  float cAy = abs( vStationPos.y );
  float cM = max( abs( vStationPos.x ), abs( vStationPos.z ) );
  float cSeam = ( 1.0 - step( 26.75 * uCK, cAy ) ) * ( 1.0 - step( 303.0 * uCK, cM ) );
  float cCh = ( 1.0 - step( 66.0 * uCK, cM ) ) * ( 1.0 - step( 62.0 * uCK, cAy ) );
  float cMask = max( cSeam, cCh );
  float cEdge = 300.0 * uCK - cM;
  float cSun = mix( 1.0, 0.06, smoothstep( 0.0, 76.0 * uCK, cEdge ) );
  float cOcc = mix( 1.0, cSun, cMask );
  float cAmb = mix( 1.0, max( cSun, 0.13 ), cMask );
  reflectedLight.directDiffuse *= cOcc;
  reflectedLight.directSpecular *= cOcc;
  reflectedLight.indirectDiffuse *= cAmb;
  reflectedLight.indirectSpecular *= cAmb;
  vec3 cLv = vCoreView + vViewPosition;
  float cD = length( cLv );
  vec3 cL = cLv / max( cD, 1e-3 );
  float cNdl = max( dot( normal, cL ), 0.0 );
  float cAtt = uCoreI / ( 1.0 + ( cD * cD ) / ( uCoreR * uCoreR ) ) * cMask;
  vec3 cRad = uCoreColor * cAtt;
  reflectedLight.directDiffuse += cRad * cNdl * material.diffuseColor;
  vec3 cH = normalize( cL + geometryViewDir );
  // Sheen: a broad, Fresnel-boosted highlight so the lane floor and ceiling mirror the core.
  float cSp = pow( max( dot( normal, cH ), 0.0 ), 12.0 );
  float cFr = pow( 1.0 - max( dot( normal, geometryViewDir ), 0.0 ), 4.0 );
  reflectedLight.directSpecular += cRad * cSp * smoothstep( 0.0, 0.06, cNdl ) * ( material.specularColor * 3.0 * cNdl + 0.04 + 0.55 * cFr );
}
#include <aomap_fragment>
`;

function bindUniforms(shader: { uniforms: Record<string, THREE.IUniform> }, u: SharedUniforms): void {
  shader.uniforms.uTime = u.uTime;
  shader.uniforms.uCK = u.uCK;
  shader.uniforms.uCoreColor = u.uCoreColor;
  shader.uniforms.uCoreI = u.uCoreI;
  shader.uniforms.uCoreR = u.uCoreR;
}

function patchStation(mat: THREE.MeshStandardMaterial, u: SharedUniforms, key: string): void {
  mat.customProgramCacheKey = () => key;
  mat.onBeforeCompile = (shader) => {
    bindUniforms(shader, u);
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', `#include <common>\n${STATION_DECL}`)
      .replace('#include <project_vertex>', STATION_VERT);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>\n${STATION_DECL}`)
      .replace('#include <aomap_fragment>', STATION_LIGHT);
  };
}

/** Ember windows: per-instance tint and a slow, unsynchronised flicker. */
function patchEmber(mat: THREE.MeshStandardMaterial, u: SharedUniforms, key: string): void {
  mat.customProgramCacheKey = () => key;
  mat.onBeforeCompile = (shader) => {
    bindUniforms(shader, u);
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', `#include <common>\n${STATION_DECL}\nvarying float vEmber;`)
      .replace(
        '#include <project_vertex>',
        `${STATION_VERT}
        {
          #ifdef USE_INSTANCING
            vec3 eP = instanceMatrix[3].xyz;
          #else
            vec3 eP = position;
          #endif
          float eH = fract( sin( dot( floor( eP * 4.0 ), vec3( 12.9898, 78.233, 37.719 ) ) ) * 43758.5453 );
          float eSlow = 0.5 + 0.5 * sin( uTime * ( 0.22 + eH * 0.6 ) + eH * 47.0 );
          float eFl = 0.9 + 0.1 * sin( uTime * ( 2.5 + eH * 4.0 ) + eH * 11.0 );
          vEmber = mix( 0.5, 1.05, eSlow ) * eFl;
        }`,
      );
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>\n${STATION_DECL}\nvarying float vEmber;`)
      .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance *= vColor.rgb * vEmber;');
  };
}

/** Light strips: bright pulses chase inward toward the core, brighter near it. */
function patchStrip(mat: THREE.MeshStandardMaterial, u: SharedUniforms, key: string): void {
  mat.customProgramCacheKey = () => key;
  mat.onBeforeCompile = (shader) => {
    bindUniforms(shader, u);
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', `#include <common>\n${STATION_DECL}`)
      .replace('#include <project_vertex>', STATION_VERT);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>\n${STATION_DECL}`)
      .replace(
        '#include <emissivemap_fragment>',
        `#include <emissivemap_fragment>
        {
          float sR = max( abs( vStationPos.x ), abs( vStationPos.z ) ) / uCK;
          float sPh = fract( sR / 46.0 + uTime * 1.6 );
          float sPulse = exp( -pow( ( sPh - 0.5 ) * 5.5, 2.0 ) );
          float sNear = 0.6 + 0.6 * exp( -sR / 150.0 );
          totalEmissiveRadiance *= vColor.rgb * ( 0.34 + 1.45 * sPulse ) * sNear;
        }`,
      );
  };
}

// ---------------------------------------------------------------------------------------------
// Kit: instanced batches plus a part box per placement for the connectivity check
// ---------------------------------------------------------------------------------------------
interface Batch {
  name: string;
  geo: THREE.BufferGeometry;
  mat: THREE.Material;
  bounds: THREE.Box3;
  m: number[];
  c: number[];
  count: number;
  mesh: THREE.InstancedMesh | null;
}

const tmpA = new THREE.Matrix4();
const tmpB = new THREE.Matrix4();

class Kit {
  readonly batches = new Map<string, Batch>();
  readonly parts: number[] = [];
  capture: Array<[string, number]> | null = null;

  define(key: string, name: string, geo: THREE.BufferGeometry, mat: THREE.Material): void {
    geo.computeBoundingBox();
    this.batches.set(key, { name, geo, mat, bounds: geo.boundingBox!.clone(), m: [], c: [], count: 0, mesh: null });
  }

  /** One instance: M = F * T(l) * R(rot) * S(s). Returns the instance index (or -1). */
  add(
    key: string,
    F: THREE.Matrix4,
    lx: number,
    ly: number,
    lz: number,
    sx: number,
    sy: number,
    sz: number,
    col: THREE.Color,
    tint = 1,
    rot: THREE.Quaternion | null = null,
  ): number {
    if (!(sx > 0.01 && sy > 0.01 && sz > 0.0001)) return -1;
    tmpA.copy(F).multiply(tmpB.makeTranslation(lx, ly, lz));
    if (rot) tmpA.multiply(tmpB.makeRotationFromQuaternion(rot));
    tmpA.multiply(tmpB.makeScale(sx, sy, sz));
    return this.addMatrix(key, tmpA, col, tint);
  }

  addMatrix(key: string, m: THREE.Matrix4, col: THREE.Color, tint = 1): number {
    const b = this.batches.get(key);
    if (!b) throw new Error(`citadel: unknown batch ${key}`);
    const e = m.elements;
    for (let i = 0; i < 16; i++) b.m.push(e[i]);
    b.c.push(col.r * tint, col.g * tint, col.b * tint);
    this.recordBox(b.bounds, m);
    if (this.capture) this.capture.push([key, b.count]);
    return b.count++;
  }

  recordBox(bb: THREE.Box3, m: THREE.Matrix4): void {
    const e = m.elements;
    let x0 = Infinity, y0 = Infinity, z0 = Infinity, x1 = -Infinity, y1 = -Infinity, z1 = -Infinity;
    for (let i = 0; i < 8; i++) {
      const x = i & 1 ? bb.max.x : bb.min.x;
      const y = i & 2 ? bb.max.y : bb.min.y;
      const z = i & 4 ? bb.max.z : bb.min.z;
      const wx = e[0] * x + e[4] * y + e[8] * z + e[12];
      const wy = e[1] * x + e[5] * y + e[9] * z + e[13];
      const wz = e[2] * x + e[6] * y + e[10] * z + e[14];
      if (wx < x0) x0 = wx;
      if (wy < y0) y0 = wy;
      if (wz < z0) z0 = wz;
      if (wx > x1) x1 = wx;
      if (wy > y1) y1 = wy;
      if (wz > z1) z1 = wz;
    }
    this.parts.push(x0, y0, z0, x1, y1, z1);
  }

  recordWorldBox(box: THREE.Box3): void {
    this.parts.push(box.min.x, box.min.y, box.min.z, box.max.x, box.max.y, box.max.z);
  }
}

/** Grid-accelerated union-find over part boxes: is every part touching the main structure? */
function checkParts(parts: number[], tol: number, cell: number): { components: number; detached: number[] } {
  const n = parts.length / 6;
  const parent = new Int32Array(n);
  for (let i = 0; i < n; i++) parent[i] = i;
  const find = (i: number): number => {
    while (parent[i] !== i) {
      parent[i] = parent[parent[i]];
      i = parent[i];
    }
    return i;
  };
  const grid = new Map<number, number[]>();
  const key = (ix: number, iy: number, iz: number) => ((ix + 256) * 512 + (iy + 256)) * 512 + (iz + 256);
  for (let i = 0; i < n; i++) {
    const o = i * 6;
    const ax0 = parts[o] - tol, ay0 = parts[o + 1] - tol, az0 = parts[o + 2] - tol;
    const ax1 = parts[o + 3] + tol, ay1 = parts[o + 4] + tol, az1 = parts[o + 5] + tol;
    const ix0 = Math.floor(ax0 / cell), ix1 = Math.floor(ax1 / cell);
    const iy0 = Math.floor(ay0 / cell), iy1 = Math.floor(ay1 / cell);
    const iz0 = Math.floor(az0 / cell), iz1 = Math.floor(az1 / cell);
    for (let ix = ix0; ix <= ix1; ix++) {
      for (let iy = iy0; iy <= iy1; iy++) {
        for (let iz = iz0; iz <= iz1; iz++) {
          const k = key(ix, iy, iz);
          let list = grid.get(k);
          if (!list) {
            list = [];
            grid.set(k, list);
          }
          for (const j of list) {
            const ri = find(i);
            const rj = find(j);
            if (ri === rj) continue;
            const p = j * 6;
            if (
              ax0 <= parts[p + 3] + tol && ax1 >= parts[p] - tol &&
              ay0 <= parts[p + 4] + tol && ay1 >= parts[p + 1] - tol &&
              az0 <= parts[p + 5] + tol && az1 >= parts[p + 2] - tol
            ) {
              parent[ri] = rj;
            }
          }
          list.push(i);
        }
      }
    }
  }
  const sizes = new Map<number, number>();
  for (let i = 0; i < n; i++) {
    const r = find(i);
    sizes.set(r, (sizes.get(r) ?? 0) + 1);
  }
  let mainRoot = -1;
  let best = -1;
  for (const [r, s] of sizes) {
    if (s > best) {
      best = s;
      mainRoot = r;
    }
  }
  const detached: number[] = [];
  for (let i = 0; i < n; i++) if (find(i) !== mainRoot) detached.push(i);
  return { components: sizes.size, detached };
}

// ---------------------------------------------------------------------------------------------
// Build context and placement helpers
// ---------------------------------------------------------------------------------------------
interface Ctx {
  kit: Kit;
  rng: () => number;
  K: number;
  /** fr[flip ? 1 : 0][f]: face frame f (rotation f * 90 deg about Y), flipped for the lower pyramid. */
  fr: THREE.Matrix4[][];
  studs: number;
}

function makeFrames(K: number): THREE.Matrix4[][] {
  const out: THREE.Matrix4[][] = [[], []];
  for (let flip = 0; flip < 2; flip++) {
    for (let f = 0; f < 4; f++) {
      const m = new THREE.Matrix4().makeScale(K, K, K);
      m.multiply(new THREE.Matrix4().makeRotationY((f * Math.PI) / 2));
      if (flip) m.multiply(new THREE.Matrix4().makeRotationZ(Math.PI));
      out[flip].push(m);
    }
  }
  return out;
}

function tint(c: Ctx, spread = 0.12): number {
  return 1 - spread * 0.5 + c.rng() * spread;
}

/** Axis-aligned box by extents in a frame; `down` hangs it from y1 (the AO dark edge at the top). */
function box(
  c: Ctx,
  key: string,
  F: THREE.Matrix4,
  u0: number,
  u1: number,
  y0: number,
  y1: number,
  w0: number,
  w1: number,
  col: THREE.Color,
  t = 1,
  down = false,
): number {
  if (u1 - u0 < 0.02 || y1 - y0 < 0.02 || w1 - w0 < 0.02) return -1;
  if (down) return c.kit.add(key, F, (u0 + u1) / 2, y1, (w0 + w1) / 2, u1 - u0, y1 - y0, w1 - w0, col, t, Q_DOWN);
  return c.kit.add(key, F, (u0 + u1) / 2, y0, (w0 + w1) / 2, u1 - u0, y1 - y0, w1 - w0, col, t);
}

/**
 * A box on one face of a square column centred at (cu, cw) with half-width `half`.
 * dir: 0 +w, 1 +u, 2 -w, 3 -u. `t` runs along the face, `d` outward from it. A negative `half`
 * addresses the inner walls of a square hole instead (dir is then the direction the wall faces).
 */
function faceBox(
  c: Ctx,
  key: string,
  F: THREE.Matrix4,
  cu: number,
  cw: number,
  half: number,
  dir: number,
  t0: number,
  t1: number,
  y0: number,
  y1: number,
  d0: number,
  d1: number,
  col: THREE.Color,
  t = 1,
): number {
  if (t1 - t0 < 0.02 || y1 - y0 < 0.02 || d1 - d0 < 0.02) return -1;
  // Wall-mounted parts use an open box turned so its missing face lies against the wall.
  const tc = (t0 + t1) / 2;
  let u = 0, w = 0;
  if (dir === 0) {
    u = cu + tc; w = cw + half + d0;
  } else if (dir === 2) {
    u = cu - tc; w = cw - half - d0;
  } else if (dir === 1) {
    u = cu + half + d0; w = cw - tc;
  } else {
    u = cu - half - d0; w = cw + tc;
  }
  return c.kit.add(OPEN_KEY[key] ?? key, F, u, (y0 + y1) / 2, w, t1 - t0, d1 - d0, y1 - y0, col, t, WALL_ROT[dir]);
}

const OPEN_KEY: Record<string, string> = { boxC: 'box', mbox: 'mboxO' };
const WALL_ROT = FACE_ROT.map((q) => (q ? q.clone().multiply(Q_XP90) : Q_XP90.clone()));

/** A part on a +w-facing wall in frame F: back face at w0 (hidden against the wall). */
function wbox(
  c: Ctx,
  key: string,
  F: THREE.Matrix4,
  u0: number,
  u1: number,
  y0: number,
  y1: number,
  w0: number,
  w1: number,
  col: THREE.Color,
  t = 1,
): number {
  return faceBox(c, key, F, 0, 0, 0, 0, u0, u1, y0, y1, w0, w1, col, t);
}

/** A flat glowing quad (or any +Z-facing part) on a column face; see faceBox. */
function faceQuad(
  c: Ctx,
  key: string,
  F: THREE.Matrix4,
  cu: number,
  cw: number,
  half: number,
  dir: number,
  t: number,
  y: number,
  d: number,
  sw: number,
  sh: number,
  col: THREE.Color,
  tnt = 1,
): number {
  let u = 0, w = 0;
  if (dir === 0) {
    u = cu + t; w = cw + half + d;
  } else if (dir === 2) {
    u = cu - t; w = cw - half - d;
  } else if (dir === 1) {
    u = cu + half + d; w = cw - t;
  } else {
    u = cu - half - d; w = cw + t;
  }
  return c.kit.add(key, F, u, y, w, sw, sh, 1, col, tnt, FACE_ROT[dir]);
}

/** Studs on a horizontal surface at height y (hanging when `down`). */
function studGrid(c: Ctx, F: THREE.Matrix4, u0: number, u1: number, w0: number, w1: number, y: number, col: THREE.Color, down = false): void {
  const nu = Math.floor((u1 - u0) / 2 + 0.01);
  const nw = Math.floor((w1 - w0) / 2 + 0.01);
  if (nu < 1 || nw < 1 || c.studs < nu * nw) return;
  c.studs -= nu * nw;
  const su = (u0 + u1) / 2 - (nu - 1);
  const sw = (w0 + w1) / 2 - (nw - 1);
  for (let i = 0; i < nu; i++) {
    for (let j = 0; j < nw; j++) {
      c.kit.add('stud', F, su + i * 2, y, sw + j * 2, STUD_D, STUD_H, STUD_D, col, 1, down ? Q_DOWN : null);
    }
  }
}

type ColPick = [string, THREE.Color];

/** A bay's colour block: most panels take the dominant colour, the rest the secondary. */
interface Theme {
  dom: ColPick;
  sec: ColPick;
}

const P_BLACK: ColPick = ['boxC', C.BLACK];
const P_DBG: ColPick = ['boxC', C.DBG];
const P_DGRAY: ColPick = ['boxC', C.DGRAY];
const P_GUN: ColPick = ['mbox', C.GUN];
const P_LBG: ColPick = ['boxC', C.LBG];
const P_RED: ColPick = ['boxC', C.RED];

function bayTheme(rng: () => number, lower: boolean): Theme {
  const r = rng();
  if (lower) {
    if (r < 0.32) return { dom: P_GUN, sec: P_BLACK };
    if (r < 0.62) return { dom: P_BLACK, sec: P_DBG };
    if (r < 0.9) return { dom: P_DBG, sec: P_GUN };
    return { dom: P_DGRAY, sec: P_BLACK };
  }
  if (r < 0.4) return { dom: P_DBG, sec: P_BLACK };
  if (r < 0.64) return { dom: P_BLACK, sec: P_DBG };
  if (r < 0.84) return { dom: P_GUN, sec: P_DBG };
  return { dom: P_DGRAY, sec: P_DBG };
}

function pickPanel(rng: () => number, lower: boolean, th: Theme): ColPick {
  const r = rng();
  if (r < 0.62) return th.dom;
  if (r < 0.9) return th.sec;
  if (r < 0.96) return lower ? P_DGRAY : P_LBG;
  return P_RED;
}

/** Tread tiles: a dark inner row against the next riser, a mid-grey outer row. */
function pickTile(rng: () => number, lower: boolean, inner: boolean): ColPick {
  const r = rng();
  if (inner) {
    if (r < 0.55) return ['box', C.BLACK];
    if (r < 0.85) return ['box', C.DGRAY];
    return ['mbox', C.GUN];
  }
  if (r < 0.78) return ['box', C.DBG];
  if (r < (lower ? 0.82 : 0.86)) return ['box', C.LBG];
  if (r < 0.94) return ['box', C.DGRAY];
  return ['mbox', C.GUN];
}

function pickGreeble(rng: () => number): THREE.Color {
  const r = rng();
  if (r < 0.4) return C.DBG;
  if (r < 0.54) return C.LBG;
  if (r < 0.74) return C.BLACK;
  if (r < 0.9) return C.DGRAY;
  return C.RED;
}

function pickSeamTile(rng: () => number): ColPick {
  const r = rng();
  if (r < 0.38) return ['box', C.DBG];
  if (r < 0.66) return ['box', C.BLACK];
  if (r < 0.82) return ['box', C.DGRAY];
  if (r < 0.93) return ['mbox', C.GUN];
  return ['box', C.LBG];
}

function emberPick(rng: () => number): [THREE.Color, number] {
  const r = rng();
  if (r < 0.1) return [C.E_RED, 0.9 + rng() * 0.3];
  if (r < 0.2) return [C.E_GOLD, 0.6 + rng() * 0.3];
  return [C.E_ORANGE, 0.6 + rng() * 0.55];
}

// ---------------------------------------------------------------------------------------------
// Pyramid faces
// ---------------------------------------------------------------------------------------------
interface Row {
  k: 'P' | 'W' | 'W2';
  y0: number;
  y1: number;
}

function rowLayout(a: number, b: number, lower: boolean): Row[] {
  const B = b - a;
  const q = (v: number) => Math.max(0.8, Math.round(v / 0.8) * 0.8);
  const rows: Row[] = [];
  let y = a;
  const P = (h: number) => {
    rows.push({ k: 'P', y0: y, y1: y + h });
    y += h;
  };
  const W = (h: number, k: 'W' | 'W2' = 'W') => {
    rows.push({ k, y0: y, y1: y + h });
    y += h;
  };
  if (B < 14) {
    P(q((B - 4.8) / 2));
    W(4.8);
  } else if (!lower) {
    if (B >= 34) {
      P(q(B * 0.27));
      W(5.6);
      P(q(B * 0.22));
      W(5.6);
    } else {
      P(q(B * 0.4));
      W(5.6);
    }
  } else if (B >= 34) {
    P(q(B * 0.2));
    W(8, 'W2');
    P(q(B * 0.26));
    W(5.6);
  } else {
    P(q(B * 0.28));
    W(8, 'W2');
  }
  if (b - y > 0.4) rows.push({ k: 'P', y0: y, y1: b });
  return rows;
}

function panelBand(c: Ctx, F: THREE.Matrix4, ua: number, ub: number, ya: number, yb: number, hw: number, lower: boolean, th: Theme): void {
  const { rng } = c;
  const W0 = hw - 0.6;
  const width = ub - ua;
  if (width < 1.5 || yb - ya < 1.2) return;
  const np = width > 24 ? 1 + Math.floor(rng() * 3) : width > 10 ? 1 + Math.floor(rng() * 2) : 1;
  const weights: number[] = [];
  for (let i = 0; i < np; i++) weights.push(0.6 + rng());
  const total = weights.reduce((s, v) => s + v, 0);
  let u = ua;
  for (let i = 0; i < np; i++) {
    const p0 = u;
    const p1 = i === np - 1 ? ub : u + (width * weights[i]) / total;
    u = p1;
    const g0 = p0 + 0.2, g1 = p1 - 0.2, h0 = ya + 0.2, h1 = yb - 0.2;
    if (g1 - g0 < 0.8) continue;
    const r = rng();
    if (r < 0.1 && h1 - h0 > 3) {
      // vent: horizontal slats over the dark wall
      const key = lower ? 'mbox' : 'boxC';
      const col = lower ? C.GUN : C.DBG;
      for (let y = h0; y + 0.8 <= h1 + 0.01; y += 1.6) wbox(c, key, F, g0, g1, y, y + 0.8, W0, hw + 1.0, col, tint(c));
    } else if (r < 0.135 && g1 - g0 <= 14 && h1 - h0 <= 10 && c.studs > 200) {
      // studded plate facing outward
      const col = rng() < 0.3 ? C.LBG : C.DBG;
      wbox(c, 'boxC', F, g0, g1, h0, h1, W0, hw + 0.8, col, tint(c));
      const nu = Math.floor((g1 - g0) / 2), nv = Math.floor((h1 - h0) / 2);
      if (nu >= 1 && nv >= 1) {
        c.studs -= nu * nv;
        const su = (g0 + g1) / 2 - (nu - 1), sv = (h0 + h1) / 2 - (nv - 1);
        for (let a = 0; a < nu; a++) {
          for (let b = 0; b < nv; b++) c.kit.add('stud', F, su + a * 2, sv + b * 2, hw + 0.8, STUD_D, STUD_H, STUD_D, col, 1, Q_XP90);
        }
      }
    } else {
      const d = [0.8, 1.2, 1.6][Math.floor(rng() * 3)];
      const pick = pickPanel(rng, lower, th);
      wbox(c, pick[0], F, g0, g1, h0, h1, W0, hw + d, pick[1], tint(c, 0.08));
      if (rng() < 0.16 && g1 - g0 > 5 && h1 - h0 > 4) {
        const [k2, c2] = pick === th.dom ? th.sec : th.dom;
        wbox(c, k2, F, g0 + 1.2, g1 - 1.2, h0 + 1.2, h1 - 1.2, hw + d - 0.2, hw + d + 0.6, c2, tint(c));
      }
    }
  }
}

function windowBand(c: Ctx, F: THREE.Matrix4, ua: number, ub: number, ya: number, yb: number, hw: number, double: boolean): void {
  const W0 = hw - 0.6;
  wbox(c, 'boxC', F, ua, ub, ya, ya + 0.8, W0, hw + 1.2, C.LBG, tint(c));
  wbox(c, 'boxC', F, ua, ub, yb - 0.8, yb, W0, hw + 0.8, C.DBG, tint(c));
  const pitch = 3.2;
  const rowsY = double ? [ya + 1.6, ya + 4.4] : [ya + 0.8 + (yb - ya - 1.6 - 1.6) / 2];
  rowsY.forEach((yy, ri) => {
    const off = double && ri === 1 ? pitch / 2 : 0;
    const n = Math.floor((ub - ua - 1.2 - off) / pitch);
    if (n < 1) return;
    const start = ua + (ub - ua - (n - 1) * pitch) / 2;
    let dark = 0;
    for (let k = 0; k < n; k++) {
      if (dark > 0) {
        dark--;
        continue;
      }
      if (c.rng() < 0.05) {
        dark = 2 + Math.floor(c.rng() * 5);
        continue;
      }
      const [col, t] = emberPick(c.rng);
      c.kit.add('win', F, start + k * pitch, yy, hw + 0.4, 1.6, 1.6, 1, col, t);
    }
  });
}

function buildFace(c: Ctx, flip: boolean, f: number, i: number, hw: number, y0: number, y1: number, crown = false): void {
  const { kit } = c;
  const F = c.fr[flip ? 1 : 0][f];
  const lower = flip;
  const W0 = hw - 0.6;
  // Bottom edge: the seam lip on the first step, a glacis of slopes on every other step.
  if (i === 0) {
    for (const [a, b] of segs(-hw, hw, 16)) wbox(c, 'boxC', F, a + 0.1, b - 0.1, y0, y0 + 2.4, W0, hw + 1.4, C.RED, tint(c, 0.16));
    for (const [a, b] of segs(-hw, hw, 24)) wbox(c, 'boxC', F, a + 0.1, b - 0.1, y0 + 2.4, y0 + 3.2, W0, hw + 1.0, lower ? C.DBG : C.LBG, tint(c));
  } else {
    const gcol = lower ? C.DBG : C.LBG;
    for (const [a, b] of segs(-hw, hw + 3.2, crown ? 8 : 16)) {
      kit.add('slope', F, (a + b) / 2, y0, hw + 1.6, b - a - 0.2, 3.2, 3.2, gcol, tint(c), Q_YPI);
    }
  }
  // Top edge: the step edge, a dark red trim band under a light capping plate.
  for (const [a, b] of segs(-hw, hw, crown ? 8 : 16)) wbox(c, 'boxC', F, a + 0.1, b - 0.1, y1 - (crown ? 3.2 : 4.0), y1 - 0.8, W0, hw + 1.6, C.RED, tint(c, 0.1));
  for (const [a, b] of segs(-hw, hw, crown ? 12 : 24)) wbox(c, 'boxC', F, a + 0.1, b - 0.1, y1 - 0.8, y1, W0, hw + 2.0, lower ? C.DBG : C.LBG, tint(c));

  const bodyStart = y0 + 3.2;
  const bodyEnd = y1 - (crown ? 3.2 : 4.0);
  const rows = rowLayout(bodyStart, bodyEnd, lower);
  const bayTarget = crown ? 13 : lower ? 46 : 36;
  const n = Math.max(2, Math.round((2 * hw) / bayTarget));
  const bayW = (2 * hw) / n;
  const corner = crown ? 4.6 : 6.8;
  const centre = crown ? 0 : i === 0 ? 19 : SPINE_CUT;
  for (let k = 0; k < n; k++) {
    const ua = -hw + k * bayW;
    const ub = ua + bayW;
    if (k < n - 1 && !(centre && Math.abs(ub) < centre + 2)) {
      const pk = lower ? 'mbox' : 'boxC';
      wbox(c, pk, F, ub - 1.6, ub + 1.6, bodyStart, bodyEnd, W0, hw + 2.2, lower ? C.GUN : C.DBG, tint(c));
      if (lower && !crown) {
        const mid = (bodyStart + bodyEnd) / 2;
        kit.add('win', F, ub, mid - 5, hw + 2.6, 0.8, 3.2, 1, C.E_RED, 1);
        kit.add('win', F, ub, mid + 1.8, hw + 2.6, 0.8, 3.2, 1, C.E_RED, 1);
      }
    }
    const pa = ua + (k === 0 ? corner : 1.8);
    const pb = ub - (k === n - 1 ? corner : 1.8);
    const th = bayTheme(c.rng, lower);
    for (const [sa, sb] of cutCentre(pa, pb, centre)) {
      for (const row of rows) {
        if (row.k === 'P') panelBand(c, F, sa, sb, row.y0, row.y1, hw, lower, th);
        else windowBand(c, F, sa, sb, row.y0, row.y1, hw, row.k === 'W2');
      }
    }
  }
}

const SPINE_HW = 8;
const SPINE_CUT = 10;

/**
 * Centre spine on every step above the first: a proud column with light edges, an ember strip
 * and window pairs, and a plinth across the tread above it, so each face carries one stepped
 * ridge from the lane mouth up to the crown.
 */
function buildSpine(c: Ctx, flip: boolean, f: number, hw: number, hwN: number, y0: number, y1: number): void {
  const F = c.fr[flip ? 1 : 0][f];
  const W0 = hw - 0.6;
  const S = SPINE_HW;
  const ya = y0 + 3.2;
  const yb = y1 - 4.0;
  wbox(c, flip ? 'mbox' : 'boxC', F, -S, S, ya, yb, W0, hw + 3.2, flip ? C.GUN : C.DBG, tint(c, 0.06));
  for (const s of [-1, 1]) {
    const [e0, e1] = s > 0 ? [S, S + 1.6] : [-S - 1.6, -S];
    wbox(c, 'boxC', F, e0, e1, ya, yb, W0, hw + 3.6, flip ? C.DBG : C.LBG, tint(c, 0.06));
  }
  wbox(c, 'strip', F, -0.8, 0.8, ya + 1.6, yb - 1.6, hw + 3.2, hw + 3.6, flip ? C.E_RED : C.E_ORANGE, 0.9);
  for (let y = ya + 2.4; y + 1.6 < yb - 1.6; y += 4) {
    for (const u of [-4.4, 4.4]) c.kit.add('win', F, u, y, hw + 3.55, 1.6, 1.6, 1, C.E_ORANGE, 0.75);
  }
  // capital through the cornice, and the plinth climbing the tread to the next riser
  wbox(c, 'boxC', F, -S - 2.4, S + 2.4, yb, y1 - 1.0, W0, hw + 3.8, C.RED, tint(c, 0.06));
  box(c, 'box', F, -S, S, y1, y1 + 3.6, hwN - 0.6, hw + 0.4, flip ? C.GUN : C.DBG, tint(c, 0.06));
  box(c, 'box', F, -S + 1.6, S - 1.6, y1 + 3.6, y1 + 4.4, hwN - 0.6, hw - 0.8, flip ? C.DBG : C.LBG, tint(c, 0.06));
}

/** Corner pier on the face corner, and a small stepped keep on the tread corner above it. */
function buildCorner(c: Ctx, flip: boolean, f: number, hw: number, y0: number, y1: number, crown: boolean): void {
  const F = c.fr[flip ? 1 : 0][f];
  const s = crown ? 4.4 : 6.4;
  const o = crown ? 1.6 : 2.4;
  wbox(c, 'boxC', F, hw - s, hw + o, y0, y1, hw - s, hw + o, C.LBG, tint(c));
  wbox(c, 'boxC', F, hw - s - 0.4, hw + o + 0.4, y1 - 3.6, y1 - 1.2, hw - s - 0.4, hw + o + 0.4, C.RED, tint(c));
  if (crown) return;
  // Slit windows on both outer faces of the pier.
  const ym = (y0 + y1) / 2;
  for (let k = -1; k <= 1; k++) {
    const yy = ym - 1.6 + k * 6;
    c.kit.add('win', F, hw - s / 2 + o / 2, yy, hw + o + 0.35, 0.8, 3.2, 1, C.E_ORANGE, 0.9);
    c.kit.add('win', F, hw + o + 0.35, yy, hw - s / 2 + o / 2, 0.8, 3.2, 1, C.E_ORANGE, 0.9, Q_YP90);
  }
  // Keep on the tread corner: a three-tier miniature of the station itself.
  box(c, 'box', F, hw - 10, hw + 0.4, y1, y1 + 3.2, hw - 10, hw + 0.4, C.DBG, tint(c));
  box(c, 'box', F, hw - 8.4, hw - 1.2, y1 + 3.2, y1 + 5.6, hw - 8.4, hw - 1.2, C.LBG, tint(c));
  box(c, 'box', F, hw - 6.8, hw - 2.8, y1 + 5.6, y1 + 7.2, hw - 6.8, hw - 2.8, C.RED, tint(c));
  c.kit.add('ebox', F, hw - 4.8, y1 + 7.2, hw - 4.8, 1.2, 1.2, 1.2, C.E_RED, 1.1);
}

// ---------------------------------------------------------------------------------------------
// Treads (step ledges)
// ---------------------------------------------------------------------------------------------
const GSIZES = [2.4, 3.2, 4, 4.8, 6.4, 8];

function cluster(c: Ctx, F: THREE.Matrix4, u0: number, w0: number, yb: number, uMin: number, uMax: number, wMin: number, wMax: number, lower: boolean): void {
  const { rng, kit } = c;
  const nP = 3 + Math.floor(rng() * 4);
  const maxH = lower ? 7.2 : 5.6;
  for (let p = 0; p < nP; p++) {
    const su = GSIZES[Math.floor(rng() * GSIZES.length)];
    const sw = Math.min(GSIZES[Math.floor(rng() * GSIZES.length)], wMax - wMin - 1);
    if (sw < 2) continue;
    const pu = clamp(u0 + (rng() - 0.5) * 16, uMin + su / 2 + 0.5, uMax - su / 2 - 0.5);
    const pw = clamp(w0 + (rng() - 0.5) * 8, wMin + sw / 2 + 0.5, wMax - sw / 2 - 0.5);
    const h = 0.8 * (1 + Math.floor(rng() * (maxH / 0.8)));
    const col = pickGreeble(rng);
    const r = rng();
    if (r < 0.14) {
      const d = Math.min(su, sw);
      kit.add('cyl', F, pu, yb, pw, d, h, d, col === C.RED ? C.DBG : col, tint(c));
      if (rng() < 0.5) kit.add('dome', F, pu, yb + h, pw, d * 0.8, d * 0.3, d * 0.8, C.LBG, tint(c));
    } else if (r < 0.2) {
      const d = Math.min(su, sw);
      kit.add('dome', F, pu, yb, pw, d, d * 0.55, d, C.LBG, tint(c));
    } else {
      kit.add('bev', F, pu, yb, pw, su - 0.2, h, sw - 0.2, col, tint(c));
      const r2 = rng();
      if (r2 < 0.4 && su > 2.5 && sw > 2.5) {
        const h2 = 0.8 * (1 + Math.floor(rng() * 3));
        kit.add('bev', F, pu + (rng() - 0.5) * su * 0.3, yb + h, pw + (rng() - 0.5) * sw * 0.3, su * 0.55, h2, sw * 0.55, pickGreeble(rng), tint(c));
      } else if (r2 < 0.62) {
        studGrid(c, F, pu - su / 2, pu + su / 2, pw - sw / 2, pw + sw / 2, yb + h, col);
      }
    }
  }
}

interface TreadOpts {
  clusters: boolean;
  antennas: boolean;
  turret: boolean;
}

function buildTread(c: Ctx, flip: boolean, f: number, hw: number, hwN: number, yT: number, o: TreadOpts): void {
  const { kit, rng } = c;
  const F = c.fr[flip ? 1 : 0][f];
  const a = hwN + 3.6;
  const b = hw - 3.6;
  // Studded rim along the outer edge (pinwheel so the four sides meet at the corners).
  const rimCol = flip ? C.DBG : C.LBG;
  for (const [s0, s1] of segs(-(hw - 3.4), hw, 12)) {
    box(c, 'box', F, s0 + 0.1, s1 - 0.1, yT, yT + 1.2, hw - 3.4, hw + 0.4, rimCol, tint(c));
    if (!flip && rng() < 0.42 && c.studs > 400) studGrid(c, F, s0 + 0.1, s1 - 0.1, hw - 2.6, hw - 0.4, yT + 1.2, rimCol);
  }
  if (b - a < 1) return;
  // Tiles over the ledge.
  const zone = b - a;
  const nRows = zone > 22 ? 2 : 1;
  for (let r = 0; r < nRows; r++) {
    const w0 = a + (zone * r) / nRows;
    const w1 = a + (zone * (r + 1)) / nRows;
    let u = -a;
    while (u < b - 0.5) {
      let len = 12 + Math.floor(rng() * 8) * 2;
      if (b - (u + len) < 6) len = b - u;
      const [key, col] = pickTile(rng, flip, nRows === 2 && r === 0);
      box(c, key, F, u + 0.15, u + len - 0.15, yT, yT + 0.8, w0 + 0.15, w1 - 0.15, col, tint(c, 0.08));
      u += len;
    }
  }
  const yb = yT + 0.8;
  const tu = (hw + hwN) / 2 - 3;
  if (o.clusters && zone > 5) {
    const span = a + b;
    const n = Math.max(1, Math.round(span / 44));
    for (let k = 0; k < n; k++) {
      const u0 = -a + ((k + 0.2 + rng() * 0.6) * span) / n;
      const w0 = a + zone * (0.3 + rng() * 0.4);
      if (o.turret && Math.abs(u0 - tu) < 16 && Math.abs(w0 - tu) < 16) continue;
      if (u0 > hw - 16 || Math.abs(u0) < SPINE_HW + 14) continue;
      cluster(c, F, u0, w0, yb, -a, b, a, b, flip);
    }
  }
  if (o.antennas && zone > 6) {
    const n = 1 + (rng() < 0.4 ? 1 : 0);
    for (let k = 0; k < n; k++) {
      const u = -a + 6 + rng() * (a + b - 22);
      const w = a + 2 + rng() * (zone - 4);
      if (o.turret && Math.abs(u - tu) < 12 && Math.abs(w - tu) < 12) continue;
      if (Math.abs(u) < SPINE_HW + 4) continue;
      const h = (flip ? 14 : 10) + rng() * (flip ? 18 : 16);
      kit.add('box', F, u, yb, w, 2.4, 1.6, 2.4, C.DBG, tint(c));
      kit.add('mcyl', F, u, yb + 1.6, w, 0.8, h, 0.8, C.SILVER, tint(c));
      kit.add('mbox', F, u, yb + 1.6 + h * 0.62, w, 4.8, 0.4, 0.4, C.GUN, 1);
      if (rng() < 0.5) kit.add('mbox', F, u, yb + 1.6 + h * 0.8, w, 0.4, 0.4, 3.2, C.GUN, 1);
      kit.add('ebox', F, u, yb + 1.6 + h, w, 0.9, 0.9, 0.9, C.E_RED, 1.2);
    }
  }
}

// ---------------------------------------------------------------------------------------------
// One pyramid (the lower one is the same code through flipped frames, with its own variation)
// ---------------------------------------------------------------------------------------------
const TURRET_STEPS_UPPER = [1, 4];
const TURRET_STEPS_LOWER = [0, 3];

function ring(c: Ctx, key: string, flip: boolean, hwO: number, hwI: number, y0: number, y1: number, col: THREE.Color): void {
  for (let f = 0; f < 4; f++) {
    const F = c.fr[flip ? 1 : 0][f];
    c.kit.add(key, F, (hwO - hwI) / 2, y0, (hwO + hwI) / 2, hwO + hwI, y1 - y0, hwO - hwI, col, 1);
  }
}

function buildPyramid(c: Ctx, flip: boolean): void {
  const turretSteps = flip ? TURRET_STEPS_LOWER : TURRET_STEPS_UPPER;
  for (let i = 0; i < 8; i++) {
    const hw = STEP_HW[i];
    const y0 = STEP_Y[i];
    const y1 = STEP_Y[i + 1];
    const hwN = i < 7 ? STEP_HW[i + 1] : CROWN[0].hw;
    if (i === 0) ring(c, 'boxC', flip, hw, CHAMBER_HW, y0, y1, C.BLACK);
    else c.kit.add('box', c.fr[flip ? 1 : 0][0], 0, y0, 0, 2 * hw, y1 - y0, 2 * hw, C.BLACK, 1);
    for (let f = 0; f < 4; f++) {
      buildFace(c, flip, f, i, hw, y0, y1);
      if (i > 0) buildSpine(c, flip, f, hw, hwN, y0, y1);
      buildCorner(c, flip, f, hw, y0, y1, false);
      buildTread(c, flip, f, hw, hwN, y1, { clusters: true, antennas: i >= 1, turret: turretSteps.includes(i) });
    }
  }
  // Crown tiers.
  for (let t = 0; t < CROWN.length; t++) {
    const { y0, y1, hw } = CROWN[t];
    c.kit.add('box', c.fr[flip ? 1 : 0][0], 0, y0, 0, 2 * hw, y1 - y0, 2 * hw, t === 0 ? C.BLACK : C.DBG, 1);
    for (let f = 0; f < 4; f++) {
      buildFace(c, flip, f, 8 + t, hw, y0, y1, true);
      buildCorner(c, flip, f, hw, y0, y1, true);
      if (t === 0) {
        const F = c.fr[flip ? 1 : 0][f];
        for (const [s0, s1] of segs(-(hw - 2.4), hw, 6)) box(c, 'box', F, s0 + 0.1, s1 - 0.1, y1, y1 + 0.8, hw - 2.4, hw + 0.2, flip ? C.DBG : C.LBG, tint(c));
      }
    }
  }
}

// ---------------------------------------------------------------------------------------------
// The seam: ceiling (upper pyramid base) and floor (lower pyramid base)
// ---------------------------------------------------------------------------------------------
function buildSeamSurface(c: Ctx, flip: boolean): void {
  const { kit, rng } = c;
  const yS = SEAM_H;
  const yT = yS - 0.8;
  const ceiling = !flip;
  for (let f = 0; f < 4; f++) {
    const F = c.fr[flip ? 1 : 0][f];
    // ---- Lane f, in 24-long bays. Cross-section from the centre out: centre line, runway
    // tiles, a recessed track carrying the chasing strip, plate panels, a raised gutter lip and
    // the hazard curb. Cross-lane joints (floor) or overhead frames (ceiling) mark each bay.
    for (let w = CHAMBER_HW; w < 299; w += 24) {
      const w1 = Math.min(w + 24, 300);
      const first = w === CHAMBER_HW;
      const wa = first ? w + 0.1 : w + 0.7;
      const wb = w1 >= 300 ? 299.9 : w1 - 0.7;
      const L = wb - wa;
      const third = (k: number) => [wa + (L * k) / 3, wa + (L * (k + 1)) / 3] as const;
      if (!first) {
        if (ceiling) {
          box(c, 'box', F, -LANE_HW - 4, LANE_HW + 4, yT - 1.6, yT, w - 1.2, w + 1.2, C.DBG, tint(c), true);
          box(c, 'box', F, -LANE_HW + 2, LANE_HW - 2, yT - 2.0, yT - 1.6, w - 0.6, w + 0.6, C.LBG, tint(c), true);
          for (const s of [-1, 1]) box(c, 'mbox', F, 36 * s - 2.8, 36 * s + 2.8, yS - 4.0, yS, w - 2, w + 2, C.GUN, 1, true);
        } else {
          box(c, 'box', F, -30, 30, yS - 1.2, yS, w - 0.6, w + 0.6, C.LBG, tint(c, 0.06), true);
          // approach lamps set into the joint, either side of the centre line
          for (const s of [-6, 6]) box(c, 'ebox', F, s - 0.8, s + 0.8, yS - 1.6, yS - 1.2, w - 0.4, w + 0.4, C.E_GOLD, 0.8, true);
        }
      }
      // Centre line.
      box(c, 'box', F, -1, 1, yT, yS, wa, wb, C.BLACK, 1, true);
      if (!ceiling) {
        for (let k = 0; k < 3; k++) {
          const [t0, t1] = third(k);
          box(c, 'strip', F, -0.5, 0.5, yT - 0.4, yT, t0 + 1.8, t1 - 1.8, C.E_RED, 0.8, true);
        }
      }
      for (const s of [-1, 1]) {
        const U = (a: number, b: number): [number, number] => (s > 0 ? [a, b] : [-b, -a]);
        // Runway tiles: one calm colour per bay side, two tiles long.
        const rc = rng() < 0.22 ? C.DBG : C.LBG;
        const wm = (wa + wb) / 2;
        for (const [t0, t1] of [[wa, wm - 0.12], [wm + 0.12, wb]]) {
          const [u0, u1] = U(1.12, 11.88);
          box(c, 'box', F, u0, u1, yT, yS, t0, t1, rc, tint(c, 0.07), true);
        }
        // Recessed black track with the chasing strip flush in it.
        {
          const [u0, u1] = U(12, 16);
          box(c, 'box', F, u0, u1, yS - 0.4, yS, wa, wb, C.BLACK, 1, true);
          const [s0, s1] = U(13.4, 14.6);
          for (let k = 0; k < 3; k++) {
            const [t0, t1] = third(k);
            box(c, 'strip', F, s0, s1, yT, yS - 0.4, t0 + 1, t1 - 1, C.E_ORANGE, 1, true);
          }
        }
        // Plate panels, two across and three along; studs on some floor plates.
        for (const [pa, pb] of [[16.2, 22.9], [23.1, 29.8]]) {
          const [u0, u1] = U(pa, pb);
          for (let k = 0; k < 3; k++) {
            const [t0, t1] = third(k);
            const r = rng();
            const [key, col]: ColPick = r < 0.3 ? ['mbox', C.GUN] : r < 0.65 ? ['box', C.DBG] : r < 0.9 ? ['box', C.BLACK] : ['box', C.DGRAY];
            box(c, key, F, u0, u1, yS - 1.0, yS, t0 + 0.1, t1 - 0.1, col, tint(c, 0.08), true);
            const r2 = rng();
            if (!ceiling && r2 < 0.14) {
              studGrid(c, F, u0, u1, t0 + 0.1, t1 - 0.1, yS - 1.0, col, true);
            } else if (r2 < 0.24) {
              // vent: slats across the plate
              for (let v = t0 + 0.9; v + 0.6 < t1 - 0.6; v += 1.4) box(c, 'mboxO', F, u0 + 0.6, u1 - 0.6, yS - 1.6, yS - 1.0, v, v + 0.6, C.GUN, 1, true);
            }
          }
        }
        // Raised gutter lip, then the hazard curb with runway lights on its lane face.
        {
          const [u0, u1] = U(30, 34);
          box(c, 'box', F, u0, u1, yS - 2.0, yS, wa, wb, C.LBG, tint(c, 0.06), true);
        }
        const [c0, c1] = U(34, 38);
        for (let k = 0; k < 3; k++) {
          const [t0, t1] = third(k);
          const red = (Math.round((w - CHAMBER_HW) / 8) + k) % 2 === 0;
          box(c, 'box', F, c0, c1, yS - 3.2, yS, t0 + 0.1, t1 - 0.1, red ? C.RED : C.BLACK, tint(c, 0.08), true);
          if (!red) faceQuad(c, 'win', F, 0, (t0 + t1) / 2, -LANE_HW, s > 0 ? 3 : 1, 0, yS - 3.0, 0.3, 1.6, 0.8, C.E_GOLD, 0.9);
        }
      }
    }
    // ---- Lane-edge rails between the pylons: a stepped wall above the curb with a row of
    // ember windows looking into the lane and a light capping plate.
    const gaps: Array<[number, number]> = [];
    let g0 = CHAMBER_HW + 0.1;
    for (const d of PYLON_D) {
      gaps.push([g0, d - PYLON_HW - 0.4]);
      g0 = d + PYLON_HW + 0.4;
    }
    gaps.push([g0, 299.9]);
    for (const s of [-1, 1]) {
      const U = (a: number, b: number): [number, number] => (s > 0 ? [a, b] : [-b, -a]);
      const [r0, r1] = U(RAIL_U0, RAIL_U1);
      const [k0, k1] = U(RAIL_U0 + 0.4, RAIL_U1 - 0.4);
      for (const [ga, gb] of gaps) {
        box(c, 'box', F, r0, r1, yS - 5.6, yS, ga, gb, C.DBG, tint(c, 0.08), true);
        box(c, 'box', F, k0, k1, yS - 6.4, yS - 5.6, ga + 0.4, gb - 0.4, C.LBG, tint(c, 0.06), true);
        const n = Math.floor((gb - ga - 2) / 3.2);
        const st = (ga + gb) / 2 - ((n - 1) * 3.2) / 2;
        for (let k = 0; k < n; k++) {
          if (rng() < 0.12) continue;
          const [col, tn] = emberPick(rng);
          faceQuad(c, 'win', F, 0, st + k * 3.2, -RAIL_U0, s > 0 ? 3 : 1, 0, yS - 4.8, 0.3, 1.6, 1.2, col, tn * 0.9);
        }
      }
    }
    // ---- Quadrant between lane f and lane f+1.
    buildQuadrant(c, F, flip);
  }
}

function blockedQuadrant(u: number, w: number, r: number): boolean {
  if (u < CHAMBER_HW + r && w < CHAMBER_HW + r) return true;
  for (const d of PYLON_D) {
    if (Math.abs(u - PYLON_OFF) < PYLON_HW + r && Math.abs(w - d) < PYLON_HW + r) return true;
    if (Math.abs(u - d) < PYLON_HW + r && Math.abs(w - PYLON_OFF) < PYLON_HW + r) return true;
  }
  if (Math.abs(u - MEGA_XZ) < MEGA_HW + r && Math.abs(w - MEGA_XZ) < MEGA_HW + r) return true;
  return false;
}

function buildQuadrant(c: Ctx, F: THREE.Matrix4, flip: boolean): void {
  const { kit, rng } = c;
  const yS = SEAM_H;
  const yT = yS - 0.8;
  const ceiling = !flip;
  const lo = LANE_HW + 4;
  // Base plating.
  const tileArea = (u0: number, u1: number, w0: number, w1: number, nu: number, nw: number) => {
    for (let i = 0; i < nu; i++) {
      for (let j = 0; j < nw; j++) {
        const a0 = u0 + ((u1 - u0) * i) / nu, a1 = u0 + ((u1 - u0) * (i + 1)) / nu;
        const b0 = w0 + ((w1 - w0) * j) / nw, b1 = w0 + ((w1 - w0) * (j + 1)) / nw;
        const [key, col] = pickSeamTile(rng);
        box(c, key, F, a0 + 0.15, a1 - 0.15, yT, yS, b0 + 0.15, b1 - 0.15, col, tint(c), true);
      }
    }
  };
  tileArea(lo, 300, CHAMBER_HW, 300, 13, 12);
  tileArea(CHAMBER_HW, 300, lo, CHAMBER_HW, 12, 2);
  // Seam edge beam along the open perimeter, with a row of small lights.
  for (const [a, b] of segs(lo, 300, 16)) {
    box(c, 'box', F, a + 0.1, b - 0.1, yT - 3.2, yT, 294, 300, C.DBG, tint(c), true);
    faceQuad(c, 'win', F, 0, 0, 300, 0, (a + b) / 2, yT - 2.4, 0.35, 2.4, 0.8, C.E_GOLD, 0.8);
  }
  for (const [a, b] of segs(lo, 294, 16)) {
    box(c, 'box', F, 294, 300, yT - 3.2, yT, a + 0.1, b - 0.1, C.DBG, tint(c), true);
    faceQuad(c, 'win', F, 0, 0, 300, 1, -(a + b) / 2, yT - 2.4, 0.35, 2.4, 0.8, C.E_GOLD, 0.8);
  }
  // Conduits: a pair parallel to each lane, with clamp brackets, and a junction block.
  const cr = 1.4;
  const yAxis = yT - cr;
  for (const off of [71, 75.5]) {
    kit.add('mcyl', F, off, yAxis, 66, cr * 2, 228, cr * 2, C.GUN, tint(c), Q_XP90);
    kit.add('mcyl', F, 66, yAxis, off, cr * 2, 228, cr * 2, C.GUN, tint(c), Q_ZM90);
  }
  for (let t = 86; t < 290; t += 22) {
    box(c, 'box', F, 68.6, 77.9, yT - 3.6, yT, t, t + 1.6, C.DBG, tint(c), true);
    box(c, 'box', F, t, t + 1.6, yT - 3.6, yT, 68.6, 77.9, C.DBG, tint(c), true);
  }
  box(c, 'bev', F, 66, 81, yT - 4.8, yT, 66, 81, C.LBG, 1, true);
  box(c, 'box', F, 68.4, 78.6, yT - 5.6, yT - 4.8, 68.4, 78.6, C.RED, 1, true);
  // Recessed light strips running toward the core: diagonal and parallel to the lanes.
  const qd = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), Math.PI / 4).premultiply(Q_DOWN);
  for (let t = 86; t < 296; t += 9) {
    if (t > MEGA_XZ - MEGA_HW - 6 && t < MEGA_XZ + MEGA_HW + 6) continue;
    kit.add('strip', F, t, yT, t, 1.2, 0.4, 6.0, C.E_ORANGE, 0.9, qd);
  }
  for (let t = 84; t < 288; t += 8) {
    box(c, 'strip', F, 111.4, 112.6, yT - 0.4, yT, t, t + 5.5, C.E_ORANGE, 0.85, true);
    box(c, 'strip', F, t, t + 5.5, yT - 0.4, yT, 111.4, 112.6, C.E_ORANGE, 0.85, true);
  }
  // Greebles: denser near the lanes and the core where the camera flies.
  const cell = 11;
  for (let gu = lo + 1; gu < 292; gu += cell) {
    for (let gw = lo + 1; gw < 292; gw += cell) {
      const su = GSIZES[Math.floor(rng() * 5)];
      const sw = GSIZES[Math.floor(rng() * 5)];
      const u = gu + su / 2 + rng() * (cell - su);
      const w = gw + sw / 2 + rng() * (cell - sw);
      const rad = Math.max(su, sw) / 2 + 1;
      if (u + su / 2 > 293 || w + sw / 2 > 293) continue;
      if (u - su / 2 < RAIL_U1 + 1 || w - sw / 2 < RAIL_U1 + 1) continue;
      if (blockedQuadrant(u, w, rad)) continue;
      if (Math.abs(u - 73) < 6 + su / 2 || Math.abs(w - 73) < 6 + sw / 2) continue;
      if (Math.abs(u - 112) < 2 + su / 2 || Math.abs(w - 112) < 2 + sw / 2) continue;
      if (Math.abs(u - w) < 3 + rad) continue;
      const near = Math.min(u, w);
      const p = near < 110 ? 0.82 : near < 190 ? 0.58 : 0.4;
      if (rng() > p) continue;
      const r = rng();
      const col = pickGreeble(rng);
      if (r < 0.12) {
        const d = Math.min(su, sw);
        kit.add('cyl', F, u, yT, w, d, 1.6 + Math.floor(rng() * 5) * 0.8, d, col === C.RED ? C.DBG : col, tint(c), Q_DOWN);
      } else if (r < 0.2 && c.studs > 300) {
        box(c, 'box', F, u - su / 2, u + su / 2, yT - 0.8, yT, w - sw / 2, w + sw / 2, flip ? C.LBG : C.DBG, tint(c), true);
        studGrid(c, F, u - su / 2, u + su / 2, w - sw / 2, w + sw / 2, yT - 0.8, flip ? C.LBG : C.DBG, true);
      } else if (r < 0.27) {
        // vent grille: slats on a base plate
        box(c, 'box', F, u - su / 2, u + su / 2, yT - 0.8, yT, w - sw / 2, w + sw / 2, C.BLACK, 1, true);
        for (let s = w - sw / 2 + 0.4; s + 0.6 < w + sw / 2; s += 1.2) box(c, 'mbox', F, u - su / 2 + 0.3, u + su / 2 - 0.3, yT - 1.6, yT - 0.8, s, s + 0.6, C.GUN, 1, true);
      } else if (r < 0.31) {
        const d = Math.min(su, sw);
        kit.add('dome', F, u, yT, w, d, d * 0.5, d, C.LBG, tint(c), Q_DOWN);
      } else {
        const h = 0.8 * (1 + Math.floor(rng() * 5));
        box(c, 'bev', F, u - su / 2 + 0.1, u + su / 2 - 0.1, yT - h, yT, w - sw / 2 + 0.1, w + sw / 2 - 0.1, col, tint(c), true);
        if (rng() < 0.35 && h <= 3.2 && su > 2.5 && sw > 2.5) {
          const h2 = 0.8 * (1 + Math.floor(rng() * 3));
          box(c, 'bev', F, u - su * 0.3, u + su * 0.3, yT - h - h2, yT - h, w - sw * 0.3, w + sw * 0.3, pickGreeble(rng), tint(c), true);
        } else if (!ceiling && rng() < 0.3 && c.studs > 300) {
          studGrid(c, F, u - su / 2, u + su / 2, w - sw / 2, w + sw / 2, yT - h, col, true);
        }
      }
    }
  }
}

// ---------------------------------------------------------------------------------------------
// Pylons
// ---------------------------------------------------------------------------------------------
function columnEnds(c: Ctx, F: THREE.Matrix4, cu: number, cw: number, hw: number): void {
  box(c, 'box', F, cu - hw, cu + hw, -SEAM_H, -SEAM_H + 2.4, cw - hw, cw + hw, C.DBG, tint(c));
  box(c, 'box', F, cu - hw + 1, cu + hw - 1, -SEAM_H + 2.4, -SEAM_H + 3.2, cw - hw + 1, cw + hw - 1, C.LBG, tint(c));
  box(c, 'box', F, cu - hw, cu + hw, SEAM_H - 2.4, SEAM_H, cw - hw, cw + hw, C.DBG, tint(c), true);
  box(c, 'box', F, cu - hw + 1, cu + hw - 1, SEAM_H - 3.2, SEAM_H - 2.4, cw - hw + 1, cw + hw - 1, C.LBG, tint(c), true);
}

function buildLanePylon(c: Ctx, f: number, s: number, d: number): void {
  const F = c.fr[0][f];
  const cu = PYLON_OFF * s;
  const cw = d;
  const yA = -SEAM_H + 3.2;
  const yB = SEAM_H - 3.2;
  columnEnds(c, F, cu, cw, PYLON_HW);
  box(c, 'box', F, cu - 10, cu + 10, yA, yB, cw - 10, cw + 10, C.BLACK, 1);
  const laneDir = s > 0 ? 3 : 1;
  const outDir = s > 0 ? 1 : 3;
  for (let dir = 0; dir < 4; dir++) {
    if (dir === laneDir) {
      // Lane face: light frame carrying the vertical ember strip.
      faceBox(c, 'boxC', F, cu, cw, 10, dir, -2.8, 2.8, -20.8, 20.8, 0, 0.8, C.LBG, tint(c));
      faceBox(c, 'strip', F, cu, cw, 10, dir, -1.2, 1.2, -18.4, 18.4, 0.8, 1.6, C.E_ORANGE, 1);
      faceBox(c, 'boxC', F, cu, cw, 10, dir, -9.2, -3.6, -21.2, 21.2, 0, 0.6, C.DBG, tint(c));
      faceBox(c, 'boxC', F, cu, cw, 10, dir, 3.6, 9.2, -21.2, 21.2, 0, 0.6, C.DBG, tint(c));
      continue;
    }
    const metal = c.rng() < 0.35;
    faceBox(c, metal ? 'mbox' : 'boxC', F, cu, cw, 10, dir, -9.2, -1.2, -21.2, 21.2, 0, 0.6, metal ? C.GUN : C.DBG, tint(c));
    faceBox(c, 'boxC', F, cu, cw, 10, dir, 1.2, 9.2, -21.2, 21.2, 0, 0.6, C.DBG, tint(c));
    faceBox(c, 'boxC', F, cu, cw, 10, dir, -10.4, 10.4, 15.2, 16.8, 0, 1.0, C.RED, tint(c));
    faceBox(c, 'boxC', F, cu, cw, 10, dir, -10.4, 10.4, -16.8, -15.2, 0, 1.0, C.RED, tint(c));
    if (dir === 0 || dir === outDir) {
      for (let k = 0; k < 4; k++) faceQuad(c, 'win', F, cu, cw, 10, dir, 0, -11 + k * 6, 0.35, 0.8, 1.6, C.E_ORANGE, 0.85);
    }
  }
}

function buildMegaPylon(c: Ctx, f: number): void {
  const F = c.fr[0][f];
  const cu = MEGA_XZ;
  const cw = MEGA_XZ;
  const yA = -SEAM_H + 3.2;
  const yB = SEAM_H - 3.2;
  columnEnds(c, F, cu, cw, MEGA_HW);
  box(c, 'box', F, cu - 30, cu + 30, yA, yB, cw - 30, cw + 30, C.BLACK, 1);
  for (const su of [-1, 1]) {
    for (const sw of [-1, 1]) {
      const u0 = su > 0 ? cu + 26.6 : cu - 34, w0 = sw > 0 ? cw + 26.6 : cw - 34;
      box(c, 'box', F, u0, u0 + 7.4, yA, yB, w0, w0 + 7.4, C.LBG, tint(c));
      box(c, 'boxC', F, u0 - 0.4, u0 + 7.8, 12, 14.4, w0 - 0.4, w0 + 7.8, C.RED, tint(c));
    }
  }
  for (let dir = 0; dir < 4; dir++) {
    faceBox(c, 'boxC', F, cu, cw, 30, dir, -1.6, 1.6, yA, yB, 0, 1.4, C.RED, tint(c));
    faceBox(c, 'mbox', F, cu, cw, 30, dir, -25.6, -19.2, yA + 1, yB - 1, 0, 0.8, C.GUN, tint(c));
    faceBox(c, 'mbox', F, cu, cw, 30, dir, 19.2, 25.6, yA + 1, yB - 1, 0, 0.8, C.GUN, tint(c));
    faceBox(c, 'strip', F, cu, cw, 30, dir, -18.4, -3.2, -0.6, 0.6, 0, 1.0, C.E_ORANGE, 0.9);
    faceBox(c, 'strip', F, cu, cw, 30, dir, 3.2, 18.4, -0.6, 0.6, 0, 1.0, C.E_ORANGE, 0.9);
    for (const y of [-17.6, -11.2, -5.6, 3.2, 8.8, 15.2]) {
      faceBox(c, 'boxC', F, cu, cw, 30, dir, -17.6, -3.6, y - 0.8, y, 0, 0.8, C.DBG, tint(c));
      faceBox(c, 'boxC', F, cu, cw, 30, dir, 3.6, 17.6, y - 0.8, y, 0, 0.8, C.DBG, tint(c));
      for (const t of [-15.2, -11.2, -7.2, 7.2, 11.2, 15.2]) {
        if (c.rng() < 0.85) {
          const [col, tn] = emberPick(c.rng);
          faceQuad(c, 'win', F, cu, cw, 30, dir, t, y + 0.6, 0.35, 1.6, 1.6, col, tn);
        }
      }
    }
  }
}

// ---------------------------------------------------------------------------------------------
// Core chamber, cage and crown
// ---------------------------------------------------------------------------------------------
function buildChamber(c: Ctx, flip: boolean): void {
  ring(c, 'boxC', flip, 62, 50, 38, 58, C.BLACK);
  ring(c, 'boxC', flip, 50, 38, 50, 58, C.DBG);
  const F0 = c.fr[flip ? 1 : 0][0];
  c.kit.add('boxC', F0, 0, 58, 0, 124, 26, 124, C.BLACK, 1);
  // Inner walls of the three tiers, each with a ring of chasing light near its lower lip.
  const tiers = [
    { h: 62, y0: 26, y1: 38 },
    { h: 50, y0: 38, y1: 50 },
    { h: 38, y0: 50, y1: 58 },
  ];
  for (const tr of tiers) {
    for (let dir = 0; dir < 4; dir++) {
      faceBox(c, 'strip', F0, 0, 0, -tr.h, dir, -tr.h + 3, tr.h - 3, tr.y0 + 1.0, tr.y0 + 2.2, 0, 0.8, C.E_ORANGE, 1.1);
      const n = Math.round((2 * tr.h) / 10);
      for (let k = 0; k <= n; k++) {
        const t = -tr.h + 3 + ((2 * tr.h - 6) * k) / n;
        faceBox(c, k % 2 ? 'mbox' : 'boxC', F0, 0, 0, -tr.h, dir, t - 1.2, t + 1.2, tr.y0 + 2.6, tr.y1 - 0.4, 0, 1.6, k % 2 ? C.GUN : C.DBG, tint(c));
      }
    }
  }
  // Ledges facing the core: a band of studs and small hanging blocks.
  for (let f = 0; f < 4; f++) {
    const F = c.fr[flip ? 1 : 0][f];
    for (const [a, b] of segs(-50, 62, 14)) box(c, 'box', F, a + 0.2, b - 0.2, 36.8, 38, 52, 60, c.rng() < 0.5 ? C.BLACK : C.GUN, tint(c), true);
    for (const [a, b] of segs(-38, 50, 11)) box(c, 'box', F, a + 0.2, b - 0.2, 48.8, 50, 40, 48, C.DBG, tint(c), true);
  }
}

function addOriented(
  c: Ctx,
  key: string,
  cx: number,
  cy: number,
  cz: number,
  ax: THREE.Vector3,
  ay: THREE.Vector3,
  az: THREE.Vector3,
  sx: number,
  sy: number,
  sz: number,
  col: THREE.Color,
  t = 1,
): number {
  const K = c.K;
  const m = new THREE.Matrix4().makeBasis(ax, ay, az);
  m.scale(new THREE.Vector3(sx * K, sy * K, sz * K));
  m.setPosition((cx - (ay.x * sy) / 2) * K, (cy - (ay.y * sy) / 2) * K, (cz - (ay.z * sy) / 2) * K);
  return c.kit.addMatrix(key, m, col, t);
}

function buildCage(c: Ctx): void {
  const R = CAGE_R;
  const th0 = (-70 * Math.PI) / 180;
  const th1 = (70 * Math.PI) / 180;
  const N = 10;
  for (let k = 0; k < 8; k++) {
    const ph = (k * Math.PI) / 4 + Math.PI / 8;
    const cp = Math.cos(ph), sp = Math.sin(ph);
    for (let j = 0; j < N; j++) {
      const ta = th0 + ((th1 - th0) * j) / N;
      const tb = th0 + ((th1 - th0) * (j + 1)) / N;
      const tm = (ta + tb) / 2;
      const ay = new THREE.Vector3(-Math.sin(tm) * cp, Math.cos(tm), -Math.sin(tm) * sp);
      const az = new THREE.Vector3(Math.cos(tm) * cp, Math.sin(tm), Math.cos(tm) * sp);
      const ax = new THREE.Vector3().crossVectors(ay, az);
      const len = R * (tb - ta) + 0.5;
      addOriented(c, 'mbox', R * az.x, R * az.y, R * az.z, ax, ay, az, 2.4, len, 2.0, j % 2 ? C.DBG : C.GUN, tint(c));
    }
    // Clamp from the core to the rib at the equator.
    const ay = new THREE.Vector3(cp, 0, sp);
    const az = new THREE.Vector3(0, 1, 0);
    const ax = new THREE.Vector3().crossVectors(ay, az);
    addOriented(c, 'boxC', 25.5 * cp, 0, 25.5 * sp, ax, ay, az, 3.2, 8.4, 3.2, C.RED, 1);
  }
  // Latitude rings and the equator ring with ember lamps.
  for (const lat of [-38, 0, 38]) {
    const tr = (lat * Math.PI) / 180;
    const rr = R * Math.cos(tr) + (lat === 0 ? 0.6 : 0);
    const yy = R * Math.sin(tr);
    const n = 16;
    for (let k = 0; k < n; k++) {
      const ps = ((k + 0.5) / n) * Math.PI * 2;
      const ay = new THREE.Vector3(-Math.sin(ps), 0, Math.cos(ps));
      const az = new THREE.Vector3(Math.cos(ps), 0, Math.sin(ps));
      const ax = new THREE.Vector3().crossVectors(ay, az);
      const len = (2 * Math.PI * rr) / n + 0.3;
      addOriented(c, 'mbox', rr * az.x, yy, rr * az.z, ax, ay, az, 1.6, len, 1.6, C.GUN, tint(c));
      if (lat === 0 && k % 2 === 0) addOriented(c, 'ebox', (rr + 1.0) * az.x, yy, (rr + 1.0) * az.z, ax, ay, az, 1.0, 1.4, 0.6, C.E_GOLD, 1);
    }
  }
  // Pole collars and the columns that hang the cage from the chamber roofs.
  for (const flip of [false, true]) {
    const F0 = c.fr[flip ? 1 : 0][0];
    c.kit.add('mcyl', F0, 0, 26.6, 0, 22, 3.6, 22, C.GUN, 1);
    c.kit.add('cyl', F0, 0, 30.2, 0, 12, 27.8, 12, C.DBG, 1);
    c.kit.add('cyl', F0, 0, 38, 0, 15, 1.6, 15, C.RED, 1);
    c.kit.add('cyl', F0, 0, 48, 0, 15, 1.6, 15, C.RED, 1);
  }
}

interface CrownOut {
  dish: THREE.Vector3;
  rim: THREE.Vector3[];
  focal: THREE.Vector3;
}

function buildCrown(c: Ctx, hull: THREE.Material, meshes: THREE.Mesh[]): CrownOut {
  const K = c.K;
  // Dish on top of the upper tier (concave, facing up).
  const top = CROWN[1].y1;
  const db = new GeometryBuffer();
  appendDish(db, 22, 6, 28, 1);
  const tmp = new GeometryBuffer();
  tmp.appendTransformed(db, new THREE.Matrix4().makeScale(K, K, K).setPosition(0, top * K, 0), 1);
  for (let i = 0; i < tmp.colors.length; i += 3) {
    tmp.colors[i] *= C.DBG.r;
    tmp.colors[i + 1] *= C.DBG.g;
    tmp.colors[i + 2] *= C.DBG.b;
  }
  const dishMesh = new THREE.Mesh(tmp.toBufferGeometry(true), hull);
  dishMesh.name = 'Citadel_SiegeDish';
  meshes.push(dishMesh);
  c.kit.recordWorldBox(new THREE.Box3(new THREE.Vector3(-22 * K, top * K, -22 * K), new THREE.Vector3(22 * K, (top + 6) * K, 22 * K)));
  const F0 = c.fr[0][0];
  // Ring of studs on the dish lip and the central emitter.
  c.kit.add('mcyl', F0, 0, top + 1.2, 0, 4.8, 5.2, 4.8, C.GUN, 1);
  c.kit.add('cyl', F0, 0, top + 4.4, 0, 7, 1.2, 7, C.RED, 1);
  c.kit.add('emit', F0, 0, top + 5.6, 0, 3.2, 3.2, 3.2, C.E_ORANGE, 1);
  // Eight prongs leaning in over the dish; the rim emitters sit on their tips.
  const rim: THREE.Vector3[] = [];
  const bases: Array<[number, number]> = [
    [30, 30], [0, 30], [-30, 30], [-30, 0], [-30, -30], [0, -30], [30, -30], [30, 0],
  ];
  const yBase = CROWN[0].y1;
  const yTip = 416;
  for (const [bx, bz] of bases) {
    const ps = Math.atan2(bz, bx);
    const tr = bx !== 0 && bz !== 0 ? 28 : 22;
    const tip = new THREE.Vector3(tr * Math.cos(ps), yTip, tr * Math.sin(ps));
    const base = new THREE.Vector3(bx, yBase, bz);
    const dirv = tip.clone().sub(base);
    const L = dirv.length();
    const ay = dirv.normalize();
    const radial = new THREE.Vector3(Math.cos(ps), 0, Math.sin(ps));
    const az = radial.clone().addScaledVector(ay, -radial.dot(ay)).normalize();
    const ax = new THREE.Vector3().crossVectors(ay, az);
    const sizes = [5.6, 4.8, 4.0, 3.2];
    const cols = [C.BLACK, C.RED, C.BLACK, C.DBG];
    for (let k = 0; k < 4; k++) {
      const p = base.clone().addScaledVector(ay, (L * (k + 0.5)) / 4);
      addOriented(c, 'boxC', p.x, p.y, p.z, ax, ay, az, sizes[k], L / 4 + 0.8, sizes[k], cols[k], tint(c));
    }
    // a light spur on the outer side of each prong
    const sp = base.clone().addScaledVector(ay, L * 0.45).addScaledVector(az, 2.4);
    addOriented(c, 'boxC', sp.x, sp.y, sp.z, ax, ay, az, 2.0, L * 0.4, 1.6, C.LBG, 1);
    const tipC = base.clone().addScaledVector(ay, L + 1.2);
    addOriented(c, 'emit', tipC.x, tipC.y, tipC.z, ax, ay, az, 3.2, 3.2, 3.2, C.E_ORANGE, 1);
    rim.push(tipC.clone().multiplyScalar(K));
    // prong foot on the tread
    box(c, 'box', F0, bx - 3.6, bx + 3.6, yBase, yBase + 1.6, bz - 3.6, bz + 3.6, C.DBG, 1);
  }
  return {
    dish: new THREE.Vector3(0, 400 * K, 0),
    rim,
    focal: new THREE.Vector3(0, 445 * K, 0),
  };
}

/** Lower tip: a sensor spire hanging below the lower crown tiers, with fins and tines. */
function buildSpire(c: Ctx): void {
  const F0 = c.fr[1][0];
  const y = CROWN[1].y1;
  c.kit.add('cyl', F0, 0, y, 0, 32, 3.2, 32, C.DBG, 1);
  c.kit.add('cyl', F0, 0, y + 3.2, 0, 24, 4.8, 24, C.BLACK, 1);
  c.kit.add('mcyl', F0, 0, y + 8, 0, 16, 6, 16, C.GUN, 1);
  c.kit.add('cyl', F0, 0, y + 14, 0, 8.8, 5.2, 8.8, C.RED, 1);
  c.kit.add('mcyl', F0, 0, y + 19.2, 0, 4, 3.6, 4, C.SILVER, 1);
  c.kit.add('ebox', F0, 0, y + 22.8, 0, 1.6, 1.2, 1.6, C.E_RED, 1.4);
  for (let f = 0; f < 4; f++) {
    const F = c.fr[1][f];
    box(c, 'boxC', F, -0.8, 0.8, y, y + 12, 6, 18, C.DBG, 1);
    box(c, 'boxC', F, -1.0, 1.0, y + 12, y + 13.6, 6, 12, C.RED, 1);
    c.kit.add('ebox', F, 0, y + 9, 18.2, 1.0, 1.0, 0.8, C.E_RED, 1);
  }
  const yA = CROWN[0].y1;
  const bases: Array<[number, number]> = [
    [30, 30], [0, 30], [-30, 30], [-30, 0], [-30, -30], [0, -30], [30, -30], [30, 0],
  ];
  for (const [bx, bz] of bases) {
    box(c, 'box', F0, bx - 2.4, bx + 2.4, yA, yA + 2.4, bz - 2.4, bz + 2.4, C.DBG, 1);
    c.kit.add('mcyl', F0, bx, yA + 2.4, bz, 1.0, 14, 1.0, C.SILVER, 1);
    c.kit.add('ebox', F0, bx, yA + 16.4, bz, 1.2, 1.2, 1.2, C.E_RED, 1.1);
  }
}

// ---------------------------------------------------------------------------------------------
// Turrets, defence nodes and the lower lane-mouth hangars
// ---------------------------------------------------------------------------------------------
function buildTurret(c: Ctx, T: THREE.Matrix4): void {
  const k = c.kit;
  k.add('box', T, 0, 0, 0, 10, 1.6, 10, C.DBG, 1);
  k.add('mcyl', T, 0, 1.6, 0, 8.4, 1.2, 8.4, C.GUN, 1);
  k.add('box', T, 0, 2.8, -0.8, 7.2, 3.2, 8, C.BLACK, 1);
  k.add('boxC', T, 4.2, 3.2, -0.8, 1.2, 2.4, 6, C.RED, 1);
  k.add('boxC', T, -4.2, 3.2, -0.8, 1.2, 2.4, 6, C.RED, 1);
  k.add('slope', T, 0, 2.8, 4.8, 7.2, 2.4, 3.2, C.DBG, 1, Q_YPI);
  k.add('box', T, 0, 6.0, -1.2, 6.4, 0.8, 6.4, C.LBG, 1);
  for (const sx of [-2, 2]) for (const sz of [-3.2, 0.8]) k.add('stud', T, sx, 6.8, sz, STUD_D, STUD_H, STUD_D, C.LBG, 1);
  for (const sx of [-1.8, 1.8]) {
    k.add('mcyl', T, sx, 4.4, 2.0, 1.2, 10, 1.2, C.GUN, 1, Q_XP90);
    k.add('mbox', T, sx, 3.5, 12.4, 1.8, 1.8, 1.6, C.GUN, 1);
  }
  k.add('win', T, 0, 5.3, 3.3, 4.8, 0.6, 1, C.E_RED, 1.2);
}

/**
 * Shield towers. All four stand on the face that looks toward the Aurora fleet (+Z), flanking the
 * lane mouth: the inner pair above the seam and the outer pair below it. `x` is the tower's place
 * along that face in world terms.
 */
const NODE_SITES = [
  { x: -190, lower: true, name: 'Shield Tower Alpha' },
  { x: -70, lower: false, name: 'Shield Tower Beta' },
  { x: 70, lower: false, name: 'Shield Tower Gamma' },
  { x: 190, lower: true, name: 'Shield Tower Delta' },
];
/** A tower's centre height on its face, and how far its beacon and its hit point stand off the face. */
const NODE_Y = 60;
const NODE_BEACON_OUT = 12.2;
const NODE_HIT_OUT = 8;

/** One shield tower in face frame `F`, centred `u` along the face. Its back plate covers the face detail behind it. */
function buildNode(c: Ctx, F: THREE.Matrix4, u: number): void {
  const hw = STEP_HW[0];
  wbox(c, 'boxC', F, u - 14, u + 14, 38, 82, hw - 0.4, hw + 4.4, C.DBG, 1);
  wbox(c, 'boxC', F, u - 9, u + 9, 42, 78, hw + 2.4, hw + 9, C.BLACK, 1);
  for (const s of [-1, 1]) {
    wbox(c, 'boxC', F, u + (s > 0 ? 9 : -11.4), u + (s > 0 ? 11.4 : -9), 40, 80, hw + 2.4, hw + 11, C.LBG, 1);
    wbox(c, 'boxC', F, u + (s > 0 ? 9.6 : -10.8), u + (s > 0 ? 10.8 : -9.6), 80, 82.4, hw + 4, hw + 11, C.RED, 1);
  }
  wbox(c, 'boxC', F, u - 9.4, u + 9.4, 74, 76.4, hw + 2.4, hw + 9.6, C.RED, 1);
  wbox(c, 'boxC', F, u - 9.4, u + 9.4, 43.6, 46, hw + 2.4, hw + 9.6, C.RED, 1);
  c.kit.add('mcyl', F, u, NODE_Y, hw + 9, 14, 3.2, 14, C.GUN, 1, Q_XP90);
  for (const s of [-1, 1]) {
    for (let k = 0; k < 3; k++) c.kit.add('win', F, u + 5.6 * s, 49 + k * 3.2, hw + 9.35, 1.6, 1.6, 1, C.E_ORANGE, 1);
    for (let k = 0; k < 3; k++) c.kit.add('win', F, u + 5.6 * s, 65 + k * 3.2, hw + 9.35, 1.6, 1.6, 1, C.E_ORANGE, 1);
  }
}

/** A lit, slatted gate in the centre of a first-step face. One stands above and one below every lane mouth. */
function buildHangar(c: Ctx, F: THREE.Matrix4): void {
  const hw = STEP_HW[0];
  wbox(c, 'boxC', F, -17, 17, 76.8, 79.2, hw - 0.4, hw + 2.4, C.LBG, 1);
  wbox(c, 'boxC', F, -17, 17, 31.2, 33.6, hw - 0.4, hw + 2.4, C.LBG, 1);
  wbox(c, 'boxC', F, -17, -14.6, 33.6, 76.8, hw - 0.4, hw + 2.4, C.LBG, 1);
  wbox(c, 'boxC', F, 14.6, 17, 33.6, 76.8, hw - 0.4, hw + 2.4, C.LBG, 1);
  wbox(c, 'boxC', F, -17.4, 17.4, 79.2, 80.8, hw - 0.4, hw + 2.8, C.RED, 1);
  for (let k = 0; k < 7; k++) c.kit.add('win', F, 0, 37 + k * 5.8, hw + 0.4, 24, 0.8, 1, C.E_GOLD, 0.7 + 0.05 * k);
}

// ---------------------------------------------------------------------------------------------
// Reactor core, halo and shield shaders
// ---------------------------------------------------------------------------------------------
const HALO_R1 = 36;
const HALO_R1_EXPOSED = 56;
const CORE_LIGHT_I = 2.5;
const CORE_LIGHT_I_EXPOSED = 3.8;

const CORE_VERT = /* glsl */ `
varying vec3 vN;
varying vec3 vVd;
varying vec3 vObj;
void main() {
  vObj = position;
  vec4 mv = modelViewMatrix * vec4( position, 1.0 );
  vN = normalize( normalMatrix * normal );
  vVd = normalize( -mv.xyz );
  gl_Position = projectionMatrix * mv;
}
`;

const NOISE = /* glsl */ `
float cHash( vec3 p ) {
  p = fract( p * 0.3183099 + 0.1 );
  p *= 17.0;
  return fract( p.x * p.y * p.z * ( p.x + p.y + p.z ) );
}
float cNoise( vec3 x ) {
  vec3 i = floor( x );
  vec3 f = fract( x );
  f = f * f * ( 3.0 - 2.0 * f );
  return mix(
    mix( mix( cHash( i ), cHash( i + vec3( 1, 0, 0 ) ), f.x ), mix( cHash( i + vec3( 0, 1, 0 ) ), cHash( i + vec3( 1, 1, 0 ) ), f.x ), f.y ),
    mix( mix( cHash( i + vec3( 0, 0, 1 ) ), cHash( i + vec3( 1, 0, 1 ) ), f.x ), mix( cHash( i + vec3( 0, 1, 1 ) ), cHash( i + vec3( 1, 1, 1 ) ), f.x ), f.y ),
    f.z );
}
`;

const CORE_FRAG = /* glsl */ `
uniform float uTime;
uniform float uHeat;
uniform float uR;
varying vec3 vN;
varying vec3 vVd;
varying vec3 vObj;
${NOISE}
void main() {
  float f = clamp( dot( normalize( vN ), normalize( vVd ) ), 0.0, 1.0 );
  vec3 p = vObj / uR;
  float n = cNoise( p * 3.2 + vec3( 0.0, uTime * 0.7, 0.0 ) ) * 0.6 + cNoise( p * 7.5 - vec3( uTime * 1.1, 0.0, uTime * 0.4 ) ) * 0.4;
  // brick courses glowing through the plasma
  float lat = asin( clamp( p.y, -1.0, 1.0 ) );
  float lon = atan( p.z, p.x );
  float row = lat * 7.0;
  float col = lon * 9.0 / 3.14159 + mod( floor( row ), 2.0 ) * 0.5;
  vec2 cell = abs( fract( vec2( col, row ) ) - 0.5 );
  float seam = smoothstep( 0.43, 0.5, max( cell.x, cell.y ) );
  vec3 hot = vec3( 2.05, 0.74, 0.16 );
  vec3 rim = vec3( 2.0, 0.34, 0.04 );
  vec3 c = mix( rim, hot, smoothstep( 0.12, 1.0, f ) );
  c *= 0.7 + 0.55 * n;
  c *= 1.0 - 0.55 * seam;
  gl_FragColor = vec4( c * uHeat, 1.0 );
}
`;

const HALO_VERT = /* glsl */ `
varying vec3 vPosV;
varying vec3 vCenV;
void main() {
  vec4 mv = modelViewMatrix * vec4( position, 1.0 );
  vPosV = mv.xyz;
  vCenV = ( modelViewMatrix * vec4( 0.0, 0.0, 0.0, 1.0 ) ).xyz;
  gl_Position = projectionMatrix * mv;
}
`;

const HALO_FRAG = /* glsl */ `
uniform float uGlow;
uniform float uR0;
uniform float uR1;
varying vec3 vPosV;
varying vec3 vCenV;
void main() {
  vec3 rd = normalize( vPosV );
  float t = dot( vCenV, rd );
  float d = length( vCenV - rd * t );
  float g = clamp( ( uR1 - d ) / ( uR1 - uR0 ), 0.0, 1.0 );
  g = g * g * ( 3.0 - 2.0 * g );
  g = pow( g, 2.2 );
  gl_FragColor = vec4( vec3( 1.0, 0.3, 0.05 ) * g * uGlow, 1.0 );
}
`;

const SHIELD_FRAG = /* glsl */ `
uniform float uTime;
uniform float uAlpha;
varying vec3 vN;
varying vec3 vVd;
varying vec3 vObj;
${NOISE}
void main() {
  float fr = 1.0 - abs( dot( normalize( vN ), normalize( vVd ) ) );
  float fres = pow( fr, 2.4 );
  vec3 p = normalize( vObj );
  float lat = asin( clamp( p.y, -1.0, 1.0 ) );
  float lon = atan( p.z, p.x );
  float row = ( lat / 3.14159 + 0.5 ) * 20.0;
  float col = ( lon / 6.28318 + 0.5 ) * 40.0 + mod( floor( row ), 2.0 ) * 0.5;
  vec2 cell = abs( fract( vec2( col, row ) ) - 0.5 );
  float line = smoothstep( 0.42, 0.5, max( cell.x, cell.y ) );
  float h = cHash( vec3( floor( col ), floor( row ), 3.0 ) );
  float sweep = exp( -pow( ( p.y - ( fract( uTime * 0.3 ) * 2.6 - 1.3 ) ) * 4.5, 2.0 ) );
  float spark = step( 0.965, fract( h * 17.0 + uTime * 0.45 ) );
  float shim = 0.75 + 0.25 * cNoise( p * 6.0 + vec3( uTime * 0.8 ) );
  float I = fres * 0.46 * shim + line * ( 0.035 + 0.3 * fres ) + sweep * 0.14 * ( 0.3 + line ) + spark * 0.26 + 0.006;
  gl_FragColor = vec4( vec3( 1.0, 0.16, 0.05 ) * I * uAlpha, 1.0 );
}
`;

// ---------------------------------------------------------------------------------------------
// Builder
// ---------------------------------------------------------------------------------------------
export function buildCitadel(radius = 420): CitadelHandle {
  const K = radius / 420;
  const root = new THREE.Group();
  root.name = 'ObsidianCitadel';
  const uniqueMats: THREE.Material[] = [];

  const shared: SharedUniforms = {
    uTime: { value: 0 },
    uCK: { value: K },
    uCoreColor: { value: new THREE.Color(1.0, 0.33, 0.08) },
    uCoreI: { value: CORE_LIGHT_I },
    uCoreR: { value: 92 * K },
  };

  const hullMat = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.5, metalness: 0, vertexColors: true, envMapIntensity: 0.5 });
  patchStation(hullMat, shared, 'citadel-hull');
  const metalMat = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.34, metalness: 0.7, vertexColors: true, envMapIntensity: 0.8 });
  patchStation(metalMat, shared, 'citadel-metal');
  const emberMat = new THREE.MeshStandardMaterial({ color: 0x2a1206, emissive: 0xff7424, emissiveIntensity: 2.5, roughness: 0.35, vertexColors: true });
  patchEmber(emberMat, shared, 'citadel-ember');
  const stripMat = new THREE.MeshStandardMaterial({ color: 0x2a0d05, emissive: 0xff5c18, emissiveIntensity: 3.4, roughness: 0.4, vertexColors: true });
  patchStrip(stripMat, shared, 'citadel-strip');
  const emitMat = new THREE.MeshStandardMaterial({ color: 0x3a0c06, emissive: 0xff4a14, emissiveIntensity: 3.2, roughness: 0.3, vertexColors: true });
  uniqueMats.push(hullMat, metalMat, emberMat, stripMat, emitMat);

  const kit = new Kit();
  kit.define('boxC', 'Citadel_Bricks', boxProto(true), hullMat);
  kit.define('box', 'Citadel_Plates', boxProto(false), hullMat);
  kit.define('bev', 'Citadel_Greebles', boxProto(false, 0.07), hullMat);
  kit.define('mbox', 'Citadel_MetalBricks', boxProto(true), metalMat);
  kit.define('mboxO', 'Citadel_MetalPlates', boxProto(false), metalMat);
  kit.define('stud', 'Citadel_Studs', studProto(6), hullMat);
  kit.define('slope', 'Citadel_Slopes', slopeProto(), hullMat);
  kit.define('cyl', 'Citadel_RoundBricks', cylProto(10), hullMat);
  kit.define('mcyl', 'Citadel_Conduits', cylProto(10), metalMat);
  kit.define('dome', 'Citadel_Domes', domeProto(), hullMat);
  kit.define('win', 'Citadel_EmberWindows', quadProto(), emberMat);
  kit.define('ebox', 'Citadel_EmberLamps', boxProto(true), emberMat);
  kit.define('strip', 'Citadel_LightStrips', boxProto(false), stripMat);
  kit.define('emit', 'Citadel_SiegeEmitters', boxProto(true), emitMat);

  const c: Ctx = { kit, rng: makeRng(0x5eed42), K, fr: makeFrames(K), studs: 3500 };
  const extraMeshes: THREE.Mesh[] = [];

  // Seam first: it is the hero set and gets first claim on the stud budget.
  c.rng = makeRng(901);
  buildSeamSurface(c, true);
  c.rng = makeRng(902);
  buildSeamSurface(c, false);
  c.rng = makeRng(903);
  const pylons: Array<{ x: number; z: number; halfWidth: number }> = [];
  for (let f = 0; f < 4; f++) {
    for (const s of [-1, 1]) {
      for (const d of PYLON_D) {
        buildLanePylon(c, f, s, d);
        const p = new THREE.Vector3(PYLON_OFF * s, 0, d).applyMatrix4(c.fr[0][f]);
        pylons.push({ x: round3(p.x), z: round3(p.z), halfWidth: PYLON_HW * K });
      }
    }
  }
  for (let f = 0; f < 4; f++) {
    buildMegaPylon(c, f);
    const p = new THREE.Vector3(MEGA_XZ, 0, MEGA_XZ).applyMatrix4(c.fr[0][f]);
    pylons.push({ x: round3(p.x), z: round3(p.z), halfWidth: MEGA_HW * K });
  }
  c.rng = makeRng(904);
  buildChamber(c, false);
  buildChamber(c, true);
  buildCage(c);
  c.rng = makeRng(1001);
  buildPyramid(c, false);
  c.rng = makeRng(2002);
  buildPyramid(c, true);
  c.rng = makeRng(3003);
  const crown = buildCrown(c, hullMat, extraMeshes);
  buildSpire(c);
  for (let f = 0; f < 4; f++) {
    buildHangar(c, c.fr[1][f]);
    buildHangar(c, c.fr[0][f]);
  }

  // ---- Turrets: on the tread corners of two steps per pyramid. Each one's parts are recorded
  // so a destroyed turret can collapse its instances when the game hides its proxy group.
  interface Proxy {
    group: THREE.Group;
    refs: Array<[string, number]>;
    shown: boolean;
  }
  const proxies: Proxy[] = [];
  const turretSubsystems: SubsystemHandle[] = [];
  let tIdx = 0;
  for (const flip of [false, true]) {
    const steps = flip ? TURRET_STEPS_LOWER : TURRET_STEPS_UPPER;
    for (const i of steps) {
      const hw = STEP_HW[i];
      const hwN = STEP_HW[i + 1];
      const yT = STEP_Y[i + 1];
      const tu = (hw + hwN) / 2 - 3;
      for (let f = 0; f < 4; f++) {
        const P = new THREE.Vector3(tu, yT, tu).applyMatrix4(c.fr[flip ? 1 : 0][f]);
        const yaw = Math.atan2(P.x, P.z);
        const T = new THREE.Matrix4().makeTranslation(P.x, P.y, P.z);
        T.multiply(new THREE.Matrix4().makeRotationY(yaw));
        if (flip) T.multiply(new THREE.Matrix4().makeRotationZ(Math.PI));
        T.multiply(new THREE.Matrix4().makeScale(K, K, K));
        kit.capture = [];
        buildTurret(c, T);
        const refs = kit.capture;
        kit.capture = null;
        const up = new THREE.Vector3(0, flip ? -1 : 1, 0);
        const out = new THREE.Vector3(Math.sin(yaw), 0, Math.cos(yaw));
        const hit = P.clone().addScaledVector(up, 6 * K);
        const group = new THREE.Group();
        group.name = `CitadelTurret_${tIdx}`;
        root.add(group);
        proxies.push({ group, refs, shown: true });
        turretSubsystems.push({
          id: `citadel_turret_${tIdx}`,
          name: `Ledge Heavy Cannon #${tIdx + 1}`,
          kind: 'turret',
          faction: 'dark',
          parentId: 'citadel',
          mesh: group,
          localPosition: hit,
          worldPosition: hit.clone(),
          radius: 18 * K,
          hp: 300,
          maxHp: 300,
          destroyed: false,
          brickColors: [getBrickHex('DARK_BLUISH_GRAY'), getBrickHex('BLACK'), getBrickHex('DARK_RED'), getBrickHex('GUNMETAL')],
          muzzleOffset: up.clone().multiplyScalar(4.4 * K).addScaledVector(out, 14 * K),
        });
        tIdx++;
      }
    }
  }

  // ---- Defence nodes: the four shield towers, all on the fleet-facing face (see NODE_SITES).
  const defenseNodes: SubsystemHandle[] = [];
  const beaconMats: THREE.MeshStandardMaterial[] = [];
  // Flanking strips that point the way into each lane.
  for (let f = 0; f < 4; f++) {
    for (const s of [-1, 1]) box(c, 'strip', c.fr[0][f], 17 * s - 0.6, 17 * s + 0.6, 34, 80, STEP_HW[0], STEP_HW[0] + 1.2, C.E_ORANGE, 1);
  }
  NODE_SITES.forEach((site, n) => {
    // The lower pyramid's frame is the upper one turned half a turn about Z, so its `u` runs the other way.
    const F = c.fr[site.lower ? 1 : 0][0];
    const u = site.lower ? -site.x : site.x;
    kit.capture = [];
    buildNode(c, F, u);
    const refs = kit.capture;
    kit.capture = null;
    const group = new THREE.Group();
    group.name = `CitadelDefenseNode_${n}`;
    root.add(group);
    proxies.push({ group, refs, shown: true });
    const beaconMat = new THREE.MeshStandardMaterial({ color: 0x5a0e08, emissive: 0xff3c1c, emissiveIntensity: 2.6, roughness: 0.25, metalness: 0.05 });
    beaconMats.push(beaconMat);
    uniqueMats.push(beaconMat);
    const db = new GeometryBuffer();
    appendDome(db, 5.6, 5.0, 16, 6, 1, false);
    const bm = new THREE.Matrix4().copy(F).multiply(new THREE.Matrix4().makeTranslation(u, NODE_Y, STEP_HW[0] + NODE_BEACON_OUT)).multiply(new THREE.Matrix4().makeRotationFromQuaternion(Q_XP90));
    const wb = new GeometryBuffer();
    wb.appendTransformed(db, bm, 1);
    const beacon = new THREE.Mesh(wb.toBufferGeometry(false), beaconMat);
    beacon.name = `CitadelDefenseBeacon_${n}`;
    group.add(beacon);
    kit.recordWorldBox(new THREE.Box3().setFromBufferAttribute(beacon.geometry.getAttribute('position') as THREE.BufferAttribute));
    const hit = new THREE.Vector3(u, NODE_Y, STEP_HW[0] + NODE_HIT_OUT).applyMatrix4(F);
    defenseNodes.push({
      id: `citadel_defense_node_${n}`,
      name: site.name,
      kind: 'defense_node',
      faction: 'dark',
      parentId: 'citadel',
      mesh: group,
      localPosition: hit,
      worldPosition: hit.clone(),
      radius: 26 * K,
      hp: 520,
      maxHp: 520,
      destroyed: false,
      brickColors: [getBrickHex('DARK_BLUISH_GRAY'), getBrickHex('BLACK'), getBrickHex('LIGHT_BLUISH_GRAY'), getBrickHex('DARK_RED')],
      beaconMaterial: beaconMat,
    });
  });

  // ---- Reactor core: plasma sphere, glow halo and the shield.
  const coreUniforms = { uTime: shared.uTime, uHeat: { value: 1.0 }, uR: { value: CORE_R * K } };
  const coreMat = new THREE.ShaderMaterial({ uniforms: coreUniforms, vertexShader: CORE_VERT, fragmentShader: CORE_FRAG });
  const coreMesh = new THREE.Mesh(new THREE.SphereGeometry(CORE_R * K, 48, 32), coreMat);
  coreMesh.name = 'Citadel_ReactorCore';
  kit.recordWorldBox(new THREE.Box3(new THREE.Vector3(-CORE_R * K, -CORE_R * K, -CORE_R * K), new THREE.Vector3(CORE_R * K, CORE_R * K, CORE_R * K)));
  const haloUniforms = { uGlow: { value: 1.1 }, uR0: { value: CORE_R * K * 0.9 }, uR1: { value: HALO_R1 * K } };
  const haloMat = new THREE.ShaderMaterial({
    uniforms: haloUniforms,
    vertexShader: HALO_VERT,
    fragmentShader: HALO_FRAG,
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    side: THREE.BackSide,
  });
  const haloMesh = new THREE.Mesh(new THREE.SphereGeometry(HALO_R1_EXPOSED * K, 32, 20), haloMat);
  haloMesh.name = 'Citadel_CoreHalo';
  haloMesh.userData.noAO = true;
  const shieldUniforms = { uTime: shared.uTime, uAlpha: { value: 1.0 } };
  const shieldMat = new THREE.ShaderMaterial({
    uniforms: shieldUniforms,
    vertexShader: CORE_VERT,
    fragmentShader: SHIELD_FRAG,
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    side: THREE.DoubleSide,
  });
  const shieldMesh = new THREE.Mesh(new THREE.SphereGeometry(SHIELD_R * K, 48, 32), shieldMat);
  shieldMesh.name = 'Citadel_CoreShield';
  shieldMesh.userData.noAO = true;
  shieldMesh.renderOrder = 2;
  haloMesh.renderOrder = 1;
  uniqueMats.push(coreMat, haloMat, shieldMat);
  const coreGroup = new THREE.Group();
  coreGroup.name = 'Citadel_ReactorAssembly';
  coreGroup.add(coreMesh, haloMesh, shieldMesh);
  root.add(coreGroup);
  const coreLight = new THREE.PointLight(0xff7a30, 900 * K * K, 360 * K, 2);
  coreLight.name = 'Citadel_CoreLight';
  root.add(coreLight);

  // ---- Compile instanced batches.
  for (const b of kit.batches.values()) {
    if (b.count === 0) {
      b.geo.dispose();
      continue;
    }
    const mesh = new THREE.InstancedMesh(b.geo, b.mat, b.count);
    mesh.name = b.name;
    (mesh.instanceMatrix.array as Float32Array).set(b.m);
    mesh.instanceMatrix.needsUpdate = true;
    const colors = new THREE.InstancedBufferAttribute(new Float32Array(b.c), 3);
    mesh.instanceColor = colors;
    mesh.computeBoundingSphere();
    mesh.computeBoundingBox();
    mesh.castShadow = false;
    mesh.receiveShadow = false;
    b.mesh = mesh;
    root.add(mesh);
  }
  for (const m of extraMeshes) root.add(m);

  // Proxy refs -> original matrices so destroyed turrets/nodes can collapse and restore.
  const ZERO16 = new Float32Array(16);
  const proxyData = proxies.map((p) => ({
    p,
    refs: p.refs
      .map(([key, index]) => {
        const b = kit.batches.get(key)!;
        return { mesh: b.mesh!, index, m: new Float32Array(b.m.slice(index * 16, index * 16 + 16)) };
      })
      .filter((r) => r.mesh),
  }));

  // ---- Connectivity: every brick must touch the structure.
  const report = checkParts(kit.parts, 0.3 * K, 24 * K);
  if (report.components > 1) {
    const sample = report.detached.slice(0, 6).map((i) => {
      const o = i * 6;
      return `(${((kit.parts[o] + kit.parts[o + 3]) / 2).toFixed(1)}, ${((kit.parts[o + 1] + kit.parts[o + 4]) / 2).toFixed(1)}, ${((kit.parts[o + 2] + kit.parts[o + 5]) / 2).toFixed(1)})`;
    });
    console.warn(`[Citadel] ${report.detached.length} detached parts in ${report.components - 1} loose groups, e.g. ${sample.join(' ')}`);
  }

  // ---- Shape, as built.
  const steps = STEP_HW.map((hw, i) => ({ yMin: STEP_Y[i] * K, yMax: STEP_Y[i + 1] * K, halfWidth: hw * K }));
  for (const t of CROWN) steps.push({ yMin: t.y0 * K, yMax: t.y1 * K, halfWidth: t.hw * K });
  const shape: CitadelShape = {
    baseHalfWidth: STEP_HW[0] * K,
    apexHeight: APEX * K,
    seamHalfHeight: SEAM_H * K,
    steps,
    pylons,
    laneHalfWidth: LANE_HW * K,
    coreRadius: CORE_R * K,
  };

  const reactorCore: SubsystemHandle = {
    id: 'citadel_reactor_core',
    name: 'Reactor Core',
    kind: 'reactor_core',
    faction: 'dark',
    parentId: 'citadel',
    mesh: coreGroup,
    localPosition: new THREE.Vector3(0, 0, 0),
    worldPosition: new THREE.Vector3(0, 0, 0),
    radius: CORE_R * K,
    hp: 950,
    maxHp: 950,
    destroyed: false,
    invulnerable: true,
    brickColors: [getBrickHex('GUNMETAL'), getBrickHex('DARK_BLUISH_GRAY'), getBrickHex('ORANGE'), getBrickHex('BRIGHT_LIGHT_ORANGE')],
  };

  let coreExposed = false;
  const handle: CitadelHandle = {
    id: 'citadel',
    name: 'Obsidian Citadel',
    root,
    radius: APEX * K,
    shape,
    hp: 3000,
    maxHp: 3000,
    destroyed: false,
    coreExposed: false,
    siegeBeamDishLocalPos: crown.dish,
    siegeBeamRimLocalPoints: crown.rim,
    siegeBeamFocalLocalPos: crown.focal,
    defenseNodes,
    reactorCore,
    turretSubsystems,
    brickColors: [getBrickHex('BLACK'), getBrickHex('DARK_BLUISH_GRAY'), getBrickHex('GUNMETAL'), getBrickHex('DARK_RED'), getBrickHex('LIGHT_BLUISH_GRAY')],
    setCoreExposed: (exposed: boolean) => {
      coreExposed = exposed;
      handle.coreExposed = exposed;
      reactorCore.invulnerable = !exposed;
      shieldMesh.visible = !exposed;
      haloUniforms.uR1.value = (exposed ? HALO_R1_EXPOSED : HALO_R1) * K;
      shared.uCoreI.value = exposed ? CORE_LIGHT_I_EXPOSED : CORE_LIGHT_I;
      coreLight.intensity = (exposed ? 1600 : 900) * K * K;
    },
    updateAnimation: (_dt: number, time: number) => {
      shared.uTime.value = time;
      const pulse = 1 + 0.06 * Math.sin(time * 2.2) + 0.03 * Math.sin(time * 5.3 + 1.1);
      if (reactorCore.destroyed) {
        coreUniforms.uHeat.value = 0.25;
        haloUniforms.uGlow.value = 0.15;
        shared.uCoreI.value = 0.6;
        coreLight.intensity = 400 * K * K;
      } else if (coreExposed) {
        const hot = 1 + 0.12 * Math.sin(time * 7.0) + 0.06 * Math.sin(time * 13.0);
        coreUniforms.uHeat.value = 1.45 * hot;
        haloUniforms.uGlow.value = 1.6 * hot;
        shared.uCoreI.value = CORE_LIGHT_I_EXPOSED * hot;
      } else {
        coreUniforms.uHeat.value = pulse;
        haloUniforms.uGlow.value = 1.1 * pulse;
        shared.uCoreI.value = CORE_LIGHT_I * pulse;
        shieldUniforms.uAlpha.value = 0.9 + 0.1 * Math.sin(time * 3.1);
      }
      emitMat.emissiveIntensity = 3.0 + Math.sin(time * 2.5) * 0.6;
      for (let i = 0; i < defenseNodes.length; i++) {
        const node = defenseNodes[i];
        if (!node.destroyed) beaconMats[i].emissiveIntensity = 2.4 + Math.sin(time * 4.0 + i * 1.7) * 0.7;
      }
      for (const pd of proxyData) {
        const vis = pd.p.group.visible;
        if (vis === pd.p.shown) continue;
        pd.p.shown = vis;
        for (const r of pd.refs) {
          (r.mesh.instanceMatrix.array as Float32Array).set(vis ? r.m : ZERO16, r.index * 16);
          r.mesh.instanceMatrix.needsUpdate = true;
        }
      }
    },
    dispose: () => {
      root.traverse((obj) => {
        const m = obj as THREE.Mesh;
        if (m.isMesh) m.geometry.dispose();
      });
      for (const m of uniqueMats) m.dispose();
    },
  };
  return handle;
}

function round3(v: number): number {
  return Math.round(v * 1000) / 1000;
}
