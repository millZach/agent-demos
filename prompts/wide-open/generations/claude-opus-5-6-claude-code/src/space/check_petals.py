"""Numbers only: does an opened star grow through our arm? For every star near our hand: the frames in which its petals come inside the skin of forearm, sleeve or hand, and how deep (cm).   python space/check_petals.py [from to]"""
import sys, types, math, numpy as np
for m in ("bpy", "mathutils", "look", "parts", "spkit", "spsky_", "spearth"): sys.modules[m] = types.ModuleType(m)
sys.path[:0] = ["src", "space"]; sys.modules["spkit"].N = None
import sppath as P, scene as S, spflower as F
a, b = (int(v) for v in (sys.argv[1:3] or (2084, 2180))); shape = {}
def points(op, seed):
    k = (round(op * 25) / 25, seed % 7)
    if k not in shape: shape[k] = F._shape(k[0], k[1], 7, 5, F.RINGS)
    return shape[k]
W = [w for w in S.touched() + S.answering()]; hit = {}; near = {}
for f in range(a, b):
    t = f / 60; M = S.wrist(t); w0 = M[:3, 3]; sh = S.shoulder(t); el = (sh + w0) / 2 + M[:3, 0] * .06 - M[:3, 2] * .10; c = [(sh, .075), (el, .06), (w0, .036), (w0 + M[:3, 1] * .10, .035)]
    for i, w in enumerate(W):
        T, size, k = S.wake_pose(w, t)
        if size < .004 or np.linalg.norm(T[:3, 3] - w0) > .9: continue
        v = points(k, w["seed"]) * size @ T[:3, :3].T + T[:3, 3]; deep = 9
        for (p, r), (q, s) in zip(c, c[1:]):
            d = q - p; u = np.clip((v - p) @ d / (d @ d), 0, 1); deep = min(deep, float((np.linalg.norm(v - p - u[:, None] * d, axis=1) - (r + (s - r) * u)).min()))
        near[i] = min(near.get(i, 9), deep)
        if deep < 0: hit.setdefault(i, []).append((f, deep))
for i, h in sorted(hit.items(), key=lambda q: q[1][0]): w = W[i]; print(f"star {w['seed']:3d} opens {w['t']:.3f} s (frame {w['t'] * 60:.0f}), size {w['size']:.3f}: inside the arm {h[0][0]}-{h[-1][0]}, deepest {min(q[1] for q in h) * 100:.1f} cm at {min(h, key=lambda q: q[1])[0]}")
print("nearest others (cm):", ", ".join(f"{W[i]['seed']}: {d * 100:.1f}" for i, d in sorted(near.items(), key=lambda q: q[1]) if i not in hit)[:300])
