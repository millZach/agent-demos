# Run by build.py. Her house: 157 m long, 43 m high, 32 m deep. hull.blend is its upper middle; here the same ring frames (every 5.6 m), decks (every 3.55 m), pipes and plates go on to both ends and down to the keel.
BAY, DECK = 5.6, 3.55; XL, XR = 2.8 + BAY * -17, 2.8 + BAY * 11; HL, HR, HB = 2.8 + BAY * -7, 2.8 + BAY * 4, -22.
S_ = np.arange(-85, 60.001, .01); K_ = np.where(np.abs(S_) < 1., 0., 1 / R_FACE); K_ = np.where((S_ > Z1) & (S_ < Z1 + TURN * R_EDGE), 1 / R_EDGE, K_); K_ = np.where(S_ > Z1 + TURN * R_EDGE, 1 / 60., K_); LOW, RL = -38., 2.4; TL = math.radians(90) - 37. / R_FACE; K_ = np.where((S_ < LOW) & (S_ > LOW - TL * RL), 1 / RL, K_); K_ = np.where(S_ <= LOW - TL * RL, 0., K_)
i0_ = np.argmin(np.abs(S_)); T_ = np.cumsum(K_) * .01; T_ -= T_[i0_]; Y_ = np.cumsum(np.sin(T_)) * .01; Y_ -= Y_[i0_]; Zz = np.cumsum(np.cos(T_)) * .01; Zz -= Zz[i0_]
def onhouse(v):
    """hull.bend(), but with a keel: below 38 m the wall turns under the ship"""
    v = np.asarray(v, float); t = np.interp(v[:, 1], S_, T_); return np.stack([v[:, 0], WALL_OUT + np.interp(v[:, 1], S_, Y_) - v[:, 2] * np.cos(t), np.interp(v[:, 1], S_, Zz) + v[:, 2] * np.sin(t)], 1)
hset = lambda bag, piece, at=(0, 0, 0), **k: B[bag].add(lay(piece, onhouse, at), **k)
print("house: bottom z", round(float(np.interp(LOW - TL * RL, S_, Zz)), 1), "y there", round(float(np.interp(LOW - TL * RL, S_, Y_)) + WALL_OUT, 1), "roof end", [round(float(np.interp(34, S_, q)), 1) for q in (Y_, Zz)])

# skin under the plates
def sheet(x0, x1, s): X, Z = np.meshgrid(np.linspace(x0, x1, max(2, int((x1 - x0) / 5.6) + 1)), s); m_, n_ = X.shape; hset("dark", (np.stack([X, Z, np.full(X.shape, -.05)], 2).reshape(-1, 3), [ring_faces(m_, n_, False)], 0.))
up_s = np.r_[np.linspace(HB, Z1, 14), np.linspace(Z1, Z1 + TURN * R_EDGE, 12)[1:], np.linspace(Z1 + TURN * R_EDGE + 1, 34, 10)]; low_s = np.r_[np.linspace(LOW - TL * RL - 22, LOW - TL * RL, 5), np.linspace(LOW - TL * RL, LOW, 12)[1:], np.linspace(LOW, HB, 8)[1:]]
sheet(XL, HL, up_s); sheet(HR, XR, up_s); sheet(XL, XR, low_s)

# plates and windows, field by field
rows_up = [-22., -18.8, -16.7, -15.25, -13.15, -11.7, -9.6, -8.15, -6.05, -4.6, -2.5, -1.05, 1.05, 2.25, 3.5]; rows_low = [-38., -36.55, -34.45, -33., -30.9, -29.45, -27.35, -25.9, -23.8, -22.]; DECKS = [-DECK * k for k in range(0, 11) if k != 6]
soil = lambda x, z: math.sin(x * .55 + 1.3) * math.sin(z * .7 + x * .2 + .5)
def hcells(r, x0, x1, z0, z1, big=3.1):
    w, d = x1 - x0, z1 - z0
    if w > big or (w > 1.7 and r.random() < .34): c = x0 + w * r.uniform(.32, .68); return hcells(r, x0, c, z0, z1, big) + hcells(r, c, x1, z0, z1, big)
    if d > 2.4 or (d > 1.1 and r.random() < .22): c = z0 + d * r.uniform(.35, .65); return hcells(r, x0, x1, z0, c, big) + hcells(r, x0, x1, c, z1, big)
    return [(x0, x1, z0, z1)]
def hplate(r, x0, x1, z0, z1, gen, nz=2, gap=.004):
    w, d = x1 - x0 - 2 * gap, z1 - z0 - 2 * gap; h = .008 + .010 * r.random(); odd = r.random(); odd = -1.05 if odd < .11 else (.60 if odd > .93 else 0.); v, f, e = slab(w, d, -.05, h, .004, nz); hset("plate", (v, f, e), (x0 + gap, z0 + gap, 0), tone=r.normal(0, .30) + .35 * soil(x0, z0) + odd, wh=(w, d, gen), local=v.copy())
def hage(r, x, z): q = soil(x, z) + r.normal(0, .36); return 0 if q < .50 else (1 if q < 1.0 else 2)
RIM = lathe([(.640, 0.), (.640, .022), (.563, .0285), (.556, .043), (.470, .0485), (.444, 0.), (.428, -.020)], 36, rub=.02); aa = np.arange(24) * 2 * math.pi / 24; GLS = (np.r_[[(0, 0, 0)], np.c_[.435 * np.cos(aa), .435 * np.sin(aa), 0 * aa]], [np.array([(0, 1 + i, 1 + (i + 1) % 24) for i in range(24)])], 0.)
COVER = lathe([(.0001, .062), (.30, .050), (.47, .052), (.555, .040), (.612, .026), (.60, .0)], 36, rub=.02)
WINS = []
def port(r, x, z, light=.10):
    WINS.append((x, z))
    hset("part", RIM, (x, z, .004), tone=r.normal(-.05, .4)); q = r.random()
    if q < .16: hset("part", COVER, (x, z, .04), tone=r.normal(-.1, .4))
    elif q < .16 + light: hset("lit", GLS, (x, z, -.012), tone=r.normal(-.1, .3), local=GLS[0] / .435)
    else: hset("glass", GLS, (x, z, -.012))
for k in range(-17, 11):
    x0, x1 = 2.8 + BAY * k + .10, 2.8 + BAY * (k + 1) - .10; rows = rows_low + ([] if HL - .5 < (x0 + x1) / 2 < HR + .5 else rows_up[1:])
    for j, (z0, z1) in enumerate(zip(rows[:-1], rows[1:])):
        r = np.random.default_rng(50000 + 1000 * (k + 20) + j); dk = next((z for z in DECKS if abs(z0 - (z - 1.05)) < .06), None); cuts = sorted({x0 + o + 2.7 for o in ((-1.4, 1.4) if r.random() < .3 else (0.,)) if r.random() < .55}) if dk is not None else []; a = x0
        for x in cuts + [None]:
            e = x1 if x is None else x - 1.05
            if e - a > .12: [hplate(r, *c, hage(r, c[0], c[2])) for c in hcells(r, a, e, z0, z1)]
            if x is not None: hset("plate", holed(2.095, .60, -.028, .0105, .003, .16, 48), (x, dk, 0), tone=r.normal(.1, .3), wh=(2.095, 2.095, hage(r, x, dk)), local=holed(2.095, .64, 0, 0, .003, .16, 48)[0] + (1.0475, 1.0475, 0)); port(r, x, dk); a = x + 1.05
    r = np.random.default_rng(51000 + k)
    if not HL - .5 < (x0 + x1) / 2 < HR + .5:
        z = Z1 - .05
        for d in (1.42, 1.33, 2.4, 2.6, 3., 4., 6., 8.): [hplate(r, *c, hage(r, c[0], 6.), 6 if d < 1.5 else 2) for c in hcells(r, x0, x1, z, z + d, 4.2)]; z += d
    z = LOW - TL * RL
    for c in hcells(r, x0, x1, z + .05, LOW, 4.): hplate(r, *c, 0, 8)
    for d in (3.2, 4., 5., 6.): [hplate(r, *c, hage(r, c[0], 3.)) for c in hcells(r, x0, x1, z - d, z, 4.2)]; z -= d
# ring frames
prof_ = [(-.105, 0.), (-.105, .012), (-.014, .014), (-.012, .150), (-.080, .152), (-.080, .164), (.080, .164), (.080, .152), (.012, .150), (.014, .014), (.105, .012), (.105, 0.)]
for k in range(-17, 12):
    x = 2.8 + BAY * k; inner = HL - .1 < x < HR - .1; z = np.r_[LOW - TL * RL - 18, np.linspace(LOW - TL * RL, LOW, 14), np.linspace(LOW, HB, 8)[1:]]; z = z if inner else np.r_[z, np.arange(HB + 1.4, Z1, 1.4), np.linspace(Z1, Z1 + TURN * R_EDGE + 3., 20)]; hset("part", bar(prof_, z, x), tone=rng.normal(0, .3))
# the two gable walls, each with a thick edge
yp = np.interp(np.arange(LOW - TL * RL - 20, 34, .5), S_, Y_) + WALL_OUT; zp = np.interp(np.arange(LOW - TL * RL - 20, 34, .5), S_, Zz)
f_ = (S_ > LOW - TL * RL) & (S_ < Z1 + TURN * R_EDGE); r__ = (S_ > Z1) & (S_ < 34.); ZB, ZT = float(Zz[f_].min()), float(Zz[r__].max()); BACK = 31.
def gable(x, s):
    """the plates follow the outline: every row begins at the wall's front, the top row ends at the roof"""
    def f(p):
        u = p[:, 0] if s > 0 else 32. - p[:, 0]; z0 = ZB + p[:, 1] / 48. * (ZT - ZB); y0 = np.interp(z0, Zz[f_], Y_[f_]) + WALL_OUT; y = y0 + u / 32. * (BACK - y0); zt = np.interp(y - WALL_OUT, Y_[r__], Zz[r__]); return np.stack([x + s * p[:, 2], y, ZB + p[:, 1] / 48. * (zt - ZB)], 1)
    poly = np.c_[yp, zp]; B["dark"].add((np.c_[np.full(len(poly), x - .35 * s), poly], [np.arange(len(poly))[None, :]], 0.)); tiles(f, 0, 32, 0, 48, (5.6, 3.55), 700 + int(x), .12); B["part"].add(tube(np.c_[np.full(len(poly), x), poly], .55, 8)); panes(f, np.arange(6, 28, 5.6), np.arange(12, 44, 7.1), lit=.2, seed=5 + int(x) + 200, rate=.5)
gable(XR, 1); gable(XL, -1); BOX += [(XL, HL, -.6, 31, -38, 6), (HR, XR, -.6, 31, -38, 6)]
# pipes, wrapped main, cable tray: the same lines as on hull.blend
for (z, h, r_, j) in zip((2.42, 2.63, 2.80, 3.06), (.275, .245, .235, .325), (.062, .040, .030, .105), (2.9, 4.1, 3.3, 5.6)):
    for a, b in ((XL - 1.5, -36.02), (22.02, XR + 1.5)):
        X = [a]; R_ = [r_]
        for q in np.arange(a + 1.3, b - .4, j): X += [q - .05, q - .049, q + .049, q + .05]; R_ += [r_, r_ * 1.6, r_ * 1.6, r_]
        X, R_ = ar(X + [b]), ar(R_ + [r_]); hset("wrap" if r_ > .1 else "pipe", tube(np.c_[X, z + .006 * np.sin(X * 1.7 + r_ * 90), h + .004 * np.sin(X * 2.3)], R_, 12), tone=rng.normal(0, .3))
for x in np.r_[np.arange(XL, -36, 1.4), np.arange(22.6, XR, 1.4)]: hset("part", move(box(.05, .86, .30, .004), (x, 2.74, .01)), tone=rng.normal(-.2, .4))
for a, b in ((XL, -36.), (22., XR)): hset("dark", move(box(b - a, .19, .05, .004), ((a + b) / 2, 2.10, .012)))
# things with a job: heat exchangers in a row, a stand pipe, lockers, a long tank below, a sick bay that was added later, galleries
UNITS = []
def unit(x, z, w, d, h, turn=0, bag="part"): UNITS.append((x, z, w, d)); hset(bag, move(box(w, d, h, .03), (x, z, .01), turn), tone=rng.normal(-.1, .5)); hset("dark", move(box(w * .8, d * .7, .02, .004), (x, z, .012 + h), turn)); [hset("part", move(box(w * .8, .035, .05, .004), (x, z + d * .7 * (j / 8. - .5), .012 + h), turn), tone=-.3) for j in range(9)]
for i in range(5): unit(33. + 3.5 * i, -19.4, 2.5, 1.9, .75 + .05 * (i == 3))
for i in range(4): unit(-77. + 2.6 * i, -4.9, 1.9, 1.3, .55)
for i in range(3): unit(44. + 3.1 * i, -8.9, 2.2, 1.1, .50)
for i in range(6): unit(-20. + 2.3 * i, -25.0, 1.7, 1.2, .45)
for x, a, b, r_, h in ((29.6, 2.4, -38, .42, .85), (30.7, -6, -38, .28, .70), (-44.5, 2.2, -30, .38, .8), (55.5, 2.4, -16, .30, .6), (-83., 1.8, -37, .30, .65)): z = np.linspace(a, b, 30); hset("pipe", tube(np.c_[np.full(30, x), z, np.full(30, h)], r_, 12), tone=rng.normal(-.2, .3)); [hset("part", move(box(r_ * 3.2, .22, h, .02), (x, q, .01))) for q in np.arange(b + 1.5, a, 5.3)]; [hset("part", tube([(x, q - .09, h), (x, q - .088, h), (x, q + .088, h), (x, q + .09, h)], (r_, r_ * 1.42, r_ * 1.42, r_), 16), tone=rng.normal(-.2, .4)) for q in np.arange(b + 3.1, a, 5.3)]; [hset("wrap", tube([(x, q, h), (x, q + L_, h)], r_ * 1.10, 14), tone=rng.normal(-.2, .3)) for q, L_ in zip(rng.uniform(b + 1, a - 6, 3), rng.uniform(1.5, 5., 3))]
LT = onhouse([[6.5, -30.2, 2.6]])[0]; B["white"].add(turned([(.001, 0), (1.0, .15), (1.75, .7), (2.08, 1.6), (2.08, 24.4), (1.75, 25.3), (1.0, 25.85), (.001, 26.)], *LT, 48, rub=.05), tone=-.4, local=np.full((8 * 48, 3), 500.) if False else None)
tiles(drum(8.1, LT[1], LT[2], 2.09), 0, 22.8, -math.pi, math.pi, (4.4, 2.3), 66, .012, (.90, .05, .03, .01, .01), bag="white", gap=.006, scale=(1., 2.09), nv=6, deep=.03, tone=-.2)
for q, w in ((9.2, 1.1), (22.1, .5)): B["ochre"].add(turned([(2.112, 0), (2.125, .02), (2.125, w - .02), (2.112, w)], q, LT[1], LT[2], 64), tone=-.3)
for q in np.arange(8.5, 32, 4.4): a = np.linspace(0, 2 * math.pi, 40); hset("lattice", tube(np.c_[np.full(40, q), -30.2 + 2.18 * np.cos(a), 2.6 + 2.18 * np.sin(a)], .07, 6)); hset("part", move(box(.5, 4.6, 1.2, .05), (q, -30.2, .01)))
block(-66.4, -47.2, -6.2, 9., -33.5, -17.5, 61, (4.8, 3.2), "FRTD", (2.9, 3.6, .22), lift=.10)
for x in (-64.5, -57, -49.2): bar3((x, -5.6, -33.8), (x, 5.2, -38.), .28)
for z in (-20.6, -34.6):                                                                     # galleries with a railing: people walk here
    for a, b in ((-28., 26.), (-90., -68.)) if z > -30 else ((-40., 62.),): hset("lattice", move(box(b - a, .10, 1.15, .01), ((a + b) / 2, z, .01))); hset("rail", tube([(a, z + 1.05, 1.1), (b, z + 1.05, 1.1)], .035, 6)); [hset("rail", tube([(x, z, 1.1), (x, z + 1.05, 1.1)], .025, 5)) for x in np.arange(a, b + .1, 2.8)]
# on the roof
block(32., 46., 9., 21., 5.2, 9.6, 62, (4., 2.6), "FRT", (2.6, 2.4, .25), lift=.08); block(50., 58.5, 13., 23., 4.8, 12.2, 63, (4., 2.6), "FRT", lift=.08); block(-88., -72., 10., 24., 5., 8.4, 64, (4., 2.6), "FRT", (2.8, 2.3, .2), lift=.08)

# ------------- small things people have added, as on hull.blend: every field gets a conduit down from the cable tray, boxes and vents hang on it, handrails lead to hatches, patches, whips
q_ = np.random.default_rng(808); OCC = [(x, z, 1.35, 1.35) for x, z in WINS] + UNITS + [(x, z, w, d) for x, z, w, d in ((29.6, -18, 1.3, 41), (30.7, -22, 1., 33), (-44.5, -14, 1.2, 33), (55.5, -7, 1., 19), (-83., -18, 1., 40), (19.5, -30.2, 27, 5.4), (-56.8, -25.5, 20.5, 17.5))]; free = lambda x, z, w, d: all(abs(x - a) > (w + c) / 2 + .08 or abs(z - b) > (d + e) / 2 + .08 for a, b, c, e in OCC)
def small(x, z, h_=None, w=None, d=None, bag="part"):
    w = q_.uniform(.30, 1.0) if w is None else w; d = q_.uniform(.30, .85) if d is None else d; h_ = q_.uniform(.10, .34) if h_ is None else h_
    if not free(x, z, w, d): return False
    OCC.append((x, z, w, d)); hset(bag, move(box(w, d, h_, .012), (x, z, .01)), tone=q_.normal(-.1, .5)); hset("dark" if q_.random() < .3 else bag, move(box(w * .82, d * .82, .02, .004), (x, z, .01 + h_)), tone=q_.normal(.1, .5)); return True
def pipe_(P, r_, bag="pipe"): hset(bag, tube(soft([ar(p) for p in P], min(.16, r_ * 5), 5), r_, 8), tone=q_.normal(-.1, .4))
def handrail(x0, z0, x1, z1, bag="rail"): hset(bag, tube(soft([(x0, z0, .02), (x0, z0, .11), (x1, z1, .11), (x1, z1, .02)], .04, 4), .021, 7), tone=q_.normal(0, .3))
for k in range(-17, 11):
    x0 = 2.8 + BAY * k; inner = HL - .5 < x0 + 2.8 < HR + .5; top, low = (-22.4, -37.2) if inner else (2.0, -36.5)
    if inner and k % 2: continue
    for side in ((.34, 5.26) if q_.random() < .35 else (.34,)):
        x = x0 + side; r_ = q_.choice((.028, .040, .055)); e = q_.uniform(low, top - 6); hset("pipe", tube(np.c_[np.full(16, x), np.linspace(top, e, 16), np.full(16, .06 + r_)], r_, 8), tone=q_.normal(-.1, .4)); [hset("part", move(box(.16 + 2 * r_, .07, .10 + r_, .008), (x, z, .01))) for z in np.arange(e + .5, top, 1.42)]
        z = top - q_.uniform(1, 3)
        while z > e + .6:
            L = q_.uniform(.5, 3.6) * (1 if side < 3 else -1); (small(x + L, z) and pipe_([(x, z + .5, .09), (x, z, .09), (x + L, z, .10)], r_ * .7)); z -= q_.uniform(1.6, 5.2)
for i in range(420):
    x, z = q_.uniform(XL + .6, XR - .6), q_.uniform(-37.4, 1.6)
    if HL - .6 < x < HR + .6 and z > -22.6 or abs((x - 2.8 + BAY / 2) % BAY - BAY / 2) < .45: continue
    o = q_.random()
    if o < .30: small(x, z)
    elif o < .42 and free(x, z, 1.1, .8):                                                      # a vent
        OCC.append((x, z, 1.1, .8)); hset("dark", move(box(1.0, .7, .03, .004), (x, z, .01))); [hset("part", move(box(1.0, .045, .07, .004), (x, z - .30 + .10 * j, .01))) for j in range(7)]
    elif o < .52 and free(x, z, 1.7, 1.9):                                                     # a hatch with its handrails
        OCC.append((x, z, 1.7, 1.9)); hset("plate", slab(1.35, 1.6, 0., .055, .02, 2), (x - .675, z - .8, .01), tone=q_.normal(.1, .4), wh=(1.35, 1.6, q_.integers(3)), local=slab(1.35, 1.6, 0., .055, .02, 2)[0]); hset("part", move(box(.5, .08, .12, .01), (x, z - .1, .06), 35.)); [handrail(x + s_ * .82, z - .55, x + s_ * .82, z + .55) for s_ in (-1, 1)]
    elif o < .70 and free(x, z, 2.4, .3): L = q_.uniform(.8, 2.2); handrail(x - L / 2, z, x + L / 2, z)
    elif o < .92:                                                                              # a patch, a little crooked
        w, d = q_.uniform(.5, 1.9), q_.uniform(.4, 1.3); p = slab(w, d, 0., .013, .003, 2); hset("plate", move(move(p, (-w / 2, -d / 2, 0)), (x, z, .010), q_.normal(0, 2.)), tone=q_.normal(.1, .6), wh=(w, d, q_.integers(3)), local=p[0])
    elif free(x, z, .6, .6): OCC.append((x, z, .6, .6)); hset("part", lathe([(.0001, .30), (.10, .30), (.17, .24), (.19, .06), (.26, .04), (.26, 0.)], 20, rub=.01), (x, z, .01), tone=q_.normal(0, .4))
for x, z0, z1 in ((-39.2, -33, 2.), (-72.4, -34, -1.), (36.1, -36, 2.2), (47.4, -22, 2.2), (8.6, -37, -22.4)):      # ladders beside the ring frames
    for s_ in (-.21, .21): hset("rail", tube(np.c_[np.full(24, x + s_), np.linspace(z0, z1, 24), np.full(24, .14)], .022, 6))
    for z in np.arange(z0, z1, .36): hset("rail", tube([(x - .21, z, .14), (x + .21, z, .14)], .014, 5))
for x, h_ in ((-88.4, 5.), (-62., 3.4), (-47., 6.2), (29.3, 4.4), (50.6, 7.), (62., 3.)): hset("dark", tube([(x, 5.2, .0), (x + .1, 5.2, h_)], .022, 6)); hset("part", lathe([(.0001, .22), (.07, .2), (.10, .0)], 14), (x, 5.2, .02))
print("small things on the house:", len(OCC) - len(WINS))
