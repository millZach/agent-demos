"""Which of the millions of rooms is lit, in which colour, at which second. Used by the wall of rooms and by the chip, so that both agree.
Pure numpy. Room (0, 0) is the reef, i counts to the right, j upwards.

    on, rgb = rooms.light(i, j, t)      # arrays of any shape: brightness 0..1 and linear colour
"""
import numpy as np

np.seterr(over="ignore")               # the hash is meant to overflow

SHUT = 21.75                           # all lids come down
BEAT = .75
STAYS = (3, 1)                         # the one maker who has not posted anything: its light never goes out
PITCH = (4.292, 2.436)                 # metres from room to room


def _hash(i, j, k=0):
    """0..1, the same in every process"""
    h = (np.asarray(i, np.int64).astype(np.uint64) * np.uint64(0x9E3779B97F4A7C15)) ^ (np.asarray(j, np.int64).astype(np.uint64) * np.uint64(0xC2B2AE3D27D4EB4F)) \
        ^ (np.asarray(k, np.int64).astype(np.uint64) * np.uint64(0x165667B19E3779F9))
    h = (h ^ (h >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9)
    h = (h ^ (h >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)
    h = h ^ (h >> np.uint64(31))
    return (h >> np.uint64(12)).astype(np.float64) / 2.0 ** 52


def _noise(x, y, seed=0):
    x0, y0 = np.floor(x), np.floor(y)
    fx, fy = x - x0, y - y0
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b, c, d = (_hash(x0 + u, y0 + v, 77 + seed) for u, v in ((0, 0), (1, 0), (0, 1), (1, 1)))
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def _cuts(i, size, seed, spread):
    """borders of blocks that are not all equally wide: number of the block, distance to its nearest border in rooms"""
    i = np.asarray(i, float)
    k = np.floor(i / size)
    move = lambda q: (_hash(q, 0, seed) - .5) * spread * size               # border q lies at q * size + move(q)
    lo, hi = k * size + move(k), (k + 1) * size + move(k + 1)
    k = np.where(i < lo, k - 1, np.where(i >= hi, k + 1, k))
    lo, hi = k * size + move(k), (k + 1) * size + move(k + 1)
    return k, np.minimum(i - lo, hi - i)


def plan(i, j):
    """the map of the wall seen from far away: a city at night. Returns share of lit rooms, warmth, brightness, number of the small block.
    Main streets are bright lines, side streets dark ones, some blocks are parks (dark), some are full. Round our reef nobody notices any of it"""
    i, j = np.asarray(i, float) + .5, np.asarray(j, float) + .5
    bi, bj = np.floor((i + 137) / 420), np.floor((j + 61) / 330)             # the large districts: the chip's blocks lie on the same lines
    mi, mj = np.floor((i + 40) / 96), np.floor((j + 23) / 70)
    big, mid = _hash(bi, bj, 5), _hash(mi, mj, 6)
    dm = np.minimum(np.minimum((i + 40) % 96, 96 - (i + 40) % 96), np.minimum((j + 23) % 70, 70 - (j + 23) % 70))
    db = np.minimum(np.minimum((i + 137) % 420, 420 - (i + 137) % 420), np.minimum((j + 61) % 330, 330 - (j + 61) % 330))
    si, di = _cuts(i + 40, 24, 11, .5)
    sj, dj = _cuts(j + 23, 17.5, 12, .5)
    small, kind = _hash(si, sj, 13), _hash(si, sj, 14)
    soft = _noise(i / 34, j / 34, 3)
    dens = .50 + .34 * (big - .5) + .40 * (mid - .5) + .46 * (small - .5) + .22 * (soft - .5)
    gain = .55 + .75 * _hash(mi, mj, 15) + .45 * (small - .5)
    dens = np.where(kind < .10, .04, np.where(kind > .945, .97, np.clip(dens, .10, .90)))
    side = np.minimum(di, dj) < 1                                           # side streets: one dark room
    dens, gain = np.where(side, .05, dens), np.where(side, .6, gain)
    main = dm < 1                                                           # main streets: two rooms wide, all lit
    dens, gain = np.where(main, .96, dens), np.where(main, 1.75, gain)
    canal = db < 3                                                          # between the large districts: six dark rooms
    dens, gain = np.where(canal, .015, dens), np.where(canal, .5, gain)
    warm = np.where(main, .38, mid)
    near = np.exp(-(np.hypot(i, j) / 27) ** 4)
    return dens * (1 - near) + .55 * near, warm * (1 - near) + .45 * near, gain * (1 - near) + near, si * 4099 + sj


def district(i, j):
    """share of lit rooms and how warm they are (for the chip's own picture of itself)"""
    dens, warm, _, _ = plan(i, j)
    return dens, warm


def colour(i, j, p=None):
    """linear colour of the light in a room, brightness about 1"""
    h, g = _hash(i, j, 1), _hash(i, j, 2)
    _, warm, gain, _ = p or plan(i, j)
    k = 2300 + 2600 * h ** 1.5 + 1100 * (warm - .5)                         # kelvin, mostly warm
    x = (np.clip(k, 1900, 7500) - 1900) / 5600
    rgb = np.stack([1.0 + 0 * x, .42 + .58 * x ** .62, .08 + .98 * x ** 1.05], -1)
    cool = (g > .87)[..., None]
    rgb = np.where(cool, np.stack([.42 + 0 * x, .72 + 0 * x, 1.0 + 0 * x], -1), rgb)
    rgb = np.where(((g > .80) & (g <= .84))[..., None], np.stack([.40 + 0 * x, .95 + 0 * x, .55 + 0 * x], -1), rgb)
    rgb = np.where(((g > .84) & (g <= .87))[..., None], np.stack([1.0 + 0 * x, .36 + 0 * x, .40 + 0 * x], -1), rgb)
    lum = (rgb * (.2126, .7152, .0722)).sum(-1, keepdims=True)
    return rgb / lum ** .7 * ((.45 + .9 * _hash(i, j, 3)) * gain)[..., None]


def light(i, j, t):
    i, j = np.asarray(i), np.asarray(j)
    r = np.hypot(i, j)
    lag = np.minimum(r * .012, .22) + .16 * _hash(i, j, 9)                   # the wave of lids runs outwards from the middle
    wave = .30 * np.sin(i * .021 + j * .013 + 2 * _noise(i / 90, j / 90, 8) * 3.1)
    p = plan(i, j)
    dens, block = p[0], p[3]
    if t < SHUT:
        return np.ones(np.broadcast(i, j).shape), colour(i, j, p)
    x = (t - SHUT - lag) / BEAT
    k = np.floor(x + np.where(x > 1, wave, 0))

    def pattern(k):
        """lit or not after beat k. From the third beat on only every third block starts something new on a beat, the others keep their light: no snow"""
        last = np.maximum(k, 0)
        for _ in range(int(min(last.max(), 6))):
            last = np.where((last > 1) & (_hash(block, last, 21) > .36), last - 1, last)
        return (_hash(i, j, 100 + last) < dens) * 1.0
    now = np.where(k < 0, 1.0, pattern(k)) if k.max() >= 0 else np.ones(k.shape)
    now = np.where(k == 0, now * (_hash(i, j, 8) < .8), now)                 # right after the lids came down most are dark or dim
    old = np.where(k <= 0, 1.0, pattern(k - 1)) if k.max() > 0 else np.ones(k.shape)
    old = np.where(k == 1, old * (_hash(i, j, 8) < .8), old)
    f = np.clip((x + np.where(x > 1, wave, 0) - k) / .16, 0, 1)
    f = f * f * (3 - 2 * f)
    on = np.where(k < 0, 1.0, old * (1 - f) + now * f)
    on = np.where((i == STAYS[0]) & (j == STAYS[1]), 1.0, on)
    return on, colour(i, j, p)


if __name__ == "__main__":
    import time
    a = time.time()
    I, J = np.meshgrid(np.arange(-300, 301), np.arange(-170, 171))
    for t in (20, 21.7, 21.8, 22, 22.5, 23.25, 24):
        o, c = light(I, J, t)
        print(t, "lit", round(float(o.mean()), 3), "near", round(float(o[160:181, 285:316].mean()), 3), "colour", c.reshape(-1, 3).mean(0).round(2))
    print("seconds", round(time.time() - a, 2), "one stays:", [float(light(3, 1, t)[0]) for t in (21, 22, 23.3, 25)])
