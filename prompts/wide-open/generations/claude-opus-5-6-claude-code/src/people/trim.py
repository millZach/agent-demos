"""People: hair never comes out through a shirt.
python people/trim.py seat phase [measure]     strands end where they first go under the cloth, at any time of the scene: people/cache/trim_<seat>_<phase>.npz, read by asset.py
Ends of long hair go with the chest, roots with the head, so a turned head pulls the middle of a strand through the collar: it used to come out again on the shoulder as a dark spot."""
import sys, os; sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/people"]
import numpy as np, cast
from scipy.spatial import cKDTree
ROOT = "/root/work/wideopen"; IX = cast.IX
TIMES = dict(sit=np.arange(0, 21, 1.0), late=np.concatenate([np.arange(58.2, 66, .55), np.arange(66, 72.4, .45)]))


def shirt(k, ph, d, t):
    """Points and outward normals of the shirt at time t."""
    n = [str(q) for q in d["clothes"] if str(q) in ("c_top", "c_blouse", "c_shirt", "c_tunic")] or [str(q) for q in d["clothes"] if "bead" not in str(q)][:1]; n = n[0]; V, F, w = d[n + "_v"].astype(float), d[n + "_f"], d[n + "_w"].astype(float); f = f"{ROOT}/assets/people_move/{k}_{n}.npy"
    if ph == "late" and t < 66 and os.path.exists(f):
        T = np.load(f"{ROOT}/assets/people_move/{k}_T.npy"); X = np.load(f, mmap_mode="r"); i = int(np.clip(np.searchsorted(T, t) - 1, 0, len(T) - 2)); u = np.clip((t - T[i]) / (T[i + 1] - T[i]), 0, 1); V = X[i].astype(float) * (1 - u) + X[i + 1] * u
    else:
        M = cast.world(k, t) @ np.linalg.inv(cast.ref(k, 66.0 if ph == "late" else 4.0)); V = np.einsum("nb,bij,nj->ni", w, M[:, :3, :3], V) + w @ M[:, :3, 3]
    q = V[F]; fn = np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]); N = np.zeros_like(V); [np.add.at(N, F[:, i], fn) for i in range(4)]; N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12; fn /= np.linalg.norm(fn, axis=1, keepdims=True) + 1e-12
    e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]), 1); u_, c = np.unique(e, axis=0, return_counts=True); rim = np.zeros(len(V), bool); rim[u_[c == 1].ravel()] = True
    return np.concatenate([V, q.mean(1)]), np.concatenate([N, fn]), np.concatenate([rim, rim[F].any(1)]), n


def euler(m):
    return m


def strands(k, S, t):
    """Strands in the room at time t, the way asset.py and api.py move them. S in head space, metres."""
    p = cast.person(k); W = cast.world(k, t); H = np.eye(4); H[:3, 3] = p.hc; Mh, Mc = W[IX["head"]] @ H, W[IX["chest"]] @ H; low = np.clip((-S[..., 2] / p.hs - .085) / .10, 0, 1); low = (low * low * (3 - 2 * low))[..., None]
    a, b = S @ Mh[:3, :3].T + Mh[:3, 3], S @ Mc[:3, :3].T + Mc[:3, 3]; return a * (1 - low) + b * low


def under(k, ph, d, S, t, way=False):
    """How deep every point lies under the shirt (metres, positive = under it)."""
    X = strands(k, S, t); C, N, rim, n = shirt(k, ph, d, t); D, i = cKDTree(C).query(X.reshape(-1, 3), distance_upper_bound=.035, workers=2); ok = i < len(C); i = np.where(ok, i, 0); s = -((X.reshape(-1, 3) - C[i]) * N[i]).sum(1); s[~ok] = np.where(False, 0, -1.); s[rim[i] & ok] = -.5
    if way:
        return s.reshape(S.shape[:2]), N[i].reshape(S.shape)
    return s.reshape(S.shape[:2])


def lift(k, ph, d, S, times, gap=.005, rounds=5):
    """Long hair lies on the blouse: what is under it comes out along its normals, smoothly along the strand."""
    p = cast.person(k); S = S.copy()
    for it in range(rounds):
        best = np.zeros(S.shape[:2]); D = np.zeros_like(S); low = np.clip((-S[..., 2] / p.hs - .085) / .10, 0, 1); low = low * low * (3 - 2 * low)
        for t in times:
            s, n = under(k, ph, d, S, t, True); need = np.where(s > -.3, np.clip(s + gap, 0, .032), 0.); W = cast.world(k, t); A = (1 - low)[..., None, None] * W[IX["head"]][:3, :3] + low[..., None, None] * W[IX["chest"]][:3, :3]; dS = np.einsum("nmji,nmj->nmi", A, n * need[..., None]); m = need > best; D[m] = dS[m]; best = np.maximum(best, need)
        for _ in range(3):
            D[:, 1:-1] = .25 * D[:, :-2] + .5 * D[:, 1:-1] + .25 * D[:, 2:]; D[:, -1] = .4 * D[:, -2] + .6 * D[:, -1]
        D[:, :4] = 0; S += D * 1.1
    return S


def cut(S, first):
    """Strands shortened to the point `first` (a fraction of their steps), same number of points."""
    m = S.shape[1]; u = np.linspace(0, 1, m)[None] * first[:, None]; j = np.minimum(u.astype(int), m - 2); w = (u - j)[..., None]; r = np.arange(len(S))[:, None]; return S[r, j] * (1 - w) + S[r, j + 1] * w


def spots(s, seen=.0015):
    """Strands that come out of the shirt again after having gone in."""
    ins = np.maximum.accumulate(s > .001, axis=1); return (ins & (s < -seen) & (s > -.4)).any(1)


if __name__ == "__main__":
    k, ph = int(sys.argv[1]), sys.argv[2]; d = np.load(f"{ROOT}/people/cache/body_{k}_{ph}.npz"); hf = [f for f in (f"{ROOT}/people/cache/hair{k}.npz", f"{ROOT}/people/cache/hair_{k}.npz") if os.path.exists(f)][0]; H = np.load(hf); p = cast.person(k); out = {}
    print(k, ph, "clothes", [str(q) for q in d["clothes"]], "hair", [str(H[f"n{j}"]) for j in range(sum(q.startswith("s") for q in H.files))])
    for j in range(sum(q.startswith("s") for q in H.files)):
        S = H[f"s{j}"].astype(float) * p.hs
        if (-S[..., 2] / p.hs).max() < .09 or str(H[f"n{j}"]) in ("beard", "brows", "moustache"):
            continue
        m = S.shape[1]; first = np.full(len(S), m - 1.); a = []
        if k == 5:                                                                 # her hair is not cut, it is laid on the blouse
            T = np.array([3., 5.5, 10.5, 16.]) if ph == "sit" else np.array([59.6, 61.2, 62.6, 66.5, 69.4]); N = lift(k, ph, d, S, T); print("lifted: points under the blouse", [int((under(k, ph, d, S, t) > .001).sum()) for t in T], "->", [int((under(k, ph, d, N, t) > .001).sum()) for t in T], "moved at most %.1f cm" % (np.linalg.norm(N - S, axis=2).max() * 100)); out[f"s{j}"] = (N / p.hs).astype(np.float32); continue
        for t in TIMES[ph]:
            s = under(k, ph, d, S, t); a.append(spots(s).sum()); q = s > .001; f = np.where(q.any(1), q.argmax(1), m - 1); first = np.minimum(first, np.maximum(f, 3))
        print(str(H[f"n{j}"]), len(S), "strands; come out again:", a)
        if len(sys.argv) > 3:
            continue
        N = cut(S, first); L = lambda S: np.linalg.norm(np.diff(S, axis=1), axis=2).sum(1); b = []
        for t in TIMES[ph] + .2:
            b.append(spots(under(k, ph, d, N, t)).sum())
        print("  after the cut:", b, "| length cm, tenths of the strands", np.round(np.quantile(L(S), [.1, .5, .9]) * 100, 1), "->", np.round(np.quantile(L(N), [.1, .5, .9]) * 100, 1), "| shortened", int((first < m - 1).sum())); out[f"s{j}"] = (N / p.hs).astype(np.float32)
    if out:
        np.savez(f"{ROOT}/people/cache/trim_{k}_{ph}.npz", **out)
