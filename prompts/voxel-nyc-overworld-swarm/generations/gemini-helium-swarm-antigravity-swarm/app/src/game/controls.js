import {
  WORLD_X,
  WORLD_Y,
  WORLD_Z,
  WORLD_MIN_X,
  WORLD_MAX_X,
  WORLD_MIN_Z,
  WORLD_MAX_Z,
  WATER_LEVEL,
  GROUND_Y,
  BLOCK,
  BLOCK_PROPS,
  CAMERA_PRESETS,
} from '../core/contracts.js';

const PLAY_MIN_X = WORLD_MIN_X + 4; // -156
const PLAY_MAX_X = WORLD_MAX_X - 4; //  604
const PLAY_MIN_Z = WORLD_MIN_Z + 4; // -156
const PLAY_MAX_Z = WORLD_MAX_Z - 4; //  732

const PITCH_LIMIT = Math.PI * 0.488; // ~87.8 deg
const EYE_HEIGHT = 1.62;
const PLAYER_HALF_W = 0.3;
const PLAYER_HEIGHT = 1.8;
const GRAVITY = -24.0;
const JUMP_SPEED = 8.6;
const WALK_SPEED = 6.2;
const SPRINT_MULT = 1.55;
const SWIM_SPEED = 4.2;
const WATER_SURFACE_Y = WATER_LEVEL + 0.85;
const RAYCAST_MAX_DIST = 9.0;
const FLY_MIN_SPEED = 8.0;
const FLY_MAX_SPEED = 90.0;
const FLY_DEFAULT_SPEED = 28.0;
const FLY_BOOST_MULT = 2.4;
const LOOK_SENSITIVITY = 0.0024;
const DRAG_SENSITIVITY = 0.0036;
const LOOK_DAMPING = 16.0;
const MOVE_DAMPING_FLY = 9.0;
const STEP_HEIGHT = 1.02;

const DEFAULT_HOTBAR = [
  BLOCK.GRASS,
  BLOCK.LIMESTONE,
  BLOCK.RED_BRICK,
  BLOCK.GLASS_SKY,
  BLOCK.WINDOW_LIT_WARM,
  BLOCK.LAMP_GLOW,
  BLOCK.NEON_CYAN,
  BLOCK.CHERRY_LEAVES,
  BLOCK.GOLD_METAL,
];

// Curated closed-loop Catmull-Rom cinematic tour opening in the Minecraft Overworld Village
// and soaring across the Hudson into all iconic NYC vistas.
// Each keyframe defines camera position, look-at target, and segment duration (seconds).
const TOUR_WAYPOINTS = [
  // 0. Open inside the sunlit Minecraft Overworld Village overlooking Manhattan across the Hudson
  { pos: [-92, 34, 342], target: [160, 44, 318], duration: 5.0 },
  { pos: [-56, 36, 330], target: [190, 46, 316], duration: 5.0 },
  // 1. Soar across the shimmering Hudson toward Midtown, then curve south to Brooklyn Bridge sunrise
  { pos: [14, 46, 386], target: [196, 52, 340], duration: 5.0 },
  { pos: [120, 44, 520], target: [310, 42, 468], duration: 5.0 },
  { pos: [326, 40, 536], target: [358, 37, 464], duration: 5.5 },
  { pos: [356, 29, 446], target: [262, 42, 412], duration: 5.0 },
  // 2. Sweep north along East River to 42nd St Manhattanhenge canyon (z=290)
  { pos: [326, 38, 348], target: [248, 42, 292], duration: 4.5 },
  { pos: [272, 24, 290], target: [120, 26, 290], duration: 5.5 },
  { pos: [236, 46, 304], target: [276, 62, 292], duration: 4.5 },
  // 3. Descend into electric Times Square
  { pos: [204, 34, 340], target: [184, 28, 280], duration: 5.0 },
  { pos: [193, 25, 316], target: [186, 28, 266], duration: 4.5 },
  // 4. Expansive Central Park framed by snow-capped Minecraft Extreme Hills behind
  { pos: [232, 56, 232], target: [192, 22, 120], duration: 5.0 },
  { pos: [222, 23, 160], target: [210, 19, 185], duration: 4.5 },
  { pos: [184, 26, 134], target: [182, 32, 24], duration: 4.5 },
  { pos: [214, 48, 72], target: [186, 56, -68], duration: 4.5 },
  // 5. Swoop east over Midtown skyline into Brooklyn brownstones & gritty alley mugging
  { pos: [308, 62, 200], target: [406, 22, 342], duration: 5.5 },
  { pos: [414, 21, 456], target: [408, 17, 436], duration: 5.0 },
  // 6. Classic DUMBO bridge frame -> One WTC -> Statue of Liberty & Minecraft ocean archipelago
  { pos: [408, 20, 466], target: [338, 34, 464], duration: 4.5 },
  { pos: [298, 52, 496], target: [148, 68, 466], duration: 5.0 },
  { pos: [20, 74, 550], target: [148, 76, 466], duration: 5.0 },
  { pos: [-6, 38, 568], target: [52, 50, 518], duration: 5.5 },
  // Return majestically north past the Minecraft cliff waterfall back to the Village
  { pos: [-48, 42, 436], target: [-62, 26, 318], duration: 5.0 },
];

const TOUR_TOTAL_DURATION = TOUR_WAYPOINTS.reduce((sum, w) => sum + w.duration, 0);

function clamp(v, min, max) {
  return v < min ? min : v > max ? max : v;
}

function wrapAngleDiff(target, current) {
  let diff = (target - current) % (Math.PI * 2);
  if (diff > Math.PI) diff -= Math.PI * 2;
  if (diff < -Math.PI) diff += Math.PI * 2;
  return diff;
}

function smoothstep01(t) {
  const c = clamp(t, 0, 1);
  return c * c * (3 - 2 * c);
}

function catmullRom1D(p0, p1, p2, p3, t) {
  const t2 = t * t;
  const t3 = t2 * t;
  return (
    0.5 *
    (2 * p1 +
      (-p0 + p2) * t +
      (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 +
      (-p0 + 3 * p1 - 3 * p2 + p3) * t3)
  );
}

function catmullRomVec3(a, b, c, d, t, out) {
  out[0] = catmullRom1D(a[0], b[0], c[0], d[0], t);
  out[1] = catmullRom1D(a[1], b[1], c[1], d[1], t);
  out[2] = catmullRom1D(a[2], b[2], c[2], d[2], t);
  return out;
}

function isEditableElement(el) {
  if (!el) return false;
  const tag = el.tagName;
  if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') return true;
  if (el.isContentEditable) return true;
  return false;
}

function isSolidBlock(id) {
  if (id <= 0) return false;
  const p = BLOCK_PROPS[id];
  return Boolean(p && p.solid && !p.water);
}

function isWaterBlock(id) {
  if (id <= 0) return false;
  if (id === BLOCK.WATER) return true;
  const p = BLOCK_PROPS[id];
  return Boolean(p && p.water);
}

export class CameraControls {
  constructor(canvas, store, callbacks = {}) {
    this.canvas = canvas;
    this.store = store;
    this.callbacks = callbacks || {};

    this.pos = [374, 34, 434];
    this.yaw = Math.PI;
    this.pitch = 0.05;
    this._targetYaw = this.yaw;
    this._targetPitch = this.pitch;
    this._targetDist = 40;

    this.mode = 'fly'; // 'fly' | 'walk' | 'tour'
    this.hotbar = DEFAULT_HOTBAR.slice();
    this.selectedSlot = 0;
    this.hoveredBlock = null;
    this.pointerLocked = false;
    this.currentPresetId = null;

    this.flySpeed = FLY_DEFAULT_SPEED;
    this._vel = [0, 0, 0];
    this._onGround = false;
    this._inWater = false;
    this._eyeStepOffset = 0;
    this._stepDistance = 0;

    this._keys = new Set();
    this._dragging = false;
    this._dragMoved = false;
    this._lastMouseX = 0;
    this._lastMouseY = 0;
    this._hasInteracted = false;

    this._transition = null;
    this._tourTime = 0;
    this._presetCycleIndex = 0;

    this._basisTmpPos = [0, 0, 0];
    this._basisTmpFwd = [1, 0, 0];
    this._basisTmpRight = [0, 0, 1];
    this._basisTmpUp = [0, 1, 0];
    this._basisTmpTarget = [1, 0, 0];
    this._tourPosTmp = [0, 0, 0];
    this._tourTargetTmp = [0, 0, 0];

    // Initialize to Hero Sunrise Shot (CAMERA_PRESETS[0]) if available
    if (Array.isArray(CAMERA_PRESETS) && CAMERA_PRESETS.length > 0) {
      const hero = CAMERA_PRESETS[0];
      this.currentPresetId = hero.id;
      this.setView(hero.pos, hero.target);
    }

    this._bindEvents();
  }

  _notifyFirstInteraction() {
    if (!this._hasInteracted) {
      this._hasInteracted = true;
      this.callbacks.onFirstInteraction?.();
    }
  }

  _bindEvents() {
    this._onKeyDown = (e) => {
      if (isEditableElement(document.activeElement) || isEditableElement(e.target)) {
        return;
      }
      this._notifyFirstInteraction();

      const code = e.code;

      // Prevent browser scrolling on navigation keys
      if (
        code === 'Space' ||
        code === 'ArrowUp' ||
        code === 'ArrowDown' ||
        code === 'ArrowLeft' ||
        code === 'ArrowRight'
      ) {
        e.preventDefault();
      }

      this._keys.add(code);

      if (e.repeat) return;

      // Hotbar 1..9
      if (code.startsWith('Digit')) {
        const digit = Number(code.slice(5));
        if (digit >= 1 && digit <= 9) {
          this.selectSlot(digit - 1);
          return;
        }
      }

      // F: toggle Fly / Walk
      if (code === 'KeyF') {
        if (this.mode === 'tour') {
          this.setMode('fly');
        } else {
          this.setMode(this.mode === 'walk' ? 'fly' : 'walk');
        }
        return;
      }

      // T: toggle Cinematic Tour
      if (code === 'KeyT') {
        this.setMode(this.mode === 'tour' ? 'fly' : 'tour');
        return;
      }

      // P: cycle camera presets
      if (code === 'KeyP' && Array.isArray(CAMERA_PRESETS) && CAMERA_PRESETS.length > 0) {
        const idx = CAMERA_PRESETS.findIndex((p) => p.id === this.currentPresetId);
        this._presetCycleIndex = ((idx >= 0 ? idx : this._presetCycleIndex) + 1) % CAMERA_PRESETS.length;
        this.goToPreset(CAMERA_PRESETS[this._presetCycleIndex].id, false);
      }
    };

    this._onKeyUp = (e) => {
      this._keys.delete(e.code);
    };

    this._onBlur = () => {
      this._keys.clear();
      this._dragging = false;
    };

    this._onMouseDown = (e) => {
      this._notifyFirstInteraction();
      if (e.button === 0) {
        if (this.mode === 'walk' && (this.pointerLocked || e.altKey)) {
          this._tryBreakBlock();
          return;
        }
        this._dragging = true;
        this._dragMoved = false;
        this._lastMouseX = e.clientX;
        this._lastMouseY = e.clientY;
      } else if (e.button === 2) {
        if (this.mode === 'walk' && (this.pointerLocked || e.altKey || this.hoveredBlock)) {
          this._tryPlaceBlock();
        }
      }
    };

    this._onMouseMove = (e) => {
      if (this.pointerLocked) {
        const dx = e.movementX || 0;
        const dy = e.movementY || 0;
        if (dx !== 0 || dy !== 0) {
          this._applyLookDelta(dx * LOOK_SENSITIVITY, -dy * LOOK_SENSITIVITY);
        }
        return;
      }

      if (!this._dragging) return;
      const dx = e.clientX - this._lastMouseX;
      const dy = e.clientY - this._lastMouseY;
      this._lastMouseX = e.clientX;
      this._lastMouseY = e.clientY;

      if (Math.abs(dx) + Math.abs(dy) > 1.5) {
        this._dragMoved = true;
      }
      if (dx !== 0 || dy !== 0) {
        this._applyLookDelta(dx * DRAG_SENSITIVITY, -dy * DRAG_SENSITIVITY);
      }
    };

    this._onMouseUp = (e) => {
      if (e.button !== 0) return;
      const wasClick = this._dragging && !this._dragMoved;
      this._dragging = false;
      this._dragMoved = false;

      if (wasClick && !this.pointerLocked && this.canvas && this.canvas.requestPointerLock) {
        if (this.mode === 'walk' || (this.mode === 'fly' && !e.altKey)) {
          // Only enter pointer lock on clean canvas click (safe in headless browsers/iframes)
          try {
            const p = this.canvas.requestPointerLock();
            if (p && typeof p.catch === 'function') p.catch(() => {});
          } catch (_) {
            // Ignore pointer lock rejection gracefully
          }
        }
      }
    };

    this._onWheel = (e) => {
      this._notifyFirstInteraction();
      if (this.mode === 'walk') {
        e.preventDefault();
        const dir = e.deltaY > 0 ? 1 : -1;
        const next = (this.selectedSlot + dir + this.hotbar.length) % this.hotbar.length;
        this.selectSlot(next);
      } else {
        e.preventDefault();
        const factor = e.deltaY < 0 ? 1.16 : 1 / 1.16;
        this.flySpeed = clamp(this.flySpeed * factor, FLY_MIN_SPEED, FLY_MAX_SPEED);
      }
    };

    this._onContextMenu = (e) => {
      e.preventDefault();
    };

    this._onPointerLockChange = () => {
      this.pointerLocked = document.pointerLockElement === this.canvas;
      if (!this.pointerLocked) {
        this._dragging = false;
      }
      this.callbacks.onPointerLockChange?.(this.pointerLocked);
    };

    window.addEventListener('keydown', this._onKeyDown, { passive: false });
    window.addEventListener('keyup', this._onKeyUp);
    window.addEventListener('blur', this._onBlur);
    window.addEventListener('mousemove', this._onMouseMove);
    window.addEventListener('mouseup', this._onMouseUp);
    document.addEventListener('pointerlockchange', this._onPointerLockChange);

    if (this.canvas) {
      this.canvas.addEventListener('mousedown', this._onMouseDown);
      this.canvas.addEventListener('wheel', this._onWheel, { passive: false });
      this.canvas.addEventListener('contextmenu', this._onContextMenu);
    }
  }

  _applyLookDelta(dYaw, dPitch) {
    if (this.mode === 'tour') {
      // Allow immediate manual takeover when user looks around during tour
      this.mode = 'fly';
      this.callbacks.onModeChanged?.(this.mode);
    }
    this._transition = null;
    this._targetYaw += dYaw;
    this._targetPitch = clamp(this._targetPitch + dPitch, -PITCH_LIMIT, PITCH_LIMIT);
  }

  setView(pos, target) {
    if (this.mode === 'tour') {
      this.mode = 'fly';
      this.callbacks.onModeChanged?.(this.mode);
    }
    this._transition = null;
    this._vel[0] = 0;
    this._vel[1] = 0;
    this._vel[2] = 0;
    this._eyeStepOffset = 0;

    this.pos[0] = pos[0];
    this.pos[1] = pos[1];
    this.pos[2] = pos[2];

    if (target) {
      const dx = target[0] - pos[0];
      const dy = target[1] - pos[1];
      const dz = target[2] - pos[2];
      const horiz = Math.hypot(dx, dz);
      const dist = Math.hypot(dx, dy, dz);
      if (dist > 1e-5) {
        this._targetDist = dist;
        this.yaw = horiz > 1e-6 ? Math.atan2(dz, dx) : this.yaw;
        this.pitch = clamp(Math.atan2(dy, Math.max(1e-6, horiz)), -PITCH_LIMIT, PITCH_LIMIT);
        this._targetYaw = this.yaw;
        this._targetPitch = this.pitch;
      }
    }

    this._updateRaycast();
  }

  goToPreset(presetId, instantOrDuration = false, durationArg = 1.4) {
    if (!Array.isArray(CAMERA_PRESETS) || CAMERA_PRESETS.length === 0) return null;

    let preset = null;
    if (typeof presetId === 'object' && presetId !== null) {
      preset = presetId;
    } else if (typeof presetId === 'number') {
      preset = CAMERA_PRESETS[clamp(presetId | 0, 0, CAMERA_PRESETS.length - 1)];
    } else {
      preset = CAMERA_PRESETS.find((p) => p.id === presetId) || null;
    }
    if (!preset) return null;

    let instant = false;
    let duration = durationArg;
    if (typeof instantOrDuration === 'boolean') {
      instant = instantOrDuration;
    } else if (typeof instantOrDuration === 'number') {
      instant = instantOrDuration <= 0;
      duration = instantOrDuration;
    }

    this.currentPresetId = preset.id;
    const presetIdx = CAMERA_PRESETS.indexOf(preset);
    if (presetIdx >= 0) this._presetCycleIndex = presetIdx;

    if (this.mode === 'tour' || this.mode === 'walk') {
      this.mode = 'fly';
      this.callbacks.onModeChanged?.(this.mode);
    }

    if (instant || duration <= 0.001) {
      this.setView(preset.pos, preset.target);
    } else {
      const dx = preset.target[0] - preset.pos[0];
      const dy = preset.target[1] - preset.pos[1];
      const dz = preset.target[2] - preset.pos[2];
      const horiz = Math.hypot(dx, dz);
      const endYaw = horiz > 1e-6 ? Math.atan2(dz, dx) : this.yaw;
      const endPitch = clamp(Math.atan2(dy, Math.max(1e-6, horiz)), -PITCH_LIMIT, PITCH_LIMIT);
      this._targetDist = Math.max(4, Math.hypot(dx, dy, dz));

      this._vel[0] = 0;
      this._vel[1] = 0;
      this._vel[2] = 0;

      this._transition = {
        elapsed: 0,
        duration: Math.max(0.15, duration),
        startPos: [this.pos[0], this.pos[1], this.pos[2]],
        endPos: [preset.pos[0], preset.pos[1], preset.pos[2]],
        startYaw: this.yaw,
        endYaw: this.yaw + wrapAngleDiff(endYaw, this.yaw),
        startPitch: this.pitch,
        endPitch,
      };
    }

    this.callbacks.onPresetChanged?.(preset, instant);
    return preset;
  }

  setMode(mode) {
    if (mode !== 'fly' && mode !== 'walk' && mode !== 'tour') return;
    if (this.mode === mode) return;

    this.mode = mode;
    this._transition = null;
    this._vel[0] = 0;
    this._vel[1] = 0;
    this._vel[2] = 0;
    this._eyeStepOffset = 0;
    this._stepDistance = 0;

    if (mode === 'walk') {
      this._snapToSafeWalkPosition();
      this._updateRaycast();
    } else {
      this.hoveredBlock = null;
    }

    if (mode === 'tour') {
      this._tourTime = 0;
      if (this.pointerLocked && document.exitPointerLock) {
        try {
          document.exitPointerLock();
        } catch (_) {}
      }
    }

    this.callbacks.onModeChanged?.(mode);
  }

  selectSlot(index) {
    if (this.hotbar.length === 0) return;
    const clamped = clamp(index | 0, 0, this.hotbar.length - 1);
    this.selectedSlot = clamped;
    this.callbacks.onHotbarChanged?.(this.hotbar, this.selectedSlot);
  }

  _snapToSafeWalkPosition() {
    // Clamp inside playable Minecraft Overworld + NYC bounds
    this.pos[0] = clamp(this.pos[0], PLAY_MIN_X, PLAY_MAX_X);
    this.pos[2] = clamp(this.pos[2], PLAY_MIN_Z, PLAY_MAX_Z);
    this.pos[1] = clamp(this.pos[1], WATER_SURFACE_Y + EYE_HEIGHT, WORLD_Y - 2);

    const bx = Math.floor(this.pos[0]);
    const bz = Math.floor(this.pos[2]);

    // If inside solid voxels, lift smoothly to the first clear 2-block headspace
    let feetY = this.pos[1] - EYE_HEIGHT;
    if (this._collidesBox(this.pos[0], feetY, this.pos[2])) {
      let y = Math.floor(feetY);
      while (y < WORLD_Y - 3 && this._collidesBox(this.pos[0], y, this.pos[2])) {
        y += 1;
      }
      this.pos[1] = y + EYE_HEIGHT;
      this._onGround = true;
      return;
    }

    // If floating far above the ground in fly mode, gently drop right above the surface below
    if (this.store) {
      let solidBelow = -1;
      for (let y = Math.min(WORLD_Y - 1, Math.floor(feetY)); y >= 0; y--) {
        if (isSolidBlock(this.store.get(bx, y, bz))) {
          solidBelow = y;
          break;
        }
      }
      const surfaceY = Math.max(
        solidBelow >= 0 ? solidBelow + 1 : GROUND_Y + 1,
        WATER_SURFACE_Y - 0.6
      );
      if (feetY - surfaceY > 8.0) {
        this.pos[1] = surfaceY + EYE_HEIGHT;
        this._onGround = true;
      } else {
        this._onGround = feetY - surfaceY < 0.08;
      }
    }
  }

  getCameraBasis() {
    const cosP = Math.cos(this.pitch);
    const sinP = Math.sin(this.pitch);
    const cosY = Math.cos(this.yaw);
    const sinY = Math.sin(this.yaw);

    const fx = cosY * cosP;
    const fy = sinP;
    const fz = sinY * cosP;

    // right = normalize(cross(forward, worldUp)) = normalize(-fz, 0, fx)
    const rx = -sinY;
    const ry = 0;
    const rz = cosY;

    // up = cross(right, forward)
    const ux = ry * fz - rz * fy;
    const uy = rz * fx - rx * fz;
    const uz = rx * fy - ry * fx;

    const px = this.pos[0];
    const py = this.pos[1] + this._eyeStepOffset;
    const pz = this.pos[2];

    this._basisTmpPos[0] = px;
    this._basisTmpPos[1] = py;
    this._basisTmpPos[2] = pz;

    this._basisTmpFwd[0] = fx;
    this._basisTmpFwd[1] = fy;
    this._basisTmpFwd[2] = fz;

    this._basisTmpRight[0] = rx;
    this._basisTmpRight[1] = ry;
    this._basisTmpRight[2] = rz;

    this._basisTmpUp[0] = ux;
    this._basisTmpUp[1] = uy;
    this._basisTmpUp[2] = uz;

    this._basisTmpTarget[0] = px + fx * this._targetDist;
    this._basisTmpTarget[1] = py + fy * this._targetDist;
    this._basisTmpTarget[2] = pz + fz * this._targetDist;

    return {
      pos: this._basisTmpPos,
      forward: this._basisTmpFwd,
      right: this._basisTmpRight,
      up: this._basisTmpUp,
      target: this._basisTmpTarget,
    };
  }

  update(dtRaw) {
    const dt = clamp(dtRaw || 0.016, 0.0001, 0.05);

    // Decay smooth stair step-up eye offset
    if (Math.abs(this._eyeStepOffset) > 0.0005) {
      this._eyeStepOffset *= Math.exp(-16.0 * dt);
    } else {
      this._eyeStepOffset = 0;
    }

    // Active smooth preset ease transition
    if (this._transition) {
      this._updateTransition(dt);
      this.hoveredBlock = null;
      return;
    }

    // Silky damped mouse look
    const lookAlpha = 1 - Math.exp(-LOOK_DAMPING * dt);
    this.yaw += (this._targetYaw - this.yaw) * lookAlpha;
    this.pitch += (this._targetPitch - this.pitch) * lookAlpha;

    if (this.mode === 'tour') {
      this._updateTour(dt);
      this.hoveredBlock = null;
      return;
    }

    if (this.mode === 'fly') {
      this._updateFly(dt);
      this.hoveredBlock = null;
      return;
    }

    this._updateWalk(dt);
    this._updateRaycast();
  }

  _updateTransition(dt) {
    const tr = this._transition;
    tr.elapsed += dt;
    const u = smoothstep01(tr.elapsed / tr.duration);

    this.pos[0] = tr.startPos[0] + (tr.endPos[0] - tr.startPos[0]) * u;
    this.pos[1] = tr.startPos[1] + (tr.endPos[1] - tr.startPos[1]) * u;
    this.pos[2] = tr.startPos[2] + (tr.endPos[2] - tr.startPos[2]) * u;

    this.yaw = tr.startYaw + (tr.endYaw - tr.startYaw) * u;
    this.pitch = tr.startPitch + (tr.endPitch - tr.startPitch) * u;
    this._targetYaw = this.yaw;
    this._targetPitch = this.pitch;

    if (tr.elapsed >= tr.duration) {
      this._transition = null;
    }
  }

  _updateTour(dt) {
    this._tourTime = (this._tourTime + dt) % TOUR_TOTAL_DURATION;

    const n = TOUR_WAYPOINTS.length;
    let accum = 0;
    let segIdx = 0;
    let localT = 0;
    for (let i = 0; i < n; i++) {
      const dur = TOUR_WAYPOINTS[i].duration;
      if (this._tourTime < accum + dur || i === n - 1) {
        segIdx = i;
        localT = clamp((this._tourTime - accum) / dur, 0, 1);
        break;
      }
      accum += dur;
    }

    const w0 = TOUR_WAYPOINTS[(segIdx - 1 + n) % n];
    const w1 = TOUR_WAYPOINTS[segIdx];
    const w2 = TOUR_WAYPOINTS[(segIdx + 1) % n];
    const w3 = TOUR_WAYPOINTS[(segIdx + 2) % n];

    catmullRomVec3(w0.pos, w1.pos, w2.pos, w3.pos, localT, this._tourPosTmp);
    catmullRomVec3(w0.target, w1.target, w2.target, w3.target, localT, this._tourTargetTmp);

    this.pos[0] = this._tourPosTmp[0];
    this.pos[1] = this._tourPosTmp[1];
    this.pos[2] = this._tourPosTmp[2];

    const dx = this._tourTargetTmp[0] - this.pos[0];
    const dy = this._tourTargetTmp[1] - this.pos[1];
    const dz = this._tourTargetTmp[2] - this.pos[2];
    const horiz = Math.hypot(dx, dz);
    this._targetDist = Math.max(4, Math.hypot(dx, dy, dz));
    this.yaw = horiz > 1e-6 ? Math.atan2(dz, dx) : this.yaw;
    this.pitch = clamp(Math.atan2(dy, Math.max(1e-6, horiz)), -PITCH_LIMIT, PITCH_LIMIT);
    this._targetYaw = this.yaw;
    this._targetPitch = this.pitch;
  }

  _updateFly(dt) {
    let moveFwd = 0;
    let moveRight = 0;
    let moveUp = 0;

    if (this._keys.has('KeyW') || this._keys.has('ArrowUp')) moveFwd += 1;
    if (this._keys.has('KeyS') || this._keys.has('ArrowDown')) moveFwd -= 1;
    if (this._keys.has('KeyD') || this._keys.has('ArrowRight')) moveRight += 1;
    if (this._keys.has('KeyA') || this._keys.has('ArrowLeft')) moveRight -= 1;
    if (this._keys.has('Space') || this._keys.has('KeyE')) moveUp += 1;
    if (this._keys.has('ShiftLeft') || this._keys.has('ShiftRight') || this._keys.has('KeyQ')) {
      moveUp -= 1;
    }

    const boost = this._keys.has('ControlLeft') || this._keys.has('ControlRight') ? FLY_BOOST_MULT : 1.0;
    const maxSpeed = this.flySpeed * boost;

    const basis = this.getCameraBasis();
    const fwd = basis.forward;
    const right = basis.right;

    let wishX = fwd[0] * moveFwd + right[0] * moveRight;
    let wishY = fwd[1] * moveFwd + moveUp;
    let wishZ = fwd[2] * moveFwd + right[2] * moveRight;

    const wishLen = Math.hypot(wishX, wishY, wishZ);
    if (wishLen > 1e-5) {
      const inv = maxSpeed / wishLen;
      wishX *= inv;
      wishY *= inv;
      wishZ *= inv;
    }

    const alpha = 1 - Math.exp(-MOVE_DAMPING_FLY * dt);
    this._vel[0] += (wishX - this._vel[0]) * alpha;
    this._vel[1] += (wishY - this._vel[1]) * alpha;
    this._vel[2] += (wishZ - this._vel[2]) * alpha;

    this.pos[0] = clamp(this.pos[0] + this._vel[0] * dt, PLAY_MIN_X, PLAY_MAX_X);
    this.pos[1] = clamp(this.pos[1] + this._vel[1] * dt, 3, WORLD_Y + 96);
    this.pos[2] = clamp(this.pos[2] + this._vel[2] * dt, PLAY_MIN_Z, PLAY_MAX_Z);
  }

  _updateWalk(dt) {
    let moveFwd = 0;
    let moveRight = 0;

    if (this._keys.has('KeyW') || this._keys.has('ArrowUp')) moveFwd += 1;
    if (this._keys.has('KeyS') || this._keys.has('ArrowDown')) moveFwd -= 1;
    if (this._keys.has('KeyD') || this._keys.has('ArrowRight')) moveRight += 1;
    if (this._keys.has('KeyA') || this._keys.has('ArrowLeft')) moveRight -= 1;

    const cosY = Math.cos(this.yaw);
    const sinY = Math.sin(this.yaw);
    const fwdX = cosY;
    const fwdZ = sinY;
    const rightX = -sinY;
    const rightZ = cosY;

    let wishX = fwdX * moveFwd + rightX * moveRight;
    let wishZ = fwdZ * moveFwd + rightZ * moveRight;
    const wishLen = Math.hypot(wishX, wishZ);
    if (wishLen > 1e-5) {
      wishX /= wishLen;
      wishZ /= wishLen;
    }

    const feetY = this.pos[1] - EYE_HEIGHT;
    const inWater = this._isInWater(this.pos[0], feetY, this.pos[2]);
    this._inWater = inWater;

    const sprinting = !inWater && (this._keys.has('ControlLeft') || this._keys.has('ControlRight'));
    const speed = inWater ? SWIM_SPEED : WALK_SPEED * (sprinting ? SPRINT_MULT : 1.0);

    const targetVX = wishX * speed;
    const targetVZ = wishZ * speed;
    const accel = this._onGround ? 18.0 : inWater ? 8.0 : 5.5;
    const alpha = 1 - Math.exp(-accel * dt);
    this._vel[0] += (targetVX - this._vel[0]) * alpha;
    this._vel[2] += (targetVZ - this._vel[2]) * alpha;

    const spaceDown = this._keys.has('Space');
    const shiftDown = this._keys.has('ShiftLeft') || this._keys.has('ShiftRight');

    if (inWater) {
      // Gentle buoyancy + swimming controls
      const depth = WATER_SURFACE_Y - (feetY + 0.75);
      const buoyancy = clamp(depth * 7.5, -2.0, 9.5);
      this._vel[1] += (buoyancy - 2.6 * this._vel[1]) * dt;
      if (spaceDown) {
        this._vel[1] += (4.8 - this._vel[1]) * (1 - Math.exp(-8.0 * dt));
      } else if (shiftDown) {
        this._vel[1] += (-4.2 - this._vel[1]) * (1 - Math.exp(-8.0 * dt));
      }
      this._vel[1] = clamp(this._vel[1], -6.5, 6.0);
    } else {
      if (spaceDown && this._onGround) {
        this._vel[1] = JUMP_SPEED;
        this._onGround = false;
      }
      this._vel[1] += GRAVITY * dt;
      if (this._vel[1] < -48.0) this._vel[1] = -48.0;
    }

    // Resolve horizontal movement with automatic 1-block step-up
    const prevX = this.pos[0];
    const prevZ = this.pos[2];

    const dx = this._vel[0] * dt;
    if (Math.abs(dx) > 1e-6) {
      this._moveAxisX(dx);
    }

    const dz = this._vel[2] * dt;
    if (Math.abs(dz) > 1e-6) {
      this._moveAxisZ(dz);
    }

    // Resolve vertical movement (gravity / jump / ceiling / ground)
    const dy = this._vel[1] * dt;
    this._moveAxisY(dy);

    // Keep within playable Minecraft Overworld + NYC perimeter
    this.pos[0] = clamp(this.pos[0], PLAY_MIN_X, PLAY_MAX_X);
    this.pos[2] = clamp(this.pos[2], PLAY_MIN_Z, PLAY_MAX_Z);
    if (this.pos[1] < 2.5) {
      this.pos[1] = WATER_SURFACE_Y + EYE_HEIGHT;
      this._vel[1] = 0;
    }

    // Footstep trigger on solid ground
    if (this._onGround && !inWater) {
      const moved = Math.hypot(this.pos[0] - prevX, this.pos[2] - prevZ);
      this._stepDistance += moved;
      if (this._stepDistance >= 1.85) {
        this._stepDistance = 0;
        this.callbacks.onFootstep?.();
      }
    }
  }

  _moveAxisX(dx) {
    const nextX = this.pos[0] + dx;
    const feetY = this.pos[1] - EYE_HEIGHT;
    if (!this._collidesBox(nextX, feetY, this.pos[2])) {
      this.pos[0] = nextX;
      return;
    }

    // Automatic 1-block step-up (stairs, Bethesda Terrace, brownstone stoops)
    if (this._onGround || this._inWater) {
      const stepY = feetY + STEP_HEIGHT;
      if (
        !this._collidesBox(this.pos[0], stepY, this.pos[2]) &&
        !this._collidesBox(nextX, stepY, this.pos[2])
      ) {
        const landedFeet = this._findStepLandingY(nextX, stepY, this.pos[2], feetY);
        const rise = landedFeet - feetY;
        if (rise > 0.01 && rise <= STEP_HEIGHT + 0.02) {
          this.pos[0] = nextX;
          this.pos[1] = landedFeet + EYE_HEIGHT;
          this._eyeStepOffset -= rise;
          return;
        }
      }
    }

    this._vel[0] = 0;
  }

  _moveAxisZ(dz) {
    const nextZ = this.pos[2] + dz;
    const feetY = this.pos[1] - EYE_HEIGHT;
    if (!this._collidesBox(this.pos[0], feetY, nextZ)) {
      this.pos[2] = nextZ;
      return;
    }

    // Automatic 1-block step-up
    if (this._onGround || this._inWater) {
      const stepY = feetY + STEP_HEIGHT;
      if (
        !this._collidesBox(this.pos[0], stepY, this.pos[2]) &&
        !this._collidesBox(this.pos[0], stepY, nextZ)
      ) {
        const landedFeet = this._findStepLandingY(this.pos[0], stepY, nextZ, feetY);
        const rise = landedFeet - feetY;
        if (rise > 0.01 && rise <= STEP_HEIGHT + 0.02) {
          this.pos[2] = nextZ;
          this.pos[1] = landedFeet + EYE_HEIGHT;
          this._eyeStepOffset -= rise;
          return;
        }
      }
    }

    this._vel[2] = 0;
  }

  _findStepLandingY(x, highY, z, origFeetY) {
    const targetTop = Math.floor(origFeetY) + 1.0;
    if (targetTop <= highY && !this._collidesBox(x, targetTop, z)) {
      return targetTop;
    }
    return highY;
  }

  _moveAxisY(dy) {
    const feetY = this.pos[1] - EYE_HEIGHT;
    const nextFeetY = feetY + dy;

    if (!this._collidesBox(this.pos[0], nextFeetY, this.pos[2])) {
      this.pos[1] = nextFeetY + EYE_HEIGHT;
      if (dy < 0) this._onGround = false;
      return;
    }

    if (dy < 0) {
      // Snap cleanly to top of blocking voxel
      const snappedFeet = Math.floor(nextFeetY) + 1.0;
      this.pos[1] = snappedFeet + EYE_HEIGHT;
      this._vel[1] = 0;
      this._onGround = true;
    } else if (dy > 0) {
      // Bump ceiling cleanly
      const headBlockY = Math.floor(nextFeetY + PLAYER_HEIGHT);
      this.pos[1] = headBlockY - PLAYER_HEIGHT - 0.001 + EYE_HEIGHT;
      this._vel[1] = 0;
    }
  }

  _collidesBox(px, feetY, pz) {
    if (!this.store) return false;
    const minX = Math.floor(px - PLAYER_HALF_W);
    const maxX = Math.floor(px + PLAYER_HALF_W);
    const minY = Math.floor(feetY + 0.001);
    const maxY = Math.floor(feetY + PLAYER_HEIGHT - 0.001);
    const minZ = Math.floor(pz - PLAYER_HALF_W);
    const maxZ = Math.floor(pz + PLAYER_HALF_W);

    for (let z = minZ; z <= maxZ; z++) {
      for (let x = minX; x <= maxX; x++) {
        for (let y = minY; y <= maxY; y++) {
          if (y < 0) return true;
          if (y >= WORLD_Y) continue;
          if (isSolidBlock(this.store.get(x, y, z))) {
            return true;
          }
        }
      }
    }
    return false;
  }

  _isInWater(px, feetY, pz) {
    if (!this.store) return false;
    const bx = Math.floor(px);
    const bz = Math.floor(pz);
    const idFeet = this.store.get(bx, Math.floor(feetY + 0.15), bz);
    const idWaist = this.store.get(bx, Math.floor(feetY + 0.75), bz);
    return isWaterBlock(idFeet) || isWaterBlock(idWaist);
  }

  _boxOverlapsPlayer(vx, vy, vz) {
    const px = this.pos[0];
    const feetY = this.pos[1] - EYE_HEIGHT;
    const pz = this.pos[2];
    return (
      vx + 1 > px - PLAYER_HALF_W &&
      vx < px + PLAYER_HALF_W &&
      vy + 1 > feetY &&
      vy < feetY + PLAYER_HEIGHT &&
      vz + 1 > pz - PLAYER_HALF_W &&
      vz < pz + PLAYER_HALF_W
    );
  }

  // Exact 3D Amanatides & Woo DDA voxel raycast (range 9 blocks)
  _updateRaycast() {
    if (!this.store || this.mode !== 'walk') {
      this.hoveredBlock = null;
      return;
    }

    const ox = this.pos[0];
    const oy = this.pos[1] + this._eyeStepOffset;
    const oz = this.pos[2];

    const cosP = Math.cos(this.pitch);
    const dx = Math.cos(this.yaw) * cosP;
    const dy = Math.sin(this.pitch);
    const dz = Math.sin(this.yaw) * cosP;

    let x = Math.floor(ox);
    let y = Math.floor(oy);
    let z = Math.floor(oz);

    const stepX = dx > 0 ? 1 : dx < 0 ? -1 : 0;
    const stepY = dy > 0 ? 1 : dy < 0 ? -1 : 0;
    const stepZ = dz > 0 ? 1 : dz < 0 ? -1 : 0;

    const tDeltaX = stepX !== 0 ? Math.abs(1 / dx) : Infinity;
    const tDeltaY = stepY !== 0 ? Math.abs(1 / dy) : Infinity;
    const tDeltaZ = stepZ !== 0 ? Math.abs(1 / dz) : Infinity;

    let tMaxX = stepX > 0 ? (x + 1 - ox) * tDeltaX : stepX < 0 ? (ox - x) * tDeltaX : Infinity;
    let tMaxY = stepY > 0 ? (y + 1 - oy) * tDeltaY : stepY < 0 ? (oy - y) * tDeltaY : Infinity;
    let tMaxZ = stepZ > 0 ? (z + 1 - oz) * tDeltaZ : stepZ < 0 ? (oz - z) * tDeltaZ : Infinity;

    let nx = 0;
    let ny = 0;
    let nz = 0;
    let t = 0;

    const maxSteps = 64;
    for (let i = 0; i < maxSteps && t <= RAYCAST_MAX_DIST; i++) {
      if (
        x >= WORLD_MIN_X &&
        x < WORLD_MAX_X &&
        y >= 0 &&
        y < WORLD_Y &&
        z >= WORLD_MIN_Z &&
        z < WORLD_MAX_Z
      ) {
        const id = this.store.get(x, y, z);
        if (id > 0 && !isWaterBlock(id)) {
          this.hoveredBlock = { x, y, z, nx, ny, nz, blockId: id, distance: t };
          return;
        }
      }

      if (tMaxX < tMaxY) {
        if (tMaxX < tMaxZ) {
          x += stepX;
          t = tMaxX;
          tMaxX += tDeltaX;
          nx = -stepX;
          ny = 0;
          nz = 0;
        } else {
          z += stepZ;
          t = tMaxZ;
          tMaxZ += tDeltaZ;
          nx = 0;
          ny = 0;
          nz = -stepZ;
        }
      } else {
        if (tMaxY < tMaxZ) {
          y += stepY;
          t = tMaxY;
          tMaxY += tDeltaY;
          nx = 0;
          ny = -stepY;
          nz = 0;
        } else {
          z += stepZ;
          t = tMaxZ;
          tMaxZ += tDeltaZ;
          nx = 0;
          ny = 0;
          nz = -stepZ;
        }
      }
    }

    this.hoveredBlock = null;
  }

  _tryBreakBlock() {
    if (!this.store) return false;
    this._updateRaycast();
    const hit = this.hoveredBlock;
    if (!hit) return false;
    if (hit.y <= 0) return false; // Protect world floor

    const prevId = this.store.get(hit.x, hit.y, hit.z);
    if (prevId === BLOCK.AIR) return false;

    this.store.set(hit.x, hit.y, hit.z, BLOCK.AIR);
    this.callbacks.onBlockChanged?.(hit.x, hit.y, hit.z, BLOCK.AIR, prevId, 'break');
    this._updateRaycast();
    return true;
  }

  _tryPlaceBlock() {
    if (!this.store) return false;
    this._updateRaycast();
    const hit = this.hoveredBlock;
    if (!hit) return false;
    if (hit.nx === 0 && hit.ny === 0 && hit.nz === 0) return false;

    const tx = hit.x + hit.nx;
    const ty = hit.y + hit.ny;
    const tz = hit.z + hit.nz;

    if (
      tx < WORLD_MIN_X ||
      tx >= WORLD_MAX_X ||
      ty < 0 ||
      ty >= WORLD_Y ||
      tz < WORLD_MIN_Z ||
      tz >= WORLD_MAX_Z
    ) {
      return false;
    }

    const blockId = this.hotbar[this.selectedSlot];
    if (!blockId) return false;

    // Prevent placing a solid voxel inside the player
    if (isSolidBlock(blockId) && this._boxOverlapsPlayer(tx, ty, tz)) {
      return false;
    }

    const prevId = this.store.get(tx, ty, tz);
    if (prevId !== BLOCK.AIR && !isWaterBlock(prevId)) return false;

    this.store.set(tx, ty, tz, blockId);
    this.callbacks.onBlockChanged?.(tx, ty, tz, blockId, prevId, 'place');
    this._updateRaycast();
    return true;
  }

  dispose() {
    window.removeEventListener('keydown', this._onKeyDown);
    window.removeEventListener('keyup', this._onKeyUp);
    window.removeEventListener('blur', this._onBlur);
    window.removeEventListener('mousemove', this._onMouseMove);
    window.removeEventListener('mouseup', this._onMouseUp);
    document.removeEventListener('pointerlockchange', this._onPointerLockChange);

    if (this.canvas) {
      this.canvas.removeEventListener('mousedown', this._onMouseDown);
      this.canvas.removeEventListener('wheel', this._onWheel);
      this.canvas.removeEventListener('contextmenu', this._onContextMenu);
    }

    if (this.pointerLocked && document.exitPointerLock) {
      try {
        document.exitPointerLock();
      } catch (_) {}
    }

    this._keys.clear();
  }
}
