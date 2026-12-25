"""balloons: painted silk envelope, net, burner, wicker basket, person and cargo"""
from kit import *
from sky import W_, MA, sep
BT = [(0, 0), (21.2, 0), (21.30, .35), (21.46, .92), (21.60, 1.0), (21.78, .90), (21.95, 1.0), (22.2, .93), (22.42, 1.0), (22.7, .92), (22.95, 1.0), (23.18, .95), (23.42, .55), (23.9, .39), (24.6, .33), (26.0, .31), (28, .33), (31, .31), (34, .33)]
def burnkey(o, path, lo, hi, idx=-1, rest=None): key(o, path, [(t, lo + (hi - lo) * v) if t < 23.3 or rest is None else (t, rest + (hi - lo) * (v - .33)) for t, v in BT], idx)
def drv(o, path, idx, ex): d = o.driver_add(path, idx).driver if idx >= 0 else o.driver_add(path).driver; d.type = "SCRIPTED"; d.expression = ex
def empty(name, c, loc, par=None): e = bpy.data.objects.new(name, None); c.objects.link(e); e.location = loc; e.empty_display_size = .01; e.parent = par; return e
def on(o, par, loc=None): o.parent = par; (loc is not None and setattr(o, "location", loc)); return o
def tubes(name, L, c, mat, sides=6):
    """many tubes in one mesh: L = [(points, radius), ...]"""
    VV = []; FF = []; k = 0; a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    for P, r in L:
        P = np.asarray(P, float); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-12; nn = np.cross(T[0], [.3, .2, .93]); r = np.broadcast_to(r, len(P))
        for p, t, q in zip(P, T, r): nn = nn - t * (nn @ t); nn /= np.linalg.norm(nn) + 1e-12; b = np.cross(t, nn); VV.append(p + q * (np.outer(np.cos(a), nn) + np.outer(np.sin(a), b)))
        i, j = np.meshgrid(np.arange(len(P) - 1), np.arange(sides), indexing="ij"); x = k + i * sides + j; y = k + i * sides + (j + 1) % sides; FF.append(np.stack([x, y, y + sides, x + sides], -1).reshape(-1, 4)); k += len(P) * sides
    return quads(name, np.concatenate(VV), np.concatenate(FF), c, mat)
def lathe(name, prof, c, mat, seg=48, f=None):
    a = np.linspace(0, 2 * np.pi, seg, endpoint=False); V = np.concatenate([np.stack([r * np.cos(a), r * np.sin(a), 0 * a + z], -1) for r, z in prof]); V = f(V) if f else V
    i, j = np.meshgrid(np.arange(len(prof) - 1), np.arange(seg), indexing="ij"); x = i * seg + j; y = i * seg + (j + 1) % seg; return quads(name, V, np.stack([x, y, y + seg, x + seg], -1).reshape(-1, 4), c, mat)
def blob(name, c, mat, size, loc, par, rot=(0, 0, 0), lump=.06, seed=0, seg=28):
    o = ball(name, 1.0, c, mat, seg, seg * 2 // 3); r = np.random.default_rng(seed); V = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", V); V = V.reshape(-1, 3)
    for _ in range(5): w = r.normal(0, 3, 3); V = V * (1 + lump * np.sin(V @ w + r.uniform(0, 6)))[:, None]
    o.data.vertices.foreach_set("co", (V * np.array(size)).astype(np.float32).ravel()); o.data.update(); o.rotation_euler = rot; return on(o, par, loc)
def up2(L, h, w):
    def bw(m, n): x = np.linspace(0, m - 3.001, n); i = x.astype(int); f = x - i; W = np.zeros((n, m)); [np.add.at(W, (np.arange(n), i + k), q) for k, q in enumerate([(1 - f) ** 2 / 2, .5 + f * (1 - f), f * f / 2])]; return W
    return bw(L.shape[0], h) @ L @ bw(L.shape[1], w).T
def fbm2(rng, h, w, m0=6, o=5): return sum(up2(rng.uniform(-1, 1, (m0 * 2 ** k * h // w + 4, m0 * 2 ** k + 4)), h, w) * .55 ** k for k in range(o))
def enc(A, T): C = np.clip(A, 0, 1); return np.concatenate([np.where(C < .0031308, C * 12.92, 1.055 * C ** (1 / 2.4) - .055), np.clip(T, 0, 1)[..., None]], -1).astype(np.float32)
def raw(name, B): i = bpy.data.images.new(name, B.shape[1], B.shape[0], alpha=True); i.alpha_mode = "CHANNEL_PACKED"; i.pixels.foreach_set(B.ravel()); i.pack(); return i
RED, CREAM, GOLD, NAVY = [np.array(x) for x in ((.42, .010, .018), (.84, .70, .50), (.78, .42, .07), (.010, .022, .085))]
def seg_d(X, Y, a, b): d = np.array(b) - np.array(a); t = np.clip(((X - a[0]) * d[0] + (Y - a[1]) * d[1]) / (d @ d + 1e-9), 0, 1); return np.hypot(X - a[0] - t * d[0], Y - a[1] - t * d[1])
def star_d(X, Y, r, q=.42):
    a = np.arctan2(X, Y); s = np.pi / 5; a = np.abs((a + s) % (2 * s) - s); R0 = np.hypot(X, Y); x, y = R0 * np.sin(a), R0 * np.cos(a); p = np.array([r * q * np.sin(s), r * q * np.cos(s)]); e = p - np.array([0, r]); nrm = np.array([-e[1], e[0]]) / np.hypot(*e); return x * nrm[0] + (y - r) * nrm[1]
def paint(kind, W=4096, Hh=2048, ng=24, seed=1):
    """colour and light transmission of the silk; x = round the envelope, y = from mouth to crown"""
    cf = f"{W_}tmp/silk_{kind}_{W}.npy"
    if os.path.exists(cf) and not os.environ.get("REPAINT"): return raw("silk " + kind, np.load(cf))
    rng = np.random.default_rng(seed); u = (np.arange(W) + .5) / W * ng; v = (np.arange(Hh) + .5) / Hh; g = np.floor(u).astype(int); f = u - g; px = W / ng; aa = lambda d: np.clip(.5 - d, 0, 1)
    X = np.broadcast_to((f - .5) * px, (Hh, W)); Vv = np.broadcast_to(v[:, None], (Hh, W)); A = np.zeros((Hh, W, 3)); T = np.ones((Hh, W)); lay = lambda m, col, t=None: (A.__setitem__(slice(None), A * (1 - m[..., None]) + np.asarray(col) * m[..., None]), t is not None and T.__setitem__(slice(None), T * (1 - m) + t * m))
    if kind == "hero":
        A[:] = np.where((g % 2 == 0)[None, :, None], RED, CREAM); s = W / 4096; ed = np.abs(X) - px * .5
        lay(aa(np.abs(ed + 15 * s) - 4.5 * s), GOLD, .8)
        lo, hi = .47 * Hh, .60 * Hh; Yy = (np.arange(Hh) + .5)[:, None]; b = aa(np.abs(Yy - (lo + hi) / 2) - (hi - lo) / 2) * np.ones((1, W)); lay(b, NAVY, .42)
        for y0, w in [(lo, 7), (hi, 7), (lo + 20 * s, 2), (hi - 20 * s, 2), (.90 * Hh, 6), (.13 * Hh, 5)]: lay(aa(np.abs(Yy - y0) - w * s) * np.ones((1, W)), GOLD, .6)
        # hanging points under and over the band
        for y0, si in ((lo, -1), (hi, 1)): lay(aa(np.where((Yy - y0) * si > 0, np.abs(X) * 1.1 + (Yy - y0) * si * 1.35 - 74 * s, 9)), GOLD, .7); lay(aa(np.where((Yy - y0) * si > 0, np.abs(X) * 1.1 + (Yy - y0) * si * 1.35 - 62 * s, 9)), NAVY, .42)
        c0 = int((lo + hi) / 2); hw = int(px // 2)
        for k in range(ng):
            x0 = int((k + .5) * px); sl = (slice(c0 - 125 * W // 4096, c0 + 125 * W // 4096), slice(x0 - hw, x0 + hw)); Yt, Xt = np.meshgrid(np.arange(sl[0].start, sl[0].stop) - c0, np.arange(sl[1].start, sl[1].stop) - x0, indexing="ij"); Xt = Xt / s; Yt = Yt / s; an = rng.normal(0, .09); Xr, Yr = Xt * np.cos(an) - Yt * np.sin(an), Xt * np.sin(an) + Yt * np.cos(an); sub, st = A[sl], T[sl]
            def dab(d, col, t): m = np.clip(.5 - d, 0, 1); sub[:] = sub * (1 - m[..., None]) + np.array(col) * m[..., None]; st[:] = st * (1 - m) + t * m
            if k % 2 == 0:
                dab(star_d(Xr, Yr, 56), GOLD * 1.1, 1.0); dab(star_d(Xr, Yr, 34), (.95, .68, .26), 1.0)
                for q in range(4): dab(star_d(Xt - (54 if q % 2 else -54), Yt - (72 if q < 2 else -72), 11), (.9, .8, .6), 1.0)
            else:
                tt = np.linspace(-1, 1, 26); stem = np.stack([14 * np.sin(tt * 1.5), 78 * tt], 1); d = np.min([seg_d(Xr, Yr, a, b_) for a, b_ in zip(stem[:-1], stem[1:])], 0) - 2.2; dab(d, (.25, .12, .05), .5); nd = []
                for q, (a, b_) in enumerate(zip(stem[:-1], stem[1:])):
                    for si in (-1, 1): ln = (44 - 26 * (q / 25)) * rng.uniform(.8, 1.1); th = .95 + rng.normal(0, .08); nd.append(seg_d(Xr, Yr, a, a + ln * np.array([si * np.sin(th), np.cos(th)])))
                dab(np.min(nd, 0) - 2.0, (.16, .40, .16), .9)
                for q in ((-9, -52), (7, -60), (-2, -40)): dab(np.hypot(Xr - q[0], Yr - q[1]) - 7.5, (.75, .02, .02), .9)
        cr = aa((.955 - Vv) * Hh); lay(cr, GOLD, .55)
        for (pu, pv, w, hgt, col) in [(17.45, .36, 46, 34, (.70, .50, .33)), (15.55, .74, 34, 40, (.50, .05, .03)), (18.6, .22, 30, 26, (.60, .47, .36))]:           # mended places
            d = np.maximum(np.abs((u[None] - pu) * px / s) - w, np.abs((Vv - pv) * Hh / s) - hgt); lay(np.clip(.5 - d, 0, 1), col, .6); lay(np.clip(1.2 - np.abs(d + 5), 0, 1) * ((np.floor((u[None] * px + Vv * Hh) / (5 * s)) % 2) > 0), (.9, .85, .7))
    elif kind == "green": q = (np.floor(u[None] + Vv * 9) % 4); A[:] = np.where((q < 2)[..., None], (.03, .16, .09), (.80, .66, .42)); lay(aa(np.abs(Vv - .62) * Hh - 16), GOLD)
    elif kind == "blue":
        A[:] = (.02, .05, .22); lay(((g % 4) == 0)[None] * np.ones((Hh, 1)), (.75, .72, .66)); X2 = ((u[None] / 2) % 1 - .5) * px * 2; Y2 = ((Vv * 7) % 1 - .5) * Hh / 7; lay(aa(star_d(X2, Y2, 15)), GOLD)
    else: z = np.abs((u[None] % 2) - 1) * .06; q = np.floor((Vv + z) * 8) % 2; A[:] = np.where((q > 0)[..., None], (.62, .17, .02), (.82, .72, .56))
    n1 = fbm2(rng, Hh, W, 7, 6); st = up2(rng.uniform(-1, 1, (5, 260)), Hh, W) * .5 + up2(rng.uniform(-1, 1, (7, 900)), Hh, W) * .5; A *= (1 + .16 * n1 + .10 * st)[..., None]; A *= (1 - .12 * np.clip(n1 + st, 0, 1))[..., None] ** np.array([1, 1.4, 2.0])
    pn = np.abs(((Vv * 19 + (g % 2)[None] * .0) + .5) % 1 - .5) / 19 * Hh; sc = W / 4096; m = np.clip(1.5 * sc + .5 - pn, 0, 1); A *= 1 - .45 * m[..., None]; T *= 1 - .4 * m
    e = px * .5 - np.abs(X); m = np.clip(5.5 * sc + .5 - e, 0, 1); A = A * (1 - .72 * m[..., None]) + np.array((.10, .035, .015)) * .72 * m[..., None]; T *= 1 - .72 * m
    m = np.clip(1.1 * sc + .5 - np.abs(e - 9 * sc), 0, 1) * ((np.floor(Vv * Hh / (4 * sc)) % 2) > 0); A = A * (1 - .6 * m[..., None]) + np.array((.75, .6, .4)) * .6 * m[..., None]
    so = np.clip((.085 + .03 * n1 - Vv) / .07, 0, 1) ** 1.3; A *= (1 - .88 * so)[..., None]; T *= 1 - .75 * so; B = enc(A, T); os.makedirs(W_ + "tmp", exist_ok=True); np.save(cf, B); return raw("silk " + kind, B)
PZ = np.array([(0, .115), (.03, .125), (.10, .185), (.22, .275), (.36, .37), (.50, .438), (.62, .458), (.74, .432), (.85, .345), (.93, .235), (.98, .115), (1.0, .0)])
def profile(m=200):
    t = np.linspace(0, 1, 2000); q = np.interp(t, np.linspace(0, 1, len(PZ)), PZ[:, 1]); z = np.interp(t, np.linspace(0, 1, len(PZ)), PZ[:, 0]); w = np.exp(-.5 * (np.arange(-300, 301) / 75) ** 2); w /= w.sum()
    q, z = [np.convolve(np.concatenate([2 * a[0] - a[300:0:-1], a, (a[-2:-302:-1] * (1 if a is z else -1))]), w, "valid") for a in (q, z)]; q = np.maximum(q - q[-1] * t ** 8, .0005); s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(q), np.diff(z)))]); s /= s[-1]; v = np.linspace(0, 1, m); return np.interp(v, s, q), np.interp(v, s, z), v
def silk(kind, tex, glow):
    n = N("silk " + kind); M = n.math; uv = n("UVMap"); im = n("TexImage"); im.image = tex; n.put(im, "Vector", uv.outputs[0]); im.interpolation = "Cubic"; col, tr = im.outputs[0], im.outputs[1]; v = sep(n, uv.outputs[0])[1]; ob = n("TexCoord").outputs["Object"]
    wr = n("TexNoise", None, Vector=n("Mapping", None, Vector=uv.outputs[0], Scale=(70, 26, 1)), Scale=1.0, Detail=5, Roughness=.6, Distortion=.8).outputs[0]; we = n("TexNoise", None, Vector=n("Mapping", None, Vector=uv.outputs[0], Scale=(150, 9, 1)), Scale=1.0, Detail=3).outputs[0]
    b = n("Bump", None, Height=M("ADD", M("MULTIPLY", wr, .6), M("MULTIPLY", we, .4)), Strength=.8, Distance=.0045).outputs[0]
    base = n("MixShader", None, Fac=M("MULTIPLY", tr, .52), i1=n("BsdfDiffuse", None, Color=col, Normal=b), i2=n("BsdfTranslucent", None, Color=col, Normal=b)); g = n("BsdfGlossy", None, Color=(1, .95, .9), Roughness=.36, Normal=b); fr = n("LayerWeight", None, Blend=.22, Normal=b).outputs[0]; sh = n("MixShader", None, Fac=M("MULTIPLY", fr, .35), i1=base, i2=g)
    val = n("Value"); gr = M("ADD", .24, M("MULTIPLY", 1.75, M("EXPONENT", M("MULTIPLY", v, -3.1)))); gam = n("Gamma", None, Color=col, Gamma=1.25); tint = n("Mix", dict(data_type="RGBA", blend_type="MULTIPLY")); tint.inputs[0].default_value = 1; n.t.links.new(gam.outputs[0], tint.inputs[6]); tint.inputs[7].default_value = (1.0, .50, .34, 1)
    st = M("MULTIPLY", M("MULTIPLY", val.outputs[0], gr), M("MULTIPLY", tr, M("MULTIPLY", M("ADD", .38, M("MULTIPLY", wr, 1.24)), M("SUBTRACT", 1.08, M("MULTIPLY", M("POWER", n("LayerWeight", None, Blend=.5, Normal=b).outputs[1], 2.0), .75))))); e = n("Emission", None, Color=tint.outputs[2], Strength=st); n.out(n("AddShader", None, i0=sh, i1=e)); return n.m, val.outputs[0]
def envelope(name, c, H, kind, ng=24, per=14, m=190, seed=3, texw=4096):
    q, z, v = profile(m); nu = ng * per + 1; th = np.linspace(0, 2 * np.pi, nu); rng = np.random.default_rng(seed); f = (th * ng / 2 / np.pi) % 1; bul = 1 - np.abs(2 * f - 1) ** 2.4; Q = q[:, None] * (1 - .022 + .040 * bul[None] * np.clip(v / .06, 0, 1)[:, None] * np.clip((1 - v) / .05, 0, 1)[:, None])
    wr = up2(rng.uniform(-1, 1, (70, ng * 3)), m, nu); wr2 = up2(rng.uniform(-1, 1, (18, ng * 4)), m, nu); side_ = (1 - bul)[None] * .8 + .25; Q = Q + (.0085 * wr * side_ * (1.35 - v[:, None]) + .0048 * wr2 * (1.2 - v[:, None])) * np.clip(q[:, None] / .1, 0, 1); Q = Q * (1 + .012 * np.cos(2 * th + .6)[None] * np.clip(1 - v, .2, 1)[:, None]); Q[:, -1] = Q[:, 0]
    Q[:8] += .010 * np.sin(th * 12 + 1.0)[None] * np.linspace(1, 0, 8)[:, None]; V = np.stack([Q * np.cos(th - np.pi / 2), Q * np.sin(th - np.pi / 2), np.broadcast_to(z[:, None], Q.shape)], -1).reshape(-1, 3) * H
    i, j = np.meshgrid(np.arange(m - 1), np.arange(nu - 1), indexing="ij"); a = i * nu + j; o = quads(name, V, np.stack([a, a + 1, a + nu + 1, a + nu], -1).reshape(-1, 4), c); uv = np.stack([np.broadcast_to(th / 2 / np.pi, Q.shape), np.broadcast_to(v[:, None], Q.shape)], -1).reshape(-1, 2); li = np.empty(len(o.data.loops), np.int32); o.data.loops.foreach_get("vertex_index", li); o.data.uv_layers.new(name="UVMap").data.foreach_set("uv", uv[li].astype(np.float32).ravel())
    mat, sock = silk(kind + name, paint(kind, texw, texw // 2, ng, seed), 1); o.data.materials.append(mat); return o, sock, (q * H, z * H, v)
def mats():
    r = {}; w = N("wicker"); ob = w("TexCoord").outputs["Object"]; a = w("TexNoise", None, Vector=ob, Scale=420, Detail=5).outputs[0]; r["wicker"] = w.out(w("BsdfPrincipled", None, Base_Color=w.ramp(a, [(.3, (.10, .045, .016)), (.55, (.30, .155, .055)), (.75, (.46, .27, .11))]), Roughness=.55, Normal=w("Bump", None, Height=a, Strength=.4, Distance=.0005).outputs[0]))
    r["leather"] = pbr("leather", (.075, .028, .012), .42); r["rope"] = pbr("rope", (.38, .27, .15), .85); r["dark"] = pbr("inside dark", (.02, .012, .008), .9); r["steel"] = pbr("old steel", (.35, .34, .33), .35, 1.0)
    for k, col in dict(burlap=(.30, .21, .12), coat=(.030, .040, .075), scarf=(.55, .030, .025), hat=(.16, .07, .03), fur=(.50, .40, .30), paperred=(.50, .02, .02), papergreen=(.03, .20, .08), paperblue=(.05, .10, .32), papergold=(.62, .36, .07), ribbon=(.85, .78, .62), bark=(.09, .05, .03), wood=(.32, .19, .09)).items():
        n = N(k); ob = n("TexCoord").outputs["Object"]; a = n("TexNoise", None, Vector=ob, Scale=260 if k != "coat" else 160, Detail=6).outputs[0]; n.out(n("BsdfPrincipled", None, Base_Color=n.ramp(a, [(.25, tuple(np.array(col) * .55)), (.75, tuple(np.array(col) * 1.35))]), Roughness=.45 if "paper" in k or k == "ribbon" else .85, Normal=n("Bump", None, Height=a, Strength=.5, Distance=.0008).outputs[0])); r[k] = n.m
    n = N("needles"); a = n("ObjectInfo").outputs["Random"]; g = n("TexNoise", None, Vector=n("TexCoord").outputs["Object"], Scale=300).outputs[0]; r["needle"] = n.out(n("BsdfPrincipled", None, Base_Color=n.ramp(g, [(.3, (.012, .060, .026)), (.7, (.060, .180, .075))]), Roughness=.55)); r["brass"] = brass("balloon brass"); n = N("lantern light"); r["lamp"] = n.out(n("Emission", None, Color=(1.0, .55, .20), Strength=9.0)); return r
def box(name, c, mat, size, loc, par, rot=(0, 0, 0), rib=None):
    o = quads(name, np.array([[x, y, z] for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)]) * size, [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]], c, mat); b = o.modifiers.new("b", "BEVEL"); b.width = min(size) * .09; b.segments = 3; o.rotation_euler = rot; on(o, par, loc)
    if rib:
        for k, s in enumerate(((1.02, .16, 1.02), (.16, 1.02, 1.02))): q = box(name + f" ribbon{k}", c, rib, tuple(np.array(size) * s), (0, 0, 0), o)
        P = lambda si: [(si * size[0] * .32 * np.sin(t) * (1 if t < 3 else 1), size[1] * .10 * np.sin(2 * t), size[2] * .5 + size[2] * .30 * np.sin(t / 2) ** 2 + .0004) for t in np.linspace(0, np.pi, 12)]
        on(tubes(name + " bow", [(P(1), size[0] * .06), (P(-1), size[0] * .06)], c, rib, 6), o)
    return o
def fir(name, c, mt, h, seed=5, nb=120):
    r = np.random.default_rng(seed); V = []; F = []; B = [(np.array([[0, 0, 0], [0, 0, h * .5], [0, 0, h]]), np.array([.03, .02, .004]) * h)]; k = 0
    for i in range(nb):
        t = (i + .5) / nb; z = h * (.10 + .88 * t); a = i * 2.4 + r.normal(0, .2); L = h * .30 * (1 - t) ** .85 + h * .025; d = np.array([np.cos(a), np.sin(a), .10 + .5 * t]); P = np.array([[0, 0, z] + d * L * s + np.array([0, 0, -.22 * L * s * s]) for s in np.linspace(0, 1, 7)]); B.append((P, np.linspace(.006, .002, 7) * h))
        for s in np.linspace(.12, 1, int(10 + 34 * (1 - t))):
            p = np.array([np.interp(s, np.linspace(0, 1, 7), P[:, q]) for q in range(3)])
            for _ in range(6):
                e = d / np.linalg.norm(d) * .75 + r.normal(0, .62, 3); e /= np.linalg.norm(e); w = np.cross(e, r.normal(size=3)); w /= np.linalg.norm(w); l = h * .046 * r.uniform(.7, 1.1); q = h * .0042; V += [p - w * q, p + w * q, p + e * l + w * q * .4, p + e * l - w * q * .4]; F.append([k, k + 1, k + 2, k + 3]); k += 4
    o = quads(name, V, F, c, mt["needle"], False); on(tubes(name + " wood", B, c, mt["bark"], 5), o); return o
def basket(c, mt, par, R0=.041, hb=.044, detail=True, who=True):
    """origin at the rim. Rounded square, woven for real"""
    sq = lambda a: (np.abs(np.cos(a)) ** 3.2 + np.abs(np.sin(a)) ** 3.2) ** (-1 / 3.2); ns = 44; L = []
    for i in range(19 if detail else 8): a = np.linspace(0, 2 * np.pi, ns * 6 + 1); z = -hb * (i + .5) / (19 if detail else 8); r = R0 * (1 - .10 * (-z / hb)) * sq(a) + .0010 * np.sin(a * ns / 2 + np.pi * i); L.append((np.stack([r * np.cos(a), r * np.sin(a), 0 * a + z], 1), .00125 * (1 if detail else 2.2)))
    for a in np.linspace(0, 2 * np.pi, ns, endpoint=False) + .001: q = np.linspace(0, 1, 6); r = R0 * (1 - .10 * q) * sq(np.array([a])); L.append((np.stack([r * np.cos(a), r * np.sin(a), -hb * q], 1), .0010))
    on(tubes("wicker", L, c, mt["wicker"], 6), par); a = np.linspace(0, 2 * np.pi, 121); rim = lambda z, k: np.stack([k * R0 * sq(a) * np.cos(a), k * R0 * sq(a) * np.sin(a), 0 * a + z], 1); on(tubes("leather rim", [(rim(.0008, 1.0), .0031), (rim(-hb, .91), .0024)], c, mt["leather"], 10), par)
    th = np.linspace(0, 2 * np.pi, 48, endpoint=False); V = np.concatenate([[[k * R0 * s * np.cos(t), k * R0 * s * np.sin(t), z] for t, s in zip(th, sq(th))] for k, z in ((.955, -.001), (.86, -hb), (.01, -hb))]); i, j = np.meshgrid(np.arange(2), np.arange(48), indexing="ij"); x = i * 48 + j; y = i * 48 + (j + 1) % 48; on(quads("basket lining", V, np.stack([x, y, y + 48, x + 48], -1).reshape(-1, 4), c, mt["dark"]), par)
    return sq
def person(c, mt, par, h=.080):
    """a grown person in a thick coat, seen from behind, looks to the sunset over the rim; origin at the feet"""
    E = empty("person", c, (.012, .006, -.043), par); E.rotation_euler = (-.10, .10, -.45); r = np.random.default_rng(8)
    pr = [(.0, .0), (.19, .0), (.200, .03), (.178, .18), (.158, .34), (.140, .50), (.145, .62), (.155, .72), (.140, .785), (.085, .83), (.05, .845), (.0, .85)]
    def fold(V): a = np.arctan2(V[:, 1], V[:, 0]); z = V[:, 2] / h; w = 1 + .05 * np.sin(a * 7 + 1) * np.clip(1 - z * 1.3, 0, 1) + .035 * np.sin(a * 13 + z * 9) * np.clip(1 - z, 0, 1) - .06 * np.exp(-((z - .50) / .02) ** 2); return V * np.stack([w, w * .74, 1 + 0 * w], 1)
    pp = np.array(pr); t = np.linspace(0, len(pp) - 1, 60); pp = np.stack([np.interp(t, np.arange(len(pp)), pp[:, k]) for k in (0, 1)], 1); on(lathe("coat", pp * h, c, mt["coat"], 56, fold), E); T = empty("head", c, (0, .002, .86 * h), E); drv(T, "rotation_euler", 2, ".10*sin(frame*0.021)"); drv(T, "rotation_euler", 0, "-.06+.05*sin(frame*0.013+1)")
    blob("head skin", c, pbr("skin", (.48, .26, .17), .5), (.058 * h, .066 * h, .075 * h), (0, 0, .055 * h), T); blob("wool hat", c, mt["scarf"], (.070 * h, .076 * h, .070 * h), (0, -.004 * h, .100 * h), T, lump=.02); blob("hat edge", c, mt["fur"], (.078 * h, .084 * h, .026 * h), (0, -.003 * h, .072 * h), T, lump=.05); blob("pompon", c, mt["fur"], (.028 * h,) * 3, (0, 0, .178 * h), T, lump=.10)
    a = np.linspace(0, 2 * np.pi, 40); on(tubes("scarf", [(np.stack([.066 * h * np.cos(a), .062 * h * np.sin(a), .838 * h + .012 * h * np.sin(a * 2) + 0 * a], 1), .026 * h), (np.stack([.070 * h * np.cos(a), .066 * h * np.sin(a), .868 * h + .010 * h * np.cos(a * 2)], 1), .021 * h)], c, mt["scarf"], 10), E)
    p = E; tl = [(0, -.066 * h, .845 * h)]
    for k in range(4): e = empty(f"scarf end {k}", c, tl[0] if k == 0 else (0, 0, -.085 * h), p); drv(e, "rotation_euler", 0, f"{-.55 if k == 0 else -.10}+.20*sin(frame*0.075-{k}*0.9)"); drv(e, "rotation_euler", 1, f"{.45 if k == 0 else .10}+.16*sin(frame*0.053-{k}*0.8+1)"); s = np.linspace(0, 1, 5); q = tubes(f"scarf cloth {k}", [(np.stack([0 * s, 0 * s, -.092 * h * s], 1), .021 * h)], c, mt["scarf"], 10); q.scale = (1.5, .38, 1); on(q, e); p = e
    arm = lambda pts, w: (np.array(pts) * h, np.interp(np.linspace(0, 1, len(pts)), [0, 1], w)); sm = lambda P: np.stack([np.interp(np.linspace(0, 1, 14), np.linspace(0, 1, len(P)), np.array(P)[:, k]) for k in range(3)], 1)
    # one hand holds a rope, the other lifts off the rail and waves a cloth at the other balloons. Two-bone arms, worked out for every picture
    from mathutils import Euler, Quaternion; ez = lambda a_, b_, t: (lambda u: u ** 3 * (u * (u * 6 - 15) + 10))(min(1, max(0, (t - a_) / (b_ - a_)))); O = Vector(E.location); L1, L2 = .0150, .0150; hs = empty("head look", c, (0, .002, .86 * h), E); T.parent = hs; T.location = (0, 0, 0)
    def arm(nm, hand):
        up = empty(nm + " upper", c, (0, 0, 0), par); lo = empty(nm + " lower", c, (0, 0, L1), up); s_ = np.linspace(0, 1, 7); a_ = tubes(nm + " sleeve", [(np.stack([0 * s_, 0 * s_, s_ * L1 * 1.02], 1), np.interp(s_, [0, .5, 1], [.0046, .0043, .0037]))], c, mt["coat"], 14); on(a_, up); blob(nm + " shoulder", c, mt["coat"], (.0050,) * 3, (0, 0, 0), up, lump=.03); blob(nm + " elbow", c, mt["coat"], (.0038,) * 3, (0, 0, 0), lo, lump=.04); b_ = tubes(nm + " cuff", [(np.stack([0 * s_, 0 * s_, s_ * L2 * .80], 1), np.interp(s_, [0, .75, .85, 1], [.0037, .0031, .0036, .0036]))], c, mt["coat"], 14); on(b_, lo); blob(nm + " mitten", c, mt["scarf"], (.0026, .0022, .0037), (0, 0, L2 * 1.0), lo, lump=.04); up.rotation_mode = lo.rotation_mode = "QUATERNION"; return up, lo
    uR, lR = arm("right arm", 0); uL, lL = arm("left arm", 1); ck = empty("cloth", c, (0, 0, L2 * 1.12), lR); cl = []
    for k in range(3): e = empty(f"cloth {k}", c, (0, 0, 0) if k == 0 else (0, 0, .0052), ck if k == 0 else cl[-1]); s_ = np.linspace(0, 1, 4); q_ = tubes(f"cloth piece {k}", [(np.stack([0 * s_, 0 * s_, s_ * .0056], 1), np.interp(s_, [0, 1], [.0014 + .0007 * k, .0021 + .0007 * k]))], c, mt["ribbon"], 10); q_.scale = (1.35, .22, 1); on(q_, e); cl.append(e)
    prev = {}
    def solve(up, lo, S_, H_, pole, f):
        d = H_ - S_; m_ = min(d.length, (L1 + L2) * .995); d.normalize(); x_ = (L1 ** 2 - L2 ** 2 + m_ ** 2) / 2 / m_; y_ = math.sqrt(max(0, L1 ** 2 - x_ ** 2)); p_ = (pole - d * pole.dot(d)).normalized(); el = S_ + d * x_ + p_ * y_; w_ = S_ + d * m_; qa = Vector((0, 0, 1)).rotation_difference((el - S_).normalized()); qb = qa.inverted() @ Vector((0, 0, 1)).rotation_difference((w_ - el).normalized())
        for o_, q_ in ((up, qa), (lo, qb)):
            if o_.name in prev and prev[o_.name].dot(q_) < 0: q_.negate()
            prev[o_.name] = q_.copy(); o_.rotation_quaternion = q_; o_.keyframe_insert("rotation_quaternion", frame=f)
        up.location = S_; up.keyframe_insert("location", frame=f); return w_, el
    for f in range(1140, 1621, 2):
        t = f / 60; up_ = ez(21.45, 22.05, t) * (1 - ez(24.6, 25.8, t)); st = ez(21.22, 21.55, t) * (1 - ez(22.0, 22.6, t)); sway = .02 * math.sin(t * 1.7); E.rotation_euler = (-.10 + .05 * st - .03 * up_, .10 + .07 * up_ + sway * .5, -.45 - .22 * up_ + .10 * st + sway); E.keyframe_insert("rotation_euler", frame=f); R_ = Euler(E.rotation_euler).to_matrix()
        hs.rotation_euler = (.42 * st + .10 * up_, -.10 * up_, .30 * st - .30 * up_); hs.keyframe_insert("rotation_euler", frame=f); SR = O + R_ @ Vector((.128 * h, 0, .765 * h)); SL = O + R_ @ Vector((-.128 * h, 0, .765 * h))
        ph = 2 * math.pi * 1.25 * (t - 21.95); an = .72 + .52 * math.sin(ph) * ez(21.8, 22.2, t); lift = SR + Vector((math.sin(an), -.10, math.cos(an))) * .0272; rail = Vector((.0415, -.003, .0068)); mid = Vector((.0500, -.006, .0150)); hand_ = (rail * (1 - up_) + lift * up_) + (mid - (rail + lift) * .5) * 4 * up_ * (1 - up_) * .55; solve(uR, lR, SR, hand_, Vector((.55, -.35, -.75)), f)
        solve(uL, lL, SL, Vector((.0128, .0300, .0232)), Vector((-.6, .0, -.8)), f); lag = math.cos(ph - .5) * ez(21.9, 22.3, t) * up_
        for k, e in enumerate(cl): e.rotation_euler = (.12 * math.sin(t * 5 + k), (1 - up_) * (2.2 if k == 0 else .15) + (.75 if k == 0 else .45) * math.cos(ph - .5 - k * .7) * ez(21.9, 22.3, t) * up_ + (.25 * up_ if k else .5 * up_), 0); e.keyframe_insert("rotation_euler", frame=f)
    return E
def flame(c, mt, par, z0, big=.064, rest=.024, wid=.0112):
    out_ = []
    # blue cone low in the nozzle, yellow body with an orange tip. Mixed over the background, not added, so that it keeps its colour before the bright silk
    for nm, w, hgt, col, st, body in (("flame", 1.0, 1.0, [(0, (.10, .12, .9)), (.16, (.9, .33, .10)), (.32, (1.0, .28, .006)), (.66, (1.0, .23, .003)), (1, (1.0, .13, .005))], 2.1, [(0, .10), (.14, .35), (.30, .95), (.75, .85), (1, 0.0)]), ("flame core", .62, .40, [(0, (.02, .10, 1.0)), (.6, (.03, .16, 1.0)), (1, (.05, .20, 1.0))], 1.7, [(0, .95), (.45, .85), (1, 0.0)])):
        n = N(nm); M = n.math; ob = n("TexCoord").outputs["Object"]; z = M("DIVIDE", sep(n, ob)[2], hgt); mp = n("Mapping", None, Vector=ob, Scale=(1.6, 1.6, 3.2)); drv(mp.inputs["Location"], "default_value", 2, "-frame*0.13"); no = n("TexNoise", None, Vector=mp, Scale=1.4, Detail=5, Roughness=.6).outputs[0]; fc = M("SUBTRACT", 1.0, n("LayerWeight", None, Blend=.5).outputs[1])
        al = M("MULTIPLY", M("POWER", fc, .55), n.ramp(M("ADD", no, M("MULTIPLY", M("SUBTRACT", .70, z), .42)), [(.32, 0.0), (.50, 1.0)]), True); al = M("MULTIPLY", al, n.ramp(z, body), True); n.out(n("MixShader", None, Fac=al, i1=n("BsdfTransparent"), i2=n("Emission", None, Color=n.ramp(z, col), Strength=M("MULTIPLY", st, M("ADD", .55, M("MULTIPLY", no, .9)))))); t = np.linspace(0, 1, 40); pr = np.stack([(np.sin(np.pi * np.clip(t, 0, 1) ** .62) * .9 + .16 * (1 - t)) * w, t * hgt], 1); o = lathe(nm, pr, c, n.m, 32); on(o, par, (0, 0, z0)); o.visible_shadow = False
        burnkey(o, "scale", .0004, wid, 0, rest * .22); burnkey(o, "scale", .0004, wid, 1, rest * .22); burnkey(o, "scale", .0008, big, 2, rest); out_.append(o)
    return out_
def breathe(o, H, q, z, v):
    """three shapes: filled out by the hot air, and a wave that runs up the silk (sine and cosine part)"""
    V = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", V); V = V.reshape(-1, 3).astype(float); iz = np.maximum.accumulate(z + np.arange(len(z)) * 1e-9); s = np.interp(V[:, 2], iz, v); a = np.arctan2(V[:, 1], V[:, 0]); R_ = np.hypot(V[:, 0], V[:, 1]) + 1e-9; n = V[:, :2] / R_[:, None]; ss = lambda a_, b_, x: (lambda u: u * u * (3 - 2 * u))(np.clip((x - a_) / (b_ - a_), 0, 1)); hold = ss(.015, .10, s)
    full = hold * (.0072 * np.exp(-((s - .26) / .17) ** 2) + .0034 * np.exp(-((s - .62) / .30) ** 2)); wv = .0021 * hold * (1 - ss(.45, .85, s)) * (1 + .45 * np.sin(5 * a + 1)); o.shape_key_add(name="Basis"); D_ = {"full": np.concatenate([n * full[:, None], (.0050 * ss(.1, 1, s))[:, None]], 1)}
    for nm, ph in (("wave a", 0.0), ("wave b", np.pi / 2)): D_[nm] = np.concatenate([n * (wv * np.sin(s * 2 * np.pi * 4.2 + ph + .8 * np.sin(3 * a)))[:, None], 0 * s[:, None]], 1)
    for nm, d in D_.items(): o.shape_key_add(name=nm).data.foreach_set("co", (V + d).astype(np.float32).ravel())
    k = o.data.shape_keys.key_blocks; [setattr(k[nm], "slider_min", -2) for nm in D_]; [setattr(k[nm], "slider_max", 2) for nm in D_]; key(k["full"], "value", [(0, 0), (21.2, 0), (21.75, .80), (22.1, 1.06), (22.55, .90), (23.0, 1.0), (23.6, .86), (24.6, .60), (26.5, .50), (30, .54), (36, .50)])
    amp = "(.22+.78*min(1,max(0,(frame-1274)/16))*min(1,max(.12,(1490-frame)/110)))"; drv(k["wave a"], "value", -1, amp + "*cos(frame*0.17)"); drv(k["wave b"], "value", -1, "-" + amp + "*sin(frame*0.17)")
def hero(c, loc=(-.06, -.12, .055)):
    mt = mats(); H = .345; D_ = empty("hero drift", c, loc); drv(D_, "location", 0, f"{loc[0]}+.010*sin((frame-1300)*0.0075)"); drv(D_, "location", 1, f"{loc[1]}+.008*sin((frame-1300)*0.006+1)"); U = empty("hero lift", c, (0, 0, 0), D_); key(U, "location", [(0, 0), (21.42, 0), (22.4, .017), (23.6, .049), (25.0, .062), (28, .058), (33, .062)], 2); B = empty("hero turn", c, (0, 0, 0), U); drv(B, "rotation_euler", 2, "(frame-1300)*0.0007"); drv(B, "rotation_euler", 0, ".012*sin(frame*0.022)"); drv(B, "rotation_euler", 1, ".016*sin(frame*0.017+.6)")
    env, sock, (q, z, v) = envelope("envelope", c, H, "hero"); on(env, B); burnkey(sock, "default_value", 0.0, 1.25); L = []; ng = 24; an = lambda k: 2 * np.pi * k / ng - np.pi / 2
    for k in range(ng): r = q * .985 + .0006; L.append((np.stack([r * np.cos(an(k)), r * np.sin(an(k)), z], 1)[::3], .00085))
    for k in range(ng):                                        # the net over the upper half
        for si in (-1, 1): s = np.linspace(.60, .965, 46); r = np.interp(s, v, q) * 1.022 + .0010; t = an(k) + si * (s - .60) / .365 * 2 * np.pi * 4 / ng; L.append((np.stack([r * np.cos(t), r * np.sin(t), np.interp(s, v, z)], 1), .00055))
    t = np.linspace(0, 2 * np.pi, 97)
    for s, w in ((.60, .0011), (.965, .0014), (.004, .0013)): r = np.interp(s, v, q) * 1.02 + .0006; L.append((np.stack([r * np.cos(t), r * np.sin(t), 0 * t + np.interp(s, v, z)], 1), w))
    net = on(tubes("net and load tapes", L, c, mt["rope"], 5), B); [breathe(o_, H, q, z, v) for o_ in (env, net)]; crown_z = [(0, 0), (21.2, 0), (21.75, .0040), (22.1, .0053), (22.55, .0045), (23.0, .0050), (23.6, .0043), (24.6, .0030), (26.5, .0025), (30, .0027), (36, .0025)]; on(lathe("crown ring", [(.0, .352), (.012, .3515), (.016, .349), (.017, .3455)], c, mt["leather"], 32), B); key(bpy.data.objects["crown ring"], "location", crown_z, 2)
    W = empty("hero swing", c, (0, 0, .0), B); drv(W, "rotation_euler", 0, ".020*sin(frame*0.041)"); key(W, "rotation_euler", [(0, 0), (21.5, 0), (22.0, -.045), (22.75, .055), (23.5, -.035), (24.3, .022), (25.2, -.010), (26.2, 0)], 1)
    zr = -.040; ring = .021; zb = -.088; sq = lambda a: (abs(np.cos(a)) ** 3.2 + abs(np.sin(a)) ** 3.2) ** (-1 / 3.2); R0 = .041; r0 = q[0]; L = []
    for k in range(ng): a = an(k); s = np.linspace(0, 1, 7); p0 = np.array([r0 * np.cos(a), r0 * np.sin(a), .001]); p1 = np.array([ring * np.cos(a), ring * np.sin(a), zr]); L.append((p0 + (p1 - p0) * s[:, None] + np.array([0, 0, -.0012]) * np.sin(np.pi * s)[:, None], .00050))
    for k in range(8): a = np.pi / 8 + k * np.pi / 4; s = np.linspace(0, 1, 7)[:, None]; p0 = np.array([ring * np.cos(a), ring * np.sin(a), zr]); p1 = np.array([R0 * sq(a) * np.cos(a), R0 * sq(a) * np.sin(a), zb]); L.append((p0 + (p1 - p0) * s, .00085))
    on(tubes("rigging", L, c, mt["rope"], 6), W); on(tubes("load ring", [(np.stack([ring * np.cos(t), ring * np.sin(t), 0 * t + zr], 1), .0017)], c, mt["wood"], 10), W)
    # burner: two bottles' worth of brass: coil, nozzle, cross bars, hose
    a = np.linspace(0, 2 * np.pi * 5, 160); br = [(np.stack([.0068 * np.cos(a), .0068 * np.sin(a), -.040 + .012 * a / a[-1]], 1), .00085), (np.array([[-ring, 0, zr], [0, 0, zr - .002], [ring, 0, zr]]), .0011), (np.array([[0, -ring, zr], [0, 0, zr - .002], [0, ring, zr]]), .0011), (np.array([[0, 0, zr - .008], [0, 0, zr - .002], [0, 0, zr + .004]]), .0042), (np.array([[0, 0, zr - .008], [-.010, .006, zr - .018], [-.022, .010, zr - .030], [-.026, .012, zb]]), .0008)]; on(tubes("burner", br, c, mt["brass"], 12), W); flame(c, mt, W, zr + .003)
    K = empty("basket", c, (0, 0, zb), W); basket(c, mt, K); P = person(c, mt, K); r = np.random.default_rng(3); L = []
    for k, a in enumerate((-2.62, -2.15, -.95, -.45, .35, 2.2, 2.75, 1.2)):
        R1 = R0 * sq(a) + .006; b = blob(f"sand bag {k}", c, mt["burlap"], (.0062, .0062, .0088), (R1 * np.cos(a), R1 * np.sin(a), -.019 - r.uniform(0, .006)), K, (0, 0, a), .05, k); drv(b, "rotation_euler", 1, f".05*sin(frame*0.045+{k})"); L.append((np.array([[(R1 - .006) * np.cos(a), (R1 - .006) * np.sin(a), .002], [R1 * np.cos(a), R1 * np.sin(a), -.004], [R1 * np.cos(a), R1 * np.sin(a), -.014]]), .0005))
    on(tubes("bag ropes", L, c, mt["rope"], 5), K); T = fir("little fir", c, mt, .068); on(T, K, (-.052, -.022, -.046)); T.rotation_euler = (.05, -.16, 0); on(tubes("tree cord", [(np.array([[-.040, -.012, -.012], [-.053, -.030, -.014], [-.058, -.016, -.013], [-.040, -.008, -.012]]), .0006), (np.array([[-.038, -.012, -.032], [-.052, -.032, -.034], [-.058, -.016, -.033], [-.038, -.008, -.032]]), .0006)], c, mt["rope"], 5), K)
    for k, (m_, s, l, ro) in enumerate([("paperred", (.022, .018, .016), (-.020, -.012, .001), .3), ("papergreen", (.018, .018, .020), (-.020, .012, .003), -.2), ("papergold", (.014, .012, .010), (-.017, -.010, .0145), .7), ("paperblue", (.013, .015, .012), (-.004, -.024, -.002), .1), ("paperred", (.012, .012, .012), (-.021, .013, .0195), .5)]): box(f"present {k}", c, mt[m_], s, l, K, (0, 0, ro), mt["ribbon"])
    lx = np.array([1, 0, 0]); L = [(np.array([[x, -.0475, .004], [x, -.0480, -.018], [x, -.0480, -.040]]), .0010) for x in (.010, .019, .0115, .0205)] + [(np.array([[x0, -.0495 + .002 * k, z_], [x0 + .009, -.0495 + .002 * k, z_]]), .0008) for k, x0 in enumerate((.010, .0115)) for z_ in np.linspace(-.036, 0, 7)]; on(tubes("folded ladder", L, c, mt["wood"], 6), K)
    q_ = np.array([[.030, .030, .010], [.0405, .0405, .0145], [.0407, .0407, .0146], [.050, .050, .0185], [.0502, .0502, .0186], [.058, .058, .022]]); on(tubes("telescope", [(q_, np.array([.0017, .0017, .0023, .0023, .0029, .0029])), (np.array([[.041, .041, .002], [.041, .041, .013]]), .0009)], c, mt["brass"], 12), K)
    G = empty("lantern", c, (.047, -.030, -.004), K); drv(G, "rotation_euler", 1, ".14*sin(frame*0.06)"); drv(G, "rotation_euler", 0, ".10*sin(frame*0.047+1)"); on(tubes("lantern metal", [(np.array([[0, 0, .002], [0, 0, -.005]]), .0004), (np.array([[0, 0, -.005], [0, 0, -.0068]]), np.array([.0008, .0034])), (np.array([[0, 0, -.015], [0, 0, -.017]]), .0036)] + [(np.array([[.0029 * np.cos(x), .0029 * np.sin(x), -.0066], [.0029 * np.cos(x), .0029 * np.sin(x), -.0155]]), .0003) for x in np.arange(6) * np.pi / 3], c, mt["brass"], 10), G); blob("lantern flame", c, mt["lamp"], (.0014, .0014, .0030), (0, 0, -.0115), G, lump=0)
    l1 = lamp("KEYLIGHT silk", c, (0, 0, .085), 0, (1.0, .36, .34), .030); on(l1, B, (0, 0, .085)); burnkey(l1.data, "energy", 0, 1.35); l2 = lamp("KEYLIGHT burner", c, (0, 0, 0), 0, (1.0, .46, .26), .010); on(l2, W, (0, 0, zr + .035)); burnkey(l2.data, "energy", 0, .34); l1.data.cycles.use_multiple_importance_sampling = True; return mt, D_
def small(c, mt, name, kind, loc, H, ph, ng=16, glow=.35):
    D_ = empty(name, c, loc); drv(D_, "location", 0, f"{loc[0]}+.014*sin((frame-1300)*0.005+{ph})-.014*sin({ph})"); drv(D_, "location", 2, f"{loc[2]}+(frame-1300)*0.00002+.004*sin(frame*0.011+{ph})"); drv(D_, "rotation_euler", 2, f"frame*{.0011 if ph % 2 else -.0008}+{ph}"); drv(D_, "rotation_euler", 1, f".02*sin(frame*0.02+{ph})")
    env, sock, (q, z, v) = envelope(name + " envelope", c, H, kind, ng, 8, 80, 5 + int(ph), 1024); on(env, D_); sock.default_value = glow; drv(sock, "default_value", -1, f"{glow}*(1+.5*max(0,sin(frame*0.013+{ph})))"); L = []; r0 = q[0]; zb = -.20 * H; k_ = H / .345; an = np.arange(ng) * 2 * np.pi / ng - np.pi / 2
    for a in an: L.append((np.stack([q * .99 * np.cos(a), q * .99 * np.sin(a), z], 1)[::4], .0009 * k_)); L.append((np.array([[r0 * np.cos(a), r0 * np.sin(a), 0], [.034 * k_ * np.cos(a), .034 * k_ * np.sin(a), zb]]), .0008 * k_))
    on(tubes(name + " ropes", L, c, mt["rope"], 4), D_); K = empty(name + " basket", c, (0, 0, zb), D_); K.scale = (k_,) * 3; basket(c, mt, K, detail=False); blob(name + " traveller", c, mt["coat"], (.012, .010, .020), (.008, 0, .010), K); blob(name + " head", c, mt["hat"], (.008, .008, .009), (.008, 0, .034), K); return D_
