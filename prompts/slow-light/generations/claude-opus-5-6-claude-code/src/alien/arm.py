"""The listener's right hand and forearm. Centimetres, in the hand's own frame: origin at the wrist, z along the fingers,
y out of the back of the hand, x towards the inner (stouter) thumb. The forearm runs down -z to the elbow at (0, 0, -59).
    python alien/arm.py [out.jpg] [cell]      quick look"""
from kit import *
FORE = 59.0; HANDLEN = 43.0
def _chain(base, dirs, lens):
    """Joint positions from a start point, unit directions and bone lengths."""
    P = [np.asarray(base, float)]
    for d, l in zip(dirs, lens): P.append(P[-1] + unit(d) * l)
    return np.array(P)
def _flex(d, up, deg): d, up = unit(d), np.asarray(up, float); up = unit(up - np.dot(up, d) * d); a = math.radians(deg); return math.cos(a) * d - math.sin(a) * up
def _rest(start, up, bends, lens, base):
    d, D, u = unit(start), [], np.asarray(up, float)
    for b in bends: n = _flex(d, u, b); u = unit(u - np.dot(u, n) * n); d = n; D.append(d)
    return _chain(base, D, lens)
# joints of the four digits at rest: base joint, middle joint, last joint, tip
JOINTS = {
    "f1": _rest((.055, .02, 1), (0, 1, 0), (6, 13, 9), (11.6, 8.9, 7.3), (2.05, .35, 14.7)),
    "f2": _rest((-.075, .02, 1), (0, 1, 0), (9, 12, 11), (10.7, 8.2, 7.1), (-2.0, .15, 14.0)),
    "t1": _chain((2.3, -.7, 3.2), ((.62, -.27, .74), (.46, -.14, .88), (.24, -.12, .96)), (7.7, 6.6, 6.0)),
    "t2": _chain((-2.2, -.6, 3.9), ((-.60, -.22, .77), (-.50, -.10, .86), (-.30, -.10, .95)), (6.9, 6.1, 5.7))}
UPS = {"f1": A(.03, 1, 0), "f2": A(-.05, 1, 0), "t1": A(-.42, .90, .05), "t2": A(.40, .91, .05)}          # which way the back of each digit faces
def _digit(J, up, k, tipw):
    """One digit as a tube: slim shafts, wider joints, broad flat tip. k scales thickness, tipw is the half-width of the tip."""
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(J, axis=0), axis=1))]; T = L[-1]; j1, j2 = L[1] / T, L[2] / T
    at = A(0, .5 * j1, j1 - .06, j1, j1 + .06, (j1 + j2) / 2, j2 - .045, j2, j2 + .05, lerp(j2, 1, .52), lerp(j2, 1, .80), 1)
    a = A(1.45, 1.17, 1.30, 1.45, 1.27, 1.05, 1.14, 1.28, 1.13, tipw * .84, tipw, tipw * .72) * np.r_[np.full(8, k), k, 1, 1, 1]; b = A(1.18, .92, 1.02, 1.16, .98, .82, .87, .95, .78, .62, .48, .33) * k; b0 = A(1.40, 1.30, 1.18, 1.05, 1.20, 1.10, .97, .88, .92, .94, .82, .52) * k
    e = A(2.1, 2.2, 2.3, 2.4, 2.3, 2.2, 2.3, 2.4, 2.4, 2.5, 2.5, 2.4); pts = [J[0], lerp(J[0], J[1], .5), J[1], lerp(J[1], J[2], .5), J[2], lerp(J[2], J[3], .5), J[3] - unit(J[3] - J[2]) * 1.25]
    return Tube(pts, up, a, b, b0=b0, e=e, m=60, caps=(1, 1.3), at=at), (j1, j2)
class Arm:
    def __init__(s, seed=0):
        s.J = JOINTS; s.dig = {}; s.jt = {}
        for n, k, w in (("f1", 1.0, 1.56), ("f2", .95, 1.47), ("t1", 1.12, 1.55), ("t2", .93, 1.34)): s.dig[n], s.jt[n] = _digit(s.J[n], UPS[n], k, w)
        M1, M2 = s.J["f1"][0], s.J["f2"][0]; s.M1, s.M2 = M1, M2; s.seed = seed
        s.palm = Tube([(0, 0, -1.5), (0, .05, 2.5), (.05, .15, 7), (.05, .25, 11.5), (0, .15, 15.6)], (0, 1, 0), [2.6, 2.95, 3.3, 3.7, 3.4], [1.85, 1.75, 1.55, 1.38, 1.0], b0=[1.8, 1.85, 1.75, 1.6, 1.2], a0=[2.6, 2.9, 3.25, 3.55, 3.3], e=[2.2, 2.25, 2.35, 2.4, 2.3], m=40)
        z = -A(59, 55, 48, 38, 27, 16, 8, 3, 0); s.fore = Tube([(.2, .3, -59), (.35, .25, -45), (.1, .05, -25), (0, 0, -10), (0, 0, 1)], (0, 1, 0), [4.0, 4.5, 4.85, 4.4, 3.45, 2.75, 2.5, 2.6, 2.6], [3.9, 3.95, 3.8, 3.3, 2.65, 2.12, 1.9, 1.95, 1.9], a0=[3.7, 4.3, 4.4, 3.8, 3.05, 2.6, 2.5, 2.7, 2.6], b0=[3.6, 4.1, 4.35, 3.9, 3.0, 2.3, 1.95, 1.85, 1.8], e=[2.1, 2.1, 2.1, 2.15, 2.2, 2.3, 2.45, 2.5, 2.4], m=60, caps=(3, 1), at=(z + 59) / 60); s.lines_fore = []; s._plan()
    def _plan(s):
        """Lines on the back of the hand, laid on the skin of the plain shape."""
        M1, M2 = s.M1, s.M2; f = lambda P: smin(smin(s.palm(P), smin(s.dig["f1"](P), s.dig["f2"](P), 1.3), 1.9), smin(s.dig["t1"](P), s.dig["t2"](P), .5), 1.9); s.lines_back = []; add = lambda r, h, L: s.lines_back.append((r, h, snap(f, L)))
        for M, x in ((M1, 1), (M2, -1)):
            add([1.3, 1.3, 1.25, 1.1], [.02, .10, .16, .05], [(.6 * x, 2, 1.0), (1.0 * x, 2, 5.0), (1.55 * x, 2, 9.5), M + A(0, 1.5, -1.2)])                                               # bone of the palm
            T = [(.7 * x, 2, -2.0), (.8 * x, 2, 1.2), (1.05 * x, 2, 5.5), (1.55 * x, 2, 10), M + A(-.05 * x, 1.6, -.9), M + A(0, 1.6, .5), lerp(M, s.J["f1" if x > 0 else "f2"][1], .28) + A(0, 1.2, 0)]
            add([.7, .72, .75, .75, .7, .7, .6], [.02, .07, .11, .14, .10, .08, .0], T); add([.36, .36, .36, .36, .34, .36, .3], [.02, .06, .09, .11, .07, .05, .0], T)                       # tendon: broad under the skin, a finer crest on top
        add([1.0, 1.2, 1.25, 1.0], [0, -.13, -.22, -.12], [(.0, 2, 4.0), (.02, 2, 8), (.02, 2, 11.8), (.02, 1.6, 14.6)])                                                                      # hollow between the bones
        for n, x in (("t1", 1), ("t2", -1)):
            J, U = s.J[n], unit(UPS[n]); L = [(1.4 * x, 2, -1.2), (2.2 * x, 1.7, 1.8), lerp(J[0], J[1], .45) + U * 1.2, J[1] + U * 1.25, lerp(J[1], J[2], .4) + U]; add(.75, [.02, .11, .13, .06, 0], L); add(.36, [.02, .08, .09, .05, 0], L)
        for h, L in ((.075, [(-2.2, 1.7, -3.5), (-2.1, 1.7, 1.5), (-1.45, 1.8, 5.2), (-.4, 1.8, 8.6), (.12, 1.6, 12.2)]), (.07, [(-2.1, 1.7, 1.5), (-2.75, 1.5, 5.0), (-2.75, 1.5, 9.0), (-3.0, 1.2, 12.4)]), (.065, [(2.2, 1.7, -1), (2.5, 1.6, 4.0), (2.15, 1.7, 7.4), (.8, 1.8, 9.3), (.1, 1.7, 10.8)]), (.055, [(2.5, 1.6, 4.0), (3.2, 1.3, 7.8), (3.5, 1.1, 11.4)])): add(.30, [0] + [h] * (len(L) - 2) + [0], L)       # veins
        g = s.fore                                                                       # tendons and veins of the forearm, soft and uneven
        for r, h, L in ((.95, [0, .10, .13, .10], [(1.0, 3, -21), (.95, 3, -12), (.85, 3, -5), (.8, 3, -.5)]), (.9, [0, .08, .11, .08], [(-1.0, 3, -18), (-.95, 3, -10), (-.85, 3, -4), (-.8, 3, -.5)]), (.8, [0, .07, .09, .05], [(2.6, 1.8, -18), (2.5, 2, -13), (2.2, 2, -7), (1.6, 2.4, -2)]), (.42, [0, .06, .08, .06], [(1.0, 3, -16), (.93, 3, -10), (.85, 3, -4), (.8, 3, -.5)]),
            (.9, [0, .16, .18, .05], [(.8, -3, -21), (.75, -3, -11), (.65, -3, -3), (.6, -3, .5)]), (.8, [0, .11, .13, .04], [(-.65, -3, -19), (-.6, -3, -10), (-.5, -3, -3), (-.45, -3, .4)]),
            (.36, [0, .07, .08, .07, 0], [(-1.8, 3, -36), (-2.3, 2.4, -26), (-2.0, 2.2, -16), (-2.2, 2, -9), (-2.1, 2, -3.5)]), (.34, [0, .06, .07, .06, 0], [(3.2, 2.2, -38), (2.8, 2, -27), (2.6, 1.8, -17), (2.3, 1.8, -8), (2.2, 1.8, -1)]), (.33, [0, .06, .06, 0], [(1.9, -3.4, -38), (1.8, -3, -26), (1.3, -3, -15), (1.4, -2.4, -7)])): s.lines_fore.append((r, h, snap(g, L)))
    def wrinkles(s, D, S, X, Y, j, L, half, n, depth, dorsal=True, seed=0, bow=.18):
        """Folds across a joint: a few uneven lines, deepest over the joint, curving round the sides."""
        side = smooth(.0, .75, Y) if dorsal else smooth(-.05, -.7, Y); z = (S - j) * L; w = np.exp(-(z / half) ** 2) * side; m = w > .02
        if not m.any(): return D
        rng = np.random.default_rng(seed); at = np.sort(rng.normal(0, half * .62, n)); q = z[m] - bow * np.sign(z[m]) * (X[m] ** 2) * .35; o = np.zeros(m.sum())
        for a in at: g = rng.uniform(.4, 1.1); sl = rng.uniform(-.2, .2); t = q - a - sl * X[m] - .05 * np.sin(X[m] * 3.1 + a * 40); o += g * (np.exp(-np.abs(t) / .075) - .30 * np.exp(-(t / .22) ** 2))
        D[m] += depth * o * w[m]; return D
    def field(s, P, fore=True):
        M1, M2 = s.M1, s.M2; d = s.palm(P); F = {}
        for n in s.dig:                                                                   # digits, each with its own joints and wrinkles
            t = s.dig[n]; m = ((P > t.lo - 2) & (P < t.hi + 2)).all(1); D = np.full(len(P), 50.0)
            if m.any():
                e, S, X, Y = t.full(P[m]); j1, j2 = s.jt[n]; L = np.linalg.norm(np.diff(t.C, axis=0), axis=1).sum(); k = zlib(n); up = unit(UPS[n])
                for j, (h, w) in ((j1, (.20, .95)), (j2, (.13, .75))):                   # paired knuckle bumps with the tendon between them, hollows either side
                    z = (S - j) * L; e -= h * np.exp(-(z / w) ** 2) * smooth(-.1, .6, Y) * (np.exp(-((np.abs(X) - .55) / .42) ** 2) + .55 * np.exp(-(X / .28) ** 2)); e += .10 * np.exp(-((np.abs(z) - 1.9) / .7) ** 2) * smooth(0, .6, Y)
                e -= .10 * np.exp(-(X / .26) ** 2) * smooth(0, .5, Y) * smooth(j2 + .02, j1, S)       # tendon down the back
                s.wrinkles(e, S, X, Y, j1, L, .95, 8, .11, True, k); s.wrinkles(e, S, X, Y, j2, L, .62, 6, .085, True, k + 1); s.wrinkles(e, S, X, Y, j1, L, .35, 2, .15, False, k + 2, bow=0); s.wrinkles(e, S, X, Y, j2, L, .28, 2, .12, False, k + 3, bow=0)
                e += -.10 * smooth(.2, -.5, Y) * (np.exp(-((S - j1 * .55) * L / 2.4) ** 2) + np.exp(-((S - (j1 + j2) / 2) * L / 2.0) ** 2))      # fleshy pads between the creases
                q = (S - lerp(j2, 1, .53)) * L; wd = .29 * np.sqrt(np.clip(1 - np.clip(q / 1.65, -1, 1) ** 2 * lerp(1.0, .75, q > 0), .02, 1)); nail = np.maximum(np.abs(X) / wd, np.abs(q) / 1.65); top = smooth(0, .3, Y)
                e -= top * .08 * np.exp(-((nail - 1.42) / .26) ** 2) * smooth(1.0, -.7, q); e += top * .10 * smooth(1.25, .9, nail)     # soft bed and the fold of skin round the nail
                D[m] = e
            F[n] = D
        d2 = smin(F["f1"], F["f2"], 1.3); d = smin(d, d2, 1.9); d = smin(d, F["t1"], 2.0); d = smin(d, F["t2"], 1.8)
        # skin webs between thumbs and hand
        for n, M, x in (("t1", M1, 1), ("t2", M2, -1)):
            J = s.J[n]; a, b = lerp(J[0], J[1], .55), lerp(J[1], J[2], .15); c = M + A(.7 * x, -.7, -3.2); Tn = unit(np.cross(b - a, c - a)); q = (P - a) @ Tn; C = (a + b + c) / 3 + A(0, 0, -1.2); R = axes(z=(b - a), y=Tn); d = smin(d, ellip(P, C, (2.6, .42, 3.9), R), 1.7)
        # back of the hand: knuckles, bones, tendons, veins
        for M, x in ((M1, 1), (M2, -1)): d = smin(d, ellip(P, M + A(0, .30, -.1), (1.36, 1.12, 1.6)), 1.3)
        for r, h, L in s.lines_back: stroke(d, P, L, r, h, "soft", m=40)
        # palm: pads at the thumbs and under the fingers, hollow in the middle
        for x, k in ((1, 1.0), (-1, .85)): d = smin(d, ellip(P, (2.15 * x, -1.25, 5.4), (1.5 * k, 1.05 * k, 3.6 * k), axes(z=(.35 * x, -.1, 1), y=(0, 1, 0))), 1.6); d = smin(d, ellip(P, (1.8 * x, -.62, 13.0), (1.9, .95, 1.9)), 1.6)
        d += .25 * np.exp(-(((P - A(0, -1.9, 8.6)) / A(1.2, 1.4, 3.2)) ** 2).sum(1))
        for L, h in (([(3.2, -1.2, 11.2), (1.2, -1.9, 11.4), (-1.2, -1.9, 10.8), (-3.0, -1.2, 11.4)], .16), ([(2.2, -1.9, 10.2), (.9, -2.2, 7.4), (.6, -2.2, 4.0), (.9, -2.0, 1.6)], .15), ([(-2.0, -1.9, 9.8), (-.8, -2.2, 7.2), (-.6, -2.2, 4.2)], .13), ([(2.5, -1.3, .2), (0, -2.0, .5), (-2.5, -1.3, .2)], .14), ([(2.5, -1.3, -.6), (0, -2.0, -.35), (-2.5, -1.3, -.5)], .09)): stroke(d, P, L, .30, -h, "line", taper=.15); stroke(d, P, L, .8, -h * .5, "soft", taper=.2)
        if fore:
            f = s.fore(P)
            for L, r, h in (([(1.2, 3.9, -57), (2.0, 4.0, -45), (1.5, 3.1, -30), (.9, 2.35, -18)], [1.9, 2.3, 2.0, 1.2], [.1, .45, .35, 0]), ([(-2.0, 3.4, -56), (-2.4, 3.4, -42), (-1.8, 2.7, -28), (-1.2, 2.2, -17)], [1.6, 2.0, 1.7, 1.0], [.1, .34, .28, 0]), ([(4.0, .8, -58), (4.8, .2, -44), (4.0, -.4, -30), (3.0, -.6, -18)], [1.8, 2.4, 2.0, 1.2], [.1, .5, .3, 0]), ([(1.5, -4.0, -54), (1.4, -4.3, -42), (1.0, -3.3, -28), (.7, -2.5, -17)], [2.0, 2.4, 2.0, 1.1], [.1, .4, .25, 0]), ([(-2.8, -3.1, -54), (-3.0, -3.0, -42), (-2.5, -2.4, -28), (-2.0, -2.0, -17)], [1.8, 2.2, 1.8, 1.0], [.1, .35, .2, 0])): stroke(f, P, L, r, h)        # muscle bellies
            for L, r, h in (([(-.3, 4.1, -56), (-.3, 3.8, -44), (-.2, 2.95, -30), (0, 2.3, -18)], .75, -.20), ([(3.4, 2.7, -56), (3.9, 2.4, -44), (3.0, 1.9, -30)], .7, -.18), ([(-4.0, 1.0, -57), (-4.35, .6, -42), (-3.6, .3, -25), (-3.0, .2, -10)], .8, .16)): stroke(f, P, L, r, h, taper=.15)      # grooves between them, and the long edge of the bone
            for r, h, L in s.lines_fore: stroke(f, P, L, r, h, "soft", m=40)
            f = smin(f, ellip(P, (-2.0, .55, -2.0), (.95, 1.1, 1.7)), 1.6); f = smin(f, ellip(P, (2.05, .0, -1.4), (.95, 1.3, 1.6)), 1.6); f = smin(f, ellip(P, (-.5, 3.0, -58.5), (1.9, 1.7, 2.6)), 1.6)     # wrist bones, point of the elbow
            d = smin(d, f, 1.4)
        return d
    def nails(s, nu=26, nv=60):
        """Narrow keeled nails, one closed blade per digit: {digit: (points, quads)}."""
        out = {}
        for n, k in (("f1", 1.0), ("f2", .95), ("t1", 1.05), ("t2", .9)):
            t = s.dig[n]; L = np.linalg.norm(np.diff(t.C, axis=0), axis=1).sum(); j2 = s.jt[n][1]; q = np.linspace(-1.75, 1.55, nv) * k; S = np.clip(lerp(j2, 1, .53) + q / L, 0, 1); x = np.linspace(0, 1, len(t.C)); g = lambda A_: np.stack([np.interp(S, x, A_[:, i]) for i in range(3)], 1)
            C, U, V, T = g(t.C), unit(g(t.U)), unit(g(t.V)), unit(g(t.T)); C = C + T * np.maximum(q - (1 - lerp(j2, 1, .53)) * L, 0)[:, None]; b = np.interp(S, x, t.b1); u = np.linspace(0, 1, nv); w = .27 * k * np.clip(np.sin(np.pi * np.clip(lerp(.10, 1.0, u), 0, 1)) ** .55, .04, 1) * lerp(1.05, .85, u); lift = -.06 + .20 * smooth(0, .5, u) + .10 * smooth(.6, 1, u)
            a = np.linspace(0, 2 * np.pi, nu, endpoint=False); X = np.cos(a)[None] * w[:, None]; keel = (1 - np.abs(np.cos(a))) ** .8; H = np.where(np.sin(a) > 0, .17 * keel, -.10 * np.abs(np.sin(a)))[None] * (.35 + .65 * np.sin(np.pi * np.clip(u * .9 + .08, 0, 1)) ** .5)[:, None]; drop = -(X / 1.5) ** 2 * .35
            Pn = C[:, None] + U[:, None] * X[..., None] + V[:, None] * (b[:, None] + lift[:, None] + H + drop)[..., None]; i = np.arange(nv * nu).reshape(nv, nu); Q = np.stack([i[:-1], np.roll(i, -1, 1)[:-1], np.roll(i, -1, 1)[1:], i[1:]], -1).reshape(-1, 4); P = Pn.reshape(-1, 3); c0, c1 = len(P), len(P) + 1; P = np.r_[P, Pn[0].mean(0)[None], Pn[-1].mean(0)[None]]
            Q = np.r_[Q, np.stack([np.full(nu, c0), np.roll(i[0], -1), i[0], i[0]], 1), np.stack([np.full(nu, c1), i[-1], np.roll(i[-1], -1), np.roll(i[-1], -1)], 1)]; N = normals(P, Q); Q = Q if ((P - P.mean(0)) * N).sum() > 0 else Q[:, ::-1]; out[n] = (P, Q)
        return out
    def mesh(s, h=.12, z0=-59, size=None, say="arm"): return mesh(s.field, A(-14, -10, z0 - 4), A(15, 9, 45), h, size=size, lmax=5, say=say)
def zlib(n): return sum(map(ord, n)) * 7
if __name__ == "__main__":
    import sys; out = sys.argv[1] if len(sys.argv) > 1 else "look/alien/_hand.jpg"; h = float(sys.argv[2]) if len(sys.argv) > 2 else .12
    t = time.time(); a = Arm(); V, Q = a.mesh(h, -59, size=lambda P: np.where(P[:, 2] < -14, 3 * h, h)); S = Scene([(V, Q, (.36, .33, .30))] + [(v, q, (.10, .085, .075)) for v, q in a.nails().values()], amb=.8); key = (.7, .75, .6); pics, lab = [], []
    for n, e, tg, f, up, sun in (("back, as we see it", (0, 65, 18), (0, 0, 20), 40, (0, 0, 1), key), ("palm", (0, -95, 18), (0, 0, 20), 28, (0, 0, 1), (.5, -.75, .6)), ("inner side", (95, 10, 18), (0, 0, 20), 28, (0, 0, 1), (.6, .8, .5)), ("three-quarter", (-60, 72, 26), (0, 0, 20), 28, (0, 0, 1), (.8, .5, .7)), ("knuckles", (18, 40, 30), (0, 0, 18), 34, (0, 0, 1), (.9, .25, .6)), ("arm", (30, 170, -10), (0, 0, -9), 38, (0, 0, 1), key)): pics.append(S.view(persp(e, tg, f, up), 760, 760, sun=sun, bg=(.05, .06, .09))); lab.append(n)
    sheet(out, pics, 3, lab); print(f"{time.time() - t:.0f} s")
