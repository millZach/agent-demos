// A hand-drawn arrow over each place in the park where a ticked goal is done.
import * as THREE from 'three';

export const PAPER = { 1: '#ffe169', 2: '#ffb0a8', 3: '#9fd8f2' }; // the colour says how hard it is
const SIZE = 0.032, FAR = 0.42; // metres; further from the camera than this it grows, so that it can still be seen
const NEAR = [0.24, 0.33]; // and this close it goes away: it would hang between the camera and the board

function paint(level) {
  const c = document.createElement('canvas'), x = c.getContext('2d'); c.width = c.height = 256;
  x.lineCap = x.lineJoin = 'round'; const way = new Path2D('M128 40Q122 110 129 196M70 138Q104 168 129 204Q150 168 188 132');
  x.strokeStyle = '#15130f'; x.lineWidth = 58; x.stroke(way); x.strokeStyle = PAPER[level]; x.lineWidth = 30; x.stroke(way);
  const map = new THREE.CanvasTexture(c); map.colorSpace = THREE.SRGBColorSpace; map.anisotropy = 4;
  const mat = new THREE.MeshBasicMaterial({ map, alphaTest: 0.5, color: 0xd8d8d8, blending: THREE.NoBlending });
  mat.onBeforeCompile = (s) => { s.fragmentShader = s.fragmentShader.replace('#include <dithering_fragment>', '#include <dithering_fragment>\ngl_FragColor.a = -1.0; // never out of focus, see SPLIT_FRAG in lens-shaders.js'); };
  return mat;
}

export class Arrows {
  constructor(scene, terrain) {
    this.terrain = terrain; this.list = []; this.root = new THREE.Group(); this.root.name = 'arrows'; scene.add(this.root);
    this.geo = new THREE.PlaneGeometry(1, 1); this.mats = {}; this.time = 0;
  }

  /** One for each of these goals. Those that stay keep hanging; the others go. */
  put(goals) {
    for (const a of this.list) a.want = goals.includes(a.goal);
    for (const goal of goals) if (!this.list.some((a) => a.goal === goal)) {
      const mesh = new THREE.Mesh(this.geo, this.mats[goal.level] ??= paint(goal.level)); mesh.visible = false; this.root.add(mesh);
      this.list.push({ goal, mesh, want: true, up: 0, y: Math.max(0, this.terrain.height(...goal.mark)) });
    }
    // two at the same place hang side by side
    const seen = []; for (const a of this.list) if (a.want) { const key = a.goal.mark.join(); a.beside = seen.filter((k) => k === key).length; seen.push(key); }
  }

  update(dt, camera) {
    this.time += dt;
    for (const a of this.list) {
      const { mesh } = a, [x, z] = a.goal.mark, dx = camera.position.x - x, dz = camera.position.z - z, d = Math.hypot(dx, dz, camera.position.y - a.y);
      a.up += ((a.want && d > (a.up > 0.5 ? NEAR[0] : NEAR[1]) ? 1 : 0) - a.up) * (1 - Math.exp(-dt * 11));
      mesh.visible = a.up > 0.02; if (!mesh.visible) continue;
      const s = SIZE * Math.min(3, Math.max(1, d / FAR)), turn = mesh.rotation.y = Math.atan2(dx, dz), off = a.beside * s * 1.12;
      mesh.scale.setScalar(s * a.up); mesh.position.set(x + Math.cos(turn) * off, a.y + 0.055 + s * 0.5 + Math.sin(this.time * 4) * 0.004, z - Math.sin(turn) * off);
    }
    this.list = this.list.filter((a) => a.want || a.up > 0.02 || (a.mesh.removeFromParent(), false));
  }
}
