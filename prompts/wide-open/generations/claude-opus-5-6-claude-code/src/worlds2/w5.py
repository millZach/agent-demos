"""World 5: terraces in the clouds."""
import math
import numpy as np
import bpy
from kit import *
import things
from glide import glide
from things import box

EYE, GATE, STEP = 2.9, (0.0, 13.3, 1.30), .95
FOLK = ((2.60, 11.35), (-2.55, 10.95), (-3.60, 11.75), (3.60, 10.65))        # where they stand; the grass in front of them stays low
DECK = -.42                                                 # top of the two jetties they stand on (builder's numbers), so that their faces are near the height of our eyes


def ground(x, y):
    """A bowl of terraces that steps down ahead of us into the clouds and climbs up again beyond them."""
    x, y = np.asarray(x, float), np.asarray(y, float); m = 5 * np.sin(y / 27 + .3) * ss(12, 70, y); d = x - m; a = np.abs(d)
    h = -.155 * np.maximum(y, -20) * ss(140, 60, y) + -10.5 * ss(60, 140, y)
    side = np.where(d < 0, .40, .30) * np.maximum(a - 3.5, 0) * (1 - .15 * ss(20, 90, a)); h = h + side * ss(420, 90, y) - np.where(d < 0, .05, .04) * a * 0
    h = h + fbm2(x, y, 24, 13, 3) * 2.6 * ss(6, 40, np.hypot(x, y * .7)) + fbm2(x, y, 9, 17, 2) * .55 * ss(4, 20, np.hypot(x, y - 8)); return h + .45


def peaks(x, y):
    """The mountains that stand in the cloud: long ridges with side valleys, not cones."""
    x, y = np.asarray(x, float), np.asarray(y, float); h = np.full(x.shape, -60.0); wx, wy = 26 * fbm2(x, y, 90, 71, 3), 26 * fbm2(x, y, 90, 72, 3); rid = 1 - 2 * np.abs(fbm2(x + wx, y + wy, 62, 73, 4))
    for cx, cy, rx, ry, turn, z in ((-205, 225, 105, 55, .6, 66), (-128, 338, 80, 34, .2, 54), (172, 322, 92, 36, -.3, 60), (262, 205, 90, 60, .8, 64), (-46, 262, 26, 17, .4, 31), (58, 226, 21, 15, -.5, 29), (20, 345, 34, 18, .1, 32), (-300, 120, 60, 60, 0, 70)):
        dx, dy = x + wx - cx, y + wy - cy; c, s = math.cos(turn), math.sin(turn); q = np.hypot((dx * c + dy * s) / rx, (dy * c - dx * s) / ry); h = np.maximum(h, -18 + z * (1 - ss(0, 1.25, q)) * (.72 + .42 * rid) + 10 * rid * ss(1.4, .4, q))
    return h


def lines():
    x = np.concatenate([-np.geomspace(330, 24, 62), np.arange(-23.5, 23.6, .42), np.geomspace(24, 330, 62)]); y = np.concatenate([np.linspace(-34, -8, 14), np.arange(-7, 46, .42), np.geomspace(46.5, 392, 92)]); return x, y


def clouds(g, d, sun, scale=1.6, cover=.5, seed=0.0, detail=7, flat=.18, soft=.16):
    """Clouds painted on the sky with light: density at a place, and how much lies between it and the sun. -> (how much cloud, how lit)"""
    p = d / (g.max(d.z, -.02) + flat); p = g.xyz(p.x * scale + seed, p.y * scale, d.z * 1.5); n = g.noise(p, 1.0, detail, .56); s = (unit(sun) * np.array([1, 1, 0]) * .16 * scale).tolist(); n2 = g.noise(p + tuple(s), 1.0, 4, .55)
    a = g.step(cover, cover + soft, n); lit = g.clamp(.62 + (n - n2) * 4.2); return a, lit


def air(g, d, sun):
    """The clear sky behind the clouds."""
    c = g.ramp(g.clamp(d.z), [(0, (.85, .36, .02)), (.06, (.92, .46, .06)), (.13, (.90, .52, .20)), (.20, (.74, .56, .46)), (.29, (.36, .55, .84)), (.48, (.11, .33, .80)), (1, (.04, .18, .62))]); s = g.max(g.dot(d, np.asarray(sun).tolist()), 0.0); return c * .95 + g.scale(g.xyz(1.0, .52, .09), s ** 12 * .32 + s ** 70 * 1.3 + s ** 1200 * 14.0)


def seasky(g, d, sun):
    """The rendered sea of cloud (cloudsea.py) as a sky, clear air above it."""
    import cloudsea
    f = f"{HERE}/worlds2/_data/sea.exr"; c = air(g, d, sun)
    if not os.path.exists(f):
        return c
    i = bpy.data.images.load(f, check_existing=True); i.colorspace_settings.name = "Linear Rec.709"; (o0, o1), (a0, a1) = cloudsea.LON, cloudsea.LAT; lo = g.m("ARCTAN2", d.x, d.y) * (180 / math.pi); la = g.m("ARCSINE", d.z) * (180 / math.pi); u, v = (lo - o0) / (o1 - o0), (la - a0) / (a1 - a0)
    t = g.n("ShaderNodeTexImage", {"Vector": g.xyz(u, v, 0.0)}, image=i, extension="EXTEND")[0]; low = g.mix(lin("#e8c9a4"), c, g.step(-.1, .05, d.z)); t = g.n("ShaderNodeHueSaturation", {"Saturation": 1.28, "Color": t})[0] * (1.20, 1.04, .90); s3 = g.n("ShaderNodeSeparateXYZ", {0: t}); bare = g.step(.55, .86, 1.0 - s3[2] / g.max(s3[0], .02)) * g.step(-2.0, 1.0, la); t = g.mix(t, c, bare * .9); return g.mix(low, t, g.step(0, .06, u) * g.step(1.0, .94, u) * g.step(12.5, 7.5, la))


def mist(g, sh, fin):
    p = g.own(); far = g.length(p * (1, 1, 0)); a = g.step(-9.4, -4.4, p.z + g.noise3(p * (.05, .05, .05), 1.0, 4).x * 11.0); return fin(g.blend(g.clear(), sh, g.max(a, g.step(62.0, 40.0, far))))


def build(q="final"):
    W = World(5, "terraces", (17, 13), (.30, .44, .74), (.92, .50, .13), .0034, start=14, reach=14, most=.90, eye=EYE); r = rng(5)
    W.key(8.5, (1.0, .77, .46), 4); W.key(.7, (.70, .82, 1.0), 90, name="skyfill", way=(-.4, -.6, .8))

    W.dome(lambda g, d: seasky(g, d, W.sun), fill=.75); X, Y = lines(); XX, YY = np.meshgrid(X, Y); H = ground(XX, YY); H = np.where(np.hypot(XX, YY) > 150, -60, H); H[0] = H[-1] = -60; H[:, 0] = H[:, -1] = -60; Hs = H / STEP
    gy, gx = np.gradient(H, Y, X); near = lambda p: np.hypot(p[:, 0], p[:, 1] - 12) < 42

    def sample(A, p):
        i = np.interp(p[:, 0], X, np.arange(len(X))); j = np.interp(p[:, 1], Y, np.arange(len(Y))); i0, j0 = np.minimum(i.astype(int), len(X) - 2), np.minimum(j.astype(int), len(Y) - 2); u, v = i - i0, j - j0
        return (A[j0, i0] * (1 - u) + A[j0, i0 + 1] * u) * (1 - v) + (A[j0 + 1, i0] * (1 - u) + A[j0 + 1, i0 + 1] * u) * v
    W.level = lambda x, y: math.floor(float(sample(Hs, np.array([[x, y]]))[0])) * STEP
    # every step: a flooded floor, its rim and its wall
    fine = [(.42, -1.0 * STEP - .05), (.34, -.80 * STEP), (.30, -.45 * STEP), (.20, -.10 * STEP), (.10, .12), (-.08, .19), (-.26, .17), (-.38, .06), (-.48, -.12)]; rough = [(.46, -STEP - .05), (.24, -.25 * STEP), (.06, .13), (-.30, .10)]
    V, F, A, n = [], [], [], 0; WV, WF, WL, wn = [], [], [], 0; tufts = []; rice = []
    for HH, SP, GX, GY in ((H, STEP, gx, gy),):
        for k in range(int(np.floor(-14 / SP)), int(HH.max() / SP) + 1):
            L = k * SP; p, s = things.contour(X, Y, HH, L)
            if len(s) == 0:
                continue
            g_ = unit(np.stack([sample(GX, p), sample(GY, p)], 1)); wob = fbm(np.c_[p / 1.3, np.full(len(p), k * 7.7)], 5, 2) * .10; ok = near(p[s[:, 0]])
            for prof, w in ((fine, ok), ([(o_ * SP / STEP, z_ * SP / STEP) for o_, z_ in rough], ~ok)):
                if not w.any():
                    continue
                u, inv = np.unique(s[w], return_inverse=True); sg = inv.reshape(-1, 2); P = len(prof); o = np.array(prof); q_ = p[u]; nn = g_[u]; c = np.empty((len(u), P, 3)); c[..., :2] = q_[:, None] - nn[:, None] * (o[None, :, :1] + wob[u][:, None, None]); c[..., 2] = L + o[None, :, 1] + wob[u][:, None] * .5 * (o[:, 1] > 0)
                V.append(c.reshape(-1, 3)); a = np.arange(P - 1)[None]; F.append(np.stack(np.broadcast_arrays(sg[:, :1] * P + a, sg[:, 1:] * P + a, sg[:, 1:] * P + a + 1, sg[:, :1] * P + a + 1), -1).reshape(-1, 4) + n); A.append(np.tile(np.arange(P) / (P - 1), len(u))); n += len(u) * P
                if P > 5:
                    tufts.append(np.c_[q_ + nn * .05, np.full(len(q_), L + .16), nn])
            fp, ft = things.flats(X, Y, HH, L, L + SP * 1.02); fp, ft = things.pick(fp, ft); WV.append(np.c_[fp, np.full(len(fp), L + .055)]); WF.append(ft + wn); WL.append(np.full(len(fp), float(k + 100 * (SP > 1)))); wn += len(fp)
    m, g, fin = W.mat("bund"); p = g.here(); nz = g.normal().z; a = g.noise(p, 2.2, 6, .62); b = g.noise(p, 14.0, 4, .6); bl = g.noise(p * (1, 1, .30), 46.0, 3, .6); soil = g.mix(lin("#4a3322"), lin("#8b6a45"), b); grass = g.mix(lin("#3f6a1e"), lin("#a8b83e"), g.clamp(a * 1.6 - .35)); c = g.mix(soil, grass, g.step(.33, .52, a + nz * .10)) * g.lin(.25, .75, bl, .55, 1.40); fr_ = g.step(70.0, 150.0, g.length(g.own() * (1, 1, 0))); c = g.mix(c, g.mix(lin("#24481f"), lin("#5f8a35"), g.step(.40, .62, g.noise(g.own(), .09, 6))), fr_); mist(g, g.blend(g.pbr(c, .85, normal=g.bump(b * .8 + a + bl * .5, .9, .07), Sheen_Weight=.3, Sheen_Tint=(1, .95, .6)), g.through(c * 1.3), .25), fin)
    W.add(mesh(W.id + "_bunds", np.concatenate(V), np.concatenate(F), m, attrs=dict(w=np.concatenate(A))))
    # the far mountains: one smooth skin, their terraces painted on as lines of water along the heights
    mx, my = np.arange(-340, 341, 2.2), np.arange(96, 398, 2.2); MX, MY = np.meshgrid(mx, my); MZ = peaks(MX, MY) + 1.6 * fbm2(MX, MY, 9, 91, 3); MZ[np.hypot(MX, MY) > 402] = -30
    m, g, fin = W.mat("mountain"); p = g.own(); z = p.z + g.noise3(p, .05, 4).x * 7.0; st = g.fract(z / 3.2); nz = g.normal().z; line = g.step(.62, .74, st) * g.step(1.0, .94, st) * g.step(.45, .62, g.noise(p, .022, 3)) * g.step(.50, .80, nz) * g.step(34.0, 18.0, p.z); wood = g.noise(p, .16, 7, .65); c = g.mix(lin("#143d2c"), lin("#5f9a3c"), g.step(.38, .66, wood)); c = g.mix(c, lin("#6f7488"), g.step(.46, .28, nz) * .7); sh = g.plus(g.pbr(c, .95, g.bump(wood, 1.0, 3.0), Specular_IOR_Level=0.0), g.glow(g.scale(g.xyz(1.0, .74, .38), line * .9), 1.0)); mist(g, sh, fin); W.add(mesh(W.id + "_mountains", np.stack([MX, MY, MZ], -1).reshape(-1, 3), grid_faces(len(my), len(mx)), m))
    _trees(W, r, sample, Hs, (mx, my, MZ))
    m, g, fin = W.mat("water"); p = g.here(); lv = g.attr("lev"); rn = g.white(g.xyz(lv, 1.0, 2.0))[0]; puff = g.step(.48, .62, g.noise(p * (1, 1, 0) + (0, 0, 3), .16, 2)); rip = g.noise(g.xyz(p.x * 5.0, p.y * 9.0, g.time() * .8), 1.0, 3, .55); nrm = g.bump(rip, .10, g.mixf(.010, .05, puff))
    mud = g.mix(lin("#3b2a1a"), lin("#4d5a24"), g.step(.45, .6, g.noise(p, .7, 5))); fr = g.fres(1.42, nrm); mist(g, g.blend(g.pbr(mud, .6), g.gloss((1, 1, 1), .015, nrm), g.clamp(fr * 1.8 + .24)), fin)
    W.add(mesh(W.id + "_water", np.concatenate(WV), np.concatenate(WF), m, attrs=dict(lev=np.concatenate(WL)), smooth=False))

    # grass on the rims, young rice in some of the fields
    gm, g, fin = W.mat("grass"); t, rr = g.attr("t"), g.attr("r"); a = g.attr("col", 0, True); c = g.mix(a * .45, a, g.step(0, .7, t)); c = g.mix(c, g.mix(a, lin("#fff3b8"), .5), gust(g) ** 3.0 * g.step(.3, .9, t) * .5); c = c * (.75 + .5 * rr); fin(g.blend(g.pbr(c, .42, Sheen_Weight=.15), g.through(c * 1.7), .56))
    for i in range(3):
        v, f, u, a = things.tuft(20 + i, 22, .34, .13, 4, .006, .7); W.part(mesh(f"{W.id}_tuft{i}", v, f, gm, u, a), "tufts")
        v, f, u, a = things.tuft(30 + i, 9, .46, .035, 4, .006, .45); W.part(mesh(f"{W.id}_rice{i}", v, f, gm, u, a), "rice")
    T = np.concatenate(tufts); T = np.concatenate([np.repeat(T, 3, 0), np.repeat(T[np.hypot(T[:, 0], T[:, 1] - 6) < 16], 4, 0)]); Tw = T.copy(); T = T[r.random(len(T)) < ss(44, 6, np.hypot(T[:, 0], T[:, 1] - 8)) * 1.0 + .14]; Tw = Tw[r.random(len(Tw)) < ss(52, 14, np.hypot(Tw[:, 0], Tw[:, 1] - 10)) * .85]; m_ = len(T); n = m_ + len(Tw); pz = T[:, :3] + np.c_[T[:, 3:] * r.uniform(-.42, .30, m_)[:, None] + r.uniform(-.2, .2, (m_, 2)), np.zeros(m_)]; pz[:, 2] -= .05
    q_ = r.random(len(Tw)); pz = np.concatenate([pz, Tw[:, :3] + np.c_[-Tw[:, 3:] * (.24 + .16 * q_)[:, None] + r.uniform(-.1, .1, (len(Tw), 2)), -.18 - .70 * STEP * q_]]); dist = np.hypot(pz[:, 0], pz[:, 1]); turf = np.ones(n)
    for fx, fy in FOLK: turf = np.where((np.abs(pz[:, 0] - fx * (pz[:, 1] / fy).clip(0, 1)) < .75) & (pz[:, 1] > fy - 4.5) & (pz[:, 1] < fy + .7), .34, turf)
    GR = np.array([lin("#6f9a2a"), lin("#a4bd3c"), lin("#d0c552"), lin("#4f8427")]); W.scatter("tufts", bpy.data.collections[W.id + "_tufts"], pz, qaxis((0, 0, 1), r.uniform(0, 6.28, n)), r.uniform(.6, 1.5, n) * np.interp(dist, [16, 45], [1, 2.1]) * np.where(np.arange(n) < m_, 1, .62) * turf, r.integers(0, 3, n), GR[r.integers(0, 4, n)], sway=((1, .3, 0), .16, 4.0, -(pz[:, 0] * .7 + pz[:, 1] * .6) / 8 + r.normal(0, .04, n)))
    # short dense turf that hugs the banks close to the way, so that no bare smooth earth shows
    B = np.concatenate(tufts); B = B[np.hypot(B[:, 0], B[:, 1] - 7) < 13]; B = np.repeat(B, 48, 0); n = len(B); o = np.where(r.random(n) < .45, r.uniform(-.47, -.20, n), r.uniform(-.44, .32, n)); B[:, :2] += r.uniform(-.16, .16, (n, 2)) - B[:, 3:] * (o + .05)[:, None]; B[:, 2] += np.interp(o, [-.48, -.38, -.26, -.08, .10, .20, .30, .34], [-.12, .06, .17, .19, .12, -.095, -.43, -.76]) - .16 - .012
    W.scatter("turf", bpy.data.collections[W.id + "_tufts"], B[:, :3], qmul(qaxis((0, 0, 1), r.uniform(0, 6.28, n)), qaxis((1, 0, 0), r.normal(0, .35, n))), r.uniform(.20, .50, n), r.integers(0, 3, n), GR[r.integers(0, 4, n)] * r.uniform(.75, 1.35, (n, 1)), sway=((1, .3, 0), .10, 4.0, -(B[:, 0] * .7 + B[:, 1] * .6) / 8 + r.normal(0, .04, n))); print("turf", n)
    a, b = np.meshgrid(np.arange(-26, 26, .30), np.arange(1, 44, .22)); a, b = a.ravel() + r.normal(0, .025, a.size), b.ravel() + r.normal(0, .025, a.size); pl = np.c_[a, b]; hs = sample(Hs, pl); k = np.floor(hs); fr = hs - k; gs = np.hypot(sample(gx, pl), sample(gy, pl)); pick = (np.isin((k * 7919).astype(int) % 5, (1, 3))) & (fr * STEP / np.maximum(gs, .05) > .75) & ((1 - fr) * STEP / np.maximum(gs, .05) > .8) & (np.hypot(a - GATE[0], b - GATE[1]) > 4) & (np.abs(a) > 1.0)
    pl, k = pl[pick], k[pick]; n = len(pl); W.scatter("rice", bpy.data.collections[W.id + "_rice"], np.c_[pl, k * STEP + .04], qaxis((0, 0, 1), r.uniform(0, 6.28, n)), r.uniform(.8, 1.2, n), r.integers(0, 3, n), np.array([lin("#7fc02c"), lin("#a4d63c"), lin("#d2dc50")])[r.integers(0, 3, n)], sway=((1, .3, 0), .20, 4.0, -(pl[:, 0] * .7 + pl[:, 1] * .6) / 8 + r.normal(0, .025, n)))

    _houses(W, r); _lanterns(W, r); _kites(W, r); _gate(W, r); _jetties(W, r); _greeters(W)
    W.lamp("face", (0, 3.0, EYE + 1.6), 200, (1, .90, .78), 1.6)
    import crowd; crowd.light(W, "warm", (-3.5, 3.5, EYE + .6), 1500, (1, .80, .56), 2.0); crowd.light(W, "cool", (5.0, 4.5, EYE + 3.0), 650, (.72, .84, 1.0), 2.0)
    return W.out(glide(GATE[1], EYE, GATE[2]), views=[((0, .3, EYE), (0, -5, 0)), ((-1.5, 1, EYE + 2), (8, -14, 0)), ((2, 2, EYE + 1), (-22, -8, 0)), ((0, 4, EYE - .4), (0, -6, 0)), ((1, 5, EYE + 3), (14, -16, 0)), ((-1, 6, EYE), (-34, 0, 0)), ((0, 3, EYE + 6), (0, -24, 0)), ((3, 7, EYE + 1), (28, -8, 0))])


def _jetties(W, r):
    """Two small wooden jetties from the banks out over the water, left and right in front of the ring: worn planks, beams, posts."""
    m, g, fin = W.mat("deck"); p = g.own(); rn = g.attr("r"); q = p * (1.3, 15.0, 15.0) + g.xyz(rn * 37.0, 0.0, rn * 11.0); gr = g.noise(q, 1.0, 5, .62); c = g.mix(lin("#59422d"), lin("#c2a27a"), g.clamp(gr * .75 + rn * .45 - .10)); c = g.mix(c, lin("#8d8674"), g.step(.45, .72, g.noise(g.here(), 1.1, 4)) * .45); fin(g.pbr(c, .62, g.bump(gr, .55, .012)))
    P = []
    for sd in (-1, 1):
        for y in np.arange(9.95, 12.45, .232):
            l = 2.95 + r.uniform(-.10, .14); v, f = box((sd * (1.72 + 2.95 / 2 + r.uniform(-.03, .03)), y, DECK - .028 + r.uniform(-.006, .006)), (l, .212 + r.uniform(-.012, .006), .056))[:2]; P.append((v, f, None, dict(r=np.full(len(v), r.random()))))
        for x in (1.95, 3.15, 4.35):
            v, f = box((sd * x, 11.18, DECK - .115), (.11, 2.62, .12))[:2]; P.append((v, f, None, dict(r=np.full(len(v), .15))))
            for y in (10.05, 12.25):
                up = .55 if x < 2 and y > 12 else -.06; v, f, _ = tube([(sd * x, y, -2.6), (sd * x + r.uniform(-.03, .03), y, DECK + up)], [.085, .070], 12, cap=True); P.append((v, f, None, dict(r=np.full(len(v), .3))))
    W.add(mesh(W.id + "_jetties", *join(P)[:2], m, attrs=join(P)[3], smooth=False))


def _greeters(W):
    import crowd
    A = dict(tone=(.58, .36, .23), hair=(.02, .012, .008)); W.greet = []; P = FOLK
    W.greet += crowd.add(W, "father", (*P[0], DECK), 163, "lift", 1.08, cloth=((.05, .20, .42), (.95, .80, .45)), seed=1, best=.40, skirt=.1, curly=.1, child=dict(kind="jump", size=.52, cloth=((.92, .16, .06), (1, .80, .30)), seed=2, curly=.6, **A), **A)
    W.greet += crowd.add(W, "mother", (*P[1], DECK), 197, "jump", 1.04, cloth=((.95, .42, .05), (1, .92, .70)), seed=3, best=.50, skirt=1.0, curly=.3, tone=(.50, .29, .18))
    W.greet += crowd.add(W, "girl", (*P[2], DECK), 194, "wave", .70, cloth=((.10, .48, .30), (1, .85, .35)), seed=4, best=.36, curly=.8, **A)
    W.greet += crowd.add(W, "boy", (*P[3], DECK), 156, "jump", .66, cloth=((.75, .10, .16), (.98, .86, .55)), seed=5, best=.58, hops=2, skirt=.2, curly=.5, tone=(.42, .24, .15))


def _trees(W, r, sample, Hs, mt):
    """Woods: single trees and small groves on the terraces, forest on the far mountains."""
    m, g, fin = W.mat("leaf"); t, rr, sh = g.attr("t"), g.attr("r"), g.attr("shaft"); a = g.attr("col", 0, True); c = g.mix(a * .40, a, g.step(.1, .8, t)) * (.7 + .6 * rr); c = g.mix(c, lin("#4a3626"), sh); mist_ = fin
    fin(g.blend(g.pbr(c, .55, Sheen_Weight=.1), g.through(c * 1.6), .50 * (1.0 - sh)))
    for i, k in enumerate(("pads", "round", "pads", "round")):
        v, f, u, at = things.tree(200 + i, k, (15, 18, 12, 15)[i], 95); W.part(mesh(f"{W.id}_tree{i}", v, f, m, u, at), "trees")
        v, f, u, at = things.tree(210 + i, k, 9, 26); v = v * [1.3, 1.3, 1]; W.part(mesh(f"{W.id}_far{i}", v, f, m, u, at), "fartrees")
    n = 5200; x, y = r.uniform(-95, 95, n), r.uniform(9, 138, n); k = (fbm2(x, y, 15, 88, 3) + r.normal(0, .05, n) > .13) & (np.abs(x) > 7.5 + .10 * y); hx = np.array([(-12.2, 22.5), (-22, 36), (11.5, 27), (24, 44), (-31, 52)])
    k &= np.min([np.hypot(x - a, y - b) for a, b in hx], 0) > 5.5; k &= np.hypot(x, y) > 12; x, y = x[k], y[k]; p = np.c_[x, y]; z = np.floor(sample(Hs, p)) * STEP; k = z > -8.5; x, y, z = x[k], y[k], z[k]; n = len(x); G_ = np.array([lin("#3f7a2c"), lin("#6f9e34"), lin("#a3b23c"), lin("#2f6a44"), lin("#e0934a"), lin("#f2b6c4")]); c = G_[r.choice(6, n, p=[.28, .27, .18, .15, .05, .07])]; s = r.uniform(2.6, 5.4, n) * np.interp(np.hypot(x, y), [15, 70], [.8, 1.25])
    W.scatter("trees", bpy.data.collections[W.id + "_trees"], np.c_[x, y, z - .05], qaxis((0, 0, 1), r.uniform(0, 6.28, n)), s, r.integers(0, 4, n), c, sway=((1, .3, 0), .022, 4.0, -(x * .7 + y * .6) / 30 + r.normal(0, .05, n))); near_ = n
    mx, my, MZ = mt; n = 26000; i, j = r.uniform(0, len(mx) - 1.01, n), r.uniform(0, len(my) - 1.01, n); a, b = i.astype(int), j.astype(int); z = MZ[b, a] * (1 - (i - a)) * (1 - (j - b)) + MZ[b, a + 1] * (i - a) * (1 - (j - b)) + MZ[b + 1, a] * (1 - (i - a)) * (j - b) + MZ[b + 1, a + 1] * (i - a) * (j - b); st = np.maximum(np.abs(MZ[b, a + 1] - MZ[b, a]), np.abs(MZ[b + 1, a] - MZ[b, a])) / 2.2; x, y = mx[0] + i * 2.2, my[0] + j * 2.2
    k = (z > -8) & (st < 2.4) & (fbm2(x, y, 34, 89, 3) + r.normal(0, .06, n) > -.10) & (np.hypot(x, y) < 396); x, y, z = x[k], y[k], z[k]; n = len(x); W.scatter("forest", bpy.data.collections[W.id + "_fartrees"], np.c_[x, y, z - .4], qaxis((0, 0, 1), r.uniform(0, 6.28, n)), r.uniform(4.5, 8.5, n), r.integers(0, 4, n), G_[r.choice(4, n)] * .85); print(f"trees {near_} + {n}")


def _houses(W, r):
    wood, g, fin = W.mat("wood"); p = g.own(); a = g.noise(p * (1.2, 1.2, 14), 2.0, 6, .6); mo = g.step(.50, .70, g.noise(g.here(), 1.3, 5)) * g.step(1.5, .2, p.z); c = g.mix(lin("#3b2c20"), lin("#a08a70"), a); c = g.mix(c, lin("#7a5232"), g.step(.45, .65, g.noise(g.here(), .7, 3)) * .5); c = g.mix(c, lin("#6f8436"), mo * .7); fin(g.pbr(c, .74, g.bump(a, .6, .02)))
    roof, g, fin = W.mat("roof"); u = g.uv(); row = g.m("FLOOR", u.y * 5.6); cell = g.xyz(g.m("FLOOR", u.x * 6.8 + row * .5), row, 0.0); rn = g.white(cell)[0]; e = g.abs(g.fract(u.x * 6.8 + row * .5) - .5); mo = g.step(.52, .70, g.noise(g.here(), 1.6, 5)); fin(g.pbr(g.mix(g.mix(lin("#1f5a63"), lin("#3f8f8c"), rn * .6 + .2), lin("#8a9a3a"), mo * .35), .30, g.bump(g.step(.5, .30, e) + g.fract(u.y * 5.6) * -.7 + rn * .15, .8, .035)))
    thatch, g, fin = W.mat("thatch"); u = g.uv(); fb = g.noise(g.xyz(u.x * 34.0, u.y * 2.6, 0.0), 1.0, 5, .65); big = g.noise(g.here(), .8, 4); lay_ = g.fract(u.y * 1.9 + big * .5); c = g.mix(lin("#5a4326"), lin("#d3ab66"), fb) * g.lin(0.0, 1.0, lay_, .68, 1.1); c = g.mix(c, lin("#8f8a78"), g.step(.45, .7, big) * .4); c = g.mix(c, g.mix(lin("#55702a"), lin("#a7b84a"), fb), g.step(.50, .64, g.noise(g.here(), .95, 6)) * .85); fin(g.blend(g.pbr(c, .9, g.bump(fb + lay_ * .5, .9, .07), Sheen_Weight=.4, Sheen_Tint=(1, .9, .6)), g.through(c), .10))
    shake, g, fin = W.mat("shake"); u = g.uv(); row = g.m("FLOOR", u.y * 4.4); col = u.x * 5.2 + g.white(g.xyz(row, 3.0, 0.0))[0]; rn = g.white(g.xyz(g.m("FLOOR", col), row, 1.0))[0]; e = g.abs(g.fract(col) - .5); gr = g.noise(g.xyz(u.x * 40.0, u.y * 3.0, row), 1.0, 4); c = g.mix(lin("#6a4c32"), lin("#b8946a"), g.clamp(rn * .32 + .1 + gr * .55)); c = g.mix(c, lin("#7d9440"), g.step(.52, .68, g.noise(g.here(), 1.2, 6)) * .8); fin(g.pbr(c, .72, g.bump(g.step(.5, .43, e) + g.fract(u.y * 4.4) * -.8 + gr * .2, .9, .05)))
    paper, g, fin = W.mat("paper"); p = g.own(); fib = g.noise(p, 9.0, 5); fin(g.plus(g.pbr(lin("#f3cf90"), .8), g.glow(g.mix((1.0, .34, .02), (1.0, .50, .08), fib), g.lin(.9, 2.6, p.z, 1.0, .40))))
    spots = [(-12.2, 22.5, .55, 1.0), (-22, 36, .3, 1.15), (11.5, 27, -.5, 1.0), (24, 44, -.4, 1.2), (-31, 52, .6, 1.3)]
    lay = [[], [], []]
    for kind in (0, 1, 2):
        two = kind == 1
        ws, ps, l, w, z0, h = [], [], 4.4, 3.4, .55, 2.3
        for sx in (-1, 0, 1):
            for sy in (-1, 1):
                ws.append(box((sx * l / 2, sy * w / 2, (z0 + h) / 2 - .4), (.18, .18, z0 + h + .9)))
        for zz in (z0, z0 + h - .1, z0 + .95):
            for sy in (-1, 1): ws.append(box((0, sy * w / 2, zz), (l + .5, .13, .15)))
            for sx in (-1, 1): ws.append(box((sx * l / 2, 0, zz), (.13, w + .5, .15)))
        ws.append(box((0, 0, z0 - .05), (l + 1.7, w + 1.7, .10)))
        for a in np.linspace(-l / 2 + .25, l / 2 - .25, 9):
            for sy in (-1, 1): ws.append(box((a, sy * (w / 2 - .03), z0 + 1.5), (.045, .05, 1.2)))
        for a in np.linspace(-w / 2 + .25, w / 2 - .25, 7):
            for sx in (-1, 1): ws.append(box((sx * (l / 2 - .03), a, z0 + 1.5), (.05, .045, 1.2)))
        ps.append(box((0, 0, z0 + h / 2), (l - .16, w - .16, h - .1)))
        for a in np.arange(-l / 2 + .10, l / 2, .20):                         # planks under the screens, ends of the rafters under the eaves
            for sy in (-1, 1): ws.append(box((a, sy * (w / 2 + .01), z0 + .46), (.185, .05, .92 + r.uniform(-.02, .02))))
        for a in np.arange(-w / 2 + .10, w / 2, .20):
            for sx in (-1, 1): ws.append(box((sx * (l / 2 + .01), a, z0 + .46), (.05, .185, .92 + r.uniform(-.02, .02))))
        for a in np.linspace(-l / 2 - .7, l / 2 + .7, 15):
            for sy in (-1, 1): ws.append(box((a, sy * (w / 2 + .55), z0 + h + .02 + .10 * (abs(a) / l * 2) ** 3), (.07, 1.1, .09)))
        for a in np.linspace(-l / 2 - .7, l / 2 + .7, 8):                      # the porch rail
            ws.append(box((a, -w / 2 - .78, z0 + .30), (.06, .06, .62)))
        ws.append(box((0, -w / 2 - .78, z0 + .60), (l + 1.5, .07, .07))); rf = [things.leafroof(l + 2.0, w + 2.3, 1.7, z0 + h + .42, .75)]
        if two:
            rf.append(things.leafroof(l * .62, w * .72, 1.25, z0 + h + 2.18, .55)); ps.append(box((0, 0, z0 + h + 1.55), (l * .46, w * .42, .9)))
            for sx in (-1, 1):
                for sy in (-1, 1): ws.append(box((sx * l * .24, sy * w * .22, z0 + h + 1.5), (.12, .12, 1.1)))
        objs = []
        for nm, parts, mm in (("wood", ws, wood), ("paper", ps, paper), ("roof", rf, (thatch, roof, shake)[kind])):
            v, f, u, a = join([(p[0], p[1], p[2], {}) for p in parts]); objs.append(mesh(f"{W.id}_house{kind}_{nm}", v, f, mm, u, smooth=nm == "roof"))
        lay[kind] = objs
    for i, (x, y, a, s) in enumerate(spots):
        for o in lay[(1, 0, 2, 1, 0)[i]]:
            c = bpy.data.objects.new(f"{o.name}_{i}", o.data); c.location = (x, y, W.level(x, y) + .1); c.rotation_euler = (0, 0, a); c.scale = (s, s, s); W.add(c)


def _lanterns(W, r):
    m, g, fin = W.mat("lantern"); u = g.uv(); a = g.attr("col", 0, True); rib = g.abs(g.fract(u.x * 12.0) - .5) * 2.0; hot = g.step(1.0, .05, u.y); c = g.mix(a, (1.0, .50, .04), hot * .5); fin(g.plus(g.pbr(c * .8, .7), g.glow(c, g.mixf(.16, .85, hot) * g.step(0, .16, rib))))
    prof = np.array([(.10, 0), (.19, .03), (.27, .12), (.31, .25), (.30, .38), (.23, .50), (.12, .57), (.11, .60)]); v, f, u = lathe(prof, 48); w = np.arctan2(v[:, 1], v[:, 0]); v[:, :2] *= (1 - .10 * np.abs(np.cos(w * 6)) ** .6)[:, None]; lan = mesh(W.id + "_lan", v, f, m, u); W.part(lan, "lan")
    n = 150; y = r.uniform(8, 150, n); x = np.sign(r.normal(0, 1, n)) * (3.2 + r.gamma(1.5, 4.0, n) + .12 * y); z = np.maximum(ground(x, y), -9) + r.uniform(1.2, 10, n) + .02 * y; c = np.array([lin("#ff5a00"), lin("#ff7e08"), lin("#e83a10"), lin("#ffa012")])[r.integers(0, 4, n)]
    W.scatter("lanterns", bpy.data.collections[W.id + "_lan"], np.c_[x, y, z], qaxis((.3, 1, 0), r.normal(0, .12, n)), r.uniform(1.0, 1.7, n), None, c, sway=((1, .4, 0), .10, 4.0, r.random(n)), bob=((0, 0, .16), 4.0, r.random(n)))


def _kites(W, r):
    m, g, fin = W.mat("kite"); u = g.uv(); a = g.attr("col", 0, True); d = g.length((u - (.5, .55, 0)) * (1.6, 1.0, 0)); c = g.ramp(g.fract(d * 3.1 + g.rand() * .3), [(0, (1, 1, 1)), (.3, (1, 1, 1)), (.36, (.75, .2, .12)), (.62, (.85, .3, .1)), (.68, (1, .8, .4)), (1, (1, .9, .7))]); c = g.mix(c, a, .62, "MULTIPLY"); fin(g.blend(g.pbr(c, .6), g.through(c * 1.3), .6))
    # a moth-shaped sail with two long ribbons
    U, V = np.meshgrid(np.linspace(-1, 1, 25), np.linspace(0, 1, 15), indexing="ij"); s = np.abs(U); wx = U * (1.0 + .25 * np.sin(V * math.pi)); top, bot = .62 + .28 * s ** .8 - .55 * s ** 4, -.35 * (1 - s) ** .7 - .25 * np.sin(s * math.pi) - .05; vz = bot + (top - bot) * V; P = np.stack([wx, -.22 * (1 - s ** 2) * np.sin(V * math.pi) + .25 * s ** 2, vz], -1); parts = [(P.reshape(-1, 3), grid_faces(25, 15), np.stack([U * .5 + .5, V], -1).reshape(-1, 2), {})]
    for sd in (-1, 1):
        t = np.linspace(0, 1, 40); q = np.stack([sd * (.25 + .35 * t) + .16 * np.sin(t * 13 + sd), .5 * t + .22 * np.sin(t * 9), -.35 - 3.0 * t], 1); wv = np.stack([.07 * np.cos(t * 6), .07 * np.sin(t * 6), 0 * t], 1); parts.append((np.stack([q - wv, q + wv], 1).reshape(-1, 3), grid_faces(40, 2), np.stack([np.tile([.3, .7], 40), np.repeat(t, 2) * 3], 1), {}))
    v, f, u, _ = join(parts); W.part(mesh(W.id + "_kite0", v, f, m, u), "kite"); p = np.array([(-7.5, 27, 11), (-1.5, 36, 14), (-15, 40, 15), (17, 46, 17), (-4, 54, 18), (28, 62, 21), (-26, 60, 22), (6, 76, 24), (6.5, 20, 9.0)], float); n = len(p); c = np.array([lin("#ff4a3a"), lin("#2f8fe0"), lin("#ffb52e"), lin("#e0407a"), lin("#23b08a"), lin("#ff7a2a"), lin("#7a4fd0"), lin("#ffd23a"), lin("#ff5a4a")])
    W.scatter("kites", bpy.data.collections[W.id + "_kite"], p, qmul(qaxis((0, 0, 1), r.normal(0, .4, n)), qaxis((1, 0, 0), np.full(n, -.35))), r.uniform(1.2, 1.9, n), None, c, sway=((0, 1, .3), .22, 4.0, r.random(n)), bob=((.5, 0, .35), 8.0, r.random(n)))


def _gate(W, r):
    """A ring of water standing up out of the pool."""
    gx, gy, gz = GATE; R = 2.05; v, f, u = disc(R + .1, 24, 96); m, g, fin = W.mat("film", air=False); T = g.time(); p = g.own(); d = g.length(p * (1, 0, 1)) * (1 / (R + .1)); rip = g.noise(g.xyz(p.x, p.z, T * 1.2) * 1.4, 1.0, 3) + g.sin(d * 26.0 - T * (2 * math.pi / clock.MUSIC)) * .05; nrm = g.bump(rip, .35, .10)
    import greet                                            # a skin of water fills the ring; in its middle a hole opens, with a thick wet lip that trembles, until only the ring is left
    a, b = way.ENTER[5], way.ENTER[6]; k = g.clamp((T * 60.0 - (a - 12.0)) / (b - 11.0 - (a - 12.0))); k = k * k * k * (k * (k * 6.0 - 15.0) + 10.0); wv = g.m("ARCTAN2", p.z, p.x); lip = g.noise(g.xyz(g.cos(wv) * 1.1, g.sin(wv) * 1.1, T * .9), 1.0, 2) - .5
    e = d - (.17 + .97 * k) - lip * .20 * g.step(0.0, .25, k) * (1.0 - k * .7); wide = .030 + .035 * g.step(1.0, .2, k); ridge = g.step(wide * 2.2, 0.0, g.abs(e - wide)); nl = g.bump(rip * .4 + ridge * .8, 1.0, .10)
    skin = g.blend(g.clear((.86, .97, .97)), g.gloss((1, 1, 1), .02, nl), g.clamp(g.fres(1.33, nl) * 1.5 + .05 + ridge * .22)); skin = g.blend(skin, g.pbr((.95, .98, 1), .35), g.step(.60, .74, g.noise(g.xyz(g.cos(wv) * 5.0, g.sin(wv) * 5.0, d * 6.0 - T * 1.2), 1.0, 5, .6)) * .20 * g.step(.25, .9, d))
    fin(g.blend(W.portal(g), skin, g.step(-.004, .004, e))); o = W.add(mesh(W.id + "_gate", v, f, m)); o.location = GATE; W.gates.append(o)
    wm, g, fin = W.mat("splash", air=False); p = g.own(); T = g.time(); w = g.m("ARCTAN2", p.z, p.x); fl = g.noise(g.xyz(w * 2.2 + T * 1.6, g.length(p * (1, 0, 1)) * 5.0, p.y * 4.0), 1.6, 6, .6); nrm = g.bump(fl, .5, .06); foam = g.step(.56, .70, fl); fin(g.blend(g.n("ShaderNodeBsdfGlass", {"Color": (.96, 1, 1), "Roughness": .01, "IOR": 1.33, "Normal": nrm})[0], g.blend(g.pbr((.95, .97, 1), .5), g.through((.9, .97, 1)), .5), foam * .55))
    w = np.linspace(0, 2 * math.pi, 220, endpoint=False); e = np.arange(26) * 2 * math.pi / 26; Wg, E = np.meshgrid(w, e, indexing="ij"); pp = np.stack([np.cos(Wg) * 1.6, np.sin(Wg) * 1.6, np.cos(E) * .6 + Wg * 0], -1).reshape(-1, 3); nn = fbm(pp * 1.5, 8, 3).reshape(Wg.shape); n2 = fbm(np.stack([np.cos(Wg) * 6, np.sin(Wg) * 6, np.sin(E) * 1.2], -1).reshape(-1, 3), 9, 3).reshape(Wg.shape); rr = .27 * (1 + .5 * nn + .5 * n2) * (1 + .10 * np.sin(3 * Wg + 1) + .08 * np.sin(7 * Wg)); rad = R + .18 + np.cos(E) * rr * 1.1; y = np.sin(E) * rr * .9
    W.add(mesh(W.id + "_waterring", np.stack([gx + np.cos(Wg) * rad, gy + y, gz + np.sin(Wg) * rad], -1).reshape(-1, 3), np.concatenate([grid_faces(220, 26, True), np.stack([219 * 26 + np.arange(26), 219 * 26 + (np.arange(26) + 1) % 26, (np.arange(26) + 1) % 26, np.arange(26)], 1)]), wm)); W.c.objects[W.id + "_waterring"].data.transform(mathutils.Matrix.Translation((-gx, -gy, -gz))); W.water = W.c.objects[W.id + "_waterring"]; W.water.location = GATE
    v, f, u = lathe([(1e-4, -1), (.38, -.92), (.71, -.71), (.92, -.38), (1, 0), (.92, .38), (.71, .71), (.38, .92), (1e-4, 1)], 12); dm, g, fin = W.mat("drops", air=False); fin(g.blend(g.n("ShaderNodeBsdfGlass", {"Color": (1, 1, 1), "Roughness": 0.0, "IOR": 1.33})[0], g.clear(), g.path("Is Shadow Ray") * .9)); W.part(mesh(W.id + "_drop", v, f, dm), "drop"); n = 520; a = r.uniform(0, 6.283, n); o = np.abs(r.normal(0, .5, n)) + .28; p = np.c_[gx + np.cos(a) * (R + o), gy + r.normal(0, .35, n), gz + np.sin(a) * (R + o)]; k = p[:, 2] > W.level(gx, gy) + .1; p, a = p[k], a[k]; n = len(p)
    W.scatter("drops", bpy.data.collections[W.id + "_drop"], p, qaxis((0, 1, 0), -a), np.repeat(r.gamma(2, .011, n)[:, None], 3, 1) * [1.25, 1, 1] + .006, None, None, bob=(np.c_[np.cos(a), 0 * a, np.sin(a)] * .22, 2.0, r.random(n)))


def animate(h, f0, f1):
    """The people, and the ring of water that turns. (The skin of water in the ring parts by itself, in its material.)"""
    import crowd
    crowd.keys(h["W"], f0, f1); f = np.arange(f0 - 1, f1 + 2); w = 2 * math.pi * f / 60 / (8 * clock.MUSIC); look.keys(h["W"].water, "rotation_euler", f0 - 1, np.c_[0 * w, w, 0 * w])


VIEWS = dict(a=((0, 0, 2.9), (0, 13, 2.0), 70), b=((0, 6, 2.3), (0, 13, 1.7), 70), c=((-3, 1, 9), (0, 30, -4), 70), d=((2, 4, 4), (-14, 22, 3), 60), g=((.9, 6.4, 2.0), (3.0, 11, .6), 36), h=((-.8, 6, 2.0), (-3.0, 11, .2), 40))
