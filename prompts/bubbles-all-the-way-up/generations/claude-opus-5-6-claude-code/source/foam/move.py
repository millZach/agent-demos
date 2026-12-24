"""The moving foam, for everybody who needs it. Works in Blender's Python and in py/bin/python (numpy only; a small C helper is built by itself).

    from move import Foam                         # sys.path must contain <project>/foam
    f = Foam()                                    # reads out/foam/net.npz, sim.npz, moves/*.npy
    V = f.walls(t)                                # (n, 3) float32, metres: every point of the walls at film second t (48.6 to 61.7; 57.6 = still 1)
    f.Q, f.A, f.B, f.seam, f.deg                  # what never changes: faces, the two bubbles of each face (0 = air outside), seam edges, how many seams meet in a point
    alive = f.alive(t)                            # which faces exist at t (walls burst, some bubbles exist only for a while)
    own = f.owner(t)                              # own[A], own[B] = who is one bubble with whom at t
    b = f.bind(P)                                 # ANY points (n, 3), metres, given where they are in still 1 (galaxies, water, drops): bound once ...
    P_t = f.carry(b, t)                           # ... and carried along with the foam. Smooth in time and place, ids stay
Frame: the one of still 1 (metres, seen from -y). f.place = 4x4 matrix that brings it into the place "foam" of src/path.py, where src/stage.py's camera is (put it on your objects: o.matrix_world = Matrix(f.place) @ o.matrix_world)."""
import ctypes, glob, os, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.environ.get("PLANCK", os.path.dirname(HERE)); sys.path[:0] = [HERE, ROOT + "/src"]
import path
from plan import *
OUT = ROOT + "/out/foam"; REACH = 8.                     # moves are stored as whole numbers, 32767 = 8 mm

def _helper():
    so = OUT + "/carry.so"; src = HERE + "/carry.c.txt"
    if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(src): tmp = f"{so}.{os.getpid()}"; subprocess.run(["gcc", "-O3", "-march=native", "-ffast-math", "-fopenmp", "-shared", "-fPIC", "-x", "c", src, "-o", tmp, "-lm"], check=True); os.replace(tmp, so)
    return ctypes.CDLL(so)
_p = lambda a: a.ctypes.data_as(ctypes.c_void_p)

# ---------------------------------------------------------------- where still 1 stands in the film: its camera must become the film's camera at 57.6 s
def _rot(a, ax): a = np.radians(a); c, s = np.cos(a), np.sin(a); i, j = {"X": (1, 2), "Y": (2, 0), "Z": (0, 1)}[ax]; M = np.eye(4); M[i, i] = M[j, j] = c; M[i, j] = -s; M[j, i] = s; return M
def film_camera(t): y, p = path.drift(t); T = np.eye(4); T[1, 3] = -path.distance("foam", t); return _rot(path.TURN["foam"], "Y") @ _rot(y, "Z") @ _rot(-p, "X") @ T @ _rot(90, "X") @ _rot(path.roll(t), "Z")
def _still(): at, f, s, u, _ = still_camera(); M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = s, u, -f, at * 1e-3; return M
PLACE = film_camera(STILL) @ np.linalg.inv(_still()); CENTRE = (np.linalg.inv(PLACE) @ (0, 0, 0, 1))[:3]          # CENTRE: the point the film backs away from, in the frame of still 1 (metres)

class Foam:
    def __init__(s, reach=.62, K=16):
        s.so = _helper(); z = np.load(OUT + "/net.npz"); s.V0, s.Q, s.A, s.B, s.seam, s.deg, s.fine, s.known = [z[k] for k in ("V", "Q", "A", "B", "seam", "deg", "fine", "known")]; s.R = z["R"]; s.new = dict(zip(z["names"].tolist(), z["new"].tolist())); s.NB = int(max(s.A.max(), s.B.max())) + 1; m = np.load(OUT + "/sim.npz"); s.X = m["X"].astype(np.float32); s.reach, s.K = reach, K; s.place = PLACE; s._n = {}; s._w = {}
        f = sorted(glob.glob(f"{OUT}/{os.environ.get('MOVES', 'moves')}/*.npy")); s.times = np.round(np.array([int(os.path.basename(x)[:-4]) for x in f]) * .72) / 720.; s.files = f; s.key = np.minimum(s.A, s.B).astype(np.int64) * 100000 + np.maximum(s.A, s.B); s.go = s._going(); s.b = None; s.off = None
    # ---- what bursts
    def _going(s):
        """the walls that go: name -> faces, distance of each (mm) from where the hole begins, the largest, when"""
        r = {}; c = lambda i: s.V0[s.Q[i]].mean(1); full = lambda a, b: min(a, b) * 100000 + max(a, b)
        def add(name, key, t, off=(0, 0, 0)): i = np.nonzero(s.key == key)[0]; x = c(i); p = x.mean(0) + off; p = x[np.argmin(np.linalg.norm(x - p, axis=1))]; d = np.linalg.norm(x - p, axis=1); r[name] = (i, d, float(d.max()), t, p)
        for e in POPS:
            n, o = s.new.get(e["name"]), e.get("of")
            if e["kind"] == "split": add(e["name"], full(o, n), e["t"], (0, -.9, .3))
            if e["kind"] == "front": add(e["name"], n, e["t"], (.3, 0, .3))
            if e["kind"] == "burst": add(e["name"], o, e["t"], (.8, 0, .6))
            if e["kind"] == "tunnel": add(e["name"], o, e["t"], (.5, 0, .5))
        return r
    def alive(s, t):
        a = np.ones(len(s.Q), bool)
        for i, d, R, tp, _ in s.go.values():
            if t > tp: a[i] = d > R * 1.02 * (t - tp) / HOLE
        return a
    def owner(s, t):
        g = np.arange(s.NB)
        for e in POPS:
            n, o = s.new.get(e["name"]), e.get("of")
            if t < e["t"]: continue
            if e["kind"] == "split": g[n] = o
            if e["kind"] == "front": g[n] = 0
            if e["kind"] in ("burst", "tunnel"): g[o] = 0
        return g
    # ---- movement of the net at t (mm)
    def _load(s, i):
        if i not in s._n:
            if len(s._n) > 5: s._n.pop(next(iter(s._n)))
            s._n[i] = np.load(s.files[i]).astype(np.float32) * (REACH / 32767)
        return s._n[i]
    def net(s, t):
        """at 57.6 s the foam is exactly still 1: what the swinging has left over at that moment is taken off, softly, over half a second before and after"""
        u = (t - STILL) / .6; b = (1 - u * u) ** 2 if abs(u) < 1 else 0.; D = s._net(t)
        if b:
            if s.off is None: s.off = s._net(STILL).copy()
            D = D - np.float32(b) * s.off
        return D
    def _net(s, t):
        T = s.times; t = min(max(t, T[0]), T[-1]); i = int(np.clip(np.searchsorted(T, t, "right") - 1, 0, len(T) - 2)); h = T[i + 1] - T[i]; u = (t - T[i]) / h
        if u < 1e-4: return s._load(i)
        if u > 1 - 1e-4: return s._load(i + 1)
        p0, p1 = s._load(i), s._load(i + 1); a = (p1 - s._load(i - 1)) / (T[i + 1] - T[i - 1]) * h if i else p1 - p0; b = (s._load(i + 2) - p0) / (T[i + 2] - T[i]) * h if i + 2 < len(T) else p1 - p0
        return ((1 + 2 * u) * (1 - u) ** 2 * p0 + u * (1 - u) ** 2 * a + u * u * (3 - 2 * u) * p1 + u * u * (u - 1) * b).astype(np.float32)
    # ---- points that go along
    def bind(s, P, K=None, reach=None):
        P = np.ascontiguousarray(np.asarray(P, np.float32) * 1e3); K = K or s.K; ix = np.empty((len(P), K), np.int32); w = np.empty((len(P), K), np.float32); s.so.bind(_p(P), ctypes.c_long(len(P)), _p(s.X), ctypes.c_long(len(s.X)), ctypes.c_double(reach or s.reach), K, _p(ix), _p(w)); return P, ix, w
    def carry(s, b, t):
        P, ix, w = b; D = np.ascontiguousarray(s.net(t)); out = np.empty_like(P); s.so.carry(_p(D), _p(ix), _p(w), ix.shape[1], ctypes.c_long(len(P)), _p(out)); return s.finish(out, t, P)
    def finish(s, X, t, add=None):
        """growth of the whole foam, bend of the sheet, metres (plan.bend and plan.grown, in C)"""
        X = np.ascontiguousarray(X, np.float32); s.so.finish(None if add is None else _p(add), _p(X), ctypes.c_long(len(X)), _p(np.array([*MID, *WALL, *(CENTRE * 1e3), grown(t) * 1e-3], np.float64))); return X
    def walls(s, t):
        if s.b is None: s.b = s.bind(s.V0 * 1e-3)
        return s.carry(s.b, t)
class Looks:
    """which way a surface looks: n = Looks(f, F, X, exact) once, n(X_t) for every picture. exact = the true direction of every point where the surface is at X; what the net itself does not know of it is added to the net's own direction, so it turns along with the foam"""
    def __init__(s, f, F, X, exact):
        s.so = f.so; s.F = np.ascontiguousarray(F, np.int32); n = s.n = len(X); s.start, s.list, s.fn = np.empty(n + 1, np.int32), np.empty(s.F.size, np.int32), np.empty((len(F), 3), np.float32); s.so.around(_p(s.F), ctypes.c_long(len(F)), ctypes.c_long(n), _p(s.start), _p(s.list)); a = s.plain(X); s.more = exact * np.where((exact * a).sum(1) < 0, -1, 1).astype(np.float32)[:, None] - a
    def plain(s, X): X = np.ascontiguousarray(X, np.float32); r = np.empty((s.n, 3), np.float32); s.so.looks(_p(X), _p(s.F), ctypes.c_long(len(s.F)), ctypes.c_long(s.n), _p(s.start), _p(s.list), _p(s.fn), _p(r)); return r
    def __call__(s, X): return s.plain(X) + s.more
if __name__ == "__main__":
    import time
    t0 = time.time(); f = Foam(); print("centre (mm)", (CENTRE * 1e3).round(3), "frames", len(f.times), f.times[[0, -1]]); f.walls(57.6); print(f"bound {time.time() - t0:.1f} s"); a = time.time(); V = f.walls(57.61); print(f"moved {len(V)} points in {time.time() - a:.2f} s"); W = f.walls(STILL); d = np.linalg.norm(W - bend(f.V0.copy()) * 1e-3, axis=1) * 1e3; print("away from still 1 at 57.6 (mm), half, 99 %, most:", np.percentile(d[f.known], [50, 99, 100]).round(3))
