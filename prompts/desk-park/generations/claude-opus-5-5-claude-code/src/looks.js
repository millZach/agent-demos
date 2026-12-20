import { SHOT } from './shot.js';

// The three looks of the park. The player picks one in the menu and can change it while playing.
// name, line: what the menu says. deck: the graphic under the board. accent, ink: the menu's button in this look.
// menu: where the camera stands while the menu is open, if the look's lens needs it different (see menuView in main.js).
// glow: how much light comes through thin parts of the hand when it is lit from behind (0.55 if not given).
export const LOOKS = {
  A: { name: 'Daytime', line: 'Painted ramps by the window', accent: '#e9a92e', ink: '#1d2a26', deck: 'deck_graphic.jpg', park: 'A', exposure: 0.86, ...SHOT.A },
  B: { name: 'Night', line: 'One warm lamp, close up', accent: '#ffb65c', ink: '#1a1426', deck: 'deck_graphic_B.jpg', park: 'B', exposure: 1.0, glow: 0.3, ...SHOT.B },
  C: { name: 'Skate video', line: 'Fisheye lens and a camera light', accent: '#e2412f', ink: '#ffffff', deck: 'deck_graphic_C.jpg', park: 'C', exposure: 1.0, menu: { closer: 0.58 }, ...SHOT.C },
};
