"""Skin that comes through the cloth, counted in the picture itself: film camera (or the side one), 960x540, every 2nd picture of 60. A pixel counts when skin lies in front of cloth and the cloth is less than 14 mm behind it.
  ./W -p -m 2 -t 1 src/woman/through.py film|side 0/3      then  "sum" """
import glob, os, sys, time
sys.path.insert(0, "/root/worlds/src")
from woman import env
import numpy as np
from numba import njit
from common import film
from woman import take, pose
from woman.handcheck import hd, skin, D
W, H = 960, 540; SIDE = ((1.62, -.98, 1.16), (-.06, -.46, 1.03), 40.)


@njit(fastmath=True)
def zbuf(P, T, Z, I):
    h, w = Z.shape
    for q in range(len(T)):
        a, b, c = P[T[q, 0]], P[T[q, 1]], P[T[q, 2]]
        if a[2] < .05 or b[2] < .05 or c[2] < .05: continue
        x0, x1 = int(max(0, np.ceil(min(a[0], b[0], c[0])))), int(min(w - 1, max(a[0], b[0], c[0]))); y0, y1 = int(max(0, np.ceil(min(a[1], b[1], c[1])))), int(min(h - 1, max(a[1], b[1], c[1]))); d = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(d) < 1e-9: continue
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                u = ((x - a[0]) * (c[1] - a[1]) - (y - a[1]) * (c[0] - a[0])) / d; v = ((b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0])) / d
                if u >= 0 and v >= 0 and u + v <= 1:
                    z = 1 / ((1 - u - v) / a[2] + u / b[2] + v / c[2])
                    if z < Z[y, x]: Z[y, x] = z; I[y, x] = q


def fr(R, p): m = np.eye(4); m[:3, :3] = R; m[:3, 3] = p; return m


def main(cam, piece):
    a, b = (int(x) for x in piece.split("/")); O = np.load(f"{D}/hoodie_take.npz"); Q = np.load(f"{D}/hoodie_take.npy", mmap_mode="r"); F, first, unit, mid = O["f"].astype(np.int64), int(O["first"]), float(O["unit"]), O["mid"]; S = {n: dict(np.load(f"{D}/skin_{n}.npz")) for n in ("body",)}; U = {n: np.load(f"{D}/tuck_{n}.npy", mmap_mode="r") for n in S}; rows = []
    from woman import peekhead as ph; from woman.neck2 import Neck2
    SH, UH, RH = ph.setup(); N2 = Neck2(len(SH["head_up"]["v"]), len(SH["head_click"]["v"])); mk = np.load(f"{D}/mask_head_click.npy") > -.03
    for k in range(354, 655, 2)[a::b]:
        t = k / 60; J = take.at(t); p, l, lens = SIDE if cam == "side" else film.cam("kitchen", t); p, l = np.array(p, float), np.array(l, float); z = l - p; z /= np.linalg.norm(z); x = np.cross(z, [0, 0, 1]); x /= np.linalg.norm(x); y = np.cross(z, x); f = lens / film.SENSOR * W
        def pr(V): q = V - p; d = np.maximum(q @ z, 1e-6); return np.stack([W / 2 + f * (q @ x) / d, H / 2 + f * (q @ y) / d, q @ z], 1)
        X = Q[k - first].astype(float) * unit + mid; Zc, Ic = np.full((H, W), 99.), np.zeros((H, W), np.int64); zbuf(pr(X), F, Zc, Ic); out = [t]; where = []
        J["n"] = take.numbers(t); h, Fh = ph.both(t, J, SH, UH, first, RH, N2, mk); c7, no = J["C7"], J["notch"]
        s = S["body"]; i = s["i"]; bt = np.zeros_like(s["v"], float); M = [m @ q for m, q in zip((fr(J["Rp"], J["hip"]), fr(J["Rc"], J["T12"])), s["inv"])]; bt[i] = sum(s["w"][q][i][:, None] * (s["v"][i] @ M[q][:3, :3].T + M[q][:3, 3]) for q in range(2)) + U["body"][k - first] * 2e-6; tee = np.zeros(len(bt), bool); tee[i] = True; Fb = s["f"][tee[s["f"]].all(1)]; c = bt[Fb].mean(1); u = np.clip((c - c7) @ (no - c7) / ((no - c7) @ (no - c7)), 0, 1); Fb = Fb[c[:, 2] < J["hip"][2] + .16]
        for V, T in ((skin(J, "R"), hd["R"][2]), (skin(J, "L"), hd["L"][2]), (h, Fh), (bt, Fb)): Z, I = np.full((H, W), 99.), np.zeros((H, W), np.int64); zbuf(pr(V), T.astype(np.int64), Z, I); g = (Z < Zc - .0003) & (Zc - Z < .014) & (Zc < 90); out.append(int(g.sum())); yy, xx = np.nonzero(g); where += [int(np.median(xx)), int(np.median(yy))] if len(xx) else [0, 0]
        rows.append(out + where)
    np.save(f"{D}/through_{cam}_{a}.npy", np.array(rows, float))


def table():
    for cam in ("film", "side"):
        fs = sorted(glob.glob(f"{D}/through_{cam}_[0-9]*.npy"))
        if not fs: continue
        R = np.concatenate([np.load(p) for p in fs]); R = R[np.argsort(R[:, 0])]; print(cam, "camera, 960x540: pixels of skin less than 14 mm in front of cloth (the rims of cuffs and collar count too)")
        for c, n in enumerate(("right arm", "left arm", "neck", "shirt")): v = R[:, 1 + c]; o = np.argsort(-v)[:6]; print(f"  {n:9s} median {np.median(v):5.0f}, worst", [(round(float(R[q, 0]), 2), int(v[q]), (int(R[q, 5 + 2 * c]), int(R[q, 6 + 2 * c]))) for q in o])


if __name__ == "__main__": table() if sys.argv[1] == "sum" else main(sys.argv[1], sys.argv[2])
