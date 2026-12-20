// Left thumb moves the board, right thumb does the tricks.
// Keyboard and gamepad feed the same inputs, so every device plays the same game.
//
// Moving: hold to roll, slide left or right to steer, pull down to back up. The camera sits behind the board.
// Tricks: hold the right thumb to crouch, let go to ollie. Swipe left kickflip, right heelflip, down shove-it, up 360 flip.
// Keep the thumb down through a landing to roll on in a manual; let go to pop out of it.
// On a rail the left stick picks the grind: sideways boardslide, up nosegrind, down 5-0, middle 50-50.
// While the thumb is held the board pops by itself at a ledge, a rail or a drop (see skate.js).
const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
const DEAD = 10, RANGE = 58; // pixels of thumb travel: nothing happens inside DEAD, full tilt at DEAD + RANGE
const HOLD_MS = 350; // holding this long gives the highest ollie
const SWIPE = 26; // pixels of travel that count as a swipe; up and down also have to be quick, so that a resting thumb can drift

const KEYS = { f: 'kickflip', g: 'heelflip', v: 'shove', r: 'tre' };

/** One thumb on the glass: where it started, where it is, how fast it is moving (pixels per millisecond). */
class Thumb {
  constructor(el, onMove, onUp, onDown) {
    this.el = el; this.id = null; this.dx = 0; this.dy = 0; this.vx = 0; this.vy = 0; this.t = 0; this.t0 = 0;
    this.base = el.querySelector('.base');
    this.knob = el.querySelector('.knob');
    el.addEventListener('pointerdown', (e) => {
      if (this.id !== null) return;
      this.id = e.pointerId;
      el.setPointerCapture(e.pointerId);
      this.x0 = this.x = e.clientX; this.y0 = this.y = e.clientY; this.t = e.timeStamp; this.t0 = performance.now();
      this.dx = this.dy = this.vx = this.vy = 0;
      this._draw();
      onDown?.(this);
    });
    el.addEventListener('pointermove', (e) => {
      if (e.pointerId !== this.id) return;
      const dt = Math.max(1, e.timeStamp - this.t);
      const k = Math.min(1, dt / 40); // smooth the speed over about 40 ms
      this.vx += ((e.clientX - this.x) / dt - this.vx) * k;
      this.vy += ((e.clientY - this.y) / dt - this.vy) * k;
      this.x = e.clientX; this.y = e.clientY; this.t = e.timeStamp;
      this.dx = this.x - this.x0; this.dy = this.y - this.y0;
      this._draw();
      onMove?.(this);
    });
    const up = (e) => {
      if (e.pointerId !== this.id) return;
      onUp?.(this);
      this.id = null; this.dx = this.dy = this.vx = this.vy = 0;
      this._draw();
    };
    el.addEventListener('pointerup', up);
    el.addEventListener('pointercancel', up);
  }
  get down() { return this.id !== null; }
  _draw() {
    const r = this.el.getBoundingClientRect();
    const show = this.down ? 1 : 0;
    this.base.style.opacity = show; this.knob.style.opacity = show;
    if (!this.down) return;
    this.base.style.transform = `translate(${this.x0 - r.left}px, ${this.y0 - r.top}px)`;
    const len = Math.hypot(this.dx, this.dy), m = Math.min(len, DEAD + RANGE) / (len || 1);
    this.knob.style.transform = `translate(${this.x0 - r.left + this.dx * m}px, ${this.y0 - r.top + this.dy * m}px)`;
  }
}

export class Controls {
  /** root: an empty element covering the screen. skater: the board being driven. */
  constructor(root, skater) {
    this.skater = skater; this.inp = skater.input;
    this.flickUntil = 0; this.flickName = '';
    this.keys = {}; this.spaceAt = 0;
    this.pad = { a: false, aAt: 0 };

    root.innerHTML = `
      <div class="zone left"><span>Move</span><i class="base"></i><i class="knob"></i></div>
      <div class="zone right"><span>Tricks</span><i class="base"></i><i class="knob"></i></div>`;
    this.stick = new Thumb(root.querySelector('.left'));
    // tricks: down is a crouch, up is an ollie, a sideways swipe is a flip there and then
    let flipped = false, tricksAtDown = 0;
    const swipe = (t) => {
      const x = Math.abs(t.dx), y = Math.abs(t.dy);
      if (x > SWIPE && x > y * 0.9) return t.dx < 0 ? 'kickflip' : 'heelflip';
      if (y > SWIPE * 1.25 && y > x && Math.abs(t.vy) > 0.2) return t.dy > 0 ? 'shove' : 'tre';
      return '';
    };
    this.trickThumb = new Thumb(root.querySelector('.right'), (t) => {
      const name = flipped ? '' : swipe(t);
      if (name) { flipped = true; this.trick(name); }
    }, (t) => {
      // lifting the thumb pops, unless the board already popped by itself while it was held
      if (!flipped) this._release(tricksAtDown, performance.now() - t.t0);
      flipped = false;
    }, () => { tricksAtDown = skater.stats.tricks; });
    this._crouch = () => (this.trickThumb.down && !flipped ? clamp((performance.now() - this.trickThumb.t0) / 120, 0, 1) : 0);

    window.addEventListener('keydown', (e) => {
      if (e.repeat) return;
      const k = e.key.toLowerCase();
      this.keys[k] = true;
      if (k === ' ') { this.spaceAt = performance.now(); this.spaceTricks = skater.stats.tricks; e.preventDefault(); }
      if (KEYS[k]) this.trick(KEYS[k]);
    });
    window.addEventListener('keyup', (e) => {
      const k = e.key.toLowerCase();
      this.keys[k] = false;
      if (k === ' ') this._release(this.spaceTricks, performance.now() - this.spaceAt);
    });
    window.addEventListener('blur', () => { this.keys = {}; });
  }

  /** The trick button was let go. Pops, unless the board already popped by itself while it was held; out of a manual it always does. */
  _release(tricksAtDown, ms) {
    const k = this.skater;
    if (!k.air && (k.manual || k.stats.tricks === tricksAtDown)) this.pop(clamp(ms / HOLD_MS, 0.35, 1));
  }
  pop(power) { this.inp.pop = true; this.inp.popPower = power; }
  flick(name) { this.flickName = name; this.flickUntil = performance.now() + 200; }
  /** A flip or a spin (a key of TRICKS): pops if the board is down, and turns it over either way. */
  trick(name) { if (this.skater.canPop) this.pop(name === 'tre' ? 1 : 0.8); this.flick(name); }

  /** Call once a frame, before the board moves. */
  update() {
    const now = performance.now();
    const k = this.keys;
    // the stick as a point inside the unit circle: right and up are positive
    let sx = 0, sy = 0;
    if (this.stick.down) {
      const len = Math.hypot(this.stick.dx, this.stick.dy);
      if (len > DEAD) { const m = clamp((len - DEAD) / RANGE, 0, 1) / len; sx = this.stick.dx * m; sy = -this.stick.dy * m; }
    }
    sx += (k.d || k.arrowright ? 1 : 0) - (k.a || k.arrowleft ? 1 : 0);
    sy += (k.w || k.arrowup ? 1 : 0) - (k.s || k.arrowdown ? 1 : 0);
    let crouch = this._crouch();
    if (k[' ']) crouch = Math.max(crouch, clamp((now - this.spaceAt) / 120, 0, 1));

    // gamepad: left stick moves; A holds and pops; X kickflip, B heelflip, Y shove-it, right bumper 360 flip
    const gp = navigator.getGamepads?.().find((g) => g);
    if (gp) {
      const p = this.pad;
      if (Math.hypot(gp.axes[0], gp.axes[1]) > 0.18) { sx += gp.axes[0]; sy -= gp.axes[1]; }
      const a = !!gp.buttons[0]?.pressed;
      if (a && !p.a) { p.aAt = now; p.tricks = this.skater.stats.tricks; }
      // letting go pops, unless the board already popped by itself while the button was held
      if (!a && p.a) this._release(p.tricks, now - p.aAt);
      if (a) crouch = Math.max(crouch, clamp((now - p.aAt) / 120, 0, 1));
      p.a = a;
      for (const [i, name] of [[2, 'kickflip'], [1, 'heelflip'], [3, 'shove'], [5, 'tre']]) {
        const on = !!gp.buttons[i]?.pressed;
        if (on && !p[i]) this.trick(name);
        p[i] = on;
      }
    }
    const mag = Math.min(1, Math.hypot(sx, sy));

    // any touch rolls, further up is faster, pulled well down backs up; sideways steers
    const held = this.stick.down || mag > 0.05;
    this.inp.throttle = !held ? 0 : sy < -0.55 ? -0.6 : clamp(0.75 + 0.25 * Math.max(0, sy), 0, 1);
    this.inp.steer = clamp(-sx * 1.2, -1, 1);
    this.inp.lean = clamp(sy, -1, 1);
    this.inp.crouch = crouch;
    if (now < this.flickUntil) this.inp.flick = this.flickName;
  }
}
