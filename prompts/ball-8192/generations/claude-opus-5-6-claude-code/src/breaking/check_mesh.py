"""slices the finished glass meshes at mid height: overlap between neighbours and open gap in the unbroken disc"""
import json, sys, numpy as np, broken_glass as G
from shapely.geometry import Polygon
from shapely import STRtree, union_all
for K, st, ch in (('L', .0006, 1.), ('F', .0009, .6)):
    P = []; M = len(G.Q) * 2 + 4
    for i, o in enumerate(json.load(open('outlines.json'))):
        if o['name'][0] != K: continue
        V = G.glass_piece(o, st, 1000 + i, ch)[0].reshape(M, -1, 3); r = V[len(G.Q) + 1]; q = Polygon(r[:, :2]); P.append(q if q.is_valid else q.buffer(0)); 
        if not q.is_valid: print('outline crosses itself', o['name'], '%.4f mm2' % (abs(P[-1].area - q.area) * 1e6))
    T = STRtree(P); a, b = T.query(P, predicate='intersects'); ov = [(P[i].intersection(P[j]).area * 1e6) for i, j in zip(a, b) if i < j]
    u = union_all(P); full = union_all([p.buffer(2e-5) for p in P]); gap = (full.buffer(-2e-5).area - u.area) * 1e6; L = sum(p.length for p in P) / 2 * 1e3
    print(K, len(P), 'overlap mm2 total %.4f worst %.4f' % (sum(ov), max(ov, default=0)), '| mean open width mm %.4f' % (gap / L))
