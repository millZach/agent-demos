"""bash folk/py hairtest.py who ...    the hair as it is combed, before it moves: front, side, back -> look/folk/hair_<tag>.jpg"""
import sys
import numpy as np
import bake, crew, quick, heads
from bake import *
it = []
for who in sys.argv[1:]:
    mv = Move(who, "wave", n=4); keep = {}; p = mv.p; D = dict(np.load(f"{HERE}/folk/cache/head_{who}.npz")); V, F, C = heads.show(who, D); st = HAIR[who]; tree = cKDTree(D["v"]); N = core.normals(D["v"], D["f"]); fhair.HEAD[id(p)] = dict(v=D["v"], n=N, f=D["f"], scalp=D["scalp"], feel=bake.feeler(p, D, tree, N)); G = fhair.grow(p, st["style"]); P, H = p.parts(head=False, fine=False, hands="simple"); lo, hi = core.bounds(P, .02); B, BF = core.mesh(P, H, lo, hi, .014, 2)
    for n_ in ("brows", "beard"):
        if f"h_{n_}_p" in D:
            G[n_] = (D[f"h_{n_}_p"],)
    c = p.hc; Vb = np.concatenate([V, B - (0, 0, .004)]); 
    for y in (15, 80, 180):
        it.append(dict(V=Vb - c, F=np.concatenate([F, BF + len(V)]), C=np.concatenate([C, np.full((len(B), 3), .4)]), hair=[(q[0] - c, st["col"]) for q in G.values()], yaw=y, box=(-.30, -.55, .30, .25)))
quick.sheet(f"{HERE}/look/folk/hair_{sys.argv[1]}.jpg", it, 6 if len(it) > 3 else 3, 330, 440, far=2.5)
