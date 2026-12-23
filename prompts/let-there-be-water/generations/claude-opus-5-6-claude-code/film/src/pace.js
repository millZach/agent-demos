// Keeps the film fluent on the machine it runs on. It picks an even rhythm that divides the screen's own, and gives up
// sharpness before speed: every frame is traced at `scale` of the full size and gathered up to it.
const LOW = .30, FAIR = .50, HIGH = .80, POST = 1.5, clamp = (x, a, b) => Math.min(b, Math.max(a, x));
export class Pace {
  constructor(app, { fixed = 0 } = {}) { this.app = app; this.fixed = fixed; if (fixed) app.scale = fixed; this.gaps = []; this.gap = 1000 / 60; this.every = 1; this.due = 0; this.load = 12; this.flying = 0; this.done = []; this.calm = 0; }
  /** Call on every refresh of the screen. True when it is time for a new picture. */
  beat(ts) {
    if (this.was) { this.gaps.push(ts - this.was); if (this.gaps.length > 80) this.gaps.shift(); if (this.gaps.length % 16 === 0 || this.due % 64 === 0) { const s = [...this.gaps].sort((a, b) => a - b); this.gap = clamp(s[s.length >> 2], 3.5, 34); } } this.was = ts; this.due++;
    const least = Math.max(1, Math.ceil(12.8 / this.gap - .05)), need = this.gap > 10 ? least : clamp(Math.ceil(this.load / this.gap - .08), least, Math.ceil(33 / this.gap)); if (need >= this.every) { this.every = need; this.calm = 0; } else if (++this.calm > 90) { this.every--; this.calm = 0; }
    if (this.due < this.every || this.flying > 1) return false; this.due = 0; return true;
  }
  /** Call after a picture was handed to the graphics card. */
  sent(ts) { this.flying++; this.app.dev.queue.onSubmittedWorkDone().then(() => this.flying--, () => this.flying--); this.done.push(ts); while (this.done[0] < ts - 1500) this.done.shift(); this.tune(); }
  get fps() { const d = this.done; return d.length > 2 ? (d.length - 1) * 1000 / (d[d.length - 1] - d[0]) : 0; }
  tune() {
    const l = this.app.gpu.last, s = this.app.scale; if (l) { if (l === this.seen) return; this.seen = l; let all = POST; for (const k in l) all += l[k]; this.load += (all - this.load) * (all > this.load ? .3 : .06); if (this.fixed) return;
      const px = Math.max(l.trace ?? 0, .5), fix = all - px, fit = ms => s * Math.sqrt(clamp((ms - fix) / px, .1, 4)); let want = fit(15.4); if (want < FAIR) want = Math.min(FAIR, fit(28)); want = clamp(want, LOW, HIGH); this.aim = (this.aim ?? s) + clamp(want - (this.aim ?? s), -.02, .0025); }
    else { if (this.fixed || this.done.length % 30) return; const f = this.fps, goal = 1000 / Math.max(this.gap * this.every, 12.8); this.aim = clamp((this.aim ?? s) + (f < goal * .82 ? -.04 : f > goal * .96 ? .01 : 0), LOW, .66); }
    if (Math.abs(this.aim - s) > .012) this.app.scale = this.aim;
  }
}
