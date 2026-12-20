// Balance on a rail, as the player reads it: a bowl under the board with a ball in it. The lean itself is worked out in skate.js (_balance): -1 is off to the left, 1 off to the right.
const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
const ROLL = 0.05; // radians the camera leans with the board

const BOWL = `<svg viewBox="0 0 180 74"><path d="M14 12Q90 92 166 12" class="edge"/><path d="M14 12Q90 92 166 12" class="dish"/><path d="M14 12Q27 25.5 40 34.4M140 34.4Q153 25.5 166 12" class="lip"/>
  <circle class="mark" r="10"/></svg>`;

export class Balance {
  /** place(point in the world) gives where it shows on screen, 0..1 from the left and the top. */
  constructor(root, skater, place) {
    this.skater = skater; this.place = place; this.lean = 0; this.on = this.near = false;
    this.el = document.createElement('div'); this.el.className = 'balance'; this.el.innerHTML = BOWL; root.append(this.el);
    this.mark = this.el.querySelector('.mark');
  }
  saved() { this.el.classList.remove('saved'); void this.el.offsetWidth; this.el.classList.add('saved'); }

  /** The camera's lean toward the side it is falling to, radians. */
  get roll() { return this.lean * ROLL; }

  update(dt) {
    const R = this.skater.rail, bal = R ? R.bal : 0;
    this.lean += (bal - this.lean) * (1 - Math.exp(-dt * (R ? 14 : 6)));
    const on = !!R && R.t > 0.06;
    if (on !== this.on) { this.on = on; document.body.classList.toggle('railing', on); this.el.classList.toggle('on', on); }
    if (!on) return;
    const near = Math.abs(bal) > 0.62; if (near !== this.near) { this.near = near; this.el.classList.toggle('near', near); }
    const t = (clamp(bal, -1, 1) * 0.94 + 1) / 2, u = 1 - t; // on the curve, then the ball's own radius up off it
    const x = u * u * 14 + 2 * u * t * 90 + t * t * 166, y = u * u * 12 + 2 * u * t * 92 + t * t * 12, dx = 2 * u * 76 + 2 * t * 76, dy = 2 * u * 80 - 2 * t * 80, n = Math.hypot(dx, dy);
    this.mark.setAttribute('transform', `translate(${(x + dy / n * 14).toFixed(1)} ${(y - dx / n * 14).toFixed(1)})`);
    const at = this.place(this.skater.board.root.position);
    this.el.style.left = (clamp(at[0], 0.12, 0.88) * 100).toFixed(2) + '%'; this.el.style.top = (clamp(at[1], 0.2, 0.58) * 100).toFixed(2) + '%';
  }
}
