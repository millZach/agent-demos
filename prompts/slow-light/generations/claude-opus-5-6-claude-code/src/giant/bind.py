"""What the film needs to move a body, worked out beforehand (needs scipy, so not in Blender).  python giant/bind.py near mid far      -> giant/cache/bind_<level>.npz
idx, wt (n, 20): the own time of a point is a mean of the times of 20 points of the cage; the cage is the far body. Exact for times that change evenly from place to place.
rib, belly, along, front, foot, footw, footc: where breath, the sway of the belly, a swallowed lump and the spreading of the toes act."""
import pathlib, sys, time
import numpy as np
from scipy.spatial import cKDTree
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent; sys.path[:0] = [str(HERE), str(ROOT)]
from sculpt import smooth
from reacher import Reacher, POLL, FH, UH, X, H, LEGS
FEET = ("FL", "FR", "HL", "HR")
def spread(P, C, k=20):
    """Moving least squares: weights of the k nearest cage points that give back every even field."""
    d, i = cKDTree(C).query(P, k=k + 1, workers=-1); r = d[:, -1:] * 1.0001 + 1e-9; q = (1 - d[:, :k] / r) ** 2 + 1e-9; i = i[:, :k]; D = (C[i] - P[:, None]) / r[..., None]; A = np.concatenate([np.ones(D.shape[:2] + (1,)), D], 2); G = np.einsum("nk,nka,nkb->nab", q, A, A); t = np.trace(G, axis1=1, axis2=2); G[:, [1, 2, 3], [1, 2, 3]] += .00015 * t[:, None]; e = np.zeros((len(P), 4, 1)); e[:, 0] = 1
    a = np.linalg.solve(G, e)[:, :, 0]; w = q * np.einsum("nka,na->nk", A, a); return i.astype(np.int16), (w / w.sum(1, keepdims=True)).astype(np.float32)
def bind(level, R, C):
    t0 = time.time(); z = np.load(HERE / "cache" / f"body_{level}.npz"); names = [str(b) for b in z["bones"]]; V, N, W, w = z["V"].astype(float), z["N"].astype(float), z["W"].astype(int), z["w"].astype(float); g = lambda *n: sum((w * (W == names.index(i))).sum(1) for i in n); y, h = V[:, 1], V[:, 2]
    P = [spread(c, C) for c in np.array_split(V, max(len(V) // 60000, 1))]; i, wt = np.concatenate([a for a, _ in P]), np.concatenate([b for _, b in P]); tr = g("root", "loin", "chest")
    J = np.array([R.rig.b[n]["head"] for n in R.neck] + [R.rig.b["head"]["head"]]); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(J, axis=0), axis=1))]; t = np.linspace(0, 1, 240); Q = np.stack([np.interp(t * L[-1], L, J[:, c]) for c in range(3)], 1); d, j = cKDTree(Q).query(V, workers=-1); T = np.gradient(Q, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; n = np.cross(T, (1, 0, 0)); n = np.where((n @ (0, 1, -.3))[:, None] > 0, n, -n)
    f = np.stack([g("foot" + q, "toes" + q) for q in FEET], 1); foot = np.where(f.max(1) > .04, f.argmax(1), -1).astype(np.int8); c = np.array([(LEGS[q[0]]["ankle"][0] * (-1 if q[1] == "L" else 1), LEGS[q[0]]["ankle"][1] + .10) for q in FEET])
    o = dict(idx=i, wt=wt, rib=tr * np.exp(-((y - .3) / 1.3) ** 2) * smooth((h - 2.4) / .5) * np.abs(N[:, 0]), belly=tr * smooth((3.7 - h) / 1.2) * np.exp(-((y + .1) / 1.25) ** 2), along=t[j], front=g(*R.neck) * smooth(((V - Q[j]) * n[j]).sum(1) / np.maximum(d, .05) * 1.6 - .5), footw=f.max(1) * smooth((.62 - h) / .5)); o = {k: v.astype(np.float32) if v.dtype == float else v for k, v in o.items()}; o.update(foot=foot, footc=c, poll=POLL, fh=FH, uh=UH, ear=H(.27, .10, .055), points=np.array(len(V)))
    e = np.abs((C[i] * wt[..., None]).sum(1) - V).max(); f = HERE / "cache" / f"bind_{level}.npz"; np.savez(f.with_name("tmp_" + f.name), **o); f.with_name("tmp_" + f.name).replace(f); print(f"{f.name} {len(V)} points, places come back within {100 * e:.1f} cm, largest weight {np.abs(wt).max():.2f}, {time.time() - t0:.0f} s", flush=True)
if __name__ == "__main__":
    R = Reacher(); C = np.load(HERE / "cache" / "body_far.npz")["V"].astype(float); [bind(l, R, C) for l in sys.argv[1:] or ("near", "mid", "far")]
