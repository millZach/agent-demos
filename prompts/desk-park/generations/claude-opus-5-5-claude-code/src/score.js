// Points. Tricks, grinds and manuals made one after another are a combo: their points add up and the sum is multiplied by how many there are.
// A combo stays open in the air, on a rail and in a manual, and for a moment of plain rolling after each trick. Then it is banked.
const TRICK = { ollie: 50, kickflip: 200, heelflip: 200, shove: 150, tre: 450 };
const GRIND = { fifty: 100, five0: 180, nose: 180, board: 220 };
const PER_SEC = { grind: 260, manual: 220 }; // and this much for every second held
const SAVE = 120; // pulling a grind back from the brink
const AGAIN = [1, 0.6, 0.4, 0.25]; // the same thing again in one combo is worth less each time
const OPEN = 1.5; // seconds of rolling before the combo is banked
const BIG_DROP = 0.07; // metres fallen that start to count

export class Score {
  constructor(skater) {
    this.skater = skater;
    this.total = 0;
    this.best = +(localStorage.getItem('fb.best') || 0);
    this.listeners = [];
    this._clear();
  }

  _clear() {
    this.items = []; this.counts = {}; this.left = 0; this.running = null;
    this.skater.manualN = 0;
  }

  /** Points outside any combo, for a goal. */
  award(points) { this.total += points; }

  get open() { return this.items.length > 0; }
  /** Plain ollies add points but do not raise the multiplier once there is anything better in the combo. */
  get shown() { const real = this.items.filter((i) => !i.small); return real.length ? real : this.items; }
  get base() { return Math.round(this.items.reduce((s, i) => s + i.points, 0)); }
  get mult() { return Math.max(1, this.shown.length); }
  get value() { return this.base * this.mult; }

  _tell(what, data) { for (const f of this.listeners) f(what, data); }

  _add(key, name, points, small = false) {
    const n = this.counts[key] = (this.counts[key] || 0) + 1;
    const k = AGAIN[Math.min(n, AGAIN.length) - 1];
    const item = { key, name, points: points * k, k, small };
    this.items.push(item); this.left = OPEN;
    this._tell('add', item);
    return item;
  }

  /** Something the board did (see skate.js). */
  on(e) {
    switch (e.type) {
      case 'trick': this._add(e.key, e.name, TRICK[e.key] + Math.max(0, e.peak - 0.06) * 2000, e.key === 'ollie'); break;
      case 'grind': this.running = { item: this._add('g:' + e.style, e.name, GRIND[e.style]), rate: PER_SEC.grind }; break;
      case 'manual': this.running = { item: this._add('manual', 'Manual', 80), rate: PER_SEC.manual }; break;
      case 'save': if (this.running) { this.running.item.points += SAVE; this._tell('save'); } break;
      case 'grindEnd': case 'manualEnd': this.running = null; break;
      case 'gap': this._add('gap:' + e.name, e.name, e.points); break;
      case 'land': if (e.drop > BIG_DROP && this.open) { this.items[this.items.length - 1].points += (e.drop - BIG_DROP) * 3000; } break;
      case 'bail': case 'fall': if (this.open) { const lost = this.value; this._clear(); this._tell('lost', { value: lost, why: e.type }); } break;
    }
  }

  update(dt) {
    if (!this.open) return;
    const k = this.skater;
    if (this.running) this.running.item.points += this.running.rate * this.running.item.k * dt;
    if (k.air || k.rail || k.manual) { this.left = Math.max(this.left, OPEN * 0.6); return; }
    this.left -= dt * (Math.abs(k.speed) < 0.05 ? 2.5 : 1); // standing still does not keep it open
    if (this.left <= 0) this.close();
  }

  /** Bank the open combo as it stands. */
  close() {
    if (!this.open) return;
    const done ={ value: this.value, base: this.base, mult: this.mult, names: this.shown.map((i) => i.name) };
    done.record = done.value > this.best && done.value >= 500;
    this.total += done.value;
    if (done.value > this.best) { this.best = done.value; localStorage.setItem('fb.best', String(done.value)); }
    this._clear();
    this._tell('bank', done);
  }
}
