"""A stone giant in a hall of rock. Snow light falls through a hole above. Forms: build_giant.py"""
from wallb.kit import *

HX, HY = -.22, 1.62                    # middle of the hole in the roof, the same in build_giant.hall

y = 1.75
S0, E0, H0, K0 = np.array([(-.66, y - .52, .32), (-.42, y - .66, -.19), (.16, y - .52, -.33), (.40, y - .50, -.37)])
S1, E1, H1, K1 = np.array([(-.66, y + .52, .32), (-.38, y + .60, -.19), (.20, y + .34, -.33), (.45, y + .30, -.37)])
RIG = Rig({"still": [((-.98, y, -1.15), (-.98, y, -.86), .44, .44), ((-.80, y - .26, -.72), (.02, y - .30, -.60), .235, .185), ((-.80, y + .26, -.72), (.05, y + .28, -.60), .235, .185),
                     ((.05, y - .30, -.62), (-.02, y - .32, -1.12), .165, .19), ((.08, y + .28, -.62), (.02, y + .28, -1.12), .165, .19), ((-1.08, y, -.62), (-1.18, y, -.36), .42, .44)],
           "back": [((-1.20, y, -.16), (-1.05, y, .22), .45, .46)], "chest": [((-1.02, y, .20), (-.66, y, .42), .45, .42), ((-.70, y - .40, .40), (-.70, y - .41, .41), .25, .25), ((-.70, y + .40, .42), (-.70, y + .41, .42), .25, .25)],
           "neck": [((-.58, y - .02, .36), (-.24, y - .05, .34), .22, .17)], "head": [((-.10, 1.69, .42), (.06, 1.66, .28), .25, .20)],
           "u0": [(S0, E0, .18, .155)], "f0": [(E0, H0, .150, .115)], "h0": [(H0 + (.05, 0, 0), K0, .115, .09)], "u1": [(S1, E1, .18, .155)], "f1": [(E1, H1, .150, .115)], "h1": [(H1 + (.05, 0, 0), K1, .115, .09)]}, apart=[({"f1", "h1"}, {"still"})])


def m_rock(name, lo=(.045, .048, .052), hi=(.20, .20, .195), warm=(.17, .125, .085), snow=True, moss=0., wet=0., rust=0., rest=False):
    g = G(name, rest)
    p, cav = g.obj(), g.attr("cav")
    big, mid, fine = g.noise(p, 1.7, 4, .6), g.noise(p, 9, 6, .65), g.noise(p, 90, 5, .7)
    x = g.xyz(p)
    lay = g.noise(g.comb(g.mul(x[0], 1.2), g.mul(x[1], 1.2), g.add(g.mul(x[2], 26), g.mul(x[0], 5))), 1.0, 5, .65)
    c = g.mix(g.rng(g.add(g.mul(mid, .5), g.mul(lay, .5)), .36, .66), lo, hi)
    c = g.mix(g.mul(g.rng(big, .46, .66), .7), c, warm)
    c = g.mix(g.mul(g.rng(g.noise(p, 14, 5, .7, 1.5), .60, .70), .55), c, (.30, .30, .27))             # lichen
    if rust:                                                                # crusts of orange and yellow lichen
        k = g.mul(g.rng(g.noise(p, 11, 6, .72, .8), .555, .60), g.rng(g.noise(p, 2.1, 3), .42, .58))
        c = g.mix(g.mul(k, rust), c, g.mix(g.rng(g.noise(p, 31, 3), .4, .6), (.30, .13, .030), (.36, .29, .085)))
    c = g.mix(g.rng(cav, -.15, -.9), c, g.mix(1., c, (.22, .20, .19), "MULTIPLY"))
    c = g.mix(g.mul(g.rng(cav, .3, 1.), .35), c, g.mix(1., c, (1.7, 1.65, 1.6), "MULTIPLY"))
    c = g.mix(g.mul(g.rng(fine, .42, .7), .5), c, g.mix(1., c, (.45, .45, .45), "MULTIPLY"))
    nz = g.xyz(g.n("NewGeometry", out=1))[2]
    if moss:
        k = g.mul(g.rng(g.add(g.add(g.mul(nz, .55), g.mul(g.noise(p, 5, 5, .65), .9)), g.mul(cav, -.12)), .72, .95), moss)
        c = g.mix(k, c, g.mix(g.noise(p, 60, 4), (.020, .034, .008), (.085, .105, .026)))
    ro = g.add(g.mul(mid, .25), .62 - .25 * wet)
    h = g.add(g.mul(mid, .5), g.add(g.mul(fine, .28), g.mul(lay, .3)))
    b = g.bump(h, .010, .7)
    s = g.bsdf(Base_Color=c, Roughness=ro, Specular_IOR_Level=.35 + .3 * wet, Normal=b)
    if snow:
        k = g.rng(g.add(g.attr("snow"), g.add(g.mul(g.sub(g.noise(p, 7, 5, .6), .5), 1.1), g.mul(cav, -.18))), .50, .62)
        sn = g.bsdf(Base_Color=(.80, .84, .88), Roughness=.6, Subsurface_Weight=.5, Subsurface_Radius=(.012, .018, .026), Subsurface_Scale=1., Normal=g.bump(g.noise(p, 240, 3), .002, .5))
        s = g.n("MixShader", i0=k, i1=s, i2=sn)
    return g.out(s)


def pine_protos(rng, n=4):
    """a conifer 1 high: trunk and drooping whorls of needled twigs as thin leaves"""
    out = []
    for _ in range(n):
        b = Bag()
        b.tube([(0, 0, -.1), (0, 0, .5), (.01, .0, 1.)], [.035, .022, .003], 5)
        z = .10
        while z < .97:
            r = .27 * (1 - z) ** .85 + .015
            m = int(5 + 5 * (1 - z))
            a0 = rng.uniform(0, 6.28)
            for i in range(m):
                a = a0 + i * 6.283 / m + rng.normal(0, .2)
                L = r * rng.uniform(.65, 1.15)
                d, s = np.array([np.cos(a), np.sin(a), 0]), np.array([-np.sin(a), np.cos(a), 0])
                w = L * .30
                P = [np.array([0, 0, z]), d * L * .5 + (0, 0, z - L * .12), d * L + (0, 0, z - L * .42)]
                V = np.array([P[0] - s * .008, P[0] + s * .008, P[1] - s * w + (0, 0, -.02), P[1] + s * w + (0, 0, -.02), P[1] + (0, 0, .012), P[2]])
                b.add(V, [[0, 1, 4, 4], [0, 4, 2, 2], [1, 3, 4, 4], [2, 4, 5, 5], [4, 3, 5, 5]])
            z += .045 + .045 * (1 - z)
        out.append((np.vstack(b.V), np.vstack(b.F)))
    return out


def build(t, q="draft", seed=0):
    rng = np.random.default_rng(100 + seed)
    o = Room("giant", seed)
    rock = m_rock("giant stone", moss=1., rust=.85, rest=True)
    body, d = o.npz("giant_body", rock, rig=RIG)
    o.npz("giant_desk", m_rock("desk stone", (.05, .05, .052), (.17, .165, .16), snow=False, moss=.35))
    hall = m_rock("hall stone", (.030, .033, .038), (.135, .140, .150), (.10, .080, .060), wet=.5)
    _, dh = o.npz("giant_hall", hall)
    # pines on shoulders, back and head
    V, F, N, sn = d["V"].astype(float), d["F"], d["N"].astype(float), d["snow"].astype(float)
    w = smooth(N[:, 2], .45, .8) * smooth(V[:, 2], .05, .35) * (noise(V, 6, 3) > -.25) * (V[:, 0] < -.35)
    P, f, B = roots(V, F, 260, rng, w + 1e-9)
    s = rng.uniform(.045, .12, len(P)) * (1 + .4 * noise(P, 5, 7))
    vp, fp, idn = o.many("pines", pine_protos(rng), P, rand_rot(rng, len(P), 5), s)
    g = G("pine")
    c = g.mix(g.rng(g.noise(g.obj(), 40, 3), .35, .65), (.008, .017, .009), (.030, .046, .018))
    nz = g.xyz(g.n("NewGeometry", out=1))[2]
    c = g.mix(g.mul(g.rng(nz, .45, .9), g.rng(g.noise(g.obj(), 130, 2), .42, .6)), c, (.72, .77, .82))
    pine_at = P[idn]
    o.mesh("pines", vp, fp, g.out(g.bsdf(Base_Color=c, Roughness=.7)), None, None, False)
    # scree in the lap and round the feet
    st = rock_protos(rng)
    n = 900
    x, y = rng.uniform(-.85, .10, n), rng.normal(1.72, .24, n)
    z = -.53 + .30 * np.exp(-((x + .75) / .28) ** 2) - .10 * ((y - 1.72) / .3) ** 2 + rng.normal(0, .02, n)
    P = np.stack([x, y, z], 1)
    n2 = 900
    P2 = np.stack([rng.uniform(-1.7, 1.9, n2), rng.uniform(.5, 3.6, n2), np.full(n2, -1.10)], 1)
    P = np.vstack([P, P2])
    P[:, 2] = np.maximum(P[:, 2], -1.115)
    vs, fs, _ = o.many("scree", st, P, rand_rot(rng, len(P)), np.minimum(np.r_[rng.gamma(2, .011, n) + .008, rng.gamma(1.6, .016, n2) + .006], .078))
    o.mesh("scree", vs, fs, m_rock("scree stone", snow=False, moss=.25), None, None, False)
    # laptop: two slabs of slate
    L = Laptop(o, (.90, 1.45, -.412), 50, 16, .66, .40, .43)
    slate = m_rock("slate", (.022, .025, .030), (.075, .080, .088), (.06, .05, .045), snow=False)
    b = Bag().box((0, -.20, .014), (.66, .40, .028), .006, wob=.006, seed=1, cells=.03)
    K, px, py = L.keys(4, 11)
    kb = Bag()
    for i, k in enumerate(K):
        kb.box(k + (0, 0, .034), (px * .78, py * .74, .014), .004, rot(rng.normal(0, 1, 3), 3), tone=rng.uniform(), wob=.0025, seed=i, cells=.012)
    b.done(o, "slate below", slate, L.base)
    kb.done(o, "slate keys", m_rock("slate keys", (.05, .053, .06), (.14, .145, .15), snow=False), L.base)
    Bag().box((0, .012, .215), (.66, .030, .43), .007, wob=.007, seed=2, cells=.03).done(o, "slate lid", slate, L.lid)
    clk = L.screen(3, t, strength=6., tint=(1., .86, .70))
    # dolls of stone and paint
    dolls(o, [(1.50 + .085 * i, 1.55 - .02 * i, -.425) for i in range(5)], [.05, .07, .095, .125, .165], (.55, .53, .48), (.35, .33, .30), (.10, .11, .12), (.05, .085, .04),
          lambda u, v: [(smooth(v, .86, .90), (.03, .055, .02)), (smooth(np.hypot((u - .11) * .85, v - .80), .03, .02), (.02, .02, .02)), (smooth(np.hypot((u + .11) * .85, v - .80), .03, .02), (.02, .02, .02))])
    # what lies on the desk: a cup hollowed out of a boulder with ice in it, a little cairn, a fallen pine
    b = Bag()
    b.lathe([(.001, 0), (.052, 0), (.066, .02), (.072, .06), (.066, .098), (.056, .100), (.054, .085), (.052, .080), (.001, .080)], (.50, 1.22, -.418), 40, None, .3, .05, 3)
    b.done(o, "stone cup", m_rock("cup stone", (.07, .07, .075), (.20, .195, .19), snow=False, moss=.2))
    prc = rock_protos(rng, 5, 11)
    P = np.array([(1.62, 1.84, -.395), (1.625, 1.838, -.355), (1.618, 1.842, -.325), (1.622, 1.84, -.302)])
    v, f, _ = o.many("cairn", prc, P, rand_rot(rng, 4, 12), np.array([.050, .038, .028, .019]))
    o.mesh("cairn", v, f, rock, None, None, False)
    # moss hanging from chin, brow and arms like a beard
    q = noise(V, 9, 21)
    w = ((d["cav"] > .1) * (N[:, 2] < .1) * (q > .15) * (V[:, 0] > -.35) * (V[:, 2] > -.10) * (np.abs(V[:, 1] - 1.67) < .30)).astype(float)
    if w.sum() > 10:
        P, f, B = roots(V, F, 420, rng, w + 1e-9)
        fur(o, "beard moss", P, unit(at(f, B, N)), np.tile((0, 0, -1.), (len(P), 1)), rng.uniform(.02, .09, len(P)), (.030, .042, .012), (.12, .15, .050), 9, .006, .0011, m_fur("moss", .6, .8), rng, 6, .5, .05, .9, .12, sink=.001)
    # waterfall like a thread: a torn veil, and in it drops that fall so fast that they are strokes
    n = 1500
    z0 = rng.uniform(-1.1, 1.05, n)
    wide = .020 + .030 * (1.05 - z0) / 2.1
    L_ = np.minimum(rng.gamma(2., .035, n) + .02, z0 + 1.12)
    x0 = 1.46 + rng.normal(0, 1, n) * wide + .008 * np.sin(z0 * 7)
    y0 = 3.93 + rng.normal(0, .5, n) * wide
    k = np.linspace(0, 1, 5)
    P = np.stack([x0[:, None] + 0 * k, y0[:, None] + 0 * k, z0[:, None] - L_[:, None] * k], -1)
    g = G("falling water")
    o.hair("waterfall", P, np.array([.2, .8, 1., .7, .1]) * (.0005 + .0013 * rng.uniform(0, 1, n) ** 2)[:, None], g.out(g.bsdf(Base_Color=(.80, .86, .92), Roughness=.2, Transmission_Weight=.3)))
    g = G("water veil")
    p = g.xyz(g.obj()); uv = g.xyz(g.uv())
    st = g.noise(g.comb(g.mul(p[0], 95), g.mul(g.add(p[2], g.val("FALL", 0.)), 1.6), 0.), 1., 4, .6)
    br = g.noise(g.comb(g.mul(p[0], 14), g.mul(g.add(p[2], g.val("FALL 2", 0.)), 5.), 3.), 1., 4, .6)
    ed = g.m_("ABSOLUTE", g.sub(g.mul(uv[0], 2.), 1.))
    al = g.mul(g.mul(g.rng(st, .38, .62), g.rng(br, .28, .60, .25, 1.)), g.mul(g.rng(g.add(ed, g.mul(g.sub(br, .5), .8)), 1., .25), .62))
    c = (.80, .87, .94)
    veil = g.out(g.n("MixShader", i0=al, i1=g.n("BsdfTransparent"), i2=g.n("MixShader", i0=.45, i1=g.n("BsdfDiffuse", Color=c), i2=g.n("BsdfTranslucent", Color=c))))
    zz = np.linspace(0, 1, 30)
    for i, y in enumerate((3.90, 3.96)):
        w = .050 + .055 * zz
        V = np.concatenate([np.stack([1.46 - w + .008 * np.sin(zz * 15 + i), 0 * zz + y, 1.10 - 2.22 * zz], 1), np.stack([1.46 + w + .008 * np.sin(zz * 13 + i), 0 * zz + y, 1.10 - 2.22 * zz], 1)])
        o.mesh(f"water veil {i}", V, [[j, j + 30, j + 31, j + 1] for j in range(29)], veil, np.concatenate([np.stack([0 * zz, zz], 1), np.stack([0 * zz + 1, zz], 1)]), None, False)
    # snow in the shaft of light
    n = 2600
    a, r = rng.uniform(0, 6.283, n), .85 * np.sqrt(rng.uniform(0, 1, n))
    P = np.stack([HX + r * 1.15 * np.cos(a), HY + r * np.sin(a), rng.uniform(-1.1, 1.17, n)], 1)
    v, f = ball((0, 0, 0), 1, 5, 6)
    flakes = P
    vs, fs, who = o.many("snow", [(v, f)], P, rand_rot(rng, n), .0011 + .0028 * rng.uniform(0, 1, n) ** 2.2)
    o.mesh("falling snow", vs, fs, m_plain("flake", (.9, .92, .95), .8, Subsurface_Weight=.6, Alpha=.72))
    # light
    g = G("snow sky")
    e = g.out(g.n("Emission", Color=g.mix(g.noise(g.obj(), 1.4, 4), (.50, .64, .80), (.95, .98, 1.)), Strength=2.0))
    e.cycles.emission_sampling = "NONE"
    o.mesh("sky", [(-2.1, .2, 1.187), (2.1, .2, 1.187), (2.1, 5.3, 1.187), (-2.1, 5.3, 1.187)], [[0, 3, 2, 1]], e)
    # snow haze in the shafts, behind the giant and before the far wall
    mist(o, "snow haze", 2.75, -1.75, 1.6, -1.1, 1.0, .11, seed=1)
    mist(o, "snow haze far", 3.55, -1.9, 2.0, -1.1, 1.0, .17, seed=2, f=1.1)
    mist(o, "spray", 4.05, .9, 2.0, -1.15, .3, .30, seed=3, low=.7)
    o.lamp("sky hole", (HX, HY, 1.18), 330, (.76, .88, 1.), (2.3, 1.7), look=(HX - .1, HY + .25, -1.), spread=130)
    o.lamp("far hole", (1.25, 4.0, 1.18), 200, (.72, .86, 1.), (2.2, .8), look=(.7, 4.1, -1.), spread=130)
    o.lamp("cold front", (.75, .12, -.02), 58, (.80, .88, 1.), .8, look=(-.55, 1.7, -.20), spread=140)
    # ---- life: slow breath, the head follows the lines, fingers tap, the far hand goes over the edge of the lid and brings it down
    y, ph = 1.75, seed * 2.1
    Ry, Rz = (lambda a: rot((0, 1, 0), a)), (lambda a: rot((0, 0, 1), a))

    def pose(t):
        r, w = clk.reach(t), clk.after(t)
        lean = 8. * r * (1 - .55 * w) + .5 * sway(t, 7.7, ph)
        back = turn((-1.10, y, -.45), Ry(lean * .5))
        chest = turn((-1.12, y, .05), Ry(lean * .5) @ Rz(-3. * r * (1 - w)), back)
        yaw, nod = 2.6 * sway(t, 5.3, ph + 1), 1.1 * sway(t, 4.1, ph) + .7 * clk.tap(t) - lean * .55 - 9 * w
        neck = turn((-.58, y - .02, .36), Rz(yaw * .4) @ Ry(nod * .4), chest)
        head = turn((-.20, y - .06, .33), Rz(yaw * .6) @ Ry(nod * .6), neck)
        a, b_ = clk.tap(t, 0), clk.tap(t, 1)
        u0, f0, h0 = limb(S0, E0, H0, K0, K0 + (0, 0, .022 * a), chest, Ry(-5 * a))
        u1, f1, h1 = limb(S1, E1, H1, K1, goal(clk, L, t, K1 + (0, 0, .022 * b_), -.17), chest, Rz(-16 * r) @ Ry(-5 * b_ + 14 * r))
        return dict(back=back, chest=chest, neck=neck, head=head, u0=u0, f0=f0, h0=h0, u1=u1, f1=f1, h1=h1)
    B = Body(o, RIG, pose, [(np.array([-.84, y, .14]), np.array([.52, .56, .46]), .014, lambda t: breath(t, 5.6, ph))])
    B.hang("giant_body")
    B.hang("pines", anchor=pine_at)
    B.hang("beard moss")
    # snow falls, water falls, haze drifts
    fall, veer = np.random.default_rng(5).uniform(.62, 1.05, len(flakes)), np.random.default_rng(6).uniform(0, 6.283, (len(flakes), 2))
    sn_, V0, water, z0_, P0 = o.find("falling snow"), vs.astype("f4"), o.find("waterfall"), z0, np.stack([x0, y0], 1)

    def weather(t):
        s_ = t - 20.
        z = (flakes[:, 2] + 1.12 - fall * s_) % 2.29 - 1.12
        d = np.stack([.035 * np.sin(s_ * 1.7 + veer[:, 0]) - .035 * np.sin(veer[:, 0]), .035 * np.sin(s_ * 1.4 + veer[:, 1]) - .035 * np.sin(veer[:, 1]), z - flakes[:, 2]], 1)
        put(sn_, V0 + d[who].astype("f4"))
        z = (z0_ + 1.1 - 2.9 * s_) % 2.15 - 1.1
        l = np.minimum(L_, z + 1.12)
        put(water, np.stack([P0[:, :1] + 0 * k, P0[:, 1:] + 0 * k, z[:, None] - l[:, None] * k], -1).reshape(-1, 3))
        for nm in ("water veil 0", "FALL"), ("water veil 0", "FALL 2"):
            o.value(*nm, 2.6 * s_)
        for nm, v_ in (("snow haze", .05), ("snow haze far", .03), ("spray", .10)):
            o.value(nm, "DRIFT", v_ * s_)
    o.on(weather)
    return o.done(t)
