// Plain grey version of a park, straight from its height map, to tune the riding before the art exists. ?park=grey
import * as THREE from 'three';

export async function buildGrey(renderer, scene, terrainFrom) {
  const base = './assets/grey/', info = await (await fetch(base + 'grey.json', { cache: 'no-cache' })).json(), H = info.height;
  const terrain = terrainFrom(info, await (await fetch(base + H.file, { cache: 'no-cache' })).arrayBuffer());
  const S = 2, w = Math.floor(H.nx / S), h = Math.floor(H.nz / S), pos = new Float32Array(w * h * 3), col = new Float32Array(w * h * 3), idx = [];
  const c = new THREE.Color();
  for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) {
    const k = (j * w + i) * 3, x = H.x0 + i * S * H.cell, z = H.z0 + j * S * H.cell, y = terrain.height(x, z);
    pos[k] = x; pos[k + 1] = Math.max(y, -0.12); pos[k + 2] = z;
    const s = info.surfaces, on = (r) => x >= r[0] && x <= r[1] && z >= r[2] && z <= r[3];
    const floor = on(s.sill) ? s.sill[4] : on(s.desk) ? s.desk[4] : 0;
    const grid = (Math.floor(x * 10) + Math.floor(z * 10)) & 1;
    c.set(y < 0 ? 0x101012 : y > floor + 0.0006 ? 0xc9a46a : on(s.sill) ? 0x9a8f86 : on(s.desk) ? 0x5d7076 : 0x4c6a86).multiplyScalar(grid ? 1 : 0.88);
    c.toArray(col, k);
    if (i < w - 1 && j < h - 1) { const a = j * w + i; idx.push(a, a + w, a + 1, a + 1, a + w, a + w + 1); }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('color', new THREE.BufferAttribute(col, 3)); g.setIndex(idx); g.computeVertexNormals();
  const m = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.8, side: THREE.DoubleSide }));
  m.receiveShadow = true; m.castShadow = true; scene.add(m);
  for (const r of info.rails) {
    const a = new THREE.Vector3(r.a[0], r.ya - 0.0015, r.a[1]), b = new THREE.Vector3(r.b[0], r.yb - 0.0015, r.b[1]);
    const bar = new THREE.Mesh(new THREE.CylinderGeometry(0.002, 0.002, a.distanceTo(b), 8), new THREE.MeshStandardMaterial({ color: 0xc23a24, roughness: 0.4 }));
    bar.position.copy(a).add(b).multiplyScalar(0.5); bar.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), b.clone().sub(a).normalize()); scene.add(bar);
  }
  scene.background = new THREE.Color(0x23262b);
  scene.add(new THREE.HemisphereLight(0xdfe8ff, 0x55483a, 1.6));
  const sun = new THREE.DirectionalLight(0xfff0dd, 2.6); sun.position.set(1.4, 2.2, 0.9); sun.target.position.set(0.5, 0, -0.1); sun.castShadow = true;
  Object.assign(sun.shadow.camera, { left: -2, right: 2, top: 1.5, bottom: -1.5, near: 0.5, far: 5 }); sun.shadow.mapSize.set(4096, 4096); sun.shadow.normalBias = 0.002;
  scene.add(sun, sun.target);
  return { info: { ...info, lamp: { pos: [0.5, 2, 0.5], target: [0.5, 0, 0], color: '#ffffff', angle: 1 } }, park: m, lamp: sun, terrain, update() {} };
}
