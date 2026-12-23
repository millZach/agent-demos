"""bash folk/py clothtest.py who    the cut of the clothes before they fall, and the body in them"""
import sys, quick
from bake import *
it = []
for who in sys.argv[1:]:
    p = crew.person(who); P, G = p.parts(head=False, fine=False, hands="simple"); lo, hi = core.bounds(P, .02); B, BF = core.mesh(P, G, lo, hi, .012, 2); V, F, C = [B], [BF], [np.full((len(B), 3), .4) * (1.2, .8, .6)]; n = len(B); w = WEAR[who]
    for a in w["set"]:
        a = dict(a); k, nm = a.pop("kind"), a.pop("name"); v, f = dress(p, w["h"], **a) if k == "dress" else sash(p, w["h"], **a)[:2] if k == "sash" else cloth.garment(p, k, h=w["h"], **a); v, f, _ = (v, f, 0) if k == "sash" else whole(v, f, np.zeros(len(v), bool)); V.append(v); F.append(f + n); C.append(np.tile(np.array(w["cols"][nm]), (len(v), 1))); n += len(v)
    V, F, C = np.concatenate(V), np.concatenate(F), np.concatenate(C)
    for y in (20, 110):
        it.append(dict(V=V, F=F, C=C, yaw=y, box=(-.75, 0, .75, 1.85)))
quick.sheet(f"{HERE}/look/folk/cut.jpg", it, 6, 330, 400)
