// The menu: a wall of decks, one for each look. Pick a deck and the park behind changes to it, then Skate. Opens again from the button while playing.
// Its other pages: goals to tick and try, the rack of graphics for the bottom of the board, and the replays (replayview.js).
import { lettering } from './letters.js';
import { DECKS, deckOf, nextDeck } from './decks.js';
import { GOALS } from './goals.js';
import { BOX } from './goalview.js';

const el = (html) => { const t = document.createElement('template'); t.innerHTML = html.trim(); return t.content.firstChild; };

const NOTE = '<svg viewBox="0 0 24 24"><path d="M9.5 17.5V5.8l9-2v11.7"/><ellipse cx="7" cy="17.6" rx="2.9" ry="2.3"/><ellipse cx="16" cy="15.6" rx="2.9" ry="2.3"/><path class="off" d="M3.5 3.5l17 17"/></svg>';
const SKIP = '<svg viewBox="0 0 24 24"><path class="solid" d="M5.5 5.5v13l10-6.5z"/><path d="M18.5 5.5v13"/></svg>';

export class Menu {
  /**
   * api: looks, current() the look on screen, change(key, wanted) puts another one up (a promise), open() the menu came up, play() begins or goes on, music (music.js),
   * goals (goals.js), replay() opens the page with the combos to watch again (replayview.js), deck() the key of the one on the board, wear(key) puts another one on.
   */
  constructor(root, api) {
    this.api = api; this.root = root; this.keys = Object.keys(api.looks);
    this.open = false; this.playing = false; this.busy = null;
    this.shot = { turn: 4.45, aside: 0.038, lift: -0.020, dist: 0.31, high: 0.085 }; // where the camera stands, see menuView in main.js
    const node = el(`<div class="wrap">
      <h1>${lettering('Desk Park')}</h1>
      <div class="song"><button class="band" aria-label="Music">${NOTE}</button><span></span><button class="skip" aria-label="Next song">${SKIP}</button></div>
      <div class="pick"><div class="name"></div><p></p><div class="acts"><button class="go">Skate</button><button class="goals">Goals</button></div><div class="more"><button class="decks">Decks</button><button class="replay">Replay</button></div></div>
      <div class="wall" role="radiogroup" aria-label="Look">${this.keys.map((k) => `<button role="radio" data-k="${k}" aria-label="${api.looks[k].name}"><img src="./assets/menu/deck_${k}.webp" alt="" draggable="false">${lettering(api.looks[k].name, { pen: 20 })}</button>`).join('')}</div>
      <div class="rack"><button class="back">Back</button><p></p><div class="row" role="radiogroup" aria-label="Deck">${DECKS.map((d) => `<button role="radio" data-k="${d.key}"><img src="./assets/menu/deck_${d.key}.webp" alt="" draggable="false"><span></span></button>`).join('')}</div></div>
      <div class="choose"><header><button class="back">Back</button><p></p><button class="play">Skate</button></header><div class="cols">${[['Easy', 1], ['Harder', 2], ['Hard', 3]].map(([name, n]) => `<section><h2>${name}<span>${n},000 points</span></h2>${GOALS.filter((g) => g.level === n).map((g) => `<button data-id="${g.id}" data-level="${n}">${BOX}<span>${g.text}</span></button>`).join('')}</section>`).join('')}</div></div>
    </div>`);
    root.replaceChildren(node);
    const q = (s) => node.querySelector(s);
    this.decks = [...node.querySelectorAll('.wall button')]; this.rack = [...node.querySelectorAll('.rack .row button')];
    this.name = q('.name'); this.line = q('.pick p'); this.go = q('.go'); this.told = q('.rack p');
    this.cols = q('.choose .cols'); this.tells = q('.choose p'); this.rows = [...this.cols.querySelectorAll('button')];
    this.decks.forEach((b) => b.addEventListener('click', () => this.pick(b.dataset.k)));
    this.rack.forEach((b) => b.addEventListener('click', () => { if (deckOf(b.dataset.k).need <= api.goals.done.size) { api.wear(b.dataset.k); this._shelve(); } }));
    this.go.addEventListener('click', () => this.start());
    q('.goals').addEventListener('click', () => { this._tick(); this.cols.scrollTop = 0; root.classList.add('choosing'); });
    q('.play').addEventListener('click', () => this.start());
    this.rows.forEach((b) => b.addEventListener('click', () => { const took = api.goals.toggle(b.dataset.id); this._tick(); if (!took) { this.tells.textContent = 'Six at a time. Take one off first.'; this.tells.classList.remove('full'); void this.tells.offsetWidth; this.tells.classList.add('full'); } }));
    q('.decks').addEventListener('click', () => { this._shelve(); root.classList.add('racking'); });
    for (const b of node.querySelectorAll('.back')) b.addEventListener('click', () => root.classList.remove('racking', 'choosing'));
    q('.replay').addEventListener('click', () => api.replay());
    const band = q('.band'), skip = q('.skip'), title = q('.song span');
    const song = ({ on, song: s }) => { title.textContent = on ? s?.title ?? '' : 'Music off'; band.setAttribute('aria-pressed', on); skip.hidden = !on; };
    band.addEventListener('click', () => api.music.toggle()); skip.addEventListener('click', () => api.music.next());
    api.music.listeners.push(song); song(api.music);
    addEventListener('keydown', (e) => {
      const racking = root.classList.contains('racking') || root.classList.contains('choosing');
      if (root.classList.contains('filming')) return;
      if (e.key === 'Escape') { if (this.open && racking) root.classList.remove('racking', 'choosing'); else if (this.open) this.playing && this.start(); else this.show(); return; }
      if (!this.open || racking) return;
      const i = this.keys.indexOf(this.picked), step = e.key === 'ArrowRight' ? 1 : e.key === 'ArrowLeft' ? -1 : 0;
      if (step) { const k = this.keys[i + step]; if (k) this.pick(k); }
      else if ((e.key === 'Enter' || e.key === ' ') && !e.target.closest?.('button')) this.start();
    });
  }

  _mark() {
    const l = this.api.looks[this.picked];
    this.root.style.setProperty('--accent', l.accent); this.root.style.setProperty('--ink', l.ink);
    this.decks.forEach((b) => b.setAttribute('aria-checked', b.dataset.k === this.picked));
    this.name.innerHTML = lettering(l.name, { pen: 19 }); this.line.textContent = l.line;
  }

  /** The rack as it stands: which are earned, which one is on the board, what the next one takes. */
  _shelve() {
    const n = this.api.goals.done.size, next = nextDeck(n), on = this.api.deck();
    this.told.textContent = next ? `${n} ${n === 1 ? 'goal' : 'goals'} done. ${next.need - n} more for the next deck.` : 'Every deck is yours.';
    this.rack.forEach((b) => {
      const d = deckOf(b.dataset.k), has = d.need <= n, says = has ? d.name : `${d.need} goals`;
      b.classList.toggle('locked', !has); b.setAttribute('aria-disabled', !has); b.setAttribute('aria-checked', d.key === on);
      b.lastChild.textContent = says; b.setAttribute('aria-label', has ? d.name : `Locked, needs ${d.need} goals`);
    });
  }

  /** The goals page as it stands: which are ticked to try, which were ever done. */
  _tick() {
    const { done, picks } = this.api.goals, next = nextDeck(done.size);
    this.tells.classList.remove('full');
    this.tells.textContent = picks.size ? `${picks.size} of 6 ticked` : 'Tick up to six to try';
    this.tells.textContent += next ? `. ${done.size} done, ${next.need - done.size} more for the next deck.` : `. All ${done.size} done.`;
    this.cols.classList.toggle('six', picks.size >= 6);
    this.rows.forEach((b) => { const has = done.has(b.dataset.id), on = picks.has(b.dataset.id); b.classList.toggle('done', has); b.setAttribute('aria-pressed', on); b.setAttribute('aria-label', b.textContent + (has ? ', done' : '')); });
  }

  show() {
    this.open = true; this.picked = this.api.current();
    document.body.classList.add('menu'); this.root.classList.remove('racking', 'choosing');
    this.go.textContent = this.playing ? 'Keep skating' : 'Skate';
    this._mark();
    this.api.open();
  }

  /** Another look. The choice shows at once; the park follows when it has loaded. */
  async pick(key) {
    this.picked = key; this._mark();
    const turn = (this.turn = (this.turn ?? 0) + 1);
    if (key !== this.api.current()) await (this.busy = this.api.change(key, () => turn === this.turn));
  }

  /** Close the menu and play on. */
  async start() {
    await this.busy;
    if (!this.open) return;
    this.open = false; this.playing = true;
    document.body.classList.remove('menu');
    this.api.play();
  }
}
