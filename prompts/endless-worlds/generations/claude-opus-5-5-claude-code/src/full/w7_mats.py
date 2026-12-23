"""World 7 helper: wax, honey, pollen, chitin, wings and hair. Masks come in 'av' (x = age or place, y = worn edge or back/belly, z = part), 'rnd' is one number per face group."""
from base import *
from w1_mats import H

FUR_STOPS = [(0, '1d120a'), (.35, '5d3a18'), (.6, 'a47230'), (.8, 'cd9c54'), (1, 'e6c88c')]      # hair colour, from root-dark to sun-bleached
def make(W):
    M = {}
    def mat(name):
        def deco(f): M[name] = W.mat(name, lambda n: halt(h := H(n), name, f(h)) if name in STOP else f(H(n))); return f
        return deco
    # Light that gets into a closed wall of wax would bounce about in there to the end of its path. The first bounce inside makes the glow; after it the path ends on the wall's own colour. Outside it ends after three. (colour or shift in age)
    STOP = {'wax': 0.0, 'wax_new': -.22, 'wax_old': .34, 'cap': 'd0ab66', 'floor': 'b08642', 'honey': '9b6311', 'canal': '6f430b', 'pollen': 'b98c4c'}
    def halt(h, name, full):
        c = STOP[name]; lp = h.n('ShaderNodeLightPath').outputs['Diffuse Depth']; col = srgb(c) if isinstance(c, str) else h.ramp(h.m(ADD, h.m(ADD, av(h)[0], c), h.m(MUL, h.m(SUB, tint(h), 1.0), .9)), WAX)
        end = h.m('GREATER_THAN', h.m(ADD, lp, h.n('ShaderNodeNewGeometry').outputs['Backfacing']), 2.5); sw = h.n('ShaderNodeMixShader', {0: end, 1: full, 2: h.n('ShaderNodeEmission', {0: col, 1: .12}).outputs[0]}); sw.label = 'W7 stop'; return sw.outputs[0]
    WAX = [(0, 'f4ebc4'), (.18, 'ecd88e'), (.38, 'dbad45'), (.58, 'ad7624'), (.80, '673f16'), (1, '35220f')]
    av = lambda h: h.xyz(h.att('av', 'Vector')); tint = lambda h: h.att('tint', kind='INSTANCER')
    ADD, MUL, SUB = 'ADD', 'MULTIPLY', 'SUBTRACT'
    def lucent(h, col, nrm, rough, amt, through, spec=.45, **kw):
        """Thin wax: part of the light goes through and comes out redder."""
        return h.n('ShaderNodeMixShader', {0: amt, 1: h.pbr(col, rough, nrm, spec=spec, **kw), 2: h.n('ShaderNodeBsdfTranslucent', {'Color': h.mix(1.0, col, through, MUL)}).outputs[0]}).outputs[0]
    def waxy(h, shift=0.0, amt=.46, edge='f9f0d2', rough=.42, stops=WAX, grain=1.0, stain=.5):
        o = h.obj(); a = av(h); t = h.m(MUL, h.m(SUB, tint(h), 1.0), .9); big = h.noise(o, 1.7, 4, .6); fine = h.noise(o, 14 * grain, 3, .6)
        age = h.m(ADD, h.m(ADD, a[0], shift), h.m(ADD, t, h.m(ADD, h.m(MUL, h.m(SUB, big, .5), .55), h.m(MUL, h.m(SUB, h.rnd(), .5), .14)))); col = h.ramp(age, stops)
        col = h.mix(h.m(MUL, h.mr(h.m(ADD, a[1], h.m(MUL, h.m(SUB, fine, .5), .8)), .25, .95), .62), col, edge); dirt = h.mr(h.noise(o, 3.1, 5, .68), .54, .74); col = h.mix(h.m(MUL, dirt, stain), col, 'b07a3c', MUL)
        hgt = h.m(ADD, h.m(MUL, fine, .010 / grain), h.m(MUL, h.noise(o, 5, 3, .6), .020)); nrm = h.bump(hgt, 1.0, .9); r = h.m(ADD, rough - .10, h.m(MUL, big, .22))
        return lucent(h, col, nrm, r, h.mr(age, .15, .85, amt, amt * .22), 'ffd274', Coat_Weight=.10, Coat_Roughness=.25)
    mat('wax')(lambda h: waxy(h)); mat('wax_new')(lambda h: waxy(h, -.22, .52, stain=.28)); mat('wax_old')(lambda h: waxy(h, .34, .25, 'c08a48', .34))
    @mat('cap')
    def _(h):      # sealed brood: dry, biscuit coloured, a little furry to the light
        o = h.obj(); a = av(h); v = h.m(ADD, h.rnd(), h.m(ADD, a[0], h.m(SUB, tint(h), 1.0))); col = h.ramp(h.m(ADD, h.m(MUL, v, .6), h.m(MUL, h.noise(o, 2.3, 4, .6), .45)), [(.1, 'efdfae'), (.4, 'dcbb78'), (.65, 'c0934a'), (.95, '8c622b')]); col = h.mix(h.m(MUL, h.mr(h.noise(o, 22, 3, .7), .5, .75), .35), col, 'a9713a', MUL)
        return lucent(h, col, h.bump(h.noise(o, 26, 4, .7), .012), .72, .30, 'ffd590', .25)
    @mat('floor')
    def _(h):      # trodden wax laid in many-sided tiles
        o = h.obj(); e = h.vor(o, 5.5, 'DISTANCE_TO_EDGE', rand=.45); c = h.n('ShaderNodeTexVoronoi', {'Vector': o, 'Scale': 5.5, 'Randomness': .45}).outputs['Color']; k = h.xyz(c)[0]; col = h.ramp(h.m(ADD, h.m(MUL, k, .55), h.m(MUL, h.noise(o, 1.3, 5, .65), .5)), [(.15, 'dcb970'), (.45, 'bd9048'), (.7, '9c7034'), (1, '754e20')]); jt = h.mr(e, .0, .035, 1, 0); col = h.mix(h.m(MUL, jt, .6), col, '5b3616'); col = h.mix(h.m(MUL, h.mr(h.noise(o, 7, 5, .7), .56, .72), .5), col, 'd8b24e')
        return lucent(h, col, h.bump(h.m(SUB, h.m(MUL, h.noise(o, 18, 3), .012), h.m(MUL, jt, .016)), 1.0), .58, .12, 'ffd590', .35)
    mat('polish')(lambda h: h.pbr(h.mix(h.mr(h.noise(h.obj(), 3, 5, .65), .35, .7), 'c08a43', '8f5c28'), .16, h.bump(h.noise(h.obj(), 6, 2), .006), spec=.5, Coat_Weight=.5, Coat_Roughness=.08))
    @mat('honey')
    def _(h):
        o = h.obj(); v = h.m(ADD, h.rnd(), h.m(MUL, h.m(SUB, h.noise(o, 1.4, 3), .5), .7)); col = h.ramp(v, [(0, '4a2503'), (.35, '743f07'), (.7, 'a06612'), (1, 'c68f28')]); nrm = h.bump(h.noise(o, 2.2, 2, .4), .016)
        return lucent(h, col, nrm, .08, .30, 'ffc860', .5, Coat_Weight=.45, Coat_Roughness=.04, Coat_IOR=1.5)
    @mat('canal')
    def _(h):      # honey on the move: long slow streaks, paler where it is thin
        g = h.n('ShaderNodeAttribute', attribute_name='flow', attribute_type='GEOMETRY').outputs['Vector']; x = h.xyz(g); s1 = h.noise(h.map(g, (6, 13, 1)), 1.0, 3, .5, 1.1); s2 = h.noise(h.map(g, (16, 40, 1)), 1.0, 2, .5, .6); fall = x[2]
        col = h.ramp(h.m(ADD, h.m(MUL, s1, .8), h.m(MUL, fall, .28)), [(.22, '2f1803'), (.45, '5b3206'), (.70, '8f5a10'), (1, 'c8942f')]); nrm = h.n('ShaderNodeBump', {'Height': h.m(ADD, s1, h.m(MUL, s2, .12)), 'Strength': h.m(ADD, .10, h.m(MUL, fall, .22)), 'Distance': h.m(MUL, h.n('ShaderNodeCameraData').outputs['View Distance'], .0012)}).outputs[0]
        return lucent(h, col, nrm, .05, .10, 'ffc860', .7, Coat_Weight=1.0, Coat_Roughness=.02)
    POL = ['d6a83c', 'c98a34', 'b9652c', 'd9c07a', 'a89a56', '9b9386', '83717a', 'c77f3a', 'e0c65c', '9c5a3a', 'b7aa8c', 'cf9a2e']
    mat('pollen')(lambda h: h.pbr(h.mix(h.m(MUL, h.noise(h.obj(), 9, 4, .7), .5), h.pal(h.rnd(), POL), '7a5a34', MUL), .92, h.bump(h.vor(h.obj(), 60), .012), spec=.15, Sheen_Weight=.35, Sheen_Roughness=.5))
    mat('larva')(lambda h: h.pbr(h.mix(h.noise(h.obj(), 8, 2), 'ecdcb4', 'cdb584'), .34, None, spec=.35, Subsurface_Weight=.25, Subsurface_Radius=(1, .7, .5), Subsurface_Scale=h.m(MUL, h.size(), .03), Coat_Weight=.18, Coat_Roughness=.2))
    mat('royal')(lambda h: h.pbr('cfae6c', .30, None, spec=.35, Coat_Weight=.20, Coat_Roughness=.15))
    mat('propolis')(lambda h: h.pbr(h.ramp(h.noise(h.obj(), 4, 4, .6), [(.3, '2c0f07'), (.55, '57210e'), (.8, '8c4218')]), .24, h.bump(h.noise(h.obj(), 7, 4, .65), .03), spec=.5, Coat_Weight=.6, Coat_Roughness=.12))
    @mat('petal')
    def _(h):
        a = av(h); r = h.m('FRACT', h.m(ADD, h.rnd(), h.m(MUL, tint(h), 3.7))); col = h.pal(r, ['d9a3a0', 'ead9c6', 'c98a94', 'e6cf9c', 'b7a0b4', 'e2b9a2', 'dfe0d2']); vein = h.n('ShaderNodeTexWave', {'Vector': h.comb(h.m(MUL, h.m(SUB, a[0], .5), h.m(ADD, 1.25, h.m(MUL, a[1], -.5))), h.m(MUL, a[1], .08)), 'Scale': 5.0, 'Distortion': 1.4, 'Detail': 2.0}).outputs[1]; col = h.mix(h.m(MUL, h.mr(vein, .55, 1), .4), col, 'a65f6a', MUL); col = h.mix(h.mr(a[1], .0, .35, .6, 0), col, 'e9dca0'); return h.thin(col, .5, .55, h.bump(vein, .006))
    mat('dark')(lambda h: h.pbr('170c06', .8, spec=.1))
    @mat('lit')
    def _(h): return h.n('ShaderNodeEmission', {0: h.mix(h.rnd(), 'ffc87c', 'f0a24c'), 1: h.mr(h.m('FRACT', h.m(ADD, h.rnd(), h.m(MUL, tint(h), 5.3))), .35, 1, .04, .75)}).outputs[0]
    # ---------------- the bees
    def shell(h, c0, c1, rough, pits=0.0, psc=60, coat=.4, red=None):
        o = h.obj(); n1 = h.noise(o, 6, 4, .6); col = h.mix(h.mr(n1, .3, .7), c0, c1)
        if red is not None: col = h.mix(h.m(MUL, red, .8), col, '54260f')
        ht = h.m(MUL, h.noise(o, 70, 3, .6), .0015); v = h.mr(h.vor(o, psc), .0, .42); ht = h.m(ADD, ht, h.m(MUL, v, pits)); return h.pbr(col, h.m(ADD, rough, h.m(MUL, h.m(SUB, 1, v), .25)), h.bump(ht, 1.0), spec=.5, Coat_Weight=coat, Coat_Roughness=.20)
    mat('chitin')(lambda h: shell(h, '1c110b', '33200f', .43, .0013, 52, .12, h.m(MUL, av(h)[1], h.m(SUB, 1, av(h)[2]))))
    mat('rim')(lambda h: h.pbr(h.mix(av(h)[0], '1a0f09', '4b2a14'), .26, h.bump(h.m(ADD, h.m(MUL, h.noise(h.obj(), 90, 3), .0012), h.m(MUL, h.vor(h.obj(), 130), .0010)), 1.0), spec=.5, Coat_Weight=.6, Coat_Roughness=.10))
    def belly(h, lo, hi, dark, at_, soft, rough=.33):
        a = av(h); o = h.obj(); j = h.m(MUL, h.m(SUB, h.noise(o, 5, 3), .5), .16); e = h.m(ADD, a[0], h.m(ADD, j, h.m(MUL, a[2], .22))); band = h.mr(e, at_ - soft, at_ + soft); col = h.mix(h.mr(h.noise(o, 3, 4), .3, .7), lo, hi); col = h.mix(h.mr(a[2], .55, .95, 0, .75), col, '3a1d0d'); col = h.mix(band, col, dark); col = h.mix(h.mr(a[1], .42, .18), col, 'b98242')
        fine = h.n('ShaderNodeTexWave', {'Vector': h.comb(a[0], 0.0), 'Scale': 14.0, 'Distortion': 2.5, 'Detail': 3.0, 'Detail Scale': 3.0}).outputs[1]; scale = h.vor(h.map(h.comb(h.m(MUL, a[1], 60), h.m(MUL, a[0], 34)), (1, 1, 1)), 1.0)
        nrm = h.bump(h.m(ADD, h.m(MUL, fine, .0016), h.m(ADD, h.m(MUL, scale, .0014), h.m(MUL, h.noise(o, 40, 3), .0014))), 1.0); return h.n('ShaderNodeMixShader', {0: h.m(MUL, h.m(SUB, 1, band), .14), 1: h.pbr(col, rough, nrm, spec=.5, Coat_Weight=.40, Coat_Roughness=.25), 2: h.n('ShaderNodeBsdfTranslucent', {'Color': col}).outputs[0]}).outputs[0]
    mat('abdomen')(lambda h: belly(h, '7d4c1b', 'ab7429', '2a170b', .80, .13)); mat('stripes')(lambda h: belly(h, 'ab7028', 'cf9c48', '20120a', .54, .08))
    mat('leg')(lambda h: h.pbr(h.mix(av(h)[0], '7c471c', '35200f'), .30, h.bump(h.noise(h.obj(), 60, 3), .003), spec=.5, Coat_Weight=.3, Coat_Roughness=.15)); mat('horn')(lambda h: h.pbr(h.mix(av(h)[0], '3d2110', '24140b'), .34, h.bump(h.vor(h.obj(), 160), .0018), spec=.5, Coat_Weight=.25, Coat_Roughness=.2)); mat('jaw')(lambda h: h.pbr(h.mix(h.mr(av(h)[0], .55, 1), '6b3214', '1c0d07'), .20, h.bump(h.noise(h.obj(), 40, 3), .003), spec=.5, Coat_Weight=.6, Coat_Roughness=.08))
    mat('eye2')(lambda h: h.pbr(h.mix(h.n('ShaderNodeLayerWeight', {0: .4}).outputs[1], '0c0706', '2d1a10'), .16, None, spec=.6, Coat_Weight=1.0, Coat_Roughness=.04)); mat('ocellus')(lambda h: h.pbr('3a1a08', .05, None, spec=.6, Coat_Weight=1.0, Coat_Roughness=.01)); mat('vein')(lambda h: h.pbr('3a1f0e', .45, spec=.4))
    @mat('wing')
    def _(h):
        a = av(h); o = h.obj(); f = h.n('ShaderNodeLayerWeight', {0: .25}).outputs[1]; mk = h.m(ADD, .10, h.m(ADD, h.m(MUL, f, .50), h.m(MUL, h.mr(a[0], .25, 0), .25))); col = h.mix(h.noise(o, 3, 2), 'cdb07c', 'e9dfc8'); th = h.mr(h.m(ADD, h.noise(o, 2.4, 3), h.m(MUL, a[1], .25)), .3, .9, 220.0, 620.0)
        return mk, h.pbr(col, .13, h.bump(h.vor(o, 70), .004), spec=1.0, Coat_Weight=.6, Coat_Roughness=.06, Thin_Film_Thickness=th, Thin_Film_IOR=1.4)
    FUR = FUR_STOPS
    mat('fur')(lambda h: h.thin(h.ramp(av(h)[0], FUR), .42, .55))
    @mat('hair')
    def _(h):
        c = h.ramp(h.att('shade'), FUR); tipc = h.n('ShaderNodeHairInfo').outputs['Intercept']; c = h.mix(h.m(MUL, tipc, .20), c, 'ecd09a'); n = h.n('ShaderNodeBsdfHairPrincipled', {'Color': c, 'Roughness': .32, 'Radial Roughness': .45, 'Coat': .1}); n.parametrization = 'COLOR'; return n
    # ---------------- far things
    @mat('sky_petal')
    def _(h):      # the flower itself, with the sun on its other side. av.x runs across a petal, av.y from its foot to its tip
        a = av(h); x = h.m(MUL, h.m(SUB, a[0], .5), 2.0); v = a[1]; sp = h.n('ShaderNodeTexWave', {'Vector': h.comb(h.m(MUL, x, h.m(SUB, 1.5, h.m(MUL, v, .7))), h.m(MUL, v, .10)), 'Scale': 6.0, 'Distortion': 2.2, 'Detail': 4.0, 'Detail Scale': 1.5}).outputs[1]; col = h.ramp(h.m(ADD, v, h.m(MUL, h.m(SUB, h.noise(h.comb(h.m(MUL, x, 3), v), 2.0, 4), .5), .3)), [(.05, 'c2a24a'), (.28, 'e3c07e'), (.55, 'e8c4b4'), (.95, 'd8a0a6')]); col = h.mix(h.m(MUL, h.mr(sp, .45, 1), .40), col, 'b0727c', MUL); edge = h.mr(h.m('ABSOLUTE', x), .60, 1.0, 1.0, .55)
        lp = h.n('ShaderNodeLightPath').outputs; col = h.mix(lp['Is Camera Ray'], 'efe6c4', col); edge = h.m(MUL, edge, h.mr(lp['Is Diffuse Ray'], 0, 1, 1, .42)); em = h.n('ShaderNodeEmission', {0: col, 1: h.m(MUL, h.m(MUL, edge, h.m(ADD, .65, h.m(MUL, h.rnd(), .5))), 1.9)}).outputs[0]; ge = h.n('ShaderNodeNewGeometry').outputs; out = h.m('GREATER_THAN', h.n('ShaderNodeVectorMath', {0: ge['Incoming'], 1: ge['Position']}, operation='DOT_PRODUCT').outputs['Value'], 0.0); return h.n('ShaderNodeMixShader', {0: out, 1: em, 2: h.thin(h.mix(.25, col, 'f6e6da'), .45, .45, h.bump(sp, .010))}).outputs[0]      # pink to look at, but the light it throws on the wax is cream
    @mat('shaft')
    def _(h):      # sun in dusty air: av.x across (0..1), av.y along (0 at the window), av.z strength
        a = av(h); x = h.m(SUB, h.m(MUL, a[0], 2.0), 1.0); s = h.m('POWER', h.m('MAXIMUM', h.m(SUB, 1, h.m(MUL, x, x)), 0), 1.6); st = h.noise(h.comb(h.m(MUL, a[0], 7), h.m(ADD, h.m(MUL, a[1], .7), h.m(MUL, a[2], 40))), 1.0, 3, .6); m = h.m(MUL, h.m(MUL, s, h.mr(st, .25, .75, .35, 1)), h.m(MUL, h.mr(a[1], 0, .12), h.mr(a[1], 1.0, .70))); return h.m(MUL, m, h.m(MUL, a[2], .27)), h.n('ShaderNodeEmission', {0: srgb('ffeccb'), 1: 1.5}).outputs[0]
    @mat('mist')
    def _(h): a = av(h); r = h.m('SQRT', h.m(ADD, h.m('POWER', h.m(SUB, a[0], .5), 2), h.m('POWER', h.m(SUB, a[1], .5), 2))); return h.m(MUL, h.m(MUL, h.mr(r, .5, .08), h.mr(h.noise(h.comb(h.m(MUL, a[0], 2), h.m(ADD, a[1], h.m(MUL, a[2], 9))), 2.2, 5, .62), .35, .8)), .10), h.n('ShaderNodeEmission', {0: srgb('e8cfa4'), 1: .55}).outputs[0]
    M['gobo'] = W.mat('gobo', lambda n: n('ShaderNodeBsdfDiffuse', {0: (0, 0, 0, 1)}))
    return M

def to_mesh(W, name, g, M, smooth=38, proto=True, extra=None):
    """Geo -> object. Writes the per-face number as 'rnd' and the masks as 'av'."""
    V, A, d = g.pack(); keys = sorted({m for _, m in d}); ki = {k: i for i, k in enumerate(keys)}; fl, ln, mi, rn = [], [], [], []
    for (k, m), (F, r) in d.items(): fl.append(F.ravel()); ln.append(np.full(len(F), k)); mi.append(np.full(len(F), ki[m])); rn.append(r)
    fl, ln, mi, rn = map(np.concatenate, (fl, ln, mi, rn)); me = bpy.data.meshes.new(f'W{W.k + 1}_{name}'); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype('f4').ravel()); me.loops.add(len(fl)); me.loops.foreach_set('vertex_index', fl.astype('i4')); me.polygons.add(len(ln)); me.polygons.foreach_set('loop_start', np.r_[0, np.cumsum(ln)[:-1]].astype('i4'))
    me.polygons.foreach_set('material_index', mi.astype('i4')); me.attributes.new('rnd', 'FLOAT', 'FACE').data.foreach_set('value', rn.astype('f4')); me.attributes.new('av', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', A.astype('f4').ravel())
    for an, val in (extra or {}).items(): me.attributes.new(an, 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.asarray(val, 'f4').ravel())
    me.update(calc_edges=True)
    if smooth: me.shade_smooth(); (me.set_sharp_from_angle(angle=math.radians(smooth)) if smooth < 180 else None)
    else: me.shade_flat()
    for k in keys: me.materials.append(M[k])
    ob = bpy.data.objects.new(me.name, me); return W.proto(ob) if proto else W.link(ob)
def to_hair(W, name, H_, M, proto=False):
    P, R_, n, sh = H_.pack(); cu = bpy.data.hair_curves.new(f'W{W.k + 1}_{name}'); cu.add_curves(n.tolist()); cu.position_data.foreach_set('vector', P.ravel()); (cu.attributes.get('radius') or cu.attributes.new('radius', 'FLOAT', 'POINT')).data.foreach_set('value', R_); cu.attributes.new('shade', 'FLOAT', 'CURVE').data.foreach_set('value', sh); cu.materials.append(M['hair']); ob = bpy.data.objects.new(cu.name, cu); ob.visible_diffuse = False; return W.proto(ob) if proto else W.link(ob)
