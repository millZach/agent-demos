"""fx.py - everything that is not body, cloth or world: drawn water, smoke, the light in him, trails, rings, stars, wings.

Two machines do all of it:
  SPRAY   points that fly on their own (start, speed, life, size are attributes, the scene clock moves them) and are melted into one
          liquid skin; also used for smoke and for the flames of the aura
  PICK    a mesh that holds its shape for every picture; a node throws away what does not belong to the current one
build(f0, f1) puts everything that is seen between two pictures into the scene. Nothing here needs a simulation to be kept."""
import bpy, math, sys, os
import numpy as np
sys.path.insert(0, '/root/work/anime/src')
import look, fight, faces
from look import NT, lin
SH = '/root/work/anime/share/'
FPS = 24.0
rng = np.random.default_rng(11)
nz = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
ease = lambda u: (lambda x: x * x * (3 - 2 * x))(np.clip(u, 0, 1))
UP = np.array([0, 0, 1.])


# ------------------------------------------------------------ where the figures are
class Body:
    def __init__(s, kind):
        z = np.load(SH + f'body_{kind}.npz')
        s.n = list(z['names'])
        s.P, s.W = z['P'].astype(float), z['W'].astype(float)

    def at(s, bone, t, local=None):
        """world place of a bone (and of a point given at rest from its head) at any moment, smooth between pictures"""
        f = np.clip(np.asarray(t, float) * FPS, 0, len(s.P) - 1.001)
        i = f.astype(int)
        u = (f - i)[..., None]
        k = s.n.index(bone)
        g = lambda j: s.P[np.clip(i + j, 0, len(s.P) - 1), k] + (0 if local is None else np.einsum('...ij,j->...i', s.W[np.clip(i + j, 0, len(s.P) - 1), k], np.asarray(local, float)))
        a, b, c, d = g(-1), g(0), g(1), g(2)
        far = (np.linalg.norm(c - b, axis=-1, keepdims=True) > 2.5)          # a true cut lies between: do not fly through it
        r = b + .5 * u * (c - a + u * (2 * a - 5 * b + 4 * c - d + u * (3 * (b - c) + d - a)))
        return np.where(far, np.where(u < .5, b, c), r)

    def rot(s, bone, t):
        f = int(np.clip(round(float(t) * FPS), 0, len(s.P) - 1))
        return s.W[f, s.n.index(bone)]

    def speed(s, bone, t, local=None):
        return (s.at(bone, np.asarray(t) + .012, local) - s.at(bone, np.asarray(t) - .012, local)) / .024


HERO = MAST = None
SHOTS = None


def ready():
    global HERO, MAST, SHOTS
    if HERO is None:
        HERO, MAST, SHOTS = Body('hero'), Body('master'), fight.shots()


def cam(t):
    """place, aim, roll and lens of the film camera"""
    ready()
    c = next((c for n, a, b, c in SHOTS if a - 1e-6 <= t < b - 1e-6), SHOTS[-1][3])
    p, a, l, r = c.at(t)
    return np.array(p, float), np.array(a, float), float(r), float(l)


# ------------------------------------------------------------ node helpers
class GT(NT):
    def attr(s, name, kind='FLOAT'):
        n = s.n('GeometryNodeInputNamedAttribute', data_type=kind)
        n.inputs[0].default_value = name
        return n.outputs[0]


def gn(name, ins=()):
    g = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    for n, k, d in ins:
        s = g.interface.new_socket(n, in_out='INPUT', socket_type='NodeSocket' + k)
        if d is not None:
            s.default_value = d
    g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    t = GT(g)
    return g, t, t.n('NodeGroupInput'), t.n('NodeGroupOutput')


def flight(t, sec, back=None):
    """position, age and life of a flying point; `back` = seconds behind the head (for tails)"""
    age = t.m('SUBTRACT', sec, t.attr('t0'))
    a = age if back is None else t.m('MAXIMUM', t.m('SUBTRACT', age, back), 0.0)
    k = t.m('MAXIMUM', t.attr('drag'), .02)
    te = t.m('DIVIDE', t.m('SUBTRACT', 1.0, t.m('EXPONENT', t.m('MULTIPLY', t.m('MULTIPLY', a, k), -1.0))), k)
    fall = t.n('ShaderNodeCombineXYZ')
    t.l(t.m('MULTIPLY', t.m('MULTIPLY', t.m('MULTIPLY', a, a), .5), t.attr('g')), fall.inputs[2])
    P = t.v('ADD', t.n('GeometryNodeInputPosition').outputs[0], t.v('ADD', t.v('SCALE', t.attr('v0', 'FLOAT_VECTOR'), s=te), fall.outputs[0]))
    return P, age, t.m('DIVIDE', age, t.attr('life')), a


def spray_group():
    g = bpy.data.node_groups.get('SPRAY')
    if g:
        return g
    g, t, gi, go = gn('SPRAY', (('Voxel', 'Float', .03), ('Melt', 'Int', 2), ('Tail', 'Int', 5), ('Step', 'Float', .018), ('Rough', 'Float', 0.0), ('RoughSize', 'Float', 3.0), ('Material', 'Material', None)))
    sec = t.n('GeometryNodeInputSceneTime').outputs['Seconds']
    mp = t.n('GeometryNodeMeshToPoints')
    t.l(gi.outputs[0], mp.inputs[0])
    # first throw away everything that is not in the air now
    age = t.m('SUBTRACT', sec, t.attr('t0'))
    dead = t.m('MAXIMUM', t.m('LESS_THAN', age, 0.0), t.m('GREATER_THAN', age, t.attr('life')))
    d1 = t.n('GeometryNodeDeleteGeometry', domain='POINT')
    t.l(mp.outputs[0], d1.inputs[0])
    t.l(dead, d1.inputs[1])
    du = t.n('GeometryNodeDuplicateElements', domain='POINT')
    t.l(d1.outputs[0], du.inputs[0])
    t.l(gi.outputs['Tail'], du.inputs['Amount'])
    st = t.n('GeometryNodeStoreNamedAttribute', data_type='FLOAT', domain='POINT')
    st.inputs['Name'].default_value = 'j'
    t.l(du.outputs[0], st.inputs[0])
    t.l(du.outputs[1], st.inputs['Value'])
    j = t.attr('j')
    P, age, u, a = flight(t, sec, t.m('MULTIPLY', j, gi.outputs['Step']))
    sp = t.n('GeometryNodeSetPosition')
    t.l(st.outputs[0], sp.inputs[0])
    # the size must be known before the points move
    grow = t.attr('grow')
    tail = t.m('SUBTRACT', 1.0, t.m('MULTIPLY', t.m('DIVIDE', j, gi.outputs['Tail']), .92))
    young = t.m('ADD', .42, t.m('MULTIPLY', t.step(u, .14, .14), .58))
    tongue = t.m('MULTIPLY', t.m('MULTIPLY', t.m('MULTIPLY', t.step(u, .015, .015), young), t.m('POWER', t.m('SUBTRACT', 1.0, u, clamp=True), .65)), tail)
    puff = t.m('MULTIPLY', t.m('ADD', .35, t.m('MULTIPLY', t.m('SQRT', t.m('MAXIMUM', u, 0.0)), .65)), t.m('SUBTRACT', 1.0, t.step(u, .78, .22)))
    rad = t.m('MULTIPLY', t.attr('r0'), t.m('ADD', t.m('MULTIPLY', tongue, t.m('SUBTRACT', 1.0, grow)), t.m('MULTIPLY', puff, grow)))
    s2 = t.n('GeometryNodeStoreNamedAttribute', data_type='FLOAT', domain='POINT')
    s2.inputs['Name'].default_value = 'rr'
    t.l(sp.outputs[0], s2.inputs[0])
    # store radius first, then move
    g.links.new(st.outputs[0], s2.inputs[0])
    t.l(rad, s2.inputs['Value'])
    g.links.new(s2.outputs[0], sp.inputs[0])
    t.l(P, sp.inputs['Position'])
    z = t.n('ShaderNodeSeparateXYZ')
    t.l(t.n('GeometryNodeInputPosition').outputs[0], z.inputs[0])
    d2 = t.n('GeometryNodeDeleteGeometry', domain='POINT')
    t.l(sp.outputs[0], d2.inputs[0])
    small = t.m('LESS_THAN', t.attr('rr'), t.m('MULTIPLY', gi.outputs['Voxel'], 1.05))
    under = t.m('LESS_THAN', z.outputs[2], t.m('MULTIPLY', t.attr('rr'), -.8))
    t.l(t.m('MAXIMUM', small, under), d2.inputs[1])
    sd = t.n('GeometryNodePointsToSDFGrid')
    t.l(d2.outputs[0], sd.inputs[0])
    t.l(t.attr('rr'), sd.inputs['Radius'])
    t.l(gi.outputs['Voxel'], sd.inputs['Voxel Size'])
    fi = t.n('GeometryNodeSDFGridFillet')
    t.l(sd.outputs[0], fi.inputs[0])
    t.l(gi.outputs['Melt'], fi.inputs[1])
    la = t.n('GeometryNodeSDFGridLaplacian')
    t.l(fi.outputs[0], la.inputs[0])
    la.inputs[1].default_value = 1
    me = t.n('GeometryNodeGridToMesh')
    t.l(la.outputs[0], me.inputs[0])
    me.inputs['Threshold'].default_value = 0.0
    me.inputs['Adaptivity'].default_value = .0
    # smoke is lumpy
    no = t.n('ShaderNodeTexNoise', noise_dimensions='4D')
    t.l(t.v('ADD', t.n('GeometryNodeInputPosition').outputs[0], (3.1, 1.7, .4)), no.inputs['Vector'])
    t.l(t.m('MULTIPLY', sec, .7), no.inputs['W'])
    t.l(gi.outputs['RoughSize'], no.inputs['Scale'])
    no.inputs['Detail'].default_value = 1.5
    off = t.v('SCALE', t.n('GeometryNodeInputNormal').outputs[0], s=t.m('MULTIPLY', t.m('SUBTRACT', no.outputs[0], .45), gi.outputs['Rough']))
    s3 = t.n('GeometryNodeSetPosition')
    t.l(me.outputs[0], s3.inputs[0])
    t.l(off, s3.inputs['Offset'])
    sm = t.n('GeometryNodeSetShadeSmooth')
    t.l(s3.outputs[0], sm.inputs[0])
    ma = t.n('GeometryNodeSetMaterial')
    t.l(sm.outputs[0], ma.inputs[0])
    t.l(gi.outputs['Material'], ma.inputs['Material'])
    t.l(ma.outputs[0], go.inputs[0])
    return g


def drops_group():
    """single drops, stretched along their way"""
    g = bpy.data.node_groups.get('DROPS')
    if g:
        return g
    g, t, gi, go = gn('DROPS', (('Stretch', 'Float', .05), ('Wobble', 'Float', 0.0), ('Material', 'Material', None)))
    sec = t.n('GeometryNodeInputSceneTime').outputs['Seconds']
    mp = t.n('GeometryNodeMeshToPoints')
    t.l(gi.outputs[0], mp.inputs[0])
    P, age, u, a = flight(t, sec)
    dead = t.m('MAXIMUM', t.m('LESS_THAN', age, 0.0), t.m('GREATER_THAN', u, 1.0))
    d1 = t.n('GeometryNodeDeleteGeometry', domain='POINT')
    t.l(mp.outputs[0], d1.inputs[0])
    t.l(dead, d1.inputs[1])
    # speed now
    f = t.n('ShaderNodeCombineXYZ')
    t.l(t.m('MULTIPLY', a, t.attr('g')), f.inputs[2])
    V = t.v('ADD', t.v('SCALE', t.attr('v0', 'FLOAT_VECTOR'), s=t.m('EXPONENT', t.m('MULTIPLY', t.m('MULTIPLY', a, t.attr('drag')), -1.0))), f.outputs[0])
    sz = t.m('MULTIPLY', t.attr('r0'), t.m('MULTIPLY', t.step(u, .04, .04), t.m('POWER', t.m('SUBTRACT', 1.0, u, clamp=True), .4)))
    s1 = t.n('GeometryNodeStoreNamedAttribute', data_type='FLOAT_VECTOR', domain='POINT')
    s1.inputs['Name'].default_value = 'vv'
    t.l(d1.outputs[0], s1.inputs[0])
    t.l(V, s1.inputs['Value'])
    s2 = t.n('GeometryNodeStoreNamedAttribute', data_type='FLOAT', domain='POINT')
    s2.inputs['Name'].default_value = 'rr'
    t.l(s1.outputs[0], s2.inputs[0])
    t.l(sz, s2.inputs['Value'])
    sp = t.n('GeometryNodeSetPosition')
    t.l(s2.outputs[0], sp.inputs[0])
    t.l(P, sp.inputs['Position'])
    z = t.n('ShaderNodeSeparateXYZ')
    t.l(t.n('GeometryNodeInputPosition').outputs[0], z.inputs[0])
    d2 = t.n('GeometryNodeDeleteGeometry', domain='POINT')
    t.l(sp.outputs[0], d2.inputs[0])
    t.l(t.m('LESS_THAN', z.outputs[2], 0.0), d2.inputs[1])
    ic = t.n('GeometryNodeMeshIcoSphere')
    ic.inputs['Radius'].default_value = 1.0
    ic.inputs['Subdivisions'].default_value = 2
    ss = t.n('GeometryNodeSetShadeSmooth')
    t.l(ic.outputs[0], ss.inputs[0])
    ma = t.n('GeometryNodeSetMaterial')
    t.l(ss.outputs[0], ma.inputs[0])
    t.l(gi.outputs['Material'], ma.inputs['Material'])
    ip = t.n('GeometryNodeInstanceOnPoints')
    t.l(d2.outputs[0], ip.inputs[0])
    t.l(ma.outputs[0], ip.inputs['Instance'])
    al = t.n('FunctionNodeAlignRotationToVector', axis='Z')
    vv = t.attr('vv', 'FLOAT_VECTOR')
    t.l(vv, al.inputs['Vector'])
    t.l(al.outputs[0], ip.inputs['Rotation'])
    sc = t.n('ShaderNodeCombineXYZ')
    rr = t.attr('rr')
    # a slow drop is soft: it gets broad and tall in turn
    wob = t.m('MULTIPLY', t.m('SINE', t.m('ADD', t.m('MULTIPLY', sec, 15.0), t.m('MULTIPLY', t.attr('t0'), 91.0))), gi.outputs['Wobble'])
    t.l(t.m('MULTIPLY', rr, t.m('ADD', 1.0, wob)), sc.inputs[0])
    t.l(t.m('MULTIPLY', rr, t.m('SUBTRACT', 1.0, t.m('MULTIPLY', wob, .4))), sc.inputs[1])
    t.l(t.m('MULTIPLY', rr, t.m('SUBTRACT', t.m('ADD', 1.0, t.m('MULTIPLY', t.v('LENGTH', vv), gi.outputs['Stretch'])), wob)), sc.inputs[2])
    t.l(sc.outputs[0], ip.inputs['Scale'])
    t.l(ip.outputs[0], go.inputs[0])
    return g


def pick_group():
    g = bpy.data.node_groups.get('PICK')
    if g:
        return g
    g, t, gi, go = gn('PICK')
    fr = t.n('GeometryNodeInputSceneTime').outputs['Frame']
    d = t.n('GeometryNodeDeleteGeometry', domain='POINT')
    t.l(gi.outputs[0], d.inputs[0])
    t.l(t.m('GREATER_THAN', t.m('ABSOLUTE', t.m('SUBTRACT', fr, t.attr('fr'))), .5), d.inputs[1])
    t.l(d.outputs[0], go.inputs[0])
    return g


COL = None


def put(name, me):
    global COL
    if COL is None or COL.name not in bpy.data.collections:
        COL = bpy.data.collections.new('FX')
        bpy.context.scene.collection.children.link(COL)
    o = bpy.data.objects.new(name, me)
    COL.objects.link(o)
    return o


def cloud(name, rec):
    """points with their flight as attributes"""
    P = np.array(rec['p'], 'f4').reshape(-1, 3)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(P))
    me.vertices.foreach_set('co', P.ravel())
    a = me.attributes.new('v0', 'FLOAT_VECTOR', 'POINT')
    a.data.foreach_set('vector', np.array(rec['v'], 'f4').reshape(-1))
    for k in ('t0', 'life', 'r0', 'drag', 'g', 'grow'):
        a = me.attributes.new(k, 'FLOAT', 'POINT')
        a.data.foreach_set('value', np.broadcast_to(np.array(rec[k], 'f4'), (len(P),)).copy())
    return put(name, me)


def spray(name, rec, mat, vox=.03, melt=2, tail=5, step=.018, rough=0, rsize=3., line=1.3, ink=None):
    if not len(rec['p']):
        return None
    o = cloud(name, rec)
    md = o.modifiers.new('spray', 'NODES')
    md.node_group = spray_group()
    for k, v in (('Voxel', float(vox)), ('Melt', int(melt)), ('Tail', int(tail)), ('Step', float(step)), ('Rough', float(rough)), ('RoughSize', float(rsize)), ('Material', mat)):
        look._set(md, k, v)
    if line:
        look.outline(o, width=line, blur=1, face=0, cap=.012, material=ink)
    return o


def drops(name, rec, mat, stretch=.05, wobble=0.):
    if not len(rec['p']):
        return None
    o = cloud(name, rec)
    md = o.modifiers.new('drops', 'NODES')
    md.node_group = drops_group()
    look._set(md, 'Stretch', float(stretch))
    look._set(md, 'Wobble', float(wobble))
    look._set(md, 'Material', mat)
    return o


def rec(p, v, t0, life, r0, drag=.4, g=-9.81, grow=0.):
    n = len(p)
    f = lambda x: np.broadcast_to(np.asarray(x, float), (n,)).copy()
    return dict(p=np.asarray(p, float), v=np.asarray(v, float), t0=f(t0), life=f(life), r0=f(r0), drag=f(drag), g=f(g), grow=f(grow))


def join(rs):
    rs = [r for r in rs if r is not None and len(r['p'])]
    if not rs:
        return dict(p=np.zeros((0, 3)), v=np.zeros((0, 3)), **{k: np.zeros(0) for k in ('t0', 'life', 'r0', 'drag', 'g', 'grow')})
    return {k: np.concatenate([r[k] for r in rs]) for k in rs[0]}


def seen(r, f0, f1):
    """only what is in the air during this piece"""
    a, b = f0 / FPS, f1 / FPS
    k = (r['t0'] <= b) & (r['t0'] + r['life'] >= a - .1)
    return {n: v[k] for n, v in r.items()}


class Pick:
    """a mesh with its own shape for every picture"""
    def __init__(s):
        s.v, s.f, s.fr, s.uv, s.k, s.h, s.th, s.w, s.n = [], [], [], [], [], [], [], [], 0

    def add(s, frame, V, F, uv, k=0., h=1., vel=None, thin=0.):
        V = np.asarray(V, 'f4')
        s.w.append(np.broadcast_to(np.asarray(np.nan if vel is None else vel, 'f4'), V.shape))
        s.v.append(V)
        s.f.append(np.asarray(F, int) + s.n)
        s.fr.append(np.full(len(V), frame, 'f4'))
        s.uv.append(np.asarray(uv, 'f4'))
        s.k.append(np.broadcast_to(np.asarray(k, 'f4'), (len(V),)))
        s.h.append(np.broadcast_to(np.asarray(h, 'f4'), (len(V),)))
        s.th.append(np.full(len(V), thin, 'f4'))
        s.n += len(V)

    def strip(s, frame, L, R, ulong, k=0., vel=None):
        """ribbon between two edges; uv = (along 0..1, across -1..1)"""
        n = len(L)
        V = np.concatenate([L, R])
        i = np.arange(n - 1)
        s.add(frame, V, np.stack([i, i + 1, i + 1 + n, i + n], 1), np.concatenate([np.stack([ulong, -np.ones(n)], 1), np.stack([ulong, np.ones(n)], 1)]), k, vel=vel)

    def speeds(s, V, fr):
        """as given; where nothing is given the way to the next picture, but only if these really are the same points there; else at rest"""
        w = np.concatenate(s.w).astype('f4').copy()
        I = {int(f): np.flatnonzero(fr == f) for f in np.unique(fr)}
        for f, i in I.items():
            j = I.get(f + 1, i[:0])
            if len(j) == len(i):
                d = (V[j] - V[i]).astype('f4')
                if (np.linalg.norm(d, axis=1) > 1.2).mean() < .004:
                    w[i] = np.where(np.isnan(w[i]), d * FPS, w[i])
        return np.nan_to_num(w, nan=0.)

    def build(s, name, mat, moves=False):
        """moves: the points stay the same ones from picture to picture (wings, birds). Everything else is drawn anew for every picture: when two in a row happen to
        have equally many points, the pass of movement takes other points for the same ones and smears them over the picture in blocks. So these carry their
        speed with them (metres a second, `vel`), which Cycles believes instead"""
        if not s.n:
            return None
        V, F = np.concatenate(s.v), [q for a in s.f for q in a.tolist()]        # triangles and quads may be mixed
        me = bpy.data.meshes.new(name)
        me.from_pydata(V, [], F)
        for n, d in (('fr', np.concatenate(s.fr)), ('k', np.concatenate(s.k)), ('h', np.concatenate(s.h)), ('thin', np.concatenate(s.th))):
            a = me.attributes.new(n, 'FLOAT', 'POINT')
            a.data.foreach_set('value', d.astype('f4'))
        a = me.attributes.new('st', 'FLOAT_VECTOR', 'POINT')
        uv = np.concatenate(s.uv)
        a.data.foreach_set('vector', (uv if uv.shape[1] == 3 else np.c_[uv, np.zeros(len(uv))]).astype('f4').ravel())
        if not moves:
            a = me.attributes.new('velocity', 'FLOAT_VECTOR', 'POINT')
            a.data.foreach_set('vector', s.speeds(V, np.concatenate(s.fr)).ravel())
        me.materials.append(mat)
        o = put(name, me)
        md = o.modifiers.new('pick', 'NODES')
        md.node_group = pick_group()
        return o


# ------------------------------------------------------------ materials
def mat(name):
    m = bpy.data.materials.get(name)
    if m:
        return m, None
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    return m, NT(m.node_tree)


def glow(t, col, alpha, strength=1.0):
    e = t.n('ShaderNodeEmission')
    t.put(e.inputs[0], col)
    t.put(e.inputs[1], strength)
    tr = t.n('ShaderNodeBsdfTransparent')
    mx = t.n('ShaderNodeMixShader')
    t.put(mx.inputs[0], alpha)
    t.l(tr.outputs[0], mx.inputs[1])
    t.l(e.outputs[0], mx.inputs[2])
    o = t.n('ShaderNodeOutputMaterial')
    t.l(mx.outputs[0], o.inputs[0])


def st(t):
    a = t.n('ShaderNodeAttribute', attribute_name='st')
    s = t.n('ShaderNodeSeparateXYZ')
    t.l(a.outputs['Vector'], s.inputs[0])
    k = t.n('ShaderNodeAttribute', attribute_name='k')
    return s.outputs[0], s.outputs[1], k.outputs['Fac']


def clock(m):
    """film seconds inside a material"""
    t = NT(m.node_tree)
    v = t.n('ShaderNodeValue')
    v.name = v.label = 'time'
    d = v.outputs[0].driver_add('default_value').driver
    d.type = 'SCRIPTED'
    d.expression = f'frame / {FPS}'
    return v.outputs[0]


def m_water():
    m = bpy.data.materials.get('FX_water')
    if m:
        return m
    m = look.toon('FX_water', '#fffaf0', '#a9d3dc', '#5f9db8', edge=.02, soft=.03, deep_edge=-.62, rim=1.0, rim_w=.34, cast=False, bounce=.22, normal='tn')
    return m


def m_glass():
    """a clear drop: one sees through it, the rim is lit, a small light sits at the top left"""
    m, t = mat('FX_glass')
    if t is None:
        return m
    g = t.n('ShaderNodeNewGeometry')
    rim = t.step(t.m('SUBTRACT', 1.0, t.m('ABSOLUTE', t.v('DOT_PRODUCT', g.outputs['Normal'], g.outputs['Incoming']))), .56, .10)
    spot_ = t.step(t.v('DOT_PRODUCT', g.outputs['Normal'], tuple(nz(np.array([-.45, -.62, .64])))), .86, .04)
    lit = t.m('MAXIMUM', rim, spot_)
    al = t.m('MULTIPLY', t.m('ADD', .12, t.m('MULTIPLY', lit, .80)), t.m('SUBTRACT', 1.0, g.outputs['Backfacing']))
    glow(t, t.mix(lit, lin('#7fe6d6'), lin('#f6fff6')), al, 1.1)
    return m


def m_ink():
    m = bpy.data.materials.get('FX_ink')
    return m or look.ink('FX_ink', '#2b5a7c')


def m_smoke(name='FX_smoke', lit='#fff3df', shade='#d5b3c6', deep='#9c86b8'):
    return bpy.data.materials.get(name) or look.toon(name, lit, shade, deep, edge=-.05, soft=.05, deep_edge=-.6, rim=.9, rim_w=.3, cast=False, bounce=.3, normal='tn')


def m_aura():
    m, t = mat('FX_aura')
    if t is None:
        return m
    g = t.n('ShaderNodeNewGeometry')
    f = t.v('DOT_PRODUCT', g.outputs['Normal'], g.outputs['Incoming'])
    e = t.m('SUBTRACT', 1.0, t.m('ABSOLUTE', f))
    edge = t.step(e, .52, .05)
    core = t.step(e, .26, .05)
    col = t.mix(edge, t.mix(core, lin('#3fd8c0'), lin('#8ff5dd')), lin('#f4fff6'))
    al = t.m('ADD', t.m('MULTIPLY', edge, .62), t.m('ADD', t.m('MULTIPLY', core, .16), .10))
    al = t.m('MULTIPLY', al, t.m('SUBTRACT', 1.0, g.outputs['Backfacing']))
    glow(t, col, al, 1.25)
    return m


def m_trail():
    m, t = mat('FX_trail')
    if t is None:
        return m
    u, v, k = st(t)
    n = t.n('ShaderNodeTexNoise', noise_dimensions='2D')
    c = t.n('ShaderNodeCombineXYZ')
    t.l(t.m('MULTIPLY', u, 1.3), c.inputs[0])
    t.l(t.m('ADD', t.m('MULTIPLY', v, 3.6), t.m('MULTIPLY', k, 7.3)), c.inputs[1])
    t.l(c.outputs[0], n.inputs['Vector'])
    n.inputs['Scale'].default_value = 1.6
    n.inputs['Detail'].default_value = 1.0
    # the mesh has the shape of the crescent; the brush only frays towards the thin end
    fray = t.m('MULTIPLY', t.m('MAXIMUM', t.m('SUBTRACT', n.outputs[0], .42), 0.0), t.m('MULTIPLY', t.m('SUBTRACT', 1.0, u), 3.4))
    w = t.m('SUBTRACT', t.m('SUBTRACT', 1.0, t.m('ABSOLUTE', v)), fray)
    inside = t.step(w, .03, .02)
    hot = t.step(w, .46, .03)
    col = t.mix(hot, t.mix(t.step(u, .45, .1), lin('#35c9b8'), lin('#8dffe6')), lin('#fbfff4'))
    glow(t, col, t.m('MULTIPLY', inside, t.m('ADD', .55, t.m('MULTIPLY', hot, .4))), 1.2)
    return m


def m_flat(name, col, strength=1.2, alpha=1.0):
    m, t = mat(name)
    if t is None:
        return m
    glow(t, lin(col), alpha, strength)
    return m


def m_star():
    m, t = mat('FX_star')
    if t is None:
        return m
    u, v, k = st(t)
    col = t.mix(t.step(u, .62, .03), lin('#ffffff'), t.mix(k, lin('#ffd470'), lin('#8dffe6')))
    glow(t, col, 1.0, 1.35)
    return m


def m_ring():
    """a brushed ring that runs outward and tears; st = (angle 0..1, radius 0..1), k = start second, attributes dur, seed, tint"""
    m, t = mat('FX_ring')
    if t is None:
        return m
    a, r, k = st(t)
    A = lambda n: t.n('ShaderNodeAttribute', attribute_name=n).outputs['Fac']
    T = clock(m)
    x = t.m('DIVIDE', t.m('SUBTRACT', T, k), A('dur'))
    on = t.m('MULTIPLY', t.m('GREATER_THAN', x, .0), t.m('LESS_THAN', x, 1.0))
    q = t.m('SUBTRACT', 1.0, x, clamp=True)
    F = t.m('SUBTRACT', 1.0, t.m('POWER', q, 3.0))
    c = t.n('ShaderNodeCombineXYZ')
    ang = t.m('MULTIPLY', a, 2 * math.pi)
    t.l(t.m('MULTIPLY', t.m('COSINE', ang), 2.2), c.inputs[0])
    t.l(t.m('MULTIPLY', t.m('SINE', ang), 2.2), c.inputs[1])
    t.l(A('seed'), c.inputs[2])
    n1 = t.n('ShaderNodeTexNoise')
    t.l(c.outputs[0], n1.inputs['Vector'])
    n1.inputs['Scale'].default_value = 1.1
    n1.inputs['Detail'].default_value = 2
    n2 = t.n('ShaderNodeTexNoise')
    t.l(c.outputs[0], n2.inputs['Vector'])
    n2.inputs['Scale'].default_value = 3.2
    n2.inputs['Detail'].default_value = 1
    n = t.m('ADD', t.m('MULTIPLY', n1.outputs[0], .80), t.m('MULTIPLY', n2.outputs[0], .20))
    w = t.m('MULTIPLY', t.m('ADD', t.m('MULTIPLY', t.m('POWER', q, 1.5), .42), .006), t.m('MAXIMUM', t.m('MULTIPLY', t.m('SUBTRACT', n, t.m('ADD', .40, t.m('MULTIPLY', x, .12))), 3.4), 0.0))
    w = t.m('MINIMUM', t.m('MAXIMUM', w, .05), t.m('MULTIPLY', F, .34))
    on = t.m('MULTIPLY', on, t.m('SUBTRACT', 1.0, t.step(x, .36, .14)))          # it dissolves evenly while it is still broad
    inn = t.m('SUBTRACT', F, w)
    al = t.m('MULTIPLY', t.step(r, inn, .012), t.m('SUBTRACT', 1.0, t.step(r, F, .008)))
    hot = t.step(r, t.m('SUBTRACT', F, t.m('MULTIPLY', w, .45)), .01)
    ti = A('tint')
    col = t.mix(hot, t.mix(ti, lin('#ffc45c'), lin('#62ead2')), lin('#fffdf0'))
    glow(t, col, t.m('MULTIPLY', t.m('MULTIPLY', al, on), t.m('ADD', .38, t.m('MULTIPLY', hot, .44))), 1.25)
    return m


def m_feather():
    """st = (along 0..1, across -1..1); k = row and place: whole part row (0 long, 1 middle, 2 small), fraction = shade"""
    m, t = mat('FX_feather')
    if t is None:
        return m
    u, v, k = st(t)
    row = t.m('FLOOR', t.m('ADD', k, .001))
    fr = t.m('FRACT', t.m('ADD', k, .001))
    av = t.m('ABSOLUTE', v)
    base = t.mix(t.step(u, .50, .34), lin('#f6f4d6'), lin('#9df0de'))
    base = t.mix(t.m('MULTIPLY', t.step(u, .90, .08), .8), base, lin('#46cfc0'))
    base = t.mix(t.m('MULTIPLY', t.step(row, .5, .1), .55), base, lin('#ffe9b0'))
    base = t.mix(t.m('MULTIPLY', t.step(fr, .5, .02), .20), base, lin('#7fdccf'))
    # one half of the vane lies in shade, quill and slits are drawn
    base = t.mix(t.m('MULTIPLY', t.step(v, .04, .03), .30), base, lin('#6fd2c8'))
    quill = t.m('MULTIPLY', t.m('SUBTRACT', 1.0, t.step(av, .06, .03)), t.m('SUBTRACT', 1.0, t.step(u, .86, .05)))
    base = t.mix(quill, base, lin('#ffffff'))
    n = t.n('ShaderNodeTexNoise', noise_dimensions='2D')
    c = t.n('ShaderNodeCombineXYZ')
    t.l(t.m('ADD', t.m('MULTIPLY', t.m('ADD', u, t.m('MULTIPLY', av, -.16)), 9.0), t.m('MULTIPLY', fr, 31.0)), c.inputs[0])
    t.l(t.m('MULTIPLY', t.m('SIGN', v), 4.0), c.inputs[1])
    t.l(c.outputs[0], n.inputs['Vector'])
    n.inputs['Scale'].default_value = 1.0
    slit = t.m('MULTIPLY', t.step(n.outputs[0], .665, .012), t.step(av, .38, .1))
    edge = t.step(av, .86, .03)
    line = t.m('MAXIMUM', edge, t.m('MULTIPLY', slit, .8))
    col = t.mix(t.m('MULTIPLY', line, .75), base, lin('#1f9fa0'))
    f = t.n('ShaderNodeAttribute', attribute_name='fade').outputs['Fac']
    glow(t, col, .95, 1.03)
    return m


# ------------------------------------------------------------ water: who throws it up, when and where
THIN, MANY = .62, 1.7
CURT = None            # while a big splash is being described, its sheets are collected here


def fingers(n, m, seed, closed=True, lo=.36):
    """the rim of a sheet of water: round fingers of different height with webs between them, 0..1 along n strands"""
    r = np.random.default_rng(seed)
    x = np.arange(n) / n
    c = (np.arange(m) + r.uniform(-.4, .4, m)) / m
    w = r.uniform(.42, .95, m) / m
    h = lo + (1 - lo) * r.uniform(.12, 1, m) ** 1.2
    d = np.abs(x[:, None] - c)
    if closed:
        d = np.minimum(d, 1 - d)
    f = h * np.clip(1 - (d / w) ** 2.0, 0, 1) ** .7
    b = lo * (.8 + .2 * np.sin(2 * np.pi * (3 * x + r.random())))
    k = 16.
    big = np.log(np.exp(k * f).sum(1) - m + np.exp(k * b)) / k
    m2 = int(m * 2.7)
    c2 = (np.arange(m2) + r.uniform(-.45, .45, m2)) / m2
    e = np.abs(x[:, None] - c2)
    if closed:
        e = np.minimum(e, 1 - e)
    sm = (r.uniform(-.1, 1, m2) * np.clip(1 - (e / (r.uniform(.28, .6, m2) / m2)) ** 2, 0, 1) ** .8).max(1)
    return big * (.80 + .34 * sm)


def lowered(x, y, t0, d):
    """what is thrown towards a camera that stands near stays low, so the figure is not hidden"""
    e = cam(t0 + .30)[0]
    w = np.array([e[0] - x, e[1] - y, 0.])
    D = np.linalg.norm(w)
    return 1 - .66 * np.clip(d @ (w / max(D, 1e-6)) * 1.25, 0, 1) * np.clip((11 - D) / 5, 0, 1)


def sheet_ring(x, y, t0, n, up, out, rad, life, dirv, arc):
    closed = arc is None
    L = 1 if n < 60 else 2 if n < 200 else 3
    for l in range(L):
        N = int((190 if closed else 80) * (1 if n > 60 else .6))
        sd = int(t0 * 1000) % 9973 + 31 * l + n
        r = np.random.default_rng(sd)
        a = np.arange(N) / N * 2 * np.pi if closed else math.atan2(dirv[1], dirv[0]) + np.radians(np.linspace(-arc, arc, N) * 1.25)
        d = np.c_[np.cos(a), np.sin(a), np.zeros(N)]
        m = max(5, int((13 if closed else 6) + r.integers(0, 5) + 3 * l))
        q = fingers(N, m, sd, closed)
        if not closed:
            q = q * np.sin(np.pi * np.linspace(.04, .96, N)) ** .6
        U, O = up * (1., .74, .52)[l] * lowered(x, y, t0, d), out * (.55, .85, 1.12)[l]
        v = d * (O * (.55 + .45 * q))[:, None] + UP * (U * q)[:, None]
        if dirv is not None and closed:
            v[:, :2] += np.asarray(dirv, float)[:2] * (.35 + .45 * q)[:, None]
        R = rad * (.8 + .35 * l) * (1 + .12 * np.sin(3 * a + sd))
        CURT.append(dict(p=np.array([x, y, 0.]) + d * R[:, None], v=v, d=d, T=np.full(N, t0 + .015 * l), Te=np.full(N, .10 + .035 * (up * (1., .74, .52)[l]) ** .9), h=float(np.clip((up * (1., .74, .52)[l]) ** 2 / 19.6 / .9, 1, 9)) ** .85, life=np.full(N, .46 * life[0] + .46 * life[1]) * (.9 + .2 * q), psi=np.arange(N) / N * max(6., 2.2 * (rad + .25 * out)), wrap=closed, ring=True, sd=sd))
    return int(n * .34)


def sheet_path(pos, t0, t1, rate, side, up, back, off, life, fade):
    N = int(np.clip((t1 - t0) * 130, 24, 190))
    t = np.linspace(t0, t1, N)
    p = pos(t)
    w = (pos(t + .01) - pos(t - .01)) / .02
    w[:, 2] = 0
    far = np.linalg.norm(np.diff(p[:, :2], axis=0), axis=1)
    way = np.r_[0, np.cumsum(far)]
    d = nz(w)
    k = np.ones(N) if fade is None else fade(t)
    for sgn in (-1, 1):
        s = np.c_[-d[:, 1], d[:, 0], np.zeros(N)] * sgn
        sd = int(t0 * 1000) % 9973 + 7 * sgn + int(rate)
        m = int(np.clip(way[-1] / max(.45, .22 * up), 4, 26))
        q = fingers(N, m, sd, False, lo=.42) * k
        v = s * (side * (.45 + .55 * q))[:, None] + UP * (up * q)[:, None] + w * back
        CURT.append(dict(p=p * [1, 1, 0] + s * off, v=v, d=s, T=t.copy(), Te=np.full(N, .10 + .035 * up ** .9), h=float(np.clip(up ** 2 / 19.6 / .9, 1, 9)) ** .85, life=(.45 * life[0] + .5 * life[1]) * (.5 + .5 * k), psi=way * 1.1, wrap=False, ring=False, sd=sd))
    return rate * .34


def m_sheet():
    """a sheet of water as drawn: flat white with pale shade that runs with the flow, a thin line round rim and holes; it tears open as it gets old.
    st = (0 foot .. 1 rim, metres along, 1 behind), k = age 0..1"""
    m, t = mat('FX_sheet')
    if t is None:
        return m
    a = t.n('ShaderNodeAttribute', attribute_name='st')
    sp = t.n('ShaderNodeSeparateXYZ')
    t.l(a.outputs['Vector'], sp.inputs[0])
    q, y, far = sp.outputs
    k = t.n('ShaderNodeAttribute', attribute_name='k').outputs['Fac']
    tall = t.n('ShaderNodeAttribute', attribute_name='h').outputs['Fac']

    def noise(fy, fq, off, det=1.0):
        c = t.n('ShaderNodeCombineXYZ')
        t.l(t.m('ADD', t.m('MULTIPLY', y, fy), off), c.inputs[0])
        t.l(t.m('MULTIPLY', t.m('MULTIPLY', q, tall), fq), c.inputs[1])
        n = t.n('ShaderNodeTexNoise', noise_dimensions='2D')
        t.l(c.outputs[0], n.inputs['Vector'])
        n.inputs['Scale'].default_value = 1.0
        n.inputs['Detail'].default_value = det
        return t.m('SUBTRACT', n.outputs[0], .5)
    n1, n2, n3 = noise(7.4, 1.2, 3.7, .6), noise(2.1, 1.1, 11.3), noise(4.2, 2.9, 23.1, 1.6)
    x = t.m('ADD', t.m('ADD', t.m('MULTIPLY', n1, 2.6), t.m('MULTIPLY', n2, 1.7)), t.m('MULTIPLY', t.m('SUBTRACT', q, .62), .72))
    lit, deep = t.step(x, .02, .03), t.step(x, -.44, .03)
    white = t.mix(far, lin('#fffcf4'), lin('#dcecf2'))
    blue = t.mix(far, lin('#bfe0ea'), lin('#a3cbe0'))
    low = t.mix(far, lin('#8fc0d8'), lin('#7fabcf'))
    col = t.mix(lit, t.mix(deep, low, blue), white)
    # it tears: small holes near the rim first, then everywhere
    thr = t.m('ADD', t.m('ADD', -.36, t.m('MULTIPLY', t.m('POWER', t.m('MAXIMUM', k, 0.0), 1.1), .92)), t.m('MULTIPLY', t.m('POWER', q, 2.0), .13))
    h = t.m('SUBTRACT', t.m('ADD', n3, t.m('MULTIPLY', n1, .5)), thr)
    solid = t.step(h, .0, .006)
    flow = t.m('MULTIPLY', t.m('SUBTRACT', 1.0, t.step(t.m('ABSOLUTE', t.m('ADD', n1, t.m('MULTIPLY', n2, .35))), .009, .004)), .55)
    line = t.m('MAXIMUM', flow, t.m('MAXIMUM', t.m('SUBTRACT', 1.0, t.step(h, .022, .006)), t.step(q, .972, .006)))
    col = t.mix(t.m('MULTIPLY', line, .62), col, lin('#5f9cc0'))
    al = t.m('MULTIPLY', solid, t.m('ADD', .80, t.m('MULTIPLY', t.m('MAXIMUM', lit, line), .18)))
    al = t.m('MULTIPLY', al, t.m('SUBTRACT', 1.0, t.step(k, .97, .03)))
    thin = t.n('ShaderNodeAttribute', attribute_name='thin').outputs['Fac']           # thrown up by a braking foot: a film of water, clear at the foot, white only towards the rim
    al = t.m('MULTIPLY', al, t.m('SUBTRACT', 1.0, t.m('MULTIPLY', t.m('MULTIPLY', thin, .68), t.m('SUBTRACT', 1.0, t.m('MAXIMUM', t.step(q, .46, .34), t.m('MULTIPLY', line, .75))))))
    glow(t, col, al, 1.0)
    return m


def sheets(name, C, f0, f1, K=13):
    P = Pick()
    q = np.linspace(0, 1, K)
    for c in C:
        N = len(c['p'])
        i = np.arange(N if c['wrap'] else N - 1)
        j = np.arange(K - 1)
        ii, jj = np.meshgrid(i, j, indexing='ij')
        ii, jj = ii.ravel(), jj.ravel()
        i2 = (ii + 1) % N
        tan = np.cross(UP, c['d'])
        dv = c['v'] * [1, 1, 0]
        upv = c['v'][:, 2]
        psi = c['psi']
        for f in range(max(f0, int(math.ceil(c['T'].min() * FPS))), min(f1, int((c['T'] + c['life']).max() * FPS) + 1) + 1):
            t = f / FPS
            g = t - c['T']
            on = (g > .002) & (g < c['life'])
            if not on.any():
                continue
            a = np.clip(g[:, None] - (1 - q) * c['Te'][:, None], 0, None)
            te = (1 - np.exp(-.45 * a)) / .45
            X = c['p'][:, None] + dv[:, None] * ((.40 + .60 * q) * te)[..., None]
            X[..., 2] = (upv[:, None] * q ** .85) * te - 4.905 * a * a
            reach = np.linalg.norm(X - c['p'][:, None], axis=-1)
            X = X + tan[:, None] * (.10 * reach * np.sin(3.1 * q + 1.9 * psi[:, None] + c['sd'] + 2.5 * g[:, None]) * q)[..., None]
            z = X[..., 2]
            X[..., 2] = np.maximum(z, -.01)
            e = cam(t)[0]
            if c['ring']:
                mid = c['p'].mean(0)
                far = ease((-(c['d'] @ nz((e - mid) * [1, 1, 0])) + .12) / .24)
            else:
                far = ease((-np.einsum('ij,ij->i', c['d'], nz((e - c['p']) * [1, 1, 0])) + .12) / .24)
            ok = (on[ii] & on[i2]) & ((z[ii, jj] > 0) | (z[ii, jj + 1] > 0) | (z[i2, jj] > 0) | (z[i2, jj + 1] > 0))
            if not ok.any():
                continue
            A, B, D, E = ii * K + jj, i2 * K + jj, i2 * K + jj + 1, ii * K + jj + 1
            F = np.stack([A, B, D, E], 1)[ok]
            # keep only what is used
            V = X.reshape(-1, 3)
            uv = np.stack([np.broadcast_to(q, (N, K)), np.broadcast_to(psi[:, None], (N, K)), np.broadcast_to(far[:, None], (N, K))], -1).reshape(-1, 3)
            kk = np.broadcast_to(np.clip(g / c['life'], 0, 1)[:, None] * c.get('calm', 1), (N, K))
            if c['ring'] or c.get('thin'):                      # what has come to lie flat over the lake is no wall any more: it tears open and is gone, else its ends look like planks
                kk = kk + (1 - kk) * (1 - ease((z / np.maximum(reach, .01) - .06) / .16)) * ease((reach - .6) / .6)
            kk = kk.ravel()
            use = np.unique(F)
            back = np.full(len(V), -1)
            back[use] = np.arange(len(use))
            P.add(f, V[use], back[F], uv[use], kk[use], c['h'], thin=c.get('thin', 0.))
    return P.build(name, m_sheet())


def crown(x, y, t0, n, up, out, r=(.03, .07), rad=.08, life=(.35, .8), dirv=None, spread=1., lag=.03, arc=None):
    """a ring of tongues round a point. dirv: main direction (x, y) it is thrown to; arc: half angle in degrees around it"""
    if CURT is not None:
        n = sheet_ring(x, y, t0, n, up, out, rad, life, dirv, arc)
    n = max(3, int(n * MANY))
    r = (r[0] * THIN, r[1] * THIN)
    a = rng.uniform(0, 2 * np.pi, n) if arc is None else math.atan2(dirv[1], dirv[0]) + np.radians(rng.uniform(-arc, arc, n))
    d = np.c_[np.cos(a), np.sin(a), np.zeros(n)]
    q = rng.uniform(.35, 1, n) ** .8
    p = np.array([x, y, .0]) + d * rad * rng.uniform(.6, 1.2, n)[:, None]
    v = d * (out * q * rng.uniform(.6, 1.1, n))[:, None] + UP * (up * q * rng.uniform(.65, 1.1, n) * lowered(x, y, t0, d))[:, None]
    if dirv is not None and arc is None:
        v[:, :2] += np.asarray(dirv, float)[:2] * rng.uniform(.4, 1.1, n)[:, None]
    return rec(p, v * spread, t0 + rng.uniform(0, lag, n), rng.uniform(*life, n), rng.uniform(*r, n), drag=.5)


def path_water(pos, t0, t1, rate, side=2., up=2.5, back=.2, r=(.03, .07), off=.12, both=True, life=(.3, .7), z=.0, fade=None):
    """water thrown to both sides of something that ploughs along pos(t)"""
    if CURT is not None:
        rate = sheet_path(pos, t0, t1, rate, side, up, back, off, life, fade)
    n = int(rate * MANY * (t1 - t0))
    r = (r[0] * THIN, r[1] * THIN)
    if n < 1:
        return None
    t = np.sort(rng.uniform(t0, t1, n))
    p = pos(t)
    w = (pos(t + .01) - pos(t - .01)) / .02
    w[:, 2] = 0
    sp = np.linalg.norm(w, axis=1)
    d = nz(w)
    s = np.c_[-d[:, 1], d[:, 0], np.zeros(n)] * np.where(rng.random(n) < .5, -1, 1)[:, None]
    q = rng.uniform(.3, 1, n)
    k = np.ones(n) if fade is None else fade(t)
    v = s * (side * q * k)[:, None] + UP * (up * q * k * rng.uniform(.6, 1.1, n))[:, None] + w * (back * rng.uniform(.3, 1., n))[:, None]
    p = p * [1, 1, 0] + s * off + [0, 0, z]
    return rec(p, v, t, rng.uniform(*life, n) * (.5 + .5 * k), rng.uniform(*r, n) * (.5 + .5 * k), drag=.5)


def fan(pos, t0, t1, up=4., side=1.7, back=.30, off=.06):
    """water that peels off to both sides behind something that brakes: a row of tongues of very different height, swept along the way he slides, clear at the foot, with drops torn off the tips"""
    N = int(np.clip((t1 - t0) * 300, 48, 260))
    t = np.linspace(t0, t1, N)
    p = pos(t)
    w = (pos(t + .02) - pos(t - .02)) / .04 * [1, 1, 0]
    sp = np.linalg.norm(w, axis=1)
    k = np.clip(sp / 9, 0, 1) ** 1.2 * np.clip(1.6 - p[:, 2] / .18, 0, 1) * ease((t - t0) / .08) * ease((t1 - t) / .06)
    way = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p[:, :2], axis=0), axis=1))]
    d = nz(np.cumsum(w[::-1], axis=0)[::-1])
    e = cam((t0 + t1) / 2)[0]
    out = []
    rng.integers(0, int(np.clip((t1 - t0) * 150, 30, 150)), 22), rng.uniform(.6, 1.1, 22), rng.normal(0, .5, (22, 3)), rng.uniform(.35, .6, 22), rng.uniform(.014, .026, 22)       # (so every splash after this one keeps its shape)
    for sgn in (-1, 1):
        s = np.c_[-d[:, 1], d[:, 0], np.zeros(N)] * sgn
        near = float(np.mean(np.einsum('ij,ij->i', s, nz((e - p) * [1, 1, 0]))) > 0)           # low on our side, so he is seen
        sd = abs(int(t0 * 1000) % 9973 + 7 * sgn)
        q = np.interp(way / (way[-1] + 1e-6), np.linspace(0, 1, 400), fingers(400, int(np.clip(way[-1] / .17, 7, 30)), sd, False, lo=.20)) * k      # the tongues are as wide where he is fast as where he is slow
        u = up * (1 - .62 * near)
        v = s * (side * (.35 + .65 * q))[:, None] + UP * (u * q)[:, None] + w * (np.minimum(back, 2.3 / np.maximum(sp, .1)) * (.25 + q))[:, None]
        CURT.append(dict(p=p * [1, 1, 0] + s * off, v=v, d=s, T=t.copy(), Te=np.full(N, .09 + .03 * u ** .9), h=1.4, life=np.full(N, .60), psi=way * 1.5, wrap=False, ring=False, sd=sd, calm=.80, thin=1.))
        n, r = 90, np.random.default_rng(sd + 5)
        i = r.choice(N, n, p=(q ** 3 + 1e-9) / (q ** 3 + 1e-9).sum())
        out.append(rec(p[i] * [1, 1, 0] + s[i] * off, v[i] * r.uniform(.80, 1.30, n)[:, None] + r.normal(0, .30, (n, 3)), t[i] + r.uniform(0, .05, n), r.uniform(.30, .62, n), r.uniform(.006, .021, n) * (1 - .3 * near), drag=.5))
    return join(out)


BRAKES = [(10.84, 11.24), (16.70, 17.80)]          # here he brakes on the water: `fan` draws it, not the small strokes of from_feet


def small(rc, n, k=(.12, .3), sp=1.15, life=1.25):
    """fine drops that go with a splash"""
    if rc is None or not len(rc['p']):
        return None
    i = rng.integers(0, len(rc['p']), n)
    v = rc['v'][i] * rng.uniform(.7, 1.35, n)[:, None] * sp + rng.normal(0, .35, (n, 3))
    return rec(rc['p'][i], v, rc['t0'][i] + rng.uniform(0, .05, n), rc['life'][i] * rng.uniform(.8, life, n), rc['r0'][i] * rng.uniform(*k, n), drag=.35)


def from_feet():
    """every step on the water, every fast low foot and hand"""
    out = []
    for B, sc in ((HERO, 1.), (MAST, 1.32)):
        F = len(B.P)
        for b, lim in (('ball_l', .07), ('ball_r', .07), ('hand_l', .09), ('hand_r', .09)):
            p = B.P[:, B.n.index(b)]
            low = p[:, 2] < lim * sc
            if B is HERO:
                for a, z in BRAKES:
                    low[int(a * FPS):int(z * FPS) + 1] = False
            vz = np.r_[0, np.diff(p[:, 2])] * FPS
            vh = np.r_[np.zeros((1, 2)), np.diff(p[:, :2], axis=0)] * FPS
            sp = np.linalg.norm(vh, axis=1)
            sp[sp > 60] = 0
            for i in np.where(low[1:] & ~low[:-1])[0] + 1:
                if B is HERO and any(abs(i / FPS - z) < .06 for _, z in BRAKES):
                    continue
                hit = min(1., abs(vz[i]) / 5 + sp[i] / 14)
                if hit > .22:
                    d = vh[i] * .16
                    out.append(crown(p[i, 0], p[i, 1], i / FPS, 7 + 26 * hit, .8 + 2.6 * hit, .5 + 1.5 * hit, r=(.018 + .012 * hit, .03 + .035 * hit), rad=.10 * sc, dirv=d, life=(.25, .35 + .4 * hit)))
            # sliding: water peels off along the way
            i = 0
            while i < F:
                if low[i] and sp[i] > 1.6:
                    j = i
                    while j + 1 < F and low[j + 1] and sp[j + 1] > 1.6:
                        j += 1
                    if j > i:
                        m = float(sp[i:j + 1].mean())
                        if B is MAST and 6 < i / FPS < 7.2:                  # he glides away without effort: a low wake, nothing higher than his knee
                            m = min(m, 4.)
                        out.append(path_water(lambda t, b=b: B.at(b, t), i / FPS, j / FPS, 40 + 10 * m, side=.5 + .16 * m, up=.6 + .24 * m, back=.35, r=(.02, .035 + .004 * m), off=.07 * sc, life=(.2, .3 + .035 * m)))
                    i = j
                i += 1
    return out


def at_feet(B, t):
    a, b = B.at('ball_l', t), B.at('ball_r', t)
    return a if a[2] < b[2] else b


def water_events():
    """the big ones: name, start, end, size of the grid, points"""
    global CURT
    H, M = HERO, MAST

    class Store(dict):
        """every entry takes the sheets that were described with it"""
        def __setitem__(s, n, v):
            global CURT
            super().__setitem__(n, v + (CURT,))
            CURT = []
    E, CURT = Store(), []
    # he shoots off: the lake is thrown up behind him
    p = at_feet(H, 7.27)
    E['launch'] = (.016, [crown(p[0], p[1], 7.25, 70, 3.6, 1.2, r=(.03, .085), rad=.15, dirv=(-4.4, 0), life=(.4, .95)), crown(p[0], p[1], 7.25, 34, 5.0, .5, r=(.03, .06), dirv=(-1.6, 0), life=(.5, 1.05))])
    # fist in palm: the push goes through him and out over the water behind
    m = M.at('pelvis', 9.21) * [1, 1, 0]
    E['caught'] = (.018, [crown(m[0] - .3, m[1], 9.21, 80, 2.2, 5.0, r=(.03, .08), rad=.7, life=(.35, .8)), crown(m[0] + .4, m[1], 9.22, 70, 3.4, 7.5, r=(.035, .095), rad=.4, dirv=(1, 0), arc=26, life=(.45, 1.0))])
    p = at_feet(H, 10.92)
    E['skid'] = (.016, [crown(p[0], p[1], 10.90, 14, 3.9, 2.8, r=(.02, .035), rad=.2, dirv=(-1, .45), arc=62, life=(.5, .8))])
    E['skid'][2][0]['calm'] = .42
    # the palm
    m = H.at('pelvis', 14.92) * [1, 1, 0]
    E['burst'] = (.021, [crown(m[0], m[1], 14.93, 150, 3.6, 8.0, r=(.04, .11), rad=.8, life=(.4, 1.0)), crown(m[0] - .5, m[1], 14.93, 110, 4.4, 11., r=(.04, .12), rad=.5, dirv=(-1, 0), arc=22, life=(.5, 1.15))])
    E['trench'] = (.020, [path_water(lambda t: H.at('pelvis', t), 14.96, 16.10, 190, side=2.4, up=4.2, back=.10, r=(.035, .10), off=.45, life=(.45, 1.05), fade=lambda t: np.clip(1.15 - (t - 14.96) / 1.5, .3, 1))])
    p = H.at('hand_r', 16.15)
    E['skip'] = (.018, [crown(p[0], p[1], 16.12, 110, 4.6, 2.2, r=(.035, .10), rad=.25, dirv=(-4.5, 0), life=(.45, 1.1))])
    p = at_feet(H, 16.76)
    E['land'] = (.017, [crown(p[0], p[1], 16.75, 14, 3.4, 2.6, r=(.02, .035), rad=.2, dirv=(1, .5), arc=60, life=(.4, .7))] + [fan(lambda t, b=b: H.at(b, t), a, z, up=u) for b, a, z, u in (('ball_l', 16.78, 17.36, 3.6), ('ball_r', 16.74, 17.36, 2.3), ('hand_r', 16.80, 17.36, 1.4))])
    # he wakes: a wall of water runs outward, drops hang and rise
    p = H.at('pelvis', 19.7) * [1, 1, 0]
    E['awake'] = (.022, [crown(p[0], p[1], 19.67, 230, 4.8, 6.6, r=(.04, .12), rad=.9, life=(.55, 1.25)), crown(p[0], p[1], 19.72, 90, 7.5, 1.6, r=(.03, .075), rad=1.1, life=(.7, 1.35))])
    # the leap
    p = H.at('pelvis', 22.62) * [1, 1, 0]
    E['leap'] = (.022, [crown(p[0], p[1], 22.58, 150, 6.8, 2.8, r=(.04, .12), rad=.5, life=(.6, 1.35)), crown(p[0], p[1], 22.60, 60, 10.5, .8, r=(.03, .08), rad=.2, life=(.8, 1.6))])
    # low over the water, wings open: two walls
    E['skim'] = (.026, [path_water(lambda t: H.at('pelvis', t), 24.46, 25.50, 520, side=3.4, up=6.4, back=.06, r=(.04, .13), off=.75, life=(.6, 1.35), fade=lambda t: np.clip((t - 24.40) / .35, .35, 1)),
                        path_water(lambda t: H.at('pelvis', t), 24.46, 25.50, 200, side=1.0, up=2.6, back=.25, r=(.03, .08), off=.18, life=(.3, .7))])
    # both palms
    m = clash(25.52) * [1, 1, 0]
    E['clash'] = (.026, [crown(m[0], m[1], 25.51, 260, 5.8, 8.5, r=(.045, .14), rad=1.0, life=(.6, 1.4)), crown(m[0] + .8, m[1], 25.52, 120, 5.2, 11., r=(.04, .12), rad=.6, dirv=(1, 0), arc=28, life=(.6, 1.3))])
    E['pushed'] = (.021, [path_water(lambda t, b=b: M.at(b, t), 25.55, 27.05, 150, side=1.6, up=2.6, back=.45, r=(.035, .09), off=.16, life=(.35, .85), fade=lambda t: np.clip((27.3 - t) / 1.6, .2, 1)) for b in ('ball_l', 'ball_r')])
    # up into the sky: a pillar of water follows
    p = (H.at('pelvis', 27.2) + M.at('pelvis', 27.2)) / 2 * [1, 1, 0]
    E['pillar'] = (.032, [crown(p[0], p[1], 27.18, 240, 15.5, 1.6, r=(.05, .15), rad=.8, life=(1.0, 2.6), lag=.18), crown(p[0], p[1], 27.18, 160, 6.5, 6.5, r=(.045, .13), rad=.9, life=(.6, 1.4))])
    # he is driven into the lake
    p = H.at('pelvis', 29.90) * [1, 1, 0]
    E['crater'] = (.034, [crown(p[0], p[1], 29.86, 330, 10.5, 6.2, r=(.06, .19), rad=1.1, life=(.9, 2.1)), crown(p[0], p[1], 29.90, 150, 15.0, 2.0, r=(.05, .15), rad=.6, life=(1.2, 2.6), lag=.12), crown(p[0], p[1], 29.86, 160, 3.6, 13., r=(.05, .13), rad=1.2, life=(.5, 1.1))])
    # uppercut
    p = H.at('pelvis', 31.58) * [1, 1, 0]
    E['upper'] = (.023, [crown(p[0], p[1], 31.52, 170, 8.6, 2.6, r=(.04, .12), rad=.6, life=(.7, 1.6)), crown(p[0], p[1], 31.58, 90, 13., 1.0, r=(.035, .09), rad=.5, life=(.9, 1.9))])
    # half of the mask comes down: a small round one, seen from very near
    p = cam(35.95)[1]
    E['half'] = (.007, [crown(p[0], p[1], 35.94, 64, 1.9, .75, r=(.011, .034), rad=.10, life=(.28, .62))])
    CURT = None
    return E


def m_tongue():
    """water as drawn: white and full of light, pale blue where it is thick, a soft edge. k: 0 near and bright .. 1 behind and blue"""
    m, t = mat('FX_tongue')
    if t is None:
        return m
    u, v, k = st(t)
    n = t.n('ShaderNodeTexNoise', noise_dimensions='2D')
    c = t.n('ShaderNodeCombineXYZ')
    t.l(t.m('MULTIPLY', u, 1.5), c.inputs[0])
    t.l(t.m('ADD', t.m('MULTIPLY', v, .42), t.m('MULTIPLY', k, 57.0)), c.inputs[1])
    t.l(c.outputs[0], n.inputs['Vector'])
    n.inputs['Scale'].default_value = 1.9
    n.inputs['Detail'].default_value = 1.0
    # shade: in the foot and in long tears that run with the flow
    x = t.m('ADD', t.m('ADD', t.m('MULTIPLY', t.m('SUBTRACT', n.outputs[0], .5), 2.4), t.m('MULTIPLY', t.m('SUBTRACT', u, .42), .85)), t.m('MULTIPLY', v, .22))
    lit = t.step(x, -.10, .035)
    deep = t.step(x, -.62, .04)
    far = t.step(k, .60, .10)
    white = t.mix(far, lin('#fffbf2'), lin('#e6f3f3'))
    blue = t.mix(far, lin('#b9dfe8'), lin('#9accdc'))
    col = t.mix(lit, t.mix(deep, lin('#86bfd4'), blue), white)
    edge = t.step(t.m('ABSOLUTE', v), .80, .07)
    col = t.mix(t.m('MULTIPLY', edge, .55), col, lin('#6fa9c4'))
    al = t.m('ADD', .72, t.m('MULTIPLY', t.m('MAXIMUM', lit, edge), .24))
    glow(t, col, al, 1.0)
    return m


def tongues(name, r, f0, f1, wide=1.0, K=15):
    """every tongue is one brush stroke along its own way through the air: broad where it leaves the water, a neck, a round bead at the tip;
    when it has left the water it closes up into a flying drop. Its edges waver, none is straight"""
    if not len(r['p']):
        return None
    P = Pick()
    n = len(r['p'])
    R = np.random.default_rng(len(name) * 7 + n)
    tl = R.uniform(.07, .24, n) ** 1.0
    tone = R.random(n)
    ph = R.uniform(0, 6.28, (n, 4))
    bow = R.normal(0, .16, n)
    s = np.linspace(0, 1, K) ** 1.15                 # 0 tip .. 1 tail
    base = np.array([[i, i + 1, i + 1 + K, i + K] for i in range(K - 1)])
    bead = .46 * np.sqrt(np.clip(1 - (np.minimum(s, .13) / .065 - 1) ** 2, 0, 1)) * (s < .13)
    stem = (.17 + .95 * s ** 1.7) * ease((s - .03) / .1)
    att = np.maximum(bead, stem)
    tear = np.where(s < .26, np.sqrt(np.clip(1 - (1 - s / .26) ** 2, 0, 1)), np.clip(1 - (s - .26) / .74, 0, 1) ** .9)
    for f in range(f0, f1 + 1):
        t = f / FPS
        a = t - r['t0']
        k = np.where((a > .004) & (a < r['life']))[0]
        if not len(k):
            continue
        a, tk = a[k], tl[k]
        L = np.minimum(tk, a) * (1 - .62 * ease((a / tk - 1.2) / 2.2))          # a drop that has let go draws its tail in
        A = a[:, None] - s * L[:, None]
        dr = np.maximum(r['drag'][k], .02)[:, None]
        X = r['p'][k][:, None] + r['v'][k][:, None] * ((1 - np.exp(-dr * A)) / dr)[..., None] + np.array([0, 0, .5]) * (r['g'][k][:, None] * A * A)[..., None]
        ok = X[:, 0, 2] > -.02
        X, k, a, L, tk = X[ok], k[ok], a[ok], L[ok], tk[ok]
        if not len(k):
            continue
        u = a / r['life'][k]
        free = ease((a / tk - .85) / 1.1)[:, None]
        r0 = r['r0'][k][:, None] * wide
        wob = 1 + .30 * np.sin(5.2 * s + ph[k, :1] + 9 * a[:, None]) + .16 * np.sin(11 * s + ph[k, 1:2] - 13 * a[:, None])
        w = r0 * (att * (1 - free) + tear * free) * wob * (np.clip(1 - u, 0, 1) ** .5)[:, None] * np.clip(a / .04, .35, 1)[:, None]
        c = cam(t)[0]
        tg = nz(np.gradient(X, axis=1))
        side = nz(np.cross(tg, nz(c - X)))
        lng = np.linalg.norm(X[:, 0] - X[:, -1], axis=1)[:, None]
        # the stroke itself bends and wavers
        X = X + side * ((bow[k][:, None] * lng * np.sin(np.pi * s) + r0 * .55 * np.sin(6.5 * s + ph[k, 2:3] - 10 * a[:, None]) * np.sin(np.pi * np.clip(s * 1.1, 0, 1)))[..., None])
        X[..., 2] = np.maximum(X[..., 2], -.01)
        tg = nz(np.gradient(X, axis=1))
        nn = nz(np.cross(tg, nz(c - X))) * w[..., None]
        V = np.concatenate([X - nn, X + nn], 1).reshape(-1, 3)
        F = (base[None] + (np.arange(len(k)) * 2 * K)[:, None, None]).reshape(-1, 4)
        uv = np.tile(np.concatenate([np.c_[1 - s, -np.ones(K)], np.c_[1 - s, np.ones(K)]]), (len(k), 1))
        P.add(f, V, F, uv, np.repeat(tone[k], 2 * K))
    return P.build(name, m_tongue())


def water(f0, f1):
    W = m_flat('FX_drop', '#f2f8f2', 1.0)
    a = join(from_feet())
    k = (np.abs(a['t0'] - 11.293) < .02) & (a['v'][:, 2] > 3.7)          # one strand of his push flew alone before the monk's robe like a boomerang: it stays low and falls back soon
    a['v'][k] *= .5
    a['life'][k], a['r0'][k] = .30, a['r0'][k] * .6
    tongues('water_feet', seen(a, f0, f1), f0, f1)
    drops('drops_feet', seen(small(a, len(a['p']) * 2), f0, f1), W)
    for n, (vox, R, C) in water_events().items():
        r = join(R)
        s = seen(r, f0, f1)
        if len(s['p']):
            sheets('sheet_' + n, C, f0, f1)
            if n not in ('land', 'skid'):                              # these two are sheets only, no thin strokes
                tongues('water_' + n, s, f0, f1, .85)
            drops('drops_' + n, seen(small(r, len(r['p']) * 9, k=(.10, .30)), f0, f1), W)
    # drops that hang in his light and rise
    n = 420
    t = rng.uniform(19.75, 24.3, n)
    c = HERO.at('pelvis', t) * [1, 1, 0]
    an, ra = rng.uniform(0, 2 * np.pi, n), rng.uniform(.5, 4.2, n) ** 1.0
    p = c + np.c_[np.cos(an) * ra, np.sin(an) * ra, np.zeros(n)]
    r = rec(p, np.c_[rng.normal(0, .06, (n, 2)), rng.uniform(.25, .9, n)], t, rng.uniform(1.2, 2.6, n), rng.uniform(.008, .030, n), drag=.05, g=rng.uniform(.05, .45, n))
    dc = np.array([np.linalg.norm(cam(u + .5 * l)[0] - q) * 36 / cam(u + .5 * l)[3] for u, l, q in zip(r['t0'], r['life'], r['p'] + r['v'] * .6)])
    r['r0'] *= np.clip(dc / 7, .16, 1)
    # never larger in the picture than the iris of his eye, however near the lens
    for u in np.linspace(0, 1, 9):
        tt = np.minimum(r['t0'] + u * r['life'], 24.44)
        q = r['p'] + r['v'] * (u * r['life'])[:, None] + UP * (.5 * r['g'] * (u * r['life']) ** 2)[:, None]
        e = np.array([cam(x)[0] for x in tt])
        r['r0'] = np.minimum(r['r0'], .013 * np.linalg.norm(q - e, axis=1) / np.linalg.norm(HERO.at('head', tt) - e, axis=1))
    drops('drops_rise', seen(r, f0, f1), m_glass(), stretch=.02, wobble=.20)


# ------------------------------------------------------------ smoke
def puffs(p, n, t0, out, up, r=(.18, .5), rad=.5, life=(.6, 1.3), flat=.5, dirv=None, arc=180., lag=.06):
    a = np.radians(rng.uniform(-arc, arc, n)) + (0 if dirv is None else math.atan2(dirv[1], dirv[0]))
    d = np.c_[np.cos(a), np.sin(a), np.zeros(n)]
    q = rng.uniform(.3, 1, n)
    v = d * (out * q)[:, None] + UP * (up * rng.uniform(.2, 1, n))[:, None]
    return rec(np.asarray(p, float) + d * rad + UP * rng.uniform(.05, .3, n)[:, None], v, t0 + rng.uniform(0, lag, n), rng.uniform(*life, n), rng.uniform(*r, n), drag=2.6, g=.3, grow=1.)


def smoke(f0, f1):
    H, M = HERO, MAST
    S = {}
    m = H.at('pelvis', 14.92) * [1, 1, 0]
    S['burst'] = (.035, puffs(m, 170, 14.95, 9., 1.1, r=(.07, .24), rad=.9, life=(.5, 1.1)))
    m = clash(25.52) * [1, 1, 0]
    S['clash'] = (.045, puffs(m, 260, 25.54, 12., 1.6, r=(.10, .34), rad=1.3, life=(.6, 1.4)))
    p = H.at('pelvis', 29.90) * [1, 1, 0]
    S['crater'] = (.055, puffs(p, 260, 29.93, 11., 2.4, r=(.12, .42), rad=1.5, life=(.7, 1.7)))
    for n, (v, r) in S.items():
        s = seen(r, f0, f1)
        if len(s['p']):
            spray('smoke_' + n, s, m_smoke(), vox=v, melt=1, tail=1, step=0, rough=.75 * float(np.median(r['r0'])), rsize=.75 / float(np.median(r['r0'])), line=0)


# ------------------------------------------------------------ the light in him
FLAME = [('pelvis', .16), ('spine_02', .17), ('spine_03', .19), ('head', .13), ('upperarm_l', .08), ('upperarm_r', .08), ('lowerarm_l', .09), ('lowerarm_r', .09), ('hand_l', .10), ('hand_r', .10), ('thigh_l', .11), ('thigh_r', .11), ('calf_l', .09), ('calf_r', .09), ('foot_l', .08), ('foot_r', .08)]


LICK = [('pelvis', .15, 2), ('spine_02', .17, 3), ('spine_03', .22, 4), ('head', .13, 2.4), ('upperarm_l', .09, 2.2), ('upperarm_r', .09, 2.2), ('lowerarm_l', .09, 2.2), ('lowerarm_r', .09, 2.2), ('hand_l', .10, 1.8), ('hand_r', .10, 1.8),
        ('thigh_l', .12, 1.8), ('thigh_r', .12, 1.8), ('calf_l', .10, 1.6), ('calf_r', .10, 1.6), ('foot_l', .09, 1.2), ('foot_r', .09, 1.2)]


def drift(bone, t):
    """the wind he feels: his speed over the last pictures, so the flames need four or five of them to turn over"""
    w = np.array([.26, .23, .19, .15, .10, .07])
    v = HERO.speed(bone, t - np.arange(6) / FPS)
    n = np.linalg.norm(v, axis=1, keepdims=True)
    return w @ np.where(n > 200, 0, v * np.minimum(1, 24 / np.maximum(n, 1e-6)))


def aura(f0, f1):
    """flames as a hand would draw them: long licks that leave him, wave and tear, most of them behind him"""
    w = np.array([k[2] for k in LICK])
    r0 = np.random.default_rng(21)
    N = 2600
    t0 = np.sort(r0.uniform(19.58, 32.2, N))
    keep = r0.random(N) < np.array([faces.ramp(t + .08, faces.AWAKE) for t in t0]) * .95
    B = r0.choice(len(LICK), N, p=w / w.sum())
    life = r0.uniform(.22, .48, N)
    P = Pick()
    wind = {b: [drift(b, f / FPS) for f in range(f0, f1 + 1)] for b, _, _ in LICK}
    for i in np.where(keep)[0]:
        a, b = max(f0, int(math.ceil(t0[i] * FPS))), min(f1, int((t0[i] + life[i]) * FPS))
        if a > b:
            continue
        r = np.random.default_rng(40000 + i)
        bone, rad, _ = LICK[B[i]]
        side, dep = r.uniform(-1, 1), r.random()
        L0, W0, ph, wav, z0 = r.uniform(.45, 1.15), r.uniform(.045, .125), r.uniform(0, 6.28), r.uniform(.05, .15), r.uniform(-.12, .12)
        dep2 = r.random()
        for f in range(a, b + 1):
            t = f / FPS
            x = (t - t0[i]) / life[i]
            c, aim, _, _ = cam(t)
            p = HERO.at(bone, t)
            v = wind[bone][f - f0]
            v0 = HERO.speed(bone, t)
            to = nz(c - p)
            rt = nz(np.cross(to, UP))
            lean = 2.6 * math.exp(-((4.2 - .42 * v[2]) / 2.4) ** 2)          # when the wind turns the licks swing round over the side, they do not jump
            d = UP * 4.2 - v * .42 + rt * (side * .9 + math.copysign(.35 + .65 * abs(side), side) * lean)
            d = nz(d - to * (d @ to) * .7)                          # it keeps its size when he flies at us
            back = to * (-.30 if dep < .80 or bone in ('head', 'spine_03', 'spine_02', 'upperarm_l', 'upperarm_r') or 22.9 < t < 24.5 else .16)
            amp = float(faces.ramp(t, faces.AWAKE))
            L = L0 * (.35 + .65 * amp) * math.sin(math.pi * min(1, .12 + x * .88)) ** .6 * (1 + .03 * min(12, np.linalg.norm(v)))
            s = np.linspace(0, 1, 25)
            off = p + rt * side * rad * 1.05 + UP * z0 + back + d * L * x * .55          # the foot of the lick leaves him too
            sd = nz(np.cross(d, to))
            C = off + d * (s * L)[:, None] + sd * (wav * L0 * np.sin(2 * np.pi * (s * 1.15 - x * 1.1) + ph) * s ** .8)[:, None]
            near = np.linalg.norm(c - p) * 36 / cam(t)[3]          # close to the lens: fewer and finer licks
            if near < 3.6 and dep2 > .22 + .78 * (near / 3.6) ** 2:
                continue
            q_ = C - (HERO.at('head', t) + UP * .10)                        # his face stays free: nothing burns in front of it
            dep_ = q_ @ to
            if ((dep_ > -.14) & (np.linalg.norm(q_ - dep_[:, None] * to, axis=1) < .23)).any():
                continue
            h = W0 * min(1, (near / 4.6) ** .8) * np.sin(np.pi * np.clip(s * .86 + .14, 0, 1)) ** .8 * (1 - s) ** .35 * (1 - x) ** .35 * (.5 + .5 * amp)
            tg = nz(np.gradient(C, axis=0))
            n = nz(np.cross(tg, to)) * h[:, None]
            P.strip(f, C - n, C + n, s, x, vel=v0)
    P.build('aura', m_flame())
    # sparks that leave the flames
    n = int(keep.sum() * .55)
    k = r0.choice(np.where(keep)[0], n)
    t = t0[k] + r0.uniform(0, .2, n)
    p = np.array([HERO.at(LICK[B[q]][0], u) for q, u in zip(k, t)]) + r0.normal(0, .16, (n, 3))
    v = np.array([HERO.speed(LICK[B[q]][0], u) for q, u in zip(k, t)]) * .25
    v[np.linalg.norm(v, axis=1) > 12] = 0
    q = rec(p, v + UP * r0.uniform(1.2, 4.5, n)[:, None] + r0.normal(0, .8, (n, 3)), t, r0.uniform(.4, 1.0, n), r0.uniform(.005, .014, n), drag=.9, g=1.5)
    drops('sparks', seen(q, f0, f1), m_flat('FX_spark', '#c9fff0', 1.5), stretch=.16)


def m_flame():
    m, t = mat('FX_flame')
    if t is None:
        return m
    u, v, k = st(t)
    av = t.m('ABSOLUTE', v)
    edge = t.step(av, .60, .05)
    foot = t.step(u, .10, .10)                                      # the foot of a lick melts into him
    c = t.mix(edge, t.mix(t.step(u, .5, .3), lin('#7df3da'), lin('#34cdb9')), t.mix(t.step(u, .75, .12), lin('#f7fff2'), lin('#a5ffe8')))
    al = t.m('MULTIPLY', t.m('ADD', .26, t.m('MULTIPLY', edge, .56)), t.m('MULTIPLY', foot, t.m('SUBTRACT', 1.0, t.step(k, .86, .14))))
    glow(t, c, al, 1.2)
    return m


def m_stream():
    """the stream of his light: mint with white threads that run along it. st.x = metres along minus the way it has flowed, k = strength"""
    m, t = mat('FX_stream')
    if t is None:
        return m
    u, v, k = st(t)
    c = t.n('ShaderNodeCombineXYZ')
    t.l(t.m('MULTIPLY', u, .55), c.inputs[0])
    t.l(t.m('MULTIPLY', v, 1.7), c.inputs[1])
    n = t.n('ShaderNodeTexNoise', noise_dimensions='2D')
    t.l(c.outputs[0], n.inputs['Vector'])
    n.inputs['Scale'].default_value = 1.0
    n.inputs['Detail'].default_value = 1.6
    av = t.m('ABSOLUTE', v)
    x = t.m('SUBTRACT', n.outputs[0], .5)
    streak = t.step(x, .055, .02)
    dark = t.step(x, -.10, .02)
    edge = t.step(av, .84, .05)
    col = t.mix(t.m('MAXIMUM', streak, edge), t.mix(dark, lin('#1fb7ab'), lin('#6ff0d9')), lin('#f4fff6'))
    al = t.m('MULTIPLY', k, t.m('ADD', .30, t.m('MULTIPLY', t.m('MAXIMUM', streak, edge), .55)), clamp=True)
    glow(t, col, al, 1.2)
    return m


def m_thread():
    m, t = mat('FX_thread')
    if t is None:
        return m
    u, v, k = st(t)
    glow(t, t.mix(t.step(t.m('ABSOLUTE', v), .55, .1), lin('#fbfff8'), lin('#8dfbe4')), t.m('MULTIPLY', k, .95, clamp=True), 1.35)
    return m


# where the light goes round the old man: angle from straight up (+ behind him, - in front), how far out, half width, threads
STREAM = [(16, 1.10, .20, 6), (-14, 1.02, .06, 3), (62, .92, .17, 5), (112, .86, .15, 4), (150, 1.10, .16, 5), (-156, 1.35, .13, 4)]
SPLIT = (25.54, 27.14)


def clash(t):
    """the front of his fist in the old man's hands"""
    return HERO.at('hand_r', t) + np.array([.128, 0, 0])


def stream(f0, f1):
    """palm on palm: his light breaks on the old man like a river on a rock and runs round him"""
    P, Q = Pick(), Pick()
    R = np.random.default_rng(77)
    B = [dict(ph=R.uniform(0, 6.28, 3), th=[(R.uniform(-1, 1), R.uniform(0, 6.28), R.uniform(.55, 1.15), R.uniform(.006, .015), R.uniform(.7, 1)) for _ in range(b[3])]) for b in STREAM]
    for f in range(max(f0, math.ceil(SPLIT[0] * FPS)), min(f1, int(SPLIT[1] * FPS)) + 1):
        t = f / FPS
        a = t - SPLIT[0]
        c = cam(t)[0]
        C = clash(t)
        far = 9.5 * (1 - math.exp(-a / .16))
        amp = float(np.clip(a / .10, 0, 1)) * (.82 + .18 * math.sin(23 * t)) * float(np.clip((SPLIT[1] + .03 - t) / .16, 0, 1))
        s = np.linspace(0, 1, 260) ** 1.35
        l = far * s
        flow = 21. * a
        for (deg, rad, wid, _), b in zip(STREAM, B):
            p0, p1, p2 = b['ph']
            fi = math.radians(deg) + .16 * np.sin(l * .55 - 5.2 * a + p0) * np.clip(l / 2.5, 0, 1) + (.10 if deg > 0 else -.10) * np.clip(l - 1.5, 0, None) * .5
            r = rad * (1 - np.exp(-((l + .03) / .40) ** 1.15)) + .13 * np.clip(l - 1.5, 0, None) ** 1.1
            r = r + np.clip(l / 1.6, 0, 1) * (.085 * np.sin(2 * np.pi * (l / 1.75 - 3.4 * a) + p1) + .045 * np.sin(2 * np.pi * (l / .83 - 5.1 * a) + p2))
            X = C + np.stack([l * .90, r * np.sin(fi), r * np.cos(fi)], 1)
            lo = .075 + .035 * np.sin(4.1 * l - 19 * a + p0)
            X[:, 2] = lo + np.logaddexp(0, (X[:, 2] - lo) * 9) / 9                          # low ones run over the water
            tg = nz(np.gradient(X, axis=0))
            n = np.cross(tg, nz(c - X))
            side = ease(np.linalg.norm(n, axis=1, keepdims=True)[:, 0] / .42)
            n = nz(n)
            env = np.clip(s / .03, 0, 1) * (1 - s) ** .7 * amp * side
            for B_, bn, R_ in ((HERO, 'head', .20), (MAST, 'head', .34), (MAST, 'neck_01', .24), (MAST, 'hand_l', .14), (MAST, 'hand_r', .14)):      # faces and hands stay clear
                q = B_.at(bn, t) + UP * (.10 if bn == 'head' else 0)
                to = nz(c - q)
                h = (X - q) @ to
                gap = np.linalg.norm(X - q - h[:, None] * to, axis=1)
                env = env * (1 - (1 - ease((gap - R_) / .16)) * ease((h + .05) / .10))
            W = wid * (.30 + .70 * np.clip(l / 1.3, 0, 1)) * (1 - s) ** .35 * (1 + .22 * np.sin(2 * np.pi * (l / 1.3 - 4.2 * a) + p2))
            P.strip(f, X - n * W[:, None], X + n * W[:, None], l - flow + 13 * p0, np.r_[env, env])
            for u0, q, sp, w, st_ in b['th']:                                                 # threads weave round the stream
                off = W * (1.25 * u0 * np.cos(2 * np.pi * (l / (2.4 * sp) - 2.3 * a) + q) + .35 * np.sin(2 * np.pi * (l / .9 - 4.4 * a) + 2 * q))
                Y = X + n * off[:, None]
                dash = np.clip(1.6 * np.sin(2 * np.pi * (l / (1.9 * sp) - 5.2 * a) + 3 * q) + .9, 0, 1)
                ww = w * (.35 + .65 * dash) * (1 - s) ** .4 * np.linalg.norm(c - Y, axis=1) / 5.2
                e2 = env ** .5 * dash * st_ * side
                Q.strip(f, Y - n * ww[:, None], Y + n * ww[:, None], s, np.r_[e2, e2])
    P.build('stream', m_stream())
    Q.build('stream_threads', m_thread())


def lightning(f0, f1):
    """thin arcs that jump over gauntlets and body while the light is strong"""
    P = Pick()
    for f in range(f0, f1 + 1):
        t = f / FPS
        a = faces.ramp(t, faces.AWAKE)
        g2 = f // 2
        r = np.random.default_rng(1000 + g2)
        if r.random() > a * .85 and not SPLIT[0] < t < SPLIT[1]:
            continue
        c = cam(t)[0]
        if np.linalg.norm(c - HERO.at('spine_03', t)) > 8:
            continue
        for i in range(r.integers(1, 4)):
            b = ['hand_l', 'hand_r', 'lowerarm_l', 'lowerarm_r', 'spine_03', 'calf_l', 'calf_r'][r.integers(0, 7)]
            p = HERO.at(b, t) + r.normal(0, .12, 3)
            d = nz(r.normal(0, 1, 3) + [0, 0, .5])
            L = r.uniform(.35, 1.05)
            K = 36 / cam(t)[3] * np.linalg.norm(c - p)

            def bolt(a0, a1, w0, depth):
                q = np.array([a0, a1])
                amp = np.linalg.norm(a1 - a0) * .17
                for _ in range(5):
                    m = (q[1:] + q[:-1]) / 2 + r.normal(0, 1, (len(q) - 1, 3)) * amp
                    n = np.empty((len(q) + len(m), 3))
                    n[0::2], n[1::2] = q, m
                    q, amp = n, amp * .52
                s = np.linspace(0, 1, len(q))
                tg = nz(np.gradient(q, axis=0))
                w = nz(np.cross(tg, nz(c - q))) * (w0 * (1 - s) ** .6 * (.6 + .5 * r.random(len(q))) + .00012)[:, None] * K
                P.strip(f, q - w, q + w, s)
                if depth:
                    for _ in range(r.integers(1, 3)):
                        k = r.integers(8, len(q) - 6)
                        e = nz(tg[k] + r.normal(0, .7, 3)) * np.linalg.norm(a1 - a0) * r.uniform(.2, .42)
                        bolt(q[k], q[k] + e, w0 * .55, 0)
            bolt(p, p + d * L, .0013, 1)
        if SPLIT[0] < t < SPLIT[1]:                     # where the palms meet
            C = clash(t)
            K = 36 / cam(t)[3] * np.linalg.norm(c - C)
            for i in range(3):
                d = nz(np.array([r.uniform(-.35, 1.), r.normal(0, .45), r.normal(0, .9)]))
                bolt(C, C + d * r.uniform(.5, 1.5), .0016, 1)
    P.build('lightning', m_flat('FX_bolt', '#f1fff8', 1.6))


# ------------------------------------------------------------ what fists and feet leave behind
KNUCKLE = {'hand_l': (.10, 0, 0), 'hand_r': (-.10, 0, 0), 'ball_l': (0, -.05, 0), 'ball_r': (0, -.05, 0)}
SWING = [  # start, end, bone (the crescent hangs on its KNUCKLE), half width, whose
    (9.10, 9.22, 'hand_r', .085, 'h'), (11.30, 11.45, 'hand_r', .085, 'h'), (11.64, 11.84, 'hand_l', .10, 'h'), (12.00, 12.20, 'hand_r', .10, 'h'),
    (12.36, 12.74, 'ball_r', .13, 'h'), (12.94, 13.20, 'ball_r', .15, 'h'), (13.36, 13.60, 'ball_l', .14, 'h'), (14.33, 14.42, 'hand_r', .12, 'h'),
    (25.34, 25.54, 'hand_l', .14, 'h'), (25.34, 25.54, 'hand_r', .14, 'h'), (28.10, 28.34, 'ball_r', .16, 'h'), (28.56, 28.74, 'hand_r', .13, 'h'), (31.36, 31.80, 'hand_r', .17, 'h')]
LIMB = {'hand': ('hand', 'lowerarm', 'upperarm'), 'ball': ('ball', 'foot', 'calf', 'thigh')}


def trails(f0, f1):
    """a drawn crescent: a point at the knuckles or the toe, widest in its first third, a hair at the end; it lies behind the limb and the head"""
    P = Pick()
    x = np.linspace(0, 1, 44) ** 1.35                    # 0 at the knuckles .. 1 at the thin end
    form = np.where(x < .27, np.sin(np.pi / 2 * np.clip(x / .27, 0, 1)) ** .85, np.clip(1 - (x - .27) / .73, 0, 1) ** 1.35)
    for i, (a, b, bone, w, who) in enumerate(SWING):
        B = HERO if who == 'h' else MAST
        for f in range(max(f0, int(a * FPS)), min(f1, int(b * FPS) + 3) + 1):
            t = f / FPS
            gone = float(np.clip((t - b) * FPS / 3, 0, 1))          # three pictures after the blow the end has caught up with the front
            t2 = min(b, t)
            t1 = max(a, t2 - .150 * (1 - gone))
            if t2 - t1 < .02:
                continue
            q = B.at(bone, t2 - (t2 - t1) * x, KNUCKLE[bone])
            L = np.linalg.norm(np.diff(q, axis=0), axis=1).sum()
            if L < .25 or L > 9:
                continue
            if np.linalg.norm(q[-1] - q[0]) > .96 * L and L > 1.0:      # a straight punch from a run: a long straight stroke would look like a sword
                q = B.at(bone, t2 - (t2 - t1) * x / L, KNUCKLE[bone])
            c = cam(t)[0]
            n = nz(np.cross(nz(np.gradient(q, axis=0)), nz(c - q)))
            bow = q[len(q) // 2] - (q[0] + q[-1]) / 2                   # the round side follows the arc, the belly lies inside of it
            k = float(np.clip(np.mean(n @ bow) / .06, -1, 1))
            W = w * min(1, L / .9) * (1 - .6 * gone) * form[:, None]
            A, Z = q - n * W * (1 + .55 * k), q + n * W * (1 - .55 * k)
            to = nz(c - q[0])
            far = [B.at(p + bone[-2:], t) for p in LIMB[bone[:4]]] + [B.at('head', t)]
            back = float(np.clip(max((q[0] - p) @ to for p in far) + .17, .10, .75))
            if a == 14.33:                                             # that punch starts beside his face: the whole stroke goes behind the head
                back = float(np.linalg.norm(B.at('head', t) - c) + .30 - np.linalg.norm(q - c, axis=1).min())
            away = lambda p: c + (p - c) * (1 + back / np.linalg.norm(p - c, axis=1, keepdims=True))      # same place in the picture, only further away
            P.strip(f, away(A), away(Z), 1 - x, i * .37)
    P.build('trails', m_trail())


# ------------------------------------------------------------ hits
LAST = 31.58             # the blow that breaks the mask: little light, late rings, so that fist and mask are seen
HITS = [  # second, where (figure, bone, local), size, tint (0 gold, 1 mint), normal of the ring
    (9.21, ('h', 'hand_r', (-.09, 0, 0)), 1.0, 1, (1, 0, .05)), (11.42, ('h', 'hand_r', (-.10, 0, 0)), .55, 1, (1, 0, .1)), (11.78, ('h', 'hand_l', (.10, 0, 0)), .6, 1, (.8, 0, .4)), (13.56, ('h', 'foot_l', (0, -.1, 0)), .8, 1, (1, 0, .2)),
    (14.92, ('m', 'hand_r', (-.10, 0, 0)), 1.5, 0, (1, 0, .05)), (19.52, ('h', 'hand_l', (.10, 0, 0)), .7, 1, None), (19.68, ('h', 'pelvis', (0, 0, -.62)), 2.6, 1, (0, 0, 1)), (25.50, ('palms',), 1.35, 1, (1, 0, .05)),
    (28.30, ('h', 'foot_r', (0, -.1, 0)), 1.0, 1, (1, 0, .3)), (28.70, ('h', 'hand_r', (-.10, 0, 0)), 1.2, 1, (.9, 0, .4)), (29.12, ('m', 'hand_r', (-.08, 0, 0)), 1.6, 0, (.2, 0, 1)), (LAST, ('h', 'hand_r', (-.10, 0, 0)), 2.0, 1, (.2, 0, 1))]


def spot(h):
    if h[1][0] == 'palms':                # where the fist meets the palms
        return clash(25.52)
    B = HERO if h[1][0] == 'h' else MAST
    return B.at(h[1][1], h[0], h[1][2])


def stars(f0, f1):
    P = Pick()
    for i, h in enumerate(HITS):
        if h[1][-1] and h[1][0] != 'palms' and h[1][1] == 'pelvis':
            continue
        fh = int(math.ceil(h[0] * FPS - .15)) + 1            # one clear picture shows the blow on its target
        for q, sz in enumerate((1.0, .78, .42)):
            f = fh + q
            if not f0 <= f <= f1:
                continue
            r = np.random.default_rng(77 + i * 10 + q)
            c, aim, _, _ = cam(f / FPS)
            p = spot(h)
            n = nz(c - p)
            p = p - n * .06                                  # the striking limb stays in front
            x = nz(np.cross(UP, n))
            y = np.cross(n, x)
            m = 26
            an = np.sort(r.uniform(0, 2 * np.pi, m) * .35 + np.arange(m) / m * 2 * np.pi)
            R = np.where(np.arange(m) % 2 == 0, r.uniform(.45, 1.25, m), r.uniform(.10, .22, m)) * h[2] * .62 * sz
            R[r.integers(0, m // 2, 3) * 2] *= 1.75
            R = R * (.34 if h[0] == LAST else 1)
            for k, u in ((1.0, 1.0), (.62, .3)):           # coloured star, white star inside
                V = np.concatenate([[p + n * (.02 if k < 1 else 0)], p + n * (.02 if k < 1 else 0) + (x * (np.cos(an) * R)[:, None] + y * (np.sin(an) * R)[:, None]) * k])
                j = np.arange(m)
                P.add(f, V, np.stack([np.zeros(m, int), j + 1, (j + 1) % m + 1], 1), np.c_[np.full(m + 1, u), np.zeros(m + 1)], h[3])
    P.build('stars', m_star())


def shock(f0, f1):
    V, F, U, K, D, S, T = [], [], [], [], [], [], []
    n0 = 0
    A, Rn = 120, 34
    for i, h in enumerate(HITS):
        if h[-1] is None:
            continue
        for j, (dur, size, lag) in enumerate(((.42, 1.9, 0), (.62, 3.2, .05)) if h[2] > .9 else ((.34, 1.5, 0),)):
            t0 = h[0] + lag + (.09 if h[0] == LAST else 0)
            if t0 > f1 / FPS or t0 + dur < f0 / FPS:
                continue
            p, n = spot(h), nz(np.array(h[-1], float))
            c0 = cam(h[0] + .12)[0]                       # a ring seen edge-on is only a white bar: lean it towards the camera, and never let it sweep past the lens
            v, dc = nz(c0 - p), float(np.linalg.norm(c0 - p))
            k = float(n @ v)
            if abs(k) < .44:
                b = math.copysign(.44, k if abs(k) > .02 else 1.)
                n = nz(n - k * v) * math.sqrt(1 - b * b) + v * b
                k = b
            lim = (.66 if j else .50) * dc / max(.2, math.sqrt(max(0., 1 - k * k)))
            x = nz(np.cross(n, [0, 1, 0]))
            y = np.cross(n, x)
            a = np.arange(A + 1) / A
            r = np.linspace(.02, 1, Rn)
            aa, rr = np.meshgrid(a, r)
            aa, rr = aa.ravel(), rr.ravel()
            R = min(h[2] * size, lim)
            c = np.cos(aa * 2 * np.pi) * rr * R
            s = np.sin(aa * 2 * np.pi) * rr * R
            P = p + x * c[:, None] + y * s[:, None] + n * (.05 * R * (1 - rr ** 2) * (-1 if j else 0))[:, None]
            P[:, 2] = np.where(P[:, 2] < .01, .01, P[:, 2])
            g = np.arange((Rn - 1) * (A + 1)).reshape(Rn - 1, A + 1)[:, :-1].ravel()
            F.append(np.stack([g, g + 1, g + A + 2, g + A + 1], 1) + n0)
            V.append(P), U.append(np.c_[aa, rr, 0 * aa])
            for L, v in ((K, t0), (D, dur), (S, i * 3.7 + j), (T, h[3])):
                L.append(np.full(len(P), v))
            n0 += len(P)
    if not V:
        return
    me = bpy.data.meshes.new('shock')
    me.from_pydata(np.concatenate(V).astype('f4'), [], np.concatenate(F).tolist())
    a = me.attributes.new('st', 'FLOAT_VECTOR', 'POINT')
    a.data.foreach_set('vector', np.concatenate(U).astype('f4').ravel())
    for nme, d in (('k', K), ('dur', D), ('seed', S), ('tint', T)):
        a = me.attributes.new(nme, 'FLOAT', 'POINT')
        a.data.foreach_set('value', np.concatenate(d).astype('f4'))
    me.materials.append(m_ring())
    put('shock', me)


# ------------------------------------------------------------ wings of light
def feather(b, d, nrm, L, w, bend, n=11):
    """one blade: base, direction, plane normal, length, half width, bend sideways -> three rows of points and (along, across)"""
    u = np.linspace(0, 1, n)
    side = np.cross(nrm, d)
    c = b + d * (u * L)[:, None] + side * (bend * L * u ** 2)[:, None]
    h = w * (.42 + .58 * np.minimum(1, (u / .32) ** .8)) * np.clip(1 - np.maximum(0, (u - .58) / .42) ** 1.9, 0, 1) ** .72
    tg = nz(np.gradient(c, axis=0))
    s = np.cross(nrm, tg)
    V = np.concatenate([c - s * h[:, None], c + nrm * (h * .10)[:, None], c + s * h[:, None]])
    i = np.arange(n - 1)
    F = np.concatenate([np.stack([i, i + 1, i + 1 + n, i + n], 1), np.stack([i + n, i + 1 + n, i + 1 + 2 * n, i + 2 * n], 1)])
    uv = np.concatenate([np.c_[u, np.full(n, k)] for k in (-1., 0., 1.)])
    return V, F, uv


OPEN = [(22.84, 0), (22.96, .12), (23.26, 1.12), (23.44, .97), (23.66, 1.0), (24.02, 1.0), (24.18, .80), (24.36, 1.05), (25.50, 1.04), (25.64, .96), (25.84, 1.07), (26.02, 1.0), (26.6, 1.0)]
FLAP = [(22.84, 38), (23.02, 50), (23.30, 20), (23.55, 8), (24.00, 30), (24.20, -10), (24.44, 6), (24.9, 12), (25.3, 8), (25.5, -10), (25.66, 24), (25.86, -20), (26.04, -4), (26.6, 6)]

PITCH = [(23.98, 0), (24.40, 58), (24.8, 66), (25.28, 60), (25.42, 12), (25.62, 0)]            # feathers turn from "along the body" to "down": seen from the front the wing shows its face
LIFT = [(24.35, 0), (24.6, 16), (25.24, 20), (25.46, 74), (25.64, 84), (25.84, 58), (26.06, 72)]          # both wings rise over his back
TEAR = (25.98, 26.40)                       # the wings go to pieces, from the tips inward


def curve(t, K):
    a = np.array(K, float)
    i = int(np.clip(np.searchsorted(a[:, 0], t, 'right') - 1, 0, len(a) - 2))
    return a[i, 1] + (a[i + 1, 1] - a[i, 1]) * float(ease((t - a[i, 0]) / (a[i + 1, 0] - a[i, 0])))


def wing_shape(t, side):
    """in the frame of his back: x outward (times side), y back, z up; returns the feathers.
    An arched arm like a big bird's: long pinions fan from the hand, shorter ones hang from the arm, three rows of small ones cover the roots"""
    s = curve(t, OPEN)
    fl = np.radians(curve(t, FLAP))
    if s < .02:
        return []
    k = float(np.clip(s, 0, 1.15))
    mix = lambda a, b: np.radians(a + (b - a) * k)
    A1, A2, A3 = mix(78, 52), mix(-40, 27), mix(-88, 2)
    g = .30 + .70 * min(1, k * 1.15)
    v = lambda a: np.array([math.cos(a), 0, math.sin(a)])
    S = np.array([.07, .12, .06])
    E = S + v(A1) * .66 * g
    K = E + v(A2) * .98 * g
    T = K + v(A3) * .66 * g
    # the leading edge as one curve through shoulder, elbow, wrist, tip
    nodes = np.array([S, E, K, T])
    U = np.array([0, .30, .72, 1.0])

    def arm(q):
        q = float(np.clip(q, 0, 1))
        i = min(2, int(np.searchsorted(U, q, 'right') - 1))
        w = (q - U[i]) / (U[i + 1] - U[i])
        p = [nodes[max(0, i - 1)], nodes[i], nodes[i + 1], nodes[min(3, i + 2)]]
        return .5 * (2 * p[1] + (p[2] - p[0]) * w + (2 * p[0] - 5 * p[1] + 4 * p[2] - p[3]) * w * w + (3 * p[1] - p[0] - 3 * p[2] + p[3]) * w ** 3)
    out = []
    r = np.random.default_rng(6)
    jit = lambda a: 1 + a * r.uniform(-1, 1)
    for i in range(11):                                     # pinions
        q = i / 10
        out.append((arm(1 - .27 * q), mix(-90 - 3 * q, 24 - 84 * q ** .92) + np.radians(r.uniform(-1.5, 1.5)), (2.12 - .42 * q) * g * jit(.03), .150, .10 - .05 * q, (i % 2) * .6, .004 * i))
    for i in range(14):                                     # arm feathers
        q = i / 13
        out.append((arm(.73 - .66 * q), mix(-93, -62 - 34 * q) + np.radians(r.uniform(-1.5, 1.5)), (1.62 - .84 * q) * g * jit(.03), .140, .06, (i % 2) * .6, .046 + .004 * i))
    for n, (m, l0, l1, w, a0, a1, y) in enumerate(((17, .92, .46, .112, 10, -96, -.030), (19, .56, .28, .094, 22, -92, -.052), (22, .30, .17, .074, 34, -86, -.070))):
        for i in range(m):
            q = i / (m - 1)
            out.append((arm(.985 - .93 * q) + np.array([0, 0, .015 * n]), mix(-92, a0 + (a1 - a0) * q ** .8) + np.radians(r.uniform(-2.5, 2.5)), (l0 + (l1 - l0) * q) * g * jit(.05), w, .06, n + 1 + (i % 2) * .6, y + .0012 * i))
    R = []
    for b, an, L, w, bend, kk, y in out:
        d = np.array([math.cos(an), 0, math.sin(an)])
        far = b[0] + d[0] * L * .5
        ph = fl - .10 * far                                 # the tip comes later than the shoulder
        yb = lambda p: np.array([p[0] * math.cos(ph * .5), p[1] + y + p[0] * math.sin(ph) * .75 + .045 * p[0] ** 2, p[2]])
        b2 = yb(b)
        d2 = nz(yb(b + d * .5) - b2)
        n = nz(np.cross(d2, np.cross([0, 1., 0], d2)))
        V, F, uv = feather(b2, d2, n, L, w * (.55 + .45 * g), -bend)
        for ang, i, j in ((math.radians(curve(t, LIFT)), 0, 1), (math.radians(curve(t, PITCH)), 2, 1)):
            if abs(ang) > 1e-4:
                a, b_ = V[:, i] - S[i], V[:, j] - S[j]
                V[:, i], V[:, j] = S[i] + a * math.cos(ang) - b_ * math.sin(ang), S[j] + a * math.sin(ang) + b_ * math.cos(ang)
        V[:, 0] *= side
        if side < 0:
            uv = uv * [1, -1]
        R.append((V, F, uv, kk))
    return R


def wings(f0, f1):
    P = Pick()
    span = 2.9
    wait, K = {}, lambda t: round(t * 48) / 48
    if f1 / FPS >= TEAR[0]:
        for side in (1, -1):                                       # when each feather lets go
            for i, (V, F, uv, k) in enumerate(wing_shape(TEAR[0], side)):
                r = np.random.default_rng(900 + i + (side > 0) * 500)
                wait[side, i] = K(TEAR[0] + (TEAR[1] - TEAR[0]) * float(np.clip(1 - np.linalg.norm(V.mean(0)) / span + r.uniform(-.1, .1), 0, 1)))
        had = {}
    for f in range(max(f0, int(22.86 * FPS)), min(f1, int((TEAR[1] + .7) * FPS)) + 1):
        t = f / FPS
        o, W = HERO.at('spine_03', t), HERO.rot('spine_03', t)
        for side in (1, -1):
            for i, (V, F, uv, k) in enumerate(wing_shape(min(t, TEAR[1]), side)):
                t0 = wait.get((side, i), 99)
                if t <= t0:
                    P.add(f, o + V @ W.T, F, uv, k)
                    continue
                # loose: the wind of the clash takes it up and away
                r = np.random.default_rng(3000 + i + (side > 0) * 500)
                a, life = t - t0, r.uniform(.40, .68)
                if a >= life:
                    continue
                if (t0, side) not in had:
                    had[t0, side] = wing_shape(t0, side)
                X = HERO.at('spine_03', t0) + had[t0, side][i][0] @ HERO.rot('spine_03', t0).T
                m = X.mean(0)
                v = nz(m - clash(t0)) * r.uniform(5, 11) + np.array([-3.0, r.normal(0, 1.4), r.uniform(-.6, 3.2)])
                ax, th = nz(r.normal(0, 1, 3)), r.uniform(3, 7) * a
                Y, L = X - m, nz(X[10] - X[0])
                Y = L * (Y @ L)[:, None] + (Y - L * (Y @ L)[:, None]) * (1 - .45 * float(ease(a / .2)))        # slim once it is alone
                Y = Y * (.85 - .85 * float(ease((a / life - .15) / .85)))
                Y = Y * math.cos(th) + np.cross(ax, Y) * math.sin(th) + ax * (Y @ ax)[:, None] * (1 - math.cos(th))
                P.add(f, m + v * (1 - math.exp(-1.2 * a)) / 1.2 + Y, F, uv, k)
    o = P.build('wings', m_feather(), moves=True)
    # feathers of light that come loose
    n = 90
    ts = np.concatenate([rng.uniform(23.05, 23.5, 34), rng.uniform(24.0, 24.45, 16), rng.uniform(26.0, 26.4, 40)[:20]])
    Q = Pick()
    for i, t0 in enumerate(ts):
        r = np.random.default_rng(500 + i)
        Rb = HERO.rot('spine_03', t0)
        b = HERO.at('spine_03', t0) + Rb @ np.array([r.choice([-1, 1]) * (.75 + abs(r.normal(0, .9))), .25 + .2 * r.random(), r.normal(.1, .5)])
        v = r.normal(0, 1.2, 3) + HERO.speed('spine_03', t0) * .25 + [0, 0, .6]
        life = r.uniform(.9, 2.0)
        ax, sp = nz(r.normal(0, 1, 3)), r.uniform(2, 6)
        L = r.uniform(.14, .34)
        for f in range(max(f0, int(math.ceil(t0 * FPS))), min(f1, int((t0 + life) * FPS)) + 1):
            a = f / FPS - t0
            p = b + v * (1 - math.exp(-1.6 * a)) / 1.6 + np.array([.12 * math.sin(3 * a + i), .12 * math.cos(2.3 * a + i), -.35 * a])
            th = sp * a
            c, s = math.cos(th), math.sin(th)
            R = c * np.eye(3) + s * np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]) + (1 - c) * np.outer(ax, ax)
            g = min(1, (1 - a / life) * 3)
            V, F, uv = feather(np.zeros(3), R[:, 0], R[:, 2], L * g, .045 * g * L / .25, .12, 8)
            Q.add(f, p + V, F, uv, 1 + (i % 2) * .6)
    Q.build('feathers', m_feather())


# ------------------------------------------------------------ lines of speed
RUSH = [(7.36, 9.18, .55, 'x'), (14.94, 16.10, .5, 'x'), (21.86, 22.36, .55, 'x'), (24.08, 24.48, 1.0, 'r'), (24.50, 25.48, .8, 'r'), (27.22, 27.9, .8, 'z'), (29.16, 29.86, 1.0, 'z'), (31.60, 31.95, .6, 'z'), (30.80, 31.46, .5, 'x')]


def rush(f0, f1):
    """drawn by hand on the picture: strokes that lie in front of the camera, new ones for every picture"""
    P = Pick()
    heads = [(HERO, .30), (MAST, .42)]
    for a, b, amt, kind in RUSH:
        for f in range(max(f0, int(math.ceil(a * FPS))), min(f1, int(b * FPS)) + 1):
            t = f / FPS
            k = amt * float(ease((t - a) / .15) * ease((b - t) / .15))
            r = np.random.default_rng(9000 + f)
            p, aim, roll, lens = cam(t)
            hw = 18 / lens                       # half a picture width at distance 1
            hh = hw * 9 / 16
            z = nz(aim - p)
            x = nz(np.cross(z, UP))
            y = np.cross(x, z)
            c, s = math.cos(math.radians(roll)), math.sin(math.radians(roll))
            x, y = x * c + y * s, y * c - x * s
            face = []                             # nothing runs across a face
            for B, R in heads:
                d = B.at('head', t) + UP * .08 - p
                if d @ z > .3:
                    face.append((np.array([d @ x, d @ y]) / (d @ z), R / (d @ z)))
            n = int(17 * k)
            for i in range(n):
                th = r.uniform(.0006, .0035) * (1 + (r.random() < .12) * 1.6)
                if kind == 'r':                   # from the edge towards the middle
                    an = r.uniform(0, 2 * np.pi)
                    d = np.array([math.cos(an), math.sin(an) * .8])
                    e = d * 1.35
                    s0 = d * r.uniform(.62, .95)
                    A, B = s0 * [hw, hw * .8], e * [hw, hw * .8]
                    w1 = th * 1.2
                else:
                    if kind == 'x':
                        yy = r.choice([-1, 1]) * r.uniform(.25, 1) ** .7 * hh
                        xx = r.uniform(-1.2, 1) * hw
                        L = r.uniform(.25, .9) * hw
                        A, B = np.array([xx, yy]), np.array([xx + L, yy])
                    else:
                        xx = r.choice([-1, 1]) * r.uniform(.25, 1) ** .7 * hw
                        yy = r.uniform(-1.2, 1) * hh
                        L = r.uniform(.4, 1.3) * hh
                        A, B = np.array([xx, yy]), np.array([xx, yy + L])
                    w1 = th
                m = 17
                q = np.linspace(0, 1, m)
                C = A + (B - A) * q[:, None]
                w = w1 * np.sin(np.pi * q ** (1.3 if kind == 'r' else 1)) ** 1.2
                if any(np.linalg.norm(C - h, axis=1).min() < R for h, R in face):
                    continue
                nn = np.array([-(B - A)[1], (B - A)[0]])
                nn = nn / np.linalg.norm(nn)
                to = lambda uv: np.c_[uv, -np.ones(len(uv))]                 # in the space of the camera
                P.strip(f, to(C - nn * w[:, None]), to(C + nn * w[:, None]), q, vel=0.)
    o = P.build('rush', m_flat('FX_rush', '#fff8ea', 1.1, .62))
    if o:                                         # it rides on the camera, so for the pass of movement it stands still in the picture and is not smeared
        from mathutils import Matrix
        o.rotation_mode = 'QUATERNION'
        for f in range(int(min(x[0] for x in P.fr)) - 1, int(max(x[0] for x in P.fr)) + 2):
            p, aim, roll, _ = cam(max(f, 0) / FPS)
            z = nz(aim - p)
            x = nz(np.cross(z, UP))
            y = np.cross(x, z)
            c, s = math.cos(math.radians(roll)), math.sin(math.radians(roll))
            o.location = p
            o.rotation_quaternion = Matrix(np.stack([x * c + y * s, y * c - x * s, -z], 1).tolist()).to_quaternion()
            o.keyframe_insert('location', frame=f)
            o.keyframe_insert('rotation_quaternion', frame=f)


# ------------------------------------------------------------ birds: life in the wide pictures
def m_bird():
    m, t = mat('E_fx_bird')                        # E_: counts as painted world, not as a figure
    if t is None:
        return m
    u, v, k = st(t)
    glow(t, t.mix(k, lin('#4b3a70'), lin('#ffd2a0')), 1.0, 1.0)
    return m


# a wing from root to tip: how far out, front edge, back edge (parts of half the span; x is ahead)
WING = np.array([(.05, .13, -.17), (.22, .19, -.13), (.42, .20, -.09), (.62, .15, -.09), (.82, .05, -.12), (1.0, -.10, -.14)])


def bird(P, f, p, fwd, bank, size, a, b):
    """one bird of half span `size`; a, b: how far the inner and the outer part of the wings are raised (radians)"""
    x = nz(fwd)
    y = nz(np.cross(UP, x))
    z = np.cross(x, y)
    y, z = y * math.cos(bank) + z * math.sin(bank), z * math.cos(bank) - y * math.sin(bank)
    to = lambda q: p + size * (q[:, :1] * x + q[:, 1:2] * y + q[:, 2:] * z)
    Q = np.array([(.40, 0, .0), (.12, .055, .02), (-.30, .03, .01), (-.54, .10, 0), (-.54, -.10, 0), (-.30, -.03, .01), (.12, -.055, .02)])
    P.add(f, to(Q), [(0, 1, 2), (0, 2, 5), (0, 5, 6), (2, 3, 4), (2, 4, 5)], np.zeros((7, 2)), 0.)
    w = np.minimum(WING[:, 0], .42)
    o = WING[:, 0] - w
    Y, Z = w * math.cos(a) + o * math.cos(b), w * math.sin(a) + o * math.sin(b)
    for sd in (1, -1):
        L = np.stack([WING[:, 1], sd * Y, Z + .02], 1)
        R = np.stack([WING[:, 2], sd * Y, Z + .02], 1)
        m = L + (R - L) * .20
        n = len(L)
        i = np.arange(n - 1)
        F = np.stack([i, i + 1, i + 1 + n, i + n], 1)
        P.add(f, to(np.concatenate([L, m])), F, np.zeros((2 * n, 2)), .8)          # the front edge catches the sun
        P.add(f, to(np.concatenate([m, R])), F, np.zeros((2 * n, 2)), 0.)


def birds(f0, f1):
    """0 to 4: a small flock crosses the lake behind the two. 9.21: the first great blow rolls over the water and lifts everything that was
    resting there. 36.6 to the end: they come back"""
    P = Pick()
    r = np.random.default_rng(77)

    def fly(pos, t0, t1, size, hz, ph, calm):
        for f in range(max(f0, int(math.ceil(t0 * FPS))), min(f1, int(t1 * FPS)) + 1):
            t = f / FPS
            p, q, n = pos(t), pos(t - .06), pos(t + .06)
            v, acc = (n - q) / .12, (n - 2 * p + q) / .0036
            side = nz(np.cross(UP, nz(v)))
            bank = float(np.clip(-(acc @ side) / 14, -.8, .8))
            k = float(ease((t - t0) / .16) * ease((t1 - t) / .5))                     # never there all at once
            beat = 1 - calm * float(ease((math.sin(.8 * t + ph * 2.1) + .35) / .5))      # now and then it only glides
            w = 2 * np.pi * hz * t + ph
            bird(P, f, p, v * [1, 1, .55], bank, size * k, .16 + .62 * beat * math.sin(w), .02 + .80 * beat * math.sin(w - .9))

    def flock(n, a, b, t0, t1, wide, size, seed):
        r = np.random.default_rng(seed)
        a, b = np.array(a, float), np.array(b, float)
        d = nz(b - a)
        s = nz(np.cross(UP, d))
        for i in range(n):
            rank = (i + 1) // 2
            off = -d * rank * wide * r.uniform(.9, 1.4) + s * (1 if i % 2 else -1) * rank * wide * r.uniform(.45, .8) + UP * r.normal(0, .35 * wide)
            h1, h2, h3 = r.uniform(0, 6.28, 3)
            pos = lambda t, off=off, h1=h1, h2=h2, h3=h3: a + (b - a) * (t - t0) / (t1 - t0) + off + np.array([.35 * math.sin(.9 * t + h1), .4 * math.sin(.7 * t + h2), .45 * math.sin(1.1 * t + h3)])
            fly(pos, t0, t1, size * r.uniform(.88, 1.12), r.uniform(2.5, 3.0), r.uniform(0, 6.28), .85)

    if f0 < 4.4 * FPS:
        flock(9, (15, 21, 5.4), (-33, 27, 8.8), -.35, 4.3, 1.5, .78, 3)
    if f1 > 36.2 * FPS:
        flock(11, (-6, 36, 6.6), (52, 47, 12.5), 36.5, 41.6, 1.6, .86, 5)
    if f1 > 9.2 * FPS and f0 < 16 * FPS:
        c = np.array([27.6, 0, 0.])
        for i in range(34):
            p0 = np.array([c[0] + r.uniform(-34, 22), r.uniform(24, 58), .12])
            t0 = 9.26 + np.linalg.norm(p0 - c) / 95 + r.uniform(0, .30)               # the wave runs over the lake and lifts them one after the other
            away = nz(p0 - c)
            head = nz(away * [1, .55, 0] + [r.uniform(-.5, .5) + (.35 if p0[0] > c[0] else -.35), 0, 0])
            sp, up, h = r.uniform(10, 14), r.uniform(4.2, 7.0), r.uniform(0, 6.28, 2)
            def pos(t, p0=p0, t0=t0, head=head, sp=sp, up=up, h=h):
                a = max(t - t0, 0)
                e = a - (1 - math.exp(-2.6 * a)) / 2.6                                 # gets going within half a second
                return p0 + head * sp * e + UP * (up * (1 - math.exp(-.75 * a)) / .75 + .5 * a) + np.array([.5 * math.sin(1.3 * a + h[0]), 0, .4 * math.sin(1.7 * a + h[1])]) * min(a, 1)
            fly(pos, t0, t0 + 5.2, r.uniform(1.0, 1.35), r.uniform(3.6, 4.6), h[0], .35)
    P.build('birds_fx', m_bird(), moves=True)


def rings_extra():
    """rings on the lake from the big events: (x, y, second, strength)"""
    ready()
    H, M = HERO, MAST
    out = []
    for t, B, b, s in ((7.26, H, 'pelvis', 1.3), (9.22, M, 'pelvis', 1.6), (14.93, H, 'pelvis', 1.9), (16.14, H, 'pelvis', 1.5), (16.76, H, 'pelvis', 1.2), (19.68, H, 'pelvis', 2.0), (22.60, H, 'pelvis', 1.7), (25.52, M, 'pelvis', 2.2), (27.2, M, 'pelvis', 1.9), (29.9, H, 'pelvis', 2.6), (31.56, H, 'pelvis', 1.7)):
        p = B.at(b, t)
        out.append((float(p[0]), float(p[1]), t, s))
    p = cam(35.95)[1]
    out += [(float(p[0]), float(p[1]), 35.95, 1.1), (float(p[0]), float(p[1]), 36.45, .5)]
    return out


def build(f0, f1, only=None):
    ready()
    for n, fn in dict(water=water, aura=aura, stream=stream, lightning=lightning, trails=trails, stars=stars, shock=shock, wings=wings, rush=rush, birds=birds).items():
        if only is None or n in only:
            fn(f0, f1)
    return COL
