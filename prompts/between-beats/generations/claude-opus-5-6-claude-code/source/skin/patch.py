"""The cheek patch in view space, in millimetres (UNIT 1e-3), as one collection "Cheek patch":
  import parts; P = parts.get("skin", "patch").load("final")      -> dict: collection, skin, beads, hair, pair, clocks, sheet
Needs skin/out from make.py. In a scene with another unit: load(q, unit=.01). Lengths in this file stay millimetres."""
import json, math, os
import bpy, numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = HERE + "/out"
KEYS = [0, .06, .15, .3, .5, .75, 1.0]                              # shapes of the pore, 0 closed to 1 open
RELIEF = .96                                                        # depth of all creases, scales and pores
smooth = lambda a, b, x: (lambda u: u * u * (3 - 2 * u))(np.clip((x - a) / (b - a), 0, 1))


class Sheet:
    def __init__(s):
        P = np.load(OUT + "/plan.npz"); s.h = np.load(OUT + "/mesh_h.npy") * RELIEF; s.A, s.K, s.DEC, s.NT, s.NR = float(P["A"]), float(P["K"]), int(P["DEC"]), int(P["NT"]), int(P["NR"]); s.beads, s.pores, s.P1 = P["beads"], P["pores"], P["P1"]; s.info = json.load(open(OUT + "/plan.json"))
        f = os.path.dirname(HERE) + "/person/out/cheek.npz"; s.file = f if os.path.exists(f) and not os.environ.get("STANDIN") else None

    def base(s, x, y):
        if s.file:
            import cheek; return cheek.surface(s.file, x, y)
        return .35 - x * x / 90 - y * y / 140

    def relief(s, x, y):
        r = np.hypot(x, y); v = np.log(r / s.A + 1) / s.K / s.DEC; u = (np.arctan2(y, x) % (2 * math.pi)) / s.K / s.DEC; n, m = s.h.shape; v = np.clip(v, 0, n - 1.001); i = v.astype(int); j = u.astype(int) % m; a = v - i; b = u - np.floor(u); k = (j + 1) % m
        return (s.h[i, j] * (1 - b) + s.h[i, k] * b) * (1 - a) + (s.h[i + 1, j] * (1 - b) + s.h[i + 1, k] * b) * a

    def z(s, x, y):
        return s.base(x, y) + s.relief(x, y)

    def normal(s, x, y, e=.4):
        n = np.stack([-(s.base(x + e, y) - s.base(x - e, y)) / (2 * e), -(s.base(x, y + e) - s.base(x, y - e)) / (2 * e), np.ones_like(np.asarray(x, float))], -1); return n / np.linalg.norm(n, axis=-1, keepdims=True)

    def rim(s, th):
        """The broken edge of the opening when open: an uneven, wide polygon with chipped sides."""
        q = sum(np.maximum(np.cos(th - a), 0) ** 16 / d ** 16 for a, d in ((.30, .178), (1.15, .134), (1.85, .166), (2.65, .236), (3.55, .158), (4.45, .130), (5.25, .205))); R = q ** (-1 / 16); n = 41; u = (th % (2 * math.pi)) / (2 * math.pi) * n + .3 * np.sin(3 * th); i = np.floor(u).astype(int) % n
        return R + .010 * (CHIP[0, i] - .5) + .004 * np.cos(11 * th + 2 * np.sin(2 * th)) + .003 * np.cos(17 * th + 1)

    def pore(s, rho, th, h, o, steps=True):
        """The skin round the axis with the pore opened by o: x, y, z. A slanted funnel that goes down in broken steps, long on the upper left, steep on the right. The same rings of skin are pushed outwards, nothing is cut."""
        R = .0012 + s.rim(th) * o; p = 1.5; r = rho + ((rho ** p + R ** p) ** (1 / p) - rho) * np.exp(-(rho / .55) ** 2); W = .105 + o * (.125 * (1 + .80 * np.cos(th - 2.55) + .30 * np.cos(2 * th + 1) + .16 * np.cos(3 * th + .4)) - .060); g = np.clip(1 - rho / np.maximum(W, .035), 0, 1); even = g * g * (3 - 2 * g) * .55 + g * .45
        if steps:
            n = 7; x = n * even + (.35 * np.cos(2 * th + 1.1) + .3 * np.cos(3 * th + 4.0) + .22 * np.cos(5 * th + .6)) * np.minimum(even * 6, 1); k = np.clip(np.floor(x), 0, n).astype(int)
            N = 23 + 3 * k; c = CHIP[1 + k, np.floor((th % (2 * math.pi)) / (2 * math.pi) * N).astype(int) % 60]; x = x + .75 * (c - .5) * np.minimum(even * 6, 1); f = np.floor(x); stair = np.clip((f + smooth(0, .20, x - f)) / n, 0, 1); even = even + (stair - even) * smooth(0, .25, o)
        heave = (.012 + .022 * o) * np.exp(-((rho - .40 - .1 * np.cos(th + 2)) / .22) ** 2) * (.5 + .5 * np.cos(th - 3.6)) + .010 * o * np.exp(-((rho - .30) / .1) ** 2) * np.cos(3 * th + 2)
        r = r * (1 + .10 * o * smooth(.93, 1.0, even)); x, y = r * np.cos(th), r * np.sin(th); return x, y, s.base(x, y) + h * (1 - .6 * o * np.exp(-(rho / .14) ** 2)) - (.108 + .012 * o) * even + heave


CHIP = np.random.default_rng(77).random((12, 60))


def skin_mesh(S):
    n, m = S.h.shape; k = S.K * S.DEC; ring = S.A * np.expm1(S.K * S.DEC * np.arange(n)); ring[0] = 1e-5; th = np.arange(m) * k; rho = np.repeat(ring[:, None], m, 1); T = np.repeat(th[None], n, 0)
    x, y, z = S.pore(rho, T, S.h, 0.0); co = np.stack([x, y, z], -1).reshape(-1, 3).astype(np.float32); me = bpy.data.meshes.new("Skin"); i, j = np.meshgrid(np.arange(n - 1), np.arange(m), indexing="ij"); jn = (j + 1) % m
    q = np.stack([i * m + j, (i + 1) * m + j, (i + 1) * m + jn, i * m + jn], -1).reshape(-1).astype(np.int32); nf = (n - 1) * m; me.vertices.add(n * m); me.vertices.foreach_set("co", co.ravel()); me.loops.add(nf * 4); me.loops.foreach_set("vertex_index", q); me.polygons.add(nf); me.polygons.foreach_set("loop_start", np.arange(0, nf * 4, 4, dtype=np.int32))
    uv = me.uv_layers.new(name="sheet"); u0, u1 = (j * S.DEC + .5) / S.NT, ((j + 1) * S.DEC + .5) / S.NT; v0, v1 = (i * S.DEC + .5) / S.NR, ((i + 1) * S.DEC + .5) / S.NR; uv.data.foreach_set("uv", np.stack([u0, v0, u0, v1, u1, v1, u1, v0], -1).astype(np.float32).ravel())
    under = np.zeros(n * m, np.float32); r = np.hypot(co[:, 0], co[:, 1]); a = np.arctan2(co[:, 1], co[:, 0])
    for b in S.shapes:
        if b["R"] < .06:
            continue
        d = np.hypot(b["c"][0], b["c"][1]); i0, i1 = np.searchsorted(ring, [max(d - b["R"] * 1.5, 0), d + b["R"] * 1.5]); sl = slice(i0 * m, i1 * m); dx, dy = co[sl, 0] - b["c"][0], co[sl, 1] - b["c"][1]; rr = np.hypot(dx, dy); near = rr < b["R"] * 1.6
        if near.any():
            t = np.arctan2(dy[near], dx[near]); e = contour(b, t); w = under[sl]; w[near] = np.maximum(w[near], smooth(1.04, .97, rr[near] / e)); under[sl] = w
    at = me.attributes.new("under", "FLOAT", "POINT"); at.data.foreach_set("value", under); at = me.attributes.new("wall", "FLOAT", "POINT"); at.data.foreach_set("value", (0 * rho).astype(np.float32).ravel()); at = me.attributes.new("deep", "FLOAT", "POINT"); at.data.foreach_set("value", smooth(.52, .20, rho).astype(np.float32).ravel()); at = me.attributes.new("inner", "FLOAT", "POINT"); at.data.foreach_set("value", smooth(.20, .06, rho).astype(np.float32).ravel()); me.update(); me.polygons.foreach_set("use_smooth", np.ones(nf, bool)); o = bpy.data.objects.new("Skin", me); inner = ring < 6.0; o.shape_key_add(name="closed", from_mix=False)
    for kk in KEYS[1:]:
        kb = o.shape_key_add(name=f"open {kk}", from_mix=False); c = co.copy().reshape(n, m, 3); X = S.pore(rho[inner], T[inner], S.h[inner], kk); c[inner] = np.stack(X, -1); kb.data.foreach_set("co", c.ravel())
    return o


def weights(o):
    """How much of each pore shape makes opening o."""
    o = min(max(o, 0), 1); w = np.zeros(len(KEYS)); i = min(int(np.searchsorted(KEYS, o, "right")) - 1, len(KEYS) - 2); u = (o - KEYS[i]) / (KEYS[i + 1] - KEYS[i]); w[i], w[i + 1] = 1 - u, u; return w[1:]


# ------------------------------------------------------------------ water
def contour(b, t):
    o = np.ones_like(t)
    for n, (a, p) in b["wob"].items():
        o = o + a * np.cos(n * t + p)
    return b["R"] * o


def plan_beads(S, seed=8):
    rng = np.random.default_rng(seed); S.shapes = []
    for x, y, R in S.beads:
        k = min(1, .55 + R); wob = {n: (k * a * rng.uniform(.3, 1.3), rng.uniform(0, 6.28)) for n, a in ((2, .095), (3, .05), (4, .022), (5, .011), (6, .006))}; S.shapes.append(dict(c=(x, y), R=R, wob=wob, phi=math.radians(rng.uniform(66, 86)), sag=rng.uniform(.05, .28) * min(R / .6, 1)))


def cap(b, nr, nt):
    """The surface of a drop on a crooked footprint: the exact sphere cap for a round one (h = sqrt(u + d^2) - d, u solves Poisson's equation on the footprint)."""
    t = np.arange(96) * 2 * math.pi / 96; e = contour(b, t) / b["R"]; N = 9; M = np.concatenate([[np.ones_like(t)], [e ** n * np.cos(n * t) for n in range(1, N)], [e ** n * np.sin(n * t) for n in range(1, N)]]).T; c = np.linalg.lstsq(M, e ** 2, rcond=None)[0]
    s = np.concatenate([[1e-5, .002, .006, .014], np.sin(np.linspace(.02, 1, nr - 8) * math.pi / 2) * .9951, [1.03, 1.07, 1.12, 1.18]]); th = np.arange(nt) * 2 * math.pi / nt; s_, th_ = np.meshgrid(s, th, indexing="ij"); r = s_ * contour(b, th_) / b["R"]
    u = c[0] - r ** 2 + sum(c[n] * r ** n * np.cos(n * th_) + c[N - 1 + n] * r ** n * np.sin(n * th_) for n in range(1, N)); d = 1 / math.tan(b["phi"]); h = np.sqrt(np.maximum(u + d * d, 1e-5)) - d; out = s_ > 1; h = np.where(out, -(s_ - 1) * 1.6 * math.tan(min(b["phi"], 1.2)), h)
    x, y = r * np.cos(th_) * b["R"], r * np.sin(th_) * b["R"]; h = h * b["R"] * np.where(out, 1, 1 - b["sag"] * y / b["R"]); return x, y, h


def place(P, m, rim):
    """for the points P (rings, angles, 3) of a drop that stands on a plane with the normal m: rr = 0 in the middle, 1 at the ring number `rim`, where the water ends; side = 1 at the rim towards the window, -1 on the far side. The calm water of the wide pictures is painted from these (person/scene.py calm)"""
    import zoom; w = np.array(zoom.KEY, float); w -= m * (w @ m); w /= np.linalg.norm(w); o = P - P[rim].mean(0); o = o - m * (o @ m)[..., None]; r = np.linalg.norm(o, axis=-1); q = r / r[rim]; return q, (o @ w) / np.maximum(r, 1e-6) * np.clip(q * 2, 0, 1)


def looks(data, rr, side):
    for k, v in (("rr", rr), ("side", side)): data.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", np.asarray(v, np.float32).ravel())


def bead_mesh(S, which, name):
    V, F, base, tip, at, rr, sd = [], [], 0, [], [], [], []
    for b in which:
        R = b["R"]; nr, nt = (44, 112) if R > .4 else (30, 72) if R > .15 else (18, 40) if R > .075 else (14, 24); x, y, h = cap(b, nr, nt); X, Y = x + b["c"][0], y + b["c"][1]; e = nr - 5; cx, cy = X[e], Y[e]; Z = S.z(cx, cy); M = np.stack([cx - b["c"][0], cy - b["c"][1], np.ones(nt)], 1); g = np.linalg.lstsq(M, Z, rcond=None)[0]
        nn = np.array([-g[0], -g[1], 1.0]); nn /= np.linalg.norm(nn); P = np.stack([X, Y, x * g[0] + y * g[1] + g[2] + .004], -1) + h[..., None] * nn; V.append(P.reshape(-1, 3)); tip.append((np.clip(h / R, 0, 1) * min(R, .5)).ravel()); at.append(np.repeat(P[:1, 0], nr * nt, 0)); q = place(P, nn, e); rr.append(q[0].ravel()); sd.append(q[1].ravel()); i, j = np.meshgrid(np.arange(nr - 1), np.arange(nt), indexing="ij"); jn = (j + 1) % nt
        F.append((np.stack([i * nt + j, (i + 1) * nt + j, (i + 1) * nt + jn, i * nt + jn], -1) + base).reshape(-1, 4)); base += nr * nt
    V, F = np.concatenate(V), np.concatenate(F); me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype(np.float32).ravel()); me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.astype(np.int32).ravel()); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, F.size, 4, dtype=np.int32)); me.update(); me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); o = bpy.data.objects.new(name, me); marks(me, np.concatenate(tip) ** (1 / 1.8), np.concatenate(at)); looks(me, np.concatenate(rr), np.concatenate(sd)); stir(o, .12); return o


def solid(name, V, F):
    me = bpy.data.meshes.new(name); F = np.asarray(F, np.int32); me.vertices.add(len(V)); me.vertices.foreach_set("co", np.asarray(V, np.float32).ravel()); me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.ravel()); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, F.size, 4, dtype=np.int32)); me.update(); me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); return bpy.data.objects.new(name, me)


# the bead that slides into its neighbour. Film seconds: slides from 5.2, touches at about 6.35, one drop by about 7.4
SLIDE = [float(t) for t in np.arange(5.1, 8.21, .05)]


def foot(x, y, a, p):
    """1 - r^2 with an oval and a three-cornered error, smooth in the middle."""
    return 1 - x * x - y * y + 2 * a * (math.cos(p) * (x * x - y * y) - math.sin(p) * 2 * x * y) + .05 * (math.cos(2 * p) * (x ** 3 - 3 * x * y * y) - math.sin(2 * p) * (3 * x * x * y - y ** 3)) * np.exp(-np.maximum(x * x + y * y - 1.4, 0))


def slide(S, b):
    """b: the resting bead. One sheet over both drops; where there is no water it lies under the skin. Shapes over time as shape keys."""
    B = np.array(b["c"]); RB = b["R"]; RA = .43; RC = (RA ** 3 + RB ** 3) ** (1 / 3); g = .0155; X, Y = np.meshgrid(np.arange(B[0] - 1.25, B[0] + 1.25, g), np.arange(B[1] - 1.05, B[1] + 2.25, g)); Z = S.base(X, Y); n = S.normal(X, Y); ry = X.shape; co = []; ph = math.radians(66)
    Z = Z + np.median(S.relief(X, Y)) + .012
    for t in SLIDE:
        go = smooth(5.2, 6.7, t); A = B + np.array([.20 - .10 * go, 1.62 - .92 * go]); k = .02 + .42 * smooth(6.28, 7.3, t); one = smooth(6.45, 7.75, t); w = lambda cx, cy, R, a, p: foot((X - cx) / R, (Y - cy) / R, a, p) * R * R
        uA, uB = w(*A, RA, .05 + .05 * go, 1.4 - 1.4 * go + 3.1 * (1 - go)), w(*B, RB, .05, .7); q = np.clip(.5 + .5 * (uA - uB) / k, 0, 1); u = uB * (1 - q) + uA * q + k * q * (1 - q); c = B + (A - B) * RA ** 3 / RC ** 3; ring = .07 * math.exp(-max(t - 6.6, 0) / .55) * math.sin(max(t - 6.6, 0) * 7.5); uC = w(*c, RC, .06 + ring, 3.1); u = u * (1 - one) + uC * one
        d = (RB + (RC - RB) * one) / math.tan(ph); h = np.sqrt(np.maximum(u + d * d, 0)) - d; h = np.where(h > 0, h * (1 - .16 * np.clip((Y - B[1]) / RC, -1, 1)), h); co.append((np.stack([X, Y, Z], -1) + n * h[..., None]).reshape(-1, 3))
    a, b_ = ry; i, j = np.meshgrid(np.arange(a - 1), np.arange(b_ - 1), indexing="ij"); o = solid("Sliding bead", co[0], np.stack([i * b_ + j, i * b_ + j + 1, (i + 1) * b_ + j + 1, (i + 1) * b_ + j], -1).reshape(-1, 4)); o.shape_key_add(name="0", from_mix=False)
    for k in range(1, len(SLIDE)):
        o.shape_key_add(name=str(k), from_mix=False).data.foreach_set("co", co[k].astype(np.float32).ravel())
    import look, zoom; last = (getattr(look, "RANGE", None) or (0, 0))[0] > 2700; r = lambda q, R: np.hypot(X - q[0], Y - q[1]) / R; A = B + np.array([.20, 1.62]); two = r(A, RA) < r(B, RB); c = B + (B + np.array([.10, .70]) - B) * RA ** 3 / RC ** 3 if last else np.where(two[..., None], A, B); q = r(c, RC) if last else np.where(two, r(A, RA), r(B, RB))          # the calm water of the wide pictures: before the slide two drops, after it one
    c = np.broadcast_to(c, (*X.shape, 2)); dx, dy = X - c[..., 0], Y - c[..., 1]; w = np.array(zoom.KEY[:2]) / np.linalg.norm(zoom.KEY[:2]); looks(o.data, np.minimum(q, 1), (dx * w[0] + dy * w[1]) / np.maximum(np.hypot(dx, dy), 1e-6) * np.clip(q * 2, 0, 1)); return o


def slide_weights(t):
    x = np.interp(t, SLIDE, np.arange(len(SLIDE))); return np.maximum(0, 1 - np.abs(np.arange(1, len(SLIDE)) - x))


def hanging(S, H, seed=21, n=170):
    """Small beads caught on the down, above the skin."""
    rng = np.random.default_rng(seed); V, F, tip, at = [], [], [], []; nr, nt = 14, 24; lat = np.linspace(0, math.pi, nr); lon = np.arange(nt) * 2 * math.pi / nt; ok = 0
    for k in rng.permutation(len(H)):
        i = rng.integers(6, 12); p = H[k, i]; up = p[2] - S.base(p[0], p[1]); R = float(np.clip(np.exp(rng.normal(math.log(.05), .45)), .022, .13))
        if up < R * 1.3 or np.hypot(p[0], p[1]) < .7 + R or np.hypot(p[0] - .23, p[1] - 1.25) < .4:
            continue
        d = H[k, i + 1] - H[k, i - 1]; d /= np.linalg.norm(d); e = np.cross(d, [0, 0, 1.]); e /= np.linalg.norm(e); f = np.cross(e, d); la, lo = np.meshgrid(lat, lon, indexing="ij"); a = np.cos(la) * (1.22 + .1 * np.abs(np.cos(la)) ** 3); V.append((p + np.array([0, -.3, -.1]) * R + R * (a[..., None] * d + (np.sin(la) * np.cos(lo))[..., None] * e + (np.sin(la) * np.sin(lo))[..., None] * f)).reshape(-1, 3))
        ii, jj = np.meshgrid(np.arange(nr - 1), np.arange(nt), indexing="ij"); jn = (jj + 1) % nt; F.append((np.stack([ii * nt + jj, (ii + 1) * nt + jj, (ii + 1) * nt + jn, ii * nt + jn], -1) + ok * nr * nt).reshape(-1, 4)); tip.append(np.full(nr * nt, i / 13)); at.append(np.repeat(p[None], nr * nt, 0)); ok += 1
        if ok >= n:
            break
    o = solid("Hanging beads", np.concatenate(V), np.concatenate(F)); marks(o.data, np.concatenate(tip), np.concatenate(at)); stir(o); return o


def keyed(name, co, F, mat):
    """An object with one shape for every opening of the pore. co: (len(KEYS), n, 3)."""
    o = solid(name, co[0], F); o.shape_key_add(name="closed", from_mix=False)
    for k, c in zip(KEYS[1:], co[1:]):
        o.shape_key_add(name=f"open {k}", from_mix=False).data.foreach_set("co", np.asarray(c, np.float32).ravel())
    if mat:
        o.data.materials.append(mat)
    return o


def ride(S, name, V, F, x, y, mat=None):
    """Things that lie on the skin (V; x, y: where each point is fastened) go with it when the pore opens and pushes the skin outwards."""
    ro, th = np.hypot(x, y), np.arctan2(y, x); at = lambda k: np.stack(S.pore(ro, th, 0 * ro, k), -1); zero = at(KEYS[0]); return keyed(name, [V + (at(k) - zero if k else 0) for k in KEYS], F, mat)


def cells(S, seed=51):
    """Single dead cells: flat, crooked plates of about 30 micrometres with a real edge. They line the funnel like slates and lie loose on the skin round it."""
    rng = np.random.default_rng(seed); at = lambda ro, th, k: np.stack(S.pore(ro, th, S.relief(ro * np.cos(th), ro * np.sin(th)), k, False), -1); ro = .85 * rng.random(42000) ** .85; th = rng.uniform(0, 2 * math.pi, 42000); P = at(ro, th, 1.0); keep = []; cell = {}; gap = .040; big = np.clip(np.exp(rng.normal(math.log(.0195), .48, 42000)), .0085, .056)      # large tiles among small ones
    for i in range(len(P)):                                                        # slates: no two middles closer than `gap`
        if rng.random() < smooth(.12, .80, ro[i] * (1 + .25 * math.cos(3 * th[i] + 1) + .15 * math.cos(5 * th[i]))) * .97:
            continue
        c = tuple(np.floor(P[i] / gap).astype(int)); near = [j for a in (-1, 0, 1) for b in (-1, 0, 1) for d in (-1, 0, 1) for j in cell.get((c[0] + a, c[1] + b, c[2] + d), ())]
        if all(((P[i] - P[j]) ** 2).sum() > (.43 * (big[i] + big[j])) ** 2 for j in near):
            keep.append(i); cell.setdefault(c, []).append(i)
    slate = len(keep); ro, th = ro[keep], th[keep]; nest = np.column_stack([rng.uniform(-1.9, 1.9, (26, 2)), rng.uniform(.06, .30, 26)]); X = nest[rng.integers(0, 26, 430), :]; q = X[:, :2] + rng.normal(0, 1, (430, 2)) * X[:, 2:]; q = np.vstack([q, rng.uniform(-1.3, 1.3, (150, 2))]); q = q[np.hypot(*q.T) > .40]
    for b in S.shapes:
        q = q[np.hypot(q[:, 0] - b["c"][0], q[:, 1] - b["c"][1]) > b["R"] * 1.12 + .02]
    ro, th = np.concatenate([ro, np.hypot(*q.T)]), np.concatenate([th, np.arctan2(q[:, 1], q[:, 0]) % (2 * math.pi)]); n = len(ro); loose = np.arange(n) >= slate; print(slate, "slates,", n - slate, "loose cells")
    m, rings = 30, 5; a = np.arange(m) * 2 * math.pi / m; size = np.concatenate([big[keep], rng.uniform(.013, .026, n - slate)]); rim = np.stack([0 * size, 0 * size + .45, 1 - np.clip(.0034 / size, .06, .17), 1 - np.clip(.0009 / size, .018, .05), 0 * size + 1], 1); sides = rng.integers(5, 8, n); turn = rng.uniform(0, 6.28, n); E = np.empty((n, m))
    for i in range(n):
        s_ = np.sort((np.arange(sides[i]) + rng.uniform(-.24, .24, sides[i])) * 2 * math.pi / sides[i]) + turn[i]; d = rng.uniform(.78, 1.12, sides[i]); E[i] = (np.maximum(np.cos(a[None] - s_[:, None]), 0) ** 22 / d[:, None] ** 22).sum(0) ** (-1 / 22)
    E = np.minimum(E, 1.35); long_ = rng.uniform(.75, 1.0, n); u = rim[:, :, None] * E[:, None] * np.cos(a); v = rim[:, :, None] * E[:, None] * np.sin(a) * long_[:, None, None]; w = lambda lo, hi: rng.uniform(lo, hi, n)[:, None, None]; r2 = u * u + v * v
    curl = rng.random(n) < .13; lift = np.where(loose, .55, np.where(curl, .55, .07))[:, None, None]; up = lift * (w(.02, .16) * r2 + w(-.14, .14) * u * v + w(0, .22) * np.maximum(u * np.cos(turn)[:, None, None] + v * np.sin(turn)[:, None, None], 0) ** 2 + .03 * np.sin(5 * u + turn[:, None, None]) * np.cos(4 * v)); co = []
    tilt = rng.normal(0, .028, (n, 2)); above = np.where(loose, rng.uniform(.0015, .005, n), rng.uniform(.0006, .0026, n)); e = .012
    for k in KEYS:
        P = at(ro, th, k); dr = at(ro + e, th, k) - at(np.maximum(ro - e, 1e-4), th, k); dr /= np.linalg.norm(dr, axis=1, keepdims=True); rr = np.hypot(P[:, 0], P[:, 1]); dt = np.stack([-np.sin(th), np.cos(th), 0 * th], 1); N = np.cross(dr, dt); N *= np.sign(N[:, 2:3] + 1e-9); N /= np.linalg.norm(N, axis=1, keepdims=True)
        steep = 1 - N[:, 2]; T = dr + N * (tilt[:, :1] - .13 - .05 * steep[:, None]); B = dt + N * tilt[:, 1:]; full = np.hypot(*at(ro, th, 1.0)[:, :2].T); sc = size * np.clip(rr / full, .12, 1); Q = P[:, None, None] + N[:, None, None] * (above * np.clip(rr / full, .3, 1))[:, None, None, None] + sc[:, None, None, None] * (u[..., None] * T[:, None, None] + v[..., None] * B[:, None, None] + up[..., None] * N[:, None, None])
        low = Q[:, -1:] - N[:, None, None] * .0007; co.append(np.concatenate([Q, low, Q[:, 2:3] - N[:, None, None] * .0007], 1).reshape(-1, 3))
    R_ = rings + 2; i, j = np.meshgrid(np.arange(R_ - 1), np.arange(m), indexing="ij"); jn = (j + 1) % m; f = np.stack([i * m + j, (i + 1) * m + j, (i + 1) * m + jn, i * m + jn], -1).reshape(-1, 4); F = (f[None] + (np.arange(n) * R_ * m)[:, None, None]).reshape(-1, 4)
    m_ = bpy.data.materials.new("Dead cell"); m_.use_nodes = True; T, L = m_.node_tree.nodes, m_.node_tree.links; b = T["Principled BSDF"]; I = b.inputs; ri = T.new("ShaderNodeNewGeometry"); cr = T.new("ShaderNodeValToRGB"); el = cr.color_ramp.elements; el[0].color = (.70, .46, .35, 1); el[1].color = (.80, .60, .47, 1); L.new(ri.outputs["Random Per Island"], cr.inputs[0]); sk = T.new("ShaderNodeValToRGB"); e2 = sk.color_ramp.elements; e2[0].color = (.56, .33, .26, 1); e2[1].color = (.74, .52, .43, 1); L.new(ri.outputs["Random Per Island"], sk.inputs[0]); wa = T.new("ShaderNodeAttribute"); wa.attribute_name = "warm"; cm = T.new("ShaderNodeMix"); cm.data_type = "RGBA"; L.new(wa.outputs["Fac"], cm.inputs[0]); L.new(sk.outputs[0], cm.inputs[6]); L.new(cr.outputs[0], cm.inputs[7]); L.new(cm.outputs[2], I["Base Color"]); I["Roughness"].default_value = .27; I["Specular IOR Level"].default_value = .6
    no = T.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 330; no.inputs["Detail"].default_value = 4; tc = T.new("ShaderNodeTexCoord"); L.new(tc.outputs["Object"], no.inputs["Vector"]); bu = T.new("ShaderNodeBump"); bu.inputs["Distance"].default_value = .0011; L.new(no.outputs["Fac"], bu.inputs["Height"]); L.new(bu.outputs[0], I["Normal"]); wn = T.new("ShaderNodeTexNoise"); wn.inputs["Scale"].default_value = 8.5; wn.inputs["Detail"].default_value = 3; L.new(tc.outputs["Object"], wn.inputs["Vector"]); wr = T.new("ShaderNodeMapRange"); wr.inputs[1].default_value = .47; wr.inputs[2].default_value = .58; L.new(wn.outputs["Fac"], wr.inputs[0]); L.new(wr.outputs[0], I["Coat Weight"]); I["Coat Roughness"].default_value = .09; I["Coat IOR"].default_value = 1.45
    tr = T.new("ShaderNodeBsdfTranslucent"); L.new(cm.outputs[2], tr.inputs[0]); x = T.new("ShaderNodeMixShader"); ed = T.new("ShaderNodeAttribute"); ed.attribute_name = "edge"; en = T.new("ShaderNodeTexNoise"); en.inputs["Scale"].default_value = 62; en.inputs["Detail"].default_value = 1; L.new(tc.outputs["Object"], en.inputs["Vector"]); er = T.new("ShaderNodeMapRange"); er.interpolation_type = "SMOOTHSTEP"; er.inputs[1].default_value = .45; er.inputs[2].default_value = .62; er.inputs[3].default_value = .10; L.new(en.outputs["Fac"], er.inputs[0]); eb = T.new("ShaderNodeMath"); eb.operation = "MULTIPLY"; L.new(ed.outputs["Fac"], eb.inputs[0]); L.new(er.outputs[0], eb.inputs[1]); em = T.new("ShaderNodeMath"); em.operation = "MULTIPLY_ADD"; em.inputs[1].default_value = .38; em.inputs[2].default_value = .40; L.new(eb.outputs[0], em.inputs[0]); L.new(em.outputs[0], x.inputs[0]); L.new(b.outputs[0], x.inputs[1]); L.new(tr.outputs[0], x.inputs[2]); cl = T.new("ShaderNodeBsdfTransparent"); cl.inputs[0].default_value = (1, .985, .97, 1); y = T.new("ShaderNodeMixShader"); sh = T.new("ShaderNodeAttribute"); sh.attribute_name = "show"; iv = T.new("ShaderNodeMath"); iv.operation = "SUBTRACT"; iv.inputs[0].default_value = 1; ne = T.new("ShaderNodeValue"); ne.name = "Near"; ne.outputs[0].default_value = .22; nm = T.new("ShaderNodeMath"); nm.operation = "MULTIPLY"; L.new(sh.outputs["Fac"], nm.inputs[0]); L.new(ne.outputs[0], nm.inputs[1]); ey = T.new("ShaderNodeMath"); ey.operation = "MULTIPLY_ADD"; ey.inputs[1].default_value = .46; ey.inputs[2].default_value = .44; L.new(eb.outputs[0], ey.inputs[0]); thin = T.new("ShaderNodeMath"); thin.operation = "MULTIPLY"; L.new(nm.outputs[0], thin.inputs[0]); L.new(ey.outputs[0], thin.inputs[1]); L.new(thin.outputs[0], iv.inputs[1]); L.new(iv.outputs[0], y.inputs[0]); L.new(x.outputs[0], y.inputs[1]); L.new(cl.outputs[0], y.inputs[2]); L.new(y.outputs[0], T["Material Output"].inputs[0]); show = np.where(loose, rng.uniform(.18, .50, n), .86 - .50 * smooth(.06, .60, ro) + rng.uniform(-.10, .10, n)); warm = np.where(loose, 0, smooth(.34, .03, ro)); o = keyed("Dead cells", np.stack(co), F, m_)
    o.data.attributes.new("edge", "FLOAT", "POINT").data.foreach_set("value", np.tile(np.repeat([0, .03, .22, 1, 1, 1, .4], m), n).astype(np.float32))
    for name, v in (("show", show), ("warm", warm)):
        o.data.attributes.new(name, "FLOAT", "POINT").data.foreach_set("value", np.repeat(v, R_ * m).astype(np.float32))
    return o


def pore_hair(S):
    """One fine pale hair: up along the right wall of the pore, over the edge and out of the picture to the right. With the scales of its cuticle."""
    a0 = -.38; n, m = 900, 40; s = np.linspace(0, 1, n) ** 1.7; L = 2.6; ang = np.arange(m) * 2 * math.pi / m; co = []
    for k in KEYS:
        way = s * L; ro = np.minimum(way * .62, .20); W = np.stack(S.pore(ro + .002, np.full(n, a0), 0 * ro, k, False), -1); out = np.maximum(way - .20 / .62, 0); d = np.array([math.cos(a0), math.sin(a0), 0]); side = np.array([-d[1], d[0], 0]); c = W - d * .013 * min(1, k * 3 + .2) * np.exp(-out / .3)[:, None] + d * (out * .90)[:, None] - side * (.16 * out ** 1.6)[:, None] + np.array([0, 0, 1.]) * (.012 + .33 * out - .085 * out ** 2)[:, None] + (d * .075 - np.array([0, 0, .05])) * np.exp(-way / .035)[:, None]
        for _ in range(60):
            c[1:-1] = (c[:-2] + 2 * c[1:-1] + c[2:]) / 4
        t = np.gradient(c, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); e = np.cross(t, side); e /= np.linalg.norm(e, axis=1, keepdims=True); f = np.cross(t, e); dist = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))])
        ph = dist[:, None] / .0115 + .55 * np.sin(2 * ang + 1.3 * np.sin(dist[:, None] * 40)) + .3 * np.sin(3 * ang + dist[:, None] * 61); r = (.0082 * (1 - .5 * s ** 1.5))[:, None] * (1 + .075 * (ph % 1)); co.append((c[:, None] + r[..., None] * (np.cos(ang)[None, :, None] * e[:, None] + np.sin(ang)[None, :, None] * f[:, None])).reshape(-1, 3))
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m), indexing="ij"); jn = (j + 1) % m; F = np.stack([i * m + j, (i + 1) * m + j, (i + 1) * m + jn, i * m + jn], -1).reshape(-1, 4); q = bpy.data.materials.new("Pore hair"); q.use_nodes = True; T, K = q.node_tree.nodes, q.node_tree.links; b = T["Principled BSDF"]; I = b.inputs; I["Base Color"].default_value = (.78, .62, .44, 1); I["Roughness"].default_value = .30; tr = T.new("ShaderNodeBsdfTranslucent"); tr.inputs[0].default_value = (.85, .66, .45, 1); x = T.new("ShaderNodeMixShader"); x.inputs[0].default_value = .35; K.new(b.outputs[0], x.inputs[1]); K.new(tr.outputs[0], x.inputs[2]); K.new(x.outputs[0], T["Material Output"].inputs[0]); return keyed("Pore hair", np.stack(co), F, q)


def grains(S, seed=61):
    """Dried salt (small worn cubes) and specks of skin oil (low amber drops), mostly in the hollows."""
    rng = np.random.default_rng(seed); q = rng.uniform(-1.5, 1.5, (9000, 2)); q = q[(np.hypot(*q.T) > .36)]; h = S.relief(q[:, 0], q[:, 1]); q = q[h < np.quantile(h, .30)][:520]; n = len(q); salt = rng.random(n) < .42; r = np.clip(np.exp(rng.normal(math.log(.0055), .5, n)), .002, .017); la, lo = np.meshgrid(np.linspace(-1.5707, 1.5707, 12), np.arange(18) * 2 * math.pi / 18, indexing="ij"); sg = lambda v, p: np.sign(v) * np.abs(v) ** p; V = []; ob = []
    ii, jj = np.meshgrid(np.arange(11), np.arange(18), indexing="ij"); jn = (jj + 1) % 18; f = np.stack([ii * 18 + jj, ii * 18 + jn, (ii + 1) * 18 + jn, (ii + 1) * 18 + jj], -1).reshape(-1, 4)
    for kind, name in ((True, "Salt"), (False, "Skin oil")):
        V = []
        for k in np.where(salt == kind)[0]:
            p = .32 if kind else 1.0; c = np.stack([sg(np.cos(la), p) * sg(np.cos(lo), p), sg(np.cos(la), p) * sg(np.sin(lo), p), sg(np.sin(la), p)], -1).reshape(-1, 3)
            if kind:
                M = np.linalg.qr(rng.normal(size=(3, 3)))[0]; c = (c * rng.uniform(.6, 1.0, 3)) @ M * .75; z = .45
            else:
                c = c * [rng.uniform(.9, 1.5), 1, .55]; z = .1
            V.append(c * r[k] + [q[k, 0], q[k, 1], S.z(q[k, :1], q[k, 1:])[0] + r[k] * z])
        F = (f[None] + (np.arange(len(V)) * 216)[:, None, None]).reshape(-1, 4); w = q[np.where(salt == kind)[0]].repeat(216, 0); o = ride(S, name, np.concatenate(V), F, w[:, 0], w[:, 1]); m = bpy.data.materials.new(name); m.use_nodes = True; I = m.node_tree.nodes["Principled BSDF"].inputs; I["Transmission Weight"].default_value = .75 if kind else .9; I["IOR"].default_value = 1.54 if kind else 1.46; I["Roughness"].default_value = .22 if kind else .06; I["Base Color"].default_value = (.93, .91, .87, 1) if kind else (.93, .74, .45, 1); o.data.materials.append(m); ob.append(o)
    return ob


def film(S):
    """Thin water in the furrows round the pore: a calm sheet a little below the skin's own middle height; it shows only where the skin lies lower. Small ripples run on it."""
    st = 2; n = S.h.shape[0]; ring = S.A * np.expm1(S.K * S.DEC * np.arange(n)); a, b = np.searchsorted(ring, [.42, 2.6]); H = S.h.astype(float); w = np.exp(-np.arange(-36, 37) ** 2 / (2 * 14. ** 2)); w /= w.sum(); G = sum(x * np.roll(H, i - 36, 1) for i, x in enumerate(w))[a - 40:b + 40]; G = sum(x * G[i + 4:i + 4 + (b - a)] for i, x in enumerate(w))
    ro = ring[a:b:st, None]; th = (np.arange(S.h.shape[1]) * S.K * S.DEC)[None, ::st]; G = G[::st, ::st]; x, y = ro * np.cos(th), ro * np.sin(th); fade = smooth(.42, .62, ro) * smooth(2.6, 2.1, ro); z = S.base(x, y) + G - .0125 + .010 * np.sin(x * 2.3 + 1) * np.sin(y * 2.9 + .5) - .05 * (1 - fade); B = S.shapes[0]; cx, cy = B["c"]
    for u, v, R, b in [(cx, cy, B["R"], None)] + [(cx + .20 - .10 * k, cy + 1.62 - .92 * k, .43, None) for k in np.linspace(0, 1, 8)] + [(cx + .03 * k, cy + .25 * k, .47, None) for k in (0, 1, 2)] + [(*b["c"], b["R"], b) for b in S.shapes[1:]]:          # no film under the drops: water inside water mirrors the window as if it were foil
        r = np.hypot(x - u, y - v); near = r < R * 1.6
        if near.any():
            e = contour(b, np.arctan2(y[near] - v, x[near] - u)) if b else R; z[near] -= .09 * smooth(1.12, 1.0, r[near] / e)
    i, j = np.meshgrid(np.arange(x.shape[0] - 1), np.arange(x.shape[1]), indexing="ij"); m = x.shape[1]; jn = (j + 1) % m; F = np.stack([i * m + j, (i + 1) * m + j, (i + 1) * m + jn, i * m + jn], -1).reshape(-1, 4); return ride(S, "Water film", np.stack([x, y, z], -1).reshape(-1, 3), F, x.ravel(), y.ravel())


def flakes(S, seed=33, n=260):
    """Loose edges of dead cells: thin, crooked, half clear plates that hold on one side and curl up on the other."""
    rng = np.random.default_rng(seed); V, F, at, m = [], [], [], 13; ii, jj = np.meshgrid(np.arange(m - 1), np.arange(m - 1), indexing="ij"); Q = np.stack([ii * m + jj, (ii + 1) * m + jj, (ii + 1) * m + jj + 1, ii * m + jj + 1], -1).reshape(-1, 4); nest = np.column_stack([rng.uniform(-14, 14, (34, 2)), rng.uniform(.5, 1.8, 34)]); nest[:6] = [[-1.2, -.55, .45], [1.0, .75, .4], [2.6, -.4, .7], [-2.9, -.8, .8], [.4, 2.0, .6], [-.6, -2.1, .6]]; k = 0
    while k < n:
        c = nest[k % 34]; x0, y0 = c[:2] + rng.normal(0, c[2], 2); L = float(np.clip(np.exp(rng.normal(math.log(.050), .40)), .022, .12))
        if math.hypot(x0, y0) < .52 + L or any(math.hypot(x0 - b["c"][0], y0 - b["c"][1]) < b["R"] * 1.1 + L for b in S.shapes if b["R"] > .08):
            c[2] *= 1.03; continue
        gu, gv = np.meshgrid(np.linspace(-1, 1, m), np.linspace(-1, 1, m), indexing="ij"); du, dv = gu * np.sqrt(1 - gv ** 2 / 2), gv * np.sqrt(1 - gu ** 2 / 2)          # a round sheet, then an uneven outline
        t = np.arctan2(dv, du); e = 1 + .13 * np.sin(2 * t + k) + .09 * np.sin(3 * t + 2.3 * k) + .06 * np.sin(5 * t + 4.1 * k) + .04 * np.sin(8 * t + k); a = rng.uniform(0, 6.28); wide = rng.uniform(.5, .95); u = (du * e + 1) / 2; v = dv * e; p, q = u * L * 1.6, v * wide * L; x, y = x0 + math.cos(a) * p - math.sin(a) * q, y0 + math.sin(a) * p + math.cos(a) * q
        z = S.base(x, y) + np.median(S.relief(x[:3], y[:3])) + .001 + L * (rng.uniform(.04, .30) * np.maximum(u, 0) ** 2.2 + rng.uniform(-.06, .10) * u * v + .03 * u * np.sin(v * 5 + k)); z = np.maximum(z, S.z(x, y) + .0008 + .004 * u); V.append(np.stack([x, y, z], -1).reshape(-1, 3)); F.append(Q + k * m * m); at.append(np.tile([x0, y0], (m * m, 1))); k += 1
    at = np.concatenate(at); return ride(S, "Flakes", np.concatenate(V), np.concatenate(F), at[:, 0], at[:, 1])


def flake_material():
    m = bpy.data.materials.new("Flake"); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; b = N["Principled BSDF"]; I = b.inputs; I["Base Color"].default_value = (.66, .47, .38, 1); I["Roughness"].default_value = .30; I["Transmission Weight"].default_value = 0; I["Alpha"].default_value = .20; t = N.new("ShaderNodeBsdfTranslucent"); t.inputs[0].default_value = (.75, .52, .42, 1); x = N.new("ShaderNodeMixShader"); x.inputs[0].default_value = .08; L.new(b.outputs[0], x.inputs[1]); L.new(t.outputs[0], x.inputs[2]); L.new(x.outputs[0], N["Material Output"].inputs[0]); return m


def marks(data, tip, at):
    a = data.attributes.new("tip", "FLOAT", "POINT"); a.data.foreach_set("value", np.asarray(tip, np.float32).ravel()); a = data.attributes.new("at", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", np.asarray(at, np.float32).ravel())


# ------------------------------------------------------------------ down
def hairs(S, seed=12, n=4600, pts=14):
    rng = np.random.default_rng(seed); P = S.P1[np.hypot(*S.P1.T) < 29]; P = P[rng.permutation(len(P))[:n]]; P = P[np.hypot(P[:, 0], P[:, 1]) > .5]; n = len(P); L = np.clip(np.exp(rng.normal(math.log(1.35), .48, n)), .35, 4.2); lean = math.radians(-52) + rng.normal(0, .22, n) + .30 * np.sin(P[:, 0] * .21) + .25 * np.sin(P[:, 1] * .27 + 1); rise = np.clip(rng.normal(.50, .22, n), .12, 1.1); curl = rng.normal(0, .42, n); fall = rng.uniform(.2, 1.1, n); stuck = rng.random(n) < .22
    u = np.linspace(0, 1, pts); out = np.empty((n, pts, 3)); rad = np.empty((n, pts))
    for k in range(n):
        a = lean[k] + curl[k] * u; e = np.where(stuck[k], .12, rise[k] * (1 - fall[k] * u)); ds = L[k] / (pts - 1); x = P[k, 0] + np.concatenate([[0], np.cumsum(np.cos(a[:-1]) * np.cos(e[:-1]) * ds)]); y = P[k, 1] + np.concatenate([[0], np.cumsum(np.sin(a[:-1]) * np.cos(e[:-1]) * ds)]); up = np.concatenate([[0], np.cumsum(np.sin(e[:-1]) * ds)])
        if stuck[k]:
            up = .012 + .02 * np.abs(np.sin(u * 5 + k)) * u
        z = np.maximum(S.base(x, y) + np.maximum(up, .012), S.z(x, y) + .006); z[0] = S.z(x[:1], y[:1])[0] - .05; out[k] = np.stack([x, y, z], -1); rad[k] = rng.uniform(.0045, .0100) * (1 - .75 * u ** 1.6) * (.75 + .25 * smooth(0, .15, u))
    gone = (np.hypot(out[..., 0], out[..., 1]) < .32).any(1); out, rad = out[~gone], rad[~gone]; n = len(out); cu = bpy.data.hair_curves.new("Down"); cu.add_curves([pts] * n); cu.points.foreach_set("position", out.astype(np.float32).ravel()); cu.points.foreach_set("radius", rad.astype(np.float32).ravel())
    marks(cu, np.tile(u, n), out); o = bpy.data.objects.new("Down", cu); stir(o); return o, out


def stir(o, amount=.30):
    """The down moves a little in the air, the beads shiver; driven by the node "Clock"."""
    if "Stir" in bpy.data.node_groups and amount == .30:
        o.modifiers.new("Stir", "NODES").node_group = bpy.data.node_groups["Stir"]; return
    g = bpy.data.node_groups.new("Stir" if amount == .30 else "Shiver", "GeometryNodeTree"); g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); N, L = g.nodes, g.links; i, e = N.new("NodeGroupInput"), N.new("NodeGroupOutput"); s = N.new("GeometryNodeSetPosition"); t = N.new("GeometryNodeInputNamedAttribute"); t.data_type = "FLOAT"; t.inputs[0].default_value = "tip"
    c = N.new("ShaderNodeValue"); c.name = "Clock"; z = N.new("ShaderNodeTexNoise"); z.noise_dimensions = "4D"; z.inputs["Scale"].default_value = .35; z.inputs["Detail"].default_value = 1; L.new(c.outputs[0], z.inputs["W"]); m = N.new("ShaderNodeVectorMath"); m.operation = "SUBTRACT"; m.inputs[1].default_value = (.5, .5, .5); L.new(z.outputs["Color"], m.inputs[0]); p = N.new("ShaderNodeMath"); p.operation = "POWER"; p.inputs[1].default_value = 1.8; L.new(t.outputs[0], p.inputs[0])
    q = N.new("ShaderNodeVectorMath"); q.operation = "SCALE"; k = N.new("ShaderNodeMath"); k.operation = "MULTIPLY"; k.inputs[1].default_value = amount; pa = N.new("GeometryNodeInputNamedAttribute"); pa.data_type = "FLOAT_VECTOR"; pa.inputs[0].default_value = "at"; L.new(next(q for q in pa.outputs if q.enabled and q.type == "VECTOR"), z.inputs["Vector"]); L.new(p.outputs[0], k.inputs[0]); L.new(m.outputs[0], q.inputs[0]); L.new(k.outputs[0], q.inputs["Scale"]); L.new(i.outputs[0], s.inputs["Geometry"]); L.new(q.outputs[0], s.inputs["Offset"]); L.new(s.outputs[0], e.inputs[0]); md = o.modifiers.new("Stir", "NODES"); md.node_group = g


# ------------------------------------------------------------------ materials
def image(name, data=True):
    im = bpy.data.images.load(f"{OUT}/{name}.png", check_existing=True); im.colorspace_settings.name = "Non-Color" if data else "sRGB"; return im


PALE = (1.16, 1.20, 1.18)                                         # pores and creases swallow light: with the colours of her face this skin came out darker than the face round it by .76 .64 .61 (measured at 252 to 284); with these factors they are equal


def tone(t):
    """1 while her whole face is round the patch, 0 once it has filled the picture for a while: then the skin may be rich and dark"""
    import zoom; u = min(max(math.log(zoom.width(t) * 1e3 / 9.0) / math.log(48.0 / 9.0), 0), 1); return u * u * (3 - 2 * u)


def skin_material(S, k=1.0):
    m = bpy.data.materials.new("Skin"); m.use_nodes = True; T = m.node_tree; N, L = T.nodes, T.links; N.clear(); new = lambda k, **a: (lambda n: ([setattr(n, x, v) for x, v in a.items()], n)[1])(N.new(k)); out = new("ShaderNodeOutputMaterial"); uv = new("ShaderNodeUVMap", uv_map="sheet")

    def tex(n, data=True):
        t = new("ShaderNodeTexImage", image=image(n, data), extension="REPEAT", interpolation="Cubic" if n == "rest" else "Linear"); L.new(uv.outputs[0], t.inputs[0]); return t

    def math_(op, a, b=None, c=None, clamp=False):
        n = new("ShaderNodeMath", operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b, c)):
            if v is not None:
                L.new(v, n.inputs[i]) if hasattr(v, "links") else setattr(n.inputs[i], "default_value", v)
        return n.outputs[0]
    col, rest, mask = tex("colour", False), tex("rest"), tex("mask"); sep = new("ShaderNodeSeparateColor"); L.new(mask.outputs[0], sep.inputs[0]); wet, crease, dry = sep.outputs; wet = math_("MAXIMUM", wet, new("ShaderNodeAttribute", attribute_name="wall").outputs["Fac"]); un = new("ShaderNodeAttribute", attribute_name="under").outputs["Fac"]; nearpore = new("ShaderNodeAttribute", attribute_name="inner").outputs["Fac"]; wet = math_("MULTIPLY", wet, math_("SUBTRACT", 1.0, math_("MULTIPLY", nearpore, .7))); height = math_("MULTIPLY", rest.outputs[0], (S.info["hi"] - S.info["lo"]) * RELIEF)
    b1 = new("ShaderNodeBump"); b1.inputs["Strength"].default_value = 1; b1.inputs["Distance"].default_value = k; L.new(height, b1.inputs["Height"]); b2 = new("ShaderNodeBump"); b2.inputs["Strength"].default_value = .28; b2.inputs["Distance"].default_value = k; L.new(height, b2.inputs["Height"])
    # skin that is wet or under water is darker and richer
    dv = new("ShaderNodeValue", name="Depth"); dv.outputs[0].default_value = 1; depth = dv.outputs[0]; low = math_("MULTIPLY", new("ShaderNodeAttribute", attribute_name="deep").outputs["Fac"], math_("DIVIDE", math_("SUBTRACT", 1.0, depth), .55, clamp=True))          # 1 under the cells of the open pore
    deep = new("ShaderNodeGamma"); red = new("ShaderNodeMix", data_type="RGBA"); L.new(new("ShaderNodeAttribute", attribute_name="inner").outputs["Fac"], red.inputs[0]); L.new(col.outputs[0], red.inputs[6]); red.inputs[7].default_value = (.44, .245, .175, 1); L.new(red.outputs[2], deep.inputs[0]); tv = new("ShaderNodeValue", name="Tone"); tv.outputs[0].default_value = 0; L.new(math_("ADD", 1.0, math_("MULTIPLY", math_("ADD", math_("MULTIPLY", wet, .20), math_("MULTIPLY", un, .26)), math_("SUBTRACT", 1.0, math_("MULTIPLY", tv.outputs[0], .8)))), deep.inputs[1]); dryout = math_("SUBTRACT", 1.0, un); hs = new("ShaderNodeHueSaturation"); L.new(deep.outputs[0], hs.inputs["Color"]); L.new(math_("SUBTRACT", 1.0, math_("MULTIPLY", low, .08)), hs.inputs["Saturation"]); L.new(math_("SUBTRACT", 1.0, math_("MULTIPLY", low, math_("ADD", .04, math_("MULTIPLY", crease, .30)))), hs.inputs["Value"]); shaders = []
    up = new("ShaderNodeVectorMath", operation="MULTIPLY"); L.new(hs.outputs[0], up.inputs[0]); up.inputs[1].default_value = PALE; cap = new("ShaderNodeVectorMath", operation="MINIMUM"); L.new(up.outputs[0], cap.inputs[0]); cap.inputs[1].default_value = (.96, .92, .90); pale = new("ShaderNodeMix", data_type="RGBA"); L.new(tv.outputs[0], pale.inputs[0]); L.new(hs.outputs[0], pale.inputs[6]); L.new(cap.outputs[0], pale.inputs[7])
    for radius, scale in (((1.0, .36, .19), 2.0), ((1.0, .55, .38), .16)):
        p = new("ShaderNodeBsdfPrincipled", subsurface_method="RANDOM_WALK"); I = p.inputs; L.new(pale.outputs[2], I["Base Color"]); I["Subsurface Weight"].default_value = 1; rm = new("ShaderNodeMix", data_type="VECTOR"); L.new(low, rm.inputs[0]); rm.inputs[4].default_value = radius; rm.inputs[5].default_value = (.80, .37, .24); L.new(rm.outputs[1], I["Subsurface Radius"]); L.new(math_("MULTIPLY", depth, scale * k), I["Subsurface Scale"]); I["Subsurface Anisotropy"].default_value = 0; I["IOR"].default_value = 1.42; L.new(b1.outputs[0], I["Normal"])
        L.new(math_("SUBTRACT", math_("ADD", .40, math_("MULTIPLY", dry, .14)), math_("MULTIPLY", wet, .06)), I["Roughness"]); L.new(math_("MULTIPLY", .5, math_("ADD", .08, math_("MULTIPLY", dryout, .92))), I["Specular IOR Level"]); L.new(math_("MULTIPLY", math_("MULTIPLY", wet, dryout), .95), I["Coat Weight"]); I["Coat Roughness"].default_value = .11; I["Coat IOR"].default_value = 1.5; L.new(b2.outputs[0], I["Coat Normal"]); shaders.append(p)
    mix = new("ShaderNodeMixShader"); mix.inputs[0].default_value = .50; L.new(shaders[0].outputs[0], mix.inputs[1]); L.new(shaders[1].outputs[0], mix.inputs[2]); L.new(mix.outputs[0], out.inputs[0]); return m


def water_material():
    m = bpy.data.materials.new("Water"); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); out = N.new("ShaderNodeOutputMaterial"); g = N.new("ShaderNodeBsdfGlass"); g.inputs["IOR"].default_value = 1.333; g.inputs["Roughness"].default_value = 0; g.inputs["Color"].default_value = (.995, .998, 1, 1); s = N.new("ShaderNodeBsdfGlossy"); s.inputs["Roughness"].default_value = .0; f = N.new("ShaderNodeFresnel"); f.inputs[0].default_value = 1.62; x = N.new("ShaderNodeMixShader"); geo = N.new("ShaderNodeNewGeometry"); k = N.new("ShaderNodeMath"); k.operation = "MULTIPLY"; inv = N.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1; L.new(geo.outputs["Backfacing"], inv.inputs[1]); L.new(f.outputs[0], k.inputs[0]); L.new(inv.outputs[0], k.inputs[1]); L.new(k.outputs[0], x.inputs[0]); L.new(g.outputs[0], x.inputs[1]); L.new(s.outputs[0], x.inputs[2]); L.new(x.outputs[0], out.inputs[0]); return m


def ripple(m):
    """Small running ripples for the thin film: moved by the node "Time"."""
    N, L = m.node_tree.nodes, m.node_tree.links; tc = N.new("ShaderNodeTexCoord"); t = N.new("ShaderNodeValue"); t.name = "Time"; n = N.new("ShaderNodeTexNoise"); n.noise_dimensions = "4D"; n.inputs["Scale"].default_value = 13; n.inputs["Detail"].default_value = 2; L.new(tc.outputs["Object"], n.inputs["Vector"]); L.new(t.outputs[0], n.inputs["W"]); b = N.new("ShaderNodeBump"); b.inputs["Distance"].default_value = .010; L.new(n.outputs["Fac"], b.inputs["Height"])
    for q in N:
        if q.type in ("BSDF_GLASS", "BSDF_GLOSSY"):
            L.new(b.outputs[0], q.inputs["Normal"])


def hair_material():
    m = bpy.data.materials.new("Down"); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); out = N.new("ShaderNodeOutputMaterial"); h = N.new("ShaderNodeBsdfHairPrincipled"); h.parametrization = "MELANIN"; I = h.inputs; I["Melanin"].default_value = .045; I["Melanin Redness"].default_value = .35; I["Roughness"].default_value = .22; I["Radial Roughness"].default_value = .35; I["Random Color"].default_value = .4; I["Random Roughness"].default_value = .3; L.new(h.outputs[0], out.inputs[0]); return m


def base(S, x, y):
    """the smooth height of her cheek, for other scenes (called through parts, so that the right cheek.py is found)"""
    return S.base(x, y)


def nearby(S):
    """The drops this run can see: all, or in a run that begins after we are close, those within twice the half diagonal of its widest picture. Saves up to .7 GB."""
    import look, zoom; a, b = getattr(look, "RANGE", (0, 0)); far = 2 * .574 * zoom.width(a / 60) * 1e3 + 1 if 262 <= a <= b <= 576 else 1e9; k = [b for b in S.shapes[1:] if math.hypot(*b["c"]) - b["R"] < far]; print("drops:", len(k), "of", len(S.shapes) - 1); return k


def load(q="rough", unit=1e-3):
    """unit: metres per Blender unit of the scene it goes into (person .01)."""
    k = 1e-3 / unit; S = Sheet(); plan_beads(S); C = bpy.data.collections.new("Cheek patch"); bpy.context.scene.collection.children.link(C); skin = skin_mesh(S); skin.data.materials.append(skin_material(S, k)); water = water_material(); beads = bead_mesh(S, nearby(S), "Beads"); pair = slide(S, S.shapes[0]); (down, H) = hairs(S); down.data.materials.append(hair_material()); hang = hanging(S, H); fl = flakes(S); fl.data.materials.append(flake_material()); near = [cells(S), pore_hair(S)]; bits = grains(S); wf = film(S); w2 = water.copy(); w2.name = "Film"; ripple(w2); wf.data.materials.append(w2)
    for o in (beads, pair, hang):
        o.data.materials.append(water)
    for o in (skin, beads, down, pair, hang, fl, wf, *near, *bits):
        C.objects.link(o); o.scale = (k, k, k)
    for o in (skin, pair, *near, *bits, fl, wf):                                 # a new shape starts at 1.0 in Blender 5.2: without this the pore stands wide open in every scene that does not animate it
        for kb in o.data.shape_keys.key_blocks[1:]:
            kb.value = 0
    return dict(collection=C, skin=skin, beads=beads, hair=down, pair=pair, water=[beads, pair, hang], opens=[skin, *near, *bits, fl, wf], depth=skin.data.materials[0].node_tree, ripple=w2.node_tree, cells=near[0].data.materials[0].node_tree, clocks=[bpy.data.node_groups["Stir"].nodes["Clock"], bpy.data.node_groups["Shiver"].nodes["Clock"]], sheet=S)
