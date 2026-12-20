// The band in the next room: songs streamed one at a time, shuffled, through the same switch and limiter as the other sounds (sound.js).
// Muffled behind the menu, wide open once the board rolls, and knocked back for a moment by a bail.
const BASE = './assets/music/';
export const songUrl = (song) => BASE + song.file;
export const LEVEL = 0.4; // level with the wheels at full speed; pops and landings stand about 3 dB above it
const MENU = 0.45;
const OPEN = 19000, BEHIND = 1100, KNOCKED = 420; // where the filter closes, Hz

export class Music {
  constructor(sound) {
    this.sound = sound;
    this.on = localStorage.getItem('fb.music') !== '0';
    this.songs = []; this.left = []; this.song = null; this.listeners = [];
    this.menu = true; this.hit = 0;
    this.el = new Audio(); this.el.preload = 'none';
    this.el.addEventListener('ended', () => this.next());
    this.el.addEventListener('error', () => { if (this.el.getAttribute('src') && (this.bad = (this.bad ?? 0) + 1) < this.songs.length) this.next(); }); // a song that will not load is passed over
    this.el.addEventListener('playing', () => { this.bad = 0; });
    this.ready = fetch(BASE + 'songs.json').then((r) => r.json()).then((s) => { this.songs = s; this._load(); }).catch((e) => console.warn('no music:', e.message));
    for (const t of ['pointerup', 'keydown']) window.addEventListener(t, () => this.wake()); // phones only start a song from inside a touch
    document.addEventListener('visibilitychange', () => { if (document.hidden) this.el.pause(); else this.wake(); });
    navigator.mediaSession?.setActionHandler?.('nexttrack', () => this.next());
  }

  /** The next song: every one is heard before any comes round again, and never the same one twice running. */
  _load() {
    if (!this.left.length) {
      this.left = this.songs.map((s) => [Math.random(), s]).sort((a, b) => a[0] - b[0]).map((q) => q[1]);
      if (this.left.length > 1 && this.left[0] === this.song) this.left.push(this.left.shift());
    }
    this.song = this.left.shift();
    if (!this.song) return;
    this.el.src = BASE + this.song.file;
    if (navigator.mediaSession && window.MediaMetadata) navigator.mediaSession.metadata = new MediaMetadata({ title: this.song.title, artist: 'Desk Park' });
    for (const f of this.listeners) f(this);
  }

  next() { this._load(); this.wake(); }

  toggle() {
    this.on = !this.on;
    localStorage.setItem('fb.music', this.on ? '1' : '0');
    if (this.on) this.wake(); else this.el.pause();
    for (const f of this.listeners) f(this);
    return this.on;
  }

  /** Plays if it should and may. Safe to call at any time. */
  wake() {
    const ctx = this.sound.ctx;
    if (!ctx || !this.on || !this.song || document.hidden) return;
    if (!this.gain) {
      this.tone = ctx.createBiquadFilter(); this.tone.type = 'lowpass'; this.tone.Q.value = 0.5; this.tone.frequency.value = this.menu ? BEHIND : OPEN;
      this.gain = ctx.createGain(); this.gain.gain.value = this.menu ? MENU : LEVEL;
      ctx.createMediaElementSource(this.el).connect(this.tone).connect(this.gain).connect(this.sound.out);
    }
    if (this.el.paused) this.el.play().catch(() => {}); // not from a touch: the next one starts it
  }

  _set(tone, level, settle) {
    if (!this.gain) return;
    const t = this.sound.ctx.currentTime;
    this.tone.frequency.cancelScheduledValues(t); this.tone.frequency.setTargetAtTime(tone, t, settle);
    this.gain.gain.cancelScheduledValues(t); this.gain.gain.setTargetAtTime(level, t, settle);
  }

  /** The menu opened or closed. */
  behind(menu) { this.menu = menu; this.hit = 0; this._set(menu ? BEHIND : OPEN, menu ? MENU : LEVEL, menu ? 0.12 : 0.2); }

  /** For a replay: this song from this moment on. Without a song: back to the one that was on before it. */
  film(song, at = 0) {
    if (song) this.kept ??= { song: this.song, at: this.el.currentTime };
    const want = song ? { song, at } : this.kept;
    if (!song) this.kept = null;
    if (!want?.song) return;
    if (this.song !== want.song) { this.song = want.song; this.el.src = songUrl(want.song); }
    this.el.currentTime = want.at;
    this.wake();
  }

  /** Something the board did (see skate.js). */
  react(e) { if ((e.type === 'bail' || e.type === 'fall') && !this.menu) { this.hit = 0.7; this._set(KNOCKED, LEVEL * 0.8, 0.02); } }

  update(dt) { if (this.hit > 0 && (this.hit -= dt) <= 0) this._set(OPEN, LEVEL, 0.25); }
}
