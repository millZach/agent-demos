"""The air over the land: steam rising where the sun has just reached wet ground, spray at the falls, and the bank of mist that still lies in the shade under the great wall. System Python.
  python finish/air.py ground     reads the land once into tex/air.npz (again after every change of the land)
air.slices(D, far, eye, time)     light added and let through, from the eye to each of a row of distances (used by src/airlight.py, which puts the air into the render)
air.add(rgb, position, eye, time, dirs=...)     the same air laid over a finished picture, for quick looks
Everything here is a plain function of place and time: no chance, nothing tied to pixels, so nothing can flicker. Each place is shown as late as its light arrives."""
import os; os.environ.setdefault("NUMBA_NUM_THREADS", "10")
import math, pathlib, sys, time as clock
import numpy as np
from numba import njit, prange
R = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R / "src"), str(R / "land")]
import world, noise as N
X0, Y0, DX, NX, NY = -1800.0, 100.0, 6.0, 600, 390
TOP = 84.0                                                    # height of the top of the bank of mist, metres above our ledge
WIND = (.55, -1.7)                                            # metres a second near the ground: from the mountains into our face
def ground():
    import shape as S
    from scipy.ndimage import gaussian_filter
    t = clock.time(); y, x = np.meshgrid(Y0 + np.arange(NY) * DX, X0 + np.arange(NX) * DX, indexing="ij"); z, d = S.height(x, y, True); q = np.stack([x, y, z + 2], -1).reshape(-1, 3); th = world.seen_sun(q).reshape(z.shape); s = world.to_sun(np.maximum(th, .02)); h = np.hypot(s[..., 0], s[..., 1]); tan = np.tan(np.radians(np.maximum(th, 0))); lit = z.copy() - 5; hor = np.zeros(z.shape)
    from scipy.ndimage import map_coordinates
    W = 8.0; X1, Y1 = -3200.0, -2700.0; by, bx = np.meshgrid(Y1 + np.arange(650) * W, X1 + np.arange(780) * W, indexing="ij"); big = np.maximum(S.height(bx.ravel(), by.ravel(), loose=False).reshape(bx.shape), S.rim(bx, by))      # the land once, wide enough for every line towards the sun
    for r in np.concatenate([np.geomspace(8, 700, 60), np.linspace(720, 2700, 90)]):                      # how high you must be, at each place, to see the sun over what stands in its way
        a, b = x + s[..., 0] / h * r, y + s[..., 1] / h * r; e = map_coordinates(big, [(b - Y1) / W, (a - X1) / W], order=1, mode="nearest"); lit = np.maximum(lit, e - r * tan); hor = np.maximum(hor, np.degrees(np.arctan((e - z - 1.5) / r)))
    ag = S.ago(x, y); up = np.where(th > 0, th - hor, -9); gy, gx = np.gradient(gaussian_filter(z, 1.0), DX); flat = np.clip(1.25 - 2.2 * np.hypot(gx, gy), 0, 1); wet = S.smooth(np.clip((d["river"] - 60) / -50, 0, 1)); band = S.smooth(np.clip((ag - 215) / 170, 0, 1)) * (1 - S.smooth(np.clip((ag - 590) / 190, 0, 1)))
    src = band * flat * S.smooth(np.clip(up / 1.2, 0, 1)) * (.35 + .65 * np.exp(-np.maximum(up - 5, 0) / 7)) * (1 + .8 * wet); F = np.load(R / "tex" / "falls.npz"); f = [[*(F[f"at{i}"] + F[f"along{i}"] * 4.5), F[f"foot{i}"][0], F[f"foot{i}"][1] - F[f"foot{i}"][0]] for i in range(int(F["falls"]))]
    from scipy.ndimage import grey_dilation
    np.savez(R / "tex" / "air.npz", zv=gaussian_filter(grey_dilation(z, size=(9, 9)), 1.3).astype("f4"), z=gaussian_filter(z, .8).astype("f4"), sun=th.astype("f4"), lit=np.where(th > 0, lit, 1e4).astype("f4"), up=gaussian_filter(np.maximum(up, -2), 1.2).astype("f4"), src=gaussian_filter(src, .7).astype("f4"), ago=ag.astype("f4"), falls=np.array(f, float).reshape(-1, 4)); print(f"air ground {clock.time() - t:.0f} s, falls {np.round(f, 1).tolist()}")
@njit(inline="always")
def tex(A, x, y):
    i, j = (x - X0) / DX, (y - Y0) / DX; i, j = min(max(i, 0.0), A.shape[1] - 1.001), min(max(j, 0.0), A.shape[0] - 1.001); a, b = int(i), int(j); u, v = i - a, j - b; return (A[b, a] * (1 - u) + A[b, a + 1] * u) * (1 - v) + (A[b + 1, a] * (1 - u) + A[b + 1, a + 1] * u) * v
@njit(inline="always")
def step(a, b, x): t = min(1.0, max(0.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)
VN = 160                                                      # points along each side of the noise blocks, which repeat without a seam
def blocks():
    """Two blocks of noise: soft clouds (-1..1), and billows with creases between them (0..1). One look-up instead of four sums."""
    f = R / "tex" / "air_noise.npz"
    if not f.exists():
        k = np.fft.fftfreq(VN, 1 / VN); K = np.sqrt(k[:, None, None] ** 2 + k[None, :, None] ** 2 + k[None, None, :VN // 2 + 1] ** 2); r = np.random.default_rng(12); band = lambda c: (lambda q: q / q.std())(np.fft.irfftn(np.fft.rfftn(r.normal(0, 1, (VN,) * 3)) * np.exp(-(np.log2(np.maximum(K, .01) / c) / .42) ** 2), (VN,) * 3)); q = [band(5.0 * 2 ** i) for i in range(4)]; w = [1, .55, .30, .165]
        soft = sum(a * b for a, b in zip(w, q)); soft = .27 * soft / soft.std(); q = [band(5.0 * 2 ** i) for i in range(4)]; w = [1, .55, .30, .17]; bill = sum(a * np.minimum(1, .52 * np.abs(b)) for a, b in zip(w, q)) / sum(w); np.savez(f, soft=soft.astype("f4"), bill=bill.astype("f4"))
    z = np.load(f); return z["soft"], z["bill"]
@njit(inline="always", fastmath=True)
def vol(V, x, y, z):
    x, y, z = x * VN / 5, y * VN / 5, z * VN / 5; i, j, k = math.floor(x), math.floor(y), math.floor(z); u, v, w = x - i, y - j, z - k; i, j, k = int(i) % VN, int(j) % VN, int(k) % VN; a, b, c = (i + 1) % VN, (j + 1) % VN, (k + 1) % VN
    return ((V[i, j, k] * (1 - w) + V[i, j, c] * w) * (1 - v) + (V[i, b, k] * (1 - w) + V[i, b, c] * w) * v) * (1 - u) + ((V[a, j, k] * (1 - w) + V[a, j, c] * w) * (1 - v) + (V[a, b, k] * (1 - w) + V[a, b, c] * w) * v) * u
@njit(inline="always", fastmath=True)
def turn(x, y, z, L, s):
    """Tips and shifts the block, so that its repeats never line up with the land."""
    q = 1 / L; return (x * .803 - y * .461 + z * .377) * q + .37 * s, (x * .517 + y * .853 - z * .069) * q + .71 * s, (-x * .296 + y * .243 + z * .924) * q + .19 * s
@njit(fastmath=True)
def thick(x, y, z, t, Z, ZV, UP, SRC, AG, FALL, steam, mist, spray, SO, BI):
    """How much the air holds at one place and moment, per metre. Cold morning air: everything lies flat, with soft torn edges."""
    gz = tex(Z, x, y); h = max(z - gz, 0.0); den = 0.0
    if z - gz < -9: return 0.0
    gv = tex(ZV, x, y); brink = step(3.0, 11.0, gv - gz); thinner = 1.0                  # just in front of a cliff the air above belongs to the ground on top: it spills over and thins out downwards
    hv = z - gv
    if brink > 0 and z > gz + 2: h = h * (1 - brink) + brink * (hv if hv > 0 else -1.5 * hv); thinner = 1 + .9 * brink
    if h < 34 and steam > 0:                                    # over the thawing ground: thin veils that keep to the ground, and here and there a soft plume that climbs out of them
        ux, uy = x - WIND[0] * t, y - WIND[1] * t; a, b, c = turn(ux, uy, 1.7 * z - .5 * t, 31., 1); wob = vol(SO, a, b, c); wob2 = vol(SO, a + 2.3, b + 1.1, c + 3.7); s = tex(SRC, x - .16 * h + 7 * wob, y + .30 * h + 7 * wob2)
        if s > .01:
            a, b, c = turn(ux + 9 * wob, uy + 9 * wob2, 4.0 * z, 74., 2); lie = vol(SO, a, b, c); a, b, c = turn(ux + 3 * wob2, uy + 3 * wob, 1.5 * z - .9 * t, 13., 5); soft = vol(SO, a, b, c)
            deep = 2.6 + 6.5 * step(-.15, .55, lie); veil = step(-.16, .50, lie + .30 * soft) * math.exp(-(h / deep) ** 2)
            a, b, c = turn(ux + 10 * wob, uy + 10 * wob2, .30 * z, 46., 3); spot = vol(SO, a, b, c); plume = step(.20, .62, spot + .30 * soft + .20 * lie) * math.exp(-h / 9.0) * (1 - math.exp(-h / 2.0)) * (.55 + .9 * step(-.35, .45, soft)); den += thinner * steam * s * (.62 * veil + .75 * plume) * step(0.0, 1.5, h + .7)
    ag = tex(AG, x, y)
    if 540 < ag < 1090 and -15 < hv < 24 and mist > 0:            # a thin sheet on the last terrace before the bank, running over its brink
        mx, my = x - .6 * WIND[0] * t, y - .6 * WIND[1] * t; a, b, c = turn(mx, my, 5.0 * z, 130., 10); lie = vol(SO, a, b, c); a, b, c = turn(mx, my, 1.6 * z - .5 * t, 24., 11); torn = vol(SO, a, b, c)
        den += mist * (.45 + 2.9 * brink) * (math.exp(-(hv / 6.5) ** 2) if hv > 0 else math.exp(hv / 4.2)) * step(-.20, .42, lie + .50 * torn) * (1 - step(56, 70, gv)) * step(540, 690, ag) * (1 - step(970, 1090, ag))
    if ag > 800 and z < TOP + 40 and mist > 0:                    # the bank: cold air lies level on the plain at the foot of the great wall, with loose sheets over it; where the sun has reached it, it burns away
        mx, my = x - .5 * WIND[0] * t, y - .5 * WIND[1] * t; a, b, c = turn(mx, my, 0.0, 420., 6); big = vol(SO, a, b, c); a, b, c = turn(mx, my, 1.4 * z - .3 * t, 62., 8); torn = vol(SO, a, b, c); a, b, c = turn(mx + 16 * torn, my + 16 * torn, 6.5 * z, 290., 7); lie = vol(SO, a, b, c)
        sun = tex(UP, x, y); burn = step(-.4, 5.0, sun); front = step(915, 1040, ag + 95 * big - .8 * (z - 60)); up_ = z - TOP - 9 * big - 3 * torn; deck = step(0.0, 1.0, -up_ / 13) * step(-.62, .22, lie + .42 * torn + .16 - .55 * burn)
        sheet = .42 * math.exp(-((up_ - 7) / 3.6) ** 2) + .24 * math.exp(-((up_ - 19) / 3.0) ** 2); den += mist * front * (1 - .6 * step(1500, 2100, ag)) * (1 - .72 * burn) * (deck + sheet * step(.02, .46, lie + .34 * torn - .20 * burn))
    for i in range(len(FALL)):                                   # spray: thrown out at the foot, then carried off by the wind
        fx, fy, fz, H = FALL[i]; dy = y - fy; dx = x - fx; hh = z - fz
        if abs(dx) < 34 and -60 < dy < 14 and -3 < hh < 1.5 * H + 7:
            go = max(0.0, -dy) / 1.9; wd = 5.5 + .42 * H * .5 + .22 * max(0.0, -dy); hz = .26 * H + 1.0 + .10 * max(0.0, -dy); g = math.exp(-((dx - .32 * max(0.0, -dy)) / wd) ** 2) * math.exp(-max(0.0, dy) ** 2 / 10) * math.exp(-max(0.0, hh) / hz) * math.exp(-go / 8.0)
            if g > .01: a, b, c = turn(x - WIND[0] * t, y + 1.9 * t, z - .8 * t, 7.5, 9); den += spray * g * (3.0 / (2.0 + .16 * wd * wd)) * max(0.0, 2.6 * vol(BI, a, b, c) - .35)
    return den
@njit(parallel=True, cache=True, fastmath=True)
def _slices(D, far, eye, Z, ZV, SU, LI, AG, UP, SRC, FALL, SUN, AMB, time, steam, mist, spray, haze, NIGHT, az, SO, BI):
    n, m = len(D), len(far); out = np.zeros((n, m, 4), np.float32); ss, cc = math.sin(az), math.cos(az); ztop = TOP + 24
    for q in prange(n):
        dx, dy, dz = D[q]; tr = 1.0; edge = step(.194, .135, dz) * step(-.080, -.060, dz); r = g = b = 0.0; t = far[0]; out[q, 0, 3] = 1
        for s in range(1, m):
            if tr > .004 and not (dz > .002 and eye[2] + dz * t > ztop + 60):
                k = max(1, int(math.ceil((far[s] - t) / min(12.0, max(3.2, .0095 * t))))); ds = (far[s] - t) / k
                for i in range(k):
                    a = t + (i + .5) * ds; x, y, z = eye[0] + dx * a, eye[1] + dy * a, eye[2] + dz * a; gz = tex(Z, x, y)
                    if z < gz - 9 or z > ztop + 60: continue
                    tl = time - a / 4.0; den = thick(x, y, z, tl, Z, ZV, UP, SRC, AG, FALL, steam, mist, spray, SO, BI) + edge * haze * math.exp(-max(z - gz, 0.0) / 60) * step(0.0, 45.0, ztop + 58 - z)
                    if den < 1e-5: continue
                    th = tex(SU, x, y); f = min(max((th + 6) / .25, 0.0), 167.99); j = int(f); f -= j; see = step(-2.5, 3.5, z - tex(LI, x, y)); od = 0.0
                    if see > .01:                                # how much of the same air the sun has to come through first
                        c = math.cos(math.radians(th)); sx, sy, sz = -ss * c, -cc * c, math.sin(math.radians(max(th, 0.0))); u = 0.0
                        for w in (5.0, 9.0, 18.0, 36.0): od += w * thick(x + sx * (u + .5 * w), y + sy * (u + .5 * w), z + sz * (u + .5 * w), tl, Z, ZV, UP, SRC, AG, FALL, steam, mist, spray, SO, BI); u += w
                    lit = see * (.080 * math.exp(-od) + .045 * math.exp(-.28 * od)); deep = .45 + .55 * math.exp(-max(0.0, 14 - (z - gz)) * den * .5); e = math.exp(-den * ds); w = tr * (1 - e)
                    r += w * (lit * (SUN[j, 0] * (1 - f) + SUN[j + 1, 0] * f) + deep * (.42 * (AMB[j, 0] * (1 - f) + AMB[j + 1, 0] * f) + NIGHT[0])); g += w * (lit * (SUN[j, 1] * (1 - f) + SUN[j + 1, 1] * f) + deep * (.42 * (AMB[j, 1] * (1 - f) + AMB[j + 1, 1] * f) + NIGHT[1])); b += w * (lit * (SUN[j, 2] * (1 - f) + SUN[j + 1, 2] * f) + deep * (.42 * (AMB[j, 2] * (1 - f) + AMB[j + 1, 2] * f) + NIGHT[2])); tr *= e
            t = far[s]; out[q, s, 0] = r; out[q, s, 1] = g; out[q, s, 2] = b; out[q, s, 3] = tr
    return out
_d = {}
def slices(D, far, eye=world.EYE, time=0.0, steam=.085, mist=.020, spray=.16, haze=.00010, night=(.034, .051, .084)):
    """D (n,3) directions, far (m,) rising distances -> (n, m, 6): light added (rgb) and light let through (rgb) from the eye to each distance. The air begins at far[0]."""
    if not _d: a, L = np.load(R / "tex" / "air.npz"), np.load(R / "tex" / "light.npz"); so, bi = blocks(); _d.update({k: a[k] for k in a.files}, S=L["sun"], A=L["amb"], so=so, bi=bi)
    o = _slices(np.asarray(D, float).reshape(-1, 3), np.asarray(far, float), np.asarray(eye, float), _d["z"], _d["zv"], _d["sun"], _d["lit"], _d["ago"], _d["up"], _d["src"], _d["falls"], _d["S"], _d["A"], float(time), steam, mist, spray, haze, np.array(night), world.AZ if hasattr(world, "AZ") else math.radians(world.SUN_AZ), _d["so"], _d["bi"]); z = np.asarray(D, float).reshape(-1, 3)[:, 2]; f = lambda a, b: (lambda q: q * q * (3 - 2 * q))(np.clip((z - a) / (b - a), 0, 1)); k = (f(.194, .160) * f(-.081, -.072)).astype("f4")[:, None, None]; o = o * k; o[..., 3:] += 1 - k; return np.concatenate([o, o[..., 3:], o[..., 3:]], -1)      # nothing at the edges of the table
def add(rgb, pos, eye=world.EYE, time=0.0, dirs=None, **k):
    """rgb (h,w,3) linear, pos (h,w,3) place of every pixel, 0 where sky. dirs (h,w,3) view directions. Goes through the same table the render uses."""
    import airlight as T
    from scipy.ndimage import map_coordinates
    far = T.distances(); t = slices(T.directions(), far, eye, time, **k).reshape(T.NE, T.NA, T.NS, 6)[..., :4]; d = np.linalg.norm(pos - np.asarray(eye), axis=-1); d = np.where(np.abs(pos).sum(-1) < 1e-6, 1e5, d); D = dirs.astype(float); u = np.clip((np.arctan2(D[..., 0], D[..., 1]) - T.A0) / (T.A1 - T.A0), 0, 1) * (T.NA - 1); e = (D[..., 2] - T.E0) / (T.E1 - T.E0) * (T.NE - 1); s = np.clip(np.log(np.maximum(d, 1) / T.D0) / math.log(T.D1 / T.D0), 0, 1) * (T.NS - 1); c = np.stack([np.clip(e, 0, T.NE - 1).ravel(), u.ravel(), s.ravel()]); ok = ((e > 0) & (e < T.NE - 1))[..., None]
    q = np.stack([map_coordinates(t[..., i], c, order=1, mode="nearest") for i in range(4)], -1).reshape(rgb.shape[:2] + (4,)); return np.where(ok, rgb * q[..., 3:] + q[..., :3], rgb)
if __name__ == "__main__":
    if sys.argv[1:] == ["speed"]:
        import airlight as T
        for t in (0.0, 1.0, 2.0): q = clock.time(); o = slices(T.directions(), T.distances(), time=t); print(f"table {clock.time() - q:.1f} s, thickest {1 - o[..., 3].min():.2f}")
    else: ground()
