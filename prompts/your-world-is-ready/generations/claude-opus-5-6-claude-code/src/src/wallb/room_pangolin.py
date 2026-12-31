"""A pangolin in a brick kiln, light of embers. It has rolled forward so far that it is almost a ball. Form: build_pangolin.py"""
from wallb.kit import *
from wallb.build_pangolin_lines import HEAD, HR, SPINE, SRAD, Y

hd = lambda q: HEAD + np.asarray(q, float) @ HR.T


def scale_proto(rng, n=9, m=7):
    """one horn plate 1 long, root at 0, tip at +X, outside +Z; ribs run lengthwise"""
    u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(-1, 1, 2 * m + 1), indexing="ij")
    w = np.interp(u, [0, .25, .55, .8, .95, 1], [.36, .47, .50, .38, .15, .02])
    z = .085 * u - .16 * (v * w) ** 2 * 2 + .012 * np.cos(v * 22) * smooth(u, 0, .3) * smooth(u, 1., .75) + .02 * np.sin(u * 3)
    top = np.stack([u, v * w, z], -1).reshape(-1, 3)
    bot = np.stack([u * .985, v * w * .97, z - .030 * (1 - .75 * u)], -1).reshape(-1, 3)
    k = 2 * m + 1
    F = [grid(n, k), grid(n, k, base=n * k)[:, ::-1]]
    e = np.concatenate([np.arange(k), np.arange(1, n) * k + k - 1, (n - 1) * k + np.arange(k - 2, -1, -1), np.arange(n - 2, 0, -1) * k])
    F.append(np.stack([e, e + n * k, np.roll(e, -1) + n * k, np.roll(e, -1)], 1))
    uv = np.stack([u, v * .5 + .5], -1).reshape(-1, 2)
    return np.vstack([top, bot]), np.vstack(F), np.vstack([uv, uv])


def scales_on(rng, line, rad, step, around, phi_max, size, out, lift=9):
    """rows of plates over the back of a tube. phi 0 = the side that looks along out (n,3); returns places, turnings, sizes"""
    T = unit(np.gradient(line, axis=0))
    U = unit(out - T * (out * T).sum(1, keepdims=True))
    S = np.cross(T, U)
    P, R, Sc = [], [], []
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    s, row = 0., 0
    while s < L[-1]:
        i = min(np.searchsorted(L, s), len(line) - 2)
        r = np.interp(s, L, rad)
        sz = size(s / L[-1])
        n = max(5, int(round(2 * np.pi * r / (sz * around))))
        for j in range(n):
            ph = (j + .5 * (row % 2)) / n * 2 * np.pi - np.pi + rng.normal(0, .02)
            if abs(ph) > phi_max(s / L[-1]):
                continue
            N_ = np.cos(ph) * U[i] + np.sin(ph) * S[i]
            c = lerp(line[i], line[i + 1], (s - L[i]) / max(L[i + 1] - L[i], 1e-6)) if s >= L[i] else line[i]
            X = T[i]
            Y_ = np.cross(N_, X)
            M = np.stack([X, Y_, N_], 1) @ rot((0, 1, 0), -lift + rng.normal(0, 2)) @ rot((0, 0, 1), rng.normal(0, 3.5)) @ rot((1, 0, 0), rng.normal(0, 3))
            P.append(c + N_ * r * .985); R.append(M); Sc.append(sz * rng.uniform(.94, 1.07))
        s += sz * step
        row += 1
    return np.array(P), np.array(R), np.array(Sc)


def build(t, q="draft", seed=0):
    rng = np.random.default_rng(600 + seed)
    o = Room("pangolin", seed)
    still = q == "still"
    # ---- the kiln: walls and a barrel vault of old bricks, each its own
    g = G("kiln brick")
    p, tone = g.obj(), g.attr("tone")
    c = g.mix(tone, (.105, .038, .022), (.26, .105, .055))
    c = g.mix(g.rng(g.noise(p, 7, 6, .7), .46, .66), c, (.070, .040, .030))
    c = g.mix(g.mul(g.rng(g.noise(p, 2.1, 5, .65), .48, .68), .85), c, (.022, .017, .015))
    c = g.mix(g.mul(g.rng(g.noise(p, 13, 5, .7), .62, .70), .5), c, (.42, .34, .27))
    h = g.add(g.mul(g.noise(p, 55, 5, .7), .7), g.mul(g.noise(p, 14, 4), .5))
    brick = g.out(g.bsdf(Base_Color=c, Roughness=g.add(.62, g.mul(g.noise(p, 9, 3), .3)), Specular_IOR_Level=.3, Normal=g.bump(h, .0045, .9)))
    b = Bag()
    BL, BH, BD, J_ = .23, .074, .055, .010
    DY = 2.85
    # profile of the kiln across: straight walls to z .15, then an arch
    a0 = np.linspace(0, 1, 60)
    prof = [(-2.085, -1.19), (-2.085, .30)] + [(-2.085 * np.cos(a), .30 + .82 * np.sin(a)) for a in np.linspace(.0, np.pi, 80)[1:-1]] + [(2.085, .30), (2.085, -1.19)]
    prof = resample(np.array([(x, 0, z) for x, z in prof]), 4000)
    Ls = np.r_[0, np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))]
    n = int(Ls[-1] / (BH + J_))
    for i in range(n):
        k = np.searchsorted(Ls, (i + .5) * Ls[-1] / n)
        c_, tn = prof[k], unit(prof[min(k + 3, 3999)] - prof[max(k - 3, 0)])
        nn = np.array([-tn[2], 0, tn[0]])                                 # out of the room
        nn = nn * (1 if nn @ (c_ - (0, 0, -.1)) > 0 else -1)
        R = np.stack([(0, 1, 0), tn, nn], 1)
        if np.linalg.det(R) < 0:
            R[:, 0] *= -1
        for j in range(13):
            y = .055 + BL / 2 + j * (BL + J_) - (BL / 2 if i % 2 else 0)
            w = BL
            if y - BL / 2 < .055:
                w = y + BL / 2 - .055; y = .055 + w / 2
            if w < .03 or y > DY:
                continue
            b.box(c_ + (0, y, 0) + nn * (rng.normal(0, .0016) - .002), (w, BH, BD), .0045, R @ rot(rng.normal(0, 1, 3), rng.normal(0, .22)), rng.uniform() ** 1.3, 2, .0035, i * 50 + j, .06)
    GX, GZ, GR = .22, -.16, .50                                          # mouth of the fire in the back wall
    for i in range(29):                                                    # back wall
        z = -1.19 + (i + .5) * (BH + J_)
        if z > 1.145:
            continue
        for j in range(20):
            x = -2.2 + (j + .5 * (i % 2)) * (BL + J_)
            if abs(x) > 2.0:
                continue
            if np.hypot(x - GX, max(z - GZ, 0)) < GR + .06 and z < GZ + GR + .06:
                continue
            b.box((x, DY + .03 + rng.normal(0, .004), z), (BL, BH, .07), .007, rot(rng.normal(0, 1, 3), rng.normal(0, .8)), 0, 2, .0035, i * 77 + j, .06)
            b.A[-1] = np.full(len(b.V[-1]), rng.uniform() ** 1.3)
    for i in range(15):                                                    # arch over the fire
        a = np.pi * (i + .5) / 15
        R = np.stack([(0, 1, 0), (np.sin(a), 0, -np.cos(a)), (np.cos(a), 0, np.sin(a))], 1)
        b.box((GX + (GR + .05) * np.cos(a), DY + .0, GZ + (GR + .05) * np.sin(a)), (.14, .080, .12), .007, R, rng.uniform() ** 1.3, 2, .0035, i, .06)
    for i in range(20):                                                    # floor of flat bricks
        for j in range(14):
            if abs(-2.12 + (i + .5 * (j % 2)) * .235) > 2.0:
                continue
            b.box((-2.12 + (i + .5 * (j % 2)) * .235, .055 + .1 + j * .205, -1.155 + rng.normal(0, .003)), (.225, .195, .05), .007, rot(rng.normal(0, 1, 3), rng.normal(0, .9)), rng.uniform() ** 1.3, 2, .003, i * 31 + j, .06)
    b.done(o, "bricks", brick)
    g = G("mortar")
    mo = g.out(g.bsdf(Base_Color=g.mix(g.noise(g.obj(), 6, 5), (.045, .034, .028), (.13, .10, .080)), Roughness=.95, Normal=g.bump(g.noise(g.obj(), 60, 5), .005, 1.)))
    tn = unit(np.gradient(prof[::20], axis=0))
    nn = np.stack([-tn[:, 2], 0 * tn[:, 0], tn[:, 0]], 1)
    nn = nn * np.sign((nn * (prof[::20] + (0, 0, .1))).sum(1, keepdims=True))
    pv = (prof[::20] - nn * .0215)[:, [0, 2]]
    k = len(pv)
    vv = np.vstack([np.column_stack([pv[:, 0], np.full(k, .058), pv[:, 1]]), np.column_stack([pv[:, 0], np.full(k, DY + .06), pv[:, 1]])])
    o.mesh("mortar", vv, [[i, i + 1, i + 1 + k, i + k] for i in range(k - 1)], mo)
    gx, gz = np.meshgrid(np.linspace(-2.1, 2.1, 121), np.linspace(-1.19, 1.19, 69), indexing="ij")
    vv = np.stack([gx.ravel(), np.full(gx.size, DY + .004), gz.ravel()], 1)
    f = grid(121, 69)
    m_ = vv[f].mean(1)
    f = f[~((np.hypot(m_[:, 0] - GX, np.maximum(m_[:, 2] - GZ, 0)) < GR + .02) & (m_[:, 2] < GZ + GR))]
    o.mesh("mortar behind", *compact(vv, f), mo)
    # spandrels above the arch, cut open at the front
    top = np.vstack([np.column_stack([pv[:, 0] * 1.017, np.full(k, .056), np.minimum(pv[:, 1] + .012, 1.19)]), np.column_stack([np.clip(pv[:, 0] * 1.05, -2.12, 2.12), np.full(k, .056), np.full(k, 1.192)])])
    o.mesh("spandrel", top, [[i, i + 1, i + 1 + k, i + k] for i in range(k - 1)], mo)
    # ---- fire
    g = G("embers")
    p, tone = g.obj(), g.attr("tone")
    k_ = g.rng(g.add(g.noise(p, 13, 5, .7), g.mul(g.sub(tone, .5), .35)), .42, .72)
    em = g.ramp(k_, [(0, (0, 0, 0)), (.35, (.10, .006, .0)), (.7, (1., .16, .015)), (1, (1., .46, .10))])
    s = g.bsdf(Base_Color=(.022, .018, .016), Roughness=.9, Emission_Color=em, Emission_Strength=9., Normal=g.bump(g.noise(p, 40, 4), .005, 1.))
    ember = g.out(s)
    ember.cycles.emission_sampling = "NONE"
    pr = rock_protos(rng, 6, 9)
    n = 330
    P = np.stack([rng.normal(GX, .24, n), rng.uniform(DY - .10, DY + .55, n), 0 * rng.uniform(0, 1, n)], 1)
    P[:, 2] = -1.11 + rng.uniform(0, 1, n) * .30 * np.exp(-((P[:, 0] - GX) / .28) ** 2)
    v, f, idn = o.many("embers", pr, P, rand_rot(rng, n), rng.uniform(.028, .062, n))
    o.mesh("embers", v, f, ember, None, {"tone": rng.uniform(0, 1, n)[idn]}, False)
    fb = Bag().box((GX, DY + .68, -.36), (1.3, .05, 1.65), .01)
    fb.box((GX - .60, DY + .37, -.36), (.05, .7, 1.65), .01).box((GX + .60, DY + .37, -.36), (.05, .7, 1.65), .01).box((GX, DY + .37, .44), (1.3, .7, .05), .01)
    g = G("glowing brick")                                               # the inside of the fire box glows itself, hottest low down
    p = g.obj()
    x = g.xyz(p)
    h_ = g.add(g.mul(g.sub(.42, x[2]), .72), g.mul(g.sub(g.noise(p, 3.5, 4, .6), .5), 1.1))
    em = g.ramp(h_, [(0, (.05, .006, .002)), (.45, (.42, .060, .010)), (1, (1., .30, .055))])
    s = g.bsdf(Base_Color=(.05, .025, .018), Roughness=.9, Emission_Color=em, Emission_Strength=2.4, Normal=g.bump(g.noise(p, 30, 5), .006, 1.))
    m = g.out(s)
    m.cycles.emission_sampling = "NONE"
    fb.done(o, "fire box", m)
    # ---- pangolin: skin, then hundreds of plates
    g = G("pangolin skin", rest=True)
    p, cav = g.obj(), g.attr("cav")
    c = g.mix(g.rng(g.noise(p, 8, 5), .35, .65), (.105, .074, .058), (.21, .150, .118))
    c = g.mix(g.rng(cav, 0, -.8), c, (.09, .050, .036))
    skin = g.out(g.bsdf(Base_Color=c, Roughness=.6, Subsurface_Weight=.15, Subsurface_Radius=(.01, .005, .003), Normal=g.bump(g.noise(p, 120, 4), .0012, .8)))
    o.npz("pangolin_body", skin)
    sp = curve(np.column_stack([SPINE, SRAD]), 260)
    line, rad = sp[:, :3], sp[:, 3]
    ss_ = np.linspace(0, 1, 260)
    out = unit(line - np.array([-.60, Y, -.36])) * (1 - smooth(ss_, .60, .74))[:, None] + np.array([.0, -.45, .9]) * smooth(ss_, .60, .74)[:, None]
    protos = [scale_proto(rng) for _ in range(1)]
    PP, RR, SS, RE = [], [], [], []
    # the back: U of the first point has to look outwards (up), so turn the frames by hand
    size = lambda s: np.interp(s, [0, .08, .22, .40, .58, .75, .92, 1], [.050, .075, .125, .165, .165, .140, .085, .050])
    a = scales_on(rng, line, rad, .46, .80, lambda s: np.interp(s, [0, .1, .2, .55, .68, 1], [1.5, 1.75, 1.95, 1.95, 2.6, 3.2]), size, out)
    PP.append(a[0]); RR.append(a[1]); SS.append(a[2]); RE.append(np.full(len(a[0]), .11))
    for s in (-1, 1):                                                     # arms and legs
        for pts, rd, sz in (([(-.42, Y + s * .25, .10), (-.22, Y + s * .34, -.16), (.04, Y + s * .23, -.325)], [.155, .110, .078], .072), ([(-.78, Y + s * .26, -.62), (-.46, Y + s * .34, -.70), (-.40, Y + s * .32, -1.0)], [.205, .160, .115], .10)):
            l = curve(np.column_stack([pts, rd]), 60)
            a = scales_on(rng, l[:, :3], l[:, 3], .44, .72, lambda s_: 2.2, lambda s_: sz * (1 - .3 * s_), np.tile((-.35, s * 1., .55), (60, 1)))
            PP.append(a[0]); RR.append(a[1]); SS.append(a[2]); RE.append(np.full(len(a[0]), .035))
    P, R, S = np.vstack(PP), np.vstack(RR), np.concatenate(SS)
    RE = np.concatenate(RE)
    k_ = P[:, 2] > -1.12
    P, R, S, RE = P[k_], R[k_], S[k_], RE[k_]
    # plates lie on the real skin: lift every root over the highest point of the hide under it
    from mathutils.kdtree import KDTree
    Vb = np.load(f"{CACHE}/pangolin_body.npz")["V"].astype(float)
    Vb = Vb[::3]
    kd = KDTree(len(Vb))
    for i, p_ in enumerate(Vb):
        kd.insert(p_, i)
    kd.balance()

    def seat(P, R, S, reach):
        """lifts every plate onto the hide: first along its own direction out of the body, then over the bumps under it"""
        for i in range(len(P)):
            n_ = R[i][:, 2]
            q_ = Vb - P[i]
            up_ = q_ @ n_
            m_ = (np.abs(up_) < reach[i]) & (((q_ - up_[:, None] * n_) ** 2).sum(1) < max(.35 * S[i], .016) ** 2)
            if m_.any():
                P[i] = P[i] + n_ * up_[m_].max()
            hit = [x[1] for x in kd.find_range(P[i] + R[i][:, 0] * S[i] * .3, S[i] * .55)]
            if hit:
                P[i] = P[i] + n_ * (np.percentile((Vb[hit] - P[i]) @ n_, 80) + .002)
        return P
    P = seat(P, R, S, RE)
    v0, f0, uv0 = protos[0]
    v, f, idn = o.many("plates", [(v0, f0)], P, R, S)
    plate_at = P[idn]
    v[:, 2] = np.maximum(v[:, 2], -1.186)                                  # the lowest lie flat on the floor
    g = G("horn plate", rest=True)
    p, uv, tone = g.obj(), g.xyz(g.uv()), g.attr("tone")
    rib = g.noise(g.comb(g.mul(uv[0], 1.1), g.mul(uv[1], 26), g.mul(tone, 40)), 1., 4, .6)
    c = g.mix(g.rng(uv[0], .15, .95), (.036, .019, .010), (.215, .120, .052))
    c = g.mix(g.mul(g.rng(rib, .42, .68), .55), c, g.mix(1., c, (.40, .36, .32), "MULTIPLY"))
    c = g.mix(g.mul(tone, .5), c, (.10, .065, .042))
    c = g.mix(g.rng(uv[0], .90, 1.), c, (.36, .25, .14))
    c = g.mix(g.mul(g.rng(g.noise(p, 6, 6, .7), .52, .72), .30), c, (.20, .150, .115))
    m = g.out(g.bsdf(Base_Color=c, Roughness=g.add(.22, g.mul(g.rng(g.noise(p, 30, 4), .35, .65), .22)), Specular_IOR_Level=.6, Normal=g.bump(rib, .0022, .8)))
    o.mesh("plates", v, f, m, np.tile(uv0, (len(P), 1)), {"tone": rng.uniform(0, 1, len(P))[idn]})
    # head: small plates on the brow, a dark eye, ear, long claws, tongue to the space bar
    db = np.load(f"{CACHE}/pangolin_body.npz")
    blink = seat_eyes(o, "eyes", db["V"].astype(float), db["N"].astype(float), [hd((.070, s * .075, .020)) for s in (-1, 1)], .0165, m_plain("pangolin eye", (.010, .006, .005), .05, Coat_Weight=1., Coat_Roughness=.02), skin, HR[:, 2], HR[:, 0], .30, .34)
    Hl = curve([(-.20, Y - .005, .205), HEAD, hd((.090, 0, .0))], 40)
    a = scales_on(rng, Hl, np.linspace(.115, .066, 40), .42, .74, lambda s_: 1.45 - .55 * s_, lambda s_: .056 - .024 * s_, np.tile(HR[:, 2], (40, 1)), lift=-9)
    v, f, idn = o.many("brow", [(v0 * (-1, 1, 1), f0[:, ::-1])], seat(a[0], a[1], a[2] * .8, np.full(len(a[0]), .08)), a[1], a[2])
    o.mesh("brow plates", v, f, m, np.tile(uv0, (len(a[0]), 1)), {"tone": rng.uniform(0, 1, len(a[0]))[idn]})
    b = Bag()
    KEY = np.array([.32, 1.47, -.365])
    for s in (-1, 1):
        for i, (dy, L_) in enumerate(((-.040, .8), (0, 1.15), (.038, .9))):
            a_ = np.array([.165, Y + s * .19 + dy, -.350])
            e = a_ + np.array([.155 * L_, -.02 * s, -.020])
            b.tube(curve([a_, a_ + (.05 * L_, 0, .040), a_ + (.115 * L_, -.012 * s, .036), e], 20), np.linspace(.0155, .0030, 20), 12, i * .2, squash=.75)
        for i in range(4):
            y = Y + s * .32 + (i - 1.5) * .038
            b.tube(curve([(-.20, y, -1.10), (-.14, y, -1.09), (-.09, y, -1.128)], 12), np.linspace(.015, .004, 12), 10, i * .2, squash=.75)
    b.done(o, "claws", m_wood("claw horn", (.075, .050, .032), (.30, .22, .14), 0))
    tip = np.array([.345, 1.44, -.372])
    lick = np.array([hd((.285, 0, -.016)), hd((.315, .002, -.045)), (.300, 1.50, -.22), (.300, 1.465, -.335), tip + (-.02, .01, .008), tip])
    b = Bag().tube(curve(lick, 50), np.linspace(.0062, .0040, 50), 12)
    b.done(o, "tongue", m_plain("tongue", (.42, .13, .12), .18, Subsurface_Weight=.4, Subsurface_Radius=(.01, .003, .002), Coat_Weight=.8, Coat_Roughness=.06))
    # ears, and thin pale hair on cheeks, throat and belly between the plates
    b = Bag()
    for s in (-1, 1):
        b.add(*ball(hd((-.030, s * .088, .018)), 1, 14, 18, (.020, .009, .026), HR))
    b.done(o, "ears", skin)
    db = np.load(f"{CACHE}/pangolin_body.npz")
    V, F, N = db["V"].astype(float), db["F"], db["N"].astype(float)
    qh = (V - HEAD) @ HR
    w = ((qh[:, 0] > -.14) & (qh[:, 0] < .20) & (np.linalg.norm(qh[:, 1:], axis=1) < .13)) * smooth(-qh[:, 2], -.055, .0) + .25 * ((np.linalg.norm(V - (-.50, Y, -.20), axis=1) < .36) & (V[:, 0] > -.55))
    r2 = np.random.default_rng(78)
    P, f, B = roots(V, F, 5200 if still else 2600, r2, w + 1e-9)
    Nn = unit(at(f, B, N))
    T = unit(np.array([-.8, 0, -.5]) - Nn * (Nn @ np.array([-.8, 0, -.5]))[:, None])
    o.again("belly hair") or fur(o, "belly hair", P, Nn, T, .030, (.20, .14, .10), (.56, .46, .36), 3, .006, .00035, m_fur("belly hair", .35, .6), r2, 5, .2, .3, .5, .25, sink=.001)
    # ---- desk: an iron plate on piled bricks
    b = Bag().box((.85, 1.50, -.435), (1.70, .84, .030), .006, None, 0, 2, .004, 1, .05)
    g = G("scaled iron")
    p = g.obj()
    k_ = g.noise(p, 24, 6, .75)
    iron = g.out(g.bsdf(Base_Color=g.mix(g.rng(k_, .44, .64), (.060, .055, .052), (.105, .045, .024)), Metallic=g.rng(k_, .64, .46), Roughness=g.add(.36, g.mul(g.rng(k_, .4, .6), .45)), Normal=g.bump(k_, .003, .7)))
    b.done(o, "iron plate", iron)
    b = Bag()
    for x0 in (.28, 1.42):
        for i in range(8):
            for j in range(3):
                b.box((x0 + rng.normal(0, .006), 1.24 + j * .245 + (.06 if i % 2 else 0) + rng.normal(0, .005), -1.09 + i * .080), (.24, .23, .073), .008, rot((0, 0, 1), rng.normal(0, 2)), rng.uniform() ** 1.3, 2, .004, i * 9 + j, .06)
    b.done(o, "brick legs", brick)
    b = Bag()                                                            # tongs and a poker lean on the wall, clay cups dry on the plate
    for x, k in ((1.86, 0), (1.93, 1)):
        b.tube([(x - .10, 2.45, -1.12), (x - .02, 2.62, -.3), (x + .03, 2.74, .32)], .011, 10)
        b.tube(curve([(x + .03, 2.74, .32), (x + .035, 2.75, .38), (x + .07, 2.75, .40), (x + .08, 2.74, .35)], 14), .010, 10)
    b.done(o, "tongs", iron)
    b = Bag()
    for i, (x, y, r_, h_) in enumerate(((1.60, 1.70, .050, .085), (1.48, 1.80, .042, .070), (.10, 1.80, .046, .080))):
        b.lathe([(.001, 0), (r_ * .7, 0), (r_ * .95, h_ * .35), (r_, h_ * .8), (r_ * .98, h_), (r_ * .88, h_), (r_ * .86, h_ * .5), (r_ * .6, h_ * .1), (.001, h_ * .1)], (x, y, -.420), 44, None, .2 + i * .2, .02, i)
    g = G("raw clay")
    b.done(o, "cups", g.out(g.bsdf(Base_Color=g.mix(g.noise(g.obj(), 14, 5), (.20, .12, .085), (.42, .29, .21)), Roughness=.85, Normal=g.bump(g.noise(g.obj(), 60, 4), .0015, .6))))
    # laptop: two flat fire bricks, keys of coal
    L = Laptop(o, (.76, 1.47, -.418), 46, 15, .62, .42, .42)
    Bag().box((0, -.21, .018), (.62, .42, .036), .008, None, .35, 3, .005, 1, .03).done(o, "tile below", brick, L.base)
    Bag().box((0, .018, .21), (.62, .034, .42), .008, None, .55, 3, .005, 2, .03).done(o, "tile lid", brick, L.lid)
    K, px, py = L.keys(4, 11)
    kb = Bag()
    for i, k_ in enumerate(K):
        kb.box(k_ + (0, 0, .042), (px * .78, py * .74, .018), .004, rot((0, 0, 1), rng.normal(0, 4)), rng.uniform(), 1, .004, i, .012)
    kb.box((0, -.21 * 1.62, .042), (.26, .034, .016), .004, None, .5, 1, .003, 99, .02)
    kb.done(o, "coal keys", m_plain("coal", (.012, .011, .011), .38), L.base)
    clk = L.screen(21, t, mx=.034, z0=.045, z1=.375, strength=4., scene=None if seed else "snow")
    dolls(o, [(1.14 + .088 * i, 1.36 + .02 * i, -.420) for i in range(5)], [.055, .075, .10, .13, .165], (.60, .46, .26), (.40, .26, .17), (.26, .055, .028), (.05, .06, .075),
          lambda u, v: [(smooth(np.abs((((u * 6 + (np.floor(v * 14) % 2) * .5) % 1) - .5) + 0) + ((v * 14) % 1) * .5, .62, .50) * (v < .60), (.17, .10, .045)), (smooth(np.hypot((np.abs(u) - .13), (v - .80)), .022, .014), (.01, .008, .006))])
    # ---- light
    o.lamp("embers", (GX, DY - .02, -.42), 150, (1., .38, .10), (.85, .95), look=(GX - .25, 1.2, -.35), spread=165)
    o.lamp("fire in front", (-.10, .20, -1.08), 74, (1., .50, .20), .55, look=(-.25, 1.9, .05), spread=150)
    o.lamp("flue", (.75, .45, .98), 32, (.72, .82, 1.), .40, look=(-.4, 1.7, .0), spread=110)
    mist(o, "smoke", 2.62, -1.7, 1.9, -1.1, 1.0, .10, (1., .80, .62), 1.3, 5)
    # ---- life: quick breath under the plates, a sniffing nose, the tongue taps and slips away; the far claws draw the lid shut; the fire flickers
    ph = seed * 2.3
    arms = [np.array([(-.42, Y + s * .25, .10), (-.22, Y + s * .34, -.16), (.04, Y + s * .23, -.325), (.335, Y + s * .19, -.37)]) for s in (-1, 1)]
    SP, SR_ = SPINE, SRAD
    fw = HR[:, 0]
    bones = {"still": [(SP[i], SP[i + 1], SR_[i], SR_[i + 1]) for i in range(5, 10)] + [((-.78, Y + s * .26, -.62), (-.46, Y + s * .34, -.70), .205, .16) for s in (-1, 1)] + [((-.46, Y + s * .34, -.70), (-.40, Y + s * .32, -1.05), .16, .115) for s in (-1, 1)],
             "back": [(SP[2], SP[3], .30, .345), (SP[3], SP[4], .345, .38)], "neck": [(SP[1], SP[2], .165, .25)], "head": [(HEAD - fw * .07, HEAD + fw * .06, .115, .10), (HEAD + fw * .06, HEAD + fw * .28, .09, .035)]}
    for i, (S, E_, H_, K_) in enumerate(arms):
        bones.update({f"u{i}": [(S, E_, .15, .11)], f"f{i}": [(E_, H_, .11, .078)], f"h{i}": [(H_ + (.05, 0, 0), K_, .08, .05)]})
    rig = Rig(bones)
    Ry, Rz = (lambda a: rot((0, 1, 0), a)), (lambda a: rot((0, 0, 1), a))

    def pose(t):
        r, w = clk.reach(t), clk.after(t)
        back = turn((-1.02, Y, -.40), Ry(6. * r * (1 - .6 * w) + .3 * sway(t, 5.3, ph)))
        sniff = max(0., sway(t, 1.9, ph + .5)) * np.sin(6.283 * 5.2 * t) * .55
        yaw, nod = 3.2 * sway(t, 3.9, ph) + 5 * w, 1.3 * sway(t, 2.9, ph + 2) + sniff + .6 * clk.tap(t) - 4 * r - 9 * w
        neck = turn((-.46, Y, .24), Rz(yaw * .35) @ Ry(nod * .4), back)
        head = turn((-.16, Y - .01, .19), Rz(yaw * .65) @ Ry(nod * .6), neck)
        T = dict(back=back, neck=neck, head=head)
        for i, (S, E_, H_, K_) in enumerate(arms):
            a = clk.tap(t, i)
            if i:
                go, R = goal(clk, L, t, K_ + (0, 0, .022 * a), -.20, .022, .10), Rz(-20 * r) @ Ry(-8 * a + 16 * r)
            else:
                go, R = K_ + (0, 0, .022 * a) + np.array([-.09, -.02, .012]) * r, Ry(-8 * a)
            T[f"u{i}"], T[f"f{i}"], T[f"h{i}"] = limb(S, E_, H_, K_, go, back, R, 1.3)
        return T
    air = lambda t: breath(t, 2.9, ph)
    B = Body(o, rig, pose, [(np.array([-.62, Y, -.06]), np.array([.46, .42, .44]), .012, air)])
    B.hang("pangolin_body")
    B.hang("plates", anchor=plate_at)
    B.hang("belly hair")
    B.hang("claws")
    for nm in ("brow plates", "eyes", "ears"):
        B.hang(nm, bone="head")
    B.hang("eyes lids", bone="head", before=lambda P, t: blink(P, clk.wink(t, 1.5)))
    tg = o.find("tongue")

    def tongue(t):
        A, b_ = B.at(t)["head"]
        p, k = lick.copy(), 1 - .97 * float(ss(t, 20.34, 20.62))
        p[:2] = p[:2] @ A.T + b_
        p[2] = p[2] + .5 * (A @ lick[2] + b_ - lick[2])
        p[3:] += np.array([-.006, 0, .020]) * clk.tap(t) * np.array([.5, .8, 1.])[:, None]
        c = curve(p, 200)
        x = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
        c = np.stack([np.interp(np.linspace(0, x[-1] * k, 50), x, c[:, j]) for j in range(3)], 1)
        put(tg, Bag().tube(c, np.linspace(.0062, .0040, 50) * (.3 + .7 * k), 12).V[0])
    o.on(tongue)

    def fire(t):
        o.glow("embers", flicker(t, 3 + seed, .20))
        o.glow("fire box", flicker(t, 3 + seed, .16))
        o.glow("fire in front", flicker(t - .04, 3 + seed, .24))
        o.value("smoke", "DRIFT", .12 * (t - 20.3))
    o.on(fire)
    return o.done(t)
