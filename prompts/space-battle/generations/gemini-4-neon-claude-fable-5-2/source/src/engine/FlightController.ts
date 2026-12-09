import * as THREE from 'three';
import type { ShipSpec } from '../types';
import type { FlightInputState } from './InputManager';

const FORWARD = new THREE.Vector3(0, 0, -1);
const RIGHT = new THREE.Vector3(1, 0, 0);
const UP = new THREE.Vector3(0, 1, 0);

function smoothstep(edge0: number, edge1: number, x: number): number {
  const t = THREE.MathUtils.clamp((x - edge0) / Math.max(1e-6, edge1 - edge0), 0, 1);
  return t * t * (3 - 2 * t);
}

export interface GamepadAimAssist {
  frictionScale: number;
  trackYawVel: number;
  trackPitchVel: number;
  engaged: boolean;
}

/**
 * Horizon-locked arcade-sim 6DOF Space Battle flight controller with full Loop / Immelmann support:
 * - ZERO corkscrew on horizontal turns (visual bank only, yaw about WORLD UP at normal pitch).
 * - Full loops / Immelmanns (E2): no pitch glass wall! Yaw axis smoothly blends
 *   `lerp(worldUp, localUp, smoothstep(0.80, 0.95, |fwd.y|))` and auto-level suspends while
 *   `|fwd.y| > 0.80` plus `0.40s` after, then rights the ship gracefully!
 * - Asymmetric onset (`6.0/s`) / crisp stop on release (`10.5/s`).
 * - Throttle turn sweet spot (`35-70%` = 1.0, `100%` = 0.85, boosting = 0.70).
 */
export class FlightController {
  public readonly position = new THREE.Vector3();
  public readonly velocity = new THREE.Vector3();
  public readonly quaternion = new THREE.Quaternion();

  public speed = 50;
  public throttle = 0.55;
  public boostEnergy = 1.0;
  public boosting = false;
  public visualBank = 0;

  private pitchVel = 0;
  private yawVel = 0;
  private rollVel = 0;
  private noRollInputTime = 1.0;
  private loopAutoLevelSuspend = 0;
  private boostExhaustedLock = false;
  private wasBoosting = false;

  // Smooth horizon-preserving collision glide deflection (0.25s slerp, zero roll snap)
  private deflectTimeRemaining = 0;
  private readonly deflectTargetQuat = new THREE.Quaternion();

  // Reusable scratch math objects (zero per-frame GC)
  private readonly tmpForward = new THREE.Vector3();
  private readonly tmpRight = new THREE.Vector3();
  private readonly tmpUp = new THREE.Vector3();
  private readonly tmpYawAxis = new THREE.Vector3();
  private readonly tmpQuatPitch = new THREE.Quaternion();
  private readonly tmpQuatYaw = new THREE.Quaternion();
  private readonly tmpQuatRoll = new THREE.Quaternion();
  private readonly tmpToCenter = new THREE.Vector3();
  private readonly tmpLookMat = new THREE.Matrix4();
  private readonly arenaCenter = new THREE.Vector3(0, 35, -350);

  public reset(spawnPos: THREE.Vector3, lookAtPos: THREE.Vector3, spec: ShipSpec): void {
    this.position.copy(spawnPos);
    this.tmpLookMat.lookAt(spawnPos, lookAtPos, UP);
    this.quaternion.setFromRotationMatrix(this.tmpLookMat);

    this.throttle = 0.55;
    this.speed = THREE.MathUtils.lerp(spec.minSpeed, spec.maxSpeed, this.throttle);
    this.tmpForward.copy(FORWARD).applyQuaternion(this.quaternion);
    this.velocity.copy(this.tmpForward).multiplyScalar(this.speed);

    this.boostEnergy = 1.0;
    this.boosting = false;
    this.wasBoosting = false;
    this.boostExhaustedLock = false;
    this.pitchVel = 0;
    this.yawVel = 0;
    this.rollVel = 0;
    this.noRollInputTime = 1.0;
    this.loopAutoLevelSuspend = 0;
    this.visualBank = 0;
    this.deflectTimeRemaining = 0;
  }

  public triggerSmoothDeflection(slideDir: THREE.Vector3): void {
    if (slideDir.lengthSq() < 0.0001) return;
    const targetLook = this.tmpToCenter.copy(this.position).add(slideDir);
    this.tmpLookMat.lookAt(this.position, targetLook, UP);
    this.deflectTargetQuat.setFromRotationMatrix(this.tmpLookMat);
    this.deflectTimeRemaining = 0.25;
  }

  public update(
    dt: number,
    input: FlightInputState,
    spec: ShipSpec,
    invertY = false,
    gamepadAssist?: GamepadAimAssist
  ): { boostStarted: boolean; outOfBoundsWarning: boolean } {
    // 1. Throttle control
    const throttleRate = 0.78;
    const digitalThrottle = (input.throttleUp ? 1 : 0) - (input.throttleDown ? 1 : 0);
    const totalThrottleDelta = digitalThrottle + input.analogThrottleNudge * 0.85;
    if (Math.abs(totalThrottleDelta) > 0.001) {
      this.throttle = THREE.MathUtils.clamp(
        this.throttle + totalThrottleDelta * throttleRate * dt,
        0,
        1
      );
    }

    // 2. Afterburner boost meter
    if (this.boostExhaustedLock && this.boostEnergy >= 0.28) {
      this.boostExhaustedLock = false;
    }

    const wantsBoost = input.boost && !this.boostExhaustedLock && this.boostEnergy > 0.02;
    if (wantsBoost) {
      this.boosting = true;
      this.boostEnergy = Math.max(0, this.boostEnergy - dt * 0.34);
      if (this.boostEnergy <= 0.01) {
        this.boostExhaustedLock = true;
        this.boosting = false;
      }
    } else {
      this.boosting = false;
      this.boostEnergy = Math.min(1, this.boostEnergy + dt * 0.22);
    }

    const boostStarted = this.boosting && !this.wasBoosting;
    this.wasBoosting = this.boosting;

    // 3. Smooth target speed & acceleration
    const targetSpeed = this.boosting
      ? spec.boostSpeed
      : THREE.MathUtils.lerp(spec.minSpeed, spec.maxSpeed, this.throttle);
    const accelRate = this.boosting ? spec.acceleration * 2.0 : spec.acceleration;
    const speedDelta = targetSpeed - this.speed;
    const maxStep = accelRate * dt;
    if (Math.abs(speedDelta) <= maxStep) {
      this.speed = targetSpeed;
    } else {
      this.speed += Math.sign(speedDelta) * maxStep;
    }

    // 4. Throttle turn-rate sweet spot multiplier (E2)
    let turnAgilityScale = 1.0;
    if (this.boosting) {
      turnAgilityScale = 0.7;
    } else if (this.throttle > 0.7) {
      turnAgilityScale = THREE.MathUtils.lerp(1.0, 0.85, (this.throttle - 0.7) / 0.3);
    } else if (this.throttle < 0.35) {
      turnAgilityScale = THREE.MathUtils.lerp(0.92, 1.0, this.throttle / 0.35);
    }

    // 5. Soft arena boundary steering bias (warn 1150u, steer bias 1300u)
    const distFromCenter = this.position.distanceTo(this.arenaCenter);
    const outOfBoundsWarning = distFromCenter > 1150;
    let boundaryYawBias = 0;
    let boundaryPitchBias = 0;

    if (distFromCenter > 1300) {
      const strength = THREE.MathUtils.clamp((distFromCenter - 1300) / 450, 0, 1);
      this.tmpToCenter.copy(this.arenaCenter).sub(this.position).normalize();
      this.getRight(this.tmpRight);
      this.getUp(this.tmpUp);
      boundaryYawBias = -this.tmpToCenter.dot(this.tmpRight) * spec.yawRate * 0.85 * strength;
      boundaryPitchBias = this.tmpToCenter.dot(this.tmpUp) * spec.pitchRate * 0.65 * strength;
    }

    // 6. Horizon-locked pitch/yaw with unrestricted vertical Loops & Immelmanns (E2)
    const effectiveAimY = invertY ? -input.aimY : input.aimY;
    const digitalRoll = (input.rollLeft ? 1 : 0) - (input.rollRight ? 1 : 0);
    const manualRollInput = THREE.MathUtils.clamp(digitalRoll + input.analogRoll, -1, 1);

    const friction = input.usingGamepad && gamepadAssist ? gamepadAssist.frictionScale : 1.0;
    const trackYaw = input.usingGamepad && gamepadAssist ? gamepadAssist.trackYawVel : 0;
    const trackPitch = input.usingGamepad && gamepadAssist ? gamepadAssist.trackPitchVel : 0;

    const targetPitch =
      -effectiveAimY * spec.pitchRate * turnAgilityScale * friction +
      trackPitch +
      boundaryPitchBias;
    const targetYaw =
      -input.aimX * spec.yawRate * turnAgilityScale * friction +
      trackYaw +
      boundaryYawBias;

    const dampAsymmetric = (cur: number, target: number): number => {
      const rate = Math.abs(target) > Math.abs(cur) + 0.001 ? 6.0 : 10.5;
      return THREE.MathUtils.lerp(cur, target, 1 - Math.exp(-rate * dt));
    };

    this.pitchVel = dampAsymmetric(this.pitchVel, targetPitch);
    this.yawVel = dampAsymmetric(this.yawVel, targetYaw);

    this.getForward(this.tmpForward);
    this.getUp(this.tmpUp);

    // E2: Suspend auto-level while |fwd.y| > 0.80 and for 0.40s after exiting vertical climb/dive
    const absFwdY = Math.abs(this.tmpForward.y);
    if (absFwdY > 0.8) {
      this.loopAutoLevelSuspend = 0.4;
    } else if (this.loopAutoLevelSuspend > 0) {
      this.loopAutoLevelSuspend = Math.max(0, this.loopAutoLevelSuspend - dt);
    }

    // Manual roll vs natural Immelmann auto-level
    if (Math.abs(manualRollInput) > 0.01) {
      this.noRollInputTime = 0;
      const targetRoll = manualRollInput * spec.rollRate;
      this.rollVel = dampAsymmetric(this.rollVel, targetRoll);
    } else {
      this.noRollInputTime += dt;
      if (
        this.noRollInputTime >= 0.35 &&
        this.loopAutoLevelSuspend <= 0 &&
        absFwdY <= 0.8
      ) {
        this.getRight(this.tmpRight);
        const phi = Math.atan2(-this.tmpRight.y, this.tmpUp.y);
        const autoLevelTarget = THREE.MathUtils.clamp(
          2.6 * phi,
          -spec.rollRate * 1.1,
          spec.rollRate * 1.1
        );
        this.rollVel += (autoLevelTarget - this.rollVel) * (1 - Math.exp(-8.0 * dt));
      } else {
        this.rollVel = THREE.MathUtils.lerp(this.rollVel, 0, 1 - Math.exp(-10.5 * dt));
      }
    }

    // E2: Smoothly blend yaw axis from WORLD_UP -> shipUp during vertical loops or inverted flight
    const loopBlend = smoothstep(0.8, 0.95, absFwdY);
    const invBlend = smoothstep(0.15, -0.25, this.tmpUp.y);
    const upWeight = Math.max(loopBlend, invBlend);
    this.tmpYawAxis.copy(UP).lerp(this.tmpUp, upWeight);
    if (this.tmpYawAxis.lengthSq() < 0.002) {
      this.tmpYawAxis.copy(this.tmpUp);
    } else {
      this.tmpYawAxis.normalize();
    }

    this.tmpQuatYaw.setFromAxisAngle(this.tmpYawAxis, this.yawVel * dt);
    this.tmpQuatPitch.setFromAxisAngle(RIGHT, this.pitchVel * dt);
    this.tmpQuatRoll.setFromAxisAngle(FORWARD, -this.rollVel * dt);

    this.quaternion.premultiply(this.tmpQuatYaw);
    this.quaternion.multiply(this.tmpQuatPitch);
    this.quaternion.multiply(this.tmpQuatRoll);
    this.quaternion.normalize();

    if (this.deflectTimeRemaining > 0) {
      const step = Math.min(1, (dt / Math.max(0.05, this.deflectTimeRemaining)) * 0.65);
      this.quaternion.slerp(this.deflectTargetQuat, step);
      this.quaternion.normalize();
      this.deflectTimeRemaining = Math.max(0, this.deflectTimeRemaining - dt);
    }

    const desiredVisualBank = THREE.MathUtils.clamp(-input.aimX * 0.5, -0.55, 0.55);
    this.visualBank = THREE.MathUtils.lerp(
      this.visualBank,
      desiredVisualBank,
      1 - Math.exp(-7.0 * dt)
    );

    // 7. Advance position along forward (-Z) vector
    this.tmpForward.copy(FORWARD).applyQuaternion(this.quaternion).normalize();
    this.velocity.copy(this.tmpForward).multiplyScalar(this.speed);
    this.position.addScaledVector(this.velocity, dt);

    return { boostStarted, outOfBoundsWarning };
  }

  public getForward(out: THREE.Vector3): THREE.Vector3 {
    return out.copy(FORWARD).applyQuaternion(this.quaternion).normalize();
  }

  public getUp(out: THREE.Vector3): THREE.Vector3 {
    return out.copy(UP).applyQuaternion(this.quaternion).normalize();
  }

  public getRight(out: THREE.Vector3): THREE.Vector3 {
    return out.copy(RIGHT).applyQuaternion(this.quaternion).normalize();
  }

  /**
   * Returns readable Euler angles in degrees for telemetry/QA (`headingDeg`, `pitchDeg`, `rollDeg`).
   * Unwraps `pitchDeg` smoothly past 90° when inverted during a vertical loop (`90° -> 180°`).
   */
  public getTelemetryAngles(): { headingDeg: number; pitchDeg: number; rollDeg: number } {
    this.getForward(this.tmpForward);
    this.getRight(this.tmpRight);
    this.getUp(this.tmpUp);

    const headingRad = Math.atan2(-this.tmpForward.x, -this.tmpForward.z);
    const asinPitchDeg = THREE.MathUtils.radToDeg(
      Math.asin(THREE.MathUtils.clamp(this.tmpForward.y, -1, 1))
    );
    const pitchDeg =
      this.tmpUp.y >= 0
        ? asinPitchDeg
        : asinPitchDeg >= 0
          ? 180 - asinPitchDeg
          : -180 - asinPitchDeg;
    const rollRad = Math.atan2(-this.tmpRight.y, this.tmpUp.y);

    return {
      headingDeg: THREE.MathUtils.radToDeg(headingRad),
      pitchDeg,
      rollDeg: THREE.MathUtils.radToDeg(rollRad),
    };
  }
}
