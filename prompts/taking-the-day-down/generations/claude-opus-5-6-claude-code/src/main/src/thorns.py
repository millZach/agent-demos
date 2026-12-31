"""The horn of rock that stands on the highest tower of the ridge (the code allows several). This is what the silk gets caught on: it goes through the cloth just inside its hem, and the stitched band of the hem is drawn tight around it.
A horn leans back against the pull and bends a little more towards its tip, that is why the cloth stays on it. Everything here is counted from the top of the tower it stands on.
python thorns.py      writes data/thorns.npz (points, triangles, which horn)"""
import numpy as np
from layout import *

# tower (its x in TEETH) -> middle of its top (x, y, z), how far the horn rises above it, how far its tip leans (x, y), thickness, how high the hem hangs, metres of cloth between the hem and the middle of the hole
import os
HORNS = {-62: ((-60.5, 581.0, 209.), 76., (-10., -23.), 1.72, float(os.environ.get('HANG', 47.)), 16.5)}          # it hangs just under the tip: when it slid down to the foot of the horn at once, 44 m of tent went slack. One alone: four of them in a row had held the hem like a curtain on its hooks, nothing looked snagged
WAY = np.array([.150, .989])                      # the way the silk is pulled
FOOT = -26.                                       # so deep it is rooted in its tower
# share of its height -> thickness in metres (half) of a horn of thickness 1: broad at the root, a waist where the hem hangs, a small swelling above it, then a point
SHAPE = np.array([(-.60, 10.4), (-.30, 8.9), (0., 6.6), (.14, 5.15), (.24, 4.45), (.31, 4.25), (.42, 4.35), (.55, 3.75), (.70, 2.85), (.84, 1.95), (.94, 1.15), (1., .40)])
NH = 48


def table():
    """For the card: per horn NH heights with (x, y, half thickness) and where its first height and its step are."""
    A = np.zeros((len(HORNS), NH, 3), np.float32); B = np.zeros((len(HORNS), 4), np.float32)
    for m, ((x, y, z), H, lean, fat, hang, keep) in enumerate(HORNS.values()): h = np.linspace(FOOT, H, NH); c = axis(m, h); A[m] = np.c_[c[:, :2], thick(m, h)]; B[m] = z + FOOT, (H - FOOT) / (NH - 1), z + H, 0
    return A, B


def horn(m): return list(HORNS.values())[m]
def thick(m, h): return np.interp(np.asarray(h) / horn(m)[1], SHAPE[:, 0], SHAPE[:, 1]) * horn(m)[3]


def axis(m, h):
    """The middle of the horn h metres above the top of its tower."""
    (x, y, z), H, lean, *_ = horn(m); h = np.asarray(h, float); t = np.clip((h - FOOT) / (H - FOOT), 0, 1.2); s = .30 * t + .70 * t**2.6; return np.stack([x + lean[0] * s, y + lean[1] * s, z + h], -1)


def tip(m): return axis(m, horn(m)[1])


def raise_(z, pad):
    """The map of the ridge with the horns on it, for laying the cloth down."""
    x0, y0, d, nx, ny = grid('hero'); z = z.copy()
    for m in range(len(HORNS)):
        H = horn(m)[1]; c = axis(m, H / 2); i, j = int((c[0] - x0) / d), int((c[1] - y0) / d); r = int(30 / d); a, b = max(0, i - r), max(0, j - r); X, Y = np.meshgrid(x0 + (np.arange(a, i + r) + .5) * d, y0 + (np.arange(b, j + r) + .5) * d); q = z[b:j + r, a:i + r]
        for h in np.linspace(FOOT, H, 160): c = axis(m, h); np.maximum(q, np.where(np.hypot(X - c[0], Y - c[1]) < thick(m, h) + pad, c[2] + pad, -1e9), out=q, casting='unsafe')
    return z


def form(m, seed, nt=260, nz=420):
    """Broken rock: big flat faces where slabs have fallen away, cracked into blocks of three sizes, always inwards, so the cloth around it stays clear."""
    from horn import blocks
    from rocks import rot
    from noise import gnoise
    H = horn(m)[1]; g = np.random.default_rng(seed); a = (np.linspace(-np.pi, np.pi, nt, endpoint=False)[None] * np.ones((nz, 1))).ravel(); h = (np.linspace(FOOT, H, nz)[:, None] * np.ones(nt)).ravel(); c = axis(m, h); R0 = thick(m, h); u0, w0 = np.cos(a), np.sin(a); r = R0.copy()
    for k in range(26):          # flat faces, each with its own lean, running out below
        a1 = g.uniform(-np.pi, np.pi); h1 = g.uniform(-.5, .92) * H; tilt = g.uniform(-.05, .16); reach = float(thick(m, h1)) * g.uniform(.72, .93); q = np.cos(a - a1); long_ = g.uniform(.22, .55) * H; w = np.exp(-((h - h1) / long_)**4); r = np.where(q > .12, r + w * (np.minimum(r, np.maximum(reach - tilt * (h - h1), .25 * R0) / np.maximum(q, .12)) - r), r)
    r = np.maximum(r, .50 * R0); P = lambda r: np.stack([c[:, 0] + r * u0, c[:, 1] + r * w0, c[:, 2]], 1); p = P(r); n = lambda w, k: gnoise((p[:, 0] / w + 3.1 * k + p[:, 2] / w * .6).astype(np.float32), (p[:, 1] / w - p[:, 2] / w * .8).astype(np.float32), 640 + k + 7 * m)
    w = (p + 7.3 * seed + np.stack([n(7., 1), n(7., 2), n(7., 3)], 1) * 1.1) @ (rot('x', 15) @ rot('y', -11) @ rot('z', 34)).T; cut = np.zeros(len(p))
    for cell, tall, deep, crack, wide, s in ((8.2, 2.1, 1.9, .9, .34, 11), (3.5, 1.9, .95, .42, .18, 23), (1.45, 1.5, .30, .14, .09, 37)): e, q = blocks(w, cell, tall, s); cut += deep * q**1.2 + crack * np.exp(-e / wide) * np.clip(.55 + 1.1 * n(4.4, 7), 0, 1)
    r = np.maximum(r - cut * np.clip(R0 / 5., .16, 1.) - .10 * np.abs(n(.8, 4)) - .05 * np.abs(n(.33, 5)), .30 * R0); V = P(r); i = (np.arange(nz - 1)[:, None] * nt + np.arange(nt)[None]).ravel(); j = (np.arange(nz - 1)[:, None] * nt + (np.arange(nt)[None] + 1) % nt).ravel(); return V.astype(np.float32), np.vstack([np.stack([i, j, j + nt], 1), np.stack([i, j + nt, i + nt], 1)]).astype(np.int32)


def build():
    V, F, W, k = [], [], [], 0
    for m in range(len(HORNS)): v, f = form(m, 5 + m); V.append(v); F.append(f + k); W.append(np.full(len(v), m)); k += len(v)
    np.savez(f'{DATA}/thorns.npz', V=np.vstack(V), F=np.vstack(F), which=np.concatenate(W).astype(np.int8)); print(f'{len(HORNS)} horns, {k/1e3:.0f} k points, tips at', [tuple(tip(m).round(0)) for m in range(len(HORNS))], flush=True)


if __name__ == '__main__': build()
