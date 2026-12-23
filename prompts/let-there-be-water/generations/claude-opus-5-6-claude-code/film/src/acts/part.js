// The god opens its arms and the sea opens with them. We dive between the falls, gravity changes its mind, the falls
// climb, and the risen water gathers above the god's hands, is torn apart, and closes again as shapes that have no
// business existing.
import { collar, join, DEEP, Z, R, P, track, path, pose, smooth, soft, lerp, clamp, lights, flash, T } from '../film.js'; import { homesOf } from '../homes.js'; import { PrimList } from '../forms.js'; import { God } from '../god.js'; import { knot, loop, tesseract } from '../shapes.js';
const SEA = 150, FLOOR = 30, S = 96, AT = [256, FLOOR - 2, 96], NG = 3.7e5, NW = 1.16e6, FULL = 4, C = [256, 268, 112], FLIP = 8.4;
const FORM = { low: .04, flare: .30, hair: 1, crown: 0, drift: .8, big: .104 };
const PRAY = { Rx: .042, Ry: 1.27, Rz: .36, Rfx: -.03, Rfy: .93, Rfz: .34, Rpx: -1, Rpy: 0, Rpz: 0, Rc: .03, Rs: .05, Lx: -.042, Ly: 1.27, Lz: .36, Lfx: .03, Lfy: .93, Lfz: .34, Lpx: 1, Lpy: 0, Lpz: 0, Lc: .03, Ls: .05, headPitch: .16 };
const OPEN = { Rx: .66, Ry: 1.42, Rz: .16, Rfx: 1, Rfy: .2, Rfz: .3, Rpx: 0, Rpy: .3, Rpz: 1, Rc: .10, Rs: 1, Lx: -.66, Ly: 1.42, Lz: .16, Lfx: -1, Lfy: .2, Lfz: .3, Lpx: 0, Lpy: .3, Lpz: 1, Lc: .10, Ls: 1, headPitch: -.02 };
const HOLD = { Rx: .57, Ry: 1.93, Rz: .24, Rfx: .30, Rfy: .92, Rfz: .10, Rpx: -.60, Rpy: .36, Rpz: .70, Rc: .20, Rs: 1.25, Lx: -.57, Ly: 1.93, Lz: .24, Lfx: -.30, Lfy: .92, Lfz: .10, Lpx: .60, Lpy: .36, Lpz: .70, Lc: .20, Ls: 1.25, headPitch: -.30 };
const POSE = [[0, PRAY], [.4, PRAY], [2.4, OPEN], [FLIP + .6, OPEN], [11.6, HOLD], [40, HOLD]];
const LINK = { s: 90 / S, from: [232, 50 - 90 * (SEA - AT[1]) / S, 262], to: AT };
const { path: CAM, lead } = join(LINK, [[-1.81, 235.7, -96, 225.7, 40.4, -82.2, 59.3, 50, -3], [-.76, 143.3, -95, 366.2, -10.1, -92.8, 22.1, 43, -2]], [[0, 52.7, 14.7, 329, -1.2, 2.3, -160.1, 38, 0], [1.57, 26.3, 62.9, 326.4, .2, -18.3, -99.9, 44, 0], [3.2, 10, 82, 290, 0, -64, -60, 54, 0], [4.8, -4, -8, 230, 0, -84, -100, 62, 1], [6.4, -12, -96, 150, 4, -68, -150, 68, -2], [8.2, 10, -112, 74, -2, -22, -170, 72, 2], [10, 20, -102, 36, 0, 20, -166, 72, 1], [11.8, 27, -88, 46, 0, 46, -144, 64, 0], [14.2, 22, -76, 58, 0, 62, -144, 57, 0], [16.8, -16, -50, 72, 0, 70, -144, 52, 0], [19.4, -30, -4, 80, 0, 80, -144, 48, 0], [22.4, -78, 58, 64, 0, 90, -144, 45, 0], [25.4, -64, 118, 58, 0, 88, -144, 45, 0], [28.6, 52, 74, 74, 0, 90, -144, 45, 0], [31.4, 44, 88, 40, 0, 102, -144, 42, 0], [34, 0, 108, 8, 0, 108, -144, 38, 0]]);
export const PART = { lead, pose: PRAY, form: FORM, low: (SEA - AT[1]) / S, size: LINK.s, sun: [7, 8], amp: .78 };
const at = new T.Vector3(...C), spin = (t, a = .35, b = .22) => new T.Quaternion().setFromEuler(new T.Euler(t * b, t * a, .2 * Math.sin(t * .4)));
const FORMS = {
  sphere: (L, t) => L.ell(at, new T.Vector3(38, 38, 38).multiplyScalar(1 + .015 * Math.sin(t * 2)), spin(t)),
  cube: (L, t) => L.box(at, new T.Vector3(31, 31, 31), spin(t + 1, .5, .35), 2.5),
  knot: (L, t) => loop(L, knot(at, 32, 14.5, new T.Quaternion().setFromEuler(new T.Euler(.30 * Math.sin(t * .9), .55 * Math.sin(t * .62), t * .5)), { p: 2, w: 3, n: 66 }), 6.6, 1.0),
  gyroid: (L, t) => L.gyroid(at, 44, spin(t, .3, .2), .108 + .006 * Math.sin(t * .8), .60),
  tesseract: (L, t) => tesseract(L, { at, size: 25, xw: t * .75, yz: t * .30, zw: t * .42, q: spin(t, .2, .12), r: 4.6 }),
  world: (L, t) => L.ell(at, new T.Vector3(34, 34, 34).multiplyScalar(1 + .10 * Math.exp(-t * 1.6) * Math.cos(t * 7)), spin(t)),
};
// how much of the water each shape has room for; the rest rains back into the sea
const SHARE = [.80, .80, .24, .38, .35, .60];
// how bright the star in the middle has to be: a full shape is lit through and through, a thin one only from its middle
const LIGHT = [330, 420, 1500, 800, 1300, 420];
const ORDER = [['sphere', 11.8], ['cube', 15.6], ['knot', 19.2], ['gyroid', 22.9], ['tesseract', 26.6], ['world', 31.1]], RIP = [[1, 0, 0], [.95, .30, 0], [.68, .26, .69], [.95, .1, .3], [.36, .22, .91], [0, 0, 1]];
export const part = {
  name: 'part', len: 34, kinds: ['sea', 'gap'], link: LINK,
  load(k) { const L = new PrimList(), g = new God(); g.scale = S; g.at.set(...AT); L.start(0); g.build(L, { ...pose(POSE, 5), ...FORM }, 0); k.body = homesOf(L); for (const n in FORMS) { L.start(0); FORMS[n](L, n === 'tesseract' ? .2 : 0); k[n] = homesOf(L); } },
  enter(f, s) {
    f.god.scale = S; f.god.at.set(...AT); f.homes('A', s.body); f.sim.park(NG, 0, NW); f.app.sea.gust(100, 130, .9); f.U.set('seaAmp', PART.amp); s.phase = f.old ? f.phase : 0; f.sun(7, 8); s.fall = 0; f.relax = 8;
    f.U.assign({ thin: 80, turns: 5, mend: [40, 0], still: .5, vort: 3, visc: 1.5, seaIn: 1, seaY: SEA, air: 1, wake: 14, steep: .6, fate: 1, ...DEEP, skin: [1.0, .16, 24, .30], flipB: .4, key: .14, studio: .10, rim: .5, calm: .6, sunCol: [4.0, 2.7, 1.6], amb: [.11, .15, .20], fill: [-.4, .6, .7, .3], haze: [.0006, .04, 0, 1 / 6400], shutter: .014, mistK: [.016, .55, 9, 0], sprayK: [5, 2.8, .075, .10], sink: [.2, .7, 24, .7], deepCol: [.004, .022, .028], rise: [1e-6, 6, 10, .1], spray: [.8, 1, .02, 1], ripple: .16, rippleScale: 2, streak: [3, .3, 0, 0] });
  },
  tick(f, t, dt, s) {
    const { U, god } = f, open = soft(t, .5, 3.6), flip = smooth(t, FLIP, FLIP + 2.2), slow = track([[FLIP - .5, 1], [FLIP + .3, .42], [FLIP + 1.8, .42], [FLIP + 2.8, 1]], t), g = lerp(-74, 66, flip), shut = soft(t, 19.7, 22.6); s.w = (s.w ?? 0) + dt * slow;
    // the pattern on the walls runs as fast as the water in front of them: down, to a halt, and up again
    s.speed = lerp(s.speed ?? 60, lerp(62, -62, smooth(t, FLIP + .1, FLIP + 2.2)), 1 - Math.exp(-dt * 6)); s.fall += s.speed * dt * slow; U.set('falls', [s.fall, smooth(t, 2.2, 3.6) * (1 - shut), 6, -s.speed]);
    f.L.start(dt * slow); god.build(f.L, { ...pose(POSE, t), ...FORM }, s.w + s.phase);
    // which shape the risen water is being folded into
    let k = -1; ORDER.forEach(([, a], i) => { if (t >= a) k = i; }); f.M.start(dt * slow); if (k >= 0) { const [n, a] = ORDER[k]; FORMS[n](f.M, t - a + (n === 'tesseract' ? .2 : 0)); if (s.k !== k) { s.k = k; s.since = t; f.homes('B', s[n]); f.sim.carry(k ? [0, 2] : [0], k ? [C[0] - 62, C[1] - 60, C[2] - 62] : [176, 30, 30], k ? [124, 112, 124] : [160, 286, 330]); f.M.was = -1; } } f.prims();
    f.rho = FULL; const since = t - (s.since ?? t), melt = k > 0 ? 1 - smooth(since, .3, 1.5) : 0, rip = k > 0 && k < 5 && since < .34;
    U.assign({ gapA: [256, 266, FLOOR, 46 * open * (1 - shut)], gapB: [0, 1, 285, .8], grav: [0, k >= 0 ? g * (1 - smooth(t, 11.8, 14)) : g, 0], kill: [FLOOR + 3, 2.4, 460, .02], rest: FULL, vessel: [1, k >= 0 && since > 1.1 ? 1 : 0, .32, 1], bodyK: [5, 100, .8, 10], bodyF: [30, 6, 1.4, .06], homeK: [8, 14, lerp(12, 40, melt), 10], shapeK: [5, 130, .8, lerp(11, 7, melt)], shapeF: [16, 0, lerp(1.2, 6, melt), .05], flowB: [Math.sin(t * .5), .3, Math.cos(t * .5), 0], fly: [3.4, 40, .5, 10], drip: [.10, .15, .5, 1], milk: lerp(.4, .03, smooth(t, 11.4, 13.6)), ripple: lerp(.16, .055, smooth(t, 11.4, 13.6)), calm: lerp(.6, .9, smooth(t, 11.4, 13.6)), vein: [.2, .12, 3, 1.4], fade: k >= 1 ? 1.3 * smooth(since, .8, 1.5) : k === 0 ? .7 * smooth(since, 1.8, 2.8) : 0, foamGen: [60, 230, lerp(1.0, .10, smooth(t, 10.5, 13)), lerp(.9, 2, smooth(t, 10.5, 13))], tension: k >= 0 ? 4 : 0, glow: .004, thin: Math.round(lerp(210, 80, smooth(t, FLIP + 2, FLIP + 4))), absorb: [.092, .0265, .0175].map((v, i) => lerp(v, [.074, .0200, .0135][i], smooth(t, 11, 13.6))), scatter: .0030, flowDir: [0, -1, 0, 0] });
    U.assign({ lace: 1 - smooth(t, 11, 13), sink: [.2, .7, 24, f.short('A') ? -.6 : k >= 0 ? 1 : .7] }); U.set('mend', [40, k >= 0 && since > 1.2 ? 40 : 0]); const sp = []; if (t > 2 && t < FLIP) sp.push(P.rim(SEA - 1, 5, 2, 4, [0, -14, 0], 7, .55 * smooth(t, 2, 3.6), 0, .36, 6)); if (t > FLIP + .9 && t < 11.8) sp.push(P.rim(FLOOR + 6, 6, 4, 3, [0, 30, 0], 12, .8, 0, .32, 6)); f.springs(sp); { const c = path(CAM, t); U.set('maw', t > 3 && t < 12 ? [c[0] + 256, c[1] + 160, c[2] + 256, 24] : [0, 0, 0, 0]); }
    f.rules(k < 0 ? [] : rip ? [R.all(2, 0, 90)] : [R.share(0, 2, k ? 14 : 5 * smooth(t, 11.8, 13), SHARE[k])]); const zs = []; if (t > 10.2 && t < 13.6) zs.push(Z.vortex([C[0], 226, C[2]], 60, [0, 1, 0], 40, { power: -.3, inflow: -50, reach: 5, high: 260 })); if (k > 0 && k < 5 && since < .2) zs.push(Z.part(C, 40, RIP[k], 1300, -1e4, -9999, 130)); f.zones(zs);
    U.assign({ well: [...C, t > 10.4 && k < 1 ? 130 : 0], wellR: 40, lucid: [...C, 66 * smooth(t, 11.6, 13.4)] });
    collar(f, SEA, .07 * (1 - smooth(t, .15, 1.1)), pose(POSE, t).turn ?? 0, 14);
    lights(god, U, { ember: 130 * (1 - smooth(t, 11.5, 12.1)), emberR: 3.4, eyes: 1.3, open: 1, hand: .12, face: .22 }); if (t > 12.1) { const c = soft(t, 31.6, 33.8), want = k < 0 ? 0 : LIGHT[k]; s.lit = lerp(s.lit ?? 0, want, 1 - Math.exp(-dt * 3)); U.assign({ ember: [...C, s.lit * smooth(t, 12.1, 13.2) * (1 + (rip ? 1.4 : 0)) + 3000 * c * c], emberR: Math.max(lerp(5.4, 9, c), track([[12.1, 4], [13.1, 14], [14.6, 5.4]], t)), bare: smooth(t, 12.1, 12.7) * (1 + smooth(t, 12.3, 13) * (1 - smooth(t, 14, 15))), glow: .0018 }); } U.set('emberSpin', [(f.act.at + t) * .35, .2, .1, .3]);
    f.opts = { tension: true, body: true, shape: k >= 0, fate: true, eddy: true, slow, samples: t > 2 && t < 12 ? 3 : 1, exposure: track([[0, .95], [6, 1.15], [10, 1.1], [13, .95], [33, .95], [33.6, 2], [34, 3]], t), flash: flash(t, 34, .8, 5, 40) }; f.view(path(CAM, t), t); f.shake = .4 * smooth(t, .5, 1.4) * (1 - smooth(t, 3.4, 5.4)) + (rip ? .25 : 0);
  }
};
