"""World 4 helper: the iron lantern that holds the flame. Built in centimetres round the flame's middle (flame radius 15.6, kept clear to 15.8), front towards -y,
then shrunk by 100 and turned to face the camera. Six sides: the two front ones are a pair of doors, standing open, so nothing crosses the flame."""
from w4_life import *
import w4_mats
from w4_mats import H
KEEP = 15.85
PV = [np.array([27 * math.cos(math.radians(a)), 27 * math.sin(math.radians(a)), 0]) for a in (330, 30, 90, 150, 210)]      # posts; the sixth corner (270, towards the camera) is the doorway
hexa = lambda r, n=1: np.array([[r * math.cos(math.radians(270 + 60 * k)), r * math.sin(math.radians(270 + 60 * k))] for k in range(6)])
def polar(r, deg, z=0.0): a = math.radians(deg); return np.array([r * math.cos(a), r * math.sin(a), z])

# ---------------------------------------------------------------- materials, centimetres
def lantern_mats(W, M):
    def mat(name, view):
        def deco(f): M[name] = W.mat(name, lambda n: f(H(n))); M[name].diffuse_color = srgb(view); return f
        return deco
    def radial(h):      # how squarely a face looks away from the flame: 1 outside and cold, -1 inside and warm
        o = h.obj(); g = h.n('ShaderNodeVectorTransform', {0: h.n('ShaderNodeNewGeometry').outputs['Normal']}, vector_type='NORMAL', convert_from='WORLD', convert_to='OBJECT').outputs[0]; u = h.n('ShaderNodeVectorMath', {0: o}, operation='NORMALIZE').outputs[0]; return h.n('ShaderNodeVectorMath', {0: h.n('ShaderNodeVectorMath', {0: g}, operation='NORMALIZE').outputs[0], 1: u}, operation='DOT_PRODUCT').outputs['Value']
    def wear(h, rad=.16):      # bright where an edge has been rubbed
        g = h.n('ShaderNodeNewGeometry').outputs['Normal']; b = h.n('ShaderNodeBevel', {'Radius': h.m('MULTIPLY', h.size(), rad)}, samples=4).outputs[0]; return h.mr(h.n('ShaderNodeVectorMath', {0: g, 1: b}, operation='DOT_PRODUCT').outputs['Value'], .985, .86)
    def forged(h, snow=True):
        o = h.obj(); z = h.xyz(o)[2]; ham = h.vor(o, .85, 'SMOOTH_F1'); f = h.noise(o, 1.6, 6, .68); pit = h.noise(o, 6.0, 4, .7); rust = h.mr(h.m('ADD', f, h.m('MULTIPLY', h.m('SUBTRACT', h.noise(h.map(o, (1.2, 1.2, .18)), 1.0, 4), .5), .5)), .52, .70)
        c = h.mix(h.noise(o, .7, 3), '221f1e', '39332f'); c = h.mix(h.m('MULTIPLY', rust, .75), c, h.mix(pit, '5a3119', '8a5026')); r = h.mix(rust, (.42, .42, .42, 1), (.85, .85, .85, 1)); e = h.m('MULTIPLY', wear(h), h.mr(pit, .3, .6)); c = h.mix(h.m('MULTIPLY', e, .8), c, 'a89a8a')
        out = radial(h); soot = h.m('MULTIPLY', h.mr(z, 14.0, 27.0), h.mr(out, .25, -.2)); c = h.mix(h.m('MULTIPLY', soot, .85), c, '0c0a09'); me = h.m('MULTIPLY', .92, h.m('SUBTRACT', 1.0, h.m('MULTIPLY', h.m('MAXIMUM', rust, soot), .9)))
        bh = h.m('ADD', h.m('MULTIPLY', ham, .10), h.m('ADD', h.m('MULTIPLY', pit, .035), h.m('MULTIPLY', h.m('MULTIPLY', rust, h.noise(o, 12, 3)), .05))); nb = h.bump(bh, 1.0); base = h.pbr(c, r, nb, metal=me, spec=.4)
        fr = h.noise(o, 3.2, 7, .78); cry = h.vor(o, 4.5, 'DISTANCE_TO_EDGE'); frost = h.mr(h.m('ADD', h.m('ADD', h.m('MULTIPLY', out, .34), h.m('MULTIPLY', h.m('SUBTRACT', fr, .5), 1.3)), h.mr(z, 10.0, -30.0, -.10, .14)), .16, .46, 0, .88)      # hoar on the cold side
        fs = h.pbr(h.mix(cry, 'dfe9f1', 'f6f9fb'), .65, h.bump(h.m('ADD', h.m('MULTIPLY', fr, .16), h.m('MULTIPLY', cry, .12)), 1.0), spec=.35, Sheen_Weight=.2); return h.n('ShaderNodeMixShader', {0: frost, 1: base, 2: fs}).outputs[0]
    mat('l_iron', '2d2926')(forged)
    @mat('l_gold', 'c8973c')
    def _(h):
        o = h.obj(); f = h.noise(o, .9, 6, .7); c = h.mix(h.mr(f, .3, .7), 'a06c26', 'e0ae55'); t = h.mr(h.noise(h.map(o, (1, 1, .25)), 1.1, 5, .7), .52, .72); c = h.mix(h.m('MULTIPLY', t, .7), c, '5b4a2c'); c = h.mix(h.m('MULTIPLY', wear(h, .12), .6), c, 'f3d089'); return h.pbr(c, h.mr(f, .3, .7, .20, .42), h.bump(h.m('ADD', h.m('MULTIPLY', h.noise(o, 5, 4), .03), h.m('MULTIPLY', h.vor(o, 1.1, 'SMOOTH_F1'), .04)), 1.0), metal=1.0)
    @mat('l_brass', 'b08a4a')
    def _(h):      # beaten brass kept polished by hand; tarnish only in the hollows
        o = h.obj(); f = h.noise(o, .6, 4, .55); c = h.mix(h.mr(f, .30, .75), 'b98a40', 'dcb468'); c = h.mix(h.mr(h.noise(o, 2.2, 5, .65), .60, .85, 0, .28), c, '6a4f28'); c = h.mix(h.m('MULTIPLY', wear(h, .10), .7), c, 'f9e3ae')
        return h.pbr(c, h.mr(h.noise(o, 1.6, 4, .6), .3, .7, .22, .36), h.bump(h.m('ADD', h.m('MULTIPLY', h.noise(o, 7, 3), .006), h.m('MULTIPLY', h.vor(o, 1.6, 'SMOOTH_F1'), .03)), 1.0), metal=.72, spec=.6)
    @mat('l_stone', '8d857b')
    def _(h):
        o = h.obj(); f = h.noise(o, .7, 7, .7); c = h.ramp(f, [(.3, '5f5851'), (.5, '8c8378'), (.72, 'b1a799')]); c = h.mix(h.mr(h.noise(h.map(o, (1, 1, .2)), 1.0, 4), .5, .75, 0, .5), c, '4d463f'); fr = h.mr(h.m('ADD', h.noise(o, 2.4, 6, .75), h.m('MULTIPLY', radial(h), .12)), .56, .70, 0, .7); return h.pbr(h.mix(fr, c, 'e4ecf2'), .88, h.bump(h.m('ADD', h.m('MULTIPLY', f, .35), h.m('MULTIPLY', h.noise(o, 5, 4), .05)), 1.0), spec=.25)
    @mat('l_floor', '4a3f36')
    def _(h):      # iron floor plates with a worn stud pattern, wax spilt on them, snow trodden in
        o = h.obj(); x = h.xyz(o); f = h.noise(o, 1.3, 6, .7); st = h.vor(h.map(o, (1, 1, 0)), .55, rand=0.0); stud = h.mr(st, .22, .34, 1, 0); c = h.mix(f, '2b2320', '5d4a3c'); c = h.mix(h.m('MULTIPLY', stud, .5), c, '8f7f6e'); r2 = h.m('SQRT', h.m('ADD', h.m('MULTIPLY', x[0], x[0]), h.m('MULTIPLY', x[1], x[1])))
        base = h.pbr(c, h.mr(f, .3, .7, .35, .7), h.bump(h.m('ADD', h.m('MULTIPLY', stud, .12), h.m('MULTIPLY', f, .10)), 1.0), metal=.75); wx = h.mr(h.m('ADD', h.noise(o, .34, 4, .55), h.mr(r2, 12.0, 24.0, .08, -.22)), .55, .58); wax = h.pbr('e8d2a2', .32, h.bump(h.m('MULTIPLY', h.noise(o, .6, 3), .3), 1.0), Subsurface_Weight=.6, Subsurface_Radius=(1, .5, .25), Subsurface_Scale=h.m('MULTIPLY', h.size(), 1.0))
        sn = h.mr(h.m('ADD', h.noise(o, .42, 6, .68), h.m('ADD', h.mr(r2, 20.0, 30.0, -.34, .16), h.mr(x[1], -10.0, -26.0, 0.0, .17))), .56, .76); s = h.n('ShaderNodeMixShader', {0: wx, 1: base, 2: wax}).outputs[0]; return h.n('ShaderNodeMixShader', {0: sn, 1: s, 2: h.pbr('eef2f6', .7, h.bump(h.noise(o, 2.0, 5), .3), Subsurface_Weight=.3, Subsurface_Scale=h.m('MULTIPLY', h.size(), .6))}).outputs[0]
    @mat('l_wax', 'e9d6a8')
    def _(h):      # tallow, honey inside: light sinks in near the flame
        o = h.obj(); z = h.xyz(o)[2]; f = h.noise(o, .6, 5, .6); c = h.mix(f, 'cfaa63', 'e2c68a'); c = h.mix(h.mr(h.noise(o, 1.8, 4), .62, .78, 0, .5), c, '9a7a4a'); gl = h.mr(z, -26.0, -18.2); gl = h.m('MULTIPLY', gl, gl)
        return h.pbr(c, .30, h.bump(h.m('ADD', h.m('MULTIPLY', h.noise(o, .9, 4), .16), h.m('MULTIPLY', h.noise(o, 6, 3), .012)), 1.0), spec=.5, Subsurface_Weight=1.0, Subsurface_Radius=(1.0, .46, .18), Subsurface_Scale=h.m('MULTIPLY', h.size(), 2.6), Emission_Color=srgb('ff9a3c'), Emission_Strength=h.m('MULTIPLY', gl, .20))
    @mat('l_pool', 'ffcf86')
    def _(h):      # melted tallow: clear amber and deep in the middle, a pale skin setting round the edge, specks of burnt wick
        o = h.obj(); x = h.xyz(o); r = h.m('SQRT', h.m('ADD', h.m('MULTIPLY', x[0], x[0]), h.m('MULTIPLY', x[1], x[1]))); wob = h.m('MULTIPLY', h.m('SUBTRACT', h.noise(o, .45, 5, .6), .5), 2.2); rr = h.m('ADD', r, wob); skin = h.mr(rr, 5.4, 7.2); lace = h.mr(h.noise(o, 1.7, 6, .72, .8), .46, .60)
        skin = h.m('MAXIMUM', h.mr(rr, 7.3, 8.1), h.m('MULTIPLY', h.mr(rr, 6.6, 7.6), lace)); c = h.ramp(h.m('DIVIDE', rr, 9.0), [(0, '140500'), (.30, '2b0f02'), (.60, '4a1f05'), (.82, '7a3c0a'), (1, 'b87828')]); ash = h.mr(h.noise(o, 3.3, 4, .75), .70, .76); c = h.mix(h.m('MULTIPLY', ash, h.mr(r, 1.5, 6.0, .9, .1)), c, '140b06')
        liquid = h.pbr(c, .07, h.bump(h.noise(o, .8, 3, .5), .05), spec=.22, Emission_Color=srgb('c24a08'), Emission_Strength=h.mr(r, .8, 4.0, .35, .0)); crust = h.pbr(h.mix(h.noise(o, 2.0, 4), 'c99d52', 'e0c283'), .38, h.bump(h.m('ADD', h.m('MULTIPLY', h.noise(o, 1.9, 5, .7), .22), h.m('MULTIPLY', lace, .06)), 1.0), spec=.5, Subsurface_Weight=.8, Subsurface_Radius=(1, .46, .18), Subsurface_Scale=h.m('MULTIPLY', h.size(), 1.2))
        return h.n('ShaderNodeMixShader', {0: skin, 1: liquid, 2: crust}).outputs[0]
    @mat('l_wick', '1a1210')
    def _(h): o = h.obj(); z = h.xyz(o)[2]; e = h.m('MULTIPLY', h.mr(z, -18.5, -16.2), h.mr(h.noise(o, 5, 4), .45, .65)); return h.pbr('14100e', .95, h.bump(h.noise(o, 6, 4), .12), Emission_Color=srgb('ff5a14'), Emission_Strength=h.m('MULTIPLY', e, 9.0))
    @mat('l_snow', 'f3f6fa')
    def _(h):
        o = h.obj(); f = h.noise(o, .8, 6, .62); g = h.noise(o, 9.0, 3, .6); return h.pbr(h.mix(f, 'e8eff6', 'f8f9fa'), .6, h.bump(h.m('ADD', h.m('MULTIPLY', f, .30), h.m('MULTIPLY', g, .035)), 1.0), spec=.35, Subsurface_Weight=.55, Subsurface_Radius=(.5, .8, 1.0), Subsurface_Scale=h.m('MULTIPLY', h.size(), .9), Sheen_Weight=.15)
    @mat('l_ice', 'b9d6e4')
    def _(h):
        o = h.obj(); b = h.bump(h.m('ADD', h.m('MULTIPLY', h.noise(h.map(o, (1, 1, 2.4)), 1.1, 3), .10), h.m('MULTIPLY', h.noise(o, 5, 3), .012)), 1.0); body = h.pbr(h.mix(h.noise(h.map(o, (3, 3, .4)), 1.0, 4), 'a9cfe0', 'f1f7fa'), .06, b, spec=.6, Subsurface_Weight=.8, Subsurface_Radius=(.5, .9, 1.0), Subsurface_Scale=h.m('MULTIPLY', h.size(), 1.4), Coat_Weight=1.0, Coat_Roughness=.02)
        cl = h.n('ShaderNodeBsdfRefraction', {'Color': (.93, .98, 1, 1), 'Roughness': .02, 'IOR': 1.12, 'Normal': b}).outputs[0]; return h.n('ShaderNodeMixShader', {0: h.mr(h.n('ShaderNodeLayerWeight', {'Blend': .35}).outputs[1], .1, .8, .35, .9), 1: cl, 2: body}).outputs[0]
    @mat('l_ember', 'ff9a40')
    def _(h): o = h.obj(); return h.n('ShaderNodeEmission', {0: h.mix(h.noise(o, .5, 3), 'ff7a28', 'ffb060'), 1: 1.5}).outputs[0]
    @mat('l_tongue', 'ffc060')
    def _(h): return h.n('ShaderNodeEmission', {0: srgb('ffa548'), 1: 7.0}).outputs[0]
    @mat('l_wood', '6b4a30')
    def _(h): o = h.obj(); c = h.mix(h.noise(h.map(o, (3, 3, .6)), 1.5, 4), '4a3220', '8d6a48'); return h.pbr(c, .75, h.bump(h.noise(h.map(o, (5, 5, .8)), 1.5, 4), .04), spec=.3)
    img = frost_image(); tex = bpy.data.images.new('W4_frost', 1024, 1024, alpha=False, float_buffer=False); tex.colorspace_settings.name = 'Non-Color'; px = np.ones((1024, 1024, 4), 'f4'); px[..., :3] = img; tex.pixels.foreach_set(px.ravel()); tex.pack()
    def pane(n):      # old glass: frost ferns grown in from the rim, melted clear in the middle by the flame, soot at the top
        h = H(n); uv = h.att('puv', 'Vector'); o = h.obj(); t = h.n('ShaderNodeSeparateColor', {0: n('ShaderNodeTexImage', {'Vector': uv}, image=tex, extension='EXTEND').outputs[0]}).outputs; fern, film = h.mr(t[0], .03, .42), t[1]
        gr = h.noise(o, 6.0, 4, .7); fr = h.m('MAXIMUM', h.m('MULTIPLY', fern, .95), h.m('MULTIPLY', film, h.mr(gr, .25, .75, .80, 1.2))); fr = h.m('MINIMUM', fr, .97); fz = h.n('ShaderNodeFresnel', {'IOR': 1.5}).outputs[0]; nb = h.bump(h.m('ADD', h.m('MULTIPLY', h.noise(o, .16, 2), .5), h.m('MULTIPLY', fern, .05)), 1.0)
        gl = n('ShaderNodeBsdfGlossy', {0: (1, 1, 1, 1), 'Roughness': .03, 'Normal': nb}); col = h.mix(fern, 'bccfdc', 'ffffff'); ice = n('ShaderNodeMixShader', {0: .62, 1: n('ShaderNodeBsdfDiffuse', {0: col, 'Normal': nb}), 2: n('ShaderNodeBsdfTranslucent', {0: col})}); mask = h.m('MAXIMUM', fr, h.m('MULTIPLY', fz, .9)); return mask, n('ShaderNodeMixShader', {0: h.m('DIVIDE', fr, h.m('MAXIMUM', mask, .001), clamp=True), 1: gl, 2: ice})
    M['l_glass'] = W.mat('l_glass', pane); M['l_glass'].diffuse_color = (.8, .9, 1, .4); return M

def frost_image(n=1024, seed=11):
    """Window frost: ferns that creep in from the rim of the pane, each a stem with side shoots at 60 degrees, and a thin film behind them. R = ferns, G = film."""
    rng = np.random.default_rng(seed); A = np.zeros((n, n), 'f4'); P, Wt = [], []
    def stem(p, a, L, w, lev, bend):
        k = max(3, int(L * n / 1.6)); t = np.linspace(0, 1, k); an = a + bend * t ** 1.3; st = L / k; x = p[0] + np.cumsum(np.cos(an)) * st; y = p[1] + np.cumsum(np.sin(an)) * st; P.append(np.c_[x, y]); Wt.append(w * (1 - t) ** .5 * (.7 + .3 * rng.random(k)))
        if lev == 0: return
        m = int(L / (.0185 if lev == 2 else .0105)); s0 = rng.random()
        for i in range(1, m):
            q = i / m; j = min(int(q * k), k - 1); l = L * (.42 if lev == 2 else .36) * (1 - q) ** .75 * min(1, q * 5) * rng.uniform(.65, 1.1)
            if l * n < 3: continue
            for sg in (-1, 1): stem((x[j], y[j]), an[j] + sg * math.radians(58 + rng.normal(0, 4)), l, w * (.62 if lev == 2 else .5), lev - 1, sg * -.35 * rng.random())
    per = 13
    for i in range(per * 4):
        e = i // per; q = (i % per + rng.uniform(.1, .9)) / per; p = [(q, 0), (1, q), (1 - q, 1), (0, 1 - q)][e]; a = math.radians([90, 180, 270, 0][e]) + rng.normal(0, .55); cor = abs(q - .5) * 2; L = rng.uniform(.13, .30) * (1 + .9 * cor ** 3) * (1.35 if e == 0 else .8 if e == 2 else 1.0); stem(p, a, L, rng.uniform(.6, 1.0), 2, rng.normal(0, .8))
    P, Wt = np.concatenate(P), np.concatenate(Wt); ix = np.floor(P * n).astype(int); ok = ((ix >= 0) & (ix < n)).all(1); np.add.at(A, (ix[ok, 1], ix[ok, 0]), Wt[ok].astype('f4'))
    def blur(a, r): k = np.exp(-np.arange(-3 * r, 3 * r + 1) ** 2 / (2 * r * r)); k /= k.sum(); b = np.apply_along_axis(lambda v: np.convolve(np.pad(v, 3 * r, 'edge'), k, 'valid'), 0, a); return np.apply_along_axis(lambda v: np.convolve(np.pad(v, 3 * r, 'edge'), k, 'valid'), 1, b)
    A1 = np.clip(blur(A, 1) * 2.6 + blur(A, 2) * 1.6 + blur(A, 5) * .5, 0, 1); body = blur(np.minimum(A, 1), 9); g = np.linspace(0, 1, n); X, Y = np.meshgrid(g, g); edge = np.minimum(np.minimum(X, 1 - X), np.minimum(Y * .8, (1 - Y) * 1.2)); nz = fbm3(p3(X * 5, Y * 9), 5, 4).reshape(n, n); film = np.clip(ss(.24, .0, edge + .12 * nz) * .22 + ss(.05, .0, edge + .03 * nz) * .5 + body * .42, 0, 1)
    return np.stack([np.clip(A1, 0, 1), film, 0 * film], -1).astype('f4')

# ---------------------------------------------------------------- ironwork
def bar_twist(p, z0, z1, w, turns, n=110):
    """Square bar with eased corners, twisted along its middle."""
    z = np.linspace(z0, z1, n); t = (z - z0) / (z1 - z0); tw = turns * TAU * ss(.12, .88, t); c = w / 2; e = c * .72; S_ = np.array([[c, -e], [c, e], [e, c], [-e, c], [-c, e], [-c, -e], [-e, -c], [e, -c]]); ca, sa = np.cos(tw), np.sin(tw); X = S_[None, :, 0] * ca[:, None] - S_[None, :, 1] * sa[:, None]; Y = S_[None, :, 0] * sa[:, None] + S_[None, :, 1] * ca[:, None]; return grid(np.stack([X + p[0], Y + p[1], np.repeat(z[:, None], 8, 1)], -1), wrap_v=True)
def flat_bar(P, w, t, nrm):
    """Strap of width w (across the sheet plane) and thickness t along points P lying in a plane with normal nrm."""
    P = np.asarray(P, float); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; nr = np.asarray(nrm, float); s = np.cross(nr, T); c = .22 * min(w, t); q = np.array([[w / 2, -t / 2 + c], [w / 2, t / 2 - c], [w / 2 - c, t / 2], [-w / 2 + c, t / 2], [-w / 2, t / 2 - c], [-w / 2, -t / 2 + c], [-w / 2 + c, -t / 2], [w / 2 - c, -t / 2]]); V, F = grid(P[:, None] + s[:, None] * q[None, :, :1] + nr[None, None] * q[None, :, 1:], wrap_v=True); n = len(P); return V, F + [np.arange(8)[None, ::-1], (np.arange(8) + (n - 1) * 8)[None]]
def rivets(g, pos, nrm, r=.36, mat='l_iron'):
    """Domed heads on a face with normal nrm."""
    pos = np.atleast_2d(pos); q = Geo(1); a = np.linspace(0, 1, 5) * math.pi / 2; q.add(lathe(np.c_[np.maximum(np.cos(a), 1e-3) * r, np.sin(a) * r * .72], 10), mat); g.many(q, pos, np.repeat(face_to(nrm)[None], len(pos), 0))
def scroll_pts(c, r0, a0, turns, sgn, k=34, grow=.80):
    """A C-scroll in the x-z plane that winds in to its eye."""
    t = np.linspace(0, 1, k); r = r0 * np.exp(-grow * 1.9 * t); a = a0 + sgn * turns * TAU * t; return np.c_[c[0] + r * np.cos(a), np.zeros(k), c[1] + r * np.sin(a)]
def panel(w, z0, z1, seed, door=False):
    """One glazed panel in the x-z plane, centred on x = 0: frame, a snowflake in wrought iron, scrolls in the corners, rivets. Returns (Geo, glass rectangle)."""
    g = Geo(seed); f = 1.5; h = z1 - z0; n_ = np.array([0, 1.0, 0]); add = lambda P, ww, t, m='l_iron': g.add(flat_bar(P, ww, t, n_), m)
    for x in (-w / 2 + f / 2, w / 2 - f / 2): g.add(cbox(x - f / 2, x + f / 2, -.75, .75, z0, z1, .16), 'l_iron')
    for z in (z0 + f / 2, z1 - f / 2): g.add(cbox(-w / 2, w / 2, -.72, .72, z - f / 2, z + f / 2, .16), 'l_iron')
    for sg in (-1, 1):
        rivets(g, [[x, sg * .75, z] for x in (-w / 2 + f / 2, w / 2 - f / 2) for z in np.linspace(z0 + f * .5, z1 - f * .5, 12)], [0, sg, 0], .30); rivets(g, [[x, sg * .72, z] for z in (z0 + f / 2, z1 - f / 2) for x in np.linspace(-w / 2 + 3, w / 2 - 3, 6)], [0, sg, 0], .30)
    cz = z0 + h * .60; R_ = w / 2 - f - .3; t = np.linspace(0, TAU, 73)      # the ring and the snow crystal in it
    add(np.c_[R_ * np.cos(t), 0 * t, cz + R_ * np.sin(t)], .55, .9); add(np.c_[(R_ - 1.1) * np.cos(t), 0 * t, cz + (R_ - 1.1) * np.sin(t)], .22, .6)
    for k in range(6):
        a = k * math.pi / 3 + math.pi / 6; d = np.array([math.cos(a), 0, math.sin(a)]); c = np.array([0, 0, cz]); add([c + d * .6, c + d * R_ * .5, c + d * (R_ - .2)], .62, .95)
        for q, l in ((.34, .20), (.56, .30), (.77, .19)):
            for sg in (-1, 1): b = a + sg * math.pi / 3; e = np.array([math.cos(b), 0, math.sin(b)]); p = c + d * R_ * q; add([p, p + e * R_ * l * .5, p + e * R_ * l], .40, .75); g.add(ball(.36, 7, 5), 'l_iron', t=p + e * R_ * l)
        for sg in (-1, 1): rivets(g, [c + d * R_ * .18 + [0, sg * .45, 0]], [0, sg, 0], .28)
    g.add(lathe([(1e-3, -1.0), (.9, -.9), (1.25, -.45), (1.25, .45), (.9, .9), (1e-3, 1.0)], 18), 'l_gold', rotx(math.pi / 2), [0, 0, cz])
    for sx in (-1, 1):      # scrolls: pairs in the upper corners, lyres below
        for c, r0, a0, tr, sg in (((sx * (R_ - 2.6), z1 - f - 2.9), 2.5, math.pi / 2, 1.35, sx), ((sx * (R_ - 2.2), cz - R_ - .4), 2.1, -math.pi / 2, 1.25, -sx), ((sx * 2.75, z0 + f + 3.1), 2.7, -math.pi / 2, 1.4, sx), ((sx * 8.4, z0 + f + 2.9), 2.5, -math.pi / 2, 1.4, -sx), ((sx * 5.8, z0 + f + 8.0), 2.3, math.pi / 2, 1.3, sx)): P = scroll_pts(c, r0, a0, tr, sg); add(P, .42, .72); g.add(ball(.46, 8, 6), 'l_iron', t=P[-1]);
        add([[sx * R_, 0, z1 - f - .1], [sx * (R_ - .4), 0, z1 - f - 2.5], [sx * (R_ - 1.0), 0, cz + R_ * .75]], .4, .7)
    add([[0, 0, z0 + f - .1], [0, 0, z0 + (cz - R_ - z0) * .6], [0, 0, cz - R_ + .1]], .55, .85); zc = cz - R_ - 1.2; add(np.c_[np.linspace(-w / 2 + f, w / 2 - f, 24), np.zeros(24), zc - 1.9 * np.abs(np.sin(np.linspace(0, math.pi * 2, 24)))], .42, .7)
    return g, (-w / 2 + f * .8, w / 2 - f * .8, z0 + f * .8, z1 - f * .8)
def settle_snow(g, a, b, dp, th, seed, n=None, mat='l_snow', jag=.5):
    """Snow lying along a ledge from a to b: depth dp (to the left of a->b), thickness th, uneven."""
    a, b = np.asarray(a, float), np.asarray(b, float); L = np.linalg.norm(b - a); n = n or max(8, int(L / .8)); e = (b - a) / L; s = np.array([-e[1], e[0], 0]); u = np.linspace(0, 1, n); v = np.linspace(0, 1, 9); U, Vv = np.meshgrid(u, v, indexing='ij'); nz = noise3(p3(U * L * .28 + seed * 3.3, seed, 0), 5).reshape(U.shape); n2 = noise3(p3(U * L * .9, Vv * dp * .5, seed), 6).reshape(U.shape)
    prof = np.sin(np.clip(Vv, 0, 1) * math.pi) ** .55; env = np.clip(np.minimum(U, 1 - U) * L / 1.2, 0, 1) ** .5; H_ = th * np.clip(1 + jag * 1.6 * nz, .05, 2.2) * prof * env * (1 + .18 * n2); w = dp * (1 + .25 * nz); P = a + e * (U * L)[..., None] + s * ((Vv - .5) * w)[..., None] + np.array([0, 0, 1.0]) * (H_ - .08)[..., None]; g.add(grid(P), mat)
def icicle_row(g, a, b, n, lo, hi, rng, mat='l_ice', r=.34):
    a, b = np.asarray(a, float), np.asarray(b, float)
    for q in np.sort(rng.uniform(.02, .98, n)):
        h = lo + (hi - lo) * rng.random() ** 1.9; rr = r * (.55 + .5 * (h / max(hi, .1)) ** .5) * rng.uniform(.8, 1.2); m = max(6, int(h / .5)); z = np.linspace(0, 1, m); k = rr * z ** .62 * (1 + .10 * np.sin(z * h * 3.0 + q * 40)); bend = rng.normal(0, .02, 2) * h; P = a + (b - a) * q; V, F = lathe(np.c_[np.maximum(k, .012), -h * (1 - z)], 9); V = V + np.c_[bend[0] * (V[:, 2] / h) ** 2, bend[1] * (V[:, 2] / h) ** 2, 0 * V[:, 2]]; g.add((V, F), mat, t=P + [0, 0, .06])

def lantern(W, M, monks, root):
    """Everything from the plinth to the finial. root is an empty at the flame, turned to face the camera."""
    rng = np.random.default_rng(444); g = Geo(44); lantern_mats(W, M); ZF, ZT = -28.5, 22.0; panes = []
    # ---- plinth: stone lotus on the snow, iron base on it
    for k in range(30): a = k * TAU / 30; R = rotz(a); u, v = np.meshgrid(np.linspace(-1, 1, 9), np.linspace(0, 1, 10), indexing='ij'); ww = 3.5 * np.sin(np.clip(v * .80 + .20, 0, 1) * math.pi) ** .5; bul = np.sqrt(np.clip(1 - (u * .92) ** 2, 0, 1)); P = np.stack([u * ww, -(32.4 + 1.8 * np.sin(v * math.pi * .9) * bul + .8 * bul - 1.0 * v ** 3), -42.6 + 7.6 * v], -1); g.add(grid(P), 'l_stone', R, rnd=rng.random())
    g.add(lathe([(37.4, -60), (36.4, -43.2), (35.9, -42.5), (33.0, -42.5), (32.2, -42)], 72), 'l_stone'); g.add(lathe([(32.6, -42.5), (32.6, -35.3), (34.6, -34.9), (34.9, -34.3), (34.4, -33.8), (28, -33.8)], 72), 'l_stone')
    for r, z, w_, th, sd in ((35.0, -42.5, 2.4, 1.0, 1), (33.6, -33.8, 2.2, 1.0, 2)):      # snow on the stone rings, swept off in front of the door
        a = np.linspace(math.radians(-68), math.radians(248), 170); nz = noise3(p3(np.cos(a) * 5, np.sin(a) * 5, sd), 8); v = np.linspace(0, 1, 8); A, Vv = np.meshgrid(a, v, indexing='ij'); hh = th * np.clip(1 + 1.2 * nz, .1, 2.2)[:, None] * np.sin(Vv * math.pi) ** .5 * np.clip(np.minimum(A - a[0], a[-1] - A) * 6, 0, 1) ** .5; rr = r + (Vv - .5) * -w_ * (1 + .2 * nz[:, None]); g.add(grid(np.stack([rr * np.cos(A), rr * np.sin(A), z + hh - .05], -1)), 'l_snow')
    prof = [(-.8, -34.2), (.9, -34.2), (1.2, -33.6), (1.2, -32.6), (.5, -32.2), (.1, -31.4), (.1, -30.4), (.8, -30.0), (1.1, -29.4), (.9, -28.8), (.5, -28.5), (-5.5, -28.5)]; g.add(mould(hexa(31.0), prof), 'l_iron')
    for k in range(6):      # rivets and a cast cloud band round the base
        a, b = np.append(hexa(31.1)[k], 0), np.append(hexa(31.1)[(k + 1) % 6], 0); e = (b - a) / np.linalg.norm(b - a); n_ = np.array([e[1], -e[0], 0]); rivets(g, [a + (b - a) * q + [0, 0, -30.9] for q in np.linspace(.06, .94, 13)], n_, .42); rivets(g, [a + (b - a) * q + n_ * 1.12 + [0, 0, -33.1] for q in np.linspace(.04, .96, 17)], n_, .24, 'l_gold')
    g.add(prism(hexa(26.2), -29.2, ZF + .02), 'l_floor')
    for k in range(3): a = k * math.pi / 3; d = polar(1, math.degrees(a)); g.add(flat_bar([d * 12, d * 18, d * 25.4], .5, .16, [0, 0, 1]), 'l_iron', t=[0, 0, ZF + .05]); g.add(flat_bar([-d * 12, -d * 18, -d * 25.4], .5, .16, [0, 0, 1]), 'l_iron', t=[0, 0, ZF + .05])
    # ---- steps up to the doorway, people's size (a person here is 1.35 tall)
    for i in range(26): g.add(cbox(-3.4, 3.4, -(30.4 + (i + 1) * .86), -(30.4 + i * .86) + .4, -58, -28.6 - (i + 1) * .80, .05), 'l_stone', rnd=.4); i > 2 and settle_snow(g, [3.3, -(30.4 + (i + .5) * .86), -28.6 - (i + 1) * .80], [1.2, -(30.4 + (i + .5) * .86), -28.6 - (i + 1) * .80], .8, .22, i); settle_snow(g, [-1.6, -(30.4 + (i + .5) * .86), -28.6 - (i + 1) * .80], [-3.3, -(30.4 + (i + .5) * .86), -28.6 - (i + 1) * .80], .8, .22, i + 40)
    for s in (-1, 1): P = np.array([[s * 3.8, -30.6, -28.2], [s * 3.8, -52.6, -48.8]]); g.add(tube(P, .55, 8, caps=True), 'l_stone'); g.add(tube(P + [0, 0, .42], .42, 8, caps=True), 'l_snow'); g.add(cbox(s * 3.8 - .7, s * 3.8 + .7, -53.4, -52.0, -58, -46.4, .1), 'l_stone'); g.add(ball(.75, 12, 7, (1, 1, .7)), 'l_snow', t=[s * 3.8, -52.7, -46.3])
    # ---- posts: twisted bars on riveted shoes, with collars
    for p in PV:
        a = math.atan2(p[1], p[0]); R = rotz(a); g.add(bar_twist(p, -24.6, 20.4, 1.95, 2.5), 'l_iron'); g.add(cbox(-1.5, 1.5, -1.5, 1.5, ZF - .2, -24.4, .22), 'l_iron', R, p); g.add(cbox(-2.2, 2.2, -2.2, 2.2, ZF - .2, ZF + .6, .16), 'l_iron', R, p); g.add(cbox(-1.5, 1.5, -1.5, 1.5, 20.2, 24.2, .22), 'l_iron', R, p)
        for z in (-24.0, -12, 0, 10, 19.8): g.add(lathe([(1.15, z - .55), (1.5, z - .4), (1.62, z), (1.5, z + .4), (1.15, z + .55)], 16), 'l_gold' if z in (-12, 10) else 'l_iron', t=p * [1, 1, 0])
        for q in (-1, 1): rivets(g, [p + R @ [x, q * 1.5, z] for x in (-.8, .8) for z in (-27.0, -25.3, 21.0, 23.2)], R @ [0, q, 0], .28); rivets(g, [p + R @ [q * 1.5, x, z] for x in (-.8, .8) for z in (-27.0, -25.3, 21.0, 23.2)], R @ [q, 0, 0], .28)
        rivets(g, [p + R @ [x, y, ZF + .6] for x in (-1.75, 1.75) for y in (-1.75, 1.75)], [0, 0, 1], .26)
    # ---- glazed sides
    for k in range(4):
        a, b = PV[k], PV[k + 1]; m = (a + b) / 2; n_ = m / np.linalg.norm(m); R = np.c_[np.cross(n_, [0, 0, 1]), n_, [0, 0, 1]]; R[:, 0] *= np.sign(np.linalg.det(R)); q, rc = panel(24.0, -27.6, ZT, 60 + k); g.put(q, R, m); panes.append((R, m, rc, k)); e = R[:, 0]
        settle_snow(g, m - e * 11.6 + n_ * 1.9 + [0, 0, ZF], m + e * 11.6 + n_ * 1.9 + [0, 0, ZF], 3.4, 1.9, 10 + k, jag=.7); settle_snow(g, m + e * 11.4 - n_ * 1.1 + [0, 0, ZF], m - e * 11.4 - n_ * 1.1 + [0, 0, ZF], 1.5, .45, 20 + k, jag=.9)
        cz = -27.6 + (ZT + 27.6) * .60; settle_snow(g, m - e * 10.2 + n_ * .15 + [0, 0, -26.1], m + e * 10.2 + n_ * .15 + [0, 0, -26.1], 1.3, .55, 30 + k)
    # ---- lintel ring with a pierced band, held at the doorway by two scrolled brackets
    g.add(mould(hexa(28.6), [(-2.6, 23.6), (.0, 23.6), (.5, 23.9), (.5, 24.7), (.1, 25.0), (.1, 27.2), (.6, 27.5), (.9, 28.3), (.6, 28.9), (-2.6, 28.9), (-2.6, 23.6)]), 'l_iron')
    for k in range(6):
        a, b = np.append(hexa(28.75)[k], 0), np.append(hexa(28.75)[(k + 1) % 6], 0); e = (b - a) / np.linalg.norm(b - a); n_ = np.array([e[1], -e[0], 0]); R = np.c_[e, -n_, [0, 0, 1]]; R = R if np.linalg.det(R) > 0 else R * [1, -1, 1]
        for i in range(7): c = a + (b - a) * (i + .5) / 7 + [0, 0, 26.1]; [g.add(flat_bar(scroll_pts((s * .95, 0), .92, math.pi / 2, 1.1, s, 20), .22, .30, [0, 1, 0]), 'l_gold', R, c + n_ * .12) for s in (-1, 1)]; rivets(g, [c + n_ * .1], n_, .26, 'l_gold')
        rivets(g, [a + (b - a) * q + n_ * .42 + [0, 0, 24.3] for q in np.linspace(.04, .96, 15)], n_, .25)
    for s, p in ((1, PV[0]), (-1, PV[4])): f = np.array([0, -27.0, 0]); e = (f - p) / np.linalg.norm(f - p); t = np.linspace(0, 1, 16); g.add(flat_bar(p + e * (1 + 5.6 * t)[:, None] + np.array([0, 0, 1.0]) * (18.2 + 5.4 * np.sin(t * math.pi / 2))[:, None], .6, .9, np.cross(e, [0, 0, 1])), 'l_iron')
    # ---- doors, standing open
    for s, p, th in ((1, PV[0], 148), (-1, PV[4], 122)):
        a = math.radians(210 + th) if s > 0 else math.radians(-30 - th); e = np.array([math.cos(a), math.sin(a), 0]); n_ = np.array([-e[1], e[0], 0]); R = np.c_[e, n_, [0, 0, 1]]; q, rc = panel(23.4, -26.6, 21.4, 70 + s, door=True); c = p + e * 13.4 + [0, 0, 0]; g.put(q, R, c); panes.append((R, c, rc, 5 + s))
        for z in (-19, 2, 15):      # strap hinges round the post
            g.add(lathe([(1.25, z - 1.3), (1.45, z - 1.1), (1.45, z + 1.1), (1.25, z + 1.3)], 16), 'l_iron', t=[p[0], p[1], 0]); g.add(ball(.62, 10, 7), 'l_gold', t=[p[0], p[1], z + 1.75]); [g.add(flat_bar([p + e * 1.2 + n_ * q * .95 + [0, 0, z], p + e * 5 + n_ * q * .95 + [0, 0, z], p + e * 9.0 + n_ * q * .95 + [0, 0, z]], 1.5, .3, n_), 'l_iron') for q in (-1, 1)]; [rivets(g, [p + e * x + n_ * q * 1.1 + [0, 0, z] for x in (3.2, 5.6, 8.2)], n_ * q, .34) for q in (-1, 1)]
        L = p + e * 24.2; t = np.linspace(0, TAU, 25); g.add(tube(L + e * .4 * 0 + n_ * -s * 1.2 + np.cos(t)[:, None] * e * 1.25 + np.array([0, 0, 1.0]) * (np.sin(t) * 1.6 - 3.5)[:, None], .26, 8), 'l_gold'); g.add(cbox(-1.1, 1.1, -.95, .95, -3.2, 1.0, .12), 'l_iron', R, L)      # ring handle
        settle_snow(g, p + e * 2 + [0, 0, 21.4], p + e * 24.6 + [0, 0, 21.4], 1.9, 1.15, 50 + s, jag=.8); icicle_row(g, p + e * 2.5 + [0, 0, -26.6], p + e * 24.5 + [0, 0, -26.6], 19, .5, 5.2, rng); settle_snow(g, p + e * 3 + [0, 0, -25.1], p + e * 23.6 + [0, 0, -25.1], 1.3, .5, 55 + s)
    # ---- roof: six iron slopes with rolled seams, upturned corners, a vented crown, gilt finial
    eave = hexa(40.5); nv = 22
    def slope_pts(k, u, v):      # u 0..1 along the eave, v 0 eave .. 1 neck
        a, b = np.append(eave[k], 0), np.append(eave[(k + 1) % 6], 0); rr = 1 - v * (1 - 10.0 / 40.5); P = (a + (b - a) * u[..., None]) * rr[..., None]; c = np.abs(2 * u - 1); P[..., 2] = 30.2 + 21.5 * (.45 * v + .55 * v ** 1.9) + 4.2 * c ** 5 * (1 - v) ** 2.2; return P
    for k in range(6):
        U, Vv = np.meshgrid(np.linspace(0, 1, 37), np.linspace(0, 1, nv), indexing='ij'); P = slope_pts(k, U, Vv); g.add(grid(P[:, ::-1]), 'l_iron', rnd=rng.random()); g.add(grid(P - [0, 0, .7]), 'l_iron'); e0 = P[:, 0]; g.add(tube(e0 - [0, 0, .35], .62, 8), 'l_iron')
        for q in np.linspace(.125, .875, 5): pv = np.linspace(.0, 1, 14); S_ = slope_pts(k, np.full(14, q), pv); g.add(tube(S_ + [0, 0, .10], .34, 6), 'l_iron')
        hp = slope_pts(k, np.zeros(20), np.linspace(0, 1, 20)); g.add(tube(hp + [0, 0, .25], np.linspace(.85, .6, 20), 8, caps=True), 'l_iron'); rivets(g, hp[2:-1] + [0, 0, 1.0], [0, 0, 1], .34, 'l_gold'); tip = hp[0]; o = tip / np.linalg.norm(tip * [1, 1, 0]) * [1, 1, 0]; tp = np.array([tip, tip + o * 1.6 + [0, 0, 1.1], tip + o * 2.5 + [0, 0, 2.9], tip + o * 1.9 + [0, 0, 4.4], tip + o * .9 + [0, 0, 4.2]]); g.add(tube(tp, [.95, .8, .6, .4, .28], 8, caps=True), 'l_gold')
        b0 = tip + o * .4 - [0, 0, .8]; g.add(rod(b0, b0 - [0, 0, 1.3], .10, 5), 'l_iron'); g.add(lathe([(1.15, -3.2), (1.05, -2.6), (.75, -1.8), (.55, -1.2), (.1, -.95)], 14), 'l_gold', t=b0 - [0, 0, .3]); g.add(ball(.28, 7, 5), 'l_iron', t=b0 - [0, 0, 3.6])      # a little bell under every corner
        uu, vv = np.meshgrid(np.linspace(0, 1, 60), np.linspace(0, 1, 40), indexing='ij'); Q = slope_pts(k, uu * .97 + .015, vv * .93 + .0); nz = fbm3(p3(Q[..., 0] * .085, Q[..., 1] * .085, k * 1.0), 31, 3).reshape(uu.shape); cov = ss(-.10, .16, nz + .20 - .30 * np.abs(vv - .35)); ed = np.clip(np.minimum(uu, 1 - uu) * 14, 0, 1) ** .5; lip = np.clip(vv * 16, 0, 1) ** .5; th = (2.1 + 1.6 * nz) * cov * ed * (.35 + .65 * lip); out = np.maximum(0, 1 - vv * 12) * cov; Q = Q + np.stack([Q[..., 0] / 38 * out * .9, Q[..., 1] / 38 * out * .9, th - .25 - out * .5 * (1 - lip)], -1); g.add(grid(Q[:, ::-1]), 'l_snow')
        front = k in (0, 5); a, b = P[2, 0], P[-3, 0]; icicle_row(g, a - [0, 0, .7], b - [0, 0, .7], 22 if front else 26, .25 if front else .6, 1.3 if front else 8.5, rng)
    g.add(lathe([(10.6, 51.0), (11.4, 51.5), (11.4, 52.5), (9.4, 53.0), (9.4, 53.4)], 36), 'l_iron')
    for k in range(18): a = k * TAU / 18; g.add(cbox(-.42, .42, -.5, .5, 53.2, 59.4, .1), 'l_iron', rotz(a), polar(8.8, math.degrees(a)))
    g.add(lathe([(7.4, 53.0), (7.4, 59.5)], 24), 'l_ember'); g.add(lathe([(15.2, 58.6), (15.6, 59.2), (12.0, 61.2), (8.0, 64.2), (5.2, 68.2), (4.4, 69.5)], 48), 'l_iron'); g.add(lathe([(15.0, 58.6), (9, 59.4), (1, 59.6)][::-1], 48), 'l_iron'); A = np.linspace(0, TAU, 73); vv = np.linspace(0, 1, 14); AA, V2 = np.meshgrid(A, vv, indexing='ij'); nz = noise3(p3(np.cos(AA) * 2, np.sin(AA) * 2, V2), 12).reshape(AA.shape); rr = np.interp(V2, [0, .35, .7, 1], [15.8, 12.0, 8.0, 5.6]); zz = np.interp(V2, [0, .35, .7, 1], [59.1, 61.2, 64.2, 67.6]); g.add(grid(np.stack([rr * np.cos(AA), rr * np.sin(AA), zz + (1.5 + .8 * nz) * np.sin(np.clip(V2 * 1.02, 0, 1) * math.pi) ** .45 - .05], -1)), 'l_snow'); [icicle_row(g, polar(15.2, d, 58.7), polar(15.2, d + 18, 58.7), 3, .4, 2.6, rng) for d in range(0, 360, 18)]
    g.add(lathe([(4.6, 69.2), (5.6, 70.2), (5.2, 71.4), (3.0, 72.4), (2.2, 73.6), (3.6, 75.2), (4.6, 77.2), (4.2, 79.0), (2.6, 80.4), (1.4, 81.4), (1.9, 82.4), (1.2, 83.8), (.55, 85.4), (.35, 89), (1e-3, 90)], 28), 'l_gold'); g.add(ball(1, 14, 6, (4.2, 4.2, 1.5)), 'l_snow', t=[0, 0, 79.0]); g.add(tube(np.c_[2.6 * np.cos(A[::3]), 0 * A[::3], 92.0 + 2.6 * np.sin(A[::3])], .42, 8), 'l_gold')
    # ---- candle: a lotus dish, a pillar of tallow, its melted pool, the wick
    g.add(lathe([(13.0, ZF), (17.2, ZF + .2), (18.4, ZF + 1.2), (18.0, ZF + 1.5), (16.0, ZF + .9), (12.4, ZF + .8)], 60), 'l_brass')
    for ring, (cnt, r0, ln, wd, z0, rise) in enumerate(((18, 13.0, 4.6, 2.55, .75, 1.5), (18, 12.6, 3.3, 2.1, 1.15, 2.7))):      # two rows of beaten lotus petals with a raised rim, a spine and veins
        for k in range(cnt):
            a = (k + .5 * ring) * TAU / cnt; u, v = np.meshgrid(np.linspace(-1, 1, 25), np.linspace(0, 1, 22), indexing='ij'); w_ = wd * np.sin(np.clip(v * .90 + .10, 0, 1) * math.pi) ** .62 * (1 - .25 * v); w_ = w_ * np.where(v > .9, np.sqrt(np.clip(1 - ((v - .9) / .1) ** 2, 0, 1)), 1); au = np.abs(u)
            dish = .55 * (1 - u * u) * np.sin(v * math.pi) ** .5; rim_ = .16 * np.exp(-((au - .93) / .06) ** 2) + .13 * np.exp(-(u / .05) ** 2) * ss(0, .1, v) * ss(1, .85, v); vein = .035 * np.sin((v * 9 - au * 5) * TAU * .5) * (au > .1) * (au < .85); P = np.stack([u * w_, -(r0 + ln * v), ZF + z0 + rise * v ** 1.8 + .9 * np.maximum(v - .8, 0) - dish * .6 + rim_ + vein], -1); R_ = rotz(a); g.add(grid(P), 'l_brass', R_, rnd=float(rng.random())); g.add(grid(P[::-1] - [0, 0, .13]), 'l_brass', R_)
    th = np.linspace(0, TAU, 241); rim = 10.9 + .55 * noise3(p3(np.cos(th) * 1.6, np.sin(th) * 1.6, 3), 2) + .16 * noise3(p3(np.cos(th) * 7, np.sin(th) * 7, 3), 3); zr = -18.35 + .55 * noise3(p3(np.cos(th) * 1.9, np.sin(th) * 1.9, 9), 4) + .12 * noise3(p3(np.cos(th) * 9, np.sin(th) * 9, 9), 5); rows = []
    for v in np.linspace(0, 1, 26): z = ZF + .6 + (zr - .9 - ZF - .6) * v; d = np.maximum(noise3(p3(np.cos(th) * 5.2, np.sin(th) * 5.2, z * .10), 7), 0) * 1.5 * (1 - .4 * v) + .9 * (1 - v) ** 2 + .22 * noise3(p3(np.cos(th) * 12, np.sin(th) * 12, z * .25), 8); rows.append(np.c_[(rim + d) * np.cos(th), (rim + d) * np.sin(th), np.broadcast_to(z, th.shape)])
    for dr, dz in ((.15, -.35), (-.15, -.05), (-.7, .04), (-1.3, -.12), (-1.9, -.55), (-2.4, -1.1), (-3.2, -1.5)): rows.append(np.c_[(rim + dr) * np.cos(th), (rim + dr) * np.sin(th), zr + dz])
    g.add(grid(np.array(rows)), 'l_wax')
    for _ in range(40):      # drips that ran and froze: thin where they leave the lip, a fat round bead at the end
        a = rng.uniform(0, TAU); i = int(a / TAU * 240); L = rng.uniform(1.3, 8.8); bead = min(.16, .9 / L); z = np.r_[np.linspace(0, 1 - bead, 13), 1 - bead + bead * np.array([.25, .5, .72, .88, .97, 1.0])]; body = rng.uniform(.26, .52) * (.60 + .22 * np.sin(z * 9 + a * 7)); q = np.clip((z - (1 - bead * 1.0)) / bead, 0, 1); be = body * (1 + .75 * np.sin(np.clip((z - 1 + 2 * bead) / (2 * bead), 0, 1) * math.pi) ** 2); w_ = be * np.clip(z / .10 + .25, 0, 1) * np.sqrt(np.clip(1 - q ** 3, .003, 1))
        zz = zr[i] - L * z; hv = np.clip((zz - ZF - .6) / (zr[i] - .9 - ZF - .6), 0, 1); r = rim[i] + np.clip(z / .12, 0, 1) * (np.maximum(noise3(p3(np.cos(a + 0 * z) * 5.2, np.sin(a + 0 * z) * 5.2, zz * .10), 7), 0) * 1.5 * (1 - .4 * hv) + .9 * (1 - hv) ** 2 + .45 * w_); wob = .10 * np.sin(z * 6 + a * 5); r = np.r_[rim[i] - 1.7, rim[i] - 1.15, rim[i] - .6, r[1:]]; h_ = np.r_[zr[i] - .52, zr[i] - .14, zr[i] - .02, zr[i] + .06 - L * z[1:]]; wob = np.r_[0, 0, 0, wob[1:]]; w_ = np.r_[.12, .7 * body.max(), .8 * body.max(), np.maximum(w_[1:], .72 * body[1:] * np.where(q[1:] > 0, 0, 1))]; g.add(tube(np.c_[r * math.cos(a) - wob * math.sin(a), r * math.sin(a) + wob * math.cos(a), h_], w_, 12, caps=True), 'l_wax')
    r = np.linspace(0, 8.9, 14); R2, T2 = np.meshgrid(r, th[::4], indexing='ij'); g.add(grid(np.stack([R2 * np.cos(T2), R2 * np.sin(T2), -19.6 + .30 * np.exp(-((R2 - 1.0) / 1.0) ** 2) + .02 * np.sin(R2 * 3)], -1)), 'l_pool')
    P = np.array([[.1, 0, -21], [0, .1, -19.4], [-.15, .05, -18.0], [.1, -.1, -17.0], [.3, 0, -16.15]]); g.add(tube(P, [.75, .72, .62, .52, .34], 10, caps=True), 'l_wick'); [g.add(tube(P + np.array([.42 * math.cos(k * 1.57), .42 * math.sin(k * 1.57), 0]) * np.linspace(1, .4, 5)[:, None], .26, 6), 'l_wick') for k in range(4)]
    # ---- offerings on the floor: butter lamps, bowls of water gone to ice, kegs of wax, a ladder against the candle
    spots = [polar(20.6, d, ZF) for d in (8, 22, 38, 52, 68, 84, 96, 112, 128, 142, 158, 172)] + [polar(20.8, d, ZF) for d in (-52, -44, 224, 232)]; W.lamps4 = []
    for p in spots: s = rng.uniform(.85, 1.15); g.add(lathe(np.array([(.55, 0), (.62, .12), (.22, .35), (.20, .9), (.75, 1.35), (.95, 1.95), (.88, 1.95), (.62, 1.6), (1e-3, 1.55)]) * s, 14), 'l_brass', t=p); g.add(lathe(np.array([(.84, 1.80), (1e-3, 1.84)]) * s, 12), 'l_wax', t=p); W.lamps4.append(p + [0, 0, 1.85 * s]); g.add(lathe(np.array([(1e-3, 1.8), (.11, 2.0), (.15, 2.22), (.09, 2.6), (1e-3, 3.0)]) * s, 8), 'l_tongue', t=p)
    for p, z in ((polar(21.5, -58, ZF), 0), (polar(20.3, -62, ZF), 0), (polar(21.0, -60, ZF), 1.35), (polar(21.6, 206, ZF), 0)): g.add(lathe([(.02, z), (.72, z), (.82, z + .35), (.84, z + .7), (.82, z + 1.05), (.72, z + 1.35), (.66, z + 1.35), (.6, z + 1.22), (.02, z + 1.22)], 14), 'l_wood', t=p); [g.add(lathe([(.80, z + q), (.865, z + q + .02), (.865, z + q + .12), (.80, z + q + .14)], 14), 'l_iron', t=p) for q in (.28, .95)]
    lad0, lad1 = polar(14.4, -101, ZF + 1.0), polar(11.15, -101, -17.6); s = np.array([math.cos(math.radians(-11)), math.sin(math.radians(-11)), 0]) * .36; [g.add(tube([lad0 + s * q, lad1 + s * q], .075, 6, caps=True), 'l_wood') for q in (-1, 1)]; [g.add(rod(lad0 + (lad1 - lad0) * q - s, lad0 + (lad1 - lad0) * q + s, .05, 5), 'l_wood') for q in np.linspace(.04, .96, 20)]
    ob = to_mesh(W, 'lantern', g, M, smooth=38, proto=False); ob.parent = root
    # ---- glass
    V, F, UV = [], [], [];
    for R, c, (x0, x1, z0, z1), k in panes:
        nx, nz_ = 8, 14; u, v = np.meshgrid(np.linspace(0, 1, nx), np.linspace(0, 1, nz_), indexing='ij'); P = np.stack([x0 + (x1 - x0) * u, .10 * np.sin(u * 5 + k) * np.sin(v * 4 + k), z0 + (z1 - z0) * v], -1).reshape(-1, 3) @ R.T + c; o = sum(map(len, V)); V.append(P); F.append(grid(np.zeros((nx, nz_, 3)))[1][0] + o); fu = u if k % 2 else 1 - u; UV.append(np.c_[fu.ravel() * .998 + .001, v.ravel() * .998 + .001, 0 * u.ravel()])
    gl = W.mesh('lantern_glass', np.concatenate(V), np.concatenate(F), mats=(M['l_glass'],), smooth=True, attrs={'puv': ('FLOAT_VECTOR', 'POINT', np.concatenate(UV))}); gl.parent = root
    for q in (ob, gl):      # 3.5 cm more headroom, so the lintel and eave never cross the flame on the way in
        c = np.empty(len(q.data.vertices) * 3, 'f4'); q.data.vertices.foreach_get('co', c); c[2::3] += 3.5 * np.clip((c[2::3] + 16) / 38, 0, 1); q.data.vertices.foreach_set('co', c); q.data.update()
    return ob, gl, (zr, rim, th, lad0, lad1)
