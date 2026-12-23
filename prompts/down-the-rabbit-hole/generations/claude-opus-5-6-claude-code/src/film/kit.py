"""Loads the builders' asset files and places copies. Runs inside Blender 5.2."""
import bpy, json, os, math, random
import numpy as np
from mathutils import Vector, Matrix, Quaternion, Euler

ROOT = '/root/work/alice'
A = ROOT + '/assets'
FAMS = {'clocks': 'CLK', 'lamps': 'LMP', 'joinery': 'JNR', 'books': 'BK', 'props': 'PRP', 'earth': 'ERT'}
COL = {}      # asset name -> linked collection
META = {}     # asset name -> json entry
BB = {}       # asset name -> (lo, hi) in asset space
MISSING = set()
_inst = {}


def load(skip=()):
    for fam, pre in FAMS.items():
        j = f'{A}/{fam}.json'; b = f'{A}/{fam}.blend'
        if os.path.exists(j):
            try:
                d = json.load(open(j))
                items = d if isinstance(d, list) else next(v for v in d.values() if isinstance(v, list))
                for it in items:
                    if 'name' in it: META[it['name']] = it
            except Exception as e:
                print('JSON trouble', fam, e)
        if fam in skip or not os.path.exists(b): continue
        with bpy.data.libraries.load(b, link=True) as (src, dst):
            dst.collections = [c for c in src.collections if c.startswith(pre + '_')]
        for c in dst.collections:
            if c and len(c.all_objects): COL[c.name] = c
    print('KIT', len(COL), 'assets linked')


def _placeholder(name):
    m = META.get(name, {}); w, d, h = (m.get(k) or 0.2 for k in 'wdh')
    me = bpy.data.meshes.new('PH_' + name); hang = name.startswith(('BK_map', 'BK_frame', 'CLK_english', 'CLK_lantern', 'CLK_regul', 'CLK_tavern', 'LMP_hang'))
    x, y0, y1, z0, z1 = w / 2, -d, 0, (-h if hang else 0), (0 if hang else h)
    if not name.startswith(('JNR', 'BK_map', 'BK_frame', 'CLK')): y0, y1 = -d / 2, d / 2
    v = [(-x, y0, z0), (x, y0, z0), (x, y1, z0), (-x, y1, z0), (-x, y0, z1), (x, y0, z1), (x, y1, z1), (-x, y1, z1)]
    me.from_pydata(v, [], [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    mt = bpy.data.materials.get('PH') or bpy.data.materials.new('PH')
    me.materials.append(mt); o = bpy.data.objects.new('PH_' + name, me)
    c = bpy.data.collections.new('PH_' + name); c.objects.link(o); MISSING.add(name); return c


def col(name):
    if name not in COL: COL[name] = _placeholder(name)
    return COL[name]


def has(name): return name in COL and name not in MISSING


def bbox(name):
    if name not in BB:
        lo = Vector((1e9,) * 3); hi = -lo; c = col(name)
        for o in c.all_objects:
            if o.type != 'MESH': continue
            mw = local_matrix(o)
            for p in o.bound_box:
                q = mw @ Vector(p)
                for i in range(3): lo[i] = min(lo[i], q[i]); hi[i] = max(hi[i], q[i])
        BB[name] = (lo, hi)
    return BB[name]


def local_matrix(o):
    m = o.matrix_basis.copy()
    while o.parent:
        m = o.matrix_parent_inverse @ m; o = o.parent; m = o.matrix_basis @ m
    return m


def place(name, mw, target):
    """static copy: an empty that instances the asset collection"""
    e = bpy.data.objects.new('I_' + name, None); e.instance_type = 'COLLECTION'; e.instance_collection = col(name)
    e.empty_display_size = 0.05; e.matrix_world = mw; target.objects.link(e); return e


def local_copy(name, target, tag='', keep=None):
    """real objects sharing the asset's mesh data, so parts can move. returns (root empty, {part: object})"""
    c = col(name); root = bpy.data.objects.new(f'{name}{tag}_ROOT', None); root.empty_display_size = 0.05; root.rotation_mode = 'QUATERNION'; target.objects.link(root)
    mp = {}
    for o in c.all_objects:
        if keep and not keep(o): continue
        n = bpy.data.objects.new(o.name + tag, o.data); mp[o] = n; target.objects.link(n)
        for k in o.keys():
            if k not in ('_RNA_UI', 'cycles'):
                try: n[k] = o[k]
                except Exception: pass
        n.visible_shadow = o.visible_shadow; n.visible_diffuse = o.visible_diffuse; n.visible_glossy = o.visible_glossy; n.visible_transmission = o.visible_transmission; n.visible_camera = o.visible_camera
    for o, n in mp.items():
        n.rotation_mode = o.rotation_mode
        if o.parent in mp: n.parent = mp[o.parent]; n.matrix_parent_inverse = o.matrix_parent_inverse.copy()
        else: n.parent = root
        n.matrix_basis = o.matrix_basis.copy()
    return root, {(o.name.split('__')[1] if '__' in o.name else 'body'): n for o, n in mp.items()}


# ---------------------------------------------------------------- animation (Blender 5 layered actions)
def fcurves(idb):
    ad = idb.animation_data or idb.animation_data_create(); act = ad.action
    if not act:
        act = bpy.data.actions.new(idb.name + '_act'); ad.action = act
        ad.action_slot = act.slots.new(id_type=idb.id_type, name=idb.name)
        act.layers.new('L').strips.new(type='KEYFRAME')
    return act.layers[0].strips[0].channelbag(ad.action_slot, ensure=True).fcurves


def key(idb, path, frames, values, index=None, interp=1):
    """write a whole curve at once. interp 0 constant, 1 linear"""
    fc = fcurves(idb).new(path, index=index) if index is not None else fcurves(idb).new(path)
    n = len(frames); fc.keyframe_points.add(n); co = np.empty(2 * n, np.float32); co[0::2] = frames; co[1::2] = values
    fc.keyframe_points.foreach_set('co', co); fc.keyframe_points.foreach_set('interpolation', np.full(n, interp, np.int32)); fc.update(); return fc


def key_pose(o, frames, locs, quats):
    o.rotation_mode = 'QUATERNION'; locs = np.asarray(locs); q = np.asarray(quats).copy()
    for i in range(1, len(q)):
        if np.dot(q[i], q[i - 1]) < 0: q[i] = -q[i]
    for i in range(3): key(o, 'location', frames, locs[:, i], i)
    for i in range(4): key(o, 'rotation_quaternion', frames, q[:, i], i)


def key_hide(o, spans, n):
    """visible only inside the given frame spans"""
    pts = [(0, 1)]
    for a, b in spans: pts += [(max(0, a), 0), (b, 1)]
    d = {}
    for f, v in pts: d[f] = v
    if any(a <= 0 for a, b in spans): d[0] = 0
    fr = sorted(d); key(o, 'hide_render', fr, [d[f] for f in fr], interp=0)


# ---------------------------------------------------------------- textured materials for the director's own geometry
def tex_mat(name, folder, uv='UV', scale=1.0, rough=None, bump=1.0, tint=(1, 1, 1), sat=1.0, rand=0.0, files=None, dark=None):
    """principled material from a CC0 set in tex/<folder>. uv in metres"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; L = nt.links; b = nt.nodes['Principled BSDF']
    d = f'{ROOT}/tex/{folder}'; fs = sorted(os.listdir(d)) if os.path.isdir(d) else []
    def find(*ks):
        for k in ks:
            for f in fs:
                if k in f.lower() and f.lower().endswith(('.jpg', '.png')): return f'{d}/{f}'
    um = nt.nodes.new('ShaderNodeUVMap'); um.uv_map = uv; mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale,) * 3; L.new(um.outputs[0], mp.inputs[0])
    def img(p, data):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(p, check_existing=True); t.image.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; L.new(mp.outputs[0], t.inputs[0]); return t
    c = find('diff', '_color', 'albedo', 'col_')
    if c:
        t = img(c, False); h = nt.nodes.new('ShaderNodeHueSaturation'); h.inputs['Saturation'].default_value = sat; L.new(t.outputs[0], h.inputs['Color'])
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1; mx.inputs[7].default_value = (*tint, 1); L.new(h.outputs[0], mx.inputs[6]); last = mx.outputs[2]
        if dark:   # vertex attribute that darkens (soot, damp, distance from light)
            at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = dark; m2 = nt.nodes.new('ShaderNodeMix'); m2.data_type = 'RGBA'; m2.blend_type = 'MULTIPLY'; m2.inputs['Factor'].default_value = 1; L.new(last, m2.inputs[6]); L.new(at.outputs['Color'], m2.inputs[7]); last = m2.outputs[2]
        L.new(last, b.inputs['Base Color'])
    else: b.inputs['Base Color'].default_value = (*[0.2 * x for x in tint], 1)
    r = find('rough')
    if r:
        t = img(r, True)
        if rough:
            mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = rough[0]; mr.inputs['To Max'].default_value = rough[1]; L.new(t.outputs[0], mr.inputs[0]); L.new(mr.outputs[0], b.inputs['Roughness'])
        else: L.new(t.outputs[0], b.inputs['Roughness'])
    else: b.inputs['Roughness'].default_value = 0.7
    n = find('nor_gl', 'normalgl', 'normal')
    if n:
        t = img(n, True); nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = bump; nm.uv_map = uv; L.new(t.outputs[0], nm.inputs['Color']); L.new(nm.outputs[0], b.inputs['Normal'])
    return m


def mesh_np(name, V, F, mats=(), uv=None, col=None, smooth=True, midx=None):
    """quads or tris from numpy arrays"""
    me = bpy.data.meshes.new(name); V = np.asarray(V, np.float32); F = np.asarray(F, np.int32); k = F.shape[1]
    me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.ravel()); me.polygons.add(len(F))
    me.polygons.foreach_set('loop_start', np.arange(0, F.size, k, dtype=np.int32)); me.polygons.foreach_set('use_smooth', np.full(len(F), smooth))
    for m in mats: me.materials.append(m)
    if midx is not None: me.polygons.foreach_set('material_index', np.asarray(midx, np.int32))
    if uv is not None: l = me.uv_layers.new(name='UV'); l.data.foreach_set('uv', np.asarray(uv, np.float32)[F.ravel()].ravel() if len(uv) == len(V) else np.asarray(uv, np.float32).ravel())
    if col is not None: a = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.c_[np.repeat(np.asarray(col)[:, None], 3, 1), np.ones(len(V))].astype(np.float32).ravel())
    me.update(); me.validate(); return me
