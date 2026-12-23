"""The sunny page: the old drawing's seaside, built as an animated feature would build it. It stands where the ruined
viaduct stands (viaduct.py), seen by the same camera (ridecam.py).

    root = build_toon_world(parent=None)
    set_toon_world(root, t)                    everything that moves, a pure function of film time (59.5 .. 60 runs into 0)
    ev = set_day(scene, root, on, night=())    the whole scene between this world and the night one, frame by frame:
                                               this set, its sun and its sky on, the `night` roots off (or the other way
                                               round). Returns the view exposure for the frame (None by night).

The road runs along +Y at z = 31. The camera looks toward -X, so +Y is screen right: verge, road, promenade, beach, sea,
and beyond the bay the pier on the left and the headland on the right.
"""
from assets.hide import hide as _hide
import math

import bpy
import numpy as np
from mathutils import Euler, Vector

import ride

from . import geo, mats
from .geo import TAU, Builder, V, norm, smoothstep

Z, HALF, SEA = ride.ROAD_Z, ride.ROAD_HALF, 30.1
Y0, Y1 = -190.0, 190.0
EXPOSURE = 0.15
SUN_FROM = (0.50, 0.52, 0.70)                    # where the light comes from: over the camera's right shoulder
SUN_AT = V(-290.0, -8.0, 57.0)                   # where the smiling sun hangs
WHITE, CREAM, RED = V(0.80, 0.79, 0.76), V(0.80, 0.68, 0.47), V(0.70, 0.030, 0.028)
CORAL, ORANGE, YELLOW = V(0.86, 0.150, 0.085), V(0.86, 0.27, 0.020), V(0.90, 0.56, 0.040)
MINT, TEAL, BLUE = V(0.20, 0.62, 0.38), V(0.012, 0.34, 0.36), V(0.050, 0.26, 0.74)
SKY, LILAC, PINK = V(0.14, 0.44, 0.84), V(0.36, 0.19, 0.68), V(0.88, 0.22, 0.36)
WOOD, DARKWOOD = V(0.34, 0.165, 0.070), V(0.150, 0.070, 0.034)
CANDY = (RED, YELLOW, TEAL, PINK, SKY, ORANGE, MINT, LILAC)
_p = {}


# ================================================================ materials

def air(t, shader, density=0.0019, start=45.0):
    """Sunlit sea air: far things go pale, blue and a little warm. Camera rays only."""
    d = t.math('MAXIMUM', t.math('SUBTRACT', t.n('CameraData').outputs['View Distance'], start), 0.0)
    f = t.math('SUBTRACT', 1.0, t.math('EXPONENT', t.math('MULTIPLY', d, -density)))
    f = t.math('MULTIPLY', f, t.n('LightPath').outputs['Is Camera Ray'])
    t.m.cycles.emission_sampling = 'NONE'
    glow = t.n('Emission', None, Color=(0.50, 0.72, 0.96, 1.0), Strength=0.95)
    mix = t.n('MixShader')
    t.set(mix, '0', f)
    t.set(mix, '1', shader.outputs[0] if isinstance(shader, bpy.types.Node) else shader)
    t.set(mix, '2', glow.outputs[0])
    return mix


def _pos(t):
    return t.n('NewGeometry').outputs['Position']


def _painted(t, col, pos, scale=1.0, amount=1.0):
    """A set painter's hand: broad soft shifts of tone and hue, and dry-brush streaks."""
    a = t.noise(pos, 0.9 * scale, 4, 0.55)
    b = t.noise(t.vmath('MULTIPLY', pos, (5.0, 5.0, 1.2)), scale, 4, 0.6)
    col = t.vmath('MULTIPLY', col, t.ramp(b, 0.30, 0.70, 1.0 - 0.10 * amount, 1.0 + 0.07 * amount))
    return t.mix(t.ramp(a, 0.35, 0.68, 0.0, 0.30 * amount), col, t.vmath('MULTIPLY', col, (0.86, 0.92, 1.10)))


def _cached(fn):
    """mats.cached goes by the function's name alone, and other modules have a tarmac and a water of their own."""
    fn.__name__ = 'tw_' + fn.__name__
    return mats.cached(fn)


@_cached
def clay(rough=0.55, coat=0.0, local=False, sss=0.0):
    """Painted, sculpted things: colour from the mesh."""
    t = mats.Tree('toon_clay%g%g%d' % (rough, coat, local))
    pos = t.attr('rest').outputs['Vector'] if local else _pos(t)
    base = _painted(t, t.attr('col').outputs['Color'], pos, 1.3)
    n = t.bump(t.noise(pos, 9.0, 4, 0.55), 0.010, 0.25)
    p = t.principled(Base_Color=base, Roughness=t.ramp(t.noise(pos, 4.0, 3), 0.3, 0.7, rough * 0.8, min(1.0, rough * 1.2)), Normal=n,
                     Coat_Weight=coat, Coat_Roughness=0.10, Specular_IOR_Level=0.45, Sheen_Weight=0.08)
    if sss:
        t.set(p, 'Subsurface Weight', sss)
        t.set(p, 'Subsurface Radius', (1.0, 0.5, 0.3))
        t.set(p, 'Subsurface Scale', 0.02)
    t.surface(air(t, p))
    return t.m


@_cached
def petal(through=0.42, tinted=True, gloss=0.45):
    """Petals, leaves and grass: light comes through them. `tint` is the instance's own colour."""
    t = mats.Tree('toon_petal%g%d' % (through, tinted))
    col = t.attr('col').outputs['Color']
    if tinted:
        tint = t.n('Attribute', {'attribute_name': 'tint', 'attribute_type': 'INSTANCER'}).outputs['Color']
        w = t.attr('own').outputs['Fac']                        # 1 where the piece keeps its own colour
        col = t.mix(w, t.vmath('MULTIPLY', col, tint), col)
    p = t.principled(Base_Color=col, Roughness=gloss, Specular_IOR_Level=0.35, Sheen_Weight=0.15)
    tr = t.n('BsdfTranslucent', None, Color=t.vmath('MULTIPLY', col, (1.15, 1.10, 0.80)))
    mix = t.n('MixShader')
    t.set(mix, '0', through)
    t.set(mix, '1', p)
    t.set(mix, '2', tr)
    t.surface(air(t, mix))
    return t.m


@_cached
def cloth():
    t = mats.Tree('toon_cloth')
    pos = _pos(t)
    col = _painted(t, t.attr('col').outputs['Color'], pos, 1.0, 0.6)
    n = t.bump(t.noise(pos, 5.0, 4, 0.6), 0.02, 0.3)
    p = t.principled(Base_Color=col, Roughness=0.75, Sheen_Weight=0.35, Sheen_Roughness=0.4, Specular_IOR_Level=0.25, Normal=n)
    tr = t.n('BsdfTranslucent', None, Color=col, Normal=n)
    mix = t.n('MixShader')
    t.set(mix, '0', 0.35)
    t.set(mix, '1', p)
    t.set(mix, '2', tr)
    t.surface(air(t, mix))
    return t.m


@_cached
def puff():
    """Cloud: whipped cream lit from inside, blue-lilac in its hollows."""
    t = mats.Tree('toon_puff')
    pos = t.n('TexCoord').outputs['Object']
    n = t.bump(t.noise(pos, 5.5, 5, 0.6), 0.05, 0.5)
    d = t.n('BsdfDiffuse', None, Color=(0.90, 0.90, 0.92, 1), Normal=n)
    tr = t.n('BsdfTranslucent', None, Color=(0.95, 0.90, 0.86, 1), Normal=n)
    mix = t.n('MixShader')
    t.set(mix, '0', 0.38)
    t.set(mix, '1', d)
    t.set(mix, '2', tr)
    glow = t.n('Emission', None, Color=(0.62, 0.74, 1.0, 1), Strength=0.17)
    add = t.n('AddShader')
    t.set(add, '0', mix.outputs[0])
    t.set(add, '1', glow.outputs[0])
    t.surface(air(t, add, 0.0011, 60.0))
    return t.m


@_cached
def ground():
    """Turf, sand, path and cliff in one, by attribute: col is the colour of the place, 'kind' 0 turf 1 sand 2 rock."""
    t = mats.Tree('toon_ground')
    pos = _pos(t)
    col = t.attr('col').outputs['Color']
    kind = t.attr('kind').outputs['Fac']
    sand = t.ramp(kind, 0.35, 0.65)
    rock = t.ramp(kind, 1.35, 1.65)
    turf = t.vmath('MULTIPLY', col, t.ramp(t.noise(pos, 1.1, 6, 0.65), 0.28, 0.72, 0.66, 1.32))
    turf = t.vmath('MULTIPLY', turf, t.ramp(t.noise(pos, 13.0, 4, 0.7), 0.3, 0.7, 0.70, 1.22))
    grain = t.noise(pos, 60.0, 3, 0.7)
    s = t.vmath('MULTIPLY', col, t.ramp(grain, 0.3, 0.7, 0.90, 1.08))
    ripple = t.math('SINE', t.math('ADD', t.math('MULTIPLY', t.n('SeparateXYZ', None, Vector=pos).outputs['X'], 11.0),
                                   t.math('MULTIPLY', t.noise(pos, 0.8, 3), 14.0)))
    band = t.noise(t.vmath('MULTIPLY', pos, (0.12, 0.12, 1.5)), 1.0, 4, 0.6)
    r = t.vmath('MULTIPLY', col, t.ramp(band, 0.36, 0.62, 0.66, 1.30))
    r = t.vmath('MULTIPLY', r, t.ramp(t.noise(pos, 2.6, 5, 0.65), 0.3, 0.7, 0.75, 1.2))
    base = t.mix(rock, t.mix(sand, turf, s), r)
    h = t.math('ADD', t.math('MULTIPLY', t.noise(pos, 7.0, 6, 0.7), t.math('SUBTRACT', 1.0, sand)),
               t.math('MULTIPLY', t.math('MULTIPLY', ripple, 0.10), sand))
    n = t.bump(h, 0.09, 0.8)
    p = t.principled(Base_Color=base, Roughness=0.85, Normal=n, Specular_IOR_Level=0.25, Sheen_Weight=0.25)
    t.set(p, 'Sheen Tint', (0.75, 1.0, 0.45, 1.0))
    t.surface(air(t, p))
    return t.m


@_cached
def tarmac():
    """A road out of a picture book: warm lilac-grey, cream lines with worn brush edges, a mend or two."""
    t = mats.Tree('toon_tarmac')
    pos = _pos(t)
    sep = t.n('SeparateXYZ', None, Vector=pos)
    x, y = sep.outputs['X'], sep.outputs['Y']
    base = t.mix(t.ramp(t.noise(pos, 0.45, 5, 0.6), 0.32, 0.68), (0.225, 0.205, 0.245), (0.315, 0.275, 0.285))
    base = t.vmath('MULTIPLY', base, t.ramp(t.noise(pos, 70.0, 3, 0.7), 0.3, 0.7, 0.82, 1.16))
    base = t.vmath('MULTIPLY', base, t.ramp(t.voronoi(pos, 95.0), 0.05, 0.5, 1.25, 0.92))
    wob = t.math('MULTIPLY', t.math('SUBTRACT', t.noise(pos, 3.0, 4), 0.5), 0.045)
    ax = t.math('ADD', t.math('ABSOLUTE', x), wob)
    edge = t.math('MULTIPLY', t.ramp(ax, HALF - 0.36, HALF - 0.345), t.ramp(ax, HALF - 0.235, HALF - 0.22, 1.0, 0.0))
    f = t.math('FRACT', t.math('ADD', t.math('MULTIPLY', y, 1 / 2.6), t.math('MULTIPLY', wob, 0.4)))
    dash = t.math('MULTIPLY', t.ramp(ax, 0.070, 0.084, 1.0, 0.0), t.math('MULTIPLY', t.ramp(f, 0.02, 0.03), t.ramp(f, 0.55, 0.56, 1.0, 0.0)))
    line = t.math('MULTIPLY', t.math('MAXIMUM', edge, dash), t.ramp(t.noise(pos, 26.0, 5, 0.7), 0.30, 0.40, 0.45, 1.0))
    base = t.mix(line, base, (0.86, 0.79, 0.60))
    n = t.bump(t.math('ADD', t.noise(pos, 80.0, 3, 0.7), t.math('MULTIPLY', line, 0.7)), 0.004, 0.6)
    t.surface(air(t, t.principled(Base_Color=base, Roughness=t.ramp(line, 0.0, 1.0, 0.72, 0.5), Normal=n, Specular_IOR_Level=0.35)))
    return t.m


@_cached
def water():
    """The bay: lit turquoise over sand, ink blue far out, foam in drawn lines."""
    t = mats.Tree('toon_water')
    pos = _pos(t)
    depth = t.attr('depth').outputs['Fac']
    foam = t.attr('foam').outputs['Fac']
    crest = t.attr('crest').outputs['Fac']
    clock = t.n('Value')
    clock.name = 'TIME'
    base = t.mix(t.ramp(depth, 0.0, 0.35), (0.50, 0.66, 0.50), (0.060, 0.52, 0.52))
    base = t.mix(t.ramp(depth, 0.25, 1.5), base, (0.006, 0.225, 0.47))
    base = t.mix(t.ramp(depth, 1.3, 4.5), base, (0.003, 0.080, 0.33))
    base = t.mix(t.math('MULTIPLY', t.ramp(crest, 0.25, 1.0), 0.55), base, (0.03, 0.50, 0.60))
    drift = t.vmath('ADD', pos, t.n('CombineXYZ', None, X=t.math('MULTIPLY', clock.outputs[0], 0.8), Y=t.math('MULTIPLY', clock.outputs[0], 0.35)).outputs[0])
    lace = t.voronoi(t.vmath('ADD', t.vmath('MULTIPLY', drift, (1.0, 0.45, 1.0)), t.vmath('MULTIPLY', t.n('TexNoise', None, Vector=drift, Scale=0.7).outputs['Color'], (1.4, 1.4, 0.0))), 0.75, 'DISTANCE_TO_EDGE')
    net = t.math('MULTIPLY', t.ramp(lace, 0.0, 0.085, 1.0, 0.0), t.ramp(depth, 0.10, 2.6, 0.9, 0.0))
    white = t.math('ADD', foam, t.math('MULTIPLY', net, 0.62), True)
    white = t.ramp(t.math('ADD', white, t.math('MULTIPLY', t.math('SUBTRACT', t.noise(drift, 3.4, 4, 0.6), 0.5), 0.55)), 0.42, 0.56)
    n = t.bump(t.math('ADD', t.noise(t.vmath('MULTIPLY', drift, (1.0, 0.5, 1.0)), 1.5, 5, 0.6), t.math('MULTIPLY', white, 0.35)), 0.11, 0.55)
    p = t.principled(Base_Color=base, Roughness=0.10, Normal=n, Specular_IOR_Level=0.55, IOR=1.33)
    lit = t.n('Emission', None, Color=base, Strength=0.34)                  # light carried up through clear water
    add = t.n('AddShader')
    t.set(add, '0', p)
    t.set(add, '1', lit)
    f = t.principled(Base_Color=(0.88, 0.93, 0.93, 1), Roughness=0.8, Normal=n)
    mix = t.n('MixShader')
    t.set(mix, '0', white)
    t.set(mix, '1', add.outputs[0])
    t.set(mix, '2', f)
    t.surface(air(t, mix, 0.0015, 60.0))
    return t.m


@_cached
def shine(strength=1.0):
    """Things that are light themselves: the sun, lit panes. Colour from the mesh."""
    t = mats.Tree('toon_shine%g' % strength)
    e = t.n('Emission', None, Color=t.attr('col').outputs['Color'], Strength=strength)
    t.m.cycles.emission_sampling = 'NONE'
    t.surface(e)
    return t.m


@_cached
def bow():
    """The rainbow: coloured light over the sky, soft at its edges and at its feet."""
    t = mats.Tree('toon_bow')
    a = t.attr('fade').outputs['Fac']
    e = t.n('Emission', None, Color=t.attr('col').outputs['Color'], Strength=1.05)
    t.m.cycles.emission_sampling = 'NONE'
    mix = t.n('MixShader')
    t.set(mix, '0', a)
    t.set(mix, '1', t.n('BsdfTransparent').outputs[0])
    t.set(mix, '2', e)
    t.surface(mix)
    return t.m


@_cached
def fur():
    t = mats.Tree('toon_fur')
    col = t.n('Attribute', {'attribute_name': 'col'}).outputs['Color']
    h = t.n('BsdfHairPrincipled', {'parametrization': 'COLOR'}, Color=col)
    t.set(h, 'Roughness', 0.45)
    t.set(h, 'Radial Roughness', 0.6)
    d = t.n('BsdfDiffuse', None, Color=col)
    mix = t.n('MixShader')
    t.set(mix, '0', 0.6)
    t.set(mix, '1', h)
    t.set(mix, '2', d)
    t.surface(mix)
    return t.m


# ================================================================ modelling kit

_G = (-1.0, -0.55, -1e-4, 1e-4, 0.55, 1.0)


def _rounded():
    a, b = (q.ravel() for q in np.meshgrid(_G, _G, indexing='ij'))
    one = np.ones(36)
    faces = [(one, a, b), (-one, b, a), (b, one, a), (a, -one, b), (a, b, one), (b, a, -one)]
    p = np.vstack([np.stack(f, 1) for f in faces])
    return p, norm(p), np.vstack([geo.grid_faces(6, 6, base=36 * k, flip=True) for k in range(6)])


_RP, _RN, _RQ = _rounded()


def rbox(B, centre, size, color, r=0.04, rot=None):
    """A box with properly round edges."""
    h = np.asarray(size, float) / 2
    r = min(r, float(h.min()) * 0.98)
    v = np.sign(_RP) * (h - r) + _RN * r
    if rot is not None:
        v = v @ np.asarray(rot).T
    B.add(v + np.asarray(centre, float), _RQ, color=color)


def lathe(B, prof, at=(0, 0, 0), color=WHITE, sides=40, axis=None, gores=None, scallop=0.0):
    """prof: (z, radius) pairs. gores: colours round it. axis: a 3x3 rotation."""
    prof = np.asarray(prof, float)
    n = sides
    th = np.linspace(0, TAU, n, endpoint=False)
    if gores is not None:                                       # crisp stripes: double the seams
        k = len(gores)
        m = max(3, sides // k)
        th = np.concatenate([np.linspace(TAU * i / k, TAU * (i + 1) / k, m) for i in range(k)])
        n = len(th)
        cols = np.concatenate([np.tile(g, (m, 1)) for g in gores])
    r = prof[:, 1:2] * np.ones((1, n))
    z = prof[:, :1] * np.ones((1, n))
    if scallop:
        z = z.copy()
        z[-1] -= scallop * np.abs(np.sin(th * (len(gores) if gores is not None else 8) / 2))
    v = np.stack([r * np.cos(th), r * np.sin(th), z], -1).reshape(-1, 3)
    if axis is not None:
        v = v @ np.asarray(axis).T
    if gores is not None:
        col = np.tile(cols, (len(prof), 1))
    else:
        col = np.asarray(color, float)
        col = np.repeat(col, n, axis=0) if col.ndim == 2 else col
    q = geo.grid_faces(len(prof), n, wrap_v=True)
    B.add(v + np.asarray(at, float), q, color=col)


def pipe(B, pts, r, color, sides=8, smooth=0):
    pts = np.asarray(pts, float)
    if smooth:
        pts = geo.catmull(pts, smooth)
    d = np.abs(norm(pts[-1] - pts[0]))
    v, q, t = geo.tube(pts, r, sides, up=(0.31, 0.52, 0.8) if d[2] > 0.8 else (0.0, 0.05, 1.0))
    B.add(v, q, t, color=color)


def ball(B, c, r, color, rot=None, n=14):
    v, q = geo.ellipsoid(c, (r, r, r) if np.isscalar(r) else r, rot, n, n + 6)
    B.add(v, q, color=color)


def merged(name, mesh, places, mat, parent, color=None):
    """Many copies of one (verts, quads, tris, colour) piece as linked objects are slow to make; this bakes them into one
    mesh. places: (location, 3x3 matrix with scale)."""
    B = Builder()
    v, q, t, c = mesh
    for loc, m in places:
        B.add(v @ m.T + loc, q, t, color=c)
    return B.object(name, mat, parent)


def _nodes(name, source):
    ng = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N, L = ng.nodes, ng.links
    i, o = N.new('NodeGroupInput'), N.new('NodeGroupOutput')
    inst = N.new('GeometryNodeInstanceOnPoints')
    info = N.new('GeometryNodeObjectInfo')
    info.inputs['Object'].default_value = source
    info.inputs['As Instance'].default_value = True
    L.new(i.outputs[0], inst.inputs['Points'])
    L.new(info.outputs['Geometry'], inst.inputs['Instance'])
    for attr, kind, sock in (('turn', 'FLOAT_VECTOR', 'Rotation'), ('size', 'FLOAT', 'Scale')):
        a = N.new('GeometryNodeInputNamedAttribute')
        a.data_type = kind
        a.inputs['Name'].default_value = attr
        L.new(next(s for s in a.outputs if s.name == 'Attribute' and s.enabled), inst.inputs[sock])
    L.new(inst.outputs[0], o.inputs[0])
    return ng


def scatter(name, source, p, turn, size, tint, parent):
    """Instances of `source` on points. Returns the object; its 'turn' attribute can be rewritten each frame."""
    p = np.asarray(p, float)
    ob = geo.mesh_obj(name, p, parent=parent, rest=False, smooth=False,
                      attrs={'turn': (turn, 'FLOAT_VECTOR'), 'size': (size, 'FLOAT'), 'tint': (np.asarray(tint, float), 'FLOAT_COLOR')})
    m = ob.modifiers.new('scatter', 'NODES')
    m.node_group = _nodes(name, source)
    return ob


def blob(seed, spheres, voxel, squash=1.0, small=260, grain=0.16):
    """Cumulus: round masses, smaller ones budding from them, smaller again. A smooth closed skin in unit size."""
    rng = np.random.default_rng(seed)
    B = Builder()
    c = np.array([s[:3] for s in spheres], float)
    r = np.array([s[3] for s in spheres], float)
    for a, b in zip(c, r):
        ball(B, a, b, WHITE, n=12)
    d = norm(rng.normal(0, 1, (small, 3)) + (0, 0, 0.35))
    k = rng.integers(len(c), size=small)
    rr = r[k] * grain * rng.uniform(1.0, 2.3, small)
    at = c[k] + d * (r[k] * 0.93)[:, None]
    unit, q = geo.ellipsoid((0, 0, 0), (1, 1, 1), nu=7, nv=9)
    for a, b in zip(at, rr):
        B.add(a + unit * b, q)
    v, n, t = geo.voxel_union(B, voxel, 3, 0.5)
    v = v * (1, 1, squash)
    return v, t


# ================================================================ the lie of the land

_NEAR = np.array(((2.6, 0.0), (2.75, 0.05), (3.0, 0.14), (3.5, 0.23), (4.1, 0.22), (4.8, 0.02), (6.0, -0.4), (9.0, -0.9), (16.0, -1.2)))
_FAR = np.array(((2.6, 0.0), (3.1, 0.02), (4.0, 0.0), (5.6, -0.16), (8.0, -0.40), (12.0, -0.56), (18.0, -0.82), (22.0, -1.02), (28.0, -1.5), (40.0, -3.6)))


def _coast(y):
    """How far the shoreline wanders, metres toward the sea; past y = 30 the land runs out to the headland."""
    return 2.6 * np.sin(y * 0.071 + 1.0) + 1.4 * np.sin(y * 0.163) + 60.0 * smoothstep(20.0, 150.0, y)


def land(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    near = np.interp(x, _NEAR[:, 0], _NEAR[:, 1])
    u = -x
    u = np.where(u > 8.0, 8.0 + (u - 8.0) * 14.0 / (14.0 + np.maximum(_coast(y), -8.0)), u)
    far = np.interp(u, _FAR[:, 0], _FAR[:, 1])
    p = np.stack([x, y], -1)
    h = np.where(x > 0, near + (geo.fbm(p, 0.9, 3, 5) - 0.5) * 0.10 * smoothstep(2.9, 3.6, x),
                 far + (geo.fbm(p, 0.35, 3, 6) - 0.5) * 0.16 * smoothstep(4.0, 7.0, -x))
    return Z + np.where(np.abs(x) < HALF + 0.02, -0.08, h)


SPINE = np.array(((-108.0, -56.0), (-112.0, -30.0), (-116.0, 0.0), (-116.0, 40.0), (-105.0, 90.0), (-84.0, 140.0), (-60.0, 200.0)))
_SW = np.array((8.0, 15.0, 21.0, 27.0, 38.0, 52.0, 66.0))                  # half width along it
_ST = np.array((5.0, 7.0, 9.5, 12.0, 15.5, 19.0, 22.0))                    # height of the top over the sea


def headland(x, y):
    """(height, inside) of the headland over the sea at x, y."""
    s = np.linspace(0, len(SPINE) - 1, 90)
    k = np.arange(len(SPINE))
    P = np.stack([np.interp(s, k, SPINE[:, 0]), np.interp(s, k, SPINE[:, 1])], 1)
    w, top = np.interp(s, k, _SW), np.interp(s, k, _ST)
    x, y = np.asarray(x, float), np.asarray(y, float)
    best = np.full(x.shape, -1e9)
    ht, wd = np.zeros(x.shape), np.ones(x.shape)
    for (px, py), a, b in zip(P, w, top):
        q = a - np.hypot(x - px, y - py)
        m = q > best
        best, ht, wd = np.where(m, q, best), np.where(m, b, ht), np.where(m, a, wd)
    p = np.stack([x, y], -1)
    rough = (geo.fbm(p, 0.075, 4, 21) - 0.5) * 12.0 + (geo.fbm(p, 0.33, 3, 22) - 0.5) * 3.4
    ins = best + rough
    steps = 0.5 + 0.5 * geo.fbm(p, 0.16, 3, 23)
    wall = 0.58 * smoothstep(-1.2, 2.2, ins) + 0.27 * smoothstep(2.0 + 2.5 * steps, 6.0 + 3.0 * steps, ins)
    dome = 0.25 * smoothstep(3.0, 1.0 * wd.clip(8, 60), ins) + 0.05 * (geo.fbm(p, 0.10, 3, 24) - 0.5) * smoothstep(4.0, 12.0, ins)
    return SEA - 2.0 * (1 - smoothstep(-4.0, 0.5, ins)) + ht * (wall + dome), ins


def _turf(p, seed=0):
    k = geo.fbm(p, 0.16, 3, 40 + seed)[:, None]
    k = smoothstep(0.35, 0.65, k)
    return V(0.105, 0.295, 0.022) * (1 - k) + V(0.255, 0.410, 0.030) * k


def _ground(root):
    # the strip along the road, denser toward the camera
    xs = np.concatenate([np.linspace(-60, -24, 30, endpoint=False), np.linspace(-24, -8, 60, endpoint=False), np.linspace(-8, -HALF, 40),
                         np.linspace(HALF, 5.2, 36), np.linspace(5.5, 40, 16)])
    ys = np.linspace(Y0, Y1, 900)
    x, y = (q.ravel() for q in np.meshgrid(xs, ys, indexing='ij'))
    z = land(x, y)
    u = -x
    beach = smoothstep(6.3, 7.4, u + 1.1 * (geo.fbm(np.stack([x, y], 1), 0.5, 3, 9) - 0.5))
    col = _turf(np.stack([x, y], 1)) * (1 - beach[:, None]) + V(0.80, 0.565, 0.300) * beach[:, None]
    wet = smoothstep(0.35, 0.05, z - SEA)[:, None]
    col = col * (1 - 0.42 * wet * beach[:, None])
    geo.mesh_obj('land', np.stack([x, y, z], 1), geo.grid_faces(len(xs), len(ys)), color=col, mat=ground(), parent=root, rest=False,
                 attrs={'kind': (beach, 'FLOAT')})
    # the headland over the bay
    xs, ys = np.linspace(-190, -20, 470), np.linspace(-72, 190, 640)
    x, y = (q.ravel() for q in np.meshgrid(xs, ys, indexing='ij'))
    z, ins = headland(x, y)
    g = z.reshape(len(xs), len(ys))
    sx, sy = np.gradient(g, xs, ys)
    slope = np.hypot(sx, sy).ravel()
    cliff = smoothstep(0.55, 1.0, slope + 0.35 * (geo.fbm(np.stack([x, y, z], 1), 0.6, 3, 31) - 0.5))
    cliff = np.maximum(cliff, smoothstep(1.4, 0.7, z - SEA))
    p = np.stack([x, y], 1)
    stone = V(0.50, 0.215, 0.105) * (0.8 + 0.4 * geo.fbm(np.stack([x, y, z * 3], 1), 0.3, 3, 32))[:, None]
    foot = smoothstep(1.6, 0.2, z - SEA)[:, None]
    stone = stone * (1 - 0.45 * foot)
    col = _turf(p, 3) * (1 - cliff[:, None]) + stone * cliff[:, None]
    geo.mesh_obj('headland', np.stack([x, y, z], 1), geo.grid_faces(len(xs), len(ys)), color=col, mat=ground(), parent=root, rest=False,
                 attrs={'kind': (cliff * 2.0, 'FLOAT')})
    # hills across the water, blue with distance
    B = Builder()
    for k, (d, h, c) in enumerate(((620.0, 46.0, V(0.10, 0.30, 0.20)), (820.0, 78.0, V(0.10, 0.26, 0.26)))):
        a = np.linspace(math.radians(-100), math.radians(100), 500)
        n = geo.fbm(np.stack([a * 6 + k * 9, a * 0], 1), 1.0, 5, 51 + k)
        top = h * np.clip(n * 1.9 - 0.55, 0.02, 2) * (0.55 + 0.45 * np.cos(a * 1.4 + 0.8))
        rows = []
        for f in np.linspace(0, 1, 14):
            r = d + 90 * f
            wob = (geo.fbm(np.stack([a * 40, a * 0 + f * 4], 1), 1.0, 3, 57) - 0.5) * 0.25 * h * f * (1 - f) * 2
            rows.append(np.stack([5 - r * np.cos(a), -75 + r * np.sin(a), SEA - 1 + top * math.sin(f * math.pi / 2) + wob * (top / h)], 1))
        B.add(np.concatenate(rows), geo.grid_faces(14, 500), color=c)
    B.object('hills', clay(0.9), root)


def _road(root):
    x = np.linspace(-HALF, HALF, 27)
    y = np.linspace(Y0, Y1, 760)
    a, b = (q.ravel() for q in np.meshgrid(x, y, indexing='ij'))
    z = Z - 0.012 * (np.abs(a) / HALF) ** 2                               # a little camber, true under the wheels
    geo.mesh_obj('toon_road', np.stack([a, b, z], 1), geo.grid_faces(len(x), len(y), flip=True), mat=tarmac(), parent=root, rest=False)
    rng = np.random.default_rng(3)
    B = Builder()
    for sx in (-1, 1):                                                    # plump kerbstones, every other one painted
        y, k = -125.0, 0
        while y < 45:
            n = rng.uniform(0.56, 0.66)
            c = (WHITE if k % 2 else V(0.86, 0.42, 0.30)) * rng.uniform(0.92, 1.05)
            rbox(B, (sx * (HALF + 0.075), y + n / 2, Z + 0.015 + rng.normal(0, 0.004)), (0.17, n - 0.022, 0.15), c, 0.045,
                 geo.rot_z(rng.normal(0, 0.012)))
            y += n
            k += 1
    # the white fence: round-topped pickets are too busy behind spokes, so posts with one swagged rope and a rail
    for k, y in enumerate(np.arange(-124.0, 42.0, 1.55)):
        x, z = -3.42, float(land(-3.42, y))
        rbox(B, (x, y, z + 0.21), (0.085, 0.085, 0.50), WHITE, 0.03, geo.rot_z(rng.normal(0, 0.05)))
        ball(B, (x, y, z + 0.50), 0.062, WHITE, n=10)
        lathe(B, ((0.425, 0.047), (0.44, 0.060), (0.455, 0.047)), (x, y, z), YELLOW, 14)
    ys = np.arange(-124.0, 42.0, 0.20)
    zz = land(np.full(len(ys), -3.42), ys)
    pipe(B, np.stack([np.full(len(ys), -3.42), ys, zz + 0.17], 1), 0.024, WHITE)
    f = ((ys + 124.0) / 1.55) % 1.0
    pipe(B, np.stack([np.full(len(ys), -3.42), ys, zz + 0.385 - 0.30 * f * (1 - f)], 1), 0.017, V(0.80, 0.62, 0.36))
    B.object('toon_kerb', clay(0.45, 0.25), root)


# ================================================================ flowers and grass

def _leaf(B, base, tip, width, color, own=1.0, droop=0.0, cup=0.3, n=6, store=None):
    """A leaf or petal from base to tip."""
    base, tip = np.asarray(base, float), np.asarray(tip, float)
    d = tip - base
    L = np.linalg.norm(d)
    u = np.linspace(0, 1, n)
    side = norm(np.cross(d, (0, 0, 1.0)) if abs(d[2]) < 0.95 * L else np.cross(d, (1.0, 0, 0)))
    nor = norm(np.cross(side, d))
    w = width * np.sin(np.pi * np.clip(u, 0, 1) ** 0.72) ** 0.8 + 0.02 * width
    mid = base + d * u[:, None] - np.array((0, 0, 1.0)) * (droop * L * u ** 2)[:, None]
    rows = [mid + side * (k * w)[:, None] + nor * (cup * abs(k) * w)[:, None] for k in (-1.0, -0.5, 0.0, 0.5, 1.0)]
    v = np.stack(rows, 1).reshape(-1, 3)
    shade = (0.72 + 0.36 * u)[:, None] * np.asarray(color, float)
    B.add(v, geo.grid_faces(n, 5), color=np.repeat(shade, 5, axis=0))
    store.append(np.full(n * 5, own))


class _Plant:
    def __init__(self):
        self.B, self.own = Builder(), []

    def leaf(self, *a, **k):
        _leaf(self.B, *a, store=self.own, **k)

    def stem(self, top, r=0.0035, bend=0.02, color=(0.075, 0.26, 0.030)):
        pts = geo.catmull([(0, 0, -0.02), (bend * 0.6, 0, top * 0.5), (bend, 0, top)], 7)
        v, q, t = geo.tube(pts, r, 6, up=(1, 0, 0))
        self.B.add(v, q, t, color=color)
        self.own.append(np.ones(len(v)))
        return pts[-1]

    def heart(self, c, r, color, own=1.0, n=9):
        v, q = geo.ellipsoid(c, r, nu=n, nv=n + 3)
        g = 0.80 + 0.25 * (v[:, 2:3] - c[2]) / r[2]
        self.B.add(v, q, color=np.asarray(color) * g)
        self.own.append(np.full(len(v), own))

    def object(self, name, root):
        v, c, q, t = self.B.arrays()
        ob = geo.mesh_obj('src_' + name, v, q, t, color=c, mat=petal(), parent=root, rest=False, attrs={'own': (np.concatenate(self.own), 'FLOAT')})
        _hide(ob, True)
        return ob


def _species(root):
    rng = np.random.default_rng(12)
    out = {}
    green, light = V(0.070, 0.27, 0.020), V(0.20, 0.44, 0.035)

    def leaves(P, n, L, w):
        for k in range(n):
            a = rng.uniform(0, TAU)
            P.leaf((0, 0, 0.0), (L * 0.62 * math.cos(a), L * 0.62 * math.sin(a), L * rng.uniform(0.55, 0.9)), w, light if k % 2 else green, droop=0.3)

    def ring(P, at, n, L, w, lift, color, own=0.0, phase=0.0, droop=0.0, cup=0.3, r0=0.0):
        for k in range(n):
            a = TAU * k / n + phase + rng.normal(0, 0.05)
            d = V(math.cos(a), math.sin(a), 0)
            P.leaf(at + d * r0, at + d * L * rng.uniform(0.93, 1.05) + V(0, 0, lift + rng.normal(0, L * 0.05)), w, color, own=own, droop=droop, cup=cup)

    for i in range(2):                                                     # daisies, facing up and out
        P = _Plant()
        top = P.stem(0.24 + 0.04 * i)
        ring(P, top, 13, 0.060, 0.0125, 0.012, V(1, 1, 1), droop=0.12, r0=0.008)
        ring(P, top + V(0, 0, 0.004), 11, 0.050, 0.0115, 0.022, V(0.96, 0.96, 0.98), phase=0.25, droop=0.1, r0=0.006)
        P.heart(top + V(0, 0, 0.012), (0.021, 0.021, 0.014), V(0.90, 0.46, 0.015))
        leaves(P, 5, 0.12, 0.012)
        out['daisy%d' % i] = P.object('daisy%d' % i, root)
    P = _Plant()                                                           # tulip
    top = P.stem(0.30, 0.0048)
    for r0, L, ph in ((0.6, 0.074, 0.0), (1.0, 0.070, TAU / 6)):
        for k in range(3):
            a = TAU * k / 3 + ph
            d = V(math.cos(a), math.sin(a), 0)
            for f0, f1, b0, b1 in ((0.0, 0.55, 0.010, 0.036), ):
                P.leaf(top + d * 0.012 * r0, top + d * 0.036 * r0 + V(0, 0, L), 0.031, V(1, 1, 1), own=0.0, droop=0.0, cup=-0.55, n=8)
    P.heart(top + V(0, 0, 0.022), (0.026, 0.026, 0.028), V(0.85, 0.85, 0.85), own=0.0)
    for a in (0.4, 2.6, 4.4):
        P.leaf((0, 0, 0), (0.075 * math.cos(a), 0.075 * math.sin(a), 0.23), 0.017, green, droop=0.05, cup=0.5, n=8)
    out['tulip'] = P.object('tulip', root)
    P = _Plant()                                                           # poppy: a crinkled bowl
    top = P.stem(0.27, 0.0032, 0.035)
    for ph, L, li in ((0.0, 0.058, 0.026), (0.8, 0.052, 0.034)):
        for k in range(4):
            a = TAU * k / 4 + ph
            d = V(math.cos(a), math.sin(a), 0)
            P.leaf(top, top + d * L + V(0, 0, li), 0.040, V(1, 1, 1), own=0.0, droop=-0.15, cup=0.25, n=7)
    P.heart(top + V(0, 0, 0.012), (0.012, 0.012, 0.013), V(0.012, 0.016, 0.010))
    leaves(P, 4, 0.13, 0.011)
    out['poppy'] = P.object('poppy', root)
    P = _Plant()                                                           # a round-headed cluster: phlox
    top = P.stem(0.22, 0.004)
    for k in range(26):
        d = norm(rng.normal(0, 1, 3) + V(0, 0, 0.5))
        d[2] = abs(d[2]) * 0.9
        c = top + d * V(0.045, 0.045, 0.036)
        s = norm(np.cross(d, (0.3, 0.2, 1.0)))
        w = np.cross(d, s)
        for j in range(5):
            a = TAU * j / 5
            P.leaf(c, c + (s * math.cos(a) + w * math.sin(a)) * 0.018 + d * 0.004, 0.0088, V(1, 1, 1) * rng.uniform(0.85, 1.05), own=0.0, cup=0.1, n=4)
        P.heart(c + d * 0.003, (0.0035, 0.0035, 0.0035), YELLOW, n=5)
    leaves(P, 5, 0.12, 0.015)
    out['phlox'] = P.object('phlox', root)
    P = _Plant()                                                           # bluebells up a stem
    P.stem(0.33, 0.0036, 0.03)
    for k in range(16):
        f = k / 15
        a, r = k * 2.4, 0.030 * (1 - 0.55 * f)
        c = V(0.03 * (0.4 + 0.6 * f) + r * math.cos(a), r * math.sin(a), 0.13 + 0.21 * f)
        ring(P, c, 5, 0.013 * (1.2 - 0.5 * f), 0.0075, -0.016, V(1, 1, 1) * (0.8 + 0.3 * f), cup=0.3)
    leaves(P, 6, 0.17, 0.009)
    out['bell'] = P.object('bell', root)
    for i in range(3):                                                     # grass: a tuft of blades
        P = _Plant()
        for k in range(26):
            a, r = rng.uniform(0, TAU), 0.035 * math.sqrt(rng.random())
            L = rng.uniform(0.09, 0.21)
            b = V(r * math.cos(a), r * math.sin(a), -0.01)
            lean = rng.uniform(0.10, 0.55) * L
            a2 = a + rng.normal(0, 0.7)
            P.leaf(b, b + V(lean * math.cos(a2), lean * math.sin(a2), L), rng.uniform(0.0026, 0.0050), V(1, 1, 1) * rng.uniform(0.75, 1.15),
                   own=0.0, droop=rng.uniform(0.05, 0.40), cup=0.5, n=6)
        out['grass%d' % i] = P.object('grass%d' % i, root)
    P = _Plant()                                                           # a clover-leaf mound to fill the ground
    for k in range(22):
        a, r = rng.uniform(0, TAU), 0.06 * math.sqrt(rng.random())
        c = V(r * math.cos(a), r * math.sin(a), rng.uniform(0.02, 0.055))
        for j in range(3):
            b = TAU * j / 3 + a
            P.leaf(c, c + V(math.cos(b), math.sin(b), 0.25) * 0.022, 0.011, V(1, 1, 1) * rng.uniform(0.7, 1.1), own=0.0, cup=0.35, n=5)
    out['clover'] = P.object('clover', root)
    return out


FLOWERS = (  # species, colours, share
    ('daisy0', (V(0.92, 0.90, 0.86), V(0.92, 0.90, 0.86), V(0.90, 0.40, 0.55)), 0.20),
    ('daisy1', (V(0.92, 0.90, 0.86), V(0.95, 0.62, 0.05), V(0.62, 0.25, 0.80)), 0.17),
    ('tulip', (V(0.85, 0.035, 0.045), V(0.93, 0.50, 0.02), V(0.90, 0.16, 0.34), V(0.40, 0.10, 0.55)), 0.13),
    ('poppy', (V(0.90, 0.085, 0.020), V(0.92, 0.22, 0.03), V(0.92, 0.34, 0.24)), 0.19),
    ('phlox', (V(0.86, 0.13, 0.42), V(0.55, 0.22, 0.85), V(0.95, 0.72, 0.80)), 0.17),
    ('bell', (V(0.12, 0.20, 0.88), V(0.35, 0.18, 0.85), V(0.70, 0.35, 0.85)), 0.14),
)


def _garden(root, parts):
    src = _species(root)
    rng = np.random.default_rng(44)
    sway = parts['sway'] = []

    def bed(tag, n, x0, x1, y0, y1, size, tall=None, flowers=0.55, wind=1.0):
        x, y = rng.uniform(x0, x1, n), rng.uniform(y0, y1, n)
        p = np.stack([x, y], 1)
        z = land(x, y)
        # drifts: the same flowers keep together
        drift = geo.fbm(p, 0.75, 3, 61)
        crowd = smoothstep(0.38, 0.58, geo.fbm(p, 0.9, 3, 62))
        is_flower = rng.random(n) < flowers * (0.30 + 0.70 * crowd)
        share = np.cumsum([f[2] for f in FLOWERS])
        which = np.searchsorted(share, np.clip((drift - 0.28) / 0.44 + rng.normal(0, 0.16, n), 0.001, 0.999) * share[-1])
        s = size * rng.uniform(0.75, 1.30, n)
        if tall is not None:
            s = s * tall(x, y)
        turn = np.stack([rng.normal(0, 0.13, n), rng.normal(0, 0.13, n), rng.uniform(0, TAU, n)], 1)
        for k, (kind, cols, _) in enumerate(FLOWERS):
            m = is_flower & (which == k)
            if m.any():
                pick = np.array(cols)[(geo.fbm(p[m], 0.55, 2, 63 + k) * 3.4 + rng.random(m.sum()) * 0.9).astype(int) % len(cols)]
                tint = pick * rng.uniform(0.86, 1.08, (m.sum(), 1))
                ob = scatter('%s_%s' % (tag, kind), src[kind], np.stack([x[m], y[m], z[m]], 1), turn[m], s[m], tint, root)
                sway.append((ob, turn[m], p[m], wind))
        rest = np.where(~is_flower)[0]
        kinds = ('grass0', 'grass1', 'grass2', 'clover')
        lot = rng.integers(0, 5, len(rest)) % 4
        for k, kind in enumerate(kinds):
            m = rest[lot == k]
            g = smoothstep(0.35, 0.65, geo.fbm(p[m], 0.5, 3, 65))[:, None]
            tint = (V(0.085, 0.33, 0.016) * (1 - g) + V(0.33, 0.56, 0.035) * g) * rng.uniform(0.80, 1.15, (len(m), 1))
            ob = scatter('%s_%s' % (tag, kind), src[kind], np.stack([x[m], y[m], z[m]], 1), turn[m], s[m] * (1.0 if k < 3 else 0.9), tint, root)
            sway.append((ob, turn[m], p[m], wind * 1.4))

    # the verge in front of the lens: knee-high here is the bottom of the picture
    rise = lambda x, y: 0.42 + 0.36 * smoothstep(2.8, 3.6, x) + 0.16 * smoothstep(0.52, 0.66, geo.fbm(np.stack([x, y], 1), 0.8, 2, 66))
    bed('verge', 13500, 2.80, 3.95, -97.0, -44.0, 1.0, rise, 0.66)
    bed('verge2', 3500, 4.05, 9.0, -100.0, -30.0, 0.8, None, 0.4)
    bed('prom', 15000, -6.6, -2.90, -125.0, 8.0, 0.80, lambda x, y: 0.55 + 0.55 * smoothstep(-3.0, -4.2, x), 0.62, 0.8)
    bed('prom2', 5000, -7.0, -2.95, 8.0, 60.0, 0.9, None, 0.6, 0.8)


# ================================================================ things on the shore

def _parasol(B, C, at, r, h, cols, tilt, turn):
    rot = geo.rot_z(turn) @ geo.rot_y(tilt)
    at = np.asarray(at, float)
    n = 12
    f = np.linspace(0.02, 1, 12)
    prof = np.stack([h - 0.42 * r * (1 - np.sqrt(np.clip(1 - (f * 0.93) ** 2, 0, 1))) * 1.55, f * r], 1)
    lathe(C, prof, at, None, 60, rot, [cols[k % 2] for k in range(n)], scallop=0.06 * r)
    lathe(C, ((prof[-1][0] + 0.005, r * 0.995), (prof[-1][0] - 0.10 * r, r * 1.0)), at, None, 60, rot, [cols[(k + 1) % 2] for k in range(n)], scallop=0.05 * r)
    pipe(B, np.array([(0, 0, -0.1), (0, 0, h + 0.05)]) @ rot.T + at, 0.028, WHITE, 10)
    ball(B, rot @ V(0, 0, h + 0.09) + at, 0.055, cols[0], n=8)


def _beach(root, parts):
    rng = np.random.default_rng(21)
    B, C = Builder(), Builder()
    pal = [(RED, WHITE), (YELLOW, WHITE), (SKY, WHITE), (PINK, CREAM), (TEAL, CREAM), (LILAC, WHITE), (ORANGE, WHITE), (MINT, WHITE)]
    y = -118.0
    k = 0
    while y < 40.0:
        x = -rng.uniform(9.5, 15.5)
        z = float(land(x, y))
        cols = pal[k % len(pal)]
        _parasol(B, C, (x, y, z), rng.uniform(0.95, 1.2), rng.uniform(1.75, 2.1), cols, rng.uniform(0.08, 0.26), rng.uniform(0, TAU))
        c2 = pal[(k + 3) % len(pal)]
        for j in range(5):                                              # a striped towel, rumpled
            u, v = np.meshgrid(np.linspace(-0.5, 0.5, 4) * 0.19 + (j - 2) * 0.19, np.linspace(-0.85, 0.85, 14), indexing='ij')
            a = 0.5 + k
            px, py = x + 0.5 + u * math.cos(a) - v * math.sin(a), y + 1.0 + u * math.sin(a) + v * math.cos(a)
            pz = land(px, py) + 0.035 + 0.02 * np.sin(v * 9 + u * 7 + k)
            C.add(np.stack([px, py, pz], -1).reshape(-1, 3), geo.grid_faces(4, 14), color=c2[j % 2])
        # a beach ball, a bucket and a spade
        bx, by = x + rng.uniform(0.6, 1.8), y - rng.uniform(0.8, 1.6)
        r = rng.uniform(0.20, 0.27)
        f = np.linspace(-math.pi / 2, math.pi / 2, 14)
        lathe(B, np.stack([r * np.sin(f), r * np.cos(f)], 1), (bx, by, float(land(bx, by)) + r * 0.95), None, 48, geo.rot_x(rng.uniform(0, 3)) @ geo.rot_y(rng.uniform(0, 3)),
              [RED, WHITE, YELLOW, WHITE, SKY, WHITE])
        if k % 2 == 0:
            q = (x + 1.9, y + 0.2)
            zz = float(land(*q))
            lathe(B, ((0, 0.09), (0.02, 0.10), (0.20, 0.13), (0.215, 0.14), (0.205, 0.12), (0.03, 0.09)), (*q, zz), c2[0], 20)
        y += rng.uniform(4.2, 7.0)
        k += 1
    for y in (-101.0, -74.0, -55.0, -31.0):                               # sandcastles
        x = -11.0 - 2 * math.sin(y)
        z = float(land(x, y))
        sand = V(0.72, 0.47, 0.22)
        for dx, dy, r, h in ((0, 0, 0.30, 0.62), (0.45, 0.38, 0.17, 0.42), (-0.45, 0.38, 0.17, 0.42), (0.45, -0.38, 0.17, 0.42), (-0.45, -0.38, 0.17, 0.42)):
            lathe(B, ((-0.05, r * 1.25), (h, r), (h, r * 1.18), (h + 0.07, r * 1.18), (h + 0.07, r * 0.8), (h * 1.55, 0.01)), (x + dx, y + dy, z), sand, 22)
        rbox(B, (x, y, z + 0.1), (0.9, 0.8, 0.45), sand, 0.06)
        pipe(B, ((x, y, z + 0.9), (x, y, z + 1.25)), 0.008, WHITE)
        C.add(np.array([(x, y, z + 1.25), (x, y + 0.2, z + 1.18), (x, y, z + 1.11)]), None, [(0, 1, 2)], color=RED)
    for y, c in ((-88.0, CORAL), (-87.2, YELLOW), (-63.0, SKY), (-40.0, PINK), (-39.3, MINT)):     # boards stood in the sand
        x = -10.2
        z = float(land(x, y))
        u = np.linspace(0, 1, 26)
        w = 0.25 * np.sin(np.pi * u ** 0.8) ** 0.55
        T = np.stack([0 * u, 0 * u, u * 2.1], 1)
        v, q, tr, _, _ = geo.loft(T, np.tile((1.0, 0, 0), (26, 1)), np.tile((0, 1.0, 0), (26, 1)), w, 0.035, 0.035, 20)
        col = np.where((np.abs(v[:, 1:2]) < 0.035) | (np.abs(v[:, 2:3] - 1.35) < 0.10), WHITE, c)
        B.add(v @ geo.rot_y(-0.16).T @ geo.rot_x(0.10).T + (x, y, z - 0.15), q, tr, color=col)
    # candy-coloured huts up the beach, ahead of the pair
    for k, y in enumerate(np.arange(-47.0, 24.0, 3.35)):
        x = -11.2 - 0.10 * (y + 47)
        _hut(B, C, (x, y, float(land(x, y)) - 0.1), CANDY[(k * 3) % 8], pal[(k * 5) % 8])
    B.object('shore', clay(0.45, 0.3), root)
    C.object('shore_cloth', cloth(), root)


def _gable(B, at, w, d, h, rise, color, over=0.22, rows=9, thick=0.10, rot=None):
    """A pitched roof with its ridge along local x (depth d), rows of round tiles."""
    at = np.asarray(at, float)
    R = np.eye(3) if rot is None else rot
    n = 26
    half = w / 2 + over
    L = math.hypot(half, rise * half / (w / 2))
    for s in (-1, 1):
        u = np.linspace(-(d / 2 + over), d / 2 + over, n * 3)
        f = np.concatenate([np.linspace(k, k + 1, 5) for k in range(rows)]) / rows
        saw = np.concatenate([np.linspace(0, 1, 5) for _ in range(rows)])
        uu, ff = np.meshgrid(u, f, indexing='ij')
        lift = thick * (0.6 + 0.55 * saw)[None, :] + 0.045 * np.abs(np.sin(uu * math.pi / 0.22))
        y = s * ff * half
        z = h + rise - ff * half * rise / (w / 2)
        nor = V(0, s * rise / (w / 2), 1.0) / math.hypot(1, rise / (w / 2))
        v = np.stack([uu, y, z], -1) + nor * lift[..., None]
        col = np.asarray(color) * (0.80 + 0.28 * np.random.default_rng(int(abs(at[1] * 10)) + 7).random((n * 3, rows)))[..., None].repeat(5, axis=1).reshape(n * 3, -1, 1)
        B.add(v.reshape(-1, 3) @ R.T + at, geo.grid_faces(n * 3, len(f), flip=s > 0), color=col.reshape(-1, 3))
        rbox(B, R @ V(0, s * half / 2, h + rise - half / 2 * rise / (w / 2)) + at,
             (d + 2 * over - 0.04, L, thick), WHITE * 0.92, 0.03, R @ geo.rot_x(-s * math.atan2(rise, w / 2)))
    pipe(B, np.array([(-(d / 2 + over + 0.03), 0, h + rise + thick), (d / 2 + over + 0.03, 0, h + rise + thick)]) @ R.T + at, 0.085, np.asarray(color) * 0.8, 10)


def _hut(B, C, at, color, stripes):
    at = np.asarray(at, float)
    w, d, h, rise = 2.1, 2.2, 2.0, 0.95
    n = 11
    for k in range(n):                                                     # boarded front, stripes of paint
        y = (k + 0.5) / n * w - w / 2
        top = h + rise * (1 - abs(y) / (w / 2)) - 0.05
        rbox(B, at + (d / 2, y, top / 2), (0.07, w / n - 0.012, top), color if k % 2 else WHITE, 0.018)
    rbox(B, at + (0, 0, h / 2), (d - 0.05, w - 0.06, h), color, 0.03)
    rbox(B, at + (d / 2 + 0.05, 0, 0.82), (0.06, 0.78, 1.60), WHITE, 0.03)
    rbox(B, at + (d / 2 + 0.08, 0, 0.80), (0.05, 0.64, 1.48), color * 0.62, 0.025)
    ball(B, at + (d / 2 + 0.13, 0.22, 0.80), 0.035, YELLOW, n=8)
    lathe(B, ((-0.03, 0.0), (-0.03, 0.20), (0.03, 0.20), (0.03, 0.0)), at + (d / 2 + 0.06, 0, h + 0.30), WHITE, 24, geo.rot_y(math.pi / 2))
    lathe(B, ((-0.03, 0.0), (-0.03, 0.15), (0.045, 0.14), (0.045, 0.0)), at + (d / 2 + 0.06, 0, h + 0.30), SKY * 0.8, 24, geo.rot_y(math.pi / 2))
    _gable(B, at, w, d, h, rise, stripes[0], 0.24, 6)
    for k in range(3):
        rbox(B, at + (d / 2 + 0.25 + 0.24 * k, 0, 0.22 - 0.09 * k), (0.26, 1.2, 0.07), WOOD * 1.6, 0.02)
    for s in (-1, 1):                                                      # scalloped barge boards
        for j in range(7):
            f = (j + 0.5) / 7
            c = at + (d / 2 + 0.25, s * f * (w / 2 + 0.24), h + rise + 0.02 - f * (rise * (w / 2 + 0.24) / (w / 2)))
            lathe(B, ((-0.025, 0.0), (-0.025, 0.115), (0.025, 0.115), (0.025, 0.0)), c, WHITE, 16, geo.rot_y(math.pi / 2))


# ================================================================ over the bay

def _windows(B, G, at, R, spots, w, h, frame=WHITE, shutters=None, box=None):
    """spots: (local x, y, z, facing 'x'); windows face local +x."""
    for x, y, z in spots:
        c = np.asarray(at) + R @ V(x, y, z)
        rbox(B, c, (0.14, w + 0.20, h + 0.20), frame, 0.05, R)
        rbox(G, c + R @ V(0.05, 0, 0), (0.08, w, h), V(0.10, 0.30, 0.50), 0.03, R)
        rbox(B, c + R @ V(0.09, 0, 0), (0.05, 0.05, h), frame, 0.02, R)
        rbox(B, c + R @ V(0.09, 0, 0), (0.05, w, 0.05), frame, 0.02, R)
        if shutters is not None:
            for s in (-1, 1):
                rbox(B, c + R @ V(0.06, s * (w * 0.78 + 0.10), 0), (0.07, w * 0.5, h + 0.12), shutters, 0.03, R)
        if box is not None:
            rbox(B, c + R @ V(0.18, 0, -h / 2 - 0.16), (0.28, w + 0.1, 0.18), WOOD, 0.04, R)
            for k in range(7):
                ball(B, c + R @ V(0.18, (k - 3) * w / 6.5, -h / 2 - 0.02), 0.11, box if k % 2 else WHITE, n=6)


def _house(B, G, at, yaw, w, d, h, wall, roof, trim, seed):
    rng = np.random.default_rng(seed)
    R = geo.rot_z(yaw)
    at = np.asarray(at, float)
    rise = w * rng.uniform(0.42, 0.58)
    rbox(B, at + V(0, 0, h / 2 - 0.6), (d, w, h + 1.2), wall, 0.12, R)
    g = np.array([(d / 2 - 0.05, -w / 2 + 0.03, h - 0.02), (d / 2 - 0.05, w / 2 - 0.03, h - 0.02), (d / 2 - 0.05, 0, h + rise - 0.03),
                  (-d / 2 + 0.05, -w / 2 + 0.03, h - 0.02), (-d / 2 + 0.05, w / 2 - 0.03, h - 0.02), (-d / 2 + 0.05, 0, h + rise - 0.03)])
    B.add(g @ R.T + at, None, [(0, 1, 2), (4, 3, 5)], color=wall)
    rbox(B, at + V(0, 0, 0.12), (d + 0.16, w + 0.16, 0.7), WHITE * 0.75, 0.10, R)
    _gable(B, at, w, d, h, rise, roof, 0.38, 9, 0.14, R)
    spots = [(d / 2, s * w * 0.27, z) for s in (-1, 1) for z in ([1.45] if h < 3.4 else [1.45, h - 1.05])]
    if h < 3.4:
        spots = [q for q in spots if q[1] > 0]
        door = -w * 0.22
    else:
        spots = [q for q in spots if q[2] > 2 or q[1] > 0]
        door = -w * 0.24
    _windows(B, G, at, R, spots, 0.72, 0.95, WHITE, trim, CANDY[seed % 8])
    _windows(B, G, at, R, [(d / 2 - 0.02, 0, h + rise * 0.36)], 0.48, 0.55, WHITE)
    R2 = R @ geo.rot_z(math.pi / 2)
    _windows(B, G, at, R2, [(w / 2, q, 1.45) for q in (-d * 0.24, d * 0.24)], 0.62, 0.9, WHITE, trim)
    c = at + R @ V(d / 2, door, 0.95)
    rbox(B, c, (0.16, 1.10, 2.05), WHITE, 0.12, R)
    rbox(B, c + R @ V(0.06, 0, -0.03), (0.12, 0.86, 1.85), trim, 0.10, R)
    ball(B, c + R @ V(0.14, 0.28, 0), 0.05, YELLOW, n=6)
    p = at + R @ V(-d * 0.18, w * 0.22, h + rise * 0.75)
    rbox(B, p, (0.55, 0.62, 1.7), V(0.62, 0.22, 0.14), 0.06, R)
    rbox(B, p + V(0, 0, 0.88), (0.70, 0.78, 0.20), WHITE * 0.9, 0.05, R)
    lathe(B, ((0, 0.15), (0.35, 0.12), (0.38, 0.17)), p + V(0, 0, 0.95), V(0.70, 0.26, 0.14), 14)


def _lighthouse(B, G, L, at):
    at = np.asarray(at, float)
    H = 9.6
    z = np.linspace(-1.5, H, 90)
    r = 1.95 - 0.80 * np.clip(z / H, 0, 1) ** 0.85 + 0.35 * np.exp(-np.clip(z, 0, 9) / 0.7)
    band = np.floor(np.clip(z, 0, H - 1e-3) / H * 6).astype(int)
    soft = 0.035 * np.cos(np.clip(z, 0, H) / H * 6 * TAU) ** 2
    col = np.where((band % 2 == 0)[:, None], RED, WHITE)
    lathe(B, np.stack([z, r + soft], 1), at, col, 60)
    lathe(B, ((H - 0.25, 1.15), (H + 0.05, 1.75), (H + 0.12, 1.95), (H + 0.26, 1.95), (H + 0.30, 1.2)), at, WHITE, 48)
    for k in range(18):
        a = TAU * k / 18
        p = at + V(1.82 * math.cos(a), 1.82 * math.sin(a), H + 0.26)
        pipe(B, (p, p + V(0, 0, 0.72)), 0.035, WHITE, 6)
    for zz in (0.42, 0.74):
        a = np.linspace(0, TAU, 60)
        pipe(B, np.stack([1.82 * np.cos(a), 1.82 * np.sin(a), 0 * a + H + 0.26 + zz], 1) + at, 0.045, WHITE, 6)
    lathe(G, ((H + 0.3, 0.98), (H + 2.0, 0.98)), at, V(0.45, 0.62, 0.72), 40)
    for k in range(10):
        a = TAU * k / 10
        p = at + V(1.0 * math.cos(a), 1.0 * math.sin(a), H + 0.3)
        pipe(B, (p, p + V(0, 0, 1.75)), 0.05, WHITE, 6)
    lathe(B, ((H + 0.30, 1.12), (H + 0.62, 1.12), (H + 0.66, 1.0)), at, RED, 40)
    f = np.linspace(0, 1, 16)
    lathe(B, np.concatenate([[(H + 1.95, 1.0), (H + 2.0, 1.32), (H + 2.10, 1.32)],
                             np.stack([H + 2.10 + 1.25 * np.sin(f * math.pi / 2), 1.22 * np.cos(f * math.pi / 2) + 0.06], 1),
                             [(H + 3.55, 0.05), (H + 3.65, 0.20), (H + 3.85, 0.20), (H + 3.95, 0.03), (H + 4.7, 0.015)]]), at, RED, 40)
    ball(L, at + V(0, 0, H + 1.2), (0.42, 0.42, 0.55), V(1.0, 0.86, 0.45), n=10)
    for zz, a in ((1.9, 0.15), (4.6, -0.25), (7.4, 0.2)):
        R = geo.rot_z(a)
        _windows(B, G, at, R, [(np.interp(zz, z, r) - 0.02, 0, zz)], 0.42, 0.72, WHITE)
    R = geo.rot_z(-0.65)
    c = at + R @ V(np.interp(0.8, z, r), 0, 0.75)
    rbox(B, c, (0.3, 1.05, 1.9), WHITE, 0.14, R)
    rbox(B, c + R @ V(0.10, 0, -0.05), (0.2, 0.8, 1.65), BLUE, 0.1, R)


def _windmill(root, B, G, at, parts):
    at = np.asarray(at, float)
    z = np.linspace(-1.0, 6.2, 30)
    lathe(B, np.stack([z, 2.05 - 0.115 * z - 0.05 * np.sin(z * 1.0)], 1), at, WHITE, 48)
    lathe(B, ((1.9, 1.85), (1.95, 2.35), (2.08, 2.35), (2.12, 1.85)), at, WOOD * 1.5, 40)
    for k in range(20):
        a = TAU * k / 20
        p = at + V(2.25 * math.cos(a), 2.25 * math.sin(a), 2.05)
        pipe(B, (p, p + V(0, 0, 0.6)), 0.03, WHITE, 6)
    a = np.linspace(0, TAU, 60)
    pipe(B, np.stack([2.25 * np.cos(a), 2.25 * np.sin(a), 0 * a + 2.65], 1) + at, 0.04, WHITE, 6)
    f = np.linspace(0, 1, 14)
    lathe(B, np.concatenate([[(6.15, 1.2), (6.15, 1.52), (6.28, 1.52)], np.stack([6.28 + 1.5 * np.sin(f * math.pi / 2), 1.42 * np.cos(f * math.pi / 2) + 0.01], 1)]), at, BLUE, 40)
    _windows(B, G, at, geo.rot_z(-0.15), [(1.72, 0, 3.4), (1.52, 0, 5.1)], 0.5, 0.7, WHITE)
    hub = geo.empty('mill_hub', root)
    hub.location = at + V(2.0, -0.15, 6.55)
    hub.rotation_euler = (0, 0, -0.15)
    S, C = Builder(), Builder()
    lathe(S, ((-0.8, 0.14), (0.15, 0.18), (0.28, 0.24), (0.42, 0.10), (0.44, 0.0)), (0, 0, 0), WOOD, 16, geo.rot_y(math.pi / 2))
    for k in range(4):
        R = geo.rot_x(TAU * k / 4)
        pipe(S, np.array([(0.2, 0, 0), (0.2, 0, 4.3)]) @ R.T, 0.075, WOOD * 1.2)
        for q in np.linspace(0.9, 4.2, 9):
            pipe(S, np.array([(0.2, 0.0, q), (0.32, 1.0, q)]) @ R.T, 0.028, WOOD * 1.5, 6)
        pipe(S, np.array([(0.32, 1.0, 0.9), (0.32, 1.0, 4.2)]) @ R.T, 0.032, WOOD * 1.5, 6)
        u, w = np.meshgrid(np.linspace(0.04, 0.96, 8), np.linspace(0.95, 4.15, 16), indexing='ij')
        v = np.stack([0.24 + 0.12 * u + 0.10 * np.sin(np.pi * u) * np.sin(np.pi * (w - 0.95) / 3.2), u, w], -1).reshape(-1, 3)
        C.add(v @ R.T, geo.grid_faces(8, 16), color=CREAM * 1.1 if k % 2 else V(0.86, 0.36, 0.26))
    S.object('mill_spars', clay(0.6, 0.0, True), hub)
    C.object('mill_cloth', cloth(), hub)
    parts['mill'] = hub


def _pebble_path(B, pts, w, color, seed):
    rng = np.random.default_rng(seed)
    p = geo.catmull(pts, 260)
    for q in p:
        for _ in range(3):
            x, y = q[0] + rng.uniform(-w, w), q[1] + rng.uniform(-w, w)
            z = float(headland(np.array([x]), np.array([y]))[0][0])
            s = rng.uniform(0.10, 0.22)
            v, f = geo.ellipsoid((x, y, z + 0.02), (s, s * rng.uniform(0.8, 1.3), 0.06), nu=5, nv=8)
            B.add(v, f, color=np.asarray(color) * rng.uniform(0.8, 1.1))


def _village(root, parts):
    rng = np.random.default_rng(91)
    B, G, L = Builder(), Builder(), Builder()
    top = lambda x, y: float(headland(np.array([x]), np.array([y]))[0][0])
    lh = (-106.0, -51.0)
    _lighthouse(B, G, L, (*lh, top(*lh) - 0.1))
    parts['lamp'] = (*lh, top(*lh) + 10.7)
    mill = (-112.0, 9.0)
    _windmill(root, B, G, (*mill, top(*mill) - 0.1), parts)
    walls = (V(0.86, 0.74, 0.52), V(0.84, 0.40, 0.34), V(0.40, 0.68, 0.74), V(0.88, 0.80, 0.74), V(0.86, 0.58, 0.22), V(0.62, 0.72, 0.40), V(0.80, 0.52, 0.62))
    roofs = (V(0.72, 0.13, 0.055), V(0.62, 0.080, 0.050), V(0.12, 0.26, 0.46), V(0.76, 0.24, 0.050), V(0.10, 0.36, 0.33))
    homes = []
    tries = 0
    while len(homes) < 34 and tries < 6000:
        tries += 1
        y = rng.uniform(-38, 120)
        k = np.interp(y, SPINE[:, 1], np.arange(len(SPINE)))
        cx = np.interp(k, np.arange(len(SPINE)), SPINE[:, 0])
        x = cx + rng.uniform(-0.2, 0.86) * np.interp(k, np.arange(len(SPINE)), _SW)
        h, ins = headland(np.array([x]), np.array([y]))
        e = [top(x + a, y + b) for a, b in ((2, 0), (-2, 0), (0, 2), (0, -2))]
        if ins[0] < 6 or max(e) - min(e) > 1.9 or min(math.hypot(x - q[0], y - q[1]) for q in [lh, mill] + homes) < 6.2:
            continue
        homes.append((x, y))
        _house(B, G, (x, y, min(e) + 0.15), rng.normal(-0.15, 0.35), rng.uniform(3.0, 4.2), rng.uniform(3.2, 4.4), rng.choice((2.7, 2.9, 4.6, 4.9)),
               walls[len(homes) % 7], roofs[(len(homes) * 2) % 5], CANDY[(len(homes) * 3 + 2) % 8] * 0.8, len(homes))
    _pebble_path(B, ((-98, -40), (-102, -28), (-98, -12), (-104, 4), (-96, 22), (-100, 44), (-88, 66)), 0.8, V(0.82, 0.66, 0.42), 4)
    B.object('village', clay(0.5, 0.12), root)
    G.object('panes', clay(0.08, 0.9), root)
    L.object('lamp', shine(3.0), root)
    # trees like green clouds, and bushes, by the hundred
    trees = []
    for k, sp in enumerate((((0, 0, 0.1, 0.62), (0.38, 0.1, -0.12, 0.42), (-0.36, -0.12, -0.10, 0.44), (0.02, -0.36, -0.05, 0.42), (0.0, 0.34, 0.0, 0.42), (0.05, 0.05, 0.52, 0.42)),
                            ((0, 0, -0.4, 0.60), (0.05, 0, 0.1, 0.50), (0, 0.03, 0.55, 0.38), (0, 0, 0.92, 0.24)),
                            ((0, 0, 0, 0.66), (0.42, 0.0, -0.1, 0.40), (-0.42, 0.1, -0.12, 0.44), (0.1, 0.42, -0.1, 0.40), (0.0, -0.42, -0.12, 0.42)))):
        v, tr = blob(200 + k, sp, 0.045, 1.0, 420, 0.13)
        lum = 0.75 + 0.42 * smoothstep(-0.8, 0.9, v[:, 2:3])
        ob = geo.mesh_obj('src_tree%d' % k, v, None, tr, color=np.ones(3) * lum, mat=petal(0.18, True, 0.6), parent=root, rest=False, attrs={'own': (np.zeros(len(v)), 'FLOAT')})
        _hide(ob, True)
        trees.append(ob)
    n = 9000
    x, y = rng.uniform(-170, -25, n), rng.uniform(-60, 185, n)
    z, ins = headland(x, y)
    e = 0.8
    sl = np.hypot(headland(x + e, y)[0] - z, headland(x, y + e)[0] - z) / e
    ok = (ins > 2.5) & (sl < 0.75) & (z > SEA + 2.5)
    q = np.array([lh, mill] + homes)
    d = np.min(np.hypot(x[:, None] - q[None, :, 0], y[:, None] - q[None, :, 1]), axis=1)
    big = ok & (d > 3.4) & (geo.fbm(np.stack([x, y], 1), 0.09, 3, 71) > 0.47) & (rng.random(n) < 0.34) & (np.hypot(x - lh[0], y - lh[1]) > 7)
    small = ok & ~big & (d > 2.6) & (rng.random(n) < 0.7)
    T = Builder()
    for m, lo, hi, lift in ((big, 1.15, 2.3, 1.25), (small, 0.28, 0.75, 0.3)):
        i = np.where(m)[0]
        s = rng.uniform(lo, hi, len(i))
        kind = rng.integers(0, 3, len(i)) if lift > 1 else np.full(len(i), 2)
        g = rng.random((len(i), 1))
        tint = (V(0.040, 0.215, 0.030) * (1 - g) + V(0.225, 0.420, 0.030) * g) * rng.uniform(0.85, 1.2, (len(i), 1))
        if lift < 1:                                                      # some bushes in flower
            f = rng.random(len(i))
            for a, c in ((0.10, PINK), (0.18, YELLOW), (0.25, WHITE), (0.31, LILAC)):
                hit = (f < a) & (f >= a - 0.09)
                tint[hit] = c
        for k in range(3):
            w = kind == k
            if w.any():
                j = i[w]
                scatter('trees%d%d' % (k, lift > 1), trees[k], np.stack([x[j], y[j], z[j] + s[w] * lift], 1),
                        np.stack([0 * s[w], 0 * s[w], rng.uniform(0, TAU, w.sum())], 1), s[w], tint[w], root)
        if lift > 1:
            for a, b, c, r in zip(x[i], y[i], z[i], s):
                pipe(T, ((a, b, c - 0.3), (a, b, c + r * 0.9)), 0.11 * r, DARKWOOD * 1.6, 7)
    T.object('trunks', clay(0.8), root)


def _pier(root, parts):
    rng = np.random.default_rng(17)
    B, C, G = Builder(), Builder(), Builder()
    deck = SEA + 1.9
    x0, x1, y0, y1 = -83.0, -67.0, -190.0, -95.5
    for k, x in enumerate(np.arange(x0, x1, 0.62)):
        rbox(B, (x + 0.31, (y0 + y1) / 2, deck + rng.normal(0, 0.01)), (0.59, y1 - y0, 0.16), WOOD * rng.uniform(1.1, 1.7), 0.03)
    for y in np.arange(y0 + 1, y1, 3.0):
        rbox(B, ((x0 + x1) / 2, y, deck - 0.26), (x1 - x0, 0.32, 0.36), WOOD * 0.9, 0.05)
        for x in (x1 - 0.3, x1 - 5.0, x0 + 5.0):
            pipe(B, ((x, y, SEA - 1.5), (x, y, deck - 0.2)), 0.20, WOOD * 0.8, 12)
        pipe(B, ((x1 - 0.25, y, deck - 0.4), (x1 - 0.25, y + 3.0, SEA + 0.35)), 0.07, WOOD, 6)
        pipe(B, ((x1 - 0.25, y + 3.0, deck - 0.4), (x1 - 0.25, y, SEA + 0.35)), 0.07, WOOD, 6)
    rbox(B, (x1 + 0.02, (y0 + y1) / 2, deck - 0.12), (0.14, y1 - y0, 0.40), WHITE, 0.05)
    ys = np.arange(y0, y1 + 0.1, 1.5)
    for y in ys:
        pipe(B, ((x1 - 0.15, y, deck), (x1 - 0.15, y, deck + 0.95)), 0.06, WHITE, 8)
        ball(B, (x1 - 0.15, y, deck + 1.0), 0.10, WHITE, n=8)
    for zz in (0.45, 0.88):
        pipe(B, ((x1 - 0.15, y0, deck + zz), (x1 - 0.15, y1, deck + zz)), 0.045, WHITE, 8)
    for y in (-142.0, -130.0, -121.0, -112.5, -99.0):                      # lamp posts with bunting between
        pipe(B, ((x1 - 0.5, y, deck), (x1 - 0.5, y, deck + 3.7)), 0.075, TEAL, 10)
        ball(G, (x1 - 0.5, y, deck + 3.95), 0.27, V(0.95, 0.86, 0.62), n=12)
        lathe(B, ((3.60, 0.2), (3.72, 0.24), (3.76, 0.1)), (x1 - 0.5, y, deck), TEAL, 14)
    posts = [-142.0, -130.0, -121.0, -112.5, -99.0]
    for a, b in zip(posts, posts[1:]):
        s = np.linspace(0, 1, 40)
        line = np.stack([np.full(40, x1 - 0.45), a + (b - a) * s, deck + 3.5 - 4 * 0.9 * s * (1 - s)], 1)
        pipe(B, line, 0.018, WHITE, 5)
        n = int((b - a) / 0.55)
        for k in range(n):
            f = (k + 0.5) / n
            q = V(x1 - 0.42, a + (b - a) * f, deck + 3.5 - 3.6 * f * (1 - f))
            C.add(np.array([q + (0, -0.19, 0), q + (0, 0.19, 0), q + (0.08, 0, -0.42)]), None, [(0, 1, 2)], color=CANDY[k % 8])
    for k, y in enumerate((-134.0, -126.0)):                               # stalls with striped awnings
        c = CANDY[k * 2]
        rbox(B, (-71.0, y, deck + 1.0), (2.2, 3.0, 2.0), CREAM, 0.08)
        u = np.linspace(0, 1, 8)
        for j in range(10):
            yy = y - 1.7 + 0.34 * j
            v = np.concatenate([np.stack([-71.4 + 2.6 * u, np.full(8, q), deck + 2.75 - 0.95 * u ** 1.5], 1) for q in (yy, yy + 0.34)])
            C.add(v, geo.grid_faces(2, 8), color=c if j % 2 else WHITE)
    # the big top
    at = V(-73.5, -104.5, deck)
    n = 20
    gores = [RED if k % 2 else WHITE for k in range(n)]
    f = np.linspace(0, 1, 14)
    lathe(C, np.stack([2.35 + 3.75 * (1 - f) ** 1.55, 0.10 + 4.15 * f], 1), at, None, 160, None, gores, scallop=0.0)
    lathe(C, ((2.42, 4.35), (2.0, 4.42)), at, None, 160, None, gores[::-1], scallop=0.22)
    lathe(C, ((2.3, 3.95), (0.0, 4.05)), at, None, 160, None, gores)
    pipe(B, (at + V(0, 0, 6.0), at + V(0, 0, 7.5)), 0.05, YELLOW, 8)
    ball(B, at + V(0, 0, 7.5), 0.13, YELLOW, n=8)
    parts['pennants'] = [_pennant(root, at + V(0, 0, 7.35), 1.3, 0.62, YELLOW)]
    a, h = 0.35, 1.9
    door = np.array([(4.10 * math.cos(a + q), 4.10 * math.sin(a + q), z) for q, z in ((-0.17, 0), (0.17, 0), (0.02, h))]) + at
    B.add(door, None, [(0, 1, 2)], color=V(0.10, 0.02, 0.05))
    B.object('pier', clay(0.6, 0.05), root)
    C.object('pier_cloth', cloth(), root)
    G.object('pier_globes', clay(0.15, 0.8), root)
    # the wheel
    hub = V(-79.0, -115.0, deck + 6.3)
    R = 5.35
    W = Builder()
    for x in (-0.62, 0.62):
        a = np.linspace(0, TAU, 121)
        for r, w, c in ((R, 0.085, PINK), (R - 0.62, 0.05, WHITE), (1.0, 0.07, YELLOW)):
            pipe(W, np.stack([0 * a + x, r * np.cos(a), r * np.sin(a)], 1), w, c, 8)
        for k in range(12):
            a = TAU * k / 12
            d = V(0, math.cos(a), math.sin(a))
            pipe(W, (d * 0.4 + (x, 0, 0), d * R + (x, 0, 0)), 0.045, WHITE, 6)
            b = a + TAU / 24
            e = V(0, math.cos(b), math.sin(b))
            pipe(W, (d * (R - 0.62) + (x, 0, 0), e * R + (x, 0, 0)), 0.028, SKY, 5)
            pipe(W, (e * R + (x, 0, 0), V(0, math.cos(a + TAU / 12), math.sin(a + TAU / 12)) * (R - 0.62) + (x, 0, 0)), 0.028, SKY, 5)
            ball(W, d * (R + 0.02) + (x * 1.18, 0, 0), 0.12, YELLOW, n=7)
            ball(W, e * (R + 0.02) + (x * 1.18, 0, 0), 0.09, WHITE, n=6)
    for k in range(12):
        a = TAU * k / 12
        pipe(W, (V(-0.62, R * math.cos(a), R * math.sin(a)), V(0.62, R * math.cos(a), R * math.sin(a))), 0.05, WHITE, 6)
    lathe(W, ((-0.95, 0.0), (-0.95, 0.55), (0.95, 0.55), (0.98, 0.42), (1.05, 0.0)), (0, 0, 0), YELLOW, 24, geo.rot_y(math.pi / 2))
    for k in range(10):
        a = TAU * k / 10
        ball(W, (1.0, 0.34 * math.cos(a), 0.34 * math.sin(a)), 0.07, RED, n=6)
    wheel = W.object('ferris', clay(0.35, 0.4, True), root)
    wheel.location = hub
    F = Builder()
    for x in (-1.15, 1.15):
        for s in (-1, 1):
            pipe(F, (hub + (x, 0, 0), (hub[0] + x * 1.5, hub[1] + s * 3.4, deck)), 0.15, TEAL * 1.1, 10)
        pipe(F, ((hub[0] + x * 1.25, hub[1] - 1.75, deck + 3.1), (hub[0] + x * 1.25, hub[1] + 1.75, deck + 3.1)), 0.09, TEAL * 1.1, 8)
        ball(F, hub + (x * 1.05, 0, 0), 0.30, TEAL * 1.1, n=10)
    F.object('ferris_frame', clay(0.45, 0.2), root)
    cars = []
    for k in range(12):
        Q, c = Builder(), CANDY[k % 8]
        rbox(Q, (0, 0, -0.98), (1.0, 1.25, 0.58), c, 0.16)
        rbox(Q, (0, 0, -0.72), (1.06, 1.31, 0.09), WHITE, 0.04)
        f = np.linspace(0, 1, 9)
        lathe(Q, np.stack([-0.18 + 0.38 * np.cos(f * math.pi / 2), 0.86 * np.sin(f * math.pi / 2) + 0.01], 1), (0, 0, 0), None, 48, None, [c, WHITE] * 4, scallop=0.07)
        for sx in (-0.42, 0.42):
            for sy in (-0.52, 0.52):
                pipe(Q, ((sx, sy, -0.75), (sx * 0.8, sy * 0.8, -0.12)), 0.026, WHITE, 6)
        for sy in (-0.28, 0.28):                                          # somebody on board
            ball(Q, (0.05, sy, -0.58), (0.15, 0.13, 0.20), CANDY[(k + 3) % 8], n=8)
            ball(Q, (0.05, sy, -0.33), 0.12, V(0.72, 0.42, 0.26), n=8)
        ob = Q.object('ferris_car', clay(0.35, 0.4, True), root)
        cars.append(ob)
    parts['ferris'] = (wheel, cars, hub, R)


def _pennant(root, at, length, height, color):
    n, m = 18, 5
    u, w = np.meshgrid(np.linspace(0, 1, n), np.linspace(-0.5, 0.5, m), indexing='ij')
    v = np.stack([0 * u, u * length, w * height * (1 - 0.92 * u)], -1).reshape(-1, 3)
    ob = geo.mesh_obj('pennant', v, geo.grid_faces(n, m), color=np.tile(color, (len(v), 1)), mat=cloth(), parent=root)
    ob.location = at
    return ob, v, length


def _boats(root, parts):
    out = []
    spec = ((-62.0, -84.0, 1.0, RED, (WHITE, CORAL)), (-95.0, -78.0, 1.25, BLUE, (YELLOW, WHITE)), (-54.0, -66.0, 0.95, TEAL, (PINK, WHITE)),
            (-150.0, -98.0, 1.5, WHITE, (SKY, WHITE)), (-170.0, -72.0, 1.4, RED, (ORANGE, YELLOW)), (-66.0, -44.0, 1.0, YELLOW, (MINT, WHITE)),
            (-84.0, -91.0, 0.9, ORANGE, (LILAC, WHITE)), (-230.0, -110.0, 1.9, BLUE, (WHITE, RED)), (-58.0, -28.0, 1.0, LILAC, (YELLOW, CORAL)))
    for x, y, s, hull, sails in spec:
        r = geo.empty('boat', root)
        B, C = Builder(), Builder()
        u = np.linspace(0, 1, 22)
        ctr = np.stack([0 * u, (u - 0.5) * 4.0, 0.28 + 0.42 * (2 * u - 1) ** 2 * np.where(u > 0.5, 1.2, 0.7)], 1)
        wid = 0.72 * np.sin(np.pi * np.clip(u * 0.92 + 0.10, 0, 1)) ** 0.7
        v, q, tr, si, th = geo.loft(ctr, np.tile((0, 0, 1.0), (22, 1)), np.tile((1.0, 0, 0), (22, 1)), wid, 0.05, 0.62, 28)
        col = np.where((v[:, 2] - ctr[np.minimum(si if len(si) == len(v) else np.r_[si, 0, 21], 21), 2] > -0.10)[:, None], WHITE, hull)
        B.add(v, q, tr, color=col)
        pipe(B, ((0, 0.25, 0.3), (0, 0.25, 5.0)), 0.055, WOOD * 1.6)
        pipe(B, ((0, 0.25, 0.85), (0.1, -1.75, 0.95)), 0.04, WOOD * 1.6)
        # main sail aft of the mast, jib before it: (foot of the mast edge, far corner along y, height of the foot, top, side)
        for (y0, tip, foot, top, sg), c in zip(((0.21, -1.70, 0.95, 4.8, 1), (0.31, 1.90, 0.70, 4.3, -1)), sails):
            f, g = np.meshgrid(np.linspace(0, 1, 16), np.linspace(0, 1, 12), indexing='ij')       # f up the mast, g out from it
            sy = y0 + (tip - y0) * g * (1 - f) ** 0.92
            sz = foot + (top - foot) * f + 0.10 * g * (1 - f)
            sx = 0.50 * np.sin(np.pi * g ** 0.8) * np.sin(np.pi * np.clip(f * 0.9 + 0.06, 0, 1)) + 0.10 * g
            band = (np.floor(f * 5) % 2 > 0)[..., None] if sg < 0 else np.ones((16, 12, 1), bool)
            C.add(np.stack([sx, sy, sz], -1).reshape(-1, 3), geo.grid_faces(16, 12), color=np.where(band, c, WHITE).reshape(-1, 3))
        B.object('boat_hull', clay(0.35, 0.4, True), r)
        C.object('boat_sails', cloth(), r)
        r.scale = (s, s, s)
        out.append((r, V(x, y, SEA), s))
        parts['pennants'].append(_pennant(r, (0, 0.25, 4.9), 0.7, 0.32, hull))
    parts['boats'] = out


def _whale(root, parts):
    r = geo.empty('whale', root)
    B = Builder()
    n = 60
    u = np.linspace(0, 1, n)
    # nose at +y, tail lifting behind
    c = np.stack([0 * u, 2.9 - 6.3 * u, 0.28 + 1.9 * smoothstep(0.62, 1.0, u) ** 1.4 - 0.1 * u], 1)
    w = 1.55 * np.sin(np.pi * np.clip(u * 0.94 + 0.05, 0, 1) ** 0.62) ** 0.72 * (1 - 0.86 * smoothstep(0.42, 0.98, u)) + 0.03
    T, N, S = geo.frames(c, (0, 0, 1))
    v, q, tr, si, th = geo.loft(c, N, S, w, w * 0.92, w * 0.80, 48)
    under = np.clip(np.r_[np.sin(th), 0, 0], -1, 1)
    belly = smoothstep(-0.10, -0.32, under)[:, None]
    col = V(0.075, 0.215, 0.52) * (1 - belly) + V(0.74, 0.80, 0.86) * belly
    B.add(v, q, tr, color=col)
    for s in (-1, 1):
        f = np.linspace(0, 1, 16)
        p = np.stack([s * (0.05 + 1.25 * f), -3.35 - 0.55 * np.sin(f * 2.4), 2.05 + 0.42 * f ** 1.5], 1)
        ww = 0.50 * np.sin(np.pi * (f * 0.93 + 0.05)) ** 0.7
        v, q, tr, _, _ = geo.loft(p, np.tile((0, 0, 1.0), (16, 1)), np.tile((0, 1.0, 0), (16, 1)), ww, 0.09, 0.09, 16)
        B.add(v, q, tr, color=V(0.075, 0.215, 0.52))
        p = np.stack([s * (1.25 + 0.75 * f), 0.9 - 0.75 * f, -0.10 - 0.25 * f], 1)
        v, q, tr, _, _ = geo.loft(p, np.tile((0, 0, 1.0), (16, 1)), np.tile((0, 1.0, 0), (16, 1)), 0.32 * np.sin(np.pi * (f * 0.93 + 0.05)) ** 0.7, 0.08, 0.08, 14)
        B.add(v, q, tr, color=V(0.065, 0.19, 0.48))
        ball(B, (s * 1.32, 1.72, 0.52), (0.12, 0.19, 0.21), WHITE, n=12)
        ball(B, (s * 1.405, 1.76, 0.52), (0.07, 0.12, 0.145), V(0.01, 0.01, 0.02), n=12)
        ball(B, (s * 1.455, 1.80, 0.58), (0.03, 0.045, 0.05), WHITE * 1.2, n=8)
        ball(B, (s * 1.36, 1.35, 0.18), (0.07, 0.20, 0.12), V(0.86, 0.35, 0.42), n=10)
        a = np.linspace(-0.2, 1.0, 14)                                    # the smile
        p = np.stack([s * (0.62 + 0.72 * np.sin(a.clip(0, 2) * 1.4)), 2.72 - 1.15 * a - 0.1, 0.02 + 0.26 * (a - 0.35) ** 2 * 1.6], 1)
        pipe(B, p, 0.028, V(0.03, 0.07, 0.20), 6)
    B.object('whale_body', clay(0.25, 0.7, True), r)
    # the spout: five arcs of thick water and beads, each a function of t
    W = Builder()
    rng = np.random.default_rng(7)
    unit, q = geo.ellipsoid((0, 0, 0), (1, 1, 1), nu=7, nv=9)
    k = 260
    spout = geo.mesh_obj('spout', np.tile(unit, (k, 1)), (q[None] + (np.arange(k) * len(unit))[:, None, None]).reshape(-1, 4), mat=petal(0.5, False, 0.15), parent=r,
                         color=np.tile(V(0.80, 0.92, 0.98), (k * len(unit), 1)), rest=False)
    parts['whale'] = (r, spout, unit, rng.random((k, 4)))


def _sky_things(root, parts):
    # the sun: a face, two rings of sculpted rays that turn against each other
    r = geo.empty('sun', root)
    r.location = SUN_AT
    face = Builder()
    v, q = geo.ellipsoid((0, 0, 0), (3.4, 9.6, 9.6), nu=40, nv=60)
    rim = np.clip(np.hypot(v[:, 1], v[:, 2]) / 9.6, 0, 1)[:, None] ** 3
    face.add(v, q, color=V(1.0, 0.70, 0.13) * (1 - rim) + V(1.0, 0.42, 0.030) * rim)
    dark = V(0.36, 0.11, 0.012)
    for s in (-1, 1):
        a = np.linspace(0.15, math.pi - 0.15, 20)                         # eyes shut with pleasure
        pipe(face, np.stack([3.35 - 0.25 * np.cos(a) ** 2 + 0 * a, s * 3.25 + 1.35 * np.cos(a), 1.35 + 1.25 * np.sin(a)], 1), np.interp(np.linspace(0, 1, 20), (0, 0.5, 1), (0.16, 0.36, 0.16)), dark, 10)
        ball(face, (2.35, s * 5.35, -1.05), (0.75, 1.40, 0.95), V(1.0, 0.27, 0.055), n=14)
    a = np.linspace(0.0, math.pi, 30)
    pipe(face, np.stack([3.25 - 0.45 * np.cos(a) ** 2, 3.15 * np.cos(a), -0.9 - 2.3 * np.sin(a)], 1), np.interp(np.linspace(0, 1, 30), (0, 0.5, 1), (0.18, 0.46, 0.18)), dark, 10)
    face.object('sun_face', shine(1.25), r)
    rays = []
    for j, (n, r0, r1, w, c) in enumerate(((12, 11.2, 16.6, 1.75, V(1.0, 0.62, 0.06)), (12, 11.0, 14.2, 1.15, V(1.0, 0.80, 0.24)))):
        B = Builder()
        for k in range(n):
            a = TAU * (k + 0.5 * j) / n
            f = np.linspace(0, 1, 14)
            rr = r0 + (r1 - r0) * f
            bend = 0.10 * np.sin(f * 3.0) * (1 if j else -1)
            p = np.stack([-1.6 - 0.5 * j + 0 * f, rr * np.cos(a + bend), rr * np.sin(a + bend)], 1)
            side = np.tile((0, -math.sin(a), math.cos(a)), (14, 1))
            v, q, tr, _, _ = geo.loft(p, np.tile((1.0, 0, 0), (14, 1)), side, w * np.sin(np.pi * (0.12 + 0.86 * f)) ** 0.8, 0.5, 0.5, 14)
            B.add(v, q, tr, color=c)
        rays.append(B.object('sun_rays%d' % j, shine(1.25), r))
    v = np.array([(-6.0, 0, 0)] + [(-6.0, 46 * math.cos(a), 46 * math.sin(a)) for a in np.linspace(0, TAU, 72, endpoint=False)])
    halo = geo.mesh_obj('sun_halo', v, None, [(0, 1 + k, 1 + (k + 1) % 72) for k in range(72)], mat=bow(), parent=r, smooth=False, rest=False,
                        color=np.tile(V(1.0, 0.86, 0.52), (73, 1)), attrs={'fade': (np.r_[0.62, np.zeros(72)], 'FLOAT')})
    parts['sun'] = (r, rays)
    for ob in (halo, *r.children_recursive):
        ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = False
    # the rainbow
    n, m = 160, 40
    a, f = np.meshgrid(np.linspace(0.0, math.pi, n), np.linspace(0, 1, m), indexing='ij')
    rad = 29.5 + 7.6 * f
    v = np.stack([0 * a - 258.0, -166.0 + rad * np.cos(a), SEA - 2 + rad * np.sin(a)], -1).reshape(-1, 3)
    stops = np.array([(0.42, 0.12, 0.85), (0.08, 0.26, 0.95), (0.05, 0.70, 0.75), (0.16, 0.78, 0.16), (0.98, 0.86, 0.08), (1.0, 0.42, 0.04), (0.95, 0.06, 0.08)])
    c = np.stack([np.interp(f.ravel(), np.linspace(0.06, 0.94, 7), stops[:, k]) for k in range(3)], 1)
    fade = 0.62 * np.sin(np.pi * f) ** 0.55 * smoothstep(0.0, 0.30, np.sin(a)) * (0.82 + 0.18 * np.cos(a + 0.6))
    ob = geo.mesh_obj('rainbow', v, geo.grid_faces(n, m), color=c, mat=bow(), parent=root, rest=False, attrs={'fade': (fade.ravel(), 'FLOAT')})
    ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = False
    # clouds
    rng = np.random.default_rng(5)
    kinds = []
    for k in range(5):
        sp = [(x, rng.uniform(-0.28, 0.28), 0.20 * rng.random() + 0.34 * math.exp(-(x / 0.7) ** 2), 0.30 + 0.34 * math.exp(-(x / 0.75) ** 2) * rng.uniform(0.8, 1.2))
              for x in np.linspace(-1.35, 1.35, 7 + k % 3)]
        v, tr = blob(300 + k, sp, 0.045, 0.92, 520, 0.15)
        low = v[:, 2] < -0.16
        v[low, 2] = -0.16 + (v[low, 2] + 0.16) * 0.30                      # flat undersides
        kinds.append(geo.mesh_obj('src_cloud%d' % k, v, None, tr, mat=puff(), parent=root, rest=False))
        _hide(kinds[-1], True)
    spots = [(-190, -128, 46, 11), (-230, -92, 55, 13), (-250, -52, 47, 12), (-330, -150, 66, 20), (-320, -30, 47, 13), (-280, 40, 60, 17),
             (-380, -100, 50, 15), (-300, 95, 52, 15), (-240, 130, 66, 18), (-420, 20, 72, 22), (-200, 75, 74, 13), (-170, -165, 62, 12),
             (-420, -60, 84, 24), (-360, 160, 62, 24), (-180, 30, 58, 8), (-460, -190, 58, 24), (-300, -230, 70, 22), (-150, -62, 60, 6.5), (-260, 200, 60, 22)]
    clouds = []
    for i, (x, y, z, s) in enumerate(spots):
        ob = geo.link(bpy.data.objects.new('cloud', kinds[i % 5].data), parent=root)
        ob.location, ob.scale = (x, y, z), (s * 0.8, s, s * rng.uniform(0.8, 1.0))
        ob.rotation_euler = (0, 0, math.pi / 2 + rng.uniform(-0.4, 0.4) + (math.pi if i % 2 else 0))
        ob.visible_shadow = False
        clouds.append((ob, V(x, y, z), rng.uniform(0.35, 0.9)))
    parts['clouds'] = clouds
    # hot-air balloons
    out = []
    for i, (x, y, z, s, cols) in enumerate(((-120, -121.5, 43.2, 1.0, (RED, YELLOW, TEAL, WHITE)), (-185, -128, 50.5, 1.0, (LILAC, PINK, WHITE, ORANGE)),
                                            (-150, -34, 44.8, 1.0, (MINT, WHITE, CORAL, WHITE)), (-210, 34, 55, 1.2, (SKY, YELLOW, RED, WHITE)),
                                            (-130, 62, 56, 1.0, (ORANGE, WHITE, LILAC, YELLOW)))):
        r = geo.empty('balloon', root)
        B, C = Builder(), Builder()
        f = np.linspace(0, 1, 30)
        rad = 2.55 * np.sin(np.pi * np.clip(1 - f * 0.86, 0, 1) ** 1.25) ** 0.85 + 0.06
        k = 16
        prof = np.stack([5.6 - 5.4 * f, rad], 1)
        prof[-1, 1] = 0.55
        lathe(C, prof, (0, 0, 0), None, 128, None, [cols[j % 4] for j in range(k)])
        th = np.linspace(0, TAU, 128, endpoint=False)
        rbox(B, (0, 0, -1.75), (0.85, 0.85, 0.72), WOOD * 1.5, 0.10)
        rbox(B, (0, 0, -1.42), (0.94, 0.94, 0.12), DARKWOOD * 1.8, 0.05)
        for sx in (-1, 1):
            for sy in (-1, 1):
                pipe(B, ((sx * 0.4, sy * 0.4, -1.4), (sx * 0.40, sy * 0.40, 0.25)), 0.018, DARKWOOD, 5)
        for sy, c in ((-0.18, RED), (0.2, BLUE)):
            ball(B, (0.1, sy, -1.22), (0.13, 0.12, 0.18), c, n=8)
            ball(B, (0.1, sy, -0.98), 0.105, V(0.72, 0.42, 0.26), n=8)
        B.object('balloon_basket', clay(0.6, 0.1, True), r)
        C.object('balloon_skin', cloth(), r)
        r.scale = (s,) * 3
        out.append((r, V(x, y, z)))
    parts['balloons'] = out


def _gulls(root, parts):
    rng = np.random.default_rng(33)
    B = Builder()
    n = 20
    u = np.linspace(0, 1, n)
    c = np.stack([0 * u, 0.30 - 0.66 * u, 0.02 * np.sin(u * 3)], 1)
    w = 0.085 * np.sin(np.pi * np.clip(u * 0.93 + 0.04, 0, 1) ** 0.8) ** 0.8
    v, q, tr, _, _ = geo.loft(c, np.tile((0, 0, 1.0), (n, 1)), np.tile((1.0, 0, 0), (n, 1)), w, w, w, 14)
    B.add(v, q, tr, color=WHITE)
    ball(B, (0, 0.30, 0.045), (0.060, 0.070, 0.060), WHITE, n=10)
    lathe(B, ((0, 0.026), (0.06, 0.018), (0.095, 0.002)), (0, 0.345, 0.04), ORANGE, 10, geo.rot_x(-math.pi / 2))
    for s in (-1, 1):
        ball(B, (s * 0.045, 0.325, 0.065), 0.012, V(0.01, 0.01, 0.01), n=6)
        B.add(np.array([(0, -0.30, 0), (s * 0.09, -0.48, 0.0), (0, -0.46, 0.01)]), None, [(0, 1, 2)], color=WHITE)
    nb = B.n
    m, k = 16, 5
    base = []
    for s in (-1, 1):
        f, g = np.meshgrid(np.linspace(0, 1, m), np.linspace(0, 1, k), indexing='ij')
        chord = 0.21 * (1 - 0.80 * f ** 1.8)
        y = 0.13 + 0.10 * np.sin(f * 2.6) - 0.22 * f ** 2 - g * chord
        tip = smoothstep(0.80, 0.90, f)[..., None]
        grey = V(0.50, 0.56, 0.64) * (1 - tip) + V(0.015, 0.017, 0.022) * tip
        B.add(np.stack([s * (0.03 + 0.80 * f), y, 0.02 + 0.014 * np.sin(g * 3)], -1).reshape(-1, 3), geo.grid_faces(m, k), color=grey.reshape(-1, 3))
        base.append((s, f.ravel()))
    v, c, q, tr = B.arrays()
    out = []
    for i in range(12):
        ob = geo.mesh_obj('gull', v, q, tr, color=c, mat=petal(0.15, False, 0.5), parent=root, rest=False)
        x, y, z = -rng.uniform(16, 60), rng.uniform(-112, -30), rng.uniform(33.8, 38.5)
        if i < 3:
            x, y, z = ((-22, -92.5, 34.2), (-26, -91.2, 35.0), (-24, -79.0, 34.9))[i]
        out.append((ob, V(x, y, z), rng.uniform(0.9, 1.35), rng.uniform(0, TAU), rng.uniform(2.0, 3.4), rng.uniform(2.6, 3.4)))
    parts['gulls'] = (out, v, nb, base, m * k)
    # butterflies over the flowers
    flies = []
    for i in range(16):
        B = Builder()
        ball(B, (0, 0, 0), (0.0035, 0.020, 0.0035), V(0.03, 0.02, 0.02), n=6)
        c = (ORANGE, SKY, YELLOW, PINK, WHITE)[i % 5]
        for s in (-1, 1):
            for y0, y1, L, wd in ((0.008, 0.030, 0.036, 0.018), (-0.002, -0.020, 0.028, 0.015)):
                own = []
                _leaf(B, (0, y0, 0), (s * L, y1, 0), wd, c, n=5, cup=0.0, store=own)
        v2, c2, q2, t2 = B.arrays()
        ob = geo.mesh_obj('butterfly', v2, q2, t2, color=c2, mat=petal(0.4, False, 0.6), parent=root, rest=False)
        near = i < 9
        x = rng.uniform(-3.6, -2.7) if near else rng.uniform(2.75, 3.5)
        y = (-90.0 + 3.4 * i) if near else (-91.0 + 5.2 * (i - 9))
        flies.append((ob, v2, V(x, y, rng.uniform(31.45, 31.85) if near else rng.uniform(31.42, 31.62)), rng.uniform(0, TAU), rng.uniform(1.0, 1.7)))
    parts['flies'] = flies


# ================================================================ the corgi

def _fur(name, v, tris, color, rng, count, length, flow, parent, lift=0.35, radius=0.0011):
    """Short coat on a closed piece: hairs lie along `flow`, coloured by color(points)."""
    a, b, c = v[tris[:, 0]], v[tris[:, 1]], v[tris[:, 2]]
    fn = np.cross(b - a, c - a)
    area = np.linalg.norm(fn, axis=1)
    i = rng.choice(len(tris), count, p=area / area.sum())
    r1, r2 = np.sqrt(rng.random(count)), rng.random(count)
    p = a[i] * (1 - r1)[:, None] + b[i] * (r1 * (1 - r2))[:, None] + c[i] * (r1 * r2)[:, None]
    n = geo.vertex_normals(v, tris)
    nor = norm(n[tris[i, 0]] * (1 - r1)[:, None] + n[tris[i, 1]] * (r1 * (1 - r2))[:, None] + n[tris[i, 2]] * (r1 * r2)[:, None])
    d = flow(p) if callable(flow) else np.tile(flow, (count, 1))
    d = norm(d - nor * (d * nor).sum(1, keepdims=True) + rng.normal(0, 0.18, (count, 3)))
    L = length * rng.uniform(0.6, 1.25, count)
    if callable(color):
        col, longer = color(p)
        L = L * longer
    else:
        col = np.tile(color, (count, 1))
    k = 4
    f = np.linspace(0, 1, k)
    pts = p[:, None] + (nor[:, None] * (lift * f * (1 - 0.35 * f))[None, :, None] + d[:, None] * (f * 0.95)[None, :, None]) * L[:, None, None]
    hc = bpy.data.hair_curves.new(name)
    hc.add_curves([k] * count)
    hc.position_data.foreach_set('vector', pts.astype(np.float32).ravel())
    r = hc.attributes.get('radius') or hc.attributes.new('radius', 'FLOAT', 'POINT')
    r.data.foreach_set('value', np.tile(radius * (1 - 0.8 * f), count).astype(np.float32))
    at = hc.attributes.new('col', 'FLOAT_COLOR', 'CURVE')
    cc = np.ones((count, 4), np.float32)
    cc[:, :3] = col * rng.uniform(0.82, 1.12, (count, 1))
    at.data.foreach_set('color', cc.ravel())
    hc.materials.append(fur())
    ob = geo.link(bpy.data.objects.new(name, hc), parent=parent)
    return ob


FOX, SNOW = V(0.74, 0.285, 0.060), V(0.88, 0.84, 0.78)


def _corgi(root, parts):
    """Runs along +Y (its own +X is forward). Every part hangs on an empty that _set_corgi swings."""
    rng = np.random.default_rng(8)
    me = geo.empty('corgi', root)
    J = {}

    def joint(name, at, parent=me):
        e = geo.empty('corgi_' + name, parent)
        e.location = at
        J[name] = e
        return e

    def skin(v, q, tr):
        t = [q[:, [0, 1, 2]], q[:, [0, 2, 3]]]
        if tr is not None and len(tr):
            t.append(tr)
        return np.vstack(t)

    # body: chest at the front, loaf behind
    body = joint('body', (0, 0, 0.255))
    n = 40
    u = np.linspace(0, 1, n)
    c = np.stack([-0.275 + 0.555 * u, 0 * u, 0.012 * np.sin(u * 6) + 0.03 * smoothstep(0.75, 1.0, u)], 1)
    w = np.interp(u, (0, 0.06, 0.2, 0.5, 0.78, 0.93, 1.0), (0.040, 0.095, 0.126, 0.116, 0.130, 0.104, 0.045))
    v, q, tr, _, _ = geo.loft(c, np.tile((0, 0, 1.0), (n, 1)), np.tile((0, 1.0, 0), (n, 1)), w * 0.92, w, w * 1.05, 40)

    def coat(p):
        low = smoothstep(-0.015, -0.055, p[:, 2] + 0.03 * np.sin(p[:, 0] * 14))
        chest = smoothstep(0.205, 0.245, p[:, 0] - 0.35 * p[:, 2])
        k = np.maximum(low, chest)[:, None]
        return FOX * (1 - k) + SNOW * k, 1.0 + 0.9 * chest

    B = Builder().add(v, q, tr, color=coat(v)[0])
    B.object('corgi_trunk', clay(0.8, 0.0, True), body)
    _fur('corgi_coat', v, skin(v, q, tr), coat, rng, 52000, 0.026, (-1.0, 0, -0.25), body)
    # neck and head
    head = joint('head', (0.27, 0, 0.085), body)
    B = Builder()
    v, q = geo.ellipsoid((0.02, 0, 0.055), (0.085, 0.078, 0.105), geo.rot_y(0.55), 18, 24)
    B.add(v, q)
    ball(B, (0.080, 0, 0.160), (0.112, 0.112, 0.100), WHITE, n=20)
    ball(B, (0.178, 0, 0.122), (0.066, 0.046, 0.038), WHITE, n=16)
    ball(B, (0.105, 0.060, 0.112), (0.066, 0.052, 0.050), WHITE, n=12)
    ball(B, (0.105, -0.060, 0.112), (0.066, 0.052, 0.050), WHITE, n=12)
    hv, hn, ht = geo.voxel_union(B, 0.0065, 8, 0.6)

    def face(p):
        blaze = smoothstep(0.020, 0.010, np.abs(p[:, 1])) * smoothstep(0.07, 0.10, p[:, 0])
        muz = smoothstep(0.142, 0.160, p[:, 0] - 0.4 * np.maximum(p[:, 2] - 0.13, 0)) * smoothstep(0.17, 0.15, p[:, 2])
        cheek = smoothstep(0.118, 0.100, p[:, 2])
        k = np.clip(np.maximum(np.maximum(blaze, muz), cheek), 0, 1)[:, None]
        return FOX * (1 - k) + SNOW * k, np.where(p[:, 0] > 0.13, 0.35, np.where(p[:, 2] < 0.08, 1.5, 0.75))

    geo.mesh_obj('corgi_skull', hv, None, ht, color=face(hv)[0], mat=clay(0.8, 0.0, True), parent=head)
    _fur('corgi_face', hv, ht, face, rng, 26000, 0.020, lambda p: np.stack([np.full(len(p), -1.0), np.sign(p[:, 1]) * 0.3, np.where(p[:, 2] > 0.12, 0.2, -0.6)], 1), head)
    K = Builder()
    ball(K, (0.243, 0, 0.136), (0.020, 0.025, 0.018), V(0.012, 0.010, 0.012), n=12)
    for s in (-1, 1):
        ball(K, (0.155, s * 0.070, 0.178), (0.0215, 0.0215, 0.0275), V(0.020, 0.010, 0.006), n=14)
        ball(K, (0.1660, s * 0.0855, 0.1905), 0.0070, V(1.0, 1.0, 1.0) * 1.3, n=8)
        ball(K, (0.1610, s * 0.0895, 0.1690), 0.0034, V(1.0, 1.0, 1.0), n=8)
    K.object('corgi_eyes', clay(0.06, 1.0, True), head)
    M = Builder()                                                         # laughing mouth and tongue
    v, q = geo.ellipsoid((0.165, 0, 0.080), (0.055, 0.032, 0.016), geo.rot_y(0.34), 12, 16)
    M.add(v, q, color=SNOW)
    f = np.linspace(0, 1, 14)
    p = np.stack([0.150 + 0.085 * f, 0 * f, 0.097 - 0.010 * f - 0.050 * f ** 3], 1)
    v, q, tr, _, _ = geo.loft(p, np.tile((0, 0, 1.0), (14, 1)), np.tile((0, 1.0, 0), (14, 1)), 0.019 * np.sin(np.pi * (0.25 + 0.68 * f)) ** 0.6, 0.005, 0.005, 14)
    M.add(v, q, tr, color=V(0.88, 0.20, 0.24))
    M.object('corgi_mouth', clay(0.35, 0.4, True), head)
    for s in (-1, 1):                                                     # the ears
        ear = joint('ear%d' % s, (0.045, s * 0.066, 0.225), head)
        # broad, soft and round at the tip, opening forwards and outwards so that it is an ear from the side as well
        f = 1 - (1 - np.linspace(0, 1, 26)) ** 1.6
        p = np.stack([-0.010 * f, 0.010 * s * f, 0.128 * f], 1)
        wd = 0.060 * np.sqrt(np.maximum(1 - f ** 3.0, 0)) * (1 - 0.38 * f) + 0.0015
        n = len(f)
        v, q, tr, si, th = geo.loft(p, np.tile((1.0, 0, 0), (n, 1)), np.tile((0, 1.0, 0), (n, 1)), wd, 0.006 + 0.24 * wd, 0.006 + 0.16 * wd, 24)
        inside = smoothstep(0.35, 0.8, np.r_[np.sin(th), 0, 0])[:, None] * smoothstep(0.98, 0.85, np.r_[np.sqrt((np.cos(th)) ** 2), 1, 1])[:, None]
        v[:, 0] -= 0.9 * inside[:, 0] * np.r_[wd[si], 0, 0] * 0.42
        v = v @ geo.rot_z(s * 0.95).T
        B = Builder().add(v, q, tr, color=FOX * (1 - inside) + V(0.90, 0.48, 0.42) * inside)
        B.object('corgi_ear', clay(0.8, 0.0, True), ear)
        back = lambda p_: (np.tile(FOX, (len(p_), 1)), 1.0)
        _fur('corgi_earfur', v, skin(v, q, tr), back, rng, 3200, 0.009, (0, 0, 1.0), ear)
    # legs, short and quick
    for name, x, s, top in (('fl', 0.185, 1, -0.02), ('fr', 0.185, -1, -0.02), ('hl', -0.205, 1, -0.02), ('hr', -0.205, -1, -0.02)):
        leg = joint(name, (x, s * 0.062, top), body)
        hind = name[0] == 'h'
        f = np.linspace(0, 1, 22)
        bow_ = (-0.030 if hind else 0.012) * np.sin(np.pi * f)
        p = np.stack([bow_, 0 * f, -0.190 * f], 1)
        wd = np.interp(f, (0, 0.25, 0.55, 0.85, 1.0), (0.062, 0.056, 0.034, 0.029, 0.026) if hind else (0.050, 0.045, 0.034, 0.030, 0.028))
        B = Builder()
        v, q, tr, _, _ = geo.loft(p, np.tile((1.0, 0, 0), (22, 1)), np.tile((0, 1.0, 0), (22, 1)), wd * 0.8, wd, wd, 18)
        B.add(v, q, tr)
        ball(B, (0.018, 0, -0.196), (0.046, 0.034, 0.024), WHITE, n=12)
        vv, _, vt = geo.voxel_union(B, 0.006, 5, 0.6)
        sock = lambda p_: (FOX * (1 - smoothstep(-0.06, -0.09, p_[:, 2]))[:, None] + SNOW * smoothstep(-0.06, -0.09, p_[:, 2])[:, None], np.where(p_[:, 2] > -0.1, 1.2, 0.6))
        geo.mesh_obj('corgi_leg', vv, None, vt, color=sock(vv)[0], mat=clay(0.8, 0.0, True), parent=leg)
        _fur('corgi_legfur', vv, vt, sock, rng, 7000, 0.016, (-0.35, 0, -1.0), leg)
    tail = joint('tail', (-0.275, 0, 0.062), body)
    v, q = geo.ellipsoid((-0.035, 0, 0.018), (0.052, 0.034, 0.034), geo.rot_y(0.5), 12, 16)
    geo.mesh_obj('corgi_bob', v, q, color=np.tile(SNOW, (len(v), 1)), mat=clay(0.8, 0.0, True), parent=tail)
    _fur('corgi_tail', v, skin(v, q, None), SNOW, rng, 6000, 0.034, (-1.0, 0, 0.5), tail, 0.8)
    K = Builder()                                                         # a collar with a tag
    a = np.linspace(0, TAU, 40)
    R = geo.rot_y(0.75)
    pipe(K, np.stack([0 * a, 0.083 * np.cos(a), 0.092 * np.sin(a)], 1) @ R.T + (0.012, 0, 0.045), 0.010, TEAL * 1.3, 8)
    ball(K, (0.092, 0, -0.012), (0.006, 0.020, 0.020), YELLOW, n=10)
    K.object('corgi_collar', clay(0.3, 0.6, True), head)
    parts['corgi'] = (me, J)


CORGI_X = -1.42


def corgi_place(t):
    """Ahead of the front wheel and pulling away: it is having the time of its life."""
    c = ride._road(min(t, ride.EDGE))[0]
    return c + 1.62 + 0.42 * t - 0.03 * t * t + 0.06 * math.sin(t * 2.1)


def _set_corgi(parts, t):
    me, J = parts['corgi']
    period = 0.40
    ph = TAU * t / period
    hop = max(0.0, math.sin(ph + 0.4))
    me.location = (CORGI_X, corgi_place(t), Z + 0.045 * hop - 0.012)
    me.scale = (1.28,) * 3
    me.rotation_euler = (0, 0, math.pi / 2 + 0.05 * math.sin(ph * 0.5))
    J['body'].rotation_euler = (0.03 * math.sin(ph * 0.5), 0.13 * math.sin(ph + 1.9), 0)
    look = 0.25 + 0.30 * math.sin(t * 1.9 + 0.4)                          # glances round at the pelican
    J['head'].rotation_euler = (0.06 * math.sin(ph * 0.5), -0.10 - 0.10 * math.sin(ph + 1.6), -look)
    for s in (-1, 1):
        J['ear%d' % s].rotation_euler = (-s * (0.10 + 0.10 * math.sin(ph + 2.8)), -0.28 - 0.22 * math.sin(ph + 2.6), 0)
    for name, off in (('fl', 0.0), ('fr', 0.55), ('hl', math.pi + 0.5), ('hr', math.pi + 1.0)):
        a = math.sin(ph + off)
        J[name].rotation_euler = (0, -0.92 * a, 0)
        fold = max(0.0, math.cos(ph + off))
        J[name].scale = (1, 1, 1.0 - 0.22 * fold)
    J['tail'].rotation_euler = (0, 0.2 * math.sin(ph), 0.75 * math.sin(t * TAU * 3.4))


# ================================================================ petals on the breeze

class _Petals:
    """Blossom blowing down the road with them."""

    def __init__(self, root, n=170):
        rng = np.random.default_rng(12)
        f = np.linspace(-1, 1, 6)
        a, b = (q.ravel() for q in np.meshgrid(f, f, indexing='ij'))
        w = 0.60 * np.sqrt(np.maximum(1 - a * a, 0.02)) * (1 + 0.25 * a)
        self.unit = np.stack([a, b * w, 0.35 * (b * w) ** 2 + 0.22 * a * a], 1)
        q = geo.grid_faces(6, 6)
        self.size = rng.uniform(0.022, 0.037, n)
        self.at = np.stack([rng.uniform(-2.6, 4.1, n), rng.uniform(0, 34, n), rng.uniform(0, 1, n) ** 1.3 * 2.3 + 0.12], 1)
        self.axis = norm(rng.normal(0, 1, (n, 3)))
        self.ph, self.spin, self.go = rng.uniform(0, TAU, n), rng.uniform(2.5, 6.5, n), rng.uniform(1.6, 3.4, n)
        tint = np.array(((0.95, 0.52, 0.62), (0.95, 0.36, 0.48), WHITE * 1.15, (0.95, 0.62, 0.16), (0.92, 0.30, 0.34)))[rng.integers(0, 5, n)]
        self.ob = geo.mesh_obj('petals', np.zeros((n * 36, 3)), (q[None] + (np.arange(n) * 36)[:, None, None]).reshape(-1, 4), color=np.clip(np.repeat(tint, 36, 0), 0, 1),
                               mat=clay(0.5, 0.0, True), parent=root, rest=False)

    def update(self, t):
        c = self.at.copy()
        c[:, 1] = -96.0 + np.mod(self.at[:, 1] + self.go * (t + 1.0), 34.0)
        c[:, 0] += 0.22 * np.sin(1.7 * t + self.ph)
        c[:, 2] += Z + 0.13 * np.sin(2.6 * t + 2 * self.ph)
        g = self.spin * t + self.ph
        k = self.axis[:, None]
        v = np.repeat(self.unit[None], len(c), 0)
        co, si = np.cos(g)[:, None, None], np.sin(g)[:, None, None]
        v = v * co + np.cross(k, v) * si + k * (v * k).sum(-1, keepdims=True) * (1 - co)
        geo.set_verts(self.ob, (c[:, None] + v * self.size[:, None, None]).reshape(-1, 3))


# ================================================================ the sea

class _Bay:
    WAVES = ((13.0, 0.105, 0.20, 0.0), (8.4, 0.070, -0.35, 1.3), (5.7, 0.046, 0.55, 2.1), (3.6, 0.030, -0.12, 0.4), (2.4, 0.019, 0.85, 4.0), (1.6, 0.012, -0.70, 5.2))

    def __init__(self, root):
        r = np.concatenate([np.linspace(17, 60, 190, endpoint=False), 60 * (1600 / 60.0) ** np.linspace(0, 1, 210)])
        a = np.radians(np.linspace(-80, 88, 760))
        rr, aa = np.meshgrid(r, a, indexing='ij')
        self.x, self.y = (5.0 - rr * np.cos(aa)).ravel(), (-75.0 + rr * np.sin(aa)).ravel()
        self.fine = smoothstep(260.0, 60.0, rr).ravel()
        # the bottom and the lapping are smooth: worked out on every third line each way and filled in between
        i, j = np.unique(np.r_[np.arange(0, len(r), 3), len(r) - 1]), np.unique(np.r_[np.arange(0, len(a), 3), len(a) - 1])
        shape = (len(r), len(a))
        x, y, far = (q.reshape(shape)[np.ix_(i, j)] for q in (self.x, self.y, rr))
        g1, g2 = land(x.ravel(), y.ravel()), headland(x.ravel(), y.ravel())[0]
        bed = np.maximum(np.where(x.ravel() > -58, g1, -99.0), np.maximum(g2, SEA - 6.0 * smoothstep(20, 90, far).ravel() - 0.35))

        def fill(q):
            q = q.reshape(len(i), len(j))
            k = np.clip(np.searchsorted(i, np.arange(len(r)), 'right') - 1, 0, len(i) - 2)
            f = ((np.arange(len(r)) - i[k]) / (i[k + 1] - i[k]))[:, None]
            q = q[k] * (1 - f) + q[k + 1] * f
            k = np.clip(np.searchsorted(j, np.arange(len(a)), 'right') - 1, 0, len(j) - 2)
            f = (np.arange(len(a)) - j[k]) / (j[k + 1] - j[k])
            return (q[:, k] * (1 - f) + q[:, k + 1] * f).ravel()

        self.bed, self.lap = fill(bed), fill(geo.fbm(np.stack([x.ravel(), y.ravel()], 1), 0.22, 3, 81))
        z = np.zeros(len(self.x))
        self.ob = geo.mesh_obj('bay', np.stack([self.x, self.y, z + SEA], 1), geo.grid_faces(len(r), len(a)), mat=water(), parent=root, rest=False,
                               attrs={k: (z, 'FLOAT') for k in ('depth', 'foam', 'crest')})

    def height(self, x, y, t):
        h = 0.0
        for L, amp, turn, ph in self.WAVES:
            k = TAU / L
            w = math.sqrt(9.81 * k) * 0.72
            s = np.sin(k * (np.cos(turn) * x + np.sin(turn) * y) - w * t + ph)
            h = h + amp * 1.5 * (0.5 + 0.5 * s) ** 1.7 - amp * 0.62
        return h

    def update(self, t):
        h = self.height(self.x, self.y, t) * (0.35 + 0.65 * self.fine)
        depth = SEA - self.bed
        shoal = smoothstep(-0.05, 0.55, depth)
        z = SEA + h * (0.25 + 0.75 * shoal) + 0.035 * np.sin(t * 1.7 + self.lap * 9) * (1 - shoal)
        d = z - self.bed
        # three drawn lines of foam coming in, and one that rests on the sand
        foam = np.exp(-((d - 0.03) / 0.035) ** 2)
        for k in range(3):
            f = (t * 0.17 + k / 3.0) % 1.0
            at = 0.62 * (1 - f) + 0.02 + 0.22 * (self.lap - 0.5)
            foam = np.maximum(foam, 0.95 * np.exp(-((d - at) / (0.030 + 0.030 * f)) ** 2) * math.sin(math.pi * min(1.0, f * 1.05)) ** 0.5)
        crest = np.clip(h / 0.30, 0, 1)
        foam = np.maximum(foam, smoothstep(0.66, 0.95, crest) * smoothstep(0.50, 0.66, self.lap + 0.12 * np.sin(self.x * 0.8 + t)) * self.fine * 0.9)
        geo.set_verts(self.ob, np.stack([self.x, self.y, z], 1))
        for name, val in (('depth', d), ('foam', foam), ('crest', crest * self.fine)):
            self.ob.data.attributes[name].data.foreach_set('value', val.astype(np.float32))
        self.ob.material_slots[0].material.node_tree.nodes['TIME'].outputs[0].default_value = t


# ================================================================ sky, light and the switch

def _day_world():
    from .sky import _World
    w = bpy.data.worlds.new('toon_day')
    t = _World(w)
    d = t.vmath('NORMALIZE', t.n('TexCoord').outputs['Generated'], (0, 0, 0))
    z = t.n('SeparateXYZ', None, Vector=d).outputs['Z']
    col = t.mix(t.ramp(z, -0.02, 0.055), (0.66, 0.88, 0.92), (0.22, 0.58, 0.96))
    col = t.mix(t.ramp(z, 0.03, 0.20), col, (0.022, 0.215, 0.90))
    col = t.mix(t.ramp(z, 0.20, 0.90), col, (0.012, 0.100, 0.62))
    s = t.math('MAXIMUM', t.dot(d, tuple(norm(SUN_AT - V(5.0, -78.0, 31.8)))), 0.0)
    glow = t.math('ADD', t.math('MULTIPLY', t.math('POWER', s, 9.0), 0.20), t.math('MULTIPLY', t.math('POWER', s, 90.0), 0.35))
    col = t.vmath('ADD', col, t.scale((1.0, 0.72, 0.36), glow))
    # high streaks of cirrus
    sep = t.n('SeparateXYZ', None, Vector=d)
    den = t.math('ADD', t.math('MAXIMUM', z, 0.0), 0.10)
    p = t.n('CombineXYZ', None, X=t.math('DIVIDE', sep.outputs['X'], den), Y=t.math('DIVIDE', sep.outputs['Y'], den)).outputs[0]
    wisp = t.ramp(t.noise(t.vmath('MULTIPLY', p, (0.8, 0.22, 1.0)), 1.3, 7, 0.62, 0.9), 0.54, 0.78, 0.0, 0.42)
    col = t.mix(t.math('MULTIPLY', wisp, t.ramp(z, 0.02, 0.12)), col, (0.93, 0.95, 1.0))
    cam = t.n('LightPath').outputs['Is Camera Ray']
    t.surface(t.n('Background', None, Color=col, Strength=t.ramp(cam, 0.0, 1.0, 1.15, 0.92, False)))
    return w


def _lights(root):
    L = bpy.data.lights.new('toon_sun', 'SUN')
    L.energy, L.color, L.angle = 4.6, (1.0, 0.885, 0.70), 0.035
    ob = geo.link(bpy.data.objects.new('toon_sun', L), parent=root)
    ob.rotation_euler = Vector([-q for q in SUN_FROM]).normalized().to_track_quat('-Z', 'Y').to_euler()
    L = bpy.data.lights.new('toon_rim', 'SUN')                            # from the sun that is in the picture: an edge of gold
    L.energy, L.color, L.angle = 1.5, (1.0, 0.72, 0.42), 0.05
    ob = geo.link(bpy.data.objects.new('toon_rim', L), parent=root)
    ob.rotation_euler = Vector((0.93, -0.22, -0.34)).normalized().to_track_quat('-Z', 'Y').to_euler()


def _collect(root, name, scene):
    """Move a root and all under it into a collection of its own, so one switch hides them and keeps their own flags."""
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        scene.collection.children.link(c)
    for ob in [root, *root.children_recursive]:
        if ob.name not in c.objects:
            for old in list(ob.users_collection):
                old.objects.unlink(ob)
            c.objects.link(ob)
    return c


def set_day(scene, root, on, night=()):
    """Everything the page needs on and the night off, or back. `night`: the roots of the storm's sets and lights (sky,
    outside, viaduct). The night world is whatever scene.world was when this was first called. Returns the exposure."""
    parts = _p[root.name]
    day = _collect(root, 'TOON_DAY', scene)
    for r in night:
        dark = _collect(r, 'STORM_NIGHT', scene)
        _hide(dark, bool(on))
    _hide(day, not on)
    if scene.world is not None and scene.world != parts['world']:
        parts['night_world'] = scene.world
    scene.world = parts['world'] if on else parts.get('night_world', scene.world)
    return EXPOSURE if on else None


# ================================================================ build and set

def build_toon_world(parent=None, only=None):
    import time
    root = geo.empty('toon_world', parent)
    parts = _p[root.name] = {}
    clock = time.time()
    for name, fn in (('ground', lambda: _ground(root)), ('road', lambda: _road(root)), ('garden', lambda: _garden(root, parts)),
                     ('beach', lambda: _beach(root, parts)), ('village', lambda: _village(root, parts)), ('pier', lambda: _pier(root, parts)),
                     ('boats', lambda: _boats(root, parts)), ('whale', lambda: _whale(root, parts)), ('sky', lambda: _sky_things(root, parts)),
                     ('gulls', lambda: _gulls(root, parts)), ('corgi', lambda: _corgi(root, parts)), ('petals', lambda: parts.update(petals=_Petals(root))),
                     ('bay', lambda: parts.update(bay=_Bay(root)))):
        if only is None or name in only:
            fn()
            print('  toon %s built %.1f s' % (name, time.time() - clock), flush=True)
            clock = time.time()
    _lights(root)
    parts['world'] = _day_world()
    set_toon_world(root, 0.0)
    return root


def _wind(x, y, t):
    return 0.6 * np.sin(1.9 * t - 0.55 * y + 0.35 * x) + 0.4 * np.sin(4.3 * t - 1.3 * y + 1.1 * x)


def set_toon_world(root, t):
    """Pose the whole set for film time t."""
    parts = _p[root.name]
    if t >= ride.LOOP:
        t -= ride.DURATION
    for ob, turn, p, wind in parts.get('sway', ()):
        w = _wind(p[:, 0], p[:, 1], t)
        now = turn.copy()
        now[:, 0] += -0.11 * wind * w                                     # heads nod along the road as the pair goes by
        now[:, 1] += 0.05 * wind * np.sin(3.1 * t + p[:, 1] * 2.2)
        ob.data.attributes['turn'].data.foreach_set('vector', now.astype(np.float32).ravel())
        ob.data.update_tag()
    if 'bay' in parts:
        parts['bay'].update(t)
    if 'petals' in parts:
        parts['petals'].update(t)
    if 'mill' in parts:
        parts['mill'].rotation_euler = (0.62 * t, 0, -0.15)
    if 'ferris' in parts:
        wheel, cars, hub, R = parts['ferris']
        a = 0.16 * t
        wheel.rotation_euler = (a, 0, 0)
        for k, ob in enumerate(cars):
            b = TAU * k / len(cars) + a
            ob.location = hub + V(0, R * math.cos(b), R * math.sin(b))
            ob.rotation_euler = (0.09 * math.sin(1.6 * t + k * 1.7), 0, 0)
    for k, (ob, v, L) in enumerate(parts.get('pennants', ())):
        f = v[:, 1] / L
        w = v.copy()
        w[:, 0] = 0.16 * L * f * np.sin(9.0 * f - 8.5 * t + k)
        w[:, 2] = v[:, 2] - 0.10 * L * f * f + 0.05 * L * f * np.sin(7.0 * f - 7.0 * t + k * 2)
        geo.set_verts(ob, w)
    bay = parts.get('bay')
    for k, (r, at, s) in enumerate(parts.get('boats', ())):
        h = float(bay.height(at[0], at[1], t)) if bay else 0.0
        r.location = (at[0], at[1] + 0.35 * t * s, SEA - 0.02 + 0.8 * h)
        r.rotation_euler = (0.045 * math.sin(1.3 * t + k), 0.075 * math.sin(1.05 * t + k * 2.1) - 0.05, 0.10 * math.sin(k * 1.3))
    if 'whale' in parts:
        r, spout, unit, rnd = parts['whale']
        r.location = (-47.0, -101.2, SEA - 0.32 + 0.10 * math.sin(1.15 * t))
        r.rotation_euler = (0.05 * math.sin(1.15 * t + 0.6), 0, 0.22)
        r.scale = (1.0, 1.0, 1.0)
        age = np.mod(t * 0.95 + rnd[:, 0], 1.0)
        a = TAU * np.floor(rnd[:, 1] * 7) / 7 + (rnd[:, 2] - 0.5) * 0.35
        out = 1.05 * age * (0.6 + 0.6 * rnd[:, 3])
        z = 1.35 + 5.4 * age - 5.9 * age ** 2
        size = (0.055 + 0.075 * rnd[:, 2]) * np.sin(np.pi * np.clip(age * 0.96 + 0.04, 0, 1)) ** 0.4
        c = np.stack([out * np.cos(a), 1.05 + out * np.sin(a), z], 1)
        geo.set_verts(spout, (c[:, None] + unit[None] * size[:, None, None]).reshape(-1, 3))
    if 'sun' in parts:
        r, rays = parts['sun']
        rays[0].rotation_euler, rays[1].rotation_euler = (0.16 * t, 0, 0), (-0.11 * t, 0, 0)
        k = 1.0 + 0.012 * math.sin(2.4 * t)
        r.scale = (k, k, k)
    for ob, at, v in parts.get('clouds', ()):
        ob.location = at + V(0, v * t, 0)
    for k, (r, at) in enumerate(parts.get('balloons', ())):
        r.location = at + V(0, 0.45 * t, 0.35 * math.sin(0.8 * t + k * 2))
        r.rotation_euler = (0.03 * math.sin(0.9 * t + k), 0.02 * math.sin(0.7 * t + k), 0.05 * t + k)
    if 'gulls' in parts:
        flock, v, nb, base, m = parts['gulls']
        for ob, at, s, ph, beat, speed in flock:
            w = v.copy()
            g = beat * TAU * t + ph
            for j, (side, f) in enumerate(base):
                i = nb + j * m
                up = 0.42 * f * np.sin(g) + 0.26 * f ** 2 * np.sin(g - 1.1) + 0.10 * f - 0.16 * f ** 2
                w[i:i + m, 2] += up
                w[i:i + m, 0] -= side * 0.22 * f * np.abs(np.sin(g))
            w[:, 2] -= 0.035 * math.sin(g)
            geo.set_verts(ob, w * s)
            ob.location = at + V(0.5 * math.sin(0.9 * t + ph), speed * t, 0.25 * math.sin(1.3 * t + ph))
            ob.rotation_euler = (0.05 * math.sin(1.3 * t + ph), 0.16 * math.sin(0.9 * t + ph), 0.12 * math.sin(0.7 * t + ph))
    for ob, v, at, ph, beat in parts.get('flies', ()):
        g = TAU * 5.0 * beat * t + ph
        a = 0.25 + 0.95 * abs(math.sin(g / 2))
        w = v.copy()
        w[:, 2] = v[:, 2] + np.abs(v[:, 0]) * math.sin(a)
        w[:, 0] = v[:, 0] * math.cos(a)
        geo.set_verts(ob, w * 1.5)
        ob.location = at + V(0.16 * math.sin(2.2 * t + ph), 0.30 * math.sin(1.5 * t + 2 * ph) + 0.25 * t, 0.09 * math.sin(3.7 * t + ph))
        ob.rotation_euler = (0.2, 0, 0.9 * math.sin(1.1 * t + ph))
    if 'corgi' in parts:
        _set_corgi(parts, t)
