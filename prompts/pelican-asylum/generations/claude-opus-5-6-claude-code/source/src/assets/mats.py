"""Procedural materials. Colour comes mostly from per-vertex attributes written by the builders
('col'), texture coordinates from the 'rest' attribute so patterns stay put when a rig moves."""

import bpy

_cache = {}


class Tree:
    def __init__(self, name):
        self.m = bpy.data.materials.new(name)
        self.m.use_nodes = True
        self.t = self.m.node_tree
        self.t.nodes.clear()
        self.out = self.t.nodes.new('ShaderNodeOutputMaterial')

    def n(self, kind, props=None, **inputs):
        node = self.t.nodes.new('ShaderNode' + kind)
        for k, val in (props or {}).items():
            setattr(node, k, val)
        for k, val in inputs.items():
            self.set(node, k, val)
        return node

    def set(self, node, key, val):
        key = key.replace('_', ' ')
        if key.isdigit():
            sock = node.inputs[int(key)]
        else:
            sock = next((s for s in node.inputs if s.identifier == key and s.enabled), None) \
                or next(s for s in node.inputs if s.name == key and s.enabled)
        if isinstance(val, bpy.types.NodeSocket):
            self.t.links.new(val, sock)
        elif isinstance(val, bpy.types.Node):
            self.t.links.new(val.outputs[0], sock)
        else:
            sock.default_value = val

    def attr(self, name):
        return self.n('Attribute', {'attribute_name': name})

    def math(self, op, a, b=0.0, clamp=False):
        node = self.n('Math', {'operation': op, 'use_clamp': clamp})
        self.set(node, '0', a)
        self.set(node, '1', b)
        return node.outputs[0]

    def vmath(self, op, a, b):
        node = self.n('VectorMath', {'operation': op})
        self.set(node, '0', a)
        self.set(node, '1', b)
        return node.outputs[0]

    def noise(self, vec, scale, detail=4.0, rough=0.55, dist=0.0):
        n = self.n('TexNoise', None, Vector=vec, Scale=scale, Detail=detail, Roughness=rough, Distortion=dist)
        return n.outputs[0]

    def voronoi(self, vec, scale, feature='F1', rand=1.0):
        n = self.n('TexVoronoi', {'feature': feature}, Vector=vec, Scale=scale, Randomness=rand)
        return n.outputs['Distance']

    def ramp(self, fac, lo, hi, out_lo=0.0, out_hi=1.0, smooth=True):
        n = self.n('MapRange', {'interpolation_type': 'SMOOTHSTEP' if smooth else 'LINEAR'})
        self.set(n, 'Value', fac)
        for k, val in (('From_Min', lo), ('From_Max', hi), ('To_Min', out_lo), ('To_Max', out_hi)):
            sock = [s for s in n.inputs if s.name == k.replace('_', ' ')][0]
            sock.default_value = val
        return n.outputs[0]

    def mix(self, fac, a, b, blend='MIX'):
        n = self.n('Mix', {'data_type': 'RGBA', 'blend_type': blend})
        for ident, val in (('Factor_Float', fac), ('A_Color', a), ('B_Color', b)):
            sock = next(s for s in n.inputs if s.identifier == ident)
            if isinstance(val, bpy.types.NodeSocket):
                self.t.links.new(val, sock)
            else:
                sock.default_value = (*val, 1.0) if isinstance(val, (tuple, list)) and len(val) == 3 else val
        return next(s for s in n.outputs if s.identifier == 'Result_Color')

    def bump(self, height, distance, strength=1.0, normal=None):
        n = self.n('Bump', None, Height=height, Distance=distance, Strength=strength)
        if normal is not None:
            self.set(n, 'Normal', normal)
        return n.outputs[0]

    def principled(self, **kw):
        return self.n('BsdfPrincipled', None, **kw)

    def surface(self, sock):
        self.t.links.new(sock.outputs[0] if isinstance(sock, bpy.types.Node) else sock, self.out.inputs['Surface'])

    def volume(self, sock):
        self.t.links.new(sock.outputs[0], self.out.inputs['Volume'])


def cached(fn):
    def wrap(*a, **k):
        key = (fn.__module__, fn.__name__) + a + tuple(sorted(k.items()))    # two sets may use the same name
        m = _cache.get(key)
        if m is None:
            m = _cache[key] = fn(*a, **k)
        return m
    return wrap


def _col(rgb):
    return (rgb[0], rgb[1], rgb[2], 1.0)


# ---------------------------------------------------------------- bird

def _barbs(t):
    """The single barbs of a vane from the mesh's feather coordinates: (alpha, height, tone per barb, edge 0..1)."""
    f = t.n('SeparateXYZ', None, Vector=t.attr('fuv').outputs['Vector'])
    b, out, luck = f.outputs['X'], f.outputs['Y'], f.outputs['Z']
    b = t.math('ADD', b, t.math('MULTIPLY', luck, 31.7))
    num = t.math('FLOOR', b)
    ridge = t.math('SUBTRACT', 1.0, t.math('ABSOLUTE', t.math('SUBTRACT', t.math('MULTIPLY', t.math('SUBTRACT', b, num), 2.0), 1.0)))
    chance = t.n('TexWhiteNoise', {'noise_dimensions': '2D'}, Vector=t.n('CombineXYZ', None, X=num, Y=t.math('MULTIPLY', luck, 77.0)).outputs[0])
    chance = chance.outputs['Value']
    slow = t.noise(t.n('CombineXYZ', None, X=t.math('MULTIPLY', b, 0.21), Y=t.math('MULTIPLY', luck, 57.0)).outputs[0], 1.0, 2.0, 0.6)
    # each barb ends where it likes, and toward its end stands clear of its neighbours
    end = t.math('SUBTRACT', 1.0, t.math('ADD', t.math('MULTIPLY', t.math('MULTIPLY', chance, chance), 0.15), t.math('MULTIPLY', t.ramp(slow, 0.52, 0.76), 0.20)))
    ends = t.math('GREATER_THAN', end, out)
    gap = t.ramp(out, 0.62, 1.0, 0.0, 0.50)
    apart = t.math('GREATER_THAN', ridge, t.math('MULTIPLY', gap, t.math('ADD', 0.35, t.math('MULTIPLY', slow, 1.2))))
    alpha = t.math('MULTIPLY', ends, apart)
    alpha = t.math('MAXIMUM', alpha, t.math('LESS_THAN', out, 0.02))
    return alpha, t.math('MULTIPLY', ridge, t.ramp(out, 0.0, 0.05)), chance, out


def _vane(t, base, rough, spec, sheen, through, coat=0.0):
    alpha, ridge, chance, out = _barbs(t)
    base = t.vmath('MULTIPLY', base, t.math('ADD', 0.90, t.math('MULTIPLY', chance, 0.16)))
    base = t.vmath('MULTIPLY', base, t.math('ADD', 0.74, t.math('MULTIPLY', t.ramp(ridge, 0.0, 0.7), 0.26)))
    base = t.mix(t.math('LESS_THAN', out, -0.5), base, t.vmath('MULTIPLY', base, (0.92, 0.84, 0.70)))      # the shaft
    normal = t.bump(ridge, 0.00016, 0.55)
    p = t.principled(Base_Color=base, Roughness=rough, Sheen_Weight=sheen, Sheen_Roughness=0.35, Specular_IOR_Level=spec, IOR=1.5,
                     Normal=normal, Coat_Weight=coat, Coat_Roughness=0.18)
    tr = t.n('BsdfTranslucent', None, Color=base, Normal=normal)
    mix = t.n('MixShader')
    t.set(mix, '0', through)
    t.set(mix, '1', p)
    t.set(mix, '2', tr)
    cut = t.n('MixShader')
    t.set(cut, '0', alpha)
    t.set(cut, '1', t.n('BsdfTransparent').outputs[0])
    t.set(cut, '2', mix.outputs[0])
    t.surface(cut)


@cached
def feather():
    """Short feathers of the head, neck and legs."""
    t = Tree('feather')
    rest = t.attr('rest').outputs['Vector']
    base = t.vmath('MULTIPLY', t.attr('col').outputs['Color'], t.ramp(t.noise(rest, 38.0, 5, 0.65), 0.32, 0.72, 0.84, 1.06))
    grime = t.ramp(t.noise(rest, 7.0, 6, 0.7), 0.50, 0.74)
    base = t.mix(grime, base, t.vmath('MULTIPLY', base, (0.66, 0.55, 0.40)))
    _vane(t, base, 0.50, 0.32, 0.25, 0.26)
    return t.m


@cached
def plume():
    """Body, wing and tail feathers. Colour, black primaries too, from the vertices; a hard winter's dirt over it."""
    t = Tree('plume')
    rest = t.attr('rest').outputs['Vector']
    base = t.vmath('MULTIPLY', t.attr('col').outputs['Color'], t.ramp(t.noise(rest, 26.0, 4, 0.6), 0.32, 0.72, 0.92, 1.05))
    grime = t.ramp(t.noise(rest, 6.0, 7, 0.72), 0.50, 0.74)
    base = t.mix(t.math('MULTIPLY', grime, 0.62), base, t.vmath('MULTIPLY', base, (0.66, 0.55, 0.40)))
    _vane(t, base, 0.47, 0.34, 0.18, 0.26)
    return t.m


@cached
def flight_wet():
    """Soaked black flight feathers on the crashed bird's flung wings: blackish brown under a film of water.
    The film takes the back moon, which is what lifts a black wing off wet black stones."""
    t = Tree('flight_wet')
    rest = t.attr('rest').outputs['Vector']
    base = t.vmath('MULTIPLY', t.attr('col').outputs['Color'], t.ramp(t.noise(rest, 26.0, 4, 0.6), 0.32, 0.72, 0.85, 1.05))
    _vane(t, base, 0.30, 0.60, 0.40, 0.06, 0.30)
    return t.m


@cached
def down():
    """Fine head and neck plumage, rendered as curves."""
    t = Tree('down')
    col = t.n('Attribute', {'attribute_name': 'col'}).outputs['Color']
    h = t.n('BsdfHairPrincipled', {'parametrization': 'COLOR'}, Color=col)
    t.set(h, 'Roughness', 0.42)
    t.set(h, 'Radial Roughness', 0.5)
    t.set(h, 'IOR', 1.5)
    d = t.n('BsdfDiffuse', None, Color=col)
    mix = t.n('MixShader')
    t.set(mix, '0', 0.45)
    t.set(mix, '1', h)
    t.set(mix, '2', d)
    t.surface(mix)
    return t.m


@cached
def skin(kind='bare'):
    """Bare skin, bill horn, pouch membrane and leg scales."""
    t = Tree('skin_' + kind)
    col = t.attr('col').outputs['Color']
    rest = t.attr('rest').outputs['Vector']
    cfg = {
        # roughness, coat, sss, sss scale, bump scale, bump dist, translucent
        'bare': (0.42, 0.25, 0.35, 0.006, 260.0, 0.0009, 0.0),
        'face': (0.40, 0.28, 0.30, 0.005, 260.0, 0.0006, 0.0),
        'bill': (0.34, 0.35, 0.20, 0.004, 90.0, 0.0006, 0.0),
        'nail': (0.20, 0.5, 0.10, 0.003, 140.0, 0.0005, 0.0),
        'pouch': (0.30, 0.45, 0.0, 0.006, 190.0, 0.0006, 0.30),
        'leg': (0.52, 0.10, 0.22, 0.004, 300.0, 0.0011, 0.0),
        'web': (0.44, 0.14, 0.0, 0.004, 210.0, 0.0009, 0.22),
    }[kind]
    rough, coat, sss, sscale, bs, bd, trans = cfg
    mott = t.ramp(t.noise(rest, 55.0, 5, 0.7), 0.3, 0.72, 0.72, 1.16)
    base = t.vmath('MULTIPLY', col, mott)
    blot = t.ramp(t.noise(rest, 17.0, 6, 0.7), 0.56, 0.74)
    base = t.mix(blot, base, t.vmath('MULTIPLY', base, (0.55, 0.38, 0.30)))
    freck = t.ramp(t.voronoi(rest, 210.0), 0.12, 0.30, 1.0, 0.0)
    if kind != 'face':
        base = t.mix(t.math('MULTIPLY', freck, t.ramp(t.noise(rest, 23.0), 0.5, 0.65)), base, (0.12, 0.05, 0.035))
    if kind == 'leg':
        cell = t.voronoi(rest, bs, 'DISTANCE_TO_EDGE')
        h = t.ramp(cell, 0.0, 0.16)
        base = t.mix(h, t.vmath('MULTIPLY', base, (0.45, 0.35, 0.3)), base)
    elif kind in ('bill', 'nail'):
        # long scratches and growth ridges along the bill
        stretched = t.vmath('MULTIPLY', rest, (0.15, 2.2, 2.2))
        h = t.noise(stretched, bs, 6, 0.6)
        scr = t.ramp(t.noise(t.vmath('MULTIPLY', rest, (0.2, 3.0, 3.0)), 120.0, 3), 0.62, 0.70)
        base = t.mix(t.math('MULTIPLY', scr, 0.5), base, (0.62, 0.55, 0.42))
    elif kind == 'face':
        # bare skin at the base, old scratched horn further out: attribute 'horn' goes from 0 to 1
        horn = t.attr('horn').outputs['Fac']
        buv = t.attr('buv').outputs['Vector']
        grain = t.noise(t.vmath('MULTIPLY', buv, (9.0, 210.0, 210.0)), 1.0, 6, 0.62)             # fibres along the bill
        broad = t.noise(t.vmath('MULTIPLY', buv, (3.0, 60.0, 60.0)), 1.0, 5, 0.6)
        warp = t.vmath('ADD', t.vmath('MULTIPLY', buv, (26.0, 120.0, 120.0)), t.vmath('MULTIPLY', t.n('TexNoise', None, Vector=buv, Scale=70.0).outputs['Color'], (1.6, 1.6, 1.6)))
        crack = t.math('MULTIPLY', t.ramp(t.voronoi(warp, 1.0, 'DISTANCE_TO_EDGE'), 0.0, 0.045, 1.0, 0.0), t.ramp(t.noise(buv, 28.0, 3), 0.50, 0.66))
        scr = t.ramp(t.noise(t.vmath('MULTIPLY', buv, (14.0, 420.0, 420.0)), 1.0, 2), 0.665, 0.70)
        flake = t.math('MULTIPLY', t.ramp(t.noise(buv, 95.0, 7, 0.72), 0.565, 0.60), t.ramp(t.noise(buv, 21.0, 3), 0.44, 0.60))
        dirt = t.math('MULTIPLY', t.ramp(broad, 0.46, 0.68), t.ramp(t.noise(buv, 16.0, 4), 0.35, 0.65))
        k = lambda q, amount: t.math('MULTIPLY', t.math('MULTIPLY', q, amount), horn)
        base = t.vmath('MULTIPLY', base, t.mix(horn, (1, 1, 1), t.n('CombineXYZ', None, **{q: t.ramp(grain, 0.30, 0.72, 0.66, 1.22) for q in 'XYZ'}).outputs[0]))
        base = t.mix(k(dirt, 0.55), base, (0.085, 0.062, 0.042))
        base = t.mix(k(flake, 0.70), base, (0.50, 0.42, 0.31))
        base = t.mix(k(scr, 0.50), base, (0.52, 0.45, 0.34))
        base = t.mix(k(crack, 0.80), base, (0.040, 0.022, 0.016))
        pores = t.ramp(t.voronoi(rest, 1700.0), 0.04, 0.36)
        fine = t.noise(rest, 620.0, 4, 0.65)
        h = t.math('ADD', t.math('MULTIPLY', t.math('SUBTRACT', 1.0, horn), t.math('ADD', t.math('MULTIPLY', pores, 0.30), t.math('MULTIPLY', fine, 0.85))),
                   t.math('MULTIPLY', horn, t.math('ADD', t.math('MULTIPLY', grain, 0.75), t.math('SUBTRACT', t.math('MULTIPLY', flake, 0.35), t.math('ADD', t.math('MULTIPLY', crack, 0.7), t.math('MULTIPLY', scr, 0.25))))))
        rough = t.math('ADD', t.math('MULTIPLY', t.math('SUBTRACT', 1.0, horn), 0.62),
                       t.math('MULTIPLY', horn, t.math('ADD', 0.30, t.math('ADD', t.math('MULTIPLY', dirt, 0.28), t.math('ADD', t.math('MULTIPLY', flake, 0.34), t.math('MULTIPLY', grain, 0.16))))))
        coat = t.math('MULTIPLY', horn, 0.16)
    elif kind in ('pouch', 'web'):
        vein = t.ramp(t.voronoi(t.vmath('ADD', rest, t.vmath('MULTIPLY', t.noise(rest, 30.0), (0.04, 0.04, 0.04))),
                                42.0, 'DISTANCE_TO_EDGE'), 0.0, 0.07, 1.0, 0.0)
        base = t.mix(t.math('MULTIPLY', vein, 0.50), base, t.vmath('MULTIPLY', base, (0.62, 0.24, 0.42)))
        h = t.noise(rest, bs, 4, 0.6)
        if kind == 'web':           # small plates down the toes, worn pale on their edges, dirt between them
            cell = t.ramp(t.voronoi(t.vmath('MULTIPLY', rest, (1.0, 1.0, 1.6)), 330.0, 'DISTANCE_TO_EDGE'), 0.0, 0.20)
            base = t.mix(cell, t.vmath('MULTIPLY', base, (0.48, 0.40, 0.36)), base)
            h = t.math('ADD', h, t.math('MULTIPLY', cell, 0.9))
        else:
            soil = t.ramp(t.noise(rest, 26.0, 6, 0.72), 0.48, 0.68)
            base = t.mix(t.math('MULTIPLY', soil, 0.62), base, (0.085, 0.052, 0.034))
    else:
        h = t.voronoi(rest, bs)
    rr = rough if kind == 'face' else t.ramp(t.noise(rest, 29.0, 4), 0.3, 0.7, rough * 0.65, rough * 1.55)
    normal = t.bump(h, bd, 0.9)
    p = t.principled(Base_Color=base, Roughness=rr, Coat_Weight=coat, Coat_Roughness=0.12,
                     Normal=normal, Specular_IOR_Level=0.55, IOR=1.45)
    if sss > 0:
        t.set(p, 'Subsurface Weight', sss)
        t.set(p, 'Subsurface Radius', (1.0, 0.45, 0.25))
        t.set(p, 'Subsurface Scale', sscale)
    if trans > 0:
        tr = t.n('BsdfTranslucent', None, Color=t.vmath('MULTIPLY', base, (1.05, 0.70, 0.55)), Normal=normal)
        mix = t.n('MixShader')
        t.set(mix, '0', trans)
        t.set(mix, '1', p)
        t.set(mix, '2', tr)
        t.surface(mix)
    else:
        t.surface(p)
    return t.m


@cached
def eye():
    t = Tree('eye')
    col = t.attr('col').outputs['Color']
    p = t.principled(Base_Color=col, Roughness=0.28, Coat_Weight=1.0, Coat_Roughness=0.015, Coat_IOR=1.5,
                     Specular_IOR_Level=0.3)
    t.surface(p)
    return t.m


@cached
def droplet():
    t = Tree('droplet')
    p = t.principled(Base_Color=(0.92, 0.94, 0.95, 1), Roughness=0.015, IOR=1.333, Transmission_Weight=1.0)
    t.surface(p)
    return t.m


# ---------------------------------------------------------------- jacket

@cached
def canvas():
    t = Tree('canvas')
    col = t.attr('col').outputs['Color']
    rest = t.attr('rest').outputs['Vector']
    # metres along and around the cloth. Not 'uv': Cycles takes that name for a real UV map and reads zero
    st = t.attr('cloth_uv').outputs['Vector']
    wx = t.math('SINE', t.math('MULTIPLY', t.n('SeparateXYZ', None, Vector=st).outputs['X'], 2600.0))
    wy = t.math('SINE', t.math('MULTIPLY', t.n('SeparateXYZ', None, Vector=st).outputs['Y'], 2600.0))
    weave = t.math('MULTIPLY', wx, wy)
    slub = t.noise(t.vmath('MULTIPLY', st, (220.0, 18.0, 1.0)), 1.0, 3)
    slub2 = t.noise(t.vmath('MULTIPLY', st, (18.0, 220.0, 1.0)), 1.0, 3)
    base = t.vmath('MULTIPLY', col, t.ramp(t.math('ADD', slub, slub2), 0.75, 1.3, 0.8, 1.16))
    blot = t.ramp(t.noise(rest, 9.0, 7, 0.72), 0.50, 0.68)
    base = t.mix(blot, base, t.vmath('MULTIPLY', base, (0.62, 0.48, 0.30)))
    ring = t.ramp(t.math('ABSOLUTE', t.math('SUBTRACT', t.noise(rest, 6.0, 5, 0.6, 0.4), 0.60)), 0.0, 0.012, 1.0, 0.0)
    base = t.mix(t.math('MULTIPLY', ring, 0.55), base, (0.14, 0.085, 0.035))
    spk = t.ramp(t.voronoi(rest, 120.0), 0.1, 0.24, 1.0, 0.0)
    base = t.mix(t.math('MULTIPLY', spk, t.ramp(t.noise(rest, 11.0), 0.52, 0.66)), base, (0.07, 0.045, 0.03))
    h = t.math('ADD', t.math('MULTIPLY', weave, 0.25), t.math('ADD', slub, slub2))
    n1 = t.bump(h, 0.0011, 0.8)
    n2 = t.bump(t.noise(rest, 55.0, 4, 0.6, 0.6), 0.004, 0.55, n1)
    p = t.principled(Base_Color=base, Roughness=0.88, Sheen_Weight=0.3, Sheen_Roughness=0.5, Normal=n2,
                     Specular_IOR_Level=0.25)
    t.surface(p)
    return t.m


@cached
def cotton():
    """Washed white drill: fine weave, soft creases, a few old brown tide marks. Vertex colour 'col',
    'cloth_uv' in m (see canvas() for why it is not 'uv')."""
    t = Tree('cotton')
    col = t.attr('col').outputs['Color']
    rest = t.attr('rest').outputs['Vector']
    st = t.attr('cloth_uv').outputs['Vector']
    wx = t.math('SINE', t.math('MULTIPLY', t.n('SeparateXYZ', None, Vector=st).outputs['X'], 3200.0))
    wy = t.math('SINE', t.math('MULTIPLY', t.n('SeparateXYZ', None, Vector=st).outputs['Y'], 3200.0))
    slub = t.noise(t.vmath('MULTIPLY', st, (260.0, 22.0, 1.0)), 1.0, 3)
    base = t.vmath('MULTIPLY', col, t.ramp(slub, 0.3, 0.7, 0.9, 1.07))
    blot = t.ramp(t.noise(rest, 13.0, 6, 0.7), 0.60, 0.72)
    base = t.mix(t.math('MULTIPLY', blot, 0.6), base, t.vmath('MULTIPLY', base, (0.66, 0.50, 0.28)))
    ring = t.ramp(t.math('ABSOLUTE', t.math('SUBTRACT', t.noise(rest, 8.0, 5, 0.6, 0.4), 0.62)), 0.0, 0.008, 1.0, 0.0)
    base = t.mix(t.math('MULTIPLY', ring, 0.5), base, (0.20, 0.12, 0.05))
    h = t.math('ADD', t.math('MULTIPLY', t.math('MULTIPLY', wx, wy), 0.25), slub)
    n1 = t.bump(h, 0.0008, 0.8)
    n2 = t.bump(t.noise(rest, 45.0, 4, 0.6, 0.6), 0.004, 0.5, n1)
    p = t.principled(Base_Color=base, Roughness=0.84, Sheen_Weight=0.25, Sheen_Roughness=0.5, Normal=n2,
                     Specular_IOR_Level=0.3)
    t.surface(p)
    return t.m


@cached
def leather():
    t = Tree('leather')
    col = t.attr('col').outputs['Color']
    rest = t.attr('rest').outputs['Vector']
    warp = t.vmath('ADD', rest, t.vmath('MULTIPLY', t.noise(rest, 90.0), (0.006, 0.006, 0.006)))
    grain = t.ramp(t.voronoi(warp, 330.0, 'DISTANCE_TO_EDGE'), 0.0, 0.25)
    wear = t.ramp(t.noise(rest, 31.0, 6, 0.7), 0.54, 0.72)
    base = t.vmath('MULTIPLY', col, t.ramp(t.noise(rest, 75.0, 4), 0.3, 0.7, 0.7, 1.3))
    base = t.mix(wear, base, t.vmath('ADD', t.vmath('MULTIPLY', base, (1.7, 1.55, 1.35)), (0.02, 0.012, 0.005)))
    crack = t.ramp(t.voronoi(warp, 70.0, 'DISTANCE_TO_EDGE'), 0.0, 0.035, 1.0, 0.0)
    base = t.mix(t.math('MULTIPLY', crack, 0.6), base, (0.012, 0.008, 0.005))
    n1 = t.bump(grain, 0.0007, 0.8)
    n2 = t.bump(t.noise(rest, 70.0, 3), 0.002, 0.6, n1)
    p = t.principled(Base_Color=base, Roughness=t.ramp(wear, 0.0, 1.0, 0.36, 0.62, False), Normal=n2,
                     Coat_Weight=0.12, Coat_Roughness=0.25, Specular_IOR_Level=0.5)
    t.surface(p)
    return t.m


@cached
def brass():
    t = Tree('brass')
    rest = t.attr('rest').outputs['Vector']
    tarn = t.ramp(t.noise(rest, 85.0, 6, 0.72), 0.44, 0.66)
    base = t.mix(tarn, (0.66, 0.45, 0.17), (0.10, 0.072, 0.032))
    green = t.ramp(t.noise(rest, 140.0, 4, 0.6), 0.62, 0.70)
    base = t.mix(t.math('MULTIPLY', green, tarn), base, (0.07, 0.17, 0.12))
    p = t.principled(Base_Color=base, Metallic=1.0, Roughness=t.ramp(tarn, 0.0, 1.0, 0.2, 0.55, False),
                     Normal=t.bump(t.noise(rest, 320.0, 3), 0.0004, 0.5))
    t.surface(p)
    return t.m


@cached
def plain(name, r, g, b, rough, metal=0.0):
    t = Tree(name)
    rest = t.attr('rest').outputs['Vector']
    base = t.vmath('MULTIPLY', (r, g, b), t.ramp(t.noise(rest, 60.0, 5, 0.7), 0.3, 0.7, 0.65, 1.25))
    p = t.principled(Base_Color=base, Roughness=rough, Metallic=metal,
                     Normal=t.bump(t.noise(rest, 400.0, 3), 0.0005, 0.6))
    t.surface(p)
    return t.m


@cached
def vcol(name, rough, bump_scale, bump_dist, metal=0.0, coat=0.0):
    """Matte-to-glossy material that takes its colour from the vertex attribute."""
    t = Tree(name)
    col = t.attr('col').outputs['Color']
    pos = t.n('NewGeometry').outputs['Position']
    base = t.vmath('MULTIPLY', col, t.ramp(t.noise(pos, 14.0, 7, 0.7), 0.3, 0.72, 0.72, 1.2))
    base = t.vmath('MULTIPLY', base, t.ramp(t.noise(pos, 140.0, 3, 0.6), 0.3, 0.7, 0.86, 1.12))
    rr = t.ramp(t.noise(pos, 5.0, 5), 0.35, 0.68, rough * 0.6, min(rough * 1.35, 1.0))
    p = t.principled(Base_Color=base, Roughness=rr, Metallic=metal, Coat_Weight=coat, Coat_Roughness=0.08,
                     Normal=t.bump(t.noise(pos, bump_scale, 4, 0.65), bump_dist, 0.8))
    t.surface(p)
    return t.m


# ---------------------------------------------------------------- rooms

@cached
def padding():
    t = Tree('padding')
    col = t.attr('col').outputs['Color']
    pos = t.n('NewGeometry').outputs['Position']
    uv = t.attr('uv').outputs['Vector']
    sep = t.n('SeparateXYZ', None, Vector=uv)
    wx = t.math('SINE', t.math('MULTIPLY', sep.outputs['X'], 1250.0))
    wy = t.math('SINE', t.math('MULTIPLY', sep.outputs['Y'], 1250.0))
    weave = t.math('MULTIPLY', wx, wy)
    fine = t.noise(pos, 120.0, 4, 0.65)
    base = t.vmath('MULTIPLY', col, t.ramp(fine, 0.3, 0.7, 0.82, 1.13))
    blot = t.ramp(t.noise(pos, 5.5, 8, 0.72), 0.52, 0.66)
    base = t.mix(blot, base, t.vmath('MULTIPLY', base, (0.66, 0.54, 0.36)))
    ring = t.ramp(t.math('ABSOLUTE', t.math('SUBTRACT', t.noise(pos, 3.1, 6, 0.62, 0.5), 0.6)), 0.0, 0.01, 1.0, 0.0)
    base = t.mix(t.math('MULTIPLY', ring, 0.6), base, (0.055, 0.036, 0.016))
    crack = t.ramp(t.voronoi(t.vmath('ADD', pos, t.vmath('MULTIPLY', t.noise(pos, 22.0), (0.05, 0.05, 0.05))),
                             16.0, 'DISTANCE_TO_EDGE'), 0.0, 0.016, 1.0, 0.0)
    crack = t.math('MULTIPLY', crack, t.ramp(t.noise(pos, 2.6), 0.50, 0.62))
    base = t.mix(t.math('MULTIPLY', crack, 0.75), base, (0.03, 0.022, 0.012))
    wrinkle = t.noise(pos, 24.0, 5, 0.6, 0.8)
    n1 = t.bump(t.math('ADD', t.math('MULTIPLY', weave, 0.3), fine), 0.0016, 0.8)
    n2 = t.bump(wrinkle, 0.012, 0.5, n1)
    n3 = t.bump(crack, -0.002, 0.8, n2)
    p = t.principled(Base_Color=base, Roughness=t.ramp(t.noise(pos, 4.0, 4), 0.35, 0.65, 0.5, 0.82),
                     Normal=n3, Specular_IOR_Level=0.4, Sheen_Weight=0.2)
    t.surface(p)
    return t.m


@cached
def tile_glaze():
    from . import ruin
    return ruin.glaze()


@cached
def tile_glaze_v2():
    """Glazed ceramic: crazing, chips of dirt, wet gloss variation."""
    t = Tree('tile')
    col = t.attr('col').outputs['Color']
    pos = t.n('NewGeometry').outputs['Position']
    base = t.vmath('MULTIPLY', col, t.ramp(t.noise(pos, 9.0, 6, 0.68), 0.3, 0.72, 0.72, 1.16))
    craze = t.ramp(t.voronoi(t.vmath('ADD', pos, t.vmath('MULTIPLY', t.noise(pos, 18.0), (0.05, 0.05, 0.05))),
                             26.0, 'DISTANCE_TO_EDGE'), 0.0, 0.012, 1.0, 0.0)
    craze = t.math('MULTIPLY', craze, t.ramp(t.noise(pos, 3.3), 0.44, 0.58))
    base = t.mix(t.math('MULTIPLY', craze, 0.7), base, (0.045, 0.032, 0.018))
    dirt = t.ramp(t.noise(pos, 3.6, 8, 0.74), 0.50, 0.70)
    base = t.mix(t.math('MULTIPLY', dirt, 0.8), base, (0.07, 0.052, 0.027))
    rr = t.ramp(t.noise(pos, 11.0, 6, 0.7), 0.36, 0.7, 0.17, 0.52)
    rr = t.math('ADD', rr, t.math('MULTIPLY', dirt, 0.35))
    n1 = t.bump(t.noise(pos, 17.0, 3), 0.0016, 0.4)
    n2 = t.bump(craze, -0.0008, 0.9, n1)
    p = t.principled(Base_Color=base, Roughness=rr, Normal=n2, IOR=1.52, Specular_IOR_Level=0.55)
    t.surface(p)
    return t.m


@cached
def rust():
    from . import ruin
    return ruin.rusted()


@cached
def rust_v2():
    t = Tree('rust')
    col = t.attr('col').outputs['Color']      # paint colour that is left
    pos = t.n('NewGeometry').outputs['Position']
    mask = t.ramp(t.noise(pos, 6.5, 9, 0.72), 0.49, 0.56)
    streak = t.ramp(t.noise(t.vmath('MULTIPLY', pos, (22.0, 22.0, 1.8)), 1.0, 5, 0.65), 0.52, 0.68)
    mask = t.math('MAXIMUM', mask, t.math('MULTIPLY', streak, 0.85))
    rcol = t.mix(t.noise(pos, 48.0, 5, 0.7), (0.035, 0.014, 0.006), (0.27, 0.10, 0.028))
    base = t.mix(mask, col, rcol)
    h = t.math('ADD', t.math('MULTIPLY', t.noise(pos, 130.0, 5, 0.7), mask), t.math('SUBTRACT', 1.0, mask))
    p = t.principled(Base_Color=base, Roughness=t.ramp(mask, 0.0, 1.0, 0.3, 0.82, False),
                     Metallic=t.ramp(mask, 0.0, 1.0, 0.55, 0.15, False), Normal=t.bump(h, 0.002, 0.9))
    t.surface(p)
    return t.m


@cached
def water():
    from . import ruin
    return ruin.foul_water()


@cached
def water_v2():
    t = Tree('water')
    pos = t.n('NewGeometry').outputs['Position']
    ripple = t.noise(t.vmath('MULTIPLY', pos, (1.0, 1.0, 1.0)), 7.0, 3, 0.5, 0.7)
    normal = t.bump(ripple, 0.0045, 0.35)
    fres = t.n('Fresnel', None, IOR=1.33, Normal=normal)
    boost = t.ramp(fres.outputs[0], 0.0, 1.0, 0.045, 1.0, False)
    gl = t.principled(Base_Color=(0.9, 0.93, 0.92, 1), Metallic=1.0, Roughness=0.012, Normal=normal)
    tr = t.n('BsdfTransparent', None, Color=(0.72, 0.74, 0.68, 1))
    mix = t.n('MixShader')
    t.set(mix, '0', boost)
    t.set(mix, '1', tr)
    t.set(mix, '2', gl)
    t.surface(mix)
    return t.m


@cached
def emission(name, r, g, b, strength):
    t = Tree(name)
    e = t.n('Emission', None, Color=(r, g, b, 1), Strength=strength)
    t.surface(e)
    return t.m


@cached
def haze(density, aniso=0.35):
    t = Tree('haze%g' % density)
    v = t.n('VolumePrincipled', None, Color=(0.75, 0.8, 0.82, 1), Density=density, Anisotropy=aniso)
    t.volume(v)
    return t.m


# ---------------------------------------------------------------- guards, and eyes close to

@cached
def serge():
    """Dark wool uniform cloth: twill ribs, a little nap and wear. Vertex colour 'col', 'cloth_uv' in m."""
    t = Tree('serge')
    col = t.attr('col').outputs['Color']
    rest = t.attr('rest').outputs['Vector']
    st = t.attr('cloth_uv').outputs['Vector']
    sep = t.n('SeparateXYZ', None, Vector=st)
    twill = t.math('SINE', t.math('MULTIPLY', t.math('ADD', sep.outputs['X'], sep.outputs['Y']), 1900.0))
    fine = t.noise(rest, 220.0, 3, 0.6)
    base = t.vmath('MULTIPLY', col, t.ramp(fine, 0.3, 0.7, 0.8, 1.2))
    wear = t.ramp(t.noise(rest, 14.0, 6, 0.7), 0.55, 0.75)
    base = t.mix(t.math('MULTIPLY', wear, 0.45), base, t.vmath('ADD', base, (0.014, 0.017, 0.022)))
    h = t.math('ADD', t.math('MULTIPLY', twill, 0.35), fine)
    n1 = t.bump(h, 0.0007, 0.8)
    n2 = t.bump(t.noise(rest, 45.0, 4, 0.6, 0.6), 0.004, 0.5, n1)
    p = t.principled(Base_Color=base, Roughness=0.78, Sheen_Weight=0.2, Sheen_Roughness=0.4, Normal=n2,
                     Specular_IOR_Level=0.3)
    t.set(p, 'Sheen Tint', (0.22, 0.28, 0.40, 1.0))
    t.surface(p)
    return t.m


@cached
def eye_wet():
    """A close-up eye. The lamps give only a broad soft sheen (no mirror coat, so no hard squares in it);
    the catchlights are painted on, attribute 'glint', and glow a little."""
    t = Tree('eye_wet')
    col = t.attr('col').outputs['Color']
    glint = t.attr('glint').outputs['Fac']
    p = t.principled(Base_Color=col, Roughness=0.36, Specular_IOR_Level=0.2, IOR=1.4)
    e = t.n('Emission', None, Color=(1.0, 0.94, 0.86, 1.0), Strength=glint)
    add = t.n('AddShader')
    t.set(add, '0', p)
    t.set(add, '1', e)
    t.surface(add)
    return t.m


@cached
def skin_matte():
    """Bare skin close to: matte and finely pored. Vertex colour 'col'; textures in the bird's own metres."""
    t = Tree('skin_matte')
    col = t.attr('col').outputs['Color']
    rest = t.attr('rest').outputs['Vector']
    pores = t.ramp(t.voronoi(rest, 2500.0), 0.04, 0.34)      # 0 in the pit of a pore
    base = t.vmath('MULTIPLY', col, t.ramp(t.noise(rest, 650.0, 4, 0.65), 0.3, 0.7, 0.84, 1.15))
    base = t.mix(pores, t.vmath('MULTIPLY', base, (0.76, 0.68, 0.64)), base)
    n1 = t.bump(pores, 0.00024, 0.8)
    n2 = t.bump(t.noise(rest, 900.0, 3), 0.00030, 0.5, n1)
    p = t.principled(Base_Color=base, Roughness=0.62, Specular_IOR_Level=0.42, Normal=n2, IOR=1.45)
    t.set(p, 'Subsurface Weight', 0.2)
    t.set(p, 'Subsurface Radius', (1.0, 0.45, 0.25))
    t.set(p, 'Subsurface Scale', 0.002)
    t.surface(p)
    return t.m


@cached
def slick():
    """Near-black plumage, soaked through: the barbs lie together and hold a skin of water."""
    t = Tree('slick')
    rest = t.attr('rest').outputs['Vector']
    base = t.vmath('MULTIPLY', t.attr('col').outputs['Color'], t.ramp(t.noise(rest, 26.0, 4, 0.6), 0.32, 0.72, 0.75, 1.20))
    _vane(t, base, 0.34, 0.52, 0.10, 0.05, 0.28)
    return t.m


@cached
def slick_down():
    t = Tree('slick_down')
    col = t.n('Attribute', {'attribute_name': 'col'}).outputs['Color']
    h = t.n('BsdfHairPrincipled', {'parametrization': 'COLOR'}, Color=col)
    t.set(h, 'Roughness', 0.24)
    t.set(h, 'Radial Roughness', 0.35)
    t.set(h, 'Coat', 0.35)
    t.set(h, 'IOR', 1.5)
    t.surface(h)
    return t.m


@cached
def smoked():
    t = Tree('smoked')
    p = t.principled(Base_Color=t.attr('col').outputs['Color'], Roughness=0.035, Specular_IOR_Level=1.0, IOR=1.7,
                     Normal=t.bump(t.noise(t.attr('rest').outputs['Vector'], 260.0, 3), 0.00010, 0.25))
    t.surface(p)
    return t.m


def oilskin(letters):
    """Black waxed canvas in the rain: creased, scuffed brown on the ridges and hems, running with water. `letters` is the
    stencil's image, laid on in thin white paint that has cracked and half gone. 'cloth_uv' in metres, 'edge' metres
    from the nearest edge."""
    key = ('oilskin', letters.name)
    if key in _cache:
        return _cache[key]
    t = Tree('oilskin')
    rest = t.attr('rest').outputs['Vector']
    st = t.attr('cloth_uv').outputs['Vector']
    edge = t.attr('edge').outputs['Fac']
    sep = t.n('SeparateXYZ', None, Vector=st)
    # fine creases: ridged noise at two sizes, the way waxed cloth cracks
    warp = t.vmath('ADD', st, t.vmath('MULTIPLY', t.n('TexNoise', None, Vector=st, Scale=14.0).outputs['Color'], (0.030, 0.030, 0.0)))
    c1 = t.math('ABSOLUTE', t.math('SUBTRACT', t.noise(warp, 34.0, 4, 0.55), 0.5))
    c2 = t.math('ABSOLUTE', t.math('SUBTRACT', t.noise(warp, 105.0, 3, 0.55), 0.5))
    crease = t.math('ADD', t.ramp(c1, 0.0, 0.050, 1.0, 0.0), t.math('MULTIPLY', t.ramp(c2, 0.0, 0.055, 1.0, 0.0), 0.45))
    patchy = t.ramp(t.noise(st, 6.5, 6, 0.7), 0.40, 0.66)
    crease = t.math('MULTIPLY', crease, t.math('ADD', 0.25, patchy))
    weave = t.math('MULTIPLY', t.math('SINE', t.math('MULTIPLY', sep.outputs['X'], 3400.0)), t.math('SINE', t.math('MULTIPLY', sep.outputs['Y'], 3400.0)))
    base = t.mix(patchy, (0.0075, 0.0070, 0.0072), (0.0170, 0.0145, 0.0125))
    base = t.mix(t.math('MULTIPLY', t.math('MINIMUM', crease, 1.0), 0.62), base, (0.058, 0.043, 0.031))
    worn = t.math('MULTIPLY', t.ramp(edge, 0.0, 0.016, 1.0, 0.0), t.ramp(t.noise(st, 55.0, 5, 0.7), 0.38, 0.62))
    base = t.mix(t.math('MULTIPLY', worn, 0.8), base, (0.075, 0.056, 0.040))
    # mud thrown up from the road
    pos = t.n('SeparateXYZ', None, Vector=rest).outputs['Z']
    mud = t.math('MULTIPLY', t.ramp(pos, 0.08, 0.30, 1.0, 0.0), t.ramp(t.noise(st, 42.0, 7, 0.72), 0.47, 0.58))
    base = t.mix(t.math('MULTIPLY', mud, 0.85), base, (0.060, 0.045, 0.031))
    salt = t.ramp(t.math('ABSOLUTE', t.math('SUBTRACT', t.noise(st, 5.0, 5, 0.6, 0.5), 0.56)), 0.0, 0.010, 1.0, 0.0)
    base = t.mix(t.math('MULTIPLY', salt, 0.16), base, (0.14, 0.13, 0.12))
    # the letters: centred 0.47 m down the back
    place = t.vmath('ADD', t.vmath('MULTIPLY', st, (2560.0 / 1536.0, -2560.0 / 768.0, 0.0)), (0.5, 0.5 + 0.405 * 2560.0 / 768.0, 0.0))
    tex = t.n('TexImage', {'extension': 'CLIP', 'interpolation': 'Cubic'}, Vector=place)
    tex.image = letters
    gone = t.math('MULTIPLY', t.ramp(t.noise(st, 90.0, 6, 0.75), 0.36, 0.47), t.ramp(crease, 0.35, 0.80, 1.0, 0.25))
    thin = t.ramp(t.noise(st, 17.0, 4, 0.6), 0.28, 0.62, 0.45, 0.94)
    paint = t.math('MULTIPLY', t.math('MULTIPLY', tex.outputs['Color'], gone), thin)
    base = t.mix(paint, base, (0.47, 0.445, 0.385))
    # water: runs down in tracks, stands in beads
    runs = t.ramp(t.noise(t.vmath('MULTIPLY', st, (95.0, 5.0, 1.0)), 1.0, 4, 0.6), 0.50, 0.64)
    bead = t.voronoi(t.vmath('MULTIPLY', st, (1.0, 0.72, 1.0)), 175.0)
    bead = t.math('MULTIPLY', t.ramp(bead, 0.05, 0.34, 1.0, 0.0), t.ramp(t.noise(st, 60.0, 3), 0.46, 0.60))
    wet = t.math('MAXIMUM', runs, bead)
    rough = t.math('SUBTRACT', t.math('ADD', 0.50, t.math('MULTIPLY', crease, 0.12)), t.math('MULTIPLY', wet, 0.34))
    rough = t.math('ADD', rough, t.math('MULTIPLY', t.math('MAXIMUM', paint, mud), 0.16), True)
    seam = t.math('ABSOLUTE', t.math('SUBTRACT', edge, 0.017))
    stitch = t.math('MULTIPLY', t.ramp(seam, 0.0, 0.0022, 1.0, 0.0), t.ramp(t.math('SINE', t.math('MULTIPLY', t.math('ADD', sep.outputs['X'], sep.outputs['Y']), 620.0)), -0.2, 0.2))
    n1 = t.bump(t.math('ADD', weave, t.noise(st, 700.0, 2)), 0.00016, 0.5)
    n2 = t.bump(t.math('SUBTRACT', t.math('MULTIPLY', t.noise(warp, 30.0, 5, 0.6), 1.4), t.math('MULTIPLY', crease, 0.55)), 0.0026, 0.65, n1)
    n3 = t.bump(t.math('ADD', t.math('MULTIPLY', bead, 1.0), t.math('ADD', t.math('MULTIPLY', runs, 0.35), stitch)), 0.0011, 0.9, n2)
    p = t.principled(Base_Color=base, Roughness=rough, Specular_IOR_Level=0.55, IOR=1.5, Normal=n3,
                     Coat_Weight=t.math('ADD', 0.12, t.math('MULTIPLY', wet, 0.75)), Coat_Roughness=0.07)
    t.surface(p)
    _cache[key] = t.m
    return t.m


@cached
def foul_canvas():
    """The attendants' aprons: white drill once. Brown tide marks over older ones, rust, grease wiped off in streaks, and
    down the middle the dark spatter nobody has got out. 'cloth_uv' in metres, 'edge' metres from the nearest edge."""
    t = Tree('foul_canvas')
    st = t.attr('cloth_uv').outputs['Vector']
    edge = t.attr('edge').outputs['Fac']
    sep = t.n('SeparateXYZ', None, Vector=st)
    wx = t.math('SINE', t.math('MULTIPLY', sep.outputs['X'], 3000.0))
    wy = t.math('SINE', t.math('MULTIPLY', sep.outputs['Y'], 3000.0))
    slub = t.math('ADD', t.noise(t.vmath('MULTIPLY', st, (260.0, 20.0, 1.0)), 1.0, 3), t.noise(t.vmath('MULTIPLY', st, (20.0, 260.0, 1.0)), 1.0, 3))
    base = t.vmath('MULTIPLY', (0.36, 0.325, 0.255), t.ramp(slub, 0.75, 1.3, 0.80, 1.14))
    old = t.ramp(t.noise(st, 7.0, 7, 0.7, 0.3), 0.40, 0.62)
    base = t.mix(t.math('MULTIPLY', old, 0.75), base, (0.155, 0.112, 0.066))
    for scale, at, tone in ((5.0, 0.57, (0.10, 0.060, 0.026)), (9.0, 0.60, (0.12, 0.070, 0.032)), (3.4, 0.52, (0.085, 0.055, 0.030))):
        ring = t.ramp(t.math('ABSOLUTE', t.math('SUBTRACT', t.noise(t.vmath('ADD', st, (scale, 0.0, 0.0)), scale, 5, 0.62, 0.4), at)), 0.0, 0.010, 1.0, 0.0)
        base = t.mix(t.math('MULTIPLY', ring, 0.62), base, tone)
    wiped = t.math('MULTIPLY', t.ramp(t.noise(t.vmath('MULTIPLY', st, (13.0, 62.0, 1.0)), 1.0, 5, 0.65, 0.8), 0.54, 0.66), t.ramp(t.math('ABSOLUTE', sep.outputs['X']), 0.02, 0.15, 1.0, 0.1))
    base = t.mix(t.math('MULTIPLY', wiped, 0.80), base, (0.040, 0.026, 0.020))
    mid = t.ramp(t.math('ABSOLUTE', sep.outputs['X']), 0.03, 0.17, 1.0, 0.0)
    blood = t.math('MULTIPLY', t.ramp(t.noise(st, 16.0, 8, 0.70, 0.6), 0.505, 0.545), mid)
    drops = t.math('MULTIPLY', t.ramp(t.voronoi(st, 85.0), 0.10, 0.17, 1.0, 0.0), t.math('MULTIPLY', t.ramp(t.noise(st, 13.0, 3), 0.46, 0.60), mid))
    trails = t.math('MULTIPLY', t.ramp(t.noise(t.vmath('MULTIPLY', st, (70.0, 4.0, 1.0)), 1.0, 4, 0.6), 0.60, 0.66), mid)
    stain = t.math('MAXIMUM', t.math('MAXIMUM', blood, drops), t.math('MULTIPLY', trails, 0.8))
    base = t.mix(t.math('MULTIPLY', stain, 0.95), base, t.mix(t.ramp(t.noise(st, 60.0, 3), 0.35, 0.65), (0.050, 0.0110, 0.0070), (0.020, 0.0080, 0.0060)))
    damp = t.ramp(sep.outputs['Y'], 0.22, 0.42)
    base = t.mix(t.math('MULTIPLY', damp, 0.62), base, (0.050, 0.040, 0.029))
    base = t.mix(t.math('MULTIPLY', t.ramp(edge, 0.0, 0.010, 1.0, 0.0), 0.5), base, (0.060, 0.045, 0.032))
    h = t.math('ADD', t.math('MULTIPLY', t.math('MULTIPLY', wx, wy), 0.25), slub)
    n1 = t.bump(h, 0.0010, 0.8)
    n2 = t.bump(t.noise(st, 48.0, 5, 0.62, 0.8), 0.0045, 0.65, n1)
    rough = t.math('SUBTRACT', 0.90, t.math('ADD', t.math('MULTIPLY', damp, 0.30), t.math('MULTIPLY', stain, 0.30)))
    p = t.principled(Base_Color=base, Roughness=rough, Sheen_Weight=0.15, Sheen_Roughness=0.5, Normal=n2, Specular_IOR_Level=0.32)
    t.surface(p)
    return t.m


@cached
def iron():
    """Buckles, rivets, keys and chain: plated steel long since gone to rust and grease, bright only where it rubs."""
    t = Tree('iron')
    rest = t.attr('rest').outputs['Vector']
    rust_ = t.ramp(t.noise(rest, 120.0, 7, 0.74), 0.40, 0.60)
    deep = t.ramp(t.noise(rest, 46.0, 5, 0.7), 0.46, 0.64)
    base = t.mix(rust_, (0.23, 0.215, 0.195), (0.060, 0.030, 0.016))
    base = t.mix(t.math('MULTIPLY', deep, 0.8), base, (0.026, 0.014, 0.009))
    scr = t.ramp(t.noise(t.vmath('MULTIPLY', rest, (60.0, 900.0, 900.0)), 1.0, 2), 0.63, 0.68)
    base = t.mix(t.math('MULTIPLY', scr, 0.6), base, (0.40, 0.385, 0.36))
    k = t.math('MAXIMUM', rust_, deep)
    p = t.principled(Base_Color=base, Metallic=t.ramp(k, 0.0, 1.0, 0.96, 0.22, False), Roughness=t.ramp(k, 0.0, 1.0, 0.30, 0.78, False),
                     Normal=t.bump(t.math('ADD', t.noise(rest, 420.0, 4, 0.7), rust_), 0.00055, 0.7))
    t.surface(p)
    return t.m
