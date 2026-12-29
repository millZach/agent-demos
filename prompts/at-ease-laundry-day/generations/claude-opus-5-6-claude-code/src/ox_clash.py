"""blender -b ox.blend -P ox_clash.py: do parts of different joints cut deeper into each other than at rest, in any pose
or while the setter unfolds? Counts crossing triangle pairs of every pair of parts."""
import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree
import ox
T0 = time.time()
K = ox.load()
OB = {}
for o in K.col.all_objects:
    if o.type == 'MESH' and not o.name.startswith(('OX_g_', 'OX_drops', 'OX_lamp')) and o.parent:
        me = o.data
        me.calc_loop_triangles()
        co = np.empty(len(me.vertices) * 3, 'f'); me.vertices.foreach_get('co', co)
        t = np.empty(len(me.loop_triangles) * 3, 'i'); me.loop_triangles.foreach_get('vertices', t)
        OB[o.name[3:]] = (o, co.reshape(-1, 3), t.reshape(-1, 3).tolist())
def state():
    bpy.context.view_layer.update()
    return {n: np.array(o.matrix_world) for n, (o, _, _) in OB.items()}
def world(n, M):
    return OB[n][1] @ M[:3, :3].T + M[:3, 3]
def count(names, S, only=None):
    B, out = {n: (w.min(0), w.max(0), w) for n in names for w in [world(n, S[n])]}, {}
    tree = {}
    def tr(n):
        if n not in tree:
            tree[n] = BVHTree.FromPolygons(B[n][2].tolist(), OB[n][2])
        return tree[n]
    L = sorted(names)
    for i, a in enumerate(L):
        for b in L[i + 1:]:
            if OB[a][0].parent == OB[b][0].parent or (only and not only(a, b)):
                continue
            if (B[a][0] < B[b][1]).all() and (B[b][0] < B[a][1]).all():
                out[a, b] = len(tr(a).overlap(tr(b)))
    return out
ox.pose(K, 'rest'); R = state()
base = count(list(OB), R)
print('at rest, parts of different joints that cross:', sorted(((v, *k) for k, v in base.items() if v > 0), reverse=True)[:22], f'{time.time() - T0:.0f}s')
def rel(S, a, b):
    return np.linalg.inv(S[a]) @ S[b]
def check(tag):
    S = state()
    moved = lambda a, b: np.abs(rel(S, a, b) - rel(R, a, b)).max() > 1e-4
    c = count(list(OB), S, moved)
    bad = sorted(((v - base.get(k, 0), *k) for k, v in c.items() if v > base.get(k, 0) * 1.25 + 12), reverse=True)
    print(tag, 'OK' if not bad else bad[:14], f'{time.time() - T0:.0f}s')
for p in ('catch', 'pin', 'place'):
    ox.pose(K, p); check(p)
for p in ('pin', 'place'):
    for m in (.15, .3, .45, .6, .75, .9):
        ox.pose(K, p, m); check(f'{p} {m}')
for s, x, y in ((-1, 0, 0), (1, 13, 13), (0, -13, -4), (.6, -13, 13), (-.6, 13, -13)):
    ox.pose(K, 'rest'); ox.look(K, s); ox.glass_tilt(K, x, y); ox.iris(K, .5 + .5 * s); check(f'eye {s} tilt {x},{y}')
for y, n in ((20, 8), (-20, -8), (0, 10), (0, -10)):
    ox.pose(K, 'rest'); ox.head(K, y, n); check(f'head {y},{n}')
if 'fold' in sys.argv:
    for t in (.1, .2, .3, .4, .5, .6, .75, .9):
        ox.pose(K, 'rest'); ox.setter(K, t); check(f'setter {t}')
