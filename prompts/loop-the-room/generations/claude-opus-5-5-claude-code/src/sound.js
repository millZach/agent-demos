// Everything heard: wheels, knocks, weapons, the shark and the cat. The band (music.js) plays through the same switch and limiter. Recorded-style takes only, nothing synthesised.
// Far things are quieter and come from their own side. In slow motion everything drops in pitch.
import { Vector3 } from 'three';
const BASE = './assets/sfx/', clamp = (x, a, b) => Math.max(a, Math.min(b, x));
const BOT = 0.6, MENU = 0.35; // other cars' business against yours; the race that runs behind the menu

/** Several hits at once must not clip. */
function limiter(ctx) { const l = ctx.createDynamicsCompressor(); l.threshold.value = -10; l.ratio.value = 6; l.attack.value = 0.002; l.release.value = 0.12; return l; }

/** The takes, wired to one audio graph. */
class Kit {
  constructor(ctx, out, { info, bufs }) {
    this.ctx = ctx; this.out = out; this.bufs = bufs; this.last = {}; this.loops = {};
    for (const [name, of] of [['roll', 'roll'], ['other', 'roll'], ['booster', 'booster'], ['purr', 'purr'], ['room', 'room'], ['vac', 'vac']]) {
      const src = ctx.createBufferSource(), gain = ctx.createGain(), tone = ctx.createBiquadFilter(), pan = ctx.createStereoPanner(), [a, b] = info[of].loop;
      src.buffer = bufs[of][0]; src.loop = true; src.loopStart = a; src.loopEnd = b; gain.gain.value = 0; tone.type = 'lowpass'; tone.frequency.value = 12000;
      src.connect(tone).connect(gain).connect(pan).connect(out); src.start(0, name === 'other' ? (a + b) / 2 : a); this.loops[name] = { src, gain, tone, pan };
    }
  }
  hit(name, gain = 1, rate = 1, pan = 0, wait = 0) {
    const takes = this.bufs[name]; if (!takes || gain < 0.015) return;
    let i = Math.floor(Math.random() * takes.length); if (takes.length > 1 && i === this.last[name]) i = (i + 1) % takes.length; this.last[name] = i; // never the same take twice running
    const src = this.ctx.createBufferSource(), g = this.ctx.createGain(), p = this.ctx.createStereoPanner(); src.buffer = takes[i]; src.playbackRate.value = rate * (0.95 + Math.random() * 0.1); g.gain.value = gain; p.pan.value = pan;
    src.connect(g).connect(p).connect(this.out); src.start(this.ctx.currentTime + wait);
  }
  loop(name, gain, rate = 1, tone = 12000, pan = 0) {
    const l = this.loops[name], t = this.ctx.currentTime; l.gain.gain.setTargetAtTime(gain, t, 0.03); if (gain < 0.001) return;
    l.src.playbackRate.setTargetAtTime(rate, t, 0.05); l.tone.frequency.setTargetAtTime(tone, t, 0.05); l.pan.pan.setTargetAtTime(pan, t, 0.05);
  }
}

export class Sound {
  constructor() {
    this.off = localStorage.getItem('racer.sound') === '0'; this.heard = {}; this.woken = [];
    this.bytes = fetch(BASE + 'sfx.json').then((r) => r.json()).then(async (info) => ({ info, raw: Object.fromEntries(await Promise.all(Object.entries(info).map(async ([n, s]) => [n, await Promise.all(s.files.map(async (f) => (await fetch(BASE + f)).arrayBuffer()))]))) }));
    this.bytes.catch((e) => console.warn('no sound:', e.message));
    for (const t of ['pointerdown', 'pointerup', 'keydown']) addEventListener(t, () => this.wake()); // phones only allow sound from inside a touch
    document.addEventListener('visibilitychange', () => { if (this.ctx) document.hidden ? this.ctx.suspend() : this.ctx.resume(); });
  }
  wake() {
    if (this.ctx) { if (this.ctx.state !== 'running' && !document.hidden) this.ctx.resume(); return; }
    const AC = window.AudioContext || window.webkitAudioContext; if (!AC) return;
    if (navigator.audioSession) navigator.audioSession.type = 'playback'; // an iPhone with the ring switch off still plays it
    const ctx = (this.ctx = new AC()); this.out = ctx.createGain(); this.out.gain.value = this.off ? 0 : 1; this.out.connect(limiter(ctx)).connect(ctx.destination); ctx.resume();
    for (const f of this.woken) f(ctx);
    this.ready = this.bytes.then(async ({ info, raw }) => { const bufs = {}; await Promise.all(Object.entries(raw).map(async ([n, all]) => { bufs[n] = await Promise.all(all.map((b) => ctx.decodeAudioData(b))); })); this.kit = new Kit(ctx, this.out, { info, bufs }); }).catch((e) => console.warn('no sound:', e.message));
  }
  set(on) { this.off = !on; localStorage.setItem('racer.sound', on ? '1' : '0'); if (this.out) this.out.gain.setTargetAtTime(on ? 1 : 0, this.ctx.currentTime, 0.02); }

  /** How loud and from which side something at p is heard. Your own car is about 11 away from the camera and counts as 1. */
  from(p) { _v.copy(p).sub(this.ear.position); const d = _v.length() || 1; return [Math.min(1, 1.6 / (1 + (d / 14) ** 2)), clamp((_v.dot(_r) / d) * 0.8, -0.8, 0.8)]; }

  count() { this.kit?.hit('sticks', 0.8); }

  /** Something in the race (see sim.js). spots: where the shark and the cat are. */
  on(e, race, spots) {
    const k = this.kit; if (!k || !this.ear) return; const low = this.low, car = e.c !== undefined ? race.cars[e.c] : null, me = e.c === 0 && this.live, all = this.live ? 1 : MENU;
    const at = (name, p, gain, rate = 1, wait = 0) => { const [g, pan] = this.from(p); k.hit(name, gain * g * all, rate * low, pan, wait); }, own = (name, gain, rate) => at(name, car.pos, gain * (me ? 1 : BOT), rate);
    switch (e.type) {
      case 'go': if (this.live) k.hit('gate', 0.9); break;
      case 'pickup': own('pickup', me ? 0.6 : 0.3); break;
      case 'boost': own('launch', e.wheels ? 0.75 : 0.45, e.wheels ? 1 : 1.25); break;
      case 'bump': _p.copy(car.pos).lerp(race.cars[e.o].pos, 0.5); at('bump', _p, clamp(e.f / 22, 0.25, 1) * (me || e.o === 0 ? 1 : BOT), e.f > 20 ? 0.85 : 1); break;
      case 'jump': own('whoosh', 0.4, 0.8); break;
      case 'land': own('land', clamp(0.35 + e.hard / 40, 0.35, 1)); break;
      case 'use': own(e.item, { rocket: 0.8, marbles: 0.8, shock: 0.95, nitro: 0.4 }[e.item]); break;
      case 'boom': race.track.frame(e.s, _f ||= race.track.mk()); at('boom', _p.copy(_f.p).addScaledVector(_f.r, e.d), e.hit ? 1 : 0.45, e.hit ? 1 : 1.3); break;
      case 'spin': own('skid', 0.7); if (e.why === 'marbles') own('marbles', 0.5, 1.2); break;
      case 'scrape': if ((this.heard.scrape?.[e.c] ?? -9) > race.t - 0.5) break; (this.heard.scrape ??= {})[e.c] = race.t; own('scrape', 0.4); break;
      case 'wreck': if (e.why !== 'shark') { const [name, gain] = { vac: ['vac_hit', 1], ball: ['clang', 1], pail: ['marbles', 0.8], book: ['bump', 0.8] }[e.why] || ['whoosh', 0.35]; own(name, gain); car.fell = false; } break; // the clatter comes when it hits the floor
      case 'tip': at('tip', spots.pail, 0.9); break;
      case 'pour': at('pour', spots.pail, 1); break;
      case 'topple': at('topple', spots.books, 1); break;
      case 'thud': at('thud', spots.books, 1); break;
      case 'snap': at('jaw_snap', spots.shark, 1); break;
      case 'chomp': own('chomp', 0.95); break;
      case 'spit': own('pickup', 0.6, 0.65); break;
      case 'swipe': at('swipe', spots.cat, 0.85); break;
      case 'swat': own('swat', 1); break;
      case 'near': own('whoosh', 0.6); break;
      case 'lap': if (me && e.lap > 0) { k.hit('bell', 0.4); if (e.lap === race.T.laps - 1) k.hit('bell', 0.45, 1, 0, 0.28); } break;
      case 'finish': own('popper', 0.9); if (me) k.hit('popper', 0.7, 0.9, 0.4, 0.22); break;
    }
  }

  /** Once a frame. camera: where you hear from. scale: 1, or less in slow motion. still: the race is paused. */
  update(race, camera, scale, live, still, spots) {
    this.ear = camera; this.live = live; this.low = 0.55 + 0.45 * scale; _r.setFromMatrixColumn(camera.matrixWorld, 0); const k = this.kit; if (!k) return;
    const all = still ? 0 : live ? 1 : MENU, low = this.low, you = live ? race.cars[0] : race.order[0]; let near = null, best = 0;
    for (const c of race.cars) {
      if (c.mode === 'wreck' && c.why !== 'shark' && c.fell === false && c.pos.y < 0.5) { c.fell = true; const [g, pan] = this.from(c.pos); k.hit('wreck', 0.9 * g * all * (c === you ? 1 : BOT), low, pan); }
      if (c !== you && c.mode === 'ground') { const [g] = this.from(c.pos), w = g * Math.abs(c.v); if (w > best) { best = w; near = c; } }
    }
    const wheels = (name, c, gain) => { if (!c || c.mode === 'wreck') return k.loop(name, 0); const v = clamp(Math.abs(c.v) / 43, 0, 1.6), [g, pan] = this.from(c.pos); k.loop(name, all * gain * g * Math.pow(v, 1.3) * (c.mode === 'air' ? 0.15 : 1), (0.7 + 0.5 * v) * low, (1300 + 4200 * v) * low, name === 'roll' ? 0 : pan); };
    wheels('roll', you, 0.42); wheels('other', near, 0.28); // under the band, so knocks and weapons stand out
    let b = 0, bp = 0; for (const p of spots.boosters) { const [g, pan] = this.from(p); if (g > b) { b = g; bp = pan; } } k.loop('booster', all * 0.4 * b * b, low, 9000 * low, bp);
    const cat = race.cat(), shark = race.shark(), [cg, cp] = this.from(spots.cat), [sg, sp] = this.from(spots.shark); k.loop('purr', cat.st === 'rest' || cat.st === 'back' ? all * 0.9 * cg : 0, low, 8000, cp); k.loop('room', still ? 0 : 0.5);
    const [vg, vp] = this.from(spots.vac); k.loop('vac', all * 0.75 * vg, (race.vac().on ? 1 : 0.86) * low, 9000 * low, vp);
    const side = race.ball().d > 0; if (side !== this.side) { this.side = side; const [bg, bp2] = this.from(spots.ball); k.hit('whoosh', 0.55 * bg * all, 0.6 * low, bp2); } // the ball goes by
    // the warnings before the jaw and the paw
    if (shark.st === 'warn' && this.sh !== 'warn') k.hit('jaw_wind', 0.8 * sg * all, low, sp); this.sh = shark.st; if (cat.st === 'warn' && this.ct !== 'warn') k.hit('hiss', 0.8 * cg * all, low, cp); this.ct = cat.st;
  }
}
const _v = new Vector3(), _r = new Vector3(1, 0, 0), _p = new Vector3(); let _f;
