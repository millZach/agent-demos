"""Proposal for common/rooms.py: the same question (which room is lit, in which colour, at which second), but the answer looks like a city at night from an aeroplane.
Same names, same arguments:   on, rgb = rooms_city.light(i, j, t)      district(i, j)      colour(i, j)

What is different from common/rooms.py, and why its picture turned into television noise:
  * there every room threw its own die, and all of them again at every beat. Here rooms are lit in RUNS (2 to 9 next to each other, or above each other), and a run keeps its state for 1 to 5 beats
  * districts of three sizes with uneven borders (about 96 x 70, 25 x 17 and 9 x 6 rooms). About every fifth block is nearly dark, every seventh nearly full
  * STREETS: the borders of the large blocks are two rooms of warm bright light, of the middle ones partly lit, partly dark gaps
  * one colour temperature and one brightness per block, only small differences inside. Few very bright rooms, many dim ones
  * WAVES: changes run through a block as a front, one front per beat, and lift the light where they pass
Within about 12 rooms of the reef everything is mixed evenly, so that nobody notices a plan there."""
import numpy as np

np.seterr(over="ignore")
SHUT, BEAT, STAYS, PITCH = 21.75, .75, (3, 1), (4.292, 2.436)


def _hash(i, j, k=0):
    h = (np.asarray(i, np.int64).astype(np.uint64) * np.uint64(0x9E3779B97F4A7C15)) ^ (np.asarray(j, np.int64).astype(np.uint64) * np.uint64(0xC2B2AE3D27D4EB4F)) \
        ^ (np.asarray(k, np.int64).astype(np.uint64) * np.uint64(0x165667B19E3779F9))
    h = (h ^ (h >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9)
    h = (h ^ (h >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)
    h = h ^ (h >> np.uint64(31))
    return (h >> np.uint64(12)).astype(np.float64) / 2.0 ** 52


def _cut(x, w, row, seed):
    """uneven slices of about w rooms: number of the slice, distance to its nearest border in rooms (0 = the first room beside it), place inside 0..1"""
    q = np.floor(x / w)
    b = lambda k: np.round((k + .62 * (_hash(k, row, seed) - .5)) * w)
    k = q + (x >= b(q + 1)) - (x < b(q))
    lo, hi = b(k), b(k + 1)
    return k, np.minimum(x - lo, hi - 1 - x), (x - lo) / np.maximum(hi - lo, 1)


def _blocks(i, j):
    i, j = np.asarray(i, float), np.asarray(j, float)
    ax, da, fa = _cut(i + 40, 96, 0, 11)
    ay, db, fb = _cut(j + 23, 70, 0, 12)
    A = ax * 7919 + ay * 104729
    bx, dc, fc = _cut(i + 40, 25, ay, 13)
    by, dd, fd = _cut(j + 23, 17, bx, 14)
    B = bx * 1299709 + by * 15485863 + A
    cx, de, _ = _cut(i + 40, 9, by, 15)
    cy, df, _ = _cut(j + 23, 6, cx, 16)
    C = cx * 32452843 + cy * 49979687 + B
    return dict(A=A, B=B, C=C, dA=np.minimum(da, db), dB=np.minimum(dc, dd), dC=np.minimum(de, df), fx=fa, fy=fb, bx=fc, by=fd, sideA=da <= db)


def _near(i, j):
    return np.exp(-(np.hypot(np.asarray(i, float), np.asarray(j, float)) / 11.0) ** 2)


def _plan(i, j):
    b = _blocks(i, j)
    a, m, s = _hash(b["A"], 1), _hash(b["B"], 2), _hash(b["C"], 3)
    d = .30 + .34 * a
    d = np.where(m < .22, .05 + .08 * a, np.where(m > .86, .93, d + .34 * (m - .54)))
    d = np.clip(d + (s - .5) * np.where((m < .22) | (m > .86), .10, .62), .02, .97)
    st = b["dA"] < 1.5                                               # avenue between large blocks
    alley = (b["dB"] < .5) & ~st
    lit_alley = _hash(b["B"], 4) > .45
    d = np.where(alley, np.where(lit_alley, .86, .02), d)
    d = np.where(st, .97, d)
    return b, d, st, alley & lit_alley


def district(i, j):
    b, d, st, al = _plan(i, j)
    n = _near(i, j)
    return d * (1 - n) + .55 * n, _hash(b["B"], 5) * (1 - n) + .45 * n


def _kelvin(k):
    x = (np.clip(k, 1900, 7500) - 1900) / 5600
    return np.stack([1.0 + 0 * x, .42 + .58 * x ** .62, .08 + .98 * x ** 1.05], -1)


def colour(i, j):
    """linear colour of the light in a room, brightness about 1 in the mean"""
    b, d, st, al = _plan(i, j)
    h, g, q = _hash(i, j, 1), _hash(i, j, 2), _hash(i, j, 3)
    n = _near(i, j)
    B = _hash(b["B"], 5)
    k = np.where(B < .55, 2350 + 900 * B, np.where(B < .86, 3000 + 1700 * (B - .55), 5200 + 5000 * (B - .86)))      # most blocks lamp light, some white, few cold
    k = np.where(st, 2150, np.where(al, 2450, k)) + 420 * (h - .5)
    k = k * (1 - n) + (2300 + 2600 * h ** 1.5) * n
    rgb = _kelvin(k)
    odd = np.maximum(.028 * (1 - n), .16 * n)                        # single rooms with a light of their own colour
    for lo, hi, c in ((0, .5, (.42, .72, 1.0)), (.5, .8, (.40, .95, .55)), (.8, 1.0, (1.0, .36, .40))):
        rgb = np.where(((g >= lo * odd) & (g < hi * odd))[..., None], np.array(c), rgb)
    lum = (rgb * (.2126, .7152, .0722)).sum(-1, keepdims=True)
    e = .38 + .55 * q + 2.2 * np.clip(q - .90, 0, 1) * 10 * .35      # many dim, few bright
    e = e * (.60 + .85 * _hash(b["B"], 6))
    e = np.where(st, 1.45 + .5 * q, np.where(al, .95 + .3 * q, e))
    e = e * (1 - n) + (.45 + .9 * q) * n
    return rgb / lum ** .7 * e[..., None]


def light(i, j, t):
    i, j = np.asarray(i), np.asarray(j)
    b, d, st, al = _plan(i, j)
    n = _near(i, j)
    d = d * (1 - n) + .55 * n
    # runs: rooms that go on and off together
    ver = _hash(b["B"], 7) < .33
    ln = 2 + np.floor(5 * _hash(b["C"], 8))
    u = np.where(ver, j, i) + np.floor(9 * _hash(np.where(ver, i, j), b["C"], 9))
    run = np.floor(u / ln)
    key = np.where(ver, i, j) * 65537 + run
    solo = _hash(i, j, 10) < np.where(n > .3, 1.0, .16)               # some decide alone
    ki, kj = np.where(solo, i, key), np.where(solo, j, b["C"] % 1000003)
    # the front of the wave: in every large block it has its own direction and starts anew at every beat
    w = 2 * np.pi * _hash(b["A"], 9)
    s = .5 + .62 * ((b["fx"] - .5) * np.cos(w) + (b["fy"] - .5) * np.sin(w))
    r = np.hypot(i, j)
    lag0 = np.minimum(r * .012, .22) + .16 * _hash(i, j, 9)          # the first wave of lids runs outwards from the middle
    lag = lag0 * n + (np.minimum(r * .012, .30) + .05 * _hash(i, j, 9)) * (1 - n)
    x = (t - SHUT - lag) / BEAT                                       # beats since the lid
    xw = x - .85 * s * (1 - n) * np.clip(x - .4, 0, 1)                # later beats arrive as a front
    k = np.floor(xw)
    per = 1 + np.floor(4.999 * _hash(ki, kj, 12) ** .8)               # how many beats a run keeps its state
    ph = np.floor(per * _hash(ki, kj, 13))
    state = lambda q: _hash(ki, kj, 200 + np.maximum(np.floor((q + ph) / per), 0)) < d
    now = np.where(k < 0, 1.0, state(np.maximum(k, 0)) * 1.0)
    now = np.where(k == 0, now * (_hash(i, j, 8) < .82), now)
    old = np.where(k <= 0, 1.0, state(np.maximum(k - 1, 0)) * 1.0)
    f = np.clip((xw - k) / .16, 0, 1)
    f = f * f * (3 - 2 * f)
    on = np.where(k < 0, 1.0, old * (1 - f) + now * f)
    front = np.exp(-((xw - k) / .17) ** 2) * np.clip(x - 1, 0, 1) * (1 - n)     # light swells where the front has just passed
    on = on * (1 + .75 * front)
    cars = st * np.clip(x, 0, 1) * (1 - n)                            # avenues: short trains of brighter light that run along
    along = np.where(b["sideA"], j, i)
    on = on * (1 - cars * .35) + on * cars * 1.1 * np.exp(-(((along * .11 + t * 2.2 * np.where(_hash(b["A"], 21) < .5, 1, -1)) % 1.0 - .5) / .16) ** 2)
    on = np.where((i == STAYS[0]) & (j == STAYS[1]), 1.0, on)
    return on, colour(i, j)


if __name__ == "__main__":                                            # python3 rooms_city.py out.jpg : both rules side by side at 22.3, 22.7, 23.2 s
    import sys
    from PIL import Image
    from common import rooms
    rows = []
    for t, N in ((22.3, 74), (22.7, 116), (23.2, 214)):
        px = max(1, round(960 / N))
        ni, nj = 480 // px + 1, 270 // int(px * .5676 + .999) + 1
        row = []
        for m in (rooms, sys.modules[__name__]):
            I, J = np.meshgrid(np.arange(-ni, ni + 1), np.arange(nj, -nj - 1, -1))
            on, c = m.light(I, J, t)
            a = on[..., None] * c * .33
            hh = max(1, int(round(px * .5676)))
            a = np.repeat(np.repeat(a, hh, 0), px, 1)
            if px > 3:
                a[::hh] *= .15
                a[:, ::px] *= .15
            y0, x0 = (a.shape[0] - 540) // 2, (a.shape[1] - 960) // 2
            a = a[max(y0, 0):max(y0, 0) + 540, x0:x0 + 960]
            a = np.pad(a, ((0, 540 - a.shape[0]), (0, 960 - a.shape[1]), (0, 0)))
            row.append(a)
        rows.append(np.concatenate(row, 1))
    S = np.concatenate(rows)
    S = (S / (1 + .6 * S)) ** (1 / 2.2)
    Image.fromarray((np.clip(S, 0, 1) * 255).astype(np.uint8)).save(sys.argv[1], quality=92)
