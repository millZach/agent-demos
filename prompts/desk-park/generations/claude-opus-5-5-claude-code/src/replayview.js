// The replay page of the menu: the last and the best combo, playing. Tap the picture for another angle, the bar to go somewhere else in it, or save it as a video.
import { makeClip } from './clip.js';

const fmt = (n) => Math.round(n).toLocaleString('en-US');
const time = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;

export class ReplayView {
  /** api: menu (its root gets the page), player, shelf, sound, music, stage (clip.js), leave() after the page closes. */
  constructor(api) {
    this.api = api; const root = this.root = document.createElement('div'); root.className = 'film';
    root.innerHTML = `<button class="tap" aria-label="Another angle"></button><button class="back">Back</button>
      <div class="which" role="radiogroup" aria-label="Combo"><button role="radio" data-w="last">Last combo <b></b></button><button role="radio" data-w="best">Best <b></b></button></div>
      <p class="none">Land a combo and it waits for you here.</p><div class="angle" aria-live="polite"></div>
      <div class="foot"><div class="names"></div><div class="bar"></div><div class="saves"><span></span><button data-s="wide">Save wide</button><button data-s="tall">Save upright</button></div></div>
      <div class="work"><b></b><i><em></em></i><button class="stop">Cancel</button></div>
      <div class="ready"><b></b><span></span><div><button class="share">Share</button><a class="file">Save to files</a><button class="done">Done</button></div></div>`;
    api.menu.root.append(root);
    const q = (s) => root.querySelector(s);
    this.el = { last: q('[data-w=last]'), best: q('[data-w=best]'), angle: q('.angle'), names: q('.names'), bar: q('.bar'), secs: q('.saves span'), told: q('.work b'), done: q('.work em'), ready: q('.ready b'), size: q('.ready span'), share: q('.share'), file: q('.file') };
    q('.back').addEventListener('click', () => this.close());
    q('.tap').addEventListener('click', () => this.turn());
    for (const w of ['last', 'best']) this.el[w].addEventListener('click', () => this.show(w));
    for (const b of root.querySelectorAll('.saves button')) b.addEventListener('click', () => this.save(b.dataset.s));
    q('.stop').addEventListener('click', () => this.stop?.abort());
    q('.done').addEventListener('click', () => this._put(null));
    this.el.share.addEventListener('click', () => navigator.share({ files: [this.clip.file] }).catch(() => {})); // closed without sharing
    const seek = (e) => { const r = this.el.bar.getBoundingClientRect(); this.api.player.seek((e.clientX - r.left) / r.width * this.api.player.secs); };
    this.el.bar.addEventListener('pointerdown', (e) => { this.el.bar.setPointerCapture(e.pointerId); this.drag = true; seek(e); });
    this.el.bar.addEventListener('pointermove', (e) => { if (this.drag) seek(e); });
    for (const t of ['pointerup', 'pointercancel']) this.el.bar.addEventListener(t, () => { this.drag = false; });
    addEventListener('keydown', (e) => { if (!this.open || this.busy) return; if (e.key === 'Escape') { e.stopImmediatePropagation(); this.close(); } else if (e.key === 'ArrowRight') this.turn(); }, true);
    this.open = this.busy = this.drag = false;
  }

  enter() {
    this.open = true; this.api.menu.root.classList.add('filming'); this._put(null);
    const { last, best } = this.api.shelf; this.root.classList.toggle('empty', !last);
    if (!last) return;
    this.el.last.querySelector('b').textContent = fmt(last.done.value); this.el.best.querySelector('b').textContent = fmt(best.done.value);
    this.el.best.hidden = last === best;
    this.show('last');
  }
  close() {
    this.open = false; this.api.menu.root.classList.remove('filming'); this._put(null);
    this.api.player.close(); this.api.leave();
  }

  show(which) {
    const tape = this.api.shelf[which]; this.which = which;
    for (const w of ['last', 'best']) this.el[w].setAttribute('aria-checked', w === which);
    this.api.player.open(tape); this.el.names.textContent = tape.done.names.join(' + '); this._bar();
  }
  /** Cut again, after the shape of the screen changed. */
  again() { if (this.open && this.api.player.on && !this.busy) { this.api.player.cut(); this.api.player.seek(this.api.player.s); this._bar(); } }

  _bar() {
    const { edit } = this.api.player; this.el.secs.textContent = time(edit.secs);
    this.el.bar.innerHTML = edit.shots.map((s) => `<i style="flex:${(edit.filmAt(s.b) - edit.filmAt(s.a)).toFixed(3)}"><em></em></i>`).join('');
    this.ends = edit.shots.map((s) => [edit.filmAt(s.a), edit.filmAt(s.b)]); this.fills = [...this.el.bar.querySelectorAll('em')]; this.lit = -1;
  }
  turn() { const { player } = this.api; if (!player.on || this.busy) return; const g = player.next(); this._say(g.name); }
  _say(text) { const a = this.el.angle; a.textContent = text; a.classList.remove('on'); void a.offsetWidth; a.classList.add('on'); }

  /** Once a frame. */
  update() {
    const { player } = this.api; if (!player.on || !this.fills) return;
    this.ends.forEach(([a, b], i) => { this.fills[i].style.transform = `scaleX(${Math.min(1, Math.max(0, (player.s - a) / (b - a))).toFixed(3)})`; });
  }

  /** What is over the picture: null (nothing), 'work' or 'ready'. */
  _put(what) { this.root.classList.toggle('working', what === 'work'); this.root.classList.toggle('finished', what === 'ready'); if (what !== 'ready' && this.clip) { URL.revokeObjectURL(this.clip.url); this.clip = null; } }

  async save(shape) {
    if (this.busy) return;
    const { player, sound, music, stage } = this.api, tape = player.tape;
    this.busy = true; this.stop = new AbortController(); this._put('work'); this.el.told.textContent = shape === 'wide' ? 'Saving wide clip' : 'Saving upright clip'; this.el.done.style.transform = 'scaleX(0)';
    music.behind(true);
    try {
      const clip = await makeClip({ player, shape, stage, sound, music, stop: this.stop.signal, onProgress: (u) => { this.el.done.style.transform = `scaleX(${u.toFixed(3)})`; } });
      if (!clip) this._put(null); else this._ready(clip, `desk-park-${Math.round(tape.done.value)}-${shape}.${clip.blob.type.includes('webm') ? 'webm' : 'mp4'}`);
    } catch (e) { console.warn('clip:', e); this._put(null); this._say('The clip could not be saved. Try again.'); }
    this.busy = false; this._bar(); music.behind(false);
  }
  _ready(clip, name) {
    const file = new File([clip.blob], name, { type: clip.blob.type }); this._put('ready'); this.clip = { ...clip, file, url: URL.createObjectURL(clip.blob) };
    this.el.ready.textContent = 'Your clip is ready'; this.el.size.textContent = `${time(clip.secs)}, ${clip.width} by ${clip.height}, ${(clip.blob.size / 1e6).toFixed(0)} MB`;
    this.el.share.hidden = !navigator.canShare?.({ files: [file] }); this.el.file.href = this.clip.url; this.el.file.download = name;
  }
}
