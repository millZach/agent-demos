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
        key = (fn.__name__,) + a + tuple(sorted(k.items()))
        m = _cache.get(key)
        if m is None:
            m = _cache[key] = fn(*a, **k)
        return m
    return wrap


def _col(rgb):
    return (rgb[0], rgb[1], rgb[2], 1.0)


# ---------------------------------------------------------------- bird

@cached
def feather():
    t = Tree('feather')
    col = t.attr('col').outputs['Color']
    rest = t.attr('rest').outputs['Vector']
    mott = t.ramp(t.noise(rest, 38.0, 5, 0.65), 0.32, 0.72, 0.78, 1.08)
    base = t.vmath('MULTIPLY', col, mott)
    grime = t.ramp(t.noise(rest, 7.0, 6, 0.7), 0.50, 0.74)
    base = t.mix(grime, base, t.vmath('MULTIPLY', base, (0.62, 0.50, 0.34)))
    p = t.principled(Base_Color=base, Roughness=0.46, Sheen_Weight=0.35, Sheen_Roughness=0.4,
                     Specular_IOR_Level=0.35, IOR=1.5)
    tr = t.n('BsdfTranslucent', None, Color=base)
    mix = t.n('MixShader')
    t.set(mix, '0', 0.16)
    t.set(mix, '1', p)
    t.set(mix, '2', tr)
    t.surface(mix)
    return t.m


@cached
def plume():
    """Body, wing and tail feathers of a clean white bird: like feather(), nearly without the mottle and
    grime, a little silkier. Takes its colour (black primaries too) from the vertex attribute."""
    t = Tree('plume')
    col = t.attr('col').outputs['Color']
    rest = t.attr('rest').outputs['Vector']
    base = t.vmath('MULTIPLY', col, t.ramp(t.noise(rest, 26.0, 4, 0.6), 0.32, 0.72, 0.95, 1.05))
    grime = t.ramp(t.noise(rest, 7.0, 6, 0.7), 0.60, 0.80)
    base = t.mix(t.math('MULTIPLY', grime, 0.35), base, t.vmath('MULTIPLY', base, (0.80, 0.72, 0.58)))
    p = t.principled(Base_Color=base, Roughness=0.52, Sheen_Weight=0.25, Sheen_Roughness=0.35,
                     Specular_IOR_Level=0.35, IOR=1.5)
    tr = t.n('BsdfTranslucent', None, Color=base)
    mix = t.n('MixShader')
    t.set(mix, '0', 0.18)
    t.set(mix, '1', p)
    t.set(mix, '2', tr)
    t.surface(mix)
    return t.m


@cached
def flight_wet():
    """Soaked black flight feathers on the crashed bird's flung wings: blackish brown under a film of water.
    The film takes the back moon, which is what lifts a black wing off wet black stones."""
    t = Tree('flight_wet')
    col = t.attr('col').outputs['Color']
    rest = t.attr('rest').outputs['Vector']
    base = t.vmath('MULTIPLY', col, t.ramp(t.noise(rest, 26.0, 4, 0.6), 0.32, 0.72, 0.85, 1.05))
    p = t.principled(Base_Color=base, Roughness=0.30, Specular_IOR_Level=0.60, IOR=1.5, Sheen_Weight=0.55,
                     Sheen_Roughness=0.35, Coat_Weight=0.30, Coat_Roughness=0.22)
    t.surface(p)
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
        'leg': (0.38, 0.35, 0.25, 0.006, 150.0, 0.0016, 0.0),
        'web': (0.34, 0.45, 0.0, 0.004, 170.0, 0.0007, 0.32),
    }[kind]
    rough, coat, sss, sscale, bs, bd, trans = cfg
    mott = t.ramp(t.noise(rest, 55.0, 5, 0.7), 0.3, 0.72, 0.72, 1.16)
    base = t.vmath('MULTIPLY', col, mott)
    blot = t.ramp(t.noise(rest, 17.0, 6, 0.7), 0.56, 0.74)
    base = t.mix(blot, base, t.vmath('MULTIPLY', base, (0.55, 0.38, 0.30)))
    freck = t.ramp(t.voronoi(rest, 210.0), 0.12, 0.30, 1.0, 0.0)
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
        # bare skin at the base, scratched horn further out: attribute 'horn' goes from 0 to 1
        horn = t.attr('horn').outputs['Fac']
        scr = t.ramp(t.noise(t.vmath('MULTIPLY', rest, (0.2, 3.0, 3.0)), 120.0, 3), 0.62, 0.70)
        base = t.mix(t.math('MULTIPLY', t.math('MULTIPLY', scr, 0.5), horn), base, (0.62, 0.55, 0.42))
        h = t.noise(t.vmath('MULTIPLY', rest, (0.15, 2.2, 2.2)), 90.0, 6, 0.6)
    elif kind in ('pouch', 'web'):
        vein = t.ramp(t.voronoi(t.vmath('ADD', rest, t.vmath('MULTIPLY', t.noise(rest, 30.0), (0.04, 0.04, 0.04))),
                                42.0, 'DISTANCE_TO_EDGE'), 0.0, 0.07, 1.0, 0.0)
        base = t.mix(t.math('MULTIPLY', vein, 0.55), base, (0.30, 0.055, 0.045))
        h = t.noise(rest, bs, 4, 0.6)
    else:
        h = t.voronoi(rest, bs)
    rr = t.ramp(t.noise(rest, 29.0, 4), 0.3, 0.7, rough * 0.65, rough * 1.55)
    normal = t.bump(h, bd, 0.9)
    p = t.principled(Base_Color=base, Roughness=rr, Coat_Weight=coat, Coat_Roughness=0.12,
                     Normal=normal, Specular_IOR_Level=0.55, IOR=1.45)
    if sss > 0:
        t.set(p, 'Subsurface Weight', sss)
        t.set(p, 'Subsurface Radius', (1.0, 0.45, 0.25))
        t.set(p, 'Subsurface Scale', sscale)
    if trans > 0:
        tr = t.n('BsdfTranslucent', None, Color=t.vmath('MULTIPLY', base, (1.35, 0.75, 0.55)), Normal=normal)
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
    p = t.principled(Base_Color=base, Roughness=0.70, Specular_IOR_Level=0.28, Normal=n2, IOR=1.45)
    t.set(p, 'Subsurface Weight', 0.2)
    t.set(p, 'Subsurface Radius', (1.0, 0.45, 0.25))
    t.set(p, 'Subsurface Scale', 0.002)
    t.surface(p)
    return t.m
