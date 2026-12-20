// What the player sees of the goals while skating: the ticked ones in a small list, an arrow over each place, and a word when one is done.
import { Arrows } from './arrows.js';

export const BOX = '<svg class="box" viewBox="0 0 24 24"><rect x="3" y="3" width="18" height="18" rx="2.5"/><path d="M6 13Q9 15 11 19Q14 9 21 3"/></svg>';

export class GoalView {
  constructor(root, { scene, camera, skater, goals }) {
    this.goals = goals; this.camera = camera; this.arrows = new Arrows(scene, skater.terrain);
    root.innerHTML = '<div class="list"></div><div class="just"></div>';
    this.list = root.firstChild; this.just = root.lastChild;
    goals.listeners.push((what, d) => (what === 'goal' ? this._done(d) : this._draw()));
    this._draw();
  }

  _draw() {
    const { list } = this.goals;
    for (const row of [...this.list.children]) if (!row.classList.contains('done') && !list.some((g) => g.id === row.dataset.id)) row.remove();
    for (const g of list) if (![...this.list.children].some((r) => r.dataset.id === g.id && !r.classList.contains('done'))) this.list.insertAdjacentHTML('beforeend', `<div data-id="${g.id}" data-level="${g.level}">${BOX}<span>${g.text}</span></div>`);
    this.arrows.put(list);
  }

  _done({ goal, decks, left }) {
    // it was taken off the list as it was done: show it ticked for a while
    this.list.insertAdjacentHTML('afterbegin', `<div class="done" data-id="${goal.id}" data-level="${goal.level}">${BOX}<span>${goal.text}</span></div>`);
    const row = this.list.firstChild; setTimeout(() => row.remove(), 5000);
    const deck = decks.at(-1), more = deck ? `<small>New deck: ${deck.name}</small>` : left ? '' : '<small>All done. Pick more goals in the menu.</small>';
    this.just.innerHTML = `<b data-level="${goal.level}">${BOX}${goal.text}</b><i>+${goal.points.toLocaleString('en-US')}</i>${more}`;
    this.just.classList.remove('on', 'long'); void this.just.offsetWidth; this.just.classList.add('on'); this.just.classList.toggle('long', !!more);
  }

  /** shown: false while the menu is open. */
  update(dt, shown) { this.arrows.root.visible = shown; if (shown) this.arrows.update(dt, this.camera); }
}
