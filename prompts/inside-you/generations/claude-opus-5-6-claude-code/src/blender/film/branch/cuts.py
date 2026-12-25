"""The slice through the mitochondrion, worked out beforehand. python cuts.py moving <t0> <t1> [fps] | rest | whole
   moving: out/cut/<slice in 1/10000 unit>.npz for every picture time; rest: the finished slice y = 0 from the dense membranes, whole: uncut
   Keeps y > slice. Arrays <layer>.v .n .f .m (0 wall, 1 cut face) .u (crista shows through); picture out/cut/*.png: depth in the membrane on the slice"""
import os; os.environ.setdefault('OPENBLAS_NUM_THREADS', '2')
import sys, json, time; HERE = os.path.dirname(os.path.abspath(__file__)); M_ = '/root/work/insideyou/mito'; A = sys.argv[1:]; sys.path[:0] = [HERE, '/root/work/insideyou/film', M_, M_ + '/pylib']
import numpy as np, cut, path, over; from scipy import ndimage as ndi; from PIL import Image; from concurrent.futures import ProcessPoolExecutor
G, MD, OUT = HERE + '/out/g', HERE + '/out/m', HERE + '/out/cut'; os.makedirs(OUT, exist_ok=True); CEN = np.array([800., 60, 20]); N = np.array([0., -1, 0]); REC = dict(outer=0, inner=0, ims=.20, matrix=.14); XW, ZW = 22.0, 6.0
def load(k): d = np.load(f'{MD}/{k}.npz'); return d['v'], d['n'], d['f'].astype(np.int64)
def joined(a, b): return np.r_[a[0], b[0]], np.r_[a[1], -b[1]], np.r_[a[2], b[2][:, ::-1] + len(a[0])]
def seen(v, n, k):
    """1: nothing of a crista behind this point of the surface"""
    u = np.full(len(v), .8, np.float32)
    if k == 'outer': return cut.under(v, n, g=G)
    if k == 'inner':
        M = json.load(open(G + '/meta.json')); B = np.load(G + '/body.npy', mmap_mode='r'); i = np.clip(np.round((v * 100 + CEN - M['lo']) / M['h']).astype(int), 0, np.array(B.shape) - 1); s = np.asarray(B[i[:, 0], i[:, 1], i[:, 2]]) > -19; s &= np.asarray(np.load(G + '/inner.npy', mmap_mode='r')[i[:, 0], i[:, 1], i[:, 2]]) < 3; u[s] = cut.under(v[s], n[s], 9, 58, 2.5, g=G)
    return u
KEEP = {}
def cap(A, seg, P, N):
    """closes a cut face. Like mito/cut.py, but rings that touch are kept, and what is a hole is decided by several points of every ring"""
    from shapely import contains_xy, prepare, Polygon, make_valid; import mapbox_earcut as ec
    u = np.cross(N, [0.12, 0.93, 0.35]); u /= np.linalg.norm(u); w = np.cross(N, u); key = np.round(A * 2e5).astype(np.int64); _, first, same = np.unique(key[seg.ravel()], axis=0, return_index=True, return_inverse=True); rep = seg.ravel()[first]; E = same.reshape(-1, 2); E = E[E[:, 0] != E[:, 1]]; nx = {}
    for a, b in E.tolist(): nx.setdefault(a, []).append(b)
    R, lost = [], 0
    while nx:
        s0 = next(iter(nx)); r, at = [s0], {s0: 0}
        while r:
            t = nx.get(r[-1])
            if not t: lost += len(r) > 3; [at.pop(x, None) for x in r]; break
            q = t.pop()
            if not t: del nx[r[-1]]
            if q in at: k = at[q]; ring = r[k:]; [at.pop(x) for x in ring[1:]]; r = r[:k + 1]; R.append(np.array(ring)); r = r if k or nx.get(q) else []
            else: at[q] = len(r); r.append(q)
    R = [np.stack([(A[rep[x]] - P) @ u, (A[rep[x]] - P) @ w], 1) for x in R if len(x) > 3]; ar = [abs(np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1])) / 2 for q in R]; R = [R[i] for i in np.argsort(ar)[::-1] if ar[i] > 1e-5]; po = [make_valid(Polygon(q)) for q in R]; [prepare(x) for x in po]
    inside = lambda j, i: contains_xy(po[j], R[i][::max(1, len(R[i]) // 9)]).mean() > .5; up = [[j for j in range(i) if inside(j, i)] for i in range(len(R))]; V, F, o = [], [], 0
    for i in range(len(R)):
        if len(up[i]) % 2: continue
        rs = [R[i]] + [R[j] for j in range(i + 1, len(R)) if len(up[j]) == len(up[i]) + 1 and i in up[j]]; q = np.concatenate(rs); t = ec.triangulate_float64(q, np.cumsum([len(x) for x in rs]).astype(np.uint32)).reshape(-1, 3).astype(np.int64)
        a = q[t[:, 1]] - q[t[:, 0]]; b = q[t[:, 2]] - q[t[:, 0]]; fl = a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0] < 0; t[fl] = t[fl][:, ::-1]; V.append(P + q[:, :1] * u + q[:, 1:] * w); F.append(t + o); o += len(q)
    if lost: print('rings that do not close', lost)
    return (np.concatenate(V).astype(np.float32), np.concatenate(F)) if V else (np.zeros((0, 3), np.float32), np.zeros((0, 3), np.int64))
def one(name, y, dense):
    if name in ('ims', 'matrix') or not dense: v, n, f = load(name)
    else: v, n, f = joined(load('hi_om_out'), load('hi_om_in')) if name == 'outer' else joined(load('hi_p'), load('hi_m'))
    if y is None: return v, n, f, np.zeros(len(f), 'i1'), seen(v, n, name)
    if (name, dense) not in KEEP: KEEP[name, dense] = seen(v, n, name)                                   # once for the whole surface, so that nothing flickers while the slice moves
    a = KEEP[name, dense]; P = np.array([0, y + REC[name], 0.]); v, n, f, s = cut.clip(v, n, f, P, N); w, i = np.unique(f, return_inverse=True); v2, n2, f2 = v[w], n[w], i.reshape(-1, 3); u = np.r_[a, np.full(len(v) - len(a), .6, 'f4')][w]; m = np.zeros(len(f2), 'i1')
    if len(s): cv, cf = cap(v, s, P, N); o = len(v2); v2 = np.r_[v2, cv]; n2 = np.r_[n2, np.repeat(N[None], len(cv), 0)]; f2 = np.r_[f2, cf + o]; m = np.r_[m, np.ones(len(cf), 'i1')]; u = np.r_[u, np.full(len(cv), .8)]
    return v2, n2, f2, m, u
def section(y, px):
    """depth in the membranes on the plane: 0 to 1 through the outer one, 0 to 1 through the inner one"""
    M = json.load(open(G + '/meta.json')); h = M['h']; lo = np.array(M['lo']); j = (y * 100 + CEN[1] - lo[1]) / h; a = int(j); w = j - a; W, H = int(XW * 100 / px), int(ZW * 100 / px); x = ((np.arange(W) + .5) * px - XW * 50 + CEN[0] - lo[0]) / h; z = ((np.arange(H) + .5) * px - ZW * 50 + CEN[2] - lo[2]) / h; r = []
    for f in ('inner', 'body'):
        F = np.load(f'{G}/{f}.npy', mmap_mode='r'); s = np.array(F[:, a]) * (1 - w) + np.array(F[:, a + 1]) * w; s = ndi.spline_filter(s, 3, output=np.float32)
        q = np.stack([np.repeat(z[:, None], W, 1), np.repeat(x[None], H, 0)]); r.append(ndi.map_coordinates(s, q[::-1], order=3, prefilter=False, mode='nearest', output=np.float32))
    d, b = r; return d, b, np.where(b > -11, -b / M['t_om'], d / M['t_im'])
def make(a):
    y, dense, name, layers = a; T = time.time(); D = {}
    for k in layers:
        v, n, f, m, u = one(k, y, dense)
        if len(f): D.update({k + '.v': v.astype('f4'), k + '.n': n.astype('f4'), k + '.f': f.astype('i4'), k + '.m': m, k + '.u': u.astype('f4')})
    if y is not None: Image.fromarray((np.clip(section(y, .5 if not dense else .27)[2], 0, 1) * 255).astype('u1')[::-1]).save(f'{OUT}/{name}.png', compress_level=3)
    np.savez(f'{OUT}/{name}.part.npz', **D); os.replace(f'{OUT}/{name}.part.npz', f'{OUT}/{name}.npz'); return f'{name} ' + ' '.join(f"{k} {len(D[k + '.f'])}" for k in layers if k + '.f' in D) + f' {time.time() - T:.0f} s'
def name(y): return f'y_{int(round(y * 10000)):+07d}'
if __name__ == '__main__':
    ALL = ('outer', 'inner', 'ims', 'matrix')
    if A[0] == 'rest': jobs = [(1e-5, True, 'rest', ('outer', 'inner', 'ims')), (1e-5, False, 'rest_soft', ('ims', 'matrix'))]
    elif A[0] == 'whole': jobs = [(None, False, 'whole', ('outer', 'inner'))]
    else:
        fps = float(A[3]) if len(A) > 3 else 24; t = np.arange(np.ceil(float(A[1]) * fps - 1e-6), np.floor(float(A[2]) * fps + 1e-6) + 1) / fps; jobs = [(max(y, 1e-5) if y > -1e-5 else y, False, name(y), ALL) for y in sorted({round(float(path.slice_(x)), 4) for x in t}) if -2.55 < y]
    jobs = [j for j in jobs if not os.path.exists(f'{OUT}/{j[2]}.npz') or 'again' in A]
    with ProcessPoolExecutor(3 if A[0] != 'rest' else 1) as ex: [print(x, flush=True) for x in ex.map(make, jobs)]
