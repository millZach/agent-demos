// Demo motions for the look test (?look=1): rest, roll, ollie, kickflip. The playable board is skate.js.
// Each one moves the board and says where the fingertips are; the hand itself is never keyframed,
// it is solved from the fingertips every frame.
import * as THREE from 'three';

const DEG = Math.PI / 180;
const clamp01 = (x) => Math.min(1, Math.max(0, x));
const smooth = (x) => { x = clamp01(x); return x * x * (3 - 2 * x); };
const lerp = (a, b, t) => a + (b - a) * t;

/** Value of a keyframed track at time t. keys: [[time, value, ease?], ...]; ease 'in' | 'out' | 'lin' | default smooth. */
function track(t, keys) {
  if (t <= keys[0][0]) return keys[0][1];
  for (let i = 1; i < keys.length; i++) {
    if (t <= keys[i][0]) {
      const [t0, v0] = keys[i - 1];
      const [t1, v1, ease] = keys[i];
      let k = (t - t0) / (t1 - t0);
      if (ease === 'in') k = k * k;
      else if (ease === 'out') k = 1 - (1 - k) * (1 - k);
      else if (ease !== 'lin') k = smooth(k);
      return lerp(v0, v1, k);
    }
  }
  return keys[keys.length - 1][1];
}

const GRAVITY = 7.5; // a touch floatier than real life so the air time can be read
const POP = 0.16; // seconds from the start of a trick to the moment the tail snaps down

export class Motion {
  constructor(board, rider) {
    this.board = board;
    this.rider = rider;
    this.mode = 'rest';
    this.t = 0;
    this.x = 0; // travel along the board's own heading (metres)
    this.speed = 0;
    this.heading = Math.PI / 2; // nose points to -X in the world: the board runs right to left
    this.home = { index: rider.contact.index.clone(), middle: rider.contact.middle.clone() };
    this.rate = 1; // playback speed, for slow motion
    this.trickT = -1; // time inside the current trick, -1 when not doing one
    this.pose = { height: 0, pitch: 0, roll: 0, yaw: 0 };
    this._apply();
  }

  play(mode) {
    this.mode = mode;
    this.t = 0;
    this.trickT = -1;
  }

  /** Place the board from this.pose, keeping wheels and tail out of the desk. */
  _apply() {
    const { board } = this;
    const b = board.info;
    const p = this.pose;
    const r = board.root;
    const dir = new THREE.Vector3(-Math.sin(this.heading), 0, -Math.cos(this.heading));
    const axleZ = b.axles.truck_f[1]; // distance of each axle from the middle
    const s = Math.sin(p.pitch), c = Math.cos(p.pitch);
    const flat = Math.abs(Math.cos(p.roll)) > 0.9 ? 1 : 0; // wheels only matter when they face the desk
    // lowest point of the back wheels, the front wheels and the two tips, measured from the board's origin
    const wheelDrop = axleZ * Math.abs(s) + b.wheelRadius * (1 - c);
    const tipDrop = (b.length / 2) * Math.abs(s) - (b.deckBottom + b.noseTipRise) * c;
    const edgeDrop = Math.abs(Math.sin(p.roll)) * (b.width / 2) - b.deckBottom * Math.abs(Math.cos(p.roll)) + 0.002;
    const floor = Math.max(flat * wheelDrop, tipDrop, flat ? -1 : edgeDrop, 0);
    const y = Math.max(p.height, floor);
    this.grounded = p.height <= floor + 1e-5;
    r.position.copy(dir).multiplyScalar(this.x);
    r.position.y = y;
    r.rotation.set(p.pitch, this.heading + p.yaw, p.roll, 'YXZ');
    r.updateMatrixWorld(true);
    // the same frame without the flip, for fingers hovering over a spinning board
    this.rider.hoverMatrix.compose(
      r.position,
      new THREE.Quaternion().setFromEuler(new THREE.Euler(p.pitch * 0.5, this.heading + p.yaw, 0, 'YXZ')),
      new THREE.Vector3(1, 1, 1),
    );
  }

  /** One trick on a timeline. k = seconds since it began; the tail snaps at k = POP. flip: 0, +1 kickflip, -1 heelflip. Returns the landing time. */
  _trick(k, vy, flip, flipAt) {
    const { rider, home, pose } = this;
    const c = rider.contact, lift = rider.lift, follow = rider.follow;
    const air = (2 * vy) / GRAVITY;
    const land = POP + air;
    const a = k - POP; // time in the air
    // crouch, snap the tail, level out, land
    rider.crouch = track(k, [[-0.25, 0], [0.02, 0.006], [POP, 0.002, 'in'], [POP + 0.08, -0.003], [land, 0.0], [land + 0.07, 0.007, 'out'], [land + 0.4, 0]]);
    pose.pitch = track(k, [[0.06, 0], [POP, 33 * DEG, 'in'], [POP + air * 0.30, 22 * DEG, 'out'], [POP + air * 0.62, -3 * DEG], [land, -5 * DEG], [land + 0.06, 0, 'out']]);
    if (a > 0 && a < air) pose.height = vy * a - 0.5 * GRAVITY * a * a;
    // back finger: stamps the tail, lets go, then rides the tail up as the board levels
    rider.tilt.middle = track(k, [[0, 68], [POP, 82, 'in'], [POP + 0.1, 60], [land, 68]]);
    lift.middle = track(k, [[POP, 0], [POP + air * 0.22, 0.007, 'out'], [POP + air * 0.6, 0.001], [land, 0]]);
    // front finger: drags up the grip toward the nose
    const slide = track(k, [[POP - 0.03, 0], [POP + air * 0.5, 1, 'out'], [land + 0.12, 1], [land + 0.42, 0]]);
    c.index.z = lerp(home.index.z, -0.030, slide);
    rider.tilt.index = track(k, [[0, 55], [POP + air * 0.3, 38], [land, 50], [land + 0.3, 55]]);
    lift.index = track(k, [[POP - 0.02, 0], [POP + air * 0.15, 0.0025, 'out'], [POP + air * 0.5, 0.0], [land, 0]]);

    if (flip) {
      // the front finger leaves off one edge of the nose and the board spins once under the hand
      const spinStart = Math.max(POP + air * 0.14, flipAt);
      const spinEnd = POP + air * (flipAt > POP + air * 0.2 ? 0.88 : 0.72); // a late flick spins faster and is caught later
      const sp = clamp01((k - spinStart) / (spinEnd - spinStart));
      pose.roll = -flip * 2 * Math.PI * (sp * sp * (3 - 2 * sp) * 0.35 + sp * 0.65);
      if (sp >= 1) pose.roll = 0;
      const off = track(k, [[spinStart - 0.02, 0], [spinStart + 0.01, 1, 'in'], [spinEnd - 0.02, 1], [spinEnd + 0.035, 0]]);
      follow.index = follow.middle = 1 - off;
      c.index.x = lerp(home.index.x, 0.011 * flip, track(k, [[spinStart - 0.02, 0], [spinStart + 0.02, 1, 'in'], [spinEnd, 1], [land + 0.3, 0]]));
      lift.index = Math.max(lift.index, 0.02 * off);
      lift.middle = Math.max(lift.middle, 0.021 * off);
      rider.tilt.index = lerp(rider.tilt.index, 30, off);
    }
    if (k > land && this._air) rider.landed = 1; // a little shock through the hand
    this._air = a > 0 && a < air;
    return land;
  }

  update(dtReal) {
    const dt = dtReal * this.rate;
    this.t += dt;
    const t = this.t;
    const { rider, home, pose } = this;
    const c = rider.contact, lift = rider.lift, follow = rider.follow;
    c.index.copy(home.index);
    c.middle.copy(home.middle);
    lift.index = lift.middle = 0;
    follow.index = follow.middle = 1;
    rider.crouch = 0;
    rider.tilt.index = 55;
    rider.tilt.middle = 68;
    pose.height = pose.pitch = pose.roll = pose.yaw = 0;
    let targetSpeed = 0;

    if (this.mode === 'rest') {
      const target = Math.sin(t * 0.8) * 0.004 + Math.sin(t * 0.31) * 0.003;
      targetSpeed = (target - this.x) * 3;
      this.speed = targetSpeed;
    } else if (this.mode === 'roll') {
      // push forward, coast, pull back, with a little lean as it changes direction
      const target = -0.02 + 0.1 * Math.sin(t * 1.15);
      targetSpeed = (target - this.x) * 5;
      this.speed = lerp(this.speed, targetSpeed, 1 - Math.exp(-dt * 10));
      pose.roll = -this.speed * 0.25;
    } else {
      // tricks repeat: roll in, trick, roll out, drift back
      const period = 3.2;
      const lt = t % period;
      const start = 0.9;
      const k = lt - start; // time since the trick began
      this.trickT = k;
      const flip = this.mode === 'kickflip';
      const vy = flip ? 0.86 : 0.72;
      const land = POP + (2 * vy) / GRAVITY;
      // cruise forward, then ease back to the start so it can loop in place
      if (lt < start + land + 0.5) targetSpeed = 0.2;
      else targetSpeed = (-0.06 - this.x) * 2.2;
      this.speed = lerp(this.speed, targetSpeed, 1 - Math.exp(-dt * 6));
      if (k > -0.25 && k < land + 0.45) this._trick(k, vy, flip ? 1 : 0, 0);
    }
    const dx = this.speed * dt;
    this.x += dx;
    this._apply();
    if (this.grounded || this.mode === 'rest' || this.mode === 'roll') this.board.roll(dx);
    else this.board.roll(dx * 0.4); // wheels keep spinning in the air, slowing down
  }
}
