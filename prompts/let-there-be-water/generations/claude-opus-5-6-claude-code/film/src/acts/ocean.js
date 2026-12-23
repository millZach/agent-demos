// The drop lands on nothing, and where it lands there is a sea. It runs out to every horizon, air and light follow it,
// and the god stands up out of the water.
import { collar, curtains, DEEP, Z, R, P, track, path, pose, smooth, soft, lerp, clamp, lights, rest } from '../film.js'; import { homesOf } from '../homes.js'; import { PrimList } from '../forms.js'; import { God } from '../god.js'; import { ball } from '../seed.js'; import { WAVE } from './wave.js';
const S = 165, SEA = 60, HIT = 1.55, X = 256, ZZ = 256, G = 74, Y0 = SEA + .5 * G * HIT * HIT, N = 1.46e6;
const FORM = { low: .62, flare: .30, hair: 1, crown: 1, drift: .9 };
const LOW = { Rx: .42, Ry: .98, Rz: .22, Rfx: .2, Rfy: -.9, Rfz: .3, Rpx: -.5, Rpy: .1, Rpz: .8, Rc: .3, Rs: .4, Lx: -.42, Ly: .98, Lz: .22, Lfx: -.2, Lfy: -.9, Lfz: .3, Lpx: .5, Lpy: .1, Lpz: .8, Lc: .3, Ls: .4, headPitch: .34 };
const WIDE = { Rx: .62, Ry: 1.40, Rz: .24, Rfx: .8, Rfy: .3, Rfz: .5, Rpx: -.2, Rpy: .9, Rpz: .3, Rc: .22, Rs: .9, Lx: -.62, Ly: 1.40, Lz: .24, Lfx: -.8, Lfy: .3, Lfz: .5, Lpx: .2, Lpy: .9, Lpz: .3, Lc: .22, Ls: .9, headPitch: -.06 };
const POSE = [[7, LOW], [12, LOW], [16, WIDE], [17.8, { ...WIDE, headPitch: .06 }], [20.7, WAVE.pose]];
const CAM = [[0, 10, 60, 62, 0, 44, 0, 34, 3], [1.23, 69.6, -15.2, 83.9, -2.2, -74.7, 1.3, 36.8, 3], [1.53, 53.3, -65.1, 85.1, -2.7, -105.1, 2.4, 35.4, 1], [3.37, 61.3, -16.7, 166.8, -.3, -81.4, -20, 38.9, -1], [5.3, 18, -80, 300, 0, -70, -60, 44, 0], [8, -30, -91, 330, 0, -66, -20, 42, 0], [11.4, -96, -90, 268, 0, -14, -20, 46, 1], [15, -150, -84, 190, 0, 14, -20, 50, 0], ...WAVE.lead.map(([t, ...k]) => [21 + t, ...k])];
export const ocean = {
  name: 'ocean', len: 21, kinds: ['space', 'sea'],
  load(k) { const L = new PrimList(), g = new God(); g.scale = S; g.at.set(X, SEA - S * .88, 236); L.start(0); g.build(L, { ...pose(POSE, 18), ...FORM }, 0); k.table = homesOf(L); },
  enter(f, s) {
    const w = ball([X, Y0, ZZ], 9, { rest: 5 }), n0 = w.p.length / 4; f.seed(w); f.god.scale = S; f.homes('A', s.table); f.sim.park(N, 0, 3.4e5, n0); f.rho = 4.2;
    f.app.sea.gust(100, 130, .9); f.U.assign({ seaY: SEA, grav: [0, -G, 0], fate: 1, kill: [-30, 2.5, 700, .10], ...DEEP, vessel: [1, 0, .32, 1], skin: [1.3, .15, 26, .30], flipB: .4, key: .12, studio: .35, rim: .6, calm: .6, sunCol: [4.0, 2.6, 1.45], fill: [-.55, .55, .6, .4], tension: 6, nebAmt: 1.4, shutter: .014, turns: 5, thin: 40, mistK: [.010, .6, 7, 1], sprayK: [4, 2.6, .075, .10], sink: [.3, .8, 26, -.8] });
  },
  tick(f, t, dt, s) {
    const { U, god } = f, day = soft(t, 3.0, 9.5), el = track([[0, -5], [3, -4], [9, 2.6], [21, 8]], t), on = t >= HIT, last = soft(t, 17.6, 20.9); f.sun(track([[0, 12], [9, 10.5], [21, 3]], t), el);
    U.assign({ seaIn: on ? 1 : 0, seaEdge: on ? track([[HIT, 1], [HIT + .35, 34], [HIT + 1.2, 170], [HIT + 2.2, 700], [HIT + 3.4, 5000], [HIT + 5, 60000]], t) : 0, seaC: [X, ZZ, lerp(7, 60, smooth(t, HIT, 4.4)), lerp(2.2, 14, smooth(t, HIT + .7, HIT + 2.4)) * Math.exp(-Math.max(0, t - 3.9) * .7)], air: day, amb: [lerp(.02, .10, day), lerp(.03, .13, day), lerp(.045, .19, day)], haze: [.0016 * day, .05, 0, day / 5200], spray: [.8, smooth(t, HIT - .2, HIT) * (1 - smooth(t, 17.2, 19.8)), .02, 1], wake: 18 });
    // towards the end the swell grows, and it is the swell of the scene that follows
    { const e = WAVE.lead[WAVE.lead.length - 2]; f.grow(lerp(1, WAVE.size, last), e[1] + 256, e[3] + 256); U.set('seaAmp', smooth(t, 2.2, 6) * lerp(.889, WAVE.size, last)); }
    { const k = smooth(t, .1, 1.1), y = SEA + .5 * G * (HIT * HIT - t * t), R = 9; U.assign(on ? { weep: 0 } : { tear: [X, y, ZZ, R], tail: [X, y + R * k * (.10 + .07 * Math.sin(t * 9)), ZZ, R], tearV: [0, -G * t, 0, 0], weep: 2 }); }
    if (on && !s.hit) { s.hit = true; } const c = [X, SEA + 1.5, ZZ], q = t - HIT, sp = [];
    if (q > 0 && q < .17) sp.push(P.ring(c, 8 + q * 60, 1.1, 1.0, [0, 92 - 150 * q, 0], 3.5, .07, 0, 0, 0, 34)); if (q > .42 && q < .72) sp.push(P.disc([X, SEA + 2, ZZ], 3.6, 1.5, [0, 92, 0], 3, .016, 0, 0));
    if (q > .5 && q < 3) sp.push(P.ring([X, SEA + 8, ZZ], Math.min(track([[HIT + .35, 34], [HIT + 1.2, 170], [HIT + 2.2, 700]], t), 240), 5, 3, [0, 24, 0], 13, .5, 0, .7, 0, 46));
    const up = soft(t, 5.8, 12.2); if (t > 5.2) {
      god.at.set(X, SEA - S * (lerp(2.36, .88, up) + (WAVE.low - .88) * last), 236); f.L.start(dt); god.build(f.L, { ...pose(POSE, t), ...FORM, flare: lerp(FORM.flare, WAVE.form.flare, last), drift: lerp(FORM.drift, WAVE.form.drift, last), big: lerp(.098, WAVE.form.big, last) }, t); f.prims(); f.fit('A', dt, { lo: 3.6 }); const out = 1 - smooth(t, 11.5, 14.5);
      if (t < 12.6 && t > 6) { const h = clamp((god.at.y + S * 1.5 - SEA) / 60, 0, 1); sp.push(P.ring([X, SEA + 2, 236], 26 + 14 * h, 9, 2, [0, 30, 0], 16, .16 * smooth(t, 6, 7.5) * (1 - smooth(t, 11.4, 12.6)), 0, .6, 0, 18)); }
      U.assign({ rest: f.rho, mend: [lerp(3, 40, smooth(t, 9, 13)), 0], still: .5, rise: [9 * (1 - smooth(t, 10, 13)) + 1e-6, 4, 14, .25], bodyK: [5, 110, .8, 9], bodyF: [lerp(30, 44, out), 10, lerp(1.2, 3, out), .05], homeK: [8, 14, 0, 12], drip: [(6 + 6 * out) * (1 - smooth(t, 16.6, 18)), .14, .32, 1], fade: 3 * smooth(t, 19.2, 20.4), milk: .55, vein: [.35, .12, 2.8, 1.3], foamGen: [50, 200, 1, 1.1], glow: .004 * up, ripple: .28, rippleScale: 2.0, streak: [3, .3, 0, 0] });
      collar(f, SEA, .095 * smooth(t, 9.6, 13.2), pose(POSE, t).turn ?? 0);
      lights(god, U, { ember: 90 * smooth(t, 8, 12), emberR: 4.5, eyes: 1.1 * smooth(t, 11.5, 13), open: 1 }); U.set('emberSpin', [(f.act.at + t) * .35, .2, .1, .3]);
    } else U.assign({ rest: 5, rise: [0, 0, 0, 0], milk: 0, ember: [0, 0, 0, 0], eyes: [0, 0, 0, 0] });
    // clear as glass where it is one drop, dark as a sea where it is a sea
    { const k = smooth(t, 1.9, 4.2); U.assign({ absorb: [lerp(.012, .062, k), lerp(.0038, .0185, k), lerp(.0024, .0125, k)], scatter: lerp(.0006, .0036, k), glass: lerp(.4, 0, k), studio: lerp(.42, lerp(.35, .10, day), k), heave: [X, 236, 40, 17 * smooth(t, 5.4, 7.3) * (1 - smooth(t, 8, 10.4))] }); }
    if (t > 8.6) sp.push(...curtains(god, .055 * smooth(t, 8.6, 10) * (1 - .7 * smooth(t, 13, 16)) * (1 - smooth(t, 16.8, 18)), { gap: 5 }));
    f.springs(sp); f.zones([]); f.opts = { tension: true, body: t > 5.2, fate: true, sea: on, exposure: track([[0, 1.2], [HIT, 1.25], [5, 1.25], [9, .92], [21, .85]], t) };
    { let k = path(CAM, t); if (t < 2.4) { // the lens falls with the drop and looks at it until it lands; its own fall ends more softly than the drop's
      const fall = q => SEA + .5 * G * HIT * HIT - .5 * G * clamp(q, 0, HIT) ** 2 - 160, mean = w => [-3, -2, -1, 0, 1, 2, 3].reduce((m, i) => m + .125 * (1 + Math.cos(Math.PI * i / 4)) * fall(t + i * w), 0), u = soft(t, 0, 1.6), y = lerp(fall(t), mean(.12), soft(t, .2, .9)), look = lerp(fall(t), mean(.05), soft(t, .2, .6));
      const a = [lerp(45.5, 31, u), y + lerp(12, 15.5, u), lerp(41, 53, u), 0, look, 0, lerp(34, 36, u), 3], b = soft(t, .9, 2.1), c = soft(t, 1.45, 2.4); k = k.map((v, i) => lerp(a[i], v, i > 2 && i < 6 ? c : b)); } f.view(k, t); } f.shake = q > 0 ? .7 * Math.exp(-q * 1.6) : 0;
  }
};
