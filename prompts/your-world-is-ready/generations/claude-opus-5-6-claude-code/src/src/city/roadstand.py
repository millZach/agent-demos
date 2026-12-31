"""Everything that stands about on and beside the road, as points from .2 to 1.5 m high -> cache/city/standing.npy, for roadcheck.py.   ./W -f -m 3 -t 3 src/city/roadstand.py   (no card, without crowd and cars)"""
import sys
sys.path[:0] = ["/root/worlds/src"]
import os, city
city.__path__ = [os.environ.get("CITY", "/root/worlds/src/city")]
import bpy
import numpy as np
from common import look, move
from city import scene


def only_things(sc, t, q):
    from people import things
    things.add(sc, t, q)


scene.crowd = only_things
sc = look.fresh()
move.begin(0.0, True)
scene.load(sc, 0.0, "move")
bpy.context.view_layer.update()
X, who, names, own = [], [], [], {}
SKIP = ("far car", "cab sign", "steam", "steam2", "asphalt", "road", "paint", "spray")
moving = {o.name for o, f in move.OBJ} | {o.name for o, f in move.PTS} | {o.name for o, f in move.LOC}


def rides(o):
    while o:
        if o.name in moving:
            return True
        o = o.parent


for o in sc.objects:
    if o.type != "MESH" or o.name.split(".")[0] in SKIP or rides(o):
        continue
    if o.data not in own:
        v = np.empty(len(o.data.vertices) * 3, "f4"); o.data.vertices.foreach_get("co", v)
        e = np.empty(len(o.data.edges) * 2, "i4"); o.data.edges.foreach_get("vertices", e)
        own[o.data] = v.reshape(-1, 3), e.reshape(-1, 2)
    v, e = own[o.data]
    M = np.array(o.matrix_world)
    p = v @ M[:3, :3].T + M[:3, 3]
    if not len(p) or p[:, 2].min() > 1.5 or np.abs(p[:, 0]).min() > 60 or p[:, 1].max() < -70 or p[:, 1].min() > 60:
        continue
    a, b = p[e[:, 0]], p[e[:, 1]]                                           # long edges have no points in between: some are put there
    L = np.linalg.norm(a - b, axis=1)
    m = (L > .3) & (np.minimum(a[:, 2], b[:, 2]) < 1.5) & (np.maximum(a[:, 2], b[:, 2]) > .2) & (L < 80)
    more = [a[m] + (b[m] - a[m]) * u for u in np.linspace(.02, .98, 24)] if m.any() else []
    p = np.concatenate([p, *more])
    k = (p[:, 2] > .2) & (p[:, 2] < 1.5) & (np.abs(p[:, 0]) < 60) & (p[:, 1] > -70) & (p[:, 1] < 60)
    if k.any():
        q = np.unique(np.round(p[k, :2], 2), axis=0)
        X.append(q); who.append(np.full(len(q), len(names))); names.append(o.name)
X, who = np.concatenate(X), np.concatenate(who)
np.save("/root/worlds/cache/city/standing.npy", dict(X=X, who=who, names=names), allow_pickle=True)
print("STANDING", len(names), "things,", len(X), "points", flush=True)
far = [(o, f) for o, f in move.OBJ if o.name.startswith("far car")]
T = np.arange(-3.1, 8.41, .1)
np.save("/root/worlds/cache/city/farcars.npy", np.array([[(m[0][3], m[1][3], np.arctan2(m[1][0], m[0][0]) + np.pi / 2) for m in (move._m(f(t)) for t in T)] for o, f in far]))
print("FAR CARS", len(far), flush=True)
