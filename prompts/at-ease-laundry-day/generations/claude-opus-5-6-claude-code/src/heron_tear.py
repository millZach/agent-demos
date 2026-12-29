"""The hand tears loose from the moss: everything that is not machine, 0:20.1 to 0:25.

    import heron_move, heron_tear
    K = heron.load()                         # the Heron is already in the scene
    heron_move.key(K, 1195, 1505)            # its movement (the bake was made for exactly this movement)
    heron_tear.load(K, 1201, 1500)           # once per process; about 5 s. From then on only scene.frame_set(f)

No per-picture Python is needed: frame(f) does nothing and may be left out. All pieces have keys, roots and grit are read
from two cache files (roots.pc2, grit.pc2), so every picture and every moment inside a picture is the same from
any start. Read from tear/good, a link to the newest release (tear/r2, r3, ...); TEAR_BAKE=<folder> reads another bake.
After a new heron_move: `bash src/heron_tear_bake.sh && bash src/heron_tear_bake.sh release` on the farm (2 minutes), then load again.

Pictures: SWAP (20.18 s) the approved mat HER_moss_rest* gives way to the pieces. Roots under the fingers (HER_moss_catch_*
on the fingers) are pulled out of the moss while the finger rises. DONE (23.0 s, the tower is far below the picture) the pieces
that never moved give way to HER_moss_catch_tower*; clods that have fallen on the wall stay. Outside of f0..f1 the first and
last state are kept, so load it for the whole film with load(K, 1, 3600) if wanted. Collection: TEAR."""
import json
import math
import os

import numpy as np

ROOT = os.environ.get('ATEASE', '/work/atease')
SWAP, DONE = 1212, 1381


def mover(which=None):
    import heron_move
    return heron_move


def frame(f):
    """Nothing to do."""


# ================================================================================================
def _mesh(name, P, F, M, mats, N=None, smooth=True):
    import bpy
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(P)); me.vertices.foreach_set('co', np.asarray(P, 'f').ravel())
    me.loops.add(len(F) * 3); me.loops.foreach_set('vertex_index', np.asarray(F, 'i').ravel())
    me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, len(F) * 3, 3, dtype='i'))
    me.polygons.foreach_set('material_index', np.asarray(M, 'i')); me.polygons.foreach_set('use_smooth', np.full(len(F), smooth))
    for m in mats:
        me.materials.append(_mat(m))
    me.update()
    return me


def _mat(n):
    import bpy
    m = bpy.data.materials.get(n)
    if m is None and n in ('TEAR_soil', 'TEAR_root'):               # the same earth, never as smooth as a mirror: wet crumbs would flash white against the bright horizon
        m = _mat(n.replace('TEAR', 'her')).copy(); m.name = n; t = m.node_tree
        for b in [k for k in t.nodes if k.type == 'BSDF_PRINCIPLED']:
            i = b.inputs['Roughness']; x = t.nodes.new('ShaderNodeMath'); x.operation = 'MAXIMUM'; x.inputs[1].default_value = .55
            if i.is_linked:
                t.links.new(i.links[0].from_socket, x.inputs[0])
            else:
                x.inputs[0].default_value = i.default_value
            t.links.new(x.outputs[0], i); b.inputs['Specular IOR Level'].default_value = .2
    if m is None:
        import heron_mat, kit
        m = kit.material(n)
    return m


def _normals(me, N, P0):
    """Where N is given it is the shading of the approved mat, elsewhere the shape's own."""
    k = np.abs(N).sum(1) > .1
    if not k.any():
        return
    own = np.empty(len(N) * 3, 'f'); me.vertices.foreach_get('normal', own); own = own.reshape(-1, 3)
    me.normals_split_custom_set_from_vertices(np.where(k[:, None], N, own).tolist())


def _attr(me, name, v, kind='FLOAT_VECTOR'):
    a = me.attributes.new(name, kind, 'POINT')
    a.data.foreach_set('vector' if kind == 'FLOAT_VECTOR' else 'value', np.asarray(v, 'i' if kind == 'INT' else ('?' if kind == 'BOOLEAN' else 'f')).ravel())


def _curves(o, path, fr, V, how=None):
    """Straight lines between keys. V (pictures, n) or (pictures,)."""
    import bpy
    if not o.animation_data:
        o.animation_data_create()
    ad = o.animation_data
    if not ad.action:
        ad.action = bpy.data.actions.new(o.name + '_tear')
    V = np.asarray(V, float)
    for i in range(V.shape[1] if V.ndim > 1 else 1):
        v = V[:, i] if V.ndim > 1 else V
        c = ad.action.fcurve_ensure_for_datablock(o, path, index=i)
        kp = c.keyframe_points; kp.clear(); kp.add(len(fr))
        kp.foreach_set('co', np.stack([fr, v], 1).astype('f').ravel())
        kp.foreach_set('interpolation', np.full(len(fr), 0 if how == 'CONSTANT' else 1, 'i'))
        c.update()


def _show(o, spans, f0, f1):
    """Visible only in the pictures spans = [(from, before)]."""
    k = sorted({f0 - 1, *(a for s in spans for a in s if f0 - 1 < a <= f1 + 1)})
    v = [0. if any(a <= f < b for a, b in spans) else 1. for f in k]
    for p in ('hide_render', 'hide_viewport'):
        _curves(o, p, np.array(k, float), np.array(v), 'CONSTANT')


def _tree(name):
    import bpy
    g = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    new, link = g.nodes.new, g.links.new
    i, o = new('NodeGroupInput'), new('NodeGroupOutput')

    def named(n, t):
        a = new('GeometryNodeInputNamedAttribute'); a.data_type = t; a.inputs['Name'].default_value = n
        return a.outputs['Attribute']

    def M(op, *a):
        m = new('ShaderNodeMath'); m.operation = op
        for k, x in enumerate(a):
            if isinstance(x, (int, float)):
                m.inputs[k].default_value = x
            else:
                link(x, m.inputs[k])
        return m.outputs[0]
    return g, new, link, i, o, named, M


def _grit_nodes(col):
    """Copies at the points: nothing before the birth, turning until they land. All from the time of the scene."""
    g, new, link, i, o, named, M = _tree('TEAR_grit')
    c = new('GeometryNodeCollectionInfo'); c.inputs['Collection'].default_value = col; c.inputs['Separate Children'].default_value = True; c.inputs['Reset Children'].default_value = True
    p = new('GeometryNodeInstanceOnPoints'); link(i.outputs[0], p.inputs['Points']); link(c.outputs[0], p.inputs['Instance']); p.inputs['Pick Instance'].default_value = True
    link(named('idx', 'INT'), p.inputs['Instance Index'])
    t = new('GeometryNodeInputSceneTime').outputs['Frame']
    age = M('SUBTRACT', M('MINIMUM', t, named('t1', 'FLOAT')), named('t0', 'FLOAT'))
    r = new('FunctionNodeAxisAngleToRotation'); link(named('axis', 'FLOAT_VECTOR'), r.inputs[0]); link(M('MULTIPLY_ADD', M('MAXIMUM', age, 0.), named('spin', 'FLOAT'), named('t0', 'FLOAT')), r.inputs[1])
    link(r.outputs[0], p.inputs['Rotation'])
    born = M('GREATER_THAN', t, named('t0', 'FLOAT'))
    link(M('MULTIPLY', named('size', 'FLOAT'), born), p.inputs['Scale'])
    link(p.outputs[0], o.inputs[0])
    return g


def _root_nodes(leaf):
    """Lines to thin round roots; leaves sit on the thick ones."""
    g, new, link, i, o, named, M = _tree('TEAR_roots')
    m = new('GeometryNodeMeshToCurve'); link(i.outputs[0], m.inputs['Mesh'])
    c = new('GeometryNodeCurvePrimitiveCircle'); c.inputs['Resolution'].default_value = 5; c.inputs['Radius'].default_value = 1.
    s = new('GeometryNodeCurveToMesh'); link(m.outputs[0], s.inputs['Curve']); link(c.outputs[0], s.inputs['Profile Curve']); link(named('rad', 'FLOAT'), s.inputs['Scale'])
    q = new('GeometryNodeSetMaterial'); q.inputs['Material'].default_value = _mat('TEAR_root'); link(s.outputs[0], q.inputs['Geometry'])
    h = new('GeometryNodeSetShadeSmooth'); link(q.outputs[0], h.inputs[0])
    ob = new('GeometryNodeObjectInfo'); ob.inputs['Object'].default_value = leaf
    p = new('GeometryNodeInstanceOnPoints'); link(m.outputs[0], p.inputs['Points']); link(ob.outputs['Geometry'], p.inputs['Instance']); link(named('leaf', 'BOOLEAN'), p.inputs['Selection'])
    a = new('FunctionNodeAlignRotationToVector'); a.axis = 'Y'; link(new('GeometryNodeInputTangent').outputs[0], a.inputs['Vector'])
    ro = new('FunctionNodeRotateRotation'); ro.rotation_space = 'LOCAL'; link(a.outputs[0], ro.inputs[0]); e = new('FunctionNodeEulerToRotation'); link(named('turn', 'FLOAT_VECTOR'), e.inputs[0]); link(e.outputs[0], ro.inputs[1])
    link(ro.outputs[0], p.inputs['Rotation']); link(named('lsize', 'FLOAT'), p.inputs['Scale'])
    j = new('GeometryNodeJoinGeometry'); link(h.outputs[0], j.inputs[0]); link(p.outputs[0], j.inputs[0]); link(j.outputs[0], o.inputs[0])
    return g


def _cache(o, path, f0):
    m = o.modifiers.new('path', 'MESH_CACHE')
    m.cache_format, m.filepath, m.interpolation, m.play_mode, m.time_mode = 'PC2', path, 'LINEAR', 'SCENE', 'FRAME'
    m.frame_start = float(f0)                                       # the start inside the file is 0
    m.forward_axis, m.up_axis = 'POS_Y', 'POS_Z'
    return m


# ================================================================================================
def _kinds(col):
    """What falls: five lumps of earth, two scraps of moss, a leaf, a bit of root. Radius 1, so 'size' is metres."""
    import bpy
    import heron_plants as hp
    rng = np.random.default_rng(12)
    from heron_kit import noise3
    n, m = 14, 9
    for k in range(5):
        U, W = np.meshgrid(np.arange(n) * 2 * math.pi / n, np.linspace(0, math.pi, m))
        D = np.stack([np.sin(W) * np.cos(U), np.sin(W) * np.sin(U), np.cos(W)], -1).reshape(-1, 3)
        s = rng.uniform(.65, 1.15, 3)
        P = D * s * (1 + .42 * noise3(D + k * 7.1, 1.3, k) + .26 * noise3(D + k * 3.3, 3.1, k + 5) + .10 * noise3(D, 7., k))[:, None]
        i, j = np.meshgrid(np.arange(m - 1), np.arange(n), indexing='ij'); a, b, c, d = i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n
        F = np.concatenate([np.stack([a, b, c], -1).reshape(-1, 3), np.stack([a, c, d], -1).reshape(-1, 3)]); S = hp.Soup(); S.add(P, F, 0)
        for _ in range(4):
            o = rows(rng.normal(size=3)) * .6; e = rows(rng.normal(size=3)); hp.tube(S, [o, o + e * .7, o + e * 1.2 + rng.normal(0, .3, 3)], .06, .02, 1, 3)
        me = S.mesh(f'TEAR_k{k}', ('TEAR_soil', 'TEAR_root')); r = np.concatenate(S.P) * .02 + rng.uniform(0, 5, 3)
        me.attributes['rest'].data.foreach_set('vector', r.astype('f').ravel())
        col.objects.link(bpy.data.objects.new(f'TEAR_k{k}', me))
    for k in range(2):                                              # a few stems of the same moss
        S = hp.clump(90 + k); keep = hp.Soup(); q = np.arange(1, len(S.P)); ph = rng.permutation(46)[:7 + 5 * k]
        for i in range(len(S.P)):
            pass
        P, F, M = np.concatenate(S.P), np.concatenate(S.F), np.concatenate(S.M); c = P[F].mean(1)
        a = rng.uniform(0, 6.28); near = (np.abs(c[:, 0] * math.cos(a) + c[:, 1] * math.sin(a) - .012) < .013) & (M == 0)
        u, inv = np.unique(F[near], return_inverse=True); P = P[u]; P = (P - P.mean(0)) / .022
        keep.add(P, inv.reshape(-1, 3), 0); me = keep.mesh(f'TEAR_k{5 + k}', ('her_sprig',))
        col.objects.link(bpy.data.objects.new(f'TEAR_k{5 + k}', me))
    S = hp.Soup(); st = hp.RNG.bit_generator.state
    hp.leaves(S, np.zeros((1, 3)), np.array([[0, 1., 0]]), np.array([[0, 0, 1.]]), 2.2, 0); hp.RNG.bit_generator.state = st
    S.P[0] -= (0, 1., 0); col.objects.link(bpy.data.objects.new('TEAR_k7', S.mesh('TEAR_k7', ('her_ivy',))))
    S = hp.Soup(); t = np.linspace(-1, 1, 7); hp.tube(S, np.column_stack([t * 1.6, .35 * np.sin(t * 3), .3 * np.cos(t * 2)]), .09, .05, 0, 4); hp.tube(S, [(0, 0, .3), (.3, .5, .5), (.4, .9, .4)], .05, .02, 0, 3)
    col.objects.link(bpy.data.objects.new('TEAR_k8', S.mesh('TEAR_k8', ('TEAR_root',))))
    import props                                                    # a drop of water, the same as the film's
    me = bpy.data.meshes.new('TEAR_k9'); import bmesh; bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.); bm.to_mesh(me); bm.free(); me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.materials.append(props.water()); col.objects.link(bpy.data.objects.new('TEAR_k9', me))
    for k in range(3):                                              # earth below, moss on top
        U, W = np.meshgrid(np.arange(18) * 2 * math.pi / 18, np.linspace(0, math.pi, 11)); D = np.stack([np.sin(W) * np.cos(U), np.sin(W) * np.sin(U), np.cos(W)], -1).reshape(-1, 3)
        P = D * (1.0, rng.uniform(.6, .9), .52) * (1 + .5 * noise3(D + k * 5.1, 1.2, k) + .3 * noise3(D + k * 2.3, 2.9, k + 5) + .16 * noise3(D, 7., k))[:, None]
        i, j = np.meshgrid(np.arange(10), np.arange(18), indexing='ij'); a, b, c, d = i * 18 + j, (i + 1) * 18 + j, (i + 1) * 18 + (j + 1) % 18, i * 18 + (j + 1) % 18
        F = np.concatenate([np.stack([a, b, c], -1).reshape(-1, 3), np.stack([a, c, d], -1).reshape(-1, 3)]); S = hp.Soup(); S.add(P, F, 0)
        for _ in range(16):
            o = rows(rng.normal(size=3)) * (.7, .5, .35); e = rows(o * (1, 1, 1.4) + rng.normal(0, .4, 3) - (0, 0, .5)); hp.tube(S, [o, o + e * .5, o + e * .9 + rng.normal(0, .2, 3)], .035, .012, 1, 3)
        q = hp.clump(70 + k)
        for x, y in ((-.42, -.1), (.38, .15), (0., .3), (.05, -.3)):
            P_, F_, M_ = np.concatenate(q.P), np.concatenate(q.F), np.concatenate(q.M); r_ = np.abs(P_[:, :2]).max(); t_ = M_ == 0
            u_, inv = np.unique(F_[t_], return_inverse=True); an = rng.uniform(0, 6.3); w_ = P_[u_] / r_ * .62; w_ = np.column_stack([w_[:, 0] * math.cos(an) - w_[:, 1] * math.sin(an), w_[:, 0] * math.sin(an) + w_[:, 1] * math.cos(an), w_[:, 2]])
            S.add(w_ + (x, y, .18), inv.reshape(-1, 3), 2)
        me = S.mesh(f'TEAR_ka{k}', ('TEAR_soil', 'TEAR_root', 'her_sprig')); r = np.concatenate(S.P) * .05 + rng.uniform(0, 5, 3); me.attributes['rest'].data.foreach_set('vector', r.astype('f').ravel()); col.objects.link(bpy.data.objects.new(f'TEAR_ka{k}', me))
    S = hp.Soup(); hp.leaves(S, np.zeros((1, 3)), np.array([[0, 1., 0]]), np.array([[0, 0, 1.]]), 1., 0); hp.RNG.bit_generator.state = st
    leaf = bpy.data.objects.new('TEAR_leaf', S.mesh('TEAR_leaf', ('her_ivy',)))
    return leaf


def rows(N):
    N = np.asarray(N, float)
    return N / np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-9)


def _turns(R):
    from mathutils import Matrix
    return np.array([Matrix(r).to_euler('XYZ') for r in R])


def _tufts(name, O, E, S, I, col, moss):
    """The same copies as in heron_plants."""
    import bpy
    import heron_plants as hp
    me = bpy.data.meshes.new(name); me.vertices.add(len(O)); me.vertices.foreach_set('co', np.asarray(O, 'f').ravel())
    _attr(me, 'rot', E); _attr(me, 'scl', S); _attr(me, 'idx', I, 'INT')
    o = bpy.data.objects.new(name, me); col.objects.link(o)
    o.modifiers.new('copies', 'NODES').node_group = hp.scatter(moss)
    return o


def load(K, f0=1201, f1=1500, path=None):
    import bpy
    path = path or os.environ.get('TEAR_BAKE') or next((p for p in (ROOT + '/tear/good', '/work/atease/tear/good', ROOT + '/tear') if os.path.exists(p + '/tear.npz')), ROOT + '/tear')
    path = os.path.realpath(path)                                   # 'good' points at a numbered release; a program that is already drawing keeps the one it has loaded
    Z = np.load(path + '/tear.npz')
    sc = bpy.context.scene
    col = bpy.data.collections.new('TEAR'); sc.collection.children.link(col)
    moss = bpy.data.collections['HER_moss_clumps']
    import heron_mat, kit                                         # noqa: F401  (fills kit.MAKERS)
    for m in ('TEAR_soil', 'TEAR_root'):
        kit.MAKERS[m] = lambda m=m: _mat(m)
    a, b = int(Z['f0']), int(Z['f1'])
    fr = np.arange(a, b + 1, dtype=float)
    lo, hi = max(f0 - 1, a), min(f1 + 1, b); sel = (fr >= lo) & (fr <= hi); fr = fr[sel]
    KC, KQ = Z['KC'][sel], Z['KQ'][sel]
    MATS = ('her_moss', 'TEAR_soil', 'TEAR_root', 'her_sprig')
    uO, uE, uS, uI, uc = Z['uO'], Z['uR'], Z['uS'], Z['uI'], Z['uc']
    # torn rims: tufts that lean out
    ed = Z['ed']; rng = np.random.default_rng(3); x = rows(np.cross(rng.normal(size=ed.shape), ed)); eE = _turns(np.stack([x, np.cross(ed, x), ed], -1))
    O = np.concatenate([uO, Z['eo']]); E = np.concatenate([uE, eE]); S = np.concatenate([uS, np.repeat(Z['es'][:, None], 3, 1)]); I = np.concatenate([uI, rng.integers(0, 5, len(ed))]); C = np.concatenate([uc, Z['ec']])
    cells, C0, mv, mf = Z['cells'], Z['C0'], Z['mv'], Z['mf']
    P, F, M, N = Z['mP'], Z['mF'], Z['mM'], Z['mN']
    vP, vF, vM, vL, vc = Z['vP'], Z['vF'], Z['vM'], Z['vL'], Z['vc']

    def ivy(name, k, off):
        u, inv = np.unique(vF[k], return_inverse=True)
        me = _mesh(name, vP[u] - off, inv.reshape(-1, 3), vM[k], ('her_ivy', 'her_root', 'her_ivy_dry')); _attr(me, 'luv', vL[u]); _attr(me, 'rest', vP[u])
        o = bpy.data.objects.new(name, me); col.objects.link(o)
        return o
    by = {c: np.flatnonzero(C == c) for c in np.unique(C)}
    # ---- pieces
    for k, c in enumerate(cells):
        s, e = mv[k], mv[k + 1]; f = F[mf[k]:mf[k + 1]]
        me = _mesh(f'TEAR_{k:03d}', P[s:e] - C0[k], f, M[mf[k]:mf[k + 1]], MATS); _attr(me, 'rest', P[s:e]); _normals(me, N[s:e], None)
        o = bpy.data.objects.new(f'TEAR_{k:03d}', me); col.objects.link(o)
        o.rotation_mode = 'QUATERNION'
        go = np.flatnonzero((np.abs(np.diff(KC[:, k], axis=0)).max(1) > 1e-7) | (np.abs(np.diff(KQ[:, k], axis=0)).max(1) > 1e-7))
        i = np.arange(max(go[0] - 1, 0), min(go[-1] + 3, len(fr))) if len(go) else np.array([0])
        _curves(o, 'location', fr[i], KC[i, k]); _curves(o, 'rotation_quaternion', fr[i], KQ[i, k])
        o.location, o.rotation_quaternion = KC[0, k], KQ[0, k]
        kids = []
        j = by.get(c, ())
        if len(j):
            kids.append(_tufts(f'TEAR_t{k:03d}', O[j] - C0[k], E[j], S[j], I[j], col, moss))
        q = vc == c
        if q.any():
            kids.append(ivy(f'TEAR_v{k:03d}', q, C0[k]))
        for t in kids:
            t.parent = o
        for t in (o, *kids):
            _show(t, [(SWAP, 10 ** 6)], f0, f1)
    # ---- what stays on the wall
    me = _mesh('TEAR_still', Z['sP'], Z['sF'], Z['sM'], MATS); _attr(me, 'rest', Z['sP']); _normals(me, Z['sN'], None)
    st = [bpy.data.objects.new('TEAR_still', me)]; col.objects.link(st[0])
    j = np.flatnonzero(~np.isin(C, cells)); st.append(_tufts('TEAR_still_t', O[j], E[j], S[j], I[j], col, moss))
    q = ~np.isin(vc, cells)
    if q.any():
        st.append(ivy('TEAR_still_v', q, np.zeros(3)))
    # ---- the soil it was torn from, with broken roots
    bX, bY, bZ = Z['bX'], Z['bY'], Z['bZ']; g = bZ > 0; n = bX.shape[1]
    i, j = np.nonzero(g[:-1, :-1] & g[1:, :-1] & g[1:, 1:] & g[:-1, 1:]); a_, b_, c_, d_ = i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1
    f = np.concatenate([np.stack([a_, b_, c_], 1), np.stack([a_, c_, d_], 1)]); u, inv = np.unique(f, return_inverse=True)
    G = np.stack([bX, bY, bZ], -1).reshape(-1, 3)[u]; hP, hF = Z['hP'], Z['hF']; f = inv.reshape(-1, 3)
    H = (hF[None] + (np.arange(len(hP)) * hP.shape[1])[:, None, None]).reshape(-1, 3)
    PP = np.concatenate([G, hP.reshape(-1, 3)]); me = _mesh('TEAR_bed', PP, np.concatenate([f, H + len(G)]), np.r_[np.ones(len(f)), np.full(len(H), 2)], MATS); _attr(me, 'rest', PP)
    st.append(bpy.data.objects.new('TEAR_bed', me)); col.objects.link(st[-1])
    for o in st:
        _show(o, [(SWAP, DONE)], f0, f1)
    # ---- roots
    kinds = bpy.data.collections.new('TEAR_kinds'); kinds.use_fake_user = True; leaf = _kinds(kinds); kinds2 = bpy.data.collections.new('TEAR_leaf'); kinds2.use_fake_user = True; kinds2.objects.link(leaf)
    n = int(Z['nroot']); me = bpy.data.meshes.new('TEAR_roots'); me.vertices.add(n); ed = Z['rE']; me.edges.add(len(ed)); me.edges.foreach_set('vertices', ed.astype('i').ravel()); me.update()
    _attr(me, 'rad', Z['rR'], 'FLOAT'); _attr(me, 'leaf', Z['rL'], 'BOOLEAN'); _attr(me, 'turn', np.column_stack([rng.uniform(.4, 1.3, n) * rng.choice([-1, 1], n), rng.uniform(-3, 3, n), rng.uniform(-.9, .9, n)])); _attr(me, 'lsize', rng.uniform(.045, .095, n), 'FLOAT')
    o = bpy.data.objects.new('TEAR_roots', me); col.objects.link(o); _cache(o, path + '/roots.pc2', a); o.modifiers.new('shape', 'NODES').node_group = _root_nodes(leaf); _show(o, [(SWAP, 10 ** 6)], f0, f1)
    # ---- grit
    n = len(Z['gS']); me = bpy.data.meshes.new('TEAR_grit'); me.vertices.add(n); me.update()
    for k, v, t in (('size', Z['gS'], 'FLOAT'), ('idx', Z['gI'], 'INT'), ('t0', Z['g0'], 'FLOAT'), ('t1', Z['g1'], 'FLOAT'), ('axis', Z['gA'], 'FLOAT_VECTOR'), ('spin', Z['gW'], 'FLOAT'), ('id', np.arange(n), 'INT')):
        _attr(me, k, v, t)
    o = bpy.data.objects.new('TEAR_grit', me); col.objects.link(o); _cache(o, path + '/grit.pc2', a); o.modifiers.new('copies', 'NODES').node_group = _grit_nodes(kinds); _show(o, [(SWAP, 10 ** 6)], f0, f1)
    # ---- the approved things: when they show, and how far the hanging roots have come out of the moss
    pre = K.prefix + '_'
    hang = json.loads(str(Z['hang']))
    for o in list(K.root.children_recursive):
        nm = o.name[len(pre):]
        if nm.startswith('moss_rest'):
            _show(o, [(-10 ** 6, SWAP)], f0, f1)
        elif nm.startswith('moss_catch_tower'):
            _show(o, [(DONE, 10 ** 6)], f0, f1)
        elif nm.startswith('moss_catch'):
            _show(o, [(-10 ** 6, 10 ** 6)], f0, f1)
    for nm, q in hang.items():
        s = np.array(q['s'])[sel]
        if s.min() < .999:
            _curves(K.joints[q['empty']], 'scale', fr, np.stack([np.minimum(1, .55 + .45 * s), np.minimum(1, .55 + .45 * s), s], 1))
    print('TEAR', len(cells), 'pieces,', int(Z['nroot']), 'root points,', n, 'crumbs', flush=True)
    return col
