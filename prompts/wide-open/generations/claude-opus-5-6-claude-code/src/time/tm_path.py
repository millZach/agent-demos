"""Our flight through Time, 34.4 to 42.6 s, and the places everything stands. No Blender in here, only numpy.
World: metres, +z up, +y the way we fly in. path(t) gives the same dict as eyes.eye(t)."""
import math
import numpy as np
import clock, eyes
import os, sys
if os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "worlds") not in sys.path: sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "worlds"))
import bloom

T0, T1 = 34.4, 42.7
# the great vine's axis and the bud. Everything lies along one long climbing curve, so that our view hardly has to turn: giant tree on the left, the row of ourselves grows out of its crown and runs beside us towards the vine, the bud hangs in front of the vine
AXIS = np.array([4.0, 50.0]); BUD = np.array([13.37, 27.49, 38.73])

# where we are: t, x, y, z
PLACE = [
    (34.30, 0, -134, 0), (35.00, 0, -118, 0), (35.80, .8, -98, .4), (36.35, 1.8, -85.0, -.2), (36.70, 5.6, -76.5, -.4), (37.05, 11.6, -65.5, .5), (37.40, 16.6, -53.0, 3.2), (37.72, 18.5, -40.5, 7.2),
    (38.10, 17.6, -28.0, 11.8), (38.50, 15.6, -18.4, 15.1), (39.00, 13.8, -10.2, 17.5), (39.50, 13.0, -3.7, 19.8), (40.00, 13.1, 3.0, 23.2), (40.50, 13.7, 9.6, 27.7), (41.00, 14.2, 16.0, 32.6), 
    # to the bud: ever slower, so that it grows evenly before our eyes and never rushes at us
    (41.2, 14.19, 18.52, 34.48), (41.35, 14.12, 20.42, 35.87), (41.5, 13.99, 22.03, 37.02), (41.6, 13.91, 22.79, 37.54), (41.7, 13.84, 23.36, 37.93), (41.8, 13.79, 23.76, 38.19), (41.9, 13.76, 24.02, 38.37), (42.033, 13.73, 24.21, 38.49), (42.2, 13.73, 24.26, 38.52), (42.5, 13.73, 24.26, 38.52), (42.8, 13.73, 24.26, 38.52)]
# where we look: t, degrees to the right, up, roll, width of the view, sharp at
LOOK = [
    (34.30, 0, 0, 0, 76.2, 14), (35.00, 0, 0, 0, 77, 14), (35.80, -2.0, -.6, 1.5, 76, 12), (36.35, -10, -2.0, 0, 75, 9), (36.80, -20, 1.5, -2.5, 75, 9), (37.20, -26, 6, -3.5, 76, 20), (37.60, -28, 9, -3, 76, 22),
    (38.10, -29, 9, -2, 75, 11), (38.60, -28, 8, -1, 74, 6.5), (39.10, -25, 9, 0, 73, 6), (39.60, -20, 13, 0, 73, 7.5), (40.10, -14, 19, 0, 74, 18), (40.45, -8.5, 24, 0, 74, 22), (40.82, -5, 25.5, 0, 73, 15), (41.18, -4, 22, 0, 72, 9),
    (41.47, -3.5, 16.8, 0, 71, 5), (41.70, -3.2, 13.6, 0, 70.4, 3), (42.03, -3, 11.2, 0, 70, 1.8), (42.40, -3, 10.5, 0, 70, 1.3), (42.80, -3, 10.5, 0, 70, 1.0)]
RATE = 240
SOFT = .11                 # seconds: everything is blurred in time by this much, so no key is ever felt
_cache = {}


def _smooth(keys):
    """Catmull-Rom style tangents through uneven keys, then a soft blur in time."""
    k = np.array(keys, float); g = np.arange(T0 - .6, T1 + .6, 1 / RATE); tt = k[:, 0]; c = []; n = int(SOFT * RATE * 4); w = np.exp(-.5 * (np.arange(-n, n + 1) / RATE / SOFT) ** 2); w /= w.sum()
    for j in range(1, k.shape[1]):
        y = k[:, j]; m = np.gradient(y, tt); i = np.clip(np.searchsorted(tt, g, side="right") - 1, 0, len(tt) - 2); h = tt[i + 1] - tt[i]; s = (g - tt[i]) / h
        v = (2 * s**3 - 3 * s**2 + 1) * y[i] + (s**3 - 2 * s**2 + s) * h * m[i] + (3 * s**2 - 2 * s**3) * y[i + 1] + (s**3 - s**2) * h * m[i + 1]
        v = np.where(s < 0, y[i] + m[i] * (g - tt[i]), np.where(s > 1, y[i + 1] + m[i + 1] * (g - tt[i + 1]), v)); lo, hi = v[0] - (v[1] - v[0]) * np.arange(n, 0, -1), v[-1] + (v[-1] - v[-2]) * np.arange(1, n + 1); c.append(np.convolve(np.concatenate([lo, v, hi]), w, mode="valid"))
    return g, np.stack(c, 1)


def _curves():
    if "c" not in _cache: g, a = _smooth(PLACE); _, b = _smooth(LOOK); _cache["c"] = (g, np.concatenate([a, b], 1))
    return _cache["c"]


def raw(t):
    g, c = _curves(); return np.array([np.interp(t, g, c[:, j]) for j in range(c.shape[1])])


def path(t, old=False):
    p = raw(t); n = eyes.life(t); pos = p[:3] + n["pos"]; yaw, pitch, roll = p[3] + n["yaw"], p[4] + n["pitch"], p[5] + n["roll"]
    near = np.interp(t, [41.0, 41.2, 41.333, 41.467, 41.6, 41.733, 41.867, 42.0, 42.033], [30, 7.9, 5.95, 4.3, 3.0, 2.1, 1.45, 1.0, .9])        # how far the front petal of the bud is: at the end our eyes stay sharp on it
    out = dict(pos=pos, yaw=yaw, pitch=pitch, roll=roll, m=eyes.matrix(pos, yaw, pitch, roll), hfov=p[6], focus=max(.5, min(p[7], near)), fstop=2.8)
    if old or t * 60 <= bloom.COME[0]: return out
    # since 22 Dec, 21:45 (Zach): we never go into the bud. From 2390 on our way passes into the calm way before the flower that opens (worlds/bloom.py, the same in `worlds`)
    e = bloom.eyes_in_time(t, (p[:3], *p[3:7])); w = e.pop("w"); far = np.interp(t, [39.8, 40.7], [18, 14]); out.update(e, roll=0.0, focus=clock.lerp(min(p[7], far), bloom.focus(t) * bloom.K, w), fstop=clock.lerp(2.8, bloom.fstop(t) / bloom.K, w)); return out


# the row of ourselves runs beside our flight, on our left, a little below our eyes: the first of us where we are at PASS[0], the last at PASS[1]
PASS = (38.42, 40.02)


def row(u):
    """Feet of the one who stands at u (0 small child, 1 old age, also a little beyond)."""
    t = PASS[0] + (PASS[1] - PASS[0]) * np.interp(u, [-.2, 0, .5, 1, 1.2], [-.12, 0, .42, 1, 1.24]); a, b = raw(PASS[0])[:3], raw(PASS[1])[:3]; d = b - a; d[2] = 0; d /= np.linalg.norm(d); left = np.array([-d[1], d[0], 0]); return raw(t)[:3] + left * (3.5 + 1.1 * min(1, max(0, u))) + [0, 0, -.72 - .55 * min(1, max(0, u * 1.6)) + .10 * math.sin(u * 9)]


US = row(0.5)


if __name__ == "__main__":
    q = None
    for t in np.arange(34.4, 42.7, .1):
        e = path(t); v = 0 if q is None else np.linalg.norm(e["pos"] - q["pos"]) / .1; w = 0 if q is None else abs(e["yaw"] - q["yaw"]) / .1; print(f"{t:6.2f} pos {np.round(e['pos'], 1)} yaw {e['yaw']:6.1f} pitch {e['pitch']:5.1f} speed {v:5.1f} turn {w:5.0f}"); q = e
