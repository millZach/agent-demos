import * as THREE from 'three';
import { drift, shakeEnvelope, type Path3, type Spline1 } from './curves';

/**
 * Film camera: position and look-at ride C2 splines, with an operator's slow handheld drift and
 * band-limited impact shake layered on as small rotations. Nothing here is random per frame, so
 * sub-frame samples blur the motion instead of jittering it.
 */

export interface Shake {
  /** Scene time of the hit. */
  t0: number;
  /** Peak rotation, radians. */
  amp: number;
  /** Seconds for the shake to die to 1/e. */
  decay: number;
  /** Dominant frequency. */
  hz: number;
}

export type TargetFn = (t: number, out: THREE.Vector3) => THREE.Vector3;

const _target = new THREE.Vector3();
const _up = new THREE.Vector3();
const _fwd = new THREE.Vector3();
const _m = new THREE.Matrix4();
const _q = new THREE.Quaternion();
const _e = new THREE.Euler();

export class CamRig {
  /** Operator drift amplitude in radians, and its frequency. */
  handheld = 0.004;
  handheldHz = 0.45;
  readonly shakes: Shake[] = [];
  seed = 1;

  constructor(
    public pos: Path3,
    public look: Path3 | TargetFn,
    public fov: Spline1 | number = 50,
    public roll: Spline1 | number = 0
  ) {}

  shake(t0: number, amp: number, decay = 0.35, hz = 11): this {
    this.shakes.push({ t0, amp, decay, hz });
    return this;
  }

  apply(camera: THREE.PerspectiveCamera, t: number): void {
    this.pos.pos(t, camera.position);
    if (typeof this.look === 'function') this.look(t, _target);
    else this.look.pos(t, _target);

    _fwd.copy(_target).sub(camera.position);
    if (_fwd.lengthSq() < 1e-8) _fwd.set(0, 0, -1);
    _up.set(0, 1, 0);
    _m.lookAt(camera.position, _target, _up);
    camera.quaternion.setFromRotationMatrix(_m);

    let pitch = this.handheld * drift(t, this.handheldHz, this.seed + 0.1);
    let yaw = this.handheld * drift(t, this.handheldHz * 0.83, this.seed + 7.3);
    let roll = (typeof this.roll === 'number' ? this.roll : this.roll.at(t)) + this.handheld * 0.6 * drift(t, this.handheldHz * 0.61, this.seed + 13.9);
    for (let i = 0; i < this.shakes.length; i++) {
      const s = this.shakes[i];
      const env = shakeEnvelope(t, s.t0, s.decay);
      if (env < 1e-4) continue;
      const a = s.amp * env;
      pitch += a * drift(t - s.t0, s.hz, i * 5.1 + 1.7);
      yaw += a * 0.8 * drift(t - s.t0, s.hz * 0.87, i * 5.1 + 9.2);
      roll += a * 0.5 * drift(t - s.t0, s.hz * 0.71, i * 5.1 + 21.4);
    }
    _e.set(pitch, yaw, roll, 'YXZ');
    camera.quaternion.multiply(_q.setFromEuler(_e));

    const fov = typeof this.fov === 'number' ? this.fov : this.fov.at(t);
    if (camera.fov !== fov) {
      camera.fov = fov;
      camera.updateProjectionMatrix();
    }
    camera.updateMatrixWorld(true);
  }
}

/** Look-at target that follows a path with a little lag, so the subject leads the frame. */
export function follow(path: Path3, lag = 0.08, offset?: THREE.Vector3): TargetFn {
  return (t, out) => {
    path.pos(t - lag, out);
    if (offset) out.add(offset);
    return out;
  };
}
