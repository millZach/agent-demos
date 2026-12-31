"""A walrus in a room of ice that glows blue from behind. Forms: build_walrus.py"""
from wallb.kit import *

Y = 1.55
HEAD = np.array([-.13, Y - .04, .375])
HR = rot((0, 0, 1), -12) @ rot((0, 1, 0), 24)
hd = lambda q: HEAD + np.asarray(q, float) @ HR.T

# the bones, the same places as in build_walrus.py
SP = np.array([(-1.45, Y, -.93), (-1.22, Y, -.62), (-1.02, Y, -.22), (-.86, Y, .10), (-.62, Y - .01, .34), (-.36, Y - .02, .40)])
S0, E0, H0, K0 = np.array([(-.62, Y - .40, .02), (-.42, Y - .52, -.24), (-.18, Y - .47, -.385), (.19, Y - .37, -.40)])
S1, E1, H1, K1 = np.array([(-.62, Y + .38, .02), (-.44, Y + .50, -.24), (-.18, Y + .44, -.385), (.18, Y + .33, -.40)])
fw = HR[:, 0]
RIG = Rig({"still": [(SP[0], SP[1], .24, .44), (SP[1], SP[2] - (0, 0, .10), .44, .50), ((-.90, Y, -.80), (-.86, Y, -.66), .50, .50), ((-1.7, Y - .4, -1.04), (-1.3, Y - .3, -1.04), .12, .12), ((-1.8, Y + .34, -1.04), (-1.4, Y + .26, -1.04), .12, .12)],
           "chest": [(SP[2], SP[3], .52, .48), (SP[3], SP[4], .48, .385), ((-.80, Y, -.30), (-.76, Y, -.22), .42, .42)], "neck": [(SP[4] + (.06, 0, .02), SP[5], .35, .27)],
           "head": [(HEAD - fw * .02, HEAD + fw * .20, .20, .13)], "u0": [(S0, E0, .18, .155)], "f0": [(E0, H0, .155, .105)], "h0": [(H0 + (.06, 0, 0), K0, .10, .07)],
           "u1": [(S1, E1, .18, .155)], "f1": [(E1, H1, .155, .105)], "h1": [(H1 + (.06, 0, 0), K1, .10, .07)]}, apart=[({"f1", "h1"}, {"still", "chest"})])


def m_ice(name, deep=(.020, .085, .135), clear=(.32, .52, .60), snow=.55):
    """old ice: dark blue where it is clear, white where air and frost sit"""
    g = G(name)
    p, cav = g.obj(), g.attr("cav")
    nz = g.xyz(g.n("NewGeometry", out=1))[2]
    crack = g.n("TexVoronoi", dict(feature="DISTANCE_TO_EDGE"), Vector=g.v("ADD", g.scale(p, (1., 1., 1.)), g.v("SCALE", g.noise(p, 2.5, 3, color=True), s=.35)), Scale=2.6)
    bub = g.noise(p, 34, 4, .7)
    c = g.mix(g.rng(g.noise(p, 1.9, 5, .6), .35, .68), deep, clear)
    w = g.m_("MAXIMUM", g.mul(g.mul(g.rng(crack, .016, .0), g.rng(g.noise(p, 1.7, 3), .42, .62)), .65), g.mul(g.rng(bub, .60, .74), .6))
    c = g.mix(w, c, (.70, .80, .84))
    fr = g.mul(g.rng(g.add(g.add(g.mul(nz, .5), g.mul(g.noise(p, 4, 6, .7), .9)), g.mul(cav, .10)), .62, .84), snow * 1.8)
    c = g.mix(fr, c, (.78, .85, .90))
    s = g.bsdf(Base_Color=c, Roughness=g.add(.08, g.mul(g.add(fr, g.mul(w, .5)), .5)), Subsurface_Weight=.7, Subsurface_Radius=(.03, .10, .15), Subsurface_Scale=1., IOR=1.31, Specular_IOR_Level=.6,
               Normal=g.bump(g.add(g.mul(g.noise(p, 40, 4, .6), .4), g.mul(fr, g.noise(p, 300, 2))), .003, .6))
    return g.out(s)


def build(t, q="draft", seed=0):
    rng = np.random.default_rng(500 + seed)
    o = Room("walrus", seed)
    ice = m_ice("ice")
    o.npz("walrus_room", ice)
    o.npz("walrus_desk", m_ice("ice desk", (.02, .13, .22), (.34, .58, .68), .35))
    # ---- hide
    g = G("walrus hide", rest=True)
    p, cav = g.obj(), g.attr("cav")
    n1 = g.noise(p, 3.2, 6, .65)
    c = g.mix(g.rng(n1, .34, .66), (.115, .060, .040), (.27, .165, .115))
    c = g.mix(g.mul(g.rng(g.noise(p, 8, 5, .7, .8), .55, .68), .7), c, (.36, .22, .17))
    c = g.mix(g.rng(cav, .05, -.8), c, (.055, .026, .020))
    c = g.mix(g.mul(g.rng(cav, .25, 1.), .45), c, (.42, .31, .24))
    e = g.n("TexVoronoi", dict(feature="DISTANCE_TO_EDGE"), Vector=g.scale(p, (1, 1, 1.5)), Scale=75.)
    nz = g.xyz(g.n("NewGeometry", out=1))[2]
    frost = g.mul(g.rng(g.add(g.mul(nz, .6), g.mul(g.noise(p, 9, 6, .75), .8)), .80, 1.02), .8)
    c = g.mix(frost, c, (.72, .78, .82))
    h = g.add(g.mul(g.rng(e, 0, .16), .6), g.mul(g.noise(p, 160, 4, .7), .5))
    m = g.out(g.bsdf(Base_Color=c, Roughness=g.add(g.mul(g.noise(p, 12, 4), .3), .38), Specular_IOR_Level=.45, Subsurface_Weight=.12, Subsurface_Radius=(.02, .008, .005), Normal=g.bump(h, .0022, .9)))
    _, d = o.npz("walrus_body", m, rig=RIG)
    V, F, N, part, cav = (d[k].astype(float) if k != "F" else d[k] for k in ("V", "F", "N", "part", "cav"))
    # short bristly coat, only seen at the edges
    n = 26000 if q == "still" else 9000
    P, f, B = roots(V, F, n, rng, np.where(part == 3, .1, 1.))
    Nn = unit(at(f, B, N))
    T = np.array([-.5, 0, -1.])
    k_ = P[:, 2] > -1.12
    P, f, B, Nn = P[k_], f[k_], B[k_], Nn[k_]
    T = unit(T - Nn * (Nn @ T)[:, None])
    o.again("bristles") or fur(o, "bristles", P, Nn, T, .016, (.16, .095, .062), (.40, .30, .22), 6, .006, .00022, m_fur("walrus bristle", .3, .5), rng, 4, .2, .35, .1, .2, sink=.001)
    # eyes
    blink = seat_eyes(o, "eyes", None, None, [hd((.084, s * .150, .050)) for s in (-1, 1)], .0215, m_plain("walrus eye", (.018, .008, .006), .05, Coat_Weight=1., Coat_Roughness=.02), m, HR[:, 2], HR[:, 0], 0., .42,
              exact=lambda w: unit(HR @ np.array([.25, np.sign((w - HEAD) @ HR[:, 1]), .10])))
    # tusks: from under the pads down to the keys
    b = Bag()
    for s in (-1, 1):
        tip = np.array([.335, 1.485 + s * .055, -.365])
        a0, a1 = hd((.150, s * .070, -.090)), hd((.185, s * .080, -.200))
        P = curve([a0, a1, lerp(a1, tip, .5) + (.045, s * .012, 0), tip], 48)
        b.tube(P, np.interp(np.linspace(0, 1, 48), [0, .3, .85, .97, 1], [.034, .032, .021, .013, .007]) * (1 + .03 * noise(P, 30, 1)), 22, s * .2, squash=1.25)
    g = G("tusk")
    p, uv = g.obj(), g.xyz(g.uv())
    k = g.noise(g.comb(g.mul(uv[0], 4.), g.mul(uv[1], 40), 0.), 1.2, 4)
    c = g.mix(g.rng(k, .35, .7), (.66, .55, .38), (.40, .28, .15))
    c = g.mix(g.rng(uv[0], .16, .02), c, (.22, .12, .07))
    b.done(o, "tusks", g.out(g.bsdf(Base_Color=c, Roughness=.32, Subsurface_Weight=.3, Subsurface_Radius=(.012, .008, .005), Normal=g.bump(k, .0015, .6))))
    # whiskers, rows of stiff quills with frost on them
    W_, rr, fr = [], [], []
    for s in (-1, 1):
        for i in range(9):
            for j in range(11):
                a, e = (i - 4) / 4, (j - 5) / 5
                q0 = np.array([.150 + .118 * np.sqrt(max(.05, 1 - .75 * a * a - .7 * e * e)), s * (.072 + .092 * a), -.055 - .078 * e])
                dr = unit(np.array([.75, s * (.35 + .75 * a), -.75 - .35 * e]) + rng.normal(0, .10, 3))
                L_ = rng.uniform(.055, .125)
                u = np.linspace(0, 1, 7)[:, None]
                W_.append(hd(q0 + dr * L_ * u + np.array([.10, 0, -.32]) * L_ * u ** 2))
                rr.append(np.linspace(.0021, .0009, 7))
                if rng.uniform() < .8:
                    for _ in range(7):
                        fr.append((W_[-1][rng.integers(2, 7)] + rng.normal(0, .0015, 3), .0010 + .0030 * rng.uniform() ** 2))
    o.hair("whiskers", np.array(W_), np.array(rr), m_plain("quill", (.62, .50, .32), .3, Subsurface_Weight=.3))
    v, f = ball((0, 0, 0), 1, 6, 8)
    v, f, _ = o.many("frost", [(v * (1, 1, 1.3), f)], np.array([x[0] for x in fr]), rand_rot(rng, len(fr)), np.array([x[1] for x in fr]))
    o.mesh("frost", v, f, m_plain("frost", (.86, .90, .93), .6, Subsurface_Weight=.4))
    # ---- laptop: two sheets of ice in a frame of driftwood
    L = Laptop(o, (.72, 1.50, -.425), 34, 15, .64, .42, .42)
    wood = m_wood("driftwood", (.10, .085, .070), (.34, .30, .25), .5)
    sheet = m_ice("ice sheet", (.03, .15, .24), (.36, .60, .70), .30)
    Bag().box((0, -.21, .018), (.62, .40, .036), .010, None, 0, 3, .006, 1, .03).done(o, "sheet below", sheet, L.base)
    Bag().box((0, .016, .215), (.62, .030, .40), .010, None, 0, 3, .006, 2, .03).done(o, "sheet lid", sheet, L.lid)
    b = Bag()
    for s in (-1, 1):
        b.tube([(s * .312, .016, .0), (s * .316, .018, .22), (s * .310, .014, .435)], [.015, .013, .012], 12, s * .3)
    b.tube([(-.33, .016, .425), (0, .018, .432), (.33, .014, .422)], [.012, .014, .012], 12, .5)
    b.done(o, "frame", wood, L.lid)
    K, px, py = L.keys(4, 11)
    kb = Bag()
    for i, k in enumerate(K):                                            # keys: walrus teeth and shell pieces
        kb.box(k + (0, 0, .042), (px * .76, py * .72, .020), .006, rot((0, 0, 1), rng.normal(0, 4)), rng.uniform(), 2, .003, i, .012)
    g = G("bone")
    kb.done(o, "bone keys", g.out(g.bsdf(Base_Color=g.mix(g.attr("tone"), (.34, .29, .20), (.62, .56, .44)), Roughness=.4)), L.base)
    clk = L.screen(17, t, mx=.030, z0=.040, z1=.400, y=-.004, strength=4.2, tint=(1., .93, .82), scene=None if seed else "dunes")
    dolls(o, [(1.12 + .092 * i, 1.40 + .02 * i, -.430) for i in range(5)], [.06, .08, .105, .135, .175], (.62, .60, .52), (.36, .20, .14), (.06, .11, .16), (.28, .06, .035),
          lambda u, v: [(smooth(np.hypot((np.abs(u) - .06) * 1.1, v - .755), .075, .06), (.50, .36, .26)), (smooth(np.abs(np.abs(u) - .06), .022, .014) * (v < .745) * (v > .56), (.80, .76, .62)), (smooth(np.hypot((np.abs(u) - .15), v - .83), .028, .018), (.01, .008, .008))])
    # clams, some opened, on the edge of the desk
    b = Bag()
    for i, (x, y, a, op) in enumerate(((.16, 1.12, 20, 0), (.27, 1.09, -50, 1), (.36, 1.16, 100, 0), (.23, 1.17, 10, 1), (1.02, 1.16, 60, 1))):
        for s in ((1, -1) if not op else (-1,)):
            u, v = np.meshgrid(np.linspace(0, 1, 12), np.linspace(-1, 1, 25), indexing="ij")
            rr = .046 * u
            th = v * 1.75
            P = np.stack([rr * np.cos(th), rr * np.sin(th) * 1.15, s * (.018 * (1 - u ** 2.2) + .0012 * np.cos(u * 60))], -1).reshape(-1, 3)
            b.add(P @ rot((0, 0, 1), a).T + (x, y, -.414), grid(12, 25), i * .2)
    g = G("clam")
    w_ = g.noise(g.obj(), 130, 3)
    b.done(o, "clams", g.out(g.bsdf(Base_Color=g.mix(g.rng(w_, .35, .65), (.20, .17, .14), (.62, .58, .50)), Roughness=.42)))
    # breath in the cold
    for k, (x, z, w_, a) in enumerate(((.20, .20, .22, .30), (.36, .14, .30, .20), (.55, .16, .36, .11))):
        mist(o, f"breath {k}", 1.40 + .02 * k, x - w_ / 2, x + w_ / 2, z - w_ * .42, z + w_ * .55, a * 2.2, (.92, .96, 1.), 5., 7 + k, puff=True)
    # icicles along the front of the roof and behind
    b = Bag()
    for i in range(120):
        x, y = rng.uniform(-2.0, 2.0), rng.choice([rng.uniform(.12, .5), rng.uniform(1.8, 2.8)])
        L_ = rng.gamma(1.6, .07) + .03
        z = 1.05 - .28 * smooth(abs(x), 1.2, 2.1)
        zz = np.linspace(0, 1, 12)
        b.tube(np.stack([x + .004 * np.sin(zz * 9), 0 * zz + y, z - zz * L_], 1), (.006 + .11 * L_) * (1 - zz) ** .8 * (1 + .12 * np.sin(zz * 30)) + .0015, 10)
    b.done(o, "icicles", ice)
    # ---- the glow behind the ice: day through metres of it
    o.lamp("day in the ice", (.75, 2.86, .30), 85, (.42, .74, 1.), (2.6, 1.5), look=(.1, .8, .0), spread=150)
    o.lamp("blue edge", (-1.75, 2.5, .75), 46, (.50, .78, 1.), .8, look=(-.7, 1.5, .1), spread=120)
    o.lamp("snow light in front", (1.0, .15, 1.0), 62, (.80, .90, 1.), .9, look=(-.45, 1.5, .0), spread=120)
    # ---- life: heavy breath that shows in the cold, the tusks nod on the keys; the far flipper goes over the lid while the head is thrown back
    ph = seed * 1.3 + 2
    Ry, Rz = (lambda a: rot((0, 1, 0), a)), (lambda a: rot((0, 0, 1), a))

    def pose(t):
        r, w = clk.reach(t), clk.after(t)
        up = float(ss(t, clk.start - .62, clk.start - .04)) * (1 - .45 * w)      # the tusks leave the keyboard before the lid comes
        air = breath(t, 4.2, ph)
        chest = turn((-1.02, Y, -.50), Ry(8. * r * (1 - .5 * w) - .7 * air + .35 * sway(t, 6.7, ph)) @ Rz(-5 * r * (1 - w)))
        neck = turn((-.66, Y, .32), Ry(-12. * up - .5 * air), chest)
        yaw = 1.0 * sway(t, 5.1, ph + 1) * (1 - up) + 3.5 * sway(t, 3.7, ph) * w
        head = turn((-.30, Y - .02, .39), Rz(yaw + 8 * up) @ Ry(-1.0 * clk.tap(t) - 25. * up), neck, np.array([-.065, .0, .042]) * up)
        a = clk.tap(t, 1)
        u0, f0, h0 = limb(S0, E0, H0, K0, K0 + (0, 0, .014 * a), chest, Ry(-3 * a), 1.4)
        u1, f1, h1 = limb(S1, E1, H1, K1, goal(clk, L, t, K1, -.20, .02, .12, .012), chest, Rz(-14 * r) @ Ry(12 * r), 1.42)
        return dict(chest=chest, neck=neck, head=head, u0=u0, f0=f0, h0=h0, u1=u1, f1=f1, h1=h1)
    B = Body(o, RIG, pose, [(np.array([-.80, Y, -.05]), np.array([.50, .52, .50]), .016, lambda t: breath(t, 4.2, ph))])
    B.hang("walrus_body")
    # the far flipper hangs together with the belly in the sculpted form and is open behind when it is lifted: an arm inside it, hidden while it rests
    ax = curve(np.array([S1 + (-.10, -.12, .02), S1, E1, H1, H1 + (.10, -.03, -.004)]), 60)
    b = Bag().tube(ax, np.interp(np.linspace(0, 1, 60), [0, .25, .55, .85, 1], [.165, .175, .146, .094, .050]), 36)
    v = b.V[0]
    b.V[0] = v + unit(v - np.repeat(np.vstack([ax[:1], ax, ax[-1:]]), 36, 0)) * (.012 * noise(v, 7, 3) + .006 * noise(v, 22, 4))[:, None]
    b.done(o, "arm inside", m)
    B.hang("arm inside", anchor=np.repeat(np.vstack([ax[:1], ax, ax[-1:]]), 36, 0))
    B.hang("bristles")
    for nm in ("eyes", "tusks", "whiskers", "frost"):
        B.hang(nm, bone="head")
    B.hang("eyes lids", bone="head", before=lambda P, t: blink(P, clk.wink(t, 2.1)))

    def cold(t):
        for k, a in enumerate((.30, .20, .11)):
            o.value(f"breath {k}", "AMOUNT", a * 2.2 * (.30 + 1.15 * exhale(t - .22 * k, 4.2, ph)))
            o.value(f"breath {k}", "DRIFT", .10 * (t - 20.3))
    o.on(cold)
    return o.done(t)
