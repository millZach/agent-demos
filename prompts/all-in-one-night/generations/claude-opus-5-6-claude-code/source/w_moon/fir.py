"""the little real fir under its glass dome, with foot ring, screws, hose, air bottle, switch box, drops, lamps, balls and a paper star"""
from base import *
from suit import metal
import ground
B = DOME; RD = .112; ZF = .046; TH = .235                  # dome centre on the ground, glass radius, soil height, tree height
ON = 25.30
def outline(h): return .090 * (1 - h) ** .85 + .004
def needles(P, D, rng, ln=.0078, r=.00042, per=4):
    n = len(P); P = np.repeat(P, per, 0); D = np.repeat(D, per, 0); X = np.cross(D, rng.normal(size=D.shape)); X /= np.linalg.norm(X, axis=1)[:, None]; A = X * .80 + D * .62 + np.array([0, 0, .16]); A /= np.linalg.norm(A, axis=1)[:, None]; l = ln * rng.uniform(.65, 1.1, len(P))[:, None]
    U = np.cross(A, D); U /= np.linalg.norm(U, axis=1)[:, None] + 1e-9; W = np.cross(A, U); k = [np.cos(t) * U + np.sin(t) * W * .55 for t in (0, 2.09, 4.19)]; m = P + A * l * .5
    V = np.stack([P + k[0] * r * .7, P + k[1] * r * .7, P + k[2] * r * .7, m + k[0] * r, m + k[1] * r, m + k[2] * r, P + A * l], 1).reshape(-1, 3); q = np.arange(len(P))[:, None] * 7
    F = np.concatenate([q + np.array(f)[None] for f in ((0, 1, 4), (0, 4, 3), (1, 2, 5), (1, 5, 4), (2, 0, 3), (2, 3, 5), (3, 4, 6), (4, 5, 6), (5, 3, 6))]); return V, F, np.repeat(rng.random(len(P)), 7)
def needle_mat():
    n = N("fir needles"); r_ = n("Attribute", dict(attribute_name="rnd")).outputs["Fac"]; col = n.ramp(r_, [(0, (.018, .060, .020)), (.6, (.035, .105, .032)), (1, (.075, .15, .045))]); return n.out(n("MixShader", None, Fac=.22, i1=n("BsdfPrincipled", None, Base_Color=col, Roughness=.42), i2=n("BsdfTranslucent", None, Color=(.10, .22, .05))))
def thin_glass():
    n = N("dome glass"); ob = n("TexCoord").outputs["Object"]; sm = n("TexNoise", None, Vector=ob, Scale=16, Detail=7, Roughness=.65).outputs[0]; z = n("SeparateXYZ", None, Vector=ob).outputs[2]
    fr = n("Fresnel", None, IOR=1.45).outputs[0]; g = n("BsdfGlossy", None, Color=(1, 1, 1), Roughness=.02); t = n("BsdfTransparent", None, Color=(.975, .985, .98)); a = n("MixShader", None, Fac=n.math("MULTIPLY", fr, .62), i1=t, i2=g)
    fog = n.math("MULTIPLY", n.ramp(n.math("ADD", n.math("MULTIPLY", z, -7.0), n.math("MULTIPLY", sm, .9)), [(-.10, 0.0), (.18, 1.0)]), .20); fog = n.math("ADD", fog, n.math("MULTIPLY", n.ramp(sm, [(.60, 0.0), (.75, 1.0)]), .05))
    return n.out(n("MixShader", None, Fac=fog, i1=a, i2=n("AddShader", None, i0=n("BsdfDiffuse", None, Color=(.35, .37, .40)), i1=n("BsdfTranslucent", None, Color=(.35, .37, .40)))))
def drop_mat():
    n = N("water drop"); return n.out(n("MixShader", None, Fac=n.math("ADD", n("Fresnel", None, IOR=1.6).outputs[0], .10), i1=n("BsdfTransparent", None, Color=(.90, .94, .97)), i2=n("BsdfGlossy", None, Roughness=.02)))
def fir(c):
    rng = np.random.default_rng(21); al = metal("dome steel", (.52, .53, .55), .34); br = metal("dome brass", (.70, .48, .20), .34); rub = pbr("dome rubber", (.04, .04, .045), .55); base = B + [0, 0, ZF]
    drum = [(0, .0), (.128, 0), (.131, .004), (.131, .010), (.124, .013), (.121, .016), (.121, .034), (.124, .037), (.133, .039), (.135, .042), (.135, .047), (.133, .050), (.117, .0505), (.1165, .054), (.108, .054), (.108, .046), (0, .046)]
    ps = [lathe("drum", drum, c, al, B - [0, 0, .004], n=128)]
    for i in range(24):
        a = i * 2 * np.pi / 24; p = B + [np.cos(a) * .1255, np.sin(a) * .1255, .0455]; ps.append(lathe("screw", [(0, .0036), (.0026, .0036), (.0036, .0028), (.0037, 0)][::-1], c, br, p, rz(a), 6 if i % 2 else 12))
    for i in range(10): a = i * 2 * np.pi / 10 + .2; ps.append(box("rib", (.004, .010, .019), c, al, B + [np.cos(a) * .124, np.sin(a) * .124, .021], rz(a)))
    for i, a in enumerate((-2.2, -1.2)): ps.append(box("plate", (.0014, .026, .012), c, br, B + [np.cos(a) * .1218, np.sin(a) * .1218, .021], rz(a), .3))
    t = np.linspace(0, np.pi / 2, 26); prof = [(RD, .046), (RD, .12), (RD, .19)] + [(RD * np.cos(x), .19 + .125 * np.sin(x)) for x in t[1:]]; g = lathe("tree dome", prof, c, thin_glass(), B, n=128); ps.append(lathe("dome cap", [(0, .017), (.006, .016), (.0085, .011), (.007, .006), (.013, .004), (.017, 0)][::-1], c, br, B + [0, 0, .3135], n=40))
    # soil with moss
    k = 90; u = np.linspace(-1, 1, k); X, Y = np.meshgrid(u, u, indexing="ij"); r = np.maximum(np.abs(X), np.abs(Y)); q = np.hypot(X, Y) + 1e-9; X, Y = X * r / q * .1078, Y * r / q * .1078; P = np.stack([X, Y, 0 * X], -1).reshape(-1, 3); Z = .004 * fbm(P, 40, 4, 1) + .010 * np.exp(-(np.hypot(P[:, 0], P[:, 1]) / .03) ** 2) + .001 * vn(P, 420); i, j = np.meshgrid(np.arange(k - 1), np.arange(k - 1), indexing="ij"); a = (i * k + j).ravel()
    n = N("soil"); ob = n("TexCoord").outputs["Object"]; f = n("TexNoise", None, Vector=ob, Scale=50, Detail=6).outputs[0]; e = n("TexNoise", None, Vector=ob, Scale=600, Detail=3).outputs[0]; sm = n.out(n("BsdfPrincipled", None, Base_Color=n.ramp(f, [(.42, (.035, .020, .012)), (.55, (.05, .085, .018)), (.7, (.09, .14, .03))]), Roughness=.95, Normal=n("Bump", None, Height=e, Strength=.9, Distance=.002).outputs[0]))
    so = quads("soil", P + np.stack([0 * Z, 0 * Z, Z], 1), np.stack([a, a + k, a + k + 1, a + 1], 1), c, sm); so.location = base
    # tree
    n = N("fir bark"); f = n("TexNoise", None, Vector=n("Mapping", None, Vector=n("TexCoord").outputs["Object"], Scale=(1, 1, .3)), Scale=420, Detail=5).outputs[0]; bark = n.out(n("BsdfPrincipled", None, Base_Color=n.ramp(f, [(.35, (.045, .026, .015)), (.65, (.16, .10, .06))]), Roughness=.9, Normal=n("Bump", None, Height=f, Strength=.8, Distance=.0008).outputs[0]))
    zz = np.linspace(0, 1, 40); tr = np.stack([.0025 * np.sin(zz * 5), .002 * np.sin(zz * 4 + 1), zz * TH], 1); wood = [tube("trunk", tr + base, .0058 * (1 - zz) ** .8 + .0009, c, bark, 10)]; SP, SD, tips = [], [], []
    def along(p, st=.0011): d = np.gradient(p, axis=0); L = np.linalg.norm(np.diff(p, axis=0), axis=1); s = np.concatenate([[0], np.cumsum(L)]); q = np.arange(0, s[-1], st); SP.append(np.stack([np.interp(q, s, p[:, i]) for i in range(3)], 1)); e = np.stack([np.interp(q, s, d[:, i]) for i in range(3)], 1); SD.append(e / np.linalg.norm(e, axis=1)[:, None])
    lev = np.concatenate([np.linspace(.085, .90, 15), np.linspace(.13, .8, 9)])
    for li, h in enumerate(lev):
        m = int(np.interp(h, [0, 1], [8, 4])) - (3 if li >= 15 else 0); a0 = rng.uniform(0, 6.28)
        for b in range(m):
            a = a0 + b * 2 * np.pi / m + rng.normal(0, .16); L = outline(h) * rng.uniform(.86, 1.08) * (.75 if li >= 15 else 1); o = np.array([np.cos(a), np.sin(a), 0]); s = np.array([-np.sin(a), np.cos(a), 0]); u = np.linspace(0, 1, 14)[:, None]; p0 = tr[int(h * 39)]; wob = rng.normal(0, .06)
            p = p0 + o * L * u + s * L * wob * u ** 2 + np.array([0, 0, 1.0]) * L * (np.interp(h, [0, 1], [-.10, .55]) * u + .20 * u ** 2.4 - .10 * np.sin(u * 3.1)); wood.append(tube("br", p + base, .0011 * (1 - .7 * u[:, 0]) * (.6 + L * 6), c, bark, 5)); along(p); tips.append(p[-1])
            for w in np.arange(.22, .95, max(.11, .0085 / L)):
                for sd in (-1, 1):
                    l = L * .50 * (1 - w) ** .75 * rng.uniform(.75, 1.15) + .004; i = min(12, int(w * 13)); q0 = p[i] + (p[i + 1] - p[i]) * (w * 13 - i); d = o * .74 + s * sd * .68 + np.array([0, 0, .10 + rng.normal(0, .10)]); v = np.linspace(0, 1, 5)[:, None]; tw = q0 + d * l * v + np.array([0, 0, -.12 * l]) * np.sin(v * 3); wood.append(tube("tw", tw + base, .00045, c, bark, 3)); along(tw, .00125)
    along(tr[33:]); wj = join("fir wood", wood, c); V, F, rr = needles(np.concatenate(SP), np.concatenate(SD), rng)
    nm = needle_mat(); no = quads("fir needles", V + base, F, c, nm, smooth=False); attr(no, "rnd", rr); print("needles", len(V) // 7)
    # lamps on a wire
    t = np.linspace(0, 1, 900); h = .07 + .86 * t ** .9; an = t * 2 * np.pi * 7.2; rr = outline(h) * .97 + .0015; W = np.stack([rr * np.cos(an), rr * np.sin(an), h * TH + .004 + .10 * rr - .003 * np.abs(np.sin(t * 58 * np.pi))], 1); tube("lamp wire", W[::2] + base, .0005, c, pbr("wire", (.02, .05, .025), .5), 5)
    def bulb(name, col, hi, d):
        n = N(name); f = n("LayerWeight", None, Blend=.5).outputs[1]; e = n("Emission", None, Color=n("Mix", dict(data_type="RGBA"), Factor=n.ramp(f, [(.10, 0.0), (.65, 1.0)]), A=tuple(.80 * np.array(col) + .13), B=col).outputs["Result"]); g = n("BsdfPrincipled", None, Base_Color=tuple(.5 * np.array(col)), Roughness=.25, Specular_IOR_Level=.25); m = n.out(n("AddShader", None, i0=g, i1=e)); key(e.inputs["Strength"], "default_value", [(ON + d, 0.0), (ON + d + .09, hi * .22), (ON + d + .30, hi), (ON + d + .6, hi * .92)]); return m
    mb, mw = bulb("bulb blue", (.10, .34, 1.0), 3.0, 0), bulb("bulb warm", (1.0, .27, .035), 3.0, .03); s = np.cumsum(np.concatenate([[0], np.linalg.norm(np.diff(W, axis=0), axis=1)])); K = 64; bl = [[], []]
    for i, l in enumerate(np.linspace(.004, s[-1] - .004, K)): p = np.array([np.interp(l, s, W[:, j]) for j in range(3)]); o = p / 1; q = p * [1.05, 1.05, 1] + [0, 0, .0014]; b = ball("bulb", .0025, c, mw if i % 4 == 2 else mb, 14, 10, q + base); b.scale = (1, 1, 1.45); bl[int(i % 4 == 2)].append(b); 
    for i, b in enumerate(bl): 
        for x in b: x.data.transform(Matrix.Diagonal((1, 1, 1.45, 1))); x.scale = (1, 1, 1)
        join("tree lamps %d" % i, b, c)
    # balls
    cols = [((.55, .02, .02), 1.0, .12), ((.80, .82, .85), 1.0, .06), ((.04, .10, .35), 1.0, .14), ((.75, .45, .12), 1.0, .10)]; ms = [pbr("bauble %d" % i, a, r_, m_, Coat_Weight=.5) for i, (a, m_, r_) in enumerate(cols)]; tip = np.array(tips); sel = rng.permutation(len(tip))[:26]
    for i, k in enumerate(sel):
        r = rng.uniform(.0048, .0072); p = tip[k] * [.93, .93, 1] - [0, 0, r + .005]; 
        if p[2] < r + .006 or np.hypot(p[0], p[1]) + r > RD - .006: continue
        o = ball("bauble", r, c, ms[i % 4], 32, 20, p + base); lathe("bauble cap", [(.0017, 0), (.0017, .0018), (.0004, .002), (.0004, .0045)], c, br, p + base + [0, 0, r * .97], n=10)
    # paper star
    V = [[0, -.0035, 0], [0, .0035, 0]] + [[np.sin(i * np.pi / 5) * (.0195 if i % 2 == 0 else .0082), 0, np.cos(i * np.pi / 5) * (.0195 if i % 2 == 0 else .0082)] for i in range(10)]; F = [(0, 2 + (i + 1) % 10, 2 + i) for i in range(10)] + [(1, 2 + i, 2 + (i + 1) % 10) for i in range(10)]
    n = N("paper"); e = n("Emission", None, Color=(1.0, .80, .52)); key(e.inputs["Strength"], "default_value", [(ON + .05, 0.0), (ON + .4, 1.3)]); f = n("TexNoise", None, Vector=n("TexCoord").outputs["Object"], Scale=600, Detail=4).outputs[0]; pm = n.out(n("AddShader", None, i0=n("MixShader", None, Fac=.4, i1=n("BsdfDiffuse", None, Color=n.ramp(f, [(.3, (.62, .55, .42)), (.7, (.85, .80, .68))])), i2=n("BsdfTranslucent", None, Color=(.8, .7, .5))), i1=e)); st = mesh("paper star", V, F, c, pm, smooth=False); st.location = base + tr[-1] + [0, 0, .012]; st.rotation_euler = (0, .12, .25)
    # water: a dew of small drops low on the glass, one that runs
    dm = drop_mat(); src = bpy.data.collections.new("moon drops"); ball("drop", 1, src, dm, 20, 12); k = 420; a = rng.uniform(0, 6.283, k); zd = .055 + rng.gamma(1.4, .035, k); ok = zd < .19; a, zd = a[ok], zd[ok]; o = np.stack([np.cos(a), np.sin(a), 0 * a], 1); instancer("dew", B + o * (RD - .0006) + np.stack([0 * a, 0 * a, zd], 1), frames(o), .0004 + .0011 * rng.random(len(a)) ** 3, np.zeros(len(a), int), src, c)
    for j, (a, z0, z1, r, t0) in enumerate(((-1.05, .235, .085, .0034, 23.0), (-1.95, .20, .10, .0026, 24.0), (-.35, .17, .075, .0022, 22.6))):
        d = ball("running drop", r, c, dm, 24, 16); d.data.transform(Matrix.Diagonal((.55, 1, 1.35, 1)))
        for x in np.linspace(0, 1, 16): zc = z0 + (z1 - z0) * ss(0, 1, x) + .003 * np.sin(x * 19); rad = RD - .0012 if zc < .19 else (RD - .0012) * np.sqrt(max(0, 1 - ((zc - .19) / .125) ** 2)); d.location = B + [np.cos(a + .02 * np.sin(x * 9)) * rad, np.sin(a + .02 * np.sin(x * 9)) * rad, zc]; d.keyframe_insert("location", frame=(t0 + x * 5.5) * 60)
        d.rotation_euler = (0, 0, a)
    # switch box on its bracket, button, cable
    sw = hero(SWITCH); dr = (B - sw) * [1, 1, 0]; dr /= np.linalg.norm(dr); an = np.arctan2(dr[1], dr[0]); q = [box("switch box", (.034, .040, .020), c, pbr("switch paint", (.55, .36, .05), .45), sw - [0, 0, .010], rz(an), .16, 3)]
    f0 = B - dr * .128; q += [rod("post", [sw[0], sw[1], sw[2] - .018], [f0[0], f0[1], B[2] + .030], .0034, c, al), rod("post", [sw[0], sw[1], sw[2] - .018], [sw[0] - dr[0] * .004, sw[1] - dr[1] * .004, B[2] - .006], .0036, c, al), lathe("collar", [(.0105, 0), (.0105, .003), (.0085, .0038), (.0070, .0038), (.0070, 0)], c, al, sw - [0, 0, .0002], n=32)]
    for dx in (-.013, .013):
        for dy in (-.016, .016): q.append(lathe("sc", [(.0018, 0), (.0018, .0008), (0, .0010)], c, al, sw + rz(an) @ [dx, dy, 0], n=10))
    q.append(tube("switch cable", curve([sw + rz(an) @ [0, .020, -.010], sw + rz(an) @ [-.004, .040, -.045], sw + rz(an) @ [.03, .052, -.092], B + [.075, -.115, .004], B + [.045, -.121, .020]], 60), .0022, c, rub, 8)); join("switch", q, c)
    bt = lathe("button", [(.0066, -.004), (.0066, .0035), (.0050, .0058), (0, .0066)], c, None or bulb("button red", (1.0, .05, .02), 3.0, .0), sw, n=28); key(bt, "location", [(25.22, sw[2]), (25.30, sw[2] - .0020), (25.42, sw[2] - .0016), (25.52, sw[2])], 2)
    # air bottle and hose
    x, y = -.245, -.345; z = float(ground.hz(x, y)) + .017; M = rz(.5) @ ry(np.pi / 2); bot = [lathe("bottle", [(0, -.045), (.012, -.044), (.0175, -.037), (.0185, -.03), (.0185, .025), (.0165, .034), (.009, .041), (.006, .044), (.006, .050), (.010, .051), (.010, .056), (0, .057)], c, pbr("bottle", (.10, .30, .24), .4), (x, y, z), M, 48), lathe("band", [(.0189, -.004), (.0191, 0), (.0189, .004)], c, al, np.array([x, y, z]) + M @ [0, 0, .012], M, 48), lathe("band", [(.0189, -.004), (.0191, 0), (.0189, .004)], c, al, np.array([x, y, z]) + M @ [0, 0, -.022], M, 48)]
    e = np.array([x, y, z]) + M @ [0, 0, .056]; join("air bottle", bot, c); an = -2.05; w = B + [np.cos(an) * .122, np.sin(an) * .122, .022]; tube("air hose", curve([e, e + M @ [0, 0, .018] + [0, 0, -.004], [-.160, -.362, float(ground.hz(-.160, -.362)) + .004], [-.105, -.372, float(ground.hz(-.105, -.372)) + .003], [-.085, -.340, float(ground.hz(-.085, -.340)) + .003], [-.125, -.318, float(ground.hz(-.125, -.318)) + .006], w + [np.cos(an) * .012, np.sin(an) * .012, 0], w], 120), .0028, c, pbr("air hose", (.50, .52, .55), .45), 10)
    # light of the tree
    for i, (o_, w_, col) in enumerate((((.058, -.052, .150), 3.2, COL["moon"]), ((-.060, -.055, .175), 3.1, COL["moon"]), ((.030, .055, .205), 1.1, COL["moon"]), ((.040, -.070, .085), .34, (1.0, .60, .28)), ((.022, -.128, .150), 2.4, COL["moon"]), ((-.062, -.116, .080), .55, (1.0, .50, .18)))):
        l = lamp("KEYLIGHT tree %d" % i, c, B + o_, 0.0, col, .007 if i < 4 else .022); l.visible_camera = l.visible_transmission = False; l.visible_glossy = i < 4; key(l.data, "energy", [(ON, 0.0), (ON + .09, w_ * .22), (ON + .30, w_), (ON + .6, w_ * .94)])
