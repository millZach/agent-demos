// Everything heard: the wheels on wood or plywood, pops, landings and grinds. Recorded-style effects only, nothing synthesised.
const BASE = './assets/sfx/';
const TOP_SPEED = 0.45; // metres a second, where the rolling sound is fullest
const clamp01 = (x) => Math.min(1, Math.max(0, x));

/** Every effect, wired to one audio graph: the live one below, or the one a clip is mixed on (clip.js). `at` is when, on that graph's clock; left out, it is now. */
export class Kit {
  /** set: { info, bufs } from loadSounds(). */
  constructor(ctx, out, set) {
    this.ctx = ctx; this.out = out; this.bufs = set.bufs; this.loops = {};
    this.last = {}; // which take of each sound played last, so the same one never plays twice running
    for (const [name, s] of Object.entries(set.info)) {
      if (!s.loop) continue;
      const src = ctx.createBufferSource(), gain = ctx.createGain(), tone = ctx.createBiquadFilter();
      src.buffer = set.bufs[name][0]; src.loop = true; [src.loopStart, src.loopEnd] = s.loop;
      gain.gain.value = 0; tone.type = 'lowpass'; tone.frequency.value = 6000;
      src.connect(tone).connect(gain).connect(out);
      src.start(0, s.loop[0]);
      this.loops[name] = { src, gain, tone };
    }
  }

  hit(name, gain = 1, rate = 1, at = this.ctx.currentTime) {
    const takes = this.bufs[name];
    if (!takes) return;
    let i = Math.floor(Math.random() * takes.length);
    if (takes.length > 1 && i === this.last[name]) i = (i + 1) % takes.length;
    this.last[name] = i;
    const src = this.ctx.createBufferSource(), g = this.ctx.createGain();
    src.buffer = takes[i]; src.playbackRate.value = rate * (0.95 + Math.random() * 0.1);
    g.gain.value = gain;
    src.connect(g).connect(this.out); src.start(at);
  }

  _loop(name, gain, rate, tone, at, settle = 0.03) {
    const l = this.loops[name];
    l.gain.gain.setTargetAtTime(gain, at, settle);
    if (gain > 0.001) { l.src.playbackRate.setTargetAtTime(rate, at, 0.05); l.tone.frequency.setTargetAtTime(tone, at, 0.05); }
  }

  /** Something the board did (see skate.js). slow: 1, or less in slow motion, where everything sounds lower. */
  on(e, slow = 1, at) {
    const ply = e.y > 0.0008, low = 0.65 + 0.35 * slow, hit = (name, gain, rate = 1) => this.hit(name, gain, rate * low, at);
    switch (e.type) {
      case 'pop': hit('pop', 0.55 + 0.35 * e.power, ply ? 0.92 : 1); if (e.flip) hit('wheels', 0.12); break;
      case 'land': hit(ply ? 'land_ply' : 'land', 0.25 + 0.4 * e.impact, e.grind ? 1.25 : 1); break;
      case 'trick': if (e.key !== 'ollie') hit('catch', 0.4); break;
      case 'grind': hit('grind_on', e.kind === 'ledge' ? 0.22 : 0.4, e.kind === 'ledge' ? 0.8 : 1); break;
      case 'knock': hit('land', 0.2 + 0.25 * e.impact, 1.2); break;
      case 'bail': case 'fall': hit('bail', 0.7); break;
    }
  }

  /** How fast the board (skate.js) rolls and on what. */
  roll(k, slow = 1, at = this.ctx.currentTime) {
    const v = clamp01(Math.abs(k.speed) / TOP_SPEED), style = k.rail?.style, low = 0.5 + 0.5 * slow;
    const rolling = k.air || k.rail || k.fallT > 0 ? 0 : Math.pow(v, 1.3) * (k.manual ? 0.6 : 1), ply = k.pos.y > 0.0008;
    const rate = (0.75 + 0.5 * v) * low, tone = (1200 + 6500 * v) * low;
    this._loop('roll_wood', ply ? 0 : rolling * 0.9, rate, tone, at);
    this._loop('roll_ply', ply ? rolling * 0.8 : 0, rate, tone, at);
    const tip = k.rail ? Math.min(1, Math.abs(k.rail.bal)) ** 2 : 0; // it screeches as it tips
    const grind = k.rail ? (0.5 + 0.4 * v) * (1 + 0.35 * tip) : 0, stone = k.rail?.r.kind === 'ledge', slide = style === 'board';
    const turn = (0.85 + 0.35 * v + 0.3 * tip) * low;
    this._loop('grind_metal', grind && !slide && !stone ? grind : 0, turn, 9000 * low, at, 0.02);
    this._loop('grind_concrete', grind && !slide && stone ? grind * 1.1 : 0, turn, 9000 * low, at, 0.02);
    this._loop('slide', grind && slide ? grind * 1.1 : 0, (0.9 + 0.3 * v + 0.3 * tip) * low, 8000 * low, at, 0.02);
  }
}

/** Several hits at once must not clip. */
export function limiter(ctx) {
  const limit = ctx.createDynamicsCompressor();
  limit.threshold.value = -10; limit.ratio.value = 6; limit.attack.value = 0.002; limit.release.value = 0.12;
  return limit;
}

async function loadSounds(ctx) {
  const info = await (await fetch(BASE + 'sfx.json')).json(), bufs = {};
  await Promise.all(Object.entries(info).map(async ([name, s]) => {
    bufs[name] = await Promise.all(s.files.map(async (f) => ctx.decodeAudioData(await (await fetch(BASE + f)).arrayBuffer())));
  }));
  return { info, bufs };
}

export class Sound {
  constructor(skater) {
    this.skater = skater;
    this.slow = 1; // less than 1 while a replay plays in slow motion
    this.muted = localStorage.getItem('fb.muted') === '1';
    const wake = () => this._wake();
    // phones only allow sound from inside a touch
    for (const t of ['pointerdown', 'pointerup', 'keydown']) window.addEventListener(t, wake);
    document.addEventListener('visibilitychange', () => { if (this.ctx) document.hidden ? this.ctx.suspend() : this.ctx.resume(); });
  }

  _wake() {
    if (this.ctx) { if (this.ctx.state !== 'running' && !document.hidden) this.ctx.resume(); return; }
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return;
    if (navigator.audioSession) navigator.audioSession.type = 'playback'; // an iPhone with the ring switch off still plays it
    this.ctx = new AC();
    this.out = this.ctx.createGain();
    this.out.gain.value = this.muted ? 0 : 1;
    this.out.connect(limiter(this.ctx)).connect(this.ctx.destination);
    this.ready = loadSounds(this.ctx).then((set) => { this.set = set; this.kit = new Kit(this.ctx, this.out, set); }).catch((e) => console.warn('no sound:', e.message));
  }

  toggle() {
    this.muted = !this.muted;
    localStorage.setItem('fb.muted', this.muted ? '1' : '0');
    if (this.out) this.out.gain.setTargetAtTime(this.muted ? 0 : 1, this.ctx.currentTime, 0.02);
    return this.muted;
  }

  /** Something the board did (see skate.js). */
  on(e) { this.kit?.on(e, this.slow); }

  /** A goal was done: a marker ticks it off. */
  goal() { this.kit?.hit('mark', 0.6); }

  /** Once a frame: how fast it rolls and on what. */
  update() { this.kit?.roll(this.skater, this.slow); }
}
