"""The V8. All sizes in metres. Drawn around the crank centre (y 0, z ZC); a bank is drawn upright in (x, v, u): u along the bores away from the crank, v outwards."""
from geo import *          # drawn 0.27 m too far back; Parts(-.27) moves everything to the final place (block x .92 to 1.454)
ZC = .42; s2 = .5 ** .5; RT = .0492; LR = .165; DECK = .262; BORE = .049; CH = .045
PC = [1.274 + .122 * i for i in range(4)]; M = [1.213 + .122 * i for i in range(5)]; X0, X1 = 1.190, 1.724
BR = np.eye(4); BR[:3, 1] = 0, s2, -s2; BR[:3, 2] = 0, s2, s2; BR[2, 3] = ZC; BL = MIR @ BR; BANK = {'L': BL, 'R': BR}; ZT = T(0, 0, ZC)
XC = {'L': [p - .012 for p in PC], 'R': [p + .012 for p in PC]}; THETA = 24.0; PIN = [0, 90, 270, 180]
def mir(p): p = np.asarray(p, float); return np.concatenate([p, (p * (-1, 1))[::-1]])
def uv(v, u): return A(s2 * (u + v), s2 * (u - v))          # bank drawing (v, u) -> car (y, z above the crank), right side
def yz(p, x0, x1, bevel=0, holes=(), r=0, n=4, **k):        # a yz drawing pushed from x0 to x1
    p = ccw(p); p = fillet(p, r, n) if np.any(r) else p; return prism(p, x1 - x0, bevel, holes, **k).move(T(x0) @ AX)
def pinpos(i): a = np.radians(THETA + PIN[i]); return A(np.sin(a) * RT, np.cos(a) * RT)     # y, z of the crank pin
def pist(bank, i):
    """(height of the piston pin along the bore, crank pin in bank coordinates (v, u))"""
    y, z = pinpos(i); y = -y if bank == 'L' else y; u, v = s2 * (y + z), s2 * (y - z); return u + (LR ** 2 - v ** 2) ** .5, (v, u)

def build(P):
    E = lambda n, g, f, group='engine', **k: P.add(n, g, f, group=group, **k)
    # ---------------------------------------------------------------- block
    half = [(.168, -.052), (.168, -.040), (.151, -.032), (.147, .0226), uv(.088, DECK), uv(-.092, DECK), (.0349, .165)]
    rad = [.002, .003, .008, .02, .004, .004, .012]; o = mir(half); rr = np.r_[rad, rad[::-1]]; body = yz(o, X0, X1, .002, r=rr)
    rib = [(.158, -.045), (.158, .0186), uv(.099, DECK - .012), uv(.080, DECK - .012), (.12, -.045)]; ribs = [yz(q, x - .005, x + .005, .0015, r=.003) for x in [1.205, 1.335, 1.457, 1.579, 1.708] for q in (np.array(rib), np.array(rib) * (-1, 1))]
    cav = mir([(.135, -.07), (.135, .018), uv(.074, .125), uv(-.068, .125), (.026, .152)]); bays = [yz(cav, M[i] + .010, M[i + 1] - .010, .003, r=np.r_[0, .012, .008, .008, .004, .004, .008, .008, .012, 0]) for i in range(4)]
    B = U(body, ribs) - U(bays); jk, bar, bores, small = [], [], [], []
    for b in 'LR':
        Q = BANK[b]; jk.append(mv(prism(rrect(1.714 - 1.200, .138, .012, 5, (1.457, .007)), .112, .004, z0=.138), Q)); bar += [mv(cyl(.0530, (x, 0, .116), (x, 0, .2575), 72), Q) for x in XC[b]]
        bores += [mv(cyl(BORE, (x, 0, .08), (x, 0, .30), 72), Q) for x in XC[b]] + [mv(lathe([(0, .2595), (BORE, .2595), (BORE + .003, DECK + .0005), (BORE + .003, .29), (0, .29)], 72), Q @ T(x)) for x in XC[b]]
        for x in [1.207] + [q - (.012 if b == 'L' else -.012) for q in M[1:4]] + [1.707]:
            small += [mv(cyl(.0055, (x, v, .24), (x, v, .28), 14), Q) for v in (.068, -.052)]
        small += [mv(cyl(.0195, (x, .06, .19), (x, .12, .19), 32), Q) for x in XC[b]]
        small += [mv(cyl(.0112, (0, 0, -.030), (0, 0, .072), 20), T(x + e, 0, ZC) @ (MIR if b == 'L' else np.eye(4)) @ frame((0, .034, .1596), (0, .206, .149))) for x in XC[b] for e in (-.024, .024)] + [mv(cyl(.0068, (0, 0, .03), (0, 0, .25), 14), T(x + e, 0, ZC) @ (MIR if b == 'L' else np.eye(4)) @ frame((0, .034, .1596), (0, .206, .149))) for x in XC[b] for e in (-.024, .024)]
    jm = U(jk) - U(bar); small += [cyl(.0343, (X0 - .01, 0, ZC), (X1 + .01, 0, ZC), 48), cyl(.0475, (1.7085, 0, ZC), (X1 + .01, 0, ZC), 48), cyl(.0135, (1.272, -.078, ZC + .10), (1.272, -.078, ZC + .24), 24), cyl(.0245, (X0 - .01, 0, ZC + .135), (X1 + .01, 0, ZC + .135), 40), box((X0 - .01, -.063, ZC - .08), (X1 + .01, .063, ZC), 0, 0)]
    win = [yz(np.array([(.072, .012), (.118, .004), (.120, .036), (.085, .068)]) * (k, 1), X0 + .032, X1 - .032, 0, r=.012) .move(ZT) for k in (1, -1)]
    B = (mv(B, ZT) - jm - U(bores, small)) - U(win)
    E('block', B, 'iron')
    caps = []
    for x in M:
        q = fillet([(-.0615, -.0008), (-.0615, -.030), (-.040, -.056), (.040, -.056), (.0615, -.030), (.0615, -.0008)], [.002, .006, .012, .012, .006, .002], 5); c = yz(q, x - .011, x + .011, .002).move(ZT); c = cut(c, cyl(.0343, (x - .02, 0, ZC), (x + .02, 0, ZC), 48)); caps.append(U(c, [hexb((x, y, ZC - .047), (0, 0, -1), .016, .010) for y in (-.047, .047)], [box((x - .010, y - .012, ZC - .048), (x + .010, y + .012, ZC - .03), .004, .001) for y in (-.047, .047)]))
    E('main_caps', cat(caps), 'iron')
    E('core_plugs', cat([mv(lathe(round_prof([(0, -.002), (.0165, -.002), (.0165, .004), (.0188, .004), (.0188, -.006), (0, -.006)], .001), 32), BANK[b] @ frame((x, .088, .19), (0, 1, 0))) for b in 'LR' for x in XC[b]]), 'brass')
    # ---------------------------------------------------------------- crankshaft
    cr = [cyl(.0325, (1.176, 0, 0), (M[0] + .015, 0, 0), 40, .001)] + [cyl(.0325, (x - .0155, 0, 0), (x + .0155, 0, 0), 40) for x in M[1:4]] + [cyl(.0325, (M[4] - .0155, 0, 0), (1.722, 0, 0), 40), cyl(.046, (1.712, 0, 0), (1.7275, 0, 0), 48, .0015), cyl(.019, (1.075, 0, 0), (1.18, 0, 0), 32, .001)]
    for i, x in enumerate(PC):
        a = np.radians(THETA + PIN[i]); y, z = pinpos(i); d = A(np.sin(a), np.cos(a)); n = A(d[1], -d[0]); cr.append(cyl(.0280, (x - .027, y, z), (x + .027, y, z), 40))
        t = np.radians(np.linspace(-68, 68, 22)); cw = -d * .082 * np.cos(t)[:, None] + n * .082 * np.sin(t)[:, None]; arm = np.concatenate([circ(.040, 40, d * RT), circ(.044, 40)]); neck = hull(arm)
        fan = fillet(np.concatenate([cw, [n * .040 + d * .012, -n * .040 + d * .012]]), np.r_[.008, np.zeros(20), .008, .02, .02], 4)
        for e in (-1, 1):
            f = lambda q, h, b: yz(q, x + e * .036 - h / 2, x + e * .036 + h / 2, b); cr += [f(neck, .0200, .002), f(fan, .0200, .0025)]
    cr = U(cr); holes = [cyl(.009, (x - .05, *(pinpos(i) * 1.02)), (x + .05, *(pinpos(i) * 1.02)), 20) for i, x in enumerate(PC)]
    E('crankshaft', mv(cr - U(holes), ZT), 'stainless')
    # ---------------------------------------------------------------- pistons, pins, rings, rods. Front to back: driver's side 1 3 5 7, other side 2 4 6 8
    for b in 'LR':
        for i, x in enumerate(XC[b]):
            n = 2 * i + (1 if b == 'L' else 2); g = f'piston_{n}'; h, (pv, pu) = pist(b, i); Q = BANK[b] @ T(x, 0, h); ro = .0482
            prof = [(0, .0465), (.020, .0462), (.030, .045), (ro - .0012, .045), (ro, .0438)]
            for z in (.0385, .0310, .0235): prof += [(ro, z), (ro - .0042, z), (ro - .0042, z - .0032), (ro, z - .0032)]
            prof += [(ro, -.030), (ro - .001, -.031), (ro - .0062, -.031), (ro - .0062, .008), (ro - .013, .022), (.028, .0285), (0, .0300)]
            pc = U(lathe(prof, 72), [cyl(.0165, (k * .019, 0, 0), (k * .0455, 0, 0), 28) for k in (1, -1)], [box((k * .021, -.004, 0), (k * .041, .004, .036), 0, 0) for k in (1, -1)])
            pc = cut(pc, cyl(.0112, (-.06, 0, 0), (.06, 0, 0), 28), [box((k * .0385, -.026, -.04), (k * .06, .026, .0145), .010, 0, 'x', 5) for k in (1, -1)]); pc = U(pc, [cyl(.0165, (k * .019, 0, 0), (k * .0425, 0, 0), 28) for k in (1, -1)]) - asm(cyl(.0112, (-.06, 0, 0), (.06, 0, 0), 28))
            E(g, mv(pc, Q), 'aluminum', g)
            E(f'piston_pin_{n}', mv(ring(.0108, .006, (-.0415, 0, 0), (.0415, 0, 0), 28, .0008), Q), 'chrome', g)
            E(f'piston_rings_{n}', mv(cat([ring(.0488, .0446, (0, 0, z - .0029), (0, 0, z - .0003), 72, .0004) for z in (.0385, .0310, .0235)]), Q), 'stainless', g)
            d = A(0, -pv, h - pu); L = np.linalg.norm(d); d /= L; F = BANK[b] @ frame((x, pv, pu), d, (1, 0, 0))              # local: z up the rod, x along the engine, y across
            Y = frame((0, 0, 0), (1, 0, 0), (0, 1, 0)); f = lambda q, w, bv, hol=(): prism(q, w, bv, hol, z0=-w / 2).move(Y)
            big = f(circ(.0385, 48), .0232, .002); lug = f(rrect(.092, .034, .006, 4), .0215, .002); sm = f(circ(.0175, 36, (0, L)), .0200, .0018); beam = f(np.array([(-.0185, .020), (.0185, .020), (.0115, L - .010), (-.0115, L - .010)]), .0165, .0015)
            pocket = [f(fillet([(-.0125, .046), (.0125, .046), (.0068, L - .026), (-.0068, L - .026)], .004), .012, .0012).move(T(k * .0092)) for k in (1, -1)]
            rod = U(big, lug, sm, beam) - U(pocket, cyl(.0287, (-.03, 0, 0), (.03, 0, 0), 48), cyl(.0111, (-.03, 0, L), (.03, 0, L), 28))
            bolts = [U(cyl(.0042, (0, y, -.026), (0, y, .022), 12), hexb((0, y, -.0165), (0, 0, -1), .0125, .009), hexb((0, y, .0165), (0, 0, 1), .0125, .006)) for y in (-.0375, .0375)]
            E(f'rod_{n}', mv(U(rod, bolts), F), 'iron', g)
    # ---------------------------------------------------------------- camshaft, chain, lifters, valve gear
    cz = ZC + .135; cam = [cyl(.0145, (1.150, 0, 0), (1.715, 0, 0), 28, .001)] + [cyl(.0238, (x - .010, 0, 0), (x + .010, 0, 0), 40, .001) for x in M]; order = [1, 8, 4, 3, 6, 5, 7, 2]
    for b in 'LR':
        for i, x in enumerate(XC[b]):
            n = 2 * i + (1 if b == 'L' else 2); ph = order.index(n) * 45
            for e in (-.024, .024): a = np.radians(ph + (0 if e < 0 else 105) + (45 if b == 'R' else -45)); q = hull(circ(.0165, 28), circ(.0085, 16, (np.sin(a) * .0145, np.cos(a) * .0145))); cam.append(yz(q, x + e - (.0055 if b == 'L' else .0045), x + e + (.0045 if b == 'L' else .0055), .001))
    E('camshaft', mv(U(cam), T(0, 0, cz)), 'stainless')
    def gear(r, n, x0, x1, bore): a = np.arange(n * 4) * 2 * pi / (n * 4); k = np.tile([0, 1, 1, 0], n); q = np.stack([(r + .004 * k) * np.cos(a), (r + .004 * k) * np.sin(a)], 1); return cut(yz(q, x0, x1, .0008), cyl(bore, (x0 - .01, 0, 0), (x1 + .01, 0, 0), 32))
    cs = gear(.052, 36, 1.157, 1.171, .0147); cs = cut(cs, [cyl(.011, (1.14, .033 * np.cos(a), .033 * np.sin(a)), (1.18, .033 * np.cos(a), .033 * np.sin(a)), 20) for a in np.arange(5) * 2 * pi / 5]); E('cam_sprocket', mv(cs, T(0, 0, cz)), 'iron'); E('crank_sprocket', mv(gear(.025, 18, 1.157, 1.171, .0192), ZT), 'iron')
    def loop(cs, w, t, x, step=.012, teeth=0):
        q = hull(*[circ(r, 96, c) for r, c in cs]); q = np.concatenate([q, q[:1]]); l = even(np.c_[np.full(len(q), x), q], step)[:-1]; return sweep(l, A((-t / 2, -w / 2), (t / 2, -w * .32), (t / 2, w * .32), (-t / 2, w / 2)), up=(1, 0, 0), loop=True)
    E('timing_chain', mv(loop([(.061, (0, .135)), (.034, (0, 0))], .011, .005, 1.164, .008), ZT), 'iron')
    lif, push, valves, springs, rock = [], [], [], [], []
    for b in 'LR':
        W = MIR if b == 'L' else np.eye(4); Q = BANK[b]
        for x in XC[b]:
            for e, rv in ((-.024, .0200), (.024, .0175)):
                F = T(x + e, 0, ZC) @ W @ frame((0, 0, .135), (0, .206, .149)); lif.append(mv(cut(cyl(.0103, (0, 0, .019), (0, 0, .066), 24, .001), cyl(.0065, (0, 0, .05), (0, 0, .08), 16)), F)); push.append(mv(U(cyl(.0042, (0, 0, .051), (0, 0, .262), 12), lathe([(0, .257), (.0045, .2585), (.0058, .262), (.0045, .2655), (0, .267)], 12)), F))
                valves.append(mv(lathe([(0, .2715), (rv - .002, .2715), (rv, .2735), (rv, .2755), (rv - .005, .2790), (.0075, .286), (.0046, .297), (.0046, .3605), (.0038, .362), (0, .362)], 28), Q @ T(x + e))); springs.append(mv(coil((0, 0), .3227, .3513, .0125, .0021, 4.2, 7, 18), Q @ T(x + e))); valves.append(mv(lathe(round_prof([(.0048, .3520), (.0155, .3520), (.0155, .3545), (.0095, .3575), (.0048, .3575)], .0006, 1, True), 24, closed=True), Q @ T(x + e)))
                r = U(prism(fillet([(-.0585, .3560), (-.040, .3700), (-.024, .3735), (.002, .3690), (.006, .3630), (-.003, .3625), (-.022, .3560), (-.038, .3545), (-.052, .3540)], .004, 3), .0105, .0012, z0=-.00525).move(AX), prism(circ(.0135, 28, (-.030, .3645)), .018, .001, z0=-.009).move(AX), cyl(.0058, (0, -.0535, .352), (0, -.0535, .371), 12, .001)); rock.append(mv(cut(r, cyl(.0083, (-.03, -.030, .3645), (.03, -.030, .3645), 24)), Q @ T(x + e)))
    E('lifters', cat(lif), 'stainless', 'valvegear'); E('pushrods', cat(push), 'stainless', 'valvegear'); E('valves', cat(valves), 'stainless'); E('valve_springs', cat(springs), 'stainless', 'valvegear'); E('rocker_arms', cat(rock), 'iron', 'valvegear')
    for b in 'LR':
        Q = BANK[b]; xs = XC[b]; E(f'rocker_shaft_{b}', mv(U(ring(.0080, .005, (xs[0] - .05, -.030, .3645), (xs[3] + .05, -.030, .3645), 24, .0006), [cut(box((x - .006, -.042, .331), (x + .006, -.018, .3745), .003, .001), cyl(.007, (x - .02, -.030, .3645), (x + .02, -.030, .3645), 24)) for x in [xs[0] - .046] + [k + .061 for k in xs[:3]] + [xs[3] + .046]]), Q), 'stainless', 'valvegear')
    # ---------------------------------------------------------------- heads
    H0 = DECK + .0015; HX0, HX1 = 1.192, 1.722
    for b in 'LR':
        Q = BANK[b]; xs = XC[b]; sec = [(-.092, H0), (.085, H0), (.085, .315), (.074, .3345), (-.078, .3345), (-.092, .318)]; a = prism(fillet(ccw(sec), .004, 3), HX1 - HX0, .003).move(T(HX0) @ AX)
        inn = prism(fillet(ccw([(-.084, H0 + .008), (.077, H0 + .008), (.077, .312), (.067, .327), (.067, .36), (-.071, .36), (-.071, .327), (-.084, .315)]), [.006, .006, .004, .002, 0, 0, .002, .004], 3), HX1 - HX0 - .020, .003).move(T(HX0 + .010) @ AX)
        bolt_x = [HX0 + .0165] + [k + .061 for k in xs[:3]] + [HX1 - .0165]; add, sub = [], []
        for x in xs:
            sub.append(lathe([(0, .25), (.0470, .25), (.0470, H0 + .0028), (.0450, H0 + .0040), (0, H0 + .0040)], 72, T(x))); sub += [cyl(rv + .0012, (x + e, 0, .25), (x + e, 0, .29), 36) for e, rv in ((-.024, .0200), (.024, .0175))]
            for e, sg in ((-.024, -1), (.024, 1)):
                end = -.094 if sg < 0 else .087; path = spline([(x + e, sg * .052, .3000), (x + e, end * .80, .2995), (x + e, end, .298)], .006); add.append(tube(path[:-1], .0186, 28)); sub.append(tube(np.concatenate([[path[0] - (0, sg * .01, 0)], path, [path[-1] + (0, sg * .01, 0)]]), .0155, 28))
            pd = unit(A(-.12, .83, .30)); p0 = A(x - .018, .030, .2745); add.append(cyl(.0125, p0 + pd * .045, p0 + pd * .066, 24, .001)); sub += [cyl(.0066, p0 - pd * .01, p0 + pd * .05, 20), cyl(.0095, p0 + pd * .042, p0 + pd * .12, 24)]
        bodyh = asm(a) - asm(inn); chamb = U(add); bound = asm(a); h = (bodyh + (chamb ^ bound) + U([cyl(.0125, (x - .018, .030, .2745) + pd * .05, (x - .018, .030, .2745) + pd * .0665, 24, .001) for x in xs])) - U(sub)
        h = h - U([cyl(.0055, (x, v, .24), (x, v, .29), 14) for x in [1.207] + [q - (.012 if b == 'L' else -.012) for q in M[1:4]] + [1.707] for v in (-.052,)])
        E(f'head_{b}', mv(h, Q), 'iron')
        plugs = []
        for x in xs:
            F = frame(A(x - .018, .030, .2745) + pd * .014, pd); plugs.append(mv(U(lathe([(0, .0005), (.0014, .0005), (.0014, .0225), (.0058, .024), (.0058, .0415), (.0088, .042), (.0088, .0485), (.0062, .050), (.0052, .066), (.0040, .067), (.0040, .073), (0, .073)], 20), prism(circ(.0098, 6), .008, .001, z0=.050)), F))
        E(f'spark_plugs_{b}', mv(cat(plugs), Q), ['chrome'])
        # valve cover: thin pressed shell with a raised panel, ribs, flange and bolts
        lx, cx = HX1 - HX0 - .004, (HX0 + HX1) / 2; u0 = .3362; out = prism(rrect(lx - .022, .134, .026, 7, (cx, -.002)), .080, 0, z0=u0, bev2=.024, bn=7); pan = prism(rrect(lx - .110, .070, .016, 6, (cx, -.002)), .012, 0, z0=u0 + .068, bev2=.005, bn=3); fl = prism(rrect(lx, .160, .010, 5, (cx, -.002)), .0045, .001, z0=u0)
        inn = prism(rrect(lx - .029, .127, .0225, 7, (cx, -.002)), .0765 + .01, 0, z0=u0 - .01, bev2=.0205, bn=7); ip = prism(rrect(lx - .117, .063, .0125, 6, (cx, -.002)), .012, 0, z0=u0 + .0645, bev2=.004, bn=3)
        fins = [prism(rrect(lx - .150, .0042, .002, 3, (cx, -.002 + k * .0125)), .0055, 0, z0=u0 + .079, bev2=.0016, bn=3) for k in (-2, -1, 0, 1, 2)]; vb = [hexb((cx + k * (lx / 2 - .035) / 2 * 1.0, v, u0 + .0043), (0, 0, 1), .0105, .006) for k in (-2, -1, 0, 1, 2) for v in (-.0757, .0717)]
        v = (U(out, fl) - asm(inn)) + U(vb)
        cap_x = xs[0] + .02 if b == 'R' else xs[3] - .01
        E(f'valve_cover_{b}', mv(v, Q), 'iron')
        E(f'oil_cap_{b}', mv(lathe(round_prof([(0, .4140), (.0165, .4140), (.0165, .4360), (.0235, .4370), (.0235, .4560), (.020, .4600), (.012, .4600), (.010, .4570), (0, .4570)], .0015), 40), Q @ T(cap_x, -.002)), 'chrome')
    # ---------------------------------------------------------------- intake manifold, hollow, with eight runners
    CX = 1.4905; W = {'L': MIR, 'R': np.eye(4)}; add, sub = [box((CX - .080, -.066, .258), (CX + .080, .066, .2985), .014, .005, n=5), box((CX - .072, -.082, .291), (CX + .072, .082, .3025), .010, .0015, n=5)], [box((CX - .073, -.059, .265), (CX + .073, .059, .291), .010, .003, n=5)] + [cyl(.0185, (CX + i * .026, j * .025, .28), (CX + i * .026, j * .025, .32), 32) for i in (-1, 1) for j in (-1, 1)]
    for b in 'LR':
        fl = mv(prism(rrect(.512, .043, .010, 5, (1.457, .300)), .011, .0015).move(frame((0, -.0940, 0), (0, -1, 0), (1, 0, 0))), np.linalg.inv(ZT) @ BANK[b]); add.append(fl)
        for i, x in enumerate(XC[b]):
            xp = x - .024; tx = CX + [-.052, -.020, .020, .052][i]; e = W[b][:3, :3]; p = A((xp, *uv(-.093, .300)), (xp, *uv(-.112, .3005)), ((xp * .7 + tx * .3), .100, .2895), (tx, .055, .280)) @ e.T; q = spline(p, .007); add.append(tube(q, .0210, 24)); sub.append(tube(np.concatenate([[q[0] * 2 - q[1]], q, [q[-1] * 2 - q[-3]]]), .0160, 24))
        add += [mv(hexb((x, -.105, u), (0, -1, 0), .013, .008), np.linalg.inv(ZT) @ BANK[b]) for x in [1.213] + [k + .037 for k in XC[b][:3]] + [1.700] for u in (.300,)]
    wx = 1.2085; wp = spline(A((wx, *uv(-.094, .300) * (-1, 1)), (wx, -.110, .296), (wx, -.05, .290), (wx, .05, .290), (wx, .110, .296), (wx, *uv(-.094, .300))), .008); add += [tube(wp, .0165, 24), cyl(.026, (wx, -.012, .285), (wx, -.012, .318), 32, .002)]; sub += [tube(wp[2:-2], .0120, 24), cyl(.018, (wx, -.012, .285), (wx, -.012, .33), 32)]
    E('intake_manifold', mv(U(add) - U(sub, cyl(.0135, (1.272, -.078, .2), (1.272, -.078, .33), 24)), ZT), 'iron')
    th = U(lathe([(.0185, .319), (.031, .319), (.031, .326), (.024, .330), (.024, .336), (.0185, .336)], 32, T(wx, -.012), True)); el = tube(bend(A((wx, -.012, .330), (wx, -.012, .356), (wx - .055, -.012, .362)), .022, .005), .0225, 24, .0175); E('thermostat_housing', mv(U(th, el, [hexb((wx, -.012 + k * .026, .326), (0, 0, 1), .010, .006) for k in (-1, 1)]), ZT), 'aluminum')
    E('valley_cover', mv(slab(np.stack([np.stack([np.full(17, x), np.linspace(-.066, .066, 17), .206 + .006 * np.cos(np.linspace(-pi / 2, pi / 2, 17)) + .0025 * (np.sin(x * 90) > 0.2)], 1) for x in np.linspace(1.198, 1.716, 60)]), .003), ZT), 'iron')
    # ---------------------------------------------------------------- four-barrel carburetor
    cb = [box((CX - .064, -.072, .3032), (CX + .064, .072, .3140), .010, .0015, n=5), box((CX - .054, -.052, .312), (CX + .054, .052, .358), .008, .003, n=4), box((CX - .046, -.086, .322), (CX + .046, -.046, .356), .009, .004, n=4), box((CX - .046, .046, .322), (CX + .046, .086, .356), .009, .004, n=4), box((CX - .058, -.088, .354), (CX + .058, .088, .3605), .010, .0012, n=4), cyl(.050, (CX, 0, .356), (CX, 0, .3835), 48, .0015), cyl(.055, (CX, 0, .3765), (CX, 0, .3805), 48, .001), cyl(.021, (CX + .02, .080, .338), (CX + .02, .108, .338), 32, .002), cyl(.025, (CX + .02, .100, .338), (CX + .02, .106, .338), 32, .001), cyl(.012, (CX - .058, -.06, .340), (CX - .078, -.06, .340), 6, .001)]
    cb += [hexb((CX + i * .054, j * .062, .314), (0, 0, 1), .0115, .007) for i in (-1, 1) for j in (-1, 1)] + [lathe([(0, .360), (.0045, .360), (.0045, .3625), (.003, .3635), (0, .3635)], 14, T(CX + i * .05, j * .078)) for i in (-1, 0, 1) for j in (-1, 1)]
    sb = [cyl(.0185, (CX + i * .026, j * .025, .29), (CX + i * .026, j * .025, .362), 32) for i in (-1, 1) for j in (-1, 1)] + [cyl(.045, (CX, 0, .3585), (CX, 0, .40), 48)]
    cb2 = [cyl(.0028, (CX + i * .026, -.095, .3085), (CX + i * .026, .082, .3085), 12) for i in (-1, 1)] + [lathe([(0, -.0008), (.0178, -.0008), (.0178, .0008), (0, .0008)], 32, frame((CX + i * .026, j * .025, .3085), (.35, 0, 1))) for i in (-1, 1) for j in (-1, 1)]
    vent = [ring(.0095, .0075, (CX + i * .026, j * .025, .335), (CX + i * .026, j * .025, .349), 20) for i in (-1, 1) for j in (-1, 1)] + [box((CX + i * .026 - .0015, j * .025 - .0186, .340), (CX + i * .026 + .0015, j * .025 + .0186, .344), 0, 0) for i in (-1, 1) for j in (-1, 1)]
    lever = [prism(fillet(A((-.010, -.012), (.012, -.010), (.010, .030), (-.002, .034), (-.012, .012)), .004), .0025, .0004).move(frame((CX + i * .026, -.0965, .3085), (0, -1, 0))) for i in (-1, 1)] + [cyl(.0022, (CX - .022, -.0985, .334), (CX + .030, -.0985, .334), 10)]
    E('carburetor', mv(U(U(cb) - U(sb), cb2, vent, lever), ZT), 'aluminum')
    # ---------------------------------------------------------------- big round air cleaner: pan, pleated paper ring, lid, snorkel
    za = .798; pan = [(.047, .000), (.060, .000), (.085, .006), (.135, .006), (.150, .010), (.156, .018), (.1575, .030), (.1550, .030), (.1535, .0195), (.1485, .0125), (.134, .0087), (.084, .0087), (.059, .0027), (.0497, .0027), (.0497, .012), (.047, .012)]
    lid = [(0, .0600), (.045, .0600), (.052, .0635), (.060, .0680), (.100, .0700), (.120, .0690), (.130, .0650), (.143, .0640), (.1565, .0590), (.1605, .0520), (.1605, .0335), (.1580, .0335), (.1580, .0510), (.1550, .0565), (.142, .0613), (.129, .0623), (.119, .0662), (.100, .0672), (.0615, .0653), (.054, .0610), (.046, .0573), (0, .0573)]
    E('air_cleaner_lid', mv(lathe(round_prof(lid, .0012), 112), T(CX, 0, za)), 'paint_white' if False else 'chassis')
    a = np.radians(-128); sn = A(np.cos(a), np.sin(a), 0); p = A(CX, 0, za + .021) + sn * np.linspace(.140, .262, 14)[:, None]; sw = np.linspace(0, 1, 14); sc = np.stack([1 + .30 * sw ** 3, 1 + .35 * sw ** 3], 1); w = rrect(.074, .022, .0105, 6); snk = sweep(p, w, (0, 0, 1), sc, inset(ccw(w), .0024))
    pn = cut(lathe(round_prof(pan, .001, 2, True), 112, closed=True).move(T(CX, 0, za)), mv(sweep(p[:4], inset(ccw(w), .0024), (0, 0, 1)), np.eye(4))); E('air_cleaner_pan', U(pn, snk - asm(lathe([(0, -.02), (.1545, -.02), (.1545, .08), (0, .08)], 112, T(CX, 0, za)))), 'chassis')
    n = 64; a = np.arange(n * 2) * pi / n; q = np.stack([np.cos(a), np.sin(a)], 1); r1 = np.where(np.arange(n * 2) % 2, .134, .112); E('air_filter', U(prism(q * (r1 + .0009)[:, None], .042, 0, [q * (r1 - .0009)[:, None]], z0=za + .0125), ring(.139, .107, (0, 0, za + .0102), (0, 0, za + .0135), 72, .001), ring(.139, .107, (0, 0, za + .0535), (0, 0, za + .0565), 72, .001)).transform(T(CX)[:3]), 'whitewall')
    E('air_cleaner_nut', mv(U(cyl(.003, (0, 0, -.03), (0, 0, .083), 12), cyl(.008, (0, 0, .0605), (0, 0, .068), 20, .001), [prism(fillet(A((.002, .064), (.010, .064), (.021, .077), (.019, .082), (.013, .080), (.002, .070)), .003), .003, .0008, z0=-.0015).move(frame((0, 0, 0), (0, 1, 0), (k, 0, 0)) @ S(1, -k, 1)) for k in (1, -1)]), T(CX, 0, za)), 'chrome')
    # ---------------------------------------------------------------- distributor and eight plug wires
    DX, DY = 1.272, -.078; d = [(0, .150), (.012, .150), (.012, .296), (.019, .300), (.022, .306), (.033, .311), (.0345, .316), (.0345, .336), (.0385, .3365), (.0385, .341), (0, .341)]; E('distributor', mv(U(lathe(round_prof(d, .0012), 40), box((-.05, -.012, .318), (-.03, .012, .334), .003, .001), cyl(.017, (-.045, 0, .326), (-.062, 0, .326), 28, .002)), T(DX, DY, ZC)), 'aluminum')
    ang = np.radians(np.arange(8) * 45 + 22.5); tw = [A(DX + .0265 * np.cos(k), DY + .0265 * np.sin(k), 0) for k in ang]; cap = [lathe(round_prof([(0, .3415), (.0385, .3415), (.0385, .352), (.0355, .364), (.030, .3685), (0, .3685)], .0025), 40, T(DX, DY))] + [cyl(.0072, t + (0, 0, .364), t + (0, 0, .384), 16, .001) for t in tw] + [cyl(.0078, (DX, DY, .364), (DX, DY, .388), 16, .001)]
    E('distributor_cap', mv(U(cap), ZT), 'chassis')
    pd = unit(A(-.12, .83, .30)); used = set()
    for b in 'LR':
        W_ = W[b]; Q = np.linalg.inv(ZT) @ BANK[b]
        for i, x in enumerate(XC[b]):
            n = 2 * i + (1 if b == 'L' else 2); tip = (Q @ np.r_[A(x - .018, .030, .2745) + pd * .086, 1])[:3]; o = (Q[:3, :3] @ pd); tgt = np.arctan2((.25 if b == 'R' else -.25), x - 1.33); k = min((j for j in range(8) if j not in used), key=lambda j: abs((ang[j] - tgt + pi) % (2 * pi) - pi)); used.add(k); t = tw[k]; g = 1 if b == 'R' else -1; of = (3 - i) * .0085
            if b == 'L': mid = [(max(1.29, min(x - .06, 1.36)), g * (.185 + of), .378)] + ([(x - .055, g * (.196 + of), .372)] if i > 1 else [])
            else: mid = [(1.318, g * -.02 - .0, .3725 + i * .0) if False else (1.322, .066 - .012 * i, .3745), (1.330 + .028 * i, .150, .3745)] + ([(x - .055, .196 + of, .372)] if i > 1 else [])
            q = [t + (0, 0, .381), t + (0, 0, .398)] + mid + [(x - .030, g * .262, .357), (x - .024, g * .325, .305), (x - .026, g * .368, .235), tuple(tip + o * .040), tuple(tip + o * .004)]; q = spline(q, .010)
            E(f'plug_wire_{n}', mv(U(tube(q, .0036, 10), cyl(.0078, tip - o * .012, tip + o * .022, 16, .002, .0055), cyl(.0092, t + (0, 0, .3795), t + (0, 0, .3950), 16, .0025, .0060)), ZT), 'seal')
    E('ignition_coil', mv(U(lathe(round_prof([(0, 0), (.027, 0), (.027, .100), (.0285, .101), (.0285, .106), (.021, .110), (.012, .118), (.010, .128), (0, .128)], .0012), 32), ring(.0295, .0265, (0, 0, .035), (0, 0, .055), 32)), frame((1.60, .085, ZC + .318), (.93, -.05, .10))), 'chassis')
    E('coil_wire', mv(tube(spline([(DX, DY, .386), (DX + .004, DY - .004, .4035), (1.335, -.130, .3845), (1.45, -.178, .366), (1.60, -.150, .360), (1.73, -.02, .362), (1.755, .068, .345), (1.722, .0785, .332)], .010), .0036, 10), ZT), 'seal')
    # ---------------------------------------------------------------- front: timing cover, damper, pump, fan, belts, generator
    q = hull(circ(.088, 48, (0, .125)), circ(.075, 48), A((-.125, -.05), (.125, -.05), (-.115, .03), (.115, .03))); f1 = yz(q, 1.139, 1.1885, .008, bev2=0, bn=4); f2 = yz(inset(ccw(q), .0055), 1.1445, 1.20, .005, bev2=0, bn=3); fl = yz(inset(ccw(q), -.013), 1.1825, 1.1885, .0015)
    bp = inset(ccw(q), -.006); bi = [int(k) for k in np.linspace(0, len(bp), 13)[:-1]]; tc = U(f1, fl) - U(f2, cyl(.0215, (1.10, 0, 0), (1.2, 0, 0), 32)); tc = U(tc, [hexb((1.1825, *bp[k]), (-1, 0, 0), .0105, .006) for k in bi], ring(.034, .0215, (1.134, 0, 0), (1.146, 0, 0), 40, .002)); E('timing_cover', mv(tc, ZT), 'iron')
    def pulley(r, x, hub, xs=None, nb=0, rh=.6, n=72):
        g = .0068; xs = xs or [x]; a, b = min(xs) - .010, max(xs) + .010; pr = [(hub, a), (r * .30 + hub, a), (r * .30 + hub + .002, a + .006), (r - .017, a + .006), (r - .013, a), (r, a)]
        for x_ in xs: pr += [(r, x_ - g), (r - .0105, x_ - .0035), (r - .0105, x_ + .0035), (r, x_ + g)]
        pr += [(r, b), (r - .013, b), (r - .017, a + .011), (hub, a + .011)]; q = asm(lathe(pr, n, frame((0, 0, 0), (1, 0, 0), (0, 1, 0)), True)); h = [cyl(r * .115, (a - .02, r * rh * np.cos(k), r * rh * np.sin(k)), (b + .02, r * rh * np.cos(k), r * rh * np.sin(k)), 20) for k in np.arange(nb) * 2 * pi / max(nb, 1)]; return q - U(h) if nb else q
    XA, XB = 1.0905, 1.1125; damp = [(.0192, 1.1225), (.030, 1.1225), (.030, 1.1235), (.079, 1.1235), (.081, 1.1255), (.081, 1.1365), (.079, 1.1375), (.032, 1.1375), (.0192, 1.1375)]
    E('crank_pulley', mv(U(pulley(.074, XA, .0192, [XA, XB], 5, .56), hexb((1.0805, 0, 0), (-1, 0, 0), .028, .014)), ZT), 'chassis'); E('damper', mv(lathe(damp[:-1] + [(.0192, 1.1372)], 72, frame((0, 0, 0), (1, 0, 0), (0, 1, 0)), True), ZT), 'iron')
    ZP = .165; wpb = [(0, 1.100), (.016, 1.100), (.016, 1.112), (.030, 1.120), (.048, 1.126), (.052, 1.132), (.052, 1.1375), (0, 1.1375)]; w = U(lathe(round_prof(wpb, .003), 48, frame((0, 0, 0), (1, 0, 0), (0, 1, 0))), tube(bend(A((1.117, 0, 0), (1.117, .080, -.022), (1.090, .124, -.056)), .03, .008), .0205, 24, None), [cyl(.015, (1.1235, k * .035, -.030), (1.1375, k * .075, -.055), 20) for k in (-1,)], [hexb((1.1305, .046 * np.cos(k), .046 * np.sin(k)), (-1, 0, 0), .0105, .006) for k in np.arange(6) * pi / 3 + .3]); E('water_pump', mv(w, T(0, 0, ZC + ZP)), 'iron')
    E('pump_pulley', mv(U(pulley(.066, XA, .0155, None, 4, .58), cyl(.0154, (1.081, 0, 0), (1.099, 0, 0), 24)), T(0, 0, ZC + ZP)), 'chassis')
    bl = []
    for k in np.arange(5) * 72:
        r_ = np.linspace(.050, .212, 16); w_ = np.interp(r_, [.05, .08, .13, .212], [.062, .078, .088, .098]); tw_ = np.radians(np.interp(r_, [.05, .1, .212], [30, 34, 27])); c = np.linspace(-1, 1, 11); P_ = np.stack([np.stack([1.0625 + .5 * w * c * np.sin(t) - .006 * (1 - c * c), .5 * w * c * np.cos(t), np.full(11, r)], 1) for r, w, t in zip(r_, w_, tw_)]); P_[-1, :, 2] -= .010 * c ** 4; P_[-2, :, 2] -= .004 * c ** 4; bl.append(slab(P_, .0026).move(R('x', k)))
        bl += [mv(prism(fillet(A((-.013, .0), (.013, .0), (.015, .085), (.009, .094), (-.009, .094), (-.015, .085)), .005), .005, .001).move(frame((1.0595, 0, 0), (1, 0, 0), (0, 1, 0))), R('x', k))] + [mv(lathe([(0, 0), (.0045, 0), (.0038, .0025), (0, .0035)], 12, frame((1.0598, y, z), (-1, 0, 0))), R('x', k)) for y, z in ((-.006, .062), (.006, .062), (0, .082))]
    bl += [cyl(.034, (1.0585, 0, 0), (1.0660, 0, 0), 40, .0015), cyl(.022, (1.065, 0, 0), (1.0800, 0, 0), 32, .001), cyl(.017, (1.0500, 0, 0), (1.0600, 0, 0), 28, .002)] + [hexb((1.0585, .025 * np.cos(k), .025 * np.sin(k)), (-1, 0, 0), .011, .006) for k in np.arange(4) * pi / 2 + .4]
    E('fan', mv(U(bl), T(0, 0, ZC + ZP)), 'aluminum')
    GY, GZ, GR = .102, .363, .050; F = T(0, GY, ZC + GZ); E('generator_pulley', mv(U(pulley(.036, XA, .0085, None, 0), hexb((1.081, 0, 0), (-1, 0, 0), .017, .010), cyl(.0084, (1.081, 0, 0), (1.12, 0, 0), 20), [box((1.1005, .010, -.002), (1.1025, .042, .002), 0, 0).move(R('x', k)) for k in range(0, 360, 30)], cyl(.016, (1.0995, 0, 0), (1.1030, 0, 0), 24)), F), 'chassis')
    ge = [(0, 1.106), (.018, 1.106), (.024, 1.109), (.044, 1.112), (GR, 1.118), (GR, 1.128), (GR - .002, 1.129), (GR - .002, 1.262), (GR, 1.263), (GR, 1.275), (.044, 1.283), (.016, 1.287), (.016, 1.292), (0, 1.292)]; gen = asm(lathe(round_prof(ge, .0015), 56, frame((0, 0, 0), (1, 0, 0), (0, 1, 0)))); gen = gen - U([box((1.24, -.009, .036), (1.258, .009, .07), .003, 0).move(R('x', k)) for k in range(0, 360, 60)], [yz(fillet([(-.008, .020), (.008, .020), (.012, .037), (-.012, .037)], .004), 1.09, 1.1165, 0).move(R('x', k)) for k in range(30, 390, 60)])
    E('generator', mv(U(gen, [cyl(.004, (1.150, .049 * np.cos(k), .049 * np.sin(k)), (1.166, .049 * np.cos(k), .049 * np.sin(k)), 10, .001) for k in (.5, 2.6)], [cyl(.005, (1.22 + .016 * j, 0, .045), (1.22 + .016 * j, 0, .058), 12, .001) for j in (0, 1)]), F), 'chassis')
    E('generator_bracket', mv(U(box((1.126, .070, .250), (1.136, .132, .2965), .006, .001, 'x'), box((1.126, .070, .250), (1.200, .132, .258), .004, .001), box((1.186, .080, .190), (1.194, .122, .256), .004, .001, 'x'), box((1.262, .080, .2585), (1.270, .125, .2965), .006, .001, 'x'), box((1.19, .085, .2500), (1.270, .120, .2580), .004, .001)), ZT @ T(0, 0, .018)), 'iron')
    E('belt_fan', mv(loop([(.0705, (0, 0)), (.0625, (0, ZP)), (.0325, (GY, GZ))], .0125, .0085, XA), ZT), 'seal')
    PY, PZ = -.232, .020; E('belt_steering', mv(loop([(.0705, (0, 0)), (.0445, (PY, PZ))], .0125, .0085, XB), ZT), 'seal'); E('steering_pump_pulley', mv(U(pulley(.048, XB, .010, None, 4, .60), cyl(.0099, (1.102, 0, 0), (1.14, 0, 0), 20)), T(0, PY, ZC + PZ)), 'chassis')
    pp = [(0, 1.130), (.022, 1.130), (.036, 1.136), (.036, 1.150), (.050, 1.152), (.0515, 1.156), (.0515, 1.205), (.044, 1.214), (0, 1.216)]; E('steering_pump', mv(U(lathe(round_prof(pp, .003), 44, frame((0, 0, 0), (1, 0, 0), (0, 1, 0))), cyl(.016, (1.182, 0, .044), (1.182, 0, .072), 24, .002), cyl(.0205, (1.182, 0, .070), (1.182, 0, .080), 28, .002), box((1.150, .03, -.035), (1.160, .085, .025), .005, .001, 'x')), T(0, PY, ZC + PZ)), 'chassis')
    # ---------------------------------------------------------------- exhaust manifolds, starter, oil pan, filter, fuel pump, mounts
    for b in 'LR':
        W_ = W[b]; add, sub = [], []; Ly, Lz = .314, .073
        for i, x in enumerate(XC[b]):
            xp = x + .024; q0 = uv(.0865, .298); q1 = uv(.104, .298); p = spline([(xp, *q0), (xp, *q1), (xp + .012, .300, .098), (xp + .030, Ly, Lz)], .007); add += [tube(p, .0212, 24), mv(prism(rrect(.066, .046, .012, 5), .009, .0015).move(frame((xp, *q0), (0, s2, -s2), (1, 0, 0))), np.eye(4))]; sub.append(tube(np.concatenate([[p[0] * 2 - p[1]], p]), .0160, 24)); add += [hexb((xp + k * .025, *uv(.0953, .298)), (0, s2, -s2), .012, .008, stud=.004) for k in (-1, 1)]
        lg = spline([(1.268, Ly, Lz + .006), (1.36, Ly, Lz), (1.56, Ly, Lz - .004), (1.695, Ly, Lz - .012), (1.725, Ly, Lz - .036), (1.728, Ly - .002, -.040)], .010); add.append(tube(lg, .0285, 28)); sub.append(tube(np.concatenate([lg[1:], [lg[-1] - (0, 0, .02)]]), .0230, 28)); add += [prism(fillet(hull(circ(.034, 32), circ(.013, 16, (.040, 0)), circ(.013, 16, (-.040, 0))), 0), .010, .0015).move(T(1.728, Ly - .002, -.041)), ] + [box((1.30 + .0, Ly - .004, Lz + .020), (1.66, Ly + .004, Lz + .0335), .003, .002)]
        E(f'exhaust_manifold_{b}', mv(U(add) - U(sub), ZT @ W_), 'stainless')
    side = A((1.196, -.054), (1.718, -.054), (1.718, -.185), (1.700, -.208), (1.500, -.208), (1.420, -.112), (1.196, -.104)); so = fillet(ccw(side), .018, 5); f = lambda q, w, bv: prism(q, w, bv, z0=-w / 2, bn=4).move(frame((0, 0, 0), (0, -1, 0), (1, 0, 0)))
    pin_ = inset(ccw(side), .0035); pin_[pin_[:, 1] > -.06, 1] = -.030; pan = U(f(so, .296, .016), box((X0, -.170, -.0575), (X1, .170, -.0530), .006, .001, n=4)) - U(f(fillet(pin_, .015, 5), .289, .0125)); pb = [hexb((x, y, -.0575), (0, 0, -1), .0105, .006) for x in np.linspace(X0 + .02, X1 - .02, 9) for y in (-.1605, .1605)] + [hexb((1.60, .02, -.2075), (0, 0, -1), .020, .009)]; ribp = [f(rrect(.004, .10, .0019, 3, (x, -.14)), .20, .001) for x in ()]
    E('oil_pan', mv(U(pan, pb), ZT), 'iron')
    E('oil_pickup', mv(U(tube(bend(A((1.457, .0, -.064), (1.457, .0, -.106), (1.60, .0, -.185)), .012, .01), .009, 14), lathe(round_prof([(0, -.199), (.038, -.199), (.040, -.188), (.012, -.178), (0, -.178)], .002), 32, T(1.60))), ZT), 'stainless')
    st = [(0, 1.560), (.030, 1.560), (.036, 1.566), (.0365, 1.700), (.043, 1.703), (.043, 1.724), (0, 1.724)]; E('starter', mv(U(lathe(round_prof(st, .003), 40, frame((0, .197, -.018), (1, 0, 0), (0, 1, 0))), cyl(.021, (1.62, .215, .032), (1.70, .215, .032), 28, .003), [cyl(.004, (1.612, .215 + k * .010, .032), (1.622, .215 + k * .010, .032), 10) for k in (-1, 1)]), ZT), 'chassis')
    of = lathe(round_prof([(0, 0), (.030, 0), (.044, .008), (.047, .020), (.047, .100), (.044, .106), (.050, .108), (.050, .118), (.030, .124), (0, .124)], .002), 44); E('oil_filter', mv(U(of, box((-.03, -.02, .115), (.03, .03, .135), .008, .002)), frame((1.665, -.202, ZC - .105), (0, 0, 1))), 'chassis')
    E('fuel_pump', mv(U(lathe(round_prof([(0, 0), (.024, 0), (.032, .010), (.034, .022), (.041, .024), (.041, .031), (.034, .033), (.030, .046), (0, .050)], .002), 40), box((-.02, -.02, .040), (.02, .02, .078), .006, .002), [cyl(.005, (.041 * np.cos(k), .041 * np.sin(k), .021) if False else (.037 * np.cos(k), .037 * np.sin(k), .020), (.037 * np.cos(k), .037 * np.sin(k), .036), 10) for k in np.arange(6) * pi / 3]), frame((1.158, .205, ZC - .050), (.12, -.8, .55))), 'aluminum')
    E('fuel_line', mv(tube(spline([(1.158, .200, -.035), (1.150, .215, .03), (1.165, .205, .12), (1.170, .155, .22), (1.178, .020, .262), (1.182, -.130, .295), (1.30, -.140, .345), (1.375, -.098, .344), (1.413, -.060, .340)], .012), .0042, 10), ZT), 'brass')
    # ---------------------------------------------------------------- small things: heater hoses, dipstick, vacuum pipe, throttle rod, earth strap
    E('heater_hoses', mv(cat([tube(spline(q, .014), .0098, 14, .0068) for q in ([(1.2085, .118, .2965), (1.222, .168, .315), (1.30, .206, .362), (1.45, .225, .368), (1.62, .240, .362), (1.745, .250, .372), (1.782, .252, .372)], [(1.150, .040, .185), (1.158, .120, .212), (1.185, .184, .300), (1.30, .226, .386), (1.45, .250, .384), (1.62, .268, .376), (1.745, .285, .345), (1.782, .288, .330)])]), ZT), 'seal')
    E('dipstick', mv(U(tube(spline([(1.56, -.176, -.045), (1.575, -.205, .02), (1.660, -.236, .070), (1.738, -.262, .115), (1.743, -.286, .20), (1.743, -.290, .30)], .012), .0045, 12), ring(.0125, .0088, (1.7410, -.2900, .3155), (1.7450, -.2900, .3155), 24, .0008), cyl(.0068, (1.743, -.290, .294), (1.743, -.2898, .306), 14, .001)), ZT), 'stainless')
    E('vacuum_pipe', mv(tube(spline([(CX + .050, -.040, .345), (CX + .085, -.050, .352), (1.66, -.085, .345), (1.72, -.150, .330), (1.77, -.235, .315)], .012), .0045, 10), ZT), 'stainless')
    E('throttle_rod', mv(U(cyl(.0028, (CX + .034, -.0965, .334), (1.80, -.105, .372), 10), cyl(.0055, (CX + .030, -.0965, .3335), (CX + .052, -.0967, .336), 12, .001), cyl(.0055, (1.775, -.1043, .3685), (1.80, -.105, .372), 12, .001)), ZT), 'stainless')
    E('engine_mounts', mv(cat([mv(U(box((1.325, .1500, -.030), (1.405, .1600, .040), .008, .002, 'y'), box((1.335, .158, -.025), (1.395, .215, .012), .008, .003, 'y'), box((1.325, .2150, -.045), (1.405, .223, .02), .008, .002, 'y'), [hexb((1.365 + k * .028, .1600, .028), (0, 1, 0), .014, .008) for k in (-1, 1)]), W[b]) for b in 'LR']), ZT), 'seal')
if __name__ == '__main__':
    import time, sys; t = time.time(); P = Parts(-.27); build(P); P.save('/work/crash/cache/mech_engine.npz'); print(f'{time.time() - t:.1f} s'); print(sorted(((len(v["V"]), k) for k, v in P.d.items()), reverse=True)[:24])
