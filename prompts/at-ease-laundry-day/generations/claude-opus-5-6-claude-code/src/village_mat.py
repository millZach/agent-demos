"""Materials of the village. Every one has a dry and a wet look; one value drives them all: wet(0..1)."""
import os

import bpy

from kit import Nodes as _Nodes, srgb

TEX = os.environ.get('ATEASE_TEX', '/work/atease/tex')
WET = 'VIL_WET'
# CC0, polyhaven.com
USED = ['rock_boulder_dry', 'lichen_rock', 'rock_01', 'mossy_rock', 'rough_wood', 'wood_planks_grey', 'weathered_brown_planks', 'worn_plaster_wall',
        'grass_path_2', 'stony_dirt_path', 'farm_soil', 'leafy_grass', 'bark_brown_02', 'concrete_moss', 'sparse_grass']


def wet_group():
    g = bpy.data.node_groups.get(WET)
    if not g:
        g = bpy.data.node_groups.new(WET, 'ShaderNodeTree')
        g.interface.new_socket('wet', in_out='OUTPUT', socket_type='NodeSocketFloat')
        v = g.nodes.new('ShaderNodeValue')
        v.name = 'wet'
        v.outputs[0].default_value = 0.
        o = g.nodes.new('NodeGroupOutput')
        g.links.new(v.outputs[0], o.inputs[0])
        g.use_fake_user = True
    return g


def wet_socket():
    return wet_group().nodes['wet'].outputs[0]


class Nodes(_Nodes):
    def __init__(self, mat):
        super().__init__(mat)
        self.m = mat
        self._uv = self._rnd = self._pos = self._nor = self._obj = None

    @property
    def uv(self):
        if self._uv is None:
            self._uv = self.new('ShaderNodeAttribute', attribute_name='uv').outputs['Vector']
        return self._uv

    @property
    def rnd(self):
        if self._rnd is None:
            self._rnd = self.new('ShaderNodeAttribute', attribute_name='rnd').outputs['Fac']
        return self._rnd

    @property
    def pos(self):
        """World position (the village stands still)."""
        if self._pos is None:
            self._geo = self.new('ShaderNodeNewGeometry')
            self._pos = self._geo.outputs['Position']
        return self._pos

    @property
    def up(self):
        self.pos
        if self._nor is None:
            self._nor = self.xyz(self._geo.outputs['Normal'])[2]
        return self._nor

    @property
    def obj(self):
        if self._obj is None:
            self._obj = self.new('ShaderNodeObjectInfo')
        return self._obj

    def tex(self, name, uv, size, kind='diff', turn=False):
        """Photo texture, tile = size metres (number or (u, v))."""
        su, sv = (size, size) if not isinstance(size, tuple) else size
        m = self.new('ShaderNodeVectorMath', operation='MULTIPLY')
        self.put(m.inputs[0], uv)
        m.inputs[1].default_value = (1 / su, 1 / sv, 1)
        t = self.new('ShaderNodeTexImage')
        f = f'{name}_{kind}.jpg'
        im = bpy.data.images.get(f)
        if not im:
            im = bpy.data.images.load(os.path.join(TEX, f))
            if kind != 'diff':
                im.colorspace_settings.name = 'Non-Color'
        t.image = im
        self.put(t.inputs[0], m.outputs[0])
        return t.outputs[0]

    def hsv(self, c, sat=1., val=1., hue=.5):
        n = self.new('ShaderNodeHueSaturation')
        self.put(n.inputs['Hue'], hue)
        self.put(n.inputs['Saturation'], sat)
        self.put(n.inputs['Value'], val)
        self.put(n.inputs['Color'], c)
        return n.outputs[0]

    def mul(self, a, b, f=1.):
        n = self.new('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY')
        self.put(n.inputs[0], f)
        self.put(n.inputs[6], a)
        self.put(n.inputs[7], b)
        return n.outputs[2]

    def ramp(self, x, stops, step=False):
        n = self.new('ShaderNodeValToRGB')
        n.color_ramp.interpolation = 'CONSTANT' if step else 'LINEAR'
        e = n.color_ramp.elements
        while len(e) < len(stops):
            e.new(.5)
        for k, (p, c) in enumerate(stops):
            e[k].position, e[k].color = p, c
        self.put(n.inputs[0], x)
        return n.outputs[0]

    def grey(self, v):
        n = self.new('ShaderNodeCombineColor')
        for i in range(3):
            self.put(n.inputs[i], v)
        return n.outputs[0]

    @property
    def wet(self):
        n = self.new('ShaderNodeGroup')
        n.node_tree = wet_group()
        return n.outputs[0]

    def finish(self, col, rough, nrm=None, metal=0., soak=.55, film=.8, spec=.4, side=.45, **kw):
        """Base colour and roughness, dry -> wet. soak = how much the colour darkens, film = how shiny it gets,
        side = share of the rain that upright faces get."""
        w = self.math('MULTIPLY', self.wet, self.step(self.up, -.35, .55, side * .5, 1.))
        w = self.math('MULTIPLY', w, self.step(self.noise(self.pos, 1.3, 4), .22, .5, .55, 1.))
        dark = self.new('ShaderNodeGamma')
        self.put(dark.inputs[0], col)
        dark.inputs[1].default_value = 1.25
        dk = self.mul(dark.outputs[0], (1 - soak * .75,) * 3 + (1,))
        col = self.mix(w, col, dk)
        r = self.math('ADD', self.math('MULTIPLY', rough, self.math('MULTIPLY_ADD', w, -film, 1.)), self.math('MULTIPLY', w, .10))
        b = self.bsdf(col, r, metal, nrm, Specular_IOR_Level=spec, **kw)
        self.out(b)
        return self.m


def new(name):
    m = bpy.data.materials.new('VIL_' + name)
    return Nodes(m)


GREYS = [(0., srgb(140, 138, 133)), (.18, srgb(116, 114, 109)), (.34, srgb(156, 152, 144)), (.5, srgb(100, 100, 98)), (.62, srgb(146, 137, 122)), (.76, srgb(126, 127, 126)), (.88, srgb(164, 161, 154)), (1., srgb(88, 87, 84))]


def _moss(N, col, h, amount, lo=.45, hi=.62, base_up=(.15, .8), scale=2.2):
    """Moss mask from noise and upward faces; returns new colour, mask."""
    n = N.noise(N.pos, scale, 7, .62)
    m = N.math('MULTIPLY', N.step(n, lo, hi), N.step(N.up, *base_up))
    m = N.math('MULTIPLY', m, amount, clamp=True)
    f = N.noise(N.pos, 26., 4, .6)
    mc = N.mix(N.step(f, .32, .7), srgb(42, 48, 24), srgb(104, 108, 56))
    return N.mix(m, col, mc), m, f


def stone(name='stone', tone=1., warm=0., moss=.5, lichen=.5, damp=1.):
    N = new(name)
    d = N.hsv(N.tex('rock_boulder_dry', N.uv, 1.1), .28, 1.0)
    d2 = N.hsv(N.tex('mossy_rock', N.uv, 1.3), .22, 1.05)
    tint = N.ramp(N.rnd, GREYS)
    c = N.mul(d, tint)
    c = N.hsv(c, 1., 2.05 * tone)
    if warm:
        c = N.mul(c, (1 + .10 * warm, 1., 1 - .16 * warm, 1))
    patch = N.math('MULTIPLY', N.step(N.noise(N.uv, 2.4, 5, .6), .46, .62), lichen, clamp=True)
    c = N.mix(patch, c, N.hsv(N.mul(d2, tint), 1., 2.2 * tone))
    # rain runs and soot under the eaves, damp foot of the wall
    z = N.xyz(N.pos)[2]
    run = N.noise(N.pos, 1.5, 6, .6, stretch=(1, 1, .12))
    c = N.mul(c, N.grey(N.step(run, .32, .66, .70, 1.06)))
    foot = N.math('MULTIPLY', N.step(N.math('ADD', z, N.math('MULTIPLY', N.noise(N.pos, 1.1, 4), .9)), 1.25, .35), .62 * damp)
    c = N.mix(foot, c, N.mul(c, srgb(150, 152, 122)))
    c, m, f = _moss(N, c, 0, moss, .46, .60, (.1, .75))
    h = N.math('ADD', N.xyz(N.tex('rock_boulder_dry', N.uv, 1.1, 'disp'))[0], N.math('MULTIPLY', N.noise(N.uv, 38., 5, .65), .28))
    nr = N.bump(h, .022, .9)
    nr = N.bump(N.math('MULTIPLY', m, f), .02, 1., nr)
    return N.finish(c, N.math('MULTIPLY_ADD', f, .12, .80), nr, soak=.62, film=.55)


def mortar():
    N = new('mortar')
    n = N.noise(N.pos, 3., 7, .6)
    c = N.mix(N.step(n, .3, .7), srgb(104, 99, 89), srgb(136, 130, 118))
    c = N.mul(c, N.grey(N.step(N.noise(N.pos, 1.5, 6, .6, stretch=(1, 1, .12)), .3, .7, .62, 1.)))
    f = N.noise(N.pos, 45., 6, .65)
    return N.finish(c, .92, N.bump(f, .012, 1.), soak=.6, film=.45)


def lime():
    """Old lime plaster, patched and rain streaked. The house picks its own tone."""
    N = new('lime')
    tone = N.ramp(N.obj.outputs['Random'], [(0., srgb(206, 200, 184)), (.3, srgb(186, 178, 158)), (.55, srgb(200, 196, 188)), (.8, srgb(176, 164, 142)), (1., srgb(194, 190, 176))])
    d = N.hsv(N.tex('worn_plaster_wall', N.pos if False else N.uv, 2.4), .35, 1.45)
    c = N.mul(tone, N.hsv(d, 1., 1.25))
    c = N.mix(N.step(N.noise(N.pos, .8, 6, .6), .40, .66, 0., .55), c, N.mul(c, srgb(170, 160, 140)))
    run = N.noise(N.pos, 1.7, 7, .62, stretch=(1, 1, .09))
    c = N.mul(c, N.grey(N.step(run, .30, .66, .60, 1.05)))
    z = N.xyz(N.pos)[2]
    foot = N.step(N.math('ADD', z, N.math('MULTIPLY', N.noise(N.pos, 1.3, 5), 1.2)), 1.7, .5)
    c = N.mix(N.math('MULTIPLY', foot, .75), c, N.mul(c, srgb(132, 130, 104)))
    f = N.noise(N.pos, 22., 7, .62)
    nr = N.bump(N.noise(N.pos, 2.6, 5, .6), .05, .8)
    nr = N.bump(f, .010, .9, nr)
    return N.finish(c, .88, nr, soak=.55, film=.5)


def slate(name='slate', moss=1., brown=0.):
    N = new(name)
    tint = N.ramp(N.rnd, [(0., srgb(106, 111, 116)), (.15, srgb(80, 84, 88)), (.3, srgb(130, 131, 128)), (.45, srgb(98, 98, 96)), (.6, srgb(66, 70, 75)), (.72, srgb(146, 145, 138)), (.86, srgb(112, 107, 99)), (1., srgb(88, 94, 99))])
    d = N.hsv(N.tex('rock_01', N.uv, .9), .5, 1.)
    c = N.hsv(N.mul(d, tint), .92, 2.08)
    r = N.obj.outputs['Random']
    c = N.mul(c, N.mix(r, srgb(235, 236, 240), srgb(228, 226, 221)))
    lk = N.tex('mossy_rock', N.uv, 1.15)                              # lichen crusts from a photo
    lm = N.step(N.noise(N.pos, 1.6, 7, .70), .44, .66)
    lk = N.hsv(lk, .28, .95)
    c = N.mix(N.math('MULTIPLY', lm, .34), c, lk)
    big = N.noise(N.pos, .45, 5, .6)                                  # soot, rain, age in large patches
    c = N.mul(c, N.grey(N.step(big, .3, .7, .86, 1.06)))
    f = N.noise(N.pos, 24., 4, .6)
    n = N.math('ADD', N.math('MULTIPLY', N.noise(N.pos, .8, 6, .68), .60), N.math('MULTIPLY', N.noise(N.pos, 9., 5, .65), .42))
    m = N.math('MULTIPLY', N.step(n, .545, .60), moss * .8, clamp=True)
    c = N.mix(m, c, N.mix(N.step(f, .32, .7), srgb(46, 50, 28), srgb(104, 104, 58)))
    h = N.math('ADD', N.xyz(N.tex('rock_01', N.uv, .9, 'disp'))[0], N.math('MULTIPLY', N.noise(N.uv, 30., 5, .6), .35))
    nr = N.bump(h, .010, .9)
    nr = N.bump(N.math('MULTIPLY', m, f), .035, 1., nr)
    return N.finish(c, N.math('ADD', N.math('MULTIPLY_ADD', f, .16, .56), N.math('MULTIPLY', m, .3)), nr, soak=.60, film=.80, spec=.45, side=.9)


def moss():
    """Moss: thousands of tiny tips. Broken colour from olive to straw, dark between the tips, no sheen."""
    N = new('moss')
    f, t = N.noise(N.pos, 34., 6, .72), N.noise(N.pos, 260., 3, .7)
    a = N.noise(N.pos, .8, 4)
    c = N.mix(N.step(f, .32, .70), srgb(46, 50, 27), srgb(98, 99, 54))
    c = N.mix(N.step(a, .42, .62, 0., .4), c, N.mix(N.step(f, .3, .7), srgb(62, 58, 36), srgb(112, 106, 72)))
    c = N.mul(c, N.grey(N.step(t, .30, .66, .50, 1.28)))
    c = N.mul(c, N.grey(N.math('MULTIPLY_ADD', N.rnd, .5, .72)))
    nr = N.bump(t, .010, 1., N.bump(f, .035, 1.))
    return N.finish(c, 1., nr, soak=.45, film=.3, spec=.15)


def wood(name, tone, sat=.8, val=1., tile=(.5, 1.15), vary=.35, moss=0., gloss=.80, bump=.008, tint=False, streak=.35):
    """Weathered timber: photo of cracked grain, a tone per board, silver on top, dark in the wet corners."""
    N = new(name)
    d = N.tex('rough_wood', N.uv, tile)
    g = N.hsv(d, sat, 2.1 * val)
    c = N.mul(g, tone)
    c = N.mul(c, N.grey(N.math('MULTIPLY_ADD', N.rnd, vary, 1 - vary * .55)))
    c = N.mix(N.math('MULTIPLY', N.step(N.noise(N.uv, 3.1, 6, .6, stretch=(3., .5, 1)), .46, .72), streak), c, N.mul(c, srgb(120, 104, 84)))
    if tint:                                                          # old paint, flaked off along the grain
        p = N.obj.outputs['Color']
        fl = N.math('ADD', N.math('MULTIPLY', N.noise(N.uv, 9., 6, .65, stretch=(3., .5, 1)), .7), N.math('MULTIPLY', N.xyz(N.tex('rough_wood', N.uv, tile, 'disp'))[0], .35))
        m = N.step(fl, .50, .57)
        c = N.mix(N.math('MULTIPLY', m, .88), c, N.mul(p, N.grey(N.math('MULTIPLY_ADD', N.rnd, .25, .85))))
    if moss:
        c, m, f = _moss(N, c, 0, moss, .50, .62, (.3, .9))
    h = N.xyz(N.tex('rough_wood', N.uv, tile, 'disp'))[0]
    nr = N.bump(N.math('ADD', h, N.math('MULTIPLY', N.noise(N.uv, 60., 3, .6, stretch=(4., .3, 1)), .15)), bump, 1.)
    return N.finish(c, gloss, nr, soak=.66, film=.5, spec=.35)


def iron(name='iron', a=(40, 35, 32), b=(74, 58, 47), rough=.72):
    N = new(name)
    n = N.noise(N.pos, 14., 7, .65)
    c = N.mix(N.step(n, .35, .68), srgb(*a), srgb(*b))
    return N.finish(c, N.math('MULTIPLY_ADD', n, .2, rough - .1), N.bump(N.noise(N.pos, 70., 4), .003, .8), metal=.25, soak=.35, film=.5)


def zinc():
    N = new('zinc')
    n = N.noise(N.pos, 3.2, 7, .65)
    c = N.mix(N.step(n, .35, .65), srgb(112, 116, 118), srgb(150, 152, 150))
    c = N.mix(N.step(N.noise(N.pos, 5., 6, .6, stretch=(1, 1, .2)), .58, .72, 0., .8), c, srgb(84, 70, 58))
    return N.finish(c, N.math('MULTIPLY_ADD', n, .3, .36), N.bump(n, .006, .6), metal=.55, soak=.3, film=.6)


def plate(name, a, b):
    """Armour plate the village took from the giants."""
    N = new(name)
    n, s = N.noise(N.pos, 1.8, 7, .62), N.noise(N.pos, 2.4, 6, .6, stretch=(1, 1, .15))
    c = N.mix(N.step(n, .35, .68), srgb(*a), srgb(*b))
    r = N.step(N.math('ADD', N.math('MULTIPLY', n, .5), N.math('MULTIPLY', s, .5)), .52, .60)
    c = N.mix(r, c, N.mix(N.step(N.noise(N.pos, 20., 4), .3, .7), srgb(52, 38, 29), srgb(92, 68, 52)))
    return N.finish(c, N.math('MULTIPLY_ADD', r, .25, .6), N.bump(N.noise(N.pos, 12., 5), .008, .7), soak=.4, film=.6)


def pane():
    """Old window glass: slightly wavy, dusty, mostly a mirror for the sky with a dark room behind."""
    N = new('pane')
    f = N.new('ShaderNodeFresnel')
    f.inputs[0].default_value = 1.6
    nr = N.bump(N.noise(N.pos, 5., 2, .5), .012, .25)
    N.put(f.inputs['Normal'], nr)
    t = N.new('ShaderNodeBsdfTransparent')
    t.inputs[0].default_value = srgb(208, 216, 208)
    g = N.new('ShaderNodeBsdfGlossy')
    N.put(g.inputs['Roughness'], .03)
    N.put(g.inputs['Normal'], nr)
    x = N.new('ShaderNodeMixShader')
    N.put(x.inputs[0], N.math('MULTIPLY_ADD', f.outputs[0], 1.1, .03, clamp=True))
    N.t.links.new(t.outputs[0], x.inputs[1])
    N.t.links.new(g.outputs[0], x.inputs[2])
    d = N.new('ShaderNodeBsdfDiffuse')
    d.inputs[0].default_value = srgb(150, 144, 130)
    y = N.new('ShaderNodeMixShader')
    N.put(y.inputs[0], N.step(N.noise(N.pos, 3.5, 6, .7), .45, .8, .03, .22))
    N.t.links.new(x.outputs[0], y.inputs[1])
    N.t.links.new(d.outputs[0], y.inputs[2])
    N.out(y)
    return N.m


def flat(name, a, b, rough=.9, scale=6., bump=.0, soak=.5, film=.5, tr=0., objtint=False):
    N = new(name)
    n = N.noise(N.pos, scale, 6, .62)
    c = N.mix(N.step(n, .3, .7), srgb(*a), srgb(*b))
    c = N.mul(c, N.grey(N.math('MULTIPLY_ADD', N.rnd, .4, .78)))
    if objtint:
        c = N.mul(c, N.obj.outputs['Color'])
    kw = {}
    m = N.finish(c, rough, N.bump(n, bump, 1.) if bump else None, soak=soak, film=film, **kw)
    if tr:                                                            # light through leaves
        b_ = [x for x in N.t.nodes if x.type == 'BSDF_PRINCIPLED'][0]
        o = [x for x in N.t.nodes if x.type == 'OUTPUT_MATERIAL'][0]
        t = N.new('ShaderNodeBsdfTranslucent')
        N.put(t.inputs[0], N.hsv(c, 1.15, 1.35))
        x = N.new('ShaderNodeMixShader')
        x.inputs[0].default_value = tr
        N.t.links.new(b_.outputs[0], x.inputs[1])
        N.t.links.new(t.outputs[0], x.inputs[2])
        N.t.links.new(x.outputs[0], o.inputs[0])
    return m


def bark():
    N = new('bark')
    c = N.hsv(N.tex('bark_brown_02', N.uv, (1.2, 1.2)), .55, 1.0)
    c, m, f = _moss(N, c, 0, .7, .48, .62, (-.2, .6))
    h = N.xyz(N.tex('bark_brown_02', N.uv, (1.2, 1.2), 'disp'))[0]
    return N.finish(c, .9, N.bump(h, .05, 1.), soak=.6, film=.4)


def rope(name='rope', a=(112, 104, 90), b=(150, 142, 126)):
    N = new(name)
    s = N.xyz(N.uv)
    fib = N.new('ShaderNodeTexNoise')
    v = N.new('ShaderNodeCombineXYZ')
    N.put(v.inputs[0], N.math('MULTIPLY', s[0], 6.))
    N.put(v.inputs[1], N.math('MULTIPLY', s[1], 30.))
    N.put(fib.inputs['Vector'], v.outputs[0])
    fib.inputs['Scale'].default_value, fib.inputs['Detail'].default_value = 1.6, 4
    gr = N.math('ABSOLUTE', N.math('SUBTRACT', N.math('FRACT', s[0]), .5))          # 0 on the crown of a strand
    n = N.noise(N.pos, 6., 5)
    c = N.mix(N.step(n, .3, .7), srgb(*a), srgb(*b))
    c = N.mul(c, N.grey(N.step(fib.outputs[0], .25, .75, .62, 1.15)))
    return N.finish(c, .93, N.bump(fib.outputs[0], .0022, .9), soak=.6, film=.35)


def ground():
    """Earth, gravel, grass, soil: blended by painted attributes grass, soil, lane (0..1)."""
    N = new('ground')
    at = lambda n: N.new('ShaderNodeAttribute', attribute_name=n).outputs['Fac']
    P = N.pos
    n1, n2 = N.noise(P, .7, 6, .62), N.noise(P, 5., 6, .65)
    brk = N.math('ADD', N.math('MULTIPLY', n1, .5), N.math('MULTIPLY', n2, .5))
    path = N.hsv(N.tex('grass_path_2', P, 2.6), .62, 1.05)
    mud = N.hsv(N.tex('stony_dirt_path', P, 2.1), .42, 1.25)
    gr = N.hsv(N.tex('sparse_grass', P, 2.3), .95, 1.25)
    gr2 = N.hsv(N.tex('leafy_grass', P, 3.1), .80, .85)
    soil = N.hsv(N.tex('farm_soil', P, 1.7), .60, .72)
    c = N.mix(N.step(n1, .42, .6), path, mud)
    g = N.mix(N.step(N.noise(P, .35, 5), .4, .62), gr, gr2)
    g = N.mul(g, (.84, 1.0, .66, 1))
    gm = N.step(N.math('ADD', at('grass'), N.math('MULTIPLY_ADD', brk, 1.1, -.55)), .42, .58)
    c = N.mix(gm, c, g)
    c = N.mix(N.step(N.math('ADD', at('soil'), N.math('MULTIPLY_ADD', brk, .6, -.3)), .4, .6), c, soil)
    c = N.mul(c, N.grey(N.step(N.noise(P, .22, 5), .3, .7, .78, 1.08)))
    h = N.math('ADD', N.xyz(N.tex('stony_dirt_path', P, 2.1, 'disp'))[0], N.math('MULTIPLY', n2, .5))
    return N.finish(c, .93, N.bump(h, .03, .9), soak=.72, film=.62)


def cobble():
    N = new('cobble')
    tint = N.ramp(N.rnd, GREYS)
    d = N.hsv(N.tex('rock_boulder_dry', N.uv, 1.2), .4, 1.)
    c = N.hsv(N.mul(d, tint), .9, 2.15)
    dust = N.step(N.noise(N.pos, .9, 6, .62), .36, .66)
    c = N.mix(N.math('MULTIPLY', dust, .5), c, srgb(140, 131, 114))
    c, m, f = _moss(N, c, 0, .75, .52, .64, (-1., .2), 1.1)
    c = N.mul(c, N.grey(N.step(N.noise(N.pos, .3, 5), .3, .7, .76, 1.08)))
    h = N.math('ADD', N.xyz(N.tex('rock_boulder_dry', N.uv, 1.2, 'disp'))[0], N.math('MULTIPLY', f, .2))
    return N.finish(c, N.math('MULTIPLY_ADD', f, .12, .66), N.bump(h, .012, .8), soak=.62, film=.78, side=.9)


def water():
    """Rain water: clear, brownish, a mirror at low angles. No light is lost below it."""
    N = new('water')
    f = N.new('ShaderNodeFresnel')
    f.inputs[0].default_value = 1.33
    t = N.new('ShaderNodeBsdfTransparent')
    t.inputs[0].default_value = srgb(158, 168, 172)
    g = N.new('ShaderNodeBsdfGlossy')
    rv = N.new('ShaderNodeValue')                                     # rain falling on it: 0 = a mirror, 1 = beaten rough
    rv.name = rv.label = 'rain'
    rv.outputs[0].default_value = .4
    r = rv.outputs[0]
    N.put(g.inputs['Roughness'], N.math('MULTIPLY_ADD', r, .22, .015))
    nr = N.bump(N.math('ADD', N.math('MULTIPLY', N.noise(N.pos, 3., 3, .5), .25), N.math('MULTIPLY', N.math('MULTIPLY', N.noise(N.pos, 16., 4, .6), r), .9)), .010, .8)
    N.put(g.inputs['Normal'], nr)
    x = N.new('ShaderNodeMixShader')
    up = N.math('SUBTRACT', 1., N.new('ShaderNodeNewGeometry').outputs['Backfacing'])       # from below: clear, or the light stays trapped
    N.put(x.inputs[0], N.math('MULTIPLY', N.math('MULTIPLY_ADD', f.outputs[0], 1.6, .03, clamp=True), up))
    N.t.links.new(t.outputs[0], x.inputs[1])
    N.t.links.new(g.outputs[0], x.inputs[2])
    N.out(x)
    return N.m


MAKERS = {
    'stone': lambda: stone('stone', .95, .05),
    'stone_dark': lambda: stone('stone_dark', .78, -.1, .5, .6),
    'stone_warm': lambda: stone('stone_warm', .98, .45, .4, .45),
    'quoin': lambda: stone('quoin', 1.04, .12, .45, .6),
    'tower': lambda: stone('tower', .92, .25, .9, .9, .8),
    'mortar': mortar,
    'lime': lime,
    'slate': lambda: slate('slate', 1.),
    'slate_old': lambda: slate('slate_old', 1.6),
    'moss': moss,
    'silver': lambda: wood('silver', srgb(196, 192, 184), .42, 1.0),                                   # weathered to silver grey
    'pole': lambda: wood('pole', srgb(184, 178, 168), .45, .95, (.5, 1.6)),
    'beam': lambda: wood('beam', srgb(134, 122, 109), .48, .72, moss=.3),
    'board': lambda: wood('board', srgb(152, 142, 129), .42, .80, streak=.45),                         # barn boards, brown under the eaves
    'deck': lambda: wood('deck', srgb(206, 201, 192), .38, 1.02, vary=.42, moss=.35),
    'door': lambda: wood('door', srgb(128, 119, 108), .42, .68),
    'painted': lambda: wood('painted', srgb(158, 152, 143), .30, .80, tint=True),
    'frame': lambda: wood('frame', srgb(200, 196, 186), .35, .95),
    'endgrain': lambda: flat('endgrain', (112, 94, 74), (160, 140, 112), .9, 30., .003),
    'iron': iron,
    'nail': lambda: iron('nail', (34, 31, 30), (62, 52, 45), .6),
    'zinc': zinc,
    'plate_g': lambda: plate('plate_g', (66, 76, 56), (86, 92, 68)),
    'plate_b': lambda: plate('plate_b', (110, 120, 126), (136, 142, 142)),
    'pane': pane,
    'room': lambda: flat('room', (34, 31, 28), (52, 47, 42), .95),
    'soot': lambda: flat('soot', (20, 19, 18), (34, 31, 29), .95),
    'curtain': lambda: flat('curtain', (178, 172, 156), (198, 192, 176), .9, 3., tr=.3),
    'rope': rope,
    'ropeold': lambda: rope('ropeold', (88, 84, 76), (122, 117, 105)),
    'bark': bark,
    'leaf': lambda: flat('leaf', (50, 68, 30), (90, 108, 50), .5, .9, tr=.35, soak=.3),
    'ivy': lambda: flat('ivy', (40, 56, 24), (92, 104, 46), .50, .8, tr=.22, soak=.3, film=.2),
    'blossom': lambda: flat('blossom', (208, 200, 192), (234, 228, 218), .7, 3., tr=.35, soak=.2),
    'linen': lambda: flat('linen', (206, 202, 190), (222, 218, 208), .9, 3., .0, tr=.3, soak=.25, film=.2),
    'grass': lambda: flat('grass', (70, 88, 38), (116, 126, 62), .6, .5, tr=.35, soak=.35),
    'dry': lambda: flat('dry', (134, 122, 82), (164, 150, 108), .8, .8, tr=.3, soak=.45),
    'cabbage': lambda: flat('cabbage', (62, 90, 52), (116, 138, 92), .5, 22., .006, tr=.22, soak=.3),
    'clay': lambda: flat('clay', (104, 97, 88), (134, 126, 115), .8, 5., .003),
    'wicker': lambda: flat('wicker', (122, 104, 78), (156, 136, 106), .8, 12., .002),
    'soil': lambda: flat('soil', (66, 52, 40), (98, 80, 62), .95, 7., .02, soak=.7, film=.4),
    'straw': lambda: flat('straw', (150, 134, 92), (178, 162, 118), .85, 9., .01),
    'white': lambda: flat('white', (178, 172, 160), (206, 200, 188), .8, 9., .004),
    'hen_b': lambda: flat('hen_b', (78, 60, 44), (122, 96, 68), .75, 14., .004),
    'ground': ground,
    'cobble': cobble,
    'water': water,
}


def material(name):
    return bpy.data.materials.get('VIL_' + name) or MAKERS[name]()
