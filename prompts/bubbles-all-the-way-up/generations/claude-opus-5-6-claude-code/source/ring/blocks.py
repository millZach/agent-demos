"""Where every block of ice lies, how large it is and how it is turned.   py/bin/python ring/blocks.py      needs out/ring/profile.npy, noise.npy (ring/maps.py) -> out/ring/blocks.npz
They are strewn as densely as the picture of the plain says (same grooves, same clumps), so that the plain can take over from them unseen."""
import os, sys, time, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from ringnum import *
from ringnum import _s
t0 = time.time(); rng = np.random.default_rng(11); O = f"{ROOT}/out/ring"; pr, pt = np.load(f"{O}/profile.npy"); noise = np.load(f"{O}/noise.npy").astype(np.float32)
def look(u, v):
    X, Y = (u % 1) * TILE - .5, (1 - v % 1) * TILE - .5; i, j = np.floor(X).astype(int), np.floor(Y).astype(int); a, b = (X - i).astype(np.float32), (Y - j).astype(np.float32); at = lambda di, dj: noise[(j + dj) % TILE, (i + di) % TILE]
    return (at(0, 0) * (1 - a) + at(1, 0) * a) * (1 - b) + (at(0, 1) * (1 - a) + at(1, 1) * a) * b
def shades(P, first=2):
    """how bright the plain is there: light and dark grooves, light clumps (the same sum as in the shader of the plain)"""
    from PIL import Image; q = np.asarray(Image.open(f"{O}/profile.png"))[-1].astype(np.float32) / 255; dr, s = polar(P[:, 0], P[:, 1]); r = R0 + dr - wave(dr, s); u = np.linspace(RIN, ROUT, len(q)); L = 0.
    for (l, a, k), (o, v) in list(zip(OCT, SHIFT))[first:]: L = L + k * look(dr / (WAVES * l) + o, s / (WAVES * a * l) + v) - k * k / 2
    return np.exp(.45 * L + 1.5 * (np.interp(r, u, q[:, 1]) - .5) + 1.7 * (np.interp(r, u, q[:, 2]) - .5)).astype(np.float32)
if "shade" in sys.argv: b = dict(np.load(f"{O}/blocks.npz")); b["shade"] = shades(b["P"]); np.savez(f"{O}/blocks.npz", **b); print("shades", np.percentile(b["shade"], [1, 10, 50, 90, 99]).round(2)); sys.exit()          # only that, into the blocks that are there
def depth(x, y, first=2):
    """optical depth of the ring there; first = finest wave that still counts (the blocks themselves are the finest)"""
    dr, s = polar(x, y); t = np.interp(R0 + dr - wave(dr, s), pr, pt); L = np.zeros_like(t)
    for (l, a, k), (o, q) in list(zip(OCT, SHIFT))[first:]: L += k * look(dr / (WAVES * l) + o, s / (WAVES * a * l) + q) - k * k / 2
    return t * np.exp(L)
area = np.pi / 4 * 2 * np.log(DMAX / DMIN) / (DMIN ** -2 - DMAX ** -2)                                  # mean shadow of one block when n(d) ~ d^-3
top = 1.8; n = int(top * (1 - FINE) * np.pi * RHO[1] ** 2 / area); rho = RHO[1] * np.sqrt(rng.random(n)); f = 2 * np.pi * rng.random(n); x, y = rho * np.cos(f), rho * np.sin(f)
yf = (x * ER[1] + y * ET[1]) / rho; dr, s_ = polar(x, y); a = swept(dr, s_); b = _s(-yf, -.10, .35) * (.15 + .85 * _s(rho, 120 * M, 900 * M)) * (1 - _s(rho, 1300 * M, 3200 * M))          # a: the thin plain. b: strays on our side of the ship, they come in from behind the lens
keep = rng.random(n) < depth(x, y) / top * (1 - _s(rho, *RHO)) * np.maximum(a, b); x, y, rho, a, b = (v[keep] for v in (x, y, rho, a, b)); n = len(x); d = (DMIN ** -2 - rng.random(n) * (DMIN ** -2 - DMAX ** -2)) ** -.5; z = rng.standard_normal(n) * np.where(rng.random(n) * np.maximum(a, b) < a, FLAT, STIRRED); P = np.stack([x, y, z], 1)
# ---------------------------------------------------------------- the large ones that come close past the lens: (time at which it enters, where at the edge of the picture in degrees, how far off in its own diameters, diameter in metres)
HERO = [(30.16, 205, 2.6, 26), (30.24, 20, 3.0, 22), (30.33, 118, 3.2, 19), (30.42, 318, 2.7, 34), (30.52, 172, 3.4, 27), (30.60, 62, 3.6, 30), (30.68, 248, 2.9, 44), (30.80, 350, 3.6, 36), (30.90, 135, 4.2, 40), (31.02, 215, 3.8, 52), (31.16, 292, 4.4, 58), (31.3, 190, 5.2, 60)]
hp, hd = [], []
for t, a, k, dm in HERO:
    c = cam_at(t); ax = -c / np.linalg.norm(c); rt = np.cross(ax, (0, 0, 1.)); rt /= np.linalg.norm(rt); up = np.cross(rt, ax); a = np.radians(a); off = k * dm * M; e = rt * np.cos(a) + up * np.sin(a); hp.append(to_local(c + ax * off * (1.75 if abs(np.cos(a)) > .7 else 2.5) + e * off)); hd.append(dm * M)
hp, hd = np.array(hp), np.array(hd); k = rng.integers(0, len(hp), 1500); v = rng.standard_normal((1500, 3)); v /= np.linalg.norm(v, axis=1)[:, None]; gp = hp[k] + v * (hd[k] * (.55 + rng.gamma(1.6, .55, 1500)))[:, None]; gd = (.5 + rng.pareto(2.2, 1500)).clip(0, 7) * M * .8          # crumbs round the large ones
P = np.concatenate([hp, P, gp]); d = np.concatenate([hd, d, gd]); hero = np.arange(len(P)) < len(hp)
# ---------------------------------------------------------------- nothing may stand in the way of the lens
Pf = to_film(P); near = np.full(len(P), 9e9); D = [np.linalg.norm(cam_at(t)) for t in np.arange(29.6, 33.4, .01)]; off = np.hypot(Pf[:, 0], Pf[:, 2]); q = np.flatnonzero((Pf[:, 1] < 0) & (off < .30 * -Pf[:, 1] + 60 * M))
for t in np.arange(29.6, 33.4, .004): c = cam_at(t); near[q] = np.minimum(near[q], np.linalg.norm(Pf[q] - c, axis=1) - d[q] * .62 - .045 * np.linalg.norm(c))
c = cam_at(30.0); v = Pf - c; dep = v[:, 1]; seen = (Pf[:, 1] < d * .6) & (dep > 0) & (np.abs(v[:, 0]) < .56 * dep + d) & (np.abs(v[:, 2]) < .56 * dep + d)          # at 30.0 s nothing stands between lens and ship: whatever comes, comes in from the edges
ok = (near > 0) | hero; ok &= (np.linalg.norm(P, axis=1) > 90 * M) & ~seen; print("between lens and ship at 30.0 s:", seen.sum(), "large ones among them:", (seen & hero).sum()); print("in the way:", (~ok).sum()); P, d, hero = P[ok], d[ok], hero[ok]; n = len(P)
u = rng.random((n, 3)); q = np.stack([np.sqrt(1 - u[:, 0]) * np.sin(2 * np.pi * u[:, 1]), np.sqrt(1 - u[:, 0]) * np.cos(2 * np.pi * u[:, 1]), np.sqrt(u[:, 0]) * np.sin(2 * np.pi * u[:, 2]), np.sqrt(u[:, 0]) * np.cos(2 * np.pi * u[:, 2])], 1)
np.savez(f"{O}/blocks.npz", P=P.astype(np.float32), d=d.astype(np.float32), q=q.astype(np.float32), tone=rng.random(n).astype(np.float32), shape=rng.integers(0, 12, n).astype(np.int16), hero=hero, shade=shades(P)); r = np.linalg.norm(P, axis=1)
print(f"{n} blocks, {hero.sum()} large ones, within 300 m {(r < 300 * M).sum()}, 1 km {(r < 1e3 * M).sum()}, 3 km {(r < 3e3 * M).sum()}, 10 km {(r < 1e4 * M).sum()}, {time.time() - t0:.1f} s")
