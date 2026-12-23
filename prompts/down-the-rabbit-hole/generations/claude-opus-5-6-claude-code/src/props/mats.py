"""Materials for the props. get('name') builds PRP_name once."""
import bpy
TEX = '/root/work/alice/tex/'; ART = TEX + 'PRP_art/'


class N:
    def __init__(s, name):
        s.m = bpy.data.materials.new('PRP_' + name); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear(); s.out = s.t.nodes.new('ShaderNodeOutputMaterial'); s._a = s._o = None

    def new(s, kind, props=None, **inp):
        n = s.t.nodes.new('ShaderNode' + kind)
        for k, v in (props or {}).items(): setattr(n, k, v)
        for k, v in inp.items(): s.put(n.inputs[k.replace('_', ' ')], v)
        return n

    def put(s, sock, v):
        if v is None: return
        if hasattr(v, 'is_output'): s.t.links.new(v, sock)
        else:
            if isinstance(v, (tuple, list)) and len(v) == 3 and sock.type == 'RGBA': v = (*v, 1)
            sock.default_value = v

    def math(s, op, a, b=None, c=None, clamp=False):
        n = s.t.nodes.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
        for i, v in enumerate((a, b, c)):
            if v is not None: s.put(n.inputs[i], v)
        return n.outputs[0]

    def mul(s, a, b): return s.math('MULTIPLY', a, b)
    def add(s, a, b): return s.math('ADD', a, b)

    def step(s, x, a, b, lo=0., hi=1.):
        n = s.new('MapRange', dict(interpolation_type='SMOOTHSTEP')); s.put(n.inputs['Value'], x); n.inputs['From Min'].default_value = a; n.inputs['From Max'].default_value = b; n.inputs['To Min'].default_value = lo; n.inputs['To Max'].default_value = hi; return n.outputs[0]

    def mix(s, f, a, b, mode='MIX'):
        n = s.t.nodes.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = mode; n.clamp_factor = True; s.put(n.inputs[0], f); s.put(n.inputs[6], a); s.put(n.inputs[7], b); return n.outputs[2]

    def fmix(s, f, a, b):
        n = s.t.nodes.new('ShaderNodeMix'); n.data_type = 'FLOAT'; s.put(n.inputs[0], f); s.put(n.inputs[2], a); s.put(n.inputs[3], b); return n.outputs[0]

    def at(s):
        """rubbed, dust, dirt, item number"""
        if not s._a:
            a = s.new('Attribute', dict(attribute_name='prp')); q = s.new('SeparateColor', Color=a.outputs['Color']); s._a = (q.outputs[0], q.outputs[1], q.outputs[2], a.outputs['Alpha'])
        return s._a

    def var(s, k=1.0):
        """0..1, different for every item and every copy"""
        o = s.new('ObjectInfo'); return s.math('FRACT', s.mul(s.add(s.at()[3], o.outputs['Random']), k))

    def obj(s):
        if not s._o:
            c = s.new('TexCoord'); v = s.new('CombineXYZ', X=s.mul(s.at()[3], 3.7), Y=s.mul(s.at()[3], 1.9), Z=s.mul(s.at()[3], 2.3)); a = s.new('VectorMath', dict(operation='ADD')); s.put(a.inputs[0], c.outputs['Object']); s.put(a.inputs[1], v.outputs[0]); s._o = a.outputs[0]
        return s._o

    def scale(s, v, k):
        n = s.new('VectorMath', dict(operation='MULTIPLY')); s.put(n.inputs[0], v); s.put(n.inputs[1], k if isinstance(k, tuple) else (k, k, k)); return n.outputs[0]

    def img(s, path, vec=None, data=True, box=False, ext='REPEAT'):
        im = bpy.data.images.load(path if path[0] == '/' else ART + path + '.png', check_existing=True); im.colorspace_settings.name = 'Non-Color' if data else 'sRGB'
        n = s.new('TexImage', dict(image=im, extension=ext))
        if box: n.projection = 'BOX'; n.projection_blend = .25
        if vec is not None: s.put(n.inputs[0], vec)
        return n

    def rgb(s, c): q = s.new('SeparateColor', Color=c); return q.outputs[0], q.outputs[1], q.outputs[2]
    def uv(s): return s.new('UVMap', dict(uv_map='uv')).outputs[0]
    def noise(s, sc, det=2., rough=.5, vec=None, dist=0.): return s.new('TexNoise', Vector=vec or s.obj(), Scale=float(sc), Detail=float(det), Roughness=rough, Distortion=dist).outputs[0]

    def dirt(s, k=6.): return s.rgb(s.img('dirt', s.scale(s.obj(), k), box=True).outputs[0])

    def bump(s, h, dist, strength=1., normal=None): return s.new('Bump', Height=h, Distance=dist, Strength=strength, Normal=normal).outputs[0]

    def surf(s, col, rough, normal=None, metal=0., dust=.55, grime=.6, coat=0., spec=.5, extra=None, dirtc=(.045, .030, .018), dustc=(.30, .255, .20)):
        """common dirt and dust on top of everything, then the shader"""
        w, d, o, v = s.at(); a, b, c = s.dirt(5.3)
        g = s.math('MULTIPLY', s.step(o, .18, .75), s.math('MULTIPLY_ADD', a, 1.1, .35), clamp=True); g = s.mul(g, grime); col = s.mix(g, col, dirtc); rough = s.fmix(s.mul(g, .8), rough, .75)
        amt = s.math('MULTIPLY', s.mul(d, dust), s.step(s.math('MULTIPLY_ADD', b, .35, s.mul(a, .65)), .25, .75, .55, 1.1), clamp=True); col = s.mix(amt, col, dustc); rough = s.fmix(amt, rough, .95); metal = s.fmix(amt, metal, 0.) if metal else 0.
        p = s.new('BsdfPrincipled', Base_Color=col, Roughness=rough, Metallic=metal, Normal=normal); p.inputs['Specular IOR Level'].default_value = spec
        if coat: p.inputs['Coat Weight'].default_value = coat; p.inputs['Coat Roughness'].default_value = .12
        for k, q in (extra or {}).items(): s.put(p.inputs[k], q)
        s.put(s.out.inputs[0], p.outputs[0]); return s.m


# ---------- recipes
def glaze(name, base, alt, crackle=.6, spot=.7, rough=.16, art=None, ink=(.007, .026, .135), biscuit=(.42, .33, .23), peel=.00012, dust=.30, mott=.5, peelscale=150, metric=False, grime=.55, stain=.42):
    dust = .13 if art else dust; s = N(name); w, d, o, v = s.at(); r = s.rgb(s.img('glaze', s.scale(s.obj(), 1 / .16), box=True).outputs[0]); m = s.math('MULTIPLY_ADD', r[2], 1.6, -.3, True); col = s.mix(s.mul(m, mott), base, alt); vv = s.var(); col = s.mix(s.mul(vv, .5), col, alt)
    a, b, c = s.dirt(4.1); st = s.math('MAXIMUM', s.step(a, .52, .92), s.mul(s.step(o, .15, .7), s.step(b, .3, .7))); col = s.mix(s.mul(st, stain), col, tuple(x * y for x, y in zip(alt, (.62, .47, .30))))
    if art:
        q = s.img(art, s.uv()).outputs[0]; q = s.rgb(q)[0]; tone = s.mix(s.var(3.7), ink, tuple(x * 1.6 for x in ink)); q = s.mul(s.math('POWER', q, .7), .96); col = s.mix(q, col, tone)
    col = s.mix(s.mul(r[1], spot), col, (.07, .035, .018)); col = s.mix(s.mul(r[0], crackle), col, (.16, .09, .045))
    ch = s.step(s.math('ADD', w, s.mul(s.math('SUBTRACT', b, .5), .9)), .72, .86); col = s.mix(ch, col, biscuit)
    rg = s.math('MULTIPLY_ADD', c, .22, rough); rg = s.fmix(ch, rg, .8); h = s.math('SUBTRACT', s.noise(peelscale, 2.), s.mul(ch, 1.5)); nm = s.bump(h, peel)
    return s.surf(col, rg, nm, dust=dust, grime=grime)


def salt(name, base, alt, rough=.30, peel=.00035, dust=.5):
    """salt glaze: orange-peel skin, brown and grey flushes"""
    s = N(name); a, b, c = s.dirt(3.); v = s.var(); n1 = s.noise(9, 4., .6); col = s.mix(s.step(s.math('MULTIPLY_ADD', v, .3, n1), .4, .85), base, alt); n2 = s.noise(420, 2., .6); col = s.mix(s.step(n2, .5, .68, 0, .55), col, tuple(x * .35 for x in base)); w = s.at()[0]
    r = s.rgb(s.img('glaze', s.scale(s.obj(), 1 / .11), box=True).outputs[0]); col = s.mix(s.mul(r[1], .8), col, (.03, .018, .01)); ch = s.step(s.add(w, s.mul(b, .7)), 1.05, 1.2); col = s.mix(ch, col, (.36, .26, .17))
    h = s.add(s.noise(420, 2., .6), s.mul(s.noise(40, 2.), 1.2)); return s.surf(col, s.math('MULTIPLY_ADD', c, .25, rough), s.bump(h, peel), dust=dust)


def metal(name, base, tarnish, rough=.22, amount=.6, dents=.0006, wearc=None, dust=.45, lin=None):
    s = N(name); w, d, o, v = s.at(); a, b, c = s.dirt(4.7); a2, b2, c2 = s.dirt(13.); vv = s.var()
    t = s.math('ADD', s.mul(s.step(a, .25, .8), .8), s.mul(o, .9)); t = s.math('ADD', t, s.math('MULTIPLY_ADD', vv, .5, -.35)); t = s.math('MULTIPLY', s.math('SUBTRACT', t, s.mul(w, .8)), amount, clamp=True)
    col = s.mix(t, base, tarnish); col = s.mix(s.mul(s.step(b2, .62, .9), .5), col, tuple(x * .35 for x in tarnish)); col = s.mix(s.mul(w, .5), col, wearc or tuple(min(1, x * 1.15) for x in base))
    rg = s.math('ADD', s.math('MULTIPLY_ADD', t, .33, rough), s.math('MULTIPLY_ADD', c2, .16, -.03)); h = s.add(s.noise(28, 2.), s.mul(c2, .05)); return s.surf(col, rg, s.bump(h, dents), metal=1., dust=dust, grime=.5, extra=lin)


def painted(name, base, art=None, gold=(.60, .40, .16), rust=.6, under=(.34, .33, .31), rough=.3):
    """japanned or painted tinplate, worn through on the edges"""
    s = N(name); w, d, o, v = s.at(); a, b, c = s.dirt(6.); a2, b2, c2 = s.dirt(17.); col = s.mix(s.mul(a, .6), base, tuple(x * .55 + .004 for x in base)); met = 0.
    if art: q = s.rgb(s.img(art, s.uv()).outputs[0])[0]; col = s.mix(q, col, gold); met = s.mul(q, .75)
    f = s.math('ADD', s.math('ADD', w, s.mul(b2, .7)), s.mul(a, .55)); ch = s.step(f, 1.02, 1.10); ch = s.math('MAXIMUM', ch, s.mul(s.step(b2, .84, .90), s.step(a, .45, .75))); ru = s.step(a2, .35, .65); u = s.mix(s.mul(ru, rust), under, (.16, .062, .026)); col = s.mix(ch, col, u)
    met = s.fmix(ch, met, s.math('SUBTRACT', 1., s.mul(ru, rust))); rg = s.fmix(ch, s.math('MULTIPLY_ADD', c, .3, rough), .5)
    return s.surf(col, rg, s.bump(s.math('SUBTRACT', s.noise(30, 2.), s.mul(ch, .25)), .0005), metal=met, dust=.34, grime=.6)


def wood(name, tex, tint, mean, mult=1.4, rough=.55, con=1.3, dust=.5, dark=None, coat=0., bump=.00025):
    s = N(name); w, d, o, v = s.at(); x = s.new('SeparateXYZ', Vector=s.uv()); u = s.new('CombineXYZ', X=x.outputs[1], Y=x.outputs[0]).outputs[0]; vv = s.at()[3]; dark = dark or tuple(q * .30 for q in tint); of = s.new('CombineXYZ', X=s.mul(vv, 5.3), Y=s.mul(vv, 3.1)); q = s.new('VectorMath', dict(operation='MULTIPLY_ADD')); s.put(q.inputs[0], u); s.put(q.inputs[1], (mult, mult, mult)); s.put(q.inputs[2], of.outputs[0])
    D = f'{TEX}{tex}/{tex}'; c = s.img(D + '_diff_2k.jpg', q.outputs[0], data=False).outputs[0]; k = s.math('POWER', s.math('DIVIDE', s.new('RGBToBW', Color=c).outputs[0], mean), con); k = s.math('MINIMUM', k, 1.8); h = s.new('CombineColor', Red=k, Green=k, Blue=k).outputs[0]
    def tn(t): n = s.new('VectorMath', dict(operation='MULTIPLY')); s.put(n.inputs[0], h); s.put(n.inputs[1], t); return n.outputs[0]
    col = tn(tint); a, b, cc = s.dirt(5.)
    col = s.mix(s.mul(s.step(a, .35, .85), .45), col, dark); col = s.mix(s.mul(w, .35), col, tn(tuple(q * 1.35 for q in tint))); vr = s.var(2.3); col = s.mix(s.mul(vr, .3), col, dark)
    hh = s.rgb(s.img(D + '_rough_2k.jpg', q.outputs[0]).outputs[0])[0]; g = s.new('RGBToBW', Color=c).outputs[0]; return s.surf(col, s.math('MULTIPLY_ADD', hh, .3, rough - .15), s.bump(g, bump), dust=dust, coat=coat)


def glass(name, tint, edge, ior=1.07, seeds=.5, dustk=.35):
    """blown glass on one wall: tinted, darker at the edges, wavy; lets lamplight through"""
    s = N(name); a, b, c = s.dirt(4.); lw = s.new('LayerWeight', Blend=.5).outputs['Facing']; f = s.math('POWER', lw, 2.2); vv = s.var(); col = s.mix(f, s.mix(vv, tint, tuple(x ** 1.35 for x in tint)), edge)
    r = s.rgb(s.img('glaze', s.scale(s.obj(), 1 / .10), box=True).outputs[0]); h = s.add(s.noise(22, 2.), s.mul(r[1], seeds * .12)); nm = s.bump(h, .0022)
    ref = s.new('BsdfRefraction', Color=col, Roughness=.0, IOR=ior, Normal=nm).outputs[0]; gl = s.new('BsdfGlossy', Color=(1, 1, 1), Roughness=s.math('MULTIPLY_ADD', c, .10, .02), Normal=nm).outputs[0]; fr = s.new('Fresnel', IOR=1.5, Normal=nm).outputs[0]
    m = s.new('MixShader'); s.put(m.inputs[0], s.math('MULTIPLY', fr, 1.25, clamp=True)); s.put(m.inputs[1], ref); s.put(m.inputs[2], gl)
    at = s.at(); du = s.math('ADD', s.mul(at[1], .5), s.mul(at[2], .05)); du = s.math('MULTIPLY', s.math('ADD', du, s.mul(s.step(a, .55, .95), .14)), dustk, clamp=True); df = s.new('BsdfDiffuse', Color=(.30, .26, .21)).outputs[0]
    m2 = s.new('MixShader'); s.put(m2.inputs[0], du); s.put(m2.inputs[1], m.outputs[0]); s.put(m2.inputs[2], df)
    lp = s.new('LightPath').outputs['Is Shadow Ray']; tr = s.new('BsdfTransparent', Color=s.mix(.25, col, edge)).outputs[0]; m3 = s.new('MixShader'); s.put(m3.inputs[0], lp); s.put(m3.inputs[1], m2.outputs[0]); s.put(m3.inputs[2], tr); s.put(s.out.inputs[0], m3.outputs[0]); return s.m


def tea(name, dens=(1.5, 8., 32.), ior=1.333, haze=.06):
    """clear liquid with true refraction. Colour deepens with the distance travelled inside (Beer), without a volume"""
    s = N(name); lp = s.new('LightPath'); gm = s.new('NewGeometry'); L = lp.outputs['Ray Length']; bk = gm.outputs['Backfacing']; ch = [s.math('EXPONENT', s.mul(L, -k)) for k in dens]; cc = s.new('CombineColor', Red=ch[0], Green=ch[1], Blue=ch[2]).outputs[0]
    col = s.mix(bk, (1, 1, 1), cc); nm = s.bump(s.noise(45, 1.), .0002, .3); g = s.new('BsdfGlass', Color=col, Roughness=0., IOR=ior, Normal=nm).outputs[0]
    hz = s.new('BsdfTranslucent', Color=(.95, .50, .12)).outputs[0]; mh = s.new('MixShader'); mh.inputs[0].default_value = haze; s.put(mh.inputs[1], g); s.put(mh.inputs[2], hz); g = mh.outputs[0]
    lw = s.new('LayerWeight', Blend=.5).outputs['Facing']; sh = s.mix(s.math('POWER', lw, 1.5), (1.0, .80, .46), (.25, .10, .02)); tr = s.new('BsdfTransparent', Color=sh).outputs[0]; m = s.new('MixShader'); s.put(m.inputs[0], lp.outputs['Is Shadow Ray']); s.put(m.inputs[1], g); s.put(m.inputs[2], tr); s.put(s.out.inputs[0], m.outputs[0]); return s.m


def jam(name, col, trans=.35, rough=.12, lump=.0012):
    s = N(name); n = s.noise(45, 3., .55); c = s.mix(s.step(n, .25, .75), tuple(x * .55 for x in col), col); p = s.new('BsdfPrincipled', Base_Color=c, Roughness=rough, Normal=s.bump(n, lump)); t = s.new('BsdfTranslucent', Color=tuple(min(1, x * 2.2) for x in col)).outputs[0]; m = s.new('MixShader'); m.inputs[0].default_value = trans; s.put(m.inputs[1], p.outputs[0]); s.put(m.inputs[2], t); s.put(s.out.inputs[0], m.outputs[0]); return s.m


def cloth(name, check=None, tint=(1, 1, 1), pitch=.00085, slub=.10):
    s = N(name); u = s.uv(); D = TEX + 'rough_linen/rough_linen'; q = s.scale(u, 1 / .19); c = s.img(D + '_diff_2k.jpg', q, data=False).outputs[0]; g = s.new('RGBToBW', Color=c).outputs[0]; k = s.math('MINIMUM', s.math('POWER', s.math('DIVIDE', g, .36), 4.), 1.7); base = s.mix(1., tint, s.new('CombineColor', Red=k, Green=k, Blue=k).outputs[0], 'MULTIPLY')
    if check:
        x = s.new('SeparateXYZ', Vector=s.scale(u, 2 / .0095)); a = s.step(s.math('SINE', s.mul(x.outputs[0], 3.1416)), -.12, .12); b = s.step(s.math('SINE', s.mul(x.outputs[1], 3.1416)), -.12, .12); f = s.math('MULTIPLY_ADD', s.add(a, b), .42, .04); base = s.mix(s.mul(f, .8), base, s.mix(1., base, check, 'MULTIPLY'))
    y = s.new('SeparateXYZ', Vector=s.scale(u, 6.2832 / pitch)); jit = s.mul(s.noise(260, 2.), 2.2); wa, wb = s.math('SINE', s.add(y.outputs[0], jit)), s.math('SINE', s.add(y.outputs[1], jit)); wv = s.math('MULTIPLY', wa, wb); th = s.math('MULTIPLY_ADD', s.math('MAXIMUM', wa, wb), .5, .5)
    kk = s.math('MULTIPLY_ADD', wv, slub, s.math('MULTIPLY_ADD', th, slub * 2, 1 - slub * 1.6)); base = s.mix(1., base, s.new('CombineColor', Red=kk, Green=kk, Blue=kk).outputs[0], 'MULTIPLY')
    a, b, c2 = s.dirt(7.); base = s.mix(s.mul(s.step(a, .45, .9), .45), base, (.22, .14, .07)); nm = s.new('NormalMap', Color=s.img(D + '_nor_gl_2k.jpg', q).outputs[0], Strength=1.3).outputs[0]; nm = s.bump(s.noise(75, 3., .55), .0022, .8, nm); nm = s.bump(s.math('MULTIPLY_ADD', wv, .4, th), pitch * .22, .8, nm)
    return s.surf(base, .9, nm, dust=.4, grime=.55, extra={'Sheen Weight': .15})


def plain(name, col, rough=.6, alt=None, sc=30, bump=.0002, metal=0., dust=.5, grime=.6, spec=.5, extra=None, bsc=300, coat=0.):
    s = N(name); n = s.noise(sc, 4., .6); c = s.mix(s.step(n, .35, .7), col, alt or tuple(x * .6 for x in col)); c = s.mix(s.mul(s.var(4.1), .35), c, alt or tuple(x * .6 for x in col)); return s.surf(c, s.math('MULTIPLY_ADD', n, .15, rough - .07), s.bump(s.noise(bsc, 3.), bump), dust=dust, grime=grime, spec=spec, extra=extra, coat=coat)


def printed(name, art, rough=.6, varnish=0., cells=None, dust=.35, tint=(1, 1, 1), grime=.5):
    s = N(name); c = s.img(art, s.uv(), data=False).outputs[0]; c = s.mix(1., c, tint, 'MULTIPLY'); w = s.at()[0]; b = s.dirt(9.)[1]; c = s.mix(s.step(s.add(w, s.mul(b, .6)), .85, 1.2, 0, .6), c, (.42, .31, .19)); return s.surf(c, rough, s.bump(s.noise(500, 3.), .00006), dust=dust, coat=varnish, grime=grime)


def pastry(name):
    """short crust: pale in the hollows, browned on the edges"""
    s = N(name); w, d, o, v = s.at(); n = s.noise(38, 4., .6); n2 = s.noise(260, 4., .65); n3 = s.noise(900, 3.); f = s.math('ADD', s.mul(n, .75), s.math('ADD', s.mul(w, .75), s.mul(n2, .30))); f = s.math('ADD', f, s.mul(o, -.35)); col = s.mix(s.step(f, .35, .72), (.62, .43, .225), (.46, .235, .085)); col = s.mix(s.step(f, .78, 1.12), col, (.20, .078, .026)); col = s.mix(s.mul(s.step(n3, .55, .75), .35), col, (.74, .58, .36))
    h = s.add(s.mul(n2, 1.), s.mul(n3, .35)); return s.surf(col, s.math('MULTIPLY_ADD', n2, .3, .42), s.bump(h, .0011), dust=.04, grime=.15, extra={'Sheen Weight': .05})


def letterpaper(name):
    """old rag paper with ink on it; lets some lamplight through"""
    s = N(name); c = s.img('letters', s.uv(), data=False).outputs[0]; nm = s.bump(s.add(s.noise(420, 3.), s.mul(s.noise(60, 3.), 2.)), .00016); p = s.new('BsdfPrincipled', Base_Color=c, Roughness=.78, Normal=nm); p.inputs['Specular IOR Level'].default_value = .3; t = s.new('BsdfTranslucent', Color=s.mix(1., c, (1., .86, .62), 'MULTIPLY'), Normal=nm).outputs[0]; m = s.new('MixShader'); m.inputs[0].default_value = .22; s.put(m.inputs[1], p.outputs[0]); s.put(m.inputs[2], t); s.put(s.out.inputs[0], m.outputs[0]); return s.m


def marm():
    s = N('marmalade'); u = s.uv(); w, d, o, v = s.at(); c = s.img('marm_col', u, data=False).outputs[0]; r = s.rgb(s.img('marm_rough', u).outputs[0])[0]; n = s.new('NormalMap', Color=s.img('marm_nrm', u).outputs[0], Strength=.26).outputs[0]
    b = s.noise(900, 4., .65); b2 = s.noise(3000, 2., .6); ch = s.step(s.math('ADD', w, s.mul(s.math('SUBTRACT', b, .5), .45)), .46, .54); bis = s.mix(s.step(b, .35, .7), (.50, .42, .31), (.30, .22, .14)); col = s.mix(ch, c, bis); rg = s.fmix(ch, s.math('MULTIPLY_ADD', r, .8, -.03), .85); n = s.bump(s.mul(ch, s.add(b, s.mul(b2, .4))), .0004, 1., n)
    p = s.new('BsdfPrincipled', Base_Color=col, Roughness=rg, Normal=n); p.inputs['Specular IOR Level'].default_value = .55; s.put(s.out.inputs[0], p.outputs[0]); return s.m


def marm_in():
    """the inside: glaze, tea-stained, with a dried film of marmalade"""
    s = N('marmalade_in'); w, d, o, v = s.at(); r = s.rgb(s.img('glaze', s.scale(s.obj(), 1 / .12), box=True).outputs[0]); base = s.mix(r[2], (.60, .55, .45), (.52, .45, .33)); base = s.mix(s.mul(r[0], .75), base, (.17, .09, .045)); base = s.mix(s.mul(r[1], .7), base, (.08, .045, .025))
    x = s.new('SeparateXYZ', Vector=s.new('TexCoord').outputs['Object']); z = x.outputs[2]; n = s.noise(55, 5., .62); n2 = s.noise(210, 4., .6); st = s.noise(1., 4., .6, s.scale(s.obj(), (130, 130, 17)))
    lvl = s.math('ADD', s.mul(s.math('SUBTRACT', n, .5), .075), s.mul(s.math('SUBTRACT', st, .5), .09)); f = s.step(s.math('SUBTRACT', z, lvl), .031, .013)   # the last scrapings
    bare = s.step(s.noise(38, 4., .6, dist=.6), .40, .56); f = s.mul(f, s.fmix(bare, .16, s.step(n2, .28, .52, .45, .95))); ringm = s.step(s.math('ABSOLUTE', s.math('SUBTRACT', z, s.math('MULTIPLY_ADD', n, .010, .064))), .0044, .0010); f = s.math('MAXIMUM', f, s.mul(s.mul(ringm, s.step(n2, .32, .54, .12, 1.)), s.step(s.noise(31, 3., .6), .36, .52, .25, 1.)))
    smear = s.mul(s.step(st, .56, .72), s.step(z, .092, .05)); f = s.math('MAXIMUM', f, s.mul(smear, .85)); film = s.mul(s.step(z, .068, .060), s.math('MULTIPLY_ADD', s.step(st, .38, .62), .30, .10)); f = s.math('MAXIMUM', f, film); am = s.mix(s.step(n2, .3, .75), (.86, .36, .045), (.56, .17, .018)); col = s.mix(s.mul(f, .92), base, am); halo = s.step(s.math('SUBTRACT', z, lvl), .05, .01); col = s.mix(s.mul(halo, .3), col, (.40, .22, .07))
    ch = s.step(s.math('ADD', w, s.mul(s.math('SUBTRACT', s.noise(900, 4., .65), .5), .45)), .46, .54); col = s.mix(ch, col, (.46, .38, .27)); rg = s.fmix(f, .2, s.math('MULTIPLY_ADD', n2, .16, .05)); rg = s.fmix(ch, rg, .85); nm = s.bump(s.mul(f, s.add(1.1, n2)), .0009)
    p = s.new('BsdfPrincipled', Base_Color=col, Roughness=rg, Normal=nm); s.put(s.out.inputs[0], p.outputs[0]); return s.m


def mirror():
    s = N('mirror'); u = s.uv(); q = s.rgb(s.img('fox', u).outputs[0]); f = q[0]; a, b, c = s.dirt(3.); g = s.new('BsdfGlossy', Color=s.mix(q[1], (.80, .79, .74), (.68, .66, .58)), Roughness=s.math('MULTIPLY_ADD', c, .05, .012), Normal=s.bump(s.noise(7, 1.), .0012)).outputs[0]
    d = s.new('BsdfPrincipled', Base_Color=s.mix(b, (.045, .036, .027), (.012, .011, .010)), Roughness=.12).outputs[0]; m = s.new('MixShader'); s.put(m.inputs[0], s.math('MULTIPLY_ADD', f, .9, .02)); s.put(m.inputs[1], g); s.put(m.inputs[2], d); du = s.new('BsdfDiffuse', Color=(.35, .30, .24)).outputs[0]
    m2 = s.new('MixShader'); s.put(m2.inputs[0], s.step(a, .35, 1., .004, .035)); s.put(m2.inputs[1], m.outputs[0]); s.put(m2.inputs[2], du); s.put(s.out.inputs[0], m2.outputs[0]); return s.m


W = (.68, .66, .60); C = (.62, .55, .42)
R = {
 'marm': marm, 'marm_in': marm_in, 'mirror': mirror,
 'white': lambda n: glaze(n, (.62, .595, .53), (.52, .475, .385), .85, .8, stain=.6),
 'cream': lambda n: glaze(n, (.56, .465, .305), (.45, .34, .19), .85, .7, .14, stain=.6),
 'pearl': lambda n: glaze(n, (.64, .64, .61), (.55, .545, .49), .5, .35, .10),
 'blue_a': lambda n: glaze(n, W, (.58, .575, .52), .35, .2, .10, 'plate_a'), 'blue_b': lambda n: glaze(n, W, (.60, .57, .49), .45, .2, .10, 'plate_b', (.012, .034, .13)), 'blue_c': lambda n: glaze(n, W, (.60, .58, .52), .4, .2, .10, 'plate_c'),
 'brown_d': lambda n: glaze(n, W, (.60, .56, .46), .5, .3, .10, 'plate_d', (.075, .030, .016)), 'strip_d': lambda n: glaze(n, W, (.60, .56, .46), .5, .3, .10, 'strip_d', (.075, .030, .016)), 'strip_a': lambda n: glaze(n, W, (.58, .575, .52), .35, .2, .10, 'strip_a'), 'strip_b': lambda n: glaze(n, W, (.58, .575, .52), .4, .2, .10, 'strip_b'), 'strip_c': lambda n: glaze(n, (.62, .56, .44), (.54, .46, .33), .45, .3, .12, 'strip_c', (.03, .06, .15)),
 'brown': lambda n: glaze(n, (.075, .028, .012), (.030, .012, .006), .08, .3, .10, biscuit=(.36, .20, .11), mott=1., peel=.0002),
 'slip': lambda n: glaze(n, (.135, .072, .033), (.050, .024, .012), .35, .8, .15, biscuit=(.42, .26, .15), mott=1.),
 'green_glaze': lambda n: glaze(n, (.060, .085, .042), (.028, .042, .020), .2, .4, .14, biscuit=(.42, .27, .16), mott=1.),
 'biscuit': lambda n: plain(n, (.44, .36, .27), .85, (.30, .22, .15)), 'terracotta': lambda n: plain(n, (.36, .16, .085), .85, (.25, .11, .06)),
 'salt_grey': lambda n: salt(n, (.27, .23, .175), (.36, .31, .24)), 'salt_brown': lambda n: salt(n, (.085, .046, .024), (.135, .085, .048)), 'salt_tan': lambda n: salt(n, (.32, .21, .11), (.42, .31, .18)),
 'copper': lambda n: metal(n, (.80, .36, .20), (.20, .085, .045), .20, .8), 'copper_old': lambda n: metal(n, (.62, .27, .15), (.09, .045, .03), .30, 1.0),
 'tinning': lambda n: metal(n, (.50, .48, .45), (.16, .14, .12), .38, .8), 'brass': lambda n: metal(n, (.72, .50, .20), (.17, .10, .035), .20, .75, .0003), 'gold': lambda n: metal(n, (.95, .66, .24), (.42, .22, .06), .16, .4, .0001, dust=.1),
 'silver': lambda n: metal(n, (.80, .78, .73), (.12, .10, .085), .2, .8, .0002), 'steel': lambda n: metal(n, (.42, .41, .40), (.09, .06, .045), .32, .8, .0002), 'iron': lambda n: metal(n, (.10, .092, .085), (.095, .042, .022), .5, .9, .0005),
 'tinplate': lambda n: metal(n, (.46, .45, .43), (.15, .10, .07), .36, .9, .0009), 'japan': lambda n: painted(n, (.012, .010, .009), 'tin'), 'japan_plain': lambda n: painted(n, (.014, .010, .008)), 'tin_green': lambda n: painted(n, (.055, .085, .055), rough=.4), 'tin_red': lambda n: painted(n, (.095, .018, .012), rough=.4), 'tin_cream': lambda n: painted(n, (.46, .39, .26), rough=.4),
 'pine': lambda n: wood(n, 'coated_pine', (.36, .225, .105), .085, 1.6, .6, .55), 'ash': lambda n: wood(n, 'ash_veneer', (.40, .27, .15), .30, 1.6, .6), 'cherry': lambda n: wood(n, 'cherry_veneer', (.29, .145, .065), .45, 1.6, .45, 1.6, coat=.15), 'olive': lambda n: wood(n, 'olive_veneer', (.33, .21, .10), .48, 1.8, .5), 'mahogany': lambda n: wood(n, 'cherry_veneer', (.052, .019, .010), .45, 1.6, .35, 2.0, coat=.4), 'ebony': lambda n: wood(n, 'ash_veneer', (.020, .015, .012), .30, 1.6, .35, coat=.3),
 'willow': lambda n: plain(n, (.36, .215, .105), .55, (.20, .105, .045), 14, .0003), 'willow_old': lambda n: plain(n, (.21, .125, .065), .6, (.11, .06, .03), 14, .0003),
 'cork': lambda n: plain(n, (.30, .20, .10), .85, (.12, .070, .034), 160, .0006, bsc=700), 'string': lambda n: plain(n, (.44, .34, .21), .95, (.27, .19, .10), 60, .0004, bsc=1500), 'leather': lambda n: plain(n, (.085, .04, .02), .5, (.04, .02, .012), 40, .0003, bsc=900),
 'bone': lambda n: plain(n, (.66, .57, .41), .32, (.46, .33, .18), 25, .0001, coat=.2), 'bone_red': lambda n: plain(n, (.24, .032, .022), .32, (.12, .015, .010), 40, .0001, coat=.2), 'egg_w': lambda n: plain(n, (.68, .56, .42), .5, (.58, .42, .28), 20, .00008, grime=.35, dust=.2, bsc=1200), 'egg_b': lambda n: plain(n, (.47, .27, .155), .5, (.40, .20, .105), 60, .00008, grime=.35, dust=.2, bsc=1200),
 'wax': lambda n: plain(n, (.66, .56, .37), .42, (.52, .40, .22), 20, .0002, extra={'Subsurface Weight': .4, 'Subsurface Radius': (.012, .006, .003), 'Subsurface Scale': .6}), 'dark': lambda n: plain(n, (.008, .006, .005), .9), 'paper': lambda n: plain(n, (.60, .50, .33), .85, (.44, .32, .17), 20, .0001), 'ink': lambda n: plain(n, (.006, .006, .010), .1, dust=.1), 'lacquer': lambda n: plain(n, (.045, .012, .008), .12, (.012, .006, .005), 35, .00005, coat=.6), 'feather': lambda n: plain(n, (.56, .52, .44), .75, (.36, .31, .24), 9, .0001, dust=.15, grime=.3), 'sand': lambda n: plain(n, (.50, .30, .17), .95, (.36, .20, .11), 900, .0003, dust=0., bsc=2500),
 'sugar': lambda n: plain(n, (.70, .67, .60), .8, (.60, .55, .45), 60, .0008, bsc=500), 'pickle': lambda n: jam(n, (.30, .24, .07), .35), 'plum': lambda n: jam(n, (.075, .012, .022), .15), 'jam_red': lambda n: jam(n, (.115, .008, .006), .45), 'jam_amber': lambda n: jam(n, (.42, .13, .012), .5), 'oil': lambda n: glass(n, (.86, .60, .16), (.40, .17, .015), 1.10, 0., 0.), 'physic': lambda n: glass(n, (.84, .46, .14), (.34, .10, .012), 1.10, 0., 0.), 'soap': lambda n: plain(n, (.50, .42, .27), .5, (.40, .30, .16), 20, .0002),
 'cloth': lambda n: cloth(n, None, (.62, .55, .42)), 'gingham': lambda n: cloth(n, (.030, .070, .20), (.62, .57, .47)), 'gingham_red': lambda n: cloth(n, (.30, .035, .025), (.62, .56, .45)), 'sacking': lambda n: cloth(n, None, (.35, .26, .155), .0019, .22),
 'glass_clear': lambda n: glass(n, (.90, .93, .89), (.42, .52, .46)), 'glass_thin': lambda n: glass(n, (.95, .96, .93), (.62, .68, .62), 1.012, 0., .2), 'glass_aqua': lambda n: glass(n, (.70, .87, .81), (.14, .33, .28)), 'glass_green': lambda n: glass(n, (.30, .46, .15), (.012, .035, .008), seeds=.8), 'glass_brown': lambda n: glass(n, (.46, .15, .025), (.035, .007, .001)), 'glass_lens': lambda n: glass(n, (.96, .97, .95), (.6, .7, .65), 1.12, 0., .15), 'glass_blue': lambda n: glass(n, (.05, .09, .48), (.003, .006, .06)),
 'pastry': pastry, 'letters': letterpaper, 'jam_tart': lambda n: jam(n, (.20, .011, .009), .38, .07, .004), 'tea': lambda n: tea(n), 'peel': lambda n: jam(n, (.60, .22, .025), .35),
 'globe': lambda n: printed(n, 'globe', .32, .5), 'celestial': lambda n: printed(n, 'celestial', .32, .5), 'cards': lambda n: printed(n, 'cards', .5, dust=.15), 'dial': lambda n: printed(n, 'dial', .6), 'labels': lambda n: printed(n, 'labels', .8, tint=(.86, .84, .80)),
}
_c = {}
def get(name):
    if name not in _c: f = R[name]; _c[name] = f() if name in ('marm', 'marm_in', 'mirror') else f(name)
    return _c[name]
