"""Second half of the sock's bake, 25 to 61 s: it lies on the finger, slides onto the rope, is pinned and hangs. Called by sock_bake.py (b)."""
import ctypes, math, os
import numpy as np
import line_move as line, wool
from curve import Curve
from sock_bake import steer, CS, RS, N, SUB, H, D, IP, FP, ROOT, QUARTER, OPEN, T4, Cloth, Flown, Pin, fine, rope_at, waves, weather, s5, boards
from flight import rot, rotvec

B0, SLIP0, SLIP1, BITE, FREE, CUFFX = 25., 44.36, 45.88, 47.0, 47.5, -2.4
FOLD = .027                                    # so much of the cuff hangs on the far side of the rope


class Tip:
    """Place of the fingertip from heron_move, as a table with smooth curves between (120 a second)."""
    def __init__(s, a, b):
        import heron_move
        s.t0, s.hz = a - .05, 120
        s.M = np.array([np.asarray(heron_move.tip(s.t0 + k / s.hz)) for k in range(int((b - a + .1) * s.hz) + 3)])

    def __call__(s, t):
        x = (t - s.t0) * s.hz; i = int(min(max(math.floor(x), 1), len(s.M) - 3)); x -= i
        a, b, c, d = s.M[i - 1:i + 3]
        return b + .5 * x * (c - a + x * (2 * a - 5 * b + 4 * c - d + x * (3 * (b - c) + d - a)))


def inv(M):
    Q = np.eye(4); Q[:3, :3] = M[:3, :3].T; Q[:3, 3] = -M[:3, :3].T @ M[:3, 3]
    return Q


def folded(X):
    """The sock laid over the rope: x along the rope (toe towards +X), the near side is -y, origin = rope."""
    Y = X - X[:CS].mean(0)
    x, th, s = Y[:, 0], Y[:, 1], -Y[:, 2]
    near = np.exp(-(x / .013) ** 2)
    out = (.0065 - th) / .013                                                 # 0 = layer on the rope, 1 = outer layer
    r = (.0068 + .0052 * out) * (1 - near) + (.0060 + .0014 * out) * near
    q, m = s - FOLD, .0068
    a = np.clip(q / m, -math.pi / 2, math.pi / 2)
    return np.stack([x, -r * np.sin(a), r * np.cos(a) - np.abs(q - a * m)], 1)


def part_b(out, a):
    import ox_move
    fl = Flown()
    t0, t1 = float(a.get('from', B0)), float(a.get('to', 61.))
    T = Tip(t0, max(t1, t0 + 1))
    X = wool.grid()
    Fo = folded(X)
    i25 = int(round((B0 - fl.T[0]) * 60))
    C = Cloth(fl.key(i25), (fl.key(i25 + 1) - fl.key(i25 - 1)) * 30, pad=a.get('pad', ROOT + '/sock/pad.npz'), more=int(a.get('more', 4)), stiff=6., other=fl.key(i25))
    row = np.repeat(np.arange(RS + 1), CS)
    cuff = row <= 9                                                           # the part that is laid over the rope
    M = T(t0)
    # what lies on top of the rubber at 25 s stays there
    L = np.ascontiguousarray((C.P - M[:3, 3]) @ M[:3, :3])
    d, nn = np.zeros(N), np.zeros((N, 3))
    C.L.sdf(FP(C.g), IP(C.gn), D(C.glo), ctypes.c_double(C.gh), N, D(L), D(d), D(nn))
    up = (nn @ M[:3, :3].T)[:, 2]
    C.anch = np.ascontiguousarray(L - nn * (d - .0022)[:, None] * (d < .006)[:, None])
    lies = np.clip((.0050 - d) / .0020, 0, 1) * np.clip((up - float(a.get('up', .62))) / .3, 0, 1)
    if 'state' not in a: print('lie on the rubber', int((lies > .5).sum()), 'cuff in the finger', L[:CS].mean(0).round(3), 'heel', L[RS // 2 * CS: RS // 2 * CS + CS].mean(0).round(3), 'toe', L[-CS:].mean(0).round(3))
    pin = Pin(T4((0, -.0045, -.018), QUARTER), stiff=((2.1, .22), (6., .3), (5., .3)))
    way = Curve([SLIP0, 45.06, 45.50, SLIP1], [[float(k) for k in q.split(',')] for q in a.get('way', '-.16,-.06,.20/-.108,-.035,.135/-.055,-.003,.026/0,0,0').split('/')], v1=np.zeros(3))
    hem = C.bend & (row[C.i] <= 8) & (row[C.j] <= 8)                             # the wet cuff bends over the rope and hangs down behind it
    led, loc, sl = np.zeros(N, bool), np.zeros((N, 3)), None
    if 'state' in a:
        z = np.load(a['state']); C.P[:], C.V[:], C.anch, lies, led, loc, pin.a, pin.v, pin.f, C.pull = (z[k] for k in ('P', 'V', 'anch', 'lies', 'led', 'loc', 'a', 'v', 'f', 'pull'))
        C.lead = C.P.copy(); C.w[led] = 0.
        if 'slP' in z.files: sl = {k: z['sl' + k] for k in ('P', 'S')}
    frames = round((t1 - t0) * 60)
    seq, Ts, pins, info, worst = [C.P.copy()], [t0], [(np.asarray(ox_move.grip(t0)), float(ox_move.pin_gap(t0)))], [], np.zeros(2)
    Mo = T(t0)
    for f in range(frames):
        if 'keep' in a and f == round((float(a['keep']) - t0) * 60):
            np.savez(out.replace('.npz', '_state.npz'), P=C.P, V=C.V, anch=C.anch, lies=lies, led=led, loc=loc, a=pin.a, v=pin.v, f=pin.f, pull=C.pull, **({} if sl is None else {'slP': sl['P'], 'slS': sl['S']}))
        Mp = None
        for s in range(SUB):
            t = t0 + (f * SUB + s + 1) * H
            pad = t < 49.5
            if pad: C.M0, C.M1 = Mo, T(t); C.Mi = inv(C.M1); Mo = C.M1
            c = C.P.mean(0)
            # air
            ph = C.P - c + np.array([t * 1.7, t * 1.1, 0])
            k = 1 - s5(25., 26.2, t)
            U, ro = weather(t, float(c[0]))
            on = s5(25.5, 28., t) * (1 - s5(43.4, 44.6, t)) * float(a.get('puff', 2.5))          # high up on the finger there is a little more air: heel and toe swing
            U += on * (1.7 + 1.1 * math.sin(2 * math.pi * .37 * t + .4) + .8 * math.sin(2 * math.pi * .61 * t + 2.)); ro += .5 * on
            air = (np.array([-.42, -.86, .10]) * U * (1 + .15 * math.sin(t * 5.1 + 1)) + waves(ph, t) * ro) * (1 - k)
            if k > 0:
                g = .38 * 8.
                air = air + k * wool.wind_at(ph, t, 1.2 + g * (.9 + 1.1 * math.sin(t * 3.7 + .6) + .6 * math.sin(t * 8.3)), .6 + .9 * g)
            wet = 1 - .45 * s5(25., 27., t)                                    # soaked wool is heavier: the air moves it less
            acc = C.drag(air, float(a.get('quad', .5)) * s5(25.5, 28., t) * (1 - s5(43.4, 44.6, t))) * wet + np.array([0, 0, -9.81]) - C.V * .55
            # it stays where it lies ... until the finger dips and the wet cuff slides off
            off = s5(SLIP0 - .1, SLIP0 + .25, t)
            C.hold = np.ascontiguousarray(lies * .25 * s5(25., 25.25, t) * (1 - off))
            if SLIP0 <= t < BITE + .2:
                y, z = line.strand(np.array([CUFFX]), -.6, t); E = np.array([CUFFX, y[0], z[0]])
                if sl is None:                                                  # the frame of the cuff now, seen from the finger
                    Q = C.P[cuff]; m = Q.mean(0); Us, _, Vt = np.linalg.svd((Q - m).T @ (X[cuff] - X[cuff].mean(0)))
                    R = Us @ np.diag([1, 1, np.linalg.det(Us @ Vt)]) @ Vt
                    P_ = np.eye(4); P_[:3, :3], P_[:3, 3] = R, m
                    sl = {'P': C.Mi @ P_, 'S': (Q - m) @ R}
                b, b1 = s5(SLIP0, SLIP0 + 1.1, t), s5(SLIP0, SLIP0 + .74, t)
                S0 = C.M1 @ sl['P']
                mid = Fo[cuff].mean(0)
                w = rotvec(S0[:3, :3].T); n = np.linalg.norm(w)
                R = rot(w / n, math.degrees(n * b)) @ S0[:3, :3] if n > 1e-9 else np.eye(3)
                shape = sl['S'] * (1 - b) + (Fo[cuff] - mid) * b
                o = S0[:3, 3] * (1 - b1) + (E + mid + np.ravel(way(t))) * b1        # along the nose, off its front, down over the rope, along it
                G = o + shape @ R.T
                vt = (G - sl['G']) / H if 'G' in sl else np.zeros_like(G)
                sl['G'] = G
                hz = 2.5 + 11. * s5(SLIP0, SLIP0 + .55, t); kk = (2 * math.pi * hz) ** 2
                wt = np.clip(1.35 - row[cuff] / 7, 0, 1)[:, None] * s5(SLIP0, SLIP0 + .25, t) * (1 - s5(BITE, BITE + .2, t))
                bear = 9.81 * N / wt.sum() * s5(SLIP0 + .1, SLIP0 + .6, t) * (1 - s5(SLIP1 - .35, SLIP1 + .1, t)) if wt.sum() > 1 else 0.      # until the rope carries it
                acc[cuff] += wt * (np.array([0, 0, bear]) + kk * (G - C.P[cuff]) + 2 * .8 * 2 * math.pi * hz * (np.clip(vt, -2, 2) - C.V[cuff]))
            if t > 44.9: steer(C, acc, (.97, -.18), float(a.get('steer', 6)) * s5(44.9, 45.5, t) * (1 - .6 * s5(47.5, 49., t)))
            # the Ox's clothespin: comes down over cuff and rope, bites at 47.00
            if t > 46.2:
                if t < FREE: Mp, op = np.asarray(ox_move.grip(t)), float(ox_move.pin_gap(t))
                if t >= BITE:
                    pin.step(C.pull if led.any() else np.array([0, 0, -.45]))
                    if t >= FREE:
                        k, keep = s5(FREE - .05, FREE + .5, t), pin.a
                        pin.a = keep * k; Mp = pin.at(CUFFX, t); pin.a = keep
                L = (C.P - Mp[:3, 3]) @ Mp[:3, :3]
                inn = (np.abs(L[:, 1]) < .0068) & (L[:, 2] > -.001) & (L[:, 2] < .032)
                boards(C.P, Mp, op if t < BITE else OPEN, ~led & (L[:, 0] < .0015))                # the near board; behind the rope the cuff just hangs
                if t >= BITE and not led.any():
                    led = inn & (L[:, 0] > -.0095) & (L[:, 0] < .0035); loc = L.copy(); C.w[led] = 0
                    print('bite holds', int(led.sum()), 'points, thickness mm', (np.ptp(L[led, 0]) * 1000).round(1) if led.any() else 0)
                if led.any(): C.lead = np.ascontiguousarray(loc @ Mp[:3, :3].T + Mp[:3, 3])
            rp = rope_at(CUFFX + .03, t, mu=1.2) if t > 43.5 else None
            if t > SLIP0 + .3 and C.Y is not Fo: C.Y = Fo = np.ascontiguousarray(Fo)
            eff = 1. + float(a.get('shape', 1.)) * s5(26., 29., t) + 4. * s5(SLIP0 + .4, SLIP1 + .5, t)            # how well the foot keeps its shape (1 = as in the approved clip)
            C.cap = float(a.get('cap', .0002)) * (.06 * s5(25., 25.4, t) + .94 * s5(26.5, 27.5, t))     # the approved cloth has its two walls mixed up: they part slowly
            C.loose[hem] = 1 + float(a.get('hem', 4000)) * s5(SLIP0 + .3, SLIP0 + 1., t)
            C.move(acc, limp=6. / min(eff, 6.) - 1, pad=pad, rope=rp, self_=.55 + .45 * s5(25., 25.6, t), grip=wool.GRIP * (1 - .85 * s5(SLIP0 - .1, SLIP0 + .3, t)), soft=.3)
            worst = np.maximum(worst, C.out[:2])
        seq.append(C.P.copy()); Ts.append(t0 + (f + 1) / 60)
        t = Ts[-1]
        pins.append((np.asarray(ox_move.grip(t)), float(ox_move.pin_gap(t))) if t < FREE else (Mp, OPEN))
        if f % 30 == 29:
            lo, hi, p99 = C.stretch(); m = inv(C.M1)
            info.append((round(t, 2), 'middle', C.P.mean(0).round(3).tolist(), 'cuff in the finger', (m[:3, :3] @ C.P[:CS].mean(0) + m[:3, 3]).round(3).tolist(), 'pin', pin.a.round(1).tolist(), 'stretch %.3f %.3f 99.5%%: %.3f' % (lo, hi, p99), 'deepest step mm %.2f %.2f' % tuple(worst * 1000))); worst[:] = 0
    for r in info: print(*r)
    F = np.array([fine(q) for q in seq])
    np.savez(out, P=F.astype('f'), T=np.array(Ts), pin=np.array([p[0] for p in pins]), open=np.array([p[1] for p in pins]))
    np.save(out.replace('.npz', '_coarse.npy'), np.array(seq, 'f'))
