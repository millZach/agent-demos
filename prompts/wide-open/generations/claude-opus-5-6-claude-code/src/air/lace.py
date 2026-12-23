"""The song drawn in smoke. From the healer's mouth stems of smoke run up and out like a vine; every note opens a flower of lace on them: strictly ordered rings
of petals, arches, ripples and small rosettes, big ones with small ones in their gaps, in clear layers from 3 m away to half a metre from our eyes.
Only numpy. ribbons() gives points in metres (world) with what the geometry nodes and the shader need."""
import math, os
import numpy as np

MOUTH = np.array([-.01, 3.592, .665]); HUB = np.array([0.0, 3.545, .662]); EYE = np.array([0.0, .05, .82]); STEP = .43796 / 2; TAU = 2 * math.pi

# where from our eyes: degrees right, degrees up, metres away, radius, petals, design (3 rich, 2 middle, 1 small), when it starts to open
FLOWERS = [(1.5, 18.5, 2.9, 0.64, 8, 3, 10.51), (-27.5, 16.0, 2.45, 0.45, 10, 2, 10.95), (28.5, 17.0, 2.35, 0.45, 9, 2, 11.17),
    (-13.6, 9.6, 3.05, 0.17, 7, 1, 10.73), (15.6, 9.0, 2.95, 0.17, 8, 1, 10.95), (-14.5, 27.5, 2.55, 0.22, 9, 1, 11.39),
    (17.0, 28.5, 2.45, 0.23, 7, 1, 11.61), (-49, 17, 2.1, 0.42, 8, 2, 11.39), (51, 18, 2.05, 0.42, 10, 2, 11.61),
    (-39.5, 5.5, 2.35, 0.14, 8, 1, 11.83), (40.5, 6.0, 2.25, 0.15, 9, 1, 12.05), (-38, 28.5, 2.2, 0.2, 10, 1, 12.05),
    (39.5, 29, 2.15, 0.2, 8, 1, 12.26), (0, 43.5, 2.15, 0.54, 9, 3, 12.26), (-33, 45, 2.05, 0.4, 8, 2, 12.48),
    (34, 45.5, 2.0, 0.4, 10, 2, 12.7), (0, 73, 1.95, 0.5, 10, 2, 12.7), (14.6, 17.0, 0.58, 0.04, 9, 2, 11.83),
    (-14.2, 18.5, 0.8, 0.06, 8, 2, 12.05), (24.5, 1.5, 0.78, 0.05, 7, 1, 12.48), (-24, 2.0, 0.9, 0.062, 9, 1, 11.61),
    (-21, 30, 0.95, 0.085, 10, 2, 12.7), (24, 31.5, 0.88, 0.075, 8, 2, 12.92)]


def place(az, el, d):
    a, e = math.radians(az), math.radians(el); return EYE + d * np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)])


def polar(r, t):
    r = np.asarray(r, float); return np.stack([r * np.cos(t), r * np.sin(t)], -1)


def petal(t0, r0, r1, w, m=44, tip=.8, open_=0.0):
    """Outline of a petal that stands on r0, points to r1, w half its width: goes up one side and down the other. Returns points, and how far up each is (0 to 1)."""
    u = np.linspace(open_, 1 - open_, m); a = .5 - .5 * np.cos(TAU * u); b = np.where(u < .5, 1, -1) * w * np.sin(np.pi * np.clip(a, 0, 1) ** .72) ** tip; r = r0 + (r1 - r0) * a; c, s = math.cos(t0), math.sin(t0); return np.stack([r * c - b * s, r * s + b * c], -1), a


class Flower:
    def __init__(f, r):
        f.r, f.L = r, []

    def line(f, p, w, delay, lift=0.0, veil=None):
        f.L.append((np.asarray(p, float), w, delay, np.broadcast_to(np.asarray(lift, float), (len(p),)), veil))

    def ring(f, r, w, delay, wave=0.0, k=0, m=140):
        t = np.linspace(0, TAU, m); f.line(polar(r + wave * np.cos(k * t), t), w, delay)

    def petals(f, n, r0, r1, w, delay, nest=(1.0, .74), veins=0, off=0.0, veil=.8, m=44, lift=.05, tip=.8):
        for j in range(n):
            t0 = TAU * (j + off) / n; d = delay + .10 * (j % 2)
            for i, q in enumerate(nest):
                p, a = petal(t0, r0 + (r1 - r0) * .10 * (1 - q), r0 + (r1 - r0) * (1 - (1 - q) * .72), w * q, m if i == 0 else int(m * .75), tip); f.line(p, (1.0, .62, .5, .4)[i], d + i * .16, lift * np.sin(np.pi * a) * (1 + .3 * i))
                if i == 0 and veil:
                    mid = polar(r0 + (r1 - r0) * (.12 + .74 * a), np.full(len(a), t0)); f.line(p, veil, d + .15, lift * np.sin(np.pi * a), p + (mid - p) * .62)
            for v in np.linspace(-1, 1, veins) if veins > 1 else ([0.0] if veins else []):
                u = np.linspace(0, 1, 16); reach = .80 - .22 * abs(v); a = .06 + reach * u; b = v * w * .62 * np.sin(np.pi * a ** .72); r = r0 + (r1 - r0) * a; c, s = math.cos(t0), math.sin(t0); f.line(np.stack([r * c - b * s, r * s + b * c], -1), .34, d + .3 + .05 * abs(v), lift * np.sin(np.pi * a) * 1.2)

    def arches(f, n, r, h, span, delay, w=.6, m=20):
        for j in range(n):
            u = np.linspace(0, 1, m); f.line(polar(r + h * np.sin(np.pi * u) ** .8, TAU * (j + span * u) / n), w, delay + .02 * (j % 3), .02 * np.sin(np.pi * u))

    def loops(f, n, r, q, delay, w=.55, off=0.0, m=16):
        for j in range(n):
            t0 = TAU * (j + off) / n; t = np.linspace(0, TAU, m); f.line(polar(r, t0) + polar(q, t + t0), w, delay + .015 * (j % 4))

    def rosettes(f, n, r, q, k, delay, off=.5):
        for j in range(n):
            t0 = TAU * (j + off) / n; c = polar(r, t0); t = np.linspace(0, TAU, 10 * k + 1); f.line(c + polar(q * (.62 + .38 * np.abs(np.cos(k * t / 2)) ** .8), t + t0), .8, delay, .03); f.line(c + polar(q * .30, np.linspace(0, TAU, 18)), .6, delay + .1, .04)
            f.line(c + polar(q * 1.14, np.linspace(0, TAU, 40)), .5, delay + .2, .02)


def design(kind, n, r):
    f = Flower(r); S = STEP
    if kind > 1:
        f.petals(2 * n, 1.06, 1.22, .040, S * 9, (1.0,), 1, off=.5, lift=.04, m=22); f.loops(2 * n, 1.10, .012, S * 9, .5, 0.0, 10)
    if kind == 3:
        f.ring(.030, .8, 0, m=30); f.ring(.046, .6, .05, m=36); f.petals(n, .055, .205, .046, S * 1, (1.0, .66), 1, lift=.03, m=30); f.ring(.222, .7, S * 1.6); f.arches(2 * n, .222, .030, 1, S * 2, .55, 12)
        f.arches(2 * n, .262, .085, 3, S * 2.5, .5, 26); f.ring(.262, .45, S * 2.3); f.petals(n, .30, .655, .098, S * 3.5, (1.0, .78, .55), 5, off=.5, lift=.07, m=60); f.rosettes(n, .545, .058, 7, S * 4.6, 0.0)
        for j in range(n):
            u = np.linspace(0, 1, 14); f.line(polar(.35 + .13 * u, np.full(14, TAU * j / n) + .05 * np.sin(u * math.pi)), .5, S * 4.2)
        f.ring(.684, .8, S * 5.5, .007, 4 * n, 260); f.ring(.700, .45, S * 5.6, .007, 4 * n, 260); f.loops(4 * n, .726, .0165, S * 6, .5, m=12); f.ring(.752, .45, S * 6.2, m=200)
        f.petals(2 * n, .758, .945, .058, S * 6.8, (1.0, .68), 3, lift=.05, m=32); f.arches(2 * n, .885, .062, 1, S * 7.8, .6, 16); f.arches(2 * n, .910, .090, 1, S * 8.2, .75, 18); f.loops(2 * n, 1.018, .014, S * 8.8, .55, .5, 10)
    elif kind == 2:
        f.ring(.05, .8, 0, m=30); f.petals(n, .07, .30, .070, S * .8, (1.0, .64), 1, lift=.04, m=34); f.ring(.325, .7, S * 1.7, .006, 2 * n, 140); f.arches(2 * n, .335, .075, 2, S * 2.1, .5, 18)
        f.petals(n, .37, .80, .125, S * 3, (1.0, .76, .52), 3, off=.5, lift=.08, m=52); f.rosettes(n, .70, .055, 6, S * 4, 0.0); f.ring(.835, .7, S * 5, .008, 2 * n, 200); f.arches(3 * n, .845, .075, 1, S * 5.5, .7, 14); f.arches(3 * n, .845, .120, 1, S * 5.9, .55, 14); f.loops(3 * n, .985, .016, S * 6.3, .5, .5, 10)
    else:
        f.ring(.10, .8, 0, m=26); f.ring(.15, .5, .06, m=30); f.petals(n, .16, .70, .17, S * .8, (1.0, .66), 1, lift=.09, m=36); f.ring(.76, .7, S * 2.4, .012, 2 * n, 110); f.arches(2 * n, .78, .16, 1, S * 2.9, .65, 14); f.loops(2 * n, .97, .030, S * 3.4, .5, .5, 10)
    return f.L


def bezier(p, m):
    u = np.linspace(0, 1, m)[:, None]; a, b, c, d = p; return (1 - u) ** 3 * a + 3 * (1 - u) ** 2 * u * b + 3 * (1 - u) * u * u * c + u ** 3 * d


def breath(cs, seed=9):
    """The stems that begin at the healer's lips (MOUTH; the geometry nodes carry their beginnings along with the head). The breath leaves forwards and a little down, parts to the
    left and right below the chin, every stem at another depth, and climbs beside the head: nothing in front of the eyes. (All at one height beside the lips it looked like a moustache.) The big flower over the head gets one stem from each side.
    Same tuples as threads(), and how far (m) along its stem every point is from the lips."""
    r = np.random.default_rng(seed); out = []; unit = lambda v: v / np.linalg.norm(v)
    #        flower, side, how far out it passes the cheek, how high and how far in front there, way it leaves the cheek (out, up), how deep it dips, strands, leaves on (outside, inside)
    for i, sg, wide, high, fore, go, dip, strands, leaves in ((0, -1, .142, -.030, .085, (.04, 1.0), .085, (0, 1), (1,)), (0, 1, .150, -.055, .095, (.02, 1.0), .110, (0, 2), (1,)), (5, -1, .205, -.075, .110, (.42, .91), .130, (0, 1, 2), (1, -1)), (6, 1, .186, -.040, .100, (.36, .93), .095, (0, 1, 2), (1, -1)),
            (3, -1, .245, -.050, .120, (.74, .67), .105, (0, 1, 2), (1, -1)), (4, 1, .285, -.105, .130, (.66, .75), .165, (0, 1, 2), (1, -1)), (1, -1, .330, -.120, .150, (.80, .60), .185, (0, 1, 2), (1, -1)), (2, 1, .350, -.075, .140, (.84, .54), .140, (0, 1, 2), (1, -1))):
        az, el, d, R, n, kind, when = FLOWERS[i]; C = cs[i]; way = C - MOUTH; L = np.linalg.norm(way); T3 = unit(np.array([sg * go[0], -.10, go[1]])); P3 = MOUTH + np.array([sg * wide, -fore, high]); lip = MOUTH + np.array([r.uniform(-.011, .011), 0, 0]); h = .50 * wide
        part = MOUTH + np.array([.026 + r.uniform(-.015, .015) + sg * .004, -.052, -.050 - .16 * dip])          # one plume first, a little to the side, then every stem goes its way
        a = np.concatenate([bezier((lip, lip + np.array([0, -.030, -.010]), part + np.array([0, .012, .026]), part), 30), bezier((part, part + np.array([sg * .006, -.020, -.045 - .12 * dip]), P3 - T3 * h + np.array([0, 0, -.25 * dip]), P3), 60)[1:]])
        if i == 0:
            b = C + R * .98 * unit(-way + np.array([sg * .34 * L, 0, 0])); c2 = b + np.array([sg * .05, .07, -.20])
        else:
            b = C - way / L * R * .98; side = unit(np.cross(way, (0, 0, 1.0))) * sg; c2 = b - way * .26 + side * .10 * L + np.array([0, 0, -.06 * L])
        q = np.concatenate([a, bezier((P3, P3 + T3 * .30 * np.linalg.norm(b - P3), c2, b), 240)[1:]]); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]); far = s[-1]
        for _ in range(3):                                 # round off the joint of the two curves
            x_ = np.interp(np.clip(s[1:-1] + .03, 0, far), s, np.arange(len(s))), np.interp(np.clip(s[1:-1] - .03, 0, far), s, np.arange(len(s))); k_ = np.clip(np.minimum(s[1:-1], far - s[1:-1]) / .06, 0, 1)[:, None] * .5; at_ = lambda y: np.stack([np.interp(y, np.arange(len(s)), q[:, k]) for k in range(3)], 1); q[1:-1] = q[1:-1] * (1 - k_) + (at_(x_[0]) + at_(x_[1])) * .5 * k_
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]); far = s[-1]; s_ = [0.0]
        while s_[-1] < far:                                # points close together near the face, wider apart further on
            s_.append(s_[-1] + .007 + .016 * min(1.0, s_[-1] / .6))
        s_ = np.array(s_) * far / s_[-1]; m = len(s_); u = s_ / far; base = np.stack([np.interp(s_, s, q[:, k]) for k in range(3)], 1)
        birth = 10.2 + (when - 10.2) * u ** .8; T = np.gradient(base, s_, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); A = np.cross(T, (.3, .2, 1.0)); A /= np.linalg.norm(A, axis=1, keepdims=True); B = np.cross(T, A)
        for j in strands:
            ph = s_ * 9 + j * TAU / 3 + i; w = (.014 + .010 * np.sin(u * 7 + j)) * np.clip(s_ / .45, 0, 1) ** .8 * np.clip((1 - u) * 12, 0, 1) ** .5 + .003 * np.clip(s_ / .05, 0, 1); out.append((base + (A * np.cos(ph)[:, None] + B * np.sin(ph)[:, None]) * w[:, None], (.8, .55, .45)[j], birth, None, None, 0, .0095, .1 * i % 1, None, s_))
        for k in np.arange(.46, far - R * .15, .17):
            j = min(m - 2, int(np.searchsorted(s_, k))); face = unit(base[j] - EYE); outward = unit(np.cross(T[j], face)); outward = outward * (1 if outward[0] * sg > 0 or abs(outward[0]) < .2 and outward[2] * sg > 0 else -1); deep = np.cross(T[j], outward)
            for lf in leaves:
                if lf < 0 and k < .62:                     # beside the head only the outer leaves
                    continue
                U = unit(T[j] * .75 + outward * lf * .66); V = deep * .8 * lf - T[j] * .35 + outward * lf * .40; V = unit(V - U * (V @ U)); ln = .075 + .03 * r.random()
                for e, f in enumerate((1.0, .62)):
                    p, a_ = petal(0, 0, ln * f, ln * .24 * f, 24); out.append((base[j] + p[:, :1] * U + p[:, 1:] * V, (.75, .45)[e], birth[j] + .12 + .1 * e + np.linspace(0, .25, 24), None, None, 0, .0060, (.1 * i + .35) % 1, base[j] + (p * (.55, .3))[:, :1] * U + (p * (.8, .3))[:, 1:] * V if e == 0 else None, np.full(24, s_[j])))
    return out


def threads(seed=5):
    """[(points, weight, birth, middle of its flower, normal, spin, size, hue, veil points)], the middles of the flowers, and the numbers of the threads that were stems from a fixed mouth until 18:50.
    Those are drawn no more (breath() stands for them), but petals and dust of light still start where they were, so that the film after the lace stays as it is."""
    r = np.random.default_rng(seed); out = []; cs = []; old = [0, 0]
    for i, (az, el, d, R, n, kind, when) in enumerate(FLOWERS):
        C = place(az, el, d); cs.append(C); N = EYE + np.array([0, .1, -.05]) - C; N = N / np.linalg.norm(N) + r.normal(0, .12, 3) + np.array([0, 0, -.10]); N /= np.linalg.norm(N); X = np.cross((0, 0, 1.0), N) if abs(N[2]) < .95 else np.cross((0, 1.0, 0), N); X /= np.linalg.norm(X); Y = np.cross(N, X); turn = r.uniform(0, TAU); c, s = math.cos(turn), math.sin(turn); X, Y = X * c + Y * s, Y * c - X * s; spin = (.075 if i % 2 else -.06) * (1 if R > .3 else 1.8); size = .0125 * (R / .64) ** .72; hue = r.random(); cup = r.uniform(.10, .20)
        def put(p, lift):
            q = np.hypot(p[:, 0], p[:, 1]); return C + R * (p[:, :1] * X + p[:, 1:] * Y + (cup * q * q + lift)[:, None] * N)
        for p, w, delay, lift, veil in design(kind, n, r):
            rad = float(np.hypot(p[:, 0], p[:, 1]).mean()); start = when + delay * (.80 if R > .3 else .7)
            if R > .3 and rad > .70:                 # on the bar at 12.26 s all big wheels open their outer rounds at once, on the beat at 13.14 s a last crown
                start = max(start, 12.264 + (rad - .70) * 1.1) if rad < 1.05 else 13.14 + r.uniform(0, .10)
            birth = start + np.linspace(0, .26, len(p)); spin = (.17 if i % 2 else -.15) * (1.0 if .25 < rad < .70 else -.8) * (1 if R > .3 else 1.5); out.append((put(p, lift), w, birth, C, N, spin, size, (hue + rad * .45) % 1, None if veil is None else put(veil, lift * .6)))
    # stems: a vine of smoke from her mouth to each flower, two strands that turn round each other, with small leaves
    for i, ((az, el, d, R, n, kind, when), C) in enumerate(zip(FLOWERS, cs)):
        old = [len(out), 0] if i == 0 else [old[0], len(out)] if i == 7 else old
        near = d < 1.2; hub = HUB if i < 7 else cs[0] if i in (13,) else cs[1] if i in (7, 9, 11, 14, 18, 20, 21) else cs[2] if i in (8, 10, 12, 15, 17, 19, 22) else cs[13]; way = C - hub; L = np.linalg.norm(way); side = np.cross(way, (0, 0, 1.0)); side = side / (np.linalg.norm(side) + 1e-6) * (1 if i % 2 else -1)
        a, b = hub, C - way / L * R * .98; p1 = a + np.array([0, -.16, .34]) * min(1, L) * (1 if i < 7 else .2) + way * .12 + side * .16 * L * (0 if i == 0 else 1); p2 = b - way * .30 + side * .20 * L + np.array([0, 0, -.10 * L]); m = max(20, int(L / .03)); u = np.linspace(0, 1, m); t0 = (10.2 if i < 7 else when - .8); birth = t0 + (when - t0) * u ** .8; base = bezier((a, p1, p2, b), m); T = np.gradient(base, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); A = np.cross(T, (.3, .2, 1.0)); A /= np.linalg.norm(A, axis=1, keepdims=True); B = np.cross(T, A)
        thin = .5 if near else 1.0
        for j in range(3):
            ph = u * L * 9 + j * TAU / 3; q = (.014 + .010 * np.sin(u * 7 + j)) * np.sin(np.pi * np.clip(u * 1.02, 0, 1)) ** .5; out.append((base + (A * np.cos(ph)[:, None] + B * np.sin(ph)[:, None]) * q[:, None] * thin, (.8, .55, .45)[j], birth, None, None, 0, .0095 * thin, .1 * i % 1, None))
        if near:
            continue
        for k in np.arange(.16, L - R * .5, .17):    # leaves in pairs, each a petal with a smaller one inside
            j = min(m - 2, int(k / L * (m - 1)))
            for sg in (-1, 1):
                U, V = T[j] * .75 + A[j] * sg * .66, np.cross(T[j], A[j]) * .35 + A[j] * .8 * sg - T[j] * .7; U /= np.linalg.norm(U); V = V - U * (V @ U); V /= np.linalg.norm(V); ln = .075 + .03 * r.random()
                for e, q in enumerate((1.0, .62)):
                    p, a_ = petal(0, 0, ln * q, ln * .24 * q, 24); out.append((base[j] + p[:, :1] * U + p[:, 1:] * V, (.75, .45)[e], birth[j] + .12 + .1 * e + np.linspace(0, .25, 24), None, None, 0, .0060, (.1 * i + .35) % 1, base[j] + (p * (.55, .3))[:, :1] * U + (p * (.8, .3))[:, 1:] * V if e == 0 else None))
    return out, cs, range(*old)


def ribbons(seed=5, still=False):
    """Two points for every point of a thread. Veils (thin films inside the petals) have a negative weight. way = metres along the stem from the lips, 9 for everything that does not come from them.
    was, was_mid: the points of 18:50, only as birthplaces of petals and dust. still = the stems of 18:50, for the dance, where only the lace high over the heads is seen (and with AIR_OLD_STEMS=1, to test the tests)."""
    K = ("p", "tan", "side", "along", "birth", "w", "mid", "nor", "spin", "size", "hue", "rnd", "way"); D = {k: [] for k in K}; faces, n, g = [], 0, np.random.default_rng(seed + 1)
    def add(a, b, tan, side, w, birth, C, N, spin, size, hue, way=9.0):
        nonlocal n
        m = len(a); P = np.stack([a, b], 1).reshape(-1, 3); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(a, axis=0), axis=1))]); two = lambda x: np.repeat(np.broadcast_to(x, (m,)), 2)
        for k, x in dict(p=P, tan=np.repeat(tan, 2, 0), side=np.tile(np.array(side, float), m), along=two(s), birth=two(birth), w=two(w), mid=P if C is None else np.tile(C, (2 * m, 1)), nor=np.tile((0, 0, 1.0) if N is None else N, (2 * m, 1)), spin=np.full(2 * m, spin, float), size=np.full(2 * m, size), hue=np.full(2 * m, hue), rnd=np.full(2 * m, g.random()), way=two(way)).items():
            D[k].append(x)
        i = n + 2 * np.arange(m - 1); faces.append(np.stack([i, i + 1, i + 3, i + 2], 1)); n += 2 * m
    def draw(p, w, birth, C, N, spin, size, hue, veil, way=9.0):
        m = len(p); d = np.gradient(p, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-12; u = np.linspace(0, 1, m); closed = np.linalg.norm(p[0] - p[-1]) < .02 * size / .012; ww = w * (1 if closed else np.clip(np.minimum(u, 1 - u) * 9, 0, 1))
        if veil is None or C is None:
            add(p, p, d, (-1, 1), ww, birth, C, N, spin, size, hue, way)
        if veil is not None:
            add(p, veil, d, (0, 1), -abs(w) * np.clip(np.minimum(u, 1 - u) * 6, .0, 1), birth, C, N, spin, size, hue, way)
    T, cs, old = threads(seed); keep = []; still = still or bool(os.environ.get("AIR_OLD_STEMS"))
    for i, x in enumerate(T):
        a = n; draw(*x); keep.append(np.full(n - a, still or i not in old))
    was = n
    if not still:
        for x in breath(cs):
            draw(*x)
    keep = np.concatenate(keep + [np.ones(n - was, bool)]); q = {k: np.concatenate(v) for k, v in D.items()}; f = np.concatenate(faces); f = f[keep[f[:, 0]]]; new = np.cumsum(keep) - 1; two = dict(was=q["p"][:was], was_mid=q["mid"][:was]); q = {k: v[keep] for k, v in q.items()}; q["faces"] = new[f]; q.update(two); return q


if __name__ == "__main__":
    q = ribbons(); print(len(q["p"]), "points", round(q["birth"].min(), 2), round(q["birth"].max(), 2), q["p"].min(0), q["p"].max(0))
    from PIL import Image, ImageDraw                                    # a quick look without Blender: what our eyes see
    im = Image.new("RGB", (1600, 760), (20, 16, 14)); dr = ImageDraw.Draw(im); f = 1600 / 2 / math.tan(math.radians(36)); up = math.radians(14)
    T_, cs_, old_ = threads(); T_ = [x for i, x in enumerate(T_) if i not in old_] + breath(cs_)
    for t in T_:
        v = t[0] - EYE; y = v[:, 1] * math.cos(up) + v[:, 2] * math.sin(up); z = -v[:, 1] * math.sin(up) + v[:, 2] * math.cos(up)
        if y.min() > .1:
            dr.line([(800 + f * a / b, 400 - f * c / b) for a, b, c in zip(v[:, 0], y, z)], fill=tuple(int(40 + 190 * t[1]) for _ in range(3)))
    im.save("look/air/lace_plan.png")
