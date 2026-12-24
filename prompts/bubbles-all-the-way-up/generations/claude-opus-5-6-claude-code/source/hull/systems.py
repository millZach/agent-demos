# Run by hull.py inside its own names (B bags, BOL bolt places, rng, near, patch). What is fixed to the hull and why. All flat: x, z, h.
def feet(x, z, turn=0., w=.10, d=.055): B["steel"].add(move(box(w, d, .008, .002), (x, z, .011), turn), tone=rng.normal(0, .4)); c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn)); BOL.append(np.array([(x + k * w * .33 * c, z + k * w * .33 * s, .018) for k in (-1, 1)]))
def rail(x0, z0, x1, z1, h=.088, r=.0165, bent=0., every=1.25):
    """handrail: tube on feet, painted once, worn bare where hands go"""
    a, b = np.array((x0, z0)), np.array((x1, z1)); L = np.linalg.norm(b - a); n = max(1, round(L / every)); u = (b - a) / L; side = np.array((-u[1], u[0])); mid = [(*(a + u * L * t + side * bent * math.sin(math.pi * t) ** 2), h - abs(bent) * .35 * math.sin(math.pi * t) ** 2) for t in np.linspace(0, 1, 9 if bent else 2)]
    B["rail"].add(tube(soft([(*a, .012)] + [(*a, h)][:1] + mid[1:-1] + [(*b, h)] + [(*b, .012)], .045, 11), r, 16), tone=rng.normal(0, .4)); t = math.degrees(math.atan2(u[1], u[0]))
    for k in range(n + 1): c = a + u * L * k / n; feet(*c, t + 90); (0 < k < n) and B["rail"].add(tube([(*c, .012), (*(c + side * bent * math.sin(math.pi * k / n) ** 2 * .9), h)], .012, 10))
def ringed(x0, x1, r, joints, R=1.55, w=.05):
    """radii of a pipe with couplings: x places and radius"""
    X, K = [x0], [r]
    for j in joints: X += [j - w - .004, j - w, j - w * .30, j - w * .28, j + w * .28, j + w * .30, j + w, j + w + .004]; K += [r, r * R, r * R, r * R * 1.16, r * R * 1.16, r * R, r * R, r]
    return np.array(X + [x1]), np.array(K + [r])
def clampbar(x, zs, hs, rs):
    z0, z1 = min(zs) - .10, max(zs) + .10; B["steel"].add(move(box(.052, z1 - z0, .012, .003), (x, (z0 + z1) / 2, .011)), tone=rng.normal(0, .4)); BOL.append(np.array([(x, z0 + .03, .023), (x, z1 - .03, .023)]))
    for z, h, r in zip(zs, hs, rs): B["steel"].add(move(box(.044, max(.03, r * 1.2), h - r * .9 - .02, .003), (x, z, .022))); a = np.linspace(-.35, math.pi + .35, 14); B["steel"].add(tube([(x, z + (r + .003) * math.cos(t), h + (r + .003) * math.sin(t)) for t in a], .0055, 6)); B["steel"].add(tube([(x + .012, z + (r + .003) * math.cos(t), h + (r + .003) * math.sin(t)) for t in a], .0055, 6))
def cable(pts, r, bag="rubber", wob=.012, step=.16):
    P = soft(pts, .25, 7); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; s = np.linspace(0, L[-1], max(4, int(L[-1] / (step if L[-1] > 9 else .035)))); Q = np.stack([np.interp(s, L, P[:, i]) for i in range(3)], 1); f = rng.uniform(.6, 1.6, 3); k = rng.uniform(0, 6, 3); env = np.minimum(1, np.minimum(s, L[-1] - s) / .3); Q[:, 1] += env * wob * (np.sin(s * f[0] * 2.1 + k[0]) + .6 * np.sin(s * f[1] * 5 + k[1])); Q[:, 2] += env * wob * .6 * (1 + np.sin(s * f[2] * 3.3 + k[2])); B[bag].add(tube(Q, r, 8), tone=rng.normal(0, .6))
def jbox(x, z, w, d, h, turn=0., bag="part"): B[bag].add(move(box(w, d, h, .008), (x, z, .010), turn), tone=rng.normal(0, .5)); B[bag].add(move(box(w * .92, d * .92, .008, .003), (x, z, .010 + h), turn), tone=rng.normal(0, .5)); B["steel"].add(move(box(w + .06, d * .5, .008, .002), (x, z, .010), turn)); c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn)); BOL.append(np.array([(x + (a * c - b * s), z + (a * s + b * c), .018 + h) for a in (-w * .40, w * .40) for b in (-d * .38, d * .38)]))
def hatch(x, z, w, d, turn=0., gen=1):
    """access panel: raised frame, lid, hinges, quarter-turn locks, a fold-away grip"""
    patch(x, z, w + .16, d + .16, turn, gen, "bolt", .009); p = holed(1., .3, 0, 0); c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn)); at = lambda a, b, h: (x + a * c - b * s, z + a * s + b * c, h); B["part"].add(move(box(w, d, .016, .004), (x, z, .017), turn), tone=rng.normal(.1, .5)); B["dark"].add(move(box(w + .014, d + .014, .0025, .0005), (x, z, .017), turn))
    for a in (-w * .30, w * .30): B["steel"].add(move(box(.11, .045, .022, .004), at(a, d / 2, .018), turn)); B["steel"].add(tube([at(a - .055, d / 2 + .004, .042), at(a + .055, d / 2 + .004, .042)], .008, 8))
    for a, b in [(k * w * .42, -d * .42) for k in (-1, -.33, .33, 1)] + [(k * w * .455, b * d) for k in (-1, 1) for b in (-.15, .15)]: B["steel"].add(move(lathe([(.022, 0), (.022, .004), (.020, .006), (.0001, .006)], 18, rub=.001), at(a, b, .033))); B["dark"].add(move(box(.026, .005, .003, .0005), at(a, b, .0385), rng.uniform(0, 180)))
    B["dark"].add(move(box(.17, .075, .001, .0003), at(0, -d * .18, .0335), turn)); B["steel"].add(tube([at(-.06, -d * .18, .036), at(.06, -d * .18, .036)], .006, 8))
def vent(x, z, w, d, n=7):
    B["part"].add(move(box(w + .12, d + .12, .035, .006), (x, z, .010)), tone=-.2); B["dark"].add(move(box(w, d, .004, .001), (x, z, .044)))
    for i in range(n): b = move(box(w - .01, d / n * .95, .005, .0015), (0, 0, 0), tilt=rot("x", 34 + rng.normal(0, 3) + (22 if i == 4 else 0))); B["steel"].add(move(b, (x, z - d / 2 + (i + .5) * d / n, .058)), tone=rng.normal(0, .4))
    BOL.append(np.array([(x + a * (w / 2 + .035), z + b * (d / 2 + .035), .045) for a in (-1, 0, 1) for b in (-1, 1)]))
arc = lambda x, z, r, a0, a1, h, n=24: [(x + r * math.cos(math.radians(a)), z + r * math.sin(math.radians(a)), h) for a in np.linspace(a0, a1, n)]

# ------------- docking: the airlock to the right of her window. Its long shadow lies over the window
AX, AZ, AR, AH = 5.35, .62, 1.22, 1.32
b = B["part"]; b.add(lathe([(AR + .24, 0.), (AR + .24, .030), (AR + .232, .037), (AR + .03, .038), (AR + .03, .10), (AR + .004, .125), (AR, .42), (AR + .03, .432), (AR + .03, .50), (AR, .512), (AR, AH - .24), (AR + .055, AH - .215), (AR + .055, AH - .045), (AR + .035, AH - .022), (AR - .09, AH - .020), (AR - .105, AH - .05), (AR - .17, AH - .055), (AR - .19, AH - .03)], 144, rub=.008), at=(AX, AZ, 0), tone=.15)
a = np.arange(40) * 2 * math.pi / 40; BOL.append(np.c_[AX + (AR + .16) * np.cos(a), AZ + (AR + .16) * np.sin(a), np.full(40, .037)]); BOL.append(np.c_[AX + (AR - .03) * np.cos(a), AZ + (AR - .03) * np.sin(a), np.full(40, AH - .021)])
g_ = np.array([(AR - .01, -.012, .125), (AR + .045, -.012, .14), (AR + .045, -.012, AH - .25), (AR - .01, -.012, AH - .24), (AR - .01, .012, .125), (AR + .045, .012, .14), (AR + .045, .012, AH - .25), (AR - .01, .012, AH - .24)]); gf = [np.array([[0, 1, 2, 3], [7, 6, 5, 4], [1, 5, 6, 2], [0, 4, 5, 1], [2, 6, 7, 3]])]; b.add(many((g_, gf, .5), np.tile((AX, AZ, 0.), (22, 1)), np.arange(22) * 360 / 22 + 5))
DR = AR - .33; dish = lambda r: AH + .012 + .085 * (1 - (r / DR) ** 2) ** .9 if r < DR else AH + .012
B["white"].add(lathe([(AR - .19, AH - .032), (AR - .21, AH + .012), (AR - .225, AH + .026), (AR - .29, AH + .030), (AR - .325, AH + .014)] + [(r, dish(r)) for r in np.linspace(DR, .0001, 26)], 144, rub=.006), at=(AX, AZ, 0), tone=-.1)
for k in range(8):
    q = math.radians(45 * k + 14); rs = np.linspace(.36, DR - .03, 9); w = .011; n_ = np.array((-math.sin(q), math.cos(q))); d_ = np.array((math.cos(q), math.sin(q))); V = np.array([(*(np.array((AX, AZ)) + d_ * r + n_ * o), dish(r) + h) for r in rs for o, h in ((-w, -.01), (-w, .009), (w, .009), (w, -.01))]); B["white"].add((V, [ring_faces(9, 4, False), np.array([[0, 1, 2, 3], [35, 34, 33, 32]])], np.tile((.1, .9, .9, .1), 9)), tone=rng.normal(-.1, .3))
B["weld"].add(tube(arc(AX, AZ, .345, 0, 360, dish(.345) + .003, 120), .008, 6)); B["weld"].add(tube(arc(AX, AZ, DR - .012, 0, 360, dish(DR - .012) + .003, 160), .007, 6))
for k in range(10): t = 36 * k + 9; c = (AX + (AR - .17) * math.cos(math.radians(t)), AZ + (AR - .17) * math.sin(math.radians(t)), AH - .04); B["steel"].add(move(box(.17, .075, .085, .010), c, t), tone=rng.normal(0, .5)); B["steel"].add(move(box(.06, .045, .028, .006), (c[0], c[1], AH + .044), t))
for s in (-.16, .16): c, d = math.cos(math.radians(150)), math.sin(math.radians(150)); B["part"].add(move(box(.42, .08, .11, .012), (AX + (AR - .02) * c - s * d, AZ + (AR - .02) * d + s * c, AH - .03), 150))
B["steel"].add(tube([(AX + (AR + .13) * math.cos(math.radians(150)) - s * .5 * 1., AZ + (AR + .13) * math.sin(math.radians(150)) - s * .866, AH + .03) for s in (-.27, .27)], .028, 14))
B["rail"].add(tube(arc(AX, AZ, .205, 0, 360, AH + .185, 49), .0135, 10)); B["steel"].add(tube([(AX, AZ, AH + .06), (AX, AZ, AH + .20)], .030, 14)); [B["rail"].add(tube([(AX, AZ, AH + .165), (AX + .205 * math.cos(q), AZ + .205 * math.sin(q), AH + .185)], .009, 8)) for q in np.arange(4) * math.pi / 2 + .4]
c = (AX - .28, AZ + .50); B["steel"].add(lathe([(.165, 0), (.165, .05), (.155, .058), (.115, .058), (.105, .03)], 48, rub=.004), at=(*c, AH + .03)); a = np.arange(32) * 2 * math.pi / 32; B["glass"].add((np.r_[[(0, 0, 0)], np.c_[.11 * np.cos(a), .11 * np.sin(a), 0 * a]], [np.array([(0, 1 + i, 1 + (i + 1) % 32) for i in range(32)])], 0.), at=(*c, AH + .062))
for a0, a1 in ((-62, 48), (188, 262)):
    B["rail"].add(tube(soft([(*arc(AX, AZ, AR + .02, a0, a0 + 1, 0)[0][:2], AH - .10)] + arc(AX, AZ, AR + .05, a0, a1, AH + .10, 46) + [(*arc(AX, AZ, AR + .02, a1, a1 + 1, 0)[0][:2], AH - .10)], .05, 5), .0165, 12)); [B["rail"].add(tube([(*arc(AX, AZ, AR + .02, t, t + 1, 0)[0][:2], AH - .1), (*arc(AX, AZ, AR + .05, t, t + 1, 0)[0][:2], AH + .1)], .012, 8)) for t in np.linspace(a0, a1, 4)[1:-1]]
for k, t in enumerate((112, 118, 124)): q = math.radians(t); cable([(AX + (AR + .035) * math.cos(q), AZ + (AR + .035) * math.sin(q), AH - .3), (AX + (AR + .04) * math.cos(q), AZ + (AR + .04) * math.sin(q), .10), (AX + (AR + .35 + .05 * k) * math.cos(q), AZ + (AR + .30) * math.sin(q), .03), (AX - 1.0 - .06 * k, 2.36, .06)], .013, wob=.006)
B["dark"].add(tube(arc(AX, AZ, AR + .055, -170, -70, .30, 30), .012, 8)); rail(AX - .55, AZ - 1.62, AX + .8, AZ - 1.62); rail(AX - 1.70, AZ - .75, AX - 1.70, AZ + .5)

# ------------- heat and air: four pipes along the ship under the shoulder, a branch to the airlock, a branch down past her window
PZ, PH, PR = (2.42, 2.63, 2.80, 3.06), (.275, .245, .235, .325), (.062, .040, .030, .105)
LINE = []
for z, h, r, j in zip(PZ, PH, PR, (2.9, 4.1, 3.3, 5.6)): X, K = ringed(X0, X1, r, np.arange(X0 + 1.1 + r * 9, X1 - 1, j)); LINE.append((X, z + .006 * np.sin(X * 1.7 + r * 90), h + .004 * np.sin(X * 2.3))); B["wrap" if r > .1 else "pipe"].add(tube(np.c_[X, z + .006 * np.sin(X * 1.7 + r * 90), h + .004 * np.sin(X * 2.3)], K, 18 if r > .05 else 12), tone=rng.normal(0, .45))
for x in np.arange(-34.3, 21, 1.4): clampbar(x + rng.normal(0, .02), PZ, PH, PR)
X, K = ringed(0, 1, .040, []); B["pipe"].add(tube(soft([(1.95, 2.63, .245), (1.95, 2.63, .40), (1.95, 2.02, .40), (1.95, 2.02, .12), (1.95, 1.05, .12), (2.35, .78, .12), (AX - AR - .02, .78, .12)], .10, 7), .036, 14), tone=.3); clampbar(1.95 + .0, (), (), ()) if False else None
for z in (1.75, 1.25): B["steel"].add(move(box(.16, .05, .09, .006), (1.95, z, .011))); BOL.append(np.array([(1.89, z, .10), (2.01, z, .10)]))
v = (1.95, 1.50, .12); B["steel"].add(move(lathe([(.075, -.11), (.075, -.05), (.055, -.045), (.055, .045), (.075, .05), (.075, .11)], 24, rub=.004), v, tilt=rot("x", 90))); B["steel"].add(tube([(1.95, 1.50, .12), (1.95, 1.50, .30)], .016, 10)); B["rail"].add(tube(arc(1.95, 1.50, .085, 0, 360, .30, 25), .008, 8)); [B["rail"].add(tube([(1.95, 1.5, .295), (1.95 + .085 * math.cos(q), 1.5 + .085 * math.sin(q), .30)], .006, 6)) for q in (.3, 2.4, 4.5)]
B["pipe"].add(tube(soft([(-2.02, 3.06, .325), (-2.02, 3.06, .50), (-2.02, 2.05, .50), (-2.02, 2.05, .10), (-2.02, -1.55, .10), (-2.25, -2.0, .10), (-2.25, -2.75, .10), (-2.25, -2.75, .0)], .13, 8), .048, 16), tone=-.2)
for z in (1.62, .55, -.52, -1.45): B["steel"].add(move(box(.19, .045, .012, .003), (-2.02, z, .011))); B["steel"].add(tube([(-2.02 + .052 * math.cos(t), z, .10 + .052 * math.sin(t)) for t in np.linspace(-.5, math.pi + .5, 14)], .007, 6)); B["steel"].add(move(box(.05, .04, .045, .003), (-2.02, z, .02))); BOL.append(np.array([(-2.10, z, .023), (-1.94, z, .023)]))
for x, w in ((-9.25, .5), (6.9, .42), (-13.1, .5)): B["steel"].add(move(box(w, .30, .24, .02), (x, 3.06, .20)), tone=.3); B["steel"].add(move(lathe([(.10, 0), (.10, .05), (.07, .06), (.07, .14), (.0001, .145)], 24, rub=.004), (x, 3.06, .44)))        # pumps

# ------------- power and data: cables in trays, boxes
for k in range(6): cable([(X0, 2.02 + .030 * k, .034), (-14, 2.0 + .032 * k, .034), (-6.4, 2.02 + .028 * k, .034), (1.2, 2.01 + .030 * k, .034), (9, 2.02 + .030 * k, .034), (X1, 2.0, .034)], (.011, .008, .014, .009, .012, .007)[k], "rubber" if k % 3 else "pipe", .006)
for x in np.arange(-33.6, 21, .7): B["steel"].add(move(tube(soft([(0, -.03, .012), (0, -.03, .062), (0, .20, .062), (0, .20, .012)], .02, 4), .0045, 6), (x + rng.normal(0, .03), 2.0, 0)))
for x, z, w, d, h, t in ((-1.25, 1.62, .30, .22, .13, 0), (-4.6, 1.60, .42, .28, .18, 0), (-4.05, 1.56, .22, .20, .11, 0), (-10.6, 1.62, .36, .24, .15, 0), (2.75, 1.60, .26, .30, .12, 0), (7.6, 1.55, .5, .32, .2, 0)): jbox(x, z, w, d, h, t); cable([(x - w * .3, z + d / 2, h * .5), (x - w * .3 - .03, z + d / 2 + .1, .04), (x - .55, 2.02, .04)], .009, wob=.004); cable([(x + w * .3, z + d / 2, h * .5), (x + w * .3 + .04, z + d / 2 + .12, .04), (x + .6, 2.03, .04)], .007, wob=.004)
cable([(-1.25, 1.50, .07), (-1.22, 1.2, .03), (-.98, .86, .03), (-.76, .73, .03), (-.60, .565, .028), (-.50, .468, .028)], .0075, wob=.004); B["part"].add(move(box(.090, .060, .034, .006), (-.497, .465, .0105), 137), tone=.2); B["steel"].add(move(box(.030, .034, .026, .004), (-.548, .512, .0145), 137)); BOL.append(np.array([(-.512, .448, .0440), (-.480, .482, .0440)])); cable([(-1.32, 1.50, .07), (-1.42, 1.0, .03), (-1.30, .1, .03), (-1.36, -.9, .03), (-1.9, -1.42, .03), (-4.2, -1.55, .03), (-4.75, -1.8, .05)], .0085, wob=.010)

# ------------- people outside: handrails, a ladder, foot rests, tether rings
rail(-1.35, -.98, .55, -.98, bent=.0); rail(.95, -1.0, 2.35, -1.02); rail(-3.9, -.96, -2.45, -.98, bent=-.085); rail(-6.4, -1.02, -4.35, -.99); rail(-10.2, -1.0, -8.0, -1.0); rail(-.95, 1.02, .55, 1.03); rail(6.9, -.5, 6.9, 1.2); rail(-2.9, -4.75, -2.9, -3.05); rail(.2, -3.0, .2, -4.9, bent=.05); rail(-12.6, 1.05, -10.9, 1.05)
LX = -7.86; LAD = ((-14., 1.84), (3.36, 6.4))                 # between the ring frame and the windows; it stops where the pipes run and goes on above them
for z0, z1 in LAD:
    for s in (-.21, .21): B["rail"].add(tube(np.r_[soft([(LX + s, z0, .012), (LX + s, z0, .205), (LX + s, z0 + .3, .205)], .11, 7), np.c_[np.full(40, LX + s), np.linspace(z0 + .4, z1 - .4, 40), np.full(40, .205)], soft([(LX + s, z1 - .3, .205), (LX + s, z1, .205), (LX + s, z1, .012)], .11, 7)], .019, 12)); feet(LX + s, z0); feet(LX + s, z1)
for z in np.arange(-13.8, 6.3, .31):
    if rng.random() < .97 and (z < LAD[0][1] - .1 or z > LAD[1][0] + .1): B["rail"].add(tube([(LX - .21, z, .205), (LX, z, .205 - (.05 if abs(z + 2.35) < .16 else 0)), (LX + .21, z, .205)], .0135, 10), tone=rng.normal(-.1, .5))
for z in [k for k in np.arange(-13.6, 6.2, 1.55) if k < LAD[0][1] - .3 or k > LAD[1][0] + .3]: [B["steel"].add(tube(soft([(LX + s, z, .205), (LX + s * 1.25, z, .10), (LX + s * 1.25, z, .012)], .03, 4), .012, 8)) or feet(LX + s * 1.25, z) for s in (-.21, .21)]
for x, z in ((1.35, .95), (-3.1, .9), (-.4, -1.25), (-5.2, 1.3), (3.6, -1.35), (-8.8, -1.4)): feet(x, z); B["steel"].add(tube([(x + .032 * math.cos(q), z + .010 * math.sin(q), .048 + .032 * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 20)], .0055, 8))

# ------------- repair and inspection: hatches, vents
for a in ((1.35, -2.32, .82, .62, 0., 1), (-3.55, -2.35, .95, .60, 0., 0), (-9.15, 1.0 + .35, .7, .5, 0., 1), (4.9, -2.72, .7, .9, 0., 2), (-11.0, -1.85, .9, .55, 0., 0), (-1.25, -6.1, .9, .6, 0., 1), (-9.9, 4.3, .8, .5, 0., 1)): hatch(*a)
vent(-4.78, -2.02, .34, .62, 7); vent(6.35, -2.35, .55, .42, 5); vent(-12.6, 1.62, .5, .4, 5)

# ------------- steering: a block of four small rocket nozzles, lines to it, soot round it
TX, TZ = -5.35, 4.72; B["part"].add(move(box(.86, .86, .05, .012), (TX, TZ, .010), 0)); B["part"].add(move(box(.62, .62, .34, .06), (TX, TZ, .055)), tone=-.3); B["steel"].add(move(box(.40, .40, .05, .02), (TX, TZ, .39)))
for t in (0, 90, 180, 270): n_ = lathe([(.045, 0.), (.040, .05), (.055, .10), (.085, .18), (.118, .28), (.140, .38), (.143, .385), (.136, .382), (.112, .28), (.080, .18), (.05, .10), (.03, .06), (.0001, .06)], 40, rub=.006); B["steel"].add(move(move(n_, (.27, 0, .23), tilt=rot("z", 78)), (TX, TZ, 0), t), tone=-.6)
cable([(TX + .43, TZ + .1, .06), (TX + .75, TZ + .05, .05), (TX + .80, 3.7, .05), (TX + .80, 3.2, .20), (TX + .80, 2.86, .20)], .016, "pipe", .003); cable([(TX + .43, TZ - .02, .06), (TX + .66, TZ - .05, .05), (TX + .70, 3.7, .05), (TX + .70, 3.2, .20), (TX + .70, 2.86, .20)], .016, "pipe", .003)

# ------------- fuel: a tank strapped to the hull lower right, wrapped in crinkled foil. Big shape, big shadow
QX0, QX1, QZ, QR, QH = 1.55, 9.6, -5.05, .78, 1.02; nx, na = 1150, 480; u = np.linspace(0, 1, nx); q = np.linspace(-.62 * math.pi, 1.62 * math.pi, na); s = u * (QX1 - QX0); cap = np.sqrt(np.clip(1 - np.clip(1 - np.minimum(s, s[-1] - s) / .5, 0, 1) ** 2, 0, 1)); U, A_ = np.meshgrid(s, q, indexing="ij")
def folds(a, b, seed):
    """a blanket pulled tight between straps: long soft wrinkles along the tank, small sharp creases across them (ridged noise, stretched)"""
    r = np.random.default_rng(seed); h = 0 * a
    for ku, ka, w, ridge in ((.8, 1.2, .034, 0), (1.9, 2.6, .020, 1), (4.6, 5.2, .0105, 1), (11., 12., .0042, 1)):
        n = 64; t = r.random((n, n)); X_, Y_ = a * ku + r.uniform(0, 9), b * ka + r.uniform(0, 9); X_, Y_ = X_ + .35 * np.sin(Y_ * 1.3), Y_ + .5 * np.sin(X_ * 1.7); i, j = np.floor(X_).astype(int), np.floor(Y_).astype(int); f, g = X_ - i, Y_ - j; v = (t[i % n, j % n] * (1 - f) + t[(i + 1) % n, j % n] * f) * (1 - g) + (t[i % n, (j + 1) % n] * (1 - f) + t[(i + 1) % n, (j + 1) % n] * f) * g; h = h + (w * (1 - 4 * np.abs(v - .5)) if ridge else 4 * w * (v - .5))
    return h
h = folds(U, A_ * QR, 5); strap = np.min(np.abs(s[:, None] - np.array([(.75, 2.35, 4.0, 5.65, 7.3)])), 1); h = h * np.clip(strap / .16, .15, 1)[:, None]; rad = (QR * (.12 + .88 * cap))[:, None] + h; skin_at = lambda up: np.stack([QX0 + U, QZ + (rad + up) * np.sin(A_ - math.pi / 2), QH + (rad + up) * np.cos(A_ - math.pi / 2)], 2); B["foil"].add((skin_at(0.).reshape(-1, 3), [ring_faces(nx, na, False)], 0.)); lifted = skin_at(.0035)
def tape(i0, i1, j0, j1): q_ = lifted[i0:i1, j0:j1]; B["tape"].add((q_.reshape(-1, 3), [ring_faces(q_.shape[0], q_.shape[1], False)], 0.), tone=rng.normal(0, .5))
ip, jp = nx / (QX1 - QX0), na / (2.24 * math.pi * QR)                                    # grid steps per metre along and round the tank. The blankets are sewn from sheets: taped seams, buttons that hold the layers together
for q_ in (1.52, 3.2, 4.85, 6.5): c = int(q_ * ip); tape(c - 4, c + 4, 0, na)
for q_, a_, b_ in ((.30, .12, 3.15), (.30, 3.3, 7.9), (.52, .1, 7.9), (.71, .1, 4.8)): c = int(q_ * na); tape(int(a_ * ip), int(b_ * ip), c - int(.028 * jp), c + int(.028 * jp))
for q_, a_, l_, turn in ((2.0, .40, .16, 0), (3.62, .44, .22, 1), (5.2, .36, .14, 0), (6.05, .47, .2, 1), (1.1, .46, .13, 1)): i_, c = int(q_ * ip), int(a_ * na); k = int(l_ * (ip if turn else jp) / 2); tape(*((i_ - k, i_ + k, c - int(.03 * jp), c + int(.03 * jp)) if turn else (i_ - int(.03 * ip), i_ + int(.03 * ip), c - k, c + k)))
for i_ in range(int(.4 * ip), nx - 40, int(.41 * ip)):
    for c in range(20, na - 20, int(.36 * jp)): i2, j2 = i_ + int(rng.integers(-3, 4)), c + int(rng.integers(-2, 3)); q_ = lifted[i2, j2]; B["steel"].add((np.array([(q_[0] + .013 * math.cos(w), q_[1] + .013 * math.sin(w) * abs(math.cos(A_[i2, j2] - math.pi / 2)), q_[2] - .013 * math.sin(w) * math.sin(A_[i2, j2] - math.pi / 2) + .001) for w in np.arange(10) * math.pi / 5]), [np.arange(10)[None, :]], 0.))
for k in (.75, 2.35, 4.0, 5.65, 7.3): a = np.linspace(0, 2 * math.pi, 60); [B["steel"].add(tube(np.c_[np.full(60, QX0 + k + o), QZ + (QR + .022) * np.cos(a), QH + (QR + .022) * np.sin(a)], .010, 6)) for o in (-.03, .0, .03)]; B["part"].add(move(box(.16, 1.45, .06, .01), (QX0 + k, QZ, .010)), tone=-.2); [B["part"].add(tube([(QX0 + k, QZ + sg * .66, .05), (QX0 + k, QZ + sg * .70, QH)], .035, 12)) for sg in (-1, 1)]
B["steel"].add(move(lathe([(.30, 0), (.30, .05), (.16, .07), (.16, .16), (.10, .17), (.10, .30)], 36, rub=.005), (QX0 + .02, QZ, QH), tilt=rot("z", -90))); B["pipe"].add(tube(soft([(QX0 - .22, QZ, QH), (QX0 - .55, QZ, QH), (QX0 - .55, QZ, .14), (QX0 - .55, -2.75, .14), (QX0 - .55, -2.75, .0)], .16, 8), .042, 14)); [clampbar(QX0 - .55, (z,), (.14,), (.042,)) for z in (-4.2, -3.2)]

# ------------- ears: whips on the shoulder, seen against the dark
for x, z, L, lean in ((-3.4, 5.25, 3.1, .10), (-3.0, 5.35, 1.7, -.05), (-9.0, 5.0, 2.4, .2), (-12.4, 5.3, 4.2, .05)): B["part"].add(move(lathe([(.10, 0), (.10, .03), (.06, .05), (.045, .22), (.02, .26)], 24, rub=.004), (x, z, .01))); t = np.linspace(0, 1, 14); B["dark"].add(tube(np.c_[x + lean * L * t ** 1.5, np.full(14, z) + .05 * L * t, .24 + L * t], .013 * (1 - .7 * t) + .002, 8)); B["steel"].add(move(dome(.022, .022, 10, 4), (x + lean * L, z + .05 * L, .24 + L)))

# ------------- marks: chalk and grease pencil of three generations of repairs. Nobody can read them
def chalk(lines, x, z, s=1., turn=0., r=.0034, h=.0125):
    c, d = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    for l in lines:
        P = np.array(soft([(*p, 0.) for p in l], .3, 6))[:, :2] * s; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; q = np.linspace(0, L[-1], max(4, int(L[-1] / .012))); P = np.stack([np.interp(q, L, P[:, i]) for i in (0, 1)], 1) + rng.normal(0, .0012, (len(q), 2)); k = 0
        while k < len(P) - 2:
            n = int(rng.integers(6, 26)); Q = P[k:k + n + 1]; k += n + int(rng.random() < .35)
            if len(Q) > 2: v, f, e = tube(np.c_[x + Q[:, 0] * c - Q[:, 1] * d, z + Q[:, 0] * d + Q[:, 1] * c, np.zeros(len(Q))], r * rng.uniform(.7, 1.15), 6); B["chalk"].add((v * (1, 1, .015) + (0, 0, h - .0008), f, e), tone=rng.normal(-.2, .5))
def scrawl(words, s=.09):
    """quick shorthand: bows, hooks and small loops, one line per word, now and then a tick. No letters of any alphabet"""
    out, x = [], 0.
    for w in range(words):
        p = np.array((x, rng.uniform(0., .35) * s)); L = [p]
        for k in range(int(rng.integers(3, 7))):
            t = int(rng.integers(6))
            if t == 5: q = s * rng.uniform(.09, .15); c_ = p + (0, q); L += [c_ + q * np.array((math.sin(a), -math.cos(a))) for a in np.linspace(0, 2 * math.pi, 9)[1:]]; p = L[-1]
            else:
                e, b = (((.95, .06), .26), ((.70, -.10), -.24), ((-.13, -.66), .10), ((.46, .60), -.14), ((1.45, .02), .16))[t]; e = np.array(e) * s * rng.uniform(.7, 1.2); e[1] *= -1 if not -.45 * s < p[1] + e[1] < .95 * s else 1; n_ = np.array((-e[1], e[0])); L += [p + e * q + n_ * b * 4 * q * (1 - q) for q in (.25, .5, .75, 1.)]; p = p + e
        out.append([tuple(q) for q in L]); x = max(q[0] for q in L) + s * rng.uniform(.35, .75)
        if rng.random() < .4: out.append([(x - .30 * s, .50 * s), (x - .22 * s, .66 * s)])
    return out
ring_ = lambda r, a0=20, a1=395: [[(r * math.cos(math.radians(a)) * (1 + .05 * a / 360), r * math.sin(math.radians(a)) * .93) for a in np.linspace(a0, a1, 22)]]
tally = lambda n: [[(.034 * i + rng.normal(0, .003), rng.normal(0, .008)), (.034 * i + .020 + rng.normal(0, .004), .16 + rng.normal(0, .012))] for i in range(n)] + [[(-.045, -.012), (.034 * n + .03, .178)]]
chalk(ring_(.17), 3.35, -2.02, turn=10); chalk([[(0, 0), (.30, .10)], [(.21, .13), (.30, .10), (.24, .02)]], 2.75, -2.22, turn=8); chalk(scrawl(3, .085), 3.62, -1.78, turn=6); chalk([[(0, 0), (.10, .013), (.21, -.007), (.33, .012), (.47, -.004)]], 3.64, -1.90, turn=6)
chalk(tally(4), 7.35, .72, turn=4); chalk(tally(4), 7.62, .74, turn=4); chalk(tally(2)[:2], 7.90, .76, turn=4); chalk(scrawl(4, .10), -5.0, .98 - .22, turn=-3); chalk(scrawl(2, .08), -4.95, .60, turn=-2); chalk([[(0, 0), (.24, .24)], [(0, .24), (.24, 0)]], -3.9, .35, turn=5)
chalk(scrawl(3, .09), -.95, -2.72, turn=2); chalk(ring_(.11, 0, 360), -6.35, -3.05); chalk([[(0, 0), (0, -.42)], [(-.06, -.33), (0, -.42), (.06, -.33)]], -.72, 1.72, turn=12)
chalk([[(.13 * math.cos(math.radians(a)), .13 * math.sin(math.radians(a))) for a in np.linspace(75, 440, 26)], [(-.23, .045), (-.12, .062), (.02, .035), (.15, -.02), (.245, -.07), (.20, -.085), (.05, -.045), (-.10, .012), (-.22, .030)]], -.86, -.56, turn=0, r=.0040, h=.0118)      # somebody drew the planet with its ring beside her window

# ------------- what people left out here: a coiled hose on a hook, a strap end, splices on two ring frames
HX, HZ = 7.25, -.72; a = np.linspace(0, 2 * math.pi * 5.4, 260); k = np.random.default_rng(5); w1, w2 = k.normal(0, .012, 8), k.normal(0, .010, 8); turn_ = (a / (2 * math.pi)).astype(int); r_ = .205 + np.interp(a, np.linspace(0, a[-1], 8), w1); B["rubber"].add(tube(np.c_[HX + r_ * np.cos(a) + .012 * np.sin(a * 1.9), HZ - .17 + (r_ + .03) * np.sin(a) + .010 * np.cos(a * 2.3), .024 + .034 * (a / a[-1]) + .006 * np.sin(a * .7)], .0105, 8), tone=.4)
B["rubber"].add(tube(soft([(HX + .20, HZ - .18, .055), (HX + .28, HZ - .34, .04), (HX + .30, HZ - .62, .03), (HX + .20, HZ - .84, .05)], .12, 7), .0105, 8), tone=.4); B["steel"].add(tube([(HX + .20, HZ - .82, .05), (HX + .17, HZ - .92, .055)], .017, 10)); B["steel"].add(tube(soft([(HX, HZ + .09, .012), (HX, HZ + .09, .085), (HX, HZ + .0, .10)], .04, 5), .011, 8)); feet(HX, HZ + .09)
cable([(.55, 1.03, .09), (.62, .94, .10), (.60, .80, .05), (.70, .70, .09)], .007, "white", .004)
for x_, z_, L_ in ((2.8, -1.72, .62), (-2.8, 1.02, .46), (-8.4, -2.6, .7)):
    B["steel"].add(move(box(.17, L_, .010, .003), (x_, z_, .1645)), tone=.5); BOL.append(np.array([(x_ + a_, z_ + b_, .1745) for a_ in (-.055, .055) for b_ in np.linspace(-L_ / 2 + .05, L_ / 2 - .05, max(3, int(L_ / .11)))]))

# ------------- the second fuel tank, bare, upright on saddles just right of the picture of still 4: it throws the large shadow over the lower right. The camera meets it from about 22 m on
KX, KZ0, KZ1, KR, KH = 11.35, -9.4, -1.55, 1.52, 1.86; LL = KZ1 - KZ0; dome_ = [(KR * math.sin(q), .82 * (1 - math.cos(q))) for q in np.linspace(.01, math.pi / 2, 56)]
prof = [(.0001, 0.)] + dome_ + [(KR, k + o) for k in np.arange(1.7, LL - 1.2, 1.18) for o in (-.02, -.012, .012, .02)] + [(r, LL - h) for r, h in dome_[::-1]] + [(.0001, LL)]; prof = [(r + (.014 if any(abs(h - (k + o)) < 1e-6 for k in np.arange(1.7, LL - 1.2, 1.18) for o in (-.012, .012)) else 0.), h) for r, h in prof]
B["white"].add(move(lathe(prof, 160, rub=.006), (KX, KZ0, KH), tilt=rot("x", -90)), tone=-.35)
for z_ in np.arange(KZ0 + 1.1, KZ1 - .5, 1.95):
    a = np.linspace(-.5 * math.pi, 1.5 * math.pi, 90); B["steel"].add(tube(np.c_[KX + (KR + .02) * np.cos(a), np.full(90, z_), KH + (KR + .02) * np.sin(a)], .026, 8)); B["part"].add(move(box(2.5, .20, .07, .012), (KX, z_, .010)), tone=-.2)
    for s in (-1, 1): B["part"].add(tube([(KX + s * 1.12, z_, .06), (KX + s * 1.18, z_, KH - .95)], .062, 14)); B["part"].add(tube([(KX + s * .55, z_, .06), (KX + s * 1.12, z_, KH - 1.02)], .040, 10)); BOL.append(np.array([(KX + s * k, z_ + o, .080) for k in (.98, 1.20) for o in (-.07, .07)]))
B["steel"].add(move(lathe([(.42, 0.), (.42, .05), (.30, .06), (.30, .15), (.16, .16), (.16, .30)], 48, rub=.006), (KX, KZ1 - .06, KH), tilt=rot("x", -90))); B["pipe"].add(tube(soft([(KX, KZ1 + .2, KH), (KX, KZ1 + .62, KH), (KX, KZ1 + .62, .15), (KX - 1.6, KZ1 + .62, .15), (KX - 1.6, 2.2, .15), (KX - 1.6, 2.42, .275)], .2, 8), .058, 16)); [clampbar(KX - 1.6, (z_,), (.15,), (.058,)) for z_ in ()]
for z_ in (-.3, .6, 1.5): B["steel"].add(move(box(.22, .05, .10, .006), (KX - 1.6, z_, .011))); BOL.append(np.array([(KX - 1.69, z_, .11), (KX - 1.51, z_, .11)]))
rail(KX - 1.75, -3.2, KX - 1.75, -6.0)
# steps welded to it, an inspection cover, two lifting eyes
q_ = math.radians(-17); on = lambda a, z, up: (KX + (KR + up) * math.sin(a), z, KH + (KR + up) * math.cos(a))
for z_ in np.arange(KZ0 + 1.25, KZ1 - 1.0, .36):
    if abs(z_ - (KZ0 + 2.6)) > .5: B["rail"].add(tube(soft([on(q_ - .115, z_, -.01), on(q_ - .115, z_, .105), on(q_ + .115, z_, .105), on(q_ + .115, z_, -.01)], .035, 5), .0135, 10), tone=rng.normal(-.1, .4))
B["part"].add(move(lathe([(.36, -.02), (.36, .035), (.345, .045), (.27, .046), (.265, .060), (.0001, .075)], 72, rub=.005), on(q_, KZ0 + 2.6, 0.), tilt=rot("z", math.degrees(q_))), tone=.1)
for a in np.arange(20) * 2 * math.pi / 20: c = np.array(on(q_ + .312 * math.cos(a) / KR, KZ0 + 2.6 + .312 * math.sin(a), .050)); B["steel"].add(move(lathe([(.019, 0), (.019, .012), (.015, .016), (.0001, .016)], 12, rub=.001), c, tilt=rot("z", math.degrees(q_))))
for z_ in (KZ0 + .95, KZ1 - .95): B["steel"].add(tube([np.array(on(.55 + .055 * math.cos(a), z_ , .02 + .075 * (1 + math.sin(a)))) for a in np.linspace(0, 2 * math.pi, 20)], .016, 8))

# ------------- small signs of people: colour bands that tell which pipe is which, a strip of cloth on the rail above her window so that whoever is outside finds it
for i_, (z_, h_, r_) in enumerate(zip(PZ[:3], PH[:3], PR[:3])):
    for x_ in np.r_[np.arange(X0 + 1.9 + .55 * i_, X1 - 1, 5.6), np.arange(X0 + 4.6 - .4 * i_, X1 - 1, 11.2)]:
        for o_ in ((-.034, .034),) if i_ else ((-.052, -.012), (.012, .052)): q_ = np.linspace(x_ + o_[0], x_ + o_[1], 3); B[f"band{i_}"].add(tube(np.c_[q_, np.interp(q_, *LINE[i_][:2]), np.interp(q_, LINE[i_][0], LINE[i_][2])], r_ * 1.012 + .0016, 18), tone=rng.normal(0, .5))
def strip(P, W):
    """a band of cloth along the points P, W = half its width as a vector at every point"""
    n = len(P); v = np.concatenate([P - W, P - W * .33, P + W * .33, P + W]); f = np.concatenate([np.stack([np.arange(n - 1), np.arange(n - 1) + 1, np.arange(n - 1) + n + 1, np.arange(n - 1) + n], 1) + k * n for k in range(3)]); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; w = np.linalg.norm(W, axis=1); B["cloth"].add((v, [f], 0.), local=np.concatenate([np.c_[L, k * w, 0 * L] for k in (-1, -.33, .33, 1)]), wh=(L[-1], 2 * w.max()))
RX, RZ, RH = .16, 1.0275, .088; t_ = np.linspace(0, 1, 90)
for L_, a_, k_, w_ in ((.44, 203., 1.0, .020), (.31, 160., -1.3, .020)):
    c_, s_ = math.cos(math.radians(a_)), math.sin(math.radians(a_)); u_ = L_ * (t_ - .10 * np.sin(3.1 * t_)); o_ = k_ * (.046 * np.sin(5.2 * t_) + .012 * np.sin(11. * t_) * t_); up_ = .020 + .125 * np.sin(2.2 * t_) * (1 if k_ > 0 else .5) + .016 * np.sin(9.5 * t_) * t_; P_ = np.c_[RX + u_ * c_ - o_ * s_, RZ + u_ * s_ + o_ * c_, RH + up_]
    tw = .5 + k_ * (1.9 * t_ + .5 * np.sin(4 * t_)); strip(P_, (w_ * (.45 + .55 * np.minimum(1, t_ / .16)))[:, None] * np.c_[-s_ * np.cos(tw), c_ * np.cos(tw), np.sin(tw)])
for o_ in (-.007, .0, .008): a = np.linspace(0, 2 * math.pi, 22); B["cloth"].add(tube(np.c_[RX + o_ + .003 * np.sin(a * 2), RZ + .0205 * np.cos(a), RH + .0205 * np.sin(a)], .0052, 8))
B["cloth"].add(move(dome(.013, .011, 14, 5), (RX, RZ, RH + .018)))

# ------------- the second tank has been in use for a long time: staggered weld seams, three riveted patches, a heater wire under clips, a faded ring that tells what is inside, two hits. At the end and with its own random numbers, so nothing else moves
r2_ = np.random.default_rng(23); D_ = math.radians; ont = lambda a, z, up: (KX + (KR + up) * math.sin(a), z, KH + (KR + up) * math.cos(a))
def onto(p):
    """flat piece (x = metres round the tank from the side that faces the camera, z, h) -> laid on the tank"""
    v = np.asarray(p[0], float); a = v[:, 0] / KR; return np.stack([KX + (KR + v[:, 2]) * np.sin(a), v[:, 1], KH + (KR + v[:, 2]) * np.cos(a)], 1), p[1], p[2]
ks_ = [.82] + list(np.arange(1.7, LL - 1.2, 1.18)) + [LL - .82]
for (k0, k1), a_ in zip(zip(ks_[:-1], ks_[1:]), (28, 64, -38, 47, 36, 70)): B["weld"].add(weld([ont(D_(a_), KZ0 + z_, .001) for z_ in np.linspace(k0 + .03, k1 - .03, 12)], .0075, .011, r2_), tone=-.2)
for a0, a1, z0, z1, t_ in ((27, 57, -5.18, -4.56, .5), (41, 55, -7.42, -6.76, -.7), (-63, -41, -3.95, -3.18, .2)):
    x0_, w_, d_ = D_(a0) * KR, D_(a1 - a0) * KR, z1 - z0; v_, f_, e_ = slab(d_, w_, -.002, .007, .003, nz=24); B["part"].add(onto((v_[:, [1, 0, 2]] + (x0_, z0, 0), [q[:, ::-1] for q in f_], e_)), tone=t_)
    nx_, nz_ = round((w_ - .07) / .075), round((d_ - .07) / .075); X_, Z_ = np.linspace(x0_ + .035, x0_ + w_ - .035, nx_ + 1), np.linspace(z0 + .035, z1 - .035, nz_ + 1); at_ = np.array([(x, z, .006) for x in X_ for z in (Z_[0], Z_[-1])] + [(x, z, .006) for z in Z_[1:-1] for x in (X_[0], X_[-1])]); B["steel"].add(onto(many(dome(.0115, .0075, 12, 3), at_)))
for z0, z1 in ((-2.93, -2.70), (-2.655, -2.61)): B["band0"].add(move(lathe([(KR + .0022, z0), (KR + .0022, z1)], 160), (KX, 0, KH), tilt=rot("x", -90)), tone=-.2)
aw_ = D_(21); straps_ = np.arange(KZ0 + 1.1, KZ1 - .5, 1.95); up_ = lambda z: .026 + .034 * sum(math.exp(-((z - s) / .07) ** 2) for s in straps_)      # the wire climbs over the straps
wire_ = [(KX + (r + .02) * math.sin(aw_), KZ1 - h + .02, KH + (r + .02) * math.cos(aw_)) for r, h in dome_ if r > .40] + [ont(aw_ + .006 * math.sin(5 * z), z, up_(z)) for z in np.arange(KZ1 - .90, KZ0 + .95, -.03)]; B["rubber"].add(tube(wire_, .0125, 10), tone=.3)
for z_ in np.arange(KZ1 - 1.18, KZ0 + 1.0, -.59): B["steel"].add(move(box(.085, .034, .040, .004), ont(aw_ + .006 * math.sin(5 * z_), z_, -.001), tilt=rot("z", 21)))
for a_, z_, k_ in ((34, -6.02, 1.), (12, -3.62, .7)): B["steel"].add(move(lathe([(.066 * k_, 0.), (.047 * k_, .013), (.036 * k_, .010), (.024 * k_, .002), (.0001, .001)], 28, rub=.003), ont(D_(a_), z_, 0.), tilt=rot("z", a_)))
for z_ in (KZ0 + .95, KZ1 - .95): B["part"].add(move(box(.26, .11, .016, .004), ont(.55, z_, -.004), tilt=rot("z", math.degrees(.55)))); B["steel"].add(onto(many(dome(.014, .010, 12, 3), [(.55 * KR + o_, z_, .011) for o_ in (-.105, .105)])))
