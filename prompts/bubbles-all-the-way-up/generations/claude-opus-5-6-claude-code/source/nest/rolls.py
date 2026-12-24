"""nest, round 2: the little bubbles in the seams' thick rolls, one by one. PYTHONPATH=lib py/bin/python nest/rolls.py [x=1.05] [y=.16] [z=.62] [size=.0034] [roll=.0110]   after nest/big.py -> out/nest/rolls.npz
Only where the lens is sharp (the box x, y, z round the origin). Each remembers its seam edge and its place beside it.   e (edge), u (place along it), a, b (beside it), r, s (a random number)"""
import numpy as np, sys, time
from numba import njit
from scipy.spatial import cKDTree
O = "out/nest"; kw = dict(x.split("=") for x in sys.argv[1:]); BOX = np.array([float(kw.get("x", 1.05)), float(kw.get("y", .16)), float(kw.get("z", .62))]); SIZE, ROLL = float(kw.get("size", .0034)), float(kw.get("roll", .0110)); t0 = time.time(); rng = np.random.default_rng(5)
@njit(cache=True)
def throw(P, R, lo, n, h, k):
    head = np.full(n[0] * n[1] * n[2], -1, np.int32); nxt = np.full(len(P), -1, np.int32); ok = np.zeros(len(P), np.bool_)
    for i in range(len(P)):
        a, b, c = int((P[i, 0] - lo[0]) / h) + 1, int((P[i, 1] - lo[1]) / h) + 1, int((P[i, 2] - lo[2]) / h) + 1; good = True
        for x in range(a - 1, a + 2):
            for y in range(b - 1, b + 2):
                for z in range(c - 1, c + 2):
                    j = head[(x * n[1] + y) * n[2] + z]
                    while j >= 0:
                        if (P[i, 0] - P[j, 0]) ** 2 + (P[i, 1] - P[j, 1]) ** 2 + (P[i, 2] - P[j, 2]) ** 2 < (k * (R[i] + R[j])) ** 2: good = False; break
                        j = nxt[j]
                    if not good: break
                if not good: break
            if not good: break
        if good: q = (a * n[1] + b) * n[2] + c; nxt[i] = head[q]; head[q] = i; ok[i] = True
    return ok
def thick(V, seam, deg, roll):
    """radius of the roll at every point of a seam: more at the corners, uneven along the way"""
    n = len(V); c = np.maximum(np.bincount(seam.ravel(), minlength=n), 1); k = (deg >= 4).astype(np.float64); mean = lambda q: (np.bincount(seam[:, 0], q[seam[:, 1]], n) + np.bincount(seam[:, 1], q[seam[:, 0]], n)) / c
    for _ in range(9): k = np.maximum(k, mean(k) * .90)
    w = np.random.default_rng(2).normal(0, 1, n)
    for _ in range(3): w = (w + mean(w)) / 2
    return roll * (1 + 1.0 * k ** 2) * (1 + .55 * w / max(w[deg > 0].std(), 1e-9) * .5).clip(.55, 1.7)
def smooth(V, seam, n=9):
    """the seams come from a grid and have small steps: every point that has two neighbours moves towards their middle, junctions stay"""
    c = np.bincount(seam.ravel(), minlength=len(V)); two = np.nonzero(c == 2)[0]; o = np.argsort(seam.ravel(), kind="stable"); s = seam.ravel()[o]; at = np.searchsorted(s, two); other = seam[:, ::-1].ravel()[o]; a, b = other[at], other[at + 1]; V = V.copy()
    for i in range(n): k = .55 if i % 2 == 0 else -.32; V[two] += k * ((V[a] + V[b]) / 2 - V[two])
    k = .5
    for i in range(3): V[two] += k * ((V[a] + V[b]) / 2 - V[two])
    return V
def frame(d): a = np.where(np.abs(d[:, :1]) < .8, [[1., 0, 0]], [[0, 1., 0]]); e = np.cross(d, a); e /= np.linalg.norm(e, axis=1)[:, None] + 1e-12; return e, np.cross(d, e)
if __name__ == "__main__":
    z = np.load(f"{O}/foam.npz"); B, V = z["frame"], z["X"].astype(np.float64); seam, deg = z["seam"].astype(np.int64), z["deg"]; V0 = V; V = smooth(V, seam); say = np.linalg.norm(V - V0, axis=1)[deg > 0]; print("seams smoothed, moved", np.percentile(say, [50, 99, 100]).round(4)); R = thick(V, seam, deg, ROLL); a, b = V[seam[:, 0]], V[seam[:, 1]]; mid = (a + b) / 2 @ B; use = np.nonzero((np.abs(mid) < BOX).all(1))[0]; a, b = a[use], b[use]; l = np.linalg.norm(b - a, axis=1); ra, rb = R[seam[use, 0]], R[seam[use, 1]]; print("length of seams", l.sum().round(1), "rolls", np.percentile(R[seam[use]], [5, 50, 95]).round(4))
    vol = np.pi * ((ra + rb) / 2) ** 2 * l; cnt = 7. * vol * .6 / (4 / 3 * np.pi * (SIZE / 2) ** 3 * 1.6); e = np.repeat(np.arange(len(use)), rng.poisson(cnt)); r = SIZE / 2 * np.exp(rng.normal(-.02, .42, len(e))).clip(.45, 3.4); o = np.argsort(-r, kind="stable"); r = r[o]; e = e[rng.permutation(len(e))]; u = rng.random(len(e)); f, g = frame((b - a)[e] / l[e][:, None]); w = rng.random(len(e)) * 2 * np.pi; q = np.sqrt(rng.uniform(.18, 1., len(e))) * (ra[e] * (1 - u) + rb[e] * u) * 1.05; ca, cb = q * np.cos(w), q * np.sin(w); P = a[e] * (1 - u)[:, None] + b[e] * u[:, None] + f * ca[:, None] + g * cb[:, None]
    big = rng.choice(len(P), int(l.sum() * 9)); rb_ = np.sort(rng.uniform(.0052, .0135, len(big)) * rng.uniform(.65, 1, len(big)))[::-1]; keep = []                # single larger ones first, the small ones fill what is left
    for i, (p_, r_) in enumerate(zip(P[big], rb_)):
        if not keep or (np.linalg.norm(P[big[keep]] - p_, axis=1) > .93 * (rb_[keep] + r_)).all(): keep.append(i)
    PB, RB, IB = P[big[keep]], rb_[keep], big[keep]; d, j = cKDTree(PB).query(P, k=3, workers=8); clear = (d > .93 * (RB[np.minimum(j, len(RB) - 1)] + r[:, None])).all(1); clear[IB] = False;
    small = np.nonzero(clear)[0]
    h = 2 * .90 * r.max() * 1.001; lo = P.min(0); ok = np.zeros(len(P), bool); ok[small] = throw(P[small], r[small], lo, (np.ceil((P.max(0) - lo) / h) + 3).astype(np.int64), h, .90); ok[IB] = True; r[IB] = RB; print("thrown", len(P), "stay", ok.sum(), "large ones", len(IB), round(time.time() - t0, 1), "s"); np.savez(f"{O}/rolls.npz", e=use[e[ok]].astype(np.int32), u=u[ok].astype(np.float32), a=ca[ok].astype(np.float32), b=cb[ok].astype(np.float32), r=r[ok].astype(np.float32), s=rng.random(ok.sum()).astype(np.float32), P=P[ok].astype(np.float32), thick=R.astype(np.float32), box=BOX, ids=np.nonzero(deg > 0)[0].astype(np.int32), S=V[deg > 0].astype(np.float32))
