"""World 6 helper: the air and the materials. Pattern sizes are in metres; h.size() (and the 'met' attribute on limbs) turn them into world units."""
from base import *
from w1_mats import H

def sun_vec(W): a, b = math.radians(W.sun_dir[0]), math.radians(W.sun_dir[1]); return np.array([math.sin(b) * math.sin(a), -math.cos(b) * math.sin(a), math.cos(a)])

def air(W, warm='d3d3b0', cool='5d7468', glow='fff0cc', far=.70, deep=.26, power=.50):
    """Haze for this world. How far you can see grows with the camera's distance, so each zoom level has its own soft distance; mist also lies in the depths, cool there and warm towards the sun.
    Replaces the node group that base.py made; W.v_scale and W.v_off keep their meaning. W.v_d is the camera's distance from the flower."""
    g = W.haze; g.nodes.clear(); n = NT(g); h = H(n); gi, go = n('NodeGroupInput'), n('NodeGroupOutput'); m = h.m
    W.v_scale, W.v_off, W.v_d = (n('ShaderNodeValue') for _ in range(3)); W.v_scale.outputs[0].default_value = 1; W.v_d.outputs[0].default_value = 40.0; d = W.v_d.outputs[0]
    geo = n('ShaderNodeNewGeometry').outputs; dist = m('DIVIDE', m('MAXIMUM', m('SUBTRACT', n('ShaderNodeCameraData').outputs['View Distance'], W.v_off), 0.0), W.v_scale); rel = m('DIVIDE', dist, d)
    z = m('DIVIDE', m('DIVIDE', h.xyz(geo['Position'])[2], W.v_scale), d); f1 = m('MULTIPLY', m('SUBTRACT', 1.0, m('POWER', m('MAXIMUM', m('DIVIDE', rel, .95), 1.0), -power)), far)
    f2 = m('MULTIPLY', m('MULTIPLY', h.mr(z, -.45, -2.6), deep), h.mr(rel, .7, 2.0)); fac = m('SUBTRACT', 1.0, m('MULTIPLY', m('SUBTRACT', 1.0, f1), m('SUBTRACT', 1.0, f2)))
    to = n('ShaderNodeVectorMath', {0: geo['Incoming'], 1: tuple(-sun_vec(W))}, operation='DOT_PRODUCT').outputs[1]; col = h.mix(h.mr(z, -1.25, .15), cool, warm); col = h.mix(m('MULTIPLY', h.mr(to, -.35, .85), .75), col, glow); W.v_bright = n('ShaderNodeValue'); W.v_bright.outputs[0].default_value = .62
    em = n('ShaderNodeEmission', {0: col, 1: m('MULTIPLY', m('MULTIPLY', W.v_bright, h.mr(to, -.75, .55, .34, 1.12)), h.mr(z, -2.4, .05, .30, 1.0))}); fac = m('MULTIPLY', fac, n('ShaderNodeLightPath').outputs['Is Camera Ray']); g.links.new(n('ShaderNodeMixShader', {0: fac, 1: gi.outputs[0], 2: em}).outputs[0], go.inputs[0])

CLOTH = ['a2512f', 'd8c9a6', '34506a', 'b8863a', 'c9b184', '7d3a34', 'e2d7bd', '4d6f6a', '8c5a3a', 'b79a5c', '5a4a63', 'cdbf9c']
ROBES = ['e6dabd', '8f3f2c', '2f4a62', 'c08a3c', 'efe6d2', '5d3a50', 'b8592f', '35504a', 'd9b36a', '6b2f28', 'f0e8d8', '46618a']

def make(W):
    M = {}; W.times = []
    W.extra_v = []
    def val(key, v0):      # values that live outside the haze group, kept in step by world6's tick
        def get(h): v = h.n('ShaderNodeValue'); v.outputs[0].default_value = v0; W.extra_v.append((key, v)); return v.outputs[0]
        return get
    def time(h): v = h.n('ShaderNodeValue'); W.times.append(v); return v.outputs[0]
    def mat(name, pc=None):
        def deco(f): M[name] = W.mat(name, lambda n: f(H(n))); M[name]['pc'] = [float(q) for q in srgb(pc or '888888')[:3]]; return f
        return deco
    def simple(name, cols, rough=.85, spec=.2, orn=True, pc=None):
        @mat(name, pc or cols[0])
        def _(h): return h.pbr(h.pal(h.m('FRACT', h.m('ADD', h.rnd(), h.m('MULTIPLY', h.orn(), 3.7))) if orn else h.rnd(), cols), rough, spec=spec)
    def vm(h, op, a, b): return h.n('ShaderNodeVectorMath', {0: a, 1: b}, operation=op).outputs[0]
    def nz(h): return h.xyz(h.n('ShaderNodeNewGeometry').outputs['Normal'])[2]
    def hue(h): return h.att('tint', kind='INSTANCER')
    MOSS = [(.25, '2c3819'), (.5, '4b5a26'), (.72, '6f7836'), (.9, '95904c')]
    # ---- wood that grows
    @mat('bark', '6b5a48')
    def _(h):
        o = h.att('bc', 'Vector'); sz = h.m('MULTIPLY', h.att('met'), h.size()); q = h.n('ShaderNodeTexNoise', {'Vector': o, 'Scale': .22, 'Detail': 3.0}).outputs[1]; wv = vm(h, 'ADD', h.map(o, (.62, .62, .085)), h.n('ShaderNodeVectorMath', {0: q, 3: .9}, operation='SCALE').outputs[0])
        pl = h.vor(wv, 1.0, 'DISTANCE_TO_EDGE'); fine = h.noise(h.map(o, (1, 1, .22)), 1.9, 6, .68); big = h.noise(o, .045, 4, .6); lum = h.m('ADD', h.mr(pl, 0.0, .22, 0, .55), h.m('MULTIPLY', fine, .55)); c = h.ramp(lum, [(.18, '2a2019'), (.42, '5a4738'), (.66, '857059'), (.9, 'a8957a')]); c = h.mix(h.mr(big, .35, .7), c, h.mix(.45, c, '8a8f86'))
        li = h.m('MULTIPLY', h.mr(h.noise(o, .38, 5, .62), .56, .63), h.mr(h.noise(o, .06, 2), .42, .6)); c = h.mix(h.m('MULTIPLY', li, .75), c, h.mix(h.noise(o, 1.7, 3), '9aa48c', 'c6c8ad'))      # lichen
        up = nz(h); wet = h.mr(h.noise(h.map(o, (.5, .5, .03)), 1.0, 4), .50, .72); c = h.mix(h.m('MULTIPLY', wet, .5), c, '3a3026', 'MULTIPLY')
        mo = h.mr(h.m('ADD', h.m('MULTIPLY', up, .62), h.m('ADD', h.m('MULTIPLY', h.noise(o, .13, 5, .62), .75), h.m('MULTIPLY', fine, .26))), .58, .74); mc = h.ramp(h.m('ADD', h.m('MULTIPLY', h.noise(o, 1.1, 5, .7), .6), h.m('MULTIPLY', h.noise(o, .09, 3), .45)), MOSS); c = h.mix(mo, c, mc)
        bh = h.m('ADD', h.m('MULTIPLY', h.m('SUBTRACT', 1.0, mo), h.m('ADD', h.mr(pl, 0, .20, -.42, 0), h.m('MULTIPLY', fine, .30))), h.m('MULTIPLY', mo, h.m('MULTIPLY', h.noise(o, 4.5, 4, .7), .22))); return h.pbr(c, h.n('ShaderNodeMix', {0: mo, 2: .82, 3: .96}, data_type='FLOAT').outputs[0], h.bump(bh, 1.0, .9, size=sz), spec=.22)
    @mat('twig', '5e4c3a')
    def _(h): return h.pbr(h.mix(h.rnd(), '57452f', '84704f'), .85)
    # ---- leaves. The instance's tint is the tree's own hue: 0 blue-green, .5 green, 1 yellow
    def leaf(name, lo, mid, hi, thru, amt=.42, rough=.46, shade=False):
        @mat(name, mid)
        def _(h):
            t = h.m('ADD', hue(h), h.m('MULTIPLY', h.m('SUBTRACT', h.rnd(), .5), .42), clamp=True); c = h.ramp(t, [(0, lo), (.5, mid), (1, hi)]); c = h.mix(h.mr(h.orn(), 0, 1, 0, .40), c, '8c8a62', 'MULTIPLY'); tr = h.mix(.55, c, h.ramp(t, [(0, thru[0]), (1, thru[1])])); bad = h.m('GREATER_THAN', h.m('FRACT', h.m('ADD', h.m('MULTIPLY', h.rnd(), 17.3), h.orn())), .965); c = h.mix(h.m('MULTIPLY', bad, .8), c, '9a6b34')
            if shade: dk = h.m('MULTIPLY', h.mr(h.m('ADD', h.xyz(h.obj())[2], h.m('MULTIPLY', h.noise(h.obj(), .22, 2), 4.0)), 0.0, 7.5, .16, 1.0), 1.0); c, tr = (h.mix(dk, '0c130c', q) for q in (c, tr))      # dark under and between the boughs
            return h.n('ShaderNodeMixShader', {0: amt, 1: h.pbr(c, rough, spec=.32), 2: h.n('ShaderNodeBsdfTranslucent', {'Color': tr}).outputs[0]}).outputs[0]
    leaf('leaf', '3d6a50', '648a3e', 'aaa844', ('62a85a', 'd8d04a'), .46); leaf('leafs', '436a3c', '688a40', 'a0a64a', ('7aac50', 'c8c650'), .46); leaf('bough', '3d6a50', '648a3e', 'aaa844', ('62a85a', 'd8d04a'), .40, .5, True); leaf('fern', '35582f', '58793a', '8f9a44', ('6a9a44', 'bcc04c'), .40, .6); leaf('grass', '4c6230', '74823c', 'a39c50', ('86a04a', 'c4bc58'), .35, .7); leaf('moss', '4c5c26', '72792f', '9a9444', ('7c8c38', 'b0a848'), .25, .9); leaf('rices', '5f7d34', '86a041', 'b4ae50', ('90b04a', 'd0c45a'), .4, .6)
    @mat('bloom', 'd99a8c')
    def _(h): c = h.pal(h.m('FRACT', h.m('ADD', h.rnd(), h.m('MULTIPLY', h.orn(), 5.1))), ['e8dccf', 'c8607a', 'e4b25a', 'd98a6a', 'b884ab', 'efe3c2']); return h.thin(c, .4, .7)
    @mat('lawn', '6d7a38')
    def _(h): o = h.obj(); return h.pbr(h.ramp(h.noise(o, .4, 7, .75), [(.3, '4b5a28'), (.5, '6d7a38'), (.7, '9a9450')]), .95, h.bump(h.noise(o, 6.0, 4, .7), .10), spec=.1)
    @mat('conk', 'b98a58')
    def _(h): c = h.ramp(h.rnd(), [(0, '38291d'), (.25, '63462c'), (.5, '86683f'), (.8, 'ac905e'), (1, 'cdbb8e')]); return h.pbr(h.mix(h.orn(), c, h.mix(.4, c, '8a6a3a')), .55, spec=.35)
    # ---- wood that is worked
    @mat('timber', '5b4330')
    def _(h): o = h.obj(); c = h.mix(h.rnd(), '4a3524', '806046'); c = h.mix(h.mr(h.noise(h.map(o, (6, 6, .8)), 1.6, 4, .7), .35, .7, 0, .65), c, '35271c', 'MULTIPLY'); return h.pbr(c, .75, spec=.28)
    @mat('plank', 'a67c50')
    def _(h): o = h.obj(); c = h.ramp(h.rnd(), [(0, '7a5638'), (.35, 'a67a4e'), (.7, 'c29a68'), (1, '98826a')]); c = h.mix(h.mr(h.noise(h.map(o, (1.2, 9, 9)), 1.0, 4, .7), .35, .72, 0, .55), c, '6a4e36', 'MULTIPLY'); c = h.mix(h.mr(h.noise(o, .5, 5, .65), .48, .75, 0, .45), c, '8a7c68', 'MULTIPLY'); return h.pbr(c, .78, spec=.25)
    @mat('paint', '6f7d6a')
    def _(h): o = h.obj(); c = h.pal(h.m('FRACT', h.m('ADD', h.rnd(), h.orn())), ['4f6f6c', '9a4f32', '5f7050', 'b98a44', '3f5870', '7f4a38']); return h.pbr(h.mix(h.mr(h.noise(o, 3.0, 5, .7), .46, .68, 0, .75), c, '9a7c58'), .7, spec=.25)
    @mat('bamboo', 'b99b58')
    def _(h): return h.pbr(h.mix(h.mr(h.noise(h.obj(), 1.3, 4), .3, .7), h.mix(h.rnd(), '9f8345', 'cdb06c'), '8a8a4c'), .45, spec=.45)
    @mat('rope', 'b7a27a')
    def _(h): return h.pbr(h.mix(h.rnd(), '9a855e', 'cbb78e'), .95, spec=.1)
    def thatch_(h, along):
        o = h.obj(); p = h.xyz(o); a = h.m('MULTIPLY', p[1], 2.6) if along else h.m('MULTIPLY', h.m('ARCTAN2', p[1], p[0]), 9.0); st = h.noise(h.comb(a, h.m('MULTIPLY', p[2], .6), h.m('MULTIPLY', h.orn(), 40)), 2.4, 5, .72); age = h.m('FRACT', h.m('MULTIPLY', h.orn(), 7.7)); c = h.ramp(h.m('ADD', h.m('MULTIPLY', h.rnd(), .55), h.m('MULTIPLY', st, .5)), [(.20, '4a3820'), (.40, '93723e'), (.60, 'c6a462'), (.82, 'ead29a')]); c = h.mix(h.m('MULTIPLY', h.mr(age, .45, .9), .72), c, h.mix(st, '544a3c', 'a89c84')); c = h.mix(h.m('MULTIPLY', h.m('LESS_THAN', age, .22), .5), c, 'b5763a', 'MULTIPLY')
        mo = h.m('MULTIPLY', h.mr(h.noise(o, .8, 5, .65), .57, .67), h.mr(age, .45, .8)); c = h.mix(h.m('MULTIPLY', mo, .8), c, '7a7d3a'); return h.pbr(c, .92, h.bump(st, .16, .95), spec=.12)
    mat('thatch', 'c8ab74')(lambda h: thatch_(h, False)); mat('thatch_h', 'c8ab74')(lambda h: thatch_(h, True))
    @mat('bark_r', '7a6148')
    def _(h): o = h.obj(); return h.pbr(h.mix(h.noise(o, 2.0, 5, .7), '5a4632', '9a8060'), .9, h.bump(h.noise(o, 3, 4), .05))
    @mat('shingle', '8b7358')
    def _(h): o = h.obj(); c = h.ramp(h.rnd(), [(0, '5d4838'), (.4, '86694c'), (.75, 'a68a68'), (1, '9a978c')]); c = h.mix(h.m('MULTIPLY', h.mr(h.m('FRACT', h.m('MULTIPLY', h.orn(), 5.3)), .5, .9), .55), c, '8f9390'); mo = h.mr(h.noise(o, .7, 5, .65), .58, .68); c = h.mix(h.m('MULTIPLY', mo, .65), c, '727a3c'); return h.pbr(c, .82, spec=.25)
    @mat('weave', 'bf9d66')
    def _(h):      # split-cane matting, over two and under two
        o = h.obj(); p = h.xyz(o); a = h.m('MULTIPLY', h.m('ADD', p[0], p[1]), 5.0); b = h.m('MULTIPLY', p[2], 5.0); ck = h.m('FLOORED_MODULO', h.m('ADD', h.m('FLOOR', a), h.m('FLOOR', b)), 2.0); e = h.m('MULTIPLY', h.mr(h.m('PINGPONG', a, .5), 0, .12), h.mr(h.m('PINGPONG', b, .5), 0, .12)); c = h.mix(h.rnd(), 'a17e48', 'd3b47c'); c = h.mix(h.m('MULTIPLY', ck, .30), c, '7c5d36'); c = h.mix(h.mr(e, 0, 1, .55, 0), c, '4e3a24'); c = h.mix(h.mr(h.noise(o, .6, 5, .65), .45, .75, 0, .45), c, '75644a', 'MULTIPLY'); return h.pbr(c, .8, h.bump(h.m('ADD', e, h.m('MULTIPLY', ck, .3)), .03), spec=.25)
    @mat('daub', 'd9c19a')
    def _(h): o = h.obj(); c = h.mix(h.rnd(), h.pal(h.orn(), ['e0cda6', 'cfa877', 'e8dcc0', 'c98f66', 'd9c090']), 'ddc8a0'); z = h.xyz(o)[2]; c = h.mix(h.mr(h.noise(o, 1.1, 6, .7), .42, .7, 0, .5), c, '9a7a56', 'MULTIPLY'); c = h.mix(h.mr(h.m('ADD', z, h.noise(o, 1.5, 2)), .3, 1.5, .5, 0), c, '77634a', 'MULTIPLY'); return h.pbr(c, .92, h.bump(h.noise(o, 3.5, 4), .03), spec=.12)
    @mat('pane', '2a2118')
    def _(h): r = h.rnd(); lit = h.m('GREATER_THAN', r, .85); o = h.obj(); p = h.pbr(h.mix(h.noise(o, 2, 2), '17120d', '3d3122'), .35, spec=.4); return h.n('ShaderNodeMixShader', {0: h.m('MULTIPLY', lit, .85), 1: p, 2: h.n('ShaderNodeEmission', {0: h.mix(h.noise(o, 1.5, 2), 'e8873a', 'ffc27a'), 1: 1.15}).outputs[0]}).outputs[0]
    @mat('lantern', 'ffcf8a')
    def _(h): o = h.obj(); c = h.mix(h.rnd(), 'ffb765', 'ffdca6'); return h.n('ShaderNodeMixShader', {0: .55, 1: h.thin(srgb('e8cfa0'), .5, .9), 2: h.n('ShaderNodeEmission', {0: c, 1: val('glow', 1.5)(h)}).outputs[0]}).outputs[0]
    @mat('cloth', 'b98a52')
    def _(h): o = h.obj(); c = h.pal(h.m('FRACT', h.m('ADD', h.rnd(), h.orn())), CLOTH); return h.thin(h.mix(h.mr(h.noise(o, 1.1, 4, .6), .35, .8, 0, .35), c, '8a745a', 'MULTIPLY'), .34, .9)
    simple('robe2', ROBES, .9, .15); simple('skin', ['7a4e34', '9a6b4a', 'b98560', '5c3b28', 'c99a74'], .6, .3); simple('straw', ['c9aa66', 'dcc28a', 'b7975a'], .9, .12); simple('goods', ['c8742c', 'a83a26', '7f8c3a', 'd2a83c', '6d3246', 'd8b88a'], .55, .35); simple('sack', ['b49c72', 'cdb88e', 'a08860'], .95, .1); simple('clay', ['a4603e', 'b87850', '8a4e36', 'c09068'], .75, .25); simple('beak', ['d8a23c', 'c8702c', 'e0b860'], .4, .4, False); simple('dark', ['211a15', '2c231b'], .75, .2)
    @mat('plume', '5a7f8c')
    def _(h):      # the mounts: each bird its own pair of colours
        r = h.rnd(); k = h.m('FRACT', h.m('MULTIPLY', h.orn(), 4.3)); body = h.pal(k, ['2f5f78', '8a3c2c', '3f6a4a', 'c9b48a']); tip = h.pal(k, ['e4d9be', '2e2a2c', 'd8b25a', '5a3a2a']); c = h.mix(h.mr(r, .35, .75), body, h.mix(.5, body, tip)); c = h.mix(h.m('GREATER_THAN', r, .9), c, tip); return h.thin(c, .22, .55)
    @mat('wing', 'd98a3c')
    def _(h): return h.thin(h.mix(h.mr(h.vor(h.obj(), 9.0, 'DISTANCE_TO_EDGE'), .02, .06, .8, 0), h.pal(h.rnd(), ['d98336', 'efe2c0', '3f6f96', 'e0b548']), '2a211a'), .45, .7)
    # ---- fields and water
    @mat('soil', '6b4d34')
    def _(h): o = h.obj(); c = h.mix(h.noise(o, .9, 6, .7), '4a3424', '8a6a4a'); c = h.mix(h.mr(h.noise(o, .35, 5, .7), .42, .62), c, h.mix(h.noise(o, 2.0, 3), '55642c', '8a8c40')); return h.pbr(c, .95, h.bump(h.noise(o, 2.5, 4, .7), .12), spec=.12)
    @mat('bund', '8a8a48')
    def _(h): o = h.obj(); return h.pbr(h.ramp(h.noise(o, .8, 6, .72), [(.3, '6a5a38'), (.46, '7f8040'), (.7, 'a8a258')]), .95, h.bump(h.noise(o, 5, 3), .05), spec=.1)
    def paddy(name, lo, hi, cover, pc):
        @mat(name, pc)
        def _(h):      # water with rows of rice standing in it; cover = how much the plants hide
            o = h.obj(); p = h.xyz(o); row = h.vor(h.map(o, (2.0, 2.0, .01), rot=(0, 0, .5)), 1.0, rand=.35); pl = h.mr(h.m('SUBTRACT', row, h.m('MULTIPLY', h.noise(o, 5.0, 3), .12)), cover, cover - .12); sh = h.noise(o, .25, 4, .6); gr = h.mix(h.noise(o, .7, 5, .7), lo, hi); gr = h.mix(h.m('MULTIPLY', h.rnd(), .35), gr, 'c0b45c'); wt = h.mix(sh, '3c4434', '66664a'); nb = h.bump(h.noise(h.map(o, (1, 1, 1)), 1.2, 2), .006)
            return h.n('ShaderNodeMixShader', {0: pl, 1: h.pbr(wt, .07, nb, spec=.6), 2: h.thin(gr, .25, .75)}).outputs[0]
    paddy('water', '7f9440', 'a5b058', .16, '7c8a78'); paddy('rice', '7a9638', 'a8b850', .46, '93a848'); paddy('rice2', '54742c', '7f983e', .56, '6a8636'); paddy('rice3', 'a08f3c', 'd0b862', .60, 'b8a450')
    @mat('field', 'c08a80')
    def _(h): o = h.obj(); v = h.n('ShaderNodeTexVoronoi', {'Vector': o, 'Scale': 1.6}); q = h.n('ShaderNodeSeparateColor', {0: v.outputs[1]}).outputs[0]; pick = h.m('FRACT', h.m('ADD', h.rnd(), h.m('MULTIPLY', q, .22))); fl = h.pal(pick, ['e6c255', 'd88a98', 'efe4cf', 'c9668a', 'e0a24c', 'b58ab8']); return h.thin(h.mix(h.mr(v.outputs[0], .30, .40), fl, h.mix(q, '55702f', '7d8c3e')), .3, .8)
    @mat('stream', '6f9a92')
    def _(h): o = h.obj(); t = time(h); q = h.noise(vm(h, 'ADD', h.map(o, (.5, 2, 1)), h.comb(h.m('MULTIPLY', t, -1.6), 0.0, 0.0)), 2.0, 4, .65); return h.pbr(h.mix(h.mr(q, .5, .68), '4f7f7a', 'e2ebe4'), .08, h.bump(q, .04), spec=.6)
    @mat('fungus', 'c9a878')
    def _(h): o = h.obj(); r = h.rnd(); c = h.ramp(r, [(0, 'c9b68c'), (.08, 'b0925e'), (.3, '9a7444'), (.65, '9a6c42'), (1, '6a4a32')]); rb = h.noise(h.map(o, (.25, .25, 2.6)), 1.0, 5, .6); c = h.mix(h.mr(rb, .4, .7, 0, .55), c, '7a5638', 'MULTIPLY'); c = h.mix(h.mr(h.noise(o, .5, 5), .56, .68, 0, .5), c, '77803c'); return h.pbr(c, .7, h.bump(rb, .25), spec=.3)
    @mat('fall', 'e8efe8')
    def _(h):
        o = h.obj(); t = time(h); x = h.xyz(o); s = h.comb(h.m('MULTIPLY', x[1], 1.6), h.m('MULTIPLY', x[0], .3), h.m('ADD', h.m('MULTIPLY', x[2], .16), h.m('MULTIPLY', t, 1.5))); q = h.noise(s, 1.0, 6, .68, .5); a = h.mr(h.m('SUBTRACT', q, h.m('MULTIPLY', h.rnd(), .16)), .30, .52); return a, h.thin(h.mix(h.mr(q, .34, .58), 'a3c2ba', 'f6f8f2'), .5, .35)
    def vapour(name, col, dens, speed, sc, pc):      # a card that faces the camera: x -1..1, z 0..1 up the plume
        @mat(name, pc)
        def _(h):
            o = h.obj(); x = h.xyz(o); m = h.m; t = m('ADD', time(h), m('MULTIPLY', h.orn(), 50)); w = m('ADD', .10, m('MULTIPLY', m('POWER', x[2], .8), .62)); bend = m('MULTIPLY', m('SUBTRACT', h.noise(h.comb(m('MULTIPLY', h.orn(), 9), 0.0, m('SUBTRACT', m('MULTIPLY', x[2], 1.5), m('MULTIPLY', t, speed))), 1.0, 1), .5), m('MULTIPLY', x[2], .9)); r = m('DIVIDE', m('ABSOLUTE', m('SUBTRACT', x[0], bend)), w)
            q = h.noise(h.comb(m('MULTIPLY', x[0], sc), m('MULTIPLY', h.orn(), 30), m('SUBTRACT', m('MULTIPLY', x[2], sc * 1.2), m('MULTIPLY', t, speed * sc))), 1.0, 5, .62, .7); body = h.mr(r, .25, 1.0, 1, 0); fade = m('MULTIPLY', h.mr(x[2], 0, .06), h.mr(x[2], .35, 1.0, 1, 0)); return m('MULTIPLY', m('MULTIPLY', h.mr(m('ADD', q, m('MULTIPLY', body, .35)), .48, .85), m('MULTIPLY', body, fade)), dens), h.thin(srgb(col), .5, 1.0)
    vapour('smoke', 'c8c2b4', .40, .22, 3.0, 'c8c2b4'); vapour('mist', 'dfe6d8', .20, .25, 1.5, 'dfe6d8')
    def glowcard(name, col, dens, strength):      # light in the mist, and banks of it: attribute uvr = (across -1..1, along 0..1, random)
        @mat(name, col)
        def _(h):
            u = h.xyz(h.att('uvr', 'Vector')); m = h.m; t = time(h); q = h.noise(h.comb(m('ADD', m('MULTIPLY', u[0], 2.2), m('MULTIPLY', u[2], 31.0)), m('MULTIPLY', t, .06), m('MULTIPLY', u[2], 7.0)), 1.6, 4, .6); e = h.mr(m('ABSOLUTE', u[0]), 1.0, .15); al = m('MULTIPLY', h.mr(u[1], 0.0, .22), h.mr(u[1], 1.0, .45)); near = h.mr(m('DIVIDE', m('DIVIDE', h.n('ShaderNodeCameraData').outputs['View Distance'], W.v_scale_m(h)), W.v_dm(h)), .55, 1.15)
            return m('MULTIPLY', m('MULTIPLY', m('MULTIPLY', h.mr(q, .22, .84, .30, 1.0), m('MULTIPLY', e, al)), near), dens), h.n('ShaderNodeEmission', {0: srgb(col), 1: strength}).outputs[0]
    W.v_scale_m, W.v_dm = val('scale', 1.0), val('d', 40.0)
    glowcard('shaft', 'ffe4b0', .26, 1.05)
    return M
