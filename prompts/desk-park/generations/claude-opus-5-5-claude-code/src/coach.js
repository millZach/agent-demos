// First-time tips, one at a time. Each stays until the player has done it once, then never comes back. ?tips=1 shows them again.
const TOUCH = [
  ['rolled', 'Left thumb: hold to roll, slide to steer'],
  ['ollie', 'Right thumb: tap to ollie'],
  ['flip', 'Swipe the right thumb to flip. Left, right, up and down are four different tricks'],
  ['grind', 'Hold the right thumb near a rail or ledge to hop on and grind'],
  ['balance', 'On a rail, push the ball back to the middle with the left thumb'],
  ['board', 'As you land on a rail, nudge the left thumb sideways for a boardslide'],
  ['manual', 'Keep the right thumb down as you land to roll on two wheels, and link tricks together'],
];
const KEYS = [
  ['rolled', 'W rolls, A and D steer, S backs up'],
  ['ollie', 'Tap Space to ollie'],
  ['flip', 'F, G, V and R are four different flips'],
  ['grind', 'Hold Space near a rail or ledge to hop on and grind'],
  ['balance', 'On a rail, push the ball back to the middle with A and D'],
  ['board', 'As you land on a rail, tap A or D for a boardslide'],
  ['manual', 'Keep Space down as you land to roll on two wheels, and link tricks together'],
];

export class Coach {
  constructor(el, skater, touch, again) {
    this.el = el; this.skater = skater;
    this.tips = touch ? TOUCH : KEYS;
    this.done = new Set(again ? [] : JSON.parse(localStorage.getItem('fb.tips') || '[]'));
    this.wait = 0; this.rolled = 0; this._next();
  }
  _next() {
    this.tip = this.tips.find(([id]) => !this.done.has(id));
    this.el.classList.toggle('gone', !this.tip); this.el.classList.toggle('rail', this.tip?.[0] === 'balance');
    if (this.tip) this.el.textContent = this.tip[1];
  }
  _did(id) {
    if (this.done.has(id)) return;
    this.done.add(id);
    localStorage.setItem('fb.tips', JSON.stringify([...this.done]));
    if (this.tip?.[0] === id) { this.el.classList.add('gone'); this.wait = 1.2; }
  }
  on(e) {
    if (e.type === 'trick') this._did(e.key === 'ollie' ? 'ollie' : 'flip');
    if (e.type === 'grind') { this._did('grind'); if (e.style === 'board') this._did('board'); }
    if (e.type === 'save' || (e.type === 'grindEnd' && e.secs > 1 && !this.skater.slip)) this._did('balance');
    if (e.type === 'manual') this._did('manual');
  }
  update(dt) {
    if (!this.tip) return;
    if (this.wait > 0) { this.wait -= dt; if (this.wait <= 0) this._next(); }
    if (Math.abs(this.skater.speed) > 0.15) { this.rolled += dt; if (this.rolled > 1.2) this._did('rolled'); }
  }
}
