"""The shirt of the movement (the neck: collar.py): what would come through the hoodie goes inwards, picture by picture (the stills do the same in scene.under).
  moving.py writes who carries which point (skin_<name>.npz) when it is built the first time; here: ./W -p -m 2 -t 2 src/woman/taketuck.py take   -> cache/woman/take/tuck_<name>.npy (int16, micrometres * 2)"""
import os, sys, time
sys.path.insert(0, "/root/worlds/src")
from woman import env
import numpy as np, scipy.sparse as sp
from scipy.spatial import cKDTree
from woman import take, pose
D = f"{env.CACHE}/take"


def fr(R, p): m = np.eye(4); m[:3, :3] = R; m[:3, 3] = p; return m


def shell(H, n):
    """points of the cloth that lie round the body: everything but the part of the hood that is folded back"""
    nm = [str(a) for a in H["names"]]; F = H["f"]; v = np.full(n, 9.); c = H["c"]; np.minimum.at(v, F.ravel(), np.where(np.isin(np.repeat(c[:, 0, 5].astype(int), 3), [nm.index("OR"), nm.index("OL")]), c[:, :, 1].ravel(), 0)); return v < .032


def main(tag, part="0/1"):
    t0 = time.time(); H = np.load(f"{D}/hoodie_{tag}.npz"); Q = np.load(f"{D}/hoodie_{tag}.npy", mmap_mode="r"); F, a, unit, mid = H["f"], int(H["first"]), float(H["unit"]), H["mid"]; S = {}; sel = shell(H, Q.shape[1]); pa, pb = (int(v) for v in part.split("/"))
    for n in ("body",):
        s = np.load(f"{D}/skin_{n}.npz"); f = s["f"]; i = s["i"]; e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); back = np.full(len(s["v"]), -1); back[i] = np.arange(len(i)); e = back[e]; e = e[(e >= 0).all(1)]; A = sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (len(i), len(i))).tocsr(); A = ((A + A.T) > 0).astype(float); dg = np.maximum(np.asarray(A.sum(1)).ravel(), 1); S[n] = (s["v"][i].astype(float), s["w"][:, i], s["inv"], sp.diags(1 / dg) @ A, i, np.zeros((len(Q), len(i), 3), "i2"), s["keep"][i])
    worst = {n: [0, 0] for n in S}
    for k in range(len(Q) * pa // pb, len(Q) * (pa + 1) // pb):
        t = (a + k) / 60; J = take.at(t); x = Q[k].astype(float) * unit + mid; q = x[F]; fn = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); N = np.stack([np.bincount(F.ravel(), np.repeat(fn[:, c], 3), len(x)) for c in range(3)], 1); N /= np.linalg.norm(N, axis=1)[:, None] + 1e-20; near = x[:, 2] > -9; T = cKDTree(np.where(sel[:, None], x, 99.)); Fh = [fr(J["Rh"], J["head"]), fr(J["Rn"], J["C7"]), fr(J["Rc"], J["T12"])]; Fb = [fr(J["Rp"], J["hip"]), fr(J["Rc"], J["T12"])]
        for n, (v, w, inv, A, i, out, keep) in S.items():
            M = np.stack([m @ z for m, z in zip(Fh if n[0] == "h" else Fb, inv)]); P = sum(w[b][:, None] * (v @ M[b][:3, :3].T + M[b][:3, 3]) for b in range(len(M))); d, j = T.query(P, k=4, distance_upper_bound=.05); ok = np.isfinite(d[:, 3]); j = np.where(ok[:, None], j, 0); o = P[:, None] - x[j]; s = (o * N[j]).sum(2); tan = np.linalg.norm(o - s[..., None] * N[j], axis=2); g = 1 / (d + 1e-3); g = np.where(ok[:, None], g, 0); g /= g.sum(1)[:, None] + 1e-12; s_ = (s * g).sum(1); nn = (N[j] * g[..., None]).sum(1); nn /= np.linalg.norm(nn, axis=1)[:, None] + 1e-12; deep = np.where(ok & (tan.min(1) < .006) & (s_ < .032), np.clip(s_ + .0060, 0, .036), 0) * keep; worst[n][0] = max(worst[n][0], int((deep > .006).sum())); D3 = -nn * deep[:, None]; m = deep.copy(); G = D3.copy()
            for _ in range(10): G = np.maximum(0, 1) * (A @ G); m2 = A @ m; m = m2; big = np.linalg.norm(G, axis=1) < deep; G = np.where(big[:, None], D3, G)
            out[k] = np.round(G / 2e-6).clip(-32767, 32767)
    lo, hi = len(Q) * pa // pb, len(Q) * (pa + 1) // pb
    for n, s in S.items(): np.save(f"{D}/p_{os.getpid()}.npy", s[5][lo:hi]); os.replace(f"{D}/p_{os.getpid()}.npy", f"{D}/tuckpart_{n}_{pa}.npy")
    print("tucked in", worst, f"{time.time() - t0:.0f} s, {len(Q)} pictures")


def join(n_):
    for n in ("body",): q = np.concatenate([np.load(f"{D}/tuckpart_{n}_{k}.npy") for k in range(n_)]); np.save(f"{D}/p_{os.getpid()}.npy", q); os.replace(f"{D}/p_{os.getpid()}.npy", f"{D}/tuck_{n}.npy"); [os.remove(f"{D}/tuckpart_{n}_{k}.npy") for k in range(n_)]; print(n, q.shape)


if __name__ == "__main__": join(int(sys.argv[2])) if sys.argv[1] == "join" else main(*sys.argv[1:])
