"""The Last Minute: the machine that runs time. Axle, brakes, bed, lock bolts, crane. Owner: machine.
build(seg, only=None, lamps=1.0) makes it, pose(t) moves it. only = any of 'axle' 'brakes' 'bed' 'bolts' 'crane'."""
import sys; sys.path.insert(0, '/root/work/lastminute/src')
from stage import *
import timeline as tl

# ================================================================== materials: one metal shader with a history, driven by three painted numbers
# per point: wear (1 = edge that gets touched), oil (1 = greasy), rnd (every separate piece has its own)
class Nodes:
    def __init__(s, name):
        s.mat = bpy.data.materials.new(name); s.mat.use_nodes = True; s.nt = s.mat.node_tree; s.nt.nodes.clear()
    def new(s, t): return s.nt.nodes.new(t)
    def put(s, v, sock):
        if isinstance(v, (int, float)): sock.default_value = v
        elif isinstance(v, tuple): sock.default_value = (*v, 1) if len(v) == 3 and sock.type == 'RGBA' else v
        else: s.nt.links.new(v, sock)
    def m(s, op, *a, clamp=False):
        n = s.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
        for i, v in enumerate(a): s.put(v, n.inputs[i])
        return n.outputs[0]
    def mad(s, a, b, c): return s.m('MULTIPLY_ADD', a, b, c)
    def ss(s, x, a, b, lo=0., hi=1.):
        n = s.new('ShaderNodeMapRange'); n.interpolation_type = 'SMOOTHSTEP'
        for v, k in zip((x, a, b, lo, hi), range(5)): s.put(v, n.inputs[k])
        return n.outputs[0]
    def mix(s, f, a, b):
        n = s.new('ShaderNodeMix'); n.data_type = 'RGBA'; s.put(f, n.inputs[0]); s.put(a, n.inputs[6]); s.put(b, n.inputs[7]); return n.outputs[2]
    def fmix(s, f, a, b):
        n = s.new('ShaderNodeMix'); s.put(f, n.inputs[0]); s.put(a, n.inputs[2]); s.put(b, n.inputs[3]); return n.outputs[0]
    def attr(s, name, kind='GEOMETRY'):
        n = s.new('ShaderNodeAttribute'); n.attribute_name = name; n.attribute_type = kind; return n.outputs['Fac']
    def noise(s, vec, scale=(1, 1, 1), detail=3., rough=.55, off=0.):
        mp = s.new('ShaderNodeMapping'); s.put(vec, mp.inputs[0]); mp.inputs['Scale'].default_value = scale if isinstance(scale, tuple) else (scale,) * 3; mp.inputs['Location'].default_value = (off, off * 1.7, off * .6)
        n = s.new('ShaderNodeTexNoise'); n.noise_dimensions = '3D'; s.nt.links.new(mp.outputs[0], n.inputs['Vector']); n.inputs['Scale'].default_value = 1; n.inputs['Detail'].default_value = detail; n.inputs['Roughness'].default_value = rough; return n.outputs[0]
    def coords(s, inst=False):
        tc = s.new('ShaderNodeTexCoord'); r = s.new('ShaderNodeObjectInfo').outputs['Random'] if inst else s.attr('rnd')
        cx = s.new('ShaderNodeCombineXYZ'); s.nt.links.new(r, cx.inputs[0]); s.nt.links.new(r, cx.inputs[1]); s.nt.links.new(r, cx.inputs[2]); v = s.new('ShaderNodeVectorMath'); v.operation = 'MULTIPLY_ADD'
        s.nt.links.new(cx.outputs[0], v.inputs[0]); v.inputs[1].default_value = (37, 53, 29); s.nt.links.new(tc.outputs['Object'], v.inputs[2]); return tc.outputs['Object'], v.outputs[0], r
    def near(s, d):
        """1 close to the camera, fading beyond d metres: keeps fine bumps from crawling far away"""
        lp = s.new('ShaderNodeLightPath'); return s.m('MINIMUM', 1.0, s.m('DIVIDE', d, s.m('MAXIMUM', lp.outputs['Ray Length'], .01)))
    def out(s, base, metal, rough, height=None, dist=.004, normal=None, emit=None, estr=None, aniso=0, spec=.5):
        p = s.new('ShaderNodeBsdfPrincipled'); s.put(base, p.inputs['Base Color']); s.put(metal, p.inputs['Metallic']); s.put(rough, p.inputs['Roughness']); s.put(spec, p.inputs['Specular IOR Level'])
        if aniso: p.inputs['Anisotropic'].default_value = aniso
        if height is not None:
            b = s.new('ShaderNodeBump'); s.put(height, b.inputs['Height']); b.inputs['Distance'].default_value = dist; s.put(s.near(14.), b.inputs['Strength']); s.nt.links.new(b.outputs[0], p.inputs['Normal'])
        if emit is not None: s.put(emit, p.inputs['Emission Color']); s.put(estr, p.inputs['Emission Strength'])
        o = s.new('ShaderNodeOutputMaterial'); s.nt.links.new(p.outputs[0], o.inputs[0]); return s.mat

def metal(name, coat=(.075, .074, .076), cm=.75, cr=.46, bare=(.44, .425, .40), br=.30, chips=.4, rust=.4, dust=.5, streak=.5, stripes=None, under=None, grain=.35, scrape=None, inst=False, tone=.35, oily=0., grime=.9, wet=0.):
    s = Nodes(name); P, Q, r = s.coords(inst); A = s.noise(Q, .42, 4., .55); B = s.noise(Q, 2.3, 9., .63, 3.1); C = s.noise(Q, 38., 2., .6, 5.7); S = s.noise(Q, (5.5, 5.5, .22), 4., .6, 9.2)
    w = .5 if inst else s.m('MULTIPLY', s.attr('wear'), s.ss(s.noise(Q, .85, 4., .6, 71.), .36, .62, .25, 1.05)); oil = oily if inst else s.attr('oil')
    # chips: the wear attribute decides where, the noise decides the shape
    e = s.m('ADD', s.mad(B, .78, s.mad(A, .22, s.mad(C, .10, -.05))), s.m('MULTIPLY', w, .30)); th = .80 - .24 * chips
    chip = s.ss(e, th, th + .018); halo = s.ss(e, th - .075, th + .01)
    col = coat
    if stripes:
        d = s.new('ShaderNodeVectorMath'); d.operation = 'DOT_PRODUCT'; s.nt.links.new(P, d.inputs[0]); d.inputs[1].default_value = stripes[0]; f = s.m('FRACT', s.m('DIVIDE', s.m('ADD', d.outputs['Value'], 500.), stripes[1])); f = s.m('MULTIPLY', s.ss(f, 0., .012), s.ss(f, .5, .512, 1., 0.)); col = s.mix(f, coat, (.014, .013, .012))
    tn = s.ss(A, .3, .7, 1 - tone, 1 + tone * .55); tn = s.m('MULTIPLY', tn, s.mad(r, .24, .88)); hs = s.new('ShaderNodeHueSaturation'); s.put(col, hs.inputs['Color']); s.put(tn, hs.inputs['Value']); col = hs.outputs[0]
    # dark dribbles and soot run down, rust creeps out from under the chips
    dr = s.m('MULTIPLY', s.ss(S, .5, .72), streak); col = s.mix(s.m('MULTIPLY', dr, .72), col, (.030, .024, .019))
    if under: col = s.mix(s.ss(e, th - .03, th - .012), col, under)
    R = s.noise(Q, 1.1, 7., .66, 17.); rs = s.m('MULTIPLY', s.ss(s.mad(halo, .20, s.mad(S, .25, s.m('MULTIPLY', R, .75))), .60, .74), rust, clamp=True)
    rc = s.mix(s.ss(B, .38, .62), (.050, .018, .008), (.17, .062, .020)); col = s.mix(rs, col, rc)
    bc = s.mix(s.ss(B, .35, .7), tuple(x * .62 for x in bare), bare); bright = s.m('MULTIPLY', chip, s.mad(rs, -.75, 1.)); col = s.mix(bright, col, bc)
    met = s.fmix(bright, s.m('MULTIPLY', cm, s.mad(rs, -1., 1.)), 1.0); ro = s.fmix(bright, s.fmix(rs, s.mad(A, .30, s.mad(C, .16, cr - .23)), .86), s.mad(B, .34, br - .12))
    if scrape:   # long scratches where it slides: scale = noise scale, stretched along the motion
        k = s.ss(s.noise(Q, scrape, 5., .72, 2.2), .40, .62); k = s.m('MULTIPLY', k, .8); col = s.mix(k, col, bare); met = s.fmix(k, met, 1.); ro = s.fmix(k, ro, br)
    # grime sits in every corner
    if grime:
        ao = s.new('ShaderNodeAmbientOcclusion'); ao.samples = 3; ao.inputs['Distance'].default_value = .30; o_ = s.ss(s.mad(B, .55, s.m('SUBTRACT', 1.0, ao.outputs['AO'])), .52, 1.02); o_ = s.m('MULTIPLY', o_, grime); col = s.mix(o_, col, (.017, .0135, .0105)); met = s.m('MULTIPLY', met, s.mad(o_, -.9, 1.)); ro = s.fmix(o_, ro, .62)
    big = s.noise(Q, .16, 5., .65, 44.); col = s.mix(s.m('MULTIPLY', s.ss(big, .46, .66), .55), col, s.mix(.5, col, (.012, .010, .008)))
    # grease and dust
    g = s.ss(s.mad(B, 1.1, s.mad(oil, 1.0, -.55)), .42, .60) if not isinstance(oil, float) else oil; col = s.mix(g, col, s.mix(s.ss(C, .4, .7), (.010, .0085, .007), (.028, .023, .018))); met = s.m('MULTIPLY', met, s.m('SUBTRACT', 1., g)); ro = s.fmix(g, ro, s.mad(R, .5, .06))
    geo = s.new('ShaderNodeNewGeometry'); xyz = s.new('ShaderNodeSeparateXYZ'); s.nt.links.new(geo.outputs['Normal'], xyz.inputs[0]); up = s.ss(xyz.outputs[2], .35, .95)
    if wet: wn = s.m('ADD', s.noise(Q, .42, 1.6, .45, 61.), s.m('ADD', s.mad(B, .10, -.050), s.mad(C, .016, -.008))); flat = s.ss(xyz.outputs[2], .97, .995); damp = s.m('MULTIPLY', s.ss(wn, .44, .585), flat); col = s.mix(s.m('MULTIPLY', damp, .60), col, (.022, .018, .014)); ro = s.fmix(damp, ro, .30)
    du = s.m('MULTIPLY', s.m('MULTIPLY', up, s.ss(s.noise(Q, 1.7, 7., .62, 31.), .30, .66)), dust); du = s.m('MULTIPLY', du, s.mad(damp, -1., 1.)) if wet else du; du = s.m('MULTIPLY', du, s.mad(bright, -.6, 1.)); col = s.mix(du, col, (.135, .118, .098)); met = s.m('MULTIPLY', met, s.m('SUBTRACT', 1., du)); ro = s.fmix(du, ro, .93)
    if wet:
        wt = s.m('MULTIPLY', s.ss(wn, .584, .606), flat); wt = s.m('MULTIPLY', wt, wet); col = s.mix(s.m('MULTIPLY', wt, .45), col, (.012, .011, .010)); ro = s.fmix(wt, ro, s.ss(wn, .600, .66, .11, .03)); met = s.m('MULTIPLY', met, s.m('SUBTRACT', 1., wt)); dry = s.m('SUBTRACT', 1., s.m('MULTIPLY', s.ss(wn, .584, .655, .55, 1.), wt)); C = s.m('MULTIPLY', C, dry); B = s.m('MULTIPLY', B, dry); rs = s.m('MULTIPLY', rs, dry); chip = s.m('MULTIPLY', chip, dry)
    h = s.m('ADD', s.m('MULTIPLY', chip, -.35), s.m('ADD', s.m('MULTIPLY', C, grain), s.m('ADD', s.m('MULTIPLY', B, .55), s.m('MULTIPLY', rs, .3))))
    return s.out(col, met, ro, h, .004, spec=s.fmix(wt, .5, .27) if wet else .5)

def _slide():
    """polished shaft: bright, scored along Y where the bearings run, a film of oil that collects dust in bands"""
    s = Nodes('m_slide'); P, Q, r = s.coords(); k = s.noise(Q, (26., .30, 26.), 6., .7); A = s.noise(Q, .5, 4., .6, 4.); B = s.noise(Q, 3., 7., .65, 8.); w, oil = s.attr('wear'), s.attr('oil')
    col = s.mix(s.ss(k, .34, .66), (.22, .205, .19), (.52, .50, .47)); film = s.ss(s.mad(A, .7, s.mad(B, .5, s.mad(oil, .5, -.1))), .46, .72); col = s.mix(s.m('MULTIPLY', film, .72), col, (.035, .026, .017)); col = s.mix(s.m('MULTIPLY', w, .5), col, (.6, .58, .55))
    return s.out(col, s.mad(film, -.55, 1.), s.mad(k, .26, s.mad(film, -.06, .13)), s.m('ADD', s.m('MULTIPLY', k, .5), s.m('MULTIPLY', B, .3)), .0022)

def _disc():
    s = Nodes('m_disc'); tc = s.new('ShaderNodeTexCoord'); xyz = s.new('ShaderNodeSeparateXYZ'); s.nt.links.new(tc.outputs['Object'], xyz.inputs[0]); X, Y, Z = xyz.outputs
    R = s.m('SQRT', s.m('ADD', s.m('MULTIPLY', X, X), s.m('MULTIPLY', Z, Z))); cx = s.new('ShaderNodeCombineXYZ'); s.put(R, cx.inputs[0]); s.put(Y, cx.inputs[1]); a = s.m('ARCTAN2', X, Z)
    ring = s.noise(cx.outputs[0], (30., .01, .01), 6., .75); wide = s.noise(cx.outputs[0], (4.5, .01, .01), 3., .6, 3.); B = s.noise(tc.outputs['Object'], .75, 5., .62, 1.); F = s.noise(tc.outputs['Object'], 5., 5., .6, 7.)
    track = s.m('MULTIPLY', s.ss(R, 4.42, 4.62), s.ss(R, 6.30, 6.42, 1., 0.)); w = s.attr('wear')
    v = s.new('ShaderNodeValue'); v.name = 'heat'; v.outputs[0].default_value = 0; h = v.outputs[0]
    blue = s.mix(s.ss(s.mad(B, .6, s.m('MULTIPLY', wide, .5)), .42, .66), (.16, .115, .075), (.085, .095, .125)); col = s.mix(track, (.075, .066, .060), s.mix(s.ss(ring, .36, .66), blue, (.40, .375, .345))); col = s.mix(s.m('MULTIPLY', w, .55), col, (.45, .42, .39))
    col = s.mix(s.m('MULTIPLY', s.ss(F, .56, .72), s.mad(track, -.8, .85)), col, (.085, .034, .014))
    # heat: hottest in the middle of the track, uneven, edges cool first
    prof = s.m('MULTIPLY', s.ss(R, 4.35, 5.35), s.ss(R, 5.75, 6.52, 1., 0.)); e = s.m('ADD', s.m('MULTIPLY', prof, s.m('ADD', s.m('MULTIPLY', wide, .55), s.m('ADD', s.m('MULTIPLY', B, .95), s.m('MULTIPLY', ring, .45)))), 0.)
    e = s.m('SUBTRACT', s.m('MULTIPLY', e, s.mad(h, .45, .56)), s.mad(h, -.15, .50)); e = s.m('MULTIPLY', e, s.ss(h, 0., .12), clamp=True)
    hot = s.ss(e, .03, .34); col = s.mix(hot, col, (.030, .024, .021))
    cr = s.new('ShaderNodeValToRGB'); s.put(e, cr.inputs[0]); el = cr.color_ramp.elements; el[0].color = (0, 0, 0, 1); el[1].color = (1., .24, .030, 1); q = el.new(.22); q.color = (.10, .006, .001, 1); q = el.new(.55); q.color = (.55, .075, .008, 1)
    return s.out(col, s.m('MULTIPLY', s.mad(track, .25, .7), s.mad(hot, -.85, 1.)), s.fmix(hot, s.fmix(track, .55, s.mad(ring, .3, .17)), .62), s.m('MULTIPLY', ring, .6), .004, emit=cr.outputs[0], estr=2.3)

def _pan():
    """drip pan: oily steel floor with the stains of dried puddles"""
    s = Nodes('m_pan'); P, Q, r = s.coords(); B = s.noise(Q, 4., 7., .6, 5.); A = s.m('ADD', s.noise(Q, .55, 1.5, .45), s.mad(B, .09, -.045)); wet = s.ss(A, .468, .492); deep = s.ss(A, .48, .56); rim = s.m('MULTIPLY', s.ss(A, .34, .46), s.m('SUBTRACT', 1., wet)); wet = s.m('MULTIPLY', wet, 0.)      # dried up: only the ring of the old puddle is left, no mirror
    col = s.mix(s.ss(B, .38, .64), (.026, .021, .017), (.048, .028, .016)); col = s.mix(rim, col, (.014, .011, .009)); col = s.mix(s.m('MULTIPLY', wet, .6), col, (.010, .009, .008))
    v = s.new('ShaderNodeValue'); v.name = 'shiver'; v.outputs[0].default_value = 0; wv = s.new('ShaderNodeTexWave'); wv.wave_type = 'RINGS'; s.nt.links.new(P, wv.inputs[0]); wv.inputs['Scale'].default_value = 2.2; wv.inputs['Distortion'].default_value = 1.5; ph = s.new('ShaderNodeValue'); ph.name = 'phase'; s.nt.links.new(ph.outputs[0], wv.inputs['Phase Offset'])
    h = s.fmix(wet, s.m('ADD', B, .6), s.m('ADD', s.fmix(deep, s.mad(B, .5, 1.), 1.3), s.m('MULTIPLY', wv.outputs[1], v.outputs[0]))); return s.out(col, s.fmix(wet, .35, 0.), s.fmix(wet, s.mad(rim, -.25, s.mad(B, .4, .38)), s.ss(A, .485, .55, .12, .02)), h, .004, spec=s.fmix(wet, .5, .27))

def _powder():
    s = Nodes('m_powder'); s.mat['nohaze'] = 1; a = s.new('ShaderNodeBsdfDiffuse'); a.inputs[0].default_value = (.20, .180, .160, 1); b = s.new('ShaderNodeBsdfTranslucent'); b.inputs[0].default_value = (.20, .180, .160, 1); m = s.new('ShaderNodeMixShader'); m.inputs[0].default_value = .45; o = s.new('ShaderNodeOutputMaterial')
    for x, q in ((a.outputs[0], m.inputs[1]), (b.outputs[0], m.inputs[2]), (m.outputs[0], o.inputs[0])): s.nt.links.new(x, q)
    return s.mat
def _plain(name, col, rough=.5, metal_=0., bump=.3, scale=30.):
    s = Nodes(name); P, Q, r = s.coords(); n = s.noise(Q, scale, 4., .6); d = s.noise(Q, 2.2, 5., .6, 6.); c = s.mix(s.ss(d, .4, .7), col, tuple(x * .55 + .02 for x in col)); return s.out(c, metal_, s.mad(d, .3, rough - .15), s.m('MULTIPLY', n, bump), .002)

OCHRE = (.34, .185, .040); RED = (.075, .018, .010)
MAT = dict(
    mill=lambda: metal('m_mill', chips=.42, rust=.45, dust=.55),
    dark=lambda: metal('m_dark', (.040, .039, .040), .65, .50, chips=.30, rust=.35, dust=.6),
    cast=lambda: metal('m_cast', (.052, .057, .053), 0., .44, bare=(.27, .26, .24), br=.34, chips=.50, rust=.45, dust=.65, under=RED, grain=.9, streak=.65),
    bedp=lambda: metal('m_bedp', (.056, .059, .057), 0., .50, bare=(.27, .26, .24), br=.36, chips=.46, rust=.62, dust=.75, under=RED, streak=.8, wet=1.),
    ochre=lambda: metal('m_ochre', (.026, .0255, .026), .72, .40, bare=(.36, .345, .32), br=.27, chips=.40, rust=.50, dust=.42, streak=.6, tone=.5, grain=.6),      # the crane: dark steel (the name is old)
    hazard=lambda: metal('m_hazard', (.36, .205, .035), 0., .46, chips=.80, rust=.42, dust=.55, under=RED, stripes=((.707, .707, .707), .42), streak=.85, tone=.5),
    bolt=lambda: metal('m_bolt', (.055, .052, .050), .8, .42, chips=.62, rust=.55, dust=.4, inst=True, oily=.12, grime=0),
    rivet=lambda: metal('m_rivet', (.034, .033, .033), .7, .36, chips=.58, rust=.45, dust=.45, inst=True, grime=0),
    chain=lambda: metal('m_chain', (.070, .062, .056), .7, .50, bare=(.50, .48, .45), br=.24, chips=.60, rust=.75, dust=.35, streak=.2),
    lock=lambda: metal('m_lock', (.10, .097, .094), .9, .40, bare=(.52, .50, .47), br=.24, chips=.62, rust=.25, dust=.4, streak=.35, scrape=(.35, 15., 15.)),
    bright=lambda: metal('m_bright', (.34, .325, .305), 1., .30, bare=(.60, .58, .55), br=.20, chips=.6, rust=.10, dust=.25, streak=.35),
    bronze=lambda: metal('m_bronze', (.24, .125, .045), 1., .42, bare=(.46, .27, .11), br=.26, chips=.6, rust=.0, dust=.4, streak=.7),
    pad=lambda: metal('m_pad', (.050, .042, .036), .15, .72, bare=(.30, .24, .17), br=.45, chips=.50, rust=.2, dust=.35),
    galv=lambda: metal('m_galv', (.27, .275, .28), .85, .44, bare=(.40, .40, .40), br=.34, chips=.3, rust=.28, dust=.5, streak=.5, tone=.5),
    slide=_slide, disc=_disc, pan=_pan, chalk=lambda: _plain('m_grain', (.20, .17, .14), .9), powder=_powder, smoke=lambda: _smoke(),
    rubber=lambda: _plain('m_rubber', (.020, .019, .018), .55), grease=lambda: _plain('m_grease', (.014, .011, .008), .28, bump=1.5, scale=9.),
    red=lambda: _plain('m_red', (.22, .022, .014), .4), cream=lambda: _plain('m_cream', (.50, .43, .30), .42), steelcup=lambda: _plain('m_cup', (.45, .44, .43), .25, 1.),
    glass=lambda: glow('m_glass', (1., .90, .76), 26.), warm=lambda: glow('m_warm', (1., .62, .28), 16.))
def mat(k): return bpy.data.materials.get(getattr(mat, 'names', {}).get(k, '')) or _new(k)
def _new(k):
    m = MAT[k](); mat.names = {**getattr(mat, 'names', {}), k: m.name}; return m

# ================================================================== geometry kit
def rot2(a): return np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
def arc(r, a0, a1, n, c=(0, 0)): a = np.radians(np.linspace(a0, a1, n)); return [(c[0] + r * math.cos(x), c[1] + r * math.sin(x)) for x in a]
def fil(pts, r, n=5):
    """round the corners of a polygon"""
    P = [np.array(p, float) for p in pts]; out = []; r = r if hasattr(r, '__len__') else [r] * len(P)
    for i, p in enumerate(P):
        a, b = P[i - 1] - p, P[(i + 1) % len(P)] - p; la, lb = np.linalg.norm(a), np.linalg.norm(b); a, b = a / la, b / lb; th = math.acos(np.clip(a @ b, -1, 1))
        if r[i] <= 0 or th > math.pi - .12: out.append(tuple(p)); continue
        d = min(r[i] / math.tan(th / 2), .48 * min(la, lb)); rr = d * math.tan(th / 2); c = p + (a + b) / np.linalg.norm(a + b) * rr / math.sin(th / 2); u, v = p + a * d - c, p + b * d - c; w = math.pi - th
        for k in range(n + 1): q = k / n; out.append(tuple(c + (u * math.sin((1 - q) * w) + v * math.sin(q * w)) / math.sin(w)))
    return out
PL = {'XY': Matrix.Identity(4), 'XZ': Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1))), 'YZ': Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))}   # (u, v, thickness) to world
T = lambda x=0, y=0, z=0: Matrix.Translation((x, y, z))
RX, RY, RZ = (lambda ax: (lambda d: Matrix.Rotation(math.radians(d), 4, ax)))('X'), (lambda ax: (lambda d: Matrix.Rotation(math.radians(d), 4, ax)))('Y'), (lambda ax: (lambda d: Matrix.Rotation(math.radians(d), 4, ax)))('Z')
MX = Matrix.Scale(-1, 4, (1, 0, 0)); MY = Matrix.Scale(-1, 4, (0, 1, 0)); I4 = Matrix.Identity(4)

def soft(P, ch, w, closed=True, ang=24.):
    """replace every sharp corner by four points (support, edge, edge, support). returns positions, wear, and what ring() needs"""
    P = np.asarray(P, float); n = len(P); rows = []; run = {}
    if closed:   # rounded corners: an inset deeper than the radius has to end in a sharp corner, or the outline folds over
        d_ = np.roll(P, -1, 0) - P; d_ /= np.linalg.norm(d_, axis=1)[:, None] + 1e-12; b_ = np.roll(d_, 1, 0); tu = np.arctan2(b_[:, 0] * d_[:, 1] - b_[:, 1] * d_[:, 0], np.sum(b_ * d_, 1)); on = (np.abs(tu) > .03) & (np.abs(tu) < math.radians(ang)); el = np.linalg.norm(np.roll(P, -1, 0) - P, axis=1); long = el > 1.8 * np.minimum(np.roll(el, 1), np.roll(el, -1)); cut = [not on[i] or not on[(i + 1) % n] or long[i] for i in range(n)]   # cut[i]: the edge after point i does not belong to an arc
        st = next((i for i in range(n) if cut[i]), None)
        if st is not None:
            i = 1
            while i <= n:
                j = i
                while j < i + n and not cut[(st + j) % n]: j += 1
                q = [(st + k) % n for k in range(i, j + 1)]; tot = tu[q].sum(); i = j + 1
                if len(q) >= 3 and .7 < tot < 2.6:
                    a, b = b_[q[0]], d_[q[-1]]; X = P[q[0]] + a * np.linalg.solve(np.array([a, -b]).T, P[q[-1]] - P[q[0]])[0]; Rr = np.linalg.norm(P[q[0]] - X) * math.tan((math.pi - tot) / 2); na, nb = np.array([-a[1], a[0]]), np.array([-b[1], b[0]])
                    for k in q: run[k] = (X, (na + nb) / max(1 + na @ nb, .25), Rr, q[0])
    for i in range(n):
        p = P[i]
        if not closed and i in (0, n - 1): e = P[1] - P[0] if i == 0 else P[-1] - P[-2]; e = e / np.linalg.norm(e); nn = np.array([-e[1], e[0]]); rows.append((p, 0., p, nn, i, 0)); continue
        a, b = p - P[i - 1], P[(i + 1) % n] - p; la, lb = np.linalg.norm(a), np.linalg.norm(b); a, b = a / la, b / lb; na, nb = np.array([-a[1], a[0]]), np.array([-b[1], b[0]]); mi = (na + nb) / max(1 + na @ nb, .25)
        if a @ b > math.cos(math.radians(ang)): rows.append((p, 0., p, mi, i, 0, None, run.get(i))); continue
        L = min(la, lb); c = min(ch, .22 * L); q = min(ch + w, .42 * L); rows += [(p - a * q, 0., p, mi, i, 1, na), (p - a * c, 1., p, mi, i, 2), (p + b * c, 1., p, mi, i, 2), (p + b * q, 0., p, mi, i, 1, nb)]
    return rows

class Kit:
    """collects many pieces into one mesh with several materials, plus lists of bolts and rivets"""
    def __init__(s, name, c): s.n, s.c = name, c; s.V, s.F, s.K, s.MI, s.A = [], [], [], [], []; s.nv = 0; s.mats = []; s.B = {}; s.r = rng('machine', name)
    def put(s, v, faces, m, wear=0., oil=0., M=I4, rnd=None):
        v = np.asarray(v, float).reshape(-1, 3); M = np.asarray(M); v = v @ M[:3, :3].T + M[:3, 3]; n = len(v)
        if m not in s.mats: s.mats.append(m)
        a = np.empty((n, 3), np.float32); a[:, 0] = wear; a[:, 1] = oil; a[:, 2] = s.r.random() if rnd is None else rnd; s.V.append(v); s.A.append(a)
        if isinstance(faces, np.ndarray): s.F.append((faces + s.nv).ravel()); s.K.append(np.full(len(faces), faces.shape[1], np.int32)); k = len(faces)
        else: s.F.append(np.fromiter((i + s.nv for f in faces for i in f), np.int64)); s.K.append(np.array([len(f) for f in faces], np.int32)); k = len(faces)
        s.MI.append(np.full(k, s.mats.index(m), np.int32)); s.nv += n
    def prism(s, pts, h, m, M=I4, ch=.012, w=.05, pocket=None, oil=0., ang=24., rnd=None):
        """polygon (u, v) pulled along the third axis by h, with chamfered and worn edges. pocket = (inset, depth) sinks both faces like a forging"""
        P = np.asarray(pts, float); A = .5 * np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])
        if A < 0: P = P[::-1]
        c, wv = min(ch, .22 * h), min(w, .26 * h); R = soft(P, ch, w, True, ang); n = len(R); V, W, F = [], [], []
        def ring(d, z, wear, deep):
            """points at inset d, corner points welded; returns the index of each of the n columns"""
            ix = []; last = None
            for r in R:
                if r[5] == 0 and len(r) > 7 and r[7] and d > .85 * r[7][2]: key = (r[7][3], 'r'); q = r[7][0] + r[7][1] * d
                elif r[5] == 0: key = (r[4], 0); q = r[0] + r[3] * d
                elif r[5] == 2 or deep: key = (r[4], 9); q = r[2] + r[3] * d
                else: key = None; q = r[0] + r[6] * d
                if key is None or key != last: V.append((q[0], q[1], z)); W.append(wear);
                ix.append(len(V) - 1); last = key
            return ix
        def band(a, b):
            for j in range(n):
                k = (j + 1) % n; f = [a[j], a[k], b[k], b[j]]; g = [f[i] for i in range(4) if f[i] != f[i - 1]]
                if len(set(g)) >= 3: F.append(g)
        L = []
        for z, ww in ((c, 1.), (c + wv, 0.), (h - c - wv, 0.), (h - c, 1.)):
            b = len(V); V.extend((r[0][0], r[0][1], z) for r in R); W.extend(max(r[1], ww) for r in R); L.append(list(range(b, b + n)))
        for a, b in zip(L, L[1:]): band(a, b)
        for z, side, d in ((0, L[0], 1), (h, L[-1], -1)):
            a = ring(c, z, 1., False); band(side, a); b = ring(c + min(w, .05 if w < .05 else w), z, 0., True); band(a, b)
            if pocket:
                p, dep = pocket; a = ring(p, z, .75, True); band(b, a); b = ring(p + dep * .7, z + d * dep, .0, True); band(a, b); a = ring(p + dep * .7 + .05, z + d * dep, 0., True); band(b, a); b = a
            F.append([i for j, i in enumerate(b) if i != b[j - 1]])
        s.put(V, F, m, W, oil, M, rnd)
    def holed(s, f, u0, u1, h, m, M=I4, hole=(.5, .5, .30, .30), n=9, ch=.014, w=.04, p=3.0):
        """a plate field with one rounded hole. f(u, v) gives the point for u in u0..u1, v in 0..1; hole = (centre u, centre v, half u, half v) as shares"""
        q = np.linspace(0, 1, n, endpoint=False); E = np.concatenate([np.stack([q, 0 * q], 1), np.stack([0 * q + 1, q], 1), np.stack([1 - q, 0 * q + 1], 1), np.stack([0 * q, 1 - q], 1)]); cu, cv, a, b = hole; an = np.arctan2((E[:, 1] - cv) / b, (E[:, 0] - cu) / a); c_, s_ = np.cos(an), np.sin(an)
        H = np.stack([cu + a * np.sign(c_) * np.abs(c_) ** (2 / p), cv + b * np.sign(s_) * np.abs(s_) ** (2 / p)], 1); C = np.array([cu, cv]); mp = lambda P: np.array([f(u0 + (u1 - u0) * x[0], x[1]) for x in P]); O, I = mp(E), mp(H); cc = np.array(f(u0 + (u1 - u0) * cu, cv)); d = I - cc; L = np.linalg.norm(d, axis=1)[:, None]; d = d / L; N = len(E); V, W = [], []
        for P, z, ww in ((O, 0, 0), (I + d * (ch + w), 0, 0), (I + d * ch, 0, 1), (I, ch, 1), (I, ch + w, .1), (I, h - ch - w, .1), (I, h - ch, 1), (I + d * ch, h, 1), (I + d * (ch + w), h, 0), (O, h, 0)): V += [(x[0], x[1], z) for x in P]; W += [ww] * N
        i, j = np.arange(9)[:, None], np.arange(N)[None]; j2 = (j + 1) % N; s.put(V, np.stack([i * N + j, i * N + j2, (i + 1) * N + j2, (i + 1) * N + j], -1).reshape(-1, 4), m, W, 0., M)
    def box(s, sx, sy, sz, c, m, M=I4, ch=.012, w=.05, pocket=None, oil=0., rnd=None):
        s.prism([(-sx / 2, -sy / 2), (sx / 2, -sy / 2), (sx / 2, sy / 2), (-sx / 2, sy / 2)], sz, m, M @ T(c[0], c[1], c[2] - sz / 2), ch, w, pocket, oil, rnd=rnd)
    def slab(s, plane, pts, at, h, m, M=I4, **k):
        """prism drawn in a plane ('XY' 'XZ' 'YZ'), starting at 'at' on the third axis"""
        s.prism(pts, h, m, M @ PL[plane] @ T(0, 0, at), **k)
    def lathe(s, prof, m, M=I4, axis='Y', seg=64, ch=.012, w=.05, closed=False, oil=0., ang=24., rnd=None):
        """profile [(r, h)] turned round an axis"""
        R = soft(prof, ch, w, closed, ang); v, f = revolve([r[0] for r in R], seg, axis, closed); s.put(v, f, m, np.repeat([r[1] for r in R], seg), oil, M, rnd)
    def rod(s, a, b, r, m, M=I4, seg=20, ch=.008, w=.02, oil=0.):
        a, b = Vector(a), Vector(b); L = (b - a).length; s.lathe([(1e-3, 0), (r, 0), (r, L), (1e-3, L)], m, M @ T(*a) @ (b - a).to_track_quat('Z', 'Y').to_matrix().to_4x4(), 'Z', seg, ch, w, oil=oil)
    def tube(s, path, r, m, M=I4, seg=8, wear=0., oil=0., closed=False, rad=None):
        P = np.asarray(path, float); n = len(P); t = np.gradient(P, axis=0) if not closed else np.roll(P, -1, 0) - np.roll(P, 1, 0); t /= np.linalg.norm(t, axis=1)[:, None]; u = np.cross(t[0], (0, 0, 1) if abs(t[0][2]) < .9 else (1, 0, 0)); u /= np.linalg.norm(u); a = np.arange(seg) * 2 * math.pi / seg; V = np.empty((n, seg, 3))
        for i in range(n): u = u - t[i] * (u @ t[i]); u /= np.linalg.norm(u); q = np.cross(t[i], u); V[i] = P[i] + (r if rad is None else rad[i]) * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * q)
        k = n if closed else n - 1; i, j = np.arange(k)[:, None], np.arange(seg)[None]; i2, j2 = (i + 1) % n, (j + 1) % seg; F = np.stack([i * seg + j, i * seg + j2, i2 * seg + j2, i2 * seg + j], -1).reshape(-1, 4); s.put(V.reshape(-1, 3), F, m, wear, oil, M)
    def pipe(s, pts, r, m, M=I4, bend=None, seg=10, **k):
        """pipe through points with rounded elbows"""
        P = [np.array(p, float) for p in pts]; o = [P[0]]; bend = bend or r * 3
        for i in range(1, len(P) - 1):
            a, b = P[i - 1] - P[i], P[i + 1] - P[i]; la, lb = np.linalg.norm(a), np.linalg.norm(b); d = min(bend, .45 * la, .45 * lb); A, B = P[i] + a / la * d, P[i] + b / lb * d
            for q in np.linspace(0, 1, 6): o.append((1 - q) ** 2 * A + 2 * q * (1 - q) * P[i] + q * q * B)
        o.append(P[-1]); s.tube(o, r, m, M, seg, **k)
    def hose(s, a, b, sag, r, m='rubber', M=I4, n=22, side=(0, 0, 0)):
        a, b = np.array(a, float), np.array(b, float); q = np.linspace(0, 1, n)[:, None]; s.tube(a + (b - a) * q + np.array([side[0], side[1], side[2] - sag]) * 4 * q * (1 - q), r, m, M, 8)
    def weld(s, path, r=.014, M=I4, m='mill', step=.03):
        P = np.asarray(path, float); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); n = max(int(d[-1] / step), 2); x = np.linspace(0, d[-1], n); Q = np.stack([np.interp(x, d, P[:, i]) for i in range(3)], 1); s.tube(Q, r, m, M, 6, .25, rad=r * (1 + .22 * np.where(np.arange(n) % 2, 1, -1) + s.r.normal(0, .10, n)))
    def bolt(s, p, d, size=.05, kind='bolt', M=I4):
        p = M @ Vector(p); d = (M.to_3x3() @ Vector(d)).normalized(); q = d.to_track_quat('Z', 'Y') @ Quaternion((0, 0, 1), s.r.random() * 6.28); s.B.setdefault(kind, []).append(np.asarray(Matrix.LocRotScale(p, q, Vector((size,) * 3))))
    def ringbolts(s, r, n, h, d, size, M=I4, a0=0., kind='bolt', axis='Y'):
        for i in range(n):
            a = math.radians(a0 + i * 360 / n); c, q = r * math.cos(a), r * math.sin(a); s.bolt({'Y': (c, h, q), 'Z': (c, q, h), 'X': (h, c, q)}[axis], {'Y': (0, d, 0), 'Z': (0, 0, d), 'X': (d, 0, 0)}[axis], size, kind, M)
    def done(s, parent=None, bend=None, move=False):
        """make the object. bend: function (n, 3) array to z offset for bend = 1, kept as a shape key"""
        out = []
        if s.nv:
            me = bpy.data.meshes.new(s.n); V = np.concatenate(s.V).astype(np.float32); li = np.concatenate(s.F).astype(np.int32); k = np.concatenate(s.K); A = np.concatenate(s.A)
            me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel()); me.loops.add(len(li)); me.loops.foreach_set('vertex_index', li); me.polygons.add(len(k)); me.polygons.foreach_set('loop_start', np.concatenate([[0], np.cumsum(k)[:-1]]).astype(np.int32)); me.polygons.foreach_set('material_index', np.concatenate(s.MI)); me.polygons.foreach_set('use_smooth', np.ones(len(k), bool))
            for i, nm in enumerate(('wear', 'oil', 'rnd')): a = me.attributes.new(nm, 'FLOAT', 'POINT'); a.data.foreach_set('value', A[:, i].copy())
            me.update(calc_edges=True);
            for m in s.mats: me.materials.append(mat(m))
            o = add(s.n, me, s.c); out.append(o); STAT[s.n] = len(V)
            if move: dyn(o)
        for kind, M in s.B.items(): o = scatter(f'{s.n}_{kind}', fastener(kind), M, s.c); o.data.update(); out.append(o)
        for o in out:
            if bend:
                n = len(o.data.vertices); co = np.empty(n * 3, np.float32); o.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3); o.shape_key_add(name='Basis'); kb = o.shape_key_add(name='bend'); co[:, 2] += bend(co); kb.data.foreach_set('co', co.ravel()); kb.slider_min = -5; kb.slider_max = 5; BEND.append(kb); dynval(o.data.shape_keys, 'key_blocks["bend"].value')
        for o in (out[1:] if move and out and s.nv else out):
            if move and s.nv: o.parent = out[0]
            elif parent: o.parent = parent
        if move and parent and out: out[0].parent = parent
        return out[0] if out else None

STAT, BEND, SRC = {}, [], {}
def fastener(kind):
    """hex bolt with washer, or rivet: size 1 = 1 m across, standing on z = 0"""
    o = SRC.get(kind)
    try:
        if o and o.name: return o
    except ReferenceError: pass
    c = coll('machine_src'); k = Kit('src_' + kind, c); h = [(.5 / math.cos(math.pi / 6) * math.cos(a), .5 / math.cos(math.pi / 6) * math.sin(a)) for a in np.arange(6) * math.pi / 3]
    if kind == 'bolt': k.lathe([(.01, 0), (.74, 0), (.74, .13), (.01, .13)], 'bolt', axis='Z', seg=20, ch=.03, w=.05); k.prism(h, .62, 'bolt', T(0, 0, .12), ch=.05, w=.08); k.lathe([(.01, .7), (.30, .7), (.30, 1.0), (.01, 1.0)], 'bolt', axis='Z', seg=14, ch=.05, w=.04)
    else: k.lathe([(.5, 0), (.49, .10), (.42, .24), (.30, .33), (.15, .375), (.001, .385)], 'rivet' if kind == 'rivet' else 'bolt', axis='Z', seg=12, ang=80)
    o = k.done(); o.hide_render = True; SRC[kind] = o; return o
def empty(name, c, parent=None): o = add(name, None, c); o.parent = parent; dyn(o); return o

# ================================================================== small things that say people work here
def flood(k, c, pos, aim, watt, parent, size=.42, color=(1., .93, .82), angle=95, name='flood', glass='glass'):
    """work lamp: finned housing, wire guard, yoke, and a real light just in front of the glass"""
    pos, aim = Vector(pos), Vector(aim); M = T(*pos) @ (aim - pos).to_track_quat('-Z', 'Y').to_matrix().to_4x4(); a, b = size / 2, size * .36
    k.prism(fil([(-a, -b), (a, -b), (a, b), (-a, b)], .03, 3), .13, 'dark', M @ T(0, 0, -.02), ch=.008, w=.02)
    for i in range(7): k.box(.012, b * 1.8, .10, (-a * .8 + i * a * 1.6 / 6, 0, .15), 'dark', M, ch=.002, w=.004)
    k.prism([(-a * .86, -b * .82), (a * .86, -b * .82), (a * .86, b * .82), (-a * .86, b * .82)], .012, glass, M @ T(0, 0, -.034), ch=.002, w=.003)
    for i in range(4): x = -a * .7 + i * a * 1.4 / 3; k.tube([(x, -b, -.02), (x, -b, -.075), (x, b, -.075), (x, b, -.02)], .004, 'galv', M, 5)
    for sg in (-1, 1): k.box(.02, .05, .30, (sg * (a + .02), 0, .13), 'galv', M, ch=.003, w=.008); k.bolt((sg * (a + .03), 0, .05), (sg, 0, 0), .035, M=M)
    k.box(size + .06, .05, .02, (0, 0, .28), 'galv', M, ch=.003, w=.008)
    if watt: L = lamp(name, c, M @ Vector((0, 0, -.10)), 'SPOT', aim, watt, .09 * size / .42, color, angle, .55); L.parent = parent; return L
def ladder(k, x, y, z0, z1, M=I4, w=.42, cage=True, out=(0, -1)):
    """vertical ladder at x, y; out = direction of the climber's back"""
    n = Vector((out[0], out[1], 0)); u = Vector((-out[1], out[0], 0)) * w / 2; b = Vector((x, y, 0))
    for sg in (-1, 1): p = b + u * sg; k.tube([(p.x, p.y, z0), (p.x, p.y, z1)], .022, 'galv', M, 6)
    for i in range(int((z1 - z0) / .28)): z = z0 + .2 + i * .28; p, q = b - u, b + u; k.tube([(p.x, p.y, z), (q.x, q.y, z)], .013, 'galv', M, 5, wear=.6)
    if cage and z1 - z0 > 3.2:
        A = [math.radians(d) for d in np.linspace(-80, 260, 15)]; f = lambda a, z: tuple(b + n * (.34 + .36 * math.sin(a)) + u / (w / 2) * .36 * math.cos(a) + Vector((0, 0, z)))
        for z in np.arange(z0 + 2.3, z1 + .1, .75): k.tube([f(a, z) for a in A], .012, 'galv', M, 5)
        for a in A[2:-2:2]: k.tube([f(a, z0 + 2.3), f(a, z1)], .009, 'galv', M, 4)
def rail(k, pts, M=I4, post=1.5, toe=True, h=1.1):
    """handrail along points at floor height"""
    P = np.asarray(pts, float); up = np.array([0, 0, 1.])
    for z, r in ((h, .024), (h * .52, .018)): k.tube(np.concatenate([[P[0]], P[1:]]) + up * z, r, 'galv', M, 7, wear=.35 if z == h else 0)
    for a, b in zip(P, P[1:]):
        L = np.linalg.norm(b - a); n = max(int(round(L / post)), 1)
        for i in range(n + 1): p = a + (b - a) * i / n; k.tube([p, p + up * h], .022, 'galv', M, 7); k.box(.10, .10, .012, tuple(p + up * .006), 'galv', M, ch=.002, w=.006)
        if toe: d = (b - a) / L; q = np.array([-d[1], d[0], 0]) * .006; k.put([a + q, b + q, b + q + up * .12, a + q + up * .12, a - q, b - q, b - q + up * .12, a - q + up * .12], [(0, 1, 2, 3), (4, 5, 6, 7), (3, 2, 6, 7)], 'galv', M=M)
def hatch(k, M, w=.78, h=1.6):
    """a door a person fits through, in the local XY plane, facing +Z"""
    k.prism(fil([(-w / 2 - .1, -h / 2 - .1), (w / 2 + .1, -h / 2 - .1), (w / 2 + .1, h / 2 + .1), (-w / 2 - .1, h / 2 + .1)], .24, 5), .05, 'mill', M, ch=.008, w=.025); k.prism(fil([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], .19, 5), .045, 'cast', M @ T(0, 0, .05), ch=.012, w=.03, pocket=(.09, .012))
    for y in (-h * .3, h * .3): k.box(.16, .11, .05, (-w / 2 - .02, y, .09), 'mill', M, ch=.006, w=.015); k.rod((-w / 2 - .06, y - .09, .11), (-w / 2 - .06, y + .09, .11), .024, 'bright', M, 10)
    k.tube([(.15 * math.cos(a), .15 * math.sin(a), .19) for a in np.arange(20) * math.pi / 10], .014, 'red', M, 6, wear=.5, closed=True); k.rod((0, 0, .05), (0, 0, .20), .022, 'bright', M, 10)
    for a in (0, 120, 240): c = math.radians(a); k.tube([(0, 0, .185), (.15 * math.cos(c), .15 * math.sin(c), .19)], .009, 'red', M, 5)
    for i in range(16): a = i * math.pi / 8; k.bolt(((w / 2 + .055) * math.copysign(abs(math.cos(a)) ** .5, math.cos(a)), (h / 2 + .055) * math.copysign(abs(math.sin(a)) ** .5, math.sin(a)), .05), (0, 0, 1), .032, M=M)

# ================================================================== the crane
BX, BZ0, PITCH, NL = .64, 3.3, .58, 118
PIV = Vector((1.30, 0, 2.99)); CYA = Vector((1.72, 0, 4.42)); CYB = Vector((3.56, 0, 1.02)); OPEN = 29.; STOP, SLUG, NS = Vector((2.45, -1.30, 4.74)), Vector((3.60, -.71, .42)), 8; ATT = [(sx * .64, y) for y in (4.0, 16.0) for sx in (-1, 1)]; ZTOP = 48.
def beam_top(y): k = abs((y - 10) / 9.2); return 5.1 - .66 * max(0, (k - .30) / .70) ** 1.7
def sagshape(co): return -np.clip(1 - ((co[:, 1] - 10) / 9.) ** 2, -.4, 1)

def crane(c):
    root = empty('crane', c); G['crane'] = root; k = Kit('beam', c); ys = np.linspace(1, 19, 37); top = [(y, beam_top(y)) for y in ys]; t = 'ochre'
    for sx in (-1, 1):   # web plates in three lengths with splices, angles, flanges
        for a, b in ((1.02, 6.98), (7.0, 12.98), (13.0, 18.98)):
            yy = np.linspace(a, b, 13); k.slab('YZ', [(a, 3.40), (b, 3.40)] + [(y, beam_top(y) - .10) for y in yy[::-1]], sx * BX - .022, .044, t, ch=.006, w=.03)
        for ya in (6.99, 12.99):
            k.slab('YZ', [(ya - .34, 3.60), (ya + .34, 3.60), (ya + .34, beam_top(ya) - .30), (ya - .34, beam_top(ya) - .30)], sx * (BX + .032) - .012, .024, t, ch=.005, w=.02)
            for i in range(9):
                for d in (-.27, -.12, .12, .27): k.bolt((sx * (BX + .044), ya + d, 3.68 + i * (beam_top(ya) - 4.06) / 8), (sx, 0, 0), .058, 'rivet')
        o = sx * (BX + .022); L = [(0, 0), (.17, 0), (.17, .026), (.03, .026), (.026, .03), (.026, .17), (0, .17)]
        k.slab('XZ', [(o + sx * u, 3.415 + v) for u, v in L], 1.02, 17.96, t, ch=.005, w=.02)
        k.slab('YZ', [(y, z - .105) for y, z in top] + [(y, z - .275) for y, z in top[::-1]], o + sx * .013 - .013, .026, t, ch=.005, w=.02); k.slab('YZ', [(y, z - .100) for y, z in top] + [(y, z - .126) for y, z in top[::-1]], o + sx * .1 - .085, .17, t, ch=.005, w=.02)
        for y in np.arange(1.12, 18.95, .152): k.bolt((o + sx * .026, y, 3.53), (sx, 0, 0), .058, 'rivet'); k.bolt((o + sx * .026, y, beam_top(y) - .225), (sx, 0, 0), .058, 'rivet'); k.bolt((o + sx * .10, y, 3.295), (0, 0, -1), .056, 'rivet')
        for i, y in enumerate(np.arange(1.75, 18.6, 1.05)):   # web stiffeners: a rib and its outer flange
            if min(abs(y - q) for q in (6.99, 12.99)) < .4: continue
            zt = beam_top(y) - .13; k.slab('XZ', [(o, 3.45), (o + sx * .24, 3.45), (o + sx * .19, 3.75), (o + sx * .19, zt - .3), (o + sx * .24, zt), (o, zt)], y - .014, .028, t, ch=.005, w=.018); k.slab('XZ', [(o + sx * .185, 3.75), (o + sx * .21, 3.75), (o + sx * .21, zt - .3), (o + sx * .185, zt - .3)], y - .08, .16, t, ch=.005, w=.018)
            for z in np.arange(3.72, zt - .15, .2): k.bolt((o + sx * .002, y + .05, z), (sx, 0, 0), .05, 'rivet')
    for h, th, a, b, wd in ((3.415, .055, 1., 19., 1.90), (3.36, .05, 2.6, 17.4, 1.80)): k.box(wd, b - a, th, (0, (a + b) / 2, h - th / 2), t, ch=.008, w=.035)
    for th, a, b, wd in ((.0, 0, 37, 1.78), (.045, 6, 31, 1.66)): k.slab('YZ', [(y, z - .10 + th) for y, z in top[a:b]] + [(y, z - .055 + th) for y, z in top[a:b][::-1]], -wd / 2, wd, t, ch=.008, w=.035)
    teeth = []   # rack under the beam: the claw carriages climb along it
    for i in range(122): y = 1.6 + i * .138; teeth += [(y, 3.255), (y + .035, 3.195), (y + .069, 3.195), (y + .104, 3.255)]
    k.slab('YZ', [(1.5, 3.31)] + teeth + [(18.45, 3.31)], -.14, .28, 'bright', ch=.004, w=.008, oil=.55, ang=30)
    for sx in (-1, 1): k.box(.09, 17.6, .06, (sx * .80, 10, 3.34), 'bright', ch=.01, w=.02, oil=.3)
    for y, d in ((1.0, -1), (19.0, 1)):   # end plates with buffers and hazard paint
        z = beam_top(y); k.slab('XZ', fil([(-.98, 3.27), (.98, 3.27), (.92, z - .02), (-.92, z - .02)], .10), y - (.09 if d < 0 else 0), .09, 'hazard', ch=.014, w=.05); f = y + d * .09
        for sx in (-1, 1):
            k.lathe([(1e-3, 0), (.17, 0), (.17, .05), (.11, .06), (.11, .20), (.19, .22), (.20, .30), (.15, .345), (1e-3, .35)], 'dark', T(sx * .55, f, 3.80) @ (I4 if d > 0 else MY), 'Y', 28)
            for i in range(5): k.bolt((sx * .86, f, 3.4 + i * (z - 3.62) / 4), (0, d, 0), .062)
        for i in range(6): k.bolt((-.68 + i * .272, f, 3.37), (0, d, 0), .062); k.bolt((-.62 + i * .248, f, z - .13), (0, d, 0), .062)
    for ax, ay in ATT:   # lifting lugs with a pin through the last chain link
        z = beam_top(ay) + .01
        for d in (-.15, .15): k.slab('XZ', [(ax - .30, z - .08), (ax + .30, z - .08), (ax + .24, z + .20)] + arc(.19, 20, 160, 9, (ax, z + .42)) + [(ax - .24, z + .20)], ay + d - .035, .07, 'mill', ch=.012, w=.04)
        k.rod((ax, ay - .27, z + .42), (ax, ay + .27, z + .42), .085, 'bright', seg=24, oil=.3); k.box(.62, .55, .05, (ax, ay, z + .0), 'mill', ch=.01, w=.03)
        for u in (-.25, .25):
            for v in (-.22, .22): k.bolt((ax + u, ay + v, z + .02), (0, 0, 1), .06)
        for d in (-1, 1): k.weld([(ax - .29, ay + d * .19, z + .03), (ax + .29, ay + d * .19, z + .03)], .018)
    # hydraulic pack, pipes and cables on the left web, walkway rail on top
    k.box(.42, 1.5, .72, (-1.14, 10.0, 4.12), 'cast', ch=.02, w=.05, pocket=(.09, .015)); k.lathe([(1e-3, 0), (.19, 0), (.19, .62), (.13, .70), (1e-3, .70)], 'dark', T(-1.14, 11.0, 4.02), 'Y', 28)
    for i in range(12): a = i * math.pi / 6; k.box(.012, .46, .05, (-1.14 + .205 * math.cos(a), 11.34, 4.02 + .205 * math.sin(a)), 'dark', ch=.002, w=.004)
    for i, (x, z, r) in enumerate(((-.90, 3.62, .032), (-.98, 3.62, .032), (-.90, 3.72, .022), (.92, 3.64, .04))):
        k.tube([(x, 1.4, z), (x, 18.6, z)], r, 'dark' if i < 3 else 'galv', seg=9)
        for y in np.arange(1.9, 18.6, 1.05): k.box(.20 if i != 3 else .13, .05, .012, (x if i else -.94, y + .3, z - r - .006), 'galv', ch=.002, w=.008) if i in (0, 3) else None
    rail(k, [(-.80, 1.15, beam_top(1.15) - .04)] + [(-.80, y, beam_top(y) - .04) for y in (3, 7, 13, 17)] + [(-.80, 18.85, beam_top(18.85) - .04)], toe=False)
    ladder(k, -1.12, 14.6, 3.5, 5.9, cage=False, out=(-1, 0))
    # work lamps: one reaches out in front of the drum and rakes its face, the others light its back
    for dy, dz in ((-.12, 4.92), (.22, 4.92), (.05, 5.22)): k.tube([(-3.5, dy, dz), (3.5, dy, dz)], .035, 'galv', seg=10, wear=.2)
    for i in range(14):
        x = -3.5 + i * .5; q = ((-.12, 4.92), (.05, 5.22), (.22, 4.92)); [k.tube([(x, q[j][0], q[j][1]), (x + .5 * (i < 13), q[(j + 1) % 3][0], q[(j + 1) % 3][1])], .014, 'galv', seg=6) for j in range(3)]
    for sx in (-1, 1):
        k.slab('YZ', fil([(1.6, 4.55), (1.6, 4.95), (.3, 5.02), (-.2, 5.02), (-.2, 4.86), (.35, 4.80), (1.0, 4.30)], .05, 3), sx * .80 - .02, .04, 'ochre', ch=.006, w=.02); k.tube([(sx * .8, 1.2, beam_top(1.2)), (sx * 2.6, .1, 5.0)], .022, 'galv')
    k.hose((-1.2, 1.6, 4.4), (-2.6, .2, 4.95), .5, .016); k.hose((-1.2, 1.7, 4.4), (.9, .2, 5.0), .35, .016)
    for x, y, z, ax, ay, az, w, a, col in LAMPS:
        if y < 1: k.tube([(x, .05, 4.93), (x, y, 4.93), (x, y, z + .3)] if y < -.3 else [(x, .05, 4.93), (x, y, z + .3)], .026, 'galv'); 
        elif abs(x) > 2: [k.tube([(math.copysign(.9, x), y + e, e2), (x, y, z + .30)], .028, 'galv') for e, e2 in ((-.5, 4.9), (.5, 4.9), (0, 3.75))]
        else: k.pipe([(math.copysign(.9, x), y, 3.72), (x, y, 3.80), (x, y, z + .3)], .03, 'galv', bend=.1)
        L_ = flood(k, c, (x, y, z), (ax, ay, az), w * GAIN[0], root, name='beamlamp', angle=a, color=col, size=.5)
        if w > 5000: G['key'] = dyn(L_); dynval(L_.data, 'energy'); G['key_w'] = None
    k.done(root, sagshape)
    # claws
    for nm, y0 in (('claw_f', tl.CLAW[0]), ('claw_r', tl.CLAW[1])):
        r = empty(nm, c, root); r.location = (0, y0, 0); G[nm] = r; k = Kit(nm, c); half = [(0, 2.66), (.72, 2.66), (1.20, 2.62), (1.66, 2.80), (1.80, 3.2), (1.96, 4.2), (1.90, 4.60), (1.62, 4.70), (1.42, 4.45), (1.20, 3.60), (1.10, 3.18), (0, 3.18)]
        for y in (-.66, .54):
            for g in (I4, MX): k.slab('XZ', fil(half, [0, .1, .2, .3, .3, .3, .12, .12, .2, .2, .12, 0], 4), y, .12, 'ochre', g, ch=.018, w=.05, pocket=(.12, .02))
        for sx in (-1, 1):
            k.box(.50, 1.06, .34, (sx * .42, 0, 2.93), 'cast', ch=.02, w=.05); k.rod((sx * PIV.x, -.80, PIV.z), (sx * PIV.x, .80, PIV.z), .13, 'bright', seg=32, oil=.4); k.rod((sx * CYA.x, -.72, CYA.z), (sx * CYA.x, .72, CYA.z), .075, 'bright', seg=24, oil=.3)
            for d in (-1, 1):
                k.lathe([(.12, 0), (.235, 0), (.235, .05), (.12, .05)], 'mill', T(sx * PIV.x, d * .66 - (.05 if d < 0 else 0), PIV.z), 'Y', 32, closed=True); k.box(.36, .022, .11, (sx * PIV.x, d * .785, PIV.z), 'mill', ch=.005, w=.015)
                for u in (-.135, .135): k.bolt((sx * PIV.x + u, d * .796, PIV.z), (0, d, 0), .042)
                k.box(.26, .02, .08, (sx * CYA.x, d * .705, CYA.z), 'mill', ch=.004, w=.012); k.lathe([(1e-3, -.12), (.15, -.12), (.15, .12), (1e-3, .12)], 'bright', T(sx * .93, d * .42, 3.56), 'X', 28, oil=.4); k.rod((sx * .90, d * .42, 3.56), (sx * 1.24, d * .42, 3.56), .05, 'mill')
                k.bolt((sx * .35, d * .66, 2.93), (0, d, 0), .075); k.bolt((sx * .65, d * .66, 2.93), (0, d, 0), .075); k.bolt((sx * 1.72, d * .66, 3.42), (0, d, 0), .065); k.bolt((sx * 1.80, d * .66, 3.85), (0, d, 0), .065)
            k.box(.10, 1.06, .5, (sx * 1.85, 0, 3.75), 'ochre', ch=.012, w=.04); g = I4 if sx > 0 else MX   # the arm that holds the back-up chain
            for e in (-.10, .10): k.slab('YZ', fil([(-.55, 3.55), (-.55, 4.55), (-1.05, 4.98), (STOP.y - .10, 4.98), (STOP.y - .22, 4.70), (STOP.y + .10, 4.50), (-1.0, 4.35)], [0, .1, .1, .1, .12, .12, .3], 5), STOP.x + e - .035 - .30 * 0, .07, 'ochre', g, ch=.012, w=.04)
            k.box(.75, .10, 1.0, (sx * 2.20, -.60, 4.05), 'ochre', ch=.015, w=.05); k.rod((sx * (STOP.x - .2), STOP.y, STOP.z), (sx * (STOP.x + .2), STOP.y, STOP.z), .08, 'bright', seg=22, oil=.2)
            for d in (-.2, .0, .2): k.hose((sx * .95, d * 2, 3.70), (sx * 1.60, d * 1.5, 4.30), .26, .022, side=(sx * .42, 0, 0))
        k.done(r)
        for sx, side in ((1, 'R'), (-1, 'L')):
            S = I4 if sx > 0 else MX; J = Kit(f'{nm}_jaw{side}', c); o = S @ T(-PIV.x, 0, -PIV.z); th = np.linspace(-40, 57, 24)
            def thick(a): return np.interp(a, [-40, -30, -8, 14, 40, 57, 70], [.34, .54, .88, 1.06, .88, .66, .5])
            inn = [((2.70) * math.cos(math.radians(a)), 2.70 * math.sin(math.radians(a))) for a in th]; eye = arc(.40, 215, 20, 11, (PIV.x, PIV.z)); outr = [((2.70 + thick(a)) * math.cos(math.radians(a)), (2.70 + thick(a)) * math.sin(math.radians(a))) for a in np.linspace(60, -38, 24)]
            pol = lambda r_, a_: (r_ * math.cos(math.radians(a_)), r_ * math.sin(math.radians(a_))); outer = lambda a0, a1, n, d=0.: [pol(2.70 + thick(a_) + d, a_) for a_ in np.linspace(a0, a1, n)]
            for y in (-.60, .46):   # each cheek: a thick plate with cast holes, a flange band along both edges, a solid tip and a solid eye
                fy = y - .03 if y < 0 else y + .17; fd = -1 if y < 0 else 1; ed = (-28., -13., 4., 21., 37., 48.)
                J.slab('XZ', arc(2.70, -36, 50, 28) + arc(2.83, 50, -36, 28), y - .05, .24, 'ochre', o, ch=.018, w=.035); J.slab('XZ', outer(-36, 50, 28, -.15) + outer(50, -36, 28), y - .05, .24, 'ochre', o, ch=.018, w=.035)
                J.slab('XZ', arc(2.70, -40, -27.5, 6) + outer(-27.5, -40, 6), y - .055, .25, 'ochre', o, ch=.025, w=.05); J.slab('XZ', arc(2.70, 47, 58, 6) + eye + outer(60, 47, 7), y - .055, .25, 'ochre', o, ch=.025, w=.055)
                for e0, e1 in zip(ed, ed[1:]):
                    J.holed(lambda a_, v_: pol(2.79 + (thick(a_) - .18) * v_, a_), e0, e1, .10, 'ochre', o @ PL['XZ'] @ T(0, 0, y + .02), hole=(.5, .5, .25, .22) if e1 < 40 else (.42, .5, .20, .18))
                for a_ in ed[1:-1]: J.slab('XZ', [(-.05, 2.80), (.05, 2.80), (.05, 2.70 + thick(a_) - .12), (-.05, 2.70 + thick(a_) - .12)], y - .038 if y < 0 else y + .10, .08, 'ochre', o @ RY(90 - a_), ch=.01, w=.012)
                for r_ in ('i', 'o'): J.weld([(p_[0], fy - fd * .046, p_[1]) for p_ in (arc(2.838, -27, 47, 30) if r_ == 'i' else outer(-27, 47, 30, -.158))], .013, o, 'ochre', .028)
                J.slab('XZ', outer(-39.5, 2, 18, -.12) + outer(2, -39.5, 18, .004), fy + fd * .02 - (.006 if fd < 0 else 0), .006, 'hazard', o, ch=.002, w=.02)   # hazard paint on the rim only
                P_ = [pol(2.75, a_) for a_ in np.linspace(-26, 45, 30)]; J.tube([(x_, fy + fd * .034, z_) for x_, z_ in P_], .011, 'bronze', o, 7)   # grease line to the pads
                for a_ in range(-24, 46, 10): J.box(.05, .03, .02, (0, fy + fd * .028, 2.75), 'galv', o @ RY(90 - a_), ch=.003, w=.006)
            liner = arc(2.72, -39, 60, 26) + arc(2.86, 60, -39, 26); J.slab('XZ', liner, -.47, .94, 'dark', o, ch=.01, w=.03, ang=30)
            back = [((2.70 + thick(a) - .06) * math.cos(math.radians(a)), (2.70 + thick(a) - .06) * math.sin(math.radians(a))) for a in np.linspace(52, -36, 26)] + [((2.70 + thick(a) - .12) * math.cos(math.radians(a)), (2.70 + thick(a) - .12) * math.sin(math.radians(a))) for a in np.linspace(-36, 52, 26)]; J.slab('XZ', back, -.47, .94, 'ochre', o, ch=.01, w=.03, ang=30)
            for a in (-28, -12, 27, 41): ra = math.radians(a); J.slab('XZ', [(-.02, 2.84), (.02, 2.84), (.02, 2.70 + thick(a) + .02), (-.02, 2.70 + thick(a) + .02)], -.47, .94, 'ochre', o @ RY(90 - a) , ch=.006, w=.02)
            J.lathe([(.14, -.63), (.30, -.63), (.30, .63), (.14, .63)], 'mill', o @ T(PIV.x, 0, PIV.z), 'Y', 36, closed=True, ch=.02, w=.04, oil=.3)
            for a0 in (45, 4, -31):   # pads: three bronze-faced shoes each, on a steel carrier
                J.slab('XZ', arc(2.60, a0 - 8, a0 + 8, 9) + arc(2.73, a0 + 8, a0 - 8, 9), -.56, 1.12, 'mill', o, ch=.01, w=.03, ang=30)
                for y in (-.555, -.18, .195): J.slab('XZ', arc(2.509, a0 - 7.2, a0 + 7.2, 9) + arc(2.605, a0 + 7.2, a0 - 7.2, 9), y, .36, 'pad', o, ch=.012, w=.03, ang=30)
                for q in (-5.5, 5.5):
                    ra = math.radians(a0 + q)
                    for d in (-1, 1): J.bolt((2.665 * math.cos(ra), d * .56, 2.665 * math.sin(ra)), (0, d, 0), .045, M=o)
            for e in (-.80, -.68): J.slab('XZ', fil([(SLUG.x - .26, SLUG.z - .30), (SLUG.x + .10, SLUG.z - .26)], 0) + arc(.17, -40, 130, 9, (SLUG.x, SLUG.z)) + [(SLUG.x - .30, SLUG.z + .16)], e - (.0 if e < -.7 else -.02), .055, 'mill', o, ch=.01, w=.03)
            J.rod((SLUG.x, -.86, SLUG.z), (SLUG.x, -.56, SLUG.z), .075, 'bright', o, 20, oil=.2)
            for d in (-.33, .33):   # lugs for the hydraulic rods
                for e in (-.105, .065): J.slab('XZ', [(3.02, .55), (3.62, .66)] + arc(.17, -50, 95, 9, (CYB.x + .06, CYB.z + .02)) + [(3.02, 1.42)], d + e, .04, 'mill', o, ch=.008, w=.025)
                J.rod((CYB.x, d - .15, CYB.z), (CYB.x, d + .15, CYB.z), .062, 'bright', o, 20, oil=.3)
            for a in (15, 21, 27, 33, 39, 45):
                ra = math.radians(a); rr = 2.70 + thick(a) - .062
                for d in (-1, 1): J.bolt((rr * math.cos(ra), d * .60, rr * math.sin(ra)), (0, d, 0), .05, M=o)
            for a in np.arange(-26, 50, 5.2):
                if abs(a - 15) < 6: continue
                r0 = 2.70 + thick(a) - .03; J.tube([(-.0, .06, r0), (0, .06, r0 + .15), (0, .46, r0 + .15), (0, .46, r0)], .013, 'galv', o @ RY(90 - a), 7, wear=.8)
            for a in (-30, -10, 10, 26, 44): r0 = 2.70 + thick(a) - .06; J.slab('XZ', [(-.02, r0 - .02), (.02, r0 - .02), (.02, r0 + .075), (-.02, r0 + .075)], -.455, .47, 'ochre', o @ RY(90 - a), ch=.006, w=.015); J.bolt((0.09, -.3, r0), (0, 0, 1), .06, M=o @ RY(90 - a)); J.bolt((0.09, -.1, r0), (0, 0, 1), .06, M=o @ RY(90 - a))
            tip = [(2.70 * math.cos(math.radians(a)), 2.70 * math.sin(math.radians(a))) for a in (-40, -34)]; J.slab('XZ', arc(2.71, -40.5, -31, 5) + [((2.70 + thick(a) + .012) * math.cos(math.radians(a)), (2.70 + thick(a) + .012) * math.sin(math.radians(a))) for a in (-31, -36, -40.5)], -.625, 1.25, 'hazard', o, ch=.012, w=.04)
            j = J.done(r, move=True); j.location = (sx * PIV.x, 0, PIV.z); G[f'{nm}_{side}'] = j
            for i, d in enumerate((-.33, .33)):
                b = Kit(f'{nm}_cyl{side}{i}', c); b.lathe([(1e-3, .12), (.115, .12), (.115, -.12), (.15, -.16), (.158, -.20), (.158, -.26), (.135, -.28), (.135, -2.20), (.162, -2.22), (.162, -2.44), (.10, -2.47), (.086, -2.47)], 'ochre', axis='Z', seg=32, ch=.008, w=.025); b.lathe([(.155, -.02), (.10, -.02), (.10, .02), (.155, .02)], 'mill', axis='Y', seg=24, closed=True); b.ringbolts(.125, 8, -2.46, -1, .034, axis='Z'); b.pipe([(.13, 0, -2.3), (.19, 0, -2.3), (.19, 0, -.35), (.12, 0, -.24)], .018, 'dark', bend=.05); b.box(.10, .09, .09, (.15, 0, -2.30), 'mill', ch=.006, w=.015); b.box(.10, .09, .09, (.15, 0, -.23), 'mill', ch=.006, w=.015); b = b.done(r, move=True)
                b.location = (sx * CYA.x, d, CYA.z); p = Kit(f'{nm}_rod{side}{i}', c); p.lathe([(1e-3, 0), (.082, 0), (.082, -2.6), (1e-3, -2.6)], 'bright', axis='Z', seg=28, oil=.25); p.lathe([(1e-3, -.14), (.12, -.12), (.12, .16), (.09, .20), (1e-3, .20)], 'mill', axis='Z', seg=24); p = p.done(r, move=True); G[f'{nm}_{side}{i}'] = (b, p, d)
    # chains: studded anchor links, every link its own object so that it can hang crooked and pull straight
    k = Kit('link', c); a = np.concatenate([np.linspace(-90, 90, 13), np.linspace(90, 270, 13)]); cz = np.where(np.arange(26) < 13, .16, -.16); hx, r = .195, .080
    P = [(hx * math.sin(math.radians(q)) , 0, (.16 + .21 * abs(math.cos(math.radians(q)))) * (1 if i < 13 else -1)) for i, q in enumerate(np.concatenate([np.linspace(-90, 90, 13), np.linspace(90, -90, 13)]))]
    P = np.array(P); wr = np.clip((np.abs(P[:, 2]) - .26) / .08, 0, 1); k.tube(P, r, 'chain', seg=12, wear=np.repeat(wr, 12) * .9, closed=True, rad=r * (1 + .10 * wr)); k.lathe([(.075, -.15), (.05, -.10), (.042, 0), (.05, .10), (.075, .15)], 'chain', axis='X', seg=12, ang=80); src = k.done(); me = src.data; bpy.data.objects.remove(src); G['links'] = []
    for i in range(4): G['links'].append([dyn(add(f'link{i}_{j}', me, c)) for j in range(NL)])
    G['safe'] = {(nm, sx): [dyn(add(f'safe_{nm}{sx}_{j}', me, c)) for j in range(NS)] for nm in ('claw_f', 'claw_r') for sx in (-1, 1)}
    for (nm, sx), L_ in G['safe'].items():
        for o_ in L_: o_.parent = G[nm]
    G['rattle'] = rng('machine', 'rattle').normal(0, 1, (4, NL, 6)); trolley(c)

def trolley(c):
    """the crab at z = 48 that carries the four chains, and its bridge between the runways at x = -10 and 24"""
    r = empty('crab', c); G['crab'] = r; k = Kit('crab', c)
    for x in (-1.5, 1.5): k.box(.7, 15.5, 1.3, (x, 10, 48.9), 'ochre', ch=.03, w=.08, pocket=(.2, .03))
    for y in (2.6, 5.4, 14.6, 17.4): k.box(3.6, .6, 1.0, (0, y, 48.8), 'ochre', ch=.03, w=.08)
    for ax, ay in ATT: k.lathe([(.2, -.22), (.62, -.22), (.72, -.16), (.55, 0), (.72, .16), (.62, .22), (.2, .22)], 'dark', T(ax, ay, 48.7), 'X', 40, oil=.5); k.box(.9, 1.7, 1.2, (ax * 1.15, ay, 50.1), 'cast', ch=.04, w=.08, pocket=(.16, .03))
    k.done(r); b = empty('bridge', c); G['bridge'] = b; k = Kit('bridge', c)
    for y in (-.4, 20.4):
        k.box(35.6, 1.3, 2.0, (7, y, 49.2), 'ochre', ch=.03, w=.08)
        for i in range(18): k.box(.04, 1.6, 1.96, (-9.6 + i * 1.95, y, 49.2), 'ochre', ch=.006, w=.03)
        rail(k, [(-10, y - .7, 50.2), (24, y - .7, 50.2)])
    k.done(b)

COOL, WARM = (.90, .96, 1.), (1., .86, .68)
LAMPS = [(-2.75, -1.00, 4.45, -1.15, 0., 1.05, 7600, 50, COOL), (-1.1, -1.35, 4.60, .1, .1, .2, 130, 80, COOL),      # these two rake across the stamped year
    (-3.4, -.35, 4.45, -3.9, 3.0, .6, 1250, 70, COOL), (3.4, -.35, 4.45, 3.9, 3.0, .4, 800, 70, WARM), (1.5, .5, 5.55, .2, 6., 5.3, 700, 80, COOL),      # claw left, claw right, beam top and chains
    (-3.62, 6.4, 4.7, -.9, 1.0, 1.9, 2600, 60, COOL), (-1.45, 9.6, 3.95, -2.6, 12.5, 0., 900, 110, COOL), (1.45, 12.2, 3.95, 2.6, 14.5, 0., 900, 110, WARM)]
GAIN = [1.0]; G = {}

def pose_crane(t):
    b = tl.beam(t); held = t < 21.95; q = tl.drum26_tilt(t).to_quaternion() if held else Quaternion((1, 0, 0, 0)); root = G['crane']; bend = tl.beam_bend(t); b = b + Vector((0, 0, bend * max(-.4, 1 - ((tl.claws(t)[0][0] - 10) / 9) ** 2))); root.location = b; root.rotation_quaternion = q
    for kb in BEND: kb.value = bend
    for nm, (y, g) in zip(('claw_f', 'claw_r'), tl.claws(t)):
        sg = -bend * max(-.4, 1 - ((y - 10) / 9) ** 2); G[nm].location = (0, y, sg); a = math.radians(OPEN * (1 - g))
        for sx, side in ((1, 'R'), (-1, 'L')):
            G[f'{nm}_{side}'].rotation_quaternion = Quaternion((0, 1, 0), -sx * a); v = CYB - PIV; ca, sa = math.cos(a), math.sin(a); B = PIV + Vector((v.x * ca - v.z * sa, 0, v.x * sa + v.z * ca)); d = Vector(((B.x - CYA.x) * sx, 0, B.z - CYA.z))
            v = SLUG - PIV; q1 = PIV + Vector((v.x * ca - v.z * sa, SLUG.y, v.x * sa + v.z * ca)); q0 = STOP.copy(); D = q1 - q0; L = D.length; full = (SLUG - STOP).length * 1.012; sg_ = L * math.sqrt(max(0., .375 * (full / L - 1))); O = G['safe'][nm, sx]; sc = full / (NS * PITCH); pt = lambda h: q0 + D * h + Vector((.45 * sg_, -.15 * sg_, -sg_)) * 4 * h * (1 - h)
            for j, o_ in enumerate(O):
                h = (j + .5) / NS; p_ = pt(h); dr = pt(h + .5 / NS) - pt(h - .5 / NS); p_ = Vector((p_.x * sx, p_.y, p_.z)); dr.x *= sx; o_.location = p_; o_.scale = (sc,) * 3; o_.rotation_quaternion = dr.to_track_quat('Z', 'Y') @ Quaternion((0, 0, 1), (j % 2) * math.pi / 2 + .5 + .06 * G['rattle'][0, j, 0])
            for i in (0, 1): cy, rod, y0 = G[f'{nm}_{side}{i}']; cy.rotation_quaternion = d.to_track_quat('-Z', 'Y'); rod.location = (sx * B.x, y0, B.z); rod.rotation_quaternion = (-d).to_track_quat('-Z', 'Y')
    G['crab'].location = (b.x, b.y, 0 if t < 30 else 60); G['bridge'].location = (0, b.y, 0 if t < 30 else 60); top = ZTOP if t < 30 else ZTOP + 60; M = Matrix.LocRotScale(b, q, None); Tt = tl.chain_tight(t); X = G['rattle']; amp = ease(t, 16.0, 16.4) * (1 - ease(t, 16.7, 17.2)) + .25 + (ease(t, 43.0, 43.3) * .8 if t > 40 else 0)
    L_ = G['key']; e0 = G['key_w'] = G['key_w'] or L_.data.energy; go = clamp(tl.drum26(t).y - tl.beam(t).y, 0, 19) if 21.5 < t < 30 else 0.; w = ease(go, 0, 2.5); a_ = Vector((-1.15, 0, 1.05)).lerp(Vector((0, go, .1)), w)      # somebody keeps the big lamp on the year while it is pushed home
    L_.rotation_quaternion = (a_ - L_.location).to_track_quat('-Z', 'Y'); L_.data.energy = e0 * (1 + 1.6 * ease(go, 2., 12.))
    for i, (ax, ay) in enumerate(ATT):
        A = M @ Vector((ax, ay, beam_top(ay) + .43 - bend * (1 - ((ay - 10) / 9) ** 2))); D = Vector((b.x + ax, b.y + ay, top)) - A; L = D.length; d = D / L; q0 = Vector((0, 0, 1)).rotation_difference(d)
        for j, o in enumerate(G['links'][i]):
            h = (j * PITCH + .29) / L; kk = clamp(Tt * 1.7 - (1 - h) * .7); ls = 1 - kk * kk * (3 - 2 * kk); x = X[i, j]; s = (j * PITCH + .29) * (1 - .045 * ls)
            if s > L + 1.: o.location = (b.x + ax, b.y + ay, top + 1); o.scale = (.001,) * 3; continue
            e = min(1, j / 3); o.scale = (1, 1, 1); wob = math.sin(t * (9 + 2 * x[4]) + x[5] * 3) * amp
            o.location = A + d * s + q0 @ Vector((ls * e * (.045 * x[0] + .02 * wob), ls * e * (.045 * x[1] + .02 * wob), 0)); o.rotation_quaternion = q0 @ Quaternion((0, 0, 1), (j % 2) * math.pi / 2 + math.pi / 4 * 0 + .05 * x[2] + ls * .22 * x[2]) @ Quaternion((0, 1, 0), ls * (.13 * (1 if j % 4 < 2 else -1) + .07 * x[3] + .05 * wob))

# ================================================================== the axle
def axle(c):
    for nm, face, sg, far in (('axle_f', 7.0, -1, -58.), ('axle_r', 29.0, 1, 50.)):
        k = Kit(nm, c); S = T(0, face, 0) @ (I4 if sg > 0 else MY); L = abs(far - face); n = 22; P = []
        for i in range(n):
            a = i * 360 / n; w = 360 / n
            P += arc(1.5, a - w * .27, a + w * .27, 4) + arc(1.40, a + w * .33, a + w * .67, 3)
        k.slab('XZ', P, 1.35, L - 1.35, 'slide', S, ch=.01, w=.03, ang=30, oil=.25)
        # the chuck: a bell that grips only the rim, so the stamped year stays free
        k.lathe([(2.07, 0), (2.70, 0), (2.75, .05), (2.75, .46), (2.64, .54), (2.64, .66), (2.42, .74), (2.02, 1.12), (1.96, 1.20), (1.96, 1.52), (1.88, 1.60), (1.42, 1.60), (1.42, .60), (1.75, .52), (2.07, .40)], 'mill', S, 'Y', 144, .014, .045, True, ang=20)
        k.lathe([(2.10, -.004), (2.47, -.004), (2.47, .02), (2.10, .02)], 'bright', S, 'Y', 144, .004, .02, True, oil=.15); k.lathe([(1e-3, .56), (1.30, .56), (1.38, .64), (1.38, .8), (1e-3, .8)], 'cast', S, 'Y', 96, .02, .05)
        k.lathe([(1e-3, .30), (.26, .30), (.30, .34), (.30, .44), (.52, .48), (.52, .57), (1e-3, .57)], 'mill', S, 'Y', 64, .012, .03, oil=.2); k.ringbolts(.41, 10, .47, -1, .075, S)
        for i in range(6): g = S @ RY(-(i * 60)); k.box(.52, .13, .07, (.82, .52, 0), 'mill', g, ch=.012, w=.03); k.pipe([(.30, .40, .10), (.62, .42, .10), (1.30, .50, .14), (1.72, .50, .14), (2.05, .30, .14)], .02, 'bronze', g, .08); k.box(.16, .12, .22, (1.62, .50, .14), 'cast', g, ch=.012, w=.025)
        for i in range(12):
            R = S @ RY(-(15 + i * 30)); k.box(.22, .22, .30, (2.29, -.03, 0), 'bright', R, ch=.022, w=.03, oil=.1); g = S @ RY(-(i * 30))
            k.slab('XY', fil([(1.94, 1.42), (1.94, 1.10), (2.40, .66), (2.62, .62), (2.62, .80)], [0, 0, 0, .05, .05]), -.045, .09, 'mill', g, ch=.01, w=.03); k.box(.17, .34, .40, (2.78, .26, 0), 'cast', R, ch=.02, w=.04, pocket=(.07, .012)); k.rod((2.86, .26, 0), (2.91, .26, 0), .07, 'bright', R, 18)
            for u in (-.14, .14): k.bolt((2.865, .15, u), (1, 0, 0), .05, M=R); k.bolt((2.865, .37, u), (1, 0, 0), .05, M=R)
        k.ringbolts(2.53, 36, .70, 1, .075, S); k.ringbolts(1.10, 16, .56, -1, .10, S); k.ringbolts(1.70, 20, 1.60, 1, .085, S)
        k.pipe([(1.5, 1.25, .42), (2.0, 1.25, .56), (2.56, .82, .62)], .02, 'dark', S); G[nm] = k.done(move=True)

def pose_axle(t):
    f, r = tl.axle(t); q = Quaternion((0, 1, 0), tl.spin(t))
    if 'axle_f' in G: G['axle_f'].location = (0, -f, 0); G['axle_r'].location = (0, r, 0); G['axle_f'].rotation_quaternion = G['axle_r'].rotation_quaternion = q
    for o in G.get('discs', []): o.rotation_quaternion = q

# ================================================================== brakes
CAL = [(2.60, 3.42), (3.30, 5.25), (4.75, 6.0), (6.9, 5.65), (8.7, 4.1), (9.45, 1.9), (9.45, -3.2), (9.1, -4.12), (6.25, -4.12), (5.9, -5.2), (4.6, -5.85), (3.3, -5.1), (2.60, -3.42)]
def brakes(c):
    G['discs'], G['cal'], G['glow'] = [], [], []
    for iy, y in enumerate(tl.DISC_Y):
        k = Kit(f'disc{iy}', c)
        for a, b in ((-.35, -.13), (.13, .35)): k.lathe([(2.5, a), (6.5, a), (6.5, b), (2.5, b)], 'disc', I4, 'Y', 160, .02, .05, True)
        for i in range(60): R = RY(i * 6); k.box(3.7, .27, .05, (4.6, 0, 0), 'disc', R @ T(0, 0, .0), ch=.004, w=.01)
        k.lathe([(1.52, -.62), (2.05, -.62), (2.15, -.52), (2.15, -.40), (2.95, -.38), (2.95, .38), (2.15, .40), (2.15, .52), (2.05, .62), (1.52, .62)], 'mill', I4, 'Y', 96, .015, .05, True)
        for d in (-1, 1): k.ringbolts(2.55, 24, d * .38, d, .13); k.ringbolts(1.84, 16, d * .62, d, .09)
        o = k.done(move=True); o.location = (0, y, 0); G['discs'].append(o)
        for sx in (-1, 1):
            S = T(0, y, 0) @ (I4 if sx > 0 else MX); fix = Kit(f'cal{iy}{sx}', c)
            bridge = arc(6.80, -36, 56, 22) + fil([(3.9, 5.70), (4.9, 5.85), (6.8, 5.40), (8.5, 3.95), (9.22, 1.85), (9.22, -3.1), (8.95, -3.95)], [0, 2., 3., 3., 3., .5, 0], 6)
            fix.slab('XZ', bridge, -.56, 1.12, 'cast', S, ch=.02, w=.06)
            for d in (-1, 1):
                D = S @ (I4 if d > 0 else MY); h = Kit(f'half{iy}{sx}{d}', c); W = I4 if d > 0 else MY; W = (I4 if sx > 0 else MX) @ W
                out = fil([p for p in CAL[1:-1]], [1.2, 3., 3.4, 3.4, 3., .8, .1, .1, .6, 1.4, 1.], 8); body = [CAL[0]] + out + [CAL[-1]] + arc(4.30, -52.6, 52.6, 26)[1:-1]
                h.slab('XZ', body, .53, 1.05, 'cast', W, ch=.035, w=.09, pocket=(.36, .10)); h.slab('XZ', arc(4.62, -37, 37, 24) + arc(6.38, 37, -37, 24), .445, .09, 'mill', W, ch=.012, w=.03)
                for q in (-18.6, 0, 18.6): h.slab('XZ', arc(4.70, q - 8.6, q + 8.6, 8) + arc(6.32, q + 8.6, q - 8.6, 8), .352, .10, 'pad', W, ch=.02, w=.04)
                for q in (-27, 0, 27):
                    a = math.radians(q); p = (5.52 * math.cos(a), 0, 5.52 * math.sin(a)); h.lathe([(1e-3, 2.10), (.30, 2.10), (.42, 2.04), (.52, 1.98), (.66, 1.98), (.74, 1.92), (.74, 1.70), (.86, 1.66), (.86, 1.46)], 'mill', W @ T(*p), 'Y', 48, .014, .04); h.ringbolts(.60, 12, 1.98, 1, .085, W @ T(*p)); h.rod((p[0], 2.08, p[2]), (p[0], 2.2, p[2]), .07, 'bronze', W)
                P = [(5.52 * math.cos(math.radians(q)), 2.17, 5.52 * math.sin(math.radians(q))) for q in np.linspace(-27, 27, 11)]; h.tube(P, .045, 'dark', W, 10); h.pipe([P[-1], (5.3, 2.17, 3.4), (6.6, 1.9, 4.2), (8.2, 1.75, 3.0), (8.6, 1.75, -4.0)], .05, 'dark', W, .3)
                for i, p in enumerate(((3.55, 5.0), (4.9, 5.68), (6.7, 5.35), (8.35, 3.95), (9.1, 1.6), (9.1, -.6), (9.1, -2.8), (3.6, -5.0), (4.7, -5.5))): h.bolt((p[0], 1.58, p[1]), (0, 1, 0), .16, M=W); h.lathe([(1e-3, 1.56), (.17, 1.56), (.17, 1.585), (1e-3, 1.585)], 'mill', W @ T(p[0], 0, p[1]), 'Y', 24)
                h.box(2.7, .35, .10, (7.75, 1.38, -4.13), 'mill', W, ch=.015, w=.04); ob = h.done(move=True); ob.location = (0, y, 0); G['cal'].append((ob, d, y))
            for d in (-1, 1):   # a platform with a rail and a ladder on each: people go up here
                fix.box(1.9, 1.0, .05, (7.9, d * 2.1, 3.0), 'galv', S, ch=.005, w=.02); fix.slab('XZ', [(7.0, 2.95), (8.8, 2.95), (8.8, 2.80), (7.6, 2.0), (7.0, 2.0)], d * 2.1 - .04, .08, 'mill', S, ch=.01, w=.03); rail(fix, [(6.98, d * 2.58, 3.02), (8.82, d * 2.58, 3.02)], S); ladder(fix, 8.86 if d < 0 else 9.1, d * 1.85, -4.15, 4.1, S, out=(0, d))
            in_ = 1 if y < 0 else -1   # two floodlights on every tower look along the machine
            for x, w_ in ((7.6, 4200), (6.2, 2600)): fix.tube([(sx * x, y, 5.0), (sx * x, y, 6.75)], .04, 'galv', seg=8); fix.tube([(sx * x, y, 6.6), (sx * x, y + in_ * .5, 6.75)], .03, 'galv', seg=8); flood(fix, c, (sx * x, y + in_ * .55, 6.45), (sx * (x - 5.2), y + in_ * (13 if x > 7 else 23), -1.6), w_ * GAIN[0], None, .62, (.95, .97, 1.) if x > 7 else (1., .88, .70), 74, 'tower')
            fix.done()
        for sx in (-1, 1):
            for z in (5.0, -5.2): L = lamp(f'heat{iy}', c, (sx * 1.2, y - .75, z), 'POINT', None, 1, .5, (1., .17, .025)); L.visible_glossy = False; G['glow'].append(L)
    for L in G['glow']: dynval(L.data, 'energy')
    dynval(mat('disc').node_tree, 'nodes["heat"].outputs[0].default_value')
def pose_brakes(t):
    k = tl.clamp_brake(t); h = tl.heat(t); h = h if t < 12 else h ** (1 + .75 * ease(t, 12, 15)); mat('disc').node_tree.nodes['heat'].outputs[0].default_value = h
    sh = .005 * k * ease(t, 9.7, 9.9) * (1 - ease(t, 11.95, 12.02)); u = t - 12.0; kick = .030 * math.exp(-7 * u) * math.sin(38 * u) if 0 < u < 1.2 else 0.
    for j, (o, d, y) in enumerate(G.get('cal', [])): o.location = (sh * math.sin(131 * t + j) + kick * .4, y + d * .16 * (1 - k) + sh * math.sin(157 * t + 2 * j), (sh * math.sin(113 * t + j) - kick) * (1 if j % 4 < 2 else -1))
    for L in G.get('glow', []): L.data.energy = 520 * max(0., h - .06) ** 1.7 * GAIN[0]

# ================================================================== lock bolts
def bolts(c):
    G['bolts'] = []; S = [(2.52 * math.cos(a), 2.52 * math.sin(a)) for a in np.radians(np.linspace(-35.2, -61.5, 12))]
    for i, y in enumerate(tl.BOLT_Y):
        for sx in (-1, 1):
            W = I4 if sx > 0 else MX; k = Kit(f'lock{i}{sx}', c); low = [(1.16, -2.42), (1.22, -2.78), (1.62, -3.15), (6.95, -3.15), (6.95, -1.45)]; cut = {0: -.74, 3: .30}.get(i, -1.)      # the jaws of the crane reach past the first and the last pair: a relief is milled there
            k.slab('XZ', S + low, cut, 1. - cut, 'lock', W, ch=.045, w=.10, pocket=(.30, .045))
            if cut > -1: k.slab('XZ', [(1.33, -2.14), (1.22, -2.30)] + low + fil([(4.02, -1.45), (3.80, -2.14), (1.33, -2.14)], [0, .22, 0], 7)[:-1], -1., cut + 1.004, 'lock', W, ch=.035, w=.09, pocket=(.22, .045) if cut > 0 else None)
            sad = [(2.512 * math.cos(a), 2.512 * math.sin(a)) for a in np.radians(np.linspace(-37, -60, 10))] + [(2.57 * math.cos(a), 2.57 * math.sin(a)) for a in np.radians(np.linspace(-60, -37, 10))]
            for v, v1 in ((max(-.93, cut + .06), -.03), (max(.03, cut + .06), .93)): k.slab('XZ', sad, v, v1 - v, 'bright', W, ch=.01, w=.03, ang=30, oil=.1) if v1 - v > .1 else None
            for v in (-.72, 0, .72): x0 = 2.7 if v > cut + .1 else 4.12; k.box(6.3 - x0, .09, .035, ((x0 + 6.3) / 2, v, -1.445), 'bright', W, ch=.01, w=.03, oil=.45)
            for v in (-.36, .36): k.rod((2.42, v, -1.50), (2.42, v, -1.442), .06, 'mill', W, 16) if v > cut + .1 else None
            o = k.done(move=True); o.location = (0, y, 0); G['bolts'].append((o, i, sx, y)); housing(c, i, sx, y)
    dust(c); puffs(c); dropped(c)
def housing(c, i, sx, y):
    """the guide: a casting in slabs round the bolt, bolted to the bed"""
    k = Kit(f'house{i}{sx}', c); W = T(0, y, 0) @ (I4 if sx > 0 else MX); m = 'cast'
    k.box(4.75, 3.16, .98, (7.42, 0, -3.71), m, W, ch=.03, w=.08, pocket=(.2, .03)); k.slab('XZ', fil([(5.0, -1.38), (5.0, -1.02), (5.5, -.72), (8.9, -.72), (9.72, -1.1), (9.72, -1.38)], [0, .08, .2, .2, .2, 0]), -1.6, 3.2, m, W, ch=.03, w=.08)
    for d in (-1, 1):
        k.box(4.66, .52, 1.84, (7.40, d * 1.31, -2.30), m, W, ch=.03, w=.08, pocket=(.22, .05))
        for x in (5.75, 6.85, 7.95, 9.05): k.slab('YZ', [(d * 1.55, -3.2), (d * 1.86, -3.2), (d * 1.76, -2.6), (d * 1.68, -1.42), (d * 1.55, -1.42)], x - .05, .10, m, W, ch=.014, w=.04)
        k.box(4.75, .42, .14, (7.42, d * 1.74, -4.12), m, W, ch=.02, w=.05)
        for x in np.linspace(5.3, 9.5, 7): k.bolt((x, d * 1.80, -4.05), (0, 0, 1), .11, M=W)
        k.box(.7, .06, .5, (4.98 + .35, d * 1.03, -2.3), 'bronze', W, ch=.01, w=.03, oil=.5); k.box(.26, .60, 2.46, (5.06, d * 1.38, -2.3), 'hazard', W, ch=.02, w=.06)
        for z in np.linspace(-3.35, -1.25, 6): k.bolt((4.93, d * 1.46, z), (-1, 0, 0), .10, M=W)
    for z, zz in ((-1.28, -1.40), (-3.32, -3.20)):
        k.box(.26, 2.16, .30, (5.06, 0, z), 'hazard', W, ch=.02, w=.06); k.box(.6, 1.9, .05, (5.3, 0, zz), 'bronze', W, ch=.01, w=.03, oil=.6)
        for v in np.linspace(-.9, .9, 5): k.bolt((4.93, v, z), (-1, 0, 0), .10, M=W)
    for d in (-1, 1):
        kinds = [(i * 2 + (sx > 0) + (d > 0) * 2 + q) % 4 for q in range(3)]; Y = lambda y_: d * y_; k.box(4.3, .10, .07, (7.4, Y(1.60), -3.02), m, W, ch=.012, w=.03); k.weld([(5.3, Y(1.585), -2.975), (9.5, Y(1.585), -2.975)], .013, W, m, .04)
        for q, x in enumerate((6.30, 7.40, 8.50)):
            S_ = W @ T(x, Y(1.52), -2.25) @ (I4 if d > 0 else MY)
            if kinds[q] == 0:   # inspection cover
                k.lathe([(1e-3, 0), (.40, 0), (.40, .07), (.33, .085), (.33, .12), (.10, .135), (.10, .17), (1e-3, .17)], m, S_, 'Y', 48, .012, .03); k.ringbolts(.365, 12, .078, 1, .055, S_); k.tube([(.09 * math.cos(z), .17 + .05 * math.sin(z), 0) for z in np.linspace(0, math.pi, 9)], .012, 'mill', S_, 7, wear=.5)
            elif kinds[q] == 1:   # junction box with conduits
                k.box(.44, .17, .56, (0, .09, .08), 'mill', S_, ch=.012, w=.03, pocket=(.05, .008)); [k.bolt((u, .176, .08 + v), (0, 1, 0), .03, M=S_) for u in (-.19, .19) for v in (-.24, .24)]; k.pipe([(-.10, .10, .36), (-.10, .10, .80), (-.10, .02, 1.02)], .026, 'galv', S_, .08); k.pipe([(.10, .10, .36), (.10, .10, .62), (.10, .02, .86)], .018, 'galv', S_, .06); k.pipe([(0, .10, -.20), (0, .10, -.62), (.32, .12, -.62), (.32, .30, -1.80)], .022, 'rubber', S_, .12); k.box(.12, .03, .04, (-.10, .11, .62), 'galv', S_, ch=.003, w=.008)
            elif kinds[q] == 2:   # oil lines with a valve and a sight glass
                for u, r_, m_ in ((-.22, .042, 'dark'), (-.04, .026, 'dark'), (.12, .018, 'bronze')): k.pipe([(u, .02, .82), (u, .13, .62), (u, .13, -.70), (u + .1, .34, -1.05), (u + .1, .40, -1.86)], r_, m_, S_, .16); k.lathe([(r_, -.03), (r_ * 1.7, -.03), (r_ * 1.7, .03), (r_, .03)], 'mill', S_ @ T(u, .13, .30), 'Z', 18, .005, .01)
                k.box(.15, .15, .17, (-.22, .13, -.12), 'mill', S_, ch=.012, w=.025); k.rod((-.22, .20, -.12), (-.22, .32, -.12), .012, 'bright', S_, 8); k.tube([(-.22 + .085 * math.cos(z), .31, -.12 + .085 * math.sin(z)) for z in np.arange(18) * math.pi / 9], .010, 'red', S_, 6, wear=.5, closed=True); [k.tube([(-.22, .31, -.12), (-.22 + .085 * math.cos(z), .31, -.12 + .085 * math.sin(z))], .006, 'red', S_, 5) for z in (.4, 2.5, 4.6)]; k.box(.52, .025, .05, (-.05, .10, .08), 'galv', S_, ch=.004, w=.01)
            else:   # trunnion for lifting the casting, with a doubler plate
                k.box(.62, .05, .62, (0, .05, .10), m, S_, ch=.012, w=.03); k.lathe([(1e-3, 0), (.21, 0), (.17, .05), (.17, .26), (.23, .28), (.23, .33), (1e-3, .33)], 'mill', S_ @ T(0, .06, .10), 'Y', 36, .012, .03); [k.weld([(a0, .06, b0), (a1, .06, b1)], .016, S_, m, .03) for a0, b0, a1, b1 in ((-.32, -.22, .32, -.22), (-.32, .42, .32, .42), (-.32, -.22, -.32, .42), (.32, -.22, .32, .42))]
        for z in np.arange(-3.95, -1.2, .29): k.tube([(9.78, Y(1.02), z), (9.91, Y(1.02), z), (9.91, Y(1.40), z), (9.78, Y(1.40), z)], .013, 'galv', W, 6, wear=.7)
    # fat black grease squeezed out round the mouth
    r = rng('machine', 'grease', i, sx)
    for z in (-1.43, -3.17): k.tube([(4.96 - .03 * r.random(), v, z + .012 * r.normal()) for v in np.linspace(-1.0, 1.0, 40)], .03, 'grease', W, 7, oil=1, rad=.018 + .028 * r.random(40))
    for d in (-1, 1): k.tube([(4.96, d * 1.015, v) for v in np.linspace(-3.15, -1.45, 34)], .03, 'grease', W, 7, oil=1, rad=.014 + .026 * r.random(34))
    k.lathe([(1e-3, 9.72), (.62, 9.72), (.62, 9.80), (.50, 9.82), (.50, 9.9), (1e-3, 9.9)], 'mill', W @ T(0, 0, -2.3), 'X', 40); k.ringbolts(.56, 12, 9.81, 1, .075, W @ T(0, 0, -2.3), axis='X')
    k.prism(fil([(5.95, -.92), (8.35, -.92), (8.35, .92), (5.95, .92)], .14, 4), .055, m, W @ T(0, 0, -.725), ch=.012, w=.035, pocket=(.17, .016))   # roof cover that lifts off
    for q in range(26):
        u = q / 26 * 2 * (2.24 + 1.68); (x, v) = (6.03 + u, -.84) if u < 2.24 else (8.27, -.84 + u - 2.24) if u < 3.92 else (8.27 - (u - 3.92), .84) if u < 6.16 else (6.03, .84 - (u - 6.16)); k.bolt((x, v, -.67), (0, 0, 1), .062, M=W)
    for x in (6.45, 7.85): k.tube([(x + .13 * math.cos(q), 0, -.67 + .11 * math.sin(q)) for q in np.linspace(0, math.pi, 11)], .017, 'mill', W, 8, wear=.5)
    for v in (-1.22, 1.22): k.box(3.5, .05, .11, (7.2, v, -.68), m, W, ch=.01, w=.03); k.weld([(5.5, v + .035, -.715), (8.9, v + .035, -.715)], .013, W, m, .04)
    k.slab('XZ', [(4.985, -1.36), (4.985, -1.00), (5.12, -.93), (5.12, -1.36)], -1.56, 3.12, 'hazard', W, ch=.01, w=.03)   # hazard paint on the leading edge
    zt = -1.0; f_ = lambda x: -.72 - .463 * (x - 8.9)
    for j, v in enumerate((-.52, .0)):   # two accumulator bottles strapped to a rack at the back
        k.lathe([(1e-3, 0), (.05, 0), (.06, .10), (.145, .20), (.155, .28), (.155, 1.02), (.13, 1.11), (1e-3, 1.15)], 'dark' if j else 'mill', W @ T(8.57 + .37 * j, -.78, -.52 - .02 * j) @ RZ(90), 'X', 28, .008, .02)
    k.box(.30, .46, .52, (8.98, .92, -.52), 'cast', W, ch=.015, w=.03, pocket=(.06, .01)); k.pipe([(8.98, .70, -.45), (8.62, .60, -.45), (8.62, .35, -.45), (8.62, .1, -.50)], .022, 'dark', W, .06); k.pipe([(8.85, .92, -.62), (8.6, 1.05, -.64), (5.6, 1.05, -.64), (5.18, 1.05, -.86), (4.96, 1.05, -1.1)], .022, 'dark', W, .10); k.pipe([(8.85, .99, -.62), (8.6, 1.12, -.64), (5.6, 1.12, -.64), (5.18, 1.12, -.86), (4.96, 1.12, -1.1)], .016, 'bronze', W, .10)
    for x in (5.9, 6.9, 7.9): k.box(.05, .20, .02, (x, 1.085, -.61), 'galv', W, ch=.003, w=.008)
    k.tube([(8.98, .92, -.26), (9.03, .96, -.02)], .012, 'galv', W, 6); k.lathe([(1e-3, -.03), (.03, -.02), (.034, 0), (.03, .02), (1e-3, .03)], 'red', W @ T(9.035, .963, 0), 'Z', 12, ang=80)
    v = (1.22, -1.22, -1.22, -1.41)[i]; L_ = flood(k, c, W @ Vector((4.72, v, -.70)), W @ Vector((2.6, -.1, -1.7)), 230 * GAIN[0], None, .24, (1., .92, .80), 115, 'mouth'); k.tube([(5.05, v, -.95), (4.86, v, -.52), (4.72, v, -.48)], .016, 'galv', W, 6)
    for x, v in ((5.7, -1.2), (5.7, 1.2), (9.1, -1.2), (9.1, 1.2)): k.tube([(x + .11 * math.cos(a), v, -.70 + .12 * abs(math.sin(a)) * 1.2) for a in np.linspace(0, math.pi, 11)], .026, 'mill', W, 8, wear=.4)
    k.done()
def grit(name, c, P, V, S, m, key):
    """grains on ballistic paths: position = P + V a + G b, where a = time and b = time squared are two shape keys"""
    src = SRC.get('grain')
    try: src.name
    except Exception: k = Kit('grain', coll('machine_src')); v, f = revolve([(1e-3, -.5), (.45, -.2), (.5, .15), (.25, .45), (1e-3, .5)], 5, 'Z'); k.put(v, f, m); src = SRC['grain'] = k.done()
    M = np.tile(np.eye(4), (len(P), 1, 1)); M[:, :3, :3] *= S[:, None, None]; M[:, :3, 3] = P; r = rng('machine', name); q = r.random((len(P), 3)) * 6.28
    M = np.array([np.asarray(Matrix.Translation(p_) @ Euler(e).to_matrix().to_4x4() @ Matrix.Scale(float(z), 4)) for p_, e, z in zip(P, q, S)]); o = scatter(name, src, M, c); o.shape_key_add(name='Basis'); out = []
    for nm, D in (('v', V), ('g', np.tile([0, 0, -4.9], (len(P), 1)))): kb = o.shape_key_add(name=nm); kb.slider_min = -10; kb.slider_max = 10; kb.data.foreach_set('co', (P + D).astype(np.float32).ravel()); dynval(o.data.shape_keys, f'key_blocks["{nm}"].value'); out.append(kb)
    G.setdefault('grit', []).append((key, out, o)); dynval(o, 'hide_render')
def dust(c):
    """what jumps at every bolt: grit from the roofs and the mouth, flakes shaken off the drum's belly"""
    for i, y in enumerate(tl.BOLT_Y):
        if G['seg'] in ('swap', 'up') and i < 3: continue      # only the last one is still in the air there
        for sx in (-1, 1):
            r = rng('machine', 'grit', i, sx); n = 1500; P, V = np.empty((n, 3)), np.empty((n, 3)); a = r.random(n)
            j = a < .45; m = j.sum(); P[j] = np.stack([r.uniform(4.9, 9.2, m), y + r.uniform(-1.6, 1.6, m), np.full(m, -.74)], 1); V[j] = np.stack([r.normal(0, .25, m), r.normal(0, .25, m), .25 + r.exponential(.55, m)], 1)      # roof of the housing
            j = (a >= .45) & (a < .8); m = j.sum(); P[j] = np.stack([r.uniform(4.6, 5.0, m), y + r.uniform(-1.05, 1.05, m), r.uniform(-1.5, -1.38, m)], 1); V[j] = np.stack([-r.exponential(1.0, m), r.normal(0, .5, m), .3 + r.exponential(.7, m)], 1)      # blown out of the mouth
            j = a >= .8; m = j.sum(); q = np.radians(r.uniform(-62, -15, m)); P[j] = np.stack([2.52 * np.cos(q), y + r.uniform(-1.6, 1.6, m), 2.52 * np.sin(q)], 1); V[j] = np.stack([.2 + r.exponential(.5, m), r.normal(0, .5, m), r.normal(.1, .3, m)], 1)
            P[:, 0] *= sx; V[:, 0] *= sx; grit(f'grit{i}{sx}', c, P, V, .004 + .014 * r.random(n) ** 3, 'chalk', (tl.BOLT_OUT if G['seg'] in ('new', 'up') else tl.BOLT_IN)[i])
def powder(name, c, t0, J, n, life=2.4, k=3.2, fall=.30):
    """fine dust as real grains, lit by the lamps: tens of thousands of specks, 2 to 6 mm, in wisps. J = [(place, half size of the place, velocity, spread, share)].
    Air stops them within a third of a second, then they hang, sink and thin out. Three shape keys: flight, sinking, shrinking"""
    r = rng('machine', name); free = isinstance(J, tuple); w = np.array([1.] if free else [j[4] for j in J], float); N = r.multinomial(n, w / w.sum()); P, V = ([J[0]], [J[1]]) if free else ([], [])
    for (p, h, v, sp, _), m in zip(() if free else J, N):
        if not m: continue
        q = np.asarray(p) + np.clip(r.normal(0, .8, (m, 3)), -3, 3) * np.asarray(h); a = r.random((m, 1)) ** 1.6 * 1.25; P.append(q); V.append(a * (np.asarray(v) + r.normal(0, 1, (m, 3)) * sp * (.35 + a)) + r.normal(0, .035, (m, 3)))
    P, V = np.concatenate(P), np.concatenate(V); m = len(P); X = P * 2.3 + V * .9; V += .30 * np.stack([np.sin(X[:, 1] * 2.1 + 1) * np.cos(X[:, 2] * 3.7), np.sin(X[:, 0] * 2.7) * np.cos(X[:, 2] * 3.1 + 2), .7 * np.sin(X[:, 0] * 3.3 + X[:, 1] * 2.9)], 1) * np.minimum(1, np.linalg.norm(V, axis=1))[:, None]      # slow eddies pull it into strands
    
    import cam; q_ = np.ones(m, bool)
    for u in np.linspace(.03, life * .8, 14):
        d = (1 - math.exp(-k * u)) / k; q_ &= np.linalg.norm(P + V * d * 1.7 - np.array([0, 0, fall * (u - d)]) - np.array(cam.state(t0 + u)[0]), axis=1) > 2.4
    P, V = P[q_], V[q_]; m = len(P); S = .0013 + .0020 * r.random(m) ** 5; D = r.normal(0, 1, (m, 3, 3)); D -= D.mean(1, keepdims=True); D /= np.linalg.norm(D, axis=2, keepdims=True); co = (P[:, None] + D * S[:, None, None]).reshape(-1, 3).astype(np.float32)      # one flat chip each
    f = np.arange(m * 3, dtype=np.int32); me = bpy.data.meshes.new(name); me.vertices.add(len(co)); me.vertices.foreach_set('co', co.ravel()); me.loops.add(len(f)); me.loops.foreach_set('vertex_index', f); me.polygons.add(len(f) // 3); me.polygons.foreach_set('loop_start', np.arange(0, len(f), 3, dtype=np.int32)); me.update(calc_edges=True); me.materials.append(mat('powder'))
    o = ghost(add(name, me, c), True, False, False, True); o.shape_key_add(name='Basis'); K = []
    for nm, d in (('v', np.repeat(V, 3, 0)), ('g', np.tile([0, 0, -1.], (m * 3, 1))), ('s', np.repeat(P, 3, 0) - co)): kb = o.shape_key_add(name=nm); kb.slider_min = -10; kb.slider_max = 10; kb.data.foreach_set('co', (co + d).astype(np.float32).ravel()); dynval(o.data.shape_keys, f'key_blocks["{nm}"].value'); K.append(kb)
    dynval(o, 'hide_render'); STAT[name] = len(co); G.setdefault('powder', []).append((t0, K, o, life, k, fall))
def _smoke():
    """a torn jet of dust on a card that faces the camera and lies along its flight: narrow where it comes from, wide and ragged where it goes; lit by the real lamps, fading out before it touches the bolt, the roof, the guide or the drum"""
    s = Nodes('m_smoke'); s.mat['nohaze'] = 1; tc = s.new('ShaderNodeTexCoord'); oi = s.new('ShaderNodeObjectInfo'); sc = s.new('ShaderNodeSeparateColor'); s.nt.links.new(oi.outputs['Color'], sc.inputs[0]); age, zf, mouth = sc.outputs; ox = s.new('ShaderNodeSeparateXYZ'); s.nt.links.new(tc.outputs['Object'], ox.inputs[0]); x, y, _ = ox.outputs; R = oi.outputs['Random']
    cx = s.new('ShaderNodeCombineXYZ'); s.put(s.mad(R, 91., x), cx.inputs[0]); s.put(s.mad(R, 57., s.mad(age, -.30, y)), cx.inputs[1]); s.put(s.mad(age, .30, s.m('MULTIPLY', R, 33.)), cx.inputs[2])
    n = s.noise(cx.outputs[0], (1.55, .95, 1.), 7., .60); n.node.inputs['Distortion'].default_value = .9; b = s.noise(cx.outputs[0], (.9, .8, 1.), 2., .5, 7.)
    w = s.fmix(s.ss(y, -1., .35), .30, .80); r = s.m('DIVIDE', s.m('ABSOLUTE', s.m('ADD', x, s.mad(b, 1.1, -.55))), w); g = s.m('MULTIPLY', s.ss(r, .05, 1., 1., 0.), s.m('MULTIPLY', s.ss(y, -1., -.50), s.ss(y, -.05, 1., 1., 0.))); g = s.m('MULTIPLY', g, s.ss(s.m('ABSOLUTE', x), .72, 1., 1., 0.))
    d = s.m('MULTIPLY', s.ss(s.m('ADD', s.m('MULTIPLY', g, .95), s.mad(n, 2.1, -1.05)), s.mad(age, .10, .20), 1.20), s.ss(g, 0., .35))
    ge = s.new('ShaderNodeNewGeometry'); xyz = s.new('ShaderNodeSeparateXYZ'); s.nt.links.new(ge.outputs['Position'], xyz.inputs[0]); X, Y, Z = xyz.outputs; X = s.m('ABSOLUTE', X); zf = s.mad(zf, 10., -10.); rho = s.m('SQRT', s.m('ADD', s.m('MULTIPLY', X, X), s.m('MULTIPLY', Z, Z)))
    up = s.ss(s.m('SUBTRACT', Z, zf), .01, .30); dr = s.ss(rho, 2.50, 2.78); mo = s.m('MAXIMUM', s.ss(Z, -1.0, -.75), s.ss(X, 4.70, 4.94, 1., 0.)); mo = s.fmix(s.ss(mouth, .6, .9), 1., mo); al = s.m('MULTIPLY', s.m('MULTIPLY', d, oi.outputs['Alpha']), s.m('MULTIPLY', up, s.m('MULTIPLY', dr, mo)), clamp=True)
    near = [s.m('ABSOLUTE', s.m('SUBTRACT', Y, y_ + v_)) for y_, v_ in zip(tl.BOLT_Y, (1.22, -1.22, -1.22, -1.41))]; near = s.m('MINIMUM', s.m('MINIMUM', near[0], near[1]), s.m('MINIMUM', near[2], near[3])); e_ = s.m('SUBTRACT', X, 4.72); f_ = s.m('ADD', Z, .70)
    q2 = s.m('ADD', s.m('MULTIPLY', near, near), s.m('ADD', s.m('MULTIPLY', e_, e_), s.m('MULTIPLY', f_, f_))); lit = s.fmix(s.ss(mouth, .1, .4), 1., s.m('MULTIPLY', s.m('MINIMUM', s.m('MAXIMUM', s.m('DIVIDE', s.m('SQRT', q2), 1.4), .15), 1.), .68))      # bolt dust near its lamp: held to less than half of the lit bolt
    col = s.mix(lit, (0., 0., 0.), (.40, .365, .325)); prev = None
    for k, nrm in enumerate((None, (0, 0, 1))):
        for t in ('ShaderNodeBsdfDiffuse', 'ShaderNodeBsdfTranslucent'):
            b = s.new(t); s.nt.links.new(col, b.inputs[0])
            if nrm: cn = s.new('ShaderNodeCombineXYZ'); [setattr(cn.inputs[i], 'default_value', float(nrm[i])) for i in range(3)]; s.nt.links.new(cn.outputs[0], b.inputs['Normal'])
            if prev: a = s.new('ShaderNodeMixShader'); cnt = k * 2 + (1 if 'Trans' in t else 0); a.inputs[0].default_value = 1 / (cnt + 1); s.nt.links.new(prev, a.inputs[1]); s.nt.links.new(b.outputs[0], a.inputs[2]); prev = a.outputs[0]
            else: prev = b.outputs[0]
    tr = s.new('ShaderNodeBsdfTransparent'); mx = s.new('ShaderNodeMixShader'); s.nt.links.new(al, mx.inputs[0]); s.nt.links.new(tr.outputs[0], mx.inputs[1]); s.nt.links.new(prev, mx.inputs[2]); o = s.new('ShaderNodeOutputMaterial'); s.nt.links.new(mx.outputs[0], o.inputs[0]); return s.mat
def smoke(name, c, t0, L, life=2.3, st=1.):
    """L = [(place, velocity, first radius, growth, height of the floor below or -10, 1 if it comes out of the mouth of a guide, density, delay)], st: how far it is drawn out along its flight. Few and big: every layer the camera looks through costs time"""
    me = bpy.data.meshes.get('wisp')
    if not me: me = bpy.data.meshes.new('wisp'); me.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)]); me.materials.append(mat('smoke'))
    O = []
    for j, (p, v, s0, gr, zf, mo, op, de) in enumerate(L): o = ghost(add(f'dustwisp_{name}{j}', me, c), True, False, False, False); dyn(o); o.color = (0., (zf + 10) / 10, mo, 0.); dynval(o, 'color', 3); dynval(o, 'color', 0); dynval(o, 'hide_render'); O.append((o, Vector(p), Vector(v), s0 / st ** .5, gr / st ** .5, op, de, st))
    G.setdefault('smoke', []).append((t0, O, life))
def pose_smoke(t):
    if not G.get('smoke'): return
    import cam; eye = cam.state(t)[0]
    for t0, O, life in G['smoke']:
        for o, p, v, s0, gr, op, de, st in O:
            u = t - t0 - de; on = 0 <= u < life; u = clamp(u, 0., life); d = .26 * (1 - math.exp(-10. * u)) + .26 * (1 - math.exp(-1.7 * u)); w = s0 + gr * (.40 * (1 - math.exp(-9. * u)) + .60 * (1 - math.exp(-1.5 * u))); q = p + v * d * (.60 + .55 * (st - 1)) + Vector((0, 0, .05 * u - .05 * u * u)); D = eye - q; n = D.length; D /= n
            f = v - D * v.dot(D); sl = f.length; f = f / sl if sl > 1e-4 else D.orthogonal().normalized(); X = f.cross(D)      # the card looks at the camera and its long side lies along the flight
            o.location = q; o.scale = (w, w * st ** .5 + sl * d * .80 * st, 1.); o.rotation_quaternion = Matrix((X, f, D)).transposed().to_quaternion()
            al = op * ease(u, 0., .035) * (1 - u / life) ** 1.5 * (1 + (w / s0 - 1) * .30) ** -1 * ease(n, .7, 2.6); al = max(0., al - .02); o.color[3] = al; o.color[0] = u; o.hide_render = not (on and al > 0)
def bolt_smoke(i, y, k, up=1.):
    r = rng('machine', 'wisps', i); u = lambda a, b: float(r.uniform(a, b)); L = []
    for sx, q in ((1, 1.), (-1, .5)):
        for j in range(round(7 * q)): L.append(((sx * 4.84, y + (j + .5) / round(7 * q) * 2.1 - 1.05 + u(-.1, .1), -1.34), (-sx * u(.5, 2.4), u(-.7, .7), u(1.2, 3.8)), u(.22, .36), u(.45, .95), -1.45, 1., k * u(.6, 1.), u(0, .04)))      # out of the gap above the bolt
        for j in range(round(4 * q)): w = -1. if j % 2 else 1.; L.append(((sx * 4.84, y + w * 1.12, u(-2.7, -1.6)), (-sx * u(.6, 2.2), w * u(.3, 1.1), u(.4, 2.0)), u(.22, .34), u(.45, .85), -10., 1., k * u(.5, .9), u(0, .04)))      # out of the gaps beside it
        for j in range(round(5 * q)): L.append(((sx * u(5.3, 8.7), y + u(-1.2, 1.2), -.66), (u(-.4, .4), u(-.4, .4), u(.6, 2.0)), .30, u(.5, 1.0), -.72, .5, k * u(.35, .7), u(0, .04)))      # shaken off the roof
        for j in range(round(4 * q)): L.append(((sx * u(2.4, 3.1), y + u(-1.0, 1.0), -1.36), (sx * u(.4, 1.6), u(-.6, .6), u(.8, 2.5)), u(.18, .30), u(.4, .8), -1.45, .5, k * u(.5, .9), u(0, .03)))      # squeezed out where saddle and drum meet
    if up != 1.: L = [(p, (v[0], v[1], v[2] * up), s0 * 1.25, gr * 1.1, zf, mo, op, de) for p, v, s0, gr, zf, mo, op, de in L]
    return L
def puffs(c):
    seg = G['seg']; new = seg in ('new', 'up'); u_ = lambda r, a, b: float(r.uniform(a, b))
    for i, y in enumerate(tl.BOLT_Y):
        if seg in ('swap', 'up') and i < 3: continue
        r = rng('machine', 'puffs', i); J = []
        for sx in (-1, 1):
            q = 1. if sx > 0 else .35
            for j in range(16): v = y + u_(r, -1., 1.); J.append(((sx * 4.93, v, -1.42), (.05, .10, .03), (-sx * u_(r, .3, 2.6), u_(r, -.7, .7), u_(r, .5, 3.4)), .30, q * u_(r, .4, 1.8)))      # jets out of the gap above the bolt
            for j in range(7): v = -1.04 if r.random() < .5 else 1.04; J.append(((sx * 4.93, y + v, u_(r, -3., -1.5)), (.05, .03, .12), (-sx * u_(r, .4, 2.4), v * u_(r, .1, .9), u_(r, .1, .9)), .20, q * u_(r, .3, 1.1)))      # out of the gaps beside it
            for j in range(12): J.append(((sx * u_(r, 5.1, 9.0), y + u_(r, -1.4, 1.4), -.70), (.32, .25, .01), (u_(r, -.3, .3), u_(r, -.3, .3), u_(r, .35, 1.7)), .24, q * u_(r, .3, 1.0)))      # shaken off the roof
            for j in range(10): J.append(((sx * u_(r, 2.6, 4.8), y + u_(r, -.95, .95), -1.42), (.30, .12, .01), (u_(r, -.2, .2), u_(r, -.2, .2), u_(r, .3, .9)), .14, q * u_(r, .3, .8)))      # off the back of the bolt itself
            for j in range(8): a = math.radians(u_(r, -62, -28)); J.append(((sx * 2.53 * math.cos(a), y + u_(r, -1.3, 1.3), 2.53 * math.sin(a)), (.04, .16, .04), (sx * u_(r, .3, 1.7), u_(r, -.5, .5), u_(r, -.2, .5)), .2, q * u_(r, .4, 1.2)))      # squeezed out between saddle and drum
        powder(f'dust_bolt{i}', c, (tl.BOLT_OUT if new else tl.BOLT_IN)[i], J, 40000 if new else 90000); smoke(f'bolt{i}', c, (tl.BOLT_OUT if new else tl.BOLT_IN)[i], bolt_smoke(i, y, 1.0 if new else .66, 1.55 if new else 1.), 1.7, 1.7)
    if new: return
    r = rng('machine', 'part'); n = 60000; a = r.uniform(0, 2 * math.pi, n); w = np.clip(.5 + .5 * np.sin(a * 7 + 1) * np.sin(a * 3) + .3 * np.sin(a * 17), .05, 1.4) * r.uniform(.1, 1., n); P = np.stack([2.56 * np.cos(a), 6.99 + 0 * a, 2.56 * np.sin(a)], 1) + r.normal(0, .05, (n, 3)); V = np.stack([.25 * w * np.cos(a), -.7 * w, .25 * w * np.sin(a) - .15], 1) + r.normal(0, .10, (n, 3)); powder('dust_part', c, 15.17, (P, V), 0, 1.8)
    smoke('part', c, 15.17, [((2.62 * math.cos(a), 6.95, 2.62 * math.sin(a)), (.45 * math.cos(a), -u_(r, .4, 1.3), .45 * math.sin(a) - .15), .24, u_(r, .4, .8), -10., .5, u_(r, .20, .40), 0.) for a in np.radians(np.arange(0, 360, 20) + r.uniform(-7, 7, 18))], .72, 1.5)
    if seg == 'swap': return
    r = rng('machine', 'stop'); n = 240000; w_ = lambda a, y, k: np.sin(a * 5.1 + y * 1.7 + k) * np.sin(y * 3.3 - a * 2.3 + 2 * k) + .6 * np.sin(y * 7.9 + a * 9.1 + 3 * k) * np.sin(a * 13. - y * 4.1 + k)      # the dead stop: 365 plates let go of their dust, thick here and thin there, and every roof jumps
    a = r.uniform(-2.3, 2.2, n); y = r.uniform(7.05, 28.95, n); k_ = w_(a, y, 0.) + r.normal(0, .5, n) > -.05; a, y = a[k_], y[k_]; m = len(a); w = np.clip(1.5 + 1.1 * w_(a, y, 1.), .15, 3.4) * r.uniform(.15, 1., m); o_ = np.abs(r.normal(0, .35, m)) + .5 * np.clip(w_(a, y, 2.), 0, 1)
    P = np.stack([2.515 * np.cos(a), y, 2.515 * np.sin(a)], 1); V = np.stack([w * np.sin(a) + o_ * np.cos(a), r.normal(0, .12, m) + .3 * w_(a, y, 4.), -w * np.cos(a) + o_ * np.sin(a)], 1)
    n = 70000; x = r.uniform(5.0, 9.4, n); y = np.array(tl.BOLT_Y)[r.integers(0, 4, n)] + r.uniform(-1.6, 1.6, n); P2 = np.stack([x, y, np.full(n, -.70)], 1); V2 = np.stack([r.normal(0, .16, n), r.normal(0, .16, n), np.clip(.8 + .7 * w_(x, y, 5.), .1, 2.) * r.uniform(.2, 1.2, n)], 1); powder('dust_stop', c, 12.0, (np.concatenate([P, P2]), np.concatenate([V, V2])), 0, 2.6); L = []
    for j in range(54): a = math.radians(-78 + 160 * (j + u_(r, 0, 1)) / 54); w = u_(r, 1.2, 3.6); L.append(((2.62 * math.cos(a), u_(r, 7.3, 28.7), 2.62 * math.sin(a)), (w * math.sin(a) + 1.1 * math.cos(a), u_(r, -.3, .3), -w * math.cos(a) + 1.0 * math.sin(a)), u_(r, .36, .66), u_(r, .8, 1.5), -10., 0., u_(r, .75, 1.25), 0.))
    for y in tl.BOLT_Y[1:]: L += [((u_(r, 5.2, 9.0), y + u_(r, -1.3, 1.3), -.66), (u_(r, -.2, .2), u_(r, -.2, .2), u_(r, .8, 2.4)), .32, u_(r, .6, 1.2), -.72, 0., u_(r, .6, 1.1), 0.) for q in range(6)]
    smoke('stop', c, 12.0, L, 2.4)
def dropped(c):
    """flakes thrown off the drum when it stops dead: they keep the speed the plates had"""
    if G['seg'] in ('swap', 'new', 'up'): return
    r = rng('machine', 'dropped'); n = 5200; a = r.uniform(-2.9, 1.9, n); P = np.stack([2.51 * np.cos(a), r.uniform(7.1, 28.9, n), 2.51 * np.sin(a)], 1); w = 3.45 * r.uniform(.25, 1., n); V = np.stack([w * np.sin(a) + r.exponential(.35, n) * np.cos(a), r.normal(0, .25, n), -w * np.cos(a) + r.exponential(.35, n) * np.sin(a)], 1); grit('grit_drum', c, P, V, .004 + .016 * r.random(n) ** 3, 'chalk', 12.0)
    n = 2600; P = np.stack([r.uniform(4.95, 9.2, n), np.array(tl.BOLT_Y[1:])[r.integers(0, 3, n)] + r.uniform(-1.6, 1.6, n), np.full(n, -.70)], 1); V = np.stack([r.normal(0, .25, n), r.normal(0, .25, n), .35 + r.exponential(.55, n)], 1); grit('grit_roofs', c, P, V, .004 + .012 * r.random(n) ** 3, 'chalk', 12.0)
def pose_grit(t):
    pose_smoke(t)
    for t0, (v, g, k0), o, life, k, fall in G.get('powder', []):      # outside its time the dust is not drawn, and its numbers stand still, so that motion blur never smears it
        u = t - t0; o.hide_render = not 0 <= u < life; u = clamp(u, 0., life); d = (1 - math.exp(-k * u)) / k; v.value = d * 1.7; g.value = fall * (u - d); k0.value = max(1 - ease(u, 0., .09), ease(u, .25 * life, life))
    for t0, (v, g), o in G.get('grit', []):
        u = t - t0; o.hide_render = not 0 <= u < 1.6; u = clamp(u, 0., 1.75); d = (1 - math.exp(-1.1 * u)) / 1.1; v.value = d; g.value = d * d
def pose_bolts(t):
    for o, i, sx, y in G.get('bolts', []):
        u = t - tl.BOLT_IN[i]; back = .030 * math.exp(-9.5 * u) * abs(math.sin(24. * u)) if 0 < u < 1.2 else 0.      # it slams, springs back three centimetres, settles
        o.location = (sx * (2.6 * (1 - tl.bolt(t, i)) + back), y, -.006 * math.exp(-9. * u) * math.sin(51. * u) if 0 < u < 1.2 else 0.)
    pose_grit(t)

# ================================================================== the bed
def bed(c, y0=-45., y1=45.):
    k = Kit('bed', c); ZT = -4.2; r = rng('machine', 'bed'); m = 'bedp'
    for sx in (-1, 1):
        W = I4 if sx > 0 else MX
        for a in np.arange(y0, y1 - .1, 10.):
            yc = a + 5; k.box(1.62, 9.98, 2.82, (7.5, yc, -5.70), m, W, ch=.008, w=.05); k.box(2.0, 9.985, .085, (7.5, yc, ZT - .043), m, W, ch=.012, w=.05); k.box(2.0, 9.985, .085, (7.5, yc, -7.157), m, W, ch=.012, w=.05)
            for i in range(8):
                y = a + .62 + i * 1.25
                for d in (-1, 1): k.slab('XZ', [(7.5 + d * .80, -4.285), (7.5 + d * .985, -4.285), (7.5 + d * .985, -4.5), (7.5 + d * .93, -4.65), (7.5 + d * .93, -6.75), (7.5 + d * .985, -6.9), (7.5 + d * .985, -7.115), (7.5 + d * .80, -7.115)], y - .016, .032, m, W, ch=.006, w=.02); k.weld([(7.5 + d * .815, y + .022, -7.1), (7.5 + d * .815, y + .022, -4.3)], .013, W, m, .07)
            if a > y0:   # splice: two faces and a lid with rows of bolts
                k.box(1.5, 1.1, .03, (7.5, a, ZT + .015), m, W, ch=.006, w=.025)
                for d in (-1, 1):
                    k.box(.03, 1.0, 1.9, (7.5 + d * .825, a, -5.7), m, W, ch=.006, w=.025)
                    for v in (-.38, -.14, .14, .38): k.bolt((7.5 + d * .62, a + v, ZT + .03), (0, 0, 1), .07, M=W); k.bolt((7.5 + d * .25, a + v, ZT + .03), (0, 0, 1), .07, M=W); [k.bolt((7.5 + d * .84, a + v, -6.5 + j * .27), (d, 0, 0), .07, M=W) for j in range(7)]
            for d in (-1, 1): k.weld([(7.5 + d * .82, a, -4.295), (7.5 + d * .82, a + 9.9, -4.295)], .016, W, m, .08)
            hatch(k, W @ T(6.685, a + 5.0, -5.72) @ RY(-90) @ RZ(0) @ Matrix(((0, 1, 0, 0), (1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1))) , 1.0, 1.6) if False else hatch(k, W @ T(6.685, a + 4.985, -5.72) @ Matrix(((0, 0, -1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), .74, 1.5)
        rail(k, [(9.70, y0, ZT), (9.70, y1, ZT)], W); k.box(.09, y1 - y0, .16, (9.66, (y0 + y1) / 2, ZT - .10), m, W, ch=.008, w=.02)
        for y in np.arange(y0 + 1.2, y1, 2.5): k.slab('XZ', [(8.46, ZT - .10), (9.68, ZT - .10), (9.68, ZT - .22), (8.46, ZT - .95)], y - .02, .04, m, W, ch=.006, w=.02)
        for j, (x, z, q) in enumerate(((6.42, -4.55, .085), (6.42, -4.78, .055), (6.44, -4.94, .035), (6.44, -5.04, .035))):   # pipes on the inner side, a conduit bundle on the right
            mm = ('red' if sx > 0 else 'dark') if j == 0 else 'galv' if j == 1 else 'dark'; k.tube([(x, y0, z), (x, y1, z)], q, mm, W, 12, oil=.0)
            if j == 0: [k.lathe([(q, -.05), (q * 1.9, -.05), (q * 1.9, .05), (q, .05)], 'mill', W @ T(x, y, z), 'Y', 20, .006, .015) for y in np.arange(y0 + 3.2, y1, 6.)]
        for y in np.arange(y0 + .6, y1, 2.5): k.box(.05, .06, .72, (6.33, y, -4.80), 'galv', W, ch=.005, w=.012); k.box(.36, .06, .03, (6.5, y, -4.43), 'galv', W, ch=.005, w=.012)
    # cross beams, pans between them, a service catwalk under the drum's back
    ys = [-41, -36, -31, -26, -21, -11, -5.5, -1, 3.2] + [y + d for y in tl.BOLT_Y for d in (-1.15, 1.15)] + [30.5, 33.2, 38.6, 42.5]
    for y in sorted(ys):
        for z, w, th in ((-4.62, .62, .06), (-5.98, .62, .06)): k.box(13.3, w, th, (0, y, z), m, ch=.008, w=.035)
        k.box(13.3, .035, 1.32, (0, y, -5.30), m, ch=.004, w=.02)
        for x in np.arange(-6., 6.1, 1.5): k.box(.028, .56, 1.30, (x, y, -5.30), m, ch=.005, w=.02)
    for a, b in ((-4.8, -1.7), (-.3, 2.5), (12.25, 13.75), (17.25, 18.75), (22.25, 23.75), (8.9, 9.2), (30.9, 32.8)):
        if b - a < 1: continue
        yc, L = (a + b) / 2, b - a; k.box(4.6, L, .02, (0, yc, -4.60), 'pan', ch=.004, w=.02)
        for d in (-1, 1): k.box(4.64, .02, .17, (0, yc + d * L / 2, -4.52), 'dark', ch=.004, w=.015); k.box(.02, L, .17, (d * 2.31, yc, -4.52), 'dark', ch=.004, w=.015)
        k.pipe([(1.9, yc, -4.6), (1.9, yc, -4.9), (6.3, yc, -5.02)], .04, 'dark')
    # pillow blocks for the shaft
    for y in (-10.6, -18.2, -31., -42., 39.6, 43.2):
        k.slab('XZ', fil([(-3.3, -4.35), (3.3, -4.35), (3.3, -3.7), (2.6, -3.1), (2.45, 0)] + arc(2.35, 8, 172, 25) + [(-2.45, 0), (-2.6, -3.1), (-3.3, -3.7)], [.05, .05, .15, .4, 0] + [0] * 25 + [0, .4, .15], 4), y - .7, 1.4, 'cast', ch=.03, w=.08, pocket=(.26, .06)); k.box(13.0, 1.9, .32, (0, y, -4.45), 'cast', ch=.03, w=.07)
        for d in (-1, 1):
            k.lathe([(1.54, 0), (2.0, 0), (2.0, .10), (1.86, .16), (1.86, .22), (1.54, .22)], 'bronze', T(0, y + d * .7, 0) @ (I4 if d > 0 else MY), 'Y', 72, .01, .03, oil=.6); k.ringbolts(1.93, 18, y + d * .82, d, .075)
            for v in (-.4, .4): k.box(.44, .36, .30, (d * 2.62, y + v, .02), 'cast', ch=.02, w=.04); k.bolt((d * 2.62, y + v, .17), (0, 0, 1), .20)
            for v in (-.55, .55): k.bolt((d * 2.98, y + v, -3.62 if False else -4.28), (0, 0, 1), .14); k.bolt((d * 4.6, y + v * 1.3, -4.29), (0, 0, 1), .14)
        k.lathe([(1e-3, 0), (.10, 0), (.10, .10), (.05, .13), (.05, .34), (1e-3, .34)], 'bronze', T(0, y, 2.34), 'Z', 18)
    k.done()
    # gratings: one square metre, copied
    g = Kit('grate', coll('machine_src')); w = 1.16
    for i in range(34): x = -w / 2 + i * w / 33; g.put(*box(.006, 1.0, .040, (x, 0, -.02)), 'galv', wear=.3)
    for i in range(10): g.put(*box(w, .007, .012, (0, -.45 + i * .1, -.006)), 'galv', wear=.3)
    src = g.done(); scatter('walk', src, [T(sx * 9.08, y, ZT + .0) for sx in (-1, 1) for y in np.arange(y0 + .5, y1, 1.0)], c)
    clutter(c)
def clutter(c):
    k = Kit('things', c); ZT = -4.2
    # thermos and cup, hard hat, toolbox, rag, bucket, coil of rope, crate, oil cans: left girder top near the camera
    def thermos(M): k.lathe([(1e-3, 0), (.05, 0), (.05, .22), (.046, .235), (.034, .25)], 'red', M, 'Z', 24, .004, .01); k.lathe([(.040, .245), (.042, .32), (.036, .33), (1e-3, .33)], 'steelcup', M, 'Z', 24, .004, .008); k.lathe([(.001, .004), (.036, .004), (.040, .07), (.043, .07), (.040, 0), (.001, 0)], 'steelcup', M @ T(.16, .05, 0), 'Z', 20, .001, .002)
    def hat(M):
        k.lathe([(.135, 0), (.128, .05), (.105, .10), (.06, .135), (.001, .148)], 'cream', M @ Matrix.Diagonal((1, 1.18, 1, 1)), 'Z', 28, ang=80); k.lathe([(.13, .004), (.165, -.006), (.166, .002), (.13, .014)], 'cream', M @ Matrix.Diagonal((1, 1.22, 1, 1)), 'Z', 28, .002, .004)
        for x in (-.03, .03): k.tube([(x, .16 * math.cos(a) * 1.0, .145 * math.sin(a) + .004) for a in np.linspace(.15, 2.99, 14)], .008, 'cream', M, 6)
    thermos(T(-6.95, 6.6, ZT)); hat(T(-7.2, 8.0, ZT) @ RZ(35)); thermos(T(7.0, 12.9, ZT)); hat(T(6.95, 18.0, ZT) @ RZ(-60))
    k.box(.52, .24, .22, (-7.6, 7.3, ZT + .11), 'red', T(-7.6, 7.3, 0) @ RZ(20) @ T(7.6, -7.3, 0), ch=.01, w=.02); k.tube([(-7.75, 7.3, ZT + .22), (-7.75, 7.3, ZT + .30), (-7.45, 7.3, ZT + .30), (-7.45, 7.3, ZT + .22)], .010, 'steelcup', T(-7.6, 7.3, 0) @ RZ(20) @ T(7.6, -7.3, 0), 6)
    for i in range(7): k.tube([((.30 - .012 * i) * math.cos(a) - 7.7, (.30 - .012 * i) * math.sin(a) + 5.2, ZT + .03 + .035 * i + .008 * math.sin(3 * a + i)) for a in np.linspace(0, 6.283, 30)[:-1]], .018, 'cream', closed=True, seg=7)
    for x, y in ((-7.0, 13.0), (-7.9, 12.8), (7.8, 7.6)): k.lathe([(1e-3, 0), (.14, 0), (.15, .32), (.156, .33), (.145, .33), (.135, .03), (1e-3, .03)], 'galv', T(x, y, ZT), 'Z', 26, .003, .01); k.tube([(x + .15 * math.cos(a), y + .02, ZT + .31 + .16 * math.sin(a)) for a in np.linspace(0, 3.14, 12)], .005, 'galv', seg=5)
    for i, (x, y) in enumerate(((-7.2, 3.6), (-7.75, 3.9), (-7.3, 4.3), (7.4, 5.4), (7.9, 5.7))): k.lathe([(1e-3, 0), (.29, 0), (.29, .02), (.283, .03), (.283, .28), (.292, .30), (.283, .32), (.283, .57), (.292, .59), (.283, .61), (.283, .86), (.29, .87), (.29, .89), (.27, .89), (.27, .87), (1e-3, .87)], ('dark', 'cast', 'red', 'cast', 'dark')[i], T(x, y, ZT) @ RZ(i * 50), 'Z', 36, .003, .012, oil=.15)
    k.box(1.2, .8, .05, (-7.5, 23.0, ZT + .12), 'galv', ch=.006, w=.02); [k.box(.10, .8, .10, (-7.5 + d * .5, 23.0, ZT + .05), 'galv', ch=.006, w=.02) for d in (-1, 0, 1)]; k.box(.9, .6, .55, (-7.5, 23.0, ZT + .42), 'cast', ch=.015, w=.03, pocket=(.06, .01))
    zr = -.655; hat(T(7.0, 15.75, zr) @ RZ(120)); thermos(T(6.55, 20.95, zr) @ RZ(40))
    for (x, y, a, L_) in ((7.3, 19.95, 12, .95), (7.45, 10.2, -35, .8)):   # big open-end spanners
        M_ = T(x, y, zr + .002) @ RZ(a); k.prism(fil([(-L_ / 2, -.028), (L_ / 2 - .05, -.024), (L_ / 2 - .05, .024), (-L_ / 2, .028)], .01, 2), .022, 'bright', M_, ch=.004, w=.01)
        for e, r_ in ((-1, .085), (1, .068)): k.prism(arc(r_, 35, 325, 20) + [(r_ * .42, -r_ * .40), (-r_ * .35, -r_ * .40), (-r_ * .35, r_ * .40), (r_ * .42, r_ * .40)], .028, 'bright', M_ @ T(e * (L_ / 2 + .03), 0, -.002) @ RZ(180 if e < 0 else 15), ch=.004, w=.008)
    k.done()
    # small lamps on the bed: bulkhead fittings that make pools of light
    f = Kit('bedlamps', c)
    for i, (x, y, z) in enumerate(((-9.6, 4.0, -2.6), (-9.6, 13.0, -2.6), (-9.6, 23.0, -2.6), (-9.6, 32., -2.6), (9.6, 7.6, -2.6), (9.6, 18.0, -2.6), (9.6, 28.4, -2.6), (-9.6, -6., -2.6), (9.6, -6., -2.6), (-9.6, -22., -2.6), (9.6, -22., -2.6))):
        s = -1 if x < 0 else 1; f.tube([(x + s * .1, y, ZT), (x + s * .1, y, z + .2), (x + s * .06, y, z + .3), (x - s * .12, y, z + .3)], .024, 'galv', seg=8); f.lathe([(1e-3, .16), (.05, .16), (.06, .08), (.17, .0), (.175, -.03), (.165, -.03), (.05, .06), (1e-3, .06)], 'dark', T(x - s * .16, y, z + .16), 'Z', 24, .003, .01); f.lathe([(.001, .05), (.035, .04), (.045, 0), (.035, -.045), (.001, -.06)], 'warm', T(x - s * .16, y, z + .15), 'Z', 14, ang=90); L = lamp(f'bedlamp{i}', c, (x - s * .16, y, z + .06), 'SPOT', (x - s * 1.6, y, ZT), 330 * GAIN[0], .06, (1., .74, .46), 150, .5)
    f.done()

def caged(k, c, name, pos, aim, watt, back, angle=125, color=(1., .74, .46)):
    """caged bulkhead lamp: closed cap at the back (from above it is only a dark lid), warm glass, wire cage, an arm and a conduit. The light starts in front of the cage and only goes forward"""
    pos, aim = Vector(pos), Vector(aim); d = (aim - pos).normalized(); M = T(*pos) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    k.lathe([(1e-3, -.13), (.05, -.13), (.06, -.10), (.135, -.085), (.15, -.06), (.15, .012), (.135, .02), (.10, .02), (1e-3, .02)], 'cast', M, 'Z', 28, .004, .012); k.lathe([(.001, .125), (.04, .118), (.07, .092), (.082, .05), (.082, .012), (.001, .012)], 'warm', M, 'Z', 18, ang=90)
    for a in range(6): q = a * math.pi / 3; k.tube([(r_ * math.cos(q), r_ * math.sin(q), z_) for r_, z_ in ((.118, .015), (.116, .08), (.09, .135), (.045, .155), (0., .16))], .006, 'galv', M, 5)
    for r_, z_ in ((.118, .055), (.098, .125)): k.tube([(r_ * math.cos(q), r_ * math.sin(q), z_) for q in np.arange(20) * math.pi / 10], .005, 'galv', M, 5, closed=True)
    for a in range(4): q = (a + .5) * math.pi / 2; k.bolt(M @ Vector((.128 * math.cos(q), .128 * math.sin(q), .02)), tuple(d), .018)
    e = pos - d * .12; back = [Vector(b) for b in back]; k.tube([tuple(e)] + [tuple(b) for b in back], .022, 'galv', seg=8); k.box(.12, .16, .02, tuple(back[-1]), 'galv', ch=.004, w=.01)
    L = lamp(name, c, pos + d * .20, 'SPOT', aim, watt * GAIN[0], .05, color, angle, .7); return L
def service(c):
    """where somebody has to work on the outside of the right-hand girder: three caged lamps under the walkway, each on something worth lighting (door, bolted splice, door), and one on its lower edge that shines along the underside of the cross beams. The camera sees them only while it swings up past the machine, 40.1 to 41.1"""
    if G['seg'] not in ('rise', 'new'): return
    k = Kit('service', c); ZT = -4.2
    for y in (19.985, 29.985): hatch(k, T(8.315, y, -5.72) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), .74, 1.5)
    for i, y in enumerate((19.95, 24.95, 29.95)):
        caged(k, c, f'service{i}', (9.22, y, -4.66), (8.32, y - .15, -6.0), 95, [(9.50, y, -4.42), (9.62, y, -4.40)])
    k.tube([(9.58, 12., -4.44), (9.58, 38., -4.44)], .016, 'dark', seg=7)      # their cable, clipped to the edge of the walkway
    for y in np.arange(12.6, 38, 1.25): k.box(.05, .03, .05, (9.58, y, -4.42), 'galv', ch=.003, w=.008)
    caged(k, c, 'service3', (5.7, 29.1, -6.95), (3.2, 34.5, -5.7), 420, [(6.2, 29.0, -7.05), (6.56, 29.0, -7.10)], 110)      # behind the drum, so that nothing of it reaches the belly of 2027
    k.done()

# ================================================================== the calls
ALL = ('axle', 'brakes', 'bed', 'service', 'bolts', 'crane')
def build(seg='all', only=None, lamps=1.0):
    global NL; NL = 184 if seg in ('rise', 'new', 'up') else 118      # 2027 comes down from twice as high
    only = only or ALL; G.clear(); STAT.clear(); BEND.clear(); SRC.clear(); mat.names = {}; GAIN[0] = lamps; G['seg'] = seg; c = coll('machine')
    for g in only: globals()[g](coll('machine_' + g, c))
    lc = bpy.context.scene.collection.children.get('machine_src')
    G['only'] = only; print('[machine] points', sum(STAT.values()), dict(sorted(STAT.items(), key=lambda x: -x[1])[:8]), flush=True); return c
def pose(t):
    for g in G['only']:
        f = globals().get('pose_' + g)
        if f: f(t)
    if 'bed' in G['only']:
        n = mat('pan').node_tree.nodes; a = 0.
        for tj, st in tl.JOLTS:
            if 0 <= t - tj < 3.2: a += st * math.exp(-(t - tj) * 2.2) * ease(t - tj, 0, .14) * (1 - ease(t - tj, 2.2, 3.2))
        n['shiver'].outputs[0].default_value = .5 * a; n['phase'].outputs[0].default_value = -t * 26
