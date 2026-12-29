"""Clashes of the moving Heron with everything around it, real meshes, whole film.
    blender -b heron/heron.blend -P src/heron_move_clash.py -- <i> <n> <from> <to> <step> [ox]
Village and tower come from heron/village_near.npz, the ropes from line_move, the Ox (hand, tool, gun, body) from ox/ox.blend + ox_move when 'ox' is given.
Prints for every time: machine against itself (only what is worse than at rest), arm and gun against the village, the ropes, the Ox."""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import heron
import heron_move as hm
import heron_move_check as ck
import line_move

t0 = time.time()
a = sys.argv[sys.argv.index('--') + 1:]
i, n, f0, f1, st = int(a[0]), int(a[1]), float(a[2]), float(a[3]), float(a[4])
ROOT = '/work/atease'
ARM = ('hand', 'index', 'middle', 'ring', 'little', 'thumb', 'wrist', 'fore', 'elbowR', 'elbow_R', 'upperR', 'armR', 'uarm')
K = heron.load()
OB = ck.objects(K)
heron.pose(K, 'rest')
R, W, tree = ck.cuts(OB)
right = {'shoulder_R', 'swing_R', 'twist_R', 'elbow_R', 'roll_R', 'wrist_R', 'wrist2_R'} | set(hm.FING) | {'index_tip'}


def limb(o):
    """arm, gun or body: whichever joint comes first on the way to the root"""
    p = o.parent
    while p:
        q = p.name[4:]
        if q in right:
            return 'arm'
        if q in ('elbow_L', 'twist_L', 'barrel'):
            return 'gun'
        p = p.parent
    return 'body'


L = [limb(q[1]) for q in OB]
import os.path
VIL_NPZ = os.environ.get('VIL_NPZ', ROOT + '/heron/village_near.npz')
Z = np.load(VIL_NPZ) if os.path.exists(VIL_NPZ) else dict(P=np.array([[0, 0, -99.], [1, 0, -99], [0, 1, -99], [0, 0, 6.], [.001, 0, 6], [0, .001, 6]]), F=np.array([[3, 4, 5]]), N=np.array([0]), names=np.array(['none']))      # until it is there: only the machine itself, ropes, Ox
VP, VF, VN = Z['P'], Z['F'], Z['N']
names = Z['names']
c = VP[VF].mean(1)
keep = c[:, 2] > 5.8
VF, VN = VF[keep], VN[keep]
use = np.unique(VF)
new = np.zeros(len(VP), int)
new[use] = np.arange(len(use))
VIL = BVHTree.FromPolygons(VP[use].tolist(), new[VF].tolist(), all_triangles=True)
KO = []
if 'ox' in a:
    import ox
    import ox_move
    with bpy.data.libraries.load(ROOT + '/ox/ox.blend') as (s, d):
        d.collections = ['OX']
    bpy.context.scene.collection.children.link(d.collections[0])
    O = ox.load()
    OX = [(o.name, o, *ck.tri(o)) for o in O.root.children_recursive if o.type == 'MESH' and len(o.data.polygons)]


def ropes(t):
    P, F = [], []
    for y in (-.6, .6):
        for f in (line_move.strand, line_move.back):
            x = np.linspace(-11.72, 11.72, 200)
            q = f(x, y, t)
            C = np.stack([x, np.broadcast_to(q[0], x.shape), np.broadcast_to(q[1], x.shape)], 1)
            k = len(P) * 200 * 3
            P.append((C[:, None] + .022 * np.array([[0, 1, 0], [0, -.5, .87], [0, -.5, -.87]])).reshape(-1, 3))
            for j in range(199):
                for m in range(3):
                    u, v = k + j * 3 + m, k + j * 3 + (m + 1) % 3
                    F += [(u, v, v + 3), (u, v + 3, u + 3)]
    return BVHTree.FromPolygons(np.concatenate(P).tolist(), F)


print('loaded', round(time.time() - t0), 's', len(OB), 'parts,', {k: L.count(k) for k in set(L)}, flush=True)
for t in np.arange(f0, f1 + 1e-6, st)[i::n]:
    hm.apply(K, t)
    C, W, tree = ck.cuts(OB)
    bad = {k: (round(v[1], 2), 'rest', round(R.get(k, (0, 0.))[1], 2), v[2].round(1).tolist()) for k, v in C.items() if v[1] > R.get(k, (0, 0.))[1] + .06}
    out, near = {}, (9., '')
    ro = ropes(t)
    if KO is not None and 'ox' in a:
        ox_move.apply(O, t)
        OT = [(nm, P @ np.array(o.matrix_world).T[:, :3], F) for nm, o, P, F in OX if not o.hide_render]
        OT = [q for q in OT if q[1][:, 0].min() < 1.]
        OT = [(nm, BVHTree.FromPolygons(P.tolist(), F.tolist(), all_triangles=True), P) for nm, P, F in OT]
    for k, q in enumerate(OB):
        if L[k] == 'body':
            continue
        T = tree(k)
        h = [(x, y) for x, y in VIL.overlap(T) if names[VN[x]] != 'VIL_tower' or t < 51.]
        if h:
            nm = {}
            for x, _ in h:
                s = str(names[VN[x]])
                nm[s] = nm.get(s, 0) + 1
            p = W[k][[q[3][y][0] for _, y in h[:500]]]
            out[q[0], 'village'] = dict(sorted(nm.items(), key=lambda z: -z[1])[:3]), p.mean(0).round(1).tolist(), 'size', round(float(np.ptp(p, axis=0).max()), 2)
        h = ro.overlap(T)
        if h:
            out[q[0], 'rope'] = len(h)
        if L[k] == 'arm':
            w = W[k][::max(1, len(W[k]) // 60)]
            for p in w:
                e = VIL.find_nearest(Vector(p), near[0])
                if e[0] is not None and e[3] < near[0]:
                    near = (e[3], q[0], str(names[VN[e[2]]]))
            if 'ox' in a:
                for nm, B, P in OT:
                    if B.overlap(T):
                        out[q[0], nm] = 'OX'
    print(f'TIME {t:.3f} self {bad} | world {out} | nearest to the village {round(near[0], 2)} {near[1:]}', flush=True)
print('seconds', round(time.time() - t0))
