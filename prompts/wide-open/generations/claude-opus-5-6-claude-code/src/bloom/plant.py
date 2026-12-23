"""Grows the trees out of the posts: bark, roots, limbs, twigs, leaves, ferns, stalks and orchids, every point with its hour of birth. numpy only.
tree(k) -> dict of Mesh: wood, green (stalks), leaf, flower, and the points for the moss. k = 0 to 7, the post at angle 22.5 + 45 k degrees (1 = front right, 2 = front left).
Two clocks: births are given in film seconds; api.py runs the clock T."""
import math
import numpy as np
from shapes import EYE, KINDS, Mesh, arclen, bezier, blade, even, fern, orchid, quads, st, tube, unit

BEAT = 60 / 137.0
R0, TOP = .108, 5.20                     # radius and height of maloca's inner posts (api.py passes the real ones)
SEATS = np.array([[1.85 * math.cos(math.radians(-90 + 36 * k)), 1.85 + 1.85 * math.sin(math.radians(-90 + 36 * k))] for k in range(10)])
LEFT, RIGHT = 2, 1
HEIGHT = None                            # bark height map, set by build.py


def post(k):
    a = math.radians(22.5 + 45 * k); return np.array([4.4 * math.cos(a), 4.4 * math.sin(a), 0.0])


def beat(t, up=True):
    """The next beat at or after t."""
    return math.ceil(t / BEAT - 1e-6) * BEAT


def barkmap(u, v):
    """Height 0 to 1 at metres (u round, v along); the texture repeats every .8 m."""
    h = HEIGHT; n = h.shape[0]; x = (np.asarray(u) / .8 % 1) * n; y = ((1 - np.asarray(v) / .8) % 1) * n; i, j = np.floor(y).astype(int), np.floor(x).astype(int); a, b = y - i, x - j
    g = lambda p, q: h[p % n, q % n]; return (g(i, j) * (1 - b) + g(i, j + 1) * b) * (1 - a) + (g(i + 1, j) * (1 - b) + g(i + 1, j + 1) * b) * a


def rough(r, s, n=4, amp=1.0, wave=.5):
    """A wandering line along s: smooth random sum with waves of about `wave` metres."""
    o = 0
    for i in range(n):
        f = 2 * math.pi / (wave / 1.9 ** i); o = o + np.sin(s * f * r.uniform(.8, 1.2) + r.uniform(0, 6.28)) / 1.75 ** i
    return o * amp / 1.6


class Branch:
    def __init__(s, P, R, birth, a1=None, b1=None, a2=None, b2=None, level=1, flex=0.0):
        n = len(P); z = np.zeros((n, 3)); s.P, s.R, s.birth, s.level = P, R, birth, level; s.a1 = z if a1 is None else np.broadcast_to(a1, (n, 3)); s.b1 = birth if b1 is None else np.broadcast_to(b1, n)
        s.a2 = z if a2 is None else np.broadcast_to(a2, (n, 3)); s.b2 = birth if b2 is None else np.broadcast_to(b2, n); s.flex = np.broadcast_to(flex, n); s.s = arclen(P)

    def at(s, i): return dict(a1=s.a1[i], b1=s.b1[i], a2=s.a2[i], b2=s.b2[i], flex=s.flex[i])


def births(s, t0, dur, sharp=1.5):
    """Quick at first, slower to the tip."""
    return t0 + dur * (1 - (1 - np.clip(s / s[-1], 0, 1)) ** (1 / sharp))


def bend(P, s, amp, r, down=.7):
    """How a young branch differs from its settled shape: it droops and leans, more to the tip."""
    T = unit(np.gradient(P, axis=0)); side = unit(r.normal(size=3) + np.array([0, 0, -down * 1.6])); side = unit(side - T.mean(0) * (side @ T.mean(0))); L = s[-1]; return side * (amp * L * (s / L) ** 1.6)[:, None]


class Tree:
    def __init__(s, k, detail=1.0, seed=0, start=14.015, limbs=(), knots=(), roots=0, root_t=15.6, singles=(), wraps=0, wrap_t=14.0, at=None):
        s.k, s.r, s.d = k, np.random.default_rng(900 + k + seed), detail; s.c = post(k if at is None else at); s.extra = at is not None; s.wood, s.green, s.leaf, s.flower = Mesh(), Mesh(), Mesh(), Mesh(); s.moss = []; s.count = dict(flowers=0, leaves=0)
        s.bark(knots); [s.wrap(i, wraps, wrap_t) for i in range(wraps)]; [s.root(i, roots, root_t) for i in range(roots)]
        for l in limbs: s.limb(**l)
        for q in singles: s.single(*q)

    # ---- bark that closes over the smooth post
    def bark(s, knots):
        r, d = s.r, s.d; nt, nz = int(110 * d) // 2 * 2, int(TOP / (.0125 / d)); a = np.linspace(0, 2 * np.pi, nt, endpoint=False); z = np.linspace(-.02, TOP, nz); A, Z = np.meshgrid(a, z); w = A * R0; ph = r.uniform(0, 6.28, 8)
        h = barkmap(A / (2 * np.pi) * .8, Z + .37 * s.k); flute = sum(np.sin(A * m + ph[m] + Z * (.9 - .2 * m) + .5 * np.sin(Z * 1.7 + ph[m + 2])) / m for m in (2, 3, 5)) * .009; flare = np.exp(-Z / .16) * (.075 + .055 * np.sin(A * 5 + ph[6]) + .03 * np.sin(A * 3 + ph[7]))
        thick = .012 + .036 * h ** 1.3 + flute + .012 * np.sin(Z * 2.3 + ph[0]) + flare; rad = R0 + np.maximum(thick, .009); b = np.full(A.shape, 99.0)
        for (kz, ka, t, v) in knots:
            da = (A - ka + np.pi) % (2 * np.pi) - np.pi; dist = np.sqrt((da * R0 * 1.5) ** 2 + ((Z - kz) * np.where(Z > kz, .62, 1.25)) ** 2); b = np.minimum(b, t + dist / v)
            bulge = .050 * np.exp(-(dist / .11) ** 2); rad = rad + bulge * (kz > .3)
        crack = .22 * (1 - h) + .07 * np.sin(A * 7 + Z * 9 + ph[1]) + .06 * np.sin(A * 4 - Z * 17 + ph[2]); b = b + crack
        D = np.stack([np.cos(A), np.sin(A), 0 * A], -1); V = s.c + D * rad[..., None] + np.array([0, 0, 1.0]) * Z[..., None]; P0 = s.c + D * (R0 * .45) + np.array([0, 0, 1.0]) * (Z - .05)[..., None]
        s.knot = b; s.kz, s.ka = z, a; s.rad = rad
        if s.extra: return
        s.wood.add(V, quads(nz, nt, True), p0=P0.reshape(-1, 3), birth=b.ravel(), dur=np.full(b.size, .42), a1=np.zeros(3), b1=0, a2=np.zeros(3), b2=0, flex=0, st_=np.stack([A / (2 * np.pi), (Z + .37 * s.k) / .8, 0 * A], -1).reshape(-1, 3), thin=0, bare=(np.exp(-Z / .5) * .3).ravel())
        n = int(9000 * d); i, j = r.integers(0, nz, n), r.integers(0, nt, n); keep = (np.sin(A[i, j] * 2 + ph[3] + Z[i, j] * 1.3) + .6 * np.sin(Z[i, j] * 4 + ph[4]) + 1.0 * np.exp(-Z[i, j] / .4) + r.uniform(-.7, .7, n)) > .95; i, j = i[keep], j[keep]
        s.moss.append((V[i, j] - D[i, j] * .003, D[i, j], b[i, j] + .55 + r.uniform(0, .8, len(i)), r.uniform(.45, 1.0, len(i)), np.zeros((len(i), 3)), b[i, j], np.zeros(len(i))))

    def born(s, z, ang):
        i = np.abs(s.kz - z).argmin(); j = np.abs((s.ka - ang + np.pi) % (2 * np.pi) - np.pi).argmin(); return s.knot[i, j], s.rad[i, j]

    # ---- wood of a branch
    def tubes(s, B, sides, bump=0.0, flat=None, late=True, moss=0.0, bare=0.0):
        r = s.r; n = len(B.P); off = r.uniform(0, 5, 2); a = np.linspace(0, 1, sides, endpoint=False); lap = max(1, round(2 * math.pi * B.R[0] / .8 * 2)) / 2; u = a[None] * lap * .8 + off[0]; v = B.s[:, None] + off[1]
        h = barkmap(np.broadcast_to(u, (n, sides)), np.broadcast_to(v, (n, sides))) if bump else 0; V, F, A, S = tube(B.P, B.R, sides, h * bump * np.minimum(1, B.R / .02)[:, None] if bump else None, flat)
        e = lambda x: np.repeat(x, sides, 0); s.wood.add(V, F, p0=e(B.P), birth=e(B.birth), dur=e(.26 + .30 * np.minimum(1, B.R / .03)), a1=e(B.a1), b1=e(B.b1), a2=e(B.a2), b2=e(B.b2), flex=e(B.flex), st_=np.stack([np.broadcast_to(u / .8, (n, sides)), np.broadcast_to(v / .8, (n, sides)), 0 * A], -1).reshape(-1, 3), thin=e(1 - st(.004, .020, B.R)), bare=bare)
        if moss:
            m = int(moss * B.s[-1] * s.d); i, j = r.integers(0, n, m), r.integers(0, sides, m); q = V[i, j]; N = unit(q - B.P[i]); patch = np.sin(B.s[i] * 9 + off[0] * 7) + .6 * np.sin(B.s[i] * 23 + off[1] * 5); keep = N[:, 2] * 1.3 + patch * .7 > r.uniform(.5, 1.3, m); i, q, N = i[keep], q[keep], N[keep]; s.moss.append((q - N * .002, N, B.birth[i] + .5 + r.uniform(0, .8, len(i)), r.uniform(.4, .95, len(i)) * np.minimum(1, B.R[i] / .02 + .3), B.a1[i], B.b1[i], B.flex[i]))

    def root(s, i, n, t0):
        """Flows out over the boards, keeps clear of the seats, forks."""
        r = s.r; inward = math.atan2(-s.c[1], -s.c[0]); ang = inward + (i + .5 - n / 2) * 2 * math.pi / n + r.normal(0, .12); L = r.uniform(1.2, 2.5) * (1 if abs((ang - inward + np.pi) % (2 * np.pi) - np.pi) < 1.8 else .7)

        def walk(p, ang, L, r0, t, lv):
            P, step = [p.copy()], .025; turn = 0
            for q in range(int(L / step)):
                turn = turn * .86 + r.normal(0, .085); d = P[-1][:2] - SEATS; m = np.linalg.norm(d, axis=1); j = m.argmin()
                if m[j] < .62: away = math.atan2(d[j, 1], d[j, 0]); turn += .10 * math.sin(away - ang) * (.62 - m[j]) / .2
                ang += turn * .55; P.append(P[-1] + step * np.array([math.cos(ang), math.sin(ang), 0]))
            P = np.array(P); x = np.linspace(0, 1, len(P)); R = r0 * (1 - x) ** .75 * (1 + .12 * rough(r, x * L, 3, 1, .25)) + .0022; P[:, 2] = np.where(lv == 0, .10 * np.exp(-x * L / .10), 0) + R * .32 + .006 * np.abs(rough(r, x * L, 3, 1, .3)) * (1 - x)
            B = Branch(P, R, births(arclen(P), t, .5 + .55 * L, 1.35), level=2); s.tubes(B, max(6, int((10 if lv == 0 else 6) * s.d)) // 2 * 2, .010, .66, moss=70 if lv == 0 else 14, bare=.85)
            if lv < 2:
                for q in range(r.integers(1, 3 if lv else 4)):
                    w = r.uniform(.22, .75); m = int(w * len(P)); sg = r.choice([-1, 1]); h = np.arctan2(*(P[min(m + 2, len(P) - 1)] - P[m - 1])[[1, 0]]); walk(P[m] * [1, 1, .6], h + sg * r.uniform(.4, .8), L * (1 - w) * r.uniform(.6, .95), R[m] * .68, B.birth[m] + .03, lv + 1)
        d = np.array([math.cos(ang), math.sin(ang), 0]); walk(s.c + d * (R0 + .02), ang, L, r.uniform(.034, .056), t0 + r.uniform(0, .5), 0)

    def wrap(s, i, n, t0):
        """A thick climbing root that winds up the post from the floor, swelling as it goes."""
        r = s.r; H = r.uniform(2.3, 3.9); m = 200; z = np.linspace(-.02, H, m); turn = r.choice([-1, 1]) * r.uniform(.25, .75); a = i * 2 * math.pi / n + r.uniform(-.3, .3) + turn * 2 * math.pi * z / H + .20 * rough(r, z, 3, 1, .9)
        rad = R0 + .040 + .013 * rough(r, z, 3, 1, .5) + .16 * np.exp(-np.maximum(z, 0) / .10); P = even(s.c + np.stack([np.cos(a) * rad, np.sin(a) * rad, z], 1), .018); q = arclen(P); x = q / q[-1]; r0 = r.uniform(.024, .042); R = r0 * (1 - x) ** .45 * (1 + .14 * rough(r, q, 3, 1, .3)) + .003
        B = Branch(P, R, births(q, t0 + r.uniform(0, .22), r.uniform(.8, 1.25), 1.15)); s.tubes(B, max(8, int(12 * s.d)) // 2 * 2, r0 * .5, moss=200)
        for k in range(3): s.sub(B, int(r.uniform(.45, .97) * (len(P) - 1)), unit(P[int(.7 * len(P))] * [1, 1, 0] - s.c * [1, 1, 0] + r.normal(0, .06, 3) + [0, 0, .08]), r.uniform(.25, .5), 1.0)

    # ---- limbs, twigs
    def limb(s, z, to, r0=.036, t=14.3, dur=1.3, lift=.35, subs=7, sprays=5, leaves=1.0, bow=.16, fade=.12, look=1.0, ferns=1, bigs=(), sharp=1.5):
        r = s.r; to = np.asarray(to, float); flat = to[:2] - s.c[:2]; ang = math.atan2(flat[1], flat[0]); a = s.c + np.array([math.cos(ang) * R0 * .85, math.sin(ang) * R0 * .85, z - .24]); L = np.linalg.norm(to - a);          # it leaves the trunk like a real limb: first up along the bark, then out
        out = unit([math.cos(ang), math.sin(ang), lift * 2.2])
        P = bezier(a, a + np.array([0, 0, .30]) + out * L * .20, to - unit([math.cos(ang), math.sin(ang), -.25]) * L * .30 + r.normal(0, .05, 3) * L, to, 200); q = arclen(P); e = st(0, .25, q / q[-1])[:, None]
        P = P + e * np.stack([rough(r, q, 4, .040, .8), rough(r, q, 4, .040, .8), rough(r, q, 4, .034, .7)], 1); P = even(P, .015 / s.d ** .5); q = arclen(P); x = q / q[-1]
        R = r0 * (1 - x) ** .62 * (1 + .08 * rough(r, q, 3, 1, .3)) + .0030; R = (R + r0 * .42 * np.exp(-((q - .20) / .12) ** 2)) * (.20 + .80 * st(.0, .22, q)); b = births(q, t, dur, sharp); B = Branch(P, R, b, bend(P, q, bow, r), b, flex=(q / q[-1]) ** 1.4 * .9)
        s.tubes(B, max(8, int((20 if s.extra else 16) * s.d)) // 2 * 2, .55 * r0 * .55, moss=420)
        turn = r.uniform(0, 6.28); T, U, W = np.gradient(P, axis=0), None, None; T = unit(T); side = unit(np.cross(T, [0, 0, 1.0])); up = np.cross(side, T)
        for i in range(subs):
            w = .16 + .80 * (i + r.uniform(.2, .8)) / subs; m = int(w * (len(P) - 1)); turn += 2.4 + r.normal(0, .3); o = side[m] * math.cos(turn) + up[m] * math.sin(turn) * .75 + np.array([0, 0, .15]); d = unit(T[m] * r.uniform(.55, 1.0) + unit(o)); s.sub(B, m, d, L * r.uniform(.20, .34) * (1.12 - .55 * w), leaves)
        s.sub(B, len(P) - 2, unit(T[-2] + r.normal(0, .25, 3)), L * .14, leaves, tip=True)
        for i in range(sprays):
            w = .10 + .84 * (i + r.uniform(.15, .85)) / sprays; m = int(w * (len(P) - 1)); s.spray(B, m, look)
        for (w, bt, kind, size, drop, many) in bigs:                                     # orchids the size of a hand, one a beat, on a stalk that hangs from the branch
            m = int(w * (len(P) - 1)); e = unit(EYE - P[m]); s.spray(B, m, 1.6, kind, many, 14.015 + (bt - 32) * BEAT, max(drop, .08), e * .55 + r.normal(0, .12, 3) + np.array([0, 0, -1.0 if drop > .12 else .1]), size)
        for i in range(ferns): s.ferns(B, int(r.uniform(.05, .5) * (len(P) - 1)))

    def sub(s, B, m, d, L, leaves, tip=False, level=2):
        r = s.r; a = B.P[m]; g = np.array([0, 0, r.uniform(-.25, .5)]); P = bezier(a, a + d * L * .35, a + d * L * .72 + g * L * .22 + r.normal(0, .06, 3) * L, a + d * L + g * L * .5 + r.normal(0, .08, 3) * L, 60); q = arclen(P); P = P + (st(0, .3, q / q[-1]) * L)[:, None] * np.stack([rough(r, q, 3, .028, .22) for _ in range(3)], 1); P = even(P, .018 if level == 2 else .028); q = arclen(P); x = q / q[-1]
        r0 = min(B.R[m] * .72, .016 if level == 2 else .0055); R = r0 * (1 - x) ** .6 + .0016 + r0 * .5 * np.exp(-q / .02) * st(-.004, .012, q); b = births(q, B.birth[m] + .02, .22 + .55 * L); own = bend(P, q, .30, r)
        C = Branch(P, R, b, B.a1[m], B.b1[m], own if level == 2 else B.a2[m] + own * .5, b if level == 2 else B.b2[m], level, B.flex[m] + x * (.8 if level == 2 else .5)); s.tubes(C, (8 if s.extra else 6) if level == 2 else 4, .004 if level == 2 else 0)
        if level == 2:
            for i in range(int(3 + L * 5)):
                w = r.uniform(.2, .92); k = int(w * (len(P) - 1)); T = unit(P[min(k + 1, len(P) - 1)] - P[k - 1]); o = unit(np.cross(T, r.normal(size=3))); s.sub(C, k, unit(T * .7 + o), L * r.uniform(.22, .42), leaves, level=3)
        n = int((L / .030 if level == 3 else L / .050) * leaves + 1.5); turn = r.uniform(0, 6)
        for i in range(n):
            w = 1.0 if i == n - 1 else r.uniform(.25, 1); k = min(int(w * (len(P) - 1)), len(P) - 2); T = unit(P[k + 1] - P[k]); turn += 2.4; e = unit(np.cross(T, [.2, .1, 1.0])); f = np.cross(e, T); o = e * math.cos(turn) + f * math.sin(turn); s.leafat(C, k, unit(T * r.uniform(.5, 1.1) + o), r.uniform(.075, .150) * (1.0 if level == 3 else .9))

    # ---- things that unroll
    def frond(s, B, m, X, Z, geo, F, UV, L, arch, t, dur, hue):
        X = unit(X); Z = unit(Z - X * (Z @ X)); n = len(UV); q = B.at(m); s.leaf.add(B.P[m] + X * geo["s"][:, None] + np.cross(Z, X) * geo["side"][:, None], F, foot=B.P[m], along=X, up=Z, size=L, arch=arch, birth=t, dur=dur, st_=UV, tint=np.asarray(hue, float), **geo, **q); s.count["leaves"] += 1

    def leafat(s, B, m, d, L):
        r = s.r; young = r.random() < .16; G, F, UV = blade(*((10, 5) if s.extra else (7, 3) if s.d > .9 else (6, 3)), L, L * r.uniform(.36, .48), 1 if young else 0, r); Z = np.array([0, 0, 1.0]) * .8 + r.normal(0, .35, 3) + unit(EYE - B.P[m]) * .25; s.frond(B, m, d, Z, G, F, UV, L, -r.uniform(.5, 1.5) / L * .8, B.birth[m] + r.uniform(.02, .26), r.uniform(.45, .75), (r.normal(0, .012), r.uniform(.85, 1.12), r.uniform(.75, 1.25)))

    def ferns(s, B, m, n=5):
        r = s.r; turn = r.uniform(0, 6)
        for i in range(n):
            turn += 2.4 * r.uniform(.8, 1.2); L = r.uniform(.22, .40); d = unit([math.cos(turn), math.sin(turn), r.uniform(.5, 1.1)]); G, F, UV = fern(L, L * .42, r, 14); s.frond(B, m, d, np.array([0, 0, 1.0]) + r.normal(0, .15, 3) - .4 * d * [1, 1, 0], G, F, UV, L, -r.uniform(1.2, 2.0) / L, B.birth[m] + .25 + .10 * i + r.uniform(0, .2), r.uniform(1.0, 1.4), (r.normal(0, .01), 1.0, r.uniform(.85, 1.25)))

    # ---- orchids
    def flowerat(s, Q, face, size, kind, t, stem, q, roll=None, come=None):
        """come = when its stalk has reached this place: no bud before that."""
        r = s.r; lead = .62 if come is None else min(.62, max(.12, t - come)); face = unit(face); (p1, p2, p3), F, UV, late = orchid(kind, r, (1.2 if s.extra else .85) if size > .074 else .75 if s.extra else .48); up = unit(np.array([0, 0, 1.0]) - face * face[2] + 1e-3); a = r.normal(0, .22) if roll is None else roll; x = np.cross(up, face); up, x = up * math.cos(a) + x * math.sin(a), x * math.cos(a) - up * math.sin(a); M = np.stack([x, up, face]) * size
        C = Q + stem; tint = np.array([r.normal(0, .010), r.uniform(.9, 1.1), r.uniform(.86, 1.12)]); s.flower.add(C + p3 @ M, F, p0=Q, p1=Q + stem * .55 + p1 @ M, p2=Q + stem * .85 + p2 @ M, birth=t + late, lead=lead, dur=r.uniform(.40, .52), st_=UV, tint=tint, **q)
        P = bezier(Q, Q + stem * .4 - face * size * .12, C - face * size * .5, C - face * size * .02, 5); V, F, a, b = tube(P, np.array([.0022, .0020, .0021, .0029, .0040]) * size / .04, 4); n = a.size; V1 = Q + (V - Q) * .55; V2 = Q + (V - Q) * .85
        s.flower.add(V, F, 1, p0=Q, p1=V1.reshape(-1, 3), p2=V2.reshape(-1, 3), birth=t, lead=lead, dur=.45, st_=np.stack([a.ravel(), b.ravel(), np.zeros(n)], 1), tint=tint, **q); s.count["flowers"] += 1

    def straps(s, B, m, out, n=4):
        r = s.r; turn = r.uniform(0, 6)
        for i in range(n):
            turn += 2.4; side = unit(np.cross(out, [math.cos(turn), math.sin(turn), .3])); L = r.uniform(.10, .20); G, F, UV = blade(7, 3, L, L * .22, 2, r, tip=.55, stalk=.02, wave=.0); d = unit(out * .7 + side * .8 + np.array([0, 0, .35])); s.frond(B, m, d, out + np.array([0, 0, .6]) - side * .2, G, F, UV, L, -r.uniform(.7, 1.5) / L, B.birth[m] + .05 + .06 * i, .6, (0.0, 1.0, r.uniform(.85, 1.2)))

    def spray(s, B, m, look=1.0, kind=None, n=None, first=None, L=None, out=None, size=None):
        """An arching stalk with orchids that open one beat after the other from its foot."""
        r = s.r; kind = int(r.choice([0, 1, 2, 3, 4], p=[.27, .22, .19, .14, .18])) if kind is None else kind; a = B.P[m]; eye = unit(EYE - a); o = unit(eye * r.uniform(.4, 1.1) + r.normal(0, .55, 3) + np.array([0, 0, .55])) if out is None else unit(out); L = r.uniform(.16, .34) if L is None else L
        P = even(bezier(a, a + o * L * .5, a + o * L * .9 + np.array([0, 0, .02]), a + o * L * 1.0 + eye * L * .22 + np.array([0, 0, -L * r.uniform(.15, .45)]), 40), .018); q = arclen(P); x = q / q[-1]; b = births(q, B.birth[m] + .08, .55) if size is None else births(q, B.birth[m] + .02, .16); own = bend(P, q, .5, r); C = Branch(P, .0030 * (1 - x) ** .5 + .0012, b, B.a1[m], B.b1[m], B.a2[m] + own, b, 3, B.flex[m] + x * 1.0)
        V, F, A, S = tube(P, C.R, 4); e = lambda y: np.repeat(y, 4, 0); s.green.add(V, F, p0=e(P), birth=e(b), dur=.4, a1=e(C.a1), b1=e(C.b1), a2=e(C.a2), b2=e(C.b2), flex=e(C.flex), st_=np.stack([A.ravel(), S.ravel(), 0 * A.ravel()], 1)); s.straps(B, m, o)
        n = int(r.integers(4, 9)) if n is None else n; big = {0: .068, 1: .062, 2: .056, 3: .056, 4: .055}[kind] * r.uniform(.9, 1.15) if size is None else size; t0 = beat(b[len(b) // 3] + .30) if first is None else first; turn = r.uniform(0, 6)
        for i in range(n):
            w = .34 + .66 * (i / max(1, n - 1)) if size is None else 1.0 - .38 * i / max(1, n - 1); j = min(int(w * (len(P) - 1)), len(P) - 1); T = unit(P[min(j + 1, len(P) - 1)] - P[j - 1]); turn = i * math.pi + r.normal(0, .5); sd = unit(np.cross(T, eye)); f = unit(eye * (.95 * look) + sd * .62 * math.cos(turn) + r.normal(0, .20, 3) + np.array([0, 0, -.05])); stem = unit(f * .5 + sd * math.cos(turn) * .8 + T * .35 if size is None or i else T + f * .45) * big * r.uniform(.75, 1.05)
            s.flowerat(P[j], f, big * (1.05 - .25 * w), kind, max(t0 + (i // 2) * BEAT, beat(b[j] + .2)) if size is None else max(t0 + i * BEAT, beat(b[j] + .16)), stem, C.at(j), come=b[j] + .03)

    def single(s, z, ang, t, kind, size=.07, n=1):
        """Orchids straight out of the wood of the post."""
        r = s.r; born, rad = s.born(z, ang); d = np.array([math.cos(ang), math.sin(ang), 0]); a = s.c + d * (rad - .012) + np.array([0, 0, z]); B = Branch(np.stack([a, a + d * .01, a + d * .02]), np.full(3, .004), np.full(3, t - .75), flex=.15); s.straps(B, 0, d, 3)
        for i in range(n):
            o = unit(d + r.normal(0, .38, 3) * (n > 1)); f = unit(unit(EYE - a) * 1.1 + d * .5 + r.normal(0, .16, 3)); s.flowerat(a, f, size * r.uniform(.86, 1.1), kind, t, o * size * (1.0 + .7 * (n > 1)) + r.normal(0, .3, 3) * size * (n > 1), B.at(0), come=born + .12)


def plan(k):
    """What grows on each post and when. The left front post is the one our eyes look at from 14.2 to 15.9 s, the right front one from 16.4 to 18 s; the rest frames the wheel from 20 s."""
    B = lambda n: 14.015 + n * BEAT
    c = post(k if k < 8 else LEFT); inw = math.atan2(-c[1], -c[0])
    if k == LEFT:
        return dict(detail=1.0, knots=[(1.75, inw + .3, 13.90, 3.2), (.85, inw - .5, 13.93, 3.0), (2.35, inw - .4, 13.95, 3.0), (0, inw, 13.95, 2.4), (3.2, inw, 14.15, 2.6), (4.3, inw + .4, 14.4, 2.4)], wraps=7, wrap_t=13.92,
            limbs=[dict(z=1.62, to=(.36, 3.55, 1.96), r0=.062, t=13.99, dur=.9, lift=.35, sharp=1.25, sprays=6, subs=10, look=1.3, bigs=[(.19, 33, 1, .110, .09, 1), (.45, 34, 2, .100, .10, 1), (.72, 35, 0, .096, .12, 2)]),
                   dict(z=1.82, to=(-2.95, 2.55, 1.96), r0=.058, t=13.99, dur=.9, lift=.30, sharp=1.25, sprays=7, subs=10, look=1.3, bigs=[(.21, 33, 4, .104, .09, 1), (.55, 34, 1, .098, .10, 1), (.88, 35, 2, .092, .12, 2)]),
                   dict(z=2.35, to=(-.60, 2.65, 2.16), r0=.046, t=14.15, dur=1.1, lift=.2, sprays=6, subs=9, look=1.3, bigs=[(.92, 36, 1, .090, .14, 2)]),
                   dict(z=2.75, to=(-1.55, 2.35, 2.62), r0=.040, t=14.35, dur=1.4, sprays=6, subs=9), dict(z=3.55, to=(-1.35, 1.45, 4.75), r0=.046, t=15.0, dur=4.6, sprays=8, subs=9), dict(z=3.9, to=(-.30, 1.75, 5.35), r0=.042, t=15.4, dur=4.8, sprays=7, subs=8),
                   dict(z=2.95, to=(-1.0, 1.42, 3.75), r0=.036, t=16.4, dur=4.4, sprays=10, subs=10, lift=.7, look=1.4, ferns=2)],
            roots=10, root_t=14.2, singles=[(1.72, inw - .10, B(1), 0, .112), (1.42, inw + .42, B(1), 2, .092), (2.30, inw - .1, B(2), 2, .092), (1.18, inw - .30, B(2), 4, .090, 1), (1.98, inw + .45, B(2), 0, .100, 1), (2.60, inw - .5, B(2), 3, .085, 2), (.92, inw - .2, B(3), 5, .090, 2), (2.85, inw + .4, B(3), 4, .075, 3), (2.12, inw + .95, B(3), 1, .080, 2)])
    if k == RIGHT:
        return dict(detail=1.0, knots=[(1.5, inw, 15.85, 2.8), (0, inw, 15.80, 2.2), (.6, inw + .5, 15.9, 2.4), (2.6, inw + .4, 15.95, 2.6), (4.0, inw - .3, 16.2, 2.0)], wraps=7, wrap_t=15.85,
            limbs=[dict(z=1.66, to=(-.22, 3.72, 2.06), r0=.058, t=15.78, dur=.9, lift=.35, sharp=1.25, sprays=6, subs=9, look=1.3, bigs=[(.22, 37, 2, .100, .09, 1), (.48, 38, 0, .098, .10, 1), (.76, 39, 4, .090, .12, 1)]),
                   dict(z=1.12, to=(3.30, 3.05, 1.44), r0=.054, t=15.9, dur=.9, lift=.25, sharp=1.25, sprays=7, subs=9, look=1.3, bigs=[(.30, 38, 1, .100, .10, 1), (.55, 39, 0, .096, .10, 1), (.85, 40, 2, .092, .10, 2)]),
                   dict(z=2.1, to=(2.7, 2.7, 2.3), r0=.040, t=15.9, dur=1.2, sprays=6, subs=8), dict(z=3.45, to=(1.40, 1.50, 4.70), r0=.046, t=16.2, dur=4.2, sprays=8, subs=9), dict(z=3.9, to=(.45, 1.80, 5.40), r0=.042, t=16.5, dur=4.4, sprays=7, subs=8),
                   dict(z=2.95, to=(1.15, 1.38, 3.85), r0=.036, t=16.9, dur=4.2, sprays=10, subs=10, lift=.7, look=1.4, ferns=2)],
            roots=11, root_t=16.35, singles=[(1.15, inw - .3, B(5), 4, .092, 1), (1.62, inw + .25, B(5), 1, .100, 1), (.78, inw + .15, B(6), 0, .100, 1), (1.95, inw - .2, B(6), 2, .092, 2), (1.36, inw + .5, B(7), 3, .088, 2), (.50, inw - .3, B(7), 5, .088, 2), (2.4, inw + .4, B(7), 0, .085, 2)])
    if k == 9:                                                                           # the near branch of the left tree in the first act ...
        return dict(at=LEFT, detail=1.0, knots=[(2.02, inw, 13.93, 3.0)], limbs=[dict(z=2.02, to=(-.66, 1.36, 1.58), r0=.058, t=13.98, dur=.85, lift=.10, sharp=1.2, sprays=5, subs=10, look=1.4, bigs=[(.46, 34, 0, .110, .12, 1), (.985, 35, 0, .100, .20, 2), (.80, 35, 2, .088, .22, 2), (.90, 36, 4, .080, .16, 2)])])
    if k == 10:                                                                          # ... and in the last one, higher, so that nobody's head is behind it
        return dict(at=LEFT, detail=1.0, knots=[(2.35, inw, 13.93, 3.0)], limbs=[dict(z=2.30, to=(-.60, 1.45, 2.14), r0=.056, t=13.98, dur=.85, lift=.30, sharp=1.2, sprays=7, subs=10, look=1.4, bigs=[(.46, 34, 0, .100, .10, 1), (.985, 35, 0, .098, .12, 2), (.80, 35, 2, .088, .12, 2), (.90, 36, 4, .080, .10, 2)])])
    if k == 8:                                                                           # the branch of the right tree that comes close to us; api.load leaves it out after 45 s, when the stranger stands there
        c = post(RIGHT); inw = math.atan2(-c[1], -c[0])
        return dict(at=RIGHT, detail=1.0, knots=[(1.95, inw, 15.70, 2.8)], limbs=[dict(z=1.95, to=(.74, 1.36, 1.27), r0=.056, t=15.72, dur=.85, lift=.10, sharp=1.2, sprays=5, subs=9, look=1.4, bigs=[(.42, 38, 4, .100, .14, 1), (.985, 39, 1, .092, .15, 2), (.86, 39, 0, .098, .18, 2), (.74, 40, 2, .084, .20, 1)])])
    r = np.random.default_rng(70 + k); side = np.array([-math.sin(inw), math.cos(inw)]); inn = np.array([math.cos(inw), math.sin(inw)]); L = []
    for i, (reach, h, z, across) in enumerate([(2.35, 4.55, 3.2, -.55), (2.9, 5.25, 3.75, .45), (1.55, 3.9, 2.7, .75)]):
        q = c[:2] + inn * (reach + r.uniform(-.15, .2)) + side * (across + r.uniform(-.2, .2)); L.append(dict(z=z, to=(*q, h + r.uniform(-.15, .15)), r0=.042 - .004 * i, t=16.6 + .5 * i + r.uniform(0, .5), dur=4.6 - i, sprays=6 - i, subs=8 - i))
    edge = {0: (1.95, .62, 3.75), 7: (1.85, -.75, 3.6), 3: (-1.95, .70, 3.6), 4: (-1.85, -.62, 3.8), 5: (-.95, -1.45, 3.9), 6: (1.05, -1.40, 3.7)}[k]; L.append(dict(z=2.75, to=edge, r0=.034, t=16.8, dur=4.4, sprays=9, subs=10, lift=.7, leaves=1.15, look=1.4, ferns=2))
    return dict(detail=.62, knots=[(0, inw, 16.0, 1.3), (1.6, inw, 16.2, 1.3), (3.0, inw + .5, 16.4, 1.5), (4.3, inw - .4, 16.7, 1.5)], limbs=L, roots=7, root_t=16.6, singles=[(r.uniform(1.0, 3.2), inw + r.normal(0, .6), B(6 + i), int(r.integers(0, 5)), .062, 3) for i in range(4)])


def tree(k): return Tree(k, **plan(k))
