"""If our head leaned a little to one side while we go down past the rock at 9.3 s: how far would the nearest rock be, and how much of the view would it cover?   python take/lean.py ../film"""
import pathlib, sys, itertools
import numpy as np
from concurrent.futures import ProcessPoolExecutor
R = pathlib.Path(sys.argv[1]).resolve(); sys.path[:0] = [str(R / "take"), str(R / "src")]; import path
z = np.load(R / "tex" / "walk_gap.npz"); P = np.concatenate([z[k].reshape(-1, 3).astype("f4") for k in z.files if k.endswith("/co")]); T = np.arange(8.4, 10.4, 1 / 30); E = np.array([path.eye(t)[0] for t in T]); M = np.array([np.asarray(path.matrix(t), float)[:3, :3] for t in T]); P = P[(np.abs(P[:, None] - E[None, ::6]).max(2) < 2.2).any(1)]
def bump(mid, half): u = np.clip(1 - np.abs(T - mid) / half, 0, 1); return u * u * u * (u * (6 * u - 15) + 10)
def one(a):
    dx, dy, dz, mid, half = a; w = bump(mid, half); e = E + w[:, None] * np.array([dx, dy, dz]); near, cover = [], []
    for i in range(len(T)):
        d = P - e[i]; r = np.linalg.norm(d, axis=1); near.append(r.min()); q = d[r < 1.2] @ M[i]; q = q[-q[:, 2] > .02]; u, v = q[:, 0] / -q[:, 2], q[:, 1] / -q[:, 2]; ok = (abs(u) < 1) & (abs(v) < .5625); g = np.zeros((27, 48), bool); g[((v[ok] + .5625) / 1.125 * 27).astype(int).clip(0, 26), ((u[ok] + 1) / 2 * 48).astype(int).clip(0, 47)] = True; cover.append(g.mean() * 100)
    v = np.diff(w) * 30; return a, min(near), T[int(np.argmin(near))], max(cover), T[int(np.argmax(cover))], np.abs(np.diff(v)).max() * 30 * np.linalg.norm((dx, dy, dz)), np.abs(v).max() * np.linalg.norm((dx, dy, dz))
if __name__ == "__main__":
    C = [(0, 0, 0, 9.35, .9)] + [(dx, dy, dz, mid, half) for dx, dy, dz in itertools.product((-.15, -.25, -.35, -.45), (0, -.15), (0, .1)) for mid, half in ((9.3, .9), (9.3, 1.2))]
    with ProcessPoolExecutor(40) as ex: S = list(ex.map(one, C))
    print("way of the eye at 9.3 s:", np.round(E[27], 2), "right is", np.round(M[27][:, 0], 2)); [print(f"lean ({a[0]:+.2f}, {a[1]:+.2f}, {a[2]:+.2f}) m around {a[3]} s, {2 * a[4]:.1f} s long: nearest rock {n:.2f} m at {tn:.2f} s, covers up to {c:.0f} % at {tc:.2f} s; sideways at most {v:.2f} m/s, pull {g:.1f} m/s2") for a, n, tn, c, tc, g, v in [S[0]] + sorted(S[1:], key=lambda s: -s[1])[:22]]
