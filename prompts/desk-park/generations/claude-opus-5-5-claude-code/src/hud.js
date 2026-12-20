// What is written over the game: the running combo in the middle, the total and best at the top left, the sound switch at the top right.
const fmt = (n) => Math.round(n).toLocaleString('en-US');

export class Hud {
  constructor(root, score, sound, music) {
    this.score = score;
    root.innerHTML = `
      <div class="total"><b></b><small></small></div>
      <div class="combo"><div class="names"></div><div class="sum"><span class="pts"></span><span class="mult"></span></div><i class="left"></i></div>
      <div class="bank"></div>
      <div class="song"></div>
      <button class="mute" aria-label="Sound"></button>`;
    const q = (s) => root.querySelector(s);
    this.el = { total: q('.total b'), best: q('.total small'), combo: q('.combo'), names: q('.names'), pts: q('.pts'), mult: q('.mult'), left: q('.left'), bank: q('.bank'), mute: q('.mute'), song: q('.song') };
    this.shownTotal = 0; this.text = {};
    const mute = () => { this.el.mute.innerHTML = sound.muted ? ICON.off : ICON.on; this.el.mute.setAttribute('aria-pressed', sound.muted); };
    this.el.mute.addEventListener('click', () => { sound.toggle(); mute(); });
    mute();
    score.listeners.push((what, d) => this._on(what, d));
    music.listeners.push((m) => { if (!m.menu) this.song(m.on ? m.song : null); });
    this.music = music; this.muteOf = sound;
    this._best();
  }

  _best() { this.el.best.textContent = this.score.best ? 'Best combo ' + fmt(this.score.best) : ''; }
  _set(key, text) { if (this.text[key] !== text) { this.text[key] = text; this.el[key].textContent = text; } }
  _again(el, cls) { el.classList.remove(cls); void el.offsetWidth; el.classList.add(cls); }

  /** The name of the song that has just come on, for a few seconds. */
  song(s) {
    if (!s || !this.music.on || this.muteOf.muted) return;
    this.el.song.textContent = s.title; this._again(this.el.song, 'on');
  }

  _on(what, d) {
    const { el, score } = this;
    if (what === 'add') {
      const names = score.shown.map((i) => i.name), tail = names.slice(-4);
      el.names.textContent = (names.length > 4 ? '… + ' : '') + tail.join(' + ');
      el.combo.classList.remove('lost');
      el.bank.classList.remove('on'); // the next combo has started: the last one's points make way
      this._again(el.mult, 'hit');
    } else if (what === 'bank') {
      el.bank.textContent = (d.record ? 'New best ' : '+') + fmt(d.value);
      el.bank.classList.toggle('record', d.record);
      this._again(el.bank, 'on');
      this._best();
    } else if (what === 'lost') {
      this._set('pts', fmt(d.value)); this._set('mult', '');
      el.names.textContent = d.why === 'fall' ? 'Off the edge' : 'Bail';
      this._again(el.combo, 'lost');
    }
  }

  update(dt) {
    const { el, score } = this, open = score.open;
    el.combo.classList.toggle('on', open);
    if (open) {
      this._set('pts', fmt(score.base));
      this._set('mult', score.mult > 1 ? '×' + score.mult : '');
      el.left.style.transform = `scaleX(${Math.max(0, Math.min(1, score.left / 1.5)).toFixed(3)})`;
    }
    if (this.shownTotal !== score.total) {
      const d = score.total - this.shownTotal;
      this.shownTotal = Math.abs(d) < 1 ? score.total : this.shownTotal + d * (1 - Math.exp(-dt * 7));
      this._set('total', fmt(this.shownTotal));
    }
  }
}

const ICON = {
  on: '<svg viewBox="0 0 24 24"><path d="M4 9.5v5h3.5L12 18.5v-13L7.5 9.5z"/><path class="w" d="M15 9.2a4 4 0 0 1 0 5.6M17.6 6.6a7.6 7.6 0 0 1 0 10.8"/></svg>',
  off: '<svg viewBox="0 0 24 24"><path d="M4 9.5v5h3.5L12 18.5v-13L7.5 9.5z"/><path class="w" d="M15.5 9.5l5 5M20.5 9.5l-5 5"/></svg>',
};
