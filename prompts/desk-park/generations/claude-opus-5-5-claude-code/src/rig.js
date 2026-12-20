// The game camera: low behind the board, off to the side the arm is not on, swinging round after it.
import * as THREE from 'three';

const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));
const ease = (dt, rate) => (dt ? 1 - Math.exp(-dt * rate) : 1);
const VMAX = 0.52; // the board's top speed, metres a second

/**
 * Where the camera sits in the board's own directions: ox to its side, oy up, oz behind (negative). look: height it looks at. fov: lens.
 * The rest is off unless a look asks for it:
 *   ahead, aside: looks this far in front of the board and to its side (metres), which moves the board down or across the picture
 *   turn, follow: how fast it swings round after the board and catches up with it
 *   sway: handheld movement (1 is a steady pair of hands), more with speed
 *   widen: degrees the lens opens at top speed
 *   push: fraction of the distance it creeps in during a grind
 *   bank: radians it leans into a turn at full lock
 *   rise: how much of each jump it goes up with (0 stays down, 1 keeps the board at the same height in the picture)
 *   clear: how far above whatever is under it the camera stays
 *   back: how much further away than ox, oy, oz it stands, the same framing from a distance (1 is right there)
 */
export const CHASE = {
  ox: 0.17, oy: 0.125, oz: -0.28, look: 0.02, fov: 34, fovUpright: 46,
  ahead: 0, aside: 0, turn: 3.2, follow: 12, sway: 0, widen: 0, push: 0, bank: 0, rise: 0, clear: 0.008,
  back: +(new URLSearchParams(location.search).get('back') || 1.3),
};

/** Smooth movement that does not repeat: sines with unrelated periods. */
const drift = (t, a) => Math.sin(t * 1.13 + a) * 0.5 + Math.sin(t * 2.37 + a * 2.3) * 0.32 + Math.sin(t * 5.9 + a * 3.7) * 0.18;

// Ways round the board the camera may go when something tall stands right behind it, radians. It stays behind the board unless that means looking almost straight down.
const ROUND = [0, 22, -22, 45, -45, 68, -68, 90, -90].map((d) => d * Math.PI / 180);

export class ChaseCam {
  constructor(camera, board, skater, cam = {}) {
    this.camera = camera; this.board = board; this.skater = skater;
    this.cam = cam;
    this.pos = new THREE.Vector3();
    this.yaw = 0; this.y = 0; this.camY = this.cam.oy;
    this.tip = 0;
    this.swing = this.swingTo = 0; this.needs = ROUND.map(() => 0); this.turnI = 0;
    this.kick = 0; this.kickV = 0; // a landing pushes the camera down on a spring
    this.time = 0; this.pace = 0; this.creep = 0; this.lean = 0; this.lastYaw = 0; this.hop = 0;
    this.snap();
  }

  /** The look's camera. Setting it fills in whatever the look leaves out; call snap() after it. */
  get cam() { return this._cam; }
  set cam(cam) { this._cam = { ...CHASE, ...cam }; }

  /** Jump straight to the board (after a respawn, or with another look's camera). */
  snap() {
    this.yaw = this.lastYaw = this.skater.heading + Math.PI;
    this.pos.copy(this.board.root.position);
    this.y = this.skater.view;
    this.camY = this.y + this.cam.oy;
    this.kick = this.kickV = this.pace = this.creep = this.lean = this.hop = this.swingTo = 0;
    this.update(0);
  }

  /** A landing: impact 0.3 (a small drop) to 1.6 (off the top of something). */
  bump(impact) { this.kickV -= 0.05 * impact; }

  /** Where the camera stands from this direction, and how high it has to be there for the whole board, nose to tail, to show over whatever is between them. */
  _stand(yaw, ox, oy, oz) {
    const { cam, skater } = this, s = Math.sin(yaw), c = Math.cos(yaw), room = skater.terrain.camBox;
    let cx = this.pos.x + ox * c + oz * s, cz = this.pos.z - ox * s + oz * c;
    if (room) { cx = Math.min(room.xMax, Math.max(room.xMin, cx)); cz = Math.min(room.zMax, Math.max(room.zMin, cz)); } // never back through a wall
    const by = this.y + 0.012, hs = Math.sin(skater.heading), hc = Math.cos(skater.heading); // by: deck level
    let need = this.y + oy;
    for (const along of [-0.04, 0, 0.04]) {
      const bx = this.pos.x - hs * along, bz = this.pos.z - hc * along;
      for (let i = 2; i <= 20; i++) {
        const t = i / 20, h = skater.terrain.height(bx + (cx - bx) * t, bz + (cz - bz) * t);
        if (h > 0) need = Math.max(need, by + (h + cam.clear - by) / t);
      }
    }
    return { cx, cz, need };
  }

  update(dt) {
    const { cam, skater, camera } = this, p = this.board.root.position;
    this.time += dt;
    this.yaw += wrap(skater.heading + Math.PI - this.yaw) * ease(dt, cam.turn);
    this.pos.lerp(p, ease(dt, cam.follow));
    this.y += (skater.view - this.y) * ease(dt, 4); // follows the surface, not each jump
    if (dt) {
      this.kickV += (-this.kick * 420 - this.kickV * 24) * dt; this.kick += this.kickV * dt;
      this.pace += (Math.min(1, Math.abs(skater.speed) / VMAX) - this.pace) * ease(dt, 2.5);
      this.creep += ((skater.rail ? 1 : 0) - this.creep) * ease(dt, skater.rail ? 1.6 : 2.6);
      this.lean += (wrap(this.yaw - this.lastYaw) / dt - this.lean) * ease(dt, 5);
      this.lastYaw = this.yaw;
      this.hop += (Math.max(0, p.y - this.y) - this.hop) * ease(dt, 9);
    }

    const upright = camera.aspect < 1, near = cam.back * (1 - cam.push * this.creep);
    const ox = cam.ox * near, oy = cam.oy * (upright ? 1.3 : 1) * cam.back * (1 - cam.push * this.creep * 0.5), oz = cam.oz * (upright ? 1.4 : 1) * near;
    // one way round is looked at each frame, all of them at a fresh start
    for (let n = dt ? 1 : ROUND.length; n--;) { const i = this.turnI++ % ROUND.length; this.needs[i] = this._stand(this.yaw + ROUND[i], ox, oy, oz).need; }
    let least = 1e9, to = 0;
    ROUND.forEach((a, i) => {
      const cost = Math.max(0, this.needs[i] - this.y - oy * 1.3) * 10 + Math.abs(a) * 0.6 + Math.abs(a - this.swingTo) * 0.25;
      if (cost < least) { least = cost; to = a; }
    });
    this.swingTo = to;
    const turn = (to - this.swing) * ease(dt, 2.6), top = dt ? 1.9 * dt : 9; // never a whip: 110 degrees a second at most
    this.swing += Math.max(-top, Math.min(top, turn));

    const s = Math.sin(this.yaw), c = Math.cos(this.yaw);
    let { cx, cz, need } = this._stand(this.yaw + this.swing, ox, oy, oz);
    need = Math.min(need, this.y + 0.34);
    this.camY += (need - this.camY) * ease(dt, need > this.camY ? 9 : 2.5);
    const up = this.hop * cam.rise;
    camera.position.set(cx, this.camY + this.kick + up * 0.7, cz);

    // (s, c) points the way the board goes, (c, -s) to the side the camera stands on
    // looking down from high up, the same distance ahead would push the board out of the bottom of the picture
    const ahead = cam.ahead * cam.back * Math.min(1, oy * 1.15 / Math.max(0.01, this.camY - this.y));
    const tx = this.pos.x + s * ahead + c * cam.aside, tz = this.pos.z + c * ahead - s * cam.aside;
    let shake = 0;
    if (cam.sway) {
      shake = cam.sway * (0.35 + 0.65 * this.pace);
      const t = this.time;
      camera.position.x += drift(t, 0.4) * 0.0026 * shake;
      camera.position.y += drift(t * 1.2, 2.1) * 0.0020 * shake + Math.sin(t * 31) * 0.00022 * shake * this.pace;
      camera.position.z += drift(t * 0.9, 4.4) * 0.0026 * shake;
    }
    camera.lookAt(tx, this.y + cam.look + this.kick * 0.6 + up, tz);
    if (cam.sway) {
      const t = this.time;
      camera.rotateX(drift(t * 1.1, 7.7) * 0.0075 * shake); camera.rotateY(drift(t, 5.2) * 0.0085 * shake); camera.rotateZ(drift(t * 0.8, 1.3) * 0.011 * shake);
    }
    if (cam.bank) camera.rotateZ(-Math.max(-1, Math.min(1, this.lean / 2)) * cam.bank);
    if (this.tip) camera.rotateZ(this.tip); // leaning with a board that is about to come off its rail (balance.js)
    const fov = (upright ? cam.fovUpright : cam.fov) + cam.widen * this.pace;
    camera.userData.open = cam.widen * this.pace; // for the fisheye, whose angle is its own (post.js)
    if (Math.abs(fov - camera.fov) > 0.01) { camera.fov = fov; camera.updateProjectionMatrix(); }
  }
}
