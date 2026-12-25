"""snow ground, mountains, far forest, stars. Writes valley.blend: collection VALLEY and world "valley night"."""
import sys; sys.path.insert(0, "/root/work/christmas/common"); from kit import *
rg = np.random.default_rng(11); s = clean(); C = coll("VALLEY"); TEX = "/root/work/christmas/tex/"
def lattice(seed, n=256): return np.random.default_rng(seed).random((n, n))
def vnoise(x, y, seed):
    L = lattice(seed); n = len(L); xi = np.floor(x).astype(int); yi = np.floor(y).astype(int); f = x - xi; g = y - yi; f = f * f * f * (f * (f * 6 - 15) + 10); g = g * g * g * (g * (g * 6 - 15) + 10); a = lambda i, j: L[(xi + i) % n, (yi + j) % n]
    return (a(0, 0) * (1 - f) + a(1, 0) * f) * (1 - g) + (a(0, 1) * (1 - f) + a(1, 1) * f) * g
def fbm(x, y, oct=6, seed=0, ridged=False, gain=.5):
    v = 0; w = 1; tot = 0; pr = 1
    for o in range(oct):
        c, q = np.cos(o * 1.1), np.sin(o * 1.1); u = (x * c - y * q) * 2 ** o; t = (x * q + y * c) * 2 ** o; n = vnoise(u + 37 * o, t + 11 * o, seed + o)
        if ridged: n = (1 - np.abs(2 * n - 1)) ** 2 * pr; pr = np.clip(n * 1.6, 0, 1)
        v = v + n * w; tot += w; w *= gain
    return v / tot
sm = lambda a, b, v: (lambda u: u * u * (3 - 2 * u))(np.clip((v - a) / (b - a), 0, 1))
def far(x, y):
    r = np.hypot(x, y); m = fbm(x / 1500 + 5.3, y / 1500 + 2.1, 9, 40, True, .52); hills = fbm(x / 420, y / 420, 6, 60); side = .45 + .55 * sm(-.2, .9, np.abs(x) / (r + 1)) + .5 * sm(-600, 3200, y)
    return sm(330, 1900, r) * (m * 640 * side * (1 - .80 * np.exp(-(((np.arctan2(y, x) + 2.658 + np.pi) % (2 * np.pi) - np.pi) / .62) ** 2)) + 40) + sm(210, 700, r) * hills * 62 * (1 - .75 * sm(0, 420, -y) * (np.abs(x) < 260))
def drift(x, y): r = np.hypot(x, y) + 5 * (fbm(x / 9, y / 9, 3, 83) - .5); return (1 - sm(11, 23, r)) * (.95 + 1.1 * (fbm(x / 5, y / 5, 4, 84) - .5))   # blown snow round the foot of the tree
def height(x, y): return ground(x, y) * (1 - sm(240, 420, np.hypot(x, y))) + 1.6 * (fbm(x / 26, y / 26, 5, 80) - .5) * sm(14, 40, np.hypot(x, y)) * (1 - .8 * sm(-120, -132, y) * (np.abs(x) < 40)) + .9 * np.exp(-np.hypot(x, y) / 2.4) + far(x, y) + drift(x, y)
def haze(n, col, a=5200.0):
    p = n("NewGeometry").outputs["Position"]; d = n("CameraData").outputs["View Distance"]; z = n("SeparateXYZ", None, Vector=p).outputs[2]
    f = n.math("SUBTRACT", 1.0, n.math("EXPONENT", n.math("DIVIDE", d, -a))); low = n.math("MULTIPLY", n.math("SUBTRACT", 1.0, n.math("EXPONENT", n.math("DIVIDE", d, -900.0))), n.math("EXPONENT", n.math("DIVIDE", z, -70.0)), True)
    f = n.math("MAXIMUM", f, n.math("MULTIPLY", low, .55)); e = n("Emission", None, Color=(.016, .030, .062), Strength=1.0); return n("MixShader", None, Fac=f, i1=col, i2=e)
def m_ground():
    n = N("valley snow"); g = n("NewGeometry"); p = g.outputs["Position"]; nz = n("SeparateXYZ", None, Vector=g.outputs["True Normal"]).outputs[2]
    a = n("TexNoise", None, Vector=p, Scale=.35, Detail=7, Roughness=.52).outputs[0]; b = n("TexNoise", None, Vector=n("Mapping", None, Vector=p, Scale=(1.0, .5, 1)), Scale=1.1, Detail=4).outputs[0]; c = n("TexNoise", None, Vector=p, Scale=60, Detail=4).outputs[0]
    h = n.math("ADD", n.math("ADD", n.math("MULTIPLY", a, .22), n.math("MULTIPLY", b, .05)), n.math("MULTIPLY", c, .012)); big = n("TexNoise", None, Vector=p, Scale=.018, Detail=10, Roughness=.62).outputs[0]
    rock = n.ramp(n.math("ADD", nz, n.math("MULTIPLY", n.math("SUBTRACT", big, .5), .55)), [(.60, 1.0), (.70, 0.0)]); spark = n.ramp(n("TexVoronoi", None, Vector=p, Scale=120).outputs["Color"], [(.95, 0.0), (.97, 1.0)])
    rc = n.ramp(n("TexNoise", None, Vector=p, Scale=.05, Detail=9, Roughness=.7).outputs[0], [(.3, (.020, .022, .026)), (.7, (.090, .092, .100))]); base = n("MixRGB", None, Fac=rock, Color1=(.80, .85, .92), Color2=rc).outputs[0]
    bp = n("Bump", None, Height=h, Strength=.22, Distance=.30).outputs[0]; bp = n("Bump", None, Height=big, Strength=.55, Distance=26.0, Normal=bp).outputs[0]
    sh = n("BsdfPrincipled", None, Base_Color=base, Roughness=n.math("SUBTRACT", .62, n.math("MULTIPLY", spark, .5)), Specular_IOR_Level=.35, Normal=bp)
    # the lit tree warms the slopes that look at it
    to = n("VectorMath", dict(operation="SUBTRACT"), i0=(0, 0, 34.0), i1=p); d = n("VectorMath", dict(operation="LENGTH"), i0=to.outputs[0]).outputs["Value"]; dr = n("VectorMath", dict(operation="NORMALIZE"), i0=to.outputs[0]).outputs[0]; dot = n("VectorMath", dict(operation="DOT_PRODUCT"), i0=dr, i1=bp).outputs["Value"]
    t = n("Value"); t.outputs[0].driver_add("default_value").driver.expression = "frame/60"; on = n("MapRange", dict(interpolation_type="SMOOTHSTEP"), Value=t.outputs[0], i1=T_STAR + .2, i2=T_BOTTOM + .2, i3=0.0, i4=1.0).outputs[0]
    w = n.math("MULTIPLY", n.math("MULTIPLY", n.math("MAXIMUM", dot, 0.0), on), n.math("DIVIDE", 420.0, n.math("ADD", 1600.0, n.math("POWER", d, 1.55)))); glow = n("Emission", None, Color=n("MixRGB", dict(blend_type="MULTIPLY"), Fac=1.0, Color1=base, Color2=(1.0, .66, .36)), Strength=w)
    return n.out(haze(n, n("AddShader", None, i0=sh, i1=glow)))
MG = m_ground()
def sheet(name, xs, ys, cut=None):
    X, Y = np.meshgrid(xs, ys, indexing="ij"); V = np.stack([X, Y, height(X, Y)], -1).reshape(-1, 3); i, j = np.meshgrid(np.arange(len(xs) - 1), np.arange(len(ys) - 1), indexing="ij"); a = i * len(ys) + j; Q = np.stack([a, a + len(ys), a + len(ys) + 1, a + 1], -1).reshape(-1, 4)
    if cut is not None: c = V[Q].mean(1); Q = Q[~((np.abs(c[:, 0]) < cut) & (np.abs(c[:, 1]) < cut))]
    return quads(name, V, Q, C, MG)
sheet("near", np.linspace(-240, 240, 961), np.linspace(-240, 240, 961))
ra = np.geomspace(236, 7000, 620); an_ = np.linspace(0, 2 * np.pi, 2200, endpoint=False); X_, Y_ = np.outer(ra, np.cos(an_)), np.outer(ra, np.sin(an_)); V_ = np.stack([X_, Y_, height(X_, Y_) - .25 * np.exp(-(ra[:, None] - 236) / 2)], -1).reshape(-1, 3); i, j = np.meshgrid(np.arange(619), np.arange(2200), indexing="ij"); a_ = i * 2200 + j; b_ = i * 2200 + (j + 1) % 2200; quads("far", V_, np.stack([a_, a_ + 2200, b_ + 2200, b_], -1).reshape(-1, 4), C, MG)
# ---- far trees: three simple snowy firs, thousands of copies
def fir(i, c):
    m1 = bpy.data.materials.get("far needles"); m2 = bpy.data.materials.get("far fir snow")
    if not m1:
        n = N("far needles"); m1 = n.out(haze(n, n("BsdfPrincipled", None, Base_Color=n.ramp(n("ObjectInfo").outputs["Random"], [(0, (.008, .020, .012)), (1, (.018, .036, .022))]), Roughness=.8))); n = N("far fir snow"); m2 = n.out(haze(n, n("BsdfDiffuse", None, Color=(.62, .68, .76))))
    H = 1.0; V, F, M = [], [], []; z = .06
    while z < .985:
        R_ = .155 * (1 - z) ** .85 + .004; nb = int(7 + 10 * (1 - z)); a0 = rg.uniform(0, 6.28)
        for b in range(nb):
            a = a0 + b / nb * 6.283 + rg.normal(0, .15); L = R_ * rg.uniform(.7, 1.15); w = L * rg.uniform(.22, .34); d = np.array([np.cos(a), np.sin(a), 0]); q = np.array([-np.sin(a), np.cos(a), 0]); dz = -.30 * L
            pts = [np.array([0, 0, z + .012]), d * L * .5 + q * w + [0, 0, z + dz * .5], d * L * .78 + q * w * .7 + [0, 0, z + dz * .95], d * L + [0, 0, z + dz * 1.25], d * L * .78 - q * w * .7 + [0, 0, z + dz * .95], d * L * .5 - q * w + [0, 0, z + dz * .5]]
            n0 = len(V); V += pts; F.append([n0 + x for x in (0, 1, 2, 3, 4, 5)]); M.append(0)
            if rg.random() < .72: n0 = len(V); V += [p * [.93, .93, 1] + [0, 0, .0035] for p in pts]; V[n0 + 1] = V[n0 + 1] - q * w * .35; V[n0 + 5] = V[n0 + 5] + q * w * .35; F.append([n0 + x for x in (0, 1, 2, 3, 4, 5)]); M.append(1)
        z += .017 + .010 * z
    o = mesh(f"far fir {i}", V, F, c, m1, False); o.data.materials.append(m2); o.data.polygons.foreach_set("material_index", M); return o
L = coll("FIR LIB", C); [fir(i, L) for i in range(5)]; L.hide_render = True; L.hide_viewport = True
n = 260000; a = rg.uniform(0, 2 * np.pi, n); r = 235 + (2600 - 235) * rg.random(n) ** .75; x, y = r * np.cos(a), r * np.sin(a); zc = height(x, y); e = 4.0; sl = np.hypot(height(x + e, y) - zc, height(x, y + e) - zc) / e
dens = fbm(x / 160, y / 160, 5, 120); keep = (sl < .85) & (zc < 520 + 160 * fbm(x / 300, y / 300, 3, 130)) & (rg.random(n) < sm(.40, .60, dens) * (.35 + .65 * sm(230, 420, r))) & ~((np.abs(x) < 120 + .25 * np.abs(y)) & (y < -60)); x, y, zc = x[keep], y[keep], zc[keep]; m = len(x); print("far firs", m)
an = rg.uniform(0, 6.28, m); X = np.stack([np.cos(an), np.sin(an), 0 * an], 1); instancer("far forest", np.stack([x, y, zc - .4], 1), frames(np.tile([0, 0, 1.0], (m, 1)) + rg.normal(0, .02, (m, 3)), X), rg.uniform(11, 27, m), rg.integers(0, 5, m), L, C)
# ---- sky
w = bpy.data.worlds.new("valley night"); w.use_nodes = True; w.use_fake_user = True; t = w.node_tree; t.nodes.clear(); n = N.__new__(N); n.t = t; d = n("TexCoord").outputs["Generated"]; z = n("SeparateXYZ", None, Vector=d).outputs[2]
grad = n.ramp(z, [(0.0, (.020, .036, .072)), (.10, (.0125, .024, .055)), (.32, (.0050, .0105, .029)), (.85, (.0022, .0050, .0155))]); st = None
for sc, rad, br in ((90, .060, 1.6), (150, .085, .8), (240, .115, .36), (330, .15, .16)):
    v = n("TexVoronoi", None, Vector=d, Scale=sc); q = n("SeparateColor", None, Color=v.outputs["Color"]); lum = n.math("MULTIPLY", n.math("POWER", q.outputs[0], 5.0), 6.0 * br); k = n.math("MULTIPLY", n("MapRange", dict(interpolation_type="SMOOTHSTEP"), Value=v.outputs["Distance"], i1=rad, i2=rad * .15, i3=0.0, i4=1.0).outputs[0], lum); st = k if st is None else n.math("ADD", st, k)
band = n("VectorMath", dict(operation="DOT_PRODUCT"), i0=d, i1=(.62, -.35, .70)).outputs["Value"]; mw = n.math("MULTIPLY", n.math("EXPONENT", n.math("MULTIPLY", n.math("POWER", n.math("MULTIPLY", band, 4.2), 2.0), -1.0)), n("TexNoise", None, Vector=d, Scale=4.5, Detail=9, Roughness=.62).outputs[0]); mw = n.math("MULTIPLY", n.math("POWER", mw, 2.2), .075)
dim = n("MapRange", dict(interpolation_type="SMOOTHSTEP"), Value=z, i1=0.02, i2=.22, i3=0.0, i4=1.0).outputs[0]; add = n("MixRGB", dict(blend_type="ADD"), Fac=1.0, Color1=grad, Color2=n("MixRGB", dict(blend_type="MULTIPLY"), Fac=1.0, Color1=(.80, .88, 1.0), Color2=n.math("MULTIPLY", n.math("ADD", st, mw), dim)).outputs[0]).outputs[0]
o = t.nodes.new("ShaderNodeOutputWorld"); b = n("Background", None, Color=add, Strength=1.0); t.links.new(b.outputs[0], o.inputs[0])
bpy.ops.wm.save_as_mainfile(filepath="/root/work/christmas/valley/valley_new.blend"); os.replace("valley_new.blend", "valley.blend"); print("saved valley")
