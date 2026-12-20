// The fingerboard. Board space (three.js): nose -Z, up +Y, origin on the ground under the deck centre.
import * as THREE from 'three';

export class Board {
  constructor(gltf, info, materials) {
    this.info = info;
    this.root = new THREE.Group();
    this.root.name = 'boardRoot';
    this.model = gltf.scene;
    this.root.add(this.model);
    this.wheels = [];
    this.model.traverse((o) => {
      if (o.isMesh) {
        o.castShadow = true;
        o.receiveShadow = true;
        const m = materials[o.material.name];
        if (m) o.material = m;
      }
      if (o.name.startsWith('wheel_')) this.wheels.push(o);
    });
    this.wheelAngle = 0;
  }

  /** Height of the deck's top surface above the ground plane of the board, at board-local (x, z). */
  topHeight(x, z) {
    const b = this.info;
    const y = -z; // Blender's +Y is the nose
    const d = Math.max(0, Math.abs(y) - b.kickStart);
    const s = Math.tan((b.kickAngleDeg * Math.PI) / 180);
    const d1 = b.kickRadius * s;
    const rise = d < d1 ? (d * d) / (2 * b.kickRadius) : (d1 * d1) / (2 * b.kickRadius) + (d - d1) * s;
    const xn = THREE.MathUtils.clamp(x / (b.width / 2), -1, 1);
    const fade = 1 - 0.55 * Math.min(1, Math.max(0, Math.abs(y) - b.kickStart) / 0.018);
    return b.deckTop + rise + b.concave * fade * xn * xn;
  }

  /** A point on the grip tape and its normal, in world space. (x across, z along; nose is -z) */
  deckPoint(x, z, outPoint, outNormal) {
    const e = 0.0006;
    const h = this.topHeight(x, z);
    const hx = this.topHeight(x + e, z) - this.topHeight(x - e, z);
    const hz = this.topHeight(x, z + e) - this.topHeight(x, z - e);
    outPoint.set(x, h, z).applyMatrix4(this.root.matrixWorld);
    outNormal.set(-hx / (2 * e), 1, -hz / (2 * e)).normalize().transformDirection(this.root.matrixWorld);
    return outPoint;
  }

  /** Roll the wheels by a travelled distance (metres, positive toward the nose). */
  roll(distance) {
    this.wheelAngle -= distance / this.info.wheelRadius;
    for (const w of this.wheels) w.rotation.x = this.wheelAngle;
  }
}

export async function loadBoard(loader, materials, base = './assets/') {
  const [gltf, info] = await Promise.all([
    loader.loadAsync(base + 'board.glb'),
    fetch(base + 'board.json').then((r) => r.json()),
  ]);
  return new Board(gltf, info, materials);
}
