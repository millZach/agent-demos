// The face. A crowd of water becomes someone: it takes shape against the light, turns, opens its eyes,
// and a single tear runs down its cheek, gathers under its chin and falls into the dark.
import { join, track, path, pose, smooth, soft, lerp, clamp, lights } from '../film.js'; import { homesOf } from '../homes.js'; import { PrimList } from '../forms.js'; import { God } from '../god.js'; import { runoff } from '../skull.js';
const BIG = .112, S = 310, HS = S * BIG, AT = [256, 146 - S * 1.55, 256], GROW = { base: 0, belly: 0, arms: 0, torso: 0, trail: 1 }, N = 1.25e6;
const POSE = [[0, { headPitch: .20, headYaw: .10, drift: 1.1 }], [4.4, { headPitch: .10, headYaw: -.04, drift: .9 }], [6.2, { headPitch: -.06, headYaw: -.02, drift: .8 }], [8.4, { headPitch: .18, headYaw: .02, drift: .8 }], [12, { headPitch: .24, headYaw: .02, drift: .8 }]];
// the last seconds of the scene before, in its own cells, and the way on from there
const { path: CAM, lead } = join({ s: 150 / S, from: [256, 160 - 150 * 1.10, 256], to: AT }, [[-3.6, -142, 22, 212, 0, 66, 0, 46, 0], [-1.75, -119.5, 69.1, 87.2, 1, 88.2, 1.2, 40, -1]], [[0, -93.2, 37, 38.2, 4.1, 45.9, 7, 36, -3], [2.5, -119.9, 30, 84.3, 2.9, 42, 7.2, 35, -2], [4.6, -72, 36, 146, 0, 40, 6, 33, 0], [6.3, -10, 41, 142, 0, 42, 8, 31, 0], [7.3, 30, 38, 112, 6, 40, 14, 29, 1], [8.8, 34, 22, 112, 6, 24, 14, 30, 2]]);
export const FACE = { lead, pose: { ...POSE[0][1], big: BIG } };
// when the tear wells up, where it is on its way (0..1), how big it is in cells, and when it lets go
const WELL = 6.7, LET = 9.0, WAY = [[WELL, 0], [7.35, .012], [7.62, .15], [7.90, .42], [8.12, .53], [8.42, .82], [8.72, .985], [8.8, 1]], BEAD = [[WELL, .5], [7.3, 1.25], [7.7, 1.45], [8.4, 1.9], [8.8, 2.9], [LET, 3.75], [LET + .15, 3.9]], G = 96;
export const face = {
  name: 'face', len: 10.6, kinds: ['space'], link: { s: 150 / S, from: [256, 160 - 150 * 1.10, 256], to: AT },
  load(k) { const L = new PrimList(), g = new God(); g.scale = S; g.at.set(...AT); L.start(0); g.build(L, { ...pose(POSE, 0), big: BIG }, 0, GROW); k.table = homesOf(L); k.way = runoff(.33, -.105, .14); },
  enter(f, s) {
    f.god.scale = S; f.god.at.set(...AT); f.L.start(0); f.god.build(f.L, { ...pose(POSE, 0), big: BIG }, 25, GROW); f.prims(); f.homes('A', s.table); f.sim.pour(N, 1); f.relax = 14; f.veil = 1; f.rho = 4.15;
    f.U.assign({ absorb: [.034, .0100, .0068], scatter: .0022, scatCol: [.045, .11, .145], skin: [.9, .16, 22, .30], flipB: .4, key: .30, studio: .85, glass: .4, rim: 1, calm: .5, sunCol: [3.8, 3.4, 2.9], amb: [.03, .045, .06], fill: [-.70, .42, .58, .55], sprayK: [2, 1.7, .055, .05], nebAmt: 1.5, mistK: [.010, .8, 5, 0], tension: 3, spray: [.35, 1, .02, .5], glow: .0022 }); f.app.surface.soften = 2;
  },
  tick(f, t, dt, s) {
    const { U, god } = f, wild = 0, eye = track([[5.3, 0], [5.55, .35], [5.75, .15], [6.5, 1]], t); f.L.start(dt); god.build(f.L, { ...pose(POSE, t), big: BIG }, t + 25, GROW); f.prims(); f.fit('A', dt);
    U.assign({ mend: [t > .8 ? 50 : 0, 0], rest: f.rho, bodyK: [lerp(6, 1.6, wild), lerp(80, 45, wild), 1, lerp(12, 3.2, wild)], bodyF: [lerp(20, 30, wild), 4, lerp(1.0, 26, wild), lerp(.05, .035, wild)], homeK: [9, 14, 0, 12], vessel: [1, 0, .32, 1], milk: .2, vein: [.6, .09, 3.0, 1.4], foamGen: [60, 230, .5, 1.3], ripple: .16, rippleScale: 1.6, streak: [3.4, .30, 0, 0], drip: [.35, .12, .5, 1] });
    f.zones([]); const D = s.drop ??= { x: 256, y: 160, z: 256, v: 0, go: 0 };
    if (t > WELL) { const R = track(BEAD, t), c = god.points.head, q = god.points.headQ, W = s.way, at = u => { const x = clamp(u) * (W.length - 1), i = Math.min(W.length - 2, Math.floor(x)), e = x - i, m = (k, j) => lerp(W[i][k][j], W[i + 1][k][j], e), v = c.clone(), n = c.clone(); v.set(m('p', 0), m('p', 1), m('p', 2)).multiplyScalar(HS).applyQuaternion(q).add(c); n.set(m('n', 0), m('n', 1), m('n', 2)).applyQuaternion(q).normalize(); return [v, n]; }; let tail, tw;
      if (t <= LET) { // on the skin, then hanging from it on a neck that gets longer and thinner
        const u = track(WAY, t), hang = smooth(t, 8.62, LET), [p, n] = at(u), b = p.clone().addScaledVector(n, R * lerp(.30, 1.15, hang)); b.y -= .8 * hang * hang * R * .5; const [e, m] = at(u - lerp(.05, .16, smooth(t, 7.35, 7.7)) * (1 - hang)); tail = e.addScaledVector(m, lerp(-.34, .15, hang) * R); tw = lerp(.12, lerp(1.7, .55, smooth(t, 8.8, LET)), hang) * Math.min(1, R / 1.2); D.go = dt > 0 ? lerp(D.go, (b.y - D.y) / dt, .5) : 0; D.x = b.x; D.y = b.y; D.z = b.z; D.v = 6;
      } else { D.v += G * dt; D.y -= D.v * dt; const a = t - LET, w = Math.exp(-a * 3.4); D.go = -D.v; tail = c.clone().set(D.x, D.y + R * (1.5 * Math.exp(-a * 16) + .30 * w * Math.abs(Math.cos(a * 13))), D.z); tw = R * lerp(1, .2, Math.exp(-a * 16)); }
      U.assign({ tear: [D.x, D.y, D.z, R], tail: [tail.x, tail.y, tail.z, tw], tearV: [0, clamp(D.go, -400, 400), 0, .42 * smooth(t, WELL, WELL + .5) * (1 - smooth(t, LET - .1, LET + .35))], weep: t > LET + .06 ? 2 : 1 }); }
    // the last picture is the first one of what comes next: the same drop in the same light
    let k = path(CAM, t); if (t > 7.2) { const u = soft(t, 7.3, 8.75), v = soft(t, LET - .1, 10.3), y = D.y - 160, a = k.map((q, i) => lerp(q, [D.x - 256 + 30, y + 7, D.z - 256 + 72, D.x - 256 - 4, y + 1.5, D.z - 256, 30, 2][i], u)), z = 3.9 / 9; k = a.map((q, i) => lerp(q, [D.x - 256 + 45.5 * z, y + 12 * z, D.z - 256 + 41 * z, D.x - 256, y, D.z - 256, 34, 3][i], v)); } f.view(k, t); f.shake = .5 * Math.max(0, 1 - Math.abs(t - 5.7) * 1.6);
    const e = smooth(t, 9.3, 10.4), mix = (a, b) => a.map((v, i) => lerp(v, b[i], e)); f.sun(lerp(24, 12, e), lerp(9, -5, e)); U.assign({ sunCol: mix([3.8, 3.4, 2.9], [4.0, 2.6, 1.45]), amb: mix([.03, .045, .06], [.02, .03, .045]), fill: mix([-.70, .42, .58, .55], [-.55, .55, .6, .4]), key: lerp(.30, .12, e), rim: lerp(1, .6, e), studio: lerp(.85, .42, e), nebAmt: lerp(1.5, 1.4, e) });
    lights(god, U, { ember: 190, emberR: 6, eyes: eye * 1.25, open: smooth(t, 5.4, 6.5), face: .5 }); U.set('emberSpin', [(f.act.at + t) * .35, .2, .1, .3]);
    f.opts = { tension: true, body: true, fate: true, exposure: track([[0, 1.15], [4, 1.3], [9.3, 1.3], [10.4, 1.2]], t) };
  }
};
