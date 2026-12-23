"""Sets the beard tufts at our ledge back on the rock after a change of the cliff's face, without scattering any plant anew.
  python far/reseat.py IN.npz OUT.npz       (system Python, on the farm; both may be tex/plants.npz)
Only tufts whose root is more than 3 cm off the present rock move, by the rule of plants/place.py: to the outermost point just under the edge (the low ones: near their old height). Everything else is copied bit for bit. A second run changes nothing."""
import os, pathlib, sys
import numpy as np
from scipy.spatial import cKDTree
ROOT = pathlib.Path(__file__).resolve().parent.parent
def rock(): z = np.load(ROOT / "tex/mesh_walls_1.npz"); return np.concatenate([z[f"co{j}"].reshape(-1, 3) for j in range(int(z["nl"]))]).astype(float)
def reseat(d, P):
    a, turn = d["tuft_at"].astype(float).copy(), d["tuft_turn"].astype(float); off = cKDTree(P).query(a)[0]; go = np.flatnonzero((off > .03) & (off < .60)); flat = cKDTree(P[:, :2]); left = []
    for i in go:
        n = np.array([np.cos(turn[i] + np.pi / 2), np.sin(turn[i] + np.pi / 2)]); t = np.array([-n[1], n[0]]); q = P[flat.query_ball_point(a[i, :2], .75)]; r = q[:, :2] - a[i, :2]; low = a[i, 2] <= -.62; z0, z1 = (a[i, 2] - .22, min(a[i, 2] + .22, -.05)) if low else (-.62, -.05)
        for w in (.03, .06):
            m = np.flatnonzero((np.abs(r @ t) < w) & (q[:, 2] > z0) & (q[:, 2] < z1))
            if len(m): break
        else: left.append(int(i)); continue
        k = m[np.argmax(r[m] @ n + .10 * q[m, 2])]; a[i] = q[k] + [*(n * .012), 0]
    d = dict(d); d["tuft_at"] = a.astype(d["tuft_at"].dtype); return d, go, off, left
if __name__ == "__main__":
    src = np.load(sys.argv[1]); old = {k: src[k] for k in src.files}; P = rock(); new, go, off, left = reseat(old, P); mv = np.linalg.norm(new["tuft_at"].astype(float) - old["tuft_at"].astype(float), axis=1); now = cKDTree(P).query(new["tuft_at"].astype(float))[0]
    print(f"{len(off)} tufts, {len(go)} were off the rock (up to {off[go].max() * 100 if len(go) else 0:.0f} cm); moved {int((mv > 0).sum())}, by {np.median(mv[mv > 0]) * 100 if (mv > 0).any() else 0:.0f} cm in the middle, {mv.max() * 100:.0f} at most; off the rock now: {int(((now > .03) & (now < .6)).sum())}; no rock found for {left}")
    same = all(np.array_equal(new[k], old[k]) for k in old if k != "tuft_at"); assert same; out = pathlib.Path(sys.argv[2]); g = out.with_name("." + out.stem + ".new.npz"); np.savez_compressed(g, **new) if pathlib.Path(sys.argv[1]).stat().st_size < .8 * sum(v.nbytes for v in old.values()) else np.savez(g, **new); os.replace(g, out); print("saved", out, out.stat().st_size, "from", pathlib.Path(sys.argv[1]).stat().st_size, "everything else the same:", same)
