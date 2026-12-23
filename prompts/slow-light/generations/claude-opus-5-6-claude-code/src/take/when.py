"""What is in the picture when? The table NEED in take/film.py comes from here; run it again after changing the path.  System Python:  python take/when.py
A job loads only what its stretch of the take shows. Half a second is added on both sides."""
import math, pathlib, sys
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parent / "src")]; import path, plan, bones, cast
TS = np.arange(0, 25, 1 / 15)
def inside(P, t, m=1.12):
    """Which places are in the picture, or up to m times as far from its middle as its edge."""
    M = path.matrix(t); q = (np.atleast_2d(P) - M[:3, 3]) @ M[:3, :3]; z = -q[:, 2]; ok = z > .03; z = np.where(ok, z, 1); return ok & (np.abs(q[:, 0] / z) < m) & (np.abs(q[:, 1] / z) < m * .5625)
def runs(F, pad=.5):
    o = []
    for t, f in zip(TS, F):
        if f and o and t - o[-1][1] <= 1.0: o[-1][1] = t
        elif f: o.append([t, t])
    return "  ".join(f"{max(a - pad, 0):.2f} to {min(b + pad, 25):.2f}" for a, b in o) or "never"
if __name__ == "__main__":
    B = bones.Bones(); N = list(bones.NAMES); ix = {n: i for i, n in enumerate(N)}; arm = {s: [n for n in N if n[-2:] == "_" + s and n.startswith(("arm", "fore", "hand", "f1", "f2", "t1", "t2"))] for s in "RL"}; rest = [n for n in N if n.startswith(("hips", "spine", "chest", "clav", "thigh", "shank", "meta", "toes"))]; got = {}
    for t in TS:
        M = B.at(B.moments(t, "seen")); P = lambda names: np.array([M[ix[n]][:3, 3] for n in names])
        for s in "RL": got.setdefault("hand_" + s, []).append(inside(P([n for n in arm[s] if not n.startswith(("arm", "fore"))]), t).any()); got.setdefault("arm_" + s, []).append(inside(P([n for n in arm[s] if n.startswith(("arm", "fore"))]), t, 1.3).any())
        got.setdefault("legs and trunk", []).append(inside(P(rest), t, 1.25).any())
    for k, v in got.items(): print(f"{k:15s}", runs(v))
    box = np.array([(x, y, z) for x in np.linspace(-2.1, 2.1, 5) for y in np.linspace(-3.4, 3.8, 7) for z in np.linspace(0, 9.2, 8)])
    for n in cast.GIANTS:
        x, y, h = cast.place(n); a = math.radians(h); s = cast.GIANTS[n]["size"]; W = np.stack([x + s * (box[:, 0] * math.cos(a) + box[:, 1] * math.sin(a)), y + s * (-box[:, 0] * math.sin(a) + box[:, 1] * math.cos(a)), -6 + s * box[:, 2]], 1); print(f"giant {n:9s}", runs([inside(W, t, 1.02).any() for t in TS]))
