"""A very old tortoise in a den in the desert, one hard stripe of sun. Forms: build_tortoise.py"""
from wallb.kit import *

Y = 1.55
SC, PITCH = np.array([-.82, Y, -.36]), 13.
SR = rot((0, 1, 0), -PITCH)
SA = np.array([.76, .56, .58])
HC, HR = np.array([.44, Y - .04, .125]), rot((0, 1, 0), 16)


def m_sandstone(name, lo=(.27, .155, .085), hi=(.50, .33, .195), pale=(.60, .46, .31)):
    g = G(name)
    p, cav = g.obj(), g.attr("cav")
    x = g.xyz(p)
    lay = g.noise(g.comb(g.mul(x[0], .8), g.mul(x[1], .8), g.add(g.mul(x[2], 48), g.mul(g.noise(p, 1.2, 3), 7))), 1., 6, .7)
    c = g.mix(g.rng(lay, .25, .75, .15, .85), lo, hi)
    c = g.mix(g.mul(g.rng(g.noise(p, 2.4, 5, .6), .44, .68), .7), c, pale)
    c = g.mix(g.mul(g.rng(cav, -.15, -1.), .8), c, g.mix(1., c, (.42, .33, .27), "MULTIPLY"))
    gr = g.noise(p, 260, 3, .7)
    c = g.mix(g.mul(g.rng(gr, .45, .7), .35), c, g.mix(1., c, (.5, .45, .4), "MULTIPLY"))
    return g.out(g.bsdf(Base_Color=c, Roughness=.88, Specular_IOR_Level=.2, Normal=g.bump(g.add(g.mul(gr, .3), g.noise(p, 45, 5, .65)), .004, .6)))


def cactus(b, spines, c, r, h, ribs, rng, lean=(0, 0)):
    """ribbed column or ball with spines on the ribs"""
    n, k = 26, ribs * 8
    u = np.linspace(0, 1, n)
    pr = r * np.minimum(1, np.sqrt(np.clip(1 - (np.clip((u - (1 - min(1, r / h))) / min(1, r / h), 0, 1)) ** 2, 0, 1)) + 0) * np.interp(u, [0, .12, 1], [.72, 1, 1])
    a = np.linspace(0, 6.2832, k, endpoint=False)
    rr = 1 - .20 * np.abs(np.sin(a * ribs / 2)) ** .7
    axis = np.stack([c[0] + lean[0] * u ** 1.5 * h, c[1] + lean[1] * u ** 1.5 * h, c[2] + u * h], 1)
    V = axis[:, None] + (pr[:, None] * rr[None])[..., None] * np.stack([np.cos(a), np.sin(a), 0 * a], -1)[None]
    b.add(V.reshape(-1, 3), grid(n, k, close_v=True)[:, ::-1], rng.uniform(), np.stack(np.broadcast_arrays(rr[None], u[:, None]), -1).reshape(-1, 2))
    for j in range(ribs):
        an = 6.2832 * j / ribs
        for i in range(1, max(3, int(h / .016))):
            q = i / max(3, int(h / .016))
            f = q * (n - 1); i0 = min(int(f), n - 2)
            pp = np.interp(f, np.arange(n), pr)
            root = axis[i0] + (axis[i0 + 1] - axis[i0]) * (f - i0) + pp * np.array([np.cos(an), np.sin(an), 0])
            for _ in range(5):
                d = unit(np.array([np.cos(an), np.sin(an), .25 + 1.2 * max(0, q - .8)]) + rng.normal(0, .55, 3))
                spines.append(np.stack([root, root + d * rng.uniform(.009, .022)]))


def build(t, q="draft", seed=0):
    rng = np.random.default_rng(400 + seed)
    o = Room("tortoise", seed)
    stone = m_sandstone("den stone")
    o.npz("tortoise_den", stone)
    o.npz("tortoise_desk", m_sandstone("desk stone", (.24, .13, .07), (.52, .35, .20)))
    # ---- shell: horn plates with growth rings
    g = G("shell")
    p, cav, seam, who = g.obj(), g.attr("cav"), g.attr("seam"), g.attr("who")
    n1 = g.noise(p, 7, 5, .65)
    ring = g.n("TexWave", dict(wave_type="BANDS"), out=1, Vector=g.comb(g.add(g.mul(seam, 11.), g.mul(n1, .35)), 0., 0.), Scale=2.2, Distortion=.6)
    c = g.mix(g.rng(seam, .02, .34), (.115, .072, .036), (.050, .030, .016))
    c = g.mix(g.mul(ring, .45), c, (.20, .135, .070))
    c = g.mix(g.mul(g.rng(n1, .5, .7), .5), c, (.24, .185, .115))
    c = g.mix(g.rng(cav, -.05, -.8), c, (.030, .019, .012))
    nz = g.xyz(g.n("NewGeometry", out=1))[2]
    dust = g.mul(g.rng(nz, .25, .95), g.rng(g.noise(p, 5, 6, .7), .38, .62))
    c = g.mix(g.mul(dust, .72), c, (.40, .27, .16))
    c = g.mix(g.mul(g.rng(g.noise(p, 11, 5, .7, 1.), .62, .70), .8), c, (.33, .34, .24))
    h = g.add(g.mul(ring, .5), g.add(g.mul(g.noise(p, 60, 5, .7), .5), g.mul(n1, .3)))
    m = g.out(g.bsdf(Base_Color=c, Roughness=g.add(.42, g.mul(dust, .4)), Specular_IOR_Level=.4, Normal=g.bump(h, .0028, .8)))
    _, ds = o.npz("tortoise_shell", m)
    # ---- skin: dry, cracked, dusty in the folds
    g = G("tortoise skin", rest=True)
    p, cav = g.obj(), g.attr("cav")
    e = g.n("TexVoronoi", dict(feature="DISTANCE_TO_EDGE"), Vector=g.scale(p, (1, 1, 1)), Scale=85.)
    c = g.mix(g.rng(g.noise(p, 6, 5, .6), .35, .65), (.135, .088, .054), (.27, .195, .125))
    c = g.mix(g.rng(e, .10, .0), c, g.mix(1., c, (.38, .33, .30), "MULTIPLY"))
    c = g.mix(g.rng(cav, .0, -.9), c, (.060, .034, .022))
    c = g.mix(g.mul(g.rng(cav, .2, 1.), .5), c, (.40, .30, .20))
    h = g.add(g.mul(g.rng(e, 0, .12), .7), g.mul(g.noise(p, 230, 3), .4))
    m = g.out(g.bsdf(Base_Color=c, Roughness=.72, Specular_IOR_Level=.3, Subsurface_Weight=.12, Subsurface_Radius=(.012, .006, .003), Normal=g.bump(h, .0016, .9)))
    o.npz("tortoise_flesh", m)
    # eyes: dark, wet, heavy lids
    b, lid, shells = Bag(), Bag(), []
    for s in (-1, 1):
        c_ = HC + HR @ np.array([.050, s * .078, .018])
        b.add(*ball(c_, .0205, 24, 32))
        for sg, a0 in ((1, 0), (-1, 0)):
            V, F = ball((0, 0, 0), .0232, 16, 32)
            keep = V[:, 2] * sg > (.0045 if sg > 0 else .010)
            k2 = keep[F].all(1)
            Rl = HR @ rot((1, 0, 0), -s * 12)
            shells.append((lid.n, lid.n + len(V), c_, Rl[:, 1], sg))
            lid.add(V @ Rl.T + c_, F[k2])
    b.done(o, "eyes", m_plain("tortoise eye", (.010, .006, .004), .05, Coat_Weight=1., Coat_Roughness=.02))
    lid.done(o, "lids", m)
    # claws
    b = Bag()
    for i in range(5):
        y = Y - .26 + (i - 2) * .036
        b.tube(curve([(.425, y, -.385), (.475, y, -.378), (.520, y + .002, -.392), (.540, y + .003, -.408)], 14), np.linspace(.0145, .003, 14), 10, i * .1, squash=.7)
    for x, y in ((-.16, Y + .40), (-1.24, Y - .38), (-1.24, Y + .38)):
        for i in range(4):
            yy = y + (i - 1.5) * .055
            b.tube(curve([(x + .10, yy, -1.07), (x + .16, yy, -1.075), (x + .20, yy, -1.105)], 12), np.linspace(.020, .005, 12), 10, i * .1, squash=.7)
    b.done(o, "claws", m_wood("horn", (.050, .035, .022), (.26, .19, .12), 0))
    # ---- garden on the back: earth, stones, cacti
    up = SR[:, 2]

    def on_shell(u, v):
        """place on the dome over plan position u, v (-1..1)"""
        w = np.sqrt(max(0, 1 - u * u - v * v))
        return SC + SR @ (np.array([u, v, w]) * SA)
    ce, sp = Bag(), []
    for u, v, r, h, ribs in ((.02, -.10, .052, .22, 11), (.16, -.28, .060, .085, 14), (-.17, -.22, .042, .30, 9), (-.26, .05, .055, .16, 11), (.12, .12, .045, .24, 10), (-.06, -.40, .046, .062, 13), (.27, -.08, .034, .055, 12),
                             (-.36, -.26, .032, .11, 9), (-.10, .28, .055, .28, 10), (.02, -.28, .028, .040, 12), (-.44, -.05, .038, .055, 12), (.33, .16, .040, .10, 11)):
        P = on_shell(u, v)
        cactus(ce, sp, P - (0, 0, .012), r, h, ribs, rng, (rng.normal(0, .12), rng.normal(0, .08)))
        if h > .2:
            cactus(ce, sp, P + (r * .9, -.01, h * .42), r * .55, h * .42, 8, rng, (.35, 0))
    fl = Bag()                                                          # two of them are in flower
    for u, v, h in ((.16, -.28, .080), (-.06, -.40, .058)):
        c0 = on_shell(u, v) + (0, 0, h - .006)
        for i in range(16):
            a = i * 2.39996
            d = unit(np.array([np.cos(a), np.sin(a), .75 + .06 * i]))
            s_ = np.cross(d, (0, 0, 1.))
            L_ = .034 * rng.uniform(.8, 1.1)
            V = np.array([c0, c0 + d * L_ * .55 - s_ * .0055, c0 + d * L_, c0 + d * L_ * .55 + s_ * .0055])
            fl.add(V, [[0, 1, 2, 3]], rng.uniform())
    g = G("bloom")
    fl.done(o, "blooms", g.out(g.n("MixShader", i0=.4, i1=g.bsdf(Base_Color=g.mix(g.attr("tone"), (.62, .13, .17), (.74, .30, .28)), Roughness=.5), i2=g.n("BsdfTranslucent", Color=(.70, .20, .20)))), None, False)
    g = G("cactus")
    p, uv = g.obj(), g.xyz(g.uv())
    c = g.mix(g.rng(uv[0], .84, .99), (.040, .080, .036), (.16, .22, .105))
    c = g.mix(g.rng(g.noise(p, 22, 4), .55, .72), c, (.22, .17, .09))
    ce.done(o, "cacti", g.out(g.bsdf(Base_Color=c, Roughness=.5, Subsurface_Weight=.1, Subsurface_Radius=(.006, .01, .003), Normal=g.bump(g.noise(p, 90, 3), .001, .6))))
    o.hair("spines", np.array(sp), np.array([.0011, .0003]), m_plain("spine", (.62, .52, .36), .45))
    pr = rock_protos(rng, 6)
    n = 420
    uv_ = rng.normal(0, .24, (n, 2)) * (1.1, .95) + (-.04, -.06)
    P = np.array([on_shell(*np.clip(x, -.66, .66)) for x in uv_])
    v, f, _ = o.many("garden stones", pr, P, rand_rot(rng, n), rng.gamma(2, .0048, n) + .004)
    o.mesh("garden stones", v, f, stone, None, None, False)
    V, F, N = ds["V"].astype(float), ds["F"], ds["N"].astype(float)
    # ---- laptop: two baked tablets, keys pressed into the clay
    L = Laptop(o, (.98, 1.46, -.418), 47, 15, .62, .42, .42)
    g = G("baked clay")
    p = g.obj()
    c = g.mix(g.noise(p, 5, 5, .6), (.24, .115, .060), (.40, .22, .12))
    c = g.mix(g.rng(g.noise(p, 9, 6, .7), .56, .70), c, (.12, .062, .040))
    clay = g.out(g.bsdf(Base_Color=c, Roughness=.8, Normal=g.bump(g.noise(p, 70, 5, .65), .002, .7)))
    Bag().box((0, -.21, .020), (.62, .42, .040), .012, None, 0, 3, .008, 1, .03).done(o, "tablet below", clay, L.base)
    Bag().box((0, .018, .21), (.62, .036, .42), .012, None, 0, 3, .008, 2, .03).done(o, "tablet lid", clay, L.lid)
    K, px, py = L.keys(4, 11)
    kb, dk = Bag(), Bag()
    for i, k in enumerate(K):
        kb.box(k + (0, 0, .043), (px * .80, py * .76, .014), .0045, rot((0, 0, 1), rng.normal(0, 2)), rng.uniform(), 2, .002, i, .012)
        for _ in range(rng.integers(1, 4)):                                # wedge signs
            a = rng.choice([0, 90, 35])
            dk.box(k + (rng.normal(0, .009), rng.normal(0, .007), .0502), (.013, .0032, .0012), .0005, rot((0, 0, 1), a))
    kb.done(o, "clay keys", clay, L.base)
    dk.done(o, "wedge signs", m_plain("pressed", (.050, .024, .014), .9), L.base)
    clk = L.screen(13, t, mx=.035, z0=.045, z1=.375, strength=3.4)
    dolls(o, [(1.36 + .088 * i, 1.30 + .02 * i, -.424) for i in range(5)], [.055, .075, .10, .13, .17], (.60, .48, .30), (.42, .30, .19), (.20, .10, .045), (.10, .11, .055),
          lambda u, v: [(smooth(np.abs(((u * 5 + (v * 9 % 2 > 1) * .5) % 1) - .5), .42, .48) * (v < .6), (.03, .018, .010)), (smooth(np.hypot((np.abs(u) - .15), (v - .80) * 1.3), .035, .025), (.01, .008, .006))])
    b = Bag()                                                           # a gourd bowl with water
    b.lathe([(.001, .0), (.040, .0), (.068, .018), (.080, .046), (.076, .048), (.064, .022), (.038, .008), (.001, .008)], (.52, 1.86, -.424), 44, None, .5, .03, 1)
    b.done(o, "gourd", m_wood("gourd", (.12, .055, .022), (.36, .20, .085), 0, rough=.45))
    V, F = ball((.52, 1.86, -.392), 1, 4, 40, (.070, .070, .0004))
    o.mesh("water", V, F, m_plain("water", (.03, .035, .03), .03))
    # stones and sand on the floor, a bone dry branch
    n = 700
    P = np.stack([rng.uniform(-2, 2, n), rng.uniform(.15, 2.7, n), np.full(n, -1.09)], 1)
    v, f, _ = o.many("stones", pr, P, rand_rot(rng, n), rng.gamma(1.4, .012, n) + .004)
    o.mesh("stones", v, f, stone, None, None, False)
    # dust in the sun
    LP, TG, AL = np.array([-.62, .24, 1.12]), np.array([-.12, 1.42, -.02]), np.array([1.95, .15, -.52])
    d0 = unit(TG - LP)
    al = unit(AL - d0 * (AL @ d0))
    n = 1300
    th, k = np.radians(rng.uniform(-52, 52, n)), .75 + 1.9 * rng.uniform(0, 1, n) ** .6
    P = LP + (d0 * np.cos(th)[:, None] + al * np.sin(th)[:, None] + np.cross(d0, al) * rng.normal(0, .10, n)[:, None]) * k[:, None]
    P = P[(P[:, 1] > .12) & (P[:, 1] < 2.8) & (P[:, 2] > -1.05) & (np.abs(P[:, 0]) < 2)]
    v_dust, f = ball((0, 0, 0), 1, 5, 6)
    v, f, _ = o.many("dust", [(v_dust, f)], P, rand_rot(rng, len(P)), rng.uniform(.0004, .0011, len(P)))
    o.mesh("dust", v, f, m_plain("dust", (.8, .66, .48), .8))
    # the desert outside: a landscape drawn by build_dunes.py, on a sheet that goes round behind the den
    g = G("desert outside")
    im = bpy.data.images.get("dunes.exr") or bpy.data.images.load(f"{CACHE}/dunes.exr")
    im.colorspace_settings.name = "Linear Rec.709"
    e = g.out(g.n("Emission", Color=g.n("TexImage", dict(image=im, interpolation="Cubic", extension="EXTEND"), Vector=g.uv()), Strength=.74))
    e.cycles.emission_sampling = "NONE"
    c_ = np.linspace(0, np.pi / 2, 12)[1:-1]
    path = np.array([(-2.108, 2.98), (-2.108, 4.72)] + [(-1.608 - .5 * np.cos(x), 4.72 + .5 * np.sin(x)) for x in c_] + [(-1.608, 5.22), (1.608, 5.22)] + [(1.608 + .5 * np.sin(x), 4.72 + .5 * np.cos(x)) for x in c_] + [(2.108, 4.72), (2.108, 2.98)])
    u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    u = (u - u[-1] / 2) / 8.60 + .5
    n = len(path)
    V = np.vstack([np.column_stack([path, np.full(n, z)]) for z in (-1.17, 1.17)])
    o.mesh("outside", V, [[i, i + 1, i + 1 + n, i + n] for i in range(n - 1)], e, np.vstack([np.column_stack([u, np.full(n, v)]) for v in (0., 1.)]))
    o.lamp("sun through the roof", LP, 760, (1., .82, .58), .0025, "SPOT", look=TG, spread=125)
    slit(o, LP, TG, AL, 9.5)
    o.lamp("day outside", (.62, 3.05, .02), 48, (1., .88, .72), (1.9, .95), look=(.0, .6, -.15), spread=165)
    o.lamp("bounce", (-.3, .5, -1.02), 30, (1., .76, .56), 1.6, look=(-.2, 1.8, .4), spread=150)
    # ---- life: it breathes at the shoulders, the neck creeps out and in, the head turns; the chin pushes the lid shut
    NK = np.array([(-.38, Y, -.23), (-.18, Y - .01, -.19), (.04, Y - .02, -.115), (.22, Y - .03, .005), (.36, Y - .035, .105)])
    f_ = HR[:, 0]
    rig = Rig({"still": [((-.42, Y - .34, -.36), (-.18, Y - .42, -.42), .165, .135), ((-.18, Y - .42, -.42), (.10, Y - .36, -.40), .135, .108), ((-.42, Y + .34, -.36), (-.22, Y + .40, -.62), .165, .145), ((-.22, Y + .40, -.62), (-.16, Y + .40, -1.1), .14, .13),
                         ((-1.3, Y, -.6), (-.6, Y, -.55), .44, .44), ((-1.24, Y - .36, -.7), (-1.24, Y - .38, -1.1), .18, .15), ((-1.24, Y + .36, -.7), (-1.24, Y + .38, -1.1), .18, .15)],
               "n1": [(NK[0], NK[1], .21, .17)], "n2": [(NK[1], NK[2], .17, .128)], "n3": [(NK[2], NK[3], .128, .11), (NK[3], NK[4], .11, .104)], "head": [(HC - f_ * .03, HC + f_ * .16, .105, .070)],
               "paw": [((.12, Y - .35, -.40), (.34, Y - .27, -.375), .105, .09), ((.34, Y - .27, -.375), (.53, Y - .26, -.40), .085, .06)]})
    ph = seed * 1.9
    chin = HC + HR @ np.array([.105, .0, -.080])

    def pose(t):
        r, w = clk.reach(t), clk.after(t)
        d = np.array([.86, -.05, .42]) * .020 * sway(t, 6.4, ph) + np.array([0, .012 * sway(t, 8.7, ph + 1), .010 * sway(t, 4.9, ph)])
        yaw, nod = 5.5 * sway(t, 7.3, ph + .6), 1.6 * sway(t, 5.2, ph) + 1.2 * clk.tap(t, 0)
        go = L.edge(t, -.10, y=.02) + np.array([0, 0, .012]) - chin + np.array([0, 0, .13 * np.sin(np.pi * r)])
        d = d * (1 - r) + go * r + np.array([-.05, .02, .16]) * w
        yaw, nod = yaw * (1 - r) - 8 * r, nod * (1 - r) + 5 * r - 11 * w
        k = lambda q: (np.eye(3), d * q)
        return {"n1": k(.10), "n2": k(.38), "n3": k(.76), "head": turn(NK[4], rot((0, 0, 1), yaw) @ rot((0, 1, 0), nod), shift=d), "paw": turn((.10, Y - .36, -.40), rot((0, 1, 0), -5.0 * clk.tap(t)))}
    air = lambda t: breath(t, 4.6, ph)
    B = Body(o, rig, pose, [(np.array([-.40, Y - .34, -.36]), np.array([.24, .20, .20]), .013, air), (np.array([-.40, Y + .34, -.36]), np.array([.24, .20, .20]), .013, air), (NK[0], np.array([.30, .26, .24]), .009, air)])
    B.hang("tortoise_flesh")
    B.hang("eyes", bone="head")

    def lids(P, t):
        P, k = P.copy(), clk.wink(t, 2.3)
        for i0, i1, c, ax, sg in shells:
            P[i0:i1] = (P[i0:i1] - c) @ rot(ax, k * (58 if sg > 0 else -30)).T + c
        return P
    B.hang("lids", bone="head", before=lids)
    B.hang("claws")
    # dust drifts through the sun
    V0 = rest_of(o.find("dust"))[0]
    D_ = np.repeat(rng.normal(0, 1, (len(V0) // len(v_dust), 3)), len(v_dust), 0).astype("f4")
    ob = o.find("dust")
    o.on(lambda t: put(ob, V0 + D_ * (.010 * (t - 20)) + np.stack([.02 * np.sin(t * .9 + D_[:, 1] * 3), 0 * D_[:, 0], .02 * np.sin(t * .7 + D_[:, 0] * 3) - .012 * (t - 20)], 1).astype("f4")))
    return o.done(t)
