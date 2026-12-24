"""cloth_check.py : numbers for the whole film: does anything come through, does cloth shake or stretch"""
import sys, os
ARG = sys.argv[1:]
sys.argv = ['x']
os.environ['OMP_NUM_THREADS'] = '1'
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    import cloth as K
import numpy as np, multiprocessing
np.set_printoptions(linewidth=200, suppress=True)
def pc(k):
    a, b = K.PART[k]
    return np.memmap(K.R + f'share/cloth_{k}.pc2', '<f4', 'r', 32, (K.FR, b - a, 3))
SK = 'skin' in ARG
X = np.concatenate([pc(k) for k in K.PART], 1) if not SK else np.stack([K.skin(K.V, K.G, f) for f in range(K.FR)]).astype('f4')
Z = K.Z
part = {}
for q in ('thigh', 'calf', 'upperarm', 'lowerarm', 'hand'):
    g = Z['body_master_hit_g']; v = Z['body_master_hit_v']
    ix = [i for n, i in K.n_.items() if n.startswith(q) or (q == 'hand' and any(z in n for z in ('index', 'middle', 'ring', 'pinky')))]
    w = g[:, ix].sum(1) > .5
    if q == 'thigh': w &= v[:, 2] < 1.2
    part[q] = np.where(w)[0][::3]
def nrm(x, q):
    N = np.zeros_like(x); n = np.cross(x[q[:, 2]] - x[q[:, 0]], x[q[:, 3]] - x[q[:, 1]])
    for k in range(4): np.add.at(N, q[:, k], n)
    return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)
def near(p, x):
    d = (p ** 2).sum(1)[:, None] + (x ** 2).sum(1)[None] - 2 * p @ x.T
    j = d.argmin(1); return j, np.sqrt(np.maximum(d[np.arange(len(p)), j], 0))
nb, ns = K.nb, K.ns
uq = K.Q[K.Q.min(1) >= K.u0]; uq = uq[uq.max(1) < K.m0] - K.u0
sq = [K.Q[(K.Q.min(1) >= nb + k * ns) & (K.Q.max(1) < nb + (k + 1) * ns)] - nb - k * ns for k in (0, 1)]
rest = K.rest; con = K.con; st = K.comp < 1e-5
def one(f):
    x = X[f].astype('f8'); r = []
    U = x[K.u0:K.m0]; un = nrm(U, uq)
    for q in ('thigh', 'calf'):
        i = part[q]; p = K.skin(Z['body_master_hit_v'][i].astype('f8'), Z['body_master_hit_g'][i], f)
        j, d = near(p, U); e = ((p - U[j]) * un[j]).sum(1); ok = (j < 37 * 96) & (d < .25)
        r += [100 * (ok & (e > .004)).mean()]
    s = x[:nb][K.pin[:nb] < .5]; j, d = near(s[::2], U); e = ((s[::2] - U[j]) * un[j]).sum(1); ok = (j < 38 * 96) & (d < .2)
    r += [100 * (ok & (e < -.004)).mean()]
    for q in ('upperarm', 'lowerarm'):
        b = 0
        for k, sd in enumerate('lr'):
            i = part[q]; i = i[Z['body_master_hit_v'][i][:, 0] * (1 if sd == 'l' else -1) > 0]
            S = x[nb + k * ns:nb + (k + 1) * ns]; sn = nrm(S, sq[k]); p = K.skin(Z['body_master_hit_v'][i].astype('f8'), Z['body_master_hit_g'][i], f)
            j, d = near(p, S); e = ((p - S[j]) * sn[j]).sum(1); b = max(b, 100 * ((j < 37 * 52) & (e > .004)).mean())
        r += [b]
    L = np.linalg.norm(x[con[st, 0]] - x[con[st, 1]], axis=1) / rest[st]
    r += [np.percentile(L, 99.5)]
    y = X[max(f - 1, 0)], X[f], X[min(f + 1, K.FR - 1)]
    pl = [K.P[g, K.n_['pelvis']] for g in (max(f - 1, 0), f, min(f + 1, K.FR - 1))]
    a = np.linalg.norm((y[0] - pl[0]) - 2 * (y[1] - pl[1]) + (y[2] - pl[2]), axis=1)
    r += [100 * np.percentile(a[:nb][K.pin[:nb] < .5], 95), 100 * np.percentile(a[nb:nb + 2 * ns], 95), 100 * np.percentile(a[K.u0:K.m0], 95)]
    return r
if __name__ == '__main__':
    fs = [f for f in range(0, K.FR, 3) if min(abs(f - c) for c in K.cutf) > 1]
    with multiprocessing.get_context('fork').Pool(48) as p: R = np.array(p.map(one, fs))
    H = ['thigh>under%', 'calf>under%', 'robe in under%', 'uparm out%', 'forearm out%', 'stretch', 'jerk robe cm', 'jerk sleeve', 'jerk under']
    for i, h in enumerate(H):
        w = np.argsort(-R[:, i])[:9]
        print(f'{h:15s} median {np.median(R[:, i]):6.2f}  p95 {np.percentile(R[:, i], 95):6.2f}  worst', ' '.join(f'{fs[k]/24:.2f}s:{R[k, i]:.1f}' for k in w))
