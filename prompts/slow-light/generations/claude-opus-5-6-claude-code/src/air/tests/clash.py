"""Does a flyer go through the giant it lives with? Distance from each one to the skin and the ears of the giant's body at the same own time.  python air/tests/clash.py [seconds from to]   (on the farm: needs giant/cache)"""
import pathlib, sys
import numpy as np
R = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R), str(R.parent / "src"), str(R.parent), str(R.parent / "take")]
import herd as H; H.ON = True
import life as Z, flight as L
from giant import api as G
from scipy.spatial import cKDTree
a, b = (float(q) for q in sys.argv[1:3]) if len(sys.argv) > 2 else (-6, 12); T = np.arange(a, b, .1); f = Z.Flyers(); n0 = len(f.t.P) - sum(1 + d.get("train", 0) for d in H.GUESTS); k = n0
body = {}
def skin(name, t):
    if name not in body: body[name] = G.Giant(name, True)
    g = body[name]; q = G.Times(float(t)); return np.concatenate([g.shape(q), g.ear("L", q), g.ear("R", q)])
P = {d["giant"]: None for d in H.GUESTS}
for name in P: P[name] = [cKDTree(skin(name, t)) for t in T]
for d in H.GUESTS:
    for j in range(1 + d.get("train", 0)):
        x = f.t.at(T, np.full(len(T), k)); fly = x[:, 11] < .5; D = np.array([tr.query(p)[0] for tr, p in zip(P[d["giant"]], x[:, :3])]); i = np.flatnonzero(fly); s = np.flatnonzero(~fly); w = i[np.argsort(D[i])[:3]] if len(i) else []
        print(f"{d['giant']}.{d.get('seat', 'round')}{'+' * j}: in the air nearest", " ".join(f"{D[q]:.2f} m at own {T[q]:.1f}" for q in w), "| under .35 m for", round(float((D[i] < .35).sum() * .1), 1), "s", f"| sitting: middle of the body {D[s].min():.3f} to {D[s].max():.3f} m from the skin" if len(s) else ""); k += 1
