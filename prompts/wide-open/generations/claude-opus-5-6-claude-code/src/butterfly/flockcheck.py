"""Numbers on the flock, no Blender: python butterfly/flockcheck.py. In view, nearest, share of the picture covered, sightlines to faces crossed, share that shows its blue side, speed."""
import math, os, sys, types
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, os.path.join(os.path.dirname(H), "src")]
if "bpy" not in sys.modules:
    sys.modules["bpy"] = types.ModuleType("bpy"); sys.modules["bpy"].types = types.SimpleNamespace(NodeSocket=object)
import numpy as np, eyes, flock
P, A, U, ph, g, sz = flock.paths(int(sys.argv[1]) if len(sys.argv) > 1 else 3000); v = np.linalg.norm(np.diff(P, axis=1), axis=2) * flock.RATE; al = sz[:, 1:] > 0; print("speed m/s, 50 / 99 / 99.9 / 100 %:", np.percentile(v[al], [50, 99, 99.9, 100]).round(1))
ph2 = 2 * math.pi * ph; phi = np.radians((13 + 50 * np.cos(ph2 - .3 * np.sin(ph2))) * (1 - g) + 9 * g)
for t in (58.1, 58.25, 58.4, 58.5, 58.6, 58.83, 59.0, 59.33, 59.6, 60, 60.5, 61, 61.6, 62.2, 63, 64):
    k = int(round((t - flock.T0) * flock.RATE)) + 1; e = eyes.eye(t); m = np.linalg.inv(e["m"]); q = (m[:3, :3] @ P[:, k].T).T + m[:3, 3]; h = math.tan(math.radians(e["hfov"] / 2)); d = -q[:, 2]; vis = (sz[:, k] > 0) & (d > .02) & (np.abs(q[:, 0]) < d * h * 1.04) & (np.abs(q[:, 1]) < d * h * .5625 * 1.06); r = np.linalg.norm(q, axis=1)
    b = U[:, k] - A[:, k] * np.sum(U[:, k] * A[:, k], 1)[:, None]; b /= np.linalg.norm(b, axis=1)[:, None]; x = np.cross(A[:, k], b); eye = flock.EYE - P[:, k]; eye /= np.linalg.norm(eye, axis=1)[:, None]; area = .0052 * sz[:, k]**2; face = []
    for sg in (1, -1):
        n = b * np.cos(phi[:, k])[:, None] - sg * x * np.sin(phi[:, k])[:, None]; face.append(np.sum(n * eye, 1))
    face = np.array(face); seen = np.abs(face) * area; cover = (seen.sum(0) / np.maximum(d, .05)**2 / (4 * h * h * .5625))[vis].sum(); blue = (seen * (face > 0))[:, vis].sum() / max(seen[:, vis].sum(), 1e-9); mid = vis & (np.abs(q[:, 0]) < d * h * .5) & (np.abs(q[:, 1]) < d * h * .33); hit = 0
    for f in flock.FACES:
        f = np.array(f) - flock.EYE; L = np.linalg.norm(f); s = P[:, k] - flock.EYE; pr = s @ (f / L); hit += int(((np.linalg.norm(s - pr[:, None] * f / L, axis=1) < .13 * pr / L + .03) & (pr > .1) & (pr < L) & (sz[:, k] > 0)).sum())
    print(f"{t:6.2f} f{round(t * 60)}  in view {vis.sum():5d}, under 3 m {(vis & (r < 3)).sum():4d}  nearest in the middle {r[mid].min() if mid.any() else 9:5.2f} m, anywhere {r[vis].min() if vis.any() else 9:5.2f}  picture covered {cover * 100:5.1f} %  blue side {blue * 100:3.0f} %  on the 9 faces {hit}")
