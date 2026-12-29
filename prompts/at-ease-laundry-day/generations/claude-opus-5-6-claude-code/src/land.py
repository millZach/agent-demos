"""The valley round Laundry Day: ground, walls, plants, weather and light.

    blender -b -P land.py -- build                     writes /work/atease/land/land.blend
    blender -b land.blend -P land.py -- shot OUT.png state cam [w h samples]

From other scripts:  import land; land.build(); land.weather('sun'); z = land.height(x, y); land.SUN
"""
import math
import os
import sys
import time

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import land_trees as LT
from kit import Nodes, V, euler, srgb
from land_shape import (DH, PATHS, RIVER, SUN, SUN_AZ, SUN_EL, along, base, cover, fbm, gorge, height, noise, opened, parcels, step, terrace_mask, terraced, tint,
                        to_path, village)

ROOT = os.environ.get('ATEASE', '/work/atease')
TEX, OUT = ROOT + '/tex/', ROOT + '/land/'
T0 = time.time()


def say(*a):
    print(f'[land {time.time() - T0:5.1f}s]', *a, flush=True)


# ---- mesh helpers -----------------------------------------------------------------------------------
def mesh(name, P, F, M=None, smooth=False, mats=(), attrs=None):
    """F (n,4), -1 in the last column for triangles."""
    me = bpy.data.meshes.new(name)
    F = np.asarray(F)
    if F.shape[1] == 3:
        F = np.concatenate([F, np.full((len(F), 1), -1)], 1)
    tri = F[:, 3] < 0
    ln = np.where(tri, 3, 4)
    me.vertices.add(len(P))
    me.vertices.foreach_set('co', np.asarray(P, 'f4').ravel())
    idx = F.ravel()[(np.arange(4)[None] < ln[:, None]).ravel()]
    me.loops.add(len(idx))
    me.loops.foreach_set('vertex_index', idx.astype('i4'))
    me.polygons.add(len(F))
    me.polygons.foreach_set('loop_start', np.concatenate([[0], np.cumsum(ln)[:-1]]).astype('i4'))
    if M is not None:
        me.polygons.foreach_set('material_index', np.asarray(M, 'i4'))
    me.polygons.foreach_set('use_smooth', np.full(len(F), smooth))
    for m in mats:
        me.materials.append(m)
    for k, v in (attrs or {}).items():
        v = np.asarray(v, 'f4')
        a = me.attributes.new(k, 'FLOAT' if v.ndim == 1 else 'FLOAT_COLOR' if v.shape[1] == 4 else 'FLOAT_VECTOR', 'POINT')
        a.data.foreach_set('value' if v.ndim == 1 else 'color' if v.shape[1] == 4 else 'vector', v.ravel())
    me.update(calc_edges=True)
    return me


def collection(name, parent=None):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    p = parent or bpy.context.scene.collection
    if c.name not in p.children:
        p.children.link(c)
    return c


def put(col, name, me):
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    return o


def scatter(col, name, kinds, P, rot, scl, idx, tilt=None):
    """Copies of the objects in collection 'kinds' (sorted by name) at points P."""
    n = len(P)
    tl = np.zeros((n, 2)) if tilt is None else tilt
    me = bpy.data.meshes.new(name)
    me.vertices.add(n)
    me.vertices.foreach_set('co', np.asarray(P, 'f4').ravel())
    a = me.attributes.new('rot', 'FLOAT_VECTOR', 'POINT')
    a.data.foreach_set('vector', np.stack([tl[:, 0], tl[:, 1], rot], 1).astype('f4').ravel())
    a = me.attributes.new('scl', 'FLOAT_VECTOR', 'POINT')
    s = np.asarray(scl, 'f4')
    a.data.foreach_set('vector', (np.repeat(s[:, None], 3, 1) if s.ndim == 1 else s).astype('f4').ravel())
    a = me.attributes.new('idx', 'INT', 'POINT')
    a.data.foreach_set('value', np.asarray(idx, 'i4'))
    o = put(col, name, me)
    g = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N = g.nodes
    i, u, c, q = N.new('NodeGroupInput'), N.new('NodeGroupOutput'), N.new('GeometryNodeCollectionInfo'), N.new('GeometryNodeInstanceOnPoints')
    c.inputs['Collection'].default_value = kinds
    c.inputs['Separate Children'].default_value = c.inputs['Reset Children'].default_value = True
    q.inputs['Pick Instance'].default_value = True

    def attr(nm, t):
        k = N.new('GeometryNodeInputNamedAttribute')
        k.data_type = t
        k.inputs[0].default_value = nm
        return next(s for s in k.outputs if s.enabled)
    L = g.links.new
    e = N.new('FunctionNodeEulerToRotation')
    L(attr('rot', 'FLOAT_VECTOR'), e.inputs[0])
    L(i.outputs[0], q.inputs['Points']); L(c.outputs[0], q.inputs['Instance']); L(attr('idx', 'INT'), q.inputs['Instance Index'])
    L(e.outputs[0], q.inputs['Rotation']); L(attr('scl', 'FLOAT_VECTOR'), q.inputs['Scale']); L(q.outputs[0], u.inputs[0])
    md = o.modifiers.new('copies', 'NODES')
    md.node_group = g
    return o


# ---- haze: every material of the land ends in this group ---------------------------------------------
def image(name, path, data=False):
    im = bpy.data.images.get(name)
    if im is None:
        im = bpy.data.images.load(path)
        im.name = name
    im.colorspace_settings.name = 'Non-Color' if data else im.colorspace_settings.name
    return im


def dome_uv(N, d):
    """Direction to picture coordinates: whole turn in u, horizon to zenith in v (square root, so the horizon is finer)."""
    x, y, z = N.xyz(d)
    u = N.math('FRACT', N.math('ADD', N.math('DIVIDE', N.math('ARCTAN2', y, x), 2 * math.pi), 1.))
    e = N.math('DIVIDE', N.math('ARCSINE', N.math('MAXIMUM', z, 0.)), math.pi / 2)
    c = N.new('ShaderNodeCombineXYZ')
    N.put(c.inputs[0], u)
    N.put(c.inputs[1], N.math('MINIMUM', N.math('MAXIMUM', N.math('SQRT', e), .0015), .9985))
    return c.outputs[0]


def haze_group():
    g = bpy.data.node_groups.get('HAZE')
    if g:
        return g
    g = bpy.data.node_groups.new('HAZE', 'ShaderNodeTree')
    g.interface.new_socket('Shader', in_out='INPUT', socket_type='NodeSocketShader')
    g.interface.new_socket('Shader', in_out='OUTPUT', socket_type='NodeSocketShader')

    class M:
        node_tree = g
    N = Nodes(M)
    i, o = N.new('NodeGroupInput'), N.new('NodeGroupOutput')
    geo, lp, cam = N.new('ShaderNodeNewGeometry'), N.new('ShaderNodeLightPath'), N.new('ShaderNodeCameraData')
    val = {}

    def v(name, x):
        n = N.new('ShaderNodeValue')
        n.name = n.label = name
        n.outputs[0].default_value = x
        return n.outputs[0]
    d = cam.outputs['View Distance']
    m = N.new('ShaderNodeVectorMath', operation='SCALE')
    N.put(m.inputs[0], geo.outputs['Incoming']); m.inputs['Scale'].default_value = -1
    look = m.outputs[0]
    P = N.xyz(geo.outputs['Position'])
    # clear air: thins out with height
    zm = N.math('MAXIMUM', N.math('MULTIPLY_ADD', P[2], .5, 6.), -60.)
    dens = N.math('EXPONENT', N.math('MULTIPLY', zm, -1 / 900.))
    t1 = N.math('MULTIPLY', N.math('MULTIPLY', d, dens), v('air', 1 / 9000.))
    # rain: only the part of the way behind the front
    inc = N.xyz(geo.outputs['Incoming'])
    q = N.math('ADD', N.math('MULTIPLY', P[0], -.35), N.math('MULTIPLY', P[1], .9367))
    qi = N.math('ADD', N.math('MULTIPLY', inc[0], -.35), N.math('MULTIPLY', inc[1], .9367))
    qc = N.math('ADD', q, N.math('MULTIPLY', qi, d))
    fr = v('front', 1500.)
    behind = N.math('DIVIDE', N.math('SUBTRACT', q, fr), N.math('MAXIMUM', N.math('SUBTRACT', q, qc), 1.), clamp=True)
    sw = N.noise(look, 9., 3, .55, stretch=(1., 1., .16))
    t2 = N.math('MULTIPLY', N.math('MULTIPLY', N.math('MULTIPLY', d, behind), v('rain', 1 / 1400.)), N.step(sw, .30, .70, .60, 1.40))
    t2 = N.math('MULTIPLY', t2, N.step(d, 130., 520.))                    # close by the rain is real drops
    mv = N.new('ShaderNodeVectorMath', operation='MULTIPLY')
    N.put(mv.inputs[0], geo.outputs['Position']); mv.inputs[1].default_value = (1 / 520., 1 / 520., 1 / 150.)
    mn = N.new('ShaderNodeTexNoise')
    N.put(mn.inputs['Vector'], mv.outputs[0]); mn.inputs['Scale'].default_value = 1.; mn.inputs['Detail'].default_value = 5.; mn.inputs['Roughness'].default_value = .6; mn.inputs['Distortion'].default_value = .8
    t3 = N.math('MULTIPLY', N.math('MULTIPLY', N.step(mn.outputs[0], .50, .74), N.step(d, 240., 800.)), v('mist', 0.))
    t2 = N.math('ADD', t2, t3)
    f = N.math('SUBTRACT', 1., N.math('EXPONENT', N.math('MULTIPLY', N.math('ADD', t1, t2), -1.)))
    f = N.math('MULTIPLY', f, lp.outputs['Is Camera Ray'], clamp=True)
    # colour: the sky low in the same direction, plus sunlit air
    L = N.xyz(look)
    c = N.new('ShaderNodeCombineXYZ')
    N.put(c.inputs[0], L[0]); N.put(c.inputs[1], L[1]); N.put(c.inputs[2], N.math('MAXIMUM', L[2], .035))
    n = N.new('ShaderNodeVectorMath', operation='NORMALIZE')
    N.put(n.inputs[0], c.outputs[0])
    uv = dome_uv(N, n.outputs[0])
    A, B = N.new('ShaderNodeTexImage', extension='REPEAT'), N.new('ShaderNodeTexImage', extension='REPEAT')
    A.name, B.name = 'lowA', 'lowB'
    N.put(A.inputs[0], uv); N.put(B.inputs[0], uv)
    sky = N.mix(v('ab', 0.), A.outputs[0], B.outputs[0])
    own = N.new('ShaderNodeRGB')
    own.name = own.label = 'aircolor'
    own.outputs[0].default_value = (.32, .40, .52, 1)
    part = N.math('DIVIDE', t1, N.math('MAXIMUM', N.math('ADD', t1, t2), 1e-6), clamp=True)
    col = N.mix(N.math('MULTIPLY', part, v('own', .6)), sky, own.outputs[0])
    e = N.new('ShaderNodeEmission')
    N.put(e.inputs[0], col)
    N.put(e.inputs[1], v('sky', 1.))
    mx = N.new('ShaderNodeMixShader')
    N.put(mx.inputs[0], f)
    g.links.new(i.outputs[0], mx.inputs[1]); g.links.new(e.outputs[0], mx.inputs[2]); g.links.new(mx.outputs[0], o.inputs[0])
    return g


def finish(N, shader):
    """Material output through the haze."""
    for m in bpy.data.materials:
        if m.node_tree == N.t:
            m.cycles.emission_sampling = 'NONE'
    h = N.new('ShaderNodeGroup')
    h.node_tree = haze_group()
    N.t.links.new(shader.outputs[0] if hasattr(shader, 'outputs') else shader, h.inputs[0])
    N.out(h)


def shines(m):
    """Does a material give light of its own?"""
    for n in m.node_tree.nodes:
        if n.type == 'EMISSION' and (n.inputs['Strength'].links or n.inputs['Strength'].default_value > 0):
            return True
        if n.type == 'BSDF_PRINCIPLED':
            e = n.inputs['Emission Strength']
            if e.links or e.default_value > 0:
                return True
    return False


def haze_everything():
    """Put the haze behind every other material in the file too (machines, houses). Safe to call twice."""
    g = haze_group()
    for m in bpy.data.materials:
        if not m.node_tree or any(n.type == 'GROUP' and n.node_tree == g for n in m.node_tree.nodes):
            continue
        o = next((n for n in m.node_tree.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output), None)
        if o and o.inputs[0].links:
            h = m.node_tree.nodes.new('ShaderNodeGroup')
            h.node_tree = g
            s = o.inputs[0].links[0].from_socket
            if not shines(m):                                         # the haze is an emission: without this every triangle would be a lamp
                m.cycles.emission_sampling = 'NONE'
            m.node_tree.links.new(s, h.inputs[0])
            m.node_tree.links.new(h.outputs[0], o.inputs[0])


# ---- materials ---------------------------------------------------------------------------------------
def wet(N):
    """One number for the whole land: 0 dry, 1 after the rain."""
    a = N.new('ShaderNodeAttribute', attribute_type='VIEW_LAYER', attribute_name='["land_wet"]')
    return a.outputs['Fac']


def tex(N, name, vec, scale, data=False, box=None):
    m = N.new('ShaderNodeVectorMath', operation='SCALE')
    N.put(m.inputs[0], vec); m.inputs['Scale'].default_value = 1 / scale
    t = N.new('ShaderNodeTexImage')
    t.image = image(name, TEX + name, data)
    if box is not None:
        t.projection, t.projection_blend = 'BOX', box
    N.put(t.inputs[0], m.outputs[0])
    return t.outputs[0]


def gray(N, c):
    n = N.new('ShaderNodeRGBToBW')
    N.put(n.inputs[0], c)
    return n.outputs[0]


def mult(N, c, f):
    n = N.new('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY')
    n.inputs[0].default_value = 1.
    N.put(n.inputs[6], c)
    if isinstance(f, bpy.types.NodeSocket) and f.type != 'RGBA':
        k = N.new('ShaderNodeCombineColor')
        for i in range(3):
            N.put(k.inputs[i], f)
        f = k.outputs[0]
    N.put(n.inputs[7], f)
    return n.outputs[2]


def color(N, name):
    n = N.new('ShaderNodeAttribute', attribute_name=name)
    return n.outputs['Color'], n.outputs['Fac']


def mat_ground():
    m = bpy.data.materials.new('land_ground')
    N = Nodes(m)
    P = N.new('ShaderNodeNewGeometry').outputs['Position']
    dist = N.new('ShaderNodeCameraData').outputs['View Distance']
    tc, _ = color(N, 'tint')
    q = N.new('ShaderNodeAttribute', attribute_name='mask')
    mk, farmed = q.outputs['Color'], q.outputs['Alpha']
    s = N.new('ShaderNodeSeparateColor')
    N.put(s.inputs[0], mk)
    rock, wood, path = s.outputs
    row = N.new('ShaderNodeAttribute', attribute_name='row').outputs['Fac']
    rowk = N.new('ShaderNodeAttribute', attribute_name='rowk').outputs['Fac']
    big, mid, fine = N.noise(P, .035, 5, .6), N.noise(P, .5, 6, .65), N.noise(P, 7., 4, .7)
    # grass and crops
    v = N.math('MULTIPLY', N.step(big, .28, .72, .78, 1.2), N.step(mid, .25, .75, .76, 1.22))
    v = N.math('MULTIPLY', v, N.step(fine, .2, .8, .62, 1.36))
    g = mult(N, tc, v)
    g = N.mix(N.math('MULTIPLY', N.step(N.noise(P, .16, 5, .7), .52, .72), .35), g, srgb(132, 124, 84))        # dry patches
    wave = N.math('SINE', N.math('ADD', N.math('MULTIPLY', row, 2 * math.pi), N.math('MULTIPLY', mid, 2.2)))
    g = N.mix(N.math('MULTIPLY', N.math('MULTIPLY', N.step(wave, -.2, .6), rowk), .62), g, srgb(94, 80, 60))
    # stony grass and rock on the slopes, from the air
    a = tex(N, 'aerial_rocks_02_diff_2k.jpg', P, 62., box=.3)
    b = tex(N, 'aerial_rocks_04_diff_2k.jpg', P, 88., box=.3)
    slope_ = N.mix(N.step(N.noise(P, .006, 4), .42, .58), a, b)
    cl = gray(N, tex(N, 'cliff_side_diff_2k.jpg', P, 13., box=.25))
    ch = gray(N, tex(N, 'cliff_side_diff_2k.jpg', P, 118., box=.25))
    cr = N.mix(N.step(dist, 150, 600), cl, ch)
    crag = mult(N, N.mix(N.step(N.noise(P, .02, 5, .7), .35, .65), srgb(150, 148, 142), srgb(112, 112, 108)), N.step(cr, .03, .42, .28, 1.35))
    lich = N.step(N.noise(P, .11, 6, .7), .50, .66)
    crag = N.mix(N.math('MULTIPLY', lich, .45), crag, srgb(96, 98, 66))
    alp = N.mix(.55, mult(N, slope_, (1.25, 1.2, 1.15, 1)), g)
    far_ = N.step(dist, 260, 900)
    grass = N.mix(N.math('MULTIPLY', far_, N.math('MULTIPLY_ADD', farmed, -.42, .52)), g, alp)
    edge = N.math('MULTIPLY_ADD', N.math('SUBTRACT', gray(N, slope_), .12), 1.4, rock)
    r = N.step(edge, .36, .60)
    col = N.mix(r, grass, crag)
    X = N.xyz(P)
    yard = N.math('MULTIPLY', N.step(N.math('ABSOLUTE', X[0]), 47., 60., 1., 0.), N.step(N.math('ABSOLUTE', N.math('SUBTRACT', X[1], 2.)), 36., 48., 1., 0.))
    yard = N.math('MULTIPLY', yard, N.step(N.noise(P, .11, 6, .65), .40, .52))
    col = N.mix(N.math('MULTIPLY', N.math('MAXIMUM', path, yard), .9), col, tex(N, 'grass_path_2_diff_2k.jpg', P, 3.2))
    w = wet(N)
    col = mult(N, col, N.math('MULTIPLY_ADD', w, -.42, 1.))
    ro = N.math('MULTIPLY_ADD', w, N.math('MULTIPLY_ADD', fine, -.5, -.05), .92)
    pud = N.math('MULTIPLY', N.math('MULTIPLY', N.math('MAXIMUM', path, yard), w), N.step(N.noise(P, .33, 4, .55), .565, .60))       # puddles on trodden ground
    ro = N.math('MULTIPLY_ADD', pud, -.55, ro, clamp=True)
    col = mult(N, col, N.math('MULTIPLY_ADD', pud, -.45, 1.))
    h = N.math('MULTIPLY', N.math('SUBTRACT', 1., N.step(dist, 60, 400)), N.math('ADD', fine, N.math('MULTIPLY', mid, .8)))
    h = N.math('MULTIPLY', h, N.math('SUBTRACT', 1., pud))
    nrm = N.bump(h, .10, .8)
    dsp = N.mix(N.step(dist, 150, 600), tex(N, 'cliff_side_disp_2k.jpg', P, 13., True, .25), tex(N, 'cliff_side_disp_2k.jpg', P, 118., True, .25))
    bd = N.new('ShaderNodeBump')
    N.put(bd.inputs['Height'], gray(N, dsp)); N.put(bd.inputs['Normal'], nrm)
    N.put(bd.inputs['Strength'], N.math('MULTIPLY_ADD', r, .75, .12)); N.put(bd.inputs['Distance'], N.step(dist, 150, 900, 1.2, 16.))
    ro = N.math('MAXIMUM', ro, N.math('MULTIPLY', .74, N.math('SUBTRACT', 1., N.math('MAXIMUM', path, yard))))       # grass never shines like water
    finish(N, N.bsdf(col, ro, 0., bd.outputs[0], Specular_IOR_Level=N.step(dist, 120, 420, .25, .02)))
    return m


def mat_leaf(name, a, b, glow=.45, rough=.55, inst=.35):
    """Leaves: light shines through, every leaf and every tree a little different."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    N = Nodes(m)
    c = N.new('ShaderNodeAttribute', attribute_name='shade').outputs['Fac']
    o = N.new('ShaderNodeObjectInfo').outputs['Random']
    t = N.math('ADD', N.math('MULTIPLY', c, 1 - inst), N.math('MULTIPLY', o, inst))
    col = N.mix(t, a, b)
    w = wet(N)
    col = mult(N, col, N.math('MULTIPLY_ADD', w, -.25, 1.))
    s = N.bsdf(col, N.math('MULTIPLY_ADD', w, -.28, rough), Specular_IOR_Level=.35)
    tr = N.new('ShaderNodeBsdfTranslucent')
    N.put(tr.inputs[0], mult(N, col, (1.08, 1.12, .78, 1)))
    x = N.new('ShaderNodeMixShader')
    x.inputs[0].default_value = glow
    N.t.links.new(s.outputs[0], x.inputs[1]); N.t.links.new(tr.outputs[0], x.inputs[2])
    finish(N, x)
    return m


def mat_bark(name, a, b, scale=9., rings=False):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    N = Nodes(m)
    P = N.new('ShaderNodeTexCoord').outputs['Object']
    n = N.noise(P, scale, 5, .6, stretch=(1, 1, 5.) if rings else (1, 1, .22))
    col = N.mix(N.step(n, .42, .60), a, b)
    col = mult(N, col, N.math('MULTIPLY_ADD', wet(N), -.4, 1.))
    finish(N, N.bsdf(col, .9, 0., N.bump(n, .02, .8), Specular_IOR_Level=.2))
    return m


def mat_stone():
    m = bpy.data.materials.new('land_stone')
    N = Nodes(m)
    P = N.new('ShaderNodeNewGeometry').outputs['Position']
    c = N.new('ShaderNodeAttribute', attribute_name='shade').outputs['Fac']
    n, f = N.noise(P, 2.6, 6, .65), N.noise(P, 19., 4, .6)
    col = N.mix(c, srgb(104, 101, 94), srgb(154, 149, 138))
    col = mult(N, col, N.step(f, .2, .8, .72, 1.2))
    col = N.mix(N.math('MULTIPLY', N.step(n, .50, .66), .7), col, srgb(84, 88, 54))
    col = mult(N, col, N.math('MULTIPLY_ADD', wet(N), -.45, 1.))
    finish(N, N.bsdf(col, N.math('MULTIPLY_ADD', wet(N), -.45, .92), 0., N.bump(f, .02, .7), Specular_IOR_Level=.3))
    return m


def mat_simple(name, col, rough=.85, vary=.25, scale=1.2):
    m = bpy.data.materials.new(name)
    N = Nodes(m)
    P = N.new('ShaderNodeNewGeometry').outputs['Position']
    c = mult(N, col, N.step(N.noise(P, scale, 6, .65), .25, .75, 1 - vary, 1 + vary))
    c = mult(N, c, N.math('MULTIPLY_ADD', wet(N), -.4, 1.))
    finish(N, N.bsdf(c, N.math('MULTIPLY_ADD', wet(N), -.4, rough), Specular_IOR_Level=.3))
    return m


def mat_river():
    m = bpy.data.materials.new('land_river')
    N = Nodes(m)
    P = N.new('ShaderNodeNewGeometry').outputs['Position']
    n = N.noise(P, .55, 7, .68, stretch=(.38, 1.5, 1.))
    f = N.step(N.math('ADD', n, N.math('MULTIPLY', N.noise(P, 4., 5, .7, stretch=(.5, 1.6, 1.)), .30)), .56, .74)
    col = N.mix(f, srgb(74, 92, 88), srgb(226, 232, 230))
    finish(N, N.bsdf(col, N.math('MULTIPLY_ADD', f, .55, .08), 0., N.bump(n, .5, .9)))
    return m


# ---- ground ------------------------------------------------------------------------------------------
C0 = (0., -5.)


def ground(col):
    """One polar sheet, fine near the village, coarse in the mountains."""
    rad = [1.5]
    while rad[-1] < 12500:
        rad.append(rad[-1] + min(max(.75, rad[-1] * .0082), 95))
    rad = np.array(rad)
    fine_, wide = np.radians(np.arange(35, 205, .165)), np.radians(np.arange(205, 395, .36))
    a = np.concatenate([fine_, wide])
    A, R = np.meshgrid(a, rad, indexing='ij')
    X, Y = C0[0] + R * np.cos(A), C0[1] + R * np.sin(A)
    Z = height(X, Y)
    say('heights', X.shape)
    na, nr = X.shape
    # slope from neighbours
    e = np.maximum(R * .004, .7)
    sx, sy = np.gradient(Z, axis=0), np.gradient(Z, axis=1)
    da, dr = np.gradient(np.unwrap(a))[:, None] * R, np.gradient(rad)[None]
    sl = np.hypot(sx / da, sy / dr)
    c = cover(X, Y, Z, sl)
    T = tint(X, Y, c)
    kind = c['kind']
    rowk = np.where(kind == 3, 1., np.where(kind == 5, .8, np.where(kind == 1, .16, np.where(kind == 2, .22, 0)))) * c['farm'] * np.where(c['d'] > 8, 1, 0) * (1 - step(R, 260, 700))
    w = np.where(kind == 1, 3.6, np.where(kind == 2, 2.8, .85))
    row = np.where(c['r'] < 460, c['d'], X * .96 + Y * .28) / w
    P = np.stack([X, Y, Z], -1).reshape(-1, 3)
    i = np.arange(na)[:, None] * nr + np.arange(nr - 1)[None]
    j = (np.arange(na)[:, None] + 1) % na * nr + np.arange(nr - 1)[None]
    F = np.stack([i, i + 1, j + 1, j], -1).reshape(-1, 4)
    F = np.concatenate([F, np.stack([np.full(na, len(P)), np.arange(na) * nr, (np.arange(na) + 1) % na * nr, np.full(na, -1)], 1)])
    P = np.concatenate([P, [[C0[0], C0[1], 0]]])
    pad = lambda v: np.concatenate([v.reshape(len(P) - 1, -1), v.reshape(len(P) - 1, -1)[:1]])
    mask = np.stack([c['rock'], c['wood'], c['path'], c['farm']], -1)
    me = mesh('land_ground', P, F, None, True, [mat_ground()], dict(tint=pad(np.concatenate([T, np.ones(T.shape[:2] + (1,))], -1)), mask=pad(mask), row=pad(row)[:, 0], rowk=pad(rowk)[:, 0]))
    ob = put(col, 'land_ground', me)
    say('ground', len(F) * 2, 'triangles')
    return ob


# ---- walls ---------------------------------------------------------------------------------------------
def contour(f, x0, x1, y0, y1, h, levels):
    """Short pieces (n,2,2) of the lines f = level on a grid with step h."""
    xs, ys = np.arange(x0, x1 + h, h), np.arange(y0, y1 + h, h)
    X, Y = np.meshgrid(xs, ys, indexing='ij')
    G = f(X, Y)
    out, lev = [], []
    for L in levels:
        D = G - L
        s = D > 0
        a, b, c, d = s[:-1, :-1], s[1:, :-1], s[1:, 1:], s[:-1, 1:]
        k = a * 1 + b * 2 + c * 4 + d * 8
        I, J = np.nonzero((k > 0) & (k < 15))
        if not len(I):
            continue
        kk = k[I, J]
        p = lambda i0, j0, i1, j1: (lambda t: np.stack([xs[i0] + (xs[np.minimum(i1, len(xs) - 1)] - xs[i0]) * t, ys[j0] + (ys[np.minimum(j1, len(ys) - 1)] - ys[j0]) * t], -1))(np.clip(-D[i0, j0] / np.where(np.abs(D[i1, j1] - D[i0, j0]) < 1e-9, 1e-9, D[i1, j1] - D[i0, j0]), 0, 1))
        e = [p(I, J, I + 1, J), p(I + 1, J, I + 1, J + 1), p(I, J + 1, I + 1, J + 1), p(I, J, I, J + 1)]
        T = {1: (3, 0), 2: (0, 1), 3: (3, 1), 4: (1, 2), 5: (3, 0), 6: (0, 2), 7: (3, 2), 8: (2, 3), 9: (2, 0), 10: (0, 1), 11: (2, 1), 12: (1, 3), 13: (1, 0), 14: (0, 3)}
        for key, (u, v) in T.items():
            m = kk == key
            if m.any():
                out.append(np.stack([e[u][m], e[v][m]], 1)); lev.append(np.full(m.sum(), L))
    return np.concatenate(out), np.concatenate(lev)


def chain(S, tol=.05):
    """Join short pieces into long lines."""
    key = lambda p: (int(round(p[0] / tol)), int(round(p[1] / tol)))
    ends = {}
    for n, s in enumerate(S):
        for q in (0, 1):
            ends.setdefault(key(s[q]), []).append((n, q))
    used = np.zeros(len(S), bool)
    lines = []
    for n in range(len(S)):
        if used[n]:
            continue
        used[n] = True
        L = [S[n][0], S[n][1]]
        for back in (False, True):
            while True:
                p = L[0] if back else L[-1]
                nx = [(m, q) for m, q in ends.get(key(p), []) if not used[m]]
                if not nx:
                    break
                m, q = nx[0]
                used[m] = True
                L.insert(0, S[m][1 - q]) if back else L.append(S[m][1 - q])
        lines.append(np.array(L))
    return lines


def resample(L, st):
    d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(L, axis=0).T))])
    n = int(d[-1] / st)
    if n < 1:
        return None
    t = np.linspace(0, d[-1], n + 1)
    return np.stack([np.interp(t, d, L[:, 0]), np.interp(t, d, L[:, 1])], 1)


def rough_stone(rng, size, n=3):
    """A field stone: a cube pushed towards a ball, with flat chipped faces."""
    g = np.linspace(-1, 1, n)
    U, W = np.meshgrid(g, g, indexing='ij')
    P, F, k = [], [], 0
    for ax in range(3):
        for s in (-1, 1):
            Q = np.zeros((n, n, 3))
            Q[..., ax], Q[..., (ax + 1) % 3], Q[..., (ax + 2) % 3] = s, U * s, W
            P.append(Q.reshape(-1, 3))
            i = (np.arange(n - 1)[:, None] * n + np.arange(n - 1)[None]).ravel() + k
            F.append(np.stack([i, i + n, i + n + 1, i + 1], 1)); k += n * n
    P = np.concatenate(P)
    P = P / (np.abs(P) ** 5).sum(1, keepdims=True) ** (1 / 5.)
    d = rng.normal(0, 1, (5, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True)
    for v in d:
        c = rng.uniform(.66, .95)
        q = P @ v
        P = P - np.maximum(q - c, 0)[:, None] * v
    return P * np.asarray(size) / 2, np.concatenate(F)


def wall_piece(seed, L=2.0, H=1.5, W=.55, cope=False):
    """Two metres of dry stone wall, along x, outer face to -Y, standing on z = 0."""
    rng = np.random.default_rng(seed)
    PP, FF, CC, k = [], [], [], 0
    z = -.25
    while z < H - .06:
        h = rng.uniform(.13, .27) * (1.15 - .3 * max(z, 0) / H)
        x = -L / 2 - rng.uniform(0, .2)
        while x < L / 2:
            w = rng.uniform(.20, .62)
            for side in ((-1,) if not cope else (-1, 1)):
                P, F = rough_stone(rng, (w * 1.02, rng.uniform(.24, .36), h * 1.03))
                a = rng.normal(0, .05, 3)
                P = P @ euler(*np.degrees(a)).T + [x + w / 2, side * (W / 2 - .13 - .05 * z / H) + rng.normal(0, .018), z + h / 2]
                PP.append(P); FF.append(F + k); CC.append(np.full(len(P), rng.uniform(0, 1))); k += len(P)
            x += w
        z += h
    x = -L / 2
    while x < L / 2:                                                # cap stones
        w = rng.uniform(.10, .2) if cope else rng.uniform(.3, .6)
        P, F = rough_stone(rng, (w, W * rng.uniform(.95, 1.15), rng.uniform(.22, .32) if cope else rng.uniform(.10, .16)))
        P = P @ euler(rng.normal(0, 4), rng.normal(0, 6), rng.normal(0, 5)).T + [x + w / 2, 0, H + (.08 if cope else .0)]
        PP.append(P); FF.append(F + k); CC.append(np.full(len(P), rng.uniform(0, 1))); k += len(P)
        x += w
    return np.concatenate(PP), np.concatenate(FF), np.concatenate(CC)


def walls(col, kit_):
    """Retaining walls on every terrace edge, free walls between fields. Returns the wall lines for planting."""
    st = mat_stone()
    ks = collection('LAND_kit_wall', kit_)
    for s in range(8):
        P, F, C = wall_piece(s, H=DH + .05)
        put(ks, f'wall_{s:02d}', mesh(f'wall_{s:02d}', P, F, None, True, [st], dict(shade=C)))
    for s in range(6):
        P, F, C = wall_piece(50 + s, H=1.05, W=.6, cope=True)
        put(ks, f'wall_{8 + s:02d}', mesh(f'wall_{8 + s:02d}', P, F, None, True, [st], dict(shade=C)))
    for o in ks.objects:
        o.data.set_sharp_from_angle(angle=math.radians(40))
    R = 430.
    f = lambda x, y: base(x, y)
    S, lev = contour(f, -R, R, -34, R, 1.5, DH * np.arange(1, 170))
    pos, rot, scl, idx = [], [], [], []
    rng = np.random.default_rng(8)
    lines = []
    for L in np.unique(lev):
        for q in chain(S[lev == L], .02):
            q = resample(q, 2.0)
            if q is None or len(q) < 4:
                continue
            q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
            c, d = (q[:-1] + q[1:]) / 2, np.diff(q, axis=0)
            ln = np.hypot(*d.T)
            m = (terrace_mask(*c.T) > .6) & (np.hypot(*c.T) < R) & (to_path(*c.T) > 2.2) & (ln > .3)
            e = 1.0
            gx, gy = base(c[:, 0] + e, c[:, 1]) - base(c[:, 0] - e, c[:, 1]), base(c[:, 0], c[:, 1] + e) - base(c[:, 0], c[:, 1] - e)
            g = np.stack([gx, gy], 1); g /= np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)
            o = c - g * .18                                            # face just in front of the earth step
            a = np.arctan2(d[:, 1], d[:, 0])
            a = np.where((-np.sin(a) * g[:, 0] + np.cos(a) * g[:, 1]) < 0, a + np.pi, a)   # local +Y uphill
            low = height(*(c - g * .9).T)
            zt = L + .06
            hgt = np.clip(zt - low, .5, 2.2)
            m &= hgt > .55
            pos.append(np.column_stack([o, zt - hgt])[m]); rot.append(a[m]); idx.append(rng.integers(0, 8, m.sum()))
            scl.append(np.stack([ln * 1.02 / 2.0, np.ones(len(ln)), hgt / (DH + .05)], 1)[m])
            lines.append(q)
    n1 = sum(map(len, pos))
    # free standing walls along the sides of some fields
    def side(x, y):
        return parcels(x, y)
    g = np.random.default_rng(5)
    for q in fence_lines():
        q = resample(q, 2.0)
        if q is None:
            continue
        c, d = (q[:-1] + q[1:]) / 2, np.diff(q, axis=0)
        z0, z1 = height(*q[:-1].T), height(*q[1:].T)
        ln = np.hypot(*d.T)
        m = np.abs(z1 - z0) < 1.1
        m &= g.uniform(0, 1, len(c)) > .03
        pos.append(np.column_stack([c, np.minimum(z0, z1) - .05 + np.abs(z1 - z0) * .3])[m]); rot.append(np.arctan2(d[:, 1], d[:, 0])[m]); idx.append(8 + g.integers(0, 6, m.sum()))
        scl.append(np.stack([ln * 1.02 / 2.0, np.ones(len(ln)), np.ones(len(ln)) * g.uniform(.9, 1.1)], 1)[m])
    scatter(col, 'land_walls', ks, np.concatenate(pos), np.concatenate(rot), np.concatenate(scl), np.concatenate(idx))
    say('walls', n1, 'terrace pieces,', sum(map(len, pos)) - n1, 'free pieces')


def fence_lines():
    """Lines between fields that run up and down the slope and along lanes."""
    out = []
    rng = np.random.default_rng(77)
    for L in PATHS[:3]:                                             # beside the lanes
        q = resample(L[:5], 3.)
        d = np.gradient(q, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True)
        for s in (-1, 1):
            w = q + np.stack([-d[:, 1], d[:, 0]], 1) * 3.0 * s
            k = village(*w.T) > 3
            if k.sum() > 4:
                out.append(w[k])
    return out


# ---- plants -----------------------------------------------------------------------------------------------
def leafmat(kind):
    A = dict(sycamore=((56, 76, 36), (90, 108, 54)), ash=((70, 90, 44), (106, 122, 66)), birch=((82, 102, 50), (120, 132, 74)), apple=((70, 88, 46), (108, 120, 70)),
             poplar=((64, 82, 38), (104, 114, 56)), spruce=((30, 42, 26), (52, 64, 38)), larch=((74, 90, 46), (112, 120, 66)), bush=((62, 80, 42), (102, 114, 62)))[kind]
    return mat_leaf('leaf_' + kind, srgb(*A[0]), srgb(*A[1]), .22 if kind == 'spruce' else .42)


def barkmat(kind):
    if kind == 'birch':
        return mat_bark('bark_birch', srgb(196, 192, 182), srgb(62, 58, 52), 5., True)
    if kind in ('spruce', 'larch'):
        return mat_bark('bark_pine', srgb(86, 74, 64), srgb(54, 46, 40))
    return mat_bark('bark', srgb(104, 98, 86), srgb(62, 58, 50))


def plant_kits(kit_):
    """Collections of trees: near (all leaves), mid, far. Object names sort in the order used by TREE."""
    K = {}
    for lod, nm in enumerate(('near', 'mid', 'far')):
        c = collection('LAND_kit_trees_' + nm, kit_)
        n = 0
        for kind, seeds in TREES[lod]:
            for s in seeds:
                m = LT.conifer(kind, s, lod) if kind in ('spruce', 'larch') else LT.bush(s, min(lod, 1), 2.2) if kind == 'bush' else LT.broadleaf(kind, s, lod)
                P, F, M, C = m.get()
                put(c, f'{nm}_{n:02d}_{kind}', mesh(f'{nm}_{kind}_{s}', P, F, M, lod > 0 and False, [barkmat(kind), leafmat(kind)], dict(shade=C)))
                K.setdefault((lod, kind), []).append(n)
                n += 1
        K[lod] = c
    c = collection('LAND_kit_grass', kit_)
    blade = lambda nm, a, b: mat_leaf(nm, srgb(*a), srgb(*b), .4, .6, .5)
    sets = [('meadow', blade('grass_meadow', (82, 98, 44), (142, 146, 82))), ('short', blade('grass_short', (90, 104, 50), (136, 142, 80))), ('barley', blade('grass_barley', (132, 128, 82), (172, 162, 116))),
            ('rough', blade('grass_rough', (92, 98, 52), (164, 152, 100)))]
    ear, flower = blade('ear', (168, 150, 98), (190, 172, 122)), blade('flower', (216, 214, 200), (214, 200, 120))
    n = 0
    for kind, m in sets:
        for s in range(4):
            P, F, M, C = LT.tuft(s, kind).get()
            put(c, f'grass_{n:02d}_{kind}', mesh(f'grass_{kind}_{s}', P, F, M, False, [m, m, ear if kind == 'barley' else flower], dict(shade=C)))
            K.setdefault(('grass', kind), []).append(n)
            n += 1
    K['grass'] = c
    return K


TREES = [[('sycamore', (1, 2)), ('ash', (3, 4)), ('birch', (5, 6)), ('apple', (7, 8, 9)), ('poplar', (10,)), ('spruce', (11, 12)), ('larch', (13,)), ('bush', (14, 15, 16))],
         [('sycamore', (1, 2)), ('ash', (3, 4)), ('birch', (5, 6)), ('apple', (7, 8)), ('poplar', (10,)), ('spruce', (11, 12, 21)), ('larch', (13, 22)), ('bush', (14, 15))],
         [('sycamore', (1, 2)), ('ash', (3,)), ('birch', (5,)), ('poplar', (10,)), ('spruce', (11, 12, 21, 23)), ('larch', (13, 22))]]
CAMS = {'wide': ((16, -47.84, 27.9), (-.64, 0, 9.5), 18.2), 't0': ((6.1, -1.5, 8.28), (4.9, -.6, 8.53), 39.), 't4': ((-3.7, -9.9, 11.3), (-12.1, 0, 9.16), 43.), 't17': ((4.57, -11.06, 10.9), (-.4, -7.63, 11.63), 34.7), 't23': ((-14.8, -29.5, 12.4), (-18, -26, 12.86), 72.),
        't26': ((-9.5, -24.3, 14.9), (-5.45, -3.3, 13.8), 20.), 't38': ((-6.8, -10.3, 12.1), (-3.7, 1.55, 10.8), 16.1), 't41': ((-2.18, -.95, 9.76), (-1.8, .3, 9.52), 70.), 't50': ((6., 3.2, 10.94), (-2.4, -.6, 8.78), 34.), 't51': ((4., 9.46, 11.96), (-1, .8, 10.1), 57.),
        'far': ((-160, -420, 150), (0, 60, 10), 28.), 'up': ((60, -210, 90), (0, 300, 20), 24.), 'left': ((0, -20, 14), (-60, -8, 12), 20.), 'right': ((0, -20, 14), (60, 10, 14), 20.), 'back': ((0, 10, 14), (-6, -60, 6), 20.),
        'field': ((-62, 52, 3.4), (-90, 110, 6), 28.), 'wall': ((-66, 62, 3.6), (-84, 84, 6.), 35.), 'rim': ((-30, -44, 5), (-90, -62, -22), 22.), 'top': ((0, 0, 900), (0, 1, 0), 24.), 'low': ((-6, -58, 12), (-1, 0, 12.5), 26.), 'catch': ((-17.4, -27.2, 12.7), (-28, -6, 26), 24.), 'west': ((13.5, 6.1, 22.3), (-60, 14, 24), 20.), 'peak': ((-6, -58, 12), (60, 160, 42), 75.), 'hill': ((-6, -58, 12), (-62, 160, 32), 75.), 'gorge': ((-30, -44, 5), (-90, -62, -22), 22.),
        'tree': ((-62, 52, 3.4), (-74, 74, 8.), 50.)}


def plants(col, kit_):
    K = plant_kits(kit_)
    say('plant kits')
    rng = np.random.default_rng(21)
    pts = {0: [], 1: [], 2: []}

    def add(lod, kind, xy, s=None):
        if not len(xy):
            return
        if lod == 2 and (2, kind) not in K:
            kind = 'sycamore'
        ids = np.array(K[lod, kind])
        z = height(*xy.T) - .05
        pts[lod].append((np.column_stack([xy, z]), rng.uniform(0, 6.28, len(xy)), rng.uniform(.72, 1.18, len(xy)) if s is None else s, ids[rng.integers(0, len(ids), len(xy))]))

    cams = np.array([[16, -47.8], [16.4, -46], [15.3, -41.3], [11, -42.4], [12.2, -29.8], [4.8, -31.8], [-14.8, -29.5], [-9.5, -24]])

    def clear(xy, r=11., rect=2.5):
        """Not in the village, not on lanes or walls, not in front of the camera."""
        d = village(*xy.T)
        m = (d > rect) & (to_path(*xy.T) > 2.6)
        for c in cams:
            m &= np.hypot(*(xy - c).T) > r
        # the wedge between the gorge rim and the wide camera stays free
        m &= ~((xy[:, 1] < -30) & (np.abs(xy[:, 0]) < 60) & (xy[:, 1] > -52))
        return m

    def thin(xy, gap):
        """Keep a minimum distance."""
        g = {}
        keep = np.zeros(len(xy), bool)
        for i, (a, b) in enumerate(xy):
            k = (int(a // gap), int(b // gap))
            if all(math.hypot(a - xy[j][0], b - xy[j][1]) >= gap for u in (-1, 0, 1) for v in (-1, 0, 1) for j in g.get((k[0] + u, k[1] + v), ())):
                keep[i] = True
                g.setdefault(k, []).append(i)
        return xy[keep]
    # 1. round the village: clumps, thick
    q = rng.uniform((-150, -36), (150, 160), (2600, 2))
    q = q[clear(q)]
    d = village(*q.T)
    want = np.exp(-d / 48.) * step(noise(q[:, 0] / 26, q[:, 1] / 26, 301), -.10, .35) * 1.0
    # keep the view along the valley open in the middle
    a = np.degrees(np.arctan2(q[:, 1] + 42, q[:, 0] - 6))
    want *= np.where((a > 66) & (a < 140) & (d > 9), np.where((a > 84) & (a < 124), .10, .24), .75)
    a_ = np.degrees(np.arctan2(q[:, 1], q[:, 0])) % 360
    want *= (1 - .75 * opened(*q.T))
    sunny = (a_ > 148) & (a_ < 186) & (d < 62)                          # low things only where the evening sun comes in
    want *= np.where(sunny, .35, 1.)
    q = q[rng.uniform(0, 1, len(q)) < want]
    q = thin(q, 6.5)
    kinds = np.array(['sycamore', 'ash', 'birch', 'apple', 'poplar', 'spruce', 'larch'])
    k = kinds[rng.choice(7, len(q), p=[.27, .20, .20, .15, .04, .08, .06])]
    a_, d = np.degrees(np.arctan2(q[:, 1], q[:, 0])) % 360, village(*q.T)
    k = np.where((a_ > 148) & (a_ < 186) & (d < 62), 'apple', k)
    low = (a_ > 45) & (a_ < 140) & (d < 90)                           # behind the machines: small and light ones
    k = np.where(low & (rng.uniform(0, 1, len(q)) < .75), np.array(['apple', 'birch', 'bush'])[rng.integers(0, 3, len(q))], k)
    for t in np.unique(k):
        add(0, t, q[k == t])
    say('trees near the village', len(q))
    # 2. orchards in rows
    for cx, cy, ang, nx, ny in ((72, 74, .5, 7, 6), (-86, 44, 2.5, 7, 5), (-30, 78, .1, 6, 4), (112, 30, 1.2, 6, 5)):
        u, v = np.meshgrid(np.arange(nx) * 6.4, np.arange(ny) * 6.4, indexing='ij')
        u, v = u.ravel() - nx * 3.2, v.ravel() - ny * 3.2
        o = np.stack([cx + u * math.cos(ang) - v * math.sin(ang), cy + u * math.sin(ang) + v * math.cos(ang)], 1) + rng.normal(0, .35, (len(u), 2))
        o = o[clear(o) & (rng.uniform(0, 1, len(o)) > .08)]
        add(0, 'apple', o, rng.uniform(.8, 1.1, len(o)))
    # 3. hedges and single trees between fields
    q = rng.uniform((-620, -30), (620, 640), (260000, 2))
    r = np.hypot(*q.T)
    n, kd, sd = parcels(*q.T)
    hedge = ((n >> np.uint32(5)) % np.uint32(10)) < 7
    m = (sd < 1.0) & hedge & (r < 620) & clear(q, 14)
    h = thin(q[m], 1.35)
    r = np.hypot(*h.T)
    add(0, 'bush', h[r < 190], rng.uniform(.6, 1.25, (r < 190).sum()))
    add(1, 'bush', h[r >= 190], rng.uniform(.7, 1.4, (r >= 190).sum()))
    say('hedge bushes', len(h))
    t = thin(h[rng.uniform(0, 1, len(h)) < .055], 14.)
    k = np.array(['ash', 'sycamore', 'birch', 'larch'])[rng.choice(4, len(t), p=[.42, .32, .2, .06])]
    r = np.hypot(*t.T)
    for kk in np.unique(k):
        add(0, kk, t[(k == kk) & (r < 150)]); add(1, kk, t[(k == kk) & (r >= 150)])
    # hedges and field trees on the far slopes
    for r0, r1, cnt, wd in ((620, 1500, 420000, 2.6), (1500, 3000, 700000, 3.4)):
        a, rr = rng.uniform(math.radians(-40), math.radians(215), cnt), np.sqrt(rng.uniform(r0 ** 2, r1 ** 2, cnt))
        q = np.stack([rr * np.cos(a), rr * np.sin(a)], 1)
        n, kd, sd = parcels(*q.T, B=np.zeros(cnt))
        q = q[(sd < wd) & (((n >> np.uint32(5)) % np.uint32(10)) < 8)]
        g_ = np.floor(q / (4.2 if r1 < 1600 else 6.)).astype(np.int64)
        q = q[np.sort(np.unique(g_[:, 0] * 4000037 + g_[:, 1], return_index=True)[1])]
        z = height(*q.T)
        sl = np.hypot(height(q[:, 0] + 6, q[:, 1]) - z, height(q[:, 0], q[:, 1] + 6) - z) / 6
        c = cover(q[:, 0], q[:, 1], z, sl)
        q = q[(c['farm'] > .5) & (c['rock'] < .3)]
        big = rng.uniform(0, 1, len(q)) < .07
        k = np.array(['sycamore', 'ash'])[rng.integers(0, 2, len(q))]
        for kk in ('sycamore', 'ash'):
            m = k == kk
            add(2, kk, q[m], np.where(big[m], rng.uniform(.7, 1.1, m.sum()), rng.uniform(.22, .42, m.sum())))
        say('far hedges', r0, r1, len(q))
    # 4. the far rim of the gorge and both its ends
    q = rng.uniform((-420, -130), (420, -44), (9000, 2))
    z = height(*q.T)
    gd = gorge(*q.T)[3]
    m = (gd > 17) & (gd < 60) & (z > -6) & clear(q, 14) & (q[:, 1] < np.where(np.abs(q[:, 0]) < 62, -74, 0)) & (noise(q[:, 0] / 22, q[:, 1] / 22, 311) > -.25)
    q = thin(q[m], 5.)
    k = np.array(['birch', 'spruce', 'ash', 'larch', 'bush'])[rng.choice(5, len(q), p=[.28, .30, .14, .12, .16])]
    r = np.hypot(*q.T)
    for kk in np.unique(k):
        add(0, kk, q[(k == kk) & (r < 130)]); add(1, kk, q[(k == kk) & (r >= 130)])
    # green on the ledges of the gorge
    q = np.column_stack([rng.uniform(-300, 300, 5000), rng.uniform(-110, -20, 5000)])
    gd, z = gorge(*q.T)[3], height(*q.T)
    m = (gd > 8.5) & (gd < 19) & (z > -42) & (np.hypot(height(q[:, 0] + .5, q[:, 1]) - z, height(q[:, 0], q[:, 1] + .5) - z) < .7) & (noise(q[:, 0] / 9, q[:, 1] / 9, 313) > -.1)
    q = thin(q[m], 1.6)
    add(0, 'bush', q, rng.uniform(.25, .75, len(q)))
    say('gorge bushes', len(q))
    # 5. woods on the slopes
    for lod, r0, r1, gap, cnt in ((0, 70, 170, 5.4, 9000), (1, 170, 620, 5.6, 60000), (2, 620, 1700, 7.4, 190000), (2, 1700, 3900, 11.5, 420000)):
        a = rng.uniform(0, 2 * np.pi, cnt)
        rr = np.sqrt(rng.uniform(r0 ** 2, r1 ** 2, cnt))
        q = np.stack([rr * np.cos(a), rr * np.sin(a)], 1)
        g = np.floor(q / gap).astype(np.int64)                         # at most one tree per cell, jittered
        _, u = np.unique(g[:, 0] * 4000037 + g[:, 1], return_index=True)
        q = q[np.sort(u)]
        z = height(*q.T)
        e = np.where(rr.max() > 1700, 8., 3.)
        sl = np.hypot(height(q[:, 0] + e, q[:, 1]) - z, height(q[:, 0], q[:, 1] + e) - z) / e
        c = cover(q[:, 0], q[:, 1], z, sl)
        m = (rng.uniform(0, 1, len(q)) < c['wood'] * .93 + .012 * (c['farm'] < .5)) & (c['rock'] < .5) & (c['g'] > 19) & clear(q, 14)
        q, over = q[m], c['over'][m]
        f = step(over + 90 * noise(q[:, 0] / 120, q[:, 1] / 120, 321), 60, 330)      # broad leaves below, conifers above
        u = rng.uniform(0, 1, len(q))
        k = np.where(u < f * .80 + .14, np.where(rng.uniform(0, 1, len(q)) < .22 + .25 * f, 'larch', 'spruce'), np.array(['sycamore', 'ash', 'birch'])[rng.integers(0, 3, len(q))])
        for kk in np.unique(k):
            add(lod, kk, q[k == kk], rng.uniform(.6, 1.15, (k == kk).sum()) * (1.12 if r1 > 1700 else 1.))
        say('wood', r0, r1, len(q))
    for lod in pts:
        P, R, S, I = (np.concatenate(v) for v in zip(*pts[lod]))
        tl = rng.normal(0, .035, (len(P), 2))
        w = S[:, None] * np.column_stack([rng.uniform(.88, 1.12, len(P)), rng.uniform(.88, 1.12, len(P)), np.ones(len(P))])
        scatter(col, ('land_trees_near', 'land_trees_mid', 'land_trees_far')[lod], K[lod], P, R, w, I, tl)
        say(('near', 'mid', 'far')[lod], len(P))
    # 6. grass: dense by the village, thinning out with distance
    q = rng.uniform((-215, -78), (215, 235), (560000, 2))
    r = np.hypot(q[:, 0], q[:, 1] + 10)
    q = q[rng.uniform(0, 1, len(q)) < 1.25 * np.exp(-np.maximum(r - 75, 0) / 62)]
    z = height(*q.T)
    e = .5
    gx, gy = height(q[:, 0] + e, q[:, 1]) - height(q[:, 0] - e, q[:, 1]), height(q[:, 0], q[:, 1] + e) - height(q[:, 0], q[:, 1] - e)
    sl = np.hypot(gx, gy) / (2 * e)
    c = cover(q[:, 0], q[:, 1], z, sl)
    m = (c['d'] > 1.2) & (sl < .75) & (c['path'] < .3) & (c['g'] > 8) & (c['kind'] != 5) & (c['wood'] < .8) & ~((c['kind'] == 3) & (c['farm'] > .5) & (c['d'] > 8))
    q, z, sl, gx, gy = q[m], z[m], sl[m], gx[m], gy[m]
    kd, fm, d = c['kind'][m], c['farm'][m], c['d'][m]
    kind = np.where(fm < .5, 'rough', np.array(['meadow', 'short', 'barley', 'short', 'short', 'rough', 'meadow'])[kd])
    kind = np.where(d < 7, np.where(rng.uniform(0, 1, len(q)) < .3, 'meadow', 'short'), kind)
    kind = np.where((rng.uniform(0, 1, len(q)) < .10) | (parcels(*q.T)[2] < 1.4), 'rough', kind)
    I = np.zeros(len(q), int)
    for g in ('meadow', 'short', 'barley', 'rough'):
        w = kind == g
        I[w] = np.array(K['grass', g])[rng.integers(0, 4, w.sum())]
    s = rng.uniform(.75, 1.35, len(q)) * (1 + .5 * step(np.hypot(*q.T), 90, 200))
    tl = np.stack([np.arctan(gy / (2 * e)), -np.arctan(gx / (2 * e))], 1) * .8
    scatter(col, 'land_grass', K['grass'], np.column_stack([q, z]), np.zeros(len(q)) + rng.uniform(0, 6.28, len(q)) * (sl < .12), s, I, tl)
    say('grass', len(q))


# ---- farms, river -------------------------------------------------------------------------------------------
def farms(col, kit_):
    c = collection('LAND_kit_farm', kit_)
    st, sl, wd, dk = bpy.data.materials['land_stone'], mat_simple('land_slate', srgb(88, 90, 92), .7, .3, 2.), mat_simple('land_wood', srgb(104, 92, 78), .85), mat_simple('land_dark', srgb(34, 33, 32), .5)
    rng = np.random.default_rng(3)
    for k, (w, d, h) in enumerate(((10, 6.5, 5.4), (8, 6, 4.2), (13, 7, 3.6))):
        P, F, M, n = [], [], [], 0

        def add(p, f, m):
            nonlocal n
            p = np.asarray(p, float)
            P.append(p); F.append([[i + n if i >= 0 else -1 for i in (list(q) + [-1])[:4]] for q in f]); M.extend([m] * len(f)); n += len(p)

        def box(c_, s, m, R=np.eye(3)):
            q = np.array([[a, b, e] for a in (-.5, .5) for b in (-.5, .5) for e in (-.5, .5)]) * s @ np.asarray(R).T + c_
            add(q, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], m)
        r = 2.4 + .2 * k
        box((0, 0, h / 2 - .5), (w, d, h + 1), 0)
        for s in (-1, 1):
            add([(s * w / 2, -d / 2, h), (s * w / 2, d / 2, h), (s * w / 2, 0, h + r)], [(0, 1, 2) if s > 0 else (1, 0, 2)], 0)
            t = math.atan2(r, d / 2)
            box((0, s * (d / 4 + .16), h + r / 2 - .02), (w + .6, math.hypot(r, d / 2) + .5, .16), 1, euler(-s * math.degrees(t), 0, 0))
        for s in (-1, 1):
            for i in range(3):
                for z in ((1.4, 3.9) if h > 5 else (1.4,)):
                    x = (i - 1) * w * .3
                    box((x, s * d / 2, z), (.85, .10, 1.1), 3)
                    for q in (-1, 1):
                        box((x + q * .66, s * (d / 2 + .04), z), (.40, .06, 1.15), 2)
        box((w * .15, -d / 2, 1.0), (1.0, .12, 2.0), 2)
        box((w * .34, 0, h + r + .3), (.7, .7, 1.5), 0)
        if k == 2:
            box((-w / 2 - 1.6, 0, 1.3), (3.2, d * .8, 2.6), 2)
        me = mesh(f'farm_{k}', np.concatenate(P), np.concatenate([np.array(f) for f in F]), M, False, [st, sl, wd, dk])
        put(c, f'farm_{k}', me)
    S = [(-150, 170), (-128, 176), (120, 205), (140, 196), (38, 330), (60, 322), (-90, 420), (-210, 120), (-60, 640), (-85, 655), (120, 700), (-10, 1010), (30, 1020), (210, 1250), (-110, 1450), (90, 1780), (-180, 1900), (150, 2350), (-20, 2600),
         (250, 150), (262, 138), (-320, 210), (320, 60), (-700, 130), (-760, 90), (-1250, 180), (-1700, 60)]
    X = np.array(S, float)
    sc = np.ones(len(X))
    z = np.minimum.reduce([height(X[:, 0] + a, X[:, 1] + b) for a, b in ((0, 0), (4, 0), (-4, 0), (0, 3), (0, -3))])
    scatter(col, 'land_farms', c, np.column_stack([X, z + .3]), rng.uniform(-.5, .5, len(X)) + (rng.integers(0, 2, len(X)) * math.pi / 2), sc, np.arange(len(X)) % 3)


def river(col):
    x = np.arange(-1400, 1400, 3.)
    _, yc, zr, _, _ = gorge(x, np.zeros_like(x))
    w = np.linspace(-7, 7, 9)
    X, W = np.meshgrid(x, w, indexing='ij')
    P = np.stack([X, yc[:, None] + W, zr[:, None] + .55 + .25 * noise(X / 5, W / 2.5, 401)], -1).reshape(-1, 3)
    i = (np.arange(len(x) - 1)[:, None] * 9 + np.arange(8)[None]).ravel()
    put(col, 'land_river', mesh('land_river', P, np.stack([i, i + 9, i + 10, i + 1], 1), None, True, [mat_river()]))


# ---- weather and light -----------------------------------------------------------------------------------------
#   dome: picture of the sky; front: where the shadow edge lies (metres along (-.35, .94)); soft: its width
#   sun: strength, colour; air / rain: haze per metre; rainfrom: where the rain begins; own: colour of lit air
STATES = {
    'sun': dict(dome='sun', mist=.0, sky=1.5, seen=.66, mirror=.9, holes=.6, sun=13., suncol=(1., .76, .47), gap=1.15, gapdir=(262., 28.), gapsoft=75., gapcol=(1., .92, .82), front=125., soft=110., air=1 / 9000., rain=1 / 9000., rainfrom=2600., own=.75, aircol=(.080, .103, .135), wet=0., expo=1.0),
    'gust': dict(dome='gust', mist=.25, sky=1.7, seen=.80, mirror=.9, holes=.5, sun=11., suncol=(1., .76, .47), gap=1.2, gapdir=(225., 20.), gapsoft=55., gapcol=(.95, .95, .92), front=12., soft=70., air=1 / 8000., rain=1 / 2600., rainfrom=1000., own=.6, aircol=(.062, .078, .102), wet=0., expo=.8),
    'storm': dict(dome='storm', mist=1.6, sky=5.2, seen=.150, mirror=.8, holes=0., sun=11., suncol=(1., .76, .47), gap=5.2, gapdir=(176., 13.), gapsoft=26., gapcol=(.90, .96, 1.), front=-9000., soft=300., air=1 / 7000., rain=1 / 2600., rainfrom=-2000., own=.1, aircol=(.20, .235, .28), wet=1., expo=1.05),
    'after': dict(dome='after', mist=1.0, sky=1.5, seen=.34, mirror=.42, holes=0., sun=11., suncol=(1., .76, .44), gap=1.2, gapdir=(250., 24.), gapsoft=70., gapcol=(.92, .95, 1.), front=2500., soft=400., air=1 / 7000., rain=1 / 5000., rainfrom=1500., own=.5, aircol=(.13, .135, .145), wet=1., expo=.7),
}


def build_light(col):
    sc = bpy.context.scene
    w = bpy.data.worlds.new('LAND_sky')
    sc.world = w
    N = Nodes(w)
    d = N.new('ShaderNodeTexCoord').outputs['Generated']
    uv = dome_uv(N, d)
    A, B = N.new('ShaderNodeTexImage', extension='REPEAT', interpolation='Cubic'), N.new('ShaderNodeTexImage', extension='REPEAT', interpolation='Cubic')
    A.name, B.name = 'domeA', 'domeB'
    N.put(A.inputs[0], uv); N.put(B.inputs[0], uv)
    f = N.new('ShaderNodeValue'); f.name = 'ab'; f.outputs[0].default_value = 0
    s = N.new('ShaderNodeValue'); s.name = 'sky'; s.outputs[0].default_value = 1
    z = N.xyz(d)[2]
    c = N.mix(N.step(z, -.02, .0), (.030, .036, .022, 1), N.mix(f.outputs[0], A.outputs[0], B.outputs[0]))
    e = N.new('ShaderNodeValue'); e.name = 'seen'; e.outputs[0].default_value = 1
    r_ = N.new('ShaderNodeValue'); r_.name = 'mirror'; r_.outputs[0].default_value = 1
    lp = N.new('ShaderNodeLightPath')
    cam, glo = lp.outputs['Is Camera Ray'], lp.outputs['Is Glossy Ray']         # the film exposes for the story: the sky lights fully, the camera sees it darker
    b = N.new('ShaderNodeBackground')
    N.put(b.inputs[0], c); N.put(b.inputs[1], N.math('MULTIPLY', N.math('MULTIPLY', s.outputs[0], N.math('MULTIPLY_ADD', cam, N.math('SUBTRACT', e.outputs[0], 1.), 1.)), N.math('MULTIPLY_ADD', glo, N.math('SUBTRACT', r_.outputs[0], 1.), 1.)))
    o = N.new('ShaderNodeOutputWorld')
    N.t.links.new(b.outputs[0], o.inputs[0])
    w.cycles.sampling_method, w.cycles.sample_map_resolution = 'MANUAL', 1024
    L = bpy.data.lights.new('LAND_sun', 'SUN')
    L.angle = math.radians(.55)
    ob = bpy.data.objects.new('LAND_sun', L)
    col.objects.link(ob)
    G = bpy.data.lights.new('LAND_gap', 'SUN')                          # storm: the bright gap low in the west; sun: light from the sunlit clouds behind the camera
    G.angle, G.color = math.radians(26), (.90, .96, 1.)
    gb = bpy.data.objects.new('LAND_gap', G)
    col.objects.link(gb)
    # the cloud's shadow: a sheet high above that only shadow rays see
    m = bpy.data.materials.new('LAND_cloudshadow')
    N = Nodes(m)
    P = N.new('ShaderNodeNewGeometry').outputs['Position']
    v = N.new('ShaderNodeVectorMath', operation='SUBTRACT')
    v.name = 'shift'
    N.put(v.inputs[0], P)
    g3 = N.xyz(v.outputs[0])
    q = N.math('ADD', N.math('MULTIPLY', g3[0], -.35), N.math('MULTIPLY', g3[1], .9367))
    q = N.math('ADD', q, N.math('MULTIPLY', N.math('SUBTRACT', N.noise(v.outputs[0], .0045, 4, .55), .5), 260.))
    vals = {}
    for k in ('front', 'soft'):
        n = N.new('ShaderNodeValue'); n.name = k; n.outputs[0].default_value = 100.; vals[k] = n.outputs[0]
    t = N.math('DIVIDE', N.math('SUBTRACT', q, vals['front']), vals['soft'], clamp=True)
    t = N.step(t, 0., 1.)
    n = N.new('ShaderNodeValue'); n.name = 'holes'                      # patches of sun far away on the slopes
    t = N.math('MULTIPLY', t, N.math('SUBTRACT', 1., N.math('MULTIPLY', n.outputs[0], N.step(N.noise(v.outputs[0], .00115, 3, .5), .54, .64))))
    tr = N.new('ShaderNodeBsdfTransparent')
    k = N.new('ShaderNodeCombineColor')
    for i in range(3):
        N.put(k.inputs[i], N.math('SUBTRACT', 1., t))
    N.put(tr.inputs[0], k.outputs[0])
    N.out(tr)
    c = (0., 0.)
    R = 26000
    me = mesh('LAND_cloudshadow', [[c[0] - R, c[1] - R, ZC], [c[0] + R, c[1] - R, ZC], [c[0] + R, c[1] + R, ZC], [c[0] - R, c[1] + R, ZC]], [[0, 1, 2, 3]], None, False, [m])
    o = put(col, 'LAND_cloudshadow', me)
    for k in ('camera', 'diffuse', 'glossy', 'transmission', 'volume_scatter'):
        setattr(o, 'visible_' + k, False)


ZC = 3200.


def dome_image(name, low=False):
    n = f'dome_{name}{"_low" if low else ""}'
    im = bpy.data.images.get(n)
    if im is None:
        p = f'{os.environ.get("LAND_DOMES", OUT)}{n}.exr'                 # another folder only for tests
        im = bpy.data.images.load(p if os.path.exists(p) else f'{OUT}dome_sun{"_low" if low else ""}.exr')
        im.name = n
    return im


def weather(a, b=None, t=0.):
    """Set the weather: a state, or a mix from a to b (t 0..1), e.g. weather('sun', 'gust', .4)."""
    sc = bpy.context.scene
    A = STATES[a]
    B = STATES[b or a]
    S = {k: (A[k] if isinstance(A[k], str) else tuple(x + (y - x) * t for x, y in zip(A[k], B[k])) if isinstance(A[k], tuple) else A[k] + (B[k] - A[k]) * t) for k in A}
    w = bpy.data.worlds['LAND_sky'].node_tree.nodes
    w['domeA'].image, w['domeB'].image = dome_image(A['dome']), dome_image(B['dome'], t == 0)     # unused half: the small one, saves memory
    w['ab'].outputs[0].default_value, w['sky'].outputs[0].default_value, w['seen'].outputs[0].default_value, w['mirror'].outputs[0].default_value = t, S['sky'], S['seen'], S['mirror']
    h = bpy.data.node_groups['HAZE'].nodes
    h['lowA'].image, h['lowB'].image = dome_image(A['dome'], True), dome_image(B['dome'], True)
    for k, v in (('ab', t), ('sky', S['sky'] * S['seen']), ('air', S['air']), ('rain', S['rain']), ('front', S['rainfrom']), ('own', S['own']), ('mist', S['mist'])):
        h[k].outputs[0].default_value = v
    h['aircolor'].outputs[0].default_value = S['aircol'] + (1,)
    from mathutils import Vector
    bpy.data.objects['LAND_sun'].rotation_euler = Vector(SUN).to_track_quat('Z', 'Y').to_euler()
    bpy.data.materials['LAND_cloudshadow'].node_tree.nodes['shift'].inputs[1].default_value = tuple(SUN * (ZC / SUN[2]))
    L = bpy.data.lights['LAND_sun']
    L.energy, L.color = S['sun'], S['suncol']
    G = bpy.data.objects['LAND_gap']
    a, e = (math.radians(k) for k in S['gapdir'])
    G.rotation_euler = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))).to_track_quat('Z', 'Y').to_euler()
    G.data.energy, G.data.angle, G.data.color = S['gap'], math.radians(S['gapsoft']), S['gapcol']
    if G.hide_render != (S['gap'] < 1e-3): G.hide_render = S['gap'] < 1e-3      # touching it makes Blender work everything out again
    s = bpy.data.materials['LAND_cloudshadow'].node_tree.nodes
    s['front'].outputs[0].default_value, s['soft'].outputs[0].default_value, s['holes'].outputs[0].default_value = S['front'], S['soft'], S['holes']
    for vl in sc.view_layers:
        vl['land_wet'] = S['wet']
    sc.view_settings.exposure = S['expo']
    sc.cycles.denoising_use_gpu = not os.environ.get('CPU')                                  # 0.5 s instead of 9 s for a 2560 x 1440 picture
    return S


# ---- all of it ---------------------------------------------------------------------------------------------------
def build(parts='all'):
    top = collection('LAND')
    kit_ = collection('LAND_kit')
    g = collection('LAND_ground', top)
    p = collection('LAND_plants', top)
    ground(g)
    river(g)
    walls(g, kit_)
    farms(g, kit_)
    plants(p, kit_)
    build_light(collection('LAND_light', top))
    for vl in bpy.context.scene.view_layers:                        # the originals stand at the origin: never drawn
        for lc in vl.layer_collection.children:
            if lc.name == 'LAND_kit':
                lc.exclude = True
    weather('sun')
    say('done')
    return top


def count():
    dg = bpy.context.evaluated_depsgraph_get()
    n = sum(len(m.loops) - 2 * len(m.polygons) for m in bpy.data.meshes)
    return n, sum(1 for _ in dg.object_instances)


def main(a):
    import kit
    if a[0] == 'build':
        kit.fresh()
        build()
        sc = bpy.context.scene
        sc.cycles.max_bounces, sc.cycles.diffuse_bounces, sc.cycles.transmission_bounces, sc.cycles.transparent_max_bounces = 6, 3, 4, 8
        bpy.ops.wm.save_as_mainfile(filepath=OUT + 'land_new.blend', compress=False)
        os.replace(OUT + 'land_new.blend', OUT + 'land.blend')                # others may be reading the old one
        say('saved', os.path.getsize(OUT + 'land.blend') // 2 ** 20, 'MB')
    if a[0] == 'count':
        dg, n, real, card = bpy.context.evaluated_depsgraph_get(), 0, {}, 0
        for i in dg.object_instances:
            o = i.object
            if o.type == 'MESH' and (i.is_instance or o.name.startswith('land_') or o.name.startswith('LAND')):
                m = o.data
                if m.name not in real:
                    real[m.name] = len(m.loops) - 2 * len(m.polygons)
                n += real[m.name]
        for k in sorted(real, key=real.get, reverse=True)[:22]:
            print('  ', k, real[k])
        say('real triangles', sum(real.values()), 'drawn', round(n / 1e9, 2), 'billion')
    if a[0] == 'shot':
        sc = bpy.context.scene
        kit.use_gpu(sc)
        import land_proxy
        jobs = [j.split(':') for j in a[2].split(',')]                # state:cam,state:cam
        for vl in sc.view_layers:
            vl.cycles.use_denoising = True
        size, spp = (int(a[3]), int(a[4])) if len(a) > 4 else (960, 540), int(a[5]) if len(a) > 5 else 48
        if 'bare' not in a:
            land_proxy.proxies()
            haze_everything()
        say('open')
        for state, cam in jobs:
            S = weather(*(lambda q: (q[0],) if len(q) < 3 else (q[0], q[1], float(q[2])))(state.split('+')))
            p, t, l = CAMS[cam]
            t1 = time.time()
            sc.render.use_persistent_data = True
            kit.shoot(f'{a[1]}{state}_{cam}.png', p, t, l, size, spp, S['expo'])
            say(state, cam, round(time.time() - t1, 1), 's')


def light(state):
    """'sun' (0:00 to 0:10), 'gust', 'storm' (0:15 to 0:48), 'after' (0:50 to 1:00): sky, sun, cloud shadow, haze, rain veil, wetness."""
    return weather(state)


if __name__ == '__main__':
    main(sys.argv[sys.argv.index('--') + 1:])
