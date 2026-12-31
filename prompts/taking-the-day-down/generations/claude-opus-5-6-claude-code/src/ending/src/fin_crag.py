"""The summit rock for the whole camera movement: carved exactly as crag.py carves it for the stills, 12.5 cm where the camera comes near, 25 cm and 50 cm farther off. Neighbouring squares overlap a little, so no crack can open between two sizes.
python fin_crag.py [near=190] [mid=345]     reads data/fin/tiles.npz, writes data/fin/rock_<size>.npz (V, F, snow) and data/fin/peak_dip.npy"""
import sys, time
import numpy as np, warp as wp
from scipy.ndimage import gaussian_filter, distance_transform_edt
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
from crag import *
from concurrent.futures import ThreadPoolExecutor

TILE = 24.


def carve_all(tiles, cell, over, z, h, n_, dip, nz):
    """over: metres that every square reaches beyond its own border."""
    x0, y0, d, nx, ny = grid('peak'); M = rot('x', 13) @ rot('y', -9) @ rot('z', 34); V, F, count = [], [], 0; s = int(round(TILE / d)); e = int(round(over / cell)); m = int(round(TILE / cell)) + 1 + 2 * e
    for t in tiles:
        i, j = (t % 1000) * s, (t // 1000) * s; zz = z[max(j - 3, 0):j + s + 4, max(i - 3, 0):i + s + 4]; lo = np.floor(zz.min()) - 9; k = int((zz.max() + 2 - lo) / cell) + 2; o = np.array([x0 + i * d - e * cell, y0 + j * d - e * cell, lo]); a = wp.zeros((m, m, k), dtype=float, device=dev); wp.launch(carve, (m, m, k), [a, h, n_, wp.vec3(*o), cell, wp.mat33(*M.ravel()), wp.mat33(*M.T.ravel())], device=dev); v, tr = wp.MarchingCubes.extract_surface_marching_cubes(a, threshold=0.); v, tr = v.numpy(), tr.numpy().reshape(-1, 3)
        if len(tr): V.append(v.astype(np.float64) * cell + o); F.append(tr.astype(np.int64) + count); count += len(v)
        del a
    V = np.vstack(V); F = np.vstack(F)
    if not e:          # one surface where squares of the same size meet
        key = np.round((V - V.min(0)) / .004).astype(np.int64); key = (key[:, 0] * 2_000_003 + key[:, 1]) * 200_003 + key[:, 2]; _, first, inv = np.unique(key, return_index=True, return_inverse=True); V = V[first]; F = inv.ravel()[F]
    F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]; at = lambda V: (np.clip(((V[:, 1] - y0) / d - .5).round().astype(int), 0, ny - 1), np.clip(((V[:, 0] - x0) / d - .5).round().astype(int), 0, nx - 1)); q = at(V); deep = V[:, 2] < z[q] - dip[q] - 1.5; V, F, _ = keep(V, F, ~deep[F].all(1)); q = at(V)
    part = connected_components(csr_matrix((np.ones(len(F) * 2, np.int8), (np.r_[F[:, 0], F[:, 1]], np.r_[F[:, 1], F[:, 2]])), (len(V), len(V))), directed=False)[1]; foot = np.full(part.max() + 1, 99.); np.minimum.at(foot, part, V[:, 2] - z[q] + dip[q]); size = np.bincount(part); loose = ((foot > -.4) & (size < size.max() // 4) | (size < 60))[part]; V, F, _ = keep(V, F, ~loose[F].any(1))
    net = [wp.array(a, dtype=int, device=dev) for a in neighbours(len(V), F)]; V = smooth(V, net, (.5, -.53) * 2).astype(np.float64); Q = smooth(V, net, [.6] * max(4, int(round(.75**2 / (.6 * (1.04 * cell)**2))))).astype(np.float64) if cell < .3 else V; up = normal(Q, F)[:, 2] if cell < .3 else normal(smooth(V, net, [.6] * 4), F)[:, 2]; n = lambda w, sd: gnoise((V[:, 0] / w + .37 * V[:, 2] / w).astype(np.float32), (V[:, 1] / w - .29 * V[:, 2] / w).astype(np.float32), sd)
    deep = -.24 + .60 * ramp(up, .50, .84) + .20 * n(4.5, 311) + .08 * n(1.1, 312); over_ = Q[:, 2] + deep - V[:, 2]; snow = ramp(over_, -.02, .05) * (up > .40); V[:, 2] += np.maximum(over_, 0) * (up > .40); return V.astype(np.float32), F.astype(np.int32), snow.astype(np.float32)


if __name__ == '__main__':
    kv = dict(a.split('=') for a in sys.argv[1:]); a, b = float(kv.get('near', 190)), float(kv.get('mid', 345)); t0 = time.time(); q = np.load(f'{DATA}/fin/tiles.npz'); T, near = q['tiles'], q['near']; still = q['still'] < 1e8; x0, y0, d, nx, ny = grid('peak'); z = np.load(f'{DATA}/peak.npy').astype(np.float32); zs = gaussian_filter(z, 2.4); gy, gx = np.gradient(zs, d); nz = (1 / np.sqrt(1 + gx * gx + gy * gy)).astype(np.float32)
    def pack(v): L = Lev(); L.h = wp.array(v, dtype=float, device=dev); L.x0, L.y0, L.d, L.on = x0, y0, d, 1; return L
    X, Y = np.meshgrid(np.arange(nx), np.arange(ny)); s = int(round(TILE / d)); sq = X // s + 1000 * (Y // s); dip = np.load(f'{DATA}/peak_dip_band.npy').astype(np.float32); np.save(f'{DATA}/fin/peak_dip.npy', dip); h, n_ = pack(z), pack(nz); sets = {'fine': (T[near < a], .125, 0.), 'mid': (T[(near >= a) & (near < b)], .25, .5), 'far': (T[(near >= b) & (near < 1e9)], .5, .5)}
    for name, (t, cell, over) in sets.items(): V, F, snow = carve_all(t, cell, over, z, h, n_, dip, nz); np.savez(f'{DATA}/fin/rock_{name}.npz', V=V, F=F, snow=snow); print(f'{name}: {len(t)} squares, {len(V)/1e6:.2f} M points, {len(F)/1e6:.2f} M triangles, snow {100*(snow > .5).mean():.0f} %, {time.time()-t0:.1f} s', flush=True)
    print('finished')
