// Playable Minecraft First-Person / Fly Controls, DDA Voxel Raycast Break/Place & Debris Bursts
import * as THREE from '../vendor/three.module.js';
import { isSolid, HOTBAR_BLOCKS, B } from './blocks.js';
import { updateLocalLighting } from './lighting.js';

export class PlayerController {
  constructor(camera, domElement, world, mesher, scene) {
    this.camera = camera;
    this.dom = domElement;
    this.world = world;
    this.mesher = mesher;
    this.scene = scene;

    this.mode = 'walkthrough'; // walkthrough | walk | fly | subway
    this.yaw = -Math.PI * 0.45;
    this.pitch = -0.05;
    this.velY = 0;
    this.onGround = false;
    this.selectedSlot = 0;
    this.keys = new Set();
    this.dragging = false;
    this.lastX = 0;
    this.lastY = 0;

    // Target block highlight wireframe
    const boxGeo = new THREE.EdgesGeometry(new THREE.BoxGeometry(1.03, 1.03, 1.03));
    this.targetHighlight = new THREE.LineSegments(
      boxGeo,
      new THREE.LineBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.85 })
    );
    this.targetHighlight.visible = false;
    this.scene.add(this.targetHighlight);

    // Block break debris particles
    this.debris = [];
    this.debrisGeo = new THREE.BoxGeometry(0.16, 0.16, 0.16);
    this.debrisMat = new THREE.MeshBasicMaterial({ color: 0xd8c8a8 });

    this.bindEvents();
  }

  bindEvents() {
    window.addEventListener('keydown', (e) => {
      this.keys.add(e.code);
      if (e.code.startsWith('Digit')) {
        const n = parseInt(e.code.slice(5), 10);
        if (n >= 1 && n <= HOTBAR_BLOCKS.length) {
          this.selectedSlot = n - 1;
          this.onHotbarChange?.(this.selectedSlot);
        }
      }
    });
    window.addEventListener('keyup', (e) => this.keys.delete(e.code));

    this.dom.addEventListener('pointerdown', (e) => {
      if (this.mode === 'walkthrough' || this.mode === 'subway') return;
      if (e.button === 0 || e.button === 2) {
        this.dragging = true;
        this.lastX = e.clientX;
        this.lastY = e.clientY;
        this.dragMoved = 0;
      }
    });
    window.addEventListener('pointermove', (e) => {
      if (this.mode !== 'walk' && this.mode !== 'fly') return;
      if (document.pointerLockElement === this.dom) {
        this.yaw -= e.movementX * 0.0024;
        this.pitch = Math.max(-1.48, Math.min(1.48, this.pitch - e.movementY * 0.0024));
      } else if (this.dragging) {
        const dx = e.clientX - this.lastX;
        const dy = e.clientY - this.lastY;
        this.dragMoved += Math.abs(dx) + Math.abs(dy);
        this.lastX = e.clientX;
        this.lastY = e.clientY;
        this.yaw -= dx * 0.0042;
        this.pitch = Math.max(-1.48, Math.min(1.48, this.pitch - dy * 0.0042));
      }
    });
    window.addEventListener('pointerup', (e) => {
      if ((this.mode === 'walk' || this.mode === 'fly') && this.dragging && this.dragMoved < 6) {
        this.interactVoxel(e.button === 2 ? 'place' : 'break');
      }
      this.dragging = false;
    });
    this.dom.addEventListener('contextmenu', (e) => {
      if (this.mode === 'walk' || this.mode === 'fly') e.preventDefault();
    });
    this.dom.addEventListener('wheel', (e) => {
      if (this.mode === 'walk' || this.mode === 'fly') {
        const dir = e.deltaY > 0 ? 1 : -1;
        this.selectedSlot = (this.selectedSlot + dir + HOTBAR_BLOCKS.length) % HOTBAR_BLOCKS.length;
        this.onHotbarChange?.(this.selectedSlot);
      }
    }, { passive: true });
  }

  setMode(mode, spawn) {
    this.mode = mode;
    this.targetHighlight.visible = false;
    if (spawn) {
      this.camera.position.set(spawn.x, spawn.y, spawn.z);
      if (spawn.yaw !== undefined) this.yaw = spawn.yaw;
      if (spawn.pitch !== undefined) this.pitch = spawn.pitch;
      this.velY = 0;
    }
  }

  raycastVoxel(maxDist = 9) {
    const dir = new THREE.Vector3(0, 0, -1).applyEuler(new THREE.Euler(this.pitch, this.yaw, 0, 'YXZ')).normalize();
    const ox = this.camera.position.x;
    const oy = this.camera.position.y;
    const oz = this.camera.position.z;
    let prevX = Math.floor(ox), prevY = Math.floor(oy), prevZ = Math.floor(oz);
    const step = 0.08;
    for (let t = 0.4; t <= maxDist; t += step) {
      const x = Math.floor(ox + dir.x * t);
      const y = Math.floor(oy + dir.y * t);
      const z = Math.floor(oz + dir.z * t);
      const id = this.world.get(x, y, z);
      if (id !== B.AIR && id !== B.WATER) {
        return { x, y, z, px: prevX, py: prevY, pz: prevZ, id };
      }
      prevX = x; prevY = y; prevZ = z;
    }
    return null;
  }

  spawnDebris(x, y, z) {
    for (let i = 0; i < 8; i++) {
      const m = new THREE.Mesh(this.debrisGeo, this.debrisMat);
      m.position.set(x + 0.5, y + 0.5, z + 0.5);
      this.scene.add(m);
      this.debris.push({
        mesh: m,
        vx: (Math.random() - 0.5) * 5,
        vy: 2.0 + Math.random() * 4,
        vz: (Math.random() - 0.5) * 5,
        life: 0.75,
      });
    }
  }

  interactVoxel(action) {
    const hit = this.raycastVoxel(10);
    if (!hit) return;
    if (action === 'break') {
      if (hit.y <= 0) return;
      this.world.set(hit.x, hit.y, hit.z, B.AIR);
      this.spawnDebris(hit.x, hit.y, hit.z);
      updateLocalLighting(this.world, hit.x, hit.y, hit.z, 10);
      this.mesher.rebuildAtWorld(hit.x, hit.y, hit.z);
      this.onVoxelEdit?.();
    } else if (action === 'place') {
      const placeId = HOTBAR_BLOCKS[this.selectedSlot];
      if (hit.py <= 0) return;
      this.world.set(hit.px, hit.py, hit.pz, placeId);
      updateLocalLighting(this.world, hit.px, hit.py, hit.pz, 10);
      this.mesher.rebuildAtWorld(hit.px, hit.py, hit.pz);
      this.onVoxelEdit?.();
    }
  }

  update(dt) {
    // Update block debris physics
    for (let i = this.debris.length - 1; i >= 0; i--) {
      const d = this.debris[i];
      d.life -= dt;
      d.vy -= 14 * dt;
      d.mesh.position.x += d.vx * dt;
      d.mesh.position.y += d.vy * dt;
      d.mesh.position.z += d.vz * dt;
      if (d.life <= 0) {
        this.scene.remove(d.mesh);
        this.debris.splice(i, 1);
      }
    }

    if (this.mode !== 'walk' && this.mode !== 'fly') return;

    const euler = new THREE.Euler(this.pitch, this.yaw, 0, 'YXZ');
    this.camera.quaternion.setFromEuler(euler);

    const forward = new THREE.Vector3(-Math.sin(this.yaw), 0, -Math.cos(this.yaw));
    const right = new THREE.Vector3(Math.cos(this.yaw), 0, -Math.sin(this.yaw));
    const move = new THREE.Vector3();
    if (this.keys.has('KeyW') || this.keys.has('ArrowUp')) move.add(forward);
    if (this.keys.has('KeyS') || this.keys.has('ArrowDown')) move.sub(forward);
    if (this.keys.has('KeyD') || this.keys.has('ArrowRight')) move.add(right);
    if (this.keys.has('KeyA') || this.keys.has('ArrowLeft')) move.sub(right);
    if (move.lengthSq() > 0) move.normalize();

    const speed = this.mode === 'fly' ? (this.keys.has('ShiftLeft') ? 46 : 22) : (this.keys.has('ShiftLeft') ? 10 : 6.8);

    if (this.mode === 'fly') {
      this.camera.position.addScaledVector(move, speed * dt);
      if (this.keys.has('Space')) this.camera.position.y += speed * dt;
      if (this.keys.has('KeyQ') || this.keys.has('ControlLeft')) this.camera.position.y -= speed * dt;
    } else {
      // Classic Minecraft walking collision + jump + gentle stair step-up!
      const nx = this.camera.position.x + move.x * speed * dt;
      const nz = this.camera.position.z + move.z * speed * dt;
      const footY = Math.floor(this.camera.position.y - 1.6);
      const blocked = (px, pz) => isSolid(this.world.get(Math.floor(px), footY + 1, Math.floor(pz)))
        || isSolid(this.world.get(Math.floor(px), footY + 2, Math.floor(pz)));
      if (!blocked(nx, this.camera.position.z)) this.camera.position.x = nx;
      else if (!isSolid(this.world.get(Math.floor(nx), footY + 2, Math.floor(this.camera.position.z)))) {
        this.camera.position.x = nx;
        this.camera.position.y += 1.05;
      }
      if (!blocked(this.camera.position.x, nz)) this.camera.position.z = nz;
      else if (!isSolid(this.world.get(Math.floor(this.camera.position.x), footY + 2, Math.floor(nz)))) {
        this.camera.position.z = nz;
        this.camera.position.y += 1.05;
      }

      if (this.keys.has('Space') && this.onGround) {
        this.velY = 8.4;
        this.onGround = false;
      }
      this.velY = Math.max(-28, this.velY - 22 * dt);
      const nextY = this.camera.position.y + this.velY * dt;
      const groundBelow = isSolid(this.world.get(Math.floor(this.camera.position.x), Math.floor(nextY - 1.65), Math.floor(this.camera.position.z)));
      if (groundBelow && this.velY <= 0) {
        this.camera.position.y = Math.floor(nextY - 1.65) + 2.65;
        this.velY = 0;
        this.onGround = true;
      } else {
        this.camera.position.y = nextY;
        this.onGround = false;
      }
    }

    // Clamp softly to expanded world envelope
    this.camera.position.x = Math.max(4, Math.min(412, this.camera.position.x));
    this.camera.position.y = Math.max(4, Math.min(185, this.camera.position.y));
    this.camera.position.z = Math.max(4, Math.min(508, this.camera.position.z));

    const hit = this.raycastVoxel(9);
    if (hit) {
      this.targetHighlight.visible = true;
      this.targetHighlight.position.set(hit.x + 0.5, hit.y + 0.5, hit.z + 0.5);
    } else {
      this.targetHighlight.visible = false;
    }
  }
}
