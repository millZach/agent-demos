"""The summit rock once more, as fine as the camera of this shot can see it: the same big blocks as in rocks.py, but with sharp breaks and two smaller sizes of block,
and with snow that has settled on it as a surface of its own instead of being painted on.
SHOT=band python crag.py [cell=.125]     writes data/rocks_peak_<shot>.npz: V, F, snow (0 stone, 1 snow). Whatever the camera cannot see stays as coarse as it was."""
import sys, time
import numpy as np, warp as wp
from layout import *
from land import Lev, bil
from rocks import block, soft, out, rot
from noise import gnoise

wp.config.quiet = True; wp.init(); dev = 'cuda:0'


@wp.kernel
def carve(f: wp.array3d(dtype=float), h: Lev, nz: Lev, o: wp.vec3, d: float, M: wp.mat33, Mi: wp.mat33):
    i, j, k = wp.tid(); p = o + wp.vec3(float(i), float(j), float(k)) * d; S = out(h, nz, p)
    if S > 3. or S < -16.: f[i, j, k] = wp.clamp(S + .6, -3., 3.); return
    w = M * (p + wp.vec3(soft(p / 19., 71), soft(p / 19., 72), soft(p / 19., 73)) * 2.2 + wp.vec3(soft(p / 5., 74), soft(p / 5., 75), soft(p / 5., 76)) * .45)
    c1, e1 = block(w, 15., 1.9, 11); a = c1 + (w - c1) * .30; m = a + (w - a) * .52; c2, e2 = block(m, 6.2, 1.7, 23); b = c2 + (m - c2) * .34; m2 = b + (w - b) * .30; c3, e3 = block(m2, 2.5, 1.35, 37); g = c3 + (m2 - c3) * .42
    m3 = g + (w - g) * .42; c4, e4 = block(m3, 1.05, 1.25, 53); g4 = c4 + (m3 - c4) * .40; m4 = g4 + (w - g4) * .42; c5, e5 = block(m4, .42, 1.1, 67); g5 = c5 + (m4 - c5) * .5          # what has broken off in smaller pieces
    V = out(h, nz, p + Mi * (g5 - w)); V = V + (e1[1] - .5) * 3.0 + (e2[1] - .5) * 1.9 + (e3[1] - .5) * .8 + (e4[1] - .5) * .42 + (e5[1] - .5) * .14
    V = V + 1.7 * wp.exp(-e1[0] / .26) + .9 * wp.exp(-e2[0] / .16) + .30 * wp.exp(-e3[0] / .09) + .10 * wp.exp(-e4[0] / .06) + .07 * soft(p / 1.6, 79) + .05 * soft(p / .7, 80) + .03 * soft(p / .3, 81)
    f[i, j, k] = wp.clamp(wp.max(S + .6, V + 1.5), -3., 3.)


@wp.kernel
def relax(x: wp.array(dtype=wp.vec3), y: wp.array(dtype=wp.vec3), at: wp.array(dtype=int), to: wp.array(dtype=int), k: float):
    i = wp.tid(); a = at[i]; b = at[i + 1]; s = wp.vec3(0., 0., 0.)
    for q in range(a, b): s = s + x[to[q]]
    y[i] = x[i] + (s / wp.max(float(b - a), 1.) - x[i]) * k


def neighbours(n, F): a, b = np.r_[F[:, 0], F[:, 1], F[:, 2]], np.r_[F[:, 1], F[:, 2], F[:, 0]]; return np.r_[0, np.cumsum(np.bincount(a, minlength=n))].astype(np.int32), b[np.argsort(a, kind='stable')].astype(np.int32)          # every edge is walked once in each direction


def smooth(V, net, steps):
    """steps: how far every point moves towards the middle of its neighbours, one number per round."""
    a, b = wp.array(V.astype(np.float32), dtype=wp.vec3, device=dev), wp.zeros(len(V), dtype=wp.vec3, device=dev)
    for k in steps: wp.launch(relax, len(V), [a, b, *net, float(k)], device=dev); a, b = b, a
    return a.numpy()


def normal(V, F): fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); n = np.stack([np.bincount(F.ravel(), np.repeat(fn[:, k], 3), len(V)) for k in range(3)], 1); return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def keep(V, F, tri): F = F[tri]; used = np.zeros(len(V), bool); used[F] = True; new = np.cumsum(used) - 1; return V[used], new[F].astype(np.int32), used


def ramp(v, a, b): t = np.clip((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def main(cell=.125, T=24.):
    from scipy.ndimage import gaussian_filter
    from scipy.sparse import csr_matrix
    from scipy.sparse.csgraph import connected_components
    t0 = time.time(); say = lambda *a: print(*a, f'{time.time()-t0:.1f} s', flush=True); x0, y0, d, nx, ny = grid('peak'); z = np.load(f'{DATA}/peak.npy').astype(np.float32); dip = np.load(f'{DATA}/peak_dip.npy'); q = np.load(f'{DATA}/rocks_peak.npz'); V0, F0 = q['V'], q['F']
    zs = gaussian_filter(z, 2.4); gy, gx = np.gradient(zs, d); nz = (1 / np.sqrt(1 + gx * gx + gy * gy)).astype(np.float32)
    # which squares of the summit this camera sees
    r, u, f = cam_axes(CAM); k = CAM['lens'] / 36 * CAM['size'][0]; c = V0[F0].mean(1); v = c - np.array(CAM['pos'], float); zc = v @ f; see = (zc > 1) & (np.abs(k * (v @ r) / np.maximum(zc, 1)) < CAM['size'][0] / 2 + 60) & (np.abs(k * (v @ u) / np.maximum(zc, 1)) < CAM['size'][1] / 2 + 60)
    bx, by = np.floor((c[:, 0] - x0) / T).astype(int), np.floor((c[:, 1] - y0) / T).astype(int); num = bx + 1000 * by; tiles = np.unique(num[see])
    if SHOT == 'band':          # so close to it all of the summit is this rock, the old surface steps back under it
        X, Y = np.meshgrid(x0 + (np.arange(nx) + .5) * d, y0 + (np.arange(ny) + .5) * d); v = np.stack([X, Y, z], 2) - np.array(CAM['pos'], np.float32); zg = v @ f; ok = (zg > 1) & (zg < 290) & (np.abs(k * (v @ r) / np.maximum(zg, 1)) < CAM['size'][0] / 2 + 60) & (np.abs(k * (v @ u) / np.maximum(zg, 1)) < CAM['size'][1] / 2 + 60); sq = np.floor((X - x0) / T).astype(int) + 1000 * np.floor((Y - y0) / T).astype(int); tiles = np.union1d(tiles, np.unique(sq[ok])); from scipy.ndimage import distance_transform_edt; dip = np.maximum(dip, np.minimum(9 / nz, 70) * ramp(distance_transform_edt(np.isin(sq, tiles)) * d, .5, 4.)).astype(np.float32); np.save(f'{DATA}/peak_dip{TAG}.npy', dip)
    say(f'{len(tiles)} squares of {T:.0f} m in sight, {zc[see].min():.0f} to {zc[see].max():.0f} m away')
    def pack(a): L = Lev(); L.h = wp.array(a, dtype=float, device=dev); L.x0, L.y0, L.d, L.on = x0, y0, d, 1; return L
    h, n_ = pack(z), pack(nz); M = rot('x', 13) @ rot('y', -9) @ rot('z', 34); V, F, count = [], [], 0; m = int(round(T / cell)) + 1; s = int(round(T / d)); assert abs(s * d - T) < 1e-6 and abs((m - 1) * cell - T) < 1e-6
    for t in tiles:
        i, j = (t % 1000) * s, (t // 1000) * s; zz = z[max(j - 1, 0):j + s + 2, max(i - 1, 0):i + s + 2]; lo = np.floor(zz.min()) - 9; k = int((zz.max() + 2 - lo) / cell) + 2; o = np.array([x0 + i * d, y0 + j * d, lo]); a = wp.zeros((m, m, k), dtype=float, device=dev); wp.launch(carve, (m, m, k), [a, h, n_, wp.vec3(*o), cell, wp.mat33(*M.ravel()), wp.mat33(*M.T.ravel())], device=dev); v, tr = wp.MarchingCubes.extract_surface_marching_cubes(a, threshold=0.); v, tr = v.numpy(), tr.numpy().reshape(-1, 3)
        if len(tr): V.append(v.astype(np.float64) * cell + o); F.append(tr.astype(np.int64) + count); count += len(v)
        del a
    V = np.vstack(V); F = np.vstack(F); say(f'carved {len(V)/1e6:.2f} M points')
    key = np.round((V - V.min(0)) / .004).astype(np.int64); key = (key[:, 0] * 2_000_003 + key[:, 1]) * 200_003 + key[:, 2]; _, first, inv = np.unique(key, return_index=True, return_inverse=True); V = V[first]; F = inv.ravel()[F]; F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
    i = np.clip(((V[:, 0] - x0) / d - .5).round().astype(int), 0, nx - 1); j = np.clip(((V[:, 1] - y0) / d - .5).round().astype(int), 0, ny - 1); deep = V[:, 2] < z[j, i] - dip[j, i] - 1.5; V, F, used = keep(V, F, ~deep[F].all(1)); i, j = i[used], j[used]
    # crumbs that hang in the air
    part = connected_components(csr_matrix((np.ones(len(F) * 2, np.int8), (np.r_[F[:, 0], F[:, 1]], np.r_[F[:, 1], F[:, 2]])), (len(V), len(V))), directed=False)[1]; foot = np.full(part.max() + 1, 99.); np.minimum.at(foot, part, V[:, 2] - z[j, i] + dip[j, i]); size = np.bincount(part); loose = ((foot > -.4) & (size < size.max() // 4) | (size < 60))[part]; V, F, _ = keep(V, F, ~loose[F].any(1)); say(f'{len(V)/1e6:.2f} M points, {len(F)/1e6:.2f} M triangles, {loose.sum()} points hung in the air')
    # the stairs of the grid go, the breaks stay
    net = [wp.array(a, dtype=int, device=dev) for a in neighbours(len(V), F)]; V = smooth(V, net, (.5, -.53) * 2).astype(np.float64)
    # snow: it lies on what is flat enough over about a stride, fills the small breaks there and leaves the edges bare
    Q = smooth(V, net, [.6] * max(4, int(round(.75**2 / (.6 * (1.04 * cell)**2))))).astype(np.float64); Q = Q if cell < .3 else V; up = normal(Q, F)[:, 2]; n = lambda w, sd: gnoise((V[:, 0] / w + .37 * V[:, 2] / w).astype(np.float32), (V[:, 1] / w - .29 * V[:, 2] / w).astype(np.float32), sd)
    deep = -.24 + .60 * ramp(up, .50, .84) + .20 * n(4.5, 311) + .08 * n(1.1, 312); over = Q[:, 2] + deep - V[:, 2]; snow = ramp(over, -.02, .05) * (up > .40); V[:, 2] += np.maximum(over, 0) * (up > .40); V = V.astype(np.float32); say(f'snow on {100 * (snow > .5).mean():.0f} % of it')
    # the rest of the summit as it was: it only throws shadows
    rest = ~np.isin(num, tiles); V1, F1, _ = keep(V0, F0, rest); s1 = ramp(normal(V1, F1)[:, 2], .62, .80) if len(F1) else np.zeros(0)
    np.savez(f'{DATA}/rocks_peak{TAG}.npz', V=np.vstack([V, V1]).astype(np.float32), F=np.vstack([F, F1 + len(V)]).astype(np.int32), snow=np.r_[snow, s1].astype(np.float32), fine=len(F)); say('saved')


if __name__ == '__main__': kv = dict(a.split('=') for a in sys.argv[1:]); main(float(kv.get('cell', .125 if SHOT == 'band' else .25)))
