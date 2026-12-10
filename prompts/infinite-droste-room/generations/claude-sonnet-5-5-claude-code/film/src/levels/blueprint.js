// Reality 2: the walnut room as a master draughtsman drew it, exploded into three dimensions.
// Same desk, same objects, same coordinates; 1 unit is 100 mm and every dimension says so.
import * as THREE from 'three';
import { V, makeEnv, motes, rng, additive, clock, DUR, PI2 } from '../common.js';
import { makePortal } from '../portal.js';
import { Ink } from '../blueprint/ink.js';
import { Solids, makeMaterials } from '../blueprint/paint.js';
import { buildDesk } from '../blueprint/desk.js';
import { buildKeyboard } from '../blueprint/keyboard.js';
import { buildMonitor } from '../blueprint/monitor.js';
import { buildLamp } from '../blueprint/lamp.js';
import { buildMug } from '../blueprint/mug.js';
import { buildProps } from '../blueprint/props.js';
import { buildSky, buildWalls } from '../blueprint/walls.js';
import { buildSheets } from '../blueprint/sheets.js';
import { buildInstruments } from '../blueprint/instruments.js';

export function build(renderer) {
  const scene = new THREE.Scene();
  // softboxes for the brass, steel and acrylic; the drawing itself carries its own light
  scene.environment = makeEnv(renderer, '#050b1f', [
    [[-6, 10, 8], [10, 6], '#ffd9a0', 3.2],
    [[10, 4, 4], [3, 10], '#6fa0ff', 2.4],
    [[0, 12, -2], [14, 3], '#ffffff', 1.6],
    [[-10, 3, -4], [2, 8], '#3f7dff', 1.4],
    // low and level panels: upright brass mirrors back and down, toward the floor
    [[2, 2, 12], [22, 3], '#c8dcff', 1.1],
    [[-4, -7, 9], [20, 9], '#b88a52', 1.0],
    [[9, -3, 7], [5, 14], '#ffdfae', 0.9],
    [[-2, 8, 9], [18, 11], '#ffe2b4', 1.8],
  ]);
  buildSky(scene);

  const M = makeMaterials();
  const ink = new Ink();
  const solids = new Solids(M);
  const screen = makePortal(scene, '#58a6ff');
  const ctx = { scene, ink, solids, M };
  const builders = [buildDesk, buildKeyboard, buildMonitor, buildLamp, buildMug, buildProps, buildWalls, buildSheets, buildInstruments];
  const updates = builders.map((f) => f(ctx)).filter((u) => typeof u === 'function');
  solids.build(scene);
  ink.build(scene);

  // pounce and pencil dust catching the light, well clear of the flight into the glass
  motes(scene, { count: 150, center: [0, 5, 2], box: [30, 14, 14], color: '#5fa8ff', k: 0.8, size: 0.035, drift: 0.4, seed: 41 });
  motes(scene, { count: 40, center: [-3, 4, 2], box: [18, 9, 8], color: '#ffc255', k: 1.1, size: 0.04, drift: 0.5, seed: 42 });

  const update = (t) => { for (const u of updates) u(t); };
  return { scene, screen, exposure: 1, ao: 0.3, fallback: '#58a6ff', update };
}
