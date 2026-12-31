"""What of neck and shirt can ever be seen: everything the hoodie covers in all pictures is left out (no skin, nothing that can come through).
  ./W -p -m 2 -t 2 src/woman/takemask.py take   -> cache/woman/take/mask_<name>.npy (for every point of the coarse net: metres above the seam of the collar in its best picture; -9 = never inside the opening)"""
import os, sys, time
sys.path.insert(0, "/root/worlds/src")
from woman import env
import numpy as np
from woman import take, pose
D = f"{env.CACHE}/take"; NB = 72


def fr(R, p): m = np.eye(4); m[:3, :3] = R; m[:3, 3] = p; return m


def ring(H, n):
    """points of the seam between hood and body"""
    nm = [str(a) for a in H["names"]]; F = H["f"]; pan = H["c"][:, 0, 5].astype(int); hoodp, bodyp = np.zeros(n, bool), np.zeros(n, bool); hoodp[F[np.isin(pan, [nm.index(x) for x in ("OR", "OL")])].ravel()] = 1; bodyp[F[np.isin(pan, [nm.index(x) for x in "FB"])].ravel()] = 1; return np.flatnonzero(hoodp & bodyp)


def opening(x, up):
    """middle, axis, and for every direction round it how high and how far out the seam lies"""
    c = x.mean(0); w, V = np.linalg.eigh(np.cov((x - c).T)); n = V[:, 0]; n = n if n @ up > 0 else -n; e1 = np.cross([0, 0, 1.], n); e1 = np.cross(n, [1., 0, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(n, e1); d = x - c; a = np.arctan2(d @ e2, d @ e1); b = ((a / 2 / np.pi + .5) * NB).astype(int) % NB; h, r = d @ n, np.linalg.norm(d - (d @ n)[:, None] * n, axis=1); hi = np.array([h[b == k].mean() if (b == k).any() else np.nan for k in range(NB)]); ro = np.array([r[b == k].mean() if (b == k).any() else np.nan for k in range(NB)]); i = np.arange(NB); ok = np.isfinite(hi)
    return c, n, e1, e2, np.interp(i, i[ok], hi[ok], period=NB), np.interp(i, i[ok], ro[ok], period=NB)


if __name__ == "__main__":
    tag = sys.argv[1]; t0 = time.time(); H = np.load(f"{D}/hoodie_{tag}.npz"); Q = np.load(f"{D}/hoodie_{tag}.npy", mmap_mode="r"); a, unit, mid = int(H["first"]), float(H["unit"]), H["mid"]; R = ring(H, Q.shape[1]); print("seam points", len(R)); S = {n: np.load(f"{D}/skin_{n}.npz") for n in ("head_click", "head_up", "body")}; best = {n: np.full(len(s["v"]), -9., "f4") for n, s in S.items()}
    for k in range(0, len(Q), 4):
        t = (a + k) / 60; J = take.at(t); x = Q[k][R].astype(float) * unit + mid; c, n_, e1, e2, hi, ro = opening(x, J["C1"] - J["C7"]); Fh = [fr(J["Rh"], J["head"]), fr(J["Rn"], J["C7"]), fr(J["Rc"], J["T12"])]; Fb = [fr(J["Rp"], J["hip"]), fr(J["Rc"], J["T12"])]
        for n, s in S.items():
            M = [m @ z for m, z in zip(Fh if n[0] == "h" else Fb, s["inv"])]; v = s["v"].astype(float); P = sum(s["w"][b][:, None] * (v @ M[b][:3, :3].T + M[b][:3, 3]) for b in range(len(M))); d = P - c; h = d @ n_; q = d - h[:, None] * n_; b = ((np.arctan2(q @ e2, q @ e1) / 2 / np.pi + .5) * NB).astype(int) % NB; r = np.linalg.norm(q, axis=1); g = h - hi[b]; ins = r < ro[b] + .006 + np.maximum(0, g) * .5; best[n] = np.maximum(best[n], np.where(ins, g, -9.))
        if k % 100 == 0: print(f"  t {t:.2f} collar: middle {c.round(3)}, axis {n_.round(2)}, radius {ro.min():.3f}..{ro.max():.3f}, seam {hi.min():.3f}..{hi.max():.3f}")
    for n, s in S.items():
        b = best[n]
        if n[0] == "h": b[s["w"][0] > .5] = 9.                                  # the head itself stays
        np.save(f"{D}/p_{os.getpid()}.npy", b); os.replace(f"{D}/p_{os.getpid()}.npy", f"{D}/mask_{n}.npy"); i = s["i"]; print(n, "points", len(b), "of those carried by neck or chest", len(i), "stay (3 cm)", int((b[i] > -.03).sum()))
    print(f"{time.time() - t0:.0f} s")
