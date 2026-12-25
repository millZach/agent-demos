"""The law of the film: time, sizes, positions, camera. Only the lead changes this file.
Units metres, z up, tree trunk on the z axis, viewer side of the final wide shot is -Y.
Film frame f = t * 60 (0 .. 3359). The 30 version uses the even frames. numpy only."""
import numpy as np
FPS = 60; T_END = 56.0; NF = 3360
LENS = 32.0; SENSOR = 36.0                       # full frame, 16:9
R = 0.8                                          # radius of a globe
WORLDS = ["ice", "harbour", "ginger", "desert", "train", "balloon", "moon"]
COL = dict(ice=(0.10, 0.80, 0.42), harbour=(1.0, 0.52, 0.12), ginger=(1.0, 0.07, 0.05), desert=(1.0, 0.27, 0.04),
           train=(1.0, 0.80, 0.55), balloon=(1.0, 0.25, 0.42), moon=(0.55, 0.74, 1.0))   # linear light colours
WARM = (1.0, 0.66, 0.34)
T_ON = [0.35, 5.2, 9.2, 13.2, 17.2, 21.2, 25.3]   # second at which the light of each world comes on
T_CLICK = 35.5; T_STAR = 36.0; T_BOTTOM = 43.0
Z0, DZ, DAZ = 5.0, 5.4, 18.0
def crown(z): return 14.6 * np.clip(1 - np.asarray(z, float) / 62.0, 0, 1) ** 0.86 + 0.35     # radius of the outline
def az(k): return np.radians(-90.0 - DAZ * (7 - k))
def out(a): return np.array([np.cos(a), np.sin(a), 0.0])
def side(a): return np.array([-np.sin(a), np.cos(a), 0.0])      # to the right on screen when looking at the tree
def globe(k): z = Z0 + DZ * k; return out(az(k)) * (crown(z + 1.2) + 0.55) + np.array([0, 0, z])
GLOBES = np.array([globe(k) for k in range(7)])
STAR = np.array([0.0, 0.0, 63.6]); STAR_R = 2.05
GAP = np.array([0.35, -(crown(33.0) + 0.2), 33.0])              # the empty hook
RIDGE_Y = -149.0; RIDGE_Z = 33.0                                # ground under the sleigh seat
FIGURE = np.array([-0.43, -148.76, RIDGE_Z]); EARTH = np.array([0.22, -148.05, 35.33]); EARTH_R = 0.06
def ground(x, y):
    """height of the snow: flat valley round the tree, ridge in front that falls 12 degrees towards the tree"""
    x = np.asarray(x, float); y = np.asarray(y, float); d = -y
    s = lambda a, b, v: (lambda u: u * u * (3 - 2 * u))(np.clip((v - a) / (b - a), 0, 1))
    ridge = 29.6 * s(70, 132, d) + np.clip(d - 132, 0, 17) * 0.2 + s(149, 175, d) * 2.0
    return ridge * (1 - 0.25 * s(40, 160, np.abs(x)))
D = 3.80                                          # camera to globe centre while we look at a world
def _keys():
    K = []                                        # time, camera, target
    def add(t, p, q): K.append((t, np.array(p, float), np.array(q, float)))
    for k in range(7):
        a, C, t = az(k), GLOBES[k], 4.0 * k; o, s, up = out(a), side(a), np.array([0, 0, 1.0])
        if k == 0: add(-1.0, C + o * (D - .5) - s * 1.1 - up * .75, C - up * .15 - s * .1)
        add(t + 0.55, C + o * (D - .22) - s * .50 - up * .42, C + up * .02)
        add(t + 2.55, C + o * (D - .62) + s * .40 + up * .30, C + up * .05)
        if k < 6:                                  # half way: far enough out that both globes are in the picture
            n = GLOBES[k + 1]; m = (C + n) / 2; am = az(k + .5)
            add(t + 3.52, out(am) * (np.hypot(m[0], m[1]) + 10.6) + up * m[2], m)
    add(27.6, out(az(6.35)) * 15.5 + up * 44.5, (0, 0, 49.5)); add(29.4, out(az(6.75)) * 13.0 + up * 56.0, (0, 0, 61.0))
    add(31.2, STAR + (0.3, -7.9, -1.0), STAR + (0, 0, -.05)); add(35.5, STAR + (0, -5.7, 0.14), STAR + (0, 0, .13))
    add(36.5, STAR + (0, -6.2, .20), STAR + (0, 0, 0))
    add(38.6, (1.5, -34, 61.5), (0, 0, 57.0)); add(41.0, (4.4, -84, 50.0), (0, 0, 41.5)); add(43.0, (3.4, -121, 39.6), (0, 0, 29.5))
    add(44.9, (2.15, -137.2, 34.35), (.05, 0, 24.6)); add(46.8, (1.25, -145.6, 35.25), (.1, 0, 25.2)); add(48.6, (.62, -150.3, 35.95), (.1, 0, 28.6)); add(50.4, (.36, -150.95, 35.60), (.1, 0, 31.6))
    add(55.0, (.24, -148.70, 35.352), (.235, 0, 32.95)); add(58.0, (.235, -148.62, 35.35), (.235, 0, 32.95))
    return K
KEYS = _keys()
def _smooth(times, pts, t, sig):
    """broken line through the keys, softened over time: never overshoots, speed and direction change gently"""
    dt = 1 / 240; g = np.arange(-3, 62, dt); P = np.stack([np.interp(g, times, pts[:, i]) for i in range(3)], 1)
    for s in sig:
        n = int(4 * s / dt); w = np.exp(-.5 * (np.arange(-n, n + 1) * dt / s) ** 2); w /= w.sum()
        P = np.stack([np.convolve(np.pad(P[:, i], n, mode="edge"), w, "valid") for i in range(3)], 1)
    return np.stack([np.interp(t, g, P[:, i]) for i in range(3)], -1)
_t = np.array([k[0] for k in KEYS]); _p = np.stack([k[1] for k in KEYS]); _q = np.stack([k[2] for k in KEYS])
_F = np.arange(-8, NF + 8) / FPS; CAM = _smooth(_t, _p, _F, (.42,)); AIM = _smooth(_t, _q, _F, (.40,))
def camera(f): i = np.clip(np.asarray(f) + 8, 0, len(_F) - 1); return CAM[i], AIM[i]
def look(p, q):
    """3x3 rotation of a Blender camera at p looking at q, no roll"""
    z = p - q; z = z / np.linalg.norm(z); x = np.cross([0, 0, 1.0], z); x /= np.linalg.norm(x); return np.stack([x, np.cross(z, x), z], 1)
def project(f, X, w=2560, h=1440):
    p, q = camera(f); M = look(p, q); v = (np.asarray(X, float) - p) @ M; s = LENS / SENSOR * w
    return np.stack([w / 2 + s * v[..., 0] / -v[..., 2], h / 2 - s * v[..., 1] / -v[..., 2], -v[..., 2]], -1)
if __name__ == "__main__":
    v = np.linalg.norm(np.diff(CAM, axis=0), axis=1) * FPS; M = [look(*camera(f)) for f in range(NF)]
    w = np.array([np.degrees(np.arccos(np.clip((np.trace(M[i].T @ M[i + 1]) - 1) / 2, -1, 1))) * FPS for i in range(NF - 1)])
    print("second  speed m/s  turn deg/s | globe on screen: x y (0..1) and height share"); gap = []; both = [0] * 7
    for f in range(0, NF):
        t = f / 60; row = []; vis = []
        for k in range(8):
            x, y, d = project(f, GLOBES[k] if k < 7 else STAR); r = (R if k < 7 else 1.6) / d * LENS / SENSOR * 16 / 9 * 1440
            if d > .5 and -r*.4 < x < 2560 + r*.4 and -r*.4 < y < 1440 + r*.4 and d < 40: vis.append(k); row.append(f"{(WORLDS + ['star'])[k]} {x/2560:.2f} {y/1440:.2f} {2*r/1440:.2f}")
        if t < 36 and not vis: gap.append(t)
        for k in range(7): both[k] += (k in vis and k + 1 in vis)
        if f % 30 == 0: print(f"{t:5.1f} {v[f+8]:7.2f} {w[min(f, NF-2)]:7.1f} | " + "; ".join(row))
    print("nothing in the picture at", gap[:1], gap[-1:], len(gap), " both globes together, pictures:", both, " fastest turn", w.max().round(1), "at", w.argmax() / 60)
