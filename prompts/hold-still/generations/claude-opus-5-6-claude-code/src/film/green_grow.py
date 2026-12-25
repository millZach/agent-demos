"""Hold Still, green: the great tree's own crown for any year, picture by picture (used by green.crown)."""
import bpy, os, sys, numpy as np, film
import green_bpy as B, green_mesh as G
from green_mesh import quat, rot_to
from green_hero import Hero
OLD = 760.                                   # from this year on (the camera is at the foot of the tree) the old crown stands
E3 = np.zeros((0, 3)); E4 = np.zeros((0, 4)); E1 = np.zeros(0)
_h = None
DENSE = 'dense=1' in sys.argv          # that crown once more fuller around the stem and in the domes (green_dense.py), and the dead spike darker
LOW2 = 'low2=1' in sys.argv          # the crown of today with more foliage low on its right side (green_low.py), its own file. Off: the present crown. SLIM=1 does not touch it: it is read in full
TIP2 = 'tip2=1' in sys.argv          # roll.py ... tip2=1: from 16.6 m of height on (5.84 s) the foliage of still 2 (green_tip2.py), branches and stem as before. Off: everything as it was


def _hide(o, v):
    if o is not None: o.hide_render = o.hide_viewport = bool(v)


def grown(year, stem=True, detail=1, near=9.):
    global _h
    import green_seedling as Y
    if TIP2 and film.height(film.age(year)) > 15.8: return grown2(year, stem, detail, near)
    _h = _h or Hero(); a = film.age(year); C = bpy.data.collections.get('green_crown') or B.coll('green_crown'); U = TP(detail); leaf = B.leaf_mat('sequoia'); st = _h.state(a, near=near); q = st.get('spray'); moved = a < 9 or Y.BEND.any(); lean = lambda s: Y.shift(s, a) if moved else s; thin = a < 2.6        # until then the stem is living tissue, not bark
    B.soupobj('green_c_wood', C, lean(G.join(st['wood'])) if not thin else None, bpy.data.materials.get('green_wood') or B.wood_mat(), True); bm = bpy.data.materials.get('green_bark_young') or B.bark_mat('young', 'japanese_cedar_bark', (.95, .72, .60), 1.05, .95, shoot=True)
    if stem and not thin: s, uv = _h.stem(a); o = B.soupobj('green_c_stem', C, lean(s), bm, True, uv); _hide(o, False)
    else: _hide(bpy.data.objects.get('green_c_stem'), True)
    y = [_h.needles(a)] if .02 < a < 11 else []; y += [Y.stem(a)] if thin and stem and a > .02 else []; y += [lean(Y.tender(G.join(st['wood']), a))] if thin and a > .55 and len(st['wood'][0]['v']) else []; y = [k for k in y if k is not None]; o = B.soupobj('green_c_needles', C, G.join(y) if y else None, Y.mat(), True); _hide(o, not y); B.soupobj('green_c_leader', C, lean(_h.leader(a)), leaf)
    if q is not None and a < 3: q['scl'] = q['scl'] * float(Y.sm(1.35, 2.7, a))
    if q is not None and moved: q['pos'] = q['pos'] + Y.sway(q['pos'][:, 2], a)
    if moved:
        for k in ('bough', 'cone'):
            if st.get(k) and len(st[k]['pos']) and Y.BEND.any(): st[k]['pos'] = st[k]['pos'] + Y.BEND * np.maximum(st[k]['pos'][:, 2:], 0) ** 1.6
    if q is None: q = dict(pos=E3, dir=E3, spin=E1, scl=E1, idx=E1, tint=E1, brown=E1)
    B.points('green_c_sprays', C, U[0], q['pos'], quat(rot_to(q['dir'], q['spin'])) if len(q['pos']) else E4, q['scl'], q['idx'], q['tint'], q['brown'])
    for k, n, u in (('bough', 'green_c_boughs', U[1]), ('cone', 'green_c_cones', U[2])):
        q = st.get(k) or dict(pos=E3, R=E3, scl=E1, idx=E1, tint=E1, brown=E1); B.points(n, C, u, q['pos'], quat(q['R']) if len(q['pos']) else E4, q['scl'], q['idx'], q.get('tint'), q.get('brown'))
    return st


def grown2(year, stem=True, detail=1, near=9.):
    """grown() with the foliage of still 2. The same objects for wood, stem and leader; all old instancers are emptied once and stand hidden"""
    import green_tip2 as N2
    a = film.age(year); C = bpy.data.collections.get('green_crown') or B.coll('green_crown'); import topfall as TF; zc = TF.cut(year); (N2._f is None and zc < 1e8) and N2.film_state(a, near); N2._f is not None and setattr(N2._f, 'cut', (-1e9, zc)); hero, st = N2.film_state(a, near); N2._f.cut = (-1e9, 1e9); TF.ON and TF.put(film.real(film.now_t()), year); zc < 1e8 and swing(st, TF); old = TP(detail) if any(st.get(k) is not None and len(st[k]['pos']) for k in ('spray', 'bough')) or 'green_d_sprays' in bpy.data.objects else None
    for n in ('green_c_needles', 'green_c_sprays', 'green_c_boughs', 'green_c_cones'): _hide(bpy.data.objects.get(n), True)
    w = N2.wood_mat2(); o = B.soupobj('green_c_wood', C, G.join(st['wood']), w, True); l = N2.leaf_mat2(); q = B.soupobj('green_c_leader', C, hero.leader(a) if zc > 1e8 else None, l); _hide(q, zc < 1e8); q['olive'] = float(N2.olive(st['H']))
    for x, m in ((o, w), (q, l)):
        if x.data.materials[0] != m: x.data.materials[0] = m
    if stem:
        s, uv = hero.stem(a); m = N2.stem_mat2(); o = B.soupobj('green_c_stem', C, s, m, True, uv); o['grown'] = float(N2.smooth(6.2, 8.8, N2.when(a))); _hide(o, False)
        if o.data.materials[0] != m: o.data.materials[0] = m
    else: _hide(bpy.data.objects.get('green_c_stem'), True)
    N2.film_put(st, C, 'green_d_', old); return st


def swing(st, TF):
    """branches under the break give way as the piece passes"""
    T = film.real(film.now_t())
    for k in ('spray', 'bough', 'plume', 'limb', 'cone'):
        q = st.get(k)
        if q is not None and len(q['pos']):
            m = TF.give_way(np.asarray(q['pos'], float), T)
            if m is not None: q['pos'] = q['pos'] + m
    for w in st['wood']:
        m = TF.give_way(np.asarray(w['v'], float), T)
        if m is not None: w['v'] = np.asarray(w['v'], float) + m


def TP(detail):
    import green_tip; return green_tip.parts(detail)


def dark_spike():
    """the broken top is weathered brown grey wood as in the photograph of 2013, not white"""
    m = bpy.data.materials.get('green_silver_crown')
    if m is None: print('no material of the spike'); return
    t = m.node_tree; p = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'); i = p.inputs['Base Color']; c = i.links[0].from_socket; co = t.nodes.new('ShaderNodeTexCoord'); se = t.nodes.new('ShaderNodeSeparateXYZ'); mr = t.nodes.new('ShaderNodeMapRange'); x = t.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; t.links.new(co.outputs['Object'], se.inputs[0]); t.links.new(se.outputs[2], mr.inputs[0]); mr.inputs[1].default_value = 76.; mr.inputs[2].default_value = 79.5; t.links.new(mr.outputs[0], x.inputs[0]); t.links.new(c, x.inputs[6]); x.inputs[7].default_value = (.50, .40, .33, 1); t.links.new(x.outputs[2], i)


def today(share):
    """links the old crown once: collections green_crown_today and green_limb2006"""
    if 'green_crown_today' not in bpy.data.collections:
        with (bpy.data.libraries.load(share + ('/green_crown_today_dense.blend' if DENSE else '/green_crown_today_low.blend'), link=False) if LOW2 or DENSE else bpy.data.libraries.load(share + '/green_crown_today.blend', link=False)) as (a, b): b.collections = [c for c in ('green_crown_today', 'green_limb2006') if c in a.collections]
        for c in b.collections: bpy.context.scene.collection.children.link(c); c.hide_render = c.hide_viewport = False
        if DENSE: dark_spike()
    return bpy.data.collections['green_crown_today'], bpy.data.collections.get('green_limb2006')


import green_limb as GL
from green_limb import limb


def crown(year, t=None, stem=True, detail=1, share='/root/work/holdstill/share'):
    young = bpy.data.collections.get('green_crown'); C, L = bpy.data.collections.get('green_crown_today'), bpy.data.collections.get('green_limb2006')
    if year < OLD:
        import green_seedling as Y; Y.push(t); st = grown(year, stem, detail); young = bpy.data.collections['green_crown']; young.hide_render = young.hide_viewport = False
        for c in (C, L):
            if c: c.hide_render = c.hide_viewport = True
        return st
    if young: young.hide_render = young.hide_viewport = True
    q = bpy.data.collections.get('green_top')
    if q: q.hide_render = q.hide_viewport = True
    C, L = today(share); C.hide_render = C.hide_viewport = False
    if L:
        m = limb(year, t); L.hide_render = L.hide_viewport = m is None
        if m:
            from mathutils import Matrix
            M = np.eye(4); M[:3, :3], M[:3, 3] = m; k = GL.rot(t); u = np.array([0, 0, 1.]); S = np.eye(4); S[:3, :3] = (1 - .97 * k) * np.eye(3) + .97 * k * np.outer(u, u); S[:3, 3] = GL.ELBOW - S[:3, :3] @ GL.ELBOW; D = np.eye(4); D[2, 3] = -.9 * k
            for o in L.objects:
                q = o.data.shape_keys if o.type == 'MESH' else None
                if q: q.key_blocks['rot'].value = k; o.matrix_world = Matrix(M.tolist())
                else:                                                                                   # pressed flat and turned at once is a slanted matrix: an object cannot hold it as place, turn and size, its parent matrix can
                    e = bpy.data.objects.get('limb_press')
                    if e is None: e = bpy.data.objects.new('limb_press', None); bpy.context.scene.collection.objects.link(e)
                    if o.parent != e: o.parent = e
                    o.matrix_basis = Matrix(); o.matrix_parent_inverse = Matrix((GL.squash(t) @ D @ M @ S).tolist())                                   # needles and thin wood shrink onto the long part
    return None
