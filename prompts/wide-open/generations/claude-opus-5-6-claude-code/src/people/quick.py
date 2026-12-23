"""People: hair, head and shirt seen from our eyes without a graphics card (points with depth, no light to speak of).
py/bin/python people/quick.py out.jpg seat phase t1 t2 ...      upper row: hair as grown, lower row: with people/cache/trim_*.npz"""
import sys, os; sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/people"]
import numpy as np, cv2, cast, trim
R = trim.ROOT; IX = cast.IX
def main(out, k, ph, ts, w=360):
    d = np.load(f"{R}/people/cache/body_{k}_{ph}.npz"); H = np.load(f"{R}/people/cache/hair{k}.npz"); q = f"{R}/people/cache/trim_{k}_{ph}.npz"; T = np.load(q) if os.path.exists(q) else None; hd = np.load(f"{R}/people/cache/fullhead{k}.npz"); p = cast.person(k); rows = []; names = [q for q in H.files if q.startswith("s")]
    g = np.linspace(0, 1, 6); a, b = [x.ravel()[:, None, None] for x in np.meshgrid(g, g)]; B = lambda V, F: ((1 - a) * (1 - b) * V[F[:, 0]] + a * (1 - b) * V[F[:, 1]] + a * b * V[F[:, 2]] + (1 - a) * b * V[F[:, 3]])
    for use in (0, 1) if T is not None else (0,):
        row = []
        for t in ts:
            eye = np.array([0, .05, 1.55 if 57 < t < 63.4 else .86]); W = cast.world(k, t); hv = hd["v"] * hd["hs"] + hd["hc"]; hv = hv @ W[IX["head"]][:3, :3].T + W[IX["head"]][:3, 3]; c = hv.mean(0) - [0, 0, .05]; f = c - eye; dist = np.linalg.norm(f); f /= dist; r = np.cross(f, [0, 0, 1]); r /= np.linalg.norm(r); u = np.cross(r, f); img = np.full((w * w, 3), (205, 190, 175), np.uint8); zb = np.full(w * w, 1e9)
            def draw(X, N, col):
                q = X - eye; z = q @ f; x = (q @ r / z * dist / .24 * .5 + .5) * w; y = (.5 - q @ u / z * dist / .24 * .5) * w; ok = (x >= 0) & (x < w) & (y >= 0) & (y < w); i = y[ok].astype(int) * w + x[ok].astype(int); z = z[ok]; s = np.clip(.62 + .38 * np.abs(N[ok] @ -f), 0, 1)[:, None] * col if N is not None else col[ok]; o = np.lexsort((-z, i)); i, z, s = i[o], z[o], s[o]; last = np.r_[i[1:] != i[:-1], True]; i, z, s = i[last], z[last], s[last]; m = z < zb[i]; zb[i[m]] = z[m]; img[i[m]] = s[m]
            V, N, rim, n = trim.shirt(k, ph, d, t); F = d[n + "_f"]; nv = len(d[n + "_v"]); draw(B(V[:nv], F).reshape(-1, 3), B(N[:nv], F).reshape(-1, 3), np.array([215., 228, 232])); F = hd["f"]; F = F if F.shape[1] == 4 else np.c_[F, F[:, 2]]; q = hv[F]; fn = np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]); fn /= np.linalg.norm(fn, axis=1, keepdims=True) + 1e-12; draw(B(hv, F).reshape(-1, 3), np.broadcast_to(fn, (36,) + fn.shape).reshape(-1, 3), np.array([120., 155, 205]))
            for j in names:
                S = (T[j] if use and j in T.files else H[j]).astype(float) * p.hs; X = trim.strands(k, S, t); v = np.linspace(0, 1, 7)[:, None, None, None]; X = (X[None, :, :-1] * (1 - v) + X[None, :, 1:] * v); rnd = np.random.default_rng(1).uniform(.5, 1.5, len(S))[None, :, None, None] * np.ones(X.shape[:3] + (1,)); draw(X.reshape(-1, 3), None, (np.array([46., 34, 30]) * rnd).reshape(-1, 3))
            I = img.reshape(w, w, 3).copy(); cv2.putText(I, f"{t:g}", (8, 24), 0, .7, (40, 40, 40), 2); row.append(I)
        rows.append(np.hstack(row))
    cv2.imwrite(out, np.vstack(rows), [1, 90])
if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), sys.argv[3], [float(x) for x in sys.argv[4:]])
