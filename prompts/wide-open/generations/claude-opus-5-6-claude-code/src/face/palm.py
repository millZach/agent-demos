"""Where the palms of the stranger are, and their lines, from the joints of the hand at rest.   py/bin/python face/palm.py  ->  out/face/palm.npz (sit_handR, late_handL, ...: palm 0..1, crease 0..1 for every point)"""
import os, sys
HERE = "/root/work/wideopen"; sys.path[:0] = [f"{HERE}/face"]
import numpy as np
from man import MAN
from folds import normals

ss = lambda a, b, x: (lambda q: q * q * (3 - 2 * q))(np.clip((x - a) / (b - a), 0, 1))
# (along from the wrist, across towards the thumb) in mm: heart, head, life, a faint one up the middle
LINES = [(1., [(70, -58), (77, -42), (84, -22), (91, -6), (100, 3)]), (.9, [(79, 34), (75, 18), (67, 0), (57, -20), (46, -38)]), (1., [(78, 34), (71, 20), (58, 9), (42, 4), (26, 6), (10, 14)]), (.35, [(18, -8), (45, -10), (72, -9)]), (.6, [(-1, -30), (0, 0), (-1, 28)]), (.4, [(-8, -30), (-7, 0), (-8, 28)])]


def smoothline(P, n=60):
    P = np.array(P, float); t = np.linspace(0, len(P) - 1, n); i = np.clip(t.astype(int), 0, len(P) - 2); f = (t - i)[:, None]; g = np.gradient(P, axis=0); a, b, c, d = P[i], P[i + 1], g[i], g[i + 1]; return (2 * f ** 3 - 3 * f ** 2 + 1) * a + (f ** 3 - 2 * f ** 2 + f) * c + (3 * f ** 2 - 2 * f ** 3) * b + (f ** 3 - f ** 2) * d


out = {}
for scene, S in [(q, S) for q in ("sit", "late") for S in "RL"]:           # the hands of the two scenes have their own points
    D = np.load(f"{HERE}/out/face/man_{scene}.npz"); J = lambda n: np.asarray(MAN.J[n + S], float); R = D[f"hand{S}_r"].astype(float); F = D[f"hand{S}_f"].astype(np.int64); N = normals(R, F); w = J("hand"); d = J("f2a") - w; d /= np.linalg.norm(d); y = np.array([0, 1., 0]); y -= d * (y @ d); y /= np.linalg.norm(y); n = np.cross(d, y); n *= -np.sign(n[2]); q = R - w; u, v = q @ d * 1000, q @ y * 1000
    inner = ss(-.05, .55, N @ n); palm = inner * ss(-14, 10, u); crease = np.zeros(len(R))
    for k, L in LINES:
        L = smoothline(L); e = np.sqrt(((np.stack([u, v], 1)[:, None] - L[None]) ** 2).sum(2)); j = e.argmin(1); end = np.sin(np.pi * np.clip(j / 59 * .9 + .05, 0, 1)) ** .5; crease = np.maximum(crease, k * end * np.exp(-(e.min(1) / 1.5) ** 2) * inner)
    for i in range(1, 5):                                              # across every finger: where it leaves the palm, and at its two joints
        a, b, c = J(f"f{i}a"), J(f"f{i}b"), J(f"f{i}c"); g = c - a; L = np.linalg.norm(g); g /= L; o = R - a; s = o @ g; r = np.linalg.norm(o - s[:, None] * g, axis=1); own = r < .0125
        for at, k in ((.0205, .9), (np.linalg.norm(b - a), .8), (np.linalg.norm(b - a) + .0025, .5), (L, .7)):
            crease = np.maximum(crease, k * own * np.exp(-((s - at) / .0013) ** 2) * inner)
    out[f"{scene}_hand{S}"] = np.stack([palm, crease], 1).astype("f4"); print(scene, S, "palm", round(float((palm > .5).mean()), 2), "lines", round(float((crease > .4).mean()), 3), "u", u.min().round(), u.max().round(), "v", v.min().round(), v.max().round())
t = f"{HERE}/out/face/.palm.npz"; np.savez(t, **out); os.replace(t, f"{HERE}/out/face/palm.npz")
