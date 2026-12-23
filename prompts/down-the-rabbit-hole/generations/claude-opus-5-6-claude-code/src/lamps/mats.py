"""Materials for the lamps. All names start LMP_."""
import bpy

TEX = '/root/work/alice/tex/'


class G:
    """Tiny node graph helper: values, colours and sockets can be mixed freely as inputs."""
    def __init__(s, name):
        m = bpy.data.materials.new('LMP_' + name); m.use_nodes = True; s.m = m; s.t = m.node_tree; s.t.nodes.clear()
        s.out = s.t.nodes.new('ShaderNodeOutputMaterial'); s._c = {}

    def n(s, typ, inp=None, out=0, **kw):
        n = s.t.nodes.new('ShaderNode' + typ)
        for k, v in kw.items(): setattr(n, k, v)
        for k, v in (inp or {}).items(): s.put(n.inputs[k], v)
        return n.outputs[out]

    def put(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, sock)
        elif sock.type in ('RGBA',) and isinstance(v, (tuple, list)): sock.default_value = tuple(v) + ((1,) if len(v) == 3 else ())
        elif sock.type == 'RGBA': sock.default_value = (v, v, v, 1)
        else: sock.default_value = v

    def math(s, op, a, b=0.0, c=None, clamp=False):
        n = s.t.nodes.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
        s.put(n.inputs[0], a); s.put(n.inputs[1], b)
        if c is not None: s.put(n.inputs[2], c)
        return n.outputs[0]

    def mul(s, *a):
        r = a[0]
        for b in a[1:]: r = s.math('MULTIPLY', r, b)
        return r

    def add(s, *a):
        r = a[0]
        for b in a[1:]: r = s.math('ADD', r, b)
        return r

    def inv(s, a): return s.math('SUBTRACT', 1.0, a)

    def sm(s, a, b, x):
        """smoothstep"""
        n = s.t.nodes.new('ShaderNodeMapRange'); n.interpolation_type = 'SMOOTHSTEP'
        s.put(n.inputs['Value'], x); n.inputs['From Min'].default_value = a; n.inputs['From Max'].default_value = b
        return n.outputs['Result']

    def rng(s, x, a, b, c, d):
        n = s.t.nodes.new('ShaderNodeMapRange'); s.put(n.inputs['Value'], x)
        for k, v in zip(('From Min', 'From Max', 'To Min', 'To Max'), (a, b, c, d)): n.inputs[k].default_value = v
        return n.outputs['Result']

    def mix(s, f, a, b, mode='MIX'):
        n = s.t.nodes.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = mode; n.clamp_factor = True
        s.put(n.inputs[0], f); s.put(n.inputs[6], a); s.put(n.inputs[7], b)
        return n.outputs[2]

    def ramp(s, f, stops, interp='LINEAR'):
        n = s.t.nodes.new('ShaderNodeValToRGB'); s.put(n.inputs[0], f); e = n.color_ramp.elements; n.color_ramp.interpolation = interp
        while len(e) < len(stops): e.new(.5)
        for el, (p, c) in zip(e, stops):
            el.position = p; el.color = (tuple(c) + (1,)) if isinstance(c, (tuple, list)) else (c, c, c, 1)
        return n.outputs[0]

    @property
    def obj(s):
        if 'o' not in s._c: s._c['o'] = s.n('TexCoord', out='Object')
        return s._c['o']

    @property
    def rand(s):
        if 'r' not in s._c: s._c['r'] = s.n('ObjectInfo', out='Random')
        return s._c['r']

    def attr(s, name='LMPa'):
        """R,G,B,A sockets"""
        if name not in s._c:
            n = s.t.nodes.new('ShaderNodeAttribute'); n.attribute_name = name
            c = s.n('SeparateColor', {'Color': n.outputs['Color']}, 'Red').node
            s._c[name] = (c.outputs[0], c.outputs[1], c.outputs[2], n.outputs['Alpha'])
        return s._c[name]

    def oattr(s, name):
        n = s.t.nodes.new('ShaderNodeAttribute'); n.attribute_type = 'OBJECT'; n.attribute_name = name; return n.outputs['Fac']

    def pos(s, scale=1.0, sh=(0, 0, 0)):
        """object coordinates, moved per copy so no two lamps have the same stains"""
        if 'p' not in s._c:
            k = s.n('CombineXYZ', {0: s.mul(s.rand, 3.1), 1: s.mul(s.rand, 1.7), 2: s.mul(s.rand, 2.3)})
            s._c['p'] = s.n('VectorMath', {0: s.obj, 1: k}, operation='ADD')
        return s.n('Mapping', {'Vector': s._c['p'], 'Scale': scale if isinstance(scale, tuple) else (scale,) * 3, 'Location': sh})

    def noise(s, scale, detail=4.0, rough=.55, stretch=(1, 1, 1), dist=0.0, sh=0.0):
        return s.n('TexNoise', {'Vector': s.pos(tuple(scale * k for k in stretch), (sh, sh, sh)), 'Scale': 1.0, 'Detail': detail, 'Roughness': rough, 'Distortion': dist})

    def img(s, path, size=.12, data=True, sh=0.0):
        """box projected picture, `size` metres across"""
        im = bpy.data.images.load(TEX + path, check_existing=True); im.colorspace_settings.name = 'Non-Color' if data else 'sRGB'
        n = s.t.nodes.new('ShaderNodeTexImage'); n.image = im; n.projection = 'BOX'; n.projection_blend = .35
        s.put(n.inputs[0], s.pos(1 / size, (sh, sh, sh))); return n.outputs[0]

    def bump(s, h, dist, strength=1.0, normal=None):
        d = {'Height': h, 'Distance': dist, 'Strength': strength}
        if normal is not None: d['Normal'] = normal
        return s.n('Bump', d)

    def bsdf(s, **k):
        names = dict(col='Base Color', metal='Metallic', rough='Roughness', normal='Normal', ior='IOR', trans='Transmission Weight', coat='Coat Weight', coatr='Coat Roughness',
                     sss='Subsurface Weight', sssr='Subsurface Radius', ssss='Subsurface Scale', em='Emission Color', ems='Emission Strength', spec='Specular IOR Level', aniso='Anisotropic')
        return s.n('BsdfPrincipled', {names[a]: b for a, b in k.items()})

    def mixs(s, f, a, b): return s.n('MixShader', {0: f, 1: a, 2: b})

    def noshadow(s, sh, col=(1, 1, 1), block=0.0):
        """let light through: transparent for shadow rays"""
        f = s.n('LightPath', out='Is Shadow Ray')
        t = s.n('BsdfTransparent', {0: col})
        if block: f = s.mul(f, 1 - block)
        return s.mixs(f, sh, t)

    def done(s, sh, sampling=True):
        s.t.links.new(sh, s.out.inputs[0])
        if not sampling: s.m.cycles.emission_sampling = 'NONE'
        return s.m


IMP = 'SurfaceImperfections003/SurfaceImperfections003_2K-JPG_Opacity.jpg'
FIN = 'Fingerprints004/Fingerprints004_2K-JPG_Opacity.jpg'
SCR = 'Scratches004/Scratches004_2K-JPG_Opacity.jpg'
SME = 'Smear005/Smear005_2K-JPG_Opacity.jpg'


def metal(name, bright, dull, dark, tarnish=.35, r0=.17, r1=.52, dustk=.5, spun=.0, bumpk=1.0, green=0.0):
    """Old metal: rubbed bright on edges, dulled in patches, black in the recesses, dust on tops, soot where painted."""
    g = G(name); ao, ed, du, so = g.attr()
    n1 = g.noise(26, 6, .62, dist=.6); n2 = g.noise(150, 3, .6, sh=4.0); imp = g.img(IMP, .16)
    fin = g.img(FIN, .11, sh=.3); scr = g.img(SCR, .09); sme = g.img(SME, .2, sh=.7)
    t = g.add(tarnish - .5, g.mul(g.math('SUBTRACT', n1, .5), 1.15), g.mul(g.math('SUBTRACT', g.noise(75, 6, .7, sh=1.5), .5), .8), g.mul(g.math('SUBTRACT', n2, .5), .35), g.mul(g.inv(ao), 1.25), g.mul(ed, -.75), g.mul(imp, .22),
              g.mul(sme, .15), g.mul(g.math('SUBTRACT', g.rand, .5), .28))
    runs = g.sm(.56, .74, g.noise(85, 3, .5, stretch=(1, 1, .07), sh=12)); t = g.add(t, g.mul(runs, .30))
    t = g.math('ADD', t, .34, clamp=True)
    col = g.ramp(t, [(0, bright), (.45, dull), (1, dark)])
    if green: col = g.mix(g.mul(g.sm(.62, .85, g.noise(60, 5, sh=9)), g.sm(.3, .75, g.inv(ao)), green), col, (.10, .16, .11))
    rough = g.math('ADD', g.add(g.rng(t, 0, 1, r0, r1), g.mul(fin, .13), g.mul(imp, .12)), g.mul(scr, .10), clamp=True)
    dust = g.mul(du, g.sm(.35, .75, g.noise(45, 5, sh=2)), dustk)
    d2 = g.math('MAXIMUM', dust, g.math('MULTIPLY', so, g.sm(.18, .62, g.add(g.mul(so, .75), g.mul(g.noise(120, 4, sh=6), .4)))), clamp=True)
    col = g.mix(d2, col, g.mix(g.sm(.08, .3, so), (.15, .125, .095), (.012, .010, .009)))
    h = g.add(g.mul(n1, .6), g.mul(n2, .12), g.mul(scr, -.05))
    nor = g.bump(h, .0006 * bumpk, .55)
    if spun:
        w = g.noise(1.0, 2, .7, stretch=(6, 6, 1900)); nor = g.bump(w, .00003 * spun, .8, nor)
    b = g.bsdf(col=col, metal=g.inv(g.mul(d2, .95)), rough=g.math('MAXIMUM', rough, g.mul(d2, .85)), normal=nor)
    return g.done(b)


def painted(name, paint, under, chip=.5, rough=.35, rust=(.16, .055, .02), gloss=0.0, bump=1.0):
    """Japanned or painted tin: chipped at edges to dull tin with rust at the border."""
    g = G(name); ao, ed, du, so = g.attr()
    n1 = g.noise(38, 7, .66, dist=.4); n2 = g.noise(170, 4, .65, sh=3); imp = g.img(IMP, .14); scr = g.img(SCR, .10)
    c = g.add(g.mul(ed, 1.15), g.mul(g.math('SUBTRACT', n1, .5), 1.5), g.mul(g.math('SUBTRACT', n2, .5), .9), g.mul(scr, .25), chip - .75, g.mul(g.math('SUBTRACT', g.rand, .5), .15))
    k = g.sm(.10, .15, c); halo = g.sm(-.04, .12, c)
    pc = g.mix(g.mul(imp, .6), paint, tuple(x * 1.5 + .012 for x in paint)); pc = g.mix(g.mul(g.inv(ao), .8), pc, (.012, .009, .007))
    uc = g.mix(g.sm(.42, .62, g.noise(70, 6, sh=8)), under, rust)
    col = g.mix(halo, pc, g.mix(.55, pc, rust)); col = g.mix(k, col, uc)
    dust = g.mul(du, g.sm(.3, .7, g.noise(45, 5, sh=2)), .55)
    d2 = g.math('MAXIMUM', dust, g.mul(so, g.sm(.15, .6, g.add(g.mul(so, .7), g.mul(n2, .4)))), clamp=True)
    col = g.mix(d2, col, g.mix(g.sm(.08, .3, so), (.16, .135, .105), (.010, .009, .008)))
    met = g.mul(k, g.inv(d2), g.inv(g.sm(.42, .62, g.noise(70, 6, sh=8))), .9)
    r = g.math('ADD', g.add(rough, g.mul(imp, .22), g.mul(k, .12)), g.mul(d2, .5), clamp=True)
    nor = g.bump(g.add(g.mul(n1, .5), g.mul(k, -.35), g.mul(n2, .1)), .0007 * bump, .6)
    return g.done(g.bsdf(col=col, metal=met, rough=r, normal=nor, coat=gloss, coatr=.15))


def iron(name='iron'):
    """Hand forged iron: near black scale, oily by the bowl, brown rust in the hollows, rubbed grey on corners."""
    g = G(name); ao, ed, du, so = g.attr()
    n1 = g.noise(40, 8, .68, dist=.5); n2 = g.noise(210, 5, .7, sh=5)
    v = g.n('TexVoronoi', {'Vector': g.pos(95), 'Scale': 1.0, 'Smoothness': .6}, 'Distance', feature='SMOOTH_F1')
    base = g.ramp(n1, [(.25, (.028, .024, .022)), (.5, (.060, .046, .037)), (.75, (.115, .066, .040))])
    ru = g.mul(g.sm(.5, .72, g.add(g.mul(n2, .6), g.mul(n1, .5))), .8)
    col = g.mix(ru, base, (.135, .058, .026)); col = g.mix(g.mul(ed, .8), col, (.30, .27, .24))
    oil = g.sm(.05, .5, so); col = g.mix(g.mul(oil, .8), col, (.012, .009, .007))
    r = g.math('SUBTRACT', g.add(.50, g.mul(ru, .3), g.mul(ed, -.12)), g.mul(oil, .28), clamp=True)
    nor = g.bump(g.add(g.mul(v, .8), g.mul(n1, .7), g.mul(n2, .25)), .0011, .75)
    return g.done(g.bsdf(col=col, metal=g.mul(g.inv(ru), .75), rough=r, normal=nor))


def thin_glass(name='chimney', tint=(.60, .645, .60), haze=.011, refl=.5, sootk=1.0):
    """Clear blown glass as one or two thin walls: clear in the middle, darker and mirror bright toward the edge.
    No bending of light, so the flame stays crisp and noise free, and lamplight passes."""
    g = G(name); ao, ed, du, so = g.attr()
    c = g.inv(g.n('LayerWeight', {'Blend': .5}, 'Facing'))       # |N.I|
    e = g.inv(c)
    fr = g.add(.043, g.mul(.95, g.math('POWER', e, 5.0)))
    tr = g.n('BsdfTransparent', {0: g.mix(g.math('POWER', e, 3.2), (.985, .99, .984), tint)})
    wav = g.bump(g.noise(20, 2, .5), .0011, .35)
    gl = g.n('BsdfGlossy', {'Color': (refl,) * 3, 'Roughness': 0.0, 'Normal': wav})
    sh = g.mixs(g.math('MINIMUM', fr, .9), tr, gl)
    # bloom of dust, streaks and prints: catches the flame's light
    imp = g.img(IMP, .10); sme = g.img(SME, .13, sh=.4); fin = g.img(FIN, .07)
    hz = g.mul(g.add(.25, g.mul(imp, .9), g.mul(sme, 1.6), g.mul(fin, .8), g.mul(du, 6)), haze, g.add(1.0, g.mul(g.math('POWER', e, 2.0), 3.0)))
    df = g.n('AddShader', {0: g.n('BsdfDiffuse', {0: (.42, .39, .35)}), 1: g.n('BsdfTranslucent', {0: (.42, .39, .35)})})
    sh = g.mixs(hz, sh, df)
    # soot: brown film, thick and black at the rim, broken up by noise
    s = g.math('MULTIPLY', g.math('POWER', g.math('MULTIPLY', so, g.add(.35, g.mul(g.noise(55, 6, .65, stretch=(1, 1, .35)), 1.3)), clamp=True), 1.5), sootk, clamp=True)
    sd = g.mixs(.12, g.n('BsdfTransparent', {0: g.mix(s, (.80, .66, .47), (.10, .06, .035))}), g.n('BsdfDiffuse', {0: (.030, .022, .016)}))
    sh = g.mixs(g.mul(s, .93), sh, sd)
    return g.done(g.noshadow(sh, (.96, .955, .94)))


def solid_glass(name='pressed', col=(.96, .985, .965), rough=.012, bumpy=.5):
    """Thick pressed glass, really bends light."""
    g = G(name); ao, ed, du, so = g.attr()
    imp = g.img(IMP, .10); fin = g.img(FIN, .08)
    nor = g.bump(g.add(g.noise(55, 3), g.mul(g.noise(300, 2, sh=3), .06)), .0006 * bumpy, .5)
    gl = g.n('BsdfGlass', {'Color': col, 'Roughness': g.add(rough, g.mul(fin, .05), g.mul(imp, .03)), 'IOR': 1.5, 'Normal': nor})
    df = g.n('BsdfDiffuse', {0: (.30, .27, .22)})
    sh = g.mixs(g.math('MULTIPLY', g.add(g.mul(du, .05), g.mul(imp, .006), g.mul(g.inv(ao), .004)), 1.0, clamp=True), gl, df)
    return g.done(g.noshadow(sh, tuple(x * .86 for x in col)))


def oil(name='paraffin'):
    """The wall of the reservoir below the oil level. Glass and paraffin bend light almost alike, so the two are one solid
    and this surface only stains what is seen through it."""
    g = G(name)
    e = g.n('LayerWeight', {'Blend': .5}, 'Facing')
    return g.done(g.n('BsdfTransparent', {0: g.mix(g.math('POWER', e, 2.0), (.95, .86, .60), (.80, .62, .30))}))


def frosted(name='frost', tint=(.92, .88, .80), clear=.62, dens=.8, glow=.26, hot=(.22, 1.25, 3.0)):
    """Acid frosted or opal glass: glows from the light inside, still lets most lamplight through."""
    g = G(name); ao, ed, du, so = g.attr()
    n1 = g.noise(22, 4); imp = g.img(IMP, .16)
    c = g.mix(g.mul(imp, .35), tint, tuple(x * .72 for x in tint)); c = g.mix(g.mul(du, .5), c, (.35, .30, .24)); c = g.mix(g.mul(so, .85), c, (.10, .06, .035))
    # a real globe scatters forward: brightest where the flame stands behind it, falling off to the edge
    fc = g.inv(g.n('LayerWeight', {'Blend': .5}, 'Facing')); k = g.mul(g.add(hot[0], g.mul(g.math('POWER', fc, hot[2]), hot[1])), glow)
    tl = g.n('BsdfTranslucent', {0: g.n('VectorMath', {0: g.mix(.8, c, (1.0, .80, .58), 'MULTIPLY'), 'Scale': k}, operation='SCALE')}); df = g.n('BsdfDiffuse', {0: c})
    b = g.mixs(.42, tl, df)
    e = g.inv(g.n('LayerWeight', {'Blend': .5}, 'Facing')); e = g.inv(e)
    tr = g.n('BsdfTransparent', {0: (.95, .90, .82)})
    b = g.mixs(g.add(dens, g.mul(g.math('POWER', e, 2.0), 1 - dens)), tr, b)
    fr = g.add(.035, g.mul(.55, g.math('POWER', e, 4.0)))
    gl = g.n('BsdfGlossy', {'Color': (1, 1, 1), 'Roughness': g.add(.26 if clear > .5 else .10, g.mul(imp, .15)), 'Normal': g.bump(n1, .0004, .4)})
    sh = g.mixs(fr, b, gl)
    return g.done(g.noshadow(sh, tuple(x * clear for x in (1.0, .93, .80))))


def porcelain(name='porcelain'):
    """Soft paste porcelain, hand painted (paint_vase.py), rubbed gilding, crazed glaze."""
    g = G(name); ao, ed, du, so = g.attr()
    p = g.n('SeparateXYZ', {0: g.obj}, 'Z').node
    u = g.math('FRACT', g.math('DIVIDE', g.math('ARCTAN2', p.outputs[1], p.outputs[0]), 6.2831853)); v = g.rng(p.outputs[2], .035, .232, 0, 1)
    uv = g.n('CombineXYZ', {0: u, 1: v})
    def pic(f, cs):
        im = bpy.data.images.load(TEX + 'lmp_vase/' + f, check_existing=True); im.colorspace_settings.name = cs; return g.n('TexImage', {0: uv}, image=im)
    n1 = g.noise(30, 5); col = pic('col.png', 'sRGB')
    gold = g.mul(pic('gilt.png', 'Non-Color'), g.sm(.40, .50, g.add(g.mul(g.noise(170, 5, sh=7), .7), g.mul(n1, .32))))
    col = g.mix(gold, col, (.56, .35, .13))
    cr = g.n('TexVoronoi', {'Vector': g.pos(170), 'Scale': 1.0}, 'Distance', feature='DISTANCE_TO_EDGE')
    col = g.mix(g.mul(g.inv(g.sm(.0, .035, cr)), g.sm(.42, .62, g.noise(18, 3, sh=11)), .45), col, (.16, .11, .065))
    col = g.mix(g.mul(g.inv(ao), .8), col, (.08, .06, .04))
    dust = g.mul(du, g.sm(.35, .7, g.noise(45, 5, sh=2)), .45); col = g.mix(dust, col, (.22, .19, .15))
    imp = g.img(IMP, .15); fin = g.img(FIN, .10)
    return g.done(g.bsdf(col=col, metal=g.mul(gold, .9), rough=g.math('ADD', g.add(.13, g.mul(imp, .20), g.mul(fin, .14), g.mul(gold, .15)), g.mul(dust, .6), clamp=True), normal=g.bump(g.add(n1, g.mul(g.noise(140, 2), .1), g.mul(gold, .02)), .0009, .35), spec=.5))


def wax(name='wax', sss=1.0):
    g = G(name); ao, ed, du, so = g.attr()
    n1 = g.noise(60, 5); col = g.mix(n1, (.74, .60, .37), (.82, .71, .50)); col = g.mix(g.mul(du, .22), col, (.32, .26, .19)); col = g.mix(so, col, (.05, .035, .02))
    b = g.bsdf(col=col, rough=g.add(.33, g.mul(n1, .2)), sss=sss, sssr=(1.0, .70, .46), ssss=.0036, normal=g.bump(g.noise(120, 4, sh=3), .0006, .35), ior=1.44)
    return g.done(b)


def wick(name='wick'):
    """Woven cotton, charred at the top; A of LMPa = char 0..1, the last tenth glows"""
    g = G(name); ao, ed, du, so = g.attr()
    w = g.mul(g.n('TexWave', {'Vector': g.obj, 'Scale': 330, 'Distortion': .25}, 'Fac', bands_direction='Z'), g.n('TexWave', {'Vector': g.obj, 'Scale': 260, 'Distortion': .25}, 'Fac', bands_direction='X'))
    col = g.mix(w, (.42, .34, .22), (.62, .53, .38)); col = g.mix(g.sm(.05, .4, so), col, (.006, .005, .005))
    b = g.bsdf(col=col, rough=.95, em=(1.0, .16, .02), ems=g.mul(g.sm(.93, 1.0, so), g.sm(.45, .7, g.noise(900, 2)), 1.6), normal=g.bump(w, .0004, .7))
    return g.done(b, sampling=False)


def black(name='void'):
    g = G(name); return g.done(g.bsdf(col=(.006, .005, .004), rough=.85))


def flame_mat(name='flame', strength=12.0):
    """Skin-only flame: opacity and colour come from how squarely the surface faces the eye and from height."""
    g = G(name); H, _, _, _ = g.attr('LMPf')
    w = g.sm(0.0, 1.0, g.oattr('weightless')); pw = g.math('MULTIPLY', g.oattr('power'), 1.0, clamp=True)
    c = g.inv(g.n('LayerWeight', {'Blend': .5}, 'Facing'))
    # ---- warm tongue
    lum = g.ramp(H, [(0, .01), (.10, .045), (.22, .20), (.36, .52), (.54, .95), (.72, 1.0), (.90, .66), (1, .32)])
    dark = g.mul(g.inv(g.sm(.10, .40, H)), g.sm(.45, .95, c))
    lum = g.mul(lum, g.inv(g.mul(dark, .86)))
    lum = g.mul(lum, g.add(.35, g.mul(.65, g.sm(.15, .80, c))))
    colr = g.mix(g.sm(.12, .75, c), (1.0, .25, .030), (1.0, .56, .165))
    colr = g.mix(g.inv(g.sm(.12, .42, H)), colr, (1.0, .26, .035))
    colr = g.mix(g.mul(g.sm(.80, 1.0, H), .7), colr, (1.0, .36, .06))
    warm = g.n('VectorMath', {0: colr, 'Scale': g.mul(lum, strength)}, operation='SCALE')
    base = g.mul(g.inv(g.sm(.02, .27, H)), g.add(.35, g.mul(1.0, g.inv(g.sm(.2, .9, c)))))
    blue = g.n('VectorMath', {0: (.055, .19, 1.0), 'Scale': g.mul(base, 1.25)}, operation='SCALE')
    warm = g.n('VectorMath', {0: warm, 1: blue}, operation='ADD')
    aw = g.mul(g.sm(.0, .86, c), g.ramp(H, [(0, .10), (.12, .28), (.28, .72), (.45, .95), (.8, .97), (.93, .85), (1, .55)]))
    # ---- weightless shell: a dim blue bubble, brightest just inside its limb
    limb = g.mul(g.sm(.0, .30, c), g.inv(g.sm(.22, .95, c)))
    cool = g.mix(g.sm(.2, 1.0, c), (.045, .17, 1.0), (.10, .20, .85))
    cool = g.n('VectorMath', {0: cool, 'Scale': g.mul(g.add(.55, g.mul(limb, 3.2)), g.add(.72, g.mul(H, .5)), 1.9)}, operation='SCALE')
    ac = g.mul(g.sm(.0, .30, c), g.add(.22, g.mul(limb, .55)))
    col = g.mix(w, warm, cool); al = g.add(g.mul(aw, g.inv(w)), g.mul(ac, w))
    al = g.mul(al, g.sm(0, .35, pw), g.inv(g.n('NewGeometry', out='Backfacing')), g.inv(g.n('LightPath', out='Is Shadow Ray')))
    refl = g.inv(g.mul(g.n('LightPath', out='Is Glossy Ray'), .72))      # a flame's mirror image in the chimney is faint next to the flame
    sh = g.mixs(al, g.n('BsdfTransparent', {0: (1, 1, 1)}), g.n('Emission', {0: col, 1: g.mul(pw, refl)}))
    return g.done(sh, sampling=False)


def make():
    M = {}
    M['brass'] = metal('brass', (.62, .40, .158), (.31, .175, .066), (.050, .031, .018), tarnish=.43, spun=1.0, green=.14)
    M['burner'] = metal('brass_burner', (.60, .385, .15), (.25, .135, .052), (.035, .022, .014), tarnish=.55, r0=.24, r1=.6, green=.12)
    M['brass_old'] = metal('brass_old', (.55, .36, .145), (.24, .145, .062), (.038, .026, .017), tarnish=.60, r0=.24, r1=.6, green=.25)
    M['reflector'] = metal('reflector', (.36, .34, .30), (.17, .15, .12), (.040, .030, .021), tarnish=.62, r0=.22, r1=.6)
    M['tin'] = painted('tin_black', (.018, .017, .016), (.30, .28, .25), chip=.43)
    M['tin_plain'] = metal('tin_plain', (.42, .40, .37), (.21, .19, .165), (.06, .042, .03), tarnish=.5, r0=.3, r1=.62)
    M['iron'] = iron()
    M['chimney'] = thin_glass(); M['pane'] = thin_glass('pane', tint=(.50, .56, .50), haze=.0045, refl=.25)
    M['rim'] = solid_glass('rim', rough=.0, bumpy=.0); M['pressed'] = solid_glass(); M['oil'] = oil()
    M['frost'] = frosted(); M['opal'] = frosted('opal', tint=(.86, .84, .78), clear=.42, dens=.97, glow=.40, hot=(.55, .6, 1.5))
    M['porcelain'] = porcelain(); M['wax'] = wax(); M['wax_cold'] = wax('wax_cold', .0); M['wick'] = wick(); M['void'] = black(); M['flame'] = flame_mat()
    g = G('lamp_oil'); M['lampoil'] = g.done(g.bsdf(col=(.055, .030, .010), rough=.06, spec=.5, normal=g.bump(g.noise(60, 2), .0004, .3)))
    return M
