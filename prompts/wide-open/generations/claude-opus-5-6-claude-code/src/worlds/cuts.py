"""Which petals of the flower cut through each other? Runs with plain Python on any machine, no Blender: python worlds/cuts.py 43.0 43.6
Looks at the flower from the front in a log-polar grid and compares the heights of every two petals that overlap. A pair is bad when each is in front of the other somewhere."""
import sys, types, math, os
import numpy as np
here = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [here, os.path.join(here, "..", "src")]


class Matrix(np.ndarray):
    def __new__(c, a): return np.asarray(a, float).view(c)
    @staticmethod
    def Rotation(a, n, ax):
        m = np.eye(4); c, s = math.cos(a), math.sin(a); i, j = {"X": (1, 2), "Y": (2, 0), "Z": (0, 1)}[ax]; m[i, i] = m[j, j] = c; m[i, j], m[j, i] = -s, s; return Matrix(m)
    @staticmethod
    def Translation(v): m = np.eye(4); m[:3, 3] = v; return Matrix(m)
    @staticmethod
    def Diagonal(v): return Matrix(np.diag(v))


def stub():
    b = types.ModuleType("bpy"); b.data = b.context = b.types = b.ops = b.app = types.SimpleNamespace(); mu = types.ModuleType("mathutils"); mu.Matrix = Matrix; mu.Vector = lambda v: np.array(v, float); mu.Euler = mu.Quaternion = object; mu.noise = types.SimpleNamespace(); sys.modules.setdefault("bpy", b); sys.modules.setdefault("mathutils", mu)


DR, DT = .022, 2 * math.pi / 420


def field(F, p, t, n=150):
    """Heights of one petal in the grid: dictionary-free, as sorted cell numbers and mean height, m."""
    a = max(F.shape_age(p["ring"], t, p["i"]), 0) * F.LATE[p["var"]]; v, u = np.meshgrid(np.linspace(.02, .995, n), np.linspace(-1, 1, n), indexing="ij"); q = F.sheet(u.ravel(), v.ravel(), a, 4 * p["ring"] + p["var"], p["lay"]); M = np.asarray(F.petal_matrix(p, t)); P = q @ M[:3, :3].T + M[:3, 3]
    r = np.hypot(P[:, 0], P[:, 1]); ok = r > .2; P, r = P[ok], r[ok]; k = np.floor(np.log(r) / DR).astype(int) + 200; w = np.floor((np.arctan2(P[:, 1], P[:, 0]) + math.pi) / DT).astype(int) % 420; c = k * 420 + w
    u_, inv = np.unique(c, return_inverse=True); z = np.full(len(u_), -1e9); np.maximum.at(z, inv, P[:, 2]); return u_, z


def cuts(F, petals, t, lo=.6, rmax=4.0):
    """Every bad pair: (share of the overlap that is on the wrong side, cells, ring a, i, ring b, i)."""
    live = [p for p in petals if F.age(p["ring"], t) > lo and F.reach(F.age(p["ring"], t)) < rmax * 1.4]; H = [field(F, p, t) for p in live]; bad, n = [], 0
    for x in range(len(live)):
        for y in range(x + 1, len(live)):
            if abs(F.order(live[x]["ring"]) - F.order(live[y]["ring"])) > 3: continue
            c, i, j = np.intersect1d(H[x][0], H[y][0], assume_unique=True, return_indices=True)
            if len(c) < 6: continue
            n += 1; d = H[x][1][i] - H[y][1][j]; w = min((d > 0).sum(), (d < 0).sum())
            if w > 3: bad.append((w / len(c), int(w), live[x]["ring"], live[x]["i"], live[y]["ring"], live[y]["i"], float(np.abs(d).max())))
    return sorted(bad, key=lambda b: -b[1]), n


if __name__ == "__main__":
    stub(); import flower as F
    P = F.petal_list()
    for t in [float(a) for a in sys.argv[1:]]:
        b, n = cuts(F, P, t); same = [x for x in b if x[2] == x[4]]; print(f"t {t}: {len(b)} of {n} pairs cut, cells {sum(x[1] for x in b)}; in one ring {len(same)} ({sum(x[1] for x in same)}), between rings {len(b) - len(same)} ({sum(x[1] for x in b if x[2] != x[4])}), ages", [round(F.age(j, t), 1) for j in range(F.RINGS)])
        for x in b[:8]: print("   share %.2f cells %d  ring %d petal %d  x  ring %d petal %d  height %.2f" % x)
