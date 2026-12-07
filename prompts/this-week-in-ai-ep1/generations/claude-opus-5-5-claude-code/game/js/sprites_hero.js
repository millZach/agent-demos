// sprites_hero.js — the hero (~68 px tall): commando in a hoodie + headset, cursor-bolt blaster.
(function (G) {
  'use strict';
  const M = { HOOD: 0, PANTS: 1, BOOT: 2, SKIN: 3, SET: 4, GUN: 5, GLOW: 6, OL: 7, EYE: 8, HAIR: 9, STR: 10, VEST: 11, HOOD2: 12, PANTS2: 13, BOOT2: 14 };
  const RAMPS = [];
  RAMPS[M.HOOD] = ['#4a1714', '#8f3318', '#d4622a', '#f4913d', '#ffc977'];
  RAMPS[M.PANTS] = ['#2e2618', '#5c4c32', '#8a7450', '#b49c70'];
  RAMPS[M.BOOT] = ['#0d0c14', '#1d1b2a', '#34314a', '#5a5678'];
  RAMPS[M.SKIN] = ['#5e3324', '#a8613f', '#dd9a70', '#f7c8a0'];
  RAMPS[M.SET] = ['#0f0f17', '#22253a', '#3f4562', '#6f7aa3'];
  RAMPS[M.GUN] = ['#121320', '#2a2f48', '#4a5478', '#8796c8', '#c8d4f4'];
  RAMPS[M.GLOW] = ['#1a7fa8', '#3ad8ff', '#c4f8ff'];
  RAMPS[M.OL] = ['#0b0812'];
  RAMPS[M.EYE] = ['#120c18', '#ffffff'];
  RAMPS[M.HAIR] = ['#1c1220', '#3a2430', '#5a3a40'];
  RAMPS[M.STR] = ['#9a96b0', '#e8e6f4'];
  RAMPS[M.VEST] = ['#1b1d14', '#30331f', '#4a4e2e', '#686e40'];
  RAMPS[M.HOOD2] = RAMPS[M.HOOD]; RAMPS[M.PANTS2] = RAMPS[M.PANTS]; RAMPS[M.BOOT2] = RAMPS[M.BOOT];
  G.HERO_RAMPS = RAMPS;

  const W = 86, H = 80, CX = 36, FEET = 77;
  // legs: f = near leg, b = far leg: [kneeX, kneeY, footX, footY] relative to the hip. bob shifts the hip.
  const LEGS = {
    stand: { f: [3, 13, 5, 24], b: [-3, 13, -5, 24], bob: 0 },
    run0: { f: [7, 11, 12, 23], b: [-5, 12, -12, 21], bob: 1, lean: 2 },   // contact
    run1: { f: [3, 12, 1, 24], b: [3, 8, -6, 15], bob: 0, lean: 2 },        // passing
    run2: { f: [-3, 12, -10, 21], b: [9, 7, 12, 16], bob: -2, lean: 3 },    // push-off
    run3: { f: [-5, 12, -12, 21], b: [7, 11, 12, 23], bob: 1, lean: 2 },
    run4: { f: [3, 8, -6, 15], b: [3, 12, 1, 24], bob: 0, lean: 2 },
    run5: { f: [9, 7, 12, 16], b: [-3, 12, -10, 21], bob: -2, lean: 3 },
    jump: { f: [9, 4, 6, 13], b: [2, 9, -7, 13], bob: -7, lean: 1 },          // legs tucked
    fall: { f: [5, 12, 9, 24], b: [-4, 12, -9, 23], bob: -1, lean: 0 },       // legs down, reaching
    land: { f: [10, 6, 10, 17], b: [-4, 8, -10, 17], bob: 7, lean: 3, squash: 1 }, // crouch squash
  };
  G.HERO_POSES = Object.keys(LEGS);

  function rot(px, py, ox, oy, a) {
    const c = Math.cos(a), s = Math.sin(a), x = px - ox, y = py - oy;
    return [ox + x * c - y * s, oy + x * s + y * c];
  }
  function aimAng(aim) { return aim === 0 ? 0 : aim === 1 ? -Math.PI / 4 : -Math.PI / 2; }

  function geom(legKey, aim) {
    const L = LEGS[legKey];
    const hy = FEET - 27 + L.bob, hx = CX, lean = L.lean || 0, sq = L.squash ? 2 : 0;
    const sy = hy - 21 + sq * 2; // shoulder line (squash compresses the torso)
    const gx = hx + 6 + lean, gy = sy + 7; // grip pivot
    return { L, hx, hy, lean, sq, sy, gx, gy, ang: aimAng(aim) };
  }

  function drawHero(legKey, aim) {
    const p = new G.Pix(W, H), g0 = geom(legKey, aim), L = g0.L;
    const { hx, hy, lean, sq, sy, gx, gy, ang } = g0;
    const leg = (spec, mat, bmat, tone) => {
      const kx = hx + spec[0], ky = hy + spec[1], fx = hx + spec[2], fy = hy + spec[3];
      p.capsule(hx + (mat === M.PANTS ? 2 : -2), hy, kx, ky, 4.6, mat, tone, 4.2);
      p.capsule(kx, ky, fx, fy - 2, 4.2, mat, tone, 3.6);
      // boot: chunky, toe forward
      p.poly([[fx - 5, fy - 4], [fx + 3, fy - 4], [fx + 7, fy], [fx + 7, fy + 3], [fx - 5, fy + 3]], bmat, 2);
      p.rect(fx - 5, fy + 2, 12, 1, bmat, 0);
    };
    leg(L.b, M.PANTS2, M.BOOT2, 1);
    // support arm behind the torso
    const g = (x, y) => rot(gx + x, gy + y, gx, gy, ang);
    const sup = g(12, 1);
    p.capsule(hx - 6 + lean, sy + 3, sup[0], sup[1], 3.2, M.HOOD2, 1, 2.8);
    // torso (hoodie)
    const T = (x, y) => [hx + x + lean * (1 - (y + 21) / 21 * 0) , hy + y];
    p.poly([[hx - 10 + lean, sy], [hx + 8 + lean, sy - 1], [hx + 12 + lean * 0.5, sy + 9], [hx + 10, hy + 1], [hx - 10, hy + 1], [hx - 12 + lean * 0.5, sy + 9]].map(q => [q[0] + (sq ? 2 : 0) * Math.sign(q[0] - hx), q[1]]), M.HOOD, 2);
    if (sq) p.poly([[hx - 12, hy - 8], [hx + 12, hy - 8], [hx + 12, hy + 1], [hx - 12, hy + 1]], M.HOOD, 2);
    // vest strap + chest pouch, belt
    p.poly([[hx - 5 + lean, sy + 1], [hx - 2 + lean, sy + 1], [hx + 7, hy - 4], [hx + 4, hy - 3]], M.VEST, 2);
    p.rect(hx - 3 + lean, sy + 6, 6, 5, M.VEST, 2);
    p.rect(hx - 10, hy - 3, 21, 3, M.VEST, 1);
    p.rect(hx + 2, hy - 3, 3, 3, M.GUN, 3);
    // head: hood + face
    const cx = hx + 1 + lean, cy = sy - 11 + (sq ? 1 : 0);
    p.ellipse(cx - 1, cy, 11, 10.5, M.HOOD, 2);
    p.poly([[cx - 11, cy + 2], [cx - 13, cy + 9], [cx - 6, cy + 11]], M.HOOD, 2); // hood drape at the back
    p.ellipse(cx + 5, cy + 2, 6.2, 7.6, M.SKIN, 2);
    p.poly([[cx, cy - 6], [cx + 10, cy - 7], [cx + 11, cy - 3], [cx + 6, cy - 2], [cx + 2, cy - 3]], M.HAIR, 1);
    leg(L.f, M.PANTS, M.BOOT, 2);
    p.shade({ hl: 1, sh: 2, mats: new Set([M.HOOD, M.HOOD2, M.PANTS, M.PANTS2, M.SKIN, M.VEST, M.BOOT, M.BOOT2]) });
    // hood inner rim around the face
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
      if (p.getM(x, y) !== M.HOOD || y > cy + 10) continue;
      if (p.getM(x + 1, y) === M.SKIN || p.getM(x, y + 1) === M.SKIN || p.getM(x + 1, y + 1) === M.SKIN || p.getM(x + 1, y) === M.HAIR || p.getM(x, y + 1) === M.HAIR) p.setT(x, y, 1);
    }
    // face
    p.rect(cx + 7, cy, 2, 3, M.EYE, 0); p.set(cx + 8, cy, M.EYE, 1);
    p.rect(cx + 6, cy - 2, 4, 1, M.HAIR, 0);
    p.lock = new Set([M.SKIN]); p.toneLine(cx + 10, cy + 2, cx + 10, cy + 4, 1); p.toneLine(cx + 3, cy + 7, cx + 6, cy + 8, 1); p.lock = null;
    p.rect(cx + 8, cy + 6, 3, 1, M.SKIN, 0);
    // headset: band, earcup with LED, mic boom
    p.capsule(cx - 9, cy - 1, cx - 4, cy - 10, 1.4, M.SET, 2);
    p.capsule(cx - 4, cy - 10, cx + 4, cy - 10, 1.4, M.SET, 2);
    p.ellipse(cx - 2, cy + 2, 3.8, 4.6, M.SET, 2);
    p.rect(cx - 4, cy + 1, 1, 3, M.SET, 3);
    p.rect(cx - 2, cy + 1, 2, 2, M.GLOW, 2);
    p.line(cx + 1, cy + 5, cx + 7, cy + 8, M.SET, 1);
    p.rect(cx + 8, cy + 8, 2, 1, M.GLOW, 1);
    // hoodie strings
    p.line(cx + 2, cy + 10, cx + 2, cy + 15, M.STR, 1);
    p.line(cx + 5, cy + 10, cx + 5, cy + 14, M.STR, 0);
    // gun
    p.poly([g(-6, -5), g(14, -6), g(15, -4), g(22, -4), g(22, 2), g(14, 2), g(11, 4), g(3, 4), g(2, 10), g(-2, 10), g(-6, 3)], M.GUN, 2);
    p.poly([g(-4, -5), g(13, -6), g(13, -4), g(-4, -3)], M.GUN, 3);
    p.poly([g(1, -2), g(13, -2), g(13, 1), g(1, 1)], M.GLOW, 1);
    p.poly([g(4, -1), g(11, -1), g(11, 0), g(4, 0)], M.GLOW, 2);
    p.poly([g(20, -4.5), g(25, -4.5), g(25, 2.5), g(20, 2.5)], M.GUN, 1);
    p.poly([g(-10, -3), g(-5, -4), g(-5, 2), g(-9, 3)], M.GUN, 1); // stock
    // front arm (trigger hand) + support hand
    const hand = g(1, 2);
    p.capsule(hx + 1 + lean, sy + 2, hand[0], hand[1], 3.4, M.HOOD, 3, 3);
    p.ellipse(hand[0], hand[1], 2.4, 2.4, M.SKIN, 2);
    p.ellipse(sup[0], sup[1] + 1, 2.2, 2.2, M.SKIN, 2);
    p.outline(M.OL, 0);
    p.cleanup();
    const muzzle = g(27, -1);
    return { pix: p, muzzle: [muzzle[0] - CX, muzzle[1] - FEET] };
  }

  G.buildHeroSprites = function () {
    const out = {};
    for (const k of Object.keys(LEGS)) for (let aim = 0; aim < 3; aim++) {
      const r = drawHero(k, aim);
      out[k + aim] = { R: r.pix.toCanvas(RAMPS), L: r.pix.flipX().toCanvas(RAMPS), FR: r.pix.toCanvas(RAMPS, [255, 255, 255]), FL: r.pix.flipX().toCanvas(RAMPS, [255, 255, 255]), muzzle: r.muzzle };
    }
    out.W = W; out.H = H; out.CX = CX; out.FEET = FEET;
    return out;
  };
  // muzzle offset (relative to feet anchor, facing right) — usable by the sim without canvas
  G.heroMuzzle = function (legKey, aim) {
    const g0 = geom(legKey || 'stand', aim), m = rot(g0.gx + 27, g0.gy - 1, g0.gx, g0.gy, g0.ang);
    return [m[0] - CX, m[1] - FEET];
  };
})(typeof window !== 'undefined' ? window.G : global.G);
