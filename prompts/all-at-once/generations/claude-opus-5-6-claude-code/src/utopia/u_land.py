# ---------------------------------------------------------------- the land
LD = np.load(ROOT + "land.npz"); HC, HF, AC, AF = LD["h"].astype("f4"), LD["hf"].astype("f4"), np.log10(LD["A"]).astype("f4"), np.log10(LD["Af"]).astype("f4")
def grid(h, x0, y0, d, x, y):
    u = np.clip((x - x0) / d, 1, h.shape[1] - 3.001); v = np.clip((y - y0) / d, 1, h.shape[0] - 3.001); i, j = u.astype(int), v.astype(int); f, g_ = u - i, v - j
    w = lambda f: ((1 - f) ** 3 / 6, (3 * f ** 3 - 6 * f ** 2 + 4) / 6, (-3 * f ** 3 + 3 * f ** 2 + 3 * f + 1) / 6, f ** 3 / 6); wx, wy = w(f), w(g_); return sum(wy[b] * sum(wx[a_] * h[j + b - 1, i + a_ - 1] for a_ in range(4)) for b in range(4))
def vn(x, y, cell, seed, octs=4, pers=.5, ridge=False):
    """noise at any points"""
    out = 0.; amp = 1.; tot = 0.; x = np.asarray(x, "f8"); y = np.asarray(y, "f8")
    for o in range(octs):
        u, v = x / cell + 17.3 * o, y / cell - 9.1 * o; i, j = np.floor(u).astype(np.int64), np.floor(v).astype(np.int64); f, g_ = u - i, v - j; f, g_ = f * f * f * (f * (f * 6 - 15) + 10), g_ * g_ * g_ * (g_ * (g_ * 6 - 15) + 10); q = 0.
        for a_ in (0, 1):
            for b in (0, 1): h = ((i + a_) * 374761393 + (j + b) * 668265263 + (seed + o) * 1274126177) & 0xffffffff; h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff; q = q + ((h ^ (h >> 16)) & 0xffff) / 32767.5 * (f if a_ else 1 - f) * (g_ if b else 1 - g_)
        q = q - 1.; q = (1 - 2 * np.abs(q)) if ridge else q; out = out + amp * q; tot += amp * amp; amp *= pers; cell *= .5
    return out / math.sqrt(tot) * 1.7
RW = 34.                                                                   # half the width of the river
def rdist(x, y): return np.abs(x - LM.river(y)) * .93
WATER_Z = lambda y: np.maximum(y, 0) * .0012 - 1.4
def height0(x, y, fine=True):
    """the land without the bay (the worlds of the opening were placed over this one)"""
    x, y = np.asarray(x, "f8"), np.asarray(y, "f8"); wx = x + 55 * vn(x, y, 420, 21, 3); wy = y + 55 * vn(x, y, 420, 22, 3); wx = wx * 1. ; c = grid(HC, -23040., -8000., 30., wx, wy); inx = np.minimum(np.minimum(x + 4200, 4185 - x), np.minimum(y + 1500, 8385 - y)); k = smooth((inx - 150) / 700); f = grid(HF, -4200., -1500., 7.5, x + (wx - x) * .35, y + (wy - y) * .35); h = c * (1 - k) + f * k
    base = np.maximum(y, 0) * .0012; up = smooth((h - base - 6) / 120); far = smooth((np.hypot(x, y) - 5000) / 9000); h = base + (h - base) * (1 + .55 * far)
    h = h + up * (26 * vn(x, y, 260, 31, 5, .52, True) + 5 * vn(x, y, 34, 32, 3)); flat = 1 - up; h = h + flat * (2.6 * vn(x, y, 340, 33, 3) + (.55 * vn(x, y, 46, 34, 3) if fine else 0) + 1.2)
    r = rdist(x, y); w = RW * (1 + .35 * vn(x, y, 210, 35, 2)); bed = WATER_Z(y) - 2.5 + 3.3 * smooth((r - w * .55) / (w * .75)); k = 1 - smooth((r - w * 1.15) / 40.); h = np.where(r > w * 1.2, np.maximum(h, WATER_Z(y) + .5 + .02 * np.minimum(r - w * 1.2, 60)), h); return h * (1 - k) + bed * k
def height(x, y, fine=True): return sea_cut(np.asarray(x, 'f8'), np.asarray(y, 'f8'), height0(x, y, fine))
SEA = 13.4
def sea_cut(x, y, h):
    """far out the valley sinks into a bay that opens to the sea, with capes and islands"""
    if np.size(y) == 0 or np.max(y) < 9000: return h
    k = smooth((y - 9800) / 3600); d = np.abs(x + .215 * y) + 900 * vn(x, y, 6000, 93, 3); w = 1900 + .62 * np.maximum(y - 11000, 0); op = smooth((y - 10800) / 5500) * smooth(1 - (d - w) / 2600) * (1 - .9 * smooth((vn(x, y, 5200, 91, 4) - .55) / .5) * smooth((y - 14500) / 3000)); up_ = np.maximum(h - np.maximum(y, 0) * .0012 - 1.2, 0)
    return np.maximum(y, 0) * .0012 + np.minimum(h - np.maximum(y, 0) * .0012, 1.2) + up_ * (1 - op) - k * (np.maximum(y, 0) * .0012 - SEA + 16) - 14 * op * k
def flow(x, y): inx = np.minimum(np.minimum(x + 4200, 4185 - x), np.minimum(y + 1500, 8385 - y)); return np.where(inx > 300, grid(AF, -4200., -1500., 7.5, x, y), grid(AC, -23040., -8000., 30., x, y))
def slope(x, y, e=6.): return np.hypot(height(x + e, y, False) - height(x - e, y, False), height(x, y + e, False) - height(x, y - e, False)) / (2 * e)
def wood(x, y, h=None, s=None):
    """how densely trees stand: on the slopes, in groups on the meadows, along the river, none on rock"""
    h = height(x, y, False) if h is None else h; s = slope(x, y) if s is None else s; r = rdist(x, y); b = np.maximum(y, 0) * .0012; up = smooth((h - b - 10) / 45)
    n = vn(x, y, 520, 51, 4); m = vn(x, y, 150, 52, 3); line = 1 - smooth((h + 150 * n - 760) / 260); steep = 1 - smooth((s - 1.15) / .55); hill = up * smooth((n + 1.25 + .4 * m) / .55) * line * steep; plain = (1 - up) * np.maximum(smooth((n + .55 * m - .20) / .22), .75 * smooth((m + .5 * n - .25) / .5) * smooth((r - RW * 1.5) / 14) * (1 - smooth((r - 115) / 60)))
    return np.clip(np.where(r > RW * 1.45, np.maximum(hill, plain), 0), 0, 1) * np.where(y > 9000, smooth((h - SEA - 3) / 6), 1.)
def fan(O, half, n_in, n_out, r0, r1, ratio):
    th = np.r_[np.linspace(-half, half, n_in), np.linspace(half, 2 * math.pi - half, n_out + 2)[1:-1]] if n_out else np.linspace(-math.pi, math.pi, n_in, endpoint=False); k = int(math.log(r1 / r0) / math.log(ratio)); r = r0 * ratio ** np.arange(k); r[0] = 0.; T, Q = np.meshgrid(th, r); x, y = O[0] + Q * np.sin(T), O[1] + Q * np.cos(T); n = len(th); i = np.arange((k - 1) * n).reshape(k - 1, n); j = np.roll(i, -1, 1); F = np.stack([i, i + n, j + n, j], -1).reshape(-1, 4); return x.ravel(), y.ravel(), F, n
def m_land():
    m, g, o = mat("land"); P = g.n("ShaderNodeNewGeometry").outputs["Position"]; N = g.n("ShaderNodeNewGeometry").outputs["Normal"]; nz = g.xyz(N)[2]; z = g.xyz(P)[2]; wd, rv, fl = g.attr("wood"), g.attr("rd"), g.attr("flow"); T = PH + "tex/"
    n1, n2, n3 = g.noise(P, 1 / 170., 5.), g.noise(P, 1 / 21., 5.), g.noise(P, 1 / 2.2, 4.)
    gr = g.mix(g.ramp(n1, .36, .64), (.045, .100, .016), (.092, .140, .024)); gr = g.mix(g.ramp(n2, .42, .70), gr, (.135, .140, .034)); gr = g.mix(g.m("MULTIPLY", g.ramp(n3, .35, .75), .55), gr, (.028, .060, .009))
    for off, cell, col, lo in ((0., 75., (.70, .52, .05), .53), (900., 52., (.74, .72, .70), .55), (1700., 90., (.62, .20, .22), .58), (2600., 64., (.24, .28, .62), .58)): dr = g.ramp(g.noise(g.v("MULTIPLY", g.v("ADD", P, (off, off, 0)), (1, 1, .2)), 1 / cell, 4.), lo, lo + .13); sp = g.ramp(g.noise(g.v("ADD", P, (off, 0, 0)), 1 / 1.1, 3.), .50, .62); gr = g.mix(g.m("MULTIPLY", g.m("MULTIPLY", dr, sp), .62), gr, col)
    fo = g.mix(g.ramp(n2, .3, .7), (.012, .024, .007), (.026, .040, .010)); r1 = g.box(T + "rock_face_03_diffuse.jpg", 1 / 55., P); r2 = g.box(T + "aerial_rocks_02_diffuse.jpg", 1 / 210., P); rk = g.mix(.5, r1, r2); rk = g.n("ShaderNodeHueSaturation", i={"Color": rk, "Saturation": .42, "Value": 1.18}).outputs[0]; rk = g.mix(g.ramp(g.noise(g.v("MULTIPLY", P, (1, 1, .12)), 1 / 26., 5.), .40, .66), rk, g.mix(1., rk, (.42, .43, .42), "MULTIPLY"))
    lay = g.noise(g.v("ADD", g.v("MULTIPLY", P, (.004, .004, .075)), g.sc(g.n("ShaderNodeTexNoise", i={"Vector": P, "Scale": 1 / 130., "Detail": 3.}).outputs[1], 1.6)), 1., 3.); rk = g.mix(g.ramp(lay, .38, .62), g.mix(1., rk, (.62, .60, .60), "MULTIPLY"), g.mix(1., rk, (1.45, 1.38, 1.28), "MULTIPLY"))
    gv = g.mix(g.ramp(n3, .3, .7), (.36, .31, .24), (.20, .175, .14)); c = g.mix(g.ramp(g.m("ADD", wd, g.m("MULTIPLY", g.m("SUBTRACT", n2, .5), .5)), .22, .5), gr, fo)
    alt = g.m("ADD", z, g.m("MULTIPLY", g.m("SUBTRACT", n1, .5), 420.)); c = g.mix(g.ramp(alt, 760, 1080), c, g.mix(g.ramp(n2, .35, .65), (.085, .088, .038), (.13, .115, .065))); st = g.m("ADD", nz, g.m("MULTIPLY", g.m("SUBTRACT", n2, .5), .42)); c = g.mix(g.ramp(st, .74, .56), c, rk)
    bar = g.m("ADD", RW * .95, g.m("MULTIPLY", g.ramp(g.noise(P, 1 / 95., 3.), .36, .66), RW * .75)); peb = g.box(T + "rocky_terrain_02_diffuse.jpg", 1 / 7., P); gv = g.mix(.72, gv, g.mix(1., g.n("ShaderNodeHueSaturation", i={"Color": peb, "Saturation": .6, "Value": 1.5}).outputs[0], (1.05, .98, .88), "MULTIPLY")); isbar = g.ramp(g.m("SUBTRACT", g.m("ADD", rv, g.m("MULTIPLY", g.m("SUBTRACT", n2, .5), 26.)), bar), 5., -3.); c = g.mix(isbar, c, gv); sn = g.m("MULTIPLY", g.ramp(g.m("ADD", alt, g.m("MULTIPLY", g.m("SUBTRACT", nz, .7), 900.)), 1330, 1560), g.ramp(st, .50, .68)); c = g.mix(sn, c, (.80, .83, .88))
    grass = g.m("MULTIPLY", g.ramp(st, .70, .82), g.m("MULTIPLY", g.m("SUBTRACT", 1., isbar), g.m("SUBTRACT", 1., sn))); h = g.m("ADD", g.m("MULTIPLY", n3, .55), g.m("MULTIPLY", n2, 5.)); bp = g.n("ShaderNodeBump", i={"Strength": .75, "Distance": 1., "Height": h}); lean = g.v("NORMALIZE", g.v("ADD", bp.outputs[0], g.sc(tuple(SUN), g.m("MULTIPLY", grass, .95)))); b = g.n("ShaderNodeBsdfDiffuse", i={0: g.mix(grass, c, g.mix(1., c, (1.16, 1.12, .80), "MULTIPLY")), 1: .8, 2: lean})       # upright blades catch the low sun that a flat ground would miss
    air(g, bounce(g, b.outputs[0], c), HOME, o); return m
def m_river(p, deep=(.0035, .017, .020), wave=1., flow_=None):
    m, g, o = mat("river"); P = g.n("ShaderNodeNewGeometry").outputs["Position"]; tv = g.n("ShaderNodeValue"); CLOCK.append(tv.outputs[0]); y = g.vec(0, g.m("MULTIPLY", tv.outputs[0], -1.1), g.m("MULTIPLY", tv.outputs[0], .25)); q = g.v("ADD", P, y); d = g.n("ShaderNodeNewGeometry").outputs["Position"]; ln = g.n("ShaderNodeLightPath").outputs["Ray Length"]
    h = g.m("ADD", g.m("MULTIPLY", g.noise(q, .22, 5., .6), .55 * wave), g.m("MULTIPLY", g.noise(P, .035, 3.), 1.1 * wave)); calm = g.ramp(g.noise(g.v("MULTIPLY", P, (1., .35, 1.)), .021, 4., .6), .40, .62); bp = g.n("ShaderNodeBump", i={"Strength": g.m("ADD", .06, g.m("MULTIPLY", calm, .17)), "Distance": 1., "Height": h}); fr = g.n("ShaderNodeFresnel", i={"IOR": 1.333, "Normal": bp.outputs[0]}); gl = g.n("ShaderNodeBsdfGlossy", i={"Color": (.90, .82, .70, 1), "Roughness": g.m("ADD", .035, g.m("MULTIPLY", calm, .07)), "Normal": bp.outputs[0]}); sh = g.attr("rd"); df = g.n("ShaderNodeBsdfDiffuse", i={0: g.mix(g.ramp(g.m("ADD", sh, g.m("MULTIPLY", g.m("SUBTRACT", g.noise(P, .05, 4.), .5), 16.)), RW * .45, RW * 1.02), (*deep, 1), (.050, .056, .032))}); h2 = g.m("ADD", h, g.m("MULTIPLY", g.noise(g.v("ADD", P, g.vec(g.m("MULTIPLY", tv.outputs[0], .9), g.m("MULTIPLY", tv.outputs[0], -1.6), g.m("MULTIPLY", tv.outputs[0], .5))), .62, 3., .7), .42)); b2 = g.n("ShaderNodeBump", i={"Strength": .40, "Distance": 1., "Height": h2}); air(g, sparkle(g, g.n("ShaderNodeMixShader", i={0: fr.outputs[0], 1: df.outputs[0], 2: gl.outputs[0]}).outputs[0], b2.outputs[0], 3.), p, o); return m
def m_sea():
    m, g, o = mat("sea"); P = g.n("ShaderNodeNewGeometry").outputs["Position"]; tv = g.n("ShaderNodeValue"); CLOCK.append(tv.outputs[0]); q = g.v("ADD", P, g.vec(g.m("MULTIPLY", tv.outputs[0], 3.), g.m("MULTIPLY", tv.outputs[0], -5.), g.m("MULTIPLY", tv.outputs[0], 1.5))); h = g.m("ADD", g.m("MULTIPLY", g.noise(q, 1 / 70., 4., .6), 9.), g.m("MULTIPLY", g.noise(P, 1 / 900., 3.), 34.)); bp = g.n("ShaderNodeBump", i={"Strength": .35, "Distance": 1., "Height": h}); fr = g.n("ShaderNodeFresnel", i={"IOR": 1.333, "Normal": bp.outputs[0]})
    sh = g.n("ShaderNodeMixShader", i={0: fr.outputs[0], 1: g.n("ShaderNodeBsdfDiffuse", i={0: (.010, .046, .062, 1)}).outputs[0], 2: g.n("ShaderNodeBsdfGlossy", i={"Color": (.95, .90, .82, 1), "Roughness": .20, "Normal": bp.outputs[0]}).outputs[0]}); air(g, sparkle(g, sh.outputs[0], bp.outputs[0], 5., 90.), HOME, o); return m
LAND_SRC = open(ROOT + "u_land.py").read().split("def m_land")[0]
def land_points():
    x, y, F, n = fan((0., -90.), math.radians(56), int(1250 * a.lod), 170, 14., 44000., 1 + .0062 / a.lod); h = height(x, y); s = slope(x, y); w = wood(x, y, h, s); far = smooth((np.hypot(x, y) - 7000) / 3500); h2 = h + w * far * (9 + 7 * vn(x, y, 60, 61, 3)); return [q.astype("f4") for q in (x, y, h2)] + [F.astype("i4")] + [q.astype("f4") for q in (w, np.minimum(rdist(x, y), 400), flow(x, y))]
def land():
    x, y, h, F, w, rd, fl = kept("land", land_points, LAND_SRC); mesh("land", np.c_[x, y, h], F, (m_land(),), dict(wood=w, rd=rd, flow=fl))
    yy = np.r_[np.arange(-1500, 6000, 12.), np.arange(6000, 12000, 60.)]; xx = LM.river(yy); u = np.linspace(-1, 1, 9); X = xx[:, None] + u[None] * RW * 2.6; Y = np.repeat(yy[:, None], 9, 1); Z = np.repeat(WATER_Z(yy)[:, None], 9, 1); i = (np.arange(len(yy) - 1)[:, None] * 9 + np.arange(8)[None]).ravel(); mesh("river", np.c_[X.ravel(), Y.ravel(), Z.ravel()], np.stack([i, i + 1, i + 10, i + 9], 1), (m_river(HOME),), dict(rd=rdist(X.ravel(), Y.ravel()))); mesh("sea", np.array([(-90000., 9000., SEA), (90000., 9000., SEA), (90000., 150000., SEA), (-90000., 150000., SEA)]), np.array([(0, 1, 2, 3)]), (m_sea(),)); say("land", len(x), "points, top", round(float(h.max())))
def fall_points():
    """where streams go over the cliffs beside the flight: from the river net of the erosion, traced down to the meadow"""
    ys, xs = np.mgrid[200:1240, 20:1100]; X, Y = -4200 + xs.ravel() * 7.5, -1500 + ys.ravel() * 7.5; h = HF[ys, xs].ravel(); fl = AF[ys, xs].ravel(); gy, gx = np.gradient(HF, 7.5); sl = np.hypot(gx, gy)[ys, xs].ravel(); D = np.hypot(X, Y - 420); az = np.degrees(np.arctan2(X, Y - 420)); ok = (h > 130) & (h < 640) & (fl > 2.7) & (sl > .8) & (D < 4600) & (D > 600) & (np.abs(az) < 40); X, Y, h, D, az, fl = X[ok], Y[ok], h[ok], D[ok], az[ok], fl[ok]; out = []; got = []; room = {0: 3, 1: 2, 2: 2}; kind = np.where((az > -31) & (az < -12) & (D < 2900) & (X < -450), 0, np.where((az > 6) & (az < 16.5) & (D < 2900), 1, 2)); score = h * (fl - 2.2) / D ** .8
    for i in np.concatenate([np.nonzero(kind == b)[0][np.argsort(-score[kind == b])[:1500]] for b in (0, 1, 2)]):
        b = int(kind[i])
        if room[b] <= 0 or any(math.hypot(X[i] - q[0], Y[i] - q[1]) < 300 for q in got): continue
        p = np.array([X[i], Y[i]]); L = []
        for _ in range(420):
            e = 5.; z = float(height(p[0], p[1], False)); d = np.array([float(height(p[0] + e, p[1], False)) - float(height(p[0] - e, p[1], False)), float(height(p[0], p[1] + e, False)) - float(height(p[0], p[1] - e, False))]); n = np.linalg.norm(d) + 1e-9; L.append((*p, z)); p = p - d / n * 4.
            if z < 14: break
        L = np.array(L)
        if L[0, 2] - L[-1, 2] > 110: got.append((X[i], Y[i])); out.append(L); room[b] -= 1
    n = max(map(len, out)); return [np.stack([np.r_[q, np.repeat(q[-1:], n - len(q), 0)] for q in out]), np.array([len(q) for q in out])]
def falls():
    m, g, o = mat("fall"); u = g.xyz(g.attr("st", "GEOMETRY", "Vector")); tv = g.n("ShaderNodeValue"); CLOCK.append(tv.outputs[0]); k = g.noise(g.vec(g.m("MULTIPLY", u[0], 5.), g.m("ADD", g.m("MULTIPLY", u[1], .035), g.m("MULTIPLY", tv.outputs[0], .5)), 0.), 1.6, 5., .62); al = g.m("MULTIPLY", g.ramp(k, .30, .58), g.ramp(g.m("ABSOLUTE", u[0]), 1., .45)); b = g.n("ShaderNodeMixShader", i={0: .45, 1: g.n("ShaderNodeBsdfDiffuse", i={0: (.86, .88, .9, 1)}).outputs[0], 2: g.n("ShaderNodeBsdfTranslucent", i={0: (.86, .88, .9, 1)}).outputs[0]}); air(g, bounce(g, b.outputs[0], (.86, .88, .9)), HOME, o, al)
    Q, N = kept("falls", fall_points, LAND_SRC + FALL_SRC); say("waterfalls", len(Q), [tuple(int(v) for v in q[0]) for q in Q])
    for q, n in zip(Q, N):
        q = q[:n]; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; d = np.gradient(q[:, :2], axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9; sd = np.c_[-d[:, 1], d[:, 0]]; w = 3.6 + 6.5 * (s / s[-1]) ** .7; V, U = [], []
        for e in (-1, -.33, .33, 1): p = q.copy(); p[:, :2] += sd * (w * e)[:, None] - d * 0; p[:, 2] = height(p[:, 0], p[:, 1], False) + 1.4 + 1.2 * (1 - e * e); V.append(p); U.append(np.c_[np.full(n, e), s, 0 * s])
        V, U = np.stack(V, 1).reshape(-1, 3), np.stack(U, 1).reshape(-1, 3); i = (np.arange(n - 1)[:, None] * 4 + np.arange(3)).ravel(); mesh("fall", V, np.stack([i, i + 1, i + 5, i + 4], 1), (m,), dict(st=U)); FOOT.append((q[-1], s[-1]))
FOOT = []; FALL_SRC = open(ROOT + "u_land.py").read().split("def fall_points")[1].split("def falls")[0]
land(); "falls" in OFF or falls()
