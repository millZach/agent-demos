"""Ball 8,192: shared materials. Use: brass(), steel(), glass(), enamel(). Each returns a bpy material (made once, then reused).
All patterns read the vertex attribute "rest" (vector, position in the drum-local frame of the UNBROKEN part, metres) so that
marks stay put when a piece flies. Call set_rest(obj) after building a mesh in its rest place, or write your own.
Other optional float vertex attributes: "wear" 0..1 (1 on outside edges: brighter), "dirt" 0..1 (1 in inside corners: tarnish),
"rim" 0..1 for glass (1 on the narrow side and on break faces: green), "torn" 0..1 for brass/steel (fresh rough metal)."""
import bpy, numpy as np, geo

# ---------------------------------------------------------------- tiny node language
class T:
    def __init__(s, tree): s.t = tree
    def n(s, kind, ins=(), out=0, **props):
        nd = s.t.nodes.new(kind)
        for k, v in props.items(): setattr(nd, k, v)
        for k, v in (ins.items() if isinstance(ins, dict) else enumerate(ins)):
            if v is None: continue
            sock = nd.inputs[k]
            if isinstance(v, S): s.t.links.new(v.s, sock)
            else: sock.default_value = v
        return S(s, nd.outputs[out] if len(nd.outputs) else None, nd)
    def m(s, op, *a, clamp=False): return s.n('ShaderNodeMath', a, operation=op, use_clamp=clamp)
    def v(s, op, *a, out=0): return s.n('ShaderNodeVectorMath', a, out, operation=op)
    def xyz(s, x=0., y=0., z=0.): return s.n('ShaderNodeCombineXYZ', (x, y, z))
    def sep(s, v):
        q = s.n('ShaderNodeSeparateXYZ', (v,)); return [S(s, q.node.outputs[i], q.node) for i in range(3)]
    def attr(s, name, out='Fac', kind='GEOMETRY'): return s.n('ShaderNodeAttribute', out=out, attribute_name=name, attribute_type=kind)
    def step(s, x, a, b): return s.n('ShaderNodeMapRange', (x, a, b, 0., 1.), interpolation_type='SMOOTHSTEP')
    def lin(s, x, a, b, c=0., d=1.): return s.n('ShaderNodeMapRange', (x, a, b, c, d))
    def noise(s, vec, scale, detail=2., rough=.5, out=0, dim='3D', w=None):
        d = {'Vector': vec, 'Scale': scale, 'Detail': detail, 'Roughness': rough}
        if w is not None: d['W'] = w
        return s.n('ShaderNodeTexNoise', d, out, noise_dimensions=dim)
    def mixc(s, f, a, b, mode='MIX'):
        nd = s.t.nodes.new('ShaderNodeMix'); nd.data_type = 'RGBA'; nd.blend_type = mode
        for i, v in ((0, f), (6, a), (7, b)):
            if isinstance(v, S): s.t.links.new(v.s, nd.inputs[i])
            else: nd.inputs[i].default_value = v if i == 0 else (*v[:3], 1.)
        return S(s, nd.outputs[2], nd)
    def bump(s, h, strength, dist, normal=None):
        d = {'Height': h, 'Strength': strength, 'Distance': dist}
        if normal is not None: d['Normal'] = normal
        return s.n('ShaderNodeBump', d)
class S:
    def __init__(s, t, sock, node): s.t, s.s, s.node = t, sock, node
    def o(s, name): return S(s.t, s.node.outputs[name], s.node)
    def __add__(s, b): return s.t.m('ADD', s, b)
    __radd__ = __add__
    def __mul__(s, b): return s.t.m('MULTIPLY', s, b)
    __rmul__ = __mul__
    def __sub__(s, b): return s.t.m('SUBTRACT', s, b)
    def __rsub__(s, b): return s.t.m('SUBTRACT', b, s)
    def __truediv__(s, b): return s.t.m('DIVIDE', s, b)
    def __gt__(s, b): return s.t.m('GREATER_THAN', s, b)
    def __lt__(s, b): return s.t.m('LESS_THAN', s, b)
    def __pow__(s, b): return s.t.m('POWER', s, b)
def _max(a, b): return a.t.m('MAXIMUM', a, b)
def _sat(a): return a.t.m('ADD', a, 0., clamp=True)

def _new(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); return m, T(t)
def _out(t, sh): t.n('ShaderNodeOutputMaterial', {'Surface': sh})
_cache = {}
def _memo(f):
    def g(*a, **k):
        key = (f.__name__, a, tuple(sorted(k.items())))
        m = _cache.get(key)
        try:
            if m is not None and m.name: return m
        except ReferenceError: pass
        _cache[key] = f(*a, **k); return _cache[key]
    g.__doc__ = f.__doc__; g.__name__ = f.__name__; return g

def set_rest(obj, M=None):
    """write attribute "rest" = vertex position (through 4x4 matrix M if given, e.g. object -> drum-local)"""
    me = obj.data; n = len(me.vertices); a = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', a)
    if M is not None:
        M = np.array(M); a = (a.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]).astype(np.float32).ravel()
    at = me.attributes.get('rest') or me.attributes.new('rest', 'FLOAT_VECTOR', 'POINT'); at.data.foreach_set('vector', a)

# ---------------------------------------------------------------- shared dirt patterns; p = position in metres
def _prints(t, p, cell=.045, share=.45, seed=0.):
    """finger marks, 0..1: soft ovals 12 x 17 mm, half filled with skin lines that run in loops, often dragged or half missing. p in metres"""
    P = t.v('ADD', p, (seed, seed * .37, seed * .71)); vor = t.n('ShaderNodeTexVoronoi', {'Vector': P, 'Scale': 1 / cell, 'Randomness': .9}, 'Position')
    d = t.v('SUBTRACT', P, vor); c = t.sep(vor.o('Color'))
    d = t.n('ShaderNodeVectorRotate', {'Vector': d, 'Angle': c[0] * 6.28}, rotation_type='Z_AXIS'); q = t.sep(d); X = q[0]; Y = q[1] + q[2]
    soft = t.noise(P, 210., 3., .6); drag = t.step(c[2], .55, .8)                     # some fingers slid: longer oval, lines wiped out
    ell = t.m('SQRT', X * X * 2.1 + Y * Y * (1. - drag * .68)) + (soft - .5) * .0042
    inside = 1. - t.step(ell, .0040, .0088)
    w1, w2 = t.noise(P, 120., 1.), t.noise(t.v('ADD', P, (3., 1., 2.)), 420., 2.)
    loop = t.m('ABSOLUTE', X + (w1 - .5) * .006) * 1.5 - Y * .9 + (w2 - .5) * .0011 + X * X * 60.     # loops that lean, no closed rings
    ridge = t.step(t.m('SINE', loop * (6.283 / .00050)), -.35, .75); press = t.step(t.noise(P, 260., 3., .6), .36, .62)
    streak = t.noise(t.v('MULTIPLY', d, (1., .05, .05)), 2600., 2.)
    body = ridge * (1. - drag) * .62 + streak * drag * .7 + .26
    return inside * (c[1] < share) * body * (press * .8 + .2)
def _wipes(t, p, seed=0.):
    """broad arcs where a cloth went over the surface, 0..1, with fine streaks along the arc"""
    tot = None
    for k, (cx, cy) in enumerate(((.21, -.16), (-.26, .05))):
        x, y, z = t.sep(p); dx, dy = x - cx, y - cy; r = t.m('SQRT', dx * dx + dy * dy); a = t.m('ARCTAN2', dy, dx)
        fine = t.noise(t.xyz(r, a * .004, seed + k), 900., 3., .65); band = t.noise(t.xyz(r, a * .05, seed + k * 3.), 26., 1.)
        s = t.step(fine, .44, .70) * t.step(band, .50, .66); tot = s if tot is None else _max(tot, s)
    return tot * t.step(t.noise(p, 17., 2.), .40, .60)
def _scratches(t, p, scale=60., amount=.5, seed=0.):
    """thin straight marks in a few directions, 0..1"""
    tot = None
    for k, (ang, ax) in enumerate(((.35, (0, 0, 1)), (1.45, (.2, .1, 1)), (2.5, (-.1, .3, 1)))):
        q = t.n('ShaderNodeVectorRotate', {'Vector': p, 'Axis': ax, 'Angle': ang + seed}, rotation_type='AXIS_ANGLE')
        q = t.v('MULTIPLY', q, (1., .012, 1.)); nz = t.noise(t.v('ADD', q, (k * 3.1 + seed, 0, 0)), scale * 28, 1.)
        line = t.step(nz, .735 - .03 * amount, .77 - .03 * amount); tot = line if tot is None else _max(tot, line)
    return tot * t.step(t.noise(p, scale * .5, 1.), .45, .62)
def _specks(t, p, size=.0011, share=.18):
    vor = t.n('ShaderNodeTexVoronoi', {'Vector': p, 'Scale': 1 / size}, 'Distance'); c = t.sep(vor.o('Color'))
    return (vor < c[1] * .13 + .02) * (c[0] < share)
def _up(t): return t.step(t.sep(t.n('ShaderNodeNewGeometry', out='Normal'))[2], .3, .8)

def _metal(name, col, dark, worn, mode, rough, tarnish):
    m, t = _new(name); p = t.attr('rest', 'Vector'); x, y, z = t.sep(p)
    wear, dirt, torn = t.attr('wear'), t.attr('dirt'), t.attr('torn'); dome = None
    if mode == 'turned':       # lathe marks around the drum axis
        r = t.m('SQRT', x * x + y * y); th = t.m('ARCTAN2', y, x)
        lp = t.xyz(r, z, th * .0011); tang = t.v('NORMALIZE', t.xyz(y * -1., x, 0.))
    elif mode == 'brushed':    # straight grain, mostly level
        lp = t.xyz(x * .02, y * .02, z); tang = None
    elif mode == 'axle':       # turned on its own axle: the housing of the counter. With a straight grain its flat end plate became one white patch when the sun hit it
        yc, zc = y + geo.WHEEL_AXIS_R, z - geo.WHEEL_AXIS_Z; r = t.m('SQRT', yc * yc + zc * zc); th = t.m('ARCTAN2', zc, yc)
        lp = t.xyz(r, x, th * .0011); tang = t.n('ShaderNodeVectorTransform', (t.v('NORMALIZE', t.xyz(0., zc * -1., yc)),), vector_type='VECTOR', convert_from='OBJECT', convert_to='WORLD')
        dome = t.v('NORMALIZE', t.v('ADD', t.n('ShaderNodeNewGeometry', out='Normal'), t.n('ShaderNodeVectorTransform', (t.xyz(0., yc * 11., zc * 11.),), vector_type='VECTOR', convert_from='OBJECT', convert_to='WORLD')))          # shaded as if slightly domed, 10 degrees at the rim: the sun then makes a spot and not a white plate
    else: lp = p; tang = None
    fine = t.noise(lp, 5200., 2., .6); mid = t.noise(lp, 700., 3., .6); wide = t.noise(lp, 95., 2.)
    knob = lambda n, v: (lambda nd: (setattr(nd.node, 'name', n), setattr(nd.node.outputs[0], 'default_value', v), nd)[2])(t.n('ShaderNodeValue'))
    KG, KR, KF = (knob('GROOVE', .15), knob('ROUGH', -.09), knob('FINE', .42)) if 'brass' in name else (knob('GROOVE', .35), knob('ROUGH', -.04), knob('FINE', .65))        # strength of the deep marks, extra roughness, strength of the fine marks. 1, 0, 1 looked like planed wood in close-ups
    groove = t.step(t.noise(t.v('ADD', lp, (.7, .2, .4)), 2300., 1.), .66, .73) * KG        # single deeper tool marks
    cloud = t.noise(p, 38., 4., .6); cloud2 = t.noise(p, 9., 2.)
    pr = _prints(t, p, .046, .30, 1.3); sc = _scratches(t, p, 55., .6, .4)
    age = _sat(t.step(cloud, .50, .78) * tarnish + dirt * (.35 + cloud * .7) + t.step(cloud2, .52, .78) * tarnish * .5 + groove * .22)
    c = t.mixc(age, col, dark); c = t.mixc(pr * .22, c, dark); c = t.mixc(_sat(wear * (.45 + mid)) * .8, c, worn); c = t.mixc(sc * .5, c, worn)
    ro = rough + KR + ((fine - .5) * .16 + (mid - .5) * .14 + (wide - .5) * .10) * KF + age * .20 + pr * .15 - wear * .05 + torn * .25
    ro = t.m('MAXIMUM', ro, .07)
    b = t.bump((fine * .30 + mid * .8) * KF - sc * .7 - groove * .9, .45, .000022, dome)
    if mode != 'plain': b = t.bump(t.noise(p, 45., 1.), .06, .0005, b)      # never perfectly flat
    b = t.bump(t.noise(p, 1500., 3., .7) * torn, 1., .0005, b)
    dust = _sat(_specks(t, p, .0008, .09) * .5 + .025 + t.step(cloud, .45, .8) * .04 + dirt * .10) * _up(t)
    d = {'Base Color': t.mixc(dust * .6, c, (.45, .42, .38)), 'Metallic': 1. - dust * .9, 'Roughness': ro, 'Normal': b, 'Anisotropic': .62 if tang else .0}
    if tang: d['Tangent'] = tang
    _out(t, t.n('ShaderNodeBsdfPrincipled', d)); return m
@_memo
def brass(mode='turned'):
    """mode: turned (marks circle the drum axis), axle (they circle the axle of the counter), brushed, plain"""
    return _metal('M_brass_' + mode, (.87, .70, .43), (.31, .19, .085), (.96, .85, .61), mode, .21, .34)
@_memo
def steel(mode='brushed'):
    return _metal('M_steel_' + mode, (.50, .495, .485), (.17, .145, .12), (.72, .72, .71), mode, .30, .30)

def glass_marks(t, p):
    """grease and dust on glass, the same for the whole and the broken parts -> roughness of the REFLECTION only, thin grey film 0..1, bump normal, dust 0..1"""
    pr = _prints(t, p, .050, .46, 5.); wi = _wipes(t, p, 2.); sc = _scratches(t, p, 22., .1, 1.1) * .35; cl = t.step(t.noise(p, 23., 3.), .45, .75)
    ro = _sat(pr * .30 + wi * .16 + cl * .035 + sc * .3); film = _sat(pr * .030 + wi * .014 + cl * .004 + .002)
    dust = _sat(_specks(t, p, .00085, .06) * .32 + _sat(cl * .010 + .004)) * _up(t)
    return ro, film, t.bump(sc * -1., .3, .00003), dust
ABSORB = (6.2, 3.6, 4.8)       # per metre: 12 mm are almost clear, 200 mm are bottle green
@_memo
def glass():
    """thick clear glass, closed mesh with outward normals. Colour grows with the way through it. attribute rim = 1 on the finely ground narrow sides:
    they catch light like real cut edges. Grease changes reflections only, the view through stays sharp"""
    m, t = _new('M_glass'); p = t.attr('rest', 'Vector'); rim = t.attr('rim'); lp = t.n('ShaderNodeLightPath', out='Is Shadow Ray'); clear = _max(lp, lp.o('Is Diffuse Ray'))
    back = t.n('ShaderNodeNewGeometry', out='Backfacing'); L = lp.o('Ray Length'); ab = [t.m('EXPONENT', L * -k) for k in ABSORB]
    col = t.mixc(back, (1, 1, 1), t.n('ShaderNodeCombineColor', ab)); ro, film, b, dust = glass_marks(t, p); ro = _max(ro * (1. - rim), rim * .10)
    fr = t.n('ShaderNodeFresnel', {'IOR': 1.52, 'Normal': b}); re = t.n('ShaderNodeBsdfRefraction', {'Color': col, 'Roughness': rim * .06, 'IOR': 1.52, 'Normal': b}); gl = t.n('ShaderNodeBsdfAnisotropic', {'Color': col, 'Roughness': ro, 'Normal': b})
    g = t.n('ShaderNodeMixShader', (fr, re, gl))
    edge = t.n('ShaderNodeMixShader', (.6, t.n('ShaderNodeBsdfDiffuse', {'Color': (.25, .37, .315, 1)}), t.n('ShaderNodeBsdfTranslucent', {'Color': (.23, .40, .325, 1)})))
    g = t.n('ShaderNodeMixShader', (rim * .10, g, edge))
    g = t.n('ShaderNodeMixShader', (_sat(film + dust), g, t.n('ShaderNodeBsdfDiffuse', ((.62, .60, .56, 1.),))))
    f = t.n('ShaderNodeLayerWeight', (.5,), 'Facing') ** 4.
    thru = t.n('ShaderNodeBsdfTransparent', (t.mixc(f, (.945, .975, .962), (.40, .56, .48)),))
    _out(t, t.n('ShaderNodeMixShader', (clear, g, thru))); return m

@_memo
def dark_fill():
    """black wax in the engraved digits"""
    m, t = _new('M_dark'); _out(t, t.n('ShaderNodeBsdfPrincipled', {'Base Color': (.012, .011, .010, 1), 'Roughness': .5})); return m

@_memo
def number_brass():
    """brass of the number wheels: attribute sdf = distance to the edge of a digit's groove in mm (negative inside) -> dark fill"""
    m, t = _new('M_number_brass'); p = t.v('ADD', t.attr('rest', 'Vector'), t.xyz(t.n('ShaderNodeObjectInfo', out='Random') * .3)); x, y, z = t.sep(t.attr('rest', 'Vector')); sdf = t.attr('sdf'); wear = t.attr('wear')
    fine = t.noise(t.xyz(x, 0., t.m('ARCTAN2', y, z) * .0005), 5200., 2.); cl = t.noise(p, 150., 3.)
    ink = 1. - t.step(sdf + (t.noise(p, 2500., 2.) - .5) * .10, -.13, -.05)
    halo = (1. - t.step(sdf, 0., .5)) * cl * .7
    c = t.mixc(_sat(t.step(cl, .5, .8) * .4 + halo), (.80, .56, .25), (.27, .145, .055)); c = t.mixc(wear * .6, c, (.95, .76, .43))
    c = t.mixc(ink, c, (.012, .011, .010))
    _out(t, t.n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Metallic': 1. - ink, 'Roughness': .30 + (fine - .5) * .25 + ink * .25 + cl * .08,
        'Normal': t.bump(fine, .3, .00003)})); return m

@_memo
def enamel():
    """balls. Reads INSTANCE attributes: col, pcol (linear colours), wipe, h1, teul (Euler rotation of the scuffs); object space = ball, +Z outer pole"""
    m, t = _new('M_enamel'); I = 'INSTANCER'
    P = t.v('SCALE', t.n('ShaderNodeTexCoord', out='Object'), None, None, 1 / .006); z = t.sep(P)[2]
    inner = 1. - t.step(z, -.004, .0); h, wipe = t.attr('h1', kind=I), t.attr('wipe', kind=I)
    raw = inner * _sat((1. - h) * 1.6)                          # fresh cut face: the same enamel, a little less polished
    q = t.n('ShaderNodeVectorRotate', {'Vector': P, 'Rotation': t.attr('teul', 'Vector', I)}, rotation_type='EULER_XYZ')
    ang = t.m('ARCCOSINE', t.m('MINIMUM', t.m('MAXIMUM', z * -1., -1.), 1.)) / 3.14159      # 0 centre of the cut face, 1 outer pole
    front = wipe * 1.10 - .05 + (t.noise(q, 3., 3.) - .5) * .05 * (wipe * (1. - wipe) * 4.)
    new = _max(1. - t.step(ang - front, -.012, .012), wipe > .999)
    c = t.mixc(new, t.attr('pcol', 'Color', I), t.attr('col', 'Color', I))
    rv = t.attr('rv', kind=I); Q = t.v('ADD', q, t.xyz(rv * 37., rv * 91., rv * 13.))            # every ball has its own marks
    cloud = t.noise(Q, 1.7, 3.); face = t.n('ShaderNodeLayerWeight', (.35,), 'Facing')
    c = t.mixc(1., c, t.n('ShaderNodeCombineColor', [.88 + cloud * .20] * 3), 'MULTIPLY')   # slight depth of colour
    c = t.mixc(face * .30, c, t.mixc(1., c, c, 'MULTIPLY'))
    sc = None                                                                                # fine scratches: 0.05 mm wide, 2 to 7 mm long
    for k, (ax, an) in enumerate((((1, .3, 0), .7), ((.2, 1, .5), 2.1), ((0, .4, 1), 1.2), ((1, 1, .2), 4.))):
        s = t.n('ShaderNodeVectorRotate', {'Vector': Q, 'Axis': ax, 'Angle': an}, rotation_type='AXIS_ANGLE'); s = t.noise(t.v('ADD', t.v('MULTIPLY', s, (1., .035, 1.)), (k * 5., 0., 0.)), 21., 1.)
        s = t.step(s, .665, .705); sc = s if sc is None else _max(sc, s)
    used = 1. - raw; sc = sc * t.step(t.noise(Q, 2.1, 2.), .40, .55) * used                 # a fresh cut has no marks yet
    rubm = t.step(t.noise(Q, 1.5, 6., .68), .555, .66); fib = t.noise(t.v('MULTIPLY', Q, (1., .12, 1.)), 34., 3., .65); rub = rubm * (t.lin(fib, .30, .72) * .75 + .25) * used * .8      # rubbed patches with a grain
    v = t.n('ShaderNodeTexVoronoi', {'Vector': Q, 'Scale': 5.5}, 'Distance'); nick = (1. - t.step(v, .05, .115)) * (t.sep(v.o('Color'))[0] < .30) * used                 # tiny knocks
    c = t.mixc(_sat(sc * .34 + rub * .13 + nick * .22), c, (.80, .77, .72))
    ro = .045 + rv * .060 + cloud * .03 + sc * .30 + rub * .22 + nick * .25 + raw * .10
    b = t.bump(sc * -.5 - nick * 1.2 + rub * fib * .35, .5, .00004)
    _out(t, t.n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': ro, 'IOR': 1.52, 'Normal': b})); return m
def lin(hexcol):
    v = [int(hexcol[i:i + 2], 16) / 255 for i in (0, 2, 4)]; return [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in v]
