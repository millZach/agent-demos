"""Works out how dust settles on every trembler skin (system Python, needs scipy): the skin's own standing waves, held at the spoke tips and the
hub, free along the edge. Dust gathers where nothing moves. Two patterns each: a quiet hum and a heavy footfall.
python plants/trembler_solve.py  ->  plants/cache/trembler.npz, {seed: (2, 256, 256)} over [-1.12 R, 1.12 R]"""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sl
from concurrent.futures import ThreadPoolExecutor
from scipy.ndimage import zoom, gaussian_filter, distance_transform_edt
from plants.extra import TREMBLERS, plate_edge, CACHE
from plants.geo import fbm, ss
N, OUT = 128, 256
def solve(p):
    g = np.linspace(-1.12, 1.12, N) * p["R"]; X, Y = np.meshgrid(g, g); th = np.arctan2(Y, X); re, _, a, L, _ = plate_edge(p, th.ravel()); re = re.reshape(X.shape); r = np.hypot(X, Y); ins = r < re * .995; ids = np.full(X.shape, -1); ids[ins] = np.arange(ins.sum()); n = ins.sum(); rows, cols = [], []
    for A, B in ((ids[:, :-1], ids[:, 1:]), (ids[:-1], ids[1:])): ok = (A >= 0) & (B >= 0); rows += [A[ok], B[ok]]; cols += [B[ok], A[ok]]
    R, C = np.concatenate(rows), np.concatenate(cols); W = sp.coo_matrix((np.ones(len(R)), (R, C)), (n, n)).tocsr(); d = np.asarray(W.sum(1)).ravel(); pin = np.zeros(n); xi, yi = X[ins], Y[ins]; pin += 8 * (np.hypot(xi, yi) < .07 * p["R"])
    for t, l in zip(a, L): pin += 8 * (np.hypot(xi - np.cos(t) * l * .97, yi - np.sin(t) * l * .97) < .06 * p["R"])
    near = distance_transform_edt(~ins, return_distances=False, return_indices=True); K = sp.diags(d + pin) - W; w, V = sl.eigsh(K.tocsc(), 46, sigma=-1e-4, v0=np.ones(n)); rg = np.random.default_rng(p["seed"]); out = []
    for lo, hi in ((13, 24), (28, 44)):
        j = int(rg.integers(lo, hi)); u = V[:, j] / np.abs(V[:, j]).max() + rg.uniform(.15, .45) * V[:, j + 1] / np.abs(V[:, j + 1]).max(); F = np.zeros(X.shape); F[ins] = u
        F = gaussian_filter(F[tuple(near)], .8)
        F = zoom(F, OUT / N, order=3); s = np.std(u); q = np.linspace(-1, 1, OUT); QX, QY = np.meshgrid(q, q); Pn = np.stack([QX * 7, QY * 7, 0 * QX + p["seed"]], -1); w0 = .17 * (1 + .7 * fbm(Pn, 5, 3)); D = np.exp(-(F / s / w0) ** 2) * ss(-.55, .25, fbm(Pn * .6, 9, 3) + .25); D = np.maximum(D, .55 * np.exp(-(np.hypot(QX, QY) / .10) ** 2)); out.append(np.clip(D * (.75 + .5 * np.random.default_rng(3).random(D.shape)), 0, 1))
    return str(p["seed"]), np.array(out, np.float32)
if __name__ == "__main__":
    with ThreadPoolExecutor(6) as ex: res = dict(ex.map(solve, [p for g in TREMBLERS for p in g if not p["dead"]]))
    CACHE.mkdir(exist_ok=True); np.savez_compressed(CACHE / "trembler.npz", **res); print({k: (v.shape, round(float(v.mean()), 3)) for k, v in res.items()})
    import cv2; cv2.imwrite(str(pathlib.Path(__file__).resolve().parent.parent / "look/plants/dust_patterns.jpg"), np.concatenate([np.concatenate([v[k] for k in (0, 1)]) for v in list(res.values())[:6]], 1) .clip(0, 1) * 255)
