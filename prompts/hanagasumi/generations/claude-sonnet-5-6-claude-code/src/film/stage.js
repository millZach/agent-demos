// What the film changes in the running world, shared by the capture and the live tour. Owner: film maker.
// Settings the look exposes, two pins that stop things changing under a moving camera, and the
// film's own crane flights.

import { flocksOf } from './flock.js';

export function createStage(world) {
  const { look, kit } = world;
  // Small detail is culled by distance in the live page; offline nothing needs to vanish mid-move.
  let lodPinned = false;
  // The sun's near cascades follow whatever the camera happens to look at, in steps. A film shot
  // pins that distance, so shadow edges do not jump while the camera travels.
  const flocks = flocksOf(world);
  const shadow = look?.sun?.shadow;
  let pinned = null;
  if (shadow) {
    let own = shadow.focus;
    Object.defineProperty(shadow, 'focus', { configurable: true, get: () => pinned ?? own, set: (v) => { own = v; } });
  }
  return {
    apply(view) {
      if (!lodPinned && view.capture !== false) { kit.lod.setFactor(12); lodPinned = true; }
      pinned = view.shadowFocus ?? null;
      flocks.update(view.film);
      look?.setFocus(view.focus || null);
      look?.set({ exposure: view.exposure ?? 1, meter: view.meter ?? 0, bloom: view.bloom ?? 1, shafts: view.shafts ?? 1, flare: view.flare ?? 1, vignette: view.vignette ?? 0.3 });
    },
    release() {
      pinned = null;
      flocks.update(undefined);
      look?.setFocus(null);
      look?.set({ exposure: 1, meter: 1, bloom: 1, shafts: 1, flare: 1, vignette: 0.3 });
    },
  };
}
