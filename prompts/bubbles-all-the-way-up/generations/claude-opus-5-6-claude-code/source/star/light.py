"""What gives light round the sun, as numbers (pure numpy, no Blender): corona, dust sheet, tails and heads of comets, traces of planets, the far star.
Every function gives places (n, m, 3) and colours (n, m, 3) of a net. place.py writes them into meshes that only add light."""
import numpy as np
import path
from orbits import *

RS = .026                                                                                  # radius of the sun (far too large for its family, or nobody would see it)
def _s(u): return u * u * (3 - 2 * u)
def up(x, a, b): return _s(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))

# ---------------------------------------------------------------- noise
def noise(p, seed=0):
    """smooth noise in space, about -1 to 1, cells of size 1"""
    p = np.asarray(p, np.float64) + 1000.5; i = np.floor(p).astype(np.int64); f = p - i; u = f * f * f * (f * (f * 6 - 15) + 10); r = 0.
    for k in range(8):
        o = np.array([k & 1, k >> 1 & 1, k >> 2 & 1]); c = i + o; h = (c[..., 0] * 73856093 ^ c[..., 1] * 19349663 ^ c[..., 2] * 83492791 ^ seed * 2654435761) & 0x7fffffff; h = (h * 1103515245 + 12345) & 0x7fffffff; h ^= h >> 13; h = (h * 1597334677) & 0x7fffffff
        a, z = h / 0x7fffffff * 2 * np.pi, ((h * 48271) % 0x7fffffff) / 0x7fffffff * 2 - 1; q = np.sqrt(1 - z * z); d = f - o; w = np.prod(np.where(o, u, 1 - u), -1); r = r + w * (np.cos(a) * q * d[..., 0] + np.sin(a) * q * d[..., 1] + z * d[..., 2])
    return r * 1.6
def fbm(p, n, seed=0, gain=.5, lac=2.03): return sum(gain ** k * noise(p * lac ** k, seed + k) for k in range(n))
def n2(a, b, seed=0): a, b = np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float)); return noise(np.stack([a, b, 0 * a + 7.3 * seed], -1), seed)

# ---------------------------------------------------------------- round veils that face the lens
def round_net(at, A, radii, n):
    """rings round `at` in the plane of the picture"""
    ph = np.arange(n) * 2 * np.pi / n; return at + radii[:, None, None] * (np.cos(ph)[None, :, None] * A[:, 0] + np.sin(ph)[None, :, None] * A[:, 1])

CR, CS = np.geomspace(.94, 36., 96), 960                                                   # corona: distances in sun radii, directions
def corona_static():
    """four maps of streamers. 0 stands still, 1 to 3 get stronger and weaker in turn. Angle 0 = along the plane of the planets"""
    rng = np.random.default_rng(23); ph = np.arange(CS) * 2 * np.pi / CS; x = CR[:, None]; lx = np.log(x); wrap = lambda d: (d + np.pi) % (2 * np.pi) - np.pi; M = np.zeros((4, len(CR), CS)); M[0] = .50 * x ** -2.5 * (.70 + .30 * np.cos(ph) ** 2)
    def ray(k, p, L, w0, w1, h, a, bend, e): d = wrap(ph - p - bend * lx); s = w1 + (w0 - w1) * np.exp(-(x - 1) / h); M[k] += a * x ** -e * np.exp(-(x / L) ** 1.7) * np.exp(-.5 * (d / s) ** 2)
    for i in range(13): ray(1 + i % 3, np.pi * (i % 2) + rng.normal(0, .48), rng.uniform(7, 25), rng.uniform(.10, .26), rng.uniform(.008, .022), rng.uniform(1., 2.4), rng.uniform(.4, 1.4), rng.normal(0, .06), 1.55)       # broad ones: wide below, a thin stalk above
    for i in range(190): u = rng.uniform(); ray(i % 4, rng.uniform(-np.pi, np.pi), 2.2 + 15 * u ** 2.6, .02, rng.uniform(.0035, .011), 1.5, rng.uniform(.10, .75), rng.normal(0, .035), rng.uniform(1.5, 2.1))                    # fine ones
    c = np.stack(np.broadcast_arrays(np.cos(ph) * 5, np.sin(ph) * 5, lx * 1.1), -1); return M * np.exp(.55 * fbm(c, 4, 31, .6)) * (1 - up(x, 20, 36))
def corona(M, t): return M[0] + sum(M[k] * (1 + .38 * np.sin(2 * np.pi * t / T_ + k * 2.1)) for k, T_ in ((1, 3.1), (2, 2.3), (3, 4.3)))

# ---------------------------------------------------------------- the sheet of dust
DR, DS = np.geomspace(.03, 12.5, 440), 720
def phase(c, g=.45): return .42 * (1 - g * g) / (1 + g * g - 2 * g * c) ** 1.5 + .07       # dust throws light forward: it shines where the sun stands behind it
def dust_static():
    """how much dust lies where: smooth, a little lumpy, two broad soft gaps that planets have swept"""
    r = DR[:, None]; ph = np.arange(DS) * 2 * np.pi / DS; x = np.log(r); a = ph + .55 * x; p = np.stack(np.broadcast_arrays(x * 1.5, np.cos(a) * 1.25, np.sin(a) * 1.25), -1)
    lump = np.exp(.40 * fbm(p, 3, 3, .5) + .07 * fbm(p * 5.3, 4, 9, .6)); d = (r * r + .012) ** -.70 * up(r, .03, .07) * (1 - up(r, 3.2, 12.5)); return d * lump * (1 - .46 * np.exp(-.5 * ((r - 1) / .15) ** 2)) * (1 - .40 * np.exp(-.5 * ((r - 2.75) / .46) ** 2)), ph
def dust(D, ph, t, cam):
    """-> places, light. The sheet is slightly warped: its outer part is tilted against the inner one"""
    r = DR[:, None]; f = ph + tau(t) * .30; c, s = np.cos(f), np.sin(f); h1, h2 = .105 * up(r, .3, 5.), .030 * up(r, .8, 6.); f1, f2 = .6 + .5 * np.log(r), 2.1 - .4 * np.log(r); z = r * (h1 * np.sin(f - f1) + h2 * np.sin(2 * f - f2))
    er, ef = c[None, :, None] * U + s[None, :, None] * V, -s[None, :, None] * U + c[None, :, None] * V; X = SUNP + S * (r[..., None] * er + z[..., None] * N); zr = np.gradient(z, DR, axis=0); zf = (h1 * np.cos(f - f1) + 2 * h2 * np.cos(2 * f - f2)); n = unit(N - zr[..., None] * er - zf[..., None] * ef)
    e = unit(cam - X); l = unit(X - SUNP); return X, D * phase((l * e).sum(-1)) * (r * r + .012) ** -.20 / np.maximum(np.abs((n * e).sum(-1)), .16) * .45

# ---------------------------------------------------------------- planets
NT, NY = 120, 9; _Y = np.linspace(-1, 1, NY)
def trace(q, T, L, col, R, cam, px):
    """the line behind a ball: fine and equally wide all along (a fifth of the ball, never under a pixel), it only gets dimmer towards its end"""
    x = L / max(L[-1], 1e-9); e = unit(cam - q); sd = unit(np.cross(T, e)); w = np.maximum(.22 * R, .75 * px(q)); day = (1 + (unit(SUNP - q) * e).sum(-1)) / 2
    b = (1 - x) ** 1.15 * up(L, .7 * R, 1.3 * R) * float(up(L[-1], 1.5 * R, 7 * R)) * (.45 + .55 * day); return q[:, None] + (w[:, None] * _Y)[..., None] * sd[:, None], (b[:, None] * (1 - _Y ** 2) ** 1.4)[..., None] * np.asarray(col)

# ---------------------------------------------------------------- comets
NA, NB = 130, 110; AGE, PUSH = np.linspace(0, 1, NA) ** 1.5, np.geomspace(.12, 1.7, NB); _lb = np.log(PUSH)
def dust_tail(k, t, cam):
    """dust of a comet, grain by grain: how long ago it left (AGE) and how strongly light pushes it (PUSH). Fine streaks along the paths, soft bands across, soft on all sides"""
    T = float(ctau(k, t)); r0 = float(comet(k, T)[2]); am = 2.1 * np.clip(r0, .24, 2.4) ** 1.12; q, r = tail(k, t, AGE * am, PUSH); n = np.cross(C[k]["x"], C[k]["y"]); gone = np.linalg.norm(q - q[:1, :1], axis=-1); q = SUNP + S * (q + ((_lb + .45) * (C[k]["w"](t) if "w" in C[k] else .20) * gone)[..., None] * n); du, dv = np.gradient(q, axis=0), np.gradient(q, axis=1); c = np.cross(du, dv); e = unit(cam - q); full = np.linalg.norm(c, axis=-1); area = np.sqrt((c * e).sum(-1) ** 2 + (.22 * full) ** 2)
    mass = (np.gradient(AGE * am)[:, None] * np.gradient(_lb)[None]) * np.exp(-.5 * ((_lb + .45) / .60) ** 2)[None] * np.sin(np.pi * np.arange(NB) / (NB - 1))[None] ** .8 * (1 - AGE)[:, None] ** 1.5 * up(AGE, 0, .012)[:, None]
    streak = np.exp(.85 * n2(_lb * 6 + 5 * k, AGE[:, None] * 1.3, 40 + k) + .45 * n2(_lb * 14, AGE[:, None] * 2.1, 50 + k) + .30 * n2((T - AGE * am)[:, None] * 6, _lb * .7, 60 + k)); b = mass * streak * np.minimum(r, 3.) ** -1.3 / np.maximum(area, mass * .01 + 1e-9); return q, b ** .62 * 5. * np.sin(np.pi * np.arange(NB) / (NB - 1))[None] ** 1.3, r0
NG, NW = 220, 61; GAS, _W = np.linspace(0, 1, NG), np.linspace(-1, 1, NW)
def gas_tail(k, t, cam, px):
    """gas: weak, blue, away from the sun, but bent and frayed by gusts: seven rays that cross, and knots that drift outwards"""
    T = float(ctau(k, t)); P0, v0, r0 = comet(k, T); r0 = float(r0); am = .046 * np.clip(r0, .24, 2.4) ** .95; g, _ = tail(k, t, GAS * am, np.array([900.]), 24); g = SUNP + S * g[:, 0]; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(g, axis=0), axis=1))]; x = l / l[-1]
    d = unit(np.gradient(g, axis=0)); sd = unit(np.cross(d, cam - g)); lag = -np.sign((v0 * sd[0]).sum()); off = l * (lag * .09 * x ** 1.1 + .020 * np.sin(5.5 * x - 2.1 * t + k) + .010 * np.sin(13 * x - 3.7 * t + 2 * k)); c = g + off[:, None] * sd; w = np.maximum(.010 + .105 * l ** .9, 2.2 * px(g)); I = .16 * np.exp(-.5 * (_W / .36) ** 2)[None] * np.ones((NG, 1)); rng = np.random.default_rng(70 + k)
    for j in range(7):
        m, sg, a = rng.uniform(-.62, .62), rng.uniform(.030, .085), rng.uniform(.4, 1.3); y = m * (.2 + .8 * x ** .6) + .16 * x * np.sin(6 * x * rng.uniform(.6, 1.4) - 1.3 * t + 2.4 * j); kn = np.exp(1.7 * n2(x * 7.5 - .9 * t, 3.1 * j, 80 + k) + 1.1 * n2(x * 19 - 1.5 * t, 5.7 * j, 90 + k) - .35); I += a * (kn * x ** .1)[:, None] * np.exp(-.5 * ((_W - y[:, None]) / (sg * (1 + .8 * x))[:, None]) ** 2)
    return c[:, None] + (w[:, None] * _W)[..., None] * sd[:, None], I * ((1 - x) ** 1.6 * up(x, 0, .06) * (.02 / (w + .02)) ** .8)[:, None] * (1 - _W ** 2) ** 1.2, r0
HR, HS = np.r_[0, np.geomspace(.01, 1, 40)], 60

if __name__ == "__main__":
    import time
    t = 37.; c, A = camera(t); q0 = time.time()
    M = corona_static(); print("corona", M.shape, round(time.time() - q0, 2), "s", float(corona(M, t).max())); q0 = time.time()
    D, ph = dust_static(); X, b = dust(D, ph, t, c); print("dust", X.shape, round(time.time() - q0, 2), "s", [round(float(np.median(b[np.argmin(abs(DR - r))])), 3) for r in (.1, .2, .5, 1, 2, 4, 8)])
    for k in range(len(C)):
        q0 = time.time(); q, b, r0 = dust_tail(k, t, c); g, i, _ = gas_tail(k, t, c, lambda X: np.full(len(X), .003)); print("comet", k, "r", round(r0, 2), round(time.time() - q0, 2), "s dust", np.round(np.percentile(b, (50, 90, 99, 100)), 3), "gas", np.round(np.percentile(i, (50, 99)), 3), np.isfinite(q).all(), np.isfinite(b).all(), np.isfinite(g).all())
