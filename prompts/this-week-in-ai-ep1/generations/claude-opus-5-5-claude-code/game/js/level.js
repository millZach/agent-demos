// level.js — level layout shared by sim and renderer.
(function (G) {
  'use strict';
  const GROUND = 414;
  const AX = 1000; // arena left edge (camera locks to AX..AX+360)
  const L = {
    W: 360, H: 450, GROUND: GROUND, AX: AX, WORLD_W: AX + 360,
    // server racks: solid boxes standing on the floor
    racks: [
      { x: 286, w: 40, h: 40 },
      { x: 430, w: 40, h: 36 }, { x: 470, w: 40, h: 60 },
      { x: 640, w: 80, h: 44 },
      { x: 820, w: 40, h: 40 },
      // arena side racks (decor + walls)
      { x: AX - 8, w: 16, h: 120, gate: true },
    ],
    // billboards drawn in the world layer (not solid)
    signs: [
      { x: 360, y: 180, kind: 'gemini' },
      { x: 680, y: 170, kind: 'price' },
    ],
    // drone waves: triggered when the camera passes cx. y = hover centre, sx = hover x on screen
    waves: [
      { cx: -1, drones: [{ x0: 372, y: 340, sx: 262 }, { y: 296, sx: 300, delay: 64 }] },
      { cx: 250, drones: [{ y: 330, sx: 240 }, { y: 280, sx: 290, delay: 24 }, { y: 360, sx: 320, delay: 52 }] },
      { cx: 520, drones: [{ y: 340, sx: 250 }, { y: 290, sx: 300, delay: 30 }] },
    ],
  };
  L.solids = function () {
    const out = [];
    for (const r of L.racks) if (!r.gate) out.push({ x: r.x, y: GROUND - r.h, w: r.w, h: r.h });
    out.push({ x: -40, y: GROUND, w: L.WORLD_W + 80, h: 60 }); // floor
    out.push({ x: -40, y: -200, w: 40, h: GROUND + 200 }); // left wall
    out.push({ x: L.WORLD_W, y: -200, w: 40, h: GROUND + 200 }); // right wall
    return out;
  };
  G.LEVEL = L;
})(typeof window !== 'undefined' ? window.G : global.G);
