"""Bake of the ONE red sock, 0 to 60 s (runs on the rented machine; sock_move.py reads the result).
  blender -b -t 2 -P sock_bake.py -- pad  <pad.npz>                    distance field of the fingertip (once per finger model)
  blender -b -t 2 -P sock_bake.py -- a    <a.npz> [key=value ...]      -3 .. 19.95 s: on the line, torn off, in the air
  blender -b -t 2 -P sock_bake.py -- b    <b.npz> [key=value ...]      25 .. 61 s: on the finger, onto the rope, pinned
  blender -b -t 2 -P sock_bake.py -- join <a.npz> <b.npz> <sock_move.npz>
Same wool as wool.py / flight.py (springs of the knit, 24 small steps a picture), the inner loops are in sock_solver.c."""
import ctypes, math, os, subprocess, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sock, wool, flight
import line_move as line
from curve import Curve
from flight import rot, rotvec, u_
ROOT = os.environ.get('ATEASE', '/work/atease')
CS, RS, SUB = wool.CS, wool.RS, 24
H, N = 1 / 60 / SUB, (RS + 1) * CS
MASS = .046 / N
def s5(a, b, t):
    k = min(1., max(0., (t - a) / (b - a)))
    return k * k * k * (10 - 15 * k + 6 * k * k)


def cross(a, b):
    return np.stack([a[..., 1] * b[..., 2] - a[..., 2] * b[..., 1], a[..., 2] * b[..., 0] - a[..., 0] * b[..., 2], a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]], -1)


def turn_of(A, R):
    """Rotation nearest to A, starting from the last one."""
    for _ in range(4):
        w = cross(R.T, A.T).sum(0) / (abs((R * A).sum()) + 1e-12)
        n = math.sqrt(w @ w)
        if n < 1e-9: break
        R = rot(w / n, math.degrees(n)) @ R
    return R



D = lambda a: a.ctypes.data_as(ctypes.POINTER(ctypes.c_double))
IP = lambda a: a.ctypes.data_as(ctypes.POINTER(ctypes.c_int))
FP = lambda a: a.ctypes.data_as(ctypes.POINTER(ctypes.c_float))


def library():
    c, so = HERE + '/sock_solver.c', ROOT + '/sock/sock_solver.so'
    if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(c):
        subprocess.check_call(['gcc', '-O3', '-march=native', '-ffast-math', '-fPIC', '-shared', '-o', so + f'.{os.getpid()}', c, '-lm'])
        os.replace(so + f'.{os.getpid()}', so)
    L = ctypes.CDLL(so)
    L.pairs.restype = ctypes.c_int
    return L


def T4(p=(0, 0, 0), R=None):
    M = np.eye(4); M[:3, 3] = p
    if R is not None: M[:3, :3] = R
    return M


def fine(q):
    uu, vv = np.tile(np.arange(sock.CS) / sock.CS, sock.RS + 1), np.repeat(np.arange(sock.RS + 1) / sock.RS, sock.CS)
    return sock.on_surface(np.asarray(q).reshape(RS + 1, CS, 3), uu, vv)


class Flown:
    """The approved flight as points of the simulation (its own 47 x 24 grid), found back from the baked points."""
    def __init__(s):
        d = np.load(ROOT + '/sock/flight.npz')
        s.T, s.P = d['T'], d['P'].astype(float)
        f = ROOT + '/sock/unfine.npy'
        if not os.path.exists(f):
            A = np.stack([fine(np.repeat(e[:, None], 3, 1))[:, 0] for e in np.eye(N)], 1)
            s.inv = np.linalg.pinv(A, rcond=1e-6)
            np.save(f, s.inv)
            print('approved flight, found back within', np.abs(A @ (s.inv @ s.P[60]) - s.P[60]).max() * 1000, 'mm')
        s.inv = np.load(f)
        s.c = {}

    def key(s, i):
        if i not in s.c: s.c[i] = s.inv @ s.P[i]
        return s.c[i]

    def at(s, t):
        x = (t - s.T[0]) * 60; i = int(np.clip(math.floor(x + 1e-6), 1, len(s.P) - 3)); x -= i
        a, b, c, d = (s.key(k) for k in range(i - 1, i + 3))
        return b + .5 * x * (c - a + x * (2 * a - 5 * b + 4 * c - d + x * (3 * (b - c) + d - a)))


class Cloth:
    def __init__(s, P, V, pad=None, more=4, other=None, stiff=1.):
        s.L = library()
        s.X = wool.grid()
        g = wool.springs(s.X)
        s.i, s.j = (np.concatenate([q[k] for q in g]).astype(np.int32) for k in (0, 1))
        s.rest, s.soft = (np.concatenate([q[k] for q in g]).astype(float) for k in (2, 3))
        k = np.where(s.soft < 1e-4)[0]; k = np.concatenate([k] + [k, k[::-1]] * (more // 2)) if more else k[:0]          # the threads themselves, again and again
        s.i, s.j, s.rest, s.soft = (np.concatenate([q, q[k]]) for q in (s.i, s.j, s.rest, s.soft))
        s.soft = np.where(s.soft > 4e-3, s.soft / stiff, s.soft)                      # stiff: how well knit and seams keep the shape of a foot
        s.bend = s.soft * stiff > 4e-3
        s.loose = np.ones(len(s.soft))                                                # more than 1: places that bend like a wet rag
        s.Y = s.X.copy() if other is None else np.ascontiguousarray(other, float)
        s.P, s.V = np.ascontiguousarray(P, float), np.ascontiguousarray(V, float)
        s.w = np.ones(N)
        s.lead = s.P.copy()
        s.hold, s.anch = np.zeros(N), np.zeros((N, 3))
        s.M1 = s.M0 = s.Mi = np.eye(4)
        s.out = np.zeros(5)
        s.pI, s.pJ, s.pD, s.np = np.zeros(60000, np.int32), np.zeros(60000, np.int32), np.zeros(60000, 'f'), 0
        s.k, s.cap = 0, .0002                                                       # cap: how fast two walls that have changed sides go back, metres a step
        s.opp, s.gap = np.full(N, -1, np.int32), np.zeros(N)
        g = s.X.reshape(RS + 1, CS, 3); e1, e2 = np.roll(g, -1, 1) - np.roll(g, 1, 1), np.gradient(g, axis=0)
        s.sg = float(np.sign((cross(e1, e2) * (g - g.mean(1, keepdims=True))).sum()))
        if pad:
            d = np.load(pad)
            s.g, s.gn, s.glo, s.gh = np.ascontiguousarray(d['d'], 'f'), np.array(d['d'].shape, np.int32), d['lo'].astype(float), float(d['h'])
        else:
            s.g, s.gn, s.glo, s.gh = np.zeros((4, 4, 4), 'f'), np.array([4, 4, 4], np.int32), np.zeros(3), 1.
        s.pull = np.zeros(3)

    def normals(s):
        q = s.P.reshape(RS + 1, CS, 3)
        e1, e2 = np.roll(q, -1, 1) - np.roll(q, 1, 1), np.gradient(q, axis=0) * 2
        return cross(e1, e2).reshape(-1, 3) * .25

    def drag(s, air, quad=0.):
        """Push of the air per kilogram, as in flight.py (there it grows with the speed; quad = 1: with its square, as a strong wind does)."""
        nn = s.normals(); rel = air - s.V; f = (nn * rel).sum(1)
        v = np.abs(f) / np.maximum(np.linalg.norm(nn, axis=1), 1e-9)
        return .5 * 1.2 * 1.1 * (v * (1 - quad + quad * np.minimum(v, 16.)))[:, None] * nn * np.sign(f)[:, None] * .5 / MASS

    def move(s, acc, limp=0., pad=False, rope=None, self_=1., soft=.4, grip=wool.GRIP, calm=.10, vmax=12.):
        comp = s.soft * np.where(s.bend, (1 + limp) * s.loose, 1) * 1e-3 * .0004 / (H * H) / MASS * 1e-1
        if s.k % 5 == 0:
            s.np = min(60000, s.L.pairs(N, D(s.P), D(s.X), D(s.Y), ctypes.c_double(.0125), ctypes.c_double(.0080 * self_), ctypes.c_double(.80), IP(s.pI), IP(s.pJ), FP(s.pD), 60000)) if self_ > 0 else 0
            if s.cap > 0: s.L.opposite(RS + 1, CS, D(s.P), D(s.X), ctypes.c_double(s.sg), ctypes.c_double(.020), ctypes.c_double(.0036), IP(s.opp), D(s.gap))
        s.k += 1
        r = np.ascontiguousarray(rope if rope is not None else np.zeros(11), float)
        acc, comp = np.ascontiguousarray(acc, float), np.ascontiguousarray(comp, float)
        M1, M0, Mi = (np.ascontiguousarray(m, float) for m in (s.M1, s.M0, s.Mi))
        c = ctypes.c_double
        s.L.step(N, RS + 1, CS, D(s.P), D(s.V), D(acc), D(s.w), D(s.lead), c(H), len(s.i), IP(s.i), IP(s.j), D(s.rest), D(comp),
                 int(pad), FP(s.g), IP(s.gn), D(s.glo), c(s.gh), D(M1), D(M0), D(Mi), c(.0022), c(grip), D(s.hold), D(s.anch),
                 D(r), s.np, IP(s.pI), IP(s.pJ), FP(s.pD), c(soft), c(vmax), c(calm), D(s.out), IP(s.opp), D(s.gap), c(s.cap), c(s.sg))
        s.pull = s.out[2:5] * MASS / (H * H)                                   # newton: what the wool does to the points that are led

    def stretch(s):
        k = s.soft < 1e-4
        q = np.linalg.norm(s.P[s.i[k]] - s.P[s.j[k]], axis=1) / s.rest[k]
        return q.min(), q.max(), np.percentile(q, 99.5)


def tip(t):
    import heron_move
    return np.asarray(heron_move.tip(t))


def rope_at(x, t, r=.0066, mu=.8, run=0.):
    """The front strand around x as a straight piece, with its own speed: numbers for the solver."""
    y, z = line.strand(np.array([x - .12, x, x + .12]), -.6, t)
    y0, z0 = line.strand(np.array([x]), -.6, t - .004)
    return np.array([x, y[1], (y[2] - y[0]) / .24, z[1], (z[2] - z[0]) / .24, r, mu, run, 1., (y[1] - y0[0]) / .004, (z[1] - z0[0]) / .004])


def waves(P, t):
    return np.stack([np.sin(P[:, 0] * 9 + t * 11) + np.sin(P[:, 2] * 14 - t * 17 + 1), np.sin(P[:, 0] * 6 - t * 7 + 2) + np.sin(P[:, 2] * 11 + t * 13), np.sin(P[:, 1] * 12 + t * 9) + np.sin(P[:, 0] * 8 + t * 19)], 1) * .5


def steer(C, acc, d, k):
    """The foot turns into the wind like a vane: a pair of forces that turns, and pushes nothing."""
    q = C.P.reshape(RS + 1, CS, 3).mean(1)
    e = q[38:].mean(0) - q[22:27].mean(0); e[2] = 0; n = math.hypot(e[0], e[1])
    f = u_((d[0], d[1], 0.)) - e / max(n, .03)
    if f @ f > 3.6: f = f + np.array([d[1], -d[0], 0]) * .6                         # exactly backwards: to one side
    w = np.clip((np.arange(RS + 1) - 30) / 14, -.6, 1) * (np.arange(RS + 1) >= 20); w[20:] -= w[20:].mean()
    acc += np.repeat(w, CS)[:, None] * f * k


def weather(t, x):
    """line_move.wind in metres a second: force of a wind field there = push of the air here, which grows with the square."""
    p, r = line.wind(t, x)
    return 8. * math.sqrt(max(p - 35., 3.) / 490.), .25 + 2.6 * max(0., r - 30.) / 170.


# ================================================================================================
# the old and the new clothespin on the rope
# ================================================================================================
OPEN, OPENMAX = 1.45, 1.75                     # around rope and wool; 1.75: its tails touch
class Pin:
    """Sits on the front strand and is moved by what the wool pulls. Angles (degrees): x = rolls with the rope, z = twists, y = leans along the rope."""
    def __init__(s, base, stiff=((2.3, .30), (5.2, .22), (4.6, .25))):
        s.base, s.a, s.v, s.f, s.stiff = base, np.zeros(3), np.zeros(3), np.array([0, 0, -.45]), stiff

    def step(s, pull, weak=0.):
        s.f += (pull - s.f) * min(1., H / .022)
        fx, fy, fz = s.f
        goal = np.array([.50 * math.degrees(math.atan2(fy, .45)), 9. * fx + weak * (46. * fx + 9. * fy), 7. * fx + weak * 78. * fx])
        lim = np.array([42., 8 + 10 * weak, 6 + 40 * weak])                            # it can only twist until the rope fills the notch; leaning is free
        goal = lim * np.tanh(goal / lim)
        for k, (fr, z) in enumerate(s.stiff):
            o = 2 * math.pi * fr * (1 - .25 * weak * (k > 0))
            s.v[k] += H * (o * o * (goal[k] - s.a[k]) - 2 * z * o * s.v[k])
        s.a = s.a + H * s.v

    def at(s, x, t):
        y, z = line.strand(np.array([x]), -.6, t)
        return T4((x, y[0], z[0]), rot((1, 0, 0), s.a[0]) @ rot((0, 0, 1), s.a[1]) @ rot((0, 1, 0), s.a[2])) @ s.base


QUARTER = rot((0, 0, 1), 90)


# ================================================================================================
# part a: on the line, torn off, through the air into the approved flight
# ================================================================================================
SOCK_X, BREAK, IN0, IN1 = 2.05, 15.0, 19.2, 19.95


class Way:
    """From the break to 19.2: starts with the speed the sock really has, ends as flight.Path begins."""
    def __init__(s, old, t, c, v, a):
        s.old = old
        K = [(t, c), *[(q, tuple(float(e) for e in k.split(','))) for q, k in zip((15.36, 15.68, 16.), a.get('way3', '10.30,-1.22,8.62/9.72,-1.72,8.93/8.55,-2.2,9.42').split('/'))], (16.5, (5.95, -3.75, 10.2)), (17., (2.95, -5.6, 10.88)), (17.5, (-.4, -7.6, 11.65)), (18., (-3.95, -9.65, 12.95)), (18.5, (-7.55, -11.72, 14.62))]
        K += [(q, old.pos(q)) for q in (19., 19.2)]
        s.t0 = t
        s.p = Curve([k[0] for k in K], [np.ravel(k[1]) for k in K], v0=v, v1=np.ravel(old.pos(19.2, 1)))
        d = lambda q, k: float(np.ravel(q(19.2, k))[0])
        s.ang = Curve([15., 15.5, 16., 16.5, 17., 17.5, 18., 18.5, 18.9, 19.2], [float(k) for k in a.get('ang', '-38,-70,-84,-104,-146,-204,-272,-330,-352').split(',')] + [d(old.ang, 0) - 360], v1=np.array([d(old.ang, 1)]))
        s.yaw = Curve([15., 15.6, 16.2, 16.8, 17.4, 18., 18.6, 19.2], [float(k) for k in a.get('yaw', '172,196,170,205,250,322,372').split(',')] + [d(old.yaw, 0) + 360], v1=np.array([d(old.yaw, 1)]))
        s.pit = Curve([15., 15.6, 16.3, 17., 17.7, 18.4, 19.2], [float(k) for k in a.get('pit', '-6,16,-20,18,-20,14').split(',')] + [d(old.pit, 0)], v1=np.array([d(old.pit, 1)]))
        s.off = np.eye(3)

    def pos(s, t, d=0):
        return np.ravel(s.p(t, d)) if t < IN0 else np.ravel(s.old.pos(t, d))

    def R(s, t):
        if t >= IN0: return s.old.R(t)
        a, b, c = (math.radians(float(np.ravel(q(t))[0])) for q in (s.ang, s.yaw, s.pit))
        back = u_(np.ravel(s.old.eye(t)) - s.pos(t))
        r = u_(np.cross((0, 0, 1.), back)); up = np.cross(back, r)
        leg, x = -math.cos(a) * up + math.sin(a) * r, math.cos(a) * r + math.sin(a) * up
        F = rot((0, 0, 1), math.degrees(b)) @ rot(r, math.degrees(c)) @ np.stack([x, -back, -leg], 1)
        k = 1 - s5(s.t0, s.t0 + 1.3, t)
        w = rotvec(s.off); n = np.linalg.norm(w)
        return F if n < 1e-9 or k <= 0 else rot(w / n, math.degrees(n * k)) @ F

    def spin(s, t, e=1e-3):
        return rotvec(s.R(t + e) @ s.R(t - e).T) / (2 * e)


def halves(M, t0, T, x):
    """What is left of the old pin after the break: two boards and a spring, thrown apart, falling. {name: (n, 4, 4)}"""
    out = {}
    from sock_bake_halves import HALVES
    for name, v, w, c in HALVES:
        c0 = (M @ np.append(c, 1))[:3]; R0 = M[:3, :3]; q = []
        ax, sp = u_(w), np.linalg.norm(w)
        for t in T:
            d = max(0., t - t0)
            e = 1 - math.exp(-d * .35)
            p = c0 + np.array(v) * e / .35 + np.array([-.35, -.45, -4.6]) * d * d
            R = rot(ax, sp * d) @ R0
            q.append(T4(p - R @ np.array(c), R))
        out[name] = np.array(q)
    return out


def part_a(out, a):
    fl = Flown()
    X = wool.grid(); XC = X - X.mean(0)
    v_ = np.repeat(np.arange(RS + 1) / RS, CS)
    c0 = X[v_ < 1e-9].mean(0)
    P = (X - c0) * np.array([-1, -1, 1.]) + np.array([0, -.0125, .002])                       # toe towards -X: the darned heel looks at the coming camera
    first = float(a.get('open', 0))                                                          # the first two seconds: turned so many degrees, flat side to the camera that comes by
    if first: P[:, 2] -= float(a.get('low', .0065))                                                               # bitten by its upper edge, just under the rope: so it can turn there
    near = np.exp(-(P[:, 0] / .018) ** 2 - ((P[:, 2] + .006 + (.005 if first else 0)) / .024) ** 2)
    P[:, 1] = -.0061 * near - .0125 * (1 - near) + (P[:, 1] + .0125) * (1 - .92 * near)          # rope and two layers of wool just fill the notch
    led = (np.abs(P[:, 0]) < .009) & (P[:, 2] > -.022)
    if first:
        th = np.radians(first) * np.array([s5(.010, .050, q) for q in np.hypot(P[:, 0], P[:, 2] + .014)]); x_, y_ = P[:, 0].copy(), P[:, 1] + .0061
        P[:, 0], P[:, 1] = x_ * np.cos(th) - y_ * np.sin(th), x_ * np.sin(th) + y_ * np.cos(th) - .0061
        xi = X[:, 0] - np.repeat(X[:, 0].reshape(RS + 1, CS).mean(1), CS)                    # across the sock, + = side of the toe
        later = np.load(a['later'] + '_coarse.npy').astype(float); lz = np.load(a['later'] + '.npz'); lM, lT0 = lz['pin'].astype(float), float(lz['T'][0])
        O0, O1 = 2.3, 4.4                                                                    # out of the picture from 2.1 to 4.8 s: there it goes over into the other bake
    Tstart = float(a.get('from', -3.))
    pin = Pin(T4((0, -.0020, -.018), QUARTER))
    x = SOCK_X + float(line.travel(Tstart))
    M = pin.at(x, Tstart)
    y0, z0 = line.strand(np.array([x]), -.6, Tstart)
    P = P + np.array([x, y0[0], z0[0]])
    C = Cloth(P, np.zeros_like(P), more=int(a.get('more', 4)), other=P, stiff=6.)
    C.w[led] = 0
    loc = (P[led] - M[:3, 3]) @ M[:3, :3]
    set_ = [float(k) for k in '.12,.02,.05,-80'.split(',')]
    d = np.load(ROOT + '/heron/tip_catch.npz'); TP = d['P'].astype(float)                     # the same path object as in the approved flight
    ax = np.array([math.cos(math.radians(-13)), math.sin(math.radians(-13)), 0]); front = TP[np.argmax(TP @ ax)]
    old = flight.Path(X, front, 0, set_, 28.)
    nr = np.hypot(*(TP[:, :2] - old.lay[:2]).T) < .06
    old = flight.Path(X, front, TP[nr, 2].max(), set_, 28.)
    way, Mb = None, None
    frames = round((float(a.get('to', IN1)) - Tstart) * 60)
    seq, Ts, pins, info = [C.P.copy()], [Tstart], [(M, OPEN)], []
    whip, flut = float(a.get('whip', 17)), float(a.get('flutter', 2))
    if 'state' in a:                                                                           # go on from a saved moment
        z = np.load(a['state']); C.P[:], C.V[:], loc, pin.a, pin.v, pin.f, C.pull = z['P'], z['V'], z['loc'], z['a'], z['v'], z['f'], z['pull']
        x = SOCK_X + float(line.travel(Tstart)); seq, pins = [C.P.copy()], [(pin.at(x, Tstart), OPEN)]
    for f in range(frames):
        if 'keep' in a and f == round((float(a['keep']) - Tstart) * 60):
            np.savez(out.replace('.npz', '_state.npz'), P=C.P, V=C.V, loc=loc, a=pin.a, v=pin.v, f=pin.f, pull=C.pull)
        for s in range(SUB):
            t = Tstart + (f * SUB + s + 1) * H
            on = t < BREAK
            x = SOCK_X + float(line.travel(min(t, BREAK)))
            weak = s5(14.30, 14.88, t)
            c = C.P.mean(0); vm = C.V.mean(0)
            if on:
                pin.step(C.pull if t > Tstart + .1 else np.array([0, 0, -.45]), weak)
                M1 = pin.at(x, t)
                if first and t > O0:
                    w = (t - lT0) * 60; j = min(int(w), len(lM) - 2); w -= j; b = s5(O0, O1 - .3, t)
                    M1 = M1 * (1 - b) + (lM[j] * (1 - w) + lM[j + 1] * w) * b; U_, _, V_ = np.linalg.svd(M1[:3, :3]); M1[:3, :3] = U_ @ V_
                    loc = loc + (((later[j] * (1 - w) + later[j + 1] * w)[led] - M1[:3, 3]) @ M1[:3, :3] - loc) * min(1., 4. * b / max((O1 - t) / H + 4., 4.))
                C.lead[led] = loc @ M1[:3, :3].T + M1[:3, 3]
                M = M1
            elif C.w[led][0] == 0:
                C.w[:] = 1.; Mb = M
            # air on the line
            U, ro = weather(t, x)
            fill = s5(14.36, 14.62, t) * (1 - s5(15.02, 15.32, t))                                # the gust that fills it and tears it off
            U += float(a.get('fill', 3.5)) * fill; ro *= 1 - .5 * fill
            dr = np.array([-.25, -1., .10]) * (1 - s5(13.7, 14.5, t)) + np.array([-.60, -.80, .16]) * s5(13.7, 14.5, t) + fill * np.array([-.22, .20, .06])
            ph = C.P - (np.array([x, -.75, 8.9]) if on else c) + np.array([t * 1.7, t * 1.1, 0])
            wv = waves(ph, t)
            air = dr * U * (1 + .12 * math.sin(t * 5.1 + 1)) + wv * ro
            g = s5(15.10, 15.8, t); gr = s5(15.10, 16.3, t); b = s5(15.02, 15.7, t)
            if b > 0:                                                                          # carried by the air as in flight.py
                fa = wool.wind_at(ph, t, 1.2, .6 + 1.5)
                fa = vm + np.array([.5, .9, 4.2]) * (1 + .25 * math.sin(t * 5.3) + .15 * math.sin(t * 8.9 + 1)) + (fa - fa.mean(0)) * flut
                air = air * (1 - b) + b * fa
            quad = float(a.get('quad', .4)) * (.7 * s5(6.2, 7., t) + .3 * s5(9.7, 11., t)) * (1 - s5(14.3, 14.6, t)) + s5(14.3, 14.6, t) * (1 - s5(15.05, 15.3, t))
            if first: quad = float(a.get('oquad', .6)) * (1 - s5(2.3, 4., t))
            acc = C.drag(air, quad) + np.array([0, 0, -9.81]) - (C.V - (vm if not on else 0)) * .55
            if fill > 0:                                                                       # filled with air it is a bag: pushed along whichever way it is turned
                q = np.repeat(np.arange(RS + 1) / RS, CS)[:, None]
                acc = acc + fill * float(a.get('push', 9)) * (.55 + .7 * q) * (1 + .22 * math.sin(t * 41.) + .15 * math.sin(t * 67. + 1)) * np.array([-.86, -.42, .22 + .10 * math.sin(t * 29.)])
            if t > 15.10:
                r = C.P - c
                if way is None:
                    Us, _, Vt = np.linalg.svd(r.T @ XC); Rc = Us @ np.diag([1, 1, np.linalg.det(Us @ Vt)]) @ Vt
                Rc = turn_of(r.T @ XC, Rc)
                if way is None:
                    way = Way(old, t, c, vm, a)
                    way.off = Rc @ way.R(t).T
                w = np.linalg.solve(np.einsum('ij,ij->', r, r) * np.eye(3) - r.T @ r, cross(r, C.V - vm).sum(0))
                hard = s5(16.5, 19., t)
                al = (70. + 190. * hard) * rotvec(way.R(t) @ Rc.T) + (14. + 12. * hard) * (way.spin(t) - w)
                q = np.repeat(np.arange(RS + 1) / RS, CS)[:, None]
                e = (.35 + 1.3 * np.abs(q - .5)) * whip * (.7 + .3 * math.sin(t * 2.9) + .25 * math.sin(t * 7.1 + 2))
                acc = acc + g * e * (np.sin(2 * math.pi * (1.3 * q - 2.6 * t)) * Rc[:, 1] + .8 * np.sin(2 * math.pi * (.9 * q - 1.9 * t + .3)) * Rc[:, 0])
                lin = way.pos(t, 2) + 160. * (way.pos(t) - c) + 25. * (way.pos(t, 1) - vm)
                acc = acc + g * (lin - acc.mean(0)) + cross(np.broadcast_to(gr * al, r.shape), r)
            rp = rope_at(x, t, mu=.8 if on else .1) if t < 15.6 else None
            if on and first:
                b = 1 - s5(O0, O0 + 1., t); az = math.radians(180 + first + float(a.get('wob', 14)) * math.sin(2 * math.pi * .42 * t + .5) + 3 * math.sin(2 * math.pi * .93 * t + 2)); d_ = np.array([math.cos(az), math.sin(az), 0])
                steer(C, acc, d_[:2] * b + np.array([-.95, -.30]) * (1 - b), float(a.get('steer', 8)))
                q = (C.P * xi[:, None]).reshape(RS + 1, CS, 3).sum(1); q[:, 2] = 0; q /= np.linalg.norm(q, axis=1)[:, None] + 1e-9        # which way each ring lies
                acc += b * float(a.get('turn', 9)) * np.repeat(np.clip((np.arange(RS + 1) - 3) / 5, 0, 1)[:, None] * (d_ - q), CS, 0) * (xi / .04)[:, None]
            elif on: steer(C, acc, (-.95, -.30), float(a.get('steer', 8)))
            elif t < BREAK + .07: acc[:6 * CS] += np.array([-4., -14., 0])                       # the spring lets go: the cuff is thrown off the rope
            C.cap = float(a.get('cap', .0002)) * (1 - s5(19.3, 19.8, t))                       # the approved cloth has its two walls mixed up in places
            ge = s5(14.92, 15.22, t)                                                            # free of the pin it is limp at once
            eff = 6. * (1 - ge) + ge * (float(a.get('eff', 1.5)) + (.33 - float(a.get('eff', 1.5))) * s5(18.3, 19.2, t))
            C.move(acc, limp=6. / eff - 1, rope=rp, self_=float(a.get('self', 1)))
            if on: boards(C.P, M, OPEN + (OPENMAX - OPEN) * weak * (.6 + .4 * math.sin(t * 31)), C.w > 0)
            if first and t > O0:
                w = (t - lT0) * 60; j = min(max(int(w), 1), len(later) - 3); w -= j; e, f_, g_, h_ = later[j - 1:j + 3]
                G = f_ + .5 * w * (g_ - e + w * (2 * e - 5 * f_ + 4 * g_ - h_ + w * (3 * (f_ - g_) + h_ - e))); left = (O1 - t) / H
                C.P += (4. * s5(O0, O0 + .6, t) / (left + 4.) if left > .5 else 1.) * (G - C.P)
            if t > IN0 + .02:                                                                  # and exactly the approved cloth at 19.95
                left = (IN1 - t) / H
                k = 4. * s5(IN0, IN0 + .3, t) / (left + 4.) if left > .5 else 1.                # the distance shrinks with the fourth power: no knock at the end
                G = fl.at(t); C.P += k * (G - C.P)
        seq.append(C.P.copy()); Ts.append(Tstart + (f + 1) / 60)
        pins.append((M.copy(), OPEN + (OPENMAX - OPEN) * weak * (.6 + .4 * math.sin(t * 31)) if on else OPEN))
        if f % 30 == 29:
            lo, hi, p99 = C.stretch()
            info.append((round(Ts[-1], 2), 'middle', C.P.mean(0).round(2).tolist(), 'pin', pin.a.round(1).tolist(), 'pull N', pin.f.round(2).tolist(), 'stretch %.3f %.3f 99.5%%: %.3f' % (lo, hi, p99), 'off the way %.3f' % (np.linalg.norm(C.P.mean(0) - way.pos(Ts[-1])) if way else 0)))
    for r in info: print(*r)
    F = np.array([fine(q) for q in seq]); Ts = np.array(Ts)
    print('at 19.95 off the approved cloth, mm:', np.abs(F[-1] - fl.P[45]).max() * 1000, 'T', fl.T[45])
    T2 = np.arange(BREAK * 60, 19 * 60) / 60
    h = halves(M if Mb is None else Mb, BREAK, T2, x)
    np.savez(out, P=F.astype('f'), T=Ts, pin=np.array([p[0] for p in pins]), open=np.array([p[1] for p in pins]), T2=T2, **h)
    np.save(out.replace('.npz', '_coarse.npy'), np.array(seq, 'f'))


def pack(P):
    """Differences from picture to picture and along the knit: a third of the size, nothing lost (int16 that wraps around)."""
    P = P.reshape(len(P), sock.RS + 1, sock.CS, 3)
    for a in (0, 1, 2): P = np.diff(P, axis=a, prepend=np.zeros_like(P.take([0], a)))
    return P


def join(q):
    """a.npz (to 19.95) + the approved flight (19.95 to 25) + pieces of b, one after the other -> sock_move.npz, places in steps of 1/65000 m around the middle."""
    aa, bs = [], [np.load(k) for k in q[1:-1]]
    for k in q[0].split(','):                                                               # name.npz or name@4.4.npz = only from there on
        k, _, t = k[:-4].partition('@'); d = dict(np.load(k + '.npz')); n = int(round((float(t) - d['T'][0]) * 60)) if t else 0
        aa.append({**d, **{e: d[e][n:] for e in ('P', 'T', 'pin', 'open')}})
    # part a may be several pieces: the opening, then the bake it goes over into
    a = aa[-1]
    for b in aa[-2::-1]:
        n = int(round((a['T'][0] - b['T'][0]) * 60)); print('pieces of a meet within mm', np.abs(a['P'][0] - b['P'][n]).max() * 1000)
        a = {**a, **{k: np.concatenate([b[k][:n], a[k]]) for k in ('P', 'T', 'pin', 'open')}}
    a.update(halves(a['pin'][int(round((BREAK - a['T'][0]) * 60))].astype(float), BREAK, np.arange(BREAK * 60, 19 * 60) / 60, 0))      # as sock_bake_halves.py says now
    fl = np.load(ROOT + '/sock/flight.npz'); T0 = -1.
    k0 = int(round((T0 - a['T'][0]) * 60)); i0, i1 = int(round((IN1 - fl['T'][0]) * 60)), int(round((25. - fl['T'][0]) * 60))
    P, M, O = [a['P'][k0:-1].astype(float), fl['P'][i0:i1].astype(float)], [a['pin'][k0:-1], np.repeat(a['pin'][-1:], i1 - i0, 0)], [a['open'][k0:-1], np.repeat(a['open'][-1:], i1 - i0)]
    for i, b in enumerate(bs):
        n = int(round((bs[i + 1]['T'][0] - b['T'][0]) * 60)) if i < len(bs) - 1 else len(b['T'])
        P.append(b['P'][:n].astype(float)); M.append(b['pin'][:n]); O.append(b['open'][:n])
    M, O = np.concatenate(M), np.concatenate(O)
    P = clear(np.concatenate(P), T0, M, O)
    mid = P.mean(1, keepdims=True); L = P - mid; Q = 1 / 65000
    print('largest reach', np.abs(L).max().round(3), 'pictures', len(P), 'to second', round(T0 + (len(P) - 1) / 60, 3))
    e0 = int(round((IN1 - T0) * 60)); e1 = int(round((25. - T0) * 60)) + 1
    np.savez_compressed(q[-1], P=pack(np.round(L / Q).astype(np.int16)), mid=mid, scale=Q, T0=T0, exact0=e0, exact=L[e0:e1].astype('f'), pin=M, open=O, **{k: a[k] for k in ('old_L', 'old_R', 'old_spring')})
    v = np.linalg.norm(np.diff(P, axis=0), axis=2); d2 = np.linalg.norm(np.diff(P, 2, axis=0), axis=2) * 3600
    for t in (15., IN0, IN1, 25., *[float(b['T'][0]) for b in bs[1:]], 47., 47.5):
        i = int(round((t - T0) * 60)); w = d2[max(0, i - 14):i + 14].max(1); j = d2[i - 2:i + 1].max(1)
        print(f'seam {t:6.2f}: hardest push at it {j.max():6.0f} m/s2, around it up to {np.delete(w, slice(11, 16)).max():6.0f}')


def inner(z, op):
    """Half the gap between the two boards at height z of the clothespin."""
    return np.interp(z, [0, .009, .013, .018, .022, .031], [.0008, .0008, .0030, .0030, .0008, .0008]) + (.034 - z) * math.tan(math.radians(op * 7.5))


def boards(P, M, op, free=None, k=.3, half=.0068, skin=.0010):
    """Points inside the wood of a clothespin go out the nearest way (between the boards only as far as the rope allows). Returns the deepest one."""
    L = (P - M[:3, 3]) @ M[:3, :3]
    c = (np.abs(L[:, 1]) < half) & (L[:, 2] > -skin) & (L[:, 2] < .086) & (np.abs(L[:, 0]) < .03)
    if free is not None: c &= free
    if not c.any(): return 0.
    x, y, z = L[c].T; tn = (.034 - z) * math.tan(math.radians(op * 7.5))
    xi = np.interp(z, [0, .009, .013, .018, .022, .031, .034, .037, .040, .060, .085], [.0008, .0008, .0030, .0030, .0008, .0008, .0030, .0008, .0012, .0070, .0116]) + tn - skin
    xi = np.where(z < .034, np.maximum(xi, .0058), xi)
    xo = np.interp(z, [0, .006, .030, .034, .052, .083, .085], [.0068, .0078, .0084, .0084, .0106, .0148, .0138]) + tn + skin
    a = np.abs(x); d = np.stack([a - xi, xo - a, half - np.abs(y), z + skin], 1); m = d.argmin(1); e = d[np.arange(len(m)), m]
    ok = e > 0; e = np.where(ok, e, 0.)
    sx, sy = np.where(x < 0, -1., 1.), np.where(y < 0, -1., 1.)
    x = x + k * e * sx * ((m == 1) * 1. - (m == 0)); y = y + k * e * sy * (m == 2); z = z - k * e * (m == 3)
    if k: P[c] = np.stack([x, y, z], 1) @ M[:3, :3].T + M[:3, 3]
    return e.max()


def squeeze(q, M, op, wide=0., out=(.0035, .0085), tail=False):
    """Wool between the two boards of a clothespin stays between them: pressed together, nothing changes its order. Returns the largest push."""
    L = (q - M[:3, 3]) @ M[:3, :3]
    near = lambda v, a, b: 1 - np.clip((v - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((v - a) / (b - a), 0, 1))
    w = near(np.abs(L[:, 1]), .0095, .0165) * near(-L[:, 2], .0045, .0130) * near(L[:, 2], .031, .036) * (np.abs(L[:, 0]) < .030)
    c = w > 0
    if not c.any(): return 0.
    x, k = np.abs(L[c, 0]), .0007
    lim = np.maximum(inner(np.clip(L[c, 2], -.004, .031), op) - .0011, .0046) + wide
    if tail:                                                                                 # the end of the cuff behind the rope may sink into the far board, but never shows outside of it
        z = np.clip(L[c, 2], 0, .036)
        lim = np.where(L[c, 0] > .0015, np.interp(z, [0, .006, .030, .036], [.0068, .0078, .0084, .0086]) + (.034 - z) * math.tan(math.radians(op * 7.5)) - .0016, lim)
    w[c] *= near(x, lim + out[0], lim + out[1])                                                # further out is outside of the boards
    y = lim - k * np.logaddexp(0, (lim - x) / k)
    y = np.where(y < 0, x, y); d = (x - y) * w[c]; d[x < .001] = 0
    L[c, 0] -= np.sign(L[c, 0]) * d
    q[c] = L[c] @ M[:3, :3].T + M[:3, 3]
    return d.max()


def off_rope(q, t, r):
    y, z = line.strand(q[:, 0], -.6, t); d = np.stack([q[:, 1] - y, q[:, 2] - z], 1); l = np.linalg.norm(d, axis=1); c = l < r
    if not c.any(): return 0.
    q[c, 1:] += d[c] / l[c][:, None] * (r - l[c])[:, None]
    return (r - l[c]).max()


def clear(P, T0, M=None, O=None):
    """The fine points between the simulated ones may dip a little into rope or rubber: push them out (tenths of a millimetre)."""
    deep, sq, wood = 0., 0., [[], []]
    for k in range(len(P)):
        t = T0 + k / 60
        if IN1 - .01 < t < 25.01: continue
        q = P[k]
        if t < 15.4 or t > 43.5: deep = max(deep, off_rope(q, t, .0062))
        if M is not None and (t < 15.12 or t > 46.3):                                       # 15.0: the boards fly apart and let go
            sq = max(sq, squeeze(q, M[min(k, int(round((BREAK - T0) * 60)))] if t < 20 else M[k], O[k], .25 * max(0., t - BREAK) if t < 20 else 0., (.0035, .0085) if t < 20 else (.0085, .0140), t > 20))
            off_rope(q, t, .0050)
            if t < BREAK or t > 46.3: wood[t > 20].append(boards(q, M[k], O[k], None if t < 20 else (q - M[k][:3, 3]) @ M[k][:3, 0] < .0015, 0., .0057, 0.))
    print('fine points pushed out of the rope by up to mm', round(deep * 1000, 2))
    wood = [np.array([np.median(w), np.max(w)]) if w else np.zeros(2) for w in wood]
    print('fine points in the wood of the pins, mm: old', *np.round(wood[0] * 1000, 2), ' new', *np.round(wood[1] * 1000, 2), '(median and largest of the pictures)')
    if M is not None: print('wool pressed together between the boards by up to mm', round(sq * 1000, 2))
    return P


# ================================================================================================
if __name__ == '__main__':
    q = sys.argv[sys.argv.index('--') + 1:]
    t0 = time.time()
    if q[0] == 'pad':
        from mathutils.bvhtree import BVHTree
        import heron_move
        P, F = heron_move.tip_mesh()
        tree = BVHTree.FromPolygons(P.tolist(), F.tolist(), all_triangles=True)
        lo, hi, h = np.array([-.62, -.36, -.42]), np.array([.21, .36, .10]), .006
        n = np.ceil((hi - lo) / h).astype(int)
        d = np.full(n, 9., 'f')
        for i in range(n[0]):
            for j in range(n[1]):
                for k in range(n[2]):
                    p = lo + h * np.array([i, j, k])
                    c, nn, _, e = tree.find_nearest(p, .045)
                    if c is not None: d[i, j, k] = e if (p - np.array(c)) @ np.array(nn) >= 0 else -e
        np.savez_compressed(q[1], d=d, lo=lo, h=h)
        print('PAD', n, 'near', (d < 8).mean())
    else:
        a = dict(k.split('=', 1) for k in q if '=' in k)
        if q[0] == 'join': join(q[1:])
        if 'profile' in a:
            import cProfile, pstats
            pr = cProfile.Profile(); pr.enable(); part_a(q[1], a); pr.disable(); pstats.Stats(pr).sort_stats('tottime').print_stats(22)
        elif q[0] == 'a': part_a(q[1], a)
        elif q[0] in 'bic' and q[0] != 'pad':
            sys.modules['sock_bake'] = sys.modules['__main__']
            if q[0] == 'b': import sock_bake_b; sock_bake_b.part_b(q[1], a)
            elif q[0] == 'i': import sock_insert; sock_insert.part_i(q[1], a)
            else: import sock_drape; sock_drape.part_c(q[1], a)
    print('seconds', round(time.time() - t0, 1))
