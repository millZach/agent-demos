"""One flower, from the shut bud beside the tower to the open flower of worlds (own frames 2396 to 2560). No Blender in here, only numpy: `time` and `worlds` both ask this file, so at the join both show the same moment.
The flower's own axes (`worlds`, place 0): x right, y ahead, z up, the flower stands at 0 and looks towards -y, 1 unit = 1 m there. In `time` the same flower stands at root(t), K times as large.
Zach, 22 Dec: "a closed flower raises up and we kind of just go into it and abruptly into the next scene." So: it opens before our eyes, ring after ring, and we never touch it."""
import math
import numpy as np
import clock, eyes
from clock import smooth, smoother, lerp

F = lambda f: f / 60
JOIN = 2508                                                 # first own frame of `worlds`. Until then no petal is a window
G0, RATE = 4.6, 3.15                                        # rings the bud holds; rings a second when the flower is in full growth
GROW = 2430 / 60                                            # from here the growth sets in, softly
FULL = 2 * 42.04 - GROW                                     # and here (2614.8) it runs with RATE: from then on the same line as before, so that the petal we fly through stands where it stood
# order of the ring -> own frame its first petals loosen, frames each takes. The three layers of a ring follow one another (LAYER frames)
OPEN = {0: (2433, 56), 1: (2454, 52), 2: (2473, 48), 3: (2490, 44), 4: (2506, 40), 5: (2520, 36), 6: (2538, 34), 7: (2555, 32), 8: (2572, 32)}
LAYER = 7
CLEAR = {0: (2443, 4.6), 1: (2484, 2.8), 2: (2511, 1.8), 3: (2524, 1.6), 4: (2540, 1.3), 5: (2549, 1.1)}      # ring -> own frame its first petal begins to clear into a window, frames between one petal and the next
CLEARS = 28                                                 # frames one petal takes for it


FIRST = [3, 6, 4, 0, 5, 2, 1, 7, 13, 8, 12, 9, 11, 10]      # the outer ring clears first behind the bud, where we look into its petals, then round to the front (by 2470 the first world shines between the petals: Astra). `time` shows them as pictures (panorama.py), `worlds` as real windows


def ramp(t, a, b):
    """Way gone by something that starts softly at a and runs with speed 1 from b on."""
    u = (t - a) / (b - a); return 0.0 if u <= 0 else (b - a) * (u ** 6 - 3 * u ** 5 + 2.5 * u ** 4) if u < 1 else t - (a + b) / 2


def growth(t):
    """How many rings have been born by own time t (with fraction)."""
    return G0 + RATE * ramp(t, GROW, FULL)


def layer(i):
    """0, 1, 2: how deep in the shut bud a petal of a ring lies (five outside, five between, four inside)."""
    return i % 3


def unfold(o, t, i=0):
    """0 shut, 1 open, of petal i in ring o: soft start, soft stop."""
    if o not in OPEN:
        return 1.0
    a, d = OPEN[o]; a += LAYER * layer(i) if o < 6 else 0; return smoother(F(a), F(a + d), t)


def over(o, t, i=0):
    """A petal swings a little too far and comes back."""
    a, d = OPEN[o]; a += LAYER * layer(i); x = (t - F(a)) / F(d); return .9 * smooth(.62, 1.0, x) * (1 - smoother(1.0, 1.75, x))


def swing(o, t, i=0):
    """0 while shut, 1 while the petal comes down, 0 again half a second after it lies: for petals that need a little more room on the way (flower.BUMP)."""
    a, d = OPEN[o]; a += LAYER * layer(i); return smoother(F(a), F(a + .6 * d), t) * (1 - smoother(F(a + d), F(a + d + 34), t))


def slip(o, t, i=0):
    """Like swing, but over 20 frames after the petal lies: for flower.EASE."""
    a, d = OPEN[o]; a += LAYER * layer(i); return smoother(F(a), F(a + .6 * d), t) * (1 - smoother(F(a + d - 6), F(a + d + 20), t))


def cleared(o, i, t, n=14):
    """0 rose skin, 1 window. One petal after the other, in the order in which one counts petals of a daisy: never two neighbours at once."""
    if o not in CLEAR:
        return None
    a, d = CLEAR[o]; a += d * (FIRST.index(i) if o == 0 else (i * 5) % n); return smooth(F(a), F(a + CLEARS), t)


def heart(t):
    """Size of the golden middle: small in the bud, it grows as the last petals leave it."""
    return lerp(.15, 1.0, smoother(F(2522), F(2570), t))


def back(j, t):
    """0 -> 1: a ring slides back along the stalk to where it stands in the open flower, a little after its petals open, as the next ones need their place."""
    a, d = OPEN[j]; return smoother(F(a + 14 - 2 * j), F(a + d + max(26 - 6 * j, 0)), t)


def turn(t, cross=2627.5 / 60):
    """How far the flower has turned about its own axis (radians). The bud hangs still; the opening sets it turning."""
    w = smoother(F(2500), F(2600), t); return .30 * (ramp(t, F(2450), F(2580)) - ramp(cross, F(2450), F(2580)) + cross - 42.0) + .035 * math.sin(2.2 * t) * w + FACE * (1 - smoother(F(2440), F(2540), t))


FACE = 0.0                                                  # turns the bud so that one of its outer petals faces us


# ---- where it stands in `time` ----
SIZE = 6.4; L_ = 6.3                                        # the lotus bud of `time`: length of its petals
K = L_ / (.30 * 1.40 ** G0)                                 # one unit of the flower = K metres of `time`
AX0 = np.array([.02, -.60, .80]); AX0 = AX0 / np.linalg.norm(AX0)
BUD = np.array([13.37, 27.49, 38.73]); BASE = BUD - AX0 * SIZE * .52
DRIFT = np.array([12.0, 1.0, 1.5])                          # so far it drifts away from the tower while it opens, and we with it: the tower slides out of the picture on the left
AWAY = np.array([11.0, -8.0, 1.0])                          # and so much further, sooner: at the join nothing of the tower (its flowers, its people) may be left in the picture, `worlds` has none of it
YAW1, PIT1 = 37.0, 6.0                                      # the way we look at the join and after


def _axis(yaw, th):
    """Which way the flower points: th degrees from straight up, towards somebody who looks along yaw."""
    y, h = math.radians(yaw), math.radians(th); return np.array([-math.sin(h) * math.sin(y), -math.sin(h) * math.cos(y), math.cos(h)])


def view(t):
    """The way we look at it (yaw, pitch), degrees, in `time`."""
    return lerp(-3.0, YAW1, smoother(F(2424), F(2520), t)), lerp(23.0, PIT1, smoother(F(2412), F(2524), t))


def frame(t):
    """The flower in `time`: (3x3 whose columns are its x, y, z axes, where its foot stands)."""
    k = smoother(F(2436), F(2532), t); yaw, _ = view(t); th = lerp(36.9, 90 + PIT1, k); a = _axis(lerp(-1.9, yaw, smoother(F(2424), F(2470), t)), th); up = _axis(lerp(-1.9, yaw, smoother(F(2424), F(2470), t)), th - 90)      # (straight across the axis, leaning away from us: becomes "up" when it faces us)
    y = -a; z = up; x = np.cross(y, z); return np.stack([x, y, z], 1), BASE + DRIFT * smoother(F(2424), F(2522), t) + AWAY * smoother(F(2430), F(2504), t)


DIST = [(2380, 31.0), (2400, 24.2), (2420, 18.4), (2440, 14.6), (2460, 12.9), (2480, 12.2), (2500, 11.7), (2520, 11.3), (2540, 10.9), (2560, 10.5), (2580, 10.1), (2640, 9.0)]      # own frame, metres of `time` from our eyes to the middle of what we look at
_d = None


def dist(t):
    global _d
    if _d is None:
        x = np.array(DIST, float); g = np.arange(2380, 2640.5, .5); y = eyes._pchip(x[:, 0], x[:, 1]); y = np.array([float(y(v)) for v in g]); n = 24; w = np.exp(-.5 * (np.arange(-n, n + 1) / 10) ** 2); w /= w.sum(); p = np.concatenate([y[0] + (y[1] - y[0]) * np.arange(-n, 0), y, y[-1] + (y[-1] - y[-2]) * np.arange(1, n + 1)]); _d = (g, np.convolve(p, w, "valid"))
    return float(np.interp(t * 60, *_d))


def aim(t):
    """How far up its axis the point lies that we look at (units): the middle of the shut bud, then its heart."""
    return lerp(.74, .0, smoother(F(2434), F(2508), t))


def calm(t):
    """Our eyes before the flower, in `time`: position, yaw, pitch, without the breath of the head."""
    R, o = frame(t); y, p = view(t); a, b = math.radians(y), math.radians(p); f = np.array([math.sin(a) * math.cos(b), math.cos(a) * math.cos(b), math.sin(b)]); return o - R[:, 1] * aim(t) * K - f * dist(t), y, p


def here(t):
    """The same in the flower's own axes and units, for `worlds`: 4x4, columns x right, y ahead, z up (as wkit.pose)."""
    R, o = frame(t); pos, y, p = calm(t); m = np.asarray(eyes.matrix(pos, y, p, 0)); c = np.stack([m[:3, 0], -m[:3, 2], m[:3, 1]], 1); g = np.eye(4); g[:3, :3] = R.T @ c; g[:3, 3] = R.T @ (pos - o) / K; return g


def focus(t):
    """Metres of `worlds` to what we look at: the skin of the bud before us, then the middle of the flower."""
    return dist(t) / K - lerp(.40, -.05, smoother(F(2440), F(2508), t))


def fstop(t):
    """As if we stood close before a flower: what lies behind it goes soft. (Once worlds stand in its petals they must be sharp.) `time` divides by K: a flower K times as large needs an aperture K times as wide for the same picture."""
    return math.exp(float(np.interp(t * 60, *_STOP)))


_g = np.arange(2380, 2561.0); _k = eyes._pchip([2380, 2400, 2445, 2468, 2506, 2538, 2561], np.log([2.8 * K, 2.8 * K, 2.2, 2.2, 9.0, 22, 22])); _STOP = (_g, np.array([float(_k(f)) for f in _g]))


def turned(y, p, r):
    """3x3, columns right, ahead, up, as wkit.pose."""
    a, b, c = map(math.radians, (y, p, r)); ca, sa, cb, sb, cc, sc = math.cos(a), math.sin(a), math.cos(b), math.sin(b), math.cos(c), math.sin(c)
    return np.array([[ca, sa, 0], [-sa, ca, 0], [0, 0, 1.]]) @ np.array([[1, 0, 0], [0, cb, -sb], [0, sb, cb]]) @ np.array([[cc, 0, sc], [0, 1, 0], [-sc, 0, cc]])


COME = (2390, 2442)                                         # own frames in which the flight of `time` passes into the calm way before the flower


def eyes_in_time(t, old):
    """Our eyes in `time` from COME on: old = their own flight (pos, yaw, pitch, roll, width of view). Same breath of the head as in `worlds`."""
    w = smoother(F(COME[0]), F(COME[1]), t); pos, y, p = calm(t); L = eyes.life(t); P = np.asarray(old[0]) * (1 - w) + pos * w; B = turned(lerp(old[1], y, w), lerp(old[2], p, w), old[3] * (1 - w)); k = lerp(1, 1.5, w)
    M = B @ turned(k * L["yaw"], k * L["pitch"], L["roll"]); P = P + B @ L["pos"] * lerp(1, K, w); f = M[:, 1]; m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = M[:, 0], M[:, 2], -f, P
    return dict(pos=P, yaw=math.degrees(math.atan2(f[0], f[1])), pitch=math.degrees(math.asin(f[2])), m=m, hfov=lerp(old[4], 74, w), w=w)


def light(t):
    """What the lamps do. suns: of `time` (1 -> 0). day: ours, warm (0 -> 1), and the warm air round the flower. heart: the lamp inside it (W, in units of the flower)."""
    k = smoother(F(2436), F(2486), t); return dict(suns=1 - k, day=k, heart=lerp(6, 34, smoother(F(2424), F(2466), t)) * lerp(1, .32, smooth(F(2470), F(2530), t)), glow=lerp(.10, .27, smoother(F(2424), F(2490), t)) * lerp(1, .30, smooth(F(2552), F(2596), t)), shine=smoother(F(2446), F(2490), t))


if __name__ == "__main__":
    q = None
    for f in range(2396, 2570, 6):
        t = f / 60; g = here(t); p, y, pi = calm(t); ang = math.degrees(math.acos(np.clip(-g[1, 3] / np.linalg.norm(g[:3, 3]), -1, 1))); print(f, "in time", np.round(p, 1), f"yaw {y:.1f} pitch {pi:.1f}  in the flower", np.round(g[:3, 3], 2), f"beside its axis {ang:.0f} deg, G {growth(t):.2f}")
