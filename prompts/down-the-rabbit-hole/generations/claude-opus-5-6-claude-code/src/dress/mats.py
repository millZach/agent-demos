"""Materials for Alice's clothes. Heights are real metres fed to one Bump node."""
import bpy
T = '/root/work/alice/tex'


class N:
    def __init__(s, name):
        s.m = bpy.data.materials.new('DRS_' + name); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear(); s.x = 0

    def n(s, kind, inp=None, **kw):
        q = s.t.nodes.new(kind); s.x += 40; q.location = (s.x, 0)
        for k, v in kw.items(): setattr(q, k, v)
        for k, v in (inp or {}).items(): s.set(q.inputs[k], v)
        return q

    def set(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, sock)
        else: sock.default_value = v

    def math(s, op, a, b=0.0, c=None, clamp=False):
        q = s.n('ShaderNodeMath', operation=op, use_clamp=clamp); s.set(q.inputs[0], a); s.set(q.inputs[1], b)
        if c is not None: s.set(q.inputs[2], c)
        return q.outputs[0]

    def add(s, *a):
        r = a[0]
        for b in a[1:]: r = s.math('ADD', r, b)
        return r

    def mul(s, a, b): return s.math('MULTIPLY', a, b)

    def ramp(s, v, a, b, lo=0.0, hi=1.0):
        q = s.n('ShaderNodeMapRange', {'Value': v, 'From Min': a, 'From Max': b, 'To Min': lo, 'To Max': hi}); q.interpolation_type = 'SMOOTHSTEP'; return q.outputs[0]

    def mix(s, f, a, b, mode='MIX'):
        q = s.n('ShaderNodeMix', data_type='RGBA', blend_type=mode); s.set(q.inputs[0], f); s.set(q.inputs[6], a); s.set(q.inputs[7], b); return q.outputs[2]

    def noise(s, vec, scale, detail=3, rough=.55, dist=0.0, out='Fac'):
        q = s.n('ShaderNodeTexNoise', {'Vector': vec, 'Scale': scale, 'Detail': detail, 'Roughness': rough, 'Distortion': dist}); return q.outputs[0 if out == 'Fac' else 1]

    def uv(s, name): return s.n('ShaderNodeUVMap', uv_map=name).outputs[0]

    def scale(s, v, k):
        q = s.n('ShaderNodeVectorMath', operation='MULTIPLY'); s.set(q.inputs[0], v); s.set(q.inputs[1], k); return q.outputs[0]

    def sep(s, v): return s.n('ShaderNodeSeparateXYZ', {0: v}).outputs

    def out(s, sh): s.set(s.n('ShaderNodeOutputMaterial').inputs[0], sh); return s.m


def img(k, path, vec, data=True):
    i = bpy.data.images.load(path, check_existing=True)
    if data: i.colorspace_settings.name = 'Non-Color'
    q = k.n('ShaderNodeTexImage', {'Vector': vec}); q.image = i; q.interpolation = 'Linear'; return q.outputs[0]


def gain(k):
    g = bpy.data.node_groups.get('DRS_blue_gain')
    if not g:
        g = bpy.data.node_groups.new('DRS_blue_gain', 'ShaderNodeTree'); g.interface.new_socket('gain', in_out='OUTPUT', socket_type='NodeSocketFloat'); g.use_fake_user = True
        v = g.nodes.new('ShaderNodeValue'); v.name = v.label = 'gain'; v.outputs[0].default_value = 1.0; o = g.nodes.new('NodeGroupOutput'); g.links.new(v.outputs[0], o.inputs[0])
    q = k.t.nodes.new('ShaderNodeGroup'); q.node_tree = g; return q.outputs[0]


def cloth(name, col, col2, trans, weave=1.0, sidehem=0.0, crease=1.0, stitches=(), hem=None, holes=False, sheen=.18, folds=False, soil=.25, rough=.86, dyed=False, bands=(), thin=0.0, tucks=()):
    """col base colour, col2 the colour where it has faded, trans share of light let through"""
    k = N(name); uv = k.uv('metre'); st = k.sep(k.uv('st')); tile = .2048 if dyed else .128; w3 = k.scale(uv, (1 / tile, 1 / tile, 1))      # 0.4 mm yarns in the dress, 0.25 mm in the white lawn
    wv = k.sep(img(k, T + '/drs_weave/weave.png', w3))
    big = k.noise(uv, 7, 3, .6); mid = k.noise(uv, 38, 4, .6, .6)
    # colour: faded patches, each yarn its own tone, darker gaps between yarns
    c = k.mix(k.ramp(big, .35, .68), col, col2)
    c = k.mix(1.0, c, k.n('ShaderNodeCombineColor', {0: k.ramp(wv[1], 0, 1, .90, 1.08), 1: k.ramp(wv[1], 0, 1, .90, 1.075), 2: k.ramp(wv[1], 0, 1, .885, 1.065)}).outputs[0], 'MULTIPLY')
    if not dyed: c = k.mix(.75, c, k.mix(k.ramp(big, .35, .68), col, col2))      # fine lawn: hardly any contrast between threads
    g = k.ramp(wv[0], .1, .75, .80 if dyed else .965, 1.03 if dyed else 1.004); c = k.mix(1.0, c, k.n('ShaderNodeCombineColor', {0: g, 1: g, 2: g}).outputs[0], 'MULTIPLY')
    # handling grime: faint, cloudy
    d = k.mul(k.ramp(mid, .5, .78), soil * .35); c = k.mix(d, c, GRIME_B if dyed else GRIME_W, 'MIX')
    if hem:
        e = k.mul(k.ramp(st[1], hem - .035, hem, 0, 1), k.ramp(k.noise(uv, 60, 4, .65), .4, .7, .1, .55)); c = k.mix(k.mul(e, soil), c, GRIME_B if dyed else (.33, .25, .16, 1))
    if dyed:       # one knob for the whole dress: node group DRS_blue_gain, node 'gain'
        c = k.scale(c, gain(k)); col = c
    bh = 0.0
    for a, b in bands:      # white cotton tape sewn on
        bm = k.mul(k.ramp(st[1], a - .0003, a + .0003), k.ramp(st[1], b - .0003, b + .0003, 1, 0)); gw = k.n('ShaderNodeCombineColor', {0: k.mul(g, .80), 1: k.mul(g, .775), 2: k.mul(g, .71)}).outputs[0]
        c = k.mix(bm, c, gw); bh = k.add(k.mul(bm, .00035), bh) if bands else 0.0
    # height: yarns, slubs, small creases, ironing folds, stitching
    weave = weave * (.85 if dyed else .42); h = k.mul(wv[0], .000045 * weave)
    h = k.add(h, k.mul(wv[2], .00003 * weave))
    v1 = k.n('ShaderNodeTexNoise', {'Vector': uv, 'Scale': 26, 'Detail': 3, 'Roughness': .5, 'Distortion': 1.1}); r1 = k.math('ABSOLUTE', k.math('SUBTRACT', v1.outputs[0], .5))
    v2 = k.n('ShaderNodeTexNoise', {'Vector': uv, 'Scale': 75, 'Detail': 2, 'Roughness': .5, 'Distortion': 1.6}); r2 = k.math('ABSOLUTE', k.math('SUBTRACT', v2.outputs[0], .5))
    if tucks:
        for z in tucks: h = k.add(h, k.mul(k.ramp(k.math('ABSOLUTE', k.math('SUBTRACT', st[1], z)), .0005, .0042, 1, 0), .0016))
    h = k.add(h, k.mul(k.ramp(r1, 0, .09, 1, 0), .00013 * crease), k.mul(k.ramp(r2, 0, .10, 1, 0), .00005 * crease), k.mul(k.noise(uv, 45, 3, .5), .00022 * crease))
    if bands: h = k.add(h, bh)
    if folds:      # it was kept folded in a drawer
        p = k.sep(uv)
        for a, per, o in ((0, .118, .03), (1, .103, .045)):
            f = k.math('ABSOLUTE', k.math('SUBTRACT', k.math('FRACT', k.add(k.math('DIVIDE', p[a], per), o / per, k.mul(k.noise(uv, 9, 1), .02))), .5))
            h = k.add(h, k.mul(k.ramp(f, 0, .017, 1, 0), .00009))
    if sidehem:     # turned hem down the sides: a small step and a line of stitches
        py = k.sep(uv)[1]; q = k.math('ABSOLUTE', k.math('SUBTRACT', st[0], sidehem - .0011)); m = k.mul(k.ramp(q, .0001, .0004, 1, 0), k.math('LESS_THAN', k.math('FRACT', k.math('DIVIDE', k.add(py, k.sep(uv)[0]), .0022)), .66))
        h = k.add(h, k.mul(k.ramp(st[0], sidehem - .0003, sidehem + .0005, 1, 0), .00032), k.mul(m, -.00020)); c = k.mix(k.mul(m, .22), c, (.45, .41, .35, 1))
    px = k.sep(uv)[0]
    for y0 in stitches:
        a = k.ramp(k.math('ABSOLUTE', k.math('SUBTRACT', st[1], y0)), .0002, .0006, 1, 0); b = k.math('LESS_THAN', k.math('FRACT', k.math('DIVIDE', px, .0026)), .68)
        wide = k.ramp(k.math('ABSOLUTE', k.math('SUBTRACT', st[1], y0)), 0, .0028, 1, 0); m = k.mul(a, b)
        h = k.add(h, k.mul(m, .00022), k.mul(wide, k.mul(k.noise(uv, 330, 1), -.0008)))
    bmp = k.n('ShaderNodeBump', {'Strength': 1.0, 'Distance': 1.0, 'Height': h}).outputs[0]
    pr = k.n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': rough, 'Specular IOR Level': .05 if dyed else .15, 'Sheen Weight': sheen, 'Sheen Roughness': .38 if dyed else .45, 'Sheen Tint': (.05, .22, 1, 1) if dyed else (1, .97, .92, 1), 'Normal': bmp}).outputs[0]
    gt = k.math('POWER', g, 1.0)
    tl = k.n('ShaderNodeBsdfTranslucent', {'Color': c if dyed else k.mix(.35, c, col, 'MULTIPLY'), 'Normal': bmp}).outputs[0]
    sh = k.n('ShaderNodeMixShader', {0: trans, 1: pr, 2: tl}).outputs[0]
    if thin: sh = k.n('ShaderNodeMixShader', {0: k.ramp(wv[0], .12, .55, thin * 2.2, thin * .5), 1: sh, 2: k.n('ShaderNodeBsdfTransparent').outputs[0]}).outputs[0]     # tiny gaps between the threads
    if holes:
        U = st[0]; q = k.math('SUBTRACT', k.math('FRACT', k.add(k.mul(U, 96), 0.0)), .5); hx = k.mul(q, 2.72 / 96)
        def ring(cx, cy, r0):
            dx = k.math('SUBTRACT', k.math('ABSOLUTE', hx), cx); dy = k.math('SUBTRACT', st[1], cy); return k.math('LESS_THAN', k.add(k.mul(dx, dx), k.mul(dy, dy)), r0 * r0)
        H = k.math('MAXIMUM', ring(0, .4425, .0011), k.math('MAXIMUM', ring(.0060, .4380, .0009), ring(0, .4335, .0009)))
        sh = k.n('ShaderNodeMixShader', {0: H, 1: sh, 2: k.n('ShaderNodeBsdfTransparent').outputs[0]}).outputs[0]
    return k.out(sh)


def leather(name, rough, toe=False):
    k = N(name); uv = k.uv('metre'); ob = k.n('ShaderNodeTexCoord').outputs['Object']; pa = k.n('ShaderNodeAttribute', attribute_name='paint').outputs[2]
    vor = k.n('ShaderNodeTexVoronoi', {'Vector': ob, 'Scale': 900}, feature='DISTANCE_TO_EDGE').outputs[0]; grain = k.ramp(vor, 0, .12)
    fine = k.noise(ob, 260, 4, .6); cloud = k.noise(ob, 45, 4, .6)
    scr = k.noise(k.scale(ob, (1, .25, 1)), 420, 3, .6, .8)
    pt = k.n('ShaderNodeNewGeometry').outputs['Pointiness']; edge = k.ramp(pt, .515, .56)
    wear = k.math('MULTIPLY', k.ramp(k.add(k.mul(pa, .42), k.mul(edge, .25), k.mul(k.noise(ob, 120, 5, .7), .75)), .56, .80), 1.0, clamp=True)
    sc = k.mul(k.ramp(scr, .60, .68), k.ramp(cloud, .4, .65, .1, .8))
    c = k.mix(k.ramp(cloud, .35, .7), (.0125, .0088, .0066, 1), (.0195, .0135, .0098, 1)); c = k.mix(k.mul(wear, .22), c, (.050, .033, .022, 1)); c = k.mix(k.mul(sc, .10), c, (.05, .036, .026, 1))
    dust = k.mul(k.ramp(pt, .475, .42), .06); c = k.mix(dust, c, (.11, .09, .07, 1))
    r = k.add(rough, k.mul(cloud, .12), k.mul(wear, .06), k.mul(sc, .04), k.mul(dust, .5))
    h = k.add(k.mul(grain, .00003 if toe else .00006), k.mul(fine, .00012), k.mul(cloud, .0006), k.mul(wear, -.00005), k.mul(sc, -.00004))
    b = k.n('ShaderNodeBump', {'Strength': 1.0, 'Distance': 1.0, 'Height': h}).outputs[0]
    return k.out(k.n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': r, 'Normal': b, 'Specular IOR Level': .42}).outputs[0])


def plain(name, col, rough, bump=.0003, scale=200, metal=0.0, col2=None):
    k = N(name); ob = k.n('ShaderNodeTexCoord').outputs['Object']; n = k.noise(ob, scale, 4, .6)
    c = k.mix(k.ramp(n, .35, .7), col, col2 or tuple(x * .6 for x in col[:3]) + (1,)); b = k.n('ShaderNodeBump', {'Strength': 1.0, 'Distance': 1.0, 'Height': k.mul(n, bump)}).outputs[0]
    return k.out(k.n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': rough, 'Metallic': metal, 'Normal': b}).outputs[0])


def stocking():
    k = N('stocking'); uv = k.uv('metre'); s = k.sep(uv)
    a = k.math('ABSOLUTE', k.math('SINE', k.mul(s[0], 3.14159 / .0013))); r = k.math('SINE', k.mul(s[1], 6.28318 / .0011))
    h = k.add(k.mul(a, .00016), k.mul(r, .00003), k.mul(k.noise(uv, 60, 3), .0009)); b = k.n('ShaderNodeBump', {'Strength': 1.0, 'Distance': 1.0, 'Height': h}).outputs[0]
    c = k.mix(k.ramp(a, 0, .5), (.42, .37, .30, 1), (.72, .67, .58, 1)); c = k.mix(k.mul(k.ramp(k.noise(uv, 25, 4), .5, .8), .25), c, (.45, .36, .26, 1))
    return k.out(k.n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': .9, 'Sheen Weight': .25, 'Specular IOR Level': .2, 'Normal': b}).outputs[0])


BLUE, BLUE2 = (.0060, .0850, .600, 1), (.0120, .118, .680, 1)      # sRGB 28,78,190 and where it has faded
GRIME_W, GRIME_B = (.42, .33, .22, 1), (.012, .030, .110, 1)
WHITE, WHITE2 = (.80, .785, .735, 1), (.85, .838, .795, 1)


FRILLHEM = (.0165, .0245)     # the fine hem line near the edge of the bib frill and of the apron frill


def build():
    m = {}
    m['blue_skirt'] = cloth('blue_skirt', BLUE, BLUE2, .26, 1.0, crease=.30, stitches=(.400,), hem=.430, soil=.4, dyed=True, sheen=.07, bands=((.3685, .3775), (.3860, .3900)))
    m['blue_plain'] = cloth('blue_plain', BLUE, BLUE2, .15, 1.0, crease=.45, soil=.3, dyed=True, sheen=.07)
    m['white_apron'] = cloth('white_apron', WHITE, WHITE2, .36, .9, crease=.45, stitches=(.170,), folds=True, sidehem=.008, thin=.10, sheen=.10, soil=.14)
    m['white_frill'] = cloth('white_frill', WHITE, WHITE2, .38, .9, crease=.3, stitches=FRILLHEM, thin=.07, soil=.08)
    m['white_plain'] = cloth('white_plain', WHITE, WHITE2, .42, .9, crease=.40, soil=.10)
    m['white_band'] = cloth('white_band', WHITE, WHITE2, .20, .9, crease=.40, soil=.10)
    m['white_petti'] = cloth('white_petti', WHITE, WHITE2, .50, .85, crease=.8, holes=True, tucks=(.375, .389, .403), soil=.2)
    m['boot'] = leather('boot', .38); m['toecap'] = leather('toecap', .34, True)
    m['sole'] = plain('sole', (.13, .075, .038, 1), .7, .0006, 160, 0, (.045, .03, .02, 1)); m['lace'] = plain('lace', (.022, .018, .015, 1), .8, .0004, 900)
    m['eyelet'] = plain('eyelet', (.35, .22, .09, 1), .42, .0001, 400, 1.0); m['lining'] = plain('lining', (.30, .22, .14, 1), .9, .0004, 500)
    m['button'] = plain('button', (.74, .71, .64, 1), .50, .00004, 900); m['stocking'] = stocking()
    return m
