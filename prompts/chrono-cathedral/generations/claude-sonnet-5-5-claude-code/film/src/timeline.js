// The film's clock: shots, scripted chrono-pulses and the camera path.
export const DURATION = 45;

export const SHOTS = [
  { t: 0, name: 'The Nave of Solid Light', short: 'Nave' },
  { t: 7, name: 'The Frozen Dogfight Gallery', short: 'Gallery' },
  { t: 15, name: 'The Rose Window Supernova', short: 'Rose Window' },
  { t: 23, name: 'The Great Harmonic Pulse', short: 'Great Pulse' },
  { t: 32, name: 'Re-Crystallization', short: 'Re-Crystal' },
  { t: 40, name: 'Silent Eternity', short: 'Eternity' },
];

export const ROSE_CENTER = [0, 46, -292];

// origin, launch time (s), speed (units/s), seconds fully live, seconds of
// deceleration, strength.
export const FILM_PULSES = [
  // Opening pulse: already surging down the aisle at t = 0, past the lens at ~0.6 s.
  { origin: [0, 16, -150], t0: -2.34, speed: 62, full: 1.5, dec: 1.5, str: 1 },
  // Gallery pulse: the entombed ambush wakes while the camera banks through it.
  { origin: [56, 24, -158], t0: 7.9, speed: 55, full: 2.3, dec: 1.9, str: 1 },
  // A faint heartbeat from the Rose Window as the vista opens.
  { origin: ROSE_CENTER, t0: 19.4, speed: 80, full: 0.5, dec: 0.9, str: 0.22 },
  // The Great Harmonic Pulse: every point it passes is 100% live for 4 s.
  { origin: ROSE_CENTER, t0: 23, speed: 52, full: 4, dec: 6, str: 1 },
];

// [t, position, target, vertical fov, roll in degrees]
export const CAMERA_KEYS = [
  [0.0, [1.4, 6.5, 43], [0, 33, -60], 68, 0],
  [2.0, [0.6, 8, 22], [0, 32, -90], 66, 0],
  [4.5, [-3.5, 11, -10], [1, 31, -125], 63, 1.5],
  [7.0, [-3, 14, -42], [12, 28, -125], 61, -1],
  [9.0, [13, 16, -71], [46, 22, -106], 64, -8],
  [11.0, [36, 18, -85], [44, 23, -140], 66, -9],
  [13.0, [42, 21, -113], [40, 27, -180], 63, -3],
  [15.0, [45, 25, -142], [14, 38, -232], 58, 4],
  [17.0, [39, 29, -176], [3, 42, -264], 56, 7],
  [19.0, [17, 33, -202], [0, 46, -292], 57, 3],
  [23.0, [0, 36, -211], [0, 47, -292], 58, 0],
  [25.5, [-5, 34, -197], [1, 44, -292], 62, -2],
  [28.5, [-13, 31, -166], [5, 38, -262], 64, -3],
  [32.0, [-12, 34, -138], [3, 38, -256], 60, 0],
  [36.0, [3, 37, -104], [-1, 40, -252], 58, 1.5],
  [39.5, [1, 43, -52], [0, 40, -230], 58, 0],
  [41.3, [2, 55, 52], [0, 42, -215], 55, 0],
  [43.2, [58, 130, 164], [0, 40, -174], 48, 0],
  [45.0, [168, 146, 214], [0, 36, -152], 40, 0],
];
