import * as THREE from 'three';
import type { PointCloud } from './FilmActors';
import type { FilmFX } from './FilmFX';

/**
 * Large-scale break-up. A shock sphere grows out from the point of detonation; the model is
 * discarded inside the sphere while bricks sampled from its own surface are released exactly as
 * the front reaches them. There is never a frame where the model and its debris are swapped
 * wholesale, so the structure reads as coming apart piece by piece.
 */

export interface ShockClip {
  readonly origin: THREE.Vector3;
  /** Current radius of the consumed region, world units. */
  radius: { value: number };
  /** Emissive heat added in a band just ahead of the front. */
  glow: { value: number };
}

const hasOwn = (o: object, k: string): boolean => Object.prototype.hasOwnProperty.call(o, k);

/**
 * Make every material under `root` discard fragments inside a growing sphere. Brick materials are
 * shared between every model in the scene, so the model gets its own copies first: only this
 * model is consumed, however far the front travels. Set `radius.value = 0` to restore it.
 */
export function installShockClip(root: THREE.Object3D): ShockClip {
  const clip: ShockClip = { origin: new THREE.Vector3(), radius: { value: 0 }, glow: { value: 0 } };
  const originU = { value: clip.origin };
  const copies = new Map<THREE.Material, THREE.Material>();
  const isolate = (mat: THREE.Material): THREE.Material => {
    // Hand-written shaders (glows, shields) have no standard chunks to hook; the scene hides those.
    if ((mat as THREE.ShaderMaterial).isShaderMaterial) return mat;
    let copy = copies.get(mat);
    if (copy) return copy;
    copy = mat.clone();
    // clone() drops shader hooks; carry the source material's own patch across.
    const prev = hasOwn(mat, 'onBeforeCompile') ? mat.onBeforeCompile : null;
    const prevKey = hasOwn(mat, 'customProgramCacheKey') ? mat.customProgramCacheKey.bind(mat) : null;
    const patched = copy;
    patched.onBeforeCompile = (shader, renderer) => {
      prev?.call(patched, shader, renderer);
      shader.uniforms.uShockOrigin = originU;
      shader.uniforms.uShockRadius = clip.radius;
      shader.uniforms.uShockGlow = clip.glow;
      shader.vertexShader = shader.vertexShader
        .replace('#include <common>', '#include <common>\nvarying vec3 vShockPos;')
        .replace(
          '#include <project_vertex>',
          '#include <project_vertex>\nvec4 shockLocal = vec4(transformed, 1.0);\n#ifdef USE_INSTANCING\n  shockLocal = instanceMatrix * shockLocal;\n#endif\nvShockPos = (modelMatrix * shockLocal).xyz;'
        );
      shader.fragmentShader = shader.fragmentShader
        .replace(
          '#include <common>',
          '#include <common>\nvarying vec3 vShockPos;\nuniform vec3 uShockOrigin;\nuniform float uShockRadius;\nuniform float uShockGlow;'
        )
        .replace(
          'void main() {',
          'void main() {\n  float shockD = distance(vShockPos, uShockOrigin);\n  if (shockD < uShockRadius) discard;'
        )
        .replace(
          '#include <emissivemap_fragment>',
          '#include <emissivemap_fragment>\n  totalEmissiveRadiance += vec3(1.0, 0.5, 0.16) * uShockGlow * exp(-max(shockD - uShockRadius, 0.0) / max(uShockRadius * 0.07 + 6.0, 1.0));'
        );
    };
    patched.customProgramCacheKey = () => `${prevKey ? prevKey() : ''}|shockclip`;
    patched.needsUpdate = true;
    copies.set(mat, patched);
    return patched;
  };
  root.traverse((o) => {
    const mesh = o as THREE.Mesh;
    if (!mesh.isMesh || !mesh.material) return;
    mesh.material = Array.isArray(mesh.material) ? mesh.material.map(isolate) : isolate(mesh.material);
  });
  return clip;
}

const _p = new THREE.Vector3();
const _v = new THREE.Vector3();
const _dir = { x: 0, y: 0, z: 0 };

export interface DetonateOptions {
  /** World-space point the break-up spreads from. */
  origin: THREE.Vector3;
  /** Speed of the front, world units per second. */
  shockSpeed: number;
  /** Outward debris speed, units/s. */
  power: number;
  /** World units per stud for the debris bricks. */
  brickScale: number;
  life: number;
  /** Extra delay before the front starts moving. */
  delay?: number;
  /** Velocity all debris shares (the hull's own motion). */
  drift?: THREE.Vector3;
  /** Debris keeps this much of its outward speed as random tumble direction. */
  scatter?: number;
  /** Fraction of the bricks that leave glowing hot (default all of them). */
  hot?: number;
  /**
   * Extra outward speed per unit of distance from the origin. With this the debris keeps the
   * shape it had as it spreads, like an exploded drawing, instead of rounding off into a ball.
   */
  spread?: number;
  /** Fraction of the debris that leaves as larger chunks. */
  chunks?: number;
}

/**
 * Queue the surface of `root` as debris released by a spreading front. Returns the time (seconds
 * after the call) at which the front has passed the farthest point.
 */
export function detonate(fx: FilmFX, root: THREE.Object3D, cloud: PointCloud, o: DetonateOptions): number {
  const rng = fx.rng;
  root.updateMatrixWorld(true);
  const scatter = o.scatter ?? 0.35;
  const hot = o.hot ?? 1;
  const spread = o.spread ?? 0;
  const chunks = o.chunks ?? 0;
  let farthest = 0;
  for (let i = 0; i < cloud.count; i++) {
    _p.set(cloud.pos[i * 3], cloud.pos[i * 3 + 1], cloud.pos[i * 3 + 2]).applyMatrix4(root.matrixWorld);
    _v.copy(_p).sub(o.origin);
    const d = _v.length();
    if (d > farthest) farthest = d;
    if (d > 1e-4) _v.multiplyScalar(1 / d);
    rng.unitVector(_dir);
    const kick = o.power * (0.35 + 0.9 * rng.next());
    const sp = kick + d * spread * (0.8 + 0.4 * rng.next());
    _v.set(
      _v.x * sp + _dir.x * kick * scatter,
      _v.y * sp + _dir.y * kick * scatter,
      _v.z * sp + _dir.z * kick * scatter
    );
    if (o.drift) _v.add(o.drift);
    fx.brick({
      x: _p.x, y: _p.y, z: _p.z,
      vx: _v.x, vy: _v.y, vz: _v.z,
      scale: o.brickScale * (rng.next() < chunks ? 1.7 + rng.next() * 0.9 : 0.6 + rng.next() * 0.8),
      r: cloud.col[i * 3], g: cloud.col[i * 3 + 1], b: cloud.col[i * 3 + 2],
      life: o.life * (0.8 + rng.next() * 0.4),
      delay: (o.delay ?? 0) + d / o.shockSpeed + rng.next() * 0.03,
      heat: rng.next() < hot ? 1.2 + rng.next() * 3.2 : 0,
      spin: 1.5 + rng.next() * 5,
    });
  }
  return (o.delay ?? 0) + farthest / o.shockSpeed;
}
