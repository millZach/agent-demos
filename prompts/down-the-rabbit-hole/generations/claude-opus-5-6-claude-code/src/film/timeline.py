"""The fall as numbers: depth, look direction and beats, one value per frame. numpy only, no Blender."""
import numpy as np

FPS = 60
DUR = 40.0
N = int(FPS * DUR)
PAD = 3 * FPS
T = np.arange(N + 1) / FPS


def smooth(keys, sigma):
    """piecewise-linear keys, then a gaussian: always eased, never a corner"""
    kt, kv = zip(*keys)
    t = np.arange(-PAD, N + 1 + PAD) / FPS
    v = np.interp(t, kt, kv)
    s = sigma * FPS
    r = int(4 * s)
    g = np.exp(-0.5 * (np.arange(-r, r + 1) / s) ** 2)
    g /= g.sum()
    vv = np.convolve(np.pad(v, r, mode='edge'), g, 'valid')
    return vv[PAD:-PAD]


def wander(seed, sigma, amp):
    """slow aimless drift, unit-free"""
    rng = np.random.default_rng(seed)
    n = N + 1 + 2 * PAD
    x = rng.standard_normal(n)
    s = sigma * FPS
    r = int(4 * s)
    g = np.exp(-0.5 * (np.arange(-r, r + 1) / s) ** 2)
    y = np.convolve(np.pad(x, r, mode='wrap'), g, 'valid')
    y = y / y.std()
    return amp * y[PAD:-PAD]


# beats, seconds
B = dict(
    look_up=(0.0, 2.7),
    turn=(2.7, 5.0),
    jar_reach=6.3, jar_take=7.1, jar_read=8.2, jar_tip=9.4, jar_put=11.0, jar_leave=11.6,
    dress=(12.6, 16.6),
    abyss=(17.4, 19.8),
    clocks=(22.4, 29.0),
    stop=30.2,
    float=(29.6, 33.0),
    drop=33.0,
    thump=35.4,
    passage=(36.6, 40.0),
)

SPEED = [(-1, 0.5), (0, 0.7), (1.0, 1.7), (2.4, 1.9), (4.0, 1.25), (5.5, 0.9), (6.3, 0.55), (7.0, 0.28), (7.35, 0.30), (8.4, 0.62), (10.0, 0.62), (10.6, 0.24), (11.55, 0.16),
         (12.15, 1.0), (13.0, 2.2562), (15.0, 2.2), (18.0, 2.4), (19.6, 3.0), (21.0, 4.2), (22.0, 3.6), (23.6, 1.5), (26.5, 1.0), (28.4, 0.62), (30.0, 0.10), (33.0, 0.05), (34, 0.05)]
G_DROP, V_MAX, T_SINK = 6.2, 7.5, 0.26


def depth():
    v = smooth(SPEED, 0.30)
    k = int(B['drop'] * FPS); th = int(B['thump'] * FPS)
    vd = 0.0
    for i in range(k, N + 1):
        tt = (i - k) / FPS
        if i <= th: vd = v[i] = 0.05 + V_MAX * (1 - np.exp(-G_DROP * tt / V_MAX))
        else:
            u = (i - th) / FPS / T_SINK   # sinks into the leaves, then a small lift
            v[i] = vd * (1 - u) ** 2 if u < 1 else 0.0
    z = -0.30 - np.concatenate([[0], np.cumsum((v[1:] + v[:-1]) / 2) / FPS])
    # the leaves push back a little, and she sits up
    t2 = np.clip((T - B['thump'] - T_SINK) / 0.9, 0, 1); z = z + 0.05 * (t2 * t2 * (3 - 2 * t2)); t3 = np.clip((T - 36.5) / 2.2, 0, 1); z = z + 0.10 * (t3 * t3 * (3 - 2 * t3))
    return z, v


# lights that come and go out of sight still reach the picture. each one grows over the first and fades over the last of its frames, so no light ever jumps
SOFT = dict(H1=(54, 48), H2=(48, 48), H3=(0, 48), H5=(48, 0), H6=(48, 0), H7=(48, 0))      # H3 and H4 begin so far below her that nothing in the picture changes
SHAFT = dict(on=1.0, full=1.0 + 80 / 60, hold=5.0, off=6.5, watts=70.0)      # daylight under the rim


def ease(x):
    """0 to 1 without a corner anywhere"""
    x = np.clip(x, 0, 1); return x ** 3 * (x * (6 * x - 15) + 10)


def come_and_go(tag, a, b):
    """how far a lamp seen from frame a to b is lit, one value per frame"""
    i = np.arange(N + 1); n0, n1 = SOFT.get(tag, (0, 0)); r = np.ones(N + 1)
    if n0: r *= ease((i - a) / n0)
    if n1: r *= ease((b - 1 - i) / n1)
    return r


def shaft_light():
    """frames and watts of the daylight under the rim: it must be dark while her arms pass through its plane and then grow slowly on her sleeves"""
    f0, f1, f2, f3 = (int(round(SHAFT[k] * FPS)) for k in ('on', 'full', 'hold', 'off')); fr = np.r_[0, np.arange(f0, f1 + 1), f2, f3]
    return fr, SHAFT['watts'] * np.r_[0.0, ease((np.arange(f0, f1 + 1) - f0) / (f1 - f0)), 1.0, 0.0]

SHRINK = 17                                  # the lamps that fall on into the dark of the clock shaft, burnt out and ten metres off, grow small over their last frames instead of going out like a switch
WATCH_OUT = (2046, 50, 0.45)                 # the watch falls with her and leaves the picture at the top: first frame, frames, metres
REST = dict(tag='R22', at=2113, until=2140)  # the porcelain lamp that runs ahead of her stays where it hits the leaves until it is out of the picture


def shrink(b):
    """size of such a lamp, one value per frame, when it is last seen in frame b - 1"""
    return 1 - 0.97 * ease((np.arange(N + 1) - (b - SHRINK)) / (SHRINK - 1.0))


def settle(n):
    """how far a dropped thing has tipped over and sunk, n frames after it hit the leaves (0 to 1, with a small overshoot)"""
    j = np.arange(n) / FPS; return 1 - np.exp(-j * 26) * np.cos(j * 40)

WAKE = dict(R05=44)      # the lamps of the rain begin just under the pantry, out of the picture but near her. they brighten over 60 frames (R05 comes into the picture sooner), so the walls never flare up


def wake(tag, a):
    """how far such a lamp has woken, one value per frame, when it begins at frame a"""
    x = np.clip((np.arange(N + 1) - a) / WAKE.get(tag, 60), 0, 1); return x * x * (3 - 2 * x)

def inside(r, z):
    """the floors of the library leave a round opening that narrows from storey to storey. no falling lamp comes nearer to their edge than a hand: factor for its distance r from the middle"""
    edge = 6.615 - 0.645 * np.clip((-np.asarray(z, float) - 19.4) / 2.56, 0, 7); e = np.asarray(r, float) - (edge - 0.18); return 1 - 0.5 * (e + np.sqrt(e * e + 0.0064)) / np.maximum(r, 1e-6)

OFF = [(0, 0.0), (3, 0.06), (5, 0.45), (6.3, 0.92), (7.1, 1.02), (8.5, 0.80), (9.8, 0.82), (10.9, 1.02), (11.3, 1.0), (12.2, 0.45), (13.2, 0.1), (15, 0.25), (17.6, 0.0), (19.6, 0.0),
       (21.4, -0.10), (23, -0.45), (25, -0.30), (27, 0.0), (29, 0.30), (31, 0.36), (33, 0.25), (34.5, -0.2), (35.4, -0.5), (40, -0.5)]


def eye_path():
    """x, y, z of her eyes for every frame, and her body heading (degrees, 0 looks along +Y, clockwise from above)"""
    z, v = depth(); a = np.radians(90 - smooth(YAW, 0.6)); o = smooth(OFF, 0.42)
    x = o * np.cos(a) + wander(11, 1.1, 0.012); y = o * np.sin(a) + wander(12, 1.3, 0.012)
    x = x - 0.24 * np.clip((T - 36.5) / 2.4, 0, 1) ** 2 * (3 - 2 * np.clip((T - 36.5) / 2.4, 0, 1))
    # she gets up and goes after him: on into the passage, still moving when the film ends
    u = np.clip((T - 36.9) / 4.6, 0, 1); y = y + 2.1 * u * u * (3 - 2 * u); w = np.clip((T - 38.1) / 0.8, 0, 1); ph = 2 * np.pi * 0.95 * (T - 38.1); x = x + 0.013 * w * np.sin(ph); z = z + 0.012 * w * np.cos(2 * ph) - 0.012 * w
    body = smooth(YAW, 0.8) + wander(13, 1.2, 1.5)
    return np.c_[x, y, z], v, body


LEAN = [(0, 0), (11.8, 2), (13.0, -2), (16.4, -2), (18.0, 38), (20.0, 40), (22, 12), (29, 0), (33, 4), (34.5, 24), (35.4, 10), (36.5, -8), (40, -10)]   # body forward of upright, degrees


def lean(): return smooth(LEAN, 0.45)


PITCH = [(0, 84), (2.5, 84), (4.9, 4), (6.0, -4), (7.3, -13), (7.75, -8), (8.6, -17), (9.8, -20), (11.2, -10), (11.8, -12), (13.3, -69), (16.4, -71), (17.6, -86), (19.6, -87),
         (22.4, -14), (26.0, -4), (28.8, 2), (30.5, 2), (32.9, -8), (33.5, -40), (34.6, -72), (35.4, -70), (36.2, -58), (37.6, -8), (40, -3)]
YAW = [(0, 0), (2.5, 6), (5.0, 24), (7.0, 30), (10.0, 44), (11.4, 66), (13.4, 84), (16.4, 98), (19.6, 124), (22.6, 168), (26.0, 205), (28.8, 236), (30.0, 242),
       (33.0, 262), (34.6, 330), (35.4, 356), (37.6, 362), (40, 361.5)]
ROLL = [(0, 3), (2.5, -3), (5, 0), (11.5, 0), (15, 3), (17.6, -2), (19.6, 6), (22.4, 0), (29, 0), (31.5, 16), (33.0, 22), (34.6, 6), (35.4, -5), (36.5, 0), (40, 0)]


def look():
    p = smooth(PITCH, 0.38) + wander(3, 0.7, 0.5)
    y = smooth(YAW, 0.45) + wander(4, 0.8, 0.6)
    r = smooth(ROLL, 0.5) + wander(5, 0.9, 0.5)
    return p, y, r


def frame(t):
    return int(round(t * FPS))


if __name__ == '__main__':
    z, v = depth()
    p, y, r = look()
    for t in list(np.arange(0, 40.1, 1.0)):
        i = frame(t)
        print(f't {t:5.1f}  z {z[i]:7.2f}  v {v[i]:5.2f}  pitch {p[i]:6.1f}  yaw {y[i]:6.1f}  roll {r[i]:5.1f}')
