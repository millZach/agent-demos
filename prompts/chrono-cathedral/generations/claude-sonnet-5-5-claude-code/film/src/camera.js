// One continuous take: cubic Hermite through timed keys (C1 continuous, so the
// glide never kinks), plus the viewer's free orbit.
import * as THREE from 'three';
import { CAMERA_KEYS, ROSE_CENTER } from './timeline.js';

const flat = CAMERA_KEYS.map(([t, p, q, fov, roll]) => ({ t, v: [...p, ...q, fov, roll] }));
const slopes = flat.map((k, i) => {
  const a = flat[Math.max(i - 1, 0)], b = flat[Math.min(i + 1, flat.length - 1)];
  const ease = i === flat.length - 1 ? 0.25 : i === 0 ? 0.8 : 1;
  return k.v.map((_, j) => ((b.v[j] - a.v[j]) / (b.t - a.t || 1)) * ease);
});

export function sampleCamera(t) {
  let i = 0;
  while (i < flat.length - 2 && t > flat[i + 1].t) i++;
  const a = flat[i], b = flat[i + 1];
  const h = b.t - a.t;
  const u = Math.min(Math.max((t - a.t) / h, 0), 1);
  const u2 = u * u, u3 = u2 * u;
  const v = a.v.map((p, j) => (2 * u3 - 3 * u2 + 1) * p + (u3 - 2 * u2 + u) * h * slopes[i][j]
    + (-2 * u3 + 3 * u2) * b.v[j] + (u3 - u2) * h * slopes[i + 1][j]);
  return { pos: v.slice(0, 3), target: v.slice(3, 6), fov: v[6], roll: v[7] };
}

// Is a point standing between the lens and the heart of the Rose Window while the
// window is the subject of the shot?
const sight = [];
for (let t = 17; t <= 24; t += 0.5) {
  const eye = sampleCamera(t).pos;
  sight.push([eye, ROSE_CENTER.map((c, i) => c - eye[i])]);
}
export function blocksTheRose(x, y, z) {
  return sight.some(([eye, ray]) => {
    const p = [x - eye[0], y - eye[1], z - eye[2]];
    const len2 = ray[0] ** 2 + ray[1] ** 2 + ray[2] ** 2;
    const u = (p[0] * ray[0] + p[1] * ray[1] + p[2] * ray[2]) / len2;
    if (u <= 0.02 || u >= 0.92) return false;
    const off = Math.hypot(p[0] - ray[0] * u, p[1] - ray[1] * u, p[2] - ray[2] * u);
    return off < 4 + u * Math.sqrt(len2) * 0.13;
  });
}

export function poseCamera(camera, t) {
  const s = sampleCamera(t);
  camera.position.fromArray(s.pos);
  camera.up.set(0, 1, 0);
  camera.lookAt(...s.target);
  camera.rotateZ(THREE.MathUtils.degToRad(s.roll));
  camera.fov = s.fov;
  camera.updateProjectionMatrix();
  camera.updateMatrixWorld(true);
}

export class Orbit {
  constructor() {
    this.on = false;
    this.target = new THREE.Vector3();
    this.sph = new THREE.Spherical();
  }

  start(camera, t) {
    const s = sampleCamera(t);
    const dir = new THREE.Vector3().fromArray(s.target).sub(camera.position);
    const reach = Math.min(dir.length(), 70);
    this.target.copy(camera.position).addScaledVector(dir.normalize(), reach);
    this.sph.setFromVector3(camera.position.clone().sub(this.target));
    this.fov = camera.fov;
    this.on = true;
  }

  rotate(dx, dy) {
    this.sph.theta -= dx * 0.005;
    this.sph.phi = Math.min(Math.max(this.sph.phi - dy * 0.005, 0.08), Math.PI - 0.08);
  }

  zoom(delta) {
    this.sph.radius = Math.min(Math.max(this.sph.radius * Math.exp(delta * 0.0011), 6), 700);
  }

  apply(camera) {
    camera.position.setFromSpherical(this.sph).add(this.target);
    camera.up.set(0, 1, 0);
    camera.lookAt(this.target);
    camera.fov = this.fov;
    camera.updateProjectionMatrix();
    camera.updateMatrixWorld(true);
  }
}
