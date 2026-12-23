"""Stones: a dozen broken shapes, and where they lie.
  python land/stones.py shapes          tex/stones.npz (12 shapes at three levels of detail)
  python land/stones.py place           tex/stone_drop.npz (rings, river bars, scree, ledge)
  python land/stones.py settle          tex/stone_places.npz: only those that stand on the meshes as they are rendered; after every change of far, near or walls"""
import os; os.environ.setdefault("NUMBA_NUM_THREADS", "10")
import math, sys, time
import numpy as np
from numba import njit
import shape as S, noise as N, mesh as M, world, keep
fbm, fbm3, smooth = N.fbm2, N.fbm3, S.smooth
def ball(n):
    """Cube pushed out to a ball: even points, simple quads."""
    u = np.linspace(-1, 1, n + 1); a, b = np.meshgrid(u, u, indexing="ij"); t = lambda v: np.tan(v * math.pi / 4); a, b = t(a), t(b); o = np.ones_like(a); V, Q, k = [], [], 0; i = np.arange((n + 1) ** 2).reshape(n + 1, n + 1); q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
    for s, f in ((1, lambda: (o, a, b)), (-1, lambda: (-o, b, a)), (1, lambda: (b, o, a)), (-1, lambda: (a, -o, b)), (1, lambda: (a, b, o)), (-1, lambda: (b, a, -o))): v = np.stack([c.ravel() for c in f()], -1); V.append(v / np.linalg.norm(v, axis=1, keepdims=True)); Q.append(q + k); k += len(v)
    return np.concatenate(V), np.concatenate(Q)
def stone(seed, n):
    """A block split along flat breaks, corners knocked off, one side weathered smooth."""
    r = np.random.default_rng(seed); D, Q = ball(n); flat = r.uniform(.42, .85); long = r.uniform(.72, 1.0); m = r.integers(9, 15); nn = r.normal(size=(m, 3)); nn[:3] = np.eye(3) + r.normal(0, .16, (3, 3)); nn[3:6] = -np.eye(3) + r.normal(0, .16, (3, 3)); nn /= np.linalg.norm(nn, axis=1, keepdims=True); d = r.uniform(.78, 1.15, m); d[:3] = r.uniform(.72, .95, 3); d[3:6] = r.uniform(.72, .95, 3); c = D @ nn.T; R = d / np.maximum(c, 1e-3); R[c < .02] = 9
    sharp = r.uniform(16, 34); w = np.exp(-sharp * (R - R.min(1, keepdims=True))); rad = (R * w).sum(1) / w.sum(1) - .6 / sharp; P = D * rad[:, None]; q = P + seed * 13.7; rough = .085 * fbm3(q, .95, 4, 21 + seed, .5) + .045 * fbm3(q, .30, 5, 57 + seed, .6); chip = N.fbm3(q, .5, 3, 91 + seed); rough -= .07 * smooth((chip - .18) / .10); P = P * (1 + rough / np.maximum(rad, .2))[:, None]; P *= np.array([1.0, long, flat]); P /= np.abs(P[:, :2]).max(); return P.astype("f4"), Q.astype("i4")
def shapes():
    o = {}
    for i in range(12):
        for lod, n in enumerate((40, 11, 4)): o[f"v{i}_{lod}"], o[f"f{i}_{lod}"] = stone(100 + i, n)
    np.savez(S.ROOT / "tex" / "stones.npz", **o); print("shapes done")
def floor_stones(r, lo, hi, dens, rmin, rmax, edge_keep, az=(-64, 64), seed=0):
    """Stones on the floor between two sizes. dens: stones per square metre where the ground is stoniest."""
    a0, a1 = map(math.radians, az); area = (rmax ** 2 - rmin ** 2) * (a1 - a0) / 2; n = int(area * dens); a = r.uniform(a0, a1, n); d = np.sqrt(r.uniform(rmin ** 2, rmax ** 2, n)); x, y = np.sin(a) * d, np.cos(a) * d; z, dd = S.height(x, y, True); rb, edge = M.rubble(x, y, dd); w = np.where(dd["river"] < dd["riverw"] + 8, rb, rb * smooth((edge_keep - edge) / (.5 * edge_keep)))
    pd = np.hypot(x - 4, y - 35) - S.pool_r(x, y); rim = np.exp(-((pd - .8) / .55) ** 2); w = np.maximum(w, .75 * rim) * (pd > .15); w = np.where(dd["ledge"] > -.4, 0, w) * smooth((3.2 - dd["scree"]) / 1.0); w = w * (1 - .92 * S.trail(x, y)) * (1 - np.clip(3 * S.prints(x, y)[..., 1], 0, .9)); w = np.where((d > 60) & (dd["e"] > 6), w * .35, w); k = r.random(n) < w * (.55 + .9 * np.clip(fbm(x, y, 3.2, 3, 801 + seed) + .5, 0, 1)); x, y, z = x[k], y[k], z[k]; s = (lo ** -1.6 + r.random(len(x)) * (hi ** -1.6 - lo ** -1.6)) ** (-1 / 1.6); return x, y, z, s
@njit(cache=True)
def _top(P, Q, Z, x0, y0, dx):
    """The highest surface over every cell of a map, seen from straight above."""
    H, W = Z.shape
    for q in range(len(Q)):
        for a, b, c in ((0, 1, 2), (0, 2, 3)):
            i, j, k = Q[q, a], Q[q, b], Q[q, c]; ax, ay, bx, by, cx, cy = (P[i, 0] - x0) / dx, (P[i, 1] - y0) / dx, (P[j, 0] - x0) / dx, (P[j, 1] - y0) / dx, (P[k, 0] - x0) / dx, (P[k, 1] - y0) / dx; u0, u1, v0, v1 = max(0, math.ceil(min(ax, bx, cx))), min(W - 1, math.floor(max(ax, bx, cx))), max(0, math.ceil(min(ay, by, cy))), min(H - 1, math.floor(max(ay, by, cy))); d = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
            if abs(d) < 1e-9: continue
            for v in range(v0, v1 + 1):
                for u in range(u0, u1 + 1):
                    w1, w2 = ((u - ax) * (cy - ay) - (cx - ax) * (v - ay)) / d, ((bx - ax) * (v - ay) - (u - ax) * (by - ay)) / d
                    if w1 < -1e-6 or w2 < -1e-6 or w1 + w2 > 1 + 1e-6: continue
                    z = P[i, 2] * (1 - w1 - w2) + P[j, 2] * w1 + P[k, 2] * w2
                    if z > Z[v, u]: Z[v, u] = z
def settle():
    """Sets every stone down on the meshes that are really rendered, seen from straight above, and drops those with nothing under them or on ground steeper than 38 degrees. Writes tex/stone_places.npz from tex/stone_drop.npz."""
    t = time.time(); px = next(p for p in (1, 2, 2.5) if (S.ROOT / "tex" / f"mesh_far_{p:g}.npz").exists()); s = dict(np.load(S.ROOT / "tex" / "stone_drop.npz")); x, y, z = s["co"].T.astype(float); size = 2 * s["scale"].max(1); d = np.hypot(x, y); keep_ = d < 84; quads = lambda r, c: (lambda i: np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4))(np.arange(r * c, dtype="i4").reshape(r, c)); grounds = [np.load(S.ROOT / "tex" / f"mesh_{n}_{px:g}.npz")["co"] for n in ("far", "near")]; w = np.load(S.ROOT / "tex" / f"mesh_walls_{px:g}.npz"); walls = [w[f"co{j}"] for j in range(int(w["n"]))]
    for x0, y0, wide, deep, dx, on in ((-330, 70, 660, 260, .35, (d >= 84) & (d < 300)), (-960, 40, 1920, 930, 1.0, d >= 300)):
        Z = np.full((int(deep / dx), int(wide / dx)), -1e3); [_top(co.reshape(-1, 3).astype(float), quads(*co.shape[:2]), Z, x0, y0, dx) for co in grounds]; G = Z.copy(); [_top(co.reshape(-1, 3).astype(float), quads(*co.shape[:2]), Z, x0, y0, dx) for co in walls if np.hypot(co[..., 0], co[..., 1]).min() < 960]
        i = np.flatnonzero(on); at = lambda M, ox=0., oy=0.: M[np.clip(((y[i] + oy - y0) / dx + .5).astype(int), 0, Z.shape[0] - 1), np.clip(((x[i] + ox - x0) / dx + .5).astype(int), 0, Z.shape[1] - 1)]; r = np.maximum(.42 * size[i], dx); base = z[i] - .12 * size[i]; g = at(Z); around = np.stack([at(Z, r * a, r * b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1), (.7, .7), (-.7, .7), (.7, -.7), (-.7, -.7))]); e = np.maximum(1.2, r); slope = np.hypot(at(Z, e) - at(Z, -e), at(Z, 0., e) - at(Z, 0., -e)) / (2 * e)
        ok = (np.abs(base - g) < np.maximum(.25 * size[i], .9 * dx + .3)) & (slope < .78) & ((around < (g - .45 * size[i] - .25 * dx)[None]).sum(0) < 2) & ((around > (g + size[i] + .5 * dx)[None]).sum(0) < 3); keep_[i] = ok; s["co"][i, 2] = g + .07 * size[i]      # every stone that stays is set down on the surface that is rendered
        print(f"   {len(i)} stones on a map of {dx} m: {int((~ok).sum())} did not stand", flush=True)
    keep.savez(S.ROOT / "tex" / "stone_places.npz", **{k: v[keep_] for k, v in s.items()}); print(f"{int(keep_.sum())} of {len(keep_)} stones stand, {time.time() - t:.0f} s")
def place():
    t = time.time(); r = np.random.default_rng(12); sets = []
    for lo, hi, dens, r0, r1, ek, sd in ((.03, .09, 42, 14, 34, 1.7, 1), (.08, .20, 9, 14, 80, 1.35, 2), (.18, .45, 1.9, 14, 135, 1.0, 3), (.4, .95, .28, 16, 178, .6, 4)): sets.append(floor_stones(r, lo, hi, dens, r0, r1, ek, seed=sd)); print(f"{lo}-{hi} m: {len(sets[-1][0])} stones", flush=True)
    n = 700; a, d = r.uniform(-1.2, 1.2, n), np.sqrt(r.uniform(1.5 ** 2, 15 ** 2, n)); x, y = np.sin(a) * d, np.cos(a) * d; g = fbm(x, y, 2.4, 3, 811); k = (S.ledge(x, y) > .15) & (r.random(n) < smooth((g + .1) / .35)); x, y = x[k], y[k]; s = (.012 ** -1.5 + r.random(len(x)) * (.085 ** -1.5 - .012 ** -1.5)) ** (-1 / 1.5); s[np.hypot(x, y) > 5] *= 1.35; sets.append((x, y, S.height(x, y), s)); print("ledge", len(x))
    n = 5200; a, d = r.uniform(-.2, 1.2, n), np.sqrt(r.uniform(13 ** 2, 62 ** 2, n)); x, y = np.sin(a) * d, np.cos(a) * d; q = S.ledge(x, y); k = (q > .3) & (r.random(n) < .55 * np.exp(-q / 3.5) + .5 * smooth((fbm(x, y, 5., 4, 812) - .02) / .25)); x, y = x[k], y[k]; sets.append((x, y, S.height(x, y), (.05 ** -1.7 + r.random(len(x)) * (.50 ** -1.7 - .05 ** -1.7)) ** (-1 / 1.7))); print("far ledge", len(x))
    for n, r0, r1, lo, hi, q in ((700000, 88, 300, .28, 3.0, 2.3), (600000, 240, 950, .85, 6.5, 2.2)):                          # fallen blocks at the foot of the cliffs
        a, d = r.uniform(-1.12, 1.12, n), np.sqrt(r.uniform(r0 ** 2, r1 ** 2, n)); x, y = np.sin(a) * d, np.cos(a) * d; z, dd = S.height(x, y, True); w = smooth((dd["scree"] - .15) / .8) * (.25 + .75 * smooth((3.5 - dd["scree"]) / 3)) * (dd["river"] > 12); k = r.random(n) < w * np.clip(.42 + 1.5 * fbm(x, y, 22., 4, 821), .06, 1); x, y, z = x[k], y[k], z[k]; s = (lo ** -q + r.random(len(x)) * (hi ** -q - lo ** -q)) ** (-1 / q); sets.append((x, y, z, s)); print("scree", len(x))
    x, y, z, s = (np.concatenate([q[i] for q in sets]) for i in range(4)); n = len(x); d = np.hypot(x, y); px = s * 960 / np.maximum(d, 2); lod = np.where(px > 26, 0, np.where(px > 7, 1, 2)); tip = np.where(r.random(n) < .16, r.uniform(.6, 1.5, n), r.normal(0, .16, n)); rot = np.stack([tip, r.normal(0, .14, n), r.uniform(0, 6.283, n)], -1); sc = s[:, None] * .5 * np.stack([np.ones(n), r.uniform(.75, 1.1, n), r.uniform(.7, 1.1, n)], -1)
    pale = r.random(n) < np.where(d > 90, .62, .22); keep.savez(S.ROOT / "tex" / "stone_drop.npz", co=np.stack([x, y, z + s * r.uniform(-.02, .16, n)], -1).astype("f4"), rot=rot.astype("f4"), scale=sc.astype("f4"), kind=r.integers(0, 12, n).astype("i4"), lod=lod.astype("i4"), pale=pale); print(n, "stones, near/middle/far", [(lod == i).sum() for i in range(3)], f"{time.time() - t:.0f} s")
if __name__ == "__main__":
    for w in sys.argv[1:] or ["shapes", "place", "settle"]: globals()[w]()
