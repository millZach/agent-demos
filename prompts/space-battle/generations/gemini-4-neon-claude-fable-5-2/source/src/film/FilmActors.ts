import * as THREE from 'three';
import { drift, flightQuaternion, type Path3, type Spline1 } from './curves';
import type { BoltOptions, FilmFX } from './FilmFX';
import type { Rng } from './rng';

/**
 * Things that fly in the film. An Actor rides an analytic path, so its pose at any sub-frame time
 * is exact; engines, weapons and break-up are driven from that pose.
 */

export interface Nozzle {
  x: number;
  y: number;
  z: number;
  radius: number;
}

export interface PointCloud {
  pos: Float32Array;
  col: Float32Array;
  count: number;
}

const _inv = new THREE.Matrix4();
const _rel = new THREE.Matrix4();
const _p = new THREE.Vector3();
const _a = new THREE.Vector3();
const _b = new THREE.Vector3();
const _c = new THREE.Vector3();
const _col = new THREE.Color();
const _q = new THREE.Quaternion();

/**
 * Find engine exhaust points by clustering the vertices of a model's glowing engine meshes. Each
 * compact cluster is one nozzle, reported at its rear face in the root's local space.
 */
export function findNozzles(root: THREE.Object3D, engineMeshes: readonly THREE.Mesh[], modelRadius: number): Nozzle[] {
  if (engineMeshes.length === 0) return [];
  root.updateMatrixWorld(true);
  _inv.copy(root.matrixWorld).invert();
  const cell = Math.min(6, Math.max(0.1, modelRadius * 0.028));
  const cells = new Map<string, number[]>();
  const pts: number[] = [];
  for (const mesh of engineMeshes) {
    const attr = mesh.geometry.getAttribute('position') as THREE.BufferAttribute | undefined;
    if (!attr) continue;
    _rel.multiplyMatrices(_inv, mesh.matrixWorld);
    const step = Math.max(1, Math.floor(attr.count / 6000));
    for (let i = 0; i < attr.count; i += step) {
      _p.fromBufferAttribute(attr, i).applyMatrix4(_rel);
      const idx = pts.length / 3;
      pts.push(_p.x, _p.y, _p.z);
      const key = `${Math.floor(_p.x / cell)},${Math.floor(_p.y / cell)},${Math.floor(_p.z / cell)}`;
      const list = cells.get(key);
      if (list) list.push(idx);
      else cells.set(key, [idx]);
    }
  }
  // Flood fill over occupied cells (26-neighbourhood).
  const seen = new Set<string>();
  const out: Nozzle[] = [];
  for (const start of cells.keys()) {
    if (seen.has(start)) continue;
    const stack = [start];
    seen.add(start);
    let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity, maxZ = -Infinity, minZ = Infinity;
    let n = 0;
    while (stack.length) {
      const key = stack.pop() as string;
      for (const idx of cells.get(key) as number[]) {
        const x = pts[idx * 3], y = pts[idx * 3 + 1], z = pts[idx * 3 + 2];
        if (x < minX) minX = x;
        if (x > maxX) maxX = x;
        if (y < minY) minY = y;
        if (y > maxY) maxY = y;
        if (z > maxZ) maxZ = z;
        if (z < minZ) minZ = z;
        n++;
      }
      const [cx, cy, cz] = key.split(',').map(Number);
      for (let dx = -1; dx <= 1; dx++)
        for (let dy = -1; dy <= 1; dy++)
          for (let dz = -1; dz <= 1; dz++) {
            const k = `${cx + dx},${cy + dy},${cz + dz}`;
            if (!seen.has(k) && cells.has(k)) {
              seen.add(k);
              stack.push(k);
            }
          }
    }
    const w = maxX - minX;
    const h = maxY - minY;
    if (n < 6) continue;
    // A nozzle is compact across the thrust axis and sits toward the stern.
    if (Math.max(w, h) > modelRadius * 0.9) continue;
    if ((maxZ + minZ) * 0.5 < -modelRadius * 0.15) continue;
    out.push({ x: (minX + maxX) / 2, y: (minY + maxY) / 2, z: maxZ, radius: Math.max(cell * 0.6, Math.max(w, h) * 0.5) });
  }
  out.sort((p, q) => q.radius - p.radius);
  return out.slice(0, 12);
}

/** Random surface points and their colours, in the root's local space, for break-up debris. */
export function samplePointCloud(root: THREE.Object3D, count: number, rng: Rng): PointCloud {
  root.updateMatrixWorld(true);
  _inv.copy(root.matrixWorld).invert();
  const meshes: Array<{ mesh: THREE.Mesh; tris: number }> = [];
  let total = 0;
  root.traverse((o) => {
    const mesh = o as THREE.Mesh;
    if (!mesh.isMesh || !mesh.geometry || (mesh as unknown as THREE.InstancedMesh).isInstancedMesh) return;
    const mat = (Array.isArray(mesh.material) ? mesh.material[0] : mesh.material) as THREE.MeshStandardMaterial;
    if (!mat || mat.transparent || mat.depthWrite === false) return;
    const pos = mesh.geometry.getAttribute('position');
    if (!pos) return;
    const tris = (mesh.geometry.index ? mesh.geometry.index.count : pos.count) / 3;
    if (tris < 1) return;
    meshes.push({ mesh, tris });
    total += tris;
  });
  const pos = new Float32Array(count * 3);
  const col = new Float32Array(count * 3);
  let written = 0;
  if (total === 0) return { pos, col, count: 0 };
  for (let m = 0; m < meshes.length && written < count; m++) {
    const { mesh, tris } = meshes[m];
    const share = m === meshes.length - 1 ? count - written : Math.min(count - written, Math.round((tris / total) * count));
    if (share <= 0) continue;
    const geom = mesh.geometry;
    const pa = geom.getAttribute('position') as THREE.BufferAttribute;
    const ca = geom.getAttribute('color') as THREE.BufferAttribute | undefined;
    const index = geom.index;
    const mat = (Array.isArray(mesh.material) ? mesh.material[0] : mesh.material) as THREE.MeshStandardMaterial;
    const useVertexColor = Boolean(ca && mat.vertexColors);
    _rel.multiplyMatrices(_inv, mesh.matrixWorld);
    for (let s = 0; s < share; s++) {
      const t = Math.floor(rng.next() * tris);
      const i0 = index ? index.getX(t * 3) : t * 3;
      const i1 = index ? index.getX(t * 3 + 1) : t * 3 + 1;
      const i2 = index ? index.getX(t * 3 + 2) : t * 3 + 2;
      let u = rng.next();
      let v = rng.next();
      if (u + v > 1) {
        u = 1 - u;
        v = 1 - v;
      }
      _a.fromBufferAttribute(pa, i0);
      _b.fromBufferAttribute(pa, i1);
      _c.fromBufferAttribute(pa, i2);
      _p.copy(_a).addScaledVector(_b.sub(_a), u).addScaledVector(_c.sub(_a), v).applyMatrix4(_rel);
      pos[written * 3] = _p.x;
      pos[written * 3 + 1] = _p.y;
      pos[written * 3 + 2] = _p.z;
      _col.copy(mat.color ?? _col.setRGB(0.6, 0.6, 0.6));
      if (useVertexColor && ca) {
        _col.r *= ca.getX(i0);
        _col.g *= ca.getY(i0);
        _col.b *= ca.getZ(i0);
      }
      col[written * 3] = _col.r;
      col[written * 3 + 1] = _col.g;
      col[written * 3 + 2] = _col.b;
      written++;
    }
  }
  return { pos, col, count: written };
}

export interface ActorOptions {
  root: THREE.Object3D;
  radius: number;
  engineMeshes?: readonly THREE.Mesh[];
  muzzles?: readonly THREE.Vector3[];
  engineColor?: number;
  /** Explicit nozzles, overriding detection. */
  nozzles?: Nozzle[];
  animate?: (dt: number, time: number) => void;
  seed?: number;
}

export class Actor {
  readonly root: THREE.Object3D;
  readonly radius: number;
  readonly muzzles: readonly THREE.Vector3[];
  readonly engineColor = new THREE.Color(0x58d8ff);
  readonly vel = new THREE.Vector3();
  nozzles: Nozzle[];
  path: Path3 | null = null;
  /** How hard the craft rolls into turns (radians of lean per unit of lateral g, roughly). */
  bankGain = 0.02;
  /** Extra roll over time, radians. */
  roll: Spline1 | ((t: number) => number) | null = null;
  refUp: THREE.Vector3 | undefined;
  /** Engine brightness and plume length multipliers. */
  engineGain = 1;
  plume = 1;
  alive = true;
  cloud: PointCloud | null = null;
  readonly seed: number;
  private readonly animate: ((dt: number, time: number) => void) | undefined;
  private lastAnimTime = Number.NaN;

  constructor(o: ActorOptions) {
    this.root = o.root;
    this.radius = o.radius;
    this.muzzles = o.muzzles ?? [];
    if (o.engineColor !== undefined) this.engineColor.setHex(o.engineColor);
    this.nozzles = o.nozzles ?? findNozzles(o.root, o.engineMeshes ?? [], o.radius);
    this.animate = o.animate;
    this.seed = o.seed ?? 1;
  }

  /** Put the craft where it is at scene time `t`. */
  pose(t: number): void {
    if (!this.alive) return;
    if (this.path) {
      this.path.pos(t, this.root.position);
      this.path.vel(t, this.vel);
      flightQuaternion(this.path, t, this.bankGain, this.roll ? (typeof this.roll === 'function' ? this.roll(t) : this.roll.at(t)) : 0, this.root.quaternion, this.refUp);
    }
    if (this.animate) {
      const dt = Number.isNaN(this.lastAnimTime) ? 0 : Math.max(0, t - this.lastAnimTime);
      this.animate(dt, t);
      this.lastAnimTime = t;
    }
    this.root.updateMatrixWorld(true);
  }

  local(v: THREE.Vector3, out: THREE.Vector3): THREE.Vector3 {
    return out.copy(v).applyMatrix4(this.root.matrixWorld);
  }

  muzzle(i: number, out: THREE.Vector3): THREE.Vector3 {
    if (this.muzzles.length === 0) return out.copy(this.root.position);
    return this.local(this.muzzles[i % this.muzzles.length], out);
  }

  forward(out: THREE.Vector3): THREE.Vector3 {
    return out.set(0, 0, -1).applyQuaternion(this.root.quaternion);
  }

  /** Draw this sample's engine cores and plumes. */
  drawEngines(fx: FilmFX, t: number): void {
    if (!this.alive || !this.root.visible || this.engineGain <= 0) return;
    this.root.getWorldQuaternion(_q);
    const sx = this.root.scale.x;
    for (let i = 0; i < this.nozzles.length; i++) {
      const n = this.nozzles[i];
      const flick = 1 + 0.07 * drift(t, 21, this.seed * 3.1 + i);
      const r = n.radius * sx;
      _a.set(n.x, n.y, n.z).applyMatrix4(this.root.matrixWorld);
      _b.set(0, 0, 1).applyQuaternion(_q);
      const len = r * 11 * this.plume * flick;
      _c.copy(_a).addScaledVector(_b, len);
      // Plume: bright at the nozzle (streak head), fading to nothing downstream.
      fx.streak(_a, _c, this.engineColor, 2.6 * this.engineGain * flick, r * 2.4, 1);
      fx.halo(_a, r * 3.6, this.engineColor, 1.5 * this.engineGain * flick, 1);
      fx.halo(_a, r * 10, this.engineColor, 0.12 * this.engineGain, 0);
    }
  }
}

const _dir = { x: 0, y: 0, z: 0 };
const _pos = new THREE.Vector3();
const _vel = new THREE.Vector3();
const _centre = new THREE.Vector3();
const _hot = new THREE.Color(1.0, 0.62, 0.22);
const _white = new THREE.Color(1.0, 0.94, 0.82);

export interface ShatterOptions {
  /** How many debris bricks to throw (capped by the actor's point cloud). */
  bricks?: number;
  /** Outward speed at the hull's edge, units/s. */
  power?: number;
  /** World units per stud for debris pieces. */
  brickScale?: number;
  /** Fraction of the craft's velocity the debris keeps. */
  inherit?: number;
  life?: number;
  /** Overall brightness of the fireball. */
  flash?: number;
  tint?: THREE.Color;
  /** Scale of the fireball relative to the hull (smaller for kills close to the lens). */
  size?: number;
  /** Direction the killing shot was travelling: debris is pushed along it. */
  push?: THREE.Vector3;
  light?: boolean;
}

/** Break an actor into its own bricks: hide the model and throw its sampled surface as debris. */
export function shatterActor(fx: FilmFX, a: Actor, o: ShatterOptions = {}): void {
  if (!a.alive) return;
  a.alive = false;
  a.root.visible = false;
  const rng = fx.rng;
  const cloud = a.cloud;
  const R = a.radius * a.root.scale.x;
  const power = o.power ?? 26;
  const inherit = o.inherit ?? 0.85;
  const life = o.life ?? 3.2;
  const flash = o.flash ?? 1;
  const scale = o.brickScale ?? Math.max(0.24, R * 0.05);
  const tint = o.tint ?? _hot;
  const G = R * (o.size ?? 1);
  a.root.getWorldPosition(_centre);

  if (cloud) {
    const want = Math.min(o.bricks ?? cloud.count, cloud.count);
    const stride = cloud.count / want;
    for (let k = 0; k < want; k++) {
      const i = Math.floor(k * stride);
      _pos.set(cloud.pos[i * 3], cloud.pos[i * 3 + 1], cloud.pos[i * 3 + 2]).applyMatrix4(a.root.matrixWorld);
      _vel.copy(_pos).sub(_centre);
      const d = _vel.length();
      const edge = Math.min(1.4, d / Math.max(R, 1e-3));
      if (d > 1e-4) _vel.multiplyScalar(1 / d);
      rng.unitVector(_dir);
      const sp = power * (0.25 + 0.95 * rng.next()) * (0.45 + 0.75 * edge);
      _vel.multiplyScalar(sp);
      _vel.x += _dir.x * power * 0.3 + a.vel.x * inherit;
      _vel.y += _dir.y * power * 0.3 + a.vel.y * inherit;
      _vel.z += _dir.z * power * 0.3 + a.vel.z * inherit;
      if (o.push) _vel.addScaledVector(o.push, power * 0.5 * rng.next());
      fx.brick({
        x: _pos.x, y: _pos.y, z: _pos.z,
        vx: _vel.x, vy: _vel.y, vz: _vel.z,
        scale: scale * (0.75 + rng.next() * 0.7),
        r: cloud.col[i * 3], g: cloud.col[i * 3 + 1], b: cloud.col[i * 3 + 2],
        life: life * (0.7 + rng.next() * 0.5),
        heat: rng.next() < 0.3 ? 0.5 + rng.next() * 1.8 : 0,
        spin: 4 + rng.next() * 9,
      });
    }
  }

  // Fireball: a white-hot core, a few rolling orange lobes that inherit the craft's motion, a
  // shock shell and a spray of sparks.
  _vel.copy(a.vel).multiplyScalar(inherit);
  fx.glow(_centre, _vel, G * 1.6, G * 4.4, _white, 7 * flash, 0.16, 1, 1.5, 1.4);
  fx.glow(_centre, _vel, G * 3.0, G * 8.5, tint, 1.0 * flash, 0.5, 0, 1.5, 1.6);
  for (let i = 0; i < 7; i++) {
    rng.unitVector(_dir);
    _pos.set(_centre.x + _dir.x * R * 0.5, _centre.y + _dir.y * R * 0.5, _centre.z + _dir.z * R * 0.5);
    _b.set(a.vel.x * inherit + _dir.x * power * 0.5, a.vel.y * inherit + _dir.y * power * 0.5, a.vel.z * inherit + _dir.z * power * 0.5);
    fx.glow(_pos, _b, G * (1.0 + rng.next()), G * (2.6 + rng.next() * 2.2), tint, (2.2 + rng.next() * 2) * flash, 0.45 + rng.next() * 0.45, 0, 2.2, 2.0);
  }
  fx.sparks(_centre, _vel, 46, power * 3.2, tint, 3.2 * flash, 0.9, Math.max(0.28, R * 0.07));
  if (o.light !== false) fx.light(_centre, tint, 2600 * flash * Math.max(1, R * R * 0.05), 0.13);
}

/**
 * Fire a bolt that will meet a moving target: returns the scene time of impact. `target` gives
 * the aim point at any time, so the lead is solved exactly instead of hoping.
 */
export function fireAt(
  fx: FilmFX,
  origin: THREE.Vector3,
  t0: number,
  target: (t: number, out: THREE.Vector3) => THREE.Vector3,
  o: Omit<BoltOptions, 'life'>,
  overshoot = 0
): number {
  let tHit = t0 + 0.2;
  for (let i = 0; i < 6; i++) {
    target(tHit, _pos);
    tHit = t0 + _pos.distanceTo(origin) / o.speed;
  }
  target(tHit, _pos);
  _vel.copy(_pos).sub(origin).normalize();
  fx.bolt(origin, _vel, { ...o, life: tHit - t0 + overshoot, impact: o.impact ?? overshoot === 0 });
  return tHit;
}
