"""The insert between day and night (3.80 s, own clock u): the sock stays on the line, the light goes, the wind grows. Called by sock_bake.py (i).
  blender -b -t 1 -P sock_bake.py -- i <i.npz> [key=value ...]
Starts from cloth(14.20) with its speed, the rope stands still at its place of 14.20. The last state goes to <i>_state.npz: part a goes on from it (from=14.2 state=...)."""
import math
import numpy as np
import line_move as line
from curve import Curve
from sock_bake import CS, RS, N, SUB, H, ROOT, QUARTER, OPEN, SOCK_X, T4, Cloth, Flown, Pin, fine, rope_at, waves, weather, s5, boards, steer
from flight import rot
import wool
CUT, D = 14.2, 3.8


def start(t=CUT):
    """Points, speeds and pin at t, found back from the finished table."""
    import sock_move as sm
    old = getattr(sm, 'day', sm.cloth); inv = Flown().inv
    K = [inv @ old(t + k / 60) for k in (-1, 0, 1)]
    B = np.linalg.inv(T4((0, -.0020, -.018), QUARTER)); A = []
    M = [np.asarray((sm._pin_day if hasattr(sm, '_pin_day') else lambda q: sm.pins(q)[0][1])(t + k / 60)) for k in (-1, 0, 1)]
    for m in M:
        R = (m @ B)[:3, :3]                                              # = Rx Rz Ry
        z = -math.asin(max(-1, min(1, R[0, 1]))); A.append(np.degrees([math.atan2(R[2, 1], R[1, 1]), z, math.atan2(R[0, 2], R[0, 0])]))
    A = np.array(A); v, ac = (A[2] - A[0]) * 30, (A[2] - 2 * A[1] + A[0]) * 3600
    st = ((2.3, .30), (5.2, .22), (4.6, .25)); lim = np.array([42., 8., 6.])
    g = np.array([A[1][k] + (ac[k] + 2 * z * 2 * math.pi * f * v[k]) / (2 * math.pi * f) ** 2 for k, (f, z) in enumerate(st)])
    g = lim * np.arctanh(np.clip(g / lim, -.98, .98))
    f = np.array([(g[1] * 9 + g[2] * 7) / 130., .45 * math.tan(math.radians(np.clip(g[0] / .5, -80, 80))), -.45])
    return K[1], (K[2] - K[0]) * 30, A[1], v, f, M[1]


def led0():
    """The points the old pin holds (as in part a)."""
    X = wool.grid(); v_ = np.repeat(np.arange(RS + 1) / RS, CS)
    P = (X - X[v_ < 1e-9].mean(0)) * np.array([-1, -1, 1.]) + np.array([0, -.0125, .002])
    return (np.abs(P[:, 0]) < .009) & (P[:, 2] > -.022), P


def part_i(out, a):
    P, V, pa, pv, pf, M = start()
    led, P0 = led0()
    print('pin angles', pa.round(2), 'speed', pv.round(1), 'pull', pf.round(2), 'points held', int(led.sum()))
    x = SOCK_X + float(line.travel(CUT))
    C = Cloth(P, V, more=4, other=P0, stiff=6.); C.w[led] = 0
    pin = Pin(T4((0, -.0020, -.018), QUARTER)); pin.a, pin.v, pin.f, C.pull = pa.copy(), pv.copy(), pf.copy(), pf.copy()
    M = pin.at(x, CUT); loc = (P[led] - M[:3, 3]) @ M[:3, :3]
    U0, ro0 = weather(CUT, x); k = s5(13.7, 14.5, CUT); dr = np.array([-.25, -1., .10]) * (1 - k) + np.array([-.60, -.80, .16]) * k
    y0, z0 = line.strand(np.array([x]), -.6, CUT); rp = rope_at(x, CUT); rp[9] = rp[10] = 0.
    num = lambda n, d: [float(q) for q in a.get(n, d).split(',')]
    tb = num('tb', '0,.45,1.2,2.0,2.7,3.3,3.8')
    base = Curve(tb, [[q] for q in num('base', '1,.44,.42,.46,.60,.82,1')], v1=np.zeros(1)); amp = Curve(tb, [[q] for q in num('amp', '0,.16,.20,.24,.30,.26,0')], v1=np.zeros(1)); rough = Curve(tb, [[q] for q in num('rough', '1,.35,.3,.35,.5,.75,1')], v1=np.zeros(1))
    f0, f1, p0 = num('hz', '.80,.95,.0')
    print('wind at the cut', round(U0, 2), round(ro0, 2), 'direction', dr.round(2))
    seq, pins, Ts = [C.P.copy()], [M.copy()], [0.]; info = []; one = lambda q, u: float(np.ravel(q(u))[0])
    frames = round(float(a.get('len', D)) * 60)
    for f in range(frames):
        for s in range(SUB):
            u = (f * SUB + s + 1) * H; ta, tb_ = CUT + u, CUT - D + u; b = s5(0., .35, u)                 # two clocks for the ripples: goes on as before, ends as part a begins
            pin.step(C.pull if u > .02 else pf, 0.); M = pin.at(x, CUT); C.lead[led] = loc @ M[:3, :3].T + M[:3, 3]
            def air_(t):
                ph = C.P - np.array([x, -.75, 8.9]) + np.array([t * 1.7, t * 1.1, 0]); return 1 + .12 * math.sin(t * 5.1 + 1), waves(ph, t)
            m, w = air_(tb_)
            if b < 1: m1, w1 = air_(ta); m, w = m * b + m1 * (1 - b), w * b + w1 * (1 - b)
            U = U0 * (one(base, u) + one(amp, u) * math.sin(2 * math.pi * (p0 + f0 * u + (f1 - f0) * u * u / (2 * D))))
            air = dr * U * m + w * ro0 * one(rough, u)
            acc = C.drag(air, .4) * (1 - (1 - float(a.get('wet', 1.))) * s5(0, .6, u) * (1 - s5(3., 3.8, u))) + np.array([0, 0, -9.81]) - C.V * .55
            steer(C, acc, (-.95, -.30), float(a.get('steer', 8)))
            C.move(acc, limp=0., rope=rp)
            boards(C.P, M, OPEN, C.w > 0)
        seq.append(C.P.copy()); pins.append(M.copy()); Ts.append((f + 1) / 60)
        if f % 15 == 14:
            c = C.P.mean(0) - [x, y0[0], z0[0]]; lo, hi, p99 = C.stretch()
            info.append((round(Ts[-1], 2), 'lean to the back %.0f along %.0f' % (math.degrees(math.atan2(-c[1], -c[2])), math.degrees(math.atan2(-c[0], -c[2]))), 'middle', c.round(3).tolist(), 'pin', pin.a.round(1).tolist(), 'stretch %.3f %.3f %.3f' % (lo, hi, p99)))
    for r in info: print(*r)
    S = np.array(seq); c = S.mean(1) - [x, y0[0], z0[0]]; g = np.degrees(np.arctan2(-c[:, 1], -c[:, 2]))
    e = [i for i in range(1, len(g) - 1) if (g[i] - g[i - 1]) * (g[i + 1] - g[i]) <= 0]; print('swing turns at (u, degrees):', *[(round(i / 60, 2), round(float(g[i]))) for i in e])
    np.savez(out.replace('.npz', '_state.npz'), P=C.P, V=C.V, loc=loc, a=pin.a, v=pin.v, f=pin.f, pull=C.pull)
    F = np.array([fine(q) for q in seq])
    import sock_move as sm
    print('u = 0 off cloth(14.20), mm', np.abs(F[0] - getattr(sm, 'day', sm.cloth)(CUT)).max() * 1000)
    np.savez(out, P=F.astype('f'), T=np.array(Ts), pin=np.array(pins), open=np.full(len(pins), OPEN))
