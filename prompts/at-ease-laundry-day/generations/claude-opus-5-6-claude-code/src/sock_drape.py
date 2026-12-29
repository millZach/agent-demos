"""The sock goes from the finger over the rope (42.7 to 47.7 s), a real drape: nothing leads the wool, only rubber, rope, water, weight and at 47.00 the pin. Called by sock_bake.py (c).
  blender -b -t 1 -P sock_bake.py -- c <c.npz> [key=value ...]
Starts from cloth(42.70) of the finished table with its speed. Writes the state at 47.6 for the last piece of part b (from=47.6 state=<c>_state.npz)."""
import ctypes, math
import numpy as np
import line_move as line, wool
from curve import Curve
from sock_bake import CS, RS, N, SUB, H, D, IP, FP, ROOT, QUARTER, OPEN, T4, Cloth, Flown, Pin, fine, rope_at, waves, weather, s5, boards, steer, inner
from sock_bake_b import Tip, inv, folded
from flight import rot, rotvec
C0, BITE, FREE, CUFFX = 42.7, 47.0, 47.5, -2.41


class Own:
    """A finger path of my own. Keys: second, then where the edge E of the pad (over which the sock hangs, towards us) stands against the rope at x = -2.41:
    along the rope, towards us, above it (metres), then azimuth, pitch and roll (degrees, + = the side towards us goes down)."""
    E = np.array([.03, -.125, -.045])
    def __init__(s, txt):
        import heron_move
        M = np.asarray(heron_move.tip(C0 - .05)); x = M[:3, 0]
        g = [math.degrees(math.atan2(x[1], x[0])), math.degrees(math.asin(x[2])), math.degrees(math.atan2(M[2, 1], M[2, 2]))]
        y, z = (float(q[0]) for q in line.strand(np.array([CUFFX]), -.6, 45.)); s.W = np.array([CUFFX, y, z]); s.f = np.array([1, -1, 1.])
        K = [[C0, *((M[:3, 3] + M[:3, :3] @ s.E - s.W) * s.f), *g]] + [[float(q) for q in k.split(',')] for k in txt.split('/')]
        s.c = Curve([k[0] for k in K], [k[1:] for k in K], v0=np.zeros(6), v1=np.zeros(6)); s.end = K[-1][0]

    def R(s, y, p, r):
        return rot((0, 0, 1), y) @ rot((0, 1, 0), -p) @ rot((1, 0, 0), r)

    def __call__(s, t):
        q = np.ravel(s.c(min(max(t, C0), s.end))); R = s.R(*q[3:]); return T4(s.W + q[:3] * s.f - R @ s.E, R)


def rubber(M, P, t):
    """Smallest distance of the rubber to the middle of the front and of the returning strand, metres."""
    q = P @ M[:3, :3].T + M[:3, 3]; r = []
    for g in (line.strand, line.back): y, z = g(q[:, 0], -.6, t); r.append(np.hypot(q[:, 1] - y, q[:, 2] - z).min())
    return r


def behind(P):
    """Lying over the rope: how much of the sock, measured along it, is beyond the top (metres from the end of the cuff), and the place of the top."""
    q = P.reshape(RS + 1, CS, 3).mean(1); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]); r = int(np.argmax(q[:, 2]))
    if 0 < r < RS:
        a, b, c = q[r - 1:r + 2, 2]; k = .5 * (a - c) / (a - 2 * b + c - 1e-12); e = r + (1 if k > 0 else -1)
        return d[r] + abs(k) * (d[e] - d[r]), q[r]
    return d[r], q[r]


def jaws(P, M, op, k, top=.027, wide=.022, ahead=.034):
    """The open boards of the pin come down on both sides of the rope and gather the wool between them: what is as high as their tips goes inwards, what stands in the throat goes down.
    k = share of the way in one step. Returns the longest way that is left."""
    L = (P - M[:3, 3]) @ M[:3, :3]
    c = (np.abs(L[:, 1]) < wide) & (L[:, 2] > -ahead) & (L[:, 2] < .070) & (np.abs(L[:, 0]) < .050)
    if not c.any(): return 0.
    l = L[c]; near = lambda v, a, b: 1 - np.clip((v - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((v - a) / (b - a), 0, 1)); w = near(np.abs(l[:, 1]), .0085, wide) * near(-l[:, 2], .002, ahead)
    lim = np.maximum(inner(np.clip(l[:, 2], 0, .031), op) - .0020, np.interp(l[:, 2], [.004, .010, .024, .030], [.0040, .0060, .0060, .0040]))
    d = np.maximum(np.abs(l[:, 0]) - lim, 0) * w; l[:, 0] -= np.sign(l[:, 0]) * d * k
    h = np.maximum(l[:, 2] - top, 0) * near(np.abs(l[:, 1]), .0085, wide) * (np.abs(l[:, 0]) < .025); l[:, 2] -= h * k
    P[c] = l @ M[:3, :3].T + M[:3, 3]; return d.max()


def jaws_free(P, M, k, led):
    """After the bite: the same for the wool that is not held (the held points stay)."""
    q = P[~led]; r = jaws(q, M, OPEN, k); P[~led] = q; return r


def part_c(out, a):
    import ox_move, sock_move as sm
    num = lambda n, d: [float(q) for q in a.get(n, d).split(',')]
    fl = Flown(); X = wool.grid(); Fo = np.ascontiguousarray(folded(X)); old = getattr(sm, 'cloth')
    t0, t1 = C0, float(a.get('to', 47.7))
    T = Own(a['path']) if 'path' in a else Tip(t0, t1)
    K = [fl.inv @ old(t0 + k / 60) for k in (-1, 0, 1)]
    C = Cloth(K[1], (K[2] - K[0]) * 30, pad=ROOT + '/sock/pad.npz', stiff=6., other=fl.key(int(round((25. - fl.T[0]) * 60))))
    row = np.repeat(np.arange(RS + 1), CS)
    # what lies on the rubber stays there until it gets steep
    M = T(t0); L = np.ascontiguousarray((C.P - M[:3, 3]) @ M[:3, :3]); d, nn = np.zeros(N), np.zeros((N, 3))
    C.L.sdf(FP(C.g), IP(C.gn), D(C.glo), ctypes.c_double(C.gh), N, D(L), D(d), D(nn))
    import heron_move
    up = (nn @ np.asarray(heron_move.tip(25.))[:3, :3].T)[:, 2]
    C.anch = np.ascontiguousarray(L - nn * (d - .0022)[:, None] * (d < .006)[:, None])
    lies = np.clip((.0050 - d) / .0020, 0, 1) * np.clip((up - .62) / .3, 0, 1)
    pin = Pin(T4((0, 0, -.018), QUARTER), stiff=((2.1, .22), (6., .3), (5., .3)))
    hem = C.bend & (row[C.i] <= int(a.get('hemrows', 22))) & (row[C.j] <= int(a.get('hemrows', 22)))
    led, loc = np.zeros(N, bool), np.zeros((N, 3))
    sl_ = ~C.bend & (row[C.i] <= 27) & (row[C.j] <= 27); slack = np.ones(len(C.i)); sl_k = float(a.get('slack', .15))
    slip0, slip1 = num('slip', '44.0,44.4'); wetgrip, drygrip = float(a.get('rub', .5)), wool.GRIP
    mu0, km = float(a.get('mu', .9)), float(a.get('km', 40)); s_t, s_v = num('st', '45.85,47.0,.034,1.8'), a.get('sv'); s_v = [float(q) for q in s_v.split(',')] if s_v else None
    sd = num('side', '.97,-.18,46.0,46.8')                                       # which way the foot turns, and from when to when that grows
    fun = float(a.get('jaws', .05))
    bit = False; S, mu, Mo, Mp = 0., mu0, T(t0), None
    crp = [float(q) for q in a['creep'].split(',')] if 'creep' in a else None; cuff0 = L[:CS].mean(0); film, slid = float(a.get('film', 0)), 0.
    wet, S1, S0 = 0., 0., None; heavy = 1 + float(a.get('water', .5)) * np.clip((row - 22) / 12, 0, 1) + float(a.get('cuffw', 0)) * np.clip((10 - row) / 3, 0, 1)                    # the water runs down into the foot
    seq, Ts, pins, info, worst = [C.P.copy()], [t0], [(np.asarray(ox_move.grip(t0)), float(ox_move.pin_gap(t0)))], [], np.zeros(2)
    for f in range(round((t1 - t0) * 60)):
        t = t0 + f / 60
        if f == round((47.6 - t0) * 60): np.savez(out.replace('.npz', '_state.npz'), P=C.P, V=C.V, anch=C.anch, lies=lies * 0, led=led, loc=loc, a=pin.a, v=pin.v, f=pin.f, pull=C.pull)
        y, z = (float(q[0]) for q in line.strand(np.array([CUFFX]), -.6, t)); S, X_ = behind(C.P)
        if crp:                                                                        # the water between wool and rubber lets it creep: a brake again, the weight does the pulling
            m = inv(T(t)); slid = float(np.linalg.norm(m[:3, :3] @ C.P[:CS].mean(0) + m[:3, 3] - cuff0)); film = float(np.clip(float(a.get('film', 600)) + 2.5e4 * (slid - crp[2] * s5(crp[0], crp[1], t + 1 / 60)), 40, 1440))
        # the wet rope holds the wool less than the dry one: how much decides when the slide begins, the target is only a brake
        if t > s_t[0] - 1.: wet = 0. if S < .02 or t < s_t[0] - .7 else float(a.get('hold', .93))                              # it has landed: rough rope, it stays
        if t >= s_t[0] - 1e-6 and t < BITE:                                                          # the foot is heavier and full of water: it begins to slide, slowly at first (share f of the sliding taken away in a step <-> a speed of .2 (1 - f) / f m/s)
            S0 = S if S0 is None else S0; w = lambda q: S0 + (s_t[2] - S0) * min(1., max(0., (q - s_t[0]) / (s_t[1] - s_t[0]))) ** s_t[3]
            v = (w(t) - w(t + 1 / 60)) * 60 + 6 * (S - w(t)); mu = float(a.get('slick', .1)); wet = float(1 / (1 + max(v, 0.) / float(a.get('vf', .2))))
        elif t >= BITE: wet, mu = .5, mu0
        S1 = S
        for s in range(SUB):
            t = t0 + (f * SUB + s + 1) * H
            C.M0, C.M1 = Mo, T(t); C.Mi = inv(C.M1); Mo = C.M1; c = C.P.mean(0)
            ph = C.P - c + np.array([t * 1.7, t * 1.1, 0]); U, ro = weather(t, float(c[0]))
            on = (1 - s5(43.4, 44.6, t)) * 2.5; U += on * (1.7 + 1.1 * math.sin(2 * math.pi * .37 * t + .4) + .8 * math.sin(2 * math.pi * .61 * t + 2.)); ro += .5 * on
            air = np.array([-.42, -.86, .10]) * U * float(a.get('air', 1)) * (1 + .15 * math.sin(t * 5.1 + 1)) + waves(ph, t) * ro
            acc = C.drag(air, .5 * (1 - s5(43.4, 44.6, t))) * .55 + np.array([0, 0, -9.81]) * (1 + (heavy[:, None] - 1) * s5(44.9, 45.6, t)) - C.V * (.55 + float(a.get('damp', 0)) * s5(44, 44.5, t) * (1 - s5(47, 47.3, t)))
            C.hold = np.ascontiguousarray(lies * .25 * (1 - s5(slip0, slip0 + .25, t)))
            C.L.film(ctypes.c_double(film * H * s5(slip0 - .3, slip1, t)))
            C.L.ropes(ctypes.c_double(wet), 1)
            grip = drygrip + (wetgrip - drygrip) * s5(slip0 - .3, slip1, t)
            if t > sd[2]: steer(C, acc, sd[:2], float(a.get('steer', 6)) * s5(sd[2], sd[3], t) * (1 - .6 * s5(47.5, 49., t)))
            if t > 46.2:
                if t < FREE: Mp, op = np.asarray(ox_move.grip(t)), float(ox_move.pin_gap(t))
                if t >= BITE:
                    pin.step(C.pull if led.any() else np.array([0, 0, -.45]))
                    if t >= FREE: k, keep = s5(FREE - .05, FREE + .5, t), pin.a; pin.a = keep * k; Mp = pin.at(CUFFX, t); pin.a = keep
                boards(C.P, Mp, op if t < BITE else OPEN, ~led)
                if t >= BITE and not led.any() and not bit:
                    bit = True
                    L = (C.P - Mp[:3, 3]) @ Mp[:3, :3]
                    led = (np.abs(L[:, 1]) < .0068) & (L[:, 2] > -.001) & (L[:, 2] < .032) & (np.abs(L[:, 0]) < .0125); loc = L.copy(); C.w[led] = 0
                    print('bite holds', int(led.sum()), 'points, rows', sorted(set(row[led].tolist())), 'thickness mm', (np.ptp(L[led, 0]) * 1000).round(1) if led.any() else 0)
                if led.any(): C.lead = np.ascontiguousarray(loc @ Mp[:3, :3].T + Mp[:3, 3])
            rp = rope_at(CUFFX, t, mu=mu, r=.0066) if t > 43. else None
            if t > 45.6: C.Y = Fo
            slack[sl_] = 1 - (1 - sl_k) * s5(44.4, 45., t) * (1 - s5(47.0, float(a.get('firm', 47.5)), t)); C.L.slack(D(slack))
            C.loose[hem] = 1 + float(a.get('hem', 4000)) * s5(44.6, 45.4, t)
            lim = float(a.get('limp', .33)); eff = lim + (2. - lim) * (1 - s5(43., 43.8, t)) + (float(a.get('dry', 4.8)) - lim) * s5(46.9, float(a.get('dryt', 47.6)), t)          # soaked: it hangs like a rag, as in the flight
            C.move(acc, limp=6. / min(eff, 6.) - 1, pad=t < 47.65, rope=rp, self_=1., grip=grip, soft=.3)
            if fun and t > 46.2: jaws(C.P, Mp, op if t < BITE else OPEN, fun) if not led.any() else jaws_free(C.P, Mp, fun, led)
            worst = np.maximum(worst, C.out[:2])
        seq.append(C.P.copy()); Ts.append(t0 + (f + 1) / 60); t = Ts[-1]
        pins.append((np.asarray(ox_move.grip(t)), float(ox_move.pin_gap(t))) if t < FREE else (Mp, OPEN))
        if f % 6 == 5 and t > 43.6:
            lo, hi, p99 = C.stretch(); m = inv(C.M1); k_ = np.where(C.soft < 1e-4)[0]; e_ = np.linalg.norm(C.P[C.i[k_]] - C.P[C.j[k_]], axis=1) - C.rest[k_]; e_ = k_[int(np.argmax(e_))]; q = C.P.reshape(RS + 1, CS, 3).mean(1); g = lambda r: (m[:3, :3] @ q[r] + m[:3, 3]).round(2).tolist()
            info.append((round(t, 2), 'cuff', (q[0] - [CUFFX, y, z]).round(3).tolist(), 'heel', (q[24] - [CUFFX, y, z]).round(3).tolist(), 'toe', (q[-1] - [CUFFX, y, z]).round(3).tolist(), 'in finger', g(0), g(24), g(46), 'beyond %.3f at x %.3f z %.3f' % (S, X_[0] - CUFFX, X_[2] - z), 'mu %.2f film %.0f wet %.2f slid %.3f' % (mu, film, wet, slid), 'speed %.2f' % np.linalg.norm(C.V.mean(0)), 'stretch %.2f %.2f %.2f' % (lo, hi, p99), 'longest mm %.1f row %d' % (1000 * (np.linalg.norm(C.P[C.i[e_]] - C.P[C.j[e_]]) - C.rest[e_]), row[C.i[e_]]), 'deep mm %.2f %.2f' % tuple(worst * 1000))); worst[:] = 0
    for r in info: print(*r)
    PP = heron_move.tip_mesh()[0]; PP = PP[PP[:, 0] > -.7]; print('rubber to the strands, m:', *['%.1f %.3f %.3f |' % (q, *rubber(T(q), PP, q)) for q in np.arange(43.4, 47.6, .2)])
    F = np.array([fine(q) for q in seq]); print('first picture off the old table, mm', np.abs(F[0] - old(t0)).max() * 1000)
    np.savez(out, P=F.astype('f'), T=np.array(Ts), pin=np.array([p[0] for p in pins]), open=np.array([p[1] for p in pins]), tip=np.array([T(q) for q in Ts]))
