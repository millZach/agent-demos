"""People: the bodies from our own eyes without a graphics card (points with depth, flat light), to judge poses, timing and clothes.
py/bin/python people/preview.py out.jpg columns 2,3,4 t1 t2 ...      WIDE=640 pixels per picture"""
import sys, os; sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/people"]
import numpy as np, cv2, math, cast, eyes
from concurrent.futures import ProcessPoolExecutor
R = "/root/work/wideopen"; IX = cast.IX; SKIN = {2: (62, 80, 120), 3: (170, 195, 230), 4: (62, 82, 125), 5: (105, 140, 190), 6: (120, 160, 215), 7: (165, 190, 230), 8: (165, 190, 235), 9: (120, 155, 205)}; COL = {2: (70, 95, 225), 3: (205, 225, 235), 4: (150, 90, 50), 5: (225, 235, 240), 6: (50, 150, 225), 7: (120, 160, 130), 8: (170, 150, 130), 9: (140, 80, 60)}; LOW = {2: (140, 190, 210), 3: (110, 150, 90), 4: (170, 200, 215), 5: (150, 110, 60)}
def faces(V, F, n):
    g = (np.arange(n) + .5) / n; a, b = [x.ravel()[:, None, None] for x in np.meshgrid(g, g)]; q = V[F]; fn = np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]); fn /= np.linalg.norm(fn, axis=1, keepdims=True) + 1e-12; P = (1 - a) * (1 - b) * q[:, 0] + a * (1 - b) * q[:, 1] + a * b * q[:, 2] + (1 - a) * b * q[:, 3]; return P.reshape(-1, 3), np.broadcast_to(fn, P.shape).reshape(-1, 3)
def one(a):
    t, seats, w = a; h = w * 9 // 16; e = eyes.eye(t); m = np.linalg.inv(np.array(e["m"], float)); f = w / 2 / math.tan(math.radians(e["hfov"]) / 2); img = np.full((h * w, 3), (205, 190, 175), np.uint8); zb = np.full(h * w, 1e9); ph = "sit" if t < 45 else "late"
    def draw(X, N, col):
        q = X @ m[:3, :3].T + m[:3, 3]; z = -q[:, 2]; ok = z > .05; x = np.full(len(q), -1.); y = x.copy(); x[ok] = w / 2 + f * q[ok, 0] / z[ok]; y[ok] = h / 2 - f * q[ok, 1] / z[ok]; ok &= (x >= 0) & (x < w) & (y >= 0) & (y < h); i = y[ok].astype(int) * w + x[ok].astype(int); z = z[ok]; s = np.array(col) * (.60 + .40 * np.abs(N[ok] @ np.array([.35, -.6, .72])))[:, None] if N is not None else np.broadcast_to(np.array(col, float), (ok.sum(), 3)); o = np.lexsort((-z, i)); i, z, s = i[o], z[o], s[o]; last = np.r_[i[1:] != i[:-1], True][:len(i)]; i, z, s = i[last], z[last], s[last]; c = z < zb[i]; zb[i[c]] = z[c]; img[i[c]] = np.clip(s[c], 0, 255)
    X, Y = np.meshgrid(np.linspace(-4, 4, 900), np.linspace(-1, 5, 700)); draw(np.stack([X.ravel(), Y.ravel(), 0 * X.ravel()], 1), None, (95, 120, 150))
    for k in seats:
        p = cast.person(k); d = np.load(f"{R}/people/cache/body_{k}_{ph}.npz"); W = cast.world(k, t); D = W @ np.linalg.inv(cast.ref(k, 4. if ph == "sit" else 60.)); n = 2 if w < 700 else 3
        for nm in d["names"]:
            nm = str(nm); F = d[nm + "_f"]; F = F if F.shape[1] == 4 else np.c_[F, F[:, 2]]; wt = d[nm + "_w"]; V = np.einsum("nb,bij,nj->ni", wt, D[:, :3, :3], d[nm + "_v"]) + wt @ D[:, :3, 3]; draw(*faces(V, F, n), SKIN[k])
        for nm in d["clothes"]:
            nm = str(nm); g = f"{R}/assets/people_move/{k}_{nm}.npy"
            if "bead" in nm: continue
            F = d[nm + "_f"]
            if ph == "late" and t < 66 and os.path.exists(g):
                T = np.load(f"{R}/assets/people_move/{k}_T.npy"); M = np.load(g, mmap_mode="r"); i = int(np.clip(np.searchsorted(T, t) - 1, 0, len(T) - 2)); u = np.clip((t - T[i]) / (T[i + 1] - T[i]), 0, 1); V = M[i].astype(float) * (1 - u) + M[i + 1] * u
            else:
                C = W @ np.linalg.inv(cast.ref(k, 4. if ph == "sit" else 66.)); wt = d[nm + "_w"]; V = np.einsum("nb,bij,nj->ni", wt, C[:, :3, :3], d[nm + "_v"]) + wt @ C[:, :3, 3]
            draw(*faces(V, F, n + 1), LOW.get(k, (160, 180, 190)) if any(x in nm for x in ("trouser", "skirt")) else COL[k])
        hd = np.load(f"{R}/people/cache/fullhead{k}.npz"); mv = cast.face(k, t); keys = [str(x) for x in hd["keys"]]; hv = hd["v"] + sum(hd["k"][i] * mv.get(n_, 0.) for i, n_ in enumerate(keys)); hv = (hv * hd["hs"] + hd["hc"]) @ W[IX["head"]][:3, :3].T + W[IX["head"]][:3, 3]; F = hd["f"]; F = F if F.shape[1] == 4 else np.c_[F, F[:, 2]]; z = hd["v"][:, 2][F[:, 0]]; draw(*faces(hv, F[z > -.12], 1 if w < 900 else 2), SKIN[k])
        H = np.load(f"{R}/people/cache/hair{k}.npz"); tf = f"{R}/people/cache/trim_{k}_{ph}.npz"; T = np.load(tf) if os.path.exists(tf) else {}; Mh = np.eye(4); Mh[:3, 3] = p.hc; Mh = W[IX["head"]] @ Mh; Mc = np.eye(4); Mc[:3, 3] = p.hc; Mc = W[IX["chest"]] @ Mc
        for j in [q for q in H.files if q.startswith("s")]:
            S = (T[j] if j in T else H[j]).astype(float) * p.hs; low = np.clip((-S[..., 2] / p.hs - .085) / .10, 0, 1); low = (low * low * (3 - 2 * low))[..., None]; Q = (S @ Mh[:3, :3].T + Mh[:3, 3]) * (1 - low) + (S @ Mc[:3, :3].T + Mc[:3, 3]) * low; v = np.linspace(0, 1, 3)[:, None, None, None]; draw((Q[None, :, :-1] * (1 - v) + Q[None, :, 1:] * v).reshape(-1, 3), None, (190, 195, 200) if k in (5, 7) else (30, 28, 30) if k != 8 else (35, 60, 110))
    I = img.reshape(h, w, 3).copy(); cv2.putText(I, f"{t:g}  {round(t * 60)}", (8, 22), 0, .6, (30, 30, 30), 2); return I
if __name__ == "__main__":
    w = int(os.environ.get("WIDE", 640)); c = int(sys.argv[2]); J = [(float(t), [int(x) for x in sys.argv[3].split(",")], w) for t in sys.argv[4:]]
    with ProcessPoolExecutor(4) as ex:
        r = list(ex.map(one, J))
    r += [r[0] * 0] * (-len(r) % c); cv2.imwrite(sys.argv[1], np.vstack([np.hstack(r[i:i + c]) for i in range(0, len(r), c)]), [1, 88])
