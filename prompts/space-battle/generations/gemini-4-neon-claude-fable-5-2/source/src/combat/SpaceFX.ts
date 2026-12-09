import * as THREE from 'three';

const DUST_COUNT = 70;
const DUST_BOX = 175;
const DUST_HALF = DUST_BOX * 0.5;

const WARP_STREAKS = 180;
const MAX_TRAIL_SEGMENTS = 640;

interface TrailPool {
  readonly mesh: THREE.InstancedMesh;
  readonly capacity: number;
  count: number;
  readonly px: Float32Array;
  readonly py: Float32Array;
  readonly pz: Float32Array;
  readonly dx: Float32Array;
  readonly dy: Float32Array;
  readonly dz: Float32Array;
  readonly width: Float32Array;
  readonly length: Float32Array;
  readonly age: Float32Array;
  readonly maxAge: Float32Array;
  readonly r: Float32Array;
  readonly g: Float32Array;
  readonly b: Float32Array;
}

/**
 * SpaceFX handles:
 * 1. Subtle wrapping space-dust velocity motes around the camera (clean depth cue, never noisy scratches).
 * 2. Warp jump-in star-streak flash on battle launch.
 * 3. Zero-GC pooled slender engine exhaust & ordnance contrails.
 */
export class SpaceFX {
  private readonly root = new THREE.Group();

  // 1. Space dust streaks
  private readonly dustPos: Float32Array;
  private readonly dustVerts: Float32Array;
  private readonly dustGeom: THREE.BufferGeometry;
  private readonly dustMat: THREE.LineBasicMaterial;
  private readonly dustLines: THREE.LineSegments;
  private dustInitialized = false;

  // 2. Warp jump-in tunnel
  private readonly hyperGroup = new THREE.Group();
  private readonly hyperBaseAngles: Float32Array;
  private readonly hyperBaseRadii: Float32Array;
  private readonly hyperBaseZ: Float32Array;
  private readonly hyperVerts: Float32Array;
  private readonly hyperGeom: THREE.BufferGeometry;
  private readonly hyperMat: THREE.LineBasicMaterial;
  private readonly hyperLines: THREE.LineSegments;
  private hyperActive = false;
  private hyperAge = 0;
  private hyperDuration = 1.2;

  // 3. Slender engine & ordnance contrail pool
  private readonly trailGeom: THREE.CylinderGeometry;
  private readonly trailMat: THREE.MeshBasicMaterial;
  private readonly trails: TrailPool;

  // Scratch math
  private readonly tmpPos = new THREE.Vector3();
  private readonly tmpDir = new THREE.Vector3();
  private readonly tmpScale = new THREE.Vector3();
  private readonly tmpQuat = new THREE.Quaternion();
  private readonly tmpMat = new THREE.Matrix4();
  private readonly tmpColor = new THREE.Color();
  private readonly upAxis = new THREE.Vector3(0, 1, 0);
  private readonly prevCamPos = new THREE.Vector3();
  private readonly inferredCamVel = new THREE.Vector3();

  constructor(private readonly scene: THREE.Scene) {
    this.root.name = 'BRICK_SpaceFX';
    this.scene.add(this.root);

    // --- 1. Restrained space dust speed motes (#31 #4) ---
    this.dustPos = new Float32Array(DUST_COUNT * 3);
    this.dustVerts = new Float32Array(DUST_COUNT * 6);
    for (let i = 0; i < DUST_COUNT; i++) {
      this.dustPos[i * 3] = (Math.random() - 0.5) * DUST_BOX;
      this.dustPos[i * 3 + 1] = (Math.random() - 0.5) * DUST_BOX;
      this.dustPos[i * 3 + 2] = (Math.random() - 0.5) * DUST_BOX;
    }

    this.dustGeom = new THREE.BufferGeometry();
    const dustAttr = new THREE.BufferAttribute(this.dustVerts, 3);
    dustAttr.setUsage(THREE.DynamicDrawUsage);
    this.dustGeom.setAttribute('position', dustAttr);

    this.dustMat = new THREE.LineBasicMaterial({
      color: 0xc2ddf5,
      transparent: true,
      opacity: 0.16,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
      toneMapped: false,
    });
    this.dustLines = new THREE.LineSegments(this.dustGeom, this.dustMat);
    this.dustLines.frustumCulled = false;
    this.root.add(this.dustLines);

    // --- 2. Warp jump-in star-streak tunnel ---
    this.hyperBaseAngles = new Float32Array(WARP_STREAKS);
    this.hyperBaseRadii = new Float32Array(WARP_STREAKS);
    this.hyperBaseZ = new Float32Array(WARP_STREAKS);
    this.hyperVerts = new Float32Array(WARP_STREAKS * 6);

    for (let i = 0; i < WARP_STREAKS; i++) {
      this.hyperBaseAngles[i] = Math.random() * Math.PI * 2;
      this.hyperBaseRadii[i] = 14 + Math.pow(Math.random(), 0.72) * 95;
      this.hyperBaseZ[i] = -24 - Math.random() * 240;
    }

    this.hyperGeom = new THREE.BufferGeometry();
    const hyperAttr = new THREE.BufferAttribute(this.hyperVerts, 3);
    hyperAttr.setUsage(THREE.DynamicDrawUsage);
    this.hyperGeom.setAttribute('position', hyperAttr);

    this.hyperMat = new THREE.LineBasicMaterial({
      color: new THREE.Color(1.0, 1.4, 2.0),
      transparent: true,
      opacity: 0,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
      toneMapped: false,
    });

    this.hyperLines = new THREE.LineSegments(this.hyperGeom, this.hyperMat);
    this.hyperLines.frustumCulled = false;
    this.hyperGroup.add(this.hyperLines);
    this.hyperGroup.visible = false;
    this.root.add(this.hyperGroup);

    // --- 3. Slender pooled engine / ordnance glow trails (#31 #5) ---
    this.trailGeom = new THREE.CylinderGeometry(0.08, 0.34, 1.0, 6, 1, false);
    this.trailMat = new THREE.MeshBasicMaterial({
      color: 0xffffff,
      transparent: true,
      opacity: 0.44,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
      toneMapped: false,
    });

    const mesh = new THREE.InstancedMesh(
      this.trailGeom,
      this.trailMat,
      MAX_TRAIL_SEGMENTS
    );
    mesh.frustumCulled = false;
    mesh.count = 0;
    mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    const white = new THREE.Color(0xffffff);
    for (let i = 0; i < MAX_TRAIL_SEGMENTS; i++) {
      mesh.setColorAt(i, white);
    }
    if (mesh.instanceColor) {
      mesh.instanceColor.setUsage(THREE.DynamicDrawUsage);
      mesh.instanceColor.needsUpdate = true;
    }
    this.root.add(mesh);

    this.trails = {
      mesh,
      capacity: MAX_TRAIL_SEGMENTS,
      count: 0,
      px: new Float32Array(MAX_TRAIL_SEGMENTS),
      py: new Float32Array(MAX_TRAIL_SEGMENTS),
      pz: new Float32Array(MAX_TRAIL_SEGMENTS),
      dx: new Float32Array(MAX_TRAIL_SEGMENTS),
      dy: new Float32Array(MAX_TRAIL_SEGMENTS),
      dz: new Float32Array(MAX_TRAIL_SEGMENTS),
      width: new Float32Array(MAX_TRAIL_SEGMENTS),
      length: new Float32Array(MAX_TRAIL_SEGMENTS),
      age: new Float32Array(MAX_TRAIL_SEGMENTS),
      maxAge: new Float32Array(MAX_TRAIL_SEGMENTS),
      r: new Float32Array(MAX_TRAIL_SEGMENTS),
      g: new Float32Array(MAX_TRAIL_SEGMENTS),
      b: new Float32Array(MAX_TRAIL_SEGMENTS),
    };
  }

  private dustEnabled = true;

  reset(): void {
    this.trails.count = 0;
    this.trails.mesh.count = 0;
    this.hyperActive = false;
    this.hyperGroup.visible = false;
    this.dustInitialized = false;
    this.dustEnabled = true;
    this.dustLines.visible = true;
  }

  /** Hide or show space-dust speed streaks (auto-hidden during Victory Orbit / End Card!). */
  setSpaceDustVisible(visible: boolean): void {
    this.dustEnabled = visible;
    this.dustLines.visible = visible;
  }

  /**
   * Temporarily reveal all SpaceFX pools off-camera so upfront `renderer.compile()` compiles every shader.
   */
  setPrewarmState(enable: boolean): void {
    if (enable) {
      if (this.trails.mesh.count === 0) {
        this.tmpPos.set(0, -9999, 0);
        this.tmpQuat.identity();
        this.tmpScale.setScalar(0.0001);
        this.tmpMat.compose(this.tmpPos, this.tmpQuat, this.tmpScale);
        this.trails.mesh.setMatrixAt(0, this.tmpMat);
        this.trails.mesh.instanceMatrix.needsUpdate = true;
        this.trails.mesh.count = 1;
      }
      this.trails.mesh.visible = true;
      this.hyperGroup.visible = true;
      this.dustLines.visible = true;
    } else {
      this.trails.mesh.count = this.trails.count;
      this.hyperGroup.visible = this.hyperActive;
    }
  }

  triggerWarpFlash(duration = 1.2): void {
    this.hyperActive = true;
    this.hyperAge = 0;
    this.hyperDuration = Math.max(0.4, duration);
    this.hyperGroup.visible = true;
  }

  emitTrail(
    position: THREE.Vector3,
    direction: THREE.Vector3,
    colorHex: number,
    width: number,
    length: number,
    lifetime: number,
    hdrBoost = 0.9
  ): void {
    const t = this.trails;
    let idx: number;
    if (t.count < t.capacity) {
      idx = t.count++;
    } else {
      idx = Math.floor(Math.random() * t.capacity);
    }

    const lenSq = direction.lengthSq();
    if (lenSq > 0.0001) {
      const inv = 1 / Math.sqrt(lenSq);
      t.dx[idx] = direction.x * inv;
      t.dy[idx] = direction.y * inv;
      t.dz[idx] = direction.z * inv;
    } else {
      t.dx[idx] = 0;
      t.dy[idx] = 0;
      t.dz[idx] = -1;
    }

    t.px[idx] = position.x;
    t.py[idx] = position.y;
    t.pz[idx] = position.z;
    t.width[idx] = width;
    t.length[idx] = length;
    t.age[idx] = 0;
    t.maxAge[idx] = lifetime;

    this.tmpColor.setHex(colorHex);
    t.r[idx] = this.tmpColor.r * hdrBoost;
    t.g[idx] = this.tmpColor.g * hdrBoost;
    t.b[idx] = this.tmpColor.b * hdrBoost;
  }

  update(
    dt: number,
    camera: THREE.Camera,
    cameraVelocity: THREE.Vector3,
    playerBoosting: boolean
  ): void {
    const safeDt = Math.min(dt, 0.05);

    const camPos = camera.position;
    if (!this.dustInitialized) {
      this.dustInitialized = true;
      this.prevCamPos.copy(camPos);
      for (let i = 0; i < DUST_COUNT; i++) {
        this.dustPos[i * 3] = camPos.x + (Math.random() - 0.5) * DUST_BOX;
        this.dustPos[i * 3 + 1] = camPos.y + (Math.random() - 0.5) * DUST_BOX;
        this.dustPos[i * 3 + 2] = camPos.z + (Math.random() - 0.5) * DUST_BOX;
      }
    }

    let vx = cameraVelocity.x;
    let vy = cameraVelocity.y;
    let vz = cameraVelocity.z;
    if (vx * vx + vy * vy + vz * vz < 0.25 && safeDt > 0.0001) {
      this.inferredCamVel.subVectors(camPos, this.prevCamPos).divideScalar(safeDt);
      vx = this.inferredCamVel.x;
      vy = this.inferredCamVel.y;
      vz = this.inferredCamVel.z;
    }
    this.prevCamPos.copy(camPos);

    if (this.dustEnabled) {
      this.dustLines.visible = true;
      this.updateSpaceDust(camPos, vx, vy, vz, playerBoosting);
    } else {
      this.dustLines.visible = false;
    }
    this.updateWarp(safeDt, camera);
    this.updateTrails(safeDt, camPos);
  }

  private updateSpaceDust(
    camPos: THREE.Vector3,
    vx: number,
    vy: number,
    vz: number,
    boosting: boolean
  ): void {
    const speed = Math.hypot(vx, vy, vz);
    const invSpeed = speed > 0.5 ? 1 / speed : 0;

    // Restrained crisp speed motes (#31 #4): max streak 4.0 normal, 8.5 boosted; opacity <= 0.18 / 0.35
    const streakLen = boosting
      ? Math.min(8.5, 2.5 + speed * 0.045)
      : Math.min(4.0, 0.7 + speed * 0.032);

    const sx = invSpeed > 0 ? vx * invSpeed * streakLen : 0;
    const sy = invSpeed > 0 ? vy * invSpeed * streakLen : 0;
    const sz = invSpeed > 0 ? vz * invSpeed * streakLen : -0.75;

    const verts = this.dustVerts;
    const pos = this.dustPos;

    for (let i = 0; i < DUST_COUNT; i++) {
      const pIdx = i * 3;
      let px = pos[pIdx];
      let py = pos[pIdx + 1];
      let pz = pos[pIdx + 2];

      const dx = px - camPos.x;
      const dy = py - camPos.y;
      const dz = pz - camPos.z;
      if (dx > DUST_HALF) px -= Math.ceil((dx - DUST_HALF) / DUST_BOX) * DUST_BOX;
      else if (dx < -DUST_HALF) px += Math.ceil((-dx - DUST_HALF) / DUST_BOX) * DUST_BOX;

      if (dy > DUST_HALF) py -= Math.ceil((dy - DUST_HALF) / DUST_BOX) * DUST_BOX;
      else if (dy < -DUST_HALF) py += Math.ceil((-dy - DUST_HALF) / DUST_BOX) * DUST_BOX;

      if (dz > DUST_HALF) pz -= Math.ceil((dz - DUST_HALF) / DUST_BOX) * DUST_BOX;
      else if (dz < -DUST_HALF) pz += Math.ceil((-dz - DUST_HALF) / DUST_BOX) * DUST_BOX;

      pos[pIdx] = px;
      pos[pIdx + 1] = py;
      pos[pIdx + 2] = pz;

      const vIdx = i * 6;
      verts[vIdx] = px;
      verts[vIdx + 1] = py;
      verts[vIdx + 2] = pz;
      verts[vIdx + 3] = px - sx;
      verts[vIdx + 4] = py - sy;
      verts[vIdx + 5] = pz - sz;
    }

    this.dustMat.opacity = boosting
      ? 0.35
      : Math.min(0.18, 0.06 + speed * 0.0014);
    if (boosting) {
      this.dustMat.color.setRGB(0.85, 1.15, 1.4);
    } else {
      this.dustMat.color.setRGB(0.78, 0.86, 0.96);
    }
    (this.dustGeom.attributes.position as THREE.BufferAttribute).needsUpdate = true;
  }

  private updateWarp(dt: number, camera: THREE.Camera): void {
    if (!this.hyperActive) return;

    this.hyperAge += dt;
    const t = this.hyperAge / this.hyperDuration;
    if (t >= 1) {
      this.hyperActive = false;
      this.hyperGroup.visible = false;
      return;
    }

    this.hyperGroup.position.copy(camera.position);
    this.hyperGroup.quaternion.copy(camera.quaternion);

    const ease = 1 - Math.pow(1 - t, 2.6);
    const streakLen = Math.max(1.2, 165 * (1 - ease));
    const zShift = ease * 130;
    const verts = this.hyperVerts;

    for (let i = 0; i < WARP_STREAKS; i++) {
      const a = this.hyperBaseAngles[i];
      const r = this.hyperBaseRadii[i];
      const x = Math.cos(a) * r;
      const y = Math.sin(a) * r;
      const zFront = this.hyperBaseZ[i] + zShift;
      const zBack = zFront - streakLen;

      const vIdx = i * 6;
      verts[vIdx] = x;
      verts[vIdx + 1] = y;
      verts[vIdx + 2] = zFront;
      verts[vIdx + 3] = x;
      verts[vIdx + 4] = y;
      verts[vIdx + 5] = zBack;
    }

    const alpha = t < 0.14 ? t / 0.14 : Math.pow(1 - (t - 0.14) / 0.86, 1.7);
    this.hyperMat.opacity = Math.min(0.72, alpha * 0.72);
    const glow = 0.95 + 1.1 * (1 - t);
    this.hyperMat.color.setRGB(0.75 * glow, 1.1 * glow, 1.65 * glow);
    (this.hyperGeom.attributes.position as THREE.BufferAttribute).needsUpdate = true;
  }

  private updateTrails(dt: number, camPos: THREE.Vector3): void {
    const t = this.trails;
    let i = 0;
    while (i < t.count) {
      const nextAge = t.age[i] + dt;
      const maxAge = t.maxAge[i];
      if (nextAge >= maxAge) {
        const last = t.count - 1;
        if (i !== last) {
          t.px[i] = t.px[last];
          t.py[i] = t.py[last];
          t.pz[i] = t.pz[last];
          t.dx[i] = t.dx[last];
          t.dy[i] = t.dy[last];
          t.dz[i] = t.dz[last];
          t.width[i] = t.width[last];
          t.length[i] = t.length[last];
          t.age[i] = t.age[last];
          t.maxAge[i] = t.maxAge[last];
          t.r[i] = t.r[last];
          t.g[i] = t.g[last];
          t.b[i] = t.b[last];
        }
        t.count = last;
        continue;
      }

      t.age[i] = nextAge;
      const life = 1 - nextAge / maxAge;
      const w = t.width[i] * (0.2 + 0.8 * life);
      const len = t.length[i] * (0.45 + 0.55 * life);

      this.tmpPos.set(t.px[i], t.py[i], t.pz[i]);
      this.tmpDir.set(t.dx[i], t.dy[i], t.dz[i]);
      if (this.tmpDir.y < -0.9999) {
        this.tmpQuat.set(1, 0, 0, 0);
      } else {
        this.tmpQuat.setFromUnitVectors(this.upAxis, this.tmpDir);
      }
      this.tmpScale.set(w, len, w);
      this.tmpMat.compose(this.tmpPos, this.tmpQuat, this.tmpScale);
      t.mesh.setMatrixAt(i, this.tmpMat);

      // Gently attenuate trails very close to camera so chase view stays crisp
      const dSq = this.tmpPos.distanceToSquared(camPos);
      const camFade = dSq < 22 * 22 ? Math.max(0.2, Math.sqrt(dSq) / 22) : 1.0;

      const fade = life * life * camFade;
      this.tmpColor.setRGB(t.r[i] * fade, t.g[i] * fade, t.b[i] * fade);
      t.mesh.setColorAt(i, this.tmpColor);

      i++;
    }

    t.mesh.count = t.count;
    if (t.count > 0) {
      t.mesh.instanceMatrix.needsUpdate = true;
      if (t.mesh.instanceColor) {
        t.mesh.instanceColor.needsUpdate = true;
      }
    }
  }

  dispose(): void {
    this.reset();
    this.scene.remove(this.root);
    this.dustGeom.dispose();
    this.dustMat.dispose();
    this.hyperGeom.dispose();
    this.hyperMat.dispose();
    this.trailGeom.dispose();
    this.trailMat.dispose();
    this.trails.mesh.dispose();
  }
}
