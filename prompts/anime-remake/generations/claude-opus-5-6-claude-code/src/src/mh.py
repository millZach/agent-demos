"""mh.py - bodies and skeletons for both fighters, from the CC0 MakeHuman base mesh and shape targets.

build(name, shape={target path: weight}, height=1.75) -> (body, rig)
  body: 13,380 points, always in the same order, so any target file can become a shape key later (faces()).
  rig : 'game_engine' skeleton, 53 bones: Root pelvis spine_01..03 neck_01 head, clavicle/upperarm/lowerarm/hand,
        thigh/calf/foot/ball, index/middle/ring/pinky/thumb_01..03, each with _l or _r (left is the character's left, +X).
Metres, Z up, facing -Y, feet on z=0.
Target names are paths below targets/ without the ending, e.g. 'nose/nose-scale-depth-decr'.
"""
import bpy, gzip, json, os
import numpy as np
from mathutils import Vector, Matrix

ROOT = os.environ.get('MH', '/root/work/anime/assets/mpfb2/src/mpfb/data')
NBODY = 13380
_base = {}


def _obj():
    if _base:
        return _base
    v, faces, groups, g = [], [], {}, None
    for line in open(os.path.join(ROOT, '3dobjs', 'base.obj')):
        p = line.split()
        if not p:
            continue
        if p[0] == 'v':
            v.append([float(x) for x in p[1:4]])
        elif p[0] == 'g':
            g = p[1]
            groups.setdefault(g, set())
        elif p[0] == 'f':
            idx = [int(x.split('/')[0]) - 1 for x in p[1:]]
            groups[g].update(idx)
            if g == 'body':
                faces.append(idx)
    _base.update(v=np.array(v, dtype=np.float64), faces=faces, groups={k: np.array(sorted(s)) for k, s in groups.items()})
    return _base


def target(path):
    """(indices, offsets) of one shape target, in file units (decimetres, Y up)"""
    f = os.path.join(ROOT, 'targets', path)
    f = f if f.endswith('.gz') else f + '.target.gz'
    if not os.path.exists(f):
        raise FileNotFoundError(f)
    i, d = [], []
    for line in gzip.open(f, 'rt'):
        p = line.split()
        if len(p) == 4 and not line.startswith('#'):
            i.append(int(p[0]))
            d.append([float(x) for x in p[1:]])
    return np.array(i, dtype=int), np.array(d, dtype=np.float64)


def _z_up(a):
    return np.stack([a[:, 0], -a[:, 2], a[:, 1]], 1)


def points(shape, height):
    """all points (helpers too) after the targets, in metres with the feet on the ground; also the scale used"""
    b = _obj()
    v = b['v'].copy()
    for k, w in shape.items():
        if w:
            i, d = target(k)
            v[i] += d * w
    v = _z_up(v) * .1
    body = v[:NBODY]
    s = height / (body[:, 2].max() - body[:, 2].min())
    off = np.array([0, 0, -body[:, 2].min()])
    return (v + off) * s, s


def build(name, shape, height=1.75, collection=None):
    b = _obj()
    P, s = points(shape, height)
    me = bpy.data.meshes.new(name)
    me.from_pydata(P[:NBODY].tolist(), [], b['faces'])
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    body = bpy.data.objects.new(name, me)
    col = collection or bpy.context.collection
    col.objects.link(body)
    body['mh_scale'] = s
    rig = skeleton(name + '_rig', P, col)
    weights(body, rig)
    return body, rig


def skeleton(name, P, col):
    R = json.load(open(os.path.join(ROOT, 'rigs/standard/rig.game_engine.json')))
    G = _obj()['groups']

    def where(e):
        st = e['strategy']
        if st == 'CUBE':
            return P[G[e['cube_name']]].mean(0)
        if st == 'VERTEX':
            return P[e['vertex_index']]
        if st == 'MEAN':
            return P[e['vertex_indices']].mean(0)
        return np.array(e['default_position'])
    arm = bpy.data.armatures.new(name)
    rig = bpy.data.objects.new(name, arm)
    col.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='EDIT')
    for k, e in R.items():
        eb = arm.edit_bones.new(k)
        eb.head, eb.tail = Vector(where(e['head'])), Vector(where(e['tail']))
        eb.roll = e['roll']
    for k, e in R.items():
        if e['parent']:
            arm.edit_bones[k].parent = arm.edit_bones[e['parent']]
    bpy.ops.object.mode_set(mode='OBJECT')
    for pb in rig.pose.bones:
        pb.rotation_mode = 'QUATERNION'
    return rig


def weights(ob, rig, index=None):
    """skin weights by point number. index: for a mesh cut out of the body, the body point each of its points came from"""
    W = json.load(open(os.path.join(ROOT, 'rigs/standard/weights.game_engine.json')))['weights']
    back = None
    if index is not None:
        back = {}
        for k, i in enumerate(index):
            back.setdefault(int(i), []).append(k)
    for bone, lst in W.items():
        vg = ob.vertex_groups.get(bone) or ob.vertex_groups.new(name=bone)
        for i, w in lst:
            if i >= NBODY or w <= 0:
                continue
            for k in ([i] if back is None else back.get(i, [])):
                vg.add([k], w, 'REPLACE')
    if rig and not any(m.type == 'ARMATURE' for m in ob.modifiers):
        m = ob.modifiers.new('rig', 'ARMATURE')
        m.object = rig
        ob.parent = rig


def shapekey(ob, name, mix, scale=None):
    """one shape key made of several targets: mix = {path: weight}"""
    s = scale or ob['mh_scale']
    if not ob.data.shape_keys:
        ob.shape_key_add(name='Basis', from_mix=False)
    k = ob.shape_key_add(name=name, from_mix=False)
    co = np.empty(len(ob.data.vertices) * 3)
    k.data.foreach_get('co', co)
    co = co.reshape(-1, 3)
    for p, w in mix.items():
        i, d = target(p)
        m = i < len(co)
        co[i[m]] += _z_up(d[m]) * .1 * s * w
    k.data.foreach_set('co', co.ravel())
    k.slider_min, k.slider_max = -1.0, 1.5
    return k


def faces(ob, race='caucasian'):
    """the working set of expressions for a face; combine them freely"""
    U = f'expression/units/{race}/'
    S = {
        'blink_l': {U + 'eye-left-closure': 1}, 'blink_r': {U + 'eye-right-closure': 1},
        'wide': {U + 'eye-left-opened-up': 1, U + 'eye-right-opened-up': 1},
        'squint': {U + 'eye-left-slit': 1, U + 'eye-right-slit': 1},
        'brow_down': {U + 'eyebrows-left-down': 1, U + 'eyebrows-right-down': 1},
        'brow_up': {U + 'eyebrows-left-up': 1, U + 'eyebrows-right-up': 1},
        'brow_inner': {U + 'eyebrows-left-inner-up': 1, U + 'eyebrows-right-inner-up': 1},
        'jaw': {U + 'mouth-open': 1}, 'smile': {U + 'mouth-corner-puller': 1},
        'snarl': {U + 'mouth-upward-retraction': 1, U + 'nose-left-elevation': .6, U + 'nose-right-elevation': .6},
        'grit': {U + 'mouth-retraction': 1, U + 'mouth-part-later': .8},
        'press': {U + 'mouth-compression': 1},
    }
    for n, m in S.items():
        shapekey(ob, n, m)


HERO = {   # a lean, strong 19-year-old
    'macrodetails/caucasian-male-young': .5, 'macrodetails/african-male-young': .25, 'macrodetails/asian-male-young': .25,
    'macrodetails/universal-male-young-maxmuscle-averageweight': .62,
    'macrodetails/universal-male-young-averagemuscle-minweight': .38,
}
MASTER = {  # a very old, very large man
    'macrodetails/caucasian-male-old': .55, 'macrodetails/african-male-old': .45,
    'macrodetails/universal-male-old-maxmuscle-averageweight': .8,
    'macrodetails/universal-male-young-maxmuscle-maxweight': .2,
}
