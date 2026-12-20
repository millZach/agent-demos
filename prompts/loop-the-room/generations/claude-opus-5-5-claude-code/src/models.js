// The cars and the things they carry, put together from the sculpted models in toys.js.
import * as THREE from 'three';
import { geo, toyMat } from './toys.js';

export const KINDS = ['you', 'muscle', 'bug', 'toast', 'van', 'night'];
export const SWATCH = ['#2f7bff', '#3fbf1f', '#ffd21a', '#e4312b', '#ff5fa2', '#8a4bd8'];
const AXLES = { you: [0.68, 0.66, 0.24, 0.27], muscle: [0.7, 0.66, 0.25, 0.3], bug: [0.72, 0.62, 0.3, 0.4], toast: [0.66, 0.62, 0.24, 0.34], van: [0.7, 0.66, 0.25, 0.25], night: [0.74, 0.7, 0.26, 0.28] }; // front axle, rear axle, front size, rear size
export function makeCar(i) {
  const kind = KINDS[i], g = new THREE.Group(), m = new THREE.Mesh(geo(kind), toyMat({ paint: true })); m.castShadow = m.receiveShadow = true; g.add(m); g.userData.glow = m.material.userData.glow.value;
  const [f, r, rf, rr] = AXLES[kind], x = kind === 'bug' ? 0.5 : kind === 'toast' ? 0.49 : 0.47;
  g.userData.wheels = [[-x, rf, -f, rf], [x, rf, -f, rf], [-x, rr, r, rr], [x, rr, r, rr]]; // x, y, z, radius
  return g;
}
export function wheelMesh(count) {
  const base = geo('wheel'), g = new THREE.BufferGeometry(); g.index = base.index; for (const k in base.attributes) g.setAttribute(k, base.attributes[k]); g.setAttribute('glow', new THREE.InstancedBufferAttribute(new Float32Array(count * 3).fill(1), 3));
  const w = new THREE.InstancedMesh(g, toyMat({ many: true }), count); w.castShadow = w.receiveShadow = true; w.frustumCulled = false; return w;
}
// the soft dark patch under a car, where the room's light cannot get in
export function underShadow(count) {
  const c = document.createElement('canvas'); c.width = 64; c.height = 128; const x = c.getContext('2d'), d = x.createImageData(64, 128);
  for (let j = 0; j < 128; j++) for (let i = 0; i < 64; i++) { const u = Math.max(0, Math.abs((i + 0.5) / 32 - 1) - 0.42) / 0.58, v = Math.max(0, Math.abs((j + 0.5) / 64 - 1) - 0.62) / 0.38, r = Math.min(1, Math.hypot(u, v)); d.data[(j * 64 + i) * 4 + 3] = 255 * (1 - r) ** 2 * (1 + 2 * r) * 0.82; }
  x.putImageData(d, 0, 0); const t = new THREE.CanvasTexture(c);
  const m = new THREE.InstancedMesh(new THREE.PlaneGeometry(1.75, 2.95).rotateX(-Math.PI / 2).translate(0, 0.035, 0), new THREE.MeshBasicMaterial({ map: t, color: '#120600', transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -3 }), count); m.frustumCulled = false; m.renderOrder = 1; return m;
}
