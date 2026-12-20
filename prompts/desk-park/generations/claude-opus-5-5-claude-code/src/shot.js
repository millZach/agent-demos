// How each look is filmed (ox below zero puts the camera on the side the arm is not on, so the board is in front of the hand): the lens (post.js), where the camera stands (rig.js), the air and what reacts (fx.js).
// looks.js points here; light and exposure are set there.
// fx.room multiplies the room's light as it was baked: 1 is the bake itself. Tuned to the final bakes of 19 December 2026 (A 13:28, B and C 13:36); a new bake should aim to look right at 1.
export const SHOT = {
  // bright product photography: clean, crisp, colour true to the objects
  A: {
    post: {
      dof: { aperture: 0.030, far: 0.020, near: 0.010, zone: 0.10, nearBy: 0.6, rim: 0.15, lemon: 0.2, hot: [1.5, 1.5, 6, 4] },
      glow: { mix: 0.03, add: 0.05, knee: 2.2, hold: 0.03, tints: ['#ffffff', '#fff6ea', '#ffeedd'] },
      vignette: [0.06, 0.3], tone: 'neutral', white: [1.08, 1.08, 1.10], contrast: 0.18, saturation: 1.06, tame: 0.25, sharpen: 0.25, grain: [0.012, 1.2], airEdges: true,
    },
    cam: { ox: -0.10, oy: 0.080, oz: -0.205, look: 0.025, ahead: 0.05, fov: 38, fovUpright: 50, push: 0.10, widen: 2, rise: 0.5 },
    fx: { room: 1, dust: 110, haze: 0, contact: 0.7, bulbs: { light: 10 }, motes: { light: 0.05 }, puff: { thick: 0.22 } },
  },
  // a macro lens at night: thin focus, round lights, warm beam full of dust
  B: {
    post: {
      dof: { aperture: 0.085, far: 0.050, near: 0.022, zone: 0.15, nearBy: 0.55, rim: 0.35, lemon: 0.55, hot: [1.5, 1.2, 6, 2.6] },
      glow: { mix: 0.04, add: 0.07, knee: 2.4, hold: 0.03, tints: ['#fff1e0', '#ffd9b0', '#ffc08a'] },
      vignette: [0.16, 0.3], tone: 'agx', white: [1.04, 1.03, 1.08], contrast: 0.30, saturation: 1.05, tame: 0.1, sharpen: 0.15, grain: [0.030, 1.4],
      lift: [0.004, 0.004, 0.010], airEdges: 3,
    },
    cam: { ox: -0.125, oy: 0.056, oz: -0.165, look: 0.028, ahead: 0.07, fov: 38, fovUpright: 50, push: 0.14, sway: 0.35, rise: 0.6 },
    fx: { room: 1.2, sky: 1, fill: { color: '#ffc793', power: 0.9, at: [0.30, 0.26, 0.12], fall: 1.4, least: 0.5 }, dust: 320, haze: 0.15, beam: { gather: 1, narrow: 110, reach: 1.3 }, contact: 0.85, bulbs: { light: 20 }, motes: { light: 0.12, forward: 0.8 }, puff: { thick: 0.26 } },
  },
  // the filmer rolling right behind with a fisheye and a light on the camera
  C: {
    post: {
      scale: 1.25, dof: false, fisheye: { angle: 112, shape: 0.35, ring: [0.97, 1.07, 1], fringe: 0.006 },
      glow: { mix: 0.025, add: 0.02, knee: 1.2, hold: 0.04, tints: ['#ffffff', '#f4f2ff', '#e8ecff'] },
      vignette: [0.22, 0.6], tone: 'aces', contrast: 0.1, saturation: 0.88, tame: 0.2, sharpen: 0.5, grain: [0.045, 1.7],
      lift: [0.010, 0.012, 0.016],
    },
    cam: { ox: -0.055, oy: 0.058, oz: -0.125, look: 0.022, ahead: 0.05, fov: 70, fovUpright: 92, sway: 1, widen: 4, bank: 0.10, push: 0.12, turn: 4.2, clear: 0.02, rise: 0.7 },
    fx: { dust: 120, haze: 0, contact: 0.6, motes: { light: 0.03, forward: 0 }, puff: { thick: 0.16, fill: 0.02, color: '#b9a88f' }, lamp: 0, room: 1, sky: 0.8, torch: { at: [0.06, 0.05, 0.015], aim: [-0.02, -0.05, -0.3], power: 0.40, fall: 1.1 } },
  },
};
