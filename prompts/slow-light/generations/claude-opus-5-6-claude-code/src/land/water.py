"""Pool, river, falling water and ice.  python land/water.py --px 1.0   writes tex/mesh_water_<px>.npz and tex/falls.npz (the drops)"""
import os; os.environ.setdefault("NUMBA_NUM_THREADS", "10")
import argparse, math, time
import numpy as np
from scipy.ndimage import gaussian_filter1d
import shape as S, noise as N, keep, falls as FA
fbm, smooth = N.fbm2, S.smooth
def pool(n=360, m=70): a = np.linspace(0, 2 * math.pi, n, endpoint=False); r = np.linspace(.002, 1.12, m); A, R = np.meshgrid(a, r); q = S.pool_r(4 + np.cos(A), 35 + np.sin(A)) * R; return np.stack([4 + np.cos(A) * q, 35 + np.sin(A) * q, np.full(A.shape, S.WATER_POOL)], -1)
def path(step=.5):
    P = S.RIVER; L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))]); s = np.arange(0, L[-1], step); Q = np.stack([np.interp(s, L, P[:, i]) for i in (0, 1)], 1); return Q, s
# height class of a fall: half width, drops, size of a drop, big ropes, small ropes
def plan(H, dist):
    if H < 2.5: return None
    if dist < 235: return dict(W=9.0, count=2600, size=.018, n_big=5, n_small=9)
    if dist < 380: return dict(W=9.0, count=2600, size=.020, n_big=4, n_small=10)
    if dist < 600: return dict(W=10.5, count=1500, size=.026, n_big=4, n_small=8)
    if dist < 900: return dict(W=9.0, count=600, size=.05, n_big=3, n_small=4)
    return None
if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--px", type=float, default=2.5); a = a.parse_args(); t = time.time(); Q, s = path(); K = S.K_at(Q[:, 0], Q[:, 1]); d = np.hypot(*Q.T); T = np.gradient(gaussian_filter1d(Q, 6, axis=0, mode="nearest"), axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); nn = np.stack([T[:, 1], -T[:, 0]], 1); out, falls = {}, []
    for i, e0, lo, hi in S.WALLS:
        c = np.flatnonzero((K[:-1] >= e0) & (K[1:] < e0))                                   # downstream over the edge
        if len(c): falls.append((c[-1], lo, hi, e0))
    falls.sort(); print("falls (distance, height, x, y):", [(round(float(d[j])), round(hi - lo, 1), round(float(Q[j, 0])), round(float(Q[j, 1]))) for j, lo, hi, _ in falls])
    z = S.height(Q[:, 0], Q[:, 1]) + .45; z[d < 178] = S.WATER_RIVER; cut = [0] + [f[0] for f in falls] + [len(Q) - 1]; k = 0
    for a0, b0 in zip(cut[:-1], cut[1:]):                                                     # quiet stretches between the falls
        if b0 - a0 < 12: continue
        idx = np.arange(a0 + (3 if a0 else 0), b0 + 1, max(1, int(.6 * a.px))); far = d[idx].min() > 175; w = np.where(d[idx] < 178, 15., 9.0) + 1.8 * fbm(s[idx], 0 * s[idx], 40., 3, 701); v = np.linspace(-1, 1, 41 if not far else 17); zz = gaussian_filter1d(np.minimum.accumulate(z[idx]), 5, mode="nearest"); zz = np.where(d[idx] < 178, S.WATER_RIVER, np.maximum(zz, S.WATER_RIVER)); X = Q[idx, 0][:, None] + nn[idx, 0][:, None] * v * w[:, None]; Y = Q[idx, 1][:, None] + nn[idx, 1][:, None] * v * w[:, None]
        run = s[idx] - s[a0] if a0 else 60 + 0 * s[idx]; white = np.exp(-run / 9.0) + .85 * smooth((fbm(s[idx], 0 * s[idx], 26., 3, 702) - .02) / .22) * (.7 if far else 1); out[f"river{k}"] = np.stack([X, Y, np.broadcast_to(zz[:, None], X.shape)], -1).astype("f4"); out[f"rs{k}"] = np.stack([np.broadcast_to(s[idx][:, None], X.shape), v * w[:, None], np.broadcast_to(np.clip(white, 0, 1)[:, None], X.shape)], -1).astype("f4"); k += 1
    out["rivers"] = k; F, nf, ni, foot = {}, 0, 0, []
    for q, (j, lo, hi, e0) in enumerate(falls):
        at, al, ac, dist = Q[j], T[j], nn[j], float(d[j]); H = hi - lo; dip = float(S.dip_at(Q[j:j + 1, 0], Q[j:j + 1, 1])[0]); ztop = S.FLOOR + hi - dip - min(1.2, .10 * S.joint(H)) + .15; f = at + al * np.array([[5.0], [9.0]]); zfoot = float(np.min(S.height(f[:, 0], f[:, 1]))) + .3; zfoot = max(min(zfoot, ztop - .7 * H), S.WATER_RIVER if dist < 260 else -9e9); p = plan(H, dist); foot.append((at[0] + al[0] * 4, at[1] + al[1] * 4, zfoot, ztop - zfoot, dist))
        if p:
            D = FA.drops(70 + q, at, al, ac, e0, ztop, zfoot, **p); F.update({f"{n}{nf}": v for n, v in D.items()}); F[f"foot{nf}"] = np.array([zfoot, ztop, dist]); out[f"sheet{nf}"], out[f"shf{nf}"], out[f"sha{nf}"], out[f"shb{nf}"] = FA.sheets(70 + q, at, al, ac, e0, ztop, zfoot, p["W"], dist / 960 * a.px, p["n_big"], p["n_small"]); nf += 1
            if dist > 380:
                L = FA.ropes(np.random.default_rng(70 + q), p["W"], ztop - zfoot, p["n_big"], p["n_small"]); I = FA.ice(80 + q, at, al, ac, e0, ztop + .2, zfoot, p["W"] * 1.45, dist / 960 * a.px, .34 if dist < 600 else .55, 260 if dist < 600 else 520, [(c, 1.25 * w + .25) for c, w, sh, *_ in L if w > .06 * p["W"]], tiers=2 if dist > 600 else 1)
                if I: out[f"ice{ni}"], out[f"ifa{ni}"], out[f"icl{ni}"] = I; ni += 1
        elif dist > 900 and H > 30:                                                          # the great one is ice from top to bottom
            I = FA.ice(90, at, al, ac, e0, ztop + 1, zfoot, 13.0, dist / 960 * a.px, 1.9, 900, [], tiers=5, belly=5.0, spread=.75); out[f"ice{ni}"], out[f"ifa{ni}"], out[f"icl{ni}"] = I; ni += 1
    F["falls"] = out["sheets"] = nf; keep.savez(S.ROOT / "tex" / "falls.npz", **F); out["ices"] = ni; f = S.ROOT / "tex" / f"mesh_water_{a.px:g}.npz"; keep.savez(f, pool=pool().astype("f4"), foot=np.array(foot), **out); print(f"{f.name} {nf} falls {[len(F[f'life{i}']) for i in range(nf)]} drops, {ni} masses of ice {[len(out[f'ice{i}']) for i in range(ni)]} points, {time.time() - t:.0f} s")
