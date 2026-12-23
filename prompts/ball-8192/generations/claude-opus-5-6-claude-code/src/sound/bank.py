"""Cuts the recordings in raw/ into takes that begin exactly on the hit -> bank.npz (keys kind/number, plus kind/src)."""
import sys, numpy as np; sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
from lib import *
from concurrent.futures import ThreadPoolExecutor
def hits(f, n=99, dmax=.4, lo=None, hi=None, a=0, d=None, rise=14, floor=-34, gap=.06, best="clean", dmin=.012):
    """All separate hits of a recording: strong rise, quiet before it, ends when it has died away or the next one comes."""
    x = load(f, a, d)
    if len(x) < 100: return []
    x = np.nan_to_num(x); x = filt(x, lo or 40, hi); m = np.abs(x).max(1); e = ldb(maximum_filter1d(m, 96)[::48]); k = len(e); pre = minimum_filter1d(e, 25, origin=12)
    c = [i for i in range(1, k - 2) if e[i] - pre[i] > rise and e[i] >= e[max(0, i - 3):i + 6].max() - .01]; out = []; last = -9e9
    for i in sorted(c, key=lambda i: -e[i]):
        if any(abs(i - j) < gap * 1000 for j, _ in out): continue
        out.append((i, e[i] - pre[i]))
    out.sort(); R = []
    top = max((e[i] for i, _ in out), default=0)
    for q, (i, r) in enumerate(out):
        s = i * 48; w = m[max(0, s - 480):s + 480]; pk = w.max(); on = max(0, s - 480) + int(np.argmax(w > .16 * pk)); on = max(0, on - 14)
        nx = out[q + 1][0] * 48 - 400 if q + 1 < len(out) else len(x); L = min(int(dmax * SR), nx - on, len(x) - on)
        if L < dmin * SR: continue
        z = x[on:on + L]; ev = ldb(maximum_filter1d(np.abs(z).max(1), 480)); q2 = np.nonzero(ev > ldb(pk) + floor)[0]; L = min(L, q2[-1] + 480) if len(q2) else L
        z = ease(z[:L], .0002, min(.03, L / SR * .4)); R.append((e[i] - top * 0, r, z / pk))
    if len(R) > n: R = sorted(R, key=lambda v: -(v[1] + .4 * v[0]))[:n]
    return [z for _, _, z in R]
def cut(f, a, d, lo=None, hi=None, i=.002, o=.05):
    x = filt(np.nan_to_num(load(f, a, d)), lo or 25, hi); x = ease(x, i, o); return x / max(np.abs(x).max(), 1e-6)
if __name__ == "__main__":
    from kinds import KINDS
    B = {}
    def one(kv):
        k, L = kv; T = []; S = []
        for f, how, kw in L:
            try: z = hits(f, **kw) if how == "hits" else [cut(f, **kw)]
            except FileNotFoundError: print("MISSING", k, f); continue
            z = [q for q in z if len(q) > 200]; T += z; S += [f] * len(z)
        return k, T, S
    with ThreadPoolExecutor(12) as e:
        for k, T, S in e.map(one, KINDS.items()):
            for i, z in enumerate(T): B[f"{k}/{i}"] = z.astype("f4")
            B[f"{k}/src"] = np.array(S); L = [len(z) / SR for z in T]
            print(f"{k:12s}{len(T):4d} takes, {np.median(L) if L else 0:.2f} s middle, longest {max(L, default=0):.2f}  " + " ".join(f"{f}:{S.count(f)}" for f in dict.fromkeys(S)))
    np.savez(HERE + "/bank.npz", **B)
