"""surf.py: distance to the outer faces of the hero spine and of the ending near the cut, as grids (from the implicit shapes of the spine model). Out: tmp/surf.npz
   Then usable as a module: S = Surf('neuron'); S.d(P) distance (negative inside), S.n(P) direction out of the cell."""
import sys, os, numpy as np
T = '/root/work/insideyou/film/membrane/tmp'; LO, HI, H = np.array([-1.10, -3.30, 13.30]), np.array([.12, 3.60, 17.35]), .035
class Surf:
    def __init__(s, k):
        from scipy.ndimage import spline_filter
        s.c = spline_filter(np.load(f'{T}/surf.npz')[k].astype(float), order=3)
    def d(s, P):
        from scipy.ndimage import map_coordinates
        return map_coordinates(s.c, ((np.asarray(P, float) - LO) / H).T, order=3, prefilter=False, mode='nearest')
    def n(s, P, e=.012):
        P = np.asarray(P, float); g = np.stack([s.d(P + np.eye(3)[k] * e) - s.d(P - np.eye(3)[k] * e) for k in range(3)], 1); return g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)
    def to(s, P, level, n=3):
        for _ in range(n): P = P - s.n(P) * (s.d(P) - level)[:, None]
        return P
def main():
    os.makedirs(T, exist_ok=True); sys.argv = ['build.py', 'web', 'none']; sys.path.insert(0, '/root/work/insideyou/spine')
    import build as B; from multiprocessing import get_context
    n = np.ceil((HI - LO) / H).astype(int) + 1; G = np.stack(np.meshgrid(*[LO[k] + np.arange(n[k]) * H for k in range(3)], indexing='ij'), -1).reshape(-1, 3); print(n, len(G), flush=True)
    global F; F = dict(neuron=B.nt, fibre=B.ft, psd=B.psd); parts = np.array_split(G, 48); out = {}
    with get_context('fork').Pool(12) as p:
        for k in F: out[k] = np.concatenate(p.starmap(run, [(k, q) for q in parts])).reshape(n).astype('f4'); print(k, out[k].min(), out[k].max(), flush=True)
    np.savez(f'{T}/surf.npz', **out); r = Surf('neuron'); f = Surf('fibre')
    z = np.linspace(16, 17, 2001)
    for x, y in ((-.1, -1.05), (-.17, -1.05), (-.118, -1.008), (-.1, -1.4), (-.1, 0), (-.1, -.8)):
        P = np.c_[np.full(2001, x), np.full(2001, y), z]; a, b = r.d(P), f.d(P); print((x, y), 'spine face z', z[np.argmin(np.abs(a))].round(4), 'ending face z', z[np.argmin(np.abs(b))].round(4), 'n', r.n(P[[np.argmin(np.abs(a))]]).round(3))
def run(k, q): return F[k](q)
if __name__ == '__main__': main()
