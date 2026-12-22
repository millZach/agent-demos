// Merging and instancing, chunked into spatial cells so the camera and shadow passes can cull them.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { ensure, paint } from './geo.js';

const _m = new THREE.Matrix4(), _q = new THREE.Quaternion(), _e = new THREE.Euler(), _p = new THREE.Vector3(), _s = new THREE.Vector3(), _c = new THREE.Color();

function toMatrix(t, out = _m) {
  if (t.matrix) return out.copy(t.matrix);
  const s = t.scale ?? 1;
  if (Array.isArray(s)) _s.set(s[0], s[1], s[2]); else _s.setScalar(s);
  _e.set(t.pitch || 0, t.yaw || 0, t.roll || 0, 'YXZ');
  return out.compose(_p.set(t.x || 0, t.y || 0, t.z || 0), _q.setFromEuler(_e), _s);
}

export function createLod() {
  const list = [];
  let factor = 1;
  return {
    /** Hide the object when the camera is farther than maxDistance from its bounding sphere. */
    register(mesh, maxDistance) {
      if (mesh.isInstancedMesh) mesh.computeBoundingSphere(); else mesh.geometry.computeBoundingSphere();
      const sphere = (mesh.isInstancedMesh ? mesh.boundingSphere : mesh.geometry.boundingSphere).clone();
      list.push({ mesh, sphere, maxDistance });
      return mesh;
    },
    setFactor(f) { factor = f; },
    update(camera) {
      for (const it of list) {
        const d = camera.position.distanceTo(it.sphere.center) - it.sphere.radius;
        it.mesh.visible = d < it.maxDistance * factor;
      }
    },
  };
}

export function createBatching(lod) {
  /**
   * const b = new kit.Batch({name:'machiya'});  b.add(geo, mat, {x,y,z,yaw,color});  b.addParts(parts, {x,y,z,yaw});  b.build(root);
   * Transform keys: x y z yaw pitch roll scale matrix. color tints. fine:true marks small detail (culled beyond ~260 m, no far shadows).
   */
  class Batch {
    constructor({ name = 'batch', cellSize = 72, cast = true, receive = true, fineDistance = 260 } = {}) {
      Object.assign(this, { name, cellSize, cast, receive, fineDistance });
      this.groups = new Map();
    }
    add(geometry, material, t = {}) {
      const g = geometry.clone();
      ensure(g);
      if (t.color !== undefined) paint(g, t.color);
      g.applyMatrix4(toMatrix(t));
      g.computeBoundingBox();
      const bb = g.boundingBox;
      const cx = Math.floor((bb.min.x + bb.max.x) / 2 / this.cellSize), cz = Math.floor((bb.min.z + bb.max.z) / 2 / this.cellSize);
      const fine = !!t.fine, cast = t.cast ?? this.cast;
      const key = `${material.uuid}|${cx},${cz}|${fine}|${cast}|${Object.keys(g.attributes).sort().join()}`;
      let e = this.groups.get(key);
      if (!e) this.groups.set(key, (e = { material, fine, cast, list: [] }));
      e.list.push(g);
      return this;
    }
    /** parts = [{geo, mat, fine?, cast?, color?}] in local space. */
    addParts(parts, t = {}) {
      for (const p of parts) this.add(p.geo, p.mat, { ...t, color: p.color ?? (t.colors && t.colors[p.mat.name]) ?? t.color, fine: t.fine || p.fine, cast: p.cast ?? t.cast });
      return this;
    }
    build(parent) {
      const meshes = [];
      for (const e of this.groups.values()) {
        const geo = e.list.length === 1 ? e.list[0] : mergeGeometries(e.list, false);
        if (!geo) throw new Error(`Batch ${this.name}: geometries with different attributes could not be merged`);
        const mesh = new THREE.Mesh(geo, e.material);
        mesh.name = `${this.name}:${e.material.name}`;
        mesh.castShadow = e.cast;
        mesh.receiveShadow = this.receive;
        mesh.matrixAutoUpdate = false;
        geo.computeBoundingSphere();
        if (e.fine) { mesh.userData.farShadow = false; lod.register(mesh, this.fineDistance); }
        parent.add(mesh);
        meshes.push(mesh);
      }
      this.groups.clear();
      return meshes;
    }
  }

  /**
   * One InstancedMesh per cell. items = [{x,y,z,yaw,pitch,roll,scale,color}] (color tints that instance).
   * opts: parent, name, cellSize, cast, receive, maxDistance, farShadow.
   */
  function instances(geometry, material, items, opts = {}) {
    const { parent, name = 'instances', cellSize = 80, cast = true, receive = true, maxDistance = 0, farShadow = true } = opts;
    ensure(geometry);
    const cells = new Map();
    for (const it of items) {
      const m = toMatrix(it, new THREE.Matrix4());
      const e = m.elements;
      const key = `${Math.floor(e[12] / cellSize)},${Math.floor(e[14] / cellSize)}`;
      if (!cells.has(key)) cells.set(key, []);
      cells.get(key).push({ m, color: it.color });
    }
    const tinted = items.some((i) => i.color !== undefined);
    const meshes = [];
    for (const list of cells.values()) {
      const mesh = new THREE.InstancedMesh(geometry, material, list.length);
      mesh.name = name;
      list.forEach((it, i) => {
        mesh.setMatrixAt(i, it.m);
        if (tinted) mesh.setColorAt(i, it.color === undefined ? _c.set(0xffffff) : Array.isArray(it.color) ? _c.setRGB(...it.color) : _c.set(it.color));
      });
      mesh.castShadow = cast;
      mesh.receiveShadow = receive;
      if (!farShadow) mesh.userData.farShadow = false;
      mesh.computeBoundingSphere();
      if (maxDistance) lod.register(mesh, maxDistance);
      if (parent) parent.add(mesh);
      meshes.push(mesh);
    }
    return meshes;
  }

  return { Batch, instances };
}
