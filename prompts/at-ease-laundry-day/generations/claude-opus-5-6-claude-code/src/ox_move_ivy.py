"""blender -b ox/ox.blend -P src/ox_move_ivy.py  -> src/ox_move_ivy.npz
For every point of the Ox's ivy (stems and leaves): the root of its strand, the distance from the root along the strand, a phase, and how far
the strand may turn back to hanging straight down when the arm lifts (1 = all the way, less where it would hang through steel),
and how short it is drawn while the arm is up (only strands of the shoulder shell that would stand out into the air; it happens while the arm is out of the picture)."""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
import ox, ox_move as om
T0 = time.time()
K = ox.load(); ox.pose(K, 'rest'); bpy.context.view_layer.update()
rng = np.random.default_rng(12)
co = lambda o: (lambda c: (o.data.vertices.foreach_get('co', c), c.reshape(-1, 3))[1])(np.empty(len(o.data.vertices) * 3, 'f')).astype(float)
STR = {}
for o in K.col.all_objects:
    if not o.name.startswith('OX_g_vines_'): continue
    P = co(o); n = len(P); e = np.empty(len(o.data.edges) * 2, 'i'); o.data.edges.foreach_get('vertices', e); e = e.reshape(-1, 2)
    lab = np.arange(n)                                                       # islands; every tube has its points in one row
    for _ in range(200):
        m = np.minimum(lab[e[:, 0]], lab[e[:, 1]]); new = lab.copy(); np.minimum.at(new, e[:, 0], m); np.minimum.at(new, e[:, 1], m); new = new[new]
        if (new == lab).all(): break
        lab = new
    ids, first, cnt = np.unique(lab, return_index=True, return_counts=True)
    S = []
    for a, c in zip(first, cnt):
        assert (lab[a:a + c] == lab[a]).all()
        k = c // 4; q = P[a:a + k * 4].reshape(k, 4, 3).mean(1)
        hang = k > 4 and q[1, 2] - q[-1, 2] > .55 * np.linalg.norm(np.diff(q[1:], axis=0), axis=1).sum() and abs(np.linalg.norm(q[1] - q[0]) - .25) < .06
        S.append(dict(a=a, c=c, q=q, hang=bool(hang)))
    STR[o.name[11:]] = S
    print(o.name, len(S), 'strands,', sum(s['hang'] for s in S), 'hang, vertices per ring ok:', all(s['c'] % 4 == 0 for s in S))
# how far they may turn: tried against the steel in the poses in which we see the arm
ARM = ('shoulder_R', 'twist_R', 'elbow_R')
F = (1., .9, .8, .7, .6, .5, .4, .3, .2, .1, 0.)
for jt in ARM:
    for s in STR.get(jt, []): s['f'] = 1. if s['hang'] else 0.
def turn(R, f):
    q = R.T; an = np.arccos(np.clip((np.trace(q) - 1) / 2, -1, 1)); ax = np.array([q[2, 1] - q[1, 2], q[0, 2] - q[2, 0], q[1, 0] - q[0, 1]]) / (2 * np.sin(an) + 1e-12)
    X = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); return np.eye(3) + np.sin(an * f) * X + (1 - np.cos(an * f)) * X @ X
for t in (36.5, 37.0, 37.6, 38.6, 39.6):
    om.PLAIN = True; om.apply(K, t); V_, F_, n = [], [], 0
    for o in K.col.all_objects:
        if o.type == 'MESH' and o.parent and not o.name.startswith(('OX_g_', 'OX_drops', 'OX_set', 'OX_jaw', 'OX_iris', 'OX_lamp')) and len(o.data.polygons):
            M = np.array(o.matrix_world); w = co(o) @ M[:3, :3].T + M[:3, 3]
            if w[:, 1].max() < 8.5 or w[:, 2].max() < 7: continue
            o.data.calc_loop_triangles(); q = np.empty(len(o.data.loop_triangles) * 3, 'i'); o.data.loop_triangles.foreach_get('vertices', q); V_.append(w); F_.append(q.reshape(-1, 3) + n); n += len(w)
    B = BVHTree.FromPolygons(np.concatenate(V_).tolist(), np.concatenate(F_).tolist(), all_triangles=True)
    def inside(p):
        a, nn, _, d = B.find_nearest(Vector(p), .9)
        return a is not None and (Vector(p) - a).dot(nn) < -.015
    for jt in ARM:
        M = np.array(bpy.data.objects['OX_g_vines_' + jt].matrix_world); R = M[:3, :3]
        for s in STR.get(jt, []):
            if not s['hang']: continue
            q = s['q'][1:]; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; q = q[l > .30][::3]
            if not len(q): continue
            while s['f'] > 0:
                w = (s['q'][1] + (q - s['q'][1]) @ turn(R, s['f']).T) @ R.T + M[:3, 3]
                if sum(inside(p) for p in w) <= .12 * len(w): break
                s['f'] = round(s['f'] - .1, 2)
    print('pose', t, {jt: np.histogram([s['f'] for s in STR[jt] if s['hang']], [-.01, .05, .35, .65, .95, 1.01])[0].tolist() for jt in ARM if jt in STR}, round(time.time() - T0), 's')
out = {}
for jt, S in STR.items():
    n = sum(s['c'] for s in S); A = np.zeros((n, 7), 'f'); kd = KDTree(sum(len(s['q']) for s in S)); at = []; i = 0
    for s in S:
        l = np.r_[0, 0, np.cumsum(np.linalg.norm(np.diff(s['q'][1:], axis=0), axis=1))]; ph = rng.uniform(0, 6.283); f = s.get('f', 1. if s['hang'] else 0.)
        for j, p in enumerate(s['q']):
            row = (*(s['q'][1] if s['hang'] and j else p), l[j] if s['hang'] else 0., ph, f if s['hang'] else 0., .22 if jt == 'shoulder_R' and s['hang'] and f < .55 else 1.); kd.insert(p, i); at.append(row); i += 1
            A[s['a'] + 4 * j:s['a'] + 4 * j + 4] = row
    kd.balance(); at = np.array(at, 'f'); out['OX_g_vines_' + jt] = A
    for s in S: assert s['c'] == 4 * len(s['q'])
    # roots of clinging stems: every point is its own root
    v = co(bpy.data.objects['OX_g_vines_' + jt]); m = A[:, 3] == 0; A[m, :3] = v[m]
    o = bpy.data.objects.get('OX_g_ivy_' + jt)
    if o:
        p = co(o); L = at[[kd.find(q)[1] for q in p]].copy(); m = L[:, 3] == 0; L[m, :3] = p[m]; L[:, 4] += rng.uniform(-.5, .5, len(L)); out[o.name] = L
np.savez_compressed(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ox_move_ivy.npz'), **out)
print('SAVED', len(out), 'objects', sum(map(len, out.values())), 'points', round(time.time() - T0), 's')
