"""rd30_wsm.py: softer weights at hips and shoulders (run once after rd30_base.py)"""
import numpy as np, scipy.sparse as sp
for who in ("woman", "man"):
    f = "/root/collie/lib/rd30_body_%s.npz" % who; z = dict(np.load(f)); W = z.get("W_raw", z["W"]).astype(float); z["W_raw"] = W.astype(np.float32); v, f4 = z["v"], z["f4"]; bn = [str(b) for b in z["bones"]]; n = len(v)
    e = np.concatenate([f4[:, [0, 1]], f4[:, [1, 2]], f4[:, [2, 3]], f4[:, [3, 0]]]); A = sp.coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr(); A.data[:] = 1; A = sp.diags(1 / np.asarray(A.sum(1)).ravel()) @ A; g = lambda *q: W[:, [i for i, b in enumerate(bn) if b.startswith(q)]].sum(1)
    hz = z["head"][bn.index("pelvis")][2]; kz = z["head"][bn.index("lowerleg01.R")][2]; m1 = np.clip((g("pelvis", "upperleg", "spine05", "spine04") - .3) / .3, 0, 1) * np.clip((v[:, 2] - kz - .12) / .12, 0, 1); m2 = np.clip((g("clavicle", "shoulder01", "upperarm01", "spine01", "spine02", "upperarm02") - .3) / .3, 0, 1) * np.clip((z["head"][bn.index("neck01")][2] + .01 - v[:, 2]) / .03, 0, 1)
    for i in range(16): m = np.maximum(m1, m2 if i < 7 else 0)[:, None]; W = W * (1 - m) + m * (.4 * W + .6 * (A @ W))
    z["W"] = (W / W.sum(1)[:, None]).astype(np.float32); np.savez(f, **z); print(who, "softened", (m1 > .5).sum(), (m2 > .5).sum())
