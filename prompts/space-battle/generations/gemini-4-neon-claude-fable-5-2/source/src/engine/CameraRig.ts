import * as THREE from 'three';
import type { CameraMode, Faction, ShipSpec } from '../types';

const WORLD_UP = new THREE.Vector3(0, 1, 0);
const LOCAL_FORWARD = new THREE.Vector3(0, 0, -1);
const LOCAL_RIGHT = new THREE.Vector3(1, 0, 0);

/**
 * Manages Hangar museum-brochure auto-fit camera (55-65% of free viewport left of spec card,
 * hero 14 deg elevation, pad excluded), calm horizon-blended Chase cam (E8),
 * crisp recessed-tile brick Cockpit cam, and QA/Victory showcase framing.
 */
export class CameraRig {
  public readonly camera: THREE.PerspectiveCamera;
  public readonly velocity = new THREE.Vector3();

  private mode: CameraMode = 'chase';
  // Front-right 3/4 showcase angle (-Z nose forward) at heroic ~14° elevation (#52 #1)
  private hangarYaw = 2.52;
  private hangarPitch = 0.24;
  private hangarZoomOffset = 0;
  private hangarAutoSpinPause = 0;

  private readonly hangarCenter = new THREE.Vector3(0, 0, 0);
  private readonly hangarLookOffset = new THREE.Vector3(0, 0, 0);
  private readonly hangarTargetLookOffset = new THREE.Vector3(0, 0, 0);
  private readonly hangarLookAt = new THREE.Vector3(0, 0, 0);
  private hangarFitDistance = 20;
  private hangarTargetDistance = 20;
  private hangarViewportW = 1280;
  private hangarViewportH = 720;
  private hangarPadRadius = 0;
  private hangarPadBottomY = -3;
  private hangarPadCenterX = 0;
  private hangarPadCenterZ = 0;
  private hangarVertices: Float32Array = new Float32Array(0);
  private hangarViewOffsetActive = false;

  private trauma = 0;
  private currentFov = 60;
  private initializedChase = false;
  private orbitTime = 0;

  // Optional QA/Cinematic camera override
  private qaOverrideActive = false;
  private readonly qaPos = new THREE.Vector3();
  private readonly qaLookAt = new THREE.Vector3();

  // Lightweight brick cockpit canopy frame mounted directly to camera
  private readonly cockpitFrame = new THREE.Group();
  private cockpitDashMat: THREE.MeshStandardMaterial | null = null;

  // Reusable scratch objects
  private readonly prevCamPos = new THREE.Vector3();
  private readonly desiredPos = new THREE.Vector3();
  private readonly desiredLook = new THREE.Vector3();
  private readonly smoothedLook = new THREE.Vector3();
  private readonly tmpVec = new THREE.Vector3();
  private readonly tmpFwd = new THREE.Vector3();
  private readonly tmpRight = new THREE.Vector3();
  private readonly tmpShipUp = new THREE.Vector3();
  private readonly tmpTargetUp = new THREE.Vector3();
  private readonly tmpShake = new THREE.Vector3();
  private readonly tmpMat = new THREE.Matrix4();
  private readonly tmpInstMat = new THREE.Matrix4();
  private readonly tmpWorldMat = new THREE.Matrix4();
  private readonly tmpQuat = new THREE.Quaternion();
  private readonly tmpBox = new THREE.Box3();
  private readonly tmpSize = new THREE.Vector3();
  private readonly tmpDir = new THREE.Vector3();
  private readonly tmpCamRight = new THREE.Vector3();
  private readonly tmpCamUp = new THREE.Vector3();

  constructor(camera: THREE.PerspectiveCamera, scene: THREE.Scene) {
    this.camera = camera;
    this.buildCockpitFrame();
    this.camera.add(this.cockpitFrame);
    scene.add(this.camera);
    this.cockpitFrame.visible = false;
  }

  private buildCockpitFrame(): void {
    this.cockpitFrame.name = 'BrickCockpitFrame';

    const strutMat = new THREE.MeshPhysicalMaterial({
      color: 0x22262e,
      roughness: 0.38,
      metalness: 0.2,
      clearcoat: 0.28,
    });

    const trimMat = new THREE.MeshPhysicalMaterial({
      color: 0x4c535e,
      roughness: 0.34,
      metalness: 0.14,
      clearcoat: 0.35,
    });

    const wellMat = new THREE.MeshStandardMaterial({
      color: 0x101318,
      roughness: 0.7,
    });

    this.cockpitDashMat = new THREE.MeshStandardMaterial({
      color: 0x38bdf8,
      emissive: 0x1888d8,
      emissiveIntensity: 0.9,
      roughness: 0.25,
    });

    const leftStrut = new THREE.Mesh(new THREE.BoxGeometry(0.048, 1.15, 0.055), strutMat);
    leftStrut.position.set(-0.79, 0.05, -0.82);
    leftStrut.rotation.z = -0.26;
    leftStrut.rotation.y = 0.18;
    this.cockpitFrame.add(leftStrut);

    const rightStrut = new THREE.Mesh(new THREE.BoxGeometry(0.048, 1.15, 0.055), strutMat);
    rightStrut.position.set(0.79, 0.05, -0.82);
    rightStrut.rotation.z = 0.26;
    rightStrut.rotation.y = -0.18;
    this.cockpitFrame.add(rightStrut);

    const topBar = new THREE.Mesh(new THREE.BoxGeometry(1.36, 0.042, 0.055), strutMat);
    topBar.position.set(0, 0.57, -0.82);
    this.cockpitFrame.add(topBar);

    const dashBase = new THREE.Mesh(new THREE.BoxGeometry(1.26, 0.13, 0.22), strutMat);
    dashBase.position.set(0, -0.5, -0.78);
    dashBase.rotation.x = 0.25;
    this.cockpitFrame.add(dashBase);

    const dashRim = new THREE.Mesh(new THREE.BoxGeometry(1.18, 0.026, 0.055), trimMat);
    dashRim.position.set(0, -0.425, -0.74);
    this.cockpitFrame.add(dashRim);

    // Crisp recessed square brick indicator tiles instead of glowing pill bulbs (#52 #5)
    const bezelGeo = new THREE.BoxGeometry(0.046, 0.014, 0.032);
    const tileGeo = new THREE.BoxGeometry(0.032, 0.01, 0.02);
    const amberMat = new THREE.MeshStandardMaterial({
      color: 0xe6a82e,
      emissive: 0xc27814,
      emissiveIntensity: 0.85,
      roughness: 0.28,
    });
    const tileXs = [-0.26, -0.17, -0.09, 0.09, 0.17, 0.26];
    tileXs.forEach((sx, i) => {
      const bezel = new THREE.Mesh(bezelGeo, wellMat);
      bezel.position.set(sx, -0.417, -0.74);
      this.cockpitFrame.add(bezel);

      const tile = new THREE.Mesh(tileGeo, i % 2 === 0 ? this.cockpitDashMat! : amberMat);
      tile.position.set(sx, -0.413, -0.738);
      this.cockpitFrame.add(tile);
    });
  }

  public setFactionTheme(faction: Faction): void {
    if (!this.cockpitDashMat) return;
    if (faction === 'light') {
      this.cockpitDashMat.color.setHex(0x38bdf8);
      this.cockpitDashMat.emissive.setHex(0x1888d8);
    } else {
      this.cockpitDashMat.color.setHex(0x28e058);
      this.cockpitDashMat.emissive.setHex(0x18aa40);
    }
  }

  public setMode(mode: CameraMode): void {
    this.mode = mode;
    this.qaOverrideActive = false;
  }

  public setCockpitFrameVisible(visible: boolean): void {
    this.cockpitFrame.visible = visible;
  }

  public getMode(): CameraMode {
    return this.mode;
  }

  /** Restrained hit shake: capped at maxTrauma = 0.6 (E8) */
  public addShake(amount: number): void {
    this.trauma = Math.min(0.6, this.trauma + amount);
  }

  /**
   * Round 6 P0: Extracts actual world-space mesh vertices (including extremal silhouette vertices
   * + InstancedMesh instances) from the ship ONLY (excluding pedestal!), then solves the EXACT
   * perspective camera distance & look offset so ship pixels alone fill 55-65% width OR 65-75%
   * height of the safe viewport (whichever binds first!) with zero clipping and pedestal above y=600.
   */
  public fitHangarToObject(
    object: THREE.Object3D,
    viewportW: number,
    viewportH: number
  ): { lowestY: number; horizRadius: number; centerX: number; centerZ: number } {
    object.updateMatrixWorld(true);
    this.hangarViewportW = Math.max(320, viewportW);
    this.hangarViewportH = Math.max(240, viewportH);

    this.hangarVertices = this.extractShipVertices(object);

    let minX = Infinity;
    let maxX = -Infinity;
    let minY = Infinity;
    let maxY = -Infinity;
    let minZ = Infinity;
    let maxZ = -Infinity;

    if (this.hangarVertices.length >= 3) {
      for (let i = 0; i < this.hangarVertices.length; i += 3) {
        const vx = this.hangarVertices[i];
        const vy = this.hangarVertices[i + 1];
        const vz = this.hangarVertices[i + 2];
        if (vx < minX) minX = vx;
        if (vx > maxX) maxX = vx;
        if (vy < minY) minY = vy;
        if (vy > maxY) maxY = vy;
        if (vz < minZ) minZ = vz;
        if (vz > maxZ) maxZ = vz;
      }
      this.hangarCenter.set((minX + maxX) * 0.5, (minY + maxY) * 0.5, (minZ + maxZ) * 0.5);
    } else {
      this.tmpBox.setFromObject(object);
      this.tmpBox.getCenter(this.hangarCenter);
      this.tmpBox.getSize(this.tmpSize);
      minY = this.tmpBox.min.y;
      maxY = this.tmpBox.max.y;
      minX = this.tmpBox.min.x;
      maxX = this.tmpBox.max.x;
      minZ = this.tmpBox.min.z;
      maxZ = this.tmpBox.max.z;
    }

    let horizRadius = 0;
    const cx = this.hangarCenter.x;
    const cz = this.hangarCenter.z;
    for (let i = 0; i < this.hangarVertices.length; i += 3) {
      const r = Math.hypot(this.hangarVertices[i] - cx, this.hangarVertices[i + 2] - cz);
      if (r > horizRadius) horizRadius = r;
    }
    if (horizRadius < 1.5) {
      const hx = Math.max(1.5, (maxX - minX) * 0.5);
      const hz = Math.max(1.5, (maxZ - minZ) * 0.5);
      horizRadius = Math.hypot(hx, hz) * 0.85;
    }

    const lowestY = Number.isFinite(minY) ? minY : -2.5;
    // Pre-estimate pad bounds centered under ship's horizontal geometric center until setHangarPadBounds()
    this.hangarPadRadius = THREE.MathUtils.clamp(horizRadius * 1.05, 3.4, 10.6);
    this.hangarPadBottomY = lowestY - 0.72;
    this.hangarPadCenterX = cx;
    this.hangarPadCenterZ = cz;

    this.hangarZoomOffset = 0;
    this.applyHangarViewOffset(this.hangarViewportW, this.hangarViewportH);
    this.recomputeHangarFitForCurrentAngle(true);

    return { lowestY, horizRadius, centerX: cx, centerZ: cz };
  }

  public setHangarPadBounds(
    padRadius: number,
    padBottomY: number,
    padCenterX = 0,
    padCenterZ = 0
  ): void {
    this.hangarPadRadius = padRadius;
    this.hangarPadBottomY = padBottomY;
    this.hangarPadCenterX = padCenterX;
    this.hangarPadCenterZ = padCenterZ;
    this.recomputeHangarFitForCurrentAngle(true);
  }

  private extractShipVertices(root: THREE.Object3D): Float32Array {
    const verts: number[] = [];
    const extremeDirs: Array<[number, number, number]> = [
      [1, 0, 0],
      [-1, 0, 0],
      [0, 1, 0],
      [0, -1, 0],
      [0, 0, 1],
      [0, 0, -1],
      [1, 1, 1],
      [1, 1, -1],
      [1, -1, 1],
      [1, -1, -1],
      [-1, 1, 1],
      [-1, 1, -1],
      [-1, -1, 1],
      [-1, -1, -1],
    ];
    const bestDot = new Float64Array(extremeDirs.length);
    const bestIdx = new Int32Array(extremeDirs.length);
    const corner = new THREE.Vector3();

    const visit = (node: THREE.Object3D): void => {
      if (!node.visible) return;
      if ((node as THREE.InstancedMesh).isInstancedMesh) {
        const im = node as THREE.InstancedMesh;
        const geom = im.geometry;
        if (geom && im.count > 0) {
          if (!geom.boundingBox) geom.computeBoundingBox();
          const bb = geom.boundingBox;
          if (bb) {
            const step = im.count > 180 ? Math.floor(im.count / 180) : 1;
            const localCorners: Array<[number, number, number]> = [
              [bb.min.x, bb.min.y, bb.min.z],
              [bb.max.x, bb.max.y, bb.max.z],
              [bb.min.x, bb.max.y, bb.max.z],
              [bb.max.x, bb.min.y, bb.min.z],
            ];
            for (let k = 0; k < im.count; k += step) {
              im.getMatrixAt(k, this.tmpInstMat);
              this.tmpWorldMat.multiplyMatrices(im.matrixWorld, this.tmpInstMat);
              for (let c = 0; c < localCorners.length; c++) {
                const lc = localCorners[c];
                corner.set(lc[0], lc[1], lc[2]).applyMatrix4(this.tmpWorldMat);
                verts.push(corner.x, corner.y, corner.z);
              }
            }
          }
        }
      } else if ((node as THREE.Mesh).isMesh) {
        const mesh = node as THREE.Mesh;
        const pos = mesh.geometry?.attributes?.position;
        if (pos && pos.count > 0) {
          const count = pos.count;
          bestDot.fill(-Infinity);
          bestIdx.fill(-1);
          for (let i = 0; i < count; i++) {
            const x = pos.getX(i);
            const y = pos.getY(i);
            const z = pos.getZ(i);
            for (let d = 0; d < extremeDirs.length; d++) {
              const dir = extremeDirs[d];
              const dot = x * dir[0] + y * dir[1] + z * dir[2];
              if (dot > bestDot[d]) {
                bestDot[d] = dot;
                bestIdx[d] = i;
              }
            }
          }
          const added = new Set<number>();
          for (let d = 0; d < extremeDirs.length; d++) {
            const idx = bestIdx[d];
            if (idx >= 0 && !added.has(idx)) {
              added.add(idx);
              corner.fromBufferAttribute(pos, idx).applyMatrix4(mesh.matrixWorld);
              verts.push(corner.x, corner.y, corner.z);
            }
          }
          const stride = Math.max(1, Math.floor(count / 36));
          for (let i = 0; i < count; i += stride) {
            if (added.has(i)) continue;
            corner.fromBufferAttribute(pos, i).applyMatrix4(mesh.matrixWorld);
            verts.push(corner.x, corner.y, corner.z);
          }
        }
      }
      for (let i = 0; i < node.children.length; i++) {
        visit(node.children[i]);
      }
    };

    visit(root);
    return new Float32Array(verts);
  }

  private solveHangarForAngle(
    yaw: number,
    pitch: number,
    w: number,
    h: number
  ): { distance: number; offX: number; offY: number; offZ: number } {
    const isPortrait = w < h;
    const safeTop = isPortrait ? Math.round(h * 0.11) : 80;
    const safeBottom = isPortrait ? Math.round(h * 0.25) : 120;
    const safeLeft = isPortrait ? Math.round(w * 0.03) : 24;
    const specCardW = isPortrait ? 0 : Math.min(300, Math.round(w * 0.28));
    const safeRight = isPortrait ? Math.round(w * 0.03) : specCardW + 24;
    const safeW = Math.max(200, w - safeLeft - safeRight);
    const safeH = Math.max(160, h - safeTop - safeBottom);
    const safeCenterX = isPortrait ? w * 0.5 : safeLeft + safeW * 0.5;
    const safeCenterY = isPortrait ? Math.round(h * 0.405) : safeTop + safeH * 0.5;

    const vFovRad = THREE.MathUtils.degToRad(40);
    const tanHalfV = Math.tan(vFovRad * 0.5);
    const tanHalfH = tanHalfV * Math.max(0.6, w / h);
    const halfW = w * 0.5;
    const halfH = h * 0.5;

    const cp = Math.cos(pitch);
    this.tmpDir.set(Math.sin(yaw) * cp, Math.sin(pitch), Math.cos(yaw) * cp).normalize();
    this.tmpCamRight.crossVectors(WORLD_UP, this.tmpDir).normalize();
    this.tmpCamUp.crossVectors(this.tmpDir, this.tmpCamRight).normalize();

    const dx = this.tmpDir.x;
    const dy = this.tmpDir.y;
    const dz = this.tmpDir.z;
    const crx = this.tmpCamRight.x;
    const cry = this.tmpCamRight.y;
    const crz = this.tmpCamRight.z;
    const cux = this.tmpCamUp.x;
    const cuy = this.tmpCamUp.y;
    const cuz = this.tmpCamUp.z;
    const cx = this.hangarCenter.x;
    const cy = this.hangarCenter.y;
    const cz = this.hangarCenter.z;
    const verts = this.hangarVertices;

    if (verts.length < 3) {
      return { distance: 20, offX: 0, offY: 0, offZ: 0 };
    }

    const evalBounds = (d: number, offX: number, offY: number, offZ: number) => {
      const lx = cx + offX;
      const ly = cy + offY;
      const lz = cz + offZ;
      let minPx = Infinity;
      let maxPx = -Infinity;
      let minPy = Infinity;
      let maxPy = -Infinity;

      for (let i = 0; i < verts.length; i += 3) {
        const rx = verts[i] - lx;
        const ry = verts[i + 1] - ly;
        const rz = verts[i + 2] - lz;
        const zDepth = d - (rx * dx + ry * dy + rz * dz);
        if (zDepth <= 0.65) {
          return {
            invalid: true,
            minPx: 0,
            maxPx: w,
            minPy: 0,
            maxPy: h,
            padMinPx: 0,
            padMaxPx: w,
            padMaxPy: h,
          };
        }
        const xCam = rx * crx + ry * cry + rz * crz;
        const yCam = rx * cux + ry * cuy + rz * cuz;
        const px = safeCenterX + (xCam / (zDepth * tanHalfH)) * halfW;
        const py = safeCenterY - (yCam / (zDepth * tanHalfV)) * halfH;
        if (px < minPx) minPx = px;
        if (px > maxPx) maxPx = px;
        if (py < minPy) minPy = py;
        if (py > maxPy) maxPy = py;
      }

      let padMinPx = minPx;
      let padMaxPx = maxPx;
      let padMaxPy = maxPy;
      if (this.hangarPadRadius > 0.1) {
        const padR = this.hangarPadRadius;
        const padY = this.hangarPadBottomY;
        const padCX = this.hangarPadCenterX;
        const padCZ = this.hangarPadCenterZ;
        const segs = 24;
        for (let k = 0; k < segs; k++) {
          const a = (k / segs) * Math.PI * 2;
          const rx = padCX + Math.cos(a) * padR - lx;
          const ry = padY - ly;
          const rz = padCZ + Math.sin(a) * padR - lz;
          const zDepth = d - (rx * dx + ry * dy + rz * dz);
          if (zDepth <= 0.65) {
            padMinPx = -100;
            padMaxPx = w + 100;
            padMaxPy = h + 100;
            continue;
          }
          const xCam = rx * crx + ry * cry + rz * crz;
          const yCam = rx * cux + ry * cuy + rz * cuz;
          const px = safeCenterX + (xCam / (zDepth * tanHalfH)) * halfW;
          const py = safeCenterY - (yCam / (zDepth * tanHalfV)) * halfH;
          if (px < padMinPx) padMinPx = px;
          if (px > padMaxPx) padMaxPx = px;
          if (py > padMaxPy) padMaxPy = py;
        }
      }

      return { invalid: false, minPx, maxPx, minPy, maxPy, padMinPx, padMaxPx, padMaxPy };
    };

    // Binary search exact distance so ship pixels alone hit ~60.5% W / ~73% H on 16:9,
    // or a heroic lifted ~83% W / ~56% H in 4:5 portrait cleanly above the bottom showcase badge!
    const targetFillW = isPortrait ? 0.83 : 0.605;
    const targetFillH = isPortrait ? 0.56 : 0.73;
    let lo = 4.0;
    let hi = 120.0;
    for (let iter = 0; iter < 22; iter++) {
      const mid = (lo + hi) * 0.5;
      const b = evalBounds(mid, 0, 0, 0);
      if (b.invalid) {
        lo = mid;
        continue;
      }
      const fillW = (b.maxPx - b.minPx) / safeW;
      const fillH = (b.maxPy - b.minPy) / safeH;
      const pressure = Math.max(fillW / targetFillW, fillH / targetFillH);
      if (pressure > 1.0) {
        lo = mid;
      } else {
        hi = mid;
      }
    }

    let dist = hi;
    const base = evalBounds(dist, 0, 0, 0);

    // Center visual silhouette horizontally & keep pedestal cleanly above y = 600 (padLimitY = h - 120 - 12 = 588)
    const midPx = (base.minPx + base.maxPx) * 0.5;
    const pxPerUnitX = halfW / (dist * tanHalfH);
    const shiftRightUnits = (midPx - safeCenterX) / Math.max(1, pxPerUnitX);
    let offX = crx * shiftRightUnits;
    let offZ = crz * shiftRightUnits;

    const shipMidPy = (base.minPy + base.maxPy) * 0.5;
    let desiredShiftUpPx = shipMidPy - safeCenterY;
    const padLimitY = h - safeBottom - 8;
    const topLimitY = safeTop + 14;
    const estPadBottom = base.padMaxPy - desiredShiftUpPx;
    const estShipTop = base.minPy - desiredShiftUpPx;
    if (estPadBottom > padLimitY) {
      const headroom = Math.max(0, estShipTop - topLimitY);
      desiredShiftUpPx += Math.min(estPadBottom - padLimitY, headroom);
    }
    const pxPerUnitY = halfH / (dist * tanHalfV);
    let offY = -(desiredShiftUpPx / Math.max(1, pxPerUnitY)) / Math.max(0.4, Math.abs(cuy));

    // Anti-clip guard: ensure zero clipped ship edge (accounting for ±0.14u float bob) AND pedestal strictly inside safe rect
    const edgeLeft = safeLeft + 8;
    const edgeRight = w - safeRight - 8;
    const edgeTop = safeTop + 14;
    const edgeBottom = h - safeBottom - 6;
    const padHardLimitY = h - safeBottom - 5;

    const maxHorizCenterDriftPx = 46;
    for (let step = 0; step < 16; step++) {
      const chk = evalBounds(dist, offX, offY, offZ);
      const ok =
        !chk.invalid &&
        chk.minPx >= edgeLeft &&
        chk.maxPx <= edgeRight &&
        chk.padMinPx >= edgeLeft &&
        chk.padMaxPx <= edgeRight &&
        chk.minPy >= edgeTop &&
        chk.maxPy <= edgeBottom &&
        chk.padMaxPy <= padHardLimitY;
      if (ok) break;

      if (!chk.invalid) {
        let shifted = false;
        const pxScaleX = halfW / (dist * tanHalfH);
        const pxScaleY = halfH / (dist * tanHalfV);
        const shipCenterPx = (chk.minPx + chk.maxPx) * 0.5;

        // Use bounded horizontal shift (keep ship visually centered within ±34px of safeCenterX)
        // before backing out distance slightly for asymmetrical pedestals (e.g. Anvil rear34).
        const rightOverflow = Math.max(chk.maxPx, chk.padMaxPx) - edgeRight;
        const leftSlack = Math.min(chk.minPx, chk.padMinPx) - edgeLeft;
        const leftCenterBudget = Math.max(0, shipCenterPx - (safeCenterX - maxHorizCenterDriftPx));
        if (rightOverflow > 0 && leftSlack > 4 && leftCenterBudget > 2) {
          const shiftLeftPx = Math.min(rightOverflow + 2, leftSlack - 2, leftCenterBudget);
          const shiftUnits = shiftLeftPx / Math.max(1, pxScaleX);
          offX += crx * shiftUnits;
          offZ += crz * shiftUnits;
          shifted = true;
        } else {
          const leftOverflow = edgeLeft - Math.min(chk.minPx, chk.padMinPx);
          const rightSlack = edgeRight - Math.max(chk.maxPx, chk.padMaxPx);
          const rightCenterBudget = Math.max(0, safeCenterX + maxHorizCenterDriftPx - shipCenterPx);
          if (leftOverflow > 0 && rightSlack > 4 && rightCenterBudget > 2) {
            const shiftRightPx = Math.min(leftOverflow + 2, rightSlack - 2, rightCenterBudget);
            const shiftUnits = -(shiftRightPx / Math.max(1, pxScaleX));
            offX += crx * shiftUnits;
            offZ += crz * shiftUnits;
            shifted = true;
          }
        }

        // Next use remaining vertical headroom above edgeTop to clear pedestal bottom BEFORE backing out dist!
        if (chk.padMaxPy > padHardLimitY && chk.minPy > edgeTop + 4) {
          const extraUp = Math.min(chk.padMaxPy - padHardLimitY + 2, chk.minPy - edgeTop - 2);
          offY -= (extraUp / Math.max(1, pxScaleY)) / Math.max(0.4, Math.abs(cuy));
          shifted = true;
        }
        if (shifted) continue;
      }

      dist *= 1.02;
      if (chk.padMaxPy > padHardLimitY && chk.minPy > topLimitY + 4) {
        const extraUp = Math.min(chk.padMaxPy - padHardLimitY, chk.minPy - topLimitY);
        const pyScale = halfH / (dist * tanHalfV);
        offY -= (extraUp / Math.max(1, pyScale)) / Math.max(0.4, Math.abs(cuy));
      }
    }

    return { distance: dist, offX, offY, offZ };
  }

  private recomputeHangarFitForCurrentAngle(snap: boolean): void {
    const sol = this.solveHangarForAngle(
      this.hangarYaw,
      this.hangarPitch,
      this.hangarViewportW,
      this.hangarViewportH
    );
    this.hangarTargetDistance = sol.distance;
    this.hangarTargetLookOffset.set(sol.offX, sol.offY, sol.offZ);
    if (snap) {
      this.hangarFitDistance = sol.distance;
      this.hangarLookOffset.copy(this.hangarTargetLookOffset);
      this.snapHangarCameraPose();
    }
  }

  private snapHangarCameraPose(): void {
    const dist = Math.max(6, this.hangarFitDistance + this.hangarZoomOffset);
    const cosPitch = Math.cos(this.hangarPitch);
    this.hangarLookAt.copy(this.hangarCenter).add(this.hangarLookOffset);
    this.camera.position.set(
      this.hangarLookAt.x + Math.sin(this.hangarYaw) * cosPitch * dist,
      this.hangarLookAt.y + Math.sin(this.hangarPitch) * dist,
      this.hangarLookAt.z + Math.cos(this.hangarYaw) * cosPitch * dist
    );
    this.camera.up.set(0, 1, 0);
    this.camera.lookAt(this.hangarLookAt);
    if (Math.abs(this.camera.fov - 40) > 0.05) {
      this.currentFov = 40;
      this.camera.fov = 40;
      this.camera.updateProjectionMatrix();
    }
  }

  public applyHangarViewOffset(viewportW: number, viewportH: number): void {
    const w = Math.max(320, viewportW);
    const h = Math.max(240, viewportH);

    // Portrait 4:5 (aspect < 1.0): center ship horizontally (no side spec card offset!) and ~40.5% vertically
    // so the upper sky doesn't feel empty and tall ships (Stinger) have generous breathing room above the badge!
    if (w < h) {
      const safeCenterX = w * 0.5;
      const safeCenterY = Math.round(h * 0.405);
      const offsetX = Math.round(w * 0.5 - safeCenterX);
      const offsetY = Math.round(h * 0.5 - safeCenterY);
      this.camera.setViewOffset(w, h, offsetX, offsetY, w, h);
      this.hangarViewOffsetActive = true;
      return;
    }

    // Center camera optical axis dead-center inside the safe rectangle:
    // [left: 24, right: w - (specCardW + 24)] x [top: 80, bottom: h - 120]
    const safeTop = 80;
    const safeBottom = 120;
    const safeLeft = 24;
    const specCardW = Math.min(300, Math.round(w * 0.28));
    const safeRight = specCardW + 24;

    const safeCenterX = safeLeft + (w - safeLeft - safeRight) * 0.5;
    const safeCenterY = safeTop + (h - safeTop - safeBottom) * 0.5;

    const offsetX = Math.round(w * 0.5 - safeCenterX);
    const offsetY = Math.round(h * 0.5 - safeCenterY);
    this.camera.setViewOffset(w, h, offsetX, offsetY, w, h);
    this.hangarViewOffsetActive = true;
  }

  public clearHangarViewOffset(): void {
    if (this.hangarViewOffsetActive) {
      this.camera.clearViewOffset();
      this.hangarViewOffsetActive = false;
    }
  }

  /**
   * Portrait 4:5 (aspect < 1.0) vertical FOV helper: derives vertical FOV from a comfortable
   * horizontal FOV span (~72-78 deg) so wide brick ships (Marlin, Kestrel, Talon) never clip
   * left/right edges while remaining punchy & hero-sized. Strictly no-op on landscape (aspect >= 1.0)!
   */
  private resolveAspectFov(landscapeFovDeg: number, portraitTargetHorizFovDeg = 72): number {
    if (this.camera.aspect >= 1.0) return landscapeFovDeg;
    const hRad = THREE.MathUtils.degToRad(portraitTargetHorizFovDeg);
    const vRad = 2 * Math.atan(Math.tan(hRad * 0.5) / Math.max(0.55, this.camera.aspect));
    return THREE.MathUtils.clamp(THREE.MathUtils.radToDeg(vRad), landscapeFovDeg, 88);
  }

  public resetOrbitTime(seconds = 0): void {
    this.orbitTime = seconds;
  }

  public snapVictoryOrbit(targetPos: THREE.Vector3, radius: number, angleRad = 0.28): void {
    this.clearHangarViewOffset();
    this.qaOverrideActive = false;
    this.cockpitFrame.visible = false;
    this.orbitTime = angleRad / 0.22;
    this.desiredPos.set(
      targetPos.x + Math.sin(angleRad) * radius,
      targetPos.y + radius * 0.22,
      targetPos.z + Math.cos(angleRad) * radius
    );
    this.camera.position.copy(this.desiredPos);
    this.camera.up.set(0, 1, 0);
    this.camera.lookAt(targetPos);
    const fov = this.resolveAspectFov(54, 62);
    this.currentFov = fov;
    this.camera.fov = fov;
    this.camera.updateProjectionMatrix();
    this.prevCamPos.copy(this.camera.position);
  }

  public resetForLaunch(shipPos: THREE.Vector3, shipQuat: THREE.Quaternion, spec: ShipSpec): void {
    this.clearHangarViewOffset();
    this.qaOverrideActive = false;
    this.initializedChase = false;
    this.trauma = 0;
    this.prevCamPos.copy(shipPos);

    const isPortrait = this.camera.aspect < 1.0;
    const isStingerPortrait = isPortrait && spec.id === 'stinger';
    const distScale = isPortrait ? 0.94 : 1.0;
    const heightScale = isStingerPortrait ? 0.66 : isPortrait ? 1.02 : 1.0;

    this.desiredPos
      .set(0, spec.cameraHeight * heightScale, spec.cameraDistance * distScale)
      .applyQuaternion(shipQuat)
      .add(shipPos);
    this.camera.position.copy(this.desiredPos);

    this.desiredLook
      .set(0, spec.cameraHeight * (isStingerPortrait ? 0.95 : 0.55) + (isPortrait ? 3.2 : 2.5), -75)
      .applyQuaternion(shipQuat)
      .add(shipPos);
    this.smoothedLook.copy(this.desiredLook);
    this.camera.up.copy(WORLD_UP);
    this.camera.lookAt(this.smoothedLook);
    const launchFov = this.resolveAspectFov(60, 62);
    if (Math.abs(this.camera.fov - launchFov) > 0.05) {
      this.currentFov = launchFov;
      this.camera.fov = launchFov;
      this.camera.updateProjectionMatrix();
    }
    this.prevCamPos.copy(this.camera.position);
  }

  public setHangarAngle(yaw: number, pitch = 0.24): void {
    this.hangarYaw = yaw;
    this.hangarPitch = THREE.MathUtils.clamp(pitch, -0.22, 1.15);
    this.hangarAutoSpinPause = 6.0;
    this.recomputeHangarFitForCurrentAngle(true);
  }

  public setDefaultHangarPitch(pitch: number): void {
    this.hangarYaw = 2.52;
    this.hangarPitch = THREE.MathUtils.clamp(pitch, -0.18, 1.05);
  }

  public applyHangarDrag(dx: number, dy: number, zoomDelta: number, dragging: boolean): void {
    if (Math.abs(dx) > 0.001 || Math.abs(dy) > 0.001) {
      this.hangarYaw -= dx * 0.0075;
      this.hangarPitch = THREE.MathUtils.clamp(
        this.hangarPitch + dy * 0.0055,
        -0.18,
        1.12
      );
      this.hangarAutoSpinPause = 2.6;
    } else if (dragging) {
      this.hangarAutoSpinPause = 1.5;
    }
    if (Math.abs(zoomDelta) > 0.001) {
      // Allow zooming in up to ~50% closer for inspecting fine UCS stud details
      this.hangarZoomOffset = THREE.MathUtils.clamp(
        this.hangarZoomOffset + zoomDelta,
        -this.hangarFitDistance * 0.5,
        this.hangarFitDistance * 0.45
      );
    }
  }

  public setQaOverride(position: THREE.Vector3, lookAt: THREE.Vector3): void {
    this.clearHangarViewOffset();
    this.qaOverrideActive = true;
    this.qaPos.copy(position);
    this.qaLookAt.copy(lookAt);
    this.cockpitFrame.visible = false;
    // Apply pose immediately so frozen-frame captures (`setFrozenForCapture(true)`) render the exact new view!
    this.camera.position.copy(position);
    this.camera.up.set(0, 1, 0);
    this.camera.lookAt(lookAt);
    const qaFov = this.resolveAspectFov(56, 66);
    if (Math.abs(this.camera.fov - qaFov) > 0.05) {
      this.currentFov = qaFov;
      this.camera.fov = qaFov;
      this.camera.updateProjectionMatrix();
    }
  }

  public clearQaOverride(): void {
    this.qaOverrideActive = false;
  }

  public updateHangar(dt: number, _spec: ShipSpec, orbitSpeedOverride?: number): void {
    this.cockpitFrame.visible = false;
    this.qaOverrideActive = false;

    if (typeof orbitSpeedOverride === 'number' && Number.isFinite(orbitSpeedOverride)) {
      this.hangarYaw += dt * orbitSpeedOverride;
    } else if (this.hangarAutoSpinPause > 0) {
      this.hangarAutoSpinPause = Math.max(0, this.hangarAutoSpinPause - dt);
    } else {
      this.hangarYaw += dt * 0.16;
    }

    // Continuously adapt target distance & look offset to live orbit angle, easing smoothly!
    const sol = this.solveHangarForAngle(
      this.hangarYaw,
      this.hangarPitch,
      this.hangarViewportW,
      this.hangarViewportH
    );
    this.hangarTargetDistance = sol.distance;
    this.hangarTargetLookOffset.set(sol.offX, sol.offY, sol.offZ);

    const fitSmooth = 1 - Math.exp(-7.5 * dt);
    this.hangarFitDistance = THREE.MathUtils.lerp(
      this.hangarFitDistance,
      this.hangarTargetDistance,
      fitSmooth
    );
    this.hangarLookOffset.lerp(this.hangarTargetLookOffset, fitSmooth);
    this.hangarLookAt.copy(this.hangarCenter).add(this.hangarLookOffset);

    const dist = Math.max(6, this.hangarFitDistance + this.hangarZoomOffset);
    const cosPitch = Math.cos(this.hangarPitch);
    this.desiredPos.set(
      this.hangarLookAt.x + Math.sin(this.hangarYaw) * cosPitch * dist,
      this.hangarLookAt.y + Math.sin(this.hangarPitch) * dist,
      this.hangarLookAt.z + Math.cos(this.hangarYaw) * cosPitch * dist
    );

    const smooth = 1 - Math.exp(-9.5 * dt);
    this.camera.position.lerp(this.desiredPos, smooth);
    this.camera.up.set(0, 1, 0);
    this.camera.lookAt(this.hangarLookAt);

    this.setFov(40, dt);
    this.updateVelocity(dt);
  }

  public updateFlight(
    dt: number,
    shipPos: THREE.Vector3,
    shipQuat: THREE.Quaternion,
    shipSpeed: number,
    boosting: boolean,
    visualBank: number,
    aimX: number,
    effectiveAimY: number,
    spec: ShipSpec,
    cockpitOffset: THREE.Vector3,
    playerAlive: boolean
  ): void {
    this.clearHangarViewOffset();

    if (this.qaOverrideActive) {
      this.cockpitFrame.visible = false;
      this.camera.position.copy(this.qaPos);
      this.camera.up.set(0, 1, 0);
      this.camera.lookAt(this.qaLookAt);
      this.setFov(this.resolveAspectFov(56, 66), dt);
      this.updateVelocity(dt);
      return;
    }

    this.trauma = Math.max(0, this.trauma - dt * 2.4);
    const shakeMag = this.trauma * this.trauma;
    if (shakeMag > 0.0005) {
      this.tmpShake.set(
        (Math.random() - 0.5) * 2 * shakeMag,
        (Math.random() - 0.5) * 2 * shakeMag,
        (Math.random() - 0.5) * 1.0 * shakeMag
      );
    } else {
      this.tmpShake.set(0, 0, 0);
    }

    if (!playerAlive) {
      this.cockpitFrame.visible = false;
      this.orbitTime += dt;
      const angle = this.orbitTime * 0.42;
      this.desiredPos.set(
        shipPos.x + Math.cos(angle) * 34,
        shipPos.y + 11,
        shipPos.z + Math.sin(angle) * 34
      );
      this.camera.position.lerp(this.desiredPos, 1 - Math.exp(-3.5 * dt));
      this.camera.up.set(0, 1, 0);
      this.camera.lookAt(shipPos);
      this.setFov(this.resolveAspectFov(58, 68), dt);
      this.updateVelocity(dt);
      return;
    }

    const speedRatio = THREE.MathUtils.clamp(
      (shipSpeed - spec.minSpeed) / Math.max(1, spec.boostSpeed - spec.minSpeed),
      0,
      1
    );

    if (this.mode === 'cockpit') {
      this.cockpitFrame.visible = true;
      this.initializedChase = false;

      this.tmpVec.copy(cockpitOffset);
      this.tmpVec.z += boosting ? 0.18 : 0;
      this.tmpVec.applyQuaternion(shipQuat).add(shipPos);

      this.camera.position.copy(this.tmpVec);
      if (shakeMag > 0.0005) {
        this.camera.position.addScaledVector(this.tmpShake, 0.2);
      }

      this.camera.quaternion.copy(shipQuat);
      this.setFov(
        this.resolveAspectFov(
          64 + speedRatio * 5 + (boosting ? 6 : 0),
          74 + speedRatio * 4 + (boosting ? 5 : 0)
        ),
        dt
      );
      this.updateVelocity(dt);
      return;
    }

    // Calm Horizon-Blended Third-Person Chase Camera (supports loops seamlessly!)
    this.cockpitFrame.visible = false;

    this.tmpFwd.copy(LOCAL_FORWARD).applyQuaternion(shipQuat).normalize();
    this.tmpRight.copy(LOCAL_RIGHT).applyQuaternion(shipQuat).normalize();
    this.tmpShipUp.copy(WORLD_UP).applyQuaternion(shipQuat).normalize();

    // Blend cleanly to shipUp during vertical loops / inverted flight so chase cam never snaps!
    const absFwdY = Math.abs(this.tmpFwd.y);
    const loopBlend = THREE.MathUtils.clamp((absFwdY - 0.78) / 0.16, 0, 1);
    const invBlend = THREE.MathUtils.clamp((0.15 - this.tmpShipUp.y) / 0.45, 0, 1);
    const shipUpWeight = THREE.MathUtils.lerp(0.35, 1.0, Math.max(loopBlend, invBlend));

    this.tmpTargetUp.copy(WORLD_UP).lerp(this.tmpShipUp, shipUpWeight);
    if (this.tmpTargetUp.lengthSq() < 0.002) {
      this.tmpTargetUp.copy(this.tmpShipUp);
    } else {
      this.tmpTargetUp.normalize();
    }

    const isPortrait = this.camera.aspect < 1.0;
    const isStingerPortrait = isPortrait && spec.id === 'stinger';
    const distScale = isPortrait ? 0.94 : 1.0;
    const heightScale = isStingerPortrait ? 0.66 : isPortrait ? 1.02 : 1.0;
    const boostPull = boosting ? 2.4 : 0;
    this.desiredPos
      .set(
        -visualBank * 1.8,
        spec.cameraHeight * heightScale,
        (spec.cameraDistance + boostPull) * distScale
      )
      .applyQuaternion(shipQuat)
      .add(shipPos);

    this.desiredLook
      .set(0, spec.cameraHeight * (isStingerPortrait ? 0.95 : 0.58) + (isPortrait ? 3.2 : 2.4), -78)
      .applyQuaternion(shipQuat)
      .add(shipPos);
    this.desiredLook.addScaledVector(this.tmpRight, aimX * 14);
    this.desiredLook.addScaledVector(this.tmpTargetUp, -effectiveAimY * 9);

    if (!this.initializedChase) {
      this.camera.position.copy(this.desiredPos);
      this.smoothedLook.copy(this.desiredLook);
      this.camera.up.copy(this.tmpTargetUp);
      this.initializedChase = true;
    } else {
      const posFollow = 1 - Math.exp(-7.0 * dt);
      const lookFollow = 1 - Math.exp(-12.0 * dt);
      const upFollow = 1 - Math.exp(-3.8 * dt);
      this.camera.position.lerp(this.desiredPos, posFollow);
      this.smoothedLook.lerp(this.desiredLook, lookFollow);
      this.camera.up.lerp(this.tmpTargetUp, upFollow).normalize();
    }

    if (shakeMag > 0.0005) {
      this.camera.position.addScaledVector(this.tmpShake, 0.6);
    }

    this.tmpMat.lookAt(this.camera.position, this.smoothedLook, this.camera.up);
    this.tmpQuat.setFromRotationMatrix(this.tmpMat);
    this.camera.quaternion.copy(this.tmpQuat);

    this.setFov(
      this.resolveAspectFov(
        60 + speedRatio * 5 + (boosting ? 6 : 0),
        62 + speedRatio * 4 + (boosting ? 5 : 0)
      ),
      dt
    );
    this.updateVelocity(dt);
  }

  public updateVictoryOrbit(dt: number, targetPos: THREE.Vector3, radius: number): void {
    this.clearHangarViewOffset();
    this.cockpitFrame.visible = false;
    this.orbitTime += dt;
    const t = this.orbitTime * 0.22;
    this.desiredPos.set(
      targetPos.x + Math.sin(t) * radius,
      targetPos.y + radius * 0.22,
      targetPos.z + Math.cos(t) * radius
    );
    this.camera.position.lerp(this.desiredPos, 1 - Math.exp(-2.8 * dt));
    this.camera.up.set(0, 1, 0);
    this.camera.lookAt(targetPos);

    // Apply visceral orbital impact shake (e.g. 0.35s Citadel detonation shudder)
    this.trauma = Math.max(0, this.trauma - dt * 1.75);
    const shakeMag = this.trauma * this.trauma;
    if (shakeMag > 0.0005) {
      const orbitShakeAmp = Math.max(1.2, radius * 0.016);
      this.tmpShake.set(
        (Math.random() - 0.5) * 2 * shakeMag * orbitShakeAmp,
        (Math.random() - 0.5) * 2 * shakeMag * orbitShakeAmp,
        (Math.random() - 0.5) * 1.0 * shakeMag * orbitShakeAmp
      );
      this.camera.position.add(this.tmpShake);
      this.camera.lookAt(
        targetPos.x + this.tmpShake.x * 0.65,
        targetPos.y + this.tmpShake.y * 0.65,
        targetPos.z
      );
    }

    this.setFov(this.resolveAspectFov(54, 62), dt);
    this.updateVelocity(dt);
  }

  private setFov(targetFov: number, dt: number): void {
    const next = THREE.MathUtils.lerp(this.currentFov, targetFov, 1 - Math.exp(-7.5 * dt));
    if (Math.abs(next - this.currentFov) > 0.02) {
      this.currentFov = next;
      this.camera.fov = next;
      this.camera.updateProjectionMatrix();
    }
  }

  private updateVelocity(dt: number): void {
    if (dt > 0.0001) {
      this.velocity
        .copy(this.camera.position)
        .sub(this.prevCamPos)
        .divideScalar(dt);
    }
    this.prevCamPos.copy(this.camera.position);
  }

  public getForward(out: THREE.Vector3): THREE.Vector3 {
    return out.copy(LOCAL_FORWARD).applyQuaternion(this.camera.quaternion).normalize();
  }
}
