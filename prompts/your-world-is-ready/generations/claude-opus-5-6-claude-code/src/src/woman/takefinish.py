"""The hoodie of the movement made ready to be drawn: evened out as finish.py does it for the stills (the same steps, all pictures at once, they are linear).
  ./W -p -m 4 -t 2 src/woman/takefinish.py take   cache/woman/take/cloth_take.* -> hoodie_take.npy (int16, pictures, points, 3), hoodie_take.npz (triangles, corner data, pocket, cords)"""
import os, sys, time
sys.path.insert(0, "/root/worlds/src")
from woman import env
import numpy as np, scipy.sparse as sp
from woman import nets
from woman.pattern import LEN as LEN_
D = f"{env.CACHE}/take"


def main(tag):
    t0 = time.time(); d = np.load(f"{D}/cloth_{tag}.npz"); Q = np.load(f"{D}/cloth_{tag}.npy", mmap_mode="r"); T = d["tri"].copy(); nm = list(d["names"]); pan = d["panel"]; rib = np.isin(pan, [nm.index(k) for k in ("H", "CR", "CL")]).astype(float); C = np.concatenate([d["uv"], d["seam"][..., None], d["free"][..., None], np.repeat(rib[:, None, None], 3, 1), np.repeat(pan[:, None, None], 3, 1)], 2).astype(float); f = d["flip"]; T[f] = T[f][:, ::-1]; C[f] = C[f][:, ::-1]; n = Q.shape[1]
    A = nets.neighbours(n, T).tocsr().astype("f4"); W = sp.diags((1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)).astype("f4")) @ A; e = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1); u, c = np.unique(e, axis=0, return_counts=True); edge = np.zeros(n, bool); edge[u[c == 1].ravel()] = True; free = (~edge).astype("f4")[:, None]
    ce = np.concatenate([C[:, [0, 1], 2], C[:, [1, 2], 2], C[:, [2, 0], 2]]); ed = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); on = np.unique(np.sort(ed[(ce < 1e-6).all(1)], 1), axis=0); B = sp.coo_matrix((np.ones(len(on), "f4"), (on[:, 0], on[:, 1])), (n, n)).tocsr(); B = B + B.T; dg = np.asarray(B.sum(1)).ravel(); mid = (dg == 2).astype("f4")[:, None]; fix = dg > 0
    out = np.lib.format.open_memmap(f"{D}/part_{os.getpid()}.npy", "w+", "i2", Q.shape)
    for a in range(0, len(Q), 40):
        x = np.asarray(Q[a:a + 40], "f4").transpose(1, 0, 2).reshape(n, -1)
        for k in (.5, -.52) * 3: x = x + k * free * (W @ x - x)
        y = x.copy()
        for _ in range(26): y += .5 * mid * ((B @ y) / 2 - y)
        mv = y - x; g = mv.copy()
        for _ in range(14): g = np.where(fix[:, None], mv, .96 * (W @ g))
        x = x + g; out[a:a + 40] = np.round(x.reshape(n, -1, 3).transpose(1, 0, 2)).clip(-32767, 32767)
    # the run trembles by a millimetre from picture to picture (60 a second): evened out over five of them. The body's own movement loses less than half a millimetre by that
    x = np.asarray(out, "f4"); y = np.concatenate([x[:1], x[:1], x, x[-1:], x[-1:]]); out[:] = np.round(sum(k * y[i:i + len(x)] for i, k in enumerate((1 / 16, 4 / 16, 6 / 16, 4 / 16, 1 / 16)))).astype("i2"); del x, y
    out.flush(); os.replace(f"{D}/part_{os.getpid()}.npy", f"{D}/hoodie_{tag}.npy")
    # pocket: a part of the front, a little in front of it; cords: points of the front, chosen once on the cut piece
    pi = C[:, 0, 5]; F_ = nm.index("F"); uv = C[:, :, :2].mean(1); au, av = np.abs(uv[:, 0]), uv[:, 1]; slope = np.clip((av - .075) / .12, 0, 1); m = (pi == F_) & (av > .012) & (av < .205) & (au < .165 - .060 * slope); PC = C[m].copy(); used, inv = np.unique(T[m], return_inverse=True); PC[:, :, 2] = np.minimum(.205 - PC[:, :, 1], PC[:, :, 1] - .012); PC[:, :, 2] = np.clip(np.minimum(PC[:, :, 2], .165 - .060 * np.clip((PC[:, :, 1] - .075) / .12, 0, 1) - np.abs(PC[:, :, 0])), .0006, 1)
    fm = pi == F_; pu = C[fm][:, :, :2].reshape(-1, 2); pt = T[fm].ravel(); cj, cw = [], []
    for g in (-1, 1):
        for a in np.linspace(0, 1, 34): q = np.array([g * (.020 + .020 * a ** .5 + .006 * np.sin(a * 5 + g)), LEN_ - .088 - .004 - (.185 + .022 * g) * a]); r = np.linalg.norm(pu - q, axis=1); o = np.argsort(r)[:18]; j, i = np.unique(pt[o], return_index=True); r = r[o][i]; s = np.argsort(r)[:3]; j, r = j[s], r[s]; w = 1 / (r + 1e-3); cj.append(j); cw.append(w / w.sum())
    env.save(f"{D}/hoodie_{tag}.npz", first=d["first"], mid=d["mid"], unit=d["unit"], f=T.astype("i4"), c=C.astype("f4"), names=np.array(nm), pj=used.astype("i4"), pf=inv.reshape(-1, 3).astype("i4"), pc=PC.astype("f4"), cj=np.array(cj).astype("i4"), cw=np.array(cw).astype("f4")); print("hoodie", tag, Q.shape, f"{time.time() - t0:.0f} s")


if __name__ == "__main__": main(sys.argv[1])
