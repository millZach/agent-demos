# ---------------------------------------------------------------- the flight
def bez(t, K):
    """a smooth line through (time, value ...) points"""
    K = np.asarray(K, float); T = K[:, 0]; V = K[:, 1:]; m = np.gradient(V, T, axis=0); i = int(np.clip(np.searchsorted(T, t) - 1, 0, len(T) - 2)); h = T[i + 1] - T[i]; s = min(max((t - T[i]) / h, 0.), 1.); return (2 * s ** 3 - 3 * s ** 2 + 1) * V[i] + (s ** 3 - 2 * s ** 2 + s) * h * m[i] + (3 * s ** 2 - 2 * s ** 3) * V[i + 1] + (s ** 3 - s ** 2) * h * m[i + 1]
#        time   x     y     z     look: angle (+ = right), up, lens
PATH = [(-1., -30., -62., 66., -18., 8., 24.), (0., -24., -20., 70., -16.5, 7.5, 24.), (2., -10., 88., 80., -9., 6., 24.), (3.4, 0., 166., 89., -4.6, 5., 24.), (5., 6., 246., 99., -1., 4.4, 23.3), (7., 9., 326., 112., 1.7, 4.4, 21.8), (10., 8., 420., 132., 3.6, 5., 20.5), (12., 6., 457., 142., 3.6, 5.3, 20.5), (14., 5., 488., 150.5, 3.2, 5.5, 20.5), (17., 4., 527., 161., 2.6, 5.7, 20.5), (18., 4., 539., 164., 2.4, 5.8, 20.5)]
def old_at(t): x, y, z, az, up, f = bez(t, PATH); return (x, y, z), az, up, (24. if t <= 3.4 else f)      # the first flight: the opening until 5 s, and the frame all worlds were placed in
#        from 5 s on: a little higher and farther left than WAY0 round t = 12, so that the rock stays low in the picture; the end is the same again. time, x, y, z, look angle, up, lens, bank (degrees, + = right side down)
WAY0 = [(5., 6., 246., 99., -1., 4.4, 23.3, 0.), (6., 12.5, 302., 111., .4, 4.3, 23., .4), (7., 25., 378., 130., 2.8, 4.2, 22.8, 1.1), (8., 46., 475., 154., 6.6, 4.1, 22.8, 1.7), (9., 74., 587., 186., 10.8, 4.2, 23., 1.6), (10., 103., 708., 229., 13.2, 4.1, 23., .6), (11., 123., 836., 289., 11., 3., 22.6, -.9), (12., 130., 970., 372., 5.4, 1.2, 22.2, -1.9), (13., 124., 1111., 477., -.4, -.8, 21.8, -1.8), (14., 108., 1262., 590., -4.1, -2.3, 21.5, -1.1), (15., 87., 1422., 697., -6., -3.2, 21.3, -.5), (16., 65., 1588., 794., -6.8, -3.7, 21.2, -.15), (17., 45., 1757., 882., -7.2, -4., 21.1, 0.), (18., 26., 1926., 962., -7.4, -4.2, 21., 0.)]      # the flight the 434 later worlds and the birds were placed for: do not change it, they would all move
WAY = [(5.0, 6.0, 246.0, 99.0, -1.0, 4.4, 23.3, 0.0), (5.5, 8.419, 271.451, 103.741, -0.268, 4.332, 23.103, 0.12), (6.0, 12.614, 301.867, 110.732, 0.388, 4.292, 23.0, 0.4), (6.5, 18.152, 337.058, 119.227, 1.371, 4.238, 22.892, 0.739), (7.0, 24.711, 378.377, 130.849, 2.832, 4.221, 22.8, 1.1), (7.5, 32.015, 427.257, 148.212, 4.833, 4.308, 22.765, 1.45), (8.0, 40.37, 482.982, 173.076, 7.255, 4.502, 22.8, 1.7), (8.5, 51.234, 543.294, 205.281, 9.809, 4.694, 22.896, 1.762), (9.0, 65.901, 605.697, 243.547, 12.084, 4.709, 23.0, 1.6), (9.5, 83.603, 668.333, 286.377, 13.659, 4.472, 23.051, 1.202), (10.0, 100.01, 730.69, 332.494, 14.025, 4.055, 23.0, 0.6), (10.5, 109.406, 792.928, 380.68, 12.819, 3.652, 22.826, -0.145), (11.0, 108.647, 855.32, 430.105, 10.19, 3.46, 22.6, -0.9), (11.5, 98.82, 918.175, 480.544, 6.426, 3.351, 22.395, -1.52), (12.0, 84.147, 981.976, 531.822, 1.945, 2.915, 22.2, -1.9), (12.5, 68.938, 1047.38, 583.32, -2.735, 1.831, 21.996, -1.973), (13.0, 55.735, 1115.485, 632.583, -6.985, 0.189, 21.8, -1.8), (13.5, 45.652, 1187.336, 676.28, -10.082, -1.586, 21.636, -1.474), (14.0, 39.077, 1263.23, 712.022, -11.702, -3.091, 21.5, -1.1), (14.5, 36.19, 1342.68, 739.837, -11.911, -4.098, 21.386, -0.768), (15.0, 37.08, 1424.392, 762.915, -11.08, -4.574, 21.3, -0.5), (15.5, 41.447, 1506.95, 785.408, -9.714, -4.594, 21.244, -0.297), (16.0, 47.673, 1589.641, 810.909, -8.303, -4.312, 21.2, -0.15), (16.5, 52.378, 1672.614, 841.298, -7.227, -3.957, 21.152, -0.051), (17.0, 50.874, 1756.312, 877.147, -6.733, -3.775, 21.1, 0.0), (17.5, 37.975, 1841.229, 920.34, -7.112, -4.007, 21.05, 0.006), (18.0, 26.0, 1926.0, 962.0, -7.4, -4.2, 21.0, 0.0)]
def spline(K, v0):
    """one long curve without a corner in speed: starts with the speed the opening ends with"""
    K = np.asarray(K, float); T, V = K[:, 0], K[:, 1:]; n = len(T); h = np.diff(T); A_ = np.zeros((n, n)); B_ = np.zeros((n, V.shape[1])); A_[0, 0] = A_[-1, -1] = 1.; B_[0] = v0; B_[-1] = (V[-1] - V[-2]) / h[-1]
    for i in range(1, n - 1): A_[i, i - 1], A_[i, i], A_[i, i + 1] = 1 / h[i - 1], 2 / h[i - 1] + 2 / h[i], 1 / h[i]; B_[i] = 3 * ((V[i] - V[i - 1]) / h[i - 1] ** 2 + (V[i + 1] - V[i]) / h[i] ** 2)
    M = np.linalg.solve(A_, B_)
    def f(t): i = int(np.clip(np.searchsorted(T, t) - 1, 0, n - 2)); s = min(max((t - T[i]) / h[i], 0.), 1.); return (2 * s ** 3 - 3 * s ** 2 + 1) * V[i] + (s ** 3 - 2 * s ** 2 + s) * h[i] * M[i] + (3 * s ** 2 - 2 * s ** 3) * V[i + 1] + (s ** 3 - s ** 2) * h[i] * M[i + 1]
    return f
V5 = np.r_[(np.asarray(bez(5., PATH)) - np.asarray(bez(4.999, PATH))) / .001, 0.]; WAY_ = spline(WAY, V5); WAY0_ = spline(WAY0, V5)
def cam_at(t):
    """place, turn to the right, up, lens. Film time = 40.4 s + t"""
    if t <= 5.: return old_at(t)
    x, y, z, az, up, f, _ = WAY_(t); return (x, y, z), az, up, f
def mid_at(t):
    """the second flight, only for placing"""
    if t <= 5.: return old_at(t)
    x, y, z, az, up, f, _ = WAY0_(t); return (x, y, z), az, up, f
def roll_at(t): return 0. if t <= 5. else float(WAY_(t)[6])
# ---------------------------------------------------------------- the worlds: water, and in the water a window into a place
def m_world():
    m, g, o = mat("world"); ge = g.n("ShaderNodeNewGeometry"); oi = g.n("ShaderNodeObjectInfo"); P = ge.outputs["Position"]; N0 = g.v("NORMALIZE", g.v("SUBTRACT", P, oi.outputs["Location"])); tv = g.n("ShaderNodeValue"); CLOCK.append(tv.outputs[0]); wob = g.n("ShaderNodeTexNoise", i={"Vector": g.v("ADD", g.sc(N0, 1.6), g.vec(oi.outputs["Random"], g.m("MULTIPLY", tv.outputs[0], .035), oi.outputs["Random"])), "Scale": 1., "Detail": 1.5}).outputs[1]; N = g.v("NORMALIZE", g.v("ADD", N0, g.sc(g.v("SUBTRACT", wob, (.5, .5, .5)), .085))); d = g.sc(ge.outputs["Incoming"], -1.); nd = g.v("DOT_PRODUCT", N, d); q = g.v("SUBTRACT", N, g.sc(d, nd)); rho = g.v("LENGTH", q); cs = g.m("ABSOLUTE", g.v("DOT_PRODUCT", N0, d))
    pc = g.attr("pc", "OBJECT", "Vector"); yaw, r0, wide = g.attr("yaw", "OBJECT"), g.attr("r0", "OBJECT"), g.attr("wide", "OBJECT"); x = g.xyz(d); b = g.v("NORMALIZE", g.vec(x[0], x[1], g.m("MULTIPLY", x[2], .30))); k = g.m("MULTIPLY", wide, g.m("ADD", 1., g.m("MULTIPLY", g.m("POWER", rho, 9.), 1.6))); dn = g.v("NORMALIZE", g.v("ADD", b, g.sc(q, k))); Z = lambda v: g.n("ShaderNodeVectorRotate", rotation_type="Z_AXIS", i={"Vector": v, "Angle": yaw}).outputs[0]
    po = g.n("ShaderNodeBsdfRayPortal", i={"Color": (.97, .985, .985, 1), "Position": g.v("ADD", pc, g.sc(g.v("MULTIPLY", Z(N0), (1, 1, .16)), r0)), "Direction": Z(dn)})
    # the rim: inside, the thin clear gloss of water as before; towards the edge no mirror but lit air, as on a planet seen from space: warm where the sun is, and at the very edge it thins out into the sky
    fr = g.m("ADD", .020, g.m("MULTIPLY", g.m("POWER", g.m("SUBTRACT", 1., cs), 3.3), .84)); sunny = g.ramp(g.v("DOT_PRODUCT", N0, tuple(SUN)), -.55, .75); glow = g.v("MULTIPLY", hazecol(g, d, HOME), g.mix(sunny, (.82, .92, 1.08), (1.50, 1.17, .82)))
    gl = g.n("ShaderNodeMixShader", i={0: g.ramp(cs, .80, .48), 1: g.n("ShaderNodeBsdfGlossy", i={"Roughness": 0., "Normal": N, "Color": (1, 1, 1, 1)}).outputs[0], 2: g.n("ShaderNodeEmission", i={0: glow}).outputs[0]}); body = g.n("ShaderNodeMixShader", i={0: fr, 1: po.outputs[0], 2: gl.outputs[0]}); f, c = haze_of(g, HOME); low = g.m("MULTIPLY", g.ramp(g.xyz(N0)[2], 0., -1., 0., .20), g.ramp(g.n("ShaderNodeLightPath").outputs["Ray Length"], 150., 900.)); f = g.m("SUBTRACT", 1., g.m("MULTIPLY", g.m("SUBTRACT", 1., g.m("MULTIPLY", f, .56)), g.m("SUBTRACT", 1., low))); body = g.n("ShaderNodeMixShader", i={0: f, 1: body.outputs[0], 2: g.n("ShaderNodeEmission", i={0: c}).outputs[0]}); thin = g.m("MULTIPLY", g.ramp(cs, .0, .21), g.m("SUBTRACT", 1., ge.outputs["Backfacing"])); body = g.n("ShaderNodeMixShader", i={0: thin, 1: g.n("ShaderNodeBsdfTransparent").outputs[0], 2: body.outputs[0]})
    lp = g.n("ShaderNodeLightPath"); en = g.m("SUBTRACT", 1., ge.outputs["Backfacing"]); w = g.m("ADD", .42, g.m("MULTIPLY", g.m("POWER", cs, 9.), 1.9)); w = g.m("ADD", g.m("MULTIPLY", w, en), g.m("SUBTRACT", 1., en)); tr = g.n("ShaderNodeBsdfTransparent", i={0: g.vec(w, w, w)}); full = g.n("ShaderNodeMixShader", i={0: lp.outputs["Is Shadow Ray"], 1: body.outputs[0], 2: tr.outputs[0]}).outputs[0]; g.L(g.n("ShaderNodeMixShader", i={0: g.attr("veil", "OBJECT"), 1: full, 2: g.n("ShaderNodeBsdfTransparent").outputs[0]}).outputs[0], o.inputs[0]); return m
def ball(nu, nv): th = np.linspace(0, math.pi, nv + 1); ph = np.arange(nu) / nu * 2 * math.pi; V = np.stack([np.sin(th)[:, None] * np.cos(ph), np.sin(th)[:, None] * np.sin(ph), np.repeat(np.cos(th)[:, None], nu, 1)], -1).reshape(-1, 3); i = np.arange(nv * nu).reshape(nv, nu); j = np.roll(i, -1, 1); return V, np.stack([i, i + nu, j + nu, j], -1).reshape(-1, 4)
NAMES = [p["name"] for p in PLACES]; WM = m_world(); BIG = mesh("ball_big", *ball(320, 160), (WM,), col=LIB).data; MID = mesh("ball_mid", *ball(96, 48), (WM,), col=LIB).data; SMALL = mesh("ball_small", *ball(32, 16), (WM,), col=LIB).data; WORLDS = []; LATE = []
def world(p, r, k, yaw, wide=.95, fine=0):
    o = bpy.data.objects.new("world", (BIG, MID, SMALL)[fine]); o.location = p; o.scale = (r,) * 3; S.collection.objects.link(o); pl = PLACES[k]; o["pc"] = [float(q) for q in pl["c"]]; o["yaw"] = float(yaw); o["r0"] = float(min(r, CLEAR)); o["wide"] = float(wide); o["veil"] = 0.; WORLDS.append([o, np.array(p, float), r, R.uniform(0, 6.28), yaw]); return o
def at(t, az, el, dist):
    """a point as seen from the camera at time t: angle to the right of the valley's line, height, distance"""
    (x, y, z), _, _, _ = old_at(t); a_, e = math.radians(az), math.radians(el); return x + dist * math.sin(a_) * math.cos(e), y + dist * math.cos(a_) * math.cos(e), z + dist * math.sin(e)
def at2(t, az, el, dist): (x, y, z), _, _, _ = mid_at(t); a_, e = math.radians(az), math.radians(el); return x + dist * math.sin(a_) * math.cos(e), y + dist * math.cos(a_) * math.cos(e), z + dist * math.sin(e)      # the same for the flight as it is now
# the ones the picture is built on: angle right, height, distance, radius (all as seen at 10 s), place, its turn
HERO = [(33.5, 12., 800., 244., "snow", 0.), (-33.5, 16., 2200., 385., "autumn", 0.), (-19., 6.6, 2300., 178., "sea", 0.), (12.5, 20.5, 4000., 430., "blossom", 0.), (13.6, 6.4, 4600., 240., "night", 0.), (-3.8, 16.2, 6000., 290., "spring", 0.), (3.6, 25.6, 5200., 190., "dunes", 0.), (-15.5, 23.4, 5200., 320., "ice", 0.)]
CLOSE = [((-95., 150., 100.), 62., "blossom", 0.), ((96., 262., 74.), 34., "sea", 1.2), ((-150., 330., 190.), 40., "night", .4)]
def quick():
    """the height of the land on a coarse net, for asking many times"""
    global QH; X, Y = np.meshgrid(np.arange(-16000, 16001, 50.), np.arange(-1000, 26001, 50.)); QH = np.concatenate([height(X[i:i + 60], Y[i:i + 60], False) for i in range(0, len(X), 60)])
def hq(x, y): i = np.clip(((y + 1000) / 50).round().astype(int), 0, QH.shape[0] - 1); j = np.clip(((x + 16000) / 50).round().astype(int), 0, QH.shape[1] - 1); return np.where((np.abs(x) < 16000) & (y < 26000) & (y > -1000), QH[i, j], 0.)
def hidden(p, r):
    """is a world out of sight in the whole opening (0 to 5 s)? Outside the frame, or behind the land"""
    ok = np.ones(len(p), bool); s = np.linspace(.04, .985, 110) ** 1.4
    for u in (0., 1., 2., 3.4, 5.):
        (x, y, z), az, up, f = old_at(u); E = np.array([x, y, z]); d = p - E; D = np.linalg.norm(d, axis=1); h = math.radians(az); e = math.radians(up); F = np.array([math.sin(h) * math.cos(e), math.cos(h) * math.cos(e), math.sin(e)]); R_ = np.array([math.cos(h), -math.sin(h), 0.]); U_ = np.cross(R_, F); c = d @ F; m = r / D * 1.7; inside = (c > 0) & (np.abs(d @ R_) / np.maximum(c, 1) < 18 / f + m) & (np.abs(d @ U_) / np.maximum(c, 1) < 10.2 / f + m)
        q = E + (p + np.array([0, 0, 1.]) * r[:, None] * 1.04 - E)[:, None] * s[None, :, None]; side = np.stack([d[:, 1], -d[:, 0]], 1) / np.hypot(d[:, 0], d[:, 1])[:, None]; blocked = np.ones(len(p), bool)
        for g_ in (-1.05, 0., 1.05): w = q[..., :2] + side[:, None] * (r[:, None] * s)[..., None] * g_; blocked &= (hq(w[..., 0], w[..., 1]) - 6 > q[..., 2]).any(1)
        ok &= ~inside | blocked
    return ok
def more_points(C, seed=404):
    """what the wide view at the end needs: worlds in every size behind the rock and over the sea. Near ones only where the opening cannot see them; far ones that it could see come out of the haze later (veil)"""
    quick(); q = np.random.default_rng(seed); (ex, ey, ez), eaz, _, _ = mid_at(16.6); E = np.array([ex, ey, ez]); way = np.array([mid_at(u)[0] for u in np.linspace(0, 18, 160)]); C = np.array(C, float); out = []
    for n, D0, D1, a0, a1, zl, zh, want, strict in ((30000, 1900, 6500, 2.6, 6.5, 260, 1700, 13, 1), (30000, 3000, 11000, 1.3, 3.0, 250, 2600, 40, 1), (60000, 6500, 24000, .45, 1.6, 180, 4200, 170, 0), (40000, 13000, 52000, .20, .85, 120, 5600, 560, 0)):
        D = D0 * (D1 / D0) ** q.uniform(0, 1, n); az = np.radians(eaz + q.uniform(-50, 50, n)); r = np.clip(D * np.radians(q.uniform(a0, a1, n)), 28, 540); p = np.c_[ex + D * np.sin(az), ey + D * np.cos(az), zl + (zh - zl) * q.uniform(0, 1, n) ** 1.7 + r]; k = np.ones(n, bool)
        for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (.7, .7), (-.7, .7), (.7, -.7), (-.7, -.7)): k &= p[:, 2] - r * (1. if dx == dy == 0 else .72) > hq(p[:, 0] + dx * r * .7, p[:, 1] + dy * r * .7) + 45
        p, r, D = p[k], r[k], D[k]; hid = np.concatenate([hidden(p[i:i + 800], r[i:i + 800]) for i in range(0, len(p), 800)]) if strict else np.ones(len(p), bool); p, r, D = p[hid], r[hid], D[hid]; got = 0
        for i in range(len(p)):
            if got >= want: break
            if (np.linalg.norm(C[:, :3] - p[i], axis=1) < (C[:, 3] + r[i]) * 1.3 + 40).any() or np.linalg.norm(way - p[i], axis=1).min() < r[i] + 420: continue
            u = C[:, :3] - E; L = np.linalg.norm(u, axis=1); an = np.degrees(np.arccos(np.clip((u / L[:, None]) @ ((p[i] - E) / D[i]), -1, 1))); A = np.degrees(C[:, 3] / L); B = math.degrees(r[i] / D[i])
            if (an < (A + B) * .85)[A > .7].any(): continue
            C = np.r_[C, [[*p[i], r[i]]]]; out.append((*p[i], r[i], B)); got += 1
        say("more worlds", D0, "to", D1, "m:", got, "of", len(p))
    out = np.array(out); room = np.full(len(out), 1e9); T_, Q_ = [v.ravel() for v in np.meshgrid(np.linspace(0, 1, 9) * math.pi / 2, np.linspace(0, 2 * math.pi, 25)[:-1])]; U = np.c_[np.sin(T_) * np.cos(Q_), np.sin(T_) * np.sin(Q_), -np.cos(T_)]
    for i in np.nonzero((np.abs(out[:, 0]) < 22900) & (out[:, 1] < 37900))[0]: S_ = out[i, :3] + U * out[i, 3]; room[i] = (S_[:, 2] - height(S_[:, 0], S_[:, 1], False)).min()      # exactly, over the whole lower half: those too near to a mountain are left out
    return [out, np.concatenate([hidden(out[i:i + 400, :3], out[i:i + 400, 3]) for i in range(0, len(out), 400)]), room]
def more_worlds(T):
    M_, hid, room = kept("more", lambda: more_points([[*w[0], w[1]] for w in T]), LAND_SRC + open(ROOT + "u_worlds.py").read().split("# ---------------------------------------------------------------- the worlds")[0] + open(ROOT + "u_worlds.py").read().split("def quick")[1].split("def more_worlds")[0]); q = np.random.default_rng(405); out = []
    for (x, y, z, r, B), h, rm in zip(M_, hid, room): w_ = ((x, y, z), float(r), int(q.choice(10, p=[.09, .13, .13, .11, .09, .07, .11, .08, .09, .10])), q.uniform(0, 6.28), 0 if B > 3. else 1 if B > .9 else 2, 0. if h else q.uniform(6.2, 10.5)); rm > 25 and out.append(w_)
    say("more worlds", len(out), "hidden before", int(sum(hid))); return out
def worlds():
    q = np.random.default_rng(77); T = []
    for az, el, D, r, nm, yw in HERO: T.append((at(10., az, el, D), r, NAMES.index(nm), YAW[nm] + yw, 0 if r / D > .05 else 1))
    for p, r, nm, yw in CLOSE: T.append((p, r, NAMES.index(nm), YAW[nm] + yw, 0))
    cx, cy, cz = old_at(10.)[0]; sun = np.array([math.degrees(math.pi / 2 - SUNAZ), math.degrees(SUNEL)]); n0 = len(T); C = np.array([[*p, r] for p, r, *_ in T]); path = np.array([old_at(u)[0] for u in np.linspace(0, 17, 60)]); tries = 0
    SX = [0, .22, .5, .78, 1.]; SA = [17., -10., -27., -2., -9.8]; SE = [27., 24., 13.5, 7.5, 2.6]                     # they stand along a line that winds like the river below and ends at the sun
    while len(T) < 760 and tries < 60000:
        tries += 1; s = q.uniform(0, 1) ** .52; D = 5600 * math.exp(s * 1.95) * q.uniform(.85, 1.15); wide = 7.5 - 4.6 * s
        if q.uniform() < .74: az, el = np.interp(s, SX, SA) + q.normal(0, wide), np.interp(s, SX, SE) + q.normal(0, wide * .55)
        else: az, el = q.uniform(-50, 50), abs(q.normal(0, 1)) * (13 - 8 * s) + 1.5
        r = float(np.clip(q.lognormal(4.35 + .45 * math.log(D / 5600), .60), 25, 420)); ang = math.degrees(r / D); p = np.array(at(10., az, el, D))
        if math.hypot(az - sun[0], el - sun[1]) < 2.2 + ang or (4 < az < 21 and 2 < el < 16 and q.uniform() < .93) or el + ang > 31 or el < .6: continue
        if ang > 1.35: continue
        if np.min(np.hypot(*(path[:, :2] - p[:2]).T)) < r + 160 or (np.linalg.norm(C[:, :3] - p, axis=1) < (C[:, 3] + r) * 1.35 + 30).any(): continue
        u = C[:, :3] - [cx, cy, cz]; L = np.linalg.norm(u, axis=1); an = np.degrees(np.arccos(np.clip((u / L[:, None]) @ ((p - [cx, cy, cz]) / D), -1, 1))); near = np.degrees(C[:, 3] / L) > .8
        if (an < (np.degrees(C[:, 3] / L) + ang) * (.97 if ang > .5 else .75))[near].any(): continue
        g_ = float(height0(p[0], p[1], False)) if abs(p[0]) < 22000 and p[1] < 37000 else 0.
        if p[2] - r < g_ + 25: continue
        k = int(q.choice(10, p=[.13, .13, .14, .13, .07, .08, .08, .08, .07, .09])); T.append((tuple(p), r, k, q.uniform(0, 6.28), 1 if ang > 1. else 2)); C = np.r_[C, [[*p, r]]]
    n1 = len(T); tries = 0                                                 # behind and beside the flight, for the round pictures
    while len(T) < n1 + 90 and tries < 4000:
        tries += 1; D = 500 * math.exp(q.uniform(0, 1) * 2.6); az = q.uniform(58, 302); el = abs(q.normal(0, 1)) * 15 + 4; r = float(np.clip(q.lognormal(4.1 + .3 * math.log(D / 500), .5), 25, 260)); p = np.array(at(3., az, el, D))
        if r / D > .22 or p[2] - r < 60 or np.min(np.hypot(*(path[:, :2] - p[:2]).T)) < r + 120 or (np.linalg.norm(C[:, :3] - p, axis=1) < (C[:, 3] + r) * 1.3 + 30).any() or p[2] - r < float(height0(p[0], p[1], False)) + 25: continue
        T.append((tuple(p), r, int(q.integers(0, 10)), q.uniform(0, 6.28), 1)); C = np.r_[C, [[*p, r]]]
    N_ = more_worlds(T); way = np.array([cam_at(u)[0] for u in np.linspace(0, 17, 300)]); T = [w for w in T if np.linalg.norm(way - np.array(w[0]), axis=1).min() > w[1] + 28]
    for p, r, k, yw, f in T: world(p, r, k, yw, .95, f)
    for p, r, k, yw, f, late in N_:
        if np.linalg.norm(way - np.array(p), axis=1).min() > r + 28: o = world(p, r, k, yw, .95, f); late and LATE.append((o, late))
    say("worlds", len(T)); global GL                                       # beyond them only glints: the same worlds, too far to see into
    n = int(5200); D = 24000 * np.exp(q.uniform(0, 1, n) * .75); az = np.radians(np.where(q.uniform(0, 1, n) < .6, q.normal(-9.5, 11, n), q.uniform(-50, 50, n))); el = np.radians(np.abs(q.normal(0, 1, n)) * 5.2 + .4); r = np.clip(q.lognormal(3.9, .6, n), 15, 220); x, y, z = cx + D * np.sin(az), cy + D * np.cos(az), 100 + D * np.tan(el)
    m, g, o = mat("glint"); N = g.n("ShaderNodeNewGeometry").outputs["Normal"]; f, c = haze_of(g, HOME); b = g.n("ShaderNodeMixShader", i={0: .5, 1: g.n("ShaderNodeBsdfGlossy", i={"Roughness": .12}).outputs[0], 2: g.n("ShaderNodeEmission", i={0: g.attr("tint", "INSTANCER", "Vector")}).outputs[0]}); g.L(g.n("ShaderNodeMixShader", i={0: g.m("MULTIPLY", f, .82), 1: b.outputs[0], 2: g.n("ShaderNodeEmission", i={0: c}).outputs[0]}).outputs[0], o.inputs[0]); cg = coll("glint"); mesh("glint", *ball(12, 8), (m,), col=cg)
    pal = [(.8, .85, .95), (.25, .5, .6), (.75, .5, .55), (.6, .32, .10), (.10, .16, .3), (.65, .45, .28), (.12, .22, .08), (.5, .7, .8), (.6, .3, .16), (.3, .45, .12)]; scatter("glints", np.c_[x, y, z], 0 * x, r, 0 * x, cg, tints(n, q, pal))
YAW = dict(snow=0., sea=1.68, blossom=-.83, autumn=-2.06, night=-.46, dunes=0., jungle=0., ice=-1.14, dusk=0., spring=-1.03)
"worlds" in OFF or worlds()
