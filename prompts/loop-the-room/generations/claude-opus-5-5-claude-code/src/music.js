// The band. One song a race: the drummer's sticks count you in (sound.js), the song starts on Go. Muffled behind the menu, the pause and the results.
// Songs are decoded whole, so they start on the beat and can slow down like a tape in slow motion. At most two are kept in memory.
const BASE = './assets/music/', LEVEL = 0.5, MENU = 0.55, OPEN = 19000, BEHIND = 1300, KNOCKED = 420, SLOW = 1500; // levels, and where the filter closes, Hz

export class Music {
  constructor(sound) {
    this.sound = sound; this.on = localStorage.getItem('racer.music') !== '0'; this.songs = []; this.at = 0; this.used = false; this.bufs = new Map(); this.listeners = []; this.mode = 'menu'; this.hit = 0; this.rate = 1; this.run = 0;
    this.ready = fetch(BASE + 'songs.json').then((r) => r.json()).then((s) => { this.songs = s; this.at = Math.floor(Math.random() * s.length); this.tell(); }).catch((e) => console.warn('no music:', e.message));
    sound.woken.push((ctx) => {
      this.ctx = ctx; this.tone = ctx.createBiquadFilter(); this.tone.type = 'lowpass'; this.tone.Q.value = 0.5; this.tone.frequency.value = BEHIND; this.gain = ctx.createGain(); this.gain.gain.value = MENU;
      this.tone.connect(this.gain).connect(sound.out); this.ready.then(() => { if (this.mode === 'menu') this.start(); else this.load(this.at); });
    });
  }
  get song() { return this.songs[this.at]; }
  tell() { for (const f of this.listeners) f(this); }

  load(i) {
    const s = this.songs[i]; if (!s || !this.ctx) return Promise.resolve(null);
    if (!this.bufs.has(i)) this.bufs.set(i, fetch(BASE + s.file).then((r) => r.arrayBuffer()).then((b) => this.ctx.decodeAudioData(b)).catch((e) => { console.warn('no song:', s.title, e.message); this.bufs.delete(i); return null; }));
    for (const k of this.bufs.keys()) if (k !== i && this.bufs.size > 2) { this.bufs.delete(k); break; }
    return this.bufs.get(i);
  }
  stop(fade = 0.12) {
    this.run++; const p = this.playing; this.playing = null; if (!p) return; const t = this.ctx.currentTime; p.src.onended = null;
    p.gain.gain.setTargetAtTime(0, t, fade / 3); p.src.stop(t + fade * 2);
  }
  /** This song from the top. */
  async start() {
    if (!this.on || !this.ctx) return; this.stop(); const run = this.run, buf = await this.load(this.at); if (!buf || run !== this.run || !this.on) return;
    const src = this.ctx.createBufferSource(), gain = this.ctx.createGain(); src.buffer = buf; src.playbackRate.value = this.rate; src.connect(gain).connect(this.tone); src.start(); this.playing = { src, gain, song: this.song, from: this.ctx.currentTime };
    src.onended = () => { this.playing = null; this.skip(); this.used = this.mode === 'race'; };
  }
  skip() { if (!this.songs.length) return; this.at = (this.at + 1) % this.songs.length; this.used = false; this.tell(); if (this.mode !== 'grid') this.start(); }
  set(on) { this.on = on; localStorage.setItem('racer.music', on ? '1' : '0'); if (!on) { if (this.ctx) this.stop(); } else if (this.mode !== 'grid') this.start(); this.tell(); }

  /** A race is about to start: silence for the count-in. The song you see in the menu is the one you get; after that, the next one each race. */
  grid() { if (this.used) { this.at = (this.at + 1) % this.songs.length; this.used = false; } this.mode = 'grid'; this.tell(); if (!this.ctx) return; this.stop(0.25); if (this.on) this.load(this.at); }
  go() { this.mode = 'race'; this.used = true; this.hit = 0; this.start(); this._set(OPEN, LEVEL, 0.01); }
  /** Behind the menu, the pause and the results, or back in front. */
  behind(yes) { if (this.mode === 'grid') return; this.mode = yes ? 'menu' : 'race'; this.hit = 0; this._set(yes ? BEHIND : OPEN, yes ? MENU : LEVEL, yes ? 0.12 : 0.2); }
  _set(tone, level, settle) { if (!this.ctx) return; const t = this.ctx.currentTime; this.tone.frequency.cancelScheduledValues(t); this.tone.frequency.setTargetAtTime(tone, t, settle); this.gain.gain.cancelScheduledValues(t); this.gain.gain.setTargetAtTime(level, t, settle); }

  /** You crashed, or were hit: the band is knocked back for a moment. */
  knock() { if (this.mode === 'race') { this.hit = 0.8; this._set(KNOCKED, LEVEL * 0.8, 0.02); } }
  /** Once a frame. scale: 1, or less in slow motion. */
  update(dt, scale) {
    if (this.mode !== 'race') scale = 1; const rate = 0.62 + 0.38 * Math.min(1, (scale - 0.28) / 0.72), slow = scale < 0.7;
    if (Math.abs(rate - this.rate) > 0.004) { this.rate = rate; this.playing?.src.playbackRate.setTargetAtTime(rate, this.ctx.currentTime, 0.03); }
    if (this.hit > 0) { if ((this.hit -= dt) <= 0) { this.was = false; this._set(OPEN, LEVEL, 0.25); } } else if (this.mode === 'race' && slow !== this.was) { this.was = slow; this._set(slow ? SLOW : OPEN, LEVEL, slow ? 0.05 : 0.15); }
  }
}
