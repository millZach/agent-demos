"""4K height map of the narrow folds, evaluated per texel. Mid grey 0.5 = 0, full range 1.2 mm (child millimetres)."""
import numpy as np, sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import relief as RL
from scipy.ndimage import distance_transform_edt
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
W = '/root/work/alice/cache/hands/'; OUT = '/root/work/alice/tex/HND_skin/'; os.makedirs(OUT, exist_ok=True); R = int(sys.argv[1]) if len(sys.argv) > 1 else 4096; t0 = time.time()
a = dict(np.load(W + 'low.npz')); f = a['f']; uv = a['uv'].reshape(-1, 3, 2).astype(np.float64) * R - .5
names = [str(x) for x in a['names']]; ch = {d: [i for i, n in enumerate(names) if n.startswith(d.title() + '_')] for d in RL.DIG}
S = dict(head=a['adult_head'], tail=a['adult_tail'], axes=a['adult_axes'], chains=ch)


def rast(rng):
    T = []; P = []; B = []
    for k in range(*rng):
        p = uv[k]; lo = np.maximum(np.floor(p.min(0)).astype(int), 0); hi = np.minimum(np.ceil(p.max(0)).astype(int) + 1, R); e1 = p[1] - p[0]; e2 = p[2] - p[0]; det = e1[0] * e2[1] - e1[1] * e2[0]
        if abs(det) < 1e-9: continue
        X, Y = np.meshgrid(np.arange(lo[0], hi[0]), np.arange(lo[1], hi[1])); dx = X.ravel() - p[0, 0]; dy = Y.ravel() - p[0, 1]; u = (dx * e2[1] - dy * e2[0]) / det; w = (dy * e1[0] - dx * e1[1]) / det
        m = (u > -.02) & (w > -.02) & (u + w < 1.02)
        if m.any(): P.append((Y.ravel()[m] * R + X.ravel()[m]).astype(np.int64)); B.append(np.column_stack([1 - u[m] - w[m], u[m], w[m]]).astype(np.float32)); T.append(np.full(m.sum(), k, np.int32))
    return np.concatenate(P), np.concatenate(T), np.concatenate(B)


c = np.linspace(0, len(f), 9).astype(int); r = [rast(x) for x in zip(c[:-1], c[1:])]; P = np.concatenate([x[0] for x in r]); T = np.concatenate([x[1] for x in r]); B = np.concatenate([x[2] for x in r])
P, i = np.unique(P, return_index=True); T = T[i]; B = B[i]; print('texels', len(P), 'cover %.2f' % (len(P) / R / R), '%.0f s' % (time.time() - t0))


def ev(sl):
    F = f[T[sl]]; b = B[sl]; ip = lambda x: np.einsum('nk,nkj->nj', b, x[F])
    v = ip(a['VA']).astype(np.float64); N = RL.unit(ip(a['NA'])); w = ip(a['WT']); h = RL.relief(v, N, w, S, True)[0] * .69; q, am = RL.ridges(v, N, w, S)
    return h + .010 * am * np.sin(2 * np.pi * q / .60)


sl = [slice(i, i + 250000) for i in range(0, len(P), 250000)]
with ThreadPoolExecutor(6) as ex: h = np.concatenate(list(ex.map(ev, sl)))
print('height', h.min(), h.max(), '%.0f s' % (time.time() - t0)); I = np.full(R * R, np.nan); I[P] = h; I = I.reshape(R, R); bad = np.isnan(I); ix = distance_transform_edt(bad, return_distances=False, return_indices=True); I = I[ix[0], ix[1]]
import hashlib; NAME = 'HND_height_%s.png' % hashlib.md5(a['uv'].tobytes()).hexdigest()[:8]     # its own name per UV layout, so an older hands.blend keeps its own map
Image.fromarray(np.round(np.clip(I[::-1] / 1.2 + .5, 0, 1) * 65535).astype(np.uint16)).save(OUT + 'HND_height.tmp.png'); os.replace(OUT + 'HND_height.tmp.png', OUT + NAME); print('done', NAME, '%.0f s' % (time.time() - t0))
