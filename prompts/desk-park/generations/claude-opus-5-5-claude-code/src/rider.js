// The rider: decides where the two fingertips sit on the deck and where the hand floats above them.
// The fingertips are pinned to the board; knuckles, wrist and forearm follow with a little lag.
import * as THREE from 'three';

const DEG = Math.PI / 180;
const _tv = new THREE.Vector3();

/** Critically damped spring toward a moving target. Damps the speed relative to the target, so a steady glide has no lag. */
function springV3(pos, vel, target, targetVel, stiffness, dt) {
  const damping = 2 * Math.sqrt(stiffness);
  const ax = (target.x - pos.x) * stiffness - (vel.x - targetVel.x) * damping;
  const ay = (target.y - pos.y) * stiffness - (vel.y - targetVel.y) * damping;
  const az = (target.z - pos.z) * stiffness - (vel.z - targetVel.z) * damping;
  vel.x += ax * dt; vel.y += ay * dt; vel.z += az * dt;
  pos.x += vel.x * dt; pos.y += vel.y * dt; pos.z += vel.z * dt;
}

// smooth, non-repeating wobble: a few sines with unrelated periods
function wobble(t, seed) {
  return (
    Math.sin(t * 0.71 + seed * 1.3) * 0.5 +
    Math.sin(t * 1.93 + seed * 2.1) * 0.3 +
    Math.sin(t * 4.37 + seed * 0.7) * 0.2
  );
}

export class Rider {
  constructor(hand, board) {
    this.hand = hand;
    this.board = board;
    // where the pads sit, board space (x across, z along; nose is -z)
    this.contact = {
      index: new THREE.Vector3(0.0015, 0, -0.006),
      middle: new THREE.Vector3(-0.001, 0, 0.0385),
    };
    this.tilt = { index: 55, middle: 68 }; // preferred angle of the last finger segment to the deck
    this.lift = { index: 0, middle: 0 }; // metres a fingertip is raised off the deck
    this.follow = { index: 1, middle: 1 }; // 1 = stuck to the deck, 0 = hovering over it while it flips
    this.hoverMatrix = new THREE.Matrix4(); // the board's place without its flip, set by the motion
    this.yaw = null; // which way the hand takes the board to point; null: wherever it really points. A board spinning under the hand does not turn the hand.
    this.crouch = 0; // metres the hand sinks toward the board (before a pop, on landing)
    this.sway = 0; // how far the board leans on a rail, -1 to 1 (its right): the hand hauls the other way and the free fingers open out
    this.landed = 0; // set to 1 for one frame when the board touches down
    this.stance = {
      yaw: -106, // hand direction relative to the nose, degrees (negative = fingers point across to the far side)
      pitch: 11, // fingers angled down
      roll: 7, // thumb side a little higher
      back: 0.064, // knuckles sit this far behind the fingertips
      height: 0.063, // and this far above the deck
      elbowYaw: 14, elbowRise: 26,
    };
    this.wristPos = new THREE.Vector3();
    this.wristVel = new THREE.Vector3();
    this.targetVel = new THREE.Vector3();
    this.lastTarget = new THREE.Vector3();
    this.quat = new THREE.Quaternion();
    this.ready = false;
    this.time = 0;
    this._t = { index: { point: new THREE.Vector3(), normal: new THREE.Vector3(), tilt: 55 }, middle: { point: new THREE.Vector3(), normal: new THREE.Vector3(), tilt: 68 } };
    // midpoint of the two knuckles in hand space, used as the handle the hand is carried by
    const r = hand.rest;
    this.anchor = new THREE.Vector3().addVectors(r.index1.armP, r.middle1.armP).multiplyScalar(0.5);
  }

  update(dt) {
    this.time += dt;
    const t = this.time;
    const { hand, board, stance } = this;
    board.root.updateMatrixWorld(true);

    // fingertip targets: on the deck, or hovering over it while it flips
    const hp = new THREE.Vector3(), hn = new THREE.Vector3();
    for (const name of ['index', 'middle']) {
      const c = this.contact[name];
      const tg = this._t[name];
      board.deckPoint(c.x, c.z, tg.point, tg.normal);
      tg.point.addScaledVector(tg.normal, this.lift[name] * this.follow[name]);
      const f = this.follow[name];
      if (f < 1) {
        hp.set(c.x, board.topHeight(c.x, c.z) + this.lift[name], c.z).applyMatrix4(this.hoverMatrix);
        hn.set(0, 1, 0).transformDirection(this.hoverMatrix);
        tg.point.lerp(hp, 1 - f);
        tg.normal.lerp(hn, 1 - f).normalize();
      }
      tg.tilt = this.tilt[name];
      hand.targets[name] = tg;
    }

    // hand orientation: yaw with the board, pitched down onto the fingertips
    const boardYaw = this.yaw ?? new THREE.Euler().setFromQuaternion(board.root.getWorldQuaternion(new THREE.Quaternion()), 'YXZ').y;
    const breathe = wobble(t * 0.6, 1.0);
    const e = new THREE.Euler(
      -(stance.pitch + breathe * 0.8 + this.sway * 9) * DEG,
      boardYaw + stance.yaw * DEG + wobble(t * 0.5, 4.0) * 0.6 * DEG,
      (stance.roll + wobble(t * 0.45, 7.0) * 0.8) * DEG,
      'YXZ',
    );
    const targetQ = new THREE.Quaternion().setFromEuler(e);

    // carry point: above and behind the midpoint of the two pads
    const mid = new THREE.Vector3().addVectors(this._t.index.point, this._t.middle.point).multiplyScalar(0.5);
    const fwdFlat = new THREE.Vector3(0, 0, -1).applyQuaternion(targetQ).setY(0).normalize();
    const carry = mid.clone().addScaledVector(fwdFlat, -stance.back - this.sway * 0.011);
    carry.y += stance.height - this.crouch + breathe * 0.0006;
    const wristTarget = carry.sub(this.anchor.clone().applyQuaternion(targetQ));

    if (!this.ready) {
      this.wristPos.copy(wristTarget);
      this.targetVel.set(0, 0, 0);
      this.quat.copy(targetQ);
      this.ready = true;
    } else {
      if (this.landed) { this.wristVel.y -= 0.3 * this.landed; this.landed = 0; } // the landing runs up into the hand
      // how fast the target itself is moving, smoothed so a pop does not kick the hand
      if (dt > 0) {
        _tv.subVectors(wristTarget, this.lastTarget).divideScalar(dt);
        this.targetVel.lerp(_tv, 1 - Math.exp(-dt * 30));
      }
      springV3(this.wristPos, this.wristVel, wristTarget, this.targetVel, 1500, dt);
      this.quat.slerp(targetQ, 1 - Math.exp(-dt * 18));
    }

    this.lastTarget.copy(wristTarget);
    hand.wrist.copy(this.wristPos);
    hand.handQuat.copy(this.quat);
    // elbow: back along the hand, a little outward and up
    const back = new THREE.Vector3(0, 0, 1).applyQuaternion(this.quat).setY(0).normalize();
    back.applyAxisAngle(new THREE.Vector3(0, 1, 0), -stance.elbowYaw * DEG);
    hand.elbow.copy(this.wristPos).addScaledVector(back, 0.3 * Math.cos(stance.elbowRise * DEG));
    hand.elbow.y += 0.3 * Math.sin(stance.elbowRise * DEG);

    // the fingers that are not on the board never sit perfectly still
    const open = Math.min(1, Math.abs(this.sway)) ** 1.3; // arms out, like anyone on a wall
    hand.curl.ring = 0.72 + wobble(t, 11) * 0.02 - 0.42 * open + Math.sin(t * 17) * 0.03 * open;
    hand.curl.pinky = 0.78 + wobble(t, 17) * 0.025 - 0.6 * open + Math.sin(t * 19 + 1) * 0.04 * open;
    hand.curl.thumb = 0.2 + wobble(t, 23) * 0.03 - 0.15 * open;
    hand.update();
  }
}
