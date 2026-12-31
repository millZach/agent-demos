"""A climbing plant in an old glasshouse: heavy flower bowed to the screen, two leaves pulled up like shoulders, tendrils on the keys. Everything is made here."""
from wallb.kit import *


def frame_of(f, up=(0, 0, 1)):
    """columns: right, up, forward"""
    f = unit(f)
    r = unit(np.cross(f, up))
    return np.stack([r, np.cross(r, f), f], 1)


def big_leaf(rng, L, w, n=36, m=15, droop=.6, cup=.25, curl=.25, jag=.07):
    """heart shaped leaf along +X from its stalk, face up (+Z): V, F, uv (u along, v -1..1 across)"""
    u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(-1, 1, 2 * m + 1), indexing="ij")
    out = np.interp(u, [0, .04, .12, .25, .42, .62, .8, .93, 1], [.0, .55, .86, 1., .97, .74, .43, .16, .0])
    teeth = 1 + jag * (np.abs(((u * 13) % 1) - .3) - .35) * np.abs(v) ** 4 * 2
    y = v * out * w * L * teeth
    x = u * L - .16 * L * np.abs(v) ** 1.6 * smooth(u, .30, .0)
    droop = droop if abs(droop) > .06 else .06
    a = droop * u ** 1.4                                              # bends down along an arc
    X = L * np.sin(a * 1.15) / (droop * 1.15)
    z = -L * (1 - np.cos(a * 1.15)) / (droop * 1.15)
    ph = rng.uniform(0, 6)
    side = np.abs(v) * out * w * L
    z = z + cup * side - curl * side ** 2 / (w * L) * 1.2 + L * .020 * np.sin(u * 17 + ph + v * 2) * np.abs(v) ** 1.5 + L * .012 * np.sin(u * 40 + 3 * v + ph) * np.abs(v) ** 2
    vein = np.abs(((u - .55 * np.abs(v)) * 7.0) % 1 - .5) * 2             # 1 on side veins
    z = z - L * .006 * np.exp(-((1 - vein) / .16) ** 2) * (np.abs(v) > .04) - L * .010 * np.exp(-(v / .05) ** 2)
    x2 = X * (x / np.maximum(u * L, 1e-6))
    x2 = np.where(u > 0, x2, x)
    return np.stack([x2, y, z], -1).reshape(-1, 3), grid(n, 2 * m + 1), np.stack([u, v * .5 + .5], -1).reshape(-1, 2)


def m_leaf(name, lo, hi, tl, sick=.0):
    g = G(name, rest=True)
    p, uv = g.obj(), g.xyz(g.uv())
    tone = g.attr("tone")
    av = g.m_("ABSOLUTE", g.sub(g.mul(uv[1], 2.), 1.))
    s = g.m_("ABSOLUTE", g.sub(g.m_("FRACT", g.mul(g.sub(uv[0], g.mul(av, .55)), 7.)), .5))
    side = g.rng(s, .44, .495)
    mid = g.rng(av, .055, .015)
    vein = g.m_("MAXIMUM", g.mul(side, g.rng(av, 1., .1)), mid)
    net = g.n("TexVoronoi", dict(feature="DISTANCE_TO_EDGE"), Vector=p, Scale=70.)
    c = g.mix(g.rng(g.noise(p, 5, 4), .3, .7), lo, hi)
    c = g.mix(g.mul(vein, .7), c, (.20, .26, .09))
    old = g.add(g.mul(tone, .75), g.mul(g.sub(g.noise(p, 9, 5, .65), .5), .9))
    edge = g.rng(g.add(g.mul(av, .5), old), .62, .92)
    c = g.mix(edge, c, (.34, .24, .055))
    c = g.mix(g.rng(g.add(g.mul(av, .35), old), .84, .95), c, (.10, .050, .020))
    h = g.add(g.mul(vein, -.8), g.add(g.mul(g.rng(net, 0, .1), .35), g.mul(g.noise(p, 120, 3), .15)))
    b = g.bump(h, .0022, .8)
    a = g.bsdf(Base_Color=c, Roughness=.46, Specular_IOR_Level=.40, Sheen_Weight=.15, Normal=b)
    t = g.n("BsdfTranslucent", Color=g.mix(edge, g.mix(g.mul(vein, .6), tl, (.10, .16, .02)), (.55, .33, .06)), Normal=b)
    return g.out(g.n("MixShader", i0=.45, i1=a, i2=t))


def tendril(p0, pts, tip, coils, r0, rng, n=220):
    """a thread through points; near its middle it winds into a spring that turns round half way"""
    p = curve(np.vstack([[p0], pts, [tip]]), n)
    t, s, u = frames(p)
    x = np.linspace(0, 1, n)
    w = smooth(x, .22, .34) * smooth(x, .80, .66)
    ph = coils * 6.283 * (np.where(x < .5, x, 1 - x) * 2)
    r = r0 * 6.0 * w
    return p + (np.cos(ph) * r)[:, None] * s + (np.sin(ph) * r)[:, None] * u, r0 * np.interp(x, [0, .3, 1], [1.5, 1., .55])


def build(t, q="draft", seed=0):
    rng = np.random.default_rng(300 + seed)
    o = Room("plant", seed)
    DY = 3.0
    # ---- glasshouse: brick foot wall, old painted bars, steamed panes behind and in the roof
    paint = G("old paint")
    p = paint.obj()
    k = paint.rng(paint.noise(p, 13, 6, .7), .55, .62)
    c = paint.mix(k, paint.mix(paint.noise(p, 3, 3), (.36, .40, .34), (.55, .57, .49)), (.10, .065, .038))
    c = paint.mix(paint.mul(paint.rng(paint.noise(p, 2.2, 5, .7), .50, .66), .7), c, (.045, .065, .025))
    paint = paint.out(paint.bsdf(Base_Color=c, Roughness=paint.mix(k, .42, .8), Normal=paint.bump(k, -.0012, 1.)))
    b = Bag()
    xs = np.linspace(-2.02, 2.02, 6)
    ROOF = lambda y: 1.135 - .098 * (y - .06)                          # the roof falls away from us
    for x in xs:
        b.box((x, DY, .06), (.050, .060, 1.52), .008, None, 0, 2, .004, int(x * 9), .1)
        b.box((x, (DY + .06) / 2, ROOF((DY + .06) / 2) - .03), (.045, DY - .06, .055), .008, rot((1, 0, 0), -5.6), 0, 2, .004, int(x * 9), .1)
    for z in (-.68, -.05, .45, .81):
        b.box((0, DY + .004, z), (W - .06, .052, .045 if abs(z) < .6 else .09), .007, None, 0, 2, .004, int(z * 9), .1)
    for y in (.085, .80, 1.55, 2.30):
        b.box((0, y, ROOF(y) - .028), (W - .06, .05, .045), .007, None, 0, 2, .004, int(y * 9), .1)
    for s in (-1, 1):
        for y in (.13, 1.0, 2.0, 2.93):
            b.box((s * (W / 2 - .04), y, (ROOF(y) - .73) / 2), (.06, .055, ROOF(y) + .73), .008, None, 0, 2, .004, int(y * 9), .1)
        for z in (-.68, .05, .70):
            b.box((s * (W / 2 - .038), 1.55, z), (.05, 2.9, .05), .007, None, 0, 2, .004, int(z * 9 + s), .1)
    b.done(o, "bars", paint)
    g = G("steamed glass")                                            # misty light behind, streaks where drops ran down
    p = g.obj()
    x = g.xyz(p)
    run = g.noise(g.comb(g.mul(x[0], 30), g.mul(x[1], 30), g.mul(x[2], 1.1)), 1., 4, .6)
    run = g.mul(g.rng(run, .56, .66), g.rng(g.noise(p, 2.2, 2), .35, .6))
    far = g.noise(g.scale(p, (1, .3, .8)), 1.1, 3, .5)
    c = g.mix(g.rng(far, .36, .62), (.34, .38, .27), (1., .90, .68))
    c = g.mix(g.rng(x[2], .3, -.75), c, g.mix(1., c, (.34, .42, .26), "MULTIPLY"))
    c = g.mix(g.mul(run, .45), c, g.mix(1., c, (.40, .47, .36), "MULTIPLY"))
    c = g.mix(g.rng(g.noise(p, 1.6, 6, .7), .60, .74), c, g.mix(1., c, (.45, .52, .30), "MULTIPLY"))
    e = g.n("Emission", Color=c, Strength=.62)
    m = g.out(g.n("AddShader", i0=e, i1=g.n("BsdfGlossy", Color=(.05, .05, .05), Roughness=.25)))
    m.cycles.emission_sampling = "NONE"
    f = [[0, 1, 2, 3]]
    o.mesh("panes", [(-2.1, DY + .02, -.72), (2.1, DY + .02, -.72), (2.1, DY + .02, .86), (-2.1, DY + .02, .86)], f, m)
    o.mesh("roof panes", [(-2.1, .06, ROOF(.06)), (2.1, .06, ROOF(.06)), (2.1, DY + .02, ROOF(DY)), (-2.1, DY + .02, ROOF(DY))], f, m)
    for s in (-1, 1):
        o.mesh("side panes", [(s * (W / 2 - .012), .06, -.72), (s * (W / 2 - .012), DY, -.72), (s * (W / 2 - .012), DY, ROOF(DY)), (s * (W / 2 - .012), .06, ROOF(.06))], f, m)
    g = G("brick")                                                    # low walls and floor
    p = g.obj()
    x = g.xyz(p)
    br = g.n("TexBrick", dict(offset=.5), out=None, Vector=g.comb(g.add(x[0], x[1]), x[2], 0.), Scale=1., Mortar_Size=.006, Mortar_Smooth=.2, Brick_Width=.21, Row_Height=.068, Color1=(.19, .070, .040), Color2=(.10, .042, .028), Mortar=(.17, .15, .12))
    c = g.mix(g.rng(g.noise(p, 4, 6, .7), .45, .62), br.outputs[0], (.040, .055, .020))
    brick = g.out(g.bsdf(Base_Color=c, Roughness=.75, Normal=g.bump(g.add(g.mul(br.outputs[1], -1.), g.mul(g.noise(p, 40, 4), .4)), .005, .8)))
    b = Bag().box((0, DY + .03, -.96), (W - .02, .14, .47), .01)
    for s in (-1, 1):
        b.box((s * (W / 2 - .035), 1.55, -.96), (.066, 3.0, .47), .01)
    b.box((0, 1.55, -1.172), (W - .02, 3.0, .035), .004)
    b.done(o, "brick", brick)
    # ---- bench
    wood = m_wood("bench", (.075, .052, .034), (.34, .25, .16), .40)
    b = Bag()
    for i in range(4):
        b.box((-.62 + rng.normal(0, .012), 1.10 + i * .178, -.445), (2.30, .168, .036), .005, rot((1, 0, 0), rng.normal(0, .5)), rng.uniform(), 2, .003, i, .05)
    for x in (-1.62, .40):
        for y in (1.10, 1.62):
            b.box((x, y, -.82), (.070, .070, .72), .008, None, rng.uniform(), 2, .006, int(x * 9 + y), .08)
        b.box((x, 1.36, -.52), (.050, .62, .09), .007, None, rng.uniform(), 2, .006, int(x * 5), .08)
    b.box((-.62, 1.10, -.52), (2.0, .034, .085), .007, None, rng.uniform(), 2, .006, 77, .08)
    b.box((-.62, 1.40, -.97), (2.1, .52, .028), .006, None, rng.uniform(), 2, .006, 78, .08)
    b.done(o, "bench", wood)
    # ---- pots
    g = G("terracotta")
    p = g.obj()
    c = g.mix(g.noise(p, 6, 5, .6), (.25, .095, .045), (.42, .19, .10))
    c = g.mix(g.rng(g.noise(p, 9, 6, .7), .52, .66), c, (.50, .45, .38))
    c = g.mix(g.rng(g.noise(p, 5, 5, .7), .58, .68), c, (.050, .070, .022))
    terra = g.out(g.bsdf(Base_Color=c, Roughness=.8, Normal=g.bump(g.noise(p, 110, 4), .0012, .7)))
    soil = m_wood("soil", (.016, .010, .007), (.050, .034, .022), 0)

    def pot(b, s2, c, r, h, R=None, tone=0.):
        t_ = r * .09
        b.lathe([(r * .02, 0), (r * .66, 0), (r * .70, h * .02), (r * .93, h * .76), (r * 1.02, h * .77), (r * 1.06, h * .80), (r * 1.08, h * .97), (r * 1.05, h), (r * 1.0, h), (r * .96, h * .97), (r * .93, h * .80), (r * .90, h * .78)], c, 56, R, tone, .006, c[0] * 9)
        if R is None:
            V, F = ball((c[0], c[1], c[2] + h * .84), 1, 10, 30, (r * .95, r * .95, .02))
            V = V + .010 * np.stack([noise(V, 40, k) for k in range(3)], 1)
            s2.add(V, F, .3)
    b, s2 = Bag(), Bag()
    PX_, PY = 1.02, 1.42
    pot(b, s2, (PX_, PY, -.90), .25, .44)
    b.lathe([(.02, 0), (.27, 0), (.30, .035), (.285, .04), (.25, .014), (.02, .012)], (PX_, PY, -.915), 48)
    for i, (x, y, r, h) in enumerate(((-1.60, 1.56, .085, .15), (-1.40, 1.64, .070, .12), (-1.24, 1.72, .06, .11))):
        pot(b, s2, (x, y, -.427), r, h)
    for i in range(5):                                                # a stack lying on the lower shelf
        R = rot((0, 1, 0), 84)
        pot(b, s2, (-1.35 + i * .065, 1.33, -.86), .095, .16, R)
    b.done(o, "pots", terra)
    s2.done(o, "soil", soil)
    b = Bag()
    b.box((PX_, PY, -1.03), (.62, .52, .22), .008, None, .5, 2, .006, 3, .08)
    b.done(o, "crate", wood)
    # ---- the plant
    stem = np.array([(PX_ - .02, PY, -.56), (PX_ + .07, PY + .01, -.25), (PX_ + .13, PY, .10), (PX_ + .06, PY - .01, .42), (PX_ - .20, PY - .02, .64), (PX_ - .54, PY - .03, .63), (PX_ - .80, PY - .05, .46), (PX_ - .90, PY - .06, .30)])
    sp = curve(stem, 160)
    sr = np.interp(np.linspace(0, 1, 160), [0, .1, .5, .85, 1], [.044, .034, .027, .021, .026]) * (1 + .05 * noise(sp, 20, 1))
    g = G("stem", rest=True)
    p = g.obj()
    c = g.mix(g.rng(g.noise(p, 7, 5, .6), .35, .65), (.055, .095, .020), (.15, .19, .055))
    c = g.mix(g.rng(g.noise(p, 3, 4), .55, .75), c, (.16, .085, .040))
    gs = g.out(g.bsdf(Base_Color=c, Roughness=.5, Subsurface_Weight=.2, Subsurface_Radius=(.01, .012, .003), Normal=g.bump(g.noise(g.scale(p, (1, 1, .12)), 90, 3), .003, .7)))
    b = Bag().tube(sp, sr, 18)
    # flower head
    HC = sp[-1] + np.array([-.055, -.01, -.045])
    HF = unit((-.84, -.28, -.50))
    M = frame_of(HF)
    RD = .185
    lv, dry = Bag(), Bag()
    foot = {}                                                         # bag -> the stalk's end of every leaf

    def put_leaf(bag, base, direction, L, w, up=(0, 0, 1), roll=0., tone=0., **k):
        X = unit(direction)
        Y_ = unit(np.cross(up, X))
        Rm = np.stack([X, Y_, np.cross(X, Y_)], 1) @ rot((1, 0, 0), roll)
        V, F, uv = big_leaf(rng, L, w, **k)
        bag.add(V @ Rm.T + np.asarray(base), F, tone, uv)
        foot.setdefault(id(bag), []).append(np.tile(np.asarray(base, float), (len(V), 1)))

    def stalk(a, c, d, r=.010):
        b.tube(curve([a, c, d], 24), np.linspace(r * 1.25, r * .8, 24), 10)
    i0 = sp[int(160 * .56)]
    for s in (-1, 1):                                                 # the shoulders: stalks rise steeply, the blades fall over them
        a = i0
        k = a + np.array([.05, s * .20, .14])
        e = a + np.array([-.03, s * .30, .17])
        stalk(a, k, e, .013)
        put_leaf(lv, e, (-.28, s * .80, -.12), .56, .46, tone=.10 if s < 0 else .2, droop=1.25, cup=.10, roll=s * -8)
    for frac, d, L, tn, dr in ((.30, (.75, -.55, .10), .40, .35, 1.0), (.36, (-.5, .7, .1), .38, .2, 1.0), (.18, (-.55, -.75, .05), .33, .62, 1.3), (.22, (.6, .7, .1), .36, .3, 1.1), (.72, (.5, -.2, .8), .22, .1, .9), (.80, (.2, .5, .7), .18, .1, .9)):
        a = sp[int(160 * frac)]
        e = a + unit(d) * .16 + (0, 0, .05)
        stalk(a, a + unit(d) * .08 + (0, 0, .045), e, .009)
        put_leaf(lv if tn < .6 else dry, e, d, L, .42, tone=tn, droop=dr)
    # bracts, petals, disc
    pet = Bag()
    for ring, (n, L0, w0, back) in enumerate(((21, .135, .22, .55), (17, .110, .24, .30))):
        for i in range(n):
            a = 6.283 * (i + .5 * ring) / n + rng.normal(0, .06)
            d = M[:, 0] * np.cos(a) + M[:, 1] * np.sin(a)
            put_leaf(lv, HC + d * RD * .90 - HF * .030, d - HF * back, L0 * rng.uniform(.8, 1.2), w0, up=-HF, tone=rng.uniform(0, .3), n=12, m=3, droop=rng.uniform(.3, 1.2), cup=.1, jag=0)
    for ring in range(2):
        n = 26
        for i in range(n):
            if rng.uniform() < .10:
                continue
            a = 6.283 * (i + .5 * ring) / n + rng.normal(0, .05)
            d = M[:, 0] * np.cos(a) + M[:, 1] * np.sin(a)
            put_leaf(pet, HC + d * RD * .95 + HF * .004, d + HF * rng.normal(.10, .28), rng.uniform(.15, .215), rng.uniform(.16, .21), up=HF, roll=rng.normal(0, 24), tone=rng.uniform(0, .8), n=16, m=4, droop=rng.normal(-.1, .7), cup=.35, curl=.1, jag=0)
    g = G("petal", rest=True)
    p, uv = g.obj(), g.xyz(g.uv())
    st = g.noise(g.comb(g.mul(uv[0], 1.2), g.mul(uv[1], 24), g.mul(g.attr("tone"), 9)), 1., 3)
    c = g.mix(g.rng(uv[0], .0, .55), (.52, .17, .006), (.80, .40, .010))
    c = g.mix(g.mul(g.rng(st, .4, .7), .35), c, (.50, .24, .012))
    c = g.mix(g.rng(g.add(g.mul(uv[0], .55), g.add(g.mul(g.attr("tone"), .35), g.mul(g.sub(g.noise(p, 18, 4), .5), .5))), .66, .86), c, (.21, .095, .025))
    bm = g.bump(st, .0015, .7)
    pm = g.out(g.n("MixShader", i0=.5, i1=g.bsdf(Base_Color=c, Roughness=.55, Normal=bm), i2=g.n("BsdfTranslucent", Color=c, Normal=bm)))
    pet.done(o, "petals", pm)
    lm = m_leaf("leaf", (.026, .062, .010), (.075, .13, .024), (.22, .38, .035))
    lv.done(o, "leaves", lm)
    dry.done(o, "old leaves", lm)
    n = 1500                                                          # seeds and small flowers in two families of spirals
    i = np.arange(n) + .5
    r = np.sqrt(i / n)
    a = i * 2.39996
    dome = .040 * (1 - r ** 2) - .018 * np.exp(-(r / .32) ** 2)
    P = HC + (M[:, 0] * (np.cos(a) * r * RD)[:, None] + M[:, 1] * (np.sin(a) * r * RD)[:, None]) + HF * dome[:, None]
    dirs = unit(HF + .55 * r[:, None] * (M[:, 0] * np.cos(a)[:, None] + M[:, 1] * np.sin(a)[:, None]) + rng.normal(0, .10, (n, 3)))
    k = 7
    LL = np.interp(r, [0, .35, .5, .8, 1], [.012, .015, .026, .030, .020]) * rng.uniform(.8, 1.2, n)
    K = P[:, None] + dirs[:, None] * (np.linspace(-.3, 1, k)[None, :, None] * LL[:, None, None])
    rad = np.interp(np.linspace(0, 1, k), [0, .6, .85, 1], [.0042, .0040, .0046, .0018])[None] * np.interp(r, [0, .4, 1], [.75, .9, 1.1])[:, None]
    ct = mix3((.16, .15, .035), (.36, .17, .030), smooth(r, .30, .45))
    ct = mix3(ct, (.085, .034, .013), smooth(r, .50, .85) * rng.uniform(.45, 1, n)) * .75
    o.hair("florets", K, rad, m_fur("floret", .5, .6), dict(base=ct * .35, tip=ct))
    V, F = ball((0, 0, 0), 1, 16, 48, (RD * 1.0, RD * 1.0, .030))
    b.add(V @ M.T + HC - HF * .012, F)
    # tendrils: four on the keys, others round the cane and the bars
    KEY = np.array([-.30, 1.33, -.405])
    td = [(.50, [(.62, 1.12, .22), (.20, 1.05, -.12), (-.12, 1.14, -.22)], KEY + (.10, -.085, .0), 11),
          (.47, [(.55, 1.22, .10), (.10, 1.24, -.20), (-.20, 1.27, -.27)], KEY + (.02, -.02, .0), 10),
          (.44, [(.58, 1.52, .16), (.16, 1.50, -.10), (-.16, 1.44, -.24)], KEY + (.09, .09, .0), 12),
          (.40, [(.66, 1.58, .02), (.26, 1.60, -.22), (-.10, 1.52, -.32)], KEY + (.16, .02, .0), 9)]
    tb, thread = Bag(), []
    for fr, pts, tip, co in td:
        pp, rr = tendril(sp[int(160 * fr)], np.array(pts), np.array(tip), co, .0050, rng)
        a = np.linspace(0, 5.2, 26)                                    # the tip rolls up on the key
        q_ = .013 * (1 - a / 7)
        end = pp[-1] + np.stack([-q_ * np.sin(a), 0 * a + .002 * a, .013 - q_ * np.cos(a)], 1)
        tb.tube(np.vstack([pp, end[1:]]), np.r_[rr, np.linspace(rr[-1], .0014, 25)], 8)
        thread.append((np.repeat(np.linspace(0, 1, len(tb.V[-1]) // 8), 8), pp[0], end[-1] + (0, 0, .006)))
    tb.done(o, "tendrils", gs)
    for fr, pts, tip, co in ((.62, [(1.25, 1.2, .72), (1.55, 1.1, .80)], (1.80, 1.02, .88), 8), (.35, [(1.35, 1.6, .15), (1.7, 1.8, .30)], (2.0, 2.0, .22), 9), (.90, [(.42, 1.15, .82), (.30, 1.0, .90)], (.25, .75, .93), 7)):
        pp, rr = tendril(sp[int(160 * fr)], np.array(pts), np.array(tip), co, .0036, rng)
        b.tube(pp, rr, 7)
    b.done(o, "stem", gs)
    b = Bag().tube([(PX_ + .10, PY + .07, -.6), (PX_ + .17, PY + .06, 0.), (PX_ + .21, PY + .06, .56)], [.013, .012, .011], 12)
    b.done(o, "cane", m_wood("cane", (.16, .11, .05), (.40, .30, .15), 0))
    # ---- laptop: two small window frames with a brass hinge, peas for keys
    L = Laptop(o, (-.66, 1.44, -.427), -36, 15, .62, .40, .42)
    b, l = Bag(), Bag()
    for (bag, v0, zz, dd) in ((b, "y", .016, .032), (l, "z", 0, .028)):
        for s in (-1, 1):
            if v0 == "y":
                bag.box((s * .293, -.20, zz), (.034, .40, dd), .004, None, 0, 2, .002, 1, .05)
                bag.box((0, -.20 + s * .183, zz), (.62, .034, dd), .004, None, 0, 2, .002, 2, .05)
            else:
                bag.box((s * .293, .014, .21), (.034, dd, .42), .004, None, 0, 2, .002, 3, .05)
                bag.box((0, .014, .21 + s * .193), (.62, dd, .034), .004, None, 0, 2, .002, 4, .05)
    b.done(o, "frame below", paint, L.base)
    l.done(o, "frame lid", paint, L.lid)
    Bag().box((0, -.20, .010), (.57, .36, .008), .002).done(o, "tray", wood, L.base)
    K, px, py = L.keys(4, 11)
    kb = Bag()
    for k in K:
        kb.add(*ball(k + (0, 0, .024) + rng.normal(0, .0012, 3), 1, 10, 14, (px * .36, py * .38, .014)), rng.uniform())
    g = G("peas")
    kb.done(o, "peas", g.out(g.bsdf(Base_Color=g.mix(g.attr("tone"), (.16, .20, .055), (.36, .33, .13)), Roughness=.4)), L.base)
    clk = L.screen(9, t, mx=.028, z0=.034, z1=.386, y=.004, strength=3.6, scene=None if seed else "field")
    # dolls
    dolls(o, [(-.21 + .078 * i, 1.12 + .012 * i, -.427) for i in range(5)], [.05, .07, .095, .125, .16], (.60, .55, .40), (.10, .17, .04), (.09, .16, .05), (.42, .22, .03),
          lambda u, v: [(smooth(np.hypot(u * .8, (v - .79)), .105, .095), (.62, .34, .03)), (smooth(np.hypot(u * .8, (v - .79)), .066, .056), (.10, .045, .018))])
    # brass tap on the left post, with a drop
    b = Bag()
    b.tube([(-1.90, 1.9, -.66), (-1.90, 1.88, -.1), (-1.90, 1.86, .02)], .014, 12)
    b.tube(curve([(-1.90, 1.86, .02), (-1.86, 1.80, .05), (-1.76, 1.74, .05), (-1.70, 1.71, .02), (-1.695, 1.71, -.03)], 24), .019, 14)
    b.tube([(-1.83, 1.775, .05), (-1.83, 1.775, .105)], .009, 10)
    b.tube([(-1.875, 1.80, .108), (-1.785, 1.75, .108)], [.008, .008], 10)
    b.lathe([(.001, 0), (.026, 0), (.028, .02), (.026, .04), (.001, .04)], (-1.835, 1.777, .03), 24)
    g = G("brass")
    k = g.noise(g.obj(), 25, 5, .65)
    b.done(o, "tap", g.out(g.bsdf(Base_Color=g.mix(g.rng(k, .45, .65), (.60, .40, .14), (.14, .085, .035)), Metallic=1., Roughness=g.rng(k, .35, .65, .22, .55))))
    # a watering can of zinc under the bench, a hand fork, twine, seed bags on the bench
    b = Bag()
    c0 = np.array([-.34, 1.42, -.955])
    b.lathe([(.001, 0), (.105, 0), (.110, .006), (.108, .012), (.104, .10), (.106, .104), (.104, .108), (.100, .205), (.103, .210), (.098, .214), (.094, .205), (.098, .10), (.098, .01), (.001, .01)], c0, 56, None, .2, .004, 2)
    b.tube(curve([c0 + (.10, 0, .04), c0 + (.19, 0, .10), c0 + (.27, 0, .215)], 20), np.linspace(.019, .012, 20), 14, .4)
    b.lathe([(.001, 0), (.012, 0), (.034, .040), (.034, .046), (.001, .052)], c0 + (.268, 0, .205), 28, rot((0, 1, 0), 40), .6)
    b.tube(curve([c0 + (-.09, 0, .19), c0 + (-.03, 0, .30), c0 + (.06, 0, .29), c0 + (.09, 0, .20)], 24), .0075, 10, .8)
    b.tube(curve([c0 + (-.10, 0, .05), c0 + (-.20, 0, .10), c0 + (-.18, 0, .20), c0 + (-.09, 0, .19)], 24), .0070, 10, .8)
    g = G("zinc")
    p = g.obj()
    k = g.voro(p, 26, out=1)
    n1 = g.noise(p, 8, 6, .7)
    c = g.mix(g.rng(n1, .40, .62), g.mix(.25, (.36, .38, .39), k), (.20, .20, .19))
    c = g.mix(g.rng(g.noise(p, 5, 6, .75), .62, .70), c, (.16, .070, .030))
    b.done(o, "can", g.out(g.bsdf(Base_Color=c, Metallic=.85, Roughness=g.rng(n1, .3, .7, .38, .62), Normal=g.bump(n1, .002, .5))))
    b = Bag()
    for i, (x, y, a) in enumerate(((-1.18, 1.18, 12), (-1.10, 1.22, -20))):
        b.box((x, y, -.418 + i * .007), (.085, .120, .006), .002, rot((0, 0, 1), a), rng.uniform(), 2, .004, i, .02)
    b.done(o, "seed bags", m_plain("bag paper", (.46, .38, .25), .8))
    b = Bag()
    a = np.linspace(0, 6.283 * 16, 500)
    b.tube(np.stack([-1.62 + .036 * np.cos(a), 1.22 + .036 * np.sin(a), -.42 + .055 * (a / a[-1]) + .004 * np.sin(a * 3.3)], 1), .0035, 6)
    b.done(o, "twine", m_wood("twine", (.16, .11, .055), (.42, .32, .18), 0))
    # ---- light: low sun behind the panes from the left, soft sky from the roof
    o.lamp("low sun", (-1.55, DY - .06, .62), 120, (1., .80, .50), .6, look=(.55, 1.3, -.05), spread=85)
    o.lamp("steamed panes", (.3, DY - .04, .30), 42, (1., .92, .74), (3.6, 1.3), look=(.1, .9, -.1), spread=150)
    o.lamp("floor in front", (-.3, .16, -1.02), 26, (.86, .95, .78), 1.2, look=(-.2, 1.7, -.45), spread=140)
    o.lamp("roof", (-.4, .22, 1.04), 60, (.90, .95, 1.), (2.8, .5), look=(0, 1.5, -.2), spread=140)
    # ---- life: air moves the stem and every leaf, the heavy flower nods; tendrils tap, two of them rise to the lid and draw it down
    ph = seed * 1.9 + .5
    J = [sp[k] for k in (0, 38, 80, 120, 156)]
    tube_ = lambda i0, i1: [(sp[k], sp[min(k + 7, i1)], .13, .13) for k in range(i0, i1, 7)]
    rig = Rig({"still": tube_(0, 38), "s1": tube_(38, 80), "s2": tube_(80, 120), "s3": tube_(120, 152), "flower": [(HC - HF * .02, HC + HF * .06, .19, .19)]})
    side = M[:, 0]

    def pose(t):
        r, w = clk.reach(t), clk.after(t)
        G_, T = ONE, {}
        for i, (nm, k) in enumerate((("s1", .35), ("s2", .55), ("s3", .8))):
            G_ = turn(J[i + 1], rot((0, 1, 0), k * (.9 * sway(t, 4.4, ph - .5 * i) - 1.6 * r * (1 - w) + .8 * w)) @ rot((1, 0, 0), k * .7 * sway(t, 3.6, ph + 1 - .5 * i)), G_)
            T[nm] = G_
        nod = 2.6 * sway(t, 3.3, ph - 1) + .9 * clk.tap(t) - 5. * r * (1 - w) + 9. * w          # + = the face lifts
        T["flower"] = turn(J[4], rot(side, nod) @ rot((0, 0, 1), 2.2 * sway(t, 4.9, ph)), G_)
        return T
    B = Body(o, rig, pose)
    B.hang("stem")
    for nm, bag, deg in (("leaves", lv, 3.2), ("old leaves", dry, 4.0)):
        if bag.n:
            at_ = np.vstack(foot[id(bag)])
            B.hang(nm, anchor=at_, before=o.flutter(nm, np.vstack(bag.V), at_, deg, 1.9, 3))
    at_ = np.vstack(foot[id(pet)])
    B.hang("petals", bone="flower", before=o.flutter("petals", np.vstack(pet.V), at_, 2.6, 1.3, 5))
    B.hang("florets", bone="flower")
    ob = o.find("tendrils")
    T0, n0 = rest_of(ob)[0], np.cumsum([0] + [len(x[0]) for x in thread])

    def feel(t):
        P, r = T0.copy(), clk.reach(t)
        for i, (u, root, tip) in enumerate(thread):
            q = root[None].astype("f4")
            d0 = rig.bend(q, rig.weights(q), B.at(t))[0] - q[0]
            if i in (0, 2):                                                     # these two take the lid by its edge
                d1 = goal(clk, L, t, tip, (.20, 0, .02)[i], .02, .12, .004) - tip
            else:                                                               # these get out of its way
                d1 = np.array([.24, -.05, .07]) * r
            d1 = d1 + np.array([.0, .0, .030]) * clk.tap(t, i % 2) * (1 - r)
            idle = .010 * np.array([sway(t, 3.1, ph + i), sway(t, 2.7, ph + 2 * i), sway(t, 3.7, ph + 3 * i)])
            k = ss(u, .18, .97)[:, None]
            P[n0[i]:n0[i + 1]] += ((1 - u[:, None]) * d0 + k * d1 + (4 * u * (1 - u))[:, None] * idle).astype("f4")
        put(ob, P)
    o.on(feel)
    return o.done(t)
