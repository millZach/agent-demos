"""The cup and the brew as numbers (numpy only). Cup frame: origin = middle of the brew's surface when full, z up, metres.
Tipping the cup by a degrees towards our mouth turns it about x so that its top goes to -y."""
import math
import numpy as np

R_BREW, RIM_R, RIM_Z, FOOT_Z = .052, .058, .012, -.058
# outside from the middle of the foot up to the crest of the rim, then inside down to the middle of the bowl (radius, z)
OUTER = [(0, -.0555), (.020, -.0560), (.0300, -.0578), (.0335, -.0580), (.0352, -.0568), (.0360, -.0545), (.0395, -.0500), (.0462, -.0415), (.0520, -.0310), (.0562, -.0180), (.0582, -.0060), (.0584, .0030), (.0580, .0080), (.0573, .0108)]
RIM = [(.0563, .0119), (.0553, .0120), (.0543, .0113), (.0537, .0098)]
INNER = [(.0533, .0070), (.0528, .0035), (.0520, 0), (.0507, -.0060), (.0484, -.0130), (.0445, -.0210), (.0380, -.0300), (.0285, -.0380), (.0160, -.0430), (0, -.0448)]


def smooth_line(p, n):
    """Even spacing along a smooth curve through p."""
    p = np.array(p, float); k = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]]); out = []
    for i in range(1, len(k) - 2):
        a, b, c, d = k[i - 1:i + 3]; t = np.linspace(0, 1, 24, endpoint=False)[:, None]; m0, m1 = (c - a) / 2, (d - b) / 2
        out.append((2 * t ** 3 - 3 * t ** 2 + 1) * b + (t ** 3 - 2 * t ** 2 + t) * m0 + (3 * t ** 2 - 2 * t ** 3) * c + (t ** 3 - t ** 2) * m1)
    q = np.concatenate(out + [p[-1:]]); q[:, 0] = np.maximum(q[:, 0], 0); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]); s = np.linspace(0, d[-1], n)
    return np.stack([np.interp(s, d, q[:, 0]), np.interp(s, d, q[:, 1])], 1)


_in = smooth_line(RIM[-1:] + INNER, 400)[::-1]


def r_in(z):
    """Inside radius of the bowl at height z."""
    return np.interp(z, _in[:, 1], _in[:, 0])


def wobble(a, z=0):
    """It was turned by hand: not quite round."""
    return 1 + .0045 * np.sin(2 * a + .6) + .0022 * np.sin(3 * a + 2.1) + .0012 * np.sin(5 * a + 40 * z)


_line = np.concatenate([smooth_line(OUTER, 200), smooth_line(RIM, 20), np.array([[0, .0112]])])


def _outside(p):
    """Signed distance to the cup as a solid block with a closed top. p (n,3)."""
    q = np.stack([np.hypot(p[:, 0], p[:, 1]), p[:, 2]], 1); a, b = _line[:-1], _line[1:]; ab = b - a; best = np.full(len(q), 1e9); inside = np.zeros(len(q), bool)
    t = np.clip(((q[:, None] - a) * ab).sum(-1) / np.maximum((ab * ab).sum(-1), 1e-12), 0, 1); d = q[:, None] - a - t[..., None] * ab; best = np.sqrt((d * d).sum(-1)).min(1)
    y0, y1 = a[:, 1], b[:, 1]; c = ((y0 > q[:, None, 1]) != (y1 > q[:, None, 1])); x = a[:, 0] + (q[:, None, 1] - y0) / np.where(np.abs(y1 - y0) < 1e-12, 1e-12, y1 - y0) * ab[:, 0]; inside = (np.sum(c & (q[:, None, 0] < x), 1) % 2) == 1
    return np.where(inside, -best, best)


_tab = None


def outside(p):
    """The same from a table, half a millimetre fine (exact enough near the wood)."""
    global _tab
    if _tab is None:
        r, z = np.meshgrid(np.arange(0, .2, .0005), np.arange(-.15, .15, .0005), indexing="ij"); _tab = np.concatenate([_outside(np.stack([a, a * 0, b], 1)) for a, b in zip(r, z)]).reshape(r.shape)
    u, v = np.clip(np.hypot(p[:, 0], p[:, 1]) / .0005, 0, _tab.shape[0] - 1.001), np.clip((p[:, 2] + .15) / .0005, 0, _tab.shape[1] - 1.001); i, j = u.astype(int), v.astype(int); a, b = u - i, v - j
    return (_tab[i, j] * (1 - a) + _tab[i + 1, j] * a) * (1 - b) + (_tab[i, j + 1] * (1 - a) + _tab[i + 1, j + 1] * a) * b


def column(p):
    """Distance to the open space over the cup, where no finger belongs (negative inside)."""
    return np.maximum(np.hypot(p[:, 0], p[:, 1]) - .0565, .006 - p[:, 2])


# ---------------------------------------------------------------- how much is in it, and where its surface lies
_g = np.stack(np.meshgrid(np.arange(-.056, .0561, .002), np.arange(-.056, .0561, .002), np.arange(-.045, .0116, .002), indexing="ij"), -1).reshape(-1, 3)
_g = _g[(np.hypot(_g[:, 0], _g[:, 1]) < r_in(_g[:, 2])) & (_g[:, 2] > -.0447)]
FULL = int((_g[:, 2] < 0).sum())


def up(tip, side=0.0):
    a, b = math.radians(tip), math.radians(side); v = np.array([math.sin(b), math.sin(a), math.cos(a)]); return v / np.linalg.norm(v)


def spill(tip):
    """Most it can hold when tipped, as a share of full."""
    lip = np.array([0, -.0545, .0115]) @ up(tip); return min(1.6, float((_g @ up(tip) < lip).sum()) / FULL)


def level(tip, share, side=0.0):
    """Height of the surface along the true up, for a filling."""
    h = np.sort(_g @ up(tip, side)); return float(h[min(len(h) - 1, max(0, int(share * FULL)))])


NR, NA = 46, 160
RHO = np.concatenate([[0], np.linspace(.03, .90, 30), 1 - np.linspace(.092, 0, 15) ** 1.0])


def surface(tip=0.0, share=1.0, side=0.0):
    """Points of the brew's surface in the cup frame: rings of radius RHO (0 to 1) by NA directions, touching the wall all round."""
    n = up(tip, side); L = level(tip, share, side) if (tip or share != 1 or side) else 0.0; ex = np.cross(n, (0, 0, 1.0)); ex = np.array([1.0, 0, 0]) - n * n[0]; ex /= np.linalg.norm(ex); ey = np.cross(n, ex)
    near = _g[np.abs(_g @ n - L) < .0015]; c = near.mean(0) if len(near) else np.array([0, 0, -.044]); c = c + n * (L - c @ n); a = np.arange(NA) / NA * 2 * math.pi; d = np.cos(a)[:, None] * ex + np.sin(a)[:, None] * ey
    lo, hi = np.zeros(NA), np.full(NA, .13)
    for _ in range(30):
        m = (lo + hi) / 2; q = c + d * m[:, None]; ok = (np.hypot(q[:, 0], q[:, 1]) < r_in(q[:, 2]) * wobble(np.arctan2(q[:, 1], q[:, 0]), q[:, 2])) & (q[:, 2] < .0119) & (q[:, 2] > -.0448); lo, hi = np.where(ok, m, lo), np.where(ok, hi, m)
    r = lo + .0002; P = c + RHO[:, None, None] * (d * r[:, None])[None]; edge = np.clip((r[None] * (1 - RHO[:, None])) / .0011, 0, 6); P = P + n * (.0011 * np.exp(-edge * 1.6))[..., None]      # it creeps up the wall a little
    return P.reshape(-1, 3)


def faces():
    i = np.arange(len(RHO) * NA).reshape(len(RHO), NA); j = np.roll(i, -1, 1); q = np.stack([i[:-1], i[1:], j[1:], j[:-1]], -1).reshape(-1, 4); return q[NA:], np.stack([np.zeros(NA, int), i[1], j[1]], 1)


def filling(t, tip):
    """Share of the brew left at film time t. tip: function of time. We drink what comes over the lip and leave a third."""
    if t < .60 or t > 45:
        return 1.0
    s = [spill(tip(x)) for x in np.arange(.60, min(t, 3.05) + .001, .05)]; k = min(1.0, max(0.0, (t - 1.45) / 1.36)); plan = 1 - .67 * k * k * (3 - 2 * k)
    return max(.30, min([plan] + s))


if __name__ == "__main__":
    print("full holds", FULL * 8e-3, "ml;", {a: round(spill(a), 2) for a in (0, 15, 30, 45, 58, 70)}, "third level", level(0, .33))
