"""The Bloom: what the turntable, the shutter and the camera do on every frame. 20 s loop, 60 fps.
The flower is one rigid object. Petal i sits at angle i * PHI. Turning it by exactly -PHI between two pictures puts petal i+1 where petal i was,
so every petal seems to slide one place outward: it blooms. Turning by -(360-PHI), the same way but faster, makes it swallow itself."""
import math
import numpy as np
FPS = 60; N = 1200; PHI = 180 * (3 - math.sqrt(5))          # 137.5077...
def ease(x): x = np.clip(x, 0, 1); return x * x * x * (x * (6 * x - 15) + 10)
def smooth(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def track(t, keys, f=smooth):
    """Eased value through (time, value) keys."""
    out = np.full_like(t, keys[0][1], float)
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]): out = np.where(t >= t0, v0 + (v1 - v0) * f((t - t0) / (t1 - t0)), out)
    return out
T = np.arange(N) / FPS
# degrees turned from frame k to k+1 (all negative: one spin direction for the whole film)
SPIN = -track(T, [(0, PHI), (7.7, PHI), (9.0, PHI - 16), (11.0, 0), (12.5, 0), (13.9, 360 - PHI), (17.75, 360 - PHI), (18.75, PHI), (20, PHI)])
SWIRL = track(T, [(0, 0), (1.6, 0), (3.2, .34), (4.8, -.34), (6.6, 0), (14.3, 0), (15.6, -.42), (17.2, 0)])   # a hair off the exact angle: the bloom twists
STEP = SPIN + SWIRL
STILL = (T >= 11.0) & (T < 12.5)
# close the loop exactly: hide the remainder in the fast blurred part of the slow-down and speed-up
w = np.where((T > 9.0) & (T < 10.6), np.sin(np.pi * np.clip((T - 9.0) / 1.6, 0, 1)) ** 2, 0); rest = (STEP.sum() + 180) % 360 - 180; STEP = STEP - w / w.sum() * rest
ANGLE = np.concatenate([[0], np.cumsum(STEP)])               # ANGLE[N] is a whole number of turns
# share of the frame time the shutter is open: 0 = strobe-sharp, 1 = open all the way
SHUTTER = track(T, [(0, 0), (8.0, 0), (9.0, .9), (10.0, .9), (10.9, .5), (12.9, .5), (13.3, .9), (13.75, .9), (14.1, 0), (17.55, 0), (18.0, .9), (18.45, .9), (18.95, 0)])
# camera: elevation above the table, distance, sideways angle, look-at height, look-at shift (toward camera), lens f-stop
CAM = dict(      # tall 9:16 framing: steeper angles, so the round flower fills the height; it bleeds off the sides in the close parts
    el=[(0, 57), (5.2, 41), (8.6, 48), (11.6, 31), (12.7, 34), (15.2, 86), (17.0, 86), (20, 57)],
    di=[(0, 12.2), (5.2, 7.8), (8.6, 13.4), (12.2, 13.7), (12.8, 13.7), (15.0, 13.6), (17.4, 6.4), (18.8, 11.2), (20, 12.2)],
    az=[(0, 0), (5.2, -16), (8.6, 0), (12.6, 20), (15.2, 0), (20, 0)],
    lz=[(0, .20), (5.2, .42), (8.6, .16), (12.2, .08), (15.2, .3), (20, .20)],
    sh=[(0, .05), (5.2, .45), (8.6, .05), (12.2, .10), (15.2, 0), (17.4, 0), (20, .05)],
    fs=[(0, 9), (5.2, 6), (8.6, 9), (12.2, 8), (15.2, 9), (20, 9)])
def periodic(keys):
    """Smooth through the keys without stopping at each one (Catmull-Rom), and the end flows into the start."""
    t = np.array([k[0] for k in keys[:-1]], float); v = np.array([k[1] for k in keys[:-1]], float); n = len(t); D = 20.0
    tt = np.concatenate([t - D, t, t + D]); vv = np.tile(v, 3); m = np.zeros_like(vv)
    for i in range(1, len(tt) - 1):
        a, b = (vv[i] - vv[i - 1]) / (tt[i] - tt[i - 1]), (vv[i + 1] - vv[i]) / (tt[i + 1] - tt[i])
        m[i] = 0 if a * b <= 0 else 2 * a * b / (a + b)      # no overshoot
    k = np.clip(np.searchsorted(tt, T, 'right') - 1, 0, len(tt) - 2); h = tt[k + 1] - tt[k]; x = (T - tt[k]) / h
    return (2*x**3 - 3*x**2 + 1) * vv[k] + (x**3 - 2*x**2 + x) * h * m[k] + (-2*x**3 + 3*x**2) * vv[k + 1] + (x**3 - x**2) * h * m[k + 1]
C = {k: periodic(v) for k, v in CAM.items()}
if __name__ == '__main__':
    print('turns', ANGLE[-1] / 360, 'remainder hidden', round(float(rest), 2), 'max change of step per frame', np.abs(np.diff(STEP)).max())
    for t in range(0, 20): k = t * 60; print(t, f'step {STEP[k]:8.2f} shutter {SHUTTER[k]:.2f} el {C["el"][k]:.0f} dist {C["di"][k]:.2f} az {C["az"][k]:.0f}')
