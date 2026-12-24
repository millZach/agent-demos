"""processor only: WHO=crash room 6 py/bin/python tools/twins.py <first> <last> <step> [processes] [soft]     finds blotchy pieces: wafer-thin slivers whose front and back lie in the same place, and pieces seen from the inside
Shoots one ray through every pixel (1280x720, film camera) at the wood and ice (add the word soft for butter and rubber in front of them) and writes, for every visible piece of wood or ice, how many pixels it covers and how many of them show a face from behind.
Result: tmp/twins.npz (picture, zone, piece, pixels, pixels from behind, box in a 2560x1440 picture) and a list of the worst"""
import os, sys, time
for k in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS'): os.environ[k] = '1'
ROOT = '/work/crash'; sys.path[:0] = [ROOT + '/frac', ROOT + '/src']; import numpy as np, clock as ck, move, cam; from multiprocessing import Pool; f4 = np.float32
a, b, st = map(int, sys.argv[1:4]); N = int(sys.argv[4]) if len(sys.argv) > 4 else 5; W, H = 1280, 720; ST = {}
def start():
    import warp as wp; wp.config.quiet = True; wp.init(); V3 = wp.vec3
    @wp.kernel
    def shoot(m: wp.uint64, p: V3, f: V3, r: V3, u: V3, k: float, out: wp.array(dtype=int, ndim=2), back: wp.array(dtype=int, ndim=2)):
        y, x = wp.tid(); d = wp.normalize(f + r * (k * (2. * (float(x) + .5) / 1280. - 1.)) + u * (k * 9. / 16. * (1. - 2. * (float(y) + .5) / 720.))); q = wp.mesh_query_ray(m, p + d * .02, d, 12.)
        if q.result: out[y, x] = q.face; back[y, x] = int(wp.dot(q.normal, d) > 0.)
        else: out[y, x] = -1
    ST.update(wp=wp, shoot=shoot, Z={k: move.Zone(k) for k in ('wood', 'ice')}, S={}); n = 0; F, own = [], []
    for i, k in enumerate(('wood', 'ice')): z = ST['Z'][k]; F.append(z.T.astype(np.int32) + n); own.append(z.frag[z.T[:, 0]].astype(np.int64) + i * 1000000); n += len(z.V)
    for k in ('butter', 'rubber') if 'soft' in sys.argv else (): c = os.path.realpath(f'{ROOT}/cache/{k}'); d = np.load(c + '/mesh.npz', allow_pickle=True); ST['S'][k] = (d['rest'].astype(f4), np.load(c + '/t.npy'), np.load(c + '/pos.npy', mmap_mode='r')); F.append(d['tris'].astype(np.int32) + n); own.append(np.full(len(d['tris']), -1)); n += len(d['rest'])
    ST['F'] = np.concatenate(F); ST['own'] = np.concatenate(own)
def one(k):
    wp = ST['wp']; V3 = wp.vec3; t = k / 60; P = [ST['Z'][q].at(t, False)[0] for q in ('wood', 'ice')]
    for r, T, S in ST['S'].values():
        if t < T[0]: P.append(r + np.array([float(ck.D(t)), 0, 0], f4)); continue
        s = min(t, T[-1]); i = int(np.clip(np.searchsorted(T, s, side='right') - 1, 0, len(T) - 2)); w = float(np.clip((s - T[i]) / max(T[i + 1] - T[i], 1e-6), 0, 1)); P.append(S[i].astype(f4) * (1 - w) + S[i + 1].astype(f4) * w)
    m = wp.Mesh(points=wp.array(np.concatenate(P), dtype=V3, device='cpu'), indices=wp.array(ST['F'].ravel(), dtype=int, device='cpu')); p, q, lens = cam.state(t)[:3]; f = (q - p) / np.linalg.norm(q - p); r = np.cross(f, [0, 0, 1]); r /= np.linalg.norm(r); u = np.cross(r, f); o, bk = wp.zeros((H, W), dtype=int, device='cpu'), wp.zeros((H, W), dtype=int, device='cpu')
    wp.launch(ST['shoot'], (H, W), [m.id, V3(*map(float, p)), V3(*map(float, f)), V3(*map(float, r)), V3(*map(float, u)), 18. / lens, o, bk], device='cpu'); o, bk = o.numpy(), bk.numpy(); y, x = np.nonzero(o >= 0); w = ST['own'][o[y, x]]; g = w >= 0; y, x, w, e = y[g], x[g], w[g], bk[y[g], x[g]]
    ids, j, c = np.unique(w, return_inverse=True, return_counts=True); R = np.zeros((len(ids), 8), np.int32); R[:, 0] = k; R[:, 1] = ids; R[:, 2] = c * 4; R[:, 3] = np.bincount(j, e) * 4
    for col, v, fn in ((4, x, np.minimum), (5, y, np.minimum), (6, x, np.maximum), (7, y, np.maximum)): q = np.full(len(ids), 99999 if fn is np.minimum else -1); fn.at(q, j, v); R[:, col] = q * 2
    return R
if __name__ == '__main__':
    t0 = time.time(); K = list(range(a, b + 1, st)); L = []
    with Pool(N, start) as pool:
        for R in pool.imap_unordered(one, K): L.append(R); len(L) % 20 == 0 and print(len(L), 'of', len(K), f'{time.time() - t0:.0f} s', flush=True)
    R = np.concatenate(L); R = R[np.lexsort((R[:, 0], R[:, 1]))]; np.savez(f'{ROOT}/tmp/twins.npz', R=R); print('done', R.shape, f'{time.time() - t0:.0f} s', flush=True)
