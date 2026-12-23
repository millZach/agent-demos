"""World 4 helper: materials. Buildings are modelled in metres and shrunk by their copies, terraces at radius 1, the lantern in world units;
H.size() tells a material how much its copy was shrunk, so bumps and creases scale with it. Snow in sun is gold, in shade it takes the blue of the sky."""
from w1_mats import H
from w4_geo import *

FLAGS = ['3f6a9c', 'e9e6dc', 'a63a2c', '4c7f58', 'd6a83c']          # sky, cloud, fire, water, earth: sun-faded
WARM = 'ffab55'

def haze4(W, sun_dir):
    """Replace the flat haze colour: gold towards the sun, blue away from it, paler low in the valley."""
    g = W.haze; n = NT(g); em = next(q for q in g.nodes if q.type == 'EMISSION'); M = lambda op, a, b=0.0, c=0.0: n('ShaderNodeMath', {0: a, 1: b, 2: c}, operation=op).outputs[0]
    a, b = map(math.radians, sun_dir); s = (math.sin(b) * math.sin(a), -math.cos(b) * math.sin(a), math.cos(a)); gm = n('ShaderNodeNewGeometry').outputs
    d = n('ShaderNodeVectorMath', {0: gm['Incoming'], 1: tuple(-q for q in s)}, operation='DOT_PRODUCT').outputs['Value']; t = M('POWER', M('MAXIMUM', M('ADD', M('MULTIPLY', d, .5), .5), 0.0), 2.6)
    c = n('ShaderNodeMix', {'Factor': n('ShaderNodeMapRange', {0: t, 1: .05, 2: .95}).outputs[0], 6: srgb('8fa6c6'), 7: srgb('ffd9a6')}, data_type='RGBA').outputs[2]; g.links.new(c, em.inputs[0]); em.inputs[1].default_value = 1.0

def make4(W):
    M = {}; W.times, W.flames, W.lows = [], [], []; a_, b_ = map(math.radians, W.sun_dir); SUN = (math.sin(b_) * math.sin(a_), -math.cos(b_) * math.sin(a_), math.cos(a_))
    def time(h):
        if 'time' not in h.c: v = h.n('ShaderNodeValue'); W.times.append(v); h.c['time'] = v.outputs[0]
        return h.c['time']
    def mat(name, view=None):
        def deco(f):
            M[name] = W.mat(name, lambda n: f(H(n)))
            if view: M[name].diffuse_color = srgb(view)
            return f
        return deco
    def up(h): return h.xyz(h.n('ShaderNodeNewGeometry').outputs['Normal'])[2]
    def seg(h, k): return h.n('ShaderNodeSeparateColor', {0: h.att(k, 'Color')}).outputs
    def snowy(h, nrm, col='e6ebf1', rough=.72, **kw):
        """Packed snow: bright, a little blue inside, soft at the edges."""
        return h.pbr(col, rough, nrm, spec=.25, Sheen_Weight=.15, Sheen_Roughness=.6, **kw)
    def dust(h, sh, amt=1.0, lo=.45, hi=.80, k=1.2):
        """Snow lying on everything that faces up, broken by noise. Metres."""
        o = h.obj(); q = h.mr(h.m('ADD', up(h), h.m('MULTIPLY', h.m('SUBTRACT', h.noise(o, k, 4, .65), .5), .55)), lo, hi, 0, amt); return h.n('ShaderNodeMixShader', {0: q, 1: sh, 2: snowy(h, h.bump(h.noise(o, 3.0, 3), .05))}).outputs[0]

    # ---------------------------------------------------------------- the terraces
    @mat('snow', 'eef2f7')
    def _(h):
        o = h.obj(); c = seg(h, 'col'); hol = c[2]; path = h.m('MULTIPLY', c[0], h.mr(h.noise(o, 11, 4, .6), .40, .58, .12, 1.0)); fine = h.noise(o, 95, 5, .62); grain = h.noise(o, 420, 2, .6); trod = h.noise(o, 210, 4, .7); sas = h.m('ABSOLUTE', h.m('SUBTRACT', h.noise(h.map(o, (15, 52, 15), rot=(0, 0, .35)), 1.0, 5, .6, .7), .5)); sas = h.m('MULTIPLY', h.mr(sas, 0, .20, 1, 0), h.mr(h.noise(o, 4.5, 3), .38, .62))      # wind ridges, long and thin, in patches
        col = h.mix(h.mr(hol, .25, .8), 'cbd8e6', 'e9ecef'); col = h.mix(h.m('MULTIPLY', c[1], .25), col, 'c3d3e4')      # older, bluer snow in the hollows
        ice = h.mr(h.noise(o, 8.5, 4, .6), .60, .72, 0, .55); ice = h.m('MULTIPLY', ice, h.m('SUBTRACT', 1.0, path)); col = h.mix(ice, col, '9dc2d8')      # wind has scoured some places down to ice
        pc = h.mix(h.mr(trod, .35, .68), '8d8a88', 'b9b8b8'); pc = h.mix(h.mr(h.noise(o, 55, 4, .7), .52, .66, 0, .75), pc, '6f675f'); col = h.mix(path, col, pc)      # streets: trodden, gritty, stone showing
        bh = h.m('ADD', h.m('ADD', h.m('MULTIPLY', fine, .0016), h.m('MULTIPLY', h.m('MULTIPLY', sas, h.m('SUBTRACT', 1.0, path)), .0040)), h.m('ADD', h.m('MULTIPLY', grain, .0003), h.m('MULTIPLY', h.m('MULTIPLY', path, trod), .0016))); return snowy(h, h.bump(bh, 1.0), col, h.mix(ice, (.8, .8, .8, 1), (.28, .28, .28, 1)))
    @mat('cliff', '8fb2c8')
    def _(h):
        o = h.obj(); c = seg(h, 'col'); snow, ice, hol, hgt = c[0], c[1], c[2], h.att('col', 'Alpha'); x = h.xyz(o); u = up(h)
        fl = h.noise(h.map(o, (60, 60, 9)), 1.0, 5, .62); cr = h.vor(h.map(o, (26, 26, 13)), 1.0, 'DISTANCE_TO_EDGE'); bub = h.noise(o, 70, 5, .68); layer = h.noise(h.map(o, (3, 3, 70)), 1.0, 4, .6)
        ic = h.ramp(h.m('ADD', h.m('MULTIPLY', hol, .62), h.m('MULTIPLY', fl, .42)), [(.22, '1f5f80'), (.42, '4f93b2'), (.62, '93c1d6'), (.84, 'd6e8f0')]); ic = h.mix(h.mr(layer, .50, .68, 0, .45), ic, 'cfe0ea'); ic = h.mix(h.mr(cr, 0, .035, .5, 0), ic, 'eaf3f7'); ic = h.mix(h.mr(bub, .56, .72, 0, .65), ic, 'e4eef4')
        ib = h.bump(h.m('ADD', h.m('MULTIPLY', fl, .0030), h.m('ADD', h.m('MULTIPLY', bub, .0012), h.mr(cr, 0, .03, -.0008, 0))), 1.0); sz = h.size()
        ices = h.pbr(ic, h.mr(bub, .35, .7, .14, .5), ib, spec=.6, Coat_Weight=.35, Coat_Roughness=.12, Subsurface_Weight=.35, Subsurface_Radius=(.25, .7, 1.0), Subsurface_Scale=h.m('MULTIPLY', sz, .012))
        b = h.noise(h.map(o, (7, 7, 60)), 1.0, 5, .65); rk = h.ramp(b, [(.25, '4a4443'), (.45, '6b605a'), (.6, '8c7d70'), (.78, 'a8957f')]); rf = h.noise(o, 120, 6, .7); rk = h.mix(h.mr(rf, .35, .7, 0, .45), rk, '4a4546', 'MULTIPLY'); rk = h.mix(h.mr(h.noise(h.map(o, (40, 40, 5)), 1.0, 4), .55, .75, 0, .5), rk, 'a8b4bd')      # frost streaks
        rb = h.bump(h.m('ADD', h.m('MULTIPLY', rf, .0042), h.m('MULTIPLY', h.vor(h.map(o, (30, 30, 48)), 1.0, 'DISTANCE_TO_EDGE'), -.0030)), 1.0); rocks = h.pbr(rk, .85, rb, spec=.3)
        lay = h.m('MAXIMUM', snow, h.mr(h.m('ADD', u, h.m('MULTIPLY', h.m('SUBTRACT', rf, .5), .35)), .66, .80)); sb = h.bump(h.m('MULTIPLY', h.noise(o, 95, 4), .0014), 1.0)
        s = h.n('ShaderNodeMixShader', {0: h.mr(h.m('ADD', ice, h.m('MULTIPLY', h.m('SUBTRACT', bub, .5), .5)), .42, .58), 1: rocks, 2: ices}).outputs[0]; return h.n('ShaderNodeMixShader', {0: h.mr(h.m('ADD', lay, h.m('MULTIPLY', h.m('SUBTRACT', h.noise(o, 48, 4, .7), .5), .45)), .44, .58), 1: s, 2: snowy(h, sb, 'e4eaf1')}).outputs[0]
    @mat('ice', 'a6cbdd')
    def _(h):      # icicles and frozen falls: milky inside, wet on the skin. Metres
        o = h.obj(); fl = h.noise(h.map(o, (2.2, 2.2, .25)), 1.0, 5, .6); r = h.rnd(); col = h.ramp(h.m('ADD', h.m('MULTIPLY', fl, .8), h.m('MULTIPLY', r, .25)), [(.2, '3f87a8'), (.42, '86b9d0'), (.62, 'c3dde9'), (.85, 'f0f6f9')]); b = h.bump(h.m('ADD', h.m('MULTIPLY', fl, .35), h.m('MULTIPLY', h.noise(h.map(o, (1, 1, 2.5)), 1.4, 3), .12)), 1.0)
        return h.pbr(col, .16, b, spec=.6, Coat_Weight=.5, Coat_Roughness=.06, Subsurface_Weight=.45, Subsurface_Radius=(.3, .75, 1.0), Subsurface_Scale=h.m('MULTIPLY', h.size(), 1.6))
    @mat('cap', 'f2f5f9')
    def _(h): o = h.obj(); return snowy(h, h.bump(h.m('ADD', h.m('MULTIPLY', h.noise(o, 1.1, 4), .12), h.m('MULTIPLY', h.noise(o, 7, 3), .015)), 1.0), h.mix(h.noise(o, .5, 3), 'd9e2ec', 'ebeef1'))
    @mat('rock', '5d5650')
    def _(h):
        o = h.obj(); b = h.noise(h.map(o, (.25, .25, 1.1)), 1.0, 5, .62); c = h.ramp(b, [(.28, '37322f'), (.5, '5f554d'), (.72, '8b7a69')]); f = h.noise(o, 1.8, 6, .7); c = h.mix(h.mr(f, .35, .7, 0, .55), c, '2e2a28', 'MULTIPLY'); w = h.mr(h.noise(h.map(o, (.5, .5, .05)), 1.0, 4), .52, .72, 0, .5); c = h.mix(w, c, '9b8f80')
        return dust(h, h.pbr(c, .88, h.bump(h.m('SUBTRACT', h.m('MULTIPLY', f, .5), h.m('MULTIPLY', h.vor(h.map(o, (.5, .5, .8)), 1.0, 'DISTANCE_TO_EDGE'), .5)), 1.0), spec=.3), 1.0, .38, .66, .5)

    # ---------------------------------------------------------------- buildings, in metres
    def streak(h, col, o, z, amt=1.0, tone='8a7660'):
        s = h.mr(h.noise(h.map(o, (1.3, 1.3, .10)), 1.0, 4, .62), .50, .78); b = h.mr(h.noise(o, .22, 4, .6), .45, .75); col = h.mix(h.m('MULTIPLY', s, .50 * amt), col, tone, 'MULTIPLY'); return h.mix(h.m('MULTIPLY', b, .28 * amt), col, 'b9a68a', 'MULTIPLY')
    def wall(name, cols, view, tone='8a7660', amt=1.0):
        @mat(name, view)
        def _(h):
            o = h.obj(); z = h.xyz(o)[2]; c = h.mix(h.m('MULTIPLY', h.rnd(), .6), h.pal(h.orn(), cols), cols[0]); f = h.noise(o, 1.6, 5, .65); c = streak(h, c, o, z, amt, tone); worn = h.mr(h.noise(o, .42, 5, .66), .66, .70); c = h.mix(h.m('MULTIPLY', worn, .7), c, '8b7862')
            st = h.vor(h.map(o, (1.1, 1.1, 1.9)), 1.0, 'DISTANCE_TO_EDGE'); return dust(h, h.pbr(c, .92, h.bump(h.m('SUBTRACT', h.m('MULTIPLY', f, .07), h.m('ADD', h.m('MULTIPLY', worn, .06), h.mr(st, 0, .12, .035, 0))), 1.0), spec=.15), .8, .78, 1.0, 1.0)
    wall('wallw', ['dccbab', 'e6d8bd', 'd6c29d', 'cdbb9c', 'e0d0b2'], 'ddcdb0'); wall('wallo', ['c08a45', 'b87c3c', 'c99a58', 'a9703a'], 'bd8744', '6f4a28'); wall('wallr', ['7c2c22', '8a3527', '6c251e'], '7a2c23', '4a2420', .8); wall('stone', ['8d8176', '9b8e80', '7d7269'], '8b8074', '5a5048')
    @mat('penbe', '5a231d')
    def _(h): o = h.obj(); t = h.noise(h.map(o, (9, 9, 22)), 1.0, 3, .7); return h.pbr(h.mix(t, '2f1210', '6f2a22'), .98, h.bump(t, .16), spec=.05)      # the band of cut brushwood under a temple roof
    @mat('timber', '46301f')
    def _(h): o = h.obj(); c = h.mix(h.rnd(), '3a2718', '6b4a2f'); c = h.mix(h.mr(h.noise(h.map(o, (5, 5, 1.0)), 1.3, 4, .7), .35, .7, 0, .6), c, '24180f', 'MULTIPLY'); return dust(h, h.pbr(c, .78, spec=.25), .75, .82, 1.02, 1.6)
    @mat('trim', 'a8622f')
    def _(h): o = h.obj(); c = h.pal(h.m('FRACT', h.m('ADD', h.rnd(), h.m('MULTIPLY', h.orn(), .5))), ['8e3f26', 'b88a45', '35566a', '7c3322', 'c9a86a', '4a6650']); c = h.mix(h.mr(h.noise(o, 2.0, 4, .7), .42, .7, 0, .6), c, '5d4632'); return h.pbr(c, .7, spec=.3)
    @mat('black', '1c1715')
    def _(h): return h.pbr(h.mix(h.noise(h.obj(), 1.2, 3), '17120f', '33291f'), .8, spec=.25)
    @mat('glass', '2a241f')
    def _(h):
        q = h.m('FRACT', h.m('ADD', h.rnd(), h.m('MULTIPLY', h.orn(), 7.31))); lit = h.m('GREATER_THAN', q, .86); o = h.obj(); warm = h.mix(h.noise(o, .9, 2), 'ff8a35', 'ffc070'); dk = h.pbr(h.mix(h.noise(o, 1.5, 2), '120f0e', '2c2622'), .18, spec=.6)
        return h.n('ShaderNodeMixShader', {0: h.m('MULTIPLY', lit, .85), 1: dk, 2: h.n('ShaderNodeEmission', {0: warm, 1: h.m('ADD', .5, h.m('MULTIPLY', h.m('FRACT', h.m('MULTIPLY', q, 91.7)), 1.1))}).outputs[0]}).outputs[0]
    @mat('gold', 'c8973c')
    def _(h):
        o = h.obj(); f = h.noise(o, 1.1, 5, .7); c = h.mix(h.mr(f, .3, .7), 'b87c2a', 'f0bd58'); c = h.mix(h.mr(h.noise(h.map(o, (2, 2, .3)), 1.0, 4), .56, .8, 0, .6), c, '5a4a30', 'MULTIPLY'); return dust(h, h.pbr(c, h.mr(f, .3, .7,   .26, .44), h.bump(h.noise(o, 3.0, 3), .02), metal=.75), .8, .90, 1.10, .8)
    @mat('goldroof', 'b98a3a')
    def _(h):      # gilded copper sheets in courses, dulled, with snow caught in the laps
        o = h.obj(); r = h.rnd(); c = h.mix(r, 'c98a2c', 'f0bf5e'); c = h.mix(h.mr(h.noise(o, .6, 5, .7), .48, .78, 0, .45), c, '9a7038', 'MULTIPLY'); return dust(h, h.pbr(c, .40, h.bump(h.noise(o, 2.0, 3), .03), metal=.62), .9, .93, 1.18, .35)
    @mat('shingle', '5c4c40')
    def _(h): o = h.obj(); c = h.mix(h.rnd(), '4a3d34', '7f6f60'); c = h.mix(h.mr(h.noise(o, .8, 4), .45, .7, 0, .5), c, '2f2824', 'MULTIPLY'); return dust(h, h.pbr(c, .9, h.bump(h.noise(o, 3, 4), .05), spec=.2), 1.0, .55, .95, .30)
    @mat('flag', 'b06a4a')
    def _(h):      # 'rnd' holds which of the five colours
        o = h.obj(); c = h.pal(h.rnd(), FLAGS); c = h.mix(h.m('MULTIPLY', h.orn(), .30), c, 'cfc6b4'); c = h.mix(h.mr(h.noise(o, 5, 3), .55, .75, 0, .35), c, '4a4038', 'MULTIPLY'); return h.thin(c, .45, .9)
    @mat('cloth', 'c9b48c')
    def _(h): o = h.obj(); c = h.pal(h.m('FRACT', h.m('ADD', h.rnd(), h.orn())), ['e8e0cf', '8e2f24', 'c08a3a', 'e4dccb', '3f5f7c', 'd9cfb9', '6d2a22']); return h.thin(h.mix(h.mr(h.noise(o, 1.1, 4), .4, .8, 0, .35), c, '7a6a55', 'MULTIPLY'), .35, .9)
    @mat('robe', '7a2320')
    def _(h): c = h.ramp(h.m('FRACT', h.m('ADD', h.rnd(), h.m('MULTIPLY', h.orn(), 3.7))), [(0, '6e1a15'), (.5, '93261d'), (1, 'ac3826')]); return h.pbr(c, .9, h.bump(h.noise(h.map(h.obj(), (9, 9, .8)), 1.0, 2), .05), spec=.1, Sheen_Weight=.3)
    @mat('robek', '9a2a20')
    def _(h):      # the keepers' wool: the flame behind them shows through the cloth and along its edges
        o = h.obj(); c = h.ramp(h.m('FRACT', h.m('ADD', h.rnd(), h.m('MULTIPLY', h.orn(), 3.7))), [(0, '9c2018'), (.5, 'b52d1f'), (1, 'c8452a')]); wv = h.m('ADD', h.m('MULTIPLY', h.noise(h.map(o, (14, 14, 60)), 1.0, 2), .02), h.m('MULTIPLY', h.noise(h.map(o, (9, 9, .8)), 1.0, 2), .05)); b = h.bump(wv, 1.0)
        return h.n('ShaderNodeMixShader', {0: .42, 1: h.pbr(c, .85, b, spec=.15, Sheen_Weight=.5, Sheen_Tint=srgb('ff9a6a')), 2: h.n('ShaderNodeBsdfTranslucent', {0: srgb('e0482a'), 'Normal': b}).outputs[0]}).outputs[0]
    @mat('saffron', 'cf8a2a')
    def _(h): return h.pbr(h.mix(h.rnd(), 'c77a1f', 'dda03c'), .9, spec=.1)
    @mat('wool', '4a4038')
    def _(h): return h.pbr(h.pal(h.m('FRACT', h.m('ADD', h.rnd(), h.m('MULTIPLY', h.orn(), 5.3))), ['3c4a5c', '6b4a30', '2f2d2c', '8a6a44', '59392c', '4f5a46', 'a8946f']), .95, spec=.1, Sheen_Weight=.3)
    @mat('skin', 'b07a55')
    def _(h): return h.pbr(h.ramp(h.m('FRACT', h.m('ADD', h.rnd(), h.orn())), [(0, '7d4f35'), (.5, 'a4704c'), (1, 'c08a63')]), .6, spec=.35)
    @mat('hair', '211a16')
    def _(h):
        o = h.obj(); c = h.pal(h.m('FRACT', h.m('ADD', h.orn(), .13)), ['1d1613', '2a1e17', '1a1512', '4a3424', '241b16', '6e5a48']); return dust(h, h.pbr(c, .85, h.bump(h.noise(h.map(o, (14, 14, 2)), 1.0, 3), .08), spec=.3, Sheen_Weight=.2), .45, .75, .95, 5.0)
    @mat('horn', 'c8bda5')
    def _(h): return h.pbr('b9ad93', .5)
    @mat('fir', '2f4030')
    def _(h): c = h.ramp(h.rnd(), [(0, '1b2a20'), (.5, '2c4030'), (1, '46593c')]); g = h.n('ShaderNodeNewGeometry').outputs; return dust(h, h.thin(c, .15, .7), .85, .66, .98, 1.0)
    @mat('bark', '4a3b30')
    def _(h): return h.pbr(h.mix(h.noise(h.map(h.obj(), (4, 4, .8)), 2, 4), '30261e', '6a5646'), .95)
    @mat('rope', '8a744f')
    def _(h): return h.pbr(h.mix(h.rnd(), '6a5536', 'a38a5f'), .95)
    @mat('iron', '2c2826')
    def _(h): o = h.obj(); return dust(h, h.pbr(h.mix(h.noise(o, 2.2, 4), '24211f', '5a4332'), .55, metal=.6), .6, .8, .97)
    @mat('bronze', '7d6238')
    def _(h): o = h.obj(); c = h.mix(h.mr(h.noise(o, 1.4, 5), .4, .7), '8a6a38', '4f6f5e'); return h.pbr(c, .35, metal=.9)
    @mat('lamp', 'ffb45a')
    def _(h): return h.n('ShaderNodeEmission', {0: srgb('ffa64d'), 1: 3.2}).outputs[0]
    @mat('paper', 'ffc37a')
    def _(h): o = h.obj(); return h.n('ShaderNodeEmission', {0: h.mix(h.noise(o, 3.0, 2), 'ff8f3c', 'ffc47c'), 1: 1.5}).outputs[0]

    # ---------------------------------------------------------------- far mountains and the sea of cloud, world units
    def lowfog(h, sh, z0, z1, top=1.0):
        """The valley fills with mist: everything fades out downwards."""
        z = h.xyz(h.obj())[2]; o = h.obj(); f = h.mr(h.m('ADD', z, h.m('MULTIPLY', h.m('SUBTRACT', h.noise(o, .22, 4, .6), .5), 5.0)), z0, z1, top, 0.0)
        gm = h.n('ShaderNodeNewGeometry').outputs; d = h.n('ShaderNodeVectorMath', {0: gm['Incoming'], 1: tuple(-q for q in SUN)}, operation='DOT_PRODUCT').outputs['Value']; c = h.mix(h.mr(d, -.5, 1.0), '9db0cc', 'ffdcb0'); return h.n('ShaderNodeMixShader', {0: f, 1: sh, 2: h.n('ShaderNodeEmission', {0: c, 1: .80}).outputs[0]}).outputs[0]
    @mat('peak', 'b9c3cf')
    def _(h):
        o = h.obj(); c = seg(h, 'col'); steep, cav = c[0], c[1]; f = h.noise(o, 1.1, 8, .68); g = h.noise(o, 4.5, 6, .7); st = h.noise(h.map(o, (2.6, 2.6, .5)), 1.0, 6, .7)
        rk = h.ramp(h.noise(h.map(o, (.35, .35, 1.7)), 1.0, 6, .65), [(.28, '2f2d31'), (.48, '4d4847'), (.66, '73685f'), (.82, '8f8070')]); rk = h.mix(h.mr(g, .35, .7, 0, .6), rk, '242327', 'MULTIPLY'); g2 = h.noise(h.map(o, (9, 9, 14)), 1.0, 5, .72)      # joints in the rock, fine ledges
        sn = h.m('ADD', h.m('ADD', h.m('MULTIPLY', h.m('SUBTRACT', 1.0, steep), 1.0), h.m('MULTIPLY', h.m('SUBTRACT', cav, .5), .55)), h.m('ADD', h.m('MULTIPLY', h.m('SUBTRACT', st, .5), 1.15), h.m('ADD', h.m('MULTIPLY', h.m('SUBTRACT', f, .5), .5), h.m('MULTIPLY', h.m('SUBTRACT', g2, .5), .42)))); sn = h.mr(sn, .26, .37)
        led = h.noise(h.map(o, (1.1, 1.1, 4.6), rot=(.26, .17, 0)), 1.0, 7, .66, .55); gul = h.noise(h.map(o, (3.6, 3.6, .30)), 1.0, 6, .66, .3); pat = h.mr(h.noise(o, .55, 5, .66), .43, .62)      # snow lying on the bedding ledges and down the gullies of the steep faces
        thin = h.m('MAXIMUM', h.m('MULTIPLY', h.mr(led, .555, .60), pat), h.m('MULTIPLY', h.mr(gul, .60, .65), h.mr(pat, 0, 1, 1, .25))); sn = h.m('MAXIMUM', sn, h.m('MULTIPLY', thin, h.mr(g, .30, .52, .25, .95)))
        rk = h.mix(h.mr(led, .30, .46, .55, 0), rk, '1f1e22'); rk = h.mix(h.mr(gul, .30, .42, .45, 0), rk, '1f1e22')
        rb = h.bump(h.m('ADD', h.m('ADD', h.m('MULTIPLY', f, .55), h.m('MULTIPLY', g, .20)), h.m('ADD', h.m('MULTIPLY', g2, .12), h.m('ADD', h.m('MULTIPLY', led, .50), h.m('MULTIPLY', gul, .35)))), 1.0, size=1.0); sb = h.bump(h.m('ADD', h.m('MULTIPLY', f, .22), h.m('MULTIPLY', h.noise(h.map(o, (3, 3, .7)), 1.0, 4), .12)), 1.0, size=1.0)
        return lowfog(h, h.n('ShaderNodeMixShader', {0: sn, 1: h.pbr(rk, .9, rb, spec=.2), 2: snowy(h, sb, 'f3f5f8')}).outputs[0], -15.5, -8.5, .96)
    @mat('cloud', 'f0f1f4')
    def _(h):      # light goes in and comes out again: soft shade, never dark
        o = h.obj(); b = h.bump(h.m('ADD', h.m('MULTIPLY', h.m('ABSOLUTE', h.m('SUBTRACT', h.noise(o, .8, 6, .6, .4), .5)), 1.5), h.m('MULTIPLY', h.noise(o, 3.2, 5, .62), .14)), .55, size=1.0); c = srgb('fbfbfd')
        s = h.n('ShaderNodeMixShader', {0: .55, 1: h.n('ShaderNodeBsdfDiffuse', {0: c, 'Normal': b}).outputs[0], 2: h.n('ShaderNodeBsdfTranslucent', {0: c, 'Normal': b}).outputs[0]}).outputs[0]
        return h.n('ShaderNodeAddShader', {0: s, 1: h.n('ShaderNodeEmission', {0: srgb('b4c8e6'), 1: .30}).outputs[0]}).outputs[0]

    # ---------------------------------------------------------------- air: cards that face the camera. x -1..1, z 0..1 up the plume
    def card(name, f):
        def build(n): return f(H(n))
        M[name] = W.mat(name, build); M[name].diffuse_color = (.9, .9, .9, .05)
    def puff(h, col, warm=0.0):
        c = srgb(col); return h.n('ShaderNodeMixShader', {0: .5, 1: h.n('ShaderNodeBsdfDiffuse', {0: c}).outputs[0], 2: h.n('ShaderNodeBsdfTranslucent', {0: c}).outputs[0]}).outputs[0]
    def smoke(h):
        o = h.obj(); x = h.xyz(o); t = h.m('ADD', time(h), h.m('MULTIPLY', h.orn(), 50)); s = h.m('MULTIPLY', h.orn(), 37.0); w = h.m('ADD', .07, h.m('MULTIPLY', h.m('POWER', x[2], .8), .50)); bend = h.m('MULTIPLY', h.m('SUBTRACT', h.noise(h.comb(s, 0.0, h.m('SUBTRACT', h.m('MULTIPLY', x[2], 1.6), h.m('MULTIPLY', t, .20))), 1.0, 2), .42), h.m('MULTIPLY', x[2], 1.5))
        r = h.m('DIVIDE', h.m('ABSOLUTE', h.m('SUBTRACT', x[0], bend)), w); q = h.noise(h.comb(h.m('MULTIPLY', x[0], 3.0), s, h.m('SUBTRACT', h.m('MULTIPLY', x[2], 3.6), h.m('MULTIPLY', t, .62))), 1.0, 5, .62, .6); a = h.m('MULTIPLY', h.mr(r, .2, 1.0, 1, 0), h.m('MULTIPLY', h.mr(x[2], 0, .05), h.mr(x[2], .30, 1.0, 1, 0))); return h.m('MULTIPLY', h.mr(h.m('ADD', q, h.m('MULTIPLY', a, .35)), .42, .85), h.m('MULTIPLY', a, .62)), puff(h, 'd9d3cc')
    def drift(h):      # spindrift tearing off a cornice: x along the wind 0..1, z up
        o = h.obj(); x = h.xyz(o); t = h.m('ADD', time(h), h.m('MULTIPLY', h.orn(), 50)); s = h.m('MULTIPLY', h.orn(), 37.0); q = h.noise(h.comb(h.m('SUBTRACT', h.m('MULTIPLY', x[0], 2.2), h.m('MULTIPLY', t, .9)), s, h.m('MULTIPLY', x[2], 2.4)), 1.0, 6, .62, 1.1); e = h.m('MULTIPLY', h.mr(x[0], 0, .08), h.mr(x[0], .2, 1.0, 1, 0)); top = h.mr(h.m('SUBTRACT', x[2], h.m('MULTIPLY', x[0], .35)), .05, .55, 1, 0); lowr = h.mr(x[2], -.04, .20)
        return h.m('MULTIPLY', h.m('MULTIPLY', h.mr(q, .40, .80), .55), h.m('MULTIPLY', h.m('MULTIPLY', e, top), lowr)), puff(h, 'f6f7fa')
    def mist(h):       # wide banks of valley mist
        o = h.obj(); x = h.xyz(o); t = time(h); s = h.m('MULTIPLY', h.orn(), 37.0); q = h.noise(h.comb(h.m('ADD', h.m('MULTIPLY', x[0], 1.4), h.m('MULTIPLY', t, .03)), s, h.m('MULTIPLY', x[2], 2.2)), 1.0, 6, .6, .4); e = h.m('MULTIPLY', h.mr(h.m('ABSOLUTE', x[0]), .35, 1.0, 1, 0), h.m('MULTIPLY', h.mr(x[2], 0, .35), h.mr(x[2], .45, 1.0, 1, 0))); return h.m('MULTIPLY', h.mr(q, .36, .74), h.m('MULTIPLY', e, .75)), puff(h, 'f4f5f8')
    def aval(h):       # the dust cloud of an avalanche rolling down a far face: 'rnd' holds how old each puff is
        o = h.obj(); x = h.xyz(o); t = h.m('MULTIPLY', time(h), .10); s = h.m('MULTIPLY', h.orn(), 37.0); r = h.m('SQRT', h.m('ADD', h.m('MULTIPLY', x[0], x[0]), h.m('MULTIPLY', h.m('SUBTRACT', h.m('MULTIPLY', x[2], 2.0), 1.0), h.m('SUBTRACT', h.m('MULTIPLY', x[2], 2.0), 1.0)))); q = h.noise(h.comb(h.m('MULTIPLY', x[0], 1.5), s, h.m('SUBTRACT', h.m('MULTIPLY', x[2], 3.0), t)), 1.0, 6, .62, .5)
        return h.m('MULTIPLY', h.mr(h.m('ADD', r, h.m('MULTIPLY', h.m('SUBTRACT', q, .5), 1.5)), .25, .80, 1, 0), .80), puff(h, 'ffffff')
    for nm, f in (('smoke', smoke), ('drift', drift), ('mist', mist), ('aval', aval)): card(nm, f)
    @mat('flake', 'ffffff')
    def _(h): return h.n('ShaderNodeMixShader', {0: .4, 1: h.pbr('f6f8fb', .6), 2: h.n('ShaderNodeBsdfTranslucent', {0: srgb('ffffff')}).outputs[0]}).outputs[0]
    return M
