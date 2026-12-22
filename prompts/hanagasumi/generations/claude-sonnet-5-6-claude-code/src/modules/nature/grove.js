// Instanced trees with per-tree level of detail, and the close-up pieces (blossom sprays, weeping
// whips, single flowers) that take over from the blossom cards around the camera. What is drawn
// depends only on the camera, so frames can be rendered in any order.
import * as THREE from 'three';

const _m = new THREE.Matrix4(), _q = new THREE.Quaternion(), _p = new THREE.Vector3(), _s = new THREE.Vector3(), _up = new THREE.Vector3(0, 1, 0);

export function createGrove({ root, mats, factor = 1 }) {
  const kinds = new Map();
  const meshes = [];
  const lastCam = new THREE.Vector3(1e9, 1e9, 1e9);
  // close-up pieces: `sources` own lists of them, each `layer` is one instanced mesh of one piece
  const sources = [], layers = [];
  const eye = new THREE.Vector3(0, 1e6, 0);
  const frustum = new THREE.Frustum(), viewProj = new THREE.Matrix4(), lastView = new THREE.Matrix4();

  /** species = { tiers:[{wood, leaf}], ... }; dist = far edge of each tier except the last (metres). */
  function register(name, species, { wood, leaf, dist, cast = true, maxDistance = 0 }) {
    kinds.set(name, { name, species, wood, leaf, dist, cast, maxDistance, items: [], tiers: [], tier: null });
  }

  /** item = {x, y, z, yaw, scale, color:[r,g,b]} */
  function add(name, item) {
    const k = kinds.get(name);
    const s = item.scale ?? 1;
    const m = new THREE.Matrix4().compose(_p.set(item.x, item.y, item.z), _q.setFromAxisAngle(_up, item.yaw || 0), _s.set(s, item.tall ? s * item.tall : s, s));
    const c = k.species.center;
    const centre = new THREE.Vector3(c.x, c.y, c.z).applyMatrix4(m);
    k.items.push({ ...item, m, centre, reach: k.species.radius * s });
    return k.items[k.items.length - 1];
  }

  /** {m, centre, reach, color, parts: {layerName: [{m, a, c, s}]}} */
  function addSource(source) { sources.push({ color: [1, 1, 1], ...source, cache: new Map() }); }

  // a mirror or any other second camera sees whole cards, not the pieces chosen for the main one
  const onlyMain = function (renderer, scene, camera) {
    if (camera.position.distanceToSquared(eye) > 0.0025) { this.userData.held = this.count; this.count = 0; }
  };

  // the closest shadow cascade is a narrow box; drawing the far tier into it does nothing
  const skipNear = function (renderer, object, camera, shadowCamera) {
    if (shadowCamera.right - shadowCamera.left < 230) { this.userData.held = this.count; this.count = 0; }
  };
  const restore = function () {
    if (this.userData.held !== undefined) { this.count = this.userData.held; this.userData.held = undefined; }
  };

  function pieceMesh(name, geometry, material, capacity) {
    const mesh = new THREE.InstancedMesh(geometry, material, capacity);
    mesh.name = name;
    mesh.count = 0;
    mesh.visible = false;
    mesh.frustumCulled = false;
    mesh.castShadow = false;
    mesh.receiveShadow = true;
    mesh.userData.farShadow = false;
    mesh.onBeforeRender = onlyMain;
    mesh.onAfterRender = restore;
    mats.dress(mesh);
    root.add(mesh);
    return mesh;
  }

  /**
   * One kind of close-up piece. part: which list of the sources it draws; min and radius: the shell
   * round the camera, by the piece's anchor (both before the quality factor); bound: its own size,
   * for frustum culling; sway: each instance carries its wind travel; twin: a second geometry drawn
   * with the same instances.
   */
  function addLayer(name, { geometry, material, capacity, radius, min = 0, part = name, bound, sway = false, twin = null }) {
    const mesh = pieceMesh(name, geometry, material, capacity);
    mesh.setColorAt(0, new THREE.Color(1, 1, 1));
    mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    let swayAttr = null;
    if (sway) {
      swayAttr = new THREE.InstancedBufferAttribute(new Float32Array(capacity), 1);
      geometry.setAttribute('aSway', swayAttr);
    }
    const all = [mesh];
    if (twin) {
      if (swayAttr) twin.geometry.setAttribute('aSway', swayAttr);
      const other = pieceMesh(`${name}-twin`, twin.geometry, twin.material, capacity);
      other.instanceMatrix = mesh.instanceMatrix;
      all.push(other);
    }
    layers.push({ name, part, mesh, all, capacity, radius: radius * factor, min: min * factor, bound, swayAttr, short: 0 });
  }

  function instanced(name, geometry, material, n, cast) {
    const mesh = new THREE.InstancedMesh(geometry, material, n);
    mesh.name = name;
    mesh.frustumCulled = false;
    mesh.castShadow = cast;
    mesh.receiveShadow = true;
    mesh.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(n * 3).fill(1), 3);
    mesh.count = 0;
    mats.dress(mesh);
    root.add(mesh);
    meshes.push(mesh);
    return mesh;
  }

  function finalize() {
    for (const k of kinds.values()) {
      if (!k.items.length) continue;
      const last = k.species.tiers.length - 1;
      k.tiers = k.species.tiers.map((t, i) => {
        const leaf = instanced(`${k.name}:leaf${i}`, t.leaf, k.leaf, k.items.length, k.cast);
        // distant trunks cast nothing anyone can see, and distant crowns stay out of the closest cascade
        const wood = t.wood ? instanced(`${k.name}:wood${i}`, t.wood, k.wood, k.items.length, k.cast && i === 0) : null;
        if (i === last && last > 0) { leaf.onBeforeShadow = skipNear; leaf.onAfterShadow = restore; }
        return { leaf, wood };
      });
      k.tier = new Int8Array(k.items.length).fill(-2);
      if (k.species.near) for (const it of k.items) addSource({ m: it.m, centre: it.centre, reach: it.reach, color: it.color || [1, 1, 1], parts: k.species.near });
    }
  }

  function fill(k) {
    const counts = k.tiers.map(() => 0);
    for (let i = 0; i < k.items.length; i++) {
      const t = k.tier[i];
      if (t < 0) continue;
      const it = k.items[i], n = counts[t]++;
      for (const mesh of [k.tiers[t].leaf, k.tiers[t].wood]) {
        if (!mesh) continue;
        mesh.instanceMatrix.array.set(it.m.elements, n * 16);
        const c = mesh === k.tiers[t].leaf ? it.color : null;
        mesh.instanceColor.array.set(c || [1, 1, 1], n * 3);
      }
    }
    k.tiers.forEach((t, i) => {
      for (const mesh of [t.leaf, t.wood]) {
        if (!mesh) continue;
        mesh.count = counts[i];
        mesh.visible = counts[i] > 0;
        mesh.instanceMatrix.needsUpdate = true;
        mesh.instanceColor.needsUpdate = true;
      }
    });
  }

  /** A source's pieces of one kind in world space, worked out the first time the camera comes near. */
  function world(source, name) {
    let w = source.cache.get(name);
    if (w !== undefined) return w;
    const list = source.parts[name];
    if (!list || !list.length) w = null;
    else {
      const n = list.length;
      w = { n, mat: new Float32Array(n * 16), anchor: new Float32Array(n * 3), color: new Float32Array(n * 3), sway: new Float32Array(n), size: new Float32Array(n) };
      for (let i = 0; i < n; i++) {
        const it = list[i];
        _m.multiplyMatrices(source.m, it.m);
        w.mat.set(_m.elements, i * 16);
        _p.copy(it.a).applyMatrix4(source.m);
        w.anchor.set([_p.x, _p.y, _p.z], i * 3);
        w.color.set([it.c[0] * source.color[0], it.c[1] * source.color[1], it.c[2] * source.color[2]], i * 3);
        w.sway[i] = it.s;
        w.size[i] = Math.hypot(_m.elements[0], _m.elements[1], _m.elements[2]);
      }
    }
    source.cache.set(name, w);
    return w;
  }

  function range(attr, count) {
    attr.clearUpdateRanges();
    attr.addUpdateRange(0, Math.max(1, count) * attr.itemSize);
    attr.needsUpdate = true;
  }

  function pieces(camera) {
    viewProj.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
    if (viewProj.equals(lastView)) return;
    lastView.copy(viewProj);
    frustum.setFromProjectionMatrix(viewProj);
    const cam = camera.position, planes = frustum.planes;
    let reach = 0;
    for (const l of layers) reach = Math.max(reach, l.radius);
    const close = [];
    for (const s of sources) {
      const d = cam.distanceTo(s.centre) - s.reach;
      if (d < reach) close.push([d, s]);
    }
    close.sort((a, b) => a[0] - b[0]);
    for (const l of layers) {
      const im = l.mesh.instanceMatrix.array, ic = l.mesh.instanceColor.array, sw = l.swayAttr?.array;
      const R2 = l.radius * l.radius, r2 = l.min * l.min;
      let count = 0;
      l.short = 0;
      for (const [d, s] of close) {
        if (d >= l.radius) continue;
        const w = world(s, l.part);
        if (!w) continue;
        for (let i = 0; i < w.n; i++) {
          const i3 = i * 3, dx = w.anchor[i3] - cam.x, dy = w.anchor[i3 + 1] - cam.y, dz = w.anchor[i3 + 2] - cam.z;
          const dd = dx * dx + dy * dy + dz * dz;
          if (dd >= R2 || dd < r2) continue;
          const at = i * 16, x = w.mat[at + 12], y = w.mat[at + 13], z = w.mat[at + 14], r = l.bound * w.size[i] + 0.3;
          let out = false;
          for (let p = 0; p < 6; p++) {
            const pl = planes[p];
            if (pl.normal.x * x + pl.normal.y * y + pl.normal.z * z + pl.constant < -r) { out = true; break; }
          }
          if (out) continue;
          if (count >= l.capacity) { l.short++; continue; }
          for (let k = 0; k < 16; k++) im[count * 16 + k] = w.mat[at + k];
          ic[count * 3] = w.color[i3]; ic[count * 3 + 1] = w.color[i3 + 1]; ic[count * 3 + 2] = w.color[i3 + 2];
          if (sw) sw[count] = w.sway[i];
          count++;
        }
      }
      for (const mesh of l.all) { mesh.count = count; mesh.visible = count > 0; }
      range(l.mesh.instanceMatrix, count);
      range(l.mesh.instanceColor, count);
      if (l.swayAttr) range(l.swayAttr, count);
    }
  }

  function update(camera) {
    const cam = camera.position;
    eye.copy(cam);
    mats.swap.uEye.value.copy(cam);
    mats.swap.uSwapR.value = layers.find((l) => l.name === 'spray0')?.radius ?? 0;
    if (cam.distanceToSquared(lastCam) > 1e-6) {
      lastCam.copy(cam);
      for (const k of kinds.values()) {
        if (!k.tiers.length) continue;
        let changed = false;
        for (let i = 0; i < k.items.length; i++) {
          const it = k.items[i];
          const d = Math.max(0, cam.distanceTo(it.centre) - it.reach);
          let t = 0;
          while (t < k.dist.length && t < k.tiers.length - 1 && d >= k.dist[t] * factor) t++;
          if (k.maxDistance && d > k.maxDistance * factor) t = -1;
          if (t !== k.tier[i]) { k.tier[i] = t; changed = true; }
        }
        if (changed) fill(k);
      }
    }
    pieces(camera);
  }

  const items = (name) => (name ? kinds.get(name).items : [...kinds.values()].flatMap((k) => k.items.map((it) => ({ ...it, kind: k.name }))));
  return { register, add, addSource, addLayer, finalize, update, items, kinds, layers };
}
