"""Joinery materials: old pine, milk paint, waxed mahogany and walnut, dark oak, ebony, brass, iron, tin, paper, old glass."""
import bpy, glob
import numpy as np
T = '/root/work/alice/tex/'
_c = {}


def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple((v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4) for v in c) + (1,)


def img(path, data=False):
    i = bpy.data.images.load(path, check_existing=True)
    if data: i.colorspace_settings.name = 'Non-Color'
    return i


def find(t, kind):
    k = {'col': ['_diff_2k.jpg', 'Color.jpg'], 'nor': ['_nor_gl_2k.jpg', 'NormalGL.jpg'], 'rough': ['_rough_2k.jpg', 'Roughness.jpg']}[kind]
    for s in k:
        f = glob.glob(T + t + '/*' + s)
        if f: return f[0]
    raise FileNotFoundError(t + ' ' + kind)


_st = {}


def stats(path):
    if path not in _st:
        i = bpy.data.images.load(path); i.scale(256, 256); a = np.empty(256 * 256 * 4, 'f'); i.pixels.foreach_get(a); bpy.data.images.remove(i)
        a = a.reshape(-1, 4)[:, :3]
        a = a @ np.array([.2126, .7152, .0722]); _st[path] = (float(a.mean()), float(a.std()))
    return _st[path]


class NT:
    def __init__(self, name):
        self.m = bpy.data.materials.new(name); self.m.use_nodes = True; self.t = self.m.node_tree; self.b = self.t.nodes['Principled BSDF']
        self.out = self.t.nodes['Material Output']

    def n(self, typ, **k):
        o = self.t.nodes.new('ShaderNode' + typ)
        for a, v in k.items(): setattr(o, a, v)
        return o

    def l(self, a, b): self.t.links.new(a, b)

    def s(self, sock, v):
        if isinstance(v, bpy.types.NodeSocket): self.l(v, sock)
        else: sock.default_value = v

    def math(self, op, a, b=0., c=0., clamp=False):
        o = self.n('Math', operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b, c)): self.s(o.inputs[i], v)
        return o.outputs[0]

    def mr(self, v, a, b, c=0., d=1., smooth=True):
        o = self.n('MapRange', interpolation_type='SMOOTHSTEP' if smooth else 'LINEAR')
        for i, x in enumerate((v, a, b, c, d)): self.s(o.inputs[i], x)
        return o.outputs[0]

    def mix(self, f, a, b, mode='MIX'):
        o = self.n('Mix', data_type='RGBA', blend_type=mode); self.s(o.inputs[0], f); self.s(o.inputs[6], a); self.s(o.inputs[7], b); return o.outputs[2]

    def attr(self, name): return self.n('Attribute', attribute_name=name)

    def noise(self, vec, scale, detail=4., rough=.55, w=None):
        o = self.n('TexNoise', noise_dimensions='4D' if w is not None else '3D'); self.l(vec, o.inputs['Vector']); o.inputs['Scale'].default_value = scale
        o.inputs['Detail'].default_value = detail; o.inputs['Roughness'].default_value = rough
        if w is not None: self.s(o.inputs['W'], w)
        return o.outputs[0]

    def ramp(self, f, stops):
        o = self.n('ValToRGB'); r = o.color_ramp
        while len(r.elements) < len(stops): r.elements.new(.5)
        for e, (p, c) in zip(r.elements, stops): e.position = p; e.color = srgb(c) if isinstance(c, str) else c
        self.s(o.inputs[0], f); return o.outputs[0]


def base(x):
    """the shared inputs: uv, wear distance, occlusion, board and copy randomness, noises"""
    x.uv = x.n('UVMap', uv_map='UVMap').outputs[0]
    e1 = x.n('SeparateXYZ'); x.l(x.n('UVMap', uv_map='E1').outputs[0], e1.inputs[0]); e2 = x.n('SeparateXYZ'); x.l(x.n('UVMap', uv_map='E2').outputs[0], e2.inputs[0])
    x.dist = x.math('MINIMUM', x.math('MINIMUM', e1.outputs[0], e1.outputs[1]), x.math('MINIMUM', e2.outputs[0], e2.outputs[1]))
    a = x.attr('bid'); s = x.n('SeparateColor'); x.l(a.outputs['Color'], s.inputs[0]); x.r1, x.r2, x.r3 = s.outputs[0], s.outputs[1], s.outputs[2]; x.end = a.outputs['Alpha']
    x.ao = x.attr('ao').outputs['Fac']; x.cav = x.attr('cav').outputs['Fac']; x.crv = x.attr('crv').outputs['Fac']
    x.inst = x.n('ObjectInfo').outputs['Random']; x.obj = x.n('TexCoord').outputs['Object']
    x.w = x.math('MULTIPLY', x.inst, 23.0)
    x.n1 = x.noise(x.obj, 14, 5, .62, x.w); x.n2 = x.noise(x.obj, 2.6, 3, .5, x.w)
    g = x.n('SeparateXYZ'); x.l(x.n('NewGeometry').outputs['Normal'], g.inputs[0]); x.up = g.outputs[2]


def tex(x, name, kind, size, rot, warp=None):
    m = x.n('Mapping'); x.l(x.uv, m.inputs[0]); m.inputs['Scale'].default_value = (1 / size, 1 / size, 1)
    if rot: m.inputs['Rotation'].default_value = (0, 0, 1.5707963)
    i = x.n('TexImage', image=img(find(name, kind), kind != 'col')); x.l(m.outputs[0], i.inputs[0]); return i.outputs[0]


def grime(x, col, dirt, amt=1.0):
    g = x.math('MULTIPLY', x.math('POWER', x.math('SUBTRACT', 1.0, x.ao, clamp=True), 1.25), x.mr(x.n1, .25, .7, .75, 1.25))
    t = x.math('MULTIPLY', x.mr(x.crv, .92, .35, 0., 1.), x.mr(x.n1, .3, .65, .45, 1.)); x.tight = t
    g = x.math('ADD', x.math('MULTIPLY', g, .95 * amt), x.math('ADD', x.math('MULTIPLY', x.cav, .45 * amt), x.math('MULTIPLY', t, .6 * amt)), clamp=True)
    x.g = g
    return x.mix(x.math('MULTIPLY', g, .92), col, dirt)


def dust(x, col, rough, amt):
    d = x.math('MULTIPLY', x.mr(x.up, .55, .97), x.mr(x.n1, .22, .78, .62, 1.))
    d = x.math('MULTIPLY', d, x.math('MULTIPLY', amt, x.mr(x.n2, .3, .7, .85, 1.1)), clamp=True)
    return x.mix(d, col, srgb('#8d8069')), x.math('ADD', rough, x.math('MULTIPLY', d, .4), clamp=True)


def wood(name, t, size, rot, pal, dirt, edge, rough=(.38, .55), coat=0., dustamt=.35, nor=.6, var=.35, wearw=.004, plane=.35, grimeamt=1., fig=1.0, spec=.45, punch=False, wearamt=.5, ground=.38):
    x = NT(name); base(x)
    c = tex(x, t, 'col', size, rot); bw = x.n('RGBToBW'); x.l(c, bw.inputs[0]); m, s = stats(find(t, 'col'))
    # pixels were measured in display space; the node sees linear light
    lm = x.math('POWER', bw.outputs[0], 1 / 2.2)
    v = x.mr(lm, m - 3.1 * s / fig, m + 2.9 * s / fig, .0, 1., False)
    v = x.math('ADD', v, x.math('MULTIPLY', x.math('SUBTRACT', x.n2, .5), .35)); x.lum = v
    col = x.ramp(v, [(.05, pal[0]), (.5, pal[1]), (.95, pal[2])])
    h = x.n('HueSaturation'); x.l(col, h.inputs['Color'])
    x.s(h.inputs['Hue'], x.mr(x.r2, 0, 1, .494, .506, False)); x.s(h.inputs['Saturation'], x.mr(x.r3, 0, 1, .76, .98, False))
    val = x.math('ADD', x.mr(x.r1, 0, 1, 1 - var, 1 + var, False), x.mr(x.inst, 0, 1, -.12, .12, False)); val = x.math('MULTIPLY', val, x.mr(x.end, 0, 1, 1, .6)); x.s(h.inputs['Value'], val)
    col = h.outputs[0]
    # rubbed arrises
    w = x.math('MULTIPLY', x.math('ADD', x.mr(x.n1, .42, .72, 0, 1), .04), wearw)
    wear = x.math('MULTIPLY', x.math('SUBTRACT', 1, x.mr(x.dist, 0.0, w)), x.mr(x.ao, .45, .8)); x.wear = wear
    col = x.mix(x.math('MULTIPLY', wear, wearamt), col, srgb(edge))
    col = grime(x, col, srgb(dirt), grimeamt)
    sm = x.n('Mapping'); x.l(x.uv, sm.inputs[0]); sm.inputs['Scale'].default_value = (2.2, 30, 1); pol = x.noise(sm.outputs[0], 1., 4, .6)
    r = x.math('ADD', x.mr(pol, .3, .7, rough[0], rough[1]), x.math('MULTIPLY', x.g, .25)); r = x.math('SUBTRACT', r, x.math('MULTIPLY', wear, .08))
    if punch:
        gn = x.mr(x.attr('gnd').outputs['Fac'], .35, .8); vo = x.n('TexVoronoi'); x.l(x.obj, vo.inputs['Vector']); vo.inputs['Scale'].default_value = 215.; vo.inputs['Randomness'].default_value = .55
        pit = x.math('MULTIPLY', gn, x.math('SUBTRACT', 1, x.mr(vo.outputs['Distance'], .12, .52))); x.pit = pit
        col = x.mix(x.math('MULTIPLY', gn, ground), col, srgb(dirt)); col = x.mix(x.math('MULTIPLY', pit, .55), col, srgb(dirt)); r = x.math('ADD', r, x.math('MULTIPLY', gn, .15))
    col, r = dust(x, col, r, dustamt)
    nm = x.n('NormalMap', uv_map='UVMap'); x.l(tex(x, t, 'nor', size, rot), nm.inputs['Color']); nm.inputs['Strength'].default_value = nor
    bp = x.n('Bump'); bp.inputs['Strength'].default_value = plane; bp.inputs['Distance'].default_value = .004
    st = x.n('Mapping'); x.l(x.uv, st.inputs[0]); st.inputs['Scale'].default_value = (4, 26, 1)
    x.l(x.noise(st.outputs[0], 1.0, 2, .5), bp.inputs['Height']); x.l(nm.outputs[0], bp.inputs['Normal']); bo = bp.outputs[0]
    if punch: b3 = x.n('Bump', invert=True); b3.inputs['Strength'].default_value = .8; b3.inputs['Distance'].default_value = .0011; x.l(x.pit, b3.inputs['Height']); x.l(bo, b3.inputs['Normal']); bo = b3.outputs[0]
    x.s(x.b.inputs['Base Color'], col); x.s(x.b.inputs['Roughness'], r); x.l(bo, x.b.inputs['Normal']); x.b.inputs['Specular IOR Level'].default_value = spec
    if coat: x.b.inputs['Coat Weight'].default_value = coat; x.b.inputs['Coat Roughness'].default_value = .22
    return x


def paint(name, colr, under, wood_t='coated_pine', size=.8, dustamt=.35):
    """milk paint on pine: brushed along the grain, rubbed to an undercoat and then to wood at arrises"""
    x = NT(name); base(x)
    c = tex(x, wood_t, 'col', size, False); bw = x.n('RGBToBW'); x.l(c, bw.inputs[0]); m, s = stats(find(wood_t, 'col'))
    lm = x.math('POWER', bw.outputs[0], 1 / 2.2); lum = x.mr(lm, m - 2.4 * s, m + 2.2 * s, 0, 1, False)
    pine = x.ramp(lum, [(.05, '#35271c'), (.5, '#66503a'), (.95, '#836b4f')])
    st = x.n('Mapping'); x.l(x.uv, st.inputs[0]); st.inputs['Scale'].default_value = (3, 60, 1); brush = x.noise(st.outputs[0], 1., 4, .6)
    s2 = x.n('Mapping'); x.l(x.uv, s2.inputs[0]); s2.inputs['Scale'].default_value = (9, 48, 1); streak = x.noise(s2.outputs[0], 1., 5, .65)
    p = x.n('HueSaturation'); p.inputs['Color'].default_value = srgb(colr)
    x.s(p.inputs['Value'], x.math('ADD', x.math('ADD', x.mr(brush, .3, .7, .86, 1.08), x.mr(x.n2, .3, .7, -.13, .1)), x.mr(x.r1, 0, 1, -.06, .06, False)))
    x.s(p.inputs['Hue'], x.mr(x.n2, .3, .7, .488, .505)); x.s(p.inputs['Saturation'], x.mr(x.n1, .3, .7, .85, 1.1))
    # wood grain ghosts through thin paint
    pcol = x.mix(.16, p.outputs[0], pine, 'MULTIPLY')
    n = x.math('ADD', x.math('MULTIPLY', x.n1, .55), x.math('MULTIPLY', streak, .5))
    expo = x.mr(x.ao, .45, .8)
    # wide rub: d below n-driven width
    wid = x.math('MULTIPLY', x.mr(n, .49, .70, .0, 1.), x.math('ADD', .003, x.math('MULTIPLY', x.math('POWER', x.r3, 2.), .017)))
    rub = x.math('MULTIPLY', x.math('SUBTRACT', 1, x.mr(x.dist, x.math('MULTIPLY', wid, .75), x.math('ADD', wid, .0012))), expo)
    rubu = x.math('MULTIPLY', x.math('SUBTRACT', 1, x.mr(x.dist, wid, x.math('ADD', x.math('MULTIPLY', wid, 1.6), .003))), expo)
    chip = x.math('MULTIPLY', x.mr(n, .69, .71), expo); chipu = x.math('MULTIPLY', x.mr(n, .66, .69), expo)
    bare = x.math('MAXIMUM', rub, chip); und = x.math('MAXIMUM', rubu, chipu)
    col = x.mix(und, pcol, srgb(under)); col = x.mix(bare, col, pine)
    stain = x.mr(x.noise(x.obj, 5, 4, .6, x.w), .5, .75, 0, .35); col = x.mix(stain, col, x.mix(1., col, srgb('#a58a64'), 'MULTIPLY'))
    col = x.mix(x.math('MULTIPLY', x.mr(lum, .22, .02), .55), col, srgb('#6d5738'))
    ck = x.n('Mapping'); x.l(x.uv, ck.inputs[0]); ck.inputs['Scale'].default_value = (14, 130, 1); vo = x.n('TexVoronoi', feature='DISTANCE_TO_EDGE'); x.l(ck.outputs[0], vo.inputs['Vector']); vo.inputs['Scale'].default_value = 1.
    crack = x.math('MULTIPLY', x.math('SUBTRACT', 1, x.mr(vo.outputs[0], .008, .035)), x.math('MULTIPLY', x.mr(x.n2, .45, .62), x.mr(streak, .42, .58))); col = x.mix(x.math('MULTIPLY', crack, .55), col, srgb('#3a2c1e'))
    dirtw = x.math('MULTIPLY', x.mr(x.noise(x.obj, 8, 6, .7, x.w), .50, .72), .42); col = x.mix(dirtw, col, srgb('#5c4c36'))
    col = grime(x, col, srgb('#2a2018'), .78)
    r = x.math('ADD', x.mix(bare, (.62,) * 3 + (1,), (.5,) * 3 + (1,)), x.mr(x.n1, .3, .7, -.1, .08))
    col, r = dust(x, col, r, dustamt)
    nm = x.n('NormalMap', uv_map='UVMap'); x.l(tex(x, wood_t, 'nor', size, False), nm.inputs['Color']); nm.inputs['Strength'].default_value = .45
    b1 = x.n('Bump'); b1.inputs['Strength'].default_value = .5; b1.inputs['Distance'].default_value = .0016; x.l(brush, b1.inputs['Height']); x.l(nm.outputs[0], b1.inputs['Normal'])
    b2 = x.n('Bump', invert=True); b2.inputs['Strength'].default_value = .6; b2.inputs['Distance'].default_value = .0006; x.l(bare, b2.inputs['Height']); x.l(b1.outputs[0], b2.inputs['Normal'])
    x.s(x.b.inputs['Base Color'], col); x.s(x.b.inputs['Roughness'], r); x.l(b2.outputs[0], x.b.inputs['Normal']); x.b.inputs['Specular IOR Level'].default_value = .35
    return x


def metal(name, col, dark, rough=(.25, .5), tarn=.6, scale=30, metallic=1., aow=1.):
    x = NT(name); base(x)
    n = x.noise(x.obj, scale, 6, .65, x.w); f = x.math('ADD', x.math('MULTIPLY', x.math('SUBTRACT', 1, x.ao, clamp=True), aow), x.mr(n, .4, .7, 0, tarn)); f = x.math('ADD', f, x.math('MULTIPLY', x.cav, .4), clamp=True)
    pol = x.math('SUBTRACT', 1, x.mr(x.dist, 0, .003)); f = x.math('MULTIPLY', f, x.math('SUBTRACT', 1, x.math('MULTIPLY', pol, .5)))
    c = x.mix(f, srgb(col), srgb(dark)); r = x.math('ADD', x.mr(f, 0, 1, rough[0], rough[1]), x.mr(n, .3, .7, -.05, .05))
    c, r = dust(x, c, r, .3)
    b = x.n('Bump'); b.inputs['Strength'].default_value = .25; b.inputs['Distance'].default_value = .0008; x.l(n, b.inputs['Height'])
    x.s(x.b.inputs['Base Color'], c); x.s(x.b.inputs['Roughness'], r); x.l(b.outputs[0], x.b.inputs['Normal'])
    x.s(x.b.inputs['Metallic'], x.mr(f, .3, 1, metallic, metallic * .55))
    return x


def glass(name):
    x = NT(name); x.obj = x.n('TexCoord').outputs['Object']; w = x.math('MULTIPLY', x.n('ObjectInfo').outputs['Random'], 23.)
    mp = x.n('Mapping'); x.l(x.obj, mp.inputs[0]); mp.inputs['Scale'].default_value = (9, 9, 5)
    b = x.n('Bump'); b.inputs['Strength'].default_value = .35; b.inputs['Distance'].default_value = .01; x.l(x.noise(mp.outputs[0], 1.6, 1.5, .4, w), b.inputs['Height'])
    fr = x.n('Fresnel'); fr.inputs[0].default_value = 1.5; x.l(b.outputs[0], fr.inputs['Normal'])
    gl = x.n('BsdfGlossy'); gl.inputs['Roughness'].default_value = .03; gl.inputs['Color'].default_value = (.95, .97, .95, 1); x.l(b.outputs[0], gl.inputs['Normal'])
    tr = x.n('BsdfTransparent'); tr.inputs[0].default_value = (.90, .94, .90, 1); mx = x.n('MixShader'); x.l(x.math('MULTIPLY', fr.outputs[0], 1.7, clamp=True), mx.inputs[0]); x.l(tr.outputs[0], mx.inputs[1]); x.l(gl.outputs[0], mx.inputs[2])
    df = x.n('BsdfDiffuse'); df.inputs[0].default_value = srgb('#9a8d74'); m2 = x.n('MixShader')
    e1 = x.n('SeparateXYZ'); x.l(x.n('UVMap', uv_map='E1').outputs[0], e1.inputs[0]); e2 = x.n('SeparateXYZ'); x.l(x.n('UVMap', uv_map='E2').outputs[0], e2.inputs[0])
    d = x.math('MINIMUM', x.math('MINIMUM', e1.outputs[0], e1.outputs[1]), x.math('MINIMUM', e2.outputs[0], e2.outputs[1]))
    ds = x.math('ADD', x.mr(x.noise(x.obj, 12, 5, .65, w), .45, .8, .012, .032), x.math('MULTIPLY', x.math('SUBTRACT', 1, x.mr(d, 0, x.mr(x.noise(x.obj, 22, 4, .6, w), .35, .7, .002, .018))), .13))
    x.l(ds, m2.inputs[0]); x.l(mx.outputs[0], m2.inputs[1]); x.l(df.outputs[0], m2.inputs[2])
    lp = x.n('LightPath'); t2 = x.n('BsdfTransparent'); t2.inputs[0].default_value = (.88, .9, .86, 1); m3 = x.n('MixShader'); x.l(lp.outputs['Is Shadow Ray'], m3.inputs[0]); x.l(m2.outputs[0], m3.inputs[1]); x.l(t2.outputs[0], m3.inputs[2])
    x.l(m3.outputs[0], x.out.inputs[0]); return x


def plain(name, col, dark, rough=.8, spec=.3):
    x = NT(name); base(x); c = x.mix(x.mr(x.n1, .35, .75, 0, .6), srgb(col), srgb(dark)); c = grime(x, c, srgb('#2a2018'), .7)
    x.s(x.b.inputs['Base Color'], c); x.b.inputs['Roughness'].default_value = rough; x.b.inputs['Specular IOR Level'].default_value = spec; return x


def paper(name):
    """little label: old paper, a ruled border and a line of writing"""
    x = NT(name); base(x); c = x.mix(x.mr(x.n1, .3, .75, 0, .8), srgb('#cdbd98'), srgb('#8f7850')); s = x.n('SeparateXYZ'); x.l(x.uv, s.inputs[0])
    d = x.dist; ring = x.math('MULTIPLY', x.mr(d, .0022, .0025), x.math('SUBTRACT', 1, x.mr(d, .0030, .0033)))
    m = x.n('Mapping'); x.l(x.uv, m.inputs[0]); m.inputs['Scale'].default_value = (520, 150, 1); ink = x.mr(x.noise(m.outputs[0], 1, 2, .5), .53, .56)
    ink = x.math('MULTIPLY', ink, x.math('MULTIPLY', x.mr(d, .0068, .0074), x.mr(x.r1, 0, .15)))
    c = x.mix(x.math('MULTIPLY', x.math('MAXIMUM', ring, ink), .8), c, srgb('#2b2018')); c = grime(x, c, srgb('#3a2c1c'), .8)
    x.s(x.b.inputs['Base Color'], c); x.b.inputs['Roughness'].default_value = .85; x.b.inputs['Specular IOR Level'].default_value = .2; return x


def label(name):
    """drawer label: ink sheet over stained paper"""
    x = NT(name); base(x); c = x.mix(x.mr(x.n1, .3, .7, 0, .9), srgb('#b9a67e'), srgb('#806a45')); c = x.mix(x.math('MULTIPLY', x.math('SUBTRACT', 1, x.mr(x.dist, 0, .004)), .5), c, srgb('#5d4a30'))
    i = x.n('TexImage', image=img(T + 'joinery/labels.png', True)); x.l(x.uv, i.inputs[0]); c = x.mix(x.math('MULTIPLY', x.math('SUBTRACT', 1, i.outputs[0]), .85), c, srgb('#2a1c12')); c = grime(x, c, srgb('#3a2c1c'), .7)
    c, r = dust(x, c, .85, .2); x.s(x.b.inputs['Base Color'], c); x.b.inputs['Roughness'].default_value = .85; x.b.inputs['Specular IOR Level'].default_value = .2; return x


DEF = {
    'pine': lambda n: wood(n, 'coated_pine', .8, False, ('#2d1f16', '#5c4733', '#7b6448'), '#1c130c', '#988263', (.5, .7), dustamt=.35, var=.2, nor=.8),
    'pine2': lambda n: wood(n, 'coated_pine_02', 1.0, False, ('#2e2118', '#5e4a36', '#7d6750'), '#19110b', '#8d785b', (.55, .75), dustamt=.35, var=.22, nor=.9),
    'sage': lambda n: paint(n, '#717962', '#857c62'),
    'cream': lambda n: paint(n, '#a99b7b', '#7f755e'),
    'blue': lambda n: paint(n, '#6d7a7e', '#8a8470'),
    'mahog': lambda n: wood(n, 'Wood026', .9, False, ('#170a05', '#381d0f', '#573119'), '#090402', '#86592f', (.30, .48), coat=.2, dustamt=.26, var=.16, nor=.35, plane=.2, wearw=.0075, wearamt=.75),
    'mahogp': lambda n: wood(n, 'flamed_black_veneer', .85, False, ('#241008', '#40200f', '#5f351b'), '#090402', '#86592f', (.28, .44), coat=.25, dustamt=.26, var=.12, nor=.15, plane=.15, fig=.8, wearw=.005, wearamt=.6),
    'string': lambda n: wood(n, 'coated_pine', .8, False, ('#6d5232', '#94744a', '#b18f60'), '#1c110a', '#b89a6c', (.35, .5), dustamt=.2, var=.12, nor=.2, plane=.1, grimeamt=.7),
    'mahogd': lambda n: wood(n, 'dark_wood', 1.3, False, ('#110703', '#29140a', '#432513'), '#070302', '#5e3a21', (.48, .62), dustamt=.2, var=.25, nor=.5, plane=.15),
    'walnut': lambda n: wood(n, 'european_walnut_veneer_05', .9, False, ('#1c1009', '#3e2817', '#5b3d24'), '#0b0603', '#8a683b', (.32, .50), coat=.2, dustamt=.26, var=.16, nor=.35, plane=.2, wearw=.0075, wearamt=.75),
    'walnutd': lambda n: wood(n, 'Wood066', .9, False, ('#120a06', '#2b1b10', '#452d1b'), '#080503', '#63462a', (.48, .64), dustamt=.2, var=.25, nor=.5, plane=.15),
    'oak': lambda n: wood(n, 'Wood049', .8, False, ('#0e0906', '#23170d', '#3b2919'), '#050302', '#7d5e3e', (.30, .48), coat=.15, dustamt=.3, var=.2, nor=.8, plane=.4, wearw=.0058, punch=True, wearamt=.65, ground=.6),
    'oak2': lambda n: wood(n, 'oak_veneer_01', 1.2, True, ('#100a06', '#25180e', '#392819'), '#060403', '#553c25', (.38, .56), dustamt=.22, var=.25, nor=.9, plane=.4, wearw=.005),
    'ebony': lambda n: wood(n, 'flamed_black_veneer', .9, False, ('#0a0807', '#14100d', '#201915'), '#050403', '#4a3422', (.24, .4), coat=.2, dustamt=.2, var=.2, nor=.6, plane=.2),
    'brass': lambda n: metal(n, '#c79a52', '#4a3418', (.30, .55)),
    'brassp': lambda n: metal(n, '#d3a75c', '#6a4c24', (.40, .55), .35, 45, .82, .25),
    'iron': lambda n: metal(n, '#4a443e', '#1f1712', (.45, .75), 1., 60, .85),
    'tin': lambda n: metal(n, '#8d8c86', '#4e473d', (.38, .62), .9, 18, .9),
    'bone': lambda n: plain(n, '#cdbf9f', '#8d7a55', .45),
    'black': lambda n: plain(n, '#050403', '#080605', .95),
    'paper': paper, 'label': label, 'glass': glass,
}
# plain hand-dark knob wood
DEF['knob'] = lambda n: wood(n, 'Wood066', .5, False, ('#2a1a0e', '#5a3c22', '#7a5632'), '#140c06', '#94703f', (.3, .45), dustamt=.2, var=.2, nor=.4)


def get(k):
    if k not in _c: _c[k] = DEF[k]('JNR_' + k).m
    return _c[k]
