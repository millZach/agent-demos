"""Checks of heron_move.py with the real meshes.
    blender -b heron.blend -P heron_move_check.py -- clash <i> <n>     parts against each other and against the tower, times i::n
    blender -b heron.blend -P heron_move_check.py -- rams <from> <to>  every rod inside its barrel
"""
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

t0 = time.time()
a = sys.argv[sys.argv.index('--') + 1:]
SPAN = (float(a[1]), float(a[2])) if a[0] == 'rams' and len(a) > 2 else (19., 27.2)
VILLAGE = '/work/atease/village/village.blend'
HAND = ('hand', 'index', 'middle', 'ring', 'little', 'thumb', 'wrist', 'forearm')


def tri(o):
    P = np.empty(len(o.data.vertices) * 3, 'f')
    o.data.vertices.foreach_get('co', P)
    o.data.calc_loop_triangles()
    F = np.empty(len(o.data.loop_triangles) * 3, 'i')
    o.data.loop_triangles.foreach_get('vertices', F)
    return np.c_[P.reshape(-1, 3), np.ones(len(P) // 3)], F.reshape(-1, 3)


def objects(K):
    out = []
    for o in K.root.children_recursive:
        n = o.name[4:]
        if o.type == 'MESH' and len(o.data.polygons) and not n.startswith(('moss', 'ivy', 'grass')) and not n.endswith('drips'):
            P, F = tri(o)
            out.append((n, o, P, F.tolist(), o.parent.name[4:]))
    return out


def cuts(OB):
    W = [q[2] @ np.array(q[1].matrix_world).T[:, :3] for q in OB]
    lo, hi = np.array([w.min(0) for w in W]), np.array([w.max(0) for w in W])
    T, out = {}, {}

    def tree(i):
        if i not in T:
            T[i] = BVHTree.FromPolygons(W[i].tolist(), OB[i][3], all_triangles=True)
        return T[i]
    for i in range(len(OB)):
        for j in np.flatnonzero((lo[i] <= hi).all(1) & (hi[i] >= lo).all(1)):
            A, B = OB[i][0], OB[j][0]
            if j <= i or OB[i][4] == OB[j][4] or A.startswith('iris') and B.startswith('iris'):
                continue
            if A.rsplit('_', 1)[0] == B.rsplit('_', 1)[0] and A.endswith(('barrel', 'rod', 'sleeve')) and B.endswith(('barrel', 'rod', 'sleeve')):
                continue
            h = tree(i).overlap(tree(j))
            if h:
                pts = np.array([W[i][OB[i][3][k[0]]].mean(0) for k in h[:4000]])
                out[A, B] = len(h), float(np.ptp(pts, axis=0).max()), pts.mean(0)
    return out, W, tree


def tower():
    with bpy.data.libraries.load(VILLAGE) as (src, dst):
        dst.objects = [n for n in src.objects if n == 'VIL_tower']
    o = dst.objects[0]
    P, F = tri(o)
    P = P[:, :3] + np.array(o.location)
    return P, BVHTree.FromPolygons(P.tolist(), F.tolist(), all_triangles=True)


def against(OB, W, tree, tw):
    """For the parts of the hand: smallest distance to the stones, or how far their points lie inside the wall."""
    out = {}
    for i, q in enumerate(OB):
        if not q[0].startswith(HAND):
            continue
        w = W[i]
        near = w[(np.abs(w[:, 0] + 22) < 4.6) & (np.abs(w[:, 1] + 22) < 4.6) & (w[:, 2] < 9.6)]
        if not len(near):
            continue
        near = near[::max(1, len(near) // 1500)]
        d = min(tw.find_nearest(Vector(p), 1.5)[3] or 9. for p in near)
        r = np.hypot(near[:, 0] + 22, near[:, 1] + 22)
        cut = tw.overlap(tree(i))
        deep = 0.
        if cut:                                                   # how far under the top or inside the faces
            c = near[(r > 2.45) & (r < 3.33) & (near[:, 2] < 7.7)]
            deep = float(np.minimum(np.minimum(np.hypot(c[:, 0] + 22, c[:, 1] + 22) - 2.45, 3.33 - np.hypot(c[:, 0] + 22, c[:, 1] + 22)), 7.8 - c[:, 2]).max()) if len(c) else 0.
        out[q[0]] = (0. if cut else d, len(cut), deep)
    return out


def rams(K):
    """Lengths of rod, sleeve and barrel along the line between the pins, then the distance of the pins for every 1/60 s."""
    heron.pose(K, 'rest')
    N = {o.name[4:]: o for o in K.root.children_recursive}
    out = {}
    for n in sorted(q[:-4] for q in N if q.endswith('_rod')):
        A, B = N[n + '_a_pin'], N[n + '_b_pin']
        pa, pb = (np.array(q.matrix_world.translation) for q in (A, B))
        u = (pb - pa) / np.linalg.norm(pb - pa)
        ext = lambda k, p: (lambda q: (float(q.min()), float(q.max())))((tri(N[k])[0] @ np.array(N[k].matrix_world).T)[:, :3] @ u - p @ u)
        b, r = ext(n + '_barrel', pa), ext(n + '_rod', pb)
        s = ext(n + '_sleeve', (pa + pb) / 2) if n + '_sleeve' in N else None
        ja, jb = A.parent.name[4:], B.parent.name[4:]
        W = hm.fk({}, [ja, jb], dict(yaw=0., nod=0., shift=(0., 0., 0.), lean=(0., 0.)))
        la, lb = np.linalg.inv(W[ja]) @ np.append(pa, 1), np.linalg.inv(W[jb]) @ np.append(pb, 1)
        D = []
        for t in np.arange(*SPAN, 1 / 60):
            S = hm.state(t)
            W = hm.fk(S['joints'], [ja, jb], S['head'])
            D.append(np.linalg.norm((W[jb] @ lb - W[ja] @ la)[:3]))
        D = np.array(D)
        if s:
            hold = np.minimum(b[1] - (D / 2 + s[0]), (D / 2 + s[1]) - (D + r[0]))
        else:
            hold = b[1] - (D + r[0])
        room_ = D + r[0] - b[0]
        out[n] = hold.min()
        print(f'RAM {n}: pins {D.min():.3f} to {D.max():.3f} m, sits in its barrel by at least {hold.min():.3f} m (t {SPAN[0] + hold.argmin() / 60:.2f}), end of the rod to the bottom {room_.min():.3f} m, fastest {np.abs(np.gradient(D)).max() * 60:.2f} m/s')
    print('RAMS worst', min(out, key=out.get), round(min(out.values()), 3))


if __name__ == '__main__':
    K = heron.load()
    if a[0] == 'rams':
        rams(K)
        sys.exit()
    OB = objects(K)
    TP, TW = tower()
    if a[0] == 'pose':
        for ps in a[1].split(','):
            heron.pose(K, ps)
            C, W, tree = cuts(OB)
            print('TOWER', ps, {k: (round(v[0], 3), v[1], round(v[2], 2)) for k, v in against(OB, W, tree, TW).items() if v[0] < .4})
        sys.exit()
    heron.pose(K, 'rest')
    R, W, tree = cuts(OB)
    S = against(OB, W, tree, TW)
    i, n = int(a[1]), int(a[2])
    ts = np.array([float(q) for q in a[3].split(',')]) if len(a) > 3 else np.r_[np.arange(20.2, 22.5, .05), np.arange(22.6, 24.2, .3), np.arange(24.2, 25.35, .1), np.arange(25.5, 27.2, .25)]
    for t in ts[i::n]:
        hm.apply(K, t)
        C, W, tree = cuts(OB)
        bad = {k: v for k, v in C.items() if v[1] > R.get(k, (0, 0.))[1] + .06}
        T = {k: v for k, v in against(OB, W, tree, TW).items() if v[0] < .12 and not (S.get(k, (9, 0))[1] >= v[1] > 0 and t < 20.8)}
        print(f'TIME {t:.3f}', 'worse than rest:', {k: (round(v[1], 2), 'rest', round(R.get(k, (0, 0.))[1], 2), v[2].round(1).tolist()) for k, v in bad.items()},
              '| tower:', {k: (round(v[0], 3), v[1], round(v[2], 2)) for k, v in T.items()}, flush=True)
    print('seconds', round(time.time() - t0))
