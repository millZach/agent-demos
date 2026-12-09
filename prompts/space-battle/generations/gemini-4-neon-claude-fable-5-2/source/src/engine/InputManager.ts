import type { GamePhase, GamepadPreset, MenuNavAction } from '../types';

export interface FrameInputActions {
  toggleCamera: boolean;
  cycleTarget: boolean;
  targetAttacker: boolean;
  togglePause: boolean;
  pointerLockLostPause: boolean;
  toggleHelp: boolean;
  toggleMute: boolean;
  fireSecondaryPressed: boolean;
  // Gamepad / menu navigation actions
  menuNav: MenuNavAction | null;
  menuConfirm: boolean;
  menuBack: boolean;
  hangarShipDelta: -1 | 0 | 1;
  hangarFactionToggle: boolean;
}

export interface FlightInputState {
  throttleUp: boolean;
  throttleDown: boolean;
  analogThrottleNudge: number;
  rollLeft: boolean;
  rollRight: boolean;
  analogRoll: number;
  boost: boolean;
  firePrimary: boolean;
  fireSecondary: boolean;
  /** Combined pitch/yaw aim offset in [-1, 1] with circular deadzone & curve */
  aimX: number;
  aimY: number;
  usingGamepad: boolean;
  flightRingRadius: number;
  virtualCursorX: number;
  virtualCursorY: number;
  reticleX: number;
  reticleY: number;
  pointerLocked: boolean;
}

interface DualRumbleActuator {
  playEffect?: (
    type: string,
    params: {
      startDelay?: number;
      duration?: number;
      weakMagnitude?: number;
      strongMagnitude?: number;
    }
  ) => Promise<unknown> | void;
}

/**
 * Unified Mouse (Pointer-Lock Virtual Cursor w/ Center Detent & Optional Auto-Center + Safe Unlocked Fallback) +
 * Keyboard (WASD throttle/roll + Arrow pitch/yaw + Q/E yaw + R target attacker) +
 * W3C Gamepad (Modern default & Classic presets, radial 0.12 deadzone, cubic curve, Dual-Rumble).
 */
export class InputManager {
  private readonly canvas: HTMLCanvasElement;
  private readonly keys = new Set<string>();
  private readonly onUserGesture?: () => void;

  private phase: GamePhase = 'hangar';
  private gamepadPreset: GamepadPreset = 'modern';
  /** E1: Default auto-center OFF (prevents opposite-direction return turns). Optional Gentle mode. */
  private autoCenter = false;
  /** G4: Mouse virtual-cursor sensitivity multiplier (0.4..2.0, default 1.0). */
  private mouseSensitivity = 1.0;
  /** Round 5 P1: Gamepad analog stick sensitivity multiplier (0.4..2.0, default 1.0). */
  private gamepadSensitivity = 1.0;

  private mousePrimaryDown = false;
  private mouseSecondaryDown = false;

  // Virtual flight cursor offset in CSS pixels from screen center, clamped to R = 0.22 * vh
  private vcX = 0;
  private vcY = 0;
  private static readonly RELOCK_BACKOFF_MS = [25, 75, 150];
  private pointerLocked = false;
  private simulatedPointerLock = false;
  private exitingPointerLock = false;
  private pendingRelockRequest = false;
  private relockRetryIndex = 0;
  private relockTimerId: number | null = null;
  // G3: Lock session tracking prevents stale async unlock from auto-pausing chained launches at t=0
  private playSessionId = 0;
  private playEnteredAtMs = 0;
  private lockedInPlaySessionId = -1;
  private mouseIdleTime = 0;
  private mouseInsideCanvas = true;
  private mouseOverHud = false;
  private blurIgnoreTimer = 0;
  private usingGamepadAim = false;

  // Deterministic QA simulated mouse aim override
  private simAimActive = false;

  // Smooth arrow-key / Q-E keyboard steering ramp (0 -> 1 over 0.25s)
  private kbAimX = 0;
  private kbAimY = 0;

  // Hangar turntable drag state (mouse + gamepad right stick)
  private draggingHangar = false;
  private lastDragX = 0;
  private lastDragY = 0;
  private hangarDeltaX = 0;
  private hangarDeltaY = 0;
  private hangarZoomDelta = 0;

  // Gamepad state
  private gamepadConnected = false;
  private gamepadName = '';
  private activeGamepadIndex: number | null = null;
  private prevButtons: boolean[] = [];
  private stickNavCooldown = 0;

  // Current frame polled gamepad flight channels
  private gpAimX = 0;
  private gpAimY = 0;
  private gpRoll = 0;
  private gpThrottleNudge = 0;
  private gpHangarOrbitX = 0;
  private gpHangarOrbitY = 0;
  private gpFirePrimary = false;
  private gpFireSecondary = false;
  private gpBoost = false;
  private gpThrottleUp = false;
  private gpThrottleDown = false;

  // One-shot frame actions
  private pendingActions: FrameInputActions = {
    toggleCamera: false,
    cycleTarget: false,
    targetAttacker: false,
    togglePause: false,
    pointerLockLostPause: false,
    toggleHelp: false,
    toggleMute: false,
    fireSecondaryPressed: false,
    menuNav: null,
    menuConfirm: false,
    menuBack: false,
    hangarShipDelta: 0,
    hangarFactionToggle: false,
  };

  private readonly handleKeyDownBound: (e: KeyboardEvent) => void;
  private readonly handleKeyUpBound: (e: KeyboardEvent) => void;
  private readonly handleMouseMoveBound: (e: MouseEvent) => void;
  private readonly handleMouseDownBound: (e: MouseEvent) => void;
  private readonly handleMouseUpBound: (e: MouseEvent) => void;
  private readonly handleMouseLeaveBound: () => void;
  private readonly handleMouseEnterBound: () => void;
  private readonly handleWheelBound: (e: WheelEvent) => void;
  private readonly handleContextMenuBound: (e: MouseEvent) => void;
  private readonly handleBlurBound: () => void;
  private readonly handlePointerLockChangeBound: () => void;
  private readonly handlePointerLockErrorBound: () => void;
  private readonly handleGamepadConnectedBound: (e: GamepadEvent) => void;
  private readonly handleGamepadDisconnectedBound: (e: GamepadEvent) => void;

  constructor(canvas: HTMLCanvasElement, onUserGesture?: () => void) {
    this.canvas = canvas;
    this.onUserGesture = onUserGesture;

    this.handleKeyDownBound = this.onKeyDown.bind(this);
    this.handleKeyUpBound = this.onKeyUp.bind(this);
    this.handleMouseMoveBound = this.onMouseMove.bind(this);
    this.handleMouseDownBound = this.onMouseDown.bind(this);
    this.handleMouseUpBound = this.onMouseUp.bind(this);
    this.handleMouseLeaveBound = this.onMouseLeave.bind(this);
    this.handleMouseEnterBound = this.onMouseEnter.bind(this);
    this.handleWheelBound = this.onWheel.bind(this);
    this.handleContextMenuBound = this.onContextMenu.bind(this);
    this.handleBlurBound = this.onBlur.bind(this);
    this.handlePointerLockChangeBound = this.onPointerLockChange.bind(this);
    this.handlePointerLockErrorBound = this.onPointerLockError.bind(this);
    this.handleGamepadConnectedBound = this.onGamepadConnected.bind(this);
    this.handleGamepadDisconnectedBound = this.onGamepadDisconnected.bind(this);

    window.addEventListener('keydown', this.handleKeyDownBound);
    window.addEventListener('keyup', this.handleKeyUpBound);
    window.addEventListener('mousemove', this.handleMouseMoveBound);
    window.addEventListener('mouseup', this.handleMouseUpBound);
    window.addEventListener('blur', this.handleBlurBound);
    window.addEventListener('gamepadconnected', this.handleGamepadConnectedBound);
    window.addEventListener('gamepaddisconnected', this.handleGamepadDisconnectedBound);
    document.addEventListener('pointerlockchange', this.handlePointerLockChangeBound);
    document.addEventListener('pointerlockerror', this.handlePointerLockErrorBound);
    document.documentElement.addEventListener('mouseleave', this.handleMouseLeaveBound);
    this.canvas.addEventListener('mouseleave', this.handleMouseLeaveBound);
    this.canvas.addEventListener('mouseenter', this.handleMouseEnterBound);
    this.canvas.addEventListener('mousedown', this.handleMouseDownBound);
    this.canvas.addEventListener('wheel', this.handleWheelBound, { passive: true });
    this.canvas.addEventListener('contextmenu', this.handleContextMenuBound);
  }

  public getFlightRingRadius(): number {
    return Math.max(80, Math.round(0.22 * window.innerHeight));
  }

  public setGamepadPreset(preset: GamepadPreset): void {
    this.gamepadPreset = preset;
  }

  public getGamepadPreset(): GamepadPreset {
    return this.gamepadPreset;
  }

  public setAutoCenter(enabled: boolean): void {
    this.autoCenter = Boolean(enabled);
  }

  public getAutoCenter(): boolean {
    return this.autoCenter;
  }

  public setMouseSensitivity(v: number): void {
    if (!Number.isFinite(v)) return;
    this.mouseSensitivity = Math.max(0.4, Math.min(2.0, v));
  }

  public getMouseSensitivity(): number {
    return this.mouseSensitivity;
  }

  public setGamepadSensitivity(v: number): void {
    if (!Number.isFinite(v)) return;
    this.gamepadSensitivity = Math.max(0.4, Math.min(2.0, v));
  }

  public getGamepadSensitivity(): number {
    return this.gamepadSensitivity;
  }

  public isPointerLocked(): boolean {
    return this.pointerLocked || this.simulatedPointerLock;
  }

  public getVirtualCursorPx(): [number, number] {
    return [Number(this.vcX.toFixed(2)), Number(this.vcY.toFixed(2))];
  }

  public markPlayStartNow(): void {
    if (this.phase === 'playing') {
      this.playEnteredAtMs = performance.now();
    }
  }

  private clearRelockTimer(): void {
    if (this.relockTimerId !== null) {
      window.clearTimeout(this.relockTimerId);
      this.relockTimerId = null;
    }
  }

  private scheduleRelockRetry(): void {
    if (
      this.phase !== 'playing' ||
      document.pointerLockElement === this.canvas ||
      this.relockRetryIndex >= InputManager.RELOCK_BACKOFF_MS.length
    ) {
      return;
    }
    this.clearRelockTimer();
    const delayMs = InputManager.RELOCK_BACKOFF_MS[this.relockRetryIndex++];
    this.relockTimerId = window.setTimeout(() => {
      this.relockTimerId = null;
      if (this.phase === 'playing' && document.pointerLockElement !== this.canvas) {
        this.requestFlightPointerLock(true);
      }
    }, delayMs);
  }

  public requestFlightPointerLock(isRetry = false): void {
    if (this.phase !== 'playing') return;
    if (!isRetry) {
      this.relockRetryIndex = 0;
      this.clearRelockTimer();
    }
    if (this.exitingPointerLock && document.pointerLockElement !== this.canvas) {
      this.exitingPointerLock = false;
    }
    // G3: If a programmatic exitPointerLock() is still finishing asynchronously, wait for its
    // pointerlockchange unlock event (plus bounded backoff safety) rather than binding to the stale lock!
    if (this.exitingPointerLock) {
      this.pendingRelockRequest = true;
      this.scheduleRelockRetry();
      return;
    }
    if (document.pointerLockElement === this.canvas) {
      this.pointerLocked = true;
      this.lockedInPlaySessionId = this.playSessionId;
      this.pendingRelockRequest = false;
      this.relockRetryIndex = 0;
      this.clearRelockTimer();
      return;
    }
    this.pendingRelockRequest = true;
    try {
      const req = this.canvas.requestPointerLock?.() as unknown as Promise<void> | undefined;
      if (req && typeof req.catch === 'function') {
        req.catch(() => {
          this.scheduleRelockRetry();
        });
      }
    } catch {
      this.scheduleRelockRetry();
    }
  }

  public exitPointerLock(): void {
    this.lockedInPlaySessionId = -1;
    this.simulatedPointerLock = false;
    this.pendingRelockRequest = false;
    this.relockRetryIndex = 0;
    this.clearRelockTimer();
    try {
      if (document.pointerLockElement === this.canvas) {
        this.exitingPointerLock = true;
        document.exitPointerLock?.();
        // Safety fallback only after event loop turns (in case a restricted browser swallows pointerlockchange)
        setTimeout(() => {
          if (this.exitingPointerLock && document.pointerLockElement !== this.canvas) {
            this.exitingPointerLock = false;
          }
        }, 120);
      }
    } catch {
      this.exitingPointerLock = false;
    }
  }

  public setPhase(phase: GamePhase): void {
    this.phase = phase;
    const playing = phase === 'playing';
    this.simAimActive = false;

    if (playing) {
      // G3: Bump session ID & timestamp so any stale async unlock from a prior session is ignored
      this.playSessionId += 1;
      this.playEnteredAtMs = performance.now();
      this.lockedInPlaySessionId = -1;
      this.pendingActions.pointerLockLostPause = false;

      this.draggingHangar = false;
      this.hangarDeltaX = 0;
      this.hangarDeltaY = 0;
      this.vcX = 0;
      this.vcY = 0;
      this.kbAimX = 0;
      this.kbAimY = 0;
      this.mouseIdleTime = 0;
      this.blurIgnoreTimer = 0;
      this.canvas.style.cursor = 'none';
    } else {
      this.mousePrimaryDown = false;
      this.mouseSecondaryDown = false;
      this.vcX = 0;
      this.vcY = 0;
      this.kbAimX = 0;
      this.kbAimY = 0;
      this.canvas.style.cursor = phase === 'hangar' ? 'grab' : 'default';
      this.exitPointerLock();
    }
  }

  public recenterAim(): void {
    this.vcX = 0;
    this.vcY = 0;
    this.kbAimX = 0;
    this.kbAimY = 0;
    this.mouseIdleTime = 0;
    this.simAimActive = false;
  }

  public setSimulatedMouseAim(normX: number, normY: number): void {
    const R = this.getFlightRingRadius();
    const len = Math.hypot(normX, normY);
    const scale = len > 1 ? 1 / len : 1;
    this.vcX = normX * scale * R;
    this.vcY = normY * scale * R;
    this.usingGamepadAim = false;
    this.mouseInsideCanvas = true;
    this.mouseOverHud = false;
    this.mouseIdleTime = 0;
    this.simAimActive = true;
  }

  public clearSimulatedMouseAim(): void {
    this.simAimActive = false;
    this.vcX = 0;
    this.vcY = 0;
    this.mouseIdleTime = 0;
  }

  /** QA helper for headless Chromium pointer-lock probing (#53 probe a) */
  public setSimulatedPointerLock(locked: boolean): void {
    const wasLocked = this.isPointerLocked();
    this.simulatedPointerLock = Boolean(locked);
    if (this.simulatedPointerLock && this.phase === 'playing') {
      this.lockedInPlaySessionId = this.playSessionId;
    } else if (!this.simulatedPointerLock && wasLocked && this.phase === 'playing') {
      this.vcX = 0;
      this.vcY = 0;
    }
  }

  /** Feeds directly into the real pointer-lock virtual cursor accumulator (#53 probe a) */
  public injectPointerLockDelta(dx: number, dy: number): void {
    if (this.phase !== 'playing') return;
    this.usingGamepadAim = false;
    this.simAimActive = false;
    this.mouseIdleTime = 0;
    this.mouseInsideCanvas = true;
    this.mouseOverHud = false;
    const gain = 0.9 * this.mouseSensitivity;
    this.vcX += dx * gain;
    this.vcY += dy * gain;
    this.clampVirtualCursor();
  }

  public getGamepadInfo(): { connected: boolean; name: string } {
    return {
      connected: this.gamepadConnected,
      name: this.gamepadName,
    };
  }

  public rumble(weakMagnitude: number, strongMagnitude: number, durationMs: number): void {
    if (!this.gamepadConnected) return;
    try {
      const gp = this.getActiveGamepad();
      if (!gp) return;
      const actuator = (gp as Gamepad & { vibrationActuator?: DualRumbleActuator })
        .vibrationActuator;
      if (actuator && typeof actuator.playEffect === 'function') {
        const res = actuator.playEffect('dual-rumble', {
          startDelay: 0,
          duration: Math.max(20, Math.min(800, durationMs)),
          weakMagnitude: Math.max(0, Math.min(1, weakMagnitude)),
          strongMagnitude: Math.max(0, Math.min(1, strongMagnitude)),
        });
        if (res && typeof (res as Promise<unknown>).catch === 'function') {
          (res as Promise<unknown>).catch(() => {});
        }
      }
    } catch {
      // Haptics unsupported or blocked
    }
  }

  private onPointerLockChange(): void {
    const nowLocked = document.pointerLockElement === this.canvas;
    const elapsedInPlayMs = performance.now() - this.playEnteredAtMs;
    const wasProgrammaticExit = !nowLocked && this.exitingPointerLock;
    if (!nowLocked) {
      this.exitingPointerLock = false;
    }
    // G3: ONLY auto-pause if lock was genuinely acquired in the CURRENT play session,
    // was NOT our own programmatic exitPointerLock(), AND >= 250ms elapsed!
    const lostDuringCurrentPlay =
      this.phase === 'playing' &&
      !nowLocked &&
      !wasProgrammaticExit &&
      this.lockedInPlaySessionId === this.playSessionId &&
      elapsedInPlayMs >= 250;

    this.pointerLocked = nowLocked;
    if (nowLocked && this.phase === 'playing') {
      this.exitingPointerLock = false;
      this.lockedInPlaySessionId = this.playSessionId;
      this.pendingRelockRequest = false;
      this.relockRetryIndex = 0;
      this.clearRelockTimer();
      return;
    }

    if (lostDuringCurrentPlay) {
      this.lockedInPlaySessionId = -1;
      this.pendingRelockRequest = false;
      this.relockRetryIndex = 0;
      this.clearRelockTimer();
      this.vcX = 0;
      this.vcY = 0;
      this.pendingActions.pointerLockLostPause = true;
    } else if (!nowLocked && this.phase === 'playing' && (this.pendingRelockRequest || wasProgrammaticExit)) {
      // G3: Stale async unlock finished after chained launchBattle() — schedule bounded re-lock retry!
      this.pendingRelockRequest = false;
      this.scheduleRelockRetry();
    }
  }

  private onPointerLockError(): void {
    if (this.phase !== 'playing' || document.pointerLockElement === this.canvas) return;
    this.exitingPointerLock = false;
    this.scheduleRelockRetry();
  }

  private getActiveGamepad(): Gamepad | null {
    try {
      if (typeof navigator === 'undefined' || typeof navigator.getGamepads !== 'function') {
        return null;
      }
      const list = navigator.getGamepads();
      if (!list) return null;

      if (this.activeGamepadIndex !== null) {
        const preferred = list[this.activeGamepadIndex];
        if (preferred && preferred.connected) {
          return preferred;
        }
      }

      for (let i = 0; i < list.length; i++) {
        const gp = list[i];
        if (gp && gp.connected) {
          this.activeGamepadIndex = gp.index;
          return gp;
        }
      }
    } catch {
      return null;
    }
    return null;
  }

  private formatGamepadName(rawId: string): string {
    if (!rawId) return 'Gamepad';
    const lower = rawId.toLowerCase();
    if (lower.includes('dualsense') || lower.includes('054c')) return 'PlayStation Controller';
    if (lower.includes('dualshock')) return 'DualShock Controller';
    if (lower.includes('xbox') || lower.includes('xinput') || lower.includes('045e')) {
      return 'Xbox Controller';
    }
    if (lower.includes('pro controller') || lower.includes('nintendo')) {
      return 'Nintendo Pro Controller';
    }
    const clean = rawId.replace(/\s*\([^)]*\)/g, '').trim();
    return clean.length > 26 ? `${clean.slice(0, 24)}…` : clean || 'Controller';
  }

  private onGamepadConnected(e: GamepadEvent): void {
    if (e.gamepad) {
      this.activeGamepadIndex = e.gamepad.index;
      this.gamepadConnected = true;
      this.gamepadName = this.formatGamepadName(e.gamepad.id);
      this.prevButtons = [];
    }
  }

  private onGamepadDisconnected(e: GamepadEvent): void {
    if (e.gamepad && this.activeGamepadIndex === e.gamepad.index) {
      this.activeGamepadIndex = null;
      const fallback = this.getActiveGamepad();
      this.gamepadConnected = Boolean(fallback);
      this.gamepadName = fallback ? this.formatGamepadName(fallback.id) : '';
      this.prevButtons = [];
    }
  }

  /** Round 6 P2: Radial deadzone (0.12) + firm 0.60*n + 0.40*n^3 curve (~20-24 deg/s at half-stick!). */
  private shapeRadialStick(rawX: number, rawY: number, deadzone = 0.12): [number, number] {
    const mag = Math.hypot(rawX, rawY);
    if (mag <= deadzone) return [0, 0];
    const clampedMag = Math.min(1, mag);
    const norm = (clampedMag - deadzone) / (1 - deadzone);
    const curved = norm * 0.6 + norm * norm * norm * 0.4;
    const scale = curved / mag;
    return [rawX * scale, rawY * scale];
  }

  private isBtnDown(gp: Gamepad, idx: number, threshold = 0.28): boolean {
    const b = gp.buttons[idx];
    if (!b) return false;
    return Boolean(b.pressed || b.value > threshold);
  }

  /**
   * Per-frame input tick: updates E1 center detent / optional gentle auto-center,
   * Arrow/Q-E keyboard ramp, and W3C Gamepad polling.
   */
  public pollGamepad(dt: number): void {
    if (this.blurIgnoreTimer > 0) {
      this.blurIgnoreTimer = Math.max(0, this.blurIgnoreTimer - dt);
    }

    // 1. Virtual cursor behavior in flight (E1):
    // - Default (autoCenter=false): ZERO decay outside center detent (sustained turns never fade
    //   and moving back to center NEVER turns the opposite direction!)
    // - Center detent: if |vc| < 0.15R and mouse idle > 0.05s, ease vc -> 0 at 4/s
    // - Optional Gentle auto-center: if autoCenter=true and idle > 0.8s, ease at 0.5/s
    if (this.phase === 'playing' && !this.simAimActive) {
      this.mouseIdleTime += dt;
      const R = this.getFlightRingRadius();
      const locked = this.isPointerLocked();

      if (locked) {
        const mag = Math.hypot(this.vcX, this.vcY);
        if (mag > 0 && mag < 0.15 * R && this.mouseIdleTime > 0.05) {
          const detentDecay = Math.exp(-4.0 * dt);
          this.vcX *= detentDecay;
          this.vcY *= detentDecay;
          if (Math.hypot(this.vcX, this.vcY) < 0.4) {
            this.vcX = 0;
            this.vcY = 0;
          }
        } else if (this.autoCenter && mag > 0 && this.mouseIdleTime > 0.8) {
          const gentleDecay = Math.exp(-0.5 * dt);
          this.vcX *= gentleDecay;
          this.vcY *= gentleDecay;
          if (Math.hypot(this.vcX, this.vcY) < 0.4) {
            this.vcX = 0;
            this.vcY = 0;
          }
        }
      } else if (!this.mouseInsideCanvas || this.mouseOverHud || this.blurIgnoreTimer > 0) {
        this.vcX = 0;
        this.vcY = 0;
      }
    }

    // 2. Smooth keyboard flight steering ramp (Arrow keys pitch/yaw, Q/E optional yaw — E4)
    const kbRawX =
      (this.keys.has('ArrowRight') || this.keys.has('KeyE') ? 1 : 0) -
      (this.keys.has('ArrowLeft') || this.keys.has('KeyQ') ? 1 : 0);
    const kbRawY =
      (this.keys.has('ArrowDown') ? 1 : 0) - (this.keys.has('ArrowUp') ? 1 : 0);

    const rampAxis = (cur: number, target: number): number => {
      if (target === 0) {
        const releaseStep = dt / 0.1;
        if (Math.abs(cur) <= releaseStep) return 0;
        return cur - Math.sign(cur) * releaseStep;
      }
      const onsetStep = dt / 0.25;
      const diff = target - cur;
      if (Math.abs(diff) <= onsetStep) return target;
      return cur + Math.sign(diff) * onsetStep;
    };

    this.kbAimX = rampAxis(this.kbAimX, kbRawX);
    this.kbAimY = rampAxis(this.kbAimY, kbRawY);

    // 3. Poll W3C Gamepad safely
    if (this.stickNavCooldown > 0) {
      this.stickNavCooldown = Math.max(0, this.stickNavCooldown - dt);
    }

    const gp = this.getActiveGamepad();
    if (!gp) {
      this.gamepadConnected = false;
      this.gamepadName = '';
      this.gpAimX = 0;
      this.gpAimY = 0;
      this.gpRoll = 0;
      this.gpThrottleNudge = 0;
      this.gpHangarOrbitX = 0;
      this.gpHangarOrbitY = 0;
      this.gpFirePrimary = false;
      this.gpFireSecondary = false;
      this.gpBoost = false;
      this.gpThrottleUp = false;
      this.gpThrottleDown = false;
      return;
    }

    if (!this.gamepadConnected) {
      this.gamepadConnected = true;
      this.gamepadName = this.formatGamepadName(gp.id);
    }

    const rawLX = gp.axes[0] ?? 0;
    const rawLY = gp.axes[1] ?? 0;
    const rawRX = gp.axes[2] ?? 0;
    const rawRY = gp.axes[3] ?? 0;

    const [lx, ly] = this.shapeRadialStick(rawLX, rawLY, 0.12);
    const [rx, ry] = this.shapeRadialStick(rawRX, rawRY, 0.12);
    this.gpHangarOrbitX = rx;
    this.gpHangarOrbitY = ry;

    if (this.gamepadPreset === 'modern') {
      this.gpAimX = rx * this.gamepadSensitivity;
      this.gpAimY = ry * this.gamepadSensitivity;
      this.gpRoll = -lx;
      this.gpThrottleNudge = -ly;
    } else {
      this.gpAimX = lx * this.gamepadSensitivity;
      this.gpAimY = ly * this.gamepadSensitivity;
      this.gpRoll = -rx;
      this.gpThrottleNudge = -ry;
    }
    const gpAimMag = Math.hypot(this.gpAimX, this.gpAimY);
    if (gpAimMag > 1) {
      this.gpAimX /= gpAimMag;
      this.gpAimY /= gpAimMag;
    }

    const curButtons: boolean[] = [];
    let anyPressedNow = false;
    for (let i = 0; i < Math.min(18, gp.buttons.length); i++) {
      const pressed = this.isBtnDown(gp, i);
      curButtons[i] = pressed;
      if (pressed && !this.prevButtons[i]) {
        anyPressedNow = true;
      }
    }
    if (anyPressedNow) {
      this.onUserGesture?.();
    }

    const justPressed = (idx: number): boolean =>
      Boolean(curButtons[idx] && !this.prevButtons[idx]);

    if (justPressed(9)) {
      this.pendingActions.togglePause = true;
    }
    if (justPressed(8)) {
      this.pendingActions.toggleHelp = true;
    }

    if (this.phase === 'playing') {
      if (Math.hypot(this.gpAimX, this.gpAimY) > 0.01) {
        this.usingGamepadAim = true;
        this.vcX = 0;
        this.vcY = 0;
      }

      this.gpFirePrimary = this.isBtnDown(gp, 7, 0.22);
      this.gpFireSecondary = Boolean(curButtons[5]);
      this.gpBoost = this.isBtnDown(gp, 6, 0.22) || Boolean(curButtons[10]);
      this.gpThrottleUp = Boolean(curButtons[12]);
      this.gpThrottleDown = Boolean(curButtons[13]);

      if (justPressed(5)) {
        this.pendingActions.fireSecondaryPressed = true;
      }
      if (justPressed(4) || justPressed(2)) {
        this.pendingActions.cycleTarget = true;
      }
      if (justPressed(14)) {
        this.pendingActions.targetAttacker = true;
      }
      if (justPressed(3)) {
        this.pendingActions.toggleCamera = true;
      }
      if (justPressed(1)) {
        this.pendingActions.menuBack = true;
      }
    } else {
      this.gpFirePrimary = false;
      this.gpFireSecondary = false;
      this.gpBoost = false;
      this.gpThrottleUp = false;
      this.gpThrottleDown = false;

      if (justPressed(0)) {
        this.pendingActions.menuConfirm = true;
        if (this.phase === 'paused' || this.phase === 'victory' || this.phase === 'defeat') {
          this.pendingActions.menuNav = 'confirm';
        }
      }
      if (justPressed(1)) {
        this.pendingActions.menuBack = true;
        if (this.phase === 'paused' || this.phase === 'victory' || this.phase === 'defeat') {
          this.pendingActions.menuNav = 'back';
        }
      }

      if (this.phase === 'paused' || this.phase === 'victory' || this.phase === 'defeat') {
        // P1: Full Gamepad Pause & End-Screen Navigation (D-Pad + Left Stick)
        if (justPressed(12)) {
          this.pendingActions.menuNav = 'up';
        } else if (justPressed(13)) {
          this.pendingActions.menuNav = 'down';
        } else if (justPressed(14)) {
          this.pendingActions.menuNav = 'left';
        } else if (justPressed(15)) {
          this.pendingActions.menuNav = 'right';
        } else if (this.stickNavCooldown <= 0) {
          if (Math.abs(rawLY) > 0.62 && Math.abs(rawLY) >= Math.abs(rawLX)) {
            this.pendingActions.menuNav = rawLY < 0 ? 'up' : 'down';
            this.stickNavCooldown = 0.24;
          } else if (Math.abs(rawLX) > 0.62) {
            this.pendingActions.menuNav = rawLX < 0 ? 'left' : 'right';
            this.stickNavCooldown = 0.22;
          }
        }
      } else if (this.phase === 'hangar') {
        if (Math.abs(rx) > 0.01 || Math.abs(ry) > 0.01) {
          this.hangarDeltaX += rx * 280 * dt;
          this.hangarDeltaY += ry * 190 * dt;
        }
        if (justPressed(4) || justPressed(5)) {
          this.pendingActions.hangarFactionToggle = true;
        }
        if (justPressed(14)) {
          this.pendingActions.hangarShipDelta = -1;
        } else if (justPressed(15)) {
          this.pendingActions.hangarShipDelta = 1;
        } else if (this.stickNavCooldown <= 0 && Math.abs(rawLX) > 0.65) {
          this.pendingActions.hangarShipDelta = rawLX > 0 ? 1 : -1;
          this.stickNavCooldown = 0.28;
        }
      }
    }

    this.prevButtons = curButtons;
  }

  private clampVirtualCursor(): void {
    const R = this.getFlightRingRadius();
    const mag = Math.hypot(this.vcX, this.vcY);
    if (mag > R) {
      const s = R / mag;
      this.vcX *= s;
      this.vcY *= s;
    }
  }

  private onKeyDown(e: KeyboardEvent): void {
    this.onUserGesture?.();

    const code = e.code;
    const isRepeat = e.repeat;

    if (
      this.phase === 'playing' &&
      (code === 'Space' ||
        code === 'Tab' ||
        code === 'ArrowUp' ||
        code === 'ArrowDown' ||
        code === 'ArrowLeft' ||
        code === 'ArrowRight')
    ) {
      e.preventDefault();
    }

    this.keys.add(code);

    if (!isRepeat) {
      if (code === 'KeyC') {
        this.pendingActions.toggleCamera = true;
      } else if (code === 'Tab' || code === 'KeyT') {
        this.pendingActions.cycleTarget = true;
      } else if (code === 'KeyR') {
        this.pendingActions.targetAttacker = true;
      } else if (code === 'Escape') {
        this.pendingActions.togglePause = true;
      } else if (code === 'KeyH') {
        this.pendingActions.toggleHelp = true;
      } else if (code === 'KeyM') {
        this.pendingActions.toggleMute = true;
      } else if (code === 'Space') {
        this.pendingActions.fireSecondaryPressed = true;
      }
    }
  }

  private onKeyUp(e: KeyboardEvent): void {
    this.keys.delete(e.code);
  }

  private onMouseMove(e: MouseEvent): void {
    if (this.draggingHangar && this.phase === 'hangar') {
      this.hangarDeltaX += e.clientX - this.lastDragX;
      this.hangarDeltaY += e.clientY - this.lastDragY;
      this.lastDragX = e.clientX;
      this.lastDragY = e.clientY;
      return;
    }

    if (this.phase !== 'playing' || this.simAimActive || this.blurIgnoreTimer > 0) return;

    this.usingGamepadAim = false;
    this.mouseIdleTime = 0;

    if (this.isPointerLocked()) {
      const gain = 0.9 * this.mouseSensitivity;
      this.vcX += e.movementX * gain;
      this.vcY += e.movementY * gain;
      this.clampVirtualCursor();
      this.mouseInsideCanvas = true;
      this.mouseOverHud = false;
      return;
    }

    // Safe unlocked fallback: zero aim whenever cursor is over any HUD/UI element
    const target = e.target as HTMLElement | null;
    if (target && target !== this.canvas && !this.canvas.contains(target)) {
      this.mouseOverHud = true;
      this.vcX = 0;
      this.vcY = 0;
      return;
    }

    this.mouseOverHud = false;
    this.mouseInsideCanvas = true;
    const rect = this.canvas.getBoundingClientRect();
    if (rect.width > 0 && rect.height > 0) {
      const cx = rect.left + rect.width * 0.5;
      const cy = rect.top + rect.height * 0.5;
      this.vcX = (e.clientX - cx) * this.mouseSensitivity;
      this.vcY = (e.clientY - cy) * this.mouseSensitivity;
      this.clampVirtualCursor();
    }
  }

  private onMouseDown(e: MouseEvent): void {
    this.onUserGesture?.();

    if (this.phase !== 'playing') {
      if (e.button === 0 && this.phase === 'hangar') {
        this.draggingHangar = true;
        this.lastDragX = e.clientX;
        this.lastDragY = e.clientY;
        this.canvas.style.cursor = 'grabbing';
      }
      return;
    }

    if (!this.pointerLocked) {
      this.requestFlightPointerLock();
    }

    if (e.button === 0) {
      this.mousePrimaryDown = true;
    } else if (e.button === 2) {
      this.mouseSecondaryDown = true;
      this.pendingActions.fireSecondaryPressed = true;
    }
  }

  private onMouseUp(e: MouseEvent): void {
    if (e.button === 0) {
      this.mousePrimaryDown = false;
      if (this.draggingHangar) {
        this.draggingHangar = false;
        if (this.phase === 'hangar') {
          this.canvas.style.cursor = 'grab';
        }
      }
    } else if (e.button === 2) {
      this.mouseSecondaryDown = false;
    }
  }

  private onMouseLeave(): void {
    if (!this.isPointerLocked() && !this.simAimActive) {
      this.mouseInsideCanvas = false;
      this.vcX = 0;
      this.vcY = 0;
    }
  }

  private onMouseEnter(): void {
    this.mouseInsideCanvas = true;
  }

  private onWheel(e: WheelEvent): void {
    if (this.phase === 'hangar') {
      this.hangarZoomDelta += Math.sign(e.deltaY) * 1.2;
    }
  }

  private onContextMenu(e: MouseEvent): void {
    if (this.phase === 'playing') {
      e.preventDefault();
    }
  }

  private onBlur(): void {
    this.keys.clear();
    this.mousePrimaryDown = false;
    this.mouseSecondaryDown = false;
    this.draggingHangar = false;
    this.vcX = 0;
    this.vcY = 0;
    this.kbAimX = 0;
    this.kbAimY = 0;
    this.simAimActive = false;
    this.simulatedPointerLock = false;
    this.blurIgnoreTimer = 0.25;
  }

  public consumeHangarOrbit(): { dx: number; dy: number; zoom: number; dragging: boolean } {
    const out = {
      dx: this.hangarDeltaX,
      dy: this.hangarDeltaY,
      zoom: this.hangarZoomDelta,
      dragging:
        this.draggingHangar ||
        Math.abs(this.gpHangarOrbitX) > 0.01 ||
        Math.abs(this.gpHangarOrbitY) > 0.01,
    };
    this.hangarDeltaX = 0;
    this.hangarDeltaY = 0;
    this.hangarZoomDelta = 0;
    return out;
  }

  public consumeActions(): FrameInputActions {
    const out = { ...this.pendingActions };
    this.pendingActions.toggleCamera = false;
    this.pendingActions.cycleTarget = false;
    this.pendingActions.targetAttacker = false;
    this.pendingActions.togglePause = false;
    this.pendingActions.pointerLockLostPause = false;
    this.pendingActions.toggleHelp = false;
    this.pendingActions.toggleMute = false;
    this.pendingActions.fireSecondaryPressed = false;
    this.pendingActions.menuNav = null;
    this.pendingActions.menuConfirm = false;
    this.pendingActions.menuBack = false;
    this.pendingActions.hangarShipDelta = 0;
    this.pendingActions.hangarFactionToggle = false;
    return out;
  }

  public getFlightState(): FlightInputState {
    const R = this.getFlightRingRadius();
    // E1: 10% deadzone inside the circular flight ring
    const dz = 0.1 * R;

    let mouseAimX = 0;
    let mouseAimY = 0;

    if (!this.usingGamepadAim) {
      const mag = Math.hypot(this.vcX, this.vcY);
      if (mag > dz) {
        const t = Math.min(1, (mag - dz) / Math.max(1, R - dz));
        const shaped = Math.pow(t, 1.4);
        mouseAimX = (this.vcX / mag) * shaped;
        mouseAimY = (this.vcY / mag) * shaped;
      }
    }

    let aimX = mouseAimX + this.kbAimX + this.gpAimX;
    let aimY = mouseAimY + this.kbAimY + this.gpAimY;
    const aimLen = Math.hypot(aimX, aimY);
    if (aimLen > 1) {
      aimX /= aimLen;
      aimY /= aimLen;
    }

    const w = Math.max(1, window.innerWidth);
    const h = Math.max(1, window.innerHeight);

    const virtualCursorX = this.usingGamepadAim ? 0.5 : 0.5 + this.vcX / w;
    const virtualCursorY = this.usingGamepadAim ? 0.5 : 0.5 + this.vcY / h;

    const reticleX = this.usingGamepadAim ? 0.5 : 0.5 + (this.vcX * 0.35) / w;
    const reticleY = this.usingGamepadAim ? 0.5 : 0.5 + (this.vcY * 0.35) / h;

    return {
      throttleUp: this.keys.has('KeyW') || this.gpThrottleUp,
      throttleDown: this.keys.has('KeyS') || this.gpThrottleDown,
      analogThrottleNudge: this.gpThrottleNudge,
      rollLeft: this.keys.has('KeyA'),
      rollRight: this.keys.has('KeyD'),
      analogRoll: this.gpRoll,
      boost: this.keys.has('ShiftLeft') || this.keys.has('ShiftRight') || this.gpBoost,
      firePrimary:
        this.mousePrimaryDown ||
        this.keys.has('KeyJ') ||
        this.keys.has('Enter') ||
        this.gpFirePrimary,
      fireSecondary:
        this.mouseSecondaryDown || this.keys.has('Space') || this.gpFireSecondary,
      aimX,
      aimY,
      usingGamepad: this.usingGamepadAim,
      flightRingRadius: R,
      virtualCursorX,
      virtualCursorY,
      reticleX,
      reticleY,
      pointerLocked: this.isPointerLocked(),
    };
  }

  public dispose(): void {
    this.exitPointerLock();
    window.removeEventListener('keydown', this.handleKeyDownBound);
    window.removeEventListener('keyup', this.handleKeyUpBound);
    window.removeEventListener('mousemove', this.handleMouseMoveBound);
    window.removeEventListener('mouseup', this.handleMouseUpBound);
    window.removeEventListener('blur', this.handleBlurBound);
    window.removeEventListener('gamepadconnected', this.handleGamepadConnectedBound);
    window.removeEventListener('gamepaddisconnected', this.handleGamepadDisconnectedBound);
    document.removeEventListener('pointerlockchange', this.handlePointerLockChangeBound);
    document.removeEventListener('pointerlockerror', this.handlePointerLockErrorBound);
    document.documentElement.removeEventListener('mouseleave', this.handleMouseLeaveBound);
    this.canvas.removeEventListener('mouseleave', this.handleMouseLeaveBound);
    this.canvas.removeEventListener('mouseenter', this.handleMouseEnterBound);
    this.canvas.removeEventListener('mousedown', this.handleMouseDownBound);
    this.canvas.removeEventListener('wheel', this.handleWheelBound);
    this.canvas.removeEventListener('contextmenu', this.handleContextMenuBound);
  }
}
