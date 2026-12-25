"""the surface: height map (craters, prints, tracks, the two lines), mesh to the glass, the cut below with the cave"""
from base import *
NM = 1400; LO = -.8; PX = 1.6 / (NM - 1); RG = .7885
LINES = [np.array([[-.665, -.262], [-.548, -.152], [-.430, -.045]]), np.array([[-.572, -.362], [-.455, -.252], [-.338, -.145]])]
GB = .42
CR = [(.03, .33, .095, 1.0), (.36, -.43, .060, .9), (.13, .13, .060, .8), (.27, .40, .075, .9), (.17, -.50, .040, .85), (.12, -.62, .03, 1), (-.02, .06, .030, .8), (-.16, .20, .040, .8), (.52, -.40, .03, .9), (-.43, -.505, .036, .9)]
ROVER = np.array([.405, .185]); HEAD = np.array([-.80, -.60]); LANDER = np.array([-.36, .40])
PEAKS = [(-.05, .600, .120, .095, .140), (-.21, .635, .10, .075, .080), (.11, .620, .085, .080, .075), (.20, .590, .060, .075, .100), (.31, .560, .105, .100, .150), (.43, .500, .070, .080, .085), (.53, .400, .095, .095, .110), (-.31, .640, .13, .060, .075), (-.565, .400, .070, .085, .100), (-.50, .545, .09, .06, .070), (.05, .48, .26, .09, .025)]
SIDES = [(-.70, .10, .085, .22, .065), (.71, .06, .085, .20, .060), (.655, .27, .085, .10, .045)]
def win(x, y, r):
    i0, i1 = max(0, int((x - r - LO) / PX)), min(NM, int((x + r - LO) / PX) + 2); j0, j1 = max(0, int((y - r - LO) / PX)), min(NM, int((y + r - LO) / PX) + 2)
    X, Y = np.meshgrid(LO + PX * np.arange(i0, i1), LO + PX * np.arange(j0, j1), indexing="ij"); return slice(i0, i1), slice(j0, j1), X, Y
def field(path, w):
    """distance to a line and length along it"""
    D = np.full((NM, NM), 9.0, np.float32); A = np.zeros((NM, NM), np.float32); p = curve(path, 500); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    for q, l, d in zip(p, s, np.gradient(p, axis=0)):
        d = d / (np.linalg.norm(d) + 1e-9); a, b, X, Y = win(q[0], q[1], w); r = np.hypot(X - q[0], Y - q[1]); m = r < np.abs(D[a, b]); side = np.sign((X - q[0]) * -d[1] + (Y - q[1]) * d[0])
        D[a, b][m] = (r * side)[m]; A[a, b][m] = (l + (X - q[0]) * d[0] + (Y - q[1]) * d[1])[m]
    return D, A, s[-1]
WAY = np.array([[-.268, .215], [-.300, .150], [-.318, .080], [-.305, .010], [-.278, -.055], [-.268, -.12]])      # from the ladder of the lander to the little tree
def near_path(x, y): p = curve(WAY, 60)[:, :2]; return np.min(np.hypot(np.asarray(x)[..., None] - p[:, 0], np.asarray(y)[..., None] - p[:, 1]), -1)
def height():
    import inspect, hashlib; f = CACHE + "h_" + hashlib.md5((inspect.getsource(height) + str(CR) + str(LINES) + str(PEAKS) + str(SIDES) + str(ROVER) + str(LANDER) + str(HEAD)).encode()).hexdigest()[:10] + ".npy"
    if os.path.exists(f): return np.load(f)
    rng = np.random.default_rng(11); x = LO + PX * np.arange(NM); X, Y = np.meshgrid(x, x, indexing="ij"); P = np.stack([X, Y, 0 * X], -1).reshape(-1, 3); sh = X.shape
    h = -.215 + .25 * (Y + .19) - .10 * X ** 2 + .022 * fbm(P, 3.1, 3, 1).reshape(sh)
    # the sides climb to the glass, so the land goes on to the outline of the globe
    h += .14 * np.maximum(0, -(Y + .27)) ** 1.15
    h += ss(.40, .74, np.abs(X)) * (.10 * np.exp(-((Y - .03) / .30) ** 2) + .05 * ss(.10, .45, Y)) * (1 + .25 * fbm(P, 5, 3, 14).reshape(sh))
    # mountains with crests in front of the glass: ridged, warped relief down to millimetres, rounded like the real ones
    wp = P + .035 * np.stack([fbm(P, 5, 3, 51), fbm(P, 5, 3, 57), 0 * P[:, 0]], 1); rd = np.zeros(len(P), np.float32); am = 1.0; pr = 1.0
    for k, sc in enumerate((6, 12.5, 26, 54, 112, 220)): v = (1 - np.abs(vn(wp, sc, 60 + k))) ** 2; rd += am * v * pr; pr = np.clip(v * 1.15 + .25, 0, 1); am *= .50
    rd = np.tanh((rd - rd.mean()) / rd.std() * .75).reshape(sh); bump = lambda L: sum(a * np.exp(-.9 * (((X - mx) / w) ** 2 + ((Y - my) / d) ** 2)) for mx, my, w, d, a in L); env = bump(PEAKS) * (1 - .85 * ss(.660, .765, np.hypot(X, Y) + .025 * fbm(P, 9, 3, 88).reshape(sh))) + bump(SIDES);      # the crests stand free in front of the glass
    h += env * (1 + .11 * rd) + .0050 * rd * ss(.02, .08, env)
    lp = 1 - ss(.15, .27, np.hypot(X - LANDER[0], Y - LANDER[1])); h = h * (1 - lp) + lp * (-.085 + .10 * (Y - LANDER[1]) + .004 * fbm(P, 14, 3, 19).reshape(sh))
    pad = 1 - ss(1.0, 1.9, np.hypot((X - .03) / .26, (Y + .165) / .140)); h = h * (1 - pad) + pad * (-.215 + .0035 * fbm(P, 14, 3, 9).reshape(sh))
    n = 3200; r = .0036 * (1 - rng.random(n)) ** (-.72); r = np.clip(r, .0036, .040); cx, cy = rng.uniform(-.78, .78, n), rng.uniform(-.78, .78, n)
    for x0, y0, r0, q in CR + [(a, b, c * (1.0 if b < .35 else .6), d) for a, b, c, d in zip(cx, cy, r, rng.uniform(.25, 1, n) ** 1.3)]:
        if r0 > .008 and np.hypot((x0 - .03) / .30, (y0 + .185) / .17) < 1 and (x0, y0, r0, q) not in CR: continue
        if any(np.abs((np.array([x0, y0]) - L[1]) @ np.array([.68, -.73])) < r0 + .02 and abs((np.array([x0, y0]) - L[1]) @ np.array([.73, .68])) < .22 for L in LINES) and r0 > .006: continue
        if r0 > .007 and near_path(x0, y0) < .035 + r0: continue
        a, b, U, V = win(x0, y0, r0 * 2.6); w = np.hypot(U - x0, V - y0) / r0; w = w * (1 + .07 * np.sin(3 * np.arctan2(V - y0, U - x0) + x0 * 50)); e = np.exp(-np.clip(w - 1, 0, 9) * 3.2) * (1 - ss(1.9, 2.6, w))
        h[a, b] += q * r0 * np.where(w < 1, .30 * (np.maximum(w, .0) ** 2.4 - 1) + .10, .10 * e)
    h += .0016 * fbm(P, 45, 3, 21).reshape(sh) + .0007 * vn(P, 210, 3).reshape(sh)
    # wheel tracks of the rover
    for off in (-.057, .057):
        q0 = ROVER - HEAD * .03; t = np.array([q0, ROVER - HEAD * .12, [.560, .205], [.602, .090], [.608, -.06], [.598, -.20], [.625, -.36]]); d = np.gradient(t, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; t = t + np.stack([-d[:, 1], d[:, 0]], 1) * off
        D, A, L = field(t, .03); m = 1 - ss(.009, .0125, np.abs(D)); h += -.0045 * m + .0016 * m * np.sign(np.sin((A + np.abs(D) * .8) * 2 * np.pi / .0095)) + .0022 * np.exp(-((np.abs(D) - .0155) / .004) ** 2)
    # the two lines of the sleigh: smooth, round, eased at both ends
    for l in LINES:
        D, A, L = field(l, .03); e = ss(0, .07, A) * (1 - ss(L - .07, L, A)); h += e * (-.0150 * np.exp(-(np.abs(D) / .0085) ** 4) + .0064 * np.exp(-((np.abs(D) - .0150) / .0048) ** 2))
    # boot prints
    def print_(x0, y0, a, left, k=1.0):
        A_, B, U, V = win(x0, y0, .05 * k); c_, s_ = np.cos(a), np.sin(a); u = ((U - x0) * c_ + (V - y0) * s_) / k; v = (-(U - x0) * s_ + (V - y0) * c_) / k * left
        half = .0118 + .0030 * ss(-.005, .02, u) - .0022 * np.exp(-((u + .004) / .010) ** 2); e = np.maximum(np.abs(v - .002 * ss(0, .03, u)) - half, np.abs(u) - .031) ; e = np.maximum(e, np.hypot(np.maximum(np.abs(u) - .021, 0), v) - .0135)
        m = 1 - ss(-.0018, .0010, e); h[A_, B] += k * (-.0060 * m + .0015 * m * (np.sin(u * 2 * np.pi / .0068) > .1) + .0015 * np.exp(-((e - .0032) / .0026) ** 2))
    def walk(path, step=.088, k=1.15, wid=.021):
        p = curve(path, 400); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); g = np.gradient(p, axis=0)
        for i, l in enumerate(np.arange(0, s[-1], step)):
            q = [np.interp(l, s, p[:, 0]), np.interp(l, s, p[:, 1])]; d = [np.interp(l, s, g[:, 0]), np.interp(l, s, g[:, 1])]; a = np.arctan2(d[1], d[0]); o = 1 if i % 2 else -1
            print_(q[0] - np.sin(a) * o * wid * k, q[1] + np.cos(a) * o * wid * k, a + rng.normal(0, .10) + o * .12, o, k)
    walk(WAY, .060, 1.0); walk([(-.255, .20), (-.20, .115), (-.10, .055), (.02, .015), (.13, -.01), (.225, -.055)], .066, .95); walk([(.36, .10), (.34, .02), (.30, -.06)], .070, .95); walk([(.30, -.14), (.32, -.26), (.18, -.36), (.0, -.36), (-.12, -.345), (-.17, -.41)]); walk([(.02, -.33), (.06, -.44), (.20, -.52), (.34, -.53)])
    h += (.012 + .010 * fbm(P, 12, 3, 33).reshape(sh)) * ss(.742, .790, np.sqrt(X * X + Y * Y + h * h))      # dust banked against the glass
    np.save(f, h.astype(np.float32)); return h.astype(np.float32)
HM = height()
def hz(x, y):
    u = np.clip((np.asarray(x, float) - LO) / PX, 0, NM - 1.001); v = np.clip((np.asarray(y, float) - LO) / PX, 0, NM - 1.001); i, j = u.astype(int), v.astype(int); f, g = u - i, v - j
    return (HM[i, j] * (1 - f) + HM[i + 1, j] * f) * (1 - g) + (HM[i, j + 1] * (1 - f) + HM[i + 1, j + 1] * f) * g
def nrm(x, y, e=.006): return np.stack([-(hz(x + e, y) - hz(x - e, y)) / (2 * e), -(hz(x, y + e) - hz(x, y - e)) / (2 * e), np.ones_like(np.asarray(x, float))], -1)
def rim(th):
    r = np.full(th.shape, .7)
    for _ in range(30): r = .5 * r + .5 * np.sqrt(np.maximum(RG ** 2 - hz(r * np.cos(th), r * np.sin(th)) ** 2, .05))
    return r
CAVE = np.array([-.27, -.52, -.62]); CAVE /= np.linalg.norm(CAVE)
def regolith(gain=1.0):
    n = N("regolith"); ob = n("TexCoord").outputs["Object"]; g = n("NewGeometry")
    def im(a, kind, sc, sp="Non-Color", rot=0.0): return n.image(f"{TEX}{a}_{kind}.jpg", sp, n("Mapping", None, Vector=ob, Scale=(sc, sc, sc), Rotation=(0, 0, rot)))
    a = im("moon_01", "diffuse", 2.2, "sRGB"); b = im("moon_dusted_02", "diffuse", 3.7, "sRGB", 1.1); big = n("TexNoise", None, Vector=ob, Scale=2.6, Detail=5, Roughness=.6).outputs[0]
    bw = n("RGBToBW", None, i0=n("Mix", dict(data_type="RGBA"), Factor=n.ramp(big, [(.35, 0.0), (.65, 1.0)]), A=a.outputs[0], B=b.outputs[0]).outputs["Result"]).outputs[0]
    v = n.math("MULTIPLY", n.math("MULTIPLY", n.math("ADD", n.math("MULTIPLY", bw, GB), .040), gain), n.math("ADD", .72, n.math("MULTIPLY", big, .5))); pt = n.ramp(g.outputs["Pointiness"], [(.44, .72), (.5, 1.0), (.56, 1.35)]); v = n.math("MULTIPLY", v, pt)
    col = n("Mix", dict(data_type="RGBA", blend_type="MULTIPLY"), Factor=1.0, A=n("CombineColor", None, i0=v, i1=v, i2=v), B=(1.0, .992, .980)).outputs["Result"]
    fine = n("TexNoise", None, Vector=ob, Scale=420, Detail=5, Roughness=.75).outputs[0]; d1 = im("moon_01", "displacement", 2.2).outputs[0]; d2 = im("moon_dusted_02", "displacement", 6.5, rot=.4).outputs[0]
    hh = n.math("ADD", n.math("ADD", n.math("MULTIPLY", d1, 1.0), n.math("MULTIPLY", d2, .55)), n.math("MULTIPLY", fine, .16))
    return n.out(n("BsdfPrincipled", None, Base_Color=col, Roughness=.95, Specular_IOR_Level=.12, Normal=n("Bump", None, Height=hh, Strength=.55, Distance=.006).outputs[0]))
def cutmat():
    """layers, buried stones and iron meteorites pressed against the glass"""
    n = N("cut"); ob = n("TexCoord").outputs["Object"]; at = lambda k: n("Attribute", dict(attribute_name=k)).outputs["Fac"]; ly, st, sh, me, eg, cv = at("layer"), at("stone"), at("shade"), at("metal"), at("rim"), at("cave")
    def im(a, kind, sc, sp="Non-Color"): q = n.image(f"{TEX}{a}_{kind}.jpg", sp, n("Mapping", None, Vector=ob, Scale=(sc, sc, sc))); q.projection = "BOX"; q.projection_blend = .3; return q.outputs[0]
    fine = n("TexNoise", None, Vector=ob, Scale=260, Detail=6, Roughness=.72).outputs[0]; mid = n("TexNoise", None, Vector=ob, Scale=34, Detail=7, Roughness=.66).outputs[0]; d = n.math("ADD", n.math("MULTIPLY", ly, 2.0), n.math("MULTIPLY", n.math("SUBTRACT", mid, .5), .060))
    g = lambda v, w=1.0: (v * w, v * .985, v * .96 / w)
    L = [(0, g(.20)), (.062, g(.23)), (.076, g(.11)), (.088, g(.12)), (.100, g(.31)), (.194, g(.29)), (.206, (.27, .165, .095)), (.219, (.24, .140, .080)), (.234, g(.17)), (.334, g(.21)), (.346, g(.40)), (.354, g(.38)), (.368, g(.135)), (.548, g(.15)), (.568, g(.065)), (.592, g(.07)), (.608, g(.22, 1.05)), (.800, g(.20, 1.05)), (.812, g(.085)), (1.0, g(.07))]
    lay = n.ramp(d, L); gr = n.math("ADD", .45, n.math("MULTIPLY", n.math("ADD", n.math("MULTIPLY", fine, .55), n.math("MULTIPLY", mid, .5)), 1.05)); mul = lambda A, v: n("Mix", dict(data_type="RGBA", blend_type="MULTIPLY"), Factor=1.0, A=A, B=n("CombineColor", None, i0=v, i1=v, i2=v)).outputs["Result"]; mix = lambda f, A, B: n("Mix", dict(data_type="RGBA"), Factor=f, A=A, B=B).outputs["Result"]
    peb = n("TexVoronoi", None, Vector=ob, Scale=75); pm = n.math("MULTIPLY", n.ramp(peb.outputs["Distance"], [(.22, 1.0), (.30, 0.0)]), n.math("GREATER_THAN", n("SeparateColor", None, i0=peb.outputs["Color"]).outputs[0], .72)); pc = n("SeparateColor", None, i0=peb.outputs["Color"]).outputs[1]
    dust = mul(lay, gr); dust = mix(pm, dust, mul(lay, n.math("ADD", .35, n.math("MULTIPLY", pc, 1.7)))); rk = n("RGBToBW", None, i0=im("rock_face_03", "diffuse", 2.6, "sRGB")).outputs[0]; rc = n.math("MULTIPLY", n.math("ADD", n.math("MULTIPLY", rk, 1.1), .06), sh); rock = n("CombineColor", None, i0=n.math("MULTIPLY", rc, 1.02), i1=rc, i2=n.math("MULTIPLY", rc, .95)).outputs[0]
    col = mix(st, dust, rock); cw = n.math("ADD", cv, n.math("MULTIPLY", n.math("MULTIPLY", n.math("SUBTRACT", mid, .5), .30), n.ramp(cv, [(.0, 0.0), (.06, 1.0)]))); col = mix(n.ramp(cv, [(.012, 0.0), (.05, 1.0)]), col, n.ramp(cw, [(.0, (.30, .29, .28)), (.07, (.10, .095, .095)), (.11, (.34, .35, .38)), (.16, (.07, .08, .10)), (.21, (.22, .25, .30)), (.27, (.035, .045, .065)), (1.0, (.03, .04, .06))]))
    # etched iron: three crossing sets of bands
    bands = [n.ramp(n("TexWave", dict(bands_direction="X"), Vector=n("Mapping", None, Vector=ob, Rotation=(.3, r_, .2 + r_ * .3)), Scale=s_, Distortion=5.0, Detail=3, Detail_Scale=.35).outputs[1], [(.70, 0.0), (.86, 1.0)]) for r_, s_ in ((0.1, 61), (1.15, 83), (2.2, 47))]
    dom = n("SeparateColor", None, i0=n("TexVoronoi", None, Vector=ob, Scale=36).outputs["Color"]).outputs[0]; pick = lambda lo, hi: n.math("MULTIPLY", n.math("GREATER_THAN", dom, lo), n.math("LESS_THAN", dom, hi)); w = n.math("ADD", n.math("ADD", n.math("MULTIPLY", bands[0], pick(-1.0, .36)), n.math("MULTIPLY", bands[1], pick(.36, .66))), n.math("MULTIPLY", bands[2], pick(.66, 2.0))); iron = mix(n.math("MULTIPLY", w, n.ramp(mid, [(.38, .15), (.62, 1.0)])), (.40, .375, .345), (.70, .67, .62)); crust = mix(eg, iron, (.030, .024, .020)); col = mix(me, col, crust)
    hh = n.math("ADD", n.math("ADD", n.math("MULTIPLY", fine, .30), n.math("MULTIPLY", mid, .5)), n.math("MULTIPLY", n.math("MULTIPLY", im("rock_face_03", "displacement", 2.6), st), 1.0)); hh = n.math("ADD", hh, n.math("MULTIPLY", pm, .45)); bump = n("Bump", None, Height=hh, Strength=.55, Distance=.007).outputs[0]
    flat = n.math("MULTIPLY", me, n.math("SUBTRACT", 1.0, eg)); gl = n("Value"); gl.name = "glow at the glass"; key(gl.outputs[0], "default_value", [(25.30, .055), (25.70, .085)])
    return n.out(n("BsdfPrincipled", None, Base_Color=col, Metallic=n.math("MULTIPLY", flat, .9), Roughness=n.math("SUBTRACT", .92, n.math("MULTIPLY", flat, .56)), Specular_IOR_Level=.25, Normal=bump, Emission_Color=col, Emission_Strength=n.math("MULTIPLY", gl.outputs[0], n.math("SUBTRACT", 1.0, n.math("MULTIPLY", cv, .8)))))
def crystal():
    n = N("crystal"); ob = n("TexCoord").outputs["Object"]; g = n("NewGeometry"); rnd = n("Attribute", dict(attribute_name="rnd")).outputs["Fac"]
    ns = n("TexNoise", None, Vector=ob, Scale=60, Detail=5).outputs[0]; e = n("Attribute", dict(attribute_name="tip")).outputs["Fac"]; val = n("Value"); val.name = "cave glow"
    col = n.ramp(rnd, [(0.0, (.45, .68, 1.0)), (.6, (.86, .94, 1.0)), (1.0, (.88, .82, 1.0))])
    p = n("BsdfPrincipled", None, Base_Color=col, Roughness=n.math("MULTIPLY", ns, .22), IOR=1.5, Transmission_Weight=.86, Coat_Weight=.5, Emission_Color=(.35, .62, 1.0), Emission_Strength=n.math("MULTIPLY", n.math("ADD", n.math("MULTIPLY", e, .9), .1), val.outputs[0]))
    m = n.out(p); s = n.t.nodes["cave glow"].outputs[0]; key(s, "default_value", [(25.30, 0.0), (25.7, .004), (26.8, .008)]); return m
def ground(c):
    t0 = time.time(); reg = regolith(); K = 1022; u = np.linspace(-1, 1, K); A, B = np.meshgrid(u, u, indexing="ij")      # square to disc, cells stay even
    r = np.where(np.abs(A) > np.abs(B), np.abs(A), np.abs(B)); th = np.where(np.abs(A) > np.abs(B), (np.pi / 4) * B / np.where(A == 0, 1, A) + np.where(A < 0, np.pi, 0), np.pi / 2 - (np.pi / 4) * A / np.where(B == 0, 1, B) + np.where(B < 0, np.pi, 0)); th[r == 0] = 0
    tt = np.linspace(0, 2 * np.pi, 2880, endpoint=False); rm = rim(tt); w = np.interp(np.mod(th, 2 * np.pi), np.append(tt, 2 * np.pi), np.append(rm, rm[0])); x, y = r * w * np.cos(th), r * w * np.sin(th)
    V = np.stack([x, y, hz(x, y)], -1).reshape(-1, 3); i, j = np.meshgrid(np.arange(K - 1), np.arange(K - 1), indexing="ij"); a = (i * K + j).ravel(); quads("ground", V, np.stack([a, a + K, a + K + 1, a + 1], 1), c, reg)
    # the cut against the glass
    nt, nd = 1700, 480; th = np.linspace(0, 2 * np.pi, nt, endpoint=False); rm = rim(th); z0 = hz(rm * np.cos(th), rm * np.sin(th)); ph0 = np.arccos(np.clip(z0 / RG, -1, 1)); s = np.linspace(0, 1, nd) ** 1.12; ph = ph0[None] + (np.pi - .003 - ph0[None]) * s[:, None]
    D = np.stack([np.sin(ph) * np.cos(th), np.sin(ph) * np.sin(th), np.cos(ph)], -1); d = D.reshape(-1, 3); P = d * RG; depth = (z0[None] - D[..., 2] * RG).ravel(); rng = np.random.default_rng(17); n = len(P)
    q = np.arccos(np.clip(d @ CAVE, -1, 1)) / .20 * (1 + .20 * fbm(d, 5, 3, 12)); ca = (1 - ss(.62, 1.0, q)) * ss(.035, .085, depth)
    # buried stones, big ones first, none over another; the meteorites are placed by hand where we look
    iron = [(.30, -.52, .060), (-.50, -.40, .042), (.02, -.66, .050), (.52, -.40, .034), (.13, -.41, .026), (-.10, -.36, .020)]; C_ = [(np.array([x, -np.sqrt(RG ** 2 - x * x - z * z), z]) / RG, a / RG, 1.0) for x, z, a in iron]; tries = np.sort(.0075 * (1 - rng.random(5200)) ** -.62)[::-1]; tries = np.minimum(tries, .066)
    for a in tries:
        v = rng.normal(size=3); v /= np.linalg.norm(v); t = np.arctan2(v[1], v[0]) % (2 * np.pi); dp = np.interp(t, th, z0) - v[2] * RG; a = a / RG
        if v[2] > .05 or dp < a * RG * 1.15 + .006 or np.arccos(np.clip(v @ CAVE, -1, 1)) < .235 + a: continue
        if len(C_) and np.any(np.arccos(np.clip(np.array([k[0] for k in C_]) @ v, -1, 1)) < (np.array([k[1] for k in C_]) + a) * 1.12): continue
        C_.append((v, a, 0.0))
        if len(C_) > 620: break
    st, sh, me, eg, sag, ins = np.zeros(n, np.float32), np.ones(n, np.float32), np.zeros(n, np.float32), np.zeros(n, np.float32), np.zeros(n, np.float32), .0022 + .0014 * fbm(P, 60, 3, 6) + .0016 * fbm(P, 16, 3, 7)
    for v, a, m in C_:
        c0 = d @ v; near = np.flatnonzero(c0 > np.cos(min(a * 3.2, 1.2))); an = np.arccos(np.clip(c0[near], -1, 1)); X = np.cross([0, 0, 1.0], v); X /= np.linalg.norm(X); Yv = np.cross(v, X); f = np.arctan2(d[near] @ Yv, d[near] @ X); p = rng.uniform(0, 6.28, 4); el = rng.uniform(.0, .28)
        rr = a * (1 + el * np.cos(2 * f + p[0]) * .8 + .10 * np.sin(3 * f + p[1]) + .07 * np.sin(5 * f + p[2]) + .04 * np.sin(9 * f + p[3])); t = an / rr; i_ = 1 - ss(.90, 1.0, t); st[near] = np.maximum(st[near], i_); w = t < 1.08; k = near[w]; sh[k] = .9 if m else rng.choice([.45, .7, 1.0, 1.35, 1.9], p=[.2, .25, .25, .2, .1]) * rng.uniform(.85, 1.15); me[k] = np.maximum(me[k], m * (i_[w] > .5)); eg[k] = np.maximum(eg[k], m * ss(.80, .88, t[w]))
        sag[near] += (.050 if m else .012) * (a * RG / .05) * np.exp(-(an / (1.5 * a)) ** 2) * (.5 + .5 * np.tanh((d[near, 2] - v[2]) / a)); ins[near] = np.where(t < 1, .0010 + .0045 * ss(.80, 1.0, t), np.where(t < 1.18, .0055 - .0035 * ss(1.0, 1.18, t), ins[near]))
    layer = np.clip(depth + .020 * fbm(P, 3.5, 3, 2) + .006 * fbm(P, 15, 3, 9) - sag, 0, .5); ins = ins * ss(0, .010, depth); ins = np.maximum(ins, 0) * (1 - ca) + ca * (.125 + .025 * fbm(P, 9, 3, 41))
    C = (P - d * ins[:, None]); C[:, 2] = np.minimum(C[:, 2], hz(C[:, 0], C[:, 1]) - np.minimum(.03, .5 * depth) * ss(.004, .02, ins) - .085 * ss(.015, .06, ins) * ss(.02, .10, depth)); top = np.arange(nt); C[top] = P[top]
    i, j = np.meshgrid(np.arange(nd - 1), np.arange(nt), indexing="ij"); a = (i * nt + j).ravel(); b = (i * nt + (j + 1) % nt).ravel(); o = quads("cut", C, np.stack([a, a + nt, b + nt, b], 1), c, cutmat())
    for k, v in (("layer", layer), ("stone", st), ("shade", sh), ("metal", me), ("rim", eg), ("cave", ca)): attr(o, k, v)
    # crystals grow out of the cave wall
    rng = np.random.default_rng(3); idx = np.flatnonzero((ca > .17) & (np.abs(ins) > .03) & (C[:, 2] < hz(C[:, 0], C[:, 1]) - .045)); idx = rng.choice(idx, 620, replace=False); ctr = CAVE * (RG - .055); VV, FF, tip, rn, k = [], [], [], [], 0
    pr = np.array([[1, 0], [1, .74], [.93, .80], [0.02, 1.0]])
    for m, id_ in enumerate(idx):
        p = C[id_]; z = ctr - p + rng.normal(0, .045, 3) + CAVE * .03; lq = CAVE * (RG - .030) - p; ln = np.linalg.norm(lq)
        if ln < .055 or (lq @ z) / (ln * np.linalg.norm(z)) > .94: continue        # leave air round the lamp
        dist = np.linalg.norm(z); z /= dist; L = min(rng.lognormal(-3.45, .48), dist * 1.15, .10); 
        while (np.linalg.norm(p + z * L) > RG - .006 or (p + z * L)[2] > float(hz(*(p + z * L)[:2])) - .030) and L > .004: L *= .85
        R0 = L * rng.uniform(.10, .19); X = np.cross(z, rng.normal(size=3)); X /= np.linalg.norm(X); Yv = np.cross(z, X); an = np.arange(6) * np.pi / 3 + rng.normal(0, .07, 6); p = p - z * .012
        for (w, h_) in pr: VV.append(p + z * (h_ * (L + .012)) + (np.outer(np.cos(an), X) + np.outer(np.sin(an), Yv)) * R0 * w * (1 + .08 * rng.normal(size=6))[:, None]); tip.append(np.full(6, h_)); rn.append(np.full(6, rng.random()))
        for l in range(3): FF += [(k + l * 6 + e, k + l * 6 + (e + 1) % 6, k + l * 6 + 6 + (e + 1) % 6, k + l * 6 + 6 + e) for e in range(6)]
        k += 24
    o = quads("crystals", np.concatenate(VV), FF, c, crystal(), smooth=False); attr(o, "tip", np.concatenate(tip)); attr(o, "rnd", np.concatenate(rn)); lp = lamp("KEYLIGHT cave", c, CAVE * (RG - .030), .0, (.50, .74, 1.0), .045); lp.data.specular_factor = .3; key(lp.data, "energy", [(25.30, 0.0), (25.75, .11), (27.0, .15)]); print("ground", round(time.time() - t0, 1), flush=True); return reg
def rocks(c, reg):
    src = bpy.data.collections.new("moon rocks"); rng = np.random.default_rng(8)
    n = N("boulder"); ob = n("TexCoord").outputs["Object"]; q = n.image(TEX + "rock_face_03_diffuse.jpg", "sRGB", n("Mapping", None, Vector=ob, Scale=(.55, .55, .55))); q.projection = "BOX"; q.projection_blend = .3; bw = n("RGBToBW", None, i0=q.outputs[0]).outputs[0]; up = n("SeparateXYZ", None, Vector=n("NewGeometry").outputs["Normal"]).outputs[2]
    v = n("Mix", None, Factor=n.ramp(n.math("ADD", up, n.math("MULTIPLY", n("TexNoise", None, Vector=ob, Scale=6, Detail=6).outputs[0], .6)), [(.95, 0.0), (1.25, 1.0)]), A=n.math("MULTIPLY", bw, .85), B=.30).outputs[0]
    dd = n.image(TEX + "rock_face_03_displacement.jpg", "Non-Color", n("Mapping", None, Vector=ob, Scale=(.55, .55, .55))); dd.projection = "BOX"; dd.projection_blend = .3
    bm = n.out(n("BsdfPrincipled", None, Base_Color=n("CombineColor", None, i0=v, i1=n.math("MULTIPLY", v, .965), i2=n.math("MULTIPLY", v, .915)), Roughness=.9, Specular_IOR_Level=.2, Normal=n("Bump", None, Height=n.math("ADD", dd.outputs[0], n.math("MULTIPLY", n("TexNoise", None, Vector=ob, Scale=22, Detail=8, Roughness=.7).outputs[0], .35)), Strength=.8, Distance=.06).outputs[0]))
    for k in range(6):
        o = ball(f"rock {k}", 1, src, bm, 96, 56); V = verts(o); sc = rng.uniform(.62, 1.1, 3); d = np.ones(len(V))
        for _ in range(16): nn = rng.normal(size=3); nn /= np.linalg.norm(nn); d = np.minimum(d, rng.uniform(.62, .95) / np.maximum(V @ nn, .08))
        d = d * .93 + .07 * np.convolve(d, np.ones(5) / 5, "same"); V = V * (d * (1 + .14 * fbm(V, 2.2, 5, k) + .02 * fbm(V, 12, 3, k + 9)))[:, None] * sc; o.data.vertices.foreach_set("co", V.astype(np.float32).ravel()); o.data.update()
    big = [(-.665, .035, .036), (.49, -.37, .044), (.555, -.36, .018), (.20, .33, .034), (-.08, .24, .024), (.02, -.55, .020), (.30, -.56, .030), (-.57, -.44, .034), (.20, .47, .024), (-.20, -.47, .013), (-.03, .13, .015), (-.71, -.10, .024), (.09, .51, .028), (.42, .42, .030), (-.64, .24, .030), (-.12, .47, .022), (.31, .47, .018)]
    big += [(x_, y_, s_) for x_, y_, s_ in zip(rng.uniform(-.68, .70, 70), rng.uniform(.40, .64, 70), .005 + .013 * rng.random(70) ** 2.2) if np.hypot(x_ + .36, y_ - .40) > .21]
    n2 = 6000; x = rng.uniform(-.75, .75, n2); y = rng.uniform(-.75, .72, n2); sz = np.clip(.0009 * (1 - rng.random(n2)) ** -.60, .0009, .0095); cl = vn(np.stack([x, y, 0 * x], 1), 7, 3) > -.25; x, y, sz = x[cl], y[cl], sz[cl]
    x = np.concatenate([[b[0] for b in big], x]); y = np.concatenate([[b[1] for b in big], y]); sz = np.concatenate([[b[2] for b in big], sz]); z = hz(x, y); ok = (x * x + y * y + z * z < (.785 - sz) ** 2)
    ok &= ~((np.hypot((x - .03) / .24, (y + .185) / .13) < 1) & (sz > .0035))
    for l in LINES: a, b = l[0], l[2]; t = np.clip(((x - a[0]) * (b - a)[0] + (y - a[1]) * (b - a)[1]) / ((b - a) @ (b - a)), 0, 1); ok &= np.hypot(x - a[0] - t * (b - a)[0], y - a[1] - t * (b - a)[1]) > .020 + sz
    ok &= ~((near_path(x, y) < .036 + sz) & (sz > .002))
    x, y, z, sz = x[ok], y[ok], z[ok], sz[ok]; m = len(x); instancer("rocks", np.stack([x, y, z + sz * .18], 1), frames(nrm(x, y) + rng.normal(0, .3, (m, 3)), rng.normal(size=(m, 3))), sz, rng.integers(0, 6, m), src, c)
    return src
