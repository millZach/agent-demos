// Draws the still parts of a room in as few calls as possible: meshes that never move, hide or
// change and that share a material become one mesh. The picture is the same; only the number of
// draw calls drops, which is what was costing frames.
import * as THREE from 'three';
import { clock, DUR } from './common.js';

const STILL_CHECK = 0.25; // seconds between the moments each mesh is compared at

function mergeable(o, screen) {
  const g = o.geometry, m = o.material;
  return o.isMesh && !o.isInstancedMesh && !o.isSkinnedMesh && o !== screen && !o.children.length
    && !Array.isArray(m) && !m.isShaderMaterial && !m.transparent && m.blending === THREE.NormalBlending
    && !g.isInstancedBufferGeometry && !Object.keys(g.morphAttributes).length && g.drawRange.start === 0 && g.drawRange.count === Infinity
    && Object.values(g.attributes).every((a) => !a.isInterleavedBufferAttribute)
    && o.onBeforeRender === THREE.Object3D.prototype.onBeforeRender && !o.customDepthMaterial;
}

const shown = (o) => { for (let p = o; p; p = p.parent) if (!p.visible) return false; return true; };
const snapshot = (o) => [...o.matrixWorld.elements, shown(o) ? 1 : 0, o.material.id, o.geometry.attributes.position.version];

/** The meshes of `list` that look the same at every moment of the film. */
function stillOnes(level, list) {
  const at = (T) => { clock.value = T; level.update?.(T); level.scene.updateMatrixWorld(true); };
  at(0);
  const first = new Map(list.map((o) => [o, snapshot(o)]));
  const still = new Set(list.filter(shown));
  for (let T = STILL_CHECK; T < DUR; T += STILL_CHECK) {
    at(T);
    for (const o of still) if (snapshot(o).some((v, i) => Math.abs(v - first.get(o)[i]) > 1e-6)) still.delete(o);
  }
  at(0);
  return [...still];
}

function combine(meshes) {
  const names = Object.keys(meshes[0].geometry.attributes);
  const vertices = meshes.reduce((n, o) => n + o.geometry.attributes.position.count, 0);
  const corners = meshes.reduce((n, o) => n + (o.geometry.index ?? o.geometry.attributes.position).count, 0);
  const out = new THREE.BufferGeometry();
  for (const name of names) {
    const a = meshes[0].geometry.attributes[name];
    out.setAttribute(name, new THREE.BufferAttribute(new a.array.constructor(vertices * a.itemSize), a.itemSize, a.normalized));
  }
  const index = new Uint32Array(corners);
  const normalMatrix = new THREE.Matrix3(), v = new THREE.Vector3();
  let base = 0, at = 0;
  for (const o of meshes) {
    const g = o.geometry, count = g.attributes.position.count;
    for (const name of names) out.attributes[name].array.set(g.attributes[name].array.subarray(0, count * g.attributes[name].itemSize), base * g.attributes[name].itemSize);
    normalMatrix.getNormalMatrix(o.matrixWorld);
    for (let i = base; i < base + count; i++) {
      v.fromBufferAttribute(out.attributes.position, i).applyMatrix4(o.matrixWorld);
      out.attributes.position.setXYZ(i, v.x, v.y, v.z);
      if (out.attributes.normal) {
        v.fromBufferAttribute(out.attributes.normal, i).applyMatrix3(normalMatrix).normalize();
        out.attributes.normal.setXYZ(i, v.x, v.y, v.z);
      }
      if (out.attributes.tangent) {
        v.fromBufferAttribute(out.attributes.tangent, i).transformDirection(o.matrixWorld);
        out.attributes.tangent.setXYZ(i, v.x, v.y, v.z);
      }
    }
    const n = (g.index ?? g.attributes.position).count, mirrored = o.matrixWorld.determinant() < 0;
    for (let i = 0; i < n; i++) {
      // a mirrored mesh winds the other way once its transform is written into its points
      const j = mirrored ? i - (i % 3) + [0, 2, 1][i % 3] : i;
      index[at + i] = base + (g.index ? g.index.getX(j) : j);
    }
    base += count;
    at += n;
  }
  out.setIndex(new THREE.BufferAttribute(index, 1));
  return out;
}

export function mergeStatic(level) {
  const list = [];
  level.scene.updateMatrixWorld(true);
  level.scene.traverse((o) => { if (mergeable(o, level.screen)) list.push(o); });
  const groups = new Map();
  for (const o of stillOnes(level, list)) {
    const layout = Object.entries(o.geometry.attributes).map(([name, a]) => `${name}${a.itemSize}${a.array.constructor.name}`).sort().join();
    const key = [o.material.id, o.castShadow, o.receiveShadow, o.renderOrder, o.frustumCulled, o.layers.mask, layout].join('|');
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(o);
  }
  for (const meshes of groups.values()) {
    if (meshes.length < 2) continue;
    const [first] = meshes;
    const merged = new THREE.Mesh(combine(meshes), first.material);
    for (const k of ['castShadow', 'receiveShadow', 'renderOrder', 'frustumCulled']) merged[k] = first[k];
    merged.layers.mask = first.layers.mask;
    for (const o of meshes) o.removeFromParent();
    level.scene.add(merged);
  }
}
