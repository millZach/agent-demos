"""The law of the film: time, sizes, positions, camera. Only the lead changes this file.
Units metres, z up, tree trunk on the z axis, viewer side of the final wide shot is -Y.
Film frame f = t * 60 (0 .. 3599). The 30 version uses the even frames. numpy only."""
import numpy as np
FPS = 60; T_END = 60.0; NF = 3600
LENS = 32.0; SENSOR = 36.0                       # full frame, 16:9
R = 0.8                                          # radius of a globe
WORLDS = ["ice", "harbour", "ginger", "desert", "train", "balloon", "lagoon", "workshop", "carousel", "moon"]; NW = len(WORLDS)
COL = dict(ice=(0.10, 0.80, 0.42), harbour=(1.0, 0.52, 0.12), ginger=(1.0, 0.07, 0.05), desert=(1.0, 0.27, 0.04),
           train=(1.0, 0.80, 0.55), balloon=(1.0, 0.25, 0.42), lagoon=(0.03, 0.70, 0.95), workshop=(1.0, 0.70, 0.05), carousel=(0.50, 0.10, 1.0), moon=(0.55, 0.74, 1.0))   # linear light colours
WARM = (1.0, 0.66, 0.34)
T_ON = [0.35, 5.2, 9.2, 13.2, 17.2, 21.2, 25.2, 29.2, 33.2, 37.3]   # second at which the light of each world comes on
LATER = 9.5                                      # everything from the star on was built for a film that was 9.5 s shorter there
T_CLICK = 35.5 + LATER; T_STAR = 36.0 + LATER; T_BOTTOM = 43.0 + LATER
SHIFT = dict(moon=720, star=570, ridge=570)      # pictures by which a finished file runs later than the clock it was built with
Z0, DZ = 5.0, 5.4; AZ = [-216, -198, -180, -162, -144, -126, -114, -104, -96, -90]     # degrees round the trunk: the last ones hang nearly above each other on the side of the final view
def crown(z): return 14.6 * np.clip(1 - np.asarray(z, float) / 62.0, 0, 1) ** 0.86 + 0.35     # radius of the outline
def az(k): return np.radians(np.interp(k, range(len(AZ)), AZ))
def out(a): return np.array([np.cos(a), np.sin(a), 0.0])
def side(a): return np.array([-np.sin(a), np.cos(a), 0.0])      # to the right on screen when looking at the tree
def globe(k): z = Z0 + DZ * k; return out(az(k)) * (crown(z + 1.2) + 0.55) + np.array([0, 0, z])
GLOBES = np.array([globe(k) for k in range(NW)])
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
    for k in range(NW):
        a, C, t = az(k), GLOBES[k], 4.0 * k; o, s, up = out(a), side(a), np.array([0, 0, 1.0])
        if k == 0: add(-1.0, C + o * (D - .5) - s * 1.1 - up * .75, C - up * .15 - s * .1)
        add(t + 0.55, C + o * (D - .22) - s * .50 - up * .42, C + up * .02)
        add(t + 2.55, C + o * (D - .62) + s * .40 + up * .30, C + up * .05)
        if k < NW - 1:                                  # half way: far enough out that both globes are in the picture
            n = GLOBES[k + 1]; m = (C + n) / 2; am = az(k + .5)
            add(t + 3.52, out(am) * (np.hypot(m[0], m[1]) + 10.6) + up * m[2], m)
    L = LATER
    add(31.3 + L, STAR + (0.3, -7.9, -1.0), STAR + (0, 0, -.05)); add(35.5 + L, STAR + (0, -6.15, 0.27), STAR + (0, 0, .26))          # closest, and the whole star with its snow is still in the picture
    add(36.5 + L, STAR + (0, -6.8, .30), STAR + (0, 0, .10))
    add(38.6 + L, (1.5, -34, 61.5), (0, 0, 57.0)); add(41.0 + L, (4.4, -84, 50.0), (0, 0, 41.5)); add(43.0 + L, (3.4, -121, 39.6), (0, 0, 29.5))
    # back over the antlers and past the sleigh, until his back is in front of us; then only a slow drift to the end
    add(53.7, (2.55, -136.6, 34.50), (.05, 0, 24.8)); add(54.9, (1.90, -145.2, 35.30), (.1, 0, 25.4)); add(56.1, (1.30, -151.0, 36.00), (.1, 0, 27.4)); add(57.3, (1.02, -153.1, 36.10), (.1, 0, 28.7)); add(60.3, (.94, -154.85, 36.15), (.1, 0, 26.1)); add(64.5, (.88, -156.6, 36.20), (.1, 0, 24.6))
    return K
KEYS = _keys()
def _smooth(times, pts, t, sig):
    """broken line through the keys, softened over time: never overshoots, speed and direction change gently"""
    dt = 1 / 240; g = np.arange(-3, 66, dt); P = np.stack([np.interp(g, times, pts[:, i]) for i in range(3)], 1)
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
    print("second  speed m/s  turn deg/s | globe on screen: x y (0..1) and height share"); gap = []; both = [0] * NW
    for f in range(0, NF):
        t = f / 60; row = []; vis = []
        for k in range(NW + 1):
            x, y, d = project(f, GLOBES[k] if k < NW else STAR); r = (R if k < NW else 1.6) / d * LENS / SENSOR * 16 / 9 * 1440
            if d > .5 and -r*.4 < x < 2560 + r*.4 and -r*.4 < y < 1440 + r*.4 and d < 40: vis.append(k); row.append(f"{(WORLDS + ['star'])[k]} {x/2560:.2f} {y/1440:.2f} {2*r/1440:.2f}")
        if t < T_STAR and not vis: gap.append(t)
        for k in range(NW): both[k] += (k in vis and k + 1 in vis)
        if f % 30 == 0: print(f"{t:5.1f} {v[f+8]:7.2f} {w[min(f, NF-2)]:7.1f} | " + "; ".join(row))
    print("nothing in the picture at", gap[:1], gap[-1:], len(gap), " both globes together, pictures:", both, " fastest turn", w.max().round(1), "at", w.argmax() / 60)
