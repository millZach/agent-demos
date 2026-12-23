"""Fewer points without a visible change. The volumes give even small squares everywhere; the picture needs them only where we come close. System Python.
Every point learns how small a pixel of the finished 1920-wide picture gets there, over the whole take, seen straight or in the water. Neighbours are then joined into one point as long as the joined patch stays under about one and a half pixels,
or is so flat and so evenly coloured that nobody could tell. Squares keep their neighbours, so no gaps can open."""
import math, pathlib, sys, time
import numpy as np
from numba import njit, prange
ROOT = pathlib.Path(__file__).resolve().parent.parent
@njit(parallel=True, cache=True, fastmath=True)
def _see(P, N, E, T, out, near, water):
    """out: smallest pixel size in metres when in the picture and facing us; near: smallest pixel size at all."""
    for i in prange(len(P)):
        for m in range(len(E)):
            for mir in range(2 if P[i, 2] > water else 1):
                z = 2 * water - P[i, 2] if mir else P[i, 2]; nz = -N[i, 2] if mir else N[i, 2]; dx, dy, dz = P[i, 0] - E[m, 0], P[i, 1] - E[m, 1], z - E[m, 2]; d = math.sqrt(dx * dx + dy * dy + dz * dz); p = max(d, .03) / 960
                if mir and E[m, 2] < water + .02: continue
                if p < near[i]: near[i] = p
                if p >= out[i]: continue
                w = -(T[m, 2, 0] * dx + T[m, 2, 1] * dy + T[m, 2, 2] * dz)
                if w < .02: continue
                if abs(T[m, 0, 0] * dx + T[m, 0, 1] * dy + T[m, 0, 2] * dz) > 1.12 * w or abs(T[m, 1, 0] * dx + T[m, 1, 1] * dy + T[m, 1, 2] * dz) > .68 * w: continue
                if dx * N[i, 0] + dy * N[i, 1] + dz * nz > .12 * d: continue
                out[i] = p
def pixels(P, N, t0=6.0, t1=25.0, step=.1, water=-6.5):
    """Size of a pixel (metres) at every point when we see it best. Never in the picture: five times what it would be."""
    q = [str(ROOT / "take"), str(ROOT / "src")]; sys.path += [a for a in q if a not in sys.path]; import path
    M = [np.array(path.matrix(t)) for t in np.arange(t0, t1 + 1e-6, step)]; E, T = np.array([m[:3, 3] for m in M]), np.array([m[:3, :3].T for m in M]); out, near = np.full(len(P), 1e9), np.full(len(P), 1e9); _see(P.astype(float), N.astype(float), E, T, out, near, water)
    p = np.minimum(out, 5 * near); deep = np.clip(water - P[:, 2], 0, None) * (np.hypot(P[:, 0] - 4, P[:, 1] - 35) < 7); return p * (1 + deep / .025)
def slim(P, Q, val, N, cell, p, most=6, fine=1.5, flat=.990, off=.33, blot=.10):
    """val: numbers per point, joined by their mean. Returns points, squares, triangles, numbers."""
    n = len(P); k0 = np.floor((P - P.min(0)) / cell).astype("i8"); L = np.zeros(n, "i8"); ok = val.pop("hold") < .5 if "hold" in val else np.ones(n, bool);          # hold = 1: this point stays where it is
    lum = val["col"].mean(1) if "col" in val else np.zeros(n); wet = val.get("wet", np.zeros(n))
    for l in range(1, most + 1):
        k = k0 >> l; u, i = np.unique(k[:, 0] + (k[:, 1] << 20) + (k[:, 2] << 40), return_inverse=True); i = i.reshape(-1); m = len(u); c = np.bincount(i, minlength=m); mean = lambda v: np.bincount(i, v, m) / c; pm = np.full(m, 1e9); np.minimum.at(pm, i, p); nn = np.stack([mean(N[:, a]) for a in range(3)], -1); ln = np.linalg.norm(nn, axis=1); nn /= ln[:, None] + 1e-9; cc = np.stack([mean(P[:, a]) for a in range(3)], -1); e = np.abs(((P - cc[i]) * nn[i]).sum(1)); em = np.zeros(m); np.maximum.at(em, i, e)
        a = mean(lum); sd = np.sqrt(np.clip(mean(lum * lum) - a * a, 0, None)) / (a + .01); b = mean(wet); sw = np.sqrt(np.clip(mean(wet * wet) - b * b, 0, None)); size = cell * 2 ** l; good = (size <= fine * pm) | ((ln > flat) & (em < off * pm) & (sd < blot) & (sw < .12) & (size <= 14 * pm)); bad = np.zeros(m, bool); bad[i[~ok]] = True; good &= ~bad; ok = good[i]; L[ok] = l
        if not ok.any(): break
    k = k0 >> L[:, None]; _, i = np.unique(k[:, 0] + (k[:, 1] << 20) + (k[:, 2] << 40) + (L << 60), return_inverse=True); i = i.reshape(-1); m = int(i.max()) + 1; c = np.bincount(i, minlength=m); join = lambda v: np.stack([np.bincount(i, v[:, a], m) / c for a in range(v.shape[1])], -1) if v.ndim == 2 else np.bincount(i, v, m) / c
    q = i[Q]; ab, bc, cd, da, x = q[:, 0] == q[:, 1], q[:, 1] == q[:, 2], q[:, 2] == q[:, 3], q[:, 3] == q[:, 0], (q[:, 0] == q[:, 2]) | (q[:, 1] == q[:, 3]); same = ab * 1 + bc + cd + da; four = q[(same == 0) & ~x]; three = np.concatenate([q[(same == 1) & ~x & e][:, o] for e, o in ((ab, [0, 2, 3]), (bc, [0, 1, 3]), (cd, [0, 1, 2]), (da, [0, 1, 2]))])
    def once(f): _, j = np.unique(np.sort(f, 1), axis=0, return_index=True); return f[np.sort(j)]
    four, three = once(four), once(three); used = np.zeros(m, bool); used[four.ravel()] = True; used[three.ravel()] = True; new = np.cumsum(used) - 1; return join(P.astype(float))[used].astype("f4"), new[four].astype("i4"), new[three].astype("i4"), {a: join(v.astype(float))[used] for a, v in val.items()}
def part(d, cell, water=-6.5, drop=.42, **o):
    """A part as walk/ keeps it (co, face, numbers per point), thinned."""
    import carve as C
    t = time.time(); P, Q = np.asarray(d["co"], float), np.asarray(d["face"]); val = {k: np.asarray(v, float) for k, v in d.items() if k not in ("co", "face", "tri", "ok")}; keep = (P[Q, 2].max(1) > water - drop) | (np.hypot(P[Q[:, 0], 0] - 4, P[Q[:, 0], 1] - 35) > 7.5); P, Q, u = C.only(P, Q, keep); val = {k: v[u] for k, v in val.items()}; N = C.normals(P, Q); p = pixels(P, N, **{k: o.pop(k) for k in ("t0", "t1") if k in o}); P, q4, q3, val = slim(P, Q, val, N, cell, p, **o); return dict(co=P, face=q4, tri=q3, **val), (len(d["co"]), len(P), time.time() - t)
if __name__ == "__main__":                                            # python walk/slim.py pool cell          thins a full file again: out/walk/full_<name>.npz to tex/walk_<name>.npz
    import skins
    name = sys.argv[1]; skins.thin(name)
