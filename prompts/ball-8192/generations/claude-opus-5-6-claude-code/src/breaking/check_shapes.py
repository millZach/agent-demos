import json, numpy as np, math, itertools
from shapely.geometry import Polygon
from shapely import contains_xy
import fracture as F
S = json.load(open('shapes.json')); P = {p['name']: p for p in S['pieces']}; rng = np.random.default_rng(1)
print(len(P), {k: sum(n[0] == k for n in P) for k in 'LFRBCSP'}, 'keys', list(S['pieces'][0]))
bad = 0
for p in P.values():
    for q in p['prisms']:
        h = np.array(q['poly']); n = len(h); c = [F.ang(h[(i+1)%n]-h[i], h[(i+2)%n]-h[(i+1)%n]) for i in range(n)]
        if min(c) <= 0 or abs(sum(c) - 2*math.pi) > 1e-6 or q['z1'] <= q['z0']: bad += 1; print('not convex', p['name'], min(c))
print('bad prisms', bad)
# mass data from random points in the true shapes of R3 and in one lid piece
def mc(prisms, n=1500000):
    b = np.array([np.r_[Polygon(g).bounds if isinstance(g, np.ndarray) else g.bounds, a, c] for g, a, c, r in prisms]); lo = np.r_[b[:, :2].min(0), b[:, 4].min()]; hi = np.r_[b[:, 2:4].max(0), b[:, 5].max()]
    x = rng.uniform(lo, hi, (n, 3)); w = np.zeros(n)
    for g, a, c, r in prisms: w += r * (contains_xy(Polygon(g) if isinstance(g, np.ndarray) else g, x[:, 0], x[:, 1]) & (x[:, 2] >= a) & (x[:, 2] < c))
    w *= np.prod(hi - lo) / n; M = w.sum(); c = (w[:, None] * x).sum(0) / M; d = x - c; return M, c, np.einsum('n,nij->ij', w, np.einsum('ni,ni->n', d, d)[:, None, None] * np.eye(3) - d[:, :, None] * d[:, None])
O = {o['name']: o for o in json.load(open('outlines.json'))}; keep = {}; orig = F.piece
F.piece = lambda name, mat, prisms, hulls, **k: (keep.__setitem__(name, prisms), orig(name, mat, prisms, hulls, **k))[1]
F.rails(); F.bolts(); o = O['L_100']; keep['L_100'] = [(Polygon(o['outer'], o['holes']), o['z0'], o['z1'], 2500.)]
for n in ('R3', 'R0', 'B_03h', 'L_100'):
    M, c, I = mc(keep[n]); J = np.array(P[n]['inertia']); print(n, 'mass g %.3f / %.3f' % (P[n]['mass']*1e3, M*1e3), 'com off mm %.3f' % (1e3*np.linalg.norm(c-P[n]['com'])), 'inertia off %.2f %%' % (100*np.abs(I-J).max()/J.max()))
hit = {}
L = [(p['name'], Polygon(q['poly']), q['z0'], q['z1']) for p in P.values() for q in p['prisms']]
from shapely import STRtree
T = STRtree([l[1] for l in L]); a, b = T.query([l[1] for l in L], predicate='intersects')
for i, j in zip(a, b):
    if i < j and L[i][0] != L[j][0]:
        d = min(L[i][3], L[j][3]) - max(L[i][2], L[j][2])
        if d > 1e-6:
            v = L[i][1].intersection(L[j][1]).area * d * 1e9
            if v > .01: k = (L[i][0][0], L[j][0][0]); h = hit.setdefault(k, [0, 0]); h[0] += 1; h[1] = max(h[1], round(v, 2)); 
print('overlaps at rest (kind pair: count, largest mm3):', hit)
r3 = P['R3']; pts = np.concatenate([np.array(q['poly']) for q in r3['prisms'] if q['z0'] < 1e-6]); H = Polygon(pts).convex_hull if len(pts) > 2 else None
from shapely.geometry import MultiPoint, Point
H = MultiPoint(pts).convex_hull; print('R3 stands: centre of mass inside the foot by mm %.1f, height %.1f' % (1e3*H.exterior.distance(Point(r3['com'][:2]))*(1 if H.contains(Point(r3['com'][:2])) else -1), 1e3*r3['com'][2]))
for n in ('R0','R3','B_00h','B_00n','C_0','S_00','P_0'): print(n, 'mass g %.1f' % (P[n]['mass']*1e3), 'prisms', len(P[n]['prisms']))
