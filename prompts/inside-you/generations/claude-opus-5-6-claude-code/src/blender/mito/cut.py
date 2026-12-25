"""Cuts the dense surfaces exactly at planes and closes them. python cut.py <mesh dir> <out npz dir> <json: [{point, normal, recess}]>
   Keeps what lies behind the plane (against the normal). Blender units of 100 nm. Membranes are cut at the plane, the soft fillings recess nm lower."""
import os; os.environ.setdefault('OPENBLAS_NUM_THREADS', '2')
import sys, json, time; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + '/pylib')
import numpy as np, mapbox_earcut as ec, shapely, shapely.ops
from concurrent.futures import ProcessPoolExecutor
def clip(v, n, f, P, N):
    """returns the kept part and the outline segments on the plane"""
    d = (v - P) @ N; s = d > 0; k = s[f].sum(1); keep = f[k == 0]; m = f[(k == 1) | (k == 2)]
    if len(m) == 0: return v, n, keep, np.zeros((0, 2, 3))
    c = s[m].sum(1); odd = np.where(c == 1, np.argmax(s[m], 1), np.argmin(s[m], 1)); r = np.arange(len(m)); a, b, e = m[r, odd], m[r, (odd + 1) % 3], m[r, (odd + 2) % 3]
    def mid(i, j):
        q = np.minimum(i, j), np.maximum(i, j); key = q[0].astype(np.int64) * len(v) + q[1]; u, first, inv = np.unique(key, return_index=True, return_inverse=True); i, j = q[0][first], q[1][first]; t = (d[i] / (d[i] - d[j]))[:, None]; return v[i] + (v[j] - v[i]) * t, n[i] + (n[j] - n[i]) * t, inv
    L = len(m); V, Nn, inv = mid(np.r_[a, a], np.r_[b, e]); x, y = inv[:L] + len(v), inv[L:] + len(v); one = c == 1        # one: the single corner is cut away
    nf = np.concatenate([keep, np.stack([x, b, e], 1)[one], np.stack([x, e, y], 1)[one], np.stack([a, x, y], 1)[~one]])
    A = np.r_[v, V.astype(np.float32)]; seg = np.where(one[:, None], np.stack([x, y], 1), np.stack([y, x], 1)); return A, np.r_[n, Nn.astype(np.float32)], nf, seg
def cap(A, seg, P, N, step=.02):
    """fills the outline. Works on closed rings; rings inside rings are holes."""
    u = np.cross(N, [0.12, 0.93, 0.35]); u /= np.linalg.norm(u); w = np.cross(N, u); nx = dict(zip(seg[:, 0].tolist(), seg[:, 1].tolist())); rings = []
    while nx:
        s, t = nx.popitem(); r = [s]
        while t != s and t in nx: r.append(t); t = nx.pop(t)
        if len(r) > 3 and t == s: rings.append(np.array(r))
    R = [np.stack([(A[r] - P) @ u, (A[r] - P) @ w], 1) for r in rings]; ar = [abs(np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1])) / 2 for q in R]; R = [q for q, a in zip(R, ar) if a > 1e-5]
    R.sort(key=lambda q: -abs(np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]))); po = [shapely.Polygon(q).buffer(0) for q in R]; pts = [shapely.Point(q[0]) for q in R]; dep = []
    for i in range(len(R)): dep.append(sum(shapely.contains_properly(po[j], pts[i]) if hasattr(shapely, 'contains_properly') else po[j].contains(pts[i]) for j in range(i)))
    V, F = [], []; o = 0
    for i in range(len(R)):
        if dep[i] % 2: continue
        rs = [R[i]] + [R[j] for j in range(i + 1, len(R)) if dep[j] == dep[i] + 1 and po[i].contains(pts[j])]; q = np.concatenate(rs); t = ec.triangulate_float64(q, np.cumsum([len(x) for x in rs]).astype(np.uint32)).reshape(-1, 3).astype(np.int64)
        a = q[t[:, 1]] - q[t[:, 0]]; b = q[t[:, 2]] - q[t[:, 0]]; fl = a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0] < 0; t[fl] = t[fl][:, ::-1]; V.append(P + q[:, :1] * u + q[:, 1:] * w); F.append(t + o); o += len(q)
    if not V: return np.zeros((0, 3), np.float32), np.zeros((0, 3), np.int64)
    return np.concatenate(V).astype(np.float32), np.concatenate(F)
def under(v, n, t0=18, t1=90, wide=7, g='out/g'):
    """how much crista lies below each point of the outer membrane, 18 to 90 nm deep, blurred sideways as light in tissue is; 0 to 1"""
    M = json.load(open(g + '/meta.json')); D = np.load(g + '/inner.npy', mmap_mode='r'); h = M['h']; lo = np.array(M['lo']); r = np.random.default_rng(0); s = np.zeros(len(v), np.float32); w = 0
    for t in np.linspace(t0, t1, 37): i = np.round((v * 100 + [800., 60, 20] - n * t + r.normal(size=v.shape) * wide - lo) / h).astype(int); i = np.clip(i, 0, np.array(D.shape) - 1); e = np.exp(-t / 55); s += e * (np.asarray(D[i[:, 0], i[:, 1], i[:, 2]]) < M['t_im']); w += e
    return s / w
def one(a):
    MD, OUT, name, cuts = a; t0 = time.time()
    def L(k): d = np.load(MD + '/%s.npz' % k); return d['v'], d['n'], d['f'].astype(np.int64)
    hi = lambda k: L('hi_' + k)
    if name in ('outer', 'inner'):
        if name == 'outer': p, m = hi('om_out'), hi('om_in'); parts = [(np.r_[p[0], m[0]], np.r_[p[1], -m[1]], np.r_[p[2], m[2][:, ::-1] + len(p[0])])]
        else: p, m = hi('p'), hi('m'); parts = [(np.r_[p[0], m[0]], np.r_[p[1], -m[1]], np.r_[p[2], m[2][:, ::-1] + len(p[0])])]
        rec = 0
    elif name == 'ims': p, m = hi('om_in'), hi('p'); parts = [(np.r_[p[0] - p[1] * .006, m[0] + m[1] * .006], np.r_[p[1], -m[1]], np.r_[p[2], m[2][:, ::-1] + len(p[0])])]; rec = 1       # the real space: gap and crista lumens
    elif name == 'matrix': m = hi('m'); parts = [(m[0] - m[1] * .008, m[1], m[2])]; rec = 1
    v, n, f = parts[0]; capsV, capsF = [], []; o = 0
    for c in cuts:
        N = np.array(c['normal'], float); N /= np.linalg.norm(N); P = np.array(c['point'], float) - N * (c.get('recess', {}).get(name, 0) / 100); v, n, f, s = clip(v, n, f, P, N)
        for i in range(len(capsV)): 
            cv, cn, cf, _ = clip(capsV[i][0], capsV[i][1], capsF[i], P, N); capsV[i] = (cv, cn); capsF[i] = cf
        if len(s): cv, cf = cap(v, s, P, N); capsV.append((cv, np.repeat(N[None].astype(np.float32), len(cv), 0))); capsF.append(cf)
    u, inv = np.unique(f, return_inverse=True); X = {'u': under(v[u], n[u])} if name == 'outer' else {'u': under(v[u], n[u], 9, 58, 2.5)} if name == 'inner' and not cuts else {}; V, Nn, F, M = [v[u]], [n[u]], [inv.reshape(-1, 3)], [np.zeros(len(f), np.int32)]; o = len(u)
    for (cv, cn), cf in zip(capsV, capsF): V.append(cv); Nn.append(cn); F.append(cf + o); M.append(np.ones(len(cf), np.int32)); o += len(cv)
    np.savez(OUT + '/%s.npz' % name, v=np.concatenate(V).astype(np.float32), n=np.concatenate(Nn).astype(np.float32), f=np.concatenate(F).astype(np.int32), m=np.concatenate(M), **{k: np.r_[x, np.full(o - len(x), .5, np.float32)] for k, x in X.items()}); return '%s %d triangles, cut faces %d, %.0f s' % (name, sum(map(len, F)), sum(map(len, capsF)), time.time() - t0)

if __name__ == '__main__':
    MD, OUT, cuts = sys.argv[1], sys.argv[2], (json.load(open(sys.argv[3]))['cuts'] if sys.argv[3].endswith('.json') else json.loads(sys.argv[3])); os.makedirs(OUT, exist_ok=True); names = sys.argv[4].split(',') if len(sys.argv) > 4 else ['outer', 'inner', 'ims', 'matrix']
    with ProcessPoolExecutor(4) as ex: [print(x) for x in ex.map(one, [(MD, OUT, k, cuts) for k in names])]
