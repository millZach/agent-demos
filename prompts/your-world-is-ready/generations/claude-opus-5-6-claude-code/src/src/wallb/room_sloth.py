"""A two-toed sloth hangs from its beam, its whole desk hangs head down as well. Green day through leaves. Form: build_sloth.py"""
from wallb.kit import *
from wallb.kit import rope as twist

Y = 1.55
BZ, BR = .955, .075
HC = np.array([-.625, Y - .13, .105])                                     # the head, same as in build_sloth.py
_f = unit((-.80, -.58, .14))
_u = unit(np.array([.12, 0, -1.]) - _f * (_f @ np.array([.12, 0, -1.])))
HM = np.stack([_f, np.cross(_u, _f), _u], 1)
EYE = np.array([.118, .058, .012])
hd = lambda q: HC + np.asarray(q, float) @ HM.T


def leaf_proto(rng, n=17, m=6, droop=.35, fold=.25, w=.34):
    """a broad leaf 1 long, along +X, face up"""
    u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(-1, 1, 2 * m + 1), indexing="ij")
    ww = w * np.sin(np.pi * u ** .75) ** .8 * (1 - .35 * u)
    x = u
    y = v * ww
    z = -droop * u ** 2 + fold * np.abs(v) * ww + .02 * np.sin(u * 19 + v * 2) * np.abs(v)
    return np.stack([x, y, z], -1).reshape(-1, 3), grid(n, 2 * m + 1), np.stack([u, v * .5 + .5], -1).reshape(-1, 2)


def m_leaf(name, lo=(.022, .060, .008), hi=(.085, .17, .022), tl=(.20, .38, .030)):
    g = G(name)
    p = g.obj()
    k = g.noise(p, 2.3, 3)
    c = g.mix(g.rng(k, .3, .7), lo, hi)
    c = g.mix(g.mul(g.rng(g.noise(p, 26, 4), .55, .7), .4), c, (.13, .11, .03))
    uv = g.xyz(g.uv())
    av = g.m_("ABSOLUTE", g.sub(g.mul(uv[1], 2.), 1.))
    s = g.m_("ABSOLUTE", g.sub(g.m_("FRACT", g.mul(g.sub(uv[0], g.mul(av, .30)), 9.)), .5))
    vein = g.m_("MAXIMUM", g.rng(s, .43, .49), g.rng(av, .07, .02))
    c = g.mix(g.mul(vein, .5), c, (.17, .24, .07))
    bm = g.bump(g.add(g.mul(vein, -.8), g.mul(g.noise(p, 70, 3), .3)), .0025, .7)
    a = g.bsdf(Base_Color=c, Roughness=.34, Specular_IOR_Level=.5, Normal=bm)
    b = g.n("BsdfTranslucent", Color=g.mix(g.mul(vein, .6), g.mix(g.rng(k, .3, .7), tl, (.34, .46, .06)), (.12, .20, .02)), Normal=bm)
    return g.out(g.n("MixShader", i0=.48, i1=a, i2=b))


def build(t, q="draft", seed=0):
    rng = np.random.default_rng(200 + seed)
    o = Room("sloth", seed)
    still = q == "still"
    # ---- the hut: boards all round, a wide opening behind, thick beams under the roof
    wood = m_wood("hut wood", (.030, .021, .013), (.135, .090, .052), .25)
    b = Bag()
    DY = 3.1
    n = 13
    e = np.linspace(Z0, Z1, n + 1)
    for s in (-1, 1):                                             # side walls: lying boards
        for i in range(n):
            b.box((s * (W / 2 - .030 + rng.uniform(-.006, .004)), .06 + (DY - .06) / 2, (e[i] + e[i + 1]) / 2), (.040, DY - .06, e[i + 1] - e[i] - .012), .006, None, rng.uniform(), 2, .008, i + 40 * s, .12)
    n = 11
    e = np.linspace(.06, DY, n + 1)
    for i in range(n):                                            # ceiling and floor boards across the depth
        for z, s in ((Z1 - .030, 1), (Z0 + .030, 0)):
            b.box((0, (e[i] + e[i + 1]) / 2, z + rng.uniform(-.004, .004)), (W - .08, e[i + 1] - e[i] - .012, .036), .006, None, rng.uniform(), 2, .008, i + 90 + 30 * s, .12)
    for x in (-1.98, -.72, .62, 1.96):                            # posts behind and the rail
        b.box((x, DY - .05, 0), (.10, .10, H - .08), .014, rot((0, 1, 0), rng.normal(0, .8)), rng.uniform(), 2, .014, int(x * 50), .12)
    for z in (-.62, .92):
        b.box((0, DY - .08, z), (W - .1, .07, .085), .012, rot((0, 1, 0), rng.normal(0, .5)), rng.uniform(), 2, .014, int(z * 50), .12)
    b.done(o, "hut", wood)
    b = Bag()                                                     # the round beam it hangs from, two more behind
    for y, z, r, k in ((Y, BZ, BR, 0), (Y + .95, BZ + .05, .06, 1), (.55, BZ + .10, .05, 2)):
        x = np.linspace(-W / 2 + .02, W / 2 - .02, 60)
        P = np.stack([x, y + .015 * np.sin(x * 2 + k), z + .012 * np.sin(x * 1.3 + k)], 1)
        b.tube(P, r * (1 + .10 * noise(np.stack([x * 3, x * 0 + k, x * 0], 1)) + .05 * noise(np.stack([x * 14, x * 0 + k, x * 0], 1))), 24, .3 + .2 * k)
    b.done(o, "beams", m_wood("round beam", (.034, .024, .016), (.17, .115, .07), .2))
    # ---- the sloth. Its coat has random numbers of its own, so that all copies share it
    keep, rng = rng, np.random.default_rng(77)
    g = G("sloth skin", rest=True)
    skin = g.out(g.bsdf(Base_Color=(.045, .026, .016), Roughness=.6))
    _, d = o.npz("sloth_body", skin)
    V, F, N, part = d["V"].astype(float), d["F"], d["N"].astype(float), d["part"].astype(float)
    n = 17000 if still else 8000
    w = np.where((part == 4), 1.6, 1.)
    q = (V - HC) @ HM
    w = w * (1 - (part == 4) * smooth(np.linalg.norm((q - (.172, 0, -.018)) / (.030, .042, .034), axis=1), 1.25, 1.0))
    P, f, B = roots(V, F, n, rng, w)
    Nn, pt = unit(at(f, B, N)), part[f[:, 0]]
    # coat: parts on the belly (above, it hangs head down) and falls towards the back, that is down; along the limbs towards the elbow and knee
    T = np.array([.10, 0, -1.]) + np.stack([0 * P[:, 0], .5 * np.sign(P[:, 1] - Y), 0 * P[:, 0]], 1) * smooth(Nn[:, 2], .2, .9)[:, None]
    q = (P - HC) @ HM
    away = unit(q * (0, 1, 1) + (0, 0, .012)) @ HM.T                            # on the face the hair runs from the nose outwards
    T = np.where((pt == 4)[:, None], away * .9 - HM[:, 0] * .8, T)
    T = unit(T - Nn * (T * Nn).sum(1, keepdims=True) + rng.normal(0, .10, P.shape))
    L = np.select([pt == 1, pt == 2, pt == 3, pt == 4, pt == 5, pt == 6], [.135, .13, .125, .040, .115, .040], .1) * (1 + .30 * noise(P, 5, 2))
    rf = np.hypot(q[:, 1] / .108, (q[:, 2] + .008) / .098)
    front = smooth(q[:, 0], .005, .045) * (pt == 4)
    L = np.where(pt == 4, .0075 + .085 * np.maximum(smooth(rf, .80, 1.10), 1 - front), L)
    eye = np.hypot(np.abs(q[:, 1]) - EYE[1], q[:, 2] - EYE[2]) + 9 * (front < .5)
    L = np.where(eye < .030, .005, L)
    tone = noise(P, 3.2, 5) * .5 + .5
    base = mix3((.060, .034, .018), (.105, .066, .036), tone)
    tip = mix3((.30, .205, .115), (.46, .35, .22), tone)
    green = smooth(noise(P, 4, 9) + .55 * smooth(-Nn[:, 2], -.3, .9), .10, .75) * (pt < 4)
    tip = mix3(tip, (.115, .165, .035), green * .75)
    base = mix3(base, (.035, .050, .014), green * .6)
    face = front * smooth(rf, 1.05, .8)
    tip, base = mix3(tip, (.66, .54, .38), face), mix3(base, (.40, .30, .19), face)
    dark = face * smooth(np.hypot((np.abs(q[:, 1]) - .064) / .046, (q[:, 2] - .010 + .45 * (np.abs(q[:, 1]) - .058)) / .026), 1.15, .8)
    tip, base = mix3(tip, (.075, .042, .024), dark), mix3(base, (.035, .020, .012), dark)
    k_ = eye > .0165                                                             # no hair on the eyes
    P, Nn, T, L, base, tip, pt = P[k_], Nn[k_], T[k_], L[k_], base[k_], tip[k_], pt[k_]
    o.again("sloth coat") or fur(o, "sloth coat", P, Nn, T, L, base, tip, 14 if still else 9, .0085, .00042 if still else .0007, m_fur("sloth fur", .42, .6), rng, 7, .55, np.where(pt == 4, .22, .30), np.where(pt == 4, .1, .75), .10)
    rng = keep
    # short pale hair on the face, dark round the eyes and beside the nose
    if not o.again("face hair"):
        r3 = np.random.default_rng(79)
        qv = (V - HC) @ HM
        rv = np.hypot(qv[:, 1] / .108, (qv[:, 2] + .008) / .098)
        w = (part == 4) * smooth(qv[:, 0], .0, .04) * smooth(rv, 1.15, .95) * (np.linalg.norm((qv - (.172, 0, -.018)) / (.030, .042, .034), axis=1) > 1.05)
        P, f, B = roots(V, F, 9000 if still else 6000, r3, w + 1e-9)
        Nn = unit(at(f, B, N)); q = (P - HC) @ HM
        T = unit(q * (0, 1, 1) + (0, 0, .010)) @ HM.T * .9 - HM[:, 0] * .8
        T = unit(T - Nn * (T * Nn).sum(1, keepdims=True) + r3.normal(0, .12, P.shape))
        ed = np.hypot(np.abs(q[:, 1]) - EYE[1], (q[:, 2] - EYE[2]) * 1.0)
        dk = np.clip(smooth(np.hypot((np.abs(q[:, 1]) - .070) / .050, (q[:, 2] - .008 + .40 * (np.abs(q[:, 1]) - .058)) / .026), 1.2, .8) + smooth(q[:, 0], .150, .172) * .8, 0, 1)
        tp = mix3(np.tile((.60, .46, .30), (len(P), 1)), (.085, .048, .028), dk) * (1 + .25 * noise(P, 30, 3))[:, None]
        ok = ed > .021
        L_ = np.interp(np.hypot(q[:, 1] / .108, (q[:, 2] + .008) / .098), [0, .5, 1.1], [.009, .015, .034])
        fur(o, "face hair", P[ok], Nn[ok], T[ok], L_[ok], (tp * .55)[ok], tp[ok], 6, .0030, .00030, m_fur("face fur", .42, .6), r3, 5, .25, .20, .1, .12, sink=.001)
    # nose, eyes
    g = G("sloth nose")
    p = g.obj()
    nose = g.out(g.bsdf(Base_Color=g.mix(g.attr('tone'), (.060, .036, .030), (.004, .003, .003)), Roughness=.34, Coat_Weight=.5, Coat_Roughness=.15, Normal=g.bump(g.voro(p, 260), .0012, .8)))
    b = Bag()
    b.add(*ball(hd((.178, 0, -.016)), 1, 22, 30, (.026, .040, .030), HM))
    for s in (-1, 1):
        b.add(*ball(hd((.200, s * .015, -.018)), 1, 10, 14, (.006, .008, .006), HM), 1.)
    b.done(o, "nose", nose)
    blink = seat_eyes(o, "eyes", V, N, [hd(EYE * (1, s, 1)) for s in (-1, 1)], .0200, m_plain("sloth eye", (.014, .008, .005), .06, Coat_Weight=1., Coat_Roughness=.02), skin, HM[:, 2], HM[:, 0], .30, .30)
    # claws: two on the hands, three on the feet
    b = Bag()
    claw = m_wood("claw", (.10, .075, .050), (.33, .26, .18), 0)
    for x, y, k in ((.80, Y - .15, 3), (.80, Y + .15, 3), (-.04, Y + .14, 2)):
        for i in range(k):
            yy = y + (i - (k - 1) / 2) * .034
            b.tube(curve([(x + .035, yy, BZ + .055), (x - .005, yy, BZ + BR + .030), (x - .075, yy, BZ + BR + .008), (x - .118, yy, BZ + .015), (x - .110, yy, BZ - .050)], 20), np.linspace(.013, .002, 20), 10, i * .1)
    for i in range(2):
        yy = Y - .22 + (i - .5) * .040
        b.tube(curve([(-.745, yy, .485), (-.81, yy, .500), (-.875, yy + .004, .508), (-.930 + .012 * i, yy + .006, .538)], 18), np.linspace(.013, .0025, 18), 10, i * .1)
    b.done(o, "claws", claw)
    # ---- desk: a plank on ropes under the ceiling, its face looks down; laptop, cup and dolls are tied to it
    b = Bag()
    b.box((-.94, Y - .10, .600), (1.36, .70, .040), .010, rot((0, 1, 0), 1.), .6, 2, .012, 3, .06)
    b.done(o, "hanging desk", m_wood("desk plank", (.045, .030, .018), (.25, .17, .10), .1))
    rope = Bag()
    for x, y in ((-1.56, Y - .38), (-1.56, Y + .18), (-.32, Y - .38), (-.31, Y + .18)):
        twist(rope, curve([(x, y, .56), (x + .01, y, .80), (x + .02, y + .02, 1.17)], 30), .012)
        rope.add(*ball((x, y, .565), .024, 10, 12, (1, 1, .8)))
    L = Laptop(o, (-1.18, Y - .10, .578), -46, 14, .62, .38, .41, upside=True)
    lw = m_wood("bark board", (.050, .030, .018), (.26, .165, .085), 0)
    Bag().box((0, -.19, .014), (.62, .38, .024), .007, None, .2, 2, .006, 5, .04).done(o, "laptop below", lw, L.base)
    b = Bag().box((0, .013, .205), (.62, .022, .41), .008, None, .7, 2, .006, 6, .04)
    b.done(o, "laptop lid", lw, L.lid)
    K, px, py = L.keys(4, 11)
    kb = Bag()
    for i, k in enumerate(K):                                     # keys: seeds
        kb.add(*ball(k + (0, 0, .032), 1, 8, 12, (px * .40, py * .36, .011)), rng.uniform())
    kb.done(o, "seed keys", m_wood("seeds", (.10, .045, .020), (.36, .20, .09), 0), L.base)
    for s in (-1, 1):                                             # cords hold it to the plank
        rope.tube(L.world([(s * .24, -.41, -.02), (s * .24, -.405, .034), (s * .24, -.2, .031), (s * .24, .02, .030), (s * .24, .03, -.02)]), .0055, 6)
    rope.done(o, "ropes", m_wood("rope", (.11, .080, .045), (.36, .28, .17), 0))
    clk = L.screen(5, t, strength=5.)
    Rf = rot((0, 1, 0), 180)
    dolls(o, [(-.80 + .0 * i, Y - .30 + .0 * i, .578) for i in range(0)], [], (.6, .5, .3), (.4, .3, .2), (.1, .2, .05), (.3, .2, .1))
    dp = [(-.62 + .078 * i, Y - .37 + .012 * i, .578) for i in range(4)]
    dolls(o, dp, [.055, .075, .10, .135], (.62, .52, .30), (.42, .32, .20), (.055, .11, .035), (.20, .10, .045),
          lambda u, v: [(smooth(np.hypot((np.abs(u) - .14) * 1.0, (v - .80) * 1.6), .07, .05), (.05, .03, .02)), (smooth(np.hypot(u * .8, v - .755), .035, .022), (.02, .012, .01))], Rf)
    # a moth lives in the coat; a cup made of a nut hangs beside the dolls, head down like the rest
    b = Bag()
    for (mx, mz, a_) in ((.30, -.30, 20), (.47, -.24, -35)):
        for s in (-1, 1):
            V = np.array([(0, 0, 0), (.004, .006 * s, .002), (-.006, .014 * s, .004), (-.024, .012 * s, .003), (-.028, .004 * s, .001)])
            V = V @ rot((0, 1, 0), a_).T @ rot((1, 0, 0), 78).T * 1.25
            b.add(V + (mx, Y - .315, mz), [[0, 1, 2, 2], [0, 2, 3, 3], [0, 3, 4, 4]], s * .2 + .5)
    g = G("sloth moth")
    b.done(o, "moths", g.out(g.bsdf(Base_Color=g.mix(g.noise(g.obj(), 160, 3), (.20, .14, .08), (.50, .40, .26)), Roughness=.7)), None, False)
    b = Bag()
    pr_ = [(.001, .0), (.030, .002), (.044, .018), (.048, .045), (.044, .070), (.040, .070), (.042, .045), (.036, .018), (.001, .008)]
    b.lathe(pr_, (-.79, Y - .02, .578), 40, rot((0, 1, 0), 180), .4, .02, 2)
    b.tube([(-.79, Y - .07, .578), (-.79, Y - .072, .54), (-.79, Y - .02, .500), (-.79, Y + .03, .54), (-.79, Y + .032, .578)], .003, 6, .9)
    b.done(o, "nut cup", m_wood("nut shell", (.045, .022, .012), (.17, .085, .040), 0, rough=.4))
    # ---- leaves behind the opening: three layers, the sun stands behind them
    lp = [leaf_proto(rng, w=rng.uniform(.24, .42), droop=rng.uniform(.2, .6)) for _ in range(5)]
    N_ = 2100
    yy = rng.choice([3.25, 3.7, 4.4, 5.2], N_, p=[.16, .24, .3, .3]) + rng.normal(0, .15, N_)
    P = np.stack([rng.uniform(-2.05, 2.05, N_), yy, rng.uniform(-1.1, 1.18, N_)], 1)
    P = P[noise(P * (1, .4, 1), 1.3, 4) > -.35 + .28 * smooth(P[:, 1], 5.3, 3.2)]
    R = np.array([rot((0, 0, 1), rng.uniform(0, 360)) @ rot((0, 1, 0), rng.normal(48, 25)) @ rot((1, 0, 0), rng.normal(0, 25)) for _ in P])
    luv = [l[2] for l in lp]
    lp = [l[:2] for l in lp]
    v, f, idn = o.many("leaves", lp, P, R, rng.uniform(.16, .42, len(P)))
    uvs = np.concatenate([np.tile(luv[j], ((np.arange(len(P)) % 5 == j).sum(), 1)) for j in range(5)])
    out = (np.abs(v[:, 0]) > 2.09) | (np.abs(v[:, 2]) > 1.16)                   # leaves that would grow into the neighbour's room
    gone = np.zeros(len(P), bool)
    gone[idn[out]] = True
    f = f[~gone[idn[f[:, 0]]]]
    use = np.unique(f)
    o.mesh("leaves", *compact(v, f), m_leaf("leaves outside"), uvs[use])
    leaf_v, leaf_at = v[use], P[idn[use]]
    b = Bag()
    for i in range(9):
        x, y = rng.uniform(-1.8, 1.8), rng.uniform(3.6, 5.4)
        b.tube(curve([(x, y, -1.18), (x + rng.uniform(-.15, .15), y, -.2), (x + rng.uniform(-.2, .2), y, 1.18)], 20), rng.uniform(.02, .07), 9, rng.uniform())
    b.done(o, "stems", wood)
    g = G("bright air")
    x = g.xyz(g.obj())
    c = g.mix(g.rng(g.noise(g.obj(), .7, 3), .3, .7), (.30, .52, .16), (.95, 1.0, .62))
    e = g.out(g.n("Emission", Color=c, Strength=1.15))
    e.cycles.emission_sampling = "NONE"
    a, b_, zz = 2.121, 5.9, 1.19
    o.mesh("air", [(-a, 3.12, -zz), (-a, b_, -zz), (a, b_, -zz), (a, 3.12, -zz), (-a, 3.12, zz), (-a, b_, zz), (a, b_, zz), (a, 3.12, zz)], [[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [0, 3, 2, 1], [4, 5, 6, 7]], e)
    o.lamp("sun behind leaves", (.9, 5.7, 1.02), 420, (.92, 1., .62), 1.0, look=(-.2, 1.6, -.1), spread=100)
    o.lamp("green day", (-.2, 3.02, .2), 26, (.62, .95, .42), (2.6, 1.3), look=(-.1, 1.2, .1), spread=150)
    o.lamp("leaf light in front", (-1.0, .15, -1.05), 34, (.92, .98, .70), 1.0, look=(-.35, 1.5, .1), spread=130)
    # ---- life: it swings a little under its beam, breathes slowly, turns its head; one claw types upwards and lifts the lid shut
    ph = seed * 1.7 + 1
    S, E_, H_, K_ = np.array([(-.08, Y - .23, .0), (-.17, Y - .36, .31), (-.66, Y - .24, .475), (-.925, Y - .22, .532)])
    legs = []
    for s in (-1, 1):
        y = Y + s * .15
        legs += [((.86, y + s * .03, .74), (.80, y, 1.02), .06, .045)]
    rig = Rig({"still": legs + [((-.01, Y + .18, .80), (-.04, Y + .14, 1.02), .055, .045)],
               "body": [((.92, Y, .22), (.72, Y, -.06), .20, .275), ((.72, Y, -.06), (.36, Y, -.22), .275, .285), ((.36, Y, -.22), (-.02, Y, -.17), .285, .245), ((-.02, Y, -.17), (-.22, Y, -.03), .245, .19)]
               + [((.80, Y + s * .15, .10), (.98, Y + s * .21, .34), .13, .10) for s in (-1, 1)] + [((.98, Y + s * .21, .34), (.88, Y + s * .20, .60), .10, .075) for s in (-1, 1)]
               + [((-.06, Y + .22, .0), (.10, Y + .30, .30), .095, .078), ((.10, Y + .30, .30), (.02, Y + .24, .62), .078, .060)],
               "neck": [((-.26, Y - .01, -.02), (-.40, Y - .03, .02), .150, .112), ((-.40, Y - .03, .02), (-.52, Y - .06, .07), .112, .108)],
               "head": [(HC - _f * .03, HC + _f * .12, .135, .075)], "u": [(S, E_, .095, .074)], "f": [(E_, (-.52, Y - .27, .465), .074, .054), ((-.52, Y - .27, .465), H_, .054, .048)], "h": [(H_, K_, .045, .035)]})

    def pose(t):
        r, w = clk.reach(t), clk.after(t)
        a = .0065 * sway(t, 4.7, ph) - .035 * r * (1 - .6 * w)                 # the whole animal leans to the desk; nothing moves at the beam
        A = np.eye(3); A[0, 2] = -a; A[1, 2] = -.004 * sway(t, 6.1, ph + 2)
        body = (A, -np.array([A[0, 2], A[1, 2], 0]) * BZ)
        yaw, nod = 5. * sway(t, 5.7, ph) - 6 * r * (1 - w) + 9 * w, 1.6 * sway(t, 4.3, ph + 1) + .8 * clk.tap(t, 1)
        side = np.cross(HM[:, 2], HM[:, 0])
        neck = turn((-.24, Y, -.02), rot(HM[:, 2], yaw * .35) @ rot(side, nod * .3), body)
        head = turn((-.53, Y - .06, .075), rot(HM[:, 2], yaw * .65) @ rot(side, nod * .7), neck)
        k = clk.tap(t)
        u, f, h = limb(S, E_, H_, K_, goal(clk, L, t, K_ - (0, 0, .024 * k), .17, .028, -.07, -.012), body, rot((0, 0, 1), 10 * r) @ rot((0, 1, 0), 7 * k - 12 * r), 1.3)
        return dict(body=body, neck=neck, head=head, u=u, f=f, h=h)
    B = Body(o, rig, pose, [(np.array([.34, Y, -.08]), np.array([.50, .33, .33]), .013, lambda t: breath(t, 6.3, ph))])
    B.hang("sloth_body")
    B.hang("sloth coat")
    B.hang("claws")
    for nm in ("face hair", "nose", "eyes"):
        B.hang(nm, bone="head")
    B.hang("eyes lids", bone="head", before=lambda P, t: blink(P, clk.wink(t, 2.6)))
    B.hang("moths")
    lv, wave = o.find("leaves"), o.flutter("leaves", leaf_v, leaf_at, 7., 1.5)
    leaf_v = leaf_v.astype("f4")
    o.on(lambda t: put(lv, wave(leaf_v, t)))
    return o.done(t)
