"""Leaves out the plants that no picture of this run can show: 225,000 far trees and 134,000 tufts of grass are loaded again for every picture.
A plant stays if it stands inside the picture's wedge on the ground plus a margin (its shadow and its neighbours' shadows), in any picture of the run.
Each one keeps its old number (attribute id), so its own shade of green does not change.   thin([(4x4 camera, lens) ...], far=True)"""
import math
import bpy, numpy as np
MARGIN = {'land_grass': 12., 'land_trees_far': 170., 'land_trees_mid': 260.}
VILLAGE = {'VIL_grass': 10., 'VIL_foliage_leaf': 32., 'VIL_foliage_blossom': 32.}
GROUPS = ('OX_g_',), ('HER_moss',), ('TEAR_',)


def wedge(P, M, lens, m):
    p, f = M[:3, 3], -M[:3, 2]; h = math.hypot(f[0], f[1]); tx, ty = 18.6 / lens, 18.6 / lens * 9 / 16; low = h - ty * abs(f[2])
    if low < .25: return np.ones(len(P), bool)                                   # looks steeply up or down: everything stays
    k = tx / low; a = np.array([f[0], f[1]]) / h; d = P[:, :2] - p[:2]; y = d @ a; x = np.abs(d @ np.array([-a[1], a[0]]))
    return (y > -m) & (x < np.maximum(y, 0.) * k * 1.03 + m * math.hypot(1., k))


def thin(cams, far=True, which=MARGIN):
    out = []
    for n, m in which.items():
        o = bpy.data.objects.get(n)
        if not o or (not far and n != 'land_grass'): continue
        me = o.data; N = len(me.vertices); P = np.empty(N * 3, 'f'); me.vertices.foreach_get('co', P); W = np.array(o.matrix_world); P = P.reshape(-1, 3) @ W[:3, :3].T + W[:3, 3]
        on = np.zeros(N, bool)
        for M, lens in cams: on |= wedge(P, np.asarray(M, float), lens, m)
        if on.all(): continue
        i = np.flatnonzero(on); A = {}
        for a in me.attributes:
            if a.name == 'position' or a.name.startswith('.') or a.domain != 'POINT' or a.data_type not in ('FLOAT_VECTOR', 'FLOAT', 'INT'): continue
            k, w = ('vector', 3) if a.data_type == 'FLOAT_VECTOR' else ('value', 1); q = np.empty(N * w, 'i4' if a.data_type == 'INT' else 'f'); a.data.foreach_get(k, q); A[a.name] = a.data_type, k, q.reshape(N, w)[i]
        if 'id' not in A: A['id'] = 'INT', 'value', np.arange(N, dtype='i4').reshape(N, 1)[i]
        co = np.empty(N * 3, 'f'); me.vertices.foreach_get('co', co); new = bpy.data.meshes.new(n + '_thin'); new.vertices.add(len(i)); new.vertices.foreach_set('co', co.reshape(-1, 3)[i].ravel())
        for a, (t, k, q) in A.items():
            x = new.attributes.get(a) or new.attributes.new(a, t, 'POINT'); x.data.foreach_set(k, q.ravel())
        o.data = new; new.update(); out.append(f'{n} {len(i)} of {N}')
    print('[thin]', '; '.join(out) or 'everything stays', flush=True)


def groups(F, cam, pad=2.5):
    """The plants of a giant (or of the torn ground) stay out of a run in which no picture shows any of them. All or nothing per giant: so no single shadow comes or goes.
    cam(f) = (4x4 camera, lens) of scene picture f."""
    sc = bpy.context.scene; G = [[o for o in sc.objects if o.name.startswith(g) and not o.hide_render and o.type in ('MESH', 'CURVES', 'CURVE')] for g in GROUPS]; on = [False] * len(G)
    for f in sorted({F[0], F[-1], *F[::6]}):
        if all(on): break
        sc.frame_set(int(f)); M, lens = cam(f); M = np.asarray(M, float); p, z = M[:3, 3], -M[:3, 2]; half = math.atan(18. / lens * math.hypot(1, 9 / 16)) * 1.08 + .05
        for i, g in enumerate(G):
            if on[i]: continue
            for o in g:
                W = np.array(o.matrix_world); B = np.array([list(c) for c in o.bound_box]) @ W[:3, :3].T + W[:3, 3]; c = B.mean(0); r = np.linalg.norm(B - c, axis=1).max() + pad; d = np.linalg.norm(c - p)
                if d < r or math.acos(max(-1., min(1., float((c - p) @ z) / d))) < half + math.asin(min(1., r / d)): on[i] = True; break
    out = []
    for i, g in enumerate(G):
        if on[i] or not g: continue
        for o in g:
            if not any(c.data_path == 'hide_render' for c in _curves(o)): o.hide_render = True
        out.append(f'{GROUPS[i][0]}* {len(g)}')
    print('[thin] nobody sees', '; '.join(out) or '-', flush=True)


def _curves(o):
    a = o.animation_data and o.animation_data.action
    return [c for l in a.layers for s in l.strips for b in s.channelbags for c in b.fcurves] if a else []
