"""The Ox's own materials. Everything reads the rest place ('rest', 'restn'), so rust and moss stay on the steel
when it moves; plates also carry 'edge' (metres to the plate rim) and 'stain' (rust of each rivet and its run).
scene['wet'] = 0..1 makes all of them wet."""
import bpy

import kit
from kit import Nodes, srgb


class N2(Nodes):
    def val(self, name):
        n = self.new('ShaderNodeAttribute', attribute_name=name)
        return n.outputs['Fac']

    def wet(self):
        n = self.new('ShaderNodeAttribute', attribute_name='wet', attribute_type='VIEW_LAYER')
        return n.outputs['Fac']

    def add(self, *a):
        o = a[0]
        for b in a[1:]:
            o = self.math('ADD', o, b)
        return o

    def mul(self, *a):
        o = a[0]
        for b in a[1:]:
            o = self.math('MULTIPLY', o, b)
        return o

    def mul_col(self, c, k):
        n = self.new('ShaderNodeVectorMath', operation='SCALE')
        self.put(n.inputs[0], c)
        self.put(n.inputs['Scale'], k)
        return n.outputs[0]

    def inv(self, a):
        return self.math('SUBTRACT', 1., a)

    def mx(self, a, b):
        return self.math('MAXIMUM', a, b)

    def ao(self, dist=.4, samples=4):
        n = self.new('ShaderNodeAmbientOcclusion', samples=samples)
        n.inputs['Distance'].default_value = dist
        return n.outputs['AO']

    def convex(self, dist=.12, samples=4):
        """1 along outer edges of solid parts, also rounded ones (looks for the next face from the inside)."""
        n = self.new('ShaderNodeAmbientOcclusion', samples=samples, inside=True, only_local=True)
        n.inputs['Distance'].default_value = dist
        return self.step(n.outputs['AO'], .90, .52)

    def voro(self, vec, scale, rand=1., feature='F1'):
        n = self.new('ShaderNodeTexVoronoi', feature=feature)
        self.put(n.inputs['Vector'], vec)
        n.inputs['Scale'].default_value = scale
        n.inputs['Randomness'].default_value = rand
        return n.outputs['Distance']

    def warp(self, vec, scale, amt):
        n = self.new('ShaderNodeTexNoise')
        self.put(n.inputs['Vector'], vec)
        n.inputs['Scale'].default_value = scale
        n.inputs['Detail'].default_value = 3
        s = self.new('ShaderNodeVectorMath', operation='MULTIPLY_ADD')
        self.put(s.inputs[0], n.outputs['Color'])
        s.inputs[1].default_value = (amt, amt, amt)
        self.put(s.inputs[2], vec)
        return s.outputs[0]

    def rub(self, radius, samples=4):
        """0..1 on edges, from rounded against true normal."""
        b = self.new('ShaderNodeBevel', samples=samples)
        b.inputs['Radius'].default_value = radius
        g = self.new('ShaderNodeNewGeometry')
        d = self.new('ShaderNodeVectorMath', operation='DOT_PRODUCT')
        self.put(d.inputs[0], b.outputs[0])
        self.put(d.inputs[1], g.outputs['Normal'])
        return self.step(d.outputs['Value'], .995, .88)

    def wetten(self, col, rough, dark=.52, gloss=.16):
        w = self.wet()
        n = self.new('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY')
        self.put(n.inputs[0], w)
        self.put(n.inputs[6], col)
        n.inputs[7].default_value = (dark, dark, dark, 1)
        r = self.new('ShaderNodeMix', data_type='FLOAT')
        self.put(r.inputs[0], w)
        self.put(r.inputs[2], rough)
        self.put(r.inputs[3], gloss)
        return n.outputs[2], r.outputs[0], w


def mat(name):
    m = bpy.data.materials.new(name)
    return m, N2(m)


def cast_paint(name, a, b, sun, chips=1., moss=1., grain=1., rims=1.):
    """Old thick paint on sand-cast armor: chalky, chipped down to pale primer and brown iron."""
    m, N = mat(name)
    P, up, E, T, O = N.attr('rest'), N.xyz(N.attr('restn'))[2], N.val('edge'), N.val('stain'), N.val('tone')
    age = N.math('SUBTRACT', O, .5)                                     # every plate has weathered its own way
    big, mid, fine, tiny = N.noise(P, .19, 4), N.noise(P, 1.25, 7, .6), N.noise(P, 10., 6, .62), N.noise(P, 62., 4, .6)
    run1 = N.noise(P, 2.1, 6, .62, stretch=(1., 1., .055))
    run2 = N.noise(P, 6.5, 5, .6, stretch=(1., 1., .035))
    side = N.inv(N.step(up, .25, .8))
    ao = N.ao(.45)
    crev = N.step(ao, .80, .28)
    rb = N.convex(.13)
    wide = N.step(N.ao(1.6), .92, .35)                                  # broad grime in the shade of other parts
    # colour of the paint itself
    c = N.mix(N.step(N.add(big, N.mul(age, .30)), .34, .66), a, b)
    grey = N.mul(N.step(N.add(N.noise(P, .55, 5), N.mul(age, .35)), .44, .70), .55)
    c = N.mix(grey, c, srgb(94, 95, 84))
    c = N.mix(N.mul(N.step(up, -.2, .95), N.step(N.add(N.mul(mid, .6), N.mul(big, .4)), .30, .62), .75), c, sun)
    c = N.mix(N.mul(N.step(fine, .42, .75), .22), c, tuple(x * .55 for x in a[:3]) + (1,))
    # metre-wide lighter and darker areas, dirt gathered along every rim and joint
    tone = N.math('MULTIPLY_ADD', N.step(N.add(N.mul(N.noise(P, .62, 7, .62), .7), N.mul(mid, .3)), .34, .66), .74, .42)
    c = N.mul_col(c, tone)
    rim = N.mul(N.math('POWER', 2.718, N.mul(E, -4.2)), N.step(N.add(mid, N.mul(run1, .5)), .52, .88))
    c = N.mix(N.mul(rim, .82), c, srgb(35, 30, 23))
    c = N.mix(N.mul(rb, N.step(N.add(mid, N.mul(fine, .4)), .50, .86), .62), c, srgb(58, 48, 37))          # every cast edge has lost its paint a little
    # what the rain has written on it
    c = N.mix(N.mul(N.step(run1, .46, .68), side, .74), c, srgb(33, 31, 24))
    run3 = N.noise(P, .85, 6, .62, stretch=(1., 1., .09))
    c = N.mix(N.mul(N.step(run3, .50, .70), side, .55), c, srgb(62, 49, 37))
    c = N.mix(N.mul(N.step(run2, .56, .74), side, .36), c, srgb(124, 122, 106))
    c = N.mix(N.mul(wide, .55), c, srgb(38, 35, 27))
    # chips: more near rims and rivets, never even
    lump = N.noise(P, 1.9 * grain, 9, .66)
    near = N.mul(N.math('POWER', 2.718, N.mul(E, -9.)), rims)
    k = N.add(lump, N.mul(age, .045), N.mul(crev, .035), N.mul(near, .135), N.mul(T, .07), N.mul(rb, .115), N.mul(N.math('SUBTRACT', mid, .5), .16))
    speck = N.add(N.noise(P, 4.6 * grain, 9, .70), N.mul(near, .05), N.mul(N.math('SUBTRACT', big, .5), .22), N.mul(age, .03), 0. if chips >= 1 else -.022)      # hand-sized scabs all over
    prim = N.mx(N.step(k, .655 if chips >= 1 else .69, .661 if chips >= 1 else .696), N.step(speck, .652, .658))
    iron = N.mx(N.step(k, .682, .696), N.step(speck, .668, .682))
    c = N.mix(prim, c, N.mix(N.step(fine, .32, .7), srgb(122, 114, 98), srgb(160, 151, 133)))
    rust = N.mix(N.step(fine, .30, .70), srgb(43, 31, 24), srgb(84, 59, 43))
    c = N.mix(iron, c, rust)
    # brown halo that bleeds out of the scabs and runs down
    halo = N.mul(N.mx(N.step(k, .628, .685), N.step(speck, .625, .675)), N.inv(iron), .55 if chips >= 1 else .30)
    c = N.mix(halo, c, N.mix(N.step(fine, .3, .7), srgb(62, 48, 36), srgb(88, 71, 53)))
    # rust out of rivets and seams, soaked into the paint
    soak = N.math('MULTIPLY', T, N.math('MULTIPLY_ADD', N.noise(P, 5., 6, .65), 1.7, .12), clamp=True)
    seam = N.mul(N.step(E, .30, .0), N.step(N.add(run1, N.mul(age, .12)), .38, .64), .85 * rims)
    seam = N.mx(seam, N.mul(crev, N.step(mid, .42, .62), .8))
    soak = N.math('MAXIMUM', N.mul(soak, .92), seam, clamp=True)
    c = N.mix(soak, c, N.mix(N.step(fine, .25, .7), srgb(56, 40, 30), srgb(90, 67, 49)))
    # dirt in corners
    c = N.mix(N.mul(crev, .80), c, srgb(27, 24, 19))
    # lichen: small pale coins
    v = N.voro(N.warp(P, 11., .12), 6.5)
    lich = N.mul(N.step(v, .24, .12), N.step(N.noise(P, .7, 4), .58, .68), N.step(tiny, .36, .56), .55)
    c = N.mix(lich, c, N.mix(N.step(tiny, .35, .65), srgb(104, 109, 90), srgb(136, 139, 118)))
    # moss film where water stays; real cushions are geometry
    wetspot = N.add(N.mul(big, .45), N.mul(mid, .42), N.mul(crev, .22), N.mul(near, .08))
    ms = N.math('MULTIPLY', N.mul(N.step(up, .15, .78), N.step(wetspot, .455, .56)), moss, clamp=True)
    ms = N.math('MULTIPLY', ms, N.step(N.add(fine, N.mul(ms, .5)), .45, .72), clamp=True)
    c = N.mix(ms, c, N.mix(N.step(tiny, .3, .7), srgb(45, 52, 22), srgb(104, 110, 44)))
    # surface: sand casting, pits, thickness of the paint
    pit = N.step(N.voro(N.warp(P, 14., .03), 11.), .17, .06)
    pit = N.mul(pit, N.step(N.noise(P, 1.7, 3), .50, .62))
    c = N.mix(N.mul(pit, .8), c, srgb(50, 37, 29))
    r = N.math('MULTIPLY_ADD', fine, .20, .60)
    r = N.mx(r, N.mul(N.mx(N.mx(iron, ms), lich), .90))
    sheet = N.mul(N.step(N.noise(P, 2.4, 6, .62, stretch=(1., 1., .10)), .44, .64), N.step(fine, .30, .55))      # water runs in streaks; between them the chalk only turns dark
    c, r, w = N.wetten(c, r, .60, N.math('MULTIPLY_ADD', sheet, -.17, .50))
    w = N.mul(w, sheet)
    n = N.bump(N.noise(P, 3.2, 4, .5), .030, .55)
    n = N.bump(N.add(N.mul(fine, .7), N.mul(tiny, .3)), .010, .75, n)
    n = N.bump(N.inv(pit), .012, .9, n)
    n = N.bump(N.inv(N.add(N.mul(prim, .55), N.mul(iron, .45))), .0045, .9, n)
    n = N.bump(N.mul(ms, N.add(fine, tiny)), .022, .9, n)
    N.out(N.bsdf(c, r, 0., n, Specular_IOR_Level=.42, Coat_Weight=N.mul(w, .30), Coat_Roughness=.20))
    return m


def rusty(name, base, r0, r1, amount, rough, scale=5., rub=.02, polish=None, bump=.002, metal=1., green=0.):
    """Bare iron and steel left outside. amount 0..1 = how much is rust; rubbed edges stay bright."""
    m, N = mat(name)
    P = N.attr('rest')
    up = N.xyz(N.attr('restn'))[2]
    a, b, f = N.noise(P, scale, 9, .66), N.noise(P, scale * 5.5, 6, .6), N.noise(P, scale * 24, 4, .55)
    run = N.noise(P, scale * .8, 5, .6, stretch=(1, 1, .08))
    k = N.add(N.mul(a, .62), N.mul(b, .24), N.mul(run, .14))
    lo = .70 - .42 * amount
    rs = N.step(k, lo, lo + .13)
    e = N.mul(N.rub(rub), N.step(b, .34, .55)) if rub else 0.
    if rub:
        rs = N.mul(rs, N.inv(N.mul(e, .85)))
    c = N.mix(N.step(b, .3, .7), base, tuple(x * .62 for x in base[:3]) + (1,))
    if rub and polish:
        c = N.mix(e, c, polish)
    rc = N.mix(N.step(f, .32, .68), r0, r1)
    rc = N.mix(N.mul(N.step(b, .55, .75), .5), rc, tuple(x * .45 for x in r0[:3]) + (1,))
    c = N.mix(rs, c, rc)
    if green:
        c = N.mix(N.mul(N.step(N.add(a, N.mul(b, .3)), .66, .70), green), c, srgb(74, 80, 55))
    c = N.mix(N.mul(N.step(N.ao(.12), .6, .2), .7), c, srgb(26, 23, 19))
    r = N.add(N.mul(rs, .42), N.math('MULTIPLY_ADD', b, .18, rough - .05))
    c, r, w = N.wetten(c, r, .66, N.math('MULTIPLY_ADD', b, .30, .17))
    n = N.bump(N.add(N.mul(rs, N.add(f, b)), N.mul(b, .35)), bump, .8)
    N.out(N.bsdf(c, r, N.mul(N.inv(N.mul(rs, .95)), metal), n, Coat_Weight=N.mul(w, .30), Coat_Roughness=.14))
    return m


def worn(name, base, rough, scale=9., bloom=.5, metal=1.):
    """Dark steel forty years in the weather, seen from very close: thin brown bloom in fine grain, not patches; streaks
    below the bolts, small scabs, bright worn edges."""
    m, N = mat(name)
    P = N.attr('rest')
    side = N.inv(N.step(N.xyz(N.attr('restn'))[2], .35, .8))
    a, b, f = N.noise(P, scale, 10, .74), N.noise(P, scale * 5.2, 9, .70), N.noise(P, scale * 24, 5, .62)
    k = N.add(N.mul(a, .20), N.mul(b, .42), N.mul(f, .38))
    run = N.noise(P, scale * 2.6, 7, .64, stretch=(1., 1., .040))
    run2 = N.noise(P, scale * 7., 6, .6, stretch=(1., 1., .025))
    near = N.step(N.ao(.030, 6), .93, .55)                               # beside bolts, in corners
    under = N.step(N.ao(.10, 6), .95, .60)
    c = N.mix(N.step(b, .32, .68), tuple(x * .60 for x in base[:3]) + (1,), base)
    bl = N.mul(N.step(N.add(k, N.mul(under, .05)), .455, .585), bloom)
    c = N.mix(bl, c, N.mix(N.step(f, .3, .7), srgb(84, 61, 44), srgb(118, 86, 60)))
    st = N.mul(side, N.add(N.mul(N.step(run, .50, .70), .34), N.mul(N.step(run2, .53, .72), .24)), N.math('MULTIPLY_ADD', under, .7, .5))
    c = N.mix(st, c, srgb(88, 62, 43))
    scab = N.mul(N.step(N.add(k, N.mul(near, .05)), .572, .604), .5)
    c = N.mix(scab, c, N.mix(N.step(f, .35, .65), srgb(44, 32, 25), srgb(74, 53, 39)))
    c = N.mix(N.mul(near, .72), c, srgb(34, 27, 21))
    e = N.mul(N.rub(.0055, 6), N.step(b, .36, .52), N.inv(N.mul(scab, .7)))
    c = N.mix(N.mul(e, .85), c, srgb(158, 152, 142))
    ru = N.mx(N.mx(bl, scab), N.mx(st, N.mul(near, .6)))
    r = N.add(N.mul(ru, .30), N.math('MULTIPLY_ADD', b, .22, rough - .08), N.mul(e, -.08))
    c, r, w = N.wetten(c, r, .55, .15)
    n = N.bump(N.add(N.mul(ru, N.add(f, b)), N.mul(b, .3)), .0008, .8)
    N.out(N.bsdf(c, r, N.mul(N.inv(N.mul(ru, .9)), metal), n, Coat_Weight=N.mul(w, .55), Coat_Roughness=.05))
    return m


def split_rail(*a, **k):
    """Rail steel that is not there inside the lens tube (joint OX_look, its z = +Y of the head, tube 1 m across)."""
    m = rusty(*a, **k)
    N = N2.__new__(N2)                                     # N2(m) would clear the nodes
    N.t = m.node_tree
    out = next(n for n in m.node_tree.nodes if n.type == 'OUTPUT_MATERIAL')
    sh = out.inputs[0].links[0].from_socket
    tc = N.new('ShaderNodeTexCoord')
    tc.name = 'at_lens'
    x = N.new('ShaderNodeMixShader')
    N.put(x.inputs[0], N.step(N.math('ABSOLUTE', N.xyz(tc.outputs['Object'])[2]), .5001, .5000))
    N.t.links.new(sh, x.inputs[1])
    N.t.links.new(N.new('ShaderNodeBsdfTransparent').outputs[0], x.inputs[2])
    N.t.links.new(x.outputs[0], out.inputs[0])
    return m


def fine_metal(name, tone, rough, dirt=.35, scale=30., aniso=.0, tarnish=None, size=.0011):
    """Machined parts that lay folded away for forty years: clean steel, oil film, fine scratches."""
    m, N = mat(name)
    P = N.attr('rest')
    a, b = N.noise(P, scale, 6, .6), N.noise(P, scale * 8, 5, .6)
    s1 = N.noise(P, scale * 10, 3, .5, stretch=(1., .04, 1.))
    s2 = N.noise(N.warp(P, scale * .3, .01), scale * 9, 3, .5, stretch=(.05, 1., .7))
    cut = N.noise(P, scale * 34, 2, .5, stretch=(1., 1., .12))                                 # turning and milling marks
    c = N.mix(N.mul(N.step(a, .45, .72), .5), tone, tarnish or tuple(x * .55 for x in tone[:3]) + (1,))
    ao = N.step(N.ao(.018, 6), .85, .30)
    c = N.mix(N.mul(ao, .85), c, srgb(33, 27, 20))
    fre = N.mul(N.step(N.noise(P, scale * 3.1, 7, .7), .665, .70), dirt * 1.6)
    c = N.mix(fre, c, srgb(82, 62, 46))
    e = N.rub(size, 6)
    c = N.mix(N.mul(e, .6), c, tuple(min(1, x * 1.35) for x in tone[:3]) + (1,))
    r = N.add(rough, N.mul(N.step(a, .4, .75), .16), N.mul(N.step(s1, .60, .72), .10), N.mul(ao, .30), N.mul(fre, .3), N.mul(e, -.05))
    c, r, w = N.wetten(c, r, .82, .09)
    nb = N.new('ShaderNodeBevel', samples=6)
    nb.inputs['Radius'].default_value = size * .7
    n = N.bump(N.add(N.mul(cut, .5), N.mul(s1, .28), N.mul(s2, .22)), .00012, .55, nb.outputs[0])
    n = N.bump(N.add(b, N.mul(fre, -1.)), .00010, .5, n)
    N.out(N.bsdf(c, r, N.inv(N.mul(N.mx(fre, N.mul(ao, .6)), .8)), n, Anisotropic=aniso))
    return m


def lens(name, dust=0., coat=None, ior=1.52, tint=(1., 1., 1., 1.), mirror=0., shade=(.93, .95, .94, 1)):
    """Clear thick glass. Sunlight may pass (shadow rays go through), dust and dried drops sit on the front."""
    m, N = mat(name)
    P = N.attr('rest')
    lp = N.new('ShaderNodeLightPath')
    r = .0
    if dust:
        smear = N.noise(P, 5.5, 5, .6, stretch=(1, 1.6, .5))
        r = N.mul(N.step(smear, .52, .80), .035)
    kw = {}
    if coat:
        kw = dict(Thin_Film_Thickness=coat, Thin_Film_IOR=1.38)
    g = N.bsdf(tint, r, 0., None, Transmission_Weight=1., IOR=ior, **kw)
    sh = g.outputs[0]
    if mirror:                                                                              # old hard coating: a dark mirror from outside
        g = N.new('ShaderNodeBsdfRefraction')
        g.inputs['Color'].default_value, g.inputs['Roughness'].default_value, g.inputs['IOR'].default_value = (.86, .89, .90, 1), 0., ior
        gl = N.new('ShaderNodeBsdfAnisotropic')
        gl.inputs['Color'].default_value = (.95, .97, 1., 1)
        N.put(gl.inputs['Roughness'], N.mul(r, .5))
        lw = N.new('ShaderNodeLayerWeight')
        lw.inputs['Blend'].default_value = .5
        F = N.math('MULTIPLY_ADD', N.math('POWER', lw.outputs['Facing'], 5.), 1. - mirror, mirror, clamp=True)
        if mirror > .1:                                                                     # hardly any ghosts from the inside
            F = N.mul(F, N.math('MULTIPLY_ADD', N.new('ShaderNodeNewGeometry').outputs['Backfacing'], -.96, 1.))
        else:
            F = 0.
        x = N.new('ShaderNodeMixShader')
        N.put(x.inputs[0], F)
        N.t.links.new(g.outputs[0], x.inputs[1])
        N.t.links.new(gl.outputs[0], x.inputs[2])
        sh = x.outputs[0]
    if dust:
        d = N.new('ShaderNodeVectorMath', operation='DISTANCE')                     # from the middle of the glass
        N.put(d.inputs[0], P)
        d.inputs[1].default_value = LENS_AT
        rad = d.outputs['Value']
        spots = N.step(N.voro(N.warp(P, 60., .004), 46.), .30, .24)
        ringy = N.mul(spots, N.step(N.voro(N.warp(P, 60., .004), 46.), .17, .235))      # dried drops leave rings
        speck = N.step(N.voro(P, 210.), .16, .07)
        film = N.noise(P, 3.4, 6, .62)
        k = N.add(N.mul(N.step(film, .42, .78), .012), N.mul(N.step(rad, .405, .445), .10), N.mul(ringy, N.step(film, .50, .62), .06), N.mul(speck, .07), N.mul(N.step(N.noise(P, 21., 6, .6, stretch=(1, 1, .10)), .60, .74), .018))
        k = N.math('MULTIPLY', k, dust, clamp=True)
        k = N.mul(k, N.math('MULTIPLY_ADD', N.wet(), -.72, 1.))
        df = N.bsdf(srgb(139, 130, 112), .9)
        x = N.new('ShaderNodeMixShader')
        N.put(x.inputs[0], k)
        N.t.links.new(sh, x.inputs[1])
        N.t.links.new(df.outputs[0], x.inputs[2])
        sh = x.outputs[0]
    t = N.new('ShaderNodeBsdfTransparent')
    t.inputs[0].default_value = shade
    x = N.new('ShaderNodeMixShader')
    N.put(x.inputs[0], lp.outputs['Is Shadow Ray'])
    N.t.links.new(sh, x.inputs[1])
    N.t.links.new(t.outputs[0], x.inputs[2])
    N.out(x.outputs[0])
    return m


LENS_AT = (19.23, 7., 21.46)


LAMP_GAIN = 2.3                                                                              # 1 = clearly red on screen, never white


def lamp_mat():
    m, N = mat('ox_lamp')
    v = N.new('ShaderNodeValue')
    v.name = v.label = 'strength'                                                       # 0 = off, 1 = brightest of the pulse
    v.outputs[0].default_value = 0.
    b = N.bsdf(srgb(20, 5, 5), .5, Specular_IOR_Level=.1)
    b.inputs['Emission Color'].default_value = (.46, .0002, .0045, 1)                   # AgX pulls red towards orange: this lands on the film's red
    N.put(b.inputs['Emission Strength'], N.mul(v.outputs[0], LAMP_GAIN))
    N.out(b)
    return m


def flat(name, col, rough, bump=0., scale=20., vary=.35, metal=0., ao=0.):
    m, N = mat(name)
    P = N.attr('rest')
    n = N.noise(P, scale, 6, .62)
    c = N.mix(N.step(n, .3, .7), tuple(x * (1 - vary) for x in col[:3]) + (1,), tuple(min(1, x * (1 + vary)) for x in col[:3]) + (1,))
    if ao:
        c = N.mix(N.mul(N.step(N.ao(ao), .7, .2), .7), c, srgb(20, 18, 15))
    c, r, w = N.wetten(c, rough, .7, .25)
    N.out(N.bsdf(c, r, metal, N.bump(n, bump, .8) if bump else None))
    return m


def trap(name, v, sheen=0.):
    """Soot black that gives nothing back, not even in full sun."""
    m, N = mat(name)
    N.out(N.bsdf((v, v, v * 1.05, 1), 1. if not sheen else .35, 0., None, Specular_IOR_Level=sheen))
    return m


def water():
    m, N = mat('ox_water')
    lp = N.new('ShaderNodeLightPath')
    g = N.bsdf((1, 1, 1, 1), .0, Transmission_Weight=1., IOR=1.333)
    t = N.new('ShaderNodeBsdfTransparent')
    x = N.new('ShaderNodeMixShader')
    N.put(x.inputs[0], lp.outputs['Is Shadow Ray'])
    N.t.links.new(g.outputs[0], x.inputs[1])
    N.t.links.new(t.outputs[0], x.inputs[2])
    N.out(x.outputs[0])
    return m


R0, R1 = srgb(45, 32, 25), srgb(92, 67, 50)
kit.MAKERS.update({
    'ox': lambda: cast_paint('ox', srgb(47, 55, 42), srgb(68, 75, 58), srgb(92, 95, 80)),
    'ox_brow': lambda: cast_paint('ox_brow', srgb(47, 55, 42), srgb(64, 71, 55), srgb(84, 88, 73), .9, .5, 4.5, .40),                    # the frame of the eye: seen from a metre
    'ox_dark': lambda: cast_paint('ox_dark', srgb(34, 37, 30), srgb(47, 49, 39), srgb(64, 65, 53), .8, .8),
    'ox_rivet': lambda: rusty('ox_rivet', srgb(84, 78, 70), R0, srgb(98, 72, 54), .82, .55, 9., .008, srgb(128, 120, 108), .0016, green=.75),
    'ox_steel': lambda: rusty('ox_steel', srgb(98, 94, 88), R0, R1, .55, .48, 4., .02, srgb(150, 146, 138), .003),
    'ox_iron': lambda: rusty('ox_iron', srgb(62, 59, 55), R0, srgb(78, 57, 43), .62, .55, 14., .004, srgb(120, 115, 107), .0012),
    'ox_ring': lambda: worn('ox_ring', srgb(74, 71, 66), .40, 11., .38),
    'ox_ring2': lambda: worn('ox_ring2', srgb(60, 58, 55), .33, 15., .24),
    'ox_rail': lambda: split_rail('ox_rail', srgb(132, 128, 122), srgb(50, 37, 29), srgb(90, 68, 52), .42, .24, 7., .004, srgb(178, 174, 168), .0008),
    'ox_chrome': lambda: rusty('ox_chrome', srgb(138, 135, 128), srgb(54, 41, 32), srgb(94, 73, 56), .44, .30, 5., .004, srgb(195, 192, 186), .0008),
    'ox_bore': lambda: rusty('ox_bore', srgb(72, 68, 64), srgb(38, 28, 22), srgb(74, 54, 41), .60, .42, 6., .006, srgb(112, 106, 99), .0015),
    'ox_brass': lambda: fine_metal('ox_brass', srgb(158, 130, 78), .27, .22, 26., 0., srgb(98, 78, 48)),
    'ox_dial': lambda: fine_metal('ox_dial', srgb(164, 140, 92), .33, .30, 40., .0, srgb(92, 74, 48)),
    'ox_scale': lambda: flat('ox_scale', srgb(24, 20, 16), .8),
    'ox_fine': lambda: fine_metal('ox_fine', srgb(128, 124, 116), .34, .48, 24.),
    'ox_polish': lambda: fine_metal('ox_polish', srgb(150, 147, 141), .21, .30, 24.),
    'ox_pad': lambda: rusty('ox_pad', srgb(84, 80, 73), R0, srgb(84, 63, 48), .50, .56, 6., .02, srgb(130, 124, 114), .004),
    'ox_bay': lambda: flat('ox_bay', srgb(104, 110, 98), .5, .0006, 9., .22, 0., .3),
    'ox_black': lambda: flat('ox_black', srgb(31, 28, 25), .82, .003, 5., .4),
    'ox_baffle': lambda: trap('ox_baffle', .0011),
    'ox_lip': lambda: trap('ox_lip', .022, .3),
    'ox_blade': lambda: fine_metal('ox_blade', srgb(44, 45, 48), .42, .10, 30., .0, srgb(30, 29, 30)),
    'ox_rubber': lambda: flat('ox_rubber', srgb(34, 33, 31), .66, .0012, 26., .3),
    'ox_mirror': lambda: lens('ox_mirror', 1., mirror=.28, shade=(.16, .17, .17, 1)),
    'ox_glass': lambda: lens('ox_glass', 0., mirror=.008, shade=(.6, .6, .6, 1)),
    'ox_glass_in': lambda: lens('ox_glass_in', 0., mirror=.010),
    'ox_water': water,
    'ox_lamp': lamp_mat,
})
