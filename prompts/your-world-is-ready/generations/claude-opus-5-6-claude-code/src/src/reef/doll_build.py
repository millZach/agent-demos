"""Paints the three dolls. ./W -m 1 -t 2 -p src/reef/doll_build.py -> cache/reef/doll_*.png
Picture: x = round the doll (front in the middle), y = height (0 at the bottom of the doll). Brush strokes, not vector shapes."""
import numpy as np
from PIL import Image

from lib import CACHE, cell, fbm, ss

W, H = 1536, 1024
x = (np.arange(W) + .5) / W * 2 - 1              # -1..1 round the doll
y = 1 - (np.arange(H) + .5) / H
X, Y = np.meshgrid(x, y)
P = np.stack([X * 1.8, Y * 1.5, 0 * X], -1)
wob = np.stack([fbm(P, 5, 1, 3), fbm(P, 5, 2, 3)], -1) * .010
bristle = fbm(P * [3, 22, 1], 3, 5, 4, .6)
bristle_v = fbm(P * [26, 3, 1], 3, 6, 4, .6)


class Paint:
    def __init__(self, base):
        self.c = np.ones((H, W, 3)) * np.array(base)
        g = fbm(P * [30, 1.2, 1], 1.5, 9, 4)
        self.c *= (1 + .10 * g)[..., None]

    def lay(self, mask, col, cover=.96, stroke=None):
        s = bristle if stroke is None else stroke
        m = np.clip(mask * (cover + .10 * s), 0, 1)[..., None]
        self.c = self.c * (1 - m) + np.array(col) * (1 + .16 * s)[..., None] * m

    def blob(self, cx, cy, rx, ry, col, soft=.05, **k):
        d = np.sqrt(((X + wob[..., 0] - cx) / rx)**2 + ((Y + wob[..., 1] - cy) / ry)**2) - 1
        self.lay(ss(soft, -soft, d), col, **k)

    def line(self, pts, w, col, **k):
        pts = np.asarray(pts, float)
        t = np.linspace(0, 1, 160)
        s = np.linspace(0, 1, len(pts))
        px, py = np.interp(t, s, pts[:, 0]), np.interp(t, s, pts[:, 1])
        ker = np.hanning(25); ker /= ker.sum()
        px = np.convolve(np.pad(px, 12, mode="edge"), ker, "valid"); py = np.convolve(np.pad(py, 12, mode="edge"), ker, "valid")
        m = w * 1.6 + .02                                # only the piece of the picture under the brush
        i0, i1 = np.searchsorted(x, [px.min() - m, px.max() + m]); j0, j1 = np.searchsorted(-y, [-(py.max() + m), -(py.min() - m)])
        q = (slice(max(j0, 0), j1), slice(max(i0, 0), i1))
        d = np.full(X[q].shape, 9.0)
        for a, b in zip(px[::2], py[::2]):
            d = np.minimum(d, np.hypot((X[q] + wob[q][..., 0] - a) * 1.6, Y[q] + wob[q][..., 1] - b))
        full = np.zeros(X.shape)
        full[q] = ss(w * 1.15, w * .8, d)
        self.lay(full, col, **k)

    def band(self, y0, y1, col, **k):
        yy = Y + wob[..., 1] * .8
        self.lay(ss(y0 - .004, y0 + .004, yy) * ss(y1 + .004, y1 - .004, yy), col, **k)

    def save(self, name):
        c = np.clip(self.c, 0.002, .9)
        s = np.where(c < .0031308, c * 12.92, 1.055 * c**(1 / 2.4) - .055)
        Image.fromarray((np.clip(s, 0, 1) * 255 + .5).astype(np.uint8)).save(f"{CACHE}/doll_{name}.png")


def eyes(p, y0, dx, r, col=(.02, .015, .012)):
    for s in (-1, 1):
        p.blob(s * dx, y0, r, r * 1.35, col)
        p.blob(s * dx - r * .25, y0 + r * .5, r * .25, r * .35, (.75, .72, .65))


wood = (.46, .30, .155)
# the person: grey hood, dark curls, glasses, a pencil
p = Paint(wood)
p.band(0, .60, (.23, .235, .245))
p.band(0, .045, (.06, .075, .13))
p.band(.60, 1, (.030, .018, .012), stroke=bristle_v)
p.blob(0, .765, .32, .115, (.62, .40, .27))
for i, a in enumerate(np.linspace(-.40, .40, 9)):
    p.blob(a, .865 + .018 * np.cos(a * 7) - .22 * a * a * .5, .062, .035, (.040, .022, .014), stroke=bristle_v)
eyes(p, .775, .125, .024)
for s in (-1, 1):
    a = np.linspace(0, 2 * np.pi, 30)
    p.line(np.stack([s * .125 + .085 * np.cos(a), .775 + .046 * np.sin(a)], 1), .0055, (.035, .02, .015))
p.line([(-.04, .782), (.04, .782)], .005, (.035, .02, .015))
p.line([(-.045, .700), (0, .697), (.045, .700)], .005, (.36, .10, .08))
p.line([(-.30, .955), (.34, .905)], .010, (.70, .42, .05)); p.line([(.34, .905), (.40, .900)], .009, (.65, .46, .30))
p.line([(-.10, .60), (-.085, .42)], .006, (.62, .60, .56)); p.line([(.10, .60), (.095, .44)], .006, (.62, .60, .56))
p.line([(-.34, .20), (-.26, .31), (0, .335), (.26, .31), (.34, .20)], .006, (.13, .13, .14))
p.save("person")
# the moth: cream fur collar, rust wings folded, feathered feelers, black eyes
p = Paint(wood)
p.band(0, .62, (.30, .105, .040))
p.blob(0, .22, .30, .40, (.52, .37, .22))
for k in range(7):
    p.line([(-.26, .08 + k * .062), (0, .068 + k * .062), (.26, .08 + k * .062)], .006, (.24, .10, .05))
for s in (-1, 1):
    p.blob(s * .58, .33, .165, .13, (.60, .42, .17)); p.blob(s * .58, .33, .12, .092, (.045, .025, .022)); p.blob(s * .585, .335, .055, .040, (.22, .30, .36))
    p.line([(s * .32, .03), (s * .50, .10), (s * .74, .09), (s * .95, .12)], .012, (.58, .42, .24))
    p.line([(s * .31, .55), (s * .50, .50), (s * .75, .53), (s * .95, .50)], .008, (.11, .045, .028))
p.band(.585, .665, (.64, .52, .36), stroke=bristle_v)
for a in np.linspace(-1, 1, 44):
    p.line([(a, .675), (a + .012, .585)], .0045, (.40, .28, .17))
p.band(.665, 1, (.40, .20, .095), stroke=bristle_v)
p.blob(0, .755, .26, .085, (.54, .38, .23))
eyes(p, .775, .175, .066, (.012, .010, .012))
for s in (-1, 1):
    c = np.array([(s * .05, .845), (s * .13, .90), (s * .27, .925), (s * .40, .90)])
    p.line(c, .008, (.62, .47, .27))
    for q in np.linspace(.15, 1, 12):
        i = q * 3; j = min(int(i), 2); m = c[j] + (c[j + 1] - c[j]) * (i - j)
        p.line([m, m + [s * .025, .035]], .0035, (.62, .47, .27)); p.line([m, m + [s * .030, -.030]], .0035, (.62, .47, .27))
p.save("moth")
# the cuttlefish: sand skin with stripes, W eyes, eight arms hanging down over the belly
p = Paint(wood)
p.band(0, 1, (.50, .33, .185))
for k in range(9):
    yy = .05 + k * .062
    p.line([(-1, yy + .02), (-.6, yy), (-.25, yy + .025), (.2, yy + .004), (.6, yy + .026), (1, yy + .02)], .011, (.27, .115, .060))
p.lay(ss(.30, .20, cell(P, 15, 8)[..., 0]) * (Y > .02), (.20, .075, .045), .8)
p.band(.0, .045, (.10, .23, .235)); p.band(.045, .062, (.66, .60, .48))
p.band(.625, 1, (.44, .255, .135))
p.lay(ss(.32, .20, cell(P + 3, 22, 9)[..., 0]) * (Y > .84), (.20, .08, .05), .8)
for i, a in enumerate(np.linspace(-.25, .25, 8)):
    s = np.sign(a)
    q = [(a * .75, .735), (a * 1.0, .64), (a * 1.45 + .03 * np.sin(i * 2), .50), (a * 1.7 + s * .03, .36 + .03 * (i % 3)), (a * 1.7 + s * .085, .33 + .03 * (i % 3))]
    p.line(q, .021, (.20, .085, .050)); p.line(q, .0165, (.58, .39, .23))
    for u in np.linspace(.35, .92, 7):
        j = u * 4; b = min(int(j), 3); m = np.array(q[b]) + (np.array(q[b + 1]) - q[b]) * (j - b)
        p.blob(m[0], m[1], .0065, .0060, (.74, .62, .46))
for s in (-1, 1):
    p.blob(s * .31, .795, .135, .068, (.24, .10, .055)); p.blob(s * .31, .795, .115, .054, (.52, .56, .42))
    w = np.linspace(-1, 1, 21)
    p.line(np.stack([s * .31 + .078 * w, .790 + .026 * np.abs(w)**2 + .014 * np.exp(-(w / .25)**2) - .006], 1), .0095, (.012, .010, .012))
p.save("cuttle")
print("dolls painted")
