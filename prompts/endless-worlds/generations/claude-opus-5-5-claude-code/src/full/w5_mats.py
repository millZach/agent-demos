"""World 5 helper: materials. Glazed tile, brick, sand, mud plaster, tiled domes, gold. Everyday stuff (wood, skin, leaves) starts from world 1's set."""
from w1_mats import *
import w1_mats
from w5_plan import *
ROBE = ['e9dfc8', 'd9c7a2', '8e3f2c', '2f4a63', 'b7812f', '5a2d24', 'efe7d6', '3f6f6c', '6d4a33', 'c9a878', '7a2f2a', '23303f', 'dccba8']

def picture(name, A):
    """numpy (h, w, 4) -> packed byte image; alpha is the groove mask, not transparency."""
    h, w = A.shape[:2]; im = bpy.data.images.new(name, w, h, alpha=True, is_data=True); im.alpha_mode = 'CHANNEL_PACKED'; im.pixels.foreach_set(np.ascontiguousarray(A, 'f4').ravel()); im.update(); im.pack(); return im

def make5(W):
    M = w1_mats.make(W); sr = {k: tuple(int(v[i:i + 2], 16) / 255 for i in (0, 2, 4)) + (1,) for k, v in PAL.items()}; pics = {}
    for i in (0, 1): T = great(i); T.P = [p - [U_A[0], 0] for p in T.P]; pics[f'star{i}'] = picture(f'W5_star{i}', raster(T, 512, 0, SA, 0, SA, .0009, sr))
    a = .1; cw = lambda d, n, ar: 'bone' if d < .12 else 'lapis' if ar > .06 and d < .5 else 'turq' if n > 4 else 'ochre'; T = twelve(a, math.radians(75), .0022, .0004, cw, 0.0, a * math.sqrt(3), 0, a); pics['twelve'] = picture('W5_twelve', raster(T, 512, 0, a * math.sqrt(3), 0, a, .0005, sr))
    def mat(name):
        def deco(f): M[name] = W.mat(name + '5', lambda n: f(H(n))); return f
        return deco
    def vadd(h, a, b): return h.n('ShaderNodeVectorMath', {0: a, 1: b}, operation='ADD').outputs[0]
    def shift(h, k=37.0): o = h.orn(); return vadd(h, h.obj(), h.comb(h.m('MULTIPLY', o, k), h.m('MULTIPLY', o, k * 1.7), h.m('MULTIPLY', o, k * .6)))      # every copy gets its own stains and chips
    def uv(h): return h.att('suv', 'Vector')      # not 'uv': Cycles answers (0, 0) for an attribute of that name
    # ---- the plaza. Lengths are shares of the ring group's inner radius
    @mat('zel')
    def _(h):
        o = shift(h); r = h.rnd(); e = h.att('e'); c = h.att('col', 'Color'); tone = h.m('FRACT', h.m('ADD', h.m('MULTIPLY', r, 7.3), h.m('MULTIPLY', h.orn(), 5.1)))
        c = h.n('ShaderNodeHueSaturation', {'Hue': h.mr(r, 0, 1, .488, .512, False), 'Saturation': h.mr(tone, 0, 1, .78, 1.08, False), 'Value': h.mr(tone, 0, 1, .56, 1.14, False), 'Color': c}).outputs[0]
        flow = h.noise(o, 95, 3, .6, .6); pool = h.m('ADD', h.mr(e, 0, .55), h.m('MULTIPLY', h.m('SUBTRACT', flow, .5), .9)); c = h.mix(h.mr(pool, .15, .75, .55, 0), c, h.mix(.55, c, '3a2f26', 'MULTIPLY'))      # glaze runs thick and dark into the edges, thin and pale in the middle
        c = h.mix(h.mr(flow, .60, .74, 0, .34), c, h.mix(.5, c, 'efe6d2')); crk = h.vor(o, 190, 'DISTANCE_TO_EDGE'); c = h.mix(h.m('MULTIPLY', h.mr(crk, 0, .035, .42, 0), h.mr(h.noise(o, 22, 2), .48, .62)), c, '5b4834')
        chip = h.m('MULTIPLY', h.mr(h.m('SUBTRACT', h.noise(o, 130, 4, .7), h.m('MULTIPLY', e, .9)), .585, .625), h.m('GREATER_THAN', h.m('FRACT', h.m('ADD', h.m('MULTIPLY', r, 3.7), h.orn())), .42)); c = h.mix(chip, c, h.mix(h.noise(o, 300, 2), 'a8764f', 'cfa680'))      # fired clay shows where the glaze has gone
        dust = h.mr(h.noise(o, 5.5, 6, .68), .46, .80, .0, .26); dust = h.m('ADD', dust, h.mr(e, 0, .30, .16, 0)); c = h.mix(dust, c, 'b8935f')
        ro = h.m('ADD', h.mr(h.noise(o, 34, 4, .6), .3, .75, .07, .24), h.m('MULTIPLY', dust, .55)); ro = h.m('MAXIMUM', ro, h.m('MULTIPLY', chip, .85)); bh = h.m('SUBTRACT', h.m('MULTIPLY', h.noise(o, 60, 2, .5), .0011), h.m('MULTIPLY', chip, .0006)); return h.pbr(c, ro, h.bump(bh, 1.0, .75), spec=.55)
    @mat('lime')
    def _(h): o = h.obj(); return h.pbr(h.mix(h.noise(o, 60, 6, .7), '6e5a45', '937c62'), .9, h.bump(h.noise(o, 260, 5, .7), .0006), spec=.25)      # damp setting bed
    @mat('grout')
    def _(h): o = shift(h); return h.pbr(h.mix(h.noise(o, 40, 5, .7), '8f7656', 'c0a37c'), .95, h.bump(h.noise(o, 260, 3), .0012), spec=.15)
    @mat('paver')
    def _(h):      # pale baked brick, trodden and dusty
        o = shift(h); r = h.rnd(); c = h.mix(h.mr(r, 0, 1, 0, .5, False), h.att('col', 'Color'), h.mix(r, '96703f', 'cfae7a')); c = h.mix(h.mr(h.noise(o, 4.5, 6, .7), .4, .72, 0, .45), c, 'c6a268'); c = h.mix(h.mr(h.noise(o, 14, 6, .72), .52, .78, 0, .5), c, '8d6c4b', 'MULTIPLY'); c = h.mix(h.mr(h.att('e'), 0, .2, .35, 0), c, '8a6a4a', 'MULTIPLY')
        return h.pbr(c, .86, h.bump(h.noise(o, 120, 5, .7), .0016), spec=.22)
    @mat('marble')
    def _(h): o = shift(h); v = h.noise(o, 18, 6, .7, 1.2); c = h.ramp(v, [(.3, 'b9a98c'), (.5, 'd9ccb0'), (.7, 'e8deca')]); c = h.mix(h.mr(h.noise(o, 5, 5, .7), .45, .75, 0, .5), c, 'b08f66', 'MULTIPLY'); return h.pbr(c, h.mr(v, .3, .7, .3, .6), h.bump(v, .0012), spec=.4)
    @mat('rill')
    def _(h):      # running water over turquoise tiles
        o = h.obj(); p = h.xyz(o); t = h.n('ShaderNodeValue'); W.times.append(t); th = h.m('ARCTAN2', p[1], p[0]); q = h.comb(h.m('ADD', h.m('MULTIPLY', th, 18.0), h.m('MULTIPLY', t.outputs[0], 1.1)), h.m('MULTIPLY', h.m('SQRT', h.m('ADD', h.m('MULTIPLY', p[0], p[0]), h.m('MULTIPLY', p[1], p[1]))), 60.0), h.m('MULTIPLY', t.outputs[0], .5)); w = h.noise(q, 1.0, 3, .55, .5)
        c = h.mix(h.mr(w, .3, .7), '1d5a5c', '4f9c96'); return h.pbr(c, .05, h.bump(w, .010), spec=.6)
    # ---- gold and brass of the mount, engraved; lengths in mount units (1 = the mount's inner radius)
    def metal(lo, hi, rough, grave=None, tarnish=.35):
        def f(h):
            o = h.obj(); p = h.xyz(o); c = h.mix(h.noise(o, 5, 6, .68), lo, hi); ht = h.m('MULTIPLY', h.noise(o, 90, 3), .0009); ao = h.ao(.05, 4)
            if grave:      # crossing spirals with a ring in every lozenge
                r = h.m('SQRT', h.m('ADD', h.m('MULTIPLY', p[0], p[0]), h.m('MULTIPLY', p[1], p[1]))); th = h.m('ARCTAN2', p[1], p[0]); u, v = h.m('MULTIPLY', th, grave / TAU), h.m('MULTIPLY', h.m('LOGARITHM', r, math.e), grave / TAU); d = [h.m('PINGPONG', h.m(op, u, v), .5) for op in ('ADD', 'SUBTRACT')]
                x = h.m('SQRT', h.m('ADD', h.m('POWER', h.m('SUBTRACT', .5, d[0]), 2.0), h.m('POWER', h.m('SUBTRACT', .5, d[1]), 2.0))); line = h.m('MINIMUM', h.mr(h.m('MINIMUM', *d), .03, .07), h.mr(h.m('ABSOLUTE', h.m('SUBTRACT', x, .24)), .02, .05)); c = h.mix(h.m('MULTIPLY', h.m('SUBTRACT', 1.0, line), .72), c, '2c1d0c'); ht = h.m('ADD', ht, h.m('MULTIPLY', line, .004))
            c = h.mix(h.mr(ao, .2, .95, .62, 0), c, '2f1e0c'); t = h.m('MULTIPLY', h.mr(h.noise(o, 11, 7, .72), .50, .70), tarnish); ro = h.mr(h.noise(o, 22, 5, .7), .3, .75, rough * .7, rough * 1.7); nb = h.bump(ht, 1.0); scr = h.mr(h.noise(h.map(o, (6, 160, 60), rot=(0, 0, .6)), 1.0, 2), .62, .70, 0, .12)
            return h.n('ShaderNodeMixShader', {0: t, 1: h.pbr(c, h.m('ADD', ro, scr), nb, metal=1.0), 2: h.pbr(h.mix(h.noise(o, 30, 3), '5b4526', '7a6a42'), .8, nb)}).outputs[0]
        return f
    for nm, a_ in dict(mgold=('c98f38', 'f0c670', .24, None, .08), mbrass=('a87a34', 'd9aa58', .30, None, .22), mgrave=('b98538', 'e6b862', .27, 96, .16), mgrave2=('a5752f', 'd3a14e', .30, 48, .25)).items(): mat(nm)(metal(*a_))
    def enam(lo, hi):
        def f(h): o = h.obj(); c = h.mix(h.noise(o, 14, 5, .65), lo, hi); c = h.mix(h.mr(h.ao(.04, 4), .3, .95, .6, 0), c, '1a1512'); return h.pbr(c, h.mr(h.noise(o, 30, 4), .3, .7, .06, .2), h.bump(h.noise(o, 26, 2), .004), spec=.55, Coat_Weight=.5, Coat_Roughness=.04)
        return f
    for nm, a_ in dict(elapis=('13264a', '24487f'), eturq=('2d7577', '5aa7a0'), ebone=('d8c9a8', 'eee3cc'), egarnet=('4a0f10', '8f2420')).items(): mat(nm)(enam(*a_))
    # ---- buildings, lengths in metres
    def weather(h, c, o, amt=1.0): z = h.xyz(h.obj())[2]; c = grime(h, z, o, c, amt); return h.mix(h.mr(h.noise(o, .12, 5, .65), .42, .72, 0, .4 * amt), c, 'cfae80')
    @mat('mud')
    def _(h):      # straw and mud plaster, patched every few years
        o = shift(h); q = h.m('FRACT', h.m('MULTIPLY', h.orn(), 11.3)); ti = h.att('tint', kind='INSTANCER'); q = h.n('ShaderNodeMix', {0: h.m('GREATER_THAN', ti, .99), 2: h.m('ADD', ti, h.m('MULTIPLY', h.m('SUBTRACT', q, .5), .16)), 3: h.m('MULTIPLY', q, .80)}, data_type='FLOAT').outputs[0]; c = h.ramp(q, [(0, '8f6238'), (.18, 'a87646'), (.36, 'b98a55'), (.54, 'c79d66'), (.72, 'd2ad78'), (.86, 'e0d0ae'), (1, 'e9ddc4')]); c = h.mix(h.mr(h.noise(o, .6, 5, .65), .5, .62, 0, .35), c, 'dcbf95'); c = h.mix(h.mr(h.noise(o, 26, 3, .7), .55, .7, 0, .25), c, 'e5cf9f')
        return h.pbr(weather(h, c, o, .8), .95, h.bump(h.m('ADD', h.m('MULTIPLY', h.noise(o, .9, 4, .6), .10), h.m('MULTIPLY', h.noise(o, 9, 4, .7), .02)), 1.0), spec=.12)
    @mat('baked')
    def _(h):      # coursed buff brick
        o = shift(h); mf, bc = blocks(h, h.obj(), .5, .16, .018); c = h.mix(bc, '98703f', 'c49a62'); c = h.mix(h.m('MULTIPLY', mf, .5), c, '8d7052'); return h.pbr(weather(h, c, o, .9), .9, h.bump(h.m('SUBTRACT', h.m('MULTIPLY', h.noise(o, 4, 4), .02), h.m('MULTIPLY', mf, .02)), 1.0), spec=.18)
    @mat('roofmud')
    def _(h): o = shift(h); ti = h.att('tint', kind='INSTANCER'); g = h.m('GREATER_THAN', ti, .99); q = h.m('ADD', ti, h.m('MULTIPLY', h.m('SUBTRACT', h.orn(), .5), .14)); c = h.mix(h.noise(o, .35, 6, .7), 'a98450', 'cfae78'); d = h.ramp(q, [(0, '7a4f2c'), (.18, '95683c'), (.36, 'ab7f4c'), (.54, 'bf965e'), (.72, 'd0ad78'), (.88, 'e2d4b6')]); d = h.mix(h.mr(h.noise(o, .35, 6, .7), .3, .7, .22, 0), d, '6a4c2e', 'MULTIPLY'); c = h.mix(g, d, c); c = h.mix(h.mr(h.noise(o, 1.4, 5, .7), .55, .75, 0, .4), c, '8c6c4c', 'MULTIPLY'); return h.pbr(c, .95, h.bump(h.noise(o, 1.6, 5, .65), .07), spec=.12)
    def faience(pic, su, sv, dustiness=.30):
        def f(h):
            u = h.xyz(h.map(uv(h), (1 / su, 1 / sv, 1))); t = h.n('ShaderNodeTexImage', {'Vector': h.comb(u[1], u[0])}, image=pics[pic], interpolation='Smart').outputs; c = h.n('ShaderNodeGamma', {0: t[0], 1: 2.2}).outputs[0]; o = shift(h); c = h.mix(h.mr(h.noise(o, .5, 5, .65), .35, .75, 0, .5), c, h.mix(.6, c, '8a7860', 'MULTIPLY')); d = h.mr(h.noise(o, .22, 6, .7), .42, .74, .06, dustiness + .2); c = h.mix(d, c, 'c8a67c'); lost = h.mr(h.noise(o, .8, 5, .72), .67, .69); c = h.mix(lost, c, 'b58d66')
            return h.pbr(c, h.m('ADD', h.m('MULTIPLY', d, .5), h.m('ADD', .16, h.m('MULTIPLY', lost, .6))), h.bump(t[1], .02), spec=.5)
        return f
    for nm, a_ in dict(fstar=('star0', 3.4, 3.4), fstar2=('star1', 3.4, 3.4), ftw=('twelve', 1.6, 1.6 * math.sqrt(3)), ffine=('star0', 1.7, 1.7)).items(): mat(nm)(faience(*a_))
    def dome(base, base2, line, heart, n_, ribs=False):
        def f(h):      # lozenges that shrink towards the crown, drawn in an angle-true map of the dome
            q = h.xyz(uv(h)); o = shift(h); d = [h.m('PINGPONG', h.m('MULTIPLY', h.m(op, q[0], q[1]), float(n_)), .5) for op in ('ADD', 'SUBTRACT')]; m_ = h.m('MINIMUM', *d); x = h.m('SQRT', h.m('ADD', h.m('POWER', h.m('SUBTRACT', .5, d[0]), 2.0), h.m('POWER', h.m('SUBTRACT', .5, d[1]), 2.0))); c = h.mix(h.noise(o, .7, 5, .65), base, base2)
            if not ribs: c = h.mix(h.mr(x, .23, .26, 1, 0), c, h.mix(h.mr(x, .10, .12, 1, 0), line, heart)); c = h.mix(h.m('MULTIPLY', h.mr(x, .345, .36, 1, 0), h.mr(x, .30, .315)), c, line); c = h.mix(h.mr(m_, .05, .07, 1, 0), c, line)
            else: c = h.mix(h.mr(m_, .03, .05, .8, 0), c, line)
            sq = h.n('ShaderNodeTexBrick', {'Vector': h.map(uv(h), (n_ * 14, n_ * 14, 1)), 'Color1': (0, 0, 0, 1), 'Color2': (1, 1, 1, 1), 'Mortar': (.5, .5, .5, 1), 'Scale': 1.0, 'Mortar Size': .03, 'Bias': 0.0, 'Brick Width': 1.0, 'Row Height': 1.0}, offset=0.0).outputs[0]; c = h.mix(h.m('MULTIPLY', sq, .28), c, h.mix(.5, c, '2c3a3c', 'MULTIPLY')); st = h.mr(h.noise(h.map(o, (.8, .8, .10)), 1.0, 5, .65), .5, .76); c = h.mix(h.m('MULTIPLY', st, .45), c, '9b835f'); lost = h.mr(h.noise(o, .55, 6, .74), .655, .675); c = h.mix(lost, c, 'b48f67')
            return h.pbr(c, h.m('ADD', h.mr(h.noise(o, 1.1, 4), .3, .7, .13, .32), h.m('MULTIPLY', lost, .5)), h.bump(h.noise(o, 2.2, 3), .03), spec=.55)
        return f
    for nm, a_ in dict(dturq=('2f8285', '58a39f', 'e4d9bf', '1f3a66', 12), dlapis=('1f3c68', '2f5688', 'e0d4b8', '3f9391', 12), dcream=('d8c49a', 'e6d8b6', '2d2a28', '2f7f80', 10), drib=('2c7d82', '5caba6', '1d3f63', '1d3f63', 16, True), dbrick=('b98e63', 'cfa77c', 'a67c55', '3f8c8b', 8)).items(): mat(nm)(dome(*a_))
    @mat('inscr')
    def _(h):      # a woven angular border, white on lapis; it spells nothing
        q = h.xyz(uv(h)); x, z = h.m('MULTIPLY', q[0], 2.8), h.m('MULTIPLY', q[1], 2.0); cell = h.n('ShaderNodeTexWhiteNoise', {'Vector': h.comb(h.m('FLOOR', x), h.m('FLOOR', z))}, noise_dimensions='2D').outputs[0]; flip = h.m('GREATER_THAN', cell, .5); a1, a2 = [h.m('LESS_THAN', h.m('PINGPONG', k, .5), .17) for k in (x, z)]
        ink = h.m('ADD', h.m('MULTIPLY', flip, a1), h.m('MULTIPLY', h.m('SUBTRACT', 1.0, flip), a2)); c = h.mix(ink, '1f3a66', 'e6dcc4'); c = h.mix(h.mr(h.noise(shift(h), .4, 5, .7), .45, .75, 0, .4), c, 'b79a70'); return h.pbr(c, .25, spec=.5)
    @mat('muq')
    def _(h): o = shift(h); c = h.pal(h.rnd(), ['e2d6bb', '2b4d7d', 'e2d6bb', '3c8587', 'cfbf9c', '1f3862', 'bb8538']); c = h.mix(h.mr(h.ao(1.2, 4), .2, .9, .6, 0), c, '4a3a2a'); return h.pbr(h.mix(h.mr(h.noise(o, .8, 5), .4, .75, 0, .4), c, 'b99a70'), .35, spec=.45)
    def plain(col): return lambda h: h.pbr(h.mix(h.mr(h.noise(shift(h), .9, 5), .4, .75, 0, .45), col, 'b99a70'), .28, spec=.5)
    for nm, c_ in (('tq', 'turq'), ('lp', 'lapis2'), ('bn', 'bone')): mat(nm)(plain(PAL[c_]))
    @mat('sstone')
    def _(h):      # weathered sandstone: beds of different hardness, sand caught on every ledge
        o = shift(h, 9.0); z = h.xyz(o)[2]; bed = h.noise(h.comb(h.m('MULTIPLY', h.noise(o, 1.4, 3), .10), 0.0, z), 16.0, 3, .6); c = h.ramp(bed, [(.28, '8d6035'), (.42, 'ae8049'), (.55, 'c49a5e'), (.70, 'a87844'), (.85, 'd0ac74')]); c = h.mix(h.mr(h.noise(o, 22, 6, .7), .4, .72, 0, .5), c, '8f6443', 'MULTIPLY'); c = h.mix(h.mr(h.rnd(), 0, 1, 0, .35), c, 'e0bd8b')
        up = h.xyz(h.n('ShaderNodeNewGeometry').outputs['Normal'])[2]; c = h.mix(h.m('MULTIPLY', h.mr(up, .55, .95), h.mr(h.noise(o, 9, 4), .35, .6, .25, .85)), c, 'd9b482'); c = h.mix(h.mr(h.ao(.05, 4), .2, .9, .55, 0), c, '6f4c33', 'MULTIPLY')
        return h.pbr(c, .93, h.bump(h.m('ADD', h.m('MULTIPLY', h.noise(o, 60, 6, .72), .0045), h.m('MULTIPLY', bed, .003)), 1.0), spec=.15)
    @mat('gleaf')
    def _(h): o = shift(h); return h.pbr(h.mix(h.noise(o, 14, 5, .7), 'c98f2a', 'f2c552'), h.mr(h.noise(o, 30, 4), .3, .7, .30, .5), h.bump(h.noise(o, 40, 4), .004), metal=.45, spec=.6)
    # ---- sand and streets in world units; 'kind' 0 = dune, 1 = trodden street; 'rad' = distance from the centre, so grain grows with distance like everything here
    @mat('sand')
    def _(h):
        p = h.obj(); k = h.att('kind'); rr = h.att('rad'); crest = h.att('crest'); v = h.n('ShaderNodeVectorMath', {0: p, 3: h.m('DIVIDE', 1.0, rr)}, operation='SCALE').outputs[0]; q_ = h.xyz(v); v = h.comb(q_[0], q_[1], h.m('LOGARITHM', rr, math.e))      # direction and log distance: grain grows with distance and never streaks
        c = h.ramp(h.m('ADD', h.noise(p, .22, 5, .6), h.m('MULTIPLY', crest, .16)), [(.28, 'b08450'), (.45, 'c99d62'), (.62, 'd8b275'), (.8, 'e6c994')]); c = h.mix(h.mr(h.noise(h.map(p, (.5, .12, .5)), 1.0, 6, .65), .52, .78, 0, .3), c, 'b07a4c', 'MULTIPLY')
        st = h.mix(h.noise(v, 24, 6, .7), 'a07c4e', 'c6a472'); st = h.mix(h.mr(h.noise(v, 60, 6, .75), .5, .75, 0, .5), st, '8a6a48', 'MULTIPLY'); c = h.mix(k, c, st); wob = vadd(h, p, h.n('ShaderNodeVectorMath', {0: h.n('ShaderNodeTexNoise', {'Vector': p, 'Scale': .45, 'Detail': 3.0}).outputs[1], 3: .9}, operation='SCALE').outputs[0]); part = h.mr(h.noise(p, .30, 4), .44, .62)
        rip = h.n('ShaderNodeTexWave', {'Vector': wob, 'Scale': 1.6, 'Distortion': 3.2, 'Detail': 2.0, 'Detail Scale': 1.3}, wave_type='BANDS', bands_direction='X').outputs[1]; bh = h.m('ADD', h.m('MULTIPLY', h.m('MULTIPLY', h.m('MULTIPLY', rip, part), h.m('SUBTRACT', 1.0, k)), .0006), h.m('MULTIPLY', h.noise(v, 90, 5, .7), .0011)); return h.pbr(c, .93, h.bump(bh, 1.0, .8, size=h.m('MULTIPLY', h.size(), rr)), spec=.18)
    @mat('strata')
    def _(h):      # the sand against the glass: coloured layers, as in a bottle of sand
        p = h.obj(); z = h.m('ADD', h.xyz(p)[2], h.m('MULTIPLY', h.noise(p, .16, 4), 5.0)); c = h.ramp(h.noise(h.comb(0.0, 0.0, z), .55, 4, .7), [(.25, '7f4a30'), (.38, 'c08a52'), (.48, 'e2c795'), (.56, 'a9603c'), (.66, 'd3a262'), (.78, '8c5a3a')]); return h.pbr(c, .95, h.bump(h.noise(p, 5, 5), .05), spec=.1)
    # ---- people and cloth in this town's colours
    @mat('robe')
    def _(h): return h.pbr(h.pal(h.m('FRACT', h.m('ADD', h.rnd(), h.m('MULTIPLY', h.orn(), 3.7))), ROBE), .9, spec=.15)
    @mat('coat')
    def _(h): return h.pbr(h.pal(h.m('FRACT', h.m('ADD', h.rnd(), h.m('MULTIPLY', h.orn(), 3.7))), ['8e3426', '2a4a6b', 'b87a24', '2f6b68', '74261f', '1f3a5c', 'c08a35', '5a2d4a']), .9, spec=.15)      # strong dyes: dancers and craftsmen have to read against pale ground
    @mat('white')
    def _(h): return h.thin(h.mix(h.mr(h.noise(h.obj(), 1.2, 4), .4, .8, 0, .3), 'cdc0a4', 'a39074'), .12, .9)
    @mat('cloth')
    def _(h): return h.thin(h.mix(h.mr(h.noise(h.obj(), 1.1, 4, .6), .35, .8, 0, .4), h.pal(h.m('FRACT', h.m('ADD', h.rnd(), h.orn())), ['9a4631', 'e4d8bd', 'b7812f', '2f4f6b', 'd9c7a2', '7a2f2a', 'cdb48a', '3f7472', 'e9dfc8', 'a9692b']), '8a745a', 'MULTIPLY'), .34, .9)
    @mat('carpet')
    def _(h):      # uv runs from -1 to 1 over the carpet: borders, a medallion, a field of small flowers
        p = h.xyz(uv(h)); q = h.m('FRACT', h.m('ADD', h.m('MULTIPLY', h.orn(), 9.7), h.m('MULTIPLY', h.rnd(), 3.1))); ax, ay = h.m('ABSOLUTE', p[0]), h.m('ABSOLUTE', p[1]); fld = h.pal(q, ['7d2620', '1f3350', '8f3a26', '6a1f22', '24484c', 'a4522c']); brd = h.pal(h.m('FRACT', h.m('MULTIPLY', q, 5.3)), ['1f2c44', 'c9b48a', '5a1c1c', '2c4a4c', 'b98d4a']); edge = h.m('MAXIMUM', ax, h.m('SUBTRACT', 1.0, h.m('MULTIPLY', h.m('SUBTRACT', 1.0, ay), 1.55))); near = lambda x, at, w: h.m('LESS_THAN', h.m('ABSOLUTE', h.m('SUBTRACT', x, at)), w)
        saw = lambda x, k: h.m('PINGPONG', h.m('MULTIPLY', x, k), .5); dots = h.m('LESS_THAN', h.m('ADD', h.m('POWER', saw(p[0], 5.0), 2.0), h.m('POWER', saw(p[1], 8.0), 2.0)), .05); med = h.m('ADD', h.m('MULTIPLY', ax, 1.25), h.m('MULTIPLY', ay, .95)); c = h.mix(h.m('MULTIPLY', dots, .8), fld, 'd2bd92'); c = h.mix(h.m('LESS_THAN', med, .62), c, brd); c = h.mix(near(med, .62, .035), c, 'dccaa2'); c = h.mix(h.m('LESS_THAN', med, .30), c, h.mix(.5, fld, 'c98a4a'))
        c = h.mix(h.m('GREATER_THAN', edge, .74), c, h.mix(h.m('LESS_THAN', h.m('ADD', saw(p[0], 4.0), saw(p[1], 6.0)), .32), brd, 'c7a774')); c = h.mix(near(edge, .74, .025), c, 'e0d0aa'); c = h.mix(h.m('GREATER_THAN', edge, .95), c, 'cdbb95'); c = h.mix(h.mr(h.noise(h.obj(), .9, 5), .4, .75, 0, .4), c, 'a08a68'); return h.pbr(c, .95, spec=.1)
    @mat('camel')
    def _(h): return h.pbr(h.mix(h.noise(h.obj(), 2.5, 4), h.pal(h.orn(), ['a67c50', 'c19a68', '8f6a45', 'b98c5c']), '7d5c3c'), .95, spec=.1)
    @mat('pot')
    def _(h): return h.pbr(h.pal(h.m('FRACT', h.m('ADD', h.rnd(), h.orn())), ['a8623f', 'b9794f', '8f4e34', 'c79468', '3c8587', 'a8623f', '2b4d7d']), .55, spec=.35)
    @mat('dust')
    def _(h):      # low clouds of dust with the sun in them; a card, x -1..1 and z 0..1, clear at its edges
        o = h.obj(); x = h.xyz(o); t = h.n('ShaderNodeValue'); W.times.append(t); t = t.outputs[0]; k = h.m('MULTIPLY', h.orn(), 40.0); q = h.noise(h.comb(h.m('ADD', h.m('MULTIPLY', x[0], 1.7), h.m('SUBTRACT', k, h.m('MULTIPLY', t, .10))), k, h.m('SUBTRACT', h.m('MULTIPLY', x[2], 1.5), h.m('MULTIPLY', t, .05))), 1.0, 5, .62, .5)
        side = h.mr(h.m('ABSOLUTE', x[0]), .25, 1.0, 1, 0); up = h.m('MULTIPLY', h.mr(x[2], 0, .18), h.mr(x[2], .25, 1.0, 1, 0)); a = h.m('MULTIPLY', h.mr(h.m('ADD', q, h.m('MULTIPLY', h.m('MULTIPLY', side, up), .45)), .55, 1.0), h.m('MULTIPLY', h.m('MULTIPLY', side, up), .46)); return a, h.thin(srgb('dcb586'), .55, 1.0)
    @mat('ember')
    def _(h): return h.n('ShaderNodeEmission', {0: srgb('ff9a4a'), 1: 2.5}).outputs[0]
    return M
