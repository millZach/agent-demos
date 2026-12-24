# Run by build.py. Everything of the ship except her house, from the backbone to the small boats. World coordinates.
SY, SZ, SW = 46., -14., 15.
# ------------- the backbone: a square lattice girder through the whole ship, three fat pipes and a covered walkway along it
truss((-545., SY, SZ), (372., SY, SZ), SW, 60, rc=.62, rd=.34)
for y, z, r_ in ((36.6, -9.5, 1.15), (36.9, -13.2, .8), (36.8, -16., .55)): line([(-540, y, z), (372, y, z)], r_, "pipe", 1., 14, rng.normal(0, .3))
for q in np.arange(-530, 372, 15.28): hoop(q, 36.9, -12.6, 3.6, .16, n=24)

# ------------- crates: a rack for freight, half unloaded. 94 to 160
r = np.random.default_rng(31); cx, cz, cy = 13.1, 3.02, 2.75
for i in range(5):
    for j in range(15):
        deep = 0
        for k in range(8):
            keep = (.80, .90, .95, .97, .98, 1, 1, 1)[k] * (.35 if (i in (3, 4) and j > 10) else 1) * (.55 if (i == 0 and j < 4) else 1)
            if r.random() < keep:
                v, f, e = box(12.2, 2.62, 2.45, .06); n_ = v.copy(); B["crate"].add((np.stack([94.6 + cx * i + 6.3 + v[:, 0] + r.normal(0, .05), 1.6 + cy * k - v[:, 2] + 2.45 + r.normal(0, .08), -34.5 + cz * j + 1.5 + v[:, 1]], 1), f, e), tone=r.normal(0, .5)); deep += 1
                if deep == 2: break
for i in range(6):
    for y in (.9, 12., 23.8): bar3((94.3 + cx * i, y, -36.), (94.3 + cx * i, y, 11.6), .30, n=6)
for j in range(16):
    for y in (.9,): bar3((94.3, y, -34.6 + cz * j), (94.3 + cx * 5, y, -34.6 + cz * j), .12, n=6)
for i in range(5): bar3((94.3 + cx * i, .8, -36 + 15.8 * (i % 3)), (94.3 + cx * (i + 1), .8, -20.2 + 15.8 * (i % 3)), .16, n=6)
BOX.append((94., 160., .6, 24., -36., 11.6)); solid(94., 160., 14., 24., -35., 8., "dark")
truss((92., 12., 13.2), (164., 12., 13.2), 2.2, 26, rc=.16, rd=.09); solid(120., 126., 3., 21., 14.6, 17., "ochre"); solid(121.5, 124.5, 4., 7., 10.6, 14.4, "ochre", -.4)                              # travelling crane on top
line([(123, 5.5, 10.6), (123, 5.5, 4.)], .06, "dark", .1, 6); solid(117., 129.2, 4.2, 6.8, 1.2, 3.8, "crate")

# ------------- the command tower behind, 68 to 88: a trunk, and across it a bridge with wings like an old freighter's
block(67., 89., 34., 56., -34., 3., 71, (5.5, 3.7), "FRT", (3.4, 3.6, .24)); TX, TY_ = 78., 45.; f = post(TX, TY_, 3., 6.4); tiles(f, 0, 34, -math.pi * .8, math.pi * .8, (5.6, 4.), 711, .10, scale=(1., 6.4), nv=10); B["dark"].add((lambda q: (np.c_[TX + q[0][:, 0], TY_ + q[0][:, 1], q[0][:, 2]], q[1], q[2]))(lathe([(6.2, 3.), (6.2, 37.)], 48)))
def ring_z(z, R, r_=.3, bag="part"): a = np.linspace(0, 2 * math.pi, 64); B[bag].add(tube(np.c_[TX + R * np.cos(a), TY_ + R * np.sin(a), np.full(64, z)], r_, 8, False), tone=rng.normal(0, .3))
[ring_z(z, 6.6) for z in np.arange(3.6, 38, 5.6)]; panes(f, np.arange(4, 33, 3.5), (-.34, .34), (1., .9), .22, 712, .25, .8, 6.4); truss((87.4, 41., 3.), (87.4, 41., 44.), 2.4, 15, (1, 0, 0), .2, .11); line([(70.6, 38.6, 3), (70.4, 38.6, 20), (70.6, 38.6, 37)], .55, "pipe", 1., 12); line([(72.6, 37.6, 3), (72.4, 37.6, 20), (72.6, 37.6, 37)], .3, "wrap", 1., 10)
block(55., 101., 36.5, 50., 37., 40.2, 72, (5.1, 3.2), "FRTD", frame=.25); block(57., 99., 37.6, 49., 40.2, 44., 73, (5.1, 3.8), "FRT", frame=.0)
f = wall((57., 37.6, 40.2), (1, 0, 0), (0, 0, 1)); [glazing(f, 1.8 + 1.55 * i, 1.85, 1.18, 1.55, np.random.default_rng(730 + i).random() < .3, -.1, 1., .10, .10) for i in range(26)]
block(70., 88., 40., 50., 44., 49.5, 74, (4.5, 2.8), "FRT", (2.4, 2.6, .35), frame=.2)
for s_ in (-1, 1): [bar3((TX + 6.2 * s_, y, 24.), (TX + 19. * s_, y, 36.9), .42) for y in (40.5, 47.)]; bar3((TX + 5.8 * s_, 43, 31.), (TX + 11. * s_, 43, 36.9), .3)
for x, y, z0, h_, r_ in ((60, 40, 44, 11, .12), (97.5, 40, 44, 8, .10), (74, 43, 49.5, 27, .2), (82.5, 45, 49.5, 12, .1)): bar3((x, y, z0), (x + .4, y, z0 + h_), r_, n=6)
truss((78., 44, 49.5), (78., 44, 67.), 1.6, 9, (1, 0, 0), .12, .07); B["white"].add(turned([(max(.001, 2.6 * math.cos(q)), 2.6 * math.sin(q)) for q in np.linspace(-1.57, 1.57, 20)], 93., 43., 47.2, 32), tone=-.1)
line([(66, 33.5, 0), (60, 26, 8), (56, 22, 11.5)], .5, "pipe", 6., 10); f = drum(64.4, 31., -13., 3.3); tiles(f, 0, 29.8, -math.pi * .8, math.pi * .8, (5.6, 3.4), 713, .06, scale=(1., 3.3), nv=8, deep=.2); [hoop(x, 31., -13., 3.5, .22, "part", n=40) for x in np.arange(65., 94.5, 5.6)]
for y, z in ((40., 6.), (40., -26.)): bar3((64.4, y - 8, z), (94, y - 8, z), .5)

# ------------- tank farm, 176 to 318: cradles for four long tanks. One tank is gone, one is wrapped in foil
def tank(x0, x1, yc, zc, R, seed, bag="white", bands=(), tiles_=True):
    L = x1 - x0; cap = [(R * math.sin(q), .42 * R * (1 - math.cos(q))) for q in np.linspace(.02, math.pi / 2, 12)]; B[bag if not tiles_ else "dark"].add(turned([(.001, 0)] + [(a * .99, b) for a, b in cap] + [(a * .99, L - b) for a, b in cap[::-1]] + [(.001, L)], x0, yc, zc, 72), tone=-.3)
    if tiles_:
        f = drum(x0 + .42 * R, yc, zc, R); tiles(f, 0, L - .84 * R, -math.pi * .72, math.pi * .72, (9., 6.), seed, .05, (.86, .06, .05, .02, .01), bag=bag, scale=(1., R), nv=9, deep=.2)
        for s_, xx in ((1, x1 - .42 * R), (-1, x0 + .42 * R)):
            for q0, q1 in ((.10, .62), (.62, 1.12), (1.12, 1.56)):
                m_ = 7; rad, ax = R * math.sin((q0 + q1) / 2), 0
                for t in range(m_): a0, a1 = [2 * math.pi * (t + o) / m_ + q0 * 3 for o in (.004, .996)]; u, w_ = np.meshgrid(np.linspace(q0 + .004, q1 - .004, 5), np.linspace(a0, a1, 9), indexing="ij"); RR = R + .06; P = np.stack([xx + s_ * (.42 * RR * np.cos(u)), yc + RR * np.sin(u) * np.cos(w_), zc + RR * np.sin(u) * np.sin(w_)], 2).reshape(-1, 3); B[bag].add((P, [ring_faces(5, 9, False)], 0.), tone=rng.normal(0, .3), wh=(6, 6, 0), local=np.c_[np.tile(np.linspace(0, 6, 9), 5), np.repeat(np.linspace(0, 6, 5), 9), np.zeros(45)])
    for a, b, c in bands: B[c].add(turned([(R + .13, a), (R + .13, b)], x0, yc, zc, 96))
    for s_, x_ in ((1, x1), (-1, x0)): B["part"].add(turned([(2.4, -1.4), (2.4, .4), (1.6, .7), (1.6, 1.9), (.9, 2.), (.9, 3.4)], x_, yc, zc, 32, s_))
    BOX.append((x0, x1, yc - R, yc + R, zc - R, zc + R))
TY, TR = 21., 12.6
tank(180., 243., TY, 5., TR, 81, bands=((14., 16.4, "ochre"), (17.2, 17.9, "ochre"))); tank(252., 315., TY, -24.5, TR, 82, bag="old"); tank(180., 243., TY, -24.5, TR - .2, 83, "foil", tiles_=False)
for x0, zc, has in ((180., 5., 1), (252., 5., 0), (180., -24.5, 1), (252., -24.5, 1)):
    for q in (9., 24., 39., 54.): hoop(x0 + q, TY, zc, TR + .45, .34 if has else .42); [bar3((x0 + q, TY + 9.4 * a, zc + 8.6 * b), (x0 + q, SY - 7, SZ + 7 * (1 if zc > -10 else -1)), .3) for a, b in ((1, 1), (1, -1))]
    for a in np.radians((-62, -20, 22, 64, 115, -115) if not has else (-74, 74)): y, z = TY - (TR + .45) * math.cos(a), zc + (TR + .45) * math.sin(a); bar3((x0 + 4, y, z), (x0 + 59, y, z), .26)
for x in (176., 247.5, 319.): truss((x, 9., -41), (x, 9., 21.), 3., 20, (1, 0, 0), .22, .12); [bar3((x, 9., z), (x, 40., z), .4) for z in (-39., -9.7, 19.)]
for x, z, R in ((204, 24.5, 4.6), (215.5, 24.2, 4.6), (227, 24.4, 4.6), (268, 13.5, 5.6)): B["white"].add(turned([(max(.001, R * math.cos(q)), R * math.sin(q)) for q in np.linspace(-math.pi / 2, math.pi / 2, 24)], x, 24., z, 48), tone=rng.normal(-.2, .3), wh=(99, 99, 0), local=np.full((48 * 1, 3), 5.) if False else None); hoop(x, 24., z, R + .1, .14, n=40)
line([(178, 8, -10), (200, 7.2, -9.4), (246, 7.6, -10.4), (318, 8, -9.8)], .55, "pipe", 9.); line([(178, 8, -8.2), (246, 7.8, -8.6), (318, 8, -8.1)], .32, "wrap", 9.)
for x in (188, 199, 236, 262, 303): line([(x, 7.8, -9.5), (x, 7.2, -14), (x + 1, 9.5, -17)], .22, "pipe", 1.5, 8)
line([(160, 14, -4), (168, 12, -6), (178, 8.4, -9)], .6, "pipe", 5.)

# ------------- engine block, 326 to 440. Three great bells of four; in the place of the last one a younger engine
EY, EZ = 31., -12.; solid(329., 371., 10., 54., -33., 9., "dark"); BOX.append((326., 380., 2., 60., -41., 17.))
block(327., 346., 8., 54., -34., 10., 91, (8., 5.), "FRTD", bag="old", lift=.5); block(350., 366., 4., 58., -38., 14., 92, (6., 6.), "FRTD", bag="old", lift=.35); block(371., 377., 2., 60., -41., 17., 93, (9., 7.), "FRTD", bag="old", lift=.2)
for z in np.arange(-38, 16, 6.7): bar3((346, 5, z), (371, 2.5, z), .45); bar3((346, 5, z), (358, 3.2, min(16, z + 6.7)), .28)
for y in np.arange(4, 60, 7.): bar3((377.6, y, -41), (377.6, y, 17), .55, "part"); bar3((346, y, 11), (371, y, 17), .4)
for z in np.arange(-39, 17, 8.): bar3((377.8, 2, z), (377.8, 60, z), .55, "part")
def bell(x, yc, zc, R, L, tone=0., n=96):
    t = np.linspace(0, 1, 30); ro = .24 * R + (.76 * R) * (1 - (1 - t) ** 1.9) ** .92; o = [(a, L * b) for a, b in zip(ro, t)]; ribs = []
    for a, b in o: ribs.append((a, b))
    prof = [(.30 * R, -.18 * L), (.24 * R, -.05 * L)] + ribs + [(R * 1.012, L), (R * 1.012, L + .25), (R * .985, L + .25)] + [(a * .975, b) for a, b in o[::-1]] + [(.001, .02 * L)]; B["bell"].add(turned(prof, x, yc, zc, n, rub=.05), tone=tone)
    for q in (.18, .34, .5, .66, .82): k = np.interp(q, t, ro); hoop(x + q * L, yc, zc, k + .12, .24 * R / 13, "bell", n=80)
    for a in np.arange(26) * 2 * math.pi / 26: P = np.c_[x + t * L, yc + (ro + .10) * np.cos(a), zc + (ro + .10) * np.sin(a)]; B["bell"].add(tube(P[2:-1], .13 * R / 13, 6), tone=-.2)
    for a in np.radians((20, 110, 200, 290)): bar3((x - .16 * L, yc + .8 * R * math.cos(a), zc + .8 * R * math.sin(a)), (x + .22 * L, yc + .62 * R * math.cos(a), zc + .62 * R * math.sin(a)), .035 * R)
    B["part"].add(turned([(.001, -.40 * L), (.34 * R, -.40 * L), (.36 * R, -.30 * L), (.42 * R, -.28 * L), (.42 * R, -.17 * L), (.30 * R, -.14 * L)], x, yc, zc, 48))
for y, z, tn in ((16., 3., 0.), (16., -27., -.3), (46., -27., .1)): bell(394., y, z, 13.4, 43., tn)
hoop(378.4, 46., 3., 8., .5); [bar3((378, 46 + 8 * math.cos(a), 3 + 8 * math.sin(a)), (386, 46 + 2.5 * math.cos(a), 3 + 2.5 * math.sin(a)), .3) for a in np.arange(8) * math.pi / 4]                      # the empty mount
block(352., 374., 30., 52., 17., 30., 94, (5., 4.), "FRT", bag="far", lift=.3); [bell(380., y, z, 4.6, 13., .5, 56) for y, z in ((35., 23.), (46., 23.))]; bell(379., 40.5, 32., 3.2, 9., .5, 48)
for y, z, R in ((14., 24., 6.2), (27., 23.5, 6.2)): B["foil"].add(turned([(max(.001, R * math.cos(q)), R * math.sin(q)) for q in np.linspace(-math.pi / 2, math.pi / 2, 24)], 338., y, z, 48)); hoop(338, y, z, R + .2, .2, n=40); [bar3((338 + a, y, z - R * .7), (338 + a * 1.6, y, 9.), .25) for a in (-4, 4)]
for i, (y, z) in enumerate(((3.2, 9.), (2.4, -4.), (2.6, -17.), (3.4, -31.))): line([(322, 9, -9 - i), (332, y, z), (350, y - .8, z), (372, y - 1.6, z + 2), (380, 8, z + (3 if z > -12 else -1))], .62 - .08 * i, "wrap" if i % 2 else "pipe", 4., 12)

# ------------- the drum, -246 to -104: four storeys of people, older than her house
def drumR(u): return np.select([u < 8, u < 44, u < 50, u < 92, u < 97, u < 134], [21., 26.4, 23.6, 27.2, 23.6, 25.4], 19.5)
DX, DY, DZ = -246., 25., -14.; f = drum(DX, DY, DZ, drumR)
for (a, b), sd, bg in zip(((0, 8), (8, 44), (44, 50), (50, 92), (92, 97), (97, 134), (134, 142)), range(7), ("old", "old", "far", "old", "far", "far", "old")):
    tiles(f, a, b, -math.pi * .62, math.pi * .62, (6.5, 4.4), 100 + sd, .28, bag=bg, scale=(1., 26.), nv=12, deep=.5); R = float(drumR(ar([(a + b) / 2]))[0]); B["dark"].add(turned([(.001, a + .05), (R - .25, a + .05), (R - .25, b - .05), (.001, b - .05)], DX, DY, DZ, 96)); BOX.append((DX + a, DX + b, DY - R, DY + R, DZ - R, DZ + R))
    if b - a > 20: [panes(f, np.arange(a + 3, b - 2, 3.3), [v], (1.25, 1.0), .16, 200 + sd * 10 + i, .2, .72, R) for i, v in enumerate((-.55, -.32, -.09, .15, .40))]
    for q in (a, b): hoop(DX + q, DY, DZ, R + .35, .42, "part", n=96)
    R2 = float(drumR(ar([b + 1.]))[0]) if b < 142 else 0
    if 0 < R2 < R: tiles(disc(DX + b, DY, DZ), 0, 2 * math.pi, R2 + .1, R - .1, (5.2, 2.6), 140 + sd, .12, bag=bg, scale=(R, 1.), deep=.05); [bar3((DX + b + .12, DY - R2 * math.cos(q), DZ + R2 * math.sin(q)), (DX + b + .12, DY - (R - .2) * math.cos(q), DZ + (R - .2) * math.sin(q)), .16, "part", 6) for q in np.arange(36) * math.pi / 18]
    for q in np.arange(a + 6.5, b - 3., 6.5) if b - a > 20 else (): hoop(DX + q, DY, DZ, R + .22, .24, "part", -115, 115, 72)
for x in np.arange(-232, -110, 18.): hoop(x, DY, DZ, 28.2, .3, "lattice", -88, 88, 60)
tiles(disc(-104., DY, DZ), 0, 2 * math.pi, 3, 19.2, (6, 5), 131, .2, bag="old", scale=(12., 1.)); tiles(disc(-246., DY, DZ, -1), 0, 2 * math.pi, 3, 20.6, (6, 5), 132, .2, bag="old", scale=(12., 1.))
line([(-104, 22, -10), (-99, 20, -8), (-92, 18, -6)], 2.3, "far", 2., 24); line([(-104, 14, -26), (-98, 9, -28), (-92, 8, -26)], .7, "wrap", 3.)
for x, h_ in ((-214, 6.5), (-190, 4.), (-168, 8.), (-131, 5.)): block(x, x + 9, 20., 30., 12.4, 12.4 + h_, int(300 + abs(x)), (3.4, 2.4), "FRT", (2.4, 2.2, .3), lift=.15)
for x in (-238., -226., -118.): B["white"].add(turned([(.001, 0), (2.6, .5), (3.2, 2), (3.2, 14), (2.6, 15.5), (.001, 16)], x, -3.6, -30., 40), tone=rng.normal(-.2, .4)); bar3((x + 4, -2, -30), (x + 4, 6, -26), .3); bar3((x + 12, -2, -30), (x + 12, 6, -26), .3)

# ------------- radiators over the drum: tall wings, one torn, one turned a little. They stand edge-on to the sun
def wing(x, w_, z0, z1, y, turn=0., torn=0, seed=0):
    r = np.random.default_rng(seed); c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn)); at = lambda u, z, h: (x + u * c - h * s, y + u * s + h * c, z); nz = round((z1 - z0) / 8.4); dz = (z1 - z0) / nz; m_ = 5
    for i in range(nz):
        for j in range(m_):
            if torn and i > nz - torn - (j % 3) and r.random() < .82: continue
            a, b = -w_ / 2 + w_ * j / m_ + .16, -w_ / 2 + w_ * (j + 1) / m_ - .16; q0, q1 = z0 + dz * i + .12, z0 + dz * (i + 1) - .12; o = r.normal(0, .06) + (r.random() < .05) * r.uniform(-1.2, .3); v = ar([at(a, q0, .1), at(b, q0, .1 + o), at(b, q1, .1 + o), at(a, q1, .1), at(a, q0, .3), at(b, q0, .3 + o), at(b, q1, .3 + o), at(a, q1, .3)]); B["white"].add((v, [np.array([[0, 1, 2, 3], [7, 6, 5, 4], [0, 4, 5, 1], [1, 5, 6, 2], [2, 6, 7, 3], [3, 7, 4, 0]])], 0.), tone=r.normal(-.35, .28), wh=(b - a, q1 - q0, 0), local=ar([(0, 0, 0), (b - a, 0, 0), (b - a, q1 - q0, 0), (0, q1 - q0, 0)] * 2))
    for j in range(m_ + 1): u = -w_ / 2 + w_ * j / m_; bar3(at(u, z0 - 3, -.1), at(u, z1, -.1), .26)
    for i in range(nz + 1): bar3(at(-w_ / 2, z0 + dz * i, -.25), at(w_ / 2, z0 + dz * i, -.25), .17)
    for j in range(24): u = -w_ / 2 + w_ * (j + .5) / 24; B["pipe"].add(tube([at(u, z0, -.06), at(u, z1 - (dz * torn if torn else 0), -.06)], .13, 6))
    for s_ in (-1, 1): bar3(at(s_ * w_ * .3, z0, 0), (x + s_ * w_ * .2, SY, SZ + (7 if z0 > 0 else -7)), .55)
wing(-132., 38., 20., 112., 50., 3., 0, 1); wing(-176., 38., 20., 112., 50.5, -4., 0, 2); wing(-220., 38., 20., 104., 50., 9., 3, 3); wing(-285., 38., 6., 98., 50., -2., 0, 4); wing(-206., 38., -128., -46., 52., 5., 0, 5); wing(-160., 38., -118., -46., 52., -6., 2, 6)

# ------------- harbour, -392 to -262: a jetty hangs under the backbone, small boats are moored on both sides
truss((-396., 14., -66.), (-256., 14., -66.), 7., 22, rc=.36, rd=.2)
for x in (-384., -330., -272.): bar3((x, 14, -62.5), (x + 3, SY - 7, SZ - 7.5), .7); bar3((x, 17.5, -62.5), (x - 9, SY + 7, SZ - 7.5), .5); bar3((x, 10.5, -62.5), (x + 12, SY - 7, SZ - 7.5), .45)
block(-352., -322., 6., 24., -60., -52., 331, (4.5, 2.6), "FRTD", (2.6, 2.6, .35), lift=.15); line([(-337, 18, -52), (-337, 30, -30), (-337, SY - 7, SZ - 5)], 1.7, "far", 5., 20)
def shift(q, x, y, z, s): return (np.asarray(q[0], float) * (s, 1, 1) + (x, y, z), q[1], q[2])
def boat(kind, x, y, z, s=1, k=1.):
    """a small craft lying along x. s = where its nose points"""
    A = lambda bag, q, **kw: B[bag].add((np.asarray(q[0], float) * (s * k, k, k) + (x, y, z), q[1], q[2]), **kw); T = lambda prof, dx=0, dy=0, dz=0, n=40: turned(prof, dx, dy, dz, n); lk = dict(wh=(9, 9, 0))
    def P(p, q, r_, bag="lattice"): A(bag, tube([ar(p), ar(q)], r_, 8), tone=rng.normal(0, .3))
    def nozzle(dx, dy, dz, r_): A("bell", T([(.3 * r_, 0), (.55 * r_, -.5 * r_), (.85 * r_, -1.3 * r_), (r_, -2.1 * r_), (.96 * r_, -2.1 * r_), (.5 * r_, -.6 * r_), (.001, -.2 * r_)], dx, dy, dz, 32), tone=-.6)
    if kind == 0:                                              # a tug: a cabin, a bundle of tanks, four arms
        A("white", T([(.001, 7.), (1.3, 6.8), (2.5, 5.9), (3., 4.2), (3., .6), (2.6, 0), (2.6, -.8), (.001, -.8)]), tone=.1); A("glass", T([(2.0, 6.42), (2.62, 5.86), (2.66, 5.9), (2.0, 6.5)]))
        for a in np.arange(6) * math.pi / 3: A("foil" if int(a) % 2 else "old", T([(.001, -8.6), (1.0, -8.2), (1.25, -7.4), (1.25, -2.), (1.0, -1.2), (.001, -.9)], 0, 2.1 * math.cos(a), 2.1 * math.sin(a), 24), tone=rng.normal(-.1, .4), **lk)
        A("part", T([(3.5, -9.2), (3.5, -8.6), (.5, -8.6)])); nozzle(-9.2, 0, 0, 1.7); [P((4, 2.7 * math.cos(a), 2.7 * math.sin(a)), (9.4, 4.4 * math.cos(a), 4.4 * math.sin(a)), .16) for a in (.7, 2.3, 3.9, 5.5)]; q = ar([(2.6, -3.03, .1), (4., -3.03, .1), (4., -3.03, 1.), (2.6, -3.03, 1.)]); A("lit", (q, [np.array([[0, 1, 2, 3]])], 0.), tone=.4)
    elif kind == 1:                                            # a lighter: long girder with round tanks, cabin at the front
        far.truss(B["lattice"], (x - 13 * s * k, y, z), (x + 9 * s * k, y, z), 2.6 * k, 8, (0, 0, 1), .13, .08); [A("white" if i % 2 else "foil", T([(max(.001, 2.1 * math.cos(q)), 2.1 * math.sin(q)) for q in np.linspace(-1.57, 1.57, 16)], -10.5 + 4.5 * i, dy, 0, 28), tone=rng.normal(0, .4), **lk) for i in range(4) for dy in (-3.4, 3.4)]
        A("far", T([(.001, 16.), (1.6, 15.7), (2.9, 14.2), (3.1, 12.), (3.1, 9.6), (2.4, 9.), (.001, 9.)]), tone=.4, **lk); nozzle(-13.2, 0, 0, 2.2); q = ar([(12, -3.12, -.4), (13.4, -3.12, -.4), (13.4, -3.0, .7), (12, -3.0, .7)]); A("lit", (q, [np.array([[0, 1, 2, 3]])], 0.), tone=.2)
    elif kind == 2:                                            # a flat barge with freight
        far.truss(B["lattice"], (x - 15 * s * k, y, z - 2.6 * k), (x + 15 * s * k, y, z - 2.6 * k), 2.2 * k, 12, (0, 0, 1), .14, .08)
        for i in range(4):
            for j in range(2):
                if (i, j) != (2, 1): v, f_, e = box(6.0, 2.5, 5.2, .05); A("crate", (np.stack([-9.6 + 6.4 * i + v[:, 0], 2.6 - v[:, 2], 2.75 * j + v[:, 1]], 1), f_, e), tone=rng.normal(0, .4))
        A("white", T([(.001, 3.4), (1.7, 3.1), (2.2, 2.2), (2.2, -1.8), (.001, -1.8)], 17., 0, .4), tone=0., **lk); [nozzle(-15.5, dy, -2.6, .9) for dy in (-2.4, 0, 2.4)]
    else:                                                      # an old round-nosed ferry
        A("old", T([(.001, 12.5), (1.4, 12.2), (2.7, 10.9), (3.4, 8.8), (3.6, 6.), (3.6, -8.), (3.1, -10.), (2.2, -10.8), (.001, -10.8)], n=48), tone=.1, **lk); [A("part", T([(3.7, q), (3.85, q + .1), (3.85, q + .5), (3.7, q + .6)])) for q in (-7.4, -2.2, 3.4)]; nozzle(-10.8, 0, 1.3, 1.3); nozzle(-10.8, 0, -1.3, 1.3)
        for i in range(6): q = ar([(-5.6 + 2 * i, -3.63, .3), (-4.7 + 2 * i, -3.63, .3), (-4.7 + 2 * i, -3.56, 1.1), (-5.6 + 2 * i, -3.56, 1.1)]); A("lit" if i in (1, 2, 4) else "glass", (q, [np.array([[0, 1, 2, 3]])], 0.), tone=.1)
        A("far", box(9., .4, 5.4, .05)[0:1] and (np.stack([box(9., .4, 5.4, .05)[0][:, 0] - 6, box(9., .4, 5.4, .05)[0][:, 2] - 2.7, box(9., .4, 5.4, .05)[0][:, 1] - 4.4], 1), box(9., .4, 5.4, .05)[1], box(9., .4, 5.4, .05)[2]), tone=-.3)
for kd, x, y, z, s_, up in ((1, -380., 1., -56., 1, 1), (0, -352., .5, -82., -1, -1), (3, -318., -1., -80., 1, -1), (2, -288., 0., -52., -1, 1), (0, -262., 2., -78., 1, -1), (3, -388., 3., -80., -1, -1), (1, -300., 27., -84., 1, -1)): boat(kd, x, y, z, s_); bar3((x, y + 2.5, z), (x + 2, 11, -66 + 3 * up), .28); bar3((x + 5, y + 2.5, z), (x + 4, 11, -66 + 3 * up), .2)
bar3((-306., 11., -63.), (-307., 1., -57.), .28); bar3((-344., 11., -69.), (-343., 1., -77.), .28)              # two free berths
boat(0, -330., -34., -168., -1, 1.1)                                                                          # one is on its way out

# ------------- the burnt-out module, -470 to -404: ribs, a few plates, darkness
KY, KZ, KR = 34., -14., 19.
for x in np.arange(-470, -403, 5.5): hoop(x, KY, KZ, KR, .30, "lattice", n=60)
for a in np.arange(18) * 2 * math.pi / 18: bar3((-470, KY - KR * math.cos(a), KZ + KR * math.sin(a)), (-404, KY - KR * math.cos(a), KZ + KR * math.sin(a)), .2, n=6)
hole = lambda u, v: math.hypot((u - 30) / 24, (v - .12) / .62) + .25 * math.sin(u * .9) * math.cos(v * 7) < 1.
tiles(drum(-470., KY, KZ, KR + .3), 0, 66, -math.pi * .8, math.pi * .8, (5.5, 4.), 401, .35, (.7, .1, .12, .02, .06), lost=.07, tone=-.55, bag="old", scale=(1., 19.), nv=10, skip=hole); B["dark"].add(turned([(6., 0), (6., 66), (.001, 66)], -470., KY, KZ, 32))
for k in range(26): q = np.random.default_rng(900 + k); a, b = q.uniform(-466, -412), q.uniform(-.5, .75); p = ar((a, KY - KR * .98 * math.cos(b), KZ + KR * .98 * math.sin(b))); line([p, p + q.normal(0, 2.2, 3) + (0, -1.5, 0), p + q.normal(0, 4., 3) + (0, -2., 0)], q.uniform(.06, .2), "dark", 1., 6)
B["part"].add(turned([(9., 0), (9., 14)], -404., SY - 6, SZ, 48)); B["far"].add(turned([(8., 0), (8., 18)], -412., SY, SZ, 48), wh=(18, 50, 0))

# ------------- where it all began: a small ship with a shield against dust, -562 to -476
QY, QZ = 40., -14.; body = lambda u: np.select([u < 10, u < 16, u < 40, u < 46], [11., 13.8, 14.6, 12.2], 13.4); f = drum(-532., QY, QZ, body)
tiles(f, 0, 56, -math.pi * .7, math.pi * .7, (6., 4.4), 501, .25, (.5, .2, .18, .04, .08), bag="old", scale=(1., 14.), nv=10); B["dark"].add(turned([(.001, 0), (10.8, 0), (13.4, 12), (14.2, 38), (12., 43), (13., 56), (.001, 56)], -532., QY, QZ, 64)); panes(f, np.arange(18, 39, 2.9), [.02, .28], (1.1, .9), .3, 7, .2, .8, 14.6); BOX.append((-532, -476, QY - 15, QY + 15, QZ - 15, QZ + 15))
for q in (0, 10, 16, 40, 46, 56): hoop(-532 + q, QY, QZ, float(body(ar([q - .1]))[0]) + .35, .35, "part", n=64)
rings = (4., 11., 18.5, 26., 32., 37.5)
for a, b in zip(rings[:-1], rings[1:]):
    tiles(disc(-556., QY, QZ, 1), 0, 2 * math.pi, a, b, (7., 6.), int(600 + a), .3, (.55, .16, .20, .03, .06), lost=.05, bag="old", scale=((a + b) / 2, 1.), deep=.5); tiles(disc(-561., QY, QZ, -1), 0, 2 * math.pi, a, b, (7., 6.), int(650 + a), .3, lost=.05, bag="old", scale=((a + b) / 2, 1.), deep=.5)
for R in (11., 18.5, 26., 32., 37.6): hoop(-555.4, QY, QZ, R, .34, "lattice"); hoop(-558.5, QY, QZ, R, .3, "lattice")
hoop(-558.4, QY, QZ, 38., 1.3, "part", n=96)
for a in np.arange(24) * 2 * math.pi / 24 + .05: c_, s_ = math.cos(a), math.sin(a); bar3((-555.2, QY + 5 * c_, QZ + 5 * s_), (-555.2, QY + 37.6 * c_, QZ + 37.6 * s_), .32); (round(a * 24 / 6.283) % 3 == 0) and (bar3((-555, QY + 31 * c_, QZ + 31 * s_), (-531, QY + 11 * c_, QZ + 11 * s_), .55), bar3((-555, QY + 18 * c_, QZ + 18 * s_), (-532, QY + 9 * c_, QZ + 9 * s_), .3))
B["far"].add(turned([(6.5, 0), (6.5, 26)], -556., QY, QZ, 48), wh=(26, 40, 0)); B["part"].add(turned([(.001, 0), (4.6, 0), (4.6, 3.), (.001, 3.)], -562.5, QY, QZ, 32))

# ------------- ears and arms: a mesh dish on a mast, whips, a long crane
def bowl(c, R, n_, deep=.28, bag="white"):
    n_ = ar(n_); n_ /= np.linalg.norm(n_); a = np.cross(n_, (0, 0, 1.)); a /= np.linalg.norm(a); b = np.cross(n_, a); v, f_, e = lathe([(max(.001, R * q), R * deep * q * q) for q in np.linspace(0, 1, 14)] + [(R * q, R * deep * q * q - .25) for q in np.linspace(1, .001, 10)], 72, rub=.05); B[bag].add((ar(c) + v[:, :1] * a + v[:, 1:2] * b + v[:, 2:3] * n_, f_, e), tone=-.3, wh=(99, 99, 0), local=np.full(v.shape, 50.)); tip = ar(c) + n_ * R * .8; [bar3(ar(c) + R * .95 * (math.cos(q) * a + math.sin(q) * b) + n_ * R * deep * .9, tip, .16) for q in (.4, 2.5, 4.6)]; B["part"].add((lambda s: (s[0] + tip, s[1], s[2]))(far.ball(1.1, 16, 10)))
truss((-436., 46., -7.), (-436., 46., 47.), 3.4, 16, (1, 0, 0), .26, .15); bowl((-436., 43., 53.), 17., (.45, -.72, .5)); truss((-498., 40., 0.), (-498., 40., 34.), 2.2, 16, (1, 0, 0), .16, .09); bowl((-498., 38.5, 37.), 7.5, (.7, -.5, .3))
for p, q, r_ in (((-476, 40, 0), (-478, 38, 46), .18), ((-540, 30, -26), (-560, 6, -92), .22), ((-540, 34, -27), (-520, 22, -80), .16), ((166, 14, 12), (166.6, 13, 58), .2), ((-100, 30, 5), (-101, 30, 40), .16), ((322, 20, 14), (321, 19, 44), .16)): bar3(p, q, r_, n=6)
truss((247.5, 9., 21.), (196., -4., 66.), 2.4, 24, (0, 1, 0), .2, .11); bar3((247.5, 9, 21), (247.5, 12, 44), .4); bar3((247.5, 12, 44), (196., -4, 66.), .1); bar3((247.5, 12, 44), (270, 20, 20), .1); line([(197., -3.6, 65.), (197., -3.6, 40.)], .07, "dark", .1, 6); solid(195.6, 198.4, -5., -2.2, 37.6, 40., "part")
line([(-92, 26, -30), (-80, 24, -48), (-20, 24, -56), (40, 26, -50), (94, 24, -34)], .5, "wrap", 25., 12); line([(-92, 28, -32), (-60, 27, -52), (10, 28, -62), (70, 28, -52), (100, 26, -37)], .28, "dark", 25., 10)
