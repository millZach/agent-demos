"""Which 24 m squares of the summit rock does the camera of the ending see, and from how near?   python fin_tiles.py      writes data/fin/tiles.npz (number, nearest distance, seen by the still of the band, seen in the ending)"""
import time
import numpy as np, warp as wp
from layout import *
from land import *
from fin_time import *

T = 24.


@wp.kernel
def sees(p: wp.array(dtype=wp.vec3), n: wp.array(dtype=wp.vec3), rock: wp.uint64, L: Land, eye: wp.vec3, R: wp.vec3, U: wp.vec3, F: wp.vec3, tx: float, ty: float, best: wp.array(dtype=float)):
    i = wp.tid(); v = p[i] - eye; z = wp.dot(v, F)
    if z < 1. or wp.abs(wp.dot(v, R)) > z * tx or wp.abs(wp.dot(v, U)) > z * ty: return
    l = wp.length(v); q = v / l
    if wp.dot(q, n[i]) > .1 or wp.mesh_query_ray(rock, eye, q, l - .8).result: return
    best[i] = wp.min(best[i], l)


if __name__ == '__main__':
    wp.config.quiet = True; wp.init(); dev = 'cuda:0'; q = np.load(f'{DATA}/rocks_peak.npz'); V, F = q['V'], q['F']; c = V[F].mean(1); n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9); A = lambda a, t=wp.vec3: wp.array(np.ascontiguousarray(a, np.float32), dtype=t, device=dev); rock = wp.Mesh(points=A(V), indices=wp.array(F.ravel().astype(np.int32), dtype=int, device=dev)); L = land(dev); x0, y0, *_ = grid('peak'); num = np.floor((c[:, 0] - x0) / T).astype(int) + 1000 * np.floor((c[:, 1] - y0) / T).astype(int); P, N_ = A(c), A(n)

    def nearest(cams):
        b = wp.full(len(c), 1e9, dtype=float, device=dev)
        for k in cams: r, u, f = cam_axes(k); tx = 18 / k['lens'] * 1.06; wp.launch(sees, len(c), [P, N_, rock.id, L, *(wp.vec3(*[float(a) for a in v]) for v in (k['pos'], r, u, f)), tx, tx * 9 / 16 * 1.04, b], device=dev)
        return b.numpy()
    film = nearest([cam(t) for t in np.arange(18.6, 28.01, .1)]); still = nearest([SHOTS['band']]); tiles = np.unique(num); at = np.searchsorted(tiles, num); near = np.full(len(tiles), 1e9); np.minimum.at(near, at, film); nb = np.full(len(tiles), 1e9); np.minimum.at(nb, at, still); pts = np.bincount(at)
    for a, b in ((0, 80), (80, 110), (110, 155), (155, 220), (220, 300), (300, 500), (500, 2000), (2000, 1e10)): k = (near >= a) & (near < b); print(f'{a:.0f} to {b:.0f} m: {k.sum()} squares, {pts[k].sum()/1e6:.2f} M triangles of 50 cm; {(k & (nb < 1e8)).sum()} of them in the still')
    np.savez(f'{DATA}/fin/tiles.npz', tiles=tiles, near=near, still=nb); print('finished')
