"""shore, trees, ice palace, stalls, sky, northern lights. globe metres, ICE = height of the lake"""
from mats import *
from folk import Vol
ICE = -.248; U = .070; CX, CY = -.01, .05; MZ = .765; RI = .7835; T0 = 33.2; SS = .048
def _stall(a, k): q = math.radians(a); return (CX + 8.75 * U * math.cos(q), CY + 8.75 * U * math.sin(q), ICE + .006, q - math.pi / 2 + .20, k)
STALLS = [_stall(8, 0), _stall(28, 1), _stall(47, 0)]
def snow_mat(name="k snow", sparkle=True):
    n = N(name); ob = n("TexCoord").outputs["Object"]; a = n("TexNoise", None, Vector=ob, Scale=26, Detail=9, Roughness=.62).outputs[0]; f = n("TexNoise", None, Vector=ob, Scale=420, Detail=3, Roughness=.7).outputs[0]
    wind = n("TexNoise", None, Vector=n("Mapping", None, Vector=ob, Scale=(30, 110, 60), Rotation=(0, 0, .5)), Scale=1, Detail=3).outputs[0]; h = n.math("ADD", n.math("MULTIPLY", a, .8), n.math("ADD", n.math("MULTIPLY", f, .10), n.math("MULTIPLY", wind, .22)))
    c = n.ramp(a, [(.3, (.62, .68, .80)), (.7, (.84, .86, .90))]); return n.out(n("BsdfPrincipled", None, Base_Color=c, Roughness=n.math("ADD", .42, n.math("MULTIPLY", f, .3)), Specular_IOR_Level=.4, Normal=n("Bump", None, Height=h, Strength=.55, Distance=.004).outputs[0], Subsurface_Weight=.0))
def ends(a):
    d = np.degrees((np.asarray(a, float) + np.pi) % (2 * np.pi) - np.pi); d = np.where(d < -90, d + 360, d); return S(-16, 16, d) * S(196, 164, d)
def shore(a):
    """distance of the shore from the globe axis, by angle; front open to the glass"""
    a = np.asarray(a, float); e = ends(a); return .752 - .112 * e + (.018 * np.sin(a * 5 + 1) + .010 * np.sin(a * 11 + 2) + .005 * np.sin(a * 23)) * e
def height(x, y):
    x = np.asarray(x, float); y = np.asarray(y, float); r = np.hypot(x, y); a = np.arctan2(y, x); d = np.degrees(a); u = np.clip((r - shore(a)) / .15, 0, 1) * ends(a); P = np.stack([x, y, 0 * x], -1).reshape(-1, 3)
    n1 = vn(P, 7, 3, 4).reshape(x.shape); n2 = vn(P, 40, 5, 3).reshape(x.shape); hb = .070 + .045 * np.exp(-((d - 150) / 40) ** 2) + .05 * np.exp(-((d - 35) / 25) ** 2) + .03 * n1
    return ICE + u ** .75 * hb + (n2 * .004 + n1 * .012) * np.clip(u * 4, 0, 1) + np.where(r > shore(a), .003, -.012)
def ground(c, mat):
    nr, na = 90, 520; a = np.linspace(np.radians(-15.5), np.radians(195.5), na); v = np.linspace(0, 1, nr)[:, None]; r0 = shore(a) - .012; R1 = .7835
    r = r0 + (R1 - r0) * v; r = np.minimum(r, .7835); x, y = r * np.cos(a), r * np.sin(a); z = height(x, y); lim = np.sqrt(np.clip(RI ** 2 - z ** 2, 0, None)); q = np.minimum(1, lim / r); x, y = x * q, y * q; X = np.stack([x, y, z], -1)
    skirt = X[-1:].copy(); skirt[..., 2] = ICE - .002; w = np.sqrt(RI ** 2 - ICE ** 2) / np.hypot(skirt[..., 0], skirt[..., 1]); skirt[..., :2] *= w[..., None]; X = np.concatenate([X, skirt]); g = G(); g.grid(X, 0, flip=True)
    # low drift where the wind left snow along the glass
    a = np.linspace(np.radians(-200), np.radians(20), 900); rr = float(np.sqrt(RI ** 2 - ICE ** 2)) - .0008; P = np.stack([np.cos(a), np.sin(a), 0 * a], -1); nz = vn(P, 3.4, 9, 4); n2 = vn(P, 26, 4, 3); e = S(-200, -188, np.degrees(a)) * S(20, 8, np.degrees(a)); q = np.clip(nz * 1.5 + .22 + .25 * n2, 0, 1) * e; q = np.maximum(q, S(.5, 1, np.abs(np.degrees(a) + 90) / 110)*.8*e); w = .004 + .060 * q; h = .0008 + .015 * q ** 1.2; t = np.linspace(0, 1, 15)[:, None]; prof = np.sin(np.pi * t ** .8) ** 1.2; r = rr - w * (1 - t); X = np.stack([r * np.cos(a), r * np.sin(a), ICE - .0004 + h * prof * (1 + .25 * vn(np.stack([np.cos(a) * r, np.sin(a) * r, 0 * r], -1), 55, 6, 3))], -1); k = np.linalg.norm(X, axis=-1, keepdims=True); X = X * np.minimum(1, .7834 / k); g.grid(X, 0, flip=True)
    return g.obj("shore", c, [mat], 1.0)
def soft(X, a=.84, b=.774):
    """keep things inside the glass: seen from the middle of the lake, the last part of the way to the glass is pressed together"""
    p = np.array([0, 0, ICE]); d = X - p; s_ = np.linalg.norm(d, axis=-1, keepdims=True) + 1e-9; u = d / s_; k = u[..., 2:3] * ICE; far = -k + np.sqrt(np.clip(k * k + b * b - ICE * ICE, 1e-9, None)); f = s_ / far; return p + u * far * np.where(f > a, a + (1 - a) * (1 - np.exp(-(f - a) / (1 - a))), f)
def mirrored(o, c):
    """a copy of a mesh as its image in the lake"""
    me = o.data.copy(); n = len(me.vertices); q = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", q); M = np.array(Matrix.LocRotScale(o.location, o.rotation_euler, o.scale)); X = q.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; X[:, 2] = 2 * ICE - X[:, 2]; me.vertices.foreach_set("co", soft(X).astype(np.float32).ravel()); me.flip_normals(); me.update(); m = bpy.data.objects.new(o.name + " in the ice", me); c.objects.link(m); return m
# ------------------------------------------------------------ trees
def needles_mat():
    n = N("k needles"); ob = n("TexCoord").outputs["Object"]; g = n("NewGeometry"); nz = n("SeparateXYZ", None, Vector=g.outputs["Normal"]).outputs[2]; r = n("ObjectInfo").outputs["Random"]; f = n("Attribute", dict(attribute_name="tone")).outputs["Fac"]
    c = n("Mix", dict(data_type="RGBA"), i0=n.math("ADD", n.math("MULTIPLY", f, .9), n.math("MULTIPLY", r, .15), True), i6=(.012, .035, .030), i7=(.70, .74, .84)).outputs[2]; return n.out(n("BsdfPrincipled", None, Base_Color=c, Roughness=.6))
def fir(name, c, mt, h, seed):
    """h metres in globe size; boughs with twigs and needle blades, frost and snow on top"""
    r = np.random.default_rng(seed); g = G(); g.tube([(0, 0, -.02 * h), (0, 0, .3 * h), (0, 0, .7 * h), (0, 0, h)], [.020 * h, .015 * h, .007 * h, .001 * h], 1, 7); NP, NF, NA = [], [], []; cnt = 0
    def blades(P, D, L, W, tone, ups):
        nonlocal cnt
        n = len(P); S_ = np.cross(D, ups); S_ /= np.linalg.norm(S_, axis=1)[:, None] + 1e-9; V = np.stack([P - S_ * W, P + S_ * W, P + D * L[:, None]], 1).reshape(-1, 3); NP.append(V); NA.append(np.repeat(tone, 3)); NF.append(np.arange(n * 3).reshape(-1, 3) + cnt); cnt += n * 3
    lev = 23
    for i in range(lev):
        t = (i + .3) / lev; z = h * (.07 + .90 * t); R = h * (.235 * (1 - t) ** .85 + .010) * r.uniform(.88, 1.1); nb = int(5 + 5 * (1 - t))
        for k in range(nb):
            a = k * TAU_ / nb + i * 2.4 + r.uniform(-.25, .25); L = R * r.uniform(.72, 1.08); u = np.linspace(0, 1, 9); dr = -.30 * (1 - t) - .05; pz = z + L * (.22 * u + dr * u ** 1.3 * 1.5 + .22 * u ** 3); e = np.array([np.cos(a), np.sin(a), 0]); P = e * (L * u)[:, None] + np.stack([0 * u, 0 * u, pz], -1); g.tube(P, np.linspace(.0030, .0006, 9) * h, 1, 4); s = np.array([-e[1], e[0], 0])
            m = int(16 + 26 * (1 - t)); uu = r.uniform(.12, 1, m); b0 = np.stack([np.interp(uu, u, P[:, j]) for j in range(3)], -1); sd = np.where(r.random(m) < .5, 1, -1); tl = L * .42 * (1.08 - uu) + .012 * h; d = e * .75 + s * sd[:, None] * .85 + np.array([0, 0, -.22]) + r.normal(0, .12, (m, 3)); d /= np.linalg.norm(d, axis=1)[:, None]
            q = 15; w = np.linspace(.05, 1, q); X = (b0[:, None] + d[:, None] * (tl[:, None] * w)[..., None] + np.array([0, 0, -.12]) * (tl[:, None] * w ** 2)[..., None]).reshape(-1, 3); D = np.repeat(d, q, 0)
            for side in range(3): dd = D * .75 + r.normal(0, .55, D.shape) + np.array([0, 0, .15]); dd /= np.linalg.norm(dd, axis=1)[:, None]; tone = np.clip(r.beta(1.2, 1.6, len(X)) * (1.15 if side == 0 else .7), 0, 1); blades(X, dd, r.uniform(.010, .017, len(X)) * h ** .8 * .55, .0016 * h ** .8, tone, np.tile([[0, 0, 1.0]], (len(X), 1)))
            # snow lying on the bough
            if r.random() < .82:
                for uq in np.linspace(.35, .92, 4): p = np.array([np.interp(uq, u, P[:, j]) for j in range(3)]); g.ell(p + [0, 0, .0045 * h], (L * .15, L * .115 * (1.1 - uq * .5), .0095 * h), 2, Rz(a) @ Ry(.25), 9, 6, .35, int(r.integers(1e6)))
    g.add(np.concatenate(NP), np.concatenate(NF), 0, False, np.concatenate(NA)); return g.obj(name, c, mt, 1.0)
TAU_ = 2 * np.pi
def birch(name, c, mt, h, seed):
    """white stem, hanging twigs thick with hoar frost"""
    r = np.random.default_rng(seed); g = G()
    def grow(p, d, L, rad, lv):
        n = 7; P = [p]; d = d / np.linalg.norm(d)
        for i in range(n - 1): d = d + r.normal(0, .10 + .05 * lv, 3) + np.array([0, 0, (.10 if lv < 2 else -.16)]); d /= np.linalg.norm(d); P.append(P[-1] + d * L / (n - 1))
        P = np.array(P); g.tube(P, np.linspace(rad, rad * (.55 if lv < 3 else .5), n), 0 if lv < 2 else 1, 7 if lv < 2 else 4 if lv < 3 else 3)
        if lv < 4:
            for q in range((11, 7, 6, 4)[lv]): u = r.uniform(.30 if lv == 0 else .15, 1.0); b = np.array([np.interp(u * (n - 1), np.arange(n), P[:, j]) for j in range(3)]); a = r.uniform(0, TAU_); dd = np.array([np.cos(a), np.sin(a), (.75, .35, -.1, -.5)[lv]]) + d * .5; grow(b, dd, L * (.46, .55, .60, .62)[lv] * (1.15 - .55 * u) * r.uniform(.7, 1.2), rad * (.36, .42, .45, .55)[lv], lv + 1)
    grow(np.array([0, 0, -.03 * h]), np.array([r.normal(0, .06), r.normal(0, .06), 1.0]), h * .92, .016 * h, 0); return g.obj(name, c, mt, 1.0)
def trees(TOP):
    src = coll("k tree kinds", bpy.context.scene.collection); bark = pbr("k bark", (.05, .032, .025), .9); lump = snow_mat("k bough snow"); nd = needles_mat(); n = N("k birch bark"); ob = n("TexCoord").outputs["Object"]; b = n("TexNoise", None, Vector=n("Mapping", None, Vector=ob, Scale=(60, 60, 330)), Scale=1, Detail=4).outputs[0]; bb = n.out(n("BsdfPrincipled", None, Base_Color=n.ramp(b, [(.36, (.03, .025, .03)), (.46, (.62, .60, .62))]), Roughness=.7)); fr = pbr("k hoar", (.78, .80, .90), .55)
    for i in range(3): fir(f"a fir {i}", src, [nd, bark, lump], .30, 10 + i)
    for i in range(3): birch(f"b birch {i}", src, [bb, fr], .30, 40 + i)
    r = np.random.default_rng(12); P, K, Z = [], [], []
    def put(x, y, k, s, gap): 
        if any(np.hypot(x - q[0], y - q[1]) < gap for q in P) or any(np.hypot(x - q[0], y - q[1]) < .088 for q in STALLS) or np.hypot(x, y) + .235 * .30 * s > .780 or np.hypot(np.hypot(x, y), float(height(x, y))) > .765: return
        P.append((x, y, float(height(x, y)) - .003)); K.append(k); Z.append(s)
    # big ones left and right, then behind
    for x, y, k, s in ((.632, .262, 0, .92), (.690, .165, 4, .62), (.505, .480, 1, 1.0), (.600, .390, 5, .80), (-.632, .185, 3, .92), (-.668, .262, 2, .55), (-.690, .120, 1, .55), (.700, .100, 2, .50), (.38, .565, 5, .85), (.30, .625, 1, .62), (.13, .665, 0, .62), (-.02, .675, 2, .50), (-.13, .67, 4, .62)): put(x, y, k, s, .02)
    for i in range(3000):
        a = np.radians(r.uniform(-8, 188)); q = r.uniform(.60, .77); x, y = q * np.cos(a), q * np.sin(a)
        if q < shore(a) + .025 or (abs(x + .49) < .19 and y > .24) : continue
        put(x, y, int(r.choice([0, 1, 2, 0, 1, 2, 3, 4, 5])), r.uniform(.22, .52), .032)
        if len(P) > 85: break
    n = len(P); a = r.uniform(0, TAU_, n); print("trees", n); P, Z, K = np.array(P), np.array(Z), np.array(K); o = instancer("forest", P, Rz(a) @ Rx(r.normal(0, .03, n)), Z, K, src, TOP)
    # image in the ice: hangs down, leans inwards where the glass is near
    Q = P.copy(); Q[:, 2] = 2 * ICE - P[:, 2]; Q = soft(Q); lim = np.sqrt(np.clip(.77 ** 2 - (np.hypot(Q[:, 0], Q[:, 1]) - .04) ** 2, .0, None)) + Q[:, 2]; Z2 = np.minimum(Z, np.clip(lim, .03, None) / .30); ax = -np.c_[Q[:, 0], Q[:, 1], 0 * Q[:, 0]] / np.hypot(Q[:, 0], Q[:, 1])[:, None]; dn = ax * .42 + np.array([0, 0, -1.0]); instancer("forest in the ice", Q, frames(dn) @ Rz(a), Z2, K, src, TOP); return o
# ------------------------------------------------------------ sky
def sky_material():
    def build(n, d):
        # everything below the lake is the mirror image
        ob = n("TexCoord").outputs["Object"]; s = n("SeparateXYZ", None, Vector=ob); z = n.math("ADD", n.math("ABSOLUTE", n.math("SUBTRACT", s.outputs[2], ICE)), ICE); p = n("VectorMath", dict(operation="NORMALIZE"), i0=n("CombineXYZ", None, X=s.outputs[0], Y=s.outputs[1], Z=z)).outputs[0]; q = n("SeparateXYZ", None, Vector=p); h = n.math("SUBTRACT", q.outputs[2], ICE / .79); az_ = n.math("ARCTAN2", q.outputs[0], q.outputs[1])
        base = n.ramp(h, [(0, (.044, .012, .082)), (.10, (.022, .008, .056)), (.38, (.006, .005, .024)), (.9, (.002, .003, .010))])
        def ridge(sc, am, off, seed): v = n("TexNoise", None, Vector=n("CombineXYZ", None, X=n.math("MULTIPLY", az_, sc), Y=seed), Scale=1.0, Detail=9, Roughness=.55).outputs[0]; return n.math("ADD", off, n.math("MULTIPLY", n.math("SUBTRACT", v, .35), am))
        gl = n("TexNoise", None, Vector=n("CombineXYZ", None, X=n.math("MULTIPLY", az_, 1.3), Y=n.math("MULTIPLY", h, 1.2), Z=2.0), Scale=1.0, Detail=3).outputs[0]; ga = n.math("MULTIPLY", n.ramp(gl, [(.35, .15), (.7, 1.0)]), n.ramp(h, [(.02, .25), (.22, 1.0), (.55, .55), (1.0, .05)])); base = n("Mix", dict(data_type="RGBA", blend_type="ADD"), i0=ga, i6=base, i7=n.ramp(h, [(.05, (.006, .024, .022)), (.25, (.030, .006, .046)), (.7, (.010, .003, .028))])).outputs[2]
        c = base; st = n("TexVoronoi", None, Vector=p, Scale=95); sz = n("SeparateColor", None, Color=st.outputs["Color"]); lum = n.math("MULTIPLY", n.math("LESS_THAN", st.outputs["Distance"], n.math("ADD", .02, n.math("MULTIPLY", n.math("POWER", sz.outputs[0], 6.0), .085))), n.math("MULTIPLY", n.math("GREATER_THAN", sz.outputs[1], .45), 1.3)); lum = n.math("MULTIPLY", lum, n.ramp(h, [(.12, 0.0), (.35, 1.0)])); c = n("Mix", dict(data_type="RGBA"), i0=n.math("MULTIPLY", lum, .8, True), i6=c, i7=(.75, .78, 1.0)).outputs[2]
        for sc, am, off, sd, lo, hi, sn in () and ((3.4, .42, .10, 3.1, (.030, .016, .075), (.135, .085, .235), .10), (4.6, .26, .055, 9.7, (.012, .010, .040), (.085, .065, .175), .16)):
            r_ = ridge(sc, am, off, sd); m = n.math("MULTIPLY", n.math("SUBTRACT", r_, h), 260, True); tx = n("TexNoise", dict(), Vector=n("CombineXYZ", None, X=n.math("MULTIPLY", az_, 7), Y=n.math("MULTIPLY", h, 9), Z=sd), Scale=1.0, Detail=9, Roughness=.68, Distortion=.6).outputs[0]; snw = n.math("MULTIPLY", n.math("ADD", n.math("SUBTRACT", tx, .50), n.math("MULTIPLY", h, .35)), 7, True); cc = n("Mix", dict(data_type="RGBA"), i0=snw, i6=lo, i7=hi).outputs[2]; hz = n.ramp(h, [(0, .75), (.16, 0.0)]); cc = n("Mix", dict(data_type="RGBA"), i0=hz, i6=cc, i7=(.075, .025, .135)).outputs[2]; c = n("Mix", dict(data_type="RGBA"), i0=m, i6=c, i7=cc).outputs[2]
        return c, 1.0
    return dome_material("sky painted", build)
def hills(c):
    """far mountains: a height field lit by the moon from the left and the aurora from above, pressed flat against the glass"""
    na, nd = 1500, 460; az_ = np.linspace(np.radians(14), np.radians(172), na); dp = np.linspace(0, 1, nd)[:, None]; A, D = np.broadcast_to(az_, (nd, na)), np.broadcast_to(dp, (nd, na)); P = np.stack([A * 2.3, D * 6.0, 0 * A], -1); rd = 0; am = 1.0; f = 1.0; w = 1.0
    for q in range(6): v = (1 - np.abs(vn(P * f + q * 7.7, 1.0, 60 + q))) ** 2; rd = rd + am * v * w; w = np.clip(v * 1.4, 0, 1); am *= .43; f *= 2.05
    big = .55 + .45 * vn(np.stack([A * 1.5, D * 2.5, 0 * A], -1), 1.0, 77, 2); H_ = np.clip(rd / 1.7 - .30, 0, None) * (.12 + 1.0 * D ** 1.2) * big * .62 * 1.05 * S(14, 40, np.degrees(A)) * S(172, 146, np.degrees(A)); gx = np.gradient(H_, axis=1) / (az_[1] - az_[0]) / .9; gd = np.gradient(H_, axis=0) * nd / 2.0; N_ = np.stack([-gx, -gd, np.ones_like(H_) * .75], -1); N_ /= np.linalg.norm(N_, axis=-1, keepdims=True); lt = lambda v: np.clip(N_ @ (np.array(v) / np.linalg.norm(v)), 0, 1)[..., None]
    sn = S(.38, .62, N_[..., 2] + .22 * vn(P, 14, 5, 3) + .15 * H_ / .3)[..., None]; alb = np.array([.05, .045, .075]) * (1 - sn) + np.array([.62, .66, .82]) * sn; I = alb * (lt((.75, -.5, .5)) * np.array([.30, .42, .62]) * .55 + lt((-.4, .1, 1.)) * np.array([.42, .10, .55]) * .42 + lt((-.7, -.3, .4)) * np.array([.10, .40, .26]) * .20 + np.array([.05, .03, .10])); hz = (1 - np.exp(-1.9 * D - 5 * np.clip(.10 - H_, 0, 1) * D))[..., None]; I = I * (1 - hz * .62) + np.array([.080, .026, .135]) * hz * .62
    # painted as seen from the middle of the lake: near slopes hide far ones
    K = 420; ZT = .40; I_ = np.repeat(I, 3, 0); el = np.repeat(.012 + .030 * D * S(14, 40, np.degrees(A)) * S(172, 146, np.degrees(A)) + np.minimum(H_ * .72, .33), 3, 0); f_ = np.arange(3) / 3.0
    for q in (1, 2): I_[q::3][:-1] = I[:-1] * (1 - f_[q]) + I[1:] * f_[q]; e_ = el[0::3]; el[q::3][:-1] = e_[:-1] * (1 - f_[q]) + e_[1:] * f_[q]
    img = np.zeros((K, na, 4), np.float32); cur = np.zeros(na); rows = (np.arange(K) + .5)[:, None] / K * ZT
    for i in range(len(I_)): m_ = (rows >= cur) & (rows < el[i]); img[..., :3] = np.where(m_[..., None], I_[i][None], img[..., :3]); img[..., 3] = np.maximum(img[..., 3], m_); cur = np.maximum(cur, el[i])
    for q in range(3):                                          # colour runs a little past the ridge so the edge stays clean
        up_ = np.roll(img[..., :3], 1, 0); img[..., :3] = np.where((img[..., 3:] == 0) & (up_.sum(-1, keepdims=True) > 0), up_, img[..., :3])
    im = bpy.data.images.new("far mountains", na, K, alpha=True, float_buffer=True); im.alpha_mode = "CHANNEL_PACKED"; im.colorspace_settings.name = "Non-Color"; im.pixels.foreach_set(img.ravel()); im.update(); im.file_format = "OPEN_EXR"; im.pack()
    zz = np.linspace(0, ZT, 40)[:, None] + ICE; a_ = np.linspace(az_[0], az_[-1], 240)[None]; q = np.sqrt(np.clip(.779 ** 2 - zz ** 2, 0, None)); X = np.stack([q * np.cos(a_), q * np.sin(a_), zz + 0 * a_], -1); g = G(); g.grid(X, 0); n = N("k hills"); uv = n("Attribute", dict(attribute_name="uvw")).outputs["Vector"]; t = n("TexImage", dict(interpolation="Linear", extension="EXTEND")); t.image = im; n.put(t, "Vector", uv); m = n.out(n("MixShader", None, Fac=t.outputs["Alpha"], i1=n("BsdfTransparent"), i2=n("Emission", None, Color=t.outputs["Color"], Strength=1.0))); m.cycles.emission_sampling = "NONE"; o = g.obj("far mountains", c, [m], 1.0); U2, V2 = np.meshgrid(np.linspace(0, 1, 240), np.linspace(0, 1, 40)); o.data.attributes.new("uvw", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.stack([U2, V2, 0 * U2], -1).astype(np.float32).ravel()); o.visible_shadow = o.visible_diffuse = False
    X = np.stack([.776 * np.cos(A), .776 * np.sin(A), ICE + .012 + .030 * D + np.minimum(H_ * .72, .33)], -1); X *= np.minimum(1, .776 / np.linalg.norm(X, axis=-1, keepdims=True))
    r_ = np.random.default_rng(6); g = G()                     # lights of far farms
    for q in range(34): i, j = r_.integers(20, 130), r_.integers(120, na - 120); j = int(np.clip(260 + 300 * (q % 4) + r_.normal(0, 45), 60, na - 60)); p = X[i, j] * .995; g.ell(p + [0, 0, .002], (r_.uniform(.0008, .0016),) * 3, 0, None, 8, 6)
    n = N("k farm lights"); g.obj("far farms", c, [n.out(n("Emission", None, Color=(1.0, .56, .22), Strength=7.0))], 1.0); return o
def aurora(c, mir=False):
    """folded curtains: every fold travels along the band (two shapes, cosine and sine). u along, v up"""
    out = []; B = [ # curve through points (x, y, foot), height, seconds for one wave, folds, strength, seed
        ([(-.80, -.06, .16), (-.72, .33, .04), (-.42, .64, .05), (-.05, .76, .10), (.28, .73, .02), (.62, .47, .06), (.80, .02, .18)], .60, 6.5, 5.0, 1.0, 1), ([(-.70, -.14, .30), (-.42, .20, .27), (-.05, .34, .40), (.32, .26, .30), (.70, -.10, .34)], .32, 8.5, 4.0, .60, 2), ([(-.30, .62, -.02), (-.02, .70, -.03), (.30, .64, -.04)], .34, 10.0, 3.0, .55, 3)]
    from folk import spline
    for i, (K, H, T, nf, st, sd) in enumerate(B):
        nu, nv = 520, 28; P = spline(np.array(K), nu); u = np.linspace(0, 1, nu); t = np.gradient(P[:, :2], axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; nn = np.stack([-t[:, 1], t[:, 0]], 1); v = np.linspace(0, 1, nv)[:, None]
        def shape(ca, sa):
            ph = u * nf * TAU_; a1 = (.036, .050, .034)[i] * (np.sin(ph) * ca - np.cos(ph) * sa); ph2 = u * nf * 2.7 * TAU_ + 1.3; a2 = .012 * (np.sin(ph2) * ca - np.cos(ph2) * sa); q = (a1 + a2) * np.sin(np.pi * u) ** .5; al = .024 * (np.cos(ph) * ca + np.sin(ph) * sa); x = P[:, 0] + nn[:, 0] * q + t[:, 0] * al; y = P[:, 1] + nn[:, 1] * q + t[:, 1] * al; hh = H * (.70 + .30 * np.sin(u * 7 + sd)); ln = (.05, .30, .05)[i]; X = np.stack([x - x * ln * .8 * v, y - y * ln * v, P[:, 2] + .012 * np.sin(ph * .5) + hh * v], -1); X[..., 2] = 2 * ICE - X[..., 2] if mir else X[..., 2]; return soft(X, .84, .776)
        X0 = shape(0, 0); g = G(); g.grid(X0, 0); 
        n = N(f"aurora {i}{mir}"); uv = n("Attribute", dict(attribute_name="uvw")).outputs["Vector"]; s = n("SeparateXYZ", None, Vector=uv); uu, vv = s.outputs[0], s.outputs[1]; tm = n("Value").outputs[0]; key(tm, "default_value", [(0, 0.0), (60, 60.0)]); fc_lin(n.t)
        ray = n("TexNoise", None, Vector=n("CombineXYZ", None, X=n.math("ADD", n.math("MULTIPLY", uu, 95 * (nf / 5)), n.math("MULTIPLY", tm, .22)), Y=n.math("MULTIPLY", vv, .5), Z=n.math("MULTIPLY", tm, .16)), Scale=1.0, Detail=5, Roughness=.62).outputs[0]; big = n("TexNoise", None, Vector=n("CombineXYZ", None, X=n.math("SUBTRACT", n.math("MULTIPLY", uu, 7.0), n.math("MULTIPLY", tm, .42)), Y=3.3 * i, Z=n.math("MULTIPLY", tm, .10)), Scale=1.0, Detail=2).outputs[0]
        rays = n.math("ADD", .07, n.math("MULTIPLY", n.math("POWER", n.ramp(ray, [(.38, 0.0), (.68, 1.0)]), 1.6), 1.7)); bigs = n.math("ADD", .06, n.math("MULTIPLY", n.ramp(big, [(.38, 0.0), (.62, 1.0)]), 1.35)); reach = n.math("DIVIDE", vv, n.math("ADD", .35, n.math("MULTIPLY", ray, 1.0)))
        prof = n.ramp(reach, [(0, 0.0), (.035, .85), (.10, 1.0), (.30, .55), (.62, .20), (1.0, 0.0)]); ends = n.ramp(n.math("ABSOLUTE", n.math("SUBTRACT", uu, .5)), [(.18, 1.0), (.485, 0.0)]); col = n.ramp(reach, [(0, (.10, 1.0, .42)), (.07, (.22, .85, .50)), (.18, (.95, .16, .72)), (.45, (.62, .10, 1.0)), (1.0, (.20, .05, .75))])
        w = n("Value").outputs[0]; key(w, "default_value", [(0, .62), (T0 - .1, .62), (T0 + 1.2, 1.0), (57, 1.0)]); al = n.math("MULTIPLY", n.math("MULTIPLY", n.math("MULTIPLY", rays, bigs), n.math("MULTIPLY", prof, ends)), n.math("MULTIPLY", w, st)); m = n.out(n("AddShader", None, i0=n("BsdfTransparent"), i1=n("Emission", None, Color=col, Strength=n.math("MULTIPLY", al, .75 if mir else 1.15))))
        o = g.obj(f"aurora {i}{mir * chr(109)}", c, [m], 1.0); U_, V_ = np.meshgrid(u, v[:, 0]); o.data.attributes.new("uvw", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.stack([U_, V_, 0 * U_], -1).astype(np.float32).ravel()); o.shape_key_add(name="Basis")
        for nm, X, fn in (("cos", shape(1, 0), np.cos), ("sin", shape(0, 1), np.sin)):
            k = o.shape_key_add(name=nm); k.slider_min = -1; k.data.foreach_set("co", X.astype(np.float32).ravel())
            for q in np.arange(0, 60.1, .5): k.value = float(fn(TAU_ * q / T + sd)); k.keyframe_insert("value", frame=q * FPS)
        o.visible_shadow = False; o.visible_diffuse = False; out.append(o)
    return out
def fc_lin(id_):
    for la in id_.animation_data.action.layers:
        for st in la.strips:
            for b in st.channelbags:
                for f in b.fcurves:
                    for q in f.keyframe_points: q.interpolation = "LINEAR"
# ------------------------------------------------------------ ice palace and stalls
def ice_mat(name, em, col=(.18, .30, 1.0)):
    n = N(name); ob = n("TexCoord").outputs["Object"]; a = n("TexNoise", None, Vector=ob, Scale=28, Detail=8, Roughness=.65).outputs[0]; v = n("TexVoronoi", dict(feature="DISTANCE_TO_EDGE"), Vector=n("VectorMath", dict(operation="ADD"), i0=ob, i1=n("VectorMath", dict(operation="SCALE"), i0=n("TexNoise", None, Vector=ob, Scale=45, Detail=5).outputs["Color"], Scale=.045)).outputs[0], Scale=19).outputs[0]; cr = n.math("MULTIPLY", n.ramp(v, [(0, .8), (.035, 0.0)]), n.ramp(a, [(.45, 0.0), (.62, 1.0)])); t = n("Attribute", dict(attribute_name="tone")).outputs["Fac"]; lw = n("LayerWeight", None, Blend=.35).outputs["Facing"]
    hg = n.ramp(n.math("MULTIPLY", n("SeparateXYZ", None, Vector=ob).outputs[2], 1.0), [(.0, 1.25), (.14, .55), (.42, .22)]); es = n.math("MULTIPLY", n.math("MULTIPLY", n.math("ADD", .25, n.math("MULTIPLY", a, 1.1)), n.math("SUBTRACT", 1.15, lw)), n.math("MULTIPLY", hg, n.math("ADD", .12, n.math("MULTIPLY", n.math("POWER", t, 1.6), 1.5)))); nz = n("SeparateXYZ", None, Vector=n("NewGeometry").outputs["Normal"]).outputs[2]; sn = n.math("MULTIPLY", n.math("SUBTRACT", n.math("ADD", nz, n.math("MULTIPLY", a, .5)), .85), 6, True)
    c = n("Mix", dict(data_type="RGBA"), i0=n.math("MAXIMUM", n.math("MULTIPLY", cr, .5), sn), i6=(.075, .13, .27), i7=(.74, .79, .92)).outputs[2]; return n.out(n("BsdfPrincipled", None, Base_Color=c, Roughness=n.math("ADD", .10, n.math("MULTIPLY", n.math("MAXIMUM", a, sn), .35)), Emission_Color=col, Emission_Strength=n.math("MULTIPLY", n.math("MULTIPLY", es, em), n.math("SUBTRACT", 1.0, sn)), Normal=n("Bump", None, Height=n.math("ADD", a, n.math("MULTIPLY", cr, .4)), Strength=.35, Distance=.002).outputs[0], Coat_Weight=.6, Coat_Roughness=.05))
def palace(c, at, rot, s):
    """walls and towers of sawn lake ice, blocks with joints, real metres times s"""
    r = np.random.default_rng(4); g = G()
    def ring(x, y, rad, z0, z1, n, bh=.45, taper=0.0, gate=None):
        n = int(n * 1.35) // 2 * 2; j = 0; z = z0
        while z < z1 - .01:
            q = rad * (1 - taper * (z - z0) / (z1 - z0)); a = (np.arange(n) + .5 * (j % 2)) * TAU_ / n; w = TAU_ * q / n; keep = np.ones(n, bool)
            if gate and z < gate: keep = np.abs((a + np.pi / 2 + np.pi) % TAU_ - np.pi) > .42
            C = np.stack([x + q * np.cos(a), y + q * np.sin(a), 0 * a + z + bh / 2], -1)[keep]; g.boxes(C + r.normal(0, .012, C.shape), np.stack([np.full(len(C), .50), np.full(len(C), w * 1.02), np.full(len(C), bh * .965)], -1), Rz(a[keep] + r.normal(0, .015, len(C))), .06, 0, r.random(len(C))); z += bh; j += 1
        a = np.arange(n) * TAU_ / n; q = rad * (1 - taper) + .14; k = a[::2]; g.boxes(np.stack([x + q * np.cos(k), y + q * np.sin(k), 0 * k + z + .28], -1), (.42, TAU_ * q / n * .95, .56), Rz(k), .06, 0, r.random(len(k))); return z
    def spire(x, y, rad, z, h, m=0): g.lathe([(rad * 1.12, z), (rad * .98, z + .10), (rad * .55, z + h * .45), (rad * .22, z + h * .80), (.03, z + h)], (x, y, 0), "z", m, 12, None, False, .6)
    def wall(p, q, h, n):
        p, q = np.array(p, float), np.array(q, float); d = q - p; L = np.hypot(*d); a = np.arctan2(d[1], d[0]); m = max(2, int(L / 1.0))
        for j in range(n):
            u = (np.arange(m) + (.5 if j % 2 else .25)) / m; u = u[u < 1]; C = np.stack([p[0] + d[0] * u, p[1] + d[1] * u, 0 * u + (j + .5) * h / n], -1); g.boxes(C, (L / m * .985, .5, h / n * .965), Rz(np.full(len(C), a) + r.normal(0, .012, len(C))), .06, 0, r.random(len(C)))
        u = np.arange(0, 1, 1.1 / L); g.boxes(np.stack([p[0] + d[0] * u, p[1] + d[1] * u, 0 * u + h + .25], -1), (.55, .45, .5), Rz(np.full(len(u), a)), .05, 0, r.random(len(u)))
    for x, y, rad, z1, n, sp in ((-3.6, 0, 1.15, 5.0, 12, 2.6), (3.6, 0, 1.15, 4.2, 12, 2.4), (0, 2.0, 1.9, 7.4, 18, 0), (-1.9, 2.4, .85, 9.3, 9, 3.0), (1.6, 2.9, .75, 8.2, 9, 2.6), (-5.3, 1.5, .95, 6.2, 11, 2.4)): z = ring(x, y, rad, 0, z1, n); (spire(x, y, rad * .86, z - .1, sp) if sp else None)
    z = ring(0, 2.0, 1.25, 7.4, 9.6, 12); spire(0, 2.0, 1.05, z - .1, 4.6); wall((-2.6, -.1), (-1.0, -.1), 3.0, 5); wall((1.0, -.1), (2.6, -.1), 3.0, 5); wall((-4.4, .4), (-4.9, .9), 3.0, 5); wall((3.2, 1.0), (1.8, 2.3), 3.2, 5)
    for i in range(11): a = np.pi * (i + .5) / 11; g.box((1.15 * np.cos(a), -.1, 1.95 + 1.15 * np.sin(a)), (.42, .62, .33), 0, Ry(-(a - np.pi / 2)) , .04, r.random())
    for x in (-1.15, 1.15):
        for j in range(3): g.box((x, -.1, .33 + .65 * j), (.5, .66, .62), 0, None, .05, r.random())
    for x, y, rad, z in ((-3.6, 0, 1.15, 4.95), (3.6, 0, 1.15, 4.05), (0, 2.0, 1.9, 7.2), (-5.3, 1.5, .95, 6.3)):       # icicles under the battlements
        for q in range(26): a = -np.pi / 2 + r.uniform(-1.5, 1.5); L_ = r.uniform(.15, .75); p = np.array([x + (rad + .30) * np.cos(a), y + (rad + .30) * np.sin(a), z]); g.tube([p, p - [0, 0, L_ * .5], p - [0, 0, L_]], [.05, .032, .004], 0, 5, .7)
    for x, y, zz in ((-3.6, -1.12, 3.2), (3.6, -1.12, 2.7), (0, .10, 5.6), (-1.9, 1.56, 7.6), (0, .76, 8.4), (-.75, .24, 4.4), (.75, .24, 4.4)): g.ell((x, y, zz), (.16, .10, .34), 1, None, 12, 8)
    for i in range(16): x = -4.6 + 9.4 * r.random(); g.box((x, -1.4 - 1.2 * r.random(), .16), (.7, .5, .34), 0, Rz(np.array(r.uniform(0, 3))), .06, r.random())
    n = N("k lit window"); m = n.out(n("Emission", None, Color=(.75, .35, 1.0), Strength=5.0)); o = g.obj("ice palace", c, [ice_mat("k palace ice", .42), m], s); o.location = at; o.rotation_euler = (0, 0, rot); return o
def stalls(c, spots, s):
    """little wooden Christmas stalls"""
    r = np.random.default_rng(8); g = G(); W, D, SN, RED, WH, LG, GR, GLD, ORG = range(9); n = N("k boards"); ob = n("TexCoord").outputs["Object"]; a = n("TexNoise", None, Vector=n("Mapping", None, Vector=ob, Scale=(60, 60, 500)), Scale=1, Detail=5).outputs[0]; t = n("Attribute", dict(attribute_name="tone")).outputs["Fac"]; wood = n.out(n("BsdfPrincipled", None, Base_Color=n.ramp(n.math("ADD", n.math("MULTIPLY", a, .6), n.math("MULTIPLY", t, .4)), [(.2, (.055, .025, .013)), (.8, (.26, .13, .06))]), Roughness=.7))
    n = N("k lantern"); lan = n.out(n("Emission", None, Color=(1, .50, .16), Strength=14.0)); mats = [wood, pbr("k dark wood", (.035, .018, .012), .7), snow_mat("k roof snow"), pbr("k red cloth", (.36, .02, .05), .7), pbr("k white cloth", (.62, .55, .48), .7), lan, pbr("k green", (.02, .10, .05), .6), pbr("k tin", (.8, .55, .2), .25, 1.0), pbr("k ginger", (.42, .17, .05), .6)]
    for q, (x, y, z, rot, kind) in enumerate(spots):
        R = Rz(np.array(rot)); f = lambda p: R @ np.asarray(p, float) + [x / s, y / s, z / s]; bx = lambda p, d, m=0, b=.02, RR=None, a=0.: g.box(f(p), d, m, R if RR is None else R @ RR, b, a)
        for sx in (-1.2, 1.2):
            for sy in (-.7, .8): bx((sx, sy, 1.1), (.10, .10, 2.3), D)
        for i in range(12): bx((-1.1 + .2 * i, .8, 1.15), (.19, .04, 2.2), W, .01, None, r.random()); bx((-1.1 + .2 * i, -.72, .50), (.19, .04, .92), W, .01, None, r.random())
        for sx in (-1.2, 1.2):
            for i in range(7): bx((sx, -.6 + .21 * i, 1.15), (.04, .20, 2.2), W, .01, None, r.random())
        bx((0, -.85, 1.0), (2.6, .50, .06), W, .015, None, .8); bx((0, .55, 1.55), (2.2, .30, .04), W, .01, None, .6)
        for sy, an in ((-1, .55), (1, -.55)): bx((0, sy * .62, 2.62), (2.95, 1.55, .06), D, .02, Rx(-sy * .55)); bx((0, sy * .62, 2.70), (3.0, 1.60, .15), SN, .07, Rx(-sy * .55))
        for i in range(12): bx((-1.32 + .24 * i, -1.42, 1.98), (.235, .46, .02), RED if i % 2 else WH, .008, Rx(.5)); bx((-1.32 + .24 * i, -1.62, 1.80), (.235, .02, .16), RED if i % 2 else WH, .008)
        for sx in (-1.05, 0.0, 1.05): p = f((sx, -1.15, 1.72)); g.box(p, (.15, .15, .20), LG, R, .03); g.boxes([p + [0, 0, .13], p - [0, 0, .12]], (.20, .20, .04), R[None], .01, D); g.tube([p + [0, 0, .14], p + [0, 0, .40]], .010, D, 4)
        for i in range(26):
            p = f((r.uniform(-1.05, 1.05), r.uniform(-1.02, -.70), 1.10)); m = (ORG, RED, GLD, WH, GR)[(i + q) % 5]
            if i % 3 == 0: g.lathe([(.05, -.07), (.06, .07), (.045, .07)], p, "z", m, 10)
            elif i % 3 == 1: g.ell(p, (.07, .07, .07), m, None, 9, 6)
            else: g.box(p, (.13, .10, .12), m, Rz(np.array(r.uniform(0, 3))), .02)
        for i in range(12): p = f((-1.0 + .18 * i, .55, 1.68)); g.box(p, (.11, .10, r.uniform(.14, .26)), (RED, GLD, GR, ORG, WH)[(i * 3 + q) % 5], R, .02)
        for i in range(7): g.ell(f((-1.0 + .33 * i, -1.10, 1.45 + .03 * (i % 2))), (.055, .03, .07), (ORG, RED)[i % 2], None, 8, 6)
        if kind == 0: g.tube([f((.8, .2, 2.7)), f((.8, .2, 3.45))], .10, D, 8)
        for i in range(3): bx((1.75 + .1 * (i % 2), -.3 + .5 * i, .22), (.45, .42, .44), W, .02, Rz(np.array(.3 * i)), .3 * i); g.ell(f((1.75 + .1 * (i % 2), -.3 + .5 * i, .46)), (.24, .22, .06), SN, None, 10, 6)
    return g.obj("stalls", c, mats, s)
