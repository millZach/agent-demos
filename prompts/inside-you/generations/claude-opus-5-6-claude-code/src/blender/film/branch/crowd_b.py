"""Which molecules the close pictures show, how far each may jiggle without touching anything, and the first pair opened by the slice. python crowd_b.py  (after place_b.py and after every change of the camera)"""
import os; os.environ.setdefault('OPENBLAS_NUM_THREADS', '4')
import sys, json; HERE = os.path.dirname(os.path.abspath(__file__)); M_ = '/root/work/insideyou/mito'; sys.path[:0] = [HERE, '/root/work/insideyou/film', M_, M_ + '/pylib']
import numpy as np, path, cut; from scipy.spatial import cKDTree; from scipy.spatial.transform import Rotation as Ro
O = HERE + '/out'; PR = M_ + '/out/prot'; SHOW = .30; MO = path.MOTOR
import over
KIND = dict(respirasome='respirasome', complex2='complex2', cytc='cytc', ribosome='ribosome', pdc='pdc', hsp60='hsp60', gdh='gdh', fumarase='fumarase', citsyn='citsyn', aconitase='aconitase', mdh='mdh', vdac='vdac', tom='tom', near_a='gdh', near_b='mdh', granule='granule'); MATRIX = ('granule', 'ribosome', 'pdc', 'hsp60', 'gdh', 'fumarase', 'citsyn', 'aconitase', 'mdh')
hero = np.load(O + '/p/hero.npy'); atp = np.load(O + '/p/atp.npy')[:, :7]; far = cKDTree(hero[..., :3].reshape(-1, 3)).query(atp[:, :3])[0] > .03; motors = np.r_[hero.reshape(-1, 7), atp[far]]; out = {'motors': motors.astype('f4'), 'hero_n': len(hero) * 2}
P = {k: np.load(f'{O}/p/{k}.npy') for k in KIND}; P['granule'] = P['granule'][np.linalg.norm(P['granule'][:, :3] - path.HOOK, axis=1) > 3.0]; pts = {k: np.load(f'{PR}/{f}.npz')['v'] for k, f in KIND.items()}; ts = np.arange(20.9, 26.3, 1 / 12); cams = [path.camera(t) for t in ts]
gone = 0
for k in KIND:
    a = P[k]; p = a[:, :3]; r = np.linalg.norm(pts[k], axis=1).max(); s = np.ones(len(a), bool)
    if k in MATRIX and k != 'granule':                                     # thinner, and thinnest round the motors we look at; the large ones stay out of their picture
        w = np.clip((np.linalg.norm(p - MO, axis=1) - .5) / 1.6, 0, 1); back = np.clip((p[:, 1] - .60) / .5, 0, 1); s &= np.arange(len(a)) < np.maximum(.11 + (SHOW - .11) * w, .85 * back) * len(a)      # deep behind them the matrix is crowded again
        if k in ('hsp60', 'pdc', 'ribosome'): s &= np.linalg.norm(p - MO, axis=1) > 1.5
    if k in MATRIX or k in ('cytc', 'respirasome', 'complex2'):
        for c in cams:
            v = c['target'] - c['pos']; d = np.linalg.norm(v); v = v / d; q = p - c['pos']; z = q @ v; side = np.linalg.norm(q - z[:, None] * v, axis=1); h = z * .268                      # half the height of the frame at that depth
            rt = np.cross(v, [0, 0, 1.]); rt /= np.linalg.norm(rt); up = np.cross(rt, v)
            for w in ((-1.35, 1.10, .62), (1.3, -.2, 1.6), (1.55, .35, -1.0), (-1.2, -.5, -1.4)): s &= np.linalg.norm(p - c['target'] - .56 * d * (rt * w[0] + up * w[1] - v * w[2]), axis=1) - r > .22 * d      # nothing burns out right beside a lamp
            wide = k in ('respirasome', 'complex2'); near = (np.linalg.norm(q, axis=1) - r < .30 * d) & (z > -r) & (p[:, 1] > -.1); block = (z > 0) & (z < .93 * d) & (side - r < h * 1.0) & (p[:, 1] > -r); block &= not wide; near &= not wide; gone += int((s & (near | block)).sum()); s &= ~(near | block)
    if k not in ('vdac', 'tom', 'near_a', 'near_b'): s &= ~((np.linalg.norm(p - MO, axis=1) < 3.2) & (p[:, 1] < r))              # close to the hook nothing but membranes and motors is cut open
    if k in ('respirasome', 'complex2'): q = p - path.MOTOR; s &= ~((q[:, 0] > 0) & (np.linalg.norm(q, axis=1) < 1.15))                                       # the wall below the motors stays free
    # nothing stands within reach of the turning shafts and heads of the pairs we look at (place_b keeps the heads free, here a little more air)
    if k in MATRIX: hd = hero.reshape(-1, 7); hp = hd[:, :3] + Ro.from_quat(hd[:, 3:]).apply([0, 0, .09]); s &= cKDTree(hp).query(p)[0] > .085 + r * .75
    out[k + '.late'] = s
    if k in ('near_a', 'near_b', 'vdac'): out[k + '.keep'] = np.arange(len(a)) < dict(near_a=.60, near_b=.48, vdac=.55)[k] * len(a); out[k + '.late'] &= out[k + '.keep']
print('taken away for the view (counted per camera place)', gone)
# how much room each has
R0 = 2.6; near = lambda p: (np.linalg.norm(p - MO, axis=1) < R0) & (p[:, 1] > -.12); X, who, n = [], [], 0; ids = {}
for k in KIND:
    a = P[k]; i = np.flatnonzero(out[k + '.late'] & near(a[:, :3])); ids[k] = i; v = pts[k][::max(1, len(pts[k]) // 220)]; q = Ro.from_quat(a[i, 3:7]); w = np.stack([q.apply(x) for x in v], 1) + a[i, None, :3]; X.append(w.reshape(-1, 3)); who.append(np.repeat(np.arange(n, n + len(i)), len(v))); n += len(i)
st = np.r_[np.load(PR + '/atp_stator.npz')['v'], np.load(PR + '/atp_rotor.npz')['v']]; m = motors[near(motors[:, :3])]; q = Ro.from_quat(m[:, 3:]); X.append((np.stack([q.apply(x) for x in st[::4]], 1) + m[:, None, :3]).reshape(-1, 3)); who.append(np.full(len(X[-1]), -1))
for k in ('hi_m', 'hi_p'): v = np.load(f'{O}/m/{k}.npz')['v']; v = v[near(v)]; X.append(v); who.append(np.full(len(v), -1))
X, who = np.concatenate(X), np.concatenate(who); own = np.flatnonzero(who >= 0); room = np.full(n, 9.); tr = cKDTree(X)
for s in range(0, len(own), 200000):
    b = own[s:s + 200000]; d, j = tr.query(X[b], k=90, distance_upper_bound=.09, workers=12); w = np.where(j < len(X), who[np.minimum(j, len(X) - 1)], -2); d = np.where((w == who[b][:, None]) | (w == -2), 9., d).min(1); np.minimum.at(room, who[b], d)
n = 0
for k in KIND: i = ids[k]; amp = np.zeros(len(P[k])); amp[i] = np.clip((room[n:n + len(i)] - .004) * .42, 0, .020); n += len(i); amp = amp * (k in MATRIX + ('cytc',)); out[k + '.amp'] = amp.astype('f4'); out[k + '.rows'] = P[k].astype('f4'); print('%-12s shown late %6d, close %5d, jiggle nm median %.2f' % (k, out[k + '.late'].sum(), len(i), 100 * np.median(amp[i]) if len(i) else 0))
np.savez(O + '/crowd.npz', **out)
# ---- the first pair, opened by the slice; shafts stay whole
N, PL = np.array([0., -1, 0]), np.array([0, 1e-5, 0.]); D = {}
for k in ('alpha', 'beta', 'top', 'stalk', 'base'):
    d = np.load(f'{O}/fine/atp_{k}.npz'); V, Nn, F, M, o = [], [], [], [], 0
    for h in hero[0]:
        q = Ro.from_quat(h[3:]); v, n, f = q.apply(d['v']) + h[:3], q.apply(d['n']), d['f'].astype(np.int64); v, n, f, s = cut.clip(v, n, f, PL, N); u, i = np.unique(f, return_inverse=True); v2, n2, f2 = v[u], n[u], i.reshape(-1, 3); m = np.zeros(len(f2), 'i4')
        if len(s): cv, cf = cut.cap(v, s, PL, N); c = len(v2); v2, n2, f2, m = np.r_[v2, cv], np.r_[n2, np.repeat(N[None], len(cv), 0)], np.r_[f2, cf + c], np.r_[m, np.ones(len(cf), 'i4')]
        V.append(v2); Nn.append(n2); F.append(f2 + o); M.append(m); o += len(v2)
    D.update({k + '.v': np.concatenate(V).astype('f4'), k + '.n': np.concatenate(Nn).astype('f4'), k + '.f': np.concatenate(F).astype('i4'), k + '.m': np.concatenate(M)}); print('pair', k, len(D[k + '.f']), 'cut faces', int(D[k + '.m'].sum()))
np.savez(O + '/cut/pair.npz', **D)

# ---- cell fluid between the mitochondrion and the twig: the free tube filled with the same small proteins as the spine model's cut face
M = json.load(open(O + '/g/meta.json')); B = np.load(O + '/g/body.npy', mmap_mode='r'); rng = np.random.default_rng(12); A = .0728; g = np.stack(np.meshgrid(np.arange(-11.5, 11.5, A), np.arange(-2.72, .44, A), np.arange(-2.72, 2.72, A), indexing='ij'), -1).reshape(-1, 3); g = g + (rng.random(g.shape) - .5) * .62 * A ; g[:, 1] += .5 * A + .02
e = np.maximum(np.abs(g[:, 0]) - 8.8, 0); g = g[np.sqrt(e ** 2 + g[:, 1] ** 2 + g[:, 2] ** 2) < 2.72]; i = np.round((g * 100 + [800, 60, 20] - M['lo']) / M['h']).astype(int); ok = np.all((i >= 0) & (i < B.shape), 1); d = np.full(len(g), 99.); d[ok] = B[i[ok, 0], i[ok, 1], i[ok, 2]]; g = g[d > 17]
q = Ro.random(len(g), random_state=2).as_quat(); r = np.c_[g, q, np.ones(len(g))].astype('f4'); big = rng.random(len(g)) < .20; c = np.clip(((.44 - g[:, 1]) / .44).astype(int), 0, 7)                # layers from the slice towards us, shown where the wall of the twig passes
np.savez(O + '/fill.npz', **{f'{k}{i}': r[m & (c == i)] for k, m in (('a', big), ('b', ~big)) for i in range(8)}); print('cell fluid', len(g))
