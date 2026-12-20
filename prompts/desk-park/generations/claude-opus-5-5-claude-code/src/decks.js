// The graphics under the board. Three come with the looks; the others are earned, one for every four goals done for the first time.
// tex: the picture under the board, in assets/tex. need: how many goals it takes.
export const DECKS = [
  { key: 'A', name: 'Daytime', tex: 'deck_graphic.jpg', need: 0 },
  { key: 'B', name: 'Night', tex: 'deck_graphic_B.jpg', need: 0 },
  { key: 'C', name: 'Skate video', tex: 'deck_graphic_C.jpg', need: 0 },
  { key: 'pencil', name: 'Pencil', tex: 'deck_pencil.jpg', need: 4 },
  { key: 'coffee', name: 'Coffee', tex: 'deck_coffee.jpg', need: 8 },
  { key: 'plane', name: 'Paper plane', tex: 'deck_plane.jpg', need: 12 },
  { key: 'tape', name: 'Mixtape', tex: 'deck_tape.jpg', need: 16 },
  { key: 'cat', name: 'Desk cat', tex: 'deck_cat.jpg', need: 20 },
  { key: 'xray', name: 'X-ray', tex: 'deck_xray.jpg', need: 24 },
];
export const deckOf = (key) => DECKS.find((d) => d.key === key);
/** The next one to earn with this many goals done, or undefined when they are all out. */
export const nextDeck = (n) => DECKS.find((d) => d.need > n);
/** Earned by going from one number of goals to another. */
export const earned = (from, to) => DECKS.filter((d) => d.need > from && d.need <= to);

/** Which one the player rides. Until they pick one, each look brings its own. */
export const choice = {
  get key() { return localStorage.getItem('fb.deck') || ''; },
  set key(k) { if (k) localStorage.setItem('fb.deck', k); else localStorage.removeItem('fb.deck'); },
  for(look) { return deckOf(this.key) ?? deckOf(look); },
};
