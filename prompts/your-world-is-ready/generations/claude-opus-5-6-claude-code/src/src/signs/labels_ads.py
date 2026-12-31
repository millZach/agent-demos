"""Flat pictures that lie on the things of the eight advertisements: stamp of the snail, evening sky of the paint. ./W -m 2 -t 2 -p src/signs/labels_ads.py [name ...]   Surface colours (sRGB)."""
import sys

import numpy as np

from signs.art_small import ABR, BAR
from signs.kit import Art, fbm, lin, save, ss


def stamp():
    """a hare in full run"""
    a = Art("stamp", "#f3ead6", px=(1000, 1200), clear=False)
    X, Y = a.xy
    k = a.W / a.H
    m = .085
    inn = np.clip((np.minimum(np.minimum(X - m, k - m - X), np.minimum(Y - m, 1 - m - Y))) * a.H / 2, 0, 1)
    a.over("#c4161c", inn)
    a.over("#a80f18", inn * ss(Y, .55, .95) * .7)

    def ell(cx, cy, rx, ry, rot=0.0):
        q = np.radians(rot)
        u, v = (X - cx) * np.cos(q) - (Y - cy) * np.sin(q), (X - cx) * np.sin(q) + (Y - cy) * np.cos(q)
        return np.clip((1 - np.hypot(u / rx, v / ry)) * min(rx, ry) * a.H / 1.5, 0, 1)

    def limb(x0, y0, x1, y1, r0, r1):
        dx, dy = x1 - x0, y1 - y0
        t = np.clip(((X - x0) * dx + (Y - y0) * dy) / (dx * dx + dy * dy), 0, 1)
        return np.clip((r0 + (r1 - r0) * t - np.hypot(X - x0 - t * dx, Y - y0 - t * dy)) * a.H / 1.5, 0, 1)
    h = np.zeros_like(X)
    for p in (ell(.40, .50, .155, .068, 12), ell(.275, .515, .088, .080), ell(.560, .435, .060, .046, 22), limb(.47, .47, .55, .44, .050, .036), limb(.535, .41, .430, .315, .015, .008), limb(.515, .42, .395, .345, .015, .008),
              limb(.25, .55, .165, .625, .040, .016), limb(.165, .625, .085, .640, .016, .009), limb(.29, .56, .215, .66, .036, .014), limb(.215, .66, .135, .690, .014, .008),
              limb(.50, .52, .625, .575, .026, .012), limb(.625, .575, .715, .560, .012, .007), limb(.48, .53, .590, .620, .024, .011), limb(.590, .620, .680, .625, .011, .007), ell(.188, .470, .026, .024)):
        h = np.maximum(h, p)
    a.over("#fff4dd", h)
    for y, x0, x1 in ((.44, .10, .165), (.50, .095, .15), (.56, .10, .135)):
        a.over("#fff4dd", limb(x0 + .01, y, x1, y, .0045, .0045))
    a.text("9", ABR, .115, .845, .215, "#fff4dd", align="r")
    a.text("SNAIL MAIL", BAR, .062, .5, .875, "#fff4dd", track=.10, fit=.72)
    # postmark: two rings and waves, badly inked
    d = np.hypot(X - .70, Y - .26)
    ink = np.maximum(np.clip((.0055 - np.abs(d - .185)) * a.H / 1.5, 0, 1), np.clip((.004 - np.abs(d - .130)) * a.H / 1.5, 0, 1))
    for i in range(5):
        y = .16 + .05 * i + .012 * np.sin(X * 34)
        ink = np.maximum(ink, np.clip((.005 - np.abs(Y - y)) * a.H / 1.5, 0, 1) * (X < .515))
    ink = ink * ss(fbm(a.H, a.W, 60, 5, .65, 3), .25, .5)
    a.over("#1b1a22", ink * .82)
    al = np.ones((a.H, a.W), np.float32)                                      # torn holes along the edges
    p = 1 / 17
    for i in range(18):
        for hx, hy in ((0, i * p), (k, i * p), (min(i, 14) * k / 14, 0), (min(i, 14) * k / 14, 1)):
            al = np.minimum(al, np.clip((np.hypot(X - hx, Y - hy) - p * .29) * a.H / 1.5, 0, 1))
    save("label_stamp", a.a, al, gain=0)


def dusk():
    """evening sky, top = night: blue, violet, rose, orange; thin clouds lit from below"""
    H, W = 1800, 1800
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    v = y / H + .05 * (fbm(H, W, 700, 3, .5, 2, (1, 2)) - .5)
    st = [(0, "#101a4a"), (.16, "#1f2a72"), (.34, "#4c3a93"), (.50, "#8e4a9c"), (.64, "#cf5f86"), (.77, "#f28a62"), (.89, "#ffb95c"), (1, "#ffdf95")]
    c = np.stack([lin(q) for _, q in st])
    a = np.stack([np.interp(v, [p for p, _ in st], c[:, i]) for i in range(3)], -1)
    n = fbm(H, W, 420, 7, .58, 7, (.30, 1.6))
    m = ss(n, .50, .78) * ss(v, .22, .55) * (1 - ss(v, .90, 1.0))
    n2 = fbm(H, W, 420, 7, .58, 7, (.30, 1.6))
    lit = ss(np.roll(n2, -26, 0) - n2, -.02, .06)                              # their lower edges catch the light
    cl = lin("#5b3a7c") * (1 - lit[..., None]) + lin("#ff9a6a") * lit[..., None]
    a = a * (1 - .72 * m[..., None]) + cl * .72 * m[..., None]
    r = np.random.default_rng(5)
    for i in range(150):                                                      # stars, few
        sx, sy, b = r.uniform(0, W), r.uniform(0, H * .36) , r.uniform(.15, 1) ** 2
        q = r.uniform(1.1, 2.6)
        x0, y0 = int(sx), int(sy)
        s_ = slice(max(0, y0 - 9), y0 + 10), slice(max(0, x0 - 9), x0 + 10)
        a[s_] += (np.exp(-((x[s_] - sx) ** 2 + (y[s_] - sy) ** 2) / q ** 2) * b)[..., None] * np.array([1, .97, .9]) * .9
    save("label_dusk", np.clip(a, 0, 1).astype(np.float32), gain=0)


if __name__ == "__main__":
    for n in sys.argv[1:] or ("stamp", "dusk"):
        globals()[n]()
