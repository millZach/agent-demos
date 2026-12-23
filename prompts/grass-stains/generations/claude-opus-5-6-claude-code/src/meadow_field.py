"""Where every plant of the meadow stands, how the wind and the feet bend it. Pure numpy; the same result for every piece of the film."""
import numpy as np, os
import terrain, wind
FPS = 30.0
BELT = (54.0, 80.0)

def vnoise(x, y, L, seed):
    """Smooth value noise 0..1 with wavelength L."""
    g = np.random.default_rng(seed).uniform(0, 1, (256, 256)); X, Y = np.asarray(x) / L + 1000.3, np.asarray(y) / L + 1000.7
    i, j = np.floor(X).astype(int), np.floor(Y).astype(int); u, v = X - i, Y - j; u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
    f = lambda a, b: g[(i + a) & 255, (j + b) & 255]
    return (f(0, 0) * (1 - u) + f(1, 0) * u) * (1 - v) + (f(0, 1) * (1 - u) + f(1, 1) * u) * v
def fbm(x, y, L, seed, o=3): return sum(vnoise(x, y, L / 2 ** k, seed + k) * .5 ** k for k in range(o)) / sum(.5 ** k for k in range(o))
def ss(x, a, b): t = np.clip((np.asarray(x) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def belt(x, y):
    """Dandelion density 0..1: ragged edges, thick and thin places."""
    e = 5.0 * (fbm(x, y, 9.0, 301) - .5) + 2.6 * (fbm(x, y, 2.6, 305) - .5)
    a = ss(y + e, BELT[0] - 1.2, BELT[0] + 3.2) * (1 - ss(y + e, BELT[1] - 3.0, BELT[1] + 1.5))
    return a * (0.42 + 0.95 * ss(fbm(x, y, 3.4, 311), .30, .68)) + 0.010 * ss(y, 25, 54) * (y < 100)

def thin(x, y):
    """1 where the sward is thin and soil shows."""
    t = ss(fbm(x, y, 3.3, 401), .61, .76) * .70
    for mx, my, mr, mh in terrain.MOLES: t = np.maximum(t, 1 - ss(np.hypot(x - mx, y - my), mr * 1.0, mr * 1.9))
    return t
def lush(x, y): return fbm(x, y, 5.5, 501)                      # taller, greener places
def tall(x, y): return 0.74 + 0.62 * (fbm(x, y, 4.2, 601) - .5) * 1.6 + 0.30 * (vnoise(x, y, .8, 607) - .5) - .28 * thin(x, y)

class Layer:
    """Plants of one level of detail on a jittered grid. keep(x, y) -> probability."""
    def __init__(s, name, box, d, seed, prob):
        g = np.random.default_rng(seed); nx, ny = int((box[1] - box[0]) / d), int((box[3] - box[2]) / d); s.name = name
        i, j = np.meshgrid(np.arange(nx), np.arange(ny)); n = nx * ny
        x = box[0] + (i.ravel() + g.uniform(-.1, 1.1, n)) * d; y = box[2] + (j.ravel() + g.uniform(-.1, 1.1, n)) * d; u = g.uniform(0, 1, n); s.rnd = g.uniform(0, 1, (n, 6))
        k = np.zeros(n, bool); 
        for a in range(0, n, 200000): k[a:a + 200000] = u[a:a + 200000] < prob(x[a:a + 200000], y[a:a + 200000])
        s.x, s.y, s.rnd = x[k], y[k], s.rnd[k]; s.n = len(s.x)
    def cut(s, k):
        for a in ("x", "y", "z", "gx", "gy", "rnd", "shape", "size", "hs", "tint", "yaw", "mir", "flex", "bare"):
            if hasattr(s, a): setattr(s, a, getattr(s, a)[k])
        s.n = len(s.x)
    def ground(s):
        e = .06; s.z = terrain.height(s.x, s.y); s.gx = (terrain.height(s.x + e, s.y) - terrain.height(s.x - e, s.y)) / (2 * e); s.gy = (terrain.height(s.x, s.y + e) - terrain.height(s.x, s.y - e)) / (2 * e)

class CamDistance:
    """Smallest distance on the ground from the camera's whole route, so that the level of detail never changes during the film."""
    def __init__(s, cam):
        c = np.asarray(cam)[:, :2]; k = [0]
        for i in range(len(c)):
            if np.hypot(*(c[i] - c[k[-1]])) > .4: k.append(i)
        s.c = c[k]
    def __call__(s, x, y):
        d = np.full(np.shape(x), 1e9)
        for c in s.c: d = np.minimum(d, (x - c[0]) ** 2 + (y - c[1]) ** 2)
        return np.sqrt(d)

class Breeze:
    """Springy grass on a coarse grid: two kinds of stiffness, followed frame by frame. get(x, y) -> bend (n, 2, 2) in radians, wind speed (n,)."""
    X0, X1, Y0, Y1, D = -50.0, 50.0, -16.0, 130.0, 0.5
    def __init__(s):
        s.nx, s.ny = int((s.X1 - s.X0) / s.D) + 1, int((s.Y1 - s.Y0) / s.D) + 1; s.gx, s.gy = np.meshgrid(s.X0 + np.arange(s.nx) * s.D, s.Y0 + np.arange(s.ny) * s.D)
        s.frame = None; s.w = np.array([11.5, 7.6]); s.zeta = np.array([.26, .34])
    def target(s, t):
        w = wind.wind(s.gx, s.gy, t); u = np.linalg.norm(w, axis=-1); s.u = u; return w / np.maximum(u, 1e-6)[..., None] * (1.30 * (1 - np.exp(-(u / 6.4) ** 1.15)))[..., None]
    def go(s, frame):
        if s.frame is None or frame < s.frame or frame > s.frame + 90:
            s.frame = frame - 120; s.tg = s.target(s.frame / FPS); s.b = np.repeat(s.tg[..., None, :], 2, -2); s.v = np.zeros_like(s.b)
        while s.frame < frame:
            a = s.tg; b = s.target((s.frame + 1) / FPS); m = 4; h = 1 / FPS / m
            for k in range(m):
                g = (a + (b - a) * ((k + 1) / m))[..., None, :]; s.v += h * (s.w[:, None] ** 2 * (g - s.b) - 2 * (s.zeta * s.w)[:, None] * s.v); s.b += h * s.v
            s.tg = b; s.frame += 1
    def get(s, x, y):
        X = np.clip((x - s.X0) / s.D, 0, s.nx - 1.001); Y = np.clip((y - s.Y0) / s.D, 0, s.ny - 1.001); i, j = X.astype(int), Y.astype(int); u, v = X - i, Y - j
        def f(A): u_, v_ = (u.reshape(-1, *[1] * (A.ndim - 2)), v.reshape(-1, *[1] * (A.ndim - 2))); return (A[j, i] * (1 - u_) + A[j, i + 1] * u_) * (1 - v_) + (A[j + 1, i] * (1 - u_) + A[j + 1, i + 1] * u_) * v_
        return f(s.b), f(s.u)

def leg_stamps(cache):
    """The furrow that legs leave when they go through shin-high grass: a lasting lean along their way, broken where the robot is in the air."""
    import skeleton as S
    p = os.path.join(cache, "motion.npz")
    if not os.path.exists(p): return np.zeros((0, 9))
    M = np.load(p)["M"][:, :, :, 3].astype(float); out = []
    for a, b in (("shin_R", "foot_R"), ("shin_L", "foot_L"), ("foot_R", "toes_R"), ("foot_L", "toes_L")):
        for u in (.45, .75, 1.0) if a[0] == "s" else (.8,):
            P = M[:, S.INDEX[a]] * (1 - u) + M[:, S.INDEX[b]] * u; V = np.gradient(P, axis=0) * FPS; h = P[:, 2] - terrain.height(P[:, 0], P[:, 1]); sp = np.hypot(V[:, 0], V[:, 1])
            for f in np.nonzero((h < .20) & (sp > .5))[0]:
                n = max(int(sp[f] / FPS / .09), 1)
                for k in range(n): q = P[f] + V[f] / FPS * (k / n); out.append((f, q[0], q[1], np.arctan2(-V[f, 0], V[f, 1]), .07, .035, V[f, 0], V[f, 1], .34 * np.clip((.22 - h[f]) / .10, 0, 1)))
    return np.array(out)

class Press:
    """What feet and bodies did to the plants. Rows (frame, x, y, yaw, half_length, half_width, push_x, push_y, strength); yaw is measured like the robot's: 0 = facing +Y, + turns towards -X (right-handed about Z)."""
    def __init__(s, files, extra=None):
        r = [np.load(f) for f in files if os.path.exists(f)] + ([extra] if extra is not None and len(extra) else []); s.r = np.concatenate(r) if r else np.zeros((0, 9)); s.r = s.r[np.argsort(s.r[:, 0], kind="stable")]
    def bind(s, x, y, reach=.075):
        """For every plant the first and the strongest pressing: frame0, level0, frame1, level1, direction."""
        n = len(x); s.f0 = np.full(n, 1e9); s.p = np.zeros(n); s.f1 = np.full(n, 1e9); s.p1 = np.zeros(n); s.d = np.zeros((n, 2)); s.d1 = np.zeros((n, 2)); s.pale = np.zeros(n); s.palef = np.full(n, 1e9)
        for f, sx, sy, yaw, hl, hw, px, py, st in s.r:
            R = hl + hw + reach + .32; k = np.nonzero((np.abs(x - sx) < R) & (np.abs(y - sy) < R))[0]
            if not len(k): continue
            dx, dy = x[k] - sx, y[k] - sy; c, q = np.cos(yaw), np.sin(yaw); a = -q * dx + c * dy; b = c * dx + q * dy     # along, across
            e = np.sqrt((a / (hl + reach)) ** 2 + (b / (hw + reach)) ** 2); w = min(st * 1.15, 1.0) * (1 - ss(np.sqrt((a / (hl + .24)) ** 2 + (b / (hw + .17)) ** 2), .55, 1.25)); m = w > .05; s.palef[k[m]] = np.minimum(s.palef[k[m]], f); s.pale[k] = np.maximum(s.pale[k], w); p = st ** .5 * (1 - .55 * ss(e, .85, 1.25)) * (1 - ss(e, 1.25, 1.75)); hit = p > .22; k, p, a, b = k[hit], p[hit], a[hit], b[hit]
            if not len(k): continue
            push = np.array([px, py]); m = np.hypot(px, py); push = push / m if m > 1e-6 else np.zeros(2)
            out = np.stack([x[k] - sx, y[k] - sy], -1); out /= np.maximum(np.linalg.norm(out, axis=-1, keepdims=True), 1e-6); d = push * (1.0 if m > 1e-6 else 0) + out * .55; d /= np.maximum(np.linalg.norm(d, axis=-1, keepdims=True), 1e-6)
            new = s.f0[k] > 1e8; kn = k[new]; s.f0[kn] = f; s.p[kn] = p[new]; s.d[kn] = d[new]
            old = ~new; ko = k[old]; up = p[old] > np.maximum(s.p[ko], s.p1[ko]) + .15; ko = ko[up]; s.f1[ko] = f; s.p1[ko] = p[old][up]; s.d1[ko] = d[old][up]
        s.any = s.f0 < 1e8
    def now(s, frame, k):
        """(level 0..1, direction, seconds since) of the plants k in this frame. A plant goes down over two frames."""
        f0, f1, p, p1 = s.f0[k], s.f1[k], s.p[k], s.p1[k]; L = np.where(frame >= f0, p, np.where(frame >= f0 - 1, p * .5, 0)); L = np.where(frame >= f1, p1, L)
        return L, np.where((frame >= f1)[:, None], s.d1[k], s.d[k]), np.maximum(frame - np.where(frame >= f1, f1, f0), 0) / FPS

def rough_camera(cache):
    """Stand-in route of the phone until the real one exists: positions (1440, 3) and view directions."""
    F = 1440; t = np.arange(F) / 30; p = os.path.join(cache, "motion.npz"); c = os.path.join(cache, "camera.npz")
    if os.path.exists(c): c = np.load(c); return c["pos"].astype(float), -c["R"][:, :, 2].astype(float)
    if os.path.exists(p):
        M = np.load(p)["M"]; r = M[:, 1, :, 3].astype(float)
    else:
        v = np.interp(t, [0, 3.9, 4.5, 9, 12, 18.9, 19.3, 22.6, 39.9, 40.6, 42, 48], [0, 0, 1.0, 2.5, 5.0, 8.3, 5, 0, 0, -1.5, -3.4, -3.6]) * np.cos(np.radians(25)); y = .45 + np.cumsum(v) / 30; x = np.interp(t, [0, 10, 19, 23, 41, 42, 48], [.35, .3, .5, .9, .9, 1.3, 1.2])
        r = np.stack([x, y, terrain.height(x, y) + .95], -1)
    k = np.exp(-np.linspace(-2, 2, 31) ** 2); k /= k.sum(); r = np.stack([np.convolve(np.pad(r[:, i], 15, mode="edge"), k, "valid") for i in range(3)], -1)
    back = np.interp(t, [0, 4, 6, 10, 18.5, 21, 26, 30, 32, 40, 42, 48], [1.45, 1.45, 1.8, 3.5, 9, 9.5, 4, 1.3, .85, .85, .85, .85]); cy = r[:, 1] - back; cy = np.where(t > 40, r[np.searchsorted(t, 40.0), 1] - .85, cy); cx = r[:, 0] * .5 - np.interp(t, [0, 5, 10, 23, 31, 48], [1.0, .5, .5, .3, .35, .35])
    hh = np.interp(t, [0, 28, 31, 40, 43, 48], [1.5, 1.5, .62, .62, 1.3, 1.45]); c = np.stack([cx, cy, terrain.height(cx, cy) + hh], -1); d = r - c; d[:, 2] += np.interp(t, [0, 40, 44], [-.1, -.1, .4]); a = np.interp(t, [0, 21, 23], [0, 0, 1]); return c, d / np.linalg.norm(d, axis=-1, keepdims=True)

def dress(L, seed, flex=1.0, size=(.9, 1.15), hs=(.85, 1.15), yaw=.5):
    """Size, turn and colour of every plant of a layer."""
    g = np.random.default_rng(seed); n = L.n; T = tall(L.x, L.y); lu = lush(L.x, L.y); th = thin(L.x, L.y); L.ground()
    L.size = g.uniform(*size, n); L.hs = g.uniform(*hs, n) * T; L.yaw = g.uniform(-yaw, yaw, n); L.mir = g.choice([-1.0, 1.0], n); L.flex = flex * g.uniform(.82, 1.18, n) * np.clip(.55 + .5 * L.hs, .6, 1.2)
    hue = np.clip(1.15 - 1.5 * lu + .35 * (vnoise(L.x, L.y, 1.3, 733) - .5) + g.normal(0, .12, n), 0, 1); L.tint = np.stack([hue, g.uniform(.86, 1.14, n) * (1.06 - .22 * lu), .30 * th * g.uniform(0, 1, n), np.zeros(n)], -1); return L

CLOCKS, CSTEPS, BMAX = 6, 28, 1.45
def clock_layers():
    """Every dandelion near the route, the same list for the burst simulation: position, stem shape, size. Independent of camera and frames."""
    L = Layer("clock", (-10.5, 10.5, 24, 100), .125, 101, lambda x, y: np.clip(belt(x, y) * .92, 0, 1) * (np.abs(x) < 10.5)); dress(L, 102, flex=.78, size=(.92, 1.1), hs=(.9, 1.2), yaw=.7); L.hs = np.clip(L.hs, .62, 1.3); L.shape = (L.rnd[:, 5] * CLOCKS).astype(int); L.bare = np.random.default_rng(103).uniform(0, 1, L.n); L.id = np.arange(L.n); return L
